from core.time_helper import get_current_time_str, get_current_date_str
# [FULL FROZEN FILE] routes/reports_api.py — Laporan GL (RC24-v32 / DBV-19)
# [OVERRIDE FROZEN FILE — WAVE 5D: F-05B-13 rep_tb exclude_closing]
# [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Dukungan Akun PB1 pada Rekap Pajak]
# [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Penyelarasan pph_final_umkm_dibayar F-73 pada rep_pajak]
# [OVERRIDE FROZEN FILE — WAVE 5B: Hardening rep_dp_position]
from datetime import date, datetime, timezone
import re
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Response
from decimal import Decimal
from core.db_adapter import db, rows, row
from core.money import from_sen, calc_tax_bp
from core.inventory_valuation import inventory_stock_card, inventory_stock_value_rows
from core.pdf_generator import render_business_document
from core.settings import get_setting, get_current_branch_id
from core.utils import iter_chunks, normalize_limit_offset
from core.utils.excel_helper import aw, buf_response, sd, sh
from gl_engine.policy import build_report_filter
from gl_engine.reports import accounts_payable_card, accounts_payable_summary, accounts_receivable_card, accounts_receivable_summary, commercial_tax_summary, compute_canonical_turnover_and_tax_base, general_ledger, period_bounds, petty_cash_register, tax_gl_recap, trial_balance, get_beban_kategori_kode, get_pendapatan_kategori_kode
from gl_engine.statements import build_balance_sheet, build_profit_loss
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from core.tax_policy import resolve_statutory_rate

router = APIRouter()

@router.get("/api/reports/trial-balance")
def rep_tb(year: Optional[str] = None, month: Optional[str] = None, exclude_closing: bool = False):
    if not year:
        year = str(datetime.now().year)
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=exclude_closing)
        td = sum((r['mutasi_debit']  for r in data), from_sen(0))
        tk = sum((r['mutasi_kredit'] for r in data), from_sen(0))
        return {"rows": data, "total_debit": td, "total_kredit": tk, "is_balance": td == tk}

@router.get("/api/reports/laba-rugi")
def rep_pl(year: Optional[str] = None, month: Optional[str] = None):
    if not year:
        year = str(datetime.now().year)
    with db() as c:
        branch_id = get_current_branch_id(c)
        tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
        return build_profit_loss(tb)

@router.get("/api/reports/neraca")
def rep_bs(year: Optional[str] = None, month: Optional[str] = None):
    if not year:
        year = str(datetime.now().year)
    with db() as c:
        branch_id = get_current_branch_id(c)
        tb = trial_balance(c, year, month, branch_id=branch_id)
        return build_balance_sheet(tb)

