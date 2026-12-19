import pytest


def payload(**over):
    base = {
        "email": "new@test.com",
        "phone_number": "123",
        "password": "longenough1",
        "name": "New Worker",
        "shop_id": None,
        "job": "worker",
        "salary": "100.00",
    }
    base.update(over)
    return base


def test_register_rejects_short_password(client, shop, president_headers):
    r = client.post("/auth_worker/register_worker",
                    json=payload(shop_id=shop.id, password="short"),
                    headers=president_headers)
    assert r.status_code == 422


def test_register_rejects_password_over_72_bytes(client, shop, president_headers):
    r = client.post("/auth_worker/register_worker",
                    json=payload(shop_id=shop.id, password="a" * 73),
                    headers=president_headers)
    assert r.status_code == 422


def test_register_worker_ok(client, shop, president_headers):
    r = client.post("/auth_worker/register_worker",
                    json=payload(shop_id=shop.id),
                    headers=president_headers)
    assert r.status_code == 201


def test_worker_cannot_register_workers(client, shop, worker_headers):
    r = client.post("/auth_worker/register_worker",
                    json=payload(shop_id=shop.id),
                    headers=worker_headers)
    assert r.status_code == 403


def test_manager_cannot_create_manager(client, db, shop):
    from tests.conftest import _hash
    from models import workers
    from routes.security import create_access_token
    m = workers(name="m", email="m@test.com", hashed_pass=_hash("pw123456"),
                phone_number="1", job="manager", shop_id=shop.id)
    db.add(m)
    db.commit()
    h = {"Authorization": f"Bearer {create_access_token(m.id, 'manager')}"}
    r = client.post("/auth_worker/register_worker",
                    json=payload(shop_id=shop.id, job="manager"), headers=h)
    assert r.status_code == 403
