"""
Integration Endpoints

Handles integration-related operations (list, get, delete).
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from workspace_platform.shared.database import get_db
from workspace_platform.modules.identity.api.v1.schemas.integrations import IntegrationListResponse
from workspace_platform.modules.identity.domain.services import IntegrationService

router = APIRouter()


@router.get("/integrations")
async def list_integrations(
    tenant_id: str = Query(..., description="Tenant ID"),
    db: AsyncSession = Depends(get_db)
):
    """List all integrations for a tenant."""
    service = IntegrationService(db)
    integrations = await service.list_integrations(tenant_id)
    return IntegrationListResponse(integrations=integrations)


@router.get("/integrations/{integration_id}")
async def get_integration(integration_id: str, db: AsyncSession = Depends(get_db)):
    """Get integration details by ID."""
    service = IntegrationService(db)
    return await service.get_integration(integration_id)


@router.delete("/integrations/{integration_id}")
async def delete_integration(integration_id: str, db: AsyncSession = Depends(get_db)):
    """Delete/revoke an integration."""
    service = IntegrationService(db)
    return await service.delete_integration(integration_id)


@router.delete("/integrations/by-token/{token}")
async def delete_integration_by_token(token: str, db: AsyncSession = Depends(get_db)):
    """Delete/revoke an integration using its MCP token."""
    service = IntegrationService(db)
    return await service.delete_integration_by_token(token)
