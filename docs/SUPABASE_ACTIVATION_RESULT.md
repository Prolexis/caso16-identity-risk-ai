# Resultado de Activación Controlada de Supabase PostgreSQL (Paso 16)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Entorno activo:** Desarrollo local (`localhost:8002` FastAPI + `localhost:5174` React Vite -> Supabase PostgreSQL `17.12`)

---

## 1. Estado de la conexión

- **Backend FastAPI (`http://127.0.0.1:8002`):** Operativo con `database_engine: postgresql`, `database: connected`, `sslmode=require` hacia `aws-1-us-east-2.pooler.supabase.com:5432`.
- **`data_layer.init_db()`:** Verificado sin duplicaciones (`directory_accounts = 113`, `findings = 273`, `tickets = 10`, `users = 6`, `roles = 6`).
- **Compatibilidad SQL:** La única referencia `PRAGMA table_info(audit_logs)` en [data_layer.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data_layer.py) está aislada bajo `if engine.dialect.name == "sqlite":` y usa `ADD COLUMN IF NOT EXISTS` en PostgreSQL.

---

## 2. Seguridad de usuarios y base de datos

- **Hashing de contraseñas:** [security.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/security.py) utiliza `PBKDF2-HMAC-SHA256` (`120,000` iteraciones + salt aleatorio de 16 bytes) y JWT `HS256`.
- **Usuarios RBAC (6 de 6):** `admin` (`Superadministrador`), `security` (`Administrador de seguridad`), `analyst` (`Analista de ciberseguridad`), `remediator` (`Responsable de remediación`), `auditor` (`Auditor`), `consultant` (`Usuario de consulta`).
  - **Estado actual:** Los 6 usuarios conservan la contraseña inicial de demostración (`'demo'`).
  - **Herramienta creada para rotación segura:** [scripts/rotate_rbac_passwords.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/rotate_rbac_passwords.py) (usa `getpass` privado sin imprimir contraseñas ni hashes).
- **Usuario PostgreSQL y RLS:**
  - Conexión actual: rol `postgres` sobre Session Pooler con `sslmode=require`.
  - RLS habilitado en las **12 tablas** de `public` (bloqueando acceso anónimo PostgREST).

---

## 3. Configuración aplicada y archivos modificados

- **`.env` (privado, excluido de Git):** `DATABASE_URL` actualizado a Supabase PostgreSQL (`sslmode=require`), conservando `# SQLITE_ROLLBACK_URL=sqlite:///./data/caso16.db` como referencia rápida de reversión.
- **Archivo nuevo:** [scripts/rotate_rbac_passwords.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/rotate_rbac_passwords.py).
- **Sin cambios** en `main.py`, `data_layer.py`, motor de IA ni frontend React.

---

## 4. Resultado de autenticación, pruebas funcionales y proxy React

Probado primero en proceso aislado (puerto `8003`) y luego en el stack activo a través del proxy Vite (`http://127.0.0.1:5174` -> `http://127.0.0.1:8002`):

| Módulo / Endpoint | Resultado | Detalle observado |
|---|---|---|
| Frontend Vite (`GET /`) | `200 OK` | HTML React servido (`has_root=True`) |
| Salud del sistema (`GET /api/v1/health/system`) | `200 OK` | `database_engine: postgresql`, `113` cuentas, `273` hallazgos, `10` tickets, `6` usuarios |
| Login (`POST /api/v1/auth/login`) + `/auth/me` | `200 OK` | JWT emitido para `admin` (`Superadministrador`) |
| Dashboard (`GET /api/v1/dashboard`) | `200 OK` | `accounts: 113`, `inactive: 84`, `orphans: 84`, `excessive: 64`, `open_findings: 273` |
| Inventario (`GET /api/v1/accounts`) | `200 OK` | `100` ítems en página, `total: 100` (paginado) |
| Hallazgos (`GET /api/v1/findings`) | `200 OK` | `100` ítems en página, `total: 100` (paginado) |
| Tickets (`GET /api/v1/tickets`) | `200 OK` | `10` tickets |
| Auditoría (`GET /api/v1/audit`) | `200 OK` | Registros de bitácora devueltos |
| Políticas y Directorios (`/policies`, `/directories`) | `200 OK` | `5` políticas, `4` directorios |
| Usuarios y Roles (`/users`, `/roles`) | `200 OK` | `6` usuarios, `6` roles |
| Reportes (`GET /api/v1/reports/export`) | `200 OK` | `application/pdf`, `604,050` bytes |
| Chatbot (`GET /chat/history`, `POST /api/v1/chat`) | `200 OK` | Comando `"Modo oscuro"` -> `action: set_theme_dark`, `provider: command-whitelist` |
| Restricción RBAC (`consultant` -> `PATCH /policies/1`) | `403` | Denegado correctamente (`El rol Usuario de consulta no tiene permiso policies`) |
| Logout (`POST /api/v1/auth/logout`) | `200 OK` | `{'status': 'logged_out'}` |

