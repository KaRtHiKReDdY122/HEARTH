import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Config:
    DATABASE_DRIVER = os.getenv("HEARTH_DATABASE", "mysql").lower()
    MYSQL_CONFIG = {
        "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "database": os.getenv("MYSQL_DATABASE", "hearth_finance"),
        "user": os.getenv("MYSQL_USER", "hearth_app"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "charset": "utf8mb4",
    }
    SQLITE_PATH = os.getenv(
        "HEARTH_SQLITE_PATH", str(PROJECT_ROOT / "instance" / "hearth-local.sqlite3")
    )
    DEFAULT_USER_ID = int(os.getenv("HEARTH_DEFAULT_USER_ID", "1"))
    CURRENCY_CODE = os.getenv("HEARTH_CURRENCY", "USD").upper()
    JSON_SORT_KEYS = False
