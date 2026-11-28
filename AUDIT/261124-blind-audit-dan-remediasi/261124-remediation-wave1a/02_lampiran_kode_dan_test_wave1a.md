# Lampiran Wave 1A — Isi Akhir Verbatim Kode Produksi, Berkas Uji, dan Output Mentah Pytest

**Status Siklus:** `SIAP COUNTER-AUDIT`  
**Indeks Rujukan:** [01_laporan_wave1a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave1a/01_laporan_wave1a.md)

---

## 1. Isi Akhir Verbatim Kode Produksi yang Berubah

### 1.1 `core/reconciliation_service.py`

#### Import (baris 1–16)
```python
from __future__ import annotations
from core.time_helper import get_current_time_str, get_current_date_str
import logging

from datetime import datetime, timedelta, timezone
from typing import Any

from core import db
from core.audit_links import claim_bank_statement, unclaim_bank_statement
from core.numbering import generate_kode
from core.settings import get_current_branch_id
from core.utils import check_period_lock
from core.money import from_sen
from gl_engine.policy import build_report_filter

_log = logging.getLogger(__name__)
```

#### `suggest_auto_matches`, `get_manual_match_candidates`, `execute_manual_match`, `execute_batch_match` (baris 35–445)
```python
def suggest_auto_matches(
    account_id: int,
    periode: str,
    tolerance_days: int = 5,
) -> dict[str, Any]:
    """Pure read-only scan: return the best single candidate for each unreconciled
    bank statement line in the period.

    Nothing is written to the database. Each suggestion must be confirmed
    individually by the user via execute_manual_match().

    Returns:
        {
            "account_id": int,
            "periode": str,
            "scanned": int,          # total STAGING lines scanned
            "suggestions": [
                {
                    "bank_line_kode": str,
                    "tanggal": str,
                    "nominal": int,       # in sen (smallest unit)
                    "arah": "CR"|"DB",
                    "keterangan": str,
                    "candidate": {
                        "journal_kode": str,
                        "journal_line_id": int,
                        "tanggal_jurnal": str,
                        "keterangan": str,
                    }
                },
                ...  # only lines with exactly ONE unambiguous candidate
            ],
            "ambiguous": int,        # lines with >1 candidate (excluded from suggestions)
            "no_match": int,         # lines with 0 candidates
        }
    """
    if account_id <= 0:
        raise ValueError("account_id wajib diisi")
    period = _clean_text(periode)
    if not period:
        raise ValueError("periode wajib diisi")
    if tolerance_days < 0 or tolerance_days > 31:
        raise ValueError("tolerance_days harus antara 0 dan 31")
    period_start, period_end = _period_bounds(period)

    suggestions: list[dict[str, Any]] = []
    ambiguous_items: list[dict[str, Any]] = []
    ambiguous = 0
    no_match = 0

    with db() as c:
        # ── read-only: NO begin_write, NO lock, NO claim, NO UPDATE ──
        branch_id = get_current_branch_id(c)
        account = c.execute(
            "SELECT id, coa_kode FROM bank_accounts "
            "WHERE id=? AND branch_id=? AND is_active=1",
            (account_id, branch_id),
        ).fetchone()
        if not account:
            raise ValueError("Rekening bank tidak aktif atau tidak ditemukan")
        if c.execute(
            "SELECT 1 FROM bank_reconciliation_header "
            "WHERE account_id=? AND periode=? AND branch_id=?",
            (account_id, period, branch_id),
        ).fetchone():
            raise ValueError("Periode rekening ini sudah difinalisasi")

        coa = account["coa_kode"]
        bsl_rows = c.execute(
            "SELECT bs.index_id AS kode, bs.tanggal, bs.arah, bs.nominal, bs.keterangan "
            "FROM bank_statements bs "
            "WHERE bs.account_id=? AND bs.tanggal>=? AND bs.tanggal<? "
            "AND bs.status='STAGING' AND bs.branch_id=? "
            "ORDER BY bs.tanggal, bs.index_id",
            (account_id, period_start, period_end, branch_id),
        ).fetchall()

        for bsl in bsl_rows:
            base_date = datetime.strptime(bsl["tanggal"], "%Y-%m-%d")
            start_date = (base_date - timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
            end_date = (base_date + timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
            amount_sql = "jl.debit = ?" if bsl["arah"] == "CR" else "jl.kredit = ?"

            candidates = c.execute(
                "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, "
                "jh.tanggal AS tanggal_jurnal, "
                "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan "
                "FROM journal_lines jl "
                "JOIN journal_header jh ON jh.kode = jl.header_kode "
                "WHERE jl.coa_kode = ? "
                f"AND {amount_sql} "
                "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
                "AND jh.is_void = 0 AND jh.is_active = 1 AND COALESCE(jh.reversal_of_kode, '') = '' "
                "AND jl.branch_id=? AND jh.branch_id=? "
                "AND NOT EXISTS ("
                "  SELECT 1 FROM bank_statements used_bs "
                "  WHERE used_bs.status='POSTED' AND used_bs.ref_module='journal' "
                "    AND used_bs.ref_kode=jh.kode AND used_bs.link_02=CAST(jl.id AS TEXT) "
                "    AND used_bs.branch_id=?"
                ") "
                "ORDER BY jh.tanggal, jh.kode, jl.id LIMIT 5",
                (coa, bsl["nominal"], start_date, end_date, branch_id, branch_id, branch_id),
            ).fetchall()

            if len(candidates) == 1:
                c_row = dict(candidates[0])
                suggestions.append({
                    "bank_line_kode": bsl["kode"],
                    "tanggal": bsl["tanggal"],
                    "nominal": int(bsl["nominal"]),
                    "arah": bsl["arah"],
                    "keterangan": bsl["keterangan"] or "",
                    "candidate": {
                        "journal_kode": c_row["journal_kode"],
                        "journal_line_id": int(c_row["journal_line_id"]),
                        "tanggal_jurnal": c_row["tanggal_jurnal"],
                        "keterangan": c_row["keterangan"] or "",
                    },
                })
            elif len(candidates) > 1:
                ambiguous += 1
                ambiguous_items.append({
                    "bank_line_kode": bsl["kode"],
                    "tanggal": bsl["tanggal"],
                    "nominal": int(bsl["nominal"]),
                    "arah": bsl["arah"],
                    "keterangan": bsl["keterangan"] or "",
                    "candidates": [
                        {
                            "journal_kode": cand["journal_kode"],
                            "journal_line_id": int(cand["journal_line_id"]),
                            "tanggal_jurnal": cand["tanggal_jurnal"],
                            "keterangan": cand["keterangan"] or "",
                        }
                        for cand in candidates
                    ],
                })
            else:
                no_match += 1

    return {
        "account_id": account_id,
        "periode": period,
        "scanned": len(bsl_rows),
        "suggestions": suggestions,
        "ambiguous": ambiguous,
        "ambiguous_items": ambiguous_items,
        "no_match": no_match,
    }


def get_unreconciled_bank_lines(
    account_id: int | None = None,
    periode: str | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    with db() as c:
        where_parts = ["bs.status='STAGING'", "bs.branch_id=?"]
        params: list[Any] = [get_current_branch_id(c)]
        if account_id:
            where_parts.append("bs.account_id=?")
            params.append(account_id)
        if periode:
            period_start, period_end = _period_bounds(periode)
            where_parts.append("bs.tanggal>=? AND bs.tanggal<?")
            params.extend((period_start, period_end))
            where_parts.append(
                "NOT EXISTS (SELECT 1 FROM bank_reconciliation_header brh "
                "WHERE brh.account_id=bs.account_id AND brh.periode=? AND brh.branch_id=bs.branch_id)"
            )
            params.append(periode)

        params.append(max(1, min(limit, 2000)))
        return c.execute(
            "SELECT bs.index_id AS kode, bs.account_id, bs.periode, ba.kode AS account_kode, "
            "ba.bank_nama, ba.no_rekening, ba.nama_rekening, ba.coa_kode, bs.tanggal, "
            "bs.keterangan AS keterangan_bank, "
            "CASE WHEN bs.arah='CR' THEN 'IN' ELSE 'OUT' END AS tipe_mutasi, "
            "bs.nominal, 0 AS is_reconciled, NULL AS matched_journal_line_id "
            "FROM bank_statements bs JOIN bank_accounts ba "
            "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
            f"WHERE {' AND '.join(where_parts)} "
            "ORDER BY tanggal ASC, kode ASC "
            "LIMIT ?",
            tuple(params),
        ).fetchall()


def get_manual_match_candidates(
    bank_line_kode: str,
    tolerance_days: int = 5,
    account_id: int | None = None,
    periode: str | None = None,
) -> list[dict[str, Any]]:
    with db() as c:
        if tolerance_days < 0 or tolerance_days > 31:
            raise ValueError("tolerance_days harus antara 0 dan 31")
        branch_id = get_current_branch_id(c)
        scope_sql = ""
        scope_params: list[Any] = []
        if account_id:
            scope_sql += " AND bs.account_id=?"
            scope_params.append(account_id)
        if periode:
            period_start, period_end = _period_bounds(periode)
            scope_sql += " AND bs.tanggal>=? AND bs.tanggal<?"
            scope_params.extend((period_start, period_end))
        bank_line = c.execute(
            "SELECT bs.index_id AS kode, ba.coa_kode, bs.tanggal, bs.arah, bs.nominal "
            "FROM bank_statements bs JOIN bank_accounts ba "
            "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
            "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?" + scope_sql,
            (bank_line_kode, branch_id, *scope_params),
        ).fetchone()
        if not bank_line:
            return []
        if c.execute(
            "SELECT 1 FROM bank_reconciliation_header brh "
            "JOIN bank_statements bs ON bs.account_id=brh.account_id AND bs.branch_id=brh.branch_id "
            "WHERE bs.index_id=? AND brh.periode=substr(bs.tanggal,1,7) AND brh.branch_id=?",
            (bank_line_kode, branch_id),
        ).fetchone():
            return []

        base_date = datetime.strptime(bank_line["tanggal"], "%Y-%m-%d")
        start_date = (base_date - timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
        end_date = (base_date + timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
        side_filter = "jl.debit = ?" if bank_line["arah"] == "CR" else "jl.kredit = ?"

        return c.execute(
            "SELECT "
            "  jh.kode AS journal_kode, "
            "  jl.id AS journal_line_id, "
            "  jh.tanggal AS tanggal_jurnal, "
            "  jh.kode AS referensi, "
            "  jh.modul, "
            "  jl.keterangan, "
            "  jl.debit, "
            "  jl.kredit "
            "FROM journal_lines jl "
            "JOIN journal_header jh ON jl.header_kode = jh.kode "
            "WHERE jl.coa_kode = ? "
            f"AND {side_filter} "
            "AND substr(jh.tanggal,1,10) BETWEEN ? AND ? "
            "AND jh.is_void = 0 AND jh.is_active = 1 AND COALESCE(jh.reversal_of_kode, '') = '' "
            "AND jl.branch_id=? AND jh.branch_id=? "
            "AND NOT EXISTS ("
            "  SELECT 1 FROM bank_statements used_bs "
            "  WHERE used_bs.status='POSTED' AND used_bs.ref_module='journal' "
            "    AND used_bs.ref_kode=jh.kode AND used_bs.link_02=CAST(jl.id AS TEXT) "
            "    AND used_bs.branch_id=?"
            ") "
            "ORDER BY jh.tanggal ASC,jh.kode ASC,jl.id ASC LIMIT 200",
            (
                bank_line["coa_kode"],
                bank_line["nominal"],
                start_date,
                end_date,
                branch_id,
                branch_id,
                branch_id,
            ),
        ).fetchall()


def execute_manual_match(bank_line_kode: str, journal_kode: str, journal_line_id: int) -> bool:
    with db() as c:
        c.begin_write()
        branch_id = get_current_branch_id(c)

        c.lock_transaction_key(f"bank-reconciliation:{journal_kode}:{journal_line_id}")

        # Pastikan jurnal belum diklaim oleh mutasi bank lain.
        used = c.execute(
            "SELECT 1 FROM bank_statements WHERE status='POSTED' "
            "AND ref_module='journal' AND ref_kode=? AND link_02=? AND branch_id=? LIMIT 1",
            (journal_kode, str(journal_line_id), branch_id),
        ).fetchone()
        if used:
            raise ValueError("Gagal match: Jurnal sudah terpakai.")

        # Verifikasi baris bank masih unreconciled.
        bank_line = c.execute(
            "SELECT bs.index_id AS kode,bs.account_id,ba.coa_kode,bs.tanggal,bs.arah,bs.nominal "
            "FROM bank_statements bs JOIN bank_accounts ba "
            "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
            "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
            (bank_line_kode, branch_id),
        ).fetchone()
        if not bank_line:
            raise ValueError("Gagal match: Baris bank tidak ditemukan atau sudah direkonsiliasi.")

        if c.execute(
            "SELECT 1 FROM bank_reconciliation_header "
            "WHERE account_id=? AND periode=? AND branch_id=?",
            (bank_line["account_id"], bank_line["tanggal"][:7], branch_id),
        ).fetchone():
            raise ValueError("Gagal match: periode rekening sudah difinalisasi.")

        # Verifikasi jurnal cocok dengan constraint hard-filter.
        side_filter = "jl.debit = ?" if bank_line["arah"] == "CR" else "jl.kredit = ?"
        journal_ok = c.execute(
            "SELECT jl.id "
            "FROM journal_lines jl "
            "JOIN journal_header jh ON jh.kode = jl.header_kode "
            "WHERE jh.kode=? AND jl.id=? "
            "AND jl.coa_kode=? "
            f"AND {side_filter} "
            "AND jh.is_void=0 AND jh.is_active=1 AND COALESCE(jh.reversal_of_kode,'')='' "
            "AND jl.branch_id=? AND jh.branch_id=?",
            (
                journal_kode,
                journal_line_id,
                bank_line["coa_kode"],
                bank_line["nominal"],
                branch_id,
                branch_id,
            ),
        ).fetchone()
        if not journal_ok:
            raise ValueError("Gagal match: Kandidat jurnal tidak valid untuk baris bank ini.")

        claim_bank_statement(
            c,
            index_id=bank_line_kode,
            ref_module="journal",
            ref_kode=journal_kode,
        )
        c.execute(
            "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
            (str(journal_line_id), bank_line_kode, branch_id),
        )
        if c.rowcount != 1:
            raise ValueError("Gagal match: status baris bank tidak dapat diperbarui.")

    return True


def execute_batch_match(matches: list[dict[str, Any]]) -> dict[str, Any]:
    """Eksekusi pencocokan batch untuk beberapa pasang mutasi bank dan jurnal sekaligus.

    Seluruh pasangan diverifikasi dan dikaitkan dalam satu transaksi atomik.
    """
    if not matches:
        raise ValueError("Daftar match tidak boleh kosong.")
    success_count = 0
    with db() as c:
        c.begin_write()
        branch_id = get_current_branch_id(c)
        for item in matches:
            bank_line_kode = _clean_text(item.get("bank_line_kode"))
            journal_kode = _clean_text(item.get("journal_kode"))
            try:
                journal_line_id = int(item.get("journal_line_id", 0))
            except (ValueError, TypeError):
                continue
            if not bank_line_kode or not journal_kode or journal_line_id <= 0:
                continue

            c.lock_transaction_key(f"bank-reconciliation:{journal_kode}:{journal_line_id}")

            used = c.execute(
                "SELECT 1 FROM bank_statements WHERE status='POSTED' "
                "AND ref_module='journal' AND ref_kode=? AND link_02=? AND branch_id=? LIMIT 1",
                (journal_kode, str(journal_line_id), branch_id),
            ).fetchone()
            if used:
                raise ValueError(f"Jurnal {journal_kode} baris {journal_line_id} sudah terpakai.")

            bank_line = c.execute(
                "SELECT bs.index_id, bs.account_id, ba.coa_kode, bs.tanggal, bs.arah, bs.nominal "
                "FROM bank_statements bs JOIN bank_accounts ba "
                "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
                "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
                (bank_line_kode, branch_id),
            ).fetchone()
            if not bank_line:
                raise ValueError(f"Baris bank {bank_line_kode} tidak ditemukan atau sudah direkonsiliasi.")

            if c.execute(
                "SELECT 1 FROM bank_reconciliation_header "
                "WHERE account_id=? AND periode=? AND branch_id=?",
                (bank_line["account_id"], bank_line["tanggal"][:7], branch_id),
            ).fetchone():
                raise ValueError(f"Periode rekening untuk baris {bank_line_kode} sudah difinalisasi.")

            side_filter = "jl.debit = ?" if bank_line["arah"] == "CR" else "jl.kredit = ?"
            journal_ok = c.execute(
                "SELECT jl.id FROM journal_lines jl "
                "JOIN journal_header jh ON jh.kode=jl.header_kode "
                "WHERE jh.kode=? AND jl.id=? AND jl.coa_kode=? "
                f"AND {side_filter} AND jh.is_void=0 AND jh.is_active=1 "
                "AND COALESCE(jh.reversal_of_kode,'')='' "
                "AND jl.branch_id=? AND jh.branch_id=?",
                (journal_kode, journal_line_id, bank_line["coa_kode"], bank_line["nominal"], branch_id, branch_id),
            ).fetchone()
            if not journal_ok:
                raise ValueError(f"Kandidat jurnal {journal_kode} tidak valid untuk baris bank {bank_line_kode}.")

            claim_bank_statement(
                c,
                index_id=bank_line_kode,
                ref_module="journal",
                ref_kode=journal_kode,
            )
            c.execute(
                "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
                (str(journal_line_id), bank_line_kode, branch_id),
            )
            success_count += 1

    return {"matched_count": success_count}
```

