"""Exercise the real schema and legacy GitHub response boundary."""
import json
from pathlib import Path

import pytest
import requests
from jsonschema import Draft7Validator
from tools import validate_constellation as grove

SCHEMA = json.loads(grove.SCHEMA_FILE.read_text())


def fixture(**overrides):
    data = {"schema_version": "1.0", "id": "fixture-repo",
            "display_name": "Fixture", "owner": "cherry", "lane": "ai-core",
            "visibility": "public", "status": "foundation",
            "purpose": {"problem": "A real contract fixture.", "audience": ["operators"]},
            "first_proof": {"artifact": "fixture-proof", "status": "planned"}}
    data.update(overrides)
    return data


def test_valid_network_contract(monkeypatch):
    def fetch(url, **kwargs):
        assert url.endswith("/fixture-repo/contents/mermicorn.repo.yaml")
        assert kwargs["timeout"] == 10
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps(fixture()).encode()
        return response
    monkeypatch.setattr(requests, "get", fetch)
    result = grove.validate_repo("fixture-repo", "test-token", Draft7Validator(SCHEMA))
    assert result.ok and result.data["id"] == "fixture-repo"


def test_wrong_repo_identity_is_rejected():
    result = grove.validate_manifest("fixture-repo", fixture(id="other-repo"), Draft7Validator(SCHEMA))
    assert result.status == "invalid"
    assert "Manifest id does not match repository" in result.errors


def test_generator_enums_are_accepted():
    # Existing producer contract, Mega Boot main 1201d2b5, schema blob aa91994d.
    lanes = ["identity-governance", "ai-core", "commerce", "private-ops",
             "core", "passion-commerce", "commerce-service", "collectibles-commerce",
             "automotive-commerce", "gaming", "career"]
    statuses = ["foundation", "first-proof", "active", "stable", "planned",
                "operational", "upgraded", "building", "testing", "proof_ready",
                "published", "blocked", "archived"]
    proofs = ["planned", "in-progress", "draft", "tested", "verified", "published", "complete", "current"]
    validator = Draft7Validator(SCHEMA)
    failures = []
    for key, values in (("lane", lanes), ("status", statuses)):
        for value in values:
            if not grove.validate_manifest("fixture-repo", fixture(**{key: value}), validator).ok:
                failures.append((key, value))
    for value in proofs:
        if not grove.validate_manifest("fixture-repo", fixture(first_proof={"artifact": "fixture-proof", "status": value}), validator).ok:
            failures.append(("first_proof.status", value))
    assert failures == []
