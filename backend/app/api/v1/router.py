from fastapi import APIRouter

from app.api.v1 import conversations, health, setup, users

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(setup.router)
api_router.include_router(users.router)
api_router.include_router(conversations.router)
