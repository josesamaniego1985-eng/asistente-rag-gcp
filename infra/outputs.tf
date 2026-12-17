output "url_servicio" {
  value = google_cloud_run_v2_service.asistente.uri
}

output "registro_imagenes" {
  value = "${var.region}-docker.pkg.dev/${var.proyecto}/${google_artifact_registry_repository.imagenes.repository_id}"
}

output "wif_provider" {
  description = "Va en el secreto GCP_WIF_PROVIDER de GitHub"
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "cuenta_despliegue" {
  description = "Va en el secreto GCP_DEPLOY_SA de GitHub"
  value       = google_service_account.despliegue.email
}
