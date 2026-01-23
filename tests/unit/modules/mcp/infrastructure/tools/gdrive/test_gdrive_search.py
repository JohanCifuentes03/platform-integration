import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from workspace_platform.modules.mcp.infrastructure.tools.gdrive.search import search_drive_files, list_drive_items

# Helper to unwrap decorators
def get_original_function(func):
    while hasattr(func, "__wrapped__"):
        func = func.__wrapped__
    # If it's a FastMCP Tool object, get the underlying function
    if hasattr(func, "fn"):
        func = func.fn
        # And unwrap that too if needed
        while hasattr(func, "__wrapped__"):
            func = func.__wrapped__
    return func

@pytest.fixture
def mock_drive_service():
    service = MagicMock()
    # Mock files().list().execute()
    files_mock = MagicMock()
    list_mock = MagicMock()
    execute_mock = MagicMock()
    
    service.files.return_value = files_mock
    files_mock.list.return_value = list_mock
    list_mock.execute = execute_mock
    
    return service

@pytest.mark.asyncio
async def test_search_drive_files_found(mock_drive_service):
    """Test searching files with results"""
    
    # Mock response
    mock_drive_service.files().list().execute.return_value = {
        "files": [
            {"id": "file1", "name": "Document 1", "mimeType": "application/pdf", "size": "1024", "webViewLink": "http://link1"},
            {"id": "file2", "name": "Document 2", "mimeType": "application/vnd.google-apps.document", "webViewLink": "http://link2"}
        ]
    }
    
    # Unwrap and call
    original_search = get_original_function(search_drive_files)
    
    result = await original_search(
        service=mock_drive_service,
        user_google_email="test@example.com",
        query="Document"
    )
    
    assert "Found 2 files" in result
    assert "Document 1" in result
    assert "Document 2" in result
    # Verify API call
    args, kwargs = mock_drive_service.files().list.call_args
    assert "fullText contains 'Document'" in kwargs["q"]

@pytest.mark.asyncio
async def test_search_drive_files_empty(mock_drive_service):
    """Test searching files with no results"""
    
    mock_drive_service.files().list().execute.return_value = {"files": []}
    
    original_search = get_original_function(search_drive_files)
    
    result = await original_search(
        service=mock_drive_service,
        user_google_email="test@example.com",
        query="NonExistent"
    )
    
    assert "No files found" in result

@pytest.mark.asyncio
async def test_list_drive_items_root(mock_drive_service):
    """Test listing root items"""
    
    mock_drive_service.files().list().execute.return_value = {
        "files": [
            {"id": "folder1", "name": "Folder 1", "mimeType": "application/vnd.google-apps.folder", "webViewLink": "http://link_folder"}
        ]
    }
    
    # Mock resolve_folder_id to return "root"
    with patch("workspace_platform.modules.mcp.infrastructure.tools.gdrive.search.resolve_folder_id", new=AsyncMock(return_value="root")):
        original_list = get_original_function(list_drive_items)
        
        result = await original_list(
            service=mock_drive_service,
            user_google_email="test@example.com",
            folder_id="root"
        )
        
        assert "Found 1 items" in result
        assert "Folder 1" in result

@pytest.mark.asyncio
async def test_list_drive_items_structured_query(mock_drive_service):
    """Test that structured queries are passed as-is"""
    
    # Unwrap
    original_search = get_original_function(search_drive_files)
    
    # Structured query (e.g., name = 'foo')
    await original_search(
        service=mock_drive_service,
        user_google_email="test@example.com",
        query="name = 'Budget'"
    )
    
    args, kwargs = mock_drive_service.files().list.call_args
    # It should detect it's structured and NOT modify it
    assert kwargs['q'] == "name = 'Budget'"
