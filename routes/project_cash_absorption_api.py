from typing import Dict, List, Optional
from fastapi import APIRouter, Query
from core.db_adapter import db, rows
from core.money import from_sen
from core.settings import get_current_branch_id, get_setting, is_pkp_effective_for_date
from core.tax_policy import classify_commercial_tax_nature
from core.utils import iter_chunks, normalize_limit_offset
from gl_engine.policy import build_report_filter

router = APIRouter()


def _sum_direct_cost_pillars(
    raw_rows: List[dict],
    upah_accounts: Optional[set[str]] = None,
) -> tuple[int, int, int, int, int]:
    """Kelompokkan mutasi bersih biaya langsung ke 4 pilar berdasarkan taksonomi anchor_2, settings dinamis, & anchor_1."""
    bahan_sen = 0
    upah_sen = 0
    subkon_sen = 0
    ops_sen = 0
    upah_set = upah_accounts or set()
    for jl in raw_rows:
        net_d = int(jl["d"] or 0) - int(jl["k"] or 0)
        if net_d == 0:
            continue
        a2 = (jl.get("anchor_2") or "").upper()
        a1 = (jl.get("anchor_1") or "").upper()
        coa_k = jl["coa_kode"]
        if a2 in ("PILAR_UPAH", "UPAH"):
            upah_sen += net_d
        elif a2 in ("PILAR_SUBKON", "SUBKON"):
            subkon_sen += net_d
        elif a2 in ("PILAR_BAHAN", "BAHAN"):
            bahan_sen += net_d
        elif a2 in ("PILAR_OPS", "OPS"):
            ops_sen += net_d
        elif coa_k in upah_set:
            upah_sen += net_d
        elif a1.startswith("ROLE_EXPENSE"):
            ops_sen += net_d
        elif a1 == "ROLE_COGS":
            bahan_sen += net_d
        else:
            ops_sen += net_d
    return bahan_sen, upah_sen, subkon_sen, ops_sen, (bahan_sen + upah_sen + subkon_sen + ops_sen)


def _cutoff_op(end_exclusive: bool) -> str:
    return "<" if end_exclusive else "<="


def _reverse_cutoff_op(end_exclusive: bool) -> str:
    return ">=" if end_exclusive else ">"


def _load_project_distribution_map(
    c,
    branch_id: int,
) -> tuple[set[str], Dict[str, List[dict]]]:
    """Muat daftar cost center aktif cabang & pengelompokan proyek per klien."""
    cc_list = rows(
        c.execute(
            "SELECT kode, customer_kode, COALESCE(nilai_kontrak, 0) AS nilai_kontrak, "
            "       COALESCE(status, 'Aktif') AS status "
            "FROM cost_centers "
            "WHERE is_active = 1 AND branch_id = ? "
            "ORDER BY kode ASC",
            (branch_id,),
        ).fetchall()
    )
    valid_projects = {r["kode"] for r in cc_list}
    by_cust: Dict[str, List[dict]] = {}
    for r in cc_list:
        cust = (r.get("customer_kode") or "").strip()
        if cust:
            by_cust.setdefault(cust, []).append(r)

    projs_by_cust: Dict[str, List[dict]] = {}
    for cust, plist in by_cust.items():
        active = [p for p in plist if (p.get("status") or "Aktif") == "Aktif"]
        projs_by_cust[cust] = active or plist

    return valid_projects, projs_by_cust


def _distribute_amount_to_projects(
    alloc: Dict[str, int],
    amount_sen: int,
    direct_proj: str,
    customer_kode: str,
    valid_projects: set[str],
    projs_by_cust: Dict[str, List[dict]],
) -> None:
    """Distribusikan nominal DP bertanda (+ / -) ke proyek langsung atau pro-rata nilai kontrak."""
    if not amount_sen:
        return

    direct_clean = (direct_proj or "").strip()
    if direct_clean and direct_clean in valid_projects:
        alloc[direct_clean] = alloc.get(direct_clean, 0) + amount_sen
        return

    cust = (customer_kode or "").strip()
    targets = projs_by_cust.get(cust)
    if not targets:
        return

    sign = -1 if amount_sen < 0 else 1
    abs_amount = abs(amount_sen)
    weighted = [p for p in targets if int(p.get("nilai_kontrak") or 0) > 0]
    total_kontrak = sum(int(p.get("nilai_kontrak") or 0) for p in weighted)
    if total_kontrak > 0:
        distributed = 0
        for idx, proj in enumerate(weighted):
            if idx == len(weighted) - 1:
                share = abs_amount - distributed
            else:
                share = (abs_amount * int(proj.get("nilai_kontrak") or 0)) // total_kontrak
                distributed += share
            k = proj["kode"]
            alloc[k] = alloc.get(k, 0) + (sign * share)
    else:
        k0 = targets[0]["kode"]
        alloc[k0] = alloc.get(k0, 0) + amount_sen


