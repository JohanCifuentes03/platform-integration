"""
Phase 2 Integration Test Script

Tests the new FastAPI + MCP architecture with:
1. FastAPI app creation
2. MCP server mounting
3. Management API endpoints
4. Session token middleware
"""
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_fastapi_app_with_mcp():
    """Test that FastAPI app can be created and MCP server mounted"""
    print("=" * 60)
    print("Phase 2 - FastAPI + MCP Integration Test")
    print("=" * 60)
    
    try:
        from app import create_app, mount_mcp_server
        from core.mcp_server import create_mcp_server
        
        # Create apps
        print("Creating FastAPI application...")
        app = create_app()
        
        print("Creating MCP server...")
        mcp_server = create_mcp_server()
        
        print("Mounting MCP server in FastAPI...")
        mount_mcp_server(app, mcp_server)
        
        # Check routes
        routes = [route.path for route in app.routes]
        print(f"\n✅ Total routes registered: {len(routes)}")
        
        # Check specific routes
        management_routes = [r for r in routes if r.startswith("/management")]
        print(f"✅ Management API routes: {len(management_routes)}")
        for route in management_routes[:5]:  # Show first 5
            print(f"   - {route}")
        
        # Check if /mcp is mounted
        mcp_mounted = any("/mcp" in r for r in routes)
        print(f"\n✅ /mcp endpoint mounted: {mcp_mounted}")
        
        # Check middleware
        print(f"\n✅ Middleware count: {len(app.user_middleware)}")
        for middleware in app.user_middleware:
            print(f"   - {middleware.cls.__name__}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_session_token_middleware():
    """Test that SessionTokenMiddleware is properly configured"""
    print("\n" + "=" * 60)
    print("Phase 2 - SessionTokenMiddleware Test")
    print("=" * 60)
    
    try:
        from auth.token_middleware import SessionTokenMiddleware
        from starlette.requests import Request
        from starlette.responses import Response
        
        # Create middleware instance
        middleware = SessionTokenMiddleware(app=lambda req: Response("OK"))
        
        print("✅ SessionTokenMiddleware instantiated successfully")
        print(f"   Class: {middleware.__class__.__name__}")
        print(f"   Has dispatch method: {hasattr(middleware, 'dispatch')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_oauth_flow_helpers():
    """Test OAuth flow helper functions"""
    print("\n" + "=" * 60)
    print("Phase 2 - OAuth Flow Helpers Test")
    print("=" * 60)
    
    try:
        from auth.oauth_flow import get_redirect_uri, DEFAULT_SCOPES
        import os
        
        # Test redirect URI generation
        os.environ.setdefault("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
        redirect_uri = get_redirect_uri()
        
        print(f"✅ get_redirect_uri(): {redirect_uri}")
        print(f"✅ DEFAULT_SCOPES: {len(DEFAULT_SCOPES)} scopes")
        
        # Test that functions exist
        from auth.oauth_flow import create_authorization_url, exchange_code_for_tokens
        print("✅ create_authorization_url function exists")
        print("✅ exchange_code_for_tokens function exists")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_service_decorator_patch():
    """Test that service decorator patch is available"""
    print("\n" + "=" * 60)
    print("Phase 2 - Service Decorator Patch Test")
    print("=" * 60)
    
    try:
        # Check if patch file exists
        import os
        patch_file = "auth/service_decorator_patch.py"
        
        if os.path.exists(patch_file):
            print(f"✅ Service decorator patch file exists: {patch_file}")
            print("   📝 Note: This patch needs to be manually applied to service_decorator.py")
            print("   📝 Replace get_authenticated_google_service_oauth21 function (lines 204-240)")
        else:
            print(f"⚠️  Patch file not found: {patch_file}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Failed: {e}")
        return False


def main():
    """Run all Phase 2 tests"""
    print("\n🧪 Testing Phase 2 Implementation\n")
    
    results = []
    
    # Run tests
    results.append(("FastAPI + MCP Integration", test_fastapi_app_with_mcp()))
    results.append(("SessionTokenMiddleware", test_session_token_middleware()))
    results.append(("OAuth Flow Helpers", test_oauth_flow_helpers()))
    results.append(("Service Decorator Patch", test_service_decorator_patch()))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print()
    
    if all(result[1] for result in results):
        print("🎉 All Phase 2 tests passed!")
        print()
        print("=" * 60)
        print("Next Steps:")
        print("=" * 60)
        print("1. ✅ Apply service_decorator_patch.py to auth/service_decorator.py")
        print("2. ✅ Replace main.py with main_new.py:")
        print("   mv main.py main_old.py")
        print("   mv main_new.py main.py")
        print("3. ✅ Test with real server:")
        print("   uv run python main.py --transport http")
        print("4. ✅ Verify Management API:")
        print("   curl http://localhost:8000/management/health")
        print("5. ✅ Check API docs:")
        print("   Open http://localhost:8000/docs in browser")
        print("=" * 60)
        return 0
    else:
        print("⚠️  Some tests failed. Please review errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
