from contextlib import asynccontextmanager
from fastapi import FastAPI
from .database_connection import create_tables
from .router import router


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