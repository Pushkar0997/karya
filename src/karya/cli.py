"""Command-line interface for karya Coding Task Factory."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from karya.analyzer import analyze_repository
from karya.blueprints import get_click_blueprints
from karya.harbor_emitter import emit_harbor_task
from karya.ui_report import write_html_report
from karya.validator import validate_blueprint


def _cmd_inspect(args: argparse.Namespace) -> int:
    snap = analyze_repository(Path(args.repo), repo_slug=args.slug)
    summary = {
        "repo_slug": snap.repo_slug,
        "base_commit": snap.base_commit,
        "modules": len(snap.modules),
        "classes": sum(len(m.classes) for m in snap.modules),
        "test_files": len(snap.test_files),
    }
    print(json.dumps(summary, indent=2))
    return 0


def _cmd_run_all(args: argparse.Namespace) -> int:
    repo_path = Path(args.repo)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    snap = analyze_repository(repo_path, repo_slug=args.slug)
    (out_dir / "ast_snapshot.json").write_text(
        json.dumps(snap.to_dict(), indent=2), encoding="utf-8"
    )

    blueprints = get_click_blueprints()
    results = []
    for bp in blueprints:
        task_dir = emit_harbor_task(snap, bp, out_dir)
        val = validate_blueprint(snap, bp, python_exe=sys.executable)
        results.append(val)
        status = "PASS" if val.valid else "FAIL"
        print(
            f"[{status}] {bp.task_id}: nop={val.nop.reward:.2f} "
            f"oracle={val.oracle.reward:.2f} mutant={val.mutant.reward:.2f} -> {task_dir}"
        )

    report_json = {
        "repo_slug": snap.repo_slug,
        "base_commit": snap.base_commit,
        "tasks": [r.to_dict() for r in results],
        "all_valid": all(r.valid for r in results),
    }
    (out_dir / "validation_report.json").write_text(
        json.dumps(report_json, indent=2), encoding="utf-8"
    )
    write_html_report(snap, results, out_dir / "report.html")

    return 0 if report_json["all_valid"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="karya",
        description="AST-guided, execution-verified Harbor v0.25.x Coding Task Factory",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="Analyze target repository AST & commit.")
    p_inspect.add_argument("--repo", required=True, help="Path to local target git clone.")
    p_inspect.add_argument("--slug", default="pallets/click", help="Repository slug.")
    p_inspect.set_defaults(func=_cmd_inspect)

    p_run = sub.add_parser(
        "run-all", help="Inspect, generate Harbor v0.25.x tasks, validate, and emit reports."
    )
    p_run.add_argument("--repo", required=True, help="Path to local target git clone.")
    p_run.add_argument("--slug", default="pallets/click", help="Repository slug.")
    p_run.add_argument("--out", default="output", help="Output directory for Harbor tasks.")
    p_run.set_defaults(func=_cmd_run_all)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