#### `_resolve_statement_journal_line` dan `finalize_bank_reconciliation` (baris 789–1018)
```python
def _resolve_statement_journal_line(c, statement, *, coa_kode: str, branch_id: int):
    if statement["status"] != "POSTED" or not statement["ref_kode"]:
        return None
    amount_column = "jl.debit" if statement["arah"] == "CR" else "jl.kredit"
    params: list[Any] = [coa_kode, statement["nominal"], branch_id, branch_id]
    reference_sql = "jh.kode=?"
    params.append(statement["ref_kode"])
    line_sql = ""
    if statement["ref_module"] == "journal" and statement["link_02"]:
        try:
            line_id = int(statement["link_02"])
        except (TypeError, ValueError):
            return None
        line_sql = " AND jl.id=?"
        params.append(line_id)
    elif statement["ref_module"] != "journal":
        reference_sql = "jh.source_kode=?"
    candidates = c.execute(
        "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,jh.modul,"
        "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan "
        "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
        f"WHERE jl.coa_kode=? AND {amount_column}=? "
        "AND jl.branch_id=? AND jh.branch_id=? AND jh.is_void=0 AND jh.is_active=1 "
        "AND COALESCE(jh.reversal_of_kode,'')='' "
        f"AND {reference_sql}{line_sql} ORDER BY jh.tanggal,jh.kode,jl.id LIMIT 2",
        tuple(params),
    ).fetchall()
    return candidates[0] if len(candidates) == 1 else None


def finalize_bank_reconciliation(
    *,
    account_id: int,
    periode: str,
    prepared_by: str,
    approved_by: str,
    notes: str = "",
) -> dict[str, Any]:
    preparer = _clean_text(prepared_by)
    approver = _clean_text(approved_by)
    if not preparer or not approver:
        raise ValueError("Pembuat dan penyetuju wajib diisi")
    if preparer.casefold() == approver.casefold():
        raise ValueError("Penyetuju harus berbeda dari pembuat rekonsiliasi")
    period = _clean_text(periode)
    period_start, next_period_start = _period_bounds(period)
    period_end = (datetime.strptime(next_period_start, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")

    with db() as c:
        c.begin_write()
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"bank-reconciliation-close:{branch_id}:{account_id}:{period}")
        account = c.execute(
            "SELECT ba.id,ba.kode,ba.bank_nama,ba.no_rekening,ba.nama_rekening,ba.coa_kode "
            "FROM bank_accounts ba JOIN coa ON coa.kode=ba.coa_kode "
            "WHERE ba.id=? AND ba.branch_id=? AND ba.is_active=1 "
            "AND coa.is_active=1",
            (account_id, branch_id),
        ).fetchone()
        if not account:
            raise ValueError("Rekening bank atau COA bank tidak aktif pada cabang ini")
        if c.execute(
            "SELECT 1 FROM bank_reconciliation_header WHERE account_id=? AND periode=? AND branch_id=?",
            (account_id, period, branch_id),
        ).fetchone():
            raise ValueError("Rekonsiliasi rekening dan periode ini sudah difinalisasi")

        statements = c.execute(
            "SELECT index_id,tanggal,keterangan,nominal,arah,saldo_setelah,status,"
            "ref_module,ref_kode,link_02,created_at "
            "FROM bank_statements WHERE account_id=? AND branch_id=? "
            "AND tanggal>=? AND tanggal<? ORDER BY tanggal,created_at,index_id",
            (account_id, branch_id, period_start, next_period_start),
        ).fetchall()
        if not statements:
            raise ValueError("Tidak ada mutasi rekening koran pada periode ini")

        first_statement = statements[0]
        last_statement = statements[-1]
        bank_opening = int(first_statement["saldo_setelah"]) - (
            int(first_statement["nominal"]) if first_statement["arah"] == "CR" else -int(first_statement["nominal"])
        )
        bank_closing = int(last_statement["saldo_setelah"])

        opening_row = c.execute(
            "SELECT debit,kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
            (branch_id, account["coa_kode"], period[:4]),
        ).fetchone()
        book_opening = (
            int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
        )
        prior_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=f"{period[:4]}-01-01",
            end_date=period_start,
            alias="jh",
            end_exclusive=True,
        )
        prior = c.execute(
            "SELECT COALESCE(SUM(jl.debit-jl.kredit),0) AS mutation "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"WHERE jl.coa_kode=? AND jl.branch_id=? AND {prior_filter.sql}",
            (account["coa_kode"], branch_id, *prior_filter.params),
        ).fetchone()
        book_opening += int(prior["mutation"] or 0)
        book_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=period_start,
            end_date=period_end,
            alias="jh",
        )
        book_rows = c.execute(
            "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,"
            "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan,jl.debit,jl.kredit "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"WHERE jl.coa_kode=? AND jl.branch_id=? AND {book_filter.sql} "
            "AND (jl.debit<>0 OR jl.kredit<>0) ORDER BY jh.tanggal,jh.created_at,jh.kode,jl.id",
            (account["coa_kode"], branch_id, *book_filter.params),
        ).fetchall()
        book_closing = book_opening + sum(int(row["debit"]) - int(row["kredit"]) for row in book_rows)

        matched_book_keys: set[tuple[str, int]] = set()
        snapshot_lines: list[dict[str, Any]] = []
        for statement in statements:
            resolved = _resolve_statement_journal_line(
                c, statement, coa_kode=account["coa_kode"], branch_id=branch_id
            )
            in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
            line_type = "MATCHED" if in_period else "BANK_TIMING"
            if in_period:
                matched_book_keys.add((resolved["journal_kode"], int(resolved["journal_line_id"])))
            snapshot_lines.append(
                {
                    "line_type": line_type,
                    "bank_statement_index_id": statement["index_id"],
                    "journal_kode": resolved["journal_kode"] if in_period else None,
                    "journal_line_id": int(resolved["journal_line_id"]) if in_period else None,
                    "tanggal": statement["tanggal"],
                    "keterangan": statement["keterangan"],
                    "tipe_mutasi": "IN" if statement["arah"] == "CR" else "OUT",
                    "nominal": int(statement["nominal"]),
                }
            )

        for book_row in book_rows:
            key = (book_row["journal_kode"], int(book_row["journal_line_id"]))
            if key in matched_book_keys:
                continue
            debit = int(book_row["debit"])
            credit = int(book_row["kredit"])
            snapshot_lines.append(
                {
                    "line_type": "BOOK_TIMING",
                    "bank_statement_index_id": None,
                    "journal_kode": book_row["journal_kode"],
                    "journal_line_id": int(book_row["journal_line_id"]),
                    "tanggal": book_row["tanggal"],
                    "keterangan": book_row["keterangan"],
                    "tipe_mutasi": "IN" if debit else "OUT",
                    "nominal": debit or credit,
                }
            )

        def line_total(line_type: str, direction: str) -> int:
            return sum(
                line["nominal"] for line in snapshot_lines
                if line["line_type"] == line_type and line["tipe_mutasi"] == direction
            )

        bank_timing_in = line_total("BANK_TIMING", "IN")
        bank_timing_out = line_total("BANK_TIMING", "OUT")
        book_timing_in = line_total("BOOK_TIMING", "IN")
        book_timing_out = line_total("BOOK_TIMING", "OUT")
        adjusted_bank = bank_closing + book_timing_in - book_timing_out
        adjusted_book = book_closing + bank_timing_in - bank_timing_out
        difference = adjusted_bank - adjusted_book
        if difference != 0:
            raise ValueError(
                "Rekonsiliasi belum seimbang setelah penyesuaian: "
                f"selisih {difference} satuan moneter terkecil"
            )

        now = get_current_time_str()
        kode = generate_kode(
            c, "bank_reconciliation", transaction_date=period_end
        )
        c.execute(
            "INSERT INTO bank_reconciliation_header("
            "kode,account_id,periode,period_start,period_end,bank_opening_balance,bank_closing_balance,"
            "book_opening_balance,book_closing_balance,bank_timing_in,bank_timing_out,book_timing_in,"
            "book_timing_out,adjusted_bank_balance,adjusted_book_balance,difference,matched_count,"
            "bank_timing_count,book_timing_count,status,notes,prepared_at,prepared_by,approved_at,"
            "approved_by,created_by,branch_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                kode, account_id, period, period_start, period_end, bank_opening, bank_closing,
                book_opening, book_closing, bank_timing_in, bank_timing_out, book_timing_in,
                book_timing_out, adjusted_bank, adjusted_book, difference,
                sum(line["line_type"] == "MATCHED" for line in snapshot_lines),
                sum(line["line_type"] == "BANK_TIMING" for line in snapshot_lines),
                sum(line["line_type"] == "BOOK_TIMING" for line in snapshot_lines),
                "FINALIZED", _clean_text(notes), now, preparer, now, approver, preparer, branch_id,
            ),
        )
        for line_id, line in enumerate(snapshot_lines, start=1):
            is_reconciled = 1 if line["line_type"] == "MATCHED" else 0
            c.execute(
                "INSERT INTO bank_reconciliation_lines("
                "kode,coa_kode,tanggal,keterangan_bank,tipe_mutasi,nominal,is_reconciled,"
                "matched_journal_kode,matched_journal_line_id,bsl_statement_index_id,"
                "created_by,branch_id,link_02) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    f"{kode}-{line_id:04d}", account["coa_kode"], line["tanggal"], line["keterangan"],
                    line["tipe_mutasi"], line["nominal"], is_reconciled,
                    line["journal_kode"] if is_reconciled else None, line["journal_line_id"] if is_reconciled else None, line["bank_statement_index_id"],
                    preparer, branch_id, kode,
                ),
            )
        from core.audit_service import write_audit
        write_audit(
            c,
            "bank_reconciliation_header",
            kode,
            "INSERT",
            new_value={"account_id": account_id, "periode": period, "difference": difference},
            user=preparer,
        )
        return get_bank_reconciliation(c, kode=kode, branch_id=branch_id)
```

