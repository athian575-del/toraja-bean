import calendar
from datetime import date
import logging
from typing import Dict, List, Optional, Any
from fastapi import HTTPException
from core.time_helper import get_current_time_str, get_current_date_str
from core.db_adapter import db, rows, row
from core.money import to_sen, from_sen
from core.enums import SystemModule
from core.settings import require_setting, get_setting, get_current_branch_id
from core.audit_service import write_audit
from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
from core.utils import check_period_lock, normalize_limit_offset

_log = logging.getLogger(__name__)


def _validate_periode_bounds(periode: str) -> tuple[str, str]:
    """Validasi format periode YYYY-MM dan kembalikan (start_date, next_month_start) ANSI-SQL aman."""
    clean = (periode or "").strip()
    parts = clean.split("-")
    if len(clean) != 7 or len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
        raise HTTPException(400, f"Format periode '{periode}' tidak valid. Wajib YYYY-MM.")
    year_num = int(parts[0])
    month_num = int(parts[1])
    if not 1 <= month_num <= 12:
        raise HTTPException(400, f"Bulan pada periode '{periode}' tidak valid (01-12).")
    start_date = f"{year_num:04d}-{month_num:02d}-01"
    if month_num == 12:
        next_month_start = f"{year_num + 1:04d}-01-01"
    else:
        next_month_start = f"{year_num:04d}-{month_num + 1:02d}-01"
    return start_date, next_month_start


def _validate_iso_date(tanggal: str, label: str = "Tanggal") -> str:
    """Validasi format tanggal ISO YYYY-MM-DD secara ketat."""
    clean = (tanggal or "").strip()
    try:
        parsed = date.fromisoformat(clean)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{label} '{tanggal}' tidak valid. Gunakan format YYYY-MM-DD.") from None
    if parsed.isoformat() != clean:
        raise HTTPException(400, f"{label} '{tanggal}' tidak valid. Gunakan format YYYY-MM-DD.")
    return clean


def _generate_settlement_kode(c, tanggal: str) -> str:
    """Bentuk kode dokumen penyetoran pajak:
    1. Rezim 2 (Node Teraktivasi / Disisipkan Kode Cabang): Delegasi penuh ke mesin numbering terpusat.
    2. Rezim 1 (Mode Default Bawaan Pabrik / Unit Test): Fallback dinamis berbasis default_prefix.
    """
    from core.numbering import _load_default_prefix_map
    default_prefix = _load_default_prefix_map().get("tax_settlement", "TS")
    eff_date = tanggal or get_current_date_str()
    rule = c.execute(
        "SELECT prefix FROM numbering_rules WHERE entity_name = 'tax_settlement' AND is_active = 1"
    ).fetchone()
    if rule:
        rule_prefix = (rule["prefix"] if isinstance(rule, dict) else rule[0]) or ""
        # Rezim 2: Prefix sudah disisipkan kode cabang oleh setup-node (bukan default pabrik)
        if rule_prefix and rule_prefix != default_prefix:
            from core.numbering import generate_kode
            return generate_kode(c, "tax_settlement", transaction_date=eff_date)

        base_prefix = rule_prefix or default_prefix
    else:
        base_prefix = default_prefix

    # Rezim 1: Mode Default bawaan pabrik (Pra-aktivasi cabang / environment test)
    dt_part = eff_date.replace("-", "")[2:6]
    pattern = f"{base_prefix}-{dt_part}-%"
    last = c.execute(
        "SELECT kode FROM tax_settlement_header WHERE kode LIKE :pattern ORDER BY kode DESC LIMIT 1",
        {"pattern": pattern},
    ).fetchone()
    last_kode = (last["kode"] if isinstance(last, dict) else last[0]) if last else None
    if last_kode:
        try:
            seq = int(str(last_kode).split("-")[-1]) + 1
        except Exception:
            seq = 1
    else:
        seq = 1
    return f"{base_prefix}-{dt_part}-{seq:03d}"


def validate_bank_account(c, bank_account_kode: str, branch_id: Optional[int] = None) -> dict:
    """Validasi rekening bank untuk penyetoran pajak/BPJS (Universal COA & isolasi cabang)."""
    if not bank_account_kode or not bank_account_kode.strip():
        raise HTTPException(400, "Rekening bank penyetor wajib dipilih.")

    acc = c.execute(
        """
        SELECT kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id
        FROM bank_accounts
        WHERE kode = :kode
        """,
        {"kode": bank_account_kode.strip()},
    ).fetchone()
    if not acc:
        raise HTTPException(400, f"Rekening bank dengan kode '{bank_account_kode}' tidak ditemukan.")
    acc_dict = dict(acc)
    if branch_id and branch_id != 0:
        acc_branch = int(acc_dict.get("branch_id") or 0)
        if acc_branch != 0 and acc_branch != int(branch_id):
            raise HTTPException(
                403,
                f"Rekening bank '{bank_account_kode}' bukan milik cabang aktif (cabang {branch_id}).",
            )
    if not acc_dict.get("is_active"):
        raise HTTPException(400, f"Rekening bank '{bank_account_kode}' ({acc_dict.get('bank_nama')}) dalam status non-aktif.")
    if not acc_dict.get("coa_kode"):
        raise HTTPException(400, f"Rekening bank '{bank_account_kode}' belum memiliki konfigurasi Akun COA.")
    return acc_dict


def _apply_pph21_refund_compensation(lines: list) -> tuple[list, int, int, int]:
    """
    Menormalkan kewajiban PPh 21 kurang bayar terhadap kompensasi lebih bayar Desember.
    Constraint `CHECK (pot_pph21_sen >= 0)` pada `tax_settlement_lines` dijaga dengan
    mengurangkan total refund masa pajak secara berurutan ke baris yang bersaldo positif,
    sehingga `SUM(pot_pph21_sen)` tetap tepat sama dengan liabilitas neto `akun_pph21` di GL.
    """
    for item in lines:
        gross_pph21 = max(0, int(item.get("pot_pph21_gross_sen", item.get("pot_pph21_sen", 0)) or 0))
        refund_pph21 = max(0, int(item.get("pph21_refund_sen", 0) or 0))
        item["pot_pph21_gross_sen"] = gross_pph21
        item["pph21_refund_sen"] = refund_pph21
        item["pot_pph21_sen"] = gross_pph21

    total_gross = sum(item["pot_pph21_gross_sen"] for item in lines)
    total_refund = sum(item["pph21_refund_sen"] for item in lines)
    remaining_refund = total_refund

    if remaining_refund > 0:
        for item in lines:
            if remaining_refund <= 0:
                break
            if item["pot_pph21_sen"] > 0:
                deduct = min(item["pot_pph21_sen"], remaining_refund)
                item["pot_pph21_sen"] -= deduct
                remaining_refund -= deduct

    return lines, total_gross, total_refund, remaining_refund


