from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.datastructures import MutableHeaders
from db.database import get_db
from .token_validator import validate_session_token
import logging

logger = logging.getLogger(__name__)

class MCPTokenMiddleware(BaseHTTPMiddleware):
    """
    Middleware to intercept MCP requests, validate 'token' query param,
    and inject credentials into request.state.
    """
    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        # Only check /mcp endpoint
        if request.url.path == "/mcp":
            token = request.query_params.get("token")
            # If no token, let it pass (might be using other auth, or will fail later)
            if not token:
                # Optional: Log or debug
                return await call_next(request)
            
            # Create a DB session manually since we are in middleware
            db_gen = get_db()
            db = next(db_gen)
            try:
                session_token, identity, credentials = validate_session_token(db, token)
                
                if not session_token:
                    logger.warning("Invalid session token provided")
                    return JSONResponse(
                        content={"error": "Invalid or expired session token"},
                        status_code=401
                    )
                
                # Inject into state
                request.state.mcp_credentials = credentials
                request.state.mcp_user_email = identity.user_email
                request.state.mcp_tenant_id = identity.tenant_id
                
                # Inject dummy Authorization header to satisfy FastMCP's internal checks if valid
                headers = MutableHeaders(scope=request.scope)
                headers["authorization"] = f"Bearer session_token_{token[:16]}"
                
            finally:
                db.close()
                
        return await call_next(request)
