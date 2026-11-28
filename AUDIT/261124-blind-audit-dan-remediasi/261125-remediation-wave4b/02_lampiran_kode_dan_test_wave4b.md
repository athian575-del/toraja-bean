# Lampiran Verbatim Kode, Tes, dan Output Pytest — Wave 4B

## 1. Isi Akhir Verbatim Bagian Berubah `routes/inventory_return_api.py` (Baris 1–484)

```python
# routes/inventory_return_api.py — WS-7: Project Material Return-to-Stock
# ══════════════════════════════════════════════════════════════════════════════
# Merekam pengembalian material proyek ke gudang sebagai transaksi inventori
# resmi: movement IN → stok bertambah → valuator diperbarui → jurnal seimbang.
# Valuation basis: WA cabang aktif (inv_valuation_balances) -> fallback OUT POSTED terakhir -> override berpagar PSAK 14.
# Actor: Depends(get_current_user) — Zero-Trust, fail-closed.
# Immutable once POSTED; void hanya via endpoint /void.
# ══════════════════════════════════════════════════════════════════════════════

from typing import List, Optional
from datetime import datetime
from core.time_helper import get_current_time_str
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, field_validator

from core.db_adapter import db, row, rows
from core.auth import get_current_user
from core.money import from_sen, to_sen
from core.settings import (
    assert_leaf_coa,
    get_current_branch_id,
    require_inventory_enabled,
    resolve_inventory_item_accounts,
)
from core.numbering import generate_kode
from core.utils import _require_iso_date, check_period_lock, normalize_limit_offset
from core.audit_service import write_audit
from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
from core.enums import SystemModule, TransactionStatus
from core.inventory_valuation import (
    _quantize_qty,
    _round_half_up_sen,
    adjust_location_stock_balance,
    apply_receipt,
    get_valuation_unit_cost_sen,
    reverse_movement_value,
    upsert_stock_balance,
)

router = APIRouter(prefix="/api", tags=["inventory_return"])


# ── PYDANTIC MODELS ───────────────────────────────────────────────────────────

class MaterialReturnLineBody(BaseModel):
    inv_item_kode: str
    qty: float
    harga_satuan: Optional[Decimal] = None
    keterangan: str = ""

    @field_validator("qty")
    @classmethod
    def qty_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Kuantitas harus lebih besar dari 0.")
        return v

    @field_validator("harga_satuan")
    @classmethod
    def harga_satuan_must_be_positive(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None:
            if not v.is_finite() or v <= 0:
                raise ValueError("Harga satuan harus lebih besar dari 0.")
        return v


class MaterialReturnBody(BaseModel):
    kode: str = ""                      # kosong = auto-generate
    tanggal: str
    cost_center: str                    # Proyek sumber pengembalian (wajib)
    location_kode: str                  # Gudang tujuan (wajib)
    keterangan: str = ""
    lines: List[MaterialReturnLineBody]

    @field_validator("cost_center", "location_kode", mode="before")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field ini tidak boleh kosong.")
        return v.strip()

    @field_validator("lines")
    @classmethod
    def lines_must_not_be_empty(cls, v: List) -> List:
        if not v:
            raise ValueError("Minimal satu baris item harus disertakan.")
        return v


class VoidReturnBody(BaseModel):
    void_reason: str = ""


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

@router.post("/inventory/project-returns")
def create_project_material_return(
    body: MaterialReturnBody,
    user: dict = Depends(get_current_user),
):
    """Buat transaksi Pengembalian Material Proyek ke Gudang.

    Efek wajib (atomic, fail-closed):
      1. INSERT inv_movements (jenis=IN, POSTED, cost_center=proyek sumber)
      2. INSERT inv_movement_lines (qty, total=qty × unit_cost_sen)
      3. UPDATE inv_stock_balances (stok bertambah)
      4. apply_receipt → inv_valuation_balances (WA diperbarui)
      5. write_journal DR Persediaan / CR HPP/Proyek
    """
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")

    _require_iso_date(body.tanggal)

    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)

        # ── GUARD: Periode lock ───────────────────────────────────────────────
        check_period_lock(c, body.tanggal)

        # ── GUARD: Cost center (proyek sumber) harus ada & aktif ─────────────
        cc = row(c.execute(
            "SELECT kode FROM cost_centers WHERE kode=? AND branch_id=? AND is_active=1",
            (body.cost_center, branch_id),
        ).fetchone())
        if not cc:
            raise HTTPException(
                400,
                f"Cost center / proyek '{body.cost_center}' tidak ditemukan atau tidak aktif di cabang ini.",
            )

        # ── GUARD: Lokasi gudang tujuan harus ada & aktif ────────────────────
        loc = row(c.execute(
            "SELECT kode FROM inv_locations WHERE kode=? AND branch_id=? AND is_active=1",
            (body.location_kode, branch_id),
        ).fetchone())
        if not loc:
            raise HTTPException(
                400,
                f"Lokasi gudang '{body.location_kode}' tidak ditemukan atau tidak aktif di cabang ini.",
            )

        # ── Validasi semua baris sebelum memulai mutasi ───────────────────────
        prepared: list = []
        for line in body.lines:
            item = row(c.execute(
                "SELECT kode, nama, jenis, category_kode "
                "FROM inv_items WHERE kode=? AND is_active=1",
                (line.inv_item_kode,),
            ).fetchone())
            if not item:
                raise HTTPException(
                    400,
                    f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.",
                )
            if item["jenis"] == "JASA":
                raise HTTPException(
                    400,
                    f"Item '{line.inv_item_kode}' berjenis JASA dan tidak memiliki stok fisik. "
                    "Pengembalian JASA tidak diizinkan.",
                )

            # Prioritas 1: Valuasi Moving Weighted Average cabang aktif
            ref_cost_sen: int = int(get_valuation_unit_cost_sen(c, item["kode"], branch_id) or 0)

            # Prioritas 2: Fallback ke mutasi OUT POSTED terakhir pada cabang aktif
            # (prioritaskan mutasi untuk cost_center proyek yang sama terlebih dahulu)
            if ref_cost_sen <= 0:
                last_out = row(c.execute(
                    """SELECT ml.harga_satuan
                         FROM inv_movement_lines ml
                         JOIN inv_movements m ON m.kode = ml.header_kode
                        WHERE m.branch_id = ?
                          AND ml.branch_id = ?
                          AND UPPER(m.status) = 'POSTED'
                          AND UPPER(m.jenis) = 'OUT'
                          AND ml.inv_item_kode = ?
                          AND ml.harga_satuan > 0
                        ORDER BY CASE WHEN m.cost_center = ? THEN 0 ELSE 1 END,
                                 m.tgl_transaksi DESC,
                                 m.kode DESC,
                                 ml.id DESC
                        LIMIT 1""",
                    (branch_id, branch_id, item["kode"], body.cost_center),
                ).fetchone())
                if last_out:
                    ref_cost_sen = int(last_out["harga_satuan"] or 0)

            # Resolusi harga satuan akhir + Pagar Batas Atas PSAK 14
            if line.harga_satuan is None:
                if ref_cost_sen <= 0:
                    raise HTTPException(
                        400,
                        f"Valuasi cabang dan riwayat harga keluar untuk item '{line.inv_item_kode}' "
                        "belum tersedia; pengguna wajib mengisi harga_satuan retur yang diotorisasi.",
                    )
                unit_cost_sen = ref_cost_sen
            else:
                try:
                    override_sen = to_sen(line.harga_satuan)
                except ValueError as exc:
                    raise HTTPException(400, str(exc))
                if override_sen <= 0:
                    raise HTTPException(
                        400,
                        f"Harga satuan item '{line.inv_item_kode}' harus lebih besar dari 0.",
                    )
                if ref_cost_sen > 0 and override_sen > ref_cost_sen:
                    raise HTTPException(
                        400,
                        f"Nilai override retur item '{line.inv_item_kode}' ({from_sen(override_sen)}) "
                        f"tidak boleh melebihi biaya perolehan/WA historis cabang ({from_sen(ref_cost_sen)}) "
                        "agar tidak menggelembungkan nilai persediaan.",
                    )
                unit_cost_sen = override_sen

            qty_dec = _quantize_qty(line.qty)
            qty = float(qty_dec)
            total_sen: int = _round_half_up_sen(Decimal(unit_cost_sen) * qty_dec)

            # ── GUARD: total nilai > 0 ────────────────────────────────────────
            if total_sen <= 0:
                raise HTTPException(
                    400,
                    f"Total nilai pengembalian item '{line.inv_item_kode}' harus lebih besar dari 0.",
                )

            harga_satuan = unit_cost_sen

            item_coa_persediaan, item_coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
            if not item_coa_persediaan or not item_coa_hpp:
                raise HTTPException(
                    400,
                    f"COA Persediaan atau COA HPP untuk item '{line.inv_item_kode}' belum dikonfigurasi "
                    "pada kategori item maupun Pengaturan global.",
                )
            assert_leaf_coa(c, item_coa_persediaan, "COA Persediaan")
            assert_leaf_coa(c, item_coa_hpp, "COA HPP")

            prepared.append({
                "item": item,
                "qty": qty,
                "total_sen": total_sen,
                "harga_satuan": harga_satuan,
                "coa_persediaan": item_coa_persediaan,
                "coa_hpp": item_coa_hpp,
                "keterangan": line.keterangan or body.keterangan,
            })

        # ── Generate kode movement ────────────────────────────────────────────
        mv_kode = body.kode.strip() if body.kode.strip() else generate_kode(
            c, "inv_movement", transaction_date=body.tanggal
        )

        now_str = get_current_time_str()

        # ── INSERT inv_movements header ───────────────────────────────────────
        c.execute(
            """INSERT INTO inv_movements
                   (kode, tgl_transaksi, jenis, ref_dokumen, status,
                    cost_center, keterangan, location_kode,
                    created_at, created_by, branch_id)
               VALUES (?, ?, 'IN', ?, 'POSTED', ?, ?, ?, ?, ?, ?)""",
            (
                mv_kode, body.tanggal,
                f"RETURN-{mv_kode}",        # ref_dokumen — self-referencing return
                body.cost_center,
                body.keterangan,
                body.location_kode,
                now_str, actor, branch_id,
            ),
        )

        # ── Per-line mutations ────────────────────────────────────────────────
        jnl_lines: list = []
        total_value_sen = 0

        for idx, p in enumerate(prepared, start=1):
            item_kode = p["item"]["kode"]
            qty = p["qty"]
            total_sen = p["total_sen"]
            harga_satuan = p["harga_satuan"]

            # INSERT inv_movement_lines
            c.execute(
                """INSERT INTO inv_movement_lines
                       (header_kode, id, inv_item_kode, qty,
                        harga_satuan, total, keterangan, branch_id, location_kode)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    mv_kode, idx, item_kode, qty,
                    harga_satuan, total_sen,
                    p["keterangan"], branch_id, body.location_kode,
                ),
            )

            # ==============================================================================
            # [CONSOLIDATED TO core.inventory_valuation.upsert_stock_balance]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # c.execute(
            #     "INSERT INTO inv_stock_balances "
            #     "(inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?,?,?,?) "
            #     "ON CONFLICT(inv_item_kode, location_kode, branch_id) "
            #     "DO UPDATE SET stok_qty = stok_qty + ?",
            #     (item_kode, body.location_kode, branch_id, qty, qty),
            # )
            # ==============================================================================
            upsert_stock_balance(
                c,
                item_kode=item_kode,
                location_kode=body.location_kode,
                branch_id=branch_id,
                qty_delta=qty,
            )

            # Valuator: apply_receipt (WS-2 wiring — receive_value → WA update)
            apply_receipt(c, item_kode=item_kode, branch_id=branch_id, qty=qty, total_cost_sen=total_sen)

            # Accumulate journal lines
            jnl_lines.append(JournalLine(
                coa_kode=p["coa_persediaan"],
                debit=from_sen(total_sen),
                cost_center="",
                keterangan=f"Pengembalian material proyek {body.cost_center}",
            ))
            jnl_lines.append(JournalLine(
                coa_kode=p["coa_hpp"],
                kredit=from_sen(total_sen),
                cost_center=body.cost_center,
                keterangan=f"Balik biaya proyek {body.cost_center}: {item_kode}",
            ))
            total_value_sen += total_sen

        # ── Write balanced journal ────────────────────────────────────────────
        jnl_kode = write_journal(c, JournalPayload(
            tanggal=body.tanggal,
            no_dokumen=mv_kode,
            modul=SystemModule.INVENTORY,
            keterangan=f"Return material proyek {body.cost_center} → gudang {body.location_kode}",
            cost_center=body.cost_center,
            source_type="inv_movements",
            source_kode=mv_kode,
            created_by=actor,
            lines=jnl_lines,
        ))

        write_audit(
            c, table="inv_movements", record_id=mv_kode,
            action="INSERT", new_value={"kode": mv_kode, "jenis": "IN", "status": "POSTED"},
            user=actor,
        )

        return {
            "ok": True,
            "movement_kode": mv_kode,
            "journal_kode": jnl_kode,
            "total_value": from_sen(total_value_sen),
        }


@router.post("/inventory/project-returns/{mv_kode}/void")
def void_project_material_return(
    mv_kode: str,
    body: VoidReturnBody,
    user: dict = Depends(get_current_user),
):
    """Void sebuah Pengembalian Material Proyek yang sudah POSTED.

    Reversal (atomic, fail-closed):
      1. Validasi movement ada, POSTED, milik cabang ini
      2. reverse_movement_value → valuation dikembalikan
      3. inv_stock_balances dikurangi kembali
      4. void_journal → jurnal dibatalkan
      5. Status movement → VOID
    """
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")

    void_reason = (body.void_reason or "").strip()
    if not void_reason:
        raise HTTPException(400, "Alasan pembatalan (void_reason) wajib diisi.")

    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"inv-movement:{mv_kode}")

        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode=?", (mv_kode,)
        ).fetchone())
        if not mv:
            raise HTTPException(404, f"Movement '{mv_kode}' tidak ditemukan.")

        # ── GUARD: Branch isolation ───────────────────────────────────────────
        if mv.get("branch_id") != branch_id:
            raise HTTPException(
                403,
                "Void ditolak. Return movement ini milik cabang lain dan tidak dapat "
                "di-void dari node ini.",
            )

        if mv["status"] == TransactionStatus.VOID.value:
            raise HTTPException(400, "Movement sudah di-void.")

        # Hanya izinkan void movement yang merupakan return (ref_dokumen berformat RETURN-*)
        if not (mv.get("ref_dokumen") or "").startswith("RETURN-"):
            raise HTTPException(
                400,
                "Endpoint ini hanya dapat mem-void transaksi Pengembalian Material Proyek.",
            )

        check_period_lock(c, mv["tgl_transaksi"])

        mv_lines = rows(c.execute(
            "SELECT * FROM inv_movement_lines WHERE header_kode=? AND branch_id=?",
            (mv_kode, branch_id),
        ).fetchall())

        location_kode = mv.get("location_kode") or ""

        # ── GUARD: Pre-validate reversal — cek stok cukup ────────────────────
        for ln in mv_lines:
            stk = row(c.execute(
                "SELECT stok_qty FROM inv_stock_balances "
                "WHERE inv_item_kode=? AND location_kode=? AND branch_id=?",
                (ln["inv_item_kode"], location_kode, branch_id),
            ).fetchone())
            available = _quantize_qty(stk["stok_qty"] if stk else 0)
            needed = _quantize_qty(ln["qty"])
            if available - needed < Decimal("0"):
                raise HTTPException(
                    400,
                    f"Stok item '{ln['inv_item_kode']}' di lokasi '{location_kode}' "
                    f"tidak mencukupi untuk reversal (tersedia: {available}, dibutuhkan: {needed}).",
                )

        # ── Reversal valuasi exact dari movement historis ─────────────────────
        reverse_movement_value(c, original_movement_kode=mv_kode, actor=actor)

        # ── Kurangi stock balance ─────────────────────────────────────────────
        for ln in mv_lines:
            needed = _quantize_qty(ln["qty"])
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=location_kode,
                branch_id=branch_id,
                qty_delta=-needed,
                require_existing=True,
                insufficient_status_code=409,
                insufficient_detail=f"Race condition: stok item '{ln['inv_item_kode']}' berubah saat proses void.",
                missing_detail=f"Race condition: stok item '{ln['inv_item_kode']}' berubah saat proses void.",
            )

        # ── Void jurnal terkait ───────────────────────────────────────────────
        void_journal(c, mv_kode, void_reason, actor)

        # ── Update status movement ────────────────────────────────────────────
        now = get_current_time_str()
        c.execute(
            "UPDATE inv_movements "
            "SET status=?, void_reason=?, void_at=?, void_by=?, "
            "updated_at=?, updated_by=?, version = version + 1 "
            "WHERE kode=? AND branch_id=? AND status='POSTED'",
            (TransactionStatus.VOID.value, void_reason, now, actor, now, actor, mv_kode, branch_id),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Retur material proyek sudah di-void atau berubah status secara konkuren.")

        write_audit(
            c, table="inv_movements", record_id=mv_kode,
            action="UPDATE",
            old_value={"status": "POSTED"},
            new_value={"status": "VOID", "void_by": actor, "void_reason": void_reason},
            user=actor,
        )

        return {"ok": True, "movement_kode": mv_kode}
```

