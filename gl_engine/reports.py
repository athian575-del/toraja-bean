# gl_engine/reports.py — Pure functions for financial reports (RC24-v32 / DBV-82)
# [OVERRIDE FROZEN FILE — WAVE 5D: F-05B-03 Lookup Saldo Awal YYYY-01]
# [OVERRIDE FROZEN FILE: gl_engine/reports.py — T-15 K-18: Kelengkapan commercial_tax_summary terhadap customer_dp*, contractor_billing*, & signed GL balance]
# [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Penanganan PB1 Penjualan & Pembelian di commercial_tax_summary]
# [OVERRIDE FROZEN FILE — WAVE 1A: Selaraskan helper internal commercial_tax_summary dengan build_report_filter cut-off]
# ─────────────────────────────────────────────────────────────────────────────
# RATIFIED SUPERSEDING NOTE (2026-09-21):
# Phase 2 Remediation — Trial Balance Cumulative Math Fix
# Mandate: Remediation Brief §5.P2 (Execution Brief 2026-09-21)
# Approver: Owner (ratified)
# Test evidence: tests/test_trial_balance_cumulative.py (§6.3)
# Change: `trial_balance` now accumulates prior-month mutations within the
#   fiscal year when `month` is provided, matching `general_ledger` semantics.
#   `build_profit_loss` updated in statements.py to use period movement.
#   Annual view (`month=None`) is byte-identical to pre-fix output (invariant).
# Sign-off: docs/sign_offs/2026-09-21_Remediation_4Phase.md
# ─────────────────────────────────────────────────────────────────────────────
import calendar
import logging
from decimal import Decimal
from typing import Optional

_log = logging.getLogger(__name__)
from core.db_adapter import rows
from core.money import calc_tax_bp, from_sen, to_sen
from core.tax_policy import resolve_statutory_rate
from gl_engine.policy import build_report_filter

def period_bounds(year: str, month: Optional[str]) -> tuple[str, str]:
    if not isinstance(year, str) or len(year) != 4 or not year.isdigit():
        raise ValueError("year must use YYYY")
    month_number = 12
    if month is not None:
        if not str(month).isdigit():
            raise ValueError("month must be between 1 and 12")
        month_number = int(month)
        if month_number < 1 or month_number > 12:
            raise ValueError("month must be between 1 and 12")
    last_day = calendar.monthrange(int(year), month_number)[1]
    return f"{year}-01-01", f"{year}-{month_number:02d}-{last_day:02d}"


def trial_balance(c, year: str, month: Optional[str] = None, *, branch_id: int, exclude_closing: bool = False) -> list:
    start_date, end_date = period_bounds(year, month)
    journal_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    closing_filter = " AND jh.source_type NOT LIKE 'annual_closing%'" if exclude_closing else ""

    if month is not None:
        # Monthly view: compute the first day of the requested month for the p CTE.
        month_start = f"{year}-{int(month):02d}-01"
        # month_filter: CURRENT month only (month_start..end_date) — used in m CTE.
        month_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=month_start,
            end_date=end_date,
            alias="jh",
        )
        # prior_filter: year-start up to month_start exclusive — used in p CTE.
        prior_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=f"{year}-01-01",
            end_date=month_start,
            alias="jh",
            end_exclusive=True,
        )
        # The m CTE covers ONLY the current month (month_start..end_date).
        # The p CTE accumulates prior-month mutations (year-start..month_start exclusive).
        # The two CTEs are mutually exclusive — no double-count.
        sql = f"""
    WITH m AS (
        SELECT jl.coa_kode,
               COALESCE(SUM(jl.debit),0)  AS md,
               COALESCE(SUM(jl.kredit),0) AS mk
        FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
        WHERE {month_filter.sql} AND jl.branch_id = ?{closing_filter}
        GROUP BY jl.coa_kode),
    p AS (
        SELECT jl.coa_kode,
               COALESCE(SUM(jl.debit),0)  AS pd,
               COALESCE(SUM(jl.kredit),0) AS pk
        FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
        WHERE {prior_filter.sql} AND jl.branch_id = ?{closing_filter}
        GROUP BY jl.coa_kode)
    SELECT c.kode, c.nama, c.category_id,
           cat.kode   AS kategori_kode,
           cat.nama   AS kategori_nama,
           cat.normal_balance,
           cat.report_type,
           COALESCE(sa_year.debit, sa_mon.debit, 0)   AS sa_debit,
           COALESCE(sa_year.kredit, sa_mon.kredit, 0) AS sa_kredit,
           COALESCE(m.md,0)     AS mutasi_debit,
           COALESCE(m.mk,0)     AS mutasi_kredit,
           COALESCE(p.pd,0)     AS prior_dr,
           COALESCE(p.pk,0)     AS prior_cr
    FROM coa c
    JOIN coa_categories cat ON cat.id = c.category_id
    LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode=c.kode AND sa_year.periode=? AND sa_year.branch_id=?
    LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode=c.kode  AND sa_mon.periode=?  AND sa_mon.branch_id=?
    LEFT JOIN m ON m.coa_kode=c.kode
    LEFT JOIN p ON p.coa_kode=c.kode
    WHERE (COALESCE(sa_year.debit, sa_mon.debit, 0)!=0 OR COALESCE(sa_year.kredit, sa_mon.kredit, 0)!=0 OR COALESCE(m.md,0)!=0 OR COALESCE(m.mk,0)!=0 OR COALESCE(p.pd,0)!=0 OR COALESCE(p.pk,0)!=0)
    ORDER BY c.kode"""

        # Saldo pembuka tahunan YYYY (Opsi A) sebagai sumber utama, fallback ke format YYYY-01
        sa_periode = f"{year}-01"
        # params: month_filter (m), branch_id (m), prior_filter (p), branch_id (p), sa_year, branch_id, sa_mon, branch_id
        params = (
            month_filter.params + (branch_id,)
            + prior_filter.params + (branch_id,)
            + (str(year), branch_id, sa_periode, branch_id)
        )
    else:
        # Annual view: no p CTE — output is byte-identical to pre-fix (invariant).
        sql = f"""
    WITH m AS (
        SELECT jl.coa_kode,
               COALESCE(SUM(jl.debit),0)  AS md,
               COALESCE(SUM(jl.kredit),0) AS mk
        FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
        WHERE {journal_filter.sql} AND jl.branch_id = ?{closing_filter}
        GROUP BY jl.coa_kode)
    SELECT c.kode, c.nama, c.category_id,
           cat.kode   AS kategori_kode,
           cat.nama   AS kategori_nama,
           cat.normal_balance,
           cat.report_type,
           COALESCE(sa_year.debit, sa_mon.debit, 0)   AS sa_debit,
           COALESCE(sa_year.kredit, sa_mon.kredit, 0) AS sa_kredit,
           COALESCE(m.md,0)     AS mutasi_debit,
           COALESCE(m.mk,0)     AS mutasi_kredit,
           0                    AS prior_dr,
           0                    AS prior_cr
    FROM coa c
    JOIN coa_categories cat ON cat.id = c.category_id
    LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode=c.kode AND sa_year.periode=? AND sa_year.branch_id=?
    LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode=c.kode  AND sa_mon.periode=?  AND sa_mon.branch_id=?
    LEFT JOIN m ON m.coa_kode=c.kode
    WHERE (COALESCE(sa_year.debit, sa_mon.debit, 0)!=0 OR COALESCE(sa_year.kredit, sa_mon.kredit, 0)!=0 OR COALESCE(m.md,0)!=0 OR COALESCE(m.mk,0)!=0)
    ORDER BY c.kode"""

        sa_periode = f"{year}-01"
        params = journal_filter.params + (branch_id, str(year), branch_id, sa_periode, branch_id)

    raw_data = rows(c.execute(sql, params).fetchall())

    total_mutation_debit = sum(int(row["mutasi_debit"]) for row in raw_data)
    total_mutation_credit = sum(int(row["mutasi_kredit"]) for row in raw_data)
    if total_mutation_debit != total_mutation_credit:
        raise RuntimeError(
            "Unbalanced journal mutation detected for the requested branch and period"
        )

    for row in raw_data:
        md = from_sen(row['mutasi_debit'])
        mk = from_sen(row['mutasi_kredit'])
        if row['normal_balance'] == 'D':
            sa = from_sen(row['sa_debit'] - row['sa_kredit'])
            prior = from_sen(row['prior_dr'] - row['prior_cr'])           # always 0 for annual view
            saldo_awal_periode = sa + prior                                # effective opening for the month
            saldo_akhir = saldo_awal_periode + md - mk
        else:
            sa = from_sen(row['sa_kredit'] - row['sa_debit'])
            # Untuk saldo normal Kredit (K): kredit menambah saldo, debit mengurangi
            prior = from_sen(row['prior_cr'] - row['prior_dr'])           # always 0 for annual view
            saldo_awal_periode = sa + prior                                # effective opening for the month
            saldo_akhir = saldo_awal_periode + mk - md
        row['saldo_awal']          = sa                               # year opening (backward-compat)
        row['saldo_awal_periode']  = saldo_awal_periode               # NEW: effective monthly opening
        row['mutasi_debit']        = md
        row['mutasi_kredit']       = mk
        row['debit']               = md
        row['kredit']              = mk
        row['saldo_akhir']         = saldo_akhir

    return raw_data



