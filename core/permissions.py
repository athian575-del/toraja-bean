# core/permissions.py — Single Source of Truth for Role-Template System
# ─────────────────────────────────────────────────────────────────────────────
# Manages free-form named permission templates stored as pseudo-users ('TPL:<name>')
# and their permission matrices in the existing user_permissions table.
# ─────────────────────────────────────────────────────────────────────────────

from __future__ import annotations
import json
import os
import sqlite3
from typing import Any
from fastapi import HTTPException

# ── CONSTANTS ─────────────────────────────────────────────────────────────────
TEMPLATE_PREFIX = "TPL:"
RESERVED_ROLES = frozenset({"owner", "admin"})   # Case-SENSITIVE, exact compare
LOCKED_TEMPLATE = "Owner"                        # Seeded, display-only
FLAGS = ("can_view", "can_create", "can_edit", "can_delete", "can_post", "can_void")
FLAG_FOR_METHOD = {
    "POST": "can_create",
    "PUT": "can_edit",
    "PATCH": "can_edit",
    "DELETE": "can_delete",
}
FLAG_TO_JSON = {
    "can_view": "view",
    "can_create": "create",
    "can_edit": "edit",
    "can_delete": "delete",
    "can_post": "post",
    "can_void": "void",
}
SEED_FLAG_KEY = "role_templates_seeded"
SEED_VERSION_KEY = "role_templates_seed_version"
SEED_VERSION = "3"


def template_username(name: str) -> str:
    """Returns the pseudo-user username for a template name."""
    return f"{TEMPLATE_PREFIX}{name}"


def is_reserved_role(role: str | None) -> bool:
    """Returns True if role is a reserved system role ('owner', 'admin')."""
    return bool(role and role in RESERVED_ROLES)


def get_actionable_module_keys() -> list[str]:
    """
    Returns sorted set of module_key values from routes.GL_ROUTERS excluding None.
    Imported lazily inside the function to avoid circular imports.
    Single source of truth for grantable keys.
    """
    from routes import GL_ROUTERS
    keys = {mod_key for _, mod_key in GL_ROUTERS if mod_key is not None}
    return sorted(keys)


def load_template_matrix(c: sqlite3.Cursor | Any, template_name: str) -> dict[str, dict[str, int]]:
    """
    Loads permission matrix for pseudo-user 'TPL:<template_name>'.
    Returns {module_key: {flag: 0/1}} for all granted/registered permissions.
    Empty dict if pseudo-user is missing.
    """
    if not template_name:
        return {}
    uname = template_username(template_name)
    rows = c.execute(
        """SELECT up.module_key, up.can_view, up.can_create, up.can_edit,
                  up.can_delete, up.can_post, up.can_void
           FROM users u
           JOIN user_permissions up ON up.user_id = u.id
           WHERE u.username = ?""",
        (uname,),
    ).fetchall()
    if not rows:
        return {}
    matrix: dict[str, dict[str, int]] = {}
    for r in rows:
        matrix[r["module_key"]] = {
            flag: int(r[flag] or 0) for flag in FLAGS
        }
    return matrix


def get_effective_matrix(c: sqlite3.Cursor | Any, user_row: Any) -> str | dict[str, dict[str, int]]:
    """
    Resolves effective matrix for user:
    - '*' when user role is reserved ('owner', 'admin')
    - dict matrix from pseudo-user TPL:<role> otherwise
    """
    role = ""
    if user_row:
        if isinstance(user_row, dict) or hasattr(user_row, "__getitem__"):
            role = user_row["role"]
        else:
            role = getattr(user_row, "role", "")
    role = (role or "").strip()
    if is_reserved_role(role):
        return "*"
    return load_template_matrix(c, role)


def matrix_is_subset(child: dict[str, dict[str, int]], parent: str | dict[str, dict[str, int]]) -> bool:
    """
    True iff for every module and flag granted in child, parent grants it too.
    Empty child is subset of anything. Parent == '*' grants everything.
    """
    if parent == "*":
        return True
    if not child:
        return True
    if not isinstance(parent, dict):
        return False
    for mod_key, child_flags in child.items():
        parent_flags = parent.get(mod_key, {})
        for flag in FLAGS:
            if child_flags.get(flag, 0) == 1 and parent_flags.get(flag, 0) != 1:
                return False
    return True


