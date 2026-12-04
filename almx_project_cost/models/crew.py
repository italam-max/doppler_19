from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    almx_daily_cost = fields.Float(
        string="Costo por día (proyectos)", digits=(16, 2),
        groups="hr.group_hr_user,almx_project_cost.group_area_direccion",
        help="Costo diario con el que se carga la cuadrilla propia a los proyectos. "
        "Solo lo ven RH y Dirección.",
    )


class AlmxProjectCrewLine(models.Model):
    _name = "almx.project.crew.line"
    _description = "Cuadrilla propia asignada a un proyecto"
    _order = "date_start desc, id desc"

    task_id = fields.Many2one(
        "project.task", string="Proyecto", required=True, ondelete="cascade", index=True,
    )
    employee_id = fields.Many2one("hr.employee.public", string="Persona", required=True)
    date_start = fields.Date(string="Desde", required=True, default=fields.Date.context_today)
    days = fields.Float(string="Días", required=True, default=1.0)
    note = fields.Char(string="Actividad")
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    amount = fields.Monetary(
        string="Costo", currency_field="currency_id",
        compute="_compute_amount", store=True,
        help="Días × costo por día de la persona al momento de capturarlo.",
    )

    @api.depends("employee_id", "days")
    def _compute_amount(self):
        Employee = self.env["hr.employee"].sudo()
        for line in self:
            daily = Employee.browse(line.employee_id.id).almx_daily_cost if line.employee_id else 0.0
            line.amount = (line.days or 0.0) * (daily or 0.0)

    @api.constrains("days")
    def _check_days(self):
        for line in self:
            if line.days <= 0:
                raise ValidationError("Los días de cuadrilla deben ser mayores a cero.")
