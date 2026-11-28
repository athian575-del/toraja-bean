# LAMPIRAN KODE AKHIR, SKRIP UJI, & OUTPUT MENTAH PYTEST — WAVE 3B

---

## 1. ISI AKHIR VERBATIM FUNGSI/RENTANG BARIS YANG BERUBAH

### A. `routes/purchase_order_api.py` (Versi Akhir)

#### Baris 15-17 (`routes/purchase_order_api.py:15-17`)
```python
from core.db_adapter import db, rows, row
from core.money import to_sen, multiply_money
from core.idempotency import ensure_idempotency
```

#### `list_purchase_orders` (`routes/purchase_order_api.py:31-63`)
```python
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
```

#### `create_purchase_order` (`routes/purchase_order_api.py:85-157`)
```python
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

            po_kode = generate_po_number(c, payload.tanggal)
            total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)

            c.execute("""
                INSERT INTO purchase_orders (
                    kode, tanggal, tanggal_jatuh, vendor_kode, payment_term_kode,
                    tanggal_target_kirim, alamat_pengiriman, cost_center, total, status,
                    keterangan, branch_id, link_01, link_02, anchor_1, anchor_2
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'DRAFT', ?, ?, ?, ?, ?, ?)
            """, (
                po_kode, payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
                payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
                payload.keterangan, branch_id, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2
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
```

#### `update_purchase_order` (`routes/purchase_order_api.py:159-240`)
```python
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
```

#### `_po_voucher_context` & `print_po_pdf` (`routes/purchase_order_api.py:311-442`)
```python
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
```

---

### B. `core/po_match_service.py` (Versi Akhir)

#### Baris 30-94 (`imports` & `validate_po_link`)
```python
import logging
from decimal import Decimal
from typing import List, Optional, Any
from core.money import multiply_money

_log = logging.getLogger(__name__)

# Status PO yang masih boleh menerima invoice (DRAFT boleh — keputusan pemilik; OUTSTANDING saat PO diposting).
PO_MATCHABLE_STATUSES = ('DRAFT', 'OPEN', 'PARTIAL', 'OUTSTANDING')
JENIS_STOCK_MANAGED = ('FISIK', 'RAKITAN')


def _get(obj: Any, key: str, default=None):
    """Ambil atribut dari pydantic model ATAU dict (test & handler beda bentuk)."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


# ── 1. KERAS: Integritas struktural rujukan PO ───────────────────────────────

def validate_po_link(
    c,
    po_kode: Optional[str],
    branch_id: int,
    vendor_kode: Optional[str] = None,
) -> dict:
    """
    Validasi rujukan po_kode pada invoice. KERAS: ValueError bila PO tidak
    ada / nonaktif / beda branch / beda vendor. Status DRAFT diizinkan (log informatif).
    Return: dict PO (untuk dipakai handler bila perlu).
    """
    if not po_kode:
        return None  # jalur langsung tanpa PO = sah

    row = c.execute(
        "SELECT kode, status, branch_id, total, vendor_kode FROM purchase_orders WHERE kode = ?",
        (po_kode,)
    ).fetchone()
    if row is None:
        raise ValueError(f"PO '{po_kode}' tidak ditemukan. Rujukan PO pada invoice harus dokumen yang benar-benar ada.")
    po = dict(row)
    if int(po.get('branch_id', 0)) != int(branch_id):
        raise ValueError(
            f"PO '{po_kode}' milik branch {po.get('branch_id')}, "
            f"sedangkan invoice dibuat pada branch {branch_id}. Rujukan lintas branch ditolak."
        )
    if vendor_kode is not None:
        if str(vendor_kode).strip() != str(po.get('vendor_kode') or '').strip():
            raise ValueError(
                f"PO '{po_kode}' milik vendor '{po.get('vendor_kode')}', "
                f"tidak cocok dengan vendor '{vendor_kode}'."
            )
    if po.get('status') not in PO_MATCHABLE_STATUSES:
        raise ValueError(
            f"PO '{po_kode}' berstatus {po.get('status')} (sudah tertutup). "
            f"Status yang masih bisa dirujuk: {', '.join(PO_MATCHABLE_STATUSES)}."
        )
    if po.get('status') == 'DRAFT':
        # LUNAK: tidak diblokir (keputusan pemilik), hanya jejak audit log.
        _log.info("Invoice merujuk PO %s yang masih DRAFT (diizinkan, informatif).", po_kode)
    return po
```

