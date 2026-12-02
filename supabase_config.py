"""Configuración aislada y segura para conexión SQLAlchemy a Supabase PostgreSQL.

- Lee credenciales exclusivamente desde variables de entorno privadas (.env o sistema).
- Codifica caracteres especiales de usuario/contraseña con urllib.parse.quote_plus.
- Fuerza SSL obligatorio (sslmode=require) y usa Session Pooler (puerto 5432).
- No modifica data_layer.py ni la base de datos local activa.
"""
from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

load_dotenv(Path(__file__).with_name(".env"), override=False)


def build_supabase_sqlalchemy_url() -> str:
    """Construye la URL SQLAlchemy para Supabase codificando credenciales de forma segura."""
    direct_url = os.getenv("SUPABASE_DB_URL", "").strip()
    if direct_url:
        if direct_url.startswith("postgresql://"):
            direct_url = "postgresql+psycopg2://" + direct_url[len("postgresql://"):]
        if "sslmode=" not in direct_url:
            sep = "&" if "?" in direct_url else "?"
            direct_url = f"{direct_url}{sep}sslmode=require"
        return direct_url

    host = os.getenv("SUPABASE_DB_HOST", "aws-1-us-east-2.pooler.supabase.com").strip()
    port = os.getenv("SUPABASE_DB_PORT", "5432").strip()
    dbname = os.getenv("SUPABASE_DB_NAME", "postgres").strip()
    user = os.getenv("SUPABASE_DB_USER", "").strip()
    password = os.getenv("SUPABASE_DB_PASSWORD", "")
    sslmode = os.getenv("SUPABASE_SSLMODE", "require").strip() or "require"

    if not user or not password:
        raise RuntimeError(
            "Faltan credenciales privadas en el entorno: configure SUPABASE_DB_USER y "
            "SUPABASE_DB_PASSWORD (o SUPABASE_DB_URL) en el archivo .env."
        )

    encoded_user = quote_plus(user)
    encoded_pass = quote_plus(password)
    return (
        f"postgresql+psycopg2://{encoded_user}:{encoded_pass}"
        f"@{host}:{port}/{dbname}?sslmode={quote_plus(sslmode)}"
    )


def create_supabase_test_engine() -> Engine:
    """Crea un Engine SQLAlchemy aislado con SSL obligatorio y pre-ping."""
    url = build_supabase_sqlalchemy_url()
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=0,
        connect_args={"sslmode": "require", "connect_timeout": 10},
        future=True,
    )
