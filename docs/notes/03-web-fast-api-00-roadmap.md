# FastAPI Proficiency Roadmap

**Goal:** be genuinely proficient with FastAPI — able to build, test, debug, and
*explain* a production-shaped service, including its failure modes.

**Strategy (Path B):** FastAPI first, to the point of friction → async-servers
to remove the friction → back to FastAPI with the substrate understood.

Why this order: raw ASGI and asyncio are unmotivating without a reason to care.
The concepts stick when each async-servers lab answers a question FastAPI
raised. Learning bottom-up sounds rigorous; it usually just stalls.

**Two lanes, one rule:**

- `03-web/fastapi/` — building apps *with* the framework.
- `03-web/async-servers/` — the layer *beneath*: asyncio, raw ASGI,
  Starlette, uvicorn internals, WebSockets, SSE, the blocking-in-async footgun.

> If it has routes and Pydantic models → `fastapi/`.
> If it exists to *explain what FastAPI does* → `async-servers/`.

______________________________________________________________________

## Phase 1 — FastAPI fundamentals

**Location:** `03-web/fastapi/fastapi-fundamentals/`
**Shape:** one small app, `src`-layout, grown incrementally.
**Exit criterion:** all of the following are true.

- [x] `models.py` holds `ItemCreate`, `Item`, `ItemResponse`
- [x] `POST /items` validates input and *filters* output via `response_model`
- [x] `GET /items/{id}` returns `404` via `HTTPException`
- [x] endpoints live in `routers/items.py` (`APIRouter(prefix="/items")`),
  mounted in `main.py`; behavior unchanged by the refactor
- [x] `main.py` exposes a `create_app()` factory + module-level `app`
- [x] `tests/test_main.py` has passing tests via `TestClient(create_app())`
- [x] `make test` green; `make lint` clean; committed as v0.1

**Status:** v0.1 done (tag `fastapi-fundamentals-v0.1`). One item remains:
query parameters on `GET /items` (1.1). Next up is 1.4 dependency injection.

### 1.1 Routes and parameters

- [x] `GET /` returning `{"hello": "world"}` — **done**
- [x] Path parameters: `GET /items/{item_id}`
- [ ] Query parameters: `GET /items?limit=10&offset=0` with defaults
- [x] `HTTPException(status_code=404, detail=...)`
- [x] `status.HTTP_201_CREATED` instead of a magic `201`

**Learn:** FastAPI reads the function signature and does the right thing.
`item_id: int` in the path → automatic int parsing + 422 on failure.

### 1.2 Pydantic models and `response_model`

- [x] `ItemCreate(BaseModel)` — request body, `Field(gt=0)` on price
- [x] `Item(ItemCreate)` — stored shape, adds `id: int`
- [x] `ItemResponse(BaseModel)` — outgoing shape, deliberately narrower
  (e.g. no `is_offer`)
- [x] `@router.post(..., response_model=ItemResponse)` and verify in `/docs`
  and via `curl` that extra fields are **stripped**

**Learn:** `response_model` is a *security* feature, not a nicety. It's how
`hashed_password` never leaks. Request model ≠ response model ≠ storage model.

**Exercise:** add `hashed_password: str` to `Item`, confirm it never appears
in responses because `ItemResponse` doesn't list it.

### 1.3 Routers

- [x] `routers/items.py` with `router = APIRouter(prefix="/items", tags=["items"])`
- [x] `main.py`: `app.include_router(items.router)`
- [x] `/docs` groups routes under the `items` tag
- [x] Confirm behavior is byte-for-byte identical before/after the split

**Learn:** routers are how a real app is organized. `main.py` should only do
app creation + mounting. If `main.py` grows past ~80 lines, something belongs
in a router.

### 1.4 Dependency injection

- [ ] A trivial dependency: `def get_store() -> dict[int, Item]: ...`
- [ ] Inject it: `def create_item(payload: ItemCreate, store: Annotated[dict, Depends(get_store)])`
- [ ] A `yield`-based dependency: `def get_session() -> Iterator[Session]: ...`
  with cleanup after `yield`
- [ ] Override it in a test: `app.dependency_overrides[get_store] = lambda: {}`

**Learn:** DI is FastAPI's real power, not routing. It makes testing trivial
(swap the DB for an in-memory one) and keeps handlers clean. Chained
dependencies (`get_current_user` depends on `get_db`) build a hierarchy.

