# Endurecimiento PostgreSQL: Rol de Mínimos Privilegios y RLS (Paso 19)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Motor:** Supabase PostgreSQL `17.12` (Session Pooler `aws-1-us-east-2.pooler.supabase.com:5432`, `sslmode=require`)

---

## 1. Rol creado

- **Nombre en PostgreSQL:** `caso16_app`
- **Usuario en Session Pooler:** `caso16_app.<PROJECT_REF>` (credenciales guardadas exclusivamente en `.env` privado bajo `CASO16_APP_DB_USER` y `CASO16_APP_DB_PASSWORD`, excluido de Git).
- **Atributos verificados en `pg_roles`:**
  - `LOGIN`: `True`
  - `NOSUPERUSER` (`rolsuper`): `False`
  - `NOCREATEDB` (`rolcreatedb`): `False`
  - `NOCREATEROLE` (`rolcreaterole`): `False`
  - `NOBYPASSRLS` (`rolbypassrls`): `False`
  - `NOREPLICATION`: `True`
  - `has_schema_privilege('caso16_app', 'public', 'CREATE')`: `False`

---

## 2. Privilegios concedidos (Mínimos Privilegios)

- **Esquema `public`:** únicamente `USAGE` (sin `CREATE`).
- **Tablas de CASO16 (12):**

| Tabla | Privilegios concedidos a `caso16_app` |
|---|---|
| `roles` | `SELECT` |
| `directory_sources` | `SELECT` |
| `audit_logs` | `SELECT, INSERT` *(append-only; sin `UPDATE` ni `DELETE`)* |
| `chat_messages` | `SELECT, INSERT` |
| `ticket_history` | `SELECT, INSERT` |
| `security_policies` | `SELECT, UPDATE` |
| `users` | `SELECT, INSERT, UPDATE` |
| `directory_accounts` | `SELECT, INSERT, UPDATE` |
| `detection_runs` | `SELECT, INSERT, UPDATE` |
| `findings` | `SELECT, INSERT, UPDATE` |
| `tickets` | `SELECT, INSERT, UPDATE` |
| `security_exceptions` | `SELECT, INSERT, UPDATE, DELETE` |

- **Secuencias (`USAGE, SELECT`):** `audit_logs_id_seq`, `chat_messages_id_seq`, `directory_accounts_id_seq`, `directory_sources_id_seq`, `findings_id_seq`, `roles_id_seq`, `security_exceptions_id_seq`, `security_policies_id_seq`, `ticket_history_id_seq`, `users_id_seq`.
- **Ajuste seguro en [data_layer.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data_layer.py):** `init_db()` ahora inspecciona las columnas existentes de `audit_logs` mediante `inspect(engine).get_columns("audit_logs")` antes de intentar `ALTER TABLE`, evitando intentos de DDL innecesarios bajo `caso16_app`.

---

## 3. Políticas RLS aplicadas

- **RLS habilitado:** `12` de `12` tablas (`LIVE_RLS_ENABLED_TABLES: 12`).
- **Políticas creadas (`29` políticas explícitas `TO caso16_app`):** alineadas exactamente con los verbos autorizados por tabla (`FOR SELECT`, `FOR INSERT`, `FOR UPDATE`, `FOR DELETE`).
- **Políticas públicas/anónimas:** `0` políticas para `PUBLIC`, `anon` o `authenticated` (`LIVE_PUBLIC_ANON_AUTH_POLICIES: 0`), evitando exposición vía API pública PostgREST de Supabase.
- **Nota de arquitectura:** el control de permisos por usuario final sigue aplicándose en el **RBAC de FastAPI** mediante JWT (`security.py` + `main.py`).

---

## 4. Resultado de conexión mediante Session Pooler

- **Host:** `aws-1-us-east-2.pooler.supabase.com:5432` (`postgres`, `sslmode=require`)
- **Verificación:** `SELECT 1` = `1`, `current_user` = `caso16_app` (tanto en prueba aislada como en el backend activo en `8002`).