---

## 5. Acceso a las 12 tablas y pruebas de escritura / rollback

- **Prueba de escritura aislada (`INSERT` -> `UPDATE` -> `DELETE` + `ROLLBACK`) en `security_exceptions`:** `during_insert=1`, `after_delete=0`, revertida completamente mediante `trans.rollback()`.
- **Instantánea de conteos en Supabase tras activación:**
  - Sin cambios respecto a la línea base (629): `roles` (6), `users` (6), `directory_sources` (4), `security_policies` (5), `directory_accounts` (113), `detection_runs` (17), `findings` (273), `tickets` (10), `ticket_history` (10), `security_exceptions` (0).
  - Crecimiento legítimo por eventos de prueba de esta activación: `audit_logs` (`143 -> 149`, +6 eventos de login/logout/reporte/chatbot/RBAC) y `chat_messages` (`42 -> 44`, +2 mensajes de prueba `"Modo oscuro"`).

---

## 6. Estado del frontend y errores encontrados

- **Proxy React -> FastAPI -> Supabase:** Operativo al 100% (`200 OK` en todos los módulos y `403` esperado en RBAC).
- **Observación de navegador visual:** El subagente `browser` no pudo conectarse a Chrome porque la depuración remota (`chrome://inspect/#remote-debugging` / `DevToolsActivePort`) no estaba habilitada en el equipo local; por ello, la validación visual interactiva (cambio de tema claro/oscuro y ES/EN en pantalla) queda pendiente de verificación manual en tu navegador o habilitando `DevToolsActivePort`.

---

## 7. Procedimiento de reversión a SQLite

1. Detener FastAPI (`task-1100`).
2. En `.env`, restaurar `DATABASE_URL=sqlite:///./data/caso16.db` (o eliminar la línea de Supabase).
3. El respaldo `backups/caso16_pre_supabase.db` y `data/caso16.db` permanecen intactos (`ok`, 629 filas).
4. **Nota de reconciliación:** Si se generan nuevos tickets, mensajes o auditorías en Supabase después de la activación, regresar a SQLite requerirá exportar esos eventos nuevos si se desean conservar.

---

## 8. Pendientes obligatorios antes de producción pública (`ENV=production`)

1. **Rotar las 6 contraseñas demo** ejecutando `python scripts/rotate_rbac_passwords.py` (de lo contrario `data_layer.seed_auxiliary_tables()` bloqueará el arranque en `ENV=production`).
2. **Rol PostgreSQL de mínimos privilegios:** crear un rol específico para FastAPI en Supabase (con `SELECT, INSERT, UPDATE, DELETE` sobre las 12 tablas y `USAGE, SELECT` sobre las secuencias, sin privilegios de superusuario ni `BYPASSRLS`), manteniendo `postgres` solo para administración/migraciones.
3. **Verificación visual rápida** en Chrome (`http://localhost:5174`) de modos claro/oscuro y ES/EN.

---

## 9. Veredicto final

**ACTIVACIÓN EXITOSA (ENTORNO LOCAL)** — FastAPI, el proxy React y Supabase PostgreSQL operan de forma integrada sobre los 629 registros migrados (113 identidades y 273 hallazgos intactos), quedando pendientes únicamente la rotación de contraseñas demo y la separación de rol PostgreSQL antes de exponer el servicio públicamente en producción.
