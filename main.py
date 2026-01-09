"""
Main entry point for Google Workspace MCP Server.

New architecture using FastAPI as primary framework with mounted MCP server.
"""
import argparse
import logging
import os
import sys
from importlib import metadata, import_module
from dotenv import load_dotenv
import uvicorn

from auth.oauth_config import reload_oauth_config, is_stateless_mode
from core.log_formatter import EnhancedLogFormatter, configure_file_logging
from core.utils import check_credentials_directory_permissions
from core.tool_tier_loader import resolve_tools_from_tier
from core.tool_registry import (
    set_enabled_tools as set_enabled_tool_names,
    wrap_server_tool_method,
    filter_server_tools,
)

# Load environment variables
dotenv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=dotenv_path)

# Suppress googleapiclient discovery cache warning
logging.getLogger("googleapiclient.discovery_cache").setLevel(logging.ERROR)

reload_oauth_config()

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

configure_file_logging()


def safe_print(text):
    """Print safely handling encoding issues"""
    if not sys.stderr.isatty():
        logger.debug(f"[MCP Server] {text}")
        return

    try:
        print(text, file=sys.stderr)
    except UnicodeEncodeError:
        print(text.encode("ascii", errors="replace").decode(), file=sys.stderr)


def configure_safe_logging():
    """Configure safe logging for Windows Unicode handling"""
    class SafeEnhancedFormatter(EnhancedLogFormatter):
        """Enhanced ASCII formatter with additional Windows safety."""

        def format(self, record):
            try:
                return super().format(record)
            except UnicodeEncodeError:
                service_prefix = self._get_ascii_prefix(record.name, record.levelname)
                safe_msg = (
                    str(record.getMessage())
                    .encode("ascii", errors="replace")
                    .decode("ascii")
                )
                return f"{service_prefix} {safe_msg}"

    for handler in logging.root.handlers:
        if isinstance(handler, logging.StreamHandler) and handler.stream.name in [
            "<stderr>",
            "<stdout>",
        ]:
            safe_formatter = SafeEnhancedFormatter(use_colors=True)
            handler.setFormatter(safe_formatter)


def load_tools(tools_to_import, tool_icons):
    """
    Load and import tool modules.
    
    Args:
        tools_to_import: List of tool names to import
        tool_icons: Dictionary mapping tool names to emoji icons
        
    Returns:
        Number of successfully loaded tools
    """
    tool_imports = {
        "gmail": lambda: import_module("tools.gmail.gmail_tools"),
        "drive": lambda: import_module("tools.gdrive.drive_tools"),
        "calendar": lambda: import_module("tools.gcalendar.calendar_tools"),
        "docs": lambda: import_module("tools.gdocs.docs_tools"),
        "sheets": lambda: import_module("tools.gsheets.sheets_tools"),
        "chat": lambda: import_module("tools.gchat.chat_tools"),
        "forms": lambda: import_module("tools.gforms.forms_tools"),
        "slides": lambda: import_module("tools.gslides.slides_tools"),
        "tasks": lambda: import_module("tools.gtasks.tasks_tools"),
        "search": lambda: import_module("tools.gsearch.search_tools"),
    }
    
    safe_print(
        f"🛠️  Loading {len(tools_to_import)} tool module{'s' if len(tools_to_import) != 1 else ''}:"
    )
    
    loaded_count = 0
    for tool in tools_to_import:
        try:
            tool_imports[tool]()
            safe_print(
                f"   {tool_icons[tool]} {tool.title()} - Google {tool.title()} API integration"
            )
            loaded_count += 1
        except ModuleNotFoundError as exc:
            logger.error("Failed to import tool '%s': %s", tool, exc, exc_info=True)
            safe_print(f"   ⚠️ Failed to load {tool.title()} tool module ({exc}).")
    
    safe_print("")
    return loaded_count


