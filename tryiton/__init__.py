"""Official Python SDK for the TryItOn virtual try-on API.

See https://docs.tryiton.now for the full API reference.
"""

from .client import (
    TryItOn,
    TryItOnError,
    HAIRCUTS,
)
from .types import (
    Status,
    Credits,
    LiveConfig,
    LiveEditConfig,
    LiveEditInput,
    LiveReference,
    LiveGarment,
    LiveGarmentInput,
    LiveSessionGarment,
    LiveConnection,
    LiveSession,
    LiveSessionPage,
    LiveSessionStart,
    TryOnWebhookData,
    WebhookEvent,
)
from .webhooks import WEBHOOK_VERIFICATION_FAILED, verify_webhook

__all__ = [
    "TryItOn",
    "TryItOnError",
    "HAIRCUTS",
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
    "verify_webhook",
    "WEBHOOK_VERIFICATION_FAILED",
]
# Single source of the SDK version (sent in the User-Agent); keep it equal to pyproject.toml.
__version__ = "2.9.0"
