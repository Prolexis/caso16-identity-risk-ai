# Auditoría Visual, Funcional y Responsiva del Frontend (Paso 21)

**Fecha:** 2026-12-02  
**Proyecto:** CASO16 / OrphanHunter (`caso16-identity-risk-ai`)  
**Herramienta E2E:** Playwright `1.65.2` (Chrome headless independiente) sobre `http://localhost:5174` -> `http://127.0.0.1:8002` -> Supabase (`caso16_app`)

---

## 1. Pantallas revisadas (automatizado + inspección visual de capturas)

- **Login (`LoginPage`):** verificado en escritorio (`1920×1080`) y móvil (`390×844`).
- **Dashboard (`Centro de Seguridad` / `Security Overview`):** KPIs (`113` identidades, `64` riesgos críticos/altos, `273` hallazgos abiertos, `84` cuentas inactivas), gráficos de severidad/reglas y tabla prioritaria.
- **Cuentas Huérfanas (`R01`), Privilegios Excesivos, Directorios AD/LDAP, Centro de Entrenamiento IA, Hallazgos de Seguridad, Tickets de Remediación, Centro de Reportes, Bitácora de Auditoría:** navegadas y verificadas sin errores de consola JS (`pageErrors: []`) ni peticiones API fallidas (`failedRequests: []`).
- **Chatbot SOC (`Asistente SOC IA`):** botón flotante visible sin tapar acciones, apertura/cierre, historial persistente, comandos rápidos y botón de micrófono presente.

---

## 2. Resoluciones probadas (`overflowX: false` en todas)

| Dispositivo | Resolución | `scrollWidth` vs `innerWidth` | Estado |
|---|---:|---:|---|
| Escritorio | `1920 × 1080` | `1920 === 1920` | OK |
| Laptop | `1366 × 768` | `1366 === 1366` | OK |
| Tablet | `768 × 1024` | `768 === 768` | OK |
| Móvil (Login y Dashboard) | `390 × 844` | `390 === 390` | OK |

---

## 3. Estado Claro / Oscuro y Español / Inglés

- **Modo Claro / Oscuro:** alternancia verificada (`dark -> light -> dark`), persistencia en `data-theme`, contraste legible en tablas, tarjetas, encabezados y chatbot.
- **Español / Inglés (`ES` / `EN`):** alternancia verificada en barra superior y sidebar (`Resumen de Seguridad` -> `Security Overview`, `Inventario de Identidades` -> `Identity Inventory`, etc.), más traducción completa añadida en `LoginPage.tsx`.

---

## 4. Defectos encontrados y correcciones realizadas

1. **CORS en `.env` bloqueaba login desde `http://localhost:5174` (`403`):**
   - *Corrección:* agregado `http://localhost:5174` y `http://127.0.0.1:5174` a `ALLOWED_ORIGINS` en `.env` y reiniciado FastAPI.
2. **Bypass de fallback y prellenado `'demo'` en [LoginPage.tsx](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/components/auth/LoginPage.tsx):**
   - *Corrección:* eliminado el fallback que ejecutaba `onLogin()` ante errores de backend/preset, eliminada la contraseña `'demo'` prellenada, actualizado el contador dinámico `health?.findings_active ?? 273` (antes mostraba `269`), y traducidos los textos pendientes al inglés.
3. **Desbordamiento y recorte en móvil (`390×844`) en `LoginPage` ([styles.css](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/styles.css)):**
   - *Corrección:* añadidas reglas `@media (max-width: 768px)` para apilar `.login-stage-container` y `.login-presets-container` en 1 columna, ajustar `.login-form-card` a `max-width: 100%` y ocultar `.login-brand-sub` en móvil (`scrollWidth === 390`).

---

## 5. Pruebas E2E, evidencias y clasificación

- **Automatizadas ejecutadas:**
  - Build TypeScript + Vite (`cd frontend && npm run build`): **0 errores** (`✓ built in 1.37s`).
  - Login real con cookie `HttpOnly` + `X-CSRF-Token`, `localStorageTokenPresent: false`, navegación de módulos, conmutación `dark`/`light` y `ES`/`EN`, chatbot abierto, y captura de 4 viewports en `scratch/qa_screenshots/` (excluidas de Git, sin secretos).
- **No automatizadas / manuales:**
  - Captura de audio real por micrófono físico (`Web Speech API`) y respuesta de voz en navegador real del usuario.
- **Observación menor en consola:** `404` por ausencia de `/favicon.ico` en `frontend/public/` (sin impacto funcional ni en API).

---

## 6. Verificación de integridad en Supabase

- **Usuario activo:** `caso16_app`
- **Tablas con RLS:** `13`
- **Conteos verificados:** `directory_accounts: 113`, `findings: 273`, `users: 6`, `roles: 6`, `tickets: 10`, `ticket_history: 10`.

---

## 7. Archivos modificados

- [frontend/src/components/auth/LoginPage.tsx](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/components/auth/LoginPage.tsx)
- [frontend/src/styles.css](file:///c:/Users/Usuario/Documents/ghitub/caso16-identity-risk-ai/frontend/src/styles.css)
- `.env` (`ALLOWED_ORIGINS` actualizado para `localhost:5174`, excluido de Git)

---

## 8. Veredicto final

**FRONTEND VALIDADO CON OBSERVACIONES**

El frontend React/Vite supera el build TypeScript sin errores, opera integrado con FastAPI + Supabase (`caso16_app`, cookies `HttpOnly`, CSRF), responde sin desbordamiento horizontal en escritorio, laptop, tablet y móvil (`390×844`), y mantiene los temas claro/oscuro y ES/EN. Queda únicamente como observación menor el `404` de `/favicon.ico` y la prueba manual de micrófono físico en navegador del usuario.
