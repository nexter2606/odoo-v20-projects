from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class OpsAlert(models.Model):
    _name = "np.ops.alert"
    _description = "Odoo Operations Alert"
    _order = "state, severity, last_seen_at desc"

    name = fields.Char(required=True, index=True)
    source_key = fields.Char(required=True, index=True, copy=False)
    alert_type = fields.Selection(
        [("cron", "Scheduled Action"), ("mail", "Outgoing Email")],
        required=True,
        index=True,
    )
    severity = fields.Selection(
        [("2", "Warning"), ("3", "Critical")], default="2", required=True
    )
    state = fields.Selection(
        [
            ("open", "Open"),
            ("acknowledged", "Acknowledged"),
            ("resolved", "Resolved"),
        ],
        default="open",
        required=True,
        index=True,
    )
    cron_id = fields.Many2one("ir.cron", ondelete="set null", readonly=True)
    failed_mail_count = fields.Integer(readonly=True)
    details = fields.Text(readonly=True)
    detected_at = fields.Datetime(required=True, readonly=True)
    last_seen_at = fields.Datetime(required=True, readonly=True)
    acknowledged_by = fields.Many2one("res.users", readonly=True)
    acknowledged_at = fields.Datetime(readonly=True)
    resolved_at = fields.Datetime(readonly=True)
    operator_note = fields.Text()

    _source_key_unique = models.Constraint(
        "UNIQUE(source_key)", "An alert already exists for this monitored source."
    )

    def write(self, values):
        if not self.env.context.get("ops_monitor_internal") and set(values) != {
            "operator_note"
        }:
            raise AccessError(
                _(
                    "Only the operator note can be edited directly. "
                    "Use the workflow buttons to update alert status."
                )
            )
        return super().write(values)

    @api.model
    def _cron_collect_alerts(self):
        """Refresh the alert board from Odoo's persisted failure indicators."""
        self = self.sudo().with_context(ops_monitor_internal=True)
        now = fields.Datetime.now()
        cron_model = self.env["ir.cron"].sudo()
        active_alerts = self.search(
            [("state", "in", ("open", "acknowledged")), ("alert_type", "=", "cron")]
        )
        failing_crons = cron_model.search([("failure_count", ">", 0)])
        failing_ids = set(failing_crons.ids)

        for cron in failing_crons:
            key = "cron:%s" % cron.id
            alert = self.search([("source_key", "=", key)], limit=1)
            values = {
                "name": _("Scheduled action failing: %(name)s", name=cron.name),
                "alert_type": "cron",
                "severity": "3" if cron.failure_count >= 3 else "2",
                "cron_id": cron.id,
                "details": _(
                    "Odoo currently reports %(count)s consecutive failure(s) "
                    "for this scheduled action.",
                    count=cron.failure_count,
                ),
                "last_seen_at": now,
            }
            if alert:
                if alert.state == "resolved":
                    values.update(
                        {
                            "state": "open",
                            "detected_at": now,
                            "resolved_at": False,
                            "acknowledged_by": False,
                            "acknowledged_at": False,
                        }
                    )
                alert.write(values)
            else:
                self.create(
                    values
                    | {
                        "source_key": key,
                        "detected_at": now,
                    }
                )

        recovered = active_alerts.filtered(
            lambda alert: not alert.cron_id or alert.cron_id.id not in failing_ids
        )
        recovered.write(
            {
                "state": "resolved",
                "resolved_at": now,
                "details": _("The scheduled action has recovered."),
            }
        )

        failed_mail_count = self.env["mail.mail"].sudo().search_count(
            [("state", "=", "exception")]
        )
        mail_key = "mail:exception"
        mail_alert = self.search([("source_key", "=", mail_key)], limit=1)
        if failed_mail_count:
            mail_values = {
                "name": _("Outgoing email delivery failures"),
                "alert_type": "mail",
                "severity": "3" if failed_mail_count >= 10 else "2",
                "failed_mail_count": failed_mail_count,
                "details": _(
                    "Odoo currently has %(count)s outgoing email(s) "
                    "in exception state.",
                    count=failed_mail_count,
                ),
                "last_seen_at": now,
            }
            if mail_alert:
                if mail_alert.state == "resolved":
                    mail_values.update(
                        {
                            "state": "open",
                            "detected_at": now,
                            "resolved_at": False,
                            "acknowledged_by": False,
                            "acknowledged_at": False,
                        }
                    )
                mail_alert.write(mail_values)
            else:
                self.create(
                    mail_values
                    | {"source_key": mail_key, "detected_at": now}
                )
        elif mail_alert and mail_alert.state != "resolved":
            mail_alert.write(
                {
                    "state": "resolved",
                    "resolved_at": now,
                    "failed_mail_count": 0,
                    "details": _(
                        "No outgoing emails are currently in exception state."
                    ),
                }
            )

    def action_acknowledge(self):
        self.filtered(lambda alert: alert.state == "open").with_context(
            ops_monitor_internal=True
        ).write(
            {
                "state": "acknowledged",
                "acknowledged_by": self.env.user.id,
                "acknowledged_at": fields.Datetime.now(),
            }
        )
        return True

    def action_resolve(self):
        self.filtered(lambda alert: alert.state != "resolved").with_context(
            ops_monitor_internal=True
        ).write(
            {"state": "resolved", "resolved_at": fields.Datetime.now()}
        )
        return True

    def action_open_source(self):
        self.ensure_one()
        if self.alert_type == "cron" and self.cron_id:
            return {
                "type": "ir.actions.act_window",
                "name": _("Scheduled Action"),
                "res_model": "ir.cron",
                "res_id": self.cron_id.id,
                "view_mode": "form",
                "target": "current",
            }
        return {
            "type": "ir.actions.act_window",
            "name": _("Failed Outgoing Emails"),
            "res_model": "mail.mail",
            "view_mode": "list,form",
            "domain": [("state", "=", "exception")],
            "target": "current",
        }
