from __future__ import annotations
from core.time_helper import get_current_time_str, get_current_date_str
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
"""
payroll/repositories/statutory_repo.py
DBV-71 Fase A — Transition-Only Repository untuk snapshot statutory.

API yang tersedia:
  insert_posted(c, source_type, source_kode, line_id, bpjs_data, pph21_data,
                person_type, person_kode, branch_id, journal_ref_kode)
  void_posted(c, source_type, source_kode, reversal_ref_kode)
  get_by_source(c, source_type, source_kode) → list[dict]

TIDAK ADA: update(), delete(), replace_draft(), atau mutasi status lain.
Snapshot hanya ada saat status = 'Posted' (persist-on-post-only).
"""
from datetime import datetime, timezone


_UTC = timezone.utc


# ── Insert ────────────────────────────────────────────────────────────────────

def insert_posted(
    c,
    *,
    source_type: str,
    source_kode: str,
    line_id: int,
    person_type: str,
    person_kode: str,
    branch_id: int,
    journal_ref_kode: str,
    bpjs_data: dict,
    pph21_data: dict,
    bpjs_hash: str,
    pph21_hash: str,
) -> None:
    """
    Simpan snapshot BPJS dan PPh 21 setelah write_journal() berhasil.
    Dipanggil HANYA jika jurnal sudah sukses di-commit.

    Raises
    ------
    AssertionError : branch_id == 0 (SYSTEM_ROOT — DB belum diaktivasi)
    ValueError     : Snapshot untuk (source_type, source_kode, line_id) sudah ada
    """
    assert branch_id != 0, (
        f"branch_id = 0 (SYSTEM_ROOT) pada {source_type} {source_kode} line {line_id}. "
        f"Aktivasi cabang (current_branch_id) diperlukan sebelum posting."
    )

    # Cek duplikasi (harus idempotent-safe, tapi bukan silent)
    existing_bpjs = c.execute(
        "SELECT 1 FROM payroll_bpjs_results WHERE source_type=? AND source_kode=? AND line_id=?",
        (source_type, source_kode, line_id),
    ).fetchone()
    if existing_bpjs:
        raise ValueError(
            f"Snapshot BPJS untuk {source_type}/{source_kode}/line {line_id} sudah ada. "
            f"Gunakan void_posted terlebih dahulu."
        )

    existing_pph = c.execute(
        "SELECT 1 FROM payroll_pph21_results WHERE source_type=? AND source_kode=? AND line_id=?",
        (source_type, source_kode, line_id),
    ).fetchone()
    if existing_pph:
        raise ValueError(
            f"Snapshot PPh21 untuk {source_type}/{source_kode}/line {line_id} sudah ada."
        )

    now = get_current_time_str()

    # Tentukan parent FK columns berdasarkan source_type
    gaji_kode, upah_kode, mingguan_kode = None, None, None
    if source_type == "GAJI":
        gaji_kode = source_kode
    elif source_type == "UPAH":
        upah_kode = source_kode
    elif source_type == "GAJI_MINGGUAN":
        mingguan_kode = source_kode

    # Insert BPJS snapshot
    c.execute(
        """
        INSERT INTO payroll_bpjs_results (
            source_type, source_kode, line_id, person_type, person_kode,
            regulation_version, input_hash, jkk_risk_class,
            status, is_void, posted_at, journal_ref_kode,
            mtd_bruto_before_sen, bruto_bpjs_sen, bpjs_kes_base_sen,
            bpjs_tk_jp_base_sen,
            pot_bpjs_kes_sen, pot_bpjs_tk_jht_sen, pot_bpjs_tk_jp_sen,
            pot_bpjs_kes_er_sen, pot_bpjs_tk_jht_er_sen, pot_bpjs_tk_jp_er_sen,
            pot_bpjs_tk_jkk_er_sen, pot_bpjs_tk_jkm_er_sen,
            branch_id, gaji_header_kode, upah_header_kode, gaji_mingguan_header_kode,
            created_at, created_by
        ) VALUES (
            :source_type, :source_kode, :line_id, :person_type, :person_kode,
            :regulation_version, :input_hash, :jkk_risk_class,
            'Posted', 0, :posted_at, :journal_ref_kode,
            :mtd_bruto_before_sen, :bruto_bpjs_sen, :bpjs_kes_base_sen,
            :bpjs_tk_jp_base_sen,
            :pot_bpjs_kes_sen, :pot_bpjs_tk_jht_sen, :pot_bpjs_tk_jp_sen,
            :pot_bpjs_kes_er_sen, :pot_bpjs_tk_jht_er_sen, :pot_bpjs_tk_jp_er_sen,
            :pot_bpjs_tk_jkk_er_sen, :pot_bpjs_tk_jkm_er_sen,
            :branch_id, :gaji_header_kode, :upah_header_kode, :gaji_mingguan_header_kode,
            :now, 'system'
        )
        """,
        {
            "source_type":            source_type,
            "source_kode":            source_kode,
            "line_id":                line_id,
            "person_type":            person_type,
            "person_kode":            person_kode,
            "regulation_version":     bpjs_data.get("regulation_version", "DBV71"),
            "input_hash":             bpjs_hash,
            "jkk_risk_class":         bpjs_data.get("jkk_risk_class", "4"),
            "posted_at":              now,
            "journal_ref_kode":       journal_ref_kode,
            "mtd_bruto_before_sen":   bpjs_data.get("mtd_bruto_before_sen", 0),
            "bruto_bpjs_sen":         bpjs_data.get("bruto_bpjs_sen", 0),
            "bpjs_kes_base_sen":      bpjs_data.get("bpjs_kes_base_sen", 0),
            "bpjs_tk_jp_base_sen":    bpjs_data.get("bpjs_tk_jp_base_sen", 0),
            "pot_bpjs_kes_sen":       bpjs_data.get("pot_bpjs_kes_sen", 0),
            "pot_bpjs_tk_jht_sen":    bpjs_data.get("pot_bpjs_tk_jht_sen", 0),
            "pot_bpjs_tk_jp_sen":     bpjs_data.get("pot_bpjs_tk_jp_sen", 0),
            "pot_bpjs_kes_er_sen":    bpjs_data.get("pot_bpjs_kes_er_sen", 0),
            "pot_bpjs_tk_jht_er_sen": bpjs_data.get("pot_bpjs_tk_jht_er_sen", 0),
            "pot_bpjs_tk_jp_er_sen":  bpjs_data.get("pot_bpjs_tk_jp_er_sen", 0),
            "pot_bpjs_tk_jkk_er_sen": bpjs_data.get("pot_bpjs_tk_jkk_er_sen", 0),
            "pot_bpjs_tk_jkm_er_sen": bpjs_data.get("pot_bpjs_tk_jkm_er_sen", 0),
            "branch_id":              branch_id,
            "gaji_header_kode":       gaji_kode,
            "upah_header_kode":       upah_kode,
            "gaji_mingguan_header_kode": mingguan_kode,
            "now":                    now,
        },
    )

    # Insert PPh 21 snapshot
    c.execute(
        """
        INSERT INTO payroll_pph21_results (
            source_type, source_kode, line_id, person_type, person_kode,
            regulation_version, input_hash,
            status, is_void, posted_at, journal_ref_kode,
            metode_pajak, rate_kode, kategori_ter, status_ptkp,
            ptkp_nominal_sen, jumlah_hari_pajak,
            mtd_bruto_before_sen, mtd_tax_paid_before_sen,
            ytd_bruto_before_sen, ytd_tax_paid_before_sen,
            current_bruto_sen, current_dpp_sen, rate_applied_bp,
            bracket_details_json, pot_pph21_sen, pph21_refund_sen,
            branch_id, gaji_header_kode, upah_header_kode, gaji_mingguan_header_kode,
            created_at, created_by
        ) VALUES (
            :source_type, :source_kode, :line_id, :person_type, :person_kode,
            :regulation_version, :input_hash,
            'Posted', 0, :posted_at, :journal_ref_kode,
            :metode_pajak, :rate_kode, :kategori_ter, :status_ptkp,
            :ptkp_nominal_sen, :jumlah_hari_pajak,
            :mtd_bruto_before_sen, :mtd_tax_paid_before_sen,
            :ytd_bruto_before_sen, :ytd_tax_paid_before_sen,
            :current_bruto_sen, :current_dpp_sen, :rate_applied_bp,
            :bracket_details_json, :pot_pph21_sen, :pph21_refund_sen,
            :branch_id, :gaji_header_kode, :upah_header_kode, :gaji_mingguan_header_kode,
            :now, 'system'
        )
        """,
        {
            "source_type":              source_type,
            "source_kode":              source_kode,
            "line_id":                  line_id,
            "person_type":              person_type,
            "person_kode":              person_kode,
            "regulation_version":       pph21_data.get("regulation_version", "DBV71"),
            "input_hash":               pph21_hash,
            "posted_at":                now,
            "journal_ref_kode":         journal_ref_kode,
            "metode_pajak":             pph21_data["metode_pajak"],
            "rate_kode":                pph21_data.get("rate_kode"),
            "kategori_ter":             pph21_data.get("kategori_ter"),
            "status_ptkp":              pph21_data.get("status_ptkp"),
            "ptkp_nominal_sen":         pph21_data.get("ptkp_nominal_sen", 0),
            "jumlah_hari_pajak":        pph21_data.get("jumlah_hari_pajak", 0),
            "mtd_bruto_before_sen":     pph21_data.get("mtd_bruto_before_sen", 0),
            "mtd_tax_paid_before_sen":  pph21_data.get("mtd_tax_paid_before_sen", 0),
            "ytd_bruto_before_sen":     pph21_data.get("ytd_bruto_before_sen", 0),
            "ytd_tax_paid_before_sen":  pph21_data.get("ytd_tax_paid_before_sen", 0),
            "current_bruto_sen":        pph21_data.get("current_bruto_sen", 0),
            "current_dpp_sen":          pph21_data.get("current_dpp_sen", 0),
            "rate_applied_bp":          pph21_data.get("rate_applied_bp", 0),
            "bracket_details_json":     pph21_data.get("bracket_details_json"),
            "pot_pph21_sen":            pph21_data.get("pot_pph21_sen", 0),
            "pph21_refund_sen":         pph21_data.get("pph21_refund_sen", 0),
            "branch_id":                branch_id,
            "gaji_header_kode":         gaji_kode,
            "upah_header_kode":         upah_kode,
            "gaji_mingguan_header_kode": mingguan_kode,
            "now":                      now,
        },
    )


