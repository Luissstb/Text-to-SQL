import pytest
from app.sql_validator import SQLSecurityError, SQLSyntaxError, validate_and_sanitize_sql


def test_allows_valid_select_and_injects_limit():
    sql = "SELECT categoria, SUM(ingresos_netos) FROM v_ventas_detalladas GROUP BY categoria"
    sanitized = validate_and_sanitize_sql(sql, max_rows=100)
    assert "LIMIT 100" in sanitized.upper()


def test_clamps_excessive_limit():
    sql = "SELECT * FROM v_rendimiento_logistico LIMIT 5000"
    sanitized = validate_and_sanitize_sql(sql, max_rows=100)
    assert "LIMIT 100" in sanitized.upper()
    assert "5000" not in sanitized


@pytest.mark.parametrize("malicious_sql", [
    "DELETE FROM pedidos WHERE estado = 'Cancelado'",
    "DROP TABLE v_ventas_detalladas",
    "UPDATE productos SET precio_unitario = 0",
    "INSERT INTO almacenes (nombre) VALUES ('Fake')",
])
def test_blocks_dml_and_ddl(malicious_sql):
    with pytest.raises(SQLSecurityError):
        validate_and_sanitize_sql(malicious_sql)


def test_blocks_base_tables_and_system_catalogs():
    with pytest.raises(SQLSecurityError):
        validate_and_sanitize_sql("SELECT email FROM clientes")

    with pytest.raises(SQLSecurityError):
        validate_and_sanitize_sql("SELECT * FROM pg_catalog.pg_user")


def test_blocks_dangerous_functions_and_stacked_queries():
    with pytest.raises(SQLSecurityError):
        validate_and_sanitize_sql("SELECT pg_sleep(10) FROM v_ventas_detalladas")

    with pytest.raises(SQLSecurityError):
        validate_and_sanitize_sql("SELECT * FROM v_ventas_detalladas; DROP TABLE pedidos;")


def test_raises_syntax_error_on_invalid_sql():
    with pytest.raises(SQLSyntaxError):
        validate_and_sanitize_sql("SELECT FROM WHERE ???")
