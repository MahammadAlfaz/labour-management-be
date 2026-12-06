import json
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel

from app.core.gemini_client import GeminiError, generate_content_from_image

HOUSE_EXPENSE_CATEGORIES = (
    "Structural material",
    "Electrical & plumbing",
    "Finishing",
    "Labour & transport",
)

FAILED_EXTRACTION_AMOUNT = Decimal("0.01")
FAILED_EXTRACTION_NOTE_PREFIX = "AUTOMATIC EXTRACTION FAILED -- please correct the amount"


class BillExtraction(BaseModel):
    amount: Decimal
    vendor: str | None
    expense_date: date | None
    category: str
    note: str | None
    confidence: Literal["high", "low"]
    transaction_id: str | None = None


def _build_prompt() -> str:
    categories = ", ".join(f'"{c}"' for c in HOUSE_EXPENSE_CATEGORIES)
    return f"""\
You are reading a photo shared from a payment app (UPI/GPay/PhonePe \
confirmation screen) or a purchase receipt/bill for house construction \
expenses. Today's date is {date.today().isoformat()}.

Return ONLY a single JSON object (no prose, no markdown fences):
{{"amount": <number or null>, "vendor": "<recipient/shop name or null>", \
"date": "<YYYY-MM-DD or null>", "category": "<one of {categories}, or \
\\"Other\\" if none fit>", "note": "<short description, e.g. items \
purchased, or null>", "confidence": "high" or "low", "transaction_id": \
"<UPI transaction ID / Google transaction ID / bank reference number \
shown on the screen, exactly as written, or null if none is visible>"}}

Rules:
- "amount" is the payment/bill total. If multiple amounts appear (e.g. a \
line-itemized receipt), use the grand total.
- "date" must be an absolute date. If the image shows no date, use null \
-- never guess a date from context.
- Pick "category" from the construction-cost context: payments to a named \
person for labour or a transport/auto charge are "Labour & transport"; \
cement, sand, bricks, steel, aggregate are "Structural material"; pipes, \
wiring, fixtures are "Electrical & plumbing"; tiles, paint, doors, windows \
are "Finishing". Use "Other" only when truly none of these fit.
- "transaction_id" matters for catching an accidental duplicate share of \
the same payment -- copy it exactly as shown, don't invent or guess one.
- If the amount is illegible or the image isn't a bill/payment at all, set \
"amount" to null and "confidence" to "low" rather than guessing a number.
"""


def _strip_code_fence(text: str) -> str:
    cleaned = text.strip()
    if not cleaned.startswith("```"):
        return cleaned
    lines = cleaned.split("\n")[1:]
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _fallback_extraction(note: str) -> BillExtraction:
    """A share must never be silently dropped, even when the model's
    response is unusable -- the photo still gets attached and the entry
    still lands pending, just needing the amount corrected by hand."""
    return BillExtraction(
        amount=FAILED_EXTRACTION_AMOUNT,
        vendor=None,
        expense_date=None,
        category="Other",
        note=note,
        confidence="low",
    )


def _parse_response(text: str) -> BillExtraction:
    cleaned = _strip_code_fence(text)
    try:
        data = json.loads(cleaned)
        if not isinstance(data, dict):
            raise ValueError("response was not a JSON object")
    except (json.JSONDecodeError, ValueError):
        return _fallback_extraction(f"{FAILED_EXTRACTION_NOTE_PREFIX} (could not read the AI response).")

    try:
        amount = Decimal(str(data["amount"])) if data.get("amount") is not None else None
        if amount is not None and amount <= 0:
            amount = None
    except (InvalidOperation, TypeError, ValueError):
        amount = None

    expense_date: date | None = None
    raw_date = data.get("date")
    if raw_date:
        try:
            expense_date = date.fromisoformat(str(raw_date))
        except ValueError:
            expense_date = None

    category = str(data.get("category") or "Other")
    note = data.get("note")
    note = str(note)[:300] if note else None
    confidence: Literal["high", "low"] = "low" if str(data.get("confidence", "low")).lower() == "low" else "high"
    transaction_id = str(data.get("transaction_id"))[:100] if data.get("transaction_id") else None

    if amount is None:
        return BillExtraction(
            amount=FAILED_EXTRACTION_AMOUNT,
            vendor=str(data.get("vendor"))[:120] if data.get("vendor") else None,
            expense_date=expense_date,
            category=category,
            note=f"{FAILED_EXTRACTION_NOTE_PREFIX}. {note}" if note else FAILED_EXTRACTION_NOTE_PREFIX,
            confidence="low",
            transaction_id=transaction_id,
        )

    return BillExtraction(
        amount=amount,
        vendor=str(data.get("vendor"))[:120] if data.get("vendor") else None,
        expense_date=expense_date,
        category=category,
        note=note,
        confidence=confidence,
        transaction_id=transaction_id,
    )


async def extract_bill_from_image(*, image_bytes: bytes, mime_type: str) -> BillExtraction:
    try:
        text = await generate_content_from_image(
            image_bytes=image_bytes, mime_type=mime_type, prompt=_build_prompt()
        )
    except GeminiError:
        return _fallback_extraction(f"{FAILED_EXTRACTION_NOTE_PREFIX} (the AI extraction service failed).")
    return _parse_response(text)
