from datetime import date
from decimal import Decimal

import pytest

from app.core.errors import ConflictError, NotFoundError
from app.modules.house_expenses.repository import HouseExpenseRepository
from app.modules.house_expenses.schemas import HouseExpenseCreate, HouseExpenseUpdate
from app.modules.house_expenses.service import HouseExpenseService

UNKNOWN_ID = "507f1f77bcf86cd799439011"


@pytest.fixture
def service(mongo_db):
    return HouseExpenseService(HouseExpenseRepository())


def _payload(**overrides) -> HouseExpenseCreate:
    defaults = dict(
        category="Structural material",
        amount=Decimal("5000"),
        expense_date=date(2026, 3, 1),
        note="Cement bags",
        vendor="Local hardware store",
    )
    defaults.update(overrides)
    return HouseExpenseCreate(**defaults)


async def test_manual_create_is_approved_immediately(service):
    expense = await service.create(_payload(), "admin-1")

    assert expense.status == "approved"
    assert expense.source == "manual"
    assert expense.amount == 5000


async def test_list_filters_by_status(service):
    await service.create(_payload(category="Finishing"), "admin-1")
    imported = await service._repo.create(
        _payload(category="Electrical & plumbing"), status="pending", source="whatsapp_import", admin_id="admin-1"
    )

    approved_only = await service.list(status="approved")
    pending_only = await service.list(status="pending")

    assert {e.category for e in approved_only} == {"Finishing"}
    assert [e.id for e in pending_only] == [imported.id]


async def test_summary_only_counts_approved_in_totals_and_by_category(service):
    await service.create(_payload(category="Structural material", amount=Decimal("3000")), "admin-1")
    await service.create(_payload(category="Finishing", amount=Decimal("2000")), "admin-1")
    await service._repo.create(
        _payload(category="Labour & transport", amount=Decimal("1000")),
        status="pending",
        source="whatsapp_import",
        admin_id="admin-1",
    )

    summary = await service.summary()

    assert summary.total_approved == 5000
    assert summary.by_category == {"Structural material": 3000, "Finishing": 2000}
    assert summary.total_pending == 1000
    assert summary.pending_count == 1


async def test_approve_moves_a_pending_entry_into_totals(service):
    imported = await service._repo.create(
        _payload(amount=Decimal("750")), status="pending", source="whatsapp_import", admin_id="admin-1"
    )

    approved = await service.approve(imported.id, "admin-2")

    assert approved.status == "approved"
    assert approved.approved_by == "admin-2"
    assert approved.approved_at is not None

    summary = await service.summary()
    assert summary.total_approved == 750
    assert summary.total_pending == 0
    assert summary.pending_count == 0


async def test_reject_excludes_an_entry_from_both_totals(service):
    imported = await service._repo.create(
        _payload(amount=Decimal("400")), status="pending", source="whatsapp_import", admin_id="admin-1"
    )

    rejected = await service.reject(imported.id, "admin-2")

    assert rejected.status == "rejected"

    summary = await service.summary()
    assert summary.total_approved == 0
    assert summary.total_pending == 0
    assert summary.pending_count == 0


async def test_approving_an_already_approved_entry_raises_conflict(service):
    expense = await service.create(_payload(), "admin-1")

    with pytest.raises(ConflictError):
        await service.approve(expense.id, "admin-2")


async def test_approve_unknown_expense_raises_not_found(service):
    with pytest.raises(NotFoundError):
        await service.approve(UNKNOWN_ID, "admin-1")


async def test_reject_can_undo_an_already_approved_entry(service):
    expense = await service.create(_payload(amount=Decimal("1500")), "admin-1")

    removed = await service.reject(expense.id, "admin-2")

    assert removed.status == "rejected"
    summary = await service.summary()
    assert summary.total_approved == 0
    assert summary.by_category == {}


async def test_rejecting_an_already_rejected_entry_raises_conflict(service):
    imported = await service._repo.create(
        _payload(), status="pending", source="whatsapp_import", admin_id="admin-1"
    )
    await service.reject(imported.id, "admin-1")

    with pytest.raises(ConflictError):
        await service.reject(imported.id, "admin-2")


async def test_update_corrects_a_pending_entrys_fields(service):
    imported = await service._repo.create(
        _payload(category="Labour & transport", amount=Decimal("100"), vendor="Guessed Name"),
        status="pending",
        source="whatsapp_import",
        admin_id="admin-1",
    )

    updated = await service.update(
        imported.id,
        HouseExpenseUpdate(category="Structural material", amount=Decimal("9500"), vendor="Sadananda G"),
        "admin-2",
    )

    assert updated.category == "Structural material"
    assert updated.amount == 9500
    assert updated.vendor == "Sadananda G"
    assert updated.status == "pending"  # editing doesn't change approval status
    assert updated.note == "Cement bags"  # untouched fields are preserved


async def test_update_an_approved_expense_raises_conflict(service):
    expense = await service.create(_payload(), "admin-1")

    with pytest.raises(ConflictError):
        await service.update(expense.id, HouseExpenseUpdate(amount=Decimal("1")), "admin-2")


async def test_update_unknown_expense_raises_not_found(service):
    with pytest.raises(NotFoundError):
        await service.update(UNKNOWN_ID, HouseExpenseUpdate(amount=Decimal("1")), "admin-1")
