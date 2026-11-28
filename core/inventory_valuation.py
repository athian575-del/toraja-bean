# core/inventory_valuation.py — Inventory Valuation Service (F05)
# ─────────────────────────────────────────────────────────────────────────────
# Manages branch-level moving weighted average inventory valuation in integer cents
# (sen) backed by `inv_valuation_balances`.
# Prevents floating point errors and guarantees zero residual balance on stock depletion.
# ─────────────────────────────────────────────────────────────────────────────

import logging
import math
from typing import Optional, Dict, Any, List
from decimal import Decimal, ROUND_HALF_UP
import json
from fastapi import HTTPException
from core.db_adapter import row, rows
from core.money import to_sen, from_sen
from core.settings import (
    get_setting,
    require_setting,
    get_current_branch_id,
    resolve_inventory_item_accounts,
    resolve_inventory_item_coa,
    is_inventory_enabled,
)
from core.numbering import generate_kode
from core.time_helper import get_current_time_str
from core.journal_service import write_journal, JournalPayload, JournalLine
from core.enums import SystemModule
from core.utils import normalize_limit_offset

_log = logging.getLogger(__name__)


_QTY_QUANTIZE = Decimal("0.000001")


def _quantize_qty(val: Any) -> Decimal:
    """Kuantisasi kuantitas ke presisi kontrak schema (6 desimal) tanpa residu float."""
    if isinstance(val, bool):
        raise HTTPException(400, "Nilai quantity tidak boleh berupa boolean")
    try:
        d = Decimal(str(0 if val is None else val))
    except Exception:
        raise HTTPException(400, f"Nilai quantity tidak valid: {val}")
    if d.is_nan() or d.is_infinite():
        raise HTTPException(400, "Nilai quantity tidak boleh NaN atau Infinity")
    return d.quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)


def _to_decimal_qty(val: Any) -> Decimal:
    """Konversi quantity ke Decimal dengan validasi ketat."""
    if isinstance(val, bool):
        raise HTTPException(400, "Nilai quantity tidak boleh berupa boolean")
    try:
        d = Decimal(str(val))
    except Exception:
        raise HTTPException(400, f"Nilai quantity tidak valid: {val}")
    if d.is_nan() or d.is_infinite():
        raise HTTPException(400, "Nilai quantity tidak boleh NaN atau Infinity")
    if d <= 0:
        raise HTTPException(400, f"Quantity harus lebih besar dari 0. Diterima: {val}")
    if d.as_tuple().exponent < -6:
        raise HTTPException(400, f"Quantity melebihi presisi kontrak schema (maksimal 6 desimal). Diterima: {val}")
    return d


def _to_signed_decimal_delta(val: Any) -> Decimal:
    """Konversi delta quantity bertanda (+/-) ke Decimal tervalidasi (maksimal 6 desimal, non-zero)."""
    if isinstance(val, bool):
        raise HTTPException(400, "Nilai delta quantity tidak boleh berupa boolean")
    try:
        d = Decimal(str(val))
    except Exception:
        raise HTTPException(400, f"Nilai delta quantity tidak valid: {val}")
    if d.is_nan() or d.is_infinite():
        raise HTTPException(400, "Nilai delta quantity tidak boleh NaN atau Infinity")
    if d == 0:
        raise HTTPException(400, "Delta quantity tidak boleh bernilai 0")
    if d.as_tuple().exponent < -6:
        raise HTTPException(400, f"Quantity melebihi presisi kontrak schema (maksimal 6 desimal). Diterima: {val}")
    return d.quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)


def _round_half_up_sen(d: Decimal) -> int:
    """Pembulatan standard akuntansi ROUND_HALF_UP ke sen integer terdekat."""
    return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _require_money_sen(val: Any, label: str = "Nilai uang") -> int:
    """Validasi ketat nilai uang dalam sen: wajib int; bool ditolak; float ditolak."""
    if isinstance(val, bool):
        raise HTTPException(400, f"{label} tidak boleh berupa boolean")
    if isinstance(val, int):
        return val
    if isinstance(val, Decimal):
        if val != int(val):
            raise HTTPException(400, f"{label} harus integer sen. Diterima: {val}")
        return int(val)
    raise HTTPException(400, f"{label} harus berupa integer sen. Diterima: {val!r}")


def _display_wa(v_sen: int, qty_dec: Decimal) -> int:
    """Unit cost rata-rata (display only) — ROUND_HALF_UP, tanpa float/built-in round."""
    if qty_dec <= 0:
        return 0
    return _round_half_up_sen(Decimal(v_sen) / qty_dec)


def get_valuation_unit_cost_sen(c, item_kode: str, branch_id: int) -> int:
    """Biaya satuan tampilan dari valuasi per item–branch (legacy display only).
    Bukan sumber nilai akuntansi. 0 bila qty <= 0."""
    v = row(c.execute(
        "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
        "WHERE inv_item_kode = ? AND branch_id = ?",
        (item_kode, branch_id)
    ).fetchone())
    if not v:
        return 0
    return _display_wa(int(v["inventory_value_sen"]), Decimal(str(v["qty_on_hand"])))


def get_branch_valuation(c, item_kode: str, branch_id: int) -> tuple:
    """Mengembalikan (qty_on_hand Decimal, inventory_value_sen int) untuk item–branch."""
    v = row(c.execute(
        "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
        "WHERE inv_item_kode = ? AND branch_id = ?",
        (item_kode, branch_id)
    ).fetchone())
    if not v:
        return Decimal('0'), 0
    return Decimal(str(v["qty_on_hand"])), int(v["inventory_value_sen"])


def is_jasa_item(c, item_kode: str) -> bool:
    """Cek apakah item merupakan tipe JASA (bypass mutasi dan valuasi persediaan)."""
    it = row(c.execute("SELECT jenis FROM inv_items WHERE kode = ?", (item_kode,)).fetchone())
    return bool(it and it.get("jenis") == "JASA")


def get_or_create_valuation(c, item_kode: str, branch_id: int) -> dict:
    """
    Mengambil atau menginisialisasi baris valuasi persediaan per cabang.
    """
    rec = row(c.execute(
        "SELECT inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version "
        "FROM inv_valuation_balances WHERE inv_item_kode = ? AND branch_id = ?",
        (item_kode, branch_id)
    ).fetchone())
    if not rec:
        c.execute(
            "INSERT INTO inv_valuation_balances "
            "(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version) "
            "VALUES (?, ?, 0, 0, 1) "
            "ON CONFLICT(inv_item_kode, branch_id) DO NOTHING",
            (item_kode, branch_id)
        )
        rec = row(c.execute(
            "SELECT inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version "
            "FROM inv_valuation_balances WHERE inv_item_kode = ? AND branch_id = ?",
            (item_kode, branch_id)
        ).fetchone())
    return rec


