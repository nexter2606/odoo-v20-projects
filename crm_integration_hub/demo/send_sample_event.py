"""Send one sample event to a running Odoo instance.

Set ODOO_BASE_URL and ODOO_API_KEY in the environment before running this file.
"""

import json
import os
import urllib.error
import urllib.request


def main():
    base_url = os.environ["ODOO_BASE_URL"].rstrip("/")
    api_key = os.environ["ODOO_API_KEY"]
    event = {
        "event_id": "demo-website-enquiry-001",
        "event_type": "crm.lead.create",
        "data": {
            "name": "Demo website enquiry",
            "contact_name": "Alex Buyer",
            "company_name": "Example Co",
            "email": "buyer@example.com",
            "phone": "+1 555 0100",
            "description": "Sample event sent by the integration demo.",
        },
    }
    request = urllib.request.Request(
        f"{base_url}/api/v1/integration/events",
        data=json.dumps(event).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            print(response.status, response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        print(error.code, error.read().decode("utf-8"))
        raise


if __name__ == "__main__":
    main()
