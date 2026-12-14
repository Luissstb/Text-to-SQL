import json
import re
from typing import Any
from openai import OpenAI
from app.config import settings

client = OpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key)


def _extract_sql_from_response(content: str) -> str:
    content = content.strip()
    try:
        parsed = json.loads(content)
        if isinstance(parsed, dict) and "sql" in parsed:
            return str(parsed["sql"]).strip()
    except json.JSONDecodeError:
        pass

    json_match = re.search(r"\{.*\"sql\"\s*:\s*\".*?\".*\}", content, re.DOTALL)
    if json_match:
        try:
            return str(json.loads(json_match.group(0))["sql"]).strip()
        except Exception:
            pass

    sql_block = re.search(r"```(?:sql)?\s*(.*?)```", content, re.DOTALL | re.IGNORECASE)
    if sql_block:
        return sql_block.group(1).strip()

    return content


def generate_sql_query(
    question: str,
    schema_context: str,
    previous_sql: str | None = None,
    error_feedback: str | None = None,
) -> str:
    system_prompt = f"""Eres un ingeniero de datos experto en PostgreSQL.
Tu única tarea es traducir preguntas de negocio en español a una consulta SQL SELECT válida para PostgreSQL usando EXCLUSIVAMENTE las vistas descritas a continuación.

REGLAS ESTRICTAS:
1. Devuelve ÚNICAMENTE un objeto JSON válido con la clave "sql", por ejemplo: {{"sql": "SELECT ..."}}. No añadas explicaciones ni texto fuera del JSON.
2. Usa solo sintaxis válida de PostgreSQL (ej. CURRENT_DATE - INTERVAL '3 months', EXTRACT(YEAR FROM fecha), ILIKE para texto).
3. Consulta ÚNICAMENTE las vistas autorizadas: v_ventas_detalladas, v_rendimiento_logistico, v_analisis_devoluciones. NUNCA inventes tablas o columnas.
4. Usa alias claros en español para columnas calculadas.
5. Evita divisiones por cero usando NULLIF(denominador, 0).
6. Para análisis de ventas reales, filtra estado_pedido != 'Cancelado' salvo que la pregunta pida cancelaciones.

ESQUEMA DISPONIBLE:
{schema_context}
"""

    messages = [{"role": "system", "content": system_prompt}]

    if previous_sql and error_feedback:
        messages.append({
            "role": "user",
            "content": (
                f"Pregunta original: {question}\n\n"
                f"Generaste esta consulta SQL:\n{previous_sql}\n\n"
                f"Pero falló con el siguiente error:\n{error_feedback}\n\n"
                "Corrige la consulta SQL respetando estrictamente el esquema. Devuelve solo el JSON {\"sql\": \"...\"}."
            ),
        })
    else:
        messages.append({"role": "user", "content": question})

    response = client.chat.completions.create(
        model=settings.llm_model,
        messages=messages,
        temperature=0.0,
        response_format={"type": "json_object"},
    )
    return _extract_sql_from_response(response.choices[0].message.content or "")


def summarize_results(question: str, sql: str, rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "La consulta se ejecutó correctamente pero no devolvió registros para los criterios indicados."

    prompt = f"""Eres un analista de datos senior. Resume en español de forma clara, directa y profesional (máximo 3 frases) los resultados obtenidos para responder a la pregunta del usuario. Usa cifras exactas de los datos.

Pregunta: {question}
SQL: {sql}
Total filas: {len(rows)}
Muestra: {json.dumps(rows[:15], default=str, ensure_ascii=False)}
"""
    response = client.chat.completions.create(
        model=settings.llm_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return (response.choices[0].message.content or "").strip()
