import calendar
import json
import logging
from typing import Any, Dict, List, Optional
from fastapi import HTTPException

from core.audit_service import write_audit
from core.enums import SystemModule
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.money import from_sen
from core.settings import (
    assert_asset_coa,
    assert_expense_coa,
    assert_purchase_tax_liability_coa,
    assert_tax_liability_coa,
    get_entity_legal_type,
    get_setting,
    is_pkp_effective_for_date,
    require_setting,
)
from core.tax_settlement_service import (
    _generate_settlement_kode,
    _validate_iso_date,
    _validate_periode_bounds,
    validate_bank_account,
)
from core.time_helper import get_current_date_str, get_current_time_str
from core.utils import check_period_lock, normalize_limit_offset
from gl_engine.policy import build_report_filter
from gl_engine.reports import compute_canonical_turnover_and_tax_base

_log = logging.getLogger(__name__)

COMMERCIAL_TAX_CATEGORIES = ("PPN", "PPH_AP", "PB1", "UMKM_FINAL")
_PPN_OUTPUT_BASE_MODULS = ("sales", "customer_dp", "customer_dp_apply", "contractor_billing", "contractor_billing_retention")
_PPN_OUTPUT_MODULS = _PPN_OUTPUT_BASE_MODULS + tuple(f"{m}_void" for m in _PPN_OUTPUT_BASE_MODULS)
_PPN_INPUT_MODULS = ("purchase", "purchase_void")
_PPH_AP_MODULS = ("purchase", "purchase_void")
_PB1_MODULS = ("sales", "sales_void")


def _validate_category(category: str) -> str:
    clean = (category or "").strip().upper()
    if clean not in COMMERCIAL_TAX_CATEGORIES:
        raise HTTPException(
            400,
            f"Kategori pajak komersial '{category}' tidak valid. Pilihan sah: {', '.join(COMMERCIAL_TAX_CATEGORIES)}.",
        )
    return clean


def _month_date_bounds(periode: str) -> tuple[str, str, str]:
    start_date, next_month_start = _validate_periode_bounds(periode)
    year_num = int(start_date[:4])
    month_num = int(start_date[5:7])
    last_day = calendar.monthrange(year_num, month_num)[1]
    end_date_inclusive = f"{year_num:04d}-{month_num:02d}-{last_day:02d}"
    return start_date, end_date_inclusive, next_month_start


def _parse_json_dict(raw: Any) -> dict:
    if isinstance(raw, dict):
        return raw
    if not raw or not isinstance(raw, str):
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def _base_modul(modul_sumber: str) -> str:
    m = (modul_sumber or "").strip()
    return m[:-5] if m.endswith("_void") else m


def _base_doc(no_dokumen: str) -> str:
    d = (no_dokumen or "").strip()
    return d[4:] if d.startswith("REV-") else d


def _is_void_ledger_entry(entry: dict) -> bool:
    doc = (entry.get("no_dokumen") or "").strip()
    mod = (entry.get("modul_sumber") or "").strip()
    return doc.startswith("REV-") or mod.endswith("_void")


def _fetch_journal_dates(c, journal_kodes: set[str], branch_id: int) -> dict[str, str]:
    clean_kodes = sorted(k for k in journal_kodes if k)
    if not clean_kodes:
        return {}
    out: dict[str, str] = {}
    chunk_size = 200
    for idx in range(0, len(clean_kodes), chunk_size):
        chunk = clean_kodes[idx : idx + chunk_size]
        ph = ",".join("?" for _ in chunk)
        rows_res = c.execute(
            f"SELECT kode, tanggal FROM journal_header WHERE branch_id = ? AND kode IN ({ph})",
            (branch_id, *chunk),
        ).fetchall()
        for r in rows_res:
            out[r["kode"]] = str(r["tanggal"] or "")[:10]
    return out


def _fetch_doc_dates(c, table: str, doc_kodes: set[str], branch_id: int) -> dict[str, str]:
    clean_kodes = sorted(k for k in doc_kodes if k)
    if not clean_kodes:
        return {}
    out: dict[str, str] = {}
    chunk_size = 200
    for idx in range(0, len(clean_kodes), chunk_size):
        chunk = clean_kodes[idx : idx + chunk_size]
        ph = ",".join("?" for _ in chunk)
        rows_res = c.execute(
            f"SELECT kode, tanggal FROM {table} WHERE branch_id = ? AND kode IN ({ph})",
            (branch_id, *chunk),
        ).fetchall()
        for r in rows_res:
            out[r["kode"]] = str(r["tanggal"] or "")[:10]
    return out


