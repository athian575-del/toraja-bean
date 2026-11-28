# routes/arus_kas_api.py — Laporan Arus Kas (Cash Flow Statement)
# Metode: Langsung (Direct Method) berbasis mutasi GL akun kas/bank.
# REP-01 | Modul: reports | DBV-82 | RC24-v32
#
# Pendekatan:
#   1. Kumpulkan semua kode COA yang merupakan kas/setara kas:
#      - Dari tabel bank_accounts (setiap rekening bank punya coa_kode)
#      - Dari settings akun kas kecil (jika ada)
#   2. Query semua journal_lines yang menyentuh akun kas/bank tsb pada periode
#      (excl. void, excl. reversal)
#   3. Klasifikasikan setiap mutasi ke Operasional / Investasi / Pendanaan
#      berdasarkan source_type pada journal_header
#   4. Hitung saldo kas awal + akhir dan verifikasi kesesuaian dengan Neraca

import logging
from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from core.db_adapter import db, rows, row
from core.money import from_sen, to_sen
from core.settings import get_current_branch_id, get_head_branch_id, get_setting
from core.utils import iter_chunks
from gl_engine.policy import build_report_filter
from gl_engine.reports import period_bounds, general_ledger

_log = logging.getLogger(__name__)

router = APIRouter(tags=["reports-arus-kas"])

# ── KLASIFIKASI SOURCE_TYPE ───────────────────────────────────────────────────
# Setiap source_type yang muncul di journal_header diklasifikasikan ke
# salah satu dari tiga seksi arus kas.
# Sumber: MASTER_MAP_MODULES.md + inspeksi routes/*.py

OPERASIONAL_SOURCES = {
    # Penerimaan dari pelanggan
    "payment_in_header",    # Sales payment in (kas masuk)
    "sales_payment",
    "sales_invoice",
    # Pembayaran ke vendor/supplier
    "payment_out_header",   # Purchase payment out (kas keluar)
    "purchase_payment",
    "purchase_invoice",
    # Payroll & tenaga kerja
    "payroll",
    "payroll_payment",
    "payroll_gaji",
    "payroll_upah",
    "payroll_weekly",
    "upah_lapangan",
    "gaji_kantor",
    "gaji_mingguan",
    "labor_payment",
    # Kas kecil
    "petty_cash",
    "kas_kecil",
    "petty_cash_replenishment",
    "petty_cash_usage",
    # Kasbon karyawan
    "kasbon",
    "kasbon_payment",
    "kasbon_settlement",
    # Pajak operasional
    "tax_payment",
    "tax_settlement",
    "ppn_payment",
    "pph_payment",
    # Kas masuk/keluar manual via modul transaksi
    "kas_masuk",
    "kas_keluar",
    "bank_transfer_internal",   # transfer antar rekening = netral, masuk operasional
    # Mutasi persediaan barang merupakan aktivitas operasi (PSAK 2)
    "inventory_adjustment",
    "stocktake",
}

INVESTASI_SOURCES = {
    # Pembelian / pelepasan aset tetap
    "fixed_asset",
    "fixed_asset_purchase",
    "fixed_asset_disposal",
    "disposal",
    "fixed_asset_depreciation",
    "depreciation",
    "aset_tetap",
}

PENDANAAN_SOURCES = {
    # Pinjaman & modal
    "loan_receipt",
    "loan_payment",
    "capital_injection",
    "dividend_payment",
    "equity_withdrawal",
    "owner_withdrawal",
}

# source_type yang tidak termasuk kategori mana pun → "Lain-Lain Operasional"
# (jurnal manual, annual_closing, dll.)


PENDANAAN_ANCHORS = {
    "ROLE_EQUITY_CAPITAL",
    "ROLE_EQUITY_PRIVE",
    "ROLE_EQUITY_RETAINED",
    "ROLE_EQUITY_DIVIDEND",
    "ROLE_LOAN_PAYABLE",
}

INVESTASI_ANCHORS = {
    "ROLE_FIXED_ASSET",
    "ROLE_INTANGIBLE_ASSET",
    "ROLE_LONG_INVESTMENT",
    "ROLE_SHORT_INVESTMENT",
}


