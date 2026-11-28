from core.time_helper import get_current_time_str, get_current_date_str
# core/audit_service.py — Centralized Audit Log Service (DBV-50)
# ══════════════════════════════════════════════════════════════════════════════
# Provides write_audit() for recording before/after state of master data
# changes into the audit_log table. Audit writes are fail-closed: a failure
# propagates to the transaction owner so the business mutation is rolled back.
# ══════════════════════════════════════════════════════════════════════════════

import json
import logging
import hashlib
from datetime import datetime, timezone
from core.settings import get_current_branch_id_raw

_log = logging.getLogger(__name__)
_VALID_ACTIONS = frozenset({"INSERT", "UPDATE", "DELETE"})
_PRINTABLE_HEADERS = {
    "journal_header": "kode",
    "upah_header": "kode",
    "gaji_header": "kode",
    "gaji_mingguan_header": "kode",
    "kasbon": "kode",
    "petty_cash": "index_id",
    "purchase_invoices": "kode",
    "sales_invoices": "kode",
    "purchase_orders": "kode",
    "sales_orders": "kode",
    "payment_out_header": "kode",
    "payment_in_header": "kode",
    "rab_version": "kode",
    "inv_movements": "kode",
    "bank_reconciliation_header": "kode",
}
_OUTPUT_FORMATS = frozenset({"PDF", "HTML"})


