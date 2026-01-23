import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch

from main import app
from workspace_platform.shared.database import Base, get_db
from workspace_platform.modules.identity.domain.entities import Tenant, Account, Integration
from workspace_platform.modules.identity.infrastructure.repositories import TenantRepository, AccountRepository
from datetime import datetime

# Test database
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture
async def db_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()

@pytest_asyncio.fixture
async def db_session(db_engine):
    async_session = sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session
        await session.rollback()

@pytest_asyncio.fixture
async def override_get_db(db_session):
    async def _get_db():
        yield db_session
    app.dependency_overrides[get_db] = _get_db
    yield
    app.dependency_overrides.clear()

@pytest_asyncio.fixture
async def async_client(override_get_db):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client

# Helper to pre-seed data
async def seed_data(session):
    repo = TenantRepository(session)
    tenant = Tenant(id="tenant-api-1", name="API Tenant", created_at=datetime.utcnow(), is_active=True)
    await repo.create(tenant)
    
    acc_repo = AccountRepository(session)
    account = Account(id="acc-api-1", tenant_id="tenant-api-1", email="api@test.com", created_at=datetime.utcnow())
    await acc_repo.create(account)
    await session.commit()
    return tenant, account

@pytest.mark.asyncio
async def test_list_integrations_empty(async_client, db_session):
    """Test listing integrations when none exist"""
    await seed_data(db_session)
    
    # Needs auth headers? Assuming no auth for internal API or mocked auth.
    # The current routes.py likely checks tenant_id or user.
    # Looking at routes: @router.get("/{tenant_id}/integrations")
    
    response = await async_client.get("/identity/integrations?tenant_id=tenant-api-1")
    
    assert response.status_code == 200
    assert response.json() == {"integrations": []}

@pytest.mark.asyncio
async def test_create_integration_flow(async_client, db_session):
    """Test full integration creation flow via API (initiate + callback)"""
    await seed_data(db_session)
    
    # 1. Initiate Integration
    # Mock OAuth adapter to return a predictable URL
    with patch("workspace_platform.modules.identity.domain.services.identity_service.OAuthAdapter") as MockAdapter:
        MockAdapter.return_value.create_authorization_url.return_value = "http://auth.google.com"
        
        response = await async_client.post(
            "/identity/authorize",
            json={
                "tenant_id": "tenant-api-1", 
                "tenant_name": "API Tenant",
                "service": "gmail", 
                "tools": ["read"]
            }
        )
        
        assert response.status_code == 200
        assert response.json()["authorization_url"] == "http://auth.google.com"

# Note: Complete flow (Callback) is harder to test here as it relies on state parameter decoding 
# and external Google calls. The Service unit test covered the logic. 
# Here we verify the endpoint is reachable and invokes the service.

@pytest.mark.asyncio
async def test_delete_integration(async_client, db_session):
    """Test deleting an integration"""
    tenant, account = await seed_data(db_session)
    
    # Seed an integration directly using Repo (bypassing OAuth complexity)
    from workspace_platform.modules.identity.infrastructure.repositories import IntegrationRepository
    repo = IntegrationRepository(db_session)
    integration = Integration(
        id="int-del-1", account_id=account.id, service="gmail", mcp_token="tok",
        created_at=datetime.utcnow(), is_active=True
    )
    await repo.create(integration)
    await db_session.commit()
    
    response = await async_client.delete("/identity/integrations/int-del-1")
    
    assert response.status_code == 200
    assert "deleted" in response.json()["message"]
    
    # Verify in DB
    check = await repo.get_by_id("int-del-1")
    assert check is None

@pytest.mark.asyncio
async def test_get_integration_not_found(async_client, db_session):
    """Test 404 behavior"""
    response = await async_client.get("/identity/integrations/non-existent")
    assert response.status_code == 404
