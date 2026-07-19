import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import ProductOut
from app.services.openfoodfacts import ProductNotFoundError
from app.services.products import get_or_fetch_product

router = APIRouter(tags=["products"])


@router.get("/product/{barcode}", response_model=ProductOut)
def get_product(barcode: str, db: Session = Depends(get_db)) -> ProductOut:
    try:
        product = get_or_fetch_product(db, barcode)
    except ProductNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=f"No product found for barcode {exc.barcode}. "
            "Open Food Facts only covers food/grocery items — try a food barcode.",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to look up barcode {barcode} from Open Food Facts.",
        ) from exc

    return ProductOut.model_validate(product)