---

## 2. Isi Utuh `tests/test_wave4b_project_material_return.py` (Baris 1–641)

```python
"""
tests/test_wave4b_project_material_return.py
Zero-Contamination regression & contract test suite for Wave 4B:
Project Material Return-to-Stock (`routes/inventory_return_api.py`).

Dibangun murni dari DDL kosong (`_create_database`, tanpa `_seed_data`)
dengan data sintetik non-konvensional dan dua cabang terisolasi.
"""

from decimal import Decimal
import json
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.inventory_return_api import router as inventory_return_router


BRANCH_1 = 10101
BRANCH_2 = 20202
ACTOR = "auditor_wave4b"


@pytest.fixture()
def wave4b_env(tmp_path, monkeypatch):
    """Siapkan database SQLite bersih dari `_create_database` (0 `_seed_data`) + TestClient."""
    db_file = tmp_path / "wave4b_isolated.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    invalidate_schema_cache()

    raw_conn = sqlite3.connect(str(db_file), isolation_level="IMMEDIATE", timeout=30.0)
    raw_conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(raw_conn)
    _create_database(adapter)
    raw_conn.execute("PRAGMA foreign_keys = ON")

    # Versi skema sudah diisi oleh _create_database; pastikan tersedia jika belum ada
    adapter.execute(
        "INSERT OR IGNORE INTO schema_version (version, notes) VALUES (?, ?)",
        (SCHEMA_VERSION_INT, "wave4b_zero_contamination"),
    )

    # Dua cabang sintetik
    adapter.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, ?, ?, 1)",
        (BRANCH_1, "BR-SYN-01", "Cabang Sintetik Satu"),
    )
    adapter.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, ?, ?, 1)",
        (BRANCH_2, "BR-SYN-02", "Cabang Sintetik Dua"),
    )

    # Settings node awal -> default ke Cabang 2 agar uji lintas-cabang langsung aktif
    settings_rows = [
        ("head_branch_id", str(BRANCH_1)),
        ("current_branch_id", str(BRANCH_2)),
        ("inv_enabled", "1"),
        ("inv_coa_persediaan", "BS-INV-GLOB"),
        ("inv_coa_hpp", "PL-HPP-GLOB"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    # Penomoran sintetik non-konvensional (tidak memakai prefix bawaan 'IVM')
    adapter.execute(
        """INSERT INTO numbering_rules
               (entity_name, label, prefix, sequence_padding, period_type,
                table_name, column_name, current_sequence, last_period, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, 0, '', 1)""",
        ("inv_movement", "Mutasi Sintetik", "SYNMV", 4, "monthly", "inv_movements", "kode"),
    )

    # Kategori COA (BS & PL)
    adapter.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
        "VALUES (1, 'CAT-BS-SYN', 'Aset Sintetik', 'D', 'BS', ?)",
        (BRANCH_1,),
    )
    adapter.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
        "VALUES (2, 'CAT-PL-SYN', 'Beban Sintetik', 'D', 'PL', ?)",
        (BRANCH_1,),
    )

    # Master COA sintetik (leaf & non-leaf)
    coa_rows = [
        ("BS-INV-GLOB", "Persediaan Global Sintetik", 1, 1, 1, BRANCH_1),
        ("PL-HPP-GLOB", "HPP Global Sintetik", 2, 1, 1, BRANCH_1),
        ("BS-INV-CAT", "Persediaan Khusus Sintetik", 1, 1, 1, BRANCH_1),
        ("PL-HPP-CAT", "HPP Khusus Sintetik", 2, 1, 1, BRANCH_1),
        ("BS-PARENT", "Induk Persediaan Sintetik", 1, 0, 1, BRANCH_1),
        ("PL-PARENT", "Induk HPP Sintetik", 2, 0, 1, BRANCH_1),
    ]
    for kode, nama, cat_id, is_leaf, is_active, b_id in coa_rows:
        adapter.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (kode, nama, cat_id, is_leaf, is_active, b_id),
        )

    # Cost centers (proyek) di kedua cabang + satu non-aktif
    cc_rows = [
        ("PRJ-A1", "Proyek Cabang Satu", 1, BRANCH_1),
        ("PRJ-B1", "Proyek Cabang Dua Utama", 1, BRANCH_2),
        ("PRJ-B2", "Proyek Cabang Dua Lain", 1, BRANCH_2),
        ("PRJ-B3", "Proyek Cabang Dua Tanpa OUT", 1, BRANCH_2),
        ("PRJ-B-OFF", "Proyek Nonaktif", 0, BRANCH_2),
    ]
    for kode, nama, is_act, b_id in cc_rows:
        adapter.execute(
            "INSERT INTO cost_centers (kode, nama, is_active, branch_id) VALUES (?, ?, ?, ?)",
            (kode, nama, is_act, b_id),
        )

    # Lokasi gudang di kedua cabang + satu non-aktif
    loc_rows = [
        ("GDG-A1", "Gudang Cabang Satu", 1, BRANCH_1),
        ("GDG-B1", "Gudang Cabang Dua", 1, BRANCH_2),
        ("GDG-B-OFF", "Gudang Nonaktif", 0, BRANCH_2),
    ]
    for kode, nama, is_act, b_id in loc_rows:
        adapter.execute(
            "INSERT INTO inv_locations (kode, nama, is_active, branch_id) VALUES (?, ?, ?, ?)",
            (kode, nama, is_act, b_id),
        )

    # Kategori inventori sintetik
    cat_rows = [
        ("KTG-GEN", "Kategori Umum Tanpa Override", None, None, BRANCH_1),
        ("KTG-KHUSUS", "Kategori COA Khusus", "BS-INV-CAT", "PL-HPP-CAT", BRANCH_1),
        ("KTG-BAD-LEAF", "Kategori COA Non-Leaf", "BS-PARENT", "PL-HPP-CAT", BRANCH_1),
    ]
    for kode, nama, c_pers, c_hpp, b_id in cat_rows:
        adapter.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, branch_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (kode, nama, c_pers, c_hpp, b_id),
        )

    # Item didaftarkan di BRANCH_1 dengan nilai global harga_beli_wa yang sengaja diracuni
    # agar terbukti endpoint tidak lagi membaca inv_items.harga_beli_wa maupun memfilter inv_items.branch_id.
    item_rows = [
        ("MAT-X1", "Material Valuasi Per Cabang", "FISIK", "KTG-GEN", "KG", 9_999_900, BRANCH_1),
        ("MAT-GHOST", "Material Ghost Fallback OUT", "FISIK", "KTG-GEN", "PCS", 8_888_800, BRANCH_1),
        ("MAT-NOVAL", "Material Tanpa Valuasi dan OUT", "FISIK", "KTG-GEN", "PCS", 7_777_700, BRANCH_1),
        ("MAT-KHUSUS", "Material Kategori COA Khusus", "FISIK", "KTG-KHUSUS", "PCS", 0, BRANCH_1),
        ("MAT-BADLEAF", "Material Kategori Non-Leaf", "FISIK", "KTG-BAD-LEAF", "PCS", 0, BRANCH_1),
        ("SVC-01", "Jasa Proyek", "JASA", "KTG-GEN", "JAM", 5_000_000, BRANCH_1),
    ]
    for kode, nama, jenis, kat, sat, h_wa, b_id in item_rows:
        adapter.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
            (kode, nama, jenis, kat, sat, h_wa, b_id),
        )

    # Saldo valuasi & stok berbeda per cabang untuk MAT-X1:
    # - Cabang 1: qty=10, value=2_500_000 sen (WA = 250_000 sen = Rp 2.500)
    # - Cabang 2: qty=4,  value=1_600_000 sen (WA = 400_000 sen = Rp 4.000)
    adapter.execute(
        "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?)",
        ("MAT-X1", "GDG-A1", BRANCH_1, 10.0),
    )
    adapter.execute(
        "INSERT INTO inv_valuation_balances (inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
        "VALUES (?, ?, ?, ?)",
        ("MAT-X1", BRANCH_1, 10.0, 2_500_000),
    )
    adapter.execute(
        "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?)",
        ("MAT-X1", "GDG-B1", BRANCH_2, 4.0),
    )
    adapter.execute(
        "INSERT INTO inv_valuation_balances (inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
        "VALUES (?, ?, ?, ?)",
        ("MAT-X1", BRANCH_2, 4.0, 1_600_000),
    )

    # Riwayat OUT historis untuk MAT-GHOST (stok gudang Cabang 2 = 0, valuasi Cabang 2 = 0)
    out_fixtures = [
        # Cabang 2 - PRJ-B1 lama: 300_000 sen
        ("OUT-B2-01", "2026-10-01", "POSTED", "PRJ-B1", "GDG-B1", BRANCH_2, 300_000),
        # Cabang 2 - PRJ-B1 terbaru: 320_000 sen (HARUS dipilih untuk PRJ-B1)
        ("OUT-B2-02", "2026-10-03", "POSTED", "PRJ-B1", "GDG-B1", BRANCH_2, 320_000),
        # Cabang 2 - PRJ-B2 paling baru di cabang 2: 550_000 sen (fallback jika proyek belum punya OUT)
        ("OUT-B2-03", "2026-10-05", "POSTED", "PRJ-B2", "GDG-B1", BRANCH_2, 550_000),
        # Cabang 2 - VOID lebih baru: 990_000 sen (HARUS diabaikan)
        ("OUT-B2-04", "2026-10-10", "VOID", "PRJ-B1", "GDG-B1", BRANCH_2, 990_000),
        # Cabang 1 - POSTED lebih baru: 900_000 sen (HARUS diabaikan oleh Cabang 2)
        ("OUT-A1-01", "2026-10-12", "POSTED", "PRJ-A1", "GDG-A1", BRANCH_1, 900_000),
    ]
    for mv_kode, tgl, status, cc_kode, loc_kode, b_id, unit_sen in out_fixtures:
        adapter.execute(
            """INSERT INTO inv_movements
                   (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center,
                    keterangan, location_kode, created_by, branch_id)
               VALUES (?, ?, 'OUT', ?, ?, ?, 'Riwayat OUT sintetik', ?, 'seed_test', ?)""",
            (mv_kode, tgl, f"REF-{mv_kode}", status, cc_kode, loc_kode, b_id),
        )
        adapter.execute(
            """INSERT INTO inv_movement_lines
                   (header_kode, id, inv_item_kode, qty, harga_satuan, total,
                    keterangan, branch_id, location_kode)
               VALUES (?, 1, 'MAT-GHOST', 5.0, ?, ?, 'Line OUT sintetik', ?, ?)""",
            (mv_kode, unit_sen, unit_sen * 5, b_id, loc_kode),
        )

    raw_conn.commit()
    raw_conn.close()

    app = FastAPI()
    app.include_router(inventory_return_router)
    app.dependency_overrides[get_current_user] = lambda: {"username": ACTOR, "role": "admin"}

    with TestClient(app) as client:
        yield client

    invalidate_schema_cache()


def test_branch_valuation_and_cross_branch_item_isolation(wave4b_env):
    """1) Pakai WA inv_valuation_balances cabang aktif (bukan inv_items.harga_beli_wa global) & izinkan item dari cabang lain."""
    res = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-15",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "keterangan": "Retur cabang 2",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 2}],
        },
    )
    assert res.status_code == 200, res.text
    body = res.json()
    mv_kode = body["movement_kode"]
    assert mv_kode.startswith("SYNMV-2610-")
    # WA Cabang 2 = 1_600_000 / 4 = 400_000 sen (Rp 4.000); qty 2 => Rp 8.000 (800_000 sen)
    assert Decimal(str(body["total_value"])) == Decimal("8000.00")

    with db() as c:
        ln = c.execute(
            "SELECT harga_satuan, total FROM inv_movement_lines WHERE header_kode=? AND branch_id=?",
            (mv_kode, BRANCH_2),
        ).fetchone()
        assert ln["harga_satuan"] == 400_000
        assert ln["total"] == 800_000

        val_b2 = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode=? AND branch_id=?",
            ("MAT-X1", BRANCH_2),
        ).fetchone()
        assert float(val_b2["qty_on_hand"]) == pytest.approx(6.0)
        assert val_b2["inventory_value_sen"] == 2_400_000

        # Cabang 1 tidak boleh ikut berubah
        val_b1 = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode=? AND branch_id=?",
            ("MAT-X1", BRANCH_1),
        ).fetchone()
        assert float(val_b1["qty_on_hand"]) == pytest.approx(10.0)
        assert val_b1["inventory_value_sen"] == 2_500_000


def test_fallback_last_out_option_2b_and_fail_closed_without_history(wave4b_env):
    """2) Saat valuasi gudang cabang = 0, fallback ke OUT POSTED terakhir cabang (prioritas cost_center sama); tolak 400 bila tidak ada riwayat."""
    # Prioritas proyek sama: PRJ-B1 -> OUT-B2-02 (320_000 sen = Rp 3.200)
    res_same_cc = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-16",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-GHOST", "qty": 3}],
        },
    )
    assert res_same_cc.status_code == 200, res_same_cc.text
    assert Decimal(str(res_same_cc.json()["total_value"])) == Decimal("9600.00")

    # Reset valuasi MAT-GHOST di Cabang 2 agar uji fallback proyek tanpa OUT tetap menguji jalur prioritas 2
    with db() as c:
        c.execute(
            "DELETE FROM inv_valuation_balances WHERE inv_item_kode='MAT-GHOST' AND branch_id=?",
            (BRANCH_2,),
        )

    # Proyek tanpa OUT sendiri (PRJ-B3) -> fallback OUT POSTED terakhir cabang 2 (OUT-B2-03, 550_000 sen = Rp 5.500)
    res_branch_fallback = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-17",
            "cost_center": "PRJ-B3",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-GHOST", "qty": 2}],
        },
    )
    assert res_branch_fallback.status_code == 200, res_branch_fallback.text
    assert Decimal(str(res_branch_fallback.json()["total_value"])) == Decimal("11000.00")

    # Tanpa valuasi dan tanpa riwayat OUT cabang -> wajib tolak HTTP 400 (jangan pakai inv_items.harga_beli_wa)
    res_no_hist = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-18",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-NOVAL", "qty": 1}],
        },
    )
    assert res_no_hist.status_code == 400, res_no_hist.text


def test_optional_override_and_psak14_upper_bound_guard(wave4b_env):
    """3) Override <= ref atau saat ref == 0 diterima; override > ref atau <= 0 ditolak tanpa efek samping."""
    # Override lebih rendah dari WA (3000 <= 4000) -> diterima
    res_low = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-19",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 2, "harga_satuan": "3000"}],
        },
    )
    assert res_low.status_code == 200, res_low.text
    assert Decimal(str(res_low.json()["total_value"])) == Decimal("6000.00")

    # Override saat ref_cost_sen == 0 (MAT-NOVAL) -> diterima
    res_zero_ref = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-19",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-NOVAL", "qty": 2, "harga_satuan": "1250.50"}],
        },
    )
    assert res_zero_ref.status_code == 200, res_zero_ref.text
    assert Decimal(str(res_zero_ref.json()["total_value"])) == Decimal("2501.00")

    # Catat snapshot sebelum override ditolak
    with db() as c:
        mv_count_before = c.execute("SELECT COUNT(*) FROM inv_movements").scalar()
        jh_count_before = c.execute("SELECT COUNT(*) FROM journal_header").scalar()
        val_before = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='MAT-X1' AND branch_id=?",
            (BRANCH_2,),
        ).fetchone()

    # Override melebihi WA/ref cabang -> wajib ditolak HTTP 400 (0 efek samping)
    res_over = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-20",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 1, "harga_satuan": "4500"}],
        },
    )
    assert res_over.status_code == 400, res_over.text

    # Override melebihi fallback OUT ref (MAT-GHOST PRJ-B1 ref=3200) -> wajib ditolak HTTP 400
    res_over_out = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-20",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-GHOST", "qty": 1, "harga_satuan": "3500"}],
        },
    )
    assert res_over_out.status_code == 400, res_over_out.text

    with db() as c:
        assert c.execute("SELECT COUNT(*) FROM inv_movements").scalar() == mv_count_before
        assert c.execute("SELECT COUNT(*) FROM journal_header").scalar() == jh_count_before
        val_after = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='MAT-X1' AND branch_id=?",
            (BRANCH_2,),
        ).fetchone()
        assert val_after == val_before

    # Override <= 0 -> ditolak 400/422
    for bad_price in [0, -100]:
        res_bad = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": "2026-10-20",
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-X1", "qty": 1, "harga_satuan": bad_price}],
            },
        )
        assert res_bad.status_code in (400, 422), res_bad.text


def test_category_coa_resolution_master_guards_and_date_validation(wave4b_env):
    """4) Resolusi COA kategori jalan meski settings global kosong; lokasi/CC nonaktif, COA non-leaf, dan tanggal invalid ditolak 400."""
    # Kosongkan settings global inv_coa_persediaan & inv_coa_hpp
    with db() as c:
        c.execute("UPDATE settings SET value='' WHERE key IN ('inv_coa_persediaan', 'inv_coa_hpp')")

    # Kategori terisi COA leaf -> tetap berhasil
    res_cat = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-KHUSUS", "qty": 2, "harga_satuan": "1500"}],
        },
    )
    assert res_cat.status_code == 200, res_cat.text
    mv_kode = res_cat.json()["movement_kode"]
    with db() as c:
        coas = {
            r["coa_kode"]
            for r in c.execute("SELECT coa_kode FROM journal_lines WHERE header_kode=?", (mv_kode,)).fetchall()
        }
        assert coas == {"BS-INV-CAT", "PL-HPP-CAT"}

    # Kategori kosong & global kosong -> ditolak HTTP 400
    res_no_coa = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-NOVAL", "qty": 1, "harga_satuan": "1500"}],
        },
    )
    assert res_no_coa.status_code == 400, res_no_coa.text

    # Kembalikan global settings untuk menguji guard lainnya
    with db() as c:
        c.execute("UPDATE settings SET value='BS-INV-GLOB' WHERE key='inv_coa_persediaan'")
        c.execute("UPDATE settings SET value='PL-HPP-GLOB' WHERE key='inv_coa_hpp'")

    # Lokasi nonaktif -> ditolak HTTP 400
    res_loc_off = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B-OFF",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 1}],
        },
    )
    assert res_loc_off.status_code == 400, res_loc_off.text

    # Cost center nonaktif -> ditolak HTTP 400
    res_cc_off = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B-OFF",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 1}],
        },
    )
    assert res_cc_off.status_code == 400, res_cc_off.text

    # COA non-leaf -> ditolak HTTP 400
    res_non_leaf = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-BADLEAF", "qty": 1, "harga_satuan": "1000"}],
        },
    )
    assert res_non_leaf.status_code == 400, res_non_leaf.text

    # Format tanggal invalid -> ditolak HTTP 400
    for bad_date in ["2026/10/21", "2026-02-30", "invalid-date"]:
        res_bad_date = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": bad_date,
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-X1", "qty": 1}],
            },
        )
        assert res_bad_date.status_code == 400, res_bad_date.text


def test_journal_cost_center_bs_vs_pl_and_actor_trace(wave4b_env):
    """5) DR Persediaan (BS) memiliki cost_center IS NULL; CR HPP (PL) memiliki cost_center proyek; created_by = actor; Debit == Kredit."""
    res = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-22",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-KHUSUS", "qty": 3, "harga_satuan": "2000"}],
        },
    )
    assert res.status_code == 200, res.text
    jnl_kode = res.json()["journal_kode"]

    with db() as c:
        jh = c.execute("SELECT created_by, is_void FROM journal_header WHERE kode=?", (jnl_kode,)).fetchone()
        assert jh["created_by"] == ACTOR
        assert jh["is_void"] == 0

        jls = c.execute(
            "SELECT coa_kode, debit, kredit, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (jnl_kode,),
        ).fetchall()
        assert len(jls) == 2
        dr_line = next(l for l in jls if l["debit"] > 0)
        cr_line = next(l for l in jls if l["kredit"] > 0)

        assert dr_line["coa_kode"] == "BS-INV-CAT"
        assert dr_line["debit"] == 600_000
        assert dr_line["kredit"] == 0
        assert dr_line["cost_center"] is None

        assert cr_line["coa_kode"] == "PL-HPP-CAT"
        assert cr_line["kredit"] == 600_000
        assert cr_line["debit"] == 0
        assert cr_line["cost_center"] == "PRJ-B1"

        assert sum(l["debit"] for l in jls) == sum(l["kredit"] for l in jls)


def test_void_return_json_body_contract_and_reversal_integrity(wave4b_env):
    """6) Void retur wajib JSON VoidReturnBody non-kosong; mengembalikan stok, valuasi, jurnal balik, metadata update, audit_log; gagal 400 bila stok terpakai."""
    # Buat retur dulu
    create_res = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-23",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 2}],
        },
    )
    assert create_res.status_code == 200, create_res.text
    mv_kode = create_res.json()["movement_kode"]

    # Alasan kosong / spasi -> ditolak HTTP 400
    for empty_reason in ["", "   "]:
        res_empty = wave4b_env.post(
            f"/api/inventory/project-returns/{mv_kode}/void",
            json={"void_reason": empty_reason},
        )
        assert res_empty.status_code == 400, res_empty.text

    # Query param lama tanpa JSON body -> ditolak (422)
    res_query_only = wave4b_env.post(
        f"/api/inventory/project-returns/{mv_kode}/void?void_reason=alasan_lama",
    )
    assert res_query_only.status_code == 422, res_query_only.text

    # Void valid
    res_void = wave4b_env.post(
        f"/api/inventory/project-returns/{mv_kode}/void",
        json={"void_reason": "  Salah input proyek  "},
    )
    assert res_void.status_code == 200, res_void.text

    with db() as c:
        mv = c.execute(
            "SELECT status, void_reason, void_by, void_at, updated_at, updated_by, version "
            "FROM inv_movements WHERE kode=?",
            (mv_kode,),
        ).fetchone()
        assert mv["status"] == "VOID"
        assert mv["void_reason"] == "Salah input proyek"
        assert mv["void_by"] == ACTOR
        assert mv["void_at"]
        assert mv["updated_at"]
        assert mv["updated_by"] == ACTOR
        assert mv["version"] == 2

        stk = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='MAT-X1' AND location_kode='GDG-B1' AND branch_id=?",
            (BRANCH_2,),
        ).fetchone()
        assert float(stk["stok_qty"]) == pytest.approx(4.0)

        val = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='MAT-X1' AND branch_id=?",
            (BRANCH_2,),
        ).fetchone()
        assert float(val["qty_on_hand"]) == pytest.approx(4.0)
        assert val["inventory_value_sen"] == 1_600_000

        jh_orig = c.execute("SELECT is_void, void_reason FROM journal_header WHERE kode=?", (mv_kode,)).fetchone()
        assert jh_orig["is_void"] == 1
        assert jh_orig["void_reason"] == "Salah input proyek"

        jh_rev = c.execute(
            "SELECT created_by, reversal_of_kode FROM journal_header WHERE kode=?",
            (f"REV-{mv_kode}",),
        ).fetchone()
        assert jh_rev is not None
        assert jh_rev["created_by"] == ACTOR
        assert jh_rev["reversal_of_kode"] == mv_kode

        aud = c.execute(
            "SELECT new_value, user FROM audit_log "
            "WHERE table_name='inv_movements' AND record_id=? AND action='UPDATE' "
            "ORDER BY id DESC LIMIT 1",
            (mv_kode,),
        ).fetchone()
        assert aud["user"] == ACTOR
        assert json.loads(aud["new_value"])["void_reason"] == "Salah input proyek"

    # Buat retur kedua lalu kurangi stok gudang seolah sudah terpakai -> void wajib gagal HTTP 400
    create_res2 = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-24",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 3}],
        },
    )
    assert create_res2.status_code == 200, create_res2.text
    mv_kode_2 = create_res2.json()["movement_kode"]

    with db() as c:
        c.execute(
            "UPDATE inv_stock_balances SET stok_qty = 1.0 WHERE inv_item_kode='MAT-X1' AND location_kode='GDG-B1' AND branch_id=?",
            (BRANCH_2,),
        )

    res_void_fail = wave4b_env.post(
        f"/api/inventory/project-returns/{mv_kode_2}/void",
        json={"void_reason": "Uji stok terpakai"},
    )
    assert res_void_fail.status_code == 400, res_void_fail.text
```

