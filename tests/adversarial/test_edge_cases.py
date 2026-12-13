"""Reject unavailable and malformed provider responses without false green."""
import pytest
import requests
from jsonschema import Draft7Validator
from tools import validate_constellation as grove
import json


@pytest.mark.parametrize("status,body,expected", [
    (404, "", "HTTP 404"),
    (403, "", "forbidden"),
    (200, "[", "YAML parse error"),
    (200, "[]", "non-dict"),
])
def test_provider_failures_are_not_valid(monkeypatch, status, body, expected):
    def fetch(url, **kwargs):
        response = requests.Response()
        response.status_code = status
        response._content = body.encode()
        return response
    monkeypatch.setattr(requests, "get", fetch)
    validator = Draft7Validator(json.loads(grove.SCHEMA_FILE.read_text()))
    result = grove.validate_repo("fixture-repo", "test-token", validator)
    assert not result.ok and result.status == "error"
    assert expected in result.errors[0]
