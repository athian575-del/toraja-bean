from core.time_helper import get_current_time_str, get_current_date_str
# core/database/db_config.py
# Tanggung jawab: baca dan tulis db_config.json

import logging
import os
import json
import datetime

from .app_paths import BASE_DIR, EXEC_DIR

_log = logging.getLogger(__name__)



def _config_path() -> str:
    # Prioritaskan config eksternal (di sebelah exe/script)
    ext_path = os.path.join(EXEC_DIR, "configdb", "db_settings.json")
    if os.path.exists(ext_path):
        return ext_path
    # Fallback ke config bawaan (bundled)
    return os.path.join(BASE_DIR, "configdb", "db_settings.json")


def load_db_config() -> dict:
    """Baca db_config.json. Return dict kosong jika tidak ada atau corrupt."""
    try:
        path = _config_path()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except json.JSONDecodeError as e:
        _log.error(f"Gagal memuat db_config karena JSON korup: {e}")
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            messagebox.showwarning("Konfigurasi Rusak", "File 'db_settings.json' rusak atau salah format.\nSistem akan memuat pengaturan default.", parent=root)
            root.destroy()
        except Exception:
            print(f"[!] File konfigurasi db_settings.json rusak: {e}")
    except Exception as e:
        _log.error(f"Gagal memuat db_config: {e}")
    return {}


def save_db_config(db_folder: str, db_name: str) -> None:
    """Tulis db_settings.json. Perubahan efektif setelah aplikasi di-restart."""
    payload = {
        "db_folder": db_folder,
        "db_name": db_name,
        "saved_at": get_current_time_str()
    }
    # Selalu simpan ke lokasi eksternal agar persisten
    path = os.path.join(EXEC_DIR, "configdb", "db_settings.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    try:
        from core.db_adapter import invalidate_schema_cache
        invalidate_schema_cache()
    except Exception:
        pass
