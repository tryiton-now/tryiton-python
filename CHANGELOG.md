# Changelog

All notable changes to the `tryiton` Python SDK are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.9.0] - 2026-12-16

### Added

- Live `providers` now take `"primary"` and `"backup"`. With them, the connection carries `stream` (what the browser
  joins) and `failover` instead of the older stream keys. Send tryiton-live's `LIVE_PROVIDERS` (0.7+).

### Deprecated

- The connection's `vidu`, `ikawn` and `backup` keys, and the older `providers` codes. They still work: an integration
  that sends no `providers` or the older codes gets the response it was built for.

## [2.8.0] - 2026-12-16

Realtime editing (Aurele): a live camera stream steered by a text prompt.

### Added

- `start_live_session(prompt=..., images=[...])`: start a realtime editing session instead of a try-on session. The
  start response carries `edit`, the first prompt as the device applies it.
- `upload_live_reference(image)`: upload a reference image for prompts (`<Image1>`, `<Image2>`). Returns a
  `LiveReference`.
- `LiveConfig` gains `realtimeEditing` (`LiveEditConfig`): the switch, price and limits of edit sessions.
- `LiveSession` gains `kind` (`"garment"` | `"edit"`) and `promptCount`. `LiveSessionStart` gains `edit`
  (`LiveEditInput`).

## [2.7.0] - 2026-12-12

### Added

- `TryItOnError.code`: the API's optional, stable error code (for example `"OUT_OF_CREDITS"`), or `None` when the
  response has none. Branch on it instead of the message, which the API may translate.

## [2.6.0] - 2026-12-05

Live try-on's new backup stream.

### Added

- Eight new haircut values: ButterflyCut, FrenchBob, LowTaperFade, MiddlePart, ModernMullet, SlickBack, TexturedCrop and WolfCut (42 in all).
- `LiveConnection` (TypedDict) gains `ikawn`: the backup stream's session, for the browser (pass it on as is).

### Changed

- Live try-on has new primary and backup streams. With tryiton-live 0.5+, send `start_live_session(providers=["vidu", "ikawn"])`
  (its `LIVE_PROVIDERS`): a session can start on the backup while the primary stream is down, and fails over to the other
  stream if one fails to connect.
- The primary stream needs a garment at start. Without `garment_id`, only the backup stream can start the session, so
  `providers` must include `"ikawn"`. Otherwise the start returns 503 `LiveTryonUnavailable`.
- The server ignores codes it no longer serves. A `providers` list holding only a retired code now acts like leaving
  `providers` out: it no longer turns the backup off.
- `connection.token` is always None now. Browsers need tryiton-live 0.4 or later to play the primary stream, and 0.5 or
  later for the backup stream and failover in both directions.
- `allowed_origin` is still accepted and checked, but it has no effect now. Stream credentials are scoped to the session.

## [2.5.2] - 2026-12-04

### Changed

- No code changes. Richer package keywords and description, and README diagrams for the job lifecycle and live try-on.

## [2.5.1] - 2026-12-04

### Changed

- README: a try-on hero image (shopper photo + product image to result) and the live try-on loop. No code changes.

## [2.5.0] - 2026-12-04

### Added

- `verify_webhook(payload, headers, secret, *, tolerance_seconds=300, now=None)`: checks that a webhook request came from TryItOn and returns the event
  (`tryon.completed`, `tryon.failed`, `webhook.test`). Verifies the Standard Webhooks signature with your
  `whsec_` secret, accepts either secret during a rotation and rejects timestamps more than 5 minutes off.
  Raises `TryItOnError` with `error_name` `"WebhookVerificationFailed"` otherwise. `WebhookEvent` and `TryOnWebhookData` types, `WEBHOOK_VERIFICATION_FAILED` constant.

## [2.4.0] - 2026-12-04

### Added

- `list_live_sessions(*, limit=None, cursor=None, status=None, end_reason=None, api_key_id=None, refunded=None)`:
  your API live sessions, newest first (`GET /live/sessions`). Returns `{"sessions": [...], "nextCursor": ...}`;
  pass `nextCursor` as `cursor` for the next page. New `LiveSessionPage` type.
- `LiveSession` gains `apiKeyId` (the key that started the session), `refunded` (the held credit was given back for
  a failed connect, or support refunded the session) and `creditsRefunded` (credits support refunded by hand).
  `creditsCharged` still shows what was charged.

## [2.3.0] - 2026-12-03

### Added

- `start_live_session(providers=...)`: what the browser client can play, the primary stream included. Live sessions now
  have a backup stream by default: when the primary stream fails to connect, `tryiton-live` 0.4+ switches the same
  session to the backup (`"vidu"`). Send both streams to also start sessions on the backup while the primary
  stream is down, or the primary stream alone for no backup.
- `LiveConnection` gains `vidu` (the RTC channel, backup stream only) and `backup` (`"vidu"` when the session can switch).
  `token` is `None` on the backup stream.

## [2.2.0] - 2026-11-27

### Added

