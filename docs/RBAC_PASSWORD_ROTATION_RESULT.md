# Resultado de Rotación Segura de Contraseñas RBAC en Supabase (Paso 17)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Motor objetivo:** Supabase PostgreSQL (`SELECT 1 = 1`)

---

## 1. Auditoría y endurecimiento del script de rotación

Se auditó y endureció [scripts/rotate_rbac_passwords.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/rotate_rbac_passwords.py):
- **Destino exclusivo PostgreSQL:** conecta mediante `supabase_config.create_supabase_test_engine()` y valida `dialect.name == "postgresql"` (nunca SQLite ni invoca `init_db()`).
- **Hashing real:** usa `security.hash_password` (`PBKDF2-HMAC-SHA256`, `120,000` iteraciones, salt aleatorio de 16 bytes).
- **Entrada privada:** solicita y confirma cada contraseña mediante `getpass.getpass()`, rechaza argumentos por CLI (`len(sys.argv) > 1`) y nunca imprime contraseñas ni hashes.
- **Política de fortaleza y unicidad:** exige mínimo 12 caracteres, mayúscula, minúscula, dígito, símbolo especial; rechaza contraseñas conocidas (`demo`, `password`, `admin`, `caso16`, etc.), coincidencia con `username`, igualdad con el hash actual y reutilización entre los 6 usuarios.
- **Integridad:** transacción atómica (`with pg_engine.begin() as conn:`) que actualiza únicamente `hashed_password`, sin modificar `id` ni `role`.

---

## 2. Comprobaciones previas y estado de las 6 cuentas RBAC

- **Respaldo SQLite (`backups/caso16_pre_supabase.db`):** `PRAGMA integrity_check` = `ok`.
- **Integridad de datos en Supabase:** `directory_accounts = 113`, `findings = 273`, `SELECT 1 = 1`.
- **Estado actual de rotación (sin exponer contraseñas ni hashes):**

| ID | Usuario | Rol | Activo | Estado de rotación |
|---:|---|---|---:|---|
| 1 | `admin` | `Superadministrador` | Sí | Pendiente (conserva contraseña `demo`) |
| 2 | `security` | `Administrador de seguridad` | Sí | Pendiente (conserva contraseña `demo`) |
| 3 | `analyst` | `Analista de ciberseguridad` | Sí | Pendiente (conserva contraseña `demo`) |
| 4 | `remediator` | `Responsable de remediación` | Sí | Pendiente (conserva contraseña `demo`) |
| 5 | `auditor` | `Auditor` | Sí | Pendiente (conserva contraseña `demo`) |
| 6 | `consultant` | `Usuario de consulta` | Sí | Pendiente (conserva contraseña `demo`) |

**Motivo de bloqueo de Fase 3:** Por política de seguridad, el agente **no** debe inventar contraseñas ni introducir secretos en el chat, y la entrada privada con `getpass` requiere una terminal interactiva donde el propietario del proyecto escriba personalmente sus 6 contraseñas nuevas.

---

## 3. Revisión de autenticación, JWT y seguridad (Fase 5)

- **`CASO16_SECRET_KEY`:** configurada en `.env` con longitud de **46** caracteres (`>= 32` exigidos por [config.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/config.py)), distinta de la clave por defecto.
- **Expiración JWT:** `ACCESS_TOKEN_EXPIRE_MINUTES = 480` (8 horas), firmado con `HS256`.
- **Revocación de sesiones / Logout:** `/api/v1/auth/logout` registra el evento `logout` en `audit_logs` y el frontend limpia `localStorage`; sin embargo, los JWT son *stateless* (sin lista de revocación ni `token_version` en servidor), por lo que **cambiar los hashes de contraseña no revoca tokens JWT emitidos previamente** hasta su expiración natural (máx. 8 h).
- **Rate limiting de login:** `/api/v1/auth/login` registra `login_failed` en `audit_logs`, pero actualmente **no** aplica bloqueo temporal ni limitación de tasa por IP/usuario.
- **Almacenamiento en frontend:** `localStorage` (`caso16_auth_token`, `caso16_auth_user`).
- **CORS:** `.env` actual define `ALLOWED_ORIGINS=http://localhost:5173,http://localhost:8501`; para producción debe restringirse a los dominios HTTPS exactos de Vercel/Streamlit (eliminando `*` del fallback).
- **PBKDF2:** `pbkdf2:sha256:120000$...` con prefijo versionado, lo que permite actualizar iteraciones o algoritmo en el futuro al iniciar sesión.

---

## 4. Veredicto final

**ROTACIÓN BLOQUEADA (A LA ESPERA DE ENTRADA PRIVADA DEL PROPIETARIO)**

Los 6 usuarios RBAC conservan temporalmente la contraseña `'demo'`. El script [scripts/rotate_rbac_passwords.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/rotate_rbac_passwords.py) está auditado, endurecido y listo.

### Única intervención manual requerida
En tu propia terminal PowerShell (donde nadie más ve lo que escribes), ejecuta:
```powershell
python scripts/rotate_rbac_passwords.py
```
Introduce 6 contraseñas robustas y distintas (mín. 12 caracteres, mayúscula, minúscula, número y símbolo). En cuanto termines, avísame para ejecutar la **Fase 4 (validación de rechazo de `demo`, login con nuevas credenciales, RBAC y auditoría)**.
