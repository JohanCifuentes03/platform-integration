"""
Identity Service

Orchestrates the OAuth flow for creating identities (accounts/integrations).
"""
import base64
import json
import os
from datetime import datetime, timedelta
from typing import Optional, List

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
from uuid import uuid4

from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.domain.entities import Account, Integration
from workspace_platform.modules.identity.infrastructure.adapters import OAuthAdapter
from workspace_platform.modules.identity.infrastructure.repositories import (
    TenantRepository,
    AccountRepository,
    IntegrationRepository,
)
from workspace_platform.modules.mcp.domain.registry import get_scopes_for_service as registry_get_scopes

logger = get_logger(__name__)


class IdentityService:
    """
    Service for orchestrating OAuth flow and creating identities.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.oauth_adapter = OAuthAdapter()
        self.tenant_repo = TenantRepository(db)
        self.account_repo = AccountRepository(db)
        self.integration_repo = IntegrationRepository(db)
    
    async def initiate_integration(
        self,
        tenant_id: str,
        service: str,
        tools: Optional[List[str]] = None
    ) -> str:
        """
        Initiate the OAuth flow for adding an integration.
        
        Args:
            tenant_id: Tenant identifier
            service: Service name (e.g. 'gmail')
            tools: Optional list of tools to enable
            
        Returns:
            Authorization URL
        """
        return self.oauth_adapter.create_authorization_url(
            tenant_id=tenant_id,
            service=service,
            tools=tools
        )
    
    async def complete_integration(
        self,
        code: str,
        state: str
    ) -> Integration:
        """
        Complete the OAuth flow (Callback).
        
        Args:
            code: Authorization code
            state: State parameter
            
        Returns:
            Created/Updated Integration entity
        """
        # 1. Decode state
        try:
            state_json = base64.urlsafe_b64decode(state.encode()).decode()
            state_data = json.loads(state_json)
            tenant_id = state_data["tenant_id"]
            service = state_data["service"]
            tools = state_data.get("tools", [])
        except Exception as e:
            logger.error(f"Failed to decode state: {e}")
            raise HTTPException(status_code=400, detail="Invalid state parameter")
        
        logger.info(f"Completing integration for tenant={tenant_id}, service={service}")
        
        # 2. Exchange code for credentials
        scopes = registry_get_scopes(service)
        credentials = self.oauth_adapter.exchange_code_for_credentials(code, scopes=scopes)
        
        # 3. Get user info from Google
        user_email = self._get_google_user_email(credentials)
        if not user_email:
            raise HTTPException(status_code=400, detail="Could not get user email from Google")
        
        logger.info(f"User authenticated: {user_email}")
        
        # 4. Get Tenant
        tenant = await self.tenant_repo.get_by_id(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        # 5. Get or Create Account
        account = await self.account_repo.get_by_email(tenant.id, user_email)
        
        if not account:
            account = Account(
                id=str(uuid4()),
                tenant_id=tenant.id,
                email=user_email,
                created_at=datetime.utcnow()
            )
            account = await self.account_repo.create(account)
            logger.info(f"Created new account: {account.id}")
        
        # 6. Create new integration (each integration is independent)
        external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
        mcp_token = str(uuid4())
        
        integration = Integration(
            id=str(uuid4()),
            account_id=account.id,
            service=service,
            mcp_token=mcp_token,
            access_token=credentials.token,
            refresh_token=credentials.refresh_token,
            token_expiry=credentials.expiry,
            tools=tools,
            created_at=datetime.utcnow(),
            expires_at=None,
            is_active=True
        )
        
        integration = await self.integration_repo.create(integration)
        logger.info(f"Created new integration: {integration.id}")
        return integration

    def _get_google_user_email(self, credentials) -> Optional[str]:
        """Helper to get user email from Google credentials"""
        try:
            from googleapiclient.discovery import build
            userinfo_service = build('oauth2', 'v2', credentials=credentials)
            user_info = userinfo_service.userinfo().get().execute()
            return user_info.get('email')
        except Exception as e:
            logger.error(f"Failed to get user info: {e}")
            return None
