# Integrations Platform - Multi-Tenant Google Workspace MCP Roadmap

This document outlines the technical roadmap for transforming the Google Workspace MCP server into a secure, multi-tenant "Integrations Platform".

## 🎯 Objective
Create a scalable, secure, multi-tenant backend that allows AI agents (like Hibot) to interact with Google Workspace services on behalf of multiple users, maintaining strict data isolation.

## 🏗️ Architecture

### 1. Multi-Tenant Authentication
- **Session Tokens**: Use stateless, unique `session_token` (UUID) for MCP client authentication.
- **Identity Management**: 
  - `Identity` model: Links `tenant_id` + `user_email` to credentials.
  - `SessionToken` model: Maps UUID tokens to Identities with expiration.
- **Encryption**: Fernet encryption for storing OAuth `access_token` and `refresh_token` at rest.

### 2. Middleware Layer
- **MCPTokenMiddleware**: 
  - Intercepts requests to `/mcp`.
  - Validates `?token=...` query parameter.
  - Decrypts credentials from DB.
  - Injects `credentials`, `user_email`, and `tenant_id` into `request.state`.
  - Injects a dummy `Authorization` header to satisfy FastMCP's requirements.
- **AuthInfoMiddleware**: Updated to prioritize injected credentials over standard FastMCP auth.

### 3. Database Schema (SQLAlchemy)
- **Tables**:
  - `identities`: `id (PK)`, `tenant_id`, `user_email`, `access_token` (enc), `refresh_token` (enc), `scopes`, `created_at`.
  - `session_tokens`: `token (PK)`, `identity_id (FK)`, `created_at`, `expires_at`, `is_active`.
- **Constraints**: Composite unique key on `(tenant_id, user_email)`.

### 4. Management API
A FastAPI router mounted at `/management` to handle administrative tasks:
- `POST /authorize`: Initiate OAuth flow for a specific tenant/user.
- `GET /callback`: Handle Google OAuth callback, exchange codes, and store encrypted credentials.
- `POST /sessions`: Generate a new session token for a stored identity.
- `GET /identities`: List identities per tenant.

## 🛠️ Implementation Plan

### Phase 1: Foundation & Restoration
- [ ] **Dependencies**: Ensure `sqlalchemy`, `passlib[bcrypt]`, `cryptography` are installed.
- [ ] **Database Setup**: Re-implement `db/database.py` and `db/models.py`.
- [ ] **Encryption**: Re-implement `auth/encryption.py` for credential security.
- [ ] **Credential Store**: Re-implement `auth/sql_credential_store.py` to interface between OAuth flow and DB.

### Phase 2: Authentication Core
- [ ] **Token Validation**: Re-implement `auth/token_validator.py`.
- [ ] **Middleware**: 
  - Re-create `auth/mcp_token_middleware.py`.
  - Update `auth/auth_info_middleware.py` to check for injected credentials.
  - Update `auth/service_decorator.py` to use injected credentials.
  - Modify `core/server.py` to disable default strict auth and mount middleware.

### Phase 3: API & Server Integration
- [ ] **Management API**: Create `api/schemas.py` and `api/routes.py`.
- [ ] **Server Config**: Update `core/server.py` to include the `Management API` router.
- [ ] **Main Entry**: Update `main.py` to initialize DB and clean up startup logic.

### Phase 4: Refactoring & Quality
- [ ] **Tool Imports**: Fix relative imports in `gdrive/`, `gdocs/`, `gsheets/` to ensure they work when imported from root.
- [ ] **Testing**: Restore and expand `test_mcp_middleware.py`.
- [ ] **Documentation**: Maintain `README_MULTITENANT.md` as the source of truth for usage.

## 📝 Usage Workflow

1.  **Onboard User**: Call `/management/authorize` -> User logs in with Google -> Credentials stored.
2.  **Create Session**: Call `/management/sessions` -> Receive `session_token`.
3.  **Connect Agent**: Agent connects to MCP server with `.../mcp?token=<session_token>`.
4.  **Operate**: Agent performs actions (e.g., "Read email") -> Middleware authenticates -> Action executed as User.
