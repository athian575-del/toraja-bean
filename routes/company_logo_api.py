import os
import uuid
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from core.db_adapter import db
from core.database.data_paths import UPLOAD_DIR
from core.auth import get_current_user
from core.time_helper import get_current_time_str
from core.audit_service import write_audit
from core.utils import validate_safe_image_upload, remove_upload_file_if_exists

router = APIRouter(tags=["Company Logo"])

_ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
_MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


@router.post("/api/settings/upload-logo")
async def upload_company_logo(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    """
    Mengunggah logo resmi perusahaan (1 Titik Tunggal).
    File disimpan di UPLOAD_DIR dan path '/uploads/...' disimpan ke tabel settings (key: company_logo).
    Hanya role 'owner' atau 'admin' yang berhak melakukan operasi ini.
    """
    role = str(user.get("role", "")).lower()
    if role not in ("owner", "admin"):
        raise HTTPException(403, "Hanya Administrator atau Owner yang berhak mengubah logo perusahaan.")

    content = await file.read()
    ext = validate_safe_image_upload(file.filename or "", content, max_bytes=_MAX_FILE_SIZE)

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    stored_filename = f"company_logo_{uuid.uuid4().hex[:12]}.{ext}"
    target_path = os.path.join(UPLOAD_DIR, stored_filename)

    with open(target_path, "wb") as f:
        f.write(content)

    logo_url = f"/uploads/{stored_filename}"
    now = get_current_time_str()
    username = user.get("username", "system")

    with db() as c:
        old_row = c.execute("SELECT value FROM settings WHERE key = 'company_logo'").fetchone()
        old_val = old_row["value"] if old_row else ""

        c.execute(
            """
            INSERT INTO settings (key, value, created_at, created_by, updated_at, updated_by)
            VALUES ('company_logo', ?, ?, ?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at,
                updated_by = excluded.updated_by
            """,
            (logo_url, now, username, now, username)
        )
        write_audit(
            c,
            table="settings",
            record_id="company_logo",
            action="UPDATE",
            old_value={"company_logo": old_val},
            new_value={"company_logo": logo_url},
            user=username,
        )

    if old_val and old_val != logo_url:
        remove_upload_file_if_exists(UPLOAD_DIR, old_val)

    return {"ok": True, "url": logo_url, "filename": stored_filename}


@router.delete("/api/settings/delete-logo")
def delete_company_logo(user: dict = Depends(get_current_user)):
    """
    Menghapus logo perusahaan yang tersimpan di settings.
    Hanya role 'owner' atau 'admin' yang berhak melakukan operasi ini.
    """
    role = str(user.get("role", "")).lower()
    if role not in ("owner", "admin"):
        raise HTTPException(403, "Hanya Administrator atau Owner yang berhak menghapus logo perusahaan.")

    now = get_current_time_str()
    username = user.get("username", "system")

    with db() as c:
        old_row = c.execute("SELECT value FROM settings WHERE key = 'company_logo'").fetchone()
        old_val = old_row["value"] if old_row else ""

        c.execute(
            """
            INSERT INTO settings (key, value, created_at, created_by, updated_at, updated_by)
            VALUES ('company_logo', '', ?, ?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = '',
                updated_at = excluded.updated_at,
                updated_by = excluded.updated_by
            """,
            (now, username, now, username)
        )
        write_audit(
            c,
            table="settings",
            record_id="company_logo",
            action="DELETE",
            old_value={"company_logo": old_val},
            new_value={"company_logo": ""},
            user=username,
        )

    if old_val:
        remove_upload_file_if_exists(UPLOAD_DIR, old_val)

    return {"ok": True, "detail": "Logo perusahaan berhasil dihapus."}
