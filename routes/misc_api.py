# routes/misc_api.py — Utilitas: backup DB, health check
import json
import logging
import os
import shutil
import threading
import time
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
import core.db_adapter as db_adapter
from core.auth import get_current_user, require_module_view
from core.db_adapter import db, create_safe_sqlite_snapshot
from core.database import DB_PATH
from core.auditor import audit_integrity

_log = logging.getLogger(__name__)

_SAI_CACHE_TTL_SECONDS = 300.0
_sai_cache_lock = threading.Lock()
_sai_cache_entry: dict | None = None


def invalidate_version_audit_cache() -> None:
    """Reset cache hasil audit_integrity() untuk /api/version."""
    global _sai_cache_entry
    with _sai_cache_lock:
        _sai_cache_entry = None


def _get_cached_audit_integrity() -> tuple[str, list]:
    """Jalankan audit_integrity() dengan cache memori TTL 5 menit per active DB."""
    global _sai_cache_entry
    db_key = (
        db_adapter._get_active_db_path()
        if getattr(db_adapter, "DB_DRIVER", "sqlite") == "sqlite"
        and hasattr(db_adapter, "_get_active_db_path")
        else "postgresql"
    )
    now_mono = time.monotonic()
    with _sai_cache_lock:
        if (
            _sai_cache_entry is not None
            and _sai_cache_entry["db_key"] == db_key
            and (now_mono - _sai_cache_entry["ts"]) < _SAI_CACHE_TTL_SECONDS
        ):
            return _sai_cache_entry["status"], _sai_cache_entry["details"]

    sai_status, sai_details = audit_integrity()
    with _sai_cache_lock:
        _sai_cache_entry = {
            "db_key": db_key,
            "ts": time.monotonic(),
            "status": sai_status,
            "details": list(sai_details),
        }
    return sai_status, sai_details


router = APIRouter()


# ═══ Client Telemetry (Sistem Log Detail — docs/ACTIVE_SCOPE_LOG_DETAIL.md) ═══

class ClientLogBody(BaseModel):
    level: str = "ERR"
    page: str = ""
    action: str = ""
    method: str = ""
    endpoint: str = ""
    status: int | None = None
    msg: str = ""
    idem: str = ""


def _cap(v, n: int = 200) -> str:
    """Pagar anti-bocor & anti log-injection: tanpa newline, dipotong n karakter."""
    s = "" if v is None else str(v)
    return s.replace("\r", " ").replace("\n", " ")[:n]


@router.post("/api/log/client")
def log_client_event(body: ClientLogBody, user: dict = Depends(get_current_user)):
    """Terima laporan error/aksi mutasi dari frontend (Sistem Log Detail).

    Pagar (docs/ACTIVE_SCOPE_LOG_DETAIL.md):
      - TANPA payload form — frontend hanya mengirim metadata aksi.
      - Field dipotong 200 char; newline dilucuti (anti log-injection).
      - WAJIB token → baris ter-atribusi ke username.
      - Baris masuk server_err.log via logging root handler (FileHandler main.py).
    """
    level = "ERR" if body.level == "ERR" else "OK"
    line = (
        f"[CLIENT-{level}] user={_cap(user.get('username'), 50)} | "
        f"page={_cap(body.page)} | action={_cap(body.action)} | "
        f"{_cap(body.method, 8)} {_cap(body.endpoint)} | "
        f"status={body.status if body.status is not None else '-'} | "
        f"idem={_cap(body.idem, 40)} | msg={_cap(body.msg)}"
    )
    # .warning() dipilih sengaja: root logger default level WARNING — .info()
    # akan difilter di lingkungan tanpa basicConfig(INFO). Baris telemetry
    # wajib selalu lolos ke server_err.log di konfigurasi mana pun.
    logging.getLogger("client_telemetry").warning(line)
    return {"ok": True}


@router.get("/api/ping")
def ping():
    return {"ok": True, "app": "coffee.co GL"}


@router.get("/api/request-status/{key}")
def get_request_status(key: str, user: dict = Depends(get_current_user)):
    """Cek status eksekusi Idempotency-Key untuk recovery mutasi offline."""
    clean_key = (key or "").strip()
    if not clean_key or len(clean_key) > 128:
        raise HTTPException(status_code=400, detail="Idempotency key tidak valid.")

    with db() as c:
        rec = c.execute(
            "SELECT key, status_code, response_body, created_at "
            "FROM idempotency_keys WHERE key = ?",
            (clean_key,),
        ).fetchone()

    if not rec:
        return {
            "key": clean_key,
            "status": "NOT_FOUND",
            "status_code": None,
            "response": None,
            "created_at": None,
        }

    raw_body = rec["response_body"] or ""
    if not raw_body:
        return {
            "key": rec["key"],
            "status": "IN_PROGRESS",
            "status_code": rec["status_code"],
            "response": None,
            "created_at": rec["created_at"],
        }

    try:
        parsed_body = json.loads(raw_body)
    except ValueError:
        parsed_body = raw_body

    return {
        "key": rec["key"],
        "status": "COMPLETED",
        "status_code": rec["status_code"],
        "response": parsed_body,
        "created_at": rec["created_at"],
    }


