import unittest
from unittest.mock import MagicMock, patch, AsyncMock
import sys
import os
from datetime import datetime, timedelta

# Add root to path
sys.path.append(os.getcwd())

from auth.token_validator import validate_session_token
from db.models import SessionToken, Identity
from auth.mcp_token_middleware import MCPTokenMiddleware
from starlette.requests import Request
from starlette.datastructures import URL, QueryParams

class TestMCPMiddleware(unittest.IsolatedAsyncioTestCase):
    
    def setUp(self):
        self.db = MagicMock()
        self.mock_app = MagicMock()
    
    def test_validate_session_token_success(self):
        # Setup mocks
        token_str = "test-token"
        mock_session_token = SessionToken(
            token=token_str,
            identity_id="identity-123",
            is_active=True,
            expires_at=datetime.utcnow() + timedelta(days=1)
        )
        mock_identity = Identity(
            id="identity-123",
            tenant_id="tenant-1",
            user_email="test@example.com",
            access_token=b"encrypted",
            refresh_token=b"encrypted"
        )
        
        # Configure DB query chain
        # db.query(SessionToken).filter_by(token=token).first()
        self.db.query.return_value.filter_by.return_value.first.side_effect = [
            mock_session_token,
            mock_identity
        ]
        
        # Mock credentials store verify
        with patch('auth.token_validator.SQLCredentialStore') as MockStore:
            mock_store_instance = MockStore.return_value
            mock_store_instance.load_credential.return_value = MagicMock()
            
            # Execute
            token, identity, creds = validate_session_token(self.db, token_str)
            
            # Verify
            self.assertIsNotNone(token)
            self.assertIsNotNone(identity)
            self.assertIsNotNone(creds)
            self.assertEqual(identity.user_email, "test@example.com")
            
    def test_validate_session_token_expired(self):
        # Setup mocks
        token_str = "expired-token"
        mock_session_token = SessionToken(
            token=token_str,
            identity_id="identity-123",
            is_active=True,
            expires_at=datetime.utcnow() - timedelta(days=1)
        )
        
        self.db.query.return_value.filter_by.return_value.first.return_value = mock_session_token
        
        # Execute
        token, identity, creds = validate_session_token(self.db, token_str)
        
        # Verify
        self.assertIsNone(token)
        self.assertIsNone(identity)
        self.assertIsNone(creds)

    async def test_middleware_injection(self):
        """Test that middleware injects credentials into request state"""
        middleware = MCPTokenMiddleware(self.mock_app)
        
        # Mock Request
        scope = {
            'type': 'http',
            'path': '/mcp',
            'query_string': b'token=valid-token',
            'headers': [],
            'state': {} # Initialize state dict in scope
        }
        request = Request(scope)
        # request.state is read-only property, we inspect it later
        
        # Mock call_next
        async def call_next(req):
            return "Ok"
            
        # Mock DB dependency
        with patch('auth.mcp_token_middleware.get_db') as mock_get_db:
            mock_db_session = MagicMock()
            mock_get_db.return_value = iter([mock_db_session])
            
            # Mock validate_session_token
            with patch('auth.mcp_token_middleware.validate_session_token') as mock_val:
                mock_val.return_value = (
                    MagicMock(), # token
                    MagicMock(user_email="test@example.com", tenant_id="t1"), # identity
                    MagicMock() # credentials
                )
                
                # Execute
                await middleware.dispatch(request, call_next)
                
                # Verify injection
                self.assertTrue(hasattr(request.state, 'mcp_credentials'))
                self.assertEqual(request.state.mcp_user_email, "test@example.com")
                self.assertEqual(request.state.mcp_tenant_id, "t1")

if __name__ == '__main__':
    unittest.main()
