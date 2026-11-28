# routes/material_procurement_report_api.py
# Laporan Komprehensif Rekapitulasi Mutasi Stok & Jejak Pengadaan Barang (REP-12)
# Murni melacak entitas fisik barang (inv_items), arus masuk (pembelian),
# arus keluar (penjualan & alokasi proyek), kartu stok running balance,
# serta jejak objektif pelaku pembayar / asal kantong dana (Kantor Kas/Bank, Karyawan, Mandor, Potong DP).

from datetime import datetime
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Query, HTTPException
from core.db_adapter import db, rows, row
from core.money import from_sen
from core.settings import get_current_branch_id
from core.utils.excel_helper import aw, buf_response, sd, sh
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

router = APIRouter(tags=["material-procurement-report"])


def _fetch_stock_items(c, branch_id: int) -> List[Dict[str, Any]]:
    """Daftar seluruh master item fisik untuk selector dan ringkasan."""
    sql = """
        SELECT i.kode, i.nama, i.satuan, i.jenis, cat.nama AS category_nama,
               COALESCE(sb.total_stok, 0.0) AS stok_gudang
        FROM inv_items i
        LEFT JOIN inv_categories cat ON cat.kode = i.category_kode
        LEFT JOIN (
            SELECT inv_item_kode, SUM(stok_qty) AS total_stok
            FROM inv_stock_balances
            WHERE branch_id = ?
            GROUP BY inv_item_kode
        ) sb ON sb.inv_item_kode = i.kode
        WHERE i.branch_id = ?
          AND i.is_active = 1
          AND i.jenis = 'FISIK'
        ORDER BY i.nama ASC
    """
    return rows(c.execute(sql, (branch_id, branch_id)).fetchall())