def assert_valuation_invariant(c, item_kode: str, branch_id: int):
    """
    Menegakkan invariant valuasi persediaan:
    1. inventory_value_sen >= 0
    2. qty_on_hand >= 0
    3. qty_on_hand == 0 => inventory_value_sen == 0 (zero residual on depletion)
    """
    v = row(c.execute(
        "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
        "WHERE inv_item_kode = ? AND branch_id = ?",
        (item_kode, branch_id)
    ).fetchone())
    if not v:
        return

    qty = Decimal(str(v["qty_on_hand"]))
    val_sen = _require_money_sen(v["inventory_value_sen"], "inventory_value_sen")

    if val_sen < 0:
        raise HTTPException(400, f"Invariant Violation: Nilai persediaan negatif ({val_sen} sen) untuk item '{item_kode}' di branch {branch_id}")
    if qty < 0:
        raise HTTPException(400, f"Invariant Violation: Kuantitas persediaan negatif ({qty}) untuk item '{item_kode}' di branch {branch_id}")
    if qty == 0 and val_sen != 0:
        raise HTTPException(400, f"Invariant Violation: Saldo residual ({val_sen} sen) tertinggal saat kuantitas 0 untuk item '{item_kode}' di branch {branch_id}")


def receive_value(c, item_kode: str, branch_id: int, qty: Any, total_value_sen: int,
                  source_type: Optional[str] = None, source_kode: Optional[str] = None,
                  source_line_id: Optional[int] = None, actor: str = 'system') -> dict:
    """
    Memproses penerimaan nilai perolehan persediaan (IN).
    Formula:
        q1 = q0 + qin
        v1 = v0 + vin
    """
    if is_jasa_item(c, item_kode):
        return {
            "item_kode": item_kode,
            "branch_id": branch_id,
            "qty_added": 0.0,
            "cost_added_sen": 0,
            "new_qty": 0.0,
            "new_value_sen": 0,
            "is_jasa": True
        }

    q_in = _to_decimal_qty(qty)
    v_in = _require_money_sen(total_value_sen, "Total value penerimaan")
    if v_in < 0:
        raise HTTPException(400, f"Total value penerimaan tidak boleh negatif. Diterima: {v_in}")

    c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
    val = get_or_create_valuation(c, item_kode, branch_id)
    
    q0 = _quantize_qty(val["qty_on_hand"])
    v0 = int(val["inventory_value_sen"])
    cur_ver = int(val["version"])

    q1 = (q0 + q_in).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
    v1 = v0 + v_in

    new_qty_float = float(q1)

    c.execute(
        "UPDATE inv_valuation_balances SET "
        "qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
        "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
        (new_qty_float, v1, item_kode, branch_id, cur_ver)
    )
    if c.rowcount == 0:
        raise HTTPException(409, f"Konflik konkurensi valuasi persediaan untuk item '{item_kode}' di branch {branch_id}")

    if new_qty_float > 0:
        display_wa = _display_wa(v1, q1)
        c.execute(
            "UPDATE inv_items SET harga_beli_wa = ?, updated_at = CURRENT_TIMESTAMP WHERE kode = ?",
            (display_wa, item_kode)
        )

    assert_valuation_invariant(c, item_kode, branch_id)

    return {
        "item_kode": item_kode,
        "branch_id": branch_id,
        "qty_added": float(q_in),
        "cost_added_sen": v_in,
        "new_qty": new_qty_float,
        "new_value_sen": v1,
        "is_jasa": False
    }


def issue_value(c, item_kode: str, branch_id: int, qty: Any,
                source_type: Optional[str] = None, source_kode: Optional[str] = None,
                source_line_id: Optional[int] = None, actor: str = 'system') -> int:
    """
    Memproses pengeluaran nilai persediaan (OUT) dan menghasilkan issued_value_sen (COGS integer sen).
    Formula:
        1. Jika qout > q0 -> Tolak (Insufficient Inventory)
        2. Jika qout == q0 -> issued_value_sen = v0 (Full drain, no residual!)
        3. Selain itu -> issued_value_sen = ROUND_HALF_UP(v0 * qout / q0)
    """
    if is_jasa_item(c, item_kode):
        return 0

    q_out = _to_decimal_qty(qty)

    c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
    val = get_or_create_valuation(c, item_kode, branch_id)
    
    q0 = _quantize_qty(val["qty_on_hand"])
    v0 = int(val["inventory_value_sen"])
    cur_ver = int(val["version"])

    if q_out > q0:
        raise HTTPException(
            409,
            f"Stok persediaan tidak mencukupi untuk item '{item_kode}' di cabang {branch_id}. "
            f"Tersedia: {q0}, Diminta: {q_out}"
        )

    if q_out == q0:
        # Full drain exact: habiskan saldo sen hingga 0 murni
        issued_value_sen = v0
        q1 = Decimal('0')
        v1 = 0
    else:
        # Formula murni §8.4 — tanpa clamp
        issued_val_dec = (Decimal(v0) * q_out) / q0
        issued_value_sen = _round_half_up_sen(issued_val_dec)
        v1 = v0 - issued_value_sen
        q1 = (q0 - q_out).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)

    new_qty_float = float(q1)

    c.execute(
        "UPDATE inv_valuation_balances SET "
        "qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
        "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
        (new_qty_float, v1, item_kode, branch_id, cur_ver)
    )
    if c.rowcount == 0:
        raise HTTPException(409, f"Konflik konkurensi valuasi persediaan untuk item '{item_kode}' di branch {branch_id}")

    # [FIX-AUDIT] Nilai WA per cabang dipertahankan murni di inv_valuation_balances, jangan cemari tabel master global.

    assert_valuation_invariant(c, item_kode, branch_id)
    return issued_value_sen


