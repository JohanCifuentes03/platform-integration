"""
OAuth Service

Handles OAuth 2.1 flow logic.
Migrated from auth/oauth_flow.py - OAuth 2.1 only.
"""
import os
from typing import Optional, List
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from workspace_platform.shared.services import get_logger

logger = get_logger(__name__)


# Import scopes
from workspace_platform.modules.mcp.domain.scopes import get_scopes_for_tools

DEFAULT_SCOPES = get_scopes_for_tools()


class OAuthService:
    """Service for handling Google OAuth 2.1 flow"""
    
    def __init__(self):
        """Initialize OAuth service with credentials from environment"""
        self.client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
        self.external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
        
        if not self.client_id or not self.client_secret:
            raise ValueError(
                "Google OAuth credentials not configured. "
                "Set GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET"
            )
    
    def get_redirect_uri(self) -> str:
        """Get OAuth redirect URI"""
        return f"{self.external_url}/identity/callback"
    
    def create_authorization_url(
        self,
        tenant_id: str,
        user_email: Optional[str] = None,
        scopes: Optional[List[str]] = None
    ) -> str:
        """
        Create OAuth authorization URL.
        
        Args:
            tenant_id: Tenant identifier
            user_email: Optional email hint
            scopes: Optional custom scopes (uses DEFAULT_SCOPES if not provided)
        
        Returns:
            Authorization URL for user to visit
        """
        # Build client config
        client_config = {
            "web": {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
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
            redirect_uri=self.get_redirect_uri()
        )
        
        # Build state parameter
        state = tenant_id
        if user_email:
            state = f"{tenant_id}:{user_email}"
        
        # Generate authorization URL
        auth_url, _ = flow.authorization_url(
            access_type='offline',           # Get refresh token
            include_granted_scopes='true',
            state=state,
            prompt='consent'                 # Force consent for refresh token
        )
        
        logger.info(
            f"Created OAuth URL for tenant={tenant_id}, scopes={len(scopes_to_use)}"
        )
        
        return auth_url
    
    def exchange_code_for_credentials(
        self,
        code: str,
        scopes: Optional[List[str]] = None
    ) -> Credentials:
        """
        Exchange authorization code for credentials.
        
        Args:
            code: Authorization code from callback
            scopes: Scopes to request (uses DEFAULT_SCOPES if not provided)
        
        Returns:
            Google Credentials object
        """
        # Build client config
        client_config = {
            "web": {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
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
            redirect_uri=self.get_redirect_uri()
        )
        
        # Fetch token
        flow.fetch_token(code=code)
        
        logger.info("Exchanged code for credentials")
        
        return flow.credentials
