# [FULL FROZEN FILE] routes/purchase_report_api.py
# [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Pemisahan Pajak 3-Arah (PPN / PB1 / PPH) di Register Pembelian]
# [ORPHAN-FIX 2026-09-07] Register Faktur Pembelian — JSON + Excel.
# ── LATAR (audit FE→BE→Backend) ──────────────────────────────────────────────
# frontend-v2/src/api/purchase.js memanggil:
#   GET /api/purchase/reports/invoice-register        (JSON, PurchaseInvoicesPage L93)
#   GET /api/purchase/reports/invoice-register/excel  (tombol "Unduh Excel", L125)
# tapi kedua endpoint TIDAK ADA di backend — hanya /pdf-nya yang ada di
# routes/report_pdf_api.py. Karena routes/purchase_api.py dan
# routes/report_pdf_api.py berstatus FROZEN (00_SYSTEMATRIBUT/frozen_list.txt),
# endpoint baru ditempatkan di modul bebas-freeze ini; query-nya DICERMINKAN
# dari get_purchase_invoice_register_pdf agar konsisten (branch isolation,
# exclude VOID kecuali filter status eksplisit).
# Kontrak nominal: DB menyimpan INTEGER sen; response JSON dikonversi ke
# rupiah via from_sen. PPh tidak tersimpan di header faktur, sehingga
# didevrivasi dari identitas kontrak posting: total = DPP + PPN − PPh.
# ─────────────────────────────────────────────────────────────────────────────

from datetime import date
from typing import Optional

from fastapi import APIRouter, Query
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from core.db_adapter import db, row
from core.enums import TransactionStatus
from core.money import from_sen
from core.settings import get_current_branch_id
from core.utils.excel_helper import aw, buf_response, sd, sh

router = APIRouter(tags=["purchase-reports"])

# ==============================================================================
# [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# STATUS_LABELS = {
#     "OUTSTANDING": "Belum Lunas",
#     "PARTIAL": "Bayar Sebagian",
#     "LUNAS": "Lunas",
#     "PAID": "Lunas",
#     "VOID": "Void",
# }
# ==============================================================================


def resolve_invoice_tax_breakdown(
    dpp_sen: int,
    total_tax_hdr: int,
    total_sen: int,
    tax_row_count: int,
    ppn_sen: int,
    pb1_sen: int,
    pph_sen: int,
) -> tuple[int, int, int]:
    """Pisahkan (PPN, PB1, PPh) secara eksak dari baris pajak, dengan fallback deterministik data legacy."""
    if tax_row_count > 0:
        return ppn_sen, pb1_sen, pph_sen
    if total_tax_hdr > 0:
        if dpp_sen + total_tax_hdr == total_sen:
            return total_tax_hdr, 0, 0
        if dpp_sen - total_tax_hdr == total_sen:
            return 0, 0, total_tax_hdr
        diff_sen = total_sen - dpp_sen
        if (total_tax_hdr + diff_sen) % 2 == 0:
            est_ppn = (total_tax_hdr + diff_sen) // 2
            est_pph = (total_tax_hdr - diff_sen) // 2
            if est_ppn >= 0 and est_pph >= 0 and (est_ppn + est_pph == total_tax_hdr):
                return est_ppn, 0, est_pph
        return max(0, diff_sen), 0, max(0, -diff_sen)
    return 0, 0, 0


def resolve_invoice_tax_split(
    dpp_sen: int,
    total_tax_hdr: int,
    total_sen: int,
    tax_row_count: int,
    ppn_sen: int,
    pph_sen: int,
) -> tuple[int, int]:
    """Wrapper kompatibel 2-tuple (PPN, PPh) untuk pemanggil eksisting."""
    r_ppn, _r_pb1, r_pph = resolve_invoice_tax_breakdown(
        dpp_sen=dpp_sen,
        total_tax_hdr=total_tax_hdr,
        total_sen=total_sen,
        tax_row_count=tax_row_count,
        ppn_sen=ppn_sen,
        pb1_sen=0,
        pph_sen=pph_sen,
    )
    return r_ppn, r_pph


