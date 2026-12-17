from fastapi import APIRouter , HTTPException , Depends 
from database import get_db 
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError 
from sqlalchemy import select , update
from models import vendors
from schemas import vendor , vendor_update
from routes.security import  require_role

router=APIRouter(prefix="/vendors")


@router.post("/add_vendor",status_code=201)
def create_vendor(data:vendor,db:Session=Depends(get_db),current_user:dict=Depends(require_role("manager","president"))):
    vdr=vendors(
        name=data.name,
        email=data.email,
        phone_number=data.phone_number,
    )
    try:
        db.add(vdr)
        db.commit()
        db.refresh(vdr)
        return vdr
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=409,detail="vendor already exist")


@router.get("")
def list_vendors(db:Session=Depends(get_db),current_user:dict=Depends(require_role("manager","president"))):
    return db.scalars(select(vendors)).all()

@router.patch("/{vendor_id}")
def edit_vendor(data:vendor_update,vendor_id:int,db:Session=Depends(get_db),current_user=Depends(require_role("manager","president"))):

    try:
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            raise HTTPException(status_code=400, detail="nothing to update")
        result = db.execute(update(vendors).where(vendors.id == vendor_id).values(**changes).returning(vendors.id))
        if result.scalar_one_or_none() is None:
            raise HTTPException(status_code=404, detail="vendor not found")
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409 , detail="email already exists")
    return {"id": vendor_id, **changes}