def validate_template_name(c: sqlite3.Cursor | Any, raw: str, current_name: str | None = None) -> str:
    """
    Validates template name according to Types §1:
    - 2–50 chars, trimmed (both ends)
    - Must NOT start with 'TPL:' in any casing
    - Must NOT equal 'owner' or 'admin' case-insensitively
    - Must NOT equal 'Owner' (locked template) when creating or renaming to it
    - Must NOT duplicate an existing template name case-insensitively
    Raises HTTPException(400/409) with Indonesian messages.
    """
    name = (raw or "").strip()
    if len(name) < 2 or len(name) > 50:
        raise HTTPException(400, "Nama template harus antara 2 hingga 50 karakter.")
    if name.upper().startswith(TEMPLATE_PREFIX):
        raise HTTPException(400, "Nama template tidak boleh diawali dengan 'TPL:'.")
    if name.lower() in {r.lower() for r in RESERVED_ROLES}:
        raise HTTPException(400, f"Nama template '{name}' tidak diizinkan karena merupakan role sistem khusus.")
    if name.lower() == LOCKED_TEMPLATE.lower():
        if current_name is None or current_name.lower() != LOCKED_TEMPLATE.lower():
            raise HTTPException(400, "Nama template 'Owner' dilindungi dan tidak dapat digunakan.")

    # Uniqueness check case-insensitively via COLLATE NOCASE
    target_username = template_username(name)
    row = c.execute(
        "SELECT id, username FROM users WHERE TRIM(username) = ? COLLATE NOCASE",
        (target_username,),
    ).fetchone()
    if row:
        if current_name is not None and row["username"].upper() == template_username(current_name).upper():
            pass  # Renaming to same template (e.g. case adjustments)
        else:
            raise HTTPException(409, f"Template dengan nama '{name}' sudah ada.")
    return name


def get_template_pseudo_user(c: sqlite3.Cursor | Any, name: str) -> Any:
    """Returns the user row for pseudo-user 'TPL:<name>', or None."""
    uname = template_username(name)
    return c.execute("SELECT * FROM users WHERE username = ?", (uname,)).fetchone()


def ensure_default_templates(c: sqlite3.Cursor | Any) -> None:
    """
    Ensures default role templates are seeded into users and user_permissions.
    Guarded by settings flag 'role_templates_seeded' so it runs exactly once
    per DB. Plus a version-gated HEAL (SEED_VERSION): fills preset matrices
    ONLY into built-in templates whose user_permissions are COMPLETELY empty
    (old DBs seeded before preset matrices existed).
    """
    row = c.execute("SELECT value FROM settings WHERE key = ?", (SEED_FLAG_KEY,)).fetchone()
    vrow = c.execute("SELECT value FROM settings WHERE key = ?", (SEED_VERSION_KEY,)).fetchone()
    seeded = bool(row and str(row["value"]) == "1")
    healed = bool(vrow and str(vrow["value"]) == SEED_VERSION)
    if seeded and healed:
        return

    from core.database.app_paths import BASE_DIR
    cfg_path = os.path.join(BASE_DIR, "config", "seed_role_templates.json")
    if not os.path.exists(cfg_path):
        return

    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return

    # FK guard: user_permissions.module_key is a FOREIGN KEY to
    # module_registry(module_key). The seeded matrices include 'sales'
    # (sales_router is mapped to module_key 'sales' in routes/__init__.py),
    # but no 'sales' row exists in module_registry. INSERT OR IGNORE into an
    # EXISTING table is seed data, NOT schema change — DBV stays 84.
    c.execute(
        "INSERT OR IGNORE INTO module_registry (module_key, label, is_active, created_by) "
        "VALUES ('sales', 'Penjualan', 1, 'system')"
    )

    from core.settings import get_current_branch_id
    current_branch = get_current_branch_id(c)

    templates = data.get("templates", [])

    if not seeded:
        for tpl in templates:
            name = tpl["name"]
            uname = template_username(name)
            matrix = tpl.get("matrix", {})

            c.execute(
                """INSERT OR IGNORE INTO users
                   (username, nama, password_hash, role, is_active, branch_id, created_by)
                   VALUES (?, ?, '', 'template', 0, ?, 'system')""",
                (uname, name, current_branch),
            )
            u_row = c.execute("SELECT id FROM users WHERE username = ?", (uname,)).fetchone()
            if u_row:
                u_id = u_row["id"]
                for mod_key, flags in matrix.items():
                    c.execute(
                        """INSERT OR IGNORE INTO user_permissions
                           (user_id, module_key, branch_id, can_view, can_create, can_edit,
                            can_delete, can_post, can_void, created_by)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'system')""",
                        (
                            u_id,
                            mod_key,
                            current_branch,
                            flags.get("can_view", 0),
                            flags.get("can_create", 0),
                            flags.get("can_edit", 0),
                            flags.get("can_delete", 0),
                            flags.get("can_post", 0),
                            flags.get("can_void", 0),
                        ),
                    )

    # TEMPLATE-MATRIX HEAL (audit finding 2026-09-17): DB lama yang di-seed
    # sebelum preset matriks ada memiliki template bawaan berupa NAMA TANPA
    # IZIN, dan flag 'role_templates_seeded' mencegah pengisian ulang. Heal
    # ini versi-terkunci (sekali per nilai SEED_VERSION) dan HANYA mengisi
    # template bawaan yang user_permissions-nya KOSONG — template yang sudah
    # diatur admin (berisi baris apa pun) TIDAK disentuh. Seed data, bukan
    # schema change — DBV tetap 84.
    if not healed:
        for tpl in templates:
            uname = template_username(tpl["name"])
            u_row = c.execute("SELECT id FROM users WHERE username = ?", (uname,)).fetchone()
            if not u_row:
                c.execute(
                    """INSERT OR IGNORE INTO users
                       (username, nama, password_hash, role, is_active, branch_id, created_by)
                       VALUES (?, ?, '', 'template', 0, ?, 'system')""",
                    (uname, tpl["name"], current_branch),
                )
                u_row = c.execute("SELECT id FROM users WHERE username = ?", (uname,)).fetchone()
            if not u_row:
                continue
            cnt = c.execute(
                "SELECT COUNT(*) AS n FROM user_permissions WHERE user_id = ?",
                (u_row["id"],),
            ).fetchone()["n"]
            if cnt:
                continue
            for mod_key, flags in tpl.get("matrix", {}).items():
                c.execute(
                    """INSERT OR IGNORE INTO user_permissions
                       (user_id, module_key, branch_id, can_view, can_create, can_edit,
                        can_delete, can_post, can_void, created_by)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'system')""",
                    (
                        u_row["id"],
                        mod_key,
                        current_branch,
                        flags.get("can_view", 0),
                        flags.get("can_create", 0),
                        flags.get("can_edit", 0),
                        flags.get("can_delete", 0),
                        flags.get("can_post", 0),
                        flags.get("can_void", 0),
                    ),
                )
        c.execute(
            "UPDATE settings SET value = ? WHERE key = ?",
            (SEED_VERSION, SEED_VERSION_KEY),
        )
        c.execute(
            "INSERT OR IGNORE INTO settings (key, value, created_by) VALUES (?, ?, 'system')",
            (SEED_VERSION_KEY, SEED_VERSION),
        )

    if not seeded:
        c.execute(
            "INSERT OR IGNORE INTO settings (key, value, created_by) VALUES (?, '1', 'system')",
            (SEED_FLAG_KEY,),
        )


