from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from src.services.recipes.database_connection import create_tables
from src.services.recipes.router import router
from dotenv import load_dotenv
load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Prepare the database before accepting requests."""

    # Runs when the application starts.
    create_tables()

    # Allow the application to run and receive requests.
    yield

    # Any shutdown cleanup would go after yield.


app = FastAPI(
    title="Barflow Recipe Service",
    lifespan=lifespan,
)

app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)