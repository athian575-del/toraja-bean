# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09 & P2P-02A-13]
# routes/purchase_order_api.py — Purchase Orders (PO-MATCH, DBV-84)

from core.time_helper import get_current_time_str, get_current_date_str
import io
import re
from typing import Optional, List
from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Header, Query, Response, Depends
from core.auth import get_current_user

from core.db_adapter import db, rows, row
from core.money import to_sen, multiply_money
from core.idempotency import ensure_idempotency
from core.utils import _scalar, check_period_lock
from core.numbering import generate_kode
from core.settings import get_current_branch_id, assert_active_cost_center, assert_leaf_coa
from core.pdf_generator import render_business_document
from core.audit_service import render_and_record_document, write_audit
from routes.purchase_order_models import PurchaseOrderPayload
from core.po_match_service import (
    get_po_consumption,
    get_po_item_variance,
    get_variance_report,
    validate_rab_komponen_link,
)  # [PO-MATCH F3]

router = APIRouter(prefix="/api", tags=["Purchase Orders"])

def generate_po_number(c, tanggal: str) -> str:
    return generate_kode(c, "purchase_order", transaction_date=tanggal)


def _validate_po_payload_refs(c, payload: PurchaseOrderPayload, branch_id: int) -> None:
    """Pra-validasi referensi master dan kuantitas baris PO (fail-closed HTTP 400)."""
    if payload.payment_term_kode:
        pt = row(c.execute("SELECT kode FROM payment_terms WHERE kode = ?", (payload.payment_term_kode,)).fetchone())
        if not pt:
            raise HTTPException(400, f"Termin pembayaran '{payload.payment_term_kode}' tidak terdaftar.")

    for idx, line in enumerate(payload.lines, start=1):
        if line.qty is None or line.qty <= 0:
            raise HTTPException(400, f"Baris {idx}: Kuantitas wajib diisi dan lebih besar dari 0.")

        if line.coa_kode:
            assert_leaf_coa(c, line.coa_kode, label=f"Baris {idx} COA")

        if line.inv_item_kode:
            itm = row(c.execute("SELECT kode, is_active FROM inv_items WHERE kode = ?", (line.inv_item_kode,)).fetchone())
            if not itm or itm.get("is_active") == 0:
                raise HTTPException(400, f"Baris {idx}: Item inventori '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")

        if line.rab_komponen_kode:
            effective_cc = getattr(line, "cost_center", None) or payload.cost_center
            try:
                validate_rab_komponen_link(
                    c,
                    line.rab_komponen_kode,
                    effective_cc,
                    branch_id,
                    line_idx=idx,
                )
            except ValueError as ve:
                raise HTTPException(400, str(ve))

        if line.lot_id is not None:
            lot = row(c.execute("SELECT id, inv_item_kode, branch_id FROM inv_lots WHERE id = ?", (line.lot_id,)).fetchone())
            if not lot:
                raise HTTPException(400, f"Baris {idx}: Lot inventori (ID {line.lot_id}) tidak ditemukan.")
            if int(lot.get("branch_id") or 0) != int(branch_id):
                raise HTTPException(400, f"Baris {idx}: Lot inventori (ID {line.lot_id}) bukan milik cabang aktif.")
            if line.inv_item_kode and lot.get("inv_item_kode") != line.inv_item_kode:
                raise HTTPException(
                    400,
                    f"Baris {idx}: Lot inventori (ID {line.lot_id}) milik item '{lot.get('inv_item_kode')}', tidak cocok dengan item '{line.inv_item_kode}'.",
                )

