from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

HouseExpenseStatus = Literal["pending", "approved", "rejected"]
HouseExpenseSource = Literal["manual", "whatsapp_import", "site_import", "shared_photo"]


class HouseExpenseCreate(BaseModel):
    # Free text, not an Enum -- the frontend offers preset categories plus a
    # custom option, and locking this to an Enum would reject that.
    category: str = Field(min_length=1, max_length=60)
    amount: Decimal = Field(gt=0)
    expense_date: date
    note: str | None = Field(default=None, max_length=300)
    vendor: str | None = Field(default=None, max_length=120)


class HouseExpenseUpdate(BaseModel):
    category: str | None = Field(default=None, min_length=1, max_length=60)
    amount: Decimal | None = Field(default=None, gt=0)
    expense_date: date | None = None
    note: str | None = Field(default=None, max_length=300)
    vendor: str | None = Field(default=None, max_length=120)


class HouseExpenseOut(BaseModel):
    id: str
    category: str
    amount: Decimal
    expense_date: date
    note: str | None
    vendor: str | None
    photo_url: str | None
    status: HouseExpenseStatus
    source: HouseExpenseSource
    created_by: str
    created_at: datetime
    approved_by: str | None = None
    approved_at: datetime | None = None


class HouseExpenseSummary(BaseModel):
    total_approved: Decimal
    total_pending: Decimal
    by_category: dict[str, Decimal]
    pending_count: int
