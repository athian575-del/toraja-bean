from __future__ import annotations
from core.time_helper import get_current_time_str, get_current_date_str
import logging

from datetime import datetime, timedelta, timezone
from typing import Any

from core import db
from core.audit_links import claim_bank_statement, unclaim_bank_statement
from core.numbering import generate_kode
from core.settings import get_current_branch_id
from core.utils import check_period_lock, get_saldo_awal_totals_sen
from core.money import from_sen
from gl_engine.policy import build_report_filter

_log = logging.getLogger(__name__)



def _period_bounds(periode: str) -> tuple[str, str]:
    try:
        month_start = datetime.strptime(_clean_text(periode), "%Y-%m").replace(day=1)
    except ValueError as ex:
        raise ValueError("periode harus berformat YYYY-MM") from ex
    next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
    return month_start.strftime("%Y-%m-%d"), next_month.strftime("%Y-%m-%d")


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().split())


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


def _build_quick_adjust_lines(
    *,
    arah: str,
    bank_coa_kode: str,
    contra_coa_kode: str,
    contra_report_type: str,
    nominal_dec: Any,
    memo: str,
    cost_center: str | None = None,
) -> list[Any]:
    """Susun baris jurnal Quick Adjustment: baris bank (BS) tanpa cost_center,
    dan akun lawan hanya diberi cost_center jika report_type == 'PL'."""
    from core.journal_service import JournalLine

    clean_cc = _clean_text(cost_center)
    contra_cc = clean_cc if contra_report_type == "PL" and clean_cc else ""
    if arah == "CR":
        return [
            JournalLine(
                coa_kode=bank_coa_kode,
                debit=nominal_dec,
                kredit=from_sen(0),
                keterangan=memo,
                cost_center="",
            ),
            JournalLine(
                coa_kode=contra_coa_kode,
                debit=from_sen(0),
                kredit=nominal_dec,
                keterangan=memo,
                cost_center=contra_cc,
            ),
        ]
    return [
        JournalLine(
            coa_kode=contra_coa_kode,
            debit=nominal_dec,
            kredit=from_sen(0),
            keterangan=memo,
            cost_center=contra_cc,
        ),
        JournalLine(
            coa_kode=bank_coa_kode,
            debit=from_sen(0),
            kredit=nominal_dec,
            keterangan=memo,
            cost_center="",
        ),
    ]


