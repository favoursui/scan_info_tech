"""
Cart endpoints.
"""
from fastapi import APIRouter, Depends
from app.core.dependencies import get_current_user
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.cart import CartAdd, CartUpdateQty, CartItemOut
from app.services.cart_service import add_to_cart, update_cart_quantity
from app.models.cart import Cart
from app.models.user import User

router = APIRouter(prefix="/cart", tags=["Cart"])


@router.post("/add", status_code=201)
def add_item(
    payload: CartAdd,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = add_to_cart(payload, current_user.id, db)
    return {
        "detail": "Item added to cart",
        "cart_id": cart.id,
        "product_id": cart.product_id,
        "quantity": cart.quantity,
        "user_id": cart.user_id,
    }


@router.get("/my-cart", response_model=list[CartItemOut])
def get_my_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all items in the current user's cart."""
    return (
        db.query(Cart)
        .filter(Cart.user_id == current_user.id)
        .all()
    )


@router.patch("/update-qty")
def update_qty(
    payload: CartUpdateQty,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Update cart item quantity.
    Setting quantity to 0 removes the item entirely.
    """
    return update_cart_quantity(payload, current_user.id, db)


@router.delete("/clear")
def clear_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove all items from the current user's cart."""
    db.query(Cart).filter(Cart.user_id == current_user.id).delete()
    db.commit()
    return {"detail": "Cart cleared"}