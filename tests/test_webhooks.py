"""Shared webhook verification cases (tests/fixtures/webhook-cases.json).

The fixture is generated: edit tryiton/backend/api-contract/webhook-cases.json and run
`node tryiton-sdk/sync-contract.mjs`.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tryiton import WEBHOOK_VERIFICATION_FAILED, TryItOnError, verify_webhook

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "webhook-cases.json").read_text(encoding="utf-8"))
CASES = FIXTURE["cases"]


def at(seconds):
    return datetime.fromtimestamp(seconds, tz=timezone.utc)


def test_error_name_matches_contract():
    assert WEBHOOK_VERIFICATION_FAILED == FIXTURE["errorName"]


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_contract(case):
    if case["expect"] == "event":
        assert verify_webhook(case["payload"], case["headers"], case["secret"], now=at(case["now"])) == case["event"]
        return

    with pytest.raises(TryItOnError) as raised:
        verify_webhook(case["payload"], case["headers"], case["secret"], now=at(case["now"]))
    assert raised.value.error_name == FIXTURE["errorName"]
    assert raised.value.status is None


def test_bytes_body_and_wsgi_environ_headers():
    case = CASES[0]
    environ = {"HTTP_" + name.upper().replace("-", "_"): value for name, value in case["headers"].items()}
    event = verify_webhook(case["payload"].encode("utf-8"), environ, case["secret"], now=at(case["now"]))
    assert event == case["event"]


def test_tolerance_seconds():
    case = CASES[0]
    with pytest.raises(TryItOnError):
        verify_webhook(case["payload"], case["headers"], case["secret"], now=at(case["now"] + 120), tolerance_seconds=60)
