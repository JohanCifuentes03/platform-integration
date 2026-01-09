"""
End-to-End Test Script - Final Verification

This script tests the complete migration to validate:
1. Server starts correctly with new architecture
2. Management API endpoints are accessible
3. MCP endpoint is mounted
4. Session token middleware is working
"""
import subprocess
import time
import requests
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ServerTester:
    """Helper class to test the server"""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.server_process = None
    
    def start_server(self):
        """Start the server in background"""
        print("\n🚀 Starting server...")
        self.server_process = subprocess.Popen(
            ["uv", "run", "python", "main.py", "--transport", "http", "--port", "8000"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Wait for server to start
        max_wait = 10
        for i in range(max_wait):
            try:
                response = requests.get(f"{self.base_url}/health", timeout=1)
                if response.status_code == 200:
                    print(f"✅ Server started successfully (took {i+1}s)")
                    return True
            except requests.exceptions.RequestException:
                time.sleep(1)
        
        print("❌ Server failed to start within timeout")
        return False
    
    def stop_server(self):
        """Stop the server"""
        if self.server_process:
            print("\n🛑 Stopping server...")
            self.server_process.terminate()
            self.server_process.wait(timeout=5)
            print("✅ Server stopped")
    
    def test_health_check(self):
        """Test main health check"""
        print("\n" + "=" * 60)
        print("Test: Health Check - /health")
        print("=" * 60)
        
        try:
            response = requests.get(f"{self.base_url}/health")
            print(f"Status: {response.status_code}")
            print(f"Response: {response.json()}")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert data["service"] == "workspace-mcp"
            
            print("✅ PASS")
            return True
        except Exception as e:
            print(f"❌ FAIL: {e}")
            return False
    
    def test_management_health(self):
        """Test management API health check"""
        print("\n" + "=" * 60)
        print("Test: Management API Health - /management/health")
        print("=" * 60)
        
        try:
            response = requests.get(f"{self.base_url}/management/health")
            print(f"Status: {response.status_code}")
            print(f"Response: {response.json()}")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ok"
            
            print("✅ PASS")
            return True
        except Exception as e:
            print(f"❌ FAIL: {e}")
            return False
    
    def test_mcp_without_token(self):
        """Test MCP endpoint without token (should return 401)"""
        print("\n" + "=" * 60)
        print("Test: MCP Endpoint Without Token - /mcp")
        print("=" * 60)
        
        try:
            response = requests.get(f"{self.base_url}/mcp")
            print(f"Status: {response.status_code}")
            print(f"Response: {response.json()}")
            
            assert response.status_code == 401
            data = response.json()
            assert  "Bearer token required" in data.get("message", "")
            
            print("✅ PASS - Correctly rejected request without token")
            return True
        except Exception as e:
            print(f"❌ FAIL: {e}")
            return False
    
    def test_api_docs(self):
        """Test that API docs are available"""
        print("\n" + "=" * 60)
        print("Test: API Documentation - /docs")
        print("=" * 60)
        
        try:
            response = requests.get(f"{self.base_url}/docs")
            print(f"Status: {response.status_code}")
            
            assert response.status_code == 200
            assert "swagger" in response.text.lower() or "openapi" in response.text.lower()
            
            print("✅ PASS - API docs available")
            return True
        except Exception as e:
            print(f"❌ FAIL: {e}")
            return False
    
    def test_openapi_schema(self):
        """Test OpenAPI schema generation"""
        print("\n" + "=" * 60)
        print("Test: OpenAPI Schema - /openapi.json")
        print("=" * 60)
        
        try:
            response = requests.get(f"{self.base_url}/openapi.json")
            print(f"Status: {response.status_code}")
            
            assert response.status_code == 200
            data = response.json()
            
            # Check for expected endpoints
            paths = data.get("paths", {})
            print(f"\nRegistered endpoints: {len(paths)}")
            
            management_endpoints = [p for p in paths.keys() if p.startswith("/management")]
            print(f"Management API endpoints: {len(management_endpoints)}")
            for endpoint in management_endpoints[:5]:
                print(f"  - {endpoint}")
            
            # Verify key endpoints exist
            assert "/health" in paths
            assert "/management/health" in paths
            assert "/management/authorize" in paths
            assert "/management/sessions" in paths
            
            print("\n✅ PASS - OpenAPI schema valid")
            return True
        except Exception as e:
            print(f"❌ FAIL: {e}")
            return False


def main():
    """Run end-to-end tests"""
    print("\n" + "=" * 60)
    print("🧪 END-TO-END TESTING - FINAL VERIFICATION")
    print("=" * 60)
    
    tester = ServerTester()
    results = []
    
    try:
        # Start server
        if not tester.start_server():
            print("\n❌ Cannot start server, aborting tests")
            return 1
        
        # Run tests
        time.sleep(2)  # Give server a moment to fully initialize
        
        results.append(("Health Check", tester.test_health_check()))
        results.append(("Management API Health", tester.test_management_health()))
        results.append(("MCP Without Token", tester.test_mcp_without_token()))
        results.append(("API Documentation", tester.test_api_docs()))
        results.append(("OpenAPI Schema", tester.test_openapi_schema()))
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
    finally:
        # Always stop the server
        tester.stop_server()
    
    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print()
    
    if all(result[1] for result in results):
        print("🎉 ALL TESTS PASSED!")
        print()
        print("=" * 60)
        print("✅ Migration Complete!")
        print("=" * 60)
        print()
        print("Your multi-tenant Google Workspace MCP Server is ready!")
        print()
        print("Next steps:")
        print("1. Configure OAuth credentials in .env")
        print("2. Test OAuth flow with a real tenant")
        print("3. Create session tokens")
        print("4. Connect MCP clients")
        print()
        print("For more information, see:")
        print("  - README_MULTITENANT.md")
        print("  - http://localhost:8000/docs (when server running)")
        print("=" * 60)
        return 0
    else:
        failed_count = sum(1 for _, passed in results if not passed)
        print(f"⚠️  {failed_count} test(s) failed. Please review errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
