"""
OAuth Service

Handles OAuth 2.1 flow logic.
Migrated from auth/oauth_flow.py - OAuth 2.1 only.
"""
import os
import json
from typing import Optional, List
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from workspace_platform.shared.services import get_logger
from workspace_platform.modules.mcp.domain.registry import (
    get_scopes_for_service,
    get_tool_ids_for_service,
    validate_tools,
)

logger = get_logger(__name__)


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
        service: str,
        tools: Optional[List[str]] = None,
        user_email: Optional[str] = None,
    ) -> str:
        """
        Create OAuth authorization URL.
        
        Args:
            tenant_id: Tenant identifier
            service: Service to authorize (gmail, sheets, calendar, etc.)
            tools: Optional list of specific tools to enable (uses all if not provided)
            user_email: Optional email hint
        
        Returns:
            Authorization URL for user to visit
        """
        # Validate service and tools
        if tools and not validate_tools(service, tools):
            raise ValueError(f"Invalid tools for service {service}")
        
        # Get scopes for the service (all scopes for the service)
        scopes = get_scopes_for_service(service)
        if not scopes:
            raise ValueError(f"Unknown service: {service}")
        
        # If no tools specified, use all tools for the service
        if not tools:
            tools = get_tool_ids_for_service(service)
        
        # Build client config
        client_config = {
            "web": {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        }
        
        # Create flow
        flow = Flow.from_client_config(
            client_config,
            scopes=scopes,
            redirect_uri=self.get_redirect_uri()
        )
        
        # Build state parameter: tenant:service:tools_json
        # Using JSON for tools to handle the list properly
        state_data = {
            "tenant_id": tenant_id,
            "service": service,
            "tools": tools
        }
        import base64
        state = base64.urlsafe_b64encode(json.dumps(state_data).encode()).decode()
        
        # Generate authorization URL
        auth_url, _ = flow.authorization_url(
            access_type='offline',           # Get refresh token
            state=state,
            prompt='consent'                 # Force consent for refresh token
        )
        
        logger.info(
            f"Created OAuth URL for tenant={tenant_id}, service={service}, tools={len(tools)}"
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
            scopes: Scopes (not used for validation, only for flow creation)
        
        Returns:
            Google Credentials object
        """
        import requests
        
        # Exchange code directly via token endpoint to avoid scope validation issues
        # Google may return more scopes than requested (previously granted scopes)
        token_response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": self.get_redirect_uri(),
            }
        )
        
        if token_response.status_code != 200:
            raise ValueError(f"Token exchange failed: {token_response.text}")
        
        token_data = token_response.json()
        
        # Create credentials from token data
        from google.oauth2.credentials import Credentials
        credentials = Credentials(
            token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=self.client_id,
            client_secret=self.client_secret,
        )
        
        # Set expiry if provided
        if "expires_in" in token_data:
            from datetime import datetime, timedelta, timezone
            credentials.expiry = datetime.now(timezone.utc) + timedelta(seconds=token_data["expires_in"])
        
        logger.info("Exchanged code for credentials")
        
        return credentials
