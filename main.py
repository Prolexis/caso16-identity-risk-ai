"""API REST versionada (/api/v1) de CASO16 — Identity Risk AI.

Provee endpoints para autenticación JWT, RBAC, gestión de hallazgos, tickets de remediación,
políticas de seguridad, bitácora de auditoría inmutable y explicabilidad heurística/IA.
"""
from __future__ import annotations

import os
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
import data_layer as dl
from sqlalchemy import select
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import security
from data_layer import (
    account_frame,
    api_health,
    audit_frame,
    authenticate_user,
    create_exception,
    create_ticket,
    create_user,
    dashboard_metrics,
    directory_source_frame,
    exception_frame,
    explain_finding_langflow,
    explain_finding_ai,
    finding_frame,
    init_db,
    policy_frame,
    role_frame,
    run_detection,
    trigger_n8n_pipeline,
    system_health_metrics,
    ticket_frame,
    update_finding,
    update_policy,
    update_ticket,
    user_frame,
)

app = FastAPI(
    title="CASO16 API — Identity Risk AI",
    version="1.0.0",
    description="API empresarial de ciberseguridad para detección determinista de cuentas huérfanas, privilegios excesivos y gobierno de identidades Active Directory."
)

_default_origins = (
    "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173,"
    "http://127.0.0.1:5174,http://localhost:8501"
)
_raw_origins = os.getenv("ALLOWED_ORIGINS", _default_origins)
_allowed_origins = [o.strip() for o in _raw_origins.split(",") if o.strip() and o.strip() != "*"]
if not _allowed_origins:
    _allowed_origins = [o.strip() for o in _default_origins.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
)


def _extract_client_ip(request: Request) -> str:
    if os.getenv("TRUST_PROXY_HEADERS", "false").strip().lower() == "true":
        xff = request.headers.get("X-Forwarded-For", "").strip()
        if xff:
            return xff.split(",")[0].strip()[:60]
    return request.client.host if request.client else "127.0.0.1"


@app.middleware("http")
async def security_and_csrf_middleware(request: Request, call_next):
    method = request.method.upper()
    path = request.url.path
    origin = request.headers.get("Origin")

    if origin and origin not in _allowed_origins:
        return JSONResponse(status_code=403, content={"detail": "Origen no autorizado"})

    if method in {"POST", "PUT", "PATCH", "DELETE"} and path.startswith("/api/"):
        auth_header = request.headers.get("Authorization", "")
        has_bearer = auth_header.startswith("Bearer ")
        has_session_cookie = bool(request.cookies.get(security.SESSION_COOKIE_NAME))
        is_login = path == "/api/v1/auth/login"
        if not is_login and has_session_cookie and not has_bearer:
            cookie_csrf = request.cookies.get(security.CSRF_COOKIE_NAME)
            header_csrf = request.headers.get(security.CSRF_HEADER_NAME)
            if not security.verify_csrf_token(cookie_csrf, header_csrf):
                return JSONResponse(status_code=403, content={"detail": "Token CSRF ausente o inválido"})

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=()"
    if path.startswith("/api/v1/auth/"):
        response.headers["Cache-Control"] = "no-store"
    return response


# ==============================================================================
# ESQUEMAS PYDANTIC
# ==============================================================================

class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=120)


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=4, max_length=120)
    full_name: str = Field(min_length=2, max_length=180)
    role: str = Field(default="Analista de ciberseguridad", max_length=80)
    actor: str = Field(default="admin@demo.local", max_length=160)
    actor_role: str = Field(default="Superadministrador", max_length=100)


class ScanRequest(BaseModel):
    actor: str = Field(default="api@demo.local", max_length=160)
    role: str = Field(default="Analista de ciberseguridad", max_length=100)


class FindingUpdate(BaseModel):
    status: str = Field(min_length=2, max_length=40)
    owner: str | None = Field(default=None, max_length=160)
    comment: str = Field(default="", max_length=1000)
    actor: str = Field(default="api@demo.local", max_length=160)
    role: str = Field(default="Analista de ciberseguridad", max_length=100)


