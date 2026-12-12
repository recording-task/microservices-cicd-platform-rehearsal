"""Shared infrastructure utilities for CI/CD scripts."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest for a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_dependencies(path: Path) -> tuple[dict[str, Any], bool, str | None]:
    """Load and validate config/dependencies.json, detecting malformed or unresolved refs."""
    if not path.exists():
        return {}, False, f"Dependency file not found: {path}"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {}, False, f"Invalid dependency JSON: {exc}"

    services = data.get("services") if isinstance(data, dict) else None
    shared_libs = data.get("shared_libraries", {}) if isinstance(data, dict) else {}
    if not isinstance(services, dict) or not services:
        return {}, False, "Dependency file missing valid 'services' mapping"
    if not isinstance(shared_libs, dict):
        return {}, False, "Dependency file has invalid 'shared_libraries' mapping"

    for svc, cfg in services.items():
        for dep in cfg.get("depends_on", []):
            if dep not in shared_libs:
                return data, False, f"Unresolved dependency '{dep}' referenced by service '{svc}'"

    for lib, cfg in shared_libs.items():
        for dep in cfg.get("depends_on", []):
            if dep not in shared_libs:
                return data, False, f"Unresolved dependency '{dep}' referenced by library '{lib}'"

    return data, True, None


def resolve_packaging_deps(deps_data: dict[str, Any], service_name: str) -> tuple[dict[str, Any], list[str]]:
    """Resolve direct and transitive shared libraries for a single service."""
    services = deps_data.get("services", {})
    if service_name not in services:
        raise ValueError(f"Unknown service '{service_name}'. Valid: {', '.join(sorted(services))}")

    service_def = services[service_name]
    shared_libs = deps_data.get("shared_libraries", {})
    resolved: list[str] = []
    visited: set[str] = set()
    queue = list(service_def.get("depends_on", []))

    while queue:
        lib = queue.pop(0)
        if lib in visited:
            continue
        visited.add(lib)
        resolved.append(lib)
        for dep in shared_libs.get(lib, {}).get("depends_on", []):
            if dep not in visited:
                queue.append(dep)

    return service_def, sorted(resolved)


def service_paths(deps_data: dict[str, Any], service_name: str) -> list[str]:
    """Return all repository directory paths required by a service (service + direct/transitive libs)."""
    service_def, shared_libs = resolve_packaging_deps(deps_data, service_name)
    return [service_def["path"], *shared_libs]


def any_path_matches(files: list[str], prefixes: list[str]) -> bool:
    """Return True if any file path falls under any given directory prefix."""
    normalized = [p.rstrip("/") for p in prefixes]
    return any(f == p or f.startswith(f"{p}/") for f in files for p in normalized)


def get_changed_files(repo_root: Path, base_ref: str, head_ref: str) -> tuple[list[str], bool, str | None]:
    """Inspect changed files between base_ref and head_ref. Returns (files, git_ok, error)."""
    if not base_ref or not head_ref:
        return [], False, "Missing base_ref or head_ref"

    for ref in (base_ref, head_ref):
        res = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            return [], False, f"Unavailable Git ref: {ref}"

    merge_base = subprocess.run(
        ["git", "merge-base", base_ref, head_ref],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if merge_base.returncode != 0:
        return [], False, f"No common ancestor between {base_ref} and {head_ref}"

    diff = subprocess.run(
        ["git", "diff", "--name-only", f"{base_ref}..{head_ref}"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if diff.returncode != 0:
        return [], False, diff.stderr.strip() or "git diff failed"

    files = sorted(line.strip() for line in diff.stdout.splitlines() if line.strip())
    return files, True, None


def run_validation(repo_root: Path, target: str | None = None) -> int:
    """Run pytest for the full suite or a specific test path."""
    cmd = ["pytest"]
    if target:
        cmd.append(target)
    return subprocess.run(cmd, cwd=repo_root, check=False).returncode