@router.get("/purchase/orders")
def list_purchase_orders(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        query = """
            SELECT po.kode, po.tanggal, po.tanggal_jatuh, po.vendor_kode, v.nama as vendor_nama,
                   po.total, po.status, po.keterangan
            FROM purchase_orders po
            LEFT JOIN vendors v ON po.vendor_kode = v.kode
            WHERE po.branch_id = ?
        """
        params = [branch_id]
        
        if start_date and end_date:
            query += " AND po.tanggal BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        if vendor_kode:
            query += " AND po.vendor_kode = ?"
            params.append(vendor_kode)
        if status:
            if status.strip().upper() == "OUTSTANDING":
                query += " AND po.status IN ('OUTSTANDING', 'OPEN')"
            else:
                query += " AND po.status = ?"
                params.append(status)
            
        query += " ORDER BY po.tanggal DESC, po.kode DESC LIMIT 500"
        return rows(c.execute(query, params).fetchall())

@router.get("/purchase/orders/{kode}")
def get_purchase_order(kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        # [PO-MATCH F3b] FIX pre-existing: pola lama `row(c.execute(...))`
        # tanpa .fetchone() membuat seluruh GET detail PO crash
        # ('_SQLiteAdapter' object is not subscriptable).
        h = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not h:
            raise HTTPException(404, "Purchase Order tidak ditemukan")

        h['vendor'] = row(c.execute("SELECT kode, nama FROM vendors WHERE kode=?", (h['vendor_kode'],)).fetchone())
        h['lines'] = rows(c.execute("SELECT * FROM purchase_order_lines WHERE header_kode=? ORDER BY id", (kode,)).fetchall())

        # [PO-MATCH F3] Konsumsi kumulatif, sisa per baris item, dan varian
        # qty/harga PO vs invoice yang merujuknya (LUNAK — informatif).
        h['po_consumption'] = get_po_consumption(c, kode)
        h['item_variance'] = get_po_item_variance(c, kode)
        return h

@router.post("/purchase/orders")
def create_purchase_order(
    payload: PurchaseOrderPayload,
    idempotency_key: Optional[str] = Header(None),
    user: Optional[dict] = Depends(get_current_user)
):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        def _create():
            check_period_lock(c, payload.tanggal)

            if payload.tanggal_jatuh and payload.tanggal_jatuh < payload.tanggal:
                raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal PO")

            vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode = ?", (payload.vendor_kode,)).fetchone())
            if not vnd:
                raise HTTPException(404, f"Vendor '{payload.vendor_kode}' tidak ditemukan")
            if vnd.get('is_active') == 0:
                raise HTTPException(400, f"Vendor '{payload.vendor_kode}' sudah tidak aktif")

            cost_centers_to_check = set()
            if payload.cost_center:
                cost_centers_to_check.add(payload.cost_center)
            for line in payload.lines:
                if line.cost_center:
                    cost_centers_to_check.add(line.cost_center)
            for cc_kode in cost_centers_to_check:
                # ==============================================================================
                # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
                # if not cc:
                #     raise HTTPException(404, f"Cost center '{cc_kode}' tidak ditemukan")
                # if cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0:
                #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi komitmen PO ditolak.")
                # ==============================================================================
                assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)

            _validate_po_payload_refs(c, payload, branch_id)

            po_kode = generate_po_number(c, payload.tanggal)
            total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)

            c.execute("""
                INSERT INTO purchase_orders (
                    kode, tanggal, tanggal_jatuh, vendor_kode, payment_term_kode,
                    tanggal_target_kirim, alamat_pengiriman, cost_center, total, status,
                    keterangan, created_by, branch_id, link_01, link_02, anchor_1, anchor_2
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'DRAFT', ?, ?, ?, ?, ?, ?, ?)
            """, (
                po_kode, payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
                payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
                payload.keterangan, actor, branch_id, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2
            ))

            for i, line in enumerate(payload.lines, start=1):
                c.execute("""
                    INSERT INTO purchase_order_lines (
                        header_kode, id, keterangan, harga, coa_kode, cost_center,
                        inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    po_kode, i, line.keterangan, to_sen(line.harga), line.coa_kode, line.cost_center,
                    line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
                    line.rab_ref_meta, line.link_02
                ))

            write_audit(c, table='purchase_orders', record_id=po_kode, action='INSERT', new_value={
                "kode": po_kode, "total": total_sen, "status": "DRAFT", "vendor_kode": payload.vendor_kode
            }, user=actor)

            return {"message": "Purchase Order berhasil dibuat", "kode": po_kode}

        return ensure_idempotency(c, idempotency_key, _create)

@router.put("/purchase/orders/{kode}")
def update_purchase_order(
    kode: str,
    payload: PurchaseOrderPayload,
    user: Optional[dict] = Depends(get_current_user)
):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, "PO tidak ditemukan")
        if po['status'] != 'DRAFT':
            raise HTTPException(400, "Hanya PO dengan status DRAFT yang bisa diubah")

        check_period_lock(c, po['tanggal'])
        if payload.tanggal != po['tanggal']:
            check_period_lock(c, payload.tanggal)

        if payload.tanggal_jatuh and payload.tanggal_jatuh < payload.tanggal:
            raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal PO")

        vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode = ?", (payload.vendor_kode,)).fetchone())
        if not vnd:
            raise HTTPException(404, f"Vendor '{payload.vendor_kode}' tidak ditemukan")
        if vnd.get('is_active') == 0:
            raise HTTPException(400, f"Vendor '{payload.vendor_kode}' sudah tidak aktif")

        cost_centers_to_check = set()
        if payload.cost_center:
            cost_centers_to_check.add(payload.cost_center)
        for line in payload.lines:
            if line.cost_center:
                cost_centers_to_check.add(line.cost_center)
        for cc_kode in cost_centers_to_check:
            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_active_cost_center]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
            # if not cc:
            #     raise HTTPException(404, f"Cost center '{cc_kode}' tidak ditemukan")
            # if cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0:
            #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi komitmen PO ditolak.")
            # ==============================================================================
            assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)

        _validate_po_payload_refs(c, payload, branch_id)

        total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)

        c.execute("""
            UPDATE purchase_orders SET
                tanggal=?, tanggal_jatuh=?, vendor_kode=?, payment_term_kode=?,
                tanggal_target_kirim=?, alamat_pengiriman=?, cost_center=?, total=?,
                keterangan=?, link_01=?, link_02=?, anchor_1=?, anchor_2=?
            WHERE kode=? AND branch_id=? AND status='DRAFT'
        """, (
            payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
            payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
            payload.keterangan, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2,
            kode, branch_id
        ))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")

        c.execute("DELETE FROM purchase_order_lines WHERE header_kode=?", (kode,))
        for i, line in enumerate(payload.lines, start=1):
            c.execute("""
                INSERT INTO purchase_order_lines (
                    header_kode, id, keterangan, harga, coa_kode, cost_center,
                    inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                kode, i, line.keterangan, to_sen(line.harga), line.coa_kode, line.cost_center,
                line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
                line.rab_ref_meta, line.link_02
            ))

        write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={
            "kode": kode, "total": total_sen, "status": "DRAFT", "vendor_kode": payload.vendor_kode
        }, user=actor)

        return {"message": "Purchase Order berhasil diubah"}