def execute_quick_adjustment(
    *,
    bank_line_kode: str,
    contra_coa_kode: str,
    keterangan: str = "",
    cost_center: str | None = None,
    user_name: str,
) -> dict[str, Any]:
    """Buat jurnal penyesuaian instan untuk baris bank yang belum memiliki pencatatan di GL

    Contoh: Biaya administrasi bank, pendapatan bunga / jasa giro, atau pajak bunga.
    Menghasilkan Jurnal Umum (JU) resmi via write_journal() dan langsung mengaitkannya
    secara atomik dengan mutasi bank tersebut.
    """
    kode = _clean_text(bank_line_kode)
    contra_coa = _clean_text(contra_coa_kode)
    actor = _clean_text(user_name)
    if not kode:
        raise ValueError("bank_line_kode wajib diisi")
    if not contra_coa:
        raise ValueError("contra_coa_kode (COA lawan penyesuaian) wajib diisi")
    if not actor:
        raise ValueError("Identitas pengguna (user_name) wajib diisi")

    with db() as c:
        c.begin_write()
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"bank-reconcile-adjust:{kode}")

        # 1. Pastikan bank line masih STAGING
        bank_line = c.execute(
            "SELECT bs.index_id, bs.account_id, ba.coa_kode AS bank_coa_kode, "
            "bs.tanggal, bs.arah, bs.nominal, bs.keterangan "
            "FROM bank_statements bs JOIN bank_accounts ba "
            "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
            "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
            (kode, branch_id),
        ).fetchone()
        if not bank_line:
            raise ValueError("Baris bank tidak ditemukan atau sudah direkonsiliasi.")

        # 2. Pastikan periode belum difinalisasi dan tidak terkunci
        periode = bank_line["tanggal"][:7]
        check_period_lock(c, bank_line["tanggal"])
        if c.execute(
            "SELECT 1 FROM bank_reconciliation_header WHERE account_id=? AND periode=? AND branch_id=?",
            (bank_line["account_id"], periode, branch_id),
        ).fetchone():
            raise ValueError("Periode rekening ini sudah difinalisasi.")

        # 3. Validasi contra_coa: aktif, leaf, non-contra, bukan rekening bank sendiri,
        # sesuai arah mutasi, dan bukan akun modul bisnis/pajak/gaji/HPP.
        if contra_coa == bank_line["bank_coa_kode"]:
            raise ValueError("COA lawan tidak boleh sama dengan COA rekening bank yang direkonsiliasi.")

        target_coa = c.execute(
            "SELECT c.kode, c.nama, c.is_leaf, c.is_contra, "
            "COALESCE(c.anchor_1, '') AS anchor_1, "
            "cat.report_type, cat.normal_balance "
            "FROM coa c "
            "JOIN coa_categories cat ON cat.id = c.category_id "
            "WHERE c.kode=? AND c.is_active=1",
            (contra_coa,),
        ).fetchone()
        if not target_coa:
            raise ValueError(f"COA lawan {contra_coa} tidak ditemukan atau tidak aktif.")
        if int(target_coa["is_leaf"] or 0) != 1:
            raise ValueError(f"COA lawan {contra_coa} adalah akun induk dan tidak dapat dipakai dalam transaksi.")
        if int(target_coa["is_contra"] or 0) != 0:
            raise ValueError(f"COA lawan {contra_coa} adalah akun kontra dan tidak diizinkan untuk penyesuaian bank.")

        if bank_line["arah"] == "CR":
            if (
                target_coa["report_type"] != "PL"
                or target_coa["normal_balance"] != "K"
                or target_coa["anchor_1"] != "ROLE_REVENUE_OTHER"
            ):
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi masuk. "
                    "Hanya akun Pendapatan Non-Operasional/Bunga Bank (ROLE_REVENUE_OTHER) yang diizinkan."
                )
        else:
            if (
                target_coa["report_type"] != "PL"
                or target_coa["normal_balance"] != "D"
                or target_coa["anchor_1"] not in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
            ):
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi keluar. "
                    "Hanya akun Beban Operasional/Lain-lain non-HPP yang diizinkan."
                )

            blocked_expense_keys = (
                "akun_gaji",
                "akun_beban_pph21",
                "akun_beban_pph_final_umkm",
                "akun_beban_pph_final_konstruksi",
                "inv_coa_hpp",
            )
            placeholders_b = ",".join("?" for _ in blocked_expense_keys)
            blocked_rows = c.execute(
                f"SELECT key, value FROM settings "
                f"WHERE key IN ({placeholders_b}) AND COALESCE(value, '') <> ''",
                blocked_expense_keys,
            ).fetchall()
            blocked_coas = {r["value"]: r["key"] for r in blocked_rows if r["value"]}
            if contra_coa in blocked_coas:
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' terikat pengaturan modul "
                    f"({blocked_coas[contra_coa]}) dan tidak diizinkan untuk Quick Adjustment rekonsiliasi bank."
                )

        # 4. Buat JournalPayload untuk write_journal
        from core.journal_service import JournalPayload, write_journal
        from core.money import from_sen
        from core.numbering import generate_kode

        jh_kode = generate_kode(c, "journal", transaction_date=bank_line["tanggal"])
        memo = _clean_text(keterangan) or bank_line["keterangan"] or f"Penyesuaian rekonsiliasi {kode}"
        nominal_dec = from_sen(bank_line["nominal"])
        clean_cc = _clean_text(cost_center)

        # Bank arah CR = Uang Masuk ke Bank (Bank DEBIT, Pendapatan/Lawan KREDIT)
        # Bank arah DB = Uang Keluar dari Bank (Beban/Lawan DEBIT, Bank KREDIT)
        # Baris akun bank (BS) tidak boleh menerima cost_center; akun lawan hanya menerima cost_center jika PL.
        lines = _build_quick_adjust_lines(
            arah=bank_line["arah"],
            bank_coa_kode=bank_line["bank_coa_kode"],
            contra_coa_kode=contra_coa,
            contra_report_type=target_coa["report_type"],
            nominal_dec=nominal_dec,
            memo=memo,
            cost_center=clean_cc,
        )

        payload = JournalPayload(
            tanggal=bank_line["tanggal"],
            no_dokumen=jh_kode,
            modul="JU",
            lines=lines,
            keterangan=memo,
            cost_center=clean_cc,
            source_type="bank_statements",
            source_kode=kode,
            created_by=actor,
        )
        write_journal(c, payload)

        # 5. Dapatkan journal_lines.id untuk baris akun bank
        jl_bank = c.execute(
            "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=? AND branch_id=?",
            (jh_kode, bank_line["bank_coa_kode"], branch_id),
        ).fetchone()
        if not jl_bank:
            raise ValueError("Gagal memetakan baris jurnal akun bank.")

        # 6. Kaitkan bank_statements via Central Single Gatekeeper (verifikasi nominal & arah atomik)
        from core.audit_links import verify_and_claim_bank_statement
        verify_and_claim_bank_statement(
            c,
            index_id=kode,
            ref_module="journal",
            ref_kode=jh_kode,
            nominal_sen=int(bank_line["nominal"]),
            arah=bank_line["arah"],
        )
        c.execute(
            "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
            (str(jl_bank["id"]), kode, branch_id),
        )

        return {
            "bank_line_kode": kode,
            "journal_kode": jh_kode,
            "journal_line_id": jl_bank["id"],
        }