class TicketCreateRequest(BaseModel):
    finding_id: int | None = Field(default=None)
    title: str = Field(min_length=3, max_length=240)
    description: str = Field(min_length=3)
    priority: str = Field(default="Media", max_length=20)
    owner: str = Field(default="remediator@demo.local", max_length=160)
    sla_days: int = Field(default=7, ge=1, le=90)
    actor: str = Field(default="api@demo.local", max_length=160)
    role: str = Field(default="Analista de ciberseguridad", max_length=100)


class TicketUpdateRequest(BaseModel):
    status: str = Field(min_length=2, max_length=30)
    owner: str | None = Field(default=None, max_length=160)
    resolution_notes: str | None = Field(default=None, max_length=2000)
    actor: str = Field(default="api@demo.local", max_length=160)
    role: str = Field(default="Responsable de remediación", max_length=100)


class PolicyUpdateRequest(BaseModel):
    threshold_value: int = Field(ge=0, le=1000)
    is_active: bool = Field(default=True)
    actor: str = Field(default="admin@demo.local", max_length=160)
    role: str = Field(default="Superadministrador", max_length=100)


class ExceptionCreateRequest(BaseModel):
    account_id: int
    rule_id: str = Field(min_length=3, max_length=10)
    justification: str = Field(min_length=5, max_length=1000)
    approved_by: str = Field(default="security@demo.local", max_length=160)
    days_valid: int = Field(default=30, ge=1, le=365)
    actor: str = Field(default="security@demo.local", max_length=160)
    role: str = Field(default="Administrador de seguridad", max_length=100)


# ==============================================================================
# SEGURIDAD Y CONTROL DE SESIÓN
# ==============================================================================

def _extract_jwt_token(request: Request, authorization: str | None) -> str | None:
    if authorization and authorization.startswith("Bearer "):
        return authorization.split("Bearer ", 1)[1].strip()
    cookie_token = request.cookies.get(security.SESSION_COOKIE_NAME)
    return cookie_token.strip() if cookie_token else None


def get_current_user_optional(request: Request, authorization: str | None = Header(default=None)) -> dict[str, Any] | None:
    token = _extract_jwt_token(request, authorization)
    if not token:
        return None
    try:
        payload = security.decode_access_token(token)
        sub = payload.get("sub")
        ver = payload.get("ver")
        if not sub or ver is None:
            return None
        with dl.engine.connect() as conn:
            user = conn.execute(
                select(dl.users.c.active, dl.users.c.token_version)
                .where(dl.users.c.username == sub, dl.users.c.active == True)
            ).first()
        if not user or int(user[1] or 1) != int(ver):
            return None
        return payload
    except Exception:
        return None


def authenticated_user(current=Depends(get_current_user_optional)):
    if not current:
        raise HTTPException(401, 'Se requiere autenticación JWT')
    with dl.engine.connect() as conn:
        user = conn.execute(select(dl.users).where(dl.users.c.username == current.get('sub'), dl.users.c.active == True)).mappings().first()
    if not user:
        raise HTTPException(401, 'Usuario inactivo o inexistente')
    return dict(user)


def authorize_payload(payload, user, permission):
    dl.require_permission(user['role'], permission)
    if hasattr(payload, 'actor'): payload.actor = user['email']
    if hasattr(payload, 'role'): payload.role = user['role']
    if hasattr(payload, 'actor_role'): payload.actor_role = user['role']


@app.exception_handler(PermissionError)
async def permission_error(request: Request, exc: PermissionError):
    return JSONResponse(status_code=403, content={'detail': str(exc)})


@app.exception_handler(ValueError)
async def validation_error(request: Request, exc: ValueError):
    return JSONResponse(status_code=400, content={'detail': str(exc)})


