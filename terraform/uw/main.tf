moved {
  from = aws_codeconnections_connection.github
  to   = module.runner.aws_codeconnections_connection.github
}

module "runner" {
  source = "../modules/codebuild_runner"

  github_org      = var.github_org
  connection_name = "pnwairfire-github"
  project_name    = var.project_name
}

module "runner_arm64" {
  source = "../modules/codebuild_runner"

  github_org              = var.github_org
  existing_connection_arn = module.runner.codeconnection_arn
  project_name            = var.arm64_project_name
  environment_type        = "ARM_CONTAINER"
  build_image             = "aws/codebuild/amazonlinux-aarch64-standard:3.0"
  host_kernel             = null
}
