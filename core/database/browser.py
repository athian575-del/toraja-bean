# core/database/browser.py
# Tanggung jawab: utilitas untuk browse sistem file server (untuk UX folder picker)

import logging
import os
from typing import List, Dict

_log = logging.getLogger(__name__)


def list_drives() -> List[str]:
    """List semua drive di Windows (C:, D:, etc)."""
    import string
    drives = []
    for letter in string.ascii_uppercase:
        drive = f"{letter}:\\"
        if os.path.exists(drive):
            drives.append(drive)
    return drives

def browse_directory(path: str) -> Dict:
    """List subfolder dalam sebuah path."""
    if not path or path == "root":
        return {
            "current": "root",
            "parent": None,
            "folders": list_drives(),
            "is_drive_list": True
        }
    
    path = os.path.abspath(path)
    if not os.path.exists(path):
        return {"error": "Path tidak ditemukan"}
    
    try:
        items = os.listdir(path)
        folders = [d for d in items if os.path.isdir(os.path.join(path, d))]
        folders.sort()
        
        parent = os.path.dirname(path)
        if parent == path: # Kita di root drive
            parent = "root"
            
        return {
            "current": path,
            "parent": parent,
            "folders": folders,
            "is_drive_list": False
        }
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        return {"error": str(e)}

def ensure_directory(path: str) -> bool:
    """Pastikan directory ada, buat jika belum ada."""
    try:
        os.makedirs(path, exist_ok=True)
        return True
    except Exception:
        _log.error("Unhandled exception", exc_info=True)
        return False
