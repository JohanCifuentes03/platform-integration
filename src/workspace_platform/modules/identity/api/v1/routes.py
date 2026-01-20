"""
Identity API Routes

FastAPI routes for OAuth, accounts, integrations, and tenants.
Full CRUD support with async database operations.
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from datetime import datetime
from typing import Optional
import os

from workspace_platform.shared.database import get_db
from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.api.v1.schemas import (
    AuthorizeRequest,
    AuthorizeResponse,
    AccountListResponse,
    AccountInfo,
    IntegrationInfo,
    IntegrationListResponse
)
from workspace_platform.modules.identity.domain.services.identity_service import IdentityService
from workspace_platform.modules.identity.infrastructure.database import (
    TenantRepository,
    AccountRepository,
    IntegrationRepository
)
from workspace_platform.modules.identity.domain.entities import Tenant

logger = get_logger(__name__)

router = APIRouter(prefix="/identity", tags=["identity"])


# ============================================
# OAuth Endpoints
# ============================================

@router.post("/authorize", response_model=AuthorizeResponse)
async def create_authorization_url(
    request: AuthorizeRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Start OAuth 2.1 flow for a specific service.
    
    Creates tenant if it doesn't exist (implicit registration), 
    then returns OAuth URL.
    """
    # Initialize service
    identity_service = IdentityService(db)
    
    # Ensure tenant exists (implicit registration logic kept here for now, 
    # or moved to service? ideally moved, but let's keep it simple first)
    # Actually, let's use the repo here just to ensure tenant exists, 
    # then call service. 
    # BETTER: Move implicit tenant creation to service or Keep it here as "Controller" logic?
    # Strict separation says Controller just calls Service.
    # Let's move implicit tenant creation to Service? 
    # No, let's keep it here for now to minimize changes, 
    # but use IdentityService for the actual URL generation.
    
    tenant_repo = TenantRepository(db)
    tenant = await tenant_repo.get_by_name(request.tenant_id)
    if not tenant:
        tenant = Tenant(
            id=uuid4(),
            name=request.tenant_id,
            created_at=datetime.utcnow(),
            is_active=True
        )
        await tenant_repo.create(tenant)
        logger.info(f"Created new tenant: {request.tenant_id}")
    
    # Call service to get URL
    auth_url = await identity_service.initiate_integration(
        tenant_id=request.tenant_id,
        service=request.service,
        tools=request.tools if request.tools else None
    )
    
    return AuthorizeResponse(authorization_url=auth_url)


# ============================================
# Tenant Endpoints
# ============================================

@router.get("/tenants")
async def list_tenants(db: AsyncSession = Depends(get_db)):
    """
    List all tenants.
    """
    tenant_repo = TenantRepository(db)
    tenants = await tenant_repo.get_all()
    
    return {
        "tenants": [
            {
                "id": str(t.id),
                "name": t.name,
                "created_at": t.created_at,
                "is_active": t.is_active
            }
            for t in tenants
        ]
    }


