from ast import literal_eval

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class EmailLeadRoute(models.Model):
    _name = "np.email.lead.route"
    _description = "CRM Email Lead Route"
    _order = "sequence, name"
    _check_company_auto = True

    name = fields.Char(required=True, index=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    alias_name = fields.Char(required=True, copy=False)
    alias_domain_id = fields.Many2one(
        "mail.alias.domain",
        string="Email Domain",
        required=True,
        default=lambda self: self.env.company.alias_domain_id,
        ondelete="restrict",
    )
    alias_id = fields.Many2one(
        "mail.alias", readonly=True, copy=False, ondelete="restrict"
    )
    alias_email = fields.Char(compute="_compute_alias_email")
    team_id = fields.Many2one(
        "crm.team", required=True, check_company=True, ondelete="restrict"
    )
    user_id = fields.Many2one(
        "res.users",
        string="Assigned Salesperson",
        check_company=True,
        domain="[('share', '=', False)]",
    )
    tag_ids = fields.Many2many("crm.tag", string="Lead Tags")
    lead_type = fields.Selection(
        [("lead", "Lead"), ("opportunity", "Opportunity")],
        required=True,
        default="lead",
    )
    alias_contact = fields.Selection(
        [
            ("everyone", "Anyone"),
            ("partners", "Known Contacts"),
            ("followers", "Followers"),
        ],
        required=True,
        default="everyone",
        string="Who Can Email This Alias",
    )

    _alias_unique = models.Constraint(
        "UNIQUE(alias_name, alias_domain_id)",
        "An email alias can be used by only one CRM route per domain.",
    )

    @api.depends("alias_name", "alias_domain_id.name")
    def _compute_alias_email(self):
        for route in self:
            domain = route.alias_domain_id.name
            route.alias_email = (
                f"{route.alias_name}@{domain}" if route.alias_name and domain else False
            )

    @api.constrains("company_id", "team_id", "alias_domain_id")
    def _check_company_configuration(self):
        for route in self:
            if (
                route.team_id.company_id
                and route.team_id.company_id != route.company_id
            ):
                raise ValidationError(
                    _("The sales team and email route must belong to the same company.")
                )
            domain_companies = route.alias_domain_id.company_ids
            if domain_companies and route.company_id not in domain_companies:
                raise ValidationError(
                    _("The email domain is not configured for this route's company.")
                )

    def _prepare_alias_defaults(self):
        self.ensure_one()
        defaults = {
            "team_id": self.team_id.id,
            "user_id": self.user_id.id or False,
            "type": self.lead_type,
            "tag_ids": [(6, 0, self.tag_ids.ids)],
        }
        return repr(defaults)

    def _prepare_alias_values(self):
        self.ensure_one()
        return {
            "alias_name": self.alias_name if self.active else False,
            "alias_domain_id": self.alias_domain_id.id,
            "alias_model_id": self.env.ref("crm.model_crm_lead").id,
            "alias_defaults": self._prepare_alias_defaults(),
            "alias_contact": self.alias_contact,
            "alias_incoming_local": False,
        }

    @api.model_create_multi
    def create(self, vals_list):
        alias_model = self.env["mail.alias"]
        for values in vals_list:
            if values.get("alias_name"):
                values["alias_name"] = alias_model._sanitize_alias_name(
                    values["alias_name"]
                )
        routes = super().create(vals_list)
        for route in routes:
            alias = alias_model.sudo().create(route._prepare_alias_values())
            if alias.alias_name != route.alias_name:
                super(EmailLeadRoute, route).write({"alias_name": alias.alias_name})
            super(EmailLeadRoute, route).write({"alias_id": alias.id})
        return routes

    def _sync_alias(self):
        for route in self:
            if route.alias_id:
                route.alias_id.sudo().write(route._prepare_alias_values())

    def write(self, values):
        if "alias_id" in values:
            raise UserError(_("The email alias is managed by the CRM email route."))
        if values.get("alias_name"):
            values["alias_name"] = self.env["mail.alias"]._sanitize_alias_name(
                values["alias_name"]
            )
        result = super().write(values)
        self._sync_alias()
        return result

    def unlink(self):
        aliases = self.mapped("alias_id").sudo()
        result = super().unlink()
        aliases.unlink()
        return result