#### `get_po_consumption` & `sync_po_status` (`core/po_match_service.py:169-326`)
```python
def get_po_consumption(c, po_kode: str) -> dict:
    """
    Kumulatif yang sudah ditagih dari PO ini (invoice aktif ber-po_kode pada branch PO).
    total_ditagih dihitung dari DPP faktur (purchase_invoices.total_before_tax).
    Return:
    {
      'items': {inv_item_kode: {'qty_po', 'qty_ditagih', 'sisa_qty',
                                'harga_po', 'nilai_po', 'nilai_ditagih'}},
      'total_po': int(sen), 'total_ditagih': int(sen)
    }
    """
    po = c.execute(
        "SELECT total, branch_id FROM purchase_orders WHERE kode = ?", (po_kode,)
    ).fetchone()
    if po is None:
        return {'items': {}, 'total_po': 0, 'total_ditagih': 0}

    po_d = dict(po)
    total_po = int(po_d['total'] or 0)
    po_branch_id = int(po_d['branch_id'] or 0)

    items: dict = {}
    po_qty_dec: dict[str, Decimal] = {}
    inv_qty_dec: dict[str, Decimal] = {}

    for r in c.execute(
        """
        SELECT pol.inv_item_kode AS item,
               pol.qty           AS qty,
               pol.harga         AS harga
        FROM purchase_order_lines pol
        WHERE pol.header_kode = ? AND pol.inv_item_kode IS NOT NULL
        """,
        (po_kode,)
    ).fetchall():
        d = dict(r)
        item_k = d['item']
        qty_raw = d['qty']
        harga_sen = int(d['harga'] or 0)
        line_qty_dec = Decimal(str(qty_raw)) if qty_raw is not None else Decimal("0")
        line_nilai = multiply_money(harga_sen, qty_raw) if qty_raw else 0

        po_qty_dec[item_k] = po_qty_dec.get(item_k, Decimal("0")) + line_qty_dec
        if item_k not in items:
            items[item_k] = {
                'qty_po': 0.0,
                'qty_ditagih': 0.0,
                'sisa_qty': 0.0,
                'harga_po': harga_sen,
                'nilai_po': line_nilai,
                'nilai_ditagih': 0,
            }
        else:
            items[item_k]['harga_po'] = max(items[item_k]['harga_po'], harga_sen)
            items[item_k]['nilai_po'] += line_nilai

    for item_k, q_dec in po_qty_dec.items():
        items[item_k]['qty_po'] = float(q_dec)
        items[item_k]['sisa_qty'] = float(q_dec)

    for r in c.execute(
        """
        SELECT pil.inv_item_kode AS item,
               pil.qty           AS qty,
               pil.nominal       AS nominal
        FROM purchase_invoice_lines pil
        JOIN purchase_invoices pi ON pi.kode = pil.header_kode
        WHERE pi.po_kode = ? AND pi.branch_id = ? AND pi.is_active = 1 AND pi.status != 'VOID'
          AND pil.inv_item_kode IS NOT NULL
        """,
        (po_kode, po_branch_id)
    ).fetchall():
        d = dict(r)
        item_k = d['item']
        qty_raw = d['qty']
        line_qty_dec = Decimal(str(qty_raw)) if qty_raw is not None else Decimal("0")
        inv_qty_dec[item_k] = inv_qty_dec.get(item_k, Decimal("0")) + line_qty_dec

        entry = items.setdefault(item_k, {
            'qty_po': 0.0, 'qty_ditagih': 0.0, 'sisa_qty': 0.0,
            'harga_po': 0, 'nilai_po': 0, 'nilai_ditagih': 0,
        })
        entry['nilai_ditagih'] += int(d['nominal'] or 0)

    for item_k, q_dec in inv_qty_dec.items():
        items[item_k]['qty_ditagih'] = float(q_dec)
        items[item_k]['sisa_qty'] = float(po_qty_dec.get(item_k, Decimal("0")) - q_dec)

    total_ditagih = c.execute(
        """
        SELECT COALESCE(SUM(pi.total_before_tax), 0) AS t
        FROM purchase_invoices pi
        WHERE pi.po_kode = ? AND pi.branch_id = ? AND pi.is_active = 1 AND pi.status != 'VOID'
        """,
        (po_kode, po_branch_id)
    ).fetchone()
    return {
        'items': items,
        'total_po': total_po,
        'total_ditagih': int(dict(total_ditagih)['t']),
    }


# ── 4. LUNAK: Lifecycle status PO (idempoten) ────────────────────────────────

def sync_po_status(c, po_kode: str) -> Optional[str]:
    """
    Hitung konsumsi kumulatif lalu set status PO:
      konsumsi 0           → OUTSTANDING
      0 < konsumsi < penuh → PARTIAL
      terpenuhi            → CLOSED
    Idempoten: hanya UPDATE bila status berubah. Dipanggil saat invoice
    dibuat DAN saat invoice di-void (PO otomatis terbuka kembali).
    Return: status baru (atau None bila PO tidak ada).
    """
    po = c.execute(
        "SELECT status, branch_id FROM purchase_orders WHERE kode = ?", (po_kode,)
    ).fetchone()
    if po is None:
        return None
    current = dict(po)['status']
    if current == 'VOID':
        return 'VOID'

    cons = get_po_consumption(c, po_kode)
    items = cons['items']
    has_non_item_lines = bool(c.execute(
        "SELECT 1 FROM purchase_order_lines WHERE header_kode = ? AND inv_item_kode IS NULL LIMIT 1",
        (po_kode,)
    ).fetchone())

    if not items:
        # Jalur PO Non-Item (Jasa/Beban/Deskripsi tanpa master inv_item_kode)
        if cons['total_po'] > 0 and cons['total_ditagih'] >= cons['total_po']:
            new_status = 'CLOSED'
        elif cons['total_ditagih'] > 0:
            new_status = 'PARTIAL'
        else:
            new_status = 'OUTSTANDING'
    else:
        # Jalur PO Item Fisik / Campuran
        qty_terpenuhi = all(v['sisa_qty'] <= 0 for v in items.values())
        nilai_tercapai = cons['total_po'] > 0 and cons['total_ditagih'] >= cons['total_po']
        is_closed = (qty_terpenuhi and nilai_tercapai) if has_non_item_lines else qty_terpenuhi
        if is_closed:
            new_status = 'CLOSED'
        elif cons['total_ditagih'] > 0 or any(v['qty_ditagih'] > 0 for v in items.values()):
            new_status = 'PARTIAL'
        else:
            new_status = 'OUTSTANDING'

    if new_status != current:
        c.execute(
            "UPDATE purchase_orders SET status = ? WHERE kode = ?",
            (new_status, po_kode)
        )
        _log.info("PO %s status: %s -> %s (sync_po_status)", po_kode, current, new_status)
    return new_status
```

