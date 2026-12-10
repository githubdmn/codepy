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
├── main.py        # FastAPI app
└── routers/       # route modules (empty so far)
tests/
```

## What was learned

- Minimal app: `FastAPI()` plus a `@app.get("/")` handler returning a dict.
