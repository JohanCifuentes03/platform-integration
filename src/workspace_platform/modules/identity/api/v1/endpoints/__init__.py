"""
Identity API Endpoints

Re-exports all endpoint routers.
"""
from .oauth import router as oauth_router
from .accounts import router as accounts_router
from .integrations import router as integrations_router
from .tenants import router as tenants_router

__all__ = [
    "oauth_router",
    "accounts_router",
    "integrations_router",
    "tenants_router",
]
