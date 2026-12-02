"""Migración idempotente de SQLite local hacia Supabase PostgreSQL para CASO16.

Conserva las 12 tablas, IDs originales, relaciones lógicas, usuarios RBAC,
tickets, historial, bitácora de auditoría y mensajes del chatbot SOC.

Uso previsto (NO ejecutar hasta completar auditoría y respaldo):
  python scripts/migrate_sqlite_to_supabase.py --dry-run
  python scripts/migrate_sqlite_to_supabase.py --execute
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert as pg_insert

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.migration_common import (  # noqa: E402
    DEFAULT_SQLITE_PATH,
    INSERT_ORDER,
    INT_PK_TABLES,
    build_caso16_metadata,
    coerce_value,
    open_sqlite_readonly,
)
from supabase_config import create_supabase_test_engine  # noqa: E402


def read_sqlite_table_rows(sqlite_conn, table) -> list[dict[str, Any]]:
    """Lee todas las filas de una tabla SQLite y convierte tipos hacia PostgreSQL."""
    col_names = [col.name for col in table.columns]
    cols_sql = ", ".join(f'"{name}"' for name in col_names)
    cursor = sqlite_conn.execute(f'SELECT {cols_sql} FROM "{table.name}"')
    rows: list[dict[str, Any]] = []
    for raw in cursor.fetchall():
        record = {col.name: coerce_value(col, raw[col.name]) for col in table.columns}
        rows.append(record)
    return rows


def sync_postgres_sequence(pg_conn, table_name: str) -> int:
    """Sincroniza la secuencia SERIAL/IDENTITY de `id` con MAX(id)."""
    sql = text(
        f"""
        SELECT setval(
            pg_get_serial_sequence(:table_name, 'id'),
            COALESCE((SELECT MAX(id) FROM "{table_name}"), 1),
            (SELECT COUNT(*) > 0 FROM "{table_name}")
        )
        """
    )
    return int(pg_conn.execute(sql, {"table_name": table_name}).scalar_one())


def run_migration(sqlite_path: Path, execute: bool) -> int:
    """Ejecuta dry-run o migración transaccional idempotente hacia Supabase."""
    metadata = build_caso16_metadata()
    sqlite_conn = open_sqlite_readonly(sqlite_path)

    try:
        integrity = sqlite_conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            print(f"[ERROR] PRAGMA integrity_check devolvió: {integrity}")
            return 1

        staged: dict[str, list[dict[str, Any]]] = {}
        for table_name in INSERT_ORDER:
            table = metadata.tables[table_name]
            staged[table_name] = read_sqlite_table_rows(sqlite_conn, table)

        print("=== RESUMEN DE LECTURA SQLITE (SOLO LECTURA) ===")
        for table_name in INSERT_ORDER:
            print(f"  {table_name}: {len(staged[table_name])} filas")

        if not execute:
            print("\n[DRY-RUN] No se realizaron cambios en Supabase PostgreSQL.")
            return 0

        pg_engine = create_supabase_test_engine()
        metadata.create_all(pg_engine)

        with pg_engine.begin() as pg_conn:
            for table_name in INSERT_ORDER:
                table = metadata.tables[table_name]
                rows = staged[table_name]
                if not rows:
                    print(f"  [SKIP] {table_name}: 0 filas")
                    continue

                stmt = pg_insert(table).values(rows).on_conflict_do_nothing(index_elements=["id"])
                result = pg_conn.execute(stmt)
                inserted = result.rowcount if result.rowcount is not None and result.rowcount >= 0 else len(rows)
                print(f"  [OK] {table_name}: {len(rows)} leídas, {inserted} insertadas (idempotente)")

            print("\n=== SINCRONIZACIÓN DE SECUENCIAS POSTGRESQL ===")
            for table_name in INT_PK_TABLES:
                seq_val = sync_postgres_sequence(pg_conn, table_name)
                print(f"  [SEQ] {table_name}.id -> {seq_val}")

        print("\n[OK] Migración completada. Ejecuta scripts/validate_supabase_migration.py para verificar.")
        return 0
    finally:
        sqlite_conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Migración idempotente SQLite -> Supabase PostgreSQL")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Lee y valida tipos sin escribir en Supabase")
    mode.add_argument("--execute", action="store_true", help="Crea tablas si faltan, migra filas y ajusta secuencias")
    parser.add_argument("--sqlite-path", type=Path, default=DEFAULT_SQLITE_PATH, help="Ruta a caso16.db")
    args = parser.parse_args()
    return run_migration(args.sqlite_path, execute=args.execute)


if __name__ == "__main__":
    raise SystemExit(main())