@router.get("/api/reports/buku-besar")
def rep_bb(
    coa_kode: str = Query(...),
    year: Optional[str] = None,
    month: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    with db() as c:
        if not year and start_date:
            year = str(start_date)[:4]
        if not year:
            year = str(datetime.now().year)
        if start_date is None and end_date is None:
            start_date, end_date = period_bounds(year, month)
        elif start_date is None or end_date is None:
            raise HTTPException(400, "start_date dan end_date wajib diisi berpasangan")
        branch_id = get_current_branch_id(c)
        try:
            return general_ledger(
                c,
                coa_kode=coa_kode,
                start_date=start_date,
                end_date=end_date,
                branch_id=branch_id,
            )
        except LookupError as exc:
            raise HTTPException(404, "COA tidak ditemukan") from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

@router.get("/api/reports/kartu-piutang")
def rep_ar_sum(year: Optional[str] = None, month: Optional[str] = None):
    if not year:
        year = str(datetime.now().year)
    with db() as c:
        branch_id = get_current_branch_id(c)
        akun_piutang = get_setting(c, 'akun_piutang')
        if not akun_piutang:
            raise HTTPException(400, "Setting akun_piutang belum dikonfigurasi")
        start_date, end_date = period_bounds(year, month)
        return accounts_receivable_summary(
            c,
            control_coa_kode=akun_piutang,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        )

@router.get("/api/reports/kartu-hutang")
def rep_ap_sum(year: Optional[str] = None, month: Optional[str] = None):
    if not year:
        year = str(datetime.now().year)
    with db() as c:
        branch_id = get_current_branch_id(c)
        akun_hutang = get_setting(c, 'akun_hutang')
        if not akun_hutang:
            raise HTTPException(400, "Setting akun_hutang belum dikonfigurasi")
        start_date, end_date = period_bounds(year, month)
        return accounts_payable_summary(
            c,
            control_coa_kode=akun_hutang,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        )

@router.get("/api/reports/rekap-pajak")
def rep_pajak(year: str = Query(...), month: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        start_date, end_date = period_bounds(year, month)
        akun_ppn_in  = get_setting(c, 'akun_ppn_masukan')
        akun_ppn_out = get_setting(c, 'akun_ppn_keluaran')
        tax_jenis_coas = [
            r['default_coa_kode'] for r in rows(c.execute(
                "SELECT DISTINCT default_coa_kode FROM tax_jenis "
                "WHERE is_active = 1 AND UPPER(kode) <> 'PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != ''"
            ).fetchall())
        ]
        tax_rate_coas = [
            r['coa_kode'] for r in rows(c.execute(
                "SELECT DISTINCT coa_kode FROM tax_rates "
                "WHERE is_active = 1 AND UPPER(jenis) = 'PPH' "
                "AND coa_kode IS NOT NULL AND coa_kode != ''"
            ).fetchall())
        ]
        pb1_coas = list(dict.fromkeys([
            r['coa_kode'] for r in rows(c.execute(
                "SELECT DISTINCT default_coa_kode AS coa_kode FROM tax_jenis "
                "WHERE is_active = 1 AND UPPER(kode) = 'PB1' AND default_coa_kode IS NOT NULL AND default_coa_kode != '' "
                "UNION "
                "SELECT DISTINCT coa_kode FROM tax_rates "
                "WHERE is_active = 1 AND UPPER(jenis) = 'PB1' AND coa_kode IS NOT NULL AND coa_kode != ''"
            ).fetchall())
        ]))
        akun_pph_final_umkm = get_setting(c, 'akun_pph_final_umkm')
        akun_beban_pph_konstruksi = get_setting(c, 'akun_beban_pph_final_konstruksi')
        akun_hutang_pph_konstruksi = get_setting(c, 'akun_hutang_pph_final_konstruksi')
        akun_pph     = list(dict.fromkeys([
            get_setting(c, 'akun_pph21'),
            get_setting(c, 'akun_pph23'),
            get_setting(c, 'akun_pph_dibayar_dimuka'),
            get_setting(c, 'akun_pph2529'),
            get_setting(c, 'akun_pph_badan'),
            akun_pph_final_umkm,
            akun_beban_pph_konstruksi,
            akun_hutang_pph_konstruksi,
        ] + tax_jenis_coas + tax_rate_coas))
        ppn = tax_gl_recap(
            c,
            account_codes=[akun_ppn_in, akun_ppn_out],
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        )
        pph = tax_gl_recap(
            c,
            account_codes=akun_pph,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        )
        pb1 = tax_gl_recap(
            c,
            account_codes=pb1_coas,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        ) if pb1_coas else []
        pm  = next((x['debit']  for x in ppn if x['coa_kode'] == akun_ppn_in),  from_sen(0))
        pk  = next((x['kredit'] for x in ppn if x['coa_kode'] == akun_ppn_out), from_sen(0))
        
        pt = sum((x['kredit'] for x in pph), from_sen(0))
        pb = sum((x['debit']  for x in pph), from_sen(0))
        pb1_terutang = sum((x['kredit'] for x in pb1), from_sen(0))
        pb1_dibayar = sum((x['debit'] for x in pb1), from_sen(0))
        tax_regime = get_setting(c, 'tax_regime', 'CORPORATE_NORMAL') or 'CORPORATE_NORMAL'
        omzet_bruto = from_sen(0)
        omzet_bruto_faktur = from_sen(0)
        diskon_faktur = from_sen(0)
        omzet_netto_faktur = from_sen(0)
        total_pendapatan_gl = from_sen(0)
        pendapatan_lain_gl = from_sen(0)
        sumber_omzet = "N/A"
        selisih_pendapatan_gl_subledger = from_sen(0)
        tarif_umkm_persen = 0.5
        ambang_fasilitas_tahunan = from_sen(0)
        sisa_fasilitas_tahunan = from_sen(0)
        pph_final_umkm_terutang = from_sen(0)
        pph_final_umkm_dibayar = from_sen(0)
        omzet_konstruksi = from_sen(0)
        pph_final_konstruksi_klien = from_sen(0)
        pph_final_konstruksi_subkon = from_sen(0)

        entity_legal_type = (get_setting(c, 'entity_legal_type', 'BADAN') or 'BADAN').strip().upper()
        month_start_date = f"{year}-{int(month):02d}-01" if month is not None else start_date
        canon = compute_canonical_turnover_and_tax_base(
            c,
            start_date=month_start_date,
            end_date=end_date,
            branch_id=branch_id,
            tax_regime=tax_regime,
            entity_legal_type=entity_legal_type,
        )
        omzet_bruto = from_sen(canon["omzet_bruto_sen"])
        omzet_konstruksi = from_sen(canon["omzet_konstruksi_effective_sen"])
        ambang_fasilitas_tahunan = from_sen(canon["ambang_fasilitas_tahunan_sen"])
        sisa_fasilitas_tahunan = from_sen(canon["sisa_fasilitas_tahunan_sen"])
        omzet_bebas_fasilitas = from_sen(canon["omzet_bebas_fasilitas_sen"])
        omzet_kena_pajak = from_sen(canon["omzet_kena_pajak_sen"])
        tarif_umkm_persen = canon["tarif_umkm_persen"]
        pph_final_umkm_terutang = from_sen(canon["pph_final_umkm_terutang_sen"])

        # Audit & Deteksi Anomali Historis: jika ada sales_invoices warisan ber-tag KWITANSI_TERMIN
        anomali_si_row = c.execute(
            "SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS total_sen "
            "FROM sales_invoices "
            "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1 AND (branch_id = ? OR ? = 0)",
            (branch_id, branch_id),
        ).fetchone()
        anomali_termin_faktur = {
            "count": int(anomali_si_row["cnt"] if anomali_si_row else 0),
            "total_sen": int(anomali_si_row["total_sen"] if anomali_si_row else 0),
            "status": "TERDETEKSI_ANOMALI" if (anomali_si_row and anomali_si_row["cnt"] > 0) else "BERSIH",
            "keterangan": "Ditemukan faktur lama ber-tag KWITANSI_TERMIN pada sales_invoices." if (anomali_si_row and anomali_si_row["cnt"] > 0) else "Tidak ada anomali faktur termin.",
        }

        # Panel Rekonsiliasi PPh 23 (Kredit Pajak Dipotong Klien — hanya setting kanonik)
        pph23_coa = (get_setting(c, 'akun_pph_dibayar_dimuka') or '').strip()
        if pph23_coa:
            pph23_status = "CONFIGURED"
            pph23_jh_filter = build_report_filter(
                "journal_header",
                branch_id=branch_id,
                start_date=month_start_date,
                end_date=end_date,
                alias="jh",
            )
            pph23_records = c.execute(
                f"SELECT jh.kode AS journal_kode, jh.tanggal, COALESCE(NULLIF(jh.source_kode, ''), jh.no_ref_eksternal, jh.kode) AS no_dokumen, jh.keterangan, jl.debit AS potongan_sen "
                f"FROM journal_lines jl "
                f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                f"WHERE {pph23_jh_filter.sql} AND jl.coa_kode = ? AND jl.debit > 0 AND (jl.branch_id = ? OR ? = 0) "
                f"ORDER BY jh.tanggal ASC",
                pph23_jh_filter.params + (pph23_coa, branch_id, branch_id),
            ).fetchall()
        else:
            pph23_status = "UNCONFIGURED"
            pph23_records = []
        panel_rekonsiliasi_pph23 = [
            {
                "journal_kode": r["journal_kode"],
                "tanggal": r["tanggal"],
                "no_dokumen": r["no_dokumen"] or "",
                "keterangan": r["keterangan"] or "",
                "potongan_pph23": from_sen(int(r["potongan_sen"])),
            }
            for r in pph23_records
        ]
        total_pph23_klien = from_sen(sum(int(r["potongan_sen"]) for r in pph23_records))

        if akun_beban_pph_konstruksi:
            row_beban = next((x for x in pph if x['coa_kode'] == akun_beban_pph_konstruksi), None)
            if row_beban:
                pph_final_konstruksi_klien = row_beban['debit']
        if akun_hutang_pph_konstruksi:
            row_hutang = next((x for x in pph if x['coa_kode'] == akun_hutang_pph_konstruksi), None)
            if row_hutang:
                pph_final_konstruksi_subkon = row_hutang['kredit']

        if tax_regime == 'UMKM_FINAL':
            omzet_bruto_faktur = from_sen(canon["omzet_bruto_faktur_sen"])
            diskon_faktur = from_sen(canon["omzet_diskon_faktur_sen"])
            omzet_netto_faktur = from_sen(canon["omzet_netto_faktur_sen"])
            sumber_omzet = canon["sumber_omzet"]

            # Transparansi Buku Besar: Ambil total pendapatan GL untuk perbandingan & rekonsiliasi
            tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
            pl = build_profit_loss(tb)
            total_pendapatan_gl = pl.get("pendapatan", {}).get("total", from_sen(0))
            selisih_pendapatan_gl_subledger = total_pendapatan_gl - omzet_konstruksi - omzet_netto_faktur
            pendapatan_lain_gl = selisih_pendapatan_gl_subledger

            # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Penyelarasan pph_final_umkm_dibayar F-73]
            akun_beban_pph_final_umkm = get_setting(c, 'akun_beban_pph_final_umkm')
            umkm_accounts = [acc for acc in (akun_beban_pph_final_umkm, akun_pph_final_umkm) if acc]
            if umkm_accounts:
                umkm_gl_rows = tax_gl_recap(
                    c,
                    account_codes=umkm_accounts,
                    start_date=start_date,
                    end_date=end_date,
                    branch_id=branch_id,
                )
                beban_row = next((x for x in umkm_gl_rows if x['coa_kode'] == akun_beban_pph_final_umkm), None) if akun_beban_pph_final_umkm else None
                hutang_row = next((x for x in umkm_gl_rows if x['coa_kode'] == akun_pph_final_umkm), None) if akun_pph_final_umkm else None
                beban_net_dr = (beban_row['debit'] - beban_row['kredit']) if beban_row else from_sen(0)
                hutang_net_dr = (hutang_row['debit'] - hutang_row['kredit']) if hutang_row else from_sen(0)
                net_paid = beban_net_dr + hutang_net_dr
                pph_final_umkm_dibayar = net_paid if net_paid > from_sen(0) else from_sen(0)

        m_legal = canon["metode_default_legal"]
        m_bruto = canon["metode_rekonsiliasi_bruto"]
        return {
            "ppn": ppn, "pph": pph, "pb1": pb1,
            "ppn_masukan": pm, "ppn_keluaran": pk, "ppn_kurang_lebih": pk - pm,
            "pph_terutang": pt, "pph_dibayar": pb,
            "pph_kurang_lebih": pt - pb,
            "pb1_terutang": pb1_terutang, "pb1_dibayar": pb1_dibayar,
            "pb1_kurang_lebih": pb1_terutang - pb1_dibayar,
            "start_date": start_date, "end_date": end_date,
            "tax_regime": tax_regime,
            "entity_legal_type": entity_legal_type,
            "omzet_bruto": omzet_bruto,
            "omzet_netto": from_sen(canon["omzet_netto_sen"]),
            "omzet_bruto_faktur": omzet_bruto_faktur if tax_regime == 'UMKM_FINAL' else from_sen(0),
            "diskon_faktur": diskon_faktur if tax_regime == 'UMKM_FINAL' else from_sen(0),
            "omzet_netto_faktur": omzet_netto_faktur if tax_regime == 'UMKM_FINAL' else from_sen(0),
            "total_pendapatan_gl": total_pendapatan_gl if tax_regime == 'UMKM_FINAL' else from_sen(0),
            "pendapatan_lain_gl": pendapatan_lain_gl if tax_regime == 'UMKM_FINAL' else from_sen(0),
            "selisih_pendapatan_gl_subledger": selisih_pendapatan_gl_subledger if tax_regime == 'UMKM_FINAL' else from_sen(0),
            "sumber_omzet": sumber_omzet if tax_regime == 'UMKM_FINAL' else "N/A",
            "tarif_umkm_persen": tarif_umkm_persen if tax_regime == 'UMKM_FINAL' else 0.0,
            "ambang_fasilitas_tahunan": ambang_fasilitas_tahunan,
            "sisa_fasilitas_tahunan": sisa_fasilitas_tahunan,
            "omzet_bebas_fasilitas": omzet_bebas_fasilitas,
            "omzet_kena_pajak": omzet_kena_pajak,
            "pph_final_umkm_terutang": pph_final_umkm_terutang,
            "pph_final_umkm_dibayar": pph_final_umkm_dibayar,
            "akun_pph_final_umkm": akun_pph_final_umkm,
            "omzet_konstruksi": omzet_konstruksi,
            "omzet_konstruksi_termin_dpp": from_sen(canon["omzet_konstruksi_termin_dpp_sen"]),
            "pph_final_konstruksi_klien": pph_final_konstruksi_klien,
            "pph_final_konstruksi_subkon": pph_final_konstruksi_subkon,
            "akun_beban_pph_final_konstruksi": akun_beban_pph_konstruksi,
            "akun_hutang_pph_final_konstruksi": akun_hutang_pph_konstruksi,
            "total_omzet_tahunan_gabungan": from_sen(canon["total_omzet_tahunan_gabungan_sen"]),
            "plafon_omzet_4_8m": from_sen(canon["plafon_omzet_4_8m_sen"]),
            "status_plafon_4_8m": canon["status_plafon_4_8m"],
            "metode_default_legal": {
                "metode": m_legal["metode"],
                "label": m_legal["label"],
                "omzet_komersial": from_sen(m_legal["omzet_komersial_sen"]),
                "omzet_konstruksi": from_sen(m_legal["omzet_konstruksi_sen"]),
                "ytd_komersial": from_sen(m_legal["ytd_komersial_sen"]),
                "ytd_konstruksi": from_sen(m_legal["ytd_konstruksi_sen"]),
                "total_omzet_tahunan_gabungan": from_sen(m_legal["total_omzet_tahunan_gabungan_sen"]),
                "sisa_fasilitas_tahunan": from_sen(m_legal["sisa_fasilitas_tahunan_sen"]),
                "omzet_bebas_fasilitas": from_sen(m_legal["omzet_bebas_fasilitas_sen"]),
                "omzet_kena_pajak": from_sen(m_legal["omzet_kena_pajak_sen"]),
                "pph_final_umkm_terutang": from_sen(m_legal["pph_final_umkm_terutang_sen"]),
            },
            "metode_rekonsiliasi_bruto": {
                "metode": m_bruto["metode"],
                "label": m_bruto["label"],
                "omzet_komersial_bruto": from_sen(m_bruto["omzet_komersial_bruto_sen"]),
                "diskon_faktur": from_sen(m_bruto["diskon_faktur_sen"]),
                "omzet_konstruksi_termin_dpp": from_sen(m_bruto["omzet_konstruksi_termin_dpp_sen"]),
                "ytd_komersial_bruto": from_sen(m_bruto["ytd_komersial_bruto_sen"]),
                "ytd_konstruksi_termin_dpp": from_sen(m_bruto["ytd_konstruksi_termin_dpp_sen"]),
                "total_omzet_tahunan_gabungan": from_sen(m_bruto["total_omzet_tahunan_gabungan_sen"]),
                "sisa_fasilitas_tahunan": from_sen(m_bruto["sisa_fasilitas_tahunan_sen"]),
                "omzet_bebas_fasilitas": from_sen(m_bruto["omzet_bebas_fasilitas_sen"]),
                "omzet_kena_pajak": from_sen(m_bruto["omzet_kena_pajak_sen"]),
                "pph_final_umkm_terutang": from_sen(m_bruto["pph_final_umkm_terutang_sen"]),
            },
            "pph23_status": pph23_status,
            "akun_pph_dibayar_dimuka": pph23_coa or None,
            "panel_rekonsiliasi_pph23": panel_rekonsiliasi_pph23,
            "total_pph23_klien": total_pph23_klien,
            "anomali_termin_faktur": anomali_termin_faktur,
        }

@router.get("/api/reports/tax-summary")
def rep_tax_summary(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    jenis_pajak: Optional[str] = Query(None, description="Filter kode/jenis pajak, contoh: PPH23, PPH4A2, PPN"),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        tax_filter = jenis_pajak if isinstance(jenis_pajak, str) else None
        try:
            res = commercial_tax_summary(
                c,
                start_date=start_date,
                end_date=end_date,
                branch_id=branch_id,
                tax_filter=tax_filter,
            )
            tax_regime = get_setting(c, 'tax_regime', 'CORPORATE_NORMAL') or 'CORPORATE_NORMAL'
            akun_pph_final_umkm = get_setting(c, 'akun_pph_final_umkm')
            res["tax_regime"] = tax_regime
            res["entity_legal_type"] = (get_setting(c, 'entity_legal_type', 'BADAN') or 'BADAN').strip().upper()
            res["akun_pph_final_umkm"] = akun_pph_final_umkm
            entity_legal_type = res["entity_legal_type"]
            if tax_regime == 'UMKM_FINAL' and entity_legal_type == 'PRIBADI':
                year = end_date[:4] if end_date else str(datetime.now().year)
                if start_date and start_date[:4] != year:
                    raise HTTPException(
                        status_code=400,
                        detail="Periode rekap pajak UMKM tidak boleh lintas tahun kalender.",
                    )

            # Single Source of Truth Aggregator (W1-01): Omzet Subledger, GL Standalone, & Plafon 4.8M
            canon = compute_canonical_turnover_and_tax_base(
                c,
                start_date=start_date,
                end_date=end_date,
                branch_id=branch_id,
                tax_regime=tax_regime,
                entity_legal_type=entity_legal_type,
            )

            omzet_konstruksi_kwitansi_sen = canon["omzet_konstruksi_kwitansi_sen"]
            res["omzet_konstruksi_sen"] = canon["omzet_konstruksi_effective_sen"]
            res["omzet_konstruksi_bruto_sen"] = omzet_konstruksi_kwitansi_sen
            res["omzet_konstruksi_termin_dpp_sen"] = canon["omzet_konstruksi_termin_dpp_sen"]
            res["omzet_konstruksi_diskon_sen"] = 0
            res["akun_beban_pph_final_konstruksi"] = get_setting(c, 'akun_beban_pph_final_konstruksi')
            res["akun_hutang_pph_final_konstruksi"] = get_setting(c, 'akun_hutang_pph_final_konstruksi')

            total_sales_bruto_sen = canon["omzet_bruto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
            total_sales_diskon_sen = canon["omzet_diskon_faktur_sen"]
            total_sales_netto_sen = canon["omzet_netto_faktur_sen"] + omzet_konstruksi_kwitansi_sen

            res["sales_line_base_sen"] = total_sales_netto_sen
            res["penjualan_bruto_sen"] = total_sales_bruto_sen
            res["diskon_penjualan_sen"] = total_sales_diskon_sen
            res["penjualan_netto_sen"] = total_sales_netto_sen

            res["omzet_bruto_sen"] = canon["omzet_bruto_sen"]
            res["omzet_diskon_sen"] = canon["omzet_diskon_sen"]
            res["omzet_netto_sen"] = canon["omzet_netto_sen"]
            res["sumber_omzet"] = canon["sumber_omzet"]

            if tax_regime == 'UMKM_FINAL':
                if entity_legal_type == 'PRIBADI':
                    res["ytd_bruto_sen"] = canon["ytd_bruto_sen"]
                    res["ytd_diskon_sen"] = canon["ytd_diskon_sen"]
                    res["ytd_netto_sen"] = canon["ytd_netto_sen"]

                res["ambang_fasilitas_tahunan_sen"] = canon["ambang_fasilitas_tahunan_sen"]
                res["sisa_fasilitas_tahunan_sen"] = canon["sisa_fasilitas_tahunan_sen"]
                res["omzet_bebas_fasilitas_sen"] = canon["omzet_bebas_fasilitas_sen"]
                res["omzet_kena_pajak_sen"] = canon["omzet_kena_pajak_sen"]
                res["sisa_fasilitas_tahunan_bruto_sen"] = canon["sisa_fasilitas_tahunan_bruto_sen"]
                res["omzet_bebas_fasilitas_bruto_sen"] = canon["omzet_bebas_fasilitas_bruto_sen"]
                res["omzet_kena_pajak_bruto_sen"] = canon["omzet_kena_pajak_bruto_sen"]
                res["tarif_umkm_persen"] = canon["tarif_umkm_persen"]
                res["pph_final_umkm_terutang_sen"] = canon["pph_final_umkm_terutang_sen"]
                res["pph_final_umkm_terutang_bruto_sen"] = canon["pph_final_umkm_terutang_bruto_sen"]

            # Monitoring Plafon Omzet Tahunan Gabungan Rp 4,8 Miliar (YTD Seluruh Entitas & Rezim)
            res["total_omzet_tahunan_gabungan_sen"] = canon["total_omzet_tahunan_gabungan_sen"]
            res["total_omzet_tahunan_gabungan_bruto_sen"] = canon["total_omzet_tahunan_gabungan_bruto_sen"]
            res["plafon_omzet_4_8m_sen"] = canon["plafon_omzet_4_8m_sen"]
            res["status_plafon_4_8m"] = canon["status_plafon_4_8m"]
            res["metode_default_legal"] = canon["metode_default_legal"]
            res["metode_rekonsiliasi_bruto"] = canon["metode_rekonsiliasi_bruto"]

            # Panel Rekonsiliasi PPh 23 (hanya setting kanonik, tanpa fallback/hardcode COA)
            pph23_coa = (get_setting(c, 'akun_pph_dibayar_dimuka') or '').strip()
            if pph23_coa:
                res["pph23_status"] = "CONFIGURED"
                res["akun_pph_dibayar_dimuka"] = pph23_coa
                pph23_jh_filter = build_report_filter(
                    "journal_header",
                    branch_id=branch_id,
                    start_date=start_date,
                    end_date=end_date,
                    alias="jh",
                )
                pph23_records = c.execute(
                    f"SELECT jh.kode AS journal_kode, jh.tanggal, COALESCE(NULLIF(jh.source_kode, ''), jh.no_ref_eksternal, jh.kode) AS no_dokumen, jh.keterangan, jl.debit AS potongan_sen "
                    f"FROM journal_lines jl "
                    f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                    f"WHERE {pph23_jh_filter.sql} AND jl.coa_kode = ? AND jl.debit > 0 AND (jl.branch_id = ? OR ? = 0) "
                    f"ORDER BY jh.tanggal ASC",
                    pph23_jh_filter.params + (pph23_coa, branch_id, branch_id),
                ).fetchall()
            else:
                res["pph23_status"] = "UNCONFIGURED"
                res["akun_pph_dibayar_dimuka"] = None
                pph23_records = []
            res["panel_rekonsiliasi_pph23"] = [
                {
                    "journal_kode": r["journal_kode"],
                    "tanggal": r["tanggal"],
                    "no_dokumen": r["no_dokumen"] or "",
                    "keterangan": r["keterangan"] or "",
                    "potongan_pph23_sen": int(r["potongan_sen"]),
                }
                for r in pph23_records
            ]
            res["total_pph23_klien_sen"] = sum(int(r["potongan_sen"]) for r in pph23_records)

            # Audit Anomali Historis: Deteksi sales_invoices lama ber-tag KWITANSI_TERMIN
            anomali_si_row = c.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS total_sen "
                "FROM sales_invoices "
                "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1 AND (branch_id = ? OR ? = 0)",
                (branch_id, branch_id),
            ).fetchone()
            res["anomali_termin_faktur"] = {
                "count": int(anomali_si_row["cnt"] if anomali_si_row else 0),
                "total_sen": int(anomali_si_row["total_sen"] if anomali_si_row else 0),
                "status": "TERDETEKSI_ANOMALI" if (anomali_si_row and anomali_si_row["cnt"] > 0) else "BERSIH",
            }
            return res
        except (TypeError, ValueError) as exc:
            raise HTTPException(400, str(exc)) from exc

def _parse_petty_cash_holder(pemegang_id: Optional[str]) -> tuple[str | None, str | None]:
    if not pemegang_id:
        return None, None
    parts = pemegang_id.split(":", 1)
    if len(parts) != 2 or parts[0] not in {"E", "M"} or not parts[1].strip():
        raise HTTPException(400, "pemegang_id wajib berformat E:<pegawai> atau M:<pekerja>")
    return parts[0], parts[1].strip()


def _load_petty_cash_register(c, start_date: str, end_date: str, pemegang_id: Optional[str]):
    holder_type, holder_kode = _parse_petty_cash_holder(pemegang_id)
    branch_id = get_current_branch_id(c)
    account_code = get_setting(c, "akun_kas_kecil")
    if not account_code:
        raise HTTPException(400, "Setting akun_kas_kecil belum dikonfigurasi")
    try:
        return petty_cash_register(
            c,
            coa_kode=account_code,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
            holder_type=holder_type,
            holder_kode=holder_kode,
        ), branch_id
    except LookupError as exc:
        raise HTTPException(404, "Akun kas kecil tidak ditemukan pada cabang aktif") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


def _petty_cash_report_context(c, report: dict, branch_id: int) -> dict:
    branch = c.execute(
        "SELECT nama,alamat,kota,telp,hp FROM branches WHERE branch_id=? AND is_active=1",
        (branch_id,),
    ).fetchone()
    if not branch:
        raise HTTPException(404, "Cabang aktif tidak ditemukan")
    holder_label = "Semua pemegang"
    if report["holder_kode"]:
        holder_label = f'{report["holder_type"]}:{report["holder_kode"]}'
    printable_rows = [
        {**record, "tanggal_cetak": date.fromisoformat(record["tanggal"]).strftime("%d/%m/%Y")}
        for record in report["rows"]
    ]
    return {
        "branch": {
            "name": branch["nama"],
            "address": "\n".join(value for value in (branch["alamat"], branch["kota"]) if value),
            "contact": " / ".join(value for value in (branch["telp"], branch["hp"]) if value),
        },
        "document": {
            "type": "PETTY_CASH_DAILY_REGISTER",
            "title": "Register Harian Kas Kecil",
            "subtitle": f'{report["coa_kode"]} - {report["coa_nama"]}',
            "number": f'BNK-08/{report["start_date"].replace("-", "")}-{report["end_date"].replace("-", "")}',
            "date": report["end_date"],
            "status": "POSTED",
            "metadata": [
                {"label": "Periode", "value": f'{report["start_date"]} s.d. {report["end_date"]}'},
                {"label": "Pemegang", "value": holder_label},
                {"label": "Cakupan saldo awal", "value": report["opening_scope"]},
            ],
        },
        "columns": [
            {"key": "tanggal_cetak", "label": "Tanggal", "width": "26mm"},
            {"key": "referensi", "label": "Referensi", "width": "28mm"},
            {"key": "pemegang", "label": "Pemegang", "width": "25mm"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "mutasi_masuk_sen", "label": "Masuk", "kind": "money", "align": "right", "width": "24mm"},
            {"key": "mutasi_keluar_sen", "label": "Keluar", "kind": "money", "align": "right", "width": "24mm"},
            {"key": "saldo_berjalan_sen", "label": "Saldo", "kind": "money", "align": "right", "width": "26mm"},
        ],
        "rows": printable_rows,
        "totals": [
            {"label": "Saldo Awal", "value": report["saldo_awal_sen"], "kind": "money"},
            {"label": "Total Masuk", "value": report["total_masuk_sen"], "kind": "money"},
            {"label": "Total Keluar", "value": report["total_keluar_sen"], "kind": "money"},
            {"label": "Saldo Akhir", "value": report["saldo_akhir_sen"], "kind": "money"},
        ],
        "total_sen": None,
        "notes": "Sumber: jurnal aktif dan tidak void pada cabang aktif.",
        "signatures": [],
        "generated_at": get_current_time_str(),
        "generated_by": "",
    }


def _petty_cash_excel(report: dict):
    wb = Workbook()
    ws = wb.active
    ws.title = "Register Kas Kecil"
    ws["A1"] = "REGISTER HARIAN KAS KECIL"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "Akun"
    ws["B2"] = f'{report["coa_kode"]} - {report["coa_nama"]}'
    ws["A3"] = "Periode"
    ws["B3"] = f'{report["start_date"]} s.d. {report["end_date"]}'
    ws["A4"] = "Pemegang"
    ws["B4"] = f'{report["holder_type"]}:{report["holder_kode"]}' if report["holder_kode"] else "Semua pemegang"
    ws["A5"] = "Cakupan Saldo Awal"
    ws["B5"] = report["opening_scope"]
    headers = ["Tanggal", "Referensi", "Tipe", "Pemegang", "Keterangan", "Kas Masuk", "Kas Keluar", "Saldo Berjalan"]
    sh(ws, 7, headers)
    sd(ws, 8, [date.fromisoformat(report["start_date"]), "SALDO AWAL", "", "", "Saldo awal periode", 0, 0, report["saldo_awal_sen"] / 100])
    ws.cell(8, 1).number_format = "yyyy-mm-dd"
    for column in (6, 7, 8):
        ws.cell(8, column).number_format = '#,##0.00'
        ws.cell(8, column).alignment = Alignment(horizontal="right")

    row_number = 9
    for record in report["rows"]:
        sd(ws, row_number, [
            date.fromisoformat(record["tanggal"]), record["referensi"], record["tipe"],
            record["pemegang"], record["keterangan"], record["mutasi_masuk_sen"] / 100,
            record["mutasi_keluar_sen"] / 100, f"=H{row_number - 1}+F{row_number}-G{row_number}",
        ], alt=row_number % 2 == 0)
        ws.cell(row_number, 1).number_format = "yyyy-mm-dd"
        for column in (6, 7, 8):
            ws.cell(row_number, column).number_format = '#,##0.00'
            ws.cell(row_number, column).alignment = Alignment(horizontal="right")
        row_number += 1

    total_row = row_number
    ws.cell(total_row, 5, "TOTAL").font = Font(bold=True)
    ws.cell(total_row, 6, f"=SUM(F9:F{total_row - 1})" if total_row > 9 else "=0")
    ws.cell(total_row, 7, f"=SUM(G9:G{total_row - 1})" if total_row > 9 else "=0")
    ws.cell(total_row, 8, f"=H8+F{total_row}-G{total_row}")
    for column in (5, 6, 7, 8):
        ws.cell(total_row, column).font = Font(bold=True)
    for column in (6, 7, 8):
        ws.cell(total_row, column).number_format = '#,##0.00'
    ws.freeze_panes = "A8"
    ws.auto_filter.ref = f"A7:H{max(8, total_row - 1)}"
    ws.print_title_rows = "1:7"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    aw(ws, cap=55)
    return wb


@router.get("/api/petty-cash/reports")
def get_petty_cash_report(
    pemegang_id: Optional[str] = None,
    cost_center: Optional[str] = None,
    coa_kategori: Optional[str] = None,
    status: Optional[str] = None,
    from_date: str = Query(...),
    to_date: str = Query(...),
):
    if cost_center or coa_kategori or status:
        raise HTTPException(400, "Filter lama cost_center, coa_kategori, dan status tidak berlaku pada register berbasis GL")
    with db() as c:
        report, _ = _load_petty_cash_register(c, from_date, to_date, pemegang_id)
        return report["rows"]


@router.get("/api/petty-cash/reports/export")
def export_petty_cash_report(
    pemegang_id: Optional[str] = None,
    cost_center: Optional[str] = None,
    coa_kategori: Optional[str] = None,
    status: Optional[str] = None,
    from_date: str = Query(...),
    to_date: str = Query(...),
):
    if cost_center or coa_kategori or status:
        raise HTTPException(400, "Filter lama cost_center, coa_kategori, dan status tidak berlaku pada register berbasis GL")
    with db() as c:
        report, _ = _load_petty_cash_register(c, from_date, to_date, pemegang_id)
        workbook = _petty_cash_excel(report)
    return buf_response(workbook, f"register_kas_kecil_{from_date}_{to_date}.xlsx")


@router.get("/api/reports/inventory/stock-value")
def rep_inv_stock_value(location_kode: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = inventory_stock_value_rows(c, branch_id, location_kode)
        
        categories = {}
        for r in data:
            # We don't want floats in final JSON output unless explicitly requested, but for qty/value we must keep it safe.
            # Convert values to integer as per "No float/REAL for money" rules.
            r["total_value"] = int(r["total_value"] or 0)
            r["harga_beli_wa"] = int(r["harga_beli_wa"] or 0)
            
            cat = r["category_kode"] or "UNCATEGORIZED"
            if cat not in categories:
                categories[cat] = {"nama_kategori": cat, "total_value": 0, "items": []}
            categories[cat]["items"].append(r)
            categories[cat]["total_value"] += r["total_value"]
            
        grand_total = sum(c["total_value"] for c in categories.values())
        
        return {
            "categories": list(categories.values()),
            "grand_total": grand_total,
            "valuation_scope": "LOCATION_ALLOCATED_FROM_BRANCH_WA" if location_kode else "BRANCH_EXACT",
        }


@router.get("/api/reports/inventory/stock-card")
def rep_inv_stock_card(
    item_kode: str = Query(...), 
    location_kode: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        try:
            return inventory_stock_card(
                c, item_kode, branch_id, location_kode, from_date, to_date, limit=limit, offset=offset
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

@router.get("/api/reports/ar")
def rep_ar(
    customer_kode: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    if not customer_kode:
        raise HTTPException(400, "customer_kode wajib diisi")
    if start_date is None or end_date is None:
        raise HTTPException(400, "start_date dan end_date wajib diisi")

    with db() as c:
        branch_id = get_current_branch_id(c)
        akun_piutang = get_setting(c, 'akun_piutang')
        if not akun_piutang:
            raise HTTPException(400, "Setting akun_piutang belum dikonfigurasi")
        return accounts_receivable_card(
            c,
            customer_kode=customer_kode,
            control_coa_kode=akun_piutang,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        )

@router.get("/api/reports/ap")
def rep_ap(
    vendor_kode: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    if not vendor_kode:
        raise HTTPException(400, "vendor_kode wajib diisi")
    if start_date is None or end_date is None:
        raise HTTPException(400, "start_date dan end_date wajib diisi")

    with db() as c:
        branch_id = get_current_branch_id(c)
        akun_hutang = get_setting(c, 'akun_hutang')
        if not akun_hutang:
            raise HTTPException(400, "Setting akun_hutang belum dikonfigurasi")
        return accounts_payable_card(
            c,
            vendor_kode=vendor_kode,
            control_coa_kode=akun_hutang,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        )

@router.get("/api/reports/kaskecil")
def rep_kaskecil(
    start_date: str = Query(...),
    end_date: str = Query(...),
    pemegang_id: Optional[str] = None,
):
    with db() as c:
        report, _ = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
        return report


@router.get("/api/reports/kaskecil/pdf")
def rep_kaskecil_pdf(
    start_date: str = Query(...),
    end_date: str = Query(...),
    pemegang_id: Optional[str] = None,
    preview: bool = Query(True),
):
    with db() as c:
        report, branch_id = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
        context = _petty_cash_report_context(c, report, branch_id)
        rendered = render_business_document(
            context, output_format="PDF", preview=preview, copy_no=0 if preview else 1
        )
    filename = re.sub(r"[^A-Za-z0-9._-]+", "-", f"register-kas-kecil-{start_date}-{end_date}")
    disp = "inline" if preview else "attachment"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'{disp}; filename="{filename}.pdf"',
            "X-Renderer-Version": rendered.renderer_version,
        },
    )


@router.get("/api/reports/kaskecil/excel")
def rep_kaskecil_excel(
    start_date: str = Query(...),
    end_date: str = Query(...),
    pemegang_id: Optional[str] = None,
):
    with db() as c:
        report, _ = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
        workbook = _petty_cash_excel(report)
    return buf_response(workbook, f"register_kas_kecil_{start_date}_{end_date}.xlsx")


# ── CUSTOMER DP POSITION REPORT ───────────────────────────────────────────────

DOC_FLAG_FULLY_APPLIED = "FULLY_APPLIED"
DOC_FLAG_LOW_REMAINING = "LOW_REMAINING"
PROJECT_FLAG_DP_HIGH = "DP_USAGE_HIGH"

DOC_LOW_REMAINING_THRESHOLD = 0.25
PROJECT_DP_HIGH_THRESHOLD = 0.75


@router.get("/api/reports/dp-position")
def rep_dp_position(customer_kode: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        today_str = get_current_date_str()
        today_date = datetime.strptime(today_str, "%Y-%m-%d").date()

        # ── 1. Scope of DP documents (anchor_1='DP', non-VOID, non-DRAFT, non-WAITING_PAYMENT, non-RESOLVED, branch_id) ──
        # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
        # [OVERRIDE FROZEN FILE — WAVE 5B: Hardening rep_dp_position]
        doc_query = """
            SELECT 
                ph.kode,
                ph.tanggal,
                ph.customer_kode,
                COALESCE(cu.nama, '') AS customer_nama,
                ph.nominal_total,
                COALESCE(ph.anchor_2, '') AS anchor_2,
                COALESCE(SUM(
                    CASE
                        WHEN pl.header_kode IS NOT NULL
                         AND (
                             (
                                 pl.sales_invoice_kode IS NOT NULL
                                 AND si_chk.kode IS NOT NULL
                                 AND COALESCE(si_chk.is_active, 1) = 1
                                 AND UPPER(COALESCE(si_chk.status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
                                 AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0)
                             )
                             OR (
                                 COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')
                                 AND kw_chk.kode IS NOT NULL
                                 AND COALESCE(kw_chk.is_active, 1) = 1
                                 AND UPPER(COALESCE(kw_chk.status, '')) = 'POSTED'
                                 AND (
                                     COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY'
                                     OR jh_app.kode IS NULL
                                     OR COALESCE(jh_app.is_void, 0) = 0
                                 )
                             )
                         )
                        THEN pl.nominal_alokasi
                        ELSE 0
                    END
                ), 0) AS allocated
            FROM payment_in_header ph
            LEFT JOIN customers cu ON ph.customer_kode = cu.kode
            LEFT JOIN payment_in_lines pl
                   ON pl.header_kode = ph.kode
                  AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
            LEFT JOIN sales_invoices si_chk
                   ON si_chk.kode = pl.sales_invoice_kode
                  AND si_chk.branch_id = ph.branch_id
            LEFT JOIN kwitansi kw_chk
                   ON kw_chk.kode = pl.link_01
                  AND kw_chk.branch_id = ph.branch_id
            LEFT JOIN journal_header jh_app
                   ON jh_app.source_type = 'dp_apply'
                  AND jh_app.branch_id = ph.branch_id
                  AND COALESCE(jh_app.is_active, 1) = 1
                  AND (
                      jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                      OR (
                          jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
                          AND NOT EXISTS (
                              SELECT 1 FROM journal_header jh_exact
                              WHERE jh_exact.source_type = 'dp_apply'
                                AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                                AND jh_exact.branch_id = ph.branch_id
                                AND COALESCE(jh_exact.is_active, 1) = 1
                          )
                      )
                  )
            WHERE ph.anchor_1 = 'DP'
              AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')
              AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('WAITING_PAYMENT', 'RESOLVED')
              AND ph.branch_id = ?
        """
        doc_params = [branch_id]
        if customer_kode:
            doc_query += " AND ph.customer_kode = ?"
            doc_params.append(customer_kode)

        doc_query += " GROUP BY ph.kode ORDER BY ph.tanggal DESC, ph.kode DESC"
        raw_docs = rows(c.execute(doc_query, tuple(doc_params)).fetchall())

        documents = []
        cust_agg = {}

        for r in raw_docs:
            nom_sen = int(r["nominal_total"] or 0)
            alloc_sen = int(r["allocated"] or 0)
            sisa_sen = nom_sen - alloc_sen

            # Age in days
            try:
                doc_date = datetime.strptime(r["tanggal"], "%Y-%m-%d").date()
                age_days = max((today_date - doc_date).days, 0)
            except (ValueError, TypeError):
                age_days = 0

            # Document flag rule
            if sisa_sen == 0:
                doc_flag = DOC_FLAG_FULLY_APPLIED
            elif nom_sen > 0 and (sisa_sen / nom_sen) <= DOC_LOW_REMAINING_THRESHOLD:
                doc_flag = DOC_FLAG_LOW_REMAINING
            else:
                doc_flag = ""

            documents.append({
                "kode": r["kode"],
                "tanggal": r["tanggal"],
                "customer_kode": r["customer_kode"] or "",
                "customer_nama": r["customer_nama"] or "",
                "nominal_total": from_sen(nom_sen),
                "allocated": from_sen(alloc_sen),
                "sisa": from_sen(sisa_sen),
                "anchor_2": r["anchor_2"],
                "age_days": age_days,
                "flag": doc_flag,
            })

            # Customer aggregation
            ckode = r["customer_kode"] or ""
            if ckode not in cust_agg:
                cust_agg[ckode] = {
                    "customer_kode": ckode,
                    "customer_nama": r["customer_nama"] or "",
                    "total_sen": 0,
                    "allocated_sen": 0,
                    "sisa_sen": 0,
                }
            cust_agg[ckode]["total_sen"] += nom_sen
            cust_agg[ckode]["allocated_sen"] += alloc_sen
            cust_agg[ckode]["sisa_sen"] += sisa_sen

        customers = [
            {
                "customer_kode": item["customer_kode"],
                "customer_nama": item["customer_nama"],
                "total": from_sen(item["total_sen"]),
                "allocated": from_sen(item["allocated_sen"]),
                "sisa": from_sen(item["sisa_sen"]),
            }
            for item in sorted(cust_agg.values(), key=lambda x: (x["customer_nama"] or x["customer_kode"]).lower())
        ]

        # ── 2. Projects (Cost Centers with DP Allocations) ─────────────────────────
        # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
        # [OVERRIDE FROZEN FILE — WAVE 5B: Hardening rep_dp_position]
        proj_query = """
            SELECT 
                COALESCE(si.cost_center, kw.cost_center) AS cost_center,
                COALESCE(cc.nama, '') AS nama,
                COALESCE(cc.nilai_kontrak, 0) AS nilai_kontrak,
                COALESCE(SUM(pl.nominal_alokasi), 0) AS dp_applied
            FROM payment_in_lines pl
            JOIN payment_in_header ph ON pl.header_kode = ph.kode
            LEFT JOIN sales_invoices si
                   ON pl.sales_invoice_kode = si.kode
                  AND si.branch_id = ph.branch_id
            LEFT JOIN kwitansi kw
                   ON pl.link_01 = kw.kode
                  AND kw.branch_id = ph.branch_id
            LEFT JOIN cost_centers cc
                   ON cc.kode = COALESCE(si.cost_center, kw.cost_center)
                  AND cc.branch_id = ph.branch_id
            LEFT JOIN journal_header jh_app
                   ON jh_app.source_type = 'dp_apply'
                  AND jh_app.branch_id = ph.branch_id
                  AND COALESCE(jh_app.is_active, 1) = 1
                  AND (
                      jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                      OR (
                          jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
                          AND NOT EXISTS (
                              SELECT 1 FROM journal_header jh_exact
                              WHERE jh_exact.source_type = 'dp_apply'
                                AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
                                AND jh_exact.branch_id = ph.branch_id
                                AND COALESCE(jh_exact.is_active, 1) = 1
                          )
                      )
                  )
            WHERE ph.anchor_1 = 'DP'
              AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')
              AND COALESCE(UPPER(ph.anchor_2), 'OPEN') <> 'WAITING_PAYMENT'
              AND (
                  (
                      pl.sales_invoice_kode IS NOT NULL
                      AND si.kode IS NOT NULL
                      AND COALESCE(si.is_active, 1) = 1
                      AND UPPER(COALESCE(si.status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
                      AND (jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0)
                  )
                  OR (
                      COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')
                      AND kw.kode IS NOT NULL
                      AND COALESCE(kw.is_active, 1) = 1
                      AND UPPER(COALESCE(kw.status, '')) = 'POSTED'
                      AND (
                          COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY'
                          OR jh_app.kode IS NULL
                          OR COALESCE(jh_app.is_void, 0) = 0
                      )
                  )
              )
              AND ph.branch_id = ?
              AND COALESCE(si.cost_center, kw.cost_center) IS NOT NULL
              AND COALESCE(si.cost_center, kw.cost_center) <> ''
        """
        proj_params = [branch_id]
        if customer_kode:
            proj_query += " AND ph.customer_kode = ?"
            proj_params.append(customer_kode)

        proj_query += " GROUP BY COALESCE(si.cost_center, kw.cost_center) ORDER BY cost_center ASC"
        raw_projects = rows(c.execute(proj_query, tuple(proj_params)).fetchall())

        invoiced_si_map = {}
        invoiced_kwt_map = {}
        cc_kodes = [p["cost_center"] for p in raw_projects if p.get("cost_center")]
        for chunk in iter_chunks(cc_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            si_q = f"""
                SELECT cost_center, COALESCE(SUM(total), 0) AS invoiced
                FROM sales_invoices
                WHERE cost_center IN ({ph})
                  AND is_active = 1
                  AND UPPER(COALESCE(status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
                  AND branch_id = ?
            """
            si_params = list(chunk) + [branch_id]
            if customer_kode:
                si_q += " AND customer_kode = ?"
                si_params.append(customer_kode)
            si_q += " GROUP BY cost_center"
            for r_si in rows(c.execute(si_q, tuple(si_params)).fetchall()):
                invoiced_si_map[r_si["cost_center"]] = int(r_si["invoiced"] or 0)

            kwt_q = f"""
                SELECT cost_center, COALESCE(SUM(nominal_tagihan_sen), 0) AS invoiced
                FROM kwitansi
                WHERE cost_center IN ({ph})
                  AND COALESCE(is_active, 1) = 1
                  AND status = 'POSTED'
                  AND tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
                  AND branch_id = ?
            """
            kwt_params = list(chunk) + [branch_id]
            if customer_kode:
                kwt_q += " AND customer_kode = ?"
                kwt_params.append(customer_kode)
            kwt_q += " GROUP BY cost_center"
            for r_kwt in rows(c.execute(kwt_q, tuple(kwt_params)).fetchall()):
                invoiced_kwt_map[r_kwt["cost_center"]] = int(r_kwt["invoiced"] or 0)

        projects = []
        for p in raw_projects:
            cc_kode = p["cost_center"]
            cc_nama = p["nama"]
            kontrak_sen = int(p["nilai_kontrak"] or 0)
            dp_applied_sen = int(p["dp_applied"] or 0)

            # Invoiced value: SUM of active sales_invoices.total + POSTED kwitansi.nominal_tagihan_sen
            invoiced_si_sen = invoiced_si_map.get(cc_kode, 0)
            invoiced_kwt_sen = invoiced_kwt_map.get(cc_kode, 0)
            invoiced_sen = invoiced_si_sen + invoiced_kwt_sen

            # Ratios and flag
            if kontrak_sen > 0:
                dp_ratio = round(dp_applied_sen / kontrak_sen, 4)
                invoiced_ratio = round(invoiced_sen / kontrak_sen, 4)
                if dp_ratio >= PROJECT_DP_HIGH_THRESHOLD:
                    p_flag = PROJECT_FLAG_DP_HIGH
                else:
                    p_flag = ""
            else:
                dp_ratio = 0.0
                invoiced_ratio = 0.0
                p_flag = ""

            projects.append({
                "cost_center": cc_kode,
                "nama": cc_nama,
                "nilai_kontrak": from_sen(kontrak_sen),
                "dp_applied": from_sen(dp_applied_sen),
                "invoiced_value": from_sen(invoiced_sen),
                "dp_ratio": dp_ratio,
                "invoiced_ratio": invoiced_ratio,
                "flag": p_flag,
            })

        return {
            "documents": documents,
            "customers": customers,
            "projects": projects,
        }

