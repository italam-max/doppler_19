import logging

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_amount

from .common import COST_CATEGORIES

_logger = logging.getLogger(__name__)

OVERRUN_GROUP = "almx_project_cost.group_overrun_approver"


class ApprovalCategory(models.Model):
    _inherit = "approval.category"

    almx_requires_project = fields.Boolean(
        string="Requiere proyecto",
        help="Las solicitudes de esta categoría deben indicar el proyecto "
        "(tarea de Instalaciones) y entran a su estado de cuenta.",
    )
    almx_default_cost_category = fields.Selection(
        COST_CATEGORIES, string="Categoría de costo por defecto",
    )


class ApprovalRequest(models.Model):
    _inherit = "approval.request"

    almx_requires_project = fields.Boolean(related="category_id.almx_requires_project")
    almx_task_id = fields.Many2one(
        "project.task", string="Proyecto", index=True, tracking=True, copy=False,
        domain="[('almx_cost_enabled', '=', True), ('parent_id', '=', False)]",
        help="Proyecto al que se carga el gasto (tarea de Instalaciones).",
    )
    almx_main_so_id = fields.Many2one(
        related="almx_task_id.almx_main_so_id", string="SO del proyecto",
    )
    almx_cost_category = fields.Selection(
        COST_CATEGORIES, string="Categoría de costo",
        compute="_compute_almx_cost_category", store=True, readonly=False,
        tracking=True,
    )
    almx_overrun = fields.Boolean(
        string="Rebasa el disponible", readonly=True, copy=False, tracking=True,
    )

    @api.depends("category_id")
    def _compute_almx_cost_category(self):
        for req in self:
            req.almx_cost_category = (
                req.almx_cost_category or req.category_id.almx_default_cost_category
            )

    def _almx_check_project(self):
        for req in self:
            if not req.almx_requires_project:
                continue
            if not req.almx_task_id:
                raise UserError(
                    f"La solicitud «{req.name}» requiere el Proyecto al que se carga el gasto."
                )
            if not req.almx_cost_category:
                raise UserError(
                    f"La solicitud «{req.name}» requiere la Categoría de costo."
                )

    def _almx_flag_overrun(self, disponible):
        """Marca el sobregiro, deja la alerta en el chatter y agrega a Dirección como aprobador obligatorio."""
        self.ensure_one()
        currency = self.company_id.currency_id or self.env.company.currency_id
        approvers = self.env.ref(OVERRUN_GROUP).sudo().all_user_ids.filtered("active")
        new_users = approvers - self.approver_ids.user_id
        if new_users:
            self.env["approval.approver"].sudo().create([
                {"request_id": self.id, "user_id": user.id, "required": True}
                for user in new_users
            ])
        elif not approvers:
            _logger.warning(
                "almx_project_cost: sobregiro en %s pero el grupo %s no tiene usuarios",
                self.name, OVERRUN_GROUP,
            )
        self.sudo().almx_overrun = True
        body = (
            f"⚠️ Sobregiro: el monto {format_amount(self.env, self.amount, currency)} "
            f"rebasa el disponible de {format_amount(self.env, disponible, currency)} "
            f"del proyecto {self.almx_task_id.sudo().display_name}. "
            "Requiere aprobación de Dirección."
        )
        self.sudo().message_post(body=body, subtype_xmlid="mail.mt_note")

    def action_confirm(self):
        self._almx_check_project()
        for req in self:
            if req.almx_overrun:
                req.sudo().almx_overrun = False
            if req.almx_task_id and req.amount > 0:
                disponible = req.almx_task_id.almx_get_disponible()
                if req.amount > disponible:
                    req._almx_flag_overrun(disponible)
        return super().action_confirm()
