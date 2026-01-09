"""
Core server module - NEW ARCHITECTURE

This module provides the global server instance that tools import.
In the new architecture, this is a clean FastMCP instance without legacy routes.

The old core/server.py with custom routes is deprecated.
"""
from fastmcp import FastMCP
import logging

logger = logging.getLogger(__name__)

# Global server instance
# This is the instance that tools will use via `from core.server import server`
server = FastMCP(
    name="google_workspace",
    auth=None,  # Auth handled by FastAPI middleware
)

logger.info("✅ Created clean FastMCP server instance (no legacy routes)")

# Export function for creating the server (used by main.py)
def get_server():
    """Get the global server instance"""
    return server