@router.delete("/purchase/orders/{kode}")
def delete_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, "PO tidak ditemukan")
        if po['status'] != 'DRAFT':
            raise HTTPException(400, "Hanya PO dengan status DRAFT yang bisa dihapus")

        # Catatan: Dokumen DRAFT yang belum posted tidak mempengaruhi buku besar / GL.
        # Bebas dari period lock agar tidak menyandera pembatalan draf kerja pengguna.

        c.execute("DELETE FROM purchase_order_lines WHERE header_kode=?", (kode,))
        c.execute("DELETE FROM purchase_orders WHERE kode=? AND branch_id=? AND status='DRAFT'", (kode, branch_id))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")
        write_audit(c, table='purchase_orders', record_id=kode, action='DELETE', old_value=po, user=actor)
        return {"message": "Purchase Order berhasil dihapus"}

@router.post("/purchase/orders/{kode}/post")
def post_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, "PO tidak ditemukan")
        if po['status'] != 'DRAFT':
            raise HTTPException(400, "PO sudah di-post atau dibatalkan")

        check_period_lock(c, po['tanggal'])

        # Validasi vendor tetap aktif saat dokumen di-post
        vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode=?", (po['vendor_kode'],)).fetchone())
        if not vnd or vnd.get('is_active') == 0:
            raise HTTPException(400, f"Vendor '{po['vendor_kode']}' tidak ditemukan atau sudah tidak aktif")

        # Note: Purchase Orders DO NOT produce accounting journals. They are strictly commitments.
        c.execute("UPDATE purchase_orders SET status='OUTSTANDING' WHERE kode=? AND branch_id=? AND status='DRAFT'", (kode, branch_id))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")
        write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={"status": "OUTSTANDING"}, user=actor)
        return {"message": "Purchase Order berhasil di-post"}

@router.post("/purchase/orders/{kode}/void")
def void_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, "PO tidak ditemukan")
        if po['status'] == 'VOID':
            raise HTTPException(400, "PO sudah dibatalkan")
        if po['status'] in ('PARTIAL', 'CLOSED'):
            raise HTTPException(400, "PO yang sudah memiliki invoice aktif tidak dapat dibatalkan. Void invoice terlebih dahulu.")

        # [SOP-P2P-02A-07] PO adalah komitmen non-GL (tidak menghasilkan jurnal akuntansi),
        # sehingga pembatalan PO DRAFT/OUTSTANDING/OPEN dibebaskan dari check_period_lock.
        c.execute("UPDATE purchase_orders SET status='VOID' WHERE kode=? AND branch_id=? AND status != 'VOID'", (kode, branch_id))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah dibatalkan secara konkuren.")
        write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={"status": "VOID"}, user=actor)
        return {"message": "Purchase Order berhasil dibatalkan"}

