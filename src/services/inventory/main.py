"""
Inventory Service Entry Point

This module creates the FastAPI application of the inventory service.
The API Gateway sends the inventory requests to this application.

Run it from the Barflow folder:
    python -m src.services.inventory.main

DATABASE_URL is read from the .env file at the root of the project
(ex: mysql+pymysql://user:password@host/database).

When the service starts, it connects to the database, creates the missing tables
and adds the default ingredients if there are none. If the database cannot be reached,
the service stops right away with the error, instead of failing on the first request.

Author: Zacchary Bedard-Chenier
Date: 22/11/2026
Version: 1.0
"""
from contextlib import asynccontextmanager

import uvicorn
from dotenv import find_dotenv, load_dotenv
from fastapi import FastAPI

from src.services.inventory import config, database_connection
from src.services.inventory.routers import router

# searches for the .env file from the folder the service is started in, going up to the parent folders
load_dotenv(find_dotenv(usecwd=True))


@asynccontextmanager
async def lifespan(app):
    # runs once when the service starts, before the first request
    database_connection.init_database()
    yield
    # runs once when the service stops: closes the open connections to the database
    database_connection.engine.dispose()


app = FastAPI(title='Barflow Inventory Service', lifespan=lifespan)

app.include_router(router)

if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=config.PORT)
