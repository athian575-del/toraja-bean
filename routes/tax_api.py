from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# [OVERRIDE FROZEN FILE — TIKET T-09 K-12: Validasi Input, Fail-Closed Actor, & ANSI-SQL Portabilitas]
# [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Pemetaan & Validasi COA Liabilitas Pajak Daerah PB1]
# [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Endpoint Setoran Pajak Komersial]
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from datetime import datetime, date
from core.db_adapter import db, rows, row
from core.utils import _scalar, iter_chunks, normalize_limit_offset
from core.money import to_sen, from_sen
from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch
from core.auth import get_current_user
from core.audit_service import write_audit
from core.tax_policy import (
    SYSTEM_MANAGED_CODES,
    PPH21_STATUTORY_CODES,
    BPJS_CODES,
    enrich_tax_rate,
    normalize_tax_code,
    validate_tax_definition,
    get_tax_reference_count,
    is_statutory_code,
    get_statutory_base_code,
)

router = APIRouter(prefix="/api/tax", tags=["tax"])


def _assert_hq_only(c) -> None:
    """Hanya Kantor Pusat (HQ) yang boleh mengubah data master pajak."""
    # ==============================================================================
    # [CONSOLIDATED TO core.settings.assert_head_branch]
    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
    # if get_current_branch_id(c) != get_head_branch_id(c):
    #     raise HTTPException(
    #         403,
    #         "Otorisasi ditolak. Data master pajak hanya dapat dikelola oleh Kantor Pusat."
    #     )
    # ==============================================================================
    assert_head_branch(c, "Data master pajak")


from pydantic import BaseModel, Field, field_validator

class TaxRateBody(BaseModel):
    kode:           str
    nama:           str
    jenis:          str             # Kode dari tabel tax_jenis (PPN, PPH, BPJS, dll.)
    tarif_bp:       int = Field(..., ge=0)  # Basis points (contoh: 1100 = 11%)
    coa_kode:       str | None = None
    berlaku_mulai:  str

    @field_validator('coa_kode', mode='before')
    @classmethod
    def empty_coa_to_none(cls, value):
        return None if value == '' else value

    @field_validator('kode', mode='before')
    @classmethod
    def normalize_kode(cls, value):
        return normalize_tax_code(value)

    @field_validator('jenis', mode='before')
    @classmethod
    def normalize_jenis(cls, value):
        return (value or '').strip().upper()

    @field_validator('nama')
    @classmethod
    def validate_nama(cls, value):
        value = value.strip()
        if not value:
            raise ValueError('Nama tarif wajib diisi.')
        return value

class TaxJenisBody(BaseModel):
    kode:         str
    label:        str
    requires_pkp: bool = False  # PostgreSQL BOOLEAN
    default_coa_kode: str | None = None
    anchor_1:     str | None = None
    anchor_2:     str | None = None

    @field_validator('default_coa_kode', mode='before')
    @classmethod
    def empty_default_coa_to_none(cls, value):
        return None if value == '' else value

# ── HELPERS ───────────────────────────────────────────────────────────────────

_tax_reference_count = get_tax_reference_count

def _validate_tax_body(payload: TaxRateBody, c) -> None:
    """Strict validation untuk jenis dan coa_kode."""
    try:
        _, _, normalized_coa = validate_tax_definition(
            kode=payload.kode,
            jenis=payload.jenis,
            tarif_bp=payload.tarif_bp,
            coa_kode=payload.coa_kode,
            berlaku_mulai=payload.berlaku_mulai,
        )
        payload.coa_kode = normalized_coa
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    valid_jenis = _scalar(c, 
        "SELECT COUNT(*) FROM tax_jenis WHERE kode = ? AND is_active = 1",
        (payload.jenis,)
    )
    if not valid_jenis:
        raise HTTPException(
            400,
            f"Jenis pajak '{payload.jenis}' tidak ditemukan atau tidak aktif. "
            f"Kelola jenis pajak di Settings → Jenis Pajak."
        )
    if payload.coa_kode:
        jenis_upper = str(payload.jenis or "").upper().strip()
        if jenis_upper == "PPH":
            from core.settings import assert_purchase_tax_liability_coa
            assert_purchase_tax_liability_coa(c, payload.coa_kode, f"Akun Potongan Pajak '{payload.coa_kode}'")
        elif jenis_upper == "PB1":
            from core.settings import assert_tax_liability_coa
            assert_tax_liability_coa(
                c,
                payload.coa_kode,
                label=f"Akun Utang Pajak Daerah '{payload.coa_kode}'",
                account_role_desc="utang pajak daerah (PB1)",
            )
        else:
            coa_row = row(c.execute(
                "SELECT is_active, is_leaf FROM coa WHERE kode = ?",
                (payload.coa_kode,)
            ).fetchone())
            if not coa_row:
                raise HTTPException(400, f"coa_kode '{payload.coa_kode}' tidak ditemukan di COA.")
            if not coa_row["is_active"]:
                raise HTTPException(400, f"coa_kode '{payload.coa_kode}' tidak aktif.")
            if not coa_row["is_leaf"]:
                raise HTTPException(
                    400,
                    f"coa_kode '{payload.coa_kode}' adalah akun induk. "
                    "Tarif pajak harus dihubungkan ke akun leaf (tidak boleh akun induk)."
                )


