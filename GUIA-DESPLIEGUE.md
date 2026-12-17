# Guía de despliegue paso a paso

Tiempo estimado: 2 a 3 horas la primera vez. Costo esperado: dentro del crédito gratis de Google Cloud (Cloud Run escala a cero). GKE sí cobra mientras está prendido: usalo, sacá la captura y apagalo.

## 0. Lo que tenés que hacer vos (una sola vez)
1. Entrá a https://console.cloud.google.com con tu Gmail personal y activá la prueba gratuita (pide tarjeta; no cobra mientras dure el crédito).
2. Creá un proyecto, por ejemplo `asistente-rag-demo`. Anotá el **ID del proyecto**.
3. En **Facturación → Presupuestos y alertas**, creá un presupuesto de 10 USD con aviso por correo. Es tu red de seguridad.
4. Instalá en tu PC: Google Cloud CLI (`gcloud`), Terraform y Git.

## 1. Iniciar sesión
```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project ID-DEL-PROYECTO
```

## 2. Subir el código a GitHub
Creá el repositorio (por ejemplo `asistente-rag-gcp`) y subí esta carpeta.

## 3. Crear la infraestructura con Terraform
```bash
cd infra
copy terraform.tfvars.example terraform.tfvars   # en Windows; en Linux/Mac: cp
# editá terraform.tfvars: proyecto, repo_github (usuario/asistente-rag-gcp), correo_alertas
terraform init
terraform plan        # leé qué va a crear
terraform apply       # escribí "yes"
```
Al final muestra `url_servicio`, `wif_provider` y `cuenta_despliegue`. En este punto Cloud Run corre una imagen de ejemplo de Google.

## 4. Conectar GitHub Actions
En GitHub → Settings → Secrets and variables → Actions, creá tres secretos:
- `GCP_PROJECT` = ID del proyecto
- `GCP_WIF_PROVIDER` = el valor de `wif_provider`
- `GCP_DEPLOY_SA` = el valor de `cuenta_despliegue`

Hacé un push a `main`. El pipeline corre las pruebas, valida Terraform, construye la imagen, la sube y despliega.

## 5. Probar
```bash
CLAVE=$(gcloud secrets versions access latest --secret asistente-api-key)
URL=$(terraform -chdir=infra output -raw url_servicio)
curl $URL/salud
curl -X POST $URL/preguntar -H "X-API-Key: $CLAVE" -H "Content-Type: application/json" \
     -d '{"pregunta":"¿Qué días se pagan los proveedores?"}'
curl -X POST $URL/agente -H "X-API-Key: $CLAVE" -H "Content-Type: application/json" \
     -d '{"pregunta":"Una factura de 1.650.000 con IVA 10 %, ¿cuánto es el IVA?"}'
```
Si Gemini responde que el modelo no existe, cambiá `GEMINI_MODEL` en Cloud Run por uno vigente de la lista de modelos de Vertex AI.

## 6. Variante en Kubernetes (opcional, tiene costo)
```bash
# en infra/terraform.tfvars: crear_gke = true
terraform -chdir=infra apply
gcloud container clusters get-credentials asistente-gke --region us-central1
kubectl create namespace asistente
kubectl -n asistente create secret generic asistente-api-key --from-literal=valor="$CLAVE"
# en k8s/asistente.yaml reemplazá PROYECTO y IMAGEN (la última imagen de Artifact Registry)
kubectl apply -f k8s/asistente.yaml
kubectl -n asistente get svc asistente   # IP pública cuando aparezca
```
Sacá capturas y después volvé a `crear_gke = false` y `terraform apply` para que no cobre.

## 7. Para el portafolio
- Capturas: pipeline en verde, servicio en Cloud Run, Secret Manager, la alerta en Monitoring, una respuesta con cita.
- Dejá el repositorio público solo si no tiene datos reales (los de `data/` son ficticios).

## Apagar todo
```bash
terraform -chdir=infra destroy
```