def reverse_movement_value(c, original_movement_kode: str, actor: str = 'system'):
    """
    Membalikkan (reversal) pergerakan nilai persediaan sesuai dokumen movement historis asli.
    - Reversal IN: Mengeluarkan exact original receipt value.
    - Reversal OUT: Mengembalikan exact original issue value.
    """
    mv = row(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (original_movement_kode,)).fetchone())
    if not mv:
        raise HTTPException(404, f"Movement '{original_movement_kode}' tidak ditemukan")
    
    branch_id = mv["branch_id"]
    jenis = mv["jenis"]
    lines = rows(c.execute("SELECT * FROM inv_movement_lines WHERE header_kode = ?", (original_movement_kode,)).fetchall())

    for ln in lines:
        item_kode = ln["inv_item_kode"]
        if is_jasa_item(c, item_kode):
            continue
        
        c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
        val = get_or_create_valuation(c, item_kode, branch_id)
        q0 = _quantize_qty(val["qty_on_hand"])
        v0 = int(val["inventory_value_sen"])
        cur_ver = int(val["version"])

        line_qty = _quantize_qty(ln["qty"])
        line_val = int(ln["total"])

        if jenis in ("IN", "ADJ+"):
            # Membatalkan receipt -> kurangi exact line_qty dan line_val (tanpa clamp)
            q1 = (q0 - line_qty).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
            v1 = v0 - line_val
            if q1 < 0:
                raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo kuantitas negatif untuk item '{item_kode}' (exact reversal ditolak)")
            if v1 < 0:
                raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo nilai persediaan negatif untuk item '{item_kode}' (exact reversal ditolak, total asli {line_val} sen)")
        elif jenis in ("OUT", "ADJ-"):
            # Membatalkan issue -> kembalikan exact line_qty dan line_val
            q1 = (q0 + line_qty).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
            v1 = v0 + line_val
        elif jenis == "TRANSFER":
            # Transfer antar lokasi dalam cabang yang sama tidak mengubah saldo valuasi cabang
            continue
        else:
            continue

        new_qty_float = float(q1)
        c.execute(
            "UPDATE inv_valuation_balances SET "
            "qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
            "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
            (new_qty_float, v1, item_kode, branch_id, cur_ver)
        )
        if c.rowcount == 0:
            raise HTTPException(409, f"Konflik konkurensi saat reversal valuasi persediaan item '{item_kode}'")

        display_wa = _display_wa(v1, q1)
        c.execute(
            "UPDATE inv_items SET harga_beli_wa = ?, updated_at = CURRENT_TIMESTAMP WHERE kode = ?",
            (display_wa, item_kode)
        )
        assert_valuation_invariant(c, item_kode, branch_id)


# ── COMPATIBILITY WRAPPERS ───────────────────────────────────────────────────

def apply_receipt(c, item_kode: str, branch_id: int, qty: float, total_cost_sen: int) -> dict:
    """Wrapper untuk backward compatibility dengan receive_value."""
    res = receive_value(c, item_kode, branch_id, qty, total_cost_sen)
    if res.get("is_jasa"):
        return {
            **res,
            "qty_on_hand": 0.0,
            "inventory_value_sen": 0,
            "moving_avg_cost_sen": 0
        }
    new_qty = res["new_qty"]
    new_val = res["new_value_sen"]
    avg_cost = _display_wa(int(new_val), Decimal(str(new_qty))) if new_qty > 0 else 0
    return {
        **res,
        "qty_on_hand": new_qty,
        "inventory_value_sen": new_val,
        "moving_avg_cost_sen": avg_cost
    }


def apply_issue(c, item_kode: str, branch_id: int, qty: float) -> dict:
    """Wrapper untuk backward compatibility dengan issue_value."""
    val_sen = issue_value(c, item_kode, branch_id, qty)
    val = get_or_create_valuation(c, item_kode, branch_id)
    return {
        "item_kode": item_kode,
        "branch_id": branch_id,
        "qty_issued": float(qty),
        "cogs_sen": val_sen,
        "new_qty": float(val["qty_on_hand"]),
        "new_value_sen": int(val["inventory_value_sen"]),
        "is_jasa": is_jasa_item(c, item_kode)
    }