### 1.5 Testing

- [ ] `tests/test_main.py` with `TestClient(create_app())` **per test**
  (fresh app = fresh state; no leaking `_db`)
- [ ] 4 tests: list-empty, create, reject-bad-price, get-404
- [ ] Use `app.dependency_overrides` to inject a test store — no shared globals
- [ ] (Optional) `pytest-asyncio` + `httpx.AsyncClient` for an async test

**Learn:** `TestClient` is `httpx` under the hood. `create_app()` per test is
why the app factory exists. The module-level `_db` in `items.py` will bite you
here — that's the lesson: replace it with a dependency.

### 1.6 The async footgun (motivation for Phase 2)

- [ ] Add `@app.get("/slow")` as `async def` that calls `time.sleep(3)`
- [ ] Run two concurrent `curl`s; watch the second wait for the first
- [ ] Change to `def slow()` (no `async`); watch them run concurrently
- [ ] Change to `async def` + `await asyncio.sleep(3)`; watch them concurrent
- [ ] Write down, in one paragraph, *why* the first version blocks

**Learn:** `async def` + blocking call = the entire event loop is stuck. This
is the #1 production FastAPI bug. You will see this again in
`async-servers/blocking-vs-async/`.

**Do not proceed to Phase 2 until this demo is understood.**

______________________________________________________________________

## Phase 2 — async-servers (the substrate)

**Location:** `03-web/async-servers/<lab>/`
**Shape:** each lab is 50–200 lines, a runnable `main.py`, a `README.md`, and
usually a test. Not an app. A lesson.
**Exit criterion:** you can explain, in plain words, what each lab
demonstrates, and `make run-<lab>` starts it.

**Dependencies:** none new. `asyncio` is stdlib; `uvicorn[standard]` and
`starlette` are already in the root venv (Starlette comes transitively with
FastAPI; `websockets` with `uvicorn[standard]`). After creating a new
`src/<pkg>/` package, re-run `pip install -e ".[dev]"` once so setuptools
discovers it.

### 2.1 `asyncio-tcp-echo/`

- [ ] `asyncio.start_server` with a `handle(reader, writer)` coroutine
- [ ] Echo each line back; log connection open/close
- [ ] Test with `nc localhost 8888`
- [ ] One-paragraph README: what the event loop is doing while it waits

**Learn:** `await` = "yield control to the loop until this I/O is ready."
`StreamReader`/`StreamWriter` are the stdlib's async I/O primitives. Every
web server, including uvicorn, is a fancier version of this.

### 2.2 `raw-asgi/`

- [ ] A hand-written ASGI app:
  `async def app(scope, receive, send)` returning "hello"
- [ ] Run it: `uvicorn raw_asgi.main:app --reload --app-dir src`
- [ ] Log the `scope` dict on every request; read the response back via `send`
- [ ] README maps each ASGI message type (`http.request`, `http.response.start`,
  `http.response.body`) to what FastAPI does under the hood

**Learn:** ASGI is a *protocol*, not a framework. FastAPI apps *are* ASGI
apps. `uvicorn main:app` was always "run this ASGI callable." Once you've
written one, the framework is demystified.

### 2.3 `starlette-minimal/`

- [ ] Rebuild 2.2's app in Starlette: `Route`, `Request`, `PlainTextResponse`
- [ ] Add one path parameter and one JSON response
- [ ] Diff against `raw-asgi/` — what did Starlette add?
- [ ] README: "Starlette adds routing, Request/Response, and lifecycle; it
  does not add validation or DI. FastAPI adds those."

**Learn:** FastAPI = Starlette + Pydantic + DI + docs. This lab is the middle
term of that equation.

### 2.4 `blocking-vs-async/`

- [ ] Three endpoints: `async def` + `time.sleep`, `def` + `time.sleep`,
  `async def` + `await asyncio.sleep`
- [ ] Benchmark with `hey` or `ab -c 10 -n 100`
- [ ] Fourth variant: `async def` + `await run_in_threadpool(time.sleep, 3)`
- [ ] README with the numbers and the rule: *never block the loop*

**Learn:** This is Phase 1.6, made rigorous with numbers. `def` endpoints run
in a threadpool (safe, but bounded); `async def` endpoints share the loop
(must never block); `run_in_threadpool` is the escape hatch for a blocking
library.

### 2.5 `websockets/`

