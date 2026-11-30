from fastapi import APIRouter , HTTPException , Depends , Header
from database import get_db , get_env
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import bcrypt
from sqlalchemy import select
from dotenv import load_dotenv
from models import workers
from datetime import datetime , timezone , timedelta
from schemas import worker_register_input, worker_register_output , worker_login
from routes.security import get_current_user , verify_password , SECRET_KEY , create_access_token , require_role
import jwt
router=APIRouter(prefix="/auth_worker")

@router.post("/register_worker",status_code=201,response_model=worker_register_output)
def register_worker(user_info:worker_register_input,db:Session=Depends(get_db),current_user: dict =Depends(require_role('president'))) : 
    
    hashed_password=bcrypt.hashpw(
        user_info.password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode()
    worker=workers(
        email=user_info.email,
        hashed_pass=hashed_password,
        phone_number=user_info.phone_number,
        name=user_info.name,
        shop_id=user_info.shop_id,
        boss_id=user_info.boss_id,
        job=user_info.job,
        salary=user_info.salary,
    )
    try:
        db.add(worker)
        db.commit()
        db.refresh(worker)
        return worker
    except IntegrityError as e:
        db.rollback()
        name = getattr(e.orig.diag, "constraint_name", None)
        if name == "workers_email_key":
            raise HTTPException(status_code=409, detail="email already exists")
        if name == "fk_workers_shop":
            raise HTTPException(status_code=404, detail="shop does not exist")
        if name == "fk_workers_boss":
            raise HTTPException(status_code=404, detail="boss does not exist")
        raise HTTPException(status_code=409, detail="database constraint conflict") 


@router.post("/login_worker")
def login_worker(user_info:worker_login,db:Session=Depends(get_db)):
    statement = select(workers).where(workers.email == user_info.email)
    worker = db.scalar(statement)
    if worker is None or not verify_password(user_info.password,worker.hashed_pass):
        raise HTTPException(status_code=401,detail="wrong user information")
    
    token = create_access_token(worker.id, worker.job)
    return {"access_token" : token , "token_type" : "bearer"}
    
