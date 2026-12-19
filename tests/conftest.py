import os

# Must run before any app import. database.py builds the engine at import time,
# and load_dotenv() does not override variables that are already set.
os.environ["DB_NAME"] = "inventory_test"

import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from main import app
from models import workers, shops, products
from routes.security import create_access_token

# Safety guard: never run tests against a real database.
assert engine.url.database.endswith("_test"), "refusing to run on a non-test DB"


@pytest.fixture(scope="session", autouse=True)
def schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture()
def db():
    # Outer transaction. Route commits become savepoints and are rolled back at the end.
    conn = engine.connect()
    outer = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    outer.rollback()
    conn.close()


@pytest.fixture()
def client(db):
    def override():
        yield db
    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def _hash(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


@pytest.fixture()
def president(db):
    w = workers(name="boss", email="boss@test.com", hashed_pass=_hash("pw123456"),
                phone_number="000", job="president")
    db.add(w)
    db.commit()
    return w


@pytest.fixture()
def president_headers(president):
    token = create_access_token(president.id, "president")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def worker_headers(db):
    w = workers(name="w", email="w@test.com", hashed_pass=_hash("pw123456"),
                phone_number="000", job="worker")
    db.add(w)
    db.commit()
    return {"Authorization": f"Bearer {create_access_token(w.id, 'worker')}"}


@pytest.fixture()
def shop(db):
    s = shops(local="Shop A")
    db.add(s)
    db.commit()
    return s


@pytest.fixture()
def product(db):
    p = products(name="Widget", category="tools", cost=5, selling_price=10)
    db.add(p)
    db.commit()
    return p
