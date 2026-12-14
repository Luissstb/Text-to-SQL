import time
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
import psycopg

from app.config import settings
from app.database import check_database_health, execute_readonly_query, get_schema_description
from app.llm_service import generate_sql_query, summarize_results
from app.sql_validator import SQLSecurityError, SQLSyntaxError, validate_and_sanitize_sql

app = FastAPI(
    title="Text-to-SQL Analytics Engine",
    description="Motor analítico seguro en lenguaje natural sobre PostgreSQL.",
    version="1.1.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=5, max_length=500)
    include_summary: bool = Field(default=True)


class AskResponse(BaseModel):
    question: str
    sql: str
    row_count: int
    data: list[dict[str, Any]]
    summary: str | None
    attempts: int
    execution_time_ms: float


@app.get("/", response_class=HTMLResponse)
def web_interface():
    html_path = Path(__file__).parent / "ui.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.get("/health")
def health_check():
    db_ok = check_database_health()
    return {
        "status": "ok" if db_ok else "degraded",
        "database_readonly_connected": db_ok,
        "llm_provider_url": settings.llm_base_url,
        "llm_model": settings.llm_model,
    }


@app.get("/schema")
def read_schema():
    try:
        return {"schema": get_schema_description()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo leer el esquema: {exc}") from exc


@app.post("/ask", response_model=AskResponse)
def ask_database(payload: AskRequest):
    start_time = time.perf_counter()
    try:
        schema_context = get_schema_description()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Error conectando con PostgreSQL: {exc}") from exc

    previous_sql: str | None = None
    error_feedback: str | None = None
    sanitized_sql: str = ""
    rows: list[dict[str, Any]] = []
    attempts = 0

    for attempt in range(1, settings.max_retries + 2):
        attempts = attempt
        try:
            raw_sql = generate_sql_query(
                question=payload.question,
                schema_context=schema_context,
                previous_sql=previous_sql,
                error_feedback=error_feedback,
            )
            previous_sql = raw_sql
            sanitized_sql = validate_and_sanitize_sql(raw_sql, max_rows=settings.max_rows)
            rows = execute_readonly_query(sanitized_sql)
            break
        except SQLSecurityError as sec_exc:
            raise HTTPException(
                status_code=403,
                detail={
                    "message": "Consulta rechazada por política de seguridad.",
                    "blocked_sql": previous_sql,
                    "reason": str(sec_exc),
                },
            ) from sec_exc
        except (SQLSyntaxError, psycopg.Error) as exc:
            error_feedback = str(exc)
            if attempt > settings.max_retries:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "message": "No se pudo generar una consulta SQL válida tras varios intentos.",
                        "last_sql": previous_sql,
                        "error": error_feedback,
                    },
                ) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Error inesperado: {exc}") from exc

    summary = None
    if payload.include_summary:
        try:
            summary = summarize_results(payload.question, sanitized_sql, rows)
        except Exception:
            summary = "Resumen no disponible."

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
    return AskResponse(
        question=payload.question,
        sql=sanitized_sql,
        row_count=len(rows),
        data=rows,
        summary=summary,
        attempts=attempts,
        execution_time_ms=elapsed_ms,
    )
