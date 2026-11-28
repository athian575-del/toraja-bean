# core/database/db_resolver.py
# Tanggung jawab: resolve path DB aktif dari berbagai sumber konfigurasi

import os

from .app_paths import BASE_DIR, EXEC_DIR
from .db_config import load_db_config


def resolve_db_path() -> str | None:
    """
    Return path DB aktif. Return None jika PostgreSQL dipakai.

    Urutan prioritas:
    1. DATABASE_URL env var
       - sqlite:///path  → extract path
       - lainnya         → return None (PostgreSQL — db_adapter handle)
    2. DB_FOLDER + DB_NAME env var (keduanya harus ada)
    3. db_settings.json di root/configdb/
    4. Default: root/dbx/coffee.db
    """
    # 1. DATABASE_URL
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url:
        if database_url.startswith("sqlite:///"):
            return database_url[len("sqlite:///"):]
        else:
            return None

    # 2. Env var eksplisit
    db_folder = os.getenv("DB_FOLDER", "").strip()
    db_name   = os.getenv("DB_NAME", "").strip()
    if db_folder and db_name:
        os.makedirs(db_folder, exist_ok=True)
        return os.path.join(db_folder, f"{db_name}.db")

    # 3. db_settings.json (configdb/)
    config     = load_db_config()
    cfg_folder = config.get("db_folder", "").strip()
    cfg_name   = config.get("db_name", "").strip()
    if cfg_name:
        if cfg_folder in ("", ".", "./", ".\\"):
            cfg_folder = os.path.join(EXEC_DIR, "dbx")
        elif not os.path.isabs(cfg_folder):
             cfg_folder = os.path.join(EXEC_DIR, cfg_folder)
        
        # Path Traversal Guard
        cfg_folder = os.path.abspath(cfg_folder)
        cfg_name = os.path.basename(cfg_name).replace(".db", "")
        
        return os.path.join(cfg_folder, f"{cfg_name}.db")

    # 4. Default: root/dbx/coffee.db
    default_dir = os.path.join(EXEC_DIR, "dbx")
    return os.path.join(default_dir, "coffee.db")


DB_PATH = resolve_db_path()
