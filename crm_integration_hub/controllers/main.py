import json
import logging

from psycopg2 import IntegrityError

from odoo import http
from odoo.http import Response, request

_logger = logging.getLogger(__name__)

MAX_BODY_SIZE = 64 * 1024
MAX_EVENT_ID_LENGTH = 128
MAX_NAME_LENGTH = 255
MAX_EMAIL_LENGTH = 254
MAX_PHONE_LENGTH = 64
MAX_COMPANY_LENGTH = 255
MAX_DESCRIPTION_LENGTH = 10_000


def _json_response(payload, status):
    return Response(
        json.dumps(payload),
        status=status,
        content_type="application/json; charset=utf-8",
    )


def _is_text(value, maximum, required=False):
    if value is None and not required:
        return True
    return (
        isinstance(value, str)
        and (bool(value.strip()) if required else True)
        and len(value) <= maximum
    )


class IntegrationEventController(http.Controller):
    @http.route(
        "/api/v1/integration/events",
        type="http",
        auth="bearer",
        methods=["POST"],
        csrf=False,
        save_session=False,
    )
    def receive_event(self, **kwargs):
        content_type = request.httprequest.mimetype
        if content_type != "application/json":
            return _json_response({"error": "content_type_must_be_application_json"}, 415)

        content_length = request.httprequest.content_length
        if content_length is not None and content_length > MAX_BODY_SIZE:
            return _json_response({"error": "request_body_too_large"}, 413)

        raw_body = request.httprequest.stream.read(MAX_BODY_SIZE + 1)
        if len(raw_body) > MAX_BODY_SIZE:
            return _json_response({"error": "request_body_too_large"}, 413)
        try:
            payload = json.loads(raw_body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            return _json_response({"error": "invalid_json"}, 400)
        if not isinstance(payload, dict):
            return _json_response({"error": "json_object_required"}, 400)
        if set(payload) - {"event_id", "event_type", "data"}:
            return _json_response({"error": "unknown_event_field"}, 400)

        event_id = payload.get("event_id")
        event_type = payload.get("event_type")
        event_data = payload.get("data")
        if not _is_text(event_id, MAX_EVENT_ID_LENGTH, required=True):
            return _json_response({"error": "invalid_event_id"}, 400)
        if event_type != "crm.lead.create":
            return _json_response({"error": "unsupported_event_type"}, 400)
        if not isinstance(event_data, dict):
            return _json_response({"error": "data_object_required"}, 400)

        allowed_fields = {
            "name": (MAX_NAME_LENGTH, True),
            "contact_name": (MAX_NAME_LENGTH, False),
            "company_name": (MAX_COMPANY_LENGTH, False),
            "email": (MAX_EMAIL_LENGTH, False),
            "phone": (MAX_PHONE_LENGTH, False),
            "description": (MAX_DESCRIPTION_LENGTH, False),
        }
        if set(event_data) - set(allowed_fields):
            return _json_response({"error": "unknown_data_field"}, 400)
        for field_name, (maximum, required) in allowed_fields.items():
            if not _is_text(event_data.get(field_name), maximum, required=required):
                return _json_response(
                    {"error": "invalid_data_field", "field": field_name}, 400
                )

        source_model = request.env["crm.integration.source"].sudo()
        source = source_model.search(
            [
                ("active", "=", True),
                ("service_user_id", "=", request.env.user.id),
            ],
            limit=1,
        )
        if not source:
            return _json_response({"error": "integration_source_not_configured"}, 403)

        event_model = request.env["crm.integration.event"].sudo()
        existing = event_model.search(
            [
                ("source_id", "=", source.id),
                ("external_event_id", "=", event_id.strip()),
            ],
            limit=1,
        )
        if existing:
            return _json_response(
                {"event_id": event_id, "status": "duplicate", "event_record_id": existing.id},
                200,
            )

        try:
            with request.env.cr.savepoint():
                event = event_model.create(
                    {
                        "source_id": source.id,
                        "external_event_id": event_id.strip(),
                        "event_type": event_type,
                        "payload": json.dumps(payload, separators=(",", ":")),
                        "company_id": source.company_id.id,
                    }
                )
        except IntegrityError:
            existing = event_model.search(
                [
                    ("source_id", "=", source.id),
                    ("external_event_id", "=", event_id.strip()),
                ],
                limit=1,
            )
            if existing:
                return _json_response(
                    {
                        "event_id": event_id,
                        "status": "duplicate",
                        "event_record_id": existing.id,
                    },
                    200,
                )
            _logger.exception("Unable to enqueue integration event for source %s", source.id)
            return _json_response({"error": "event_could_not_be_accepted"}, 500)
        except Exception:
            _logger.exception("Unable to enqueue integration event for source %s", source.id)
            return _json_response({"error": "event_could_not_be_accepted"}, 500)
        return _json_response(
            {"event_id": event_id, "status": "accepted", "event_record_id": event.id},
            202,
        )
