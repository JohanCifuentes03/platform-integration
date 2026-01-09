# Multi-Tenant Google Workspace MCP Server

This version of the Google Workspace MCP Server is enhanced to support multi-tenancy, enabling a single server instance to manage authentication and sessions for multiple users across different tenants.

## key Features

- **Multi-Tenant Architecture**: Isolates user credentials by `tenant_id`.
- **Session Management**: Custom session tokens for secure client-server communication.
- **Credential Injection**: Middleware automatically injects Google OAuth credentials into requests based on session tokens.
- **Management API**: endpoints to create identities and generate session tokens.

## Authentication Flow

1.  **Authorize**: Admin calls `/management/authorize` to generate an OAuth URL.
2.  **Callback**: Google callbacks to `/management/callback` with code, exchanging it for tokens.
3.  **Store**: Credentials (access/refresh tokens) are encrypted and stored in `mcp.db`.
4.  **Session**: Admin calls `/management/sessions` to create a session token for a user.
5.  **Use**: Client uses the session token in the `?token=` query parameter when connecting to the MCP SDK.

## API Endpoints

### Management API (Port 8000 default)

- `POST /management/authorize`: Start OAuth flow.
- `GET /management/callback`: OAuth callback handler.
- `GET /management/identities?tenant_id=...`: List identities for a tenant.
- `POST /management/sessions`: Create a session token.
  ```json
  {
    "identity_id": "uuid",
    "expires_in_days": 30
  }
  ```
- `GET /management/sessions`: List active sessions.
- `DELETE /management/sessions/{token}`: Revoke a session.

## Usage with MCP Client

When connecting to this server via an MCP client (like Cursor or Claude Desktop):

1.  Obtain a session token via the Management API.
2.  Append the token to the SSE URL:
    `http://localhost:8000/sse?token=YOUR_SESSION_TOKEN`
    (Note: FastMCP might require the token in the initial `connect` query params if using SSE, or via custom headers if supported by the client).
    
    *Current Implementation expects `?token=` on the `/mcp` endpoint for tool calls.*

## Database

The server uses a SQLite database `mcp.db` by default.
- `identities`: Stores user email, tenant ID, and encrypted OAuth tokens.
- `session_tokens`: Stores active session tokens linked to identities.

## Development

- **Tools Directory**: All tool modules are located in `tools/`.
- **Auth**: Logic in `auth/`.
- **API**: Management routes in `api/`.
