"""
Middleware to validate session tokens and inject credentials into request state.

This middleware validates multi-tenant session tokens and injects Google OAuth
credentials into the request state for use by MCP tools.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from sqlalchemy.orm import Session
import logging
from datetime import datetime

from db.database import SessionLocal
from db.models import SessionToken, Identity
from auth.encryption import decrypt_token

logger = logging.getLogger(__name__)


class SessionTokenMiddleware(BaseHTTPMiddleware):
    """
    Validates session tokens for MCP requests and injects credentials.
    
    This middleware runs for ALL requests and:
    1. Checks if request is to /mcp/*
    2. Extracts Bearer token from Authorization header
    3. Validates session token in database
    4. Decrypts and injects Google credentials into request.state
    
    The injected credentials can be accessed by tools via request.state:
    - request.state.authenticated (bool)
    - request.state.user_email (str)
    - request.state.tenant_id (str)
    - request.state.google_access_token (str)
    - request.state.google_refresh_token (str)
    - request.state.token_expiry (datetime)
    """
    
    async def dispatch(self, request: Request, call_next):
        """Process request and validate session token if accessing MCP endpoints."""
        
        # Only process requests to MCP endpoints
        if not request.url.path.startswith("/mcp"):
            return await call_next(request)
        
        # Extract token from query parameter OR Authorization header
        token_str = None
        
        # Option 1: Token in query parameter (?token=XXX)
        token_str = request.query_params.get("token")
        
        # Option 2: Token in Authorization header (Bearer XXX)
        if not token_str:
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                token_str = auth_header[7:]  # Remove "Bearer " prefix
        
        if not token_str:
            logger.warning(
                f"MCP request without token: {request.url.path} "
                f"from {request.client.host if request.client else 'unknown'}"
            )
            return JSONResponse(
                status_code=401,
                content={
                    "error": "Unauthorized",
                    "message": "Session token required for MCP endpoints",
                    "hint": "Include token as query parameter (?token=YOUR_TOKEN) or Authorization header (Bearer YOUR_TOKEN)"
                }
            )
        
        # Validate token in database
        db = SessionLocal()
        try:
            session_token = db.query(SessionToken).filter(
                SessionToken.token == token_str,
                SessionToken.is_active == True
            ).first()
            
            if not session_token:
                logger.warning(
                    f"Invalid or inactive session token: {token_str[:8]}... "
                    f"from {request.client.host if request.client else 'unknown'}"
                )
                return JSONResponse(
                    status_code=401,
                    content={
                        "error": "Unauthorized",
                        "message": "Invalid or inactive session token"
                    }
                )
            
            # Check expiration
            if session_token.expires_at and session_token.expires_at < datetime.utcnow():
                logger.warning(
                    f"Expired session token: {token_str[:8]}... "
                    f"(expired at {session_token.expires_at})"
                )
                # Mark as inactive
                session_token.is_active = False
                db.commit()
                return JSONResponse(
                    status_code=401,
                    content={
                        "error": "Unauthorized",
                        "message": "Session token has expired",
                        "expired_at": session_token.expires_at.isoformat()
                    }
                )
            
            # Load identity and credentials
            identity = db.query(Identity).filter(
                Identity.id == session_token.identity_id
            ).first()
            
            if not identity:
                logger.error(
                    f"Session token {token_str[:8]}... has no associated identity. "
                    f"This should not happen - data integrity issue."
                )
                return JSONResponse(
                    status_code=500,
                    content={
                        "error": "Internal server error",
                        "message": "Identity not found for session"
                    }
                )
            
            # Decrypt credentials
            try:
                access_token = decrypt_token(identity.access_token)
                refresh_token = decrypt_token(identity.refresh_token)
            except Exception as e:
                logger.error(
                    f"Failed to decrypt credentials for identity {identity.id}: {e}",
                    exc_info=True
                )
                return JSONResponse(
                    status_code=500,
                    content={
                        "error": "Internal server error",
                        "message": "Failed to decrypt credentials"
                    }
                )
            
            # Inject into request.state for tools to access
            request.state.authenticated = True
            request.state.user_email = identity.user_email
            request.state.tenant_id = identity.tenant_id
            request.state.google_access_token = access_token
            request.state.google_refresh_token = refresh_token
            request.state.token_expiry = identity.expiry  # Fixed: use 'expiry' field
            request.state.identity_id = identity.id
            
            logger.info(
                f"✅ Authenticated MCP request: user={identity.user_email}, "
                f"tenant={identity.tenant_id}, path={request.url.path}"
            )
            
        except Exception as e:
            logger.error(
                f"Unexpected error validating session token: {e}",
                exc_info=True
            )
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Internal server error",
                    "message": "Failed to validate session token"
                }
            )
        finally:
            db.close()
        
        # Continue to MCP server with injected credentials
        response = await call_next(request)
        
        # Add tenant info to response headers for debugging
        response.headers["X-Tenant-ID"] = request.state.tenant_id
        response.headers["X-User-Email"] = request.state.user_email
        
        return response
