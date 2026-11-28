# core/auth.py — Authentication & Authorization (Lapis 2 + Lapis 3)
# ─────────────────────────────────────────────────────────────────────────────
# Arsitektur riil (sejak F1/S-01, 2026-09-07 — TASK F memperbarui keterangan):
#   1. get_current_user      : DB-backed (Bearer gl-<token> / cookie), validasi
#                              sesi DB (revoked, device-match), gatekeeper karantina.
#   2. require_module(_view) : Backend API Lock — module_registry + matriks izin.
#   3. require_permission    : Fail-closed action-key guard (period/annual closing);
#                              truth source = settings `permission_<key>` (G-3,
#                              WP-2026-09-21-TASK-F) — BUKAN stub lagi.
# ─────────────────────────────────────────────────────────────────────────────

from datetime import datetime
import logging
from urllib.parse import urlparse
from fastapi import Depends, HTTPException, Request
from core.time_helper import utc_now, get_current_time_str

_log = logging.getLogger(__name__)

# ── QUARANTINE GATEKEEPER (First-Run Onboarding, 2026-09-04) ─────────────────
# Selama sistem masih masa setup (instalasi baru) ATAU token pembawa ber-scope
# SETUP_QUARANTINE, seluruh endpoint operasional DIBLOKIR (HTTP 403). Hanya
# whitelist onboarding berikut yang diizinkan — Zero Operational Leakage.
QUARANTINE_WHITELIST = frozenset({
    ("POST", "/api/setup-node"),           # Langkah 2 wizard: identitas node
    ("POST", "/api/auth/override-admin"),  # Langkah 1 wizard: serah terima superadmin
    ("POST", "/api/auth/refresh-token"),   # Upgrade token karantina -> penuh
    ("POST", "/api/auth/logout"),          # Logout (karantina tetap boleh logout)
    ("GET", "/api/auth/app-status"),       # Boot status (publik, boolean-only)
    ("GET", "/api/auth/me"),               # Identitas sesi
    ("GET", "/api/health/live"),           # Health probe (tanpa data operasional)
    ("GET", "/api/health/ready"),
    ("GET", "/api/health/version"),
})

_QUARANTINE_MSG = (
    "Akses Ditolak (Sistem Terkunci): Anda wajib menyelesaikan pergantian "
    "kredensial Superadmin dan Setup Identitas Node terlebih dahulu."
)


def _is_system_quarantined(c) -> bool:
    """Sistem dianggap karantina selama identitas node belum dideklarasikan."""
    row = c.execute("SELECT value FROM settings WHERE key = 'current_branch_id'").fetchone()
    val = str(row["value"]) if row else "0"
    return val in ("", "0", "00000", "None")


def is_csrf_violation(request: Request) -> bool:
    """
    CSRF guard decision function.
    Aturan: Request mutasi (POST, PUT, PATCH, DELETE) yang terautentikasi HANYA
    melalui cookie gl_session (tanpa header Authorization) wajib memiliki
    Origin atau Referer host yang persis sama dengan request Host.
    Klien berbasis header Authorization sepenuhnya exempt.
    """
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return False
    if request.headers.get("Authorization"):
        return False
    if "gl_session" not in request.cookies:
        return False
    if request.url.path in ("/api/auth/login", "/api/auth/bootstrap"):
        return False

    origin = request.headers.get("Origin") or request.headers.get("Referer")
    if not origin:
        return True

    try:
        parsed = urlparse(origin)
        origin_host = parsed.netloc or parsed.path
        req_host = request.headers.get("host", "").strip() or request.url.netloc

        if origin_host.lower() == req_host.lower():
            return False
        if origin_host.split(":")[0].lower() == req_host.split(":")[0].lower():
            return False
        return True
    except Exception:
        return True


