import pytest
from unittest.mock import MagicMock
from googleapiclient.errors import HttpError
from workspace_platform.modules.mcp.infrastructure.tools.gmail.gmail_tools import get_gmail_message_content, search_gmail_messages

# Helper to unwrap decorators
def get_original_function(func):
    while hasattr(func, "__wrapped__"):
        func = func.__wrapped__
    # If it's a FastMCP Tool object, get the underlying function
    if hasattr(func, "fn"):
        func = func.fn
        while hasattr(func, "__wrapped__"):
            func = func.__wrapped__
    return func

@pytest.fixture
def mock_gmail_service():
    service = MagicMock()
    users_mock = MagicMock()
    messages_mock = MagicMock()
    service.users.return_value = users_mock
    users_mock.messages.return_value = messages_mock
    return service

@pytest.mark.asyncio
async def test_search_gmail_messages_found(mock_gmail_service):
    """Test searching messages with results"""
    
    # Mock list response
    list_execute_mock = MagicMock()
    list_execute_mock.return_value = {
        "messages": [
            {"id": "msg-1", "threadId": "thread-1"},
            {"id": "msg-2", "threadId": "thread-2"}
        ]
    }
    mock_gmail_service.users().messages().list().execute = list_execute_mock
    
    # Mock get details response (for snippet extraction)
    get_execute_mock = MagicMock()
    # Return different values for sequential calls if needed, or generic
    get_execute_mock.return_value = {
        "id": "msg-1",
        "snippet": "Test snippet...",
        "payload": {"headers": [{"name": "Subject", "value": "Test Subject"}, {"name": "From", "value": "sender@test.com"}]}
    }
    mock_gmail_service.users().messages().get().execute = get_execute_mock

    original_search = get_original_function(search_gmail_messages)
    
    result = await original_search(
        service=mock_gmail_service,
        query="subject:test",
        user_google_email="test@example.com"
    )
    
    assert "Found 2 messages" in result
    assert "Message ID: msg-1" in result
    assert "Thread ID: thread-1" in result
    # It does NOT fetch snippets, so don't assert subject

@pytest.mark.asyncio
async def test_search_gmail_messages_empty(mock_gmail_service):
    """Test searching messages with no results"""
    
    mock_gmail_service.users().messages().list().execute.return_value = {"messages": []}
    
    original_search = get_original_function(search_gmail_messages)
    
    result = await original_search(
        service=mock_gmail_service,
        query="non-existent",
        user_google_email="test@example.com"
    )
    
    assert "No messages found" in result

@pytest.mark.asyncio
async def test_get_gmail_message_content(mock_gmail_service):
    """Test retrieving message content"""
    
    mock_gmail_service.users().messages().get().execute.return_value = {
        "id": "msg-123",
        "payload": {
            "mimeType": "text/plain",
            "headers": [
                {"name": "Subject", "value": "Important Update"},
                {"name": "From", "value": "boss@company.com"},
                {"name": "To", "value": "me@company.com"}
            ],
            "body": {"data": "SGVsbG8gV29ybGQ="} # "Hello World" in base64
        }
    }
    
    original_get = get_original_function(get_gmail_message_content)
    
    result = await original_get(
        service=mock_gmail_service,
        message_id="msg-123",
        user_google_email="test@example.com"
    )
    
    assert "Subject: Important Update" in result
    assert "From:" in result and "boss@company.com" in result
    assert "Hello World" in result

@pytest.mark.asyncio
async def test_search_gmail_api_error(mock_gmail_service):
    """Test handling of Google API limits/crashing"""
    # Mock HttpError (e.g. 500)
    error_content = b'{"error": {"code": 500, "message": "Backend Error"}}'
    resp = MagicMock(status=500)
    mock_gmail_service.users().messages().list().execute.side_effect = HttpError(resp, error_content)
    
    original_search = get_original_function(search_gmail_messages)
    
    # Expect raw HttpError because we unwrapped the decorator
    with pytest.raises(HttpError) as exc_info:
        await original_search(
            service=mock_gmail_service,
            user_google_email="test@example.com",
            query="fail"
        )
    
    assert "Backend Error" in str(exc_info.value)

@pytest.mark.asyncio
async def test_search_gmail_empty_input(mock_gmail_service):
    """Test empty query behavior"""
    mock_gmail_service.users().messages().list().execute.return_value = {"messages": []}
    
    original_search = get_original_function(search_gmail_messages)
    
    result = await original_search(
        service=mock_gmail_service,
        user_google_email="test@example.com",
        query=""
    )
    
    assert "No messages found" in result

@pytest.mark.asyncio
async def test_get_message_invalid_id(mock_gmail_service):
    """Test getting a message with 404 Not Found"""
    error_content = b'{"error": {"code": 404, "message": "Not Found"}}'
    resp = MagicMock(status=404)
    mock_gmail_service.users().messages().get().execute.side_effect = HttpError(resp, error_content)
    
    original_get = get_original_function(get_gmail_message_content)
    
    with pytest.raises(HttpError) as exc_info:
        await original_get(
            service=mock_gmail_service,
            user_google_email="test@example.com",
            message_id="invalid-id"
        )
            
    assert "Not Found" in str(exc_info.value)
