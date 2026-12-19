# Inventory and Order Management API

REST API for one company that runs several shops. It manages shops, products,
stock, vendors, workers, customers and orders.

Stack: FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL, JWT (PyJWT), bcrypt, pytest.

This is a learning and portfolio project. It is not production-ready. The
"Known limitations" section lists what is missing.

## Setup

    python -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env          # then edit the values
    createdb inventory            # or create the DB with your own role
    alembic upgrade head
    python create_president.py    # creates the first president account
    uvicorn main:app --reload

Interactive docs: http://127.0.0.1:8000/docs

## Tests

Tests use a separate database named `inventory_test`. The suite refuses to run
if the database name does not end with `_test`. Every test runs inside a
transaction that is rolled back, so tests do not affect each other.

    createdb inventory_test
    pip install -r requirements-dev.txt
    pytest -v

## Endpoints

| Area | Routes |
|---|---|
| Auth | `/auth_worker/*`, `/auth_client/*` |
| Catalog | `/products`, `/shops`, `/vendors`, `/link/*` (stock, vendors) |
| Orders (customer) | `/orders/cart/items`, `/orders/cart`, `/orders/cart/checkout`, `/orders/{id}/cancel` |
| Stats (president) | `/stats/shops`, `/stats/best-shop`, `/stats/shops/best-products`, `/stats/monthly` |
| Search | `/search/products?q=` |

## Design decisions

These are the decisions I made and the reasons I had at the time.

### Scope

One company with many shops. A customer picks a shop and collects the order
there. The project exists to practise backend design with a real relational
model, so most decisions favour correct data over features.

### Stack

- **FastAPI:** the most approachable Python web framework, with automatic
  validation and docs.
- **SQLAlchemy:** widely used in companies, so it is worth learning well.
- **PostgreSQL:** easy to host, and it supports the features I need (partial
  indexes, row locks, check constraints).
- **Alembic:** keeps a history of schema changes instead of rebuilding tables.
- Route handlers are synchronous. I did not choose this after comparing it with
  async. It was the simpler option while learning.

### Two separate user tables: `workers` and `customers`

A worker can be a president, a manager or a plain worker. A customer is a
different kind of person with different data and different permissions. I kept
them in separate tables so a customer account can never gain a staff role
through a data change. The role is written into the JWT at login, and each
route checks it with `require_role(...)`.

### Roles

| Role | Meaning |
|---|---|
| worker | Ordinary employee of a shop |
| manager | Responsible for one shop |
| president | Founder or top level. Sees company-wide statistics |
| customer | Separate table. Can only manage their own cart and orders |

The president is a role in the `workers` table, not a separate entity. If the
company needs another president, that worker gets the role.

### The president is created by a script

Every protected route needs a role, so the first privileged account cannot be
created through the API. `create_president.py` creates it once and refuses to
run if a president already exists.

### The cart is an order

A cart is an order that is still being prepared by the customer. I did not make
a separate cart table. The cart is an `orders` row with `status = 'cart'`.
Checkout changes the status to `ordered`.

Statuses are `cart`, `ordered`, `done`, `cancelled`. The database enforces this
with a check constraint, and a partial unique index allows only one open cart
per customer.

### One shop per order

An order is prepared in one shop and the customer collects it there. So a cart
cannot hold items from two shops. Adding an item from another shop returns 409.

### Price stored on the order item

`order_items.unit_price` copies the product price when the item is added and is
refreshed at checkout. The result is that the price of a finished order does not
change if the product price changes later, and revenue statistics stay correct.

### Stock changes at checkout, with row locks

Stock is reduced at checkout, not when an item is added to the cart. If it were
reduced at add time, a customer could fill a cart with everything in the shop
and leave, blocking everyone else.

At checkout and at cancel, the stock rows are read with `SELECT ... FOR UPDATE`.
This prevents two requests from selling the same last unit at the same time.
Items are processed in a fixed order (by product id) to avoid deadlocks.
Cancelling an `ordered` order returns the stock.

### Statistics

Only orders with status `ordered` or `done` count as sales. Statistics are
restricted to the president role.

### Authentication

Passwords are hashed with bcrypt. Login returns a JWT access token that
expires after 15 minutes. There is no refresh token yet, so a user must log in
again when it expires. Refresh tokens are planned for later.

## Known limitations

I know these are weak and I plan to work on them:

- Database integrity and transaction safety are not complete. Error handling
  and edge cases are not covered everywhere.
- Stock is not checked when an item is added to the cart, only at checkout. The
  cart view does not warn about low stock.
- No refresh tokens and no token revocation.
- The architecture is basic: route handlers contain business logic directly,
  with no service layer.
- Synchronous handlers only.
- Tests cover the stats and orders routes. Auth, products, shops, vendors and
  stock routes have no tests yet.
- Tests build the schema with `create_all`, so the Alembic migrations are not
  tested.

## Roadmap

- Tests for the remaining routes
- Docker and docker-compose
- CI with GitHub Actions
- Deployment on a VM with systemd, nginx and HTTPS
- A simple frontend