def get_current_user(request: Request):
    """
    Dependency untuk mendapatkan user yang sedang login dari database.
    Mendukung header Authorization: Bearer gl-<token> atau cookie gl_session.
    Memvalidasi baris sesi di DB (exists, not revoked, device match) dan throttle last_seen_at.
    Gatekeeper karantina: token SETUP_QUARANTINE atau sistem yang belum di-setup
    hanya boleh mengakses QUARANTINE_WHITELIST — selain itu HTTP 403.
    """
    auth = request.headers.get("Authorization")
    cookie_token = request.cookies.get("gl_session")
    token = None

    if auth and auth.startswith("Bearer gl-"):
        token = auth[7:]
    elif auth and auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Format token tidak valid. Gunakan token gl- dari /api/auth/login.")
    elif cookie_token and cookie_token.startswith("gl-"):
        token = cookie_token
    else:
        raise HTTPException(
            status_code=401,
            detail="Header Authorization wajib diisi (Bearer token).",
        )

    from core.auth_login import verify_token_full, _get_secret, SCOPE_SETUP_QUARANTINE, find_user_by_username
    from core.db_adapter import db

    with db() as c:
        secret = _get_secret(c)
        username, scope, sid = verify_token_full(token, secret)
        if not username or not sid:
            raise HTTPException(status_code=401, detail="Token tidak valid atau kedaluwarsa")

        session = c.execute(
            "SELECT session_id, username, device_id, last_seen_at, revoked, revoked_reason FROM sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()

        if not session or session["revoked"] == 1:
            raise HTTPException(status_code=401, detail="Sesi telah dicabut")

        if (session["username"] or "").strip().lower() != (username or "").strip().lower():
            raise HTTPException(status_code=401, detail="Sesi tidak cocok dengan identitas token")

        header_device_id = request.headers.get("X-Device-Id")
        if header_device_id:
            header_device_id = header_device_id.strip()
            if session["device_id"] and header_device_id != session["device_id"]:
                c.execute(
                    "UPDATE sessions SET revoked = 1, revoked_reason = 'device-mismatch' WHERE session_id = ?",
                    (sid,),
                )
                c.raw_conn().commit()
                raise HTTPException(status_code=401, detail="Device ID tidak cocok. Sesi telah dicabut.")

        # Throttle update last_seen_at: hanya jika stale > 300 detik (5 menit)
        now_utc = utc_now().replace(tzinfo=None)
        try:
            last_seen_dt = datetime.strptime(session["last_seen_at"], "%Y-%m-%d %H:%M:%S")
            is_stale = (now_utc - last_seen_dt).total_seconds() > 300
        except Exception:
            is_stale = True

        user = find_user_by_username(c, username)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        if user["is_active"] == 0:
            raise HTTPException(status_code=401, detail="Akun telah dinonaktifkan.")

        # Gatekeeper karantina: cek scope token DAN state sistem.
        if scope == SCOPE_SETUP_QUARANTINE or _is_system_quarantined(c):
            route = (request.method, request.url.path)
            if route not in QUARANTINE_WHITELIST:
                raise HTTPException(status_code=403, detail=_QUARANTINE_MSG)

        if is_stale:
            now_str = get_current_time_str()
            if request.method in ("GET", "HEAD", "OPTIONS"):
                try:
                    c.execute(
                        "UPDATE sessions SET last_seen_at = ? WHERE session_id = ?",
                        (now_str, sid),
                    )
                except Exception as exc:
                    _log.warning("Non-blocking last_seen_at update skipped on %s: %s", request.method, exc)
                    try:
                        c.raw_conn().rollback()
                    except Exception:
                        pass
            else:
                c.execute(
                    "UPDATE sessions SET last_seen_at = ? WHERE session_id = ?",
                    (now_str, sid),
                )

        user_dict = dict(user)
        user_dict["session_id"] = sid
        return user_dict

# ── TASK F (WP-2026-09-21-TASK-F) — G-3: Option KEYS-IN-SETTINGS ──────────────
# Seed default = peta STUB_PERMISSION_MAP lama (perilaku identik, nol perubahan
# default). Truth source sesungguhnya: settings `permission_<action_key>` = JSON
# list role yang diizinkan. Owner dapat mengubahnya via PUT /api/settings (yang
# kini ter-autentikasi + ter-audit lewat TASK D) TANPA deploy ulang.
DEFAULT_ACTION_PERMISSIONS = {
    "period_init":                ["owner", "admin"],
    "period_lock":                ["owner", "admin"],
    "period_approve":             ["owner", "admin"],  # Diselaraskan: admin termasuk pemegang wewenang pengesahan
    "period_unlock":              ["owner", "admin"],  # Diselaraskan: admin termasuk pemegang wewenang pembukaan
    "period_self_approve":        [],                   # SoD default ketat: kosong secara default (F-PC-01 / V-14)
    "period_exception_request":   ["owner", "admin"],
    "period_exception_approve":   ["owner"],
    "period_exception_revoke":    ["owner"],
    "annual_closing_request":     ["owner", "admin"],
    "annual_closing_approve":     ["owner"],
    "annual_reopen_request":      ["owner", "admin"],
    "annual_reopen_approve":      ["owner"],
}


def require_permission(action_key: str):
    """
    Lapis 3 — fail-closed, DB-backed action-key guard (TASK F; sebelumnya stub
    passthrough). Truth source: settings `permission_<action_key>` (G-3 Option
    KEYS-IN-SETTINGS).
    - Unknown action_key → HTTP 403 (fail-closed; nama key disebut di detail).
    - Key dikenal tapi settings hilang → di-seed lazy dari
      DEFAULT_ACTION_PERMISSIONS (eks-STUB_PERMISSION_MAP).
    - Nilai settings malformed / bukan list → HTTP 403 (fail-closed).
    - Role HARUS tercantum dalam list (owner/admin tidak bypass otomatis — peta
      seed sudah meng-grant admin eksplisit hanya pada kunci yang memang boleh;
      perilaku identik dengan STUB sebelumnya).
    """
    def _permission_checker(user: dict = Depends(get_current_user)):
        import json
        key = str(action_key or "").strip()
        if key not in DEFAULT_ACTION_PERMISSIONS:
            raise HTTPException(
                status_code=403,
                detail=f"Akses Ditolak: action key '{key}' tidak dikenal (fail-closed).",
            )
        from core.db_adapter import db
        skey = f"permission_{key}"
        with db() as c:
            row = c.execute("SELECT value FROM settings WHERE key = ?", (skey,)).fetchone()
            if row:
                try:
                    allowed = json.loads(row["value"])
                    if not isinstance(allowed, list):
                        raise ValueError("bukan list role")
                except (TypeError, ValueError):
                    raise HTTPException(
                        status_code=403,
                        detail=f"Akses Ditolak: nilai '{skey}' tidak valid (fail-closed).",
                    )
            else:
                allowed = list(DEFAULT_ACTION_PERMISSIONS[key])
                c.execute(
                    "INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)",
                    (skey, json.dumps(allowed)),
                )
        role = (user.get("role") or "") if isinstance(user, dict) else ""
        if role not in allowed:
            raise HTTPException(status_code=403, detail="Akses Ditolak: Anda tidak memiliki izin untuk melakukan tindakan ini.")
        return True

    return _permission_checker

def require_module(module_key: str):
    """
    Dependency untuk Backend API Lock (Fase 3).
    Mencegah metode Tulis (POST/PUT/DELETE) jika modul tidak aktif atau user tidak memiliki izin.
    Jalur GET dibiarkan terbuka untuk transaksi lintas-tabel.
    """
    def _guard(request: Request, user: dict = Depends(get_current_user)):
        if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
            from core.db_adapter import db
            with db() as c:
                # 1. Cek kunci modul fisik (Fail-closed: modul harus terdaftar dan aktif)
                row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
                if not row:
                    raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
                if row['is_active'] == 0:
                    raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
                
                # 2. Cek izin level user (kecuali admin/owner yang otomatis bypass)
                role = user.get("role", "viewer")
                if role not in ["admin", "owner"]:
                    from core.permissions import get_effective_matrix, FLAG_FOR_METHOD
                    matrix = get_effective_matrix(c, user)
                    if matrix != "*":
                        module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
                        if not module_perms:
                            raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
                        
                        req_flag = FLAG_FOR_METHOD.get(request.method)
                        if req_flag and not module_perms.get(req_flag):
                            action_name = "CREATE" if request.method == "POST" else ("EDIT" if request.method in ["PUT", "PATCH"] else "DELETE")
                            raise HTTPException(status_code=403, detail=f"Akses Ditolak: Tidak memiliki izin {action_name} di modul '{module_key}'.")
        return True
    return _guard


def require_module_view(module_key: str):
    """
    View-side module gate (owner-ratified 2026-09-17). Unlike require_module
    (which enforces WRITE methods only), this enforces EVERY method: the
    module must be active in module_registry AND the caller must hold a
    'view' flag on the module in their effective matrix (reserved roles
    bypass via '*'). Used for read-sensitive surfaces such as the Dashboard.
    """
    def _guard(request: Request, user: dict = Depends(get_current_user)):
        from core.db_adapter import db
        with db() as c:
            row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
            if not row:
                raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
            if row['is_active'] == 0:
                raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
            role = user.get("role", "")
            if role not in ["admin", "owner"]:
                from core.permissions import get_effective_matrix
                matrix = get_effective_matrix(c, user)
                if matrix != "*":
                    module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
                    if not module_perms or not module_perms.get("can_view"):
                        raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
        return True
    return _guard


def is_field_mandor_user(user: dict | None) -> bool:
    """Return True jika user non-reserved merupakan Mandor/Operator Lapangan."""
    if not isinstance(user, dict):
        return False
    from core.permissions import is_reserved_role
    role = (user.get("role") or "").strip()
    if is_reserved_role(role):
        return False
    if role.lower() == "mandor lapangan":
        return True
    return bool((user.get("anchor_1") or "").strip())


def require_reserved_role():
    """Guard ketat khusus role reserved ('owner'/'admin')."""
    def _guard(user: dict = Depends(get_current_user)):
        from core.permissions import is_reserved_role
        if not user or not is_reserved_role(user.get("role")):
            raise HTTPException(status_code=403, detail="Akses ditolak: hanya Owner/Superuser.")
        return True
    return _guard


def require_non_field_mandor():
    """Menolak user Mandor/Lapangan pada seluruh metode di endpoint payroll kantor."""
    def _guard(user: dict = Depends(get_current_user)):
        if is_field_mandor_user(user):
            raise HTTPException(
                status_code=403,
                detail="Akses Ditolak: Akun lapangan hanya berwenang mengakses Portal Lapangan.",
            )
        return True
    return _guard


def require_any_module_view(*module_keys: str, block_field_mandor: bool = False):
    """
    Fail-closed multi-module view gate: lolos jika role reserved ('owner'/'admin')
    ATAU minimal satu module_key aktif di module_registry dan memiliki can_view=1
    pada effective matrix user.
    """
    keys = tuple(k for k in module_keys if k)

    def _guard(user: dict = Depends(get_current_user)):
        from core.db_adapter import db
        from core.permissions import is_reserved_role, get_effective_matrix

        role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
        if is_reserved_role(role):
            return True
        if block_field_mandor and is_field_mandor_user(user):
            raise HTTPException(
                status_code=403,
                detail="Akses Ditolak: Akun lapangan tidak diizinkan mengakses endpoint kantor ini.",
            )
        if not keys:
            raise HTTPException(status_code=403, detail="Akses Ditolak: Konfigurasi modul kosong.")

        with db() as c:
            placeholders = ",".join("?" for _ in keys)
            active_rows = c.execute(
                f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
                keys,
            ).fetchall()
            active_keys = {r["module_key"] for r in active_rows}
            if not active_keys:
                raise HTTPException(
                    status_code=403,
                    detail=f"Modul {list(keys)} sedang dikunci (Tidak Aktif). Hubungi Admin.",
                )
            matrix = get_effective_matrix(c, user)
            if matrix == "*":
                return True
            if isinstance(matrix, dict):
                for k in keys:
                    if k in active_keys and (matrix.get(k) or {}).get("can_view"):
                        return True
        raise HTTPException(
            status_code=403,
            detail=f"Akses Ditolak: Anda tidak memiliki izin lihat pada modul {list(keys)}.",
        )

    return _guard


def require_any_module_write(*module_keys: str, block_field_mandor: bool = False):
    """
    Fail-closed multi-module write gate: lolos jika role reserved ('owner'/'admin')
    ATAU minimal satu module_key aktif di module_registry dan user memegang izin
    tulis untuk metode HTTP terkait (POST->can_create, PUT/PATCH->can_edit,
    DELETE->can_delete) pada effective matrix user.
    """
    keys = tuple(k for k in module_keys if k)

    def _guard(request: Request, user: dict = Depends(get_current_user)):
        if request.method not in ["POST", "PUT", "DELETE", "PATCH"]:
            return True

        from core.db_adapter import db
        from core.permissions import is_reserved_role, get_effective_matrix, FLAG_FOR_METHOD

        role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
        if block_field_mandor and is_field_mandor_user(user):
            raise HTTPException(
                status_code=403,
                detail="Akses Ditolak: Akun lapangan tidak diizinkan melakukan mutasi kantor ini.",
            )
        if not keys:
            raise HTTPException(status_code=403, detail="Akses Ditolak: Konfigurasi modul kosong.")

        with db() as c:
            placeholders = ",".join("?" for _ in keys)
            active_rows = c.execute(
                f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
                keys,
            ).fetchall()
            active_keys = {r["module_key"] for r in active_rows}
            if not active_keys:
                raise HTTPException(
                    status_code=403,
                    detail=f"Modul {list(keys)} sedang dikunci (Tidak Aktif). Hubungi Admin.",
                )
            if is_reserved_role(role):
                return True
            matrix = get_effective_matrix(c, user)
            if matrix == "*":
                return True
            req_flag = FLAG_FOR_METHOD.get(request.method)
            if isinstance(matrix, dict) and req_flag:
                for k in keys:
                    if k in active_keys and (matrix.get(k) or {}).get(req_flag):
                        return True
        raise HTTPException(
            status_code=403,
            detail=f"Akses Ditolak: Anda tidak memiliki izin tulis pada modul {list(keys)}.",
        )

    return _guard