def execute_unmatch(bank_line_kode: str, void_by: str) -> bool:
    """Batalkan match pada baris bank yang sudah POSTED, kembalikan ke STAGING.

    Hanya diizinkan jika:
    - bank_line status='POSTED' dan ref_module='journal'
    - Periode rekening BELUM difinalisasi (tidak ada bank_reconciliation_header)

    Memungkinkan akuntan memperbaiki kesalahan pilih jurnal sebelum finalisasi.
    """
    kode = _clean_text(bank_line_kode)
    actor = _clean_text(void_by)
    if not kode:
        raise ValueError("bank_line_kode wajib diisi")
    if not actor:
        raise ValueError("Identitas pengguna (void_by) wajib diisi")

    with db() as c:
        c.begin_write()
        branch_id = get_current_branch_id(c)

        c.lock_transaction_key(f"bank-reconciliation-unmatch:{kode}")

        bank_line = c.execute(
            "SELECT bs.index_id, bs.account_id, bs.tanggal, bs.status, "
            "bs.ref_module, bs.ref_kode, bs.link_02 "
            "FROM bank_statements bs "
            "WHERE bs.index_id=? AND bs.branch_id=?",
            (kode, branch_id),
        ).fetchone()
        if not bank_line:
            raise ValueError("Baris bank tidak ditemukan pada cabang aktif.")
        if bank_line["status"] != "POSTED":
            raise ValueError("Baris bank belum dicocokkan (status bukan POSTED).")
        if bank_line["ref_module"] != "journal":
            raise ValueError(
                "Baris bank terikat ke modul lain, bukan hasil match rekonsiliasi manual."
            )

        # Guard: periode belum difinalisasi
        periode = bank_line["tanggal"][:7]
        if c.execute(
            "SELECT 1 FROM bank_reconciliation_header "
            "WHERE account_id=? AND periode=? AND branch_id=?",
            (bank_line["account_id"], periode, branch_id),
        ).fetchone():
            raise ValueError(
                "Periode rekening ini sudah difinalisasi. "
                "Batalkan match tidak diizinkan setelah finalisasi."
            )

        # 1. Identifikasi apakah baris bank ini terhubung ke Quick Adjustment Journal
        ref_mod = (bank_line["ref_module"] or "").strip()
        ref_kod = (bank_line["ref_kode"] or "").strip()
        if not ref_kod:
            raise ValueError("Data klaim baris bank tidak valid: ref_kode kosong.")

        # 2. Hapus link_02 (journal_line_id) dan kembalikan ke STAGING via unclaim
        c.execute(
            "UPDATE bank_statements SET link_02=NULL "
            "WHERE index_id=? AND branch_id=?",
            (kode, branch_id),
        )
        unclaim_bank_statement(
            c,
            index_id=kode,
            ref_module=ref_mod,
            ref_kode=ref_kod,
        )

        # 3. Jika jurnal dibuat via Quick Adjustment, void jurnal tersebut untuk mencegah Ghost Journal di GL
        if ref_mod == "journal" and ref_kod:
            jh = c.execute(
                "SELECT kode, source_type, source_kode, is_void "
                "FROM journal_header WHERE kode=? AND branch_id=?",
                (ref_kod, branch_id),
            ).fetchone()
            if jh and jh["source_type"] == "bank_statements" and jh["source_kode"] == kode and not jh["is_void"]:
                from core.journal_service import void_journal
                void_journal(
                    c,
                    no_dokumen=jh["kode"],
                    reason=f"Batal penyesuaian cepat mutasi bank {kode}",
                    void_by=actor,
                )
                # Bebaskan indeks unik idx_jh_source agar mutasi ini dapat disesuaikan ulang jika perlu
                c.execute(
                    "UPDATE journal_header SET source_kode=? WHERE kode=?",
                    (f"{kode}#VOID-{jh['kode']}", jh["kode"]),
                )

    return True


