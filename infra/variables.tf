variable "proyecto" {
  description = "ID del proyecto de Google Cloud"
  type        = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "repo_github" {
  description = "Repositorio que puede desplegar, formato usuario/repo"
  type        = string
}

variable "imagen" {
  description = "Imagen inicial. Después la reemplaza el pipeline de GitHub Actions."
  type        = string
  default     = "us-docker.pkg.dev/cloudrun/container/hello"
}

variable "correo_alertas" {
  description = "Correo que recibe las alertas de caída del servicio"
  type        = string
}

variable "crear_gke" {
  description = "Crea un clúster GKE Autopilot para la variante en Kubernetes (tiene costo)"
  type        = bool
  default     = false
}
