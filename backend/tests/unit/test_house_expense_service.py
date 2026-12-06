from datetime import date
from decimal import Decimal

import pytest

from app.core.errors import ConflictError, NotFoundError
from app.modules.attendance.repository import WorkRecordRepository
from app.modules.attendance.schemas import AttendanceStatus, WorkRecordAssign, WorkRecordUpdate
from app.modules.attendance.service import AttendanceService
from app.modules.expenses.repository import ExpenseRepository
from app.modules.expenses.schemas import ExpenseCreate
from app.modules.expenses.service import ExpenseService
from app.modules.house_expenses.repository import HouseExpenseRepository
from app.modules.house_expenses.schemas import HouseExpenseCreate, HouseExpenseUpdate
from app.modules.house_expenses.service import HouseExpenseService
from app.modules.labourers.repository import LabourerRepository
from app.modules.labourers.schemas import LabourerCreate
from app.modules.labourers.service import LabourerService
from app.modules.sites.repository import SiteRepository
from app.modules.sites.schemas import SiteCreate
from app.modules.sites.service import SiteService
from app.modules.wages.repository import WageRepository
from app.modules.wages.schemas import WageCreate
from app.modules.wages.service import WageService

UNKNOWN_ID = "507f1f77bcf86cd799439011"


@pytest.fixture
def service(mongo_db):
    return HouseExpenseService(HouseExpenseRepository(), SiteRepository())


@pytest.fixture
def attendance_service(mongo_db):
    return AttendanceService(
        WorkRecordRepository(),
        LabourerRepository(),
        SiteRepository(),
        WageService(WageRepository(), LabourerRepository()),
    )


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


async def test_update_can_correct_an_already_approved_expense(service):
    expense = await service.create(_payload(amount=Decimal("1000")), "admin-1")

    updated = await service.update(
        expense.id, HouseExpenseUpdate(amount=Decimal("1200"), vendor="Corrected Vendor"), "admin-2"
    )

    assert updated.status == "approved"  # editing doesn't change approval status
    assert updated.amount == 1200
    assert updated.vendor == "Corrected Vendor"


async def test_update_a_rejected_expense_raises_conflict(service):
    imported = await service._repo.create(
        _payload(), status="pending", source="whatsapp_import", admin_id="admin-1"
    )
    await service.reject(imported.id, "admin-1")

    with pytest.raises(ConflictError):
        await service.update(imported.id, HouseExpenseUpdate(amount=Decimal("1")), "admin-2")


async def test_update_unknown_expense_raises_not_found(service):
    with pytest.raises(NotFoundError):
        await service.update(UNKNOWN_ID, HouseExpenseUpdate(amount=Decimal("1")), "admin-1")


async def test_summary_has_zero_site_cost_when_no_house_site_exists(service):
    await service.create(_payload(amount=Decimal("1000")), "admin-1")

    summary = await service.summary()

    assert summary.site_labour_cost == 0
    assert summary.site_travel_cost == 0
    assert summary.grand_total == summary.total_approved == 1000


async def test_summary_pulls_in_labour_and_travel_cost_from_the_house_site(
    service, attendance_service
):
    site = await SiteService(SiteRepository()).create(SiteCreate(name="House", location="Home"), "admin-1")
    labourer = await LabourerService(LabourerRepository()).create(LabourerCreate(name="Mason"), "admin-1")
    await WageService(WageRepository(), LabourerRepository()).add_wage(
        labourer.id, WageCreate(daily_wage="800", effective_from=date(2026, 1, 1)), "admin-1"
    )
    assigned = await attendance_service.assign(
        WorkRecordAssign(labourer_id=labourer.id, site_id=site.id, work_date=date(2026, 2, 1)), "admin-1"
    )
    record = await attendance_service.update(
        assigned.id, WorkRecordUpdate(status=AttendanceStatus.FULL_DAY), "admin-1"
    )
    await ExpenseService(ExpenseRepository(), WorkRecordRepository()).add(
        record.id, ExpenseCreate(category="PETROL", amount="50"), "admin-1"
    )

    await service.create(_payload(category="Structural material", amount=Decimal("2000")), "admin-1")

    summary = await service.summary()

    assert summary.site_labour_cost == 800
    assert summary.site_travel_cost == 50
    assert summary.total_approved == 2000
    assert summary.grand_total == 2850  # 2000 (ledger) + 800 (labour) + 50 (travel)


