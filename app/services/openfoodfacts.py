from typing import Any

import httpx

OFF_PRODUCT_URL = "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
DEFAULT_USER_AGENT = "scanscout/0.1 (https://github.com/scanscout; local-dev)"


class ProductNotFoundError(Exception):
    """Raised when Open Food Facts has no product for the barcode."""

    def __init__(self, barcode: str) -> None:
        self.barcode = barcode
        super().__init__(f"No product found for barcode {barcode}")


def map_off_response(barcode: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Map an Open Food Facts API response into Product field values."""
    if payload.get("status") == 0:
        raise ProductNotFoundError(barcode)

    product = payload.get("product") or {}
    if not product:
        raise ProductNotFoundError(barcode)

    categories = product.get("categories_tags") or []
    if not isinstance(categories, list):
        categories = []

    name = product.get("product_name") or product.get("product_name_en")
    brand = product.get("brands")
    image_url = product.get("image_front_url") or product.get("image_url")

    return {
        "barcode": str(product.get("code") or barcode),
        "name": name.strip() if isinstance(name, str) and name.strip() else None,
        "brand": brand.strip() if isinstance(brand, str) and brand.strip() else None,
        "image_url": image_url if isinstance(image_url, str) and image_url else None,
        "categories": [str(tag) for tag in categories],
        "raw": payload,
    }


def fetch_product(barcode: str, *, client: httpx.Client | None = None) -> dict[str, Any]:
    """Fetch a product from Open Food Facts and return normalized Product fields."""
    url = OFF_PRODUCT_URL.format(barcode=barcode)
    headers = {"User-Agent": DEFAULT_USER_AGENT}

    if client is None:
        with httpx.Client(timeout=30.0, headers=headers) as http_client:
            response = http_client.get(url)
    else:
        response = client.get(url, headers=headers)

    response.raise_for_status()
    payload = response.json()
    return map_off_response(barcode, payload)