def general_ledger(
    c,
    *,
    coa_kode: str,
    start_date: str,
    end_date: str,
    branch_id: int,
) -> dict:
    requested = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    if start_date[:4] != end_date[:4]:
        raise ValueError("general ledger date range must stay within one fiscal year")
    year = start_date[:4]
    account = c.execute(
        "SELECT c.kode,c.nama,c.id,c.is_leaf,cat.normal_balance "
        "FROM coa c JOIN coa_categories cat ON cat.id=c.category_id "
        "WHERE c.kode=?",
        (coa_kode,),
    ).fetchone()
    if not account:
        raise LookupError("COA not found")

    is_leaf = account["is_leaf"] if ("is_leaf" in account.keys() and account["is_leaf"] is not None) else 1

    # JIKA AKUN ADALAH HEADER (is_leaf == 0):
    # Kembalikan rekap total per akun anak langsung (Roll-up Summary Anti-BOM)
    if is_leaf == 0:
        direct_children = rows(
            c.execute(
                "SELECT c.id, c.kode, c.nama, c.is_leaf, cat.normal_balance "
                "FROM coa c JOIN coa_categories cat ON cat.id=c.category_id "
                "WHERE c.parent_id=? AND c.is_active=1 ORDER BY c.kode",
                (account["id"],),
            ).fetchall()
        )

        # Peta akun anak langsung -> daftar kode leaf turunannya
        leaf_map = {}
        for dc in direct_children:
            if dc["is_leaf"] == 1:
                leaf_map[dc["id"]] = [dc["kode"]]
            else:
                sub_leaves = c.execute(
                    "WITH RECURSIVE sub AS ("
                    "  SELECT id, kode, is_leaf FROM coa WHERE id=? "
                    "  UNION ALL "
                    "  SELECT c.id, c.kode, c.is_leaf FROM coa c JOIN sub s ON c.parent_id=s.id WHERE c.is_active=1"
                    ") SELECT kode FROM sub WHERE is_leaf=1",
                    (dc["id"],),
                ).fetchall()
                leaf_map[dc["id"]] = [r["kode"] for r in sub_leaves]

        all_leaf_kodes = [k for kodes in leaf_map.values() for k in kodes]

        if not all_leaf_kodes:
            return {
                "is_header": True,
                "coa_kode": account["kode"],
                "coa_nama": account["nama"],
                "coa": account,
                "start_date": start_date,
                "end_date": end_date,
                "saldo_awal": from_sen(0),
                "total_debit": from_sen(0),
                "total_kredit": from_sen(0),
                "saldo_akhir": from_sen(0),
                "children_rekap": [
                    {
                        "id": dc["id"],
                        "kode": dc["kode"],
                        "nama": dc["nama"],
                        "is_leaf": dc["is_leaf"],
                        "saldo_awal": from_sen(0),
                        "mutasi_debit": from_sen(0),
                        "mutasi_kredit": from_sen(0),
                        "saldo_akhir": from_sen(0),
                    }
                    for dc in direct_children
                ],
                "mutasi": [],
                "rows": [],
            }

        placeholders = ",".join("?" for _ in all_leaf_kodes)

        # 1. Saldo Awal per leaf
        sa_rows = c.execute(
            f"SELECT coa_kode, debit, kredit, periode FROM saldo_awal "
            f"WHERE branch_id=? AND coa_kode IN ({placeholders}) AND (periode=? OR periode=?)",
            (branch_id, *all_leaf_kodes, str(year), f"{year}-01"),
        ).fetchall()
        sa_by_leaf = {}
        for r in sa_rows:
            code = r["coa_kode"]
            if code not in sa_by_leaf or r["periode"] == str(year):
                sa_by_leaf[code] = (int(r["debit"]), int(r["kredit"]))

        # 2. Prior mutations di tahun berjalan sebelum start_date
        prior_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=f"{year}-01-01",
            end_date=start_date,
            alias="jh",
            end_exclusive=True,
        )
        prior_rows = c.execute(
            "SELECT jl.coa_kode, COALESCE(SUM(jl.debit),0) AS dr, COALESCE(SUM(jl.kredit),0) AS cr "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"WHERE {prior_filter.sql} AND jl.branch_id=? AND jl.coa_kode IN ({placeholders}) "
            "GROUP BY jl.coa_kode",
            prior_filter.params + (branch_id, *all_leaf_kodes),
        ).fetchall()
        prior_by_leaf = {r["coa_kode"]: (int(r["dr"]), int(r["cr"])) for r in prior_rows}

        # 3. Mutasi periode [start_date, end_date]
        mut_rows = c.execute(
            "SELECT jl.coa_kode, COALESCE(SUM(jl.debit),0) AS dr, COALESCE(SUM(jl.kredit),0) AS cr "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"WHERE {requested.sql} AND jl.branch_id=? AND jl.coa_kode IN ({placeholders}) "
            "GROUP BY jl.coa_kode",
            requested.params + (branch_id, *all_leaf_kodes),
        ).fetchall()
        mut_by_leaf = {r["coa_kode"]: (int(r["dr"]), int(r["cr"])) for r in mut_rows}

        # 4. Normal balance per leaf
        leaf_nb_rows = c.execute(
            f"SELECT c.kode, cat.normal_balance FROM coa c JOIN coa_categories cat ON cat.id=c.category_id WHERE c.kode IN ({placeholders})",
            tuple(all_leaf_kodes),
        ).fetchall()
        nb_by_leaf = {r["kode"]: r["normal_balance"] for r in leaf_nb_rows}

        # 5. Agregasi per direct child
        children_rekap = []
        total_sa_sen = 0
        total_dr_sen = 0
        total_cr_sen = 0
        total_end_sen = 0

        for dc in direct_children:
            dc_leaves = leaf_map.get(dc["id"], [])
            dc_sa = 0
            dc_dr = 0
            dc_cr = 0
            dc_end = 0

            for lk in dc_leaves:
                sa_dr, sa_cr = sa_by_leaf.get(lk, (0, 0))
                pr_dr, pr_cr = prior_by_leaf.get(lk, (0, 0))
                m_dr, m_cr = mut_by_leaf.get(lk, (0, 0))

                is_d = nb_by_leaf.get(lk, dc["normal_balance"]) == "D"
                leaf_open = (sa_dr - sa_cr if is_d else sa_cr - sa_dr) + (pr_dr - pr_cr if is_d else pr_cr - pr_dr)
                leaf_close = leaf_open + (m_dr - m_cr if is_d else m_cr - m_dr)

                dc_sa += leaf_open
                dc_dr += m_dr
                dc_cr += m_cr
                dc_end += leaf_close

            total_sa_sen += dc_sa
            total_dr_sen += dc_dr
            total_cr_sen += dc_cr
            total_end_sen += dc_end

            children_rekap.append({
                "id": dc["id"],
                "kode": dc["kode"],
                "nama": dc["nama"],
                "is_leaf": dc["is_leaf"],
                "saldo_awal": from_sen(dc_sa),
                "mutasi_debit": from_sen(dc_dr),
                "mutasi_kredit": from_sen(dc_cr),
                "saldo_akhir": from_sen(dc_end),
            })

        return {
            "is_header": True,
            "coa_kode": account["kode"],
            "coa_nama": account["nama"],
            "coa": account,
            "start_date": start_date,
            "end_date": end_date,
            "saldo_awal": from_sen(total_sa_sen),
            "total_debit": from_sen(total_dr_sen),
            "total_kredit": from_sen(total_cr_sen),
            "saldo_akhir": from_sen(total_end_sen),
            "children_rekap": children_rekap,
            "mutasi": [],
            "rows": [],
        }

    opening_row = c.execute(
        "SELECT debit,kredit FROM saldo_awal "
        "WHERE branch_id=? AND coa_kode=? AND (periode=? OR periode=?) "
        "ORDER BY CASE WHEN periode=? THEN 1 ELSE 2 END LIMIT 1",
        (branch_id, coa_kode, str(year), f"{year}-01", str(year)),
    ).fetchone()
    opening_debit = int(opening_row["debit"]) if opening_row else 0
    opening_credit = int(opening_row["kredit"]) if opening_row else 0
    normal_debit = account["normal_balance"] == "D"
    opening_sen = (
        opening_debit - opening_credit if normal_debit else opening_credit - opening_debit
    )

    prior_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=f"{year}-01-01",
        end_date=start_date,
        alias="jh",
        end_exclusive=True,
    )
    prior = c.execute(
        "SELECT COALESCE(SUM(jl.debit),0) AS debit, "
        "COALESCE(SUM(jl.kredit),0) AS kredit "
        "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
        f"WHERE {prior_filter.sql} "
        "AND jl.coa_kode=? AND jl.branch_id=?",
        prior_filter.params + (coa_kode, branch_id),
    ).fetchone()
    prior_debit = int(prior["debit"]) if prior else 0
    prior_credit = int(prior["kredit"]) if prior else 0
    opening_sen += (
        prior_debit - prior_credit if normal_debit else prior_credit - prior_debit
    )

    mutations = rows(
        c.execute(
            "SELECT jh.tanggal,jh.kode AS no_dokumen,jh.modul,"
            "jh.keterangan AS header_ket,jl.debit,jl.kredit,"
            "jl.keterangan AS line_ket "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
            "ORDER BY jh.tanggal ASC,jh.created_at ASC,jh.kode ASC,jl.id ASC",
            requested.params + (coa_kode, branch_id),
        ).fetchall()
    )
    running_sen = opening_sen
    total_debit_sen = 0
    total_credit_sen = 0
    for mutation in mutations:
        debit_sen = int(mutation["debit"])
        credit_sen = int(mutation["kredit"])
        total_debit_sen += debit_sen
        total_credit_sen += credit_sen
        running_sen += (
            debit_sen - credit_sen if normal_debit else credit_sen - debit_sen
        )
        header_text = (mutation.pop("header_ket") or "").strip()
        line_text = (mutation.pop("line_ket") or "").strip()
        mutation["keterangan"] = " - ".join(
            text for text in (header_text, line_text) if text
        )
        mutation["debit"] = from_sen(debit_sen)
        mutation["kredit"] = from_sen(credit_sen)
        mutation["saldo_kumulatif"] = from_sen(running_sen)

    return {
        "coa_kode": account["kode"],
        "coa_nama": account["nama"],
        "coa": account,
        "start_date": start_date,
        "end_date": end_date,
        "saldo_awal": from_sen(opening_sen),
        "mutasi": mutations,
        "rows": mutations,
        "total_debit": from_sen(total_debit_sen),
        "total_kredit": from_sen(total_credit_sen),
        "saldo_akhir": from_sen(running_sen),
    }


def petty_cash_register(
    c,
    *,
    coa_kode: str,
    start_date: str,
    end_date: str,
    branch_id: int,
    holder_type: str | None = None,
    holder_kode: str | None = None,
) -> dict:
    if start_date[:4] != end_date[:4]:
        raise ValueError("petty cash register date range must stay within one fiscal year")
    requested = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    account = c.execute(
        "SELECT coa.kode,coa.nama,cat.normal_balance FROM coa "
        "JOIN coa_categories cat ON cat.id=coa.category_id "
        "WHERE coa.kode=? AND coa.is_active=1",
        (coa_kode,),
    ).fetchone()
    if not account:
        raise LookupError("petty cash COA not found or inactive")
    if account["normal_balance"] != "D":
        raise ValueError("petty cash COA must have debit normal balance")

    holder_column = None
    if holder_type is not None or holder_kode is not None:
        if holder_type not in {"E", "M"} or not str(holder_kode or "").strip():
            raise ValueError("holder filter must use E:<employee> or M:<worker>")
        holder_column = "employee_kode" if holder_type == "E" else "worker_kode"
        holder_kode = str(holder_kode).strip()

    year = start_date[:4]
    opening_sen = 0
    if holder_column is None:
        opening = c.execute(
            "SELECT debit,kredit FROM saldo_awal "
            "WHERE branch_id=? AND coa_kode=? AND (periode=? OR periode=?) "
            "ORDER BY CASE WHEN periode=? THEN 1 ELSE 2 END LIMIT 1",
            (branch_id, coa_kode, str(year), f"{year}-01", str(year)),
        ).fetchone()
        if opening:
            opening_sen = int(opening["debit"]) - int(opening["kredit"])

    prior_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=f"{year}-01-01",
        end_date=start_date,
        alias="jh",
        end_exclusive=True,
    )
    prior_holder_sql = f" AND jl.{holder_column}=?" if holder_column else ""
    prior_params = prior_filter.params + (coa_kode, branch_id)
    if holder_column:
        prior_params += (holder_kode,)
    prior = c.execute(
        "SELECT COALESCE(SUM(jl.debit),0) AS debit,"
        "COALESCE(SUM(jl.kredit),0) AS kredit "
        "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
        f"WHERE {prior_filter.sql} AND jl.coa_kode=? "
        f"AND jl.branch_id=?{prior_holder_sql}",
        prior_params,
    ).fetchone()
    opening_sen += int(prior["debit"] or 0) - int(prior["kredit"] or 0)

    holder_sql = f" AND jl.{holder_column}=?" if holder_column else ""
    mutation_params = requested.params + (coa_kode, branch_id)
    if holder_column:
        mutation_params += (holder_kode,)
    mutations = rows(c.execute(
        "SELECT jh.tanggal,jh.kode AS referensi,jh.modul,jh.source_type,"
        "jh.keterangan AS header_keterangan,jl.keterangan AS line_keterangan,"
        "jl.employee_kode,jl.worker_kode,"
        "COALESCE(e.nama,w.nama,jl.employee_kode,jl.worker_kode,'Tanpa Pemegang') AS pemegang,"
        "jl.debit,jl.kredit "
        "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
        "LEFT JOIN employees e ON e.kode=jl.employee_kode AND e.branch_id=jl.branch_id "
        "LEFT JOIN workers w ON w.kode=jl.worker_kode AND w.branch_id=jl.branch_id "
        f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
        f"AND (jl.debit<>0 OR jl.kredit<>0){holder_sql} "
        "ORDER BY jh.tanggal,jh.created_at,jh.kode,jl.id",
        mutation_params,
    ).fetchall())

    running_sen = opening_sen
    total_in_sen = 0
    total_out_sen = 0
    for mutation in mutations:
        debit_sen = int(mutation.pop("debit"))
        credit_sen = int(mutation.pop("kredit"))
        total_in_sen += debit_sen
        total_out_sen += credit_sen
        running_sen += debit_sen - credit_sen
        header_text = (mutation.pop("header_keterangan") or "").strip()
        line_text = (mutation.pop("line_keterangan") or "").strip()
        mutation["keterangan"] = " - ".join(
            text for text in (header_text, line_text) if text
        )
        mutation["tipe"] = "PENGISIAN" if debit_sen else "PENGELUARAN"
        mutation["mutasi_masuk_sen"] = debit_sen
        mutation["mutasi_keluar_sen"] = credit_sen
        mutation["saldo_berjalan_sen"] = running_sen
        mutation["mutasi_masuk"] = from_sen(debit_sen)
        mutation["mutasi_keluar"] = from_sen(credit_sen)
        mutation["saldo_berjalan"] = from_sen(running_sen)

    return {
        "coa_kode": account["kode"],
        "coa_nama": account["nama"],
        "start_date": start_date,
        "end_date": end_date,
        "holder_type": holder_type,
        "holder_kode": holder_kode,
        "opening_scope": "DIMENSION_ONLY" if holder_column else "GL_TOTAL",
        "saldo_awal_sen": opening_sen,
        "total_masuk_sen": total_in_sen,
        "total_keluar_sen": total_out_sen,
        "saldo_akhir_sen": running_sen,
        "saldo_awal": from_sen(opening_sen),
        "total_masuk": from_sen(total_in_sen),
        "total_keluar": from_sen(total_out_sen),
        "saldo_akhir": from_sen(running_sen),
        "rows": mutations,
    }


