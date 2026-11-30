from fastapi import APIRouter , HTTPException , Depends , Header
from sqlalchemy import select
from database import get_db , get_env
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import bcrypt
from dotenv import load_dotenv
from models import customers
from datetime import datetime,timedelta,timezone
from schemas import client_login_output, client_register_input, client_register_output,client_login_input
import jwt 
from routes.security import get_current_user, verify_password , SECRET_KEY , create_access_token , require_role
router=APIRouter(prefix="/auth_client")

@router.post("/register",status_code=201,response_model=client_register_output)
def register_customer(user_info:client_register_input,db: Session = Depends(get_db),current_user: dict =Depends(require_role('president'))): 
    try : 
        hashed_password=bcrypt.hashpw(
            user_info.password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode()
        client=customers(
            email=user_info.email,
            hashed_pass=hashed_password,
            phone_number=user_info.phone_number
        )
        db.add(client)
        db.commit()
        db.refresh(client)
        return client
    except IntegrityError : 
        db.rollback()
        raise HTTPException(status_code=409,detail="email already exist")
    except Exception:
        db.rollback()
        raise 


@router.post("/login_customer",status_code=200)
def login_customer(user_info:client_login_input,db:Session=Depends(get_db)):
    statement = select(customers).where(customers.email == user_info.email)
    customer =  db.scalar(statement)
    if customer is None or not verify_password(user_info.password,customer.hashed_pass):
        raise HTTPException(status_code=401,detail="wrong user information")
    token = create_access_token(customer.id, "customer")
    return {"access_token": token, "token_type": "bearer"}

