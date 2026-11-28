# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# core/tax_helper.py — Tax calculation & journal generation helper
# ════════════════════════════════════════════════════════════════════════════════
# Domain: Tax WHT (Potongan Pajak), PPN, dan Pajak Tangguhan
# Strategy: BY FLAG — explicit nominal pajak + double-entry journal generation
# Data Contract: Semua nominal dalam sen (INTEGER), no REAL
# ════════════════════════════════════════════════════════════════════════════════

import json
import re
from typing import List, Dict, Any, Optional

from core.money import calc_tax_bp

# ── NPWP/NIK VALIDATION (LEGACY) ──────────────────────────────────────────────

_NPWP_PATTERNS = [
    re.compile(r'^\d{15}$'),                                  # 15 digit raw
    re.compile(r'^\d{2}\.\d{3}\.\d{3}\.\d{1}-\d{3}\.\d{3}$'), # 15 digit formatted
    re.compile(r'^\d{16}$'),                                  # 16 digit raw (NIK)
]

def is_valid_npwp(value: str) -> bool:
    """Return True jika value adalah format NPWP/NIK yang valid."""
    if not value or not value.strip():
        return True  # Kosong = valid (tidak wajib di helper ini)
    v = value.strip()
    return any(p.match(v) for p in _NPWP_PATTERNS)


# ── TAX CALCULATION (RC25 TAX FOUNDATION) ─────────────────────────────────────

def calculate_wht(nominal_sen: int, tarif_bp: int) -> int:
    """
    Menghitung nominal pajak (Withholding Tax / WHT) dalam sen dengan
    pembulatan ROUND_HALF_UP ke sen terdekat melalui `core.money.calc_tax_bp`.

    Args:
        nominal_sen (int): Dasar Pengenaan Pajak dalam sen (contoh: 10.000.000)
        tarif_bp (int): Tarif pajak dalam basis poin (contoh: 200 = 2%)

    Returns:
        int: Nominal pajak dalam sen (ROUND_HALF_UP)

    Contoh:
        calculate_wht(10000000, 200)   # 10M × 2% = 200.000 sen
        calculate_wht(5000000, 300)    # 5M × 3% = 150.000 sen
        calculate_wht(1000000, 1100)   # 1M × 11% = 110.000 sen
        calculate_wht(125, 200)        # 2.5 sen -> 3 sen (ROUND_HALF_UP)
    """
    if nominal_sen < 0 or tarif_bp < 0:
        raise ValueError("nominal_sen dan tarif_bp harus non-negative")

    return calc_tax_bp(nominal_sen, tarif_bp)


