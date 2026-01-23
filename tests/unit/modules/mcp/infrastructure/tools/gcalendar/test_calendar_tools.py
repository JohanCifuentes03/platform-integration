import pytest
from unittest.mock import MagicMock
from workspace_platform.modules.mcp.infrastructure.tools.gcalendar.calendar_tools import list_calendars, create_event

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
def mock_calendar_service():
    service = MagicMock()
    # Prepare nested mocks
    calendar_list = MagicMock()
    events = MagicMock()
    service.calendarList.return_value = calendar_list
    service.events.return_value = events
    return service

@pytest.mark.asyncio
async def test_list_calendars_success(mock_calendar_service):
    """Test listing calendars"""
    
    execute_mock = MagicMock()
    execute_mock.return_value = {
        "items": [
            {"id": "primary", "summary": "Main Calendar", "primary": True},
            {"id": "cal-2", "summary": "Work", "primary": False}
        ]
    }
    mock_calendar_service.calendarList().list().execute = execute_mock
    
    original_list = get_original_function(list_calendars)
    
    result = await original_list(
        service=mock_calendar_service,
        user_google_email="test@example.com"
    )
    
    assert "Main Calendar" in result
    assert "primary" in result
    assert "Work" in result

@pytest.mark.asyncio
async def test_list_calendars_empty(mock_calendar_service):
    """Test empty calendar list"""
    mock_calendar_service.calendarList().list().execute.return_value = {"items": []}
    
    original_list = get_original_function(list_calendars)
    
    result = await original_list(
        service=mock_calendar_service,
        user_google_email="test@example.com"
    )
    
    assert "No calendars found" in result

@pytest.mark.asyncio
async def test_create_event_success(mock_calendar_service):
    """Test creating a simple event"""
    
    # Mock insert response
    mock_calendar_service.events().insert().execute.return_value = {
        "id": "evt-123",
        "htmlLink": "http://event-link",
        "summary": "Team Meeting",
        "start": {"dateTime": "2023-01-01T10:00:00Z"},
        "end": {"dateTime": "2023-01-01T11:00:00Z"}
    }
    
    original_create = get_original_function(create_event)
    
    result = await original_create(
        service=mock_calendar_service,
        user_google_email="test@example.com",
        summary="Team Meeting",
        start_time="2023-01-01T10:00:00Z",
        end_time="2023-01-01T11:00:00Z"
    )
    
    assert "Team Meeting" in result
    assert "http://event-link" in result
    
    # Verify call args
    args, kwargs = mock_calendar_service.events().insert.call_args
    body = kwargs["body"]
    assert body["summary"] == "Team Meeting"
    assert body["start"]["dateTime"].startswith("2023-01-01")

@pytest.mark.asyncio
async def test_create_event_with_attendees(mock_calendar_service):
    """Test creating event with attendees"""
    
    mock_calendar_service.events().insert().execute.return_value = {
        "id": "evt-123",
        "htmlLink": "http://event-link"
    }
    
    original_create = get_original_function(create_event)
    
    await original_create(
        service=mock_calendar_service,
        user_google_email="test@example.com",
        summary="Sync",
        start_time="2023-01-01T10:00:00Z",
        end_time="2023-01-01T11:00:00Z",
        attendees=["colleague@example.com"]
    )
    
    args, kwargs = mock_calendar_service.events().insert.call_args
    body = kwargs["body"]
    assert len(body["attendees"]) == 1
    assert body["attendees"][0]["email"] == "colleague@example.com"

@pytest.mark.asyncio
async def test_create_event_with_meet(mock_calendar_service):
    """Test creating event with Google Meet link"""
    
    execute_mock = MagicMock()
    # Mock response with conference data
    execute_mock.return_value = {
        "id": "evt-meet",
        "htmlLink": "http://event-link",
        "conferenceData": {
            "entryPoints": [
                {"entryPointType": "video", "uri": "https://meet.google.com/abc-defg-hij"}
            ]
        }
    }
    mock_calendar_service.events().insert().execute = execute_mock
    
    original_create = get_original_function(create_event)
    
    result = await original_create(
        service=mock_calendar_service,
        user_google_email="test@example.com",
        summary="Video Call",
        start_time="2023-01-01",
        end_time="2023-01-02",
        add_google_meet=True
    )
    
    assert "Google Meet: https://meet.google.com/abc-defg-hij" in result
    
    # Verify api call included conferenceDataVersion
    args, kwargs = mock_calendar_service.events().insert.call_args
    assert kwargs["conferenceDataVersion"] == 1
    assert "conferenceData" in kwargs["body"]

@pytest.mark.asyncio
async def test_create_event_api_error(mock_calendar_service):
    """Test API failure during creation"""
    from googleapiclient.errors import HttpError
    
    error_content = b'{"error": {"code": 403, "message": "Quota Exceeded"}}'
    resp = MagicMock(status=403)
    mock_calendar_service.events().insert().execute.side_effect = HttpError(resp, error_content)
    
    original_create = get_original_function(create_event)
    
    with pytest.raises(HttpError) as exc_info:
        await original_create(
            service=mock_calendar_service,
            user_google_email="test@example.com",
            summary="Fail",
            start_time="2023-01-01",
            end_time="2023-01-02"
        )
        
    assert "Quota Exceeded" in str(exc_info.value)

@pytest.mark.asyncio
async def test_create_event_invalid_date_pass_through(mock_calendar_service):
    """Test that invalid dates are passed to API (which then fails)"""
    # The tool helper logs warning but returns "invalid-date" as is.
    # So we expect the API call to happen with "invalid-date", and mock the API failure.
    
    original_create = get_original_function(create_event)
    
    # We don't need to mock side_effect, just verify call args.
    # But to prevent crash if it tries to access result, we mock return.
    mock_calendar_service.events().insert().execute.return_value = {}
    
    await original_create(
        service=mock_calendar_service,
        user_google_email="test@example.com",
        summary="Bad Date",
        start_time="invalid-date-string",
        end_time="2023-01-01"
    )
    
    args, kwargs = mock_calendar_service.events().insert.call_args
    body = kwargs["body"]
    
    # Should use "date" or "dateTime"? Logic:
    # {"date": start_time} if "T" not in start_time else {"dateTime": start_time}
    # "invalid-date-string" has no T.
    assert body["start"]["date"] == "invalid-date-string"

