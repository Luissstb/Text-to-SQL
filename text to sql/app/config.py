from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_readonly_url: str = "postgresql://ai_readonly:readonly_secret_2026@db:5432/analytics_db"
    llm_base_url: str = "http://host.docker.internal:11434/v1"
    llm_api_key: str = "ollama"
    llm_model: str = "qwen2.5-coder:7b"
    max_rows: int = 100
    max_retries: int = 2

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