def _classify_counter_anchor(anchor_1: str) -> tuple[str, str]:
    """Klasifikasikan taksonomi anchor_1 akun lawan menjadi (seksi, label_taksonomi)."""
    a1 = (anchor_1 or "").strip().upper()
    if (
        a1 in PENDANAAN_ANCHORS
        or (a1.startswith("ROLE_EQUITY_") and a1 != "ROLE_EQUITY_CURRENT")
        or a1.startswith("ROLE_FINANCING")
    ):
        if a1 == "ROLE_EQUITY_CAPITAL":
            return "pendanaan", "Setoran / Penarikan Modal"
        if a1 == "ROLE_EQUITY_PRIVE":
            return "pendanaan", "Penarikan Prive Pemilik"
        if a1 == "ROLE_LOAN_PAYABLE":
            return "pendanaan", "Penerimaan / Pembayaran Pinjaman"
        if a1 == "ROLE_EQUITY_DIVIDEND":
            return "pendanaan", "Pembayaran Dividen"
        return "pendanaan", "Aktivitas Pendanaan"

    if a1 in INVESTASI_ANCHORS or a1.startswith("ROLE_INVESTMENT"):
        if a1 in ("ROLE_FIXED_ASSET", "ROLE_INTANGIBLE_ASSET"):
            return "investasi", "Pembelian / Pelepasan Aset Tetap"
        return "investasi", "Aktivitas Investasi"

    return "operasional", ""


def _allocate_cash_sen_by_groups(
    net_sen: int,
    group_weights: list[tuple[str, str, int]],
) -> list[tuple[str, str, int]]:
    """Alokasikan net_sen ke kelompok seksi/label secara integer sen eksak tanpa drift."""
    if not group_weights:
        return []
    if len(group_weights) == 1 or net_sen == 0:
        sec0, lbl0, _ = group_weights[0]
        return [(sec0, lbl0, net_sen)] if len(group_weights) == 1 else [
            (sec, lbl, 0) for sec, lbl, _ in group_weights
        ]

    clean_weights = [max(0, int(w or 0)) for _, _, w in group_weights]
    total_w = sum(clean_weights)
    if total_w <= 0:
        clean_weights = [1] * len(group_weights)
        total_w = len(group_weights)

    sign = -1 if net_sen < 0 else 1
    abs_net = abs(int(net_sen))
    distributed = 0
    out: list[tuple[str, str, int]] = []
    last_idx = len(group_weights) - 1
    for idx, (sec, lbl, _) in enumerate(group_weights):
        if idx == last_idx:
            share = abs_net - distributed
        else:
            share = (abs_net * clean_weights[idx]) // total_w
            distributed += share
        out.append((sec, lbl, sign * share))
    return out


def _classify_source(source_type: str) -> str:
    """Klasifikasikan source_type ke seksi arus kas."""
    if not source_type:
        return "operasional"
    st = source_type.lower()
    if st in INVESTASI_SOURCES:
        return "investasi"
    if st in PENDANAAN_SOURCES:
        return "pendanaan"
    # annual closing tidak masuk arus kas (sudah termasuk di retained earnings)
    if "closing" in st or "tutup_buku" in st:
        return "exclude"
    return "operasional"


