from odoo import fields, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    # Relacionado no almacenado: siempre refleja el valor actual de la SO.
    # Los related se calculan con sudo, así que Almacén no necesita acceso a Ventas.
    almx_venta_pagada = fields.Boolean(
        string='Venta Pagada (SO)',
        related='sale_id.completely_paid',
    )
