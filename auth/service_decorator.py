"""
Simplified service decorator for OAuth 2.1 ONLY.

This version ONLY supports OAuth 2.1 with SessionTokenMiddleware.
All legacy auth methods (OAuth 2.0, service account, stateless) have been removed.

Credentials MUST be injected by SessionTokenMiddleware in request.state.

BACKWARD COMPATIBLE: Supports the old decorator signature:
@require_google_service("gmail", "gmail_read")
"""
import logging
import os
from functools import wraps
from typing import List, Any, Callable, Optional, Tuple, Union

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from fastmcp.server.dependencies import get_http_request

# Import specific scope constants that tools use
from auth.scopes import (
    GMAIL_READONLY_SCOPE, GMAIL_SEND_SCOPE, GMAIL_COMPOSE_SCOPE, 
    GMAIL_MODIFY_SCOPE, GMAIL_LABELS_SCOPE, GMAIL_SETTINGS_BASIC_SCOPE,
    DRIVE_READONLY_SCOPE, DRIVE_FILE_SCOPE,
    DOCS_READONLY_SCOPE, DOCS_WRITE_SCOPE,
    CALENDAR_READONLY_SCOPE, CALENDAR_EVENTS_SCOPE,
    SHEETS_READONLY_SCOPE, SHEETS_WRITE_SCOPE,
    CHAT_READONLY_SCOPE, CHAT_WRITE_SCOPE, CHAT_SPACES_SCOPE,
    FORMS_BODY_SCOPE, FORMS_BODY_READONLY_SCOPE, FORMS_RESPONSES_READONLY_SCOPE,
    SLIDES_SCOPE, SLIDES_READONLY_SCOPE,
    TASKS_SCOPE, TASKS_READONLY_SCOPE,
    CUSTOM_SEARCH_SCOPE,
)

logger = logging.getLogger(__name__)


class GoogleAuthenticationError(Exception):
    """Raised when Google authentication fails."""
    pass


# Service configuration mapping (for backward compatibility)
SERVICE_CONFIGS = {
    "gmail": {"service": "gmail", "version": "v1"},
    "drive": {"service": "drive", "version": "v3"},
    "calendar": {"service": "calendar", "version": "v3"},
    "docs": {"service": "docs", "version": "v1"},
    "sheets": {"service": "sheets", "version": "v4"},
    "chat": {"service": "chat", "version": "v1"},
    "forms": {"service": "forms", "version": "v1"},
    "slides": {"service": "slides", "version": "v1"},
    "tasks": {"service": "tasks", "version": "v1"},
    "customsearch": {"service": "customsearch", "version": "v1"},
}


# Scope group definitions (for backward compatibility)
SCOPE_GROUPS = {
    # Gmail scopes
    "gmail_read": GMAIL_READONLY_SCOPE,
    "gmail_send": GMAIL_SEND_SCOPE,
    "gmail_compose": GMAIL_COMPOSE_SCOPE,
    "gmail_modify": GMAIL_MODIFY_SCOPE,
    "gmail_labels": GMAIL_LABELS_SCOPE,
    "gmail_settings_basic": GMAIL_SETTINGS_BASIC_SCOPE,
    # Drive scopes
    "drive_read": DRIVE_READONLY_SCOPE,
    "drive_file": DRIVE_FILE_SCOPE,
    # Docs scopes
    "docs_read": DOCS_READONLY_SCOPE,
    "docs_write": DOCS_WRITE_SCOPE,
    # Calendar scopes
    "calendar_read": CALENDAR_READONLY_SCOPE,
    "calendar_events": CALENDAR_EVENTS_SCOPE,
    # Sheets scopes
    "sheets_read": SHEETS_READONLY_SCOPE,
    "sheets_write": SHEETS_WRITE_SCOPE,
    # Chat scopes
    "chat_read": CHAT_READONLY_SCOPE,
    "chat_write": CHAT_WRITE_SCOPE,
    "chat_spaces": CHAT_SPACES_SCOPE,
    # Forms scopes
    "forms": FORMS_BODY_SCOPE,
    "forms_read": FORMS_BODY_READONLY_SCOPE,
    "forms_responses_read": FORMS_RESPONSES_READONLY_SCOPE,
    # Slides scopes
    "slides": SLIDES_SCOPE,
    "slides_read": SLIDES_READONLY_SCOPE,
    # Tasks scopes
    "tasks": TASKS_SCOPE,
    "tasks_read": TASKS_READONLY_SCOPE,
    # Custom Search scope
    "customsearch": CUSTOM_SEARCH_SCOPE,
}


def _resolve_scopes(scopes: Union[str, List[str]]) -> List[str]:
    """Resolve scope names to actual scope URLs."""
    if isinstance(scopes, str):
        if scopes in SCOPE_GROUPS:
            return [SCOPE_GROUPS[scopes]]
        else:
            return [scopes]
    
    resolved = []
    for scope in scopes:
        if scope in SCOPE_GROUPS:
            resolved.append(SCOPE_GROUPS[scope])
        else:
            resolved.append(scope)
    return resolved


