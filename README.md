# Motor Analítico Text-to-SQL Seguro (PostgreSQL + FastAPI + LLM)

Motor de consultas analíticas en lenguaje natural sobre un almacén de datos de **comercio electrónico y logística**, diseñado bajo principios de **defensa en profundidad**, privacidad del dato y validación sintáctica estricta.

## Arquitectura y Decisiones de Ingeniería

1. **Modelado Relacional y Capa Semántica (`PostgreSQL 16`):**
   - Esquema normalizado en 3FN con restricciones `CHECK` e índices en claves foráneas y fechas.
   - Exposición exclusiva de **vistas analíticas** (`v_ventas_detalladas`, `v_rendimiento_logistico`, `v_analisis_devoluciones`) que encapsulan los cruces complejos y métricas de negocio.
2. **Seguridad en Tres Capas (Defensa en Profundidad):**
   - **Validación AST (`sqlglot`):** Analiza el árbol sintáctico antes de tocar la base de datos. Bloquea sentencias DDL/DML (`HTTP 403` inmediato), prohíbe funciones del sistema (`pg_sleep`, `pg_read_file`), restringe las tablas a una lista blanca de vistas e inyecta `LIMIT 100` automáticamente.
   - **Principio de Mínimo Privilegio:** La API conecta mediante el rol `ai_readonly`, sin permisos sobre las tablas base y con `GRANT SELECT` exclusivo sobre las vistas.
   - **Aislamiento de Sesión:** Cada conexión fuerza `default_transaction_read_only = on` y `statement_timeout = 5000ms`.
3. **Bucle de Autocorrección (*Self-Correction*):**
   - Ante errores sintácticos o de columna, el backend captura la excepción de PostgreSQL y reenvía el error exacto al LLM para corregir la consulta automáticamente.
4. **Proveedor LLM Desacoplado (Local o Nube):**
   - Utiliza el cliente estándar compatible con OpenAI, permitiendo alternar entre modelos locales (*on-premise* con Ollama) y proveedores cloud mediante variables de entorno en `.env`, sin modificar el código.

## Modelo Entidad-Relación

![Modelo Entidad-Relación]([db/diagrama_er.png](https://github.com/Luissstb/Text-to-SQL/blob/main/text%20to%20sql/db/diagrama_er.png))

## Puesta en Marcha

1. Crea el archivo de configuración a partir de la plantilla:

       cp .env.example .env

2. Configura el proveedor del modelo de lenguaje en `.env` según el entorno deseado:

   - **Opción A — Ejecución 100 % Local con Ollama (privacidad total, sin envío de esquemas a terceros):**
     Instala Ollama en el equipo anfitrión, descarga el modelo (`ollama pull qwen2.5-coder:7b`) y deja los valores por defecto en `.env`:

         LLM_BASE_URL=http://host.docker.internal:11434/v1
         LLM_API_KEY=ollama
         LLM_MODEL=qwen2.5-coder:7b

   - **Opción B — Ejecución en la Nube (sin requisitos de GPU local):**
     Sustituye las variables en `.env` por las credenciales de cualquier proveedor compatible con la API de OpenAI (por ejemplo, Groq, OpenAI o Google Gemini):

         # Ejemplo con Groq
         LLM_BASE_URL=https://api.groq.com/openai/v1
         LLM_API_KEY=tu_api_key
         LLM_MODEL=llama-3.3-70b-versatile

         # Ejemplo con Google Gemini
         LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
         LLM_API_KEY=tu_api_key
         LLM_MODEL=gemini-2.5-flash

3. Levanta los servicios con Docker Compose y puebla la base de datos (+13.000 registros sintéticos):

       docker compose up -d --build
       docker compose exec api python scripts/seed_data.py

4. Abre la interfaz web en `http://localhost:8000` para realizar consultas en lenguaje natural.

## Ejemplos de Consultas Soportadas

- *"¿Qué categoría tuvo más ingresos netos y mayor beneficio bruto en los últimos 3 meses?"*
- *"¿Qué transportista tiene peor porcentaje de entregas a tiempo y cuál es su retraso medio en días?"*
- *"¿Cuáles son los 5 productos con mayor importe reembolsado por devoluciones aprobadas?"*