def _label_source(source_type: str) -> str:
    """Label manusiawi untuk source_type."""
    labels = {
        "payment_in_header": "Penerimaan dari Pelanggan",
        "sales_payment": "Penerimaan dari Pelanggan",
        "payment_out_header": "Pembayaran ke Pemasok",
        "purchase_payment": "Pembayaran ke Pemasok",
        "payroll": "Pembayaran Gaji & Upah",
        "payroll_payment": "Pembayaran Gaji & Upah",
        "payroll_gaji": "Pembayaran Gaji Kantor",
        "payroll_upah": "Pembayaran Upah Lapangan",
        "payroll_weekly": "Pembayaran Gaji Mingguan",
        "upah_lapangan": "Pembayaran Upah Lapangan",
        "gaji_kantor": "Pembayaran Gaji Kantor",
        "gaji_mingguan": "Pembayaran Gaji Mingguan",
        "labor_payment": "Pembayaran Tenaga Kerja",
        "petty_cash": "Kas Kecil",
        "kas_kecil": "Kas Kecil",
        "petty_cash_replenishment": "Pengisian Kas Kecil",
        "petty_cash_usage": "Pengeluaran Kas Kecil",
        "kasbon": "Kasbon Karyawan",
        "kasbon_payment": "Pembayaran Kasbon",
        "kasbon_settlement": "Pertanggungjawaban Kasbon",
        "tax_payment": "Pembayaran Pajak",
        "tax_settlement": "Setor Pajak",
        "ppn_payment": "Pembayaran PPN",
        "pph_payment": "Pembayaran PPh",
        "kas_masuk": "Penerimaan Kas",
        "kas_keluar": "Pengeluaran Kas",
        "bank_transfer_internal": "Transfer Antar Rekening",
        "fixed_asset": "Aset Tetap",
        "fixed_asset_purchase": "Pembelian Aset Tetap",
        "fixed_asset_disposal": "Pelepasan Aset Tetap",
        "disposal": "Pelepasan Aset Tetap",
        "depreciation": "Penyusutan Aset Tetap",
        "inventory_adjustment": "Penyesuaian Persediaan",
        "stocktake": "Stock Opname Persediaan",
        "aset_tetap": "Aset Tetap",
        "loan_receipt": "Penerimaan Pinjaman",
        "loan_payment": "Pembayaran Pinjaman",
        "capital_injection": "Penerimaan Modal",
        "dividend_payment": "Pembayaran Dividen",
        "owner_withdrawal": "Penarikan Modal Pemilik",
    }
    return labels.get((source_type or "").lower(), f"Lain-Lain ({source_type or 'Jurnal Manual'})")


# ── FUNGSI UTAMA ──────────────────────────────────────────────────────────────