@router.get("/tenants/{tenant_id}")
async def get_tenant(
    tenant_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get tenant details by ID or name.
    """
    tenant_repo = TenantRepository(db)
    account_repo = AccountRepository(db)
    
    # Try by name first, then by ID
    tenant = await tenant_repo.get_by_name(tenant_id)
    if not tenant:
        tenant = await tenant_repo.get_by_id(tenant_id)
    
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
    
    # Count accounts
    accounts = await account_repo.get_by_tenant(str(tenant.id))
    
    return {
        "id": str(tenant.id),
        "name": tenant.name,
        "created_at": tenant.created_at,
        "is_active": tenant.is_active,
        "accounts_count": len(accounts)
    }


@router.delete("/tenants/{tenant_id}")
async def delete_tenant(
    tenant_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a tenant and all associated accounts/integrations.
    """
    tenant_repo = TenantRepository(db)
    
    tenant = await tenant_repo.get_by_name(tenant_id)
    if not tenant:
        tenant = await tenant_repo.get_by_id(tenant_id)
    
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
    
    success = await tenant_repo.delete(str(tenant.id))
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete tenant")
    
    logger.info(f"Deleted tenant: {tenant_id}")
    return {"message": f"Tenant {tenant_id} deleted"}


# ============================================
# Account Endpoints
# ============================================

@router.get("/accounts", response_model=AccountListResponse)
async def list_accounts(
    tenant_id: str = Query(..., description="Tenant ID"),
    db: AsyncSession = Depends(get_db)
):
    """
    List all Google accounts for a tenant.
    """
    tenant_repo = TenantRepository(db)
    account_repo = AccountRepository(db)
    integration_repo = IntegrationRepository(db)
    
    tenant = await tenant_repo.get_by_name(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
    
    accounts_list = await account_repo.get_by_tenant(str(tenant.id))
    
    accounts = []
    for account in accounts_list:
        integrations = await integration_repo.get_by_account(str(account.id))
        active_integrations = sum(1 for i in integrations if i.is_active)
        
        accounts.append(AccountInfo(
            identity_id=str(account.id),
            user_email=account.email,
            created_at=account.created_at,
            active_sessions=active_integrations
        ))
    
    return AccountListResponse(
        tenant_id=tenant_id,
        accounts=accounts
    )


@router.get("/accounts/{account_id}")
async def get_account(
    account_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get account details by ID.
    """
    account_repo = AccountRepository(db)
    integration_repo = IntegrationRepository(db)
    
    account = await account_repo.get_by_id(account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    
    integrations = await integration_repo.get_by_account(account_id)
    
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


@router.delete("/accounts/{account_id}")
async def delete_account(
    account_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a Google account and all its integrations.
    """
    account_repo = AccountRepository(db)
    
    account = await account_repo.get_by_id(account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    
    success = await account_repo.delete(account_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete account")
    
    logger.info(f"Deleted account: {account_id}")
    return {"message": f"Account {account_id} deleted"}


# ============================================
# Integration Endpoints
# ============================================

@router.get("/integrations")
async def list_integrations(
    tenant_id: str = Query(..., description="Tenant ID"),
    db: AsyncSession = Depends(get_db)
):
    """
    List all integrations for a tenant.
    """
    tenant_repo = TenantRepository(db)
    account_repo = AccountRepository(db)
    integration_repo = IntegrationRepository(db)
    
    tenant = await tenant_repo.get_by_name(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
    
    accounts = await account_repo.get_by_tenant(str(tenant.id))
    
    integrations = []
    for account in accounts:
        account_integrations = await integration_repo.get_by_account(str(account.id))
        for integration in account_integrations:
            integrations.append(IntegrationInfo(
                integration_id=str(integration.id),
                account_id=str(integration.account_id),
                service=integration.service,
                mcp_token=integration.mcp_token,
                tools=integration.tools or [],
                email=account.email,
                created_at=integration.created_at,
                expires_at=integration.expires_at,
                is_active=integration.is_active
            ))
    
    return IntegrationListResponse(integrations=integrations)


@router.get("/integrations/{integration_id}")
async def get_integration(
    integration_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get integration details by ID.
    """
    integration_repo = IntegrationRepository(db)
    account_repo = AccountRepository(db)
    
    integration = await integration_repo.get_by_id(integration_id)
    if not integration:
        raise HTTPException(status_code=404, detail=f"Integration {integration_id} not found")
    
    account = await account_repo.get_by_id(str(integration.account_id))
    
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


@router.delete("/integrations/{integration_id}")
async def delete_integration(
    integration_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete/revoke an integration.
    """
    integration_repo = IntegrationRepository(db)
    
    integration = await integration_repo.get_by_id(integration_id)
    if not integration:
        raise HTTPException(status_code=404, detail=f"Integration {integration_id} not found")
    
    success = await integration_repo.delete(integration_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete integration")
    
    logger.info(f"Deleted integration: {integration_id}")
    return {"message": f"Integration {integration_id} deleted"}
