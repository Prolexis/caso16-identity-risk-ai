# PLAN DE CORRECCIONES Y PENDIENTES — CASO16 / ORPHANHUNTER

Este plan prioriza reutilizar los módulos existentes (`main.py`, `data_layer.py`, `training_engine.py`, `frontend/src/i18n.tsx`, `frontend/src/components/chat/SocChatbot.tsx`, `app.py`) sin reescribir la arquitectura actual.

---

### TAREA 1 (CRÍTICA) — Integrar Gemini API, Comandos UI y Persistencia en el Chatbot
1. **Objetivo:** Cumplir el Requisito 4 con IA generativa real (Google Gemini API), persistencia de historial en PostgreSQL y ejecución segura de comandos de interfaz por voz y texto.
2. **Estado actual:** `SocChatbot.tsx` tiene voz (Web Speech API) y texto, pero `main.py:/api/v1/chat` usa respuestas estáticas `if/elif`, no guarda mensajes en tabla propia y no ejecuta comandos UI.
3. **Archivos existentes a reutilizar:** `main.py` (`/api/v1/chat`), `data_layer.py` (`audit_event`, `dashboard_metrics`), `frontend/src/components/chat/SocChatbot.tsx`, `frontend/src/App.tsx`, `frontend/src/i18n.tsx`.
4. **Modificaciones mínimas necesarias:**
   - En `data_layer.py`: añadir tabla `chat_messages` y helpers `save_chat_message` / `get_chat_history`.
   - En `main.py`: actualizar `POST /api/v1/chat` para invocar el nuevo servicio Gemini y añadir `GET /api/v1/chat/history`.
   - En `App.tsx` y `SocChatbot.tsx`: pasar `onSetTheme` y `onSetLang` a `SocChatbot` y ejecutar `data.action` solo si pertenece a la whitelist (`set_theme_dark`, `set_theme_light`, `set_lang_es`, `set_lang_en`).
5. **Componentes nuevos imprescindibles:** `gemini_service.py` en backend (lee `os.getenv("GEMINI_API_KEY")`, inyecta contexto de telemetría real y retorna respuesta + acción permitida).
6. **Dependencias:** `google-genai` en `requirements.txt`.
7. **Pruebas de aceptación:** Escribir y dictar por micrófono *"Modo oscuro"*, *"Modo claro"*, *"Cambia a inglés"*, *"Cambia a español"* y comprobar cambio inmediato de UI, respuesta de Gemini en el idioma activo y persistencia tras recargar `F5`.
8. **Riesgos de integración:** Cuota de Gemini API o ausencia de clave en entorno local; mitigar con fallback explícito al motor determinista.

---

### TAREA 2 (ALTA) — Corregir Autenticación JWT en React y Puerto API Unificado
1. **Objetivo:** Eliminar la discrepancia de puerto (`8001` vs `8000`) y conectar el login de React al backend FastAPI real.
2. **Estado actual:** `frontend/src/services/api.ts:18` usa `localhost:8001` por defecto; `LoginPage.tsx` simula login local sin obtener JWT.
3. **Archivos existentes a reutilizar:** `frontend/src/services/api.ts`, `frontend/src/components/auth/LoginPage.tsx`, `frontend/src/App.tsx`, `main.py` (`/api/v1/auth/login`).
4. **Modificaciones mínimas necesarias:**
   - Cambiar default en `frontend/src/services/api.ts:18` a `http://localhost:8000/api/v1`.
   - En `LoginPage.tsx`: llamar `POST /api/v1/auth/login` y guardar token con `setAuthToken(res.access_token)`.
   - Consolidar `frontend/src/api.ts` y `frontend/src/services/api.ts` para evitar duplicación.
5. **Componentes nuevos imprescindibles:** Ninguno.
6. **Dependencias:** Ninguna nueva.
7. **Pruebas de aceptación:** Iniciar sesión en React, verificar `caso16_auth_token` en `localStorage` y ejecutar `POST /api/v1/scans` con código `201`.
8. **Riesgos de integración:** Si el usuario usa botones de acceso rápido en demo, deben enviar las credenciales reales a `/api/v1/auth/login`.

---

### TAREA 3 (ALTA) — Completar Internacionalización Bilingüe (ES/EN) y Contraste en Modo Claro
1. **Objetivo:** Cumplir los Requisitos 2 y 3 en el 100% de las pantallas.
2. **Estado actual:** Solo 4 componentes React usan `useLanguage()`; las 10 vistas en `frontend/src/features/` están en español fijo.
3. **Archivos existentes a reutilizar:** `frontend/src/i18n.tsx`, `frontend/src/styles.css`, todos los archivos en `frontend/src/features/`.
4. **Modificaciones mínimas necesarias:**
   - Ampliar `DICT` en `frontend/src/i18n.tsx` (o dividir en `locales/es.json` y `locales/en.json`) cubriendo dashboard, inventario, entrenamiento IA, hallazgos, tickets, reportes, auditoría y políticas.
   - Reemplazar textos fijos en `frontend/src/features/*.tsx` por `t(...)`.
   - Verificar contraste de botones y badges en `[data-theme='light']`.
