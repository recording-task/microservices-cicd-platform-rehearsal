"""Concise evaluation harness for service-selection strategies."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from evaluation.fixtures.git_scenarios import temporary_git_scenario
from scripts.build_service import build_service
from scripts.detect_changes import STRATEGIES, StrategyFn, build_context


def _accuracy(expected: set[str], selected: set[str]) -> float:
    if not expected and not selected:
        return 1.0
    union = expected | selected
    return round(len(expected & selected) / len(union), 4) if union else 1.0


def evaluate_strategy(
    strategy_name: str,
    strategy_fn: StrategyFn,
    repo_root: Path,
    scenarios_path: Path,
    execute_builds: bool = False,
) -> dict[str, Any]:
    """Run a strategy function against all deterministic scenarios."""
    scenarios = json.loads(scenarios_path.read_text(encoding="utf-8")).get("scenarios", [])
    rows: list[dict[str, Any]] = []

    for sc in scenarios:
        with temporary_git_scenario(
            source_repo_root=repo_root,
            changed_files=sc.get("changed_files", []),
            git_history_complete=sc.get("git_history_complete", True),
            dependencies_fixture=sc.get("dependencies_fixture"),
        ) as git_repo:
            ctx = build_context(git_repo.repo_dir, git_repo.base_ref, git_repo.head_ref, git_repo.dependencies_path)
            selected = sorted(strategy_fn(ctx))
            expected = sorted(sc.get("expected_services", []))

            exp_set, sel_set = set(expected), set(selected)
            unnecessary = sorted(sel_set - exp_set)
            missed = sorted(exp_set - sel_set)

            actual_builds = 0
            if execute_builds and selected:
                with tempfile.TemporaryDirectory(prefix="cicd-eval-build-") as build_tmp:
                    for svc in selected:
                        build_service(svc, repo_root=repo_root, output_dir=Path(build_tmp))
                        actual_builds += 1

            rows.append({
                "scenario_id": sc["id"],
                "expected_services": expected,
                "selected_services": selected,
                "expected_builds": len(expected),
                "selected_count": len(selected),
                "actual_builds": actual_builds,
                "unnecessary": unnecessary,
                "missed": missed,
                "accuracy": _accuracy(exp_set, sel_set),
                "constraints_satisfied": (not unnecessary and not missed),
            })

    summary = {
        "total_expected_builds": sum(r["expected_builds"] for r in rows),
        "total_selected": sum(r["selected_count"] for r in rows),
        "total_actual_builds": sum(r["actual_builds"] for r in rows),
        "total_unnecessary": sum(len(r["unnecessary"]) for r in rows),
        "total_missed": sum(len(r["missed"]) for r in rows),
        "mean_accuracy": round(sum(r["accuracy"] for r in rows) / len(rows), 4) if rows else 0.0,
        "constraints_passed": sum(1 for r in rows if r["constraints_satisfied"]),
        "scenario_count": len(rows),
    }
    return {"strategy": strategy_name, "execute_builds": execute_builds, "summary": summary, "scenarios": rows}


def render_summary(report: dict[str, Any]) -> str:
    """Format evaluation results as a GitHub Actions-compatible Markdown summary."""
    s = report["summary"]
    lines = [
        f"## Evaluation: `{report['strategy']}`",
        "",
        f"- Expected builds: **{s['total_expected_builds']}** | Selected: **{s['total_selected']}** | Actual builds: **{s['total_actual_builds']}** (execute_builds={report['execute_builds']})",
        f"- Unnecessary: **{s['total_unnecessary']}** | Missed: **{s['total_missed']}** | Mean accuracy: **{s['mean_accuracy']}** | Constraints: **{s['constraints_passed']}/{s['scenario_count']}**",
        "",
        "| Scenario | Expected | Selected | Exp | Sel | Actual | Unnecessary | Missed | Status |",
        "|---|---|---|---:|---:|---:|---|---|---|",
    ]
    for r in report["scenarios"]:
        lines.append(
            f"| {r['scenario_id']} | {', '.join(r['expected_services']) or '(none)'} | "
            f"{', '.join(r['selected_services']) or '(none)'} | {r['expected_builds']} | "
            f"{r['selected_count']} | {r['actual_builds']} | {', '.join(r['unnecessary']) or '-'} | "
            f"{', '.join(r['missed']) or '-'} | {'PASS' if r['constraints_satisfied'] else 'FAIL'} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate a service-selection strategy.")
    parser.add_argument("--strategy", default="full_execution")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--scenarios", type=Path, default=None)
    parser.add_argument("--execute-builds", action="store_true")
    parser.add_argument("--output-json", type=Path, default=None)
    parser.add_argument("--append-step-summary", action="store_true")
    args = parser.parse_args(argv)

    if args.strategy not in STRATEGIES:
        print(f"Unknown strategy '{args.strategy}'. Available: {', '.join(sorted(STRATEGIES))}", file=sys.stderr)
        return 2

    repo_root = args.repo_root.resolve()
    scenarios_path = args.scenarios.resolve() if args.scenarios else repo_root / "evaluation" / "scenarios" / "scenarios.json"
    report = evaluate_strategy(args.strategy, STRATEGIES[args.strategy], repo_root, scenarios_path, args.execute_builds)
    md = render_summary(report)

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.append_step_summary and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(md + "\n")

    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
