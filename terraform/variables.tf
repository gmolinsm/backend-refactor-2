variable "location" {
  description = "Azure region for all resources (e.g. eastus, westeurope)"
  type        = string
  default     = "canadaeast"
}

variable "environment" {
  description = "Deployment environment: dev, staging, or prod"
  type        = string
  default     = "prod"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}

variable "app_name" {
  description = "Short application identifier used as resource name prefix (alphanumeric, no hyphens)"
  type        = string
  default     = "assetapi"
}

variable "postgres_admin_username" {
  description = "PostgreSQL administrator login name"
  type        = string
  default     = "pgadmin"
}

variable "postgres_admin_password" {
  description = "PostgreSQL administrator password. Leave null to auto-generate a secure 32-char password."
  type        = string
  sensitive   = true
  default     = null
}

variable "postgres_db_name" {
  description = "Name of the application database"
  type        = string
  default     = "assetapi"
}

variable "jwt_secret_key" {
  description = "Secret key for signing JWT tokens. Leave null to auto-generate a secure 64-char key."
  type        = string
  sensitive   = true
  default     = null
}

variable "allowed_origins" {
  description = "Comma-separated CORS allowed origins (e.g. https://myapp.com,https://admin.myapp.com)"
  type        = string
  default     = "*"
}

variable "access_token_expire_minutes" {
  description = "JWT access token lifetime in minutes"
  type        = number
  default     = 30
}

variable "container_image_tag" {
  description = "Docker image tag to deploy (e.g. latest, v1.2.3)"
  type        = string
  default     = "latest"
}

variable "min_replicas" {
  description = "Minimum number of running container replicas (0 = scale to zero when idle)"
  type        = number
  default     = 1
}

variable "max_replicas" {
  description = "Maximum number of container replicas for horizontal scale-out"
  type        = number
  default     = 5
}

variable "container_cpu" {
  description = "vCPUs allocated per replica (valid: 0.25, 0.5, 0.75, 1.0, 1.25, ...)"
  type        = number
  default     = 0.5
}

variable "container_memory" {
  description = "Memory allocated per replica (e.g. 1Gi, 2Gi — must match cpu tier)"
  type        = string
  default     = "1Gi"
}
