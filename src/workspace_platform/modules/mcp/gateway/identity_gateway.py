"""
Identity Gateway

Gateway for MCP module to access Identity module data.
Provides cross-module communication without tight coupling.
"""
from typing import Optional, Dict
from sqlalchemy.orm import Session

from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.infrastructure.database import (
    SessionRepository,
    IdentityRepository
)

logger = get_logger(__name__)


class IdentityGateway:
    """
    Gateway to access Identity module from MCP module.
    
    Encapsulates how MCP accesses identity/session data without
    knowing internal implementation details.
    """
    
    def __init__(self, db: Session):
        self.session_repo = SessionRepository(db)
        self.identity_repo = IdentityRepository(db)
    
    def validate_session_token(self, token: str) -> Optional[Dict]:
        """
        Validate a session token and return user credentials.
        
        Args:
            token: Session token from MCP request
        
        Returns:
            Dictionary with user credentials or None if invalid:
            {
                "user_email": str,
                "tenant_id": str,
                "access_token": str,
                "refresh_token": str,
                "token_uri": str,
                "client_id": str,
                "client_secret": str,
            }
        """
        # Get session
        session = self.session_repo.get_by_token(token)
        if not session or not session.is_active:
            logger.warning(f"Invalid or inactive session token: {token[:8]}...")
            return None
        
        # Get identity
        identity = self.identity_repo.get_by_id(str(session.identity_id))
        if not identity:
            logger.error(f"Identity not found for session: {session.identity_id}")
            return None
        
        logger.info(f"✅ Valid session for user: {identity.user_email}")
        
        return {
            "user_email": identity.user_email,
            "tenant_id": str(identity.tenant_id),
            "access_token": identity.access_token,
            "refresh_token": identity.refresh_token,
            "token_uri": identity.token_uri,
            "client_id": identity.client_id,
            "client_secret": identity.client_secret,
        }
