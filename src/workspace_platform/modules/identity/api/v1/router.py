"""
Identity API Router

Combines all identity endpoint routers.
"""
from fastapi import APIRouter
from . import endpoints

router = APIRouter(prefix="/identity", tags=["identity"])

# Include all sub-routers
router.include_router(endpoints.oauth_router)
router.include_router(endpoints.accounts_router)
router.include_router(endpoints.integrations_router)
router.include_router(endpoints.tenants_router)
