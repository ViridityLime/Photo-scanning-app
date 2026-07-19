from unittest.mock import patch

import httpx
import pytest

from app.services.openfoodfacts import ProductNotFoundError, map_off_response

SAMPLE_BARCODE = "3017620422003"

SAMPLE_OFF_RESPONSE = {
    "code": SAMPLE_BARCODE,
    "status": 1,
    "status_verbose": "product found",
    "product": {
        "code": SAMPLE_BARCODE,
        "product_name": "Nutella",
        "brands": "Ferrero",
        "image_front_url": "https://example.com/nutella.jpg",
        "image_url": "https://example.com/nutella-fallback.jpg",
        "categories_tags": ["en:spreads", "en:sweet-spreads"],
    },
}

SAMPLE_OFF_NOT_FOUND = {
    "code": "0000000000000",
    "status": 0,
    "status_verbose": "product not found",
}


def test_map_off_response_normalizes_fields() -> None:
    mapped = map_off_response(SAMPLE_BARCODE, SAMPLE_OFF_RESPONSE)

    assert mapped["barcode"] == SAMPLE_BARCODE
    assert mapped["name"] == "Nutella"
    assert mapped["brand"] == "Ferrero"
    assert mapped["image_url"] == "https://example.com/nutella.jpg"
    assert mapped["categories"] == ["en:spreads", "en:sweet-spreads"]
    assert mapped["raw"] == SAMPLE_OFF_RESPONSE


def test_map_off_response_raises_when_status_zero() -> None:
    with pytest.raises(ProductNotFoundError):
        map_off_response("0000000000000", SAMPLE_OFF_NOT_FOUND)


def test_get_product_fetches_maps_and_caches(client) -> None:
    with patch(
        "app.services.products.fetch_product",
        return_value={
            "barcode": SAMPLE_BARCODE,
            "name": "Nutella",
            "brand": "Ferrero",
            "image_url": "https://example.com/nutella.jpg",
            "categories": ["en:spreads", "en:sweet-spreads"],
            "raw": SAMPLE_OFF_RESPONSE,
        },
    ) as mock_fetch:
        first = client.get(f"/product/{SAMPLE_BARCODE}")
        assert first.status_code == 200
        body = first.json()
        assert body["barcode"] == SAMPLE_BARCODE
        assert body["name"] == "Nutella"
        assert body["brand"] == "Ferrero"
        assert body["image_url"] == "https://example.com/nutella.jpg"
        assert body["categories"] == ["en:spreads", "en:sweet-spreads"]
        assert body["raw"]["status"] == 1
        assert mock_fetch.call_count == 1

        second = client.get(f"/product/{SAMPLE_BARCODE}")
        assert second.status_code == 200
        assert second.json()["barcode"] == SAMPLE_BARCODE
        assert second.json()["name"] == "Nutella"
        # Second request must be served from DB — no second OFF call.
        assert mock_fetch.call_count == 1


def test_get_product_returns_404_when_off_has_no_product(client) -> None:
    with patch(
        "app.services.products.fetch_product",
        side_effect=ProductNotFoundError("0000000000000"),
    ):
        response = client.get("/product/0000000000000")

    assert response.status_code == 404
    assert "No product found for barcode 0000000000000" in response.json()["detail"]


def test_get_product_returns_502_when_off_request_fails(client) -> None:
    with patch(
        "app.services.products.fetch_product",
        side_effect=httpx.ConnectError("connection failed"),
    ):
        response = client.get(f"/product/{SAMPLE_BARCODE}")

    assert response.status_code == 502
    assert "Failed to look up barcode" in response.json()["detail"]