def _dp_allocated_sum_sql(end_date: Optional[str], end_exclusive: bool) -> tuple[str, list]:
    """Subquery jumlah alokasi DP ke faktur/kwitansi dengan batas tanggal alokasi point-in-time."""
    rev_op = _reverse_cutoff_op(end_exclusive)
    cut_op = _cutoff_op(end_exclusive)
    params: list = []

    si_valid = (
        "pl.sales_invoice_kode IS NOT NULL "
        "AND si.kode IS NOT NULL AND COALESCE(si.is_active, 1) = 1 "
        "AND UPPER(COALESCE(si.status, '')) <> 'DRAFT' "
        "AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
    )
    if end_date:
        si_valid += (
            " OR EXISTS (SELECT 1 FROM journal_header jra "
            "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
            "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
            f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
        )
        params.append(end_date)
    si_valid += ")"

    if end_date:
        si_valid += (
            f" AND (UPPER(COALESCE(si.status, '')) <> 'VOID' "
            f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
        )
        si_valid += (
            f" AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
            f"substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) {cut_op} ?"
        )
        params.extend([end_date, end_date])
    else:
        si_valid += " AND UPPER(COALESCE(si.status, '')) <> 'VOID'"

    kw_valid = (
        "COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') "
        "AND kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 "
        "AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT' "
        "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
    )
    if end_date:
        kw_valid += (
            " OR EXISTS (SELECT 1 FROM journal_header jra "
            "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
            "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
            f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
        )
        params.append(end_date)
    kw_valid += ")"
    kw_eff_void = (
        "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
        "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
        "AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id), "
        "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
    )
    kw_eff_date = (
        "CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY' "
        "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
        "ELSE substr(kw.tanggal, 1, 10) END"
    )
    if end_date:
        kw_valid += (
            f" AND (UPPER(COALESCE(kw.status, '')) = 'POSTED' "
            f"OR (UPPER(COALESCE(kw.status, '')) = 'VOID' AND {kw_eff_void} IS NOT NULL AND {kw_eff_void} {rev_op} ?))"
        )
        kw_valid += f" AND {kw_eff_date} {cut_op} ?"
        params.extend([end_date, end_date])
    else:
        kw_valid += " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"

    sql = f"""
        COALESCE((
            SELECT SUM(pl.nominal_alokasi)
            FROM payment_in_lines pl
            LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
            LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
            LEFT JOIN journal_header jrev_si
                   ON si.journal_kode IS NOT NULL AND si.journal_kode <> ''
                  AND jrev_si.reversal_of_kode = si.journal_kode
                  AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
                  AND jrev_si.branch_id = si.branch_id
            LEFT JOIN journal_header jh_app
                   ON jh_app.source_type = 'dp_apply'
                  AND jh_app.branch_id = ph.branch_id
                  AND COALESCE(jh_app.is_active, 1) = 1
                  AND (
                      jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                      OR (
                          jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
                          AND NOT EXISTS (
                              SELECT 1 FROM journal_header jh_exact
                              WHERE jh_exact.source_type = 'dp_apply'
                                AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                                AND jh_exact.branch_id = ph.branch_id
                                AND COALESCE(jh_exact.is_active, 1) = 1
                          )
                      )
                  )
            WHERE pl.header_kode = ph.kode
              AND (({si_valid}) OR ({kw_valid}))
        ), 0)
    """
    return sql, params


def _fetch_dp_state_rows(
    c,
    branch_id: int,
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    end_exclusive: bool = False,
    alloc_end_date: Optional[str] = None,
    alloc_end_exclusive: bool = False,
) -> List[dict]:
    """Ambil state DP beserta tanggal reversal (_void_dp_core), tanggal resolusi (REFUND/FORFEIT), dan alokasi per cut-off."""
    alloc_sql, alloc_params = _dp_allocated_sum_sql(alloc_end_date, alloc_end_exclusive)
    cut_op = _cutoff_op(end_exclusive)

    clauses = [
        "ph.anchor_1 = 'DP'",
        "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
        "COALESCE(UPPER(ph.anchor_2), 'OPEN') <> 'WAITING_PAYMENT'",
        "ph.branch_id = ?",
    ]
    where_params: list = [branch_id]
    if start_date:
        clauses.append("substr(ph.tanggal, 1, 10) >= ?")
        where_params.append(start_date)
    if end_date:
        clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
        where_params.append(end_date)

    query = f"""
        SELECT ph.kode,
               substr(ph.tanggal, 1, 10) AS dp_tanggal,
               ph.customer_kode,
               COALESCE(NULLIF(TRIM(ph.link_01), ''), '') AS project_kode,
               ph.nominal_total,
               UPPER(COALESCE(ph.status, '')) AS status,
               COALESCE(UPPER(ph.anchor_2), 'OPEN') AS anchor_2,
               jrev.kode AS void_jnl_kode,
               substr(jrev.tanggal, 1, 10) AS void_tanggal,
               jres.kode AS resolve_jnl_kode,
               substr(jres.tanggal, 1, 10) AS resolve_tanggal,
               CASE
                   WHEN jres.kode IS NULL THEN ''
                   WHEN INSTR(UPPER(COALESCE(jres.keterangan, '')), ': FORFEIT') > 0 THEN 'FORFEIT'
                   ELSE 'REFUND'
               END AS resolve_action,
               ({alloc_sql}) AS allocated_sen
        FROM payment_in_header ph
        LEFT JOIN journal_header jrev
               ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
              AND jrev.reversal_of_kode = ph.journal_kode
              AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
              AND jrev.branch_id = ph.branch_id
        LEFT JOIN journal_header jres
               ON jres.source_type = 'dp_resolve'
              AND jres.source_kode = ph.kode
              AND jres.is_void = 0 AND COALESCE(jres.is_active, 1) = 1
              AND jres.branch_id = ph.branch_id
        WHERE {" AND ".join(clauses)}
        ORDER BY ph.tanggal ASC, ph.kode ASC
    """
    return rows(c.execute(query, tuple(alloc_params + where_params)).fetchall())


def _is_date_at_or_before(tgl: Optional[str], cutoff: Optional[str], end_exclusive: bool) -> bool:
    if not tgl:
        return False
    if cutoff is None:
        return True
    return (tgl < cutoff) if end_exclusive else (tgl <= cutoff)


def _is_dp_voided_by(dp: dict, cutoff: Optional[str], end_exclusive: bool) -> bool:
    """True jika DP dibatalkan via _void_dp_core (atau void sintetis tanpa jurnal) per cut-off."""
    if dp["void_jnl_kode"]:
        return _is_date_at_or_before(dp["void_tanggal"], cutoff, end_exclusive)
    # Void sintetis/tanpa jurnal resolusi maupun reversal (selain VOID hasil _resolve_dp_core)
    if dp["status"] == "VOID" and not dp["resolve_jnl_kode"]:
        return True
    return False


def _dp_resolve_state_by(dp: dict, cutoff: Optional[str], end_exclusive: bool) -> Optional[str]:
    """Kembalikan 'FORFEIT', 'REFUND', 'SYNTHETIC_RESOLVED', atau None bila masih terbuka per cut-off."""
    if dp["resolve_jnl_kode"]:
        if _is_date_at_or_before(dp["resolve_tanggal"], cutoff, end_exclusive):
            return dp["resolve_action"] or "REFUND"
        return None
    # DP yang di-void via _void_dp_core juga menulis anchor_2='RESOLVED'; lifecycle-nya mengikuti void_tanggal
    if dp["void_jnl_kode"]:
        return None
    if dp["anchor_2"] in ("RESOLVED", "VOID"):
        return "SYNTHETIC_RESOLVED"
    return None


