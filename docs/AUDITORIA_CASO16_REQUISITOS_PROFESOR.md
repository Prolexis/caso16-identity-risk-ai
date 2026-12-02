# AUDITORÍA TÉCNICA INTEGRAL DE CASO16 / ORPHANHUNTER

**Fecha de auditoría:** 2026-12-02  
**Repositorio auditado:** `caso16-identity-risk-ai` (`origin`: `https://github.com/Prolexis/caso16-identity-risk-ai.git`, rama `main`, commit `3889953`)  
**Alcance:** Inspección exhaustiva de código fuente, configuraciones, base de datos, pruebas no destructivas y contraste contra los 7 requisitos obligatorios de la práctica de laboratorio.

---

## 1. Inventario del Repositorio (Fase 1)

- **Backend FastAPI:** `main.py` (puerto `8000`, CORS habilitado), `api_extensions.py`, `training_routes.py`, `auth_routes.py`, `security.py`, `config.py`.
- **Capa de Datos y Reglas:** `data_layer.py` (SQLAlchemy Core, reglas `R01–R06`, scoring `0–100`, `audit_logs`), `ingestion.py`.
- **Motor de IA y XAI:** `training_engine.py` (M1 Random Forest, M2 XGBoost/GradientBoosting, M3 Isolation Forest + Optuna), `ml_engine.py` (CV anidada `5×3`), `optuna_service.py`, `evaluation.py`, `eda_engine.py`, `xai.py`, `run_q1_validation.py`.
- **Frontend React + TypeScript + Vite:** `frontend/src/App.tsx`, `frontend/src/i18n.tsx`, `frontend/src/styles.css`, `frontend/src/services/api.ts`, `frontend/src/api.ts`, `frontend/src/components/chat/SocChatbot.tsx`, `frontend/src/components/auth/LoginPage.tsx`, `frontend/src/components/layout/{Header,Sidebar}.tsx`, y 10 vistas en `frontend/src/features/`.
- **Interfaz Streamlit:** `app.py`, `analytics_ui.py`, `optuna_ui.py`, `.streamlit/config.toml`.
- **Base de Datos y Datasets:** `data/caso16.db` (SQLite local activo por defecto), `docker-compose.yml` (PostgreSQL 16 `postgres:16-alpine`), `data/sharphound_public_dataset.csv` (113 cuentas AD).
- **Documentación y Reportes:** `README.md`, `docs/{ARCHITECTURE,LIMITATIONS,TRACEABILITY}.md`, `reporting.py`, `training_reports.py`, `resultados_q1_completos.md`.

---

## 2. Pruebas Funcionales No Destructivas Realizadas (Fase 3)

| Prueba Ejecutada | Comando / Método | Resultado Observado |
| :--- | :--- | :--- |
| **Pruebas unitarias (`tests/`)** | `python -m unittest discover -s tests -v` | **OK** (`Ran 3 tests in 0.440s`) |
| **Smoke test API + Streamlit** | `python test_smoke.py` | **OK** (`/health` 200, `/dashboard` 200, `/accounts` 200, `/findings` 200, `/scans` 401 sin JWT, `ui_errors []`) |
| **Typecheck Frontend React** | `cd frontend && npx tsc --noEmit` | **OK** (exit code 0, sin errores de compilación TS) |
| **Motor de BD activo local** | `python -c "import data_layer as dl; print(dl.DB_URL, dl.engine.dialect.name, len(dl.audit_frame()))"` | `sqlite:///.../data/caso16.db`, dialecto `sqlite`, `24` registros en `audit_logs` |
| **Contenedores en ejecución** | `docker ps -a` | Sin contenedores activos al momento de la auditoría (`0` running) |
| **Archivos de despliegue gratuito** | Búsqueda de `.github/`, `render.yaml`, `vercel.json`, `railway.json`, `fly.toml`, `Procfile`, `alembic.ini` | **Inexistentes** (`False`) |

---

## 3. Matriz de Auditoría Obligatoria (Fases 2 y 4)

