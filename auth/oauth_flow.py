"""
OAuth 2.0 flow helpers for Google authentication.

Extracted from api/routes.py to centralize OAuth logic.
"""
import os
import logging
from typing import Tuple, Optional, List
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from auth.scopes import get_scopes_for_tools

logger = logging.getLogger(__name__)

# Default OAuth scopes - now includes ALL application scopes
# This ensures users get all necessary permissions in one authorization
DEFAULT_SCOPES = get_scopes_for_tools()  # Returns all Gmail, Drive, Calendar, etc. scopes


def get_redirect_uri() -> str:
    """
    Get the OAuth redirect URI from environment.
    
    Returns:
        The redirect URI for OAuth callbacks
    """
    base_url = os.getenv('WORKSPACE_EXTERNAL_URL', 'http://localhost:8000')
    return f"{base_url}/management/callback"


def create_authorization_url(
    tenant_id: str,
    user_email: Optional[str] = None,
    scopes: Optional[List[str]] = None
) -> str:
    """
    Create an OAuth authorization URL for a tenant.
    
    Args:
        tenant_id: Unique identifier for the tenant
        user_email: Optional email hint for the user
        scopes: Optional list of OAuth scopes to request
        
    Returns:
        URL for the user to authorize access
        
    Raises:
        ValueError: If OAuth credentials are not configured
    """
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        raise ValueError(
            "Google OAuth credentials not configured. "
            "Set GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET"
        )
    
    # Build client config
    client_config = {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    
    # Use provided scopes or defaults
    scopes_to_use = scopes or DEFAULT_SCOPES
    
    # Create flow
    flow = Flow.from_client_config(
        client_config,
        scopes=scopes_to_use,
        redirect_uri=get_redirect_uri()
    )
    
    # Build state parameter
    # Format: tenant_id[:user_email]
    state = tenant_id
    if user_email:
        state = f"{tenant_id}:{user_email}"
    
    # Generate authorization URL
    auth_url, _ = flow.authorization_url(
        access_type='offline',  # Get refresh token
        include_granted_scopes='true',
        state=state,
        prompt='consent'  # Force consent to ensure refresh token
    )
    
    logger.info(
        f"Created OAuth authorization URL for tenant={tenant_id}, "
        f"scopes={len(scopes_to_use)}"
    )
    
    return auth_url


def exchange_code_for_tokens(
    code: str,
    user_email_hint: Optional[str] = None
) -> Tuple[Credentials, str]:
    """
    Exchange OAuth authorization code for access/refresh tokens.
    
    Args:
        code: Authorization code from OAuth callback
        user_email_hint: Optional email hint from state parameter
        
    Returns:
        Tuple of (Credentials object, verified user email)
        
    Raises:
        ValueError: If OAuth credentials are not configured
        Exception: If token exchange or email verification fails
    """
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        raise ValueError(
            "Google OAuth credentials not configured. "
            "Set GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET"
        )
    
    # Build client config
    client_config = {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    
    # Create flow
    flow = Flow.from_client_config(
        client_config,
        scopes=None,  # Scopes already in the code
        redirect_uri=get_redirect_uri()
    )
    
    # Exchange code for tokens
    logger.info(f"Exchanging authorization code for tokens")
    flow.fetch_token(code=code)
    credentials = flow.credentials
    
    # Get user email from token
    user_email = user_email_hint
    
    if not user_email:
        # Try to extract from id_token or call userinfo endpoint
        try:
            # Use the OAuth2 API to get user info
            service = build('oauth2', 'v2', credentials=credentials)
            user_info = service.userinfo().get().execute()
            user_email = user_info.get('email')
            logger.info(f"Retrieved user email from userinfo API: {user_email}")
        except Exception as e:
            logger.error(f"Failed to get user email from userinfo: {e}")
            raise ValueError(
                "Could not determine user email from token. "
                "Please ensure 'email' scope is granted."
            )
    
    if not user_email:
        raise ValueError(
            "Could not determine user email. "
            "Please provide email in authorization request or ensure 'email' scope is granted."
        )
    
    logger.info(f"Successfully exchanged code for tokens: email={user_email}")
    
    return credentials, user_email


def refresh_access_token(credentials: Credentials) -> Credentials:
    """
    Refresh an expired access token using the refresh token.
    
    Args:
        credentials: Google OAuth credentials with refresh token
        
    Returns:
        Updated credentials with new access token
        
    Raises:
        Exception: If refresh fails
    """
    from google.auth.transport.requests import Request as GoogleRequest
    
    logger.info("Refreshing access token")
    
    try:
        credentials.refresh(GoogleRequest())
        logger.info("Successfully refreshed access token")
        return credentials
    except Exception as e:
        logger.error(f"Failed to refresh access token: {e}")
        raise
