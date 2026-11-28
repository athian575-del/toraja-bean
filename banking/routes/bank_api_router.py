from core.time_helper import get_current_time_str, get_current_date_str
import logging
import re
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Header, Query, Response
from fastapi.responses import StreamingResponse
from typing import Optional, List
import csv, io
from datetime import datetime, timezone
from core.auth import get_current_user

from core import db, rows
from core.money import from_sen
from core.settings import get_current_branch_id
from core.models import StrictBaseModel
from banking.models import StatementUpdateBody, SplitBody, PostBody, ManualMatchBody, BankReconciliationFinalizeBody


class QuickAdjustBody(StrictBaseModel):
    contra_coa_kode: str
    keterangan: Optional[str] = None
    cost_center: Optional[str] = None


class BatchMatchItem(StrictBaseModel):
    bank_line_kode: str
    journal_kode: str
    journal_line_id: int


class BatchMatchBody(StrictBaseModel):
    matches: List[BatchMatchItem]

from banking.repositories.statement_repo import (
    get_statements_filtered, get_statement_by_id, get_statement_lines,
    get_statements_for_export, update_statement_from_delegate_atomic, get_stats,
    get_statement_by_index_id, get_staging_cr_rows,
)
from banking.repositories.account_repo import get_import_logs
from banking.services.import_service import process_csv_import
from banking.services.statement_service import update_statement, split_statement, clear_split
from core.reconciliation_service import (
    finalize_bank_reconciliation,
    find_bank_reconciliation,
    get_bank_reconciliation,
    get_reconciliation_report,
    get_unreconciled_bank_lines,
    get_manual_match_candidates,
    execute_manual_match,
    suggest_auto_matches,
    execute_unmatch,
    get_posted_bank_lines,
    execute_quick_adjustment,
    execute_batch_match,
)
from core.audit_service import render_and_record_document
from core.exceptions import OptimisticLockConflict
from core.auth import get_current_user
from core.pdf_generator import render_business_document


_log = logging.getLogger(__name__)


router = APIRouter(prefix="/api/bank", tags=["bank"])
bank_lines_router = APIRouter(prefix="/api/bank-lines", tags=["bank"])

def money_response(value):
    return from_sen(value)

def statement_money_response(s: dict) -> dict:
    if s:
        if 'nominal' in s:
            s['nominal'] = money_response(s['nominal'])
        if 'saldo_setelah' in s:
            s['saldo_setelah'] = money_response(s['saldo_setelah'])
        if 'invoice_kode' not in s and 'link_01' in s:
            s['invoice_kode'] = s.get('link_01')
    return s


_RECONCILIATION_MONEY_FIELDS = (
    "bank_opening_balance", "bank_closing_balance", "book_opening_balance",
    "book_closing_balance", "bank_timing_in", "bank_timing_out",
    "book_timing_in", "book_timing_out", "adjusted_bank_balance",
    "adjusted_book_balance", "difference",
)


def reconciliation_money_response(data: dict | None):
    if data is None:
        return None
    payload = dict(data)
    for field in _RECONCILIATION_MONEY_FIELDS:
        payload[f"{field}_sen"] = int(payload[field])
        payload[field] = money_response(int(payload[field]))
    payload["lines"] = [
        {**line, "nominal_sen": int(line["nominal"]), "nominal": money_response(int(line["nominal"]))}
        for line in payload.get("lines", [])
    ]
    return payload


