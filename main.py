from fastapi import FastAPI
from routes import auth_client ,auth_worker
app=FastAPI()
app.include_router(auth_worker.router)
app.include_router(auth_client.router)
