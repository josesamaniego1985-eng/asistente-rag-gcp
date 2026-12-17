"""Herramientas que el agente puede llamar (function calling)."""
from decimal import ROUND_HALF_UP, Decimal

from .rag import Indice

# Tasas del IVA en Paraguay: 10 % general y 5 % reducida. Los precios se expresan con IVA incluido.
TASAS_IVA = {10: Decimal("11"), 5: Decimal("21")}


def calcular_iva_incluido(monto_con_iva: float, tasa: int) -> dict:
    """Separa el IVA de un monto que ya lo incluye (Paraguay).

    Args:
        monto_con_iva: precio total con IVA incluido, en guaraníes.
        tasa: 10 o 5 (porcentaje de IVA).
    """
    if tasa not in TASAS_IVA:
        return {"error": "La tasa debe ser 10 o 5."}
    total = Decimal(str(monto_con_iva))
    iva = (total / TASAS_IVA[tasa]).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return {"total": int(total), "iva": int(iva), "base_imponible": int(total - iva), "tasa": tasa}


def crear_buscador(indice: Indice, k: int):
    def buscar_documentos(consulta: str) -> list[dict]:
        """Busca en la documentación interna de procesos y devuelve los fragmentos más parecidos.

        Args:
            consulta: lo que se quiere averiguar, en lenguaje natural.
        """
        return [{"fuente": f.fuente, "texto": f.texto} for f, _ in indice.buscar(consulta, k)]

    return buscar_documentos


SISTEMA_AGENTE = (
    "Sos un agente de soporte administrativo. Para preguntas sobre procedimientos usá "
    "buscar_documentos y citá la fuente. Para cálculos de IVA usá calcular_iva_incluido; "
    "nunca hagas la cuenta de memoria. Respondé en español, breve."
)
