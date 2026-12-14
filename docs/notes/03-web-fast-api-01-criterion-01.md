# Where you are, what that checklist is, and exactly what to do

## What that block *is*

That's the **exit criterion for Phase 1** — the definition of "done" for `fastapi-fundamentals/`. It's not a to-do list
of arbitrary chores; it's a *falsifiable* statement of what a working FastAPI app looks like. Every box corresponds to a
skill you need for work. When all boxes are checked, you can build a small FastAPI service from scratch, test it, and
explain it. That's the point.

It's organized bottom-up on purpose: models first, then one route, then split into a router, then a factory, then tests,
then green CI. Each layer depends on the one before, and you should do them **in that order**, verifying after each.

## Your current progress

| Box                                                 | Status                                                                   |
| --------------------------------------------------- | ------------------------------------------------------------------------ |
| `GET /` returns `{"hello":"world"}`                 | ✅ **done**                                                              |
| `models.py`                                         | ✅ `models/item.py` + `models/__init__.py` re-export (three-model split) |
| `POST /items` with `response_model`                 | ✅ `POST /items` validates and filters (`is_offer` stripped)             |
| `GET /items/{id}` with 404                          | ✅ 404 for missing, 422 for non-int id                                   |
| routers split                                       | ✅ `routers/items.py`, `APIRouter(prefix="/items", tags=["items"])`      |
| `create_app()` factory                              | ✅ plus module-level `app = create_app()`                                |
| `tests/test_main.py`                                | ✅ 6 tests pass (includes `test_get_item_rejects_non_int_id`)            |
| `make test` green / `make lint` clean / commit v0.1 | 🟡 test + lint green; commit pending                                     |

You're at **all code boxes done**. That's the Phase 1 exit criterion; the remaining work is
the README stopgap note, the v0.1 commit, then Phase 1.4 dependency injection.

## How to do it — the order and the reason

Do these as **separate commits** or at least separate "I verified this works" checkpoints. Don't batch them. The value
is in seeing each piece land.

### Step 1 — `models.py` (no route changes yet)

Create `src/fastapi_fundamentals/models.py`:

```python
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
```

**Why three models, not one?**

- `ItemCreate` = what the client sends. `id` is absent (server assigns it).
- `Item` = what you store. Adds `id`. Could add `created_at`, `hashed_password` later.
- `ItemResponse` = what you send back. **Deliberately narrower** — no `is_offer` here, so even if `Item` has it, it
  never leaves the server.

This three-way split is the single most important habit in FastAPI. One model for everything is how passwords leak.

**Verify:** `python -c "from fastapi_fundamentals.models import ItemCreate; print(ItemCreate.model_json_schema())"` —
prints a JSON schema. No server needed.

**Check the box:** `models.py` exists. ✅

### Step 2 — one inline `POST /items` in `main.py`

Add to `main.py` (still inline, no router yet):

```python
from fastapi_fundamentals.models import Item, ItemCreate, ItemResponse

_db: dict[int, Item] = {}
_next_id = 1


@app.post("/items", response_model=ItemResponse, status_code=201)
def create_item(payload: ItemCreate) -> Item:
    global _next_id
    item = Item(id=_next_id, **payload.model_dump())
    _db[item.id] = item
    _next_id += 1
    return item
```

Restart `make dev-fastapi`, open `/docs`, and:

1. The request schema shows `name`, `price`, `is_offer`.
1. The response schema shows `id`, `name`, `price` — **no `is_offer`**.
1.

`curl -X POST localhost:8000/items -H 'content-type: application/json' -d '{"name":"widget","price":9.99,"is_offer":true}'` →
response has **no `is_offer`**. That's `response_model` filtering. **This is the lesson.**
4\. `curl ... -d '{"name":"widget","price":-1}'` → `422` with a validation error. That's Pydantic.

**Check the box:** `POST /items` validates and filters. ✅

### Step 3 — inline `GET /items/{item_id}` with 404

```python
from fastapi import HTTPException


@app.get("/items/{item_id}", response_model=ItemResponse)
def get_item(item_id: int) -> Item:
    if item_id not in _db:
        raise HTTPException(status_code=404, detail="Item not found")
    return _db[item_id]
```

**Verify:** `curl localhost:8000/items/1` → 200; `curl localhost:8000/items/999` → 404. Also try
`curl localhost:8000/items/abc` → **422** (path param type check), which is a different failure mode from 404.
Understanding that difference is the point.

**Check the box:** `GET /items/{id}` 404s. ✅

### Step 4 — split into `routers/items.py`

Now — and only now — move the two routes out of `main.py`:

`routers/items.py`:

```python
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
```

`main.py` becomes:

```python
from fastapi import FastAPI

from fastapi_fundamentals.routers import items

app = FastAPI(title="fastapi-fundamentals")
app.include_router(items.router)
```

**Verify the refactor is clean:** all four `curl`s from Steps 2–3 return the *exact same* responses. If anything
changed, the refactor wasn't clean. `/docs` should now group routes under "items."

**Check the box:** routes in `routers/items.py`, behavior unchanged. ✅

### Step 5 — `create_app()` factory

Change `main.py`:

```python
from fastapi import FastAPI

from fastapi_fundamentals.routers import items


def create_app() -> FastAPI:
    app = FastAPI(title="fastapi-fundamentals")
    app.include_router(items.router)
    return app


app = create_app()
```