def get_settlement_preview(c, periode: str, branch_id: int) -> dict:
    """
    Menghitung rekapitulasi kewajiban statutory (PPh 21 & BPJS) dari slip gaji/upah
    yang telah berstatus 'Posted' pada periode tertentu dan belum pernah disetor.
    Menggunakan `payroll_pph21_results` & `payroll_bpjs_results` sebagai 1 sumber kebenaran
    (termasuk PPh 21 skema NETT & kompensasi lebih bayar Desember), dengan fallback aman
    ke kolom baris slip gaji/upah bila snapshot historis tidak tersedia.
    """
    start_date, next_month_start = _validate_periode_bounds(periode)
    params = {
        "periode": periode.strip(),
        "branch_id": branch_id,
        "start_date": start_date,
        "next_month_start": next_month_start,
    }
    gaji_candidates = c.execute(
        """
        SELECT 
            'GAJI' AS source_type,
            gh.kode AS source_kode,
            gl.employee_kode AS person_kode,
            'EMPLOYEE' AS kat_emp,
            COALESCE(
                ppr.current_bruto_sen,
                COALESCE(gl.gaji_pokok,0) + COALESCE(gl.tunj_jabatan,0) + COALESCE(gl.tunj_makan,0) + 
                COALESCE(gl.tunj_transport,0) + COALESCE(gl.lembur,0) + COALESCE(gl.tunj_lain,0)
            ) AS nominal_bruto_sen,
            COALESCE(pbr.pot_bpjs_kes_sen, gl.pot_bpjs_kes, 0) AS pot_bpjs_kes_sen,
            COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, gl.pot_bpjs_tk, 0) AS pot_bpjs_tk_sen,
            COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) AS pot_pph21_gross_sen,
            COALESCE(ppr.pph21_refund_sen, gl.pph21_refund_sen, 0) AS pph21_refund_sen,
            COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) AS pot_pph21_sen,
            COALESCE(pbr.pot_bpjs_kes_er_sen, gl.pot_bpjs_kes_er, 0) AS beban_bpjs_kes_er_sen,
            COALESCE(
                pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
                pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
                gl.pot_bpjs_tk_er,
                0
            ) AS beban_bpjs_tk_er_sen,
            e.nama AS person_nama
        FROM gaji_lines gl
        JOIN gaji_header gh ON gh.kode = gl.header_kode
        JOIN employees e ON e.kode = gl.employee_kode
        LEFT JOIN payroll_pph21_results ppr
          ON ppr.source_type = 'GAJI'
         AND ppr.source_kode = gh.kode
         AND ppr.line_id = gl.id
         AND ppr.is_void = 0
        LEFT JOIN payroll_bpjs_results pbr
          ON pbr.source_type = 'GAJI'
         AND pbr.source_kode = gh.kode
         AND pbr.line_id = gl.id
         AND pbr.is_void = 0
        WHERE gh.periode = :periode
          AND (gh.branch_id = :branch_id OR :branch_id = 0)
          AND UPPER(gh.status) = 'POSTED'
          AND (
              COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) > 0
              OR COALESCE(ppr.pph21_refund_sen, gl.pph21_refund_sen, 0) > 0
              OR COALESCE(pbr.pot_bpjs_kes_sen, gl.pot_bpjs_kes, 0) > 0
              OR COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, gl.pot_bpjs_tk, 0) > 0
              OR COALESCE(pbr.pot_bpjs_kes_er_sen, gl.pot_bpjs_kes_er, 0) > 0
              OR COALESCE(
                  pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
                  pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
                  gl.pot_bpjs_tk_er,
                  0
              ) > 0
          )
          AND NOT EXISTS (
              SELECT 1 FROM tax_settlement_lines tsl
              JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
              WHERE tsl.source_type = 'GAJI'
                AND tsl.source_kode = gh.kode
                AND tsl.person_kode = gl.employee_kode
                AND (tsh.branch_id = :branch_id OR :branch_id = 0)
                AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
          )
        ORDER BY gh.kode, gl.employee_kode
        """,
        params
    ).fetchall()

    upah_candidates = c.execute(
        """
        SELECT 
            'UPAH' AS source_type,
            uh.kode AS source_kode,
            COALESCE(
                NULLIF(ul.worker_kode, ''),
                ppr.person_kode,
                NULLIF(lm.worker_kode, ''),
                CAST(ul.member_id AS TEXT)
            ) AS person_kode,
            'WORKER' AS kat_emp,
            COALESCE(
                ppr.current_bruto_sen,
                COALESCE(ul.upah_pokok,0) + COALESCE(ul.lembur,0) + COALESCE(ul.uang_makan,0) + 
                COALESCE(ul.uang_transport,0) + COALESCE(ul.uang_lain,0)
            ) AS nominal_bruto_sen,
            COALESCE(pbr.pot_bpjs_kes_sen, ul.pot_bpjs_kes, 0) AS pot_bpjs_kes_sen,
            COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, ul.pot_bpjs_tk, 0) AS pot_bpjs_tk_sen,
            COALESCE(ppr.pot_pph21_sen, ul.pot_pph21, 0) AS pot_pph21_gross_sen,
            COALESCE(ppr.pph21_refund_sen, ul.pph21_refund_sen, 0) AS pph21_refund_sen,
            COALESCE(ppr.pot_pph21_sen, ul.pot_pph21, 0) AS pot_pph21_sen,
            COALESCE(pbr.pot_bpjs_kes_er_sen, 0) AS beban_bpjs_kes_er_sen,
            COALESCE(
                pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
                pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
                0
            ) AS beban_bpjs_tk_er_sen,
            COALESCE(
                w.nama,
                lm.nama,
                NULLIF(ul.worker_kode, ''),
                ppr.person_kode,
                CAST(ul.member_id AS TEXT)
            ) AS person_nama
        FROM upah_lines ul
        JOIN upah_header uh ON uh.kode = ul.header_kode
        LEFT JOIN labor_members lm ON lm.id = ul.member_id
        LEFT JOIN workers w ON w.kode = COALESCE(NULLIF(ul.worker_kode, ''), NULLIF(lm.worker_kode, ''))
        LEFT JOIN payroll_pph21_results ppr
          ON ppr.source_type = 'UPAH'
         AND ppr.source_kode = uh.kode
         AND ppr.line_id = ul.id
         AND ppr.is_void = 0
        LEFT JOIN payroll_bpjs_results pbr
          ON pbr.source_type = 'UPAH'
         AND pbr.source_kode = uh.kode
         AND pbr.line_id = ul.id
         AND pbr.is_void = 0
        WHERE uh.tanggal >= :start_date
          AND uh.tanggal < :next_month_start
          AND (uh.branch_id = :branch_id OR :branch_id = 0)
          AND UPPER(uh.status) = 'POSTED'
          AND (
              COALESCE(ppr.pot_pph21_sen, ul.pot_pph21, 0) > 0
              OR COALESCE(ppr.pph21_refund_sen, ul.pph21_refund_sen, 0) > 0
              OR COALESCE(pbr.pot_bpjs_kes_sen, ul.pot_bpjs_kes, 0) > 0
              OR COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, ul.pot_bpjs_tk, 0) > 0
              OR COALESCE(pbr.pot_bpjs_kes_er_sen, 0) > 0
              OR COALESCE(
                  pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
                  pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
                  0
              ) > 0
          )
          AND NOT EXISTS (
              SELECT 1 FROM tax_settlement_lines tsl
              JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
              WHERE tsl.source_type = 'UPAH'
                AND tsl.source_kode = uh.kode
                AND tsl.person_kode = COALESCE(
                    NULLIF(ul.worker_kode, ''),
                    ppr.person_kode,
                    NULLIF(lm.worker_kode, ''),
                    CAST(ul.member_id AS TEXT)
                )
                AND (tsh.branch_id = :branch_id OR :branch_id = 0)
                AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
          )
        ORDER BY uh.kode, person_kode
        """,
        params
    ).fetchall()

    raw_lines = [dict(r) for r in gaji_candidates] + [dict(r) for r in upah_candidates]
    all_lines, tot_pph21_gross, tot_pph21_refund, excess_pph21_refund = _apply_pph21_refund_compensation(raw_lines)

    unconsolidated_rows = c.execute(
        """
        SELECT gmh.kode
        FROM gaji_mingguan_header gmh
        WHERE gmh.tanggal >= :start_date
          AND gmh.tanggal < :next_month_start
          AND (gmh.branch_id = :branch_id OR :branch_id = 0)
          AND UPPER(gmh.status) = 'POSTED'
          AND NOT EXISTS (
              SELECT 1 FROM payroll_consolidation_events pce
              WHERE pce.weekly_source_kode = gmh.kode AND pce.is_void = 0
          )
        ORDER BY gmh.kode
        """,
        params,
    ).fetchall()
    unconsolidated_weekly_kodes = [r["kode"] for r in unconsolidated_rows]

    tot_bruto = sum(l["nominal_bruto_sen"] for l in all_lines)
    tot_pph21 = sum(l["pot_pph21_sen"] for l in all_lines)
    tot_bpjs_kes = sum(l["pot_bpjs_kes_sen"] + l["beban_bpjs_kes_er_sen"] for l in all_lines)
    tot_bpjs_tk = sum(l["pot_bpjs_tk_sen"] + l["beban_bpjs_tk_er_sen"] for l in all_lines)
    grand_tot = tot_pph21 + tot_bpjs_kes + tot_bpjs_tk

    return {
        "periode": periode.strip(),
        "lines": all_lines,
        "unconsolidated_weekly_kodes": unconsolidated_weekly_kodes,
        "metrics": {
            "total_personel": len(all_lines),
            "total_bruto_sen": tot_bruto,
            "total_bruto": from_sen(tot_bruto),
            "total_pph21_gross_sen": tot_pph21_gross,
            "total_pph21_gross": from_sen(tot_pph21_gross),
            "total_pph21_refund_sen": tot_pph21_refund,
            "total_pph21_refund": from_sen(tot_pph21_refund),
            "excess_pph21_refund_sen": excess_pph21_refund,
            "excess_pph21_refund": from_sen(excess_pph21_refund),
            "total_pph21_sen": tot_pph21,
            "total_pph21": from_sen(tot_pph21),
            "total_bpjs_kes_sen": tot_bpjs_kes,
            "total_bpjs_kes": from_sen(tot_bpjs_kes),
            "total_bpjs_tk_sen": tot_bpjs_tk,
            "total_bpjs_tk": from_sen(tot_bpjs_tk),
            "grand_total_sen": grand_tot,
            "grand_total": from_sen(grand_tot),
            "unconsolidated_weekly_count": len(unconsolidated_weekly_kodes),
        }
    }


