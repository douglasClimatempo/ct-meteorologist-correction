from fastapi import APIRouter

from app.api.routes import health, ingest, weather

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(ingest.router, tags=["ingest"])
api_router.include_router(weather.router, tags=["weather"])
