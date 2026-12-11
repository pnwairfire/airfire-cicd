---
title: "ADR-CICD-0001: Org-Level Ephemeral AWS CodeBuild GitHub Actions Runners (UW and EPA)"
description: "Adopt dual-account ephemeral AWS CodeBuild GitHub Actions runners (UW and EPA) with opt-in workflow routing to bypass GitHub Free-tier private-repo quota exhaustion."
date: 2026-11-25T10:15:00.000Z
tags:
  - airfire-cicd
  - explanation
  - adr
dateCreated: 2026-11-25T10:15:00.000Z
---

# ADR-CICD-0001: Org-Level Ephemeral AWS CodeBuild GitHub Actions Runners (UW and EPA)

- **Status:** Accepted
- **Date:** 2026-11-25
- **Author / Implementer:** Robb Lankston
- **Domain:** CI/CD Infrastructure, AWS CodeBuild, GitHub Actions, Cloud Security

## 1. Context & Problem Statement

The `pnwairfire` GitHub organization runs on the GitHub Free plan, which includes 2,000 Linux Actions minutes per month for private repositories with a `0 USD` spending limit and no payment method on file. On 2026-11-24, private-repository usage hit 2,008.0 billed minutes (`prefect-af-managed` 934m, `fasm-v4` 247m, `outlook-viewer-v2` 203m, `knowledge-base` 137m, `tileserver-pwfsl` 114m), blocking all private-repository CI and CD runs until the monthly reset.

Prior months (July: 1,977m, August: 1,704m, September: 1,527m, October: 1,101m) confirmed 2,000 minutes/month is a recurring ceiling. Public repositories (including `airfire-cicd`) receive unlimited free `ubuntu-latest` minutes and do not draw down the private-repository quota.

## 2. Decision Drivers

- Unblock private-repository CI/CD immediately without a GitHub organization credit card or paid Team plan.
- Zero idle infrastructure cost and low active compute cost (`0.005 USD/min` on `BUILD_GENERAL1_SMALL`, below GitHub's `0.006 USD/min` overage rate).
- Separate UW (`545607068190`) vs EPA (`339712853872`) AWS billing attribution.
- Native `docker build` support (`privileged_mode = true`) for ECS Fargate image builds.
- Prevent public-repository fork PRs from invoking AWS compute while preserving per-repository keyless GitHub OIDC (`aws-actions/configure-aws-credentials@v4`) IAM trust boundaries.
- Opt-in migration so untouched repositories stay on `ubuntu-latest`.

## 3. Considered Options

| Option | Summary | Pros | Cons |
| :--- | :--- | :--- | :--- |
| **1. Dual-Account Ephemeral AWS CodeBuild Runners (Chosen)** | Shared `terraform/modules/codebuild_runner/` deployed in `terraform/uw/` (`pnwairfire-uw-gh-runner`) and `terraform/epa/` (`pnwairfire-epa-gh-runner`) via AWS CodeConnections (*AWS Connector for GitHub* App scoped only to selected private repos). | `0 USD` idle cost; `0.005 USD/min` active Linux compute; fresh container per job; native Docker builds; zero static PATs; clean UW/EPA cost split; per-job `-build-general1-medium` overrides without Terraform edits. | One-time AWS Console OAuth handshake per account; minor `aws/codebuild/standard:8.0` tool differences vs `ubuntu-latest` (solved by explicit `setup-*` actions). |
| **2. Static EC2 Self-Hosted Runners** | Always-on `t3.medium` / `t4g.medium` EC2 VMs running `actions/runner`. | Warm local Docker layer cache; no GitHub App install required. | `25-30 USD/mo` idle EC2 cost per runner; OS patching and disk cleanup toil; shared mutable filesystem across jobs. |
| **3. Per-Repo CodeBuild with PATs** | Authenticate per-repository CodeBuild webhooks using GitHub Personal Access Tokens. | Avoids organization GitHub App prompt. | Static user-bound secrets requiring manual rotation. |

## 4. Decision Outcome

Adopted **Option 1**:

1. `terraform/modules/codebuild_runner/` provisions `aws_codeconnections_connection`, a 14-day `aws_cloudwatch_log_group`, a least-privilege `aws_iam_role` (CloudWatch Logs + CodeConnections only, zero AWS deployment permissions), `aws_codebuild_project` (`aws/codebuild/standard:8.0`, `host_kernel = "LINUX_KERNEL_6"` on Amazon Linux 2023, `BUILD_GENERAL1_SMALL`, `privileged_mode = true`, `concurrent_build_limit = 10`, 60m timeout), and a `GITHUB_ORGANIZATION` `WORKFLOW_JOB_QUEUED` webhook.
2. `terraform/uw/` (`pnwairfire-uw-gh-runner`, state bucket `global-terraform-state-545607068190`) serves UW-account private repos (`prefect-af-managed`, `knowledge-base`, `met-lakehouse`, `outlook-viewer-v2`).
3. `terraform/epa/` (`pnwairfire-epa-gh-runner`, state bucket `airfire-cicd-tfstate-339712853872-us-west-2`) serves EPA-account private repos (`fasm-v4`, `tileserver-pwfsl`, `smoke-airnow-gov`, `airfire-auth`, `airfire-edge-infra`, `airfire-observability`).
4. *AWS Connector for GitHub* is installed on `pnwairfire` with **Only select repositories** limited to private repos, keeping public repos on `ubuntu-latest`. All four `.github/workflows/reusable-*.yml` workflows accept `runs-on` (`"ubuntu-latest"` default, `"codebuild-uw"`, or `"codebuild-epa"`).
5. Deployment jobs continue assuming per-repository roles via `aws-actions/configure-aws-credentials@v4` with immutable OIDC subjects (`repo:pnwairfire@11236785/<repo>@<repo_id>:*`).

## 5. Verification & Operational Runbook

- Verify connection status in each account with `aws --profile <uw|epa> --region us-west-2 codeconnections list-connections` (`Status` must be `AVAILABLE`).
- Inspect recent runner build logs under CloudWatch log groups `/aws/codebuild/pnwairfire-uw-gh-runner` (`545607068190`) and `/aws/codebuild/pnwairfire-epa-gh-runner` (`339712853872`).
- Enroll a new private repository under GitHub Organization Settings -> Installed GitHub Apps -> *AWS Connector for GitHub* before adding `runs-on: "codebuild-uw"` or `runs-on: "codebuild-epa"`.
- Confirm public repositories remain unchecked in *AWS Connector for GitHub* so fork pull requests stay on free GitHub-hosted `ubuntu-latest` VMs.
- Append `-build-general1-medium` to direct CodeBuild `runs-on` labels (`codebuild-pnwairfire-uw-gh-runner-${{ github.run_id }}-${{ github.run_attempt }}-build-general1-medium`) for memory-heavy container builds.
- Remove `runs-on` in any caller workflow to fall back immediately to `ubuntu-latest`, or retag `v1` to `v1.4.1` in `airfire-cicd` for an org-wide rollback.