- `prepare_live_garment()` takes four optional keyword overrides: `detail_images` (up to 3 extra views that only
  sharpen the description), `description` (your own item description, max 200 chars, used inside the generated
  prompt), `instructions` (your own prompt, max 1000 chars, used verbatim) and `enhance_prompt` (`False` turns off the
  stream's prompt rewriting; the API defaults to `True`).
- `prepare_live_outfit(garment_ids, *, instructions=None, enhance_prompt=None)` combines 2-3 prepared garments into
  one outfit (`POST /live/outfits`). Its `id` works wherever a garment id does: `start_live_session(garment_id=...)`
  and the browser's `switchGarment`.
- `LiveGarment` gains `prompt`, `enhancePrompt` and `items` (an outfit's garment ids top to bottom, else `None`).
  `category` can be `"outfit"`.

### Deprecated

- `try_on_fashion(mode=..., moderation_level=...)`: the API ignores `mode` and validates `moderation_level` without applying it. Passing either now emits a `DeprecationWarning`; both are removed in 3.0.

## [2.1.0] - 2026-11-26

### Added

- Live (real-time webcam) try-on endpoints: `get_live_config`, `prepare_live_garment`, `start_live_session`,
  `get_live_session` and `stop_live_session`.
- Every request sends `User-Agent: tryiton-python/<version>`.
- Typed responses: `TypedDict`s `LiveConfig`, `LiveGarment`, `LiveSession`, `LiveSessionStart` (plus the nested
  `LiveGarmentInput`, `LiveSessionGarment`, `LiveConnection`) in `tryiton.types`, re-exported from `tryiton`. They are
  plain dicts at runtime. `Status` and `Credits` stay dataclasses and now live in `tryiton.types` too (still importable
  from `tryiton` and `tryiton.client`).
- `py.typed` marker, so type checkers use the package's annotations.
- The shared cross-SDK contract tests, unit tests, and a GitHub Actions workflow (Python 3.8 to 3.13, pytest + mypy).
  `pip install -e ".[dev]"` installs the tooling.

### Fixed

- API errors now carry the backend's `error.name` and `error.message` (`{"ok": false, "error": {...}}`). Before, the
  message was always `HTTP <status>` and `error_name` was empty. Legacy top-level `error`/`message` strings still work.
- `wait_for_result` on a failed job raised `AttributeError` instead of `TryItOnError`, because `GET /status` sends the
  failure reason as a plain string. It now raises `TryItOnError` with that reason as the message and `error_name`
  `"ProcessingError"`.
- `get_status` (and so `wait_for_result`) URL-escapes the job id.
- `Status.error` is annotated as `Optional[str]`, matching what the API returns (was `Optional[Dict[str, str]]`).
- `tryiton.__version__` was stuck at `0.1.0`; it now matches the package version.

## [2.0.0] - 2026-07-14

### Changed

- **Breaking:** `try_on_clothes` is now `try_on_fashion` and calls `POST /tryon/fashion` (it covers clothing, footwear,
  eyewear, headwear, jewelry and accessories).

## [1.1.0] - 2026-07-14

### Added

- `region` for `try_on_tattoo`: pins the tattoo to a normalized `{x, y, w, h}` box on the body image.

## [1.0.0] - 2026-06-24

### Added

- `num_samples` (1-4) and `output_format` (`png`/`jpeg`) on every try-on.

### Removed

- **Breaking:** the `seed`, `segmentation_free` and `garment_photo_type` options of the clothes try-on.

## [0.1.0] - 2026-06-22

### Added

- Initial release: clothing/accessory, hairstyle and tattoo try-on, `get_status`, `get_credits` and the
  `wait_for_result` polling helper.

[Unreleased]: https://github.com/tryiton-now/tryiton-python/compare/v2.8.0...HEAD
[2.8.0]: https://github.com/tryiton-now/tryiton-python/compare/v2.7.0...v2.8.0
[2.7.0]: https://github.com/tryiton-now/tryiton-python/compare/v2.6.0...v2.7.0
[2.6.0]: https://github.com/tryiton-now/tryiton-python/compare/v2.5.2...v2.6.0
[2.5.2]: https://github.com/tryiton-now/tryiton-python/compare/v2.5.1...v2.5.2
[2.5.1]: https://github.com/tryiton-now/tryiton-python/compare/v2.5.0...v2.5.1
[2.5.0]: https://github.com/tryiton-now/tryiton-python/compare/v2.4.0...v2.5.0
[2.4.0]: https://github.com/tryiton-now/tryiton-python/compare/v2.3.0...v2.4.0
[2.3.0]: https://github.com/tryiton-now/tryiton-python/compare/v2.2.0...v2.3.0
[2.2.0]: https://github.com/tryiton-now/tryiton-python/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/tryiton-now/tryiton-python/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/tryiton-now/tryiton-python/compare/v1.1.0...v2.0.0
[1.1.0]: https://github.com/tryiton-now/tryiton-python/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/tryiton-now/tryiton-python/compare/v0.1.0...v1.0.0
[0.1.0]: https://github.com/tryiton-now/tryiton-python/releases/tag/v0.1.0
