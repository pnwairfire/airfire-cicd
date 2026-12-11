---
title: "AWS OIDC Authentication, GitHub Environments & Secrets"
description: "Configure keyless AWS IAM OIDC roles, dev/staging/prod deployment gates, concurrency locks, and AWS Secrets Manager patterns."
tags:
  - cicd
  - how-to
  - operations
---

# AWS OIDC Authentication, GitHub Environments & Secrets

AirFire workflows never store static AWS access keys (`AKIA...`) in GitHub Secrets. Deployment jobs exchange short-lived GitHub OpenID Connect (OIDC) JWTs for AWS STS credentials scoped to a single repository and branch, tag, or GitHub Environment.

## 1. Configure AWS IAM OIDC Federation

Both the UW (`545607068190`) and EPA (`339712853872`) accounts already register the IAM OIDC identity provider for `https://token.actions.githubusercontent.com` with audience `sts.amazonaws.com`.

To onboard a new deployment role for a repository:

1. Look up the repository's immutable numeric ID and attach a scoped IAM trust policy from [Reusable Workflows & IAM Trust Reference](./workflows-and-iam-reference.md#3-aws-iam-oidc-trust-policies) (`repo:pnwairfire@11236785/<repo>@<repo_id>:...`):
   ```bash
   gh api repos/pnwairfire/<repo> --jq '.id'
   ```
2. Enable immutable OIDC subject claims on the GitHub repository *after* the IAM role trust policy accepts the `@11236785/<repo>@<repo_id>` subject:
   ```bash
   gh api -X PUT repos/pnwairfire/<repo>/actions/oidc/customization/sub \
     -F use_default=true \
     -F use_immutable_subject=true
   ```
3. Assume the role inside deployment jobs with explicit `id-token: write` permission and `audience: sts.amazonaws.com`:
   ```yaml
   permissions:
     id-token: write
     contents: read

   concurrency:
     group: cd-${{ github.workflow }}-${{ inputs.environment || (startsWith(github.ref, 'refs/tags/v') && 'prod') || 'dev' }}
     cancel-in-progress: false

   steps:
     - uses: actions/checkout@v4

     - name: Configure AWS Credentials (OIDC)
       uses: aws-actions/configure-aws-credentials@v4
       with:
         role-to-assume: ${{ vars.AWS_ROLE_TO_ASSUME }}
         aws-region: ${{ vars.AWS_REGION || 'us-west-2' }}
         audience: sts.amazonaws.com
   ```

When running Terraform inside an OIDC job on repositories that define `var.aws_profile`, export `TF_VAR_aws_profile=""` so the AWS provider uses the runner's STS environment credentials rather than looking up a named local CLI profile.

## 2. GitHub Environment Tiers & Concurrency Locks

Create matching environments under repository **Settings -> Environments** so `dev` and `prod` IAM role ARNs stay isolated and concurrent deploys queue cleanly (`cancel-in-progress: false` prevents a second merge from killing an in-flight Terraform apply or S3 sync mid-run):

| Environment | Trigger | Protection Rule | Typical IAM Trust Scope |
| :--- | :--- | :--- | :--- |
| `dev` | Push / PR merge to `main` | No manual approval gate | `:environment:dev` or `:ref:refs/heads/main` |
| `staging` | Push to `release/*` or `workflow_dispatch` | Branch filter (`main`, `release/*`) | `:environment:staging` |
| `prod` | SemVer release tags (`vM.m.r`) | Required reviewers enabled | `:environment:prod` or `:ref:refs/tags/v*` |
| `practice` | Parameterized `workflow_dispatch` (for example, Smoke Outlooks ARA training) | Restricted to team members | `:environment:practice` |

## 3. GitHub Variables vs GitHub Secrets vs AWS Secrets Manager

Keep non-secret identifiers visible in GitHub Variables and keep application runtime credentials inside AWS Secrets Manager rather than duplicating them into GitHub Secrets:

| Storage Location | What Belongs Here | Examples |
| :--- | :--- | :--- |
| **GitHub Variables (`vars.*`)** | Plaintext deployment metadata (repository-level or environment-scoped) | `AWS_ROLE_TO_ASSUME`, `AWS_REGION`, `S3_BUCKET`, `ECS_CLUSTER`, `CLOUDFRONT_DISTRIBUTION_ID` |
| **GitHub Secrets (`secrets.*`)** | Third-party CI-only tokens that cannot be federated via AWS OIDC | External SaaS API tokens or GitHub App private keys (`DOCS_INGEST_APP_PRIVATE_KEY`) |
| **AWS Secrets Manager / SSM** | Runtime database passwords, OIDC client secrets, Cloudflare tokens, Slack webhooks | Encrypted with customer-managed KMS keys and read at runtime by ECS task execution roles or via `aws secretsmanager get-secret-value` after OIDC role assumption |
