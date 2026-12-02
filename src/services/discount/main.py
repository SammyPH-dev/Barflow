"""Application entry point for the Barflow discount service.

Creates the FastAPI application and registers the discount API routes.
"""

# Author: Jason

from fastapi import FastAPI

from services.discount.routes import router as discount_router

app = FastAPI(title="Barflow discount api")
app.include_router(discount_router)

#