def cash_flow_statement(c, year: str, month: Optional[str], *, branch_id: int) -> dict:
    """
    Hitung Laporan Arus Kas menggunakan metode langsung berbasis GL.

    Returns dict dengan struktur:
    {
        "operasional": {"lines": [...], "total": Decimal},
        "investasi":   {"lines": [...], "total": Decimal},
        "pendanaan":   {"lines": [...], "total": Decimal},
        "saldo_kas_awal": Decimal,
        "kenaikan_kas_bersih": Decimal,
        "saldo_kas_akhir": Decimal,
        "akun_kas": [...],  # daftar COA kas/bank yang digunakan
        "periode_label": str,
        "is_verified": bool,  # True jika saldo_kas_akhir = saldo Neraca
    }
    """
    if month is not None:
        import calendar
        month_int = int(month)
        last_day = calendar.monthrange(int(year), month_int)[1]
        start_date = f"{year}-{month_int:02d}-01"
        end_date = f"{year}-{month_int:02d}-{last_day:02d}"
    else:
        start_date = f"{year}-01-01"
        end_date = f"{year}-12-31"

    # ── 1. Kumpulkan semua COA kas/setara kas ─────────────────────────────────
    kas_coas = _collect_kas_coa(c, branch_id)
    if not kas_coas:
        raise HTTPException(
            422,
            "Tidak ada akun Bank atau Kas yang terdaftar. "
            "Tambahkan rekening bank di menu Bank → Rekening terlebih dahulu."
        )

    coa_kode_list = [row["coa_kode"] for row in kas_coas]
    placeholders  = ",".join("?" * len(coa_kode_list))

    # ── 2. Saldo kas AWAL periode ─────────────────────────────────────────────
    # Saldo awal = saldo_awal tabel + semua mutasi dari awal tahun fiskal s/d start_date (excl)
    opening_sen = _calc_opening_kas(c, coa_kode_list, year, start_date, branch_id)

    # ── 3. Semua mutasi kas/bank pada periode (standar Historical Cut-Off & kebal annual_closing%) ──
    period_jf = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    rows_data = rows(c.execute(f"""
        SELECT
            jh.source_type,
            jh.kode   AS jh_kode,
            jh.tanggal,
            jh.keterangan,
            jl.coa_kode,
            c.nama    AS coa_nama,
            jl.debit,
            jl.kredit,
            jh.reversal_of_kode
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        JOIN coa c ON c.kode = jl.coa_kode
        WHERE jl.coa_kode IN ({placeholders})
          AND {period_jf.sql}
          AND jl.branch_id = ?
          AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
        ORDER BY jh.tanggal ASC, jh.kode ASC
    """, coa_kode_list + list(period_jf.params) + [branch_id]).fetchall())

    # ── 4. Klasifikasi ke tiga seksi ─────────────────────────────────────────
    sections = {
        "operasional": {},
        "investasi":   {},
        "pendanaan":   {},
    }

    total_kas_net_sen = 0
    rev_kodes = sorted({str(r["reversal_of_kode"]) for r in rows_data if r.get("reversal_of_kode")})
    orig_source_map: dict[str, str] = {}
    if rev_kodes:
        for chunk in iter_chunks(rev_kodes, 500):
            ph_rev = ",".join("?" * len(chunk))
            for orig_row in rows(
                c.execute(
                    f"SELECT kode, source_type FROM journal_header WHERE kode IN ({ph_rev}) AND branch_id = ?",
                    tuple(list(chunk) + [branch_id]),
                ).fetchall()
            ):
                if orig_row.get("kode") and orig_row.get("source_type"):
                    orig_source_map[orig_row["kode"]] = orig_row["source_type"]

    unique_jh_kodes = sorted({str(r["jh_kode"]) for r in rows_data if r.get("jh_kode")})
    counter_lines_by_jh: dict[str, list[dict]] = {}
    if unique_jh_kodes:
        for chunk in iter_chunks(unique_jh_kodes, 500):
            ph_jh = ",".join("?" * len(chunk))
            for cl in rows(
                c.execute(
                    f"""
                    SELECT jl.header_kode,
                           jl.coa_kode,
                           c.nama AS coa_nama,
                           COALESCE(c.anchor_1, cat.anchor_1, '') AS anchor_1,
                           jl.debit,
                           jl.kredit
                    FROM journal_lines jl
                    JOIN coa c ON c.kode = jl.coa_kode
                    LEFT JOIN coa_categories cat ON cat.id = c.category_id
                    WHERE jl.header_kode IN ({ph_jh})
                      AND jl.branch_id = ?
                      AND jl.coa_kode NOT IN ({placeholders})
                    """,
                    tuple(list(chunk) + [branch_id] + coa_kode_list),
                ).fetchall()
            ):
                counter_lines_by_jh.setdefault(cl["header_kode"], []).append(cl)

    for r in rows_data:
        st = (r["source_type"] or "").lower()
        rev_of = r.get("reversal_of_kode")
        orig_st_raw = orig_source_map.get(rev_of) if rev_of else None
        effective_st = orig_st_raw.lower() if orig_st_raw else st
        is_reversal = bool(rev_of)

        # Aturan 1: annual closing / tutup_buku dikecualikan
        if "closing" in effective_st or "tutup_buku" in effective_st:
            continue

        # Untuk akun normal_balance=D (aset): debit = masuk, kredit = keluar
        debit_sen  = int(r["debit"]  or 0)
        kredit_sen = int(r["kredit"] or 0)
        # Net dari sudut pandang kas: masuk positif, keluar negatif
        net_sen    = debit_sen - kredit_sen
        total_kas_net_sen += net_sen

        default_op_label = (
            f"Pembalikan: {_label_source(orig_st_raw.lower())}"
            if (is_reversal and orig_st_raw)
            else _label_source(st)
        )

        # Aturan 2: source_type eksplisit di INVESTASI_SOURCES atau PENDANAAN_SOURCES
        if effective_st in INVESTASI_SOURCES or effective_st in PENDANAAN_SOURCES:
            sec_exp = _classify_source(effective_st)
            lbl_exp = (
                f"Pembalikan: {_label_source(effective_st)}"
                if (is_reversal and orig_st_raw)
                else _label_source(effective_st)
            )
            allocs = [(sec_exp, lbl_exp, net_sen)]
        else:
            counter_lines = counter_lines_by_jh.get(r["jh_kode"], [])
            # Aturan 3: mutasi internal antar rekening kas/bank
            if not counter_lines:
                lbl_trf = "Pembalikan: Transfer Antar Rekening" if is_reversal else "Transfer Antar Rekening"
                allocs = [("operasional", lbl_trf, net_sen)]
            else:
                # Aturan 4: evaluasi taksonomi anchor_1 akun lawan non-kas (PSAK 2)
                grouped_weights: dict[tuple[str, str], int] = {}
                for cl in counter_lines:
                    sec_cl, lbl_cl = _classify_counter_anchor(cl.get("anchor_1") or "")
                    if sec_cl == "operasional":
                        eff_lbl = default_op_label
                    else:
                        eff_lbl = f"Pembalikan: {lbl_cl}" if is_reversal else lbl_cl
                    w = abs(int(cl.get("debit") or 0) - int(cl.get("kredit") or 0))
                    g_key = (sec_cl, eff_lbl)
                    grouped_weights[g_key] = grouped_weights.get(g_key, 0) + w

                group_list = [(sec_k, lbl_k, w_k) for (sec_k, lbl_k), w_k in grouped_weights.items()]
                allocs = _allocate_cash_sen_by_groups(net_sen, group_list)

        for sec, label, part_sen in allocs:
            if sec == "exclude":
                continue
            key = label
            if key not in sections[sec]:
                sections[sec][key] = {"label": label, "source_type": st, "total_sen": 0}
            sections[sec][key]["total_sen"] += part_sen

    # ── 5. Konversi ke Rupiah dan bentuk output ───────────────────────────────
    def _build_section_output(sec_dict: dict) -> dict:
        lines = []
        total = Decimal("0.00")
        for item in sec_dict.values():
            amount = from_sen(item["total_sen"])
            lines.append({
                "label":       item["label"],
                "source_type": item["source_type"],
                "jumlah":      amount,
            })
            total += amount
        # Urutkan: positif (kas masuk) dulu, lalu negatif (kas keluar)
        lines.sort(key=lambda x: float(x["jumlah"]), reverse=True)
        return {"lines": lines, "total": total}

    result_operasional = _build_section_output(sections["operasional"])
    result_investasi   = _build_section_output(sections["investasi"])
    result_pendanaan   = _build_section_output(sections["pendanaan"])

    kenaikan_kas     = from_sen(total_kas_net_sen)
    saldo_kas_awal   = from_sen(opening_sen)
    saldo_kas_akhir  = saldo_kas_awal + kenaikan_kas

    # ── 6. Verifikasi: saldo akhir harus cocok dengan saldo GL per end_date ──
    neraca_kas_sen = _calc_neraca_kas(c, coa_kode_list, year, end_date, branch_id)
    is_verified = (to_sen(saldo_kas_akhir) == neraca_kas_sen)

    bulan_label = f"Bulan {int(month)}" if month else "Tahunan"
    periode_label = f"{bulan_label} {year}"

    return {
        "operasional":        result_operasional,
        "investasi":          result_investasi,
        "pendanaan":          result_pendanaan,
        "saldo_kas_awal":     saldo_kas_awal,
        "kenaikan_kas_bersih": kenaikan_kas,
        "saldo_kas_akhir":    saldo_kas_akhir,
        "neraca_kas_akhir":   from_sen(neraca_kas_sen),
        "selisih_verifikasi": saldo_kas_akhir - from_sen(neraca_kas_sen),
        "is_verified":        is_verified,
        "akun_kas":           kas_coas,
        "periode_label":      periode_label,
        "start_date":         start_date,
        "end_date":           end_date,
    }


