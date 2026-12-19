from typing import Literal
from pydantic import BaseModel,EmailStr, Field,ConfigDict , field_validator ,model_validator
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

class worker_register_input(BaseModel):
    email: EmailStr
    phone_number: str
    password: str = Field(min_length=8)
    name: str
    shop_id: int | None = None
    boss_id: int | None = None
    job: Literal["manager", "worker", "president"]
    salary: Decimal

    @field_validator("salary")
    @classmethod
    def check_salary(cls, value):
        if value < 0:
            raise ValueError("salary can't be negative")
        return value

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("password cant exceed 72 bytes")
        return value

    @model_validator(mode="after")
    def check_shop(self):
        if self.job != "president" and self.shop_id is None:
            raise ValueError("shop_id is required for manager and worker")
        return self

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

class client_login(BaseModel):
    email:EmailStr
    password:str

class shop(BaseModel):
    local : str



class vendor(BaseModel):
    name:str
    email:EmailStr
    phone_number:str

class vendor_update(BaseModel):
    name:str | None=None
    email:EmailStr | None=None
    phone_number:str | None=None
    @field_validator("name", "email", "phone_number")
    @classmethod
    def no_null(cls, value):
        if value is None:
            raise ValueError("cannot be null")
        return value

class product(BaseModel):
    name:str
    category:str
    selling_price:Decimal = Field(max_digits=10, decimal_places=2)
    cost:Decimal = Field(max_digits=10, decimal_places=2)

class product_update(BaseModel):
    name: str | None = None
    category: str | None = None
    selling_price: Decimal | None = Field(None, max_digits=10, decimal_places=2)
    cost: Decimal | None = Field(None, max_digits=10, decimal_places=2)
    @field_validator("name", "category", "selling_price", "cost")
    @classmethod
    def no_null(cls, value):
        if value is None:
            raise ValueError("cannot be null")
        return value

class add_to_cart_input(BaseModel):
    product_id:int
    shop_id:int
    quantity:int
    
class order_item_out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    object_id: int
    quantity: int
    unit_price: Decimal


class order_detail(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    shop_id: int
    status: str
    creation_date: datetime
    items: list[order_item_out]
    total: Decimal    

class stock_input(BaseModel):
    quantity: int = Field(ge=0)

class product_vendor_output(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    vendor_id: int