#### `get_variance_report` (`core/po_match_service.py:365-518`)
```python
def get_variance_report(c, project_kode: str) -> dict:
    """
    Per rab_komponen pada versi RAB APPROVED milik proyek:
      pagu                 = rab_komponen.total (rencana)
      komitmen             = Σ (harga × qty) purchase_order_lines yang menaut komponen
      realisasi_invoice    = Σ purchase_invoice_lines.nominal (invoice aktif) yang menaut
      realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
      realisasi_total      = realisasi_invoice + realisasi_petty_cash
      deviasi              = realisasi_total − pagu
      flag                 = OK | RISK (komitmen > pagu) | OVER (realisasi_total > pagu)
    Komitmen dan realisasi dilaporkan berdampingan (tidak digabung) agar
    drift tiap tahap terbaca terpisah: rencana → pesan → tagih/kas kecil.
    """
    project = c.execute(
        "SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = ?",
        (project_kode,)
    ).fetchone()
    if project is None:
        raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
    project = dict(project)
    project_branch_id = int(project.get("branch_id") or 0)

    rows = c.execute(
        """
        SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
               rk.inv_item_kode
        FROM rab_komponen rk
        JOIN rab_item  ri ON ri.kode = rk.item_kode
        JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
        JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
        JOIN rab_version rv ON rv.kode = rf.version_kode
        WHERE rv.project_kode = ? AND rv.status = 'APPROVED' AND rv.is_active = 1
        ORDER BY ri.kode, rk.kode
        """,
        (project_kode,)
    ).fetchall()

    komitmen: dict[str, int] = {}
    for r in c.execute(
        f"""
        SELECT pol.rab_komponen_kode AS k,
               pol.harga             AS harga,
               pol.qty               AS qty
        FROM purchase_order_lines pol
        JOIN purchase_orders po ON po.kode = pol.header_kode
        WHERE po.branch_id = ?
          AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')
          AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
        """,
        (project_branch_id, project_kode)
    ).fetchall():
        d = dict(r)
        k = d['k']
        qty_raw = d['qty']
        line_sen = multiply_money(int(d['harga'] or 0), qty_raw) if qty_raw else 0
        komitmen[k] = komitmen.get(k, 0) + line_sen
    realisasi = {
        dict(r)['k']: int(dict(r)['v']) for r in c.execute(
            f"""
            SELECT pil.rab_komponen_kode AS k,
                   COALESCE(SUM(pil.nominal), 0) AS v
            FROM purchase_invoice_lines pil
            JOIN purchase_invoices pi ON pi.kode = pil.header_kode
            WHERE COALESCE(pi.is_active, 1) = 1
              AND pi.branch_id = ?
              AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
              AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
            GROUP BY pil.rab_komponen_kode
            """,
            (project_branch_id, project_kode)
        ).fetchall()
    }
    realisasi_petty_cash = {
        dict(r)['k']: int(dict(r)['v']) for r in c.execute(
            """
            SELECT pl.rab_komponen_kode AS k,
                   COALESCE(SUM(pl.nominal), 0) AS v
            FROM petty_cash_lines pl
            JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
            JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
            JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
            JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
            JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
            JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
            JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
            JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
            WHERE rv_chk.project_kode = ?
              AND UPPER(rv_chk.status) = 'APPROVED'
              AND COALESCE(rv_chk.is_active, 1) = 1
              AND UPPER(pc.tipe) = 'KELUAR'
              AND COALESCE(pc.is_void, 0) = 0
              AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
              AND COALESCE(pc.is_active, 1) = 1
              AND pc.branch_id = rp_chk.branch_id
              AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
              AND UPPER(pc_ptj.status) = 'LUNAS'
              AND COALESCE(pc_ptj.is_void, 0) = 0
              AND COALESCE(pc_ptj.is_active, 1) = 1
              AND pc_ptj.branch_id = rp_chk.branch_id
              AND pl.rab_komponen_kode IS NOT NULL
            GROUP BY pl.rab_komponen_kode
            """,
            (project_kode,)
        ).fetchall()
    }

    components = []
    tot_pagu = tot_kom = tot_rea_inv = tot_rea_pc = tot_rea_total = 0
    for r in rows:
        d = dict(r)
        k = d['komponen_kode']
        pagu = int(d['pagu'] or 0)
        kom = komitmen.get(k, 0)
        rea_inv = realisasi.get(k, 0)
        rea_pc = realisasi_petty_cash.get(k, 0)
        rea_total = rea_inv + rea_pc
        tot_pagu += pagu
        tot_kom += kom
        tot_rea_inv += rea_inv
        tot_rea_pc += rea_pc
        tot_rea_total += rea_total
        if rea_total > pagu:
            flag = 'OVER'
        elif kom > pagu:
            flag = 'RISK'
        else:
            flag = 'OK'
        components.append({
            'komponen_kode': k,
            'uraian': d['uraian'],
            'tipe': d['tipe'],
            'inv_item_kode': d['inv_item_kode'],
            'pagu': pagu,
            'komitmen_po': kom,
            'realisasi_invoice': rea_inv,
            'realisasi_petty_cash': rea_pc,
            'realisasi_total': rea_total,
            'deviasi_pagu_vs_realisasi': rea_total - pagu,
            'flag': flag,
        })

    return {
        'project_kode': project_kode,
        'nama_proyek': project['nama_proyek'],
        'cost_center': project['cost_center'],
        'components': components,
        'total': {
            'pagu': tot_pagu,
            'komitmen_po': tot_kom,
            'realisasi_invoice': tot_rea_inv,
            'realisasi_petty_cash': tot_rea_pc,
            'realisasi_total': tot_rea_total,
        },
    }
```

---

## 2. ISI UTUH `tests/test_wave3b_po_and_match_integrity.py`

