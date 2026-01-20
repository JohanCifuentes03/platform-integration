"""
Session Token Middleware (Async)

Validates MCP session tokens and injects credentials into request.state.
Uses IdentityGateway to access Identity module data.
"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from workspace_platform.shared.database import AsyncSessionLocal
from workspace_platform.shared.services import get_logger
from workspace_platform.modules.mcp.gateway import IdentityGateway

logger = get_logger(__name__)


class SessionTokenMiddleware(BaseHTTPMiddleware):
    """
    Middleware to validate session tokens for MCP requests.
    
    Extracts token from query parameter, validates via IdentityGateway,
    and injects credentials into request.state for tools to use.
    """
    
    async def dispatch(self, request: Request, call_next):
        """Process request and inject credentials if valid token"""
        
        # Only process MCP requests
        if not request.url.path.startswith("/mcp"):
            return await call_next(request)
        
        # Extract token from query params
        token = request.query_params.get("token")
        
        if not token:
            logger.warning("MCP request without token")
            request.state.authenticated = False
            return await call_next(request)
        
        # Validate token via IdentityGateway using async session
        async with AsyncSessionLocal() as db:
            try:
                gateway = IdentityGateway(db)
                user_data = await gateway.validate_session_token(token)
                
                if not user_data:
                    logger.warning(f"Invalid session token: {token[:8]}...")
                    request.state.authenticated = False
                    return await call_next(request)
                
                # Inject credentials into request.state
                request.state.authenticated = True
                request.state.user_email = user_data["user_email"]
                request.state.tenant_id = user_data["tenant_id"]
                request.state.google_access_token = user_data["access_token"]
                request.state.google_refresh_token = user_data["refresh_token"]
                request.state.google_token_uri = user_data.get("token_uri")
                request.state.google_client_id = user_data.get("client_id")
                request.state.google_client_secret = user_data.get("client_secret")
                # Tool filtering
                request.state.service = user_data.get("service")
                request.state.allowed_tools = user_data.get("allowed_tools", [])
                
                logger.info(f"✅ Authenticated MCP request: {user_data['user_email']}, allowed_tools: {len(request.state.allowed_tools)}")
                
            except Exception as e:
                logger.error(f"Error validating token: {e}")
                request.state.authenticated = False
        
        return await call_next(request)