# [OVERRIDE FROZEN FILE — TIKET T-02, 2026-11-19]
# Perbaikan pemisahan DPP neto, PPN, dan PPh berbasis purchase_invoice_line_taxes + tax_rates + tax_jenis.
def _load_purchase_register(c, start_date, end_date, vendor_kode=None, status=None, nota_fisik_status=None):
    """Kembalikan (rows, summary) register faktur pembelian dengan rincian PPN vs PPh eksak."""
    branch_id = get_current_branch_id(c)

    query = """
        SELECT p.tanggal, p.kode, p.vendor_kode, v.nama AS vendor_nama, p.status,
               COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen,
               p.total_tax, p.total,
               COALESCE(tx.tax_row_count, 0) AS tax_row_count,
               COALESCE(tx.ppn_sen, 0) AS ppn_sen,
               COALESCE(tx.pb1_sen, 0) AS pb1_sen,
               COALESCE(tx.pph_sen, 0) AS pph_sen,
               p.nota_fisik_status, p.nota_fisik_catatan
        FROM purchase_invoices p
        LEFT JOIN vendors v ON p.vendor_kode = v.kode
        LEFT JOIN (
            SELECT pil.header_kode,
                   SUM(pil.nominal - COALESCE(pil.nominal_diskon, 0)) AS net_dpp_sen
            FROM purchase_invoice_lines pil
            GROUP BY pil.header_kode
        ) ln ON ln.header_kode = p.kode
        LEFT JOIN (
            SELECT pilt.invoice_kode,
                   COUNT(*) AS tax_row_count,
                   COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN pilt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
                   COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PB1' THEN pilt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
                   COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN pilt.tax_nominal ELSE 0 END), 0) AS pph_sen
            FROM purchase_invoice_line_taxes pilt
            JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
            JOIN tax_jenis tj ON tj.kode = tr.jenis
            GROUP BY pilt.invoice_kode
        ) tx ON tx.invoice_kode = p.kode
        WHERE p.tanggal >= ? AND p.tanggal <= ? AND p.branch_id = ?
    """
    params = [start_date, end_date, branch_id]
    if vendor_kode:
        query += " AND p.vendor_kode = ?"
        params.append(vendor_kode)
    if status:
        query += " AND p.status = ?"
        params.append(status)
    else:
        query += " AND p.status <> 'VOID'"
    if nota_fisik_status:
        query += " AND p.nota_fisik_status = ?"
        params.append(nota_fisik_status)

    query += " ORDER BY p.tanggal ASC, p.kode ASC"

    rows_data = []
    sum_dpp = sum_ppn = sum_pb1 = sum_pph = sum_total = 0
    for rec in c.execute(query, params).fetchall():
        r = row(rec)
        dpp = int(r.get("dpp_sen") or 0)
        total = int(r.get("total") or 0)
        ppn, pb1, pph = resolve_invoice_tax_breakdown(
            dpp_sen=dpp,
            total_tax_hdr=int(r.get("total_tax") or 0),
            total_sen=total,
            tax_row_count=int(r.get("tax_row_count") or 0),
            ppn_sen=int(r.get("ppn_sen") or 0),
            pb1_sen=int(r.get("pb1_sen") or 0),
            pph_sen=int(r.get("pph_sen") or 0),
        )
        sum_dpp += dpp
        sum_ppn += ppn
        sum_pb1 += pb1
        sum_pph += pph
        sum_total += total
        rows_data.append({
            "tanggal": (r["tanggal"] or "")[:10],
            "kode": r["kode"],
            "vendor_kode": r.get("vendor_kode") or "",
            "vendor_nama": r.get("vendor_nama") or "-",
            "status": r.get("status") or "",
            # ==============================================================================
            # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # "status_label": STATUS_LABELS.get(r.get("status"), r.get("status") or ""),
            # ==============================================================================
            "status_label": TransactionStatus.get_indonesian_label(r.get("status")),
            "dpp": from_sen(dpp),
            "ppn": from_sen(ppn),
            "pb1": from_sen(pb1),
            "pph": from_sen(pph),
            "total": from_sen(total),
            "nota_fisik_status": r.get("nota_fisik_status") or "BELUM",
            "nota_fisik_catatan": r.get("nota_fisik_catatan") or "",
        })

    summary = {
        "dpp": from_sen(sum_dpp),
        "ppn": from_sen(sum_ppn),
        "pb1": from_sen(sum_pb1),
        "pph": from_sen(sum_pph),
        "total": from_sen(sum_total),
        "invoice_count": len(rows_data),
        "start_date": start_date,
        "end_date": end_date,
    }
    return rows_data, summary


