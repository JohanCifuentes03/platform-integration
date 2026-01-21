"""
Account Service

Business logic for Account management.
"""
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


class AccountService:
    """Service for managing accounts."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.tenant_repo = TenantRepository(db)
        self.account_repo = AccountRepository(db)
        self.integration_repo = IntegrationRepository(db)
    
    async def list_accounts(self, tenant_id: str) -> Dict[str, Any]:
        """List all accounts for a tenant with integration counts"""
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            tenant = await self.tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        accounts_list = await self.account_repo.get_by_tenant(tenant.id)
        
        accounts = []
        for account in accounts_list:
            integrations = await self.integration_repo.get_by_account(str(account.id))
            active_integrations = sum(1 for i in integrations if i.is_active)
            
            accounts.append({
                "identity_id": str(account.id),
                "user_email": account.email,
                "created_at": account.created_at,
                "active_sessions": active_integrations
            })
        
        return {
            "tenant_id": tenant_id,
            "accounts": accounts
        }
    
    async def get_account(self, account_id: str) -> Dict[str, Any]:
        """Get account details with integrations"""
        account = await self.account_repo.get_by_id(account_id)
        if not account:
            raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
        
        integrations = await self.integration_repo.get_by_account(account_id)
        
        return {
            "id": str(account.id),
            "tenant_id": str(account.tenant_id),
            "email": account.email,
            "created_at": account.created_at,
            "updated_at": account.updated_at,
            "integrations": [
                {
                    "id": str(i.id),
                    "service": i.service,
                    "is_active": i.is_active,
                    "tools": i.tools or []
                }
                for i in integrations
            ]
        }
    
    async def delete_account(self, account_id: str) -> Dict[str, str]:
        """Delete an account and all its integrations"""
        account = await self.account_repo.get_by_id(account_id)
        if not account:
            raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
        
        success = await self.account_repo.delete(account_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete account")
        
        logger.info(f"Deleted account: {account_id}")
        return {"message": f"Account {account_id} deleted"}
