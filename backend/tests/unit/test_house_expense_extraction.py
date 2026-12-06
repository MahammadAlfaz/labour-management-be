from datetime import date
from decimal import Decimal

import pytest

from app.core.gemini_client import GeminiError
from app.modules.house_expenses.extraction import (
    FAILED_EXTRACTION_AMOUNT,
    _parse_response,
    extract_bill_from_image,
)


def test_parses_a_clean_upi_screenshot():
    text = (
        '{"amount": 9500, "vendor": "Sadananda G", "date": "2026-12-05", '
        '"category": "Structural material", "note": "Cement", "confidence": "high", '
        '"transaction_id": "669442058899"}'
    )

    result = _parse_response(text)

    assert result.amount == Decimal("9500")
    assert result.vendor == "Sadananda G"
    assert result.expense_date == date(2026, 12, 5)
    assert result.category == "Structural material"
    assert result.transaction_id == "669442058899"


def test_missing_transaction_id_is_null():
    text = (
        '{"amount": 500, "vendor": "Shop", "date": null, "category": "Finishing", '
        '"note": null, "confidence": "high"}'
    )

    result = _parse_response(text)

    assert result.transaction_id is None
    assert result.confidence == "high"


def test_strips_markdown_code_fence():
    text = '```json\n{"amount": 100, "vendor": null, "date": null, "category": "Other", "note": null, "confidence": "low"}\n```'

    result = _parse_response(text)

    assert result.amount == Decimal("100")


def test_missing_date_is_null_not_guessed():
    text = '{"amount": 500, "vendor": "X", "date": null, "category": "Finishing", "note": null, "confidence": "high"}'

    result = _parse_response(text)

    assert result.expense_date is None


def test_malformed_date_is_null_not_raised():
    text = '{"amount": 500, "vendor": "X", "date": "not-a-date", "category": "Finishing", "note": null, "confidence": "high"}'

    result = _parse_response(text)

    assert result.expense_date is None


def test_null_amount_falls_back_to_placeholder_flagged_for_review():
    text = '{"amount": null, "vendor": null, "date": null, "category": "Other", "note": "blurry photo", "confidence": "low"}'

    result = _parse_response(text)

    assert result.amount == FAILED_EXTRACTION_AMOUNT
    assert result.confidence == "low"
    assert "AUTOMATIC EXTRACTION FAILED" in result.note


def test_zero_or_negative_amount_is_treated_as_unreadable():
    text = '{"amount": 0, "vendor": null, "date": null, "category": "Other", "note": null, "confidence": "high"}'

    result = _parse_response(text)

    assert result.amount == FAILED_EXTRACTION_AMOUNT


def test_non_json_response_falls_back_instead_of_raising():
    result = _parse_response("Sorry, I can't help with that.")

    assert result.amount == FAILED_EXTRACTION_AMOUNT
    assert result.confidence == "low"


def test_non_object_json_falls_back_instead_of_raising():
    result = _parse_response("[1, 2, 3]")

    assert result.amount == FAILED_EXTRACTION_AMOUNT


async def test_gemini_failure_falls_back_instead_of_dropping_the_share(monkeypatch):
    async def boom(**kwargs):
        raise GeminiError("service unavailable")

    monkeypatch.setattr("app.modules.house_expenses.extraction.generate_content_from_image", boom)

    result = await extract_bill_from_image(image_bytes=b"fake", mime_type="image/jpeg")

    assert result.amount == FAILED_EXTRACTION_AMOUNT
    assert result.confidence == "low"


async def test_extract_bill_from_image_delegates_to_parser(monkeypatch):
    async def fake_generate(**kwargs):
        return '{"amount": 250, "vendor": "Shop", "date": null, "category": "Finishing", "note": null, "confidence": "high"}'

    monkeypatch.setattr("app.modules.house_expenses.extraction.generate_content_from_image", fake_generate)

    result = await extract_bill_from_image(image_bytes=b"fake", mime_type="image/jpeg")

    assert result.amount == Decimal("250")
    assert result.vendor == "Shop"
