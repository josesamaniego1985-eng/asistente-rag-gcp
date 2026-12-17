locals {
  servicio = "asistente-rag"
  apis = [
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "aiplatform.googleapis.com",
    "secretmanager.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "sts.googleapis.com",
    "monitoring.googleapis.com",
    "container.googleapis.com",
  ]
}

resource "google_project_service" "apis" {
  for_each           = toset(local.apis)
  service            = each.value
  disable_on_destroy = false
}

# ---------- Registro de imágenes ----------
resource "google_artifact_registry_repository" "imagenes" {
  location      = var.region
  repository_id = "imagenes"
  format        = "DOCKER"
  cleanup_policies {
    id     = "conservar-ultimas-10"
    action = "KEEP"
    most_recent_versions { keep_count = 10 }
  }
  depends_on = [google_project_service.apis]
}

# ---------- Identidades (mínimo privilegio) ----------
resource "google_service_account" "ejecucion" {
  account_id   = "asistente-ejecucion"
  display_name = "Cuenta con la que corre el servicio en Cloud Run"
}

resource "google_project_iam_member" "ejecucion_vertex" {
  project = var.proyecto
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.ejecucion.email}"
}

resource "google_service_account" "despliegue" {
  account_id   = "asistente-despliegue"
  display_name = "Cuenta que usa GitHub Actions para desplegar"
}

resource "google_project_iam_member" "despliegue_run" {
  project = var.proyecto
  role    = "roles/run.developer"
  member  = "serviceAccount:${google_service_account.despliegue.email}"
}

resource "google_artifact_registry_repository_iam_member" "despliegue_push" {
  location   = google_artifact_registry_repository.imagenes.location
  repository = google_artifact_registry_repository.imagenes.name
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.despliegue.email}"
}

# El desplegador puede "actuar como" la cuenta de ejecución, y nada más.
resource "google_service_account_iam_member" "despliegue_actua_como_ejecucion" {
  service_account_id = google_service_account.ejecucion.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.despliegue.email}"
}

# ---------- GitHub Actions sin claves JSON (Workload Identity Federation) ----------
resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github"
  depends_on                = [google_project_service.apis]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-oidc"
  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.ref"        = "assertion.ref"
  }
  # Solo la rama main de este repositorio puede pedir credenciales.
  attribute_condition = "assertion.repository == '${var.repo_github}' && assertion.ref == 'refs/heads/main'"
  oidc { issuer_uri = "https://token.actions.githubusercontent.com" }
}

resource "google_service_account_iam_member" "github_usa_despliegue" {
  service_account_id = google_service_account.despliegue.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${var.repo_github}"
}

# ---------- Secreto de la API ----------
resource "random_password" "api_key" {
  length  = 40
  special = false
}

resource "google_secret_manager_secret" "api_key" {
  secret_id = "asistente-api-key"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_version" "api_key" {
  secret      = google_secret_manager_secret.api_key.id
  secret_data = random_password.api_key.result
}

resource "google_secret_manager_secret_iam_member" "ejecucion_lee_secreto" {
  secret_id = google_secret_manager_secret.api_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.ejecucion.email}"
}

# ---------- Servicio en Cloud Run ----------
resource "google_cloud_run_v2_service" "asistente" {
  name                = local.servicio
  location            = var.region
  deletion_protection = false
  ingress             = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.ejecucion.email
    scaling {
      min_instance_count = 0 # escala a cero: no cobra cuando nadie lo usa
      max_instance_count = 3
    }
    containers {
      image = var.imagen
      resources {
        limits            = { cpu = "1", memory = "512Mi" }
        cpu_idle          = true
        startup_cpu_boost = true
      }
      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.proyecto
      }
      env {
        name  = "GOOGLE_CLOUD_LOCATION"
        value = var.region
      }
      env {
        name = "API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.api_key.secret_id
            version = "latest"
          }
        }
      }
      startup_probe {
        http_get { path = "/salud" }
        period_seconds    = 5
        failure_threshold = 12
      }
    }
  }

  # La imagen la cambia el pipeline; Terraform no la pisa.
  lifecycle { ignore_changes = [template[0].containers[0].image, client, client_version] }

  depends_on = [google_secret_manager_secret_iam_member.ejecucion_lee_secreto, google_project_iam_member.ejecucion_vertex]
}

# Público (la API se protege con la clave de Secret Manager).
resource "google_cloud_run_v2_service_iam_member" "publico" {
  name     = google_cloud_run_v2_service.asistente.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}
