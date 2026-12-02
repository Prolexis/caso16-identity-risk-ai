"""Environment validation; no production demo credentials."""
import os
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name('.env'), override=False)

_DEMO_MARKERS = ('demo', 'change-me', 'super-secret', 'changeme')


def _has_demo_marker(value: str) -> bool:
    lowered = value.lower()
    return any(marker in lowered for marker in _DEMO_MARKERS)


def validate_environment():
    if os.getenv('ENV', 'development').lower() != 'production':
        return

    secret_key = os.getenv('CASO16_SECRET_KEY', '').strip()
    if not secret_key or _has_demo_marker(secret_key):
        raise RuntimeError('CASO16_SECRET_KEY debe configurarse sin valores de demostración en producción')
    if len(secret_key) < 32:
        raise RuntimeError('CASO16_SECRET_KEY requiere al menos 32 caracteres')

    db_url = os.getenv('DATABASE_URL', '').strip()
    if not db_url or _has_demo_marker(db_url):
        raise RuntimeError('DATABASE_URL debe configurarse sin valores de demostración en producción')

    parsed = urlparse(db_url)
    if parsed.scheme.startswith('sqlite'):
        raise RuntimeError('SQLite no está permitido en producción; configure PostgreSQL en DATABASE_URL')
    if not parsed.scheme.startswith('postgresql'):
        raise RuntimeError('DATABASE_URL debe utilizar PostgreSQL en producción')

    sslmode = parse_qs(parsed.query).get('sslmode', [''])[0].strip().lower()
    if sslmode != 'require':
        raise RuntimeError('DATABASE_URL debe exigir sslmode=require en producción')

    pg_password = os.getenv('POSTGRES_PASSWORD', '').strip()
    if pg_password and _has_demo_marker(pg_password):
        raise RuntimeError('POSTGRES_PASSWORD debe configurarse sin valores de demostración en producción')

validate_environment()
