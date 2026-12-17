from app.herramientas import calcular_iva_incluido
from app.rag import trocear

CLAVE = {"X-API-Key": "clave-de-prueba"}


def test_salud_carga_el_indice(cliente):
    r = cliente.get("/salud")
    assert r.status_code == 200 and r.json()["fragmentos"] >= 3


def test_preguntar_exige_clave(cliente):
    assert cliente.post("/preguntar", json={"pregunta": "¿Cuándo se paga?"}).status_code == 401


def test_preguntar_devuelve_fuente_correcta(cliente):
    r = cliente.post("/preguntar", json={"pregunta": "¿Qué días se hacen los pagos a proveedores?"}, headers=CLAVE)
    assert r.status_code == 200
    assert "compras.md" in r.json()["fuentes"]


def test_agente_usa_herramienta(cliente):
    r = cliente.post("/agente", json={"pregunta": "IVA de 110.000 al 10 %"}, headers=CLAVE)
    assert "10000" in r.json()["respuesta"]


def test_iva_incluido():
    assert calcular_iva_incluido(110000, 10) == {"total": 110000, "iva": 10000, "base_imponible": 100000, "tasa": 10}
    assert calcular_iva_incluido(105000, 5)["iva"] == 5000
    assert "error" in calcular_iva_incluido(1000, 7)


def test_trocear_no_corta_parrafos():
    partes = trocear("a" * 500 + "\n\n" + "b" * 500, "x.md", max_chars=900)
    assert len(partes) == 2 and partes[0].texto == "a" * 500