def write_audit(c, table: str, record_id, action: str,
                old_value: dict = None, new_value: dict = None,
                user: str = 'system') -> None:
    """
    Write a single audit log entry.

    Args:
        c:          DB cursor/connection from db_adapter.
        table:      Target table name (e.g. 'coa', 'employees').
        record_id:  Primary key of the affected record.
        action:     One of 'INSERT', 'UPDATE', 'DELETE'.
        old_value:  Dict of previous state (None for INSERTs).
        new_value:  Dict of new state (None for DELETEs).
        user:       Username performing the action.
    """
    canonical_action = str(action).strip().upper()
    if canonical_action not in _VALID_ACTIONS:
        raise ValueError(
            "Audit action tidak valid: "
            f"{action!r}. Gunakan INSERT, UPDATE, atau DELETE."
        )

    old_json = _safe_json(old_value)
    new_json = _safe_json(new_value)
    now = get_current_time_str()
    branch_id = get_current_branch_id_raw(c)

    c.execute(
        """INSERT INTO audit_log
           (table_name, record_id, action, old_value, new_value, user, timestamp, branch_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (table, str(record_id), canonical_action, old_json, new_json, user, now, branch_id)
    )


def _safe_json(value) -> str:
    """Serialize a dict to JSON, falling back to str() on failure."""
    if value is None:
        return None
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError) as e:
        _log.warning("audit_service._safe_json fallback to str(): %s", e)
        return str(value)


def record_document_print(
    c,
    *,
    source_table: str,
    document_type: str,
    document_kode: str,
    branch_id: int,
    printed_by: str,
    rendered_content: bytes,
    renderer_version: str,
    output_format: str = "PDF",
    metadata: dict | None = None,
) -> dict:
    """Record one successful render and update its header projection atomically."""
    canonical_format = _validate_print_request(
        source_table=source_table,
        document_type=document_type,
        document_kode=document_kode,
        branch_id=branch_id,
        printed_by=printed_by,
        output_format=output_format,
    )
    if not renderer_version:
        raise ValueError("renderer_version is required")
    if not isinstance(rendered_content, bytes) or not rendered_content:
        raise ValueError("rendered_content must contain a successful render")
    copy_no = _lock_and_next_copy_number(
        c,
        source_table=source_table,
        document_type=document_type,
        document_kode=document_kode,
        branch_id=branch_id,
    )
    return _insert_document_print(
        c,
        source_table=source_table,
        document_type=document_type,
        document_kode=document_kode,
        branch_id=branch_id,
        printed_by=printed_by,
        rendered_content=rendered_content,
        renderer_version=renderer_version,
        canonical_format=canonical_format,
        copy_no=copy_no,
        metadata=metadata,
    )


def render_and_record_document(
    c,
    *,
    source_table: str,
    document_type: str,
    document_kode: str,
    branch_id: int,
    printed_by: str,
    render_callback,
    output_format: str = "PDF",
    metadata: dict | None = None,
):
    """Lock a copy number, render it, then persist audit only after success."""
    canonical_format = _validate_print_request(
        source_table=source_table,
        document_type=document_type,
        document_kode=document_kode,
        branch_id=branch_id,
        printed_by=printed_by,
        output_format=output_format,
    )
    if not callable(render_callback):
        raise ValueError("render_callback must be callable")
    copy_no = _lock_and_next_copy_number(
        c,
        source_table=source_table,
        document_type=document_type,
        document_kode=document_kode,
        branch_id=branch_id,
    )
    rendered = render_callback(copy_no)
    rendered_content = getattr(rendered, "content", None)
    renderer_version = getattr(rendered, "renderer_version", None)
    if not isinstance(rendered_content, bytes) or not rendered_content:
        raise ValueError("render_callback did not return successful rendered bytes")
    if not renderer_version:
        raise ValueError("render_callback did not return a renderer version")
    audit = _insert_document_print(
        c,
        source_table=source_table,
        document_type=document_type,
        document_kode=document_kode,
        branch_id=branch_id,
        printed_by=printed_by,
        rendered_content=rendered_content,
        renderer_version=renderer_version,
        canonical_format=canonical_format,
        copy_no=copy_no,
        metadata=metadata,
    )
    return rendered, audit


def _validate_print_request(
    *,
    source_table: str,
    document_type: str,
    document_kode: str,
    branch_id: int,
    printed_by: str,
    output_format: str,
) -> str:
    if source_table not in _PRINTABLE_HEADERS:
        raise ValueError(f"Unsupported printable source table: {source_table}")
    if not document_type or not document_kode:
        raise ValueError("document_type and document_kode are required")
    if not isinstance(printed_by, str) or not printed_by.strip():
        raise ValueError("printed_by is required")
    if isinstance(branch_id, bool) or not isinstance(branch_id, int):
        raise ValueError("branch_id must be an integer")
    canonical_format = output_format.strip().upper()
    if canonical_format not in _OUTPUT_FORMATS:
        raise ValueError("output_format must be PDF or HTML")
    return canonical_format


def _lock_and_next_copy_number(
    c,
    *,
    source_table: str,
    document_type: str,
    document_kode: str,
    branch_id: int,
) -> int:

    primary_key = _PRINTABLE_HEADERS[source_table]
    c.lock_transaction_key(
        f"document-print:{branch_id}:{document_type}:{document_kode}"
    )
    source = c.execute(
        f"SELECT {primary_key} FROM {source_table} "
        f"WHERE {primary_key}=? AND branch_id=?",
        (document_kode, branch_id),
    ).fetchone()
    if not source:
        raise LookupError(
            f"Document {document_kode} does not exist in {source_table} for branch {branch_id}"
        )
    return int(
        c.execute(
            "SELECT COALESCE(MAX(copy_no),0)+1 FROM document_print_log "
            "WHERE branch_id=? AND document_type=? AND document_kode=?",
            (branch_id, document_type, document_kode),
        ).scalar()
    )


def _insert_document_print(
    c,
    *,
    source_table: str,
    document_type: str,
    document_kode: str,
    branch_id: int,
    printed_by: str,
    rendered_content: bytes,
    renderer_version: str,
    canonical_format: str,
    copy_no: int,
    metadata: dict | None,
) -> dict:
    primary_key = _PRINTABLE_HEADERS[source_table]
    printed_at = get_current_time_str()
    content_sha256 = hashlib.sha256(rendered_content).hexdigest()
    print_kind = "ORIGINAL" if copy_no == 1 else "REPRINT"
    metadata_json = json.dumps(
        metadata or {}, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    c.execute(
        "INSERT INTO document_print_log("
        "document_type,document_kode,source_table,copy_no,print_kind,output_format,"
        "content_sha256,renderer_version,printed_at,printed_by,metadata_json,branch_id"
        ") VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            document_type,
            document_kode,
            source_table,
            copy_no,
            print_kind,
            canonical_format,
            content_sha256,
            renderer_version,
            printed_at,
            printed_by,
            metadata_json,
            branch_id,
        ),
    )
    c.execute(
        f"UPDATE {source_table} SET print_count=?,last_printed_at=? "
        f"WHERE {primary_key}=? AND branch_id=?",
        (copy_no, printed_at, document_kode, branch_id),
    )
    if c.rowcount != 1:
        raise RuntimeError("Print projection update did not affect exactly one document")
    return {
        "document_type": document_type,
        "document_kode": document_kode,
        "source_table": source_table,
        "copy_no": copy_no,
        "print_kind": print_kind,
        "output_format": canonical_format,
        "content_sha256": content_sha256,
        "renderer_version": renderer_version,
        "printed_at": printed_at,
        "printed_by": printed_by,
        "branch_id": branch_id,
    }
