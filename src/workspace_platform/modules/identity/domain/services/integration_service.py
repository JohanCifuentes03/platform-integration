"""
Integration Service

Business logic for Integration management.
"""
import os
from typing import Dict, List, Any

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.infrastructure.repositories import (
    TenantRepository,
    AccountRepository,
    IntegrationRepository,
)

logger = get_logger(__name__)


class IntegrationService:
    """Service for managing integrations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.tenant_repo = TenantRepository(db)
        self.account_repo = AccountRepository(db)
        self.integration_repo = IntegrationRepository(db)
    
    async def list_integrations(self, tenant_id: str) -> List[Dict[str, Any]]:
        """List all integrations for a tenant"""
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            tenant = await self.tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        accounts = await self.account_repo.get_by_tenant(tenant.id)
        
        integrations = []
        for account in accounts:
            account_integrations = await self.integration_repo.get_by_account(str(account.id))
            for integration in account_integrations:
                integrations.append({
                    "integration_id": str(integration.id),
                    "account_id": str(integration.account_id),
                    "service": integration.service,
                    "mcp_token": integration.mcp_token,
                    "tools": integration.tools or [],
                    "email": account.email,
                    "created_at": integration.created_at,
                    "expires_at": integration.expires_at,
                    "is_active": integration.is_active
                })
        
        return integrations
    
    async def get_integration(self, integration_id: str) -> Dict[str, Any]:
        """Get integration details by ID"""
        integration = await self.integration_repo.get_by_id(integration_id)
        if not integration:
            raise HTTPException(status_code=404, detail=f"Integration {integration_id} not found")
        
        account = await self.account_repo.get_by_id(str(integration.account_id))
        
        external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
        mcp_url = f"{external_url}/mcp?token={integration.mcp_token}"
        
        return {
            "id": str(integration.id),
            "account_id": str(integration.account_id),
            "email": account.email if account else None,
            "service": integration.service,
            "mcp_token": integration.mcp_token,
            "mcp_url": mcp_url,
            "tools": integration.tools or [],
            "created_at": integration.created_at,
            "expires_at": integration.expires_at,
            "is_active": integration.is_active
        }
    
    async def delete_integration(self, integration_id: str) -> Dict[str, str]:
        """Delete/revoke an integration"""
        integration = await self.integration_repo.get_by_id(integration_id)
        if not integration:
            raise HTTPException(status_code=404, detail=f"Integration {integration_id} not found")
        
        success = await self.integration_repo.delete(integration_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete integration")
        
        logger.info(f"Deleted integration: {integration_id}")
        return {"message": f"Integration {integration_id} deleted"}

    async def delete_integration_by_token(self, token: str) -> Dict[str, str]:
        """Delete/revoke an integration by its MCP token"""
        integration = await self.integration_repo.get_by_mcp_token(token)
        if not integration:
            raise HTTPException(status_code=404, detail="Integration not found for provided token")
        
        integration_id = str(integration.id)
        success = await self.integration_repo.delete(integration_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete integration")
        
        logger.info(f"Deleted integration by token: {integration_id}")
        return {"message": f"Integration {integration_id} deleted"}
