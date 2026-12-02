# Plan de Migración Segura SQLite -> Supabase PostgreSQL (CASO16 / OrphanHunter)

Este documento define el procedimiento paso a paso para migrar las **12 tablas** y **629 registros** desde `data/caso16.db` hacia Supabase PostgreSQL de forma **idempotente, verificable y reversible**, sin ejecutar `data_layer.init_db()` contra una base vacía.

---

## 1. Condiciones previas obligatorias

1. **Respaldo verificado:** `backups/caso16_pre_supabase.db` presente y `PRAGMA integrity_check` = `ok` en `data/caso16.db`.
2. **Conexión SSL validada:** `python test_supabase_connection.py` responde `SELECT 1 = 1` usando `.env`.
3. **Servicios detenidos durante el corte:** detener Uvicorn/FastAPI y Streamlit locales para evitar escrituras en SQLite durante la copia.
4. **`DATABASE_URL` aún apuntando a SQLite** hasta terminar la validación posterior.
5. **Exclusión en Git confirmada:** `.env` y `backups/` en `.gitignore` y sin archivos rastreados.

---

## 2. Orden de inserción según dependencias lógicas

Para preservar integridad referencial y evitar colisiones con `init_db()`:

1. `roles` (catálogo base RBAC, 6 filas)
2. `users` (depende lógicamente de `roles.name`, 6 filas)
3. `directory_sources` (catálogo AD/LDAP, 4 filas)
4. `security_policies` (umbrales R01–R06, 5 filas)
5. `directory_accounts` (113 identidades SharpHound)
6. `detection_runs` (17 corridas de detección, PK `VARCHAR(40)`)
7. `findings` (depende lógicamente de `directory_accounts.id`, 273 filas)
8. `tickets` (depende lógicamente de `findings.id`, 10 filas, PK `VARCHAR(30)`)
9. `ticket_history` (depende lógicamente de `tickets.id`, 10 filas)
10. `security_exceptions` (depende lógicamente de `directory_accounts.id`, 0 filas)
11. `audit_logs` (bitácora append-only, 143 filas)
12. `chat_messages` (historial chatbot SOC, 42 filas)

---

## 3. Estrategia para conservar IDs, relaciones y evitar duplicaciones de `init_db()`

1. **Crear el esquema sin `init_db()`:** el script de migración [scripts/migrate_sqlite_to_supabase.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/migrate_sqlite_to_supabase.py) construye un `MetaData` equivalente (o usa `sqlalchemy.MetaData` de `data_layer` sin invocar `init_db()` — nota: importar `data_layer` llama `init_db()` sobre `DB_URL` actual que es SQLite, **no** sobre Supabase, y el script crea tablas en Supabase con `metadata.create_all(pg_engine)`).
2. **Lectura en modo solo lectura de SQLite:** abre `file:data/caso16.db?mode=ro` (`uri=True`) para garantizar cero modificaciones al archivo local.
3. **Normalización de tipos:**
   - `Boolean`: `bool(val)`.
   - `DateTime(timezone=True)`: `datetime.fromisoformat(val)` con `tzinfo=timezone.utc`.
   - `Date`: `date.fromisoformat(val)`.
4. **Inserción idempotente (`ON CONFLICT DO NOTHING`):** usando `sqlalchemy.dialects.postgresql.insert(...).on_conflict_do_nothing(index_elements=["id"])` para todas las tablas, conservando exactamente los `id` originales (`1..113`, `1..273`, `TCK-2026-0001..0010`, etc.), contraseñas hash, fechas, bitácora y conversaciones.
5. **Sincronización de secuencias PostgreSQL:** tras insertar cada tabla con PK entera, ejecutar:
   ```sql
   SELECT setval(
       pg_get_serial_sequence('<table>', 'id'),
       COALESCE((SELECT MAX(id) FROM <table>), 1),
       (SELECT COUNT(*) > 0 FROM <table>)
   );
   ```
   Así el próximo `INSERT` desde FastAPI continuará en `MAX(id) + 1` (ej. `114` en `directory_accounts`, `274` en `findings`, `144` en `audit_logs`).
6. **Por qué `init_db()` no duplicará datos después:** cuando FastAPI arranque contra Supabase ya poblado:
   - `seed_auxiliary_tables` verifica existencia por `name`/`username`/`code` y omite los existentes.
   - `accounts` tiene `113 > 0`, por lo que `needs_scan = False` y no vuelve a sembrar ni ejecutar `run_detection()`.
   - `seed_tickets_from_findings` ve `t_count = 10 > 0` y retorna sin crear tickets nuevos.
   - *Nota:* si se despliega con `ENV=production`, cambiar antes las contraseñas demo en `users` para no activar el bloqueo de seguridad de `seed_auxiliary_tables`.

---

## 4. Procedimiento de ejecución (cuando decidas migrar)

1. **Dry-run (sin escribir en Supabase):**
   ```powershell
   python scripts/migrate_sqlite_to_supabase.py --dry-run
   ```
2. **Migración real (transaccional e idempotente):**
   ```powershell
   python scripts/migrate_sqlite_to_supabase.py --execute
   ```
3. **Validación posterior:**
   ```powershell
   python scripts/validate_supabase_migration.py
   ```
   Verifica:
   - Conteos exactos SQLite == Supabase en las 12 tablas.
   - 0 claves foráneas lógicas huérfanas en Supabase.
   - Coincidencia de `MAX(id)` y secuencias `last_value >= MAX(id)` en las 10 tablas con PK entera.
   - Muestras de registros (`users`, `directory_accounts`, `findings`, `tickets`, `audit_logs`, `chat_messages`).
4. **Cambio de `DATABASE_URL`:**
   - Actualizar `DATABASE_URL` en `.env` (con contraseña URL-encoded y `?sslmode=require`).
   - Iniciar FastAPI y probar endpoints (`/health`, `/api/accounts`, `/api/findings`, `/api/tickets`, `/api/audit`).

---

## 5. Procedimiento de reversión a SQLite

Si ocurre cualquier anomalía tras cambiar `DATABASE_URL`:

1. Detener FastAPI y Streamlit.
2. En `.env` (y en variables de entorno de Render/hosting si aplica), comentar o eliminar `DATABASE_URL` (o restaurar `sqlite:///./data/caso16.db`).
3. Si `data/caso16.db` llegó a recibir escrituras de prueba indeseadas, restaurar el respaldo verificado:
   ```powershell
   Copy-Item -Force backups/caso16_pre_supabase.db data/caso16.db
   ```
4. Verificar integridad local (`PRAGMA integrity_check` = `ok`) y reiniciar FastAPI sobre SQLite.