@router.get("/api/purchase/reports/invoice-register")
def get_purchase_invoice_register(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    nota_fisik_status: Optional[str] = None,
):
    """Register faktur pembelian (JSON) — konsumen: PurchaseInvoicesPage.
    Kontrak FE: { rows: [{tanggal, kode, vendor_nama, vendor_kode, status, dpp, ppn, pph, total, nota_fisik_status, nota_fisik_catatan}],
                  dpp, ppn, pph, total, invoice_count }."""
    with db() as c:
        rows_data, summary = _load_purchase_register(c, start_date, end_date, vendor_kode, status, nota_fisik_status)
    return {"rows": rows_data, **summary}


def _purchase_register_excel(rows_data, summary):
    """Bangun workbook Excel register faktur pembelian (pola: _petty_cash_excel)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Register Faktur"
    ws["A1"] = "REGISTER FAKTUR PEMBELIAN"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "Periode"
    ws["B2"] = f"{summary['start_date']} s.d. {summary['end_date']}"
    ws["A3"] = "Vendor"
    ws["B3"] = "Semua Vendor"
    ws["A4"] = "Status"
    ws["B4"] = "Semua kecuali VOID"

    headers = ["Tanggal", "No. Faktur", "Vendor", "Status", "DPP", "PPN", "PB1", "PPh", "Total Tagihan"]
    sh(ws, 6, headers)
    row_number = 7
    for rec in rows_data:
        sd(ws, row_number, [
            date.fromisoformat(rec["tanggal"]), rec["kode"], rec["vendor_nama"],
            rec["status_label"], float(rec["dpp"]), float(rec["ppn"]),
            float(rec.get("pb1") or 0), float(rec["pph"]), float(rec["total"]),
        ], alt=row_number % 2 == 0)
        ws.cell(row_number, 1).number_format = "yyyy-mm-dd"
        for column in (5, 6, 7, 8, 9):
            ws.cell(row_number, column).number_format = "#,##0.00"
            ws.cell(row_number, column).alignment = Alignment(horizontal="right")
        row_number += 1

    total_row = row_number
    ws.cell(total_row, 4, "TOTAL").font = Font(bold=True)
    first_data_row = 7
    has_data = total_row > first_data_row
    for column, letter in ((5, "E"), (6, "F"), (7, "G"), (8, "H"), (9, "I")):
        ws.cell(total_row, column, f"=SUM({letter}{first_data_row}:{letter}{total_row - 1})" if has_data else 0)
        ws.cell(total_row, column).font = Font(bold=True)
        ws.cell(total_row, column).number_format = "#,##0.00"

    ws.freeze_panes = "A7"
    ws.auto_filter.ref = f"A6:I{max(first_data_row, total_row - 1)}"
    ws.print_title_rows = "1:6"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    aw(ws, cap=45)
    ws.merge_cells("A1:I1")
    return wb


@router.get("/api/purchase/reports/invoice-register/excel")
def get_purchase_invoice_register_excel(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    nota_fisik_status: Optional[str] = None,
):
    """Unduh register faktur pembelian sebagai Excel — konsumen: downloadPurchaseRegisterExcel."""
    with db() as c:
        rows_data, summary = _load_purchase_register(c, start_date, end_date, vendor_kode, status, nota_fisik_status)
    wb = _purchase_register_excel(rows_data, summary)
    return buf_response(wb, f"register_faktur_pembelian_{start_date}_{end_date}.xlsx")
