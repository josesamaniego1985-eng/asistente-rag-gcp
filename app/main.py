"""API del asistente RAG + agente, pensada para Cloud Run."""
import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import config
from .herramientas import SISTEMA_AGENTE, calcular_iva_incluido, crear_buscador
from .llm import LLM, GeminiVertex
from .rag import SISTEMA_RAG, Indice, armar_prompt

logging.basicConfig(level=logging.INFO, format='{"severity":"%(levelname)s","message":"%(message)s"}')
log = logging.getLogger("asistente")


def crear_app(llm: LLM | None = None) -> FastAPI:
    cfg = config.cargar()
    estado: dict = {}

    @asynccontextmanager
    async def ciclo(app: FastAPI):
        modelo = llm or GeminiVertex(cfg.proyecto, cfg.region, cfg.modelo_chat, cfg.modelo_embeddings)
        indice = Indice(modelo)
        n = indice.cargar_carpeta(cfg.carpeta_docs)
        log.info(f"indice cargado con {n} fragmentos")
        estado.update(llm=modelo, indice=indice)
        yield

    app = FastAPI(title="Asistente de procesos (RAG + agente sobre Gemini)", version="1.0.0", lifespan=ciclo)

    def verificar_clave(x_api_key: str | None = Header(default=None)):
        if cfg.api_key and not (x_api_key and secrets.compare_digest(x_api_key, cfg.api_key)):
            raise HTTPException(status_code=401, detail="Falta X-API-Key o es incorrecta")

    class Pregunta(BaseModel):
        pregunta: str = Field(min_length=3, max_length=2000)

    class Respuesta(BaseModel):
        respuesta: str
        fuentes: list[str] = []

    @app.get("/salud")
    def salud():
        return {"estado": "ok", "fragmentos": len(estado["indice"].fragmentos)}

    @app.post("/preguntar", response_model=Respuesta, dependencies=[Depends(verificar_clave)])
    def preguntar(p: Pregunta):
        resultados = estado["indice"].buscar(p.pregunta, cfg.top_k)
        texto = estado["llm"].generar(armar_prompt(p.pregunta, resultados), SISTEMA_RAG)
        fuentes = sorted({f.fuente for f, _ in resultados})
        log.info(f"preguntar fuentes={fuentes}")
        return Respuesta(respuesta=texto, fuentes=fuentes)

    @app.post("/agente", response_model=Respuesta, dependencies=[Depends(verificar_clave)])
    def agente(p: Pregunta):
        herramientas = [crear_buscador(estado["indice"], cfg.top_k), calcular_iva_incluido]
        return Respuesta(respuesta=estado["llm"].agente(p.pregunta, SISTEMA_AGENTE, herramientas))

    return app


app = crear_app()