def _collect_kas_coa(c, branch_id: int) -> list:
    """
    Kumpulkan semua COA kas/setara kas secara BLIND (Zero-Semantic Model).
    Berdasarkan PSAK 2 / Arsitektur ERP Modern:
    1. Rekening Bank aktif dari bank_accounts (Master Korporat Universal).
    2. Akun kas fisik dari coa dengan anchor_1 = 'ROLE_CASH_PHYSICAL' dan is_active = 1.
    
    Guards Integritas Mutlak:
    Akun Kasbon/Uang Muka Karyawan bertaksonomi 'ROLE_ADVANCE_EMPLOYEE' (Piutang) 
    secara struktural DILARANG KERAS masuk ke dalam kas/setara kas, 
    bahkan jika disalahkonfigurasi di settings atau dinamai mengandung kata 'Kas'.
    """
    # 1. Rekening Bank Resmi (Master Korporat HQ)
    head_branch_id = get_head_branch_id(c)
    bank_coas = rows(c.execute("""
        SELECT ba.coa_kode, c.nama AS coa_nama, 'bank' AS tipe,
               ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
        FROM bank_accounts ba
        JOIN coa c ON c.kode = ba.coa_kode
        WHERE ba.is_active = 1
          AND ba.branch_id = ?
    """, (head_branch_id,)).fetchall())

    all_coas = {r["coa_kode"]: r for r in bank_coas}

    # 2. Kas Fisik Murni berdasarkan taksonomi struktural (anchor_1 = 'ROLE_CASH_PHYSICAL')
    kas_fisik_coas = rows(c.execute("""
        SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe,
               c.nama AS keterangan
        FROM coa c
        WHERE c.anchor_1 = 'ROLE_CASH_PHYSICAL' AND c.is_active = 1 AND c.is_leaf = 1
    """).fetchall())

    has_taxonomy = len(kas_fisik_coas) > 0
    for kf in kas_fisik_coas:
        if kf["coa_kode"] not in all_coas:
            all_coas[kf["coa_kode"]] = kf

    # 3. Fallback konfigurasi settings jika anchor_1 belum di-seed (backward-compatibility untuk tes/fixture unseeded)
    if not has_taxonomy:
        akun_kk = get_setting(c, "akun_kas_kecil", default=None)
        if akun_kk and akun_kk not in all_coas:
            c_row = row(c.execute(
                "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas_kecil' AS tipe, 'Kas Kecil' AS keterangan, c.anchor_1 "
                "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
                (akun_kk,)
            ).fetchone())
            # Guard: Tolak akun piutang/kasbon/advances
            a1 = (c_row.get("anchor_1") or "").strip() if c_row else ""
            if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
                all_coas[akun_kk] = {
                    "coa_kode": c_row["coa_kode"],
                    "coa_nama": c_row["coa_nama"],
                    "tipe": "kas_kecil",
                    "keterangan": c_row["keterangan"],
                }

        akun_kas = get_setting(c, "akun_kas", default=None)
        if akun_kas and akun_kas not in all_coas:
            c_row = row(c.execute(
                "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, 'Kas Utama' AS keterangan, c.anchor_1 "
                "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
                (akun_kas,)
            ).fetchone())
            a1 = (c_row.get("anchor_1") or "").strip() if c_row else ""
            if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
                all_coas[akun_kas] = {
                    "coa_kode": c_row["coa_kode"],
                    "coa_nama": c_row["coa_nama"],
                    "tipe": "kas",
                    "keterangan": c_row["keterangan"],
                }

    # 4. Fallback discovery jika database sepenuhnya kosong / master belum dikonfigurasi
    if not all_coas:
        fallback_coas = rows(c.execute("""
            SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, c.nama AS keterangan
            FROM coa c
            JOIN coa_categories cat ON cat.id = c.category_id
            WHERE c.is_active = 1 AND c.is_leaf = 1
              AND cat.report_type = 'BS'
              AND cat.normal_balance = 'D'
              AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_ADVANCE%'
              AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_RECEIVABLE%'
              AND (UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_CASH%' OR UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_BANK%')
        """).fetchall())
        for fc in fallback_coas:
            all_coas[fc["coa_kode"]] = fc

    return list(all_coas.values())