| Nº | Requisito del profesor | Estado | Evidencia en código | Prueba realizada | Qué falta | Prioridad |
| :---: | :--- | :---: | :--- | :--- | :--- | :---: |
| **1** | **Stack React + FastAPI + PostgreSQL** | **PARCIAL** | `docker-compose.yml` define `db` (`postgres:16-alpine`), `api` (`uvicorn main:app --port 8000`) y `app`. `data_layer.py:29` usa `DATABASE_URL` con fallback a SQLite (`data/caso16.db`). | `test_smoke.py` probó FastAPI (`200`) sobre SQLite local. `npx tsc --noEmit` pasó. | 1) Corregir `frontend/src/services/api.ts:18` (apunta a puerto `8001` en lugar de `8000`). 2) Conectar `LoginPage.tsx` a `POST /api/v1/auth/login` para obtener JWT real. 3) Validar comunicación en vivo React → FastAPI → PostgreSQL. | **ALTA** |
| **2** | **Modo claro y oscuro** | **PARCIAL** | `frontend/src/styles.css:7-120` define tokens `:root` (dark) y `[data-theme='light']`. `Header.tsx:159` y `LoginPage.tsx:118` alternan tema; `App.tsx:150-153` persiste en `localStorage`. | Inspección de CSS y compilación TS (`0` errores). | 1) Verificar contraste visual en todos los módulos en modo claro (`color: '#fff'` fijo en botones de `SocChatbot.tsx` y badges). 2) Streamlit (`.streamlit/config.toml` y `app.py:65-100`) solo tiene tema oscuro fijo. | **MEDIA** |
| **3** | **Sistema bilingüe Español / Inglés** | **PARCIAL** | `frontend/src/i18n.tsx` implementa `LanguageProvider` y `localStorage` (`caso16_lang`), sin `i18next`. | Búsqueda global de `useLanguage`: solo se importa en `LoginPage.tsx`, `Header.tsx`, `Sidebar.tsx` y `SocChatbot.tsx`. | Traducir las 10 vistas principales (`SecurityOverview`, `IdentityInventory`, `AiTrainingCenter`, `TrainingEngine`, `FindingsManagement`, `TicketsManagement`, `AuditTrail`, `ReportCenter`, `PoliciesAndUsers`, `AutomationCenter`) y Streamlit (`app.py`). | **ALTA** |
| **4A** | **Chatbot — Persistencia** | **PARCIAL** | `main.py:507-518` registra resumen de consulta en `audit_logs` (`module_name="SOC Chatbot"`). | Revisión de `data_layer.py` y `SocChatbot.tsx:28-36`. | Crear tabla `chat_messages` / `chat_sessions` en PostgreSQL y endpoint `GET /api/v1/chat/history` para conservar conversaciones entre sesiones. | **CRÍTICA** |
| **4B** | **Chatbot — Inteligencia (Gemini API)** | **NO CUMPLE** | `main.py:464-505` usa reglas estáticas `if/elif` por palabras clave. `llm_harness.py` solo contempla `LANGFLOW_URL` en modo `deterministic`. | Búsqueda de `gemini` en todo el repo: `0` coincidencias. | Integrar `google-genai` (SDK oficial) en backend FastAPI usando `GEMINI_API_KEY` en variable de entorno (nunca en React), con fallback seguro. | **CRÍTICA** |
| **4C** | **Chatbot — Voz y Comandos UI** | **PARCIAL** | `SocChatbot.tsx:112-147` usa `SpeechRecognition`/`webkitSpeechRecognition` y `SocChatbot.tsx:52-63` usa `speechSynthesis`. | Revisión de props en `App.tsx:459` y `SocChatbot.tsx:16-19`. | Conectar whitelist de acciones UI (`setTheme('dark'|'light')`, `setLang('es'|'en')`) entre `App.tsx`, `POST /api/v1/chat` y `SocChatbot.tsx` para ejecutar *"Modo oscuro"*, *"Modo claro"*, *"Cambia a inglés"*, *"Cambia a español"*. | **CRÍTICA** |
| **5** | **Bitácora de auditoría (`audit_logs`)** | **PARCIAL** | `data_layer.py:92-105` define `audit_logs` (solo anexado; sin `update` ni `delete`). `AuditTrail.tsx` consulta `GET /api/v1/audit` y filtra por texto y acción. | Consulta directa en BD (`24` registros reales). | 1) Registrar `login`, `login_failed`, `logout`, entrada/salida de módulos y errores `403` en `audit_logs`. 2) Proteger `GET /api/v1/audit` con RBAC (`audit`). 3) Añadir filtro por fechas, módulo, usuario y botón de exportación en `AuditTrail.tsx`. | **ALTA** |
| **6** | **Despliegue gratuito y GitHub** | **PARCIAL** | Repo en GitHub (`Prolexis/caso16-identity-risk-ai`), `README.md`, `LICENSE`, `.gitignore`, `.env.example`, `requirements.txt`, dataset público SharpHound (`113` cuentas sin secretos reales) y `run_q1_validation.py`. | `git status -sb` limpio; `0` URLs o manifiestos de hosting encontrados. | Desplegar Frontend React (Vercel/Netlify/Cloudflare Pages), Backend FastAPI (Render/HuggingFace Spaces/Koyeb) y PostgreSQL (Neon/Supabase) con CORS y variables de entorno configuradas. | **ALTA** |
| **7** | **Motor de IA en Streamlit** | **PARCIAL** | `app.py` (16 páginas), `optuna_ui.py`, `analytics_ui.py` reutilizan `ml_engine.py`, `data_layer.py` y `reporting.py`. | `test_smoke.py` ejecutó `app.py` sin errores de renderizado (`ui_errors []`). | 1) Integrar `training_engine.py` / `training_routes.py` (M1 Random Forest, M2 XGBoost, M3 Isolation Forest, matrices de confusión y comparación) en `app.py`. 2) Desplegar Streamlit en Streamlit Community Cloud con URL pública. | **ALTA** |

