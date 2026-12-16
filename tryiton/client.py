"""TryItOn API client."""

from __future__ import annotations

import time
import warnings
from typing import Any, Dict, List, Optional, cast
from urllib.parse import quote, urlencode

import requests

from .types import (
    Credits,
    LiveConfig,
    LiveGarment,
    LiveReference,
    LiveSession,
    LiveSessionPage,
    LiveSessionStart,
    Status,
)

DEFAULT_BASE_URL = "https://tryiton.now/api/v1"

# Supported `haircut` values for hairstyle try-on.
HAIRCUTS = [
    "Afro", "BobCut", "BowlCut", "BoxBraids", "ButterflyCut", "BuzzCut", "Chignon",
    "CombOver", "CornrowBraids", "CurlyBob", "CurlyShag", "DoubleBun", "Dreadlocks",
    "FauxHawk", "FishtailBraid", "FrenchBob", "LongCurly", "LongHairTiedUp",
    "LongHimeCut", "LongStraight", "LongTwintails", "LongWavy", "LongWavyCurtainBangs",
    "LowTaperFade", "ManBun", "MessyTousled", "MiddlePart", "ModernMullet", "PixieCut",
    "Pompadour", "Ponytail", "ShortCurlyPixie", "ShortTwintails", "ShoulderLengthHair",
    "SlickBack", "Spiky", "TexturedCrop", "TexturedFringe", "TwinBraids", "Updo",
    "WavyShag", "WolfCut",
]


class TryItOnError(Exception):
    """Raised for API-level errors and runtime (job) failures.

    Attributes:
        status: HTTP status code, or None for a runtime job failure.
        error_name: The API error name, e.g. "OutOfCredits" or "ProcessingError".
        code: The API's stable error code, e.g. "OUT_OF_CREDITS", or None when the response has
            none. Optional on the wire and the same in every language: branch on it, not on
            the message, which may be translated.
    """

    def __init__(
        self,
        message: str,
        *,
        status: Optional[int] = None,
        error_name: Optional[str] = None,
        code: Optional[str] = None,
    ):
        super().__init__(message)
        self.status = status
        self.error_name = error_name
        self.code = code


