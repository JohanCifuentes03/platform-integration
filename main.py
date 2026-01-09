"""
Main Application Entry Point

Integrates all modules: Identity, MCP, Management.
New modular monolith architecture.
"""
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add src to path
src_path = Path(__file__).parent / "src"
if str(src_path) not in sys.path:
    sys.path.append(str(src_path))

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from contextlib import asynccontextmanager

from workspace_platform.shared.database import init_db
from workspace_platform.shared.middleware import SessionTokenMiddleware
from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity import router as identity_router
from workspace_platform.modules.management import router as management_router
from workspace_platform.modules.mcp.api import get_mcp_server

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup/shutdown.
    Combines database initialization with MCP lifespan.
    """
    # Startup
    logger.info("🚀 Starting Google Workspace MCP Server (Modular Monolith)")
    init_db()
    logger.info("✅ Database initialized")
    
    # Get MCP server and create ASGI app
    mcp_server = get_mcp_server()
    mcp_asgi_app = mcp_server.http_app(path='/mcp')
    
    # Start MCP lifespan
    async with mcp_asgi_app.lifespan(app):
        logger.info("✅ MCP server lifespan initialized")
        logger.info("✅ Server ready!")
        yield
        logger.info("👋 MCP server lifespan closing...")
    
    # Shutdown
    logger.info("Shutting down...")


# Create FastAPI app with lifespan
app = FastAPI(
    title="Google Workspace MCP Server",
    description="Multi-tenant Google Workspace MCP Server - Modular Monolith Architecture",
    version="2.0.0",
    lifespan=lifespan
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
import workspace_platform.modules.mcp.infrastructure.tools.gmail
import workspace_platform.modules.mcp.infrastructure.tools.gdrive
import workspace_platform.modules.mcp.infrastructure.tools.gcalendar
import workspace_platform.modules.mcp.infrastructure.tools.gdocs
import workspace_platform.modules.mcp.infrastructure.tools.gsheets
import workspace_platform.modules.mcp.infrastructure.tools.gchat
import workspace_platform.modules.mcp.infrastructure.tools.gforms
import workspace_platform.modules.mcp.infrastructure.tools.gslides
import workspace_platform.modules.mcp.infrastructure.tools.gtasks
import workspace_platform.modules.mcp.infrastructure.tools.gsearch
logger.info("✅ MCP tools registered")

# Add MCP routes directly (avoid 307 redirects from mounting)
# Create MCP ASGI app with path='/mcp'
mcp_asgi_app = mcp_app.http_app(path='/mcp')

# Add routes directly to main app instead of mounting
for route in mcp_asgi_app.routes:
    app.routes.append(route)

logger.info(f"✅ Added {len(mcp_asgi_app.routes)} MCP routes to main app")


@app.get("/")
async def root():
    """Redirect to docs"""
    return RedirectResponse(url="/docs")


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True
    )
