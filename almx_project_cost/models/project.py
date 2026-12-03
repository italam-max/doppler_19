from odoo import api, fields, models

from .common import SEMAFORO_AMARILLO, SEMAFORO_ROJO

VIEWER = "almx_project_cost.group_cost_viewer"


class ProjectProject(models.Model):
    _inherit = "project.project"

    almx_cost_enabled = fields.Boolean(
        string="Estado de cuenta por proyecto",
        help="Las tareas principales de este proyecto funcionan como proyectos con "
        "libro de costos y estado de cuenta (p. ej. Instalaciones).",
    )


class ProjectTask(models.Model):
    _inherit = "project.task"

    almx_cost_enabled = fields.Boolean(
        related="project_id.almx_cost_enabled", store=True, index=True,
        string="Con estado de cuenta",
    )
    almx_main_so_id = fields.Many2one(
        "sale.order", string="SO principal",
        compute="_compute_almx_main_so_id", store=True, readonly=False,
        index=True, tracking=True, copy=False,
        help="Venta del proyecto. Se toma de la SO ligada a la tarea; "
        "se puede cambiar si la original se canceló o se reemplazó.",
    )
    almx_main_so_cancelled = fields.Boolean(
        compute="_compute_almx_cost", string="SO principal cancelada",
    )
    almx_currency_id = fields.Many2one(
        "res.currency", compute="_compute_almx_currency_id", string="Moneda (costos)",
    )
    almx_venta = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="Venta", groups=VIEWER,
    )
    almx_ejercido = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="Ejercido", groups=VIEWER,
    )
    almx_comprometido = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="Comprometido", groups=VIEWER,
    )
    almx_disponible = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="Disponible", groups=VIEWER,
    )
    almx_consumo_pct = fields.Float(
        compute="_compute_almx_cost", string="% consumido", groups=VIEWER,
    )
    almx_semaforo = fields.Selection(
        [("verde", "En presupuesto"), ("amarillo", "Por agotarse"), ("rojo", "Sobregirado")],
        compute="_compute_almx_cost", string="Semáforo", groups=VIEWER,
    )

    @api.depends("sale_order_id")
    def _compute_almx_main_so_id(self):
        for task in self:
            task.almx_main_so_id = task.almx_main_so_id or task.sale_order_id

    @api.depends("company_id")
    def _compute_almx_currency_id(self):
        for task in self:
            task.almx_currency_id = (task.company_id or self.env.company).currency_id

    def _almx_cost_totals(self):
        """{task_id: {'comprometido': x, 'ejercido': y}} leído del libro de costos."""
        ids = self._origin.ids
        totals = {}
        if not ids:
            return totals
        Line = self.env["almx.project.cost.line"].sudo()
        for task, state, amount in Line._read_group(
            [("task_id", "in", ids)], ["task_id", "state"], ["amount:sum"],
        ):
            totals.setdefault(task.id, {})[state] = amount or 0.0
        return totals

    @api.depends("almx_main_so_id", "almx_main_so_id.state", "almx_main_so_id.amount_untaxed")
    def _compute_almx_cost(self):
        totals = self._almx_cost_totals()
        today = fields.Date.context_today(self)
        for task in self:
            company = task.company_id or self.env.company
            currency = company.currency_id
            so = task.almx_main_so_id.sudo()
            venta = 0.0
            if so and so.state != "cancel":
                venta = so.currency_id._convert(
                    so.amount_untaxed, currency, company, so.date_order or today,
                )
            data = totals.get(task._origin.id, {})
            ejercido = data.get("ejercido", 0.0)
            comprometido = data.get("comprometido", 0.0)
            consumido = ejercido + comprometido
            pct = consumido / venta if venta else (1.0 if consumido else 0.0)
            if not venta and not consumido:
                semaforo = False
            elif pct > SEMAFORO_ROJO:
                semaforo = "rojo"
            elif pct >= SEMAFORO_AMARILLO:
                semaforo = "amarillo"
            else:
                semaforo = "verde"
            task.almx_main_so_cancelled = bool(so) and so.state == "cancel"
            task.almx_venta = venta
            task.almx_ejercido = ejercido
            task.almx_comprometido = comprometido
            task.almx_disponible = venta - consumido
            task.almx_consumo_pct = pct
            task.almx_semaforo = semaforo

    def almx_get_disponible(self):
        """Disponible del proyecto sin depender de los permisos del usuario."""
        self.ensure_one()
        return self.sudo().almx_disponible

    def action_almx_open_cost_lines(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "almx_project_cost.action_almx_cost_lines"
        )
        action["name"] = f"Estado de cuenta · {self.display_name}"
        action["domain"] = [("task_id", "=", self.id)]
        action["context"] = {"search_default_group_category": 1}
        return action