@router.get("/api/version")
def get_version():
    """Mengambil informasi versi secara real-time dengan proteksi cache (SAI-DYNAMIC-CHECK)."""
    import json
    from core.db_adapter import db
    from fastapi.responses import JSONResponse

    if not getattr(db_adapter, "_SCHEMA_COMPATIBILITY_VERIFIED", True):
        invalidate_version_audit_cache()

    # 1. Cek versi fisik di database
    actual_dbv = 0
    try:
        with db() as c:
            row = c.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1").fetchone()
            if row:
                actual_dbv = row['version']
    except Exception as e:
        _log.warning(f"Gagal membaca schema_version dari DB: {e}")
        pass

    # 2. SAI Audit (Structural Integrity) — di-cache TTL 5 menit
    sai_status, sai_details = _get_cached_audit_integrity()

    from core.version import _VERSION_FILE, _DEFAULT_APP_NAME, _DEFAULT_GENERATION, _DEFAULT_REVISION, _DEFAULT_DBV, _DEFAULT_SCHEMA_INT

    # FIX OBS-T6 (2026-09-18): version.json kini dibaca SEKALI di sini —
    # _VERSION_FILE === BASE_DIR/version.json (core/version.py:12), bacaan
    # pertama yang lama dihapus karena hasilnya memang ditimpa blok ini.
    try:
        with open(_VERSION_FILE, "r") as f:
            v_data = json.load(f)
    except Exception as e:
        _log.warning(f"Gagal membaca version_file ({_VERSION_FILE}), pakai default kosong: {e}")
        v_data = {}

    app_name = v_data.get("app_name", _DEFAULT_APP_NAME)
    idiom_name = v_data.get("idiom_name", "")
    gen = v_data.get("generation", _DEFAULT_GENERATION)
    rev = v_data.get("revision", _DEFAULT_REVISION)
    db_ver = v_data.get("db_version", _DEFAULT_DBV)
    schema_int = v_data.get("schema_version_int", _DEFAULT_SCHEMA_INT)

    display_version = f"{gen}-{rev}"
    
    if idiom_name:
        full_identity = f"{app_name} ({idiom_name})"
    else:
        full_identity = f"{app_name} {display_version} ({db_ver})"

    content = {
        "app_name": app_name,
        "idiom_name": idiom_name,
        "display": display_version,
        "identity": full_identity,
        "db_expected": schema_int,
        "db_actual": actual_dbv,
        "db_label": db_ver,
        "sai_status": sai_status,
        "sai_details": sai_details
    }

    # FIX OBS-T7 (2026-09-18): print() diganti _log.warning — .warning() dipilih
    # sengaja agar baris SAI-LOG selalu lolos root logger default level WARNING
    # (doktrin yang sama dengan telemetry di atas; .info() akan terfilter).
    _log.warning(f"[SAI-LOG] Version Check: Expected={content['db_expected']}, Actual={content['db_actual']}, SAI={sai_status}")

    # 3. Kembalikan dengan header anti-cache agar browser tidak stale
    return JSONResponse(
        content=content,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache"
        }
    )


@router.get("/api/backup")
def backup_db(user: dict = Depends(get_current_user)):
    """Download backup file database. Gunakan sebelum input data besar."""
    if user.get("role") not in ("admin", "owner"):
        raise HTTPException(403, "Akses ditolak. Hanya admin atau owner yang diizinkan mengunduh backup.")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        tmp_path = create_safe_sqlite_snapshot()
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc))
    except RuntimeError as exc:
        raise HTTPException(501, str(exc))
    return FileResponse(
        tmp_path,
        media_type="application/octet-stream",
        filename=f"coffeecoGL_backup_{ts}.db",
        background=BackgroundTask(os.unlink, tmp_path),
    )


@router.get("/api/seed-manifest", dependencies=[Depends(require_module_view("admin"))])
def get_seed_manifest():
    """Mengambil isi config/seed_manifest.json secara real-time untuk audit DML di UI."""
    import json
    from core.database import BASE_DIR
    manifest_path = os.path.join(BASE_DIR, "config", "seed_manifest.json")
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            return {"error": f"Gagal membaca manifest: {str(e)}", "tables": []}
    return {"error": "File seed_manifest.json tidak ditemukan", "tables": []}