def _po_voucher_context(c, branch_id: int, kode: str) -> dict:
    po = row(c.execute("""
        SELECT po.*, v.nama as vendor_nama, v.alamat as vendor_alamat
        FROM purchase_orders po
        LEFT JOIN vendors v ON po.vendor_kode = v.kode
        WHERE po.kode=? AND po.branch_id=?
    """, (kode, branch_id)).fetchone())
    if not po:
        raise HTTPException(404, "Purchase Order tidak ditemukan")

    lines = rows(c.execute("""
        SELECT pol.*, i.nama as item_nama
        FROM purchase_order_lines pol
        LEFT JOIN inv_items i ON pol.inv_item_kode = i.kode
        WHERE pol.header_kode=? ORDER BY pol.id
    """, (kode,)).fetchall())

    branch = row(c.execute("SELECT nama, alamat, kota, telp, hp FROM branches WHERE branch_id=? AND is_active=1", (branch_id,)).fetchone())

    po_rows = []
    for line in lines:
        harga_sen = int(line.get("harga") or 0)
        qty_raw = line.get("qty")
        line_total_sen = multiply_money(harga_sen, qty_raw) if qty_raw else 0
        po_rows.append({
            "item": line.get("item_nama") or line.get("keterangan"),
            "qty": f"{line.get('qty') or ''} {line.get('satuan') or ''}",
            "harga": harga_sen,
            "total": line_total_sen
        })

    _PO_RENDER_STATUS_MAP = {
        "DRAFT": "DRAFT",
        "VOID": "VOID",
        "OUTSTANDING": "POSTED",
        "OPEN": "POSTED",
        "PARTIAL": "POSTED",
        "CLOSED": "POSTED",
    }
    raw_status = str(po.get("status") or "DRAFT").strip().upper()
    render_status = _PO_RENDER_STATUS_MAP.get(raw_status, raw_status)

    context = {
        "branch": {
            "name": branch["nama"] if branch else "",
            "address": branch["alamat"] if branch else "",
            "contact": branch["telp"] if branch else "",
        },
        "document": {
            "type": "PURCHASE_ORDER",
            "title": "Purchase Order",
            "number": po["kode"],
            "date": po["tanggal"],
            "status": render_status,
            "raw_status": raw_status,
            "metadata": [
                {"label": "Status PO", "value": raw_status},
                {"label": "Vendor", "value": po.get("vendor_nama") or "-"},
                {"label": "Jatuh Tempo", "value": po.get("tanggal_jatuh") or "-"},
            ],
            "compact": False,
        },
        "columns": [
            {"key": "item", "label": "Item / Deskripsi"},
            {"key": "qty", "label": "Qty", "align": "center"},
            {"key": "harga", "label": "Harga Satuan", "kind": "money", "align": "right"},
            {"key": "total", "label": "Total", "kind": "money", "align": "right"},
        ],
        "rows": po_rows,
        "totals": [
            {"label": "Total Amount", "value": int(po["total"] or 0), "kind": "money"}
        ],
        "total_sen": int(po["total"] or 0),
        "notes": po.get("keterangan") or "",
        "signatures": [
            {"role": "Dibuat Oleh", "label": "Dibuat Oleh", "name": po.get("created_by", "")},
            {"role": "Disetujui Oleh", "label": "Disetujui Oleh", "name": ""}
        ],
        "generated_at": get_current_time_str(),
        "generated_by": "",
    }
    return context

@router.get("/purchase/orders/{kode}/po-preview")
def preview_po_pdf(kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _po_voucher_context(c, branch_id, kode)
        rendered = render_business_document(context, output_format="PDF", preview=True, copy_no=0)
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'inline; filename="PO-{kode}-preview.pdf"',
            "X-Renderer-Version": rendered.renderer_version,
        },
    )

@router.post("/purchase/orders/{kode}/po-print")
def print_po_pdf(kode: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(401, "Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _po_voucher_context(c, branch_id, kode)
        context["generated_by"] = actor

        rendered, _audit = render_and_record_document(
            c,
            source_table="purchase_orders",
            document_type="PURCHASE_ORDER",
            document_kode=kode,
            branch_id=branch_id,
            printed_by=actor,
            render_callback=lambda copy_no: render_business_document(
                context,
                output_format="PDF",
                preview=False,
                copy_no=copy_no,
            ),
            output_format="PDF",
            metadata={"po_status": context["document"].get("raw_status") or context["document"]["status"]},
        )
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="PO-{kode}.pdf"',
            "X-Renderer-Version": rendered.renderer_version,
        },
    )


# ── [PO-MATCH F3] LAPORAN REALISASI TIGA-TINGKAT: RAB → PO → Invoice ─────────
# LUNAK: tidak ada penolakan — semua deviasi ekonomi dilaporkan apa adanya
# (filosofi "report the drift, don't block" milik pemilik).
@router.get("/purchase/reports/rab-realization")
def get_rab_realization_report(project_kode: str = Query(...)):
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            return get_variance_report(c, project_kode, branch_id=branch_id)
        except ValueError as ve:
            raise HTTPException(404, str(ve))
