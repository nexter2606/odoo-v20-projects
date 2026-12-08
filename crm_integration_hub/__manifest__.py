{
    "name": "CRM Integration Event Hub",
    "summary": "Receive, deduplicate, and process CRM integration events",
    "version": "20.0.1.0.0",
    "category": "Sales/CRM",
    "author": "Nisarg Parekh",
    "license": "AGPL-3",
    "depends": ["crm"],
    "data": [
        "security/integration_security.xml",
        "security/ir.model.access.csv",
        "data/ir_cron_data.xml",
        "views/integration_event_views.xml",
        "views/integration_source_views.xml",
        "views/integration_menus.xml",
    ],
    "installable": True,
    "application": True,
}
