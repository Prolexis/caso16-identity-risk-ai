# Informe de Ejecución Dry-Run: Migración SQLite -> Supabase PostgreSQL (Paso 12)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Objetivo:** Verificar servicios, integridad de SQLite, respaldo, seguridad de los scripts y ejecución no destructiva de `--dry-run`.

---

## A. Estado inicial

- **Servicios encontrados:**
  - `b1f69736-b029-4bf3-92c4-9599b636f902/task-850` (`PID 21112`): `python -m uvicorn main:app --host 127.0.0.1 --port 8002` (backend FastAPI local conectado a SQLite).
  - `b1f69736-b029-4bf3-92c4-9599b636f902/task-854`: `cd frontend; npx vite --port 5174 --host` (servidor de desarrollo frontend, sin escritura en SQLite).
  - Streamlit: sin procesos activos.
- **Servicios detenidos:**
  - Se detuvo únicamente `task-850` (`uvicorn main:app` en puerto `8002`, `PID 21112`) para evitar escrituras concurrentes sobre `data/caso16.db`.
  - No se detuvieron procesos ajenos ni servicios de producción.
- **Base SQLite utilizada:** [data/caso16.db](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data/caso16.db)
  - `PRAGMA integrity_check`: `ok`
  - Tamaño: `262,144` bytes (`mtime`: `2026-12-02T15:28:43`)
  - `SHA-256` antes y después del dry-run: `9709c25d3dcf8332958245539d59a66ff9d2d2f3d2d21dc255bd526d4ba387a2` (sin cambios).
  - Tablas: **12** | Total de registros: **629** | Identidades: **113** | Hallazgos: **273** | Relaciones huérfanas: **0**.

---

## B. Respaldo

- **Archivo:** `backups/caso16_pre_supabase.db`
- **Existencia:** Sí (`262,144` bytes).
- **Integridad (`PRAGMA integrity_check`):** `ok`.
- **Fecha de modificación:** `2026-12-02T16:05:46` (posterior a la última modificación de `data/caso16.db` a las `15:28:43`).
- **Conteos:** 12 tablas, 629 registros totales, 113 identidades, 273 hallazgos, 0 huérfanos.
- **Comparación fila por fila (`ROW_DIFFS`):** `[]` (0 diferencias respecto a `data/caso16.db`).
- **Necesidad de actualización:** **No requerida**, el respaldo existente contiene exactamente los mismos registros que la base actual.
- **Exclusión en Git:** `backups/` y `.env` excluidos en [.gitignore](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/.gitignore) y sin archivos rastreados.

---

## C. Auditoría del script

Se inspeccionaron [migration_common.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/migration_common.py), [migrate_sqlite_to_supabase.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/migrate_sqlite_to_supabase.py), [validate_supabase_migration.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/validate_supabase_migration.py) y [supabase_config.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/supabase_config.py):

- **Efectos secundarios de importación:** Ninguno. No importan `data_layer.py`, no invocan `init_db()`, no abren conexiones en tiempo de importación y solo cargan `.env` mediante `load_dotenv(..., override=False)`.
- **Operaciones permitidas en `--dry-run`:**
  - Apertura de `data/caso16.db` en modo solo lectura estricto (`file:<ruta>?mode=ro`, `uri=True`).
  - Ejecución de `PRAGMA integrity_check`.
  - Lectura por nombre explícito de columna (`SELECT "col1", ... FROM "<table>"`) en las 12 tablas según `INSERT_ORDER`.
  - Conversión en memoria (`coerce_value`) de `Boolean` (`bool`), `DateTime(timezone=True)` (UTC) y `Date`.
- **Operaciones prohibidas garantizadas en `--dry-run`:**
  - Separación explícita mediante `add_mutually_exclusive_group(required=True)` (`--dry-run` vs `--execute`).
  - En `--dry-run`, la función `run_migration()` retorna `0` antes de llamar a `create_supabase_test_engine()`, `metadata.create_all()`, `pg_insert(...).on_conflict_do_nothing()` y `sync_postgres_sequence()`.
  - No ejecuta DDL, DML, `init_db()`, `DROP`, cambios a `DATABASE_URL` ni impresión de credenciales.
