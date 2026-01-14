# Google Workspace MCP Server

Multi-tenant Google Workspace MCP Server with OAuth 2.1 authentication, built on a modular monolith architecture.

## 🏗️ Architecture

**Modular Monolith** - Single deployable application with clear module boundaries:

```
src/workspace_platform/
├── modules/
│   ├── identity/          # OAuth 2.1 authentication & user management
│   ├── management/        # Health checks & system info
│   └── mcp/               # MCP server & Google Workspace tools
├── shared/                # Cross-cutting concerns (DB, middleware, etc.)
└── config/                # Application configuration
```

### Key Modules

- **Identity**: OAuth 2.1 flow, integration management, tool access control
- **Management**: Health checks, metrics, system info
- **MCP**: 87 Google Workspace tools across 10 services

## ✨ Features

- ✅ **87 MCP Tools** - Gmail, Drive, Calendar, Docs, Sheets, Chat, Forms, Slides, Tasks, Search
- ✅ **OAuth 2.1** - Secure Google authentication with PKCE
- ✅ **Multi-tenant** - Isolated credentials per user/integration
- ✅ **Tool Filtering** - Per-integration tool access control
- ✅ **PostgreSQL** - Production-ready database with Alembic migrations
- ✅ **365-day Sessions** - Long-lived integrations

## 🐳 Quick Start (Docker)

### 1. Setup environment
```bash
cp .env.template .env
# Edit .env with your credentials
```

### 2. Configure required variables
```bash
# Google OAuth (required)
GOOGLE_OAUTH_CLIENT_ID=your_client_id
GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret
WORKSPACE_EXTERNAL_URL=https://your-domain.com

# Database (required)
DATABASE_URL=postgresql://user:pass@db:5432/workspace_mcp

# Encryption (required)
ENCRYPTION_KEY=your_32_char_encryption_key
```

### 3. Start services
```bash
docker compose up -d
```

### 4. Check health
```bash
curl http://localhost:8000/management/health
```

## 📡 API Endpoints

### Identity API - OAuth

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/identity/authorize` | POST | Start OAuth flow with service/tools |
| `/identity/callback` | GET | OAuth callback (automatic) |

### Identity API - Tenants

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/identity/tenants` | GET | List all tenants |
| `/identity/tenants/{id}` | GET | Get tenant details |
| `/identity/tenants/{id}` | DELETE | Delete tenant (cascade) |

### Identity API - Accounts

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/identity/accounts?tenant_id=` | GET | List accounts for tenant |
| `/identity/accounts/{id}` | GET | Get account details |
| `/identity/accounts/{id}` | DELETE | Delete account (cascade) |

### Identity API - Integrations

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/identity/integrations?tenant_id=` | GET | List integrations for tenant |
| `/identity/integrations/{id}` | GET | Get integration details + mcp_url |
| `/identity/integrations/{id}` | DELETE | Delete/revoke integration |

### Tools Discovery API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/tools/services` | GET | List all available services |
| `/tools/services/{service}` | GET | Get tools for a service |

### MCP Endpoint

| Endpoint | Description |
|----------|-------------|
| `/mcp?token={mcp_token}` | MCP protocol endpoint |

## 🔐 Authentication Flow

```
1. POST /identity/authorize
   └─→ { service: "gmail", tools: ["search_gmail_messages", "send_gmail_message"] }
   └─→ Returns: authorization_url

2. User authorizes in browser
   └─→ Callback creates Integration automatically

3. GET /identity/integrations
   └─→ Returns: mcp_token, tools, expiration

4. Connect MCP client to /mcp?token={mcp_token}
   └─→ Only authorized tools are visible
```

## 📊 Tool Coverage

| Service | Tools | Status |
|---------|-------|--------|
| Gmail | 12 | ✅ |
| Drive | 14 | ✅ |
| Calendar | 5 | ✅ |
| Docs | 17 | ✅ |
| Sheets | 10 | ✅ |
| Chat | 4 | ✅ |
| Forms | 5 | ✅ |
| Slides | 10 | ✅ |
| Tasks | 7 | ✅ |
| Search | 3 | ✅ |
| **Total** | **87** | ✅ |

## 🛠️ Development

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Google Cloud Project with OAuth credentials

### Local Setup

```bash
# Install dependencies
uv sync

# Run with hot reload
docker compose up
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

### Project Structure

```
├── main.py                     # Application entry point
├── alembic/                    # Database migrations
├── docker-compose.yml          # Docker services
└── src/workspace_platform/
    ├── modules/
    │   ├── identity/
    │   │   ├── api/v1/        # Routes, schemas
    │   │   ├── domain/        # Entities, services
    │   │   └── infrastructure/ # Repositories, models
    │   ├── management/
    │   └── mcp/
    │       ├── domain/        # Decorators, registry, scopes
    │       ├── gateway/       # Identity gateway for MCP
    │       └── infrastructure/
    │           └── tools/     # 87 Google Workspace tools
    └── shared/
        ├── database/          # SQLAlchemy base & session
        ├── middleware/        # Session token & tool filter
        └── services/          # Encryption, logging
```

## 📝 Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection URL |
| `GOOGLE_OAUTH_CLIENT_ID` | Yes | Google OAuth Client ID |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Yes | Google OAuth Client Secret |
| `WORKSPACE_EXTERNAL_URL` | Yes | Public URL for OAuth callbacks |
| `ENCRYPTION_KEY` | Yes | 32-character key for encrypting tokens |

## 📚 Resources

- [FastMCP Documentation](https://gofastmcp.com/)
- [Google OAuth 2.1](https://developers.google.com/identity/protocols/oauth2)
- [Model Context Protocol](https://modelcontextprotocol.io/)

## 📄 License

MIT License
