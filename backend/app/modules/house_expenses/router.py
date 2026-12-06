from datetime import date

from fastapi import APIRouter, Cookie, Depends, File, Query, UploadFile
from fastapi.responses import RedirectResponse

from app.config import get_settings
from app.core.deps import get_current_admin
from app.core.errors import ConflictError
from app.core.photo_upload import ALLOWED_CONTENT_TYPES, MAX_UPLOAD_BYTES
from app.core.security import TokenError, create_access_token, decode_token
from app.modules.admins.repository import AdminRepository
from app.modules.admins.schemas import AdminOut
from app.modules.auth.router import _set_auth_cookies
from app.modules.house_expenses.extraction import extract_bill_from_image
from app.modules.house_expenses.schemas import (
    HouseExpenseCategoryCreate,
    HouseExpenseCreate,
    HouseExpenseOut,
    HouseExpenseStatus,
    HouseExpenseSummary,
    HouseExpenseUpdate,
)
from app.modules.house_expenses.service import HouseExpenseService

router = APIRouter(prefix="/house-expenses", tags=["house-expenses"])


async def _resolve_admin_for_share(
    access_token: str | None, refresh_token: str | None
) -> tuple[AdminOut, str | None] | None:
    """Mirrors get_current_admin, with an inline refresh fallback.

    A share-sheet POST is a raw top-level browser navigation with no JS
    driving it, so the client-side 401-refresh-and-retry dance in
    apiClient.ts never gets a chance to run here. This does the same
    refresh POST /auth/refresh performs, inline, so a share still works
    even if the short-lived access token has already expired. Returns
    (admin, refreshed_access_token) -- the second value is only set when a
    refresh actually happened, so the caller knows to persist new cookies.
    """
    admin_repo = AdminRepository()

    if access_token:
        try:
            payload = decode_token(access_token, expected_type="access")
            admin = await admin_repo.get_by_id(payload["sub"])
            if admin is not None and admin.is_active:
                return admin, None
        except TokenError:
            pass

    if refresh_token:
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
        except TokenError:
            return None
        admin = await admin_repo.get_by_id(payload["sub"])
        if admin is None or not admin.is_active:
            return None
        new_access_token = create_access_token(admin.id, admin.email)
        return admin, new_access_token

    return None


@router.get("/summary", response_model=HouseExpenseSummary)
async def get_summary(_current_admin: AdminOut = Depends(get_current_admin)) -> HouseExpenseSummary:
    return await HouseExpenseService().summary()


@router.get("/categories", response_model=list[str])
async def list_categories(_current_admin: AdminOut = Depends(get_current_admin)) -> list[str]:
    return await HouseExpenseService().list_categories()


@router.post("/categories", response_model=str, status_code=201)
async def create_category(
    payload: HouseExpenseCategoryCreate, current_admin: AdminOut = Depends(get_current_admin)
) -> str:
    """Creates the category outright (even with zero expenses in it yet),
    so naming one and tapping Add is itself a saved action."""
    return await HouseExpenseService().create_category(payload.name, current_admin.id)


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
    expense = await HouseExpenseService().create_from_import(payload, admin_id=current_admin.id)
    if expense is None:
        raise ConflictError("An entry with this transaction ID already exists")
    return expense


@router.post("/share-target")
async def share_target(
    photo: UploadFile = File(...),
    access_token: str | None = Cookie(default=None),
    refresh_token: str | None = Cookie(default=None),
) -> RedirectResponse:
    """The Web Share Target action: Android's share sheet POSTs a shared
    image here as a raw top-level navigation (no JS, no client-side auth
    retry), so this reads the Gemini-extracted amount/vendor/date/category
    straight off the photo and lands it pending for review. Always
    responds with a redirect back into the app rather than a JSON error,
    since the browser renders whatever this returns as the next page the
    person sees."""
    settings = get_settings()
    frontend_origin = settings.cors_origin_list[0] if settings.cors_origin_list else ""

    def redirect_to(path: str, *, refreshed_access_token: str | None = None) -> RedirectResponse:
        redirect = RedirectResponse(url=f"{frontend_origin}{path}", status_code=303)
        if refreshed_access_token:
            _set_auth_cookies(redirect, refreshed_access_token, refresh_token or "")
        return redirect

    resolved = await _resolve_admin_for_share(access_token, refresh_token)
    if resolved is None:
        return redirect_to("/")
    admin, refreshed_access_token = resolved

    if photo.content_type not in ALLOWED_CONTENT_TYPES:
        return redirect_to("/house-expenses?shared=0", refreshed_access_token=refreshed_access_token)

    raw_bytes = await photo.read()
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        return redirect_to("/house-expenses?shared=0", refreshed_access_token=refreshed_access_token)

    extraction = await extract_bill_from_image(image_bytes=raw_bytes, mime_type=photo.content_type)
    payload = HouseExpenseCreate(
        category=extraction.category,
        amount=extraction.amount,
        expense_date=extraction.expense_date or date.today(),
        note=extraction.note,
        vendor=extraction.vendor,
        transaction_id=extraction.transaction_id,
    )
    created = await HouseExpenseService().create_from_import(
        payload, source="shared_photo", photo_bytes=raw_bytes, admin_id=admin.id
    )
    if created is None:
        return redirect_to("/house-expenses?shared=duplicate", refreshed_access_token=refreshed_access_token)
    return redirect_to("/house-expenses?shared=1", refreshed_access_token=refreshed_access_token)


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