def _allocate_open_dp_by_project(
    c,
    branch_id: int,
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    end_exclusive: bool = False,
) -> Dict[str, int]:
    """Alokasikan sisa DP pelanggan terbuka ke masing-masing proyek per cut-off tanpa mutasi surut."""
    valid_projects, projs_by_cust = _load_project_distribution_map(c, branch_id)
    dp_rows = _fetch_dp_state_rows(
        c,
        branch_id,
        start_date=start_date,
        end_date=end_date,
        end_exclusive=end_exclusive,
        alloc_end_date=end_date,
        alloc_end_exclusive=end_exclusive,
    )

    alloc: Dict[str, int] = {}
    for dp in dp_rows:
        if _is_dp_voided_by(dp, end_date, end_exclusive):
            continue
        if _dp_resolve_state_by(dp, end_date, end_exclusive) is not None:
            continue
        sisa_sen = max(0, int(dp.get("nominal_total") or 0) - int(dp.get("allocated_sen") or 0))
        _distribute_amount_to_projects(
            alloc,
            sisa_sen,
            dp.get("project_kode") or "",
            dp.get("customer_kode") or "",
            valid_projects,
            projs_by_cust,
        )
    return alloc


def _calc_projects_dp_forfeited(
    c,
    branch_id: int,
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    end_exclusive: bool = False,
) -> Dict[str, int]:
    """Hitung sisa kas DP yang di-FORFEIT (berdasar tanggal resolusi pada periode terkait) per proyek."""
    valid_projects, projs_by_cust = _load_project_distribution_map(c, branch_id)
    dp_rows = _fetch_dp_state_rows(
        c,
        branch_id,
        start_date="0001-01-01" if start_date else None,
        end_date=end_date,
        end_exclusive=end_exclusive,
        alloc_end_date=end_date,
        alloc_end_exclusive=end_exclusive,
    )
    forfeited: Dict[str, int] = {}
    for dp in dp_rows:
        if _is_dp_voided_by(dp, end_date, end_exclusive):
            continue
        if _dp_resolve_state_by(dp, end_date, end_exclusive) != "FORFEIT":
            continue
        if start_date and (not dp["resolve_tanggal"] or dp["resolve_tanggal"] < start_date):
            continue
        sisa_sen = max(0, int(dp.get("nominal_total") or 0) - int(dp.get("allocated_sen") or 0))
        _distribute_amount_to_projects(
            forfeited,
            sisa_sen,
            dp.get("project_kode") or "",
            dp.get("customer_kode") or "",
            valid_projects,
            projs_by_cust,
        )
    return forfeited


def _calc_projects_dp_cash_in_period(
    c,
    branch_id: int,
    start_date: str,
    end_date: str,
) -> Dict[str, int]:
    """Hitung kas bersih DP yang masuk/keluar pada rentang [start_date, end_date] tanpa double-count DP bulan lalu."""
    valid_projects, projs_by_cust = _load_project_distribution_map(c, branch_id)
    # Ambil seluruh DP hingga end_date; evaluasi efek kas di dalam [start_date, end_date]
    dp_rows = _fetch_dp_state_rows(
        c,
        branch_id,
        start_date="0001-01-01",
        end_date=end_date,
        end_exclusive=False,
        alloc_end_date=end_date,
        alloc_end_exclusive=False,
    )

    alloc_detail_rows = rows(
        c.execute(
            """
            SELECT ph.kode AS dp_kode,
                   COALESCE(kw.cost_center, si.cost_center) AS target_cc,
                   SUM(pl.nominal_alokasi) AS val
            FROM payment_in_lines pl
            JOIN payment_in_header ph ON ph.kode = pl.header_kode
            LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
            LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
            LEFT JOIN journal_header jrev_si
                   ON si.journal_kode IS NOT NULL AND si.journal_kode <> ''
                  AND jrev_si.reversal_of_kode = si.journal_kode
                  AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
                  AND jrev_si.branch_id = si.branch_id
            LEFT JOIN journal_header jh_app
                   ON jh_app.source_type = 'dp_apply'
                  AND jh_app.branch_id = ph.branch_id
                  AND COALESCE(jh_app.is_active, 1) = 1
                  AND (
                      jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                      OR (
                          jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
                          AND NOT EXISTS (
                              SELECT 1 FROM journal_header jh_exact
                              WHERE jh_exact.source_type = 'dp_apply'
                                AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                                AND jh_exact.branch_id = ph.branch_id
                                AND COALESCE(jh_exact.is_active, 1) = 1
                          )
                      )
                  )
            WHERE ph.anchor_1 = 'DP'
              AND ph.branch_id = ?
              AND substr(ph.tanggal, 1, 10) >= ?
              AND substr(ph.tanggal, 1, 10) <= ?
              AND (
                  (pl.sales_invoice_kode IS NOT NULL AND si.kode IS NOT NULL
                   AND COALESCE(si.is_active, 1) = 1
                   AND UPPER(COALESCE(si.status, '')) <> 'DRAFT'
                   AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0
                        OR EXISTS (SELECT 1 FROM journal_header jra WHERE jra.reversal_of_kode = jh_app.kode
                                   AND jra.is_void = 0 AND COALESCE(jra.is_active, 1) = 1
                                   AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
                   AND (UPPER(COALESCE(si.status, '')) <> 'VOID'
                        OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) > ?))
                   AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) <= ?)
                  OR
                  (COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') AND kw.kode IS NOT NULL
                   AND COALESCE(kw.is_active, 1) = 1
                   AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT'
                   AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0
                        OR EXISTS (SELECT 1 FROM journal_header jra WHERE jra.reversal_of_kode = jh_app.kode
                                   AND jra.is_void = 0 AND COALESCE(jra.is_active, 1) = 1
                                   AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
                   AND (UPPER(COALESCE(kw.status, '')) = 'POSTED'
                        OR (UPPER(COALESCE(kw.status, '')) = 'VOID'
                            AND COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk
                                          WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0
                                            AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id),
                                         CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) END) > ?))
                   AND (CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
                             THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10))
                             ELSE substr(kw.tanggal, 1, 10) END) <= ?)
              )
              AND COALESCE(kw.cost_center, si.cost_center) IS NOT NULL
            GROUP BY ph.kode, COALESCE(kw.cost_center, si.cost_center)
            """,
            (branch_id, start_date, end_date, end_date, end_date, end_date, end_date, end_date, end_date),
        ).fetchall()
    )
    alloc_by_dp_cc: Dict[str, List[tuple[str, int]]] = {}
    for ar in alloc_detail_rows:
        alloc_by_dp_cc.setdefault(ar["dp_kode"], []).append((ar["target_cc"], int(ar["val"] or 0)))

    cash_in: Dict[str, int] = {}
    for dp in dp_rows:
        dp_tgl = dp["dp_tanggal"] or ""
        nom_sen = int(dp.get("nominal_total") or 0)
        allocated_sen = int(dp.get("allocated_sen") or 0)
        sisa_sen = max(0, nom_sen - allocated_sen)
        proj = dp.get("project_kode") or ""
        cust = dp.get("customer_kode") or ""

        # Abaian DP sintetis RESOLVED / VOID tanpa jurnal
        if dp["status"] == "VOID" and not dp["void_jnl_kode"] and not dp["resolve_jnl_kode"]:
            continue
        if dp["anchor_2"] in ("RESOLVED", "VOID") and not dp["resolve_jnl_kode"] and not dp["void_jnl_kode"]:
            continue

        is_in_period = (start_date <= dp_tgl <= end_date)
        voided_by_end = _is_dp_voided_by(dp, end_date, False)
        res_by_end = _dp_resolve_state_by(dp, end_date, False)

        if is_in_period:
            # DP diterima di bulan berjalan
            if voided_by_end:
                continue  # Batal di bulan yang sama -> kas bersih 0
            if res_by_end == "REFUND":
                # Sebagian sisa dikembalikan ke customer pada bulan yang sama; hanya porsi terpakai yang tinggal
                for cc_t, val in alloc_by_dp_cc.get(dp["kode"], []):
                    if cc_t in valid_projects and val > 0:
                        cash_in[cc_t] = cash_in.get(cc_t, 0) + val
                continue
            # Masih terbuka atau di-FORFEIT di bulan yang sama -> seluruh kas DP bertahan
            allocated_covered = 0
            for cc_t, val in alloc_by_dp_cc.get(dp["kode"], []):
                if cc_t in valid_projects and val > 0:
                    cash_in[cc_t] = cash_in.get(cc_t, 0) + val
                    allocated_covered += val
            rem_sen = max(0, nom_sen - allocated_covered)
            _distribute_amount_to_projects(cash_in, rem_sen, proj, cust, valid_projects, projs_by_cust)
        else:
            # DP periode lalu: hanya kurangi kas bulan ini jika VOID atau REFUND efektif jatuh di [start_date, end_date]
            if dp["void_jnl_kode"] and dp["void_tanggal"] and (start_date <= dp["void_tanggal"] <= end_date):
                _distribute_amount_to_projects(cash_in, -nom_sen, proj, cust, valid_projects, projs_by_cust)
            elif (
                dp["resolve_jnl_kode"]
                and dp["resolve_action"] == "REFUND"
                and dp["resolve_tanggal"]
                and (start_date <= dp["resolve_tanggal"] <= end_date)
                and sisa_sen > 0
            ):
                _distribute_amount_to_projects(cash_in, -sisa_sen, proj, cust, valid_projects, projs_by_cust)

    return cash_in


