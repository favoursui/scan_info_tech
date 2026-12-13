"""Retry image deletions that were interrupted after a product was removed."""
from app.database import SessionLocal
from app.models.product import PendingImageDeletion
from app.services.product_service import cleanup_image


if __name__ == "__main__":
    with SessionLocal() as db:
        for entry in db.query(PendingImageDeletion).all():
            cleanup_image(entry, db)
