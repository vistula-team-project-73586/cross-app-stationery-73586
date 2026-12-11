"""Run with:  python -m pytest -v"""

import os
import sys

import requests

os.environ["DATABASE_URL"] = "sqlite://"  # in-memory database for tests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as shop  # noqa: E402
import partner_client  # noqa: E402

client = shop.app.test_client()
CONTRACT_FIELDS = {"id", "name", "description", "price", "currency", "stock", "category", "supplier"}


def test_products_follow_the_shared_contract():
    response = client.get("/api/products")
    assert response.status_code == 200
    assert response.content_type == "application/json"
    products = response.get_json()
    assert len(products) >= 1
    for p in products:
        assert set(p) == CONTRACT_FIELDS
        assert p["currency"] == "PLN"
        assert p["supplier"] == "Stationery Shop 73586"


def test_crud():
    new = {"name": "Sticky Notes", "description": "Yellow", "price": 5.5, "stock": 10, "category": "Paper"}
    created = client.post("/api/products", json=new)
    assert created.status_code == 201
    product_id = created.get_json()["id"]

    assert client.get(f"/api/products/{product_id}").get_json()["name"] == "Sticky Notes"

    updated = client.put(f"/api/products/{product_id}", json={**new, "price": 6})
    assert updated.get_json()["price"] == 6.0

    assert client.delete(f"/api/products/{product_id}").status_code == 204
    assert client.get(f"/api/products/{product_id}").status_code == 404


def test_validation():
    assert client.post("/api/products", json={"name": "", "price": 1, "stock": 1}).status_code == 400
    assert client.post("/api/products", json={"name": "X", "price": -1, "stock": 1}).status_code == 400
    assert client.post("/api/products", json={"name": "X", "price": "abc", "stock": 1}).status_code == 400


def test_partner_down_keeps_our_shop_working(monkeypatch):
    partner_client._last_good.update(products=[], fetched_at=None)

    def broken_get(*args, **kwargs):
        raise requests.ConnectionError("partner is down")

    monkeypatch.setattr(partner_client.requests, "get", broken_get)
    data = client.get("/api/external-products").get_json()
    assert data["available"] is False
    assert "unavailable" in data["message"]
    assert client.get("/api/products").status_code == 200  # our part still works


def test_partner_timeout(monkeypatch):
    partner_client._last_good.update(products=[], fetched_at=None)

    def slow_get(*args, **kwargs):
        assert kwargs["timeout"] == (5, 15)
        raise requests.Timeout()

    monkeypatch.setattr(partner_client.requests, "get", slow_get)
    data = client.get("/api/external-products").get_json()
    assert data["available"] is False
    assert "15 s" in data["message"]
