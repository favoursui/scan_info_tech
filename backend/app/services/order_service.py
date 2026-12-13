"""
Checkout and order history logic.
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.cart import Cart
from app.models.product import Product
from app.models.order import Order, OrderStatus
from app.models.transaction import Transaction
from app.models.user import User


def checkout(cart_id: int, user: User, db: Session) -> dict:
    cart = (
        db.query(Cart)
        .filter_by(id=cart_id, user_id=user.id)
        .with_for_update()
        .populate_existing()
        .one_or_none()
    )
    if cart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found or does not belong to you",
        )

    db.delete(cart)
    return place_product_order(cart.product_id, cart.quantity, user, db)


def place_product_order(product_id: int, quantity: int, user: User, db: Session) -> dict:
    product = db.get(Product, product_id, with_for_update=True, populate_existing=True)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.stock_quantity < quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock. Available: {product.stock_quantity}",
        )

    total = product.price * quantity

    order = Order(
        product_id=product.id,
        user_id=user.id,
        amount=total,
        quantity=quantity,
        unit_price=product.price,
        order_status=OrderStatus.CONFIRMED.value,
    )
    db.add(order)
    db.flush()

    # Deduct stock
    product.stock_quantity -= quantity

    # Record transaction
    transaction = Transaction(order_id=order.id, payment_id=None)
    db.add(transaction)

    db.commit()

    return {
        "message": "Checkout successful",
        "order_id": order.id,
        "product": product.name,
        "quantity": order.quantity,
        "unit_price": str(order.unit_price),
        "total_amount": str(order.amount),
        "status": order.order_status,
    }


def get_order_history(user: User, db: Session) -> list[Order]:
    return (
        db.query(Order)
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .all()
    )


def get_all_orders(db: Session, skip: int = 0, limit: int = 50) -> list[Order]:
    return (
        db.query(Order)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )