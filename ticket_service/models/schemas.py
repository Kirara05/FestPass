from pydantic import BaseModel, Field, ConfigDict, EmailStr
from datetime import datetime


class TicketCategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    description: str | None = None
    price: int = Field(..., gt=0)
    total_quota: int = Field(..., ge=0)
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "VIP",
                "description": "билеты с подарками от организаторов",
                "price": 10000,
                "total_quota": 100,
            }
        }
    )


class TicketCategoryUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=50)
    description: str | None = None
    price: int | None = Field(None, gt=0)
    total_quota: int | None = Field(None, ge=0)
    available_quota: int | None = Field(None, ge=0)


class TicketCategoryRead(BaseModel):
    id: int
    name: str = Field(..., min_length=1, max_length=50)
    description: str | None = None
    price: int = Field(..., gt=0)
    total_quota: int = Field(..., ge=0)
    available_quota: int = Field(..., ge=0)
    model_config = ConfigDict(from_attributes=True)


class TicketPurchaseRequest(BaseModel):
    category_id: int
    owner_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(..., min_length=9, max_length=20)
    payment_system: str = Field(default="СБП")
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "category_id": 1,
                "owner_name": "Иван Васильев",
                "email": "ivan@gmail.com",
                "phone": "8 917 123 45 67",
                "payment_system": "СБП",
            }
        }
    )


class TicketUpgradeRequest(BaseModel):
    new_category_name: str = Field(default="VIP")
    payment_system: str = Field(default="СБП", max_length=50)


class TicketRead(BaseModel):
    id: int
    category_id: int
    category_name: str | None = None
    owner_name: str = Field(max_length=100)
    email: str = Field(max_length=100)
    phone: str = Field(max_length=20)
    price_paid: int
    status: str = Field(default="ACTIVE")
    is_used: bool = False
    created_at: datetime
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)
