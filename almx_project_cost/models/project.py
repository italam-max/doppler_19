from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import AccessError

from .common import (
    AREA_FIELDS, AREA_GROUP, AREA_LABEL, QUALITY_STATES,
    SEMAFORO_AMARILLO, SEMAFORO_ROJO,
)

VIEWER = "almx_project_cost.group_cost_viewer"


class ProjectProject(models.Model):
    _inherit = "project.project"

    almx_cost_enabled = fields.Boolean(
        string="Estado de cuenta por proyecto",
        help="Las tareas principales de este proyecto funcionan como proyectos con "
        "expediente, libro de costos y estado de cuenta (p. ej. Instalaciones).",
    )


class ProjectTask(models.Model):
    _inherit = "project.task"

    almx_cost_enabled = fields.Boolean(
        related="project_id.almx_cost_enabled", store=True, index=True,
        string="Con estado de cuenta",
    )

    # ---------- Ventas ----------
    almx_main_so_id = fields.Many2one(
        "sale.order", string="SO principal",
        compute="_compute_almx_main_so_id", store=True, readonly=False,
        index=True, tracking=True, copy=False,
        help="Venta del proyecto. Se toma de la SO ligada a la tarea; "
        "Ventas la cambia si la original se canceló o se reemplazó.",
    )
    almx_ventas_notes = fields.Text(string="Notas de Ventas", tracking=True)

    # ---------- Operaciones ----------
    almx_ops_progress = fields.Integer(string="Avance de obra (%)", tracking=True)
    almx_ops_notes = fields.Text(string="Notas de Operaciones", tracking=True)
    almx_crew_line_ids = fields.One2many(
        "almx.project.crew.line", "task_id", string="Cuadrilla propia",
    )

    # ---------- Compras y Almacén ----------
    almx_compras_notes = fields.Text(string="Notas de Compras y Almacén", tracking=True)

    # ---------- Finanzas ----------
    almx_fin_notes = fields.Text(string="Notas de Finanzas", tracking=True)

    # ---------- Calidad ----------
    almx_quality_state = fields.Selection(
        QUALITY_STATES, string="Inspección de calidad", default="pendiente", tracking=True,
    )
    almx_quality_date = fields.Date(string="Fecha de liberación", tracking=True)
    almx_quality_notes = fields.Text(string="Notas de Calidad", tracking=True)

    # ---------- Dirección ----------
    almx_dir_notes = fields.Text(string="Notas de Dirección", tracking=True)

    # ---------- Candados por área (para la vista) ----------
    almx_can_edit_ventas = fields.Boolean(compute="_compute_almx_can_edit")
    almx_can_edit_operaciones = fields.Boolean(compute="_compute_almx_can_edit")
    almx_can_edit_compras = fields.Boolean(compute="_compute_almx_can_edit")
    almx_can_edit_finanzas = fields.Boolean(compute="_compute_almx_can_edit")
    almx_can_edit_calidad = fields.Boolean(compute="_compute_almx_can_edit")
    almx_can_edit_direccion = fields.Boolean(compute="_compute_almx_can_edit")

    # ---------- Estado de cuenta ----------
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
    almx_consumo_pct100 = fields.Float(
        compute="_compute_almx_cost", string="Consumido", groups=VIEWER,
    )
    almx_semaforo = fields.Selection(
        [("verde", "En presupuesto"), ("amarillo", "Por agotarse"), ("rojo", "Sobregirado")],
        compute="_compute_almx_cost", string="Semáforo", groups=VIEWER,
    )
    almx_pendiente = fields.Char(
        compute="_compute_almx_cost", string="Pendiente", groups=VIEWER,
    )
    # Resúmenes por bloque (calculados del libro de costos)
    almx_ops_aprobaciones = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="Solicitudes de pago", groups=VIEWER,
    )
    almx_ops_cuadrilla = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="Costo de cuadrilla propia", groups=VIEWER,
    )
    almx_alm_material = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="Material de planta (OUT)", groups=VIEWER,
    )
    almx_alm_sin_costo = fields.Integer(
        compute="_compute_almx_cost", string="Salidas sin costo", groups=VIEWER,
    )
    almx_fin_ejercido = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="Solicitudes aprobadas", groups=VIEWER,
    )
    almx_fin_comprometido = fields.Monetary(
        compute="_compute_almx_cost", currency_field="almx_currency_id",
        string="En aprobación", groups=VIEWER,
    )
    almx_dir_sobregiros = fields.Integer(
        compute="_compute_almx_cost", string="Sobregiros por aprobar", groups=VIEWER,
    )
    almx_cost_line_ids = fields.One2many(
        "almx.project.cost.line", "task_id", string="Movimientos", groups=VIEWER,
    )

    # ------------------------------------------------------------------
    @api.depends("sale_order_id")
    def _compute_almx_main_so_id(self):
        for task in self:
            task.almx_main_so_id = task.almx_main_so_id or task.sale_order_id

    @api.depends("company_id")
    def _compute_almx_currency_id(self):
        for task in self:
            task.almx_currency_id = (task.company_id or self.env.company).currency_id

    @api.depends_context("uid")
    def _compute_almx_can_edit(self):
        user = self.env.user
        admin = user.has_group("base.group_system")
        flags = {area: admin or user.has_group(group) for area, group in AREA_GROUP.items()}
        for task in self:
            for area, allowed in flags.items():
                task[f"almx_can_edit_{area}"] = allowed

    def _almx_cost_data(self):
        ids = self._origin.ids
        totals = defaultdict(lambda: defaultdict(float))
        zero = defaultdict(int)
        overruns = defaultdict(int)
        if not ids:
            return totals, zero, overruns
        # El libro es una vista SQL: hay que bajar a la base los cambios pendientes
        # (solicitudes, cuadrilla, movimientos) antes de consultarlo.
        self.env.flush_all()
        Line = self.env["almx.project.cost.line"].sudo()
        for task, source, state, amount in Line._read_group(
            [("task_id", "in", ids)], ["task_id", "source", "state"], ["amount:sum"],
        ):
            totals[task.id][(source, state)] += amount or 0.0
        for task, count in Line._read_group(
            [("task_id", "in", ids), ("source", "=", "almacen"), ("amount", "=", 0)],
            ["task_id"], ["__count"],
        ):
            zero[task.id] = count
        for task, count in self.env["approval.request"].sudo()._read_group(
            [("almx_task_id", "in", ids), ("almx_overrun", "=", True),
             ("request_status", "=", "pending")],
            ["almx_task_id"], ["__count"],
        ):
            overruns[task.id] = count
        return totals, zero, overruns

    @api.depends("almx_main_so_id", "almx_main_so_id.state", "almx_main_so_id.amount_untaxed")
    def _compute_almx_cost(self):
        totals, zero, overruns = self._almx_cost_data()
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
            ejercido = sum(v for (src, st), v in data.items() if st == "ejercido")
            comprometido = sum(v for (src, st), v in data.items() if st == "comprometido")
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
            n_zero = zero.get(task._origin.id, 0)
            n_over = overruns.get(task._origin.id, 0)
            cancelled = bool(so) and so.state == "cancel"

            pending = []
            if not so:
                pending.append("Ventas: sin SO principal")
            elif cancelled:
                pending.append("Ventas: SO cancelada")
            if n_over:
                pending.append(f"Dirección: {n_over} sobregiro(s)")
            if n_zero:
                pending.append(f"Almacén: {n_zero} salida(s) sin costo")

            task.almx_main_so_cancelled = cancelled
            task.almx_venta = venta
            task.almx_ejercido = ejercido
            task.almx_comprometido = comprometido
            task.almx_disponible = venta - consumido
            task.almx_consumo_pct = pct
            task.almx_consumo_pct100 = round(pct * 100, 1)
            task.almx_semaforo = semaforo
            task.almx_pendiente = " · ".join(pending)
            task.almx_ops_aprobaciones = (
                data.get(("aprobacion", "ejercido"), 0.0)
                + data.get(("aprobacion", "comprometido"), 0.0)
            )
            task.almx_ops_cuadrilla = data.get(("cuadrilla", "ejercido"), 0.0)
            task.almx_alm_material = data.get(("almacen", "ejercido"), 0.0)
            task.almx_alm_sin_costo = n_zero
            task.almx_fin_ejercido = data.get(("aprobacion", "ejercido"), 0.0)
            task.almx_fin_comprometido = data.get(("aprobacion", "comprometido"), 0.0)
            task.almx_dir_sobregiros = n_over

    # ------------------------------------------------------------------
    def _almx_check_area_access(self, vals):
        """Candado real: cada área solo puede escribir los campos de su bloque."""
        if self.env.su or self.env.user.has_group("base.group_system"):
            return
        for area, fnames in AREA_FIELDS.items():
            touched = [f for f in fnames if f in vals]
            if touched and not self.env.user.has_group(AREA_GROUP[area]):
                labels = ", ".join(self._fields[f].string for f in touched)
                raise AccessError(
                    f"Solo el área de {AREA_LABEL[area]} puede modificar: {labels}."
                )

    def write(self, vals):
        self._almx_check_area_access(vals)
        return super().write(vals)

    def almx_get_disponible(self):
        """Disponible del proyecto sin depender de los permisos del usuario."""
        self.ensure_one()
        return self.sudo().almx_disponible

    def action_almx_open_expediente(self):
        self.ensure_one()
        view = self.env.ref("almx_project_cost.view_almx_expediente_form")
        return {
            "type": "ir.actions.act_window",
            "name": "Expediente del proyecto",
            "res_model": "project.task",
            "res_id": self.id,
            "view_mode": "form",
            "views": [(view.id, "form")],
            "target": "current",
        }

    def action_almx_open_cost_lines(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "almx_project_cost.action_almx_cost_lines"
        )
        action["name"] = f"Movimientos · {self.display_name}"
        action["domain"] = [("task_id", "=", self.id)]
        action["context"] = {"search_default_group_category": 1}
        return action
