variable "build_image" {
  description = "CodeBuild container image supporting Docker, Python, Node.js, and Terraform."
  type        = string
  default     = "aws/codebuild/standard:8.0"
}

variable "build_timeout_minutes" {
  description = "Maximum duration in minutes for a single GitHub Actions job on CodeBuild."
  type        = number
  default     = 60
}

variable "compute_type" {
  description = "Default CodeBuild compute size (can be overridden per workflow via runs-on label)."
  type        = string
  default     = "BUILD_GENERAL1_SMALL"
}

variable "concurrent_build_limit" {
  description = "Maximum number of concurrent builds allowed on this CodeBuild project."
  type        = number
  default     = 25
}

variable "connection_name" {
  description = "Name of the AWS CodeConnections GitHub connection to create when existing_connection_arn is empty."
  type        = string
  default     = ""
}

variable "environment_type" {
  description = "AWS CodeBuild build environment type (LINUX_CONTAINER for x86_64 or ARM_CONTAINER for ARM64 Graviton)."
  type        = string
  default     = "LINUX_CONTAINER"

  validation {
    condition     = contains(["LINUX_CONTAINER", "ARM_CONTAINER"], var.environment_type)
    error_message = "environment_type must be either LINUX_CONTAINER or ARM_CONTAINER."
  }
}

variable "existing_connection_arn" {
  description = "Optional existing AWS CodeConnections GitHub connection ARN to reuse instead of creating a new connection."
  type        = string
  default     = ""
}

variable "github_org" {
  description = "GitHub organization name authorized for the org-level CodeBuild runner webhook."
  type        = string
  default     = "pnwairfire"
}

variable "host_kernel" {
  description = "CodeBuild host OS kernel (LINUX_KERNEL_6 = Amazon Linux 2023; set null for ARM_CONTAINER)."
  type        = string
  default     = "LINUX_KERNEL_6"
  nullable    = true
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention period in days for CodeBuild runner logs."
  type        = number
  default     = 14
}

variable "project_name" {
  description = "AWS CodeBuild project name (referenced in GitHub Actions runs-on labels)."
  type        = string
}
