---
title: "Onboarding Repositories, Local CI & Workflow Releases"
description: "Install and run run-local-ci, onboard repositories to reusable @v1.6.0 workflows, and publish immutable SemVer workflow releases in airfire-cicd."
tags:
  - cicd
  - how-to
  - operations
---

# Onboarding Repositories, Local CI & Workflow Releases

Use `run-local-ci` on your workstation to run the exact same quality gates as GitHub Actions before committing, and wire repositories to immutable SemVer tags on `pnwairfire/airfire-cicd` (currently `@v1.6.0`) via thin caller workflows.

## 1. Install and Update `run-local-ci`

Requires Python 3.11+, Git, and Astral `uv` (`curl -LsSf https://astral.sh/uv/install.sh | sh`). Ensure `~/.local/bin` is on your `PATH`, then fetch the script from `v1.6.0` (or `main`) using `gh`:

```bash
gh api repos/pnwairfire/airfire-cicd/contents/scripts/run-local-ci?ref=v1.6.0 \
  -H "Accept: application/vnd.github.raw" > ~/.local/bin/run-local-ci
chmod +x ~/.local/bin/run-local-ci
run-local-ci --version
```

Re-run the same `gh api` command when upgrading to a newer SemVer release. If you prefer `curl`:

```bash
curl -fsSL -H "Authorization: token $(gh auth token)" \
  https://raw.githubusercontent.com/pnwairfire/airfire-cicd/v1.6.0/scripts/run-local-ci \
  -o ~/.local/bin/run-local-ci
chmod +x ~/.local/bin/run-local-ci
```

### Everyday `run-local-ci` Commands

```bash
run-local-ci                        # Run all discovered pre-push hooks or workflow gates
run-local-ci --fix                  # Auto-format Python (ruff), Markdown, and Terraform first
run-local-ci --list                 # Dry-run: print discovered steps without executing
run-local-ci -C path/to/repo        # Target another repository checkout or worktree
run-local-ci --validate-docs docs   # Validate docs/ frontmatter and hub READMEs directly
```

| Flag | Behavior |
| :--- | :--- |
| `--fix` | Runs `uv run ruff check --fix .`, `uv run ruff format .`, `npx --yes markdownlint-cli2 --fix "**/*.md"`, and `terraform fmt -recursive .` before verification. Inspect `git diff` afterward. |
| `--list` | Prints discovered workflows, jobs, and shell commands without running them. |
| `-C, --dir <PATH>` | Targets a specific repository or subdirectory (defaults to current working directory). |
| `--workflow <FILE>` | Filters execution to a single workflow filename (for example, `python-ci.yml` or `docs-ci.yml`). |
| `--job <ID>` | Filters execution to a single job ID. |
| `--hook` | Forces execution of `scripts/git-hooks/pre-push` or `.git/hooks/pre-push`. |
| `--validate-docs [DIR]` | Runs frontmatter and namespace hub validation on `DIR` (default `docs`). |
| `--act` | Executes `pull_request` jobs inside Docker via `gh act` (`gh extension install nektos/gh-act`). |
| `-v, --verbose` | Streams full stdout and stderr for passing steps. |
| `--version` | Prints the CLI version (`1.3.0`) and exits. |

## 2. Onboard or Migrate a Repository to Reusable Workflows

1. **Add caller workflow(s) under `.github/workflows/`**: Replace ad-hoc lint/test scripts with calls pinned to an explicit SemVer tag such as `reusable-*.yml@v1.6.0` (see [Reusable Workflows & IAM Trust Reference](./workflows-and-iam-reference.md) for all inputs and `examples/` templates). For private repositories, route jobs to the account-matching AWS CodeBuild runner (`codebuild-uw` or `codebuild-epa`) and check the repository under GitHub Organization Settings -> Installed GitHub Apps -> *AWS Connector for GitHub*:
   ```yaml
   name: Continuous Integration

   on:
     pull_request:
       branches: [main]
     push:
       branches: [main]
     workflow_dispatch:

   permissions:
     contents: read

   jobs:
     docs-ci:
       uses: pnwairfire/airfire-cicd/.github/workflows/reusable-docs.yml@v1.6.0
       with:
         runs-on: "codebuild-epa"
         docs_path: "docs"

     python-ci:
       uses: pnwairfire/airfire-cicd/.github/workflows/reusable-python.yml@v1.6.0
       with:
         runs-on: "codebuild-epa"
         python-version: "3.12"
         run-ruff: true
         run-ty: true
         run-tests: true
   ```
2. **Prepare `docs/` frontmatter and hubs**: Include `docs/README.md` (and a `README.md` in any subdirectory that directly contains `.md` files; pass-through folders like `docs/explanation/` holding only `adr/` or `aar/` need no `README.md`). Regular pages use 3 frontmatter keys (`title`, `description`, `tags`); `ADR-*.md` files add `date` and `dateCreated`:
   ```yaml
   ---
   title: "Service Architecture"
   description: "ECS Fargate topology, PostGIS connection limits, and deployment commands."
   tags:
     - explanation
   ---
   ```
3. **Remove legacy push-sync keys**: Delete any old `sync-docs-to-knowledge-base.yml` workflows and `KNOWLEDGE_BASE_DEPLOY_KEY` secrets. If the repository contributes to `wiki.airfire.org`, add an entry to `pnwairfire/knowledge-base/catalog.yaml`.
4. **Verify locally and open a PR**: Run `run-local-ci` until every gate exits `0`, commit on a feature branch, and enable required status checks on `main` once the first GitHub Actions run succeeds.

## 3. Release Workflow Updates in `airfire-cicd`

When modifying `.github/workflows/reusable-*.yml` or `scripts/run-local-ci` inside `pnwairfire/airfire-cicd`:

1. Validate workflow schemas, Python checks, unit tests, and Markdown locally:
   ```bash
   actionlint .github/workflows/*.yml examples/*.yml
   uv run ruff check .
   uv run ruff format --check .
   uv run pytest -v
   ./scripts/run-local-ci
   ```
2. Merge the feature branch PR into `main`, then pull `main` locally and cut a new immutable SemVer tag (never force-move existing tags):
   ```bash
   git checkout main && git pull origin main
   git tag -a v1.6.0 -m "Release v1.6.0: allow pass-through explanation dirs and 3-field frontmatter"
   git push origin v1.6.0
   ```

Downstream repositories upgrade explicitly by bumping `@v1.5.0` -> `@v1.6.0` in their caller workflows, ensuring reproducible builds and eliminating floating-tag SHA ambiguity.
