from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_env: str = "local"
    app_log_level: str = "INFO"

    # Storage
    storage_root: str = "./storage"
    max_upload_mb: int = 50

    # MySQL
    db_host: str = "localhost"
    db_port: int = 3308
    db_name: str = "csv_assessment"
    db_user: str = "root"
    db_password: str = "2002"
    db_pool_size: int = 10
    db_pool_recycle: int = 3600

    # LLM — set LLM_PROVIDER to: gemini | groq | ollama | anthropic
    llm_provider: str = "gemini"

    # Google Gemini (FREE) — key from https://aistudio.google.com
    google_api_key: str = ""
    llm_model_primary: str = "gemini-2.5-flash"
    llm_model_fast: str = "gemini-2.0-flash-lite"

    # Groq (FREE) — key from https://console.groq.com
    groq_api_key: str = ""

    # Ollama (FREE, local) — https://ollama.com  |  run: ollama pull llama3.2
    ollama_base_url: str = "http://localhost:11434"

    # Anthropic (paid, optional upgrade path)
    anthropic_api_key: str = ""

    llm_max_tokens: int = 4096
    llm_timeout_s: int = 60

    # OCR
    tesseract_cmd: str = "tesseract"
    poppler_path: str = ""
    ocr_min_chars_per_page: int = 50

    # Pipeline
    pipeline_max_concurrent_questions: int = 8
    pipeline_retry_attempts: int = 3

    @property
    def db_url_async(self) -> str:
        return (
            f"mysql+aiomysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            "?charset=utf8mb4"
        )

    @property
    def db_url_sync(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            "?charset=utf8mb4"
        )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def storage_path(self) -> Path:
        return Path(self.storage_root)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
