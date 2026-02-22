# ---------------------------------------------------------------------------
# Azure Container Registry
# Stores Docker images. The Container App pulls from here using a managed
# identity (no admin credentials needed).
# ---------------------------------------------------------------------------
resource "azurerm_container_registry" "main" {
  name                = local.acr_name
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Standard" # Basic lacks geo-replication; Premium adds private endpoints
  admin_enabled       = false      # authentication via managed identity (see app.tf)
  tags                = local.common_tags
}