async def test_summary_site_match_is_case_insensitive_and_exact(service, attendance_service):
    # "Warehouse" contains "house" as a substring but must not match; "HOUSE"
    # (different case) must still match exactly.
    warehouse = await SiteService(SiteRepository()).create(SiteCreate(name="Warehouse", location="Y"), "admin-1")
    house = await SiteService(SiteRepository()).create(SiteCreate(name="HOUSE", location="Home"), "admin-1")
    labourer_service = LabourerService(LabourerRepository())
    wage_service = WageService(WageRepository(), LabourerRepository())

    for site_id in (warehouse.id, house.id):
        labourer = await labourer_service.create(LabourerCreate(name=f"Mason {site_id}"), "admin-1")
        await wage_service.add_wage(
            labourer.id, WageCreate(daily_wage="500", effective_from=date(2026, 1, 1)), "admin-1"
        )
        assigned = await attendance_service.assign(
            WorkRecordAssign(labourer_id=labourer.id, site_id=site_id, work_date=date(2026, 2, 1)), "admin-1"
        )
        await attendance_service.update(assigned.id, WorkRecordUpdate(status=AttendanceStatus.FULL_DAY), "admin-1")

    summary = await service.summary()

    assert summary.site_labour_cost == 500
    assert summary.site_travel_cost == 0


async def test_create_from_import_skips_an_exact_transaction_id_duplicate(service):
    first = await service.create_from_import(
        _payload(vendor="Sadananda G", transaction_id="UPI123456"), admin_id="admin-1"
    )
    assert first is not None

    second = await service.create_from_import(
        _payload(vendor="Sadananda G", transaction_id="UPI123456"), admin_id="admin-1"
    )

    assert second is None
    pending = await service.list(status="pending")
    assert len(pending) == 1  # only the first one was actually created


async def test_create_from_import_allows_a_different_transaction_id(service):
    await service.create_from_import(
        _payload(vendor="Sadananda G", transaction_id="UPI111"), admin_id="admin-1"
    )
    second = await service.create_from_import(
        _payload(vendor="Sadananda G", transaction_id="UPI222"), admin_id="admin-1"
    )

    assert second is not None
    pending = await service.list(status="pending")
    assert len(pending) == 2


async def test_create_from_import_does_not_match_a_rejected_entrys_transaction_id(service):
    first = await service.create_from_import(
        _payload(vendor="Sadananda G", transaction_id="UPI999"), admin_id="admin-1"
    )
    await service.reject(first.id, "admin-1")

    second = await service.create_from_import(
        _payload(vendor="Sadananda G", transaction_id="UPI999"), admin_id="admin-1"
    )

    assert second is not None  # the rejected one doesn't count as "already there"


async def test_create_from_import_flags_a_same_amount_vendor_date_match_without_blocking(service):
    await service.create_from_import(
        _payload(vendor="Local Store", amount=Decimal("500"), expense_date=date(2026, 3, 1)),
        admin_id="admin-1",
    )

    flagged = await service.create_from_import(
        _payload(vendor="Local Store", amount=Decimal("500"), expense_date=date(2026, 3, 1), note="Tiles"),
        admin_id="admin-1",
    )

    assert flagged is not None
    assert "Possible duplicate" in flagged.note
    assert "Tiles" in flagged.note  # the original note is preserved alongside the flag
    pending = await service.list(status="pending")
    assert len(pending) == 2  # both still exist -- it's a flag, not a block


async def test_create_from_import_does_not_flag_without_a_vendor(service):
    await service.create_from_import(
        _payload(vendor=None, amount=Decimal("500"), expense_date=date(2026, 3, 1)), admin_id="admin-1"
    )

    second = await service.create_from_import(
        _payload(vendor=None, amount=Decimal("500"), expense_date=date(2026, 3, 1)), admin_id="admin-1"
    )

    assert second is not None
    assert second.note == "Cement bags"  # unflagged -- no vendor means no reliable match


async def test_create_category_saves_it_with_zero_expenses(service):
    name = await service.create_category("Permits & fees", "admin-1")

    assert name == "Permits & fees"
    assert await service.list_categories() == ["Permits & fees"]


async def test_create_category_is_idempotent_case_insensitively(service):
    await service.create_category("Permits & fees", "admin-1")

    again = await service.create_category("permits & FEES", "admin-2")

    assert again == "Permits & fees"  # returns the original spelling, not a second row
    assert await service.list_categories() == ["Permits & fees"]


async def test_create_category_rejects_a_blank_name(service):
    with pytest.raises(ConflictError):
        await service.create_category("   ", "admin-1")


async def test_create_category_trims_whitespace(service):
    name = await service.create_category("  Scaffolding  ", "admin-1")

    assert name == "Scaffolding"
