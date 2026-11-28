# core/database/app_paths.py
# Tanggung jawab: path instalasi aplikasi (static files, assets)

import os
import sys


def is_compiled() -> bool:
    """Deteksi peluru perak apakah aplikasi ini adalah Executable"""
    if getattr(sys, 'frozen', False):
        return True
    if sys.argv and sys.argv[0].lower().endswith('.exe'):
        return True
    return False

def get_app_path() -> str:
    if is_compiled():
        return getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    else:
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def get_exec_dir() -> str:
    """Return lokasi fisik file executable (atau root jika raw python)"""
    if is_compiled():
        return os.path.dirname(os.path.abspath(sys.argv[0]))
    else:
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_DIR = get_app_path()
EXEC_DIR = get_exec_dir()
STATIC   = os.path.join(BASE_DIR, "static")
