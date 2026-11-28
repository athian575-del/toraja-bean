# routes/customer_dp_print_api.py
# [WS-4 UI — 2026-09-07] Kwitansi Uang Muka Pelanggan (preview + cetak resmi).
# ── LATAR ────────────────────────────────────────────────────────────────────
# Modul Customer DP (routes/customer_dp_api.py) belum memiliki bukti cetak.
# UI baru (CustomerDownPaymentsPage) membutuhkan kwitansi agar penerimaan
# uang muka proyek via transfer bank punya dokumen resmi — selaras
# PANDUAN_PENCATATAN_PENDAPATAN_RETENSI_owner.md (bukti penerimaan yang sah).
# Pola dicerminkan dari kwitansi pelunasan penjualan di report_pdf_api.py
# (file FROZEN — tidak dimodifikasi, hanya ditiru polanya).
# Catatan guard: kwitansi DP TIDAK mewajikan alokasi == nominal (DP boleh
# belum dialokasikan saat kwitansi terbit) — berbeda dari kwitansi pelunasan.
# ─────────────────────────────────────────────────────────────────────────────

import json
import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from core.auth import get_current_user
from core.db_adapter import db, row, rows
from core.money import from_sen
from core.pdf_generator import render_business_document
from core.settings import get_current_branch_id
from core.time_helper import get_current_time_str

router = APIRouter(tags=["customer_dp_print"])

_DP_RECEIPT_TYPE = "OFFICIAL_DP_RECEIPT"


