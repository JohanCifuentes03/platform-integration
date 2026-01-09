"""
OAuth Callback Handler

Handles Google OAuth callback and creates Identity.
Added to Identity module API routes.
"""
from fastapi import APIRouter, Query, HTTPException, Depends
from sqlalchemy.orm import Session
from uuid import uuid4
from datetime import datetime
import json

from workspace_platform.shared.database import get_db
from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.domain.services.oauth_service import OAuthService
from workspace_platform.modules.identity.infrastructure.database import (
    TenantRepository,
    IdentityRepository
)
from workspace_platform.modules.identity.domain.entities import Identity

logger = get_logger(__name__)

router = APIRouter(prefix="/identity", tags=["identity"])


@router.get("/callback")
async def oauth_callback(
    code: str = Query(..., description="Authorization code"),
    state: str = Query(..., description="State (tenant_id)"),
    db: Session = Depends(get_db)
):
    """
    OAuth 2.1 callback endpoint.
    
    Exchanges code for credentials and creates Identity.
    """
    try:
        # Parse state (tenant_id or tenant_id:email)
        parts = state.split(":", 1)
        tenant_id = parts[0]
        
        logger.info(f"OAuth callback for tenant: {tenant_id}")
        
        # Exchange code for credentials
        oauth_service = OAuthService()
        credentials = oauth_service.exchange_code_for_credentials(code)
        
        # Get user info
        from googleapiclient.discovery import build
        userinfo_service = build('oauth2', 'v2', credentials=credentials)
        user_info = userinfo_service.userinfo().get().execute()
        user_email = user_info.get('email')
        
        if not user_email:
            raise HTTPException(status_code=400, detail="Could not get user email")
        
        logger.info(f"User authenticated: {user_email}")
        
        # Check if identity already exists
        identity_repo = IdentityRepository(db)
        existing = identity_repo.get_by_email(tenant_id, user_email)
        
        if existing:
            # Update existing identity
            existing.access_token = credentials.token
            existing.refresh_token = credentials.refresh_token
            existing.token_uri = credentials.token_uri
            existing.client_id = credentials.client_id
            existing.client_secret = credentials.client_secret
            existing.scopes = credentials.scopes
            existing.expiry = credentials.expiry
            
            identity = identity_repo.update(existing)
            logger.info(f"Updated existing identity: {existing.id}")
        else:
            # Create new identity
            tenant_repo = TenantRepository(db)
            tenant = tenant_repo.get_by_name(tenant_id)
            
            if not tenant:
                raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
            
            identity = Identity(
                id=uuid4(),
                tenant_id=tenant.id,
                user_email=user_email,
                access_token=credentials.token,
                refresh_token=credentials.refresh_token,
                token_uri=credentials.token_uri,
                client_id=credentials.client_id,
                client_secret=credentials.client_secret,
                scopes=credentials.scopes,
                expiry=credentials.expiry,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            identity = identity_repo.create(identity)
            logger.info(f"Created new identity: {identity.id}")
        
        # Return success page
        return {
            "status": "success",
            "message": "Authorization successful!",
            "identity_id": str(identity.id),
            "user_email": user_email,
            "tenant_id": tenant_id,
            "instructions": f"Use this identity_id to create a session token: POST /identity/sessions"
        }
        
    except Exception as e:
        logger.error(f"OAuth callback error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
