# fastapi-fundamentals

Learning FastAPI: request/response models, routers, dependency injection.

## Run

From the repo root, with the venv active (`make setup` installs this package):

```bash
make dev-fastapi        # fastapi dev server with autoreload
python run.py fastapi   # serve via the dispatcher on 127.0.0.1:8000
```

## Test

```bash
make test
```

## Layout

```
src/fastapi_fundamentals/
├── main.py          # create_app() factory and root route
├── models/
│   ├── __init__.py  # re-exports Item, ItemCreate, ItemResponse
│   └── item.py      # ItemCreate / Item / ItemResponse
└── routers/
    └── items.py     # POST /items, GET /items/{item_id}; in-memory _db
tests/
└── test_main.py
```

## Known stopgap: the in-memory store

The item store (`_db` and `_next_id` in `routers/items.py`) is a module global, so it is shared
across `create_app()` calls. Tests reset it with an `autouse` `reset_store` fixture as a stopgap.
The real fix is a dependency-injected store (`Depends`) with `app.dependency_overrides` in tests —
that is Phase 1.4.

## What was learned

- Minimal app: `FastAPI()` plus a `@app.get("/")` handler returning a dict.
- Three-model split: `ItemCreate` (input), `Item` (stored, adds `id`), `ItemResponse`
  (output, narrower — drops `is_offer`). `response_model` filters the returned object.
- Routers: `APIRouter(prefix="/items", tags=["items"])`, included with `app.include_router`.
- App factory: `create_app()` returns a fresh app; module-level `app = create_app()` keeps
  `fastapi dev` working.
- Status codes: 422 = validation failed (Pydantic), 404 = not found (raised in the route).