def _dp_receipt_context(c, kode: str, generated_by: str = "") -> dict:
    """Bangun konteks kwitansi uang muka pelanggan dari payment_in_header (anchor_1='DP')."""
    pmt = row(c.execute(
        """SELECT p.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
                  b.telp as branch_telp, b.hp as branch_hp, cust.nama as customer_nama
           FROM payment_in_header p
           JOIN branches b ON p.branch_id = b.branch_id
           LEFT JOIN customers cust ON p.customer_kode = cust.kode
           WHERE p.kode = ? AND p.anchor_1 = 'DP'""", (kode,)
    ).fetchone())

    if not pmt:
        raise HTTPException(404, "Kwitansi uang muka tidak ditemukan")

    # Branch isolation: dokumen milik cabang lain tidak boleh dirender dari node ini
    if int(pmt.get("branch_id") or 0) != get_current_branch_id(c):
        raise HTTPException(404, "Kwitansi uang muka tidak ditemukan")

    status_val = (pmt.get("status") or "POSTED").upper()
    dp_state = (pmt.get("anchor_2") or "").upper()

    if status_val == "VOID":
        raise HTTPException(
            409,
            "Uang muka berstatus VOID; dokumen yang telah dibatalkan tidak dapat dicetak.",
        )

    is_proforma = (status_val == "DRAFT" or dp_state == "WAITING_PAYMENT")

    branch_ctx = {
        "name": pmt["branch_nama"],
        "address": "\n".join(v for v in (pmt.get("branch_alamat"), pmt.get("branch_kota")) if v),
        "contact": " / ".join(v for v in (pmt.get("branch_telp"), pmt.get("branch_hp")) if v),
    }

    total_sen = int(pmt.get("nominal_total") or 0)

    # Alokasi yang sudah dilakukan (boleh kosong — DP belum dialokasikan)
    allocs = rows(c.execute(
        """SELECT pl.*, 
                  COALESCE(si.tanggal, kw.tanggal) as inv_tanggal,
                  COALESCE(pl.sales_invoice_kode, pl.link_01) as doc_kode
           FROM payment_in_lines pl
           LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
           LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
           WHERE pl.header_kode = ? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
             AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
             AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')
           ORDER BY pl.id""", (kode,)
    ).fetchall())

    printable_rows = []
    if allocs:
        for n, a in enumerate(allocs, 1):
            r = row(a)
            printable_rows.append({
                "no": n,
                "invoice": r.get("doc_kode") or r.get("sales_invoice_kode") or "-",
                "keterangan": r.get("keterangan") or "Alokasi uang muka ke faktur",
                "nominal": int(r.get("nominal_alokasi") or 0),
            })
    else:
        printable_rows.append({
            "no": 1,
            "invoice": "-",
            "keterangan": "Tagihan permintaan uang muka pelanggan" if is_proforma else "Uang muka pelanggan — belum dialokasikan ke faktur",
            "nominal": total_sen,
        })

    applied_sen = sum(int(r["nominal"]) for r in printable_rows) if allocs else 0
    sisa_sen = max(0, total_sen - applied_sen)

    # Parse link_02 metadata DP
    link_02_raw = pmt.get("link_02") or "{}"
    try:
        dp_meta = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
    except Exception:
        dp_meta = {}

    dpp_sen = int(dp_meta.get("dpp_sen") or total_sen)
    ppn_sen = int(dp_meta.get("ppn_sen") or 0)
    potongan_pph_sen = int(dp_meta.get("potongan_pph_sen") or 0)
    pph_jenis = dp_meta.get("pph_jenis") or ""
    no_bupot = dp_meta.get("no_bukti_potong") or ""

    metadata = [
        {"label": "Klien / Pelanggan" if is_proforma else "Diterima dari", "value": f"{pmt.get('customer_kode') or ''} - {pmt.get('customer_nama') or ''}".strip(" -")},
        {"label": "Metode Pembayaran", "value": pmt.get("payment_method_kode") or "-"},
        {"label": "Rekening Bank Tujuan" if is_proforma else "Rekening Bank", "value": pmt.get("bank_account_kode") or "-"},
        {"label": "Status Dokumen", "value": "BELUM DITERIMA (MENUNGGU TRANSFER)" if is_proforma else "LUNAS / DITERIMA"},
    ]
    if pmt.get("no_ref_eksternal"):
        metadata.append({"label": "No. Referensi Transfer", "value": pmt.get("no_ref_eksternal")})
    if no_bupot:
        metadata.append({"label": "No. Bukti Potong PPh", "value": no_bupot})

    totals = []
    if ppn_sen > 0:
        totals.append({"label": "Dasar Pengenaan Pajak (DPP)", "value": dpp_sen, "kind": "money"})
        totals.append({"label": "PPN Keluaran", "value": ppn_sen, "kind": "money"})
    totals.append({"label": "Total Tagihan Uang Muka" if is_proforma else "Total Uang Muka (Gross)", "value": total_sen, "kind": "money"})
    if potongan_pph_sen > 0:
        totals.append({"label": f"Potongan {pph_jenis}" if pph_jenis else "Potongan PPh", "value": -potongan_pph_sen, "kind": "money"})
        totals.append({"label": "Total Kas/Bank Diterima (Net)", "value": total_sen - potongan_pph_sen, "kind": "money"})
    if not is_proforma:
        totals.append({"label": "Sisa Belum Dialokasikan", "value": sisa_sen, "kind": "money"})

    if is_proforma:
        signatures = [
            {"role": "Dibuat oleh", "name": pmt.get("created_by") or "Staf Keuangan"},
            {"role": "Menyetujui", "name": "Manager Keuangan"},
            {"role": "Penerima Tagihan", "name": pmt.get("customer_nama") or ""},
        ]
    else:
        signatures = [
            {"role": "Diterima oleh", "name": pmt.get("created_by") or "Kasir"},
            {"role": "Menyetor", "name": pmt.get("customer_nama") or ""},
            {"role": "Mengetahui", "name": ""},
        ]

    return {
        "branch": branch_ctx,
        "document": {
            "type": _DP_RECEIPT_TYPE,
            "title": "Surat Permintaan Uang Muka" if is_proforma else "Kwitansi Uang Muka Pelanggan",
            "subtitle": (
                "Proforma Down Payment / Permintaan Pembayaran (Menunggu Transfer)"
                if is_proforma
                else "Down Payment / Contract Liability (PSAK 72)"
            ),
            "number": pmt["kode"],
            "date": pmt["tanggal"],
            "status": "MENUNGGU PEMBAYARAN" if is_proforma else status_val,
            "metadata": metadata,
        },
        "columns": [
            {"key": "no", "label": "No", "width": "12mm", "align": "center"},
            {"key": "invoice", "label": "No. Faktur", "width": "35mm"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "nominal", "label": "Jumlah", "kind": "money", "align": "right", "width": "35mm"},
        ],
        "rows": printable_rows,
        "totals": totals,
        "total_sen": total_sen,
        "notes": pmt.get("keterangan") or "",
        "signatures": signatures,
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }


@router.get("/api/sales/down-payments/{dp_kode}/receipt-preview")
def preview_dp_receipt_pdf(
    dp_kode: str,
    output_format: str = Query("PDF"),
    user: dict = Depends(get_current_user),
):
    with db() as c:
        try:
            context = _dp_receipt_context(c, dp_kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", dp_kode).strip("-") or "dp-receipt"
            headers = {
                "Content-Disposition": f'inline; filename="DP-RCPT-{safe_kode}-PREVIEW{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")


@router.post("/api/sales/down-payments/{dp_kode}/receipt-print")
def print_dp_receipt_pdf(
    dp_kode: str,
    output_format: str = Query("PDF"),
    user: dict = Depends(get_current_user),
):
    from core.audit_service import render_and_record_document
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _dp_receipt_context(c, dp_kode, generated_by=user["username"])
            rendered, audit = render_and_record_document(
                c,
                source_table="payment_in_header",
                document_type=_DP_RECEIPT_TYPE,
                document_kode=dp_kode,
                branch_id=branch_id,
                printed_by=user["username"],
                output_format=output_format,
                metadata={"status": context["document"]["status"]},
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", dp_kode).strip("-") or "dp-receipt"
            headers = {
                "Content-Disposition": f'attachment; filename="DP-RCPT-{safe_kode}{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
                "X-Print-Copy-No": str(audit["copy_no"]),
                "X-Print-Kind": audit["print_kind"],
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")
