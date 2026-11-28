# [FULL FROZEN FILE]
# [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Pemisahan Pajak 3-Arah (PPN/PB1/PPH) & F-61 Tampilan Bruto/Diskon PDF]
# ── OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03 ─────────────────────────
# Otorisasi eksplisit: PEMILIK PROYEK (ratifikasi pasca-audit, lihat
# docs/sign_offs/2026-09-03_Purchase_Print_Tests_And_PDF_Contract_Cleanup.md)
# Commit pelaksana: 602c4cf (agent eksternal, direview & diratifikasi).
# Fungsi yang di-override & alasannya (semua bug produksi, didorong kontrak
# test tests/test_purchase_ap_voucher_register.py & test_purchase_disbursement_slip.py):
#   1. _purchase_invoice_voucher_context
#      - FIX crash HTTP 500: status mentah OUTSTANDING/PARTIAL/LUNAS dipetakan
#        ke status dokumen valid (POSTED) via journal_kode.
#      - FAIL-CLOSED: rekonsiliasi total vs rincian + pajak (faktur timpang -> 409).
#      - ISOLASI CABANG: filter pi.branch_id / pil.branch_id.
#   2. preview_ap_voucher_pdf / print_ap_voucher_pdf
#      - print menolak keras dokumen DRAFT (409 "belum diposting").
#   3. _purchase_payment_disbursement_context
#      - ISOLASI CABANG: filter p.branch_id (tutup kebocoran lintas cabang).
#   4. print_purchase_payment_disbursement_pdf
#      - FAIL-CLOSED draft (409), selaras dengan voucher.
# FILE INI TETAP FROZEN untuk semua fungsi lain. Modifikasi lebih lanjut
# tetap membutuhkan otorisasi eksplisit pemilik proyek.
# ───────────────────────────────────────────────────────────────────────────
from core.time_helper import get_current_time_str, get_current_date_str
import re
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Query, HTTPException, Response, Header, Depends
from core.auth import get_current_user
from pydantic import BaseModel

from core.db_adapter import db, row, rows
from core.enums import TransactionStatus
from core.settings import get_current_branch_id, get_head_branch_id
from core.money import from_sen, to_sen
from core.utils import iter_chunks
from core.inventory_valuation import inventory_stock_card, inventory_stock_value_rows
from core.pdf_generator import render_business_document
from gl_engine.reports import general_ledger, trial_balance
from gl_engine.statements import build_profit_loss, build_balance_sheet
from routes.reports_api import period_bounds, _load_petty_cash_register, _petty_cash_report_context
from routes.purchase_report_api import resolve_invoice_tax_split, resolve_invoice_tax_breakdown

_INVOICE_LINE_TAX_TABLES = frozenset({"purchase_invoice_line_taxes", "sales_invoice_line_taxes"})


def _resolve_single_invoice_tax_breakdown(
    c,
    tax_table: str,
    invoice_kode: str,
    dpp_sen: int,
    total_tax_hdr: int,
    total_sen: int,
) -> tuple[int, int, int]:
    """Ambil rincian (ppn_sen, pb1_sen, pph_sen) eksak untuk satu faktur dari tabel pajak baris."""
    if tax_table not in _INVOICE_LINE_TAX_TABLES:
        raise ValueError(f"Tabel pajak faktur tidak valid: {tax_table}")
    tax_rows = c.execute(
        f"""SELECT UPPER(COALESCE(tj.kode, '')) AS tax_jenis_kode,
                   COUNT(*) AS row_cnt,
                   COALESCE(SUM(t.tax_nominal), 0) AS total_sen
            FROM {tax_table} t
            JOIN tax_rates tr ON tr.kode = t.tax_rate_kode
            JOIN tax_jenis tj ON tj.kode = tr.jenis
            WHERE t.invoice_kode = ?
            GROUP BY UPPER(COALESCE(tj.kode, ''))""",
        (invoice_kode,),
    ).fetchall()
    tax_row_count = sum(int(r["row_cnt"] or 0) for r in tax_rows)
    raw_ppn_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPN")
    raw_pb1_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PB1")
    raw_pph_sen = sum(int(r["total_sen"] or 0) for r in tax_rows if r["tax_jenis_kode"] == "PPH")
    return resolve_invoice_tax_breakdown(
        dpp_sen=dpp_sen,
        total_tax_hdr=total_tax_hdr,
        total_sen=total_sen,
        tax_row_count=tax_row_count,
        ppn_sen=raw_ppn_sen,
        pb1_sen=raw_pb1_sen,
        pph_sen=raw_pph_sen,
    )

router = APIRouter(tags=["Reports PDF"])

def _get_branch_context(c, branch_id: int) -> dict:
    branch = c.execute(
        "SELECT nama,alamat,kota,telp,hp FROM branches WHERE branch_id=? AND is_active=1",
        (branch_id,),
    ).fetchone()
    if not branch:
        raise HTTPException(404, "Cabang aktif tidak ditemukan")
    return {
        "name": branch["nama"],
        "address": "\n".join(value for value in (branch["alamat"], branch["kota"]) if value),
        "contact": " / ".join(value for value in (branch["telp"], branch["hp"]) if value),
    }

def _to_sen(val) -> Optional[int]:
    """Convert Decimal/float from gl_engine back to minor integer units (sen) for PDF renderer"""
    if val is None or val == "":
        return None
    return to_sen(val)

@router.get("/api/reports/pdf/trial-balance")
def pdf_trial_balance(year: str = Query(...), month: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        start_date, end_date = period_bounds(year, month)
        tb_data = trial_balance(c, year=year, month=month, branch_id=branch_id)
        
        rows = []
        total_debit = 0
        total_kredit = 0
        for r in tb_data:
            debit_sen = _to_sen(r["debit"])
            kredit_sen = _to_sen(r["kredit"])
            total_debit += debit_sen
            total_kredit += kredit_sen
            rows.append({
                "kode": r["kode"],
                "nama": r["nama"],
                "debit": debit_sen,
                "kredit": kredit_sen,
            })

        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "TRIAL_BALANCE",
                "title": "Neraca Lajur (Trial Balance)",
                "number": f"TB-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
                ],
            },
            "columns": [
                {"key": "kode", "label": "Kode Akun", "width": "30mm"},
                {"key": "nama", "label": "Nama Akun"},
                {"key": "debit", "label": "Debit", "kind": "money", "align": "right", "width": "40mm"},
                {"key": "kredit", "label": "Kredit", "kind": "money", "align": "right", "width": "40mm"},
            ],
            "rows": rows,
            "totals": [
                {"label": "Total Debit", "value": total_debit, "kind": "money"},
                {"label": "Total Kredit", "value": total_kredit, "kind": "money"},
            ],
            "notes": "Neraca lajur menampilkan saldo akhir tiap akun pada periode berjalan.",
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"trial-balance-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.pdf"',
            "X-Renderer-Version": rendered.renderer_version,
        },
    )

@router.get("/api/reports/pdf/profit-loss")
def pdf_profit_loss(year: str = Query(...), month: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        clean_month = month if month and str(month).strip() else None
        start_date, end_date = period_bounds(year, clean_month)
        tb_data_raw = trial_balance(c, year=year, month=clean_month, branch_id=branch_id, exclude_closing=True)
        pl_data = build_profit_loss(tb_data_raw)
        
        rows = []
        for section_key, section_label in [
            ("pendapatan", "Pendapatan"), 
            ("hpp", "Harga Pokok Penjualan"), 
            ("beban_operasional", "Beban Operasional"),
            ("pendapatan_lain", "Pendapatan Lain-lain"),
            ("beban_lain", "Beban Lain-lain")
        ]:
            section = pl_data[section_key]
            if section["lines"] or section["total"]:
                rows.append({"kode": "", "nama": f"[{section_label}]", "saldo": None})
                for line in section["lines"]:
                    rows.append({
                        "kode": line["coa_kode"],
                        "nama": f"  {line['coa_nama']}",
                        "saldo": _to_sen(line["saldo"])
                    })
                rows.append({"kode": "", "nama": f"Total {section_label}", "saldo": _to_sen(section["total"])})
                rows.append({"kode": "", "nama": "", "saldo": None})
                
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "PROFIT_LOSS",
                "title": "Laporan Laba Rugi",
                "number": f"PL-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
                ],
            },
            "columns": [
                {"key": "kode", "label": "Kode Akun", "width": "30mm"},
                {"key": "nama", "label": "Keterangan"},
                {"key": "saldo", "label": "Saldo", "kind": "money", "align": "right", "width": "50mm"},
            ],
            "rows": rows,
            "totals": [
                {"label": "Laba Kotor", "value": _to_sen(pl_data["laba_kotor"]), "kind": "money"},
                {"label": "Laba Operasional", "value": _to_sen(pl_data["laba_bersih_operasional"]), "kind": "money"},
                {"label": "Laba Bersih", "value": _to_sen(pl_data["laba_bersih"]), "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"laba-rugi-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.pdf"',
        },
    )

@router.get("/api/reports/pdf/balance-sheet")
def pdf_balance_sheet(year: str = Query(...), month: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        start_date, end_date = period_bounds(year, month)
        tb_data_raw = trial_balance(c, year=year, month=month, branch_id=branch_id)
        bs_data = build_balance_sheet(tb_data_raw)
        
        rows = []
        
        # Aset
        rows.append({"kode": "", "nama": "[ASET]", "saldo": None})
        for cat in bs_data["aset"]["kategori"]:
            if cat["lines"] or cat["total"]:
                rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
                for line in cat["lines"]:
                    rows.append({
                        "kode": line["coa_kode"],
                        "nama": f"    {line['coa_nama']}",
                        "saldo": _to_sen(line["saldo"])
                    })
                rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
        rows.append({"kode": "", "nama": "TOTAL ASET", "saldo": _to_sen(bs_data["aset"]["total_semua"])})
        rows.append({"kode": "", "nama": "", "saldo": None})
        
        # Liabilitas
        rows.append({"kode": "", "nama": "[LIABILITAS]", "saldo": None})
        for cat in bs_data["liabilitas"]["kategori"]:
            if cat["lines"] or cat["total"]:
                rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
                for line in cat["lines"]:
                    rows.append({
                        "kode": line["coa_kode"],
                        "nama": f"    {line['coa_nama']}",
                        "saldo": _to_sen(line["saldo"])
                    })
                rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
        rows.append({"kode": "", "nama": "TOTAL LIABILITAS", "saldo": _to_sen(bs_data["liabilitas"]["total_semua"])})
        rows.append({"kode": "", "nama": "", "saldo": None})
        
        # Ekuitas
        rows.append({"kode": "", "nama": "[EKUITAS]", "saldo": None})
        for cat in bs_data["ekuitas"]["kategori"]:
            if cat["lines"] or cat["total"]:
                rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
                for line in cat["lines"]:
                    rows.append({
                        "kode": line["coa_kode"],
                        "nama": f"    {line['coa_nama']}",
                        "saldo": _to_sen(line["saldo"])
                    })
                rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
        rows.append({"kode": "", "nama": "  Laba Rugi Berjalan", "saldo": _to_sen(bs_data["ekuitas"]["laba_rugi_berjalan"])})
        rows.append({"kode": "", "nama": "TOTAL EKUITAS", "saldo": _to_sen(bs_data["ekuitas"]["total_semua"])})
        rows.append({"kode": "", "nama": "", "saldo": None})
        
        totals_list = [
            {"label": "Total Aset", "value": _to_sen(bs_data["aset"]["total_semua"]), "kind": "money"},
            {"label": "Total Liabilitas & Ekuitas", "value": _to_sen(bs_data["total_liabilitas_ekuitas"]), "kind": "money"},
        ]
        if not bs_data["is_balance"]:
            totals_list.append({"label": "Selisih (Tidak Balance)", "value": _to_sen(bs_data["selisih"]), "kind": "money"})

        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "BALANCE_SHEET",
                "title": "Neraca (Balance Sheet)",
                "number": f"BS-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Per Tanggal", "value": end_date}
                ],
            },
            "columns": [
                {"key": "kode", "label": "Kode Akun", "width": "30mm"},
                {"key": "nama", "label": "Keterangan"},
                {"key": "saldo", "label": "Saldo", "kind": "money", "align": "right", "width": "50mm"},
            ],
            "rows": rows,
            "totals": totals_list,
            "generated_at": get_current_time_str(),
        }
        
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"neraca-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.pdf"',
        },
    )

@router.get("/api/reports/pdf/general-ledger")
def pdf_general_ledger(coa_kode: str = Query(...), year: str = Query(...), month: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        start_date, end_date = period_bounds(year, month)
        try:
            report = general_ledger(c, coa_kode=coa_kode, start_date=start_date, end_date=end_date, branch_id=branch_id)
        except LookupError as exc:
            raise HTTPException(404, "COA tidak ditemukan") from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
            
        printable_rows = []
        for r in report["rows"]:
            r_copy = dict(r)
            r_copy["debit"] = _to_sen(r["debit"])
            r_copy["kredit"] = _to_sen(r["kredit"])
            r_copy["saldo_kumulatif"] = _to_sen(r["saldo_kumulatif"])
            r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
            printable_rows.append(r_copy)
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "orientation": "landscape",
            "document": {
                "type": "GENERAL_LEDGER",
                "title": "Buku Besar (General Ledger)",
                "subtitle": f"{report['coa_kode']} - {report['coa_nama']}",
                "number": f"GL-{report['coa_kode']}-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
                ],
            },
            "columns": [
                {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
                {"key": "no_dokumen", "label": "Referensi", "width": "30mm"},
                {"key": "keterangan", "label": "Keterangan"},
                {"key": "debit", "label": "Debit", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "kredit", "label": "Kredit", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "saldo_kumulatif", "label": "Saldo", "kind": "money", "align": "right", "width": "30mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Saldo Awal", "value": _to_sen(report["saldo_awal"]), "kind": "money"},
                {"label": "Total Debit", "value": _to_sen(report["total_debit"]), "kind": "money"},
                {"label": "Total Kredit", "value": _to_sen(report["total_kredit"]), "kind": "money"},
                {"label": "Saldo Akhir", "value": _to_sen(report["saldo_akhir"]), "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"general-ledger-{coa_kode}-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.pdf"',
        },
    )

@router.get("/api/reports/pdf/petty-cash")
def pdf_petty_cash(start_date: str = Query(...), end_date: str = Query(...), pemegang_id: Optional[str] = None):
    with db() as c:
        report, branch_id = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
        context = _petty_cash_report_context(c, report, branch_id)
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
    
    filename = re.sub(r"[^A-Za-z0-9._-]+", "-", f"register-kas-kecil-{start_date}-{end_date}")
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.pdf"',
            "X-Renderer-Version": rendered.renderer_version,
        },
    )

from gl_engine.reports import accounts_receivable_card, accounts_payable_card, accounts_receivable_summary, accounts_payable_summary
from core.settings import get_setting

