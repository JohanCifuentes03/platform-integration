"""
Identity API Routes

FastAPI routes for OAuth, accounts, and sessions.
Based on working code from api/routes.py
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from uuid import uuid4
from datetime import datetime, timedelta
from typing import Optional
import os

from workspace_platform.shared.database import get_db
from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.api.v1.schemas import (
    AuthorizeRequest,
    AuthorizeResponse,
    AccountListResponse,
    AccountInfo,
    SessionCreateRequest,
    SessionResponse,
    SessionListResponse
)
from workspace_platform.modules.identity.domain.services.oauth_service import OAuthService
from workspace_platform.modules.identity.infrastructure.database import (
    TenantRepository,
    IdentityRepository,
    SessionRepository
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
    Start OAuth 2.1 flow.
    
    Creates tenant if it doesn't exist, then returns Google OAuth URL.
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
    
    # Generate OAuth URL
    auth_url = oauth_service.create_authorization_url(
        tenant_id=request.tenant_id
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
    identity_repo = IdentityRepository(db)
    session_repo = SessionRepository(db)
    
    # Look up tenant by name to get UUID
    tenant = tenant_repo.get_by_name(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
    
    # Get identities using the tenant UUID
    identities = identity_repo.get_by_tenant(str(tenant.id))
    
    accounts = []
    for identity in identities:
        sessions = session_repo.get_by_identity(str(identity.id))
        active_sessions = sum(1 for s in sessions if s.is_active)
        
        accounts.append(AccountInfo(
            identity_id=str(identity.id),
            user_email=identity.user_email,
            created_at=identity.created_at,
            active_sessions=active_sessions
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
    
    This will cascade delete all sessions for this identity.
    """
    # TODO: Implement delete
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.post("/sessions", response_model=SessionResponse)
async def create_session(
    request: SessionCreateRequest,
    db: Session = Depends(get_db)
):
    """
    Create MCP session token for an identity.
    """
    from workspace_platform.modules.identity.domain.entities import Session as SessionEntity
    
    identity_repo = IdentityRepository(db)
    session_repo = SessionRepository(db)
    
    # Verify identity exists
    identity = identity_repo.get_by_id(request.identity_id)
    if not identity:
        raise HTTPException(status_code=404, detail="Identity not found")
    
    # Create session
    token = str(uuid4())
    created_at = datetime.utcnow()
    expires_at = created_at + timedelta(days=request.expires_in_days)
    
    session = SessionEntity(
        token=token,
        identity_id=identity.id,
        created_at=created_at,
        expires_at=expires_at,
        is_active=True
    )
    
    session_repo.create(session)
    
    # Build MCP URL
    external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
    mcp_url = f"{external_url}/mcp?token={token}"
    
    logger.info(f"Created session for identity {request.identity_id}")
    
    return SessionResponse(
        token=token,
        identity_id=request.identity_id,
        created_at=created_at,
        expires_at=expires_at,
        is_active=True,
        mcp_url=mcp_url
    )


@router.get("/sessions", response_model=SessionListResponse)
async def list_sessions(
    identity_id: Optional[str] = Query(None, description="Filter by identity"),
    db: Session = Depends(get_db)
):
    """
    List sessions.
    """
    session_repo = SessionRepository(db)
    
    if identity_id:
        sessions = session_repo.get_by_identity(identity_id)
    else:
        # TODO: List all sessions
        raise HTTPException(status_code=400, detail="identity_id required")
    
    external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
    
    session_responses = [
        SessionResponse(
            token=s.token,
            identity_id=str(s.identity_id),
            created_at=s.created_at,
            expires_at=s.expires_at,
            is_active=s.is_active,
            mcp_url=f"{external_url}/mcp?token={s.token}"
        )
        for s in sessions
    ]
    
    return SessionListResponse(sessions=session_responses)


@router.delete("/sessions/{token}")
async def revoke_session(
    token: str,
    db: Session = Depends(get_db)
):
    """
    Revoke a session token.
    """
    session_repo = SessionRepository(db)
    
    success = session_repo.revoke(token)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    logger.info(f"Revoked session {token}")
    return {"message": "Session revoked"}
