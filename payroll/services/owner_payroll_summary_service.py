import calendar
from datetime import datetime, date
from typing import Dict, Any, List

from core.money import from_sen
from core.settings import get_current_branch_id
from core.time_helper import get_current_date_str

BULAN_INDONESIA = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]


def to_rupiah(sen: int) -> float:
    return float(from_sen(sen or 0))


class OwnerPayrollSummaryService:
    @staticmethod
    def get_summary(c, year: int = None, month: int = None, from_date: str = None, to_date: str = None) -> Dict[str, Any]:
        branch_id = get_current_branch_id(c)
        today = get_current_date_str()
        today_dt = datetime.strptime(today[:10], "%Y-%m-%d").date()

        # Resolusi Tahun & Bulan default
        if from_date and not year and not month:
            try:
                dt = datetime.strptime(from_date[:10], "%Y-%m-%d").date()
                year, month = dt.year, dt.month
            except Exception:
                year, month = today_dt.year, today_dt.month
        else:
            if not year or year < 2000 or year > 2099:
                year = today_dt.year
            if not month or month < 1 or month > 12:
                month = today_dt.month

        days_in_month = calendar.monthrange(year, month)[1]
        month_start = f"{year:04d}-{month:02d}-01"
        month_end = f"{year:04d}-{month:02d}-{days_in_month:02d}"

        # Jika filter tanggal khusus tidak diisi, gunakan awal s.d. akhir bulan
        start_filter = from_date if from_date else month_start
        end_filter = to_date if to_date else month_end

        month_label = f"{BULAN_INDONESIA[month]} {year}"

        # ── 1. Matriks 4/5 Minggu Kalender dalam Bulan Terpilih ────────────────
        weeks_def = [
            (1, 1, 7),
            (2, 8, 14),
            (3, 15, 21),
            (4, 22, 28),
        ]
        if days_in_month >= 29:
            weeks_def.append((5, 29, days_in_month))

        month_start = f"{year:04d}-{month:02d}-01"
        month_end = f"{year:04d}-{month:02d}-{days_in_month:02d}"

        upah_by_day: Dict[str, tuple[int, int]] = {}
        for ur in c.execute("""
            SELECT substr(uh.tanggal, 1, 10) AS tgl,
                   COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS bruto,
                   COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain
                               - ul.pot_kasbon - ul.pot_lain - ul.pot_bpjs_kes - ul.pot_bpjs_tk - ul.pot_pph21
                               + ul.pph21_refund_sen), 0) AS netto
            FROM upah_header uh
            JOIN upah_lines ul ON ul.header_kode = uh.kode
            WHERE uh.tanggal BETWEEN ? AND ?
              AND UPPER(uh.status) = 'POSTED'
              AND uh.branch_id = ?
            GROUP BY substr(uh.tanggal, 1, 10)
        """, (month_start, month_end, branch_id)).fetchall():
            upah_by_day[ur["tgl"]] = (int(ur["bruto"] or 0), int(ur["netto"] or 0))

        gm_by_day: Dict[str, tuple[int, int]] = {}
        for gr in c.execute("""
            SELECT substr(gmh.tanggal, 1, 10) AS tgl,
                   COALESCE(SUM(gml.total_insentif + gml.bbm_parkir + gml.total_lembur), 0) AS bruto,
                   COALESCE(SUM(gml.total_insentif + gml.bbm_parkir + gml.total_lembur - gml.pot_kasbon - gml.pot_lain), 0) AS netto
            FROM gaji_mingguan_header gmh
            JOIN gaji_mingguan_lines gml ON gml.header_kode = gmh.kode
            WHERE gmh.tanggal BETWEEN ? AND ?
              AND UPPER(gmh.status) = 'POSTED'
              AND gmh.branch_id = ?
            GROUP BY substr(gmh.tanggal, 1, 10)
        """, (month_start, month_end, branch_id)).fetchall():
            gm_by_day[gr["tgl"]] = (int(gr["bruto"] or 0), int(gr["netto"] or 0))

        gk_by_day: Dict[str, tuple[int, int]] = {}
        for kr in c.execute("""
            SELECT substr(gh.tanggal, 1, 10) AS tgl,
                   COALESCE(SUM(gl.gaji_pokok + gl.tunj_jabatan + gl.tunj_makan + gl.tunj_transport + gl.lembur + gl.tunj_lain), 0) AS bruto,
                   COALESCE(SUM(gl.gaji_pokok + gl.tunj_jabatan + gl.tunj_makan + gl.tunj_transport + gl.lembur + gl.tunj_lain
                               - gl.pot_bpjs_kes - gl.pot_bpjs_tk - gl.pot_pph21 - gl.pot_kasbon - gl.pot_lain
                               + gl.pph21_refund_sen), 0) AS netto
            FROM gaji_header gh
            JOIN gaji_lines gl ON gl.header_kode = gh.kode
            WHERE gh.tanggal BETWEEN ? AND ?
              AND UPPER(gh.status) = 'POSTED'
              AND gh.branch_id = ?
            GROUP BY substr(gh.tanggal, 1, 10)
        """, (month_start, month_end, branch_id)).fetchall():
            gk_by_day[kr["tgl"]] = (int(kr["bruto"] or 0), int(kr["netto"] or 0))

        month_payment_rows = c.execute("""
            SELECT pl.nominal AS nom,
                   CASE WHEN uh.kode IS NOT NULL THEN substr(uh.tanggal, 1, 10) ELSE '' END AS uh_tgl,
                   CASE WHEN gmh.kode IS NOT NULL THEN substr(gmh.tanggal, 1, 10) ELSE '' END AS gmh_tgl,
                   CASE WHEN gh.kode IS NOT NULL THEN substr(gh.tanggal, 1, 10) ELSE '' END AS gh_tgl
            FROM payroll_payment_lines pl
            JOIN payment_out_header ph ON ph.kode = pl.header_kode
            LEFT JOIN upah_header uh ON uh.kode = pl.upah_header_kode
                 AND uh.branch_id = ? AND UPPER(uh.status) = 'POSTED' AND uh.tanggal BETWEEN ? AND ?
            LEFT JOIN gaji_mingguan_header gmh ON gmh.kode = pl.gaji_mingguan_header_kode
                 AND gmh.branch_id = ? AND UPPER(gmh.status) = 'POSTED' AND gmh.tanggal BETWEEN ? AND ?
            LEFT JOIN gaji_header gh ON gh.kode = pl.gaji_header_kode
                 AND gh.branch_id = ? AND UPPER(gh.status) = 'POSTED' AND gh.tanggal BETWEEN ? AND ?
            WHERE UPPER(ph.status) = 'POSTED'
              AND ph.branch_id = ?
              AND (uh.kode IS NOT NULL OR gmh.kode IS NOT NULL OR gh.kode IS NOT NULL)
        """, (
            branch_id, month_start, month_end,
            branch_id, month_start, month_end,
            branch_id, month_start, month_end,
            branch_id,
        )).fetchall()

        weekly_matrix = []
        month_upah_sen = 0
        month_gm_sen = 0
        month_gk_sen = 0
        month_paid_sen = 0

        for w_num, s_day, e_day in weeks_def:
            w_start = f"{year:04d}-{month:02d}-{s_day:02d}"
            w_end = f"{year:04d}-{month:02d}-{e_day:02d}"
            w_label = f"Minggu {w_num} ({s_day:02d} - {e_day:02d} {BULAN_INDONESIA[month][:3]})"

            u_bruto = sum(v[0] for d, v in upah_by_day.items() if w_start <= d <= w_end)
            u_netto = sum(v[1] for d, v in upah_by_day.items() if w_start <= d <= w_end)
            gm_bruto = sum(v[0] for d, v in gm_by_day.items() if w_start <= d <= w_end)
            gm_netto = sum(v[1] for d, v in gm_by_day.items() if w_start <= d <= w_end)
            gk_bruto = sum(v[0] for d, v in gk_by_day.items() if w_start <= d <= w_end)
            gk_netto = sum(v[1] for d, v in gk_by_day.items() if w_start <= d <= w_end)
            w_paid = sum(
                int(pr["nom"] or 0)
                for pr in month_payment_rows
                if (
                    (pr["uh_tgl"] and w_start <= pr["uh_tgl"] <= w_end)
                    or (pr["gmh_tgl"] and w_start <= pr["gmh_tgl"] <= w_end)
                    or (pr["gh_tgl"] and w_start <= pr["gh_tgl"] <= w_end)
                )
            )

            w_total_bruto = u_bruto + gm_bruto + gk_bruto
            w_total_netto = u_netto + gm_netto + gk_netto
            w_sisa = max(0, w_total_netto - w_paid)

            month_upah_sen += u_netto
            month_gm_sen += gm_netto
            month_gk_sen += gk_netto
            month_paid_sen += w_paid

            weekly_matrix.append({
                "minggu_ke": w_num,
                "label": w_label,
                "start_date": w_start,
                "end_date": w_end,
                "upah_netto": to_rupiah(u_netto),
                "gaji_mingguan_netto": to_rupiah(gm_netto),
                "gaji_kantor_netto": to_rupiah(gk_netto),
                "total_beban": to_rupiah(w_total_netto),
                "total_dibayar": to_rupiah(w_paid),
                "sisa_kewajiban": to_rupiah(w_sisa),
                "status_lunas": w_total_netto > 0 and w_sisa == 0,
                "is_active": w_total_netto > 0
            })

        month_total_beban_sen = month_upah_sen + month_gm_sen + month_gk_sen
        month_sisa_sen = max(0, month_total_beban_sen - month_paid_sen)
        persen_lunas = round((month_paid_sen / month_total_beban_sen * 100), 1) if month_total_beban_sen > 0 else 100.0

        # Rasio lapangan vs kantor
        rasio_lapangan_persen = round(((month_upah_sen + month_gm_sen) / month_total_beban_sen * 100), 1) if month_total_beban_sen > 0 else 0.0

        summary = {
            "total_upah_tukang": to_rupiah(month_upah_sen),
            "total_gaji_mingguan": to_rupiah(month_gm_sen),
            "total_gaji_kantor": to_rupiah(month_gk_sen),
            "total_beban": to_rupiah(month_total_beban_sen),
            "total_dibayar": to_rupiah(month_paid_sen),
            "total_sisa": to_rupiah(month_sisa_sen),
            "persen_lunas": persen_lunas,
            "rasio_lapangan_persen": rasio_lapangan_persen
        }

        # ── 2. Rincian Upah Per Proyek (Cost Center) ───────────────────────────
        cc_rows = c.execute("""
            SELECT 
                COALESCE(uh.cost_center, 'Tanpa Proyek') AS cost_center_kode,
                COALESCE(cc.nama, uh.cost_center, 'Tanpa Proyek') AS cost_center_nama,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain
                            - ul.pot_kasbon - ul.pot_lain - ul.pot_bpjs_kes - ul.pot_bpjs_tk - ul.pot_pph21
                            + ul.pph21_refund_sen), 0) AS total_upah_sen,
                COUNT(DISTINCT uh.kode) AS doc_count
            FROM upah_header uh
            JOIN upah_lines ul ON ul.header_kode = uh.kode
            LEFT JOIN cost_centers cc ON cc.kode = uh.cost_center
            WHERE uh.tanggal BETWEEN ? AND ?
              AND UPPER(uh.status) = 'POSTED'
              AND uh.branch_id = ?
            GROUP BY uh.cost_center
            ORDER BY total_upah_sen DESC
        """, (start_filter, end_filter, branch_id)).fetchall()

        project_breakdown = []
        for r in cc_rows:
            nom_sen = int(r["total_upah_sen"] or 0)
            pct = round((nom_sen / month_upah_sen * 100), 1) if month_upah_sen > 0 else 0.0
            project_breakdown.append({
                "cost_center_kode": r["cost_center_kode"],
                "cost_center_nama": r["cost_center_nama"],
                "total_upah": to_rupiah(nom_sen),
                "doc_count": int(r["doc_count"] or 0),
                "persentase": pct
            })

        # ── 3. Tren Historis 6 Bulan Terakhir (3 grouped range queries) ──────
        trend_months = []
        for i in range(5, -1, -1):
            t_month = month - i
            t_year = year
            while t_month <= 0:
                t_month += 12
                t_year -= 1
            trend_months.append((t_year, t_month, f"{t_year:04d}-{t_month:02d}"))

        trend_start = f"{trend_months[0][2]}-01"
        end_days = calendar.monthrange(trend_months[-1][0], trend_months[-1][1])[1]
        trend_end = f"{trend_months[-1][2]}-{end_days:02d}"

        upah_m_map = {
            r["m"]: int(r["s"] or 0)
            for r in c.execute("""
                SELECT substr(uh.tanggal, 1, 7) AS m,
                       COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain
                                   - ul.pot_kasbon - ul.pot_lain - ul.pot_bpjs_kes - ul.pot_bpjs_tk - ul.pot_pph21
                                   + ul.pph21_refund_sen), 0) AS s
                FROM upah_header uh JOIN upah_lines ul ON ul.header_kode = uh.kode
                WHERE uh.tanggal BETWEEN ? AND ? AND UPPER(uh.status) = 'POSTED' AND uh.branch_id = ?
                GROUP BY substr(uh.tanggal, 1, 7)
            """, (trend_start, trend_end, branch_id)).fetchall()
        }
        gm_m_map = {
            r["m"]: int(r["s"] or 0)
            for r in c.execute("""
                SELECT substr(gmh.tanggal, 1, 7) AS m,
                       COALESCE(SUM(gml.total_insentif + gml.bbm_parkir + gml.total_lembur - gml.pot_kasbon - gml.pot_lain), 0) AS s
                FROM gaji_mingguan_header gmh JOIN gaji_mingguan_lines gml ON gml.header_kode = gmh.kode
                WHERE gmh.tanggal BETWEEN ? AND ? AND UPPER(gmh.status) = 'POSTED' AND gmh.branch_id = ?
                GROUP BY substr(gmh.tanggal, 1, 7)
            """, (trend_start, trend_end, branch_id)).fetchall()
        }
        gk_m_map = {
            r["m"]: int(r["s"] or 0)
            for r in c.execute("""
                SELECT substr(gh.tanggal, 1, 7) AS m,
                       COALESCE(SUM(gl.gaji_pokok + gl.tunj_jabatan + gl.tunj_makan + gl.tunj_transport + gl.lembur + gl.tunj_lain
                                   - gl.pot_bpjs_kes - gl.pot_bpjs_tk - gl.pot_pph21 - gl.pot_kasbon - gl.pot_lain
                                   + gl.pph21_refund_sen), 0) AS s
                FROM gaji_header gh JOIN gaji_lines gl ON gl.header_kode = gh.kode
                WHERE gh.tanggal BETWEEN ? AND ? AND UPPER(gh.status) = 'POSTED' AND gh.branch_id = ?
                GROUP BY substr(gh.tanggal, 1, 7)
            """, (trend_start, trend_end, branch_id)).fetchall()
        }

        monthly_trend = []
        for t_year, t_month, m_prefix in trend_months:
            u_m_sen = upah_m_map.get(m_prefix, 0)
            gm_m_sen = gm_m_map.get(m_prefix, 0)
            gk_m_sen = gk_m_map.get(m_prefix, 0)
            tot_m_sen = u_m_sen + gm_m_sen + gk_m_sen

            monthly_trend.append({
                "period": m_prefix,
                "label": f"{BULAN_INDONESIA[t_month][:3]} {t_year}",
                "upah": to_rupiah(u_m_sen),
                "gaji_mingguan": to_rupiah(gm_m_sen),
                "gaji_kantor": to_rupiah(gk_m_sen),
                "total": to_rupiah(tot_m_sen)
            })

        return {
            "period": {
                "year": year,
                "month": month,
                "month_label": month_label,
                "from_date": start_filter,
                "to_date": end_filter
            },
            "summary": summary,
            "weekly_matrix": weekly_matrix,
            "project_breakdown": project_breakdown,
            "monthly_trend": monthly_trend
        }
