"""Simulated deployment script that validates and consumes an explicit service artifact."""

from __future__ import annotations

import argparse
import json
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.utils import sha256_file


def deploy_artifact(
    artifact_path: Path,
    environment: str = "staging",
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify artifact existence, integrity, and manifest identity for simulated deployment."""
    if not artifact_path.is_file():
        raise FileNotFoundError(f"Artifact not found: {artifact_path}")

    actual_sha = sha256_file(artifact_path)
    companion = artifact_path.parent / f"{artifact_path.name}.sha256"
    if companion.exists():
        recorded = companion.read_text(encoding="utf-8").strip().split()[0]
        if recorded != actual_sha:
            raise ValueError(f"SHA-256 mismatch vs {companion.name}: expected={recorded}, actual={actual_sha}")

    if expected_sha256 and expected_sha256.strip() != actual_sha:
        raise ValueError(f"SHA-256 mismatch: expected={expected_sha256.strip()}, actual={actual_sha}")

    try:
        with tarfile.open(artifact_path, "r:gz") as tar:
            member = tar.extractfile("manifest.json")
            if member is None:
                raise ValueError(f"Missing manifest.json in {artifact_path.name}")
            manifest = json.loads(member.read().decode("utf-8"))
    except (KeyError, tarfile.TarError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid artifact '{artifact_path}': {exc}") from exc

    if not manifest.get("service") or not manifest.get("git_revision"):
        raise ValueError("Manifest missing 'service' or 'git_revision'")

    return {
        "status": "deployed_simulated",
        "environment": environment,
        "service": manifest["service"],
        "version": manifest.get("version", "unknown"),
        "git_revision": manifest["git_revision"],
        "artifact_filename": artifact_path.name,
        "artifact_path": str(artifact_path.resolve()),
        "sha256": actual_sha,
        "deployed_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Simulate deployment of a microservice artifact.")
    parser.add_argument("--artifact", required=True, type=Path)
    parser.add_argument("--environment", default="staging")
    parser.add_argument("--expected-sha256", default=None)
    parser.add_argument("--output-json", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        receipt = deploy_artifact(args.artifact, args.environment, args.expected_sha256)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Simulated deployment failed: {exc}", file=sys.stderr)
        return 1

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    print(
        f"Deployed '{receipt['service']}' ({receipt['environment']}) "
        f"artifact={receipt['artifact_filename']} rev={receipt['git_revision']} sha256={receipt['sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
