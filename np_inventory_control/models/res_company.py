from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = "res.company"

    inventory_adjustment_approval_enabled = fields.Boolean(
        string="Require Approval for Large Inventory Adjustments",
        help=(
            "Route inventory count differences at or above the configured "
            "quantity threshold for approval."
        ),
    )
    inventory_adjustment_approval_threshold = fields.Float(
        string="Approval Threshold",
        digits="Product Unit",
        default=10.0,
        help=(
            "Absolute counted quantity difference that requires approval, in "
            "the product's unit of measure."
        ),
    )

    @api.constrains("inventory_adjustment_approval_threshold")
    def _check_inventory_adjustment_approval_threshold(self):
        for company in self:
            if company.inventory_adjustment_approval_threshold <= 0:
                raise ValidationError(
                    _("The inventory approval threshold must be greater than zero.")
                )