def list_settlements(
    c,
    periode: Optional[str] = None,
    branch_id: Optional[int] = None,
    limit: int = 500,
    offset: int = 0,
) -> list:
    """Mengambil daftar berkas tax_settlement_header beserta ringkasan nilai dan data bank."""
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    query = """
        SELECT 
            tsh.kode,
            tsh.tanggal,
            tsh.periode,
            tsh.keterangan,
            tsh.status,
            tsh.journal_ref_posting_kode,
            tsh.bank_account_kode,
            tsh.sumber_dana_kode,
            tsh.link_01 AS ntpn_billing,
            tsh.branch_id,
            tsh.created_at,
            tsh.created_by,
            tsh.updated_at,
            tsh.updated_by,
            ba.bank_nama,
            ba.no_rekening,
            ba.nama_rekening,
            COALESCE(SUM(tsl.nominal_bruto_sen), 0) AS total_bruto_sen,
            COALESCE(SUM(tsl.pot_pph21_sen), 0) AS total_pph21_sen,
            COALESCE(SUM(tsl.pot_bpjs_kes_sen + tsl.beban_bpjs_kes_er_sen), 0) AS total_bpjs_kes_sen,
            COALESCE(SUM(tsl.pot_bpjs_tk_sen + tsl.beban_bpjs_tk_er_sen), 0) AS total_bpjs_tk_sen,
            COALESCE(SUM(tsl.pot_pph21_sen + tsl.pot_bpjs_kes_sen + tsl.beban_bpjs_kes_er_sen + 
                         tsl.pot_bpjs_tk_sen + tsl.beban_bpjs_tk_er_sen), 0) AS grand_total_sen
        FROM tax_settlement_header tsh
        LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
        LEFT JOIN tax_settlement_lines tsl ON tsl.header_kode = tsh.kode
    """
    conditions = ["UPPER(COALESCE(tsh.anchor_1, 'PAYROLL')) <> 'COMMERCIAL'"]
    params: Dict[str, Any] = {}
    if periode:
        _validate_periode_bounds(periode)
        conditions.append("tsh.periode = :periode")
        params["periode"] = periode.strip()
    if branch_id and branch_id != 0:
        conditions.append("tsh.branch_id = :branch_id")
        params["branch_id"] = branch_id

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += """
        GROUP BY
            tsh.kode, tsh.tanggal, tsh.periode, tsh.keterangan, tsh.status,
            tsh.journal_ref_posting_kode, tsh.bank_account_kode, tsh.sumber_dana_kode,
            tsh.link_01, tsh.branch_id, tsh.created_at, tsh.created_by,
            tsh.updated_at, tsh.updated_by, ba.bank_nama, ba.no_rekening, ba.nama_rekening
        ORDER BY tsh.tanggal DESC, tsh.kode DESC
        LIMIT :limit OFFSET :offset
    """
    params["limit"] = limit
    params["offset"] = offset

    raw = c.execute(query, params).fetchall()
    results = []
    for r in raw:
        d = dict(r)
        d["ntpn_billing"] = d.get("ntpn_billing") or d.get("link_01") or ""
        d["total_bruto"] = from_sen(d["total_bruto_sen"])
        d["total_pph21"] = from_sen(d["total_pph21_sen"])
        d["total_bpjs_kes"] = from_sen(d["total_bpjs_kes_sen"])
        d["total_bpjs_tk"] = from_sen(d["total_bpjs_tk_sen"])
        d["grand_total"] = from_sen(d["grand_total_sen"])
        results.append(d)
    return results