- [ ] Starlette `@app.websocket("/ws")` echo
- [ ] Same endpoint in FastAPI: `@app.websocket`, `WebSocket`, `WebSocketDisconnect`
- [ ] A 20-line HTML page to test it in the browser
- [ ] README: WS lifecycle (accept → receive → send → close) and where it
  differs from HTTP

**Learn:** FastAPI's WebSocket support *is* Starlette's. Once you've written
it in Starlette, FastAPI's version is a two-line alias. Disconnect handling
is the part people get wrong.

### 2.6 `sse/`

- [ ] An SSE endpoint via `StreamingResponse` yielding `data: ...\n\n`
- [ ] A browser page using `EventSource` to consume it
- [ ] Add a `yield`-based dependency that cleans up when the client disconnects
- [ ] README: SSE vs WebSockets vs long-polling; when to pick which

**Learn:** Streaming is just a generator wrapped in a response. The `yield`
dependency is how you release DB connections / tasks when a streaming client
goes away — the leak people don't notice until production.

______________________________________________________________________

## Phase 3 — FastAPI with the substrate understood

**Location:** `03-web/fastapi/fastapi-advanced/` (new subproject)
**Shape:** a production-shaped app with a real DB, auth, background work,
and streaming.
**Exit criterion:** you can explain every line, and you have tests for the
happy path *and* the failure modes.

### 3.1 Database

- [ ] SQLAlchemy 2.x + SQLite, async engine (`aiosqlite`)
- [ ] `get_session()` as a `yield` dependency; commit on success, rollback on
  exception
- [ ] Alembic for migrations (or `create_all` for the lab, with a README note)
- [ ] Override `get_session` in tests with an in-memory SQLite

**Learn:** The `yield` dependency from 1.4 is now load-bearing. This is where
Phase 2.6's cleanup lesson pays off.

### 3.2 Authentication

- [ ] `OAuth2PasswordBearer` + JWT (`pyjwt` or `python-jose`)
- [ ] `get_current_user` dependency; `get_current_active_user` chained on it
- [ ] A protected route: `Annotated[User, Depends(get_current_active_user)]`
- [ ] Tests: no token → 401, bad token → 401, valid token → 200

**Learn:** Auth is *just* dependencies. Once DI clicks in 1.4, auth is
mechanical. The hard parts are token expiry, refresh, and revocation — write
down how you'd add each.

### 3.3 Background work

- [ ] `BackgroundTasks` for a "send welcome email" fire-and-forget
- [ ] `asyncio.create_task` for a long-running side effect — and its caveat
  (no lifecycle, no retry)
- [ ] A minimal task queue (or a README section on when to reach for Celery /
  ARQ / Dramatiq)

**Learn:** `BackgroundTasks` is per-request and dies with the process.
`create_task` is fire-and-forget with no durability. Real work needs a queue.
Know the boundary; don't build a queue in this lab.

### 3.4 Streaming and WebSockets, in FastAPI

- [ ] `StreamingResponse` with a generator, tested with `httpx`
- [ ] A WebSocket endpoint with disconnect handling (reuse 2.5's lessons)
- [ ] A `yield` dependency that releases a resource on disconnect

**Learn:** These are now trivial because 2.5 and 2.6 taught the substrate.
FastAPI doesn't add magic here; it adds routing and DI on top of Starlette.

### 3.5 Observability (light)

- [ ] Structured logging (JSON) via middleware
- [ ] A `/healthz` endpoint checking DB connectivity
- [ ] `X-Request-ID` middleware, propagated into logs
- [ ] (Optional) OpenTelemetry tracing — one span per request

**Learn:** "It works on my machine" ends here. A health check, a request ID,
and structured logs turn 3 a.m. debugging from guesswork into grep.

### 3.6 Failure modes (the proficiency test)

For each, write a test *and* a one-paragraph README note:

- [ ] DB down mid-request → 503, session rolled back, connection released
- [ ] Slow client on a streaming response → no unbounded memory growth
- [ ] Blocking call accidentally added to an `async def` → caught by a benchmark
- [ ] Token expired mid-request → 401, no leaked session
- [ ] WebSocket client disconnects mid-send → no `RuntimeError`, resource freed

**Exit:** you can look at any FastAPI service and say, with evidence, how it
fails. That is proficiency.

______________________________________________________________________

## Progress log

Append dated entries as you move through phases. One line each.
