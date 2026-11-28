# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# OVERRIDE RATIFIED 2026-09-21: K-02 dynamic year parameter evaluation.
# OVERRIDE RATIFIED 2026-10-05: Total Liabilities (Seluruh Kewajiban) for executive dashboard.
# OVERRIDE RATIFIED 2026-10-05: Cash & Setara Kas (Likuiditas Total: Bank, Kas Kecil, Kasbon) harmonized with Neraca.
# OVERRIDE RATIFIED 2026-11-24 (WAVE 1A): Exclude reversal_of_kode in trx_count/recent & align monthly trend with per-month build_report_filter cut-off.
# =======================================================================
# routes/dashboard_api.py — Dashboard summary endpoint (RC24-v32 / DBV-19)
import calendar
from datetime import datetime
from fastapi import APIRouter, Query
from decimal import Decimal
from core.db_adapter import db, rows
from core.settings import get_current_branch_id, get_setting
from core.time_helper import get_current_date_str
from core.money import from_sen
from core.utils import _scalar, iter_chunks
from gl_engine.policy import build_report_filter
from gl_engine.reports import get_beban_kategori_kode, get_pendapatan_kategori_kode, get_liabilitas_kategori_kode
from routes.arus_kas_api import _collect_kas_coa

router = APIRouter()

def to_money(val):
    return from_sen(val or 0)


def _resolve_saldo_awal_net(
    c,
    coa_kodes: list[str],
    year: str,
    branch_id: int,
    *,
    credit_normal: bool = False,
) -> int:
    """Resolusi saldo_awal tahunan deterministik tanpa double-counting apabila
    baris periode YYYY dan YYYY-01 sama-sama eksis (prioritas YYYY, fallback YYYY-01).
    """
    clean_kodes = [k for k in coa_kodes if k]
    if not clean_kodes:
        return 0
    ph = ",".join("?" * len(clean_kodes))
    expr = (
        "(COALESCE(sa_year.kredit, sa_mon.kredit, 0) - COALESCE(sa_year.debit, sa_mon.debit, 0))"
        if credit_normal
        else "(COALESCE(sa_year.debit, sa_mon.debit, 0) - COALESCE(sa_year.kredit, sa_mon.kredit, 0))"
    )
    sql = (
        f"SELECT COALESCE(SUM({expr}), 0) FROM coa "
        f"LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode = coa.kode AND sa_year.periode = ? AND sa_year.branch_id = ? "
        f"LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode  = coa.kode AND sa_mon.periode  = ? AND sa_mon.branch_id  = ? "
        f"WHERE coa.kode IN ({ph})"
    )
    return int(_scalar(c, sql, [str(year), branch_id, f"{year}-01", branch_id] + clean_kodes) or 0)


