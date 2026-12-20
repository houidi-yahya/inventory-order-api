# Inventory & Order Management System

A full-stack inventory and order management application built around a REST API. The system manages multiple shops belonging to one company, including products, stock, vendors, workers, customers, and orders.

The project focuses on backend engineering concepts such as relational database design, authentication and authorization, transaction management, concurrency control, and automated testing.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Database Design](#database-design)
- [Key Technical Decisions](#key-technical-decisions)
- [API Overview](#api-overview)
- [Getting Started](#getting-started)
- [Docker Setup](#docker-setup)
- [Database Migrations](#database-migrations)
- [Running Tests](#running-tests)
- [Continuous Integration](#continuous-integration)
- [Project Structure](#project-structure)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)

---

## Overview

The application models a company operating multiple physical shops.

Each shop maintains its own inventory, while customers can browse products, select a shop, build a cart, and place orders for collection.

The system provides different access levels for company administrators, shop managers, employees, and customers.

The backend exposes a REST API built with FastAPI, while the frontend provides an interface for interacting with the system.

**Project status:** Learning and portfolio project. Not intended for production use.

---

## Features

### Inventory Management
- Create and manage products.
- Manage multiple shops.
- Track stock quantities independently for each shop.
- Associate products with vendors.
- Manage product-vendor relationships.
- Enforce database constraints on inventory data.

### Order Management
- Add and remove items from a shopping cart.
- Update item quantities.
- Retrieve cart contents.
- Checkout and create orders.
- Cancel existing orders.
- Track order statuses.
- Preserve historical item prices.

### Authentication & Authorization
- JWT-based authentication.
- Password hashing with bcrypt.
- Separate authentication flows for workers and customers.
- Role-based access control.
- Protected endpoints based on user permissions.
- Restricted access to company-wide statistics.

### Statistics
- Shop sales statistics.
- Best-performing shop.
- Best-selling products by shop.
- Monthly sales statistics.

### Additional Features
- Product search.
- Database migrations with Alembic.
- Automated tests with pytest.
- Containerized application using Docker.
- Continuous integration with GitHub Actions.

---

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Main programming language |
| FastAPI | REST API framework |
| SQLAlchemy 2.x | ORM and database queries |
| PostgreSQL | Relational database |
| Alembic | Database migrations |
| PyJWT | JWT authentication |
| bcrypt | Password hashing |
| Pydantic | Request and response validation |
| pytest | Automated testing |
| Docker | Application containerization |
| Docker Compose | Local service orchestration |
| GitHub Actions | Continuous integration |
| HTML, CSS, JavaScript | Frontend |

---

## Architecture

The application follows a straightforward API-based architecture.

The frontend communicates with the FastAPI backend through HTTP requests. The backend validates requests, applies business rules, interacts with PostgreSQL through SQLAlchemy, and returns structured responses.

### Request Flow

```text
Frontend
   |
   | HTTP Request
   v
FastAPI
   |
   | Authentication / Authorization
   v
Route Handlers
   |
   | Business Logic
   v
SQLAlchemy
   |
   v
PostgreSQL
   |
   v
HTTP Response
   |
   v
Frontend
```

Route handlers currently contain most of the business logic. A separate service layer has not yet been introduced.

### Project Structure

```text
inventory-order-api/
│
├── .github/
│   └── workflows/
│
├── alembic/
│   └── versions/
│
├── frontend/
│
├── routes/
│
├── tests/
│
├── main.py
├── models.py
├── schemas.py
├── database.py
│
├── create_president.py
│
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
│
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
│
└── README.md
```

---

## Database Design

PostgreSQL is used to maintain relational integrity and enforce important business rules.

The main entities include:

- **Workers:** Employees, managers, and company administrators.
- **Customers:** Customer accounts.
- **Shops:** Physical stores belonging to the company.
- **Products:** Product catalog.
- **Vendors:** Product suppliers.
- **Shop Stock:** Product quantities available at each shop.
- **Orders:** Customer orders and shopping carts.
- **Order Items:** Products and quantities associated with an order.

### User Roles

| Role | Permissions |
|---|---|
| Worker | Access to permitted shop operations |
| Manager | Management responsibilities for an assigned shop |
| President | Company-wide management and statistics |
| Customer | Manage personal cart and orders |

Workers and customers are stored in separate database tables because they represent different account types with different permissions and responsibilities.

### Order Lifecycle

An order follows this lifecycle:

```text
Cart → Ordered → Done
          |
          v
       Cancelled
```

A cart is represented by an order with the `cart` status rather than a separate cart table.

Each order belongs to one shop. Customers cannot combine products from different shops in the same order.

### Inventory and Concurrency

Stock is deducted during checkout rather than when products are added to a cart.

To prevent concurrent transactions from selling the same remaining stock, checkout and cancellation operations use PostgreSQL row-level locking through `SELECT ... FOR UPDATE`.

Stock rows are processed in a consistent product ID order to reduce the possibility of deadlocks.

---

## Key Technical Decisions

### SQLAlchemy Instead of Raw SQL Everywhere

SQLAlchemy provides an ORM and SQL expression API for working with relational data while retaining the ability to write explicit database queries when needed.

### Alembic Instead of `create_all()`

Alembic tracks database schema changes through versioned migrations.

This allows the database structure to evolve without recreating the entire database whenever a model changes.

### Separate Worker and Customer Tables

Workers and customers have different responsibilities and authorization rules.

Separating them avoids mixing staff permissions with customer account permissions.

### Price Snapshots in Order Items

The product price is copied into the order item when it is added and refreshed at checkout.

This preserves the historical price of completed orders even if the product's current price changes later.

### Row-Level Locking During Checkout

Stock updates must be safe when multiple customers attempt to purchase the same product simultaneously.

Row-level locking ensures that competing transactions cannot independently sell the same available units.

### Synchronous Route Handlers

The API currently uses synchronous database operations and route handlers.

This was a deliberate choice to keep the implementation straightforward while learning FastAPI and SQLAlchemy.

---

## API Overview

The API is organized into several functional areas.

| Area | Main Routes | Description |
|---|---|---|
| Authentication | `/auth_worker/*` | Worker authentication |
| Authentication | `/auth_client/*` | Customer authentication |
| Products | `/products` | Product management |
| Shops | `/shops` | Shop management |
| Vendors | `/vendors` | Vendor management |
| Stock | `/link/*` | Stock and vendor relationships |
| Orders | `/orders/*` | Cart and order operations |
| Statistics | `/stats/*` | Company-wide sales statistics |
| Search | `/search/products` | Product search |

### API Documentation

FastAPI automatically generates interactive API documentation.

After starting the application, access:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## Getting Started

### Prerequisites

Make sure you have the following installed:

- Python 3.12+
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/houidi-yahya/inventory-order-api.git

cd inventory-order-api
```

### 2. Create a Virtual Environment

```bash
python -m venv venv

source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and provide the required database credentials and application configuration.

### 5. Create the Database

```bash
createdb inventory
```

Alternatively, create the database using your PostgreSQL administration tool.

### 6. Apply Database Migrations

```bash
alembic upgrade head
```

### 7. Create the Initial Administrator

```bash
python create_president.py
```

This script creates the initial president account. It refuses to create another president if one already exists.

### 8. Start the API

```bash
uvicorn main:app --reload
```

The API will be available at:

`http://localhost:8000`

---

## Docker Setup

Docker Compose can be used to start the API and PostgreSQL without manually configuring a local database server.

### Prerequisites

- Docker
- Docker Compose

### 1. Configure Environment Variables

Create your `.env` file using the provided example:

```bash
cp .env.example .env
```

Configure the database variables before starting the containers.

### 2. Start the Application

```bash
docker compose up --build
```

Docker Compose starts:

- A PostgreSQL database.
- The FastAPI application.

The API container waits for the database health check before starting.

Database migrations are applied automatically when the API container starts.

### 3. Access the API

`http://localhost:8000/docs`

### 4. Stop the Application

```bash
docker compose down
```

To remove the persisted database volume as well:

```bash
docker compose down -v
```

**Warning:** Removing the volume deletes the database data.

---

## Database Migrations

Alembic is used to manage database schema changes.

To generate a migration after modifying SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe your change"
```

Review the generated migration before applying it.

Apply migrations:

```bash
alembic upgrade head
```

Check the current migration version:

```bash
alembic current
```

View migration history:

```bash
alembic history
```

---

## Running Tests

The project uses pytest for automated testing.

Tests use a separate PostgreSQL database named `inventory_test`.

The test configuration checks that the database name ends with `_test` to prevent accidental execution against the development database.

Tests run inside database transactions that are rolled back, helping isolate individual test cases.

### 1. Create the Test Database

```bash
createdb inventory_test
```

### 2. Install Development Dependencies

```bash
pip install -r requirements-dev.txt
```

### 3. Run the Test Suite

```bash
pytest -v
```

---

## Continuous Integration

GitHub Actions is used to automate project checks.

The CI workflow is located in:

```text
.github/workflows/
```

The workflow runs automated checks when the configured GitHub events occur.

This helps detect regressions and verify changes before they are merged.

---

## Known Limitations

This project is still under development. Some areas require further work:

- **Architecture:** Business logic is currently located inside route handlers. A dedicated service layer would improve separation of concerns.
- **Authentication:** Refresh tokens and token revocation are not implemented.
- **Database safety:** Some edge cases and transaction boundaries require further review.
- **Stock validation:** Stock availability is checked during checkout, not when adding items to a cart.
- **Testing:** Test coverage does not yet cover every route and business scenario.
- **Migration testing:** The test suite currently creates its schema using SQLAlchemy `create_all()` rather than testing the Alembic migration process.
- **Deployment:** Production deployment, HTTPS configuration, and operational monitoring have not been completed.

---

## Future Improvements

Potential improvements include:

- Introduce a service layer to separate business logic from HTTP handling.
- Expand test coverage across all endpoints.
- Add tests for database migrations.
- Implement refresh tokens and token revocation.
- Improve error handling and transaction management.
- Add more comprehensive stock validation.
- Implement production deployment with HTTPS.
- Improve frontend functionality and user experience.

---

## License

This project is available under the MIT License.

