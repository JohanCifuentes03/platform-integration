"""
MCP Tool Filter Middleware

FastMCP middleware that filters tools/list responses based on allowed_tools in request.state.
This ensures clients only see the tools they are authorized to use.

Uses FastMCP's native middleware system which operates at the MCP protocol level,
avoiding issues with HTTP streaming that BaseHTTPMiddleware causes.
"""
from typing import Sequence

from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.server.dependencies import get_http_request
from fastmcp.tools.tool import Tool

from workspace_platform.shared.services import get_logger

logger = get_logger(__name__)


class MCPToolFilterMiddleware(Middleware):
    """
    FastMCP Middleware that filters tools/list based on allowed_tools.
    
    When a client requests tools/list, this middleware:
    1. Gets the full list of tools from the server
    2. Retrieves allowed_tools from request.state (set by SessionTokenMiddleware)
    3. Returns only authorized tools
    
    Must be added to FastMCP server via mcp_server.add_middleware()
    """
    
    async def on_list_tools(
        self,
        context: MiddlewareContext,
        call_next
    ) -> Sequence[Tool]:
        """Filter tools based on allowed_tools from HTTP request state."""
        
        # Get all tools from the server
        all_tools = await call_next(context)
        
        # Try to get HTTP request for allowed_tools
        try:
            request = get_http_request()
            allowed_tools = getattr(request.state, "allowed_tools", None)
            
            if not allowed_tools or len(allowed_tools) == 0:
                # No filtering - return all tools
                logger.debug("No allowed_tools set, returning all tools")
                return all_tools
            
            # Filter tools based on allowed list
            original_count = len(all_tools)
            filtered_tools = [
                tool for tool in all_tools
                if tool.name in allowed_tools
            ]
            filtered_count = len(filtered_tools)
            
            logger.info(f"✅ Filtered tools/list: {original_count} → {filtered_count} (allowed: {allowed_tools})")
            
            return filtered_tools
            
        except Exception as e:
            # If we can't get request (e.g., not in HTTP context), return all tools
            logger.warning(f"Could not access HTTP request for tool filtering: {e}")
            return all_tools