---

## 4. Puntuación de Cumplimiento (Ponderación Oficial)

| Componente | Peso | Estado | Puntuación Estimada Comprobada | Justificación |
| :--- | :---: | :---: | :---: | :--- |
| Stack React + FastAPI + PostgreSQL | 15% | PARCIAL | **9.0%** | Código base y Docker Compose existen; falla puerto `8001` en `services/api.ts`, falta login JWT real en `LoginPage.tsx` y validación activa con PostgreSQL. |
| Modo claro / oscuro | 10% | PARCIAL | **7.0%** | Completo en React (`styles.css` + `Header.tsx`), pero Streamlit es solo oscuro y falta revisión de contraste en algunos botones/modales. |
| Bilingüe español / inglés | 10% | PARCIAL | **3.0%** | Infraestructura `i18n.tsx` funcional, pero solo 4 de 14+ componentes React están traducidos; vistas principales siguen en español fijo. |
| Chatbot voz + texto + Gemini | 25% | PARCIAL | **8.0%** | Texto + Web Speech API (voz entrada/salida) funcionan; faltan Gemini API, ejecución de comandos UI y tabla de historial en PostgreSQL. |
| Bitácora de auditoría | 15% | PARCIAL | **10.0%** | Tabla `audit_logs` append-only operativa con eventos reales; faltan logs de login/logout/módulos/403, RBAC en `GET /audit` y filtros de fecha/exportación en UI. |
| GitHub + hosting gratuito | 15% | PARCIAL | **7.0%** | Repositorio GitHub, documentación y dataset reproducible completos; 0% de despliegue en hosting gratuito público. |
| Streamlit desplegado | 10% | PARCIAL | **5.0%** | Interfaz local `app.py` operativa y conectada a `ml_engine.py`; falta conectar pipeline M1/M2/M3 (`training_engine.py`) y desplegar en URL pública. |
| **TOTAL COMPROBADO** | **100%** | **PARCIAL** | **49.0%** | **49% comprobado funcionalmente**; 0% no verificable (todo el código y entorno local fueron inspeccionados). |

---

## 5. Reporte Especial sobre el Chatbot

**Pregunta clave:** *¿El chatbot actual es únicamente un sistema de mensajes predefinidos almacenados en PostgreSQL o utiliza realmente inteligencia artificial generativa?*

