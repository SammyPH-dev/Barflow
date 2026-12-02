# Author: Jason

from fastapi import FastAPI

from services.discount.routes import router as discount_router

app = FastAPI(title="Barflow discount api")
app.include_router(discount_router)

#