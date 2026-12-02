# Resultado de Validación de Rotación de Contraseñas RBAC (Paso 17)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Motor verificado:** Supabase PostgreSQL (`fastAPI` en `http://127.0.0.1:8002`)

---

## 1. Validación de los 6 usuarios RBAC en Supabase

Se consultó la tabla `users` en Supabase PostgreSQL y se ejecutó `security.verify_password("demo", hashed_password)` junto con la validación estructural del formato `pbkdf2:sha256:120000$<salt_16B>$<hash_32B>` (sin imprimir contraseñas ni hashes):

| ID | Usuario | Rol | Activo | ¿Acepta `demo`? | Formato hash compatible |
|---:|---|---|---:|---|---|
| 1 | `admin` | `Superadministrador` | Sí | **No** (`False`) | **Sí** (`PBKDF2-HMAC-SHA256`) |
| 2 | `security` | `Administrador de seguridad` | Sí | **No** (`False`) | **Sí** (`PBKDF2-HMAC-SHA256`) |
| 3 | `analyst` | `Analista de ciberseguridad` | Sí | **No** (`False`) | **Sí** (`PBKDF2-HMAC-SHA256`) |
| 4 | `remediator` | `Responsable de remediación` | Sí | **No** (`False`) | **Sí** (`PBKDF2-HMAC-SHA256`) |
| 5 | `auditor` | `Auditor` | Sí | **No** (`False`) | **Sí** (`PBKDF2-HMAC-SHA256`) |
| 6 | `consultant` | `Usuario de consulta` | Sí | **No** (`False`) | **Sí** (`PBKDF2-HMAC-SHA256`) |

- **`ANY_ACCEPTS_DEMO`:** `False` (0 de 6 usuarios aceptan `'demo'`).
- **`ALL_FORMAT_OK`:** `True` (6 de 6 hashes cumplen el formato de `security.py`).

---

## 2. Validación de FastAPI, RBAC e integridad de datos

- **Salud FastAPI (`GET /api/v1/health/system`):** `200 OK`, `database_engine: postgresql`, `users_rbac: 6`.
- **Consulta de usuarios (`GET /api/v1/users`):** `200 OK`, `total: 6`, `exposes_hashed_password: False`.
- **Rechazo de contraseña antigua (`POST /api/v1/auth/login` con `admin` + `demo`):** `401 Unauthorized` (registró 1 evento legítimo `login_failed` en `audit_logs`).
- **Protección RBAC sin token:**
  - `GET /api/v1/auth/me`: `401 Unauthorized`.
  - `POST /api/v1/users`: `401 Unauthorized`.
- **Integridad de datos científicos y negocio:**
  - `roles`: `6`
  - `directory_accounts`: `113`
  - `findings`: `273`
- **Exposición en bitácora (`audit_logs`):** `0` ocurrencias de `pbkdf2:sha256:` en `details`.

---

## 3. Tokens JWT anteriores y cómo invalidarlos antes de producción

- **Estado actual:** Los JWT emitidos por [security.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/security.py) son *stateless* (`HS256`, expiración de `480` minutos / 8 horas). Como `CASO16_SECRET_KEY` no se rotó tras cambiar las contraseñas, **cualquier token emitido en las últimas 8 horas sigue siendo válido criptográficamente hasta su expiración natural**.
- **Cómo invalidar todos los JWT previos antes de producción:**
  1. Generar una nueva clave aleatoria (`>= 32` caracteres) para `CASO16_SECRET_KEY` en `.env` (y en las variables de entorno privadas del hosting de producción).
  2. Reiniciar FastAPI: todos los tokens firmados con la clave anterior quedarán rechazados inmediatamente (`401`).

---

## 4. Prueba manual recomendada en el navegador

Como el agente no conoce ni debe conocer tus nuevas contraseñas:
1. Abre `http://localhost:5174` en tu navegador.
2. Inicia sesión con `admin` y tu nueva contraseña.
3. Verifica que carga el Dashboard (`113` cuentas, `273` hallazgos) y prueba cerrar sesión y entrar con otra cuenta (por ejemplo `consultant`) para confirmar el flujo completo.

---

## 5. Veredicto final

**VALIDACIÓN CON OBSERVACIONES**

La rotación de las 6 contraseñas RBAC en Supabase PostgreSQL se aplicó correctamente: `demo` quedó rechazado en todas las cuentas (`0/6`), los 6 hashes son válidos para `security.py`, FastAPI rechaza `demo` con `401`, RBAC y los datos (`113` identidades, `273` hallazgos) permanecen intactos. Queda únicamente: (1) rotar `CASO16_SECRET_KEY` antes de producción para invalidar posibles JWT previos a la rotación, y (2) confirmar personalmente el login en `http://localhost:5174` con tus nuevas credenciales.