def _validate_default_coa(c, coa_kode: str | None, jenis: str | None = None) -> None:
    """Validasi default_coa_kode untuk tax_jenis — wajib aktif, leaf, dan Liabilitas untuk PPH/PB1."""
    if not coa_kode:
        return
    jenis_upper = str(jenis or "").upper().strip()
    if jenis_upper == "PPH":
        from core.settings import assert_purchase_tax_liability_coa
        assert_purchase_tax_liability_coa(c, coa_kode, f"default_coa_kode '{coa_kode}'")
        return
    if jenis_upper == "PB1":
        from core.settings import assert_tax_liability_coa
        assert_tax_liability_coa(
            c,
            coa_kode,
            label=f"default_coa_kode '{coa_kode}'",
            account_role_desc="utang pajak daerah (PB1)",
        )
        return
    coa_row = row(c.execute(
        "SELECT is_active, is_leaf FROM coa WHERE kode = ?",
        (coa_kode,)
    ).fetchone())
    if not coa_row:
        raise HTTPException(400, f"default_coa_kode '{coa_kode}' tidak ditemukan di COA.")
    if not coa_row["is_active"]:
        raise HTTPException(400, f"default_coa_kode '{coa_kode}' tidak aktif.")
    if not coa_row["is_leaf"]:
        raise HTTPException(400, f"default_coa_kode '{coa_kode}' adalah akun induk. Harus akun leaf.")

# ── TAX RATES ─────────────────────────────────────────────────────────────────

@router.get("/rates")
def get_tax_rates(include_inactive: bool = False):
    with db() as c:
        query = (
            "SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
            "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
        )
        if not include_inactive:
            query += "WHERE tr.is_active = 1 "
        query += "ORDER BY tr.jenis, tr.berlaku_mulai"
        result = rows(c.execute(query).fetchall())

        purchase_counts: dict[str, int] = {}
        sales_counts: dict[str, int] = {}
        for pr in c.execute(
            """SELECT UPPER(TRIM(plt.tax_rate_kode)) AS k, COUNT(*) AS cnt
               FROM purchase_invoice_line_taxes plt
               JOIN purchase_invoices pi ON pi.kode = plt.invoice_kode
               WHERE pi.status <> 'VOID' AND pi.is_active = 1
               GROUP BY UPPER(TRIM(plt.tax_rate_kode))"""
        ).fetchall():
            if pr["k"]:
                purchase_counts[pr["k"]] = int(pr["cnt"] or 0)
        for sr in c.execute(
            """SELECT UPPER(TRIM(silt.tax_rate_kode)) AS k, COUNT(*) AS cnt
               FROM sales_invoice_line_taxes silt
               JOIN sales_invoices si ON si.kode = silt.invoice_kode
               WHERE si.status <> 'VOID' AND si.is_active = 1
               GROUP BY UPPER(TRIM(silt.tax_rate_kode))"""
        ).fetchall():
            if sr["k"]:
                sales_counts[sr["k"]] = int(sr["cnt"] or 0)

        active_statutory_versions: dict[str, list[str]] = {}
        for vr in c.execute(
            "SELECT kode, link_01, berlaku_mulai FROM tax_rates WHERE is_active = 1 ORDER BY berlaku_mulai ASC"
        ).fetchall():
            b_k = get_statutory_base_code(normalize_tax_code(str(vr["kode"] or "")))
            if b_k in (PPH21_STATUTORY_CODES | BPJS_CODES) and vr["berlaku_mulai"]:
                active_statutory_versions.setdefault(b_k, []).append(str(vr["berlaku_mulai"]))
            l1 = normalize_tax_code(str(vr["link_01"] or ""))
            if l1 in (PPH21_STATUTORY_CODES | BPJS_CODES) and vr["berlaku_mulai"]:
                active_statutory_versions.setdefault(l1, []).append(str(vr["berlaku_mulai"]))
        for b_k in active_statutory_versions:
            active_statutory_versions[b_k] = sorted(set(active_statutory_versions[b_k]))

        payroll_date_counts: list[dict[str, int]] = []
        if active_statutory_versions:
            gaji_h_dates = {
                str(r["tanggal"] or ""): int(r["cnt"] or 0)
                for r in c.execute(
                    """SELECT tanggal, COUNT(*) AS cnt FROM gaji_header
                       WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') GROUP BY tanggal"""
                ).fetchall()
            }
            gaji_m_dates = {
                str(r["tanggal"] or ""): int(r["cnt"] or 0)
                for r in c.execute(
                    """SELECT tanggal, COUNT(*) AS cnt FROM gaji_mingguan_header
                       WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') GROUP BY tanggal"""
                ).fetchall()
            }
            upah_h_dates = {
                str(r["tanggal"] or ""): int(r["cnt"] or 0)
                for r in c.execute(
                    """SELECT tanggal, COUNT(*) AS cnt FROM upah_header
                       WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') GROUP BY tanggal"""
                ).fetchall()
            }
            payroll_date_counts = [gaji_h_dates, gaji_m_dates, upah_h_dates]

        payroll_window_cache: dict[tuple[str, str], int] = {}
        enriched = []
        for rate in result:
            item = enrich_tax_rate(rate)
            norm_code = item["kode"]
            ref_count = purchase_counts.get(norm_code, 0) + sales_counts.get(norm_code, 0)
            base = get_statutory_base_code(norm_code)
            if base in (PPH21_STATUTORY_CODES | BPJS_CODES):
                eff_date = str(rate.get("berlaku_mulai") or "")
                if eff_date:
                    versions = active_statutory_versions.get(base, [])
                    cutoff_date = next((d for d in versions if d > eff_date), "9999-12-31")
                    win_key = (eff_date, cutoff_date)
                    if win_key not in payroll_window_cache:
                        payroll_window_cache[win_key] = sum(
                            cnt
                            for dmap in payroll_date_counts
                            for dt, cnt in dmap.items()
                            if eff_date <= dt < cutoff_date
                        )
                    ref_count += payroll_window_cache[win_key]
            item["ref_count"] = ref_count
            if item.get("is_statutory", False):
                item["is_locked"] = ref_count > 0
            else:
                item["is_locked"] = ref_count > 0 or item.get("is_system", False)
            enriched.append(item)
        return enriched

