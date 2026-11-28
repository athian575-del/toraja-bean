# [OVERRIDE FROZEN FILE — WAVE 5B: F-05B-06/07 & F-03B-10]
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# routes/project_profitability_api.py
# ══════════════════════════════════════════════════════════════════════════════
# FASE 4: LAPORAN LABA RUGI KOMPARATIF PROYEK (PROJECT PROFITABILITY VIEW)
# REP-02 Project Cost Center Performance & PDF Official Document Generator
# ══════════════════════════════════════════════════════════════════════════════

from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, HTTPException, Response

from core.db_adapter import db, row, rows
from core.money import from_sen, to_sen
from core.pdf_generator import render_business_document
from core.settings import get_setting, get_current_branch_id, is_pkp_effective_for_date
from core.tax_policy import classify_commercial_tax_nature
from core.time_helper import get_current_time_str, get_current_date_str
from core.utils import iter_chunks
from gl_engine.policy import build_report_filter

router = APIRouter(prefix="/api/reports", tags=["Project Profitability"])


def _get_branch_info(c, branch_id: int) -> dict:
    branch = c.execute(
        "SELECT nama, alamat, kota, telp, hp FROM branches WHERE branch_id=? AND is_active=1",
        (branch_id,),
    ).fetchone()
    if not branch:
        return {
            "name": "Kantor Pusat",
            "address": "",
            "contact": "",
        }
    return {
        "name": branch["nama"] or "Kantor Pusat",
        "address": "\n".join(value for value in (branch["alamat"], branch["kota"]) if value),
        "contact": " / ".join(value for value in (branch["telp"], branch["hp"]) if value),
    }


