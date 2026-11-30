from contextlib import asynccontextmanager

from fastapi import FastAPI

from configs.logger import setup_logging
from database.connection import connect, disconnect
from errors.handlers import register_error_handlers
from routes import admin
from routes.security import get_auth_service

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect()
    yield
    await get_auth_service().provider.close()
    await disconnect()


app = FastAPI(
    title="FastAPI Service Template",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
register_error_handlers(app)
app.include_router(admin.router)


@app.get("/")
def root():
    return {"message": "FastAPI Service Template is running"}


@app.get("/health")
def health():
    return {"status": "ok"}