def _resolve_ledger_entries(
    c,
    branch_id: int,
    modul_sumber_in: tuple[str, ...],
    tax_jenis_kode: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> list[dict]:
    """Ambil baris tax_ledger_entries, resolve tanggal akuntansi asli & pasangkan baris void (REV-)."""
    ph = ",".join("?" for _ in modul_sumber_in)
    tax_upper = tax_jenis_kode.upper()
    query = f"""
        SELECT tle.*
        FROM tax_ledger_entries tle
        LEFT JOIN journal_header jh_l1
               ON jh_l1.branch_id = tle.branch_id
              AND jh_l1.kode = TRIM(tle.link_01)
        WHERE tle.branch_id = ?
          AND UPPER(COALESCE(tle.tax_jenis_kode, '')) = ?
          AND tle.modul_sumber IN ({ph})
    """
    params: list[Any] = [branch_id, tax_upper, *modul_sumber_in]
    if start_date and end_date:
        norm_tle = "(CASE WHEN substr(tle.no_dokumen, 1, 4) = 'REV-' THEN substr(tle.no_dokumen, 5) ELSE tle.no_dokumen END)"
        norm_other = "(CASE WHEN substr(tle_o.no_dokumen, 1, 4) = 'REV-' THEN substr(tle_o.no_dokumen, 5) ELSE tle_o.no_dokumen END)"
        query += f"""
          AND (
              jh_l1.kode IS NULL
              OR (substr(jh_l1.tanggal, 1, 10) >= ? AND substr(jh_l1.tanggal, 1, 10) <= ?)
              OR EXISTS (
                  SELECT 1
                  FROM tax_ledger_entries tle_o
                  LEFT JOIN journal_header jh_o
                         ON jh_o.branch_id = tle_o.branch_id
                        AND jh_o.kode = TRIM(tle_o.link_01)
                  WHERE tle_o.branch_id = tle.branch_id
                    AND UPPER(COALESCE(tle_o.tax_jenis_kode, '')) = ?
                    AND tle_o.modul_sumber IN ({ph})
                    AND (jh_o.kode IS NULL OR (substr(jh_o.tanggal, 1, 10) >= ? AND substr(jh_o.tanggal, 1, 10) <= ?))
                    AND {norm_other} = {norm_tle}
              )
          )
        """
        params.extend([start_date, end_date, tax_upper, *modul_sumber_in, start_date, end_date])
    query += " ORDER BY tle.id ASC"
    raw_rows = c.execute(query, tuple(params)).fetchall()
    entries = [dict(r) for r in raw_rows]
    if not entries:
        return []

    jnl_kodes: set[str] = set()
    pi_docs: set[str] = set()
    si_docs: set[str] = set()
    pay_docs: set[str] = set()
    kw_docs: set[str] = set()

    for e in entries:
        meta = _parse_json_dict(e.get("link_02"))
        e["_meta"] = meta
        l1 = (e.get("link_01") or "").strip()
        if l1:
            jnl_kodes.add(l1)
        if meta.get("journal_kode"):
            jnl_kodes.add(str(meta["journal_kode"]).strip())
        doc = _base_doc(e.get("no_dokumen") or "")
        mb = _base_modul(e.get("modul_sumber") or "")
        if doc:
            if mb == "purchase":
                pi_docs.add(doc)
            elif mb == "sales":
                si_docs.add(doc)
            elif mb in ("sales_payment_wht", "customer_dp", "customer_dp_wht"):
                pay_docs.add(doc)
            elif mb in ("contractor_billing", "contractor_billing_retention"):
                kw_docs.add(doc)
            elif mb == "customer_dp_apply":
                if meta.get("invoice_kode"):
                    si_docs.add(str(meta["invoice_kode"]).strip())
                if meta.get("kwitansi_kode"):
                    kw_docs.add(str(meta["kwitansi_kode"]).strip())
                if meta.get("dp_kode"):
                    pay_docs.add(str(meta["dp_kode"]).strip())

    jnl_dates = _fetch_journal_dates(c, jnl_kodes, branch_id)
    pi_dates = _fetch_doc_dates(c, "purchase_invoices", pi_docs, branch_id)
    si_dates = _fetch_doc_dates(c, "sales_invoices", si_docs, branch_id)
    pay_dates = _fetch_doc_dates(c, "payment_in_header", pay_docs, branch_id)
    kw_dates = _fetch_doc_dates(c, "kwitansi", kw_docs, branch_id)

    for e in entries:
        meta = e["_meta"]
        l1 = (e.get("link_01") or "").strip()
        meta_jnl = str(meta.get("journal_kode") or "").strip()
        doc = _base_doc(e.get("no_dokumen") or "")
        mb = _base_modul(e.get("modul_sumber") or "")

        resolved_date = ""
        if l1 and l1 in jnl_dates:
            resolved_date = jnl_dates[l1]
            e["_journal_kode"] = l1
        elif meta_jnl and meta_jnl in jnl_dates:
            resolved_date = jnl_dates[meta_jnl]
            e["_journal_kode"] = meta_jnl
        else:
            e["_journal_kode"] = ""
            if mb == "purchase":
                resolved_date = pi_dates.get(doc, "")
            elif mb == "sales":
                resolved_date = si_dates.get(doc, "")
            elif mb in ("sales_payment_wht", "customer_dp", "customer_dp_wht"):
                resolved_date = pay_dates.get(doc, "")
            elif mb in ("contractor_billing", "contractor_billing_retention"):
                resolved_date = kw_dates.get(doc, "")
            elif mb == "customer_dp_apply":
                resolved_date = (
                    si_dates.get(str(meta.get("invoice_kode") or "").strip(), "")
                    or kw_dates.get(str(meta.get("kwitansi_kode") or "").strip(), "")
                    or pay_dates.get(str(meta.get("dp_kode") or "").strip(), "")
                )

        e["_tanggal"] = resolved_date
        e["_orig_doc"] = doc
        e["_base_modul"] = mb

    # Pairing non-void vs void entries di Python (termasuk void lintas bulan)
    non_voids = [e for e in entries if not _is_void_ledger_entry(e)]
    voids = [e for e in entries if _is_void_ledger_entry(e)]

    by_id = {int(e["id"]): e for e in non_voids}
    non_void_by_key: dict[tuple[str, str], list[dict]] = {}
    for oe in non_voids:
        non_void_by_key.setdefault((oe["_orig_doc"], oe["_base_modul"]), []).append(oe)

    cancelled_orig_ids: set[int] = set()
    matched_void_ids: set[int] = set()

    for ve in voids:
        meta = ve["_meta"]
        orig_id = meta.get("original_tax_entry_id")
        if orig_id is not None:
            try:
                oid = int(orig_id)
            except (TypeError, ValueError):
                oid = None
            if oid and oid in by_id and oid not in cancelled_orig_ids:
                orig_e = by_id[oid]
                if int(orig_e["tax_nominal_sen"]) + int(ve["tax_nominal_sen"]) == 0:
                    cancelled_orig_ids.add(oid)
                    matched_void_ids.add(int(ve["id"]))
                    continue

        # Fallback legacy tanpa original_tax_entry_id (indeks O(1) lookup by doc + modul)
        v_doc = ve["_orig_doc"]
        v_mb = ve["_base_modul"]
        v_nom = int(ve["tax_nominal_sen"])
        for oe in non_void_by_key.get((v_doc, v_mb), ()):
            oid = int(oe["id"])
            if oid in cancelled_orig_ids:
                continue
            if int(oe["tax_nominal_sen"]) + v_nom == 0:
                cancelled_orig_ids.add(oid)
                matched_void_ids.add(int(ve["id"]))
                break

    active_entries = [e for e in non_voids if int(e["id"]) not in cancelled_orig_ids]
    for ve in voids:
        if int(ve["id"]) not in matched_void_ids:
            active_entries.append(ve)

    # Untuk baris yang tanggalnya belum teresolusi (edge case), fallback ke created_at tanggal saja
    for e in active_entries:
        if not e["_tanggal"]:
            e["_tanggal"] = str(e.get("created_at") or "")[:10]

    return active_entries


def _active_commercial_settlement_headers(c, branch_id: int, category: Optional[str] = None) -> list[dict]:
    sql = """
        SELECT kode, periode, anchor_2 AS category, status, tanggal
        FROM tax_settlement_header
        WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
          AND branch_id = ?
          AND UPPER(status) IN ('DRAFT', 'POSTED')
    """
    params: list[Any] = [branch_id]
    if category:
        sql += " AND UPPER(COALESCE(anchor_2, '')) = ?"
        params.append(category.upper())
    return [dict(r) for r in c.execute(sql, tuple(params)).fetchall()]


def _settled_commercial_line_keys(c, branch_id: int) -> dict[tuple[str, str], dict]:
    rows_res = c.execute(
        """
        SELECT tsl.source_type, tsl.source_kode, tsl.anchor_2 AS coa_kode,
               tsh.kode AS header_kode, tsh.status, tsh.anchor_2 AS category
        FROM tax_settlement_lines tsl
        JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
        WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
          AND tsh.branch_id = ?
          AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
        """,
        (branch_id,),
    ).fetchall()
    settled: dict[tuple[str, str], dict] = {}
    for r in rows_res:
        d = dict(r)
        settled[(str(d["source_kode"] or ""), str(d["coa_kode"] or ""))] = d
    return settled


def _resolve_subledger_coa_for_entries(
    c,
    entries: list[dict],
    *,
    category: str,
    branch_id: int,
) -> list[dict]:
    """Resolve coa_kode dan tax_rate_kode per baris PPH_AP / PB1 secara zero-silent-fallback."""
    is_pph_ap = category == "PPH_AP"
    table_lines = "purchase_invoice_lines" if is_pph_ap else "sales_invoice_lines"
    table_taxes = "purchase_invoice_line_taxes" if is_pph_ap else "sales_invoice_line_taxes"
    target_jenis = "PPH" if is_pph_ap else "PB1"

    doc_line_pool: dict[str, list[dict]] = {}
    journal_credit_coas: dict[str, set[str]] = {}

    for e in entries:
        meta = e.get("_meta") or {}
        coa_kode = str(meta.get("coa_kode") or "").strip()
        rate_kode = str(meta.get("tax_rate_kode") or "").strip()
        jnl_kode = (e.get("_journal_kode") or "").strip()

        if jnl_kode and jnl_kode not in journal_credit_coas:
            j_rows = c.execute(
                "SELECT DISTINCT jl.coa_kode FROM journal_lines jl "
                "JOIN journal_header jh ON jh.kode = jl.header_kode "
                "WHERE jl.header_kode = ? AND jh.is_void = 0 AND jl.kredit > 0",
                (jnl_kode,),
            ).fetchall()
            journal_credit_coas[jnl_kode] = {r["coa_kode"] for r in j_rows if r["coa_kode"]}

        if not coa_kode:
            doc = e["_orig_doc"]
            if doc not in doc_line_pool:
                sql_rows = c.execute(
                    f"""
                    SELECT (l.nominal - COALESCE(l.nominal_diskon, 0)) AS dpp_sen,
                           lt.tax_nominal AS tax_sen,
                           tr.kode AS tax_rate_kode,
                           tr.nama AS tax_rate_nama,
                           tr.tarif_bp,
                           COALESCE(NULLIF(tr.coa_kode, ''), NULLIF(tj.default_coa_kode, ''), '') AS resolved_coa
                    FROM {table_lines} l
                    JOIN {table_taxes} lt ON lt.invoice_kode = l.header_kode AND lt.line_id = l.id
                    JOIN tax_rates tr ON tr.kode = lt.tax_rate_kode
                    LEFT JOIN tax_jenis tj ON tj.kode = tr.jenis
                    WHERE l.header_kode = ? AND l.branch_id = ? AND UPPER(tr.jenis) = ?
                    ORDER BY l.id ASC, lt.tax_rate_kode ASC
                    """,
                    (doc, branch_id, target_jenis),
                ).fetchall()
                doc_line_pool[doc] = [{**dict(r), "_used": False} for r in sql_rows]

            candidates = doc_line_pool[doc]
            matched = None
            for cand in candidates:
                if cand["_used"]:
                    continue
                if (
                    int(cand["tax_sen"] or 0) == int(e["tax_nominal_sen"])
                    and int(cand["dpp_sen"] or 0) == int(e["dpp_sen"])
                    and int(cand["tarif_bp"] or 0) == int(e["tarif_bps"])
                ):
                    matched = cand
                    break
            if not matched:
                for cand in candidates:
                    if not cand["_used"] and int(cand["tarif_bp"] or 0) == int(e["tarif_bps"]):
                        matched = cand
                        break
            if not matched:
                for cand in candidates:
                    if not cand["_used"]:
                        matched = cand
                        break
            if matched:
                matched["_used"] = True
                coa_kode = str(matched.get("resolved_coa") or "").strip()
                rate_kode = rate_kode or str(matched.get("tax_rate_kode") or "").strip()

        if not coa_kode:
            raise HTTPException(
                400,
                f"Dokumen '{e['_orig_doc']}' ({rate_kode or target_jenis}) belum memiliki pemetaan COA utang pajak. "
                f"Lengkapi COA pada Master Tarif/Jenis Pajak terlebih dahulu (zero silent fallback).",
            )

        # Verifikasi bila jurnal faktur mencatat kredit ke COA spesifik
        posted_coas = journal_credit_coas.get(jnl_kode, set())
        if posted_coas and coa_kode not in posted_coas:
            # Cek apakah hanya ada 1 COA kredit pajak di antara kandidat tax_rates pada dokumen ini
            doc_coas = {str(c_item.get("resolved_coa") or "").strip() for c_item in doc_line_pool.get(e["_orig_doc"], [])}
            overlap = posted_coas & doc_coas
            if len(overlap) == 1:
                coa_kode = next(iter(overlap))

        if is_pph_ap:
            assert_purchase_tax_liability_coa(
                c, coa_kode, f"Akun Utang Pemotongan Pajak ({rate_kode or e['_orig_doc']})"
            )
        else:
            assert_tax_liability_coa(
                c,
                coa_kode,
                label=f"Akun Utang Pajak Daerah PB1 ({rate_kode or e['_orig_doc']})",
                account_role_desc="utang pajak daerah (PB1)",
            )

        e["_coa_kode"] = coa_kode
        e["_rate_kode"] = rate_kode or target_jenis

    return entries


def _fetch_partner_names(c, table: str, kodes: set[str]) -> dict[str, str]:
    clean = sorted(k for k in kodes if k)
    if not clean:
        return {}
    out: dict[str, str] = {}
    ph = ",".join("?" for _ in clean)
    for r in c.execute(f"SELECT kode, nama FROM {table} WHERE kode IN ({ph})", tuple(clean)).fetchall():
        out[r["kode"]] = r["nama"]
    return out


def _fetch_coa_names(c, kodes: set[str]) -> dict[str, str]:
    clean = sorted(k for k in kodes if k)
    if not clean:
        return {}
    out: dict[str, str] = {}
    ph = ",".join("?" for _ in clean)
    for r in c.execute(f"SELECT kode, nama FROM coa WHERE kode IN ({ph})", tuple(clean)).fetchall():
        out[r["kode"]] = r["nama"]
    return out


def _umkm_customer_withholding_sen(
    c,
    *,
    akun_beban_umkm: str,
    start_date: str,
    end_date: str,
    branch_id: int,
    journal_kode: Optional[str] = None,
) -> int:
    """Hitung potongan PPh Final UMKM oleh pelanggan pada akun beban, kecualikan setoran sendiri."""
    if not akun_beban_umkm:
        return 0
    jh_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    jnl_clause = ""
    extra_params: tuple[Any, ...] = (branch_id, akun_beban_umkm)
    clean_jnl = (journal_kode or "").strip()
    if clean_jnl:
        jnl_clause = " AND jh.kode = ?"
        extra_params = extra_params + (clean_jnl,)
    row_res = c.execute(
        f"""
        SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS net_dr_sen
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        WHERE {jh_filter.sql}
          AND jl.branch_id = ?
          AND jl.coa_kode = ?
          AND COALESCE(jh.source_type, '') <> 'commercial_tax_settlement'
          AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
          {jnl_clause}
        """,
        jh_filter.params + extra_params,
    ).fetchone()
    val = int(row_res["net_dr_sen"] or 0) if row_res else 0
    return max(0, val)


def is_sales_payment_wht_umkm(
    c,
    *,
    pay_kode: str,
    journal_kode: Optional[str],
    tanggal: str,
    branch_id: int,
) -> bool:
    """Tentukan apakah pelunasan piutang memiliki entri aktif `sales_payment_wht` yang memengaruhi setoran UMKM_FINAL."""
    clean_pay = (pay_kode or "").strip()
    if not clean_pay:
        return False

    wht_rows = c.execute(
        """
        SELECT id, tax_nominal_sen
        FROM tax_ledger_entries
        WHERE link_01 = ?
          AND branch_id = ?
          AND modul_sumber = 'sales_payment_wht'
          AND tax_nominal_sen > 0
        """,
        (clean_pay, branch_id),
    ).fetchall()
    if not wht_rows:
        return False

    rev_rows = c.execute(
        """
        SELECT link_02
        FROM tax_ledger_entries
        WHERE branch_id = ?
          AND modul_sumber = 'sales_payment_wht_void'
        """,
        (branch_id,),
    ).fetchall()
    reversed_ids: set[int] = set()
    for rr in rev_rows:
        meta = _parse_json_dict(rr["link_02"])
        oid = meta.get("original_tax_entry_id")
        if oid is not None:
            try:
                reversed_ids.add(int(oid))
            except (TypeError, ValueError):
                pass

    active_wht_rows = [r for r in wht_rows if int(r["id"]) not in reversed_ids]
    if not active_wht_rows:
        return False

    akun_beban_umkm = get_setting(c, "akun_beban_pph_final_umkm", "").strip()
    if not akun_beban_umkm:
        return False

    clean_jnl = (journal_kode or "").strip()
    if not clean_jnl:
        return False

    periode = str(tanggal or "")[:7]
    if len(periode) != 7 or periode[4] != "-":
        return False
    start_date, end_date, _ = _month_date_bounds(periode)
    return (
        _umkm_customer_withholding_sen(
            c,
            akun_beban_umkm=akun_beban_umkm,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
            journal_kode=clean_jnl,
        )
        > 0
    )


def get_commercial_settlement_preview(c, periode: str, category: str, branch_id: int) -> dict:
    """Hitung pratinjau kewajiban setor pajak komersial (PPN / PPH_AP / PB1 / UMKM_FINAL) masa pajak YYYY-MM."""
    clean_periode = (periode or "").strip()
    cat = _validate_category(category)
    start_date, end_date, _ = _month_date_bounds(clean_periode)

    if cat == "PPN":
        existing_headers = _active_commercial_settlement_headers(c, branch_id, category="PPN")
        existing_for_period = next((h for h in existing_headers if h["periode"] == clean_periode), None)

        out_entries = _resolve_ledger_entries(
            c, branch_id, _PPN_OUTPUT_MODULS, "PPN", start_date=start_date, end_date=end_date
        )
        in_entries = _resolve_ledger_entries(
            c, branch_id, _PPN_INPUT_MODULS, "PPN", start_date=start_date, end_date=end_date
        )

        out_period = [e for e in out_entries if start_date <= e["_tanggal"] <= end_date]
        in_period = [e for e in in_entries if start_date <= e["_tanggal"] <= end_date]

        pk_sen = sum(int(e["tax_nominal_sen"] or 0) for e in out_period)
        pm_sen = sum(int(e["tax_nominal_sen"] or 0) for e in in_period)
        kurang_bayar_sen = pk_sen - pm_sen

        is_pkp_period = (
            is_pkp_effective_for_date(c, end_date)
            or is_pkp_effective_for_date(c, start_date)
            or bool(out_period)
        )

        block_reason = None
        if not is_pkp_period:
            status_ppn = "NON_PKP"
            can_settle = False
            block_reason = f"Perusahaan berstatus Non-PKP pada masa {clean_periode}. Tidak ada kewajiban setor PPN."
        elif existing_for_period:
            status_ppn = "SUDAH_DISETOR"
            can_settle = False
            block_reason = (
                f"Masa {clean_periode} sudah memiliki setoran PPN aktif '{existing_for_period['kode']}' "
                f"({existing_for_period['status']})."
            )
        elif kurang_bayar_sen < 0:
            status_ppn = "LEBIH_BAYAR"
            can_settle = False
            block_reason = (
                "PPN Masukan melebihi PPN Keluaran (Lebih Bayar). Tidak ada setoran kas negara; "
                "kompensasi Lebih Bayar lintas masa dijadwalkan pada peningkatan skema DBV-88."
            )
        elif kurang_bayar_sen == 0:
            status_ppn = "NIHIL"
            can_settle = False
            block_reason = f"Kewajiban PPN masa {clean_periode} nihil (Rp 0)."
        else:
            status_ppn = "KURANG_BAYAR"
            can_settle = True

        akun_pk = get_setting(c, "akun_ppn_keluaran", "").strip()
        akun_pm = get_setting(c, "akun_ppn_masukan", "").strip()
        coa_names = _fetch_coa_names(c, {akun_pk, akun_pm})

        # Ringkasan dokumen pendukung untuk lock anti-void hulu & detail rincian
        doc_groups: dict[tuple[str, str], dict] = {}
        for direction_tag, coa_k, group_entries in (
            ("PPN_OUT", akun_pk, out_period),
            ("PPN_IN", akun_pm, in_period),
        ):
            for e in group_entries:
                doc = e["_orig_doc"]
                k = (direction_tag, doc)
                g = doc_groups.setdefault(
                    k,
                    {
                        "source_type": "TAX_LEDGER",
                        "source_kode": doc,
                        "partner_kode": e.get("partner_kode") or "NEGARA",
                        "kat_emp": direction_tag,
                        "tax_rate_kode": "PPN",
                        "coa_kode": coa_k,
                        "coa_nama": coa_names.get(coa_k, ""),
                        "journal_kode_sumber": e.get("_journal_kode") or "",
                        "tanggal": e["_tanggal"],
                        "dpp_sen": 0,
                        "tax_nominal_sen": 0,
                        "tle_ids": [],
                        "modul_sumber": e.get("modul_sumber") or "",
                    },
                )
                g["dpp_sen"] += int(e.get("dpp_sen") or 0)
                g["tax_nominal_sen"] += int(e.get("tax_nominal_sen") or 0)
                g["tle_ids"].append(int(e["id"]))

        lines = list(doc_groups.values())
        for l in lines:
            l["dpp"] = from_sen(l["dpp_sen"])
            l["tax_nominal"] = from_sen(l["tax_nominal_sen"])

        return {
            "periode": clean_periode,
            "category": "PPN",
            "status_ppn": status_ppn,
            "is_pkp": is_pkp_period,
            "can_settle": can_settle,
            "block_reason": block_reason,
            "lines": lines,
            "metrics": {
                "total_lines": len(lines),
                "ppn_keluaran_sen": pk_sen,
                "ppn_keluaran": from_sen(pk_sen),
                "ppn_masukan_sen": pm_sen,
                "ppn_masukan": from_sen(pm_sen),
                "kurang_bayar_sen": max(0, kurang_bayar_sen),
                "kurang_bayar": from_sen(max(0, kurang_bayar_sen)),
                "grand_total_sen": max(0, kurang_bayar_sen),
                "grand_total": from_sen(max(0, kurang_bayar_sen)),
                "akun_ppn_keluaran": akun_pk,
                "akun_ppn_masukan": akun_pm,
            },
        }

    if cat in ("PPH_AP", "PB1"):
        moduls = _PPH_AP_MODULS if cat == "PPH_AP" else _PB1_MODULS
        tax_jenis = "PPH" if cat == "PPH_AP" else "PB1"
        raw_entries = _resolve_ledger_entries(
            c, branch_id, moduls, tax_jenis, start_date=start_date, end_date=end_date
        )
        period_entries = [e for e in raw_entries if start_date <= e["_tanggal"] <= end_date]
        resolved_entries = _resolve_subledger_coa_for_entries(c, period_entries, category=cat, branch_id=branch_id)
        settled_map = _settled_commercial_line_keys(c, branch_id)

        grouped: dict[tuple[str, str], dict] = {}
        partner_kodes: set[str] = set()
        coa_kodes: set[str] = set()

        for e in resolved_entries:
            doc = e["_orig_doc"]
            coa_k = e["_coa_kode"]
            if (doc, coa_k) in settled_map:
                continue
            partner_k = (e.get("partner_kode") or "").strip() or "NEGARA"
            partner_kodes.add(partner_k)
            coa_kodes.add(coa_k)
            g = grouped.setdefault(
                (doc, coa_k),
                {
                    "source_type": "TAX_LEDGER",
                    "source_kode": doc,
                    "partner_kode": partner_k,
                    "kat_emp": cat,
                    "tax_rate_kode": e["_rate_kode"],
                    "coa_kode": coa_k,
                    "journal_kode_sumber": e.get("_journal_kode") or "",
                    "tanggal": e["_tanggal"],
                    "dpp_sen": 0,
                    "tax_nominal_sen": 0,
                    "tle_ids": [],
                    "modul_sumber": e.get("modul_sumber") or "",
                },
            )
            g["dpp_sen"] += int(e.get("dpp_sen") or 0)
            g["tax_nominal_sen"] += int(e.get("tax_nominal_sen") or 0)
            g["tle_ids"].append(int(e["id"]))

        partner_names = _fetch_partner_names(
            c, "vendors" if cat == "PPH_AP" else "customers", partner_kodes
        )
        coa_names = _fetch_coa_names(c, coa_kodes)

        lines: list[dict] = []
        coa_totals: dict[str, int] = {}
        for (_, coa_k), g in sorted(grouped.items(), key=lambda item: (item[1]["tanggal"], item[0][0], item[0][1])):
            if int(g["tax_nominal_sen"]) <= 0:
                continue
            g["partner_nama"] = partner_names.get(g["partner_kode"], g["partner_kode"])
            g["coa_nama"] = coa_names.get(coa_k, "")
            g["dpp"] = from_sen(g["dpp_sen"])
            g["tax_nominal"] = from_sen(g["tax_nominal_sen"])
            lines.append(g)
            coa_totals[coa_k] = coa_totals.get(coa_k, 0) + int(g["tax_nominal_sen"])

        grand_tot_sen = sum(int(l["tax_nominal_sen"]) for l in lines)
        total_dpp_sen = sum(int(l["dpp_sen"]) for l in lines)
        by_coa = [
            {
                "coa_kode": ck,
                "coa_nama": coa_names.get(ck, ""),
                "total_sen": amt,
                "total": from_sen(amt),
            }
            for ck, amt in sorted(coa_totals.items())
        ]
        return {
            "periode": clean_periode,
            "category": cat,
            "can_settle": grand_tot_sen > 0,
            "block_reason": None if grand_tot_sen > 0 else f"Tidak ada kewajiban setor {cat} yang belum disetor pada masa {clean_periode}.",
            "lines": lines,
            "by_coa": by_coa,
            "metrics": {
                "total_lines": len(lines),
                "total_dpp_sen": total_dpp_sen,
                "total_dpp": from_sen(total_dpp_sen),
                "grand_total_sen": grand_tot_sen,
                "grand_total": from_sen(grand_tot_sen),
            },
        }

    # UMKM_FINAL
    tax_regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
    entity_legal_type = get_entity_legal_type(c)
    existing_headers = _active_commercial_settlement_headers(c, branch_id, category="UMKM_FINAL")
    existing_for_period = next((h for h in existing_headers if h["periode"] == clean_periode), None)

    if tax_regime != "UMKM_FINAL":
        return {
            "periode": clean_periode,
            "category": "UMKM_FINAL",
            "tax_regime": tax_regime,
            "can_settle": False,
            "block_reason": f"Perusahaan sedang menggunakan rezim '{tax_regime}', bukan 'UMKM_FINAL'.",
            "lines": [],
            "metrics": {
                "total_lines": 0,
                "omzet_komersial_sen": 0,
                "omzet_komersial": from_sen(0),
                "omzet_bebas_fasilitas_sen": 0,
                "omzet_bebas_fasilitas": from_sen(0),
                "omzet_kena_pajak_sen": 0,
                "omzet_kena_pajak": from_sen(0),
                "pph_final_terutang_sen": 0,
                "pph_final_terutang": from_sen(0),
                "sudah_dipotong_pelanggan_sen": 0,
                "sudah_dipotong_pelanggan": from_sen(0),
                "grand_total_sen": 0,
                "grand_total": from_sen(0),
            },
        }

    canon = compute_canonical_turnover_and_tax_base(
        c,
        start_date=start_date,
        end_date=end_date,
        branch_id=branch_id,
        tax_regime=tax_regime,
        entity_legal_type=entity_legal_type,
    )
    m_legal = canon["metode_default_legal"]
    omzet_netto_sen = int(m_legal["omzet_komersial_sen"] or 0)
    bebas_sen = int(m_legal["omzet_bebas_fasilitas_sen"] or 0)
    kena_pajak_sen = int(m_legal["omzet_kena_pajak_sen"] or 0)
    terutang_sen = int(m_legal["pph_final_umkm_terutang_sen"] or 0)

    akun_beban_umkm = get_setting(c, "akun_beban_pph_final_umkm", "").strip()
    dipotong_pelanggan_sen = _umkm_customer_withholding_sen(
        c,
        akun_beban_umkm=akun_beban_umkm,
        start_date=start_date,
        end_date=end_date,
        branch_id=branch_id,
    )
    sisa_setor_sen = max(0, terutang_sen - dipotong_pelanggan_sen)

    block_reason = None
    can_settle = True
    if existing_for_period:
        can_settle = False
        block_reason = (
            f"Masa {clean_periode} sudah memiliki setoran PPh Final UMKM aktif '{existing_for_period['kode']}' "
            f"({existing_for_period['status']})."
        )
    elif sisa_setor_sen <= 0:
        can_settle = False
        block_reason = (
            f"Tidak ada sisa PPh Final UMKM yang harus disetor sendiri pada masa {clean_periode} "
            f"(termasuk pembebasan fasilitas / porsi telah dipotong pemotong pajak)."
        )

    coa_names = _fetch_coa_names(c, {akun_beban_umkm})
    lines = []
    if sisa_setor_sen > 0:
        lines.append(
            {
                "source_type": "UMKM_FINAL",
                "source_kode": f"{clean_periode}:UMKM_FINAL",
                "partner_kode": "NEGARA",
                "partner_nama": "Kas Negara (PPh Final UMKM 0,5%)",
                "kat_emp": "UMKM_FINAL",
                "tax_rate_kode": "PPH_FINAL_UMKM",
                "coa_kode": akun_beban_umkm,
                "coa_nama": coa_names.get(akun_beban_umkm, ""),
                "journal_kode_sumber": "",
                "tanggal": end_date,
                "dpp_sen": kena_pajak_sen,
                "dpp": from_sen(kena_pajak_sen),
                "tax_nominal_sen": sisa_setor_sen,
                "tax_nominal": from_sen(sisa_setor_sen),
                "tle_ids": [],
                "modul_sumber": "umkm_turnover",
            }
        )

    return {
        "periode": clean_periode,
        "category": "UMKM_FINAL",
        "tax_regime": tax_regime,
        "entity_legal_type": entity_legal_type,
        "can_settle": can_settle,
        "block_reason": block_reason,
        "lines": lines,
        "metrics": {
            "total_lines": len(lines),
            "omzet_komersial_sen": omzet_netto_sen,
            "omzet_komersial": from_sen(omzet_netto_sen),
            "omzet_bebas_fasilitas_sen": bebas_sen,
            "omzet_bebas_fasilitas": from_sen(bebas_sen),
            "omzet_kena_pajak_sen": kena_pajak_sen,
            "omzet_kena_pajak": from_sen(kena_pajak_sen),
            "pph_final_terutang_sen": terutang_sen,
            "pph_final_terutang": from_sen(terutang_sen),
            "sudah_dipotong_pelanggan_sen": dipotong_pelanggan_sen,
            "sudah_dipotong_pelanggan": from_sen(dipotong_pelanggan_sen),
            "grand_total_sen": sisa_setor_sen,
            "grand_total": from_sen(sisa_setor_sen),
            "akun_beban_pph_final_umkm": akun_beban_umkm,
        },
    }


def list_commercial_settlements(
    c,
    periode: Optional[str] = None,
    category: Optional[str] = None,
    branch_id: Optional[int] = None,
    limit: int = 500,
    offset: int = 0,
) -> list:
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
            tsh.anchor_1,
            tsh.anchor_2 AS category,
            tsh.link_01 AS ntpn_billing,
            tsh.link_02,
            tsh.branch_id,
            tsh.created_at,
            tsh.created_by,
            tsh.updated_at,
            tsh.updated_by,
            ba.bank_nama,
            ba.no_rekening,
            ba.nama_rekening
        FROM tax_settlement_header tsh
        LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
        WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
    """
    params: Dict[str, Any] = {}
    if periode:
        _validate_periode_bounds(periode)
        query += " AND tsh.periode = :periode"
        params["periode"] = periode.strip()
    if category:
        cat = _validate_category(category)
        query += " AND UPPER(COALESCE(tsh.anchor_2, '')) = :category"
        params["category"] = cat
    if branch_id and branch_id != 0:
        query += " AND tsh.branch_id = :branch_id"
        params["branch_id"] = branch_id

    query += " ORDER BY tsh.tanggal DESC, tsh.kode DESC LIMIT :limit OFFSET :offset"
    params["limit"] = limit
    params["offset"] = offset
    raw = c.execute(query, params).fetchall()
    results = []
    for r in raw:
        d = dict(r)
        meta = _parse_json_dict(d.get("link_02"))
        grand_sen = int(meta.get("grand_total_sen") or 0)
        d["ntpn_billing"] = d.get("ntpn_billing") or ""
        d["category"] = (d.get("category") or meta.get("category") or "").upper()
        d["grand_total_sen"] = grand_sen
        d["grand_total"] = from_sen(grand_sen)
        d["line_count"] = int(meta.get("line_count") or 0)
        d["summary_meta"] = meta
        results.append(d)
    return results


def get_commercial_settlement(c, kode: str, branch_id: Optional[int] = None) -> dict:
    params: Dict[str, Any] = {"kode": kode}
    branch_clause = ""
    if branch_id and branch_id != 0:
        branch_clause = " AND tsh.branch_id = :branch_id"
        params["branch_id"] = branch_id

    h_row = c.execute(
        f"""
        SELECT tsh.*, ba.bank_nama, ba.no_rekening, ba.nama_rekening
        FROM tax_settlement_header tsh
        LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
        WHERE tsh.kode = :kode
          AND UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'{branch_clause}
        """,
        params,
    ).fetchone()
    if not h_row:
        raise HTTPException(404, f"Dokumen setoran pajak komersial '{kode}' tidak ditemukan.")

    header = dict(h_row)
    meta = _parse_json_dict(header.get("link_02"))
    header["category"] = (header.get("anchor_2") or meta.get("category") or "").upper()
    header["ntpn_billing"] = header.get("link_01") or ""
    header["summary_meta"] = meta

    lines_raw = c.execute(
        "SELECT * FROM tax_settlement_lines WHERE header_kode = :kode ORDER BY id ASC",
        {"kode": kode},
    ).fetchall()

    coa_kodes: set[str] = set()
    vendor_kodes: set[str] = set()
    cust_kodes: set[str] = set()
    for l in lines_raw:
        if l["anchor_2"]:
            coa_kodes.add(l["anchor_2"])
        if header["category"] == "PPH_AP" and l["person_kode"]:
            vendor_kodes.add(l["person_kode"])
        elif header["category"] in ("PB1", "PPN") and l["person_kode"]:
            cust_kodes.add(l["person_kode"])

    coa_names = _fetch_coa_names(c, coa_kodes)
    vendor_names = _fetch_partner_names(c, "vendors", vendor_kodes)
    cust_names = _fetch_partner_names(c, "customers", cust_kodes)

    lines = []
    for l in lines_raw:
        ld = dict(l)
        l_meta = _parse_json_dict(ld.get("link_02"))
        dpp_sen = int(l_meta.get("dpp_sen") or 0)
        tax_sen = int(l_meta.get("tax_nominal_sen") or 0)
        p_kode = ld.get("person_kode") or ""
        p_nama = vendor_names.get(p_kode) or cust_names.get(p_kode) or l_meta.get("partner_nama") or p_kode
        ld["tax_rate_kode"] = ld.get("anchor_1") or ""
        ld["coa_kode"] = ld.get("anchor_2") or ""
        ld["coa_nama"] = coa_names.get(ld["coa_kode"], "")
        ld["partner_kode"] = p_kode
        ld["partner_nama"] = p_nama
        ld["dpp_sen"] = dpp_sen
        ld["dpp"] = from_sen(dpp_sen)
        ld["tax_nominal_sen"] = tax_sen
        ld["tax_nominal"] = from_sen(tax_sen)
        ld["tle_ids"] = l_meta.get("tle_ids") or []
        ld["modul_sumber"] = l_meta.get("modul_sumber") or ""
        lines.append(ld)

    grand_sen = int(meta.get("grand_total_sen") or sum(int(x["tax_nominal_sen"]) for x in lines))
    header["lines"] = lines
    header["metrics"] = {
        "total_lines": len(lines),
        "grand_total_sen": grand_sen,
        "grand_total": from_sen(grand_sen),
        **meta,
    }
    return header


def create_commercial_settlement(c, payload, username: str, branch_id: int) -> dict:
    """Membuat dokumen setoran pajak komersial (Draft atau Langsung Post)."""
    now = get_current_time_str()
    tanggal = _validate_iso_date(payload.tanggal or get_current_date_str(), "Tanggal dokumen")
    periode = (payload.periode or "").strip()
    _validate_periode_bounds(periode)
    cat = _validate_category(payload.category)
    if payload.is_direct_post:
        check_period_lock(c, tanggal)

    c.lock_transaction_key(f"tax-settlement-comm:{branch_id}:{cat}:{periode}")

    if payload.is_direct_post:
        if not payload.bank_account_kode:
            raise HTTPException(400, "Penyetoran langsung memerlukan pilihan Rekening Bank penyetor.")
        validate_bank_account(c, payload.bank_account_kode, branch_id=branch_id)
    elif payload.bank_account_kode:
        validate_bank_account(c, payload.bank_account_kode, branch_id=branch_id)

    if cat in ("PPN", "UMKM_FINAL"):
        existing_headers = _active_commercial_settlement_headers(c, branch_id, category=cat)
        existing_for_period = next((h for h in existing_headers if h["periode"] == periode), None)
        if existing_for_period:
            raise HTTPException(
                409,
                f"Masa {periode} sudah memiliki setoran {cat} aktif '{existing_for_period['kode']}' ({existing_for_period['status']}).",
            )

    preview = get_commercial_settlement_preview(c, periode, cat, branch_id)
    if not preview.get("can_settle"):
        raise HTTPException(400, preview.get("block_reason") or f"Tidak ada kewajiban setor {cat} untuk periode {periode}.")

    candidate_lines = preview["lines"]
    if cat in ("PPH_AP", "PB1"):
        cand_map = {(item["source_kode"], item["coa_kode"]): item for item in candidate_lines}
        raw_selected = getattr(payload, "selected_keys", None) or []
        if not raw_selected:
            selected_lines = candidate_lines
        else:
            seen: set[tuple[str, str]] = set()
            selected_lines = []
            settled_map = _settled_commercial_line_keys(c, branch_id)
            for sel in raw_selected:
                sel_d = sel if isinstance(sel, dict) else sel.model_dump()
                s_kode = (sel_d.get("source_kode") or "").strip()
                c_kode = (sel_d.get("coa_kode") or "").strip()
                key = (s_kode, c_kode)
                if not s_kode or not c_kode:
                    raise HTTPException(400, "selected_keys wajib menyertakan source_kode dan coa_kode.")
                if key in seen:
                    raise HTTPException(400, f"Duplikasi pilihan baris setoran: '{s_kode}' ({c_kode}).")
                seen.add(key)
                if key in settled_map:
                    raise HTTPException(
                        409,
                        f"Dokumen '{s_kode}' ({c_kode}) sudah terdaftar pada setoran '{settled_map[key]['header_kode']}' ({settled_map[key]['status']}).",
                    )
                auth_line = cand_map.get(key)
                if not auth_line:
                    raise HTTPException(
                        400,
                        f"Kandidat setoran '{s_kode}' ({c_kode}) tidak valid untuk kategori {cat} periode {periode}.",
                    )
                selected_lines.append(auth_line)
    else:
        selected_lines = candidate_lines

    if not selected_lines:
        raise HTTPException(400, f"Minimal 1 baris rincian setoran {cat} wajib dipilih.")

    # Hitung summary moneter header secara otoritatif
    if cat == "PPN":
        require_setting(c, "akun_ppn_keluaran", "Akun PPN Keluaran")
        if int(preview["metrics"]["ppn_masukan_sen"]) > 0:
            akun_pm_chk = require_setting(c, "akun_ppn_masukan", "Akun PPN Masukan")
            assert_asset_coa(c, akun_pm_chk, "Akun PPN Masukan")
        grand_total_sen = int(preview["metrics"]["kurang_bayar_sen"])
        summary_meta = {
            "category": "PPN",
            "line_count": len(selected_lines),
            "ppn_keluaran_sen": int(preview["metrics"]["ppn_keluaran_sen"]),
            "ppn_masukan_sen": int(preview["metrics"]["ppn_masukan_sen"]),
            "kurang_bayar_sen": grand_total_sen,
            "grand_total_sen": grand_total_sen,
        }
    elif cat == "UMKM_FINAL":
        akun_beban_umkm = require_setting(c, "akun_beban_pph_final_umkm", "Akun Beban PPh Final UMKM")
        assert_expense_coa(c, akun_beban_umkm, "Akun Beban PPh Final UMKM", allow_hpp=False)
        grand_total_sen = int(preview["metrics"]["grand_total_sen"])
        summary_meta = {
            "category": "UMKM_FINAL",
            "line_count": len(selected_lines),
            "omzet_komersial_sen": int(preview["metrics"]["omzet_komersial_sen"]),
            "omzet_bebas_fasilitas_sen": int(preview["metrics"]["omzet_bebas_fasilitas_sen"]),
            "omzet_kena_pajak_sen": int(preview["metrics"]["omzet_kena_pajak_sen"]),
            "pph_final_terutang_sen": int(preview["metrics"]["pph_final_terutang_sen"]),
            "sudah_dipotong_pelanggan_sen": int(preview["metrics"]["sudah_dipotong_pelanggan_sen"]),
            "grand_total_sen": grand_total_sen,
        }
    else:
        grand_total_sen = sum(int(item["tax_nominal_sen"]) for item in selected_lines)
        total_dpp_sen = sum(int(item["dpp_sen"]) for item in selected_lines)
        summary_meta = {
            "category": cat,
            "line_count": len(selected_lines),
            "total_dpp_sen": total_dpp_sen,
            "grand_total_sen": grand_total_sen,
        }

    if grand_total_sen <= 0:
        raise HTTPException(400, "Total nominal setoran pajak komersial harus lebih besar dari nol.")

    kode = _generate_settlement_kode(c, tanggal)
    clean_ntpn = (getattr(payload, "ntpn_billing", None) or "").strip() or None
    default_ket = f"Setoran Pajak Komersial ({cat}) Masa {periode}"

    c.execute(
        """
        INSERT INTO tax_settlement_header (
            kode, tanggal, periode, keterangan, status, version, branch_id,
            anchor_1, anchor_2, created_at, created_by,
            bank_account_kode, sumber_dana_kode, link_01, link_02
        ) VALUES (
            :kode, :tanggal, :periode, :keterangan, 'Draft', 1, :branch_id,
            'COMMERCIAL', :category, :created_at, :created_by,
            :bank_account_kode, :sumber_dana_kode, :link_01, :link_02
        )
        """,
        {
            "kode": kode,
            "tanggal": tanggal,
            "periode": periode,
            "keterangan": (payload.keterangan or "").strip() or default_ket,
            "branch_id": branch_id,
            "category": cat,
            "created_at": now,
            "created_by": username,
            "bank_account_kode": payload.bank_account_kode or None,
            "sumber_dana_kode": payload.sumber_dana_kode or None,
            "link_01": clean_ntpn,
            "link_02": json.dumps(summary_meta),
        },
    )

    # Seluruh 6 kolom nominal Payroll WAJIB = 0 agar nol polusi laporan/agregasi Payroll
    for idx, item in enumerate(selected_lines, start=1):
        line_meta = {
            "dpp_sen": int(item["dpp_sen"]),
            "tax_nominal_sen": int(item["tax_nominal_sen"]),
            "tle_ids": item.get("tle_ids") or [],
            "modul_sumber": item.get("modul_sumber") or "",
            "partner_nama": item.get("partner_nama") or "",
            "tanggal_dokumen": item.get("tanggal") or "",
        }
        c.execute(
            """
            INSERT INTO tax_settlement_lines (
                header_kode, id, source_type, source_kode, person_kode, kat_emp,
                nominal_bruto_sen, pot_bpjs_kes_sen, pot_bpjs_tk_sen, pot_pph21_sen,
                beban_bpjs_kes_er_sen, beban_bpjs_tk_er_sen,
                branch_id, anchor_1, anchor_2, link_01, link_02, created_at, created_by
            ) VALUES (
                :header_kode, :id, :source_type, :source_kode, :person_kode, :kat_emp,
                0, 0, 0, 0, 0, 0,
                :branch_id, :anchor_1, :anchor_2, :link_01, :link_02, :created_at, :created_by
            )
            """,
            {
                "header_kode": kode,
                "id": idx,
                "source_type": item.get("source_type") or "TAX_LEDGER",
                "source_kode": item.get("source_kode") or "",
                "person_kode": item.get("partner_kode") or "NEGARA",
                "kat_emp": item.get("kat_emp") or cat,
                "branch_id": branch_id,
                "anchor_1": item.get("tax_rate_kode") or cat,
                "anchor_2": item.get("coa_kode") or "",
                "link_01": item.get("journal_kode_sumber") or None,
                "link_02": json.dumps(line_meta),
                "created_at": now,
                "created_by": username,
            },
        )

    write_audit(
        c,
        table="tax_settlement_header",
        record_id=kode,
        action="INSERT",
        old_value=None,
        new_value={"kode": kode, "status": "Draft", "domain": "COMMERCIAL", "category": cat},
        user=username,
    )

    if payload.is_direct_post:
        return post_commercial_settlement_payment(
            c,
            kode,
            payload.bank_account_kode,
            payload.sumber_dana_kode,
            username,
            branch_id,
            tanggal,
            ntpn_billing=clean_ntpn,
        )

    return {"ok": True, "kode": kode, "status": "Draft", "category": cat, "ntpn_billing": clean_ntpn or ""}


def _get_gl_account_net_balance_sen(c, coa_kode: str, branch_id: int, end_date: str) -> tuple[int, int]:
    """Kembalikan (net_debit_sen, net_kredit_sen) kumulatif per end_date memakai cut-off filter kanonik."""
    jh_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date="1900-01-01",
        end_date=end_date,
        alias="jh",
    )
    res = c.execute(
        f"""
        SELECT COALESCE(SUM(jl.debit), 0) AS dr, COALESCE(SUM(jl.kredit), 0) AS cr
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        WHERE {jh_filter.sql}
          AND jl.branch_id = ?
          AND jl.coa_kode = ?
          AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
        """,
        jh_filter.params + (branch_id, coa_kode),
    ).fetchone()
    dr = int(res["dr"] or 0) if res else 0
    cr = int(res["cr"] or 0) if res else 0
    return (dr - cr), (cr - dr)


def post_commercial_settlement_payment(
    c,
    kode: str,
    bank_account_kode: str,
    sumber_dana_kode: Optional[str],
    username: str,
    branch_id: int,
    payment_date: Optional[str] = None,
    ntpn_billing: Optional[str] = None,
) -> dict:
    """Membukukan setoran pajak komersial ke GL dengan jurnal zero-sum."""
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
        f"SELECT * FROM tax_settlement_header WHERE kode = :kode AND UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'{branch_clause}",
        params,
    ).fetchone()
    if not h_row:
        raise HTTPException(404, f"Dokumen setoran pajak komersial '{kode}' tidak ditemukan.")
    header = dict(h_row)
    if header["status"] != "Draft":
        raise HTTPException(400, f"Dokumen '{kode}' berstatus '{header['status']}' dan tidak dapat diposting.")

    cat = _validate_category(header.get("anchor_2") or "")
    doc_branch = int(header.get("branch_id") or branch_id or 0)
    bank_acc = validate_bank_account(c, bank_account_kode, branch_id=doc_branch)
    bank_coa = bank_acc["coa_kode"]

    lines = c.execute(
        "SELECT * FROM tax_settlement_lines WHERE header_kode = :kode ORDER BY id ASC",
        {"kode": kode},
    ).fetchall()
    if not lines:
        raise HTTPException(400, f"Dokumen '{kode}' tidak memiliki baris rincian pajak komersial.")

    summary_meta = _parse_json_dict(header.get("link_02"))
    jnl_lines: list[JournalLine] = []

    if cat == "PPN":
        pk_sen = int(summary_meta.get("ppn_keluaran_sen") or 0)
        pm_sen = int(summary_meta.get("ppn_masukan_sen") or 0)
        grand_total_sen = pk_sen - pm_sen
        if grand_total_sen <= 0 or pk_sen <= 0:
            raise HTTPException(400, "Nominal PPN Kurang Bayar harus lebih besar dari nol.")

        akun_pk = require_setting(c, "akun_ppn_keluaran", "Akun PPN Keluaran")
        assert_tax_liability_coa(c, akun_pk, label="Akun PPN Keluaran", account_role_desc="utang PPN Keluaran")
        _, gl_pk_cr_net = _get_gl_account_net_balance_sen(c, akun_pk, doc_branch, tanggal)
        if gl_pk_cr_net < pk_sen:
            raise HTTPException(
                409,
                f"Saldo GL Utang PPN Keluaran '{akun_pk}' per {tanggal} (Rp {from_sen(gl_pk_cr_net)}) "
                f"lebih kecil daripada nilai kompensasi PPN Keluaran (Rp {from_sen(pk_sen)}).",
            )

        jnl_lines.append(
            JournalLine(
                akun_pk,
                debit=from_sen(pk_sen),
                keterangan=f"Tutup Utang PPN Keluaran Masa {header['periode']}",
            )
        )
        if pm_sen > 0:
            akun_pm = require_setting(c, "akun_ppn_masukan", "Akun PPN Masukan")
            assert_asset_coa(c, akun_pm, "Akun PPN Masukan")
            gl_pm_dr_net, _ = _get_gl_account_net_balance_sen(c, akun_pm, doc_branch, tanggal)
            if gl_pm_dr_net < pm_sen:
                raise HTTPException(
                    409,
                    f"Saldo GL PPN Masukan '{akun_pm}' per {tanggal} (Rp {from_sen(gl_pm_dr_net)}) "
                    f"lebih kecil daripada nilai PPN Masukan yang dikreditkan (Rp {from_sen(pm_sen)}).",
                )
            jnl_lines.append(
                JournalLine(
                    akun_pm,
                    kredit=from_sen(pm_sen),
                    keterangan=f"Pengkreditan PPN Masukan Masa {header['periode']}",
                )
            )

    elif cat in ("PPH_AP", "PB1"):
        coa_totals: dict[str, int] = {}
        for l in lines:
            l_meta = _parse_json_dict(l["link_02"])
            amt_sen = int(l_meta.get("tax_nominal_sen") or 0)
            coa_k = (l["anchor_2"] or "").strip()
            if amt_sen <= 0 or not coa_k:
                continue
            coa_totals[coa_k] = coa_totals.get(coa_k, 0) + amt_sen

        grand_total_sen = sum(coa_totals.values())
        if grand_total_sen <= 0:
            raise HTTPException(400, f"Total setoran {cat} harus lebih besar dari nol.")

        for coa_k in sorted(coa_totals.keys()):
            amt_sen = coa_totals[coa_k]
            if cat == "PPH_AP":
                assert_purchase_tax_liability_coa(c, coa_k, f"Akun Utang PPh ({coa_k})")
            else:
                assert_tax_liability_coa(c, coa_k, label=f"Akun Utang PB1 ({coa_k})", account_role_desc="utang pajak daerah (PB1)")
            jnl_lines.append(
                JournalLine(
                    coa_k,
                    debit=from_sen(amt_sen),
                    keterangan=f"Setoran {cat} Masa {header['periode']} ({coa_k})",
                )
            )

    else:
        # UMKM_FINAL
        grand_total_sen = sum(int(_parse_json_dict(l["link_02"]).get("tax_nominal_sen") or 0) for l in lines)
        if grand_total_sen <= 0:
            raise HTTPException(400, "Nominal setoran PPh Final UMKM harus lebih besar dari nol.")
        akun_beban_umkm = require_setting(c, "akun_beban_pph_final_umkm", "Akun Beban PPh Final UMKM")
        assert_expense_coa(c, akun_beban_umkm, "Akun Beban PPh Final UMKM", allow_hpp=False)
        jnl_lines.append(
            JournalLine(
                akun_beban_umkm,
                debit=from_sen(grand_total_sen),
                keterangan=f"Setoran PPh Final UMKM 0,5% Masa {header['periode']}",
            )
        )

    jnl_lines.append(
        JournalLine(
            bank_coa,
            kredit=from_sen(grand_total_sen),
            keterangan=f"Setor Pajak ({cat}) via {bank_acc['bank_nama']} - {bank_acc['no_rekening']}",
        )
    )

    clean_ntpn = (ntpn_billing if ntpn_billing is not None else header.get("link_01") or "").strip() or None
    base_ket = (header.get("keterangan") or f"Setoran Pajak Komersial ({cat}) Masa {header['periode']}").strip()
    if clean_ntpn and f"NTPN: {clean_ntpn}" not in base_ket:
        final_ket = f"{base_ket} | NTPN: {clean_ntpn}" if base_ket else f"NTPN: {clean_ntpn}"
    else:
        final_ket = base_ket

    jnl_kode = write_journal(
        c,
        JournalPayload(
            modul=SystemModule.TAX,
            tanggal=tanggal,
            no_dokumen=kode,
            keterangan=final_ket,
            source_type="commercial_tax_settlement",
            source_kode=kode,
            lines=jnl_lines,
            created_by=username,
        ),
    )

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
        WHERE kode = :kode
          AND UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'{branch_clause}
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
        c,
        table="tax_settlement_header",
        record_id=kode,
        action="UPDATE",
        old_value=header,
        new_value={
            "status": "Posted",
            "tanggal": tanggal,
            "bank_account_kode": bank_account_kode,
            "journal_ref_posting_kode": jnl_kode,
            "keterangan": final_ket,
            "ntpn_billing": clean_ntpn,
        },
        user=username,
    )

    return {
        "ok": True,
        "kode": kode,
        "status": "Posted",
        "category": cat,
        "tanggal": tanggal,
        "journal_ref_posting_kode": jnl_kode,
        "bank_account_kode": bank_account_kode,
        "ntpn_billing": clean_ntpn or "",
        "grand_total": from_sen(grand_total_sen),
    }


def void_commercial_settlement(c, kode: str, reason: str, username: str, branch_id: int) -> dict:
    """Membatalkan (Void) dokumen setoran pajak komersial & mereversal jurnal GL bila sudah Posted."""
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
        f"SELECT * FROM tax_settlement_header WHERE kode = :kode AND UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'{branch_clause}",
        params,
    ).fetchone()
    if not h_row:
        raise HTTPException(404, f"Dokumen setoran pajak komersial '{kode}' tidak ditemukan.")
    header = dict(h_row)
    if header["status"] == "Void":
        raise HTTPException(400, f"Dokumen '{kode}' sudah dibatalkan sebelumnya.")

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
            reason=f"Void Commercial Tax Settlement {kode}: {clean_reason}",
            void_by=username,
        )

    c.execute(
        f"UPDATE tax_settlement_header SET status = 'Void', updated_at = :now, updated_by = :username "
        f"WHERE kode = :kode AND UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'{branch_clause}",
        {"now": now, "username": username, **params},
    )

    write_audit(
        c,
        table="tax_settlement_header",
        record_id=kode,
        action="UPDATE",
        old_value=header,
        new_value={"status": "Void", "reversal_journal": rev_jnl, "reason": clean_reason},
        user=username,
    )

    return {"ok": True, "kode": kode, "status": "Void", "reversal_journal": rev_jnl}


def assert_commercial_tax_not_settled(
    c,
    branch_id: int,
    *,
    no_dokumen: str,
    tanggal: str,
    has_ppn: bool = False,
    affects_umkm: bool = False,
) -> None:
    """Tolak void dokumen hulu (HTTP 409) bila pajaknya atau masa pajak terkait sudah masuk setoran aktif."""
    clean_doc = (no_dokumen or "").strip()
    if clean_doc:
        settled_line = c.execute(
            """
            SELECT tsh.kode, tsh.status, tsh.anchor_2 AS category
            FROM tax_settlement_lines tsl
            JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
            WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
              AND tsh.branch_id = ?
              AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
              AND tsl.source_kode = ?
            LIMIT 1
            """,
            (branch_id, clean_doc),
        ).fetchone()
        if settled_line:
            raise HTTPException(
                409,
                f"Dokumen '{clean_doc}' tidak dapat dibatalkan karena pajaknya sudah masuk dalam dokumen setoran pajak "
                f"'{settled_line['kode']}' ({settled_line['category']} / {settled_line['status']}). "
                f"Batalkan (void) dokumen setoran pajak tersebut terlebih dahulu.",
            )

    periode = str(tanggal or "")[:7]
    if len(periode) == 7 and periode[4] == "-":
        if has_ppn:
            ppn_settled = c.execute(
                """
                SELECT kode, status
                FROM tax_settlement_header
                WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
                  AND UPPER(COALESCE(anchor_2, '')) = 'PPN'
                  AND branch_id = ?
                  AND periode = ?
                  AND UPPER(status) IN ('DRAFT', 'POSTED')
                LIMIT 1
                """,
                (branch_id, periode),
            ).fetchone()
            if ppn_settled:
                raise HTTPException(
                    409,
                    f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa PPN {periode} sudah memiliki "
                    f"dokumen setoran PPN aktif '{ppn_settled['kode']}' ({ppn_settled['status']}). "
                    f"Batalkan setoran PPN tersebut terlebih dahulu.",
                )

        if affects_umkm:
            regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
            if regime == "UMKM_FINAL":
                umkm_settled = c.execute(
                    """
                    SELECT kode, status
                    FROM tax_settlement_header
                    WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
                      AND UPPER(COALESCE(anchor_2, '')) = 'UMKM_FINAL'
                      AND branch_id = ?
                      AND periode = ?
                      AND UPPER(status) IN ('DRAFT', 'POSTED')
                    LIMIT 1
                    """,
                    (branch_id, periode),
                ).fetchone()
                if umkm_settled:
                    raise HTTPException(
                        409,
                        f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa pajak {periode} sudah memiliki "
                        f"dokumen setoran PPh Final UMKM aktif '{umkm_settled['kode']}' ({umkm_settled['status']}). "
                        f"Batalkan setoran PPh Final UMKM tersebut terlebih dahulu.",
                    )
