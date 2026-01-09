from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import os
import logging

from db.database import get_db
from db.models import Identity, SessionToken
from .schemas import (
    Identity as IdentitySchema,
    SessionToken as SessionTokenSchema, 
    SessionTokenCreate,
    SessionTokenResponse,
    AuthorizeRequest
)
from auth.encryption import encrypt_token, decrypt_token
from auth.sql_credential_store import SQLCredentialStore
# Import google_auth_oauthlib to handle the flow
from google_auth_oauthlib.flow import Flow

logger = logging.getLogger(__name__)

router = APIRouter(tags=["management"])

# Valid redirect URI for the flow
REDIRECT_URI = f"{os.getenv('WORKSPACE_EXTERNAL_URL', 'http://localhost:8000')}/management/callback"

# Standard scopes required for basic operation
DEFAULT_SCOPES = [
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "openid"
]

@router.get("/health")
def health_check():
    return {"status": "ok"}

@router.post("/authorize")
def authorize_user(request: AuthorizeRequest):
    """
    Start OAuth flow for a new tenant/user.
    Returns the authorization URL.
    """
    try:
        # Load client secrets
        client_config = {
            "web": {
                "client_id": os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
                "client_secret": os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        }
        
        scopes = request.scopes or DEFAULT_SCOPES
        
        flow = Flow.from_client_config(
            client_config,
            scopes=scopes,
            redirect_uri=REDIRECT_URI
        )
        
        # Keep tenant_id in state. If email is provided, append it.
        state = request.tenant_id
        if request.user_email:
            state = f"{state}:{request.user_email}"
        
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            state=state,
            prompt='consent' # Force consent to get refresh token
        )
        
        return {"authorization_url": auth_url}
        
    except Exception as e:
        logger.error(f"Failed to create auth link: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/callback")
def oauth_callback(code: str, state: str, db: Session = Depends(get_db)):
    """
    Handle OAuth callback.
    Exchanges code for tokens and stores them in encrypted db.
    """
    try:
        # Parse state
        parts = state.split(":", 1)
        tenant_id = parts[0]
        user_email = parts[1] if len(parts) > 1 else None
        
        client_config = {
            "web": {
                "client_id": os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
                "client_secret": os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        }
        
        flow = Flow.from_client_config(
            client_config,
            scopes=None, # Scopes are already in the code
            redirect_uri=REDIRECT_URI
        )
        
        flow.fetch_token(code=code)
        credentials = flow.credentials
        
        # If email wasn't in state, try to get it from id_token or userinfo
        if not user_email:
            # Try getting email from id_token if available (requires openid scope)
            if hasattr(credentials, 'id_token') and credentials.id_token:
                # We would need to decode it. 
                # Simplest way is to use the session/service or call userinfo endpoint
                # Creating a throwaway request to get email
                from googleapiclient.discovery import build
                service = build('oauth2', 'v2', credentials=credentials)
                user_info = service.userinfo().get().execute()
                user_email = user_info.get('email')
                
        if not user_email:
             raise HTTPException(status_code=400, detail="Could not determine user email from token. Please provide it in authorize request or ensure 'email' scope is granted.")
        
        # Store using our credential store
        store = SQLCredentialStore(db)
        success = store.store_credential(user_email, credentials, tenant_id)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to store credentials")
            
        return {
            "status": "success",
            "message": f"Successfully authenticated {user_email} for tenant {tenant_id}",
            "tenant_id": tenant_id,
            "user_email": user_email
        }
        
    except Exception as e:
        logger.error(f"Callback failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/identities", response_model=List[IdentitySchema])
def list_identities(tenant_id: str, db: Session = Depends(get_db)):
    """List all registered identities for a tenant."""
    identities = db.query(Identity).filter(Identity.tenant_id == tenant_id).all()
    return identities

@router.post("/sessions", response_model=SessionTokenResponse)
def create_session(request: SessionTokenCreate, db: Session = Depends(get_db)):
    """Create a new session token for an existing identity."""
    
    identity = db.query(Identity).filter(Identity.id == request.identity_id).first()
    if not identity:
        raise HTTPException(status_code=404, detail="Identity not found")
        
    # Create new token
    token_str = str(uuid.uuid4())
    expires_at = None
    if request.expires_in_days:
        expires_at = datetime.utcnow() + timedelta(days=request.expires_in_days)
        
    session_token = SessionToken(
        token=token_str,
        identity_id=identity.id,
        expires_at=expires_at
    )
    
    db.add(session_token)
    db.commit()
    db.refresh(session_token)
    
    # Build MCP URL (streamable-http uses /sse endpoint)
    base_url = os.getenv('WORKSPACE_EXTERNAL_URL', 'http://localhost:8000')
    mcp_url = f"{base_url}/sse?token={token_str}"
    
    # Return enhanced response
    response_data = SessionTokenSchema.model_validate(session_token).model_dump()
    response_data["mcp_url"] = mcp_url
    return response_data

@router.get("/sessions", response_model=List[SessionTokenSchema])
def list_active_sessions(db: Session = Depends(get_db)):
    """List all active sessions (admin only really)."""
    return db.query(SessionToken).filter(SessionToken.is_active == True).all()

@router.delete("/sessions/{token}")
def revoke_session(token: str, db: Session = Depends(get_db)):
    """Revoke a session token."""
    session = db.query(SessionToken).filter(SessionToken.token == token).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    session.is_active = False
    db.commit()
    return {"status": "revoked"}
