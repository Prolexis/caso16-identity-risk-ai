# Preparación de GitHub para Despliegue en Render (CASO16 / OrphanHunter)

**Fecha:** 2026-12-02  
**Repositorio:** `https://github.com/Prolexis/caso16-identity-risk-ai.git`  
**Rama:** `main`  
**Commit principal de endurecimiento y migración:** `6b43106`  
**Veredicto:** **GITHUB LISTO PARA RENDER**

---

## 1. Archivos publicados en `origin/main` (`6b43106`)

- **Backend FastAPI y seguridad:** [main.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/main.py), [data_layer.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data_layer.py), [security.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/security.py), [supabase_config.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/supabase_config.py), [test_supabase_connection.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/test_supabase_connection.py).
- **Configuración y exclusiones:** [.gitignore](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/.gitignore), [.env.example](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/.env.example).
- **Frontend React:** [App.tsx](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/App.tsx), [LoginPage.tsx](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/components/auth/LoginPage.tsx), [SocChatbot.tsx](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/components/chat/SocChatbot.tsx), [api.ts](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/services/api.ts), [styles.css](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/styles.css).
- **Scripts de migración y administración segura:** `scripts/migrate_security_schema.py`, `scripts/migrate_sqlite_to_supabase.py`, `scripts/migration_common.py`, `scripts/rotate_rbac_passwords.py`, `scripts/validate_supabase_migration.py`.
- **Documentación técnica de auditoría y pruebas (`docs/*.md`):** 13 informes de pasos 12–21.

---

## 2. Archivos privados excluidos

- `.env` y `.env.*` (excepto `.env.example`), `backups/`, `*.db`, `*.db-wal`, `*.db-shm`, `*.db-journal`, `*.sqlite`, `*.sqlite3`, `qa_screenshots/`, `*.log`.
- **Ningún secreto**, clave Gemini, clave JWT, contraseña RBAC ni credencial Supabase fue agregado ni publicado.

---

## 3. Estado de las bases SQLite locales e historial Git

- **Índice Git:** `data/caso16.db` y `data/baseline_test.db` fueron retirados del seguimiento (`git rm --cached`) en `6b43106`.
- **Estado físico en disco:** tanto `data/caso16.db`, `data/baseline_test.db` como `backups/caso16_pre_supabase.db` permanecen **íntegros en disco** (`PRAGMA integrity_check` = `ok`).
- **Riesgos en el historial Git anterior:**
  - `.env` tiene **0** apariciones en todo el historial de Git.
  - `data/caso16.db` y `data/baseline_test.db` sí existen en commits históricos anteriores a `6b43106` (ej. `4e0b674`, `b6059ed`), conteniendo únicamente el dataset público SharpHound y hashes `'demo'` ya rotados/invalidados en Supabase; **no** contienen credenciales de Supabase, claves JWT ni contraseñas reales actuales.

---

## 4. Validaciones ejecutadas y estado de Supabase

- **Escaneo de secretos sobre el diff preparado (`153,276` bytes):** `0` secretos o credenciales reales añadidas.
- **Importación FastAPI (`import main`):** `OK` (`CASO16 API — Identity Risk AI`, dialecto `postgresql`).
- **Build Frontend (`cd frontend && npm run build`):** `0` errores (`✓ built in 1.22s`).
- **Comandos de despliegue verificados para Render:**
  - Build: `pip install -r requirements.txt` (incluye `uvicorn[standard]==0.52.4`, `fastapi==0.141.1`, `SQLAlchemy==2.0.54`, `psycopg2-binary==2.9.9`).
  - Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`.
  - Las migraciones (`scripts/migrate_*.py`) **no** se ejecutan automáticamente al arrancar.
- **Supabase intacto:** `user = caso16_app`, `directory_accounts = 113`, `findings = 273`.

---

## 5. Veredicto final

**GITHUB LISTO PARA RENDER**

La rama `origin/main` contiene todas las mejoras de seguridad, RBAC, cookies `HttpOnly`, CSRF, rate limiting, PostgreSQL/Supabase y frontend responsivo, sin secretos ni bases SQLite en el seguimiento actual.
