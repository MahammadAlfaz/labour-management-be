from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from bson import ObjectId
from bson.decimal128 import Decimal128

from app.core.money import from_decimal128, to_decimal128, zero
from app.db import get_database
from app.modules.house_expenses.schemas import (
    HouseExpenseCreate,
    HouseExpenseOut,
    HouseExpenseSource,
    HouseExpenseStatus,
)


def _date_or_none(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _to_out(doc: dict) -> HouseExpenseOut:
    return HouseExpenseOut(
        id=str(doc["_id"]),
        category=doc["category"],
        amount=from_decimal128(doc["amount"]),
        expense_date=_date_or_none(doc["expense_date"]),
        note=doc.get("note"),
        vendor=doc.get("vendor"),
        photo_url=doc.get("photo_url"),
        status=doc["status"],
        source=doc["source"],
        created_by=doc["created_by"],
        created_at=doc["created_at"],
        approved_by=doc.get("approved_by"),
        approved_at=doc.get("approved_at"),
        transaction_id=doc.get("transaction_id"),
    )


class HouseExpenseRepository:
    def __init__(self) -> None:
        self._collection = get_database().house_expenses

    async def create(
        self,
        data: HouseExpenseCreate,
        *,
        status: HouseExpenseStatus,
        source: HouseExpenseSource,
        admin_id: str,
    ) -> HouseExpenseOut:
        doc = {
            "category": data.category,
            "amount": to_decimal128(data.amount),
            "expense_date": data.expense_date.isoformat(),
            "note": data.note,
            "vendor": data.vendor,
            "transaction_id": data.transaction_id,
            "photo_url": None,
            "photo_path": None,
            "status": status,
            "source": source,
            "created_by": admin_id,
            "created_at": datetime.now(timezone.utc),
            "approved_by": None,
            "approved_at": None,
        }
        result = await self._collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return _to_out(doc)

    async def get_by_id(self, expense_id: str) -> HouseExpenseOut | None:
        if not ObjectId.is_valid(expense_id):
            return None
        doc = await self._collection.find_one({"_id": ObjectId(expense_id)})
        return _to_out(doc) if doc else None

    async def list(self, status: HouseExpenseStatus | None = None) -> list[HouseExpenseOut]:
        query: dict = {}
        if status is not None:
            query["status"] = status
        cursor = self._collection.find(query).sort("expense_date", -1)
        return [_to_out(doc) async for doc in cursor]

    async def update(
        self,
        expense_id: str,
        *,
        category: str,
        amount: Decimal,
        expense_date: date,
        note: str | None,
        vendor: str | None,
    ) -> HouseExpenseOut | None:
        if not ObjectId.is_valid(expense_id):
            return None
        await self._collection.update_one(
            {"_id": ObjectId(expense_id)},
            {
                "$set": {
                    "category": category,
                    "amount": to_decimal128(amount),
                    "expense_date": expense_date.isoformat(),
                    "note": note,
                    "vendor": vendor,
                }
            },
        )
        return await self.get_by_id(expense_id)

    async def set_status(
        self, expense_id: str, status: HouseExpenseStatus, admin_id: str
    ) -> HouseExpenseOut | None:
        if not ObjectId.is_valid(expense_id):
            return None
        await self._collection.update_one(
            {"_id": ObjectId(expense_id)},
            {
                "$set": {
                    "status": status,
                    "approved_by": admin_id,
                    "approved_at": datetime.now(timezone.utc),
                }
            },
        )
        return await self.get_by_id(expense_id)

    async def get_photo_path(self, expense_id: str) -> str | None:
        if not ObjectId.is_valid(expense_id):
            return None
        doc = await self._collection.find_one(
            {"_id": ObjectId(expense_id)}, projection={"photo_path": 1}
        )
        return doc.get("photo_path") if doc else None

    async def set_photo(
        self, expense_id: str, *, path: str | None, url: str | None
    ) -> HouseExpenseOut | None:
        await self._collection.update_one(
            {"_id": ObjectId(expense_id)},
            {"$set": {"photo_path": path, "photo_url": url}},
        )
        return await self.get_by_id(expense_id)

    async def find_by_transaction_id(self, transaction_id: str) -> HouseExpenseOut | None:
        """An existing pending/approved entry with this exact transaction
        ID -- re-sharing or forwarding the same payment screenshot always
        shows the same ID, so this catches an accidental re-import outright.
        A rejected entry doesn't count as "already there" since it was
        explicitly dismissed, not counted."""
        doc = await self._collection.find_one(
            {"transaction_id": transaction_id, "status": {"$in": ["pending", "approved"]}}
        )
        return _to_out(doc) if doc else None

    async def find_possible_duplicate(
        self, *, amount: Decimal, vendor: str | None, expense_date: date
    ) -> HouseExpenseOut | None:
        """A softer signal for receipts with no transaction ID: the same
        amount, vendor, and date already recorded. Not conclusive on its
        own (two genuine payments can coincide), so callers flag rather
        than block on this."""
        if not vendor:
            return None
        doc = await self._collection.find_one(
            {
                "amount": to_decimal128(amount),
                "vendor": vendor,
                "expense_date": expense_date.isoformat(),
                "status": {"$in": ["pending", "approved"]},
            }
        )
        return _to_out(doc) if doc else None

    async def summary(self) -> tuple[Decimal, Decimal, dict[str, Decimal], int]:
        """Ledger-only totals for this collection: (total_approved,
        total_pending, by_category, pending_count). Anything beyond this
        collection (e.g. a linked site's labour cost) is a service-layer
        concern, assembled into the public HouseExpenseSummary there."""
        by_category: dict[str, Decimal] = {}
        cursor = self._collection.aggregate(
            [
                {"$match": {"status": "approved"}},
                {"$group": {"_id": "$category", "total": {"$sum": "$amount"}}},
            ]
        )
        async for row in cursor:
            total = row["total"]
            by_category[row["_id"]] = (
                from_decimal128(total) if isinstance(total, Decimal128) else to_decimal128(total).to_decimal()
            )

        total_approved = sum(by_category.values(), start=zero())

        pending_result = await self._collection.aggregate(
            [
                {"$match": {"status": "pending"}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
            ]
        ).to_list(length=1)
        if pending_result:
            raw_total = pending_result[0]["total"]
            total_pending = (
                from_decimal128(raw_total)
                if isinstance(raw_total, Decimal128)
                else to_decimal128(raw_total).to_decimal()
            )
            pending_count = pending_result[0]["count"]
        else:
            total_pending = zero()
            pending_count = 0

        return total_approved, total_pending, by_category, pending_count


class HouseExpenseCategoryRepository:
    """Explicitly-created custom categories, so one can exist (and show up
    as its own tile) with zero expenses in it yet -- unlike a category that
    only exists implicitly because some expense record happens to use that
    string."""

    def __init__(self) -> None:
        self._collection = get_database().house_expense_categories

    async def list(self) -> list[str]:
        cursor = self._collection.find().sort("name", 1)
        return [doc["name"] async for doc in cursor]

    async def get_by_name(self, name: str) -> str | None:
        doc = await self._collection.find_one({"name_lower": name.strip().lower()})
        return doc["name"] if doc else None

    async def create(self, name: str, admin_id: str) -> str:
        doc = {
            "name": name,
            "name_lower": name.strip().lower(),
            "created_by": admin_id,
            "created_at": datetime.now(timezone.utc),
        }
        await self._collection.insert_one(doc)
        return name