---

## 3. Output Mentah Penuh Pytest — Foto Sebelum

Perintah: `py -m pytest tests/test_wave4b_project_material_return.py -v`

```text
Command exited with code 1.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave4b_project_material_return.py::test_branch_valuation_and_cross_branch_item_isolation FAILED [ 16%]
tests/test_wave4b_project_material_return.py::test_fallback_last_out_option_2b_and_fail_closed_without_history FAILED [ 33%]
tests/test_wave4b_project_material_return.py::test_optional_override_and_psak14_upper_bound_guard FAILED [ 50%]
tests/test_wave4b_project_material_return.py::test_category_coa_resolution_master_guards_and_date_validation FAILED [ 66%]
tests/test_wave4b_project_material_return.py::test_journal_cost_center_bs_vs_pl_and_actor_trace FAILED [ 83%]
tests/test_wave4b_project_material_return.py::test_void_return_json_body_contract_and_reversal_integrity FAILED [100%]

================================== FAILURES ===================================
____________ test_branch_valuation_and_cross_branch_item_isolation ____________

wave4b_env = <starlette.testclient.TestClient object at 0x000001F57F816BA0>

    def test_branch_valuation_and_cross_branch_item_isolation(wave4b_env):
        """1) Pakai WA inv_valuation_balances cabang aktif (bukan inv_items.harga_beli_wa global) & izinkan item dari cabang lain."""
        res = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": "2026-10-15",
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "keterangan": "Retur cabang 2",
                "lines": [{"inv_item_kode": "MAT-X1", "qty": 2}],
            },
        )
>       assert res.status_code == 200, res.text
E       AssertionError: {"detail":"Item 'MAT-X1' tidak ditemukan atau tidak aktif di cabang ini."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave4b_project_material_return.py:239: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py", line 149, in create_project_material_return
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Item 'MAT-X1' tidak ditemukan atau tidak aktif di cabang ini.
______ test_fallback_last_out_option_2b_and_fail_closed_without_history _______

wave4b_env = <starlette.testclient.TestClient object at 0x000001F57F68BD90>

    def test_fallback_last_out_option_2b_and_fail_closed_without_history(wave4b_env):
        """2) Saat valuasi gudang cabang = 0, fallback ke OUT POSTED terakhir cabang (prioritas cost_center sama); tolak 400 bila tidak ada riwayat."""
        # Prioritas proyek sama: PRJ-B1 -> OUT-B2-02 (320_000 sen = Rp 3.200)
        res_same_cc = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": "2026-10-16",
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-GHOST", "qty": 3}],
            },
        )
>       assert res_same_cc.status_code == 200, res_same_cc.text
E       AssertionError: {"detail":"Item 'MAT-GHOST' tidak ditemukan atau tidak aktif di cabang ini."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave4b_project_material_return.py:282: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py", line 149, in create_project_material_return
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Item 'MAT-GHOST' tidak ditemukan atau tidak aktif di cabang ini.
_____________ test_optional_override_and_psak14_upper_bound_guard _____________

wave4b_env = <starlette.testclient.TestClient object at 0x000001F57F9B3C50>

    def test_optional_override_and_psak14_upper_bound_guard(wave4b_env):
        """3) Override <= ref atau saat ref == 0 diterima; override > ref atau <= 0 ditolak tanpa efek samping."""
        # Override lebih rendah dari WA (3000 <= 4000) -> diterima
        res_low = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": "2026-10-19",
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-X1", "qty": 2, "harga_satuan": "3000"}],
            },
        )
>       assert res_low.status_code == 200, res_low.text
E       AssertionError: {"detail":"Item 'MAT-X1' tidak ditemukan atau tidak aktif di cabang ini."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave4b_project_material_return.py:330: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py", line 149, in create_project_material_return
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Item 'MAT-X1' tidak ditemukan atau tidak aktif di cabang ini.
_______ test_category_coa_resolution_master_guards_and_date_validation ________

wave4b_env = <starlette.testclient.TestClient object at 0x000001F57F8CAFD0>

    def test_category_coa_resolution_master_guards_and_date_validation(wave4b_env):
        """4) Resolusi COA kategori jalan meski settings global kosong; lokasi/CC nonaktif, COA non-leaf, dan tanggal invalid ditolak 400."""
        # Kosongkan settings global inv_coa_persediaan & inv_coa_hpp
        with db() as c:
            c.execute("UPDATE settings SET value='' WHERE key IN ('inv_coa_persediaan', 'inv_coa_hpp')")
    
        # Kategori terisi COA leaf -> tetap berhasil
        res_cat = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": "2026-10-21",
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-KHUSUS", "qty": 2, "harga_satuan": "1500"}],
            },
        )
>       assert res_cat.status_code == 200, res_cat.text
E       AssertionError: {"detail":"COA Persediaan atau COA HPP belum dikonfigurasi di Pengaturan. Harap isi 'inv_coa_persediaan' dan 'inv_coa_hpp'."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave4b_project_material_return.py:418: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py", line 134, in create_project_material_return
    raise HTTPException(
    ...<3 lines>...
    )
fastapi.exceptions.HTTPException: 400: COA Persediaan atau COA HPP belum dikonfigurasi di Pengaturan. Harap isi 'inv_coa_persediaan' dan 'inv_coa_hpp'.
______________ test_journal_cost_center_bs_vs_pl_and_actor_trace ______________

wave4b_env = <starlette.testclient.TestClient object at 0x000001F57FAA9BA0>

    def test_journal_cost_center_bs_vs_pl_and_actor_trace(wave4b_env):
        """5) DR Persediaan (BS) memiliki cost_center IS NULL; CR HPP (PL) memiliki cost_center proyek; created_by = actor; Debit == Kredit."""
        res = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": "2026-10-22",
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-KHUSUS", "qty": 3, "harga_satuan": "2000"}],
            },
        )
>       assert res.status_code == 200, res.text
E       AssertionError: {"detail":"Item 'MAT-KHUSUS' tidak ditemukan atau tidak aktif di cabang ini."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave4b_project_material_return.py:505: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py", line 149, in create_project_material_return
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Item 'MAT-KHUSUS' tidak ditemukan atau tidak aktif di cabang ini.
_________ test_void_return_json_body_contract_and_reversal_integrity __________

wave4b_env = <starlette.testclient.TestClient object at 0x000001F57F7A79B0>

    def test_void_return_json_body_contract_and_reversal_integrity(wave4b_env):
        """6) Void retur wajib JSON VoidReturnBody non-kosong; mengembalikan stok, valuasi, jurnal balik, metadata update, audit_log; gagal 400 bila stok terpakai."""
        # Buat retur dulu
        create_res = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": "2026-10-23",
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-X1", "qty": 2}],
            },
        )
>       assert create_res.status_code == 200, create_res.text
E       AssertionError: {"detail":"Item 'MAT-X1' tidak ditemukan atau tidak aktif di cabang ini."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave4b_project_material_return.py:546: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py", line 149, in create_project_material_return
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Item 'MAT-X1' tidak ditemukan atau tidak aktif di cabang ini.
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave4b_project_material_return.py: 24 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave4b_project_material_return.py: 66 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave4b_project_material_return.py::test_branch_valuation_and_cross_branch_item_isolation
FAILED tests/test_wave4b_project_material_return.py::test_fallback_last_out_option_2b_and_fail_closed_without_history
FAILED tests/test_wave4b_project_material_return.py::test_optional_override_and_psak14_upper_bound_guard
FAILED tests/test_wave4b_project_material_return.py::test_category_coa_resolution_master_guards_and_date_validation
FAILED tests/test_wave4b_project_material_return.py::test_journal_cost_center_bs_vs_pl_and_actor_trace
FAILED tests/test_wave4b_project_material_return.py::test_void_return_json_body_contract_and_reversal_integrity
====================== 6 failed, 1164 warnings in 27.98s ======================
```

---

## 4. Output Mentah Penuh Pytest — Foto Sesudah

Perintah: `py -m pytest tests/test_wave4b_project_material_return.py -v`

```text
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave4b_project_material_return.py::test_branch_valuation_and_cross_branch_item_isolation PASSED [ 16%]
tests/test_wave4b_project_material_return.py::test_fallback_last_out_option_2b_and_fail_closed_without_history PASSED [ 33%]
tests/test_wave4b_project_material_return.py::test_optional_override_and_psak14_upper_bound_guard PASSED [ 50%]
tests/test_wave4b_project_material_return.py::test_category_coa_resolution_master_guards_and_date_validation PASSED [ 66%]
tests/test_wave4b_project_material_return.py::test_journal_cost_center_bs_vs_pl_and_actor_trace PASSED [ 83%]
tests/test_wave4b_project_material_return.py::test_void_return_json_body_contract_and_reversal_integrity PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave4b_project_material_return.py: 24 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave4b_project_material_return.py: 76 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 6 passed, 1174 warnings in 8.01s =======================
```
