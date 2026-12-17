# Asistente de procesos con RAG y agentes sobre Google Cloud

API en **FastAPI** que responde preguntas sobre documentación interna con **RAG** (embeddings de Gemini en Vertex AI) y un **agente con function calling** que decide cuándo buscar en los documentos y cuándo calcular el IVA paraguayo. Corre en **Cloud Run**, con infraestructura en **Terraform**, imágenes en **Artifact Registry**, secretos en **Secret Manager**, alertas en **Cloud Monitoring** y despliegue continuo desde **GitHub Actions** sin claves JSON (**Workload Identity Federation**). Tiene una variante en **GKE Autopilot**.

> *English summary: FastAPI service on Cloud Run with a RAG pipeline (Vertex AI Gemini embeddings + Gemini generation) and a function-calling agent. Infrastructure as code with Terraform (Cloud Run, Artifact Registry, Secret Manager, least-privilege IAM, Workload Identity Federation for GitHub Actions, Cloud Monitoring uptime and 5xx alerts) and an optional GKE Autopilot deployment.*

## Arquitectura

```
GitHub (push a main)
   │  pruebas + terraform validate
   ▼
GitHub Actions ──OIDC──▶ Workload Identity Federation ──▶ cuenta "despliegue"
   │ docker build / push                                    (solo run.developer + push de imágenes)
   ▼
Artifact Registry ──▶ Cloud Run "asistente-rag" (cuenta "ejecucion": solo aiplatform.user + leer 1 secreto)
                          │  /preguntar  → RAG: embeddings → similitud → Gemini con citas
                          │  /agente     → Gemini + function calling (buscar_documentos, calcular_iva_incluido)
                          ▼
                    Vertex AI (Gemini)          Secret Manager (API key)     Cloud Monitoring (uptime + 5xx)
```

## Endpoints

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/salud` | Estado y cantidad de fragmentos indexados |
| POST | `/preguntar` | RAG: responde citando el documento fuente |
| POST | `/agente` | Agente: elige herramientas y las ejecuta |
| GET | `/docs` | Documentación interactiva (OpenAPI) |

`/preguntar` y `/agente` piden el encabezado `X-API-Key` (valor guardado en Secret Manager).

## Decisiones de diseño

- **Mínimo privilegio:** dos cuentas de servicio separadas (ejecución y despliegue); GitHub solo puede desplegar desde `main` de este repositorio.
- **Sin claves en el código ni en GitHub:** la app usa Application Default Credentials; el pipeline usa OIDC.
- **Costos:** Cloud Run escala a cero; Artifact Registry conserva solo las 10 últimas imágenes; GKE se crea solo si se pide.
- **Calidad:** las pruebas corren sin nube (modelo falso) en cada push; Terraform se valida en cada push; el despliegue termina con prueba de humo.
- **IVA con `Decimal`:** el agente nunca hace cuentas de memoria; llama a una función determinística.

## Correr en local

```bash
pip install -r requirements-dev.txt
python -m pytest -q                      # sin nube
gcloud auth application-default login    # para usar Gemini de verdad
GOOGLE_CLOUD_PROJECT=mi-proyecto uvicorn app.main:app --reload
```

Despliegue completo: ver [GUIA-DESPLIEGUE.md](GUIA-DESPLIEGUE.md). Los documentos de `data/` son de una empresa ficticia.
