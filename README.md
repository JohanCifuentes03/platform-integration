# Google Workspace MCP Server

Multi-tenant Google Workspace integration via MCP (Model Context Protocol) with OAuth 2.1 authentication.

## Overview

This server provides a comprehensive MCP interface to Google Workspace services, supporting multiple tenants with secure, isolated authentication. Built with FastAPI and FastMCP, it offers tools for Gmail, Drive, Calendar, Docs, Sheets, Chat, Forms, Slides, Tasks, and Custom Search.

### Key Features

- **Multi-Tenant Architecture**: Isolated authentication and data access per tenant
- **OAuth 2.1 Authentication**: Secure, modern authentication flow
- **Session-Based Access**: Long-lived session tokens for MCP clients
- **Comprehensive Tool Coverage**: 80+ tools across 10 Google Workspace services
- **FastAPI + FastMCP**: Modern, async Python framework with native MCP support

## Architecture

```
┌─────────────┐
│  MCP Client │
└──────┬──────┘
       │ /mcp?token=SESSION_TOKEN
       ▼
┌─────────────────────────────┐
│   FastAPI Application       │
│  ┌────────────────────────┐ │
│  │ SessionTokenMiddleware │ │  ← Validates token, injects credentials
│  └────────────────────────┘ │
│  ┌────────────────────────┐ │
│  │ FastMCP Server         │ │  ← MCP protocol handler
│  │  - Tools               │ │
│  │  - @require_google_    │ │
│  │    service decorator   │ │
│  └────────────────────────┘ │
└─────────────┬───────────────┘
              │
              ▼
┌──────────────────────────────┐
│  Google Workspace APIs       │
│  (Gmail, Drive, Calendar...) │
└──────────────────────────────┘
```

### Flow

1. **User Authorization** → OAuth 2.1 flow via `/management/authorize`
2. **Identity Creation** → Store encrypted tokens in database
3. **Session Token** → Create long-lived token via `/management/sessions`
4. **MCP Access** → Client connects to `/mcp?token=SESSION_TOKEN`
5. **Tool Execution** → Decorator injects authenticated Google service

## Quick Start

### Prerequisites

- Python 3.11+
- Google Cloud Project with OAuth 2.0 credentials
- Public URL (ngrok, cloudflare tunnel, or deployed server)

### Installation

```bash
# Clone repository
git clone <repository-url>
cd platform-integration

# Install with uv (recommended)
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync

# Or with pip
pip install -e .
```

### Configuration

Create `.env` file:

```bash
# Google OAuth Credentials
GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret

# Public URL (for OAuth callback)
WORKSPACE_EXTERNAL_URL=https://your-domain.com

# Encryption key (generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
ENCRYPTION_KEY=your-fernet-key
```

### Running

```bash
# Start server
uv run python main.py --port 8000

# Or with specific tools only
uv run python main.py --port 8000 --tools gmail drive calendar
```

Server will be available at `http://localhost:8000`

## API Documentation

### Management API

Base URL: `/management`

#### Create Authorization URL

```bash
POST /management/authorize
Content-Type: application/json

{
  "tenant_id": "company-name"
}

Response:
{
  "authorization_url": "https://accounts.google.com/o/oauth2/auth?..."
}
```

User must visit this URL to authorize access.

#### Create Session Token

```bash
POST /management/sessions
Content-Type: application/json

{
  "identity_id": "uuid-from-oauth-callback",
  "expires_in_days": 30
}

Response:
{
  "token": "session-token-uuid",
  "mcp_url": "https://your-domain.com/mcp?token=session-token-uuid",
  "expires_at": "2026-02-08T12:00:00",
  ...
}
```

#### List Sessions

```bash
GET /management/sessions?identity_id=uuid

Response:
[
  {
    "token": "uuid",
    "created_at": "2026-01-09T12:00:00",
    "expires_at": "2026-02-08T12:00:00",
    "is_active": true
  }
]
```

#### Revoke Session

```bash
DELETE /management/sessions/{token}

Response:
{
  "message": "Session revoked successfully"
}
```

### MCP Endpoint

URL: `/mcp?token=SESSION_TOKEN`

Connect your MCP client to this endpoint with the session token in the URL.

**Supported Methods**:
- `tools/list` - List available tools
- `tools/call` - Call a specific tool

**Example** (using curl):

```bash
# List tools
curl -X POST "https://your-domain.com/mcp?token=SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'

# Call tool
curl -X POST "https://your-domain.com/mcp?token=SESSION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {
      "name": "search_gmail_messages",
      "arguments": {"query": "after:2026/01/09", "page_size": 10}
    }
  }'
```

## Available Tools

### Gmail (10+ tools)
- `search_gmail_messages` - Search emails with Gmail query syntax
- `get_gmail_message_content` - Get full email content
- `gmail_send_email` - Send emails
- `get_gmail_thread_content` - Get email thread
- And more...

### Google Drive (15+ tools)
- `drive_list_files` - List files and folders
- `drive_get_file_content` - Download file content
- `drive_search_files` - Search with query
- `drive_create_folder` - Create folders
- And more...

### Google Calendar (8+ tools)
- `calendar_list_events` - List calendar events
- `calendar_create_event` - Create events
- `calendar_update_event` - Update events
- And more...