def get_posted_bank_lines(
    account_id: int | None = None,
    periode: str | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    """Daftar mutasi bank yang sudah dicocokkan (status=POSTED, ref_module='journal').

    Digunakan di panel 'Sudah Dicocokkan' untuk memungkinkan unmatch/koreksi.
    Hanya menampilkan periode yang BELUM difinalisasi.
    """
    with db() as c:
        where_parts = [
            "bs.status='POSTED'",
            "bs.branch_id=?",
        ]
        params: list[Any] = [get_current_branch_id(c)]
        if account_id:
            where_parts.append("bs.account_id=?")
            params.append(account_id)
        if periode:
            period_start, period_end = _period_bounds(periode)
            where_parts.append("bs.tanggal>=? AND bs.tanggal<?")
            params.extend((period_start, period_end))
            # Exclude periode yang sudah FINALIZED
            where_parts.append(
                "NOT EXISTS (SELECT 1 FROM bank_reconciliation_header brh "
                "WHERE brh.account_id=bs.account_id AND brh.periode=? AND brh.branch_id=bs.branch_id)"
            )
            params.append(periode)

        params.append(max(1, min(limit, 2000)))
        return c.execute(
            "SELECT bs.index_id AS kode, bs.account_id, bs.periode, "
            "ba.kode AS account_kode, ba.bank_nama, ba.no_rekening, ba.nama_rekening, ba.coa_kode, "
            "bs.tanggal, bs.keterangan AS keterangan_bank, "
            "CASE WHEN bs.arah='CR' THEN 'IN' ELSE 'OUT' END AS tipe_mutasi, "
            "bs.nominal, bs.ref_kode AS matched_journal_kode, bs.link_02 AS matched_journal_line_id, "
            "bs.ref_module "
            "FROM bank_statements bs JOIN bank_accounts ba "
            "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
            f"WHERE {' AND '.join(where_parts)} "
            "ORDER BY tanggal DESC, kode DESC "
            "LIMIT ?",
            tuple(params),
        ).fetchall()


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

        sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, period[:4], account["coa_kode"])
        book_opening = sa_dr - sa_cr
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


def get_bank_reconciliation(c, *, kode: str, branch_id: int) -> dict[str, Any]:
    header = c.execute(
        "SELECT brh.*,ba.kode AS account_kode,ba.bank_nama,ba.no_rekening,ba.nama_rekening,"
        "ba.coa_kode,b.nama AS branch_nama,b.alamat AS branch_alamat,b.kota AS branch_kota,"
        "b.telp AS branch_telp,b.hp AS branch_hp "
        "FROM bank_reconciliation_header brh "
        "JOIN bank_accounts ba ON ba.id=brh.account_id AND ba.branch_id=brh.branch_id "
        "JOIN branches b ON b.branch_id=brh.branch_id "
        "WHERE brh.kode=? AND brh.branch_id=?",
        (kode, branch_id),
    ).fetchone()
    if not header:
        raise LookupError("Rekonsiliasi bank tidak ditemukan pada cabang aktif")
    result = dict(header)
    raw_lines = c.execute(
        "SELECT * FROM bank_reconciliation_lines WHERE link_02=? AND branch_id=? ORDER BY kode",
        (kode, branch_id),
    ).fetchall()
    
    mapped_lines = []
    for idx, line in enumerate(raw_lines, start=1):
        line_dict = dict(line)
        if line_dict["is_reconciled"] == 1:
            line_type = "MATCHED"
        elif line_dict["bsl_statement_index_id"]:
            line_type = "BANK_TIMING"
        else:
            line_type = "BOOK_TIMING"
            
        line_dict["id"] = idx
        line_dict["line_type"] = line_type
        line_dict["bank_statement_index_id"] = line_dict["bsl_statement_index_id"]
        line_dict["journal_kode"] = line_dict["matched_journal_kode"]
        line_dict["journal_line_id"] = line_dict["matched_journal_line_id"]
        line_dict["keterangan"] = line_dict["keterangan_bank"]
        mapped_lines.append(line_dict)
        
    result["lines"] = mapped_lines
    return result


