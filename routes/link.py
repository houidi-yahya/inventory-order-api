from fastapi import APIRouter , HTTPException , Depends 
from database import get_db 
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select,delete
from models import products,vendors,products_vendors ,stock,shops
from schemas import product_vendor_output , stock_input
from routes.security import  require_role

router=APIRouter(prefix="/link")

def _check_shop_access(shop_id: int, current_user: dict, db: Session) -> None:
    if current_user["role"] == "president":
        return
    shop = db.get(shops, shop_id)
    if shop is None:
        raise HTTPException(status_code=404, detail="shop not found")
    if shop.manager_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="not manager of this shop")

@router.post("/{product_id}/vendors/{vendor_id}", status_code=201)
def link_vendor(
    product_id: int,
    vendor_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("manager", "president")),):
    # 404 if product or vendor missing
    if db.get(products, product_id) is None:
        raise HTTPException(status_code=404, detail="product not found")
    if db.get(vendors, vendor_id) is None:
        raise HTTPException(status_code=404, detail="vendor not found")

    link = products_vendors(object_id=product_id, vendor_id=vendor_id)
    try:
        db.add(link)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="vendor already linked to product")
    return {"object_id": product_id, "vendor_id": vendor_id}


@router.delete("/{product_id}/vendors/{vendor_id}", status_code=204)
def unlink_vendor(
    product_id: int,
    vendor_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("manager", "president")),
):
    result = db.execute(
        delete(products_vendors).where(
            products_vendors.object_id == product_id,
            products_vendors.vendor_id == vendor_id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="link not found")
    db.commit()


@router.get("/{product_id}/vendors", response_model=list[product_vendor_output])
def list_product_vendors(product_id: int, db: Session = Depends(get_db)):
    if db.get(products, product_id) is None:
        raise HTTPException(status_code=404, detail="product not found")
    return db.scalars(
        select(products_vendors).where(products_vendors.object_id == product_id)
    ).all()

@router.post("/{product_id}/stock/{shop_id}", status_code=201)
def add_stock(
    product_id: int,
    shop_id: int,
    data: stock_input,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("manager", "president")),
):
    if db.get(products, product_id) is None:
        raise HTTPException(status_code=404, detail="product not found")
    _check_shop_access(shop_id, current_user, db)

    row = db.get(stock, (product_id, shop_id))
    if row is None:
        row = stock(object_id=product_id, shop_id=shop_id, quantity=data.quantity)
        db.add(row)
    else:
        row.quantity = data.quantity
    db.commit()
    db.refresh(row)
    return {"object_id": row.object_id, "shop_id": row.shop_id, "quantity": row.quantity}


@router.patch("/{product_id}/stock/{shop_id}")
def change_stock(
    product_id: int,
    shop_id: int,
    data: stock_input,            
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("manager", "president")),
):
    if db.get(products, product_id) is None:
        raise HTTPException(status_code=404, detail="product not found")
    _check_shop_access(shop_id, current_user, db)

    row = db.get(stock, (product_id, shop_id))
    if row is None:
        raise HTTPException(status_code=404, detail="stock row not found")
    row.quantity = data.quantity
    db.commit()
    db.refresh(row)
    return {"object_id": row.object_id, "shop_id": row.shop_id, "quantity": row.quantity}

@router.patch("/{product_id}/stock/{shop_id}")
def change_stock(
    product_id: int,
    shop_id: int,
    data: stock_input,            
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("manager", "president")),
):
    if db.get(products, product_id) is None:
        raise HTTPException(status_code=404, detail="product not found")
    _check_shop_access(shop_id, current_user, db)

    row = db.get(stock, (product_id, shop_id))
    if row is None:
        raise HTTPException(status_code=404, detail="stock row not found")
    row.quantity = data.quantity
    db.commit()
    db.refresh(row)
    return {"object_id": row.object_id, "shop_id": row.shop_id, "quantity": row.quantity}

@router.get("/{product_id}/stock/{shop_id}")
def get_stock(product_id: int, shop_id: int, db: Session = Depends(get_db)):
    row = db.get(stock, (product_id, shop_id))
    if row is None:
        raise HTTPException(status_code=404, detail="stock row not found")
    return {"object_id": row.object_id, "shop_id": row.shop_id, "quantity": row.quantity}

@router.get("/{product_id}/stock")
def list_stock_for_product(product_id: int, db: Session = Depends(get_db)):
    if db.get(products, product_id) is None:
        raise HTTPException(status_code=404, detail="product not found")
    return db.scalars(select(stock).where(stock.object_id == product_id)).all()

