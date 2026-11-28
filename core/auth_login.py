# core/auth_login.py — Login, password hashing, dan token stateless (Lapis Auth Fase L1)
# ─────────────────────────────────────────────────────────────────────────────
# Tidak ada tabel baru (menghindari schema-drift DBV-81).
# Hash password: hashlib.pbkdf2_hmac (stdlib) — codebase TIDAK punya bcrypt/passlib.
# Format tersimpan: "pbkdf2$<iterations>$<salt_hex>$<hash_hex>"
# Token: "gl-<b64url_payload>.<hex_hmac>" — payload JSON {u, e}, HMAC-SHA256.
# Secret: env GL_AUTH_SECRET → settings('auth_secret') → generate & simpan sekali.
# ─────────────────────────────────────────────────────────────────────────────
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

PBKDF2_ITERATIONS = 120_000
SALT_BYTES = 16
TOKEN_TTL_SECONDS = 12 * 3600

# ── Scope Token (First-Run Onboarding, 2026-09-04) ──────────────────────────
# FULL_OPERATIONAL : token penuh, seluruh endpoint operasional.
# SETUP_QUARANTINE : token karantina instalasi baru — hanya boleh mengakses
#                    whitelist onboarding (lihat core/auth.py QUARANTINE_WHITELIST).
SCOPE_FULL_OPERATIONAL = "FULL_OPERATIONAL"
SCOPE_SETUP_QUARANTINE = "SETUP_QUARANTINE"

# Kredensial bawaan pabrik untuk database baru (kolom users.password_hash == '').
# Hanya berlaku untuk login inisial menuju First-Run Wizard.
DEFAULT_INITIAL_USERNAME = "admin"
DEFAULT_INITIAL_PASSWORD = "admin"


def hash_password(password: str) -> str:
    if not password or len(password) < 8:
        raise ValueError("Password minimal 8 karakter.")
    if len(password) > 128:
        raise ValueError("Password maksimal 128 karakter.")
    salt = secrets.token_bytes(SALT_BYTES)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2${PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"


def find_user_by_username(c, raw: str):
    """Cari user secara case-insensitive dan toleran spasi di sekitarnya.

    Mengembalikan Row bila ditemukan, selain itu None.
    """
    cleaned = (raw or "").strip()
    if not cleaned:
        return None
    return c.execute(
        "SELECT * FROM users WHERE TRIM(username) COLLATE NOCASE = ?", (cleaned,)
    ).fetchone()


def verify_password(password: str, stored: str) -> bool:
    if not stored or not stored.startswith("pbkdf2$"):
        return False
    try:
        _, iters, salt_hex, hash_hex = stored.split("$")
        dk = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iters)
        )
        return hmac.compare_digest(dk.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


def _get_secret(c) -> str:
    env = os.environ.get("GL_AUTH_SECRET")
    if env:
        return env
    from core.settings import get_setting
    val = get_setting(c, "auth_secret", "")
    if val:
        return val
    val = secrets.token_hex(32)
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute(
        "INSERT OR REPLACE INTO settings (key, value, created_at, created_by, updated_at, updated_by) "
        "VALUES ('auth_secret', ?, ?, 'system', ?, 'system')",
        (val, now, now),
    )
    # commit dilakukan oleh db_adapter saat context `with db()` exit sukses;
    # adapter TIDAK punya method commit() (AttributeError jika dipanggil).
    return val


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def create_token(
    username: str,
    secret: str,
    ttl_seconds: int = TOKEN_TTL_SECONDS,
    scope: str = SCOPE_FULL_OPERATIONAL,
    sid: str | None = None,
    device_id: str | None = None,
    user_agent: str = "",
    c=None,
) -> str:
    if not sid:
        sid = secrets.token_hex(32)

    payload_dict = {
        "u": username,
        "e": int(time.time()) + ttl_seconds,
        "s": scope,
        "sid": sid,
    }
    payload = json.dumps(payload_dict, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()

    def _register(c_conn):
        existing = c_conn.execute("SELECT 1 FROM sessions WHERE session_id = ?", (sid,)).fetchone()
        if not existing:
            from core.time_helper import get_current_time_str
            now_str = get_current_time_str()
            dev_id = device_id or secrets.token_hex(16)
            ua = user_agent or ""
            c_conn.execute(
                """
                INSERT INTO sessions (session_id, username, device_id, user_agent, created_at, last_seen_at, revoked, revoked_reason)
                VALUES (?, ?, ?, ?, ?, ?, 0, '')
                """,
                (sid, username, dev_id, ua, now_str, now_str),
            )

    if c is not None:
        _register(c)
    else:
        from core.db_adapter import db
        with db() as conn:
            _register(conn)

    return f"gl-{_b64url(payload)}.{sig}"


def verify_token(token: str, secret: str) -> str | None:
    """Return username jika token valid & belum kedaluwarsa, selain itu None."""
    username, _scope, _sid = verify_token_full(token, secret)
    return username


def verify_token_scope(token: str, secret: str) -> tuple[str | None, str]:
    """
    Return (username, scope) jika token valid & belum kedaluwarsa, selain itu
    (None, FULL_OPERATIONAL). Mempertahankan 2-tuple untuk kompatibilitas.
    """
    username, scope, _sid = verify_token_full(token, secret)
    return username, scope


def verify_token_full(token: str, secret: str) -> tuple[str | None, str, str | None]:
    """
    Return (username, scope, sid) jika token valid & belum kedaluwarsa, selain itu
    (None, SCOPE_FULL_OPERATIONAL, None). Token tanpa 'sid' mengembalikan sid = None.
    """
    if not token or not token.startswith("gl-") or "." not in token:
        return None, SCOPE_FULL_OPERATIONAL, None
    try:
        payload_b64, sig = token[3:].rsplit(".", 1)
        payload = _b64url_decode(payload_b64)
        expect = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expect, sig):
            return None, SCOPE_FULL_OPERATIONAL, None
        data = json.loads(payload)
        if int(data.get("e", 0)) < int(time.time()):
            return None, SCOPE_FULL_OPERATIONAL, None
        return data.get("u"), data.get("s", SCOPE_FULL_OPERATIONAL), data.get("sid")
    except (ValueError, TypeError, json.JSONDecodeError):
        return None, SCOPE_FULL_OPERATIONAL, None