# ── Void ──────────────────────────────────────────────────────────────────────

def void_posted(
    c,
    *,
    source_type: str,
    source_kode: str,
    reversal_ref_kode: str,
) -> None:
    """
    Void seluruh snapshot (BPJS + PPh21) untuk source yang diminta.
    Dipanggil HANYA setelah void_journal() berhasil.
    Hanya snapshot berstatus 'Posted' yang di-void.
    Tidak melakukan apa-apa pada snapshot yang sudah 'Void' (idempotent).
    """
    now = get_current_time_str()

    c.execute(
        """
        UPDATE payroll_bpjs_results
        SET status = 'Void', is_void = 1, reversal_ref_kode = :reversal, updated_at = :now
        WHERE source_type = :stype AND source_kode = :skode AND status = 'Posted'
        """,
        {"reversal": reversal_ref_kode, "now": now, "stype": source_type, "skode": source_kode},
    )
    c.execute(
        """
        UPDATE payroll_pph21_results
        SET status = 'Void', is_void = 1, reversal_ref_kode = :reversal, updated_at = :now
        WHERE source_type = :stype AND source_kode = :skode AND status = 'Posted'
        """,
        {"reversal": reversal_ref_kode, "now": now, "stype": source_type, "skode": source_kode},
    )


# ── Read ──────────────────────────────────────────────────────────────────────