def _calculate_profitability_data(c, cost_center: str):
    branch_id = get_current_branch_id(c)
    cc = c.execute(
        """
        SELECT cc.*, cust.nama AS customer_nama
        FROM cost_centers cc
        LEFT JOIN customers cust ON cc.customer_kode = cust.kode
        WHERE cc.kode = ?
          AND cc.branch_id = ?
        """,
        (cost_center, branch_id)
    ).fetchone()

    if not cc:
        raise HTTPException(404, f"Proyek '{cost_center}' tidak ditemukan")

    jf = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date="0001-01-01",
        end_date="9999-12-31",
        alias="jh",
    )
    gl_rows = rows(c.execute(
        f"""
        SELECT 
            jl.coa_kode,
            c.nama AS coa_nama,
            COALESCE(c.anchor_1, cat.anchor_1, '') AS anchor_1,
            COALESCE(c.anchor_2, cat.anchor_2, '') AS anchor_2,
            COALESCE(cat.normal_balance, 'D') AS normal_balance,
            COALESCE(cat.kode, '') AS category_kode,
            COALESCE(cat.nama, '') AS category_nama,
            COALESCE(cat.report_type, '') AS report_type,
            COALESCE(SUM(jl.debit), 0) AS debit_sen,
            COALESCE(SUM(jl.kredit), 0) AS kredit_sen
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        JOIN coa c ON c.kode = jl.coa_kode
        LEFT JOIN coa_categories cat ON cat.id = c.category_id
        WHERE jl.cost_center = ?
          AND {jf.sql}
          AND jl.branch_id = ?
          AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
          AND cat.report_type = 'PL'
        GROUP BY jl.coa_kode, c.nama, COALESCE(c.anchor_1, cat.anchor_1, ''), COALESCE(c.anchor_2, cat.anchor_2, ''), cat.normal_balance, cat.kode, cat.nama, cat.report_type
        ORDER BY jl.coa_kode ASC
        """,
        tuple([cost_center] + list(jf.params) + [branch_id])
    ).fetchall())


    pendapatan_lines = []
    hpp_lines = []
    upah_lines = []
    operasional_lines = []
    lainnya_lines = []

    total_pendapatan_sen = 0
    total_hpp_sen = 0
    total_upah_sen = 0
    total_operasional_sen = 0
    total_lainnya_sen = 0

    upah_tk_langsung = get_setting(c, "akun_tk_langsung", "")
    upah_tk_borongan = get_setting(c, "akun_tk_borongan", "")
    upah_accounts = {u for u in [upah_tk_langsung, upah_tk_borongan] if u}

    for r in gl_rows:
        coa_k = r["coa_kode"]
        d = int(r["debit_sen"])
        k = int(r["kredit_sen"])
        a1 = (r.get("anchor_1") or "").upper()
        a2 = (r.get("anchor_2") or "").upper()
        report_type = (r.get("report_type") or "").upper()
        normal_balance = (r.get("normal_balance") or "D").upper()

        if (
            a1 in ("ROLE_REVENUE", "ROLE_REVENUE_MAIN", "ROLE_REVENUE_OTHER")
            or (report_type == "PL" and normal_balance == "K")
        ):
            saldo = k - d
            total_pendapatan_sen += saldo
            pendapatan_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
        elif coa_k in upah_accounts or a2 in ("PILAR_UPAH", "UPAH"):
            saldo = d - k
            total_upah_sen += saldo
            upah_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
        elif a1 == "ROLE_COGS" or a2 in ("PILAR_BAHAN", "BAHAN", "PILAR_SUBKON", "SUBKON"):
            saldo = d - k
            total_hpp_sen += saldo
            hpp_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
        elif (
            a1 in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER", "ROLE_EXPENSE_CONTRA")
            or a2 in ("PILAR_OPS", "OPS", "PILAR_GAJI_KANTOR")
            or (report_type == "PL" and normal_balance == "D")
        ):
            saldo = d - k
            total_operasional_sen += saldo
            operasional_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})
        else:
            saldo = d - k if normal_balance == "D" else k - d
            total_lainnya_sen += saldo
            lainnya_lines.append({**r, "saldo": from_sen(saldo), "saldo_sen": saldo})

    # Total Biaya Proyek
    total_biaya_sen = total_hpp_sen + total_upah_sen + total_operasional_sen
    laba_kotor_sen = total_pendapatan_sen - (total_hpp_sen + total_upah_sen)
    laba_bersih_sen = total_pendapatan_sen - total_biaya_sen

    kontrak_sen = int(cc.get("nilai_kontrak") or 0)
    margin_kotor_pct = round((laba_kotor_sen / total_pendapatan_sen * 100), 2) if total_pendapatan_sen > 0 else 0.0
    margin_bersih_pct = round((laba_bersih_sen / total_pendapatan_sen * 100), 2) if total_pendapatan_sen > 0 else 0.0
    realisasi_kontrak_pct = round((total_pendapatan_sen / kontrak_sen * 100), 2) if kontrak_sen > 0 else 0.0

    # 2. Ambil rincian dokumen transaksi terkait
    sales_invoices = rows(c.execute(
        """
        SELECT kode, tanggal, total, status, no_faktur_pajak, keterangan
        FROM sales_invoices
        WHERE cost_center = ?
          AND branch_id = ?
          AND UPPER(COALESCE(status, '')) NOT IN ('VOID', 'DRAFT', 'SUPERSEDED')
          AND is_active = 1
        ORDER BY tanggal DESC
        """,
        (cost_center, branch_id)
    ).fetchall())
    for si in sales_invoices:
        si["total"] = from_sen(si["total"])

    # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
    # Tambahkan daftar kwitansi termin & retensi proyek (status='POSTED') ke rincian dokumen
    # di bawah key terpisah contractor_billings tanpa mengubah sales_invoices.
    contractor_billings = rows(c.execute(
        """
        SELECT kode, tanggal, tipe, status, dpp_sen, ppn_sen, nominal_tagihan_sen,
               retensi_potongan_sen, is_retensi_claimed, progres_persen, no_faktur_pajak, keterangan
        FROM kwitansi
        WHERE cost_center = ? AND branch_id = ? AND status = 'POSTED' AND COALESCE(is_active, 1) = 1
        ORDER BY tanggal DESC, kode DESC
        """,
        (cost_center, branch_id)
    ).fetchall())
    for kw in contractor_billings:
        kw["total"] = from_sen(kw["nominal_tagihan_sen"])
        kw["dpp"] = from_sen(kw["dpp_sen"])
        kw["ppn"] = from_sen(kw["ppn_sen"])
        kw["retensi"] = from_sen(kw["retensi_potongan_sen"])

    purchase_invoices = rows(c.execute(
        """
        SELECT DISTINCT pi.kode, pi.tanggal,
               COALESCE(NULLIF(TRIM(pi.cost_center), ''), '') AS header_cc,
               pi.total AS total_dokumen,
               pi.status, v.nama AS vendor_nama, pi.keterangan
        FROM purchase_invoices pi
        JOIN vendors v ON v.kode = pi.vendor_kode
        WHERE (pi.cost_center = :cc
               OR EXISTS (
                   SELECT 1 FROM purchase_invoice_lines pil
                   WHERE pil.header_kode = pi.kode
                     AND pil.cost_center = :cc
                     AND pil.branch_id = :branch_id
               ))
          AND pi.branch_id = :branch_id
          AND UPPER(COALESCE(pi.status, '')) NOT IN ('VOID', 'DRAFT')
          AND pi.is_active = 1
        ORDER BY pi.tanggal DESC
        """,
        {"cc": cost_center, "branch_id": branch_id}
    ).fetchall())

    pi_kodes = [pi["kode"] for pi in purchase_invoices if pi.get("kode")]
    pi_lines_map = {}
    pi_has_lines = set()
    line_taxes_map = {}
    for chunk in iter_chunks(pi_kodes, 500):
        ph = ",".join("?" for _ in chunk)
        for pil in rows(c.execute(
            f"""
            SELECT header_kode, id, COALESCE(NULLIF(TRIM(cost_center), ''), '') AS line_cc,
                   nominal, COALESCE(nominal_diskon, 0) AS nominal_diskon
            FROM purchase_invoice_lines
            WHERE header_kode IN ({ph}) AND branch_id = ?
            ORDER BY header_kode ASC, id ASC
            """,
            tuple(list(chunk) + [branch_id])
        ).fetchall()):
            pi_has_lines.add(pil["header_kode"])
            pi_lines_map.setdefault(pil["header_kode"], []).append(pil)

        for pilt in rows(c.execute(
            f"""
            SELECT pilt.invoice_kode, pilt.line_id, pilt.tax_nominal, tr.jenis
            FROM purchase_invoice_line_taxes pilt
            LEFT JOIN tax_rates tr ON tr.kode = pilt.tax_rate_kode
            WHERE pilt.invoice_kode IN ({ph})
            """,
            tuple(chunk)
        ).fetchall()):
            nature = classify_commercial_tax_nature(pilt.get("jenis"))
            key_tl = (pilt["invoice_kode"], int(pilt["line_id"]))
            bucket = line_taxes_map.setdefault(key_tl, {"PPN": 0, "PB1": 0})
            if nature in ("PPN", "PB1"):
                bucket[nature] += int(pilt["tax_nominal"] or 0)

    pkp_date_cache = {}
    for pi in purchase_invoices:
        inv_kode = pi["kode"]
        tgl = pi["tanggal"]
        if tgl not in pkp_date_cache:
            pkp_date_cache[tgl] = is_pkp_effective_for_date(c, tgl)
        is_pkp = pkp_date_cache[tgl]

        if inv_kode not in pi_has_lines:
            total_proyek_sen = int(pi["total_dokumen"] or 0)
        else:
            total_proyek_sen = 0
            header_cc = pi.get("header_cc") or ""
            for pil in pi_lines_map.get(inv_kode, []):
                line_cc = pil["line_cc"]
                matches_cc = (line_cc == cost_center) or (not line_cc and header_cc == cost_center)
                if not matches_cc:
                    continue
                tax_info = line_taxes_map.get((inv_kode, int(pil["id"])), {})
                absorb_sen = int(tax_info.get("PB1", 0)) + (0 if is_pkp else int(tax_info.get("PPN", 0)))
                total_proyek_sen += (int(pil["nominal"] or 0) - int(pil["nominal_diskon"] or 0)) + absorb_sen

        pi.pop("header_cc", None)
        pi["total_proyek"] = total_proyek_sen
        pi["total"] = from_sen(total_proyek_sen)
        pi["total_dokumen"] = from_sen(pi["total_dokumen"])

    upah_slips = rows(c.execute(
        """
        SELECT uh.kode, uh.tanggal, lg.nama AS group_nama, uh.tipe_upah, uh.status,
               COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS total_bruto
        FROM upah_header uh
        JOIN labor_groups lg ON lg.id = uh.group_id
        LEFT JOIN upah_lines ul ON ul.header_kode = uh.kode AND ul.branch_id = uh.branch_id
        WHERE uh.cost_center = ? AND uh.branch_id = ? AND uh.status = 'Posted'
        GROUP BY uh.kode, uh.tanggal, lg.nama, uh.tipe_upah, uh.status
        ORDER BY uh.tanggal DESC
        """,
        (cost_center, branch_id)
    ).fetchall())
    for us in upah_slips:
        us["total_bruto"] = from_sen(us["total_bruto"])

    petty_cash_expenses = rows(c.execute(
        """
        SELECT pl.petty_cash_index_id, pl.tanggal_nota, pl.keterangan, pl.nominal, pl.coa_kode
        FROM petty_cash_lines pl
        JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
        LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
        WHERE pl.cost_center = ? AND pc.branch_id = ? AND pc.is_void = 0 AND pc.status <> 'VOID'
          AND (pc_ptj.index_id IS NULL OR (pc_ptj.branch_id = pc.branch_id AND pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
        ORDER BY pl.tanggal_nota DESC
        """,
        (cost_center, branch_id)
    ).fetchall())
    for pe in petty_cash_expenses:
        pe["nominal"] = from_sen(pe["nominal"])

    return {
        "project": {
            "kode": cc["kode"],
            "nama": cc["nama"],
            "status": cc["status"],
            "is_active": cc["is_active"],
            "customer_kode": cc["customer_kode"],
            "customer_nama": cc["customer_nama"] or "-",
            "nilai_kontrak": from_sen(kontrak_sen),
            "nilai_kontrak_sen": kontrak_sen,
            "tgl_mulai": cc["tgl_mulai"] or "-",
            "tgl_selesai": cc["tgl_selesai"] or "-",
            "lokasi": cc["lokasi"] or "-",
            "tipe": cc["tipe"] or "-",
            "branch_id": cc["branch_id"],
        },
        "summary": {
            "nilai_kontrak": from_sen(kontrak_sen),
            "nilai_kontrak_sen": kontrak_sen,
            "total_pendapatan": from_sen(total_pendapatan_sen),
            "total_pendapatan_sen": total_pendapatan_sen,
            "total_hpp": from_sen(total_hpp_sen),
            "total_hpp_sen": total_hpp_sen,
            "total_upah": from_sen(total_upah_sen),
            "total_upah_sen": total_upah_sen,
            "total_operasional": from_sen(total_operasional_sen),
            "total_operasional_sen": total_operasional_sen,
            "total_biaya": from_sen(total_biaya_sen),
            "total_biaya_sen": total_biaya_sen,
            "laba_kotor": from_sen(laba_kotor_sen),
            "laba_kotor_sen": laba_kotor_sen,
            "laba_bersih": from_sen(laba_bersih_sen),
            "laba_bersih_sen": laba_bersih_sen,
            "margin_kotor_pct": margin_kotor_pct,
            "margin_bersih_pct": margin_bersih_pct,
            "realisasi_kontrak_pct": realisasi_kontrak_pct,
        },
        "sections": {
            "pendapatan": {"total": from_sen(total_pendapatan_sen), "total_sen": total_pendapatan_sen, "lines": pendapatan_lines},
            "hpp": {"total": from_sen(total_hpp_sen), "total_sen": total_hpp_sen, "lines": hpp_lines},
            "upah": {"total": from_sen(total_upah_sen), "total_sen": total_upah_sen, "lines": upah_lines},
            "operasional": {"total": from_sen(total_operasional_sen), "total_sen": total_operasional_sen, "lines": operasional_lines},
            "lainnya": {"total": from_sen(total_lainnya_sen), "total_sen": total_lainnya_sen, "lines": lainnya_lines},
        },
        "transactions": {
            "sales_invoices": sales_invoices,
            "contractor_billings": contractor_billings,
            "purchase_invoices": purchase_invoices,
            "upah_slips": upah_slips,
            "petty_cash_expenses": petty_cash_expenses,
        },
        # Alias kompatibilitas
        "cost_center": {
            "kode": cc["kode"],
            "nama": cc["nama"],
            "status": cc["status"],
            "customer_nama": cc["customer_nama"] or "-",
        },
        "kpi": {
            "total_pendapatan": from_sen(total_pendapatan_sen),
            "laba_kotor": from_sen(laba_kotor_sen),
            "laba_bersih": from_sen(laba_bersih_sen),
            "margin_bersih_pct": margin_bersih_pct,
        },
        "documents": {
            "sales_invoices": sales_invoices,
            "contractor_billings": contractor_billings,
            "purchase_invoices": purchase_invoices,
            "upah_slips": upah_slips,
            "petty_cash_expenses": petty_cash_expenses,
        }
    }


