# Multi-Tenant Google Workspace MCP Server - Roadmap & Architecture

## 📋 Resumen del Proyecto

**Objetivo:** Servidor MCP (Model Context Protocol) multi-tenant para Google Workspace que permite a múltiples organizaciones (tenants) usar sus propias credenciales de Google OAuth de forma aislada.

**Stack Tecnológico:**
- **FastMCP**: Framework para exponer herramientas MCP (Google Drive, Gmail, Calendar, etc.)
- **FastAPI**: NO SE USA ACTUALMENTE - Management API está implementada con `server.custom_route()`
- **SQLite**: Base de datos para identidades y tokens de sesión
- **Transport**: `streamable-http` (MCP sobre HTTP)

---

## 🏗️ Arquitectura Actual

### Componentes Principales

```
┌─────────────────────────────────────────────────────────────┐
│                    Cliente MCP (AI Agent)                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP Request
                              │ GET /mcp?token=SESSION_TOKEN
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                      FastMCP Server                          │
│  (core/server.py)                                            │
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Middleware Stack (ejecuta en orden):              │    │
│  │  1. MCPSessionMiddleware                           │    │
│  │  2. MCPTokenMiddleware ← VALIDA SESSION_TOKEN      │    │
│  │  3. AuthInfoMiddleware                             │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │  MCP Tools (Google Workspace):                     │    │
│  │  - tools/gmail/                                     │    │
│  │  - tools/gdrive/                                    │    │
│  │  - tools/gcalendar/                                 │    │
│  │  - tools/gsheets/                                   │    │
│  │  - ... etc                                          │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │  Management API (Custom Routes):                   │    │
│  │  - POST /management/authorize                      │    │
│  │  - GET  /management/callback                       │    │
│  │  - GET  /management/identities                     │    │
│  │  - POST /management/sessions                       │    │
│  │  - GET  /management/sessions                       │    │
│  │  - DELETE /management/sessions/{token}             │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                    Base de Datos (SQLite)                    │
│  - identities: (tenant_id, user_email, credentials)         │
│  - session_tokens: (token, identity_id, expiry)             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Flujo de Autenticación Multi-Tenant

### 1. Registro de Tenant (OAuth)

```bash
# Paso 1: Iniciar OAuth para un tenant
POST /management/authorize
{
  "tenant_id": "empresa-a"
}

# Respuesta:
{
  "authorization_url": "https://accounts.google.com/o/oauth2/auth?..."
}

# Paso 2: Usuario abre la URL en navegador y autoriza

# Paso 3: Google redirige a callback
GET /management/callback?code=XXX&state=empresa-a

# Backend:
# - Intercambia code por tokens (access_token, refresh_token)
# - Extrae email del token (usando userinfo API)
# - Crea record en tabla `identities`:
#   - tenant_id: "empresa-a"
#   - user_email: "admin@empresa-a.com"
#   - access_token: ENCRYPTED
#   - refresh_token: ENCRYPTED
```

### 2. Creación de Session Token

```bash
# Listar identidades del tenant
GET /management/identities?tenant_id=empresa-a

# Respuesta:
[
  {
    "id": "uuid-1234",
    "tenant_id": "empresa-a",
    "user_email": "admin@empresa-a.com",
    "created_at": "2025-12-30T..."
  }
]

# Crear session token
POST /management/sessions
{
  "identity_id": "uuid-1234",
  "expires_in_days": 30
}

# Respuesta:
{
  "token": "session-token-5678",
  "identity_id": "uuid-1234",
  "mcp_url": "https://example.com/mcp?token=session-token-5678",  # ← URL para el cliente MCP
  "expires_at": "2026-01-29T...",
  "is_active": true
}
```

### 3. Uso del MCP por Cliente AI

```bash
# El cliente AI se conecta a:
GET /mcp?token=session-token-5678