#### `get_reconciliation_report` (baris 1147–1523)
```python
def get_reconciliation_report(
    c,
    *,
    account_id: int,
    periode: str,
    branch_id: int,
) -> dict[str, Any]:
    """Menyajikan laporan rekonsiliasi bank komprehensif beserta pasangannya untuk pratinjau di layar.

    Mendukung dua mode:
    1. FINALIZED: Membaca rekonsiliasi tersimpan dari bank_reconciliation_header & lines
       dan memperkayanya dengan metadata pasangan jurnal GL (tanggal, modul, contra COA).
    2. LIVE / IN_PROGRESS: Menghitung saldo berjalan real-time dan memetakan mutasi bank
       yang sudah cocok vs mutasi bank belum cocok vs mutasi buku belum cocok.
    """
    period = _clean_text(periode)
    if not period:
        raise ValueError("periode wajib diisi (format YYYY-MM)")
    period_start, next_period_start = _period_bounds(period)
    period_end = (datetime.strptime(next_period_start, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")

    account = c.execute(
        "SELECT ba.id, ba.kode, ba.bank_nama, ba.no_rekening, ba.nama_rekening, ba.coa_kode, "
        "b.nama AS branch_nama, b.alamat AS branch_alamat, b.kota AS branch_kota "
        "FROM bank_accounts ba "
        "JOIN branches b ON b.branch_id = ba.branch_id "
        "WHERE ba.id = ? AND ba.branch_id = ?",
        (account_id, branch_id),
    ).fetchone()
    if not account:
        raise LookupError("Rekening bank tidak ditemukan pada cabang aktif")

    # 1. Cek apakah sudah FINALIZED
    hdr = c.execute(
        "SELECT * FROM bank_reconciliation_header WHERE account_id = ? AND periode = ? AND branch_id = ?",
        (account_id, period, branch_id),
    ).fetchone()

    lines: list[dict[str, Any]] = []

    if hdr:
        status = hdr["status"]
        bank_opening = int(hdr["bank_opening_balance"])
        bank_closing = int(hdr["bank_closing_balance"])
        book_opening = int(hdr["book_opening_balance"])
        book_closing = int(hdr["book_closing_balance"])
        bank_timing_in = int(hdr["bank_timing_in"])
        bank_timing_out = int(hdr["bank_timing_out"])
        book_timing_in = int(hdr["book_timing_in"])
        book_timing_out = int(hdr["book_timing_out"])
        adjusted_bank = int(hdr["adjusted_bank_balance"])
        adjusted_book = int(hdr["adjusted_book_balance"])
        difference = int(hdr["difference"])
        notes = hdr["notes"] or ""
        prepared_by = hdr["prepared_by"] or ""
        approved_by = hdr["approved_by"] or ""

        raw_lines = c.execute(
            "SELECT * FROM bank_reconciliation_lines WHERE link_02 = ? AND branch_id = ? ORDER BY tanggal, kode",
            (hdr["kode"], branch_id),
        ).fetchall()

        for idx, rl in enumerate(raw_lines, start=1):
            is_rec = int(rl["is_reconciled"]) == 1
            if is_rec:
                line_type = "MATCHED"
            elif rl["bsl_statement_index_id"]:
                line_type = "BANK_TIMING"
            else:
                line_type = "BOOK_TIMING"

            nominal_sen = int(rl["nominal"])
            j_date = None
            j_desc = None
            j_modul = None
            contra_coa = ""
            contra_nama = ""

            if rl["matched_journal_kode"]:
                j_info = c.execute(
                    "SELECT jh.tanggal, jh.modul, COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan "
                    "FROM journal_header jh JOIN journal_lines jl ON jl.header_kode = jh.kode "
                    "WHERE jh.kode = ? AND jl.id = ? AND jh.branch_id = ?",
                    (rl["matched_journal_kode"], rl["matched_journal_line_id"], branch_id),
                ).fetchone()
                if j_info:
                    j_date = j_info["tanggal"]
                    j_desc = j_info["keterangan"]
                    j_modul = j_info["modul"]
                contra_coa, contra_nama = _find_contra_coa(c, rl["matched_journal_kode"], account["coa_kode"], branch_id)

            lines.append(_build_report_line(
                line_id=idx,
                line_type=line_type,
                tanggal=rl["tanggal"],
                tipe_mutasi=rl["tipe_mutasi"],
                nominal_sen=nominal_sen,
                bank_statement_index_id=rl["bsl_statement_index_id"],
                keterangan_bank=rl["keterangan_bank"],
                matched_journal_kode=rl["matched_journal_kode"],
                matched_journal_line_id=rl["matched_journal_line_id"],
                journal_tanggal=j_date,
                journal_keterangan=j_desc,
                journal_modul=j_modul,
                contra_coa_kode=contra_coa,
                contra_coa_nama=contra_nama,
            ))
    else:
        # LIVE / IN_PROGRESS PREVIEW
        status = "IN_PROGRESS"
        notes = ""
        prepared_by = ""
        approved_by = ""

        statements = c.execute(
            "SELECT index_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, "
            "ref_module, ref_kode, link_02, created_at "
            "FROM bank_statements WHERE account_id = ? AND branch_id = ? "
            "AND tanggal >= ? AND tanggal < ? ORDER BY tanggal, created_at, index_id",
            (account_id, branch_id, period_start, next_period_start),
        ).fetchall()

        if statements:
            first_st = statements[0]
            last_st = statements[-1]
            bank_opening = int(first_st["saldo_setelah"]) - (
                int(first_st["nominal"]) if first_st["arah"] == "CR" else -int(first_st["nominal"])
            )
            bank_closing = int(last_st["saldo_setelah"])
        else:
            bank_opening = 0
            bank_closing = 0

        opening_row = c.execute(
            "SELECT debit, kredit FROM saldo_awal WHERE branch_id = ? AND coa_kode = ? AND periode = ?",
            (branch_id, account["coa_kode"], period[:4]),
        ).fetchone()
        book_opening = int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0

        prior_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=f"{period[:4]}-01-01",
            end_date=period_start,
            alias="jh",
            end_exclusive=True,
        )
        prior = c.execute(
            "SELECT COALESCE(SUM(jl.debit-jl.kredit), 0) AS mutation "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
            f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {prior_filter.sql}",
            (account["coa_kode"], branch_id, *prior_filter.params),
        ).fetchone()
        book_opening += int(prior["mutation"] or 0)

        book_filter = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=period_start,
            end_date=period_end,
            alias="jh",
        )
        book_rows = c.execute(
            "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, jh.tanggal, jh.modul, "
            "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan, jl.debit, jl.kredit "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
            f"WHERE jl.coa_kode = ? AND jl.branch_id = ? AND {book_filter.sql} "
            "AND (jl.debit <> 0 OR jl.kredit <> 0) "
            "ORDER BY jh.tanggal, jh.created_at, jh.kode, jl.id",
            (account["coa_kode"], branch_id, *book_filter.params),
        ).fetchall()
        book_closing = book_opening + sum(int(r["debit"]) - int(r["kredit"]) for r in book_rows)

        matched_book_keys: set[tuple[str, int]] = set()
        line_counter = 0

        for st in statements:
            line_counter += 1
            resolved = _resolve_statement_journal_line(c, st, coa_kode=account["coa_kode"], branch_id=branch_id)
            in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
            line_type = "MATCHED" if in_period else "BANK_TIMING"
            nominal_sen = int(st["nominal"])
            tipe_mutasi = "IN" if st["arah"] == "CR" else "OUT"

            j_kode = None
            j_line_id = None
            j_date = None
            j_desc = None
            j_modul = None
            contra_coa = ""
            contra_nama = ""

            if in_period:
                j_kode = resolved["journal_kode"]
                j_line_id = int(resolved["journal_line_id"])
                j_date = resolved["tanggal"]
                j_desc = resolved["keterangan"]
                j_modul = resolved["modul"] or ""
                matched_book_keys.add((j_kode, j_line_id))
                contra_coa, contra_nama = _find_contra_coa(c, j_kode, account["coa_kode"], branch_id)

            lines.append(_build_report_line(
                line_id=line_counter,
                line_type=line_type,
                tanggal=st["tanggal"],
                tipe_mutasi=tipe_mutasi,
                nominal_sen=nominal_sen,
                bank_statement_index_id=st["index_id"],
                keterangan_bank=st["keterangan"],
                matched_journal_kode=j_kode,
                matched_journal_line_id=j_line_id,
                journal_tanggal=j_date,
                journal_keterangan=j_desc,
                journal_modul=j_modul,
                contra_coa_kode=contra_coa,
                contra_coa_nama=contra_nama,
            ))

        for br in book_rows:
            key = (br["journal_kode"], int(br["journal_line_id"]))
            if key in matched_book_keys:
                continue
            line_counter += 1
            debit = int(br["debit"])
            credit = int(br["kredit"])
            nominal_sen = debit or credit
            tipe_mutasi = "IN" if debit else "OUT"
            contra_coa, contra_nama = _find_contra_coa(c, br["journal_kode"], account["coa_kode"], branch_id)

            lines.append(_build_report_line(
                line_id=line_counter,
                line_type="BOOK_TIMING",
                tanggal=br["tanggal"],
                tipe_mutasi=tipe_mutasi,
                nominal_sen=nominal_sen,
                bank_statement_index_id=None,
                keterangan_bank="",
                matched_journal_kode=br["journal_kode"],
                matched_journal_line_id=int(br["journal_line_id"]),
                journal_tanggal=br["tanggal"],
                journal_keterangan=br["keterangan"],
                journal_modul=br["modul"] or "",
                contra_coa_kode=contra_coa,
                contra_coa_nama=contra_nama,
            ))

        def _calc_total(ltype: str, direction: str) -> int:
            return sum(l["nominal_sen"] for l in lines if l["line_type"] == ltype and l["tipe_mutasi"] == direction)

        bank_timing_in = _calc_total("BANK_TIMING", "IN")
        bank_timing_out = _calc_total("BANK_TIMING", "OUT")
        book_timing_in = _calc_total("BOOK_TIMING", "IN")
        book_timing_out = _calc_total("BOOK_TIMING", "OUT")
        adjusted_bank = bank_closing + book_timing_in - book_timing_out
        adjusted_book = book_closing + bank_timing_in - bank_timing_out
        difference = adjusted_bank - adjusted_book

    matched_count = sum(1 for l in lines if l["line_type"] == "MATCHED")
    bank_timing_count = sum(1 for l in lines if l["line_type"] == "BANK_TIMING")
    book_timing_count = sum(1 for l in lines if l["line_type"] == "BOOK_TIMING")
    total_bank_statements = matched_count + bank_timing_count

    bank_total_cr_sen = sum(
        l["nominal_sen"] for l in lines
        if l["line_type"] in ("MATCHED", "BANK_TIMING") and l["tipe_mutasi"] == "IN"
    )
    bank_total_db_sen = sum(
        l["nominal_sen"] for l in lines
        if l["line_type"] in ("MATCHED", "BANK_TIMING") and l["tipe_mutasi"] == "OUT"
    )
    book_total_dr_sen = sum(
        l["nominal_sen"] for l in lines
        if l["line_type"] in ("MATCHED", "BOOK_TIMING") and l["tipe_mutasi"] == "IN"
    )
    book_total_cr_sen = sum(
        l["nominal_sen"] for l in lines
        if l["line_type"] in ("MATCHED", "BOOK_TIMING") and l["tipe_mutasi"] == "OUT"
    )

    counts = {
        "total_lines_count": len(lines),
        "matched_pairs_count": matched_count,
        "unmatched_bank_count": bank_timing_count,
        "unmatched_book_count": book_timing_count,
        "total_bank_statements": total_bank_statements,
    }
    summary = {
        "status": status,
        "bank_opening_balance_sen": bank_opening,
        "bank_closing_balance_sen": bank_closing,
        "bank_total_cr_sen": bank_total_cr_sen,
        "bank_total_db_sen": bank_total_db_sen,
        "book_opening_balance_sen": book_opening,
        "book_closing_balance_sen": book_closing,
        "book_total_dr_sen": book_total_dr_sen,
        "book_total_cr_sen": book_total_cr_sen,
        "bank_timing_in_sen": bank_timing_in,
        "bank_timing_out_sen": bank_timing_out,
        "book_timing_in_sen": book_timing_in,
        "book_timing_out_sen": book_timing_out,
        "adjusted_bank_balance_sen": adjusted_bank,
        "adjusted_book_balance_sen": adjusted_book,
        "difference_sen": difference,
        "bank_opening_balance": float(from_sen(bank_opening)),
        "bank_closing_balance": float(from_sen(bank_closing)),
        "bank_total_cr": float(from_sen(bank_total_cr_sen)),
        "bank_total_db": float(from_sen(bank_total_db_sen)),
        "book_opening_balance": float(from_sen(book_opening)),
        "book_closing_balance": float(from_sen(book_closing)),
        "book_total_dr": float(from_sen(book_total_dr_sen)),
        "book_total_cr": float(from_sen(book_total_cr_sen)),
        "bank_timing_in": float(from_sen(bank_timing_in)),
        "bank_timing_out": float(from_sen(bank_timing_out)),
        "book_timing_in": float(from_sen(book_timing_in)),
        "book_timing_out": float(from_sen(book_timing_out)),
        "adjusted_bank_balance": float(from_sen(adjusted_bank)),
        "adjusted_book_balance": float(from_sen(adjusted_book)),
        "difference": float(from_sen(difference)),
        "counts": counts,
    }

    return {
        "account_id": account["id"],
        "account_kode": account["kode"],
        "bank_nama": account["bank_nama"],
        "no_rekening": account["no_rekening"],
        "nama_rekening": account["nama_rekening"],
        "coa_kode": account["coa_kode"],
        "periode": period,
        "period_start": period_start,
        "period_end": period_end,
        "status": status,
        "notes": notes,
        "prepared_by": prepared_by,
        "approved_by": approved_by,
        "summary": summary,
        # Balances in Sen:
        "bank_opening_balance_sen": bank_opening,
        "bank_closing_balance_sen": bank_closing,
        "bank_total_cr_sen": bank_total_cr_sen,
        "bank_total_db_sen": bank_total_db_sen,
        "book_opening_balance_sen": book_opening,
        "book_closing_balance_sen": book_closing,
        "book_total_dr_sen": book_total_dr_sen,
        "book_total_cr_sen": book_total_cr_sen,
        "bank_timing_in_sen": bank_timing_in,
        "bank_timing_out_sen": bank_timing_out,
        "book_timing_in_sen": book_timing_in,
        "book_timing_out_sen": book_timing_out,
        "adjusted_bank_balance_sen": adjusted_bank,
        "adjusted_book_balance_sen": adjusted_book,
        "difference_sen": difference,
        # Balances in Rupiah:
        "bank_opening_balance": float(from_sen(bank_opening)),
        "bank_closing_balance": float(from_sen(bank_closing)),
        "bank_total_cr": float(from_sen(bank_total_cr_sen)),
        "bank_total_db": float(from_sen(bank_total_db_sen)),
        "book_opening_balance": float(from_sen(book_opening)),
        "book_closing_balance": float(from_sen(book_closing)),
        "book_total_dr": float(from_sen(book_total_dr_sen)),
        "book_total_cr": float(from_sen(book_total_cr_sen)),
        "bank_timing_in": float(from_sen(bank_timing_in)),
        "bank_timing_out": float(from_sen(bank_timing_out)),
        "book_timing_in": float(from_sen(book_timing_in)),
        "book_timing_out": float(from_sen(book_timing_out)),
        "adjusted_bank_balance": float(from_sen(adjusted_bank)),
        "adjusted_book_balance": float(from_sen(adjusted_book)),
        "difference": float(from_sen(difference)),
        # Counts:
        "total_lines_count": len(lines),
        "matched_count": matched_count,
        "bank_timing_count": bank_timing_count,
        "book_timing_count": book_timing_count,
        "total_bank_statements": total_bank_statements,
        "lines": lines,
    }
```

