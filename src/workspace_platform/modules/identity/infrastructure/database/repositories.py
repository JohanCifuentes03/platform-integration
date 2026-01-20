"""
Identity Repositories (Async)

Data access layer for Identity module.
Contains async repositories for Tenant, Account, and Integration entities.
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from uuid import UUID
from datetime import datetime
from dataclasses import dataclass

from workspace_platform.modules.identity.domain.entities import Tenant
from workspace_platform.modules.identity.infrastructure.database.models import (
    TenantModel,
    AccountModel,
    IntegrationModel,
    IntegrationToolModel
)
from workspace_platform.shared.services import get_encryption_service


class TenantRepository:
    """Async repository for Tenant operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_name(self, name: str) -> Optional[Tenant]:
        """Get tenant by name"""
        result = await self.db.execute(
            select(TenantModel).where(TenantModel.name == name)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def get_by_id(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID"""
        result = await self.db.execute(
            select(TenantModel).where(TenantModel.id == tenant_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def create(self, tenant: Tenant) -> Tenant:
        """Create new tenant"""
        model = TenantModel(
            id=str(tenant.id),
            name=tenant.name,
            created_at=tenant.created_at,
            is_active=tenant.is_active
        )
        self.db.add(model)
        await self.db.flush()
        await self.db.refresh(model)
        return self._to_entity(model)
    
    async def get_all(self) -> List[Tenant]:
        """Get all tenants"""
        result = await self.db.execute(select(TenantModel))
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]
    
    async def delete(self, tenant_id: str) -> bool:
        """Delete tenant and cascade to accounts/integrations"""
        result = await self.db.execute(
            select(TenantModel).where(TenantModel.id == tenant_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False
        await self.db.delete(model)
        await self.db.flush()
        return True
    
    def _to_entity(self, model: TenantModel) -> Tenant:
        """Convert model to entity"""
        return Tenant(
            id=UUID(model.id),
            name=model.name,
            created_at=model.created_at,
            is_active=model.is_active
        )


# ============================================
# Account & Integration Entities (dataclasses)
# ============================================

@dataclass
class Account:
    """Account entity (represents a Google user)"""
    id: UUID
    tenant_id: UUID
    email: str
    created_at: datetime
    updated_at: Optional[datetime] = None


@dataclass
class Integration:
    """Integration entity (represents an MCP service connection)"""
    id: UUID
    account_id: UUID
    service: str
    mcp_token: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_expiry: Optional[datetime] = None
    tools: List[str] = None
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    is_active: bool = True


# ============================================
# Repositories
# ============================================

class AccountRepository:
    """Async repository for Account operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, account_id: str) -> Optional[Account]:
        """Get account by ID"""
        result = await self.db.execute(
            select(AccountModel).where(AccountModel.id == account_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def get_by_tenant(self, tenant_id: str) -> List[Account]:
        """Get all accounts for a tenant"""
        result = await self.db.execute(
            select(AccountModel).where(AccountModel.tenant_id == tenant_id)
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]
    
    async def get_by_email(self, tenant_id: str, email: str) -> Optional[Account]:
        """Get account by tenant and email"""
        result = await self.db.execute(
            select(AccountModel).where(
                AccountModel.tenant_id == tenant_id,
                AccountModel.email == email
            )
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def create(self, account: Account) -> Account:
        """Create new account"""
        model = AccountModel(
            id=str(account.id),
            tenant_id=str(account.tenant_id),
            email=account.email,
            created_at=account.created_at or datetime.utcnow(),
            updated_at=account.updated_at or datetime.utcnow()
        )
        self.db.add(model)
        await self.db.flush()
        await self.db.refresh(model)
        return self._to_entity(model)
    
    async def delete(self, account_id: str) -> bool:
        """Delete account and cascade to integrations"""
        result = await self.db.execute(
            select(AccountModel).where(AccountModel.id == account_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False
        await self.db.delete(model)
        await self.db.flush()
        return True
    
    def _to_entity(self, model: AccountModel) -> Account:
        """Convert model to entity"""
        return Account(
            id=UUID(model.id),
            tenant_id=UUID(model.tenant_id),
            email=model.email,
            created_at=model.created_at,
            updated_at=model.updated_at
        )


class IntegrationRepository:
    """Async repository for Integration operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.encryption = get_encryption_service()
    
    async def get_by_id(self, integration_id: str) -> Optional[Integration]:
        """Get integration by ID"""
        result = await self.db.execute(
            select(IntegrationModel).where(IntegrationModel.id == integration_id)
        )
        model = result.scalar_one_or_none()
        return await self._to_entity(model) if model else None
    
    async def get_by_mcp_token(self, token: str) -> Optional[Integration]:
        """Get integration by MCP token"""
        result = await self.db.execute(
            select(IntegrationModel).where(IntegrationModel.mcp_token == token)
        )
        model = result.scalar_one_or_none()
        return await self._to_entity(model) if model else None
    
    async def get_by_account(self, account_id: str) -> List[Integration]:
        """Get all integrations for an account"""
        result = await self.db.execute(
            select(IntegrationModel).where(IntegrationModel.account_id == account_id)
        )
        models = result.scalars().all()
        return [await self._to_entity(m) for m in models]
    
    async def get_by_account_and_service(
        self, account_id: str, service: str
    ) -> Optional[Integration]:
        """Get integration by account and service"""
        result = await self.db.execute(
            select(IntegrationModel).where(
                IntegrationModel.account_id == account_id,
                IntegrationModel.service == service
            )
        )
        model = result.scalar_one_or_none()
        return await self._to_entity(model) if model else None
    
    async def create(self, integration: Integration) -> Integration:
        """Create new integration"""
        model = IntegrationModel(
            id=str(integration.id),
            account_id=str(integration.account_id),
            service=integration.service,
            mcp_token=integration.mcp_token,
            access_token=self.encryption.encrypt(integration.access_token) if integration.access_token else None,
            refresh_token=self.encryption.encrypt(integration.refresh_token) if integration.refresh_token else None,
            token_expiry=integration.token_expiry,
            created_at=integration.created_at or datetime.utcnow(),
            expires_at=integration.expires_at,
            is_active=integration.is_active
        )
        self.db.add(model)
        await self.db.flush()
        await self.db.refresh(model)
        
        # Add tools
        if integration.tools:
            for tool_name in integration.tools:
                tool_model = IntegrationToolModel(
                    integration_id=model.id,
                    tool_name=tool_name
                )
                self.db.add(tool_model)
            await self.db.flush()
        
        return await self._to_entity(model)
    
    async def update_tokens(
        self,
        integration_id: str,
        access_token: str,
        refresh_token: str,
        expiry: datetime
    ) -> bool:
        """Update OAuth tokens for an integration"""
        result = await self.db.execute(
            select(IntegrationModel).where(IntegrationModel.id == integration_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False
        
        model.access_token = self.encryption.encrypt(access_token)
        model.refresh_token = self.encryption.encrypt(refresh_token)
        model.token_expiry = expiry
        await self.db.flush()
        return True
    
    async def add_tools(self, integration_id: str, tools: List[str]) -> None:
        """Add tools to an integration"""
        for tool_name in tools:
            result = await self.db.execute(
                select(IntegrationToolModel).where(
                    IntegrationToolModel.integration_id == integration_id,
                    IntegrationToolModel.tool_name == tool_name
                )
            )
            existing = result.scalar_one_or_none()
            if not existing:
                tool_model = IntegrationToolModel(
                    integration_id=integration_id,
                    tool_name=tool_name
                )
                self.db.add(tool_model)
        await self.db.flush()
    
    async def get_tools(self, integration_id: str) -> List[str]:
        """Get tools for an integration"""
        result = await self.db.execute(
            select(IntegrationToolModel).where(
                IntegrationToolModel.integration_id == integration_id
            )
        )
        tools = result.scalars().all()
        return [t.tool_name for t in tools]
    
    async def revoke(self, integration_id: str) -> bool:
        """Revoke an integration (soft delete)"""
        result = await self.db.execute(
            select(IntegrationModel).where(IntegrationModel.id == integration_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False
        model.is_active = False
        await self.db.flush()
        return True
    
    async def delete(self, integration_id: str) -> bool:
        """Delete an integration (hard delete)"""
        result = await self.db.execute(
            select(IntegrationModel).where(IntegrationModel.id == integration_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False
        await self.db.delete(model)
        await self.db.flush()
        return True
    
    async def _to_entity(self, model: IntegrationModel) -> Integration:
        """Convert model to entity"""
        # Load tools relationship
        result = await self.db.execute(
            select(IntegrationToolModel).where(
                IntegrationToolModel.integration_id == model.id
            )
        )
        tool_models = result.scalars().all()
        tools = [t.tool_name for t in tool_models]
        
        return Integration(
            id=UUID(model.id),
            account_id=UUID(model.account_id),
            service=model.service,
            mcp_token=model.mcp_token,
            access_token=self.encryption.decrypt(model.access_token) if model.access_token else None,
            refresh_token=self.encryption.decrypt(model.refresh_token) if model.refresh_token else None,
            token_expiry=model.token_expiry,
            tools=tools,
            created_at=model.created_at,
            expires_at=model.expires_at,
            is_active=model.is_active
        )
