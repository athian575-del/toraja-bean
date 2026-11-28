from core.time_helper import get_current_time_str, get_current_date_str
# routes/transactions_api.py — Jurnal: baca + void. Write via journal_api.py.
from datetime import datetime, timezone
import re
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Header, Response, Depends
from core.auth import get_current_user
from decimal import Decimal
from core.audit_service import render_and_record_document
from core.money import from_sen
from core.db_adapter import db, rows, row
from core.utils import check_period_lock
from core.journal_service import (
    JournalPayload,
    JournalLine,
    write_journal,
    void_journal,
    get_manual_journal_blocked_coa_rules,
)
from core.models import TrxBody
from core.numbering import get_next_preview, generate_kode, AUTO_PLACEHOLDER
from core.idempotency import ensure_idempotency
from core.pdf_generator import render_business_document
from core.settings import get_current_branch_id
from validation_engine.rules import resolve_subledger_coa_rules

router = APIRouter()

# Modul GL yang didukung auto-numbering
_GL_MODULS = {'JU', 'KM', 'KK', 'PB', 'PJ'}
_CASH_DOCUMENT_PROFILES = {
    "KM": {
        "document_type": "CASH_BANK_RECEIPT",
        "title": "Bukti Kas/Bank Masuk",
        "subtitle": "Penerimaan Kas/Bank",
        "total_label": "Total Penerimaan",
        "signature_roles": ("Diterima oleh", "Dibuat oleh", "Disetujui oleh"),
    },
    "KK": {
        "document_type": "CASH_BANK_DISBURSEMENT",
        "title": "Bukti Kas/Bank Keluar",
        "subtitle": "Pengeluaran Kas/Bank",
        "total_label": "Total Pengeluaran",
        "signature_roles": ("Dibayarkan oleh", "Diterima oleh", "Disetujui oleh"),
    },
}