---

### 1.2 `routes/dashboard_api.py` (baris 1–284 utuh)

```python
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
```

---

### 1.3 `routes/saldo_awal_api.py` (baris 1–3 dan 243–258)

```python
from core.time_helper import get_current_time_str, get_current_date_str
# [OVERRIDE FROZEN FILE: routes/saldo_awal_api.py — WAVE 1A: Kecualikan baris pembalik (reversal_of_kode) pada precheck_saldo_awal]
# routes/saldo_awal_api.py — Saldo Awal endpoints
```
```python
@router.get("/api/saldo-awal/{coa_kode}/{periode}/precheck")
def precheck_saldo_awal(coa_kode: str, periode: str):
    start_date, end_date = _year_bounds(periode)
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute(
            "SELECT COUNT(*) FROM journal_lines jl "
            "JOIN journal_header jh ON jh.kode=jl.header_kode "
            "WHERE jl.coa_kode=? AND jh.tanggal>=? AND jh.tanggal<=? "
            "AND jh.is_void=0 AND jh.is_active=1 AND COALESCE(jh.reversal_of_kode, '')='' "
            "AND jh.branch_id=? AND jl.branch_id=?",
            (coa_kode, start_date, end_date, branch_id, branch_id)
        )
        r = c.fetchone_raw()
        n = r[0] if r and r[0] is not None else 0
    return {"can_delete": True, "impact": {"tx": n}}
```