def effective_permissions_payload(c: sqlite3.Cursor | Any, user_row: Any) -> dict[str, Any]:
    """
    Returns wire shape:
    {"role": ..., "effective_permissions": "*" | {module: ["view", "create", ...]}}
    """
    role = ""
    if user_row:
        if isinstance(user_row, dict) or hasattr(user_row, "__getitem__"):
            role = user_row["role"]
        else:
            role = getattr(user_row, "role", "")
    role = (role or "").strip()

    if is_reserved_role(role):
        return {"role": role, "effective_permissions": "*"}

    matrix = load_template_matrix(c, role)
    eff: dict[str, list[str]] = {}
    for mod_key, flags_dict in matrix.items():
        granted = [
            FLAG_TO_JSON[f]
            for f in FLAGS
            if flags_dict.get(f, 0) == 1 and f in FLAG_TO_JSON
        ]
        if granted:
            eff[mod_key] = granted
    return {"role": role, "effective_permissions": eff}


def delegation_allowed(c: sqlite3.Cursor | Any, actor_row: Any, target_template_name: str) -> bool:
    """
    Checks if actor is allowed to assign target_template_name:
    - Reserved actor -> True
    - Target template must exist and its matrix must be subset-or-equal of actor's effective matrix.
    - Missing target template -> False.
    """
    actor_role = ""
    if actor_row:
        if isinstance(actor_row, dict) or hasattr(actor_row, "__getitem__"):
            actor_role = actor_row["role"]
        else:
            actor_role = getattr(actor_row, "role", "")
    actor_role = (actor_role or "").strip()
    if is_reserved_role(actor_role):
        return True

    pseudo = get_template_pseudo_user(c, target_template_name)
    if not pseudo:
        return False

    target_matrix = load_template_matrix(c, target_template_name)
    actor_matrix = get_effective_matrix(c, actor_row)
    return matrix_is_subset(target_matrix, actor_matrix)
