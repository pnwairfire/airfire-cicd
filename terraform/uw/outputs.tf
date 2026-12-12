output "arm64_codebuild_project_name" {
  description = "Name of the UW AWS CodeBuild ARM64 project."
  value       = module.runner_arm64.codebuild_project_name
}

output "arm64_runs_on_expression" {
  description = "GitHub Actions runs-on expression targeting the UW ARM64 CodeBuild runner."
  value       = module.runner_arm64.runs_on_expression
}

output "codebuild_project_name" {
  description = "Name of the UW AWS CodeBuild project."
  value       = module.runner.codebuild_project_name
}

output "codeconnection_arn" {
  description = "ARN of the UW AWS CodeConnections GitHub connection."
  value       = module.runner.codeconnection_arn
}

output "codeconnection_console_url" {
  description = "AWS Console URL to authorize the pending UW GitHub connection."
  value       = module.runner.codeconnection_console_url
}

output "codeconnection_status" {
  description = "Current status of the UW AWS CodeConnections GitHub connection."
  value       = module.runner.codeconnection_status
}

output "runs_on_expression" {
  description = "GitHub Actions runs-on expression targeting the UW CodeBuild runner."
  value       = module.runner.runs_on_expression
}
