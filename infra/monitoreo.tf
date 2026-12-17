resource "google_monitoring_notification_channel" "correo" {
  display_name = "Alertas asistente"
  type         = "email"
  labels       = { email_address = var.correo_alertas }
}

resource "google_monitoring_uptime_check_config" "salud" {
  display_name = "asistente-rag /salud"
  timeout      = "10s"
  period       = "300s"
  http_check {
    path    = "/salud"
    port    = 443
    use_ssl = true
  }
  monitored_resource {
    type = "uptime_url"
    labels = {
      project_id = var.proyecto
      host       = trimprefix(google_cloud_run_v2_service.asistente.uri, "https://")
    }
  }
}

resource "google_monitoring_alert_policy" "caida" {
  display_name = "Asistente RAG caído"
  combiner     = "OR"
  conditions {
    display_name = "Falla el chequeo de /salud"
    condition_threshold {
      filter          = "metric.type=\"monitoring.googleapis.com/uptime_check/check_passed\" AND resource.type=\"uptime_url\" AND metric.label.check_id=\"${google_monitoring_uptime_check_config.salud.uptime_check_id}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 1
      duration        = "600s"
      aggregations {
        alignment_period     = "1200s"
        per_series_aligner   = "ALIGN_NEXT_OLDER"
        cross_series_reducer = "REDUCE_COUNT_FALSE"
        group_by_fields      = ["resource.label.*"]
      }
      trigger { count = 1 }
    }
  }
  notification_channels = [google_monitoring_notification_channel.correo.id]
}

resource "google_monitoring_alert_policy" "errores_5xx" {
  display_name = "Asistente RAG con errores 5xx"
  combiner     = "OR"
  conditions {
    display_name = "Más de 5 respuestas 5xx en 5 minutos"
    condition_threshold {
      filter          = "metric.type=\"run.googleapis.com/request_count\" AND resource.type=\"cloud_run_revision\" AND resource.label.service_name=\"${local.servicio}\" AND metric.label.response_code_class=\"5xx\""
      comparison      = "COMPARISON_GT"
      threshold_value = 5
      duration        = "0s"
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
  notification_channels = [google_monitoring_notification_channel.correo.id]
}