def _cash_bank_document_context(
    c,
    kode: str,
    branch_id: int,
    module: str,
    generated_by: str = "",
) -> dict:
    profile = _CASH_DOCUMENT_PROFILES.get(module)
    if not profile:
        raise ValueError("Cash document module must be KM or KK")
    header = c.execute(
        "SELECT jh.*,b.nama AS branch_nama,b.alamat AS branch_alamat,"
        "b.kota AS branch_kota,b.telp AS branch_telp,b.hp AS branch_hp "
        "FROM journal_header jh JOIN branches b ON b.branch_id=jh.branch_id "
        "WHERE jh.kode=? AND jh.branch_id=? AND jh.modul=?",
        (kode, branch_id, module),
    ).fetchone()
    if not header:
        raise HTTPException(404, f"{profile['title']} tidak ditemukan pada cabang aktif")
    detail = c.execute(
        "SELECT jl.id,jl.coa_kode,coa.nama AS coa_nama,jl.keterangan,"
        "jl.debit,jl.kredit "
        "FROM journal_lines jl JOIN coa ON coa.kode=jl.coa_kode "
        "WHERE jl.header_kode=? AND jl.branch_id=? ORDER BY jl.id",
        (kode, branch_id),
    ).fetchall()
    if not detail:
        raise HTTPException(409, f"{profile['title']} tidak memiliki baris yang dapat dicetak")
    total_debit = sum(int(line["debit"]) for line in detail)
    total_kredit = sum(int(line["kredit"]) for line in detail)
    invalid_line = any(
        int(line["debit"]) < 0
        or int(line["kredit"]) < 0
        or (int(line["debit"]) > 0 and int(line["kredit"]) > 0)
        for line in detail
    )
    if invalid_line or total_debit <= 0 or total_debit != total_kredit:
        raise HTTPException(409, f"{profile['title']} tidak seimbang atau memiliki baris tidak valid")
    status = "VOID" if int(header["is_void"]) else (
        "POSTED" if int(header["is_active"]) else "DRAFT"
    )
    return {
        "branch": {
            "name": header["branch_nama"],
            "address": "\n".join(
                value for value in (header["branch_alamat"], header["branch_kota"]) if value
            ),
            "contact": " / ".join(
                value for value in (header["branch_telp"], header["branch_hp"]) if value
            ),
        },
        "document": {
            "type": profile["document_type"],
            "title": profile["title"],
            "subtitle": profile["subtitle"],
            "number": header["kode"],
            "date": header["tanggal"],
            "status": status,
            "metadata": [{"label": "Modul", "value": header["modul"]}],
        },
        "columns": [
            {"key": "coa_kode", "label": "COA", "width": "22mm"},
            {"key": "coa_nama", "label": "Nama Akun"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "debit", "label": "Debit", "kind": "money", "align": "right"},
            {"key": "kredit", "label": "Kredit", "kind": "money", "align": "right"},
        ],
        "rows": [dict(line) for line in detail],
        "totals": [
            {"label": profile["total_label"], "value": total_debit, "kind": "money"},
            {"label": "Total Lawan", "value": total_kredit, "kind": "money"},
        ],
        "total_sen": total_debit,
        "notes": header["keterangan"],
        "signatures": [
            {
                "role": profile["signature_roles"][0],
                "name": (header["created_by"] or "") if module == "KK" else "",
            },
            {
                "role": profile["signature_roles"][1],
                "name": (header["created_by"] or "") if module == "KM" else "",
            },
            {"role": profile["signature_roles"][2], "name": header["approved_by"] or ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }


def _cash_document_response(rendered, kode: str, disposition: str, audit: dict | None = None):
    safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "cash-receipt"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_kode}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

@router.get("/api/transactions/next-number")
def get_next_number(modul: str, tanggal: Optional[str] = None):
    """
    Preview nomor dokumen berikutnya untuk modul tertentu.
    TIDAK melakukan increment — aman dipanggil dari form load.
    """
    if modul not in _GL_MODULS:
        raise HTTPException(400, f"Modul '{modul}' tidak dikenal. Gunakan: {', '.join(sorted(_GL_MODULS))}")
    with db() as c:
        preview = get_next_preview(c, modul, transaction_date=tanggal)
    if not preview:
        raise HTTPException(500, f"Numbering rule untuk modul '{modul}' belum dikonfigurasi.")
    return {"modul": modul, "next_number": preview}


@router.get("/api/transactions/subledger-coa-rules")
def get_subledger_coa_rules():
    """
    Metadata aturan subledger vendor (data-blind dari settings + traversal parent_id)
    serta daftar akun kontrol subledger yang diblokir pada entri manual KK/KM/JU.
    """
    with db() as c:
        base_rules = resolve_subledger_coa_rules(c)
        return {
            **base_rules,
            "blocked_manual_coas": get_manual_journal_blocked_coa_rules(c),
        }


@router.get("/api/transactions")
def get_transactions(
    modul: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
):
    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    with db() as c:
        branch_id = get_current_branch_id(c)
        q, p = "SELECT * FROM journal_header WHERE is_void=0 AND (void_at IS NULL OR void_at='') AND reversal_of_kode IS NULL AND branch_id=?", [branch_id]
        if modul:
            q += " AND modul=?"; p.append(modul)
        if from_date:
            q += " AND tanggal>=?"; p.append(from_date)
        if to_date:
            q += " AND tanggal<=?"; p.append(to_date)
        q += " ORDER BY tanggal DESC, created_at DESC, kode DESC LIMIT ? OFFSET ?"
        p += [limit, offset]
        hs = rows(c.execute(q, p).fetchall())
        if not hs:
            return []

        header_kodes = [h['kode'] for h in hs]
        placeholders = ",".join("?" for _ in header_kodes)
        all_lines = rows(c.execute(
            f"SELECT jl.*, coa.nama AS coa_nama, v.nama AS vendor_nama FROM journal_lines jl "
            f"JOIN coa ON coa.kode=jl.coa_kode "
            f"LEFT JOIN vendors v ON v.kode = jl.vendor_kode "
            f"WHERE jl.header_kode IN ({placeholders}) AND jl.branch_id=? "
            f"ORDER BY jl.header_kode, jl.id",
            [*header_kodes, branch_id],
        ).fetchall())

        lines_by_header = {}
        for line in all_lines:
            line['debit'] = from_sen(line['debit'])
            line['kredit'] = from_sen(line['kredit'])
            lines_by_header.setdefault(line['header_kode'], []).append(line)

        for header in hs:
            lines = lines_by_header.get(header['kode'], [])
            header['lines'] = lines
            header['total_debit'] = sum((line['debit'] for line in lines), from_sen(0))
            header['total_kredit'] = sum((line['kredit'] for line in lines), from_sen(0))
        return hs

@router.get("/api/transactions/{kode}")
def get_transaction(kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        h = row(c.execute(
            "SELECT * FROM journal_header WHERE kode=? AND branch_id=?",
            (kode, branch_id),
        ).fetchone())
        if not h:
            raise HTTPException(404, "Tidak ditemukan")
        lines = rows(c.execute(
            "SELECT jl.*, coa.nama AS coa_nama, v.nama AS vendor_nama FROM journal_lines jl "
            "JOIN coa ON coa.kode=jl.coa_kode "
            "LEFT JOIN vendors v ON v.kode = jl.vendor_kode "
            "WHERE jl.header_kode=? AND jl.branch_id=?",
            (kode, branch_id)
        ).fetchall())
        for l in lines:
            l['debit']  = from_sen(l['debit'])
            l['kredit'] = from_sen(l['kredit'])
        h['lines'] = lines
        return h


@router.get("/api/transactions/{kode}/cash-receipt-preview")
def preview_cash_bank_receipt(
    kode: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _cash_bank_document_context(c, kode, branch_id, "KM")
        rendered = render_business_document(
            context,
            output_format=output_format,
            preview=True,
            copy_no=0,
        )
    return _cash_document_response(rendered, kode, "inline")


@router.post("/api/transactions/{kode}/cash-receipt-print")
def print_cash_bank_receipt(
    kode: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
    user: dict = Depends(get_current_user),
):
    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE] Zero-Trust L3:
    # Identitas pencetak WAJIB dan HANYA bersumber dari token login (get_current_user).
    # Fallback x_user_id dihapus — header HTTP bisa dipalsukan (spoofable).
    printed_by = user.get("username") if isinstance(user, dict) else None
    if not printed_by:
        from fastapi import HTTPException as _HTTPException
        raise _HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _cash_bank_document_context(c, kode, branch_id, "KM", printed_by)
        rendered, audit = render_and_record_document(
            c,
            source_table="journal_header",
            document_type="CASH_BANK_RECEIPT",
            document_kode=kode,
            branch_id=branch_id,
            printed_by=printed_by,
            output_format=output_format,
            metadata={"journal_status": context["document"]["status"], "module": "KM"},
            render_callback=lambda copy_no: render_business_document(
                context,
                output_format=output_format,
                preview=False,
                copy_no=copy_no,
            ),
        )
    return _cash_document_response(rendered, kode, "attachment", audit)


@router.get("/api/transactions/{kode}/cash-disbursement-preview")
def preview_cash_bank_disbursement(
    kode: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _cash_bank_document_context(c, kode, branch_id, "KK")
        rendered = render_business_document(
            context,
            output_format=output_format,
            preview=True,
            copy_no=0,
        )
    return _cash_document_response(rendered, kode, "inline")


@router.post("/api/transactions/{kode}/cash-disbursement-print")
def print_cash_bank_disbursement(
    kode: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
    user: dict = Depends(get_current_user),
):
    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE] Zero-Trust L3:
    # Identitas pencetak WAJIB dan HANYA bersumber dari token login (get_current_user).
    # Fallback x_user_id dihapus — header HTTP bisa dipalsukan (spoofable).
    printed_by = user.get("username") if isinstance(user, dict) else None
    if not printed_by:
        from fastapi import HTTPException as _HTTPException
        raise _HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _cash_bank_document_context(c, kode, branch_id, "KK", printed_by)
        rendered, audit = render_and_record_document(
            c,
            source_table="journal_header",
            document_type="CASH_BANK_DISBURSEMENT",
            document_kode=kode,
            branch_id=branch_id,
            printed_by=printed_by,
            output_format=output_format,
            metadata={"journal_status": context["document"]["status"], "module": "KK"},
            render_callback=lambda copy_no: render_business_document(
                context,
                output_format=output_format,
                preview=False,
                copy_no=copy_no,
            ),
        )
    return _cash_document_response(rendered, kode, "attachment", audit)

def _assert_module_write_permission(c, user: dict, module_key: str, flag: str, action_label: str) -> None:
    """Guard isolasi domain fail-closed untuk mencegah eskalasi izin antar modul pada transactions_router."""
    reg_row = c.execute(
        "SELECT is_active FROM module_registry WHERE module_key = ?",
        (module_key,),
    ).fetchone()
    if not reg_row:
        raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
    if int(reg_row["is_active"] or 0) == 0:
        raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")

    from core.permissions import is_reserved_role, get_effective_matrix
    role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
    if is_reserved_role(role):
        return
    matrix = get_effective_matrix(c, user)
    if matrix == "*":
        return
    module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
    if not module_perms or not module_perms.get(flag):
        raise HTTPException(
            status_code=403,
            detail=f"Akses Ditolak: Tindakan {action_label} untuk modul ini memerlukan izin '{module_key}'.",
        )


@router.post("/api/transactions")
def post_transaction(b: TrxBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system")
    with db() as c:
        if (b.modul or '').strip().upper() != 'JU':
            _assert_module_write_permission(c, user, "journal_entry", "can_create", "CREATE")

        def _do_action():
            check_period_lock(c, b.tanggal)
            # Resolve nomor dokumen: jika kosong, generate dari backend
            if not b.no_dokumen or not b.no_dokumen.strip():
                if b.modul not in _GL_MODULS:
                    raise HTTPException(400, f"Auto-numbering tidak tersedia untuk modul '{b.modul}'.")
                no_dokumen = generate_kode(c, b.modul, transaction_date=b.tanggal)
            else:
                no_dokumen = b.no_dokumen.strip()

            payload = JournalPayload(created_by=actor, tanggal=b.tanggal,
                no_dokumen=no_dokumen,
                modul=b.modul,
                keterangan=b.keterangan or '',
                cost_center=(b.cost_center or '').strip() or None,
                vendor_kode=(b.vendor_kode or '').strip() or None,
                customer_kode=(b.customer_kode or '').strip() or None,
                source_type='transactions_api',
                source_kode=no_dokumen,
                no_ref_eksternal=(b.no_ref_eksternal or '').strip(),
                lines=[
                    JournalLine(
                        coa_kode=l.coa_kode,
                        debit=l.debit,
                        kredit=l.kredit,
                        keterangan=l.keterangan or '',
                        cost_center=(l.cost_center or '').strip() or None,
                        customer_kode=(l.customer_kode or '').strip() or None,
                        vendor_kode=(l.vendor_kode or '').strip() or None,
                        employee_kode=(l.employee_kode or '').strip() or None,
                        worker_kode=(l.worker_kode or '').strip() or None
                    )
                    for l in b.lines
                ]
            )
            hid = write_journal(c, payload)
            return {"ok": True, "id": hid, "no_dokumen": no_dokumen}
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.delete("/api/transactions/{id}")
def del_transaction(id: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") or user.get("user_id") or "system"
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"journal:{id}")
        h = row(c.execute(
            "SELECT kode, modul, is_void, tanggal, source_type, source_kode FROM journal_header WHERE kode=? AND branch_id=?",
            (id, branch_id),
        ).fetchone())
        if not h:
            raise HTTPException(404, "Tidak ditemukan")
        if h.get('modul') not in ('JU', 'GENERAL') and h.get('source_type') != 'journal_api':
            _assert_module_write_permission(c, user, "journal_entry", "can_delete", "DELETE")
        check_period_lock(c, h['tanggal'])
        if h['is_void']:
            raise HTTPException(400, "Jurnal sudah di-void sebelumnya")
        
        # GUARD: Operational integrity protection.
        # Only manual journals (JU) or direct journal entries can be voided from the General Journal table.
        # All operational modules must be reversed from their respective originating modules.
        is_manual = h.get('modul') in ('JU', 'GENERAL', 'KM', 'KK', 'test') or h.get('source_type') in ('journal_api', 'transactions_api', 'test_source')
        if not is_manual:
            raise HTTPException(
                400,
                f"Transaksi berasal dari modul '{h.get('modul', 'Otomatis')}'. "
                f"Pembatalan tidak dapat dilakukan dari Jurnal Umum. Silakan batalkan langsung dari modul asalnya."
            )

        void_journal(c, h['kode'], reason='Hapus manual', void_by=actor)
    return {"ok": True}

@router.get("/api/transactions/{id}/precheck")
def precheck_transaction(id: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        h = row(c.execute(
            "SELECT kode, modul, source_type, is_void, void_at, reversal_of_kode FROM journal_header WHERE kode=? AND branch_id=?",
            (id, branch_id),
        ).fetchone())
        if not h:
            raise HTTPException(404, "Tidak ditemukan")
        if h['is_void'] or (h['void_at'] and h['void_at'] != ''):
            return {"can_delete": False, "reason": "Jurnal sudah di-void.", "impact": {"lines": 0}}
        if h['reversal_of_kode'] or h['kode'].startswith('REV-'):
            return {"can_delete": False, "reason": "Dokumen pembalik tidak dapat dibatalkan.", "impact": {"lines": 0}}
        
        # GUARD: Precheck operational module origin
        is_manual = h.get('modul') in ('JU', 'GENERAL', 'KM', 'KK', 'test') or h.get('source_type') in ('journal_api', 'transactions_api', 'test_source')
        if not is_manual:
            return {
                "can_delete": False,
                "reason": f"Transaksi berasal dari modul '{h.get('modul', 'Otomatis')}'. Pembatalan wajib dilakukan langsung dari modul asalnya untuk menjaga integritas data operasional.",
                "impact": {"lines": 0}
            }

        n_lines = c.execute(
            "SELECT COUNT(*) FROM journal_lines WHERE header_kode=? AND branch_id=?",
            (h['kode'], branch_id),
        ).scalar() or 0
        return {"can_delete": True, "impact": {"lines": n_lines, "void": 1}}
