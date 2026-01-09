# Google Workspace MCP Server - Modular Monolith

Multi-tenant Google Workspace MCP Server with OAuth 2.1 authentication, built on a modular monolith architecture.

## 🏗️ Architecture

**Modular Monolith** - Single deployable application with clear module boundaries:

```
src/workspace_platform/
├── modules/
│   ├── identity/          # OAuth 2.1 authentication & user management
│   ├── management/         # Tenant & session management APIs
│   └── mcp/               # MCP server & Google Workspace tools
├── shared/                # Cross-cutting concerns (DB, middleware, etc.)
└── config/                # Application configuration
```

### Key Modules

- **Identity**: OAuth 2.1 flow, credential storage, token management
- **Management**: Tenant CRUD, session creation, health checks  
- **MCP**: 87 Google Workspace tools across 10 services

## ✨ Features

- ✅ **87 MCP Tools** - Gmail, Drive, Calendar, Docs, Sheets, Chat, Forms, Slides, Tasks, Search
- ✅ **OAuth 2.1** - Secure Google authentication with PKCE
- ✅ **Multi-tenant** - Isolated credentials per user
- ✅ **Session-based** - Secure token-based access to MCP endpoints
- ✅ **FastAPI + FastMCP** - Modern async Python stack
- ✅ **SQLite Database** - Encrypted credential storage

## 🐳 Docker Deployment (Production)

### Quick Start with Docker Compose

1. **Setup environment**:
```bash
cp .env.docker .env
# Edit .env with your credentials
```

2. **Generate encryption key**:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

3. **Start services**:
```bash
docker-compose up -d
```

4. **Check health**:
```bash
curl http://localhost:8000/health
```

### Docker Services

- **PostgreSQL**: Port 5432 (internal), database: `workspace_mcp`
- **MCP Server**: Port 8000, auto-restart enabled

### Management

```bash
# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild after changes
docker-compose up -d --build

# Access database
docker-compose exec postgres psql -U workspace_user -d workspace_mcp
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Google Cloud Project with OAuth credentials
- `uv` package manager

### Setup

1. **Clone and install dependencies**:
```bash
git clone <repo>
cd platform-integration
uv sync
```

2. **Configure environment** (`.env`):
```bash
# Google OAuth
GOOGLE_OAUTH_CLIENT_ID=your_client_id
GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret

# Server
WORKSPACE_EXTERNAL_URL=https://your-domain.com
DATABASE_URL=sqlite:///workspace.db
ENCRYPTION_KEY=your_32_char_encryption_key
```

3. **Run the server**:
```bash
uv run python main.py
```

Server runs on `http://localhost:8000`

## 📡 API Endpoints

### Management API

- `POST /management/tenants` - Create tenant
- `GET /management/tenants/{tenant_id}` - Get tenant info  
- `POST /identity/authorize` - Start OAuth flow
- `POST /identity/sessions` - Create MCP session
- `GET /health` - Health check

### MCP Endpoint

- `GET/POST /mcp` - MCP protocol endpoint (requires session token)

## 🔐 Authentication Flow

1. **Create Tenant**: `POST /management/tenants`
2. **Authorize**: `POST /identity/authorize` → Returns Google OAuth URL
3. **Callback**: User authorizes, system stores credentials
4. **Create Session**: `POST /identity/sessions` → Returns MCP URL with token
5. **Connect MCP Client**: Use MCP URL to connect Claude Desktop, etc.

## 🛠️ Development

### Project Structure

```
├── main.py                     # Application entry point
├── src/workspace_platform/
│   ├── modules/
│   │   ├── identity/
│   │   │   ├── api/           # FastAPI routes
│   │   │   ├── domain/        # Business logic
│   │   │   └── infrastructure/ # Data access
│   │   ├── management/        # Same structure
│   │   └── mcp/
│   │       ├── api/           # MCP server setup
│   │       ├── domain/        # Decorators, utils, scopes
│   │       └── infrastructure/
│   │           └── tools/     # 87 Google Workspace tools
│   └── shared/
│       ├── database/          # SQLAlchemy models & session
│       ├── middleware/        # Custom middleware
│       └── services/          # Shared services (encryption, logging)
└── tests/                     # (To be added)
```

### Key Files

- `main.py` - FastAPI app with lifespan management
- `src/workspace_platform/modules/mcp/api/server.py` - FastMCP server instance
- `src/workspace_platform/shared/database/models.py` - DB models (Tenant, Session)
- `src/workspace_platform/modules/identity/domain/services/oauth_service.py` - OAuth logic

### Adding New Tools

1. Create tool file in `src/workspace_platform/modules/mcp/infrastructure/tools/<service>/`
2. Use `@server.tool()` decorator from `workspace_platform.modules.mcp.api import server`
3. Import in module's `__init__.py`
4. Tool auto-registers on server startup

### Database

SQLite with encrypted credentials (Fernet):
- `workspace.db` - Main database
- Migrations: (To be added - use Alembic)

## 📝 Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_OAUTH_CLIENT_ID` | Yes | Google OAuth Client ID |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Yes | Google OAuth Client Secret |
| `WORKSPACE_EXTERNAL_URL` | Yes | Public URL for OAuth callbacks |
| `DATABASE_URL` | No | Database URL (default: `sqlite:///workspace.db`) |
| `ENCRYPTION_KEY` | Yes | 32-character key for encrypting credentials |

## 🧪 Testing

Run E2E tests:
```bash
# Start server
uv run python main.py

# In another terminal
curl http://localhost:8000/health
# Should return: {"status":"healthy"}

# Test OAuth flow (see API documentation)
```

## 🐳 Deployment

### Docker (Recommended)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install uv && uv sync
CMD ["uv", "run", "python", "main.py"]
```

### Environment Setup

1. Set all required environment variables
2. Ensure `WORKSPACE_EXTERNAL_URL` matches your public domain
3. Configure Google OAuth redirect URI: `{WORKSPACE_EXTERNAL_URL}/identity/callback`

## 📊 Tool Coverage

| Service | Tools | Status |
|---------|-------|--------|
| Gmail | 12 tools | ✅ |
| Drive | 14 tools | ✅ |
| Calendar | 5 tools | ✅ |
| Docs | 17 tools | ✅ |
| Sheets | 10 tools | ✅ |
| Chat | 4 tools | ✅ |
| Forms | 5 tools | ✅ |
| Slides | 10 tools | ✅ |
| Tasks | 7 tools | ✅ |
| Search | 3 tools | ✅ |
| **Total** | **87 tools** | ✅ |

## 🔄 Migration from Old Code

This is a complete refactor from the original codebase:
- ❌ Old: Monolithic structure with `auth/`, `core/`, `tools/`
- ✅ New: Modular monolith with domain-driven design
- ✅ All 87 tools migrated and working
- ✅ OAuth 2.1 (upgraded from 2.0)
- ✅ Modern async patterns throughout

## 📚 Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [FastMCP Documentation](https://gofastmcp.com/)
- [Google OAuth 2.1](https://developers.google.com/identity/protocols/oauth2)
- [Model Context Protocol](https://modelcontextprotocol.io/)

## 🤝 Contributing

(To be added)

## 📄 License

(To be specified)
