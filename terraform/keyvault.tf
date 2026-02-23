# ---------------------------------------------------------------------------
# Azure Key Vault
# Stores DATABASE_URL, REDIS_URL, and SECRET_KEY.
# The Container App reads these at runtime via its managed identity.
#
# Note: public_network_access is enabled so Terraform can write secrets from
# wherever it runs (CI runner, dev machine). Restrict this to specific IPs or
# a private endpoint for stricter production environments.
# ---------------------------------------------------------------------------
resource "azurerm_key_vault" "main" {
  name                       = local.kv_name
  location                   = azurerm_resource_group.main.location
  resource_group_name        = azurerm_resource_group.main.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  soft_delete_retention_days = 7
  purge_protection_enabled   = false # set true in production to prevent accidental deletion
  rbac_authorization_enabled = true  # use Azure RBAC instead of legacy access policies
  tags                       = local.common_tags
}

# Grant the identity running Terraform full admin access to manage secrets
resource "azurerm_role_assignment" "kv_admin" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Administrator"
  principal_id         = data.azurerm_client_config.current.object_id
}

# ---------------------------------------------------------------------------
# Connection string locals
# Both resources must exist before these are evaluated.
# ---------------------------------------------------------------------------
locals {
  # PostgreSQL: matches the format in .env.example (SQLAlchemy default dialect)
  database_url = "postgresql://${var.postgres_admin_username}:${local.postgres_password}@${azurerm_postgresql_flexible_server.main.fqdn}:5432/${var.postgres_db_name}"

  # Redis: rediss:// (double-s) = TLS; Azure Managed Redis uses port 10000 for encrypted connections
  redis_url = "rediss://:${azurerm_managed_redis.main.default_database[0].primary_access_key}@${azurerm_managed_redis.main.hostname}:10000/0"
}

# ---------------------------------------------------------------------------
# Secrets
# ---------------------------------------------------------------------------
resource "azurerm_key_vault_secret" "database_url" {
  name         = "database-url"
  value        = local.database_url
  key_vault_id = azurerm_key_vault.main.id
  tags         = local.common_tags
  depends_on   = [azurerm_role_assignment.kv_admin]
}

resource "azurerm_key_vault_secret" "redis_url" {
  name         = "redis-url"
  value        = local.redis_url
  key_vault_id = azurerm_key_vault.main.id
  tags         = local.common_tags
  depends_on   = [azurerm_role_assignment.kv_admin]
}

resource "azurerm_key_vault_secret" "jwt_secret" {
  name         = "jwt-secret-key"
  value        = local.jwt_secret
  key_vault_id = azurerm_key_vault.main.id
  tags         = local.common_tags
  depends_on   = [azurerm_role_assignment.kv_admin]
}
