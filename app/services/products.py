from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Product
from app.services.openfoodfacts import ProductNotFoundError, fetch_product


def get_or_fetch_product(db: Session, barcode: str) -> Product:
    """Return a product from the DB, or fetch from OFF, persist, and return."""
    existing = db.scalar(select(Product).where(Product.barcode == barcode))
    if existing is not None:
        return existing

    mapped = fetch_product(barcode)
    product = Product(**mapped)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


__all__ = ["get_or_fetch_product", "ProductNotFoundError"]
