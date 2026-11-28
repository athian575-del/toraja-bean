# routes/executive_project_cash_api.py
# ─────────────────────────────────────────────────────────────────────────────
# REP-13: Executive Cash & Margin Cockpit (CEO Project Cash Report)
# Laporan Eksekutif Laba Kas & Penyerapan Beban Proyek
# Mendukung Akumulasi Saldo Kas Awal Bawaan Bulan Lalu (Prior Cash Roll-forward)
# ─────────────────────────────────────────────────────────────────────────────

from datetime import datetime
import calendar
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query
from fastapi.params import Param
from core.db_adapter import db, rows
from core.money import from_sen
from core.settings import get_current_branch_id, get_setting
from core.utils import iter_chunks
from gl_engine.policy import build_report_filter
from routes.project_cash_absorption_api import (
    _allocate_open_dp_by_project,
    _calc_projects_dp_forfeited,
    _calc_projects_dp_cash_in_period,
    _calc_projects_dp_applied_map,
    _calc_projects_termin_in_map,
    _calc_projects_unpaid_ap,
    _calc_projects_unpaid_ap_expense,
    _sum_direct_cost_pillars,
)

router = APIRouter()

_PAYROLL_OFFICE_EXPENSE_SETTING_KEYS = (
    "akun_gaji",
    "akun_beban_pph21",
    "akun_beban_bpjs_kes",
    "akun_beban_bpjs_tk_jht",
    "akun_beban_bpjs_tk_jp",
    "akun_beban_bpjs_tk_jkk",
    "akun_beban_bpjs_tk_jkm",
)


def _classify_unassigned_pl_expenses(
    raw_rows: List[dict],
    gaji_kantor_accounts: set[str],
) -> tuple[int, int, int]:
    """Pisahkan beban PL tanpa cost_center menjadi (pool_gaji_sen, pool_ops_sen, unallocated_cogs_sen)."""
    pool_gaji_sen = 0
    pool_ops_sen = 0
    unallocated_cogs_sen = 0
    for r in raw_rows:
        net_deb = int(r["total_debit"] or 0) - int(r["total_kredit"] or 0)
        if net_deb == 0:
            continue
        a1 = (r.get("anchor_1") or "").strip().upper()
        a2 = (r.get("anchor_2") or "").strip().upper()
        coa_k = (r.get("coa_kode") or "").strip()
        if a1 == "ROLE_COGS" and a2 not in ("PILAR_OPS", "OPS", "PILAR_GAJI_KANTOR"):
            unallocated_cogs_sen += net_deb
        elif a2 == "PILAR_GAJI_KANTOR" or coa_k in gaji_kantor_accounts:
            pool_gaji_sen += net_deb
        else:
            pool_ops_sen += net_deb
    return pool_gaji_sen, pool_ops_sen, unallocated_cogs_sen


def _allocate_pool_exact_sen(
    pool_sen: int,
    weights: list[int],
    active_flags: Optional[list[bool]] = None,
) -> list[int]:
    """Distribusikan pool_sen (positif, nol, atau negatif) secara integer sen eksak tanpa rounding drift."""
    n = len(weights)
    if n == 0:
        return []
    clean_weights = [max(0, int(w or 0)) for w in weights]
    eligible = [i for i, w in enumerate(clean_weights) if w > 0]
    if not eligible:
        flags = active_flags if active_flags is not None else [True] * n
        eligible = [i for i, ok in enumerate(flags) if ok]
        if not eligible:
            eligible = list(range(n))
        eff_weights = [1 if i in eligible else 0 for i in range(n)]
    else:
        eff_weights = clean_weights

    total_weight = sum(eff_weights[i] for i in eligible)
    out = [0] * n
    if pool_sen == 0 or total_weight == 0:
        return out

    sign = -1 if pool_sen < 0 else 1
    abs_pool = abs(int(pool_sen))
    distributed = 0
    last_idx = eligible[-1]
    for idx in eligible:
        if idx == last_idx:
            share = abs_pool - distributed
        else:
            share = (abs_pool * eff_weights[idx]) // total_weight
            distributed += share
        out[idx] = sign * share
    return out


