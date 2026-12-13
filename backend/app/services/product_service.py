"""
CRUD operations for products including Cloudinary image management.
"""
import logging
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.models.product import Product, PendingImageDeletion
from app.models.order import Order
from app.models.cart import Cart
from app.schemas.product import ProductCreate, ProductUpdate
from app.utils.cloudinary import upload_image, replace_image, delete_image


#  Public 

def get_products(db: Session, skip: int = 0, limit: int = 20) -> list[Product]:
    return db.query(Product).order_by(Product.id).offset(skip).limit(limit).all()


def get_product(product_id: int, db: Session) -> Product:
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


#  Admin: inventory management 

def create_product(payload: ProductCreate, image: UploadFile | None, db: Session) -> Product:
    image_url: str | None = None
    cloudinary_public_id: str | None = None

    if image:
        result = upload_image(image.file)
        image_url = result["secure_url"]
        cloudinary_public_id = result["public_id"]

    product = Product(
        name=payload.name,
        description=payload.description,
        price=payload.price,
        stock_quantity=payload.stock_quantity,
        image_url=image_url,
        cloudinary_public_id=cloudinary_public_id,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def update_product(
    product_id: int,
    payload: ProductUpdate,
    image: UploadFile | None,
    db: Session,
) -> Product:
    product = get_product(product_id, db)

    if image:
        if product.cloudinary_public_id:
            result = replace_image(image.file, product.cloudinary_public_id)
        else:
            result = upload_image(image.file)
        product.image_url = result["secure_url"]
        product.cloudinary_public_id = result["public_id"]

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


def delete_product(product_id: int, db: Session) -> dict:
    product = db.get(Product, product_id, with_for_update=True)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if db.query(Order.id).filter_by(product_id=product_id).first():
        raise HTTPException(status_code=409, detail="Products with orders cannot be deleted")

    cleanup = None
    if product.cloudinary_public_id:
        cleanup = PendingImageDeletion(public_id=product.cloudinary_public_id)
        db.add(cleanup)

    db.query(Cart).filter_by(product_id=product_id).delete()
    db.delete(product)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Product is still in use") from exc

    if cleanup:
        cleanup_image(cleanup, db)
    return {"detail": f"Product {product_id} deleted"}


def cleanup_image(entry: PendingImageDeletion, db: Session) -> None:
    try:
        result = delete_image(entry.public_id)
        if result.get("result") in ("ok", "not found"):
            db.delete(entry)
            db.commit()
    except Exception:
        db.rollback()
        logging.exception("Image cleanup pending for %s", entry.public_id)
