"""
Identity Service

Business logic for Identity management (OAuth, Accounts, Integrations).
Orchestrates repositories and external OAuth services.
"""
import base64
import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.domain.entities import Account, Integration
from workspace_platform.modules.identity.domain.services.oauth_service import OAuthService
from workspace_platform.modules.identity.infrastructure.repositories import (
    TenantRepository,
    AccountRepository,
    IntegrationRepository,
)
from workspace_platform.modules.mcp.domain.registry import get_scopes_for_service as registry_get_scopes

logger = get_logger(__name__)


class IdentityService:
    """
    Service for managing identities and integrations.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.oauth_service = OAuthService()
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
        Initiate the OAuth flow foradding an integration.
        
        Args:
            tenant_id: Tenant identifier
            service: Service name (e.g. 'gmail')
            tools: Optional list of tools to enable
            
        Returns:
            Authorization URL
        """
        # Validate tenant exists
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            # For now, we allow new tenants on the fly? 
            # Or should we fail? The original logic didn't check tenant existence on start,
            # but callback does. Let's start strictly.
            # Actually, current flow allows implicit tenant creation or checks at callback.
            # Let's keep it lenient for the URL generation, but maybe log it.
            pass
        
        return self.oauth_service.create_authorization_url(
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
        credentials = self.oauth_service.exchange_code_for_credentials(code, scopes=scopes)
        
        # 3. Get user info from Google
        # TODO: This should probably be in an adapter/service too, but for now inline is ok
        # or separate method in IdentityService
        user_email = self._get_google_user_email(credentials)
        if not user_email:
            raise HTTPException(status_code=400, detail="Could not get user email from Google")
        
        logger.info(f"User authenticated: {user_email}")
        
        # 4. Get Tenant
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        # 5. Get or Create Account
        account = await self.account_repo.get_by_email(str(tenant.id), user_email)
        
        if not account:
            account = Account(
                id=uuid4(),
                tenant_id=tenant.id,
                email=user_email,
                created_at=datetime.utcnow()
            )
            account = await self.account_repo.create(account)
            logger.info(f"Created new account: {account.id}")
        
        # 6. Check for existing integration
        existing_integration = await self.integration_repo.get_by_account_and_service(
            str(account.id), service
        )
        
        if existing_integration:
            # Update API will handle encryption
            await self.integration_repo.update_tokens(
                str(existing_integration.id),
                credentials.token,
                credentials.refresh_token,
                credentials.expiry
            )
            integration = await self.integration_repo.get_by_id(str(existing_integration.id))
            logger.info(f"Updated existing integration: {integration.id}")
            return integration
        else:
            # Create new
            external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
            mcp_token = str(uuid4())
            
            integration = Integration(
                id=uuid4(),
                account_id=account.id,
                service=service,
                mcp_token=mcp_token,
                access_token=credentials.token,
                refresh_token=credentials.refresh_token,
                token_expiry=credentials.expiry,
                tools=tools,
                created_at=datetime.utcnow(),
                expires_at=datetime.utcnow() + timedelta(days=365),
                is_active=True
            )
            
            # The repo handles encryption on create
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
