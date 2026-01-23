import pytest
import asyncio
import os
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Generator

# Set environment variables for testing before importing application modules
os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@localhost:5432/test_db"
os.environ["ENCRYPTION_KEY"] = "DbGakkcBUHE3HintwYt6CwmpWHSd5SJafk38e7nmubM="
os.environ["GOOGLE_OAUTH_CLIENT_ID"] = "test_client_id"
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = "test_client_secret"
os.environ["WORKSPACE_EXTERNAL_URL"] = "http://testserver"

@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for each test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_db_session() -> AsyncMock:
    """
    Creates a mock AsyncSession for database operations.
    Useful for testing services avoiding real DB connection.
    """
    session = AsyncMock(spec=AsyncSession)
    # Mock execute result
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    mock_result.scalars.return_value.first.return_value = None
    mock_result.scalar_one_or_none.return_value = None
    session.execute.return_value = mock_result
    
    return session

@pytest.fixture
def mock_google_creds():
    """Mocks Google OAuth credentials object."""
    mock_creds = MagicMock()
    mock_creds.token = "mock_access_token"
    mock_creds.refresh_token = "mock_refresh_token"
    mock_creds.valid = True
    return mock_creds

@pytest.fixture
def override_get_db(mock_db_session):
    async def _override_get_db():
        yield mock_db_session
    return _override_get_db
