# INTEGRACIÓN DE GOOGLE GEMINI API Y VOZ EN EL CHATBOT SOC

**Fecha:** 2026-12-02  
**Módulos involucrados:** `gemini_service.py`, `main.py`, `data_layer.py`, `frontend/src/components/chat/SocChatbot.tsx`

---

## 1. Arquitectura de Seguridad y Flujo de Datos

1. **Frontend React (`SocChatbot.tsx`):**
   - Captura texto o voz (Web Speech API) y envía `POST /api/v1/chat` con `{ message, lang, channel, actor, role }` y cabecera `Authorization: Bearer <JWT>`.
   - **Nunca** contiene ni accede a `GEMINI_API_KEY`.
   - Al recibir `{ reply, action, provider }`, solo ejecuta `action` si pertenece a la lista blanca estricta `ALLOWED_ACTIONS` (`set_theme_dark`, `set_theme_light`, `set_lang_es`, `set_lang_en`).
2. **Backend FastAPI (`main.py` + `gemini_service.py`):**
   - Lee `GEMINI_API_KEY` y `GEMINI_MODEL` (`gemini-3.5-flash-lite`) exclusivamente desde `.env` / variables de entorno del servidor.
   - **Detección determinista de comandos (`detect_ui_command`):** Los comandos de tema e idioma (*"Modo oscuro"*, *"Modo claro"*, *"Cambia a inglés"*, *"Cambia a español"*, *"Dark mode"*, *"Light mode"*, *"Switch to English"*, *"Switch to Spanish"*) se resuelven de forma determinista (`provider: "command-whitelist"`).
   - **Consultas conversacionales (`google-genai`):** Inyecta la telemetría viva consultada en la base de datos (`accounts`, `orphans`, `excessive`, `service_no_expiry`, `open_findings`, `critical_findings`, `open_tickets`, `top_names`) dentro del *system prompt* para que Gemini responda únicamente con datos reales en el idioma activo (`es` o `en`).
   - **Fallback seguro:** Si falla la red, cuota o formato, responde el motor determinista (`provider: "deterministic-fallback"`) sin exponer trazas ni secretos.
3. **Persistencia (`data_layer.py`):**
   - Tabla `chat_messages`: almacena mensajes de usuario y bot, canal (`text`/`voice`), idioma, acción ejecutada y proveedor (`GET /api/v1/chat/history`).
   - Tabla `audit_logs`: registra cada interacción como evento append-only (`chatbot_text` / `chatbot_voice`).

---

## 2. Reconocimiento y Síntesis de Voz

- **Reconocimiento (`SpeechRecognition` / `webkitSpeechRecognition`):**
  - Se activa únicamente al pulsar el botón de micrófono (`toggleVoiceInput`).
  - Configura `rec.lang = 'en-US'` o `'es-ES'` según el idioma activo.
  - Muestra estado `"Escuchando..."` / `"Listening..."` y transcripción en tiempo real (`interimResults = true`) antes del envío automático al finalizar la frase.
  - Detiene el micrófono automáticamente al cerrar el panel.
  - Maneja explícitamente: `not-allowed` (permiso denegado), `audio-capture` (sin micrófono), `no-speech` (sin voz detectada), `network` y navegadores incompatibles.
- **Síntesis (`window.speechSynthesis`):**
  - Reproduce la respuesta en `es-ES` o `en-US` (respetando el nuevo idioma si se ejecutó un comando de cambio de idioma).
  - Incluye botón de silenciar/activar (`Volume2`/`VolumeX`) y botón de detener reproducción inmediata (`Square`).

---

## 3. Comandos Verificados

| Comando (Texto o Voz) | Acción Ejecutada | Estado |
| :--- | :--- | :---: |
| `"Modo oscuro"` / `"Dark mode"` | `set_theme_dark` → `data-theme="dark"` | Verificado (`200 OK`) |
| `"Modo claro"` / `"Light mode"` | `set_theme_light` → `data-theme="light"` | Verificado (`200 OK`) |
| `"Cambia a inglés"` / `"Switch to English"` | `set_lang_en` → `lang="en"` | Verificado (`200 OK`) |
| `"Cambia a español"` / `"Switch to Spanish"` | `set_lang_es` → `lang="es"` | Verificado (`200 OK`) |