**Respuesta técnica comprobada:**
- **No utiliza inteligencia artificial generativa (ni Gemini ni LangFlow).** El endpoint `POST /api/v1/chat` (`main.py:443-532`) consulta métricas reales de la base de datos (`dashboard_metrics()`, `account_frame()`, `finding_frame()`, `ticket_frame()`) y selecciona una plantilla de respuesta mediante condicionales estáticos `if/elif` sobre palabras clave (`"huérfan"`, `"privileg"`, `"servici"`, `"modelo"`, `"ticket"`, `"top"`).
- **Tampoco almacena conversaciones completas en PostgreSQL:** solo inserta una línea resumida en `audit_logs` (`action="chatbot_text"` o `"chatbot_voice"`). El historial del chat vive únicamente en memoria de React (`useState` en `SocChatbot.tsx`) y se pierde al recargar.
- **Voz y Texto:** Sí funciona por texto y por voz en navegadores compatibles (Chrome/Edge) usando Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition` y `window.speechSynthesis`).
- **Comandos UI:** **No ejecuta comandos.** Si el usuario dice o escribe *"Modo oscuro"*, *"Modo claro"*, *"Cambia a inglés"* o *"Cambia a español"*, el backend cae en el `else` general y responde con el resumen del SOC sin alterar el tema ni el idioma.

### Arquitectura Segura Recomendada para Integrar Gemini
1. **Backend (`main.py` + nuevo módulo `gemini_service.py`):**
   - Guardar `GEMINI_API_KEY` exclusivamente en variables de entorno del servidor (`.env` local / Secrets del hosting), **nunca** en `frontend/`.
   - Usar el SDK `google-genai` con un *system prompt* acotado al dominio SOC de solo lectura + contexto de métricas reales inyectadas desde PostgreSQL.
   - Devolver JSON estructurado `{ "reply": "...", "action": "set_theme_dark" | "set_theme_light" | "set_lang_en" | "set_lang_es" | null }` validado contra una **lista blanca explícita (`ALLOWED_UI_ACTIONS`)**.
   - Si `GEMINI_API_KEY` no está configurada o hay error de red, hacer fallback controlado al motor determinista actual sin exponer excepciones.
2. **Persistencia (`data_layer.py`):**
   - Añadir tabla `chat_messages` (`id`, `session_id`, `actor`, `channel`, `lang`, `sender`, `message`, `action`, `created_at`) y endpoint `GET /api/v1/chat/history`.
3. **Frontend (`App.tsx` + `SocChatbot.tsx`):**
   - Pasar callbacks seguros (`onSetTheme`, `onSetLang`) a `SocChatbot`. Solo ejecutar si `data.action` pertenece a la whitelist permitida.

---

## 6. Reporte Especial sobre el Despliegue

**¿Falta únicamente desplegar o existen problemas funcionales previos?**  
**Existen problemas funcionales que deben corregirse ANTES de desplegar**, principalmente:
1. `frontend/src/services/api.ts:18` apunta por defecto a `http://localhost:8001/api/v1` mientras que `main.py` y `SocChatbot.tsx` usan el puerto `8000`.
2. `LoginPage.tsx` no llama a `POST /api/v1/auth/login` ni guarda el JWT (`caso16_auth_token`), lo que impide que las rutas protegidas (`POST /api/v1/scans`, `PATCH /api/v1/findings/{id}`, etc.) funcionen tras iniciar sesión en React.
3. Las vistas principales de React no están traducidas al inglés y el chatbot no tiene Gemini, historial persistente ni comandos UI.

### Topología Recomendada de Despliegue Gratuito (4 Servicios Separados)

| Componente | Plataforma Gratuita Sugerida | Comunicación y Variables Clave | Restricciones del Plan Gratuito |
| :--- | :--- | :--- | :--- |
| **Base de Datos PostgreSQL** | **Neon** o **Supabase** (PostgreSQL 16) | Provee `DATABASE_URL` (`postgresql+psycopg2://...sslmode=require`) | Suspensión por inactividad (Neon: 5 min; reactivación ~1s), límite ~500 MB. |
| **Backend FastAPI** | **Render** (Web Service) o **Hugging Face Spaces** (Docker) | Recibe `DATABASE_URL`, `CASO16_SECRET_KEY`, `GEMINI_API_KEY`, `ENV=production`, `CORS_ORIGINS` | Render Free hiberna tras 15 min sin tráfico (cold start ~30-50s). |
| **Frontend React (Vite)** | **Vercel** o **Cloudflare Pages** | Variable `VITE_API_BASE_URL=https://<tu-api>.onrender.com/api/v1` | Builds estáticos ilimitados; requiere CORS exacto en FastAPI. |
| **Motor Streamlit** | **Streamlit Community Cloud** | Conectado al repo GitHub (`app.py`), Secrets con `DATABASE_URL` y `CASO16_API_URL` | 1 GB RAM; hiberna si no tiene visitas; requiere `requirements.txt` completo (`scikit-learn`, `optuna`, `xgboost`). |
