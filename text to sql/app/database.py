from typing import Any
import psycopg
from psycopg.rows import dict_row
from app.config import settings
from app.sql_validator import ALLOWED_VIEWS


def execute_readonly_query(sql: str) -> list[dict[str, Any]]:
    with psycopg.connect(
        settings.db_readonly_url,
        row_factory=dict_row,
        options="-c default_transaction_read_only=on -c statement_timeout=5000",
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return [dict(row) for row in cur.fetchall()]


def check_database_health() -> bool:
    try:
        with psycopg.connect(settings.db_readonly_url, connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                return cur.fetchone() is not None
    except Exception:
        return False


def get_schema_description() -> str:
    query = """
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = ANY(%s)
        ORDER BY table_name, ordinal_position;
    """
    with psycopg.connect(settings.db_readonly_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(query, (list(ALLOWED_VIEWS),))
            rows = cur.fetchall()

    grouped: dict[str, list[str]] = {}
    for row in rows:
        grouped.setdefault(row["table_name"], []).append(
            f"  - {row['column_name']} ({row['data_type']})"
        )

    descriptions = {
        "v_ventas_detalladas": "Ventas por línea de pedido con cliente, producto, categoría, ingresos_netos y beneficio_bruto. Estados: 'Completado', 'Enviado', 'Procesando', 'Cancelado'. Canales: 'Web', 'App Móvil', 'Marketplace'. Segmentos: 'Particular', 'Empresa', 'VIP'.",
        "v_rendimiento_logistico": "Envíos por pedido con almacen_origen, transportista ('SEUR', 'DHL', 'Correos Express', 'MRW', 'GLS'), coste_envio, dias_retraso (entero, >0 indica retraso) y entregado_a_tiempo (booleano).",
        "v_analisis_devoluciones": "Devoluciones registradas con motivo, estado_reembolso ('Aprobado', 'Pendiente', 'Rechazado'), importe_reembolsado, dias_hasta_devolucion, producto_nombre, categoria y cliente_segmento.",
    }

    sections = []
    for view_name, cols in grouped.items():
        desc = descriptions.get(view_name, "")
        sections.append(f"VISTA: {view_name}\nDescripción: {desc}\nColumnas:\n" + "\n".join(cols))

    return "\n\n".join(sections)
