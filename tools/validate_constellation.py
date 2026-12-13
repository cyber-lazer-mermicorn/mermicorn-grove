#!/usr/bin/env python3
"""
validate_constellation.py
=========================
Reads every mermicorn.repo.yaml in the constellation via the GitHub API,
validates each against schemas/mermicorn.repo.schema.json, and reports
any schema drift.

This turns mermicorn-grove from a documentation repo into a live machine
that checks the original 15 core repositories or a full owner inventory snapshot.

Usage:
    # Validate core repos (requires GITHUB_TOKEN env var)
    python tools/validate_constellation.py

    # Validate an authenticated inventory capture (keep it private)
    python tools/validate_constellation.py --snapshot snapshot.json

    # Validate a single repo
    python tools/validate_constellation.py --repo mermicorn-token-saver

    # Write a JSON report
    python tools/validate_constellation.py --output report.json

Exit codes:
    0  All repos valid
    1  One or more repos have schema violations or missing yaml
    2  Configuration/auth error
"""
from __future__ import annotations

import argparse
import hashlib
import re
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import requests
import yaml
from jsonschema import Draft7Validator

# ── Constellation registry ──────────────────────────────────────────────────────────
# Legacy core scope; not a full account inventory.
# Source of truth: MERMACORN-UNIFIED-MASTER-PLAN.md

ORG = "cyber-lazer-mermicorn"

CONSTELLATION_REPOS = [
    # Identity & Command
    "cyber-lazer-mermicorn",
    "mermicorn-grove",
    # Shared AI Operating Core
    "mermicorn-mega-boot",
    "mermicorn-memory",
    "mermicorn-token-saver",
    "mermicorn-graphic-ai",
    "mermicorn-commerce-ai",
    "mermicorn-private-ops",
    # Commerce Ventures
    "cherry-ravewear-studio",
    "cherry-travel-deal-lab",
    "cherry-numismatic-auction-lab",
    "cherry-auto-matchmaker",
    # Gaming & Community
    "cherry-rift-lab",
    "cherry-chance-game-lab",
    # Career Development
    "cherry-operator-apprenticeship",
]

YAML_FILE = "mermicorn.repo.yaml"
SCHEMA_FILE = Path(__file__).parent.parent / "schemas" / "mermicorn.repo.schema.json"


# ── Result types ───────────────────────────────────────────────────────────────────

@dataclass
class RepoResult:
    repo: str
    status: str  # "valid" | "invalid" | "missing" | "error"
    errors: list[str] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == "valid"


# ── GitHub fetcher ──────────────────────────────────────────────────────────────────

def fetch_yaml(repo: str, token: str) -> tuple[dict | None, str | None]:
    """
    Fetch mermicorn.repo.yaml from the default branch of *repo*.
    Returns (parsed_dict, None) on success or (None, error_message).
    """
    url = f"https://api.github.com/repos/{ORG}/{repo}/contents/{YAML_FILE}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.raw+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    try:
        resp = requests.get(url, headers=headers, timeout=10)
    except requests.RequestException as exc:
        return None, f"network error: {exc}"

    if resp.status_code == 404:
        # GitHub deliberately returns 404 for private repositories inaccessible
        # to this token. A 404 cannot prove that the manifest is absent.
        return None, "HTTP 404: manifest absent OR repository inaccessible to workflow token"
    if resp.status_code == 403:
        return None, f"forbidden (check token scopes): {resp.status_code}"
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code}"

    try:
        parsed = yaml.safe_load(resp.text)
        if not isinstance(parsed, dict):
            return None, "YAML parsed to non-dict"
        return parsed, None
    except yaml.YAMLError as exc:
        return None, f"YAML parse error: {exc}"


# ── Validator ──────────────────────────────────────────────────────────────────────

def validate_repo(repo: str, token: str, validator: Draft7Validator) -> RepoResult:
    parsed, error = fetch_yaml(repo, token)

    if error == "MISSING":
        return RepoResult(repo=repo, status="missing", errors=[f"{YAML_FILE} not found"])
    if error:
        return RepoResult(repo=repo, status="error", errors=[error])

    return validate_manifest(repo, parsed, validator)


def validate_manifest(repo: str, parsed: Any, validator: Draft7Validator,
                      visibility: str | None = None) -> RepoResult:
    if not isinstance(parsed, dict):
        return RepoResult(repo, "invalid", ["Manifest must be a mapping"])
    schema_errors = [
        f"{'.'.join(str(p) for p in e.absolute_path) or '(root)'}: {e.message}"
        for e in sorted(validator.iter_errors(parsed), key=lambda e: tuple(map(str, e.absolute_path)))
    ]

    if parsed.get("id") != repo:
        schema_errors.append("Manifest id does not match repository")
    if visibility is not None and parsed.get("visibility") != visibility:
        schema_errors.append("Manifest visibility does not match inventory")
    if schema_errors:
        return RepoResult(repo=repo, status="invalid", errors=schema_errors, data=parsed)

    return RepoResult(repo=repo, status="valid", data=parsed)


# ── Reporter ──────────────────────────────────────────────────────────────────────

