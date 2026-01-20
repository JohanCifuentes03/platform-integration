"""
Tenant Endpoints

Handles tenant-related operations (list, get, delete).
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from workspace_platform.shared.database import get_db
from workspace_platform.modules.identity.domain.services.identity_service import IdentityService

router = APIRouter()


@router.get("/tenants")
async def list_tenants(db: AsyncSession = Depends(get_db)):
    """List all tenants."""
    service = IdentityService(db)
    tenants = await service.list_tenants()
    return {"tenants": tenants}


@router.get("/tenants/{tenant_id}")
async def get_tenant(tenant_id: str, db: AsyncSession = Depends(get_db)):
    """Get tenant details by ID or name."""
    service = IdentityService(db)
    return await service.get_tenant(tenant_id)


@router.delete("/tenants/{tenant_id}")
async def delete_tenant(tenant_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a tenant and all associated accounts/integrations."""
    service = IdentityService(db)
    return await service.delete_tenant(tenant_id)
