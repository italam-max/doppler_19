COST_CATEGORIES = [
    ("mano_obra", "Mano de obra"),
    ("viaticos", "Viáticos"),
    ("transporte", "Transporte"),
    ("material", "Material"),
    ("equipo", "Equipo"),
    ("otros", "Otros"),
]

COST_STATES = [
    ("comprometido", "Comprometido"),
    ("ejercido", "Ejercido"),
]

COST_SOURCES = [
    ("aprobacion", "Aprobación"),
    ("almacen", "Salida de almacén"),
    ("compra", "Compra"),
    ("cuadrilla", "Cuadrilla propia"),
    ("comprobacion", "Comprobación"),
    ("manual", "Cargo manual"),
]

# Umbrales del semáforo (fracción consumida de la venta)
SEMAFORO_AMARILLO = 0.70
SEMAFORO_ROJO = 0.90

# Áreas del expediente: cada una edita solo su bloque
AREAS = [
    ("ventas", "Ventas"),
    ("operaciones", "Operaciones"),
    ("compras", "Compras y Almacén"),
    ("finanzas", "Finanzas"),
    ("calidad", "Calidad"),
    ("direccion", "Dirección"),
]
AREA_LABEL = dict(AREAS)
AREA_GROUP = {code: f"almx_project_cost.group_area_{code}" for code, _label in AREAS}

# Campos que pertenecen a cada bloque (candado en servidor)
AREA_FIELDS = {
    "ventas": ["almx_main_so_id", "almx_ventas_notes"],
    "operaciones": ["almx_ops_progress", "almx_ops_notes", "almx_crew_line_ids"],
    "compras": ["almx_compras_notes"],
    "finanzas": ["almx_fin_notes"],
    "calidad": ["almx_quality_state", "almx_quality_date", "almx_quality_notes"],
    "direccion": ["almx_dir_notes"],
}

QUALITY_STATES = [
    ("pendiente", "Pendiente"),
    ("en_inspeccion", "En inspección"),
    ("observaciones", "Con observaciones"),
    ("liberado", "Liberado"),
]
