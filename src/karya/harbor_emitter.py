"""Emit strict Harbor v0.25.x containerized task packages from verified blueprints."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Sequence

from karya.analyzer import RepoSnapshot
from karya.blueprints import EditOp, TaskBlueprint, verify_blueprint_targets


def apply_edit_ops(root: Path, ops: Sequence[EditOp]) -> None:
    """Apply deterministic exact-match edits inside a workspace root."""
    for op in ops:
        target_file = root / op.rel_path
        if not target_file.is_file():
            raise FileNotFoundError(f"Target file not found: {target_file}")
        content = target_file.read_text(encoding="utf-8")
        count = content.count(op.target)
        if count != 1:
            raise ValueError(
                f"Expected 1 occurrence of target in {op.rel_path}, found {count}:\n{op.target[:120]}"
            )
        updated = content.replace(op.target, op.replacement, 1)
        target_file.write_text(updated, encoding="utf-8", newline="\n")


def generate_unified_diff(repo_path: Path, base_commit: str, ops: Sequence[EditOp]) -> str:
    """Apply EditOps in an isolated temp worktree and return exact `git diff`."""
    with tempfile.TemporaryDirectory(prefix="karya-diff-") as tmp:
        wt = Path(tmp) / "repo"
        subprocess.run(
            ["git", "-C", str(repo_path), "worktree", "add", "--detach", str(wt), base_commit],
            capture_output=True,
            text=True,
            check=True,
        )
        try:
            apply_edit_ops(wt, ops)
            proc = subprocess.run(
                ["git", "-C", str(wt), "diff", "--no-color"],
                capture_output=True,
                text=True,
                check=True,
            )
            if not proc.stdout.strip():
                raise RuntimeError("Generated unified diff is empty.")
            return proc.stdout
        finally:
            subprocess.run(
                ["git", "-C", str(repo_path), "worktree", "remove", "--force", str(wt)],
                capture_output=True,
                text=True,
            )


def _write_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def emit_harbor_task(
    snapshot: RepoSnapshot,
    bp: TaskBlueprint,
    output_dir: Path,
) -> Path:
    """Generate a complete Harbor v0.25.x task directory for a blueprint."""
    verify_blueprint_targets(snapshot, bp)
    repo_path = Path(snapshot.repo_path)
    patch_diff = generate_unified_diff(repo_path, snapshot.base_commit, bp.patch_ops)

    task_dir = output_dir / bp.task_id
    if task_dir.exists():
        shutil.rmtree(task_dir)
    task_dir.mkdir(parents=True, exist_ok=True)

    tags_toml = ", ".join(f'"{t}"' for t in bp.tags)
    task_toml = f'''version = "1.0"

[metadata]
task_id = "{bp.task_id}"
title = "{bp.title}"
repository = "{snapshot.repo_slug}"
base_commit = "{snapshot.base_commit}"
author_name = "Pushkar Kumar"
difficulty = "{bp.difficulty}"
category = "feature-development"
license = "BSD-3-Clause"
tags = [{tags_toml}]

[verifier]
timeout_sec = 300.0

[agent]
timeout_sec = 600.0

[environment]
build_timeout_sec = 600.0
cpus = 2
memory = "4G"
storage = "10G"
allow_internet = false
'''
    _write_lf(task_dir / "task.toml", task_toml)
    _write_lf(task_dir / "instruction.md", bp.instruction_md)

    dockerfile = f'''FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN git clone https://github.com/{snapshot.repo_slug}.git /app \\
    && git checkout {snapshot.base_commit} \\
    && pip install --no-cache-dir -e . "pytest>=8.0,<9.0"

CMD ["bash"]
'''
    _write_lf(task_dir / "environment" / "Dockerfile", dockerfile)

    solve_sh = f'''#!/bin/bash
set -euo pipefail

cd /app
git apply - <<'__KARYA_PATCH__'
{patch_diff}__KARYA_PATCH__
'''
    _write_lf(task_dir / "solution" / "solve.sh", solve_sh)

    _write_lf(task_dir / "tests" / bp.feature_test_filename, bp.feature_test_code)
    _write_lf(
        task_dir / "tests" / "fail_to_pass.json",
        json.dumps(list(bp.fail_to_pass), indent=2) + "\n",
    )
    _write_lf(
        task_dir / "tests" / "pass_to_pass.json",
        json.dumps(list(bp.pass_to_pass), indent=2) + "\n",
    )

    test_sh = f'''#!/bin/bash
set -u

mkdir -p /logs/verifier
cd /app

cp "/tests/{bp.feature_test_filename}" "/app/tests/{bp.feature_test_filename}"

# 1. Regression check (pass_to_pass): any failure forces reward = 0.0
python -m pytest {" ".join(bp.pass_to_pass)} -q --tb=short
REG_EXIT=$?
if [ "$REG_EXIT" -ne 0 ]; then
    echo "0.0" > /logs/verifier/reward.txt
    exit 0
fi

# 2. Feature check (fail_to_pass): compute fractional reward from JUnit XML
python -m pytest "tests/{bp.feature_test_filename}" --junitxml=/tmp/feature_results.xml -q --tb=short || true

python - <<'__KARYA_SCORE__'
import xml.etree.ElementTree as ET
from pathlib import Path

xml_path = Path("/tmp/feature_results.xml")
reward_path = Path("/logs/verifier/reward.txt")
if not xml_path.is_file():
    reward_path.write_text("0.0\\n", encoding="utf-8")
else:
    root = ET.parse(xml_path).getroot()
    suite = root.find("testsuite") if root.tag == "testsuites" else root
    total = int(suite.attrib.get("tests", "0"))
    failures = int(suite.attrib.get("failures", "0"))
    errors = int(suite.attrib.get("errors", "0"))
    skipped = int(suite.attrib.get("skipped", "0"))
    passed = max(0, total - failures - errors - skipped)
    reward = (passed / total) if total > 0 else 0.0
    reward_path.write_text(f"{{reward:.4f}}\\n", encoding="utf-8")
__KARYA_SCORE__
'''
    _write_lf(task_dir / "tests" / "test.sh", test_sh)

    return task_dir
