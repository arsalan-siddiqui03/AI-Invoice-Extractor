from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "B2B Invoice & Challan Extractor"
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_API_KEY: str = "ollama"
    LLM_MODEL_NAME: str = "qwen2.5:3b"

    DATABASE_URL="postgresql://neondb_owner:npg_1LHdIcmTMN9t@ep-autumn-river-bnq1b9v2-pooler.c-10.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

    EXCEL_FILE_PATH: str = "./exports/extracted_invoices.xlsx"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

# Ensure exports directory exists on startup
Path("./exports").mkdir(parents=True, exist_ok=True)
