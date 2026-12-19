from decimal import Decimal

import pytest

from models import customers, shops, stock
from routes.security import create_access_token


def D(x):
    return Decimal(str(x))


def make_customer(db, email):
    c = customers(email=email, hashed_pass="x", phone_number="1")
    db.add(c)
    db.commit()
    return c, {"Authorization": f"Bearer {create_access_token(c.id, 'customer')}"}


@pytest.fixture()
def cust(db):
    return make_customer(db, "a@test.com")


@pytest.fixture()
def cust2(db):
    return make_customer(db, "b@test.com")


@pytest.fixture()
def stocked(db, shop, product):
    s = stock(object_id=product.id, shop_id=shop.id, quantity=10)
    db.add(s)
    db.commit()
    return s


def add(client, headers, product, shop, qty=1):
    return client.post(
        "/orders/cart/items",
        json={"product_id": product.id, "shop_id": shop.id, "quantity": qty},
        headers=headers,
    )


def test_cart_requires_customer_role(client, worker_headers, product, shop, stocked):
    assert client.post("/orders/cart/items", json={}).status_code == 401
    assert add(client, worker_headers, product, shop).status_code == 403


def test_add_to_cart(client, cust, product, shop, stocked):
    r = add(client, cust[1], product, shop, 2)
    assert r.status_code == 201
    assert r.json()["quantity"] == 2
    assert D(r.json()["unit_price"]) == D("10.00")


def test_add_same_product_accumulates(client, cust, product, shop, stocked):
    add(client, cust[1], product, shop, 2)
    r = add(client, cust[1], product, shop, 3)
    assert r.json()["quantity"] == 5


def test_add_product_not_sold_in_shop(client, cust, product, shop):
    # no stock row exists
    assert add(client, cust[1], product, shop).status_code == 404


def test_cart_cannot_mix_shops(client, db, cust, product, shop, stocked):
    other = shops(local="Shop B")
    db.add(other)
    db.commit()
    db.add(stock(object_id=product.id, shop_id=other.id, quantity=5))
    db.commit()
    add(client, cust[1], product, shop)
    assert add(client, cust[1], product, other).status_code == 409


def test_view_cart_total(client, cust, product, shop, stocked):
    add(client, cust[1], product, shop, 3)
    r = client.get("/orders/cart", headers=cust[1])
    assert r.status_code == 200
    assert D(r.json()["total"]) == D("30.00")
    assert r.json()["status"] == "cart"


def test_checkout_reduces_stock(client, db, cust, product, shop, stocked):
    add(client, cust[1], product, shop, 3)
    r = client.post("/orders/cart/checkout", headers=cust[1])
    assert r.status_code == 200
    assert r.json()["status"] == "ordered"
    assert D(r.json()["total"]) == D("30.00")
    db.refresh(stocked)
    assert stocked.quantity == 7


def test_checkout_without_cart(client, cust):
    assert client.post("/orders/cart/checkout", headers=cust[1]).status_code == 404


def test_checkout_insufficient_stock(client, db, cust, product, shop, stocked):
    add(client, cust[1], product, shop, 11)
    r = client.post("/orders/cart/checkout", headers=cust[1])
    assert r.status_code == 409
    db.refresh(stocked)
    assert stocked.quantity == 10
    # the cart must still be open
    assert client.get("/orders/cart", headers=cust[1]).status_code == 200


def test_cancel_restores_stock(client, db, cust, product, shop, stocked):
    add(client, cust[1], product, shop, 4)
    oid = client.post("/orders/cart/checkout", headers=cust[1]).json()["order_id"]
    db.refresh(stocked)
    assert stocked.quantity == 6
    r = client.post(f"/orders/{oid}/cancel", headers=cust[1])
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
    db.refresh(stocked)
    assert stocked.quantity == 10

def test_cancel_twice_is_rejected(client, cust, product, shop, stocked):
    add(client, cust[1], product, shop)
    oid = client.post("/orders/cart/checkout", headers=cust[1]).json()["order_id"]
    client.post(f"/orders/{oid}/cancel", headers=cust[1])
    assert client.post(f"/orders/{oid}/cancel", headers=cust[1]).status_code == 409


def test_cannot_cancel_other_customers_order(client, cust, cust2, product, shop, stocked):
    add(client, cust[1], product, shop)
    oid = client.post("/orders/cart/checkout", headers=cust[1]).json()["order_id"]
    assert client.post(f"/orders/{oid}/cancel", headers=cust2[1]).status_code == 404


def test_cannot_cancel_open_cart(client, cust, product, shop, stocked):
    oid = add(client, cust[1], product, shop).json()["order_id"]
    assert client.post(f"/orders/{oid}/cancel", headers=cust[1]).status_code == 409


def test_removing_last_item_deletes_cart(client, cust, product, shop, stocked):
    add(client, cust[1], product, shop)
    assert client.delete(f"/orders/cart/items/{product.id}", headers=cust[1]).status_code == 204
    assert client.get("/orders/cart", headers=cust[1]).status_code == 404


def test_remove_item_not_in_cart(client, cust, product, shop, stocked):
    add(client, cust[1], product, shop)
    assert client.delete("/orders/cart/items/99999", headers=cust[1]).status_code == 404
