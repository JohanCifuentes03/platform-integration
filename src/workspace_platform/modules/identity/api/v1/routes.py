"""
Identity API Routes

FastAPI routes for OAuth, accounts, and integrations.
Sessions endpoints have been deprecated - use Integrations instead.
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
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
from workspace_platform.modules.identity.domain.services.oauth_service import OAuthService
from workspace_platform.modules.identity.infrastructure.database import (
    TenantRepository,
    AccountRepository,
    IntegrationRepository
)
from workspace_platform.modules.identity.domain.entities import Tenant

logger = get_logger(__name__)

router = APIRouter(prefix="/identity", tags=["identity"])


@router.post("/authorize", response_model=AuthorizeResponse)
async def create_authorization_url(
    request: AuthorizeRequest,
    db: Session = Depends(get_db)
):
    """
    Start OAuth 2.1 flow for a specific service.
    
    Creates tenant if it doesn't exist, then returns Google OAuth URL.
    The service parameter determines which scopes to request.
    """
    oauth_service = OAuthService()
    tenant_repo = TenantRepository(db)
    
    # Create tenant if doesn't exist
    tenant = tenant_repo.get_by_name(request.tenant_id)
    if not tenant:
        tenant = Tenant(
            id=uuid4(),
            name=request.tenant_id,
            created_at=datetime.utcnow(),
            is_active=True
        )
        tenant_repo.create(tenant)
        logger.info(f"Created new tenant: {request.tenant_id}")
    
    # Generate OAuth URL with service and tools
    auth_url = oauth_service.create_authorization_url(
        tenant_id=request.tenant_id,
        service=request.service,
        tools=request.tools if request.tools else None
    )
    
    return AuthorizeResponse(authorization_url=auth_url)


@router.get("/accounts", response_model=AccountListResponse)
async def list_accounts(
    tenant_id: str = Query(..., description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """
    List all Google accounts for a tenant.
    """
    tenant_repo = TenantRepository(db)
    account_repo = AccountRepository(db)
    integration_repo = IntegrationRepository(db)
    
    # Look up tenant by name to get UUID
    tenant = tenant_repo.get_by_name(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
    
    # Get accounts using the tenant UUID
    accounts_list = account_repo.get_by_tenant(str(tenant.id))
    
    accounts = []
    for account in accounts_list:
        # Count active integrations as "sessions"
        integrations = integration_repo.get_by_account(str(account.id))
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


@router.delete("/accounts/{identity_id}")
async def delete_account(
    identity_id: str,
    db: Session = Depends(get_db)
):
    """
    Remove a Google account from tenant.
    
    This will cascade delete all integrations for this account.
    """
    # TODO: Implement delete
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.get("/integrations")
async def list_integrations(
    tenant_id: str = Query(..., description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """
    List all integrations for a tenant.
    
    Returns all MCP integrations with their tools and mcp_token.
    """
    tenant_repo = TenantRepository(db)
    account_repo = AccountRepository(db)
    integration_repo = IntegrationRepository(db)
    
    # Look up tenant by name
    tenant = tenant_repo.get_by_name(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
    
    # Get all accounts for tenant
    accounts = account_repo.get_by_tenant(str(tenant.id))
    
    # Get all integrations for each account
    integrations = []
    for account in accounts:
        account_integrations = integration_repo.get_by_account(str(account.id))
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