---

### 1.4 `gl_engine/reports.py` (header baris 1–4, helper internal baris 1028–1242, dan `_prewarm_commercial_tax_caches` baris 1483–1545)

```python
# gl_engine/reports.py — Pure functions for financial reports (RC24-v32 / DBV-82)
# [OVERRIDE FROZEN FILE: gl_engine/reports.py — T-15 K-18: Kelengkapan commercial_tax_summary terhadap customer_dp*, contractor_billing*, & signed GL balance]
# [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Penanganan PB1 Penjualan & Pembelian di commercial_tax_summary]
# [OVERRIDE FROZEN FILE — WAVE 1A: Selaraskan helper internal commercial_tax_summary dengan build_report_filter cut-off]
```
```python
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
```
```python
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
```

---

## 2. Berkas Tes Regresi Terisolasi (`tests/test_wave1a_reversal_filter_parity.py`)

Merujuk lengkap ke berkas [test_wave1a_reversal_filter_parity.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave1a_reversal_filter_parity.py) (573 baris, 5 kasus uji terisolasi di DB sementara `tmp_path`).

---

## 3. Output Mentah Penuh Eksekusi `pytest`

### 3.1 Foto Sebelum — Baseline Eksisting (12 file, 89 passed)
Perintah: `py -m pytest tests/test_t11_kas_bank_rekon.py tests/test_t15_commercial_tax_summary.py tests/test_t07_non_destructive_void.py tests/test_t09_tax_settlement.py tests/test_t10_f10_f12.py tests/test_target2_saldo_awal_batch_guards.py tests/test_wave1a_remediation.py tests/test_wave3_remediation.py tests/test_wave4_remediation.py tests/test_h03_period_close_subledger_recon.py tests/test_counter_audit_track_a.py tests/test_contractor_billing_wave1.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 89 items

tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [  1%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [  2%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [  3%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [  4%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [  5%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [  6%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [  7%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [  8%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 10%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 11%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 12%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn PASSED [ 13%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 14%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 15%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [ 16%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 17%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 19%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 20%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 21%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 22%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 23%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 24%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 25%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 26%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 28%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 29%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 30%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 31%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 32%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 33%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 34%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 35%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 37%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 38%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 39%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 40%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 41%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 42%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 43%]
tests/test_target2_saldo_awal_batch_guards.py::test_2b2_get_saldo_awal_returns_locked_metadata PASSED [ 44%]
tests/test_target2_saldo_awal_batch_guards.py::test_2b5_rejects_empty_items_and_duplicate_coa_kode PASSED [ 46%]
tests/test_wave1a_remediation.py::test_k24_get_item_inside_db_session PASSED [ 47%]
tests/test_wave1a_remediation.py::test_t38_branches_crud_toggle_and_audit PASSED [ 48%]
tests/test_wave1a_remediation.py::test_k25_rab_movement_print_and_bank_statement_branch PASSED [ 49%]
tests/test_wave1a_remediation.py::test_k26_all_master_data_domains_hq_and_branch PASSED [ 50%]
tests/test_wave1a_remediation.py::test_t43_slip_klip_print_filter_and_render PASSED [ 51%]
tests/test_wave1a_remediation.py::test_k27_rab_delete_item_recalculates_totals PASSED [ 52%]
tests/test_wave3_remediation.py::test_helpers_chunk_and_normalize PASSED [ 53%]
tests/test_wave3_remediation.py::test_unchunked_in_above_1000_items PASSED [ 55%]
tests/test_wave3_remediation.py::test_lock_contention_t32_s33_s34 PASSED [ 56%]
tests/test_wave3_remediation.py::test_unbounded_lists_pagination PASSED  [ 57%]
tests/test_wave3_remediation.py::test_t28_commercial_tax_cross_month_void PASSED [ 58%]
tests/test_wave3_remediation.py::test_n_plus_1_eliminations_constant_queries PASSED [ 59%]
tests/test_wave3_remediation.py::test_t34_gaji_and_upah_batched_calculate_lines PASSED [ 60%]
tests/test_wave4_remediation.py::test_s07_s09_s18_draft_allowed_in_locked_period_while_direct_post_blocked PASSED [ 61%]
tests/test_wave4_remediation.py::test_s13_s17_s20_s21_branch_hq_universal_coa_and_precision_imports PASSED [ 62%]
tests/test_wave4_remediation.py::test_s23_s25_s29_s35_branch_isolation_and_coa_403_not_500 PASSED [ 64%]
tests/test_wave4_remediation.py::test_s05_s10_s11_s15_s30_s32_s36_r02_r08_wave4 PASSED [ 65%]
tests/test_h03_period_close_subledger_recon.py::test_01_normal_inventory_and_payroll_lifecycle_reconciles_clean_and_can_lock PASSED [ 66%]
tests/test_h03_period_close_subledger_recon.py::test_02_inventory_manual_gl_drift_blocks_period_close PASSED [ 67%]
tests/test_h03_period_close_subledger_recon.py::test_03_payroll_manual_gl_drift_blocks_period_close PASSED [ 68%]
tests/test_h03_period_close_subledger_recon.py::test_04_historical_cutoff_post_period_void_and_inv_disabled_bypass PASSED [ 69%]
tests/test_counter_audit_track_a.py::test_t1_1_saldo_awal_zero_sum_lock_and_delete PASSED [ 70%]
tests/test_counter_audit_track_a.py::test_t1_2_inventory_stock_card_location_closing_balance PASSED [ 71%]
tests/test_counter_audit_track_a.py::test_t1_3_payroll_orchestrator_negative_bruto_guard PASSED [ 73%]
tests/test_counter_audit_track_a.py::test_t1_4_fixed_asset_ddb_remaining_months_and_put_guard PASSED [ 74%]
tests/test_counter_audit_track_a.py::test_t2_1_customer_dp_void_anchor_guard PASSED [ 75%]
tests/test_counter_audit_track_a.py::test_t2_2_petty_cash_summary_cte PASSED [ 76%]
tests/test_counter_audit_track_a.py::test_t2_3_draft_gaji_mingguan_kode_sequence PASSED [ 77%]
tests/test_counter_audit_track_a.py::test_t2_4_get_or_create_valuation_idempotent PASSED [ 78%]
tests/test_counter_audit_track_a.py::test_t3_1_rab_atomic_approve_and_negative_ahs_guard PASSED [ 79%]
tests/test_counter_audit_track_a.py::test_t3_2_report_pdf_rab_status_and_slip_klip_cap PASSED [ 80%]
tests/test_counter_audit_track_a.py::test_t3_3_annual_closing_light_check_and_period_range PASSED [ 82%]
tests/test_counter_audit_track_a.py::test_t3_4_labor_matrix_fail_closed_and_material_report_posted_only PASSED [ 83%]
tests/test_counter_audit_track_a.py::test_t4_1_contractor_billing_pydantic_guards PASSED [ 84%]
tests/test_counter_audit_track_a.py::test_t4_1b_contractor_billing_list_over_500_chunk_250 PASSED [ 85%]
tests/test_counter_audit_track_a.py::test_t4_1c_contractor_billing_retention_and_dp_authoritative_guards PASSED [ 86%]
tests/test_counter_audit_track_a.py::test_t4_2_update_foto_removes_old_file_and_keeps_same_file PASSED [ 87%]
tests/test_counter_audit_track_a.py::test_t4_3_inventory_negative_total_line_and_stock_value_limit PASSED [ 88%]
tests/test_counter_audit_track_a.py::test_t5_1_fixed_asset_disposal_no_name_error PASSED [ 89%]
tests/test_counter_audit_track_a.py::test_t5_2_delete_tax_rate_no_name_error PASSED [ 91%]
tests/test_contractor_billing_wave1.py::test_a_void_termin_blocked_when_dp_resolved_409 PASSED [ 92%]
tests/test_contractor_billing_wave1.py::test_b_void_termin_blocked_when_dp_void_409 PASSED [ 93%]
tests/test_contractor_billing_wave1.py::test_c_void_retention_and_termin_same_year_atomic_and_zero_tax_summary PASSED [ 94%]
tests/test_contractor_billing_wave1.py::test_d_void_termin_cross_fiscal_year_rejected_403 PASSED [ 95%]
tests/test_contractor_billing_wave1.py::test_e_void_termin_before_doc_date_rejected_400 PASSED [ 96%]
tests/test_contractor_billing_wave1.py::test_f_void_termin_blocked_when_active_retention_exists_despite_zero_flag PASSED [ 97%]
tests/test_contractor_billing_wave1.py::test_g_retention_claim_tax_ledger_links_journal_kode_for_settlement PASSED [ 98%]
tests/test_contractor_billing_wave1.py::test_h_npwp_compliance_enforced_when_ppn_off_and_setting_required PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 2140 warnings
tests/test_t15_commercial_tax_summary.py: 3745 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 2152 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
tests/test_t15_commercial_tax_summary.py: 3789 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t10_f10_f12.py: 3 warnings
tests/test_wave4_remediation.py: 9 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge
tests/test_wave4_remediation.py::test_s13_s17_s20_s21_branch_hq_universal_coa_and_precision_imports
tests/test_wave4_remediation.py::test_s13_s17_s20_s21_branch_hq_universal_coa_and_precision_imports
tests/test_wave4_remediation.py::test_s23_s25_s29_s35_branch_isolation_and_coa_403_not_500
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 89 passed, 11910 warnings in 55.44s =====================
```

