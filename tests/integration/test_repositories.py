import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from workspace_platform.shared.database import Base
from workspace_platform.modules.identity.infrastructure.repositories import (
    TenantRepository,
    AccountRepository,
    IntegrationRepository,
)
from workspace_platform.modules.identity.domain.entities import (
    Tenant,
    Account,
    Integration,
)
from datetime import datetime

# Test database URL - SQLite in-memory
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_engine():
    """Create test database engine"""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Cleanup
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    """Create test database session"""
    async_session = sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.mark.asyncio
async def test_tenant_repository_create_and_get(db_session):
    """Test creating and retrieving a tenant"""
    repo = TenantRepository(db_session)

    # Create tenant
    tenant = Tenant(
        id="tenant-integration-1",
        name="Test Tenant",
        created_at=datetime.utcnow(),
        is_active=True,
    )

    created = await repo.create(tenant)
    await db_session.commit()

    assert created.id == "tenant-integration-1"
    assert created.name == "Test Tenant"

    # Retrieve tenant
    retrieved = await repo.get_by_id("tenant-integration-1")
    assert retrieved is not None
    assert retrieved.name == "Test Tenant"


@pytest.mark.asyncio
async def test_account_repository_create_and_get_by_email(db_session):
    """Test creating account and retrieving by email"""
    tenant_repo = TenantRepository(db_session)
    account_repo = AccountRepository(db_session)

    # Create tenant first
    tenant = Tenant(
        id="tenant-int-2", name="Tenant 2", created_at=datetime.utcnow(), is_active=True
    )
    await tenant_repo.create(tenant)
    await db_session.commit()

    # Create account
    account = Account(
        id="acc-int-1",
        tenant_id="tenant-int-2",
        email="user@example.com",
        created_at=datetime.utcnow(),
    )

    await account_repo.create(account)
    await db_session.commit()

    # Retrieve by email
    retrieved = await account_repo.get_by_email("tenant-int-2", "user@example.com")
    assert retrieved is not None
    assert retrieved.email == "user@example.com"
    assert retrieved.tenant_id == "tenant-int-2"


@pytest.mark.asyncio
async def test_integration_repository_crud(db_session):
    """Test full CRUD operations on Integration"""
    tenant_repo = TenantRepository(db_session)
    account_repo = AccountRepository(db_session)
    integration_repo = IntegrationRepository(db_session)

    # Setup tenant and account
    tenant = Tenant(id="t3", name="T3", created_at=datetime.utcnow(), is_active=True)
    await tenant_repo.create(tenant)

    account = Account(
        id="a3", tenant_id="t3", email="test@test.com", created_at=datetime.utcnow()
    )
    await account_repo.create(account)
    await db_session.commit()

    # Create integration
    integration = Integration(
        id="int-crud-1",
        account_id="a3",
        service="gmail",
        mcp_token="token-123",
        access_token="access",
        refresh_token="refresh",
        tools=["read_email"],
        created_at=datetime.utcnow(),
        is_active=True,
    )

    created = await integration_repo.create(integration)
    await db_session.commit()

    assert created.service == "gmail"

    # Read
    retrieved = await integration_repo.get_by_id("int-crud-1")
    assert retrieved.mcp_token == "token-123"

    # Update (revoke sets is_active=False)
    revoked = await integration_repo.revoke("int-crud-1")
    await db_session.commit()

    assert revoked is True

    # Verify update persisted
    updated = await integration_repo.get_by_id("int-crud-1")
    assert updated.is_active is False

    # Delete
    deleted = await integration_repo.delete("int-crud-1")
    await db_session.commit()

    assert deleted is True

    deleted_check = await integration_repo.get_by_id("int-crud-1")
    assert deleted_check is None


@pytest.mark.asyncio
async def test_integration_repository_get_by_token(db_session):
    """Test retrieving integration by MCP token"""
    tenant_repo = TenantRepository(db_session)
    account_repo = AccountRepository(db_session)
    integration_repo = IntegrationRepository(db_session)

    # Setup
    tenant = Tenant(id="t4", name="T4", created_at=datetime.utcnow(), is_active=True)
    await tenant_repo.create(tenant)

    account = Account(
        id="a4", tenant_id="t4", email="t4@test.com", created_at=datetime.utcnow()
    )
    await account_repo.create(account)

    integration = Integration(
        id="int-token-1",
        account_id="a4",
        service="calendar",
        mcp_token="unique-token-xyz",
        access_token="access",
        refresh_token="refresh",
        tools=[],
        created_at=datetime.utcnow(),
        is_active=True,
    )

    await integration_repo.create(integration)
    await db_session.commit()

    # Get by token
    retrieved = await integration_repo.get_by_mcp_token("unique-token-xyz")
    assert retrieved is not None
    assert retrieved.id == "int-token-1"
    assert retrieved.service == "calendar"


@pytest.mark.asyncio
async def test_list_accounts_for_tenant(db_session):
    """Test listing all accounts for a tenant"""
    tenant_repo = TenantRepository(db_session)
    account_repo = AccountRepository(db_session)

    # Create tenant
    tenant = Tenant(id="t5", name="T5", created_at=datetime.utcnow(), is_active=True)
    await tenant_repo.create(tenant)

    # Create multiple accounts
    for i in range(3):
        account = Account(
            id=f"acc-list-{i}",
            tenant_id="t5",
            email=f"user{i}@test.com",
            created_at=datetime.utcnow(),
        )
        await account_repo.create(account)

    await db_session.commit()

    # List accounts
    accounts = await account_repo.get_by_tenant("t5")
    assert len(accounts) == 3
    assert all(acc.tenant_id == "t5" for acc in accounts)
