from odoo import _, models
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_compare


class StockQuant(models.Model):
    _inherit = "stock.quant"

    def action_apply_inventory(self, date=None):
        approval_id = self.env.context.get("np_inventory_control_approval_id")
        approved_request = (
            self.env["np.inventory.adjustment"].sudo().browse(approval_id).exists()
        )
        if approved_request and (
            not self.env.user.has_group(
                "np_inventory_control.group_inventory_control_manager"
            )
            or approved_request.state != "approved"
            or approved_request.quant_id not in self
        ):
            raise UserError(_("This inventory adjustment has not been approved."))

        restricted_quants = self.filtered(
            lambda quant: (
                quant.company_id.inventory_adjustment_approval_enabled
                and quant.inventory_quantity_set
                and float_compare(
                    abs(quant.inventory_quantity - quant.quantity),
                    quant.company_id.inventory_adjustment_approval_threshold,
                    precision_rounding=quant.uom_id.rounding,
                )
                >= 0
            )
        )
        if approved_request:
            restricted_quants -= approved_request.quant_id
        if restricted_quants:
            raise UserError(
                _(
                    "This inventory count exceeds the approval threshold for "
                    "%(products)s. "
                    "Create an Inventory Adjustment Request and get manager "
                    "approval before applying it.",
                    products=", ".join(
                        restricted_quants.mapped("product_id.display_name")
                    ),
                )
            )
        return super().action_apply_inventory(date=date)
