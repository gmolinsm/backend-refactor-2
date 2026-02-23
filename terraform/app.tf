# ---------------------------------------------------------------------------
# User-Assigned Managed Identity
# One identity shared by the Container App for:
#   • Pulling images from ACR  (AcrPull role)
#   • Reading secrets from KV  (Key Vault Secrets User role)
# ---------------------------------------------------------------------------
resource "azurerm_user_assigned_identity" "app" {
  name                = "${local.prefix}-identity"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.common_tags
}

resource "azurerm_role_assignment" "acr_pull" {
  scope                = azurerm_container_registry.main.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
}

resource "azurerm_role_assignment" "kv_secrets_user" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
}

# ---------------------------------------------------------------------------
# Container Apps Environment
# Hosts the Container App inside the VNet.
# internal_load_balancer_enabled = false → public HTTPS ingress with a
# managed TLS certificate and Azure-assigned FQDN.
# ---------------------------------------------------------------------------
resource "azurerm_container_app_environment" "main" {
  name                           = "${local.prefix}-cae"
  location                       = azurerm_resource_group.main.location
  resource_group_name            = azurerm_resource_group.main.name
  log_analytics_workspace_id     = azurerm_log_analytics_workspace.main.id
  infrastructure_subnet_id       = azurerm_subnet.container_apps.id
  internal_load_balancer_enabled = false # false = public ingress (built-in L7 load balancer)
  tags                           = local.common_tags
}

# ---------------------------------------------------------------------------
# Container App — the FastAPI service
# ---------------------------------------------------------------------------
resource "azurerm_container_app" "api" {
  name                         = "${local.prefix}-api"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.common_tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.app.id]
  }

  # Authenticate image pulls from ACR using the managed identity
  registry {
    server   = azurerm_container_registry.main.login_server
    identity = azurerm_user_assigned_identity.app.id
  }

  # ---------------------------------------------------------------------------
  # Secrets — pulled live from Key Vault; never stored in Terraform state
  # ---------------------------------------------------------------------------
  secret {
    name                = "database-url"
    key_vault_secret_id = azurerm_key_vault_secret.database_url.versionless_id
    identity            = azurerm_user_assigned_identity.app.id
  }

  secret {
    name                = "redis-url"
    key_vault_secret_id = azurerm_key_vault_secret.redis_url.versionless_id
    identity            = azurerm_user_assigned_identity.app.id
  }

  secret {
    name                = "jwt-secret-key"
    key_vault_secret_id = azurerm_key_vault_secret.jwt_secret.versionless_id
    identity            = azurerm_user_assigned_identity.app.id
  }

  # ---------------------------------------------------------------------------
  # Ingress — the Container Apps environment acts as the L7 load balancer.
  # It terminates TLS, issues a managed certificate, and round-robins across
  # replicas. No separate Application Gateway is required for this traffic
  # volume; add one in front if you need WAF or path-based routing.
  # ---------------------------------------------------------------------------
  ingress {
    external_enabled = true
    target_port      = 8000
    transport        = "auto" # supports HTTP/1.1 and HTTP/2

    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }

  template {
    min_replicas = var.min_replicas
    max_replicas = var.max_replicas

    # Scale out when concurrent HTTP requests exceed 100 per replica
    http_scale_rule {
      name                = "http-scaler"
      concurrent_requests = "100"
    }

    container {
      name   = "api"
      image  = "${azurerm_container_registry.main.login_server}/${var.app_name}:${var.container_image_tag}"
      cpu    = var.container_cpu
      memory = var.container_memory

      # Sensitive values injected from Key Vault secrets
      env {
        name        = "DATABASE_URL"
        secret_name = "database-url"
      }
      env {
        name        = "REDIS_URL"
        secret_name = "redis-url"
      }
      env {
        name        = "SECRET_KEY"
        secret_name = "jwt-secret-key"
      }

      # Non-sensitive configuration
      env {
        name  = "ALLOWED_ORIGINS"
        value = var.allowed_origins
      }
      env {
        name  = "ACCESS_TOKEN_EXPIRE_MINUTES"
        value = tostring(var.access_token_expire_minutes)
      }
      env {
        name  = "DEBUG_MODE"
        value = "false"
      }
      env {
        name  = "LOG_LEVEL"
        value = "INFO"
      }

      # ---------------------------------------------------------------------------
      # Health probes — map to the existing /health endpoint in the app
      # ---------------------------------------------------------------------------
      liveness_probe {
        transport               = "HTTP"
        path                    = "/health"
        port                    = 8000
        interval_seconds        = 30
        timeout                 = 5
        failure_count_threshold = 3
      }

      readiness_probe {
        transport               = "HTTP"
        path                    = "/health"
        port                    = 8000
        interval_seconds        = 10
        timeout                 = 5
        failure_count_threshold = 3
      }

      startup_probe {
        transport               = "HTTP"
        path                    = "/health"
        port                    = 8000
        interval_seconds        = 10
        timeout                 = 5
        failure_count_threshold = 10 # allow up to 100s for cold start + DB migrations
      }
    }
  }

  # Role assignments must exist before the app tries to pull images / read secrets
  depends_on = [
    azurerm_role_assignment.acr_pull,
    azurerm_role_assignment.kv_secrets_user,
  ]
}