def get_settlement(c, kode: str, branch_id: Optional[int] = None) -> dict:
    """Mengambil satu dokumen settlement pajak beserta seluruh rincian barisnya."""
    params: Dict[str, Any] = {"kode": kode}
    branch_clause = ""
    if branch_id and branch_id != 0:
        branch_clause = " AND tsh.branch_id = :branch_id"
        params["branch_id"] = branch_id

    h_row = c.execute(
        f"""
        SELECT 
            tsh.*,
            ba.bank_nama,
            ba.no_rekening,
            ba.nama_rekening
        FROM tax_settlement_header tsh
        LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
        WHERE tsh.kode = :kode
          AND UPPER(COALESCE(tsh.anchor_1, 'PAYROLL')) <> 'COMMERCIAL'{branch_clause}
        """,
        params,
    ).fetchone()
    if not h_row:
        raise HTTPException(404, f"Dokumen settlement pajak '{kode}' tidak ditemukan.")

    header = dict(h_row)
    header["ntpn_billing"] = header.get("link_01") or ""
    lines_raw = c.execute(
        """
        SELECT 
            tsl.*,
            CASE 
                WHEN tsl.kat_emp = 'EMPLOYEE' THEN (SELECT nama FROM employees WHERE kode = tsl.person_kode LIMIT 1)
                ELSE COALESCE(
                    (SELECT nama FROM workers WHERE kode = tsl.person_kode LIMIT 1),
                    (SELECT lm.nama FROM labor_members lm WHERE CAST(lm.id AS TEXT) = tsl.person_kode LIMIT 1),
                    (SELECT lm.nama FROM upah_lines ul
                     JOIN labor_members lm ON lm.id = ul.member_id
                     WHERE ul.header_kode = tsl.source_kode
                       AND COALESCE(NULLIF(ul.worker_kode, ''), NULLIF(lm.worker_kode, ''), CAST(ul.member_id AS TEXT)) = tsl.person_kode
                     LIMIT 1)
                )
            END AS person_nama
        FROM tax_settlement_lines tsl
        WHERE tsl.header_kode = :kode
        ORDER BY tsl.id ASC
        """,
        {"kode": kode},
    ).fetchall()

    lines = []
    for l in lines_raw:
        ld = dict(l)
        ld["nominal_bruto"] = from_sen(ld["nominal_bruto_sen"])
        ld["pot_pph21"] = from_sen(ld["pot_pph21_sen"])
        ld["pot_bpjs_kes"] = from_sen(ld["pot_bpjs_kes_sen"])
        ld["pot_bpjs_tk"] = from_sen(ld["pot_bpjs_tk_sen"])
        ld["beban_bpjs_kes_er"] = from_sen(ld["beban_bpjs_kes_er_sen"])
        ld["beban_bpjs_tk_er"] = from_sen(ld["beban_bpjs_tk_er_sen"])
        ld["total_setor_sen"] = (
            ld["pot_pph21_sen"] + ld["pot_bpjs_kes_sen"] + ld["beban_bpjs_kes_er_sen"] +
            ld["pot_bpjs_tk_sen"] + ld["beban_bpjs_tk_er_sen"]
        )
        ld["total_setor"] = from_sen(ld["total_setor_sen"])
        lines.append(ld)

    tot_bruto = sum(l["nominal_bruto_sen"] for l in lines)
    tot_pph21 = sum(l["pot_pph21_sen"] for l in lines)
    tot_bpjs_kes = sum(l["pot_bpjs_kes_sen"] + l["beban_bpjs_kes_er_sen"] for l in lines)
    tot_bpjs_tk = sum(l["pot_bpjs_tk_sen"] + l["beban_bpjs_tk_er_sen"] for l in lines)
    grand_tot = tot_pph21 + tot_bpjs_kes + tot_bpjs_tk

    header["lines"] = lines
    header["metrics"] = {
        "total_lines": len(lines),
        "total_bruto_sen": tot_bruto,
        "total_bruto": from_sen(tot_bruto),
        "total_pph21_sen": tot_pph21,
        "total_pph21": from_sen(tot_pph21),
        "total_bpjs_kes_sen": tot_bpjs_kes,
        "total_bpjs_kes": from_sen(tot_bpjs_kes),
        "total_bpjs_tk_sen": tot_bpjs_tk,
        "total_bpjs_tk": from_sen(tot_bpjs_tk),
        "grand_total_sen": grand_tot,
        "grand_total": from_sen(grand_tot),
    }
    return header