def calc_effective_bps(tax_sen: int, base_sen: int) -> int:
    """
    Hitung tarif pajak efektif (reverse-bps) dalam basis points dengan
    pembulatan ROUND_HALF_UP murni integer.
    """
    if base_sen <= 0 or tax_sen <= 0:
        return 0
    return (int(tax_sen) * 10000 + (int(base_sen) // 2)) // int(base_sen)


# ── JOURNAL GENERATION (DOUBLE-ENTRY) ─────────────────────────────────────────

def generate_tax_journal_lines(
    invoice_ref: str,
    vendor_nama: str,
    wht_nominal: int,
    tax_coa_kode: str,
    ap_coa_kode: str
) -> List[Dict[str, Any]]:
    """
    Menghasilkan baris jurnal double-entry untuk potongan pajak (WHT).

    Prinsip: Ketika vendor ditagih dengan potongan pajak, total hutang AP berkurang
    sebesar nominal pajak, dan sisanya menjadi Hutang Pajak yang akan disetor ke negara.

    Args:
        invoice_ref (str): Nomor invoice (contoh: "PI-2026-001")
        vendor_nama (str): Nama vendor (contoh: "PT. Akarya Jaya")
        wht_nominal (int): Nominal potongan pajak dalam sen
        tax_coa_kode (str): COA Hutang Pajak (contoh: "2-220-03" untuk PPh 23)
        ap_coa_kode (str): COA Hutang Usaha/AP (contoh: "2-200")

    Returns:
        List[Dict]: Dua baris jurnal (DEBIT + KREDIT) atau list kosong jika wht_nominal <= 0

    Journal Structure:
        [
            {
                "coa_kode": ap_coa_kode,
                "debit": wht_nominal,
                "kredit": 0,
                "keterangan": "Potongan WHT atas inv ... - ..."
            },
            {
                "coa_kode": tax_coa_kode,
                "debit": 0,
                "kredit": wht_nominal,
                "keterangan": "Hutang WHT atas inv ... - ..."
            }
        ]

    Balance Verification:
        Total Debit  = wht_nominal
        Total Kredit = wht_nominal
        → Always balanced ✓

    Integration Points:
        - Panggil dari service saat post purchase_invoice (line.wht_flag == 1)
        - Tambahkan hasil ke journal_lines sebelum INSERT ke database
        - Pastikan cost_center dicopass jika applicable

    Example Usage:
        lines = generate_tax_journal_lines(
            invoice_ref="PI-2026-001",
            vendor_nama="PT. Akarya Jaya",
            wht_nominal=200000,  # 2% dari 10M
            tax_coa_kode="2-220-03",
            ap_coa_kode="2-200"
        )
        # Hasil: 2 baris jurnal yang seimbang
    """
    if wht_nominal <= 0:
        return []

    return [
        # DEBIT: Mengurangi Hutang AP (karena sebagian ditahan sebagai pajak)
        {
            "coa_kode": ap_coa_kode,
            "debit": wht_nominal,
            "kredit": 0,
            "keterangan": f"Potongan WHT atas inv {invoice_ref} - {vendor_nama}"
        },
        # CREDIT: Menambah Hutang Pajak (Tax Payable) ke negara
        {
            "coa_kode": tax_coa_kode,
            "debit": 0,
            "kredit": wht_nominal,
            "keterangan": f"Hutang WHT atas inv {invoice_ref} - {vendor_nama}"
        }
    ]


def verify_journal_balance(lines: List[Dict[str, Any]]) -> bool:
    """
    Verifikasi bahwa baris jurnal sudah balance (total debit = total credit).

    Args:
        lines (List[Dict]): Daftar baris jurnal dengan key 'debit' dan 'credit'

    Returns:
        bool: True jika balance, False jika tidak

    Usage:
        assert verify_journal_balance(journal_lines), "Journal tidak balance!"
    """
    total_debit = sum(line.get("debit", 0) for line in lines)
    total_credit = sum(line.get("kredit", 0) for line in lines)
    return total_debit == total_credit


# ── TAX RATE LOOKUP (PREP FOR RC25) ───────────────────────────────────────────

# ── TAX LEDGER RECORDING (RC25 INTEGRATION) ───────────────────────────────────

def record_tax_ledger_entry(c, payload: Dict[str, Any], allow_offset: bool = False) -> int:
    """
    Mencatat transaksi ke dalam tax_ledger_entries untuk keperluan
    pelaporan e-SPT/e-Bupot terpisah dari Buku Besar riil.

    Args:
        c: Database cursor
        payload: Dictionary berisi:
            - no_dokumen (str)
            - modul_sumber (str)
            - partner_kode (str)
            - npwp_saat_transaksi (str)
            - dpp_sen (int)
            - tarif_bps (int)
            - tax_nominal_sen (int)
            - tax_jenis_kode (str)
            - branch_id (int, default current branch)
            - journal_kode / link_01 (str, optional)
            - link_02 (str, optional)
        allow_offset: bool, default False. Jika True, mengizinkan dpp_sen dan tax_nominal_sen bernilai negatif untuk pembalik/offset resmi.

    Returns:
        int: ID baris yang baru disisipkan.
    """
    from core.settings import get_current_branch_id
    branch_id_val = payload.get("branch_id")
    if not branch_id_val or branch_id_val == 0:
        branch_id_val = get_current_branch_id(c)
    link_01_val = payload.get("journal_kode") or payload.get("link_01") or None
    link_02_val = payload.get("link_02") or None

    dpp_sen = payload.get("dpp_sen", 0)
    tarif_bps = payload.get("tarif_bps", 0)
    tax_nominal_sen = payload.get("tax_nominal_sen", 0)

    if not allow_offset:
        if dpp_sen < 0 or tarif_bps < 0 or tax_nominal_sen < 0:
            raise ValueError("dpp_sen, tarif_bps, dan tax_nominal_sen tidak boleh negatif.")
    else:
        if tarif_bps < 0:
            raise ValueError("tarif_bps tidak boleh negatif.")

    sql = """
    INSERT INTO tax_ledger_entries (
        no_dokumen, modul_sumber, partner_kode, npwp_saat_transaksi,
        dpp_sen, tarif_bps, tax_nominal_sen, tax_jenis_kode, branch_id, link_01, link_02, created_by
    ) VALUES (
        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
    )
    """
    created_by_val = (payload.get("created_by") or "").strip() or "system"
    params = (
        payload.get("no_dokumen", ""),
        payload.get("modul_sumber", ""),
        payload.get("partner_kode", ""),
        payload.get("npwp_saat_transaksi", ""),
        dpp_sen,
        tarif_bps,
        tax_nominal_sen,
        payload.get("tax_jenis_kode", ""),
        branch_id_val,
        link_01_val,
        link_02_val,
        created_by_val,
    )
    return c.execute(sql + " RETURNING id", params).scalar()


# [OVERRIDE FROZEN FILE — TIKET T-07 K-10: Append-Only Non-Destructive Tax Ledger Reversal]
def reverse_tax_ledger_entries(
    c,
    *,
    modul_sumber_in: tuple[str, ...],
    branch_id: int,
    no_dokumen: Optional[str] = None,
    link_01: Optional[str] = None,
    reversal_ref: str = "",
    created_by: str = "",
) -> List[Dict[str, Any]]:
    """
    Membatalkan baris aktif pada `tax_ledger_entries` secara non-destructive
    dengan menyisipkan entri pembalik (append-only offset) tanpa DELETE FROM.
    """
    doc_val = no_dokumen.strip() if isinstance(no_dokumen, str) else no_dokumen
    link_val = link_01.strip() if isinstance(link_01, str) else link_01
    if not doc_val and not link_val:
        raise ValueError("Minimal salah satu dari 'no_dokumen' atau 'link_01' wajib diisi.")

    allowed_moduls = {str(m).strip() for m in modul_sumber_in if str(m).strip()}
    if not allowed_moduls:
        return []

    if doc_val and link_val:
        raw_rows = c.execute(
            "SELECT * FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND link_01 = ? AND branch_id = ? "
            "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
            "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
            "ORDER BY id ASC",
            (doc_val, link_val, branch_id),
        ).fetchall()
    elif doc_val:
        raw_rows = c.execute(
            "SELECT * FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND branch_id = ? "
            "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
            "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
            "ORDER BY id ASC",
            (doc_val, branch_id),
        ).fetchall()
    else:
        raw_rows = c.execute(
            "SELECT * FROM tax_ledger_entries "
            "WHERE link_01 = ? AND branch_id = ? "
            "AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' "
            "AND COALESCE(modul_sumber, '') NOT LIKE '%_void' "
            "ORDER BY id ASC",
            (link_val, branch_id),
        ).fetchall()

    matched_rows = [
        dict(r) for r in raw_rows if (dict(r).get("modul_sumber") or "") in allowed_moduls
    ]
    if not matched_rows:
        return []

    existing_rev_rows = c.execute(
        "SELECT link_02 FROM tax_ledger_entries "
        "WHERE branch_id = ? AND COALESCE(modul_sumber, '') LIKE '%_void'",
        (branch_id,),
    ).fetchall()
    already_reversed_ids = set()
    for rev_r in existing_rev_rows:
        raw_l2 = dict(rev_r).get("link_02")
        if raw_l2:
            try:
                parsed_l2 = json.loads(raw_l2) if isinstance(raw_l2, str) else raw_l2
                if isinstance(parsed_l2, dict) and parsed_l2.get("original_tax_entry_id") is not None:
                    already_reversed_ids.add(int(parsed_l2["original_tax_entry_id"]))
            except Exception:
                pass

    pending_rows = [te for te in matched_rows if te.get("id") not in already_reversed_ids]
    actor_val = (created_by or "").strip() or "system"

    for te in pending_rows:
        orig_doc = te.get("no_dokumen") or ""
        orig_modul = te.get("modul_sumber") or ""
        record_tax_ledger_entry(
            c,
            {
                "no_dokumen": f"REV-{orig_doc}",
                "modul_sumber": f"{orig_modul}_void",
                "partner_kode": te.get("partner_kode") or "",
                "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
                "dpp_sen": -int(te.get("dpp_sen") or 0),
                "tarif_bps": int(te.get("tarif_bps") or 0),
                "tax_nominal_sen": -int(te.get("tax_nominal_sen") or 0),
                "tax_jenis_kode": te.get("tax_jenis_kode") or "",
                "branch_id": te.get("branch_id") or branch_id,
                "link_01": reversal_ref or te.get("link_01"),
                "link_02": json.dumps({
                    "reversal_of_doc": orig_doc,
                    "original_tax_entry_id": te.get("id"),
                    "original_link_02": te.get("link_02"),
                }),
                "created_by": actor_val,
            },
            allow_offset=True,
        )

    return pending_rows
