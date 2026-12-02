# Guía de Conexión y Migración Segura a Supabase PostgreSQL (CASO16 / OrphanHunter)

Esta guía documenta cómo verificar la conexión aislada a Supabase PostgreSQL y cómo activar posteriormente `DATABASE_URL` sin perder las 113 identidades ni los 273 hallazgos actuales.

---

## 1. Estado actual del backend

- **Conexión activa:** [data_layer.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/data_layer.py) usa `DATABASE_URL` si está definida; de lo contrario, usa `sqlite:///./data/caso16.db`.
- **Tablas locales actuales (12):**
  `audit_logs`, `chat_messages`, `detection_runs`, `directory_accounts`, `directory_sources`, `findings`, `roles`, `security_exceptions`, `security_policies`, `ticket_history`, `tickets`, `users`.
- **Comportamiento importante:** Al importar `data_layer.py`, se ejecuta `init_db()`, que crea tablas si no existen y ejecuta el seeding inicial si `directory_accounts` está vacía. Por ello, **no** se debe cambiar `DATABASE_URL` hasta haber verificado la conexión y planificado la migración.

---

## 2. Paso 1 — Probar la conexión aislada (`SELECT 1`)

1. Abre el archivo privado `.env` (excluido de Git en `.gitignore`).
2. Completa únicamente las credenciales del **Session pooler** de Supabase:
   ```dotenv
   SUPABASE_DB_HOST=aws-1-us-east-2.pooler.supabase.com
   SUPABASE_DB_PORT=5432
   SUPABASE_DB_NAME=postgres
   SUPABASE_DB_USER=postgres.<tu_project_ref>
   SUPABASE_DB_PASSWORD=<tu_contraseña>
   SUPABASE_SSLMODE=require
   ```
   > **Nota sobre caracteres especiales:** [supabase_config.py](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/supabase_config.py) codifica automáticamente el usuario y la contraseña con `urllib.parse.quote_plus`, por lo que puedes escribir tu contraseña tal cual en `SUPABASE_DB_PASSWORD` aunque contenga `@`, `#`, `:`, `/`, `%`, etc.
3. Ejecuta la prueba aislada (no modifica tablas ni datos):
   ```powershell
   python test_supabase_connection.py
   ```
4. Resultado esperado:
   ```text
   [OK] Conexion verificada con Supabase PostgreSQL (SELECT 1 = 1) en aws-1-us-east-2.pooler.supabase.com:5432/postgres (sslmode=require).
   ```

---

## 3. Paso 2 — Activar Supabase posteriormente mediante `DATABASE_URL`

Cuando estés listo para cambiar el backend de SQLite a Supabase PostgreSQL:

1. Construye la cadena `DATABASE_URL` con la contraseña **URL-encoded** (si tiene caracteres especiales) y `sslmode=require`:
   ```dotenv
   DATABASE_URL=postgresql+psycopg2://<USUARIO_URL_ENCODED>:<PASSWORD_URL_ENCODED>@aws-1-us-east-2.pooler.supabase.com:5432/postgres?sslmode=require
   ```
   > Puedes generar la URL codificada de forma segura sin exponerla usando Python localmente:
   > `python -c "from supabase_config import build_supabase_sqlalchemy_url; print('URL lista:', bool(build_supabase_sqlalchemy_url()))"`
2. En **Render** (FastAPI) y **Streamlit Cloud** (si aplica acceso directo), configura `DATABASE_URL` en las variables de entorno privadas del panel de hosting (nunca en GitHub).
3. Al iniciar el backend por primera vez contra una base Supabase vacía:
   - `data_layer.init_db()` creará las 12 tablas automáticamente en PostgreSQL y ejecutará el seed base (usuarios RBAC, políticas, reglas y las 113 cuentas de `sharphound_sample.json` + 273 hallazgos si la tabla `directory_accounts` está vacía).
4. **Si deseas conservar datos modificados/personalizados de tu SQLite local** (por ejemplo tickets creados manualmente, bitácora histórica o cambios de estado):
   - Realiza primero un respaldo de `data/caso16.db`.
   - Migra los registros de SQLite a PostgreSQL respetando el orden de llaves foráneas (`roles` -> `users` -> `directory_sources` -> `directory_accounts` -> `detection_runs` -> `findings` -> `tickets` -> `ticket_history` -> `security_policies` -> `security_exceptions` -> `audit_logs` -> `chat_messages`), o usa un script de exportación/importación antes de abrir tráfico en producción.

---

## 4. Seguridad (GitHub)

- `.env` está listado en `.gitignore`.
- `.env.example` contiene solo nombres de variables y valores no sensibles (`host`, `port`, `db`, `sslmode=require`).
- Nunca pegues `DATABASE_URL`, `SUPABASE_DB_USER` o `SUPABASE_DB_PASSWORD` en código fuente, commits ni capturas públicas.
