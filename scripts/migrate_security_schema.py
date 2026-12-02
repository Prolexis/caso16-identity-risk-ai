"""Migración administrada y reversible de esquema de seguridad (Paso 20).

Agrega:
1. Columna `users.token_version` (INTEGER NOT NULL DEFAULT 1) para revocación real de JWT.
2. Tabla `auth_rate_limits` para rate limiting distribuido en PostgreSQL/SQLite.
3. Permisos mínimos y políticas RLS explícitas `TO caso16_app` en PostgreSQL.

Uso:
  python scripts/migrate_security_schema.py --upgrade
  python scripts/migrate_security_schema.py --downgrade
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from supabase_config import create_supabase_test_engine  # noqa: E402


def upgrade_postgres() -> None:
    admin_engine = create_supabase_test_engine()
    raw = admin_engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.execute(
            'ALTER TABLE "public"."users" ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 1'
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS "public"."auth_rate_limits" (
                bucket_key VARCHAR(180) PRIMARY KEY,
                attempts INTEGER NOT NULL DEFAULT 0,
                window_started_at TIMESTAMPTZ NOT NULL,
                locked_until TIMESTAMPTZ NULL,
                updated_at TIMESTAMPTZ NOT NULL
            )
            """
        )
        cur.execute('REVOKE ALL ON TABLE "public"."auth_rate_limits" FROM caso16_app')
        cur.execute('GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "public"."auth_rate_limits" TO caso16_app')
        cur.execute('ALTER TABLE "public"."auth_rate_limits" ENABLE ROW LEVEL SECURITY')

        for cmd in ("SELECT", "INSERT", "UPDATE", "DELETE"):
            pname = f"caso16_app_{cmd.lower()}_auth_rate_limits"
            cur.execute(f'DROP POLICY IF EXISTS "{pname}" ON "public"."auth_rate_limits"')
            if cmd == "INSERT":
                cur.execute(f'CREATE POLICY "{pname}" ON "public"."auth_rate_limits" FOR INSERT TO caso16_app WITH CHECK (true)')
            elif cmd == "UPDATE":
                cur.execute(f'CREATE POLICY "{pname}" ON "public"."auth_rate_limits" FOR UPDATE TO caso16_app USING (true) WITH CHECK (true)')
            else:
                cur.execute(f'CREATE POLICY "{pname}" ON "public"."auth_rate_limits" FOR {cmd} TO caso16_app USING (true)')

        raw.commit()
        cur.close()
        print("[OK] Upgrade de esquema de seguridad aplicado en Supabase PostgreSQL.")
    finally:
        raw.close()


def downgrade_postgres() -> None:
    admin_engine = create_supabase_test_engine()
    raw = admin_engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.execute('DROP TABLE IF EXISTS "public"."auth_rate_limits"')
        cur.execute('ALTER TABLE "public"."users" DROP COLUMN IF EXISTS token_version')
        raw.commit()
        cur.close()
        print("[OK] Downgrade de esquema de seguridad aplicado en Supabase PostgreSQL.")
    finally:
        raw.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Migración de esquema de seguridad (Paso 20)")
    grp = parser.add_mutually_exclusive_group(required=True)
    grp.add_argument("--upgrade", action="store_true")
    grp.add_argument("--downgrade", action="store_true")
    args = parser.parse_args()

    if args.upgrade:
        upgrade_postgres()
    else:
        downgrade_postgres()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