async def get_authenticated_google_service_oauth21(
    service_name: str,
    version: str,
    tool_name: str,
    required_scopes: List[str],
) -> Tuple[Any, str]:
    """
    Get authenticated Google service using OAuth 2.1 credentials.
    
    This is the ONLY authentication method now.
    Credentials MUST be injected by SessionTokenMiddleware in request.state.
    
    Args:
        service_name: Google service name (e.g., 'gmail', 'drive')
        version: Service version (e.g., 'v1')
        tool_name: Name of the tool calling this function
        required_scopes: List of required OAuth scopes
        
    Returns:
        Tuple of (service, user_email)
        
    Raises:
        GoogleAuthenticationError: If not authenticated or credentials missing
        RuntimeError: If HTTP request not available
    """
    # Get HTTP request
    try:
        http_request = get_http_request()
    except Exception as e:
        logger.error(f"[{tool_name}] Failed to get HTTP request: {e}")
        raise RuntimeError(
            f"[{tool_name}] No HTTP request available. "
            f"This tool can only be called via HTTP MCP endpoint."
        )
    
    if not http_request:
        raise RuntimeError(f"[{tool_name}] No HTTP request available")
    
    # Check for SessionTokenMiddleware credentials
    if not (hasattr(http_request.state, 'authenticated') and 
            http_request.state.authenticated):
        raise GoogleAuthenticationError(
            f"[{tool_name}] Not authenticated. "
            f"Request must include valid session token in URL: ?token=SESSION_TOKEN"
        )
    
    # Extract credentials from request.state (injected by SessionTokenMiddleware)
    user_email = http_request.state.user_email
    tenant_id = http_request.state.tenant_id
    access_token = http_request.state.google_access_token
    refresh_token = http_request.state.google_refresh_token
    token_expiry = getattr(http_request.state, 'token_expiry', None)
    
    logger.info(
        f"[{tool_name}] ✅ Using OAuth 2.1 credentials: "
        f"user={user_email}, tenant={tenant_id}"
    )
    
    # Build Google Credentials
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        raise GoogleAuthenticationError(
            f"[{tool_name}] OAuth credentials not configured in environment. "
            f"Set GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET"
        )
    
    credentials = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=required_scopes,
    )
    
    if token_expiry:
        credentials.expiry = token_expiry
    
    # Check if token needs refresh
    if credentials.expired and credentials.refresh_token:
        logger.info(f"[{tool_name}] ⚠️  Token expired, refreshing...")
        try:
            from google.auth.transport.requests import Request as GoogleRequest
            credentials.refresh(GoogleRequest())
            logger.info(f"[{tool_name}] ✅ Token refreshed successfully")
            
            # TODO: Update token in database
            # This should be done in middleware or a background task
            logger.warning(
                f"[{tool_name}] ⚠️  Token refreshed but NOT saved to DB yet. "
                f"Implement DB update in middleware."
            )
        except Exception as e:
            logger.error(f"[{tool_name}] ❌ Failed to refresh token: {e}")
            raise GoogleAuthenticationError(
                f"[{tool_name}] Token expired and refresh failed: {e}"
            )
    
    # Build Google service
    try:
        service = build(
            service_name,
            version,
            credentials=credentials,
            cache_discovery=False
        )
        logger.info(f"[{tool_name}] ✅ Service created: {service_name} {version}")
        return service, user_email
        
    except Exception as e:
        logger.error(f"[{tool_name}] ❌ Failed to build service: {e}", exc_info=True)
        raise GoogleAuthenticationError(
            f"[{tool_name}] Failed to build Google {service_name} service: {e}"
        )


def require_google_service(
    service_type: str,
    scopes: Union[str, List[str]],
    version: Optional[str] = None,
):
    """
    Decorator that injects authenticated Google service into tool function.
    
    SIMPLIFIED: Only supports OAuth 2.1 with SessionTokenMiddleware.
    BACKWARD COMPATIBLE: Supports old 2-parameter signature.
    
    Args:
        service_type: Type of Google service ("gmail", "drive", etc.)
        scopes: Required scopes (can be scope group names like "gmail_read" or actual URLs)
        version: Service version (defaults to standard version for service type)
    
    Example (old style - still works):
        @require_google_service("gmail", "gmail_read")
        async def search_messages(service, user_google_email, query):
            ...
    
    Example (new style - also works):
        @require_google_service("gmail", [GMAIL_READONLY_SCOPE], "v1")
        async def search_messages(service, user_email, query):
            ...
    """
    def decorator(func: Callable) -> Callable:
        import inspect
        
        # Get original function signature
        original_sig = inspect.signature(func)
        params = list(original_sig.parameters.values())
        
        # Create wrapper signature that excludes 'service' and 'user_google_email'
        # since they are auto-injected in OAuth 2.1
        filtered_params = [
            p for p in params 
            if p.name not in ('service', 'user_google_email')
        ]
        wrapper_sig = original_sig.replace(parameters=filtered_params)
        
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tool_name = func.__name__
            
            # Get service configuration
            if service_type not in SERVICE_CONFIGS:
                raise Exception(f"Unknown service type: {service_type}")
            
            config = SERVICE_CONFIGS[service_type]
            service_name = config["service"]
            service_version = version or config["version"]
            
            # Resolve scopes (handles both "gmail_read" and actual scope URLs)
            resolved_scopes = _resolve_scopes(scopes)
            
            logger.debug(f"[{tool_name}] Authenticating with OAuth 2.1...")
            
            try:
                # Get authenticated service using OAuth 2.1
                service, user_email = await get_authenticated_google_service_oauth21(
                    service_name=service_name,
                    version=service_version,
                    tool_name=tool_name,
                    required_scopes=resolved_scopes,
                )
                
                # Inject service and user_google_email into kwargs
                # Note: We only inject 'service' and 'user_google_email'
                # The decorator removes 'service' from the signature but keeps 'user_google_email'
                kwargs['service'] = service
                kwargs['user_google_email'] = user_email
                
                # Call original function
                logger.debug(f"[{tool_name}] Calling tool function...")
                result = await func(*args, **kwargs)
                logger.debug(f"[{tool_name}] ✅ Tool completed successfully")
                return result
                
            except GoogleAuthenticationError as e:
                logger.error(f"[{tool_name}] Authentication error: {e}")
                raise
            except Exception as e:
                logger.error(f"[{tool_name}] Tool execution error: {e}", exc_info=True)
                raise
        
        # Set wrapper signature to exclude service and user_google_email
        wrapper.__signature__ = wrapper_sig
        return wrapper
    return decorator


