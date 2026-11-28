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


@router.get("/inventory/project-returns")
def list_project_material_returns(
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    cost_center: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Daftar transaksi Pengembalian Material Proyek milik cabang aktif."""
    from fastapi.params import Param
    if isinstance(from_date, Param):
        from_date = from_date.default
    if isinstance(to_date, Param):
        to_date = to_date.default
    if isinstance(cost_center, Param):
        cost_center = cost_center.default
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        params: list = [branch_id]
        filters = ["m.branch_id = ?", "m.ref_dokumen LIKE 'RETURN-%'"]

        if from_date:
            filters.append("m.tgl_transaksi >= ?")
            params.append(from_date)
        if to_date:
            filters.append("m.tgl_transaksi <= ?")
            params.append(to_date)
        if cost_center:
            filters.append("m.cost_center = ?")
            params.append(cost_center)

        where = " AND ".join(filters)
        sql = f"""
            SELECT m.kode, m.tgl_transaksi, m.status, m.cost_center,
                   m.location_kode, m.keterangan, m.created_by,
                   COALESCE(SUM(ml.total), 0) AS total_value_sen
              FROM inv_movements m
              LEFT JOIN inv_movement_lines ml ON ml.header_kode = m.kode
             WHERE {where}
             GROUP BY m.kode
             ORDER BY m.tgl_transaksi DESC, m.kode DESC
             LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        result = rows(c.execute(sql, params).fetchall())
        return [
            {
                **dict(r),
                "total_value": from_sen(r["total_value_sen"]),
            }
            for r in result
        ]


@router.get("/inventory/project-returns/{mv_kode}")
def get_project_material_return(
    mv_kode: str,
    user: dict = Depends(get_current_user),
):
    """Detail satu transaksi Pengembalian Material Proyek."""
    with db() as c:
        branch_id = get_current_branch_id(c)
        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode=? AND branch_id=? AND ref_dokumen LIKE 'RETURN-%'",
            (mv_kode, branch_id),
        ).fetchone())
        if not mv:
            raise HTTPException(404, f"Return movement '{mv_kode}' tidak ditemukan.")

        mv_lines = rows(c.execute(
            """SELECT ml.*, i.nama AS item_nama, i.satuan
                 FROM inv_movement_lines ml
                 JOIN inv_items i ON i.kode = ml.inv_item_kode
                WHERE ml.header_kode = ? AND ml.branch_id = ?""",
            (mv_kode, branch_id),
        ).fetchall())

        return {
            **dict(mv),
            "lines": [
                {
                    **dict(ln),
                    "total_display": from_sen(ln["total"]),
                    "harga_satuan_display": from_sen(ln["harga_satuan"]),
                }
                for ln in mv_lines
            ],
        }