def _calc_projects_dp_applied_map(
    c,
    branch_id: int,
    *,
    cc_kode: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    end_exclusive: bool = False,
) -> Dict[str, int]:
    """Hitung DP teramortisasi per proyek berdasarkan tanggal alokasi aktual (batched)."""
    cut_op = _cutoff_op(end_exclusive)
    rev_op = _reverse_cutoff_op(end_exclusive)

    si_cond = (
        "pl.sales_invoice_kode IS NOT NULL "
        "AND si.kode IS NOT NULL AND COALESCE(si.is_active, 1) = 1 "
        "AND UPPER(COALESCE(si.status, '')) <> 'DRAFT' "
        "AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
    )
    si_params: list = []
    if end_date:
        si_cond += (
            " OR EXISTS (SELECT 1 FROM journal_header jra "
            "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
            "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
            f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
        )
        si_params.append(end_date)
    si_cond += ")"

    si_alloc_date = (
        "COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
        "substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10))"
    )
    if start_date:
        si_cond += f" AND {si_alloc_date} >= ?"
        si_params.append(start_date)
    if end_date:
        si_cond += (
            f" AND {si_alloc_date} {cut_op} ? "
            f"AND (UPPER(COALESCE(si.status, '')) <> 'VOID' "
            f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
        )
        si_params.extend([end_date, end_date])
    else:
        si_cond += " AND UPPER(COALESCE(si.status, '')) <> 'VOID'"

    kw_cond = (
        "COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') "
        "AND kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 "
        "AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT' "
        "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
    )
    kw_params: list = []
    if end_date:
        kw_cond += (
            " OR EXISTS (SELECT 1 FROM journal_header jra "
            "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
            "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
            f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
        )
        kw_params.append(end_date)
    kw_cond += ")"
    kw_alloc_date = (
        "CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY' "
        "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
        "ELSE substr(kw.tanggal, 1, 10) END"
    )
    if start_date:
        kw_cond += f" AND {kw_alloc_date} >= ?"
        kw_params.append(start_date)
    kw_eff_void = (
        "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
        "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
        "AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id), "
        "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
    )
    if end_date:
        kw_cond += (
            f" AND {kw_alloc_date} {cut_op} ? "
            f"AND (UPPER(COALESCE(kw.status, '')) = 'POSTED' "
            f"OR (UPPER(COALESCE(kw.status, '')) = 'VOID' AND {kw_eff_void} IS NOT NULL AND {kw_eff_void} {rev_op} ?))"
        )
        kw_params.extend([end_date, end_date])
    else:
        kw_cond += " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"

    dp_active_clauses = [
        "ph.anchor_1 = 'DP'",
        "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
        "COALESCE(UPPER(ph.anchor_2), 'OPEN') <> 'WAITING_PAYMENT'",
        "ph.branch_id = ?",
        "COALESCE(kw.cost_center, si.cost_center) IS NOT NULL",
        f"(({si_cond}) OR ({kw_cond}))",
    ]
    dp_params: list = [branch_id] + si_params + kw_params
    if cc_kode:
        dp_active_clauses.append("COALESCE(kw.cost_center, si.cost_center) = ?")
        dp_params.append(cc_kode)
    if end_date:
        dp_active_clauses.append(
            "NOT ("
            "(jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) " + cut_op + " ?) "
            "OR (UPPER(COALESCE(ph.status, '')) = 'VOID' AND jrev.kode IS NULL AND jres.kode IS NULL)"
            ")"
        )
        dp_params.append(end_date)
    else:
        dp_active_clauses.append(
            "NOT (jrev.kode IS NOT NULL OR (UPPER(COALESCE(ph.status, '')) = 'VOID' AND jres.kode IS NULL))"
        )

    out: Dict[str, int] = {}
    for r in rows(c.execute(
        f"""
        SELECT COALESCE(kw.cost_center, si.cost_center) AS cc_kode,
               COALESCE(SUM(pl.nominal_alokasi), 0) AS val
        FROM payment_in_lines pl
        JOIN payment_in_header ph ON ph.kode = pl.header_kode
        LEFT JOIN journal_header jrev
               ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
              AND jrev.reversal_of_kode = ph.journal_kode
              AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
              AND jrev.branch_id = ph.branch_id
        LEFT JOIN journal_header jres
               ON jres.source_type = 'dp_resolve'
              AND jres.source_kode = ph.kode
              AND jres.is_void = 0 AND COALESCE(jres.is_active, 1) = 1
              AND jres.branch_id = ph.branch_id
        LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
        LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
        LEFT JOIN journal_header jrev_si
               ON si.journal_kode IS NOT NULL AND si.journal_kode <> ''
              AND jrev_si.reversal_of_kode = si.journal_kode
              AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
              AND jrev_si.branch_id = si.branch_id
        LEFT JOIN journal_header jh_app
               ON jh_app.source_type = 'dp_apply'
              AND jh_app.branch_id = ph.branch_id
              AND COALESCE(jh_app.is_active, 1) = 1
              AND (
                  jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                  OR (
                      jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
                      AND NOT EXISTS (
                          SELECT 1 FROM journal_header jh_exact
                          WHERE jh_exact.source_type = 'dp_apply'
                            AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                            AND jh_exact.branch_id = ph.branch_id
                            AND COALESCE(jh_exact.is_active, 1) = 1
                      )
                  )
              )
        WHERE {" AND ".join(dp_active_clauses)}
        GROUP BY COALESCE(kw.cost_center, si.cost_center)
        """,
        tuple(dp_params),
    ).fetchall()):
        if r["cc_kode"]:
            out[r["cc_kode"]] = int(r["val"] or 0)
    return out


