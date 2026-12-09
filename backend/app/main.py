from fastapi import FastAPI

from app.api.routers.auth import router as auth_router
from app.api.routers.catalog import router as catalog_router
from app.api.routers.health import router as health_router
from app.api.routers.mistakes import router as mistakes_router

app = FastAPI(title="OopsBook API")
app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(health_router)
app.include_router(mistakes_router)
