"""The model feature: read a receipt photo with Gemini and suggest amount, date, merchant and category.

This is the only file that talks to the model provider. Nothing is saved here: the member checks the
suggestion in the form and presses save. The image is sent once and never stored or logged.
"""
import base64
import json
from datetime import date
from decimal import Decimal, InvalidOperation

import httpx

from src import config
from src.errors import Invalid
from src.services.categories import CATEGORIES

TIMEOUT_SECONDS = 8
FALLBACK_NOTE = "Could not read the receipt, type it in"
ACCEPTED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_BYTES = 5 * 1024 * 1024
PROMPT = (
    "Read this shop receipt. Answer with JSON only, with these keys: "
    '"amount" (the total paid, a number), "date" (YYYY-MM-DD), "merchant" (the shop name), '
    f'"category" (one of: {", ".join(CATEGORIES)}). Use null for anything you cannot read.'
)


class GeminiClient:
    """A thin client for the Gemini REST API. Tests pass in a fake with the same read() method."""

    def __init__(self, api_key: str, model: str, transport: httpx.BaseTransport | None = None):
        self.api_key = api_key
        self.model = model
        self.transport = transport

    def read(self, image: bytes, mime_type: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {
            "contents": [{"parts": [
                {"inline_data": {"mime_type": mime_type, "data": base64.b64encode(image).decode()}},
                {"text": PROMPT},
            ]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        with httpx.Client(timeout=TIMEOUT_SECONDS, transport=self.transport) as http:
            response = http.post(url, json=body, headers={"x-goog-api-key": self.api_key})
            response.raise_for_status()  # a 429 or a 5xx ends here and becomes the fallback
        return response.json()["candidates"][0]["content"]["parts"][0]["text"]


def default_client() -> GeminiClient | None:
    key = config.get("GEMINI_API_KEY")
    return GeminiClient(key, config.get("MODEL_NAME", "gemini-3.5-flash-lite")) if key else None


def _amount_cents(value) -> int | None:
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        return None
    if not amount.is_finite() or amount <= 0:
        return None
    return int((amount * 100).quantize(Decimal("1")))


def _date(value) -> str | None:
    try:
        parsed = date.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed.isoformat() if parsed <= date.today() else None


def validate_suggestion(answer: str) -> dict:
    """Keep only what passes the checks; a field that fails is left empty. Not JSON at all: nothing."""
    try:
        data = json.loads(answer)
    except (TypeError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    suggestion = {}
    amount = _amount_cents(data.get("amount"))
    if amount:
        suggestion["amount_cents"] = amount
    spent_on = _date(data.get("date"))
    if spent_on:
        suggestion["date"] = spent_on
    merchant = data.get("merchant")
    if isinstance(merchant, str) and merchant.strip():
        suggestion["merchant"] = merchant.strip()[:80]
    if data.get("category") is not None:
        suggestion["category"] = data["category"] if data["category"] in CATEGORIES else "other"
    return suggestion


def read_receipt(image: bytes, mime_type: str, client=None) -> dict:
    """Returns {"suggestion": {...}, "note": None} or, when anything fails, an empty suggestion and the note."""
    if mime_type not in ACCEPTED_TYPES:
        raise Invalid("Upload a JPEG, PNG or WebP photo of the receipt")
    if not image or len(image) > MAX_BYTES:
        raise Invalid("The photo must be smaller than 5 MB")
    client = client or default_client()
    if client is None:  # no key: the fallback is the whole feature
        return {"suggestion": {}, "note": FALLBACK_NOTE}
    try:
        answer = client.read(image, mime_type)
    except Exception:  # timeout, 429, provider down, unexpected answer shape
        return {"suggestion": {}, "note": FALLBACK_NOTE}
    suggestion = validate_suggestion(answer)
    return {"suggestion": suggestion, "note": None if suggestion else FALLBACK_NOTE}
