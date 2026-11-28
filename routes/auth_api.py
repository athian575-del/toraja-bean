import hmac
import os
import secrets

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/auth", tags=["auth"])

LOCK_THRESHOLD = 5
LOCK_MINUTES = 15


class PasswordBody(BaseModel):
    password: str = Field(..., min_length=8, max_length=128)


class LoginBody(BaseModel):
    username: str
    password: str = Field(..., max_length=128)


class ChangePasswordBody(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


def _set_session_cookie(response: Response | None, token: str):
    if response is None:
        return
    secure = os.environ.get("GL_FORCE_HTTPS") == "1"
    response.set_cookie(
        key="gl_session",
        value=token,
        httponly=True,
        samesite="strict",
        path="/",
        secure=secure,
    )


def _clear_session_cookie(response: Response | None):
    if response is None:
        return
    response.delete_cookie(
        key="gl_session",
        path="/",
    )


def _extract_token(request: Request) -> str:
    auth = request.headers.get("Authorization", "")
    cookie_token = request.cookies.get("gl_session", "")
    if auth.startswith("Bearer gl-"):
        return auth[7:]
    if cookie_token.startswith("gl-"):
        return cookie_token
    if auth.startswith("Bearer "):
        raise HTTPException(401, "Format token tidak valid. Gunakan token gl- dari /api/auth/login.")
    raise HTTPException(401, "Header Authorization wajib diisi (Bearer token).")


def _parse_dt(s: str):
    if not s:
        return None
    from datetime import datetime
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except (ValueError, AttributeError):
            continue
    return None


def _now_str() -> str:
    from core.time_helper import get_current_time_str
    return get_current_time_str()


@router.get("/app-status")
def app_status():
    """Boot-status minimal untuk splash frontend (pre-login).

    CHICKEN-AND-EGG #2 (tersingkap sesi L3): AppContext boot mem-fetch
    GET /api/settings (full tabel settings, termasuk auth_secret) tanpa token
    -> 401 pasca penghapusan fallback admin -> client.js reload -> loop.
    Endpoint ini HANYA mengembalikan boolean status setup — TIDAK membocorkan
    isi settings. Full settings tetap harus login.
    """
    from core.db_adapter import db
    with db() as c:
        vals = {r["key"]: r["value"] for r in c.execute(
            "SELECT key, value FROM settings "
            "WHERE key IN ('current_branch_id','head_branch_id')").fetchall()}
        admin = c.execute(
            "SELECT password_hash FROM users WHERE username='admin'"
        ).fetchone()
    cur = str(vals.get("current_branch_id") or "0")
    head = str(vals.get("head_branch_id") or "0")
    setup_complete = cur not in ("", "0", "00000", "None")
    # is_default_admin: kredensial bawaan pabrik (password_hash kosong) masih
    # menguasai sistem — dipakai LoginPage untuk panduan login inisial.
    is_default_admin = bool(admin) and not (admin["password_hash"] or "")
    return {
        "setup_complete": setup_complete,
        "is_global_node": bool(setup_complete and cur == head),
        "is_default_admin": is_default_admin,
    }


@router.post("/bootstrap")
def bootstrap(body: PasswordBody):
    """Set password admin PERTAMA. Hanya aktif jika belum ada user ber-password."""
    from core.auth_login import hash_password, find_user_by_username
    from core.db_adapter import db
    with db() as c:
        existing = c.execute(
            "SELECT COUNT(*) AS n FROM users WHERE password_hash IS NOT NULL AND password_hash != ''"
        ).fetchone()
        if existing and existing["n"] > 0:
            raise HTTPException(403, "Bootstrap ditolak: sudah ada user dengan password.")
        admin = find_user_by_username(c, "admin")
        if not admin:
            raise HTTPException(404, "User 'admin' tidak ditemukan.")
        c.execute(
            "UPDATE users SET password_hash=?, updated_at=? WHERE id=?",
            (hash_password(body.password), _now_str(), admin["id"]),
        )
        # commit otomatis oleh db_adapter saat context exit sukses
    return {"ok": True, "detail": "Password admin berhasil diset. Endpoint bootstrap terkunci."}


@router.post("/login")
def login(body: LoginBody, request: Request = None, response: Response = None):
    from datetime import timedelta
    from core.auth_login import (
        verify_password, create_token, _get_secret, find_user_by_username,
        DEFAULT_INITIAL_USERNAME, DEFAULT_INITIAL_PASSWORD, SCOPE_SETUP_QUARANTINE,
    )
    from core.time_helper import get_current_time_str, utc_now
    from core.audit_service import write_audit
    from core.db_adapter import db

    device_id = ""
    user_agent = ""
    if request:
        device_id = (request.headers.get("X-Device-Id") or "").strip()
        user_agent = request.headers.get("User-Agent", "")
    if not device_id:
        device_id = secrets.token_hex(16)

    # PENTING: db_adapter melakukan ROLLBACK saat exception (termasuk HTTPException).
    # Semua write yang harus persist (fail counter, lock) HARUS commit dulu
    # (exit blok dengan sukses), baru HTTPException di-raise DI LUAR blok.
    outcome = None  # ("ok", payload) | ("bad", remaining, user, fails) | ("locked", retry_after, until_str, user, is_new)
    lock_expired_audit_info = None

    now_utc = utc_now()
    now_utc_naive = now_utc.replace(tzinfo=None)

    raw_uname = (body.username or "").strip()
    if raw_uname.upper().startswith("TPL:"):
        raise HTTPException(
            status_code=401,
            detail={
                "detail": "Username atau password salah.",
                "remaining_attempts": LOCK_THRESHOLD,
            },
        )

    with db() as c:
        user_row = find_user_by_username(c, body.username)
        if user_row and user_row["is_active"] != 0:
            c.lock_transaction_key(f"auth-login:{user_row['id']}")
            user_row = find_user_by_username(c, body.username)
        if not user_row or user_row["is_active"] == 0:
            # Hindari user-enumeration: respons sama untuk user tak ada & nonaktif
            outcome = ("bad", LOCK_THRESHOLD, None, None)
        else:
            user = dict(user_row)
            canonical_username = user["username"]
            lock_until_str = user.get("tanggal_kunci_berakhir") or ""
            lock_until = _parse_dt(lock_until_str)
            lock_just_expired = False

            if lock_until and lock_until > now_utc_naive:
                retry_after = max(0, int((lock_until - now_utc_naive).total_seconds()))
                outcome = ("locked", retry_after, lock_until_str, user, False)
            else:
                if lock_until_str:
                    # Kunci sebelumnya telah kedaluwarsa -> reset di DB
                    c.execute(
                        "UPDATE users SET tanggal_kunci_berakhir = NULL, jumlah_gagal_login = 0 WHERE id = ?",
                        (user["id"],),
                    )
                    lock_just_expired = True
                    lock_expired_audit_info = (user["id"], canonical_username, lock_until_str)
                    user["jumlah_gagal_login"] = 0
                    user["tanggal_kunci_berakhir"] = None

                stored_hash = user.get("password_hash") or ""
                # FRESH-DB ONBOARDING: kredensial bawaan pabrik (admin/admin)
                # hanya berlaku selama password_hash masih kosong. Login ini
                # menerbitkan token ber-scope SETUP_QUARANTINE — sesi terkunci
                # ke First-Run Wizard (lihat core/auth.py QUARANTINE_WHITELIST).
                if (
                    canonical_username == DEFAULT_INITIAL_USERNAME
                    and stored_hash == ""
                    and hmac.compare_digest(body.password.encode(), DEFAULT_INITIAL_PASSWORD.encode())
                ):
                    c.execute(
                        "UPDATE users SET jumlah_gagal_login=0, tanggal_kunci_berakhir=NULL, last_login=? WHERE id=?",
                        (_now_str(), user["id"]),
                    )
                    write_audit(
                        c, table="users", record_id=user["id"], action="UPDATE",
                        old_value={"jumlah_gagal_login": user.get("jumlah_gagal_login") or 0},
                        new_value={"username": canonical_username, "event": "LOGIN_SUCCESS"},
                        user=canonical_username,
                    )
                    sid = secrets.token_hex(32)
                    token = create_token(
                        canonical_username, _get_secret(c), scope=SCOPE_SETUP_QUARANTINE,
                        sid=sid, device_id=device_id, user_agent=user_agent, c=c
                    )
                    outcome = ("ok", {
                        "ok": True,
                        "token": token,
                        "session_id": sid,
                        "username": canonical_username,
                        "nama": user["nama"],
                        "role": user["role"],
                        "access_scope": user["access_scope"],
                        "branch_id": user["branch_id"],
                        "must_handover": True,
                        "is_quarantined": True,
                    })
                elif not verify_password(body.password, stored_hash):
                    prev_fails = user.get("jumlah_gagal_login") or 0
                    fails = 1 if lock_just_expired else (prev_fails + 1)
                    if fails >= LOCK_THRESHOLD:
                        until_dt = now_utc + timedelta(minutes=LOCK_MINUTES)
                        until_str = until_dt.strftime("%Y-%m-%d %H:%M:%S")
                        retry_after = max(0, int((until_dt - now_utc).total_seconds()))
                        c.execute(
                            "UPDATE users SET jumlah_gagal_login=?, tanggal_kunci_berakhir=? WHERE id=?",
                            (fails, until_str, user["id"]),
                        )
                        outcome = ("locked", retry_after, until_str, user, True)
                    else:
                        if lock_just_expired:
                            c.execute("UPDATE users SET jumlah_gagal_login=1 WHERE id=?", (user["id"],))
                        else:
                            c.execute(
                                "UPDATE users SET jumlah_gagal_login = COALESCE(jumlah_gagal_login, 0) + 1 WHERE id=?",
                                (user["id"],),
                            )
                        remaining = max(0, LOCK_THRESHOLD - fails)
                        outcome = ("bad", remaining, user, fails)
                else:
                    c.execute(
                        "UPDATE users SET jumlah_gagal_login=0, tanggal_kunci_berakhir=NULL, last_login=? WHERE id=?",
                        (_now_str(), user["id"]),
                    )
                    write_audit(
                        c, table="users", record_id=user["id"], action="UPDATE",
                        old_value={"jumlah_gagal_login": user.get("jumlah_gagal_login") or 0},
                        new_value={"username": canonical_username, "event": "LOGIN_SUCCESS"},
                        user=canonical_username,
                    )
                    sid = secrets.token_hex(32)
                    token = create_token(
                        canonical_username, _get_secret(c),
                        sid=sid, device_id=device_id, user_agent=user_agent, c=c
                    )
                    branch_row = c.execute(
                        "SELECT zona_waktu FROM branches WHERE branch_id = ?",
                        (user["branch_id"],),
                    ).fetchone()
                    zona_waktu = (branch_row["zona_waktu"] if branch_row and branch_row["zona_waktu"] else "Asia/Jakarta")
                    from core.permissions import effective_permissions_payload
                    perm_payload = effective_permissions_payload(c, user)
                    outcome = ("ok", {
                        "ok": True,
                        "token": token,
                        "session_id": sid,
                        "username": canonical_username,
                        "nama": user["nama"],
                        "role": perm_payload["role"],
                        "effective_permissions": perm_payload["effective_permissions"],
                        "access_scope": user["access_scope"],
                        "branch_id": user["branch_id"],
                        "worker_kode": user.get("anchor_1"),
                        "zona_waktu": zona_waktu,
                    })

    # Catat audit LOGIN_LOCK_EXPIRED jika terjadi pembersihan kunci kedaluwarsa
    if lock_expired_audit_info:
        u_id, u_canon, old_lock = lock_expired_audit_info
        from core.db_adapter import db as _db
        with _db() as _c:
            write_audit(
                _c, table="users", record_id=u_id, action="UPDATE",
                old_value={"tanggal_kunci_berakhir": old_lock},
                new_value={"username": u_canon, "event": "LOGIN_LOCK_EXPIRED"},
                user=u_canon,
            )

    # SESSIONS HOUSEKEEPING: buang sesi yang sudah dicabut lebih dari 30 hari.
    # Pembersihan operasional (bukan mutasi bisnis) — sengaja TIDAK di-audit
    # agar audit_log tetap berisi kejadian bermakna saja. Baris aktif tidak
    # pernah disentuh.
    _cutoff = (now_utc - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
    from core.db_adapter import db as _db
    with _db() as _c:
        _c.execute("DELETE FROM sessions WHERE revoked = 1 AND last_seen_at < ?", (_cutoff,))

    # Blok DB sudah exit sukses -> semua write ter-commit. Baru sekarang raise.
    if outcome[0] == "bad":
        remaining_attempts = outcome[1]
        user_info = outcome[2]
        new_fails = outcome[3]
        if user_info and new_fails is not None:
            from core.db_adapter import db as _db
            with _db() as _c:
                write_audit(
                    _c, table="users", record_id=user_info["id"], action="UPDATE",
                    old_value={"jumlah_gagal_login": user_info.get("jumlah_gagal_login") or 0},
                    new_value={"username": user_info["username"], "fails": new_fails, "event": "LOGIN_FAILED"},
                    user=user_info["username"],
                )
        raise HTTPException(
            status_code=401,
            detail={
                "detail": "Username atau password salah.",
                "remaining_attempts": remaining_attempts,
            },
        )

    if outcome[0] == "locked":
        retry_after_seconds = outcome[1]
        lock_until_str = outcome[2]
        user_info = outcome[3]
        is_new = outcome[4] if len(outcome) > 4 else False
        if user_info and is_new:
            from core.db_adapter import db as _db
            with _db() as _c:
                write_audit(
                    _c, table="users", record_id=user_info["id"], action="UPDATE",
                    old_value={"jumlah_gagal_login": user_info.get("jumlah_gagal_login") or 0},
                    new_value={"username": user_info["username"], "event": "LOGIN_LOCKOUT"},
                    user=user_info["username"],
                )
        raise HTTPException(
            status_code=423,
            detail={
                "detail": "Akun terkunci sementara.",
                "retry_after_seconds": retry_after_seconds,
                "locked_until": lock_until_str,
            },
        )

    _set_session_cookie(response, outcome[1]["token"])
    return outcome[1]



class OverrideAdminBody(BaseModel):
    """Langkah 1 First-Run Wizard: serah terima kredensial Superadmin."""
    username: str = Field(..., min_length=3, max_length=50)
    nama: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8, max_length=128)


@router.post("/override-admin")
def override_admin(request: Request, body: OverrideAdminBody):
    """Ganti identitas akun bawaan pabrik ('admin' tanpa password) dengan
    Superadmin baru. Hanya valid selama sistem dalam masa karantina
    (instalasi baru). Event tercatat di audit_log sebagai OVERRIDE_INITIAL_ADMIN.
    """
    from core.auth_login import (
        verify_token_full, _get_secret, hash_password, create_token,
        find_user_by_username, SCOPE_SETUP_QUARANTINE,
    )
    from core.db_adapter import db

    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer gl-"):
        raise HTTPException(401, "Header Authorization wajib diisi (Bearer token).")

    new_username = body.username.strip()
    new_nama = body.nama.strip()
    if not new_username or not new_nama:
        raise HTTPException(400, "Username dan nama wajib diisi.")

    with db() as c:
        requester, _scope, sid = verify_token_full(auth[7:], _get_secret(c))
        if not requester or not sid:
            raise HTTPException(401, "Token tidak valid atau kedaluwarsa.")

        # SESSION-HANDOVER GUARD: token pembawa wajib masih terikat sesi aktif
        # (menutup celah audit: token yang sesinya sudah dicabut tidak boleh
        # menyelesaikan handover).
        sess = c.execute(
            "SELECT device_id, user_agent, username, revoked FROM sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()
        if not sess or sess["revoked"] == 1:
            raise HTTPException(401, "Sesi telah dicabut atau kedaluwarsa.")

        # 1. Validasi sistem masih karantina (identitas node belum dideklarasikan)
        row = c.execute("SELECT value FROM settings WHERE key = 'current_branch_id'").fetchone()
        cur = str(row["value"]) if row else "0"
        if cur not in ("", "0", "00000", "None"):
            raise HTTPException(403, "Handover ditolak: sistem sudah aktif (bukan instalasi baru).")

        # 2. Akun bawaan pabrik wajib masih asli (password_hash kosong)
        target = find_user_by_username(c, "admin")
        if not target:
            raise HTTPException(404, "User 'admin' tidak ditemukan.")
        if (target["password_hash"] or "") != "":
            raise HTTPException(403, "Handover sudah dilakukan. Kredensial bawaan pabrik tidak tersedia lagi.")

        # 3. Username baru tidak boleh bentrok dengan user lain
        if new_username.lower() != "admin":
            clash = find_user_by_username(c, new_username)
            if clash and clash["id"] != target["id"]:
                raise HTTPException(409, f"Username '{new_username}' sudah digunakan.")

        # 4. Override atomik + jejak audit fail-closed (OVERRIDE_INITIAL_ADMIN)
        old_state = {"username": target["username"], "nama": target["nama"], "role": target["role"]}
        c.execute(
            "UPDATE users SET username=?, nama=?, password_hash=?, "
            "jumlah_gagal_login=0, tanggal_kunci_berakhir=NULL, updated_at=?, updated_by=? "
            "WHERE id=?",
            (new_username, new_nama, hash_password(body.password),
             _now_str(), requester, target["id"]),
        )
        from core.audit_service import write_audit
        write_audit(
            c, table="users", record_id=target["id"], action="UPDATE",
            old_value=old_state,
            new_value={"username": new_username, "nama": new_nama,
                       "event": "OVERRIDE_INITIAL_ADMIN"},
            user=requester,
        )

        # 5. HANDOVER-BINDING FIX: token baru MEWARISI sid + device_id sesi
        #    login wizard (bukan sesi acak baru). create_token TIDAK membuat
        #    baris baru untuk sid yang sudah ada (core/auth_login.py:122–123),
        #    jadi baris sesi di-UPDATE agar username/user_agent mengikuti
        #    identitas Superadmin baru. Akibat: request wizard berikutnya
        #    (POST /api/setup-node dengan X-Device-Id browser) KOKOH —
        #    device-mismatch self-revocation mustahil terjadi lagi.
        c.execute(
            "UPDATE sessions SET username = ?, user_agent = ? WHERE session_id = ?",
            (new_username, request.headers.get("User-Agent", ""), sid),
        )
        token = create_token(
            new_username, _get_secret(c), scope=SCOPE_SETUP_QUARANTINE,
            sid=sid, device_id=sess["device_id"],
            user_agent=request.headers.get("User-Agent", ""), c=c
        )
        from core.permissions import effective_permissions_payload
        perm_payload = effective_permissions_payload(c, target)

    return {
        "ok": True,
        "detail": "Superadmin berhasil ditetapkan.",
        "token": token,
        "username": new_username,
        "nama": new_nama,
        "role": perm_payload["role"],
        "effective_permissions": perm_payload["effective_permissions"],
        "must_handover": False,
        "is_quarantined": True,
    }


@router.post("/refresh-token")
def refresh_token(request: Request, response: Response = None):
    """Rotasi sesi: cabut sid lama (reason rotate), terbitkan sesi baru dengan
    device_id yang sama, token baru dan perbarui cookie.
    """
    from core.auth_login import verify_token_full, _get_secret, create_token, find_user_by_username, SCOPE_FULL_OPERATIONAL
    from core.db_adapter import db

    token = _extract_token(request)

    with db() as c:
        secret = _get_secret(c)
        username, _scope, old_sid = verify_token_full(token, secret)
        if not username or not old_sid:
            raise HTTPException(401, "Token tidak valid atau kedaluwarsa.")

        c.lock_transaction_key(f"auth-session:{old_sid}")
        sess = c.execute(
            "SELECT device_id, revoked FROM sessions WHERE session_id = ?",
            (old_sid,),
        ).fetchone()
        if not sess or sess["revoked"] == 1:
            raise HTTPException(401, "Sesi telah dicabut atau kedaluwarsa.")

        user = find_user_by_username(c, username)
        if not user or user["is_active"] == 0:
            raise HTTPException(401, "User tidak ditemukan atau tidak aktif.")

        # Revoke sesi lama secara atomik
        c.execute(
            "UPDATE sessions SET revoked = 1, revoked_reason = 'rotate' WHERE session_id = ? AND revoked = 0",
            (old_sid,),
        )
        if c.rowcount != 1:
            raise HTTPException(401, "Sesi sudah dirotasi atau dicabut.")

        # Sesi baru dengan device_id sama
        new_sid = secrets.token_hex(32)
        device_id = sess["device_id"]
        user_agent = request.headers.get("User-Agent", "")
        new_token = create_token(
            user["username"], secret, scope=SCOPE_FULL_OPERATIONAL,
            sid=new_sid, device_id=device_id, user_agent=user_agent, c=c
        )

        branch_row = c.execute(
            "SELECT zona_waktu FROM branches WHERE branch_id = ?",
            (user["branch_id"],),
        ).fetchone()
        zona_waktu = (branch_row["zona_waktu"] if branch_row and branch_row["zona_waktu"] else "Asia/Jakarta")
        from core.permissions import effective_permissions_payload
        perm_payload = effective_permissions_payload(c, user)

    _set_session_cookie(response, new_token)

    return {
        "ok": True,
        "token": new_token,
        "session_id": new_sid,
        "username": user["username"],
        "nama": user["nama"],
        "role": perm_payload["role"],
        "effective_permissions": perm_payload["effective_permissions"],
        "access_scope": user["access_scope"],
        "branch_id": user["branch_id"],
        "zona_waktu": zona_waktu,
        "must_handover": False,
        "is_quarantined": False,
    }


@router.post("/heartbeat")
def heartbeat(request: Request, response: Response = None):
    """Perpanjang sesi aktif (rolling TTL 12 jam) untuk token FULL_OPERATIONAL.
    Token karantina (SETUP_QUARANTINE) DITOLAK — tidak boleh upgrade scope lewat heartbeat.
    Memperbarui last_seen_at (jika stale > 60s) dan menerbitkan token baru dengan SID YANG SAMA.
    """
    from core.auth_login import (
        verify_token_full, _get_secret, create_token, find_user_by_username,
        SCOPE_FULL_OPERATIONAL,
    )
    from core.time_helper import utc_now
    from datetime import datetime
    from core.db_adapter import db

    token = _extract_token(request)

    with db() as c:
        secret = _get_secret(c)
        username, scope, sid = verify_token_full(token, secret)
        if not username or not sid:
            raise HTTPException(401, "Token tidak valid atau kedaluwarsa.")
        if scope != SCOPE_FULL_OPERATIONAL:
            raise HTTPException(401, "Heartbeat hanya untuk sesi operasional penuh.")

        sess = c.execute(
            "SELECT device_id, last_seen_at, revoked FROM sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()
        if not sess or sess["revoked"] == 1:
            raise HTTPException(401, "Sesi telah dicabut atau kedaluwarsa.")

        hdr_device = request.headers.get("X-Device-Id")
        if hdr_device:
            hdr_device = hdr_device.strip()
            if sess["device_id"] and hdr_device != sess["device_id"]:
                c.execute(
                    "UPDATE sessions SET revoked = 1, revoked_reason = 'device-mismatch' WHERE session_id = ?",
                    (sid,),
                )
                c.raw_conn().commit()
                raise HTTPException(401, "Device ID tidak cocok. Sesi telah dicabut.")

        user = find_user_by_username(c, username)
        if not user or user["is_active"] == 0:
            raise HTTPException(401, "User tidak ditemukan atau tidak aktif.")

        # Update last_seen_at jika stale > 60 detik
        now_utc = utc_now().replace(tzinfo=None)
        try:
            last_dt = datetime.strptime(sess["last_seen_at"], "%Y-%m-%d %H:%M:%S")
            if (now_utc - last_dt).total_seconds() > 60:
                c.execute("UPDATE sessions SET last_seen_at = ? WHERE session_id = ?", (_now_str(), sid))
        except Exception:
            c.execute("UPDATE sessions SET last_seen_at = ? WHERE session_id = ?", (_now_str(), sid))

        # Re-issue token dengan SID yang SAMA
        new_token = create_token(
            user["username"], secret, scope=SCOPE_FULL_OPERATIONAL,
            sid=sid, device_id=sess["device_id"], user_agent=request.headers.get("User-Agent", ""), c=c
        )

        branch_row = c.execute(
            "SELECT zona_waktu FROM branches WHERE branch_id = ?",
            (user["branch_id"],),
        ).fetchone()
        zona_waktu = (branch_row["zona_waktu"] if branch_row and branch_row["zona_waktu"] else "Asia/Jakarta")
        from core.permissions import effective_permissions_payload
        perm_payload = effective_permissions_payload(c, user)

    _set_session_cookie(response, new_token)

    return {
        "ok": True,
        "token": new_token,
        "session_id": sid,
        "username": user["username"],
        "nama": user["nama"],
        "role": perm_payload["role"],
        "effective_permissions": perm_payload["effective_permissions"],
        "access_scope": user["access_scope"],
        "branch_id": user["branch_id"],
        "zona_waktu": zona_waktu,
        "must_handover": False,
        "is_quarantined": False,
    }


@router.get("/me")
def me(request: Request):
    from core.auth_login import verify_token_full, _get_secret, find_user_by_username, SCOPE_SETUP_QUARANTINE
    from core.db_adapter import db

    token = _extract_token(request)
    with db() as c:
        username, scope, sid = verify_token_full(token, _get_secret(c))
        if not username or not sid:
            raise HTTPException(401, "Token tidak valid atau tidak memiliki identitas sesi.")

        session = c.execute(
            "SELECT session_id, username, device_id, revoked FROM sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()
        if not session or session["revoked"] == 1:
            raise HTTPException(401, "Sesi telah dicabut.")

        header_device_id = request.headers.get("X-Device-Id")
        if header_device_id and session["device_id"] and header_device_id != session["device_id"]:
            c.execute(
                "UPDATE sessions SET revoked = 1, revoked_reason = 'device-mismatch' WHERE session_id = ?",
                (sid,),
            )
            c.raw_conn().commit()
            raise HTTPException(401, "Device ID tidak cocok. Sesi telah dicabut.")

        user = find_user_by_username(c, username)
        if not user:
            raise HTTPException(401, "User tidak ditemukan.")
        u = dict(user)
        # Flag onboarding untuk frontend (AuthContext / App.jsx routing).
        row = c.execute("SELECT value FROM settings WHERE key = 'current_branch_id'").fetchone()
        cur = str(row["value"]) if row else "0"
        system_quarantined = cur in ("", "0", "00000", "None")
        u["is_quarantined"] = (scope == SCOPE_SETUP_QUARANTINE) or system_quarantined
        u["must_handover"] = (u.get("password_hash") or "") == ""
        u.pop("password_hash", None)

        from core.permissions import effective_permissions_payload
        perm_payload = effective_permissions_payload(c, user)
        u["role"] = perm_payload["role"]
        u["effective_permissions"] = perm_payload["effective_permissions"]
        u["worker_kode"] = user.get("anchor_1")

        branch_row = c.execute(
            "SELECT zona_waktu FROM branches WHERE branch_id = ?",
            (u.get("branch_id", 0),),
        ).fetchone()
        u["zona_waktu"] = (branch_row["zona_waktu"] if branch_row and branch_row["zona_waktu"] else "Asia/Jakarta")

        return u


@router.post("/logout")
def logout(request: Request, response: Response = None):
    """Logout sisi server: mencabut sesi aktif (reason logout), mencatat jejak audit,
    dan membersihkan cookie gl_session.
    """
    auth = request.headers.get("Authorization", "")
    cookie_token = request.cookies.get("gl_session", "")
    token = None
    if auth.startswith("Bearer gl-"):
        token = auth[7:]
    elif cookie_token.startswith("gl-"):
        token = cookie_token

    if token:
        from core.auth_login import verify_token_full, _get_secret, find_user_by_username
        from core.audit_service import write_audit
        from core.db_adapter import db
        with db() as c:
            secret = _get_secret(c)
            username, _scope, sid = verify_token_full(token, secret)
            if sid:
                c.execute(
                    "UPDATE sessions SET revoked = 1, revoked_reason = 'logout' WHERE session_id = ?",
                    (sid,),
                )
                if username:
                    user_row = find_user_by_username(c, username)
                    user_id = user_row["id"] if user_row else 0
                    write_audit(
                        c, table="users", record_id=user_id, action="UPDATE",
                        old_value={"session_id": sid},
                        new_value={"event": "LOGOUT", "session_id": sid},
                        user=username,
                    )

    _clear_session_cookie(response)
    return {"ok": True, "detail": "Berhasil logout."}


@router.post("/change-password")
def change_password(body: ChangePasswordBody, request: Request, response: Response = None):
    """Ganti kata sandi: verifikasi sandi saat ini (tanpa menyentuh counter lockout),
    hash sandi baru, cabut semua sesi user KECUALI sesi saat ini (reason password-change),
    catat audit PASSWORD_CHANGE tanpa membocorkan rahasia, dan terbitkan token baru.
    """
    from core.auth_login import (
        verify_token_full, _get_secret, find_user_by_username,
        verify_password, hash_password, create_token,
    )
    from core.audit_service import write_audit
    from core.db_adapter import db

    token = _extract_token(request)
    with db() as c:
        secret = _get_secret(c)
        username, scope, sid = verify_token_full(token, secret)
        if not username or not sid:
            raise HTTPException(401, "Token tidak valid atau kedaluwarsa.")

        sess = c.execute(
            "SELECT device_id, revoked FROM sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()
        if not sess or sess["revoked"] == 1:
            raise HTTPException(401, "Sesi telah dicabut.")

        user = find_user_by_username(c, username)
        if not user or user["is_active"] == 0:
            raise HTTPException(401, "User tidak ditemukan atau tidak aktif.")

        # Verifikasi kata sandi saat ini (salah -> 401, lockout counter TIDAK tersentuh)
        if not verify_password(body.current_password, user["password_hash"]):
            raise HTTPException(401, "Kata sandi saat ini salah.")

        # Hash sandi baru (Pydantic ChangePasswordBody memvalidasi panjang 8-128)
        new_hash = hash_password(body.new_password)
        c.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
            (new_hash, _now_str(), user["id"]),
        )

        # Revoke SEMUA sesi user ini KECUALI sesi saat ini (reason: password-change)
        c.execute(
            "UPDATE sessions SET revoked = 1, revoked_reason = 'password-change' WHERE username = ? AND session_id != ?",
            (user["username"], sid),
        )

        # Audit log PASSWORD_CHANGE: hanya marker, tanpa nilai rahasia
        write_audit(
            c, table="users", record_id=user["id"], action="UPDATE",
            old_value={"event": "PASSWORD_CHANGE_PREV"},
            new_value={"event": "PASSWORD_CHANGE", "status": "CHANGED"},
            user=user["username"],
        )

        # Terbitkan token & sesi aktif untuk sesi saat ini
        new_token = create_token(
            user["username"], secret, scope=scope,
            sid=sid, device_id=sess["device_id"], user_agent=request.headers.get("User-Agent", ""), c=c
        )

        branch_row = c.execute(
            "SELECT zona_waktu FROM branches WHERE branch_id = ?",
            (user["branch_id"],),
        ).fetchone()
        zona_waktu = (branch_row["zona_waktu"] if branch_row and branch_row["zona_waktu"] else "Asia/Jakarta")

    _set_session_cookie(response, new_token)

    return {
        "ok": True,
        "detail": "Kata sandi berhasil diperbarui.",
        "token": new_token,
        "session_id": sid,
        "username": user["username"],
        "zona_waktu": zona_waktu,
    }