def create_settlement(c, payload, username: str, branch_id: int) -> dict:
    """
    Membuat dokumen penyelesaian pajak (Draft atau Langsung Post).
    Jika is_direct_post=True, bank_account_kode WAJIB disertakan dan valid.
    """
    now = get_current_time_str()
    tanggal = _validate_iso_date(payload.tanggal or get_current_date_str(), "Tanggal dokumen")
    periode = (payload.periode or "").strip()
    _validate_periode_bounds(periode)
    if payload.is_direct_post:
        check_period_lock(c, tanggal)

    c.lock_transaction_key(f"tax-settlement:{branch_id}:{periode}")

    # Validasi awal rekening bank (jika direct post wajib; jika draft dan diisi tetap divalidasi)
    if payload.is_direct_post:
        if not payload.bank_account_kode:
            raise HTTPException(400, "Pencairan/penyetoran langsung memerlukan pilihan Rekening Bank penyetor.")
        validate_bank_account(c, payload.bank_account_kode, branch_id=branch_id)
    elif payload.bank_account_kode:
        validate_bank_account(c, payload.bank_account_kode, branch_id=branch_id)

    # Selalu terbitkan nomor resmi melalui mesin penomoran server (abaikan override kode klien)
    kode = _generate_settlement_kode(c, tanggal)

    preview = get_settlement_preview(c, periode, branch_id)
    candidate_lines = preview["lines"]
    candidate_map = {
        (item["source_type"], item["source_kode"], item["person_kode"]): item
        for item in candidate_lines
    }

    money_fields = (
        "nominal_bruto_sen",
        "pot_bpjs_kes_sen",
        "pot_bpjs_tk_sen",
        "pot_pph21_sen",
        "beban_bpjs_kes_er_sen",
        "beban_bpjs_tk_er_sen",
    )

    raw_payload_lines = payload.lines or []
    lines_to_insert: list[dict] = []
    if not raw_payload_lines:
        if not candidate_lines:
            raise HTTPException(400, f"Tidak ada data potongan pajak atau iuran BPJS yang siap disetor untuk periode {periode}.")
        lines_to_insert = candidate_lines
    else:
        seen_keys: set[tuple[str, str, str]] = set()
        for item in raw_payload_lines:
            item_dict = item if isinstance(item, dict) else item.model_dump()
            for mf in money_fields:
                raw_val = item_dict.get(mf, 0)
                if raw_val is None:
                    raw_val = 0
                if int(raw_val) < 0:
                    raise HTTPException(400, f"Nilai '{mf}' pada rincian setoran pajak tidak boleh negatif.")

            stype = (item_dict.get("source_type") or "").strip().upper()
            skode = (item_dict.get("source_kode") or "").strip()
            pkode = (item_dict.get("person_kode") or "").strip()
            key = (stype, skode, pkode)
            if key in seen_keys:
                raise HTTPException(400, f"Duplikasi baris setoran untuk {stype} '{skode}' - '{pkode}'.")
            seen_keys.add(key)

            auth_item = candidate_map.get(key)
            if not auth_item:
                already_settled = c.execute(
                    """
                    SELECT tsh.kode, tsh.status
                    FROM tax_settlement_lines tsl
                    JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
                    WHERE tsl.source_type = :stype
                      AND tsl.source_kode = :skode
                      AND tsl.person_kode = :pkode
                      AND (tsh.branch_id = :branch_id OR :branch_id = 0)
                      AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
                    LIMIT 1
                    """,
                    {"stype": stype, "skode": skode, "pkode": pkode, "branch_id": branch_id},
                ).fetchone()
                if already_settled:
                    raise HTTPException(
                        409,
                        f"Data {stype} '{skode}' untuk '{pkode}' sudah terdaftar pada dokumen setoran '{already_settled['kode']}' ({already_settled['status']}).",
                    )
                raise HTTPException(
                    400,
                    f"Baris setoran {stype} '{skode}' untuk '{pkode}' tidak valid, belum berstatus Posted, atau bukan milik cabang/periode {periode}.",
                )

            if (item_dict.get("kat_emp") or "").strip().upper() != (auth_item.get("kat_emp") or "").strip().upper():
                raise HTTPException(400, f"Kategori personel untuk {stype} '{skode}' - '{pkode}' tidak sesuai data server.")
            for mf in money_fields:
                if int(item_dict.get(mf, 0) or 0) != int(auth_item.get(mf, 0) or 0):
                    raise HTTPException(
                        400,
                        f"Nominal '{mf}' untuk {stype} '{skode}' - '{pkode}' tidak cocok dengan perhitungan resmi server.",
                    )
            lines_to_insert.append(auth_item)

    # Insert Header
    clean_ntpn = (getattr(payload, "ntpn_billing", None) or "").strip() or None
    c.execute(
        """
        INSERT INTO tax_settlement_header (
            kode, tanggal, periode, keterangan, status, version, branch_id,
            created_at, created_by, bank_account_kode, sumber_dana_kode, link_01
        ) VALUES (
            :kode, :tanggal, :periode, :keterangan, 'Draft', 1, :branch_id,
            :created_at, :created_by, :bank_account_kode, :sumber_dana_kode, :link_01
        )
        """,
        {
            "kode": kode,
            "tanggal": tanggal,
            "periode": periode,
            "keterangan": payload.keterangan or f"Setoran Pajak & BPJS Masa {periode}",
            "branch_id": branch_id,
            "created_at": now,
            "created_by": username,
            "bank_account_kode": payload.bank_account_kode or None,
            "sumber_dana_kode": payload.sumber_dana_kode or None,
            "link_01": clean_ntpn,
        },
    )

    # Insert Lines (tanpa silent negative clamping)
    line_idx = 1
    for item in lines_to_insert:
        item_dict = item if isinstance(item, dict) else item.model_dump()
        for mf in money_fields:
            if int(item_dict.get(mf, 0) or 0) < 0:
                raise HTTPException(400, f"Nilai '{mf}' tidak boleh negatif.")
        c.execute(
            """
            INSERT INTO tax_settlement_lines (
                header_kode, id, source_type, source_kode, person_kode, kat_emp,
                nominal_bruto_sen, pot_bpjs_kes_sen, pot_bpjs_tk_sen, pot_pph21_sen,
                beban_bpjs_kes_er_sen, beban_bpjs_tk_er_sen, branch_id, created_at, created_by
            ) VALUES (
                :header_kode, :id, :source_type, :source_kode, :person_kode, :kat_emp,
                :nominal_bruto_sen, :pot_bpjs_kes_sen, :pot_bpjs_tk_sen, :pot_pph21_sen,
                :beban_bpjs_kes_er_sen, :beban_bpjs_tk_er_sen, :branch_id, :created_at, :created_by
            )
            """,
            {
                "header_kode": kode,
                "id": line_idx,
                "source_type": item_dict.get("source_type", "GAJI"),
                "source_kode": item_dict.get("source_kode", ""),
                "person_kode": item_dict.get("person_kode", ""),
                "kat_emp": item_dict.get("kat_emp", "EMPLOYEE"),
                "nominal_bruto_sen": int(item_dict.get("nominal_bruto_sen", 0) or 0),
                "pot_bpjs_kes_sen": int(item_dict.get("pot_bpjs_kes_sen", 0) or 0),
                "pot_bpjs_tk_sen": int(item_dict.get("pot_bpjs_tk_sen", 0) or 0),
                "pot_pph21_sen": int(item_dict.get("pot_pph21_sen", 0) or 0),
                "beban_bpjs_kes_er_sen": int(item_dict.get("beban_bpjs_kes_er_sen", 0) or 0),
                "beban_bpjs_tk_er_sen": int(item_dict.get("beban_bpjs_tk_er_sen", 0) or 0),
                "branch_id": branch_id,
                "created_at": now,
                "created_by": username,
            }
        )
        line_idx += 1

    write_audit(c, table="tax_settlement_header", record_id=kode, action="INSERT", old_value=None, new_value={"kode": kode, "status": "Draft"}, user=username)

    if payload.is_direct_post:
        return post_settlement_payment(
            c, kode, payload.bank_account_kode, payload.sumber_dana_kode,
            username, branch_id, tanggal, ntpn_billing=clean_ntpn
        )

    return {"ok": True, "kode": kode, "status": "Draft", "ntpn_billing": clean_ntpn or ""}