@router.get("/api/reports/pdf/ar-card")
def pdf_ar_card(customer_kode: str = Query(...), start_date: str = Query(...), end_date: str = Query(...)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        akun_piutang = get_setting(c, 'akun_piutang')
        if not akun_piutang:
            raise HTTPException(400, "Setting akun_piutang belum dikonfigurasi")
        
        report = accounts_receivable_card(
            c, customer_kode=customer_kode, control_coa_kode=akun_piutang,
            start_date=start_date, end_date=end_date, branch_id=branch_id
        )
        
        customer = c.execute("SELECT nama, alamat, telp FROM customers WHERE kode=?", (customer_kode,)).fetchone()
        cust_nama = customer["nama"] if customer else customer_kode
        
        printable_rows = []
        for r in report["rows"]:
            r_copy = dict(r)
            r_copy["mutasi_debit"] = _to_sen(r["mutasi_debit"])
            r_copy["mutasi_kredit"] = _to_sen(r["mutasi_kredit"])
            r_copy["saldo_berjalan"] = _to_sen(r["saldo_berjalan"])
            r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
            printable_rows.append(r_copy)
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "orientation": "landscape",
            "document": {
                "type": "AR_CARD",
                "title": "Kartu Piutang Pelanggan",
                "subtitle": f"{customer_kode} - {cust_nama}",
                "number": f"AR-{customer_kode}-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
                    {"label": "Akun Kontrol", "value": akun_piutang}
                ],
            },
            "columns": [
                {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
                {"key": "referensi", "label": "Referensi", "width": "30mm"},
                {"key": "keterangan", "label": "Keterangan"},
                {"key": "mutasi_debit", "label": "Penambahan", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "mutasi_kredit", "label": "Pembayaran", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "saldo_berjalan", "label": "Saldo", "kind": "money", "align": "right", "width": "30mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Saldo Awal", "value": _to_sen(report["saldo_awal"]), "kind": "money"},
                {"label": "Total Tagihan", "value": _to_sen(report["total_tagihan"]), "kind": "money"},
                {"label": "Total Dibayar", "value": _to_sen(report["total_dibayar"]), "kind": "money"},
                {"label": "Sisa Piutang", "value": _to_sen(report["sisa_piutang"]), "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"kartu-piutang-{customer_kode}-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

@router.get("/api/reports/pdf/ap-card")
def pdf_ap_card(vendor_kode: str = Query(...), start_date: str = Query(...), end_date: str = Query(...)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        akun_hutang = get_setting(c, 'akun_hutang')
        if not akun_hutang:
            raise HTTPException(400, "Setting akun_hutang belum dikonfigurasi")
        
        report = accounts_payable_card(
            c, vendor_kode=vendor_kode, control_coa_kode=akun_hutang,
            start_date=start_date, end_date=end_date, branch_id=branch_id
        )
        
        vendor = c.execute("SELECT nama, alamat, telp FROM vendors WHERE kode=?", (vendor_kode,)).fetchone()
        vend_nama = vendor["nama"] if vendor else vendor_kode
        
        printable_rows = []
        for r in report["rows"]:
            r_copy = dict(r)
            r_copy["mutasi_debit"] = _to_sen(r["mutasi_debit"])
            r_copy["mutasi_kredit"] = _to_sen(r["mutasi_kredit"])
            r_copy["saldo_berjalan"] = _to_sen(r["saldo_berjalan"])
            r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
            printable_rows.append(r_copy)
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "orientation": "landscape",
            "document": {
                "type": "AP_CARD",
                "title": "Kartu Hutang Pemasok",
                "subtitle": f"{vendor_kode} - {vend_nama}",
                "number": f"AP-{vendor_kode}-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
                    {"label": "Akun Kontrol", "value": akun_hutang}
                ],
            },
            "columns": [
                {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
                {"key": "referensi", "label": "Referensi", "width": "30mm"},
                {"key": "keterangan", "label": "Keterangan"},
                {"key": "mutasi_kredit", "label": "Penambahan", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "mutasi_debit", "label": "Pembayaran", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "saldo_berjalan", "label": "Saldo", "kind": "money", "align": "right", "width": "30mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Saldo Awal", "value": _to_sen(report["saldo_awal"]), "kind": "money"},
                {"label": "Total Tagihan", "value": _to_sen(report["total_tagihan"]), "kind": "money"},
                {"label": "Total Dibayar", "value": _to_sen(report["total_dibayar"]), "kind": "money"},
                {"label": "Sisa Hutang", "value": _to_sen(report["sisa_hutang"]), "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"kartu-hutang-{vendor_kode}-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

@router.get("/api/reports/pdf/inventory/stock-card")
def pdf_stock_card(
    item_kode: str = Query(...), 
    location_kode: Optional[str] = None,
    start_date: str = Query(...),
    end_date: str = Query(...)
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        item = c.execute("SELECT nama, satuan FROM inv_items WHERE kode=?", (item_kode,)).fetchone()
        if not item:
            raise HTTPException(404, "Item tidak ditemukan")
            
        try:
            card = inventory_stock_card(
                c, item_kode, branch_id, location_kode, start_date, end_date, limit=2000, offset=0
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        if card.get("has_more"):
            raise HTTPException(
                400,
                "Mutasi kartu stok melebihi 2.000 baris. Persempit rentang tanggal untuk mencetak PDF yang akurat.",
            )
        ob = card["opening_balance"]
        movements = card["movements"]
        
        printable_rows = []
        for m in movements:
            is_in = m["qty_delta"] > 0
            is_out = m["qty_delta"] < 0
                
            printable_rows.append({
                "tanggal": date.fromisoformat(m["tanggal"]).strftime("%d/%m/%Y"),
                "referensi": m["referensi"] or m["kode"],
                "tipe_mutasi": m["tipe_mutasi"],
                "keterangan": m["keterangan"],
                "qty_masuk": m["qty"] if is_in else 0,
                "qty_keluar": m["qty"] if is_out else 0,
                "saldo": m["running_balance"]
            })
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "STOCK_CARD",
                "title": "Kartu Stok Barang",
                "subtitle": f"{item_kode} - {item['nama']}",
                "number": f"STK-{item_kode}-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
                    {"label": "Satuan", "value": item["satuan"]},
                    {"label": "Gudang", "value": location_kode or "Semua Gudang"}
                ],
            },
            "columns": [
                {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
                {"key": "referensi", "label": "Referensi", "width": "30mm"},
                {"key": "tipe_mutasi", "label": "Tipe", "width": "30mm"},
                {"key": "keterangan", "label": "Keterangan"},
                {"key": "qty_masuk", "label": "Masuk", "align": "right", "width": "20mm"},
                {"key": "qty_keluar", "label": "Keluar", "align": "right", "width": "20mm"},
                {"key": "saldo", "label": "Saldo", "align": "right", "width": "20mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Saldo Awal", "value": ob, "kind": "text"},
                {"label": "Saldo Akhir", "value": card["closing_balance"], "kind": "text"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"kartu-stok-{item_kode}-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

from gl_engine.reports import commercial_tax_summary

@router.get("/api/reports/pdf/tax/commercial")
def pdf_commercial_tax(
    start_date: str = Query(...), 
    end_date: str = Query(...),
    tax_filter: Optional[str] = None
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        report = commercial_tax_summary(
            c, start_date=start_date, end_date=end_date, 
            branch_id=branch_id, tax_filter=tax_filter
        )
        
        printable_rows = []
        for r in report["data"]:
            r_copy = dict(r)
            r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
            printable_rows.append(r_copy)
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "TAX_COMMERCIAL",
                "title": "Laporan Pajak Komersial",
                "number": f"TAX-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
                    {"label": "Filter", "value": tax_filter or "Semua Pajak"},
                    *(
                        [
                            {"label": "PPN Dokumen Vendor", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_dokumen_sen', 0)):,.2f}"},
                            {"label": "PPN Masukan GL (Kreditabel)", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_masukan_gl_sen', 0)):,.2f}"},
                            {"label": "PPN Diserap Biaya (PSAK 202)", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_diserap_sen', 0)):,.2f}"},
                        ]
                        if report.get("tax_breakdown", {}).get("total_ppn_dokumen_sen", 0) > 0 or report.get("tax_breakdown", {}).get("total_ppn_diserap_sen", 0) > 0
                        else []
                    ),
                    *(
                        [{"label": "PPN Belum Diposting GL", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_belum_diposting_sen', 0)):,.2f}"}]
                        if report.get("tax_breakdown", {}).get("total_ppn_belum_diposting_sen", 0) > 0
                        else []
                    ),
                    *(
                        [{"label": "PPN Selisih Jurnal", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_selisih_gl_sen', 0)):,.2f}"}]
                        if report.get("tax_breakdown", {}).get("total_ppn_selisih_gl_sen", 0) > 0
                        else []
                    )
                ],
            },
            "columns": [
                {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
                {"key": "no_invoice", "label": "No Invoice", "width": "30mm"},
                {"key": "source_type", "label": "Tipe", "width": "20mm"},
                {"key": "partner_nama", "label": "Partner"},
                {"key": "kode_pajak", "label": "Kode Pajak", "width": "20mm"},
                {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "pajak_sen", "label": "Pajak", "kind": "money", "align": "right", "width": "30mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total DPP", "value": sum(r["dpp_sen"] for r in printable_rows), "kind": "money"},
                {"label": "Total Pajak", "value": sum(r["pajak_sen"] for r in printable_rows), "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"pajak-komersial-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

@router.get("/api/reports/pdf/tax/reconciliation")
def pdf_tax_reconciliation(
    start_date: str = Query(...), 
    end_date: str = Query(...)
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        report = commercial_tax_summary(
            c, start_date=start_date, end_date=end_date, branch_id=branch_id
        )
        
        printable_rows = report["reconciliation"]
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "TAX_RECONCILIATION",
                "title": "Rekonsiliasi Pajak Komersial vs Buku Besar",
                "number": f"TAXREC-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
                    {"label": "Status", "value": "SINKRON" if report["is_reconciled"] else "SELISIH"},
                    *(
                        [
                            {"label": "PPN Diserap Beban (PSAK 202)", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_diserap_sen', 0)):,.2f} (Non-GL)"}
                        ]
                        if report.get("tax_breakdown", {}).get("total_ppn_diserap_sen", 0) > 0
                        else []
                    ),
                    *(
                        [
                            {"label": "PPN Selisih Jurnal", "value": f"Rp {from_sen(report.get('tax_breakdown', {}).get('total_ppn_selisih_gl_sen', 0)):,.2f}"}
                        ]
                        if report.get("tax_breakdown", {}).get("total_ppn_selisih_gl_sen", 0) > 0
                        else []
                    )
                ],
            },
            "columns": [
                {"key": "coa_kode", "label": "Akun Buku Besar"},
                {"key": "commercial_tax_sen", "label": "Pajak Komersial", "kind": "money", "align": "right", "width": "35mm"},
                {"key": "gl_net_sen", "label": "Saldo Buku Besar", "kind": "money", "align": "right", "width": "35mm"},
                {"key": "difference_sen", "label": "Selisih", "kind": "money", "align": "right", "width": "35mm"},
                {"key": "is_reconciled", "label": "Sinkron", "width": "20mm"},
            ],
            "rows": printable_rows,
            "totals": [],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"rekonsiliasi-pajak-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

from payroll.services.report_service import ReportService

@router.get("/api/reports/pdf/payroll/kasbon")
def pdf_kasbon_report(
    end_date: str = Query(...),
    start_date: Optional[str] = None,
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        kasbons = ReportService.rep_kasbon_report(c, from_date=start_date, to_date=end_date)
        
        printable_rows = []
        total_sisa = 0
        
        for k in kasbons:
            k_copy = dict(k)
            k_copy["sisa"] = int(k["sisa"] or 0)
            total_sisa += k_copy["sisa"]
            
            printable_rows.append(k_copy)
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "PAYROLL_KASBON",
                "title": "Saldo Outstanding Kasbon per Orang",
                "number": f"KSBN-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Posisi Saldo", "value": end_date}
                ],
            },
            "columns": [
                {"key": "tipe", "label": "Tipe", "width": "28mm"},
                {"key": "person_kode", "label": "Kode Personel", "width": "38mm"},
                {"key": "nama", "label": "Nama"},
                {"key": "sisa", "label": "Saldo Outstanding", "kind": "money", "align": "right", "width": "38mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total Outstanding", "value": total_sisa, "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"laporan-kasbon-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

@router.get("/api/reports/pdf/payroll/gaji")
def pdf_rekap_gaji(
    start_date: str = Query(...), 
    end_date: str = Query(...)
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        
        lines = rows(c.execute(
            "SELECT gh.kode, gh.tanggal, gl.employee_kode, e.nama AS employee_nama, e.jabatan, "
            "gl.gaji_pokok, gl.tunj_jabatan, gl.tunj_makan, gl.tunj_transport, gl.lembur, gl.tunj_lain, "
            "gl.pot_kasbon, gl.pot_lain, gl.pot_bpjs_kes, gl.pot_bpjs_tk, gl.pot_pph21, gl.pph21_refund_sen "
            "FROM gaji_lines gl "
            "JOIN gaji_header gh ON gh.kode = gl.header_kode "
            "LEFT JOIN employees e ON e.kode = gl.employee_kode "
            "WHERE gh.tanggal >= ? AND gh.tanggal <= ? AND UPPER(gh.status) = 'POSTED' "
            "AND gh.branch_id = ? AND gl.branch_id = ? "
            "ORDER BY gh.tanggal, e.nama",
            (start_date, end_date, branch_id, branch_id)
        ).fetchall())
        
        printable_rows = []
        total_thp = 0
        total_gross = 0
        total_deduction = 0
        
        for r in lines:
            r_copy = dict(r)
            r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
            gross_sen = sum(int(r[key] or 0) for key in ("gaji_pokok", "tunj_jabatan", "tunj_makan", "tunj_transport", "lembur", "tunj_lain"))
            deductions_sen = sum(int(r[key] or 0) for key in ("pot_kasbon", "pot_lain", "pot_bpjs_kes", "pot_bpjs_tk", "pot_pph21"))
            refund_sen = int(r["pph21_refund_sen"] or 0)
            thp_sen = gross_sen - deductions_sen + refund_sen
            
            r_copy["gross"] = gross_sen
            r_copy["deduction"] = deductions_sen
            r_copy["thp"] = thp_sen
            
            total_gross += gross_sen
            total_deduction += deductions_sen
            total_thp += thp_sen
            printable_rows.append(r_copy)
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "PAYROLL_REKAP_GAJI",
                "title": "Rekapitulasi Gaji Karyawan",
                "number": f"GAJI-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
                ],
            },
            "columns": [
                {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
                {"key": "employee_nama", "label": "Karyawan"},
                {"key": "jabatan", "label": "Jabatan"},
                {"key": "gross", "label": "Bruto", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "deduction", "label": "Potongan", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "thp", "label": "Take Home Pay", "kind": "money", "align": "right", "width": "35mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total Bruto", "value": total_gross, "kind": "money"},
                {"label": "Total Potongan", "value": total_deduction, "kind": "money"},
                {"label": "Total THP", "value": total_thp, "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"rekap-gaji-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

@router.get("/api/reports/pdf/payroll/gaji-mingguan")
def pdf_rekap_gaji_mingguan(
    start_date: str = Query(...), 
    end_date: str = Query(...)
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        
        lines = rows(c.execute(
            "SELECT gh.kode, gh.tanggal, gl.employee_kode, e.nama as employee_nama, e.jabatan, "
            "gl.total_insentif, gl.bbm_parkir, gl.total_lembur, "
            "gl.pot_kasbon, gl.pot_lain "
            "FROM gaji_mingguan_lines gl "
            "JOIN gaji_mingguan_header gh ON gh.kode = gl.header_kode "
            "LEFT JOIN employees e ON e.kode = gl.employee_kode "
            "WHERE gh.tanggal >= ? AND gh.tanggal <= ? AND UPPER(gh.status) = 'POSTED' "
            "AND gh.branch_id = ? AND gl.branch_id = ? "
            "ORDER BY gh.tanggal, e.nama",
            (start_date, end_date, branch_id, branch_id)
        ).fetchall())
        
        printable_rows = []
        total_thp = 0
        total_gross = 0
        total_deduction = 0
        
        for r in lines:
            r_copy = dict(r)
            r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
            gross_sen = sum(int(r[key] or 0) for key in ("total_insentif", "bbm_parkir", "total_lembur"))
            deductions_sen = sum(int(r[key] or 0) for key in ("pot_kasbon", "pot_lain"))
            thp_sen = gross_sen - deductions_sen
            
            r_copy["gross"] = gross_sen
            r_copy["deduction"] = deductions_sen
            r_copy["thp"] = thp_sen
            
            total_gross += gross_sen
            total_deduction += deductions_sen
            total_thp += thp_sen
            printable_rows.append(r_copy)
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "PAYROLL_REKAP_GAJI",
                "title": "Rekapitulasi Gaji Mingguan",
                "number": f"GAJI-MINGGUAN-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
                ],
            },
            "columns": [
                {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
                {"key": "employee_nama", "label": "Karyawan"},
                {"key": "jabatan", "label": "Jabatan"},
                {"key": "gross", "label": "Bruto", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "deduction", "label": "Potongan", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "thp", "label": "Take Home Pay", "kind": "money", "align": "right", "width": "35mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total Bruto", "value": total_gross, "kind": "money"},
                {"label": "Total Potongan", "value": total_deduction, "kind": "money"},
                {"label": "Total THP", "value": total_thp, "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"rekap-gaji-mingguan-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

@router.get("/api/reports/pdf/payroll/bpjs")
def pdf_rekap_bpjs(
    start_date: str = Query(...), 
    end_date: str = Query(...)
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        
        results = rows(c.execute(
            "SELECT r.source_kode, COALESCE(e.nama, w.nama, r.person_kode) AS target_nama, "
            "r.bruto_bpjs_sen, r.pot_bpjs_kes_sen, r.pot_bpjs_tk_jht_sen, r.pot_bpjs_tk_jp_sen, "
            "pot_bpjs_kes_er_sen, pot_bpjs_tk_jht_er_sen, pot_bpjs_tk_jp_er_sen, pot_bpjs_tk_jkk_er_sen, pot_bpjs_tk_jkm_er_sen "
            "FROM payroll_bpjs_results r "
            "LEFT JOIN employees e ON r.person_type='EMPLOYEE' AND e.kode=r.person_kode "
            "LEFT JOIN workers w ON r.person_type='WORKER' AND w.kode=r.person_kode "
            "WHERE r.branch_id=? AND r.status='Posted' AND r.is_void=0 AND ("
            "(r.source_type='GAJI' AND EXISTS (SELECT 1 FROM gaji_header h WHERE h.kode=r.source_kode AND h.branch_id=r.branch_id AND h.tanggal BETWEEN ? AND ? AND UPPER(h.status)='POSTED')) OR "
            "(r.source_type='UPAH' AND EXISTS (SELECT 1 FROM upah_header h WHERE h.kode=r.source_kode AND h.branch_id=r.branch_id AND h.tanggal BETWEEN ? AND ? AND UPPER(h.status)='POSTED')) OR "
            "(r.source_type='GAJI_MINGGUAN' AND EXISTS (SELECT 1 FROM gaji_mingguan_header h WHERE h.kode=r.source_kode AND h.branch_id=r.branch_id AND h.tanggal BETWEEN ? AND ? AND UPPER(h.status)='POSTED')))",
            (branch_id, start_date, end_date, start_date, end_date, start_date, end_date)
        ).fetchall())
        
        printable_rows = []
        tot_kes_ee = 0; tot_kes_er = 0
        tot_tk_ee = 0; tot_tk_er = 0
        
        for r in results:
            kes_ee = int(r["pot_bpjs_kes_sen"])
            kes_er = int(r["pot_bpjs_kes_er_sen"])
            tk_ee = int(r["pot_bpjs_tk_jht_sen"] + r["pot_bpjs_tk_jp_sen"])
            tk_er = int(r["pot_bpjs_tk_jht_er_sen"] + r["pot_bpjs_tk_jp_er_sen"] + r["pot_bpjs_tk_jkk_er_sen"] + r["pot_bpjs_tk_jkm_er_sen"])
            
            tot_kes_ee += kes_ee; tot_kes_er += kes_er
            tot_tk_ee += tk_ee; tot_tk_er += tk_er
            
            printable_rows.append({
                "dokumen": r["source_kode"],
                "karyawan": r["target_nama"],
                "bruto": int(r["bruto_bpjs_sen"]),
                "kes_ee": kes_ee, "kes_er": kes_er,
                "tk_ee": tk_ee, "tk_er": tk_er
            })
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "PAYROLL_BPJS",
                "title": "Rekapitulasi Iuran BPJS Ketenagakerjaan & Kesehatan",
                "number": f"BPJS-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
                ],
            },
            "columns": [
                {"key": "dokumen", "label": "No Dok", "width": "26mm"},
                {"key": "karyawan", "label": "Karyawan"},
                {"key": "bruto", "label": "Dasar Upah", "kind": "money", "align": "right", "width": "26mm"},
                {"key": "kes_ee", "label": "KES Kary", "kind": "money", "align": "right", "width": "22mm"},
                {"key": "kes_er", "label": "KES Prsh", "kind": "money", "align": "right", "width": "22mm"},
                {"key": "tk_ee", "label": "TK Kary", "kind": "money", "align": "right", "width": "22mm"},
                {"key": "tk_er", "label": "TK Prsh", "kind": "money", "align": "right", "width": "22mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total KES Karyawan", "value": tot_kes_ee, "kind": "money"},
                {"label": "Total KES Perusahaan", "value": tot_kes_er, "kind": "money"},
                {"label": "Total TK Karyawan", "value": tot_tk_ee, "kind": "money"},
                {"label": "Total TK Perusahaan", "value": tot_tk_er, "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"rekap-bpjs-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

@router.get("/api/reports/pdf/payroll/pph21")
def pdf_laporan_pph21(
    start_date: str = Query(...), 
    end_date: str = Query(...)
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        
        results = rows(c.execute(
            "SELECT r.source_kode, COALESCE(e.nama, w.nama, r.person_kode) AS target_nama, "
            "r.status_ptkp, CASE WHEN COALESCE(e.npwp, w.npwp, '') <> '' THEN 1 ELSE 0 END AS npwp_ada, "
            "r.metode_pajak AS metode_hitung, r.current_bruto_sen AS bruto_pph_sen, "
            "r.rate_applied_bp, r.pot_pph21_sen "
            "FROM payroll_pph21_results r "
            "LEFT JOIN employees e ON r.person_type='EMPLOYEE' AND e.kode=r.person_kode "
            "LEFT JOIN workers w ON r.person_type='WORKER' AND w.kode=r.person_kode "
            "WHERE r.branch_id=? AND r.status='Posted' AND r.is_void=0 AND ("
            "(r.source_type='GAJI' AND EXISTS (SELECT 1 FROM gaji_header h WHERE h.kode=r.source_kode AND h.branch_id=r.branch_id AND h.tanggal BETWEEN ? AND ? AND UPPER(h.status)='POSTED')) OR "
            "(r.source_type='UPAH' AND EXISTS (SELECT 1 FROM upah_header h WHERE h.kode=r.source_kode AND h.branch_id=r.branch_id AND h.tanggal BETWEEN ? AND ? AND UPPER(h.status)='POSTED')) OR "
            "(r.source_type='GAJI_MINGGUAN' AND EXISTS (SELECT 1 FROM gaji_mingguan_header h WHERE h.kode=r.source_kode AND h.branch_id=r.branch_id AND h.tanggal BETWEEN ? AND ? AND UPPER(h.status)='POSTED')))",
            (branch_id, start_date, end_date, start_date, end_date, start_date, end_date)
        ).fetchall())
        
        printable_rows = []
        total_bruto = 0
        total_pph = 0
        
        for r in results:
            bruto = int(r["bruto_pph_sen"])
            pph = int(r["pot_pph21_sen"])
            rate_percent = Decimal(int(r["rate_applied_bp"] or 0)) / Decimal(100)
            
            total_bruto += bruto
            total_pph += pph
            
            printable_rows.append({
                "dokumen": r["source_kode"],
                "karyawan": r["target_nama"],
                "ptkp": r["status_ptkp"],
                "npwp": "YA" if r["npwp_ada"] else "TIDAK",
                "ter": f"{rate_percent.normalize()}%",
                "bruto": bruto,
                "pph21": pph
            })
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "PAYROLL_PPH21",
                "title": "Laporan Pemotongan PPh 21 Karyawan",
                "number": f"PPH21-{end_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
                ],
            },
            "columns": [
                {"key": "dokumen", "label": "No Dok", "width": "30mm"},
                {"key": "karyawan", "label": "Karyawan"},
                {"key": "ptkp", "label": "PTKP", "width": "20mm"},
                {"key": "npwp", "label": "NPWP", "width": "15mm"},
                {"key": "ter", "label": "Tarif TER", "width": "20mm"},
                {"key": "bruto", "label": "Bruto", "kind": "money", "align": "right", "width": "30mm"},
                {"key": "pph21", "label": "PPh 21", "kind": "money", "align": "right", "width": "30mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total Penghasilan Bruto", "value": total_bruto, "kind": "money"},
                {"label": "Total Potongan PPh 21", "value": total_pph, "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"laporan-pph21-{start_date}-{end_date}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

@router.get("/api/reports/pdf/inventory/stock-value")
def pdf_inv_stock_value(location_kode: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = inventory_stock_value_rows(c, branch_id, location_kode)
        
        printable_rows = []
        grand_total = 0
        
        for r in data:
            val = int(r["total_value"] or 0)
            qty_raw = float(r["total_qty"] or 0)
            qty = int(qty_raw) if qty_raw.is_integer() else qty_raw
            harga = int(r["harga_beli_wa"] or 0)
            
            printable_rows.append({
                "kategori": r["category_kode"] or "UNCATEGORIZED",
                "kode": r["kode"],
                "nama": r["nama"],
                "satuan": r["satuan"],
                "qty": qty,
                "harga": harga,
                "nilai": val
            })
            grand_total += val
            
        context = {
            "branch": _get_branch_context(c, branch_id),
            "document": {
                "type": "INV_STOCK_VALUE",
                "title": "Laporan Nilai Persediaan",
                "number": f"INVVAL-{get_current_date_str().replace('-', '')}",
                "date": get_current_date_str(),
                "status": "POSTED",
                "metadata": [
                    {"label": "Lokasi", "value": location_kode or "Semua Lokasi"}
                ],
            },
            "columns": [
                {"key": "kategori", "label": "Kategori", "width": "25mm"},
                {"key": "kode", "label": "Kode Barang", "width": "25mm"},
                {"key": "nama", "label": "Nama Barang"},
                {"key": "satuan", "label": "Satuan", "width": "15mm"},
                {"key": "qty", "label": "Stok", "align": "right", "width": "20mm"},
                {"key": "harga", "label": "HPP", "kind": "money", "align": "right", "width": "25mm"},
                {"key": "nilai", "label": "Total Nilai", "kind": "money", "align": "right", "width": "30mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total Nilai Persediaan", "value": grand_total, "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
        
    filename = f"nilai-persediaan-{get_current_date_str().replace('-', '')}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )

def _pdf_inv_stock_card_compat(
    item_kode: str,
    location_kode: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
):
    """Internal compatibility wrapper; the public route is ``pdf_stock_card``."""
    if not from_date and not to_date:
        today_str = get_current_date_str()
        from_date = f"{today_str[:7]}-01"
        to_date = today_str
    elif not from_date or not to_date:
        raise HTTPException(400, "Tanggal awal dan akhir harus diisi bersama")

    return pdf_stock_card(
        item_kode=item_kode,
        location_kode=location_kode,
        start_date=from_date,
        end_date=to_date,
    )


# ── RAB ESTIMATE (Task 2.4) ───────────────────────────────────────────────────

def _validate_pdf_register_date_range(start_date: str, end_date: str, max_days: int = 366) -> None:
    """Batasi rentang tanggal register PDF agar terhindar dari OOM/CPU DoS WeasyPrint."""
    try:
        start_d = date.fromisoformat(str(start_date).strip()[:10])
        end_d = date.fromisoformat(str(end_date).strip()[:10])
    except ValueError:
        raise HTTPException(400, "Format start_date/end_date tidak valid (wajib YYYY-MM-DD).")
    if start_d > end_d:
        raise HTTPException(400, "start_date tidak boleh lebih besar dari end_date.")
    if (end_d - start_d).days > max_days:
        raise HTTPException(
            400,
            f"Rentang tanggal laporan PDF maksimal {max_days} hari (1 tahun) per permintaan.",
        )


def _rab_estimate_context(c, version_kode: str, generated_by: str = "") -> dict:
    branch_id = get_current_branch_id(c)
    version = row(c.execute(
        """SELECT v.*, p.nama_proyek, p.alamat 
           FROM rab_version v 
           JOIN rab_project p ON v.project_kode = p.kode 
           WHERE v.kode = ? AND v.branch_id = ?""", (version_kode, branch_id)
    ).fetchone())
    
    if not version:
        raise HTTPException(404, "Versi RAB tidak ditemukan")
        
    branch_ctx = _get_branch_context(c, branch_id)
    
    printable_rows = []
    
    fases = [row(f) for f in c.execute("SELECT * FROM rab_fase WHERE version_kode=? ORDER BY urutan", (version_kode,)).fetchall()]
    kelompoks_by_fase: dict[str, list] = {}
    for km_r in c.execute(
        """SELECT rk.* FROM rab_kelompok rk
           JOIN rab_fase rf ON rk.fase_kode = rf.kode
           WHERE rf.version_kode = ?
           ORDER BY rk.urutan""",
        (version_kode,),
    ).fetchall():
        km = row(km_r)
        kelompoks_by_fase.setdefault(km["fase_kode"], []).append(km)

    items_by_kelompok: dict[str, list] = {}
    for it_r in c.execute(
        """SELECT ri.*, rs.kode as satuan_kode
           FROM rab_item ri
           LEFT JOIN rab_satuan rs ON ri.satuan_id = rs.id
           JOIN rab_kelompok rk ON ri.kelompok_kode = rk.kode
           JOIN rab_fase rf ON rk.fase_kode = rf.kode
           WHERE rf.version_kode = ?
           ORDER BY ri.urutan""",
        (version_kode,),
    ).fetchall():
        it = row(it_r)
        items_by_kelompok.setdefault(it["kelompok_kode"], []).append(it)

    komponens_by_item: dict[str, list] = {}
    for kp_r in c.execute(
        """SELECT rkp.*, rs.kode as satuan_kode
           FROM rab_komponen rkp
           LEFT JOIN rab_satuan rs ON rkp.satuan_id = rs.id
           JOIN rab_item ri ON rkp.item_kode = ri.kode
           JOIN rab_kelompok rk ON ri.kelompok_kode = rk.kode
           JOIN rab_fase rf ON rk.fase_kode = rf.kode
           WHERE rf.version_kode = ?
           ORDER BY rkp.tipe, rkp.uraian""",
        (version_kode,),
    ).fetchall():
        kp = row(kp_r)
        komponens_by_item.setdefault(kp["item_kode"], []).append(kp)

    for f in fases:
        printable_rows.append({
            "is_fase": True,
            "uraian": f.get("nama") or f"Fase {f.get('urutan')}",
            "satuan": "",
            "volume": "",
            "harga_satuan": "",
            "subtotal": int(f.get("subtotal") or 0)
        })
        
        for k in kelompoks_by_fase.get(f["kode"], []):
            printable_rows.append({
                "is_kelompok": True,
                "uraian": "  " + (k.get("nama") or f"Kelompok {k.get('urutan')}"),
                "satuan": "",
                "volume": "",
                "harga_satuan": "",
                "subtotal": int(k.get("subtotal") or 0)
            })
            
            for i in items_by_kelompok.get(k["kode"], []):
                printable_rows.append({
                    "is_item": True,
                    "uraian": "    " + (i.get("uraian") or "-"),
                    "satuan": i.get("satuan_kode") or "",
                    "volume": i.get("volume") or 0,
                    "harga_satuan": int(i.get("harga_satuan") or 0),
                    "subtotal": int(i.get("total_harga") or 0)
                })
                
                for km in komponens_by_item.get(i["kode"], []):
                    printable_rows.append({
                        "is_komponen": True,
                        "uraian": "      - " + (km.get("uraian") or "-"),
                        "satuan": km.get("satuan_kode") or "",
                        "volume": km.get("koefisien") or 0,
                        "harga_satuan": int(km.get("harga_satuan") or 0),
                        "subtotal": int(km.get("total") or 0)
                    })

    total_rab = int(version.get("total_rab") or 0)
    
    raw_rab_status = (version.get('status') or 'DRAFT').strip().upper()
    doc_status = "POSTED" if raw_rab_status == "APPROVED" else raw_rab_status
    return {
        "branch": branch_ctx,
        "document": {
            "type": "RAB_ESTIMATE",
            "title": "Rencana Anggaran Biaya (RAB)",
            "subtitle": f"{version.get('nama_proyek')} (Versi {version.get('nomor_versi')})",
            "number": version['kode'],
            "date": get_current_date_str(),
            "status": doc_status,
            "metadata": [
                {"label": "Proyek", "value": version.get('nama_proyek')},
                {"label": "Lokasi", "value": version.get('alamat') or "-"},
                {"label": "Status", "value": version.get('status') or 'DRAFT'},
            ],
        },
        "columns": [
            {"key": "uraian", "label": "Uraian Pekerjaan"},
            {"key": "volume", "label": "Vol.", "width": "20mm"},
            {"key": "satuan", "label": "Sat.", "width": "20mm"},
            {"key": "harga_satuan", "label": "Harga Satuan", "kind": "money", "align": "right", "width": "35mm"},
            {"key": "subtotal", "label": "Jumlah Harga", "kind": "money", "align": "right", "width": "35mm"},
        ],
        "rows": printable_rows,
        "totals": [
            {"label": "Total Anggaran Biaya", "value": total_rab, "kind": "money"},
        ],
        "total_sen": total_rab,
        "notes": version.get("catatan") or "",
        "signatures": [
            {"role": "Disetujui Oleh", "name": version.get("approved_by") or "..................."},
            {"role": "Dibuat Oleh", "name": version.get("created_by") or "..................."},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

def _rab_estimate_response(rendered, audit, kode: str, disposition: str):
    import re
    safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "rab-estimate"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_kode}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

@router.get("/api/rab/versions/{version_kode}/pdf-preview")
def preview_rab_estimate(version_kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _rab_estimate_context(c, version_kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            return _rab_estimate_response(rendered, None, version_kode, "inline")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/api/rab/versions/{version_kode}/pdf-print")
def print_rab_estimate(version_kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from core.audit_service import render_and_record_document
    actor = user.get("username", "system")
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _rab_estimate_context(c, version_kode, generated_by=actor)
            rendered, audit = render_and_record_document(
                c,
                source_table="rab_version",
                document_type="RAB_ESTIMATE",
                document_kode=version_kode,
                branch_id=branch_id,
                printed_by=actor,
                output_format=output_format,
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            return _rab_estimate_response(rendered, audit, version_kode, "inline")
        except HTTPException:
            raise
        except LookupError as e:
            raise HTTPException(404, str(e))
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

# ── SURAT JALAN / MUTASI BARANG (Task 2.5) ────────────────────────────────────

def _inventory_movement_context(c, movement_kode: str, generated_by: str = "") -> dict:
    import json

    branch_id = get_current_branch_id(c)
    mov = row(c.execute(
        """SELECT m.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota, b.telp as branch_telp, b.hp as branch_hp
           FROM inv_movements m 
           JOIN branches b ON m.branch_id = b.branch_id
           WHERE m.kode = ? AND m.branch_id = ?""", (movement_kode, branch_id)
    ).fetchone())
    
    if not mov:
        raise HTTPException(404, "Data mutasi tidak ditemukan")
        
    branch_ctx = {
        "name": mov["branch_nama"],
        "address": "\n".join(value for value in (mov.get("branch_alamat"), mov.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (mov.get("branch_telp"), mov.get("branch_hp")) if value),
    }

    jenis = str(mov.get("jenis") or "").strip().upper()
    jenis_config = {
        "IN": ("RECEIVING_NOTE", "Bukti Penerimaan Barang (Mutasi Masuk)", "MASUK"),
        "OUT": ("DELIVERY_NOTE", "Surat Jalan (Mutasi Keluar)", "KELUAR"),
        "TRANSFER": ("TRANSFER_NOTE", "Bukti Transfer Barang Antar-Gudang", "TRANSFER"),
        "ADJ+": ("STOCK_ADJUSTMENT_IN", "Bukti Penyesuaian Stok (Surplus / ADJ+)", "PENYESUAIAN MASUK (ADJ+)"),
        "ADJ-": ("STOCK_ADJUSTMENT_OUT", "Bukti Penyesuaian Stok (Defisit / ADJ-)", "PENYESUAIAN KELUAR (ADJ-)"),
    }
    doc_type, doc_title, jenis_label = jenis_config.get(
        jenis,
        ("RECEIVING_NOTE", "Bukti Penerimaan Barang (Mutasi Masuk)", jenis or "MASUK"),
    )

    target_location = ""
    if jenis == "TRANSFER" and mov.get("link_01"):
        try:
            meta_json = json.loads(mov["link_01"])
            if isinstance(meta_json, dict):
                target_location = str(meta_json.get("target_location_kode") or "").strip()
        except Exception:
            target_location = ""

    printable_rows = []
    
    lines = c.execute(
        """SELECT l.*, i.nama as item_nama, i.satuan
           FROM inv_movement_lines l
           JOIN inv_items i ON l.inv_item_kode = i.kode
           WHERE l.header_kode = ? AND l.branch_id = ?
           ORDER BY l.id""", (movement_kode, branch_id)
    ).fetchall()
    
    for l in lines:
        r = row(l)
        asal = r.get("location_kode") or mov.get("location_kode") or "-"
        if jenis == "TRANSFER" and target_location:
            lokasi_text = f"{asal} -> {target_location}"
        else:
            lokasi_text = asal
        printable_rows.append({
            "kode_barang": r['inv_item_kode'],
            "nama_barang": r.get('item_nama') or "-",
            "lokasi": lokasi_text,
            "qty": r['qty'],
            "satuan": r.get('satuan') or "",
            "keterangan": r.get('keterangan') or "-"
        })

    metadata = [
        {"label": "Jenis Mutasi", "value": jenis_label},
    ]
    if jenis == "TRANSFER":
        metadata.append({"label": "Lokasi Asal", "value": mov.get("location_kode") or "-"})
        metadata.append({"label": "Lokasi Tujuan", "value": target_location or "-"})
    metadata.append({"label": "Keterangan", "value": mov.get('keterangan') or "-"})
    
    return {
        "branch": branch_ctx,
        "document": {
            "type": doc_type,
            "title": doc_title,
            "subtitle": f"Ref: {mov.get('ref_dokumen') or '-'}",
            "number": mov['kode'],
            "date": mov['tgl_transaksi'][:10] if mov.get('tgl_transaksi') else get_current_date_str(),
            "status": mov.get('status') or 'POSTED',
            "metadata": metadata,
        },
        "columns": [
            {"key": "kode_barang", "label": "Kode Barang", "width": "35mm"},
            {"key": "nama_barang", "label": "Nama Barang"},
            {"key": "lokasi", "label": "Lokasi", "width": "25mm"},
            {"key": "qty", "label": "Qty", "align": "right", "width": "20mm"},
            {"key": "satuan", "label": "Satuan", "width": "20mm"},
            {"key": "keterangan", "label": "Keterangan", "width": "40mm"},
        ],
        "rows": printable_rows,
        "totals": [],
        "notes": "Barang yang sudah dikirim/diterima telah diperiksa dan sesuai dengan dokumen ini.",
        "signatures": [
            {"role": "Disetujui Oleh", "name": ""},
            {"role": "Gudang / Pengirim", "name": generated_by or "System"},
            {"role": "Penerima", "name": ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

def _movement_voucher_response(rendered, audit, kode: str, disposition: str):
    import re
    safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "mutasi-barang"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_kode}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

@router.get("/api/inventory/movements/{kode}/voucher-preview")
def preview_movement_voucher(kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _inventory_movement_context(c, kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            return _movement_voucher_response(rendered, None, kode, "inline")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

# ── LEMBAR KERJA STOCK OPNAME (Task 3.1) ──────────────────────────────────────

def _stocktake_worksheet_context(c, kode: str, generated_by: str = "") -> dict:
    branch_id = get_current_branch_id(c)
    st = row(c.execute(
        """SELECT s.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota, b.telp as branch_telp, b.hp as branch_hp,
                  l.nama as location_nama
           FROM inv_stocktakes s 
           JOIN branches b ON s.branch_id = b.branch_id
           LEFT JOIN inv_locations l ON s.location_kode = l.kode
           WHERE s.kode = ? AND s.branch_id = ?""", (kode, branch_id)
    ).fetchone())
    
    if not st:
        raise HTTPException(404, "Data stock opname tidak ditemukan")
        
    branch_ctx = {
        "name": st["branch_nama"],
        "address": "\n".join(value for value in (st.get("branch_alamat"), st.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (st.get("branch_telp"), st.get("branch_hp")) if value),
    }
    
    printable_rows = []
    
    lines = c.execute(
        """SELECT l.*, i.nama as item_nama, i.satuan
           FROM inv_stocktake_lines l
           JOIN inv_items i ON l.inv_item_kode = i.kode
           WHERE l.header_kode = ? AND l.branch_id = ?
           ORDER BY l.id""", (kode, branch_id)
    ).fetchall()
    
    for l in lines:
        r = row(l)
        sys_qty = float(r['qty_sistem'])
        fisik_qty = float(r['qty_fisik'])
        diff = fisik_qty - sys_qty
        printable_rows.append({
            "kode_barang": r['inv_item_kode'],
            "nama_barang": r.get('item_nama') or "-",
            "satuan": r.get('satuan') or "",
            "location_kode": r.get('location_kode') or st.get('location_kode') or "-",
            "qty_sistem": sys_qty,
            "qty_fisik": fisik_qty,
            "selisih": diff,
            "keterangan": r.get('keterangan') or "-"
        })
        
    return {
        "branch": branch_ctx,
        "document": {
            "type": "STOCKTAKE_WORKSHEET",
            "title": "Lembar Kerja Stock Opname",
            "subtitle": f"Lokasi: {st.get('location_nama') or st.get('location_kode') or 'Semua Lokasi'}",
            "number": st['kode'],
            "date": st['tgl_stocktake'][:10] if st.get('tgl_stocktake') else get_current_date_str(),
            "status": st.get('status') or 'DRAFT',
            "metadata": [
                {"label": "Keterangan", "value": st.get('keterangan') or "-"},
                {"label": "Lokasi Fisik", "value": st.get('location_nama') or st.get('location_kode') or "-"},
            ],
        },
        "columns": [
            {"key": "kode_barang", "label": "Kode Barang", "width": "30mm"},
            {"key": "nama_barang", "label": "Nama Barang"},
            {"key": "satuan", "label": "Satuan", "width": "15mm"},
            {"key": "qty_sistem", "label": "Qty Sistem", "align": "right", "width": "20mm"},
            {"key": "qty_fisik", "label": "Qty Fisik", "align": "right", "width": "20mm"},
            {"key": "selisih", "label": "Selisih", "align": "right", "width": "15mm"},
            {"key": "keterangan", "label": "Keterangan", "width": "30mm"},
        ],
        "rows": printable_rows,
        "totals": [],
        "notes": "Gunakan lembar ini sebagai referensi perhitungan fisik di gudang.",
        "signatures": [
            {"role": "Disetujui Oleh", "name": ""},
            {"role": "Dibuat Oleh", "name": generated_by or "System"},
            {"role": "Pemeriksa Fisik", "name": ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

@router.get("/api/reports/pdf/inventory/stocktake/{kode}")
def get_stocktake_worksheet_pdf(kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _stocktake_worksheet_context(c, kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "stocktake"
            headers = {
                "Content-Disposition": f'inline; filename="SO-{safe_kode}{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/api/inventory/movements/{kode}/voucher-print")
def print_movement_voucher(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from core.audit_service import render_and_record_document
    actor = user.get("username", "system")
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _inventory_movement_context(c, kode, generated_by=actor)
            rendered, audit = render_and_record_document(
                c,
                source_table="inv_movements",
                document_type="INV_MOVEMENT_VOUCHER",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=actor,
                output_format=output_format,
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            return _movement_voucher_response(rendered, audit, kode, "inline")
        except HTTPException:
            raise
        except LookupError as e:
            raise HTTPException(404, str(e))
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

# ── REGISTER FAKTUR PENJUALAN (Task 3.2) ──────────────────────────────────────

# [OVERRIDE FROZEN FILE — TIKET T-02, 2026-11-19]
@router.get("/api/sales/reports/invoice-register/pdf")
def get_sales_invoice_register_pdf(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    customer_kode: Optional[str] = None,
    status: Optional[str] = None,
    output_format: str = "PDF"
):
    _validate_pdf_register_date_range(start_date, end_date)
    with db() as c:
        branch_id = get_current_branch_id(c)
        branch_ctx = _get_branch_context(c, branch_id)

        query = """
            SELECT s.tanggal, s.kode, c.nama AS customer_nama, s.status,
                   COALESCE(ln.net_dpp_sen, s.total_before_tax, 0) AS dpp_sen,
                   s.total_tax, s.total,
                   COALESCE(tx.tax_row_count, 0) AS tax_row_count,
                   COALESCE(tx.ppn_sen, 0) AS ppn_sen,
                   COALESCE(tx.pb1_sen, 0) AS pb1_sen,
                   COALESCE(tx.pph_sen, 0) AS pph_sen
            FROM sales_invoices s
            LEFT JOIN customers c ON s.customer_kode = c.kode
            LEFT JOIN (
                SELECT sil.header_kode,
                       SUM(sil.nominal - COALESCE(sil.nominal_diskon, 0)) AS net_dpp_sen
                FROM sales_invoice_lines sil
                GROUP BY sil.header_kode
            ) ln ON ln.header_kode = s.kode
            LEFT JOIN (
                SELECT silt.invoice_kode,
                       COUNT(*) AS tax_row_count,
                       COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPN' THEN silt.tax_nominal ELSE 0 END), 0) AS ppn_sen,
                       COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PB1' THEN silt.tax_nominal ELSE 0 END), 0) AS pb1_sen,
                       COALESCE(SUM(CASE WHEN UPPER(COALESCE(tj.kode, '')) = 'PPH' THEN silt.tax_nominal ELSE 0 END), 0) AS pph_sen
                FROM sales_invoice_line_taxes silt
                JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode
                JOIN tax_jenis tj ON tj.kode = tr.jenis
                GROUP BY silt.invoice_kode
            ) tx ON tx.invoice_kode = s.kode
            WHERE s.tanggal >= ? AND s.tanggal <= ? AND s.branch_id = ?
        """
        params = [start_date, end_date, branch_id]
        if customer_kode:
            query += " AND s.customer_kode = ?"
            params.append(customer_kode)
        if status:
            query += " AND s.status = ?"
            params.append(status)
        else:
            query += " AND s.status <> 'VOID'"
            
        query += " ORDER BY s.tanggal ASC, s.kode ASC LIMIT 2000"
        
        rows_db = c.execute(query, params).fetchall()
        
        printable_rows = []
        sum_dpp = 0
        sum_ppn = 0
        sum_pb1 = 0
        sum_pph = 0
        sum_total = 0
        
        # ==============================================================================
        # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # status_labels = {
        #     "OUTSTANDING": "Belum Lunas",
        #     "PARTIAL": "Bayar Sebagian",
        #     "LUNAS": "Lunas",
        #     "PAID": "Lunas",
        #     "VOID": "Void"
        # }
        # ==============================================================================
        
        for record in rows_db:
            r = row(record)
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
            
            printable_rows.append({
                "tanggal_cetak": date.fromisoformat(r["tanggal"][:10]).strftime("%d/%m/%Y"),
                "kode": r["kode"],
                "customer_nama": r.get("customer_nama") or "-",
                # ==============================================================================
                # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # "status_cetak": status_labels.get(r.get("status"), r.get("status")),
                # ==============================================================================
                "status_cetak": TransactionStatus.get_indonesian_label(r.get("status")),
                "dpp_sen": dpp,
                "ppn_sen": ppn,
                "pb1_sen": pb1,
                "pph_sen": pph,
                "total_sen": total
            })

        context = {
            "branch": branch_ctx,
            "document": {
                "type": "SALES_INVOICE_REGISTER",
                "title": "Register Faktur Penjualan",
                "subtitle": "Accounts Receivable Invoice Register",
                "number": f'SAL-REG/{start_date.replace("-", "")}-{end_date.replace("-", "")}',
                "date": end_date,
                "status": "POSTED",
                "orientation": "landscape",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
                    {"label": "Customer", "value": customer_kode or "Semua Customer"},
                    {"label": "Status", "value": status or "Semua kecuali VOID"},
                ],
            },
            "columns": [
                {"key": "tanggal_cetak", "label": "Tanggal", "width": "22mm"},
                {"key": "kode", "label": "No. Faktur", "width": "32mm"},
                {"key": "customer_nama", "label": "Customer"},
                {"key": "status_cetak", "label": "Status", "width": "22mm"},
                {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "26mm"},
                {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "24mm"},
                {"key": "pb1_sen", "label": "PB1", "kind": "money", "align": "right", "width": "24mm"},
                {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "24mm"},
                {"key": "total_sen", "label": "Total Tagihan", "kind": "money", "align": "right", "width": "28mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total DPP", "value": sum_dpp, "kind": "money"},
                {"label": "Total PPN", "value": sum_ppn, "kind": "money"},
                {"label": "Total PB1", "value": sum_pb1, "kind": "money"},
                {"label": "Total PPh", "value": sum_pph, "kind": "money"},
                {"label": "Total Penjualan", "value": sum_total, "kind": "money"},
            ],
            "total_sen": None,
            "notes": f"{len(printable_rows)} faktur sesuai filter.",
            "signatures": [],
            "generated_at": get_current_time_str(),
            "generated_by": "",
        }

        rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
        
        headers = {
            "Content-Disposition": f'inline; filename="Sales-Register-{start_date}-to-{end_date}{rendered.extension}"',
            "X-Renderer-Version": rendered.renderer_version,
        }
        return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

# ==========================================
# TASK 3.6: LAPORAN MUTASI BANK PER REKENING
# ==========================================

@router.get("/api/reports/pdf/bank-statement")
def get_bank_statement_report_pdf(
    bank_account_kode: str = Query(..., description="Kode Rekening Bank"),
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    status: Optional[str] = None,
    arah: Optional[str] = None,
    output_format: str = "PDF"
):
    _validate_pdf_register_date_range(start_date, end_date)
    with db() as c:
        branch_id = get_current_branch_id(c)
        branch_ctx = _get_branch_context(c, branch_id)
        
        head_branch_id = get_head_branch_id(c)
        # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-01 / K-25)]
        # Catatan Audit: bank_accounts ber-branch_id = head_branch_id (Master HQ), sedangkan
        # bank_statements difilter per branch_id aktif. Perubahan FK komposit bank_statements
        # ke REFERENCES bank_accounts(id) sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88)
        # — JANGAN dilaporkan ulang sebagai temuan baru.
        ba = row(c.execute(
            "SELECT id, kode, bank_nama, no_rekening, nama_rekening, coa_kode "
            "FROM bank_accounts WHERE kode = ? AND branch_id = ?",
            (bank_account_kode, head_branch_id)
        ).fetchone())
        
        if not ba:
            raise HTTPException(404, f"Rekening bank {bank_account_kode} tidak ditemukan")

        account_id = ba["id"]

        ob_query = """
            SELECT 
                COALESCE(SUM(CASE WHEN arah = 'CR' THEN nominal ELSE 0 END), 0) - 
                COALESCE(SUM(CASE WHEN arah = 'DB' THEN nominal ELSE 0 END), 0) as past_net
            FROM bank_statements
            WHERE account_id = ? AND branch_id = ? AND tanggal < ? AND status = 'POSTED'
        """
        past_net = c.execute(ob_query, (account_id, branch_id, start_date)).scalar() or 0
        opening_balance = past_net

        bs_sub_where = "account_id = ? AND branch_id = ? AND tanggal >= ? AND tanggal <= ?"
        params = [account_id, branch_id, start_date, end_date]
        if status and status != 'ALL':
            bs_sub_where += " AND status = ?"
            params.append(status)
        if arah and arah != 'ALL':
            bs_sub_where += " AND arah = ?"
            params.append(arah)

        query = f"""
            SELECT bs.index_id, bs.tanggal, bs.keterangan as bs_keterangan, bs.arah, bs.nominal as bs_nominal,
                   bs.status, bs.coa_lawan, bs.nama_pihak, 
                   bsl.id as bsl_id, bsl.coa_kode as bsl_coa, bsl.nominal as bsl_nominal, 
                   bsl.keterangan as bsl_keterangan
            FROM (
                SELECT * FROM bank_statements
                WHERE {bs_sub_where}
                ORDER BY tanggal ASC, index_id ASC
                LIMIT 2000
            ) bs
            LEFT JOIN bank_statement_lines bsl ON bsl.statement_index_id = bs.index_id AND bsl.is_void = 0
            ORDER BY bs.tanggal ASC, bs.index_id ASC, bsl.id ASC
        """
        rows_db = c.execute(query, params).fetchall()
        
        printable_rows = []
        running_balance = opening_balance
        
        current_stmt = None
        grouped = []
        
        for record in rows_db:
            r = row(record)
            if current_stmt and current_stmt["index_id"] == r["index_id"]:
                if r.get("bsl_id"):
                    current_stmt["lines"].append(r)
            else:
                if current_stmt:
                    grouped.append(current_stmt)
                current_stmt = {
                    "index_id": r["index_id"],
                    "tanggal": r["tanggal"],
                    "keterangan": r["bs_keterangan"],
                    "arah": r["arah"],
                    "nominal": int(r["bs_nominal"]),
                    "status": r["status"],
                    "coa_lawan": r["coa_lawan"],
                    "nama_pihak": r["nama_pihak"],
                    "lines": [r] if r.get("bsl_id") else []
                }
        if current_stmt:
            grouped.append(current_stmt)
            
        total_in = 0
        total_out = 0
        
        for g in grouped:
            if g["status"] == "POSTED":
                if g["arah"] == 'CR':
                    running_balance += g["nominal"]
                    total_in += g["nominal"]
                else:
                    running_balance -= g["nominal"]
                    total_out += g["nominal"]
                
            coa_display = g["coa_lawan"] or "-"
            if g["lines"]:
                if len(g["lines"]) == 1:
                    coa_display = g["lines"][0]["bsl_coa"]
                else:
                    coa_display = f"Split ({len(g['lines'])} baris)"
            
            printable_rows.append({
                "tanggal_cetak": date.fromisoformat(g["tanggal"][:10]).strftime("%d/%m/%Y"),
                "keterangan": g["keterangan"],
                "arah": g["arah"],
                "nominal_sen": g["nominal"],
                "saldo_sen": running_balance if g["status"] == "POSTED" else None,
                "coa_lawan": coa_display,
                "nama_pihak": g["nama_pihak"] or "-",
                "status": g["status"]
            })

        context = {
            "branch": branch_ctx,
            "document": {
                "type": "BANK_STATEMENT_REPORT",
                "title": "Laporan Mutasi Rekening Bank",
                "subtitle": f"{ba['bank_nama']} - {ba['no_rekening']} a.n. {ba['nama_rekening']}",
                "number": f"BS-{ba['kode']}-{start_date.replace('-', '')}",
                "date": end_date,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
                    {"label": "Status Filter", "value": status or "Semua"},
                    {"label": "Arah Filter", "value": arah or "Semua"},
                ],
            },
            "columns": [
                {"key": "tanggal_cetak", "label": "Tanggal", "width": "20mm"},
                {"key": "keterangan", "label": "Keterangan"},
                {"key": "arah", "label": "Arah", "width": "12mm", "align": "center"},
                {"key": "nominal_sen", "label": "Mutasi", "kind": "money", "align": "right", "width": "28mm"},
                {"key": "saldo_sen", "label": "Saldo Berjalan", "kind": "money", "align": "right", "width": "28mm"},
                {"key": "coa_lawan", "label": "COA Lawan", "width": "20mm"},
                {"key": "nama_pihak", "label": "Nama Pihak", "width": "25mm"},
                {"key": "status", "label": "Status", "width": "20mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Saldo Awal", "value": opening_balance, "kind": "money"},
                {"label": "Total Uang Masuk", "value": total_in, "kind": "money"},
                {"label": "Total Uang Keluar", "value": total_out, "kind": "money"},
                {"label": "Saldo Akhir", "value": running_balance, "kind": "money"},
            ],
            "total_sen": None,
            "notes": f"Ditampilkan {len(printable_rows)} transaksi.",
            "signatures": [],
            "generated_at": get_current_time_str(),
            "generated_by": "",
        }

        rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
        
        headers = {
            "Content-Disposition": f'inline; filename="Bank-Statement-{ba["kode"]}-{start_date}{rendered.extension}"',
            "X-Renderer-Version": rendered.renderer_version,
        }
        return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

# ==========================================
# TASK 4: EKSPOR MASTER DATA (PDF)
# ==========================================

MASTER_DATA_CONFIG = {
    "coa": {
        "table": "coa",
        "scope": "global",
        "title": "Daftar Chart of Accounts (COA)",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "Kode Akun", "width": "30mm"},
            {"key": "nama", "label": "Nama Akun"},
            {"key": "kategori", "label": "Kategori", "width": "40mm"},
            {"key": "status", "label": "Status", "width": "20mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "kategori": r["category_id"],
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "vendor": {
        "table": "vendors",
        "scope": "hq_master",
        "title": "Daftar Vendor / Pemasok",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "Kode", "width": "25mm"},
            {"key": "nama", "label": "Nama Vendor"},
            {"key": "telepon", "label": "Telepon", "width": "35mm"},
            {"key": "status", "label": "Status", "width": "20mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "telepon": r.get("no_telp") or "-",
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "customer": {
        "table": "customers",
        "scope": "hq_master",
        "title": "Daftar Pelanggan",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "Kode", "width": "25mm"},
            {"key": "nama", "label": "Nama Pelanggan"},
            {"key": "telepon", "label": "Telepon", "width": "35mm"},
            {"key": "status", "label": "Status", "width": "20mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "telepon": r.get("no_telp") or "-",
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "employee": {
        "table": "employees",
        "scope": "hq_master",
        "title": "Daftar Karyawan",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "ID", "width": "20mm"},
            {"key": "nama", "label": "Nama Karyawan"},
            {"key": "jabatan", "label": "Jabatan", "width": "40mm"},
            {"key": "status", "label": "Status", "width": "20mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "jabatan": r.get("jabatan") or "-",
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "worker": {
        "table": "workers",
        "scope": "hq_master",
        "title": "Daftar Tukang",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "ID", "width": "20mm"},
            {"key": "nama", "label": "Nama Tukang"},
            {"key": "spesialisasi", "label": "Spesialisasi", "width": "40mm"},
            {"key": "status", "label": "Status", "width": "20mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "spesialisasi": r.get("keahlian") or "-",
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "inventory": {
        "table": "inv_items",
        "scope": "hq_master",
        "title": "Daftar Barang Inventori",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "Kode", "width": "25mm"},
            {"key": "nama", "label": "Nama Barang"},
            {"key": "satuan", "label": "Satuan", "width": "20mm"},
            {"key": "jenis", "label": "Jenis", "width": "25mm"},
            {"key": "status", "label": "Status", "width": "20mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "satuan": r["satuan"],
            "jenis": r["jenis"],
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "fixed-asset": {
        "table": "fixed_assets",
        "scope": "branch",
        "select": "SELECT fa.*, ac.nama AS kategori_nama FROM fixed_assets fa LEFT JOIN asset_categories ac ON ac.id = fa.category_id",
        "branch_col": "fa.branch_id",
        "title": "Daftar Aset Tetap",
        "order": "fa.kode ASC",
        "columns": [
            {"key": "kode", "label": "Kode", "width": "25mm"},
            {"key": "nama", "label": "Nama Aset"},
            {"key": "kategori", "label": "Kategori", "width": "30mm"},
            {"key": "status", "label": "Status", "width": "25mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "kategori": r.get("kategori_nama") or str(r.get("category_id") or "-"),
            "status": r["status"]
        }
    },
    "cost-center": {
        "table": "cost_centers",
        "scope": "hq_master",
        "title": "Daftar Pusat Biaya",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "Kode", "width": "30mm"},
            {"key": "nama", "label": "Nama Pusat Biaya"},
            {"key": "status", "label": "Status", "width": "30mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "bank-account": {
        "table": "bank_accounts",
        "scope": "hq_master",
        "title": "Daftar Rekening Bank",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "Kode", "width": "25mm"},
            {"key": "nama_bank", "label": "Nama Bank", "width": "30mm"},
            {"key": "no_rekening", "label": "No. Rekening", "width": "40mm"},
            {"key": "atas_nama", "label": "Atas Nama"},
            {"key": "status", "label": "Status", "width": "20mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama_bank": r["bank_nama"],
            "no_rekening": r["no_rekening"],
            "atas_nama": r["nama_rekening"],
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "labor-group": {
        "table": "labor_groups",
        "scope": "branch",
        "title": "Daftar Grup Kerja",
        "order": "kode ASC",
        "columns": [
            {"key": "kode", "label": "Kode", "width": "30mm"},
            {"key": "nama_grup", "label": "Nama Grup"},
            {"key": "pimpinan", "label": "Pimpinan", "width": "40mm"},
            {"key": "status", "label": "Status", "width": "30mm"}
        ],
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama_grup": r["nama"],
            "pimpinan": r.get("mandor_worker_kode") or "-",
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "saldo-awal": {
        "table": "saldo_awal",
        "scope": "branch",
        "title": "Daftar Saldo Awal",
        "order": "coa_kode ASC",
        "columns": [
            {"key": "coa_kode", "label": "Kode Akun", "width": "30mm"},
            {"key": "debit", "label": "Debit", "kind": "money", "width": "40mm"},
            {"key": "credit", "label": "Kredit", "kind": "money", "width": "40mm"}
        ],
        "mapper": lambda r: {
            "coa_kode": r["coa_kode"],
            "debit": r.get("debit", 0),
            "credit": r.get("kredit", 0)
        }
    }
}

@router.get("/api/reports/pdf/master-data/{domain}")
def get_master_data_report_pdf(
    domain: str,
    output_format: str = "PDF"
):
    if domain not in MASTER_DATA_CONFIG:
        raise HTTPException(404, "Domain master data tidak valid")
        
    config = MASTER_DATA_CONFIG[domain]
    
    with db() as c:
        branch_id = get_current_branch_id(c)
        branch_ctx = _get_branch_context(c, branch_id)

        select_sql = config.get("select") or f"SELECT * FROM {config['table']}"
        scope = config.get("scope", "branch")
        if scope == "global":
            query = f"{select_sql} ORDER BY {config['order']}"
            rows_db = c.execute(query).fetchall()
        elif scope == "hq_master":
            target_branch_id = get_head_branch_id(c)
            branch_col = config.get("branch_col", "branch_id")
            if domain in ("employee", "worker") and branch_id != target_branch_id:
                query = f"{select_sql} WHERE {branch_col} IN (?, ?) ORDER BY {config['order']}"
                rows_db = c.execute(query, (branch_id, target_branch_id)).fetchall()
            else:
                query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
                rows_db = c.execute(query, (target_branch_id,)).fetchall()
        else:
            branch_col = config.get("branch_col", "branch_id")
            query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
            rows_db = c.execute(query, (branch_id,)).fetchall()
        
        printable_rows = [config["mapper"](row(r)) for r in rows_db]

        context = {
            "branch": branch_ctx,
            "document": {
                "type": "MASTER_DATA_LIST",
                "title": config["title"],
                "subtitle": "Daftar Master Data",
                "number": f"MD-{domain.upper()}-{get_current_date_str()[2:7].replace('-', '')}",
                "date": get_current_date_str(),
                "status": "POSTED",
                "metadata": [
                    {"label": "Total Record", "value": str(len(printable_rows))}
                ],
            },
            "columns": config["columns"],
            "rows": printable_rows,
            "totals": [],
            "total_sen": None,
            "notes": f"Ditampilkan {len(printable_rows)} baris data.",
            "signatures": [],
            "generated_at": get_current_time_str(),
            "generated_by": "",
        }

        rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
        
        headers = {
            "Content-Disposition": f'inline; filename="{domain}-list{rendered.extension}"',
            "X-Renderer-Version": rendered.renderer_version,
        }
        return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)


# ── FAKTUR PEMBELIAN / AP VOUCHER ─────────────────────────────────────────────

def _purchase_invoice_voucher_context(c, kode: str, generated_by: str = "") -> dict:
    branch_id = get_current_branch_id(c)
    inv = row(c.execute(
        """SELECT pi.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
                  b.telp as branch_telp, b.hp as branch_hp, v.nama as vendor_nama, v.alamat as vendor_alamat,
                  v.no_telp as vendor_telp, v.npwp as vendor_npwp,
                  jh.created_by as journal_created_by, jh.approved_by as journal_approved_by
           FROM purchase_invoices pi
           JOIN branches b ON pi.branch_id = b.branch_id
           LEFT JOIN vendors v ON pi.vendor_kode = v.kode
           LEFT JOIN journal_header jh ON jh.kode = pi.journal_kode AND jh.branch_id = pi.branch_id
           WHERE pi.kode = ? AND pi.branch_id = ?""", (kode, branch_id)
    ).fetchone())
    
    if not inv:
        raise HTTPException(404, "Faktur pembelian tidak ditemukan")
        
    branch_ctx = {
        "name": inv["branch_nama"],
        "address": "\n".join(value for value in (inv.get("branch_alamat"), inv.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (inv.get("branch_telp"), inv.get("branch_hp")) if value),
    }
    
    lines = c.execute(
        """SELECT pil.*, coa.nama as coa_nama, i.nama as item_nama
           FROM purchase_invoice_lines pil
           LEFT JOIN coa ON pil.coa_kode = coa.kode
           LEFT JOIN inv_items i ON pil.inv_item_kode = i.kode
           WHERE pil.header_kode = ? AND pil.branch_id = ?
           ORDER BY pil.id""", (kode, branch_id)
    ).fetchall()
    
    printable_rows = []
    line_total = 0
    for l in lines:
        r = row(l)
        nominal = int(r.get("nominal") or 0)
        line_total += nominal
        printable_rows.append({
            "no": r["id"],
            "keterangan": r.get("keterangan") or r.get("item_nama") or r.get("coa_nama") or "-",
            "coa": f"{r.get('coa_kode') or ''} - {r.get('coa_nama') or ''}".strip(" -"),
            "qty": float(r.get("qty") or 1),
            "satuan": r.get("satuan") or "-",
            "nominal": nominal,
        })
        
    total_sen = int(inv.get("total") or 0)
    raw_dpp_sen = int(inv.get("total_before_tax") or 0)
    total_tax_hdr = int(inv.get("total_tax") or 0)

    # [OVERRIDE FROZEN FILE — TIKET T-02 & T-10 K-13, 2026-11-19]
    # Pisahkan PPN, PB1, vs PPh secara eksak & tampilkan Bruto/Diskon bila ada diskon baris (F-61).
    line_bruto_sen = sum(int(l.get("nominal") or 0) for l in lines)
    line_diskon_sen = sum(int(l.get("nominal_diskon") or 0) for l in lines)
    line_net = line_bruto_sen - line_diskon_sen
    dpp_sen = line_net if lines else raw_dpp_sen
    ppn_sen, pb1_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
        c, "purchase_invoice_line_taxes", kode, dpp_sen, total_tax_hdr, total_sen
    )

    if lines:
        expected_total = line_net + ppn_sen + pb1_sen - pph_sen
        if total_sen != expected_total:
            raise HTTPException(409, f"Total faktur ({total_sen}) tidak seimbang dengan rincian ({expected_total})")
    elif total_sen != (dpp_sen + ppn_sen + pb1_sen - pph_sen):
        raise HTTPException(409, f"Total faktur ({total_sen}) tidak seimbang dengan rincian ({dpp_sen})")

    ap_totals = []
    if line_diskon_sen > 0:
        ap_totals.append({"label": "Total Bruto", "value": line_bruto_sen, "kind": "money"})
        ap_totals.append({"label": "Diskon", "value": -line_diskon_sen, "kind": "money"})
    ap_totals.append({"label": "DPP", "value": dpp_sen, "kind": "money"})
    if ppn_sen > 0:
        ap_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
    if pb1_sen > 0:
        ap_totals.append({"label": "PB1", "value": pb1_sen, "kind": "money"})
    if pph_sen > 0:
        ap_totals.append({"label": "Potongan PPh", "value": -pph_sen, "kind": "money"})
    ap_totals.append({"label": "Total Tagihan", "value": total_sen, "kind": "money"})

    raw_status = (inv.get("status") or "").upper()
    if raw_status == "VOID":
        doc_status = "VOID"
    elif inv.get("journal_kode") and raw_status in ("OUTSTANDING", "PARTIAL", "LUNAS", "PAID", "POSTED"):
        doc_status = "POSTED"
    elif raw_status == "DRAFT" or not inv.get("journal_kode"):
        doc_status = "DRAFT"
    else:
        doc_status = "POSTED"
    
    return {
        "branch": branch_ctx,
        "document": {
            "type": "AP_VOUCHER",
            "title": "Bukti Verifikasi Tagihan Pembelian",
            "subtitle": "Faktur Pembelian (Accounts Payable)",
            "number": inv["kode"],
            "date": inv["tanggal"],
            "status": doc_status,
            "metadata": [
                {"label": "Vendor", "value": f"{inv.get('vendor_kode')} - {inv.get('vendor_nama') or ''}".strip(" -")},
                {"label": "NPWP Vendor", "value": inv.get("vendor_npwp") or "-"},
                {"label": "Jatuh Tempo", "value": inv.get("tanggal_jatuh") or "-"},
                {"label": "No. Ref Eksternal", "value": inv.get("no_ref_eksternal") or "-"},
            ],
        },
        "columns": [
            {"key": "no", "label": "No", "width": "12mm", "align": "center"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "coa", "label": "Akun Biaya / COA", "width": "45mm"},
            {"key": "qty", "label": "Qty", "width": "18mm", "align": "right"},
            {"key": "satuan", "label": "Satuan", "width": "18mm"},
            {"key": "nominal", "label": "Nominal", "kind": "money", "align": "right", "width": "35mm"},
        ],
        "rows": printable_rows,
        "totals": ap_totals,
        "total_sen": total_sen,
        "notes": inv.get("keterangan") or "",
        "signatures": [
            {"role": "Dibuat oleh", "name": inv.get("journal_created_by") or inv.get("created_by") or "Staff"},
            {"role": "Diperiksa oleh", "name": ""},
            {"role": "Disetujui oleh", "name": inv.get("journal_approved_by") or ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

@router.get("/api/purchase/invoices/{kode}/ap-voucher-preview")
def preview_ap_voucher_pdf(kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _purchase_invoice_voucher_context(c, kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "ap-voucher"
            headers = {
                "Content-Disposition": f'inline; filename="AP-VOUCHER-{safe_kode}-PREVIEW{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/api/purchase/invoices/{kode}/ap-voucher-print")
def print_ap_voucher_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from core.audit_service import render_and_record_document
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _purchase_invoice_voucher_context(c, kode, generated_by=user["username"])
            if context["document"]["status"] == "DRAFT":
                raise HTTPException(409, "Faktur pembelian belum diposting; gunakan preview untuk memeriksa draft")
            rendered, audit = render_and_record_document(
                c,
                source_table="purchase_invoices",
                document_type="AP_VOUCHER",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=user["username"],
                output_format=output_format,
                metadata={"status": context["document"]["status"]},
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "ap-voucher"
            headers = {
                "Content-Disposition": f'attachment; filename="AP-VOUCHER-{safe_kode}{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
                "X-Print-Copy-No": str(audit["copy_no"]),
                "X-Print-Kind": audit["print_kind"],
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")


# ── BUKTI PEMBAYARAN HUTANG / DISBURSEMENT SLIP ──────────────────────────────

def _purchase_payment_disbursement_context(c, kode: str, generated_by: str = "") -> dict:
    branch_id = get_current_branch_id(c)
    head_branch_id = get_head_branch_id(c)
    pmt = row(c.execute(
        """SELECT p.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
                  b.telp as branch_telp, b.hp as branch_hp, v.nama as vendor_nama,
                  ba.bank_nama, jh.created_by as journal_created_by, jh.approved_by as journal_approved_by
           FROM payment_out_header p
           JOIN branches b ON p.branch_id = b.branch_id
           LEFT JOIN vendors v ON p.vendor_kode = v.kode
           LEFT JOIN bank_accounts ba ON ba.kode = p.bank_account_kode AND ba.branch_id = ?
           LEFT JOIN journal_header jh ON jh.kode = p.journal_kode AND jh.branch_id = p.branch_id
           WHERE p.kode = ? AND p.branch_id = ?""", (head_branch_id, kode, branch_id)
    ).fetchone())
    
    if not pmt:
        raise HTTPException(404, "Pembayaran hutang tidak ditemukan")
        
    branch_ctx = {
        "name": pmt["branch_nama"],
        "address": "\n".join(value for value in (pmt.get("branch_alamat"), pmt.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (pmt.get("branch_telp"), pmt.get("branch_hp")) if value),
    }
    
    lines = [row(l) for l in c.execute(
        """SELECT pl.*, pi.keterangan as inv_keterangan, pi.tanggal as inv_tanggal
           FROM payment_out_lines pl
           LEFT JOIN purchase_invoices pi ON pl.purchase_invoice_kode = pi.kode
           WHERE pl.header_kode = ? AND pl.branch_id = ?
           ORDER BY pl.id""", (kode, branch_id)
    ).fetchall()]

    inv_kodes = list(dict.fromkeys(r["purchase_invoice_kode"] for r in lines if r.get("purchase_invoice_kode")))
    inv_vendor_map: dict[str, str] = {}
    if inv_kodes:
        for chunk in iter_chunks(inv_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            for inv_r in c.execute(
                f"SELECT kode, vendor_kode FROM purchase_invoices WHERE kode IN ({ph}) AND branch_id=?",
                (*chunk, branch_id),
            ).fetchall():
                inv_vendor_map[inv_r["kode"]] = inv_r["vendor_kode"]

    printable_rows = []
    allocated_sum = 0
    for r in lines:
        inv_kode = r.get("purchase_invoice_kode")
        if inv_kode:
            if inv_kode not in inv_vendor_map or inv_vendor_map[inv_kode] != pmt["vendor_kode"]:
                raise HTTPException(409, f"Faktur {inv_kode} bukan dokumen milik vendor {pmt['vendor_kode']}")
        nominal = int(r.get("nominal_alokasi") or 0)
        allocated_sum += nominal
        printable_rows.append({
            "no": r["id"],
            "invoice": r.get("purchase_invoice_kode") or "-",
            "keterangan": r.get("keterangan") or r.get("inv_keterangan") or "Pelunasan Tagihan",
            "nominal": nominal,
        })
        
    total_sen = int(pmt.get("nominal_total") or 0)
    if allocated_sum != total_sen:
        raise HTTPException(409, f"Total alokasi ({allocated_sum}) tidak sama dengan total pembayaran ({total_sen})")
    
    raw_status = (pmt.get("status") or "").upper()
    if raw_status == "VOID":
        doc_status = "VOID"
    elif raw_status == "POSTED":
        doc_status = "POSTED"
    else:
        doc_status = "DRAFT"
    
    return {
        "branch": branch_ctx,
        "document": {
            "type": "AP_DISBURSEMENT_SLIP",
            "title": "Bukti Pembayaran Hutang Usaha",
            "subtitle": "Pengeluaran Kas/Bank",
            "number": pmt["kode"],
            "date": pmt["tanggal"],
            "status": doc_status,
            "metadata": [
                {"label": "Dibayarkan kepada", "value": f"{pmt.get('vendor_kode') or ''} - {pmt.get('vendor_nama') or ''}".strip(" -")},
                {"label": "Metode Pembayaran", "value": pmt.get("payment_method_kode") or "-"},
                {"label": "Rekening Bank", "value": f"{pmt.get('bank_account_kode') or ''} - {pmt.get('bank_nama') or ''}".strip(" -") or "-"},
                {"label": "No. Referensi", "value": pmt.get("no_ref_eksternal") or "-"},
            ],
        },
        "columns": [
            {"key": "no", "label": "No", "width": "12mm", "align": "center"},
            {"key": "invoice", "label": "No. Faktur", "width": "35mm"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "nominal", "label": "Alokasi Bayar", "kind": "money", "align": "right", "width": "35mm"},
        ],
        "rows": printable_rows,
        "totals": [
            {"label": "Total Pembayaran", "value": total_sen, "kind": "money"},
        ],
        "total_sen": total_sen,
        "notes": pmt.get("keterangan") or "",
        "signatures": [
            {"role": "Dibayarkan oleh", "name": pmt.get("created_by") or pmt.get("journal_created_by") or "Kasir"},
            {"role": "Diterima oleh", "name": pmt.get("vendor_nama") or ""},
            {"role": "Disetujui oleh", "name": pmt.get("journal_approved_by") or ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

@router.get("/api/purchase/payments-out/{kode}/disbursement-preview")
def preview_purchase_payment_disbursement_pdf(kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _purchase_payment_disbursement_context(c, kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payment-disbursement"
            headers = {
                "Content-Disposition": f'inline; filename="PMT-{safe_kode}-PREVIEW{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/api/purchase/payments-out/{kode}/disbursement-print")
def print_purchase_payment_disbursement_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from core.audit_service import render_and_record_document
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _purchase_payment_disbursement_context(c, kode, generated_by=user["username"])
            if context["document"]["status"] == "DRAFT":
                raise HTTPException(409, "Dokumen pembayaran belum diposting")
            rendered, audit = render_and_record_document(
                c,
                source_table="payment_out_header",
                document_type="AP_DISBURSEMENT_SLIP",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=user["username"],
                output_format=output_format,
                metadata={"status": context["document"]["status"]},
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payment-disbursement"
            headers = {
                "Content-Disposition": f'attachment; filename="PMT-{safe_kode}{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
                "X-Print-Copy-No": str(audit["copy_no"]),
                "X-Print-Kind": audit["print_kind"],
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")


# ── FAKTUR PENJUALAN / COMMERCIAL INVOICE ─────────────────────────────────────

def _map_doc_status(raw: str) -> str:
    """[OVERRIDE bagian 13d] Map status bisnis invoice (OUTSTANDING/PARTIAL/LUNAS)
    ke status render dokumen (DRAFT/POSTED/VOID) yang dibatasi pdf_generator."""
    s = (raw or "").upper()
    if s == "VOID":
        return "VOID"
    if s == "DRAFT":
        return "DRAFT"
    return "POSTED"


def _sales_invoice_context(c, kode: str, generated_by: str = "") -> dict:
    branch_id = get_current_branch_id(c)
    inv = row(c.execute(
        """SELECT si.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
                  b.telp as branch_telp, b.hp as branch_hp, cust.nama as customer_nama, cust.alamat as customer_alamat,
                  cust.no_telp as customer_telp, cust.npwp as customer_npwp,
                  pt.hari_jatuh_tempo as term_hari
           FROM sales_invoices si
           JOIN branches b ON si.branch_id = b.branch_id
           LEFT JOIN customers cust ON si.customer_kode = cust.kode
           LEFT JOIN payment_terms pt ON si.payment_term_kode = pt.kode
           WHERE si.kode = ? AND si.branch_id = ?""", (kode, branch_id)
    ).fetchone())
    
    if not inv:
        raise HTTPException(404, "Faktur penjualan tidak ditemukan")
        
    branch_ctx = {
        "name": inv["branch_nama"],
        "address": "\n".join(value for value in (inv.get("branch_alamat"), inv.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (inv.get("branch_telp"), inv.get("branch_hp")) if value),
    }
    
    lines = c.execute(
        """SELECT sil.*, coa.nama as coa_nama, i.nama as item_nama
           FROM sales_invoice_lines sil
           LEFT JOIN coa ON sil.coa_kode = coa.kode
           LEFT JOIN inv_items i ON sil.inv_item_kode = i.kode
           WHERE sil.header_kode = ? AND sil.branch_id = ?
           ORDER BY sil.id""", (kode, branch_id)
    ).fetchall()
    
    printable_rows = []
    for l in lines:
        r = row(l)
        qty = float(r.get("qty") or 1)
        nom = int(r.get("nominal") or 0)
        harga = int(nom / qty) if qty else nom
        printable_rows.append({
            "no": r["id"],
            "keterangan": r.get("keterangan") or r.get("item_nama") or r.get("coa_nama") or "-",
            "qty": qty,
            "satuan": r.get("satuan") or "-",
            "harga": harga,
            "nominal": nom,
        })
        
    total_sen = int(inv.get("total") or 0)
    # [OVERRIDE FROZEN FILE — TIKET T-02 & T-10 K-13, 2026-11-19]
    # Gunakan ppn_sen, pb1_sen & pph_sen eksak berbasis tax_rates JOIN tax_jenis dan tampilkan Bruto/Diskon bila ada diskon (F-61).
    lines_bruto_sen = sum(int(l.get("nominal") or 0) for l in lines)
    lines_diskon_sen = sum(int(l.get("nominal_diskon") or 0) for l in lines)
    lines_net_sen = lines_bruto_sen - lines_diskon_sen
    dpp_sen = lines_net_sen if lines else int(inv.get("total_before_tax") or 0)
    ppn_sen, pb1_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
        c, "sales_invoice_line_taxes", kode, dpp_sen, int(inv.get("total_tax") or 0), total_sen
    )
    expected_total_sen = lines_net_sen + ppn_sen + pb1_sen - pph_sen
    if expected_total_sen != total_sen:
        raise HTTPException(
            409,
            f"Total faktur ({total_sen}) tidak sama dengan DPP+pajak baris ({expected_total_sen}).",
        )

    sales_totals = []
    if lines_diskon_sen > 0:
        sales_totals.append({"label": "Total Bruto", "value": lines_bruto_sen, "kind": "money"})
        sales_totals.append({"label": "Diskon", "value": -lines_diskon_sen, "kind": "money"})
    sales_totals.append({"label": "DPP", "value": dpp_sen, "kind": "money"})
    if ppn_sen > 0:
        sales_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
    if pb1_sen > 0:
        sales_totals.append({"label": "PB1", "value": pb1_sen, "kind": "money"})
    if pph_sen > 0:
        sales_totals.append({"label": "Potongan PPh", "value": -pph_sen, "kind": "money"})
    sales_totals.append({"label": "Total Tagihan", "value": total_sen, "kind": "money"})
    
    return {
        "branch": branch_ctx,
        "document": {
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13d] FIX drift:
            # type/title mengikuti kontrak dokumen resmi (COMMERCIAL_SALES_INVOICE /
            # 'Faktur Penjualan Komersial'); status invoice dipetakan ke status
            # render (DRAFT/POSTED/VOID) karena OUTSTANDING/PARTIAL/LUNAS = sudah
            # diposting secara bisnis.
            "type": "COMMERCIAL_SALES_INVOICE",
            "title": "Faktur Penjualan Komersial",
            "subtitle": "Commercial Sales Invoice",
            "number": inv["kode"],
            "date": inv["tanggal"],
            "status": _map_doc_status(inv.get("status") or "OUTSTANDING"),
            "metadata": [
                {"label": "Pelanggan / Klien", "value": f"{inv.get('customer_kode')} - {inv.get('customer_nama') or ''}".strip(" -")},
                {"label": "NPWP Klien", "value": inv.get("customer_npwp") or "-"},
                {"label": "Jatuh Tempo", "value": inv.get("tanggal_jatuh") or "-"},
                # [OVERRIDE bagian 13e] termin pembayaran pada metadata (kontrak:
                # 'NET14' dan '14 hari' harus tampil pada dokumen).
                {"label": "Termin Pembayaran", "value": (
                    f"{inv.get('payment_term_kode')} ({inv.get('term_hari')} hari)"
                    if inv.get("payment_term_kode") and inv.get("term_hari")
                    else (inv.get("payment_term_kode") or "-")
                )},
                {"label": "No. PO / Ref", "value": inv.get("no_po_customer") or inv.get("no_ref_eksternal") or "-"},
            ],
        },
        "columns": [
            {"key": "no", "label": "No", "width": "12mm", "align": "center"},
            {"key": "keterangan", "label": "Deskripsi Barang / Jasa"},
            {"key": "qty", "label": "Qty", "width": "18mm", "align": "right"},
            {"key": "satuan", "label": "Satuan", "width": "18mm"},
            {"key": "harga", "label": "Harga Satuan", "kind": "money", "align": "right", "width": "30mm"},
            {"key": "nominal", "label": "Total", "kind": "money", "align": "right", "width": "35mm"},
        ],
        "rows": printable_rows,
        "totals": sales_totals,
        "total_sen": total_sen,
        "notes": inv.get("keterangan") or "Pembayaran dapat ditransfer ke rekening resmi perusahaan.",
        "signatures": [
            {"role": "Dibuat oleh", "name": inv.get("created_by") or "Sales"},
            {"role": "Disetujui oleh", "name": ""},
            {"role": "Penerima / Klien", "name": inv.get("customer_nama") or ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

@router.get("/api/sales/invoices/{kode}/commercial-invoice-preview")
def preview_commercial_invoice_pdf(kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _sales_invoice_context(c, kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "sales-invoice"
            headers = {
                "Content-Disposition": f'inline; filename="INV-{safe_kode}-PREVIEW{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/api/sales/invoices/{kode}/commercial-invoice-print")
def print_commercial_invoice_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from core.audit_service import render_and_record_document
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _sales_invoice_context(c, kode, generated_by=user["username"])
            # [OVERRIDE bagian 13d] Guard draft (kontrak: cetak resmi faktur yang
            # belum diposting harus ditolak 409).
            if context["document"]["status"] == "DRAFT":
                raise HTTPException(409, "Faktur masih DRAFT dan belum diposting; tidak dapat dicetak resmi.")
            rendered, audit = render_and_record_document(
                c,
                source_table="sales_invoices",
                document_type="COMMERCIAL_SALES_INVOICE",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=user["username"],
                output_format=output_format,
                metadata={"status": context["document"]["status"]},
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "sales-invoice"
            headers = {
                "Content-Disposition": f'attachment; filename="INV-{safe_kode}{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
                "X-Print-Copy-No": str(audit["copy_no"]),
                "X-Print-Kind": audit["print_kind"],
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")


# ── PENERIMAAN PIUTANG / SALES RECEIPT ────────────────────────────────────────

def _sales_payment_receipt_context(c, kode: str, generated_by: str = "") -> dict:
    pmt = row(c.execute(
        """SELECT p.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
                  b.telp as branch_telp, b.hp as branch_hp, cust.nama as customer_nama
           FROM payment_in_header p
           JOIN branches b ON p.branch_id = b.branch_id
           LEFT JOIN customers cust ON p.customer_kode = cust.kode
           WHERE p.kode = ?""", (kode,)
    ).fetchone())
    
    if not pmt:
        raise HTTPException(404, "Penerimaan pembayaran tidak ditemukan")

    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13c] Branch isolation:
    # dokumen milik cabang lain tidak boleh dirender/dicetak dari node ini
    # (kontrak test_official_sales_receipt — 404, bukan 409/200).
    if int(pmt.get("branch_id") or 0) != get_current_branch_id(c):
        raise HTTPException(404, "Penerimaan pembayaran tidak ditemukan")
        
    branch_ctx = {
        "name": pmt["branch_nama"],
        "address": "\n".join(value for value in (pmt.get("branch_alamat"), pmt.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (pmt.get("branch_telp"), pmt.get("branch_hp")) if value),
    }
    
    # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
    # Dukung referensi pl.link_01 (kwitansi proyek) dan potongan PPh Bupot di link_02 JSON.
    import json as _json
    lines = c.execute(
        """SELECT pl.*,
                  si.keterangan as inv_keterangan, si.tanggal as inv_tanggal,
                  kw.keterangan as kw_keterangan, kw.tanggal as kw_tanggal
           FROM payment_in_lines pl
           LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
           LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
           WHERE pl.header_kode = ?
           ORDER BY pl.id""", (kode,)
    ).fetchall()
    
    printable_rows = []
    total_pph_sen = 0
    for l in lines:
        r = row(l)
        doc_kode = r.get("sales_invoice_kode") or r.get("link_01") or "-"
        is_kwt = bool(r.get("link_01") and not r.get("sales_invoice_kode"))
        default_ket = "Pembayaran Kwitansi Proyek" if is_kwt else "Pembayaran Faktur Penjualan"
        line_pph_sen = 0
        raw_l2 = r.get("link_02") or ""
        if isinstance(raw_l2, str) and raw_l2.strip().startswith("{"):
            try:
                meta = _json.loads(raw_l2)
                if isinstance(meta, dict):
                    line_pph_sen = int(meta.get("potongan_pph_sen") or 0)
            except Exception:
                line_pph_sen = 0
        total_pph_sen += max(0, line_pph_sen)
        printable_rows.append({
            "no": r["id"],
            "invoice": doc_kode,
            "keterangan": r.get("keterangan") or r.get("inv_keterangan") or r.get("kw_keterangan") or default_ket,
            "nominal": int(r.get("nominal_alokasi") or 0),
        })
        
    total_sen = int(pmt.get("nominal_total") or 0)
    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13b] Guard fail-closed
    # (kontrak test_official_sales_receipt): hanya penerimaan POSTED dan seimbang
    # dengan alokasi faktur/kwitansi (+ potongan PPh jika ada) yang boleh dicetak resmi.
    status_val = (pmt.get("status") or "POSTED").upper()
    if status_val != "POSTED":
        raise HTTPException(
            409,
            f"Penerimaan berstatus {status_val}; hanya dokumen yang telah diposting yang dapat dicetak resmi.",
        )
    alloc_total_sen = sum(int(r["nominal"]) for r in printable_rows)
    if alloc_total_sen != (total_sen + total_pph_sen):
        raise HTTPException(
            409,
            f"Total penerimaan ({total_sen}) + PPh ({total_pph_sen}) tidak sama dengan jumlah alokasi faktur ({alloc_total_sen}).",
        )

    totals_rows = (
        [
            {"label": "Total Piutang Dilunaskan", "value": alloc_total_sen, "kind": "money"},
            {"label": "Potongan PPh (Bukti Potong)", "value": -total_pph_sen, "kind": "money"},
            {"label": "Total Penerimaan Kas/Bank", "value": total_sen, "kind": "money"},
        ]
        if total_pph_sen > 0
        else [{"label": "Total Penerimaan", "value": total_sen, "kind": "money"}]
    )

    return {
        "branch": branch_ctx,
        "document": {
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13] FIX
            # drift identitas dokumen: type & title memakai nama generik
            # CASH_BANK_RECEIPT / 'Pembayaran'; kontrak dokumen resmi:
            # OFFICIAL_SALES_RECEIPT / 'Kwitansi Penerimaan Penjualan'.
            "type": "OFFICIAL_SALES_RECEIPT",
            "title": "Kwitansi Penerimaan Penjualan",
            "subtitle": "Penerimaan Kas/Bank (Accounts Receivable)",
            "number": pmt["kode"],
            "date": pmt["tanggal"],
            "status": pmt.get("status") or "POSTED",
            "metadata": [
                {"label": "Diterima dari", "value": f"{pmt.get('customer_kode') or ''} - {pmt.get('customer_nama') or ''}".strip(" -")},
                {"label": "Metode Pembayaran", "value": pmt.get("payment_method_kode") or "-"},
                {"label": "Rekening Bank", "value": pmt.get("bank_account_kode") or "-"},
                {"label": "No. Referensi", "value": pmt.get("no_ref_eksternal") or "-"},
            ],
        },
        "columns": [
            {"key": "no", "label": "No", "width": "12mm", "align": "center"},
            {"key": "invoice", "label": "No. Dokumen", "width": "35mm"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "nominal", "label": "Jumlah Dilunaskan", "kind": "money", "align": "right", "width": "35mm"},
        ],
        "rows": printable_rows,
        "totals": totals_rows,
        "total_sen": total_sen,
        "total_pph_sen": total_pph_sen,
        "notes": pmt.get("keterangan") or "",
        "signatures": [
            {"role": "Diterima oleh", "name": pmt.get("created_by") or "Kasir"},
            {"role": "Disetor oleh", "name": pmt.get("customer_nama") or ""},
            {"role": "Mengetahui", "name": ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

@router.get("/api/sales/payments-in/{kode}/receipt-preview")
def preview_sales_payment_receipt_pdf(kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _sales_payment_receipt_context(c, kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payment-receipt"
            headers = {
                "Content-Disposition": f'inline; filename="RCPT-{safe_kode}-PREVIEW{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/api/sales/payments-in/{kode}/receipt-print")
def print_sales_payment_receipt_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from core.audit_service import render_and_record_document
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _sales_payment_receipt_context(c, kode, generated_by=user["username"])
            rendered, audit = render_and_record_document(
                c,
                source_table="payment_in_header",
                document_type="OFFICIAL_SALES_RECEIPT",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=user["username"],
                output_format=output_format,
                metadata={"status": context["document"]["status"]},
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "payment-receipt"
            headers = {
                "Content-Disposition": f'attachment; filename="RCPT-{safe_kode}{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
                "X-Print-Copy-No": str(audit["copy_no"]),
                "X-Print-Kind": audit["print_kind"],
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")


# ── REGISTER FAKTUR PEMBELIAN (PURCHASE INVOICE REGISTER) ─────────────────────

# [OVERRIDE FROZEN FILE — TIKET T-02, 2026-11-19]
@router.get("/api/purchase/reports/invoice-register/pdf")
def get_purchase_invoice_register_pdf(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    output_format: str = "PDF"
):
    _validate_pdf_register_date_range(start_date, end_date)
    with db() as c:
        branch_id = get_current_branch_id(c)
        branch_ctx = _get_branch_context(c, branch_id)

        query = """
            SELECT p.tanggal, p.kode, v.nama AS vendor_nama, p.status,
                   COALESCE(ln.net_dpp_sen, p.total_before_tax, 0) AS dpp_sen,
                   p.total_tax, p.total,
                   COALESCE(tx.tax_row_count, 0) AS tax_row_count,
                   COALESCE(tx.ppn_sen, 0) AS ppn_sen,
                   COALESCE(tx.pb1_sen, 0) AS pb1_sen,
                   COALESCE(tx.pph_sen, 0) AS pph_sen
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
            
        query += " ORDER BY p.tanggal ASC, p.kode ASC LIMIT 2000"
        
        rows_db = c.execute(query, params).fetchall()
        
        printable_rows = []
        sum_dpp = 0
        sum_ppn = 0
        sum_pb1 = 0
        sum_pph = 0
        sum_total = 0
        
        # ==============================================================================
        # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # status_labels = {
        #     "OUTSTANDING": "Belum Lunas",
        #     "PARTIAL": "Bayar Sebagian",
        #     "LUNAS": "Lunas",
        #     "PAID": "Lunas",
        #     "VOID": "Void"
        # }
        # ==============================================================================
        
        for record in rows_db:
            r = row(record)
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
            
            printable_rows.append({
                "tanggal_cetak": date.fromisoformat(r["tanggal"][:10]).strftime("%d/%m/%Y"),
                "kode": r["kode"],
                "vendor_nama": r.get("vendor_nama") or "-",
                # ==============================================================================
                # [CONSOLIDATED TO core.enums.TransactionStatus.get_indonesian_label]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # "status_cetak": status_labels.get(r.get("status"), r.get("status")),
                # ==============================================================================
                "status_cetak": TransactionStatus.get_indonesian_label(r.get("status")),
                "dpp_sen": dpp,
                "ppn_sen": ppn,
                "pb1_sen": pb1,
                "pph_sen": pph,
                "total_sen": total
            })

        context = {
            "branch": branch_ctx,
            "document": {
                "type": "PURCHASE_INVOICE_REGISTER",
                "title": "Register Faktur Pembelian",
                "subtitle": "Accounts Payable Invoice Register",
                "number": f'PUR-REG/{start_date.replace("-", "")}-{end_date.replace("-", "")}',
                "date": end_date,
                "status": "POSTED",
                "orientation": "landscape",
                "metadata": [
                    {"label": "Periode", "value": f"{start_date} s.d. {end_date}"},
                    {"label": "Vendor", "value": vendor_kode or "Semua Vendor"},
                    {"label": "Status", "value": status or "Semua kecuali VOID"},
                ],
            },
            "columns": [
                {"key": "tanggal_cetak", "label": "Tanggal", "width": "22mm"},
                {"key": "kode", "label": "No. Faktur", "width": "32mm"},
                {"key": "vendor_nama", "label": "Vendor / Pemasok"},
                {"key": "status_cetak", "label": "Status", "width": "22mm"},
                {"key": "dpp_sen", "label": "DPP", "kind": "money", "align": "right", "width": "26mm"},
                {"key": "ppn_sen", "label": "PPN", "kind": "money", "align": "right", "width": "24mm"},
                {"key": "pb1_sen", "label": "PB1", "kind": "money", "align": "right", "width": "24mm"},
                {"key": "pph_sen", "label": "PPh", "kind": "money", "align": "right", "width": "24mm"},
                {"key": "total_sen", "label": "Total Tagihan", "kind": "money", "align": "right", "width": "28mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total DPP", "value": sum_dpp, "kind": "money"},
                {"label": "Total PPN", "value": sum_ppn, "kind": "money"},
                {"label": "Total PB1", "value": sum_pb1, "kind": "money"},
                {"label": "Total PPh", "value": sum_pph, "kind": "money"},
                {"label": "Total Pembelian", "value": sum_total, "kind": "money"},
            ],
            "total_sen": None,
            "notes": f"{len(printable_rows)} faktur sesuai filter.",
            "signatures": [],
            "generated_at": get_current_time_str(),
            "generated_by": "",
        }

        rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
        
        headers = {
            "Content-Disposition": f'inline; filename="Purchase-Register-{start_date}-to-{end_date}{rendered.extension}"',
            "X-Renderer-Version": rendered.renderer_version,
        }
        return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)


# ── SLIP REKAP KLIP NOTA FISIK (A5 LANDSCAPE MULTI-NOTA) ─────────────────────

def _purchase_slip_klip_context(
    c,
    start_kode: Optional[str] = None,
    end_kode: Optional[str] = None,
    kodes: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    generated_by: str = "",
) -> dict:
    kode_list = [k.strip() for k in (kodes or "").split(",") if k.strip()] if kodes else []
    has_kodes = bool(kode_list)
    has_kode_range = bool(start_kode and start_kode.strip() and end_kode and end_kode.strip())
    has_date_range = bool(start_date and start_date.strip() and end_date and end_date.strip())
    if not (has_kodes or has_kode_range or has_date_range):
        raise HTTPException(
            400,
            "Minimal satu filter (daftar kode, rentang kode, atau rentang tanggal) wajib diisi.",
        )

    branch_id = get_current_branch_id(c)
    branch = row(c.execute("SELECT * FROM branches WHERE branch_id = ?", (branch_id,)).fetchone())
    branch_ctx = {
        "name": branch.get("nama") or "KANTOR PUSAT COFFEECO",
        "address": branch.get("alamat") or "",
        "contact": branch.get("telp") or branch.get("hp") or "",
    }

    if has_kodes:
        rows = []
        unique_kodes = list(dict.fromkeys(kode_list))
        if len(unique_kodes) > 2000:
            raise HTTPException(400, "Maksimal 2.000 kode nota per permintaan cetak Slip Klip.")
        for chunk in iter_chunks(unique_kodes, 500):
            placeholders = ",".join("?" for _ in chunk)
            query = f"""
                SELECT pi.*, v.nama as vendor_nama
                FROM purchase_invoices pi
                LEFT JOIN vendors v ON pi.vendor_kode = v.kode
                WHERE pi.branch_id = ? AND pi.kode IN ({placeholders})
                ORDER BY pi.kode ASC
            """
            rows.extend(row(r) for r in c.execute(query, [branch_id, *chunk]).fetchall())
        rows.sort(key=lambda r: r["kode"])
    else:
        where_clauses = ["pi.branch_id = ?"]
        params = [branch_id]
        if has_kode_range:
            where_clauses.append("pi.kode >= ? AND pi.kode <= ?")
            params.extend([start_kode.strip(), end_kode.strip()])
        elif has_date_range:
            _validate_pdf_register_date_range(start_date.strip(), end_date.strip())
            where_clauses.append("pi.tanggal >= ? AND pi.tanggal <= ?")
            params.extend([start_date.strip(), end_date.strip()])

        where_sql = " AND ".join(where_clauses)
        query = f"""
            SELECT pi.*, v.nama as vendor_nama
            FROM purchase_invoices pi
            LEFT JOIN vendors v ON pi.vendor_kode = v.kode
            WHERE {where_sql}
            ORDER BY pi.kode ASC
            LIMIT 2000
        """
        rows = [row(r) for r in c.execute(query, params).fetchall()]

    items = []
    total_aktif_sen = 0
    active_count = 0
    void_count = 0
    ada_count = 0
    hilang_count = 0
    belum_count = 0

    for r in rows:
        is_void = (r.get("status") == "VOID")
        nota_status = r.get("nota_fisik_status") or "BELUM"
        if is_void:
            void_count += 1
            total_sen = 0
        else:
            active_count += 1
            total_sen = int(r.get("total") or 0)
            total_aktif_sen += total_sen
            if nota_status == "ADA":
                ada_count += 1
            elif nota_status == "HILANG":
                hilang_count += 1
            else:
                belum_count += 1

        items.append({
            "kode": r["kode"],
            "tanggal": r["tanggal"],
            "no_ref_eksternal": r.get("no_ref_eksternal") or "",
            "vendor_nama": r.get("vendor_nama") or r.get("vendor_kode") or "-",
            "keterangan": r.get("keterangan") or "",
            "cost_center": r.get("cost_center") or "",
            "total_sen": total_sen,
            "nota_fisik_status": nota_status,
            "nota_fisik_catatan": r.get("nota_fisik_catatan") or "",
            "is_void": is_void,
            "void_reason": r.get("void_reason") or "",
        })

    number_range = "KOSONG"
    if items:
        first_k = items[0]["kode"]
        last_k = items[-1]["kode"]
        number_range = f"{first_k} s/d {last_k}" if first_k != last_k else first_k

    return {
        "branch": branch_ctx,
        "document": {
            "type": "SLIP_KLIP_NOTA",
            "title": "Slip Rekap Bukti Klip Nota",
            "number": number_range,
            "number_range": number_range,
            "date": get_current_date_str(),
            "status": "POSTED",
        },
        "items": items,
        "active_count": active_count,
        "void_count": void_count,
        "total_aktif_sen": total_aktif_sen,
        "ada_count": ada_count,
        "hilang_count": hilang_count,
        "belum_count": belum_count,
        "columns": [],
        "rows": [],
        "signatures": [
            {"role": "Dibuat / Dicatat", "name": generated_by or "Staf Administrasi"},
            {"role": "Verifikasi Fisik", "name": ""},
            {"role": "Disetujui / Kasir", "name": ""},
        ],
        "generated_by": generated_by or "Staf Administrasi",
        "generated_at": get_current_time_str(),
    }


@router.get("/api/purchase/reports/slip-klip/data")
def get_purchase_slip_klip_data(
    start_kode: Optional[str] = None,
    end_kode: Optional[str] = None,
    kodes: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    with db() as c:
        try:
            context = _purchase_slip_klip_context(
                c,
                start_kode=start_kode,
                end_kode=end_kode,
                kodes=kodes,
                start_date=start_date,
                end_date=end_date,
                generated_by="SCREEN_PREVIEW",
            )
            return {"status": "ok", "data": context}
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error Slip Klip Data: {str(e)}")


@router.post("/api/purchase/reports/slip-klip/print")
def print_purchase_slip_klip(
    start_kode: Optional[str] = None,
    end_kode: Optional[str] = None,
    kodes: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    output_format: str = "PDF",
    user: dict = Depends(get_current_user),
):
    from core.audit_service import write_audit
    has_kodes = bool(kodes and kodes.strip())
    has_kode_range = bool(start_kode and start_kode.strip() and end_kode and end_kode.strip())
    has_date_range = bool(start_date and start_date.strip() and end_date and end_date.strip())
    if not (has_kodes or has_kode_range or has_date_range):
        raise HTTPException(
            400,
            "Minimal satu filter (daftar kode, rentang kode, atau rentang tanggal) wajib diisi.",
        )
    with db() as c:
        try:
            username = user.get("username", "system")
            context = _purchase_slip_klip_context(
                c,
                start_kode=start_kode,
                end_kode=end_kode,
                kodes=kodes,
                start_date=start_date,
                end_date=end_date,
                generated_by=username,
            )
            rendered = render_business_document(
                context,
                output_format=output_format,
                preview=False,
                copy_no=1,
                template_name="slip_klip_nota_a5.html",
            )
            write_audit(
                c,
                "purchase_invoices",
                context["document"]["number_range"],
                "INSERT",
                None,
                {
                    "report_type": "SLIP_KLIP_NOTA",
                    "active_count": context["active_count"],
                    "void_count": context["void_count"],
                    "output_format": output_format,
                },
                user=username,
            )
            headers = {
                "Content-Disposition": f'attachment; filename="SLIP-KLIP-REKAP{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error Print Slip Klip: {str(e)}")

