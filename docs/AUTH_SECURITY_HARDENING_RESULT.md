# Endurecimiento Integral de Login, JWT, Cookies, CSRF y CORS (Paso 20)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Veredicto:** **SEGURIDAD DE AUTENTICACIÓN VALIDADA**

---

## 1. Arquitectura de autenticación final

- **Navegador React (Vite / mismo origen `/api/v1`):**
  - Autenticación mediante cookie **`caso16_session`** (`HttpOnly=True`, `SameSite=Lax`, `Path=/api`, `Secure=True` en producción/HTTPS, `max_age=3600` s = 60 min).
  - Ningún JWT se almacena en `localStorage`, `sessionStorage` ni variables globales de JavaScript (`0` referencias a `caso16_auth_token` en `frontend/src`).
  - Recuperación de sesión al recargar mediante `GET /api/v1/auth/me` usando la cookie `HttpOnly`.
- **Clientes API / Streamlit (`analytics_ui.py`):**
  - Siguen operando de forma explícita y segura mediante cabecera `Authorization: Bearer <jwt>` (sin debilitar la protección CSRF de cookies de navegador).

---

## 2. Archivos modificados y creados

- [security.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/security.py): expiración JWT reducida de `480` a `60` minutos (`ACCESS_TOKEN_EXPIRE_MINUTES`), configuración de cookies (`HttpOnly`, `Secure`, `SameSite`) y firma/verificación HMAC-SHA256 de tokens CSRF Double-Submit.
- [data_layer.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data_layer.py): `users.token_version`, tabla `auth_rate_limits`, `bump_user_token_version()`, `check_rate_limit()`, `record_failed_login()` y `clear_rate_limit()`.
- [main.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/main.py): middleware CORS restringido (`allow_credentials=True`, sin `*`), middleware de cabeceras de seguridad + validación de `Origin` y CSRF, `GET /api/v1/auth/csrf`, rate limiting `429` + `Retry-After` en `POST /api/v1/auth/login`, emisión de cookie `HttpOnly` + `ver` en JWT, y revocación real en `POST /api/v1/auth/logout`.
- [scripts/rotate_rbac_passwords.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/rotate_rbac_passwords.py): incrementa `users.token_version` al rotar contraseñas.
- [scripts/migrate_security_schema.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/migrate_security_schema.py): migración administrada y reversible (`--upgrade` / `--downgrade`) ejecutada con rol admin `postgres`.
- [frontend/src/services/api.ts](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/services/api.ts), [frontend/src/App.tsx](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/App.tsx), [frontend/src/components/auth/LoginPage.tsx](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/components/auth/LoginPage.tsx), [frontend/src/components/chat/SocChatbot.tsx](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/components/chat/SocChatbot.tsx): `credentials: 'include'`, `X-CSRF-Token`, manejo de `401` (`caso16:unauthorized`) y `429`, y eliminación de `caso16_auth_token` en `localStorage`.

---

## 3. Medidas contra fuerza bruta (`POST /api/v1/auth/login`)

- Almacenamiento compartido en PostgreSQL (`auth_rate_limits`), válido para múltiples workers/réplicas FastAPI.
- Contadores independientes por usuario (`user:<ident>`, máx. `5` intentos / `300` s) y por IP (`ip:<ip>`, máx. `15` intentos / `300` s; `X-Forwarded-For` solo si `TRUST_PROXY_HEADERS=true`).
- Respuesta `HTTP 429` con cabecera `Retry-After` y mensaje genérico sin enumeración de usuarios; auditoría en `audit_logs` sin contraseñas.

---

## 4. Estrategia de cookies, CSRF y revocación JWT

- **Cookies:** `caso16_session` (`HttpOnly`, `SameSite=Lax`, `Path=/api`, `Secure` en producción) + `caso16_csrf` (`HttpOnly=False`, `SameSite=Lax`, `Path=/`). En producción con Vercel + Render, se recomienda proxy de mismo origen (`/api/*` -> Render) para evitar bloqueos de cookies de terceros en navegadores modernos.
- **CSRF:** Patrón **Double-Submit firmado** (`nonce.hmac_sha256`) validado en cabecera `X-CSRF-Token` para todo `POST`, `PUT`, `PATCH` y `DELETE` autenticado por cookie (incluyendo `logout`), complementado con validación estricta de `Origin`.
- **Revocación JWT (`token_version`):** Cada JWT incluye `"ver": token_version` verificado contra PostgreSQL en cada petición autenticada. Tanto `POST /api/v1/auth/logout` como el cambio de contraseña incrementan `token_version`, revocando **todas las sesiones activas de ese usuario** en todas las instancias del backend inmediatamente.

---

## 5. CORS y cabeceras HTTP

- `CORSMiddleware`: `allow_credentials=True`, orígenes explícitos (sin `*`), métodos `GET, POST, PATCH, PUT, DELETE, OPTIONS`, cabeceras `Content-Type, Authorization, X-CSRF-Token`.
- Cabeceras de respuesta: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(self), geolocation=()`, y `Cache-Control: no-store` en `/api/v1/auth/*`.

---

## 6. Migración de esquema y compatibilidad PostgreSQL

- Ejecutada con rol admin `postgres` (`python scripts/migrate_security_schema.py --upgrade`):
  1. `users.token_version` (`INTEGER NOT NULL DEFAULT 1`).
  2. `auth_rate_limits` con `SELECT, INSERT, UPDATE, DELETE` y RLS explícito `TO caso16_app`.
- **Integridad:** `caso16_app` sigue operando sin DDL; las **13** tablas tienen RLS activo; `directory_accounts = 113`, `findings = 273`, `users = 6`, `roles = 6` intactos.

---

## 7. Pruebas automatizadas ejecutadas y resultados

| Prueba | Resultado observado |
|---|---|
| Build React + TypeScript (`npm run build`) | `0` errores (`✓ built in 2.49s`) |
| Contraseña incorrecta / `demo` rechazadas | `401` / `401` |
| Ruta protegida sin sesión (`/auth/me`) | `401` |
| Login real con cookie `HttpOnly` y cookie CSRF | `200`, `HttpOnly=True`, `CSRF_COOKIE=True` |
| Flag `Secure` en `ENV=production` | `True` |
| CSRF inválido (`POST /chat`) | `403` |
| CSRF válido (`POST /chat`) | `200` |
| RBAC sin permiso (`PATCH /policies/1` como Analista) | `403` |
| Origen CORS no autorizado (`https://evil.example.com`) | `403` |
| Logout + replay de JWT revocado | `200` -> `401` |
| Rate limiting (`POST /auth/login`) | `429` |
| Proxy React Vite (`/api/v1/health/system`) | `200`, `postgresql`, `113` cuentas, `273` hallazgos |
| Cero tokens en `localStorage` (`frontend/src`) | `0` coincidencias de `caso16_auth_token` |
| Rol PostgreSQL y RLS | `caso16_app`, `RLS_TABLES: 13` |

*(Nota: la verificación visual manual de todos los módulos en Chrome con tu contraseña rotada queda lista en `http://localhost:5174`.)*

---

## 8. Reversión y pendientes para despliegue

- **Reversión de esquema:** `python scripts/migrate_security_schema.py --downgrade` (con rol admin `postgres`).
- **Pendientes para despliegue público:** configurar `ALLOWED_ORIGINS` con los dominios HTTPS definitivos, `ENV=production`, `TRUST_PROXY_HEADERS=true` detrás del proxy inverso de Render/Vercel y regla de rewrite `/api/:path*` en Vercel para mantener mismo origen.
