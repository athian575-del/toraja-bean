# [FROZEN TARGET: NONE - NEW SERVICE FILE]
# payroll/services/project_labor_matrix_service.py
# ─────────────────────────────────────────────────────────────────────────────
# SERVICE: ProjectLaborMatrixService (PAY-16)
# Executive Project Labor Cost Matrix & Multi-Project Benchmark Instrument
# Compliant with PSAK Cost Accounting, Single Foundation, and True ERP UX.
# ─────────────────────────────────────────────────────────────────────────────

import calendar
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from fastapi import HTTPException

from core.money import from_sen
from core.settings import get_current_branch_id
from core.time_helper import get_current_date_str
from core.utils import iter_chunks

BULAN_INDONESIA = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]


def to_rupiah(sen: int) -> Decimal:
    return from_sen(sen or 0)


class ProjectLaborMatrixService:
    @staticmethod
    def get_matrix(
        c,
        year: Optional[int] = None,
        as_of_month: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Menghasilkan data komparatif eksekutif untuk Matriks Biaya Tenaga Kerja Proyek (PAY-16).
        Mencakup:
        1. Radar Eksekutif (Beban Riil Gross Incurred, Kas Keluar Netto, Pemulihan Kasbon, Rasio Tunjangan)
        2. Matriks Tren Proyek x Bulan (Jan s.d. Des + Total Tahunan + Total Lifetime)
        3. Benchmark Efisiensi Antar Proyek (Cost per Man-Day, Rasio Kebocoran, Saldo Kasbon)
        4. Drilldown Batch Upah Mingguan & Voucher Pembayaran Kas/Bank
        """
        branch_id = get_current_branch_id(c)
        today = get_current_date_str()
        today_dt = datetime.strptime(today[:10], "%Y-%m-%d").date()

        # ── 1. Resolusi Tahun & Bulan Evaluasi ────────────────────────────────
        year_rows = c.execute("""
            SELECT DISTINCT CAST(SUBSTR(uh.tanggal, 1, 4) AS INTEGER) AS thn
            FROM upah_header uh
            WHERE uh.branch_id = ?
              AND UPPER(uh.status) = 'POSTED'
              AND LENGTH(uh.tanggal) >= 4
            ORDER BY thn DESC
        """, (branch_id,)).fetchall()

        available_years = [int(r["thn"]) for r in year_rows if r["thn"]]
        if not available_years:
            available_years = [today_dt.year]

        if not year or year not in available_years:
            year = available_years[0] if available_years else today_dt.year

        if not as_of_month or as_of_month < 1 or as_of_month > 12:
            as_of_month = today_dt.month if year == today_dt.year else 12

        # ── 2. Akumulasi Lifetime per Proyek (All-Time) ────────────────────────
        q_lifetime = """
            SELECT 
                uh.cost_center AS cc_kode,
                COALESCE(cc.nama, uh.cost_center, 'Tanpa Proyek') AS cc_nama,
                MIN(uh.tanggal) AS first_active_date,
                MAX(uh.tanggal) AS last_active_date,
                COUNT(DISTINCT uh.kode) AS lifetime_doc_count,
                COUNT(DISTINCT ul.member_id) AS lifetime_worker_count,
                COALESCE(SUM(ul.hari_kerja_aktual), 0) AS lifetime_man_days,
                COALESCE(SUM(ul.lembur_jam), 0) AS lifetime_lembur_jam,
                COALESCE(SUM(ul.upah_pokok), 0) AS lifetime_pokok_sen,
                COALESCE(SUM(ul.lembur), 0) AS lifetime_lembur_sen,
                COALESCE(SUM(ul.uang_makan), 0) AS lifetime_makan_sen,
                COALESCE(SUM(ul.uang_transport), 0) AS lifetime_transport_sen,
                COALESCE(SUM(ul.uang_lain), 0) AS lifetime_lain_sen,
                COALESCE(SUM(ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS lifetime_tunjangan_sen,
                COALESCE(SUM(ul.pot_kasbon), 0) AS lifetime_pot_kasbon_sen,
                COALESCE(SUM(ul.pot_lain + ul.pot_bpjs_kes + ul.pot_bpjs_tk + ul.pot_pph21 - ul.pph21_refund_sen), 0) AS lifetime_pot_lain_sen,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS lifetime_gross_sen,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain
                            - ul.pot_kasbon - ul.pot_lain - ul.pot_bpjs_kes - ul.pot_bpjs_tk - ul.pot_pph21 + ul.pph21_refund_sen), 0) AS lifetime_net_sen
            FROM upah_lines ul
            JOIN upah_header uh ON uh.kode = ul.header_kode
            LEFT JOIN cost_centers cc ON cc.kode = uh.cost_center
            WHERE uh.branch_id = ?
              AND UPPER(uh.status) = 'POSTED'
            GROUP BY uh.cost_center
            ORDER BY cc.nama
        """
        lifetime_rows = c.execute(q_lifetime, (branch_id,)).fetchall()
        lifetime_map = {r["cc_kode"]: dict(r) for r in lifetime_rows}

        # ── 3. Data Bulanan untuk Tahun Terpilih (Projects x Months) ───────────
        year_str = f"{year:04d}"
        q_monthly = """
            SELECT 
                uh.cost_center AS cc_kode,
                CAST(SUBSTR(uh.tanggal, 6, 2) AS INTEGER) AS bln,
                COUNT(DISTINCT uh.kode) AS doc_count,
                COUNT(DISTINCT ul.member_id) AS worker_count,
                COALESCE(SUM(ul.hari_kerja_aktual), 0) AS man_days,
                COALESCE(SUM(ul.lembur_jam), 0) AS lembur_jam,
                COALESCE(SUM(ul.upah_pokok), 0) AS pokok_sen,
                COALESCE(SUM(ul.lembur), 0) AS lembur_sen,
                COALESCE(SUM(ul.uang_makan), 0) AS makan_sen,
                COALESCE(SUM(ul.uang_transport), 0) AS transport_sen,
                COALESCE(SUM(ul.uang_lain), 0) AS lain_sen,
                COALESCE(SUM(ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS tunjangan_sen,
                COALESCE(SUM(ul.pot_kasbon), 0) AS pot_kasbon_sen,
                COALESCE(SUM(ul.pot_lain + ul.pot_bpjs_kes + ul.pot_bpjs_tk + ul.pot_pph21 - ul.pph21_refund_sen), 0) AS pot_lain_sen,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS gross_sen,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain
                            - ul.pot_kasbon - ul.pot_lain - ul.pot_bpjs_kes - ul.pot_bpjs_tk - ul.pot_pph21 + ul.pph21_refund_sen), 0) AS net_sen
            FROM upah_lines ul
            JOIN upah_header uh ON uh.kode = ul.header_kode
            WHERE uh.branch_id = ?
              AND UPPER(uh.status) = 'POSTED'
              AND SUBSTR(uh.tanggal, 1, 4) = ?
            GROUP BY uh.cost_center, bln
            ORDER BY uh.cost_center, bln
        """
        monthly_rows = c.execute(q_monthly, (branch_id, year_str)).fetchall()

        # Map monthly records: matrix_data[cc_kode][month]
        monthly_by_proj = defaultdict(dict)
        for mr in monthly_rows:
            monthly_by_proj[mr["cc_kode"]][int(mr["bln"])] = dict(mr)

        # ── 4. Saldo Sisa Kasbon Menggantung per Cost Center (Anti-Cartesian) ──
        # Agregasi saldo sisa kasbon per worker_kode terlebih dahulu dalam CTE,
        # lalu petakan secara DISTINCT ke proyek agar tidak dikalikan jumlah slip upah.
        from core.settings import get_setting
        akun_kasbon_tk = (get_setting(c, "akun_kasbon_tk", "") or "").strip()
        if akun_kasbon_tk:
            q_kasbon = """
                WITH worker_kasbon AS (
                    SELECT
                        jl.worker_kode,
                        COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS sisa_sen
                    FROM journal_lines jl
                    JOIN journal_header jh ON jh.kode = jl.header_kode
                    WHERE jl.coa_kode = ?
                      AND jl.worker_kode IS NOT NULL
                      AND jl.worker_kode != ''
                      AND jl.branch_id = ?
                      AND jh.branch_id = ?
                      AND jh.is_void = 0
                      AND COALESCE(jh.void_at, '') = ''
                      AND COALESCE(jh.reversal_of_kode, '') = ''
                    GROUP BY jl.worker_kode
                    HAVING (COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0)) > 0
                ),
                worker_projects AS (
                    SELECT DISTINCT
                        uh.cost_center AS cc_kode,
                        COALESCE(NULLIF(ul.worker_kode, ''), lm.worker_kode) AS worker_kode
                    FROM upah_lines ul
                    JOIN upah_header uh ON uh.kode = ul.header_kode
                    LEFT JOIN labor_members lm ON lm.id = ul.member_id
                    WHERE uh.branch_id = ?
                      AND ul.branch_id = ?
                      AND UPPER(uh.status) = 'POSTED'
                      AND COALESCE(NULLIF(ul.worker_kode, ''), lm.worker_kode) IS NOT NULL
                      AND COALESCE(NULLIF(ul.worker_kode, ''), lm.worker_kode) != ''
                )
                SELECT
                    wp.cc_kode,
                    COALESCE(SUM(wk.sisa_sen), 0) AS total_kasbon_aktif_sen
                FROM worker_projects wp
                JOIN worker_kasbon wk ON wk.worker_kode = wp.worker_kode
                GROUP BY wp.cc_kode
            """
            kasbon_rows = c.execute(
                q_kasbon, (akun_kasbon_tk, branch_id, branch_id, branch_id, branch_id)
            ).fetchall()
        else:
            # Anti-kode-cacing (PSAK Control Account): saldo kasbon tukang wajib bersumber dari GL (akun_kasbon_tk).
            # Jika akun_kasbon_tk kosong padahal sudah ada dokumen kasbon tukang POSTED aktif, fail-closed HTTP 400.
            has_posted_worker_kasbon = c.execute(
                """
                SELECT 1
                FROM kasbon k
                WHERE k.branch_id = ?
                  AND k.worker_kode IS NOT NULL
                  AND k.worker_kode != ''
                  AND k.is_active = 1
                  AND UPPER(k.status) = 'POSTED'
                LIMIT 1
                """,
                (branch_id,),
            ).fetchone()
            if has_posted_worker_kasbon:
                raise HTTPException(
                    status_code=400,
                    detail="Akun Kasbon Tukang (akun_kasbon_tk) belum dikonfigurasi di Pengaturan → Akuntansi & Pajak.",
                )
            kasbon_rows = []
        kasbon_map = {kr["cc_kode"]: int(kr["total_kasbon_aktif_sen"] or 0) for kr in kasbon_rows}

        # ── 5. Susun Matriks Proyek x Bulan & Perhitungan Efisiensi ────────────
        matrix_projects = []
        column_totals_sen = {
            m: {"gross_sen": 0, "net_sen": 0, "kasbon_sen": 0}
            for m in range(1, 13)
        }
        column_totals = {
            m: {
                "month": m,
                "month_name": BULAN_INDONESIA[m],
                "gross_incurred": from_sen(0),
                "net_payout": from_sen(0),
                "kasbon_recovery": from_sen(0),
                "man_days": 0.0,
                "lembur_jam": 0.0,
                "doc_count": 0
            }
            for m in range(1, 13)
        }

        tot_year_gross_sen = 0
        tot_year_net_sen = 0
        tot_year_kasbon_sen = 0
        tot_year_pot_lain_sen = 0
        tot_year_pokok_sen = 0
        tot_year_lembur_sen = 0
        tot_year_tunjangan_sen = 0
        tot_year_mandays = 0.0
        tot_year_lembur_jam = 0.0
        tot_year_docs = 0

        for cc_kode, lt in lifetime_map.items():
            proj_months = {}
            p_year_gross_sen = 0
            p_year_net_sen = 0
            p_year_kasbon_sen = 0
            p_year_pot_lain_sen = 0
            p_year_pokok_sen = 0
            p_year_lembur_sen = 0
            p_year_tunjangan_sen = 0
            p_year_mandays = 0.0
            p_year_lembur_jam = 0.0
            p_year_docs = 0

            for m in range(1, 13):
                m_data = monthly_by_proj[cc_kode].get(m, {})
                m_gross = int(m_data.get("gross_sen") or 0)
                m_net = int(m_data.get("net_sen") or 0)
                m_kasbon = int(m_data.get("pot_kasbon_sen") or 0)
                m_pot_lain = int(m_data.get("pot_lain_sen") or 0)
                m_pokok = int(m_data.get("pokok_sen") or 0)
                m_lembur = int(m_data.get("lembur_sen") or 0)
                m_tunj = int(m_data.get("tunjangan_sen") or 0)
                m_md = float(m_data.get("man_days") or 0.0)
                m_lj = float(m_data.get("lembur_jam") or 0.0)
                m_dc = int(m_data.get("doc_count") or 0)

                # Update per-project year sum
                p_year_gross_sen += m_gross
                p_year_net_sen += m_net
                p_year_kasbon_sen += m_kasbon
                p_year_pot_lain_sen += m_pot_lain
                p_year_pokok_sen += m_pokok
                p_year_lembur_sen += m_lembur
                p_year_tunjangan_sen += m_tunj
                p_year_mandays += m_md
                p_year_lembur_jam += m_lj
                p_year_docs += m_dc

                # Update monthly column totals (akumulasi dalam integer sen agar bebas float drift)
                col_sen = column_totals_sen[m]
                col_sen["gross_sen"] += m_gross
                col_sen["net_sen"] += m_net
                col_sen["kasbon_sen"] += m_kasbon
                col = column_totals[m]
                col["gross_incurred"] = to_rupiah(col_sen["gross_sen"])
                col["net_payout"] = to_rupiah(col_sen["net_sen"])
                col["kasbon_recovery"] = to_rupiah(col_sen["kasbon_sen"])
                col["man_days"] += m_md
                col["lembur_jam"] += m_lj
                col["doc_count"] += m_dc

                proj_months[str(m)] = {
                    "month": m,
                    "month_name": BULAN_INDONESIA[m],
                    "gross_incurred": to_rupiah(m_gross),
                    "net_payout": to_rupiah(m_net),
                    "kasbon_recovery": to_rupiah(m_kasbon),
                    "man_days": m_md,
                    "lembur_jam": m_lj,
                    "doc_count": m_dc,
                    "cost_per_manday": round(m_gross / 100 / m_md, 0) if m_md > 0 else 0.0
                }

            # Update overall year sum
            tot_year_gross_sen += p_year_gross_sen
            tot_year_net_sen += p_year_net_sen
            tot_year_kasbon_sen += p_year_kasbon_sen
            tot_year_pot_lain_sen += p_year_pot_lain_sen
            tot_year_pokok_sen += p_year_pokok_sen
            tot_year_lembur_sen += p_year_lembur_sen
            tot_year_tunjangan_sen += p_year_tunjangan_sen
            tot_year_mandays += p_year_mandays
            tot_year_lembur_jam += p_year_lembur_jam
            tot_year_docs += p_year_docs

            # Metrik Efisiensi Tahunan Proyek
            year_base = p_year_pokok_sen + p_year_lembur_sen
            year_leakage_pct = round((p_year_tunjangan_sen / year_base * 100), 1) if year_base > 0 else 0.0
            year_cost_per_manday = round(p_year_gross_sen / 100 / p_year_mandays, 0) if p_year_mandays > 0 else 0.0

            # Metrik Efisiensi Lifetime Proyek
            lt_gross_sen = int(lt["lifetime_gross_sen"] or 0)
            lt_net_sen = int(lt["lifetime_net_sen"] or 0)
            lt_kasbon_sen = int(lt["lifetime_pot_kasbon_sen"] or 0)
            lt_md = float(lt["lifetime_man_days"] or 0.0)
            lt_cost_per_manday = round(lt_gross_sen / 100 / lt_md, 0) if lt_md > 0 else 0.0

            matrix_projects.append({
                "cost_center_kode": cc_kode,
                "cost_center_nama": lt["cc_nama"],
                "first_active_date": lt["first_active_date"] or "",
                "last_active_date": lt["last_active_date"] or "",
                "months": proj_months,
                "year_summary": {
                    "year": year,
                    "gross_incurred": to_rupiah(p_year_gross_sen),
                    "net_payout": to_rupiah(p_year_net_sen),
                    "kasbon_recovery": to_rupiah(p_year_kasbon_sen),
                    "pot_lain": to_rupiah(p_year_pot_lain_sen),
                    "upah_pokok": to_rupiah(p_year_pokok_sen),
                    "lembur": to_rupiah(p_year_lembur_sen),
                    "tunjangan_lapangan": to_rupiah(p_year_tunjangan_sen),
                    "man_days": p_year_mandays,
                    "lembur_jam": p_year_lembur_jam,
                    "doc_count": p_year_docs,
                    "cost_per_manday": year_cost_per_manday,
                    "leakage_ratio_pct": year_leakage_pct,
                    "outstanding_kasbon": to_rupiah(kasbon_map.get(cc_kode, 0))
                },
                "lifetime_summary": {
                    "first_active_date": lt["first_active_date"] or "",
                    "last_active_date": lt["last_active_date"] or "",
                    "gross_incurred": to_rupiah(lt_gross_sen),
                    "net_payout": to_rupiah(lt_net_sen),
                    "kasbon_recovery": to_rupiah(lt_kasbon_sen),
                    "man_days": lt_md,
                    "doc_count": int(lt["lifetime_doc_count"] or 0),
                    "worker_count": int(lt["lifetime_worker_count"] or 0),
                    "cost_per_manday": lt_cost_per_manday
                }
            })

        # Urutkan proyek berdasarkan beban bruto tahun berjalan (terbesar di atas)
        matrix_projects.sort(key=lambda x: x["year_summary"]["gross_incurred"], reverse=True)

        # ── 6. Benchmark Efisiensi Antar Proyek (Pareto Ranking) ───────────────
        efficiency_benchmark = []
        tot_year_gross_dec = to_rupiah(tot_year_gross_sen)
        for p in matrix_projects:
            ys = p["year_summary"]
            share_pct = round((float(ys["gross_incurred"]) / float(tot_year_gross_dec) * 100), 1) if tot_year_gross_sen > 0 else 0.0

            efficiency_benchmark.append({
                "cost_center_kode": p["cost_center_kode"],
                "cost_center_nama": p["cost_center_nama"],
                "first_active_date": p["first_active_date"],
                "gross_incurred": ys["gross_incurred"],
                "net_payout": ys["net_payout"],
                "kasbon_recovery": ys["kasbon_recovery"],
                "man_days": ys["man_days"],
                "cost_per_manday": ys["cost_per_manday"],
                "leakage_ratio_pct": ys["leakage_ratio_pct"],
                "share_pct": share_pct,
                "outstanding_kasbon": ys["outstanding_kasbon"],
                "doc_count": ys["doc_count"]
            })

        # ── 7. Drilldown: Batch Upah Mingguan & Voucher Pembayaran Kas/Bank ────
        q_batches = """
            SELECT 
                uh.kode AS upah_kode,
                uh.tanggal,
                uh.tipe_upah,
                uh.cost_center AS cc_kode,
                uh.payment_status,
                lg.kode AS group_kode,
                lg.nama AS group_nama,
                COALESCE(w_mandor.nama, lg.nama) AS mandor_nama,
                COUNT(DISTINCT ul.member_id) AS worker_count,
                COALESCE(SUM(ul.hari_kerja_aktual), 0) AS man_days,
                COALESCE(SUM(ul.lembur_jam), 0) AS lembur_jam,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS gross_sen,
                COALESCE(SUM(ul.pot_kasbon), 0) AS pot_kasbon_sen,
                COALESCE(SUM(ul.pot_lain + ul.pot_bpjs_kes + ul.pot_bpjs_tk + ul.pot_pph21 - ul.pph21_refund_sen), 0) AS pot_lain_sen,
                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain
                            - ul.pot_kasbon - ul.pot_lain - ul.pot_bpjs_kes - ul.pot_bpjs_tk - ul.pot_pph21 + ul.pph21_refund_sen), 0) AS net_sen
            FROM upah_header uh
            JOIN labor_groups lg ON lg.id = uh.group_id
            LEFT JOIN workers w_mandor ON w_mandor.kode = lg.mandor_worker_kode
            JOIN upah_lines ul ON ul.header_kode = uh.kode
            WHERE uh.branch_id = ?
              AND UPPER(uh.status) = 'POSTED'
              AND SUBSTR(uh.tanggal, 1, 4) = ?
            GROUP BY uh.kode
            ORDER BY uh.tanggal DESC, uh.kode DESC
        """
        batch_rows = c.execute(q_batches, (branch_id, year_str)).fetchall()

        upah_kodes = [r["upah_kode"] for r in batch_rows]
        vouchers_by_upah = defaultdict(list)

        if upah_kodes:
            # Cari voucher kas keluar yang menargetkan upah_header_kode (chunked per 500 agar aman dari batas 999 SQLite)
            for chunk in iter_chunks(upah_kodes, 500):
                placeholders = ",".join("?" for _ in chunk)
                q_vouchers = f"""
                    SELECT 
                        ppl.upah_header_kode,
                        poh.kode AS voucher_kode,
                        poh.tanggal,
                        poh.payment_method_kode,
                        COALESCE(sd.nama, poh.payment_method_kode) AS sumber_dana_nama,
                        ppl.nominal AS nominal_sen,
                        poh.status AS payment_status
                    FROM payroll_payment_lines ppl
                    JOIN payment_out_header poh ON poh.kode = ppl.header_kode
                    LEFT JOIN sumber_dana sd ON sd.kode = poh.sumber_dana_kode
                    WHERE ppl.upah_header_kode IN ({placeholders})
                      AND ppl.branch_id = ?
                      AND poh.branch_id = ?
                    ORDER BY poh.tanggal DESC, poh.kode DESC
                """
                params_vouchers = list(chunk) + [branch_id, branch_id]
                v_rows = c.execute(q_vouchers, tuple(params_vouchers)).fetchall()

                for vr in v_rows:
                    vouchers_by_upah[vr["upah_header_kode"]].append({
                        "voucher_kode": vr["voucher_kode"],
                        "tanggal": vr["tanggal"],
                        "payment_method_kode": vr["payment_method_kode"],
                        "sumber_dana_nama": vr["sumber_dana_nama"],
                        "nominal": to_rupiah(int(vr["nominal_sen"] or 0)),
                        "status": vr["payment_status"]
                    })

        project_batches = defaultdict(list)
        for b in batch_rows:
            u_kode = b["upah_kode"]
            cc = b["cc_kode"]
            project_batches[cc].append({
                "upah_kode": u_kode,
                "tanggal": b["tanggal"],
                "tipe_upah": b["tipe_upah"],
                "group_kode": b["group_kode"],
                "group_nama": b["group_nama"],
                "mandor_nama": b["mandor_nama"],
                "worker_count": int(b["worker_count"] or 0),
                "man_days": float(b["man_days"] or 0.0),
                "lembur_jam": float(b["lembur_jam"] or 0.0),
                "gross_incurred": to_rupiah(int(b["gross_sen"] or 0)),
                "kasbon_recovery": to_rupiah(int(b["pot_kasbon_sen"] or 0)),
                "pot_lain": to_rupiah(int(b["pot_lain_sen"] or 0)),
                "net_payout": to_rupiah(int(b["net_sen"] or 0)),
                "payment_status": b["payment_status"],
                "vouchers": vouchers_by_upah.get(u_kode, [])
            })

        # ── 8. Ringkasan Eksekutif Terpusat (Radar Health KPI) ────────────────
        tot_base_year = tot_year_pokok_sen + tot_year_lembur_sen
        overall_leakage_pct = round((tot_year_tunjangan_sen / tot_base_year * 100), 1) if tot_base_year > 0 else 0.0
        overall_cost_per_manday = round(tot_year_gross_sen / 100 / tot_year_mandays, 0) if tot_year_mandays > 0 else 0.0

        executive_kpis = {
            "year": year,
            "total_gross_incurred": to_rupiah(tot_year_gross_sen),
            "total_net_payout": to_rupiah(tot_year_net_sen),
            "total_kasbon_recovery": to_rupiah(tot_year_kasbon_sen),
            "total_other_deductions": to_rupiah(tot_year_pot_lain_sen),
            "total_man_days": tot_year_mandays,
            "total_lembur_jam": tot_year_lembur_jam,
            "avg_cost_per_manday": overall_cost_per_manday,
            "leakage_ratio_pct": overall_leakage_pct,
            "active_projects_count": len([p for p in matrix_projects if p["year_summary"]["gross_incurred"] > 0]),
            "total_projects_count": len(matrix_projects),
            "total_docs_count": tot_year_docs
        }

        # Format column totals for array output
        monthly_columns = [column_totals[m] for m in range(1, 13)]

        return {
            "year": year,
            "available_years": available_years,
            "as_of_month": as_of_month,
            "executive_kpis": executive_kpis,
            "matrix_projects": matrix_projects,
            "monthly_columns": monthly_columns,
            "efficiency_benchmark": efficiency_benchmark,
            "project_batches": dict(project_batches)
        }