def _resolve_bpjs_tk_settlement_debits(c, lines: list[dict], periode: str, branch_id: int = 0) -> list[JournalLine]:
    """
    Memecah pelunasan liabilitas BPJS Ketenagakerjaan ke 4 sub-akun resmi
    (JHT, JP, JKK, JKM) berdasarkan agregasi seluruh baris aktif `payroll_bpjs_results`,
    dengan zero silent fallback: gagal eksplisit HTTP 400 apabila akun liabilitas wajib kosong.
    """
    akun_tk_agg = (get_setting(c, "akun_hutang_bpjs_tk") or "").strip()
    akun_jht = (get_setting(c, "akun_hutang_bpjs_tk_jht") or "").strip()
    akun_jp = (get_setting(c, "akun_hutang_bpjs_tk_jp") or "").strip()
    akun_jkk = (get_setting(c, "akun_hutang_bpjs_tk_jkk") or "").strip()
    akun_jkm = (get_setting(c, "akun_hutang_bpjs_tk_jkm") or "").strip()
    distinct_subs = ({akun_jht, akun_jp, akun_jkk, akun_jkm} - {"", akun_tk_agg})

    journal_ref_cache: dict[tuple[str, str], Optional[str]] = {}
    journal_credits_cache: dict[str, set[str]] = {}
    ordered_slots = ["JHT", "JP", "JKK", "JKM", "UMUM"]
    coa_slot_totals: dict[str, int] = {}
    coa_labels: dict[str, list[str]] = {}

    def _add_alloc(coa_kode: str, slot_label: str, amount_sen: int) -> None:
        if amount_sen <= 0:
            return
        coa_slot_totals[coa_kode] = coa_slot_totals.get(coa_kode, 0) + amount_sen
        labels = coa_labels.setdefault(coa_kode, [])
        if slot_label not in labels:
            labels.append(slot_label)

    def _source_credit_coas(source_type: str, source_kode: str, snap_jref: Optional[str]) -> set[str]:
        key = (source_type, source_kode)
        if key not in journal_ref_cache:
            jref = snap_jref
            if not jref:
                tbl_map = {"GAJI": "gaji_header", "UPAH": "upah_header"}
                tbl = tbl_map.get(source_type)
                if tbl:
                    h_jref = c.execute(
                        f"SELECT journal_ref_posting_kode FROM {tbl} WHERE kode = :kode AND (branch_id = :branch_id OR :branch_id = 0)",
                        {"kode": source_kode, "branch_id": branch_id},
                    ).fetchone()
                    if h_jref:
                        jref = h_jref.get("journal_ref_posting_kode")
            journal_ref_cache[key] = jref
        jref = journal_ref_cache[key]
        if not jref:
            return set()
        if jref not in journal_credits_cache:
            cr_rows = c.execute(
                "SELECT DISTINCT coa_kode FROM journal_lines WHERE header_kode = :jref AND kredit > 0",
                {"jref": jref},
            ).fetchall()
            journal_credits_cache[jref] = {r["coa_kode"] for r in cr_rows if r.get("coa_kode")}
        return journal_credits_cache[jref]

    grouped_tk_totals: dict[tuple[str, str, str], int] = {}
    for l in lines:
        line_tk_sen = int(l["pot_bpjs_tk_sen"] or 0) + int(l["beban_bpjs_tk_er_sen"] or 0)
        if line_tk_sen <= 0:
            continue
        key = (l["source_type"], l["source_kode"], l["person_kode"])
        grouped_tk_totals[key] = grouped_tk_totals.get(key, 0) + line_tk_sen

    for (stype, skode, pkode), line_tk_sen in grouped_tk_totals.items():
        bpjs_rows = c.execute(
            """
            SELECT journal_ref_kode,
                   pot_bpjs_tk_jht_sen, pot_bpjs_tk_jp_sen,
                   pot_bpjs_tk_jht_er_sen, pot_bpjs_tk_jp_er_sen,
                   pot_bpjs_tk_jkk_er_sen, pot_bpjs_tk_jkm_er_sen
            FROM payroll_bpjs_results
            WHERE source_type = :stype
              AND source_kode = :skode
              AND person_kode = :pkode
              AND (branch_id = :branch_id OR :branch_id = 0)
              AND is_void = 0
            ORDER BY line_id ASC
            """,
            {
                "stype": stype,
                "skode": skode,
                "pkode": pkode,
                "branch_id": branch_id,
            },
        ).fetchall()

        if not bpjs_rows:
            agg_req = require_setting(c, "akun_hutang_bpjs_tk", "Akun Hutang BPJS Ketenagakerjaan")
            _add_alloc(agg_req, "UMUM", line_tk_sen)
            continue

        snap_jref = next((r["journal_ref_kode"] for r in bpjs_rows if r.get("journal_ref_kode")), None)
        credit_coas = _source_credit_coas(stype, skode, snap_jref)

        # Jika jurnal sumber benar-benar membukukan seluruh BPJS TK ke akun agregat tunggal
        if credit_coas and akun_tk_agg and akun_tk_agg in credit_coas and not (credit_coas & distinct_subs):
            _add_alloc(akun_tk_agg, "UMUM", line_tk_sen)
            continue

        jht_sen = sum(int(r["pot_bpjs_tk_jht_sen"] or 0) + int(r["pot_bpjs_tk_jht_er_sen"] or 0) for r in bpjs_rows)
        jp_sen = sum(int(r["pot_bpjs_tk_jp_sen"] or 0) + int(r["pot_bpjs_tk_jp_er_sen"] or 0) for r in bpjs_rows)
        jkk_sen = sum(int(r["pot_bpjs_tk_jkk_er_sen"] or 0) for r in bpjs_rows)
        jkm_sen = sum(int(r["pot_bpjs_tk_jkm_er_sen"] or 0) for r in bpjs_rows)
        sub_total_sen = jht_sen + jp_sen + jkk_sen + jkm_sen

        if sub_total_sen <= 0 or sub_total_sen > line_tk_sen:
            agg_req = require_setting(c, "akun_hutang_bpjs_tk", "Akun Hutang BPJS Ketenagakerjaan")
            _add_alloc(agg_req, "UMUM", line_tk_sen)
            continue

        sub_specs = (
            ("JHT", jht_sen, akun_jht, "akun_hutang_bpjs_tk_jht", "Akun Hutang BPJS TK (JHT)"),
            ("JP", jp_sen, akun_jp, "akun_hutang_bpjs_tk_jp", "Akun Hutang BPJS TK (JP)"),
            ("JKK", jkk_sen, akun_jkk, "akun_hutang_bpjs_tk_jkk", "Akun Hutang BPJS TK (JKK)"),
            ("JKM", jkm_sen, akun_jkm, "akun_hutang_bpjs_tk_jkm", "Akun Hutang BPJS TK (JKM)"),
        )
        for slot_label, amt_sen, sub_coa, setting_key, setting_label in sub_specs:
            if amt_sen <= 0:
                continue
            if sub_coa:
                _add_alloc(sub_coa, slot_label, amt_sen)
            elif stype == "UPAH" and akun_tk_agg and akun_tk_agg in credit_coas:
                _add_alloc(akun_tk_agg, slot_label, amt_sen)
            else:
                require_setting(c, setting_key, setting_label)

        residual_sen = line_tk_sen - sub_total_sen
        if residual_sen > 0:
            agg_req = require_setting(c, "akun_hutang_bpjs_tk", "Akun Hutang BPJS Ketenagakerjaan")
            _add_alloc(agg_req, "UMUM", residual_sen)

    result_lines: list[JournalLine] = []
    slot_rank = {name: idx for idx, name in enumerate(ordered_slots)}
    for coa_kode in sorted(
        coa_slot_totals.keys(),
        key=lambda k: min(slot_rank.get(lbl, 99) for lbl in coa_labels.get(k, ["UMUM"])),
    ):
        amt_sen = coa_slot_totals[coa_kode]
        if amt_sen <= 0:
            continue
        labels = [lbl for lbl in ordered_slots if lbl in coa_labels.get(coa_kode, []) and lbl != "UMUM"]
        suffix = f" ({'/'.join(labels)})" if labels else ""
        result_lines.append(
            JournalLine(
                coa_kode,
                debit=from_sen(amt_sen),
                keterangan=f"Setoran Iuran BPJS Ketenagakerjaan{suffix} {periode}",
            )
        )
    return result_lines