**Why?** Tests need a **fresh app per test**, or state leaks between tests (the `_db` dict). `create_app()` gives each
test its own. The module-level `app = create_app()` keeps `fastapi dev` working (it looks for `app`).

**Verify:** `make dev-fastapi` still runs; `/docs` unchanged.

**Check the box:** `create_app()` factory + module-level `app`. ✅

### Step 6 — `tests/test_main.py`

```python
from fastapi.testclient import TestClient

from fastapi_fundamentals.main import create_app


def make_client() -> TestClient:
    return TestClient(create_app())


def test_create_item():
    r = make_client().post("/items", json={"name": "widget", "price": 9.99, "is_offer": True})
    assert r.status_code == 201
    body = r.json()
    assert body == {"id": 1, "name": "widget", "price": 9.99}  # is_offer stripped


def test_rejects_bad_price():
    r = make_client().post("/items", json={"name": "widget", "price": -1})
    assert r.status_code == 422


def test_get_item():
    client = make_client()
    client.post("/items", json={"name": "widget", "price": 9.99})
    r = client.get("/items/1")
    assert r.status_code == 200
    assert r.json()["name"] == "widget"


def test_get_missing_item():
    r = make_client().get("/items/999")
    assert r.status_code == 404
```

**Run:** `make test` from `codepy/`.

**Watch it fail.** It will — `_db` is module-global in `items.py`, so state *does* leak across `create_app()` calls in
the same test process. `test_create_item` and `test_get_item` both expect `id == 1` and both will see the same store. \*
*That is the lesson.*\* Phase 1.4 (dependency injection) is how you fix it: replace `_db` with a `Depends`-injected
store, and use `app.dependency_overrides` in tests. Do that **after** the four tests are green in isolation — don't
let "make it all pass" blur the lesson.

Minimum fix to get to green today (acceptable for v0.1, to be replaced in 1.4):

```python
# tests/test_main.py
import pytest
from fastapi.testclient import TestClient

from fastapi_fundamentals.main import create_app
from fastapi_fundamentals.routers import items


@pytest.fixture(autouse=True)
def reset_store():
    items._db.clear()
    items._next_id = 1
    yield
    items._db.clear()
    items._next_id = 1


def make_client() -> TestClient:
    return TestClient(create_app())


# ...four tests unchanged...
```

The `autouse` fixture resets the store around every test. **Write a README note** that this is a stopgap and the real
fix is a dependency-injected store — that note *is* the bridge to Phase 1.4.

**Check the box:** 4 tests pass. ✅

### Step 7 — green, lint, commit

```bash
make test          # 4 passed
make lint          # ruff + mypy clean
make format        # if needed, then re-run lint
```

Then:

```bash
git add -A
git commit -m "feat(fastapi-fundamentals): v0.1 — models, items router, factory, tests"
```

Tag it if you like: `git tag fastapi-fundamentals-v0.1`.

**Check the boxes:** `make test` green, `make lint` clean, committed. ✅

## The whole flow as commands

```bash
cd /path/to/codepy
source .venv/bin/activate

# step 1
$EDITOR 03-web/fastapi/fastapi-fundamentals/src/fastapi_fundamentals/models.py

# steps 2–3 (edit main.py), then verify in /docs and with curl
$EDITOR 03-web/fastapi/fastapi-fundamentals/src/fastapi_fundamentals/main.py
make dev-fastapi
# ... curl checks in another terminal ...

# step 4 (split into routers/items.py), verify unchanged
$EDITOR 03-web/fastapi/fastapi-fundamentals/src/fastapi_fundamentals/routers/items.py
$EDITOR 03-web/fastapi/fastapi-fundamentals/src/fastapi_fundamentals/main.py

# step 5 (factory)
$EDITOR 03-web/fastapi/fastapi-fundamentals/src/fastapi_fundamentals/main.py

# step 6 (tests)
$EDITOR 03-web/fastapi/fastapi-fundamentals/tests/test_main.py
make test

# step 7
make lint
git add -A && git commit -m "feat(fastapi-fundamentals): v0.1"
```

## Rules that make this efficient

1. **One step per checkpoint.** Don't write `models.py`, routes, routers, and tests in one sitting without running the
   server in between. Every step is verifiable; verify it.
1. **`/docs` is your REPL.** After every change, refresh `/docs` and try the endpoints in the Swagger UI. It's faster
   than `curl` and shows you the schemas. Use `curl` when you want to test the raw HTTP layer (status codes, headers).
1. **422 ≠ 404 ≠ 500.** Learn to read which one you got and why. 422 = validation failed; 404 = not found; 500 = your
   code raised. They come from different layers, and confusing them is a common junior mistake.
1. **Keep `make dev-fastapi` running** while you edit. Reload does the rest.
1. **Write the README note in Step 6** about the `_db` stopgap. It's a small thing that turns a hack into a documented
   decision — and it's the bridge to Phase 1.4.

## When all seven boxes are ticked

You'll have: a src-layout FastAPI app, three-model split, a router, an app factory, four tests, green lint, and a
commit. That's the Phase 1 exit criterion. Then, and only then, Phase 1.4's dependency injection replaces the `_db`
stopgap — and *that* refactor will feel obviously right because you'll have felt the leak.

Start with Step 1 (just `models.py`). It's 10 lines and nothing can break. Then Step 2, and check `/docs`. Build
momentum on small wins.