class TryItOn:
    """Client for the TryItOn virtual try-on API.

    Example:
        client = TryItOn(api_key="...")
        job_id = client.try_on_fashion(
            model_image="https://example.com/model.jpg",
            garment_image="https://example.com/tshirt.jpg",
            category="clothing",
            subcategory="tops",
        )
        urls = client.wait_for_result(job_id)
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 60.0,
        session: Optional[requests.Session] = None,
    ):
        if not api_key:
            raise TryItOnError("An api_key is required.", error_name="ConfigError")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()
        # Imported here, not at module level: the package __init__ imports this module first.
        from . import __version__

        self._user_agent = f"tryiton-python/{__version__}"

    def try_on_fashion(
        self,
        *,
        model_image: str,
        garment_image: str,
        category: Optional[str] = None,
        subcategory: Optional[str] = None,
        mode: Optional[str] = None,
        num_samples: Optional[int] = None,
        output_format: Optional[str] = None,
        moderation_level: Optional[str] = None,
    ) -> str:
        """Put a garment or accessory on a person. Returns the job id.

        `category` is one of auto | clothing | eyewear | footwear | headwear |
        jewelry | accessories | others. `clothing`, `jewelry`, and `accessories`
        require a `subcategory`. `num_samples` is 1-4 (charged per image),
        and `output_format` is "png" or "jpeg".

        Deprecated: `mode` is ignored by the API, and `moderation_level` is
        validated but has no effect. Both emit a DeprecationWarning and will be
        removed in 3.0.
        """
        if mode is not None or moderation_level is not None:
            warnings.warn(
                "try_on_fashion: `mode` and `moderation_level` have no effect and will be removed in 3.0",
                DeprecationWarning,
                stacklevel=2,
            )
        body = {
            "model_image": model_image,
            "garment_image": garment_image,
            "category": category,
            "subcategory": subcategory,
            "mode": mode,
            "num_samples": num_samples,
            "output_format": output_format,
            "moderation_level": moderation_level,
        }
        return cast(str, self._request("POST", "/tryon/fashion", body)["jobId"])

    def try_on_hairstyle(
        self,
        *,
        face_image: str,
        haircut: str,
        hair_color: Optional[str] = None,
        num_samples: Optional[int] = None,
        output_format: Optional[str] = None,
    ) -> str:
        """Restyle a person's hair. Returns the job id.

        `num_samples` is 1-4 (charged per image) and `output_format` is "png"
        or "jpeg".
        """
        body = {
            "face_image": face_image,
            "haircut": haircut,
            "hair_color": hair_color,
            "num_samples": num_samples,
            "output_format": output_format,
        }
        return cast(str, self._request("POST", "/tryon/hairstyle", body)["jobId"])

    def try_on_tattoo(
        self,
        *,
        body_image: str,
        design_image: str,
        placement: Optional[str] = None,
        region: Optional[Dict[str, float]] = None,
        num_samples: Optional[int] = None,
        output_format: Optional[str] = None,
    ) -> str:
        """Ink a design onto skin. Returns the job id.

        `placement` is free text ("on the right forearm, small"). `region` pins the
        exact spot: ``{"x", "y", "w", "h"}`` normalized 0-1 from the top-left,
        each side >= 0.06; with it, `placement` only describes size/style.

        `num_samples` is 1-4 (charged per image) and `output_format` is "png"
        or "jpeg".
        """
        body = {
            "body_image": body_image,
            "design_image": design_image,
            "placement": placement,
            "region": region,
            "num_samples": num_samples,
            "output_format": output_format,
        }
        return cast(str, self._request("POST", "/tryon/tattoo", body)["jobId"])

    def get_status(self, job_id: str) -> Status:
        """Fetch the current status of a job. The id is URL-escaped."""
        data = self._request("GET", f"/status/{quote(str(job_id), safe='')}")
        return Status(
            status=data.get("status", "processing"),
            output=data.get("output") or [],
            error=data.get("error"),
        )

    def get_credits(self) -> Credits:
        """Fetch your current credit balance."""
        c = self._request("GET", "/credits")["credits"]
        return Credits(
            on_demand=c.get("on_demand", 0),
            subscription=c.get("subscription", 0),
            purchased=c.get("purchased", 0),
            reserved=c.get("reserved", 0),
        )

    # Live (real-time webcam) try-on. Server side only: the end user's browser
    # streams with the `tryiton-live` npm package, using the response of
    # start_live_session (session-scoped credentials, never your API key).

    def get_live_config(self) -> LiveConfig:
        """Live try-on availability and pricing for your account.

        Returns a dict with ``enabled``, ``secondsPerCredit``, ``maxSeconds``,
        ``minCredits`` and ``maxConcurrentSessions``, plus ``realtimeEditing``:
        the switch, price and limits of realtime editing sessions.
        """
        data = self._request("GET", "/live/config")
        return cast(LiveConfig, {k: v for k, v in data.items() if k != "ok"})

    def prepare_live_garment(
        self,
        garment_image: str,
        *,
        category: Optional[str] = None,
        subcategory: Optional[str] = None,
        detail_images: Optional[List[str]] = None,
        description: Optional[str] = None,
        instructions: Optional[str] = None,
        enhance_prompt: Optional[bool] = None,
    ) -> LiveGarment:
        """Prepare a garment for live try-on. Returns the garment dict.

        Do it once per product ahead of time (e.g. at catalog sync): it's cached
        per image, category and overrides, so starting a session or switching
        garments later is instant. `garment_image` is a URL or base64 data URL.
        Passing `category` (and `subcategory`, e.g. "tops") is recommended; omit
        it to let it be detected.

        Optional overrides: `detail_images` is up to 3 extra views (URLs or data
        URLs) that only sharpen the description. `description` (max 200 chars)
        is your own item description, used inside the generated prompt.
        `instructions` (max 1000 chars) is your own prompt, used verbatim
        instead of the generated one. `enhance_prompt=False` stops the stream
        from rewriting the prompt (the API defaults to True).

        The dict has ``id`` (pass it to start_live_session), ``category``,
        ``subcategory``, ``description``, ``prompt``, ``enhancePrompt``,
        ``items`` (None for a single garment) and ``createdAt``.
        """
        body = {
            "garment_image": garment_image,
            "category": category,
            "subcategory": subcategory,
            "detail_images": detail_images,
            "description": description,
            "instructions": instructions,
            "enhance_prompt": enhance_prompt,
        }
        return cast(LiveGarment, self._request("POST", "/live/garments", body)["garment"])

    def prepare_live_outfit(
        self,
        garment_ids: List[str],
        *,
        instructions: Optional[str] = None,
        enhance_prompt: Optional[bool] = None,
    ) -> LiveGarment:
        """Combine 2-3 prepared garments into one outfit worn together.

        Returns the outfit as a garment dict with ``category`` "outfit" and
        ``items`` = the garment ids top to bottom. Its ``id`` works wherever a
        garment id does (start_live_session, the browser's switchGarment).
        It's cached per set of garments and overrides, so swapping one item is
        preparing the new set and switching to it. `instructions` and
        `enhance_prompt` work as in prepare_live_garment.
        """
        body = {
            "garment_ids": list(garment_ids),
            "instructions": instructions,
            "enhance_prompt": enhance_prompt,
        }
        return cast(LiveGarment, self._request("POST", "/live/outfits", body)["outfit"])

    def upload_live_reference(self, image: str) -> LiveReference:
        """Upload a reference image for realtime editing prompts. Free.

        `image` is a URL or base64 data URL: a cap, a pair of sunglasses, a
        background. Images that show nudity are refused. The same image again
        returns the same reference; one unused for 30 days is deleted.

        Returns the reference dict (``id``, ``width``, ``height``,
        ``createdAt``). Name it in a prompt as ``<Image1>`` or ``<Image2>`` and
        pass its ``id`` in start_live_session's `images`.
        """
        data = self._request("POST", "/live/references", {"image": image})
        return cast(LiveReference, data["reference"])

    def start_live_session(
        self,
        *,
        garment_id: Optional[str] = None,
        prompt: Optional[str] = None,
        images: Optional[List[str]] = None,
        max_seconds: Optional[int] = None,
        end_user_id: Optional[str] = None,
        allowed_origin: Optional[str] = None,
        providers: Optional[List[str]] = None,
    ) -> LiveSessionStart:
        """Start a live session for one end user. Holds the first credit.

        Returns the full response body (``session``, ``clientSecret``,
        ``connection``, ``secondsPerCredit``, ``maxSeconds``, ``secondsLeft``,
        ``garment``, and ``edit`` for a realtime editing session). Send it to
        the browser unchanged; it streams with ``connectLiveTryOn`` from the
        `tryiton-live` npm package.

        `garment_id` is a prepared garment to start with. The primary stream
        needs one at start. Without it, only the backup stream can start the
        session, so send `providers` with "backup" in it. Not with `prompt`.

        Realtime editing: send `prompt` instead of `garment_id`, e.g. "turn the
        background into a neon city street". It is checked first: a prompt that
        isn't allowed fails with 422 ``PromptBlocked`` and holds nothing.
        `images` is up to 2 reference ids from upload_live_reference, named in
        the prompt as ``<Image1>`` and ``<Image2>``; only with `prompt`.

        `max_seconds` caps the
        session (10 to the account's maxSeconds). `end_user_id` is your id for
        the end user: one stream per end user, a restart ends the previous one.

        `providers` is what the browser client can play. Send
        ``["primary", "backup"]``, tryiton-live's LIVE_PROVIDERS (0.7+): the session
        starts on the primary stream, or on the backup while the primary is
        down, and can fail over to the other. Left out, the session starts on the primary
        stream only, but a tryiton-live 0.5+ browser can still move it to the
        backup if the primary fails to connect. Codes the server no longer
        serves are ignored, so a list holding only a retired code acts like
        leaving `providers` out: it doesn't turn the backup off. With no
        `garment_id` and no "backup" in `providers`, the start fails with 503
        ``LiveTryonUnavailable``.

        `allowed_origin` is still accepted and checked, but it has no effect
        now: the stream credentials are scoped to the session.
        """
        body = {
            "garment_id": garment_id,
            "prompt": prompt,
            "images": images,
            "max_seconds": max_seconds,
            "end_user_id": end_user_id,
            "allowed_origin": allowed_origin,
            "providers": providers,
        }
        return cast(LiveSessionStart, self._request("POST", "/live/sessions", body))

    def get_live_session(self, session_id: str) -> LiveSession:
        """Status and usage of a live session. Returns the session dict."""
        data = self._request("GET", f"/live/sessions/{quote(session_id, safe='')}")
        return cast(LiveSession, data["session"])

    def list_live_sessions(
        self,
        *,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        status: Optional[str] = None,
        end_reason: Optional[str] = None,
        api_key_id: Optional[str] = None,
        refunded: Optional[bool] = None,
    ) -> LiveSessionPage:
        """Your API live sessions, newest first, one page at a time.

        Returns ``{"sessions": [...], "nextCursor": ...}``. Pass ``nextCursor``
        as `cursor` for the next (older) page; it is None on the last one.

        All filters are optional. `limit` is 1-100 (the API defaults to 20).
        `status` is "active" or "ended". `end_reason` is e.g. "user", "error",
        "out_of_credits" or "time_limit". `api_key_id` keeps the sessions
        started with that key. `refunded=True` keeps only refunded sessions
        (False doesn't filter).
        """
        query = {
            "limit": limit,
            "cursor": cursor,
            "status": status,
            "end_reason": end_reason,
            "api_key_id": api_key_id,
            # refunded=false doesn't filter, so only True is sent.
            "refunded": "true" if refunded is True else None,
        }
        data = self._request("GET", f"/live/sessions{_query_string(query)}")
        return cast(LiveSessionPage, {k: v for k, v in data.items() if k != "ok"})

    def stop_live_session(self, session_id: str) -> LiveSession:
        """End a live session from your server (e.g. the user left). Idempotent.

        Returns the ended session dict.
        """
        data = self._request("POST", f"/live/sessions/{quote(session_id, safe='')}/stop", {})
        return cast(LiveSession, data["session"])

    def wait_for_result(
        self,
        job_id: str,
        *,
        poll_interval: float = 2.0,
        timeout: float = 120.0,
    ) -> List[str]:
        """Poll a job until it completes, then return the output image URLs.

        Raises TryItOnError if the job fails or the timeout is reached.
        """
        deadline = time.monotonic() + timeout
        while True:
            status = self.get_status(job_id)
            if status.status == "completed":
                return status.output
            if status.status == "failed":
                raise _job_failure(status.error)
            if time.monotonic() > deadline:
                raise TryItOnError(
                    f"Timed out waiting for job {job_id} after {timeout}s.",
                    error_name="Timeout",
                )
            time.sleep(poll_interval)

    def _request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {"Authorization": f"Bearer {self.api_key}", "User-Agent": self._user_agent}
        payload = None
        if body is not None:
            payload = {k: v for k, v in body.items() if v is not None}
            headers["Content-Type"] = "application/json"

        try:
            resp = self._session.request(
                method, url, headers=headers, json=payload, timeout=self.timeout
            )
        except requests.RequestException as exc:
            raise TryItOnError(f"Network error: {exc}", error_name="NetworkError") from exc

        try:
            data = resp.json() if resp.content else {}
        except ValueError:
            data = {}

        if not resp.ok:
            # API envelope: {"ok": false, "error": {"name", "message"}}. Older shapes put strings at the top level.
            if not isinstance(data, dict):
                data = {}
            error = data.get("error")
            api_error: Dict[str, Any] = error if isinstance(error, dict) else {}
            top_message = data.get("message") if isinstance(data.get("message"), str) else None
            top_name = error if isinstance(error, str) else None
            code = api_error.get("code")
            raise TryItOnError(
                api_error.get("message") or top_message or f"HTTP {resp.status_code}",
                status=resp.status_code,
                error_name=api_error.get("name") or top_name,
                code=code if isinstance(code, str) else None,
            )

        return data


def _query_string(params: Dict[str, Any]) -> str:
    """``?a=1&b=2`` from the params that are set, keys sorted (the order every TryItOn
    SDK sends), or "" when none is."""
    pairs = sorted((k, str(v)) for k, v in params.items() if v is not None)
    return f"?{urlencode(pairs)}" if pairs else ""


def _job_failure(error: Any) -> TryItOnError:
    """The error for a failed job. `GET /status` sends the reason as a plain string; a
    `{"name", "message"}` dict is still accepted from older API versions."""
    if isinstance(error, dict):
        return TryItOnError(
            error.get("message") or "Try-on failed.",
            error_name=error.get("name") or "ProcessingError",
        )
    message = error if isinstance(error, str) and error else "Try-on failed."
    return TryItOnError(message, error_name="ProcessingError")
