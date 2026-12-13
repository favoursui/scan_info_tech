"""
app/routes/admin.py
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies import get_current_admin
from app.models.user import User
from app.models.order import Order
from app.models.product import Product
from app.schemas.order import OrderOut
from app.schemas.user import UserOut
from app.schemas.product import ProductOut
from app.services.order_service import get_all_orders
from app.services.product_service import get_products

router = APIRouter(prefix="/admin", tags=["Admin"])

VALID_STATUSES = ["pending", "confirmed", "shipped", "delivered", "cancelled"]


class UserLookup(BaseModel):
    username: str | None = None
    email: str | None = None


class OrderStatusUpdate(BaseModel):
    order_status: str


def _find_user(lookup: UserLookup, db: Session) -> User:
    if not lookup.username and not lookup.email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either username or email",
        )
    user = None
    if lookup.username:
        user = db.query(User).filter(User.username == lookup.username).first()
    elif lookup.email:
        user = db.query(User).filter(User.email == lookup.email).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return user


@router.get("/summary")
def admin_summary(db: Session = Depends(get_db), _: User = Depends(get_current_admin)):
    revenue = (
        db.query(func.sum(Order.amount))
        .filter(Order.order_status.in_(["confirmed", "shipped", "delivered"]))
        .scalar()
    )
    return {
        "orders": db.query(Order).count(),
        "users": db.query(User).count(),
        "products": db.query(Product).count(),
        "revenue": str(revenue or 0),
    }


@router.get("/orders", response_model=list[OrderOut])
def admin_list_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    return get_all_orders(db, skip=skip, limit=limit)


@router.patch("/orders/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Admin — update an order's status."""
    if payload.order_status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}",
        )
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found"
        )
    order.order_status = payload.order_status
    db.commit()
    db.refresh(order)
    return order


@router.get("/users", response_model=list[UserOut])
def admin_list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    return db.query(User).order_by(User.id).offset(skip).limit(limit).all()


@router.get("/products", response_model=list[ProductOut])
def admin_list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    return get_products(db, skip=skip, limit=limit)


@router.patch("/users/make-admin", response_model=UserOut)
def make_admin(
    lookup: UserLookup,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    user = _find_user(lookup, db)
    if user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You are already an admin",
        )
    if user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{user.username} is already an admin",
        )
    user.is_admin = True
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/suspend", response_model=UserOut)
def suspend_user(
    lookup: UserLookup,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    user = _find_user(lookup, db)
    if user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot suspend your own account",
        )
    if user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin accounts cannot be suspended",
        )
    if user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{user.username} is already suspended",
        )
    user.is_suspended = True
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/reactivate", response_model=UserOut)
def reactivate_user(
    lookup: UserLookup,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    user = _find_user(lookup, db)
    if not user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{user.username} is not suspended",
        )
    user.is_suspended = False
    db.commit()
    db.refresh(user)
    return user