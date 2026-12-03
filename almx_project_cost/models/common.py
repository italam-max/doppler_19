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