def accounts_receivable_card(
    c,
    *,
    customer_kode: str,
    control_coa_kode: str,
    start_date: str,
    end_date: str,
    branch_id: int,
) -> dict:
    requested = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    prior = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date="0001-01-01",
        end_date=start_date,
        alias="jh",
        end_exclusive=True,
    )
    opening_sen = int(
        c.execute(
            "SELECT COALESCE(SUM(jl.debit-jl.kredit),0) "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"WHERE {prior.sql} AND jl.coa_kode=? "
            "AND jl.customer_kode=? AND jl.branch_id=?",
            prior.params + (control_coa_kode, customer_kode, branch_id),
        ).scalar()
        or 0
    )
    mutations = rows(
        c.execute(
            "SELECT jh.tanggal,jh.kode AS referensi,jl.customer_kode,"
            "COALESCE(cu.nama,jl.customer_kode) AS customer_nama,"
            "jh.keterangan,jl.debit AS mutasi_debit,jl.kredit AS mutasi_kredit "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            "LEFT JOIN customers cu ON cu.kode=jl.customer_kode "
            f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.customer_kode=? "
            "AND jl.branch_id=? ORDER BY jh.tanggal,jh.kode,jl.id",
            requested.params + (control_coa_kode, customer_kode, branch_id),
        ).fetchall()
    )
    running_sen = opening_sen
    total_debit_sen = 0
    total_credit_sen = 0
    output_rows = [
        {
            "tanggal": start_date,
            "referensi": "SALDO AWAL",
            "customer_kode": customer_kode,
            "customer_nama": mutations[0]["customer_nama"] if mutations else customer_kode,
            "keterangan": "Saldo Awal",
            "mutasi_debit": from_sen(0),
            "mutasi_kredit": from_sen(0),
            "saldo_berjalan": from_sen(opening_sen),
        }
    ]
    for mutation in mutations:
        debit_sen = int(mutation["mutasi_debit"])
        credit_sen = int(mutation["mutasi_kredit"])
        total_debit_sen += debit_sen
        total_credit_sen += credit_sen
        running_sen += debit_sen - credit_sen
        mutation["mutasi_debit"] = from_sen(debit_sen)
        mutation["mutasi_kredit"] = from_sen(credit_sen)
        mutation["saldo_berjalan"] = from_sen(running_sen)
        output_rows.append(mutation)
    return {
        "customer_kode": customer_kode,
        "control_coa_kode": control_coa_kode,
        "start_date": start_date,
        "end_date": end_date,
        "saldo_awal": from_sen(opening_sen),
        "rows": output_rows,
        "total_tagihan": from_sen(total_debit_sen),
        "total_dibayar": from_sen(total_credit_sen),
        "sisa_piutang": from_sen(running_sen),
    }


def accounts_receivable_summary(
    c,
    *,
    control_coa_kode: str,
    start_date: str,
    end_date: str,
    branch_id: int,
) -> dict:
    prior = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date="0001-01-01",
        end_date=start_date,
        alias="jh",
        end_exclusive=True,
    )
    requested = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    raw = rows(
        c.execute(
            "SELECT jl.customer_kode,COALESCE(cu.nama,jl.customer_kode) AS customer_nama,"
            "COALESCE(SUM(jl.sa_delta),0) AS saldo_awal,"
            "COALESCE(SUM(jl.tagihan),0) AS tagihan,"
            "COALESCE(SUM(jl.dibayar),0) AS dibayar "
            "FROM ("
            "  SELECT jl.customer_kode,(jl.debit-jl.kredit) AS sa_delta,0 AS tagihan,0 AS dibayar "
            "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"  WHERE {prior.sql} AND jl.coa_kode=? AND jl.branch_id=? "
            "    AND jl.customer_kode IS NOT NULL AND jl.customer_kode<>'' "
            "  UNION ALL "
            "  SELECT jl.customer_kode,0 AS sa_delta,jl.debit AS tagihan,jl.kredit AS dibayar "
            "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"  WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
            "    AND jl.customer_kode IS NOT NULL AND jl.customer_kode<>'' "
            ") jl "
            "LEFT JOIN customers cu ON cu.kode=jl.customer_kode "
            "GROUP BY jl.customer_kode,cu.nama ORDER BY customer_nama",
            prior.params
            + (control_coa_kode, branch_id)
            + requested.params
            + (control_coa_kode, branch_id),
        ).fetchall()
    )
    result_rows = []
    subledger_sen = 0
    for record in raw:
        opening_sen = int(record["saldo_awal"])
        billed_sen = int(record["tagihan"])
        paid_sen = int(record["dibayar"])
        ending_sen = opening_sen + billed_sen - paid_sen
        subledger_sen += ending_sen
        result_rows.append(
            {
                "customer_kode": record["customer_kode"],
                "customer_nama": record["customer_nama"],
                "saldo_awal": from_sen(opening_sen),
                "tagihan": from_sen(billed_sen),
                "dibayar": from_sen(paid_sen),
                "saldo_akhir": from_sen(ending_sen),
            }
        )
    control = general_ledger(
        c,
        coa_kode=control_coa_kode,
        start_date=start_date,
        end_date=end_date,
        branch_id=branch_id,
    )
    control_sen = int(control["saldo_akhir"] * 100)
    difference_sen = control_sen - subledger_sen
    return {
        "rows": result_rows,
        "control_coa_kode": control_coa_kode,
        "subledger_total": from_sen(subledger_sen),
        "gl_control_total": from_sen(control_sen),
        "difference": from_sen(difference_sen),
        "is_reconciled": difference_sen == 0,
    }


def accounts_payable_card(
    c,
    *,
    vendor_kode: str,
    control_coa_kode: str,
    start_date: str,
    end_date: str,
    branch_id: int,
) -> dict:
    requested = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    prior = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date="0001-01-01",
        end_date=start_date,
        alias="jh",
        end_exclusive=True,
    )
    opening_sen = int(
        c.execute(
            "SELECT COALESCE(SUM(jl.kredit-jl.debit),0) "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"WHERE {prior.sql} AND jl.coa_kode=? "
            "AND jl.vendor_kode=? AND jl.branch_id=?",
            prior.params + (control_coa_kode, vendor_kode, branch_id),
        ).scalar()
        or 0
    )
    mutations = rows(
        c.execute(
            "SELECT jh.tanggal,jh.kode AS referensi,jl.vendor_kode,"
            "COALESCE(ve.nama,jl.vendor_kode) AS vendor_nama,"
            "jh.keterangan,jl.debit AS mutasi_debit,jl.kredit AS mutasi_kredit "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            "LEFT JOIN vendors ve ON ve.kode=jl.vendor_kode "
            f"WHERE {requested.sql} AND jl.coa_kode=? AND jl.vendor_kode=? "
            "AND jl.branch_id=? ORDER BY jh.tanggal,jh.kode,jl.id",
            requested.params + (control_coa_kode, vendor_kode, branch_id),
        ).fetchall()
    )
    running_sen = opening_sen
    total_debit_sen = 0
    total_credit_sen = 0
    output_rows = [
        {
            "tanggal": start_date,
            "referensi": "SALDO AWAL",
            "vendor_kode": vendor_kode,
            "vendor_nama": mutations[0]["vendor_nama"] if mutations else vendor_kode,
            "keterangan": "Saldo Awal",
            "mutasi_debit": from_sen(0),
            "mutasi_kredit": from_sen(0),
            "saldo_berjalan": from_sen(opening_sen),
        }
    ]
    for mutation in mutations:
        debit_sen = int(mutation["mutasi_debit"])
        credit_sen = int(mutation["mutasi_kredit"])
        total_debit_sen += debit_sen
        total_credit_sen += credit_sen
        running_sen += credit_sen - debit_sen
        mutation["mutasi_debit"] = from_sen(debit_sen)
        mutation["mutasi_kredit"] = from_sen(credit_sen)
        mutation["saldo_berjalan"] = from_sen(running_sen)
        output_rows.append(mutation)
    return {
        "vendor_kode": vendor_kode,
        "control_coa_kode": control_coa_kode,
        "start_date": start_date,
        "end_date": end_date,
        "saldo_awal": from_sen(opening_sen),
        "rows": output_rows,
        "total_tagihan": from_sen(total_credit_sen),
        "total_dibayar": from_sen(total_debit_sen),
        "sisa_hutang": from_sen(running_sen),
    }


def accounts_payable_summary(
    c,
    *,
    control_coa_kode: str,
    start_date: str,
    end_date: str,
    branch_id: int,
) -> dict:
    prior = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date="0001-01-01",
        end_date=start_date,
        alias="jh",
        end_exclusive=True,
    )
    requested = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    raw = rows(
        c.execute(
            "SELECT jl.vendor_kode,COALESCE(ve.nama,jl.vendor_kode) AS vendor_nama,"
            "COALESCE(SUM(jl.sa_delta),0) AS saldo_awal,"
            "COALESCE(SUM(jl.tagihan),0) AS tagihan,"
            "COALESCE(SUM(jl.dibayar),0) AS dibayar "
            "FROM ("
            "  SELECT jl.vendor_kode,(jl.kredit-jl.debit) AS sa_delta,0 AS tagihan,0 AS dibayar "
            "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"  WHERE {prior.sql} AND jl.coa_kode=? AND jl.branch_id=? "
            "    AND jl.vendor_kode IS NOT NULL AND jl.vendor_kode<>'' "
            "  UNION ALL "
            "  SELECT jl.vendor_kode,0 AS sa_delta,jl.kredit AS tagihan,jl.debit AS dibayar "
            "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"  WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
            "    AND jl.vendor_kode IS NOT NULL AND jl.vendor_kode<>'' "
            ") jl "
            "LEFT JOIN vendors ve ON ve.kode=jl.vendor_kode "
            "GROUP BY jl.vendor_kode,ve.nama ORDER BY vendor_nama",
            prior.params
            + (control_coa_kode, branch_id)
            + requested.params
            + (control_coa_kode, branch_id),
        ).fetchall()
    )
    result_rows = []
    subledger_sen = 0
    for record in raw:
        opening_sen = int(record["saldo_awal"])
        billed_sen = int(record["tagihan"])
        paid_sen = int(record["dibayar"])
        ending_sen = opening_sen + billed_sen - paid_sen
        subledger_sen += ending_sen
        result_rows.append(
            {
                "vendor_kode": record["vendor_kode"],
                "vendor_nama": record["vendor_nama"],
                "saldo_awal": from_sen(opening_sen),
                "tagihan": from_sen(billed_sen),
                "dibayar": from_sen(paid_sen),
                "saldo_akhir": from_sen(ending_sen),
            }
        )
    control = general_ledger(
        c,
        coa_kode=control_coa_kode,
        start_date=start_date,
        end_date=end_date,
        branch_id=branch_id,
    )
    control_sen = int(control["saldo_akhir"] * 100)
    difference_sen = control_sen - subledger_sen
    return {
        "rows": result_rows,
        "control_coa_kode": control_coa_kode,
        "subledger_total": from_sen(subledger_sen),
        "gl_control_total": from_sen(control_sen),
        "difference": from_sen(difference_sen),
        "is_reconciled": difference_sen == 0,
    }


def tax_gl_recap(
    c,
    *,
    account_codes: list[str],
    start_date: str,
    end_date: str,
    branch_id: int,
) -> list[dict]:
    codes = list(dict.fromkeys(code for code in account_codes if code))
    if not codes:
        return []
    report_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    placeholders = ",".join("?" for _ in codes)
    result = rows(
        c.execute(
            "SELECT jl.coa_kode,c.nama,COALESCE(SUM(jl.debit),0) AS debit,"
            "COALESCE(SUM(jl.kredit),0) AS kredit "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            "JOIN coa c ON c.kode=jl.coa_kode "
            f"WHERE {report_filter.sql} AND jl.branch_id=? "
            f"AND jl.coa_kode IN ({placeholders}) "
            "GROUP BY jl.coa_kode,c.nama ORDER BY jl.coa_kode",
            report_filter.params + (branch_id,) + tuple(codes),
        ).fetchall()
    )
    for record in result:
        record["debit"] = from_sen(int(record["debit"]))
        record["kredit"] = from_sen(int(record["kredit"]))
    return result


