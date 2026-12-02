from sqlmodel import SQLModel, Field
from datetime import datetime, timezone


class TicketCategory(SQLModel, table=True):
    __tablename__ = "tickets_categories"
    id: int | None = Field(None, primary_key=True)
    name: str = Field(max_length=50, unique=True)
    description: str | None = None
    price: int = Field(gt=0)
    total_quota: int = Field(ge=0)
    available_quota: int = Field(ge=0)


class Ticket(SQLModel, table=True):
    __tablename__ = "tickets"
    id: int | None = Field(None, primary_key=True)
    category_id: int = Field(foreign_key="tickets_categories.id")
    owner_name: str = Field(max_length=100)
    email: str = Field(max_length=100)
    phone: str = Field(max_length=20)
    price_paid: int
    status: str = Field(default="ACTIVE")
    is_used: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = Field(default=None)


class PaymentTransaction(SQLModel, table=True):
    __tablename__ = "payment_transactions"
    id: int | None = Field(None, primary_key=True)
    ticket_id: int = Field(foreign_key="tickets.id")
    payment_system: str = Field(max_length=50)
    amount: int = Field(gt=0)
    payment_status: str = Field("PENDING")
    transaction_time: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
