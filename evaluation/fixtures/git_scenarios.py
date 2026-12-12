"""Deterministic Git fixture generator for change-detection scenarios.

Creates isolated temporary Git repositories with reproducible commit ranges
without modifying the original microservices, shared libraries, dependencies,
or test files in the main workspace.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


@dataclass(frozen=True)
class GitScenarioRepo:
    """Represents a prepared temporary Git repository for a single scenario."""

    repo_dir: Path
    base_ref: str
    head_ref: str
    dependencies_path: Path


def _run_git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def prepare_git_scenario(
    source_repo_root: Path,
    target_dir: Path,
    changed_files: list[str],
    git_history_complete: bool = True,
    dependencies_fixture: str | None = None,
) -> GitScenarioRepo:
    """Create an isolated Git repository representing a specific change scenario."""
    if target_dir.exists():
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    # Copy config/dependencies.json (or fixture) into the temporary repo.
    config_dir = target_dir / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    src_deps = (
        source_repo_root / dependencies_fixture
        if dependencies_fixture
        else source_repo_root / "config" / "dependencies.json"
    )
    dst_deps = config_dir / "dependencies.json"
    shutil.copy2(src_deps, dst_deps)

    # Seed baseline tracked files so diffs represent realistic modifications.
    seed_files = [
        "README.md",
        "docs/architecture.md",
        "services/order/app/service.py",
        "services/order/app/main.py",
        "services/inventory/app/service.py",
        "services/payment/app/service.py",
        "shared/common/validation.py",
        "shared/business_rules/pricing.py",
        "shared/financial/tax.py",
    ]
    for rel_path in seed_files:
        file_path = target_dir / rel_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(f"# Baseline content for {rel_path}\n", encoding="utf-8")

    _run_git(target_dir, "init", "-b", "main")
    _run_git(target_dir, "config", "user.name", "CI Evaluation Fixture")
    _run_git(target_dir, "config", "user.email", "ci-eval@example.invalid")
    _run_git(target_dir, "add", ".")
    _run_git(target_dir, "commit", "-m", "chore: baseline repository state")
    base_sha = _run_git(target_dir, "rev-parse", "HEAD")

    if not git_history_complete:
        # Simulate incomplete/unavailable Git history using an unresolvable base ref.
        return GitScenarioRepo(
            repo_dir=target_dir,
            base_ref="0000000000000000000000000000000000000000",
            head_ref=base_sha,
            dependencies_path=dst_deps,
        )

    if not changed_files:
        # Valid Git range with zero changes (distinct from incomplete history).
        return GitScenarioRepo(
            repo_dir=target_dir,
            base_ref=base_sha,
            head_ref=base_sha,
            dependencies_path=dst_deps,
        )

    for rel_path in changed_files:
        file_path = target_dir / rel_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        existing = file_path.read_text(encoding="utf-8") if file_path.exists() else ""
        file_path.write_text(existing + "# Scenario modification\n", encoding="utf-8")

    _run_git(target_dir, "add", ".")
    _run_git(target_dir, "commit", "-m", "feat: apply scenario change")
    head_sha = _run_git(target_dir, "rev-parse", "HEAD")

    return GitScenarioRepo(
        repo_dir=target_dir,
        base_ref=base_sha,
        head_ref=head_sha,
        dependencies_path=dst_deps,
    )


@contextmanager
def temporary_git_scenario(
    source_repo_root: Path,
    changed_files: list[str],
    git_history_complete: bool = True,
    dependencies_fixture: str | None = None,
) -> Iterator[GitScenarioRepo]:
    """Context manager yielding an isolated temporary Git scenario repo."""
    with tempfile.TemporaryDirectory(prefix="cicd-scenario-") as tmp_dir:
        yield prepare_git_scenario(
            source_repo_root=source_repo_root,
            target_dir=Path(tmp_dir) / "repo",
            changed_files=changed_files,
            git_history_complete=git_history_complete,
            dependencies_fixture=dependencies_fixture,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a reproducible Git scenario directory.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--target-dir", type=Path, required=True)
    parser.add_argument("--changed-file", action="append", default=[], dest="changed_files")
    parser.add_argument("--incomplete-history", action="store_true")
    parser.add_argument("--dependencies-fixture", default=None)
    args = parser.parse_args(argv)

    repo = prepare_git_scenario(
        source_repo_root=args.repo_root.resolve(),
        target_dir=args.target_dir.resolve(),
        changed_files=args.changed_files,
        git_history_complete=not args.incomplete_history,
        dependencies_fixture=args.dependencies_fixture,
    )
    print(f"Prepared Git scenario at: {repo.repo_dir}")
    print(f"  base_ref: {repo.base_ref}")
    print(f"  head_ref: {repo.head_ref}")
    print(f"  deps:     {repo.dependencies_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