def read_snapshot(path: Path) -> tuple[list, dict[str, int]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or raw.get("schema") != "mermicorn.constellation.snapshot.v1" or raw.get("owner") != ORG:
        raise ValueError("Invalid snapshot schema or owner")
    rows = raw.get("repositories")
    counts = raw.get("expected_counts")
    if not isinstance(rows, list) or not rows or not isinstance(counts, dict) or set(counts) != {"public", "private"}:
        raise ValueError("Invalid inventory or counts")
    if any(type(n) is not int or n < 0 for n in counts.values()):
        raise ValueError("Invalid inventory counts")
    return rows, counts


def inventory_identity(row: Any, seen: set[str]) -> tuple[str, str]:
    if not isinstance(row, dict):
        raise ValueError("Invalid inventory row")
    name, visibility = row.get("name"), row.get("visibility")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name.casefold() in seen or visibility not in ("public", "private"):
        raise ValueError("Invalid or duplicate repository")
    if "manifest" not in row:
        raise ValueError("Missing manifest capture field")
    seen.add(name.casefold())
    return name, visibility


def validate_captured_manifest(name: str, visibility: str, manifest: Any,
                               validator: Draft7Validator) -> RepoResult:
    if manifest is None:
        return RepoResult(name, "error", ["Manifest unavailable in capture"])
    if not isinstance(manifest, dict) or not isinstance(manifest.get("text"), str):
        raise ValueError("Invalid manifest capture")
    content = manifest["text"].encode("utf-8")
    digest = hashlib.sha1(b"blob " + str(len(content)).encode() + b"\0" + content).hexdigest()
    if manifest.get("sha") != digest:
        raise ValueError("Manifest blob digest mismatch")
    try:
        parsed = yaml.safe_load(manifest["text"])
    except yaml.YAMLError:
        return RepoResult(name, "invalid", ["Invalid YAML"])
    return validate_manifest(name, parsed, validator, visibility)


def redact_private_result(result: RepoResult, number: int) -> RepoResult:
    label = f"private-{number:02d}"
    if result.status == "error":
        return RepoResult(label, result.status, ["Manifest unavailable in capture"])
    return RepoResult(label, result.status,
                      ["Private manifest validation failed"] if not result.ok else [])


def validate_snapshot(path: Path, validator: Draft7Validator) -> list[RepoResult]:
    """Validate a locally captured, owner-scoped inventory without a token.

    Counts are capture assertions, not proof of GitHub completeness. Blob hashes
    check content integrity, not publisher identity. Never publish the snapshot.
    """
    rows, counts = read_snapshot(path)
    seen: set[str] = set()
    observed = {"public": 0, "private": 0}
    results = []
    for row in rows:
        name, visibility = inventory_identity(row, seen)
        observed[visibility] += 1
        result = validate_captured_manifest(name, visibility, row["manifest"], validator)
        if visibility == "private":
            result = redact_private_result(result, observed["private"])
        results.append(result)
    if observed != counts:
        raise ValueError("Inventory counts do not match capture")
    return results


STATUS_ICON = {
    "valid": "\u2705",
    "invalid": "\u274c",
    "missing": "\u26a0\ufe0f ",
    "error": "\U0001f4a5",
}


def print_report(results: list[RepoResult]) -> None:
    total = len(results)
    valid = sum(1 for r in results if r.status == "valid")
    invalid = sum(1 for r in results if r.status == "invalid")
    missing = sum(1 for r in results if r.status == "missing")
    errors = sum(1 for r in results if r.status == "error")

    print()
    print("\u2500" * 60)
    print("  Mermicorn Constellation Validator")
    print("\u2500" * 60)

    for r in results:
        icon = STATUS_ICON[r.status]
        print(f"  {icon}  {r.repo:<40} {r.status.upper()}")
        for err in r.errors:
            print(f"       └─ {err}")

    print("\u2500" * 60)
    print(f"  {total} repos checked | {valid} valid | {invalid} invalid | {missing} missing | {errors} errors")
    print("\u2500" * 60)
    print()


# ── Main ─────────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Mermicorn constellation repos")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--repo", help="Validate a single repo (default: core subset)")
    scope.add_argument("--snapshot", type=Path, help="Validate a private owner inventory capture")
    parser.add_argument("--output", help="Write JSON report to this file")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "")
    if not token and args.snapshot is None:
        print("ERROR: GITHUB_TOKEN environment variable not set.", file=sys.stderr)
        print("  export GITHUB_TOKEN=ghp_...", file=sys.stderr)
        return 2

    if not SCHEMA_FILE.exists():
        print(f"ERROR: Schema not found at {SCHEMA_FILE}", file=sys.stderr)
        return 2

    schema = json.loads(SCHEMA_FILE.read_text())
    validator = Draft7Validator(schema)

    if args.snapshot is not None:
        try:
            results = validate_snapshot(args.snapshot, validator)
        except (OSError, ValueError, UnicodeError, RecursionError):
            print("ERROR: Invalid or unreadable inventory snapshot", file=sys.stderr)
            return 2
        print(f"Validating captured inventory: {len(results)} repositories")
    else:
        repos = [args.repo] if args.repo else CONSTELLATION_REPOS
        print(f"Validating {'single repository' if args.repo else 'legacy core subset'}: {len(repos)} repositories")
        results = [validate_repo(r, token, validator) for r in repos]

    print_report(results)

    if args.output:
        report = [
            {"repo": r.repo, "status": r.status, "errors": r.errors, "id": r.data.get("id", "")}
            for r in results
        ]
        Path(args.output).write_text(json.dumps(report, indent=2))
        print(f"Report written to {args.output}")

    all_ok = all(r.ok for r in results)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
