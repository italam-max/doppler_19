{
    'name': 'Alamex - Color de traslados por Venta Pagada',
    'version': '19.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'Colorea en la lista los PICK/OUT en Listo o En espera: verde si la SO está pagada, rojo si no',
    'author': 'Alamex TDI',
    'depends': ['stock', 'sale_stock', 'almx_sale'],
    'data': [
        'views/stock_picking_views.xml',
    ],
    'installable': True,
    'license': 'LGPL-3',
}
