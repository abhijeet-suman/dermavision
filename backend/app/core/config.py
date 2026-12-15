from pathlib import Path, PureWindowsPath
from typing import List, Optional
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BASE_DIR.parent
STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
WOUND_UPLOADS_DIR = STORAGE_DIR / "wounds"
REPORTS_DIR = STORAGE_DIR / "reports"

for _d in (STORAGE_DIR, UPLOADS_DIR, WOUND_UPLOADS_DIR, REPORTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "DermaVision API"
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "dermavision-local-dev-secret-key-change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'dermavision.db').as_posix()}"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    MODEL_1_WEIGHTS_PATH: str = ""
    MODEL_1_CLASSES_PATH: str = ""
    MODEL_1_TTA: bool = False
    MODEL_1_CONFIDENCE_THRESHOLD: float = 0.25
    MODEL_2_WEIGHTS_PATH: str = ""
    GOOGLE_MAPS_API_KEY: str = ""
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"
    FRONTEND_URL: str = "http://localhost:5173"

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if (self.ENVIRONMENT or "").strip().lower() == "production":
            insecure = {
                "",
                "dermavision-local-dev-secret-key-change-me",
                "change-this-to-a-long-random-secret-key-in-production",
            }
            if self.SECRET_KEY in insecure or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "In production, SECRET_KEY must be set to a strong random secret (>= 32 characters)."
                )
        return self

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    def resolve_path(self, raw_path: str) -> Optional[Path]:
        """Resolve a configured path relative to PROJECT_ROOT, preserving absolute overrides."""
        cleaned = (raw_path or "").strip()
        if not cleaned:
            return None
        if PureWindowsPath(cleaned).is_absolute():
            return Path(PureWindowsPath(cleaned))
        p = Path(cleaned)
        if p.is_absolute():
            return p
        return (PROJECT_ROOT / p).resolve()


settings = Settings()
