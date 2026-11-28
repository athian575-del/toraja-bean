import calendar
from datetime import datetime
from decimal import Decimal
from typing import Dict, Any, List, Optional

from core.money import from_sen
from core.settings import get_current_branch_id
from core.time_helper import get_current_date_str

BULAN_INDONESIA = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]


def to_rupiah(sen: int) -> Decimal:
    return from_sen(sen or 0)


class ProjectLaborReportService:
    @staticmethod
    def get_analysis(
        c,
        cost_center_kode: Optional[str] = None,
        year: Optional[int] = None,
        month: Optional[int] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, Any]:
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

        start_filter = from_date if from_date else month_start
        end_filter = to_date if to_date else month_end
        month_label = f"{BULAN_INDONESIA[month]} {year}"

        # ── 1. Daftar Proyek Aktif untuk Filter ────────────────────────────────
        cc_rows = c.execute("""
            SELECT DISTINCT uh.cost_center AS kode, COALESCE(cc.nama, uh.cost_center) AS nama
            FROM upah_header uh
            LEFT JOIN cost_centers cc ON cc.kode = uh.cost_center
            WHERE uh.branch_id = ?
            ORDER BY cc.nama
        """, (branch_id,)).fetchall()
        available_projects = [{"kode": r["kode"], "nama": r["nama"]} for r in cc_rows]

        # ── 2. Akumulasi Ringkasan Per Proyek ──────────────────────────────────
        q_proj = """
            SELECT 
                uh.cost_center AS cc_kode,
                COALESCE(cc.nama, uh.cost_center, 'Tanpa Proyek') AS cc_nama,
                COUNT(DISTINCT uh.kode) AS jml_dok,
                COUNT(DISTINCT ul.member_id) AS jml_tukang,
                COALESCE(SUM(ul.hari_kerja_aktual), 0) AS man_days,
                COALESCE(SUM(ul.lembur_jam), 0) AS lembur_jam,
                COALESCE(SUM(ul.upah_pokok), 0) AS pokok_sen,
                COALESCE(SUM(ul.lembur), 0) AS lembur_sen,
                COALESCE(SUM(ul.uang_makan), 0) AS makan_sen,
                COALESCE(SUM(ul.uang_transport), 0) AS transport_sen,
                COALESCE(SUM(ul.uang_lain), 0) AS lain_sen,
                COALESCE(SUM(ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS tunjangan_sen,
                COALESCE(SUM(ul.pot_kasbon), 0) AS pot_kasbon_sen,
                COALESCE(SUM(ul.pot_lain), 0) AS pot_lain_sen,
                COALESCE(SUM(ul.pot_bpjs_kes + ul.pot_bpjs_tk + ul.pot_pph21 - ul.pph21_refund_sen), 0) AS pot_statutori_sen,
                COALESCE(SUM(ul.pot_kasbon + ul.pot_lain + ul.pot_bpjs_kes + ul.pot_bpjs_tk + ul.pot_pph21 - ul.pph21_refund_sen), 0) AS pot_total_sen,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain 
                            - ul.pot_kasbon - ul.pot_lain - ul.pot_bpjs_kes - ul.pot_bpjs_tk - ul.pot_pph21 + ul.pph21_refund_sen), 0) AS netto_sen
            FROM upah_lines ul
            JOIN upah_header uh ON uh.kode = ul.header_kode
            LEFT JOIN cost_centers cc ON cc.kode = uh.cost_center
            WHERE uh.tanggal BETWEEN ? AND ?
              AND UPPER(uh.status) = 'POSTED'
              AND uh.branch_id = ?
        """
        params_proj = [start_filter, end_filter, branch_id]
        if cost_center_kode:
            q_proj += " AND uh.cost_center = ?"
            params_proj.append(cost_center_kode)

        q_proj += " GROUP BY uh.cost_center ORDER BY netto_sen DESC"
        p_rows = c.execute(q_proj, tuple(params_proj)).fetchall()

        projects_summary = []
        tot_pokok = 0
        tot_lembur = 0
        tot_makan = 0
        tot_transport = 0
        tot_lain = 0
        tot_tunjangan = 0
        tot_pot = 0
        tot_netto = 0
        tot_mandays = 0.0
        tot_lembur_jam = 0.0
        all_workers_set = set()

        for r in p_rows:
            p_sen = int(r["pokok_sen"] or 0)
            l_sen = int(r["lembur_sen"] or 0)
            t_sen = int(r["tunjangan_sen"] or 0)
            n_sen = int(r["netto_sen"] or 0)
            md = float(r["man_days"] or 0.0)
            lj = float(r["lembur_jam"] or 0.0)

            tot_pokok += p_sen
            tot_lembur += l_sen
            tot_makan += int(r["makan_sen"] or 0)
            tot_transport += int(r["transport_sen"] or 0)
            tot_lain += int(r["lain_sen"] or 0)
            tot_tunjangan += t_sen
            tot_pot += int(r["pot_total_sen"] or 0)
            tot_netto += n_sen
            tot_mandays += md
            tot_lembur_jam += lj

            # Rasio kebocoran tunjangan vs (pokok + lembur)
            base_labor = p_sen + l_sen
            leakage_pct = round((t_sen / base_labor * 100), 1) if base_labor > 0 else 0.0
            cost_per_manday = round(n_sen / 100 / md, 0) if md > 0 else 0.0

            # Proporsi komponen terhadap bruto
            bruto_sen = p_sen + l_sen + t_sen
            pct_pokok = round((p_sen / bruto_sen * 100), 1) if bruto_sen > 0 else 0.0
            pct_lembur = round((l_sen / bruto_sen * 100), 1) if bruto_sen > 0 else 0.0
            pct_tunj = round((t_sen / bruto_sen * 100), 1) if bruto_sen > 0 else 0.0

            projects_summary.append({
                "cost_center_kode": r["cc_kode"],
                "cost_center_nama": r["cc_nama"],
                "doc_count": int(r["jml_dok"] or 0),
                "worker_count": int(r["jml_tukang"] or 0),
                "man_days": md,
                "lembur_jam": lj,
                "upah_pokok": to_rupiah(p_sen),
                "lembur": to_rupiah(l_sen),
                "uang_makan": to_rupiah(int(r["makan_sen"] or 0)),
                "uang_transport": to_rupiah(int(r["transport_sen"] or 0)),
                "uang_lain": to_rupiah(int(r["lain_sen"] or 0)),
                "tunjangan_lapangan": to_rupiah(t_sen),
                "potongan": to_rupiah(int(r["pot_total_sen"] or 0)),
                "total_netto": to_rupiah(n_sen),
                "cost_per_manday": cost_per_manday,
                "leakage_ratio_pct": leakage_pct,
                "pct_pokok": pct_pokok,
                "pct_lembur": pct_lembur,
                "pct_tunjangan": pct_tunj
            })

        # ── 3. Agregat Overall KPI ─────────────────────────────────────────────
        tot_base = tot_pokok + tot_lembur
        overall_leakage_pct = round((tot_tunjangan / tot_base * 100), 1) if tot_base > 0 else 0.0
        overall_cost_per_manday = round(tot_netto / 100 / tot_mandays, 0) if tot_mandays > 0 else 0.0

        tot_bruto = tot_pokok + tot_lembur + tot_tunjangan
        overall_pct_pokok = round((tot_pokok / tot_bruto * 100), 1) if tot_bruto > 0 else 0.0
        overall_pct_lembur = round((tot_lembur / tot_bruto * 100), 1) if tot_bruto > 0 else 0.0
        overall_pct_tunjangan = round((tot_tunjangan / tot_bruto * 100), 1) if tot_bruto > 0 else 0.0

        overall_kpi = {
            "total_netto": to_rupiah(tot_netto),
            "total_upah_pokok": to_rupiah(tot_pokok),
            "total_lembur": to_rupiah(tot_lembur),
            "total_uang_makan": to_rupiah(tot_makan),
            "total_uang_transport": to_rupiah(tot_transport),
            "total_uang_lain": to_rupiah(tot_lain),
            "total_tunjangan_lapangan": to_rupiah(tot_tunjangan),
            "total_potongan": to_rupiah(tot_pot),
            "total_man_days": tot_mandays,
            "total_lembur_jam": tot_lembur_jam,
            "cost_per_manday": overall_cost_per_manday,
            "leakage_ratio_pct": overall_leakage_pct,
            "pct_pokok": overall_pct_pokok,
            "pct_lembur": overall_pct_lembur,
            "pct_tunjangan": overall_pct_tunjangan
        }

        # ── 4. Rincian Pergerakan Individu Tukang Per Proyek ────────────────────
        q_workers = """
            SELECT 
                uh.cost_center AS cc_kode,
                COALESCE(cc.nama, uh.cost_center, 'Tanpa Proyek') AS cc_nama,
                lm.id AS member_id,
                COALESCE(lm.worker_kode, '') AS worker_kode,
                lm.nama AS tukang_nama,
                lm.jabatan,
                COALESCE(lg.nama, 'Tanpa Grup') AS group_nama,
                COUNT(DISTINCT uh.kode) AS jml_dok,
                COALESCE(SUM(ul.hari_kerja_aktual), 0) AS man_days,
                COALESCE(SUM(ul.lembur_jam), 0) AS lembur_jam,
                COALESCE(SUM(ul.upah_pokok), 0) AS pokok_sen,
                COALESCE(SUM(ul.lembur), 0) AS lembur_sen,
                COALESCE(SUM(ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS tunjangan_sen,
                COALESCE(SUM(ul.pot_kasbon), 0) AS pot_kasbon_sen,
                COALESCE(SUM(ul.pot_lain), 0) AS pot_lain_sen,
                COALESCE(SUM(ul.pot_kasbon + ul.pot_lain + ul.pot_bpjs_kes + ul.pot_bpjs_tk + ul.pot_pph21 - ul.pph21_refund_sen), 0) AS pot_total_sen,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain 
                            - ul.pot_kasbon - ul.pot_lain - ul.pot_bpjs_kes - ul.pot_bpjs_tk - ul.pot_pph21 + ul.pph21_refund_sen), 0) AS netto_sen
            FROM upah_lines ul
            JOIN upah_header uh ON uh.kode = ul.header_kode
            JOIN labor_members lm ON lm.id = ul.member_id
            LEFT JOIN labor_groups lg ON lg.id = uh.group_id
            LEFT JOIN cost_centers cc ON cc.kode = uh.cost_center
            WHERE uh.tanggal BETWEEN ? AND ?
              AND UPPER(uh.status) = 'POSTED'
              AND uh.branch_id = ?
        """
        params_workers = [start_filter, end_filter, branch_id]
        if cost_center_kode:
            q_workers += " AND uh.cost_center = ?"
            params_workers.append(cost_center_kode)

        q_workers += " GROUP BY uh.cost_center, lm.id ORDER BY netto_sen DESC"
        w_rows = c.execute(q_workers, tuple(params_workers)).fetchall()

        workers_movement = []
        for r in w_rows:
            md = float(r["man_days"] or 0.0)
            n_sen = int(r["netto_sen"] or 0)
            rate_per_day = round(n_sen / 100 / md, 0) if md > 0 else 0.0

            workers_movement.append({
                "cost_center_kode": r["cc_kode"],
                "cost_center_nama": r["cc_nama"],
                "member_id": int(r["member_id"]),
                "worker_kode": r["worker_kode"],
                "tukang_nama": r["tukang_nama"],
                "jabatan": r["jabatan"],
                "group_nama": r["group_nama"],
                "doc_count": int(r["jml_dok"] or 0),
                "man_days": md,
                "lembur_jam": float(r["lembur_jam"] or 0.0),
                "upah_pokok": to_rupiah(int(r["pokok_sen"] or 0)),
                "lembur": to_rupiah(int(r["lembur_sen"] or 0)),
                "tunjangan_lapangan": to_rupiah(int(r["tunjangan_sen"] or 0)),
                "pot_kasbon": to_rupiah(int(r["pot_kasbon_sen"] or 0)),
                "pot_lain": to_rupiah(int(r["pot_lain_sen"] or 0)),
                "potongan_total": to_rupiah(int(r["pot_total_sen"] or 0)),
                "total_netto": to_rupiah(n_sen),
                "rate_per_day": rate_per_day
            })

        return {
            "period": {
                "year": year,
                "month": month,
                "month_label": month_label,
                "from_date": start_filter,
                "to_date": end_filter
            },
            "filter_cost_center": cost_center_kode,
            "available_projects": available_projects,
            "overall_kpi": overall_kpi,
            "projects_summary": projects_summary,
            "workers_movement": workers_movement
        }