### Google Docs, Sheets, Slides (35+ tools)
- Document creation, editing, reading
- Spreadsheet operations (cells, formulas, formatting)
- Presentation creation and modification

### Google Chat, Forms, Tasks (15+ tools)
- Chat messaging and space management
- Form creation and response viewing
- Task list operations

### Google Custom Search (1 tool)
- Web search using Google Custom Search API

**Total**: 80+ tools across 10 services

## Development

### Project Structure

```
platform-integration/
├── api/                   # Management API endpoints
│   ├── routes.py         # API routes
│   └── schemas.py        # Pydantic models
├── auth/                  # Authentication
│   ├── oauth_flow.py     # OAuth 2.1 flow
│   ├── token_middleware.py # Session token validation
│   ├── service_decorator.py # Google service injection
│   ├── scopes.py         # OAuth scope definitions
│   └── encryption.py     # Token encryption
├── core/                  # Core utilities
│   ├── mcp_server.py     # MCP server instance
│   ├── server.py         # Server creation
│   └── utils.py          # Shared utilities
├── db/                    # Database
│   ├── models.py         # SQLAlchemy models
│   └── database.py       # DB configuration
├── tools/                 # MCP tools (by service)
│   ├── gmail/
│   ├── gdrive/
│   ├── gcalendar/
│   ├── gdocs/
│   ├── gsheets/
│   ├── gslides/
│   ├── gchat/
│   ├── gforms/
│   ├── gtasks/
│   └── gsearch/
├── app.py                 # FastAPI app creation
├── main.py                # Entry point
└── pyproject.toml         # Dependencies
```

### Adding New Tools

1. Create tool file in appropriate `tools/` subdirectory
2. Use `@server.tool()` and `@require_google_service()` decorators
3. Tool will be automatically discovered and loaded

Example:

```python
from core.server import server
from auth.service_decorator import require_google_service
from auth.scopes import GMAIL_READONLY_SCOPE

@server.tool()
@require_google_service("gmail", "gmail_read")
async def my_gmail_tool(
    service,  # Auto-injected
    user_google_email: str,  # Auto-injected
    query: str  # User parameter
) -> str:
    """Tool description for LLM"""
    # service is authenticated Gmail API client
    result = service.users().messages().list(
        userId="me",
        q=query
    ).execute()
    return f"Found {len(result.get('messages', []))} messages"
```

### Testing

```bash
# Test OAuth flow
curl -X POST http://localhost:8000/management/authorize \
  -H "Content-Type: application/json" \
  -d '{"tenant_id": "test-tenant"}'

# Visit returned URL, authorize, get identity_id from callback

# Create session
curl -X POST http://localhost:8000/management/sessions \
  -H "Content-Type: application/json" \
  -d '{"identity_id": "your-identity-id", "expires_in_days": 30}'

# Test MCP endpoint
curl -X POST "http://localhost:8000/mcp?token=your-session-token" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

## Security

### OAuth 2.1
- Modern OAuth flow with PKCE support
- Offline access for refresh tokens
- Incremental authorization support

### Token Encryption
- Access and refresh tokens encrypted with Fernet (AES-128)
- Encryption key must be kept secure (use secrets manager in production)

### Multi-Tenant Isolation
- Each tenant has isolated identities and sessions
- Session tokens scoped to specific identity
- No cross-tenant data access

### Session Management
- Long-lived session tokens (configurable expiration)
- Revocable at any time
- Automatic cleanup of expired sessions

## Production Deployment

### Environment Variables

```bash
# Required
GOOGLE_OAUTH_CLIENT_ID=...
GOOGLE_OAUTH_CLIENT_SECRET=...
WORKSPACE_EXTERNAL_URL=https://your-domain.com
ENCRYPTION_KEY=...

# Optional
DATABASE_URL=sqlite:///workspace.db  # Or PostgreSQL
LOG_LEVEL=INFO
```

### Recommendations

1. **Use PostgreSQL** instead of SQLite for production
2. **Enable HTTPS** (required for OAuth callbacks)
3. **Use secrets manager** for ENCRYPTION_KEY
4. **Set up monitoring** and logging
5. **Configure rate limiting** on reverse proxy
6. **Regular token rotation** policy
7. **Backup database** regularly

### Docker (Optional)

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY . .

RUN pip install uv && uv sync

EXPOSE 8000

CMD ["uv", "run", "python", "main.py", "--port", "8000"]
```

## Troubleshooting

### OAuth Errors

**Error**: "redirect_uri_mismatch"
- Ensure `WORKSPACE_EXTERNAL_URL` matches OAuth app settings in Google Cloud Console

**Error**: "insufficientPermissions"
- User needs to re-authorize with updated scopes
- Delete old identity and create new authorization flow

### MCP Connection Issues

**Error**: 307 Redirect
- Already fixed in current version
- Ensure using latest code

**Error**: 403 Unauthorized
- Check session token is valid and not expired
- Verify token is included in URL: `?token=SESSION_TOKEN`

### Database Issues

**Error**: "no such table"
- Database will be created automatically on first run
- Check file permissions on `workspace.db`

## License

[Your License Here]

## Contributing

[Contributing Guidelines]

## Support

For issues and questions, please open an issue on GitHub.
