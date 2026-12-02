# Auditoría de Esquema SQLite -> Supabase PostgreSQL (CASO16 / OrphanHunter)

**Fecha de auditoría:** 2026-12-02  
**Origen auditado (solo lectura):** [data/caso16.db](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data/caso16.db)  
**Definición ORM:** [data_layer.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data_layer.py) (SQLAlchemy 2.0 `MetaData`)  
**Veredicto de compatibilidad:** **COMPATIBLE** (sin desbordamientos `VARCHAR`, sin huérfanos referenciales y sin tipos `JSON` incompatibles; requiere conversión explícita de `Boolean` y `DateTime`/`Date` al migrar y sincronización de secuencias PostgreSQL).

---

## 1. Inventario de tablas y conteos reales

| # | Tabla | Conteo actual | Tipo PK | `MAX(id)` | Índices / Restricciones únicas en SQLite |
|---:|---|---:|---|---:|---|
| 1 | `roles` | 6 | `INTEGER` | 6 | `UNIQUE(name)` |
| 2 | `users` | 6 | `INTEGER` | 6 | `UNIQUE(username)`, `UNIQUE(email)` |
| 3 | `directory_sources` | 4 | `INTEGER` | 4 | `UNIQUE(name)` |
| 4 | `security_policies` | 5 | `INTEGER` | 5 | `UNIQUE(code)` |
| 5 | `directory_accounts` | 113 | `INTEGER` | 113 | `UNIQUE(external_id)` |
| 6 | `detection_runs` | 17 | `VARCHAR(40)` | N/A | `PK(id)` |
| 7 | `findings` | 273 | `INTEGER` | 273 | `PK(id)` |
| 8 | `tickets` | 10 | `VARCHAR(30)` | N/A | `PK(id)` |
| 9 | `ticket_history` | 10 | `INTEGER` | 10 | `PK(id)` |
| 10 | `security_exceptions` | 0 | `INTEGER` | 0 | `PK(id)` |
| 11 | `audit_logs` | 143 | `INTEGER` | 143 | `PK(id)` |
| 12 | `chat_messages` | 42 | `INTEGER` | 42 | `PK(id)` |

**Total de registros auditados:** **629 filas** distribuidas en **12 tablas**.

---

## 2. Comparación de esquema SQLite vs SQLAlchemy (`data_layer.py`)

Todas las tablas de `data/caso16.db` coinciden con las 12 tablas definidas en `data_layer.metadata`:

1. **`directory_accounts` (17 columnas):** `id`, `external_id (VARCHAR(120) UNIQUE)`, `username (VARCHAR(120))`, `display_name (VARCHAR(180))`, `email (VARCHAR(180) NULL)`, `account_type (VARCHAR(30))`, `source (VARCHAR(80))`, `active (BOOLEAN)`, `is_admin (BOOLEAN)`, `justification_verified (BOOLEAN)`, `is_duplicate (BOOLEAN)`, `password_never_expires (BOOLEAN)`, `privileged_roles (TEXT)`, `last_activity (DATE NULL)`, `review_at (DATE NULL)`, `risk_score (INTEGER)`, `created_at (DATETIME)`.
2. **`findings` (13 columnas):** `id`, `account_id (INTEGER)`, `rule_id (VARCHAR(10))`, `title (VARCHAR(240))`, `severity (VARCHAR(20))`, `evidence_state (VARCHAR(30))`, `status (VARCHAR(30))`, `rationale (TEXT)`, `evidence (TEXT)`, `risk_score (INTEGER)`, `owner (VARCHAR(160) NULL)`, `created_at (DATETIME)`, `updated_at (DATETIME)`.
3. **`detection_runs` (8 columnas):** `id (VARCHAR(40) PK)`, `source (VARCHAR(80))`, `mode (VARCHAR(30))`, `status (VARCHAR(30))`, `accounts_processed (INTEGER)`, `findings_created (INTEGER)`, `started_at (DATETIME)`, `finished_at (DATETIME NULL)`.
4. **`audit_logs` (11 columnas):** En `data_layer.py` el orden es `id, actor, role, action, resource, result, details, ip_address, session_id, module_name, occurred_at`. En SQLite, `ip_address (DEFAULT '127.0.0.1')`, `session_id` y `module_name` aparecen al final porque se agregaron con `ALTER TABLE` en caliente. **Impacto:** ninguno si se inserta usando nombres de columna explícitos.
5. **`users` (8 columnas):** `id`, `username (VARCHAR(120) UNIQUE)`, `email (VARCHAR(180) UNIQUE)`, `hashed_password (VARCHAR(255))`, `full_name (VARCHAR(180))`, `role (VARCHAR(80))`, `active (BOOLEAN)`, `created_at (DATETIME)`.
6. **`roles` (5 columnas):** `id`, `name (VARCHAR(80) UNIQUE)`, `description (VARCHAR(255))`, `permissions (TEXT)`, `created_at (DATETIME)`.
7. **`tickets` (11 columnas):** `id (VARCHAR(30) PK)`, `finding_id (INTEGER NULL)`, `title (VARCHAR(240))`, `description (TEXT)`, `status (VARCHAR(30))`, `priority (VARCHAR(20))`, `owner (VARCHAR(160) NULL)`, `sla_due_date (DATE)`, `resolution_notes (TEXT NULL)`, `created_at (DATETIME)`, `updated_at (DATETIME)`.
8. **`ticket_history` (6 columnas):** `id`, `ticket_id (VARCHAR(30))`, `actor (VARCHAR(160))`, `action (VARCHAR(100))`, `details (TEXT)`, `created_at (DATETIME)`.
9. **`directory_sources` (9 columnas):** `id`, `name (VARCHAR(100) UNIQUE)`, `domain (VARCHAR(120))`, `server_url (VARCHAR(200))`, `use_tls (BOOLEAN)`, `status (VARCHAR(30))`, `accounts_count (INTEGER)`, `last_sync_at (DATETIME)`, `created_at (DATETIME)`.
10. **`security_policies` (8 columnas):** `id`, `code (VARCHAR(40) UNIQUE)`, `name (VARCHAR(180))`, `description (TEXT)`, `threshold_value (INTEGER)`, `unit (VARCHAR(30))`, `is_active (BOOLEAN)`, `updated_at (DATETIME)`.
11. **`security_exceptions` (8 columnas):** `id`, `account_id (INTEGER)`, `rule_id (VARCHAR(10))`, `justification (TEXT)`, `approved_by (VARCHAR(160))`, `expires_at (DATE)`, `status (VARCHAR(20))`, `created_at (DATETIME)`.
12. **`chat_messages` (10 columnas):** `id`, `actor (VARCHAR(160))`, `role (VARCHAR(80))`, `channel (VARCHAR(20))`, `lang (VARCHAR(10))`, `sender (VARCHAR(20))`, `message (TEXT)`, `action (VARCHAR(50) NULL)`, `provider (VARCHAR(60) NULL)`, `created_at (DATETIME)`.

