"""
Management API for multi-tenant authentication and session management.

Refactored version using FastAPI APIRouter with proper dependency injection.
This replaces the custom routes implementation in core/server.py.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import logging
import uuid
from datetime import datetime, timedelta
import os

from db.database import get_db
from db.models import Identity, SessionToken
from api.schemas import (
    AuthorizeRequest,
    AuthorizeResponse,
    CallbackResponse,
    SessionTokenCreate,
    SessionTokenResponse,
    Identity as IdentitySchema,
    SessionToken as SessionTokenSchema,
)
from auth.oauth_flow import create_authorization_url, exchange_code_for_tokens
from auth.encryption import encrypt_token

logger = logging.getLogger(__name__)

# Create API router
router = APIRouter()


@router.get("/health", tags=["system"])
def health_check():
    """
    Health check endpoint for Management API.
    
    Returns:
        Status object indicating API is operational
    """
    return {"status": "ok", "service": "management-api"}


@router.post("/authorize", response_model=AuthorizeResponse, tags=["authentication"])
def authorize_user(request: AuthorizeRequest):
    """
    Start OAuth flow for a new tenant/user.
    
    This endpoint generates an authorization URL that the user should visit
    to grant access to their Google Workspace account.
    
    Args:
        request: Authorization request with tenant_id and optional user_email
        
    Returns:
        AuthorizeResponse with authorization URL
        
    Raises:
        HTTPException: If OAuth credentials are not configured
    """
    try:
        auth_url = create_authorization_url(
            tenant_id=request.tenant_id,
            user_email=request.user_email,
            scopes=request.scopes
        )
        
        logger.info(f"Created authorization URL for tenant: {request.tenant_id}")
        
        return AuthorizeResponse(authorization_url=auth_url)
        
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create authorization URL: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create authorization URL: {str(e)}")


@router.get("/callback", response_model=CallbackResponse, tags=["authentication"])
def oauth_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db)
):
    """
    Handle OAuth callback from Google.
    
    This endpoint is called by Google after the user authorizes access.
    It exchanges the authorization code for access/refresh tokens and
    stores encrypted credentials in the database.
    
    Args:
        code: Authorization code from Google
        state: State parameter containing tenant_id[:user_email]
        db: Database session (injected)
        
    Returns:
        CallbackResponse with authentication details
        
    Raises:
        HTTPException: If callback processing fails
    """
    try:
        # Parse state parameter
        # Format: tenant_id[:user_email]
        parts = state.split(":", 1)
        tenant_id = parts[0]
        user_email_hint = parts[1] if len(parts) > 1 else None
        
        logger.info(f"Processing OAuth callback for tenant: {tenant_id}")
        
        # Exchange code for tokens
        credentials, user_email = exchange_code_for_tokens(
            code=code,
            user_email_hint=user_email_hint
        )
        
        # Check if identity already exists
        identity = db.query(Identity).filter(
            Identity.tenant_id == tenant_id,
            Identity.user_email == user_email
        ).first()
        
        if identity:
            # Update existing identity
            identity.access_token = encrypt_token(credentials.token)
            identity.refresh_token = encrypt_token(credentials.refresh_token) if credentials.refresh_token else None
            identity.expiry = credentials.expiry
            identity.updated_at = datetime.utcnow()
            
            logger.info(f"Updated existing identity: {user_email} (tenant: {tenant_id})")
        else:
            # Create new identity
            identity = Identity(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                user_email=user_email,
                access_token=encrypt_token(credentials.token),
                refresh_token=encrypt_token(credentials.refresh_token) if credentials.refresh_token else None,
                expiry=credentials.expiry
            )
            db.add(identity)
            
            logger.info(f"Created new identity: {user_email} (tenant: {tenant_id})")
        
        db.commit()
        db.refresh(identity)
        
        return CallbackResponse(
            status="success",
            message=f"Successfully authenticated {user_email} for tenant {tenant_id}",
            tenant_id=tenant_id,
            user_email=user_email,
            identity_id=identity.id
        )
        
    except ValueError as e:
        logger.error(f"Validation error in OAuth callback: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"OAuth callback failed: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(status_code=500, detail=f"OAuth callback failed: {str(e)}")


@router.get("/identities", response_model=List[IdentitySchema], tags=["identity-management"])
def list_identities(
    tenant_id: str,
    db: Session = Depends(get_db)
):
    """
    List all registered identities for a tenant.
    
    Args:
        tenant_id: Tenant identifier to filter by
        db: Database session (injected)
        
    Returns:
        List of Identity objects for the tenant
    """
    identities = db.query(Identity).filter(
        Identity.tenant_id == tenant_id
    ).order_by(Identity.created_at.desc()).all()
    
    logger.info(f"Listed {len(identities)} identities for tenant: {tenant_id}")
    
    return identities


@router.post("/sessions", response_model=SessionTokenResponse, tags=["session-management"])
def create_session(
    request: SessionTokenCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new session token for an identity.
    
    Session tokens allow MCP clients to authenticate without requiring
    OAuth flow for each connection. The token is used as a Bearer token
    in the Authorization header.
    
    Args:
        request: Session creation request with identity_id and expiration
        db: Database session (injected)
        
    Returns:
        SessionTokenResponse with token and connection details
        
    Raises:
        HTTPException: If identity not found or creation fails
    """
    # Verify identity exists
    identity = db.query(Identity).filter(
        Identity.id == request.identity_id
    ).first()
    
    if not identity:
        logger.warning(f"Attempted to create session for non-existent identity: {request.identity_id}")
        raise HTTPException(status_code=404, detail="Identity not found")
    
    # Create session token
    token_str = str(uuid.uuid4())
    expires_at = None
    if request.expires_in_days:
        expires_at = datetime.utcnow() + timedelta(days=request.expires_in_days)
    
    session = SessionToken(
        token=token_str,
        identity_id=identity.id,
        expires_at=expires_at,
        is_active=True
    )
    
    db.add(session)
    db.commit()
    db.refresh(session)
    
    # Generate MCP connection URL with token included
    base_url = os.getenv('WORKSPACE_EXTERNAL_URL', 'http://localhost:8000')
    mcp_url = f"{base_url}/mcp?token={token_str}"
    
    logger.info(
        f"Created session token for {identity.user_email} (tenant: {identity.tenant_id}), "
        f"expires: {expires_at or 'never'}"
    )
    
    return SessionTokenResponse(
        token=token_str,
        identity_id=identity.id,
        mcp_url=mcp_url,
        expires_at=expires_at,
        is_active=True,
        created_at=session.created_at,
        connection_instructions=(
            f"Connect your MCP client to: {mcp_url}\n"
            f"User: {identity.user_email} (Tenant: {identity.tenant_id})\n"
            f"Note: Token is included in URL for MCP client compatibility"
        )
    )


