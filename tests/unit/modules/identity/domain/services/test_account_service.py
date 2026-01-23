import pytest
import uuid
from unittest.mock import AsyncMock
from datetime import datetime, timezone
from fastapi import HTTPException

from workspace_platform.modules.identity.domain.services.account_service import AccountService
from workspace_platform.modules.identity.domain.entities.account import Account
from workspace_platform.modules.identity.domain.entities.tenant import Tenant

@pytest.fixture
def account_service(mock_db_session):
    return AccountService(mock_db_session)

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

@pytest.mark.asyncio
async def test_list_accounts_success(account_service, mock_tenant, mock_account):
    """Test listing accounts for a tenant"""
    
    account_service.tenant_repo.get_by_name = AsyncMock(return_value=mock_tenant)
    account_service.account_repo.get_by_tenant = AsyncMock(return_value=[mock_account])
    account_service.integration_repo.get_by_account = AsyncMock(return_value=[])
    
    result = await account_service.list_accounts("test-tenant")
    
    assert len(result["accounts"]) == 1
    assert result["accounts"][0]["user_email"] == "test@example.com"

@pytest.mark.asyncio
async def test_list_accounts_tenant_not_found(account_service):
    """Test listing accounts raises 404 if tenant not found"""
    
    account_service.tenant_repo.get_by_name = AsyncMock(return_value=None)
    account_service.tenant_repo.get_by_id = AsyncMock(return_value=None)
    
    with pytest.raises(HTTPException) as exc:
        await account_service.list_accounts("non-existent")
    
    assert exc.value.status_code == 404

@pytest.mark.asyncio
async def test_get_account_success(account_service, mock_account):
    """Test getting account by ID"""
    
    account_service.account_repo.get_by_id = AsyncMock(return_value=mock_account)
    account_service.integration_repo.get_by_account = AsyncMock(return_value=[])
    
    result = await account_service.get_account(mock_account.id)
    
    assert result["id"] == mock_account.id
    assert result["email"] == mock_account.email

@pytest.mark.asyncio
async def test_get_account_not_found(account_service):
    """Test getting account raises 404 if not found"""
    
    account_service.account_repo.get_by_id = AsyncMock(return_value=None)
    
    with pytest.raises(HTTPException) as exc:
        await account_service.get_account("non-existent")
    
    assert exc.value.status_code == 404

@pytest.mark.asyncio
async def test_delete_account_success(account_service, mock_account):
    """Test deleting account"""
    
    account_service.account_repo.get_by_id = AsyncMock(return_value=mock_account)
    account_service.account_repo.delete = AsyncMock(return_value=True)
    
    result = await account_service.delete_account(mock_account.id)
    
    assert "deleted" in result["message"]
    account_service.account_repo.delete.assert_called_once_with(mock_account.id)
