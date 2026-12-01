def post_init_hook(env):
    """Asigna a cada categoría de Refacciones el bloque SKU mayoritario de sus productos."""
    Categ = env["product.category"]
    root = Categ.search([("complete_name", "=", "Alamex / Refacciones")], limit=1)
    if not root:
        return
    categs = Categ.search([("id", "child_of", root.id)])
    env.cr.execute(r"""
        SELECT pt.categ_id,
               (substring(pp.default_code FROM '^ALAM-(\d+)')::int / 1000) * 1000 AS blk,
               COUNT(*)
          FROM product_product pp
          JOIN product_template pt ON pt.id = pp.product_tmpl_id
         WHERE pp.default_code ~ '^ALAM-\d+(-\d{3})?$'
           AND pt.categ_id = ANY(%s)
         GROUP BY 1, 2
         ORDER BY 1, 3 DESC
    """, [categs.ids])
    best = {}
    for categ_id, blk, _cnt in env.cr.fetchall():
        best.setdefault(categ_id, blk)
    for categ in categs:
        blk = best.get(categ.id)
        if blk and 1000 <= blk < 16000:
            categ.almx_sku_block = blk
