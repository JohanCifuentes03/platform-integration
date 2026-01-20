"""
Identity Service

Business logic for Identity management (OAuth, Accounts, Integrations).
Orchestrates repositories and external OAuth services.
"""
import base64
import json
import os
from datetime import datetime, timedelta, timezone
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
                created_at=datetime.now(timezone.utc)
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
                created_at=datetime.now(timezone.utc),
                expires_at=datetime.now(timezone.utc) + timedelta(days=365),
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

    # ============================================
    # Tenant Management
    # ============================================
    
    async def list_tenants(self) -> List[Dict[str, Any]]:
        """Get all tenants"""
        tenants = await self.tenant_repo.get_all()
        return [
            {
                "id": str(t.id),
                "name": t.name,
                "created_at": t.created_at,
                "is_active": t.is_active
            }
            for t in tenants
        ]
    
    async def get_tenant(self, tenant_id: str) -> Dict[str, Any]:
        """Get tenant by ID or name with account count"""
        # Try by name first, then by ID
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            tenant = await self.tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        # Count accounts
        accounts = await self.account_repo.get_by_tenant(str(tenant.id))
        
        return {
            "id": str(tenant.id),
            "name": tenant.name,
            "created_at": tenant.created_at,
            "is_active": tenant.is_active,
            "accounts_count": len(accounts)
        }
    
    async def delete_tenant(self, tenant_id: str) -> Dict[str, str]:
        """Delete a tenant and all associated data"""
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            tenant = await self.tenant_repo.get_by_id(tenant_id)
        
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        success = await self.tenant_repo.delete(str(tenant.id))
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete tenant")
        
        logger.info(f"Deleted tenant: {tenant_id}")
        return {"message": f"Tenant {tenant_id} deleted"}
    
    # ============================================
    # Account Management
    # ============================================
    
    async def list_accounts(self, tenant_id: str) -> Dict[str, Any]:
        """List all accounts for a tenant with integration counts"""
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        accounts_list = await self.account_repo.get_by_tenant(str(tenant.id))
        
        accounts = []
        for account in accounts_list:
            integrations = await self.integration_repo.get_by_account(str(account.id))
            active_integrations = sum(1 for i in integrations if i.is_active)
            
            accounts.append({
                "identity_id": str(account.id),
                "user_email": account.email,
                "created_at": account.created_at,
                "active_sessions": active_integrations
            })
        
        return {
            "tenant_id": tenant_id,
            "accounts": accounts
        }
    
    async def get_account(self, account_id: str) -> Dict[str, Any]:
        """Get account details with integrations"""
        account = await self.account_repo.get_by_id(account_id)
        if not account:
            raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
        
        integrations = await self.integration_repo.get_by_account(account_id)
        
        return {
            "id": str(account.id),
            "tenant_id": str(account.tenant_id),
            "email": account.email,
            "created_at": account.created_at,
            "updated_at": account.updated_at,
            "integrations": [
                {
                    "id": str(i.id),
                    "service": i.service,
                    "is_active": i.is_active,
                    "tools": i.tools or []
                }
                for i in integrations
            ]
        }
    
    async def delete_account(self, account_id: str) -> Dict[str, str]:
        """Delete an account and all its integrations"""
        account = await self.account_repo.get_by_id(account_id)
        if not account:
            raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
        
        success = await self.account_repo.delete(account_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete account")
        
        logger.info(f"Deleted account: {account_id}")
        return {"message": f"Account {account_id} deleted"}
    
    # ============================================
    # Integration Management
    # ============================================
    
    async def list_integrations(self, tenant_id: str) -> List[Dict[str, Any]]:
        """List all integrations for a tenant"""
        tenant = await self.tenant_repo.get_by_name(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        accounts = await self.account_repo.get_by_tenant(str(tenant.id))
        
        integrations = []
        for account in accounts:
            account_integrations = await self.integration_repo.get_by_account(str(account.id))
            for integration in account_integrations:
                integrations.append({
                    "integration_id": str(integration.id),
                    "account_id": str(integration.account_id),
                    "service": integration.service,
                    "mcp_token": integration.mcp_token,
                    "tools": integration.tools or [],
                    "email": account.email,
                    "created_at": integration.created_at,
                    "expires_at": integration.expires_at,
                    "is_active": integration.is_active
                })
        
        return integrations
    
    async def get_integration(self, integration_id: str) -> Dict[str, Any]:
        """Get integration details by ID"""
        integration = await self.integration_repo.get_by_id(integration_id)
        if not integration:
            raise HTTPException(status_code=404, detail=f"Integration {integration_id} not found")
        
        account = await self.account_repo.get_by_id(str(integration.account_id))
        
        external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
        mcp_url = f"{external_url}/mcp?token={integration.mcp_token}"
        
        return {
            "id": str(integration.id),
            "account_id": str(integration.account_id),
            "email": account.email if account else None,
            "service": integration.service,
            "mcp_token": integration.mcp_token,
            "mcp_url": mcp_url,
            "tools": integration.tools or [],
            "created_at": integration.created_at,
            "expires_at": integration.expires_at,
            "is_active": integration.is_active
        }
    
    async def delete_integration(self, integration_id: str) -> Dict[str, str]:
        """Delete/revoke an integration"""
        integration = await self.integration_repo.get_by_id(integration_id)
        if not integration:
            raise HTTPException(status_code=404, detail=f"Integration {integration_id} not found")
        
        success = await self.integration_repo.delete(integration_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete integration")
        
        logger.info(f"Deleted integration: {integration_id}")
        return {"message": f"Integration {integration_id} deleted"}

