from fastapi import APIRouter , HTTPException , Depends 
from decimal import Decimal
from database import get_db 
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from models import order_items,orders , products , stock
from sqlalchemy import select, delete, func
from schemas import add_to_cart_input, order_detail
from routes.security import require_role
router=APIRouter(prefix="/orders")


def _open_cart(db: Session, customer_id: int):
    return db.scalar(
        select(orders).where(
            orders.customer_id == customer_id,
            orders.status == "cart",
        )
    )

@router.post("/cart/items", status_code=201)
def add_to_cart(data: add_to_cart_input,db: Session = Depends(get_db),current_user: dict = Depends(require_role("customer")),):
    customer_id = current_user["id"]
    product = db.get(products, data.product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="product not found")
    if db.get(stock, (data.product_id, data.shop_id)) is None:
        raise HTTPException(status_code=404, detail="product not sold in this shop")
    cart = _open_cart(db, customer_id)
    if cart is None:
        cart = orders(customer_id=customer_id, shop_id=data.shop_id, status="cart")
        db.add(cart)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            cart = _open_cart(db, customer_id)
            if cart is None:
                raise HTTPException(status_code=500, detail="could not create cart")
    if cart.shop_id != data.shop_id:
        raise HTTPException(
            status_code=409,
            detail="cart belongs to another shop, checkout or empty it first",
        )
    item = db.get(order_items, (cart.id, data.product_id))
    if item is None:
        item = order_items(
            order_id=cart.id,
            object_id=data.product_id,
            quantity=data.quantity,
            unit_price=product.selling_price,
        )
        db.add(item)
    else:
        item.quantity += data.quantity
        item.unit_price = product.selling_price

    db.commit()
    return {
        "order_id": cart.id,
        "object_id": data.product_id,
        "quantity": item.quantity,
        "unit_price": item.unit_price,
    }


def _lock_stock(db: Session, product_id: int, shop_id: int):
    return db.scalar(
        select(stock)
        .where(stock.object_id == product_id, stock.shop_id == shop_id)
        .with_for_update()
    )


@router.post("/cart/checkout")
def checkout(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("customer")),
):
    cart = db.scalar(
        select(orders)
        .where(orders.customer_id == current_user["id"], orders.status == "cart")
        .with_for_update()
    )
    if cart is None:
        raise HTTPException(status_code=404, detail="no open cart")

    items = db.scalars(
        select(order_items)
        .where(order_items.order_id == cart.id)
        .order_by(order_items.object_id)
    ).all()
    if not items:
        raise HTTPException(status_code=409, detail="cart is empty")

    total = Decimal("0")
    for item in items:
        row = _lock_stock(db, item.object_id, cart.shop_id)
        if row is None or row.quantity < item.quantity:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail=f"not enough stock for product {item.object_id}",
            )
        row.quantity -= item.quantity
        item.unit_price = db.get(products, item.object_id).selling_price
        total += item.unit_price * item.quantity

    cart.status = "ordered"
    db.commit()
    return {"order_id": cart.id, "status": cart.status, "total": total}


@router.post("/{order_id}/cancel")
def cancel_order(order_id: int,db: Session = Depends(get_db),current_user: dict = Depends(require_role("customer")),):
    order = db.scalar(
        select(orders)
        .where(orders.id == order_id, orders.customer_id == current_user["id"])
        .with_for_update()
    )
    if order is None:
        raise HTTPException(status_code=404, detail="order not found")
    if order.status != "ordered":
        raise HTTPException(
            status_code=409, detail=f"cannot cancel an order with status {order.status}"
        )

    items = db.scalars(
        select(order_items)
        .where(order_items.order_id == order.id)
        .order_by(order_items.object_id)
    ).all()
    for item in items:
        row = _lock_stock(db, item.object_id, order.shop_id)
        if row is None:
            db.add(stock(object_id=item.object_id, shop_id=order.shop_id, quantity=item.quantity))
        else:
            row.quantity += item.quantity

    order.status = "cancelled"
    db.commit()
    return {"order_id": order.id, "status": order.status}


@router.get("/cart", response_model=order_detail)
def view_cart(db: Session = Depends(get_db),current_user: dict = Depends(require_role("customer")),):
    cart = _open_cart(db, current_user["id"])
    if cart is None:
        raise HTTPException(status_code=404, detail="no open cart")

    items = db.scalars(
        select(order_items)
        .where(order_items.order_id == cart.id)
        .order_by(order_items.object_id)
    ).all()
    total = sum((i.unit_price * i.quantity for i in items), Decimal("0"))
    return {
        "id": cart.id,
        "shop_id": cart.shop_id,
        "status": cart.status,
        "creation_date": cart.creation_date,
        "items": items,
        "total": total,
    }


@router.delete("/cart/items/{product_id}", status_code=204)
def remove_from_cart(product_id: int,db: Session = Depends(get_db),current_user: dict = Depends(require_role("customer")),):
    cart = db.scalar(
        select(orders)
        .where(orders.customer_id == current_user["id"], orders.status == "cart")
        .with_for_update()
    )
    if cart is None:
        raise HTTPException(status_code=404, detail="no open cart")

    result = db.execute(
        delete(order_items).where(
            order_items.order_id == cart.id,
            order_items.object_id == product_id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="item not in cart")

    left = db.scalar(
        select(func.count()).select_from(order_items).where(order_items.order_id == cart.id)
    )
    if left == 0:
        db.delete(cart)
    db.commit()