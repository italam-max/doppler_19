{
    "name": "Proyectos Alamex - Expediente y estado de cuenta",
    "version": "19.0.1.1.0",
    "category": "Services/Project",
    "summary": "Libro de costos por proyecto de Instalaciones: venta (SO principal) vs. gastos de Aprobaciones, con alerta de sobregiro",
    "description": """
Proyectos Alamex (MVP)
======================
* App propia: tablero de proyectos y expediente con un bloque por área (candado por área en servidor).
* Movimientos automáticos: Aprobaciones, salidas de almacén (OUT) al costo y cuadrilla propia.
* Llave del proyecto: tarea de Instalaciones + SO principal (editable).
* Campo Proyecto y categoría de costo en las solicitudes de Aprobaciones.
* Libro de costos (vista SQL): comprometido (enviada) y ejercido (aprobada).
* Estado de cuenta en la tarea: Venta - Ejercido - Comprometido = Disponible, con semáforo.
* Sobregiro: alerta en el chatter + aprobación obligatoria de Dirección.
""",
    "author": "Alamex - TDI",
    "license": "LGPL-3",
    "depends": ["project", "sale_project", "sale_stock", "approvals", "hr"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/cost_line_views.xml",
        "views/project_views.xml",
        "views/approval_views.xml",
        "views/menus.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
}
