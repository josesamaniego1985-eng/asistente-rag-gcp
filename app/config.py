"""Configuración leída de variables de entorno (Cloud Run las inyecta)."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    proyecto: str | None
    region: str
    modelo_chat: str
    modelo_embeddings: str
    carpeta_docs: str
    api_key: str | None
    top_k: int


def cargar() -> Config:
    return Config(
        proyecto=os.getenv("GOOGLE_CLOUD_PROJECT"),
        region=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
        modelo_chat=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        modelo_embeddings=os.getenv("EMBEDDING_MODEL", "gemini-embedding-001"),
        carpeta_docs=os.getenv("DOCS_DIR", os.path.join(os.path.dirname(__file__), "..", "data")),
        # Viene de Secret Manager en Cloud Run; si no hay, la API queda abierta (solo local).
        api_key=os.getenv("API_KEY"),
        top_k=int(os.getenv("TOP_K", "4")),
    )