@router.get("/api/dashboard")
def get_dashboard(year: str | None = Query(default=None)):
    if not year or not isinstance(year, str):
        year = get_current_date_str()[:4]
    with db() as c:
        branch_id = get_current_branch_id(c)
        year_start = f"{year}-01-01"
        year_end = f"{year}-12-31"
        akun_piutang = get_setting(c, 'akun_piutang')
        akun_hutang  = get_setting(c, 'akun_hutang')
        akun_kas     = get_setting(c, 'akun_kas')

        pend_kodes  = get_pendapatan_kategori_kode(c) or ['XXX']
        beban_kodes = get_beban_kategori_kode(c) or ['XXX']
        liab_kodes  = get_liabilitas_kategori_kode(c) or ['XXX']

        ph_pend  = ','.join('?' * len(pend_kodes))
        ph_beban = ','.join('?' * len(beban_kodes))
        ph_liab  = ','.join('?' * len(liab_kodes))

        jh_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=year_start,
            end_date=year_end,
            alias="jh",
        )
        jh_params = list(jh_filter.params)

        # Pendapatan tahun berjalan (kebal jurnal penutup tahunan annual_closing%)
        rev_val = _scalar(c,
            f"SELECT COALESCE(SUM(jl.kredit) - SUM(jl.debit),0) FROM journal_lines jl "
            f"JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"JOIN coa ON coa.kode=jl.coa_kode "
            f"JOIN coa_categories cat ON cat.id=coa.category_id "
            f"WHERE cat.kode IN({ph_pend}) AND {jh_filter.sql} "
            f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' "
            f"AND jl.branch_id=?",
            pend_kodes + jh_params + [branch_id]
        )
        rev = to_money(rev_val)

        # Beban tahun berjalan (kebal jurnal penutup tahunan annual_closing%)
        exp_val = _scalar(c,
            f"SELECT COALESCE(SUM(jl.debit) - SUM(jl.kredit),0) FROM journal_lines jl "
            f"JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"JOIN coa ON coa.kode=jl.coa_kode "
            f"JOIN coa_categories cat ON cat.id=coa.category_id "
            f"WHERE cat.kode IN({ph_beban}) AND {jh_filter.sql} "
            f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' "
            f"AND jl.branch_id=?",
            beban_kodes + jh_params + [branch_id]
        )
        exp = to_money(exp_val)

        # Kas & Setara Kas Murni (PSAK 2 / Laporan Arus Kas / Neraca)
        # Sumber kebenaran universal: _collect_kas_coa (bank_accounts aktif + settings akun_kas & akun_kas_kecil)
        kas_coas = _collect_kas_coa(c, branch_id)
        liquid_groups = []
        bank_items = []
        petty_items = []
        cash_bank_val = to_money(0)
        cash_petty_val = to_money(0)

        kas_coa_kodes = [it.get("coa_kode") for it in kas_coas if it.get("coa_kode")]
        kas_mut_map: dict[str, int] = {}
        kas_sa_map: dict[str, int] = {}
        if kas_coa_kodes:
            for chunk in iter_chunks(kas_coa_kodes, 500):
                ph_k = ",".join("?" * len(chunk))
                for mr in rows(c.execute(
                    f"SELECT jl.coa_kode, COALESCE(SUM(jl.debit) - SUM(jl.kredit), 0) AS net "
                    f"FROM journal_lines jl "
                    f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                    f"WHERE jl.coa_kode IN ({ph_k}) AND {jh_filter.sql} "
                    f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id = ? "
                    f"GROUP BY jl.coa_kode",
                    list(chunk) + list(jh_params) + [branch_id],
                ).fetchall()):
                    kas_mut_map[mr["coa_kode"]] = int(mr["net"] or 0)
                for sr in rows(c.execute(
                    f"SELECT coa.kode AS coa_kode, "
                    f"COALESCE(SUM(COALESCE(sa_year.debit, sa_mon.debit, 0) - COALESCE(sa_year.kredit, sa_mon.kredit, 0)), 0) AS net "
                    f"FROM coa "
                    f"LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode = coa.kode AND sa_year.periode = ? AND sa_year.branch_id = ? "
                    f"LEFT JOIN saldo_awal sa_mon ON sa_mon.coa_kode = coa.kode AND sa_mon.periode = ? AND sa_mon.branch_id = ? "
                    f"WHERE coa.kode IN ({ph_k}) "
                    f"GROUP BY coa.kode",
                    [str(year), branch_id, f"{year}-01", branch_id] + list(chunk),
                ).fetchall()):
                    kas_sa_map[sr["coa_kode"]] = int(sr["net"] or 0)

        for it in kas_coas:
            b_k = it.get("coa_kode")
            if not b_k:
                continue
            m_s = kas_mut_map.get(b_k, 0)
            s_s = kas_sa_map.get(b_k, 0)
            sub_val = to_money(m_s) + to_money(s_s)
            item_entry = {
                "kode": b_k,
                "nama": it.get("coa_nama") or it.get("keterangan") or b_k,
                "saldo": sub_val
            }
            if it.get("tipe") == "bank":
                bank_items.append(item_entry)
                cash_bank_val += sub_val
            else:
                petty_items.append(item_entry)
                cash_petty_val += sub_val

        if bank_items:
            liquid_groups.append({
                "header": "Kas & Rekening Bank",
                "total": cash_bank_val,
                "items": bank_items
            })
        if petty_items:
            liquid_groups.append({
                "header": "Kas Kecil & Kas Fisik",
                "total": cash_petty_val,
                "items": petty_items
            })

        pure_cash = cash_bank_val + cash_petty_val
        cash = pure_cash

        # Piutang
        ar_mut_val = _scalar(c,
            f"SELECT COALESCE(SUM(jl.debit)-SUM(jl.kredit),0) FROM journal_lines jl "
            f"JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.coa_kode=? AND {jh_filter.sql} "
            f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=?",
            [akun_piutang] + jh_params + [branch_id]
        ) if akun_piutang else 0
        ar_sa_val = _resolve_saldo_awal_net(c, [akun_piutang], year, branch_id, credit_normal=False) if akun_piutang else 0
        ar = to_money(ar_mut_val) + to_money(ar_sa_val)

        # Hutang Usaha (Vendor AP)
        ap_mut_val = _scalar(c,
            f"SELECT COALESCE(SUM(jl.kredit)-SUM(jl.debit),0) FROM journal_lines jl "
            f"JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.coa_kode=? AND {jh_filter.sql} "
            f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=?",
            [akun_hutang] + jh_params + [branch_id]
        ) if akun_hutang else 0
        ap_sa_val = _resolve_saldo_awal_net(c, [akun_hutang], year, branch_id, credit_normal=True) if akun_hutang else 0
        ap = to_money(ap_mut_val) + to_money(ap_sa_val)

        # Seluruh Kewajiban (Total Liabilities dinamis via COA Categories: report_type='BS', normal_balance='K', non-ekuitas)
        liab_mut_val = _scalar(c,
            f"SELECT COALESCE(SUM(jl.kredit)-SUM(jl.debit),0) FROM journal_lines jl "
            f"JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"JOIN coa ON coa.kode=jl.coa_kode "
            f"JOIN coa_categories cat ON cat.id=coa.category_id "
            f"WHERE cat.kode IN({ph_liab}) AND {jh_filter.sql} "
            f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=?",
            liab_kodes + jh_params + [branch_id]
        )
        liab_coa_rows = rows(c.execute(
            f"SELECT coa.kode FROM coa JOIN coa_categories cat ON cat.id=coa.category_id WHERE cat.kode IN ({ph_liab})",
            tuple(liab_kodes)
        ).fetchall())
        liab_coa_kodes = [r["kode"] for r in liab_coa_rows]
        liab_sa_val = _resolve_saldo_awal_net(c, liab_coa_kodes, year, branch_id, credit_normal=True)
        total_liab = to_money(liab_mut_val) + to_money(liab_sa_val)

        cnt_val = _scalar(c,
            "SELECT COUNT(*) FROM journal_header WHERE strftime('%Y',tanggal)=? AND is_void=0 AND is_active=1 "
            "AND COALESCE(reversal_of_kode, '') = '' "
            "AND COALESCE(source_type, '') NOT LIKE 'annual_closing%' AND branch_id=?",
            (year, branch_id)
        )

        recent = rows(c.execute(
            "SELECT * FROM journal_header WHERE branch_id=? AND strftime('%Y',tanggal)=? "
            "AND is_void=0 AND is_active=1 AND COALESCE(reversal_of_kode, '') = '' "
            "ORDER BY created_at DESC, kode DESC LIMIT 8",
            (branch_id, year)
        ).fetchall())

        # Monthly trend (kebal jurnal penutup tahunan annual_closing% & selaras cut-off bulanan GL)
        pend_case  = ' OR '.join(f"cat.kode=?" for _ in pend_kodes) if pend_kodes else '1=0'
        beban_case = ' OR '.join(f"cat.kode=?" for _ in beban_kodes) if beban_kodes else '1=0'
        monthly_unions = []
        monthly_params = []
        year_int = int(year)
        for m_idx in range(1, 13):
            m_str = f"{m_idx:02d}"
            last_day = calendar.monthrange(year_int, m_idx)[1]
            m_filter = build_report_filter(
                "journal_header",
                branch_id=branch_id,
                start_date=f"{year}-{m_str}-01",
                end_date=f"{year}-{m_str}-{last_day:02d}",
                alias="jh",
            )
            monthly_unions.append(
                f"SELECT ? as bln,"
                f"COALESCE(SUM(CASE WHEN ({pend_case})  THEN (jl.kredit - jl.debit) ELSE 0 END),0) as pendapatan,"
                f"COALESCE(SUM(CASE WHEN ({beban_case}) THEN (jl.debit - jl.kredit)  ELSE 0 END),0) as beban "
                f"FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
                f"JOIN coa ON coa.kode=jl.coa_kode "
                f"JOIN coa_categories cat ON cat.id=coa.category_id "
                f"WHERE {m_filter.sql} AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=? "
                f"HAVING COUNT(*) > 0"
            )
            monthly_params.extend([m_str] + pend_kodes + beban_kodes + list(m_filter.params) + [branch_id])

        monthly_raw = rows(c.execute(
            " UNION ALL ".join(monthly_unions) + " ORDER BY bln",
            monthly_params,
        ).fetchall())

        monthly = []
        for m in monthly_raw:
            m['pendapatan'] = to_money(m['pendapatan'])
            m['beban']      = to_money(m['beban'])
            monthly.append(m)

        return {
            "revenue": rev, "expenses": exp, "net_income": rev - exp,
            "cash": pure_cash,
            "cash_bank": cash_bank_val,
            "cash_petty": cash_petty_val,
            "liquid_groups": liquid_groups,
            "ar": ar, "ap": ap, "total_liabilities": total_liab,
            "trx_count": cnt_val, "monthly": monthly, "recent": recent,
        }
