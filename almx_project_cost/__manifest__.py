{
    "name": "Alamex - Estado de cuenta por proyecto",
    "version": "19.0.1.0.0",
    "category": "Services/Project",
    "summary": "Libro de costos por proyecto de Instalaciones: venta (SO principal) vs. gastos de Aprobaciones, con alerta de sobregiro",
    "description": """
Estado de cuenta por proyecto (fase 1)
======================================
* Llave del proyecto: tarea de Instalaciones + SO principal (editable).
* Campo Proyecto y categoría de costo en las solicitudes de Aprobaciones.
* Libro de costos (vista SQL): comprometido (enviada) y ejercido (aprobada).
* Estado de cuenta en la tarea: Venta - Ejercido - Comprometido = Disponible, con semáforo.
* Sobregiro: alerta en el chatter + aprobación obligatoria de Dirección.
""",
    "author": "Alamex - TDI",
    "license": "LGPL-3",
    "depends": ["project", "sale_project", "approvals"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/cost_line_views.xml",
        "views/project_views.xml",
        "views/approval_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
}
