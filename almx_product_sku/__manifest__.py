{
    "name": "ALMX - SKU automático de refacciones",
    "version": "19.0.1.0.0",
    "category": "Inventory",
    "summary": "Asigna números de parte ALAM por bloque de categoría y bloquea su edición",
    "author": "Alamex - TDI",
    "license": "LGPL-3",
    "depends": ["product"],
    "data": [
        "security/security.xml",
        "views/product_category_views.xml",
        "data/server_actions.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
}
