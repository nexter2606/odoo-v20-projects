{
    "name": "Inventory Adjustment Control",
    "summary": "Require review for high variance inventory adjustments",
    "version": "20.0.1.0.0",
    "category": "Inventory/Inventory",
    "author": "Nisarg Parekh",
    "license": "AGPL-3",
    "depends": ["stock"],
    "data": [
        "security/inventory_control_security.xml",
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "views/inventory_adjustment_views.xml",
        "views/res_company_views.xml",
        "views/inventory_control_menus.xml",
    ],
    "installable": True,
    "application": False,
}
