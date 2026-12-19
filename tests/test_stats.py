from decimal import Decimal
from models import customers, orders, order_items


def _order(db, shop, product, status, qty=2, price="10.00"):
    c = db.query(customers).first()
    if c is None:
        c = customers(email="c@test.com", hashed_pass="x", phone_number="1")
        db.add(c)
        db.flush()
    o = orders(customer_id=c.id, shop_id=shop.id, status=status)
    db.add(o)
    db.flush()
    db.add(order_items(order_id=o.id, object_id=product.id,
                       quantity=qty, unit_price=Decimal(price)))
    db.commit()


def test_stats_require_auth(client):
    assert client.get("/stats/shops").status_code == 401


def test_stats_forbidden_for_worker(client, worker_headers):
    assert client.get("/stats/shops", headers=worker_headers).status_code == 403


def test_only_ordered_and_done_are_counted(client, db, shop, product, president_headers):
    _order(db, shop, product, "ordered")
    _order(db, shop, product, "done")
    _order(db, shop, product, "cancelled")
    _order(db, shop, product, "cart")  # second cart for same customer is blocked, see below
    r = client.get("/stats/shops", headers=president_headers)
    assert r.status_code == 200
    row = r.json()[0]
    assert row["orders"] == 2
    assert row["units"] == 4
    assert Decimal(str(row["revenue"])) == Decimal("40.00")


def test_best_shop_404_without_sales(client, shop, president_headers):
    assert client.get("/stats/best-shop", headers=president_headers).status_code == 404


def test_search_products(client, product):
    r = client.get("/search/products", params={"q": "widg"})
    assert r.status_code == 200
    assert r.json()[0]["name"] == "Widget"


import pytest
from sqlalchemy.exc import IntegrityError


def test_one_cart_per_customer(db, shop, product):
    _order(db, shop, product, "cart")
    with pytest.raises(IntegrityError):
        _order(db, shop, product, "cart")


def test_best_product_per_shop(client, db, shop, product, president_headers):
    _order(db, shop, product, "done", qty=3)
    r = client.get("/stats/shops/best-products", headers=president_headers)
    assert r.status_code == 200
    assert r.json()[0]["product_id"] == product.id
    assert r.json()[0]["units"] == 3


def test_monthly(client, db, shop, product, president_headers):
    _order(db, shop, product, "ordered", qty=2)
    r = client.get("/stats/monthly", headers=president_headers)
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["units"] == 2
