# Resultado de Rotación de Clave JWT y Validación de Sesiones (Paso 18)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Backend activo:** FastAPI en `http://127.0.0.1:8002` conectado a Supabase PostgreSQL

---

## 1. Estado de la rotación

- **Alcance de `CASO16_SECRET_KEY`:** Se verificó en [security.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/security.py) y [config.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/config.py) que `CASO16_SECRET_KEY` se utiliza **exclusivamente** para firmar y verificar tokens JWT `HS256` (no cifra columnas de base de datos ni afecta otros servicios).
- **Variables del sistema:** `SYS_ENV_HAS_CASO16_SECRET_KEY: False` (no existe sobrescritura del entorno del sistema sobre `load_dotenv(..., override=False)`).
- **Exclusión en Git:** `.gitignore:4:.env` confirmado con `git check-ignore -v .env`.
- **Rotación realizada:** Se detuvo el proceso FastAPI previo (`task-1100`), se generó una nueva clave criptográficamente aleatoria con `secrets.token_urlsafe(48)` (**64 caracteres**, **384 bits** de entropía, superando el mínimo de 256 bits) y se actualizó únicamente `CASO16_SECRET_KEY` en `.env` sin imprimir el secreto.

---

## 2. Resultado de invalidación de JWT antiguos y validación de nuevos JWT

Tras reiniciar FastAPI (`task-1192`, `PID 34504`) leyendo `.env` limpio:

- **Rechazo de JWT firmado con clave distinta/anterior (`GET /api/v1/auth/me`):**
  - **Resultado:** `401 Unauthorized` (`Token no suministrado o inválido`).
- **Validación de nuevo JWT (`GET /api/v1/auth/me` con token emitido usando la nueva `CASO16_SECRET_KEY`):**
  - **Resultado:** `200 OK`, `sub = admin`, `role = Superadministrador`.

*(Nota técnica observada durante la prueba automatizada: si un proceso padre carga `.env` en `os.environ` antes de modificar el archivo `.env` y luego lanza un subproceso hijo, `load_dotenv(override=False)` hace que el hijo herede el valor previo en memoria; por ello, el reinicio limpio de FastAPI desde un proceso nuevo garantizó la carga de la clave rotada.)*

---

## 3. Estado de FastAPI, Supabase e integridad de datos

- **`GET /api/v1/health/system`:** `200 OK`, `database_engine: postgresql`, `accounts_loaded: 113`, `findings_active: 273`, `users_rbac: 6`.
- **Roles de los 6 usuarios RBAC conservados:** `admin` (`Superadministrador`), `security` (`Administrador de seguridad`), `analyst` (`Analista de ciberseguridad`), `remediator` (`Responsable de remediación`), `auditor` (`Auditor`), `consultant` (`Usuario de consulta`).
- **Integridad científica y de negocio:** `directory_accounts = 113`, `findings = 273` (sin alteraciones).

---

## 4. Cómo cerrar sesión en el navegador y autenticarse nuevamente

Si tenías una sesión abierta antes de la rotación de `CASO16_SECRET_KEY`:
1. Abre `http://localhost:5174`.
2. Haz clic en **Cerrar Sesión / Sign Out** (o limpia `localStorage` si la interfaz detecta token inválido `401`).
3. Inicia sesión nuevamente con tu usuario RBAC (por ejemplo `admin`) y tu nueva contraseña rotada en el Paso 17: recibirás un nuevo JWT firmado con la nueva clave.

---

## 5. Riesgos de seguridad pendientes para producción (análisis sin cambios disruptivos)

1. **Almacenamiento en `localStorage` (`caso16_auth_token`):** vulnerable a robo de token si existiera una falla XSS.
   - *Recomendación:* migrar en producción a cookies `HttpOnly`, `Secure`, `SameSite=Lax/Strict` acompañadas de token CSRF (o doble envío CSRF) en peticiones mutantes (`POST`/`PATCH`/`DELETE`).
2. **Revocación individual de sesiones:** actualmente los JWT son *stateless* (`HS256`, expiración `480` min = 8 h).
   - *Recomendación:* agregar `jti` o columna `token_version` en `users` para invalidar sesiones individuales al cerrar sesión o cambiar contraseña sin tener que rotar `CASO16_SECRET_KEY` globalmente.
3. **Limitación de intentos de login (Rate Limiting):** `/api/v1/auth/login` registra `login_failed` en `audit_logs`, pero aún no bloquea fuerza bruta por IP/usuario.
4. **CORS para producción:** reemplazar `ALLOWED_ORIGINS=http://localhost:5173,http://localhost:8501` por los orígenes HTTPS exactos de producción y retirar `*` del valor por defecto en [main.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/main.py).
5. **Rol PostgreSQL de mínimos privilegios:** pendiente crear un rol dedicado para FastAPI separado de `postgres` antes del despliegue público.

---

## 6. Veredicto final

**ROTACIÓN JWT EXITOSA**

`CASO16_SECRET_KEY` fue rotada con 384 bits de entropía en `.env` (excluido de Git), FastAPI reiniciado con Supabase PostgreSQL rechaza los JWT previos con `401`, valida correctamente los nuevos JWT con `200`, y los 6 usuarios, 113 identidades y 273 hallazgos permanecen intactos.
