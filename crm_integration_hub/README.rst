CRM Integration Event Hub
=========================

Receive CRM integration events through an authenticated HTTP endpoint, store them in an auditable inbox, deduplicate retries, and process them asynchronously with bounded retry scheduling.

Features
========

* Odoo bearer API-key authentication for server-to-server callers.
* Integration source mapped to one dedicated Odoo service user.
* Strict JSON shape and request size validation.
* Idempotency by source and external event ID.
* Queue-based CRM lead creation, with bounded batches and retry delays.
* Manager screens for sources, event payloads, errors, and manual retry.
* Only the typed ``crm.lead.create`` event is enabled; the endpoint does not accept model names or method calls.

Configuration
=============

#. Install this addon and the Odoo CRM application.
#. Create a dedicated internal user for each external integration. Assign the ``Integration User`` group and the CRM permissions required to create leads. Limit the user to the required company.
#. Generate an API key for that user in Odoo's account security settings. Treat the key like a password, store it in a secret manager, and send requests only over HTTPS.
#. As an Integration Manager, create an Integration Source, select the dedicated service user and the target company, then save.
#. Call ``POST /api/v1/integration/events`` with ``Authorization: Bearer <odoo-api-key>`` and ``Content-Type: application/json``.

The standard Odoo bearer authentication applies. The caller's authenticated user must match an active Integration Source. The endpoint disables CSRF because it is intended for bearer-authenticated server-to-server requests; do not expose it over plain HTTP or use browser session credentials.

Request example
===============

.. code-block:: json

   {
     "event_id": "evt_1042",
     "event_type": "crm.lead.create",
     "data": {
       "name": "Website enquiry",
       "contact_name": "Alex Buyer",
       "company_name": "Example Co",
       "email": "buyer@example.com",
       "phone": "+1 555 0100",
       "description": "Interested in the annual plan"
     }
   }

``data.name`` is required. Other supported data fields are optional. Unknown data fields are rejected. The body limit is 64 KiB.

Responses
=========

* ``202 Accepted``: event stored for asynchronous processing.
* ``200 OK``: the source/event ID pair was already accepted; no duplicate is created.
* ``400 Bad Request``: invalid JSON, schema, event type, or field value.
* ``401 Unauthorized``: bearer authentication failed (handled by Odoo).
* ``403 Forbidden``: no active integration source is mapped to the authenticated user.
* ``413 Request Entity Too Large``: body exceeds 64 KiB.
* ``415 Unsupported Media Type``: request is not JSON.

Processing and operations
=========================

The scheduled job checks due events every minute, processing up to 50 each run. Transient failures are retried after 1, 5, 15, and 60 minutes. After five failed attempts, the event is marked Failed. An Integration Manager can inspect the recorded error and retry a failed event. Fix the underlying cause before retrying.

The event payload is retained in the Odoo database to support troubleshooting. Configure database backup, access, and retention policies to match your data protection requirements. Avoid sending secrets or unnecessary personal data in event descriptions.

Development notes
=================

The addon follows OCA-style module naming, manifest metadata, separation of controllers/models/views/security/data, ORM-based business logic, explicit access controls, translatable UI messages, and Odoo's current model constraint/index declarations. It is independently authored and is not an OCA-maintained module.
