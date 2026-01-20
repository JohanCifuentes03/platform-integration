"""
Tenant Repository

Data access layer for Tenant entity.
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from workspace_platform.shared.repositories import BaseRepository
from workspace_platform.modules.identity.domain.entities import Tenant
from workspace_platform.modules.identity.infrastructure.models import TenantModel


class TenantRepository(BaseRepository[TenantModel]):
    """Repository for Tenant operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(TenantModel, db)
    
    async def get_by_name(self, name: str) -> Optional[Tenant]:
        """Get tenant by name"""
        result = await self.db.execute(
            select(TenantModel).where(TenantModel.name == name)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def get_by_id(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID"""
        model = await super().get_by_id(tenant_id)
        return self._to_entity(model) if model else None
    
    async def create(self, tenant: Tenant) -> Tenant:
        """Create new tenant"""
        model = await super().create({
            "id": str(tenant.id),
            "name": tenant.name,
            "created_at": tenant.created_at,
            "is_active": tenant.is_active
        })
        return self._to_entity(model)
    
    async def get_all(self) -> List[Tenant]:
        """Get all tenants"""
        models = await super().get_all()
        return [self._to_entity(m) for m in models]
    
    def _to_entity(self, model: TenantModel) -> Tenant:
        """Convert model to entity"""
        from uuid import UUID
        return Tenant(
            id=UUID(model.id),
            name=model.name,
            created_at=model.created_at,
            is_active=model.is_active
        )
