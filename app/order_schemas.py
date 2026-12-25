from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

MAX_SQLITE_INTEGER = 2**63 - 1
MAX_QUANTITY = 100_000

Name = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=150
)]
Address = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=500
)]
Email = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=3, max_length=254,
    pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CartItem(InputModel):
    product_id: int = Field(strict=True, ge=1, le=MAX_SQLITE_INTEGER)
    quantity: int = Field(strict=True, ge=1, le=MAX_QUANTITY)


class CartRequest(InputModel):
    items: list[CartItem] = Field(min_length=1, max_length=100)


class Contact(InputModel):
    name: Name
    email: Email


class OrderCreate(CartRequest):
    contact: Contact
    address: Address
    expected_total_grosz: int = Field(
        strict=True, ge=0, le=MAX_SQLITE_INTEGER
    )
    request_id: str = Field(
        min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9_-]+$"
    )


class OrderReceipt(BaseModel):
    order_id: int
    status: str
    total_grosz: int

OrderStatus = Literal["new", "processing", "shipped", "completed", "cancelled"]


class OrderStatusUpdate(InputModel):
    status: OrderStatus
