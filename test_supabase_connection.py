"""Prueba aislada de conectividad a Supabase PostgreSQL mediante SQLAlchemy (SELECT 1).

No crea, modifica ni elimina tablas. No imprime ni registra credenciales.
"""
from __future__ import annotations

import os
import sys

from sqlalchemy import text

from supabase_config import create_supabase_test_engine


def main() -> int:
    host = os.getenv("SUPABASE_DB_HOST", "aws-1-us-east-2.pooler.supabase.com")
    port = os.getenv("SUPABASE_DB_PORT", "5432")
    dbname = os.getenv("SUPABASE_DB_NAME", "postgres")

    try:
        engine = create_supabase_test_engine()
    except RuntimeError as exc:
        print(f"[NO EJECUTADO] {exc}")
        return 2

    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar_one()
        print(f"[OK] Conexión SSL a Supabase verificada ({host}:{port}/{dbname}) -> SELECT 1 = {result}")
        return 0
    except Exception as exc:
        # Imprimir únicamente el tipo de error sin exponer URLs ni credenciales
        print(f"[ERROR] Falló la conexión a Supabase ({host}:{port}/{dbname}): {type(exc).__name__}")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
