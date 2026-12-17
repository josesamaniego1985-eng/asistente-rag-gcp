# Variante opcional en Kubernetes (GKE Autopilot). Solo se crea con crear_gke = true.
# Autopilot cobra por pod; apagalo con crear_gke = false cuando termines la prueba.
resource "google_container_cluster" "autopilot" {
  count               = var.crear_gke ? 1 : 0
  name                = "asistente-gke"
  location            = var.region
  enable_autopilot    = true
  deletion_protection = false
  depends_on          = [google_project_service.apis]
}

# Workload Identity: el pod usa la misma cuenta de ejecución, sin claves.
resource "google_service_account_iam_member" "gke_workload_identity" {
  count              = var.crear_gke ? 1 : 0
  service_account_id = google_service_account.ejecucion.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "serviceAccount:${var.proyecto}.svc.id.goog[asistente/asistente]"
  depends_on         = [google_container_cluster.autopilot]
}
