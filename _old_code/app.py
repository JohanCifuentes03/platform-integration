"""
Main FastAPI application that integrates Management API and MCP server.

This implementation follows the official FastMCP documentation pattern:
https://gofastmcp.com/integrations/fastapi

Key points:
- MCP server created with path='/mcp'
- Lifespan properly combined
- Routes added directly (no mounting to avoid 307 redirects)
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    NOTE: This creates the basic app structure. The MCP server must be
    integrated later via integrate_mcp_server() after tools are loaded.
    
    Returns:
        Configured FastAPI application (without MCP yet)
    """
    # Create basic FastAPI app
    # Lifespan will be set when MCP is integrated
    app = FastAPI(
        title="Google Workspace MCP Server",
        description="Multi-tenant Google Workspace integration via MCP protocol",
        version="1.0.0",
    )
    
    # CORS middleware (adjust in production)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # TODO: Restrict in production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add session token validation middleware
    from auth.token_middleware import SessionTokenMiddleware
    app.add_middleware(SessionTokenMiddleware)
    logger.info("✅ Added SessionTokenMiddleware for /mcp endpoints")
    
    # Include Management API routes
    from api.routes import router as management_router
    app.include_router(
        management_router,
        prefix="/management",
        tags=["management"]
    )
    logger.info("✅ Included Management API routes at /management")
    
    # Health check endpoint
    @app.get("/health", tags=["system"])
    async def health():
        """Global health check endpoint."""
        return JSONResponse({
            "status": "healthy",
            "service": "workspace-mcp",
            "version": "1.0.0",
            "architecture": "fastapi-primary"
        })
    
    logger.info("✅ FastAPI application configured")
    logger.info("⏳ MCP server will be integrated after tools are loaded")
    
    return app


def integrate_mcp_server(app: FastAPI, mcp_server):
    """
    Integrate MCP server with FastAPI following official FastMCP pattern.
    
    This function:
    1. Creates MCP ASGI app with path='/mcp'
    2. Combines lifespans (DB init + MCP lifespan)
    3. Adds MCP routes directly to main app (no mounting)
    
    According to docs: https://gofastmcp.com/integrations/fastapi
    
    Args:
        app: FastAPI application instance
        mcp_server: FastMCP server instance with tools loaded
    """
    logger.info("🔧 Integrating MCP server with FastAPI...")
    
    try:
        # Step 1: Create MCP ASGI app with path='/mcp'
        # This tells FastMCP that the endpoint will be at /mcp
        logger.info("Creating MCP ASGI app with path='/mcp'...")
        mcp_app = mcp_server.http_app(path='/mcp')
        logger.info("✅ MCP ASGI app created")
        
        # Step 2: Create combined lifespan
        # This combines database initialization with MCP's lifespan
        @asynccontextmanager
        async def combined_lifespan(app: FastAPI):
            """
            Combined lifespan for FastAPI + FastMCP.
            Handles DB init and MCP session manager initialization.
            """
            # Startup
            logger.info("🚀 Starting combined lifespan...")
            
            # Initialize database
            try:
                from db.database import init_db
                logger.info("Initializing database...")
                init_db()
                logger.info("✅ Database initialized successfully")
            except Exception as e:
                logger.error(f"❌ Failed to initialize database: {e}", exc_info=True)
                raise
            
            # Start MCP lifespan (initializes session manager)
            logger.info("Starting MCP server lifespan...")
            async with mcp_app.lifespan(app):
                logger.info("✅ MCP server lifespan initialized")
                logger.info("✅ All systems ready")
                yield
                logger.info("👋 MCP server lifespan closing...")
            
            # Shutdown
            logger.info("👋 Application shutdown complete")
        
        # Step 3: Set the combined lifespan on the app
        # This replaces any existing lifespan
        logger.info("Setting combined lifespan on FastAPI app...")
        app.router.lifespan_context = combined_lifespan
        logger.info("✅ Combined lifespan configured")
        
        # Step 4: Add MCP routes directly to the main app
        # This is the key - we DON'T use app.mount() which causes 307 redirects
        # Instead, we add the routes directly
        logger.info("Adding MCP routes to main app...")
        routes_added = 0
        for route in mcp_app.routes:
            app.routes.append(route)
            routes_added += 1
        
        logger.info(f"✅ Added {routes_added} MCP routes to main app")
        logger.info("=" * 60)
        logger.info("✅ MCP SERVER INTEGRATION COMPLETE")
        logger.info("=" * 60)
        logger.info("🤖 MCP Endpoint:    /mcp")
        logger.info("🔗 Full URL:        http://HOST:PORT/mcp?token=SESSION_TOKEN")
        logger.info("📚 Available at:    https://YOUR-DOMAIN/mcp")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ Failed to integrate MCP server: {e}", exc_info=True)
        raise


# Backward compatibility: keep mount_mcp_server as alias
def mount_mcp_server(app: FastAPI, mcp_server):
    """
    Alias for integrate_mcp_server for backward compatibility.
    
    DEPRECATED: Use integrate_mcp_server() instead.
    """
    logger.warning("mount_mcp_server() is deprecated, use integrate_mcp_server()")
    integrate_mcp_server(app, mcp_server)


# For backward compatibility, create a default app instance
# This will be used by uvicorn when running: uvicorn app:app
app = create_app()

logger.info("=" * 60)
logger.info("FastAPI + MCP Server - Multi-Tenant Architecture")
logger.info("=" * 60)
logger.info("Management API: http://HOST:PORT/management/*")
logger.info("MCP Endpoint:   http://HOST:PORT/mcp (after integration)")
logger.info("Health Check:   http://HOST:PORT/health")
logger.info("API Docs:       http://HOST:PORT/docs")
logger.info("=" * 60)
