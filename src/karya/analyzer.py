"""AST & Git repository analyzer for extracting symbol surfaces and pinned baselines."""

from __future__ import annotations

import ast
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class MethodInfo:
    name: str
    args: list[str]
    lineno: int
    end_lineno: int
    has_docstring: bool


@dataclass
class ClassInfo:
    name: str
    bases: list[str]
    lineno: int
    end_lineno: int
    methods: list[MethodInfo] = field(default_factory=list)


@dataclass
class ModuleSurface:
    rel_path: str
    loc: int
    classes: list[ClassInfo] = field(default_factory=list)
    functions: list[MethodInfo] = field(default_factory=list)


@dataclass
class RepoSnapshot:
    repo_path: str
    repo_slug: str
    base_commit: str
    package_root: str
    modules: list[ModuleSurface]
    test_files: list[str]

    def to_dict(self) -> dict:
        return asdict(self)

    def find_class(self, class_name: str) -> tuple[str, ClassInfo] | None:
        for mod in self.modules:
            for cls in mod.classes:
                if cls.name == class_name:
                    return mod.rel_path, cls
        return None


def _run_git(repo: Path, args: list[str]) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _extract_method(node: ast.FunctionDef | ast.AsyncFunctionDef) -> MethodInfo:
    args = [a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs]
    return MethodInfo(
        name=node.name,
        args=args,
        lineno=node.lineno,
        end_lineno=node.end_lineno or node.lineno,
        has_docstring=ast.get_docstring(node) is not None,
    )


def analyze_repository(
    repo_path: Path,
    repo_slug: str = "pallets/click",
    package_subdir: str = "src/click",
    tests_subdir: str = "tests",
) -> RepoSnapshot:
    """Parse Python ASTs and git metadata for a target repository."""
    repo = repo_path.resolve()
    base_commit = _run_git(repo, ["rev-parse", "HEAD"])
    if len(base_commit) != 40:
        raise ValueError(f"Expected 40-char SHA, got: {base_commit!r}")

    pkg_dir = repo / package_subdir
    if not pkg_dir.is_dir():
        raise FileNotFoundError(f"Package directory not found: {pkg_dir}")

    modules: list[ModuleSurface] = []
    for py_file in sorted(pkg_dir.rglob("*.py")):
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_file))
        classes: list[ClassInfo] = []
        functions: list[MethodInfo] = []

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases]
                methods = [
                    _extract_method(item)
                    for item in node.body
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                ]
                classes.append(
                    ClassInfo(
                        name=node.name,
                        bases=bases,
                        lineno=node.lineno,
                        end_lineno=node.end_lineno or node.lineno,
                        methods=methods,
                    )
                )
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(_extract_method(node))

        modules.append(
            ModuleSurface(
                rel_path=py_file.relative_to(repo).as_posix(),
                loc=len(source.splitlines()),
                classes=classes,
                functions=functions,
            )
        )

    tests_dir = repo / tests_subdir
    test_files = (
        sorted(p.relative_to(repo).as_posix() for p in tests_dir.glob("test_*.py"))
        if tests_dir.is_dir()
        else []
    )

    return RepoSnapshot(
        repo_path=str(repo),
        repo_slug=repo_slug,
        base_commit=base_commit,
        package_root=package_subdir,
        modules=modules,
        test_files=test_files,
    )
