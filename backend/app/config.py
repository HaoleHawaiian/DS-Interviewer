from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str = "postgresql+asyncpg://dsinterviewer:localrag@localhost:5432/dsinterviewer"

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_db_url(cls, value: str) -> str:
        return normalize_database_url(value)
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.2"
    ollama_embed_model: str = "nomic-embed-text"
    groq_api_key: str = ""
    groq_chat_model: str = "llama-3.3-70b-versatile"
    admin_api_key: str = "change-me-in-production"
    frontend_url: str = "http://localhost:3000"
    cors_origins: str = "http://localhost:3000"
    chunk_size: int = 800
    chunk_overlap: int = 100
    retrieval_top_k: int = 5
    github_repo: str = ""
    github_token: str = ""
    github_branch: str = "main"
    github_library_path: str = "job-descriptions"
    library_local_path: str = "job-descriptions"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
