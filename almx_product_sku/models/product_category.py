from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProductCategory(models.Model):
    _inherit = "product.category"

    almx_sku_block = fields.Integer(
        string="Bloque SKU",
        help="Bloque de numeración ALAM (1000, 2000…). Vacío = hereda del padre.",
    )
    almx_sku_block_effective = fields.Integer(
        string="Bloque SKU efectivo",
        compute="_compute_almx_sku_block_effective",
    )

    @api.depends("almx_sku_block", "parent_id")
    def _compute_almx_sku_block_effective(self):
        for categ in self:
            cur, block = categ, 0
            while cur and not block:
                block = cur.almx_sku_block
                cur = cur.parent_id
            categ.almx_sku_block_effective = block

    @api.constrains("almx_sku_block")
    def _check_almx_sku_block(self):
        for categ in self:
            b = categ.almx_sku_block
            if b and (b < 1000 or b % 1000):
                raise ValidationError(self.env._("El bloque SKU debe ser múltiplo de 1000 (1000, 2000…)."))
