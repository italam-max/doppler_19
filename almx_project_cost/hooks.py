import logging
import re

_logger = logging.getLogger(__name__)

# Proyectos (tableros) que arrancan con estado de cuenta
PROJECTS = ["Instalaciones"]

# Categorías de Aprobaciones que exigen proyecto: (operador, valor, categoría de costo por defecto)
CATEGORIES = [
    ("=ilike", "Solicitud de Pago (Operaciones)", False),
    ("=ilike", "Solicitud de Pago Urgente (Operaciones)", False),
    ("=ilike", "Solicitud Viaje de Negocios (Operaciones)", "viaticos"),
    ("ilike", "Vales de operaciones", "viaticos"),
    ("=ilike", "Dispersión gasolina operaciones", "transporte"),
]

# SO dentro del nombre de la tarea: SO60394-..., SO 60394 / ..., EN-1-57730-A-MR ...
SO_IN_NAME = re.compile(r"(?:SO\s?-?\s?)?(?<!\d)(\d{5})(?!\d)", re.IGNORECASE)


def post_init_hook(env):
    projects = env["project.project"].with_context(active_test=False).search(
        [("name", "in", PROJECTS)]
    )
    projects.write({"almx_cost_enabled": True})

    Category = env["approval.category"].with_context(active_test=False)
    for operator, value, default in CATEGORIES:
        categories = Category.search([("name", operator, value)])
        categories.write({
            "almx_requires_project": True,
            "almx_default_cost_category": default,
        })

    # Tareas principales sin SO: se intenta recuperar la SO desde el nombre
    tasks = env["project.task"].with_context(
        active_test=False, tracking_disable=True, mail_notrack=True,
    ).search([
        ("project_id", "in", projects.ids),
        ("parent_id", "=", False),
        ("almx_main_so_id", "=", False),
    ])
    SaleOrder = env["sale.order"]
    linked = 0
    for task in tasks:
        match = SO_IN_NAME.search(task.name or "")
        if not match:
            continue
        so = SaleOrder.search(
            [("name", "=", f"SO{match.group(1)}"), ("state", "!=", "cancel")], limit=1,
        )
        if so:
            task.almx_main_so_id = so
            linked += 1
    _logger.info(
        "almx_project_cost: %s proyecto(s) habilitado(s); %s de %s tareas sin SO ligadas por nombre",
        len(projects), linked, len(tasks),
    )
