"""Behavioral tests for the full-inventory validation path."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "validate_constellation.py"
OWNER = "cyber-lazer-mermicorn"


def row(name, visibility="public", **changes):
    doc = dict(schema_version="1.0", id=name, display_name=name,
               owner="mermicorn", lane="ai-core", visibility=visibility,
               status="active", purpose={"problem": "A real test fixture", "audience": ["operators"]})
    doc.update(changes)
    text = json.dumps(doc)
    data = text.encode()
    sha = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    return {"name": name, "visibility": visibility, "manifest": {"sha": sha, "text": text}}


def snapshot(rows):
    return {"schema": "mermicorn.constellation.snapshot.v1", "owner": OWNER,
            "expected_counts": {v: sum(r["visibility"] == v for r in rows)
                                for v in ("public", "private")}, "repositories": rows}


def run(tmp_path, data):
    src = tmp_path / "snapshot.json"
    dst = tmp_path / "report.json"
    src.write_text(json.dumps(data))
    result = subprocess.run([sys.executable, str(SCRIPT), "--snapshot", str(src),
                             "--output", str(dst)], capture_output=True, text=True,
                            env={k: v for k, v in os.environ.items() if k != "GITHUB_TOKEN"})
    return result, json.loads(dst.read_text()) if dst.exists() else None


def test_all_rows_beyond_core(tmp_path):
    result, report = run(tmp_path, snapshot([row(f"repo-{i}") for i in range(56)]))
    assert result.returncode == 0, result.stderr
    assert len(report) == 56
    assert all(item["status"] == "valid" for item in report)


@pytest.mark.parametrize("mode", ["identity", "visibility", "schema", "unavailable"])
def test_last_row_cannot_be_skipped(tmp_path, mode):
    rows = [row(f"repo-{i}") for i in range(55)]
    last = row("last-repo", **({"id": "other"} if mode == "identity" else
                              {"status": "bogus"} if mode == "schema" else {}))
    if mode == "visibility":
        last["visibility"] = "private"
    if mode == "unavailable":
        last["manifest"] = None
    result, report = run(tmp_path, snapshot(rows + [last]))
    assert result.returncode == 1
    assert len(report) == 56 and report[-1]["status"] == ("error" if mode == "unavailable" else "invalid")


@pytest.mark.parametrize("mode", ["duplicate", "truncated", "wrong-owner", "tampered", "empty", "malformed-count"])
def test_bad_snapshot_is_configuration_error(tmp_path, mode):
    data = snapshot([row("repo-a"), row("repo-b")])
    if mode == "duplicate":
        data["repositories"][1] = row("repo-a")
    elif mode == "truncated":
        data["repositories"].pop()
    elif mode == "wrong-owner":
        data["owner"] = "another-owner"
    elif mode == "tampered":
        data["repositories"][0]["manifest"]["text"] += " "
    elif mode == "empty":
        data = snapshot([])
    else:
        data["expected_counts"]["public"] = True
    result, report = run(tmp_path, data)
    assert result.returncode == 2
    assert report is None


def test_private_report_redaction(tmp_path):
    secret = "private-fixture-sensitive-name"
    result, report = run(tmp_path, snapshot([row(secret, "private", status="private-fixture-sensitive-value")]))
    assert result.returncode == 1
    combined = result.stdout + result.stderr + json.dumps(report)
    assert secret not in combined and "private-fixture-sensitive-value" not in combined
    assert report[0]["repo"] == "private-01" and report[0]["id"] == ""