@router.get("/api/reports/executive-project-cash")
def rep_executive_project_cash(
    mode: Optional[str] = Query("all", description="all (kumulatif) atau monthly (bulanan)"),
    year: Optional[str] = Query(None, description="Tahun YYYY jika mode monthly"),
    month: Optional[str] = Query(None, description="Bulan 1-12 jika mode monthly"),
    customer_kode: Optional[str] = Query(None, description="Filter kode client"),
    cost_center: Optional[str] = Query(None, description="Filter kode proyek"),
):
    mode = mode.default if isinstance(mode, Param) else mode
    year = year.default if isinstance(year, Param) else year
    month = month.default if isinstance(month, Param) else month
    customer_kode = customer_kode.default if isinstance(customer_kode, Param) else customer_kode
    cost_center = cost_center.default if isinstance(cost_center, Param) else cost_center

    mode_norm = (mode or "all").strip().lower()
    if mode_norm not in ("all", "monthly"):
        raise HTTPException(status_code=400, detail="Parameter mode harus 'all' atau 'monthly'.")

    with db() as c:
        branch_id = get_current_branch_id(c)
        
        # ── 1. Validasi & Penentuan Rentang Waktu ─────────────────────────────
        is_monthly = (mode_norm == "monthly")
        start_date = None
        end_date = None
        y_int = datetime.now().year
        m_int = datetime.now().month
        
        if is_monthly:
            if year is not None and str(year).strip() != "":
                try:
                    y_int = int(year)
                except (TypeError, ValueError):
                    raise HTTPException(status_code=400, detail="Parameter year harus berupa angka tahun yang valid.")
                if y_int < 1900 or y_int > 9999:
                    raise HTTPException(status_code=400, detail="Parameter year harus antara 1900 dan 9999.")
            if month is not None and str(month).strip() != "":
                try:
                    m_int = int(month)
                except (TypeError, ValueError):
                    raise HTTPException(status_code=400, detail="Parameter month harus berupa angka bulan 1-12.")
                if m_int < 1 or m_int > 12:
                    raise HTTPException(status_code=400, detail="Parameter month harus antara 1 dan 12.")
            start_date = f"{y_int:04d}-{m_int:02d}-01"
            last_day = calendar.monthrange(y_int, m_int)[1]
            end_date = f"{y_int:04d}-{m_int:02d}-{last_day:02d}"

        # ── 2. Ambil Seluruh Master Cost Center Cabang (Portofolio Penuh) ─────
        # Filter customer_kode / cost_center diterapkan setelah alokasi overhead portofolio selesai
        cc_query = """
            SELECT cc.kode, cc.nama, cc.status, cc.nilai_kontrak, cc.customer_kode,
                   COALESCE(cu.nama, 'Tanpa Client') AS customer_nama
            FROM cost_centers cc
            LEFT JOIN customers cu ON cc.customer_kode = cu.kode
            WHERE cc.is_active = 1 AND cc.branch_id = ?
            ORDER BY COALESCE(cu.nama, ''), cc.kode ASC
        """
        raw_projects = rows(c.execute(cc_query, (branch_id,)).fetchall())

        # ── 3. Pool Biaya Umum / Overhead Kantor (cost_center IS NULL) ────────
        # A. Pool Bulan Berjalan (Current Month Pool)
        curr_s_date = start_date if (is_monthly and start_date and end_date) else "0001-01-01"
        curr_e_date = end_date if (is_monthly and start_date and end_date) else "9999-12-31"
        curr_jf = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=curr_s_date,
            end_date=curr_e_date,
            alias="jh",
        )
        curr_jf_params = list(curr_jf.params)

        prior_jf = None
        prior_jf_params = []
        if is_monthly and start_date:
            prior_jf = build_report_filter(
                "journal_header",
                branch_id=branch_id,
                start_date="0001-01-01",
                end_date=start_date,
                alias="jh",
                end_exclusive=True,
            )
            prior_jf_params = list(prior_jf.params)

        gaji_kantor_accounts = {
            val.strip()
            for key in _PAYROLL_OFFICE_EXPENSE_SETTING_KEYS
            for val in (get_setting(c, key, ""),)
            if (val or "").strip()
        }

        ovh_curr_query = f"""
            SELECT jl.coa_kode,
                   COALESCE(coa.anchor_1, cat.anchor_1, '') AS anchor_1,
                   COALESCE(coa.anchor_2, cat.anchor_2, '') AS anchor_2,
                   SUM(jl.debit) AS total_debit,
                   SUM(jl.kredit) AS total_kredit
            FROM journal_lines jl
            JOIN journal_header jh ON jh.kode = jl.header_kode
            JOIN coa ON coa.kode = jl.coa_kode
            JOIN coa_categories cat ON cat.id = coa.category_id
            WHERE (jl.cost_center IS NULL OR jl.cost_center = '')
              AND {curr_jf.sql}
              AND jl.branch_id = ?
              AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
              AND cat.report_type = 'PL'
              AND cat.normal_balance = 'D'
            GROUP BY jl.coa_kode, COALESCE(coa.anchor_1, cat.anchor_1, ''), COALESCE(coa.anchor_2, cat.anchor_2, '')
        """
        raw_ovh_curr = rows(c.execute(ovh_curr_query, tuple(curr_jf_params + [branch_id])).fetchall())
        pool_gaji_curr_sen, pool_ops_curr_sen, unallocated_cogs_curr_sen = (
            _classify_unassigned_pl_expenses(raw_ovh_curr, gaji_kantor_accounts)
        )
        total_pool_ovh_curr_sen = pool_gaji_curr_sen + pool_ops_curr_sen

        # B. Pool Periode Sebelumnya (Prior Months Pool jika mode monthly)
        pool_gaji_prior_sen = 0
        pool_ops_prior_sen = 0
        unallocated_cogs_prior_sen = 0
        total_pool_ovh_prior_sen = 0
        if is_monthly and start_date and prior_jf is not None:
            ovh_prior_q = f"""
                SELECT jl.coa_kode,
                       COALESCE(coa.anchor_1, cat.anchor_1, '') AS anchor_1,
                       COALESCE(coa.anchor_2, cat.anchor_2, '') AS anchor_2,
                       SUM(jl.debit) AS total_debit,
                       SUM(jl.kredit) AS total_kredit
                FROM journal_lines jl
                JOIN journal_header jh ON jh.kode = jl.header_kode
                JOIN coa ON coa.kode = jl.coa_kode
                JOIN coa_categories cat ON cat.id = coa.category_id
                WHERE (jl.cost_center IS NULL OR jl.cost_center = '')
                  AND {prior_jf.sql}
                  AND jl.branch_id = ?
                  AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
                  AND cat.report_type = 'PL'
                  AND cat.normal_balance = 'D'
                GROUP BY jl.coa_kode, COALESCE(coa.anchor_1, cat.anchor_1, ''), COALESCE(coa.anchor_2, cat.anchor_2, '')
            """
            raw_ovh_prior = rows(c.execute(ovh_prior_q, tuple(prior_jf_params + [branch_id])).fetchall())
            pool_gaji_prior_sen, pool_ops_prior_sen, unallocated_cogs_prior_sen = (
                _classify_unassigned_pl_expenses(raw_ovh_prior, gaji_kantor_accounts)
            )
            total_pool_ovh_prior_sen = pool_gaji_prior_sen + pool_ops_prior_sen

        # ── 4. Iterasi Per Proyek: Hitung Kas Masuk & Biaya Fisik ─────────────
        open_dp_prior_map = (
            _allocate_open_dp_by_project(
                c,
                branch_id,
                start_date="0001-01-01",
                end_date=start_date,
                end_exclusive=True,
            )
            if (is_monthly and start_date)
            else {}
        )
        forfeited_dp_prior_map = (
            _calc_projects_dp_forfeited(
                c,
                branch_id,
                start_date="0001-01-01",
                end_date=start_date,
                end_exclusive=True,
            )
            if (is_monthly and start_date)
            else {}
        )
        open_dp_curr_map = (
            _allocate_open_dp_by_project(
                c,
                branch_id,
                start_date=start_date,
                end_date=end_date,
            )
            if (is_monthly and start_date and end_date)
            else _allocate_open_dp_by_project(c, branch_id)
        )
        forfeited_dp_curr_map = (
            _calc_projects_dp_forfeited(
                c,
                branch_id,
                start_date=start_date,
                end_date=end_date,
            )
            if (is_monthly and start_date and end_date)
            else _calc_projects_dp_forfeited(c, branch_id)
        )
        dp_cash_curr_map = (
            _calc_projects_dp_cash_in_period(
                c,
                branch_id,
                start_date=start_date,
                end_date=end_date,
            )
            if (is_monthly and start_date and end_date)
            else {}
        )
        unpaid_ap_map = _calc_projects_unpaid_ap(
            c,
            branch_id,
            end_date=end_date if (is_monthly and end_date) else None,
        )
        unpaid_ap_expense_map = _calc_projects_unpaid_ap_expense(
            c,
            branch_id,
            end_date=end_date if (is_monthly and end_date) else None,
        )

        cc_filter = cost_center.strip() if (cost_center and isinstance(cost_center, str) and cost_center.strip()) else None
        inflow_s = start_date if (is_monthly and start_date and end_date) else None
        inflow_e = end_date if (is_monthly and start_date and end_date) else None

        dp_app_prior_map = (
            _calc_projects_dp_applied_map(
                c,
                branch_id,
                cc_kode=cc_filter,
                start_date="0001-01-01",
                end_date=start_date,
                end_exclusive=True,
            )
            if (is_monthly and start_date)
            else {}
        )
        termin_prior_map = (
            _calc_projects_termin_in_map(
                c,
                branch_id,
                cc_kode=cc_filter,
                start_date="0001-01-01",
                end_date=start_date,
                end_exclusive=True,
            )
            if (is_monthly and start_date)
            else {}
        )
        dp_app_curr_map = _calc_projects_dp_applied_map(
            c,
            branch_id,
            cc_kode=cc_filter,
            start_date=inflow_s,
            end_date=inflow_e,
        )
        termin_curr_map = _calc_projects_termin_in_map(
            c,
            branch_id,
            cc_kode=cc_filter,
            start_date=inflow_s,
            end_date=inflow_e,
        )
        upah_accounts = {
            u.strip()
            for u in (
                get_setting(c, "akun_tk_langsung", ""),
                get_setting(c, "akun_tk_borongan", ""),
            )
            if (u or "").strip()
        }

        cc_kodes = [p["kode"] for p in raw_projects if p.get("kode")]
        raw_dirs_prior_by_cc: Dict[str, List[dict]] = {}
        raw_dirs_curr_by_cc: Dict[str, List[dict]] = {}
        for chunk in iter_chunks(cc_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            if is_monthly and start_date and prior_jf is not None:
                dir_p_q = f"""
                    SELECT jl.cost_center, jl.coa_kode, coa.nama as coa_nama,
                           COALESCE(coa.anchor_1, cat.anchor_1, '') as anchor_1,
                           COALESCE(coa.anchor_2, cat.anchor_2, '') as anchor_2,
                           COALESCE(cat.kode, '') as cat_kode,
                           SUM(jl.debit) as d, SUM(jl.kredit) as k
                    FROM journal_lines jl
                    JOIN journal_header jh ON jh.kode = jl.header_kode
                    JOIN coa ON coa.kode = jl.coa_kode
                    JOIN coa_categories cat ON cat.id = coa.category_id
                    WHERE jl.cost_center IN ({ph})
                      AND {prior_jf.sql}
                      AND jl.branch_id = ?
                      AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
                      AND (coa.anchor_1 IN ('ROLE_COGS', 'ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
                           OR (cat.normal_balance = 'D' AND cat.report_type = 'PL'))
                    GROUP BY jl.cost_center, jl.coa_kode
                """
                for dr in rows(c.execute(dir_p_q, tuple(chunk + prior_jf_params + [branch_id])).fetchall()):
                    raw_dirs_prior_by_cc.setdefault(dr["cost_center"], []).append(dr)

            dir_curr_q = f"""
                SELECT jl.cost_center, jl.coa_kode, coa.nama as coa_nama,
                       COALESCE(coa.anchor_1, cat.anchor_1, '') as anchor_1,
                       COALESCE(coa.anchor_2, cat.anchor_2, '') as anchor_2,
                       COALESCE(cat.kode, '') as cat_kode,
                       SUM(jl.debit) as d, SUM(jl.kredit) as k
                FROM journal_lines jl
                JOIN journal_header jh ON jh.kode = jl.header_kode
                JOIN coa ON coa.kode = jl.coa_kode
                JOIN coa_categories cat ON cat.id = coa.category_id
                WHERE jl.cost_center IN ({ph})
                  AND {curr_jf.sql}
                  AND jl.branch_id = ?
                  AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
                  AND (coa.anchor_1 IN ('ROLE_COGS', 'ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
                       OR (cat.normal_balance = 'D' AND cat.report_type = 'PL'))
                GROUP BY jl.cost_center, jl.coa_kode
            """
            for dr in rows(c.execute(dir_curr_q, tuple(chunk + curr_jf_params + [branch_id])).fetchall()):
                raw_dirs_curr_by_cc.setdefault(dr["cost_center"], []).append(dr)

        project_raw_metrics = []
        total_direct_curr_all_sen = 0
        total_direct_curr_all_sen_signed = 0
        total_direct_prior_all_sen = 0

        for p in raw_projects:
            cc_kode = p["kode"]
            cc_nama = p["nama"]
            cc_cust_kode = p["customer_kode"] or ""
            cc_cust_nama = p["customer_nama"] or "Tanpa Client"
            cc_kontrak_sen = int(p["nilai_kontrak"] or 0)

            # --- A. KAS MASUK PERIODE SEBELUMNYA (PRIOR INFLOW jika monthly) ---
            prior_kas_masuk_sen = 0
            if is_monthly and start_date:
                prior_dp_app = dp_app_prior_map.get(cc_kode, 0)
                prior_dp_open = open_dp_prior_map.get(cc_kode, 0)
                prior_dp_forfeited = forfeited_dp_prior_map.get(cc_kode, 0)
                prior_termin = termin_prior_map.get(cc_kode, 0)
                prior_kas_masuk_sen = prior_dp_app + prior_dp_open + prior_dp_forfeited + prior_termin

            # --- B. KAS MASUK BULAN BERJALAN (CURRENT INFLOW) ---
            curr_dp_app_sen = dp_app_curr_map.get(cc_kode, 0)
            curr_dp_open_sen = open_dp_curr_map.get(cc_kode, 0)
            curr_dp_forfeited_sen = forfeited_dp_curr_map.get(cc_kode, 0)
            curr_termin_sen = termin_curr_map.get(cc_kode, 0)
            if is_monthly:
                # Hindari double count: DP bulan lalu yang baru diamortisasi di bulan ini tidak menambah kas masuk baru
                curr_kas_masuk_sen = dp_cash_curr_map.get(cc_kode, 0) + curr_termin_sen
            else:
                curr_kas_masuk_sen = curr_dp_app_sen + curr_dp_open_sen + curr_dp_forfeited_sen + curr_termin_sen

            # --- C. BIAYA LANGSUNG PRIOR (SEBELUM START_DATE) ---
            prior_bahan_sen = 0
            prior_upah_sen = 0
            prior_subkon_sen = 0
            prior_ops_sen = 0
            prior_direct_sen = 0
            if is_monthly and start_date and prior_jf is not None:
                raw_dirs_prior = raw_dirs_prior_by_cc.get(cc_kode, [])
                prior_bahan_sen, prior_upah_sen, prior_subkon_sen, prior_ops_sen, prior_direct_sen = (
                    _sum_direct_cost_pillars(raw_dirs_prior, upah_accounts)
                )
                total_direct_prior_all_sen += max(0, prior_direct_sen)

            # --- D. BIAYA LANGSUNG BULAN BERJALAN (CURRENT DIRECT COSTS) ---
            raw_dirs_curr = raw_dirs_curr_by_cc.get(cc_kode, [])
            curr_bahan_sen, curr_upah_sen, curr_subkon_sen, curr_ops_sen, curr_total_direct_sen = (
                _sum_direct_cost_pillars(raw_dirs_curr, upah_accounts)
            )
            total_direct_curr_all_sen += max(0, curr_total_direct_sen)
            total_direct_curr_all_sen_signed += curr_total_direct_sen

            # --- E. HUTANG VENDOR TEMPO (UNPAID AP) SESUAI CUT-OFF & MULTI-PROYEK ---
            unpaid_ap_sen = unpaid_ap_map.get(cc_kode, 0)
            unpaid_ap_expense_sen = unpaid_ap_expense_map.get(cc_kode, 0)

            project_raw_metrics.append({
                "cost_center": cc_kode,
                "nama": cc_nama,
                "status": p["status"] or "Aktif",
                "customer_kode": cc_cust_kode,
                "customer_nama": cc_cust_nama,
                "nilai_kontrak_sen": cc_kontrak_sen,
                
                # Prior Metrics
                "prior_kas_masuk_sen": prior_kas_masuk_sen,
                "prior_bahan_sen": prior_bahan_sen,
                "prior_upah_sen": prior_upah_sen,
                "prior_subkon_sen": prior_subkon_sen,
                "prior_ops_sen": prior_ops_sen,
                "prior_direct_sen": prior_direct_sen,

                # Current Metrics
                "curr_kas_masuk_sen": curr_kas_masuk_sen,
                "curr_dp_open_sen": curr_dp_open_sen,
                "curr_dp_applied_sen": curr_dp_app_sen,
                "curr_dp_forfeited_sen": curr_dp_forfeited_sen,
                "curr_termin_sen": curr_termin_sen,
                "curr_bahan_sen": curr_bahan_sen,
                "curr_upah_sen": curr_upah_sen,
                "curr_subkon_sen": curr_subkon_sen,
                "curr_ops_sen": curr_ops_sen,
                "curr_total_direct_sen": curr_total_direct_sen,
                "unpaid_ap_sen": unpaid_ap_sen,
                "unpaid_ap_expense_sen": unpaid_ap_expense_sen,
            })

        # ── 5. Alokasi Beban Kantor & Perhitungan Saldo Bawaan ────────────────
        active_flags = [p["status"] == "Aktif" for p in project_raw_metrics]
        curr_weights = [max(0, p["curr_total_direct_sen"]) for p in project_raw_metrics]
        ovh_gaji_alloc = _allocate_pool_exact_sen(pool_gaji_curr_sen, curr_weights, active_flags=active_flags)
        ovh_ops_alloc = _allocate_pool_exact_sen(pool_ops_curr_sen, curr_weights, active_flags=active_flags)

        if is_monthly:
            prior_weights = [max(0, p["prior_direct_sen"]) for p in project_raw_metrics]
            ovh_prior_alloc = _allocate_pool_exact_sen(total_pool_ovh_prior_sen, prior_weights, active_flags=active_flags)
        else:
            ovh_prior_alloc = [0] * len(project_raw_metrics)

        all_final_projects = []
        proj_sen_by_cc: Dict[str, Dict[str, int]] = {}
        for idx, p in enumerate(project_raw_metrics):
            curr_direct = p["curr_total_direct_sen"]
            prior_direct = p["prior_direct_sen"]

            ovh_gaji_curr_sen = ovh_gaji_alloc[idx]
            ovh_ops_curr_sen = ovh_ops_alloc[idx]
            total_ovh_curr_sen = ovh_gaji_curr_sen + ovh_ops_curr_sen
            ovh_prior_sen = ovh_prior_alloc[idx] if is_monthly else 0

            # ── PERHITUNGAN SALDO BAWAAN (PRIOR CASH ROLL-FORWARD) ──
            if is_monthly:
                total_biaya_prior_sen = prior_direct + ovh_prior_sen
                saldo_bawaan_sen = p["prior_kas_masuk_sen"] - total_biaya_prior_sen
                kas_tersedia_sen = saldo_bawaan_sen + p["curr_kas_masuk_sen"]
            else:
                total_biaya_prior_sen = 0
                ovh_prior_sen = 0
                saldo_bawaan_sen = 0
                kas_tersedia_sen = p["curr_kas_masuk_sen"]

            # Margin Tier 2 (Kemampuan Proyek Menghidupi Fisik)
            margin_tier2_sen = kas_tersedia_sen - curr_direct

            # Saldo Nett Tier 3 (Setelah Menyerap Beban Kantor Bulan Ini)
            saldo_nett_sen = margin_tier2_sen - total_ovh_curr_sen

            # Sisa Kas Bebas (unpaid_ap_expense adalah porsi beban PL belum dibayar s/d end_date)
            kas_keluar_riil_sen = (prior_direct + curr_direct) - p["unpaid_ap_expense_sen"]
            sisa_kas_bebas_sen = saldo_nett_sen
            sisa_kas_murni_sen = saldo_nett_sen + p["unpaid_ap_expense_sen"]
            is_deficit = (sisa_kas_bebas_sen < 0)

            proj_sen_by_cc[p["cost_center"]] = {
                "nilai_kontrak_sen": p["nilai_kontrak_sen"],
                "saldo_bawaan_sen": saldo_bawaan_sen,
                "prior_kas_masuk_sen": p["prior_kas_masuk_sen"],
                "prior_bahan_sen": p["prior_bahan_sen"],
                "prior_upah_sen": p["prior_upah_sen"],
                "prior_subkon_sen": p["prior_subkon_sen"],
                "prior_ops_sen": p["prior_ops_sen"],
                "prior_total_direct_sen": prior_direct,
                "prior_overhead_sen": ovh_prior_sen,
                "prior_total_biaya_sen": total_biaya_prior_sen,
                "kas_masuk_baru_sen": p["curr_kas_masuk_sen"],
                "total_kas_tersedia_sen": kas_tersedia_sen,
                "total_direct_sen": curr_direct,
                "margin_tier2_sen": margin_tier2_sen,
                "ovh_gaji_sen": ovh_gaji_curr_sen,
                "ovh_ops_sen": ovh_ops_curr_sen,
                "total_overhead_sen": total_ovh_curr_sen,
                "saldo_nett_sen": saldo_nett_sen,
                "unpaid_ap_sen": p["unpaid_ap_sen"],
                "unpaid_ap_expense_sen": p["unpaid_ap_expense_sen"],
                "sisa_kas_bebas_sen": sisa_kas_bebas_sen,
                "sisa_kas_murni_sen": sisa_kas_murni_sen,
            }

            all_final_projects.append({
                "cost_center": p["cost_center"],
                "nama": p["nama"],
                "status": p["status"],
                "customer_kode": p["customer_kode"],
                "customer_nama": p["customer_nama"],
                "nilai_kontrak": float(from_sen(p["nilai_kontrak_sen"])),

                # Prior History Metrics (Kumulatif Sebelum Bulan Berjalan)
                "saldo_bawaan": float(from_sen(saldo_bawaan_sen)),
                "prior_kas_masuk": float(from_sen(p["prior_kas_masuk_sen"])),
                "prior_bahan": float(from_sen(p["prior_bahan_sen"])),
                "prior_upah": float(from_sen(p["prior_upah_sen"])),
                "prior_subkon": float(from_sen(p["prior_subkon_sen"])),
                "prior_ops": float(from_sen(p["prior_ops_sen"])),
                "prior_total_direct": float(from_sen(prior_direct)),
                "prior_overhead": float(from_sen(ovh_prior_sen)),
                "prior_total_biaya": float(from_sen(total_biaya_prior_sen)),

                # Current Period Inflow
                "kas_masuk_baru": float(from_sen(p["curr_kas_masuk_sen"])),
                "dp_open": float(from_sen(p["curr_dp_open_sen"])),
                "dp_applied": float(from_sen(p["curr_dp_applied_sen"])),
                "dp_forfeited": float(from_sen(p["curr_dp_forfeited_sen"])),
                "termin_in": float(from_sen(p["curr_termin_sen"])),
                "total_kas_tersedia": float(from_sen(kas_tersedia_sen)),

                # Current Period Direct Costs
                "bahan": float(from_sen(p["curr_bahan_sen"])),
                "upah": float(from_sen(p["curr_upah_sen"])),
                "subkon": float(from_sen(p["curr_subkon_sen"])),
                "ops_lapangan": float(from_sen(p["curr_ops_sen"])),
                "total_direct": float(from_sen(curr_direct)),

                # Results Tier 2 & Tier 3
                "margin_tier2": float(from_sen(margin_tier2_sen)),
                "ovh_gaji": float(from_sen(ovh_gaji_curr_sen)),
                "ovh_ops": float(from_sen(ovh_ops_curr_sen)),
                "total_overhead": float(from_sen(total_ovh_curr_sen)),
                "saldo_nett": float(from_sen(saldo_nett_sen)),

                # Runway & Obligations
                "unpaid_ap": float(from_sen(p["unpaid_ap_sen"])),
                "unpaid_ap_expense": float(from_sen(p["unpaid_ap_expense_sen"])),
                "kas_keluar_riil": float(from_sen(kas_keluar_riil_sen)),
                "sisa_kas_bebas": float(from_sen(sisa_kas_bebas_sen)),
                "sisa_kas_murni": float(from_sen(sisa_kas_murni_sen)),
                "is_deficit": is_deficit,
                "talangan_internal": float(from_sen(abs(sisa_kas_bebas_sen))) if is_deficit else 0.0,
            })

        final_projects = [
            item for item in all_final_projects
            if (not cost_center or item["cost_center"] == cost_center)
            and (not customer_kode or item["customer_kode"] == customer_kode)
        ]

        # ── 6. Grouping Hierarkis Client -> Projects (Integer Sen Anti-Float Drift) ──
        client_dict_sen: Dict[str, Dict[str, Any]] = {}
        for p in final_projects:
            ps = proj_sen_by_cc[p["cost_center"]]
            c_key = p["customer_kode"] or "NO_CLIENT"
            c_name = p["customer_nama"] or "Tanpa Client"
            if c_key not in client_dict_sen:
                client_dict_sen[c_key] = {
                    "customer_kode": p["customer_kode"],
                    "customer_nama": c_name,
                    "projects": [],
                    "subtotal_nilai_kontrak_sen": 0,
                    "subtotal_prior_kas_masuk_sen": 0,
                    "subtotal_prior_total_biaya_sen": 0,
                    "subtotal_saldo_bawaan_sen": 0,
                    "subtotal_kas_masuk_baru_sen": 0,
                    "subtotal_total_kas_tersedia_sen": 0,
                    "subtotal_total_direct_sen": 0,
                    "subtotal_margin_tier2_sen": 0,
                    "subtotal_total_overhead_sen": 0,
                    "subtotal_saldo_nett_sen": 0,
                    "subtotal_unpaid_ap_sen": 0,
                    "subtotal_sisa_kas_bebas_sen": 0,
                    "has_deficit": False,
                }

            c_entry = client_dict_sen[c_key]
            c_entry["projects"].append(p)
            c_entry["subtotal_nilai_kontrak_sen"] += ps["nilai_kontrak_sen"]
            c_entry["subtotal_prior_kas_masuk_sen"] += ps["prior_kas_masuk_sen"]
            c_entry["subtotal_prior_total_biaya_sen"] += ps["prior_total_biaya_sen"]
            c_entry["subtotal_saldo_bawaan_sen"] += ps["saldo_bawaan_sen"]
            c_entry["subtotal_kas_masuk_baru_sen"] += ps["kas_masuk_baru_sen"]
            c_entry["subtotal_total_kas_tersedia_sen"] += ps["total_kas_tersedia_sen"]
            c_entry["subtotal_total_direct_sen"] += ps["total_direct_sen"]
            c_entry["subtotal_margin_tier2_sen"] += ps["margin_tier2_sen"]
            c_entry["subtotal_total_overhead_sen"] += ps["total_overhead_sen"]
            c_entry["subtotal_saldo_nett_sen"] += ps["saldo_nett_sen"]
            c_entry["subtotal_unpaid_ap_sen"] += ps["unpaid_ap_sen"]
            c_entry["subtotal_sisa_kas_bebas_sen"] += ps["sisa_kas_bebas_sen"]
            if p["is_deficit"]:
                c_entry["has_deficit"] = True

        clients_list = [
            {
                "customer_kode": c_entry["customer_kode"],
                "customer_nama": c_entry["customer_nama"],
                "projects": c_entry["projects"],
                "subtotal_nilai_kontrak": float(from_sen(c_entry["subtotal_nilai_kontrak_sen"])),
                "subtotal_prior_kas_masuk": float(from_sen(c_entry["subtotal_prior_kas_masuk_sen"])),
                "subtotal_prior_total_biaya": float(from_sen(c_entry["subtotal_prior_total_biaya_sen"])),
                "subtotal_saldo_bawaan": float(from_sen(c_entry["subtotal_saldo_bawaan_sen"])),
                "subtotal_kas_masuk_baru": float(from_sen(c_entry["subtotal_kas_masuk_baru_sen"])),
                "subtotal_total_kas_tersedia": float(from_sen(c_entry["subtotal_total_kas_tersedia_sen"])),
                "subtotal_total_direct": float(from_sen(c_entry["subtotal_total_direct_sen"])),
                "subtotal_margin_tier2": float(from_sen(c_entry["subtotal_margin_tier2_sen"])),
                "subtotal_total_overhead": float(from_sen(c_entry["subtotal_total_overhead_sen"])),
                "subtotal_saldo_nett": float(from_sen(c_entry["subtotal_saldo_nett_sen"])),
                "subtotal_unpaid_ap": float(from_sen(c_entry["subtotal_unpaid_ap_sen"])),
                "subtotal_sisa_kas_bebas": float(from_sen(c_entry["subtotal_sisa_kas_bebas_sen"])),
                "has_deficit": c_entry["has_deficit"],
            }
            for c_entry in client_dict_sen.values()
        ]
        clients_list.sort(key=lambda x: x["customer_nama"].lower())

        # ── 7. Ringkasan Eksekutif Konsolidasi Portofolio (Integer Sen) ───────
        final_sen_list = [proj_sen_by_cc[p["cost_center"]] for p in final_projects]
        grand_prior_kas_masuk_sen = sum(ps["prior_kas_masuk_sen"] for ps in final_sen_list)
        grand_prior_bahan_sen = sum(ps["prior_bahan_sen"] for ps in final_sen_list)
        grand_prior_upah_sen = sum(ps["prior_upah_sen"] for ps in final_sen_list)
        grand_prior_subkon_sen = sum(ps["prior_subkon_sen"] for ps in final_sen_list)
        grand_prior_ops_sen = sum(ps["prior_ops_sen"] for ps in final_sen_list)
        grand_prior_total_direct_sen = sum(ps["prior_total_direct_sen"] for ps in final_sen_list)
        grand_prior_overhead_sen = sum(ps["prior_overhead_sen"] for ps in final_sen_list)
        grand_prior_total_biaya_sen = sum(ps["prior_total_biaya_sen"] for ps in final_sen_list)
        grand_saldo_bawaan_sen = sum(ps["saldo_bawaan_sen"] for ps in final_sen_list)

        grand_kas_masuk_baru_sen = sum(ps["kas_masuk_baru_sen"] for ps in final_sen_list)
        grand_total_kas_tersedia_sen = sum(ps["total_kas_tersedia_sen"] for ps in final_sen_list)
        grand_total_direct_sen = sum(ps["total_direct_sen"] for ps in final_sen_list)
        grand_margin_tier2_sen = sum(ps["margin_tier2_sen"] for ps in final_sen_list)
        grand_overhead_gaji_sen = sum(ps["ovh_gaji_sen"] for ps in final_sen_list)
        grand_overhead_ops_sen = sum(ps["ovh_ops_sen"] for ps in final_sen_list)
        grand_overhead_sen = sum(ps["total_overhead_sen"] for ps in final_sen_list)
        grand_saldo_nett_sen = sum(ps["saldo_nett_sen"] for ps in final_sen_list)
        grand_unpaid_ap_sen = sum(ps["unpaid_ap_sen"] for ps in final_sen_list)
        grand_sisa_kas_bebas_sen = sum(ps["sisa_kas_bebas_sen"] for ps in final_sen_list)
        grand_sisa_kas_murni_sen = sum(ps["sisa_kas_murni_sen"] for ps in final_sen_list)
        deficit_projects_count = len([p for p in final_projects if p["is_deficit"]])

        executive_summary = {
            "mode": mode_norm,
            "period_label": f"Bulan {m_int:02d}/{y_int}" if is_monthly else "Seluruh Riwayat (Kumulatif)",
            "start_date": start_date,
            "end_date": end_date,
            "total_projects": len(final_projects),
            "deficit_projects_count": deficit_projects_count,
            "pool_overhead_gaji": float(from_sen(pool_gaji_curr_sen)),
            "pool_overhead_ops": float(from_sen(pool_ops_curr_sen)),
            "total_pool_overhead": float(from_sen(total_pool_ovh_curr_sen)),
            "unallocated_cogs": float(from_sen(unallocated_cogs_curr_sen)),
            "prior_unallocated_cogs": float(from_sen(unallocated_cogs_prior_sen)),
            "total_gl_expense_reconciled": float(from_sen(
                total_direct_curr_all_sen_signed + total_pool_ovh_curr_sen + unallocated_cogs_curr_sen
            )),
            "portfolio_total_direct": float(from_sen(total_direct_curr_all_sen)),
            
            # Consolidated Prior Totals
            "grand_prior_kas_masuk": float(from_sen(grand_prior_kas_masuk_sen)),
            "grand_prior_bahan": float(from_sen(grand_prior_bahan_sen)),
            "grand_prior_upah": float(from_sen(grand_prior_upah_sen)),
            "grand_prior_subkon": float(from_sen(grand_prior_subkon_sen)),
            "grand_prior_ops": float(from_sen(grand_prior_ops_sen)),
            "grand_prior_total_direct": float(from_sen(grand_prior_total_direct_sen)),
            "grand_prior_overhead": float(from_sen(grand_prior_overhead_sen)),
            "grand_prior_total_biaya": float(from_sen(grand_prior_total_biaya_sen)),
            "grand_saldo_bawaan": float(from_sen(grand_saldo_bawaan_sen)),

            # Consolidated Current Totals
            "grand_kas_masuk_baru": float(from_sen(grand_kas_masuk_baru_sen)),
            "grand_total_kas_tersedia": float(from_sen(grand_total_kas_tersedia_sen)),
            "grand_total_direct": float(from_sen(grand_total_direct_sen)),
            "grand_margin_tier2": float(from_sen(grand_margin_tier2_sen)),
            "grand_overhead_gaji": float(from_sen(grand_overhead_gaji_sen)),
            "grand_overhead_ops": float(from_sen(grand_overhead_ops_sen)),
            "grand_overhead_allocated": float(from_sen(grand_overhead_sen)),
            "grand_saldo_nett": float(from_sen(grand_saldo_nett_sen)),
            "grand_unpaid_ap": float(from_sen(grand_unpaid_ap_sen)),
            "grand_sisa_kas_bebas": float(from_sen(grand_sisa_kas_bebas_sen)),
            "grand_sisa_kas_murni": float(from_sen(grand_sisa_kas_murni_sen)),
        }

        return {
            "ok": True,
            "summary": executive_summary,
            "clients": clients_list,
            "projects": final_projects,
        }