# Base de datos inicializada al cargar data_layer


# ==============================================================================
# ENDPOINTS DE AUTENTICACIÓN Y USUARIOS (M01, M02)
# ==============================================================================

@app.get("/api/v1/auth/csrf")
def issue_csrf_token(response: Response) -> dict[str, str]:
    csrf_tok = security.create_csrf_token()
    response.set_cookie(
        key=security.CSRF_COOKIE_NAME,
        value=csrf_tok,
        httponly=False,
        secure=security.cookie_secure_flag(),
        samesite=security.cookie_samesite_policy(),
        path="/",
        max_age=security.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return {"csrf_token": csrf_tok}


@app.post("/api/v1/auth/login")
def login(payload: LoginRequest, request: Request, response: Response) -> dict[str, Any]:
    ip_addr = _extract_client_ip(request)
    user_key = f"user:{payload.username.strip().lower()[:120]}"
    ip_key = f"ip:{ip_addr[:60]}"
    user_max = int(os.getenv("AUTH_RATE_LIMIT_USER_MAX", "5"))
    ip_max = int(os.getenv("AUTH_RATE_LIMIT_IP_MAX", "15"))
    window_sec = int(os.getenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "300"))
    lockout_sec = int(os.getenv("AUTH_LOCKOUT_SECONDS", "300"))

    retry_after = max(
        dl.check_rate_limit(user_key, user_max, window_sec),
        dl.check_rate_limit(ip_key, ip_max, window_sec),
    )
    if retry_after > 0:
        with dl.engine.begin() as conn:
            dl.audit_event(
                conn, payload.username, "unknown", "login_rate_limited",
                f"user:{payload.username}", "blocked",
                "Límite de intentos de inicio de sesión excedido", ip_address=ip_addr, module_name="Auth",
            )
        return JSONResponse(
            status_code=429,
            content={"detail": "Demasiados intentos de inicio de sesión. Intente nuevamente más tarde."},
            headers={"Retry-After": str(retry_after)},
        )

    user = authenticate_user(payload.username, payload.password)
    if not user:
        r_user = dl.record_failed_login(user_key, user_max, window_sec, lockout_sec)
        r_ip = dl.record_failed_login(ip_key, ip_max, window_sec, lockout_sec)
        with dl.engine.begin() as conn:
            dl.audit_event(
                conn, payload.username, "unknown", "login_failed",
                f"user:{payload.username}", "failed",
                "Intento de inicio de sesión rechazado", ip_address=ip_addr, module_name="Auth",
            )
        blocked_sec = max(r_user, r_ip)
        if blocked_sec > 0:
            return JSONResponse(
                status_code=429,
                content={"detail": "Demasiados intentos de inicio de sesión. Intente nuevamente más tarde."},
                headers={"Retry-After": str(blocked_sec)},
            )
        raise HTTPException(status_code=401, detail="Credenciales incorrectas o usuario inactivo")

    dl.clear_rate_limit(user_key)
    token = security.create_access_token({
        "sub": user["username"],
        "email": user["email"],
        "role": user["role"],
        "full_name": user["full_name"],
        "ver": int(user.get("token_version") or 1),
    })
    csrf_tok = security.create_csrf_token()
    max_age = security.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    response.set_cookie(
        key=security.SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=security.cookie_secure_flag(),
        samesite=security.cookie_samesite_policy(),
        path="/api",
        max_age=max_age,
    )
    response.set_cookie(
        key=security.CSRF_COOKIE_NAME,
        value=csrf_tok,
        httponly=False,
        secure=security.cookie_secure_flag(),
        samesite=security.cookie_samesite_policy(),
        path="/",
        max_age=max_age,
    )
    with dl.engine.begin() as conn:
        dl.audit_event(
            conn, user["email"], user["role"], "login_success",
            f"user:{user['username']}", "success",
            "Inicio de sesión JWT verificado", ip_address=ip_addr, module_name="Auth",
        )
    return {
        "access_token": token,
        "token_type": "bearer",
        "csrf_token": csrf_tok,
        "user": {
            "username": user["username"],
            "email": user["email"],
            "role": user["role"],
            "full_name": user["full_name"],
        }
    }


