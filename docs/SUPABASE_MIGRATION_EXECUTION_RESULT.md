# Resultado de Migración Real y Validación Integral: SQLite -> Supabase PostgreSQL (Pasos 14 y 15)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Estado de `DATABASE_URL`:** Se mantiene en SQLite (`sqlite:///./data/caso16.db`) hasta completar la etapa de activación controlada.

---

## A. Estado inicial

- **Preflight previo:** [SUPABASE_PREFLIGHT_RESULT.md](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/docs/SUPABASE_PREFLIGHT_RESULT.md) confirmó `SELECT 1 = 1`, PostgreSQL `17.12` y esquema `public` completamente vacío (`0` tablas, `0` registros).
- **Integridad de origen y respaldo:**
  - [data/caso16.db](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data/caso16.db): `PRAGMA integrity_check` = `ok`.
  - `backups/caso16_pre_supabase.db`: `PRAGMA integrity_check` = `ok`.
- **Estado de servicios:** Uvicorn/FastAPI local detenido; ningún proceso escribiendo sobre SQLite.
- **`DATABASE_URL` en `.env`:** Apuntando a SQLite (`ENV_DATABASE_URL_IS_SQLITE: True`).

---

## B. Migración

- **Comando ejecutado:** `python scripts/migrate_sqlite_to_supabase.py --execute`
- **Fecha y hora de ejecución:** `2026-12-02 16:45:30 -05:00` (finalizado `16:45:47 -05:00`, código de salida `0`).
- **Tablas creadas en `public`:** Las 12 tablas de CASO16 (`roles`, `users`, `directory_sources`, `security_policies`, `directory_accounts`, `detection_runs`, `findings`, `tickets`, `ticket_history`, `security_exceptions`, `audit_logs`, `chat_messages`).
- **Registros insertados:** **629 / 629** (idempotente dentro de una única transacción PostgreSQL `with pg_engine.begin() as pg_conn:`).
- **Errores:** `0`.
- **Estado de la transacción:** Commit exitoso; secuencias PostgreSQL sincronizadas en la misma transacción.

---

## C. Validación

### 1. Conteos por tabla (SQLite vs Supabase PostgreSQL)

Comando: `python scripts/validate_supabase_migration.py` -> **EXITOSA (0 errores)**

| Tabla | SQLite | Supabase PostgreSQL | Estado |
|---|---:|---:|---|
| `roles` | 6 | 6 | OK |
| `users` | 6 | 6 | OK |
| `directory_sources` | 4 | 4 | OK |
| `security_policies` | 5 | 5 | OK |
| `directory_accounts` | 113 | 113 | OK |
| `detection_runs` | 17 | 17 | OK |
| `findings` | 273 | 273 | OK |
| `tickets` | 10 | 10 | OK |
| `ticket_history` | 10 | 10 | OK |
| `security_exceptions` | 0 | 0 | OK |
| `audit_logs` | 143 | 143 | OK |
| `chat_messages` | 42 | 42 | OK |
| **TOTAL** | **629** | **629** | **OK** |

### 2. Verificación de IDs, contenido y relaciones
- **Paridad de contenido fila por fila (`CONTENT_DIFFS`):** `[]` (**0 diferencias** entre SQLite y PostgreSQL tras comparar todas las columnas, `id`, `Boolean`, `Date`, `DateTime` UTC y textos de las 12 tablas).
- **Integridad referencial lógica en Supabase:**
  - `findings.account_id -> directory_accounts.id`: `0` huérfanos
  - `tickets.finding_id (no nulo) -> findings.id`: `0` huérfanos
  - `ticket_history.ticket_id -> tickets.id`: `0` huérfanos
  - `security_exceptions.account_id -> directory_accounts.id`: `0` huérfanos
  - `users.role -> roles.name`: `0` huérfanos

### 3. Secuencias PostgreSQL (`MAX(id)` vs `last_value`)
- `roles`: `max=6`, `seq_last=6`
- `users`: `max=6`, `seq_last=6`
- `directory_sources`: `max=4`, `seq_last=4`
- `security_policies`: `max=5`, `seq_last=5`
- `directory_accounts`: `max=113`, `seq_last=113`
- `findings`: `max=273`, `seq_last=273`
- `ticket_history`: `max=10`, `seq_last=10`
- `security_exceptions`: `max=0`, `seq_last=uninitialized(next=1)`
- `audit_logs`: `max=143`, `seq_last=143`
- `chat_messages`: `max=42`, `seq_last=42`

*(Nota técnica: se ajustó [validate_supabase_migration.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/validate_supabase_migration.py) para interpretar correctamente `last_value = NULL` en secuencias de tablas con 0 filas como `security_exceptions`, donde `setval(..., 1, false)` deja el siguiente valor en `1`.)*

---

## D. Seguridad (sin exposición de credenciales)

- **Usuarios y contraseñas de demostración:** Los 6 usuarios RBAC (`admin`, `security`, `analyst`, `remediator`, `auditor`, `consultant`) están activos y conservan su rol y hash migrados, pero **6 de 6** siguen usando la contraseña inicial `'demo'`.
  - **Acción requerida antes de producción:** cambiar las contraseñas de todos los usuarios (especialmente `admin` / `Superadministrador`) antes de activar `ENV=production`, ya que `data_layer.seed_auxiliary_tables()` bloquea el arranque en producción si detecta contraseñas `'demo'`.
- **Permisos y RLS:** El usuario de conexión es `postgres`. Las **12 tablas** tienen Row Level Security (`RLS`) habilitado en `public` (bloqueando acceso no autorizado vía API pública PostgREST `anon`/`authenticated`), mientras que el backend FastAPI vía `postgres` opera con privilegios completos de propietario.
- **SSL:** El cliente SQLAlchemy exige `sslmode=require` hacia el Session Pooler de Supabase (`aws-1-us-east-2.pooler.supabase.com:5432`). Internamente entre el pooler Supavisor y PostgreSQL el enlace es local de red privada (`pg_stat_ssl` muestra el salto interno del pooler).
- **Variables de entorno:** `DATABASE_URL` permanece apuntando a SQLite local; `.env` y `backups/` continúan excluidos de Git.

---

## E. Veredicto final

**MIGRACIÓN EXITOSA Y VALIDADA**

Todas las **12 tablas** y **629 registros** (incluyendo las **113 identidades**, **273 hallazgos**, usuarios, roles, tickets, historial, bitácora y mensajes del chatbot) fueron migrados transaccionalmente a Supabase PostgreSQL con **0 errores**, **0 diferencias de contenido**, **0 huérfanos** y secuencias sincronizadas. El sistema queda listo para la etapa de activación controlada de `DATABASE_URL` cuando lo indiques.
