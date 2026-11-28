import io
import os
import secrets
import sqlite3

import pytest
from fastapi.testclient import TestClient

import core.db_adapter as db_adapter
import main as main_mod
import payroll.routes.payroll_api_router as payroll_mod
import routes.company_logo_api as logo_mod
import routes.settings_api as settings_mod
from core.auth_login import SCOPE_FULL_OPERATIONAL, _get_secret, create_token, hash_password
from core.db_adapter import db, invalidate_schema_cache


_MIN_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.fixture()
def app_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave1b_test.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    ui_settings_file = tmp_path / "ui_settings.json"

    monkeypatch.setattr(db_adapter, "_get_active_db_path", lambda: str(db_file))
    monkeypatch.setattr(main_mod, "UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr(logo_mod, "UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr(payroll_mod, "UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr(settings_mod, "UI_SETTINGS_FILE", str(ui_settings_file))
    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) "
            "VALUES (10001, 'PST', 'Kantor Pusat', 1)"
        )
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10001')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('head_branch_id', '10001')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('company_name', 'CoffeeCo Test')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('npwp', '012345678901234')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_kas', '1110')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('auth_secret', 'test-secret-0123456789')")

        pw_hash = hash_password("Secret1234!")
        c.execute(
            "INSERT OR REPLACE INTO users (id, username, nama, password_hash, role, is_active, branch_id, access_scope) "
            "VALUES (1, 'owner1', 'Owner Satu', ?, 'owner', 1, 10001, 'GLOBAL')",
            (pw_hash,),
        )
        c.execute(
            "INSERT OR REPLACE INTO users (id, username, nama, password_hash, role, is_active, branch_id, access_scope) "
            "VALUES (2, 'TPL:Staff', 'Template Staff', '', 'viewer', 1, 10001, 'LOCAL')"
        )
        c.execute(
            "INSERT OR REPLACE INTO users (id, username, nama, password_hash, role, is_active, branch_id, access_scope) "
            "VALUES (3, 'staff1', 'Staff Biasa', ?, 'Staff', 1, 10001, 'LOCAL')",
            (pw_hash,),
        )
        c.execute(
            "INSERT OR REPLACE INTO user_permissions (user_id, module_key, can_view, can_create, can_edit, can_delete, can_post, can_void) "
            "VALUES (2, 'payroll', 1, 1, 0, 0, 0, 0)"
        )

        secret = _get_secret(c)
        owner_sid = secrets.token_hex(16)
        owner_token = create_token(
            "owner1", secret, scope=SCOPE_FULL_OPERATIONAL, sid=owner_sid, device_id="dev-owner", c=c
        )
        staff_sid = secrets.token_hex(16)
        staff_token = create_token(
            "staff1", secret, scope=SCOPE_FULL_OPERATIONAL, sid=staff_sid, device_id="dev-staff", c=c
        )

    client = TestClient(main_mod.app)
    yield {
        "client": client,
        "db_file": str(db_file),
        "upload_dir": upload_dir,
        "owner_token": owner_token,
        "owner_sid": owner_sid,
        "staff_token": staff_token,
        "staff_sid": staff_sid,
    }
    invalidate_schema_cache()


def test_k12_static_uploads_config_and_db_test_hardening(app_env):
    client = app_env["client"]
    upload_dir = app_env["upload_dir"]
    (upload_dir / "logo_ok.png").write_bytes(_MIN_PNG)
    (upload_dir / "evil.svg").write_text("<svg/>", encoding="utf-8")

    # /config unmounted -> 404
    assert client.get("/config/db_config.json").status_code == 404

    # /uploads without auth -> 401
    assert client.get("/uploads/logo_ok.png").status_code == 401

    # /uploads with gl_session cookie -> 200 + nosniff
    client.cookies.set("gl_session", app_env["staff_token"])
    resp_ok = client.get("/uploads/logo_ok.png")
    assert resp_ok.status_code == 200
    assert resp_ok.headers.get("x-content-type-options") == "nosniff"
    assert resp_ok.content == _MIN_PNG

    # /uploads dangerous extension -> 403
    client.cookies.set("gl_session", app_env["owner_token"])
    resp_svg = client.get("/uploads/evil.svg")
    assert resp_svg.status_code == 403
    client.cookies.clear()

    # /db-test: unauthenticated 401, non-reserved 403, reserved without dev flag 404
    assert client.get("/db-test").status_code == 401
    assert client.get("/db-test", headers={"Authorization": f"Bearer {app_env['staff_token']}"}).status_code == 403
    assert client.get("/db-test", headers={"Authorization": f"Bearer {app_env['owner_token']}"}).status_code == 404