@router.get("/sessions", response_model=List[SessionTokenSchema], tags=["session-management"])
def list_sessions(
    tenant_id: str = None,
    active_only: bool = True,
    db: Session = Depends(get_db)
):
    """
    List session tokens, optionally filtered by tenant and status.
    
    Args:
        tenant_id: Optional tenant_id to filter by
        active_only: If True, only return active sessions (default: True)
        db: Database session (injected)
        
    Returns:
        List of SessionToken objects
    """
    query = db.query(SessionToken)
    
    if active_only:
        query = query.filter(SessionToken.is_active == True)
    
    if tenant_id:
        # Join with Identity to filter by tenant
        query = query.join(Identity).filter(Identity.tenant_id == tenant_id)
    
    sessions = query.order_by(SessionToken.created_at.desc()).all()
    
    logger.info(
        f"Listed {len(sessions)} sessions "
        f"(tenant: {tenant_id or 'all'}, active_only: {active_only})"
    )
    
    return sessions


@router.delete("/sessions/{token}", tags=["session-management"])
def revoke_session(
    token: str,
    db: Session = Depends(get_db)
):
    """
    Revoke a session token.
    
    Revoked tokens will no longer be able to authenticate MCP requests.
    
    Args:
        token: Session token to revoke
        db: Database session (injected)
        
    Returns:
        Status object indicating success
        
    Raises:
        HTTPException: If session not found
    """
    session = db.query(SessionToken).filter(
        SessionToken.token == token
    ).first()
    
    if not session:
        logger.warning(f"Attempted to revoke non-existent session: {token[:8]}...")
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Mark as inactive
    session.is_active = False
    db.commit()
    
    logger.info(f"Revoked session token: {token[:8]}... (was active: {session.is_active})")
    
    return {
        "status": "revoked",
        "token": token[:8] + "...",  # Don't return full token
        "revoked_at": datetime.utcnow().isoformat()
    }


@router.get("/sessions/{token}/info", tags=["session-management"])
def get_session_info(
    token: str,
    db: Session = Depends(get_db)
):
    """
    Get information about a session token (without revealing the full token).
    
    Args:
        token: Session token to query
        db: Database session (injected)
        
    Returns:
        Session information including identity details
        
    Raises:
        HTTPException: If session not found
    """
    session = db.query(SessionToken).filter(
        SessionToken.token == token
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Get associated identity
    identity = db.query(Identity).filter(
        Identity.id == session.identity_id
    ).first()
    
    return {
        "token_preview": token[:8] + "...",
        "identity_id": session.identity_id,
        "user_email": identity.user_email if identity else None,
        "tenant_id": identity.tenant_id if identity else None,
        "created_at": session.created_at,
        "expires_at": session.expires_at,
        "is_active": session.is_active,
        "is_expired": session.expires_at < datetime.utcnow() if session.expires_at else False
    }
