"""
Test script to verify Phase 1 implementation.

This script validates that all new files can be imported without errors
and that the basic structure is correct.
"""
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_imports():
    """Test that all new modules can be imported"""
    print("=" * 60)
    print("Phase 1 - Import Tests")
    print("=" * 60)
    
    errors = []
    
    # Test 1: Import token middleware
    try:
        from auth.token_middleware import SessionTokenMiddleware
        print("✅ auth.token_middleware imported successfully")
    except Exception as e:
        print(f"❌ Failed to import auth.token_middleware: {e}")
        errors.append(str(e))
    
    # Test 2: Import OAuth flow helpers
    try:
        from auth.oauth_flow import create_authorization_url, exchange_code_for_tokens
        print("✅ auth.oauth_flow imported successfully")
    except Exception as e:
        print(f"❌ Failed to import auth.oauth_flow: {e}")
        errors.append(str(e))
    
    # Test 3: Import MCP server factory
    try:
        from core.mcp_server import create_mcp_server, get_server_info
        print("✅ core.mcp_server imported successfully")
    except Exception as e:
        print(f"❌ Failed to import core.mcp_server: {e}")
        errors.append(str(e))
    
    # Test 4: Import FastAPI app
    try:
        from app import create_app, mount_mcp_server
        print("✅ app imported successfully")
    except Exception as e:
        print(f"❌ Failed to import app: {e}")
        errors.append(str(e))
    
    # Test 5: Import new routes
    try:
        from api.routes_new import router
        print("✅ api.routes_new imported successfully")
    except Exception as e:
        print(f"❌ Failed to import api.routes_new: {e}")
        errors.append(str(e))
    
    # Test 6: Import updated schemas
    try:
        from api.schemas import (
            AuthorizeRequest,
            AuthorizeResponse,
            CallbackResponse,
            SessionTokenResponse
        )
        print("✅ api.schemas imported successfully")
    except Exception as e:
        print(f"❌ Failed to import api.schemas: {e}")
        errors.append(str(e))
    
    print()
    
    if errors:
        print(f"❌ {len(errors)} import errors found:")
        for error in errors:
            print(f"   - {error}")
        return False
    else:
        print("✅ All imports successful!")
        return True


def test_app_creation():
    """Test that FastAPI app can be created"""
    print()
    print("=" * 60)
    print("Phase 1 - App Creation Test")
    print("=" * 60)
    
    try:
        from app import create_app
        app = create_app()
        
        print(f"✅ FastAPI app created successfully")
        print(f"   Title: {app.title}")
        print(f"   Version: {app.version}")
        
        # Check routes
        routes = [route.path for route in app.routes]
        print(f"   Routes registered: {len(routes)}")
        
        management_routes = [r for r in routes if r.startswith("/management")]
        print(f"   Management API routes: {len(management_routes)}")
        
        return True
    except Exception as e:
        print(f"❌ Failed to create app: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_mcp_server_creation():
    """Test that MCP server can be created"""
    print()
    print("=" * 60)
    print("Phase 1 - MCP Server Creation Test")
    print("=" * 60)
    
    try:
        from core.mcp_server import create_mcp_server, get_server_info
        
        server = create_mcp_server()
        info = get_server_info()
        
        print(f"✅ MCP server created successfully")
        print(f"   Name: {info['name']}")
        print(f"   Auth method: {info['auth_method']}")
        print(f"   Transport: {info['transport']}")
        
        return True
    except Exception as e:
        print(f"❌ Failed to create MCP server: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("\n🧪 Testing Phase 1 Implementation\n")
    
    results = []
    
    # Run tests
    results.append(("Import Tests", test_imports()))
    results.append(("App Creation", test_app_creation()))
    results.append(("MCP Server Creation", test_mcp_server_creation()))
    
    # Summary
    print()
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print()
    
    if all(result[1] for result in results):
        print("🎉 All tests passed! Phase 1 is ready.")
        print()
        print("Next steps:")
        print("1. Review the new files created")
        print("2. Proceed to Phase 2: Refactor existing components")
        return 0
    else:
        print("⚠️  Some tests failed. Please review errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
