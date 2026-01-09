"""
FastMCP server factory for Google Workspace tools.

This module returns the global FastMCP server instance that tools register with.
"""
import logging

logger = logging.getLogger(__name__)


def create_mcp_server():
    """
    Returns the global FastMCP server instance.
    
    This is the same instance that tools import via `from core.server import server`
    and register their @server.tool() decorators with.
    
    Returns:
        The global FastMCP server instance
    """
    from core.server import get_server
    
    server = get_server()
    
    logger.info("Returning global FastMCP server instance")
    logger.info("Tools are registered via @server.tool() decorators")
    
    return server


def get_server_info() -> dict:
    """
    Get information about the MCP server configuration.
    
    Returns:
        Dictionary with server information
    """
    return {
        "name": "google_workspace",
        "auth_method": "bearer_token_via_middleware",
        "transport": "http",
        "description": "Multi-tenant Google Workspace MCP Server"
    }