def require_multiple_services(service_configs: List[dict]):
    """
    Decorator for tools that need multiple Google services.
    
    SIMPLIFIED: Only supports OAuth 2.1.
    
    Args:
        services_config: List of dicts with 'service_type', 'scopes', 'param_name', 'version' (optional)
        
    Example:
        @require_multiple_services([
            {"service_type": "docs", "scopes": "docs_write", "param_name": "docs_service"},
            {"service_type": "drive", "scopes": "drive_file", "param_name": "drive_service"}
        ])
        async def my_tool(docs_service, drive_service, user_email, ...):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tool_name = func.__name__
            
            logger.debug(f"[{tool_name}] Authenticating {len(service_configs)} services...")
            
            try:
                # Get all services
                user_email = None
                
                for config in service_configs:
                    service_type = config['service_type']
                    scope_spec = config['scopes']
                    param_name = config['param_name']
                    version_override = config.get('version')
                    
                    # Get service configuration
                    if service_type not in SERVICE_CONFIGS:
                        raise Exception(f"Unknown service type: {service_type}")
                    
                    svc_config = SERVICE_CONFIGS[service_type]
                    service_name = svc_config["service"]
                    service_version = version_override or svc_config["version"]
                    
                    # Resolve scopes
                    resolved_scopes = _resolve_scopes(scope_spec)
                    
                    # Authenticate service
                    service, email = await get_authenticated_google_service_oauth21(
                        service_name=service_name,
                        version=service_version,
                        tool_name=tool_name,
                        required_scopes=resolved_scopes,
                    )
                    
                    # Inject service with specified parameter name
                    kwargs[param_name] = service
                    
                    if not user_email:
                        user_email = email
                
                # Inject user_google_email
                kwargs['user_google_email'] = user_email
                
                # Call original function
                logger.debug(f"[{tool_name}] Calling tool function...")
                result = await func(*args, **kwargs)
                logger.debug(f"[{tool_name}] ✅ Tool completed successfully")
                return result
                
            except GoogleAuthenticationError as e:
                logger.error(f"[{tool_name}] Authentication error: {e}")
                raise
            except Exception as e:
                logger.error(f"[{tool_name}] Tool execution error: {e}", exc_info=True)
                raise
        
        return wrapper
    return decorator


# Export the scopes for backward compatibility
__all__ = [
    'require_google_service',
    'require_multiple_services',
    'GoogleAuthenticationError',
    'get_authenticated_google_service_oauth21',
    # Scopes
    'GMAIL_READONLY_SCOPE', 'GMAIL_SEND_SCOPE', 'GMAIL_COMPOSE_SCOPE',
    'GMAIL_MODIFY_SCOPE', 'GMAIL_LABELS_SCOPE', 'GMAIL_SETTINGS_BASIC_SCOPE',
    'DRIVE_READONLY_SCOPE', 'DRIVE_FILE_SCOPE',
    'DOCS_READONLY_SCOPE', 'DOCS_WRITE_SCOPE',
    'CALENDAR_READONLY_SCOPE', 'CALENDAR_EVENTS_SCOPE',
    'SHEETS_READONLY_SCOPE', 'SHEETS_WRITE_SCOPE',
    'CHAT_READONLY_SCOPE', 'CHAT_WRITE_SCOPE', 'CHAT_SPACES_SCOPE',
    'FORMS_BODY_SCOPE', 'FORMS_BODY_READONLY_SCOPE', 'FORMS_RESPONSES_READONLY_SCOPE',
    'SLIDES_SCOPE', 'SLIDES_READONLY_SCOPE',
    'TASKS_SCOPE', 'TASKS_READONLY_SCOPE',
    'CUSTOM_SEARCH_SCOPE',
]
