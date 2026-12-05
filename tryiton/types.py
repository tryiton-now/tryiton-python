"""Response types for the TryItOn API client.

`Status` and `Credits` are dataclasses (attribute access, as since 0.1.0). The live
try-on responses are `TypedDict`s: plain dicts at runtime, typed for checkers. They
mirror the backend's JSON (camelCase keys) and may gain keys in later API versions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, TypedDict


@dataclass
class Status:
    """A job's status snapshot, from ``GET /status/{id}``."""

    status: str  # "processing" | "completed" | "failed"
    output: List[str]
    # The failure reason of a failed job, as plain text; None otherwise.
    error: Optional[str]


@dataclass
class Credits:
    """Your credit balance, from ``GET /credits``."""

    on_demand: int
    subscription: int
    purchased: int
    reserved: int


class LiveConfig(TypedDict):
    """Live try-on availability and pricing, from ``GET /live/config``."""

    enabled: bool
    secondsPerCredit: int
    maxSeconds: int
    minCredits: int
    maxConcurrentSessions: int


class LiveGarment(TypedDict):
    """A garment (or outfit) prepared for live try-on."""

    id: str
    category: str  # the item's category, or "outfit" for a prepare_live_outfit result
    subcategory: Optional[str]
    description: Optional[str]
    prompt: str  # the prompt the stream uses
    enhancePrompt: bool  # whether the stream rewrites `prompt`
    items: Optional[List[str]]  # an outfit's garment ids, top to bottom; None for a single garment
    createdAt: str  # ISO 8601


class LiveGarmentInput(TypedDict):
    """The stream input for a prepared garment."""

    prompt: str
    enhancePrompt: bool
    referenceImage: str  # data URL


class LiveSessionGarment(LiveGarment):
    """The starting garment of a live session, with its stream input."""

    input: Optional[LiveGarmentInput]


class LiveViduRtc(TypedDict):
    token: str
    userId: str


class LiveViduConnection(TypedDict):
    """The RTC channel the browser joins on the primary stream."""

    rtc: LiveViduRtc
    renderUid: str


class LiveIkawnConnection(TypedDict):
    """The backup stream's session. Pass it on to the browser unchanged."""

    session: Dict[str, Any]


class _LiveConnectionBase(TypedDict):
    provider: str  # "vidu" (primary stream) | "ikawn" (backup stream)
    model: str
    token: Optional[str]  # always None now


class LiveConnection(_LiveConnectionBase, total=False):
    """Media-provider connection details for the end user's browser."""

    vidu: LiveViduConnection  # primary stream only
    ikawn: LiveIkawnConnection  # backup stream only
    # "ikawn" on a session that started on the primary stream. None on one that started on the
    # backup stream, which can still fail over to the primary stream.
    backup: Optional[str]


class LiveSession(TypedDict):
    """A live session's status and usage."""

    id: str
    status: str  # "active" | "ended"
    endReason: Optional[str]
    seconds: int
    creditsCharged: int  # what was charged; a refund doesn't change it
    endUserId: Optional[str]
    apiKeyId: Optional[str]  # the API key that started the session
    # True when the held credit was given back for a failed connect, or support refunded the session.
    refunded: bool
    creditsRefunded: int  # credits support refunded by hand; 0 otherwise
    createdAt: str  # ISO 8601
    endedAt: Optional[str]


class LiveSessionPage(TypedDict):
    """One page of ``GET /live/sessions``, newest first."""

    sessions: List[LiveSession]
    nextCursor: Optional[str]  # pass as `cursor` for the next (older) page; None on the last page


class LiveSessionStart(TypedDict):
    """The full ``POST /live/sessions`` response. Send it to the browser unchanged."""

    ok: bool
    session: LiveSession
    clientSecret: str
    connection: LiveConnection
    secondsPerCredit: int
    maxSeconds: int
    secondsLeft: int
    garment: Optional[LiveSessionGarment]


class TryOnWebhookData(TypedDict):
    """``data`` of a ``tryon.completed`` or ``tryon.failed`` webhook event: the job's status."""

    jobId: str
    status: str  # "completed" | "failed"
    output: List[str]
    # Why the job failed, as plain text; None otherwise.
    error: Optional[str]


class WebhookEvent(TypedDict):
    """A webhook event, as ``verify_webhook`` returns it.

    ``type`` is "tryon.completed", "tryon.failed" or "webhook.test". For the try-on events ``data`` is a
    ``TryOnWebhookData``; for the test event it holds a ``message``. ``id`` is the same on every retry: skip ids
    you already handled.
    """

    id: str
    type: str
    created_at: str
    data: Dict[str, Any]


__all__ = [
    "Status",
    "Credits",
    "LiveConfig",
    "LiveGarment",
    "LiveGarmentInput",
    "LiveSessionGarment",
    "LiveConnection",
    "LiveSession",
    "LiveSessionPage",
    "LiveSessionStart",
    "TryOnWebhookData",
    "WebhookEvent",
]
