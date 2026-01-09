"""
Simplified server configuration.
Uses FastMCP server.run() directly with management routes added as custom routes.
"""
import logging
import os
from typing import List, Optional
from importlib import metadata

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.middleware import Middleware

from fastmcp import FastMCP
from fastmcp.server.auth.providers.google import GoogleProvider

from auth.oauth21_session_store import get_oauth21_session_store, set_auth_provider
from auth.google_auth import handle_auth_callback, start_auth_flow, check_client_secrets
from auth.mcp_session_middleware import MCPSessionMiddleware
from auth.oauth_responses import (
    create_error_response,
    create_success_response,
    create_server_error_response,
)
from auth.auth_info_middleware import AuthInfoMiddleware
from auth.scopes import SCOPES, get_current_scopes  # noqa
from core.config import (
    USER_GOOGLE_EMAIL,
    get_transport_mode,
    set_transport_mode as _set_transport_mode,
    get_oauth_redirect_uri as get_oauth_redirect_uri_for_current_mode,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_auth_provider: Optional[GoogleProvider] = None
_legacy_callback_registered = False

session_middleware = Middleware(MCPSessionMiddleware)


# Standard FastMCP instance for MCP tools
server = FastMCP(
    name="google_workspace",
    auth=None,
)

# Add the  AuthInfo middleware to inject authentication into FastMCP context
auth_info_middleware = AuthInfoMiddleware()
server.add_middleware(auth_info_middleware)

# Add MCP Token Middleware
from auth.mcp_token_middleware import MCPTokenMiddleware
server.add_middleware(MCPTokenMiddleware)

# Add management routes manually
from api.routes import (
    authorize_user,
    oauth_callback,
    list_identities,
    create_session,
    list_active_sessions,
    revoke_session
)

@server.custom_route("/management/health", methods=["GET"])
async def management_health(request):
    return JSONResponse({"status":"ok"})

@server.custom_route("/management/authorize", methods=["POST"])
async def management_authorize(request):
    from api.schemas import AuthorizeRequest
    import json
    body = await request.body()
    data = json.loads(body)
    auth_req = AuthorizeRequest(**data)
    result = authorize_user(auth_req)
    return JSONResponse(result)

@server.custom_route("/management/callback", methods=["GET"])
async def management_callback(request):
    from db.database import get_db
    code = request.query_params.get("code")
    state = request.query_params.get("state")
    db = next(get_db())
    try:
        result = oauth_callback(code=code, state=state, db=db)
        return JSONResponse(result)
    finally:
        db.close()

@server.custom_route("/management/identities", methods=["GET"])
async def management_identities(request):
    from db.database import get_db
    tenant_id = request.query_params.get("tenant_id")
    db = next(get_db())
    try:
        result = list_identities(tenant_id=tenant_id, db=db)
        return JSONResponse([r.__dict__ for r in result])
    finally:
        db.close()

@server.custom_route("/management/sessions", methods=["GET", "POST", "DELETE"])
async def management_sessions(request):
    from db.database import get_db
    from api.schemas import SessionTokenCreate
    import json
    
    db = next(get_db())
    try:
        if request.method == "GET":
            result = list_active_sessions(db=db)
            return JSONResponse([r.__dict__ for r in result])
        elif request.method == "POST":
            body = await request.body()
            data = json.loads(body)
            req = SessionTokenCreate(**data)
            result = create_session(request=req, db=db)
            return JSONResponse(result)
    finally:
        db.close()

@server.custom_route("/management/sessions/{token}", methods=["DELETE"])
async def management_sessions_delete(request):
    from db.database import get_db
    token = request.path_params.get("token")
    db = next(get_db())
    try:
        result = revoke_session(token=token, db=db)
        return JSONResponse(result)
    finally:
        db.close()

logger.info("Management API routes registered at /management/*")
logger.info("MCP server ready with streamable-http support")

# Rest of the file continues...