@router.post("/rates")
def post_tax_rate(b: TaxRateBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        _validate_tax_body(b, c)
        lock_scope = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else b.kode
        c.lock_transaction_key(f"tax-rate:{lock_scope}")
        if b.kode in SYSTEM_MANAGED_CODES and not is_statutory_code(b.kode):
            raise HTTPException(
                400,
                f"Kode '{b.kode}' dikelola mesin inti dan tidak dapat dibuat dari master pajak komersial."
            )
        existing_row = row(c.execute("SELECT * FROM tax_rates WHERE kode = ?", (b.kode,)).fetchone())
        if existing_row:
            if existing_row["is_active"]:
                if is_statutory_code(b.kode):
                    raise HTTPException(
                        400,
                        f"Kode parameter statutori '{b.kode}' sudah aktif terdaftar (berlaku mulai {existing_row['berlaku_mulai']}). "
                        f"Untuk mendaftarkan tarif/batas baru dengan tanggal efektif masa depan (SCD Type 2), gunakan kode berakhiran tahun/versi, contoh: '{b.kode}_2027'."
                    )
                raise HTTPException(400, f"Kode tarif pajak '{b.kode}' sudah aktif.")
            # Re-aktivasi baris yang pernah dinonaktifkan
            if is_statutory_code(b.kode):
                base_code = get_statutory_base_code(b.kode)
                conflict = row(c.execute(
                    """SELECT kode FROM tax_rates 
                       WHERE (kode = ? OR link_01 = ?) 
                         AND berlaku_mulai = ? 
                         AND is_active = 1
                         AND id <> ?""",
                    (base_code, base_code, b.berlaku_mulai, existing_row["id"])
                ).fetchone())
                if conflict:
                    raise HTTPException(
                        400,
                        f"Konflik kebijakan: Parameter statutori '{base_code}' sudah memiliki kebijakan aktif "
                        f"('{conflict['kode']}') dengan tanggal berlaku efektif yang sama ({b.berlaku_mulai}). "
                        f"Gunakan tanggal efektif yang berbeda atau nonaktifkan versi sebelumnya."
                    )
            link_01 = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else existing_row.get("link_01")
            c.execute(
                """UPDATE tax_rates SET nama=?, jenis=?, tarif_bp=?, coa_kode=?, berlaku_mulai=?, 
                   link_01=?, is_active=1, updated_at=?, updated_by=? WHERE id=?""",
                (b.nama, b.jenis, b.tarif_bp, b.coa_kode or None, b.berlaku_mulai, link_01, now, username, existing_row["id"])
            )

            # [SINKRONISASI PPN KE SETTINGS] Jika tarif yang direaktivasi adalah PPN
            if b.kode == "PPN":
                ppn_percent_str = f"{b.tarif_bp / 100:g}"
                c.execute(
                    "INSERT INTO settings (key, value) VALUES ('ppn_rate', ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (ppn_percent_str,)
                )

            new_data = b.model_dump() if hasattr(b, "model_dump") else b.dict()
            new_data["updated_by"] = username
            write_audit(c, table="tax_rates", record_id=existing_row["id"], action="UPDATE", old_value=existing_row, new_value=new_data, user=username)
            return {"ok": True, "id": existing_row["id"], "reactivated": True}

        branch_id_pusat = get_current_branch_id(c)
        link_01 = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else None

        if is_statutory_code(b.kode):
            base_code = get_statutory_base_code(b.kode)
            conflict = row(c.execute(
                """SELECT kode FROM tax_rates 
                   WHERE (kode = ? OR link_01 = ?) 
                     AND berlaku_mulai = ? 
                     AND is_active = 1""",
                (base_code, base_code, b.berlaku_mulai)
            ).fetchone())
            if conflict:
                raise HTTPException(
                    400,
                    f"Konflik kebijakan: Parameter statutori '{base_code}' sudah memiliki kebijakan aktif "
                    f"('{conflict['kode']}') dengan tanggal berlaku efektif yang sama ({b.berlaku_mulai}). "
                    f"Gunakan tanggal efektif yang berbeda atau nonaktifkan versi sebelumnya."
                )

        new_id = c.execute(
            "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, branch_id, link_01, created_at, created_by) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
            (b.kode, b.nama, b.jenis, b.tarif_bp,
             b.coa_kode or None, b.berlaku_mulai, branch_id_pusat, link_01,
             now, username)
        ).scalar()

        # [SINKRONISASI PPN KE SETTINGS] Jika tarif yang dibuat adalah PPN
        if b.kode == "PPN":
            ppn_percent_str = f"{b.tarif_bp / 100:g}"
            c.execute(
                "INSERT INTO settings (key, value) VALUES ('ppn_rate', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (ppn_percent_str,)
            )

        new_data = b.model_dump() if hasattr(b, "model_dump") else b.dict()
        new_data["created_by"] = username
        write_audit(c, table="tax_rates", record_id=new_id, action="INSERT", old_value=None, new_value=new_data, user=username)
        
    return {"ok": True, "id": new_id}

@router.put("/rates/{id}")
def put_tax_rate(id: int, b: TaxRateBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        lock_scope = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else b.kode
        c.lock_transaction_key(f"tax-rate:{lock_scope}")
        n = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE id = ?", (id,))
        if not n:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
        _validate_tax_body(b, c)
        
        old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
        if old_data["kode"] != b.kode or old_data["jenis"] != b.jenis:
            raise HTTPException(
                400,
                "Kode dan jenis adalah identitas kebijakan dan tidak dapat diubah. Buat kode komersial baru bila klasifikasinya berbeda."
            )
        if old_data["kode"] in SYSTEM_MANAGED_CODES and not is_statutory_code(old_data["kode"]):
            raise HTTPException(
                400,
                f"Kode '{old_data['kode']}' dikelola mesin inti dan tidak dapat diubah dari master pajak."
            )
        if is_statutory_code(b.kode):
            base_code = get_statutory_base_code(b.kode)
            conflict = row(c.execute(
                """SELECT kode FROM tax_rates 
                   WHERE (kode = ? OR link_01 = ?) 
                     AND berlaku_mulai = ? 
                     AND is_active = 1
                     AND id <> ?""",
                (base_code, base_code, b.berlaku_mulai, id)
            ).fetchone())
            if conflict:
                raise HTTPException(
                    400,
                    f"Konflik kebijakan: Parameter statutori '{base_code}' sudah memiliki kebijakan aktif "
                    f"('{conflict['kode']}') dengan tanggal berlaku efektif yang sama ({b.berlaku_mulai}). "
                    f"Gunakan tanggal efektif yang berbeda atau nonaktifkan versi sebelumnya."
                )

        if _tax_reference_count(c, old_data["kode"]):
            policy_changed = (
                old_data["tarif_bp"] != b.tarif_bp
                or (old_data.get("coa_kode") or None) != (b.coa_kode or None)
                or old_data["berlaku_mulai"] != b.berlaku_mulai
            )
            if policy_changed:
                raise HTTPException(
                    400,
                    "Tarif sudah dipakai transaksi. Nilai, COA, dan tanggal mulai dikunci untuk menjaga bukti audit; buat kode kebijakan baru."
                )
        
        link_01 = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else old_data.get("link_01")
        c.execute(
            "UPDATE tax_rates "
            "SET kode = ?, nama = ?, jenis = ?, tarif_bp = ?, coa_kode = ?, "
            "    berlaku_mulai = ?, link_01 = ?, updated_at = ?, updated_by = ? "
            "WHERE id = ?",
            (b.kode, b.nama, b.jenis, b.tarif_bp,
             b.coa_kode or None, b.berlaku_mulai, link_01,
             now, username, id)
        )

        # [SINKRONISASI PPN KE SETTINGS] Jika tarif yang diupdate adalah PPN, sinkronkan nilai persentase ke settings.ppn_rate
        if old_data["kode"] == "PPN":
            ppn_percent_str = f"{b.tarif_bp / 100:g}"
            c.execute(
                "INSERT INTO settings (key, value) VALUES ('ppn_rate', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (ppn_percent_str,)
            )
        
        new_data = b.model_dump() if hasattr(b, "model_dump") else b.dict()
        new_data["updated_by"] = username
        write_audit(c, table="tax_rates", record_id=id, action="UPDATE", old_value=old_data, new_value=new_data, user=username)
        
    return {"ok": True}

@router.delete("/rates/{id}")
def delete_tax_rate(id: int, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
        lock_scope = get_statutory_base_code(old_data["kode"]) if is_statutory_code(old_data["kode"]) else old_data["kode"]
        c.lock_transaction_key(f"tax-rate:{lock_scope}")
        old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
        base_code = get_statutory_base_code(old_data["kode"])
        is_base_system_seed = old_data["kode"] in SYSTEM_MANAGED_CODES and old_data["kode"] == base_code and not old_data.get("link_01")
        if is_base_system_seed:
            raise HTTPException(
                400,
                f"Kode kebijakan dasar sistem '{old_data['kode']}' dikelola mesin inti dan tidak boleh dinonaktifkan."
            )
        ref_count = _tax_reference_count(c, old_data["kode"])
        if ref_count > 0:
            if old_data["kode"] in SYSTEM_MANAGED_CODES:
                raise HTTPException(
                    400,
                    f"Parameter sistem '{old_data['kode']}' masih direferensikan oleh transaksi aktif dan tidak dapat dinonaktifkan."
                )
            raise HTTPException(
                400,
                f"Tarif pajak '{old_data['kode']}' masih direferensikan oleh {ref_count} transaksi dan tidak dapat dinonaktifkan."
            )
        
        c.execute(
            "UPDATE tax_rates SET is_active = 0, updated_at = ?, updated_by = ? WHERE id = ?",
            (now, username, id)
        )
        write_audit(c, table="tax_rates", record_id=id, action="UPDATE", old_value=old_data, new_value={"is_active": 0, "updated_by": username}, user=username)
    return {"ok": True}

@router.post("/rates/{id}/reactivate")
def reactivate_tax_rate(id: int, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        existing = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
        if not existing:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
        lock_scope = get_statutory_base_code(existing["kode"]) if is_statutory_code(existing["kode"]) else existing["kode"]
        c.lock_transaction_key(f"tax-rate:{lock_scope}")
        existing = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
        if not existing:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
        if existing["is_active"]:
            raise HTTPException(400, f"Tarif '{existing['kode']}' sudah aktif.")
        if is_statutory_code(existing["kode"]):
            base_code = get_statutory_base_code(existing["kode"])
            conflict = row(c.execute(
                """SELECT kode FROM tax_rates 
                   WHERE (kode = ? OR link_01 = ?) 
                     AND berlaku_mulai = ? 
                     AND is_active = 1
                     AND id <> ?""",
                (base_code, base_code, existing["berlaku_mulai"], id)
            ).fetchone())
            if conflict:
                raise HTTPException(
                    400,
                    f"Konflik kebijakan: Parameter statutori '{base_code}' sudah memiliki kebijakan aktif "
                    f"('{conflict['kode']}') dengan tanggal berlaku efektif yang sama ({existing['berlaku_mulai']}). "
                    f"Nonaktifkan versi aktif tersebut terlebih dahulu sebelum mengaktifkan kembali versi ini."
                )
        c.execute(
            "UPDATE tax_rates SET is_active = 1, updated_at = ?, updated_by = ? WHERE id = ?",
            (now, username, id)
        )

        # [SINKRONISASI PPN KE SETTINGS] Jika tarif yang diaktifkan kembali adalah PPN, sinkronkan ke settings.ppn_rate
        if existing["kode"] == "PPN":
            ppn_percent_str = f"{existing['tarif_bp'] / 100:g}"
            c.execute(
                "INSERT INTO settings (key, value) VALUES ('ppn_rate', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (ppn_percent_str,)
            )

        write_audit(c, table="tax_rates", record_id=id, action="UPDATE", old_value=existing, new_value={"is_active": 1, "updated_by": username}, user=username)
    return {"ok": True, "id": id, "reactivated": True}

# ── TAX JENIS ─────────────────────────────────────────────────────────────────

@router.get("/jenis")
def get_tax_jenis(include_inactive: bool = False):
    with db() as c:
        if include_inactive:
            return rows(c.execute(
                "SELECT * FROM tax_jenis ORDER BY kode"
            ).fetchall())
        return rows(c.execute(
            "SELECT * FROM tax_jenis WHERE is_active = 1 ORDER BY kode"
        ).fetchall())

@router.post("/jenis")
def post_tax_jenis(b: TaxJenisBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    kode = b.kode.strip().upper()
    username = _require_actor(user)
    if kode not in {"PPN", "PPH", "BPJS", "PB1"}:
        raise HTTPException(
            400,
            f"Klasifikasi jenis pajak '{kode}' tidak didukung oleh modul akuntansi. "
            "Sistem saat ini hanya mendukung: PPN, PPH, BPJS, atau PB1."
        )
    with db() as c:
        _assert_hq_only(c)
        _validate_default_coa(c, b.default_coa_kode, jenis=kode)
        existing = row(c.execute("SELECT kode, label, is_active FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
        if existing:
            if existing["is_active"]:
                raise HTTPException(400, f"Kode jenis pajak '{kode}' sudah aktif dan tidak dapat dibuat ulang.")
            # Reaktivasi jenis pajak yang pernah dinonaktifkan
            c.execute(
                "UPDATE tax_jenis SET label = ?, requires_pkp = ?, is_active = 1, updated_at = ?, updated_by = ?, default_coa_kode = ?, anchor_1 = ?, anchor_2 = ? WHERE kode = ?",
                (b.label, b.requires_pkp, now, username, b.default_coa_kode, b.anchor_1, b.anchor_2, kode)
            )
            new_data = b.model_dump() if hasattr(b, "model_dump") else b.dict()
            new_data["updated_by"] = username
            write_audit(c, table="tax_jenis", record_id=kode, action="UPDATE", old_value=existing, new_value=new_data, user=username)
            return {"ok": True, "kode": kode, "reactivated": True}

        c.execute(
            "INSERT INTO tax_jenis(kode, label, requires_pkp, created_at, created_by, default_coa_kode, anchor_1, anchor_2) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (kode, b.label, b.requires_pkp, now, username, b.default_coa_kode, b.anchor_1, b.anchor_2)
        )
        
        new_data = b.model_dump() if hasattr(b, "model_dump") else b.dict()
        new_data["created_by"] = username
        write_audit(c, table="tax_jenis", record_id=kode, action="INSERT", old_value=None, new_value=new_data, user=username)
        
    return {"ok": True, "kode": kode}

@router.post("/jenis/{kode}/reactivate")
def reactivate_tax_jenis(kode: str, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    kode = kode.strip().upper()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        existing = row(c.execute("SELECT * FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
        if not existing:
            raise HTTPException(404, f"Jenis pajak '{kode}' tidak ditemukan.")
        if existing["is_active"]:
            return {"ok": True, "kode": kode, "message": "Jenis pajak sudah dalam keadaan aktif."}
        c.execute(
            "UPDATE tax_jenis SET is_active = 1, updated_at = ?, updated_by = ? WHERE kode = ?",
            (now, username, kode)
        )
        write_audit(c, table="tax_jenis", record_id=kode, action="UPDATE", old_value=existing, new_value={"is_active": 1, "updated_by": username}, user=username)
    return {"ok": True, "kode": kode, "reactivated": True}

@router.put("/jenis/{kode}")
def put_tax_jenis(kode: str, b: TaxJenisBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    kode = kode.strip().upper()
    username = _require_actor(user)
    if kode not in {"PPN", "PPH", "BPJS", "PB1"}:
        raise HTTPException(
            400,
            f"Klasifikasi jenis pajak '{kode}' tidak didukung oleh modul akuntansi. "
            "Sistem saat ini hanya mendukung: PPN, PPH, BPJS, atau PB1."
        )
    with db() as c:
        _assert_hq_only(c)
        _validate_default_coa(c, b.default_coa_kode, jenis=kode)
        n = _scalar(c, "SELECT COUNT(*) FROM tax_jenis WHERE kode = ?", (kode,))
        if not n:
            raise HTTPException(404, f"Jenis pajak '{kode}' tidak ditemukan.")
            
        old_data = row(c.execute("SELECT * FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
        
        c.execute(
            "UPDATE tax_jenis SET label = ?, requires_pkp = ?, updated_at = ?, updated_by = ?, default_coa_kode = ?, anchor_1 = ?, anchor_2 = ? "
            "WHERE kode = ?",
            (b.label, b.requires_pkp, now, username, b.default_coa_kode, b.anchor_1, b.anchor_2, kode)
        )
        
        new_data = b.model_dump() if hasattr(b, "model_dump") else b.dict()
        new_data["updated_by"] = username
        write_audit(c, table="tax_jenis", record_id=kode, action="UPDATE", old_value=old_data, new_value=new_data, user=username)
        
    return {"ok": True}

@router.delete("/jenis/{kode}")
def delete_tax_jenis(kode: str, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    kode = kode.strip().upper()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        n = _scalar(c, "SELECT COUNT(*) FROM tax_jenis WHERE kode = ?", (kode,))
        if not n:
            raise HTTPException(404, f"Jenis pajak '{kode}' tidak ditemukan.")
        if kode in ("PPN", "PPH", "BPJS", "PB1"):
            raise HTTPException(400, f"Jenis pajak '{kode}' adalah klasifikasi sistem inti dan tidak dapat dinonaktifkan.")
        n_rates = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE jenis = ? AND is_active = 1", (kode,))
        if n_rates:
            raise HTTPException(
                400,
                f"Jenis pajak '{kode}' masih digunakan oleh {n_rates} tarif aktif."
            )
            
        old_data = row(c.execute("SELECT * FROM tax_jenis WHERE kode = ?", (kode,)).fetchone())
        
        c.execute(
            "UPDATE tax_jenis SET is_active = 0, updated_at = ?, updated_by = ? WHERE kode = ?",
            (now, username, kode)
        )
        
        write_audit(c, table="tax_jenis", record_id=kode, action="UPDATE", old_value=old_data, user=username)
        
    return {"ok": True}


# ── TAX SETTLEMENT & STATUTORY (TAX-01) ────────────────────────────────────────

from typing import List, Optional
from core.tax_settlement_service import (
    get_settlement_preview,
    list_settlements,
    get_settlement,
    create_settlement,
    post_settlement_payment,
    void_settlement,
)


def _require_actor(user: dict) -> str:
    actor = (user.get("username") if isinstance(user, dict) else None) or ""
    actor = actor.strip()
    if not actor:
        raise HTTPException(401, "Identitas pengguna tidak ditemukan dalam token.")
    return actor


def _validate_iso_date_str(v: str, label: str) -> str:
    clean = (v or "").strip()
    try:
        parsed = date.fromisoformat(clean)
    except (TypeError, ValueError):
        raise ValueError(f"{label} wajib berformat YYYY-MM-DD yang valid.") from None
    if parsed.isoformat() != clean:
        raise ValueError(f"{label} wajib berformat YYYY-MM-DD yang valid.")
    return clean


def _validate_periode_str(v: str) -> str:
    clean = (v or "").strip()
    parts = clean.split("-")
    if len(clean) != 7 or len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
        raise ValueError("Periode wajib berformat YYYY-MM.")
    if not 1 <= int(parts[1]) <= 12:
        raise ValueError("Bulan pada periode harus antara 01 hingga 12.")
    return clean


class TaxSettlementLineCreate(BaseModel):
    source_type: str = "GAJI"
    source_kode: str
    person_kode: str
    kat_emp: str = "EMPLOYEE"
    nominal_bruto_sen: int = Field(0, ge=0)
    pot_bpjs_kes_sen: int = Field(0, ge=0)
    pot_bpjs_tk_sen: int = Field(0, ge=0)
    pot_pph21_sen: int = Field(0, ge=0)
    beban_bpjs_kes_er_sen: int = Field(0, ge=0)
    beban_bpjs_tk_er_sen: int = Field(0, ge=0)


class TaxSettlementCreateBody(BaseModel):
    tanggal: str
    periode: str
    keterangan: Optional[str] = ''
    kode: Optional[str] = None
    bank_account_kode: Optional[str] = None
    sumber_dana_kode: Optional[str] = None
    is_direct_post: bool = False
    ntpn_billing: Optional[str] = None
    lines: List[TaxSettlementLineCreate] = []

    @field_validator('kode', 'bank_account_kode', 'sumber_dana_kode', 'ntpn_billing', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('tanggal', mode='after')
    @classmethod
    def validate_tanggal(cls, v):
        return _validate_iso_date_str(v, "Tanggal dokumen")

    @field_validator('periode', mode='after')
    @classmethod
    def validate_periode(cls, v):
        return _validate_periode_str(v)


class TaxSettlementPostPaymentBody(BaseModel):
    bank_account_kode: str
    sumber_dana_kode: Optional[str] = None
    tanggal: Optional[str] = None
    ntpn_billing: Optional[str] = None

    @field_validator('bank_account_kode', mode='after')
    @classmethod
    def validate_bank_code(cls, v):
        if not v or not v.strip():
            raise ValueError('Rekening bank penyetor wajib dipilih.')
        return v.strip()

    @field_validator('sumber_dana_kode', 'tanggal', 'ntpn_billing', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('tanggal', mode='after')
    @classmethod
    def validate_tanggal(cls, v):
        if v is None:
            return None
        return _validate_iso_date_str(v, "Tanggal bayar")


class TaxSettlementVoidBody(BaseModel):
    reason: str

    @field_validator('reason', mode='after')
    @classmethod
    def validate_reason(cls, v):
        clean = (v or '').strip()
        if not clean:
            raise ValueError('Alasan pembatalan wajib diisi.')
        return clean


@router.get("/settlements/preview")
def get_settlement_preview_endpoint(
    periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    user: dict = Depends(get_current_user),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        return get_settlement_preview(c, periode, branch_id)


@router.get("/settlements")
def get_settlements_list_endpoint(
    periode: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return list_settlements(c, periode, branch_id, limit=limit, offset=offset)


@router.get("/settlements/{kode}")
def get_settlement_detail_endpoint(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        return get_settlement(c, kode, branch_id)


@router.post("/settlements")
def post_settlement_create_endpoint(b: TaxSettlementCreateBody, user: dict = Depends(get_current_user)):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return create_settlement(c, b, username, branch_id)


@router.post("/settlements/{kode}/post")
def post_settlement_execute_endpoint(kode: str, b: TaxSettlementPostPaymentBody, user: dict = Depends(get_current_user)):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return post_settlement_payment(
            c, kode, b.bank_account_kode, b.sumber_dana_kode,
            username, branch_id, b.tanggal, b.ntpn_billing
        )


@router.post("/settlements/{kode}/void")
def post_settlement_void_endpoint(kode: str, b: TaxSettlementVoidBody, user: dict = Depends(get_current_user)):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return void_settlement(c, kode, b.reason, username, branch_id)


# ── COMMERCIAL TAX SETTLEMENT (T-14 / K-17) ──────────────────────────────────

from core.commercial_tax_settlement_service import (
    COMMERCIAL_TAX_CATEGORIES,
    create_commercial_settlement,
    get_commercial_settlement,
    get_commercial_settlement_preview,
    list_commercial_settlements,
    post_commercial_settlement_payment,
    void_commercial_settlement,
)


def _validate_commercial_category_str(v: str) -> str:
    clean = (v or "").strip().upper()
    if clean not in COMMERCIAL_TAX_CATEGORIES:
        raise ValueError(
            f"Kategori pajak komersial '{v}' tidak valid. Pilihan: {', '.join(COMMERCIAL_TAX_CATEGORIES)}."
        )
    return clean


class CommercialTaxSelectedKey(BaseModel):
    source_kode: str
    coa_kode: str

    @field_validator("source_kode", "coa_kode", mode="after")
    @classmethod
    def validate_non_empty(cls, v):
        clean = (v or "").strip()
        if not clean:
            raise ValueError("source_kode dan coa_kode wajib diisi.")
        return clean


class CommercialTaxSettlementCreateBody(BaseModel):
    tanggal: str
    periode: str
    category: str
    keterangan: Optional[str] = ""
    bank_account_kode: Optional[str] = None
    sumber_dana_kode: Optional[str] = None
    is_direct_post: bool = False
    ntpn_billing: Optional[str] = None
    selected_keys: List[CommercialTaxSelectedKey] = []

    @field_validator("bank_account_kode", "sumber_dana_kode", "ntpn_billing", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        return None if v == "" else v

    @field_validator("tanggal", mode="after")
    @classmethod
    def validate_tanggal(cls, v):
        return _validate_iso_date_str(v, "Tanggal dokumen")

    @field_validator("periode", mode="after")
    @classmethod
    def validate_periode(cls, v):
        return _validate_periode_str(v)

    @field_validator("category", mode="after")
    @classmethod
    def validate_category(cls, v):
        return _validate_commercial_category_str(v)


class CommercialTaxSettlementPostBody(BaseModel):
    bank_account_kode: str
    sumber_dana_kode: Optional[str] = None
    tanggal: Optional[str] = None
    ntpn_billing: Optional[str] = None

    @field_validator("bank_account_kode", mode="after")
    @classmethod
    def validate_bank_code(cls, v):
        if not v or not v.strip():
            raise ValueError("Rekening bank penyetor wajib dipilih.")
        return v.strip()

    @field_validator("sumber_dana_kode", "tanggal", "ntpn_billing", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        return None if v == "" else v

    @field_validator("tanggal", mode="after")
    @classmethod
    def validate_tanggal(cls, v):
        if v is None:
            return None
        return _validate_iso_date_str(v, "Tanggal bayar")


class CommercialTaxSettlementVoidBody(BaseModel):
    reason: str

    @field_validator("reason", mode="after")
    @classmethod
    def validate_reason(cls, v):
        clean = (v or "").strip()
        if not clean:
            raise ValueError("Alasan pembatalan wajib diisi.")
        return clean


@router.get("/commercial-settlements/preview")
def get_commercial_settlement_preview_endpoint(
    periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    category: str = Query(...),
    user: dict = Depends(get_current_user),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        return get_commercial_settlement_preview(c, periode, category, branch_id)


@router.get("/commercial-settlements")
def get_commercial_settlements_list_endpoint(
    periode: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
    category: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    from fastapi.params import Param
    if isinstance(periode, Param):
        periode = periode.default
    if isinstance(category, Param):
        category = category.default
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return list_commercial_settlements(
            c, periode=periode, category=category, branch_id=branch_id, limit=limit, offset=offset
        )


@router.get("/commercial-settlements/{kode}")
def get_commercial_settlement_detail_endpoint(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        return get_commercial_settlement(c, kode, branch_id)


@router.post("/commercial-settlements")
def post_commercial_settlement_create_endpoint(
    b: CommercialTaxSettlementCreateBody,
    user: dict = Depends(get_current_user),
):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return create_commercial_settlement(c, b, username, branch_id)


@router.post("/commercial-settlements/{kode}/post")
def post_commercial_settlement_execute_endpoint(
    kode: str,
    b: CommercialTaxSettlementPostBody,
    user: dict = Depends(get_current_user),
):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return post_commercial_settlement_payment(
            c,
            kode,
            b.bank_account_kode,
            b.sumber_dana_kode,
            username,
            branch_id,
            b.tanggal,
            b.ntpn_billing,
        )


@router.post("/commercial-settlements/{kode}/void")
def post_commercial_settlement_void_endpoint(
    kode: str,
    b: CommercialTaxSettlementVoidBody,
    user: dict = Depends(get_current_user),
):
    username = _require_actor(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        return void_commercial_settlement(c, kode, b.reason, username, branch_id)


@router.get("/ter-rates")
def get_tax_ter_rates():
    """Daftar referensi tarif efektif rata-rata (TER) PPh 21 PP 58/2023."""
    with db() as c:
        return rows(c.execute(
            """
            SELECT kode_ter, kategori_ter, tipe_frekuensi,
                   min_bruto_sen, max_bruto_sen, rate_bp,
                   berlaku_mulai, berlaku_sampai, is_active
            FROM tax_ter_rates
            WHERE is_active = 1
            ORDER BY kategori_ter, tipe_frekuensi, min_bruto_sen
            """
        ).fetchall())


