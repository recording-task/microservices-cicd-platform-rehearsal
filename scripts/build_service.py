"""Build script for packaging an individual microservice into a verifiable .tar.gz artifact."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.utils import load_dependencies, resolve_packaging_deps, sha256_file


def resolve_git_revision(repo_root: Path, explicit_sha: str | None = None) -> str:
    if explicit_sha:
        return explicit_sha.strip()
    proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True, check=False)
    return proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else "unknown-revision"


def _add_tree(tar: tarfile.TarFile, repo_root: Path, directory: Path) -> None:
    for path in sorted(directory.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            tar.add(path, arcname=str(path.relative_to(repo_root)))


def build_service(
    service_name: str,
    repo_root: Path,
    output_dir: Path,
    git_sha: str | None = None,
    version: str = "1.0.0",
) -> dict[str, Any]:
    """Package a service, its Python package structure, and direct/transitive shared dependencies."""
    deps_data, ok, err = load_dependencies(repo_root / "config" / "dependencies.json")
    if not ok:
        raise FileNotFoundError(err or "Failed to load dependencies.json")

    service_def, shared_libs = resolve_packaging_deps(deps_data, service_name)
    service_dir = repo_root / service_def["path"]
    if not service_dir.exists():
        raise FileNotFoundError(f"Service directory not found: {service_dir}")

    revision = resolve_git_revision(repo_root, git_sha)
    short_rev = revision[:8] if revision != "unknown-revision" else "local"
    artifact_filename = f"{service_name}-service-{short_rev}.tar.gz"

    out_dir = output_dir / service_name
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = out_dir / artifact_filename
    built_at = datetime.now(timezone.utc).isoformat()

    manifest = {
        "service": service_name,
        "version": version,
        "git_revision": revision,
        "artifact_filename": artifact_filename,
        "built_at_utc": built_at,
        "dependencies": service_def.get("depends_on", []),
        "packaged_shared_libraries": shared_libs,
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    with tarfile.open(artifact_path, "w:gz") as tar:
        tar.add(manifest_path, arcname="manifest.json")
        for init_rel in (Path("services/__init__.py"), Path(service_def["path"]) / "__init__.py", Path("shared/__init__.py")):
            if (repo_root / init_rel).is_file():
                tar.add(repo_root / init_rel, arcname=str(init_rel))
        _add_tree(tar, repo_root, service_dir / "app")
        for req_rel in (Path(service_def["path"]) / "requirements.txt", Path("requirements.txt")):
            if (repo_root / req_rel).is_file():
                tar.add(repo_root / req_rel, arcname=str(req_rel))
        for lib_rel in shared_libs:
            lib_dir = repo_root / lib_rel
            if not lib_dir.exists():
                raise FileNotFoundError(f"Shared dependency not found: {lib_dir}")
            _add_tree(tar, repo_root, lib_dir)

    checksum = sha256_file(artifact_path)
    (out_dir / f"{artifact_filename}.sha256").write_text(f"{checksum}  {artifact_filename}\n", encoding="utf-8")

    metadata = {
        "service": service_name,
        "version": version,
        "git_revision": revision,
        "artifact_filename": artifact_filename,
        "artifact_path": str(artifact_path),
        "sha256": checksum,
        "size_bytes": artifact_path.stat().st_size,
        "built_at_utc": built_at,
        "packaged_shared_libraries": shared_libs,
    }
    (out_dir / "artifact-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a microservice artifact.")
    parser.add_argument("--service", required=True)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--git-sha", default=None)
    parser.add_argument("--version", default="1.0.0")
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    output_dir = (args.output_dir or (repo_root / "build")).resolve()
    try:
        meta = build_service(args.service, repo_root, output_dir, args.git_sha, args.version)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1

    print(f"Built '{meta['service']}' -> {meta['artifact_path']} (sha256={meta['sha256']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
