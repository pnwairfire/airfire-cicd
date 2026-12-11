---
title: "Reusable Workflows, Caller Archetypes & IAM Trust Reference"
description: "Input parameters for all four reusable @v1.6.0 workflows, caller archetype mappings, IAM OIDC trust policy JSON templates, and pnwairfire repo IDs."
tags:
  - cicd
  - reference
  - catalog
---

# Reusable Workflows, Caller Archetypes & IAM Trust Reference

Parameter reference for the four `workflow_call` templates in `pnwairfire/airfire-cicd` (pinned via immutable SemVer tags such as `@v1.6.0`), standard repository caller archetypes in `examples/`, and AWS IAM OIDC trust policies across UW (`545607068190`) and EPA (`339712853872`).

## 1. Reusable Workflows (`@v1.6.0`)

All four workflows accept `runs-on` (`"ubuntu-latest"` by default for public repositories; pass `"codebuild-uw"` or `"codebuild-epa"` on private repositories to route jobs to the ephemeral AWS CodeBuild runner fleet defined in [ADR-CICD-0001](./explanation/adr/ADR-CICD-0001-org-level-aws-codebuild-github-actions-runner.md)).

### `reusable-docs.yml@v1.6.0`

Caller URI: `pnwairfire/airfire-cicd/.github/workflows/reusable-docs.yml@v1.6.0`

| Input | Type | Default | Behavior |
| :--- | :--- | :--- | :--- |
| `docs_path` | `string` | `"docs"` | Relative path to the Markdown documentation directory. |
| `validate_frontmatter` | `boolean` | `true` | Requires `title` (`<= 255` chars), `description` (`<= 255` chars), and non-empty `tags` list on all `.md` files (`date` and `dateCreated` also required on `ADR-*.md`), plus `README.md` or `index.md` on `docs_path` and any subdirectory with direct `.md` files. |
| `run_markdownlint` | `boolean` | `true` | Runs `npx --yes markdownlint-cli2 "${docs_path}/**/*.md"`. |
| `runs-on` | `string` | `"ubuntu-latest"` | Runner label (`"ubuntu-latest"`, `"codebuild-uw"`, or `"codebuild-epa"`). |

### `reusable-python.yml@v1.6.0`

Caller URI: `pnwairfire/airfire-cicd/.github/workflows/reusable-python.yml@v1.6.0`

| Input | Type | Default | Behavior |
| :--- | :--- | :--- | :--- |
| `python-version` | `string` | `"3.12"` | Python version installed via `uv python install`. |
| `run-ruff` | `boolean` | `true` | Runs `uv run ruff check .` and `uv run ruff format --check .`. |
| `run-tests` | `boolean` | `true` | Runs `uv run pytest` when `tests/` or `test_*.py` files exist. |
| `pytest-args` | `string` | `"-v"` | Arguments forwarded to `uv run pytest`. |
| `run-ty` | `boolean` | `false` | Runs `uv run ty check src/` when `ty` is installed in the project environment. |
| `install-k6` | `boolean` | `false` | Installs the Grafana `k6` CLI binary (`grafana/setup-k6-action@v1`) before pytest runs. |
| `working-directory` | `string` | `"."` | Subdirectory containing `pyproject.toml` or `requirements.txt`. |
| `runs-on` | `string` | `"ubuntu-latest"` | Runner label (`"ubuntu-latest"`, `"codebuild-uw"`, or `"codebuild-epa"`). |

### `reusable-node.yml@v1.6.0`

Caller URI: `pnwairfire/airfire-cicd/.github/workflows/reusable-node.yml@v1.6.0`

