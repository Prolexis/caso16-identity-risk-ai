"""Utilidades compartidas de esquema y conexión para migración SQLite -> Supabase."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import Boolean, Column, Date, DateTime, Integer, MetaData, String, Table, Text

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_PATH = BASE_DIR / "data" / "caso16.db"

INSERT_ORDER: list[str] = [
    "roles",
    "users",
    "directory_sources",
    "security_policies",
    "directory_accounts",
    "detection_runs",
    "findings",
    "tickets",
    "ticket_history",
    "security_exceptions",
    "audit_logs",
    "chat_messages",
]

INT_PK_TABLES: list[str] = [
    "roles",
    "users",
    "directory_sources",
    "security_policies",
    "directory_accounts",
    "findings",
    "ticket_history",
    "security_exceptions",
    "audit_logs",
    "chat_messages",
]


def build_caso16_metadata() -> MetaData:
    """Construye el MetaData equivalente a data_layer.py sin ejecutar init_db()."""
    metadata = MetaData()

    Table(
        "directory_accounts", metadata,
        Column("id", Integer, primary_key=True),
        Column("external_id", String(120), nullable=False, unique=True),
        Column("username", String(120), nullable=False),
        Column("display_name", String(180), nullable=False),
        Column("email", String(180)),
        Column("account_type", String(30), nullable=False),
        Column("source", String(80), nullable=False),
        Column("active", Boolean, nullable=False, default=True),
        Column("is_admin", Boolean, nullable=False, default=False),
        Column("justification_verified", Boolean, nullable=False, default=False),
        Column("is_duplicate", Boolean, nullable=False, default=False),
        Column("password_never_expires", Boolean, nullable=False, default=False),
        Column("privileged_roles", Text, nullable=False, default=""),
        Column("last_activity", Date),
        Column("review_at", Date),
        Column("risk_score", Integer, nullable=False, default=0),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "findings", metadata,
        Column("id", Integer, primary_key=True),
        Column("account_id", Integer, nullable=False),
        Column("rule_id", String(10), nullable=False),
        Column("title", String(240), nullable=False),
        Column("severity", String(20), nullable=False),
        Column("evidence_state", String(30), nullable=False),
        Column("status", String(30), nullable=False, default="Detectado"),
        Column("rationale", Text, nullable=False),
        Column("evidence", Text, nullable=False),
        Column("risk_score", Integer, nullable=False, default=0),
        Column("owner", String(160)),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "detection_runs", metadata,
        Column("id", String(40), primary_key=True),
        Column("source", String(80), nullable=False),
        Column("mode", String(30), nullable=False),
        Column("status", String(30), nullable=False),
        Column("accounts_processed", Integer, nullable=False, default=0),
        Column("findings_created", Integer, nullable=False, default=0),
        Column("started_at", DateTime(timezone=True), nullable=False),
        Column("finished_at", DateTime(timezone=True)),
    )

    Table(
        "audit_logs", metadata,
        Column("id", Integer, primary_key=True),
        Column("actor", String(160), nullable=False),
        Column("role", String(80), nullable=False),
        Column("action", String(100), nullable=False),
        Column("resource", String(180), nullable=False),
        Column("result", String(30), nullable=False),
        Column("details", Text, nullable=False),
        Column("ip_address", String(60), nullable=False, default="127.0.0.1"),
        Column("session_id", String(80), nullable=True),
        Column("module_name", String(100), nullable=True),
        Column("occurred_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "users", metadata,
        Column("id", Integer, primary_key=True),
        Column("username", String(120), unique=True, nullable=False),
        Column("email", String(180), unique=True, nullable=False),
        Column("hashed_password", String(255), nullable=False),
        Column("full_name", String(180), nullable=False),
        Column("role", String(80), nullable=False),
        Column("active", Boolean, nullable=False, default=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "roles", metadata,
        Column("id", Integer, primary_key=True),
        Column("name", String(80), unique=True, nullable=False),
        Column("description", String(255), nullable=False),
        Column("permissions", Text, nullable=False),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "tickets", metadata,
        Column("id", String(30), primary_key=True),
        Column("finding_id", Integer, nullable=True),
        Column("title", String(240), nullable=False),
        Column("description", Text, nullable=False),
        Column("status", String(30), nullable=False, default="Abierto"),
        Column("priority", String(20), nullable=False, default="Media"),
        Column("owner", String(160)),
        Column("sla_due_date", Date, nullable=False),
        Column("resolution_notes", Text),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "ticket_history", metadata,
        Column("id", Integer, primary_key=True),
        Column("ticket_id", String(30), nullable=False),
        Column("actor", String(160), nullable=False),
        Column("action", String(100), nullable=False),
        Column("details", Text, nullable=False),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "directory_sources", metadata,
        Column("id", Integer, primary_key=True),
        Column("name", String(100), unique=True, nullable=False),
        Column("domain", String(120), nullable=False),
        Column("server_url", String(200), nullable=False),
        Column("use_tls", Boolean, nullable=False, default=True),
        Column("status", String(30), nullable=False, default="Sincronizado"),
        Column("accounts_count", Integer, nullable=False, default=0),
        Column("last_sync_at", DateTime(timezone=True), nullable=False),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "security_policies", metadata,
        Column("id", Integer, primary_key=True),
        Column("code", String(40), unique=True, nullable=False),
        Column("name", String(180), nullable=False),
        Column("description", Text, nullable=False),
        Column("threshold_value", Integer, nullable=False),
        Column("unit", String(30), nullable=False, default="días"),
        Column("is_active", Boolean, nullable=False, default=True),
        Column("updated_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "security_exceptions", metadata,
        Column("id", Integer, primary_key=True),
        Column("account_id", Integer, nullable=False),
        Column("rule_id", String(10), nullable=False),
        Column("justification", Text, nullable=False),
        Column("approved_by", String(160), nullable=False),
        Column("expires_at", Date, nullable=False),
        Column("status", String(20), nullable=False, default="Activa"),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )

    Table(
        "chat_messages", metadata,
        Column("id", Integer, primary_key=True),
        Column("actor", String(160), nullable=False),
        Column("role", String(80), nullable=False),
        Column("channel", String(20), nullable=False, default="text"),
        Column("lang", String(10), nullable=False, default="es"),
        Column("sender", String(20), nullable=False),
        Column("message", Text, nullable=False),
        Column("action", String(50), nullable=True),
        Column("provider", String(60), nullable=True),
        Column("created_at", DateTime(timezone=True), nullable=False),
    )

    return metadata


def open_sqlite_readonly(sqlite_path: Path = DEFAULT_SQLITE_PATH) -> sqlite3.Connection:
    """Abre SQLite en modo solo lectura estricto."""
    resolved = sqlite_path.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"No se encontró la base SQLite: {resolved}")
    conn = sqlite3.connect(f"file:{resolved.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def coerce_value(col: Column, value: Any) -> Any:
    """Convierte valores SQLite (0/1, fechas ISO naive) al tipo PostgreSQL esperado."""
    if value is None:
        return None
    if isinstance(col.type, Boolean):
        return bool(value)
    if isinstance(col.type, DateTime):
        if isinstance(value, datetime):
            return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        dt = datetime.fromisoformat(str(value))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    if isinstance(col.type, Date):
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        return date.fromisoformat(str(value)[:10])
    return value
