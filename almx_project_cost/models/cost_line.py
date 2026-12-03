from odoo import fields, models, tools

from .common import COST_CATEGORIES, COST_SOURCES, COST_STATES


class AlmxProjectCostLine(models.Model):
    """Libro de costos por proyecto.

    Vista SQL de solo lectura: cada fuente de gasto es un bloque del UNION, así
    el libro nunca se desincroniza de los documentos de origen. Los ids se
    construyen como id_origen * 10 + n para que no choquen entre fuentes:
      n = 1 Aprobaciones (fase 1)
      n = 2 Salidas de almacén, 3 Compras, 4 Cuadrilla, 5 Comprobaciones (fases siguientes)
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
    user_id = fields.Many2one("res.users", string="Solicitó", readonly=True)

    def _select_approvals(self):
        return """
            SELECT
                ar.id * 10 + 1                                  AS id,
                ar.almx_task_id                                 AS task_id,
                t.project_id                                    AS project_id,
                t.almx_main_so_id                               AS sale_order_id,
                COALESCE(ar.date_confirmed, ar.create_date)::date AS date,
                ar.name                                         AS name,
                'aprobacion'                                    AS source,
                'approval.request'                              AS source_model,
                ar.id                                           AS source_id,
                ar.almx_cost_category                           AS cost_category,
                CASE WHEN ar.request_status IN ('approved', 'done')
                     THEN 'ejercido' ELSE 'comprometido' END    AS state,
                ar.amount                                       AS amount,
                c.currency_id                                   AS currency_id,
                ar.company_id                                   AS company_id,
                ar.request_owner_id                             AS user_id
            FROM approval_request ar
            JOIN project_task t ON t.id = ar.almx_task_id
            JOIN res_company c ON c.id = ar.company_id
            WHERE ar.almx_task_id IS NOT NULL
              AND ar.request_status IN ('pending', 'approved', 'done')
        """

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            f"CREATE OR REPLACE VIEW {self._table} AS ({self._select_approvals()})"
        )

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
