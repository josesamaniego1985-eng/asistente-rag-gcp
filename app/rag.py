"""RAG mínimo: trocea documentos, los embebe una vez y busca por similitud coseno."""
import pathlib
from dataclasses import dataclass

import numpy as np

from .llm import LLM


@dataclass
class Fragmento:
    fuente: str
    texto: str


def trocear(texto: str, fuente: str, max_chars: int = 900) -> list[Fragmento]:
    """Corta por párrafos y junta párrafos hasta max_chars, para no partir ideas al medio."""
    fragmentos, actual = [], ""
    for parrafo in [p.strip() for p in texto.split("\n\n") if p.strip()]:
        if actual and len(actual) + len(parrafo) > max_chars:
            fragmentos.append(Fragmento(fuente, actual))
            actual = ""
        actual = f"{actual}\n\n{parrafo}" if actual else parrafo
    if actual:
        fragmentos.append(Fragmento(fuente, actual))
    return fragmentos


class Indice:
    def __init__(self, llm: LLM):
        self.llm = llm
        self.fragmentos: list[Fragmento] = []
        self.matriz = np.zeros((0, 0), dtype=np.float32)

    def cargar_carpeta(self, carpeta: str) -> int:
        for archivo in sorted(pathlib.Path(carpeta).glob("*.md")):
            self.fragmentos.extend(trocear(archivo.read_text(encoding="utf-8"), archivo.name))
        if self.fragmentos:
            m = self.llm.embeber([f.texto for f in self.fragmentos], "RETRIEVAL_DOCUMENT")
            self.matriz = m / np.linalg.norm(m, axis=1, keepdims=True)
        return len(self.fragmentos)

    def buscar(self, consulta: str, k: int = 4) -> list[tuple[Fragmento, float]]:
        if not self.fragmentos:
            return []
        q = self.llm.embeber([consulta], "RETRIEVAL_QUERY")[0]
        q = q / np.linalg.norm(q)
        puntajes = self.matriz @ q
        orden = np.argsort(-puntajes)[:k]
        return [(self.fragmentos[i], float(puntajes[i])) for i in orden]


SISTEMA_RAG = (
    "Sos un asistente de procesos administrativos. Respondé SOLO con la información de los "
    "fragmentos dados. Citá la fuente entre corchetes, por ejemplo [facturacion.md]. "
    "Si los fragmentos no alcanzan, decí que no está en la documentación."
)


def armar_prompt(pregunta: str, resultados: list[tuple[Fragmento, float]]) -> str:
    contexto = "\n\n".join(f"[{f.fuente}]\n{f.texto}" for f, _ in resultados)
    return f"Fragmentos:\n{contexto}\n\nPregunta: {pregunta}"
