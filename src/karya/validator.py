"""Isolated worktree validation for nop (0.0), oracle (1.0), and mutation testing."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path

from karya.analyzer import RepoSnapshot
from karya.blueprints import TaskBlueprint
from karya.harbor_emitter import apply_edit_ops


@dataclass
class PassOutcome:
    mode: str
    regression_passed: bool
    feature_passed: int
    feature_total: int
    reward: float
    error: str | None = None


@dataclass
class TaskValidationResult:
    task_id: str
    title: str
    subsystem: str
    nop: PassOutcome
    oracle: PassOutcome
    mutant: PassOutcome
    mutant_description: str
    valid: bool

    def to_dict(self) -> dict:
        return asdict(self)


def _run_pytest_eval(
    work_repo: Path,
    python_exe: str,
    bp: TaskBlueprint,
    mode: str,
) -> PassOutcome:
    env_vars = {
        "PYTHONPATH": str(work_repo / "src"),
        "OMP_NUM_THREADS": "2",
    }
    import os

    full_env = {**os.environ, **env_vars}

    reg_cmd = [
        python_exe,
        "-m",
        "pytest",
        *bp.pass_to_pass,
        "-q",
        "--tb=short",
    ]
    reg_proc = subprocess.run(
        reg_cmd,
        cwd=str(work_repo),
        env=full_env,
        capture_output=True,
        text=True,
    )
    reg_ok = reg_proc.returncode == 0

    feature_test_dest = work_repo / "tests" / bp.feature_test_filename
    feature_test_dest.write_text(bp.feature_test_code, encoding="utf-8", newline="\n")

    with tempfile.NamedTemporaryFile(suffix=".xml", delete=False) as tf:
        xml_path = Path(tf.name)

    try:
        feat_cmd = [
            python_exe,
            "-m",
            "pytest",
            f"tests/{bp.feature_test_filename}",
            f"--junitxml={xml_path}",
            "-q",
            "--tb=short",
        ]
        subprocess.run(
            feat_cmd,
            cwd=str(work_repo),
            env=full_env,
            capture_output=True,
            text=True,
        )
        if not xml_path.is_file() or xml_path.stat().st_size == 0:
            return PassOutcome(
                mode=mode,
                regression_passed=reg_ok,
                feature_passed=0,
                feature_total=len(bp.fail_to_pass),
                reward=0.0,
                error="Missing JUnit XML output",
            )
        root = ET.parse(xml_path).getroot()
        suite = root.find("testsuite") if root.tag == "testsuites" else root
        total = int(suite.attrib.get("tests", "0"))
        failures = int(suite.attrib.get("failures", "0"))
        errors = int(suite.attrib.get("errors", "0"))
        skipped = int(suite.attrib.get("skipped", "0"))
        passed = max(0, total - failures - errors - skipped)
        reward = round(passed / total, 4) if (reg_ok and total > 0) else 0.0
        return PassOutcome(
            mode=mode,
            regression_passed=reg_ok,
            feature_passed=passed,
            feature_total=total,
            reward=reward,
        )
    finally:
        xml_path.unlink(missing_ok=True)


def validate_blueprint(
    snapshot: RepoSnapshot,
    bp: TaskBlueprint,
    python_exe: str | None = None,
) -> TaskValidationResult:
    """Run nop, oracle, and mutation checks in isolated git worktrees."""
    py = python_exe or sys.executable
    repo_path = Path(snapshot.repo_path)

    def _run_in_worktree(mode: str) -> PassOutcome:
        with tempfile.TemporaryDirectory(prefix=f"karya-val-{mode}-") as tmp:
            wt = Path(tmp) / "repo"
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(repo_path),
                    "worktree",
                    "add",
                    "--detach",
                    str(wt),
                    snapshot.base_commit,
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            try:
                if mode in ("oracle", "mutant"):
                    apply_edit_ops(wt, bp.patch_ops)
                if mode == "mutant":
                    apply_edit_ops(wt, bp.mutant_ops)
                return _run_pytest_eval(wt, py, bp, mode)
            finally:
                subprocess.run(
                    ["git", "-C", str(repo_path), "worktree", "remove", "--force", str(wt)],
                    capture_output=True,
                    text=True,
                )

    nop_res = _run_in_worktree("nop")
    oracle_res = _run_in_worktree("oracle")
    mutant_res = _run_in_worktree("mutant")

    is_valid = (
        nop_res.regression_passed
        and nop_res.reward == 0.0
        and oracle_res.regression_passed
        and oracle_res.reward == 1.0
        and mutant_res.reward < 1.0
    )

    return TaskValidationResult(
        task_id=bp.task_id,
        title=bp.title,
        subsystem=bp.subsystem,
        nop=nop_res,
        oracle=oracle_res,
        mutant=mutant_res,
        mutant_description=bp.mutant_description,
        valid=is_valid,
    )