def _build_report_data(
    c,
    branch_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    cost_center: Optional[str] = None,
    item_kode: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """Mengolah seluruh data logistik barang untuk 3 Tab Terpadu."""

    # ─────────────────────────────────────────────────────────────────────────
    # 1. PENGADAAN BARANG FISIK (INBOUND DARI FAKTUR PEMBELIAN)
    # ─────────────────────────────────────────────────────────────────────────
    pi_sql = """
        SELECT 
            pi.tanggal AS tanggal,
            pi.kode AS doc_no,
            COALESCE(NULLIF(pi.no_ref_eksternal, ''), pi.kode) AS invoice_no,
            COALESCE(pi.no_surat_jalan, '') AS delivery_no,
            COALESCE(v.nama, '-') AS vendor_nama,
            COALESCE(v.kode, '') AS vendor_kode,
            pil.inv_item_kode AS item_kode,
            COALESCE(i.nama, pil.keterangan, 'Barang Pembelian') AS item_nama,
            COALESCE(cat.nama, 'Material Umum') AS category_nama,
            COALESCE(pil.keterangan, '') AS description,
            COALESCE(pil.qty, 1.0) AS qty,
            COALESCE(pil.satuan, i.satuan, 'unit') AS satuan,
            pil.nominal AS total_sen,
            pi.total AS header_total_sen,
            CASE 
                WHEN pil.qty > 0 THEN CAST(ROUND(pil.nominal / pil.qty) AS INTEGER)
                ELSE pil.nominal 
            END AS unit_price_sen,
            COALESCE(NULLIF(pil.cost_center, ''), NULLIF(pi.cost_center, ''), '') AS cost_center_kode,
            COALESCE(cc.nama, NULLIF(pil.cost_center, ''), NULLIF(pi.cost_center, ''), '') AS cost_center_nama,
            COALESCE(loc.nama, pi.location_kode, 'Gudang Utama') AS location_nama,
            pi.status AS doc_status
        FROM purchase_invoice_lines pil
        JOIN purchase_invoices pi ON pi.kode = pil.header_kode
        LEFT JOIN vendors v ON v.kode = pi.vendor_kode
        LEFT JOIN inv_items i ON i.kode = pil.inv_item_kode
        LEFT JOIN inv_categories cat ON cat.kode = i.category_kode
        LEFT JOIN cost_centers cc ON cc.kode = COALESCE(NULLIF(pil.cost_center, ''), NULLIF(pi.cost_center, ''))
        LEFT JOIN inv_locations loc ON loc.kode = pi.location_kode
        WHERE pi.branch_id = ?
          AND pi.status != 'VOID'
          AND pi.is_active = 1
          AND pil.inv_item_kode IS NOT NULL
          AND (i.jenis IS NULL OR i.jenis = 'FISIK')
    """
    pi_params: List[Any] = [branch_id]
    if start_date:
        pi_sql += " AND pi.tanggal >= ?"
        pi_params.append(start_date)
    if end_date:
        pi_sql += " AND pi.tanggal <= ?"
        pi_params.append(end_date)
    if cost_center:
        pi_sql += " AND COALESCE(NULLIF(pil.cost_center, ''), NULLIF(pi.cost_center, '')) = ?"
        pi_params.append(cost_center)
    if item_kode:
        pi_sql += " AND pil.inv_item_kode = ?"
        pi_params.append(item_kode)

    pi_rows = rows(c.execute(pi_sql, pi_params).fetchall())

    # ─────────────────────────────────────────────────────────────────────────
    # 2. PENJUALAN BARANG FISIK (OUTBOUND DARI FAKTUR PENJUALAN)
    # ─────────────────────────────────────────────────────────────────────────
    si_sql = """
        SELECT 
            si.tanggal AS tanggal,
            si.kode AS doc_no,
            COALESCE(NULLIF(si.no_ref_eksternal, ''), si.kode) AS invoice_no,
            COALESCE(si.no_surat_jalan, '') AS delivery_no,
            COALESCE(cst.nama, '-') AS customer_nama,
            COALESCE(cst.kode, '') AS customer_kode,
            sil.inv_item_kode AS item_kode,
            COALESCE(i.nama, sil.keterangan, 'Barang Penjualan') AS item_nama,
            COALESCE(cat.nama, 'Material Umum') AS category_nama,
            COALESCE(sil.keterangan, '') AS description,
            COALESCE(sil.qty, 1.0) AS qty,
            COALESCE(sil.satuan, i.satuan, 'unit') AS satuan,
            sil.nominal AS total_sen,
            CASE 
                WHEN sil.qty > 0 THEN CAST(ROUND(sil.nominal / sil.qty) AS INTEGER)
                ELSE sil.nominal 
            END AS unit_price_sen,
            COALESCE(NULLIF(sil.cost_center, ''), NULLIF(si.cost_center, ''), '') AS cost_center_kode,
            COALESCE(cc.nama, NULLIF(sil.cost_center, ''), NULLIF(si.cost_center, ''), '') AS cost_center_nama,
            si.status AS doc_status
        FROM sales_invoice_lines sil
        JOIN sales_invoices si ON si.kode = sil.header_kode
        LEFT JOIN customers cst ON cst.kode = si.customer_kode
        LEFT JOIN inv_items i ON i.kode = sil.inv_item_kode
        LEFT JOIN inv_categories cat ON cat.kode = i.category_kode
        LEFT JOIN cost_centers cc ON cc.kode = COALESCE(NULLIF(sil.cost_center, ''), NULLIF(si.cost_center, ''))
        WHERE si.branch_id = ?
          AND si.status != 'VOID'
          AND si.is_active = 1
          AND sil.inv_item_kode IS NOT NULL
          AND (i.jenis IS NULL OR i.jenis = 'FISIK')
    """
    si_params: List[Any] = [branch_id]
    if start_date:
        si_sql += " AND si.tanggal >= ?"
        si_params.append(start_date)
    if end_date:
        si_sql += " AND si.tanggal <= ?"
        si_params.append(end_date)
    if cost_center:
        si_sql += " AND COALESCE(NULLIF(sil.cost_center, ''), NULLIF(si.cost_center, '')) = ?"
        si_params.append(cost_center)
    if item_kode:
        si_sql += " AND sil.inv_item_kode = ?"
        si_params.append(item_kode)

    si_rows = rows(c.execute(si_sql, si_params).fetchall())

    # ─────────────────────────────────────────────────────────────────────────
    # 3. ATRIBUSI PEMBAYAR (PAYMENT ORIGIN) UNTUK SETIAP FAKTUR PEMBELIAN
    # ─────────────────────────────────────────────────────────────────────────
    # Menarik seluruh alokasi pembayaran keluar untuk faktur pembelian
    unique_pi_codes = list({r["doc_no"] for r in pi_rows})
    payment_map: Dict[str, List[Dict[str, Any]]] = {}

    if unique_pi_codes:
        # SQLite batch chunks
        chunk_size = 400
        for i in range(0, len(unique_pi_codes), chunk_size):
            chunk = unique_pi_codes[i : i + chunk_size]
            placeholders = ",".join("?" for _ in chunk)
            pay_sql = f"""
                SELECT 
                    pol.purchase_invoice_kode,
                    poh.kode AS payment_kode,
                    poh.tanggal AS payment_tanggal,
                    poh.payment_method_kode,
                    poh.bank_account_kode,
                    ba.nama_rekening AS bank_nama_rekening,
                    ba.bank_nama AS bank_nama,
                    poh.employee_kode,
                    emp.nama AS employee_nama,
                    poh.worker_kode,
                    wrk.nama AS worker_nama,
                    poh.sumber_dana_kode,
                    sd.nama AS sumber_dana_nama,
                    pol.nominal_alokasi AS nominal_alokasi_sen
                FROM payment_out_lines pol
                JOIN payment_out_header poh ON poh.kode = pol.header_kode
                LEFT JOIN bank_accounts ba ON ba.kode = poh.bank_account_kode
                LEFT JOIN employees emp ON emp.kode = poh.employee_kode
                LEFT JOIN workers wrk ON wrk.kode = poh.worker_kode
                LEFT JOIN sumber_dana sd ON sd.kode = poh.sumber_dana_kode
                WHERE pol.purchase_invoice_kode IN ({placeholders})
                  AND UPPER(COALESCE(poh.status, '')) = 'POSTED'
                  AND poh.branch_id = ?
            """
            pay_res = rows(c.execute(pay_sql, chunk + [branch_id]).fetchall())
            for p in pay_res:
                inv_k = p["purchase_invoice_kode"]
                if inv_k not in payment_map:
                    payment_map[inv_k] = []
                payment_map[inv_k].append(p)

    def _resolve_buyer_actor(doc_no: str, doc_status: str, line_total_sen: int, header_total_sen: int) -> Dict[str, Any]:
        """Menentukan secara objektif siapa pembeli / asal kantong dana serta porsi bayar riil."""
        pays = payment_map.get(doc_no, [])
        if not pays:
            if doc_status in ('OUTSTANDING', 'PARTIAL', 'DRAFT'):
                return {
                    "actor_label": "Belum Lunas (Hutang Dagang)",
                    "actor_type": "UNPAID",
                    "status_bayar": "BELUM_LUNAS",
                    "payment_date": "-",
                    "payment_doc": "-",
                    "paid_sen": 0,
                    "unpaid_sen": line_total_sen,
                }
            return {
                "actor_label": "Lunas (Kas Kantor)",
                "actor_type": "OFFICE_CASH",
                "status_bayar": "LUNAS",
                "payment_date": "-",
                "payment_doc": "-",
                "paid_sen": line_total_sen,
                "unpaid_sen": 0,
            }

        # Ada catatan pembayaran — bandingkan terhadap header_total_sen (bukan line_total_sen)
        header_paid_sen = sum(int(p["nominal_alokasi_sen"] or 0) for p in pays)
        status_bayar = "LUNAS" if (header_total_sen > 0 and header_paid_sen >= header_total_sen) else "SEBAGIAN"
        if status_bayar == "LUNAS":
            line_paid_sen = line_total_sen
            line_unpaid_sen = 0
        else:
            if header_total_sen > 0 and header_paid_sen > 0:
                line_paid_sen = min(
                    line_total_sen,
                    (line_total_sen * header_paid_sen + header_total_sen // 2) // header_total_sen,
                )
            else:
                line_paid_sen = 0
            line_unpaid_sen = max(0, line_total_sen - line_paid_sen)

        # Tentukan objek pembayar dari pembayaran utama
        primary_pay = pays[0]
        method = (primary_pay.get("payment_method_kode") or "").upper()
        p_date = primary_pay.get("payment_tanggal") or "-"
        p_doc = primary_pay.get("payment_kode") or "-"

        if method == "POTONG_DP":
            label = "Potong Uang Muka Vendor"
            a_type = "VENDOR_DP"
        elif primary_pay.get("bank_account_kode"):
            b_rek = primary_pay.get("bank_nama_rekening") or primary_pay.get("bank_nama") or "Bank"
            label = f"Kantor ({b_rek})"
            a_type = "BANK"
        elif primary_pay.get("employee_kode"):
            e_name = primary_pay.get("employee_nama") or primary_pay.get("employee_kode")
            label = f"{e_name} (Karyawan)"
            a_type = "EMPLOYEE"
        elif primary_pay.get("worker_kode"):
            w_name = primary_pay.get("worker_nama") or primary_pay.get("worker_kode")
            label = f"{w_name} (Mandor/Tukang)"
            a_type = "WORKER"
        elif primary_pay.get("sumber_dana_kode"):
            sd_name = primary_pay.get("sumber_dana_nama") or "Kas Operasional"
            label = f"Kantor ({sd_name})"
            a_type = "FUND_SOURCE"
        else:
            label = f"Kantor ({method or 'Kas'})"
            a_type = "OFFICE"

        if len(pays) > 1:
            label += f" (+{len(pays)-1} pembayaran lain)"

        return {
            "actor_label": label,
            "actor_type": a_type,
            "status_bayar": status_bayar,
            "payment_date": p_date,
            "payment_doc": p_doc,
            "paid_sen": line_paid_sen,
            "unpaid_sen": line_unpaid_sen,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # 4. MEMBANGUN TAB 1: KARTU MUTASI STOK FISIK (RUNNING BALANCE)
    # ─────────────────────────────────────────────────────────────────────────
    stock_movements = []

    # A. Masuk dari Pembelian
    for r in pi_rows:
        stock_movements.append({
            "tanggal": r["tanggal"],
            "doc_no": r["doc_no"],
            "ref_no": r["delivery_no"] or r["invoice_no"],
            "direction": "IN",
            "direction_label": "Penerimaan / Beli",
            "party_type": "VENDOR",
            "party_name": r["vendor_nama"],
            "item_kode": r["item_kode"],
            "item_nama": r["item_nama"],
            "category_nama": r["category_nama"],
            "satuan": r["satuan"],
            "qty_in": float(r["qty"] or 0),
            "qty_out": 0.0,
            "unit_price": from_sen(r["unit_price_sen"]),
            "unit_price_sen": r["unit_price_sen"],
            "total_sen": r["total_sen"],
            "total_nominal": from_sen(r["total_sen"]),
            "cost_center_kode": r["cost_center_kode"],
            "cost_center_nama": r["cost_center_nama"] or "Gudang / Workshop",
            "description": r["description"] or f"Beli dari {r['vendor_nama']}",
            "order_bias": 1,  # Masuk duluan pada hari yang sama
        })

        # B. Jika dibeli langsung untuk Proyek (Ghost Movement / Alokasi Proyek Langsung)
        if r["cost_center_kode"]:
            stock_movements.append({
                "tanggal": r["tanggal"],
                "doc_no": f"{r['doc_no']}-ALOKASI",
                "ref_no": f"Alokasi ke {r['cost_center_nama']}",
                "direction": "OUT",
                "direction_label": "Pemakaian Langsung Proyek",
                "party_type": "PROJECT",
                "party_name": r["cost_center_nama"],
                "item_kode": r["item_kode"],
                "item_nama": r["item_nama"],
                "category_nama": r["category_nama"],
                "satuan": r["satuan"],
                "qty_in": 0.0,
                "qty_out": float(r["qty"] or 0),
                "unit_price": from_sen(r["unit_price_sen"]),
                "unit_price_sen": r["unit_price_sen"],
                "total_sen": r["total_sen"],
                "total_nominal": from_sen(r["total_sen"]),
                "cost_center_kode": r["cost_center_kode"],
                "cost_center_nama": r["cost_center_nama"],
                "description": f"Langsung diserap proyek: {r['cost_center_nama']}",
                "order_bias": 2,  # Keluar setelah masuk
            })

    # C. Keluar dari Penjualan ke Pelanggan
    for r in si_rows:
        stock_movements.append({
            "tanggal": r["tanggal"],
            "doc_no": r["doc_no"],
            "ref_no": r["delivery_no"] or r["invoice_no"],
            "direction": "OUT",
            "direction_label": "Penjualan Langganan",
            "party_type": "CUSTOMER",
            "party_name": r["customer_nama"],
            "item_kode": r["item_kode"],
            "item_nama": r["item_nama"],
            "category_nama": r["category_nama"],
            "satuan": r["satuan"],
            "qty_in": 0.0,
            "qty_out": float(r["qty"] or 0),
            "unit_price": from_sen(r["unit_price_sen"]),
            "unit_price_sen": r["unit_price_sen"],
            "total_sen": r["total_sen"],
            "total_nominal": from_sen(r["total_sen"]),
            "cost_center_kode": r["cost_center_kode"],
            "cost_center_nama": r["cost_center_nama"] or "-",
            "description": r["description"] or f"Terjual ke {r['customer_nama']}",
            "order_bias": 2,
        })

    # Filter pencarian bebas teks untuk Tab 1 jika ada kata kunci
    if search:
        s_low = search.strip().lower()
        stock_movements = [
            m for m in stock_movements
            if s_low in (m["item_nama"] or "").lower()
            or s_low in (m["party_name"] or "").lower()
            or s_low in (m["doc_no"] or "").lower()
            or s_low in (m["ref_no"] or "").lower()
            or s_low in (m["description"] or "").lower()
            or s_low in (m["cost_center_nama"] or "").lower()
        ]

    # Urutkan kronologis untuk running balance
    stock_movements.sort(key=lambda x: (x["tanggal"], x["order_bias"], x["doc_no"]))

    # Hitung Saldo Kumulatif Berjalan (Running Balance) per item
    # Jika memfilter spesifik item_kode, hitung juga saldo awal sebelum start_date
    running_balances: Dict[str, float] = {}
    tab1_rows = []
    total_qty_in = 0.0
    total_qty_out = 0.0

    for m in stock_movements:
        ik = m["item_kode"]
        curr_bal = running_balances.get(ik, 0.0) + m["qty_in"] - m["qty_out"]
        running_balances[ik] = curr_bal

        total_qty_in += m["qty_in"]
        total_qty_out += m["qty_out"]

        tab1_rows.append({
            **m,
            "running_balance": round(curr_bal, 2),
        })

    # ─────────────────────────────────────────────────────────────────────────
    # 5. MEMBANGUN TAB 2: AUDIT JEJAK PENGADAAN & ASAL KANTONG DANA
    # ─────────────────────────────────────────────────────────────────────────
    tab2_rows = []
    total_procurement_sen = 0
    total_paid_sen = 0
    total_unpaid_sen = 0

    for r in pi_rows:
        buyer_info = _resolve_buyer_actor(
            r["doc_no"],
            r["doc_status"],
            int(r["total_sen"] or 0),
            int(r.get("header_total_sen") or r["total_sen"] or 0),
        )
        total_procurement_sen += int(r["total_sen"] or 0)
        total_paid_sen += int(buyer_info["paid_sen"] or 0)
        total_unpaid_sen += int(buyer_info["unpaid_sen"] or 0)

        tab2_rows.append({
            "tanggal": r["tanggal"],
            "doc_no": r["doc_no"],
            "invoice_no": r["invoice_no"],
            "delivery_no": r["delivery_no"] or "-",
            "vendor_kode": r["vendor_kode"],
            "vendor_nama": r["vendor_nama"],
            "item_kode": r["item_kode"],
            "item_nama": r["item_nama"],
            "category_nama": r["category_nama"],
            "description": r["description"],
            "qty": float(r["qty"] or 0),
            "satuan": r["satuan"],
            "unit_price": from_sen(r["unit_price_sen"]),
            "unit_price_sen": r["unit_price_sen"],
            "total_belanja": from_sen(r["total_sen"]),
            "total_sen": r["total_sen"],
            "cost_center_kode": r["cost_center_kode"],
            "cost_center_nama": r["cost_center_nama"] or "Gudang / Non-Proyek",
            "buyer_actor": buyer_info["actor_label"],
            "buyer_type": buyer_info["actor_type"],
            "status_bayar": buyer_info["status_bayar"],
            "payment_date": buyer_info["payment_date"],
            "payment_doc": buyer_info["payment_doc"],
        })

    if search:
        s_low = search.strip().lower()
        tab2_rows = [
            r for r in tab2_rows
            if s_low in (r["item_nama"] or "").lower()
            or s_low in (r["vendor_nama"] or "").lower()
            or s_low in (r["buyer_actor"] or "").lower()
            or s_low in (r["doc_no"] or "").lower()
            or s_low in (r["invoice_no"] or "").lower()
            or s_low in (r["cost_center_nama"] or "").lower()
        ]

    tab2_rows.sort(key=lambda x: (x["tanggal"], x["doc_no"]), reverse=True)

    # ─────────────────────────────────────────────────────────────────────────
    # 6. MEMBANGUN TAB 3: MATRIKS KONSUMSI PROYEK (DUA ARAH)
    # ─────────────────────────────────────────────────────────────────────────
    # Mode A: By Project (Daftar barang per proyek)
    projects_map: Dict[str, Dict[str, Any]] = {}
    # Mode B: By Item (Sebaran proyek per barang)
    items_map: Dict[str, Dict[str, Any]] = {}

    for r in pi_rows:
        cc_k = r["cost_center_kode"] or "GUDANG_WORKSHOP"
        cc_n = r["cost_center_nama"] or "Gudang / Workshop (Non-Proyek)"
        it_k = r["item_kode"]
        it_n = r["item_nama"]
        qty_val = float(r["qty"] or 0)
        sen_val = int(r["total_sen"] or 0)
        sat_val = r["satuan"]

        # Aggregate Mode A
        if cc_k not in projects_map:
            projects_map[cc_k] = {
                "cost_center_kode": cc_k,
                "cost_center_nama": cc_n,
                "total_biaya_sen": 0,
                "items": {},
            }
        projects_map[cc_k]["total_biaya_sen"] += sen_val
        if it_k not in projects_map[cc_k]["items"]:
            projects_map[cc_k]["items"][it_k] = {
                "item_kode": it_k,
                "item_nama": it_n,
                "satuan": sat_val,
                "total_qty": 0.0,
                "total_sen": 0,
                "count": 0,
            }
        projects_map[cc_k]["items"][it_k]["total_qty"] += qty_val
        projects_map[cc_k]["items"][it_k]["total_sen"] += sen_val
        projects_map[cc_k]["items"][it_k]["count"] += 1

        # Aggregate Mode B
        if it_k not in items_map:
            items_map[it_k] = {
                "item_kode": it_k,
                "item_nama": it_n,
                "satuan": sat_val,
                "total_procured_qty": 0.0,
                "total_procured_sen": 0,
                "projects": {},
            }
        items_map[it_k]["total_procured_qty"] += qty_val
        items_map[it_k]["total_procured_sen"] += sen_val
        if cc_k not in items_map[it_k]["projects"]:
            items_map[it_k]["projects"][cc_k] = {
                "cost_center_kode": cc_k,
                "cost_center_nama": cc_n,
                "qty": 0.0,
                "total_sen": 0,
            }
        items_map[it_k]["projects"][cc_k]["qty"] += qty_val
        items_map[it_k]["projects"][cc_k]["total_sen"] += sen_val

    # Format Mode A (By Project)
    tab3_by_project = []
    for p in sorted(projects_map.values(), key=lambda x: x["total_biaya_sen"], reverse=True):
        p_items = []
        for it in sorted(p["items"].values(), key=lambda x: x["total_sen"], reverse=True):
            p_items.append({
                "item_kode": it["item_kode"],
                "item_nama": it["item_nama"],
                "satuan": it["satuan"],
                "total_qty": round(it["total_qty"], 2),
                "total_nominal": from_sen(it["total_sen"]),
                "count": it["count"],
            })
        tab3_by_project.append({
            "cost_center_kode": p["cost_center_kode"],
            "cost_center_nama": p["cost_center_nama"],
            "total_biaya": from_sen(p["total_biaya_sen"]),
            "total_biaya_sen": p["total_biaya_sen"],
            "total_item_count": len(p_items),
            "items": p_items,
        })

    # Format Mode B (By Item)
    tab3_by_item = []
    for it in sorted(items_map.values(), key=lambda x: x["total_procured_sen"], reverse=True):
        tot_q = it["total_procured_qty"]
        prj_allocations = []
        for pr in sorted(it["projects"].values(), key=lambda x: x["qty"], reverse=True):
            pct = round((pr["qty"] / tot_q) * 100, 1) if tot_q > 0 else 0.0
            prj_allocations.append({
                "cost_center_kode": pr["cost_center_kode"],
                "cost_center_nama": pr["cost_center_nama"],
                "qty": round(pr["qty"], 2),
                "total_nominal": from_sen(pr["total_sen"]),
                "pct": pct,
            })
        tab3_by_item.append({
            "item_kode": it["item_kode"],
            "item_nama": it["item_nama"],
            "satuan": it["satuan"],
            "total_procured_qty": round(tot_q, 2),
            "total_procured_nominal": from_sen(it["total_procured_sen"]),
            "project_allocations": prj_allocations,
        })

    all_items_catalog = _fetch_stock_items(c, branch_id)

    return {
        "summary": {
            "total_items_catalog": len(all_items_catalog),
            "total_in_qty": round(total_qty_in, 2),
            "total_out_qty": round(total_qty_out, 2),
            "net_movement_qty": round(total_qty_in - total_qty_out, 2),
            "total_belanja": from_sen(total_procurement_sen),
            "total_paid": from_sen(total_paid_sen),
            "total_unpaid": from_sen(total_unpaid_sen),
            "total_projects_count": len(tab3_by_project),
        },
        "items_catalog": all_items_catalog,
        "tab1_stock_ledger": {
            "total_movements": len(tab1_rows),
            "rows": tab1_rows,
        },
        "tab2_funding_trace": {
            "total_rows": len(tab2_rows),
            "rows": tab2_rows,
        },
        "tab3_project_matrix": {
            "by_project": tab3_by_project,
            "by_item": tab3_by_item,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT REST API
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/api/reports/material-procurement")
def get_material_procurement_report(
    start_date: Optional[str] = Query(None, description="Format YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="Format YYYY-MM-DD"),
    cost_center: Optional[str] = Query(None, description="Kode Proyek / Cost Center"),
    item_kode: Optional[str] = Query(None, description="Kode Item Persediaan"),
    search: Optional[str] = Query(None, description="Pencarian bebas teks"),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = _build_report_data(
            c, branch_id, start_date, end_date, cost_center, item_kode, search
        )
        return data


# ─────────────────────────────────────────────────────────────────────────────
# ENDPOINT EKSPOR EXCEL (DUA PILIHAN: TAB AKTIF ATAU BUNDLE 3-TAB)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/api/reports/material-procurement/excel")
def export_material_procurement_excel(
    export_mode: Optional[str] = Query("ALL", description="ALL | TAB1 | TAB2 | TAB3"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    cost_center: Optional[str] = Query(None),
    item_kode: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        data = _build_report_data(
            c, branch_id, start_date, end_date, cost_center, item_kode, search
        )

        wb = Workbook()
        wb.remove(wb.active)  # Hapus sheet default

        mode = (export_mode or "ALL").upper()

        # ── SHEET 1: KARTU MUTASI STOK FISIK ──
        if mode in ("ALL", "TAB1"):
            ws1 = wb.create_sheet(title="Kartu Mutasi Stok")
            ws1["A1"] = "KARTU MUTASI & PERGERAKAN STOK BARANG FISIK"
            ws1["A1"].font = Font(bold=True, size=13)
            ws1["A2"] = f"Periode: {start_date or 'Semua'} s.d. {end_date or 'Kini'}"
            ws1["A3"] = f"Waktu Ekspor: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

            h1 = [
                "No", "Tanggal", "No. Dokumen", "No. Bukti / SJ", "Arah Mutasi",
                "Pihak Terkait (Vendor / Proyek / Pembeli)", "Kode Item", "Nama Barang",
                "Masuk (Qty)", "Keluar (Qty)", "Saldo Berjalan", "Satuan", "Uraian Transaksi"
            ]
            sh(ws1, 5, h1)

            r_idx = 6
            for i, r in enumerate(data["tab1_stock_ledger"]["rows"], 1):
                vals = [
                    i,
                    r.get("tanggal") or "",
                    r.get("doc_no") or "",
                    r.get("ref_no") or "-",
                    r.get("direction_label") or "",
                    r.get("party_name") or "-",
                    r.get("item_kode") or "",
                    r.get("item_nama") or "",
                    float(r.get("qty_in") or 0),
                    float(r.get("qty_out") or 0),
                    float(r.get("running_balance") or 0),
                    r.get("satuan") or "",
                    r.get("description") or "",
                ]
                sd(ws1, r_idx, vals, alt=(i % 2 == 0))
                ws1.cell(r_idx, 9).number_format = '#,##0.00'
                ws1.cell(r_idx, 10).number_format = '#,##0.00'
                ws1.cell(r_idx, 11).number_format = '#,##0.00'
                r_idx += 1

            if r_idx > 6:
                ws1.cell(r_idx, 8, "TOTAL").font = Font(bold=True)
                ws1.cell(r_idx, 9, f"=SUM(I6:I{r_idx - 1})").number_format = '#,##0.00'
                ws1.cell(r_idx, 10, f"=SUM(J6:J{r_idx - 1})").number_format = '#,##0.00'
                ws1.cell(r_idx, 9).font = Font(bold=True)
                ws1.cell(r_idx, 10).font = Font(bold=True)
            aw(ws1, cap=40)

        # ── SHEET 2: AUDIT JEJAK PENGADAAN & PEMBAYAR ──
        if mode in ("ALL", "TAB2"):
            ws2 = wb.create_sheet(title="Jejak Pembeli & Sumber Dana")
            ws2["A1"] = "AUDIT JEJAK PENGADAAN & ASAL KANTONG DANA PEMBAYAR"
            ws2["A1"].font = Font(bold=True, size=13)
            ws2["A2"] = f"Periode: {start_date or 'Semua'} s.d. {end_date or 'Kini'}"
            ws2["A3"] = f"Waktu Ekspor: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

            h2 = [
                "No", "Tgl Faktur", "No. Faktur", "No. Nota/Ref", "Pemasok / Toko",
                "Nama Barang", "Qty", "Satuan", "Harga Satuan (Rp)", "Total Belanja (Rp)",
                "Alokasi Proyek", "Pelaku Pembayar / Asal Kantong Dana", "Status Pembayaran", "Tgl Bayar"
            ]
            sh(ws2, 5, h2)

            r_idx = 6
            for i, r in enumerate(data["tab2_funding_trace"]["rows"], 1):
                vals = [
                    i,
                    r.get("tanggal") or "",
                    r.get("doc_no") or "",
                    r.get("invoice_no") or "-",
                    r.get("vendor_nama") or "-",
                    r.get("item_nama") or "",
                    float(r.get("qty") or 0),
                    r.get("satuan") or "",
                    int(r.get("unit_price_sen") or 0) / 100,
                    int(r.get("total_sen") or 0) / 100,
                    r.get("cost_center_nama") or "-",
                    r.get("buyer_actor") or "-",
                    r.get("status_bayar") or "-",
                    r.get("payment_date") or "-",
                ]
                sd(ws2, r_idx, vals, alt=(i % 2 == 0))
                ws2.cell(r_idx, 7).number_format = '#,##0.00'
                ws2.cell(r_idx, 9).number_format = '#,##0.00'
                ws2.cell(r_idx, 10).number_format = '#,##0.00'
                r_idx += 1

            if r_idx > 6:
                ws2.cell(r_idx, 6, "TOTAL").font = Font(bold=True)
                ws2.cell(r_idx, 7, f"=SUM(G6:G{r_idx - 1})").number_format = '#,##0.00'
                ws2.cell(r_idx, 10, f"=SUM(J6:J{r_idx - 1})").number_format = '#,##0.00'
                ws2.cell(r_idx, 7).font = Font(bold=True)
                ws2.cell(r_idx, 10).font = Font(bold=True)
            aw(ws2, cap=40)

        # ── SHEET 3: MATRIKS KONSUMSI PROYEK ──
        if mode in ("ALL", "TAB3"):
            ws3 = wb.create_sheet(title="Matriks Konsumsi Proyek")
            ws3["A1"] = "MATRIKS SEBARAN PENYERAPAN BARANG PER PROYEK"
            ws3["A1"].font = Font(bold=True, size=13)
            ws3["A2"] = f"Periode: {start_date or 'Semua'} s.d. {end_date or 'Kini'}"
            ws3["A3"] = f"Waktu Ekspor: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

            h3 = [
                "No", "Sasaran Proyek / Lokasi", "Nama Barang / Material",
                "Total Qty Diserap", "Satuan", "Total Biaya Pengadaan (Rp)"
            ]
            sh(ws3, 5, h3)

            r_idx = 6
            row_no = 1
            for prj in data["tab3_project_matrix"]["by_project"]:
                for itm in prj["items"]:
                    vals = [
                        row_no,
                        prj.get("cost_center_nama") or "-",
                        itm.get("item_nama") or "-",
                        float(itm.get("total_qty") or 0),
                        itm.get("satuan") or "-",
                        float(itm.get("total_nominal") or 0),
                    ]
                    sd(ws3, r_idx, vals, alt=(row_no % 2 == 0))
                    ws3.cell(r_idx, 4).number_format = '#,##0.00'
                    ws3.cell(r_idx, 6).number_format = '#,##0.00'
                    r_idx += 1
                    row_no += 1

            if r_idx > 6:
                ws3.cell(r_idx, 3, "TOTAL").font = Font(bold=True)
                ws3.cell(r_idx, 6, f"=SUM(F6:F{r_idx - 1})").number_format = '#,##0.00'
                ws3.cell(r_idx, 6).font = Font(bold=True)
            aw(ws3, cap=40)

        filename = f"rekap_mutasi_pengadaan_barang_{mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return buf_response(wb, filename)
