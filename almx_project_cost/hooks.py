import logging
import re

_logger = logging.getLogger(__name__)

# Proyectos (tableros) que arrancan con estado de cuenta
PROJECTS = ["Instalaciones"]

# Categorías de Aprobaciones que exigen proyecto (nombre exacto en es_MX) -> categoría de costo por defecto.
# Los nombres son traducibles y algunas categorías copiadas conservan una traducción en_US
# equivocada, por eso se compara contra el nombre en español y de forma exacta.
CATEGORIES = {
    "solicitud de pago (operaciones)": False,
    "solicitud de pago urgente (operaciones)": False,
    "solicitud viaje de negocios (operaciones)": "viaticos",
    "solicitud de vales de operaciones ( azul y rosa)": "viaticos",
    "dispersión gasolina operaciones": "transporte",
}


def _norm(name):
    return " ".join((name or "").split()).lower()

# SO dentro del nombre de la tarea: SO60394-..., SO 60394 / ..., EN-1-57730-A-MR ...
SO_IN_NAME = re.compile(r"(?:SO\s?-?\s?)?(?<!\d)(\d{5})(?!\d)", re.IGNORECASE)


def post_init_hook(env):
    # Los nombres de categorías se comparan en español si el idioma está activo
    if env["res.lang"].search_count([("code", "=", "es_MX"), ("active", "=", True)]):
        env = env(context=dict(env.context, lang="es_MX"))
    projects = env["project.project"].with_context(active_test=False).search([]).filtered(
        lambda p: p.name in PROJECTS
    )
    projects.write({"almx_cost_enabled": True})

    wanted = {_norm(n): d for n, d in CATEGORIES.items()}
    for category in env["approval.category"].with_context(active_test=False).search([]):
        key = _norm(category.name)
        if key in wanted:
            category.write({
                "almx_requires_project": True,
                "almx_default_cost_category": wanted[key],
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
