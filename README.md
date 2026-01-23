# Google Workspace MCP Server

Multi-tenant Google Workspace MCP Server with OAuth 2.1 authentication, built on a modular monolith architecture.

## 🏗️ Architecture

**Modular Monolith** - Single deployable application with clear module boundaries designed for scalability and maintainability.

```text
src/workspace_platform/
├── modules/
│   ├── identity/          # OAuth 2.1, Tenants, Accounts, Integrations
│   ├── management/        # Health checks, Metrics
│   └── mcp/               # FastMCP Server & Google Workspace Tools
├── shared/                # Database, Middleware, Utilities
└── config/                # App Configuration
```

### Key Modules Details

1.  **Identity Module**:
    *   **Responsibility**: Manages the entire OAuth lifecycle, multi-tenancy, and access credentials.
    *   **Services**:
        *   `TenantService`: Manages logical grouping of accounts.
        *   `AccountService`: Manages Google Accounts connected to tenants.
        *   `IntegrationService`: Manages specific MCP tool integrations (service connections).
        *   `OAuthAdapter`: Infrastructure adapter for Google OAuth interactions.

2.  **MCP Module**:
    *   **Responsibility**: Exposes the Model Context Protocol (MCP) server and tools.
    *   **Architecture**: "Lite" modular design.
        *   **Tool Registry**: Centralized tool registration with `@register_tool`.
        *   **Modular Tools**: Large toolsets (like Google Drive) are split into focused modules (`search.py`, `files.py`, `permissions.py`).
        *   **Middleware**: `ToolFilterMiddleware` ensures users only see tools they are authorized for based on their `mcp_token`.

3.  **Management Module**:
    *   **Responsibility**: System observability.
    *   **Endpoints**: `/health`, `/info`.

## ✨ Features

- ✅ **87 MCP Tools** - Complete suite: Gmail, Drive, Calendar, Docs, Sheets, Chat, Forms, Slides, Tasks, Search.
- ✅ **OAuth 2.1** - Secure authentication flow with PKCE and state validation.
- ✅ **Granular Security** - Integrations are isolated. An implementation plan only has access to the specific tools authorize (e.g., "Read-only Gmail").
- ✅ **Token Management** - Automatic token refresh (Access/Refresh tokens) via Google Client Libraries.
- ✅ **Multi-tenant** - Designed to serve multiple users and organizations from a single instance.
- ✅ **Production Ready** - PostgreSQL database, Alembic migrations, Structured Logging, Dockerized.

## 🐳 Quick Start (Docker)

### 1. Setup Environment
Copy the template and fill in your values.

```bash
cp .env.template .env
```

### 2. Configure Required Variables (`.env`)

| Variable | Description | Example |
|----------|-------------|---------|
| `GOOGLE_OAUTH_CLIENT_ID` | Your Google Cloud Console Client ID. | `123...apps.googleusercontent.com` |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Your Google Cloud Console Client Secret. | `GOCSPX-...` |
| `WORKSPACE_EXTERNAL_URL` | Public URL where this server is accessible (for callbacks). | `https://api.yourdomain.com` |
| `DATABASE_URL` | PostgreSQL connection string. | `postgresql://user:pass@db:5432/db` |
| `ENCRYPTION_KEY` | 32-byte Fermi key for encrypting tokens in DB. | Run python snippet below to generate. |
| `LOG_LEVEL` | Logging verbosity. | `INFO` |

**Generate Encryption Key:**
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 3. Run with Docker Compose

```bash
# Build and start in background
docker compose up --build -d

# View logs
docker compose logs -f
```

### 4. Verify Installation

```bash
curl http://localhost:8000/management/health
# Output: {"status":"healthy", ...}
```

## 📡 API Endpoints

### Identity API

| Resource | Method | Endpoint | Description |
|----------|--------|----------|-------------|
| **OAuth** | POST | `/identity/authorize` | Initiate OAuth flow. Returns `authorization_url`. |
| | GET | `/identity/callback` | Handle Google callback. |
| **Tenants** | GET | `/identity/tenants` | List all tenants. |
| | DELETE | `/identity/tenants/{id}` | Delete tenant and all data. |
| **Accounts** | GET | `/identity/accounts` | List accounts (filter by `?tenant_id`). |
| | DELETE | `/identity/accounts/{id}` | Delete account. |
| **Integrations**| GET | `/identity/integrations` | List integrations (filter by `?tenant_id`). |
| | GET | `/identity/integrations/{id}` | Get details + `mcp_url`. |
| | DELETE | `/identity/integrations/{id}` | Delete integration by ID. |
| | DELETE | `/identity/integrations/by-token/{token}` | **NEW**: Delete integration by MCP token. |

### Tools Discovery

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/tools/services` | List all available tool categories/services. |
| GET | `/tools/services/{service}` | Get list of tools for a specific service. |

### MCP Server Endpoint

The core endpoint for MCP clients (Cursor, Claude Desktop, etc.).

`ws://localhost:8000/mcp?token={YOUR_MCP_TOKEN}` (if using WebSockets)
or SSE endpoint depending on configuration (Default is SSE at moment).

**Note**: The server uses `FastMCP`.

## 🛠️ Development

### Project Structure
```text
├── alembic/                    # Database migrations
├── docker-compose.yml          # Container orchestration
├── main.py                     # Entry point
├── src/
│   └── workspace_platform/
│       ├── modules/
│       │   ├── identity/       # [Domain] Auth & Users
│       │   │   ├── api/        # Endpoints (v1)
│       │   │   ├── domain/     # Services & Logic
│       │   │   └── infrastructure/ # DB Repositories
│       │   ├── mcp/            # [Domain] MCP Server
│       │   │   ├── api/        # Server Initialization
│       │   │   ├── domain/     # Registry & Decorators
│       │   │   └── infrastructure/
│       │   │       └── tools/  # Tool implementations (gdrive, gmail, etc.)
│       └── shared/             # [Shared] DB, Utils, Middleware
```

### Running Locally (Without Docker)

1.  **Install dependencies**:
    ```bash
    uv sync
    source .venv/bin/activate
    ```

2.  **Start Database**:
    ```bash
    docker compose up postgres -d
    ```

3.  **Run Migrations**:
    ```bash
    alembic upgrade head
    ```

4.  **Start Server**:
    ```bash
    fastapi dev main.py
    ```

---
**Built with ❤️ for advanced agentic coding.**
