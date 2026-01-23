import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch
from main import app
from workspace_platform.shared.database import get_db


# Patch the service class to avoid real instantiation
@pytest.fixture
def mock_integration_service():
    with patch(
        "workspace_platform.modules.identity.api.v1.endpoints.integrations.IntegrationService"
    ) as MockService:
        service_instance = MockService.return_value
        yield service_instance


@pytest.fixture
async def client(override_get_db):
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_list_integrations_endpoint(client, mock_integration_service):
    """Test GET /integrations"""

    mock_data = [
        {
            "integration_id": "int-123",
            "account_id": "acc-123",
            "service": "gmail",
            "mcp_token": "token-123",
            "tools": ["tool1"],
            "email": "test@example.com",
            "created_at": "2023-01-01T00:00:00Z",
            "expires_at": None,
            "is_active": True,
        }
    ]
    mock_integration_service.list_integrations = AsyncMock(return_value=mock_data)

    response = await client.get("/identity/integrations?tenant_id=tenant-123")

    assert response.status_code == 200
    data = response.json()
    assert len(data["integrations"]) == 1
    assert data["integrations"][0]["integration_id"] == "int-123"
    mock_integration_service.list_integrations.assert_called_with("tenant-123")


@pytest.mark.asyncio
async def test_get_integration_endpoint(client, mock_integration_service):
    """Test GET /integrations/{id}"""

    mock_data = {
        "id": "int-123",
        "service": "gmail",
        "mcp_url": "http://test/mcp?token=xyz",
    }
    mock_integration_service.get_integration = AsyncMock(return_value=mock_data)

    response = await client.get("/identity/integrations/int-123")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "int-123"
    assert data["mcp_url"] == "http://test/mcp?token=xyz"
    mock_integration_service.get_integration.assert_called_with("int-123")


@pytest.mark.asyncio
async def test_delete_integration_endpoint(client, mock_integration_service):
    """Test DELETE /integrations/{id}"""

    mock_integration_service.delete_integration = AsyncMock(
        return_value={"message": "Deleted"}
    )

    response = await client.delete("/identity/integrations/int-123")

    assert response.status_code == 200
    assert response.json()["message"] == "Deleted"
    mock_integration_service.delete_integration.assert_called_with("int-123")


@pytest.mark.asyncio
async def test_delete_integration_by_token_endpoint(client, mock_integration_service):
    """Test DELETE /integrations/by-token/{token}"""

    mock_integration_service.delete_integration_by_token = AsyncMock(
        return_value={"message": "Deleted by token"}
    )

    response = await client.delete("/identity/integrations/by-token/valid-token-123")

    assert response.status_code == 200
    assert response.json()["message"] == "Deleted by token"
    mock_integration_service.delete_integration_by_token.assert_called_with(
        "valid-token-123"
    )
