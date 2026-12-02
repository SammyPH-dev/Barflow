"""Application entry point for the Barflow orders service.

Creates the FastAPI application and registers the orders API routes.
"""

# Author: Jason

from fastapi import FastAPI

from .router import router as orders_router

app = FastAPI(title="Barflow order api")
app.include_router(orders_router)

