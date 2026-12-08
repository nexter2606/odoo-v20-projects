{
    "name": "Odoo Operations Monitor",
    "summary": "Track persistent scheduled-action and outgoing email failures",
    "version": "20.0.1.0.0",
    "category": "Administration",
    "author": "Nisarg Parekh",
    "license": "AGPL-3",
    "depends": ["mail"],
    "data": [
        "security/ops_monitor_security.xml",
        "security/ir.model.access.csv",
        "data/ir_cron_data.xml",
        "views/ops_alert_views.xml",
        "views/ops_monitor_menus.xml",
    ],
    "installable": True,
    "application": True,
}