def main():
    """
    Main entry point for the Google Workspace MCP server.
    """
    configure_safe_logging()

    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Google Workspace MCP Server - Multi-Tenant HTTP Mode")
    parser.add_argument(
        "--tools",
        nargs="*",
        choices=[
            "gmail",
            "drive",
            "calendar",
            "docs",
            "sheets",
            "chat",
            "forms",
            "slides",
            "tasks",
            "search",
        ],
        help="Specify which tools to register. If not provided, all tools are registered.",
    )
    parser.add_argument(
        "--tool-tier",
        choices=["core", "extended", "complete"],
        help="Load tools based on tier level. Can be combined with --tools to filter services.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("PORT", os.getenv("WORKSPACE_MCP_PORT", 8000))),
        help="Port for HTTP server (default: 8000)",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host for HTTP server (default: 0.0.0.0)",
    )
    
    args = parser.parse_args()

    
    # Set port and base URI
    port = args.port
    base_uri = os.getenv("WORKSPACE_MCP_BASE_URI", "http://localhost")
    external_url = os.getenv("WORKSPACE_EXTERNAL_URL")
    display_url = external_url if external_url else f"{base_uri}:{port}"

    safe_print("🔧 Google Workspace MCP Server")
    safe_print("=" * 35)
    safe_print("📋 Server Information:")
    try:
        version = metadata.version("workspace-mcp")
    except metadata.PackageNotFoundError:
        version = "dev"
    
    safe_print(f"   📦 Version: {version}")
    safe_print(f"   🌐 Mode: Multi-Tenant HTTP")
    safe_print(f"   🏗️  Architecture: FastAPI + FastMCP")
    safe_print(f"   🔗 URL: {display_url}")
    safe_print(f"   📚 API Docs: {display_url}/docs")
    safe_print(f"   🔐 Management API: {display_url}/management")
    safe_print(f"   🤖 MCP Endpoint: {display_url}/mcp")
    safe_print(f"   🐍 Python: {sys.version.split()[0]}")
    safe_print("")

    # Active Configuration
    safe_print("⚙️ Active Configuration:")
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "Not Set")
    redacted_secret = (
        f"{client_secret[:4]}...{client_secret[-4:]}"
        if len(client_secret) > 8
        else "Invalid or too short"
    )

    config_vars = {
        "GOOGLE_OAUTH_CLIENT_ID": os.getenv("GOOGLE_OAUTH_CLIENT_ID", "Not Set"),
        "GOOGLE_OAUTH_CLIENT_SECRET": redacted_secret,
        "WORKSPACE_EXTERNAL_URL": os.getenv("WORKSPACE_EXTERNAL_URL", "Not Set"),
        "ENCRYPTION_KEY": "Set" if os.getenv("ENCRYPTION_KEY") else "Not Set",
    }

    for key, value in config_vars.items():
        safe_print(f"   - {key}: {value}")
    safe_print("")

    # Tool icons for display
    tool_icons = {
        "gmail": "📧",
        "drive": "📁",
        "calendar": "📅",
        "docs": "📄",
        "sheets": "📊",
        "chat": "💬",
        "forms": "📝",
        "slides": "🖼️",
        "tasks": "✓",
        "search": "🔍",
    }

    # Determine which tools to import
    if args.tool_tier is not None:
        try:
            tier_tools, suggested_services = resolve_tools_from_tier(
                args.tool_tier, args.tools
            )
            
            if args.tools is not None:
                tools_to_import = args.tools
            else:
                tools_to_import = suggested_services

            set_enabled_tool_names(set(tier_tools))
        except Exception as e:
            safe_print(f"❌ Error loading tools for tier '{args.tool_tier}': {e}")
            sys.exit(1)
    elif args.tools is not None:
        tools_to_import = args.tools
        set_enabled_tool_names(None)
    else:
        tools_to_import = list(tool_icons.keys())
        set_enabled_tool_names(None)

    # Check credentials directory permissions (skip in stateless mode)
    if not is_stateless_mode():
        try:
            safe_print("🔍 Checking credentials directory permissions...")
            check_credentials_directory_permissions()
            safe_print("✅ Credentials directory permissions verified")
            safe_print("")
        except (PermissionError, OSError) as e:
            safe_print(f"❌ Credentials directory permission check failed: {e}")
            safe_print(
                "   Please ensure the service has write permissions to create/access the credentials directory"
            )
            logger.error(f"Failed credentials directory permission check: {e}")
            sys.exit(1)
    else:
        safe_print("🔍 Skipping credentials directory check (stateless mode)")
        safe_print("")

    try:
        # HTTP mode - FastAPI + mounted MCP (ONLY MODE SUPPORTED)
        safe_print("🚀 Starting Multi-Tenant HTTP Server")
        safe_print("")
        
        from app import create_app, mount_mcp_server
        from core.mcp_server import create_mcp_server
        from auth.scopes import set_enabled_tools
        
        # Create FastAPI app
        safe_print("📦 Creating FastAPI application...")
        app = create_app()
        
        # Create MCP server
        safe_print("🤖 Creating MCP server...")
        mcp_server = create_mcp_server()
        
        # Wrap server tool method for filtering
        wrap_server_tool_method(mcp_server)
        
        # Set enabled tools for scopes
        set_enabled_tools(list(tools_to_import))
        
        # Load tools
        loaded_count = load_tools(tools_to_import, tool_icons)
        
        # Filter tools based on tier
        filter_server_tools(mcp_server)
        
        # Mount MCP server in FastAPI app
        safe_print("🔧 Mounting MCP server in FastAPI...")
        mount_mcp_server(app, mcp_server)
        
        safe_print("")
        safe_print("📊 Configuration Summary:")
        safe_print(f"   🔧 Services Loaded: {loaded_count}/{len(tool_icons)}")
        if args.tool_tier is not None:
            if args.tools is not None:
                safe_print(
                    f"   📊 Tool Tier: {args.tool_tier} (filtered to {', '.join(args.tools)})"
                )
            else:
                safe_print(f"   📊 Tool Tier: {args.tool_tier}")
        safe_print(f"   📝 Log Level: {logging.getLogger().getEffectiveLevel()}")
        safe_print("")
        
        safe_print("=" * 60)
        safe_print("✅ Server Ready!")
        safe_print("=" * 60)
        safe_print(f"🌐 Base URL:        {display_url}")
        safe_print(f"📚 API Docs:        {display_url}/docs")
        safe_print(f"🔐 Management API:  {display_url}/management")
        safe_print(f"🤖 MCP Endpoint:    {display_url}/mcp")
        safe_print(f"❤️  Health Check:    {display_url}/health")
        safe_print("=" * 60)
        safe_print("")
        
        # Run with uvicorn
        uvicorn.run(
            app,
            host=args.host,
            port=port,
            log_level="info"
        )
            
    except KeyboardInterrupt:
        safe_print("\n👋 Server shutdown requested")
        sys.exit(0)
    except Exception as e:
        safe_print(f"\n❌ Server error: {e}")
        logger.error(f"Unexpected error running server: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