def find_bank_reconciliation(c, *, account_id: int, periode: str, branch_id: int):
    row = c.execute(
        "SELECT kode FROM bank_reconciliation_header WHERE account_id=? AND periode=? AND branch_id=?",
        (account_id, _clean_text(periode), branch_id),
    ).fetchone()
    return get_bank_reconciliation(c, kode=row["kode"], branch_id=branch_id) if row else None


def _find_contra_coa(c, journal_kode: str, bank_coa_kode: str, branch_id: int) -> tuple[str, str]:
    """Cari akun lawan (contra account) pada jurnal pembukuan terkait."""
    if not journal_kode:
        return "", ""
    row = c.execute(
        "SELECT jl.coa_kode, COALESCE(c.nama, '') AS coa_nama "
        "FROM journal_lines jl "
        "LEFT JOIN coa c ON c.kode = jl.coa_kode "
        "WHERE jl.header_kode = ? AND jl.coa_kode != ? AND jl.branch_id = ? "
        "ORDER BY jl.id ASC LIMIT 1",
        (journal_kode, bank_coa_kode, branch_id),
    ).fetchone()
    if row:
        return str(row["coa_kode"] or ""), str(row["coa_nama"] or "")
    return "", ""


def _build_report_line(
    *,
    line_id: int,
    line_type: str,
    tanggal: str,
    tipe_mutasi: str,
    nominal_sen: int,
    bank_statement_index_id: str | None,
    keterangan_bank: str,
    matched_journal_kode: str | None,
    matched_journal_line_id: int | None,
    journal_tanggal: str | None,
    journal_keterangan: str | None,
    journal_modul: str | None,
    contra_coa_kode: str,
    contra_coa_nama: str,
) -> dict[str, Any]:
    """Susun satu baris laporan rekonsiliasi dual-ledger dengan kolom sisi Bank & GL eksplisit."""
    has_bank = line_type != "BOOK_TIMING"
    has_book = line_type != "BANK_TIMING"
    is_in = tipe_mutasi == "IN"
    is_out = tipe_mutasi == "OUT"
    nominal_rp = float(from_sen(nominal_sen))
    bank_masuk_sen = nominal_sen if (has_bank and is_in) else None
    bank_keluar_sen = nominal_sen if (has_bank and is_out) else None
    gl_debet_sen = nominal_sen if (has_book and is_in) else None
    gl_kredit_sen = nominal_sen if (has_book and is_out) else None
    return {
        "id": line_id,
        "line_type": line_type,
        "tanggal": tanggal,
        "tipe_mutasi": tipe_mutasi,
        "nominal_sen": nominal_sen,
        "nominal": nominal_rp,
        # Sisi Bank:
        "bank_statement_index_id": bank_statement_index_id,
        "keterangan_bank": keterangan_bank if has_bank else "",
        "nominal_bank_sen": nominal_sen if has_bank else None,
        "nominal_bank": nominal_rp if has_bank else None,
        "bank_masuk_sen": bank_masuk_sen,
        "bank_masuk": float(from_sen(bank_masuk_sen)) if bank_masuk_sen is not None else None,
        "bank_keluar_sen": bank_keluar_sen,
        "bank_keluar": float(from_sen(bank_keluar_sen)) if bank_keluar_sen is not None else None,
        # Sisi Buku / Jurnal GL:
        "matched_journal_kode": matched_journal_kode,
        "matched_journal_line_id": matched_journal_line_id,
        "journal_tanggal": journal_tanggal,
        "journal_keterangan": journal_keterangan,
        "journal_modul": journal_modul,
        "contra_coa_kode": contra_coa_kode,
        "contra_coa_nama": contra_coa_nama,
        "nominal_buku_sen": nominal_sen if has_book else None,
        "nominal_buku": nominal_rp if has_book else None,
        "gl_debet_sen": gl_debet_sen,
        "gl_debet": float(from_sen(gl_debet_sen)) if gl_debet_sen is not None else None,
        "gl_kredit_sen": gl_kredit_sen,
        "gl_kredit": float(from_sen(gl_kredit_sen)) if gl_kredit_sen is not None else None,
    }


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

        sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, period[:4], account["coa_kode"])
        book_opening = sa_dr - sa_cr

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

