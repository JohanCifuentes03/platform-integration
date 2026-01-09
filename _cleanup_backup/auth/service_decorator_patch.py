"""
Patch file for auth/service_decorator.py

This file contains the updated get_authenticated_google_service_oauth21 function
that detects credentials injected by the new SessionTokenMiddleware.

To apply: Replace lines 204-240 in service_decorator.py with this content.
"""

# Replace the get_authenticated_google_service_oauth21 function with this:

async def get_authenticated_google_service_oauth21(
    service_name: str,
    version: str,
    tool_name: str,
    user_google_email: str,
    required_scopes: List[str],
    session_id: Optional[str] = None,
    auth_token_email: Optional[str] = None,
    allow_recent_auth: bool = False,
) -> tuple[Any, str]:
    """
    OAuth 2.1 authentication using the session store with security validation.
    
    Priority order for credentials:
    1. SessionTokenMiddleware injected credentials (request.state.authenticated)
    2. Legacy MCPTokenMiddleware (request.state.mcp_credentials)
    3. OAuth 2.1 provider with access token
    4. OAuth 2.1 session store
    """
    # PRIORITY 1: Check for credentials injected by NEW SessionTokenMiddleware
    try:
        from fastmcp.server.dependencies import get_http_request
        from google.oauth2.credentials import Credentials
        import os
        
        http_request = get_http_request()
        
        # NEW: SessionTokenMiddleware sets request.state.authenticated = True
        if (http_request and 
            hasattr(http_request.state, 'authenticated') and 
            http_request.state.authenticated):
            
            resolved_email = http_request.state.user_email
            tenant_id = http_request.state.tenant_id
            access_token = http_request.state.google_access_token
            refresh_token = http_request.state.google_refresh_token
            
            logger.info(
                f"[{tool_name}] ✅  Using credentials from SessionTokenMiddleware: "
                f"user={resolved_email}, tenant={tenant_id}"
            )
            
            # Build Google credentials from injected tokens
            credentials = Credentials(
                token=access_token,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
                client_secret=os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
                scopes=required_scopes  # Use required scopes
            )
            
            # Build service
            service = build(service_name, version, credentials=credentials)
            logger.info(
                f"[{tool_name}] Authenticated {service_name} v{version} "
                f"for {resolved_email} via session token (tenant: {tenant_id})"
            )
            return service, resolved_email
        
        # LEGACY: Check for OLD mcp_token_middleware for backward compatibility
        elif http_request and hasattr(http_request.state, 'mcp_credentials'):
            credentials = http_request.state.mcp_credentials
            resolved_email = http_request.state.mcp_user_email
            tenant_id = http_request.state.mcp_tenant_id
            
            logger.info(
                f"[{tool_name}] Using credentials from LEGACY token middleware "
                f"for {resolved_email} (tenant: {tenant_id})"
            )
            
            scopes_available = set(credentials.scopes or [])
            if not all(scope in scopes_available for scope in required_scopes):
                raise GoogleAuthenticationError(
                    f"Injected credentials lack required scopes. "
                    f"Need: {required_scopes}, Have: {sorted(scopes_available)}"
                )
            
            service = build(service_name, version, credentials=credentials)
            logger.info(
                f"[{tool_name}] Authenticated {service_name} for {resolved_email} "
                f"via LEGACY session token"
            )
            return service, resolved_email
            
    except Exception as e:
        logger.debug(f"[{tool_name}] No injected credentials from middleware: {e}")

    # PRIORITY 2: OAuth 2.1 Provider with access token
    provider = get_auth_provider()
    access_token = get_access_token()

    if provider and access_token:
        token_email = None
        if getattr(access_token, "claims", None):
            token_email = access_token.claims.get("email")

        resolved_email = token_email or auth_token_email or user_google_email
        if not resolved_email:
            raise GoogleAuthenticationError(
                "Authenticated user email could not be determined from access token."
            )

        if auth_token_email and token_email and token_email != auth_token_email:
            raise GoogleAuthenticationError(
                "Access token email does not match authenticated session context."
            )

        if token_email and user_google_email and token_email != user_google_email:
            raise GoogleAuthenticationError(
                f"Authenticated account {token_email} does not match requested user {user_google_email}."
            )

        credentials = ensure_session_from_access_token(
            access_token, resolved_email, session_id
        )
        if not credentials:
            raise GoogleAuthenticationError(
                "Unable to build Google credentials from authenticated access token."
            )

        scopes_available = set(credentials.scopes or [])
        if not scopes_available and getattr(access_token, "scopes", None):
            scopes_available = set(access_token.scopes)

        if not all(scope in scopes_available for scope in required_scopes):
            raise GoogleAuthenticationError(
                f"OAuth credentials lack required scopes. Need: {required_scopes}, Have: {sorted(scopes_available)}"
            )

        service = build(service_name, version, credentials=credentials)
        logger.info(f"[{tool_name}] Authenticated {service_name} for {resolved_email}")
        return service, resolved_email

    # PRIORITY 3: OAuth 2.1 Session Store
    store = get_oauth21_session_store()

    # Use the validation method to ensure session can only access its own credentials
    credentials = store.get_credentials_with_validation(
        requested_user_email=user_google_email,
        session_id=session_id,
        auth_token_email=auth_token_email,
        allow_recent_auth=allow_recent_auth,
    )

    if not credentials:
        raise GoogleAuthenticationError(
            f"Access denied: Cannot retrieve credentials for {user_google_email}. "
            f"You can only access credentials for your authenticated account."
        )

    if not credentials.scopes:
        scopes_available = set(required_scopes)
    else:
        scopes_available = set(credentials.scopes)

    if not all(scope in scopes_available for scope in required_scopes):
        raise GoogleAuthenticationError(
            f"OAuth 2.1 credentials lack required scopes. Need: {required_scopes}, Have: {sorted(scopes_available)}"
        )

    service = build(service_name, version, credentials=credentials)
    logger.info(f"[{tool_name}] Authenticated {service_name} for {user_google_email}")

    return service, user_google_email