---

## 3. Relaciones e integridad referencial

Ni `data_layer.py` ni SQLite declaran restricciones físicas `FOREIGN KEY` (`PRAGMA foreign_key_list` vacío en las 12 tablas); todas las relaciones son **lógicas**, mantenidas por la aplicación:

| Relación lógica | Huérfanos detectados |
|---|---:|
| `findings.account_id` -> `directory_accounts.id` | **0** |
| `tickets.finding_id` (no nulo) -> `findings.id` | **0** |
| `ticket_history.ticket_id` -> `tickets.id` | **0** |
| `security_exceptions.account_id` -> `directory_accounts.id` | **0** |
| `users.role` -> `roles.name` | **0** |

- `audit_logs.actor` y `chat_messages.actor` almacenan texto de actor (`system`, `admin@demo.local`, etc.) sin dependencia física.

---

## 4. Incompatibilidades y riesgos detectados para PostgreSQL

1. **`BOOLEAN` almacenado como `0`/`1` en SQLite:**
   - Columnas afectadas: `directory_accounts` (`active`, `is_admin`, `justification_verified`, `is_duplicate`, `password_never_expires`), `users.active`, `directory_sources.use_tls`, `security_policies.is_active`.
   - **Solución:** convertir explícitamente `bool(val)` al leer de SQLite antes de insertar en PostgreSQL.
2. **`DateTime(timezone=True)` guardado como texto ISO naive en SQLite:**
   - Ejemplo observado: `'2026-11-05 01:01:44.428050'`.
   - PostgreSQL usa `TIMESTAMP WITH TIME ZONE`.
   - **Solución:** parsear con `datetime.fromisoformat(...)` y asignar `tzinfo=timezone.utc` cuando `tzinfo is None`.
3. **`DATE` guardado como texto ISO (`YYYY-MM-DD`) en SQLite:**
   - Columnas: `directory_accounts.last_activity`, `directory_accounts.review_at`, `tickets.sla_due_date`, `security_exceptions.expires_at`.
   - **Solución:** parsear con `date.fromisoformat(...)` respetando `None`.
4. **`JSON`:** No existen columnas tipo `JSON` en ninguna de las 12 tablas (`privileged_roles` y `roles.permissions` son `TEXT`).
5. **Longitudes `VARCHAR(N)`:** SQLite no trunca cadenas largas, PostgreSQL sí. Se verificó `MAX(LENGTH(col))` en todas las columnas `String(N)` de las 12 tablas: **0 desbordamientos**.
6. **Secuencias de autoincremento en PostgreSQL:**
   - Al insertar explícitamente los `id` existentes (`1..113`, `1..273`, etc.), PostgreSQL **no** avanza automáticamente la secuencia `SERIAL`/`IDENTITY`. Si no se resetean, el primer `INSERT` nuevo desde FastAPI fallará con `UniqueViolation` (`duplicate key value violates unique constraint`).
   - **Solución:** ejecutar `SELECT setval(pg_get_serial_sequence('<table>', 'id'), COALESCE((SELECT MAX(id) FROM <table>), 1), (SELECT COUNT(*) > 0 FROM <table>));` para las 10 tablas con `id` entero.
7. **Comportamiento de `data_layer.init_db()`:**
   - Al importar `data_layer.py` (por ejemplo al iniciar `main.py`), `init_db()` ejecuta `metadata.create_all(engine)`, `seed_auxiliary_tables(conn)`, y si `directory_accounts` está vacía, inserta las 113 cuentas, ejecuta `run_detection()` (creando nuevos `detection_runs` y `findings`) y llama `seed_tickets_from_findings()`.
   - **Riesgo:** si se arranca FastAPI contra un Supabase vacío antes de migrar, `init_db()` generará datos nuevos con fechas/IDs nuevos en lugar de conservar el historial real.
   - **Riesgo en `ENV=production`:** `seed_auxiliary_tables` lanza `RuntimeError('Producción bloqueada: cambie las contraseñas demo existentes')` si alguna cuenta en `users` conserva la contraseña `'demo'` cuando `ENV=production`.
8. **Exclusión en Git:**
   - Verificado con `git check-ignore -v .env backups/` y `git ls-files .env backups/`: tanto `.env` (línea 4 de `.gitignore`) como `backups/` (línea 14 de `.gitignore`) están excluidos y **no** están rastreados en Git.
