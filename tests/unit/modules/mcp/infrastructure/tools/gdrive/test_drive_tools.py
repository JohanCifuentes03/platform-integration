import pytest
from unittest.mock import MagicMock
from workspace_platform.modules.mcp.infrastructure.tools.gdrive.search import search_drive_files, check_drive_file_public_access

# Helper to unwrap decorators
def get_original_function(func):
    while hasattr(func, "__wrapped__"):
        func = func.__wrapped__
    if hasattr(func, "fn"):  # FastMCP support
        func = func.fn
        while hasattr(func, "__wrapped__"):
            func = func.__wrapped__
    return func

@pytest.fixture
def mock_drive_service():
    service = MagicMock()
    # Mock files method chain
    files_resource = MagicMock()
    service.files.return_value = files_resource
    return service

@pytest.mark.asyncio
async def test_search_drive_files_success(mock_drive_service):
    """Test searching drive files with results"""
    
    # Mock execute response
    mock_drive_service.files().list().execute.return_value = {
        "files": [
            {"id": "file-1", "name": "Report.pdf", "mimeType": "application/pdf", "size": "100", "webViewLink": "http://link", "modifiedTime": "2023-01-01"}
        ]
    }
    
    original_search = get_original_function(search_drive_files)
    
    result = await original_search(
        service=mock_drive_service,
        user_google_email="test@example.com",
        query="Report",
        page_size=5
    )
    
    # Verification
    assert "Found 1 files" in result
    assert "Report.pdf" in result
    assert "file-1" in result
    
    # Verify query formatting (free text should be wrapped)
    args, kwargs = mock_drive_service.files().list.call_args
    assert "fullText contains 'Report'" in kwargs["q"]
    assert kwargs["pageSize"] == 5

@pytest.mark.asyncio
async def test_search_drive_files_empty(mock_drive_service):
    """Test search with no results"""
    mock_drive_service.files().list().execute.return_value = {"files": []}
    
    original_search = get_original_function(search_drive_files)
    
    result = await original_search(
        service=mock_drive_service,
        user_google_email="test@example.com",
        query="NonExistent"
    )
    
    assert "No files found" in result

@pytest.mark.asyncio
async def test_check_drive_file_public_access_enabled(mock_drive_service):
    """Test checking public access when enabled"""
    
    # Needs two calls: 1. Search for file ID, 2. Get permissions
    
    # Mock search result (list)
    mock_list = MagicMock()
    mock_list.execute.return_value = {
        "files": [{"id": "vid-123", "name": "Video.mp4"}]
    }
    
    # Mock get permissions result (get)
    mock_get = MagicMock()
    mock_get.execute.return_value = {
        "id": "vid-123",
        "name": "Video.mp4",
        "mimeType": "video/mp4",
        "shared": True,
        "permissions": [
            {"type": "anyone", "role": "reader"}  # Public link logic check
        ]
    }
    
    mock_drive_service.files().list.return_value = mock_list
    mock_drive_service.files().get.return_value = mock_get
    
    original_check = get_original_function(check_drive_file_public_access)
    
    result = await original_check(
        service=mock_drive_service,
        user_google_email="test@example.com",
        file_name="Video.mp4"
    )
    
    assert "PUBLIC ACCESS ENABLED" in result

@pytest.mark.asyncio
async def test_check_drive_file_public_access_disabled(mock_drive_service):
    """Test checking public access when disabled"""
    mock_drive_service.files().list().execute.return_value = {
        "files": [{"id": "doc-456", "name": "Secret.docs"}]
    }
    mock_drive_service.files().get().execute.return_value = {
        "id": "doc-456",
        "name": "Secret.docs",
        "mimeType": "application/docs",
        "shared": False,
        "permissions": []
    }
    
    original_check = get_original_function(check_drive_file_public_access)
    
    result = await original_check(
        service=mock_drive_service,
        user_google_email="test@example.com",
        file_name="Secret.docs"
    )
    
    assert "NO PUBLIC ACCESS" in result
