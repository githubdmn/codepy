from fastapi import APIRouter, HTTPException, status
from fastapi_fundamentals.models import Item, ItemCreate, ItemResponse

router = APIRouter(prefix="/items", tags=["items"])

_db: dict[int, Item] = {}
_next_id = 1


@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(payload: ItemCreate) -> Item:
    global _next_id
    item = Item(id=_next_id, **payload.model_dump())
    _db[item.id] = item
    _next_id += 1
    return item


@router.get("/{item_id}", response_model=ItemResponse)
def get_item(item_id: int) -> Item:
    if item_id not in _db:
        raise HTTPException(status_code=404, detail="Item not found")
    return _db[item_id]