| Input | Type | Default | Behavior |
| :--- | :--- | :--- | :--- |
| `node-version` | `string` | `"20"` | Node.js version provisioned via `actions/setup-node@v4` (pass `"22"` for Node 22 LTS projects). |
| `package-manager` | `string` | `"npm"` | Dependency cache backend (`"npm"` or `"pnpm"`). |
| `run-lint` | `boolean` | `true` | Runs `npm run lint --if-present`. |
| `run-test` | `boolean` | `true` | Runs `npm test --if-present`. |
| `run-build` | `boolean` | `true` | Runs `npm run build --if-present`. |
| `working-directory` | `string` | `"."` | Subdirectory containing `package.json`. |
| `runs-on` | `string` | `"ubuntu-latest"` | Runner label (`"ubuntu-latest"`, `"codebuild-uw"`, or `"codebuild-epa"`). |

### `reusable-terraform.yml@v1.6.0`

Caller URI: `pnwairfire/airfire-cicd/.github/workflows/reusable-terraform.yml@v1.6.0`

| Input | Type | Default | Behavior |
| :--- | :--- | :--- | :--- |
| `terraform-version` | `string` | `"1.14.0"` | Terraform CLI version (`>= 1.10` required for native S3 `use_lockfile = true`). |
| `working-directory` | `string` | `"."` | Root directory scanned recursively for `*.tf` modules. |
| `run-fmt` | `boolean` | `true` | Runs `terraform fmt -check -recursive .`. |
| `run-validate` | `boolean` | `true` | Runs `terraform init -backend=false -input=false && terraform validate` in each discovered module directory. |
| `run-tflint` | `boolean` | `true` | Runs `tflint --init && tflint --recursive` (`tflint v0.51.0`). |
| `runs-on` | `string` | `"ubuntu-latest"` | Runner label (`"ubuntu-latest"`, `"codebuild-uw"`, or `"codebuild-epa"`). |

## 2. Consumer Caller Archetypes (`examples/`)

| Archetype | Repository Signals | Example Repositories | Caller Template | Called Workflows |
| :--- | :--- | :--- | :--- | :--- |
| **Python Service / ETL** | `pyproject.toml`, `uv.lock`, `src/`, `tests/` | `prefect-af-managed`, `airfire-observability` | [consumer-python-ci.yml](../examples/consumer-python-ci.yml) | `reusable-docs.yml`, `reusable-python.yml` |
| **Node.js Web App / SPA** | `package.json`, `package-lock.json`, `src/` | `fasm-v4`, `smoke-airnow-gov`, `outlook-viewer-v2`, `fasm-shared` | [consumer-node-ci.yml](../examples/consumer-node-ci.yml) | `reusable-docs.yml`, `reusable-node.yml` |
| **Terraform Infrastructure** | `*.tf`, `terraform/`, `environments/` | `airfire-auth`, `airfire-edge-infra`, `tileserver-pwfsl` | [consumer-terraform-ci.yml](../examples/consumer-terraform-ci.yml) | `reusable-docs.yml`, `reusable-terraform.yml` |
| **Polyglot Monorepo** | Multi-runtime subdirectories (`backend/`, `frontend/`, `terraform/`) | Composite API + SPA repositories | [consumer-polyglot-ci.yml](../examples/consumer-polyglot-ci.yml) | `reusable-docs.yml`, `reusable-python.yml`, `reusable-node.yml` |

## 3. AWS IAM OIDC Trust Policies

GitHub enforces immutable OIDC subject claims (`use_immutable_subject: true`), embedding the numeric organization ID (`@11236785` for `pnwairfire`) and numeric repository ID (`@<REPO_ID>`) into `token.actions.githubusercontent.com:sub` to prevent repository-rename (`repo-jacking`) takeover attacks.

| Fixed STS Claim | Required Value |
| :--- | :--- |
| `Principal.Federated` | `arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com` |
| `Action` | `sts:AssumeRoleWithWebIdentity` |
| `token.actions.githubusercontent.com:aud` | `sts.amazonaws.com` |
| `token.actions.githubusercontent.com:sub` | `repo:pnwairfire@11236785/<REPO_NAME>@<REPO_ID>:<scope>` |

Never grant org-wide wildcards (`repo:pnwairfire@11236785/*`), never omit the `sts.amazonaws.com` audience check, and always update the AWS IAM trust policy *before* enabling `use_immutable_subject: true` on a repository.

