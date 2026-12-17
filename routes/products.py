from fastapi import APIRouter , HTTPException , Depends 
from database import get_db 
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError 
from sqlalchemy import select , update , delete
from models import products
from schemas import product,product_update
from routes.security import  require_role

router=APIRouter(prefix="/products")


@router.post("/add_product",status_code=201)
def create_product(data:product,db:Session=Depends(get_db),current_user:dict=Depends(require_role("manager","president"))):
    item=products(
        name=data.name,
        category=data.category,
        selling_price=data.selling_price,
        cost=data.cost,
    )

    try:
        db.add(item)
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=409,detail="selling_price must be greater than cost")

@router.get("")
def list_products(db: Session = Depends(get_db)):
    return db.scalars(select(products)).all()

@router.patch("/{product_id}")
def edit_product(data:product_update,product_id:int,db:Session=Depends(get_db),current_user=Depends(require_role("manager","president"))):
    try :
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            raise HTTPException(status_code=400, detail="nothing to update")
        result = db.execute(
            update(products).where(products.id == product_id).values(**changes).returning(products.id)
        )
        if result.scalar_one_or_none() is None:
            raise HTTPException(status_code=404, detail="product not found")
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="selling_price must be greater than cost")    
    return {"id": product_id, **changes}

@router.delete("/{product_id}",status_code=204)
def delete_product(product_id:int,db:Session=Depends(get_db),current_user=Depends(require_role("manager","president"))):
    stmt = db.execute(delete(products).where(products.id == product_id))
    if stmt.rowcount == 0 : 
        raise HTTPException(status_code=404,detail="product not found")
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="product is referenced by stock/orders")
