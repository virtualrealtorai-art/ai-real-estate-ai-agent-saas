from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    app_name: str = "AI Real Estate Assistant API"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///database/realestate.db"
    vector_db_dir: str = "vector_db"

    hf_api_token: str = ""
    hf_model: str = "Qwen/Qwen2.5-7B-Instruct"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    use_remote_embeddings: bool = False
    demo_mode: bool = True

    admin_api_key: str = Field(default="miami-demo-admin-key", min_length=12)
    cors_origins: str = "http://localhost:3000"
    allowed_hosts: str = "localhost,127.0.0.1,[::1]"
    chat_rate_limit: str = "20/minute"
    write_rate_limit: str = "10/minute"
    max_chat_chars: int = 2000

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def allowed_host_list(self) -> list[str]:
        return [item.strip() for item in self.allowed_hosts.split(",") if item.strip()]

    @property
    def model_enabled(self) -> bool:
        return bool(self.hf_api_token) and not self.demo_mode

    @property
    def database_path(self) -> Path:
        raw = self.database_url
        prefixes = ("sqlite+aiosqlite:///", "sqlite:///")
        relative_or_absolute = next((raw[len(prefix):] for prefix in prefixes if raw.startswith(prefix)), None)
        if relative_or_absolute is None:
            raise ValueError("Windows Demo Edition supports SQLite DATABASE_URL values only.")
        path = Path(relative_or_absolute)
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()

    @property
    def sync_database_url(self) -> str:
        return f"sqlite:///{self.database_path.as_posix()}"

    @property
    def vector_db_path(self) -> Path:
        path = Path(self.vector_db_dir)
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
