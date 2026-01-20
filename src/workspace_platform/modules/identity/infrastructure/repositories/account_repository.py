"""
Account Repository

Data access layer for Account entity.
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import datetime, timezone

from workspace_platform.shared.repositories import BaseRepository
from workspace_platform.modules.identity.domain.entities import Account
from workspace_platform.modules.identity.infrastructure.models import AccountModel


class AccountRepository(BaseRepository[AccountModel]):
    """Repository for Account operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(AccountModel, db)
    
    async def get_by_id(self, account_id: str) -> Optional[Account]:
        """Get account by ID"""
        model = await super().get_by_id(account_id)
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
        model = await super().create({
            "id": str(account.id),
            "tenant_id": str(account.tenant_id),
            "email": account.email,
            "created_at": account.created_at or datetime.now(timezone.utc),
            "updated_at": account.updated_at or datetime.now(timezone.utc)
        })
        return self._to_entity(model)
    
    def _to_entity(self, model: AccountModel) -> Account:
        """Convert model to entity"""
        return Account(
            id=UUID(model.id),
            tenant_id=UUID(model.tenant_id),
            email=model.email,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
