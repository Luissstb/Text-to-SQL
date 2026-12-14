import os
import random
from datetime import datetime, timedelta
from faker import Faker
import psycopg

fake = Faker("es_ES")
random.seed(42)
Faker.seed(42)

DB_ADMIN_URL = os.getenv(
    "DB_ADMIN_URL",
    "postgresql://postgres:postgres_admin_2026@localhost:5432/analytics_db"
)

ALMACENES = [
    ("Hub Central Madrid", "Madrid", "Comunidad de Madrid", 50000),
    ("Centro Logístico Mediterráneo", "Barcelona", "Cataluña", 45000),
    ("Nodo Sur Sevilla", "Sevilla", "Andalucía", 30000),
    ("Plataforma Levante", "Valencia", "Comunidad Valenciana", 28000),
    ("Hub Norte Zaragoza", "Zaragoza", "Aragón", 35000),
]

CATEGORIAS_PRODUCTOS = {
    "Informática": [
        ("Portátil Ultrabook 14\"", 899.00, 620.00),
        ("Monitor IPS 27\" 4K", 349.00, 215.00),
        ("Teclado Mecánico Inalámbrico", 119.00, 58.00),
        ("Ratón Ergonómico Pro", 79.00, 34.00),
        ("Docking Station USB-C", 145.00, 72.00),
        ("SSD NVMe 2TB", 159.00, 95.00),
    ],
    "Electrónica": [
        ("Auriculares Cancelación Ruido", 229.00, 118.00),
        ("Smartwatch Deportivo GPS", 199.00, 105.00),
        ("Altavoz Bluetooth Portátil", 89.00, 41.00),
        ("Cámara Web 4K Streaming", 129.00, 64.00),
        ("Tablet 11\" 128GB", 379.00, 240.00),
    ],
    "Hogar": [
        ("Robot Aspirador Mapeo Láser", 329.00, 185.00),
        ("Cafetera Espresso Automática", 419.00, 245.00),
        ("Purificador de Aire HEPA", 179.00, 92.00),
        ("Freidora de Aire Dual 8L", 139.00, 68.00),
        ("Lámpara Escritorio LED Regulable", 49.00, 19.00),
    ],
    "Deporte": [
        ("Bicicleta Estática Plegable", 259.00, 140.00),
        ("Juego Mancuernas Ajustables 24kg", 169.00, 88.00),
        ("Esterilla Yoga Antideslizante", 39.00, 14.00),
        ("Banda Elástica Resistencia Pack", 29.00, 9.50),
    ],
    "Accesorios": [
        ("Mochila Antirrobo Portátil 15.6\"", 59.00, 24.00),
        ("Cargador Rápido GaN 100W", 54.00, 21.00),
        ("Soporte Aluminio Portátil", 35.00, 12.00),
        ("Hub USB-C 7 en 1", 45.00, 17.00),
    ],
}

CIUDADES_ESP = [
    "Madrid", "Barcelona", "Valencia", "Sevilla", "Zaragoza",
    "Málaga", "Murcia", "Bilbao", "Alicante", "Córdoba", "Valladolid", "Huelva"
]
TRANSPORTISTAS = ["SEUR", "DHL", "Correos Express", "MRW", "GLS"]
MOTIVOS_DEVOLUCION = [
    "Producto defectuoso",
    "No cumple expectativas",
    "Talla o modelo incorrecto",
    "Llegó con retraso",
    "Pedido duplicado por error",
]