5. **Componentes nuevos imprescindibles:** Opcionalmente `frontend/src/locales/{es,en}.json`.
6. **Dependencias:** Ninguna obligatoria (el `LanguageProvider` actual es suficiente y ligero).
7. **Pruebas de aceptación:** Cambiar a `EN` desde el header o chatbot y recorrer las 14 secciones sin encontrar textos sin traducir ni bajo contraste en modo claro.
8. **Riesgos de integración:** Tablas largas con valores provenientes de BD (`Crítico`, `Detectado`); mapear etiquetas de visualización mediante diccionario en frontend sin alterar datos en BD.

---

### TAREA 4 (ALTA) — Completar Bitácora de Auditoría (Eventos de Sesión, RBAC y Filtros)
1. **Objetivo:** Cumplir el Requisito 5 al 100%.
2. **Estado actual:** `audit_logs` es append-only, pero no registra `login`, `logout`, entrada a módulos ni `403`; `GET /api/v1/audit` no exige JWT.
3. **Archivos existentes a reutilizar:** `data_layer.py`, `main.py`, `frontend/src/features/audit/AuditTrail.tsx`.
4. **Modificaciones mínimas necesarias:**
   - En `main.py`: registrar `login_success` / `login_failed` en `/api/v1/auth/login`, añadir endpoint `POST /api/v1/auth/logout` y `POST /api/v1/audit/navigation`, y proteger `GET /api/v1/audit` con `authenticated_user` + permiso `audit`.
   - En `AuditTrail.tsx`: añadir filtros por rango de fechas, usuario y módulo, y botón de exportación CSV/JSON.
5. **Componentes nuevos imprescindibles:** Ninguno.
6. **Dependencias:** Ninguna.
7. **Pruebas de aceptación:** Iniciar/cerrar sesión, cambiar de módulo, exportar un reporte y verificar los registros en `AuditTrail.tsx` filtrando por fecha y usuario.
8. **Riesgos de integración:** El dashboard carga `getAuditLogs` al inicio; asegurar que solo se consulte cuando `isAuthenticated` y el token JWT estén listos.

---

### TAREA 5 (ALTA) — Unificar Motor M1/M2/M3 en Streamlit
1. **Objetivo:** Cumplir el Requisito 7 evitando lógica duplicada.
2. **Estado actual:** `app.py` usa `optuna_ui.py` (`ml_engine.py`), pero no expone `training_engine.py` (M1 Random Forest, M2 XGBoost, M3 Isolation Forest, EDA, comparación y reportes).
3. **Archivos existentes a reutilizar:** `app.py`, `training_engine.py`, `eda_engine.py`, `training_reports.py`, `xai.py`.
4. **Modificaciones mínimas necesarias:**
   - Añadir una vista/subpestaña en `app.py` que invoque directamente `run_eda()`, `TrainingPipelineEngine.run_full_experiment()`, `xai.explain_account()` y `export_experiment_{pdf,docx,xlsx}()`.
   - Permitir modo directo sin depender obligatoriamente de `CASO16_API_URL` cuando Streamlit corre aislado en Streamlit Community Cloud.
5. **Componentes nuevos imprescindibles:** Módulo ligero `streamlit_ml_view.py` que conecte `training_engine.py` con `app.py`.
6. **Dependencias:** `xgboost` en `requirements.txt` (ya cuenta con `scikit-learn` y `optuna`).
7. **Pruebas de aceptación:** Ejecutar `streamlit run app.py`, correr EDA, entrenar M1/M2/M3, visualizar matrices de confusión y descargar reporte PDF/XLSX.
8. **Riesgos de integración:** Tiempo de ejecución en plan gratuito de Streamlit Cloud (1 GB RAM); limitar `optuna_trials` por defecto a `10–15`.

---

### TAREA 6 (ALTA) — Despliegue en Servicios Gratuitos
1. **Objetivo:** Cumplir el Requisito 6 y el enlace público del Requisito 7.
2. **Estado actual:** Todo corre únicamente en local (`localhost` / `docker-compose.yml`).
3. **Archivos existentes a reutilizar:** `Dockerfile`, `requirements.txt`, `frontend/package.json`, `app.py`, `main.py`.
4. **Modificaciones mínimas necesarias:**
   - Ajustar `CORS` en `main.py:53` para leer `ALLOWED_ORIGINS` desde variable de entorno.
   - Verificar que `ENV=production` y `CASO16_SECRET_KEY` (>=32 chars) estén configurados en el hosting.
5. **Componentes nuevos imprescindibles:** Ninguno (solo configuración en paneles de Neon, Render, Vercel y Streamlit Cloud).
6. **Dependencias:** Cuentas gratuitas en GitHub, Neon/Supabase, Render, Vercel y Streamlit Community Cloud.
7. **Pruebas de aceptación:** Abrir URL pública de React, iniciar sesión, probar chatbot por texto/voz con Gemini, verificar persistencia en PostgreSQL tras recargar y abrir URL pública de Streamlit.
8. **Riesgos de integración:** *Cold start* de Render Free (~40s en la primera petición); documentar en `README.md`.
