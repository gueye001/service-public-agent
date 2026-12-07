"""Configuration centralisée, lue depuis le fichier .env."""

from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Réglages du projet."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["dev", "prod"] = "dev"

    ollama_base_url: str = "http://localhost:11434"
    analyse_model: str = "qwen3:4b"
    selection_model: str = "qwen3:8b"

    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = "llama-3.3-70b-versatile"

    embedding_model: str = "BAAI/bge-m3"
    chroma_dir: str = "chroma_db"
    top_k: int = 5

    max_tentatives: int = Field(default=2, ge=1)


settings = Settings()
