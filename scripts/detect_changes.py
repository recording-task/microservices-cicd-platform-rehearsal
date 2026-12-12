"""Change detection and service selection baseline.

Strategies are plain functions: `strategy(context: dict) -> list[str]`.
`context` keys:
  - changed_files: list[str]
  - services: list[str]
  - dependencies: dict
  - git_ok: bool
  - git_error: str | None
  - deps_ok: bool
  - deps_error: str | None
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

from evaluation.fixtures.git_scenarios import temporary_git_scenario
from scripts.utils import get_changed_files, load_dependencies, load_dependencies, service_paths, any_path_matches

StrategyFn = Callable[[dict[str, Any]], list[str]]


def full_execution(context: dict[str, Any]) -> list[str]:
    """Baseline strategy: always select every registered service."""
    return sorted(context["services"])

def directory_based(c):
    return [s for s in c["services"] if any_path_matches(c["changed_files"], [f"services/{s}"])]

def dependency_aware(c):
    if not c["git_ok"] or not c["deps_ok"]:
        return full_execution(c)
    files = c["changed_files"]
    paths = {s: service_paths(c["dependencies"], s) for s in c["services"]}
    known = sum(paths.values(), []) + c["dependencies"]["ignored_paths"]
    if any(not any_path_matches([f], known) for f in files):
        return full_execution(c)
    return [s for s, p in paths.items() if any_path_matches(files, p)]

# Extension point: register additional strategy functions here.
STRATEGIES: dict[str, StrategyFn] = {
    "full_execution": full_execution,
    "directory_based": directory_based,
    "dependency_aware": dependency_aware,
}


def build_context(repo_root: Path, base_ref: str, head_ref: str, deps_path: Path) -> dict[str, Any]:
    """Collect Git changes, dependency metadata, and service inventory into a context dict."""
    deps, deps_ok, deps_error = load_dependencies(deps_path)
    services = sorted(deps["services"].keys()) if deps_ok and "services" in deps else ["inventory", "order", "payment"]
    changed_files, git_ok, git_error = get_changed_files(repo_root, base_ref, head_ref)
    return {
        "changed_files": changed_files,
        "services": services,
        "dependencies": deps,
        "git_ok": git_ok,
        "git_error": git_error,
        "deps_ok": deps_ok,
        "deps_error": deps_error,
    }


def detect_changes(
    repo_root: Path,
    base_ref: str,
    head_ref: str,
    deps_path: Path,
    strategy_name: str = "full_execution",
    scenario_id: str | None = None,
) -> dict[str, Any]:
    """Run the named strategy against Git history (or a named deterministic scenario)."""
    if strategy_name not in STRATEGIES:
        raise ValueError(f"Unknown strategy '{strategy_name}'. Available: {', '.join(sorted(STRATEGIES))}")

    if scenario_id:
        scenarios_file = repo_root / "evaluation" / "scenarios" / "scenarios.json"
        scenarios = {s["id"]: s for s in json.loads(scenarios_file.read_text(encoding="utf-8")).get("scenarios", [])}
        if scenario_id not in scenarios:
            raise ValueError(f"Unknown scenario '{scenario_id}'")
        sc = scenarios[scenario_id]
        with temporary_git_scenario(
            source_repo_root=repo_root,
            changed_files=sc.get("changed_files", []),
            git_history_complete=sc.get("git_history_complete", True),
            dependencies_fixture=sc.get("dependencies_fixture"),
        ) as git_repo:
            context = build_context(git_repo.repo_dir, git_repo.base_ref, git_repo.head_ref, git_repo.dependencies_path)
    else:
        context = build_context(repo_root, base_ref, head_ref, deps_path)

    selected = sorted(STRATEGIES[strategy_name](context))
    return {"strategy": strategy_name, "selected_services": selected, **context}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Select microservices to build based on Git changes.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--base-ref", default="HEAD~1")
    parser.add_argument("--head-ref", default="HEAD")
    parser.add_argument("--dependencies", type=Path, default=None)
    parser.add_argument("--strategy", default="full_execution")
    parser.add_argument("--scenario", default=None, help="Optional scenario ID from evaluation/scenarios/scenarios.json.")
    parser.add_argument("--output-json", type=Path, default=None)
    parser.add_argument("--github-output", action="store_true", help="Write services=<json> to GITHUB_OUTPUT.")
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    deps_path = args.dependencies.resolve() if args.dependencies else repo_root / "config" / "dependencies.json"

    try:
        result = detect_changes(repo_root, args.base_ref, args.head_ref, deps_path, args.strategy, args.scenario or None)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    payload = json.dumps(result, indent=2)
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(payload + "\n", encoding="utf-8")

    if args.github_output and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
            handle.write(f"services={json.dumps(result['selected_services'])}\n")

    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