def _calc_project_dp_applied(
    c,
    cc_kode: str,
    branch_id: int,
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    end_exclusive: bool = False,
) -> int:
    """Hitung DP yang diamortisasi ke kwitansi maupun faktur proyek berdasarkan tanggal alokasi aktual."""
    return _calc_projects_dp_applied_map(
        c,
        branch_id,
        cc_kode=cc_kode,
        start_date=start_date,
        end_date=end_date,
        end_exclusive=end_exclusive,
    ).get(cc_kode, 0)


def _calc_projects_termin_in_map(
    c,
    branch_id: int,
    *,
    cc_kode: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    end_exclusive: bool = False,
) -> Dict[str, int]:
    """Hitung kas masuk termin non-DP per proyek dengan cut-off historis & pembalikan lintas periode (batched)."""
    clauses = [
        "COALESCE(ph.anchor_1, '') <> 'DP'",
        "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
        "ph.branch_id = ?",
        "COALESCE(pl.link_02, '') <> 'KWITANSI_DP_AMORTIZATION'",
        "COALESCE(kw.cost_center, si.cost_center) IS NOT NULL",
        "( (kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT') "
        "  OR (si.kode IS NOT NULL AND COALESCE(si.is_active, 1) = 1 AND UPPER(COALESCE(si.status, '')) <> 'DRAFT') )",
    ]

    if start_date is None and end_date is None:
        clauses.append("UPPER(ph.status) = 'POSTED'")
        expr = "pl.nominal_alokasi"
        params: list = [branch_id]
    elif start_date and start_date != "0001-01-01" and end_date and not end_exclusive:
        expr = """
            CASE
                WHEN substr(ph.tanggal, 1, 10) >= ? AND substr(ph.tanggal, 1, 10) <= ?
                     AND (
                         UPPER(ph.status) = 'POSTED'
                         OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) > ?)
                     )
                THEN pl.nominal_alokasi
                WHEN substr(ph.tanggal, 1, 10) < ?
                     AND UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL
                     AND substr(jrev.tanggal, 1, 10) >= ? AND substr(jrev.tanggal, 1, 10) <= ?
                THEN -pl.nominal_alokasi
                ELSE 0
            END
        """
        params = [
            start_date, end_date, end_date,
            start_date, start_date, end_date,
            branch_id,
        ]
    else:
        cut_op = _cutoff_op(end_exclusive)
        rev_op = _reverse_cutoff_op(end_exclusive)
        expr = "pl.nominal_alokasi"
        params = [branch_id]
        if start_date:
            clauses.append("substr(ph.tanggal, 1, 10) >= ?")
            params.append(start_date)
        if end_date:
            clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
            clauses.append(
                f"(UPPER(ph.status) = 'POSTED' "
                f"OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) {rev_op} ?))"
            )
            params.extend([end_date, end_date])
        else:
            clauses.append("UPPER(ph.status) = 'POSTED'")

    if cc_kode:
        clauses.append("COALESCE(kw.cost_center, si.cost_center) = ?")
        params.append(cc_kode)

    out: Dict[str, int] = {}
    for r in rows(c.execute(
        f"""
        SELECT COALESCE(kw.cost_center, si.cost_center) AS cc_kode,
               COALESCE(SUM({expr}), 0) AS val
        FROM payment_in_lines pl
        JOIN payment_in_header ph ON ph.kode = pl.header_kode
        LEFT JOIN journal_header jrev
               ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
              AND jrev.reversal_of_kode = ph.journal_kode
              AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
              AND jrev.branch_id = ph.branch_id
        LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
        LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
        WHERE {" AND ".join(clauses)}
        GROUP BY COALESCE(kw.cost_center, si.cost_center)
        """,
        tuple(params),
    ).fetchall()):
        if r["cc_kode"]:
            out[r["cc_kode"]] = int(r["val"] or 0)
    return out


def _calc_project_termin_in(
    c,
    cc_kode: str,
    branch_id: int,
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    end_exclusive: bool = False,
) -> int:
    """Hitung kas masuk termin non-DP dengan cut-off historis & pembalikan lintas periode."""
    return _calc_projects_termin_in_map(
        c,
        branch_id,
        cc_kode=cc_kode,
        start_date=start_date,
        end_date=end_date,
        end_exclusive=end_exclusive,
    ).get(cc_kode, 0)


