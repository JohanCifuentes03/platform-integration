"""
Tenant Service

Business logic for Tenant management.
"""
from typing import Dict, List, Any

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.infrastructure.repositories import (
    TenantRepository,
    AccountRepository,
)

logger = get_logger(__name__)


class TenantService:
    """Service for managing tenants."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.tenant_repo = TenantRepository(db)
        self.account_repo = AccountRepository(db)
    
    async def list_tenants(self) -> List[Dict[str, Any]]:
        """Get all tenants"""
        tenants = await self.tenant_repo.get_all()
        return [
            {
                "id": str(t.id),
                "name": t.name,
                "created_at": t.created_at,
                "is_active": t.is_active
            }
            for t in tenants
        ]
    
    async def get_tenant(self, tenant_id: str) -> Dict[str, Any]:
        """Get tenant by ID or name with account count"""
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            tenant = await self.tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        accounts = await self.account_repo.get_by_tenant(tenant.id)
        
        return {
            "id": tenant.id,
            "name": tenant.name,
            "created_at": tenant.created_at,
            "is_active": tenant.is_active,
            "accounts_count": len(accounts)
        }
    
    async def delete_tenant(self, tenant_id: str) -> Dict[str, str]:
        """Delete a tenant and all associated data"""
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            tenant = await self.tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        success = await self.tenant_repo.delete(tenant.id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete tenant")
        
        logger.info(f"Deleted tenant: {tenant_id}")
        return {"message": f"Tenant {tenant_id} deleted"}