# Middleware MCPTokenMiddleware:
# 1. Extrae token de query param
# 2. Busca en tabla session_tokens
# 3. Verifica que is_active=true y no expiró
# 4. Carga identity asociada
# 5. Desencripta credentials (access_token, refresh_token)
# 6. Inyecta en request.state.mcp_injected_credentials
#
# AuthInfoMiddleware:
# - Detecta credentials inyectadas
# - Las usa en lugar de OAuth nativo de FastMCP
#
# Tools (Gmail, Drive, etc):
# - service_decorator detecta credentials en request.state
# - Crea clientes de Google API con esas credentials
# - Usuario actúa como admin@empresa-a.com
```

---

## 📂 Estructura de Archivos Clave

```
platform-integration/
├── main.py                          # Entry point, llama server.run()
├── core/
│   └── server.py                    # Define FastMCP server + custom routes
├── api/
│   ├── routes.py                    # Lógica de Management API
│   └── schemas.py                   # Pydantic models
├── auth/
│   ├── mcp_token_middleware.py      # Valida session tokens
│   ├── auth_info_middleware.py      # Inyecta auth en FastMCP context
│   ├── service_decorator.py         # Usa credentials inyectadas
│   ├── encryption.py                # Fernet encryption para tokens
│   └── sql_credential_store.py      # Persist credentials in DB
├── db/
│   ├── database.py                  # SQLAlchemy setup
│   └── models.py                    # Identity, SessionToken models
├── tools/                           # MCP Tools (movidos aquí)
│   ├── gmail/
│   ├── gdrive/
│   ├── gcalendar/
│   └── ...
└── mcp.db                           # SQLite database
```

---

## ⚠️ PROBLEMAS ACTUALES

### Problema #1: ¿FastAPI o FastMCP?

**Estado:** CONFUSIÓN ARQUITECTÓNICA

**Intentos Previos:**
1. ✗ Montar FastAPI app con MCP como sub-app → Los middlewares no se ejecutaban
2. ✗ Crear FastAPI app y montar MCP en `/mcp` → Rutas MCP daban 404
3. ✗ Usar `streamable_http_app()` override → El método no existe en esta versión de FastMCP
4. ✓ **ACTUAL:** Usar `server.custom_route()` para añadir Management API

**Problema Actual:**
- Management API funciona: ✅
- Session tokens se crean: ✅
- **MCP endpoint NO responde:** ❌

**Error:**
```bash
curl http://localhost:8000/mcp?token=XXX
# Devuelve: 404 Not Found
```

**Causa Probable:**
El servidor FastMCP con `transport=streamable-http` debería exponer automáticamente rutas como:
- `/sse` o `/mcp` (para conexión MCP)

Pero estas rutas NO están disponibles.

### Problema #2: URL Incorrecta del MCP

**En `api/routes.py` línea 178:**
```python
mcp_url = f"{base_url}/sse?token={token_str}"
```

**Problema:** No sabemos cuál es la URL correcta. Opciones:
- `/mcp?token=XXX`
- `/sse?token=XXX`  
- `/mcp/message`
- Otra ruta que FastMCP expone

**Necesitamos:** Verificar qué rutas expone FastMCP cuando se usa `server.run(transport="streamable-http")`.

---

## 🎯 SOLUCIÓN PROPUESTA

### Opción A: Investigar Rutas FastMCP (RECOMENDADA)

1. **Verificar rutas disponibles:**
   ```bash
   # Iniciar servidor
   uv run python main.py --transport streamable-http
   
   # En otra terminal, probar:
   curl -v http://localhost:8000/
   curl -v http://localhost:8000/mcp
   curl -v http://localhost:8000/sse
   curl -v http://localhost:8000/message
   ```

2. **Leer documentación FastMCP:**
   - ¿Cómo se conecta un cliente MCP al servidor en modo `streamable-http`?
   - ¿Qué URL base usa?
   - ¿El token se pasa en query param, header, o body?

3. **Ajustar `api/routes.py`:**
   Corregir la generación de `mcp_url` con la ruta correcta.

4. **Verificar middleware:**
   Confirmar que `MCPTokenMiddleware` se ejecuta en las rutas MCP.

### Opción B: Volver a FastAPI + uvicorn (SI OPCIÓN A FALLA)

Si FastMCP no permite customización suficiente:

1. **Crear app FastAPI principal**
2. **Llamar a `server.http_app()`** para obtener ASGI app de MCP
3. **Montar MCP app:** `app.mount("/mcp", mcp_app)`
4. **Agregar Management API:** `app.include_router(management_router, prefix="/management")`
5. **Agregar middleware a app principal**
6. **Usar `uvicorn.run(app)` en lugar de `server.run()`**

**Ventaja:** Control total sobre routing y middleware.
**Desventaja:** Más complejo, requiere entender lifecycle de FastMCP.

---

## 📝 Archivos Críticos a Revisar

### 1. `core/server.py` (líneas 40-150)
**Estado:** Define servidor FastMCP + custom routes para Management API.

**Problemas:**
- Las rutas `/management/*` funcionan ✅
- Las rutas MCP (`/mcp?token=XXX`) NO funcionan ❌

**Revisar:**
- ¿Los middlewares se registran correctamente?
- ¿FastMCP expone rutas MCP automáticamente?

### 2. `auth/mcp_token_middleware.py`
**Estado:** Middleware que valida session tokens.

**Flujo:**
```python
async def dispatch(request, call_next):
    # Si la ruta NO es /mcp, skip
    if not request.url.path.startswith("/mcp"):
        return await call_next(request)
    
    # Extraer token de query param
    token = request.query_params.get("token")
    
    # Validar token en DB
    session_token = validate_session_token(token)
    
    # Cargar credentials
    credentials = decrypt_credentials(session_token.identity)
    
    # Inyectar en request.state
    request.state.mcp_injected_credentials = credentials
    request.state.mcp_injected_identity = session_token.identity
    
    return await call_next(request)
```

**Problema Potencial:**
Si la ruta MCP real NO es `/mcp`, este middleware no se ejecuta.

### 3. `auth/auth_info_middleware.py`
**Estado:** Middleware de FastMCP que detecta credentials inyectadas.

**Revisar:**
```python
async def _process_request_for_auth(self, request):
    # Prioridad 1: Credentials inyectadas por MCPTokenMiddleware
    if hasattr(request.state, "mcp_injected_credentials"):
        return request.state.mcp_injected_credentials
    
    # Prioridad 2: OAuth nativo de FastMCP (disabled)
    # ...
```

### 4. `auth/service_decorator.py`
**Estado:** Decorator que usa credentials para crear clientes de Google API.

**Revisar:**
```python
def get_authenticated_google_service_oauth21(...):
    # Check for injected credentials first
    if hasattr(request.state, "mcp_injected_credentials"):
        return build_service_from_credentials(
            request.state.mcp_injected_credentials
        )
    # ...
```

### 5. `main.py` (línea 349)
**Estado:**
```python
server.run(transport="streamable-http", host="0.0.0.0", port=8000)
```

**Revisar:**
- ¿Qué rutas expone `server.run()`?
- ¿Dónde está documentado el endpoint MCP?

---

## 🔍 Debugging Steps

### 1. Inspeccionar Rutas Registradas

```python
# Agregar en core/server.py después de registrar custom routes:
print("=== REGISTERED ROUTES ===")
for route in server._server.routes:  # O el atributo correcto
    print(f"{route.methods} {route.path}")
print("=========================")
```

### 2. Probar Rutas Manualmente

```bash
# Health check (debería funcionar)
curl http://localhost:8000/management/health

# MCP endpoint (actualmente falla)
curl -v http://localhost:8000/mcp?token=SESSION_TOKEN_AQUI
curl -v http://localhost:8000/sse?token=SESSION_TOKEN_AQUI

# Listar todas las rutas
curl http://localhost:8000/
```

### 3. Verificar Logs

Buscar en logs del servidor:
- ¿Qué rutas se registran al inicio?
- ¿Hay errores de middleware?
- ¿Las requests llegan al servidor?

```bash
uv run python main.py --transport streamable-http 2>&1 | grep -E "(route|middleware|MCP)"
```

---

## ✅ Estado de Componentes

| Componente | Estado | Notas |
|------------|--------|-------|
| Base de datos | ✅ FUNCIONA | Tablas `identities` y `session_tokens` creadas |
| Encryption | ✅ FUNCIONA | Fernet key válida, encrypt/decrypt OK |
| Management API - `/health` | ✅ FUNCIONA | |
| Management API - `/authorize` | ✅ FUNCIONA | Genera URL OAuth |
| Management API - `/callback` | ✅ FUNCIONA | Guarda credentials en DB |
| Management API - `/identities` | ✅ FUNCIONA | Lista identidades por tenant |
| Management API - `/sessions` POST | ✅ FUNCIONA | Crea session tokens |
| Management API - `/sessions` GET | ✅ FUNCIONA | Lista tokens activos |
| Management API - `/sessions/{token}` DELETE | ✅ FUNCIONA | Revoca tokens |
| **MCP Endpoint** | ❌ **NO FUNCIONA** | `404 Not Found` |
| MCPTokenMiddleware | ⚠️ NO VERIFICADO | Lógica OK, pero no se ejecuta si ruta es incorrecta |
| Tools (Gmail, Drive, etc) | ⚠️ NO VERIFICADO | Dependen del MCP endpoint |

---

## 🚀 Próximos Pasos (Para Siguiente Agente)

### PRIORIDAD 1: Arreglar MCP Endpoint

1. ✅ **Verificar qué rutas expone FastMCP:**
   - Leer código fuente de FastMCP o documentación
   - Probar manualmente rutas comunes: `/`, `/mcp`, `/sse`, `/message`

2. ✅ **Corregir `mcp_url` generada:**
   - Actualizar `api/routes.py` línea 178 con ruta correcta
   - Formato: `{BASE_URL}/{RUTA_CORRECTA}?token={TOKEN}`

3. ✅ **Verificar middleware:**
   - Confirmar que `MCPTokenMiddleware` intercepta requests a ruta MCP
   - Agregar logs para debugging

### PRIORIDAD 2: Testing End-to-End

Una vez que MCP endpoint funcione:

```bash
# 1. Crear tenant y obtener session token
TOKEN=$(curl -s -X POST http://localhost:8000/management/sessions \
  -H "Content-Type: application/json" \
  -d '{"identity_id": "ID_AQUI", "expires_in_days": 30}' \
  | jq -r '.token')

# 2. Probar MCP con token
curl "http://localhost:8000/RUTA_CORRECTA?token=$TOKEN"

# 3. Verificar que tools funcionan
# (requiere cliente MCP real o curl a endpoints de tools)
```

### PRIORIDAD 3: Documentación

- ✅ Actualizar `README_MULTITENANT.md` con arquitectura final
- ✅ Crear ejemplos de uso
- ✅ Documentar formato de URL MCP para clientes

---

## 📚 Referencias

- **FastMCP Docs:** https://gofastmcp.com/
- **MCP Protocol:** https://modelcontextprotocol.io/
- **Google OAuth 2.0:** https://developers.google.com/identity/protocols/oauth2

---

## 💡 Notas Importantes

### Multi-Tenancy

**Isolation:** Cada tenant tiene sus propias google credentials aisladas por `(tenant_id, user_email)` unique constraint.

**Session Tokens:** Los session tokens son como API keys de larga duración que mapean a una identity específica.

### Security

- ✅ Credentials encriptadas en DB (Fernet)
- ✅ Session tokens con expiración
- ✅ Tokens pueden ser revocados
- ⚠️ **IMPORTANTE:** En producción, usar HTTPS y rotar `ENCRYPTION_KEY`

### Environment Variables

```bash
# Requeridas
GOOGLE_OAUTH_CLIENT_ID=your-client-id
GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret
ENCRYPTION_KEY=DbGakkcBUHE3HintwYt6CwmpWHSd5SJafk38e7nmubM=  # Generar con Fernet.generate_key()
WORKSPACE_EXTERNAL_URL=https://your-domain.com  # Sin puerto si es HTTPS estándar

# Opcionales
DATABASE_URL=sqlite:///./mcp.db
PORT=8000
```

---

**Última actualización:** 2025-12-30
**Estado:** MCP endpoint no funciona, Management API OK, necesita investigación de rutas FastMCP.