def _fetch_unpaid_purchase_invoices(
    c,
    branch_id: int,
    *,
    end_date: Optional[str] = None,
) -> Dict[str, dict]:
    """Ambil faktur pembelian belum lunas beserta sisa hutang per cut-off."""
    if end_date:
        pay_sql = """
            SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS paid_sen
            FROM payment_out_lines pl
            JOIN payment_out_header ph ON pl.header_kode = ph.kode
            LEFT JOIN journal_header jrev_po
                   ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
                  AND jrev_po.reversal_of_kode = ph.journal_kode
                  AND jrev_po.is_void = 0 AND COALESCE(jrev_po.is_active, 1) = 1
                  AND jrev_po.branch_id = ph.branch_id
            WHERE ph.branch_id = ?
              AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
              AND substr(ph.tanggal, 1, 10) <= ?
              AND (
                  UPPER(ph.status) = 'POSTED'
                  OR (UPPER(ph.status) = 'VOID' AND jrev_po.kode IS NOT NULL AND substr(jrev_po.tanggal, 1, 10) > ?)
              )
            GROUP BY pl.purchase_invoice_kode
        """
        pi_sql = f"""
            SELECT pi.kode, pi.tanggal, COALESCE(NULLIF(TRIM(pi.cost_center), ''), '') AS header_cc,
                   pi.total, COALESCE(pay.paid_sen, 0) AS paid_sen
            FROM purchase_invoices pi
            LEFT JOIN journal_header jrev_pi
                   ON pi.journal_kode IS NOT NULL AND pi.journal_kode <> ''
                  AND jrev_pi.reversal_of_kode = pi.journal_kode
                  AND jrev_pi.is_void = 0 AND COALESCE(jrev_pi.is_active, 1) = 1
                  AND jrev_pi.branch_id = pi.branch_id
            LEFT JOIN ({pay_sql}) pay ON pay.purchase_invoice_kode = pi.kode
            WHERE pi.branch_id = ?
              AND COALESCE(pi.is_active, 1) = 1
              AND UPPER(COALESCE(pi.status, '')) <> 'DRAFT'
              AND substr(pi.tanggal, 1, 10) <= ?
              AND (
                  UPPER(pi.status) <> 'VOID'
                  OR (jrev_pi.kode IS NOT NULL AND substr(jrev_pi.tanggal, 1, 10) > ?)
              )
        """
        inv_rows = rows(
            c.execute(pi_sql, (branch_id, end_date, end_date, branch_id, end_date, end_date)).fetchall()
        )
    else:
        pay_sql = """
            SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS paid_sen
            FROM payment_out_lines pl
            JOIN payment_out_header ph ON pl.header_kode = ph.kode
            WHERE UPPER(ph.status) = 'POSTED' AND ph.branch_id = ?
            GROUP BY pl.purchase_invoice_kode
        """
        pi_sql = f"""
            SELECT pi.kode, pi.tanggal, COALESCE(NULLIF(TRIM(pi.cost_center), ''), '') AS header_cc,
                   pi.total, COALESCE(pay.paid_sen, 0) AS paid_sen
            FROM purchase_invoices pi
            LEFT JOIN ({pay_sql}) pay ON pay.purchase_invoice_kode = pi.kode
            WHERE pi.branch_id = ?
              AND COALESCE(pi.is_active, 1) = 1
              AND UPPER(COALESCE(pi.status, '')) NOT IN ('LUNAS', 'VOID', 'DRAFT')
        """
        inv_rows = rows(c.execute(pi_sql, (branch_id, branch_id)).fetchall())

    unpaid_invoices: Dict[str, dict] = {}
    for ir in inv_rows:
        inv_total = int(ir["total"] or 0)
        rem = inv_total - int(ir["paid_sen"] or 0)
        if rem > 0:
            unpaid_invoices[ir["kode"]] = {
                "header_cc": ir["header_cc"],
                "tanggal": ir["tanggal"],
                "inv_total": inv_total,
                "rem": rem,
            }
    return unpaid_invoices


def _calc_projects_unpaid_ap(
    c,
    branch_id: int,
    *,
    end_date: Optional[str] = None,
) -> Dict[str, int]:
    """
    Hitung Unpaid AP per proyek (termasuk faktur multi-proyek pada purchase_invoice_lines)
    dengan cut-off historis untuk void faktur pembelian & void payment_out.
    """
    unpaid_invoices = _fetch_unpaid_purchase_invoices(c, branch_id, end_date=end_date)
    if not unpaid_invoices:
        return {}

    inv_codes = list(unpaid_invoices.keys())
    line_rows = []
    for chunk in iter_chunks(inv_codes, 500):
        placeholders = ",".join(["?"] * len(chunk))
        line_rows.extend(
            rows(
                c.execute(
                    f"""
                    SELECT pil.header_kode,
                           pil.id,
                           COALESCE(NULLIF(TRIM(pil.cost_center), ''), '') AS line_cc,
                           pil.nominal,
                           COALESCE(pil.nominal_diskon, 0) AS nominal_diskon,
                           COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
                           COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PB1' THEN pilt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
                           COALESCE(SUM(CASE WHEN UPPER(COALESCE(tr.jenis, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
                    FROM purchase_invoice_lines pil
                    LEFT JOIN purchase_invoice_line_taxes pilt
                           ON pilt.invoice_kode = pil.header_kode AND pilt.line_id = pil.id
                    LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
                    WHERE pil.header_kode IN ({placeholders})
                    GROUP BY pil.header_kode, pil.id, pil.cost_center, pil.nominal, pil.nominal_diskon
                    ORDER BY pil.header_kode ASC, pil.id ASC
                    """,
                    tuple(chunk),
                ).fetchall()
            )
        )

    lines_by_inv: Dict[str, List[dict]] = {}
    for lr in line_rows:
        lines_by_inv.setdefault(lr["header_kode"], []).append(lr)

    ap_by_cc: Dict[str, int] = {}
    for inv_kode, meta in unpaid_invoices.items():
        header_cc = meta["header_cc"]
        unpaid_sen = meta["rem"]
        inv_lines = lines_by_inv.get(inv_kode)
        if not inv_lines:
            if header_cc:
                ap_by_cc[header_cc] = ap_by_cc.get(header_cc, 0) + unpaid_sen
            continue

        weights_by_cc: Dict[str, int] = {}
        for lr in inv_lines:
            eff_cc = lr["line_cc"] or header_cc
            net_sen = int(lr["nominal"] or 0) - int(lr["nominal_diskon"] or 0)
            line_ap = net_sen + int(lr["ppn_sen"] or 0) + int(lr["pb1_sen"] or 0) - int(lr["pph_sen"] or 0)
            weight = line_ap if line_ap > 0 else max(0, net_sen)
            weights_by_cc[eff_cc] = weights_by_cc.get(eff_cc, 0) + weight

        total_weight = sum(weights_by_cc.values())
        if total_weight <= 0:
            if header_cc:
                ap_by_cc[header_cc] = ap_by_cc.get(header_cc, 0) + unpaid_sen
            continue

        cc_keys = list(weights_by_cc.keys())
        distributed = 0
        for idx, cc_k in enumerate(cc_keys):
            if idx == len(cc_keys) - 1:
                share = unpaid_sen - distributed
            else:
                share = (unpaid_sen * weights_by_cc[cc_k]) // total_weight
                distributed += share
            if cc_k and share > 0:
                ap_by_cc[cc_k] = ap_by_cc.get(cc_k, 0) + share

    return ap_by_cc