def _bank_reconciliation_context(reconciliation: dict, generated_by: str = "") -> dict:
    printable_rows = []
    classification_labels = {
        "MATCHED": "Cocok",
        "BANK_TIMING": "Mutasi Bank",
        "BOOK_TIMING": "Mutasi Buku",
    }
    for line in reconciliation["lines"]:
        amount = int(line["nominal"])
        source = line["bank_statement_index_id"] or (
            f'{line["journal_kode"]}:{line["journal_line_id"]}'
        )
        printable_rows.append({
            **line,
            "tanggal_cetak": datetime.strptime(line["tanggal"][:10], "%Y-%m-%d").strftime("%d/%m/%Y"),
            "classification": classification_labels[line["line_type"]],
            "source": source,
            "masuk": amount if line["tipe_mutasi"] == "IN" else 0,
            "keluar": amount if line["tipe_mutasi"] == "OUT" else 0,
        })
    return {
        "branch": {
            "name": reconciliation["branch_nama"],
            "address": "\n".join(value for value in (reconciliation["branch_alamat"], reconciliation["branch_kota"]) if value),
            "contact": " / ".join(value for value in (reconciliation["branch_telp"], reconciliation["branch_hp"]) if value),
        },
        "document": {
            "type": "BANK_RECONCILIATION_STATEMENT",
            "title": "Bank Reconciliation Statement",
            "subtitle": f'{reconciliation["bank_nama"]} - {reconciliation["nama_rekening"]}',
            "number": reconciliation["kode"],
            "date": reconciliation["period_end"],
            "status": "POSTED",
            "metadata": [
                {"label": "Periode", "value": reconciliation["periode"]},
                {"label": "Status Rekonsiliasi", "value": reconciliation["status"]},
                {"label": "Rekening", "value": reconciliation["no_rekening"]},
                {"label": "COA", "value": reconciliation["coa_kode"]},
            ],
        },
        "columns": [
            {"key": "tanggal_cetak", "label": "Tanggal", "width": "24mm"},
            {"key": "classification", "label": "Klasifikasi", "width": "27mm"},
            {"key": "source", "label": "Sumber", "width": "34mm"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "masuk", "label": "Masuk", "kind": "money", "align": "right", "width": "27mm"},
            {"key": "keluar", "label": "Keluar", "kind": "money", "align": "right", "width": "27mm"},
        ],
        "rows": printable_rows,
        "totals": [
            {"label": "Saldo Bank", "value": int(reconciliation["bank_closing_balance"]), "kind": "money"},
            {"label": "Saldo Bank Disesuaikan", "value": int(reconciliation["adjusted_bank_balance"]), "kind": "money"},
            {"label": "Saldo Buku", "value": int(reconciliation["book_closing_balance"]), "kind": "money"},
            {"label": "Saldo Buku Disesuaikan", "value": int(reconciliation["adjusted_book_balance"]), "kind": "money"},
            {"label": "Selisih", "value": int(reconciliation["difference"]), "kind": "money"},
        ],
        "total_sen": None,
        "notes": reconciliation["notes"],
        "signatures": [
            {"role": "Disiapkan oleh", "name": reconciliation["prepared_by"]},
            {"role": "Disetujui oleh", "name": reconciliation["approved_by"]},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }


def _reconciliation_document_response(rendered, kode: str, disposition: str, audit=None):
    safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "bank-reconciliation"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_kode}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

