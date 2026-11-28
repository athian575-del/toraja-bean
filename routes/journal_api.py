from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# routes/journal_api.py — HTTP gateway untuk input jurnal manual
# POST /api/journal adalah satu-satunya HTTP endpoint yang menulis jurnal.
# Endpoint ini memanggil write_journal() dari core.journal_service —
# validasi dan atomicity dijamin oleh service, bukan oleh endpoint ini.

from datetime import datetime, timezone
import re
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query, Response, Depends

from core.auth import get_current_user
from core.audit_service import render_and_record_document
from core.db_adapter import db
from core.journal_service import JournalPayload, JournalLine, write_journal
from core.models import TrxBody
from core.idempotency import ensure_idempotency
from core.pdf_generator import render_business_document
from core.settings import get_current_branch_id
# BUG-011 fix: check_period_lock dihapus dari import — sudah tidak digunakan di router ini.
# Pengecekan dilakukan di core/journal_service._validate() secara internal.

router = APIRouter()


def _journal_voucher_context(c, kode: str, branch_id: int, generated_by: str = "") -> dict:
    header = c.execute(
        "SELECT jh.*,b.nama AS branch_nama,b.alamat AS branch_alamat,"
        "b.kota AS branch_kota,b.telp AS branch_telp,b.hp AS branch_hp "
        "FROM journal_header jh JOIN branches b ON b.branch_id=jh.branch_id "
        "WHERE jh.kode=? AND jh.branch_id=?",
        (kode, branch_id),
    ).fetchone()
    if not header:
        raise HTTPException(404, "Jurnal tidak ditemukan pada cabang aktif")
    lines = c.execute(
        "SELECT jl.id,jl.coa_kode,coa.nama AS coa_nama,jl.keterangan,"
        "jl.debit,jl.kredit "
        "FROM journal_lines jl JOIN coa ON coa.kode=jl.coa_kode "
        "WHERE jl.header_kode=? AND jl.branch_id=? ORDER BY jl.id",
        (kode, branch_id),
    ).fetchall()
    if not lines:
        raise HTTPException(409, "Jurnal tidak memiliki baris yang dapat dicetak")
    total_debit = sum(int(line["debit"]) for line in lines)
    total_kredit = sum(int(line["kredit"]) for line in lines)
    invalid_line = any(
        int(line["debit"]) < 0
        or int(line["kredit"]) < 0
        or (int(line["debit"]) > 0 and int(line["kredit"]) > 0)
        for line in lines
    )
    if invalid_line or total_debit <= 0 or total_debit != total_kredit:
        raise HTTPException(409, "Jurnal tidak seimbang atau memiliki nominal baris tidak valid")

    status = "VOID" if int(header["is_void"]) else (
        "POSTED" if int(header["is_active"]) else "DRAFT"
    )
    address_parts = [header["branch_alamat"], header["branch_kota"]]
    contact_parts = [header["branch_telp"], header["branch_hp"]]
    metadata = [
        {"label": "Modul", "value": header["modul"]},
        {"label": "Referensi", "value": header["no_ref_eksternal"]},
    ]
    return {
        "branch": {
            "name": header["branch_nama"],
            "address": "\n".join(value for value in address_parts if value),
            "contact": " / ".join(value for value in contact_parts if value),
        },
        "document": {
            "type": "JOURNAL_VOUCHER",
            "title": "Bukti Memorial",
            "subtitle": "Jurnal Umum",
            "number": header["kode"],
            "date": header["tanggal"],
            "status": status,
            "metadata": [item for item in metadata if item["value"]],
        },
        "columns": [
            {"key": "coa_kode", "label": "COA", "width": "22mm"},
            {"key": "coa_nama", "label": "Nama Akun"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "debit", "label": "Debit", "kind": "money", "align": "right"},
            {"key": "kredit", "label": "Kredit", "kind": "money", "align": "right"},
        ],
        "rows": [dict(line) for line in lines],
        "totals": [
            {"label": "Total Debit", "value": total_debit, "kind": "money"},
            {"label": "Total Kredit", "value": total_kredit, "kind": "money"},
        ],
        "total_sen": total_debit,
        "notes": header["keterangan"],
        "signatures": [
            {"role": "Dibuat oleh", "name": header["created_by"] or ""},
            {"role": "Disetujui oleh", "name": header["approved_by"] or ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }


def _document_response(rendered, kode: str, disposition: str, audit: dict | None = None):
    safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "journal-voucher"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_kode}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)


@router.post("/api/journal")
def post_journal(b: TrxBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    """HTTP entry point untuk jurnal umum (JU) manual."""
    actor = user.get("username", "system")
    with db() as c:
        def _do_post():
            # BUG-011 fix: check_period_lock dihapus dari sini.
            # Sudah dilakukan di journal_service._validate() — tidak perlu 2x round-trip ke DB.
            from core.numbering import generate_kode
            no_dok = b.no_dokumen
            if not no_dok or no_dok.startswith('JRN-'):
                 no_dok = generate_kode(c, 'journal', transaction_date=b.tanggal)

            payload = JournalPayload(created_by=actor, tanggal=b.tanggal,
                no_dokumen=no_dok,
                modul=b.modul,
                keterangan=b.keterangan or '',
                cost_center=b.cost_center or None,      # BUG-001b fix: None bukan ''
                vendor_kode=b.vendor_kode or None,      # BUG-001b fix: None bukan ''
                customer_kode=b.customer_kode or None,  # BUG-001b fix: None bukan ''
                source_type='journal_api',
                source_kode=no_dok,                     # BUG-009 fix: set langsung — hindari UPDATE setelah INSERT
                no_ref_eksternal=b.no_ref_eksternal or '',
                lines=[
                    JournalLine(
                        coa_kode=l.coa_kode,
                        debit=l.debit,
                        kredit=l.kredit,
                        keterangan=l.keterangan or '',
                        cost_center=l.cost_center or '',
                        customer_kode=l.customer_kode or '',
                        vendor_kode=l.vendor_kode or '',
                        employee_kode=l.employee_kode or '',
                        worker_kode=l.worker_kode or '',
                    )
                    for l in b.lines
                ]
            )
            hid = write_journal(c, payload)
            return {"ok": True, "id": hid, "no_dokumen": no_dok}

        return ensure_idempotency(c, idempotency_key, _do_post)


@router.get("/api/journal/{kode}/print-preview")
def preview_journal_voucher(
    kode: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
):
    """Render a preview without mutating the print audit or header counter."""
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _journal_voucher_context(c, kode, branch_id)
        rendered = render_business_document(
            context,
            output_format=output_format,
            preview=True,
            copy_no=0,
        )
    return _document_response(rendered, kode, "inline")


@router.post("/api/journal/{kode}/print")
def print_journal_voucher(
    kode: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
    user: dict = Depends(get_current_user),
):
    """Render and atomically audit an original or reprint copy."""
    printed_by = user["username"]
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _journal_voucher_context(c, kode, branch_id, printed_by)
        rendered, audit = render_and_record_document(
            c,
            source_table="journal_header",
            document_type="JOURNAL_VOUCHER",
            document_kode=kode,
            branch_id=branch_id,
            printed_by=printed_by,
            output_format=output_format,
            metadata={"journal_status": context["document"]["status"]},
            render_callback=lambda copy_no: render_business_document(
                context,
                output_format=output_format,
                preview=False,
                copy_no=copy_no,
            ),
        )
    return _document_response(rendered, kode, "attachment", audit)
