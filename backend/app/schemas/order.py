from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class CheckoutRequest(BaseModel):
    cart_id: int


class BuyNowRequest(BaseModel):
    product_id: int
    quantity: int = Field(ge=1)


class OrderOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    product_id: int
    user_id: int
    amount: Decimal
    quantity: int
    unit_price: Decimal
    order_status: str
    created_at: datetime
    updated_at: datetime