class LogoutAuditRequest(BaseModel):
    actor: str = Field(default="analyst@demo.local", max_length=160)
    role: str = Field(default="Analista de ciberseguridad", max_length=100)


@app.post("/api/v1/auth/logout")
def logout(payload: LogoutAuditRequest, request: Request, response: Response, current=Depends(get_current_user_optional)) -> dict[str, str]:
    ip_addr = _extract_client_ip(request)
    actor = current.get("email", payload.actor) if current else payload.actor
    role = current.get("role", payload.role) if current else payload.role
    if current and current.get("sub"):
        dl.bump_user_token_version(str(current["sub"]))
    response.delete_cookie(key=security.SESSION_COOKIE_NAME, path="/api")
    response.delete_cookie(key=security.CSRF_COOKIE_NAME, path="/")
    with dl.engine.begin() as conn:
        dl.audit_event(
            conn, actor, role, "logout", f"user:{actor}", "success",
            "Cierre de sesión de usuario y revocación de sesión JWT", ip_address=ip_addr, module_name="Auth",
        )
    return {"status": "logged_out"}


@app.get("/api/v1/auth/me")
def get_current_user(current: dict[str, Any] | None = Depends(get_current_user_optional)) -> dict[str, Any]:
    if not current:
        raise HTTPException(status_code=401, detail="Token no suministrado o inválido")
    return current


@app.get("/api/v1/users")
def get_users() -> dict[str, Any]:
    frame = user_frame().drop(columns=["hashed_password"], errors="ignore")
    return {"items": frame.where(frame.notna(), None).to_dict(orient="records"), "total": len(frame)}


@app.post("/api/v1/users", status_code=201)
def create_new_user(payload: UserCreateRequest, current=Depends(authenticated_user)) -> dict[str, Any]:
    authorize_payload(payload, current, 'users')
    try:
        created = create_user(
            payload.username, payload.email, payload.password, payload.full_name,
            payload.role, payload.actor, payload.actor_role
        )
        return {"status": "created", "user": created}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/v1/roles")
def get_roles() -> dict[str, Any]:
    frame = role_frame()
    return {"items": frame.where(frame.notna(), None).to_dict(orient="records"), "total": len(frame)}


# ==============================================================================
# ENDPOINTS DE SALUD Y MONITOREO (M15)
# ==============================================================================

@app.get("/api/v1/health")
def health() -> dict[str, Any]:
    return api_health()


@app.get("/api/v1/health/system")
def health_system() -> dict[str, Any]:
    return system_health_metrics()


@app.get("/api/v1/dashboard")
def dashboard() -> dict[str, Any]:
    return dashboard_metrics()


# ==============================================================================
# ENDPOINTS DE INVENTARIO Y HALLAZGOS (M05, M06, M08)
# ==============================================================================

@app.get("/api/v1/accounts")
def accounts(limit: int = Query(default=100, ge=1, le=1000), search: str | None = None) -> dict[str, Any]:
    frame = account_frame()
    if search:
        mask = frame.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False, regex=False)).any(axis=1)
        frame = frame[mask]
    frame = frame.head(limit).where(frame.notna(), None)
    return {"items": frame.to_dict(orient="records"), "total": int(len(frame))}


@app.get("/api/v1/findings")
def findings(status: str | None = None, severity: str | None = None, limit: int = Query(default=100, ge=1, le=1000)) -> dict[str, Any]:
    frame = finding_frame()
    if status:
        frame = frame[frame["status"] == status]
    if severity:
        frame = frame[frame["severity"] == severity]
    frame = frame.head(limit).where(frame.notna(), None)
    return {"items": frame.to_dict(orient="records"), "total": int(len(frame))}