### Environment-Scoped Production Role (`:environment:prod`)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "GitHubActionsOIDCProdEnvironment",
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": "repo:pnwairfire@11236785/<REPO_NAME>@<REPO_ID>:environment:prod"
        }
      }
    }
  ]
}
```

For branch-scoped development roles, replace `:environment:prod` with `:ref:refs/heads/main`. For SemVer tag-scoped release roles without a GitHub Environment gate, match `token.actions.githubusercontent.com:sub` under `Condition.StringLike` against `"repo:pnwairfire@11236785/<REPO_NAME>@<REPO_ID>:ref:refs/tags/v*"`.

### `pnwairfire` (`@11236785`) Numeric Repository IDs

Query any newer repository ID via `gh api repos/pnwairfire/<repo> --jq '.id'` and inspect its active OIDC claim mode via `gh api repos/pnwairfire/<repo>/actions/oidc/customization/sub`:

| Repository (`pnwairfire/<repo>`) | Numeric Repo ID | AWS Account | Immutable Subject Prefix |
| :--- | :--- | :--- | :--- |
| `airfire-auth` | `1326940573` | EPA (`339712853872`) | `repo:pnwairfire@11236785/airfire-auth@1326940573` |
| `airfire-cicd` | `1277308994` | UW / EPA | `repo:pnwairfire@11236785/airfire-cicd@1277308994` |
| `airfire-observability` | `1393813150` | UW / EPA | `repo:pnwairfire@11236785/airfire-observability@1393813150` |
| `airfire-shared-ui` | `1184619821` | EPA (`339712853872`) | `repo:pnwairfire@11236785/airfire-shared-ui@1184619821` |
| `cmap-stack` | `1263170154` | UW (`545607068190`) | `repo:pnwairfire@11236785/cmap-stack@1263170154` |
| `elwood-pipeline` | `1295957651` | UW (`545607068190`) | `repo:pnwairfire@11236785/elwood-pipeline@1295957651` |
| `fasm-historical-service` | `1210101005` | UW (`545607068190`) | `repo:pnwairfire@11236785/fasm-historical-service@1210101005` |
| `fasm-pipeline` | `1292764358` | UW (`545607068190`) | `repo:pnwairfire@11236785/fasm-pipeline@1292764358` |
| `fasm-v4` | `579201684` | EPA (`339712853872`) | `repo:pnwairfire@11236785/fasm-v4@579201684` |
| `inciweb-pipeline` | `1296020599` | UW (`545607068190`) | `repo:pnwairfire@11236785/inciweb-pipeline@1296020599` |
| `knowledge-base` | `1365025430` | UW (`545607068190`) | `repo:pnwairfire@11236785/knowledge-base@1365025430` |
| `monitoring-v5` | `1310207779` | UW (`545607068190`) | `repo:pnwairfire@11236785/monitoring-v5@1310207779` |
| `outlook-pdf` | `1019676471` | UW (`545607068190`) | `repo:pnwairfire@11236785/outlook-pdf@1019676471` |
| `outlook-viewer-v2` | `1280566862` | UW (`545607068190`) | `repo:pnwairfire@11236785/outlook-viewer-v2@1280566862` |
| `prefect-af-managed` | `1279653924` | UW (`545607068190`) | `repo:pnwairfire@11236785/prefect-af-managed@1279653924` |
| `prefect-af-mock` | `1276512755` | UW (`545607068190`) | `repo:pnwairfire@11236785/prefect-af-mock@1276512755` |
| `smoke-airnow-gov` | `1267726073` | EPA (`339712853872`) | `repo:pnwairfire@11236785/smoke-airnow-gov@1267726073` |
| `tileserver-pwfsl` | `561554527` | EPA (`339712853872`) | `repo:pnwairfire@11236785/tileserver-pwfsl@561554527` |
| `weatherlayers-pwfsl` | `1149482117` | UW (`545607068190`) | `repo:pnwairfire@11236785/weatherlayers-pwfsl@1149482117` |