def get_by_source(c, *, source_type: str, source_kode: str) -> dict:
    """
    Kembalikan seluruh snapshot (BPJS + PPh21) untuk source_kode.
    Digunakan untuk audit, laporan, dan test assertion.
    """
    bpjs_rows = c.execute(
        """
        SELECT * FROM payroll_bpjs_results
        WHERE source_type = ? AND source_kode = ?
        ORDER BY line_id, posted_at
        """,
        (source_type, source_kode),
    ).fetchall()

    pph21_rows = c.execute(
        """
        SELECT * FROM payroll_pph21_results
        WHERE source_type = ? AND source_kode = ?
        ORDER BY line_id, posted_at
        """,
        (source_type, source_kode),
    ).fetchall()

    return {
        "bpjs":  [dict(r) for r in bpjs_rows],
        "pph21": [dict(r) for r in pph21_rows],
    }


# ── Consolidation helpers ─────────────────────────────────────────────────────

def insert_consolidation(
    c,
    *,
    weekly_source_kode: str,
    monthly_header_kode: str,
    branch_id: int,
    consolidated_by: str = "system",
) -> None:
    """
    Catat event konsolidasi mingguan → bulanan.
    Partial unique index (uq_active_consolidation) menjamin hanya satu aktif.
    Dipanggil saat gaji_header di-POST dan memuat bruto mingguan.
    """
    c.execute(
        """
        INSERT INTO payroll_consolidation_events
            (weekly_source_kode, monthly_header_kode, branch_id, consolidated_by)
        VALUES (:w, :m, :b, :by)
        """,
        {
            "w":  weekly_source_kode,
            "m":  monthly_header_kode,
            "b":  branch_id,
            "by": consolidated_by,
        },
    )


def void_consolidation(
    c,
    *,
    monthly_header_kode: str,
) -> None:
    """
    Void seluruh event konsolidasi aktif untuk gaji_header yang di-void.
    Setelah void, slip mingguan dapat dikonsolidasikan ke gaji_header lain.
    """
    now = get_current_time_str()
    c.execute(
        """
        UPDATE payroll_consolidation_events
        SET is_void = 1, voided_at = :now
        WHERE monthly_header_kode = :m AND is_void = 0
        """,
        {"now": now, "m": monthly_header_kode},
    )


def check_weekly_is_consolidatable(c, *, weekly_source_kode: str) -> bool:
    """
    True jika slip mingguan belum punya event konsolidasi aktif.
    False jika sudah terkonsolidasi (harus void bulanan terlebih dahulu).
    """
    row = c.execute(
        """
        SELECT id FROM payroll_consolidation_events
        WHERE weekly_source_kode = ? AND is_void = 0
        """,
        (weekly_source_kode,),
    ).fetchone()
    return row is None
