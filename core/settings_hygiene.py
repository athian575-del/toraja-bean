"""
core/settings_hygiene.py — Audit & Pembersihan Terukur Konfigurasi `settings` (COA & Legacy Keys).

Prinsip:
1. Read-only audit by default (`audit_settings_hygiene`): mengukur seluruh tautan lintas tabel
   (COA, journal_lines aktif/total, inv_categories, bank_accounts, master mitra, dan key settings lain)
   tanpa memodifikasi satu baris pun.
2. Fail-closed validation: tidak mempromosikan akun COA yang melanggar PSAK (non-leaf, non-aktif,
   is_contra=1, HPP pada slot non-HPP, atau kategori laporan keliru) dan tidak menimpa konflik
   ketika key kanonik & key legacy berisi kode berbeda.
3. Mutual safety dengan backend runtime: key mirror yang masih diwajibkan modul aktif
   (seperti `akun_piutang_karyawan` pada Payroll upah_service) tidak dihapus, melainkan diaudit
   paritasnya terhadap sibling kanonik UI.
4. Full audit trail: setiap mutasi melalui `apply_settings_hygiene` wajib mencatat `audit_log`.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException

from core.audit_service import write_audit
from core.database.app_paths import BASE_DIR
from core.db_adapter import DB_DRIVER
from core.settings import assert_asset_coa, assert_expense_coa, assert_leaf_coa, assert_revenue_coa
from core.time_helper import get_current_time_str

# Key legacy yang telah digantikan oleh key kanonik modern di UI Pengaturan.
# Seluruh key legacy di bawah sudah dipensiunkan dari backend runtime dan seed_settings.json
# sehingga wajib dihapus (DELETE_ROW) setelah nilainya diverifikasi/dimigrasikan ke key kanonik.
SUPERSEDED_LEGACY_RULES: Dict[str, Dict[str, str]] = {
    "akun_selisih_pembulatan_persediaan": {
        "canonical_key": "akun_beban_selisih_persediaan",
        "clear_mode": "DELETE_ROW",
        "validator": "EXPENSE_NON_HPP",
        "reason": "Digantikan oleh slot kanonik 'akun_beban_selisih_persediaan' (PSAK 14 non-HPP, non-kontra).",
    },
    "akun_pph23_piutang": {
        "canonical_key": "akun_pph_dibayar_dimuka",
        "clear_mode": "DELETE_ROW",
        "validator": "BS_ASSET_NON_CONTRA",
        "reason": "Digantikan oleh slot kanonik 'akun_pph_dibayar_dimuka' di Pengaturan Akuntansi.",
    },
    "akun_piutang_karyawan": {
        "canonical_key": "akun_kasbon_employee",
        "clear_mode": "DELETE_ROW",
        "validator": "BS_ASSET_NON_CONTRA",
        "reason": "Digantikan oleh slot kanonik 'akun_kasbon_employee' (dan 'akun_kasbon_tk' khusus Tukang).",
    },
    "akun_dp_pelanggan": {
        "canonical_key": "akun_uang_muka_customer",
        "clear_mode": "DELETE_ROW",
        "validator": "BS_LIABILITY_NON_CONTRA",
        "reason": "Digantikan oleh slot kanonik 'akun_uang_muka_customer' di Pengaturan Akuntansi.",
    },
    "akun_pendapatan": {
        "canonical_key": "akun_pendapatan_utama",
        "clear_mode": "DELETE_ROW",
        "validator": "PL_REVENUE_NON_CONTRA",
        "reason": "Digantikan oleh slot kanonik 'akun_pendapatan_utama' / 'akun_pendapatan_proyek'.",
    },
}

# Key yatim/usang yang tidak memiliki konsumen aktif di backend maupun UI Pengaturan.
# Catatan: `akun_kasbon_karyawan` dicek dinamis terhadap `personnel_types.settings_key_kasbon`
# agar tidak pernah terhapus jika masih ditunjuk tabel jenis personalia.
DEAD_ORPHAN_CANDIDATES: Dict[str, str] = {
    "akun_dana_kerja_mandor": "Key warisan lama tanpa pembaca aktif di backend maupun _ALLOWED_SETTINGS_KEYS.",
    "akun_hpp": "Digantikan oleh inv_categories.coa_hpp_kode dan fallback UI inv_coa_hpp.",
    "akun_pajak_resto": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
    "akun_service_charge": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
    "pajak_resto_aktif": "Flag modul F&B lama; pajak daerah PB1 kini dikelola langsung melalui master tax_rates/tax_jenis.",
}

# Seluruh key alias/mirror lama sudah dipensiunkan ke SUPERSEDED_LEGACY_RULES.
BACKEND_MIRROR_PAIRS: Dict[str, Dict[str, str]] = {}

# Seluruh key akun COA resmi yang diakui sistem saat ini (selain SUPERSEDED, DEAD_ORPHAN, BACKEND_MIRROR).
ACTIVE_CANONICAL_COA_KEYS: frozenset[str] = frozenset({
    "akun_kas", "akun_piutang", "akun_um_vendor", "akun_kas_kecil",
    "akun_hutang", "akun_beban_mhd", "akun_tk_langsung", "akun_gaji",
    "akun_ppn_masukan", "akun_ppn_keluaran", "akun_pph21", "akun_pph23",
    "akun_pph_dibayar_dimuka", "akun_pph2529", "akun_pph_badan",
    "akun_uang_muka_customer", "akun_pph_final_umkm", "akun_beban_pph_final_umkm",
    "akun_beban_pph_final_konstruksi", "akun_hutang_pph_final_konstruksi",
    "akun_hutang_gaji_employee", "akun_kasbon_employee",
    "akun_potongan_lain", "akun_potongan_lain_tk", "akun_beban_pph21",
    "akun_hutang_bpjs_kes", "akun_hutang_bpjs_tk_jht", "akun_hutang_bpjs_tk_jp",
    "akun_hutang_bpjs_tk_jkk", "akun_hutang_bpjs_tk_jkm",
    "akun_beban_bpjs_kes", "akun_beban_bpjs_tk_jht", "akun_beban_bpjs_tk_jp",
    "akun_beban_bpjs_tk_jkk", "akun_beban_bpjs_tk_jkm",
    "akun_laba_rugi_tahun_berjalan", "akun_laba_ditahan",
    "akun_rugi_pelepasan_aset", "akun_tk_borongan", "akun_hutang_upah_tk",
    "akun_hutang_bpjs_tk", "akun_beban_bpjs_tk",
    "inv_coa_persediaan", "inv_coa_hpp", "akun_piutang_retensi",
    "akun_kasbon_tk", "akun_pendapatan_lain",
    "akun_pendapatan_utama", "akun_pendapatan_proyek",
    "akun_beban_selisih_persediaan",
    "akun_modal_pemilik", "akun_prive_pemilik",
})


def _load_seed_setting_keys() -> set[str]:
    cfg_path = os.path.join(BASE_DIR, "config", "seed_settings.json")
    if not os.path.exists(cfg_path):
        return set()
    with open(cfg_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {str(item.get("key") or "") for item in data.get("settings", []) if item.get("key")}


def _is_postgresql_conn(c) -> bool:
    if type(c).__name__ == "_PostgreSQLAdapter":
        return True
    if hasattr(c, "raw_conn"):
        return "psycopg2" in type(c.raw_conn()).__module__
    if "psycopg2" in type(c).__module__:
        return True
    return "sqlite" not in type(c).__module__ and DB_DRIVER == "postgresql"


def _table_exists(c, table_name: str) -> bool:
    if _is_postgresql_conn(c):
        row = c.execute(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = current_schema() AND table_name = ?",
            (table_name.lower(),),
        ).fetchone()
    else:
        row = c.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        ).fetchone()
    return row is not None


def _scalar_count(c, sql: str, params: Tuple[Any, ...]) -> int:
    val = c.execute(sql, params).scalar()
    return int(val or 0)


def _validate_liability_non_contra(c, kode: str) -> None:
    assert_leaf_coa(c, kode, "COA Liabilitas")
    cat = c.execute(
        """
        SELECT c.nama, c.is_contra, cat.report_type, cat.normal_balance, cat.nama AS cat_nama
        FROM coa c
        JOIN coa_categories cat ON cat.id = c.category_id
        WHERE c.kode = ?
        """,
        (kode,),
    ).fetchone()
    if not cat or cat["report_type"] != "BS" or cat["normal_balance"] != "K" or int(cat["is_contra"] or 0) != 0:
        cat_info = cat["cat_nama"] if cat else "Tidak diketahui"
        raise HTTPException(
            400,
            f"COA '{kode}' harus merupakan akun Liabilitas aktif (Neraca, Kredit, non-kontra), bukan '{cat_info}'.",
        )


def _validate_target_coa(c, validator_kind: str, coa_kode: str) -> Tuple[bool, str]:
    try:
        if validator_kind == "EXPENSE_NON_HPP":
            assert_expense_coa(c, coa_kode, "COA Target", allow_hpp=False)
        elif validator_kind == "BS_ASSET_NON_CONTRA":
            assert_asset_coa(c, coa_kode, "COA Aset")
        elif validator_kind == "BS_LIABILITY_NON_CONTRA":
            _validate_liability_non_contra(c, coa_kode)
        elif validator_kind == "PL_REVENUE_NON_CONTRA":
            assert_revenue_coa(c, coa_kode, "COA Pendapatan")
        else:
            assert_leaf_coa(c, coa_kode, "COA Target")
        return True, ""
    except HTTPException as exc:
        return False, str(exc.detail)


def inspect_coa_links(c, coa_kode: str, *, exclude_setting_key: Optional[str] = None) -> Dict[str, Any]:
    """Ukur seluruh tautan data lintas tabel terhadap sebuah kode akun COA tanpa mutasi."""
    kode_clean = str(coa_kode or "").strip()
    if not kode_clean:
        return {"coa_exists": False}

    coa_row = None
    if _table_exists(c, "coa") and _table_exists(c, "coa_categories"):
        coa_row = c.execute(
            """
            SELECT c.kode, c.nama, c.is_leaf, c.is_contra, c.is_active, c.anchor_1,
                   cat.nama AS cat_nama, cat.report_type, cat.normal_balance
            FROM coa c
            LEFT JOIN coa_categories cat ON cat.id = c.category_id
            WHERE c.kode = ?
            """,
            (kode_clean,),
        ).fetchone()

    jnl_stats = {"total_lines": 0, "active_lines": 0, "active_debit_sen": 0, "active_kredit_sen": 0}
    if _table_exists(c, "journal_lines") and _table_exists(c, "journal_header"):
        jr = c.execute(
            """
            SELECT COUNT(*) AS total_lines,
                   COALESCE(SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN 1 ELSE 0 END), 0) AS active_lines,
                   COALESCE(SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN jl.debit ELSE 0 END), 0) AS active_debit_sen,
                   COALESCE(SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN jl.kredit ELSE 0 END), 0) AS active_kredit_sen
            FROM journal_lines jl
            LEFT JOIN journal_header jh ON jh.kode = jl.header_kode
            WHERE jl.coa_kode = ?
            """,
            (kode_clean,),
        ).fetchone()
        if jr:
            jnl_stats = {
                "total_lines": int(jr["total_lines"] or 0),
                "active_lines": int(jr["active_lines"] or 0),
                "active_debit_sen": int(jr["active_debit_sen"] or 0),
                "active_kredit_sen": int(jr["active_kredit_sen"] or 0),
            }

    ref_checks: List[Tuple[str, str, Tuple[Any, ...]]] = [
        ("inv_categories", "SELECT COUNT(*) FROM inv_categories WHERE coa_persediaan_kode=? OR coa_hpp_kode=? OR coa_penjualan_barang_kode=?", (kode_clean, kode_clean, kode_clean)),
        ("asset_categories", "SELECT COUNT(*) FROM asset_categories WHERE coa_kode=? OR coa_akumulasi=? OR coa_beban=?", (kode_clean, kode_clean, kode_clean)),
        ("bank_accounts", "SELECT COUNT(*) FROM bank_accounts WHERE coa_kode=?", (kode_clean,)),
        ("vendors", "SELECT COUNT(*) FROM vendors WHERE default_coa_kode=?", (kode_clean,)),
        ("customers", "SELECT COUNT(*) FROM customers WHERE default_coa_kode=?", (kode_clean,)),
        ("sumber_dana", "SELECT COUNT(*) FROM sumber_dana WHERE coa_kode=?", (kode_clean,)),
        ("tax_rates", "SELECT COUNT(*) FROM tax_rates WHERE coa_kode=?", (kode_clean,)),
        ("payment_methods", "SELECT COUNT(*) FROM payment_methods WHERE akun_debet_default=? OR akun_kredit_default=?", (kode_clean, kode_clean)),
    ]
    table_refs: Dict[str, int] = {}
    for tbl, sql, params in ref_checks:
        if _table_exists(c, tbl):
            cnt = _scalar_count(c, sql, params)
            if cnt > 0:
                table_refs[tbl] = cnt

    other_settings: List[str] = []
    if _table_exists(c, "settings"):
        rows_other = c.execute(
            "SELECT key FROM settings WHERE value = ? ORDER BY key",
            (kode_clean,),
        ).fetchall()
        other_settings = [
            r["key"] for r in rows_other
            if r["key"] != exclude_setting_key
        ]

    return {
        "coa_exists": coa_row is not None,
        "coa_nama": coa_row["nama"] if coa_row else None,
        "coa_active": int(coa_row["is_active"]) if coa_row and coa_row["is_active"] is not None else None,
        "is_leaf": int(coa_row["is_leaf"]) if coa_row and coa_row["is_leaf"] is not None else None,
        "is_contra": int(coa_row["is_contra"]) if coa_row and coa_row["is_contra"] is not None else None,
        "anchor_1": coa_row["anchor_1"] if coa_row else None,
        "report_type": coa_row["report_type"] if coa_row else None,
        "normal_balance": coa_row["normal_balance"] if coa_row else None,
        "cat_nama": coa_row["cat_nama"] if coa_row else None,
        "journal_lines_total": jnl_stats["total_lines"],
        "journal_lines_active": jnl_stats["active_lines"],
        "active_debit_sen": jnl_stats["active_debit_sen"],
        "active_kredit_sen": jnl_stats["active_kredit_sen"],
        "table_refs": table_refs,
        "other_settings_keys": other_settings,
    }


def _get_personnel_settings_keys(c) -> set[str]:
    if not _table_exists(c, "personnel_types"):
        return set()
    rows_pt = c.execute(
        "SELECT settings_key_kasbon FROM personnel_types WHERE settings_key_kasbon IS NOT NULL"
    ).fetchall()
    return {str(r["settings_key_kasbon"]).strip() for r in rows_pt if str(r["settings_key_kasbon"] or "").strip()}


def audit_settings_hygiene(c) -> Dict[str, Any]:
    """
    Audit 100% READ-ONLY atas key tersembunyi/legacy pada tabel `settings`
    beserta pengukuran tautan COA lintas tabel.
    """
    seed_keys = _load_seed_setting_keys()
    personnel_keys = _get_personnel_settings_keys(c)

    settings_rows = c.execute("SELECT key, value FROM settings ORDER BY key").fetchall()
    settings_map: Dict[str, str] = {r["key"]: str(r["value"] or "") for r in settings_rows}

    items: List[Dict[str, Any]] = []
    unknown_coa_keys: List[Dict[str, Any]] = []

    # 1. Superseded legacy keys -> canonical keys
    for legacy_key, rule in SUPERSEDED_LEGACY_RULES.items():
        if legacy_key not in settings_map:
            continue
        legacy_val = settings_map.get(legacy_key, "").strip()
        canon_key = rule["canonical_key"]
        canon_val = settings_map.get(canon_key, "").strip()
        if not legacy_val:
            if rule["clear_mode"] == "DELETE_ROW":
                items.append({
                    "key": legacy_key,
                    "value": "",
                    "classification": "SUPERSEDED_LEGACY",
                    "canonical_key": canon_key,
                    "canonical_value": canon_val,
                    "clear_mode": "DELETE_ROW",
                    "action": "CLEAR_REDUNDANT",
                    "reason": f"Baris kosong key legacy yang sudah dipensiunkan; siap dihapus. {rule['reason']}",
                    "links": {"coa_exists": False},
                })
            continue
        links = inspect_coa_links(c, legacy_val, exclude_setting_key=legacy_key)
        is_valid, valid_err = _validate_target_coa(c, rule["validator"], legacy_val)

        if not canon_val:
            if is_valid:
                action = "MIGRATE_AND_CLEAR"
                reason = f"Memindahkan nilai '{legacy_val}' ke key kanonik '{canon_key}' dan mengosongkan key lama."
            else:
                action = "REVIEW_INVALID_COA"
                reason = f"Nilai legacy '{legacy_val}' tidak lolos validasi PSAK ({valid_err}); butuh tinjauan manual."
        elif canon_val == legacy_val:
            action = "CLEAR_REDUNDANT"
            reason = f"Key kanonik '{canon_key}' sudah bernilai sama ('{canon_val}'); key legacy siap dikosongkan."
        else:
            action = "REVIEW_CONFLICT"
            reason = (
                f"Konflik nilai: '{legacy_key}'='{legacy_val}' berbeda dari '{canon_key}'='{canon_val}'. "
                "Tidak ditimpa otomatis demi keamanan."
            )

        items.append({
            "key": legacy_key,
            "value": legacy_val,
            "classification": "SUPERSEDED_LEGACY",
            "canonical_key": canon_key,
            "canonical_value": canon_val,
            "clear_mode": rule["clear_mode"],
            "action": action,
            "reason": reason,
            "links": links,
        })

    # 2. Dead orphan candidates (tidak punya pembaca runtime)
    dynamic_dead = dict(DEAD_ORPHAN_CANDIDATES)
    if "akun_kasbon_karyawan" in settings_map and "akun_kasbon_karyawan" not in personnel_keys:
        dynamic_dead["akun_kasbon_karyawan"] = (
            "Tidak direferensikan di personnel_types.settings_key_kasbon maupun backend/UI aktif."
        )

    for dead_key, desc in dynamic_dead.items():
        if dead_key not in settings_map:
            continue
        dead_val = settings_map.get(dead_key, "").strip()
        if dead_key in personnel_keys:
            continue
        if dead_key in seed_keys and not dead_val:
            continue
        links = inspect_coa_links(c, dead_val, exclude_setting_key=dead_key) if dead_val else {"coa_exists": False}
        items.append({
            "key": dead_key,
            "value": dead_val,
            "classification": "DEAD_ORPHAN",
            "canonical_key": None,
            "canonical_value": None,
            "clear_mode": "EMPTY_VALUE" if dead_key in seed_keys else "DELETE_ROW",
            "action": "DELETE_DEAD_ORPHAN",
            "reason": desc,
            "links": links,
        })

    # 3. Backend-required mirror keys (hanya pantau sinkronisasi, DILARANG dihapus)
    for mirror_key, meta in BACKEND_MIRROR_PAIRS.items():
        if mirror_key not in settings_map:
            continue
        m_val = settings_map.get(mirror_key, "").strip()
        canon_key = meta["canonical_key"]
        c_val = settings_map.get(canon_key, "").strip()
        links = inspect_coa_links(c, m_val, exclude_setting_key=mirror_key) if m_val else {"coa_exists": False}

        if m_val == c_val:
            action = "MIRROR_SYNCED"
            reason = f"Selaras dengan '{canon_key}'. {meta['reason']}"
        elif not m_val and c_val:
            action = "MIRROR_EMPTY_SYNC_RECOMMENDED"
            reason = f"Mirror kosong sedangkan '{canon_key}'='{c_val}'. {meta['reason']}"
        elif m_val and not c_val:
            action = "CANONICAL_EMPTY_MIRROR_SET"
            reason = f"Mirror='{m_val}' terisi namun '{canon_key}' masih kosong. {meta['reason']}"
        else:
            action = "MIRROR_DRIFT"
            reason = f"Nilai berbeda ('{mirror_key}'='{m_val}' vs '{canon_key}'='{c_val}'). {meta['reason']}"

        items.append({
            "key": mirror_key,
            "value": m_val,
            "classification": "BACKEND_MIRROR_REQUIRED",
            "canonical_key": canon_key,
            "canonical_value": c_val,
            "clear_mode": "KEEP",
            "action": action,
            "reason": reason,
            "links": links,
        })

    # 4. Deteksi key akun COA asing lain yang belum terdaftar di tabel aturan di atas
    recognized_coa_keys = (
        ACTIVE_CANONICAL_COA_KEYS
        | set(SUPERSEDED_LEGACY_RULES.keys())
        | set(DEAD_ORPHAN_CANDIDATES.keys())
        | set(BACKEND_MIRROR_PAIRS.keys())
        | personnel_keys
        | {"akun_kasbon_karyawan"}
    )
    for k, val in settings_map.items():
        if (k.startswith("akun_") or k.startswith("inv_coa_")) and k not in recognized_coa_keys:
            links = inspect_coa_links(c, val.strip(), exclude_setting_key=k) if val.strip() else {"coa_exists": False}
            unknown_coa_keys.append({
                "key": k,
                "value": val.strip(),
                "classification": "UNKNOWN_COA_KEY",
                "action": "REVIEW_UNKNOWN",
                "reason": "Key bertema akun COA tidak terdaftar di katalog resmi aplikasi.",
                "links": links,
            })

    summary: Dict[str, int] = {}
    for entry in items:
        act = entry["action"]
        summary[act] = summary.get(act, 0) + 1
    for entry in unknown_coa_keys:
        act = entry["action"]
        summary[act] = summary.get(act, 0) + 1

    return {
        "total_settings": len(settings_rows),
        "personnel_settings_keys": sorted(personnel_keys),
        "items": items,
        "unknown_coa_keys": unknown_coa_keys,
        "summary": summary,
    }


def _upsert_setting_with_audit(c, key: str, new_val: str, *, actor: str, now_ts: str) -> None:
    old_row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    old_val = old_row["value"] if old_row else None
    if old_row is None:
        c.execute(
            """INSERT INTO settings (key, value, created_at, created_by, updated_at, updated_by)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (key, new_val, now_ts, actor, now_ts, actor),
        )
        write_audit(c, "settings", key, "INSERT", None, {"value": new_val}, user=actor)
    elif old_val != new_val:
        c.execute(
            "UPDATE settings SET value = ?, updated_at = ?, updated_by = ? WHERE key = ?",
            (new_val, now_ts, actor, key),
        )
        write_audit(c, "settings", key, "UPDATE", {"value": old_val}, {"value": new_val}, user=actor)


