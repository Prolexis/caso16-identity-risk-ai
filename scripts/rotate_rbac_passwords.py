"""Rotación segura e interactiva de contraseñas RBAC en Supabase PostgreSQL.

Características de seguridad:
- Conecta exclusivamente a Supabase PostgreSQL (supabase_config.create_supabase_test_engine).
- Usa el hashing PBKDF2-HMAC-SHA256 real de security.py.
- Solicita contraseñas de forma privada con getpass y confirmación obligatoria.
- Rechaza contraseñas débiles, conocidas (ej. 'demo'), iguales al usuario o reutilizadas entre cuentas.
- Nunca acepta contraseñas por CLI, ni imprime contraseñas o hashes.
- Ejecuta las actualizaciones en una transacción atómica sin alterar IDs ni roles.

Uso:
  python scripts/rotate_rbac_passwords.py
"""
from __future__ import annotations

import getpass
import string
import sys
from pathlib import Path

from sqlalchemy import select, update

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import security  # noqa: E402
from scripts.migration_common import build_caso16_metadata  # noqa: E402
from supabase_config import create_supabase_test_engine  # noqa: E402

WEAK_PASSWORDS = {
    "demo",
    "password",
    "password123",
    "admin",
    "admin123",
    "123456",
    "12345678",
    "caso16",
    "orphanhunter",
    "qwerty",
    "changeme",
}


def validate_password_strength(pwd: str, username: str, current_hash: str, seen_passwords: set[str]) -> str | None:
    """Valida complejidad, unicidad y rechazo de credenciales débiles o previas."""
    if len(pwd) < 12:
        return "Debe tener al menos 12 caracteres."
    lowered = pwd.lower()
    if lowered in WEAK_PASSWORDS or username.lower() in lowered:
        return "No puede ser una contraseña conocida, de demostración ni contener el nombre de usuario."
    if not any(c.islower() for c in pwd):
        return "Debe incluir al menos una letra minúscula."
    if not any(c.isupper() for c in pwd):
        return "Debe incluir al menos una letra mayúscula."
    if not any(c.isdigit() for c in pwd):
        return "Debe incluir al menos un dígito."
    if not any(c in string.punctuation for c in pwd):
        return "Debe incluir al menos un símbolo especial."
    if pwd in seen_passwords:
        return "No puede reutilizarse la misma contraseña entre los 6 usuarios RBAC."
    if security.verify_password(pwd, current_hash):
        return "La nueva contraseña no puede ser igual a la contraseña actual."
    return None


def main() -> int:
    if len(sys.argv) > 1:
        print("[ERROR] Este script no acepta argumentos ni contraseñas por línea de comandos.")
        return 1

    pg_engine = create_supabase_test_engine()
    if pg_engine.dialect.name != "postgresql":
        print("[ERROR] Destino inválido: se requiere PostgreSQL (Supabase).")
        return 1

    users_table = build_caso16_metadata().tables["users"]
    seen_passwords: set[str] = set()

    try:
        with pg_engine.begin() as conn:
            rows = conn.execute(
                select(
                    users_table.c.id,
                    users_table.c.username,
                    users_table.c.role,
                    users_table.c.hashed_password,
                ).order_by(users_table.c.id)
            ).fetchall()

            if len(rows) != 6:
                print(f"[ERROR] Se esperaban 6 usuarios RBAC y se encontraron {len(rows)}.")
                return 1

            print(f"Conectado a Supabase PostgreSQL. Se rotarán {len(rows)} cuentas RBAC (transacción atómica).")
            for uid, username, role, current_hash in rows:
                while True:
                    pwd = getpass.getpass(f"\nNueva contraseña para '{username}' ({role}): ")
                    err = validate_password_strength(pwd, username, current_hash, seen_passwords)
                    if err:
                        print(f"  [RECHAZADA] {err}")
                        continue
                    confirm = getpass.getpass(f"Confirmar contraseña para '{username}': ")
                    if pwd != confirm:
                        print("  [RECHAZADA] Las contraseñas no coinciden. Intenta nuevamente.")
                        continue
                    seen_passwords.add(pwd)
                    hashed = security.hash_password(pwd)
                    conn.execute(
                        update(users_table)
                        .where(users_table.c.id == uid)
                        .values(hashed_password=hashed, token_version=users_table.c.token_version + 1)
                    )
                    print(f"  [OK] '{username}' ({role}) preparado para commit.")
                    break

        print("\n[OK] Rotación completada en Supabase PostgreSQL para los 6 usuarios RBAC.")
        return 0
    except KeyboardInterrupt:
        print("\n[CANCELADO] Operación interrumpida. Transacción revertida sin cambios.")
        return 130
    except Exception as exc:
        print(f"\n[ERROR] Fallo durante la rotación ({type(exc).__name__}). Transacción revertida.")
        return 1
    finally:
        seen_passwords.clear()


if __name__ == "__main__":
    raise SystemExit(main())
