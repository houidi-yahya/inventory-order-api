from fastapi import APIRouter , HTTPException , Depends 
from database import get_db 
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from models import shops
from schemas import shop
from routes.security import  require_role

router=APIRouter(prefix="/shops")


@router.post("/create_shop",status_code=201)
def create_shop(shop:shop,db:Session=Depends(get_db),current_user:dict=Depends(require_role("manager","president"))):
    shp=shops(
        local=shop.local,
        manager_id=current_user["id"],
    )
    try:
        db.add(shp)
        db.commit()
        db.refresh(shp)
        return shp
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=409,detail="shop already exist")


@router.get("/list_shops")
def list_shops(db:Session=Depends(get_db),current_user:dict=Depends(require_role("manager","president"))):
    return db.scalars(select(shops)).all()