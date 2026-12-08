from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_compare


class InventoryAdjustment(models.Model):
    _name = "np.inventory.adjustment"
    _description = "Inventory Adjustment Approval Request"
    _order = "create_date desc, id desc"
    _check_company_auto = True

    name = fields.Char(
        required=True, copy=False, default="New", readonly=True, index=True
    )
    quant_id = fields.Many2one(
        "stock.quant",
        string="Inventory Line",
        required=True,
        ondelete="restrict",
        check_company=True,
        domain="[('location_id.usage', 'in', ['internal', 'transit'])]",
    )
    product_id = fields.Many2one(
        related="quant_id.product_id", store=True, readonly=True
    )
    location_id = fields.Many2one(
        related="quant_id.location_id", store=True, readonly=True
    )
    lot_id = fields.Many2one(related="quant_id.lot_id", store=True, readonly=True)
    package_id = fields.Many2one(
        related="quant_id.package_id", store=True, readonly=True
    )
    owner_id = fields.Many2one(related="quant_id.owner_id", store=True, readonly=True)
    company_id = fields.Many2one(
        related="quant_id.company_id", store=True, readonly=True, index=True
    )
    counted_quantity = fields.Float(
        required=True,
        digits="Product Unit",
        help=(
            "Physical count that should replace the current on-hand quantity "
            "after approval."
        ),
    )
    expected_quantity = fields.Float(digits="Product Unit", readonly=True, copy=False)
    difference = fields.Float(digits="Product Unit", readonly=True, copy=False)
    reason = fields.Text(required=True)
    review_note = fields.Text(readonly=False, copy=False)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Waiting for Approval"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("applied", "Applied"),
            ("cancelled", "Cancelled"),
        ],
        required=True,
        default="draft",
        index=True,
        copy=False,
    )
    requester_id = fields.Many2one(
        "res.users",
        required=True,
        default=lambda self: self.env.user,
        readonly=True,
        index=True,
    )
    reviewer_id = fields.Many2one("res.users", readonly=True, copy=False)
    submitted_at = fields.Datetime(readonly=True, copy=False)
    reviewed_at = fields.Datetime(readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]
        for values in vals_list:
            values["requester_id"] = self.env.user.id
            values.update(
                {
                    "state": "draft",
                    "expected_quantity": 0.0,
                    "difference": 0.0,
                    "reviewer_id": False,
                    "submitted_at": False,
                    "reviewed_at": False,
                }
            )
            if values.get("name", "New") == "New":
                values["name"] = (
                    sequence.next_by_code("np.inventory.adjustment") or "New"
                )
        return super().create(vals_list)

    def write(self, values):
        protected_fields = {
            "name",
            "expected_quantity",
            "difference",
            "state",
            "requester_id",
            "reviewer_id",
            "submitted_at",
            "reviewed_at",
        }
        if protected_fields.intersection(values):
            raise UserError(_("Use the workflow buttons to change approval status."))
        is_manager = self.env.user.has_group(
            "np_inventory_control.group_inventory_control_manager"
        )
        if "review_note" in values and not is_manager:
            raise UserError(
                _("Only inventory control managers can update review notes.")
            )
        if "review_note" in values and any(
            request.state != "submitted" for request in self
        ):
            raise UserError(
                _("Review notes can be changed only while a request is pending.")
            )
        if any(request.state != "draft" for request in self) and set(values) - {
            "review_note"
        }:
            raise UserError(_("Only draft requests can be edited."))
        if not is_manager and any(
            request.requester_id != self.env.user for request in self
        ):
            raise UserError(_("You can edit only your own requests."))
        return super().write(values)

    def _workflow_write(self, values):
        return super(InventoryAdjustment, self).write(values)

    def copy(self, default=None):
        raise UserError(_("Inventory adjustment requests cannot be duplicated."))

    def action_submit(self):
        for request in self:
            if request.state != "draft" or request.requester_id != self.env.user:
                raise UserError(
                    _("Only the requester can submit their own draft request.")
                )
            quant = request.quant_id
            company = request.company_id
            if not company:
                raise ValidationError(
                    _(
                        "Choose a company-specific internal location for this "
                        "approval request."
                    )
                )
            if not company.inventory_adjustment_approval_enabled:
                raise UserError(
                    _("Enable inventory adjustment approval for this company first.")
                )
            if not request.reason or not request.reason.strip():
                raise ValidationError(_("Enter a reason for the inventory adjustment."))
            if quant.location_id.usage not in ("internal", "transit"):
                raise ValidationError(
                    _("Only internal or transit stock can be adjusted.")
                )
            difference = request.counted_quantity - quant.quantity
            if float_compare(
                abs(difference),
                company.inventory_adjustment_approval_threshold,
                precision_rounding=quant.uom_id.rounding,
            ) < 0:
                raise ValidationError(
                    _("The difference is below this company's approval threshold.")
                )
            active_request = self.search_count(
                [
                    ("quant_id", "=", quant.id),
                    ("state", "in", ("submitted", "approved")),
                    ("id", "!=", request.id),
                ]
            )
            if active_request:
                raise ValidationError(
                    _(
                        "There is already an open approval request for this "
                        "inventory line."
                    )
                )
            request._workflow_write(
                {
                    "state": "submitted",
                    "expected_quantity": quant.quantity,
                    "difference": difference,
                    "submitted_at": fields.Datetime.now(),
                }
            )
        return True

    def action_approve(self):
        if not self.env.user.has_group(
            "np_inventory_control.group_inventory_control_manager"
        ):
            raise UserError(_("Only inventory control managers can approve requests."))
        for request in self:
            if request.state != "submitted":
                raise UserError(_("Only submitted requests can be approved."))
            if request.requester_id == self.env.user:
                raise UserError(
                    _("You cannot approve your own inventory adjustment request.")
                )
            quant = request.quant_id
            if float_compare(
                quant.quantity,
                request.expected_quantity,
                precision_rounding=quant.uom_id.rounding,
            ) != 0:
                raise UserError(
                    _(
                        "Stock changed after this request was submitted. Cancel it "
                        "and submit a fresh count."
                    )
                )
            if quant.is_outdated:
                raise UserError(
                    _(
                        "This count is outdated because stock moved after the "
                        "count. Recount before approval."
                    )
                )
            request._workflow_write(
                {
                    "state": "approved",
                    "reviewer_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )
            quant.with_context(inventory_mode=True).write(
                {"inventory_quantity": request.counted_quantity}
            )
            action = quant.with_context(
                inventory_mode=True,
                np_inventory_control_approval_id=request.id,
            ).action_apply_inventory()
            if isinstance(action, dict):
                raise UserError(
                    _(
                        "Odoo could not apply this count because the inventory "
                        "line is in conflict."
                    )
                )
            request._workflow_write({"state": "applied"})
        return True

    def action_reject(self):
        if not self.env.user.has_group(
            "np_inventory_control.group_inventory_control_manager"
        ):
            raise UserError(_("Only inventory control managers can reject requests."))
        for request in self:
            if request.state != "submitted":
                raise UserError(_("Only submitted requests can be rejected."))
            if request.requester_id == self.env.user:
                raise UserError(
                    _("You cannot reject your own inventory adjustment request.")
                )
            if not request.review_note or not request.review_note.strip():
                raise ValidationError(
                    _("Enter a review note before rejecting this request.")
                )
            request._workflow_write(
                {
                    "state": "rejected",
                    "reviewer_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )
        return True

    def action_cancel(self):
        for request in self:
            if request.requester_id != self.env.user or request.state not in (
                "draft",
                "submitted",
            ):
                raise UserError(
                    _("You can cancel only your own draft or submitted request.")
                )
            request._workflow_write({"state": "cancelled"})
        return True
