"""
MCP API Router

Combines all MCP endpoint routers.
"""
from fastapi import APIRouter
from . import endpoints

router = APIRouter(prefix="/tools", tags=["tools"])

# Include all sub-routers
router.include_router(endpoints.services_router)
