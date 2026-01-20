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
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from contextlib import asynccontextmanager

from workspace_platform.shared.database import init_db, close_db
from workspace_platform.shared.middleware import SessionTokenMiddleware
from workspace_platform.shared.middleware.mcp_tool_filter import MCPToolFilterMiddleware
from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity import router as identity_router
from workspace_platform.modules.mcp.api.v1.router import router as mcp_api_router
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
    await init_db()
    logger.info("✅ Database initialized")
    
    # Get MCP server
    mcp_server = get_mcp_server()
    
    # Register all tools by importing them (triggers @server.tool() decorators)
    # IMPORTANT: Tools must be registered BEFORE creating http_app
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
    
    # Add MCP-level middleware for tool filtering
    mcp_server.add_middleware(MCPToolFilterMiddleware())
    logger.info("✅ MCP tool filter middleware added")
    
    # Create MCP ASGI app AFTER tools are registered
    mcp_asgi_app = mcp_server.http_app(path='/mcp')
    logger.info("✅ MCP ASGI app created")
    
    # Add MCP routes to main app
    for route in mcp_asgi_app.routes:
        app.routes.append(route)
    logger.info(f"✅ Added {len(mcp_asgi_app.routes)} MCP routes to main app")
    
    # Start MCP lifespan
    async with mcp_asgi_app.lifespan(app):
        logger.info("✅ MCP server lifespan initialized")
        logger.info("✅ Server ready!")
        yield
        logger.info("👋 MCP server lifespan closing...")
    
    # Shutdown
    logger.info("Shutting down...")
    await close_db()
    logger.info("✅ Database connections closed")


# Create FastAPI app with lifespan
app = FastAPI(
    title="Google Workspace MCP Server",
    description="Multi-tenant Google Workspace MCP Server - Modular Monolith Architecture",
    version="2.0.0",
    lifespan=lifespan
)

# Configure CORS - Allow all origins for development/ngrok
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add HTTP middleware for session token validation
# Note: MCPToolFilterMiddleware is added to FastMCP server, not here
app.add_middleware(SessionTokenMiddleware)

# Include routers
app.include_router(identity_router)
app.include_router(mcp_api_router)  # Add MCP API router
app.include_router(management_router)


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