@router.get("/project-profitability/{cost_center}")
def get_project_profitability(cost_center: str):
    """Menampilkan laporan laba rugi komparatif proyek berdasarkan posting GL."""
    with db() as c:
        return _calculate_profitability_data(c, cost_center)


@router.get("/project-profitability/{cost_center}/pdf")
def get_project_profitability_pdf(cost_center: str):
    """Mencetak dokumen resmi laporan laba rugi kinerja proyek format PDF."""
    with db() as c:
        data = _calculate_profitability_data(c, cost_center)
        proj = data["project"]
        summ = data["summary"]
        sec = data["sections"]

        branch_id = proj.get("branch_id") or get_current_branch_id(c)
        branch_ctx = _get_branch_info(c, branch_id)

        printable_rows = []
        no = 1

        # Pendapatan
        for l in sec["pendapatan"]["lines"]:
            printable_rows.append({
                "no": no,
                "kode": l["coa_kode"],
                "nama": l["coa_nama"],
                "kategori": "PENDAPATAN",
                "nominal": int(l["saldo_sen"]),
            })
            no += 1

        # HPP Material & Subkon
        for l in sec["hpp"]["lines"]:
            printable_rows.append({
                "no": no,
                "kode": l["coa_kode"],
                "nama": l["coa_nama"],
                "kategori": "HPP MATERIAL & SUBKON",
                "nominal": -int(l["saldo_sen"]),
            })
            no += 1

        # Upah Lapangan
        for l in sec["upah"]["lines"]:
            printable_rows.append({
                "no": no,
                "kode": l["coa_kode"],
                "nama": l["coa_nama"],
                "kategori": "UPAH LANGSUNG LAPANGAN",
                "nominal": -int(l["saldo_sen"]),
            })
            no += 1

        # Operasional Proyek
        for l in sec["operasional"]["lines"]:
            printable_rows.append({
                "no": no,
                "kode": l["coa_kode"],
                "nama": l["coa_nama"],
                "kategori": "BIAYA OPERASIONAL",
                "nominal": -int(l["saldo_sen"]),
            })
            no += 1

        metadata = [
            {"label": "Kode Proyek", "value": proj["kode"]},
            {"label": "Nama Proyek", "value": proj["nama"]},
            {"label": "Pelanggan", "value": f"{proj['customer_nama']} ({proj['customer_kode'] or '-'})"},
            {"label": "Status Operasional", "value": proj["status"]},
            {"label": "Nilai Kontrak", "value": f"Rp {proj['nilai_kontrak']:,.0f}".replace(",", ".") if isinstance(proj['nilai_kontrak'], (int, float, Decimal)) else str(proj['nilai_kontrak'])},
            {"label": "Periode Proyek", "value": f"{proj['tgl_mulai']} s/d {proj['tgl_selesai']}"},
            {"label": "Margin Laba Bersih", "value": f"{summ['margin_bersih_pct']}%"},
        ]

        doc_payload = {
            "branch": branch_ctx,
            "document": {
                "type": "PROJECT_PROFITABILITY_REPORT",
                "title": "LAPORAN LABA RUGI KINERJA PROYEK",
                "subtitle": f"Evaluasi Penutupan & Profitabilitas — {proj['nama']}",
                "number": f"REP-PRJ-{proj['kode']}",
                "date": get_current_date_str(),
                "status": "POSTED",
                "metadata": metadata,
            },
            "columns": [
                {"key": "no", "label": "No", "width": "10mm"},
                {"key": "kode", "label": "Kode Akun", "width": "25mm"},
                {"key": "nama", "label": "Uraian Akun COA"},
                {"key": "kategori", "label": "Klasifikasi", "width": "45mm"},
                {"key": "nominal", "label": "Nominal (Rp)", "kind": "money", "align": "right"},
            ],
            "rows": printable_rows,
            "totals": [
                {"label": "Total Nilai Kontrak", "value": summ["nilai_kontrak_sen"], "kind": "money"},
                {"label": "Total Pendapatan Diakui", "value": summ["total_pendapatan_sen"], "kind": "money"},
                {"label": "Total HPP Material & Subkon", "value": summ["total_hpp_sen"], "kind": "money"},
                {"label": "Total Upah Tenaga Kerja", "value": summ["total_upah_sen"], "kind": "money"},
                {"label": "LABA KOTOR PROYEK", "value": summ["laba_kotor_sen"], "kind": "money"},
                {"label": "Total Biaya Operasional", "value": summ["total_operasional_sen"], "kind": "money"},
                {"label": "LABA BERSIH PROYEK (NET PROFIT)", "value": summ["laba_bersih_sen"], "kind": "money"},
            ]
        }

        try:
            rendered = render_business_document(doc_payload)
            filename = f"Laba_Rugi_Proyek_{proj['kode']}.pdf"
            return Response(
                content=rendered.content,
                media_type=rendered.mime_type,
                headers={
                    "Content-Disposition": f"inline; filename={filename}",
                    "X-Renderer-Version": rendered.renderer_version,
                }
            )
        except Exception as e:
            raise HTTPException(500, f"Gagal mencetak PDF laporan: {str(e)}")