### 3.2 Foto Sebelum — Reproduksi Kasus Uji Wave 1A Pra-Edit (`5 failed`)
Perintah: `py -m pytest tests/test_wave1a_reversal_filter_parity.py -v --tb=short`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match FAILED [ 20%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void FAILED [ 40%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss FAILED [ 60%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows FAILED [ 80%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void FAILED [100%]

================================== FAILURES ===================================
__ test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match __
tests\test_wave1a_reversal_filter_parity.py:197: in test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match
    assert auto["suggestions"] == [], f"Baris reversal lolos suggest_auto_matches: {auto}"
E   AssertionError: Baris reversal lolos suggest_auto_matches: {'account_id': 1, 'periode': '2026-11', 'scanned': 1, 'suggestions': [{'bank_line_kode': 'STMT-REV-01', 'tanggal': '2026-11-05', 'nominal': 100000000, 'arah': 'DB', 'keterangan': 'Mutasi keluar uji reversal', 'candidate': {'journal_kode': 'REV-JRN-MATCH-ORIG-1', 'journal_line_id': 1, 'tanggal_jurnal': '2026-11-05', 'keterangan': 'Penerimaan salah catat'}}], 'ambiguous': 0, 'ambiguous_items': [], 'no_match': 0}
E   assert [{'arah': 'DB...versal', ...}] == []
E     
E     Left contains one more item: {'arah': 'DB', 'bank_line_kode': 'STMT-REV-01', 'candidate': {'journal_kode': 'REV-JRN-MATCH-ORIG-1', 'journal_line_id...eterangan': 'Penerimaan salah catat', 'tanggal_jurnal': '2026-11-05'}, 'keterangan': 'Mutasi keluar uji reversal', ...}
E     
E     Full diff:
E     - []
E     + [
E     +     {...
E     
E     ...Full output truncated (13 lines hidden), use '-vv' to show
---------------------------- Captured stdout setup ----------------------------
Seed: 43 numbering rules seeded and synchronized.
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '10201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '40101' (Pendapatan) normal balance KREDIT, tapi diisi DEBIT.
_ test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void _
tests\test_wave1a_reversal_filter_parity.py:301: in test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void
    assert rep_oct["book_closing_balance_sen"] == to_sen(gl_oct["saldo_akhir"])
E   AssertionError: assert 700000000 == 800000000
E    +  where 800000000 = to_sen(Decimal('8000000'))
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '10201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '40101' (Pendapatan) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA '10201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '40101' (Pendapatan) normal balance KREDIT, tapi diisi DEBIT.
______ test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss _______
tests\test_wave1a_reversal_filter_parity.py:423: in test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss
    assert dash["trx_count"] == 2
E   assert 4 == 2
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '10201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '10201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '60101' (Beban) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '60101' (Beban) normal balance DEBIT, tapi diisi KREDIT.
__________ test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows __________
tests\test_wave1a_reversal_filter_parity.py:487: in test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows
    assert res_10201["impact"]["tx"] == 1
E   assert 2 == 1
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '10201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '40101' (Pendapatan) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA '10202' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '40101' (Pendapatan) normal balance KREDIT, tapi diisi DEBIT.
_ test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void __
tests\test_wave1a_reversal_filter_parity.py:567: in test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void
    assert by_src["PURCHASE"]["journal_kode"] == j_pi
E   AssertionError: assert '' == 'JRN-PI-CUT'
E     
E     - JRN-PI-CUT
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '60101' (Beban) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '11501' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '20101' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA '11201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '40101' (Pendapatan) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:387 COA '21502' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match
FAILED tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void
FAILED tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss
FAILED tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows
FAILED tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void
====================== 5 failed, 1070 warnings in 3.83s =======================
```

### 3.3 Foto Sesudah — Tes Terisolasi Wave 1A (`5 passed`)
Perintah: `py -m pytest tests/test_wave1a_reversal_filter_parity.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [ 20%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [ 40%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [ 60%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [ 80%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 5 passed, 1070 warnings in 3.80s =======================
```

### 3.4 Foto Sesudah — Suite Anti-Regresi Penuh (19 file, `140 passed`)
Perintah: `py -m pytest tests/test_wave1a_reversal_filter_parity.py tests/test_t11_kas_bank_rekon.py tests/test_t15_commercial_tax_summary.py tests/test_t07_non_destructive_void.py tests/test_t09_tax_settlement.py tests/test_t10_f10_f12.py tests/test_target2_saldo_awal_batch_guards.py tests/test_wave1a_remediation.py tests/test_wave1b_remediation.py tests/test_wave1c_remediation.py tests/test_wave2_remediation.py tests/test_wave3_remediation.py tests/test_wave4_remediation.py tests/test_h03_period_close_subledger_recon.py tests/test_counter_audit_track_a.py tests/test_contractor_billing_wave1.py tests/test_t04_k07_verification.py tests/test_t08_kwitansi_ar_settlement.py tests/test_t14_commercial_tax_settlement.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 140 items

tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [  0%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [  1%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [  2%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [  2%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [  3%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [  4%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [  5%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [  5%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [  6%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [  7%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [  7%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [  8%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [  9%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 10%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 10%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 11%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn PASSED [ 12%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 12%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 13%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [ 14%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 15%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 15%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 16%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 17%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 17%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 18%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 19%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 20%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 20%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 21%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 22%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 22%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 23%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 24%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 25%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 25%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 26%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 27%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 27%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 28%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 29%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 30%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 30%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 31%]
tests/test_target2_saldo_awal_batch_guards.py::test_2b2_get_saldo_awal_returns_locked_metadata PASSED [ 32%]
tests/test_target2_saldo_awal_batch_guards.py::test_2b5_rejects_empty_items_and_duplicate_coa_kode PASSED [ 32%]
tests/test_wave1a_remediation.py::test_k24_get_item_inside_db_session PASSED [ 33%]
tests/test_wave1a_remediation.py::test_t38_branches_crud_toggle_and_audit PASSED [ 34%]
tests/test_wave1a_remediation.py::test_k25_rab_movement_print_and_bank_statement_branch PASSED [ 35%]
tests/test_wave1a_remediation.py::test_k26_all_master_data_domains_hq_and_branch PASSED [ 35%]
tests/test_wave1a_remediation.py::test_t43_slip_klip_print_filter_and_render PASSED [ 36%]
tests/test_wave1a_remediation.py::test_k27_rab_delete_item_recalculates_totals PASSED [ 37%]
tests/test_wave1b_remediation.py::test_k12_static_uploads_config_and_db_test_hardening PASSED [ 37%]
tests/test_wave1b_remediation.py::test_t25_r05_s37_upload_magic_bytes_and_cleanup PASSED [ 38%]
tests/test_wave1b_remediation.py::test_k13_t26_session_revocation_commit_rotation_and_lockout PASSED [ 39%]
tests/test_wave1b_remediation.py::test_k15_t39_settings_and_numbering_rbac_key_scoping PASSED [ 40%]
tests/test_wave1b_remediation.py::test_k16_k17_backup_snapshot_and_raw_sql_patch_disabled PASSED [ 40%]
tests/test_wave1c_remediation.py::test_k05_k06_t03_customer_dp_negative_pph_and_draft_delete_guard PASSED [ 41%]
tests/test_wave1c_remediation.py::test_k06_customer_dp_draft_delete_with_lock PASSED [ 42%]
tests/test_wave1c_remediation.py::test_k14_s28_contractor_billing_negative_and_retention_cap PASSED [ 42%]
tests/test_wave1c_remediation.py::test_k18_k02_k04_saldo_awal_period_scoped_lock_and_import[asyncio] PASSED [ 43%]
tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock PASSED [ 44%]
tests/test_wave1c_remediation.py::test_k07_k22_k23_petty_cash_hq_bank_fixed_asset_and_same_cc_transfer PASSED [ 45%]
tests/test_wave2_remediation.py::test_k10_inventory_valuation_branch_isolation PASSED [ 45%]
tests/test_wave2_remediation.py::test_t21_project_labor_matrix_no_cartesian_and_remaining_kasbon PASSED [ 46%]
tests/test_wave2_remediation.py::test_t22_material_procurement_report_real_partial_payment_and_branch PASSED [ 47%]
tests/test_wave2_remediation.py::test_t23_payroll_tax_report_and_pdf_branch_master_join PASSED [ 47%]
tests/test_wave2_remediation.py::test_t24_fixed_asset_double_declining_balance PASSED [ 48%]
tests/test_wave2_remediation.py::test_t27_gaji_mingguan_void_blocked_when_consolidated PASSED [ 49%]
tests/test_wave2_remediation.py::test_t29_t40_cross_branch_idor_guards PASSED [ 50%]
tests/test_wave2_remediation.py::test_t42_payroll_pdf_readonly_get_and_draft_guard PASSED [ 50%]
tests/test_wave2_remediation.py::test_t44_payroll_master_actor_audit_trail PASSED [ 51%]
tests/test_wave2_remediation.py::test_t37_import_ter_branch_guard_audit_and_import_sync PASSED [ 52%]
tests/test_wave2_remediation.py::test_t05_t16_t17_t18_no_like_refund_and_dynamic_coa_taxonomy PASSED [ 52%]
tests/test_wave3_remediation.py::test_helpers_chunk_and_normalize PASSED [ 53%]
tests/test_wave3_remediation.py::test_unchunked_in_above_1000_items PASSED [ 54%]
tests/test_wave3_remediation.py::test_lock_contention_t32_s33_s34 PASSED [ 55%]
tests/test_wave3_remediation.py::test_unbounded_lists_pagination PASSED  [ 55%]
tests/test_wave3_remediation.py::test_t28_commercial_tax_cross_month_void PASSED [ 56%]
tests/test_wave3_remediation.py::test_n_plus_1_eliminations_constant_queries PASSED [ 57%]
tests/test_wave3_remediation.py::test_t34_gaji_and_upah_batched_calculate_lines PASSED [ 57%]
tests/test_wave4_remediation.py::test_s07_s09_s18_draft_allowed_in_locked_period_while_direct_post_blocked PASSED [ 58%]
tests/test_wave4_remediation.py::test_s13_s17_s20_s21_branch_hq_universal_coa_and_precision_imports PASSED [ 59%]
tests/test_wave4_remediation.py::test_s23_s25_s29_s35_branch_isolation_and_coa_403_not_500 PASSED [ 60%]
tests/test_wave4_remediation.py::test_s05_s10_s11_s15_s30_s32_s36_r02_r08_wave4 PASSED [ 60%]
tests/test_h03_period_close_subledger_recon.py::test_01_normal_inventory_and_payroll_lifecycle_reconciles_clean_and_can_lock PASSED [ 61%]
tests/test_h03_period_close_subledger_recon.py::test_02_inventory_manual_gl_drift_blocks_period_close PASSED [ 62%]
tests/test_h03_period_close_subledger_recon.py::test_03_payroll_manual_gl_drift_blocks_period_close PASSED [ 62%]
tests/test_h03_period_close_subledger_recon.py::test_04_historical_cutoff_post_period_void_and_inv_disabled_bypass PASSED [ 63%]
tests/test_counter_audit_track_a.py::test_t1_1_saldo_awal_zero_sum_lock_and_delete PASSED [ 64%]
tests/test_counter_audit_track_a.py::test_t1_2_inventory_stock_card_location_closing_balance PASSED [ 65%]
tests/test_counter_audit_track_a.py::test_t1_3_payroll_orchestrator_negative_bruto_guard PASSED [ 65%]
tests/test_counter_audit_track_a.py::test_t1_4_fixed_asset_ddb_remaining_months_and_put_guard PASSED [ 66%]
tests/test_counter_audit_track_a.py::test_t2_1_customer_dp_void_anchor_guard PASSED [ 67%]
tests/test_counter_audit_track_a.py::test_t2_2_petty_cash_summary_cte PASSED [ 67%]
tests/test_counter_audit_track_a.py::test_t2_3_draft_gaji_mingguan_kode_sequence PASSED [ 68%]
tests/test_counter_audit_track_a.py::test_t2_4_get_or_create_valuation_idempotent PASSED [ 69%]
tests/test_counter_audit_track_a.py::test_t3_1_rab_atomic_approve_and_negative_ahs_guard PASSED [ 70%]
tests/test_counter_audit_track_a.py::test_t3_2_report_pdf_rab_status_and_slip_klip_cap PASSED [ 70%]
tests/test_counter_audit_track_a.py::test_t3_3_annual_closing_light_check_and_period_range PASSED [ 71%]
tests/test_counter_audit_track_a.py::test_t3_4_labor_matrix_fail_closed_and_material_report_posted_only PASSED [ 72%]
tests/test_counter_audit_track_a.py::test_t4_1_contractor_billing_pydantic_guards PASSED [ 72%]
tests/test_counter_audit_track_a.py::test_t4_1b_contractor_billing_list_over_500_chunk_250 PASSED [ 73%]
tests/test_counter_audit_track_a.py::test_t4_1c_contractor_billing_retention_and_dp_authoritative_guards PASSED [ 74%]
tests/test_counter_audit_track_a.py::test_t4_2_update_foto_removes_old_file_and_keeps_same_file PASSED [ 75%]
tests/test_counter_audit_track_a.py::test_t4_3_inventory_negative_total_line_and_stock_value_limit PASSED [ 75%]
tests/test_counter_audit_track_a.py::test_t5_1_fixed_asset_disposal_no_name_error PASSED [ 76%]
tests/test_counter_audit_track_a.py::test_t5_2_delete_tax_rate_no_name_error PASSED [ 77%]
tests/test_contractor_billing_wave1.py::test_a_void_termin_blocked_when_dp_resolved_409 PASSED [ 77%]
tests/test_contractor_billing_wave1.py::test_b_void_termin_blocked_when_dp_void_409 PASSED [ 78%]
tests/test_contractor_billing_wave1.py::test_c_void_retention_and_termin_same_year_atomic_and_zero_tax_summary PASSED [ 79%]
tests/test_contractor_billing_wave1.py::test_d_void_termin_cross_fiscal_year_rejected_403 PASSED [ 80%]
tests/test_contractor_billing_wave1.py::test_e_void_termin_before_doc_date_rejected_400 PASSED [ 80%]
tests/test_contractor_billing_wave1.py::test_f_void_termin_blocked_when_active_retention_exists_despite_zero_flag PASSED [ 81%]
tests/test_contractor_billing_wave1.py::test_g_retention_claim_tax_ledger_links_journal_kode_for_settlement PASSED [ 82%]
tests/test_contractor_billing_wave1.py::test_h_npwp_compliance_enforced_when_ppn_off_and_setting_required PASSED [ 82%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [ 83%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [ 84%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [ 85%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 85%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 86%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 87%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 87%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 88%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 89%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 90%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 90%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 91%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 92%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 92%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 93%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 94%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 95%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 95%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 96%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 97%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 97%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 98%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 99%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 3217 warnings
tests/test_t15_commercial_tax_summary.py: 3745 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 3237 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
tests/test_t15_commercial_tax_summary.py: 3789 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_wave1b_remediation.py: 38 warnings
tests/test_t14_commercial_tax_settlement.py: 46 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t15_commercial_tax_summary.py: 3 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t14_commercial_tax_settlement.py: 7 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t10_f10_f12.py: 3 warnings
tests/test_wave1c_remediation.py: 9 warnings
tests/test_wave2_remediation.py: 9 warnings
tests/test_wave4_remediation.py: 9 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t10_f10_f12.py: 1 warning
tests/test_wave1c_remediation.py: 3 warnings
tests/test_wave2_remediation.py: 3 warnings
tests/test_wave4_remediation.py: 3 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
  C:\Users\athia\Documents\00CEPLOK 1\rab\routes.py:109: PydanticDeprecatedSince20: The `dict` method is deprecated; use `model_dump` instead. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.12/migration/
    project = svc.create_project(conn, b.dict(), user['id'], user['branch_id'])

tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
  C:\Users\athia\Documents\00CEPLOK 1\rab\routes.py:177: PydanticDeprecatedSince20: The `dict` method is deprecated; use `model_dump` instead. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.12/migration/
    version = svc.create_version(conn, project_kode, b.dict(), user['id'], user['branch_id'])

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=============== 140 passed, 14191 warnings in 73.23s (0:01:13) ================
```