- **Riesgos identificados:**
  - El modo `--dry-run` no consulta las tablas de destino en Supabase; por lo tanto, valida lectura y coerción de origen, pero no descarta por sí mismo conflictos previos en Supabase (estos se manejan en `--execute` mediante `ON CONFLICT (id) DO NOTHING` y se verifican después con `validate_supabase_migration.py`).
  - En tablas con restricciones `UNIQUE` adicionales al `id` (`roles.name`, `users.username`, `users.email`, `directory_sources.name`, `security_policies.code`, `directory_accounts.external_id`), si Supabase ya tuviera filas previas con distinto `id` y mismo valor único, `on_conflict_do_nothing(index_elements=["id"])` no cubriría ese conflicto secundario; por ello Supabase debe estar limpio antes de ejecutar `--execute`.
- **Correcciones realizadas:** Ninguna necesaria; los scripts cumplieron con seguridad de solo lectura en `--dry-run`.

---

## D. Resultado del dry-run

- **Comando ejecutado:** `python scripts/migrate_sqlite_to_supabase.py --dry-run`
- **Estado de finalización:** Código de salida `0` (sin errores ni advertencias).
- **Tablas procesadas y registros evaluados (12 tablas, 629 filas):**

| Orden | Tabla | Filas evaluadas |
|---:|---|---:|
| 1 | `roles` | 6 |
| 2 | `users` | 6 |
| 3 | `directory_sources` | 4 |
| 4 | `security_policies` | 5 |
| 5 | `directory_accounts` | 113 |
| 6 | `detection_runs` | 17 |
| 7 | `findings` | 273 |
| 8 | `tickets` | 10 |
| 9 | `ticket_history` | 10 |
| 10 | `security_exceptions` | 0 |
| 11 | `audit_logs` | 143 |
| 12 | `chat_messages` | 42 |
| **Total** | **12 tablas** | **629 filas** |

- **Salida literal de terminal:**
```text
=== RESUMEN DE LECTURA SQLITE (SOLO LECTURA) ===
  roles: 6 filas
  users: 6 filas
  directory_sources: 4 filas
  security_policies: 5 filas
  directory_accounts: 113 filas
  detection_runs: 17 filas
  findings: 273 filas
  tickets: 10 filas
  ticket_history: 10 filas
  security_exceptions: 0 filas
  audit_logs: 143 filas
  chat_messages: 42 filas

[DRY-RUN] No se realizaron cambios en Supabase PostgreSQL.
```

---

## E. Veredicto

**APTO CON OBSERVACIONES**

**Justificación con evidencias:**
1. La base local `data/caso16.db` pasó `PRAGMA integrity_check` (`ok`), conserva intactos sus 629 registros (113 identidades, 273 hallazgos, 0 huérfanos) y mantuvo idéntico su `SHA-256` tras el dry-run.
2. El respaldo `backups/caso16_pre_supabase.db` está íntegro (`ok`) y tiene exactamente las mismas filas (`ROW_DIFFS: []`).
3. El script `--dry-run` procesó las 12 tablas en orden de dependencias con conversión de tipos y finalizó con código `0` sin realizar escrituras.
4. **Observación:** el modo `--dry-run` no consulta las tablas de destino en Supabase; se debe confirmar que Supabase no tenga tablas/filas previas conflictivas antes de lanzar `--execute`.

---

## F. Próximo paso

Antes de ejecutar la migración real (`python scripts/migrate_sqlite_to_supabase.py --execute`):
1. Confirmar en Supabase que no existan tablas previas con datos parciales o `id` desfasados respecto a SQLite.
2. Mantener detenido Uvicorn/FastAPI local y conservar `DATABASE_URL` apuntando a SQLite hasta completar la validación.
3. Ejecutar `python scripts/migrate_sqlite_to_supabase.py --execute` y luego `python scripts/validate_supabase_migration.py`.
4. Solo cuando `validate_supabase_migration.py` reporte `EXITOSA (0 errores)`, actualizar `DATABASE_URL` hacia Supabase y reiniciar FastAPI.
