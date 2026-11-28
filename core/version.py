# core/version.py
# ══════════════════════════════════════════════════════════════════════════════
# Centralized Version Control - Reads from version.json
# RCxx-vxx = Application/Logic Version
# DBV-xx   = Database Schema Version (Changes only if structure changes)
# ══════════════════════════════════════════════════════════════════════════════

import json
import os
from core.database.app_paths import BASE_DIR

_VERSION_FILE = os.path.join(BASE_DIR, "version.json")

# --- TRUE NATURAL VERSION CORE ---
# These are the single source of truth fallbacks if version.json is missing or corrupted.
_DEFAULT_APP_NAME = "coffee.co GL"
_DEFAULT_GENERATION = "RC29"
_DEFAULT_REVISION = "v9"
_DEFAULT_DBV = "DBV-87"
_DEFAULT_SCHEMA_INT = 87

def _load_version():
    try:
        with open(_VERSION_FILE, "r") as f:
            return json.load(f)
    except:
        return {
            "app_name": "Lima Telor Ceplok - Comfort Lunch",
            "idiom_name": "DB VERSION : KOPI TUBRUK",
            "generation": "RC29",
            "revision": "v9",
            "db_version": "DBV-87",
            "schema_version_int": 87,
            "last_updated": "2026-09-28"
        }

_data = _load_version()

APP_NAME = _data.get("app_name", _DEFAULT_APP_NAME)
IDIOM_NAME = _data.get("idiom_name", "")
GENERATION = _data.get("generation", _DEFAULT_GENERATION)
REVISION = _data.get("revision", _DEFAULT_REVISION)
DBV = _data.get("db_version", _DEFAULT_DBV)
SCHEMA_VERSION_INT = _data.get("schema_version_int", _DEFAULT_SCHEMA_INT)

# For UI and logs
DISPLAY_VERSION = f"{GENERATION}-{REVISION}"
if IDIOM_NAME:
    FULL_IDENTITY = f"{APP_NAME} ({IDIOM_NAME})"
else:
    FULL_IDENTITY = f"{APP_NAME} {DISPLAY_VERSION} ({DBV})"