def seed():
    print(f"Conectando a {DB_ADMIN_URL}...")
    with psycopg.connect(DB_ADMIN_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM pedidos;")
            if cur.fetchone()[0] > 0:
                print("La base de datos ya contiene registros. Omitiendo carga.")
                return

            print("Insertando almacenes y catálogo de productos...")
            cur.executemany(
                "INSERT INTO almacenes (nombre, ciudad, comunidad_autonoma, capacidad_maxima) VALUES (%s, %s, %s, %s);",
                ALMACENES,
            )

            productos_rows = []
            sku_idx = 1000
            for categoria, items in CATEGORIAS_PRODUCTOS.items():
                for nombre, precio, coste in items:
                    sku_idx += 1
                    productos_rows.append((f"SKU-{sku_idx}", nombre, categoria, precio, coste))

            cur.executemany(
                "INSERT INTO productos (sku, nombre, categoria, precio_unitario, coste_unitario) VALUES (%s, %s, %s, %s, %s);",
                productos_rows,
            )

            print("Generando 800 clientes...")
            hoy = datetime.now()
            hace_dos_anios = hoy - timedelta(days=730)
            clientes_rows = []
            for i in range(800):
                fecha_reg = fake.date_between(start_date=hace_dos_anios.date(), end_date=(hoy - timedelta(days=30)).date())
                segmento = random.choices(["Particular", "Empresa", "VIP"], weights=[0.70, 0.20, 0.10])[0]
                clientes_rows.append((
                    fake.name(),
                    f"cliente{i+1}_{fake.user_name()}@ejemplo.es",
                    random.choice(CIUDADES_ESP),
                    segmento,
                    fecha_reg,
                ))

            cur.executemany(
                "INSERT INTO clientes (nombre, email, ciudad, segmento, fecha_registro) VALUES (%s, %s, %s, %s, %s);",
                clientes_rows,
            )

            cur.execute("SELECT cliente_id, fecha_registro FROM clientes;")
            clientes_db = cur.fetchall()
            cur.execute("SELECT producto_id, precio_unitario, categoria FROM productos;")
            productos_db = cur.fetchall()
            cur.execute("SELECT almacen_id FROM almacenes;")
            almacen_ids = [r[0] for r in cur.fetchall()]

            print("Generando 4.500 pedidos, líneas, envíos y devoluciones...")
            inicio_pedidos = hoy - timedelta(days=540)
            pedidos_data = []
            for _ in range(4500):
                cliente_id, fecha_reg = random.choice(clientes_db)
                min_fecha = max(datetime.combine(fecha_reg, datetime.min.time()), inicio_pedidos)
                delta_segundos = int((hoy - min_fecha).total_seconds())
                fecha_pedido = min_fecha + timedelta(seconds=random.randint(0, max(delta_segundos, 3600)))
                if (hoy - fecha_pedido).days < 3:
                    estado = random.choices(["Procesando", "Enviado", "Completado"], weights=[0.4, 0.4, 0.2])[0]
                else:
                    estado = random.choices(["Completado", "Cancelado"], weights=[0.94, 0.06])[0]
                canal = random.choices(["Web", "App Móvil", "Marketplace"], weights=[0.55, 0.30, 0.15])[0]
                pedidos_data.append((cliente_id, fecha_pedido, estado, canal))

            cur.executemany(
                "INSERT INTO pedidos (cliente_id, fecha_pedido, estado, canal_venta) VALUES (%s, %s, %s, %s);",
                pedidos_data,
            )

            cur.execute("SELECT pedido_id, fecha_pedido, estado FROM pedidos;")
            pedidos_db = cur.fetchall()
            detalles_data = []
            envios_data = []

            for pedido_id, fecha_pedido, estado in pedidos_db:
                num_items = random.choices([1, 2, 3, 4], weights=[0.45, 0.32, 0.16, 0.07])[0]
                elegidos = random.sample(productos_db, k=num_items)
                for prod_id, precio, _ in elegidos:
                    cantidad = random.choices([1, 2, 3], weights=[0.78, 0.17, 0.05])[0]
                    descuento = random.choices([0, 5, 10, 15, 20], weights=[0.60, 0.15, 0.15, 0.07, 0.03])[0]
                    detalles_data.append((pedido_id, prod_id, cantidad, precio, descuento))

                if estado in ("Completado", "Enviado"):
                    almacen_id = random.choice(almacen_ids)
                    transportista = random.choice(TRANSPORTISTAS)
                    fecha_salida = fecha_pedido + timedelta(hours=random.randint(4, 36))
                    fecha_estimada = (fecha_salida + timedelta(days=random.randint(2, 4))).date()
                    coste_envio = round(random.uniform(3.90, 14.50), 2)
                    if estado == "Enviado":
                        fecha_real = None
                        estado_envio = "En tránsito"
                    else:
                        prob_retraso = 0.28 if transportista in ("GLS", "Correos Express") else 0.10
                        retraso = random.randint(1, 5) if random.random() < prob_retraso else random.randint(-1, 0)
                        fecha_real = fecha_estimada + timedelta(days=retraso)
                        estado_envio = "Entregado"
                    envios_data.append((
                        pedido_id, almacen_id, transportista, fecha_salida,
                        fecha_estimada, fecha_real, estado_envio, coste_envio
                    ))

            cur.executemany(
                "INSERT INTO detalle_pedidos (pedido_id, producto_id, cantidad, precio_aplicado, descuento_pct) VALUES (%s, %s, %s, %s, %s);",
                detalles_data,
            )
            cur.executemany(
                "INSERT INTO envios (pedido_id, almacen_origen_id, transportista, fecha_salida, fecha_entrega_estimada, fecha_entrega_real, estado_envio, coste_envio) VALUES (%s, %s, %s, %s, %s, %s, %s, %s);",
                envios_data,
            )

            cur.execute("""
                SELECT dp.detalle_id, p.fecha_pedido, pr.categoria,
                       ROUND(dp.cantidad * dp.precio_aplicado * (1 - dp.descuento_pct / 100.0), 2)
                FROM detalle_pedidos dp
                JOIN pedidos p ON dp.pedido_id = p.pedido_id
                JOIN productos pr ON dp.producto_id = pr.producto_id
                WHERE p.estado = 'Completado';
            """)
            devoluciones_data = []
            for detalle_id, fecha_pedido, categoria, total_linea in cur.fetchall():
                tasa_dev = 0.12 if categoria in ("Electrónica", "Informática") else 0.06
                if random.random() < tasa_dev:
                    fecha_dev = (fecha_pedido + timedelta(days=random.randint(2, 25))).date()
                    if fecha_dev <= hoy.date():
                        motivo = random.choice(MOTIVOS_DEVOLUCION)
                        estado_reemb = random.choices(["Aprobado", "Pendiente", "Rechazado"], weights=[0.80, 0.12, 0.08])[0]
                        importe = total_linea if estado_reemb != "Rechazado" else 0.00
                        devoluciones_data.append((detalle_id, fecha_dev, motivo, estado_reemb, importe))

            cur.executemany(
                "INSERT INTO devoluciones (detalle_id, fecha_devolucion, motivo, estado_reembolso, importe_reembolsado) VALUES (%s, %s, %s, %s, %s);",
                devoluciones_data,
            )
            conn.commit()
            print(f"Carga completada: {len(pedidos_data)} pedidos, {len(detalles_data)} líneas, {len(envios_data)} envíos y {len(devoluciones_data)} devoluciones.")


if __name__ == "__main__":
    seed()
