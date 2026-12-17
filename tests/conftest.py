import hashlib

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import crear_app


class LLMFalso:
    """Imita a Gemini sin red: embeddings por bolsa de palabras, respuestas armadas."""

    def embeber(self, textos, tipo):
        vecs = np.zeros((len(textos), 256), dtype=np.float32)
        for i, t in enumerate(textos):
            for palabra in t.lower().split():
                vecs[i, int(hashlib.md5(palabra.strip(".,:;()").encode()).hexdigest(), 16) % 256] += 1
        return vecs + 1e-6

    def generar(self, prompt, sistema):
        return "respuesta basada en: " + prompt.split("\n")[1]

    def agente(self, pregunta, sistema, herramientas):
        iva = [h for h in herramientas if h.__name__ == "calcular_iva_incluido"][0]
        return str(iva(110000, 10))


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setenv("API_KEY", "clave-de-prueba")
    with TestClient(crear_app(LLMFalso())) as c:
        yield c
