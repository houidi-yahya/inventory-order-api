from fastapi import APIRouter , HTTPException , Depends 
from sqlalchemy import select
from database import get_db 
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import bcrypt
from models import customers
from schemas import client_register_input, client_register_output,client_login
from routes.security import  verify_password  , create_access_token , require_role
router=APIRouter(prefix="/auth_client")

@router.post("/register",status_code=201,response_model=client_register_output)
def register_customer(user_info:client_register_input,db: Session = Depends(get_db)):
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
def login_customer(user_info:client_login,db:Session=Depends(get_db)):
    statement = select(customers).where(customers.email == user_info.email)
    customer =  db.scalar(statement)
    if customer is None or not verify_password(user_info.password,customer.hashed_pass):
        raise HTTPException(status_code=401,detail="wrong user information")
    token = create_access_token(customer.id, "customer")
    return {"access_token": token, "token_type": "bearer"}