@app.post("/api/v1/scans", status_code=201)
def scan(payload: ScanRequest, current=Depends(authenticated_user)) -> dict[str, Any]:
    authorize_payload(payload, current, 'write')
    return run_detection(payload.actor, payload.role)


@app.patch("/api/v1/findings/{finding_id}")
def patch_finding(finding_id: int, payload: FindingUpdate, current=Depends(authenticated_user)) -> dict[str, str]:
    authorize_payload(payload, current, 'write')
    try:
        update_finding(finding_id, payload.status, payload.owner, payload.actor, payload.role, payload.comment)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"status": "updated", "finding_id": str(finding_id)}


@app.post("/api/v1/findings/{finding_id}/explain")
def explain_finding(finding_id: int, payload: ScanRequest, current=Depends(authenticated_user)) -> dict[str, Any]:
    authorize_payload(payload, current, 'read')
    try:
        return explain_finding_langflow(finding_id, payload.actor, payload.role)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ==============================================================================
# ENDPOINTS DE ASISTENTE DE IA Y EXPLICABILIDAD (M07)
# ==============================================================================

@app.post("/api/v1/ai/explain/{finding_id}")
def explain_finding_heuristic(finding_id: int, current: dict[str, Any] | None = Depends(get_current_user_optional)) -> dict[str, Any]:
    actor = current["email"] if current else "anonymous@caso16.local"
    role = current["role"] if current else "Invitado"
    try:
        result = explain_finding_ai(finding_id)
        with dl.engine.begin() as conn:
            dl.audit_event(conn, actor, role, "explain_finding", f"finding:{finding_id}", "success", "Heurística determinista")
        return result
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/v1/integrations/n8n/trigger", status_code=201)
def run_n8n_pipeline(payload: ScanRequest, current=Depends(authenticated_user)) -> dict[str, Any]:
    authorize_payload(payload, current, 'write')
    return trigger_n8n_pipeline(payload.actor, payload.role)


# ==============================================================================
# ENDPOINTS DE GESTIÓN DE TICKETS Y REMEDIACIÓN (M09)
# ==============================================================================

@app.get("/api/v1/tickets")
def get_tickets(status: str | None = None, priority: str | None = None) -> dict[str, Any]:
    frame = ticket_frame()
    if status:
        frame = frame[frame["status"] == status]
    if priority:
        frame = frame[frame["priority"] == priority]
    frame = frame.where(frame.notna(), None)
    return {"items": frame.to_dict(orient="records"), "total": len(frame)}


@app.post("/api/v1/tickets", status_code=201)
def create_new_ticket(payload: TicketCreateRequest, current=Depends(authenticated_user)) -> dict[str, Any]:
    authorize_payload(payload, current, 'remediate')
    ticket_id = create_ticket(
        payload.finding_id, payload.title, payload.description,
        payload.priority, payload.owner, payload.sla_days, payload.actor, payload.role
    )
    return {"status": "created", "ticket_id": ticket_id}


@app.patch("/api/v1/tickets/{ticket_id}")
def patch_ticket(ticket_id: str, payload: TicketUpdateRequest, current=Depends(authenticated_user)) -> dict[str, str]:
    authorize_payload(payload, current, 'remediate')
    try:
        update_ticket(ticket_id, payload.status, payload.owner, payload.resolution_notes, payload.actor, payload.role)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"status": "updated", "ticket_id": ticket_id}


# ==============================================================================
# ENDPOINTS DE FUENTES DE DIRECTORIO Y POLÍTICAS (M04, M14)
# ==============================================================================

@app.get("/api/v1/directories")
def get_directories() -> dict[str, Any]:
    frame = directory_source_frame()
    return {"items": frame.where(frame.notna(), None).to_dict(orient="records"), "total": len(frame)}


