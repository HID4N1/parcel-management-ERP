"""Local development settings. Use the existing SQLite database."""

import os
import tempfile

from .base import *  # noqa: F403,F401

DEBUG = True
ALLOWED_HOSTS = ALLOWED_HOSTS or ["localhost", "127.0.0.1"]
CSRF_TRUSTED_ORIGINS = list(set(CSRF_TRUSTED_ORIGINS + [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://192.168.1.132:3000",
]))
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3"),
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20},
        "TEST": {"NAME": os.getenv("DJANGO_TEST_DB_PATH", str(Path(tempfile.gettempdir()) / f"colisdex-tests-{os.getpid()}.sqlite3"))},
    }
}
AUTH_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
