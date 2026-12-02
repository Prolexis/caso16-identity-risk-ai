"""Validación posterior de la migración SQLite -> Supabase PostgreSQL para CASO16.

Compara conteos por tabla, MAX(id), estado de secuencias PostgreSQL,
integridad referencial lógica (0 huérfanos) y muestras de registros.

Uso previsto (después de ejecutar la migración):
  python scripts/validate_supabase_migration.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.migration_common import (  # noqa: E402
    DEFAULT_SQLITE_PATH,
    INSERT_ORDER,
    INT_PK_TABLES,
    open_sqlite_readonly,
)
from supabase_config import create_supabase_test_engine  # noqa: E402

ORPHAN_CHECKS: list[tuple[str, str]] = [
    (
        "findings.account_id -> directory_accounts.id",
        """
        SELECT COUNT(*) FROM findings f
        LEFT JOIN directory_accounts a ON f.account_id = a.id
        WHERE a.id IS NULL
        """,
    ),
    (
        "tickets.finding_id (no nulo) -> findings.id",
        """
        SELECT COUNT(*) FROM tickets t
        LEFT JOIN findings f ON t.finding_id = f.id
        WHERE t.finding_id IS NOT NULL AND f.id IS NULL
        """,
    ),
    (
        "ticket_history.ticket_id -> tickets.id",
        """
        SELECT COUNT(*) FROM ticket_history th
        LEFT JOIN tickets t ON th.ticket_id = t.id
        WHERE t.id IS NULL
        """,
    ),
    (
        "security_exceptions.account_id -> directory_accounts.id",
        """
        SELECT COUNT(*) FROM security_exceptions se
        LEFT JOIN directory_accounts a ON se.account_id = a.id
        WHERE a.id IS NULL
        """,
    ),
    (
        "users.role -> roles.name",
        """
        SELECT COUNT(*) FROM users u
        LEFT JOIN roles r ON u.role = r.name
        WHERE r.name IS NULL
        """,
    ),
]


def validate_migration(sqlite_path: Path) -> int:
    """Compara SQLite (solo lectura) contra Supabase PostgreSQL sin modificar datos."""
    sqlite_conn = open_sqlite_readonly(sqlite_path)
    pg_engine = create_supabase_test_engine()
    failures = 0

    try:
        print("=== 1. CONTEO DE FILAS POR TABLA (SQLite vs Supabase) ===")
        with pg_engine.connect() as pg_conn:
            for table_name in INSERT_ORDER:
                sq_count = int(sqlite_conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0])
                pg_count = int(pg_conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).scalar_one())
                status = "OK" if sq_count == pg_count else "MISMATCH"
                if status != "OK":
                    failures += 1
                print(f"  [{status}] {table_name}: sqlite={sq_count}, supabase={pg_count}")

            print("\n=== 2. INTEGRIDAD REFERENCIAL LÓGICA EN SUPABASE ===")
            for label, sql in ORPHAN_CHECKS:
                orphans = int(pg_conn.execute(text(sql)).scalar_one())
                status = "OK" if orphans == 0 else "ORPHANS"
                if status != "OK":
                    failures += 1
                print(f"  [{status}] {label}: huérfanos={orphans}")

            print("\n=== 3. SECUENCIAS Y MAX(id) EN SUPABASE ===")
            for table_name in INT_PK_TABLES:
                sq_max = int(sqlite_conn.execute(f'SELECT COALESCE(MAX(id), 0) FROM "{table_name}"').fetchone()[0])
                pg_max = int(pg_conn.execute(text(f'SELECT COALESCE(MAX(id), 0) FROM "{table_name}"')).scalar_one())
                seq_last = pg_conn.execute(
                    text("SELECT last_value FROM pg_sequences WHERE sequencename = split_part(pg_get_serial_sequence(:t, 'id'), '.', 2)"),
                    {"t": table_name},
                ).scalar_one()
                if pg_max == 0 and seq_last is None:
                    ok = sq_max == 0
                    seq_display = "uninitialized(next=1)"
                else:
                    seq_int = int(seq_last)
                    ok = (sq_max == pg_max) and (seq_int >= max(pg_max, 1))
                    seq_display = str(seq_int)
                if not ok:
                    failures += 1
                print(f"  [{'OK' if ok else 'ERROR'}] {table_name}: sqlite_max={sq_max}, pg_max={pg_max}, seq_last={seq_display}")

            print("\n=== 4. MUESTRAS DE VERIFICACIÓN (SIN SECRETOS) ===")
            acc_sample = pg_conn.execute(text("SELECT id, username, account_type, risk_score FROM directory_accounts ORDER BY id LIMIT 3")).fetchall()
            fnd_sample = pg_conn.execute(text("SELECT id, account_id, rule_id, severity FROM findings ORDER BY id LIMIT 3")).fetchall()
            tck_sample = pg_conn.execute(text("SELECT id, finding_id, status, priority FROM tickets ORDER BY id LIMIT 3")).fetchall()
            print(f"  directory_accounts: {acc_sample}")
            print(f"  findings: {fnd_sample}")
            print(f"  tickets: {tck_sample}")

        print(f"\nResultado final de validación: {'EXITOSA (0 errores)' if failures == 0 else f'FALLIDA ({failures} errores)'}")
        return 0 if failures == 0 else 1
    finally:
        sqlite_conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida migración SQLite -> Supabase PostgreSQL")
    parser.add_argument("--sqlite-path", type=Path, default=DEFAULT_SQLITE_PATH, help="Ruta a caso16.db")
    args = parser.parse_args()
    return validate_migration(args.sqlite_path)


if __name__ == "__main__":
    raise SystemExit(main())