@app.get("/api/v1/policies")
def get_policies() -> dict[str, Any]:
    frame = policy_frame()
    return {"items": frame.where(frame.notna(), None).to_dict(orient="records"), "total": len(frame)}


@app.patch("/api/v1/policies/{policy_id}")
def patch_policy(policy_id: int, payload: PolicyUpdateRequest, current=Depends(authenticated_user)) -> dict[str, str]:
    authorize_payload(payload, current, 'policies')
    update_policy(policy_id, payload.threshold_value, payload.is_active, payload.actor, payload.role)
    return {"status": "updated", "policy_id": str(policy_id)}


@app.get("/api/v1/exceptions")
def get_exceptions() -> dict[str, Any]:
    frame = exception_frame()
    return {"items": frame.where(frame.notna(), None).to_dict(orient="records"), "total": len(frame)}


@app.post("/api/v1/exceptions", status_code=201)
def create_new_exception(payload: ExceptionCreateRequest, current=Depends(authenticated_user)) -> dict[str, Any]:
    authorize_payload(payload, current, 'policies')
    exc_id = create_exception(
        payload.account_id, payload.rule_id, payload.justification,
        payload.approved_by, payload.days_valid, payload.actor, payload.role
    )
    return {"status": "created", "exception_id": exc_id}


# ==============================================================================
# ENDPOINTS DE AUDITORÍA (M03)
# ==============================================================================

