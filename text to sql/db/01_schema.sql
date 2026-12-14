CREATE TABLE almacenes (
    almacen_id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    ciudad VARCHAR(80) NOT NULL,
    comunidad_autonoma VARCHAR(80) NOT NULL,
    capacidad_maxima INT NOT NULL CHECK (capacidad_maxima > 0)
);

CREATE TABLE clientes (
    cliente_id SERIAL PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    ciudad VARCHAR(80) NOT NULL,
    segmento VARCHAR(30) NOT NULL CHECK (segmento IN ('Particular', 'Empresa', 'VIP')),
    fecha_registro DATE NOT NULL
);

CREATE TABLE productos (
    producto_id SERIAL PRIMARY KEY,
    sku VARCHAR(30) NOT NULL UNIQUE,
    nombre VARCHAR(150) NOT NULL,
    categoria VARCHAR(60) NOT NULL,
    precio_unitario NUMERIC(10, 2) NOT NULL CHECK (precio_unitario > 0),
    coste_unitario NUMERIC(10, 2) NOT NULL CHECK (coste_unitario >= 0)
);

CREATE TABLE pedidos (
    pedido_id SERIAL PRIMARY KEY,
    cliente_id INT NOT NULL REFERENCES clientes(cliente_id),
    fecha_pedido TIMESTAMP NOT NULL,
    estado VARCHAR(30) NOT NULL CHECK (estado IN ('Completado', 'Enviado', 'Procesando', 'Cancelado')),
    canal_venta VARCHAR(30) NOT NULL CHECK (canal_venta IN ('Web', 'App Móvil', 'Marketplace'))
);

CREATE TABLE detalle_pedidos (
    detalle_id SERIAL PRIMARY KEY,
    pedido_id INT NOT NULL REFERENCES pedidos(pedido_id) ON DELETE CASCADE,
    producto_id INT NOT NULL REFERENCES productos(producto_id),
    cantidad INT NOT NULL CHECK (cantidad > 0),
    precio_aplicado NUMERIC(10, 2) NOT NULL CHECK (precio_aplicado >= 0),
    descuento_pct NUMERIC(5, 2) NOT NULL DEFAULT 0 CHECK (descuento_pct BETWEEN 0 AND 100)
);

CREATE TABLE envios (
    envio_id SERIAL PRIMARY KEY,
    pedido_id INT NOT NULL UNIQUE REFERENCES pedidos(pedido_id) ON DELETE CASCADE,
    almacen_origen_id INT NOT NULL REFERENCES almacenes(almacen_id),
    transportista VARCHAR(50) NOT NULL,
    fecha_salida TIMESTAMP NOT NULL,
    fecha_entrega_estimada DATE NOT NULL,
    fecha_entrega_real DATE,
    estado_envio VARCHAR(30) NOT NULL CHECK (estado_envio IN ('Entregado', 'En tránsito', 'Incidencia', 'Devuelto')),
    coste_envio NUMERIC(8, 2) NOT NULL CHECK (coste_envio >= 0)
);

CREATE TABLE devoluciones (
    devolucion_id SERIAL PRIMARY KEY,
    detalle_id INT NOT NULL UNIQUE REFERENCES detalle_pedidos(detalle_id) ON DELETE CASCADE,
    fecha_devolucion DATE NOT NULL,
    motivo VARCHAR(100) NOT NULL,
    estado_reembolso VARCHAR(30) NOT NULL CHECK (estado_reembolso IN ('Aprobado', 'Pendiente', 'Rechazado')),
    importe_reembolsado NUMERIC(10, 2) NOT NULL CHECK (importe_reembolsado >= 0)
);

CREATE INDEX idx_pedidos_fecha ON pedidos(fecha_pedido);
CREATE INDEX idx_pedidos_cliente ON pedidos(cliente_id);
CREATE INDEX idx_detalle_pedido ON detalle_pedidos(pedido_id);
CREATE INDEX idx_detalle_producto ON detalle_pedidos(producto_id);
CREATE INDEX idx_envios_almacen ON envios(almacen_origen_id);
CREATE INDEX idx_envios_transportista ON envios(transportista);
CREATE INDEX idx_devoluciones_fecha ON devoluciones(fecha_devolucion);
