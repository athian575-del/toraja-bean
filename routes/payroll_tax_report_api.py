# routes/payroll_tax_report_api.py
# ─────────────────────────────────────────────────────────────────────────────
# LAPORAN GAJI & UPAH UNTUK PAJAK (SPT MASA PPH 21 / e-BUPOT)
# Menampilkan total per orang per bulan:
# 1. Grup Karyawan (Gaji Bulanan Kantor + Gaji Mingguan Staf)
# 2. Grup Tukang (Upah Harian / Borongan / Mingguan Proyek)
# Disertai NIK (No. KTP), NPWP, PTKP, Total Bruto Objek Pajak, dan Potongan PPh 21.
# Format Ekspor: JSON, Excel (.xlsx), CSV (.csv), dan PDF (.pdf).
# ─────────────────────────────────────────────────────────────────────────────

import io
import csv
import calendar
import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, Query, Response, HTTPException, Depends
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from core.auth import get_current_user
from core.db_adapter import db, rows, row
from core.settings import get_current_branch_id
from core.money import from_sen, to_sen
from core.time_helper import get_current_time_str, get_current_date_str
from core.pdf_generator import render_business_document

router = APIRouter(prefix="/api/payroll/reports/pajak", tags=["payroll-tax-report"])


def _round_rupiah_int(val: Any) -> int:
    """Bulatkan nominal rupiah ke integer terdekat (ROUND_HALF_UP) tanpa truncation int(float)."""
    return int(Decimal(str(val or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _clean_str_param(v: Any) -> Optional[str]:
    """Sanitasi parameter query string, mencegah kontaminasi objek Query instance di pengujian langsung."""
    if isinstance(v, str):
        s = v.strip()
        return s if s else None
    return None


def _resolve_period_bounds(
    tahun: Optional[str] = None,
    bulan: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None
) -> tuple[str, str, str]:
    c_from = _clean_str_param(from_date)
    c_to = _clean_str_param(to_date)
    c_tahun = _clean_str_param(tahun)
    c_bulan = _clean_str_param(bulan)

    now = datetime.date.fromisoformat(get_current_date_str()[:10])
    if c_from and c_to:
        period_key = c_from[:7]
        return c_from, c_to, period_key

    y = int(c_tahun) if c_tahun and c_tahun.isdigit() else now.year
    m = int(c_bulan) if c_bulan and c_bulan.isdigit() else now.month

    # Pastikan range bulan valid (1-12)
    m = max(1, min(12, m))
    last_day = calendar.monthrange(y, m)[1]
    start_dt = f"{y:04d}-{m:02d}-01"
    end_dt = f"{y:04d}-{m:02d}-{last_day:02d}"
    period_key = f"{y:04d}-{m:02d}"
    return start_dt, end_dt, period_key


def _get_branch_info(c, branch_id: int) -> Dict[str, str]:
    b = row(c.execute(
        "SELECT nama, alamat, kota, telp, hp FROM branches WHERE branch_id = ?",
        (branch_id,)
    ).fetchone())
    if not b:
        return {"name": "Kantor", "address": "", "contact": ""}
    return {
        "name": b.get("nama") or "Kantor",
        "address": "\n".join(v for v in [b.get("alamat"), b.get("kota")] if v),
        "contact": " / ".join(v for v in [b.get("telp"), b.get("hp")] if v),
    }


def _fetch_tax_report_data(c, branch_id: int, start_date: str, end_date: str) -> Dict[str, Any]:
    params = {"start_date": start_date, "end_date": end_date, "branch_id": branch_id}
    # ── 1. GRUP KARYAWAN: GAJI BULANAN KANTOR ────────────────────────────────
    g_rows = rows(c.execute(
        """
        SELECT 
            e.kode as employee_kode,
            e.nama,
            COALESCE(e.no_ktp, '') as nik,
            COALESCE(e.npwp, '') as npwp,
            COALESCE(e.status_ptkp, '-') as status_ptkp,
            COALESCE(e.jenis_pegawai, 'Tetap') as jenis_pegawai,
            COALESCE(e.jabatan, '') as jabatan,
            SUM(COALESCE(
                ppr.current_bruto_sen,
                COALESCE(gl.gaji_pokok, 0) + 
                COALESCE(gl.tunj_jabatan, 0) + 
                COALESCE(gl.tunj_makan, 0) + 
                COALESCE(gl.tunj_transport, 0) + 
                COALESCE(gl.lembur, 0) + 
                COALESCE(gl.tunj_lain, 0)
            )) as bruto_sen,
            SUM(COALESCE(
                ppr.pot_pph21_sen - ppr.pph21_refund_sen,
                COALESCE(gl.pot_pph21, 0) - COALESCE(gl.pph21_refund_sen, 0)
            )) as pph21_sen,
            COUNT(DISTINCT gh.kode) as jml_slip
        FROM gaji_lines gl
        JOIN gaji_header gh ON gh.kode = gl.header_kode AND gh.branch_id = gl.branch_id
        JOIN employees e ON e.kode = gl.employee_kode
        LEFT JOIN payroll_pph21_results ppr
          ON ppr.source_type = 'GAJI'
         AND ppr.source_kode = gh.kode
         AND ppr.line_id = gl.id
         AND ppr.is_void = 0
        WHERE gh.tanggal BETWEEN :start_date AND :end_date
          AND UPPER(gh.status) = 'POSTED'
          AND gh.branch_id = :branch_id AND gl.branch_id = :branch_id
        GROUP BY e.kode, e.nama, e.no_ktp, e.npwp, e.status_ptkp, e.jenis_pegawai, e.jabatan
        ORDER BY e.kode ASC
        """,
        params
    ).fetchall())

    # ── 2. GRUP KARYAWAN: GAJI MINGGUAN KARYAWAN ─────────────────────────────
    gm_rows = rows(c.execute(
        """
        SELECT 
            e.kode as employee_kode,
            e.nama,
            COALESCE(e.no_ktp, '') as nik,
            COALESCE(e.npwp, '') as npwp,
            COALESCE(e.status_ptkp, '-') as status_ptkp,
            COALESCE(e.jenis_pegawai, 'Tetap') as jenis_pegawai,
            COALESCE(e.jabatan, '') as jabatan,
            SUM(COALESCE(
                ppr.current_bruto_sen,
                COALESCE(gml.total_insentif, 0) + 
                COALESCE(gml.bbm_parkir, 0) + 
                COALESCE(gml.total_lembur, 0)
            )) as bruto_sen,
            SUM(COALESCE(ppr.pot_pph21_sen - ppr.pph21_refund_sen, 0)) as pph21_sen,
            COUNT(DISTINCT gmh.kode) as jml_slip
        FROM gaji_mingguan_lines gml
        JOIN gaji_mingguan_header gmh ON gmh.kode = gml.header_kode AND gmh.branch_id = gml.branch_id
        JOIN employees e ON e.kode = gml.employee_kode
        LEFT JOIN payroll_pph21_results ppr
          ON ppr.source_type = 'GAJI_MINGGUAN'
         AND ppr.source_kode = gmh.kode
         AND ppr.line_id = gml.id
         AND ppr.is_void = 0
        WHERE gmh.tanggal BETWEEN :start_date AND :end_date
          AND UPPER(gmh.status) = 'POSTED'
          AND gmh.branch_id = :branch_id AND gml.branch_id = :branch_id
          AND NOT EXISTS (
              SELECT 1
              FROM payroll_consolidation_events pce
              JOIN gaji_header gh_c ON gh_c.kode = pce.monthly_header_kode
              JOIN gaji_lines gl_c ON gl_c.header_kode = gh_c.kode AND gl_c.employee_kode = gml.employee_kode
              JOIN payroll_pph21_results ppr_c
                ON ppr_c.source_type = 'GAJI'
               AND ppr_c.source_kode = gh_c.kode
               AND ppr_c.line_id = gl_c.id
               AND ppr_c.is_void = 0
              WHERE pce.weekly_source_kode = gmh.kode
                AND pce.is_void = 0
                AND UPPER(gh_c.status) = 'POSTED'
                AND gh_c.tanggal BETWEEN :start_date AND :end_date
                AND gh_c.branch_id = :branch_id
          )
        GROUP BY e.kode, e.nama, e.no_ktp, e.npwp, e.status_ptkp, e.jenis_pegawai, e.jabatan
        ORDER BY e.kode ASC
        """,
        params
    ).fetchall())

    # Agregasi data karyawan per orang
    karyawan_dict = {}
    for r in g_rows:
        kode = r["employee_kode"]
        karyawan_dict[kode] = {
            "kode": kode,
            "nama": r["nama"],
            "nik": r["nik"],
            "npwp": r["npwp"],
            "status_ptkp": r["status_ptkp"],
            "jenis_pegawai": r["jenis_pegawai"],
            "jabatan": r["jabatan"],
            "bruto_sen": int(r["bruto_sen"] or 0),
            "pph21_sen": int(r["pph21_sen"] or 0),
            "jml_slip": int(r["jml_slip"] or 0),
        }

    for r in gm_rows:
        kode = r["employee_kode"]
        if kode in karyawan_dict:
            karyawan_dict[kode]["bruto_sen"] += int(r["bruto_sen"] or 0)
            karyawan_dict[kode]["pph21_sen"] += int(r["pph21_sen"] or 0)
            karyawan_dict[kode]["jml_slip"] += int(r["jml_slip"] or 0)
        else:
            karyawan_dict[kode] = {
                "kode": kode,
                "nama": r["nama"],
                "nik": r["nik"],
                "npwp": r["npwp"],
                "status_ptkp": r["status_ptkp"],
                "jenis_pegawai": r["jenis_pegawai"],
                "jabatan": r["jabatan"],
                "bruto_sen": int(r["bruto_sen"] or 0),
                "pph21_sen": int(r["pph21_sen"] or 0),
                "jml_slip": int(r["jml_slip"] or 0),
            }

    # ── 3. GRUP TUKANG: UPAH HARIAN / BORONGAN / PROYEK ──────────────────────
    w_rows = rows(c.execute(
        """
        SELECT 
            COALESCE(NULLIF(ul.worker_kode,''), NULLIF(lm.worker_kode,''), lm.nama) as identifier_key,
            COALESCE(w.kode, lm.worker_kode, '-') as worker_kode,
            COALESCE(w.nama, lm.nama) as nama,
            COALESCE(w.no_ktp, '') as nik,
            COALESCE(w.npwp, '') as npwp,
            COALESCE(w.status_ptkp, '-') as status_ptkp,
            COALESCE(w.jenis_pegawai, 'Harian Lepas') as jenis_pegawai,
            COALESCE(lm.jabatan, 'Tukang') as jabatan,
            SUM(COALESCE(
                ppr.current_bruto_sen,
                COALESCE(ul.upah_pokok, 0) + 
                COALESCE(ul.lembur, 0) + 
                COALESCE(ul.uang_makan, 0) + 
                COALESCE(ul.uang_transport, 0) + 
                COALESCE(ul.uang_lain, 0)
            )) as bruto_sen,
            SUM(COALESCE(
                ppr.pot_pph21_sen - ppr.pph21_refund_sen,
                COALESCE(ul.pot_pph21, 0) - COALESCE(ul.pph21_refund_sen, 0)
            )) as pph21_sen,
            SUM(COALESCE(ul.hari_kerja_aktual, ul.hari_kerja, 0)) as total_hari_kerja,
            COUNT(DISTINCT uh.kode) as jml_slip
        FROM upah_lines ul
        JOIN upah_header uh ON uh.kode = ul.header_kode AND uh.branch_id = ul.branch_id
        JOIN labor_members lm ON lm.id = ul.member_id
        LEFT JOIN workers w ON w.kode = COALESCE(NULLIF(ul.worker_kode,''), NULLIF(lm.worker_kode,''))
        LEFT JOIN payroll_pph21_results ppr
          ON ppr.source_type = 'UPAH'
         AND ppr.source_kode = uh.kode
         AND ppr.line_id = ul.id
         AND ppr.is_void = 0
        WHERE uh.tanggal BETWEEN :start_date AND :end_date
          AND UPPER(uh.status) = 'POSTED'
          AND uh.branch_id = :branch_id AND ul.branch_id = :branch_id
        GROUP BY 
            COALESCE(NULLIF(ul.worker_kode,''), NULLIF(lm.worker_kode,''), lm.nama),
            COALESCE(w.kode, lm.worker_kode, '-'),
            COALESCE(w.nama, lm.nama),
            w.no_ktp,
            w.npwp,
            w.status_ptkp,
            w.jenis_pegawai,
            lm.jabatan
        ORDER BY COALESCE(w.nama, lm.nama) ASC
        """,
        params
    ).fetchall())

    tukang_list = []
    for r in w_rows:
        bruto_sen = int(r["bruto_sen"] or 0)
        pph21_sen = int(r["pph21_sen"] or 0)
        netto_sen = bruto_sen - pph21_sen
        bruto_dec = from_sen(bruto_sen)
        pph21_dec = from_sen(pph21_sen)
        netto_dec = from_sen(netto_sen)
        tukang_list.append({
            "kode": r["worker_kode"],
            "nama": r["nama"],
            "nik": r["nik"],
            "npwp": r["npwp"],
            "status_ptkp": r["status_ptkp"] or "-",
            "jenis_pegawai": r["jenis_pegawai"] or "Harian Lepas",
            "jabatan": r["jabatan"] or "Tukang",
            "total_pendapatan": bruto_dec,
            "potongan_pph21": pph21_dec,
            "total_netto": netto_dec,
            "bruto_setelah_pph21": netto_dec,
            "total_hari_kerja": float(r["total_hari_kerja"] or 0),
            "jml_slip": int(r["jml_slip"] or 0),
            "bruto_sen": bruto_sen,
            "pph21_sen": pph21_sen,
            "netto_sen": netto_sen,
        })

    karyawan_list = []
    for k in sorted(karyawan_dict.keys()):
        item = karyawan_dict[k]
        bruto_sen = item["bruto_sen"]
        pph21_sen = item["pph21_sen"]
        netto_sen = bruto_sen - pph21_sen
        bruto_dec = from_sen(bruto_sen)
        pph21_dec = from_sen(pph21_sen)
        netto_dec = from_sen(netto_sen)
        karyawan_list.append({
            "kode": item["kode"],
            "nama": item["nama"],
            "nik": item["nik"],
            "npwp": item["npwp"],
            "status_ptkp": item["status_ptkp"] or "-",
            "jenis_pegawai": item["jenis_pegawai"] or "Tetap",
            "jabatan": item["jabatan"] or "Karyawan",
            "total_pendapatan": bruto_dec,
            "potongan_pph21": pph21_dec,
            "total_netto": netto_dec,
            "bruto_setelah_pph21": netto_dec,
            "jml_slip": item["jml_slip"],
            "bruto_sen": bruto_sen,
            "pph21_sen": pph21_sen,
            "netto_sen": netto_sen,
        })

    # Subtotals & Grand Totals dalam integer sen agar bebas float drift
    tot_bruto_karyawan_sen = sum(x["bruto_sen"] for x in karyawan_list)
    tot_pph21_karyawan_sen = sum(x["pph21_sen"] for x in karyawan_list)
    tot_netto_karyawan_sen = sum(x["netto_sen"] for x in karyawan_list)

    tot_bruto_tukang_sen = sum(x["bruto_sen"] for x in tukang_list)
    tot_pph21_tukang_sen = sum(x["pph21_sen"] for x in tukang_list)
    tot_netto_tukang_sen = sum(x["netto_sen"] for x in tukang_list)

    grand_total_bruto_sen = tot_bruto_karyawan_sen + tot_bruto_tukang_sen
    grand_total_pph21_sen = tot_pph21_karyawan_sen + tot_pph21_tukang_sen
    grand_total_netto_sen = tot_netto_karyawan_sen + tot_netto_tukang_sen

    return {
        "karyawan": karyawan_list,
        "tukang": tukang_list,
        "summary": {
            "count_karyawan": len(karyawan_list),
            "total_pendapatan_karyawan": from_sen(tot_bruto_karyawan_sen),
            "total_pph21_karyawan": from_sen(tot_pph21_karyawan_sen),
            "total_netto_karyawan": from_sen(tot_netto_karyawan_sen),
            "count_tukang": len(tukang_list),
            "total_pendapatan_tukang": from_sen(tot_bruto_tukang_sen),
            "total_pph21_tukang": from_sen(tot_pph21_tukang_sen),
            "total_netto_tukang": from_sen(tot_netto_tukang_sen),
            "grand_total_pendapatan": from_sen(grand_total_bruto_sen),
            "grand_total_pph21": from_sen(grand_total_pph21_sen),
            "grand_total_netto": from_sen(grand_total_netto_sen),
            "grand_total_bruto_setelah_pph21": from_sen(grand_total_netto_sen),
            "grand_total_orang": len(karyawan_list) + len(tukang_list),
        }
    }


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

@router.get("")
def get_laporan_pajak_payroll(
    tahun: Optional[str] = None,
    bulan: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
):
    """
    Mengambil data rekapitulasi gaji & upah per orang untuk keperluan pajak (PPh 21 / e-Bupot).
    Memisahkan kelompok Karyawan dan Tukang, lengkap dengan NIK, NPWP, PTKP, dan total pendapatan.
    """
    start_dt, end_dt, period_key = _resolve_period_bounds(tahun, bulan, from_date, to_date)
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = _fetch_tax_report_data(c, branch_id, start_dt, end_dt)
        return {
            "periode": period_key,
            "from_date": start_dt,
            "to_date": end_dt,
            "branch_id": branch_id,
            "karyawan": data["karyawan"],
            "tukang": data["tukang"],
            "summary": data["summary"]
        }


@router.get("/export-excel")
def export_excel_laporan_pajak_payroll(
    tahun: Optional[str] = None,
    bulan: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
):
    """
    Unduh laporan pajak gaji & upah dalam format spreadsheet Excel asli (.xlsx) siap olah.
    Terdiri dari lembar 'Karyawan', lembar 'Tukang', dan lembar 'Rekapitulasi SPT'.
    NIK dan NPWP diformat teks agar tidak terpotong atau terkonversi ke notasi ilmiah.
    """
    start_dt, end_dt, period_key = _resolve_period_bounds(tahun, bulan, from_date, to_date)
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = _fetch_tax_report_data(c, branch_id, start_dt, end_dt)
        branch_info = _get_branch_info(c, branch_id)

    wb = Workbook()

    # Styling Palet Warna ERP Profesional
    hdr_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
    sub_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
    alt_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    hdr_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=14, bold=True, color="1E3A5F")
    subtitle_font = Font(name="Calibri", size=10, italic=True, color="475569")
    bold_font = Font(name="Calibri", size=11, bold=True, color="000000")
    regular_font = Font(name="Calibri", size=11, color="000000")

    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1")
    )
    total_border = Border(
        top=Side(style="thin", color="475569"),
        bottom=Side(style="double", color="1E3A5F")
    )

    # ─────────────────────────────────────────────────────────────────────────
    # SHEET 1: KARYAWAN KANTOR
    # ─────────────────────────────────────────────────────────────────────────
    ws_karyawan = wb.active
    ws_karyawan.title = "Karyawan"

    # Judul
    ws_karyawan.cell(row=1, column=1, value="LAPORAN GAJI KARYAWAN UNTUK PAJAK (PPh 21)").font = title_font
    ws_karyawan.cell(row=2, column=1, value=f"Entitas: {branch_info['name']} | Periode: {period_key} ({start_dt} s.d. {end_dt})").font = subtitle_font

    emp_headers = [
        "No", "Kode Karyawan", "Nama Lengkap", "NIK (No. KTP)", "NPWP",
        "PTKP", "Jenis Pegawai", "Jabatan", "Total Pendapatan (Bruto)",
        "Potongan PPh 21", "Bruto Setelah PPh 21", "Jml Slip"
    ]
    for col_idx, h in enumerate(emp_headers, 1):
        cell = ws_karyawan.cell(row=4, column=col_idx, value=h)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    curr_row = 5
    for idx, emp in enumerate(data["karyawan"], 1):
        row_fill = alt_fill if idx % 2 == 0 else white_fill
        cells = [
            ws_karyawan.cell(row=curr_row, column=1, value=idx),
            ws_karyawan.cell(row=curr_row, column=2, value=emp["kode"]),
            ws_karyawan.cell(row=curr_row, column=3, value=emp["nama"]),
            ws_karyawan.cell(row=curr_row, column=4, value=str(emp["nik"] or "-")),
            ws_karyawan.cell(row=curr_row, column=5, value=str(emp["npwp"] or "-")),
            ws_karyawan.cell(row=curr_row, column=6, value=emp["status_ptkp"]),
            ws_karyawan.cell(row=curr_row, column=7, value=emp["jenis_pegawai"]),
            ws_karyawan.cell(row=curr_row, column=8, value=emp["jabatan"]),
            ws_karyawan.cell(row=curr_row, column=9, value=_round_rupiah_int(emp["total_pendapatan"])),
            ws_karyawan.cell(row=curr_row, column=10, value=_round_rupiah_int(emp["potongan_pph21"])),
            ws_karyawan.cell(row=curr_row, column=11, value=_round_rupiah_int(emp["total_netto"])),
            ws_karyawan.cell(row=curr_row, column=12, value=emp["jml_slip"]),
        ]
        for c in cells:
            c.font = regular_font
            c.fill = row_fill
            c.border = thin_border

        # Format Teks untuk NIK dan NPWP agar tidak diubah Excel ke scientific notation
        cells[3].number_format = "@"
        cells[4].number_format = "@"

        # Format Rupiah
        cells[8].number_format = "#,##0"
        cells[9].number_format = "#,##0"
        cells[10].number_format = "#,##0"

        # Alignments
        cells[0].alignment = Alignment(horizontal="center")
        cells[1].alignment = Alignment(horizontal="center")
        cells[3].alignment = Alignment(horizontal="center")
        cells[4].alignment = Alignment(horizontal="center")
        cells[5].alignment = Alignment(horizontal="center")
        cells[8].alignment = Alignment(horizontal="right")
        cells[9].alignment = Alignment(horizontal="right")
        cells[10].alignment = Alignment(horizontal="right")
        cells[11].alignment = Alignment(horizontal="center")

        curr_row += 1

    # Baris Subtotal Karyawan
    ws_karyawan.cell(row=curr_row, column=1, value="")
    sub_label = ws_karyawan.cell(row=curr_row, column=2, value="SUBTOTAL KARYAWAN")
    sub_label.font = bold_font
    ws_karyawan.merge_cells(start_row=curr_row, start_column=2, end_row=curr_row, end_column=8)

    sub_bruto = ws_karyawan.cell(row=curr_row, column=9, value=_round_rupiah_int(data["summary"]["total_pendapatan_karyawan"]))
    sub_pph = ws_karyawan.cell(row=curr_row, column=10, value=_round_rupiah_int(data["summary"]["total_pph21_karyawan"]))
    sub_netto = ws_karyawan.cell(row=curr_row, column=11, value=_round_rupiah_int(data["summary"]["total_netto_karyawan"]))
    sub_count = ws_karyawan.cell(row=curr_row, column=12, value=data["summary"]["count_karyawan"])

    for c in [sub_bruto, sub_pph, sub_netto, sub_count, sub_label]:
        c.font = bold_font
    for c in [sub_bruto, sub_pph, sub_netto]:
        c.number_format = "#,##0"
        c.alignment = Alignment(horizontal="right")
    sub_count.alignment = Alignment(horizontal="center")

    for col_idx in range(1, 13):
        c = ws_karyawan.cell(row=curr_row, column=col_idx)
        c.border = total_border
        c.fill = sub_fill

    # ─────────────────────────────────────────────────────────────────────────
    # SHEET 2: TUKANG & PEKERJA LAPANGAN
    # ─────────────────────────────────────────────────────────────────────────
    ws_tukang = wb.create_sheet(title="Tukang")

    ws_tukang.cell(row=1, column=1, value="LAPORAN UPAH TUKANG & LAPANGAN UNTUK PAJAK (PPh 21)").font = title_font
    ws_tukang.cell(row=2, column=1, value=f"Entitas: {branch_info['name']} | Periode: {period_key} ({start_dt} s.d. {end_dt})").font = subtitle_font

    tkg_headers = [
        "No", "ID Pekerja", "Nama Pekerja", "NIK (No. KTP)", "NPWP",
        "PTKP", "Klasifikasi", "Jabatan / Keahlian", "Hari Kerja", "Total Upah (Bruto)",
        "Potongan PPh 21", "Bruto Setelah PPh 21", "Jml Dokumen"
    ]
    for col_idx, h in enumerate(tkg_headers, 1):
        cell = ws_tukang.cell(row=4, column=col_idx, value=h)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    curr_row_t = 5
    for idx, tkg in enumerate(data["tukang"], 1):
        row_fill = alt_fill if idx % 2 == 0 else white_fill
        cells = [
            ws_tukang.cell(row=curr_row_t, column=1, value=idx),
            ws_tukang.cell(row=curr_row_t, column=2, value=tkg["kode"]),
            ws_tukang.cell(row=curr_row_t, column=3, value=tkg["nama"]),
            ws_tukang.cell(row=curr_row_t, column=4, value=str(tkg["nik"] or "-")),
            ws_tukang.cell(row=curr_row_t, column=5, value=str(tkg["npwp"] or "-")),
            ws_tukang.cell(row=curr_row_t, column=6, value=tkg["status_ptkp"]),
            ws_tukang.cell(row=curr_row_t, column=7, value=tkg["jenis_pegawai"]),
            ws_tukang.cell(row=curr_row_t, column=8, value=tkg["jabatan"]),
            ws_tukang.cell(row=curr_row_t, column=9, value=tkg["total_hari_kerja"]),
            ws_tukang.cell(row=curr_row_t, column=10, value=_round_rupiah_int(tkg["total_pendapatan"])),
            ws_tukang.cell(row=curr_row_t, column=11, value=_round_rupiah_int(tkg["potongan_pph21"])),
            ws_tukang.cell(row=curr_row_t, column=12, value=_round_rupiah_int(tkg["total_netto"])),
            ws_tukang.cell(row=curr_row_t, column=13, value=tkg["jml_slip"]),
        ]
        for c in cells:
            c.font = regular_font
            c.fill = row_fill
            c.border = thin_border

        cells[3].number_format = "@"
        cells[4].number_format = "@"
        cells[8].number_format = "0.0"
        cells[9].number_format = "#,##0"
        cells[10].number_format = "#,##0"
        cells[11].number_format = "#,##0"

        cells[0].alignment = Alignment(horizontal="center")
        cells[1].alignment = Alignment(horizontal="center")
        cells[3].alignment = Alignment(horizontal="center")
        cells[4].alignment = Alignment(horizontal="center")
        cells[5].alignment = Alignment(horizontal="center")
        cells[8].alignment = Alignment(horizontal="center")
        cells[9].alignment = Alignment(horizontal="right")
        cells[10].alignment = Alignment(horizontal="right")
        cells[11].alignment = Alignment(horizontal="right")
        cells[12].alignment = Alignment(horizontal="center")

        curr_row_t += 1

    # Baris Subtotal Tukang
    ws_tukang.cell(row=curr_row_t, column=1, value="")
    sub_label_t = ws_tukang.cell(row=curr_row_t, column=2, value="SUBTOTAL TUKANG")
    sub_label_t.font = bold_font
    ws_tukang.merge_cells(start_row=curr_row_t, start_column=2, end_row=curr_row_t, end_column=8)

    tot_hari = sum(x["total_hari_kerja"] for x in data["tukang"])
    sub_hari_t = ws_tukang.cell(row=curr_row_t, column=9, value=tot_hari)
    sub_bruto_t = ws_tukang.cell(row=curr_row_t, column=10, value=_round_rupiah_int(data["summary"]["total_pendapatan_tukang"]))
    sub_pph_t = ws_tukang.cell(row=curr_row_t, column=11, value=_round_rupiah_int(data["summary"]["total_pph21_tukang"]))
    sub_netto_t = ws_tukang.cell(row=curr_row_t, column=12, value=_round_rupiah_int(data["summary"]["total_netto_tukang"]))
    sub_count_t = ws_tukang.cell(row=curr_row_t, column=13, value=data["summary"]["count_tukang"])

    for c in [sub_hari_t, sub_bruto_t, sub_pph_t, sub_netto_t, sub_count_t, sub_label_t]:
        c.font = bold_font
    for c in [sub_bruto_t, sub_pph_t, sub_netto_t]:
        c.number_format = "#,##0"
        c.alignment = Alignment(horizontal="right")
    sub_hari_t.alignment = Alignment(horizontal="center")
    sub_count_t.alignment = Alignment(horizontal="center")

    for col_idx in range(1, 14):
        c = ws_tukang.cell(row=curr_row_t, column=col_idx)
        c.border = total_border
        c.fill = sub_fill

    # ─────────────────────────────────────────────────────────────────────────
    # SHEET 3: REKAPITULASI OBJEK PAJAK SPT MASA
    # ─────────────────────────────────────────────────────────────────────────
    ws_rekap = wb.create_sheet(title="Rekapitulasi SPT")
    ws_rekap.cell(row=1, column=1, value="REKAPITULASI OBJEK PPH 21 UNTUK PELAPORAN SPT MASA").font = title_font
    ws_rekap.cell(row=2, column=1, value=f"Periode: {period_key} ({start_dt} s.d. {end_dt})").font = subtitle_font

    r_headers = ["No", "Kelompok Objek Pajak", "Klasifikasi Pegawai", "Jumlah Orang", "Penghasilan Bruto (DPP)", "Potongan PPh 21", "Bruto Setelah PPh 21"]
    for col_idx, h in enumerate(r_headers, 1):
        cell = ws_rekap.cell(row=4, column=col_idx, value=h)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    rekap_rows = [
        (1, "Grup Karyawan Kantor", "Pegawai Tetap / Staf", data["summary"]["count_karyawan"], _round_rupiah_int(data["summary"]["total_pendapatan_karyawan"]), _round_rupiah_int(data["summary"]["total_pph21_karyawan"]), _round_rupiah_int(data["summary"]["total_netto_karyawan"])),
        (2, "Grup Tukang Lapangan", "Pegawai Tidak Tetap / Harian", data["summary"]["count_tukang"], _round_rupiah_int(data["summary"]["total_pendapatan_tukang"]), _round_rupiah_int(data["summary"]["total_pph21_tukang"]), _round_rupiah_int(data["summary"]["total_netto_tukang"])),
    ]

    r_curr = 5
    for r_item in rekap_rows:
        for c_idx, val in enumerate(r_item, 1):
            c = ws_rekap.cell(row=r_curr, column=c_idx, value=val)
            c.font = regular_font
            c.border = thin_border
            if c_idx in [5, 6, 7]:
                c.number_format = "#,##0"
                c.alignment = Alignment(horizontal="right")
            elif c_idx in [1, 4]:
                c.alignment = Alignment(horizontal="center")
        r_curr += 1

    # Grand Total Rekap
    ws_rekap.cell(row=r_curr, column=1, value="")
    gt_label = ws_rekap.cell(row=r_curr, column=2, value="GRAND TOTAL SPT MASA")
    ws_rekap.merge_cells(start_row=r_curr, start_column=2, end_row=r_curr, end_column=3)
    gt_count = ws_rekap.cell(row=r_curr, column=4, value=data["summary"]["grand_total_orang"])
    gt_bruto = ws_rekap.cell(row=r_curr, column=5, value=_round_rupiah_int(data["summary"]["grand_total_pendapatan"]))
    gt_pph = ws_rekap.cell(row=r_curr, column=6, value=_round_rupiah_int(data["summary"]["grand_total_pph21"]))
    gt_netto = ws_rekap.cell(row=r_curr, column=7, value=_round_rupiah_int(data["summary"]["grand_total_netto"]))

    for c in [gt_label, gt_count, gt_bruto, gt_pph, gt_netto]:
        c.font = bold_font
    for c in [gt_bruto, gt_pph, gt_netto]:
        c.number_format = "#,##0"
        c.alignment = Alignment(horizontal="right")
    gt_count.alignment = Alignment(horizontal="center")

    for col_idx in range(1, 8):
        c = ws_rekap.cell(row=r_curr, column=col_idx)
        c.border = total_border
        c.fill = sub_fill

    # Otomatisasi lebar kolom pada semua lembar
    for ws in wb.worksheets:
        for col in ws.columns:
            col_letter = get_column_letter(col[0].column)
            max_len = 0
            for cell in col:
                val_str = str(cell.value or "")
                if len(val_str) > max_len and "\n" not in val_str and cell.row > 2:
                    max_len = len(val_str)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    output = io.BytesIO()
    wb.save(output)
    excel_bytes = output.getvalue()
    filename = f"laporan-pajak-gaji-upah-{period_key}.xlsx"
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/export-csv")
def export_csv_laporan_pajak_payroll(
    tahun: Optional[str] = None,
    bulan: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
):
    """
    Unduh laporan pajak gaji & upah dalam format CSV UTF-8 kompatibel Excel / e-SPT.
    """
    start_dt, end_dt, period_key = _resolve_period_bounds(tahun, bulan, from_date, to_date)
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = _fetch_tax_report_data(c, branch_id, start_dt, end_dt)
        branch_info = _get_branch_info(c, branch_id)

    output = io.StringIO()
    # Tulis BOM UTF-8 agar Excel langsung mengenali karakter dan format
    output.write('\ufeff')
    writer = csv.writer(output, delimiter=';')

    writer.writerow(["LAPORAN GAJI & UPAH UNTUK PAJAK (SPT MASA PPH 21)"])
    writer.writerow(["Entitas / Cabang", branch_info["name"]])
    writer.writerow(["Periode", f"{period_key} ({start_dt} s.d. {end_dt})"])
    writer.writerow(["Tanggal Cetak", get_current_time_str()])
    writer.writerow([])

    # BAGIAN 1: KARYAWAN
    writer.writerow(["=== GRUP KARYAWAN (PEGAWAI KANTOR & STAF) ==="])
    writer.writerow([
        "No", "Kode", "Nama Lengkap", "NIK (No KTP)", "NPWP", "PTKP", 
        "Jenis Pegawai", "Jabatan", "Total Pendapatan (Bruto)", "Potongan PPh 21", "Bruto Setelah PPh 21", "Jml Slip"
    ])
    for idx, emp in enumerate(data["karyawan"], 1):
        writer.writerow([
            idx,
            emp["kode"],
            emp["nama"],
            f"'{emp['nik']}" if emp["nik"] else "-",
            f"'{emp['npwp']}" if emp["npwp"] else "-",
            emp["status_ptkp"],
            emp["jenis_pegawai"],
            emp["jabatan"],
            _round_rupiah_int(emp["total_pendapatan"]),
            _round_rupiah_int(emp["potongan_pph21"]),
            _round_rupiah_int(emp["total_netto"]),
            emp["jml_slip"]
        ])
    writer.writerow([
        "SUBTOTAL KARYAWAN", "", "", "", "", "", "", "",
        _round_rupiah_int(data["summary"]["total_pendapatan_karyawan"]),
        _round_rupiah_int(data["summary"]["total_pph21_karyawan"]),
        _round_rupiah_int(data["summary"]["total_netto_karyawan"]),
        data["summary"]["count_karyawan"]
    ])
    writer.writerow([])

    # BAGIAN 2: TUKANG
    writer.writerow(["=== GRUP TUKANG & PEKERJA LAPANGAN (UPAH PROYEK / MINGGUAN / HARIAN) ==="])
    writer.writerow([
        "No", "Kode", "Nama Pekerja", "NIK (No KTP)", "NPWP", "PTKP", 
        "Klasifikasi", "Jabatan / Keahlian", "Total Upah (Bruto)", "Potongan PPh 21", "Bruto Setelah PPh 21", "Hari Kerja", "Jml Dokumen"
    ])
    for idx, tkg in enumerate(data["tukang"], 1):
        writer.writerow([
            idx,
            tkg["kode"],
            tkg["nama"],
            f"'{tkg['nik']}" if tkg["nik"] else "-",
            f"'{tkg['npwp']}" if tkg["npwp"] else "-",
            tkg["status_ptkp"],
            tkg["jenis_pegawai"],
            tkg["jabatan"],
            _round_rupiah_int(tkg["total_pendapatan"]),
            _round_rupiah_int(tkg["potongan_pph21"]),
            _round_rupiah_int(tkg["total_netto"]),
            tkg["total_hari_kerja"],
            tkg["jml_slip"]
        ])
    writer.writerow([
        "SUBTOTAL TUKANG", "", "", "", "", "", "", "",
        _round_rupiah_int(data["summary"]["total_pendapatan_tukang"]),
        _round_rupiah_int(data["summary"]["total_pph21_tukang"]),
        _round_rupiah_int(data["summary"]["total_netto_tukang"]),
        "",
        data["summary"]["count_tukang"]
    ])
    writer.writerow([])

    # BAGIAN 3: GRAND TOTAL
    writer.writerow(["=== RINGKASAN REKAPITULASI OBJEK PAJAK ==="])
    writer.writerow(["GRAND TOTAL OBJEK PAJAK (Bruto Karyawan + Tukang)", _round_rupiah_int(data["summary"]["grand_total_pendapatan"])])
    writer.writerow(["GRAND TOTAL POTONGAN PPH 21", _round_rupiah_int(data["summary"]["grand_total_pph21"])])
    writer.writerow(["GRAND TOTAL BRUTO SETELAH PPH 21", _round_rupiah_int(data["summary"]["grand_total_bruto_setelah_pph21"])])
    writer.writerow(["TOTAL KESELURUHAN PERSONIL", data["summary"]["grand_total_orang"]])

    csv_content = output.getvalue()
    filename = f"laporan-pajak-gaji-upah-{period_key}.csv"
    return Response(
        content=csv_content.encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/pdf")
def export_pdf_laporan_pajak_payroll(
    tahun: Optional[str] = None,
    bulan: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
):
    """
    Unduh dokumen cetak resmi PDF Laporan Gaji & Upah Pajak.
    """
    start_dt, end_dt, period_key = _resolve_period_bounds(tahun, bulan, from_date, to_date)
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = _fetch_tax_report_data(c, branch_id, start_dt, end_dt)
        branch_info = _get_branch_info(c, branch_id)

        printable_rows = []
        # Tambahkan Karyawan
        for emp in data["karyawan"]:
            printable_rows.append({
                "grup": "Karyawan",
                "kode": emp["kode"],
                "nama": emp["nama"],
                "nik": emp["nik"] or "-",
                "npwp": emp["npwp"] or "-",
                "ptkp": emp["status_ptkp"],
                "bruto": emp["bruto_sen"],
                "pph21": emp["pph21_sen"],
            })

        # Tambahkan Tukang
        for tkg in data["tukang"]:
            printable_rows.append({
                "grup": "Tukang",
                "kode": tkg["kode"],
                "nama": tkg["nama"],
                "nik": tkg["nik"] or "-",
                "npwp": tkg["npwp"] or "-",
                "ptkp": tkg["status_ptkp"],
                "bruto": tkg["bruto_sen"],
                "pph21": tkg["pph21_sen"],
            })

        total_bruto_sen = sum(r["bruto"] for r in printable_rows)
        total_pph21_sen = sum(r["pph21"] for r in printable_rows)

        context = {
            "branch": branch_info,
            "document": {
                "type": "PAYROLL_TAX_REPORT",
                "title": "Laporan Gaji & Upah untuk Pajak (PPh 21)",
                "number": f"PPH21-{period_key.replace('-', '')}",
                "date": end_dt,
                "status": "POSTED",
                "metadata": [
                    {"label": "Periode", "value": f"{start_dt} s.d. {end_dt}"},
                    {"label": "Karyawan", "value": f"{data['summary']['count_karyawan']} Orang"},
                    {"label": "Tukang / Lapangan", "value": f"{data['summary']['count_tukang']} Orang"},
                ],
            },
            "columns": [
                {"key": "grup", "label": "Grup", "width": "20mm"},
                {"key": "nama", "label": "Nama Lengkap"},
                {"key": "nik", "label": "NIK", "width": "35mm"},
                {"key": "npwp", "label": "NPWP", "width": "35mm"},
                {"key": "ptkp", "label": "PTKP", "width": "18mm"},
                {"key": "bruto", "label": "Penghasilan Bruto", "kind": "money", "align": "right", "width": "32mm"},
                {"key": "pph21", "label": "PPh 21 Dipotong", "kind": "money", "align": "right", "width": "30mm"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total Bruto Objek Pajak", "value": total_bruto_sen, "kind": "money"},
                {"label": "Total Potongan PPh 21", "value": total_pph21_sen, "kind": "money"},
            ],
            "generated_at": get_current_time_str(),
        }
        rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)

    filename = f"laporan-pajak-gaji-upah-{period_key}"
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'}
    )
