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
