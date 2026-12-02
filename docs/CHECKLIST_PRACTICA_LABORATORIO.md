# CHECKLIST DE CUMPLIMIENTO — PRÁCTICA DE LABORATORIO CASO16 / ORPHANHUNTER

**Fecha:** 2026-12-02  
**Estado global:** **49% Comprobado (PARCIAL)**

---

## Requisito 1 — Stack Tecnológico (React + FastAPI + PostgreSQL) [15%]
- [x] Frontend construido en React 18 + TypeScript + Vite (`frontend/`)
- [x] Backend construido en Python + FastAPI (`main.py`, `api_extensions.py`, `training_routes.py`)
- [x] Soporte PostgreSQL 16 configurado en `docker-compose.yml` y `data_layer.py` (`psycopg2-binary`)
- [ ] **Pendiente:** Unificar `VITE_API_BASE_URL` en `frontend/src/services/api.ts:18` (actualmente apunta a `:8001` en vez de `:8000`)
- [ ] **Pendiente:** Conectar `LoginPage.tsx` con `POST /api/v1/auth/login` para obtener y persistir el JWT real
- [ ] **Pendiente:** Verificar en vivo la persistencia tras reinicio con PostgreSQL activo (actualmente en local usa SQLite `data/caso16.db`)

## Requisito 2 — Modo Claro y Oscuro [10%]
- [x] Tokens CSS para modo oscuro (`:root`) y modo claro (`[data-theme='light']`) en `frontend/src/styles.css`
- [x] Botón alternador de tema en `Header.tsx` y `LoginPage.tsx` con persistencia en `localStorage` (`caso16_theme`)
- [ ] **Pendiente:** Revisar contraste en modo claro en `SocChatbot.tsx` y modales/tablas de todos los módulos
- [ ] **Pendiente:** Soporte de modo claro/oscuro en la interfaz Streamlit (`app.py` / `.streamlit/config.toml`)

## Requisito 3 — Sistema Bilingüe Español / Inglés [10%]
- [x] Contexto `LanguageProvider` (`frontend/src/i18n.tsx`) y selector ES/EN en `Header.tsx` y `LoginPage.tsx`
- [x] Persistencia del idioma en `localStorage` (`caso16_lang`)
- [x] Traducción de `LoginPage.tsx`, `Header.tsx`, `Sidebar.tsx` y `SocChatbot.tsx`
- [ ] **Pendiente:** Traducir las 10 vistas de funcionalidades en `frontend/src/features/` (actualmente 100% en español fijo)
- [ ] **Pendiente:** Traducir etiquetas y títulos de gráficos/tablas en `TrainingEngine.tsx` y Streamlit (`app.py`)

## Requisito 4 — Chatbot con Voz, Texto y Gemini API [25%]
- [x] Interfaz flotante con entrada por texto (`SocChatbot.tsx`)
- [x] Entrada por voz vía Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`)
- [x] Salida por síntesis de voz (`window.speechSynthesis`)
- [x] Consulta métricas reales en BD desde `POST /api/v1/chat`
- [ ] **Pendiente (CRÍTICO):** Integrar Google Gemini API (`google-genai`) en backend con `GEMINI_API_KEY` en variables de entorno
- [ ] **Pendiente (CRÍTICO):** Ejecutar comandos de UI autorizados (*"Modo oscuro"*, *"Modo claro"*, *"Cambia a inglés"*, *"Cambia a español"*)
- [ ] **Pendiente (CRÍTICO):** Persistir historial completo de mensajes en tabla `chat_messages` de PostgreSQL

## Requisito 5 — Bitácora de Auditoría [15%]
- [x] Tabla `audit_logs` append-only en `data_layer.py` (sin rutas de edición/borrado)
- [x] Registro de escaneos, hallazgos, tickets, políticas, excepciones y consultas del chatbot
- [x] Vista `AuditTrail.tsx` con búsqueda por texto y filtro básico de acción
- [ ] **Pendiente:** Registrar eventos de `login`, `login_failed`, `logout`, entrada/salida de módulos y errores `403`
- [ ] **Pendiente:** Proteger `GET /api/v1/audit` con autenticación JWT + permiso RBAC `audit`
- [ ] **Pendiente:** Añadir filtros por usuario, rango de fechas y módulo, más exportación CSV/JSON en `AuditTrail.tsx`

## Requisito 6 — Despliegue Gratuito y Repositorio GitHub [15%]
- [x] Repositorio GitHub configurado (`Prolexis/caso16-identity-risk-ai`, rama `main`)
- [x] `README.md`, `LICENSE`, `.gitignore`, `.env.example`, `requirements.txt` y scripts reproducibles (`run_q1_validation.py`)
- [x] Dataset público SharpHound/BloodHound (`113` cuentas sin credenciales reales ni secretos)
- [ ] **Pendiente:** Desplegar PostgreSQL gratuito (Neon/Supabase)
- [ ] **Pendiente:** Desplegar Backend FastAPI gratuito (Render / Hugging Face Spaces)
- [ ] **Pendiente:** Desplegar Frontend React gratuito (Vercel / Cloudflare Pages) con CORS validado

## Requisito 7 — Motor de IA Desplegado con Streamlit [10%]
- [x] Aplicación Streamlit (`app.py`, `analytics_ui.py`, `optuna_ui.py`) operativa en local
- [x] Reutiliza `data_layer.py`, `ml_engine.py` y `reporting.py`
- [ ] **Pendiente:** Conectar el pipeline M1 (Random Forest), M2 (XGBoost) y M3 (Isolation Forest) de `training_engine.py` en `app.py` (EDA, matrices de confusión, comparación y descarga)
- [ ] **Pendiente:** Desplegar `app.py` en Streamlit Community Cloud con URL pública accesible