```python
import sqlite3
from decimal import Decimal
import pytest

from core import db_adapter
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.purchase_order_models import PurchaseOrderPayload, PurchaseOrderLineModel
from routes.purchase_order_api import (
    create_purchase_order,
    update_purchase_order,
    post_purchase_order,
    void_purchase_order,
    list_purchase_orders,
    preview_po_pdf,
    print_po_pdf,
    _po_voucher_context,
    get_rab_realization_report,
)
from routes.purchase_api import (
    InvoiceBody,
    InvoiceLineBody,
    create_invoice,
    void_purchase_invoice,
)
from core.po_match_service import (
    PO_MATCHABLE_STATUSES,
    validate_po_link,
    get_po_consumption,
    sync_po_status,
    get_variance_report,
)


SYN_BRANCH_ID = 71001
SYN_OTHER_BRANCH_ID = 72002
SYN_DATE = "2026-11-25"
SYN_USER = {"username": "tester_w3b", "role": "admin"}


def _build_empty_ddl_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = db_adapter._SQLiteAdapter(conn)
    _create_database(adapter)

    # Branches sintetik
    conn.execute(
        "INSERT INTO branches(branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (SYN_BRANCH_ID, "BR-SYN-01", "Cabang Sintetik Alpha", "Jl. Uji No. 1", "021-90001"),
    )
    conn.execute(
        "INSERT INTO branches(branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (SYN_OTHER_BRANCH_ID, "BR-SYN-02", "Cabang Sintetik Beta", "Jl. Uji No. 2", "021-90002"),
    )

    # Settings sintetik
    settings_rows = [
        ("current_branch_id", str(SYN_BRANCH_ID)),
        ("head_branch_id", str(SYN_BRANCH_ID)),
        ("inv_enabled", "1"),
        ("status_pkp", "1"),
        ("pkp_effective_date", "2026-01-01"),
        ("npwp_vendor_required", "0"),
        ("akun_hutang", "COA-AP-SYN"),
        ("akun_ppn_masukan", "COA-PPN-IN-SYN"),
    ]
    conn.executemany("INSERT INTO settings(key, value) VALUES (?, ?)", settings_rows)

    # Users sintetik (diperlukan FK rab_project / rab_* created_by INTEGER)
    conn.execute(
        "INSERT INTO users(id, username, nama, role, is_active, branch_id) VALUES (1, ?, ?, 'admin', 1, ?)",
        ("tester_w3b", "Tester Wave 3B", SYN_BRANCH_ID),
    )

    # Period lock OPEN untuk bulan uji
    conn.execute(
        "INSERT INTO period_lock(periode, branch_id, status) VALUES (?, ?, 'OPEN')",
        (SYN_DATE[:7], SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO period_lock(periode, branch_id, status) VALUES (?, ?, 'OPEN')",
        (SYN_DATE[:7], SYN_OTHER_BRANCH_ID),
    )

    # Numbering rules non-konvensional (bukan prefix bawaan pabrik)
    numbering_rows = [
        ("purchase_order", "PO Sintetik", "POX", 4, "monthly", "purchase_orders", "kode", 0, "", 1),
        ("purchase_invoice", "Faktur Sintetik", "PIN", 4, "monthly", "purchase_invoices", "kode", 0, "", 1),
        ("inv_movement", "Mutasi Sintetik", "MVX", 5, "monthly", "inv_movements", "kode", 0, "", 1),
    ]
    conn.executemany(
        """INSERT INTO numbering_rules
           (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        numbering_rows,
    )

    # COA categories & COA sintetik
    coa_cats = [
        (1, "CAT-AST", "Aset Lancar Sintetik", "D", "BS", 1, SYN_BRANCH_ID),
        (2, "CAT-LIA", "Liabilitas Sintetik", "K", "BS", 2, SYN_BRANCH_ID),
        (3, "CAT-EXP", "Beban Sintetik", "D", "PL", 3, SYN_BRANCH_ID),
    ]
    conn.executemany(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, branch_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        coa_cats,
    )
    coas = [
        ("COA-AP-SYN", "Hutang Usaha Sintetik", 2, 1, 1, SYN_BRANCH_ID),
        ("COA-PPN-IN-SYN", "PPN Masukan Sintetik", 1, 1, 1, SYN_BRANCH_ID),
        ("COA-INV-SYN", "Persediaan Sintetik", 1, 1, 1, SYN_BRANCH_ID),
        ("COA-HPP-SYN", "HPP Material Sintetik", 3, 1, 1, SYN_BRANCH_ID),
    ]
    conn.executemany(
        "INSERT INTO coa(kode, nama, category_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, ?, ?, ?)",
        coas,
    )

    # Vendors sintetik
    conn.execute(
        "INSERT INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES (?, ?, 1, 1, ?)",
        ("VND-SYN-A", "Pemasok Sintetik Alpha", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES (?, ?, 1, 1, ?)",
        ("VND-SYN-B", "Pemasok Sintetik Beta", SYN_BRANCH_ID),
    )

    # Cost center sintetik
    conn.execute(
        "INSERT INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES (?, ?, 'Aktif', 1, ?)",
        ("CC-SYN-01", "Proyek Sintetik Satu", SYN_BRANCH_ID),
    )

    # Inventory category, location, items sintetik
    conn.execute(
        "INSERT INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) VALUES (?, ?, ?, ?, 1, ?)",
        ("ICAT-SYN", "Kategori Material Uji", "COA-INV-SYN", "COA-HPP-SYN", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_locations(kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, 'GUDANG_UTAMA', 1, ?)",
        ("LOC-SYN-1", "Gudang Sintetik 1", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_locations(kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, 'GUDANG_UTAMA', 1, ?)",
        ("LOC-SYN-2", "Gudang Sintetik 2", SYN_OTHER_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'UNIT', 1, ?)",
        ("ITM-SYN-A", "Material Uji Alpha", "ICAT-SYN", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'UNIT', 1, ?)",
        ("ITM-SYN-B", "Material Uji Beta", "ICAT-SYN", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'JASA', ?, 'LS', 1, ?)",
        ("ITM-SYN-JASA", "Jasa Uji Gamma", "ICAT-SYN", SYN_BRANCH_ID),
    )

    # Tax jenis & tax rate PPN 11% sintetik
    conn.execute(
        "INSERT INTO tax_jenis(kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PPN', 'PPN Masukan', 1, 1, 'COA-PPN-IN-SYN')"
    )
    conn.execute(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) VALUES (?, ?, 'PPN', 1100, 'COA-PPN-IN-SYN', '2025-01-01', 1, ?)",
        ("TAX-PPN-11", "PPN 11% Sintetik", SYN_BRANCH_ID),
    )

    # RAB APPROVED sintetik untuk pengujian get_variance_report
    conn.execute(
        "INSERT INTO rab_satuan(id, kode, nama, is_active, created_by, branch_id) VALUES (1, 'UNIT', 'Unit', 1, 1, ?)",
        (SYN_BRANCH_ID,),
    )
    conn.execute(
        "INSERT INTO rab_project(kode, nama_proyek, cost_center, status, created_by, branch_id) VALUES (?, ?, ?, 'ACTIVE', 1, ?)",
        ("PRJ-SYN-01", "Proyek RAB Sintetik", "CC-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_version(kode, project_kode, nomor_versi, label, status, total_rab, created_by, is_active, branch_id) VALUES (?, ?, 1, 'V1', 'APPROVED', 100000000, 1, 1, ?)",
        ("RV-SYN-01", "PRJ-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_fase(kode, version_kode, nama, urutan, subtotal, created_by, branch_id) VALUES (?, ?, 'Fase Uji', 1, 100000000, 1, ?)",
        ("RF-SYN-01", "RV-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_kelompok(kode, fase_kode, nama, urutan, subtotal, created_by, is_active, branch_id) VALUES (?, ?, 'Kelompok Uji', 1, 100000000, 1, 1, ?)",
        ("RKEL-SYN-01", "RF-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_item(kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, mode_biaya, total_harga, created_by, branch_id) VALUES (?, ?, 'Pekerjaan Uji', 1, 1, 100000000, 'BAHAN', 100000000, 1, ?)",
        ("RBIT-SYN-01", "RKEL-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_komponen(kode, item_kode, tipe, uraian, inv_item_kode, satuan_id, koefisien, harga_satuan, total, created_by, branch_id) VALUES (?, ?, 'BAHAN', 'Komponen Bahan Uji', 'ITM-SYN-A', 1, 1, 100000000, 100000000, 1, ?)",
        ("RKOMP-SYN-01", "RBIT-SYN-01", SYN_BRANCH_ID),
    )

    conn.commit()
    conn.close()


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3b_isolated.db"
    _build_empty_ddl_db(str(db_file))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    db_adapter.invalidate_schema_cache()
    yield str(db_file)
    db_adapter.invalidate_schema_cache()


def _create_po(lines, vendor_kode="VND-SYN-A", cost_center=None):
    payload = PurchaseOrderPayload(
        tanggal=SYN_DATE,
        tanggal_jatuh=SYN_DATE,
        vendor_kode=vendor_kode,
        cost_center=cost_center,
        keterangan="PO Uji Wave 3B",
        lines=lines,
    )
    res = create_purchase_order(payload=payload, idempotency_key=None, user=SYN_USER)
    return res["kode"]


def _create_inv(po_kode, lines, no_invoice="", vendor_kode="VND-SYN-A", cost_center=None, location_kode="LOC-SYN-1"):
    body = InvoiceBody(
        no_invoice=no_invoice,
        tanggal=SYN_DATE,
        tanggal_jatuh=SYN_DATE,
        vendor_kode=vendor_kode,
        cost_center=cost_center,
        location_kode=location_kode,
        po_kode=po_kode,
        keterangan="Faktur Uji Wave 3B",
        lines=lines,
    )
    return create_invoice(b=body, idempotency_key=None, user=SYN_USER)


# 1. P2P-02A-01: Preview & Print PDF PO untuk seluruh status (DRAFT, OUTSTANDING, PARTIAL, CLOSED, VOID)
def test_p2p_02a_01_preview_and_print_po_pdf_all_statuses(isolated_db):
    po_kode = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material A",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=10.0,
            satuan="UNIT",
        )
    ])

    # DRAFT: preview & print
    prev_draft = preview_po_pdf(po_kode)
    assert prev_draft.status_code == 200
    assert prev_draft.body.startswith(b"%PDF")

    with db_adapter.db() as c:
        cnt_before = c.execute("SELECT print_count FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert cnt_before == 0

    prt_draft = print_po_pdf(po_kode, user=SYN_USER)
    assert prt_draft.status_code == 200
    assert prt_draft.body.startswith(b"%PDF")

    with db_adapter.db() as c:
        cnt_after_1 = c.execute("SELECT print_count FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert cnt_after_1 == 1

    # OUTSTANDING
    post_purchase_order(po_kode, user=SYN_USER)
    prev_out = preview_po_pdf(po_kode)
    assert prev_out.body.startswith(b"%PDF")
    prt_out = print_po_pdf(po_kode, user=SYN_USER)
    assert prt_out.body.startswith(b"%PDF")

    # PARTIAL (faktur 4 unit)
    _create_inv(po_kode, [
        InvoiceLineBody(
            nominal=Decimal("400000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=4.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        st_partial = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert st_partial == "PARTIAL"
    assert preview_po_pdf(po_kode).body.startswith(b"%PDF")
    assert print_po_pdf(po_kode, user=SYN_USER).body.startswith(b"%PDF")

    # CLOSED (faktur sisa 6 unit)
    _create_inv(po_kode, [
        InvoiceLineBody(
            nominal=Decimal("600000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=6.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        st_closed = c.execute("SELECT status, print_count FROM purchase_orders WHERE kode=?", (po_kode,)).fetchone()
    assert st_closed["status"] == "CLOSED"
    assert preview_po_pdf(po_kode).body.startswith(b"%PDF")
    assert print_po_pdf(po_kode, user=SYN_USER).body.startswith(b"%PDF")

    with db_adapter.db() as c:
        final_cnt = c.execute("SELECT print_count FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
        log_cnt = c.execute("SELECT COUNT(*) FROM document_print_log WHERE document_kode=?", (po_kode,)).scalar()
    assert final_cnt == 4
    assert log_cnt == 4

    # VOID
    po_void = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material Void",
            harga=Decimal("50000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=1.0,
            satuan="UNIT",
        )
    ])
    post_purchase_order(po_void, user=SYN_USER)
    void_purchase_order(po_void, user=SYN_USER)
    assert preview_po_pdf(po_void).body.startswith(b"%PDF")
    assert print_po_pdf(po_void, user=SYN_USER).body.startswith(b"%PDF")


# 2. P2P-02A-03: Status OUTSTANDING vs OPEN setelah void invoice & filter list_purchase_orders
def test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void(isolated_db):
    po_kode = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material Siklus",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=5.0,
            satuan="UNIT",
        )
    ])
    post_purchase_order(po_kode, user=SYN_USER)

    inv_res = _create_inv(po_kode, [
        InvoiceLineBody(
            nominal=Decimal("200000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=2.0,
            satuan="UNIT",
        )
    ])
    inv_kode = inv_res["kode"]

    with db_adapter.db() as c:
        assert c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_kode,)).scalar() == "PARTIAL"

    void_purchase_invoice(inv_kode, user=SYN_USER)

    with db_adapter.db() as c:
        st_after_void = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert st_after_void == "OUTSTANDING"

    outstanding_list = list_purchase_orders(status="OUTSTANDING")
    assert any(r["kode"] == po_kode for r in outstanding_list)

    # Kompatibilitas data legacy berstatus 'OPEN'
    assert "OPEN" in PO_MATCHABLE_STATUSES
    legacy_po = _create_po([
        PurchaseOrderLineModel(
            keterangan="Legacy OPEN",
            harga=Decimal("50000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=1.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        c.execute("UPDATE purchase_orders SET status='OPEN' WHERE kode=?", (legacy_po,))
        po_dict = validate_po_link(c, legacy_po, SYN_BRANCH_ID)
        assert po_dict["status"] == "OPEN"

    outstanding_with_legacy = list_purchase_orders(status="OUTSTANDING")
    assert any(r["kode"] == legacy_po for r in outstanding_with_legacy)


# 3. P2P-02A-05: Matching PO vs DPP (total_before_tax), konsistensi item qty, dan isolasi cabang
def test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation(isolated_db):
    # A. Jebakan PPN 11%: DPP = 950.000 < PO 1.000.000, tapi gross + PPN = 1.054.500 >= 1.000.000
    po_ppn = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material PPN",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=10.0,
            satuan="UNIT",
        )
    ])
    post_purchase_order(po_ppn, user=SYN_USER)

    _create_inv(po_ppn, [
        InvoiceLineBody(
            nominal=Decimal("950000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=9.5,
            satuan="UNIT",
            taxes=["TAX-PPN-11"],
        )
    ])
    with db_adapter.db() as c:
        cons = get_po_consumption(c, po_ppn)
        st = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_ppn,)).scalar()
    assert cons["total_po"] == 100_000_000
    assert cons["total_ditagih"] == 95_000_000  # DPP murni, bukan 105.450.000
    assert st == "PARTIAL"

    # B. Multi-item PO: Item A ditagih 2x harga (DPP = total PO), Item B belum ditagih -> tetap PARTIAL
    po_multi = _create_po([
        PurchaseOrderLineModel(
            keterangan="Item A",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=1.0,
            satuan="UNIT",
        ),
        PurchaseOrderLineModel(
            keterangan="Item B",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-B",
            qty=1.0,
            satuan="UNIT",
        ),
    ])
    post_purchase_order(po_multi, user=SYN_USER)
    _create_inv(po_multi, [
        InvoiceLineBody(
            nominal=Decimal("200000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=1.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        st_multi = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_multi,)).scalar()
    assert st_multi == "PARTIAL"

    # Setelah Item B ditagih -> baru CLOSED
    _create_inv(po_multi, [
        InvoiceLineBody(
            nominal=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-B",
            qty=1.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        st_multi_done = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_multi,)).scalar()
    assert st_multi_done == "CLOSED"

    # C. PO Non-item (tanpa inv_item_kode) ber-PPN: DPP 950.000 < 1.000.000, gross 1.054.500 >= 1.000.000 -> PARTIAL
    po_nonitem = _create_po([
        PurchaseOrderLineModel(
            keterangan="Jasa Non-Item",
            harga=Decimal("1000000.00"),
            inv_item_kode=None,
            qty=1.0,
            satuan="LS",
        )
    ])
    post_purchase_order(po_nonitem, user=SYN_USER)
    with db_adapter.db() as c:
        c.execute(
            """INSERT INTO purchase_invoices
               (kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, po_kode, is_active, branch_id)
               VALUES (?, ?, 'VND-SYN-A', 95000000, 10450000, 105450000, 'OUTSTANDING', ?, 1, ?)""",
            ("PIN-SYN-NONITEM-1", SYN_DATE, po_nonitem, SYN_BRANCH_ID),
        )
        new_st = sync_po_status(c, po_nonitem)
    assert new_st == "PARTIAL"

    # D. Isolasi branch_id di get_po_consumption: faktur cabang lain tidak boleh masuk konsumsi PO ini
    with db_adapter.db() as c:
        c.execute(
            """INSERT INTO purchase_invoices
               (kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, po_kode, is_active, branch_id)
               VALUES (?, ?, 'VND-SYN-A', 5000000, 0, 5000000, 'OUTSTANDING', ?, 1, ?)""",
            ("PIN-OTHER-BR-1", SYN_DATE, po_ppn, SYN_OTHER_BRANCH_ID),
        )
        c.execute(
            """INSERT INTO purchase_invoice_lines
               (header_kode, id, coa_kode, nominal, inv_item_kode, qty, satuan, branch_id)
               VALUES (?, 1, 'COA-HPP-SYN', 5000000, 'ITM-SYN-A', 0.5, 'UNIT', ?)""",
            ("PIN-OTHER-BR-1", SYN_OTHER_BRANCH_ID),
        )
        cons_after = get_po_consumption(c, po_ppn)
    assert cons_after["total_ditagih"] == 95_000_000
    assert cons_after["items"]["ITM-SYN-A"]["qty_ditagih"] == pytest.approx(9.5)


# 4. P2P-02A-06: Presisi Decimal ROUND_HALF_UP identik di PO, PDF context, consumption, & variance report
def test_p2p_02a_06_decimal_round_half_up_precision(isolated_db):
    # Kasus 1: harga = 333.31 (33331 sen) * qty 1.5 = 49996.5 -> ROUND_HALF_UP = 49997 (float round() = 49996!)
    # Kasus 2: harga = 333.33 (33333 sen) * qty 1.5 = 49999.5 -> ROUND_HALF_UP = 50000 (int truncation = 49999!)
    # Total eksak per baris = 49997 + 50000 = 99997 sen
    po_kode = _create_po(
        [
            PurchaseOrderLineModel(
                keterangan="Baris Half-Even Trap",
                harga=Decimal("333.31"),
                inv_item_kode="ITM-SYN-A",
                qty=1.5,
                satuan="UNIT",
                cost_center="CC-SYN-01",
                rab_komponen_kode="RKOMP-SYN-01",
            ),
            PurchaseOrderLineModel(
                keterangan="Baris Truncation Trap",
                harga=Decimal("333.33"),
                inv_item_kode="ITM-SYN-B",
                qty=1.5,
                satuan="UNIT",
                cost_center="CC-SYN-01",
                rab_komponen_kode="RKOMP-SYN-01",
            ),
        ],
        cost_center="CC-SYN-01",
    )

    # Uji juga update_purchase_order pada kasus qty pecahan 3.333 * 100.05 (10005 sen * 3.333 = 33346.665 -> 33347)
    # lalu kembalikan ke pasangan uji 49997 + 50000 = 99997
    update_purchase_order(
        po_kode,
        PurchaseOrderPayload(
            tanggal=SYN_DATE,
            tanggal_jatuh=SYN_DATE,
            vendor_kode="VND-SYN-A",
            cost_center="CC-SYN-01",
            lines=[
                PurchaseOrderLineModel(
                    keterangan="Pecahan 3.333",
                    harga=Decimal("100.05"),
                    inv_item_kode="ITM-SYN-A",
                    qty=3.333,
                    satuan="UNIT",
                    cost_center="CC-SYN-01",
                    rab_komponen_kode="RKOMP-SYN-01",
                )
            ],
        ),
        user=SYN_USER,
    )
    with db_adapter.db() as c:
        upd_tot = c.execute("SELECT total FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert upd_tot == 33347

    # Kembalikan ke dua baris jebakan .5 sen untuk cek seluruh 4 titik secara serempak
    update_purchase_order(
        po_kode,
        PurchaseOrderPayload(
            tanggal=SYN_DATE,
            tanggal_jatuh=SYN_DATE,
            vendor_kode="VND-SYN-A",
            cost_center="CC-SYN-01",
            lines=[
                PurchaseOrderLineModel(
                    keterangan="Baris Half-Even Trap",
                    harga=Decimal("333.31"),
                    inv_item_kode="ITM-SYN-A",
                    qty=1.5,
                    satuan="UNIT",
                    cost_center="CC-SYN-01",
                    rab_komponen_kode="RKOMP-SYN-01",
                ),
                PurchaseOrderLineModel(
                    keterangan="Baris Truncation Trap",
                    harga=Decimal("333.33"),
                    inv_item_kode="ITM-SYN-B",
                    qty=1.5,
                    satuan="UNIT",
                    cost_center="CC-SYN-01",
                    rab_komponen_kode="RKOMP-SYN-01",
                ),
            ],
        ),
        user=SYN_USER,
    )
    post_purchase_order(po_kode, user=SYN_USER)

    with db_adapter.db() as c:
        po_total = c.execute("SELECT total FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
        ctx = _po_voucher_context(c, SYN_BRANCH_ID, po_kode)
        cons = get_po_consumption(c, po_kode)
        var = get_variance_report(c, "PRJ-SYN-01")

    assert po_total == 99997
    assert ctx["rows"][0]["total"] == 49997
    assert ctx["rows"][1]["total"] == 50000
    assert ctx["total_sen"] == 99997
    assert cons["items"]["ITM-SYN-A"]["nilai_po"] == 49997
    assert cons["items"]["ITM-SYN-B"]["nilai_po"] == 50000
    assert cons["total_po"] == 99997
    assert var["components"][0]["komitmen_po"] == 99997


# 5. P2P-02A-08: Guard vendor_kode pada validate_po_link (fail-closed + kompatibel mundur)
def test_p2p_02a_08_validate_po_link_vendor_guard(isolated_db):
    po_kode = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material Vendor A",
            harga=Decimal("75000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=2.0,
            satuan="UNIT",
        )
    ], vendor_kode="VND-SYN-A")
    post_purchase_order(po_kode, user=SYN_USER)

    with db_adapter.db() as c:
        # Pemanggil lama tanpa argumen vendor_kode tetap kompatibel mundur
        po_compat = validate_po_link(c, po_kode, SYN_BRANCH_ID)
        assert po_compat["kode"] == po_kode
        assert po_compat["vendor_kode"] == "VND-SYN-A"

        # Vendor cocok -> lolos
        po_match = validate_po_link(c, po_kode, SYN_BRANCH_ID, vendor_kode="VND-SYN-A")
        assert po_match["kode"] == po_kode

        # Vendor berbeda -> wajib ditolak ValueError (fail-closed)
        with pytest.raises(ValueError, match="vendor"):
            validate_po_link(c, po_kode, SYN_BRANCH_ID, vendor_kode="VND-SYN-B")
```

