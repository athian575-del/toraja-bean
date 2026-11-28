# ocr/alias_service.py
"""
Layanan Kamus Alias & Pencocokan Cerdas (Self-Learning History & Fuzzy Matching)
Menghubungkan teks nota mentah ke Master Data:
- inv_items (Inventaris / Barang Gudang / Toko)
- coa (Bagan Akun Biaya)
- rab_komponen (Analisa Harga Satuan / Anggaran Proyek)
"""

import re
import difflib
from typing import Optional, Dict, Any, List
from core import row, rows
from core.settings import resolve_inventory_item_coa


def clean_item_text(text: str) -> str:
    """
    Normalisasi teks nama item nota:
    1. Mengubah ke huruf kecil
    2. Menghapus tanda baca berlebih (!, @, #, $, %, dll)
    3. Merapikan spasi ganda
    Contoh: 'SMN 3 RODA @ 50KG!!' -> 'smn 3 roda 50kg'
    """
    if not text:
        return ""
    t = text.lower()
    # Ganti karakter selain alfanumerik dengan spasi
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    # Satukan spasi berlebih
    t = re.sub(r"\s+", " ", t).strip()
    return t


def lookup_alias(
    c,
    raw_text: str,
    branch_id: int = 0,
    vendor_kode: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Mencari pemetaan dari riwayat kamus alias (ocr_item_aliases).
    Prioritas:
    1. Cocok persis pada clean_item_text + vendor_kode spesifik
    2. Cocok persis pada clean_item_text global (vendor_kode NULL)
    """
    cleaned = clean_item_text(raw_text)
    if not cleaned:
        return None

    if vendor_kode and vendor_kode.strip():
        sql = """
            SELECT inv_item_kode, coa_kode, rab_komponen_kode, usage_count
            FROM ocr_item_aliases
            WHERE clean_item_text = ?
              AND (vendor_kode = ? OR vendor_kode IS NULL OR vendor_kode = '')
              AND (branch_id = ? OR branch_id = 0)
            ORDER BY (vendor_kode = ?) DESC, usage_count DESC, id DESC
            LIMIT 1
        """
        r = row(c.execute(sql, (cleaned, vendor_kode, branch_id, vendor_kode)).fetchone())
    else:
        sql = """
            SELECT inv_item_kode, coa_kode, rab_komponen_kode, usage_count
            FROM ocr_item_aliases
            WHERE clean_item_text = ?
              AND (branch_id = ? OR branch_id = 0)
            ORDER BY usage_count DESC, id DESC
            LIMIT 1
        """
        r = row(c.execute(sql, (cleaned, branch_id)).fetchone())

    return r if r else None


def fuzzy_match_inv_item(
    c,
    raw_text: str,
    branch_id: int = 0,
    threshold: float = 0.65
) -> Optional[Dict[str, Any]]:
    """
    Mencocokkan kemiripan teks nota dengan daftar barang inventaris aktif (inv_items).
    Digunakan sebagai fallback jika teks nota belum pernah dipetakan ke ocr_item_aliases.
    """
    cleaned = clean_item_text(raw_text)
    if not cleaned or len(cleaned) < 3:
        return None

    # Ambil seluruh master item inventaris aktif
    items = rows(c.execute(
        "SELECT kode, nama, category_kode, jenis, satuan, harga_beli_wa FROM inv_items WHERE is_active = 1"
    ).fetchall())

    if not items:
        return None

    best_match = None
    highest_score = 0.0

    for item in items:
        cleaned_item_name = clean_item_text(item["nama"])
        # 1. Exact substring check
        if cleaned in cleaned_item_name or cleaned_item_name in cleaned:
            score = 0.85
        else:
            score = difflib.SequenceMatcher(None, cleaned, cleaned_item_name).ratio()

        if score > highest_score and score >= threshold:
            highest_score = score
            best_match = item

    return best_match


def resolve_line_defaults(
    c,
    item_name: str,
    branch_id: int = 0,
    vendor_kode: Optional[str] = None,
    cost_center: Optional[str] = None
) -> Dict[str, Optional[str]]:
    """
    Resolusi bertahap untuk baris nota:
    Langkah 1: Cek Kamus Alias Riwayat
    Langkah 2: Cek Kemiripan Inventaris (Fuzzy Match)
    Langkah 3: Auto-Resolve COA HPP/Persediaan berdasarkan Kategori Barang
    """
    res = {
        "suggested_inv_item_kode": None,
        "suggested_rab_komponen_kode": None,
        "suggested_coa_kode": None,
        "suggested_cost_center": cost_center or None,
    }

    # Langkah 1: Kamus Alias
    alias = lookup_alias(c, item_name, branch_id, vendor_kode)
    if alias:
        res["suggested_inv_item_kode"] = alias.get("inv_item_kode")
        res["suggested_coa_kode"] = alias.get("coa_kode")
        res["suggested_rab_komponen_kode"] = alias.get("rab_komponen_kode")
        return res

    # Langkah 2: Fuzzy Match Inventaris
    inv_match = fuzzy_match_inv_item(c, item_name, branch_id)
    if inv_match:
        res["suggested_inv_item_kode"] = inv_match["kode"]
        cat_kode = inv_match.get("category_kode")
        if cat_kode:
            is_proyek = bool(cost_center and cost_center.strip())
            coa_target = resolve_inventory_item_coa(
                c, cat_kode, target="HPP" if is_proyek else "PERSEDIAAN"
            )
            if coa_target:
                res["suggested_coa_kode"] = coa_target

    return res


def record_alias_mapping(
    c,
    raw_item_text: str,
    inv_item_kode: Optional[str] = None,
    coa_kode: Optional[str] = None,
    rab_komponen_kode: Optional[str] = None,
    vendor_kode: Optional[str] = None,
    branch_id: int = 0,
    user: str = "system"
):
    """
    Menyimpan atau memperbarui riwayat pemetaan alias saat user mengoreksi / menyetujui draft.
    Secara bertahap membangun kamus mandiri sistem (self-learning).
    """
    cleaned = clean_item_text(raw_item_text)
    if not cleaned:
        return

    # Hanya rekam jika ada nilai master yang dipilih user
    if not (inv_item_kode or coa_kode or rab_komponen_kode):
        return

    vk = (vendor_kode or "").strip() or None

    existing = row(c.execute(
        """
        SELECT id, usage_count, inv_item_kode, coa_kode, rab_komponen_kode
        FROM ocr_item_aliases
        WHERE clean_item_text = ? AND (vendor_kode = ? OR (vendor_kode IS NULL AND ? IS NULL))
          AND branch_id = ?
        LIMIT 1
        """,
        (cleaned, vk, vk, branch_id)
    ).fetchone())

    if existing:
        c.execute(
            """
            UPDATE ocr_item_aliases
            SET usage_count = usage_count + 1,
                last_used_at = CURRENT_TIMESTAMP,
                inv_item_kode = COALESCE(?, inv_item_kode),
                coa_kode = COALESCE(?, coa_kode),
                rab_komponen_kode = COALESCE(?, rab_komponen_kode)
            WHERE id = ?
            """,
            (inv_item_kode, coa_kode, rab_komponen_kode, existing["id"])
        )
    else:
        c.execute(
            """
            INSERT INTO ocr_item_aliases (
                raw_item_text, clean_item_text, inv_item_kode, coa_kode,
                rab_komponen_kode, vendor_kode, usage_count, last_used_at,
                created_at, created_by, branch_id
            ) VALUES (?, ?, ?, ?, ?, ?, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, ?, ?)
            """,
            (
                raw_item_text, cleaned, inv_item_kode, coa_kode,
                rab_komponen_kode, vk, user, branch_id
            )
        )