@router.post("/import-csv/{account_kode}")
async def import_csv(account_kode: str, file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    content_bytes = await file.read()
    if len(content_bytes) > 10 * 1024 * 1024:
        raise HTTPException(413, "Ukuran CSV maksimum 10 MB")
    content = None
    for enc in ['utf-8-sig', 'utf-8', 'latin-1', 'cp1252']:
        try:
            content = content_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue  # SUG-01: expected, try next encoding
    if content is None:
        raise HTTPException(400, "File tidak bisa dibaca — coba format CSV UTF-8")

    try:
        result = process_csv_import(account_kode, file.filename, content)
        if not result.get("ok", False) and result.get("warning", False):
            return result
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(500, str(e))

@router.get("/statements")
def get_statements(
    account_id:  Optional[int] = None,
    periode:     Optional[str] = None,
    status:      Optional[str] = None,
    flag_export: Optional[int] = None,
    limit: int = 500,
    offset: int = 0,
    user: dict = Depends(get_current_user),
):
    with db() as c:
        if limit < 1 or limit > 2000 or offset < 0:
            raise HTTPException(400, "limit harus 1..2000 dan offset tidak boleh negatif")
        data = get_statements_filtered(
            c, account_id, periode, status, flag_export, limit=limit, offset=offset
        )
    return [statement_money_response(s) for s in data]

@router.get("/statements/{stmt_index_id}")
def get_statement(stmt_index_id: str, user: dict = Depends(get_current_user)):
    with db() as c:
        s = get_statement_by_id(c, stmt_index_id)
        if not s:
            raise HTTPException(404)
        s['lines'] = get_statement_lines(c, stmt_index_id)
        s = statement_money_response(s)  # SUG-02: capture return value
        for line in s['lines']:
            if 'nominal' in line:
                line['nominal'] = money_response(line['nominal'])
    return s

@router.put("/statements/{stmt_index_id}")
def update_statement_endpoint(stmt_index_id: str, b: StatementUpdateBody,
                              user: dict = Depends(get_current_user)):
    try:
        update_statement(stmt_index_id, b)
    except OptimisticLockConflict as e:
        raise HTTPException(status_code=409, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True}

@router.post("/statements/{stmt_index_id}/split")
def split_statement_endpoint(stmt_index_id: str, b: SplitBody,
                             user: dict = Depends(get_current_user)):
    try:
        split_statement(stmt_index_id, b)
    except OptimisticLockConflict as e:
        raise HTTPException(409, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}

@router.delete("/statements/{stmt_index_id}/split")
def clear_split_endpoint(
    stmt_index_id: str, version: int, user: dict = Depends(get_current_user)
):
    try:
        clear_split(stmt_index_id, version)
    except OptimisticLockConflict as e:
        raise HTTPException(409, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}

@router.post("/statements/post")
def post_statements_endpoint(b: PostBody, user: dict = Depends(get_current_user)):
    raise HTTPException(
        410,
        "Posting jurnal dari staging bank telah dihentikan. Buat jurnal pada modul "
        "sumber lalu lakukan rekonsiliasi bank.",
    )

@router.post("/statements/recall")
def recall_statements_endpoint(b: PostBody, user: dict = Depends(get_current_user)):
    raise HTTPException(
        410,
        "Recall yang membatalkan jurnal telah dihentikan. Statement bank tidak "
        "berwenang melakukan void atas jurnal bisnis.",
    )

@router.get("/export-delegate")
def export_delegate(account_id: int, periode: Optional[str] = None,
                    user: dict = Depends(get_current_user)):
    raise HTTPException(
        410,
        "Delegasi COA dari staging bank telah dihentikan. Transaksi bisnis harus "
        "direkonsiliasikan ke jurnal modul asal.",
    )

@router.get("/statements/export-full")
def export_statements_full(
    account_id: Optional[int] = None,
    periode:    Optional[str] = None,
    status:     Optional[str] = None,
    arah:       Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """
    Export PENUH seluruh data bank statements untuk keperluan transfer/migrasi data.
    Berbeda dari /export-delegate yang hanya export STAGING+flag_export untuk offline-edit.
    Endpoint ini: semua status, semua kolom teknis, tanpa limit baris.
    Output: CSV UTF-8 BOM (Excel-compatible).
    """
    with db() as c:
        wheres = ["bs.branch_id=?"]
        params = [get_current_branch_id(c)]
        if account_id:
            wheres.append("bs.account_id=?"); params.append(account_id)
        if periode:
            wheres.append("bs.periode=?"); params.append(periode)
        if status:
            wheres.append("bs.status=?"); params.append(status)
        if arah:
            wheres.append("bs.arah=?"); params.append(arah)

        data = rows(c.execute(
            f"SELECT bs.index_id, bs.tanggal, bs.periode, bs.keterangan, bs.arah, "
            f"bs.nominal, bs.saldo_setelah, bs.status, bs.flag_export, "
            f"bs.coa_lawan, bs.cost_center, bs.nama_pihak, "
            f"bs.customer_kode, bs.vendor_kode, bs.employee_kode, bs.worker_kode, "
            f"bs.ref_module, bs.ref_kode, bs.tipe_transaksi, "
            f"bs.version, bs.created_at, "
            f"ba.kode as account_kode, ba.bank_nama, ba.nama_rekening "
            f"FROM bank_statements bs "
            f"JOIN bank_accounts ba ON bs.account_id=ba.id "
            f"WHERE {' AND '.join(wheres)} "
            f"ORDER BY bs.tanggal, bs.index_id",
            params
        ).fetchall())

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'index_id', 'account_kode', 'bank_nama', 'nama_rekening',
        'tanggal', 'periode', 'keterangan', 'tipe_transaksi',
        'arah', 'nominal', 'saldo_setelah', 'status', 'flag_export',
        'coa_lawan', 'cost_center', 'nama_pihak',
        'customer_kode', 'vendor_kode', 'employee_kode', 'worker_kode',
        'ref_module', 'ref_kode', 'version', 'created_at',
    ])
    for r in data:
        writer.writerow([
            r['index_id'], r['account_kode'], r['bank_nama'], r['nama_rekening'],
            r['tanggal'], r['periode'], r['keterangan'], r.get('tipe_transaksi') or '',
            r['arah'],
            money_response(r['nominal']),
            money_response(r['saldo_setelah']) if r.get('saldo_setelah') is not None else '',
            r['status'], r.get('flag_export') or 0,
            r.get('coa_lawan') or '', r.get('cost_center') or '', r.get('nama_pihak') or '',
            r.get('customer_kode') or '', r.get('vendor_kode') or '',
            r.get('employee_kode') or '', r.get('worker_kode') or '',
            r.get('ref_module') or '', r.get('ref_kode') or '',
            r.get('version'), r.get('created_at') or '',
        ])

    output.seek(0)
    suffix = f"_{account_id}" if account_id else "_ALL"
    suffix += f"_{periode}" if periode else ""
    filename = f"BankFull{suffix}_{datetime.now().strftime('%Y%m%d%H%M')}.csv"
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.post("/import-delegate")
async def import_delegate(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    raise HTTPException(
        410,
        "Impor COA ke staging bank telah dihentikan. Buat jurnal pada modul yang "
        "berwenang lalu lakukan rekonsiliasi bank.",
    )

@router.get("/stats")
def get_stats_endpoint(account_id: Optional[int] = None, periode: Optional[str] = None,
                       user: dict = Depends(get_current_user)):
    with db() as c:
        return get_stats(c, account_id, periode)

@router.get("/import-logs")
def get_import_logs_endpoint(
    account_id: Optional[int] = None, limit: int = 200, offset: int = 0,
    user: dict = Depends(get_current_user),
):
    if limit < 1 or limit > 1000 or offset < 0:
        raise HTTPException(400, "limit harus 1..1000 dan offset tidak boleh negatif")
    with db() as c:
        data = get_import_logs(c, account_id, limit=limit, offset=offset)
    for item in data:
        for key in ('saldo_awal_val', 'saldo_akhir_val', 'total_db', 'total_cr'):
            if key in item:
                item[key] = money_response(item[key])
    return data


@router.get("/reconciliations")
def get_bank_reconciliation_endpoint(
    account_id: int,
    periode: str,
    user: dict = Depends(get_current_user),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        try:
            result = find_bank_reconciliation(
                c, account_id=account_id, periode=periode, branch_id=branch_id
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
    return reconciliation_money_response(result)


@router.get("/reconciliations/report")
def get_bank_reconciliation_report_endpoint(
    account_id: int,
    periode: str,
    user: dict = Depends(get_current_user),
):
    """Menyajikan laporan rekonsiliasi bank komprehensif beserta pasangannya untuk tampilan preview layar."""
    with db() as c:
        branch_id = get_current_branch_id(c)
        try:
            report_data = get_reconciliation_report(
                c, account_id=account_id, periode=periode, branch_id=branch_id
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc
    return {"status": "success", "data": report_data}


@router.post("/reconciliations/finalize")
def finalize_bank_reconciliation_endpoint(
    body: BankReconciliationFinalizeBody,
    user: dict = Depends(get_current_user),
):
    prepared_by = _clean_username(user)
    try:
        result = finalize_bank_reconciliation(
            account_id=body.account_id,
            periode=body.periode,
            prepared_by=prepared_by,
            approved_by=body.approved_by,
            notes=body.notes,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return reconciliation_money_response(result)


@router.get("/reconciliations/{kode}/statement-preview")
def preview_bank_reconciliation_statement(
    kode: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
    user: dict = Depends(get_current_user),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        try:
            reconciliation = get_bank_reconciliation(c, kode=kode, branch_id=branch_id)
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc
        rendered = render_business_document(
            _bank_reconciliation_context(reconciliation),
            output_format=output_format,
            preview=True,
            copy_no=0,
        )
    return _reconciliation_document_response(rendered, kode, "inline")


@router.post("/reconciliations/{kode}/statement-print")
def print_bank_reconciliation_statement(
    kode: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
    user: dict = Depends(get_current_user),
):
    printed_by = user["username"]
    with db() as c:
        branch_id = get_current_branch_id(c)
        try:
            reconciliation = get_bank_reconciliation(c, kode=kode, branch_id=branch_id)
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc
        context = _bank_reconciliation_context(reconciliation, printed_by)
        rendered, audit = render_and_record_document(
            c,
            source_table="bank_reconciliation_header",
            document_type="BANK_RECONCILIATION_STATEMENT",
            document_kode=kode,
            branch_id=branch_id,
            printed_by=printed_by,
            output_format=output_format,
            metadata={"periode": reconciliation["periode"], "account_id": reconciliation["account_id"]},
            render_callback=lambda copy_no: render_business_document(
                context, output_format=output_format, preview=False, copy_no=copy_no
            ),
        )
    return _reconciliation_document_response(rendered, kode, "attachment", audit)


def _clean_username(user: dict | None) -> str:
    username = str((user or {}).get("username") or "").strip()
    if not username:
        raise HTTPException(401, "Identitas pengguna tidak tersedia")
    return username


@router.get("/lines/unreconciled")
def get_unreconciled_lines_endpoint(
    account_id: int,
    periode: str,
    limit: int = 200,
    user: dict = Depends(get_current_user),
):
    data = get_unreconciled_bank_lines(account_id=account_id, periode=periode, limit=limit)
    for row_data in data:
        row_data["nominal"] = money_response(row_data["nominal"])
    return data


@bank_lines_router.get("/unreconciled")
def get_unreconciled_lines_alias(
    account_id: int,
    periode: str,
    limit: int = 200,
    user: dict = Depends(get_current_user),
):
    rows_data = get_unreconciled_bank_lines(account_id=account_id, periode=periode, limit=limit)
    payload = [
        {
            "kode": r["kode"],
            "account_id": r["account_id"],
            "periode": r["periode"],
            "account_kode": r["account_kode"],
            "bank_nama": r["bank_nama"],
            "no_rekening": r["no_rekening"],
            "nama_rekening": r["nama_rekening"],
            "coa_kode": r["coa_kode"],
            "tanggal": r["tanggal"],
            "keterangan": r["keterangan_bank"],
            "tipe_mutasi": r["tipe_mutasi"],
            "nominal": money_response(r["nominal"]),
            "is_reconciled": int(r["is_reconciled"]),
        }
        for r in rows_data
    ]
    return {"status": "success", "data": payload}


@router.get("/lines/{bank_line_kode}/candidates")
def get_candidates_endpoint(
    bank_line_kode: str,
    tolerance_days: int = 5,
    user: dict = Depends(get_current_user),
):
    if tolerance_days < 0 or tolerance_days > 31:
        raise HTTPException(400, "tolerance_days harus antara 0 dan 31")
    data = get_manual_match_candidates(bank_line_kode=bank_line_kode, tolerance_days=tolerance_days)
    for row_data in data:
        row_data["debit"] = money_response(row_data["debit"])
        row_data["kredit"] = money_response(row_data["kredit"])
    return data


@bank_lines_router.get("/{bank_line_kode}/candidates")
def get_candidates_alias(
    bank_line_kode: str,
    tolerance_days: int = 5,
    account_id: Optional[int] = None,
    periode: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    if tolerance_days < 0 or tolerance_days > 31:
        raise HTTPException(400, "tolerance_days harus antara 0 dan 31")
    rows_data = get_manual_match_candidates(
        bank_line_kode=bank_line_kode,
        tolerance_days=tolerance_days,
        account_id=account_id,
        periode=periode,
    )
    payload = [
        {
            "journal_kode": r["journal_kode"],
            "journal_line_id": r["journal_line_id"],
            "tanggal_jurnal": r["tanggal_jurnal"],
            "referensi": r.get("referensi", ""),
            "keterangan": r["keterangan"] or "",
            "debit": money_response(r["debit"]),
            "kredit": money_response(r["kredit"]),
        }
        for r in rows_data
    ]
    return {"status": "success", "data": payload}


@bank_lines_router.get("/auto-suggest")
def run_auto_suggest_endpoint(
    account_id: int,
    periode: str,
    tolerance_days: int = 5,
    user: dict = Depends(get_current_user),
):
    """Read-only scan: returns candidate suggestions per unreconciled bank line.

    TIDAK menulis apapun ke database. Setiap saran harus dikonfirmasi user
    secara manual melalui endpoint /match.
    """
    if tolerance_days < 0 or tolerance_days > 31:
        raise HTTPException(400, "tolerance_days harus antara 0 dan 31")
    try:
        result = suggest_auto_matches(
            account_id=account_id,
            periode=periode,
            tolerance_days=tolerance_days,
        )
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    for item in result.get("suggestions", []):
        item["nominal"] = money_response(item["nominal"])
    return {"status": "success", "data": result}


@router.post("/lines/match")
def execute_manual_match_endpoint(b: ManualMatchBody, user: dict = Depends(get_current_user)):
    try:
        execute_manual_match(
            bank_line_kode=b.bank_line_kode,
            journal_kode=b.journal_kode,
            journal_line_id=b.journal_line_id,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@bank_lines_router.post("/match")
def execute_manual_match_alias(
    b: ManualMatchBody,
    user: dict = Depends(get_current_user),
):
    try:
        execute_manual_match(
            bank_line_kode=b.bank_line_kode,
            journal_kode=b.journal_kode,
            journal_line_id=b.journal_line_id,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {
        "status": "success",
        "message": "Rekonsiliasi berhasil dipasangkan.",
        "data": {
            "bank_line_kode": b.bank_line_kode,
            "matched_journal_kode": b.journal_kode,
            "matched_journal_line_id": b.journal_line_id,
        },
    }


@bank_lines_router.get("/matched")
def get_matched_lines_endpoint(
    account_id: int,
    periode: str,
    limit: int = 200,
    user: dict = Depends(get_current_user),
):
    """Daftar mutasi bank yang sudah dicocokkan (POSTED) pada periode aktif.

    Hanya mengembalikan periode yang BELUM difinalisasi — memungkinkan unmatch/koreksi.
    """
    rows_data = get_posted_bank_lines(account_id=account_id, periode=periode, limit=limit)
    payload = [
        {
            "kode": r["kode"],
            "account_id": r["account_id"],
            "periode": r["periode"],
            "tanggal": r["tanggal"],
            "keterangan": r["keterangan_bank"],
            "tipe_mutasi": r["tipe_mutasi"],
            "nominal": money_response(r["nominal"]),
            "matched_journal_kode": r["matched_journal_kode"],
            "matched_journal_line_id": r["matched_journal_line_id"],
            "ref_module": r.get("ref_module") or "journal",
        }
        for r in rows_data
    ]
    return {"status": "success", "data": payload, "total": len(payload)}


@bank_lines_router.delete("/{bank_line_kode}/match")
def unmatch_bank_line_endpoint(
    bank_line_kode: str,
    user: dict = Depends(get_current_user),
):
    """Batalkan match pada baris bank yang sudah POSTED, kembalikan ke STAGING.

    Guard:
    - bank_line harus status='POSTED' dan ref_module='journal'
    - Periode BELUM difinalisasi (bank_reconciliation_header belum ada)
    """
    actor = _clean_username(user)
    try:
        execute_unmatch(bank_line_kode=bank_line_kode, void_by=actor)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {
        "status": "success",
        "message": "Match berhasil dibatalkan. Mutasi bank dikembalikan ke antrian rekonsiliasi.",
        "data": {"bank_line_kode": bank_line_kode},
    }


@bank_lines_router.post("/batch-match")
def batch_match_endpoint(
    b: BatchMatchBody,
    user: dict = Depends(get_current_user),
):
    """Pencocokan banyak baris mutasi bank dan jurnal sekaligus (Batch Approval)."""
    try:
        raw_matches = [m.model_dump() for m in b.matches]
        result = execute_batch_match(raw_matches)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {
        "status": "success",
        "message": f"{result['matched_count']} transaksi berhasil dipasangkan.",
        "data": result,
    }


@bank_lines_router.post("/{bank_line_kode}/quick-adjust")
def quick_adjust_endpoint(
    bank_line_kode: str,
    b: QuickAdjustBody,
    user: dict = Depends(get_current_user),
):
    """Buat jurnal penyesuaian instan dan kaitkan langsung ke mutasi bank (In-Line Quick Adjustment)."""
    actor = _clean_username(user)
    try:
        result = execute_quick_adjustment(
            bank_line_kode=bank_line_kode,
            contra_coa_kode=b.contra_coa_kode,
            keterangan=b.keterangan or "",
            cost_center=b.cost_center,
            user_name=actor,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {
        "status": "success",
        "message": "Jurnal penyesuaian berhasil dibuat dan dikaitkan.",
        "data": result,
    }


# New router for exact path /api/banking/staging-cr
banking_router = APIRouter(prefix="/api/banking", tags=["bank"])

@banking_router.get("/staging-cr")
def get_staging_cr(user: dict = Depends(get_current_user)):
    """SUG-05: SQL moved to statement_repo.get_staging_cr_rows(). Auth guarded."""
    with db() as c:
        data = get_staging_cr_rows(c)
    return [
        {
            "index_id": r["index_id"],
            "tanggal": r["tanggal"],
            "nominal": money_response(r["nominal"]),
            "keterangan": r["keterangan"],
            "account_name": r["account_name"]
        }
        for r in data
    ]
