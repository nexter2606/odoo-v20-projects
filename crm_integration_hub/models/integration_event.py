import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
RETRY_DELAYS_MINUTES = (1, 5, 15, 60)
PROCESS_BATCH_SIZE = 50


class CrmIntegrationEvent(models.Model):
    _name = "crm.integration.event"
    _description = "CRM Integration Event"
    _order = "received_at, id"

    source_id = fields.Many2one(
        "crm.integration.source", required=True, ondelete="restrict", index=True
    )
    external_event_id = fields.Char(required=True, index=True)
    event_type = fields.Selection(
        [("crm.lead.create", "Create CRM Lead")], required=True, index=True
    )
    state = fields.Selection(
        [
            ("queued", "Queued"),
            ("done", "Processed"),
            ("retry", "Retry Scheduled"),
            ("failed", "Failed"),
        ],
        required=True,
        default="queued",
        index=True,
    )
    payload = fields.Text(required=True, copy=False)
    company_id = fields.Many2one("res.company", required=True, index=True)
    received_at = fields.Datetime(required=True, default=fields.Datetime.now, index=True)
    attempt_count = fields.Integer(default=0, readonly=True, copy=False)
    next_attempt_at = fields.Datetime(index=True, copy=False)
    processed_at = fields.Datetime(readonly=True, copy=False)
    lead_id = fields.Many2one("crm.lead", readonly=True, ondelete="set null")
    last_error = fields.Text(readonly=True, copy=False)

    _source_external_event_unique = models.Constraint(
        "UNIQUE(source_id, external_event_id)",
        "An event identifier must be unique within its integration source.",
    )
    _state_retry_index = models.Index("(state, next_attempt_at)")

    @api.model
    def _cron_process_events(self):
        now = fields.Datetime.now()
        events = self.search(
            [
                ("state", "in", ("queued", "retry")),
                "|",
                ("next_attempt_at", "=", False),
                ("next_attempt_at", "<=", now),
            ],
            limit=PROCESS_BATCH_SIZE,
            order="received_at, id",
        )
        for event in events:
            event._process_event()

    def _process_event(self):
        self.ensure_one()
        if self.state not in ("queued", "retry"):
            return
        try:
            data = json.loads(self.payload)
            with self.env.cr.savepoint():
                lead = self._create_lead(data)
        except Exception as error:
            self._schedule_retry(error)
            return
        self.write(
            {
                "state": "done",
                "processed_at": fields.Datetime.now(),
                "lead_id": lead.id,
                "last_error": False,
                "attempt_count": self.attempt_count + 1,
                "next_attempt_at": False,
            }
        )

    def _create_lead(self, event_data):
        self.ensure_one()
        if self.event_type != "crm.lead.create":
            raise UserError(_("Unsupported integration event type."))
        lead_values = {
            "name": event_data["data"]["name"].strip(),
            "contact_name": event_data["data"].get("contact_name") or False,
            "partner_name": event_data["data"].get("company_name") or False,
            "email_from": event_data["data"].get("email") or False,
            "phone": event_data["data"].get("phone") or False,
            "description": event_data["data"].get("description") or False,
            "company_id": self.company_id.id,
        }
        return self.env["crm.lead"].with_company(self.company_id).create(lead_values)

    def _schedule_retry(self, error):
        self.ensure_one()
        attempt_count = self.attempt_count + 1
        if attempt_count >= MAX_ATTEMPTS:
            state = "failed"
            next_attempt_at = False
        else:
            state = "retry"
            delay = RETRY_DELAYS_MINUTES[min(attempt_count - 1, len(RETRY_DELAYS_MINUTES) - 1)]
            next_attempt_at = fields.Datetime.add(fields.Datetime.now(), minutes=delay)
        _logger.warning(
            "Integration event %s from source %s failed on attempt %s: %s",
            self.external_event_id,
            self.source_id.id,
            attempt_count,
            str(error)[:500],
        )
        self.write(
            {
                "state": state,
                "attempt_count": attempt_count,
                "next_attempt_at": next_attempt_at,
                "last_error": str(error)[:2000],
            }
        )

    def action_retry(self):
        if not self.env.user.has_group("crm_integration_hub.group_integration_manager"):
            raise UserError(_("Only integration managers can retry events."))
        for event in self:
            if event.state != "failed":
                raise UserError(_("Only failed events can be retried."))
        self.write(
            {
                "state": "queued",
                "next_attempt_at": False,
                "last_error": False,
            }
        )
        return True
