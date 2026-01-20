"""
Integration Repository

Data access layer for Integration entity.
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import datetime

from workspace_platform.shared.repositories import BaseRepository
from workspace_platform.modules.identity.domain.entities import Integration
from workspace_platform.modules.identity.infrastructure.models import (
    IntegrationModel,
    IntegrationToolModel
)
from workspace_platform.shared.services import get_encryption_service


class IntegrationRepository(BaseRepository[IntegrationModel]):
    """Repository for Integration operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(IntegrationModel, db)
        self.encryption = get_encryption_service()
    
    async def get_by_id(self, integration_id: str) -> Optional[Integration]:
        """Get integration by ID"""
        model = await super().get_by_id(integration_id)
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
        model = await super().create({
            "id": integration.id,
            "account_id": integration.account_id,
            "service": integration.service,
            "mcp_token": integration.mcp_token,
            "access_token": self.encryption.encrypt(integration.access_token) if integration.access_token else None,
            "refresh_token": self.encryption.encrypt(integration.refresh_token) if integration.refresh_token else None,
            "token_expiry": integration.token_expiry,
            "created_at": integration.created_at or datetime.utcnow(),
            "expires_at": integration.expires_at,
            "is_active": integration.is_active
        })
        
        # Add tools (deduplicate to avoid constraint violations)
        if integration.tools:
            unique_tools = list(set(integration.tools))  # Remove duplicates
            for tool_name in unique_tools:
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
        model = await super().get_by_id(integration_id)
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
        model = await super().get_by_id(integration_id)
        if not model:
            return False
        model.is_active = False
        await self.db.flush()
        return True
    
    async def _to_entity(self, model: IntegrationModel) -> Integration:
        """Convert model to entity"""
        tools = await self.get_tools(model.id)
        
        return Integration(
            id=model.id,
            account_id=model.account_id,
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