---

## 5. Pruebas SQL permitidas y denegadas

- **Permitida (reversible con rollback):** `INSERT` + `SELECT` en `security_exceptions` -> `APP_INSERT_ROLLBACK_OK: 1` (revertida con `trans.rollback()`).
- **Denegadas (bloqueadas por PostgreSQL `ProgrammingError`):**
  - `CREATE TABLE public._forbidden_test (id int)` -> **BLOQUEADA**
  - `DELETE FROM public.audit_logs WHERE id = -1` -> **BLOQUEADA**
  - `UPDATE public.audit_logs SET action = 'x' WHERE id = -1` -> **BLOQUEADA**
  - `SELECT COUNT(*) FROM auth.users` -> **BLOQUEADA**

---

## 6. Pruebas funcionales FastAPI (aislada en `8003` y activa en `8002`)

- **Instancia aislada (`8003`) como `caso16_app`:** `200 OK` en `/api/v1/health/system`, `/dashboard`, `/accounts`, `/findings`, `/users`, `/roles`, `/tickets`, `/audit`, `/policies`, `/directories`, `/chat/history`, `/reports/export`; y `403` en RBAC (`consultant` intentando `PATCH /policies/1`).
- **Instancia activa (`8002`, `task-1238`) como `caso16_app`:**
  - `LIVE_HEALTH`: `200`, `postgresql`, `accounts=113`, `findings=273`, `users=6`.
  - `LIVE_CURRENT_USER`: `caso16_app`.
  - `LIVE_GET` en `/dashboard`, `/accounts`, `/findings`, `/tickets`, `/audit`: `200 OK`.
  - `LIVE_RBAC_DENIED`: `403`.
  - `LIVE_SEQ_USAGE_PRIV`: `True`.

---

## 7. Estado final de `DATABASE_URL` y separación de credenciales

- `DATABASE_URL` en `.env` apunta ahora a `caso16_app.<PROJECT_REF>` con `sslmode=require` (`ENV_URL_USES_CASO16_APP: True`).
- Las credenciales administrativas `postgres` (`SUPABASE_DB_USER` / `SUPABASE_DB_PASSWORD`) permanecen separadas exclusivamente para administración/migraciones.

---

## 8. Estado de los 12 módulos/tablas

Las **12 tablas** permanecen operativas bajo RLS y `caso16_app`, conservando intactas las **113 identidades**, **273 hallazgos**, **6 usuarios RBAC** y **6 roles**.

---

## 9. Riesgos pendientes para producción pública

1. **Almacenamiento JWT en frontend (`localStorage`):** recomendado migrar a cookies `HttpOnly` + `Secure` + `SameSite` + CSRF antes de producción.
2. **Rate limiting en `/api/v1/auth/login` y revocación individual (`token_version`/`jti`).**
3. **CORS estricto:** configurar `ALLOWED_ORIGINS` únicamente con los dominios HTTPS de Vercel/Streamlit en producción.

---

## 10. Procedimiento de reversión

Si fuera necesario revertir temporalmente la conexión de aplicación:
1. Detener FastAPI (`task-1238`).
2. Restaurar en `.env` `DATABASE_URL` usando las credenciales administrativas `SUPABASE_DB_USER`/`SUPABASE_DB_PASSWORD` (o `sqlite:///./data/caso16.db` si se vuelve a SQLite local).
3. Reiniciar FastAPI.

---

## Veredicto final

**CONFIGURACIÓN SEGURA Y VALIDADA**

CASO16 / OrphanHunter opera localmente en `http://127.0.0.1:8002` conectado a Supabase PostgreSQL mediante el rol dedicado de mínimos privilegios `caso16_app` con RLS habilitado en las 12 tablas y sin exposición pública ni privilegios administrativos en tiempo de ejecución.
