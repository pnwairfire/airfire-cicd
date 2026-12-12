variable "arm64_project_name" {
  description = "AWS CodeBuild project name for UW-account ARM64 Graviton GitHub Actions runners."
  type        = string
  default     = "pnwairfire-uw-gh-runner-arm64"
}

variable "aws_profile" {
  description = "AWS CLI profile for local runs. Set to empty string in OIDC/CI environments."
  type        = string
  default     = "uw"
}

variable "aws_region" {
  description = "AWS region for the UW CodeBuild GitHub Actions runner."
  type        = string
  default     = "us-west-2"
}

variable "github_org" {
  description = "GitHub organization name authorized for the org-level CodeBuild runner webhook."
  type        = string
  default     = "pnwairfire"
}

variable "project_name" {
  description = "AWS CodeBuild project name for UW-account repositories."
  type        = string
  default     = "pnwairfire-uw-gh-runner"
}
