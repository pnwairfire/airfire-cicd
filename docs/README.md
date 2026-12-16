---
title: "AirFire CI/CD Workflows & Engineering Standards"
description: "Reusable GitHub Actions workflows, AWS CodeBuild runners, keyless OIDC deployment rules, and pull-based documentation sync across pnwairfire."
tags:
  - cicd
  - hub
  - explanation
---

# AirFire CI/CD Workflows & Engineering Standards

`pnwairfire/airfire-cicd` hosts the reusable GitHub Actions workflows (pinned by immutable SemVer tag, currently `@v1.7.1`), the `run-local-ci` pre-commit CLI, and the Terraform configurations for our dual-account AWS CodeBuild runners across UW (`545607068190`) and EPA (`339712853872`).

| Guide | What It Covers |
| :--- | :--- |
| [Onboarding, Local CI & Workflow Releases](./onboarding-and-local-ci.md) | Installing `run-local-ci`, adding `.github/workflows/*.yml` callers, migrating repositories, and tagging immutable SemVer releases (`@v1.7.1`). |
| [AWS OIDC, Environments & Secrets](./aws-oidc-and-environments.md) | Keyless IAM OIDC setup, `dev`/`staging`/`prod` deployment gates, concurrency locks, and `vars.*` vs AWS Secrets Manager. |
| [Reusable Workflows & IAM Trust Reference](./workflows-and-iam-reference.md) | Input tables for all four `reusable-*.yml@v1.7.1` workflows, caller archetypes, IAM trust policy JSON, and numeric `pnwairfire` repo IDs. |
| [Architecture Decision Records (ADRs)](./explanation/adr/README.md) | Decision log including [ADR-CICD-0001](./explanation/adr/ADR-CICD-0001-org-level-aws-codebuild-github-actions-runner.md) on ephemeral UW/EPA AWS CodeBuild runners. |

## Hub-and-Spoke Reusable Workflow Model

Service repositories do not copy-paste standalone lint or test pipelines. Each repository keeps a thin caller workflow under `.github/workflows/` invoking an explicit immutable SemVer release (`pnwairfire/airfire-cicd/.github/workflows/reusable-<type>.yml@v1.7.1`):

```text
pnwairfire/airfire-cicd (@v1.7.1)
  |-- reusable-docs.yml       (frontmatter, hub checks, markdownlint-cli2)
  |-- reusable-python.yml     (uv, Python 3.12, ruff, ty, k6, pytest)
  |-- reusable-node.yml       (Node 20/22, npm/pnpm cache, lint, test, build)
  +-- reusable-terraform.yml  (Terraform 1.14.0 fmt, tflint, multi-module validate)
```

Caller templates live in `examples/` rather than `.github/workflows/` so example push triggers can never fire accidental builds inside `airfire-cicd`.

Releases are tagged exclusively with immutable SemVer point tags (`v1.6.0`, `v1.7.0`, `v1.7.1`). Downstream repositories pin explicit SemVer tags (`@v1.7.1`) rather than floating `@v1` aliases so workflow commit hashes never drift silently or behave inconsistently across GitHub Actions reruns.

## Team Operations & Pre-Commit Gate

AirFire is a small interagency engineering and wildfire research group across USFS, DRI, and UW. We do not run a 24/7 NOC, PagerDuty rotations, or tiered escalation trees. CloudWatch and Grafana alarms post directly to Slack `#fasm-alerts`, and engineers claim active troubleshooting in `#fasm-alerts` / `#critical`.

Because broken pushes create avoidable alert noise and burn runner minutes, every contributor and AI agent runs `run-local-ci` locally before committing:

```bash
run-local-ci
```

All changes land through short-lived feature-branch pull requests against `main` with SSH or GPG commit signing enabled (`commit.gpgsign = true`).

## Deployment Footprints Across UW and EPA Accounts

Workloads split across two AWS accounts based on system ownership:

| AWS Account | Primary Workloads | Common Deployment Pattern |
| :--- | :--- | :--- |
| **UW (`545607068190`)** | `prefect-af-managed` ETL clusters, `knowledge-base` Zensical portal, `outlook-viewer-v2`, `outlook-pdf`, `monitoring-v5` | ECR image push (`sha-<commit>` + tag) and `aws ecs update-service --force-new-deployment`, or Prefect flow deployment registration. |
| **EPA (`339712853872`)** | `tileserver-pwfsl` (`tileserver-pwfsl-db`), `fasm-v4`, `smoke-airnow-gov`, `near-me-web-service`, `airfire-auth`, `airfire-edge-infra`, `airfire-observability` | ECS Fargate rolling updates behind CloudFront/ALB, `uv`-bundled EventBridge Lambda sentries, or two-pass S3 + CloudFront SPA syncs. |

Frontend SPAs (`fasm-v4`, `smoke-airnow-gov`, `outlook-viewer-v2`) use a two-pass S3 sync to prevent `ChunkLoadError` races during rollouts: upload fingerprinted `/assets/*` first with `Cache-Control: public, max-age=31536000, immutable`, upload `index.html` second with `Cache-Control: no-cache, no-store, must-revalidate`, and invalidate `/index.html` on CloudFront.

## Pull-Based Documentation Aggregation (No Deploy Keys)

Service repositories never hold SSH deploy keys or Personal Access Tokens with write access to `pnwairfire/knowledge-base`. Earlier push-on-merge scripts required privileged write secrets in every repo and hit push races when multiple PRs merged together.

Instead, documentation flows one way via pull aggregation:
1. Contributors edit Markdown inside each service repo's `docs/` directory and validate it on PRs with `reusable-docs.yml@v1.7.1`.
2. `pnwairfire/knowledge-base/catalog.yaml` registers the 7 upstream documentation sources (`airfire-cicd`, `airfire-auth`, `airfire-observability`, `airfire-edge-infra`, `prefect-af-managed`, `tileserver-pwfsl`, and `fasm-v4`):
   ```yaml
   sources:
     - repo: "pnwairfire/airfire-cicd"
       branch: "main"
       source_dir: "docs"
       dest_dir: "docs/services/platform/cicd"
       description: "AirFire CI/CD pipelines"
     - repo: "pnwairfire/fasm-v4"
       branch: "main"
       source_dir: "docs"
       dest_dir: "docs/services/fasm/web-app"
       description: "Fire and Smoke Map web client"
   ```
3. Every 4 hours (and on manual dispatch), `knowledge-base` runs `scripts/aggregate_docs.py` with a read-only GitHub App token, maps `README.md` to `index.md`, prunes deleted upstream files, updates `zensical.toml`, and rolls out the static Zensical Nginx container on ECS.
