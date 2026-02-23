# ---------------------------------------------------------------------------
# PostgreSQL Flexible Server
# VNet-injected via subnet delegation — no public endpoint exposed.
# The app connects using the private FQDN over port 5432 within the VNet.
# ---------------------------------------------------------------------------
resource "azurerm_postgresql_flexible_server" "main" {
  name                   = "${local.prefix}-pg"
  resource_group_name    = azurerm_resource_group.main.name
  location               = azurerm_resource_group.main.location
  version                = "16"
  delegated_subnet_id    = azurerm_subnet.postgres.id
  private_dns_zone_id    = azurerm_private_dns_zone.postgres.id
  administrator_login    = var.postgres_admin_username
  administrator_password = local.postgres_password

  # B_Standard_B1ms = 1 vCPU / 2 GiB RAM (burstable) — good for dev/staging.
  # Upgrade to GP_Standard_D2s_v3 (2 vCPU / 8 GiB) for production workloads.
  sku_name   = "B_Standard_B1ms"
  storage_mb = 32768 # 32 GiB minimum

  backup_retention_days        = 7
  geo_redundant_backup_enabled = false

  tags = local.common_tags

  # The VNet link must exist before the server can register its private DNS record
  depends_on = [azurerm_private_dns_zone_virtual_network_link.postgres]
}

resource "azurerm_postgresql_flexible_server_database" "app" {
  name      = var.postgres_db_name
  server_id = azurerm_postgresql_flexible_server.main.id
  collation = "en_US.utf8"
  charset   = "UTF8"
}

# ---------------------------------------------------------------------------
# Azure Managed Redis
# Private endpoint makes it accessible only from within the VNet.
# TLS-only (port 10000) — the app connects with rediss:// scheme.
# ---------------------------------------------------------------------------
resource "azurerm_managed_redis" "main" {
  name                = "${local.prefix}-redis"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  sku_name            = "Balanced_B1" # ~1 GB balanced; upgrade to Balanced_B5 for more capacity

  # Enable access-key authentication so the app can connect via a rediss:// URL
  default_database {
    access_keys_authentication_enabled = true
  }

  tags = local.common_tags
}

# Private endpoint — creates a NIC in the redis subnet with Redis's private IP
resource "azurerm_private_endpoint" "redis" {
  name                = "${local.prefix}-redis-pe"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  subnet_id           = azurerm_subnet.redis.id
  tags                = local.common_tags

  private_service_connection {
    name                           = "${local.prefix}-redis-psc"
    private_connection_resource_id = azurerm_managed_redis.main.id
    is_manual_connection           = false
    subresource_names              = ["redisEnterprise"]
  }

  private_dns_zone_group {
    name                 = "redis-dns-group"
    private_dns_zone_ids = [azurerm_private_dns_zone.redis.id]
  }
}
