from fastapi import FastAPI
from routes import auth_client, auth_worker, products, shops, vendors , link , orders , stats
app=FastAPI()

app.include_router(products.router)
app.include_router(shops.router)
app.include_router(vendors.router)
app.include_router(auth_worker.router)
app.include_router(auth_client.router)
app.include_router(link.router)
app.include_router(orders.router)
app.include_router(stats.router)
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)