import re

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

SKU_RE = re.compile(r"^ALAM-(\d+)(?:-(\d{3}))?$")
MANAGER_GROUP = "almx_product_sku.group_sku_manager"


def _is_sku_manager(env):
    return env.su or env.user.has_group(MANAGER_GROUP)


def _block_for_categ(env, categ_id):
    return env["product.category"].browse(categ_id).almx_sku_block_effective if categ_id else 0


class ProductProduct(models.Model):
    _inherit = "product.product"

    # ---------- numeración ----------
    def _almx_lock(self, key):
        self.env.cr.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [key])

    def _almx_next_base(self, block):
        self._almx_lock(f"almx_sku_block_{block}")
        self.env.cr.execute(r"""
            SELECT COALESCE(MAX(substring(default_code FROM '^ALAM-(\d+)')::int), %s)
              FROM product_product
             WHERE default_code ~ '^ALAM-\d+(-\d{3})?$'
               AND substring(default_code FROM '^ALAM-(\d+)')::int >= %s
               AND substring(default_code FROM '^ALAM-(\d+)')::int < %s
        """, [block, block, block + 1000])
        nxt = self.env.cr.fetchone()[0] + 1
        if nxt >= block + 1000:
            raise UserError(self.env._("El bloque %s ya no tiene números libres.", block))
        return nxt

    def _almx_next_suffix(self, base):
        self._almx_lock(f"almx_sku_base_{base}")
        self.env.cr.execute(r"""
            SELECT COALESCE(MAX(substring(default_code FROM '-(\d{3})$')::int), 0)
              FROM product_product
             WHERE default_code ~ %s
        """, [rf"^ALAM-{base}-\d{{3}}$"])
        return self.env.cr.fetchone()[0] + 1

    def _almx_set_code(self, code):
        self.with_context(almx_sku_internal=True).sudo().write({"default_code": code, "barcode": code})

    def _almx_assign_sku(self):
        for product in self.filtered(lambda p: not p.default_code):
            block = product.categ_id.almx_sku_block_effective
            if not block:
                continue
            tmpl = product.product_tmpl_id
            siblings = tmpl.with_context(active_test=False).product_variant_ids - product
            base = next(
                (int(m.group(1)) for m in (SKU_RE.match(s.default_code or "") for s in siblings) if m),
                None,
            ) or product._almx_next_base(block)
            if len(tmpl.product_variant_ids) > 1:
                # si había una variante única con base sola, pasa a -001
                for s in siblings.filtered(lambda s: s.default_code == f"ALAM-{base}"):
                    s._almx_set_code(f"ALAM-{base}-{product._almx_next_suffix(base):03d}")
                product._almx_set_code(f"ALAM-{base}-{product._almx_next_suffix(base):03d}")
            else:
                product._almx_set_code(f"ALAM-{base}")

    # ---------- ORM ----------
    @api.model_create_multi
    def create(self, vals_list):
        if not _is_sku_manager(self.env):
            for vals in vals_list:
                tmpl = self.env["product.template"].browse(vals.get("product_tmpl_id"))
                if tmpl.categ_id.almx_sku_block_effective:
                    vals.pop("default_code", None)
                    vals.pop("barcode", None)
        products = super().create(vals_list)
        products._almx_assign_sku()
        return products

    def write(self, vals):
        if (
            {"default_code", "barcode"} & set(vals)
            and not self.env.context.get("almx_sku_internal")
            and not _is_sku_manager(self.env)
        ):
            limite = fields.Datetime.subtract(fields.Datetime.now(), minutes=10)
            locked = self.filtered(
                lambda p: p.categ_id.almx_sku_block_effective
                and (p.default_code or p.barcode)
                and p.create_date and p.create_date < limite
            )
            if locked:
                raise UserError(self.env._(
                    "La referencia interna y el código de barras de refacciones solo los modifica IT."
                ))
        return super().write(vals)

    @api.constrains("default_code")
    def _check_almx_sku_format(self):
        for p in self:
            if p.default_code and p.categ_id.almx_sku_block_effective and not SKU_RE.match(p.default_code):
                raise ValidationError(self.env._(
                    "La referencia %s no cumple el estándar ALAM-NNNN o ALAM-NNNN-001.", p.default_code
                ))


class ProductTemplate(models.Model):
    _inherit = "product.template"

    @api.model_create_multi
    def create(self, vals_list):
        if not _is_sku_manager(self.env):
            for vals in vals_list:
                if _block_for_categ(self.env, vals.get("categ_id")):
                    vals.pop("default_code", None)
                    vals.pop("barcode", None)
        return super().create(vals_list)

    def action_almx_assign_sku(self):
        if not _is_sku_manager(self.env):
            raise UserError(self.env._("Solo IT puede asignar SKU."))
        variants = self.product_variant_ids.filtered(lambda p: not p.default_code)
        variants._almx_assign_sku()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "message": self.env._("SKU asignado a %s variantes.", len(variants.filtered("default_code"))),
                "type": "success",
            },
        }