def test_t25_r05_s37_upload_magic_bytes_and_cleanup(app_env):
    client = app_env["client"]
    upload_dir = app_env["upload_dir"]
    owner_hdr = {"Authorization": f"Bearer {app_env['owner_token']}"}
    staff_hdr = {"Authorization": f"Bearer {app_env['staff_token']}"}

    # SVG rejected
    r_svg = client.post(
        "/api/settings/upload-logo",
        headers=owner_hdr,
        files={"file": ("logo.svg", io.BytesIO(b"<svg></svg>"), "image/svg+xml")},
    )
    assert r_svg.status_code == 400

    # Forged PNG rejected (both logo and payroll upload-foto)
    r_fake_logo = client.post(
        "/api/settings/upload-logo",
        headers=owner_hdr,
        files={"file": ("fake.png", io.BytesIO(b"not-a-png"), "image/png")},
    )
    assert r_fake_logo.status_code == 400

    r_fake_foto = client.post(
        "/api/payroll/upload-foto",
        headers=staff_hdr,
        files={"file": ("fake.jpg", io.BytesIO(b"not-a-jpeg"), "image/jpeg")},
    )
    assert r_fake_foto.status_code == 400

    # Valid PNG upload + replacement cleanup + delete cleanup
    r_up1 = client.post(
        "/api/settings/upload-logo",
        headers=owner_hdr,
        files={"file": ("logo1.png", io.BytesIO(_MIN_PNG), "image/png")},
    )
    assert r_up1.status_code == 200
    f1 = upload_dir / r_up1.json()["filename"]
    assert f1.exists()

    r_up2 = client.post(
        "/api/settings/upload-logo",
        headers=owner_hdr,
        files={"file": ("logo2.png", io.BytesIO(_MIN_PNG), "image/png")},
    )
    assert r_up2.status_code == 200
    f2 = upload_dir / r_up2.json()["filename"]
    assert f2.exists()
    assert not f1.exists()

    r_del = client.delete("/api/settings/delete-logo", headers=owner_hdr)
    assert r_del.status_code == 200
    assert not f2.exists()


def test_k13_t26_session_revocation_commit_rotation_and_lockout(app_env):
    client = app_env["client"]

    # Heartbeat with mismatched X-Device-Id must revoke session persistently
    r_hb = client.post(
        "/api/auth/heartbeat",
        headers={"Authorization": f"Bearer {app_env['staff_token']}", "X-Device-Id": "wrong-dev"},
    )
    assert r_hb.status_code == 401
    with db() as c:
        s_row = c.execute(
            "SELECT revoked, revoked_reason FROM sessions WHERE session_id=?", (app_env["staff_sid"],)
        ).fetchone()
    assert s_row["revoked"] == 1
    assert s_row["revoked_reason"] == "device-mismatch"

    # Refresh token rotation revokes old session and rejects replay
    r_ref = client.post(
        "/api/auth/refresh-token",
        headers={"Authorization": f"Bearer {app_env['owner_token']}"},
    )
    assert r_ref.status_code == 200
    new_token = r_ref.json()["token"]
    assert new_token != app_env["owner_token"]

    r_replay = client.post(
        "/api/auth/refresh-token",
        headers={"Authorization": f"Bearer {app_env['owner_token']}"},
    )
    assert r_replay.status_code == 401

    # /me with mismatched X-Device-Id revokes the rotated session without nested db()
    r_me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {new_token}", "X-Device-Id": "bad-device"},
    )
    assert r_me.status_code == 401
    with db() as c:
        rev_row = c.execute(
            "SELECT revoked, revoked_reason FROM sessions WHERE session_id=?", (r_ref.json()["session_id"],)
        ).fetchone()
    assert rev_row["revoked"] == 1
    assert rev_row["revoked_reason"] == "device-mismatch"

    # Failed login increments and locks at 5th attempt (HTTP 423 Locked)
    for attempt in range(1, 6):
        r_bad = client.post(
            "/api/auth/login",
            json={"username": "staff1", "password": "WrongPassword!"},
        )
        assert r_bad.status_code == (423 if attempt == 5 else 401)


