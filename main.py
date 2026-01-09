"""
Main Application Entry Point

Integrates all modules: Identity, MCP, Management.
New modular monolith architecture.
"""
import sys
import os

# Add src to path so we can import platform
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from platform.shared.database import init_db
from platform.shared.middleware import SessionTokenMiddleware
from platform.shared.services import get_logger
from platform.modules.identity import router as identity_router
from platform.modules.management import router as management_router
from platform.modules.mcp.api import get_mcp_server

logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Google Workspace MCP Server",
    description="Multi-tenant Google Workspace MCP Server - Modular Monolith Architecture",
    version="2.0.0"
)

# Add middleware
app.add_middleware(SessionTokenMiddleware)

# Include routers
app.include_router(identity_router)
app.include_router(management_router)

# Mount MCP server
mcp_app = get_mcp_server()

# Register all tools by importing them
# This triggers @server.tool() decorators
logger.info("Registering MCP tools...")
import platform.modules.mcp.infrastructure.tools.gmail
import platform.modules.mcp.infrastructure.tools.gdrive
import platform.modules.mcp.infrastructure.tools.gcalendar
import platform.modules.mcp.infrastructure.tools.gdocs
import platform.modules.mcp.infrastructure.tools.gsheets
import platform.modules.mcp.infrastructure.tools.gchat
import platform.modules.mcp.infrastructure.tools.gforms
import platform.modules.mcp.infrastructure.tools.gslides
import platform.modules.mcp.infrastructure.tools.gtasks
import platform.modules.mcp.infrastructure.tools.gsearch
logger.info("✅ MCP tools registered")

# Add MCP routes to FastAPI app
app.add_route("/mcp", mcp_app, methods=["GET", "POST"])


@app.get("/")
async def root():
    """Redirect to docs"""
    return RedirectResponse(url="/docs")


@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    logger.info("🚀 Starting Google Workspace MCP Server (Modular Monolith)")
    init_db()
    logger.info("✅ Database initialized")
    logger.info("✅ Server ready!")


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True
    )
