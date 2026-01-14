# API v1 package
from .routes import router as main_router
from .callback import router as callback_router
from .tools_routes import router as tools_router

# Combine routers
from fastapi import APIRouter
router = APIRouter()
router.include_router(main_router)
router.include_router(callback_router)
router.include_router(tools_router)

__all__ = ["router"]