def _clear_or_delete_setting_with_audit(
    c, key: str, *, clear_mode: str, actor: str, now_ts: str
) -> None:
    old_row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    if old_row is None:
        return
    old_val = old_row["value"]
    if clear_mode == "EMPTY_VALUE":
        if old_val != "":
            c.execute(
                "UPDATE settings SET value = '', updated_at = ?, updated_by = ? WHERE key = ?",
                (now_ts, actor, key),
            )
            write_audit(c, "settings", key, "UPDATE", {"value": old_val}, {"value": ""}, user=actor)
    else:
        c.execute("DELETE FROM settings WHERE key = ?", (key,))
        write_audit(c, "settings", key, "DELETE", {"value": old_val}, None, user=actor)


def apply_settings_hygiene(
    c,
    *,
    actor: str = "SETTINGS_HYGIENE",
    sync_mirrors: bool = False,
) -> Dict[str, Any]:
    """
    Eksekusi pembersihan terukur di dalam transaksi aktif pemanggil dan catat setiap mutasi ke `audit_log`.
    Hanya mengeksekusi aksi yang lolos verifikasi penuh; konflik atau COA tidak valid ditahan.
    """
    before = audit_settings_hygiene(c)
    now_ts = get_current_time_str()
    applied: List[Dict[str, Any]] = []
    skipped: List[Dict[str, Any]] = []

    for item in before["items"]:
        action = item["action"]
        key = item["key"]
        val = item["value"]
        canon_key = item.get("canonical_key")
        clear_mode = item.get("clear_mode", "DELETE_ROW")

        if action == "MIGRATE_AND_CLEAR" and canon_key:
            _upsert_setting_with_audit(c, canon_key, val, actor=actor, now_ts=now_ts)
            _clear_or_delete_setting_with_audit(c, key, clear_mode=clear_mode, actor=actor, now_ts=now_ts)
            applied.append({"key": key, "action": action, "target_key": canon_key, "value": val})
        elif action == "CLEAR_REDUNDANT":
            _clear_or_delete_setting_with_audit(c, key, clear_mode=clear_mode, actor=actor, now_ts=now_ts)
            applied.append({"key": key, "action": action, "target_key": canon_key, "value": val})
        elif action == "DELETE_DEAD_ORPHAN":
            _clear_or_delete_setting_with_audit(c, key, clear_mode=clear_mode, actor=actor, now_ts=now_ts)
            applied.append({"key": key, "action": action, "old_value": val})
        elif sync_mirrors and action in ("MIRROR_EMPTY_SYNC_RECOMMENDED", "CANONICAL_EMPTY_MIRROR_SET"):
            if action == "MIRROR_EMPTY_SYNC_RECOMMENDED":
                ok_leaf, leaf_err = _validate_target_coa(c, "LEAF", item["canonical_value"])
                if not ok_leaf:
                    skipped.append({"key": key, "action": "REVIEW_INVALID_COA", "reason": leaf_err})
                    continue
                _upsert_setting_with_audit(c, key, item["canonical_value"], actor=actor, now_ts=now_ts)
                applied.append({"key": key, "action": "SYNC_MIRROR", "value": item["canonical_value"]})
            else:
                ok_leaf, leaf_err = _validate_target_coa(c, "LEAF", val)
                if not ok_leaf:
                    skipped.append({"key": key, "action": "REVIEW_INVALID_COA", "reason": leaf_err})
                    continue
                _upsert_setting_with_audit(c, canon_key, val, actor=actor, now_ts=now_ts)
                applied.append({"key": canon_key, "action": "SYNC_CANONICAL_FROM_MIRROR", "value": val})
        elif action in ("REVIEW_INVALID_COA", "REVIEW_CONFLICT", "MIRROR_DRIFT"):
            skipped.append({"key": key, "action": action, "reason": item["reason"]})

    for unk in before["unknown_coa_keys"]:
        skipped.append({"key": unk["key"], "action": unk["action"], "reason": unk["reason"]})

    after = audit_settings_hygiene(c)
    return {
        "before": before,
        "applied": applied,
        "skipped": skipped,
        "after": after,
    }
