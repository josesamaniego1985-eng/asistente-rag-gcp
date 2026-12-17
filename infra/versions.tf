terraform {
  required_version = ">= 1.9"
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
  }
  # Para trabajo en equipo, guardar el estado en un bucket:
  # backend "gcs" { bucket = "NOMBRE-DEL-BUCKET-tfstate" prefix = "asistente" }
}

provider "google" {
  project = var.proyecto
  region  = var.region
}
