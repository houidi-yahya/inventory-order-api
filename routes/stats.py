from typing import Literal
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy import select, func, distinct, and_, literal_column
from sqlalchemy.orm import Session
from database import get_db
from models import products, shops, orders, order_items
from routes.security import require_role

router = APIRouter()
SOLD = ("ordered", "done")


@router.get("/search/products")
def search_products(
    q: str = Query(min_length=1, max_length=80),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = (
        select(products)
        .where(products.name.icontains(q, autoescape=True))
        .order_by(products.name, products.id)
        .limit(limit)
        .offset(offset)
    )
    return db.scalars(stmt).all()


def _shop_sales(db: Session) -> list[dict]:
    revenue = func.coalesce(func.sum(order_items.quantity * order_items.unit_price), 0)
    stmt = (
        select(
            shops.id.label("shop_id"),
            shops.local.label("shop"),
            func.count(distinct(orders.id)).label("orders"),
            func.coalesce(func.sum(order_items.quantity), 0).label("units"),
            revenue.label("revenue"),
        )
        .select_from(shops)
        .outerjoin(orders, and_(orders.shop_id == shops.id, orders.status.in_(SOLD)))
        .outerjoin(order_items, order_items.order_id == orders.id)
        .group_by(shops.id, shops.local)
        .order_by(revenue.desc(), shops.id)
    )
    return [
        {
            "shop_id": r.shop_id,
            "shop": r.shop,
            "orders": r.orders,
            "units": int(r.units),
            "revenue": r.revenue,
        }
        for r in db.execute(stmt)
    ]


@router.get("/stats/shops")
def sales_per_shop(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("president")),
):
    return _shop_sales(db)


@router.get("/stats/best-shop")
def best_shop(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("president")),
):
    rows = _shop_sales(db)
    if not rows or rows[0]["revenue"] == 0:
        raise HTTPException(status_code=404, detail="no sales yet")
    return rows[0]


@router.get("/stats/shops/best-products")
def best_product_per_shop(
    by: Literal["units", "revenue"] = "units",
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("president")),
):
    per_product = (
        select(
            orders.shop_id.label("shop_id"),
            order_items.object_id.label("product_id"),
            func.sum(order_items.quantity).label("units"),
            func.sum(order_items.quantity * order_items.unit_price).label("revenue"),
        )
        .select_from(orders)
        .join(order_items, order_items.order_id == orders.id)
        .where(orders.status.in_(SOLD))
        .group_by(orders.shop_id, order_items.object_id)
        .subquery()
    )
    metric = per_product.c.units if by == "units" else per_product.c.revenue
    ranked = select(
        per_product,
        func.row_number()
        .over(
            partition_by=per_product.c.shop_id,
            order_by=(metric.desc(), per_product.c.product_id),
        )
        .label("rnk"),
    ).subquery()

    stmt = (
        select(
            shops.id.label("shop_id"),
            shops.local.label("shop"),
            products.id.label("product_id"),
            products.name.label("product"),
            ranked.c.units,
            ranked.c.revenue,
        )
        .select_from(ranked)
        .join(shops, shops.id == ranked.c.shop_id)
        .join(products, products.id == ranked.c.product_id)
        .where(ranked.c.rnk == 1)
        .order_by(shops.id)
    )
    return [
        {
            "shop_id": r.shop_id,
            "shop": r.shop,
            "product_id": r.product_id,
            "product": r.product,
            "units": int(r.units),
            "revenue": r.revenue,
        }
        for r in db.execute(stmt)
    ]


@router.get("/stats/monthly")
def sales_per_month(
    shop_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("president")),
):
    month = func.date_trunc(literal_column("'month'"), orders.creation_date)
    stmt = (
        select(
            month.label("month"),
            func.count(distinct(orders.id)).label("orders"),
            func.sum(order_items.quantity).label("units"),
            func.sum(order_items.quantity * order_items.unit_price).label("revenue"),
        )
        .select_from(orders)
        .join(order_items, order_items.order_id == orders.id)
        .where(orders.status.in_(SOLD))
    )
    if shop_id is not None:
        stmt = stmt.where(orders.shop_id == shop_id)
    stmt = stmt.group_by(month).order_by(month)
    return [
        {
            "month": r.month.strftime("%Y-%m"),
            "orders": r.orders,
            "units": int(r.units),
            "revenue": r.revenue,
        }
        for r in db.execute(stmt)
    ]