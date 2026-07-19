from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    barcode: str
    name: str | None
    brand: str | None
    image_url: str | None
    categories: list[str]
    raw: dict
    created_at: datetime | None = None
    updated_at: datetime | None = None
