# Comandos cURL para Probar la Management API

## 1. Health Check
```bash
curl http://localhost:8000/management/health
# Respuesta: {"status":"ok"}
```

## 2. Iniciar OAuth para un Tenant

```bash
# Solo con tenant_id (el email se extraerá del token)
curl -X POST http://localhost:8000/management/authorize \
  -H "Content-Type: application/json" \
  -d '{"tenant_id": "hibot-tenant"}'

# Respuesta:
# {
#   "authorization_url": "https://accounts.google.com/o/oauth2/auth?..."
# }
```

**⚠️ Importante**: Copia la URL y ábrela en el navegador para autorizar.

## 3. Listar Identidades de un Tenant

```bash
curl "http://localhost:8000/management/identities?tenant_id=hibot-tenant"

# Respuesta:
# [
#   {
#     "id": "uuid-aqui",
#     "tenant_id": "hibot-tenant",
#     "user_email": "tu@email.com",
#     "created_at": "2025-12-29T...",
#     "updated_at": "2025-12-29T..."
#   }
# ]
```

## 4. Crear Token de Sesión

```bash
# Usa el identity_id del paso anterior
curl -X POST http://localhost:8000/management/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "identity_id": "IDENTITY_ID_AQUI",
    "expires_in_days": 30
  }'

# Respuesta:
# {
#   "token": "uuid-del-token",
#   "identity_id": "uuid-identity",
#   "created_at": "2025-12-29T...",
#   "expires_at": "2026-01-28T...",
#   "is_active": true
# }
```

## 5. Listar Sesiones Activas

```bash
curl http://localhost:8000/management/sessions

# Respuesta: Array de tokens activos
```

## 6. Revocar un Token de Sesión

```bash
curl -X DELETE http://localhost:8000/management/sessions/TOKEN_AQUI

# Respuesta: {"status":"revoked"}
```

## 7. Usar el Token con MCP

```bash
# El token se usa como query parameter
curl "http://localhost:8000/mcp?token=TU_TOKEN_AQUI"
```

---

## Flujo Completo (Bash Script)

Para ejecutar el flujo completo de forma interactiva:

```bash
./test_management_api.sh
```

Este script:
1. ✅ Verifica health
2. 🔐 Genera URL de OAuth
3. ⏸️  Espera a que autorices en el navegador
4. 📋 Lista identidades
5. 🔑 Crea token de sesión
6. 📊 Muestra sesiones activas
7. 🗑️ (Opcional) Revoca el token

---

## Múltiples Tenants

```bash
# Tenant 1
curl -X POST http://localhost:8000/management/authorize \
  -H "Content-Type: application/json" \
  -d '{"tenant_id": "empresa-a"}'

# Tenant 2
curl -X POST http://localhost:8000/management/authorize \
  -H "Content-Type: application/json" \
  -d '{"tenant_id": "empresa-b"}'

# Cada tenant tendrá sus propias identidades aisladas
curl "http://localhost:8000/management/identities?tenant_id=empresa-a"
curl "http://localhost:8000/management/identities?tenant_id=empresa-b"
```

---

## Variables de Entorno

```bash
# Guardar el token para uso posterior
export SESSION_TOKEN="tu-token-aqui"

# Usar con herramientas MCP
mcp-client connect "http://localhost:8000/mcp?token=$SESSION_TOKEN"
```
