from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RUN_LOCAL_CI_PATH = REPO_ROOT / "scripts" / "run-local-ci"
REUSABLE_DOCS_PATH = REPO_ROOT / ".github" / "workflows" / "reusable-docs.yml"


def _load_validate_documentation():
    loader = importlib.machinery.SourceFileLoader("run_local_ci", str(RUN_LOCAL_CI_PATH))
    spec = importlib.util.spec_from_loader("run_local_ci", loader)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_documentation


validate_documentation = _load_validate_documentation()


def _extract_reusable_docs_python() -> str:
    wf_text = REUSABLE_DOCS_PATH.read_text(encoding="utf-8")
    match = re.search(
        r"python3 - << 'PYEOF'\n(.*?)\n\s*PYEOF",
        wf_text,
        flags=re.DOTALL,
    )
    assert match is not None, "Could not locate inline PYEOF validator in reusable-docs.yml"
    lines = match.group(1).splitlines()
    non_empty_indents = [len(line) - len(line.lstrip()) for line in lines if line.strip()]
    min_indent = min(non_empty_indents) if non_empty_indents else 0
    return "\n".join(line[min_indent:] if len(line) >= min_indent else "" for line in lines)


def _run_workflow_validator(docs_dir: Path) -> subprocess.CompletedProcess[str]:
    code = _extract_reusable_docs_python()
    env = os.environ.copy()
    env["INPUT_DOCS_PATH"] = str(docs_dir)
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_passthrough_explanation_dir_without_readme_passes(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    adr = docs / "explanation" / "adr"
    adr.mkdir(parents=True)
    (docs / "README.md").write_text(
        '---\ntitle: "Hub"\ndescription: "Service hub."\ntags: [reference]\n---\n# Hub\n',
        encoding="utf-8",
    )
    (adr / "README.md").write_text(
        '---\ntitle: "ADRs"\ndescription: "Decision log."\ntags: [adr]\n---\n# ADRs\n',
        encoding="utf-8",
    )
    (adr / "ADR-CICD-0001-runners.md").write_text(
        '---\ntitle: "ADR-CICD-0001: Runners"\ndescription: "CodeBuild runners."\n'
        "date: 2026-11-25T00:00:00.000Z\ntags: [adr, explanation]\n"
        "dateCreated: 2026-11-25T00:00:00.000Z\n---\n# ADR\n",
        encoding="utf-8",
    )
    assert validate_documentation(docs) == 0
    assert _run_workflow_validator(docs).returncode == 0


def test_adr_missing_date_or_date_created_fails(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "README.md").write_text(
        '---\ntitle: "Hub"\ndescription: "Hub."\ntags: [hub]\n---\n# Hub\n',
        encoding="utf-8",
    )
    adr_file = docs / "ADR-CICD-0001-test.md"

    # Missing both date and dateCreated fails
    adr_file.write_text(
        '---\ntitle: "ADR-CICD-0001: Test"\ndescription: "Missing dates."\ntags: [adr]\n---\n# ADR\n',
        encoding="utf-8",
    )
    assert validate_documentation(docs) == 1
    assert _run_workflow_validator(docs).returncode == 1

    # Missing dateCreated alone fails
    adr_file.write_text(
        '---\ntitle: "ADR-CICD-0001: Test"\ndescription: "Missing dateCreated."\n'
        "date: 2026-11-25T00:00:00.000Z\ntags: [adr]\n---\n# ADR\n",
        encoding="utf-8",
    )
    assert validate_documentation(docs) == 1
    assert _run_workflow_validator(docs).returncode == 1

    # Both date and dateCreated present passes without published/editor
    adr_file.write_text(
        '---\ntitle: "ADR-CICD-0001: Test"\ndescription: "Valid 5-field ADR."\n'
        "date: 2026-11-25T00:00:00.000Z\ntags: [adr]\n"
        "dateCreated: 2026-11-25T00:00:00.000Z\n---\n# ADR\n",
        encoding="utf-8",
    )
    assert validate_documentation(docs) == 0
    assert _run_workflow_validator(docs).returncode == 0


def test_subdir_with_direct_md_requires_hub_and_root_requires_hub(tmp_path: Path) -> None:
    # 1. Subdirectory has a direct .md file without README.md or index.md -> fails
    docs_sub = tmp_path / "docs_sub"
    sub = docs_sub / "guides"
    sub.mkdir(parents=True)
    (docs_sub / "README.md").write_text(
        '---\ntitle: "Hub"\ndescription: "Hub."\ntags: [hub]\n---\n# Hub\n',
        encoding="utf-8",
    )
    (sub / "setup.md").write_text(
        '---\ntitle: "Setup"\ndescription: "Setup guide."\ntags: [how-to]\n---\n# Setup\n',
        encoding="utf-8",
    )
    assert validate_documentation(docs_sub) == 1
    assert _run_workflow_validator(docs_sub).returncode == 1

    # 2. Root docs_dir has nested .md files but no root README.md/index.md -> fails
    docs_no_root = tmp_path / "docs_no_root"
    adr = docs_no_root / "explanation" / "adr"
    adr.mkdir(parents=True)
    (adr / "README.md").write_text(
        '---\ntitle: "ADRs"\ndescription: "Decision log."\ntags: [adr]\n---\n# ADRs\n',
        encoding="utf-8",
    )
    assert validate_documentation(docs_no_root) == 1
    assert _run_workflow_validator(docs_no_root).returncode == 1


def test_backward_compatible_with_published_editor_and_enforces_lengths_and_nonempty_tags(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "README.md").write_text(
        '---\ntitle: "Legacy Hub"\ndescription: "Legacy fields allowed."\n'
        "published: true\neditor: markdown\ntags: [hub]\n---\n# Legacy Hub\n",
        encoding="utf-8",
    )
    assert validate_documentation(docs) == 0
    assert _run_workflow_validator(docs).returncode == 0

    # Empty tags list must fail
    (docs / "empty-tags.md").write_text(
        '---\ntitle: "Empty Tags"\ndescription: "No tags."\ntags: []\n---\n# Empty\n',
        encoding="utf-8",
    )
    assert validate_documentation(docs) == 1
    assert _run_workflow_validator(docs).returncode == 1
    (docs / "empty-tags.md").unlink()

    # Description exceeding 255 chars must fail
    overlong = "a" * 256
    (docs / "overlong.md").write_text(
        f'---\ntitle: "Valid"\ndescription: "{overlong}"\ntags: [reference]\n---\n# Long\n',
        encoding="utf-8",
    )
    assert validate_documentation(docs) == 1
    assert _run_workflow_validator(docs).returncode == 1
