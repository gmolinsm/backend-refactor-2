# ---------------------------------------------------------------------------
# Data sources
# ---------------------------------------------------------------------------
data "azurerm_client_config" "current" {}

# ---------------------------------------------------------------------------
# Auto-generated secrets (used when corresponding variables are left null)
# ---------------------------------------------------------------------------
resource "random_password" "postgres" {
  length  = 32
  special = false # avoids URL-encoding issues in connection strings
}

resource "random_password" "jwt_secret" {
  length  = 64
  special = false
}

resource "random_string" "acr_suffix" {
  length  = 6
  upper   = false
  special = false
}

resource "random_string" "kv_suffix" {
  length  = 6
  upper   = false
  special = false
}

# ---------------------------------------------------------------------------
# Locals — shared values used across all files in this module
# ---------------------------------------------------------------------------
locals {
  prefix = "${var.app_name}-${var.environment}"

  postgres_password = coalesce(var.postgres_admin_password, random_password.postgres.result)
  jwt_secret        = coalesce(var.jwt_secret_key, random_password.jwt_secret.result)

  # ACR names: 5-50 chars, alphanumeric only (no hyphens)
  acr_name = "${replace(var.app_name, "-", "")}${var.environment}${random_string.acr_suffix.result}"

  # Key Vault names: globally unique, 3-24 chars.
  # Pattern: first 11 chars of app+env (no hyphens) + "kv" + 6 random = max 19 chars.
  kv_name = "${substr(replace("${var.app_name}${var.environment}", "-", ""), 0, 11)}kv${random_string.kv_suffix.result}"

  common_tags = {
    app         = var.app_name
    environment = var.environment
    managed_by  = "terraform"
  }
}

# ---------------------------------------------------------------------------
# Resource Group
# ---------------------------------------------------------------------------
resource "azurerm_resource_group" "main" {
  name     = "${local.prefix}-rg"
  location = var.location
  tags     = local.common_tags
}
