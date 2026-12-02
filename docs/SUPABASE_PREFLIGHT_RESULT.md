# Resultado de Inspección Previa (Preflight) en Supabase PostgreSQL (Paso 13)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Modo de inspección:** Solo lectura (sin DDL, sin DML, sin `init_db()` ni cambios en `DATABASE_URL`)

---

## 1. Conexión verificada

- **Prueba ejecutada:** `SELECT 1` mediante [supabase_config.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/supabase_config.py) (`sslmode=require`, credenciales leídas desde `.env` sin impresión de secretos).
- **Resultado:** `SELECT 1 = 1`.
- **Base de destino:** `postgres`.
- **Motor PostgreSQL:** `PostgreSQL 17.12 on aarch64-unknown-linux-gnu, compiled by gcc (GCC) 15.2.0, 64-bit`.

---

## 2. Tablas, secuencias e índices existentes en Supabase (`public`)

Consultas ejecutadas sobre `pg_tables`, `pg_sequences` y `pg_indexes` para `schemaname = 'public'`:

- **Tablas en `public` (`PUBLIC_TABLES`):** `0` (`[]`).
- **Secuencias en `public` (`PUBLIC_SEQUENCES`):** `0` (`[]`).
- **Índices en `public` (`PUBLIC_INDEXES`):** `0` (`[]`).
- **Tablas de CASO16 existentes:** `0` de `12` (`roles`, `users`, `directory_sources`, `security_policies`, `directory_accounts`, `detection_runs`, `findings`, `tickets`, `ticket_history`, `security_exceptions`, `audit_logs`, `chat_messages`).
- **Otros objetos en `public`:** `0` (los objetos internos administrados por Supabase residen en esquemas propios como `auth`, `storage`, `extensions`, etc., fuera de `public`).

---

## 3. Conteos actuales y conflictos encontrados

- **Conteos en Supabase (`public`):** `0` tablas, `0` registros.
- **Conflictos de identificadores o restricciones `UNIQUE`:** **Ninguno (0)**.
- **Evaluación de `ON CONFLICT DO NOTHING`:**
  - En una base `public` vacía, `metadata.create_all(pg_engine)` creará exactamente las 12 tablas de CASO16 sin colisionar con objetos existentes ni tocar esquemas internos de Supabase.
  - La primera ejecución de `--execute` insertará las 629 filas sin omisiones silenciosas.
  - Si `--execute` se re-ejecutara posteriormente, `ON CONFLICT (id) DO NOTHING` garantizará idempotencia sin duplicar filas por `id`.

---

## 4. Compatibilidad y comparación con SQLite

| Origen / Destino | Integridad | Tablas | Registros totales | Identidades | Hallazgos |
|---|---|---:|---:|---:|---:|
| SQLite actual ([data/caso16.db](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data/caso16.db)) | `ok` | 12 | 629 | 113 | 273 |
| Respaldo (`backups/caso16_pre_supabase.db`) | `ok` | 12 | 629 | 113 | 273 |
| Supabase (`public`) | Conectado (`SELECT 1 = 1`) | 0 | 0 | 0 | 0 |

- **Compatibilidad de esquema:** Total entre SQLAlchemy 2.0 (`PostgreSQL 17.12`) y las definiciones de [migration_common.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/scripts/migration_common.py) / [data_layer.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data_layer.py) (incluyendo conversión de `Boolean`, `DateTime(timezone=True)` UTC, `Date` y reseteo de secuencias `SERIAL`).

---

## 5. Riesgos residuales

1. **Secuencias post-migración:** se mitigarán automáticamente dentro de `migrate_sqlite_to_supabase.py --execute` mediante `setval(pg_get_serial_sequence(...), ...)` y se verificarán en `validate_supabase_migration.py`.
2. **Arranque posterior con `ENV=production`:** recordar cambiar las contraseñas demo de `users` antes de activar `ENV=production` para evitar el bloqueo de seguridad de `data_layer.seed_auxiliary_tables()`.

---

## 6. Veredicto final

**APTO PARA EJECUTAR MIGRACIÓN REAL**

El esquema `public` de Supabase PostgreSQL (`17.12`) está completamente vacío, la conexión SSL responde `SELECT 1 = 1`, no existen tablas ni datos previos que puedan generar conflictos o sobrescrituras, y tanto `data/caso16.db` como `backups/caso16_pre_supabase.db` permanecen íntegros (`ok`, 12 tablas, 629 registros). Podemos continuar con la migración real cuando lo indiques.
