output "resource_group_name" {
  description = "Resource group containing all deployed resources"
  value       = azurerm_resource_group.main.name
}

output "acr_login_server" {
  description = "Container Registry login server — tag and push your image here"
  value       = azurerm_container_registry.main.login_server
}

output "acr_push_commands" {
  description = "Commands to authenticate, build, and push the Docker image to ACR"
  value       = <<-EOT
    az acr login --name ${azurerm_container_registry.main.name}
    docker build -t ${azurerm_container_registry.main.login_server}/${var.app_name}:${var.container_image_tag} ..
    docker push ${azurerm_container_registry.main.login_server}/${var.app_name}:${var.container_image_tag}
  EOT
}

output "api_url" {
  description = "Public HTTPS URL of the deployed API"
  value       = "https://${azurerm_container_app.api.latest_revision_fqdn}"
}

output "api_docs_url" {
  description = "Swagger UI — interactive API documentation"
  value       = "https://${azurerm_container_app.api.latest_revision_fqdn}/docs"
}

output "health_check_url" {
  description = "Readiness probe endpoint"
  value       = "https://${azurerm_container_app.api.latest_revision_fqdn}/health"
}

output "postgresql_fqdn" {
  description = "PostgreSQL Flexible Server hostname (private — only reachable within the VNet)"
  value       = azurerm_postgresql_flexible_server.main.fqdn
}

output "key_vault_uri" {
  description = "Key Vault URI — use this to view or rotate secrets in the Azure Portal"
  value       = azurerm_key_vault.main.vault_uri
}

output "log_analytics_workspace_id" {
  description = "Log Analytics Workspace ID — query container logs with: ContainerAppConsoleLogs_CL"
  value       = azurerm_log_analytics_workspace.main.workspace_id
}