def _resolve_kas_saldo_awal_sen(c, coa_kode_list: list, year: str, branch_id: int) -> int:
    """Resolusi saldo_awal akun kas/bank secara deterministik tanpa double-counting
    apabila baris periode YYYY dan YYYY-01 sama-sama eksis (prioritas YYYY, fallback YYYY-01).
    """
    if not coa_kode_list:
        return 0
    ph = ",".join("?" * len(coa_kode_list))
    sa_row = c.execute(f"""
        SELECT COALESCE(SUM(
            COALESCE(sa_year.debit, sa_mon.debit, 0)
            - COALESCE(sa_year.kredit, sa_mon.kredit, 0)
        ), 0) AS net
        FROM coa
        LEFT JOIN saldo_awal sa_year
          ON sa_year.coa_kode = coa.kode AND sa_year.periode = ? AND sa_year.branch_id = ?
        LEFT JOIN saldo_awal sa_mon
          ON sa_mon.coa_kode = coa.kode AND sa_mon.periode = ? AND sa_mon.branch_id = ?
        WHERE coa.kode IN ({ph})
    """, [str(year), branch_id, f"{year}-01", branch_id] + coa_kode_list).fetchone()
    return int((sa_row["net"] if sa_row else 0) or 0)


def _calc_opening_kas(c, coa_kode_list: list, year: str, start_date: str, branch_id: int) -> int:
    """
    Hitung saldo kas AWAL periode dalam sen.
    = saldo_awal tahunan (jika ada) + mutasi dari 1 Jan s/d start_date (excl.)
    """
    ph = ",".join("?" * len(coa_kode_list))
    sa_sen = _resolve_kas_saldo_awal_sen(c, coa_kode_list, year, branch_id)

    year_start = f"{year}-01-01"
    prior_sen = 0
    if start_date > year_start:
        prior_jf = build_report_filter(
            "journal_header",
            branch_id=branch_id,
            start_date=year_start,
            end_date=start_date,
            alias="jh",
            end_exclusive=True,
        )
        prior_row = c.execute(f"""
            SELECT COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS net
            FROM journal_lines jl
            JOIN journal_header jh ON jh.kode = jl.header_kode
            WHERE jl.coa_kode IN ({ph})
              AND {prior_jf.sql}
              AND jl.branch_id = ?
              AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
        """, coa_kode_list + list(prior_jf.params) + [branch_id]).fetchone()
        prior_sen = int((prior_row["net"] if prior_row else 0) or 0)

    return sa_sen + prior_sen