def reconcile_valuation_balances(c, branch_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Rekonsiliasi F05 — REPORT-ONLY (tanpa menulis saldo/jurnal), §8.11."""
    discrepancies: List[Dict[str, Any]] = []
    valuation_filter = ""
    stock_filter = ""
    movement_filter = ""
    gl_filter = ""
    union_params: list = []
    single_params: list = []
    if branch_id is not None:
        valuation_filter = " AND v.branch_id = ?"
        stock_filter = " AND s.branch_id = ?"
        movement_filter = " AND ml.branch_id = ?"
        gl_filter = " AND v.branch_id = ?"
        union_params = [branch_id, branch_id]
        single_params = [branch_id]

    stock_qty = {}
    val_qty = {}
    val_value = {}

    def _add(kind, item_kode, b_id, **extra):
        discrepancies.append({
            "kind": kind, "item_kode": item_kode, "branch_id": b_id, **extra
        })

    for i in c.execute(f"""
        SELECT 'valuation' AS side, inv_item_kode, branch_id,
               qty_on_hand, inventory_value_sen
          FROM inv_valuation_balances
         WHERE 1 = 1 {valuation_filter.replace('v.', '')}
        UNION ALL
        SELECT 'stock' AS side, inv_item_kode, branch_id,
               SUM(stok_qty) AS qty_on_hand, 0 AS inventory_value_sen
          FROM inv_stock_balances
         WHERE 1 = 1 {stock_filter.replace('s.', '')}
         GROUP BY inv_item_kode, branch_id
    """, union_params).fetchall():
        key = (str(i["inv_item_kode"]), int(i["branch_id"]))
        if str(i["side"]) == "stock":
            stock_qty[key] = _quantize_qty(i["qty_on_hand"] or 0)
        else:
            val_qty[key] = _quantize_qty(i["qty_on_hand"] or 0)
            val_value[key] = int(i["inventory_value_sen"] or 0)

    for key in sorted(set(stock_qty) | set(val_qty), key=lambda t: (t[1], t[0])):
        it, b_id = key
        if key not in val_qty:
            _add("STOCK_ONLY_NO_VALUATION", it, b_id,
                 message="stok fisik tanpa valuasi", stock_qty=float(stock_qty[key]))
            continue
        vq = val_qty[key]
        vv = val_value[key]
        if key not in stock_qty:
            _add("VALUATION_ONLY_NO_STOCK", it, b_id,
                 message="valuasi tanpa stok fisik", val_qty=float(vq), inventory_value_sen=vv)
            continue
        sq = stock_qty[key]
        if sq != vq:
            _add("STOCK_VALUATION_QTY_MISMATCH", it, b_id,
                 message="agregat stok != qty valuasi", val_qty=float(vq),
                 stock_qty=float(sq), diff=float(sq - vq), inventory_value_sen=vv)
        if sq < 0:
            _add("NEGATIVE_STOCK", it, b_id,
                 message="agregat stok negatif", stock_qty=float(sq), inventory_value_sen=vv)
        if vq < 0:
            _add("NEGATIVE_VALUATION_QTY", it, b_id,
                 message="qty valuasi negatif", val_qty=float(vq), inventory_value_sen=vv)
        if vv < 0:
            _add("NEGATIVE_INVENTORY_VALUE", it, b_id,
                 message="nilai persediaan negatif", inventory_value_sen=vv, val_qty=float(vq))
        if vq == 0 and vv != 0:
            _add("ZERO_QTY_RESIDUAL_VALUE", it, b_id,
                 message="qty 0 dengan sisa nilai", inventory_value_sen=vv, val_qty=float(vq))
    for r in c.execute(f"""
            SELECT inv_item_kode, location_kode, branch_id, stok_qty
              FROM inv_stock_balances s
             WHERE stok_qty < 0 {stock_filter}
        """, single_params).fetchall():
        _add("NEGATIVE_STOCK_LOCATION", str(r["inv_item_kode"]), int(r["branch_id"]),
             location_kode=str(r["location_kode"]), stock_qty=float(r["stok_qty"]))

    for i in c.execute(f"""
        SELECT ml.inv_item_kode, ml.branch_id,
               SUM(CASE WHEN mv.jenis IN ('IN','ADJ+') THEN ml.total ELSE -ml.total END) AS cum_sen
          FROM inv_movement_lines ml
          JOIN inv_movements mv ON mv.kode = ml.header_kode
         WHERE mv.status = 'POSTED'
           AND mv.jenis IN ('IN','ADJ+','OUT','ADJ-')
           {movement_filter}
         GROUP BY ml.inv_item_kode, ml.branch_id
    """, single_params).fetchall():
        key = (str(i["inv_item_kode"]), int(i["branch_id"]))
        cum = int(i["cum_sen"] or 0)
        if key in val_value and cum != val_value[key]:
            _add("MOVEMENT_CUMULATIVE_MISMATCH", key[0], key[1],
                 message="kumulatif nilai movement non-void != valuasi",
                 cumulative_movement_sen=cum, inventory_value_sen=val_value[key])
        elif key not in val_value and cum != 0:
            _add("MOVEMENT_CUMULATIVE_WITHOUT_VALUATION", key[0], key[1],
                 message="riwayat movement bernilai tanpa valuasi",
                 cumulative_movement_sen=cum)

    for i in c.execute(f"""
        SELECT v.branch_id, cat.coa_persediaan_kode, SUM(v.inventory_value_sen) AS val_sen
          FROM inv_valuation_balances v
          JOIN inv_items it ON it.kode = v.inv_item_kode
          LEFT JOIN inv_categories cat ON cat.kode = it.category_kode
         WHERE cat.coa_persediaan_kode IS NOT NULL
           AND cat.coa_persediaan_kode <> ''
           {gl_filter}
         GROUP BY v.branch_id, cat.coa_persediaan_kode
    """, single_params).fetchall():
        b_id = int(i["branch_id"])
        coa = str(i["coa_persediaan_kode"])
        val_sen = int(i["val_sen"] or 0)
        gl = c.execute(
            """SELECT COALESCE(SUM(jl.debit) - SUM(jl.kredit), 0) AS gl_sen
                 FROM journal_lines jl
                 JOIN journal_header jh ON jh.kode = jl.header_kode
                WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.is_void = 0
                  AND COALESCE(jh.void_at,'') = '' AND COALESCE(jh.reversal_of_kode,'') = ''
             """, (coa, b_id)
        ).fetchone()
        gl_val = int((gl or {}).get("gl_sen") or 0) if gl else 0
        if val_sen != gl_val:
            _add("VALUATION_VS_GL_MISMATCH", coa, b_id,
                 message="valuasi per COA != saldo GL per branch",
                 coa_kode=coa, inventory_value_sen=val_sen, gl_saldo_sen=gl_val)

    return discrepancies


def inventory_stock_value_rows(
    c, branch_id: int, location_kode: Optional[str] = None, limit: int = 2000, offset: int = 0
) -> List[Dict[str, Any]]:
    """Nilai persediaan resmi; saldo cabang exact, scope lokasi dialokasikan dari WA cabang."""
    eff_limit, eff_offset = normalize_limit_offset(limit, offset, default_limit=2000, max_limit=5000)
    location_join_filter = ""
    params: list = [branch_id]
    if location_kode:
        location_join_filter = " AND s.location_kode = ?"
        params.append(location_kode)
    params.append(branch_id)

    records = rows(c.execute(f"""
        SELECT i.kode, i.nama, i.satuan, i.category_kode,
               COALESCE(SUM(s.stok_qty), 0) AS scoped_qty,
               COALESCE(v.qty_on_hand, 0) AS branch_qty,
               COALESCE(v.inventory_value_sen, 0) AS branch_value_sen
          FROM inv_items i
          LEFT JOIN inv_stock_balances s
            ON s.inv_item_kode = i.kode
           AND s.branch_id = ? {location_join_filter}
          LEFT JOIN inv_valuation_balances v
            ON v.inv_item_kode = i.kode
           AND v.branch_id = ?
         WHERE i.is_active = 1
         GROUP BY i.kode, i.nama, i.satuan, i.category_kode,
                  v.qty_on_hand, v.inventory_value_sen
         ORDER BY i.category_kode, i.kode
         LIMIT ? OFFSET ?
    """, params + [eff_limit, eff_offset]).fetchall())

    result: List[Dict[str, Any]] = []
    for record in records:
        scoped_qty = Decimal(str(record["scoped_qty"] or 0))
        branch_qty = Decimal(str(record["branch_qty"] or 0))
        branch_value_sen = int(record["branch_value_sen"] or 0)
        display_wa_sen = _display_wa(branch_value_sen, branch_qty)
        if location_kode:
            scoped_value_sen = (
                _round_half_up_sen(Decimal(branch_value_sen) * scoped_qty / branch_qty)
                if branch_qty > 0 and scoped_qty > 0 else 0
            )
        else:
            scoped_value_sen = branch_value_sen
        result.append({
            "kode": record["kode"],
            "nama": record["nama"],
            "satuan": record["satuan"],
            "category_kode": record["category_kode"],
            "total_qty": float(scoped_qty),
            "harga_beli_wa": display_wa_sen,
            "total_value": scoped_value_sen,
        })
    return result


def inventory_stock_card(c, item_kode: str, branch_id: int,
                         location_kode: Optional[str] = None,
                         from_date: Optional[str] = None,
                         to_date: Optional[str] = None,
                         limit: int = 500,
                         offset: int = 0) -> Dict[str, Any]:
    """Kartu stok deterministik berdasarkan schema movement resmi, termasuk transfer lokasi."""
    if from_date and to_date and from_date > to_date:
        raise ValueError("from_date tidak boleh setelah to_date")

    from core.utils import normalize_limit_offset
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)

    def _calc_delta(movement: dict) -> tuple[Optional[Decimal], str, str]:
        jenis = str(movement["jenis"] or "").upper()
        qty = Decimal(str(movement["qty"] or 0))
        origin = movement.get("line_location_kode") or movement.get("header_location_kode")
        effective_type = jenis

        if jenis == "TRANSFER":
            target = None
            if movement.get("link_01"):
                try:
                    target = json.loads(movement["link_01"]).get("target_location_kode")
                except (TypeError, ValueError, AttributeError) as exc:
                    _log.warning("Gagal parsing metadata link_01 mutasi %s: %s", movement.get("kode"), exc)
                    target = None
            if location_kode is None:
                delta = Decimal("0")
            elif location_kode == origin:
                delta = -qty
                effective_type = "TRANSFER_OUT"
            elif location_kode == target:
                delta = qty
                effective_type = "TRANSFER_IN"
            else:
                return None, effective_type, origin
        else:
            if location_kode is not None and origin != location_kode:
                return None, effective_type, origin
            if jenis in ("IN", "ADJ+"):
                delta = qty
            elif jenis in ("OUT", "ADJ-"):
                delta = -qty
            else:
                raise ValueError(f"Jenis movement inventory tidak dikenal: {jenis}")
        return delta, effective_type, origin

    base_select = """
        SELECT m.tgl_transaksi AS tanggal, m.kode,
               m.ref_dokumen AS referensi, m.jenis,
               m.created_at, m.location_kode AS header_location_kode,
               m.link_01, ml.id AS line_id, ml.qty,
               ml.keterangan, ml.location_kode AS line_location_kode
          FROM inv_movement_lines ml
          JOIN inv_movements m ON m.kode = ml.header_kode
         WHERE m.branch_id = ?
           AND ml.branch_id = ?
           AND ml.inv_item_kode = ?
           AND UPPER(m.status) = 'POSTED'
    """
    base_params: list = [branch_id, branch_id, item_kode]
    if to_date:
        base_select += " AND m.tgl_transaksi <= ?"
        base_params.append(to_date)

    opening_qty = Decimal("0")
    running_qty = Decimal("0")
    movements: List[Dict[str, Any]] = []
    has_more = False

    if location_kode is None:
        if from_date:
            open_q = """
                SELECT UPPER(m.jenis) AS jenis, ml.qty
                  FROM inv_movement_lines ml
                  JOIN inv_movements m ON m.kode = ml.header_kode
                 WHERE m.branch_id = ?
                   AND ml.branch_id = ?
                   AND ml.inv_item_kode = ?
                   AND UPPER(m.status) = 'POSTED'
                   AND m.tgl_transaksi < ?
            """
            open_params: list = [branch_id, branch_id, item_kode, from_date]
            if to_date:
                open_q += " AND m.tgl_transaksi <= ?"
                open_params.append(to_date)
            for mr in rows(c.execute(open_q, open_params).fetchall()):
                j = str(mr["jenis"] or "").upper()
                q = Decimal(str(mr["qty"] or 0))
                if j in ("IN", "ADJ+"):
                    opening_qty += q
                elif j in ("OUT", "ADJ-"):
                    opening_qty -= q
                elif j != "TRANSFER":
                    raise ValueError(f"Jenis movement inventory tidak dikenal: {j}")

        running_qty = opening_qty
        range_sql = base_select
        range_params = list(base_params)
        if from_date:
            range_sql += " AND m.tgl_transaksi >= ?"
            range_params.append(from_date)
        range_sql += " ORDER BY m.tgl_transaksi, m.created_at, m.kode, ml.id"

        if offset > 0:
            prior_q = range_sql + " LIMIT ?"
            for mr in rows(c.execute(prior_q, range_params + [offset]).fetchall()):
                delta, _, _ = _calc_delta(mr)
                if delta is not None:
                    running_qty += delta

        paged_q = range_sql + " LIMIT ? OFFSET ?"
        fetched = rows(c.execute(paged_q, range_params + [limit + 1, offset]).fetchall())
        if len(fetched) > limit:
            has_more = True
            fetched = fetched[:limit]

        for movement in fetched:
            delta, effective_type, origin = _calc_delta(movement)
            if delta is None:
                continue
            qty = Decimal(str(movement["qty"] or 0))
            running_qty += delta
            movements.append({
                "tanggal": movement["tanggal"],
                "kode": movement["kode"],
                "referensi": movement.get("referensi"),
                "tipe_mutasi": effective_type,
                "qty": float(qty),
                "qty_delta": float(delta),
                "keterangan": movement.get("keterangan"),
                "location_kode": origin,
                "running_balance": float(running_qty),
            })
    else:
        full_q = base_select + " ORDER BY m.tgl_transaksi, m.created_at, m.kode, ml.id"
        matched_idx = 0
        running_initialized = False
        for movement in rows(c.execute(full_q, base_params).fetchall()):
            delta, effective_type, origin = _calc_delta(movement)
            if delta is None:
                continue
            if from_date and movement["tanggal"] < from_date:
                opening_qty += delta
                continue
            if not running_initialized:
                running_qty = opening_qty
                running_initialized = True
            if matched_idx < offset:
                running_qty += delta
                matched_idx += 1
                continue
            if len(movements) >= limit:
                has_more = True
                break
            qty = Decimal(str(movement["qty"] or 0))
            running_qty += delta
            movements.append({
                "tanggal": movement["tanggal"],
                "kode": movement["kode"],
                "referensi": movement.get("referensi"),
                "tipe_mutasi": effective_type,
                "qty": float(qty),
                "qty_delta": float(delta),
                "keterangan": movement.get("keterangan"),
                "location_kode": origin,
                "running_balance": float(running_qty),
            })
            matched_idx += 1
        if not running_initialized:
            running_qty = opening_qty

    closing_qty = running_qty if (movements or offset > 0) else opening_qty
    return {
        "item_kode": item_kode,
        "opening_balance": float(opening_qty),
        "closing_balance": float(closing_qty),
        "movements": movements,
        "limit": limit,
        "offset": offset,
        "has_more": has_more,
    }


def adjust_location_stock_balance(
    c,
    *,
    item_kode: str,
    location_kode: str,
    branch_id: int,
    qty_delta: Any,
    updated_at: Optional[str] = None,
    require_existing: bool = False,
    insufficient_status_code: int = 409,
    insufficient_detail: Optional[str] = None,
    missing_detail: Optional[str] = None,
) -> Decimal:
    """
    Mutasi saldo stok fisik per lokasi di inv_stock_balances menggunakan aritmetika Decimal
    terkuantisasi 6 desimal di bawah lock transaksi untuk mengeliminasi drift float IEEE 754.
    """
    delta = _to_signed_decimal_delta(qty_delta)
    c.lock_transaction_key(f"inventory-stock:{branch_id}:{location_kode}:{item_kode}")

    existing = row(c.execute(
        "SELECT stok_qty FROM inv_stock_balances "
        "WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
        (item_kode, location_kode, branch_id),
    ).fetchone())
    if require_existing and not existing:
        raise HTTPException(
            insufficient_status_code,
            missing_detail or f"Saldo lokasi item '{item_kode}' di lokasi '{location_kode}' tidak ditemukan.",
        )

    old_qty = _quantize_qty(existing["stok_qty"] if existing else 0)
    new_qty = (old_qty + delta).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
    if new_qty < Decimal("0"):
        raise HTTPException(
            insufficient_status_code,
            insufficient_detail
            or f"Stok fisik item '{item_kode}' di lokasi '{location_kode}' tidak mencukupi. Tersedia: {old_qty}, Diminta: {abs(delta)}",
        )

    new_qty_float = float(new_qty)
    if updated_at is not None:
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty, updated_at) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(inv_item_kode, location_kode, branch_id) "
            "DO UPDATE SET stok_qty = ?, updated_at = ?",
            (item_kode, location_kode, branch_id, new_qty_float, updated_at, new_qty_float, updated_at),
        )
    else:
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(inv_item_kode, location_kode, branch_id) "
            "DO UPDATE SET stok_qty = ?",
            (item_kode, location_kode, branch_id, new_qty_float, new_qty_float),
        )
    return new_qty


def adjust_lot_balance(
    c,
    *,
    lot_id: int,
    branch_id: int,
    qty_delta: Any,
    also_adjust_initial: bool = False,
    expired_date: Optional[str] = None,
    insufficient_status_code: int = 409,
    insufficient_detail: Optional[str] = None,
    missing_status_code: int = 404,
    missing_detail: Optional[str] = None,
) -> Decimal:
    """
    Mutasi sisa kuota lot di inv_lots menggunakan aritmetika Decimal terkuantisasi 6 desimal
    di bawah lock transaksi untuk mencegah false insufficient stock akibat IEEE 754 float.
    """
    delta = _to_signed_decimal_delta(qty_delta)
    c.lock_transaction_key(f"inventory-lot:{branch_id}:{lot_id}")

    lot = row(c.execute(
        "SELECT id, no_lot, qty_awal, qty_sisa FROM inv_lots WHERE id = ? AND branch_id = ?",
        (lot_id, branch_id),
    ).fetchone())
    if not lot:
        raise HTTPException(
            missing_status_code,
            missing_detail or f"Lot ID {lot_id} tidak ditemukan pada cabang {branch_id}.",
        )

    old_sisa = _quantize_qty(lot["qty_sisa"])
    new_sisa = (old_sisa + delta).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
    if new_sisa < Decimal("0"):
        raise HTTPException(
            insufficient_status_code,
            insufficient_detail
            or f"Sisa kuota lot '{lot['no_lot']}' (ID {lot_id}) tidak mencukupi. Tersedia: {old_sisa}, Diminta: {abs(delta)}",
        )

    if also_adjust_initial:
        old_awal = _quantize_qty(lot["qty_awal"])
        new_awal = (old_awal + delta).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
        if new_awal < Decimal("0"):
            raise HTTPException(
                insufficient_status_code,
                insufficient_detail or f"Kuota awal lot '{lot['no_lot']}' (ID {lot_id}) tidak boleh negatif.",
            )
        c.execute(
            "UPDATE inv_lots SET qty_awal = ?, qty_sisa = ?, expired_date = COALESCE(?, expired_date) "
            "WHERE id = ? AND branch_id = ?",
            (float(new_awal), float(new_sisa), expired_date, lot_id, branch_id),
        )
    else:
        c.execute(
            "UPDATE inv_lots SET qty_sisa = ?, expired_date = COALESCE(?, expired_date) "
            "WHERE id = ? AND branch_id = ?",
            (float(new_sisa), expired_date, lot_id, branch_id),
        )
    return new_sisa


def upsert_stock_balance(c, *, item_kode: str, location_kode: str, branch_id: int, qty_delta: Any) -> None:
    """
    Update saldo fisik persediaan di inv_stock_balances (UPSERT) berbasis Decimal.
    Menjamin konsistensi ON CONFLICT lintas modul inventori.
    """
    adjust_location_stock_balance(
        c,
        item_kode=item_kode,
        location_kode=location_kode,
        branch_id=branch_id,
        qty_delta=qty_delta,
    )


def execute_invoice_inventory_flow(
    c, *,
    direction: str,                # 'IN' (Purchase) atau 'OUT' (Sales)
    invoice_kode: str,
    tanggal: str,
    location_kode: str,
    lines_data: list,
    actor: str = 'system',
    journal_lines: Optional[list] = None,
    ref_prefix: str = "INV"
) -> List[str]:
    """
    Mengelola siklus lengkap pergerakan inventori faktur dan Ghost Movement proyek:
    1. Bypass item jenis JASA (tidak memotong saldo fisik atau valuasi).
    2. Pergerakan FISIK normal (IN/OUT) dengan upsert/update inv_stock_balances dan inv_lots.
    3. Ghost Movement jika FISIK dibeli untuk Proyek/Cost Center (IN langsung OUT tanpa jurnal atau valuasi).
    4. Integrasi Valuasi Moving Weighted Average (PSAK 14) via apply_receipt / issue_value.
    5. Pencatatan jurnal inventori:
       - Purchase non-proyek: DR Persediaan, CR HPP via write_journal.
       - Sales: DR HPP, CR Persediaan dialirkan ke journal_lines sink.
    Mengembalikan daftar kode dokumen pergerakan (inv_movements.kode) yang dibuat.
    """
    if not is_inventory_enabled(c):
        return []

    branch_id = get_current_branch_id(c)
    now_str = get_current_time_str()
    movement_codes: List[str] = []

    if direction == 'IN':
        for line in lines_data:
            item_kode = line.get("inv_item_kode")
            if not item_kode:
                continue

            item = line.get("item_data")
            if not item:
                item = row(c.execute(
                    "SELECT kode, nama, category_kode, jenis, harga_beli_wa FROM inv_items WHERE kode = ?",
                    (item_kode,)
                ).fetchone())

            if not item or item.get("jenis") == 'JASA':
                continue

            qty_in = line.get("qty") or 0
            if qty_in <= 0:
                continue

            line_id = line.get("line_id", 1)
            lot_id = line.get("lot_id")
            cost_center = line.get("cost_center")
            header_cost_center = line.get("header_cost_center")

            # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-05 / T-12)]
            # Catatan Audit: Pada DBV-87, validasi qty > 0 dan total_line >= 0 pada inv_movement_lines
            # ditegakkan di lapisan aplikasi Python. Penambahan CHECK constraint fisik di DDL
            # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
            total_line = line.get("total_line")
            if total_line is None:
                nom_sen = line.get("nom_sen", 0)
                diskon_sen = line.get("diskon_sen", 0)
                absorb_sen = line.get("absorb_sen", 0)
                if not absorb_sen and "line_taxes" in line:
                    company_is_pkp = line.get("company_is_pkp", True)
                    absorb_sen = sum(
                        t
                        for _tk, t, _tr in line["line_taxes"]
                        if str(_tr.get("jenis") or "").strip().upper() == "PB1"
                        or (str(_tr.get("jenis") or "").strip().upper() == "PPN" and not company_is_pkp)
                    )
                total_line = (nom_sen - diskon_sen) + absorb_sen
            if int(total_line or 0) < 0:
                raise HTTPException(400, f"Total nilai baris inventori '{item['kode']}' tidak boleh negatif.")

            harga_satuan = int((Decimal(int(total_line)) / _to_decimal_qty(qty_in)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_in > 0 else 0

            cc_val = cost_center or header_cost_center
            if not cc_val:
                # 2. Wire Valuasi Persediaan PSAK 14 (Hanya jika BUKAN proyek)
                apply_receipt(
                    c,
                    item_kode=item["kode"],
                    branch_id=branch_id,
                    qty=qty_in,
                    total_cost_sen=total_line,
                )

                # 3. Resolve COA
                coa_persediaan = line.get("coa_persediaan")
                coa_hpp = line.get("coa_hpp")
                if not coa_persediaan or not coa_hpp:
                    coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
                if not coa_persediaan or not coa_hpp:
                    raise HTTPException(400, "COA inventori belum dikonfigurasi")

                # 4. Generate no_dokumen movement
                no_mv = generate_kode(c, "inv_movement", transaction_date=tanggal)

                # 5. INSERT inv_movements
                c.execute(
                    """INSERT INTO inv_movements
                           (kode, tgl_transaksi, jenis,
                            ref_dokumen, status, cost_center,
                            keterangan, location_kode, created_at, created_by, branch_id)
                       VALUES (?, ?, 'IN', ?, 'POSTED', ?,
                               ?, ?, ?, 'system', ?)""",
                    (no_mv, tanggal,
                     f"{ref_prefix}-{invoice_kode}",
                     header_cost_center or None,
                     f"Auto dari invoice {invoice_kode}", location_kode,
                     now_str, branch_id)
                )

                # 6. INSERT inv_movement_lines (NET per PSAK 14)
                c.execute(
                    """INSERT INTO inv_movement_lines
                           (header_kode, id, inv_item_kode, lot_id,
                            qty, harga_satuan, total, keterangan, location_kode, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)""",
                    (no_mv, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, location_kode, branch_id)
                )

                # 7. Update stok_qty di inv_stock_balances
                upsert_stock_balance(
                    c,
                    item_kode=item["kode"],
                    location_kode=location_kode,
                    branch_id=branch_id,
                    qty_delta=qty_in
                )

                # 8. Update qty_sisa di inv_lots jika lot_id ada
                if lot_id is not None:
                    adjust_lot_balance(
                        c,
                        lot_id=lot_id,
                        branch_id=branch_id,
                        qty_delta=qty_in,
                    )

                # 9. Jurnal mutasi gudang ditiadakan (PSAK 14 / WORKPLAN 2026-10-13):
                # Faktur pembelian gudang kini langsung mendebit Persediaan (DR Persediaan, CR Hutang).
                # Mutasi fisik gudang murni mencatat logistik & valuasi tanpa membuat jurnal semu DR Persediaan / CR HPP.
                movement_codes.append(no_mv)
            else:
                # 10. GHOST MOVEMENT: IN lalu OUT ke Proyek (Fisik keluar, tanpa jurnal atau valuator)
                no_mv_in = generate_kode(c, "inv_movement", transaction_date=tanggal)
                c.execute(
                    """INSERT INTO inv_movements
                           (kode, tgl_transaksi, jenis,
                            ref_dokumen, status, cost_center,
                            keterangan, location_kode, created_at, created_by, branch_id)
                       VALUES (?, ?, 'IN', ?, 'POSTED', ?,
                               ?, ?, ?, 'system', ?)""",
                    (no_mv_in, tanggal,
                     f"{ref_prefix}-{invoice_kode}", cc_val,
                     f"Auto dari invoice {invoice_kode}", location_kode,
                     now_str, branch_id)
                )
                c.execute(
                    """INSERT INTO inv_movement_lines
                           (header_kode, id, inv_item_kode, lot_id,
                            qty, harga_satuan, total, keterangan, location_kode, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)""",
                    (no_mv_in, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, location_kode, branch_id)
                )
                upsert_stock_balance(
                    c,
                    item_kode=item["kode"],
                    location_kode=location_kode,
                    branch_id=branch_id,
                    qty_delta=qty_in
                )
                if lot_id is not None:
                    adjust_lot_balance(
                        c,
                        lot_id=lot_id,
                        branch_id=branch_id,
                        qty_delta=qty_in,
                    )
                movement_codes.append(no_mv_in)

                no_mv_out = generate_kode(c, "inv_movement", transaction_date=tanggal)
                c.execute(
                    """INSERT INTO inv_movements
                           (kode, tgl_transaksi, jenis,
                            ref_dokumen, status, cost_center,
                            keterangan, location_kode, created_at, created_by, branch_id)
                       VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
                               ?, ?, ?, 'system', ?)""",
                    (no_mv_out, tanggal,
                     f"{ref_prefix}-{invoice_kode}", cc_val,
                     f"Auto issue ke Proyek {cc_val} (Ghost)", location_kode,
                     now_str, branch_id)
                )
                c.execute(
                    """INSERT INTO inv_movement_lines
                           (header_kode, id, inv_item_kode, lot_id,
                            qty, harga_satuan, total, keterangan, location_kode, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)""",
                    (no_mv_out, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, location_kode, branch_id)
                )
                adjust_location_stock_balance(
                    c,
                    item_kode=item["kode"],
                    location_kode=location_kode,
                    branch_id=branch_id,
                    qty_delta=-_to_decimal_qty(qty_in),
                    require_existing=True,
                )
                if lot_id is not None:
                    adjust_lot_balance(
                        c,
                        lot_id=lot_id,
                        branch_id=branch_id,
                        qty_delta=-_to_decimal_qty(qty_in),
                    )
                movement_codes.append(no_mv_out)

    elif direction == 'OUT':
        for line in lines_data:
            item_kode = line.get("inv_item_kode")
            if not item_kode:
                continue

            # 1. Validasi item ada
            item = row(c.execute(
                "SELECT kode, harga_beli_wa, category_kode, jenis "
                "FROM inv_items WHERE kode = ? AND is_active = 1",
                (item_kode,)
            ).fetchone())
            if not item:
                raise HTTPException(400, f"Item kode={item_kode} tidak ditemukan atau tidak aktif")

            if item.get("jenis") == 'JASA':
                continue

            qty_out = line.get("qty") or 0
            if qty_out <= 0:
                continue

            line_id = line.get("line_id", 1)
            lot_id = line.get("lot_id")
            cost_center = line.get("cost_center")
            header_cost_center = line.get("header_cost_center")

            # Ambil stok dari location_kode yang dipilih
            stock_bal = row(c.execute(
                "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                (item["kode"], location_kode, branch_id)
            ).fetchone())

            stok_lama_dec = _quantize_qty(stock_bal["stok_qty"] if stock_bal else 0)
            qty_out_dec = _to_decimal_qty(qty_out)
            wa_lama = get_valuation_unit_cost_sen(c, item["kode"], branch_id)

            if stok_lama_dec < qty_out_dec:
                raise HTTPException(
                    400,
                    f"Stok tidak cukup untuk {item_kode} di lokasi {location_kode}. Tersedia: {stok_lama_dec}, Dibutuhkan: {qty_out_dec}"
                )

            if wa_lama <= 0 and str(item.get("jenis") or "").upper() in ("FISIK", "RAKITAN"):
                raise HTTPException(
                    400,
                    f"Item '{item['kode']}' memiliki Nilai Perolehan Rata-Rata (WA) Rp 0 pada cabang aktif. Tidak dapat membukukan HPP Persediaan fisik tanpa valuasi."
                )

            # 3. Resolve COA
            coa_persediaan = line.get("coa_persediaan")
            coa_hpp = line.get("coa_hpp")
            if not coa_persediaan or not coa_hpp:
                coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
            if not coa_persediaan or not coa_hpp:
                raise HTTPException(400, "COA inventori belum dikonfigurasi")

            # 4. Generate no_dokumen movement
            no_mv = generate_kode(c, "inv_movement", transaction_date=tanggal)

            # 5. INSERT inv_movements
            c.execute(
                """INSERT INTO inv_movements
                       (kode, tgl_transaksi, jenis,
                        ref_dokumen, status, cost_center,
                        keterangan, location_kode, created_at, created_by, branch_id)
                   VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
                           ?, ?, ?, 'system', ?)""",
                (no_mv, tanggal,
                 f"{ref_prefix}-{invoice_kode}",
                 cost_center or header_cost_center or None,
                 f"Auto dari sales invoice {invoice_kode}", location_kode,
                 now_str, branch_id)
            )

            # 6. Drain Valuation Balance via core.inventory_valuation (PSAK 14)
            hpp_line = issue_value(c, item["kode"], branch_id, qty_out, source_type="sales", source_kode=invoice_kode, actor=actor)
            harga_satuan_cogs = int((Decimal(int(hpp_line)) / _to_decimal_qty(qty_out)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_out > 0 else 0

            # 7. INSERT inv_movement_lines (HPP)
            c.execute(
                """INSERT INTO inv_movement_lines
                       (header_kode, id, inv_item_kode, lot_id,
                        qty, harga_satuan, total, keterangan, location_kode, branch_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)""",
                (no_mv, line_id, item["kode"], lot_id,
                 qty_out, harga_satuan_cogs, hpp_line, location_kode, branch_id)
            )

            # 8. Update stok_qty di inv_stock_balances (Anti-TOCTOU Concurrency Guard berbasis Decimal)
            adjust_location_stock_balance(
                c,
                item_kode=item["kode"],
                location_kode=location_kode,
                branch_id=branch_id,
                qty_delta=-qty_out_dec,
                require_existing=True,
                insufficient_status_code=400,
                insufficient_detail=f"Stok item '{item['kode']}' di lokasi '{location_kode}' tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
                missing_detail=f"Stok item '{item['kode']}' di lokasi '{location_kode}' tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
            )

            if lot_id is not None:
                adjust_lot_balance(
                    c,
                    lot_id=lot_id,
                    branch_id=branch_id,
                    qty_delta=-qty_out_dec,
                    insufficient_status_code=400,
                    insufficient_detail=f"Sisa kuota lot ID {lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
                    missing_status_code=400,
                    missing_detail=f"Sisa kuota lot ID {lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
                )

            # 9. Add HPP Jurnal lines ke journal_lines sink jika disediakan
            if journal_lines is not None:
                journal_lines.append(JournalLine(
                    coa_kode=coa_hpp,
                    debit=from_sen(hpp_line),
                    keterangan=f"HPP Penjualan: {ref_prefix}-{invoice_kode}",
                    cost_center=header_cost_center or cost_center
                ))
                journal_lines.append(JournalLine(
                    coa_kode=coa_persediaan,
                    kredit=from_sen(hpp_line),
                    keterangan=f"Persediaan Keluar: {ref_prefix}-{invoice_kode}",
                    cost_center=header_cost_center or cost_center
                ))

            movement_codes.append(no_mv)

    return movement_codes