def test_k15_t39_settings_and_numbering_rbac_key_scoping(app_env):
    client = app_env["client"]
    staff_hdr = {"Authorization": f"Bearer {app_env['staff_token']}"}
    owner_hdr = {"Authorization": f"Bearer {app_env['owner_token']}"}

    # Non-reserved user blocked (403) on sensitive settings & numbering endpoints
    assert client.put(
        "/api/numbering-rules/journal",
        headers=staff_hdr,
        json={"prefix": "JRX", "sequence_padding": 3},
    ).status_code == 403
    assert client.post(
        "/api/numbering-rules/bulk-reset",
        headers=staff_hdr,
        json={"entities": ["journal"]},
    ).status_code == 403
    assert client.post(
        "/api/settings/db-config",
        headers=staff_hdr,
        json={"db_folder": "C:/tmp", "db_name": "test.db"},
    ).status_code == 403
    assert client.post(
        "/api/settings/ensure-folder",
        headers=staff_hdr,
        json={"path": str(app_env["upload_dir"])},
    ).status_code == 403
    assert client.post(
        "/api/settings/ui",
        headers=staff_hdr,
        json={"theme": {"mode": "dark"}},
    ).status_code == 403

    # Owner succeeds on UI settings & numbering rule + writes audit_log
    assert client.post(
        "/api/settings/ui",
        headers=owner_hdr,
        json={"theme": {"mode": "dark"}},
    ).status_code == 200
    assert client.put(
        "/api/numbering-rules/journal",
        headers=owner_hdr,
        json={"prefix": "JRN", "sequence_padding": 3},
    ).status_code == 200

    # Key-scoping on GET /api/settings (T-39)
    r_staff_set = client.get("/api/settings", headers=staff_hdr)
    assert r_staff_set.status_code == 200
    staff_keys = r_staff_set.json()
    assert staff_keys.get("company_name") == "CoffeeCo Test"
    assert "auth_secret" not in staff_keys
    assert "npwp" not in staff_keys
    assert "akun_kas" not in staff_keys

    r_owner_set = client.get("/api/settings", headers=owner_hdr)
    assert r_owner_set.status_code == 200
    owner_keys = r_owner_set.json()
    assert owner_keys.get("npwp") == "012345678901234"
    assert owner_keys.get("akun_kas") == "1110"
    assert "auth_secret" not in owner_keys


def test_k16_k17_backup_snapshot_and_raw_sql_patch_disabled(app_env, tmp_path):
    client = app_env["client"]
    owner_hdr = {"Authorization": f"Bearer {app_env['owner_token']}"}
    staff_hdr = {"Authorization": f"Bearer {app_env['staff_token']}"}

    # Backup & audit download produce valid SQLite files and clean up temp snapshots
    r_bak = client.get("/api/backup", headers=owner_hdr)
    assert r_bak.status_code == 200
    assert r_bak.content.startswith(b"SQLite format 3\x00")
    bak_copy = tmp_path / "verify_bak.db"
    bak_copy.write_bytes(r_bak.content)
    conn = sqlite3.connect(str(bak_copy))
    try:
        cnt = conn.execute("SELECT COUNT(*) FROM branches").fetchone()[0]
        assert cnt >= 2
    finally:
        conn.close()

    r_dl = client.get("/api/admin/db-audit/download", headers=owner_hdr)
    assert r_dl.status_code == 200
    assert r_dl.content.startswith(b"SQLite format 3\x00")

    # Non-reserved rejected on backup/download
    assert client.get("/api/backup", headers=staff_hdr).status_code == 403
    assert client.get("/api/admin/db-audit/download", headers=staff_hdr).status_code == 403

    # Raw SQL patch disabled -> 410
    r_patch = client.post(
        "/api/admin/db-audit/apply-patch",
        headers=owner_hdr,
        json={"sql": "SELECT 1;"},
    )
    assert r_patch.status_code == 410
