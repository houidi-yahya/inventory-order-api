import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase
import dotenv

dotenv.load_dotenv()

def get_env(name):
    try:
        return os.environ[name]
    except KeyError:
        raise RuntimeError(f"{name} is missing")


host=get_env("DB_HOST")
password=get_env("DB_PASSWORD")
dbname=get_env("DB_NAME")
user=get_env("DB_USER")

engine = create_engine(f"postgresql+psycopg://{user}:{password}@{host}:5432/{dbname}")
class Base(DeclarativeBase):
    pass
