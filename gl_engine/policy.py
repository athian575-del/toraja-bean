"""Canonical, portable query predicates for report transaction sources."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any


_ALIAS_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass(frozen=True)
class SourcePolicy:
    source: str
    lifecycle: tuple[tuple[str, str, Any], ...]
    date_column: str | None
    # F-13 (TASK-02): raw SQL tambahan; "{p}" diganti prefix alias ("jh." / "").
    extra_sql: str = ""


@dataclass(frozen=True)
class ReportFilter:
    sql: str
    params: tuple[Any, ...]


REPORT_POLICIES: dict[str, SourcePolicy] = {
    "journal_header": SourcePolicy(
        "journal_header",
        (("is_active", "=", 1),),
        "tanggal",
        # PSAK-01 (W1-04): Historical Cut-Off (as-of-date reversal).
        # Predikat cut-off disusun dinamis di build_report_filter agar transaksi
        # yang di-void pada periode berikutnya tetap tampil di periode asalnya,
        # jurnal pembalik tampil di periode efektifnya, dan pembatalan dalam
        # periode yang sama saling menihilkan tanpa menggelembungkan mutasi.
    ),
    "purchase_invoices": SourcePolicy(
        "purchase_invoices", (("status", "<>", "VOID"), ("is_active", "=", 1)), "tanggal"
    ),
    "sales_invoices": SourcePolicy(
        "sales_invoices", (("status", "<>", "VOID"), ("is_active", "=", 1)), "tanggal"
    ),
    "upah_header": SourcePolicy("upah_header", (("status", "=", "Posted"),), "tanggal"),
    "gaji_header": SourcePolicy("gaji_header", (("status", "=", "Posted"),), "tanggal"),
    "gaji_mingguan_header": SourcePolicy(
        "gaji_mingguan_header", (("status", "=", "Posted"),), "tanggal"
    ),
    "petty_cash": SourcePolicy(
        "petty_cash", (("is_void", "=", 0), ("status", "<>", "VOID")), "tanggal"
    ),
    "inv_movements": SourcePolicy(
        "inv_movements", (("status", "=", "POSTED"), ("is_active", "=", 1)), "tgl_transaksi"
    ),
    "inv_stocktakes": SourcePolicy(
        "inv_stocktakes", (("status", "=", "POSTED"), ("is_active", "=", 1)), None
    ),
    "fixed_assets": SourcePolicy(
        "fixed_assets", (("status", "=", "AKTIF"), ("is_active", "=", 1)), None
    ),
    "payment_out_header": SourcePolicy(
        "payment_out_header", (("status", "=", "POSTED"),), "tanggal"
    ),
    "payment_in_header": SourcePolicy(
        "payment_in_header", (("status", "=", "POSTED"),), "tanggal"
    ),
    "kwitansi": SourcePolicy(
        "kwitansi", (("status", "=", "POSTED"), ("is_active", "=", 1)), "tanggal"
    ),
}


def _validated_date(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be an ISO8601 date string")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} must use YYYY-MM-DD") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{field_name} must use YYYY-MM-DD")
    return value


def require_minor_units(value: Any, field_name: str = "amount") -> int:
    """Reject floating-point monetary values at report boundaries."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{field_name} must be an integer in the smallest currency unit")
    return value


def _journal_cutoff_clause(
    prefix: str,
    outer: str,
    start: str,
    end: str,
    *,
    end_exclusive: bool,
) -> tuple[str, tuple[str, ...]]:
    """Build historical cut-off predicate for journal_header across period boundaries."""
    after_op = ">=" if end_exclusive else ">"
    sql = (
        "("
        f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
        f"AND COALESCE({prefix}reversal_of_kode,'') = '')"
        " OR "
        f"(({prefix}is_void = 1 OR COALESCE({prefix}void_at,'') <> '') AND EXISTS ("
        "SELECT 1 FROM journal_header jrev "
        f"WHERE jrev.reversal_of_kode = {outer}kode "
        "AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1 "
        f"AND jrev.branch_id = {outer}branch_id "
        f"AND (jrev.tanggal < ? OR jrev.tanggal {after_op} ?)"
        "))"
        " OR "
        f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
        f"AND COALESCE({prefix}reversal_of_kode,'') <> '' AND EXISTS ("
        "SELECT 1 FROM journal_header jorig "
        f"WHERE jorig.kode = {outer}reversal_of_kode "
        "AND COALESCE(jorig.is_active, 1) = 1 "
        f"AND jorig.branch_id = {outer}branch_id "
        "AND ((jorig.is_void = 0 AND COALESCE(jorig.void_at,'') = '') "
        f"OR jorig.tanggal < ? OR jorig.tanggal {after_op} ?)"
        "))"
        ")"
    )
    return sql, (start, end, start, end)


def build_report_filter(
    source: str,
    *,
    branch_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
    alias: str | None = None,
    end_exclusive: bool = False,
) -> ReportFilter:
    """Build a qmark-parameterized predicate accepted by the database adapter."""
    try:
        policy = REPORT_POLICIES[source]
    except KeyError as exc:
        raise ValueError(f"Unsupported report source: {source}") from exc

    if (
        isinstance(branch_id, bool)
        or not isinstance(branch_id, int)
        or branch_id < 0
        or (branch_id != 0 and not 10_000 <= branch_id <= 99_999)
    ):
        raise ValueError("branch_id must be 0 or an operational id between 10000 and 99999")
    if alias is not None and not _ALIAS_RE.fullmatch(alias):
        raise ValueError("alias must be a plain SQL identifier")
    prefix = f"{alias}." if alias else ""

    if policy.date_column:
        if start_date is None or end_date is None:
            raise ValueError(f"{source} requires start_date and end_date")
        start = _validated_date(start_date, "start_date")
        end = _validated_date(end_date, "end_date")
        if start > end:
            raise ValueError("start_date must not be after end_date")
    elif start_date is not None or end_date is not None or end_exclusive:
        raise ValueError(f"{source} does not define a transaction date policy")

    clauses: list[str] = []
    params: list[Any] = []
    for column, operator, value in policy.lifecycle:
        clauses.append(f"{prefix}{column} {operator} ?")
        params.append(value)
    if source == "journal_header":
        outer = f"{alias}." if alias else f"{source}."
        cutoff_sql, cutoff_params = _journal_cutoff_clause(
            prefix, outer, start, end, end_exclusive=end_exclusive
        )
        clauses.append(cutoff_sql)
        params.extend(cutoff_params)
    elif policy.extra_sql:
        clauses.append(policy.extra_sql.replace("{p}", prefix))
    clauses.append(f"{prefix}branch_id = ?")
    params.append(branch_id)

    if policy.date_column:
        end_op = "<" if end_exclusive else "<="
        clauses.extend(
            (
                f"{prefix}{policy.date_column} >= ?",
                f"{prefix}{policy.date_column} {end_op} ?",
            )
        )
        params.extend((start, end))

    return ReportFilter(sql=" AND ".join(clauses), params=tuple(params))