def _calc_projects_unpaid_ap_expense(
    c,
    branch_id: int,
    *,
    end_date: Optional[str] = None,
) -> Dict[str, int]:
    """
    Hitung porsi beban Laba Rugi (PL) yang belum dibayar pada AP per proyek (tanpa PPN Masukan PKP),
    selaras 1:1 dengan total_incurred GL untuk kalkulasi kas_keluar_riil.
    """
    unpaid_invoices = _fetch_unpaid_purchase_invoices(c, branch_id, end_date=end_date)
    if not unpaid_invoices:
        return {}

    inv_codes = list(unpaid_invoices.keys())
    line_rows = []
    for chunk in iter_chunks(inv_codes, 500):
        placeholders = ",".join(["?"] * len(chunk))
        line_rows.extend(
            rows(
                c.execute(
                    f"""
                    SELECT pil.header_kode,
                           pil.id,
                           COALESCE(NULLIF(TRIM(pil.cost_center), ''), '') AS line_cc,
                           pil.nominal,
                           COALESCE(pil.nominal_diskon, 0) AS nominal_diskon,
                           COALESCE(cat.report_type, '') AS report_type
                    FROM purchase_invoice_lines pil
                    JOIN coa ON coa.kode = pil.coa_kode
                    JOIN coa_categories cat ON cat.id = coa.category_id
                    WHERE pil.header_kode IN ({placeholders})
                      AND pil.branch_id = ?
                    ORDER BY pil.header_kode ASC, pil.id ASC
                    """,
                    tuple(list(chunk) + [branch_id]),
                ).fetchall()
            )
        )

    taxes_by_line: Dict[tuple[str, int], dict] = {}
    for chunk in iter_chunks(inv_codes, 500):
        placeholders = ",".join(["?"] * len(chunk))
        for tr_row in rows(
            c.execute(
                f"""
                SELECT pilt.invoice_kode, pilt.line_id, pilt.tax_nominal, tr.jenis
                FROM purchase_invoice_line_taxes pilt
                LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
                WHERE pilt.invoice_kode IN ({placeholders})
                """,
                tuple(chunk),
            ).fetchall()
        ):
            nature = classify_commercial_tax_nature(tr_row.get("jenis"))
            bucket = taxes_by_line.setdefault((tr_row["invoice_kode"], int(tr_row["line_id"])), {"PPN": 0, "PB1": 0})
            if nature in ("PPN", "PB1"):
                bucket[nature] += int(tr_row["tax_nominal"] or 0)

    lines_by_inv: Dict[str, List[dict]] = {}
    for lr in line_rows:
        lines_by_inv.setdefault(lr["header_kode"], []).append(lr)

    pkp_cache: Dict[str, bool] = {}
    exp_by_cc: Dict[str, int] = {}

    for inv_kode, meta in unpaid_invoices.items():
        tgl = meta["tanggal"]
        if tgl not in pkp_cache:
            pkp_cache[tgl] = is_pkp_effective_for_date(c, tgl)
        company_is_pkp = pkp_cache[tgl]

        header_cc = meta["header_cc"]
        inv_total = meta["inv_total"]
        rem = meta["rem"]

        pl_lines = [
            lr for lr in lines_by_inv.get(inv_kode, [])
            if (lr.get("report_type") or "").upper() == "PL"
        ]
        if not pl_lines:
            continue

        line_entries: List[tuple[str, int]] = []
        for lr in pl_lines:
            eff_cc = lr["line_cc"] or header_cc
            tax_info = taxes_by_line.get((inv_kode, int(lr["id"])), {})
            ppn_sen = int(tax_info.get("PPN", 0))
            pb1_sen = int(tax_info.get("PB1", 0))
            line_exp = (int(lr["nominal"] or 0) - int(lr["nominal_diskon"] or 0)) + pb1_sen + (0 if company_is_pkp else ppn_sen)
            line_entries.append((eff_cc, line_exp))

        if rem >= inv_total or inv_total <= 0:
            for eff_cc, line_exp in line_entries:
                if eff_cc:
                    exp_by_cc[eff_cc] = exp_by_cc.get(eff_cc, 0) + line_exp
        else:
            total_exp_inv = sum(le for _, le in line_entries)
            target_unpaid_exp = (total_exp_inv * rem) // inv_total
            distributed = 0
            for idx, (eff_cc, line_exp) in enumerate(line_entries):
                if idx == len(line_entries) - 1:
                    unpaid_exp = target_unpaid_exp - distributed
                else:
                    unpaid_exp = (line_exp * rem) // inv_total
                    distributed += unpaid_exp
                if eff_cc:
                    exp_by_cc[eff_cc] = exp_by_cc.get(eff_cc, 0) + unpaid_exp

    return exp_by_cc


