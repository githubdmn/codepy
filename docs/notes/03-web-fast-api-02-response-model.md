# Response model filtering — how `Item` becomes `ItemResponse`

## What I tried

Annotated `create_item() -> Item` but set `response_model=ItemResponse` on the decorator.

## What I learned

- FastAPI wraps `response_model` in a `ModelField`, which holds a Pydantic `TypeAdapter` for `ItemResponse`.
- At response time `serialize_response()` (`fastapi/routing.py`) calls `field.validate(obj, ...)`, then
  `field.serialize_json(...)`.
- `ModelField.validate` (`fastapi/_compat/v2.py`) runs `type_adapter.validate_python(value, from_attributes=True)`.
  `from_attributes=True` lets Pydantic accept any object with matching attributes, not only dicts or `ItemResponse`
  instances.
- Fields not declared on `ItemResponse` (e.g. `is_offer`) are never copied, so they never reach the wire.
- If the returned object doesn't satisfy the model, FastAPI raises `ResponseValidationError`, which is a 500.
  This is the response-side counterpart of the 422 on bad input.
- The "conversion" is just Pydantic v2 `TypeAdapter.validate_python(from_attributes=True)` plus `dump_python`. There is
  no custom mapping code in FastAPI.

## Two contracts, two knobs

| Mechanism                                 | Purpose                                              |
| ----------------------------------------- | ---------------------------------------------------- |
| `-> Item` (return annotation)             | What the function body returns, for mypy and readers |
| `response_model=ItemResponse` (decorator) | What goes over the wire, enforced at runtime         |

Annotating `-> ItemResponse` would be wrong: `Item` is not a subclass of `ItemResponse`.

## Reproduce

```python
from fastapi._compat.v2 import ModelField
from pydantic.fields import FieldInfo
from fastapi_fundamentals.models import Item, ItemResponse

field = ModelField(field_info=FieldInfo(annotation=ItemResponse), name="Response")
value, errors = field.validate(Item(id=1, name="widget", price=9.99, is_offer=True), {})
# errors == []
# value  == ItemResponse(id=1, name='widget', price=9.99)
# field.serialize_json(value) == b'{"id":1,"name":"widget","price":9.99}'
```

Checked against fastapi 0.165.0 and pydantic 2.14.4. `fastapi._compat.v2` is private, so it may move.

## Next time

Keep the response schema narrower than the stored model on purpose. Treat `response_model` as the output contract and
the return annotation as the type-checker contract.
