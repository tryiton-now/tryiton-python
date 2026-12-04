"""Verify webhook requests from TryItOn.

Events are signed with the Standard Webhooks scheme: ``webhook-id``, ``webhook-timestamp`` and
``webhook-signature`` headers, HMAC-SHA256 with your ``whsec_`` signing secret.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import re
import time
from datetime import datetime
from typing import Any, Mapping, Optional, Union, cast

from .client import TryItOnError
from .types import WebhookEvent

#: ``error_name`` of the TryItOnError that verify_webhook raises.
WEBHOOK_VERIFICATION_FAILED = "WebhookVerificationFailed"

_SECRET_PREFIX = "whsec_"
_DEFAULT_TOLERANCE_SECONDS = 300


def _fail(message: str) -> TryItOnError:
    return TryItOnError(message, status=None, error_name=WEBHOOK_VERIFICATION_FAILED)


def _header(headers: Mapping[str, Any], name: str) -> Optional[str]:
    # Any case, and the WSGI environ spelling (HTTP_WEBHOOK_ID) too.
    for key, value in headers.items():
        normalized = key.lower()
        if normalized.startswith("http_"):
            normalized = normalized[5:].replace("_", "-")
        if normalized == name:
            return " ".join(value) if isinstance(value, (list, tuple)) else str(value)
    return None


def _b64decode(value: str) -> Optional[bytes]:
    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        return None


def verify_webhook(
    payload: Union[str, bytes],
    headers: Mapping[str, Any],
    secret: str,
    *,
    tolerance_seconds: int = _DEFAULT_TOLERANCE_SECONDS,
    now: Optional[datetime] = None,
) -> WebhookEvent:
    """Check that a webhook request came from TryItOn and return its event.

    Pass the raw body exactly as it arrived (Flask: ``request.get_data()``, Django: ``request.body``): parsing
    the JSON and serializing it again changes the bytes and breaks the signature. ``headers`` may be any
    mapping, e.g. ``request.headers`` or a WSGI environ. During a secret rotation the request carries one
    signature per secret; any match passes.

    Raises:
        TryItOnError: ``error_name`` "WebhookVerificationFailed" when the headers are missing, the timestamp
            is more than ``tolerance_seconds`` from ``now``, no signature matches, or the body isn't JSON.
            Answer such a request with 400.
    """
    msg_id = _header(headers, "webhook-id")
    timestamp = _header(headers, "webhook-timestamp")
    signatures = _header(headers, "webhook-signature")
    if not msg_id or not timestamp or not signatures:
        raise _fail("Missing webhook-id, webhook-timestamp or webhook-signature header.")
    # ASCII digits only: str.isdigit() and int() also take other scripts' digits ("²" makes int() raise).
    if not re.fullmatch(r"[0-9]+", timestamp):
        raise _fail("webhook-timestamp is not a Unix time in seconds.")

    current = now.timestamp() if now is not None else time.time()
    if abs(int(current) - int(timestamp)) > tolerance_seconds:
        raise _fail("webhook-timestamp is too far from the current time.")

    key = _b64decode(secret[len(_SECRET_PREFIX):] if secret.startswith(_SECRET_PREFIX) else secret)
    if not key:
        raise _fail("The signing secret is not a valid whsec_ secret.")

    body = payload.encode("utf-8") if isinstance(payload, str) else payload
    expected = hmac.new(key, f"{msg_id}.{timestamp}.".encode("utf-8") + body, hashlib.sha256).digest()
    is_signed = False
    for entry in signatures.split(" "):
        version, _, signature = entry.partition(",")
        given = _b64decode(signature) if version == "v1" else None
        if given is not None and hmac.compare_digest(given, expected):
            is_signed = True
            break
    if not is_signed:
        raise _fail("No webhook signature matches the signing secret.")

    try:
        return cast(WebhookEvent, json.loads(body.decode("utf-8")))
    except ValueError:
        raise _fail("The webhook body is not valid JSON.") from None
