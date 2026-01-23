import pytest
import uuid
from unittest.mock import AsyncMock
from datetime import datetime, timezone
from fastapi import HTTPException

from workspace_platform.modules.identity.domain.services.tenant_service import TenantService
from workspace_platform.modules.identity.domain.entities.tenant import Tenant

@pytest.fixture
def tenant_service(mock_db_session):
    return TenantService(mock_db_session)

@pytest.fixture
def mock_tenant():
    return Tenant(
        id=str(uuid.uuid4()),
        name="test-tenant",
        created_at=datetime.now(timezone.utc),
        is_active=True
    )

@pytest.mark.asyncio
async def test_get_tenant_by_id_success(tenant_service, mock_tenant):
    """Test getting tenant by ID"""
    
    tenant_service.tenant_repo.get_by_name = AsyncMock(return_value=None)
    tenant_service.tenant_repo.get_by_id = AsyncMock(return_value=mock_tenant)
    tenant_service.account_repo.get_by_tenant = AsyncMock(return_value=[])
    
    result = await tenant_service.get_tenant(mock_tenant.id)
    
    assert result["id"] == mock_tenant.id
    assert result["name"] == "test-tenant"

@pytest.mark.asyncio
async def test_get_tenant_not_found(tenant_service):
    """Test getting tenant raises 404 if not found"""
    
    tenant_service.tenant_repo.get_by_id = AsyncMock(return_value=None)
    tenant_service.tenant_repo.get_by_name = AsyncMock(return_value=None)
    
    with pytest.raises(HTTPException) as exc:
        await tenant_service.get_tenant("non-existent")
    
    assert exc.value.status_code == 404

@pytest.mark.asyncio
async def test_list_tenants_success(tenant_service, mock_tenant):
    """Test listing all tenants"""
    
    tenant_service.tenant_repo.get_all = AsyncMock(return_value=[mock_tenant])
    
    result = await tenant_service.list_tenants()
    
    assert len(result) == 1
    assert result[0]["id"] == str(mock_tenant.id)

@pytest.mark.asyncio
async def test_delete_tenant_success(tenant_service, mock_tenant):
    """Test deleting tenant"""
    
    tenant_service.tenant_repo.get_by_name = AsyncMock(return_value=None)
    tenant_service.tenant_repo.get_by_id = AsyncMock(return_value=mock_tenant)
    tenant_service.tenant_repo.delete = AsyncMock(return_value=True)
    
    result = await tenant_service.delete_tenant(mock_tenant.id)
    
    assert "deleted" in result["message"]
    tenant_service.tenant_repo.delete.assert_called_once_with(mock_tenant.id)
