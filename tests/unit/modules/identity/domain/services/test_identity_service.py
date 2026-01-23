import pytest
import base64
import json
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from fastapi import HTTPException

from workspace_platform.modules.identity.domain.services.identity_service import IdentityService
from workspace_platform.modules.identity.domain.entities import Integration, Tenant

@pytest.fixture
def mock_oauth_adapter():
    with patch("workspace_platform.modules.identity.domain.services.identity_service.OAuthAdapter") as MockAdapter:
        adapter = MockAdapter.return_value
        yield adapter

@pytest.fixture
def identity_service(mock_db_session, mock_oauth_adapter):
    return IdentityService(mock_db_session)

@pytest.fixture
def mock_tenant():
    return Tenant(id="tenant-123", name="test-tenant", created_at=datetime.utcnow(), is_active=True)

@pytest.fixture
def mock_credentials():
    creds = MagicMock()
    creds.token = "access_token"
    creds.refresh_token = "refresh_token"
    creds.expiry = datetime.utcnow()
    return creds

@pytest.mark.asyncio
async def test_initiate_integration(identity_service):
    """Test generating auth URL"""
    identity_service.oauth_adapter.create_authorization_url.return_value = "http://auth-url"
    
    url = await identity_service.initiate_integration(
        tenant_id="tenant-123",
        service="gmail",
        tools=["read_email"]
    )
    
    assert url == "http://auth-url"
    identity_service.oauth_adapter.create_authorization_url.assert_called_with(
        tenant_id="tenant-123",
        service="gmail",
        tools=["read_email"]
    )

@pytest.mark.asyncio
async def test_complete_integration_success(identity_service, mock_db_session, mock_tenant, mock_credentials):
    """Test successful OAuth completion"""
    
    # 1. Mock state
    state_data = json.dumps({"tenant_id": "tenant-123", "service": "gmail", "tools": []})
    state = base64.urlsafe_b64encode(state_data.encode()).decode()
    
    # 2. Mock Adapter
    identity_service.oauth_adapter.exchange_code_for_credentials.return_value = mock_credentials
    
    # 3. Mock Google Info
    with patch.object(identity_service, '_get_google_user_email', return_value="user@example.com"):
        # 4. Mock Repos
        identity_service.tenant_repo.get_by_id = AsyncMock(return_value=mock_tenant)
        identity_service.account_repo.get_by_email = AsyncMock(return_value=None)
        identity_service.account_repo.create = AsyncMock(side_effect=lambda x: x) # Return same object
        
        # Mock Integration Repo create
        mock_integration = Integration(
            id="int-uuid", account_id="acc-uuid", service="gmail", mcp_token="token",
            created_at=datetime.utcnow(), is_active=True
        )
        identity_service.integration_repo.create = AsyncMock(return_value=mock_integration)
        
        # ACT
        result = await identity_service.complete_integration(code="auth_code", state=state)
        
        # ASSERT
        assert result.service == "gmail"
        assert result.is_active is True
        identity_service.tenant_repo.get_by_id.assert_called_with("tenant-123")
        identity_service.account_repo.create.assert_called_once()
        identity_service.integration_repo.create.assert_called_once()    

@pytest.mark.asyncio
async def test_complete_integration_invalid_state(identity_service):
    """Test completion fails with invalid state"""
    with pytest.raises(HTTPException) as exc:
        await identity_service.complete_integration(code="code", state="invalid_base64")
    
    assert exc.value.status_code == 400
    assert "Invalid state" in exc.value.detail

@pytest.mark.asyncio
async def test_complete_integration_tenant_not_found(identity_service, mock_credentials):
    """Test completion fails if tenant not found"""
    
    state_data = json.dumps({"tenant_id": "tenant-123", "service": "gmail"})
    state = base64.urlsafe_b64encode(state_data.encode()).decode()
    
    identity_service.oauth_adapter.exchange_code_for_credentials.return_value = mock_credentials
    
    with patch.object(identity_service, '_get_google_user_email', return_value="user@example.com"):
        identity_service.tenant_repo.get_by_id = AsyncMock(return_value=None)
        
        with pytest.raises(HTTPException) as exc:
            await identity_service.complete_integration(code="code", state=state)
        
        assert exc.value.status_code == 404
        assert "Tenant" in exc.value.detail

@pytest.mark.asyncio
async def test_complete_integration_no_email(identity_service, mock_credentials):
    """Test completion fails if email cannot be retrieved"""
    
    state_data = json.dumps({"tenant_id": "tenant-123", "service": "gmail"})
    state = base64.urlsafe_b64encode(state_data.encode()).decode()
    
    identity_service.oauth_adapter.exchange_code_for_credentials.return_value = mock_credentials
    
    with patch.object(identity_service, '_get_google_user_email', return_value=None):
        with pytest.raises(HTTPException) as exc:
            await identity_service.complete_integration(code="code", state=state)
        
        assert exc.value.status_code == 400
        assert "email" in exc.value.detail
