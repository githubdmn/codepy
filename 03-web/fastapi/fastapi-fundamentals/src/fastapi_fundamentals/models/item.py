from pydantic import BaseModel, Field


class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(gt=0)
    is_offer: bool | None = None


class Item(ItemCreate):
    id: int


class ItemResponse(BaseModel):
    id: int
    name: str
    price: float
