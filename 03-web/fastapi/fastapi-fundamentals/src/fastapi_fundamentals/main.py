from fastapi import FastAPI
from fastapi_fundamentals.routers import items


def create_app() -> FastAPI:
    app = FastAPI(title="fastapi-fundamentals")
    app.include_router(items.router)

    @app.get("/")
    def root() -> dict[str, str]:
        return {"hello": "world"}

    return app


app = create_app()