---

## 3. OUTPUT MENTAH UTUH `pytest`

### A. Foto Sebelum (Baseline Gagal)
Perintah:
```powershell
py -m pytest tests/test_wave3b_po_and_match_integrity.py -v
```
Output mentah:
```text
Command exited with code 1.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_01_preview_and_print_po_pdf_all_statuses FAILED [ 20%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void FAILED [ 40%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation FAILED [ 60%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_06_decimal_round_half_up_precision FAILED [ 80%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_08_validate_po_link_vendor_guard FAILED [100%]

================================== FAILURES ===================================
____________ test_p2p_02a_01_preview_and_print_po_pdf_all_statuses ____________

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-345\\test_p2p_02a_01_preview_and_pr0\\wave3b_isolated.db'

    def test_p2p_02a_01_preview_and_print_po_pdf_all_statuses(isolated_db):
        po_kode = _create_po([
            PurchaseOrderLineModel(
                keterangan="Material A",
                harga=Decimal("100000.00"),
                inv_item_kode="ITM-SYN-A",
                qty=10.0,
                satuan="UNIT",
            )
        ])
    
        # DRAFT: preview & print
        prev_draft = preview_po_pdf(po_kode)
        assert prev_draft.status_code == 200
        assert prev_draft.body.startswith(b"%PDF")
    
        with db_adapter.db() as c:
            cnt_before = c.execute("SELECT print_count FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
        assert cnt_before == 0
    
>       prt_draft = print_po_pdf(po_kode, user=SYN_USER)

tests\test_wave3b_po_and_match_integrity.py:264: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

kode = 'POX-2611-0001', user = {'role': 'admin', 'username': 'tester_w3b'}

    @router.post("/purchase/orders/{kode}/po-print")
    def print_po_pdf(kode: str, user: dict = Depends(get_current_user)):
        with db() as c:
            branch_id = get_current_branch_id(c)
            context = _po_voucher_context(c, branch_id, kode)
            context["generated_by"] = user["username"]
    
>           rendered = render_and_record_document(
                c,
                source_table="purchase_orders",
                doc_id=kode,
                branch_id=branch_id,
                user_id=user["username"],
                context=context,
                output_format="PDF"
            )
E           TypeError: render_and_record_document() got an unexpected keyword argument 'doc_id'

routes\purchase_order_api.py:400: TypeError
------------------------------ Captured log call ------------------------------
WARNING  weasyprint:__init__.py:188 Ignored `inset: 38% 0 auto` at 5:35, unknown property.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py", line 400, in print_po_pdf
    rendered = render_and_record_document(
        c,
    ...<5 lines>...
        output_format="PDF"
    )
TypeError: render_and_record_document() got an unexpected keyword argument 'doc_id'
______ test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void _______

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-345\\test_p2p_02a_03_sync_po_status0\\wave3b_isolated.db'

    def test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void(isolated_db):
        po_kode = _create_po([
            PurchaseOrderLineModel(
                keterangan="Material Siklus",
                harga=Decimal("100000.00"),
                inv_item_kode="ITM-SYN-A",
                qty=5.0,
                satuan="UNIT",
            )
        ])
        post_purchase_order(po_kode, user=SYN_USER)
    
        inv_res = _create_inv(po_kode, [
            InvoiceLineBody(
                nominal=Decimal("200000.00"),
                inv_item_kode="ITM-SYN-A",
                qty=2.0,
                satuan="UNIT",
            )
        ])
        inv_kode = inv_res["kode"]
    
        with db_adapter.db() as c:
            assert c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_kode,)).scalar() == "PARTIAL"
    
        void_purchase_invoice(inv_kode, user=SYN_USER)
    
        with db_adapter.db() as c:
            st_after_void = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
>       assert st_after_void == "OUTSTANDING"
E       AssertionError: assert 'OPEN' == 'OUTSTANDING'
E         
E         - OUTSTANDING
E         + OPEN

tests\test_wave3b_po_and_match_integrity.py:361: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'COA-INV-SYN' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA 'COA-AP-SYN' (Liabilitas Sintetik) normal balance KREDIT, tapi diisi DEBIT.
___________ test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation ___________

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-345\\test_p2p_02a_05_matching_po_vs0\\wave3b_isolated.db'

    def test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation(isolated_db):
        # A. Jebakan PPN 11%: DPP = 950.000 < PO 1.000.000, tapi gross + PPN = 1.054.500 >= 1.000.000
        po_ppn = _create_po([
            PurchaseOrderLineModel(
                keterangan="Material PPN",
                harga=Decimal("100000.00"),
                inv_item_kode="ITM-SYN-A",
                qty=10.0,
                satuan="UNIT",
            )
        ])
        post_purchase_order(po_ppn, user=SYN_USER)
    
        _create_inv(po_ppn, [
            InvoiceLineBody(
                nominal=Decimal("950000.00"),
                inv_item_kode="ITM-SYN-A",
                qty=9.5,
                satuan="UNIT",
                taxes=["TAX-PPN-11"],
            )
        ])
        with db_adapter.db() as c:
            cons = get_po_consumption(c, po_ppn)
            st = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_ppn,)).scalar()
        assert cons["total_po"] == 100_000_000
>       assert cons["total_ditagih"] == 95_000_000  # DPP murni, bukan 105.450.000
E       assert 105450000 == 95000000

tests\test_wave3b_po_and_match_integrity.py:413: AssertionError
_______________ test_p2p_02a_06_decimal_round_half_up_precision _______________

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-345\\test_p2p_02a_06_decimal_round_0\\wave3b_isolated.db'

    def test_p2p_02a_06_decimal_round_half_up_precision(isolated_db):
        # Kasus 1: harga = 333.31 (33331 sen) * qty 1.5 = 49996.5 -> ROUND_HALF_UP = 49997 (float round() = 49996!)
        # Kasus 2: harga = 333.33 (33333 sen) * qty 1.5 = 49999.5 -> ROUND_HALF_UP = 50000 (int truncation = 49999!)
        # Total eksak per baris = 49997 + 50000 = 99997 sen
        po_kode = _create_po(
            [
                PurchaseOrderLineModel(
                    keterangan="Baris Half-Even Trap",
                    harga=Decimal("333.31"),
                    inv_item_kode="ITM-SYN-A",
                    qty=1.5,
                    satuan="UNIT",
                    cost_center="CC-SYN-01",
                    rab_komponen_kode="RKOMP-SYN-01",
                ),
                PurchaseOrderLineModel(
                    keterangan="Baris Truncation Trap",
                    harga=Decimal("333.33"),
                    inv_item_kode="ITM-SYN-B",
                    qty=1.5,
                    satuan="UNIT",
                    cost_center="CC-SYN-01",
                    rab_komponen_kode="RKOMP-SYN-01",
                ),
            ],
            cost_center="CC-SYN-01",
        )
    
        # Uji juga update_purchase_order pada kasus qty pecahan 3.333 * 100.05 (10005 sen * 3.333 = 33346.665 -> 33347)
        # lalu kembalikan ke pasangan uji 49997 + 50000 = 99997
        update_purchase_order(
            po_kode,
            PurchaseOrderPayload(
                tanggal=SYN_DATE,
                tanggal_jatuh=SYN_DATE,
                vendor_kode="VND-SYN-A",
                cost_center="CC-SYN-01",
                lines=[
                    PurchaseOrderLineModel(
                        keterangan="Pecahan 3.333",
                        harga=Decimal("100.05"),
                        inv_item_kode="ITM-SYN-A",
                        qty=3.333,
                        satuan="UNIT",
                        cost_center="CC-SYN-01",
                        rab_komponen_kode="RKOMP-SYN-01",
                    )
                ],
            ),
            user=SYN_USER,
        )
        with db_adapter.db() as c:
            upd_tot = c.execute("SELECT total FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
        assert upd_tot == 33347
    
        # Kembalikan ke dua baris jebakan .5 sen untuk cek seluruh 4 titik secara serempak
        update_purchase_order(
            po_kode,
            PurchaseOrderPayload(
                tanggal=SYN_DATE,
                tanggal_jatuh=SYN_DATE,
                vendor_kode="VND-SYN-A",
                cost_center="CC-SYN-01",
                lines=[
                    PurchaseOrderLineModel(
                        keterangan="Baris Half-Even Trap",
                        harga=Decimal("333.31"),
                        inv_item_kode="ITM-SYN-A",
                        qty=1.5,
                        satuan="UNIT",
                        cost_center="CC-SYN-01",
                        rab_komponen_kode="RKOMP-SYN-01",
                    ),
                    PurchaseOrderLineModel(
                        keterangan="Baris Truncation Trap",
                        harga=Decimal("333.33"),
                        inv_item_kode="ITM-SYN-B",
                        qty=1.5,
                        satuan="UNIT",
                        cost_center="CC-SYN-01",
                        rab_komponen_kode="RKOMP-SYN-01",
                    ),
                ],
            ),
            user=SYN_USER,
        )
        post_purchase_order(po_kode, user=SYN_USER)
    
        with db_adapter.db() as c:
            po_total = c.execute("SELECT total FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
            ctx = _po_voucher_context(c, SYN_BRANCH_ID, po_kode)
            cons = get_po_consumption(c, po_kode)
            var = get_variance_report(c, "PRJ-SYN-01")
    
>       assert po_total == 99997
E       assert 99996 == 99997

tests\test_wave3b_po_and_match_integrity.py:594: AssertionError
________________ test_p2p_02a_08_validate_po_link_vendor_guard ________________

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-345\\test_p2p_02a_08_validate_po_li0\\wave3b_isolated.db'

    def test_p2p_02a_08_validate_po_link_vendor_guard(isolated_db):
        po_kode = _create_po([
            PurchaseOrderLineModel(
                keterangan="Material Vendor A",
                harga=Decimal("75000.00"),
                inv_item_kode="ITM-SYN-A",
                qty=2.0,
                satuan="UNIT",
            )
        ], vendor_kode="VND-SYN-A")
        post_purchase_order(po_kode, user=SYN_USER)
    
        with db_adapter.db() as c:
            # Pemanggil lama tanpa argumen vendor_kode tetap kompatibel mundur
            po_compat = validate_po_link(c, po_kode, SYN_BRANCH_ID)
            assert po_compat["kode"] == po_kode
>           assert po_compat["vendor_kode"] == "VND-SYN-A"
E           KeyError: 'vendor_kode'

tests\test_wave3b_po_and_match_integrity.py:621: KeyError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave3b_po_and_match_integrity.py", line 621, in test_p2p_02a_08_validate_po_link_vendor_guard
    assert po_compat["vendor_kode"] == "VND-SYN-A"
KeyError: 'vendor_kode'
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_01_preview_and_print_po_pdf_all_statuses
FAILED tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void
FAILED tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation
FAILED tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_06_decimal_round_half_up_precision
FAILED tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_08_validate_po_link_vendor_guard
====================== 5 failed, 1074 warnings in 13.88s ======================
```

### B. Foto Sesudah (Verifikasi Lolos)
Perintah:
```powershell
py -m pytest tests/test_wave3b_po_and_match_integrity.py -v
```
Output mentah:
```text
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_01_preview_and_print_po_pdf_all_statuses PASSED [ 20%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void PASSED [ 40%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation PASSED [ 60%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_06_decimal_round_half_up_precision PASSED [ 80%]
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_08_validate_po_link_vendor_guard PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_01_preview_and_print_po_pdf_all_statuses
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void
tests/test_wave3b_po_and_match_integrity.py::test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 5 passed, 1075 warnings in 13.39s ======================
```
