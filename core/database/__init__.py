# core/database/__init__.py
# Re-export semua public symbols agar semua import lama tetap berjalan
# Contoh: from core.database import DB_PATH  ← tidak perlu diubah di file lain

from core.database.app_paths  import get_app_path, BASE_DIR, STATIC, get_exec_dir, EXEC_DIR
from core.database.data_paths import UPLOAD_DIR
from core.database.db_config  import load_db_config, save_db_config
from core.database.db_resolver import resolve_db_path, DB_PATH
from core.database.browser     import browse_directory, ensure_directory
from core.database.verifier    import verify_physical_schema

__all__ = [
    "get_app_path", "BASE_DIR", "STATIC",
    "get_exec_dir", "EXEC_DIR",
    "UPLOAD_DIR",
    "load_db_config", "save_db_config",
    "resolve_db_path", "DB_PATH",
    "browse_directory", "ensure_directory",
    "verify_physical_schema"
]

