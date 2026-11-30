from fastapi import FastAPI
from routes import auth_client
from routes import auth_worker
app=FastAPI()
app.include_router(auth_worker)
app.include_router(auth_client)
