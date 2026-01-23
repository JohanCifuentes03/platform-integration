import pytest
import uuid
from unittest.mock import AsyncMock
from datetime import datetime, timezone
from fastapi import HTTPException

from workspace_platform.modules.identity.domain.services.integration_service import IntegrationService
from workspace_platform.modules.identity.domain.entities.integration import Integration
from workspace_platform.modules.identity.domain.entities.account import Account
from workspace_platform.modules.identity.domain.entities.tenant import Tenant

@pytest.fixture
def integration_service(mock_db_session):
    return IntegrationService(mock_db_session)

@pytest.fixture
def mock_tenant():
    return Tenant(
        id="tenant-123",
        name="test-tenant",
        created_at=datetime.now(timezone.utc),
        is_active=True
    )

@pytest.fixture
def mock_account():
    return Account(
        id=str(uuid.uuid4()),
        email="test@example.com",
        tenant_id="tenant-123",
        created_at=datetime.now(timezone.utc)
    )

@pytest.fixture
def mock_integration(mock_account):
    return Integration(
        id=str(uuid.uuid4()),
        account_id=mock_account.id,
        service="drive",
        mcp_token="mcp-token-123",
        tools=["read_files"],
        created_at=datetime.now(timezone.utc),
        is_active=True
    )

@pytest.mark.asyncio
async def test_list_integrations_success(integration_service, mock_db_session, mock_tenant, mock_account, mock_integration):
    """Test listing integrations successfully by tenant ID"""
    
    # Mock repositories
    integration_service.tenant_repo.get_by_name = AsyncMock(return_value=mock_tenant)
    integration_service.account_repo.get_by_tenant = AsyncMock(return_value=[mock_account])
    integration_service.integration_repo.get_by_account = AsyncMock(return_value=[mock_integration])
    
    result = await integration_service.list_integrations("test-tenant")
    
    assert len(result) == 1
    assert result[0]["integration_id"] == str(mock_integration.id)
    assert result[0]["email"] == mock_account.email
    assert result[0]["service"] == "drive"

@pytest.mark.asyncio
async def test_list_integrations_tenant_not_found(integration_service):
    """Test listing integrations raises 404 when tenant not found"""
    
    integration_service.tenant_repo.get_by_name = AsyncMock(return_value=None)
    integration_service.tenant_repo.get_by_id = AsyncMock(return_value=None)
    
    with pytest.raises(HTTPException) as exc:
        await integration_service.list_integrations("non-existent")
    
    assert exc.value.status_code == 404
    assert "not found" in exc.value.detail

@pytest.mark.asyncio
async def test_get_integration_success(integration_service, mock_account, mock_integration):
    """Test getting a single integration by ID"""
    
    integration_service.integration_repo.get_by_id = AsyncMock(return_value=mock_integration)
    integration_service.account_repo.get_by_id = AsyncMock(return_value=mock_account)
    
    result = await integration_service.get_integration(str(mock_integration.id))
    
    assert result["id"] == str(mock_integration.id)
    assert result["email"] == mock_account.email
    assert "mcp_url" in result

@pytest.mark.asyncio
async def test_get_integration_not_found(integration_service):
    """Test getting integration raises 404 if not found"""
    
    integration_service.integration_repo.get_by_id = AsyncMock(return_value=None)
    
    with pytest.raises(HTTPException) as exc:
        await integration_service.get_integration("non-existent")
    
    assert exc.value.status_code == 404

@pytest.mark.asyncio
async def test_delete_integration_success(integration_service, mock_integration):
    """Test deleting integration successfully"""
    
    integration_service.integration_repo.get_by_id = AsyncMock(return_value=mock_integration)
    integration_service.integration_repo.delete = AsyncMock(return_value=True)
    
    result = await integration_service.delete_integration(str(mock_integration.id))
    
    assert "deleted" in result["message"]
    integration_service.integration_repo.delete.assert_called_once_with(str(mock_integration.id))

@pytest.mark.asyncio
async def test_delete_integration_by_token_success(integration_service, mock_integration):
    """Test deleting integration by token successfully"""
    
    integration_service.integration_repo.get_by_mcp_token = AsyncMock(return_value=mock_integration)
    integration_service.integration_repo.delete = AsyncMock(return_value=True)
    
    result = await integration_service.delete_integration_by_token("mcp-token-123")
    
    assert "deleted" in result["message"]
    integration_service.integration_repo.delete.assert_called_once_with(str(mock_integration.id))

@pytest.mark.asyncio
async def test_delete_integration_by_token_not_found(integration_service):
    """Test deleting integration by token raises 404 if token invalid"""
    
    integration_service.integration_repo.get_by_mcp_token = AsyncMock(return_value=None)
    
    with pytest.raises(HTTPException) as exc:
        await integration_service.delete_integration_by_token("invalid-token")
    
    assert exc.value.status_code == 404
