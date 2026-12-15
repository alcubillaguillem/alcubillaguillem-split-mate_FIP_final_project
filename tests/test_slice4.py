"""Slice 4: the receipt reader (AC-7, AC-20, AC-21). The model is never called: a fake client answers."""
import json
from datetime import date, timedelta

import httpx
import pytest

from src.services import receipt
from tests.conftest import count, sign_in

PHOTO = b"\xff\xd8\xff fake jpeg bytes"


class FakeClient:
    """Stands in for GeminiClient: returns a fixed answer, or raises like a timeout or a 429."""

    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.calls = answer, error, 0

    def read(self, image, mime_type):
        self.calls += 1
        if self.error:
            raise self.error
        return self.answer


def good_answer(**changes):
    data = {"amount": 23.45, "date": date.today().isoformat(), "merchant": "Mercadona", "category": "food"}
    data.update(changes)
    return json.dumps(data)


def test_AC_7_without_a_model_key_the_form_is_empty_with_a_note_and_nothing_is_saved(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    sign_in(client)
    response = client.post("/api/receipts/read", files={"photo": ("ticket.jpg", PHOTO, "image/jpeg")})
    assert response.status_code == 200
    assert response.json() == {"suggestion": {}, "note": "Could not read the receipt, type it in"}
    assert count("expenses") == 0


def test_AC_7_reading_a_receipt_needs_a_session(client):
    response = client.post("/api/receipts/read", files={"photo": ("ticket.jpg", PHOTO, "image/jpeg")})
    assert response.status_code == 401


def test_AC_20_a_good_answer_fills_the_four_fields():
    result = receipt.read_receipt(PHOTO, "image/jpeg", client=FakeClient(good_answer()))
    assert result == {"suggestion": {"amount_cents": 2345, "date": date.today().isoformat(),
                                     "merchant": "Mercadona", "category": "food"}, "note": None}


def test_AC_20_an_answer_that_is_not_json_fills_nothing():
    result = receipt.read_receipt(PHOTO, "image/jpeg", client=FakeClient("Sure! The total is 23,45 €"))
    assert result == {"suggestion": {}, "note": "Could not read the receipt, type it in"}
    assert receipt.validate_suggestion("[1, 2]") == {}


def test_AC_20_a_bad_or_future_date_is_left_empty_and_the_rest_is_filled():
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    for bad_date in (tomorrow, "31/02/2026", None):
        suggestion = receipt.read_receipt(PHOTO, "image/jpeg", client=FakeClient(good_answer(date=bad_date)))["suggestion"]
        assert "date" not in suggestion
        assert suggestion["amount_cents"] == 2345 and suggestion["merchant"] == "Mercadona"


def test_AC_20_bad_amounts_and_merchants_are_dropped():
    for bad in (0, -3, "abc", None, "NaN"):
        assert "amount_cents" not in receipt.validate_suggestion(good_answer(amount=bad))
    assert receipt.validate_suggestion(good_answer(amount="12.5"))["amount_cents"] == 1250
    assert "merchant" not in receipt.validate_suggestion(good_answer(merchant="  "))


def test_AC_21_an_unknown_category_becomes_other():
    suggestion = receipt.read_receipt(PHOTO, "image/jpeg", client=FakeClient(good_answer(category="groceries")))["suggestion"]
    assert suggestion["category"] == "other"
    assert "category" not in receipt.validate_suggestion(good_answer(category=None))


@pytest.mark.parametrize("error", [httpx.ReadTimeout("8 s passed"), httpx.HTTPStatusError(
    "429", request=httpx.Request("POST", "https://x"), response=httpx.Response(429))])
def test_timeout_or_rate_limit_falls_back_to_manual_entry(error):
    result = receipt.read_receipt(PHOTO, "image/jpeg", client=FakeClient(error=error))
    assert result == {"suggestion": {}, "note": "Could not read the receipt, type it in"}


def test_only_photos_under_5_mb_are_sent():
    fake = FakeClient(good_answer())
    with pytest.raises(Exception, match="JPEG, PNG or WebP"):
        receipt.read_receipt(PHOTO, "application/pdf", client=fake)
    with pytest.raises(Exception, match="5 MB"):
        receipt.read_receipt(b"x" * (receipt.MAX_BYTES + 1), "image/png", client=fake)
    assert fake.calls == 0


def test_the_gemini_client_sends_the_image_and_reads_the_text_part(monkeypatch):
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["key"] = request.headers["x-goog-api-key"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": good_answer()}]}}]})

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("MODEL_NAME", "gemini-test")
    gemini = receipt.default_client()
    gemini.transport = httpx.MockTransport(handler)
    result = receipt.read_receipt(PHOTO, "image/jpeg", client=gemini)
    assert result["suggestion"]["amount_cents"] == 2345
    assert seen["url"].endswith("/models/gemini-test:generateContent") and seen["key"] == "test-key"
    assert seen["body"]["contents"][0]["parts"][0]["inline_data"]["mime_type"] == "image/jpeg"


def test_a_429_from_gemini_becomes_the_fallback():
    gemini = receipt.GeminiClient("k", "m", transport=httpx.MockTransport(lambda r: httpx.Response(429)))
    assert receipt.read_receipt(PHOTO, "image/png", client=gemini)["note"] == "Could not read the receipt, type it in"
