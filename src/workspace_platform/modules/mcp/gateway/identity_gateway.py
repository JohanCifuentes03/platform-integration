"""
Identity Gateway (Async)

Gateway for MCP module to access Identity module data.
Provides cross-module communication without tight coupling.
"""
from typing import Optional, Dict, List
from sqlalchemy.ext.asyncio import AsyncSession

from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.infrastructure.database import (
    IntegrationRepository,
    AccountRepository,
)

logger = get_logger(__name__)


class IdentityGateway:
    """
    Gateway to access Identity module from MCP module.
    
    Encapsulates how MCP accesses integration data without
    knowing internal implementation details.
    """
    
    def __init__(self, db: AsyncSession):
        self.integration_repo = IntegrationRepository(db)
        self.account_repo = AccountRepository(db)
    
    async def validate_session_token(self, token: str) -> Optional[Dict]:
        """
        Validate an MCP token and return user credentials with allowed tools.
        
        Args:
            token: MCP token from Integration (mcp_token field)
        
        Returns:
            Dictionary with user credentials and allowed tools, or None if invalid:
            {
                "user_email": str,
                "tenant_id": str,
                "access_token": str,
                "refresh_token": str,
                "token_uri": str,
                "client_id": str,
                "client_secret": str,
                "service": str,
                "allowed_tools": List[str],
            }
        """
        # Get integration by mcp_token
        integration = await self.integration_repo.get_by_mcp_token(token)
        if not integration or not integration.is_active:
            logger.warning(f"Invalid or inactive MCP token: {token[:8]}...")
            return None
        
        # Get account for email
        account = await self.account_repo.get_by_id(str(integration.account_id))
        if not account:
            logger.error(f"Account not found for integration: {integration.id}")
            return None
        
        import os
        client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "")
        client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "")
        
        logger.info(f"✅ Valid MCP token for user: {account.email}, service: {integration.service}, tools: {len(integration.tools or [])}")
        
        return {
            "user_email": account.email,
            "tenant_id": str(account.tenant_id),
            "access_token": integration.access_token,
            "refresh_token": integration.refresh_token,
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_id": client_id,
            "client_secret": client_secret,
            "service": integration.service,
            "allowed_tools": integration.tools or [],
        }
