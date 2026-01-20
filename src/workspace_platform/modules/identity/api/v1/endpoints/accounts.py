"""
Account Endpoints

Handles account-related operations (list, get, delete).
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from workspace_platform.shared.database import get_db
from workspace_platform.modules.identity.api.v1.schemas.accounts import AccountListResponse
from workspace_platform.modules.identity.domain.services.identity_service import IdentityService

router = APIRouter()


@router.get("/accounts", response_model=AccountListResponse)
async def list_accounts(
    tenant_id: str = Query(..., description="Tenant ID"),
    db: AsyncSession = Depends(get_db)
):
    """List all Google accounts for a tenant."""
    service = IdentityService(db)
    result = await service.list_accounts(tenant_id)
    return AccountListResponse(**result)


@router.get("/accounts/{account_id}")
async def get_account(account_id: str, db: AsyncSession = Depends(get_db)):
    """Get account details by ID."""
    service = IdentityService(db)
    return await service.get_account(account_id)


@router.delete("/accounts/{account_id}")
async def delete_account(account_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a Google account and all its integrations."""
    service = IdentityService(db)
    return await service.delete_account(account_id)
