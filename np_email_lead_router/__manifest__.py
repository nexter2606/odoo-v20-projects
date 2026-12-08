{
    "name": "CRM Email Lead Router",
    "summary": "Manage inbound CRM email aliases and lead assignment defaults",
    "version": "20.0.1.0.0",
    "category": "Sales/CRM",
    "author": "Nisarg Parekh",
    "license": "AGPL-3",
    "depends": ["crm", "mail"],
    "data": [
        "security/email_lead_router_security.xml",
        "security/ir.model.access.csv",
        "views/email_lead_route_views.xml",
        "views/email_lead_router_menus.xml",
    ],
    "installable": True,
    "application": False,
}
