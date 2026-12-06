from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.deps import get_current_admin
from app.modules.admins.schemas import AdminOut
from app.modules.house_expenses.schemas import (
    HouseExpenseCreate,
    HouseExpenseOut,
    HouseExpenseStatus,
    HouseExpenseSummary,
    HouseExpenseUpdate,
)
from app.modules.house_expenses.service import HouseExpenseService

router = APIRouter(prefix="/house-expenses", tags=["house-expenses"])


@router.get("/summary", response_model=HouseExpenseSummary)
async def get_summary(_current_admin: AdminOut = Depends(get_current_admin)) -> HouseExpenseSummary:
    return await HouseExpenseService().summary()


@router.get("", response_model=list[HouseExpenseOut])
async def list_expenses(
    status: HouseExpenseStatus | None = Query(default=None),
    _current_admin: AdminOut = Depends(get_current_admin),
) -> list[HouseExpenseOut]:
    return await HouseExpenseService().list(status)


@router.post("", response_model=HouseExpenseOut, status_code=201)
async def create_expense(
    payload: HouseExpenseCreate,
    current_admin: AdminOut = Depends(get_current_admin),
) -> HouseExpenseOut:
    return await HouseExpenseService().create(payload, current_admin.id)


@router.post("/import", response_model=HouseExpenseOut, status_code=201)
async def import_expense(
    payload: HouseExpenseCreate,
    current_admin: AdminOut = Depends(get_current_admin),
) -> HouseExpenseOut:
    """Entries read from a source the admin hasn't verified themselves (e.g. a
    WhatsApp bill photo) -- always lands pending, never auto-approved."""
    return await HouseExpenseService().create_from_import(payload, admin_id=current_admin.id)


@router.patch("/{expense_id}", response_model=HouseExpenseOut)
async def update_expense(
    expense_id: str,
    payload: HouseExpenseUpdate,
    current_admin: AdminOut = Depends(get_current_admin),
) -> HouseExpenseOut:
    return await HouseExpenseService().update(expense_id, payload, current_admin.id)


@router.post("/{expense_id}/approve", response_model=HouseExpenseOut)
async def approve_expense(
    expense_id: str, current_admin: AdminOut = Depends(get_current_admin)
) -> HouseExpenseOut:
    return await HouseExpenseService().approve(expense_id, current_admin.id)


@router.post("/{expense_id}/reject", response_model=HouseExpenseOut)
async def reject_expense(
    expense_id: str, current_admin: AdminOut = Depends(get_current_admin)
) -> HouseExpenseOut:
    return await HouseExpenseService().reject(expense_id, current_admin.id)


@router.post("/{expense_id}/photo", response_model=HouseExpenseOut)
async def upload_expense_photo(
    expense_id: str,
    file: UploadFile = File(...),
    current_admin: AdminOut = Depends(get_current_admin),
) -> HouseExpenseOut:
    return await HouseExpenseService().upload_photo(expense_id, file, current_admin.id)


@router.delete("/{expense_id}/photo", response_model=HouseExpenseOut)
async def remove_expense_photo(
    expense_id: str, current_admin: AdminOut = Depends(get_current_admin)
) -> HouseExpenseOut:
    return await HouseExpenseService().remove_photo(expense_id, current_admin.id)
