"""Servicio conversacional SOC con Google Gemini API y fallback determinista seguro.

- La clave GEMINI_API_KEY se lee exclusivamente desde variables de entorno del backend.
- Los comandos de interfaz pasan por una lista blanca explícita (ALLOWED_UI_ACTIONS).
- Nunca se ejecuta código arbitrario, SQL ni comandos del sistema operativo.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

ALLOWED_UI_ACTIONS = {
    "set_theme_dark",
    "set_theme_light",
    "set_lang_es",
    "set_lang_en",
}

_COMMAND_PATTERNS: list[tuple[re.Pattern[str], str, str, str]] = [
    (
        re.compile(r"\b(modo\s+oscuro|tema\s+oscuro|dark\s+mode|dark\s+theme|switch\s+to\s+dark)\b", re.I),
        "set_theme_dark",
        "Listo, he activado el Modo Oscuro en la interfaz.",
        "Done, I have enabled Dark Mode in the interface.",
    ),
    (
        re.compile(r"\b(modo\s+claro|tema\s+claro|light\s+mode|light\s+theme|switch\s+to\s+light)\b", re.I),
        "set_theme_light",
        "Listo, he activado el Modo Claro en la interfaz.",
        "Done, I have enabled Light Mode in the interface.",
    ),
    (
        re.compile(r"\b((cambia(r)?|pasa(r)?)\s+a\s+ingl[eé]s|a\s+ingl[eé]s|idioma\s+ingl[eé]s|switch\s+to\s+english|to\s+english|english\s+mode|en\s+ingl[eé]s)\b", re.I),
        "set_lang_en",
        "Interface switched to English. How can I assist you with Active Directory risk?",
        "Interface switched to English. How can I assist you with Active Directory risk?",
    ),
    (
        re.compile(r"\b((cambia(r)?|pasa(r)?)\s+a\s+espa[ñn]ol|a\s+espa[ñn]ol|idioma\s+espa[ñn]ol|switch\s+to\s+spanish|to\s+spanish|spanish\s+mode|en\s+espa[ñn]ol)\b", re.I),
        "set_lang_es",
        "Interfaz cambiada a Español. ¿En qué te ayudo sobre los riesgos de Active Directory?",
        "Interfaz cambiada a Español. ¿En qué te ayudo sobre los riesgos de Active Directory?",
    ),
]


def detect_ui_command(message: str, lang: str) -> tuple[str | None, str | None]:
    """Detecta comandos autorizados de interfaz por texto o voz, priorizando la intención final."""
    best: tuple[int, str, str, str] | None = None
    for pattern, action, reply_es, reply_en in _COMMAND_PATTERNS:
        for match in pattern.finditer(message):
            if best is None or match.end() > best[0]:
                best = (match.end(), action, reply_es, reply_en)
    if best:
        _, action, reply_es, reply_en = best
        target_en = action == "set_lang_en" or (action != "set_lang_es" and lang == "en")
        return action, (reply_en if target_en else reply_es)
    return None, None


def deterministic_soc_reply(
    msg_lower: str,
    en: bool,
    telemetry: dict[str, Any],
) -> str:
    """Respuesta determinista de respaldo basada en telemetría real de BD."""
    total_acc = telemetry["accounts"]
    orphans = telemetry["orphans"]
    excessive = telemetry["excessive"]
    svc_no_exp = telemetry["service_no_expiry"]
    open_f = telemetry["open_findings"]
    crit_f = telemetry["critical_findings"]
    high_f = telemetry["high_findings"]
    open_t = telemetry["open_tickets"]
    top_names = telemetry["top_names"]

    if any(k in msg_lower for k in ("huérfan", "huerfan", "orphan", "inactiv", "r01")):
        return (
            f"Rule R01 detected {orphans} inactive or potentially orphaned accounts out of {total_acc} total AD identities (threshold >= 90 days or missing lastLogon). Recommendation: verify ownership before disabling."
            if en else
            f"La regla R01 detectó {orphans} cuentas inactivas o potencialmente huérfanas de un total de {total_acc} identidades AD (umbral >= 90 días o sin registro lastLogon). Recomendación: verificar titularidad antes de deshabilitar."
        )
    if any(k in msg_lower for k in ("privileg", "admin", "r02", "r03", "r05", "excesiv")):
        return (
            f"There are {excessive} identities with high/excessive risk privileges and {crit_f} critical findings (Rule R05: membership outside ALLOWED_PRIVILEGES). Top risk accounts: {top_names}."
            if en else
            f"Se registran {excessive} identidades con privilegios excesivos o riesgo alto y {crit_f} hallazgos críticos (Regla R05: membresía fuera de ALLOWED_PRIVILEGES). Cuentas de mayor riesgo: {top_names}."
        )
    if any(k in msg_lower for k in ("servici", "service", "spn", "kerberoast", "r04", "contraseñ", "password")):
        return (
            f"Rule R04 identified {svc_no_exp} service/SPN accounts with password_never_expires enabled, exposed to Kerberoasting (MITRE ATT&CK T1558.003). Recommended remediation: migrate to Group Managed Service Accounts (gMSA)."
            if en else
            f"La regla R04 identificó {svc_no_exp} cuentas de servicio/SPN con password_never_expires activo, expuestas a Kerberoasting (MITRE ATT&CK T1558.003). Remediación recomendada: migrar a Group Managed Service Accounts (gMSA)."
        )
    if any(k in msg_lower for k in ("modelo", "model", "ia", "ai", "random forest", "xgboost", "isolation", "optuna", "ml")):
        return (
            "OrphanHunter evaluates three ML models as a read-only second opinion: M1 Random Forest (Nested CV F1-Macro 0.7394, ROC-AUC 0.9162), M2 XGBoost (F1-Macro 0.7305, ROC-AUC 0.9286), and M3 Isolation Forest (Precision@10 = 0.9000)."
            if en else
            "OrphanHunter evalúa tres modelos de IA como segunda opinión en solo lectura: M1 Random Forest (CV Anidada F1-Macro 0.7394, ROC-AUC 0.9162), M2 XGBoost (F1-Macro 0.7305, ROC-AUC 0.9286) y M3 Isolation Forest (Precision@10 = 0.9000)."
        )
    if any(k in msg_lower for k in ("ticket", "remedi", "audit", "bitácora", "bitacora", "iso", "mitre")):
        return (
            f"Currently there are {open_t} active remediation tickets and immutable logging in audit_logs aligned with ISO/IEC 27001:2022 A.8.2 and MITRE ATT&CK (T1078, T1098, T1558.003). All directory operations remain strictly read-only."
            if en else
            f"Actualmente hay {open_t} tickets de remediación activos y registro inmutable en audit_logs alineado con ISO/IEC 27001:2022 A.8.2 y MITRE ATT&CK (T1078, T1098, T1558.003). Todas las operaciones sobre Active Directory permanecen en modo solo lectura."
        )
    if any(k in msg_lower for k in ("top", "crític", "critic", "mayor riesgo", "highest", "worst")):
        return (
            f"Top 3 highest-risk identities right now: {top_names}. You can inspect their deterministic score breakdown in Identity Inventory or Findings."
            if en else
            f"Las 3 identidades con mayor puntaje de riesgo en este momento son: {top_names}. Puedes revisar su desglose exacto de reglas en Inventario de Cuentas o Hallazgos."
        )
    return (
        f"OrphanHunter SOC Summary: {total_acc} AD accounts monitored, {open_f} open findings ({crit_f} Critical, {high_f} High), {orphans} inactive/orphan candidates (R01), {svc_no_exp} service accounts without password expiry (R04), and {open_t} active tickets. You can also say 'Dark mode', 'Light mode', or 'Switch to Spanish'."
        if en else
        f"Resumen SOC de OrphanHunter: {total_acc} cuentas AD monitoreadas, {open_f} hallazgos abiertos ({crit_f} Críticos, {high_f} Altos), {orphans} cuentas inactivas/huérfanas (R01), {svc_no_exp} cuentas de servicio con clave eterna (R04) y {open_t} tickets activos. También puedes decir 'Modo oscuro', 'Modo claro' o 'Cambia a inglés'."
    )


def process_chat_message(
    message: str,
    lang: str,
    telemetry: dict[str, Any],
) -> dict[str, Any]:
    """Procesa comandos de interfaz y consultas SOC vía Gemini API con fallback seguro."""
    clean = message.strip()
    en = lang == "en"

    # 1. Comandos explícitos autorizados (deterministas y auditables)
    action, cmd_reply = detect_ui_command(clean, lang)
    if action and cmd_reply:
        return {"reply": cmd_reply, "action": action, "provider": "command-whitelist"}

    # 2. Google Gemini API (si GEMINI_API_KEY está configurada en .env / entorno)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"

    if api_key:
        try:
            from google import genai

            client = genai.Client(api_key=api_key)
            target_lang = "English" if en else "Spanish"
            system_prompt = (
                "You are OrphanHunter SOC AI Assistant for CASO16 (Active Directory Identity Risk Governance, read-only). "
                f"Always reply concisely in {target_lang}. "
                "Use ONLY the live telemetry provided below; never invent numbers or execute destructive actions. "
                "If the user asks to switch theme (dark/light) or language (es/en), set 'action' to one of: "
                "set_theme_dark, set_theme_light, set_lang_es, set_lang_en; otherwise set 'action' to null. "
                "Return ONLY valid JSON with keys: {\"reply\": string, \"action\": string|null}.\n\n"
                f"Live Telemetry (PostgreSQL/SQLite): {json.dumps(telemetry, ensure_ascii=False)}"
            )
            response = client.models.generate_content(
                model=model_name,
                contents=f"{system_prompt}\n\nUser message: {clean}",
            )
            raw_text = (response.text or "").strip()
            # Extraer JSON si viene envuelto en ```json ... ```
            if raw_text.startswith("```"):
                raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.S).strip()
            try:
                parsed = json.loads(raw_text)
                reply = str(parsed.get("reply") or "").strip()
                ai_action = parsed.get("action")
            except json.JSONDecodeError:
                reply = raw_text
                ai_action = None
            if ai_action not in ALLOWED_UI_ACTIONS:
                ai_action = None
            if reply:
                return {"reply": reply, "action": ai_action, "provider": f"gemini:{model_name}"}
        except Exception:
            # Fallback silencioso al motor determinista si falla la cuota, red o formato
            pass

    # 3. Respaldo determinista sobre telemetría real
    return {
        "reply": deterministic_soc_reply(clean.lower(), en, telemetry),
        "action": None,
        "provider": "deterministic-fallback",
    }
