"""Acceso a Gemini en Vertex AI. Se aísla detrás de una interfaz para poder probar sin la nube."""
from typing import Callable, Protocol

import numpy as np
from google import genai
from google.genai import types


class LLM(Protocol):
    def embeber(self, textos: list[str], tipo: str) -> np.ndarray: ...
    def generar(self, prompt: str, sistema: str) -> str: ...
    def agente(self, pregunta: str, sistema: str, herramientas: list[Callable]) -> str: ...


class GeminiVertex:
    """Cliente real: autentica con la cuenta de servicio de Cloud Run (ADC), sin claves en el código."""

    def __init__(self, proyecto: str | None, region: str, modelo_chat: str, modelo_embeddings: str):
        self.cliente = genai.Client(vertexai=True, project=proyecto, location=region)
        self.modelo_chat = modelo_chat
        self.modelo_embeddings = modelo_embeddings

    def embeber(self, textos: list[str], tipo: str) -> np.ndarray:
        vectores = []
        # De a uno por lote chico para respetar los límites de la API.
        for i in range(0, len(textos), 16):
            r = self.cliente.models.embed_content(
                model=self.modelo_embeddings,
                contents=textos[i : i + 16],
                config=types.EmbedContentConfig(task_type=tipo, output_dimensionality=768),
            )
            vectores.extend(e.values for e in r.embeddings)
        return np.asarray(vectores, dtype=np.float32)

    def generar(self, prompt: str, sistema: str) -> str:
        r = self.cliente.models.generate_content(
            model=self.modelo_chat,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=sistema, temperature=0.2),
        )
        return r.text or ""

    def agente(self, pregunta: str, sistema: str, herramientas: list[Callable]) -> str:
        # Function calling automático: el SDK lee las firmas y docstrings de las funciones,
        # deja que Gemini elija cuál llamar, ejecuta la llamada y le devuelve el resultado.
        r = self.cliente.models.generate_content(
            model=self.modelo_chat,
            contents=pregunta,
            config=types.GenerateContentConfig(
                system_instruction=sistema,
                temperature=0.2,
                tools=herramientas,
                automatic_function_calling=types.AutomaticFunctionCallingConfig(maximum_remote_calls=5),
            ),
        )
        return r.text or ""
