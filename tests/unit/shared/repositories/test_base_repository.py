import pytest
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy import Column, String
from workspace_platform.shared.repositories.base_repository import BaseRepository
from workspace_platform.shared.database import Base


# Create a dummy model for testing
class DummyModel(Base):
    __tablename__ = "dummy"
    id = Column(String, primary_key=True)
    name = Column(String)


@pytest.fixture
def mock_db_session():
    session = AsyncMock()
    return session


@pytest.fixture
def repository(mock_db_session):
    return BaseRepository(DummyModel, mock_db_session)


@pytest.fixture
def mock_record():
    record = MagicMock()
    record.id = "test-id-123"
    record.name = "Test Record"
    return record


# ==================== get_by_id ====================


@pytest.mark.asyncio
async def test_get_by_id_found(repository, mock_db_session, mock_record):
    """Test get_by_id returns record when found"""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_record
    mock_db_session.execute.return_value = mock_result

    result = await repository.get_by_id("test-id-123")

    assert result == mock_record
    mock_db_session.execute.assert_called_once()


@pytest.mark.asyncio
async def test_get_by_id_not_found(repository, mock_db_session):
    """Test get_by_id returns None when not found"""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_result

    result = await repository.get_by_id("non-existent")

    assert result is None


# ==================== get_all ====================


@pytest.mark.asyncio
async def test_get_all_returns_list(repository, mock_db_session, mock_record):
    """Test get_all returns list of records"""
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [mock_record]
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    mock_db_session.execute.return_value = mock_result

    result = await repository.get_all()

    assert len(result) == 1
    assert result[0] == mock_record


@pytest.mark.asyncio
async def test_get_all_empty(repository, mock_db_session):
    """Test get_all returns empty list when no records"""
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = []
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    mock_db_session.execute.return_value = mock_result

    result = await repository.get_all()

    assert result == []


# ==================== create ====================


@pytest.mark.asyncio
async def test_create_success(repository, mock_db_session):
    """Test create adds and returns new record"""

    await repository.create({"id": "new-id", "name": "New Record"})

    mock_db_session.add.assert_called_once()
    mock_db_session.flush.assert_called_once()
    mock_db_session.refresh.assert_called_once()


# ==================== delete ====================


@pytest.mark.asyncio
async def test_delete_success(repository, mock_db_session, mock_record):
    """Test delete removes record and returns True"""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_record
    mock_db_session.execute.return_value = mock_result

    result = await repository.delete("test-id-123")

    assert result is True
    mock_db_session.delete.assert_called_once_with(mock_record)
    mock_db_session.flush.assert_called_once()


@pytest.mark.asyncio
async def test_delete_not_found(repository, mock_db_session):
    """Test delete returns False when record not found"""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_result

    result = await repository.delete("non-existent")

    assert result is False
    mock_db_session.delete.assert_not_called()


# ==================== exists ====================


@pytest.mark.asyncio
async def test_exists_true(repository, mock_db_session):
    """Test exists returns True when record exists"""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = "test-id-123"
    mock_db_session.execute.return_value = mock_result

    result = await repository.exists("test-id-123")

    assert result is True


@pytest.mark.asyncio
async def test_exists_false(repository, mock_db_session):
    """Test exists returns False when record not found"""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_result

    result = await repository.exists("non-existent")

    assert result is False
