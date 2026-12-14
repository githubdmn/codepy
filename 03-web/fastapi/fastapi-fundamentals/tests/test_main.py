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


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_root(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"hello": "world"}


def test_create_item(client: TestClient) -> None:
    response = client.post(
        "/items",
        json={"name": "widget", "price": 9.99, "is_offer": True},
    )
    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "widget", "price": 9.99}


def test_create_item_rejects_bad_price(client: TestClient) -> None:
    response = client.post("/items", json={"name": "widget", "price": -1})
    assert response.status_code == 422


def test_get_item(client: TestClient) -> None:
    client.post("/items", json={"name": "widget", "price": 9.99})
    response = client.get("/items/1")
    assert response.status_code == 200
    assert response.json()["name"] == "widget"


def test_get_missing_item(client: TestClient) -> None:
    response = client.get("/items/999")
    assert response.status_code == 404


def test_get_item_rejects_non_int_id(client: TestClient) -> None:
    response = client.get("/items/abc")
    assert response.status_code == 422