def post_settlement_payment(
    c, kode: str, bank_account_kode: str, sumber_dana_kode: Optional[str],
    username: str, branch_id: int, payment_date: Optional[str] = None,
    ntpn_billing: Optional[str] = None,
) -> dict:
    """
    Eksekusi pelunasan/penyetoran billing NTPN PPh 21 atau iuran BPJS.
    Menghasilkan Jurnal GL zero-sum:
    - Debit: Hutang Pajak / Hutang BPJS (termasuk 4 sub-akun BPJS TK: JHT, JP, JKK, JKM)
    - Kredit: COA Rekening Bank penyetor (bank_accounts.coa_kode).
    """
    now = get_current_time_str()
    tanggal = _validate_iso_date(payment_date or get_current_date_str(), "Tanggal bayar")
    check_period_lock(c, tanggal)

    c.lock_transaction_key(f"tax-settlement-doc:{kode}")

    params: Dict[str, Any] = {"kode": kode}
    branch_clause = ""
    if branch_id and branch_id != 0:
        branch_clause = " AND branch_id = :branch_id"
        params["branch_id"] = branch_id

    h_row = c.execute(
        f"SELECT * FROM tax_settlement_header WHERE kode = :kode AND UPPER(COALESCE(anchor_1, 'PAYROLL')) <> 'COMMERCIAL'{branch_clause}",
        params,
    ).fetchone()
    if not h_row:
        raise HTTPException(404, f"Dokumen settlement pajak '{kode}' tidak ditemukan.")
    header = dict(h_row)
    header["ntpn_billing"] = header.get("link_01") or ""
    if header["status"] != "Draft":
        raise HTTPException(400, f"Dokumen '{kode}' berstatus '{header['status']}' dan tidak dapat diposting.")

    # Validasi Bank Account dengan isolasi cabang
    doc_branch = int(header.get("branch_id") or branch_id or 0)
    bank_acc = validate_bank_account(c, bank_account_kode, branch_id=doc_branch)
    bank_coa = bank_acc["coa_kode"]

    # Hitung total dari lines
    lines = c.execute(
        "SELECT * FROM tax_settlement_lines WHERE header_kode = :kode ORDER BY id ASC",
        {"kode": kode},
    ).fetchall()
    if not lines:
        raise HTTPException(400, f"Dokumen '{kode}' tidak memiliki baris rincian pajak.")

    tot_pph21_sen = sum(l["pot_pph21_sen"] for l in lines)
    tot_bpjs_kes_sen = sum(l["pot_bpjs_kes_sen"] + l["beban_bpjs_kes_er_sen"] for l in lines)
    tot_bpjs_tk_sen = sum(l["pot_bpjs_tk_sen"] + l["beban_bpjs_tk_er_sen"] for l in lines)
    grand_total_sen = tot_pph21_sen + tot_bpjs_kes_sen + tot_bpjs_tk_sen

    if grand_total_sen <= 0:
        raise HTTPException(400, "Total nominal penyetoran pajak/BPJS harus lebih besar dari nol.")

    # Susun Jurnal GL Zero-Sum
    jnl_lines = []
    if tot_pph21_sen > 0:
        akun_pph21 = require_setting(c, "akun_pph21", "Akun Hutang PPh 21")
        jnl_lines.append(JournalLine(akun_pph21, debit=from_sen(tot_pph21_sen), keterangan=f"Setoran PPh 21 {header['periode']}"))

    if tot_bpjs_kes_sen > 0:
        akun_bpjs_kes = require_setting(c, "akun_hutang_bpjs_kes", "Akun Hutang BPJS Kesehatan")
        jnl_lines.append(JournalLine(akun_bpjs_kes, debit=from_sen(tot_bpjs_kes_sen), keterangan=f"Setoran Iuran BPJS Kesehatan {header['periode']}"))

    if tot_bpjs_tk_sen > 0:
        jnl_lines.extend(_resolve_bpjs_tk_settlement_debits(c, lines, header["periode"], branch_id=doc_branch))

    # Sisi Kredit: Rekening Bank Penyetor
    jnl_lines.append(JournalLine(bank_coa, kredit=from_sen(grand_total_sen), keterangan=f"Penyetoran via {bank_acc['bank_nama']} - {bank_acc['no_rekening']}"))

    # Write Journal via Central Engine
    clean_ntpn = (ntpn_billing if ntpn_billing is not None else header.get("link_01") or "").strip() or None
    base_ket = (header.get("keterangan") or f"Penyetoran Pajak & BPJS Periode {header['periode']}").strip()
    if clean_ntpn and f"NTPN: {clean_ntpn}" not in base_ket:
        final_ket = f"{base_ket} | NTPN: {clean_ntpn}" if base_ket else f"NTPN: {clean_ntpn}"
    else:
        final_ket = base_ket
    memo = final_ket
    jnl_payload = JournalPayload(
        modul=SystemModule.TAX,
        tanggal=tanggal,
        no_dokumen=kode,
        keterangan=memo,
        source_type="tax_settlement",
        source_kode=kode,
        lines=jnl_lines,
        created_by=username
    )
    jnl_kode = write_journal(c, jnl_payload)

    # Update Tax Settlement Header (selaraskan tanggal dokumen dengan tanggal posting/bayar)
    c.execute(
        f"""
        UPDATE tax_settlement_header
        SET status = 'Posted',
            tanggal = :tanggal,
            bank_account_kode = :bank_kode,
            sumber_dana_kode = :sumber_kode,
            journal_ref_posting_kode = :jnl_kode,
            keterangan = :keterangan,
            link_01 = :ntpn_billing,
            updated_at = :now,
            updated_by = :username
        WHERE kode = :kode{branch_clause}
        """,
        {
            "tanggal": tanggal,
            "bank_kode": bank_account_kode,
            "sumber_kode": sumber_dana_kode or None,
            "jnl_kode": jnl_kode,
            "keterangan": final_ket,
            "ntpn_billing": clean_ntpn,
            "now": now,
            "username": username,
            **params,
        },
    )

    write_audit(
        c, table="tax_settlement_header", record_id=kode, action="UPDATE",
        old_value=header,
        new_value={
            "status": "Posted",
            "tanggal": tanggal,
            "bank_account_kode": bank_account_kode,
            "journal_ref_posting_kode": jnl_kode,
            "keterangan": final_ket,
            "ntpn_billing": clean_ntpn,
        },
        user=username
    )

    return {
        "ok": True,
        "kode": kode,
        "status": "Posted",
        "tanggal": tanggal,
        "journal_ref_posting_kode": jnl_kode,
        "bank_account_kode": bank_account_kode,
        "ntpn_billing": clean_ntpn or "",
        "grand_total": from_sen(grand_total_sen),
    }


