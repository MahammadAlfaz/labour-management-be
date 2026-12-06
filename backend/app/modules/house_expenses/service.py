from decimal import Decimal

from fastapi import UploadFile

from app.core.audit import record_audit_log
from app.core.errors import ConflictError, NotFoundError
from app.core.image_processing import process_image
from app.core.money import zero
from app.core.photo_upload import handle_photo_upload
from app.core.supabase_storage import delete_image, upload_image
from app.modules.house_expenses.repository import HouseExpenseCategoryRepository, HouseExpenseRepository
from app.modules.house_expenses.schemas import (
    HouseExpenseCreate,
    HouseExpenseOut,
    HouseExpenseSource,
    HouseExpenseStatus,
    HouseExpenseSummary,
    HouseExpenseUpdate,
)
from app.modules.sites.repository import SiteRepository

PHOTO_FOLDER = "house_expenses"
LINKED_SITE_NAME = "house"


class HouseExpenseService:
    def __init__(
        self,
        repo: HouseExpenseRepository | None = None,
        site_repo: SiteRepository | None = None,
        category_repo: HouseExpenseCategoryRepository | None = None,
    ):
        self._repo = repo or HouseExpenseRepository()
        self._site_repo = site_repo or SiteRepository()
        self._category_repo = category_repo or HouseExpenseCategoryRepository()

    async def create(self, payload: HouseExpenseCreate, admin_id: str) -> HouseExpenseOut:
        """Manual entry: the admin typed this in themselves, so it's trusted
        immediately -- no approval step, unlike an automated import."""
        expense = await self._repo.create(payload, status="approved", source="manual", admin_id=admin_id)
        await record_audit_log(
            entity_type="house_expense",
            entity_id=expense.id,
            action="create",
            admin_id=admin_id,
            after=expense.model_dump(mode="json"),
        )
        return expense

    async def create_category(self, name: str, admin_id: str) -> str:
        """Creates a named category outright, with zero expenses in it --
        otherwise a category only exists implicitly once an expense uses
        it, so naming one and tapping Add appeared to do nothing until an
        actual expense was also entered."""
        trimmed = name.strip()
        if not trimmed:
            raise ConflictError("Enter a category name")

        existing = await self._category_repo.get_by_name(trimmed)
        if existing is not None:
            return existing

        created = await self._category_repo.create(trimmed, admin_id)
        await record_audit_log(
            entity_type="house_expense_category", entity_id=created, action="create", admin_id=admin_id
        )
        return created

    async def list_categories(self) -> list[str]:
        """Explicitly-created custom categories only -- preset categories
        live in the frontend, and categories implied by existing expense
        records are derived there from the expense list itself."""
        return await self._category_repo.list()

    async def create_from_import(
        self,
        payload: HouseExpenseCreate,
        *,
        source: HouseExpenseSource = "whatsapp_import",
        photo_bytes: bytes | None = None,
        admin_id: str,
    ) -> HouseExpenseOut | None:
        """An entry read from a source the admin hasn't verified themselves
        (a WhatsApp bill photo, or an existing Sites record being migrated
        in) -- always starts pending so a misread/miscategorized entry can't
        silently count toward totals.

        Returns None when this is an exact duplicate of an already-pending
        or already-approved entry (same transaction ID -- re-sharing or
        forwarding the same payment screenshot always shows the same ID),
        so nothing new gets created. A softer match on amount+vendor+date
        alone isn't conclusive enough to block on, so that case still
        creates the entry, just flagged in the note for review.
        """
        if payload.transaction_id:
            existing = await self._repo.find_by_transaction_id(payload.transaction_id)
            if existing is not None:
                return None

        duplicate = await self._repo.find_possible_duplicate(
            amount=payload.amount, vendor=payload.vendor, expense_date=payload.expense_date
        )
        if duplicate is not None:
            flag = f"Possible duplicate of an entry from {duplicate.expense_date} -- please check before approving."
            combined_note = f"{flag} {payload.note}" if payload.note else flag
            payload = payload.model_copy(update={"note": combined_note[:300]})

        expense = await self._repo.create(payload, status="pending", source=source, admin_id=admin_id)

        if photo_bytes is not None:
            processed = process_image(photo_bytes)
            result = await upload_image(
                folder=f"{PHOTO_FOLDER}/{expense.id}", content=processed, content_type="image/jpeg"
            )
            expense = await self._repo.set_photo(expense.id, path=result["path"], url=result["url"])

        await record_audit_log(
            entity_type="house_expense",
            entity_id=expense.id,
            action="import",
            admin_id=admin_id,
            after=expense.model_dump(mode="json"),
        )
        return expense

    async def get(self, expense_id: str) -> HouseExpenseOut:
        expense = await self._repo.get_by_id(expense_id)
        if expense is None:
            raise NotFoundError("House expense not found")
        return expense

    async def list(self, status: HouseExpenseStatus | None = None) -> list[HouseExpenseOut]:
        return await self._repo.list(status)

    async def update(
        self, expense_id: str, payload: HouseExpenseUpdate, admin_id: str
    ) -> HouseExpenseOut:
        """Correct a pending or approved entry's fields -- useful for an
        imported entry whose category/amount/vendor I couldn't read with
        full confidence, or for fixing a typo after approval instead of
        removing and re-entering the whole thing. A rejected entry was
        explicitly dismissed as wrong, so it isn't editable -- add a fresh
        entry instead."""
        before = await self.get(expense_id)
        if before.status == "rejected":
            raise ConflictError("A rejected expense can't be edited -- add a new entry instead")

        updated = await self._repo.update(
            expense_id,
            category=payload.category if payload.category is not None else before.category,
            amount=payload.amount if payload.amount is not None else before.amount,
            expense_date=payload.expense_date if payload.expense_date is not None else before.expense_date,
            note=payload.note if payload.note is not None else before.note,
            vendor=payload.vendor if payload.vendor is not None else before.vendor,
        )
        assert updated is not None  # `before` was already fetched successfully above

        await record_audit_log(
            entity_type="house_expense",
            entity_id=expense_id,
            action="update",
            admin_id=admin_id,
            before=before.model_dump(mode="json"),
            after=updated.model_dump(mode="json"),
        )
        return updated

    async def _set_status(
        self, expense_id: str, status: HouseExpenseStatus, admin_id: str, before: HouseExpenseOut
    ) -> HouseExpenseOut:
        updated = await self._repo.set_status(expense_id, status, admin_id)
        assert updated is not None  # `before` was already fetched successfully above

        await record_audit_log(
            entity_type="house_expense",
            entity_id=expense_id,
            action=status,
            admin_id=admin_id,
            before=before.model_dump(mode="json"),
            after=updated.model_dump(mode="json"),
        )
        return updated

    async def approve(self, expense_id: str, admin_id: str) -> HouseExpenseOut:
        before = await self.get(expense_id)
        if before.status != "pending":
            raise ConflictError(f"Only pending expenses can be approved (this one is {before.status})")
        return await self._set_status(expense_id, "approved", admin_id, before)

    async def reject(self, expense_id: str, admin_id: str) -> HouseExpenseOut:
        """Rejects a pending entry, or undoes an approved one after the fact
        (a mistaken approval, a duplicate, a wrong amount noticed later).
        Either way this only flips the status -- the record itself is never
        deleted, so the audit trail and history stay intact."""
        before = await self.get(expense_id)
        if before.status == "rejected":
            raise ConflictError("Expense is already rejected")
        return await self._set_status(expense_id, "rejected", admin_id, before)

    async def upload_photo(self, expense_id: str, file: UploadFile, admin_id: str) -> HouseExpenseOut:
        await self.get(expense_id)  # raises NotFoundError if missing
        existing_path = await self._repo.get_photo_path(expense_id)

        result = await handle_photo_upload(
            file=file, folder=f"{PHOTO_FOLDER}/{expense_id}", existing_photo_path=existing_path
        )

        updated = await self._repo.set_photo(expense_id, path=result["path"], url=result["url"])
        assert updated is not None
        await record_audit_log(
            entity_type="house_expense",
            entity_id=expense_id,
            action="photo_upload",
            admin_id=admin_id,
            after={"photo_url": result["url"]},
        )
        return updated

    async def remove_photo(self, expense_id: str, admin_id: str) -> HouseExpenseOut:
        await self.get(expense_id)
        existing_path = await self._repo.get_photo_path(expense_id)
        if existing_path:
            await delete_image(existing_path)

        updated = await self._repo.set_photo(expense_id, path=None, url=None)
        assert updated is not None
        await record_audit_log(
            entity_type="house_expense",
            entity_id=expense_id,
            action="photo_remove",
            admin_id=admin_id,
        )
        return updated

    async def summary(self) -> HouseExpenseSummary:
        total_approved, total_pending, by_category, pending_count = await self._repo.summary()
        site_labour_cost, site_travel_cost = await self._linked_site_labour_and_travel()

        return HouseExpenseSummary(
            total_approved=total_approved,
            total_pending=total_pending,
            by_category=by_category,
            pending_count=pending_count,
            site_labour_cost=site_labour_cost,
            site_travel_cost=site_travel_cost,
            grand_total=total_approved + site_labour_cost + site_travel_cost,
        )

    async def _linked_site_labour_and_travel(self) -> tuple[Decimal, Decimal]:
        """Attendance for the house keeps being marked on the Sites "House"
        site -- that's accurate and already works, so rather than copying it
        in once, pull its labour/travel cost live every time. Site expenses
        (materials etc.) for that same site are a separate, already-migrated
        concern and are never part of this -- only labour and travel."""
        sites = await self._site_repo.list(status=None)
        house_site = next((s for s in sites if s.name.strip().lower() == LINKED_SITE_NAME), None)
        if house_site is None:
            return zero(), zero()

        labour, travel, _receipts, _site_expenses = await self._site_repo.financial_totals(house_site.id)
        return labour, travel
