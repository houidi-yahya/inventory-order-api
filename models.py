from sqlalchemy.orm import Mapped , mapped_column
from sqlalchemy import DateTime, func , String , ForeignKey ,CheckConstraint,PrimaryKeyConstraint,Numeric,Index,text
from database import Base
from datetime import datetime
from decimal import Decimal

class customers(Base):
    __tablename__ = "customers"

    id : Mapped[int] = mapped_column(primary_key = True)
    email : Mapped[str] = mapped_column(String(50),unique=True)
    hashed_pass:Mapped[str] = mapped_column(String(500))
    phone_number : Mapped[str] = mapped_column(String(100))
    creation_date : Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

class workers(Base): 
    __tablename__ = "workers"

    id : Mapped[int] = mapped_column(primary_key = True)
    name : Mapped[str] = mapped_column(String(80))
    email : Mapped[str] = mapped_column(String(50),unique=True)
    hashed_pass:Mapped[str] = mapped_column(String(500))
    phone_number : Mapped[str] = mapped_column(String(100))
    creation_date : Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    shop_id: Mapped[int | None] = mapped_column(
    ForeignKey("shops.id", name="fk_workers_shop"),
    nullable=True,default=None
    )

    boss_id: Mapped[int | None] = mapped_column(
    ForeignKey("workers.id", ondelete="SET NULL", name="fk_workers_boss"),
    nullable=True,default=None
    )
    job : Mapped[str] = mapped_column(nullable=False)
    salary : Mapped[Decimal | None] =mapped_column(Numeric(10,2),nullable=True)

    __table_args__ = (
        CheckConstraint("job in ('manager','president','worker')",name="valid_job"),
    )

class shops(Base):
    __tablename__="shops"
    id : Mapped[int] = mapped_column(primary_key = True)
    local : Mapped[str]= mapped_column(String(50))
    manager_id: Mapped[int | None] = mapped_column(
    ForeignKey(
        "workers.id",
        ondelete="SET NULL",
        name="fk_shops_manager",
        use_alter=True
    ),
    nullable=True
    )

class vendors(Base):
    __tablename__="vendors"
    id : Mapped[int] = mapped_column(primary_key = True)
    email : Mapped[str] = mapped_column(String(50),unique=True)
    name : Mapped[str] = mapped_column(String(50))
    phone_number : Mapped[str] = mapped_column(String(100))


class products(Base):
    __tablename__="products"
    id : Mapped[int] = mapped_column(primary_key = True)
    name : Mapped[str] = mapped_column(String(80))
    category : Mapped[str] = mapped_column(String(80))
    cost: Mapped[Decimal] =mapped_column(Numeric(10,2),nullable=False)
    selling_price: Mapped[Decimal] = mapped_column(Numeric(10,2),nullable=False)

    __table_args__=( CheckConstraint("selling_price>cost",name="valid_price"),)

class stock(Base):
    __tablename__="stock"

    object_id : Mapped[int] = mapped_column(ForeignKey("products.id"))
    shop_id : Mapped[int] = mapped_column(ForeignKey("shops.id"))
    quantity: Mapped[int] 

    __table_args__=(
        PrimaryKeyConstraint("object_id","shop_id"),
        CheckConstraint("quantity>=0",name="quantity_positive"),
    )

class products_vendors(Base):
    __tablename__="products_vendors"

    object_id : Mapped[int] = mapped_column(ForeignKey("products.id"))
    vendor_id : Mapped[int] = mapped_column(ForeignKey("vendors.id"))

    __table_args__=(
        PrimaryKeyConstraint("object_id","vendor_id"),
    )

class orders(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    shop_id: Mapped[int] = mapped_column(ForeignKey("shops.id"))
    status: Mapped[str] = mapped_column(String(20), server_default="cart")
    creation_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "status in ('cart','ordered','done','cancelled')",
            name="valid_status",
        ),
        Index(
            "one_cart_per_customer",
            "customer_id",
            unique=True,
            postgresql_where=text("status = 'cart'"),
        ),
    )

class order_items(Base):
    __tablename__="order_items"

    order_id : Mapped[int] = mapped_column(ForeignKey("orders.id"))
    object_id : Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity:Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10,2))

    __table_args__=(
        PrimaryKeyConstraint("order_id","object_id"),
        CheckConstraint("quantity >0",name="valid_quantity"),
    )
