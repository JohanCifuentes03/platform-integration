"""
MCP Server Instance

Global FastMCP server that tools register with.
Migrated from core/mcp_server.py and core/server.py
"""
from fastmcp import FastMCP
from platform.shared.services import get_logger

logger = get_logger(__name__)

# Global MCP server instance
_server = None


def get_mcp_server() -> FastMCP:
    """
    Get the global FastMCP server instance.
    
    Tools import this and register via @server.tool() decorators.
    """
    global _server
    if _server is None:
        _server = FastMCP(
            name="google_workspace",
            path=""
        )
        logger.info("Created FastMCP server instance")
    
    return _server


# Convenience alias for tools to import
server = get_mcp_server()
