# Author: Jason

from fastapi import FastAPI

from services.orders.router import router as orders_router

app = FastAPI(title="Barflow order api")
app.include_router(orders_router)