def _calc_neraca_kas(c, coa_kode_list: list, year: str, end_date: str, branch_id: int) -> int:
    """Hitung saldo kas per end_date dari Neraca (untuk verifikasi)."""
    ph = ",".join("?" * len(coa_kode_list))
    sa_sen = _resolve_kas_saldo_awal_sen(c, coa_kode_list, year, branch_id)

    ytd_jf = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=f"{year}-01-01",
        end_date=end_date,
        alias="jh",
    )
    ytd_row = c.execute(f"""
        SELECT COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS net
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        WHERE jl.coa_kode IN ({ph})
          AND {ytd_jf.sql}
          AND jl.branch_id = ?
          AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
    """, coa_kode_list + list(ytd_jf.params) + [branch_id]).fetchone()
    ytd_sen = int((ytd_row["net"] if ytd_row else 0) or 0)

    return sa_sen + ytd_sen


# ── ENDPOINT ──────────────────────────────────────────────────────────────────

@router.get("/api/reports/arus-kas")
def rep_arus_kas(
    year:  Optional[str] = Query(None, description="Tahun (YYYY), default tahun berjalan"),
    month: Optional[str] = Query(None, description="Bulan (01-12), kosong = tahunan"),
):
    """
    Laporan Arus Kas — REP-04
    Metode: Langsung (Direct Method) berbasis mutasi GL akun kas/bank.
    """
    if not year:
        year = str(datetime.now().year)
    try:
        with db() as c:
            branch_id = get_current_branch_id(c)
            return cash_flow_statement(c, year, month or None, branch_id=branch_id)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        _log.exception("Laporan Arus Kas gagal: %s", exc)
        raise HTTPException(500, "Gagal menghasilkan laporan arus kas.") from exc
