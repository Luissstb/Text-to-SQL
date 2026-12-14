import sqlglot
from sqlglot import exp

ALLOWED_VIEWS = {
    "v_ventas_detalladas",
    "v_rendimiento_logistico",
    "v_analisis_devoluciones",
}

FORBIDDEN_FUNCTIONS = {
    "pg_sleep", "pg_read_file", "pg_read_binary_file", "pg_ls_dir",
    "pg_stat_file", "lo_import", "lo_export", "dblink", "dblink_exec", "query_to_xml",
}


class SQLSecurityError(Exception):
    """Violación de política de seguridad (DML/DDL, tablas no autorizadas o funciones del sistema)."""


class SQLSyntaxError(Exception):
    """Error sintáctico corregible mediante el bucle de autocorrección."""


def validate_and_sanitize_sql(raw_sql: str, max_rows: int = 100) -> str:
    if not raw_sql or not raw_sql.strip():
        raise SQLSyntaxError("La consulta SQL generada está vacía.")

    try:
        statements = sqlglot.parse(raw_sql, read="postgres")
    except sqlglot.errors.ParseError as exc:
        raise SQLSyntaxError(f"Error de sintaxis SQL en PostgreSQL: {exc}") from exc

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise SQLSecurityError("Solo se permite ejecutar una única sentencia SQL por petición.")

    stmt = statements[0]
    if not isinstance(stmt, (exp.Select, exp.Union)):
        raise SQLSecurityError(
            f"Operación bloqueada ({type(stmt).__name__}). Este motor es estrictamente de solo lectura (SELECT)."
        )

    cte_names = {cte.alias_or_name.lower() for cte in stmt.find_all(exp.CTE) if cte.alias_or_name}

    for table in stmt.find_all(exp.Table):
        schema_name = (table.db or "").lower()
        table_name = (table.name or "").lower()
        if schema_name and schema_name != "public":
            raise SQLSecurityError(f"Acceso denegado al esquema '{schema_name}'.")
        if table_name not in ALLOWED_VIEWS and table_name not in cte_names:
            raise SQLSecurityError(
                f"Acceso denegado a '{table_name}'. Solo se permiten las vistas: {sorted(ALLOWED_VIEWS)}."
            )

    for func in stmt.find_all((exp.Func, exp.Anonymous)):
        func_name = (func.name or "").lower()
        if func_name in FORBIDDEN_FUNCTIONS or func_name.startswith("pg_"):
            raise SQLSecurityError(f"Función del sistema bloqueada: '{func_name}'.")

    existing_limit = stmt.args.get("limit")
    if existing_limit is None:
        stmt = stmt.limit(max_rows)
    else:
        limit_expr = existing_limit.expression
        if isinstance(limit_expr, exp.Literal) and limit_expr.is_int and int(limit_expr.this) > max_rows:
            stmt = stmt.limit(max_rows)

    return stmt.sql(dialect="postgres")
