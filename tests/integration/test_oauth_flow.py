import pytest
import pytest_asyncio
import json
import base64
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from unittest.mock import MagicMock, patch
from datetime import datetime

from main import app
from workspace_platform.shared.database import Base, get_db
from workspace_platform.modules.identity.infrastructure.repositories import AccountRepository

# ----------------- DB Setup -----------------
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

# ----------------- OAuth Tests -----------------

@pytest.mark.asyncio
async def test_full_oauth_cycle_success(async_client, db_session):
    """
    Test the complete OAuth lifecycle:
    1. /authorize (Initiate) -> Returns URL
    2. User "approves" (Simulated)
    3. /callback (Complete) -> Creates Account & Integration
    """
    
    # --- Step 1: Initiate ---
    
    # Mock OAuth adapter for initiate
    with patch("workspace_platform.modules.identity.domain.services.identity_service.OAuthAdapter") as MockAdapter:
        # Configuration
        adapter_instance = MockAdapter.return_value
        adapter_instance.create_authorization_url.return_value = "http://google-auth-fake"
        
        # Mock credentials response for callback
        mock_creds = MagicMock()
        mock_creds.token = "access-token-123"
        mock_creds.refresh_token = "refresh-token-456"
        mock_creds.expiry = datetime(2030, 1, 1)
        adapter_instance.exchange_code_for_credentials.return_value = mock_creds
        
        # Mock Google User Info (Sync method!)
        with patch("workspace_platform.modules.identity.domain.services.identity_service.IdentityService._get_google_user_email", new_callable=MagicMock) as mock_get_email:
            mock_get_email.return_value = "user@test.com"

            # ACT 1: Authorize
            init_response = await async_client.post(
                "/identity/authorize",
                json={
                    "tenant_id": "tenant-oauth-1",
                    "tenant_name": "OAuth Tenant",
                    "service": "gmail",
                    "tools": ["read_email"]
                }
            )
            
            assert init_response.status_code == 200
            
            # --- Step 2: Callback ---
            
            # Construct state manually as the frontend would traverse roundtrip
            state_dict = {
                "tenant_id": "tenant-oauth-1",
                "service": "gmail",
                "tools": ["read_email"]
            }
            state_b64 = base64.urlsafe_b64encode(json.dumps(state_dict).encode()).decode()
            
            # ACT 2: Callback
            callback_response = await async_client.get(
                f"/identity/callback?code=fake-auth-code&state={state_b64}"
            )
            
            # ASSERT
            if callback_response.status_code != 200:
                print(f"DEBUG: Callback failed with text: {callback_response.text}")
                
            assert callback_response.status_code == 200, f"Failed with {callback_response.text}"
            html_content = callback_response.text
            
            # Check HTML content for success message and postMessage data
            assert "Autenticación exitosa" in html_content
            assert "user@test.com" in html_content
            assert "status: 'success'" in html_content
            
            # Verify DB Side Effects using Repository
            account_repo = AccountRepository(db_session)
            account = await account_repo.get_by_email("tenant-oauth-1", "user@test.com")
            
            assert account is not None
            assert account.email == "user@test.com"
            
            # Verify Integration
            from workspace_platform.modules.identity.infrastructure.repositories import IntegrationRepository
            int_repo = IntegrationRepository(db_session)
            integrations = await int_repo.get_by_account(account.id)
            
            assert len(integrations) == 1
            assert integrations[0].service == "gmail"
            assert integrations[0].is_active is True

@pytest.mark.asyncio
async def test_oauth_callback_invalid_state(async_client):
    """Test callback with malformed state"""
    response = await async_client.get("/identity/callback?code=abc&state=invalid-base64")
    
    # Should return error HTML page (status 500 in try-except block of endpoint)
    assert response.status_code == 500
    assert "Error de autenticación" in response.text

@pytest.mark.asyncio
async def test_oauth_callback_google_error(async_client, db_session):
    """Test callback when Google returns error"""
    with patch("workspace_platform.modules.identity.domain.services.identity_service.OAuthAdapter") as MockAdapter:
        adapter_instance = MockAdapter.return_value
        adapter_instance.exchange_code_for_credentials.side_effect = Exception("Google Auth Failed")
        
        state_dict = {"tenant_id": "t1", "service": "gmail"}
        state_b64 = base64.urlsafe_b64encode(json.dumps(state_dict).encode()).decode()
        
        response = await async_client.get(f"/identity/callback?code=abc&state={state_b64}")
        
        assert response.status_code == 500
        assert "Google Auth Failed" in response.text
