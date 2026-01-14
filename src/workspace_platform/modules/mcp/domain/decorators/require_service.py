"""
Google Service Decorator

Simplified decorator for OAuth 2.1 ONLY.
Migrated from auth/service_decorator.py - OAuth 2.1 only.

Credentials MUST be injected by SessionTokenMiddleware in request.state.
"""
import logging
import inspect
from functools import wraps
from typing import Callable

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from fastmcp.server.dependencies import get_http_request

from workspace_platform.shared.services import get_logger
from workspace_platform.shared.exceptions import AuthenticationError

logger = get_logger(__name__)

# Import scopes from this domain module
from workspace_platform.modules.mcp.domain.scopes import (
    GMAIL_READONLY_SCOPE, GMAIL_SEND_SCOPE, GMAIL_COMPOSE_SCOPE,
    GMAIL_MODIFY_SCOPE, GMAIL_LABELS_SCOPE,
    DRIVE_READONLY_SCOPE, DRIVE_FILE_SCOPE,
    DOCS_READONLY_SCOPE, DOCS_WRITE_SCOPE,
    CALENDAR_READONLY_SCOPE, CALENDAR_EVENTS_SCOPE,
    SHEETS_READONLY_SCOPE, SHEETS_WRITE_SCOPE,
    CHAT_READONLY_SCOPE, CHAT_WRITE_SCOPE, CHAT_SPACES_SCOPE,
    FORMS_BODY_SCOPE, FORMS_RESPONSES_READONLY_SCOPE,
    SLIDES_SCOPE,
    TASKS_SCOPE,
    CUSTOM_SEARCH_SCOPE,
)

# Service configurations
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

# Scope groups (backward compatibility)
SCOPE_GROUPS = {
    "gmail_read": GMAIL_READONLY_SCOPE,
    "gmail_send": GMAIL_SEND_SCOPE,
    "gmail_compose": GMAIL_COMPOSE_SCOPE,
    "gmail_modify": GMAIL_MODIFY_SCOPE,
    "gmail_labels": GMAIL_LABELS_SCOPE,
    "drive_read": DRIVE_READONLY_SCOPE,
    "drive_file": DRIVE_FILE_SCOPE,
    "docs_read": DOCS_READONLY_SCOPE,
    "docs_write": DOCS_WRITE_SCOPE,
    "calendar_read": CALENDAR_READONLY_SCOPE,
    "calendar_events": CALENDAR_EVENTS_SCOPE,
    "sheets_read": SHEETS_READONLY_SCOPE,
    "sheets_write": SHEETS_WRITE_SCOPE,
    "chat_read": CHAT_READONLY_SCOPE,
    "chat_write": CHAT_WRITE_SCOPE,
    "chat_spaces": CHAT_SPACES_SCOPE,
    "forms_body": FORMS_BODY_SCOPE,
    "forms_responses": FORMS_RESPONSES_READONLY_SCOPE,
    "slides": SLIDES_SCOPE,
    "tasks": TASKS_SCOPE,
    "search": CUSTOM_SEARCH_SCOPE,
}


def require_google_service(service_type: str, scope_key: str):
    """
    Decorator for tools that need a Google service.
    
    OAuth 2.1 ONLY - credentials must be in request.state (from SessionTokenMiddleware).
    
    Args:
        service_type: Service type ("gmail", "drive", etc.)
        scope_key: Scope key ("gmail_read", "drive_file", etc.)
    
    Usage:
        @server.tool()
        @require_google_service("gmail", "gmail_read")
        async def search_messages(service, user_google_email: str, query: str):
            ...
    """
    def decorator(func: Callable) -> Callable:
        # Get original function signature
        original_sig = inspect.signature(func)
        params = list(original_sig.parameters.values())
        
        # Create wrapper signature that excludes 'service' and 'user_google_email'
        # since they are auto-injected
        filtered_params = [
            p for p in params
            if p.name not in ('service', 'user_google_email')
        ]
        wrapper_sig = original_sig.replace(parameters=filtered_params)
        
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tool_name = func.__name__
            
            try:
                # Get service config
                if service_type not in SERVICE_CONFIGS:
                    raise AuthenticationError(f"Unknown service type: {service_type}")
                
                config = SERVICE_CONFIGS[service_type]
                
                # Get authenticated request
                request = get_http_request()
                
                # Validate authentication
                if not hasattr(request.state, "authenticated") or not request.state.authenticated:
                    raise AuthenticationError(f"[{tool_name}] Not authenticated")
                
                # Check if tool is in allowed_tools (if filtering is enabled)
                allowed_tools = getattr(request.state, "allowed_tools", None)
                if allowed_tools is not None and len(allowed_tools) > 0:
                    if tool_name not in allowed_tools:
                        logger.warning(f"[{tool_name}] Tool not authorized. Allowed: {allowed_tools}")
                        raise AuthenticationError(
                            f"Tool '{tool_name}' is not enabled for this integration. "
                            f"Authorized tools: {', '.join(allowed_tools)}"
                        )
                    logger.info(f"[{tool_name}] ✅ Tool authorized")
                
                # Get credentials from request state (injected by middleware)
                user_email = getattr(request.state, "user_email", None)
                access_token = getattr(request.state, "google_access_token", None)
                refresh_token = getattr(request.state, "google_refresh_token", None)
                token_uri = getattr(request.state, "google_token_uri", None)
                client_id = getattr(request.state, "google_client_id", None)
                client_secret = getattr(request.state, "google_client_secret", None)
                
                if not all([access_token, refresh_token, user_email]):
                    raise AuthenticationError(
                        f"[{tool_name}] Missing credentials in request.state"
                    )
                
                logger.info(f"[{tool_name}] ✅ Using OAuth 2.1: user={user_email}")
                
                # Build credentials
                credentials = Credentials(
                    token=access_token,
                    refresh_token=refresh_token,
                    token_uri=token_uri,
                    client_id=client_id,
                    client_secret=client_secret
                )
                
                # Build service
                service = build(
                    config["service"],
                    config["version"],
                    credentials=credentials
                )
                
                logger.info(f"[{tool_name}] ✅ Service created: {service_type} {config['version']}")
                
                # Inject service and user_google_email into kwargs
                kwargs['service'] = service
                kwargs['user_google_email'] = user_email
                
                # Call original function
                logger.debug(f"[{tool_name}] Calling tool function...")
                result = await func(*args, **kwargs)
                logger.debug(f"[{tool_name}] ✅ Tool completed successfully")
                return result
                
            except AuthenticationError as e:
                logger.error(f"[{tool_name}] Authentication error: {e}")
                raise
            except Exception as e:
                logger.error(f"[{tool_name}] Tool execution error: {e}", exc_info=True)
                raise
        
        # Set wrapper signature to exclude service and user_google_email
        wrapper.__signature__ = wrapper_sig
        return wrapper
    
    return decorator
