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


class LiveEditConfig(TypedDict):
    """Realtime editing availability, pricing and limits, as in ``LiveConfig["realtimeEditing"]``."""

    enabled: bool
    secondsPerCredit: int  # seconds of streaming one credit buys in an edit session
    maxSeconds: int
    minCredits: int  # credits needed to start an edit session
    maxConcurrentSessions: int
    maxPromptLength: int  # longest prompt, in characters
    maxImages: int  # most reference images per prompt
    minSecondsBetweenPrompts: int  # shortest gap between two prompts of one session, in seconds


class _LiveConfigBase(TypedDict):
    enabled: bool
    secondsPerCredit: int
    maxSeconds: int
    minCredits: int
    maxConcurrentSessions: int


class LiveConfig(_LiveConfigBase, total=False):
    """Live try-on availability and pricing, from ``GET /live/config``."""

    # Realtime editing (start_live_session with a `prompt`): its own switch, price and limits.
    realtimeEditing: LiveEditConfig


class LiveReference(TypedDict):
    """A reference image for realtime editing prompts.

    Name it in a prompt as ``<Image1>`` or ``<Image2>`` and pass its ``id`` in `images`.
    """

    id: str
    width: Optional[int]
    height: Optional[int]
    createdAt: str  # ISO 8601


class LiveEditInput(TypedDict):
    """What applies a realtime edit.

    ``appliedBy`` "server" (primary stream): the stream already changed, the device does
    nothing. "device": the browser hands ``prompt`` and ``referenceImage`` to its stream
    (`tryiton-live` does).
    """

    prompt: str
    referenceImage: Optional[str]
    appliedBy: str  # "server" | "device"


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
    """Deprecated: the `stream` of the primary stream, in the older response shape."""

    rtc: LiveViduRtc
    renderUid: str


class LiveIkawnConnection(TypedDict):
    """Deprecated: the `stream` of the backup stream, in the older response shape."""

    session: Dict[str, Any]


class _LiveConnectionBase(TypedDict):
    provider: str  # "primary" | "backup": the stream the session uses
    model: str
    token: Optional[str]  # always None now


class LiveConnection(_LiveConnectionBase, total=False):
    """Stream connection details for the end user's browser. Send it on unchanged."""

    # What the browser joins. Opaque. Present when `providers` held "primary" or "backup".
    stream: Dict[str, Any]
    # "backup" on a session that started on the primary stream. None on one that started on the
    # backup stream, which can still fail over to the primary stream. Present with `stream`.
    failover: Optional[str]
    # Deprecated: the response shape of integrations that send no `providers` or older codes.
    # Use `stream` and `failover`.
    vidu: LiveViduConnection
    ikawn: LiveIkawnConnection
    backup: Optional[str]


class _LiveSessionBase(TypedDict):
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


class LiveSession(_LiveSessionBase, total=False):
    """A live session's status and usage."""

    # "garment" (live try-on) or "edit" (realtime editing). Absent on sessions from before realtime editing.
    kind: str
    promptCount: int  # prompts sent to a realtime editing session after its start


class LiveSessionPage(TypedDict):
    """One page of ``GET /live/sessions``, newest first."""

    sessions: List[LiveSession]
    nextCursor: Optional[str]  # pass as `cursor` for the next (older) page; None on the last page


class _LiveSessionStartBase(TypedDict):
    ok: bool
    session: LiveSession
    clientSecret: str
    connection: LiveConnection
    secondsPerCredit: int
    maxSeconds: int
    secondsLeft: int
    garment: Optional[LiveSessionGarment]


class LiveSessionStart(_LiveSessionStartBase, total=False):
    """The full ``POST /live/sessions`` response. Send it to the browser unchanged."""

    edit: LiveEditInput  # a realtime editing session's first prompt, as the device applies it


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
    "LiveEditConfig",
    "LiveEditInput",
    "LiveReference",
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
