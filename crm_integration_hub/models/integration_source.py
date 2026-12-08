from odoo import fields, models


class CrmIntegrationSource(models.Model):
    _name = "crm.integration.source"
    _description = "CRM Integration Source"
    _order = "name"

    name = fields.Char(required=True, index=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    service_user_id = fields.Many2one(
        "res.users",
        string="API Service User",
        required=True,
        ondelete="restrict",
        help="The authenticated user whose Odoo API key is used by this integration.",
    )
    event_ids = fields.One2many("crm.integration.event", "source_id")
    event_count = fields.Integer(compute="_compute_event_count")

    _service_user_unique = models.Constraint(
        "UNIQUE(service_user_id)",
        "A service user can be assigned to only one integration source.",
    )

    def _compute_event_count(self):
        counts = self.env["crm.integration.event"]._read_group(
            [("source_id", "in", self.ids)],
            ["source_id"],
            ["__count"],
        )
        count_by_source = {source.id: count for source, count in counts}
        for source in self:
            source.event_count = count_by_source.get(source.id, 0)

    def action_view_events(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "crm_integration_hub.action_crm_integration_event"
        )
        action["domain"] = [("source_id", "=", self.id)]
        action["context"] = {"default_source_id": self.id}
        return action