def void_settlement(c, kode: str, reason: str, username: str, branch_id: int) -> dict:
    """Membatalkan (Void) dokumen settlement pajak dan mereversal jurnal bila sudah posted."""
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise HTTPException(400, "Alasan pembatalan (void) wajib diisi.")

    now = get_current_time_str()
    c.lock_transaction_key(f"tax-settlement-doc:{kode}")

    params: Dict[str, Any] = {"kode": kode}
    branch_clause = ""
    if branch_id and branch_id != 0:
        branch_clause = " AND branch_id = :branch_id"
        params["branch_id"] = branch_id

    h_row = c.execute(
        f"SELECT * FROM tax_settlement_header WHERE kode = :kode AND UPPER(COALESCE(anchor_1, 'PAYROLL')) <> 'COMMERCIAL'{branch_clause}",
        params,
    ).fetchone()
    if not h_row:
        raise HTTPException(404, f"Dokumen settlement pajak '{kode}' tidak ditemukan.")
    header = dict(h_row)
    header["ntpn_billing"] = header.get("link_01") or ""
    if header["status"] == "Void":
        raise HTTPException(400, f"Dokumen '{kode}' sudah dibatalkan sebelumnya.")

    # Guard: Period Lock & Jurnal Wajib untuk Posted
    rev_jnl = None
    if header.get("status") == "Posted":
        tgl_check = str(header.get("tanggal") or "")[:10]
        if not tgl_check and header.get("periode"):
            tgl_check = f"{header['periode']}-01"
        if tgl_check:
            check_period_lock(c, tgl_check)

        jnl_ref = (header.get("journal_ref_posting_kode") or "").strip()
        if not jnl_ref:
            raise HTTPException(
                409,
                f"Integritas Ditolak: Dokumen '{kode}' berstatus 'Posted' namun tidak memiliki referensi jurnal GL.",
            )
        rev_jnl = void_journal(
            c,
            no_dokumen=jnl_ref,
            reason=f"Void Tax Settlement {kode}: {clean_reason}",
            void_by=username,
        )

    c.execute(
        f"UPDATE tax_settlement_header SET status = 'Void', updated_at = :now, updated_by = :username WHERE kode = :kode{branch_clause}",
        {"now": now, "username": username, **params},
    )

    write_audit(
        c, table="tax_settlement_header", record_id=kode, action="UPDATE",
        old_value=header,
        new_value={"status": "Void", "reversal_journal": rev_jnl, "reason": clean_reason},
        user=username
    )

    return {"ok": True, "kode": kode, "status": "Void", "reversal_journal": rev_jnl}
