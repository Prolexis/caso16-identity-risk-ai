# CHECKLIST FUNCIONAL — UX/UI, I18N Y CHATBOT

**Fecha:** 2026-12-02

## 1. UX/UI y Temas Claro / Oscuro
- [x] Tokens semánticos centralizados (`:root` oscuro y `[data-theme='light']` claro) en `frontend/src/styles.css`
- [x] Persistencia del tema en `localStorage` (`caso16_theme`)
- [x] Dashboard compacto con 4 KPI principales + divulgación progresiva `<details>` + tabla paginada
- [x] Cifras unificadas entre KPIs, gráficos y `dashboard_metrics` (`113` cuentas, `84` inactivas, `273` hallazgos)
- [x] Sidebar sin recorte de badges (`--sidebar-width: 276px`, `flex-shrink: 0`) y drawer móvil (`<= 768px`)
- [x] Pestañas de `AiTrainingCenter.tsx` sin scroll horizontal (`.stage-tabs-wrap`)
- [x] Botón flotante de Chatbot sin solapamiento sobre tablas o toasts (`padding-bottom: 88px`, toast a `bottom: 84px`)
- [x] Accesibilidad `:focus-visible` y `@media (prefers-reduced-motion: reduce)`
- [x] Cero desbordamiento horizontal en `390×844` (`overflow: false` en Playwright)

## 2. Sistema Bilingüe Español / Inglés (i18n)
- [x] Selector de idioma ES/EN en Header y LoginPage con persistencia (`caso16_lang`)
- [x] Validador automático `frontend/scripts/check_i18n.mjs` (`48` claves ES / `48` claves EN, `0` faltantes)
- [x] Traducción aplicada en Shell (Sidebar, Header, LoginPage, LoginModal, NotificationDrawer, SocChatbot)
- [x] Traducción aplicada en módulos operativos (Dashboard, Inventario, Directorios, Entrenamiento IA, Hallazgos, Tickets, Reglas R01–R06, Automatización, Reportes, Bitácora, Políticas)
- [x] Formatos localizados de fecha (`es-PE` / `en-US`) y exportación CSV en `AuditTrail.tsx`

## 3. Chatbot Gemini con Voz y Comandos
- [x] Entrada por texto conectada a `POST /api/v1/chat`
- [x] Entrada por voz vía Web Speech API con transcripción en vivo (`interimResults: true`) y manejo de errores (`not-allowed`, `audio-capture`, `no-speech`, `network`)
- [x] Auto-detención del micrófono al cerrar el panel
- [x] Síntesis de voz (`speechSynthesis`) bilingüe (`es-ES` / `en-US`) con botón de silenciar y botón de detener reproducción
- [x] Ejecución real mediante whitelist (`set_theme_dark`, `set_theme_light`, `set_lang_es`, `set_lang_en`) para los 8 comandos obligatorios
- [x] Integración segura con Google Gemini API (`gemini_service.py` + `GEMINI_API_KEY` solo en backend) y persistencia en `chat_messages` + `audit_logs`