def commercial_tax_summary(
    c,
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    branch_id: int,
    tax_filter: str | None = None,
    **kwargs,
) -> dict:
    # Support both (start_date, end_date) and (year, month) conventions
    if start_date is None and "year" in kwargs:
        start_date = kwargs["year"]
        end_date = kwargs.get("month")
    if start_date and len(start_date) == 4 and (end_date is None or len(end_date) <= 2):
        start_date, end_date = period_bounds(start_date, end_date)

    purchase_filter = build_report_filter(
        "purchase_invoices",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="pi",
    )
    sales_filter = build_report_filter(
        "sales_invoices",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="si",
    )
    payment_filter = build_report_filter(
        "payment_in_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="ph",
    )
    jh_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    extra_purchase = ""
    extra_sales = ""

    import json
    from core.settings import get_setting
    from core.tax_policy import classify_commercial_pph_treatment

    ppn_masukan_coa = get_setting(c, "akun_ppn_masukan", "")
    ppn_keluaran_coa = get_setting(c, "akun_ppn_keluaran", "")
    pph_dibayar_dimuka_coa = get_setting(c, "akun_pph_dibayar_dimuka", "")
    pph_final_konstruksi_coa = get_setting(c, "akun_beban_pph_final_konstruksi", "")
    pph_final_umkm_coa = get_setting(c, "akun_beban_pph_final_umkm", "")

    purchase_params = (ppn_masukan_coa,) + jh_filter.params + jh_filter.params + purchase_filter.params + (branch_id,)
    sales_params = jh_filter.params + jh_filter.params + sales_filter.params + (branch_id,)
    payment_jh_params = jh_filter.params + (branch_id,)
    payment_fb_params = payment_filter.params + (branch_id, branch_id)

    def _safe_json_dict(raw_val) -> dict:
        if isinstance(raw_val, dict):
            return raw_val
        if not raw_val or not isinstance(raw_val, str):
            return {}
        try:
            parsed = json.loads(raw_val)
            return parsed if isinstance(parsed, dict) else {}
        except Exception as exc:
            _log.warning("Gagal parsing JSON metadata di commercial_tax_summary: %s", exc)
            return {}

    # COA PPh penjualan harus dibuktikan dari jurnal yang BENAR-BENAR diposting
    # (bukan hanya dihitung ulang dari setelan saat laporan dijalankan).
    journal_pph_cache: dict[str, set] = {}

    def _posted_pph_debit_coas(journal_kode: str) -> set:
        if not journal_kode:
            return set()
        if journal_kode not in journal_pph_cache:
            journal_pph_cache[journal_kode] = {
                r["coa_kode"]
                for r in rows(
                    c.execute(
                        "SELECT jl.coa_kode FROM journal_lines jl "
                        "JOIN journal_header jh ON jh.kode = jl.header_kode "
                        f"WHERE jl.header_kode=? AND {jh_filter.sql} AND jl.debit>0 AND jl.keterangan LIKE 'PPh Pemotongan:%'",
                        (journal_kode, *jh_filter.params),
                    ).fetchall()
                )
            }
        return journal_pph_cache[journal_kode]

    pb1_candidate_coas = {
        r["coa_kode"]
        for r in rows(
            c.execute(
                "SELECT DISTINCT coa_kode FROM tax_rates "
                "WHERE is_active = 1 AND UPPER(jenis)='PB1' AND coa_kode IS NOT NULL AND coa_kode != '' "
                "UNION "
                "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
                "WHERE is_active = 1 AND UPPER(kode)='PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
            ).fetchall()
        )
    }

    journal_pb1_cache: dict[str, set] = {}

    def _posted_pb1_credit_coas(journal_kode: str) -> set:
        if not journal_kode:
            return set()
        if journal_kode not in journal_pb1_cache:
            pb1_conds = ["UPPER(COALESCE(jl.keterangan, '')) LIKE 'PAJAK DAERAH (PB1):%'"]
            pb1_params: list = [journal_kode, *jh_filter.params]
            if pb1_candidate_coas:
                sorted_pb1 = sorted(pb1_candidate_coas)
                ph_pb1 = ",".join("?" for _ in sorted_pb1)
                pb1_conds.append(f"jl.coa_kode IN ({ph_pb1})")
                pb1_params.extend(sorted_pb1)
            journal_pb1_cache[journal_kode] = {
                r["coa_kode"]
                for r in rows(
                    c.execute(
                        "SELECT jl.coa_kode FROM journal_lines jl "
                        "JOIN journal_header jh ON jh.kode = jl.header_kode "
                        f"WHERE jl.header_kode=? AND {jh_filter.sql} AND jl.kredit>0 AND ({' OR '.join(pb1_conds)})",
                        tuple(pb1_params),
                    ).fetchall()
                )
            }
        return journal_pb1_cache[journal_kode]

    ppn_candidate_coas = {
        r["coa_kode"]
        for r in rows(
            c.execute(
                "SELECT DISTINCT coa_kode FROM tax_rates WHERE UPPER(jenis)='PPN' AND coa_kode IS NOT NULL AND coa_kode != '' "
                "UNION "
                "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis WHERE UPPER(kode)='PPN' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
            ).fetchall()
        )
    }
    ppn_keluaran_candidate_coas = set(ppn_candidate_coas)
    if ppn_keluaran_coa:
        ppn_keluaran_candidate_coas.add(ppn_keluaran_coa)
    if ppn_masukan_coa:
        ppn_candidate_coas.add(ppn_masukan_coa)

    journal_ppn_out_cache: dict[tuple[str, str], set] = {}

    def _posted_ppn_out_coas(journal_kode: str, side: str = "kredit") -> set:
        if not journal_kode:
            return set()
        col = "kredit" if side == "kredit" else "debit"
        cache_key = (journal_kode, col)
        if cache_key not in journal_ppn_out_cache:
            conds = ["UPPER(COALESCE(jl.keterangan, '')) LIKE '%PPN%'"]
            params_q: list = [journal_kode]
            if ppn_keluaran_candidate_coas:
                sorted_ppn = sorted(ppn_keluaran_candidate_coas)
                ph_ppn = ",".join("?" for _ in sorted_ppn)
                conds.append(f"jl.coa_kode IN ({ph_ppn})")
                params_q.extend(sorted_ppn)
            journal_ppn_out_cache[cache_key] = {
                r["coa_kode"]
                for r in rows(
                    c.execute(
                        "SELECT jl.coa_kode FROM journal_lines jl "
                        "JOIN journal_header jh ON jh.kode = jl.header_kode "
                        f"WHERE jl.header_kode=? AND jh.is_active=1 AND jl.{col}>0 AND ({' OR '.join(conds)})",
                        tuple(params_q),
                    ).fetchall()
                )
            }
        return journal_ppn_out_cache[cache_key]

    journal_dp_wht_cache: dict[tuple[str, str], list[dict]] = {}

    def _posted_dp_wht_lines(journal_kode: str, side: str = "debit") -> list[dict]:
        if not journal_kode:
            return []
        col = "debit" if side == "debit" else "kredit"
        cache_key = (journal_kode, col)
        if cache_key not in journal_dp_wht_cache:
            journal_dp_wht_cache[cache_key] = rows(
                c.execute(
                    "SELECT jl.coa_kode, jl.keterangan FROM journal_lines jl "
                    "JOIN journal_header jh ON jh.kode = jl.header_kode "
                    f"WHERE jl.header_kode=? AND jh.is_active=1 AND jl.{col}>0 "
                    "AND UPPER(COALESCE(jl.keterangan, '')) LIKE 'POTONGAN PPH%'",
                    (journal_kode,),
                ).fetchall()
            )
        return journal_dp_wht_cache[cache_key]

    journal_ppn_proof_cache: dict[str, dict] = {}

    def _get_purchase_journal_tax_proof(journal_kode: str) -> dict:
        if not journal_kode:
            return {"is_active": False, "ppn_by_coa": {}, "ppn_debit_sen": 0, "non_ppn_debit_sen": 0}
        if journal_kode not in journal_ppn_proof_cache:
            j_rows = rows(
                c.execute(
                    "SELECT jl.coa_kode, COALESCE(SUM(jl.debit), 0) AS debit_sen "
                    "FROM journal_lines jl "
                    "JOIN journal_header jh ON jh.kode = jl.header_kode "
                    f"WHERE jl.header_kode=? AND {jh_filter.sql} AND jl.debit>0 "
                    "GROUP BY jl.coa_kode",
                    (journal_kode, *jh_filter.params),
                ).fetchall()
            )
            ppn_by_coa: dict[str, int] = {}
            non_ppn_debit_sen = 0
            for r in j_rows:
                coa_k = r["coa_kode"]
                d_sen = int(r["debit_sen"] or 0)
                if coa_k in ppn_candidate_coas:
                    ppn_by_coa[coa_k] = ppn_by_coa.get(coa_k, 0) + d_sen
                else:
                    non_ppn_debit_sen += d_sen
            journal_ppn_proof_cache[journal_kode] = {
                "is_active": bool(j_rows),
                "ppn_by_coa": ppn_by_coa,
                "ppn_debit_sen": sum(ppn_by_coa.values()),
                "non_ppn_debit_sen": non_ppn_debit_sen,
            }
        return journal_ppn_proof_cache[journal_kode]

    sales_line_base_sen = rows(
        c.execute(
            "SELECT COALESCE(SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)), 0) "
            "AS sales_line_base_sen "
            "FROM sales_invoices si "
            "JOIN sales_invoice_lines sil ON sil.header_kode=si.kode "
            f"WHERE {sales_filter.sql} AND sil.branch_id=?",
            sales_filter.params + (branch_id,),
        ).fetchall()
    )[0]["sales_line_base_sen"]

    raw_data = rows(
        c.execute(
            "SELECT pi.tanggal, pi.kode AS no_invoice, 'PURCHASE' AS source_type, "
            "COALESCE(v.nama, pi.vendor_kode) AS partner_nama, COALESCE(v.npwp, '') AS partner_npwp, "
            "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
            "CASE WHEN UPPER(tj.kode) = 'PPN' THEN COALESCE(NULLIF(?, ''), tr.coa_kode, tj.default_coa_kode, '') "
            "     ELSE COALESCE(tr.coa_kode, tj.default_coa_kode, '') END AS coa_kode, "
            "(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS dpp_sen, pilt.tax_nominal AS pajak_sen, "
            f"'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = pi.journal_kode AND {jh_filter.sql} LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('purchase_invoices', 'purchase_invoice') AND jh.source_kode = pi.kode AND {jh_filter.sql} LIMIT 1), '') AS journal_kode "
            "FROM purchase_invoices pi "
            "JOIN purchase_invoice_lines pil ON pil.header_kode=pi.kode "
            "JOIN purchase_invoice_line_taxes pilt ON pilt.invoice_kode=pil.header_kode AND pilt.line_id=pil.id "
            "JOIN tax_rates tr ON tr.kode=pilt.tax_rate_kode "
            "JOIN tax_jenis tj ON tj.kode=tr.jenis "
            "LEFT JOIN vendors v ON v.kode=pi.vendor_kode "
            f"WHERE {purchase_filter.sql} AND pil.branch_id=? AND pilt.tax_nominal<>0 "
            "UNION ALL "
            "SELECT si.tanggal, si.kode AS no_invoice, 'SALES' AS source_type, "
            "COALESCE(cu.nama, si.customer_kode) AS partner_nama, COALESCE(cu.npwp, '') AS partner_npwp, "
            "tr.kode AS kode_pajak, tr.jenis AS tax_jenis, "
            "COALESCE(tr.coa_kode, tj.default_coa_kode, '') AS coa_kode, "
            "(sil.nominal - COALESCE(sil.nominal_diskon, 0)) AS dpp_sen, silt.tax_nominal AS pajak_sen, "
            f"'' AS link_02, COALESCE((SELECT jh.kode FROM journal_header jh WHERE jh.kode = si.journal_kode AND {jh_filter.sql} LIMIT 1), (SELECT jh.kode FROM journal_header jh WHERE jh.source_type IN ('sales_invoices', 'sales_invoice') AND jh.source_kode = si.kode AND {jh_filter.sql} LIMIT 1), '') AS journal_kode "
            "FROM sales_invoices si "
            "JOIN sales_invoice_lines sil ON sil.header_kode=si.kode "
            "JOIN sales_invoice_line_taxes silt ON silt.invoice_kode=sil.header_kode AND silt.line_id=sil.id "
            "JOIN tax_rates tr ON tr.kode=silt.tax_rate_kode "
            "JOIN tax_jenis tj ON tj.kode=tr.jenis "
            "LEFT JOIN customers cu ON cu.kode=si.customer_kode "
            f"WHERE {sales_filter.sql} AND sil.branch_id=? AND silt.tax_nominal<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, ph.kode AS no_invoice, 'SALES_PAYMENT' AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
            "JOIN journal_header jh ON jh.kode=ph.journal_kode AND jh.branch_id=ph.branch_id "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            f"WHERE tle.modul_sumber='sales_payment_wht' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT ph.tanggal, ph.kode AS no_invoice, 'SALES_PAYMENT' AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, '' AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            f"WHERE tle.modul_sumber='sales_payment_wht' AND {payment_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "AND (ph.journal_kode IS NULL OR ph.journal_kode='' OR NOT EXISTS (SELECT 1 FROM journal_header jh_ex WHERE jh_ex.kode=ph.journal_kode AND jh_ex.branch_id=?)) "
            "UNION ALL "
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'SALES_PAYMENT_VOID' AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN journal_header jh ON jh.kode=tle.link_01 "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            f"WHERE tle.modul_sumber='sales_payment_wht_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
            "CASE WHEN tle.modul_sumber='customer_dp' THEN 'CUSTOMER_DP' ELSE 'CUSTOMER_DP_VOID' END AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "LEFT JOIN payment_in_header ph ON tle.modul_sumber='customer_dp' AND ph.kode=tle.no_dokumen AND ph.branch_id=tle.branch_id "
            "JOIN journal_header jh ON jh.kode=CASE WHEN tle.modul_sumber='customer_dp' THEN COALESCE(NULLIF(tle.link_01, ''), ph.journal_kode) ELSE tle.link_01 END "
            "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), ph.customer_kode) "
            f"WHERE tle.modul_sumber IN ('customer_dp', 'customer_dp_void') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, COALESCE(ph.kode, tle.no_dokumen) AS no_invoice, 'CUSTOMER_DP_WHT' AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN journal_header jh ON jh.kode=tle.link_01 "
            "LEFT JOIN payment_in_header ph ON ph.branch_id=tle.branch_id AND (ph.journal_kode=jh.kode OR ph.kode=jh.source_kode) "
            "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), ph.customer_kode) "
            f"WHERE tle.modul_sumber='customer_dp_wht' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_WHT_VOID' AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPH' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN journal_header jh ON jh.kode=tle.link_01 "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            f"WHERE tle.modul_sumber='customer_dp_wht_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
            "CASE WHEN tle.modul_sumber='contractor_billing' THEN 'CONTRACTOR_BILLING' ELSE 'CONTRACTOR_RETENTION' END AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode, kw.customer_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "LEFT JOIN kwitansi kw ON kw.kode=tle.no_dokumen AND kw.branch_id=tle.branch_id "
            "JOIN journal_header jh ON jh.kode=COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01) "
            "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), kw.customer_kode) "
            f"WHERE tle.modul_sumber IN ('contractor_billing', 'contractor_billing_retention') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
            "CASE WHEN tle.modul_sumber='contractor_billing_void' THEN 'CONTRACTOR_BILLING_VOID' ELSE 'CONTRACTOR_RETENTION_VOID' END AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN journal_header jh ON jh.kode=tle.link_01 "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            f"WHERE tle.modul_sumber IN ('contractor_billing_void', 'contractor_billing_retention_void') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "UNION ALL "
            "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, 'CUSTOMER_DP_APPLY_VOID' AS source_type, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
            "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
            "'' AS coa_kode, "
            "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
            "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
            "FROM tax_ledger_entries tle "
            "JOIN journal_header jh ON jh.kode=tle.link_01 "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            f"WHERE tle.modul_sumber='customer_dp_apply_void' AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "ORDER BY tanggal, no_invoice, source_type, kode_pajak",
            purchase_params
            + sales_params
            + payment_jh_params
            + payment_fb_params
            + (jh_filter.params + (branch_id,)) * 7,
        ).fetchall()
    )

    # Baris customer_dp_apply menyimpan journal_kode pada JSON tle.link_02:
    # parse link_02 di Python lalu filter lewat journal_header cut-off (ANSI-SQL portabel tanpa operator JSON SQL).
    dp_apply_candidates = rows(
        c.execute(
            "SELECT tle.no_dokumen, tle.partner_kode, tle.npwp_saat_transaksi, "
            "tle.dpp_sen, tle.tax_nominal_sen, tle.tax_jenis_kode, COALESCE(tle.link_02, '') AS link_02, "
            "COALESCE(cu.nama, tle.partner_kode) AS partner_nama, "
            "COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp "
            "FROM tax_ledger_entries tle "
            "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
            "WHERE tle.modul_sumber='customer_dp_apply' AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
            "ORDER BY tle.id ASC",
            (branch_id,),
        ).fetchall()
    )
    if dp_apply_candidates:
        apply_parsed: list[tuple[dict, str]] = []
        apply_jnl_kodes: set[str] = set()
        for app_r in dp_apply_candidates:
            app_meta = _safe_json_dict(app_r.get("link_02"))
            jnl_k = str(app_meta.get("journal_kode") or "").strip()
            if jnl_k:
                apply_parsed.append((app_r, jnl_k))
                apply_jnl_kodes.add(jnl_k)
        valid_apply_jh: dict[str, str] = {}
        sorted_apply_jnl = sorted(apply_jnl_kodes)
        for idx in range(0, len(sorted_apply_jnl), 200):
            chunk = sorted_apply_jnl[idx : idx + 200]
            ph_jnl = ",".join("?" for _ in chunk)
            for jh_r in rows(
                c.execute(
                    f"SELECT jh.kode, jh.tanggal FROM journal_header jh WHERE {jh_filter.sql} AND jh.kode IN ({ph_jnl})",
                    jh_filter.params + tuple(chunk),
                ).fetchall()
            ):
                valid_apply_jh[jh_r["kode"]] = str(jh_r["tanggal"] or "")[:10]
        for app_r, jnl_k in apply_parsed:
            if jnl_k in valid_apply_jh:
                raw_data.append(
                    {
                        "tanggal": valid_apply_jh[jnl_k],
                        "no_invoice": app_r["no_dokumen"],
                        "source_type": "CUSTOMER_DP_APPLY",
                        "partner_nama": app_r["partner_nama"],
                        "partner_npwp": app_r["partner_npwp"],
                        "kode_pajak": "PPN",
                        "tax_jenis": app_r["tax_jenis_kode"] or "PPN",
                        "coa_kode": "",
                        "dpp_sen": int(app_r["dpp_sen"] or 0),
                        "pajak_sen": int(app_r["tax_nominal_sen"] or 0),
                        "link_02": app_r["link_02"],
                        "journal_kode": jnl_k,
                    }
                )

    def _prewarm_commercial_tax_caches() -> tuple[dict[int, dict], dict[str, str], dict[str, dict], dict[str, int]]:
        from core.utils import iter_chunks
        all_jnl_kodes = sorted(
            {str(r.get("journal_kode") or "").strip() for r in raw_data if str(r.get("journal_kode") or "").strip()}
        )
        void_dp_jnl_kodes = sorted(
            {
                str(r.get("journal_kode") or "").strip()
                for r in raw_data
                if r.get("source_type") == "CUSTOMER_DP_WHT_VOID" and str(r.get("journal_kode") or "").strip()
            }
        )
        dp_jnl_kodes = sorted(
            {
                str(r.get("journal_kode") or "").strip()
                for r in raw_data
                if r.get("source_type") == "CUSTOMER_DP_WHT" and str(r.get("journal_kode") or "").strip()
            }
        )

        jh_reversal_map: dict[str, str] = {}
        for chunk in iter_chunks(void_dp_jnl_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            for jr in rows(c.execute(
                f"SELECT kode, reversal_of_kode FROM journal_header WHERE branch_id=? AND kode IN ({ph})",
                (branch_id, *chunk),
            ).fetchall()):
                if jr.get("reversal_of_kode"):
                    jh_reversal_map[jr["kode"]] = str(jr["reversal_of_kode"]).strip()

        pay_lookup_jnls = sorted(set(dp_jnl_kodes) | set(jh_reversal_map.values()))
        pay_link02_by_jnl: dict[str, str] = {}
        for chunk in iter_chunks(pay_lookup_jnls, 500):
            ph = ",".join("?" for _ in chunk)
            for pr in rows(c.execute(
                f"SELECT journal_kode, link_02 FROM payment_in_header WHERE branch_id=? AND journal_kode IN ({ph})",
                (branch_id, *chunk),
            ).fetchall()):
                jk = str(pr.get("journal_kode") or "").strip()
                if jk and jk not in pay_link02_by_jnl and pr.get("link_02"):
                    pay_link02_by_jnl[jk] = pr["link_02"]

        void_orig_ids: set[int] = set()
        for r_row in raw_data:
            if r_row.get("source_type") in ("SALES_PAYMENT_VOID", "CUSTOMER_DP_WHT_VOID"):
                m_dict = _safe_json_dict(r_row.get("link_02"))
                oid = m_dict.get("original_tax_entry_id")
                if oid is not None:
                    try:
                        void_orig_ids.add(int(oid))
                    except (TypeError, ValueError):
                        pass

        orig_tle_map: dict[int, dict] = {}
        for chunk in iter_chunks(sorted(void_orig_ids), 500):
            ph = ",".join("?" for _ in chunk)
            for tr_r in rows(c.execute(
                f"SELECT id, link_01, link_02 FROM tax_ledger_entries WHERE branch_id=? AND id IN ({ph})",
                (branch_id, *chunk),
            ).fetchall()):
                orig_tle_map[int(tr_r["id"])] = tr_r

        for jk in all_jnl_kodes:
            journal_pph_cache[jk] = set()
            journal_pb1_cache[jk] = set()
            journal_ppn_out_cache[(jk, "kredit")] = set()
            journal_ppn_out_cache[(jk, "debit")] = set()
            journal_dp_wht_cache[(jk, "debit")] = []
            journal_dp_wht_cache[(jk, "kredit")] = []

        proof_acc: dict[str, dict] = {
            jk: {"is_active": False, "ppn_by_coa": {}, "non_ppn_debit_sen": 0}
            for jk in all_jnl_kodes
        }
        cutoff_valid_jnls: set[str] = set()
        for chunk in iter_chunks(all_jnl_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            for cr in rows(c.execute(
                f"SELECT jh.kode FROM journal_header jh WHERE {jh_filter.sql} AND jh.kode IN ({ph})",
                jh_filter.params + tuple(chunk),
            ).fetchall()):
                cutoff_valid_jnls.add(cr["kode"])
            jl_rows = rows(c.execute(
                f"SELECT jl.header_kode, jl.coa_kode, jl.debit, jl.kredit, jl.keterangan, "
                f"       jh.is_void, COALESCE(jh.is_active, 1) AS is_active "
                f"FROM journal_lines jl "
                f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                f"WHERE jl.header_kode IN ({ph})",
                tuple(chunk),
            ).fetchall())
            for jr in jl_rows:
                jk = jr["header_kode"]
                coa_k = jr["coa_kode"]
                d_sen = int(jr.get("debit") or 0)
                k_sen = int(jr.get("kredit") or 0)
                ket_str = str(jr.get("keterangan") or "")
                ket_upper = ket_str.upper()
                in_cutoff = jk in cutoff_valid_jnls
                is_act = int(jr.get("is_active") or 0)

                if in_cutoff and d_sen > 0:
                    pa = proof_acc[jk]
                    pa["is_active"] = True
                    if coa_k in ppn_candidate_coas:
                        pa["ppn_by_coa"][coa_k] = pa["ppn_by_coa"].get(coa_k, 0) + d_sen
                    else:
                        pa["non_ppn_debit_sen"] += d_sen
                    if ket_upper.startswith("PPH PEMOTONGAN:"):
                        journal_pph_cache[jk].add(coa_k)

                if in_cutoff and k_sen > 0:
                    if ket_upper.startswith("PAJAK DAERAH (PB1):") or coa_k in pb1_candidate_coas:
                        journal_pb1_cache[jk].add(coa_k)

                if is_act == 1:
                    if k_sen > 0:
                        if "PPN" in ket_upper or coa_k in ppn_keluaran_candidate_coas:
                            journal_ppn_out_cache[(jk, "kredit")].add(coa_k)
                        if ket_upper.startswith("POTONGAN PPH"):
                            journal_dp_wht_cache[(jk, "kredit")].append({"coa_kode": coa_k, "keterangan": ket_str})
                    if d_sen > 0:
                        if "PPN" in ket_upper or coa_k in ppn_keluaran_candidate_coas:
                            journal_ppn_out_cache[(jk, "debit")].add(coa_k)
                        if ket_upper.startswith("POTONGAN PPH"):
                            journal_dp_wht_cache[(jk, "debit")].append({"coa_kode": coa_k, "keterangan": ket_str})

        for jk, pa in proof_acc.items():
            journal_ppn_proof_cache[jk] = {
                "is_active": pa["is_active"],
                "ppn_by_coa": pa["ppn_by_coa"],
                "ppn_debit_sen": sum(pa["ppn_by_coa"].values()),
                "non_ppn_debit_sen": pa["non_ppn_debit_sen"],
            }

        pur_ppn_invs = sorted(
            {
                r["no_invoice"]
                for r in raw_data
                if r.get("source_type") == "PURCHASE" and (r.get("tax_jenis") or "").upper() == "PPN" and r.get("no_invoice")
            }
        )
        pur_line_net_map: dict[str, int] = {}
        for chunk in iter_chunks(pur_ppn_invs, 500):
            ph = ",".join("?" for _ in chunk)
            for lr in rows(c.execute(
                f"SELECT header_kode, COALESCE(SUM(nominal - COALESCE(nominal_diskon, 0)), 0) AS net_sen "
                f"FROM purchase_invoice_lines WHERE header_kode IN ({ph}) GROUP BY header_kode",
                tuple(chunk),
            ).fetchall()):
                pur_line_net_map[lr["header_kode"]] = int(lr["net_sen"] or 0)

        return orig_tle_map, jh_reversal_map, pay_link02_by_jnl, pur_line_net_map

    _orig_tle_map, _jh_reversal_map, _pay_link02_by_jnl, _pur_line_net_map = _prewarm_commercial_tax_caches()

    def _resolve_dp_wht_entry_meta(record: dict, *, is_void: bool) -> tuple[str, str, bool, str]:
        meta = _safe_json_dict(record.get("link_02"))
        orig_meta = _safe_json_dict(meta.get("original_link_02")) if is_void else {}
        jnl_k = str(record.get("journal_kode") or "").strip()

        meta_jenis = str(meta.get("pph_jenis") or orig_meta.get("pph_jenis") or "").strip()
        meta_coa = str(meta.get("pph_coa_kode") or orig_meta.get("pph_coa_kode") or "").strip()

        if is_void and (not meta_jenis or not meta_coa):
            orig_id = meta.get("original_tax_entry_id")
            if orig_id is not None:
                try:
                    orig_row = _orig_tle_map.get(int(orig_id))
                    if orig_row:
                        o_m = _safe_json_dict(orig_row["link_02"])
                        meta_jenis = meta_jenis or str(o_m.get("pph_jenis") or "").strip()
                        meta_coa = meta_coa or str(o_m.get("pph_coa_kode") or "").strip()
                except (TypeError, ValueError):
                    pass

        if not meta_jenis or not meta_coa:
            ph_link02 = None
            if jnl_k:
                lookup_jk = _jh_reversal_map.get(jnl_k, "") if is_void else jnl_k
                if lookup_jk:
                    ph_link02 = _pay_link02_by_jnl.get(lookup_jk)
            if ph_link02:
                ph_m = _safe_json_dict(ph_link02)
                meta_jenis = meta_jenis or str(ph_m.get("pph_jenis") or "").strip()
                meta_coa = meta_coa or str(ph_m.get("pph_coa_kode") or "").strip()

        gl_lines = _posted_dp_wht_lines(jnl_k, side="kredit" if is_void else "debit")
        gl_coas = [str(r["coa_kode"] or "").strip() for r in gl_lines if str(r.get("coa_kode") or "").strip()]
        if not meta_coa and len(set(gl_coas)) == 1:
            meta_coa = gl_coas[0]
        if not meta_jenis and gl_lines:
            ket_up = str(gl_lines[0].get("keterangan") or "").strip().upper()
            if ket_up.startswith("POTONGAN PPH "):
                parts = ket_up.split()
                if len(parts) >= 3 and parts[2] not in ("DP", "(BUPOT:"):
                    meta_jenis = parts[2]

        if meta_jenis and meta_coa:
            in_gl = meta_coa in set(gl_coas)
            return meta_jenis, meta_coa, True, ("JURNAL" if in_gl else "METADATA_PELUNASAN")
        return (meta_jenis or "TIDAK_DIKETAHUI"), meta_coa, False, "TIDAK_ADA"

    def _resolve_sales_payment_wht_meta(record: dict, *, is_void: bool) -> tuple[str, str, bool, str]:
        meta = _safe_json_dict(record.get("link_02"))
        orig_meta = _safe_json_dict(meta.get("original_link_02")) if is_void else {}
        meta_jenis = str(orig_meta.get("pph_jenis") or meta.get("pph_jenis") or "").strip()
        meta_coa = str(orig_meta.get("pph_coa_kode") or meta.get("pph_coa_kode") or "").strip()
        if is_void and (not meta_jenis or not meta_coa) and meta.get("original_tax_entry_id") is not None:
            try:
                orig_row = _orig_tle_map.get(int(meta["original_tax_entry_id"]))
                if orig_row:
                    o_m = _safe_json_dict(orig_row["link_02"])
                    meta_jenis = meta_jenis or str(o_m.get("pph_jenis") or "").strip()
                    meta_coa = meta_coa or str(o_m.get("pph_coa_kode") or "").strip()
            except (TypeError, ValueError):
                pass
        if meta_jenis and meta_coa:
            return meta_jenis, meta_coa, True, "METADATA_PELUNASAN"
        return (meta_jenis or "TIDAK_DIKETAHUI"), meta_coa, False, "TIDAK_ADA"

    tax_filter_clean = tax_filter.strip().upper() if tax_filter else ""
    by_tax: dict[str, dict] = {}
    commercial_by_coa: dict[str, int] = {}
    data = []
    unknown_tax_sen = 0
    unknown_row_count = 0
    total_ppn_dokumen_sen = 0
    total_ppn_masukan_gl_sen = 0
    total_ppn_diserap_sen = 0
    total_ppn_belum_diposting_sen = 0
    total_ppn_selisih_gl_sen = 0

    # Hitung agregat nilai bersih baris faktur pembelian dan kuota jurnal per faktur untuk pembuktian nilai jurnal
    purchase_inv_quota: dict[str, dict] = {}
    for r_row in raw_data:
        if r_row["source_type"] == "PURCHASE" and (r_row.get("tax_jenis") or "").upper() == "PPN":
            inv_k = r_row["no_invoice"]
            if inv_k not in purchase_inv_quota:
                j_proof = _get_purchase_journal_tax_proof(r_row.get("journal_kode"))
                dpp_tot = _pur_line_net_map.get(inv_k, int(r_row["dpp_sen"] or 0))
                purchase_inv_quota[inv_k] = {
                    "is_active": j_proof["is_active"],
                    "ppn_by_coa": dict(j_proof["ppn_by_coa"]),
                    "rem_ppn_sen": int(j_proof["ppn_debit_sen"]),
                    "rem_absorbed_sen": max(0, int(j_proof["non_ppn_debit_sen"]) - dpp_tot),
                }

    for record in raw_data:
        record["tanggal"] = str(record.get("tanggal") or "")[:10]
        src_type = record["source_type"]
        # 1. Resolve COA and tax code consistently across modules
        if src_type == "SALES":
            tax_j = (record.get("tax_jenis") or "").upper()
            if tax_j == "PPN":
                record["coa_kode"] = ppn_keluaran_coa or record["coa_kode"]
            elif tax_j == "PB1":
                posted_pb1_coas = _posted_pb1_credit_coas(record.get("journal_kode"))
                if record["coa_kode"] in posted_pb1_coas:
                    record["coa_terverifikasi"] = True
                    record["coa_sumber"] = "JURNAL"
                elif len(posted_pb1_coas) == 1:
                    record["coa_kode"] = next(iter(posted_pb1_coas))
                    record["coa_terverifikasi"] = True
                    record["coa_sumber"] = "JURNAL"
                else:
                    record["coa_terverifikasi"] = False
                    record["coa_sumber"] = "MASTER_PAJAK" if record["coa_kode"] else "SETELAN_SAAT_INI"
            else:
                treatment = classify_commercial_pph_treatment(record["kode_pajak"])
                if treatment == "PPH_FINAL":
                    record["coa_kode"] = pph_final_konstruksi_coa or record["coa_kode"]
                elif treatment == "PPH_FINAL_UMKM":
                    record["coa_kode"] = pph_final_umkm_coa or record["coa_kode"]
                else:
                    record["coa_kode"] = pph_dibayar_dimuka_coa or record["coa_kode"]

                posted_coas = _posted_pph_debit_coas(record.get("journal_kode"))
                if record["coa_kode"] in posted_coas:
                    record["coa_terverifikasi"] = True
                    record["coa_sumber"] = "JURNAL"
                elif len(posted_coas) == 1:
                    # Setelan akun berubah sejak posting: akun nyata di jurnal yang berlaku.
                    record["coa_kode"] = next(iter(posted_coas))
                    record["coa_terverifikasi"] = True
                    record["coa_sumber"] = "JURNAL"
                else:
                    # Tidak ada bukti di jurnal: tetap tampil (akan muncul sebagai selisih), tetapi ditandai.
                    record["coa_terverifikasi"] = False
                    record["coa_sumber"] = "SETELAN_SAAT_INI"
        elif src_type in ("SALES_PAYMENT", "SALES_PAYMENT_VOID"):
            k_pajak, coa_k, verif, sumber = _resolve_sales_payment_wht_meta(
                record, is_void=(src_type == "SALES_PAYMENT_VOID")
            )
            record["kode_pajak"] = k_pajak
            record["coa_kode"] = coa_k
            record["coa_terverifikasi"] = verif
            record["coa_sumber"] = sumber
        elif src_type in ("CUSTOMER_DP_WHT", "CUSTOMER_DP_WHT_VOID"):
            k_pajak, coa_k, verif, sumber = _resolve_dp_wht_entry_meta(
                record, is_void=(src_type == "CUSTOMER_DP_WHT_VOID")
            )
            record["kode_pajak"] = k_pajak
            record["coa_kode"] = coa_k
            record["coa_terverifikasi"] = verif
            record["coa_sumber"] = sumber
        elif src_type in (
            "CUSTOMER_DP",
            "CUSTOMER_DP_VOID",
            "CUSTOMER_DP_APPLY",
            "CUSTOMER_DP_APPLY_VOID",
            "CONTRACTOR_BILLING",
            "CONTRACTOR_BILLING_VOID",
            "CONTRACTOR_RETENTION",
            "CONTRACTOR_RETENTION_VOID",
        ):
            gl_side = (
                "debit"
                if src_type in ("CUSTOMER_DP_APPLY", "CUSTOMER_DP_VOID", "CONTRACTOR_BILLING_VOID", "CONTRACTOR_RETENTION_VOID")
                else "kredit"
            )
            posted_ppn_coas = _posted_ppn_out_coas(record.get("journal_kode"), side=gl_side)
            if ppn_keluaran_coa and ppn_keluaran_coa in posted_ppn_coas:
                record["coa_kode"] = ppn_keluaran_coa
                record["coa_terverifikasi"] = True
                record["coa_sumber"] = "JURNAL"
            elif len(posted_ppn_coas) == 1:
                record["coa_kode"] = next(iter(posted_ppn_coas))
                record["coa_terverifikasi"] = True
                record["coa_sumber"] = "JURNAL"
            else:
                record["coa_kode"] = ppn_keluaran_coa or ""
                record["coa_terverifikasi"] = False
                record["coa_sumber"] = "SETELAN_SAAT_INI"
        elif src_type == "PURCHASE":
            if (record.get("tax_jenis") or "").upper() == "PPN":
                inv_k = record["no_invoice"]
                t_sen = int(record["pajak_sen"] or 0)
                quota = purchase_inv_quota.get(inv_k, {"is_active": False, "ppn_by_coa": {}, "rem_ppn_sen": 0, "rem_absorbed_sen": 0})
                if quota["is_active"]:
                    if quota["rem_ppn_sen"] >= t_sen and t_sen > 0:
                        quota["rem_ppn_sen"] -= t_sen
                        ppn_coas = quota["ppn_by_coa"]
                        if record["coa_kode"] in ppn_coas and ppn_coas[record["coa_kode"]] > 0:
                            pass
                        elif len(ppn_coas) == 1:
                            record["coa_kode"] = next(iter(ppn_coas))
                        elif ppn_coas:
                            record["coa_kode"] = sorted(ppn_coas.keys())[0]
                        record["coa_terverifikasi"] = True
                        record["coa_sumber"] = "JURNAL"
                        record["ppn_terposting"] = True
                        record["status_pembebanan"] = "TERPOSTING_PPN_MASUKAN"
                    elif quota["rem_absorbed_sen"] >= t_sen and t_sen > 0:
                        quota["rem_absorbed_sen"] -= t_sen
                        record["coa_kode"] = ""
                        record["coa_terverifikasi"] = True
                        record["coa_sumber"] = "DISERAP_BIAYA"
                        record["ppn_terposting"] = False
                        record["status_pembebanan"] = "DISERAP_BIAYA"
                    else:
                        record["coa_terverifikasi"] = False
                        record["coa_sumber"] = "SELISIH_JURNAL"
                        record["ppn_terposting"] = False
                        record["status_pembebanan"] = "SELISIH_JURNAL"
                else:
                    record["coa_terverifikasi"] = False
                    record["coa_sumber"] = "SETELAN_SAAT_INI"
                    record["ppn_terposting"] = False
                    record["status_pembebanan"] = "BELUM_DIPOSTING"
            elif (record.get("tax_jenis") or "").upper() == "PB1":
                record["coa_kode"] = ""
                record["coa_terverifikasi"] = True
                record["coa_sumber"] = "DISERAP_BIAYA"
                record["ppn_terposting"] = False
                record["status_pembebanan"] = "DISERAP_BIAYA"
            else:
                record["coa_terverifikasi"] = True
                record["coa_sumber"] = "MASTER_PAJAK"
                record["ppn_terposting"] = False
                record["status_pembebanan"] = "POTONGAN_WHT"

        # 2. Dialect-free, clean tax_filter
        if tax_filter_clean:
            matches_filter = (
                tax_filter_clean in record["kode_pajak"].upper()
                or tax_filter_clean in (record.get("tax_jenis") or "").upper()
            )
            if not matches_filter:
                continue

        data.append(record)
        code = record["kode_pajak"]
        dpp_sen = int(record["dpp_sen"])
        tax_sen = int(record["pajak_sen"])
        summary = by_tax.setdefault(
            code,
            {"kode_pajak": code, "total_dpp_sen": 0, "total_pajak_sen": 0},
        )
        summary["total_dpp_sen"] += dpp_sen
        summary["total_pajak_sen"] += tax_sen
        if src_type == "PURCHASE" and (record.get("tax_jenis") or "").upper() == "PPN":
            total_ppn_dokumen_sen += tax_sen
            status_beban = record.get("status_pembebanan")
            if record.get("ppn_terposting"):
                total_ppn_masukan_gl_sen += tax_sen
            elif status_beban == "DISERAP_BIAYA":
                total_ppn_diserap_sen += tax_sen
            elif status_beban == "BELUM_DIPOSTING":
                total_ppn_belum_diposting_sen += tax_sen
            elif status_beban == "SELISIH_JURNAL":
                total_ppn_selisih_gl_sen += tax_sen
        coa_k = record["coa_kode"]
        if coa_k:
            # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-53] Pertahankan tanda berarah agar baris reversal/offset negatif mengurangi saldo pajak.
            commercial_by_coa[coa_k] = commercial_by_coa.get(coa_k, 0) + tax_sen
        elif src_type in ("SALES_PAYMENT", "SALES_PAYMENT_VOID", "CUSTOMER_DP_WHT", "CUSTOMER_DP_WHT_VOID"):
            unknown_tax_sen += tax_sen
            unknown_row_count += 1

    data.sort(
        key=lambda item: (
            str(item.get("tanggal") or ""),
            str(item.get("no_invoice") or ""),
            str(item.get("source_type") or ""),
            str(item.get("kode_pajak") or ""),
        )
    )

    coa_list = list(commercial_by_coa)
    coa_normal_map: dict[str, str] = {}
    if coa_list:
        ph_coa = ",".join("?" for _ in coa_list)
        for c_row in rows(
            c.execute(
                "SELECT c.kode, UPPER(COALESCE(cat.normal_balance, 'D')) AS normal_balance "
                "FROM coa c LEFT JOIN coa_categories cat ON cat.id = c.category_id "
                f"WHERE c.kode IN ({ph_coa})",
                tuple(coa_list),
            ).fetchall()
        ):
            coa_normal_map[c_row["kode"]] = c_row["normal_balance"]

    gl_rows = tax_gl_recap(
        c,
        account_codes=coa_list,
        start_date=start_date,
        end_date=end_date,
        branch_id=branch_id,
    )
    gl_by_coa: dict[str, int] = {}
    for record in gl_rows:
        nb = coa_normal_map.get(record["coa_kode"], "D")
        debit_sen = to_sen(record["debit"])
        kredit_sen = to_sen(record["kredit"])
        gl_by_coa[record["coa_kode"]] = (kredit_sen - debit_sen) if nb == "K" else (debit_sen - kredit_sen)
    reconciliation = []
    for coa_kode in sorted(commercial_by_coa):
        commercial_sen = commercial_by_coa[coa_kode]
        gl_sen = gl_by_coa.get(coa_kode, 0)
        difference_sen = gl_sen - commercial_sen
        reconciliation.append(
            {
                "coa_kode": coa_kode,
                "commercial_tax_sen": commercial_sen,
                "gl_net_sen": gl_sen,
                "difference_sen": difference_sen,
                "is_reconciled": difference_sen == 0,
            }
        )
    if unknown_row_count:
        # Potongan pelunasan tanpa jenis/akun yang terbaca tidak boleh disembunyikan:
        # tampil sebagai selisih yang wajib ditelusuri.
        reconciliation.append(
            {
                "coa_kode": "TIDAK_DIKETAHUI",
                "commercial_tax_sen": unknown_tax_sen,
                "gl_net_sen": 0,
                "difference_sen": -unknown_tax_sen,
                "is_reconciled": False,
                "row_count": unknown_row_count,
            }
        )
    return {
        "data": data,
        "summary": [by_tax[key] for key in sorted(by_tax)],
        "reconciliation": reconciliation,
        "is_reconciled": all(item["is_reconciled"] for item in reconciliation),
        "sales_line_base_sen": int(sales_line_base_sen),
        "tax_breakdown": {
            "total_ppn_dokumen_sen": total_ppn_dokumen_sen,
            "total_ppn_masukan_gl_sen": total_ppn_masukan_gl_sen,
            "total_ppn_diserap_sen": total_ppn_diserap_sen,
            "total_ppn_belum_diposting_sen": total_ppn_belum_diposting_sen,
            "total_ppn_selisih_gl_sen": total_ppn_selisih_gl_sen,
        },
    }

def get_beban_kategori_kode(c) -> list:
    """Return list kode coa_categories yang report_type='PL' dan normal_balance='D'."""
    c.execute(
        "SELECT kode FROM coa_categories WHERE report_type='PL' AND normal_balance='D' ORDER BY urutan"
    )
    result = [r['kode'] for r in c.fetchall()]
    return result

def get_pendapatan_kategori_kode(c) -> list:
    """Return list kode coa_categories yang report_type='PL' dan normal_balance='K'."""
    c.execute(
        "SELECT kode FROM coa_categories WHERE report_type='PL' AND normal_balance='K' ORDER BY urutan"
    )
    result = [r['kode'] for r in c.fetchall()]
    return result

def get_liabilitas_kategori_kode(c) -> list:
    """Return list kode coa_categories untuk Liabilitas (BS, K, non-ekuitas) secara dinamis dari COA."""
    c.execute(
        "SELECT kode FROM coa_categories WHERE report_type='BS' AND normal_balance='K' ORDER BY urutan"
    )
    all_k = [r['kode'] for r in c.fetchall()]
    try:
        from gl_engine.statements import _load_report_config
        cfg = _load_report_config("balance_sheet")
        cat_sec = cfg.get("category_sections", {})
        equity_sections = {"ekuitas_modal", "ekuitas_laba_ditahan"}
        liab = [k for k in all_k if cat_sec.get(str(k)) not in equity_sections]
        return liab if liab else all_k
    except Exception as exc:
        _log.warning("Gagal memuat konfigurasi balance_sheet di get_liabilitas_kategori_kode: %s", exc)
        return all_k


def _query_period_turnover_components(
    c,
    *,
    p_start: str,
    p_end: str,
    branch_id: int,
) -> dict:
    """
    Kueri komponen omzet yang saling eksklusif (mutually exclusive) untuk satu rentang tanggal:
    1. konstruksi_dpp_sen: akrual prestasi fisik kwitansi (`bruto_prestasi_sen`, fallback `dpp_sen` untuk baris historis)
       serta konstruksi_termin_dpp_sen (`dpp_sen` penagihan bersih setelah potongan DP & retensi).
    2. faktur_*: dari tabel sales_invoices + sales_invoice_lines.
    3. gl_standalone_sen: dari jurnal ROLE_REVENUE_MAIN yang BUKAN milik subledger sales_invoices/kwitansi
       (diisolasi via source_type dan NOT EXISTS ke journal_kode subledger agar potongan DP/retensi kwitansi
       tidak bocor ke omzet UMKM melalui pengurangan aritmetika).
    """
    kwitansi_filter = build_report_filter(
        "kwitansi",
        branch_id=branch_id,
        start_date=p_start,
        end_date=p_end,
        alias="k",
    )
    konstr_row = c.execute(
        f"SELECT "
        f"  COALESCE(SUM(CASE WHEN k.bruto_prestasi_sen > 0 THEN k.bruto_prestasi_sen ELSE k.dpp_sen END), 0) AS bruto_prestasi_sen, "
        f"  COALESCE(SUM(k.dpp_sen), 0) AS termin_dpp_sen "
        f"FROM kwitansi k "
        f"WHERE {kwitansi_filter.sql} AND (k.branch_id = ? OR ? = 0)",
        kwitansi_filter.params + (branch_id, branch_id),
    ).fetchone()
    konstruksi_dpp_sen = int(konstr_row["bruto_prestasi_sen"] if konstr_row else 0)
    konstruksi_termin_dpp_sen = int(konstr_row["termin_dpp_sen"] if konstr_row else 0)

    sales_filter = build_report_filter(
        "sales_invoices",
        branch_id=branch_id,
        start_date=p_start,
        end_date=p_end,
        alias="si",
    )
    sales_row = c.execute(
        "SELECT "
        "  COALESCE(SUM(sil.nominal), 0) AS bruto_sen, "
        "  COALESCE(SUM(COALESCE(sil.nominal_diskon, 0)), 0) AS diskon_sen, "
        "  COALESCE(SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)), 0) AS netto_sen "
        "FROM sales_invoices si "
        "JOIN sales_invoice_lines sil ON sil.header_kode = si.kode "
        f"WHERE {sales_filter.sql} "
        "  AND si.status IN ('POSTED', 'OUTSTANDING', 'PARTIAL', 'PAID', 'LUNAS') "
        "  AND (sil.branch_id = ? OR ? = 0)",
        sales_filter.params + (branch_id, branch_id),
    ).fetchone()
    faktur_bruto_sen = int(sales_row["bruto_sen"] if sales_row else 0)
    faktur_diskon_sen = int(sales_row["diskon_sen"] if sales_row else 0)
    faktur_netto_sen = int(sales_row["netto_sen"] if sales_row else 0)

    jh_filter = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=p_start,
        end_date=p_end,
        alias="jh",
    )
    gl_row = c.execute(
        "SELECT COALESCE(SUM(jl.kredit - jl.debit), 0) AS rev_sen "
        "FROM journal_lines jl "
        "JOIN journal_header jh ON jh.kode = jl.header_kode "
        "JOIN coa c_acc ON c_acc.kode = jl.coa_kode "
        f"WHERE {jh_filter.sql} "
        "  AND (jl.branch_id = ? OR ? = 0) "
        "  AND c_acc.anchor_1 = 'ROLE_REVENUE_MAIN' "
        "  AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' "
        "  AND COALESCE(jh.source_type, '') NOT IN ("
        "      'sales_invoices', 'sales_invoice', 'kwitansi', "
        "      'contractor_billing', 'direct_sales', 'direct_cash_sale'"
        "  ) "
        "  AND NOT EXISTS ("
        "      SELECT 1 FROM sales_invoices si_link "
        "      WHERE si_link.journal_kode = jh.kode "
        "        AND si_link.status NOT IN ('VOID', 'CANCELLED', 'DRAFT')"
        "  ) "
        "  AND NOT EXISTS ("
        "      SELECT 1 FROM kwitansi k_link "
        "      WHERE k_link.journal_kode = jh.kode "
        "        AND k_link.status NOT IN ('VOID', 'CANCELLED', 'DRAFT')"
        "  )",
        jh_filter.params + (branch_id, branch_id),
    ).fetchone()
    gl_standalone_sen = max(0, int(gl_row["rev_sen"] if gl_row else 0))

    return {
        "konstruksi_dpp_sen": konstruksi_dpp_sen,
        "konstruksi_termin_dpp_sen": konstruksi_termin_dpp_sen,
        "faktur_bruto_sen": faktur_bruto_sen,
        "faktur_diskon_sen": faktur_diskon_sen,
        "faktur_netto_sen": faktur_netto_sen,
        "gl_standalone_sen": gl_standalone_sen,
    }


def _combine_umkm_turnover_components(comp: dict) -> tuple[int, int, int, str]:
    """Gabungkan komponen faktur penjualan dan GL standalone menjadi omzet non-konstruksi kanonik."""
    faktur_bruto = comp["faktur_bruto_sen"]
    faktur_diskon = comp["faktur_diskon_sen"]
    faktur_netto = comp["faktur_netto_sen"]
    gl_standalone = comp["gl_standalone_sen"]

    if faktur_bruto > 0 and gl_standalone > 0:
        return (
            faktur_bruto + gl_standalone,
            faktur_diskon,
            faktur_netto + gl_standalone,
            "GABUNGAN_FAKTUR_DAN_GL",
        )
    if faktur_bruto > 0:
        return (faktur_bruto, faktur_diskon, faktur_netto, "SUBLEDGER_FAKTUR")
    if gl_standalone > 0:
        return (gl_standalone, 0, gl_standalone, "GL_PENDAPATAN")
    return (0, 0, 0, "NIHIL")


def _calc_umkm_tax_metrics(
    period_base_sen: int,
    ytd_base_sen: int,
    threshold_sen: int,
    rate_bp: int,
    legal_type: str,
) -> tuple[int, int, int, int]:
    """Hitung (sisa_fasilitas_sen, bebas_fasilitas_sen, kena_pajak_sen, pph_terutang_sen) secara seragam."""
    if legal_type == "PRIBADI":
        prior_sen = max(0, ytd_base_sen - period_base_sen)
        if ytd_base_sen <= threshold_sen:
            bebas_sen = period_base_sen
            kena_sen = 0
            sisa_sen = max(0, threshold_sen - ytd_base_sen)
        elif prior_sen >= threshold_sen:
            bebas_sen = 0
            kena_sen = period_base_sen
            sisa_sen = 0
        else:
            bebas_sen = threshold_sen - prior_sen
            kena_sen = ytd_base_sen - threshold_sen
            sisa_sen = 0
    else:
        bebas_sen = 0
        kena_sen = period_base_sen
        sisa_sen = 0
    pph_sen = calc_tax_bp(kena_sen, rate_bp) if kena_sen > 0 else 0
    return sisa_sen, bebas_sen, kena_sen, pph_sen


def compute_canonical_turnover_and_tax_base(
    c,
    *,
    start_date: str,
    end_date: str,
    branch_id: int,
    tax_regime: str,
    entity_legal_type: str,
) -> dict:
    """
    Single Source of Truth aggregator untuk peredaran usaha (2 metode berdampingan:
    Metode Default Legal berbasis Netto/Akrual GL dan Metode Tambahan Rekonsiliasi Bruto),
    omzet konstruksi, fasilitas bebas pajak PP 55/2022 Pribadi Rp 500jt, dan plafon Rp 4,8M.
    Dipakai bersama oleh /api/reports/rekap-pajak dan /api/reports/tax-summary.
    """
    regime = (tax_regime or "CORPORATE_NORMAL").strip().upper()
    legal_type = (entity_legal_type or "BADAN").strip().upper()
    year_str = end_date[:4] if end_date else start_date[:4]
    ytd_start = f"{year_str}-01-01"

    curr = _query_period_turnover_components(
        c, p_start=start_date, p_end=end_date, branch_id=branch_id
    )
    if start_date == ytd_start:
        ytd = curr
    else:
        ytd = _query_period_turnover_components(
            c, p_start=ytd_start, p_end=end_date, branch_id=branch_id
        )

    omzet_bruto_sen, omzet_diskon_sen, omzet_netto_sen, sumber_omzet = (
        _combine_umkm_turnover_components(curr)
    )
    ytd_bruto_sen, ytd_diskon_sen, ytd_netto_sen, _ = (
        _combine_umkm_turnover_components(ytd)
    )

    omzet_konstruksi_kwitansi_sen = curr["konstruksi_dpp_sen"]
    omzet_konstruksi_termin_dpp_sen = curr["konstruksi_termin_dpp_sen"]
    ytd_konstruksi_kwitansi_sen = ytd["konstruksi_dpp_sen"]
    ytd_konstruksi_termin_dpp_sen = ytd["konstruksi_termin_dpp_sen"]

    if regime == "KONSTRUKSI_FINAL":
        omzet_konstruksi_effective_sen = (
            curr["konstruksi_dpp_sen"]
            + curr["faktur_netto_sen"]
            + curr["gl_standalone_sen"]
        )
    else:
        omzet_konstruksi_effective_sen = omzet_konstruksi_kwitansi_sen

    ambang_fasilitas_tahunan_sen = 0
    sisa_fasilitas_tahunan_sen = 0
    omzet_bebas_fasilitas_sen = 0
    omzet_kena_pajak_sen = 0
    sisa_fasilitas_tahunan_bruto_sen = 0
    omzet_bebas_fasilitas_bruto_sen = 0
    omzet_kena_pajak_bruto_sen = 0
    tarif_umkm_persen = 0.0
    pph_final_umkm_terutang_sen = 0
    pph_final_umkm_terutang_bruto_sen = 0

    if regime == "UMKM_FINAL":
        threshold_sen = (
            resolve_statutory_rate(c, "PPH_UMKM_PRIBADI_THRESHOLD", end_date)
            if legal_type == "PRIBADI"
            else 0
        )
        ambang_fasilitas_tahunan_sen = threshold_sen
        rate_bp = resolve_statutory_rate(c, "PPH_FINAL_UMKM", end_date)
        tarif_umkm_persen = float((Decimal(rate_bp) / Decimal(10000)) * 100)

        # Metode 1 — Default Legal (Netto setelah diskon == Kredit Pendapatan GL)
        (
            sisa_fasilitas_tahunan_sen,
            omzet_bebas_fasilitas_sen,
            omzet_kena_pajak_sen,
            pph_final_umkm_terutang_sen,
        ) = _calc_umkm_tax_metrics(
            omzet_netto_sen, ytd_netto_sen, threshold_sen, rate_bp, legal_type
        )

        # Metode 2 — Rekonsiliasi Tambahan (Bruto pre-diskon)
        (
            sisa_fasilitas_tahunan_bruto_sen,
            omzet_bebas_fasilitas_bruto_sen,
            omzet_kena_pajak_bruto_sen,
            pph_final_umkm_terutang_bruto_sen,
        ) = _calc_umkm_tax_metrics(
            omzet_bruto_sen, ytd_bruto_sen, threshold_sen, rate_bp, legal_type
        )

    total_omzet_tahunan_gabungan_sen = ytd_netto_sen + ytd_konstruksi_kwitansi_sen
    total_omzet_tahunan_gabungan_bruto_sen = ytd_bruto_sen + ytd_konstruksi_termin_dpp_sen
    plafon_omzet_4_8m_sen = resolve_statutory_rate(c, "PPH_UMKM_PLAFON_OMZET", end_date)
    status_plafon_4_8m = (
        "DI_BAWAH_PLAFON"
        if total_omzet_tahunan_gabungan_sen <= plafon_omzet_4_8m_sen
        else "MELEBIHI_PLAFON"
    )

    metode_default_legal = {
        "metode": "NETTO_AKRUAL_GL",
        "label": "Metode Default Legal (Netto Setelah Diskon & Akrual Prestasi GL)",
        "omzet_komersial_sen": omzet_netto_sen,
        "omzet_konstruksi_sen": omzet_konstruksi_kwitansi_sen,
        "ytd_komersial_sen": ytd_netto_sen,
        "ytd_konstruksi_sen": ytd_konstruksi_kwitansi_sen,
        "total_omzet_tahunan_gabungan_sen": total_omzet_tahunan_gabungan_sen,
        "sisa_fasilitas_tahunan_sen": sisa_fasilitas_tahunan_sen,
        "omzet_bebas_fasilitas_sen": omzet_bebas_fasilitas_sen,
        "omzet_kena_pajak_sen": omzet_kena_pajak_sen,
        "pph_final_umkm_terutang_sen": pph_final_umkm_terutang_sen,
    }
    metode_rekonsiliasi_bruto = {
        "metode": "BRUTO_REKONSILIASI",
        "label": "Metode Tambahan Rekonsiliasi Bruto (Pre-Diskon & Termin Bersih)",
        "omzet_komersial_bruto_sen": omzet_bruto_sen,
        "diskon_faktur_sen": omzet_diskon_sen,
        "omzet_konstruksi_termin_dpp_sen": omzet_konstruksi_termin_dpp_sen,
        "ytd_komersial_bruto_sen": ytd_bruto_sen,
        "ytd_konstruksi_termin_dpp_sen": ytd_konstruksi_termin_dpp_sen,
        "total_omzet_tahunan_gabungan_sen": total_omzet_tahunan_gabungan_bruto_sen,
        "sisa_fasilitas_tahunan_sen": sisa_fasilitas_tahunan_bruto_sen,
        "omzet_bebas_fasilitas_sen": omzet_bebas_fasilitas_bruto_sen,
        "omzet_kena_pajak_sen": omzet_kena_pajak_bruto_sen,
        "pph_final_umkm_terutang_sen": pph_final_umkm_terutang_bruto_sen,
    }

    return {
        "omzet_bruto_faktur_sen": curr["faktur_bruto_sen"],
        "omzet_diskon_faktur_sen": curr["faktur_diskon_sen"],
        "omzet_netto_faktur_sen": curr["faktur_netto_sen"],
        "gl_standalone_sen": curr["gl_standalone_sen"],
        "omzet_bruto_sen": omzet_bruto_sen,
        "omzet_diskon_sen": omzet_diskon_sen,
        "omzet_netto_sen": omzet_netto_sen,
        "sumber_omzet": sumber_omzet,
        "omzet_konstruksi_kwitansi_sen": omzet_konstruksi_kwitansi_sen,
        "omzet_konstruksi_termin_dpp_sen": omzet_konstruksi_termin_dpp_sen,
        "omzet_konstruksi_effective_sen": omzet_konstruksi_effective_sen,
        "ytd_bruto_sen": ytd_bruto_sen,
        "ytd_diskon_sen": ytd_diskon_sen,
        "ytd_netto_sen": ytd_netto_sen,
        "ytd_konstruksi_kwitansi_sen": ytd_konstruksi_kwitansi_sen,
        "ytd_konstruksi_termin_dpp_sen": ytd_konstruksi_termin_dpp_sen,
        "ambang_fasilitas_tahunan_sen": ambang_fasilitas_tahunan_sen,
        "sisa_fasilitas_tahunan_sen": sisa_fasilitas_tahunan_sen,
        "omzet_bebas_fasilitas_sen": omzet_bebas_fasilitas_sen,
        "omzet_kena_pajak_sen": omzet_kena_pajak_sen,
        "sisa_fasilitas_tahunan_bruto_sen": sisa_fasilitas_tahunan_bruto_sen,
        "omzet_bebas_fasilitas_bruto_sen": omzet_bebas_fasilitas_bruto_sen,
        "omzet_kena_pajak_bruto_sen": omzet_kena_pajak_bruto_sen,
        "tarif_umkm_persen": tarif_umkm_persen,
        "pph_final_umkm_terutang_sen": pph_final_umkm_terutang_sen,
        "pph_final_umkm_terutang_bruto_sen": pph_final_umkm_terutang_bruto_sen,
        "total_omzet_tahunan_gabungan_sen": total_omzet_tahunan_gabungan_sen,
        "total_omzet_tahunan_gabungan_bruto_sen": total_omzet_tahunan_gabungan_bruto_sen,
        "plafon_omzet_4_8m_sen": plafon_omzet_4_8m_sen,
        "status_plafon_4_8m": status_plafon_4_8m,
        "metode_default_legal": metode_default_legal,
        "metode_rekonsiliasi_bruto": metode_rekonsiliasi_bruto,
    }

