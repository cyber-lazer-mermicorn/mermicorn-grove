"""Root observation and first-party checkout contracts. No credentials or network."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
import requests

from tools import validate_constellation as grove


@pytest.mark.parametrize(("status", "body", "expected"), [
    (404, {}, "absence not established"),
    (403, {}, "absence not established"),
    (200, {"tree": [], "truncated": False}, "MISSING"),
    (200, {"tree": [], "truncated": True}, "incomplete"),
    (200, {"tree": []}, "incomplete"),
    (200, {"tree": [{"path": grove.YAML_FILE}], "truncated": False}, "present"),
    (200, {"tree": [None], "truncated": False}, "malformed"),
    (200, "bad data", "malformed"),
])
def test_missing_requires_complete_root(monkeypatch, status, body, expected):
    seen = []
    def get(url, **kwargs):
        seen.append(url)
        assert kwargs["headers"]["Authorization"] == "Bearer test"
        resp = requests.Response()
        resp.status_code = status if url.endswith("/git/trees/HEAD") else 404
        resp._content = json.dumps(body).encode()
        return resp
    monkeypatch.setattr(requests, "get", get)
    _, error = grove.fetch_yaml("sample", "test")
    assert expected in error and len(seen) == 2


def cli(*args):
    return subprocess.run([sys.executable, str(grove.SCHEMA_FILE.parents[1] / "tools" / "validate_constellation.py"), *args],
                          capture_output=True, text=True,
                          env={k: v for k, v in os.environ.items() if k != "GITHUB_TOKEN"})


def test_checked_out_real_grove_manifest(tmp_path):
    report = tmp_path / "report.json"
    result = cli("--local-manifest", str(grove.SCHEMA_FILE.parents[1] / grove.YAML_FILE),
                 "--repo", "mermicorn-grove", "--visibility", "public", "--output", str(report))
    assert result.returncode == 0, result.stderr
    assert json.loads(report.read_text())[0]["status"] == "valid"


def test_mismatched_private_input_redacted(tmp_path):
    source = tmp_path / "input"
    source.write_text("id: unexpected-sensitive-marker\n")
    report = tmp_path / "report"
    result = cli("--local-manifest", str(source), "--repo", "private-sensitive-name",
                 "--visibility", "private", "--output", str(report))
    assert result.returncode == 1
    assert json.loads(report.read_text())[0]["status"] == "invalid"
    assert "sensitive" not in result.stdout + result.stderr + report.read_text()


def test_visibility_required_for_local(tmp_path):
    result = cli("--local-manifest", str(tmp_path), "--repo", "sample")
    assert result.returncode == 2


def test_invalid_local_encoding_returns_incomplete(tmp_path):
    source = tmp_path / "input"
    source.write_bytes(b"\xff")
    result = cli("--local-manifest", str(source), "--repo", "sample", "--visibility", "private")
    assert result.returncode == 2