@app.get("/api/v1/audit")
def get_audit_trail(
    limit: int = Query(default=100, ge=1, le=1000),
    actor: str | None = None,
    module: str | None = None,
    action: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    frame = audit_frame()
    if actor and "actor" in frame.columns:
        frame = frame[frame["actor"].astype(str).str.contains(actor, case=False, na=False)]
    if module and "module_name" in frame.columns:
        frame = frame[frame["module_name"].astype(str).str.contains(module, case=False, na=False)]
    if action and "action" in frame.columns:
        frame = frame[frame["action"].astype(str).str.contains(action, case=False, na=False)]
    if date_from and "occurred_at" in frame.columns:
        frame = frame[frame["occurred_at"].astype(str).str.slice(0, 10) >= date_from[:10]]
    if date_to and "occurred_at" in frame.columns:
        frame = frame[frame["occurred_at"].astype(str).str.slice(0, 10) <= date_to[:10]]
    frame = frame.head(limit)
    return {"items": frame.where(frame.notna(), None).to_dict(orient="records"), "total": len(frame)}


class NavigationAuditRequest(BaseModel):
    module_name: str = Field(min_length=1, max_length=100)
    actor: str = Field(default="analyst@demo.local", max_length=160)
    role: str = Field(default="Analista de ciberseguridad", max_length=100)


@app.post("/api/v1/audit/navigation")
def log_module_navigation(
    payload: NavigationAuditRequest,
    request: Request,
    current=Depends(get_current_user_optional),
) -> dict[str, str]:
    ip_addr = request.client.host if request.client else "127.0.0.1"
    actor = current.get("email", payload.actor) if current else payload.actor
    role = current.get("role", payload.role) if current else payload.role
    with dl.engine.begin() as conn:
        dl.audit_event(
            conn, actor, role, "module_navigation",
            f"module:{payload.module_name}", "success",
            f"Acceso al módulo {payload.module_name}",
            ip_address=ip_addr, module_name=payload.module_name,
        )
    return {"status": "recorded"}


# ==============================================================================
# ENDPOINT DE REPORTES GENERALES SOC (M11)
# ==============================================================================

@app.get("/api/v1/reports/export")
def export_general_report(format: str = Query(default="pdf", pattern="^(pdf|docx|xlsx)$"), actor: str = Query(default="auditor@demo.local")):
    from reporting import build_report
    from fastapi.responses import Response
    accounts = account_frame()
    findings = finding_frame()
    content = build_report(format, accounts, findings, actor)
    media_types = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    return Response(
        content=content,
        media_type=media_types[format],
        headers={"Content-Disposition": f'attachment; filename="CASO16_Reporte_General.{format}"'},
    )


# ==============================================================================
# ENDPOINT DE ASISTENTE CONVERSACIONAL SOC (TEXTO Y VOZ, BILINGÜE ES/EN)
# ==============================================================================

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    lang: str = Field(default="es", pattern="^(es|en)$")
    channel: str = Field(default="text", pattern="^(text|voice)$")
    actor: str = Field(default="analyst@demo.local", max_length=160)
    role: str = Field(default="Analista de ciberseguridad", max_length=100)


@app.get("/api/v1/chat/history")
def soc_chat_history(actor: str | None = None, limit: int = Query(default=40, ge=1, le=200)) -> dict[str, Any]:
    items = dl.get_chat_history(actor=actor, limit=limit)
    return {"items": items, "total": len(items)}


@app.post("/api/v1/chat")
def soc_chat(payload: ChatRequest, request: Request, current=Depends(get_current_user_optional)) -> dict[str, Any]:
    from gemini_service import process_chat_message

    actor = current.get("email", payload.actor) if current else payload.actor
    role = current.get("role", payload.role) if current else payload.role
    ip_addr = request.client.host if request.client else "127.0.0.1"

    metrics = dashboard_metrics()
    accounts_df = account_frame()
    findings_df = finding_frame()
    tickets_df = ticket_frame()

    total_acc = int(metrics.get("accounts", len(accounts_df)))
    orphans = int(metrics.get("orphans", 0))
    excessive = int(metrics.get("excessive", 0))
    svc_no_exp = int(metrics.get("service_no_expiry", 0))
    open_f = int(metrics.get("open_findings", len(findings_df)))
    crit_f = int((findings_df["severity"] == "Crítico").sum()) if "severity" in findings_df.columns else 0
    high_f = int((findings_df["severity"] == "Alto").sum()) if "severity" in findings_df.columns else 0
    open_t = int((tickets_df["status"] != "Cerrado").sum()) if len(tickets_df) and "status" in tickets_df.columns else 0

    top_rows = accounts_df.head(3).to_dict(orient="records") if len(accounts_df) else []
    top_names = ", ".join(f"{r.get('username')} (score {r.get('risk_score')})" for r in top_rows)

    telemetry = {
        "accounts": total_acc,
        "orphans": orphans,
        "excessive": excessive,
        "service_no_expiry": svc_no_exp,
        "open_findings": open_f,
        "critical_findings": crit_f,
        "high_findings": high_f,
        "open_tickets": open_t,
        "top_names": top_names,
    }

    ai_res = process_chat_message(payload.message, payload.lang, telemetry)
    reply = ai_res["reply"]
    action = ai_res.get("action")
    provider = ai_res.get("provider", "deterministic-fallback")

    try:
        dl.save_chat_message(actor, role, payload.channel, payload.lang, "user", payload.message.strip(), None, "user-input")
        dl.save_chat_message(actor, role, payload.channel, payload.lang, "bot", reply, action, provider)
        with dl.engine.begin() as conn:
            dl.audit_event(
                conn,
                actor,
                role,
                f"chatbot_{payload.channel}",
                f"lang:{payload.lang};provider:{provider}",
                "success",
                f"Consulta SOC ({payload.channel}/{payload.lang}): {payload.message[:120]}" + (f" [action={action}]" if action else ""),
                ip_address=ip_addr,
                module_name="SOC Chatbot",
            )
    except Exception:
        pass

    return {
        "reply": reply,
        "action": action,
        "provider": provider,
        "lang": payload.lang,
        "channel": payload.channel,
        "telemetry": {
            "accounts": total_acc,
            "open_findings": open_f,
            "critical_findings": crit_f,
            "orphans": orphans,
        },
    }



from api_extensions import make_router
from training_routes import training_router

app.include_router(make_router(authenticated_user))
app.include_router(training_router)