@router.get("/api/reports/project-cash-absorption")
def rep_project_cash_absorption(
    cost_center: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    cc_filter = cost_center if (cost_center and isinstance(cost_center, str)) else None
    with db() as c:
        branch_id = get_current_branch_id(c)
        open_dp_by_project = _allocate_open_dp_by_project(c, branch_id)
        forfeited_dp_by_project = _calc_projects_dp_forfeited(c, branch_id)
        unpaid_ap_by_project = _calc_projects_unpaid_ap(c, branch_id)
        unpaid_ap_expense_by_project = _calc_projects_unpaid_ap_expense(c, branch_id)
        jh_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date="0001-01-01",
            end_date="9999-12-31",
            alias="jh",
        )
        jh_params = list(jh_filter.params)

        if cc_filter:
            cc_query = "SELECT kode, nama, nilai_kontrak, customer_kode FROM cost_centers WHERE kode=? AND is_active=1 AND branch_id=?"
            projects_db = c.execute(cc_query, (cc_filter, branch_id)).fetchall()
        else:
            cc_query = "SELECT kode, nama, nilai_kontrak, customer_kode FROM cost_centers WHERE is_active=1 AND branch_id=? ORDER BY kode LIMIT ? OFFSET ?"
            projects_db = c.execute(cc_query, (branch_id, limit, offset)).fetchall()

        dp_applied_map = _calc_projects_dp_applied_map(c, branch_id, cc_kode=cc_filter)
        termin_in_map = _calc_projects_termin_in_map(c, branch_id, cc_kode=cc_filter)
        upah_accounts = {
            u.strip()
            for u in (
                get_setting(c, "akun_tk_langsung", ""),
                get_setting(c, "akun_tk_borongan", ""),
            )
            if (u or "").strip()
        }

        cc_kodes = [p["kode"] for p in projects_db if p["kode"]]
        gl_rev_map: Dict[str, int] = {}
        jnls_by_cc: Dict[str, List[dict]] = {}
        for chunk in iter_chunks(cc_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            gl_rev_query = f"""
                SELECT jl.cost_center, COALESCE(SUM(jl.kredit - jl.debit), 0) as val
                FROM journal_lines jl
                JOIN journal_header jh ON jh.kode = jl.header_kode
                JOIN coa c ON c.kode = jl.coa_kode
                JOIN coa_categories cat ON cat.id = c.category_id
                WHERE jl.cost_center IN ({ph})
                  AND {jh_filter.sql}
                  AND jl.branch_id = ?
                  AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
                  AND (c.anchor_1 IN ('ROLE_REVENUE_MAIN', 'ROLE_REVENUE_OTHER')
                       OR (cat.report_type = 'PL' AND cat.normal_balance = 'K'))
                GROUP BY jl.cost_center
            """
            for gr in c.execute(gl_rev_query, tuple(chunk + jh_params + [branch_id])).fetchall():
                gl_rev_map[gr["cost_center"]] = int(gr["val"] or 0)

            jnl_query = f"""
                SELECT jl.cost_center, jl.coa_kode, coa.nama as coa_nama,
                       COALESCE(coa.anchor_1, cat.anchor_1, '') as anchor_1,
                       COALESCE(coa.anchor_2, cat.anchor_2, '') as anchor_2,
                       COALESCE(cat.kode, '') as cat_kode,
                       cat.nama as cat_nama,
                       SUM(jl.debit) as d, SUM(jl.kredit) as k
                FROM journal_lines jl
                JOIN journal_header jh ON jh.kode = jl.header_kode
                JOIN coa ON coa.kode = jl.coa_kode
                JOIN coa_categories cat ON cat.id = coa.category_id
                WHERE jl.cost_center IN ({ph})
                  AND {jh_filter.sql}
                  AND jl.branch_id = ?
                  AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
                  AND (coa.anchor_1 IN ('ROLE_COGS', 'ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
                       OR (cat.normal_balance = 'D' AND cat.report_type = 'PL'))
                GROUP BY jl.cost_center, jl.coa_kode
            """
            for jr in c.execute(jnl_query, tuple(chunk + jh_params + [branch_id])).fetchall():
                jnls_by_cc.setdefault(jr["cost_center"], []).append(jr)

        results = []
        for p in projects_db:
            cc_kode = p["kode"]
            cc_nama = p["nama"]

            # ── 1. Total Kas Masuk Proyek Riil (DP Terpakai + DP Terbuka + Forfeit + Termin) ──
            dp_applied = dp_applied_map.get(cc_kode, 0)
            dp_open = open_dp_by_project.get(cc_kode, 0)
            dp_forfeited = forfeited_dp_by_project.get(cc_kode, 0)
            termin_in = termin_in_map.get(cc_kode, 0)

            # Pendapatan akrual GL (hanya referensi pembukuan; tidak menggelembungkan kas riil)
            gl_rev_in = gl_rev_map.get(cc_kode, 0)

            # Total Kas Masuk Riil Proyek (tanpa heuristik akrual max(..., gl_rev_in))
            kas_masuk_sen = dp_applied + dp_open + dp_forfeited + termin_in
            
            # ── 2. Total Incurred Expense (4 Pilar Lapangan Berbasis Taksonomi) ──
            jnls = jnls_by_cc.get(cc_kode, [])
            bahan_sen, upah_sen, subkon_sen, ops_sen, total_incurred_sen = (
                _sum_direct_cost_pillars(jnls, upah_accounts)
            )
            
            # ── 3. Tagihan Vendor Tempo (Unpaid AP — termasuk multi-proyek per baris) ─
            unpaid_ap_sen = unpaid_ap_by_project.get(cc_kode, 0)
            unpaid_ap_expense_sen = unpaid_ap_expense_by_project.get(cc_kode, 0)
            
            # ── 4. Kalkulasi Sisa Kas & Penyerapan ─────────────────────────────────
            kas_keluar_riil_sen = total_incurred_sen - unpaid_ap_expense_sen
            sisa_kas_bebas_sen = kas_masuk_sen - total_incurred_sen
            sisa_kas_murni_sen = kas_masuk_sen - kas_keluar_riil_sen
            
            penyerapan_incurred = (total_incurred_sen / kas_masuk_sen) if kas_masuk_sen > 0 else 0
            penyerapan_murni = (kas_keluar_riil_sen / kas_masuk_sen) if kas_masuk_sen > 0 else 0
            
            results.append({
                "cost_center": cc_kode,
                "nama": cc_nama,
                "dp_applied": float(from_sen(dp_applied)),
                "dp_open": float(from_sen(dp_open)),
                "dp_forfeited": float(from_sen(dp_forfeited)),
                "termin_in": float(from_sen(termin_in)),
                "gl_revenue_accrued": float(from_sen(gl_rev_in)),
                "kas_masuk": float(from_sen(kas_masuk_sen)),
                "incurred_bahan": float(from_sen(bahan_sen)),
                "incurred_upah": float(from_sen(upah_sen)),
                "incurred_subkon": float(from_sen(subkon_sen)),
                "incurred_ops": float(from_sen(ops_sen)),
                "total_incurred": float(from_sen(total_incurred_sen)),
                "unpaid_ap": float(from_sen(unpaid_ap_sen)),
                "unpaid_ap_expense": float(from_sen(unpaid_ap_expense_sen)),
                "kas_keluar_riil": float(from_sen(kas_keluar_riil_sen)),
                "sisa_kas_bebas": float(from_sen(sisa_kas_bebas_sen)),
                "sisa_kas_murni": float(from_sen(sisa_kas_murni_sen)),
                "penyerapan_incurred": float(penyerapan_incurred),
                "penyerapan_murni": float(penyerapan_murni),
                "is_deficit": sisa_kas_bebas_sen < 0,
                "talangan_internal": float(from_sen(abs(sisa_kas_bebas_sen))) if sisa_kas_bebas_sen < 0 else 0
            })
            
        return {"ok": True, "projects": results}
