CREATE OR REPLACE VIEW v_ventas_detalladas AS
SELECT
    p.pedido_id,
    p.fecha_pedido::DATE AS fecha_pedido,
    EXTRACT(YEAR FROM p.fecha_pedido)::INT AS anio,
    EXTRACT(MONTH FROM p.fecha_pedido)::INT AS mes,
    p.estado AS estado_pedido,
    p.canal_venta,
    c.cliente_id,
    c.nombre AS cliente_nombre,
    c.ciudad AS cliente_ciudad,
    c.segmento AS cliente_segmento,
    pr.producto_id,
    pr.sku,
    pr.nombre AS producto_nombre,
    pr.categoria,
    dp.cantidad,
    dp.precio_aplicado,
    dp.descuento_pct,
    ROUND(dp.cantidad * dp.precio_aplicado * (1 - dp.descuento_pct / 100.0), 2) AS ingresos_netos,
    ROUND(dp.cantidad * (dp.precio_aplicado * (1 - dp.descuento_pct / 100.0) - pr.coste_unitario), 2) AS beneficio_bruto
FROM pedidos p
JOIN clientes c ON p.cliente_id = c.cliente_id
JOIN detalle_pedidos dp ON p.pedido_id = dp.pedido_id
JOIN productos pr ON dp.producto_id = pr.producto_id;

CREATE OR REPLACE VIEW v_rendimiento_logistico AS
SELECT
    e.envio_id,
    e.pedido_id,
    p.fecha_pedido::DATE AS fecha_pedido,
    a.nombre AS almacen_origen,
    a.ciudad AS almacen_ciudad,
    c.ciudad AS destino_ciudad,
    e.transportista,
    e.fecha_salida::DATE AS fecha_salida,
    e.fecha_entrega_estimada,
    e.fecha_entrega_real,
    e.estado_envio,
    e.coste_envio,
    CASE
        WHEN e.fecha_entrega_real IS NOT NULL
        THEN (e.fecha_entrega_real - e.fecha_entrega_estimada)
        ELSE NULL
    END AS dias_retraso,
    CASE
        WHEN e.fecha_entrega_real IS NOT NULL AND e.fecha_entrega_real <= e.fecha_entrega_estimada
        THEN TRUE
        WHEN e.fecha_entrega_real IS NOT NULL
        THEN FALSE
        ELSE NULL
    END AS entregado_a_tiempo
FROM envios e
JOIN pedidos p ON e.pedido_id = p.pedido_id
JOIN clientes c ON p.cliente_id = c.cliente_id
JOIN almacenes a ON e.almacen_origen_id = a.almacen_id;

CREATE OR REPLACE VIEW v_analisis_devoluciones AS
SELECT
    d.devolucion_id,
    d.fecha_devolucion,
    d.motivo,
    d.estado_reembolso,
    d.importe_reembolsado,
    p.pedido_id,
    p.fecha_pedido::DATE AS fecha_pedido,
    (d.fecha_devolucion - p.fecha_pedido::DATE) AS dias_hasta_devolucion,
    pr.nombre AS producto_nombre,
    pr.categoria,
    dp.cantidad AS cantidad_comprada,
    c.ciudad AS cliente_ciudad,
    c.segmento AS cliente_segmento
FROM devoluciones d
JOIN detalle_pedidos dp ON d.detalle_id = dp.detalle_id
JOIN pedidos p ON dp.pedido_id = p.pedido_id
JOIN productos pr ON dp.producto_id = pr.producto_id
JOIN clientes c ON p.cliente_id = c.cliente_id;

DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'ai_readonly') THEN CREATE ROLE ai_readonly LOGIN PASSWORD 'readonly_secret_2026'; END IF; END $$;

REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM ai_readonly;
GRANT USAGE ON SCHEMA public TO ai_readonly;
GRANT SELECT ON v_ventas_detalladas, v_rendimiento_logistico, v_analisis_devoluciones TO ai_readonly;
