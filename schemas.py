from typing import Literal

from pydantic import BaseModel,EmailStr, Field,ConfigDict , field_validator
from datetime import datetime
from decimal import Decimal

class client_register_input(BaseModel):
    email:EmailStr
    phone_number:str
    password:str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def check_password(cls,value):
        if len(value.encode("utf-8"))>72 : 
            raise ValueError("password cant exceed 72 bytes")
        return value


class client_register_output(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    email:EmailStr
    phone_number:str
    id:int
    creation_date:datetime

class client_login_input(BaseModel):
    email:EmailStr
    password:str

class client_login_output(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    email:EmailStr

class worker_register_input(BaseModel):
    email:EmailStr
    phone_number:str
    password:str
    name:str
    shop_id:int
    boss_id:int | None
    job:Literal["manager" , "worker" , "president"]
    salary:Decimal
    @field_validator("salary")
    @classmethod
    def check_salary(cls,value):
        if len(value)<0:
            raise ValueError("salary can't be NULL")

    @field_validator("password")
    @classmethod
    def check_password(cls,value):
        if len(value.encode("utf-8"))>72 : 
            raise ValueError("password cant exceed 72 bytes")
        return value


class worker_register_output(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:int
    email:EmailStr
    phone_number:str
    name:str
    shop_id:int | None
    job:str
    salary:Decimal | None
    creation_date:datetime

class worker_login(BaseModel):
    email:EmailStr
    password:str
class shop(BaseModel):
    id : int
    local : str

class vendor(BaseModel):
    id : int
    name:str
    email:EmailStr
    phone_number:str

class product(BaseModel):
    id : int
    name:str
    category:str
    price:Decimal = Field(max_digits=10, decimal_places=2)
    cost:Decimal = Field(max_digits=10, decimal_places=2)


class add_object_to_stock(BaseModel):
    id : int
    name:str
    category:str
    price:Decimal= Field(max_digits=10, decimal_places=2)
    cost:Decimal= Field(max_digits=10, decimal_places=2)
    shop_id:int
    quantity:int=0

class order(BaseModel):
    customer_email:EmailStr
    object_name:str
    quantity:int=Field(gt=0)
