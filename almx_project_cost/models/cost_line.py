from odoo import fields, models, tools

from .common import COST_CATEGORIES, COST_SOURCES, COST_STATES


class AlmxProjectCostLine(models.Model):
    """Libro de costos por proyecto.

    Vista SQL de solo lectura: cada fuente de gasto es un bloque del UNION, así
    el libro nunca se desincroniza de los documentos de origen. Los ids se
    construyen como id_origen * 10 + n para que no choquen entre fuentes:
      n = 1 Aprobaciones · 2 Salidas de almacén (OUT) · 4 Cuadrilla propia
      (3 Compras y 5 Comprobaciones quedan reservados para las siguientes fases)
    """

    _name = "almx.project.cost.line"
    _description = "Movimiento de costo de proyecto"
    _auto = False
    _order = "date desc, id desc"
    _rec_name = "name"

    task_id = fields.Many2one("project.task", string="Proyecto", readonly=True)
    project_id = fields.Many2one("project.project", string="Tablero", readonly=True)
    sale_order_id = fields.Many2one("sale.order", string="SO principal", readonly=True)
    date = fields.Date(string="Fecha", readonly=True)
    name = fields.Char(string="Concepto", readonly=True)
    source = fields.Selection(COST_SOURCES, string="Origen", readonly=True)
    source_model = fields.Char(string="Modelo origen", readonly=True)
    source_id = fields.Integer(string="ID origen", readonly=True)
    cost_category = fields.Selection(COST_CATEGORIES, string="Categoría", readonly=True)
    state = fields.Selection(COST_STATES, string="Estado", readonly=True)
    amount = fields.Monetary(string="Importe", currency_field="currency_id", readonly=True)
    currency_id = fields.Many2one("res.currency", string="Moneda", readonly=True)
    company_id = fields.Many2one("res.company", string="Empresa", readonly=True)
    user_id = fields.Many2one("res.users", string="Capturó", readonly=True)

    def _select_approvals(self):
        return """
            SELECT
                ar.id * 10 + 1                                      AS id,
                ar.almx_task_id                                     AS task_id,
                t.project_id                                        AS project_id,
                t.almx_main_so_id                                   AS sale_order_id,
                COALESCE(ar.date_confirmed, ar.create_date)::date   AS date,
                ar.name::varchar                                    AS name,
                'aprobacion'::varchar                               AS source,
                'approval.request'::varchar                         AS source_model,
                ar.id                                               AS source_id,
                ar.almx_cost_category::varchar                      AS cost_category,
                (CASE WHEN ar.request_status IN ('approved', 'done')
                      THEN 'ejercido' ELSE 'comprometido' END)::varchar AS state,
                COALESCE(ar.amount, 0)::numeric                     AS amount,
                c.currency_id                                       AS currency_id,
                ar.company_id                                       AS company_id,
                ar.request_owner_id                                 AS user_id
            FROM approval_request ar
            JOIN project_task t ON t.id = ar.almx_task_id
            JOIN res_company c ON c.id = ar.company_id
            WHERE ar.almx_task_id IS NOT NULL
              AND ar.request_status IN ('pending', 'approved', 'done')
        """

    def _select_stock(self, value_expr):
        # Material de planta entregado al cliente del proyecto, al costo del movimiento.
        return f"""
            SELECT
                sm.id * 10 + 2                                      AS id,
                t.id                                                AS task_id,
                t.project_id                                        AS project_id,
                so.id                                               AS sale_order_id,
                sm.date::date                                       AS date,
                (COALESCE(sp.name, 'OUT') || ' · '
                 || COALESCE(pt.name->>'es_MX', pt.name->>'en_US', ''))::varchar AS name,
                'almacen'::varchar                                  AS source,
                'stock.move'::varchar                               AS source_model,
                sm.id                                               AS source_id,
                'material'::varchar                                 AS cost_category,
                'ejercido'::varchar                                 AS state,
                ({value_expr})::numeric                             AS amount,
                c.currency_id                                       AS currency_id,
                sm.company_id                                       AS company_id,
                NULL::integer                                       AS user_id
            FROM stock_move sm
            JOIN sale_order_line sol ON sol.id = sm.sale_line_id
            JOIN sale_order so ON so.id = sol.order_id
            JOIN project_task t ON t.almx_main_so_id = so.id
                               AND t.almx_cost_enabled AND t.parent_id IS NULL
            JOIN stock_location dl ON dl.id = sm.location_dest_id
            JOIN product_product pp ON pp.id = sm.product_id
            JOIN product_template pt ON pt.id = pp.product_tmpl_id
            LEFT JOIN stock_picking sp ON sp.id = sm.picking_id
            JOIN res_company c ON c.id = sm.company_id
            WHERE sm.state = 'done' AND dl.usage = 'customer'
        """

    def _select_crew(self):
        return """
            SELECT
                cl.id * 10 + 4                                      AS id,
                cl.task_id                                          AS task_id,
                t.project_id                                        AS project_id,
                t.almx_main_so_id                                   AS sale_order_id,
                cl.date_start                                       AS date,
                ('Cuadrilla · ' || COALESCE(e.name, '')
                 || COALESCE(' · ' || cl.note, ''))::varchar        AS name,
                'cuadrilla'::varchar                                AS source,
                'almx.project.crew.line'::varchar                   AS source_model,
                cl.id                                               AS source_id,
                'mano_obra'::varchar                                AS cost_category,
                'ejercido'::varchar                                 AS state,
                COALESCE(cl.amount, 0)::numeric                     AS amount,
                c.currency_id                                       AS currency_id,
                cl.company_id                                       AS company_id,
                cl.create_uid                                       AS user_id
            FROM almx_project_crew_line cl
            JOIN project_task t ON t.id = cl.task_id
            JOIN hr_employee e ON e.id = cl.employee_id
            JOIN res_company c ON c.id = cl.company_id
        """

    def _search(self, domain, *args, **kwargs):
        # Vista SQL: asegura que los documentos de origen estén escritos en la base
        self.env.flush_all()
        return super()._search(domain, *args, **kwargs)

    def _stock_value_expr(self):
        """En Odoo 19 la valuación vive en stock_move.value; si la columna no existe, 0."""
        self.env.cr.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = 'stock_move' AND column_name = 'value'"
        )
        return "ABS(COALESCE(sm.value, 0))" if self.env.cr.fetchone() else "0"

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        query = " UNION ALL ".join([
            self._select_approvals(),
            self._select_stock(self._stock_value_expr()),
            self._select_crew(),
        ])
        self.env.cr.execute(f"CREATE OR REPLACE VIEW {self._table} AS ({query})")

    def action_open_source(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": self.source_model,
            "res_id": self.source_id,
            "view_mode": "form",
            "views": [(False, "form")],
            "target": "current",
        }
