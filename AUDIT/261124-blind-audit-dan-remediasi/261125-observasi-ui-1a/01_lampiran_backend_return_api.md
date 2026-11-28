# Lampiran 01 — Kontrak Backend Aktif Retur Material Proyek (Verbatim)

Berkas ini memuat bukti kode sumber aktif secara utuh tanpa pemotongan (`...`) untuk `routes/inventory_return_api.py`, pendaftaran router & guard di `routes/__init__.py` serta `main.py`, dan fungsi guard/helper yang dipanggil langsung.

---

## 1. `routes/inventory_return_api.py` (Baris 1–575, Utuh)

```python
   1: # routes/inventory_return_api.py — WS-7: Project Material Return-to-Stock
   2: # ══════════════════════════════════════════════════════════════════════════════
   3: # Merekam pengembalian material proyek ke gudang sebagai transaksi inventori
   4: # resmi: movement IN → stok bertambah → valuator diperbarui → jurnal seimbang.
   5: # Valuation basis: WA cabang aktif (inv_valuation_balances) -> fallback OUT POSTED terakhir -> override berpagar PSAK 14.
   6: # Actor: Depends(get_current_user) — Zero-Trust, fail-closed.
   7: # Immutable once POSTED; void hanya via endpoint /void.
   8: # ══════════════════════════════════════════════════════════════════════════════
   9: 
  10: from typing import List, Optional
  11: from datetime import datetime
  12: from core.time_helper import get_current_time_str
  13: from decimal import Decimal
  14: 
  15: from fastapi import APIRouter, HTTPException, Depends, Query
  16: from pydantic import BaseModel, field_validator
  17: 
  18: from core.db_adapter import db, row, rows
  19: from core.auth import get_current_user
  20: from core.money import from_sen, to_sen
  21: from core.settings import (
  22:     assert_leaf_coa,
  23:     get_current_branch_id,
  24:     require_inventory_enabled,
  25:     resolve_inventory_item_accounts,
  26: )
  27: from core.numbering import generate_kode
  28: from core.utils import _require_iso_date, check_period_lock, normalize_limit_offset
  29: from core.audit_service import write_audit
  30: from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
  31: from core.enums import SystemModule, TransactionStatus
  32: from core.inventory_valuation import (
  33:     _quantize_qty,
  34:     _round_half_up_sen,
  35:     adjust_location_stock_balance,
  36:     apply_receipt,
  37:     get_valuation_unit_cost_sen,
  38:     reverse_movement_value,
  39:     upsert_stock_balance,
  40: )
  41: 
  42: router = APIRouter(prefix="/api", tags=["inventory_return"])
  43: 
  44: 
  45: # ── PYDANTIC MODELS ───────────────────────────────────────────────────────────
  46: 
  47: class MaterialReturnLineBody(BaseModel):
  48:     inv_item_kode: str
  49:     qty: float
  50:     harga_satuan: Optional[Decimal] = None
  51:     keterangan: str = ""
  52: 
  53:     @field_validator("qty")
  54:     @classmethod
  55:     def qty_must_be_positive(cls, v: float) -> float:
  56:         if v <= 0:
  57:             raise ValueError("Kuantitas harus lebih besar dari 0.")
  58:         return v
  59: 
  60:     @field_validator("harga_satuan")
  61:     @classmethod
  62:     def harga_satuan_must_be_positive(cls, v: Optional[Decimal]) -> Optional[Decimal]:
  63:         if v is not None:
  64:             if not v.is_finite() or v <= 0:
  65:                 raise ValueError("Harga satuan harus lebih besar dari 0.")
  66:         return v
  67: 
  68: 
  69: class MaterialReturnBody(BaseModel):
  70:     kode: str = ""                      # kosong = auto-generate
  71:     tanggal: str
  72:     cost_center: str                    # Proyek sumber pengembalian (wajib)
  73:     location_kode: str                  # Gudang tujuan (wajib)
  74:     keterangan: str = ""
  75:     lines: List[MaterialReturnLineBody]
  76: 
  77:     @field_validator("cost_center", "location_kode", mode="before")
  78:     @classmethod
  79:     def must_not_be_blank(cls, v: str) -> str:
  80:         if not v or not v.strip():
  81:             raise ValueError("Field ini tidak boleh kosong.")
  82:         return v.strip()
  83: 
  84:     @field_validator("lines")
  85:     @classmethod
  86:     def lines_must_not_be_empty(cls, v: List) -> List:
  87:         if not v:
  88:             raise ValueError("Minimal satu baris item harus disertakan.")
  89:         return v
  90: 
  91: 
  92: class VoidReturnBody(BaseModel):
  93:     void_reason: str = ""
  94: 
  95: 
  96: # ── ENDPOINTS ─────────────────────────────────────────────────────────────────
  97: 
  98: @router.post("/inventory/project-returns")
  99: def create_project_material_return(
 100:     body: MaterialReturnBody,
 101:     user: dict = Depends(get_current_user),
 102: ):
 103:     """Buat transaksi Pengembalian Material Proyek ke Gudang.
 104: 
 105:     Efek wajib (atomic, fail-closed):
 106:       1. INSERT inv_movements (jenis=IN, POSTED, cost_center=proyek sumber)
 107:       2. INSERT inv_movement_lines (qty, total=qty × unit_cost_sen)
 108:       3. UPDATE inv_stock_balances (stok bertambah)
 109:       4. apply_receipt → inv_valuation_balances (WA diperbarui)
 110:       5. write_journal DR Persediaan / CR HPP/Proyek
 111:     """
 112:     actor = user.get("username") if isinstance(user, dict) else None
 113:     if not actor:
 114:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
 115: 
 116:     _require_iso_date(body.tanggal)
 117: 
 118:     with db() as c:
 119:         require_inventory_enabled(c)
 120:         branch_id = get_current_branch_id(c)
 121: 
 122:         # ── GUARD: Periode lock ───────────────────────────────────────────────
 123:         check_period_lock(c, body.tanggal)
 124: 
 125:         # ── GUARD: Cost center (proyek sumber) harus ada & aktif ─────────────
 126:         cc = row(c.execute(
 127:             "SELECT kode FROM cost_centers WHERE kode=? AND branch_id=? AND is_active=1",
 128:             (body.cost_center, branch_id),
 129:         ).fetchone())
 130:         if not cc:
 131:             raise HTTPException(
 132:                 400,
 133:                 f"Cost center / proyek '{body.cost_center}' tidak ditemukan atau tidak aktif di cabang ini.",
 134:             )
 135: 
 136:         # ── GUARD: Lokasi gudang tujuan harus ada & aktif ────────────────────
 137:         loc = row(c.execute(
 138:             "SELECT kode FROM inv_locations WHERE kode=? AND branch_id=? AND is_active=1",
 139:             (body.location_kode, branch_id),
 140:         ).fetchone())
 141:         if not loc:
 142:             raise HTTPException(
 143:                 400,
 144:                 f"Lokasi gudang '{body.location_kode}' tidak ditemukan atau tidak aktif di cabang ini.",
 145:             )
 146: 
 147:         # ── Validasi semua baris sebelum memulai mutasi ───────────────────────
 148:         prepared: list = []
 149:         for line in body.lines:
 150:             item = row(c.execute(
 151:                 "SELECT kode, nama, jenis, category_kode "
 152:                 "FROM inv_items WHERE kode=? AND is_active=1",
 153:                 (line.inv_item_kode,),
 154:             ).fetchone())
 155:             if not item:
 156:                 raise HTTPException(
 157:                     400,
 158:                     f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.",
 159:                 )
 160:             if item["jenis"] == "JASA":
 161:                 raise HTTPException(
 162:                     400,
 163:                     f"Item '{line.inv_item_kode}' berjenis JASA dan tidak memiliki stok fisik. "
 164:                     "Pengembalian JASA tidak diizinkan.",
 165:                 )
 166: 
 167:             # Prioritas 1: Valuasi Moving Weighted Average cabang aktif
 168:             ref_cost_sen: int = int(get_valuation_unit_cost_sen(c, item["kode"], branch_id) or 0)
 169: 
 170:             # Prioritas 2: Fallback ke mutasi OUT POSTED terakhir pada cabang aktif
 171:             # (prioritaskan mutasi untuk cost_center proyek yang sama terlebih dahulu)
 172:             if ref_cost_sen <= 0:
 173:                 last_out = row(c.execute(
 174:                     """SELECT ml.harga_satuan
 175:                          FROM inv_movement_lines ml
 176:                          JOIN inv_movements m ON m.kode = ml.header_kode
 177:                         WHERE m.branch_id = ?
 178:                           AND ml.branch_id = ?
 179:                           AND UPPER(m.status) = 'POSTED'
 180:                           AND UPPER(m.jenis) = 'OUT'
 181:                           AND ml.inv_item_kode = ?
 182:                           AND ml.harga_satuan > 0
 183:                         ORDER BY CASE WHEN m.cost_center = ? THEN 0 ELSE 1 END,
 184:                                  m.tgl_transaksi DESC,
 185:                                  m.kode DESC,
 186:                                  ml.id DESC
 187:                         LIMIT 1""",
 188:                     (branch_id, branch_id, item["kode"], body.cost_center),
 189:                 ).fetchone())
 190:                 if last_out:
 191:                     ref_cost_sen = int(last_out["harga_satuan"] or 0)
 192: 
 193:             # Resolusi harga satuan akhir + Pagar Batas Atas PSAK 14
 194:             if line.harga_satuan is None:
 195:                 if ref_cost_sen <= 0:
 196:                     raise HTTPException(
 197:                         400,
 198:                         f"Valuasi cabang dan riwayat harga keluar untuk item '{line.inv_item_kode}' "
 199:                         "belum tersedia; pengguna wajib mengisi harga_satuan retur yang diotorisasi.",
 200:                     )
 201:                 unit_cost_sen = ref_cost_sen
 202:             else:
 203:                 try:
 204:                     override_sen = to_sen(line.harga_satuan)
 205:                 except ValueError as exc:
 206:                     raise HTTPException(400, str(exc))
 207:                 if override_sen <= 0:
 208:                     raise HTTPException(
 209:                         400,
 210:                         f"Harga satuan item '{line.inv_item_kode}' harus lebih besar dari 0.",
 211:                     )
 212:                 if ref_cost_sen > 0 and override_sen > ref_cost_sen:
 213:                     raise HTTPException(
 214:                         400,
 215:                         f"Nilai override retur item '{line.inv_item_kode}' ({from_sen(override_sen)}) "
 216:                         f"tidak boleh melebihi biaya perolehan/WA historis cabang ({from_sen(ref_cost_sen)}) "
 217:                         "agar tidak menggelembungkan nilai persediaan.",
 218:                     )
 219:                 unit_cost_sen = override_sen
 220: 
 221:             qty_dec = _quantize_qty(line.qty)
 222:             qty = float(qty_dec)
 223:             total_sen: int = _round_half_up_sen(Decimal(unit_cost_sen) * qty_dec)
 224: 
 225:             # ── GUARD: total nilai > 0 ────────────────────────────────────────
 226:             if total_sen <= 0:
 227:                 raise HTTPException(
 228:                     400,
 229:                     f"Total nilai pengembalian item '{line.inv_item_kode}' harus lebih besar dari 0.",
 230:                 )
 231: 
 232:             harga_satuan = unit_cost_sen
 233: 
 234:             item_coa_persediaan, item_coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
 235:             if not item_coa_persediaan or not item_coa_hpp:
 236:                 raise HTTPException(
 237:                     400,
 238:                     f"COA Persediaan atau COA HPP untuk item '{line.inv_item_kode}' belum dikonfigurasi "
 239:                     "pada kategori item maupun Pengaturan global.",
 240:                 )
 241:             assert_leaf_coa(c, item_coa_persediaan, "COA Persediaan")
 242:             assert_leaf_coa(c, item_coa_hpp, "COA HPP")
 243: 
 244:             prepared.append({
 245:                 "item": item,
 246:                 "qty": qty,
 247:                 "total_sen": total_sen,
 248:                 "harga_satuan": harga_satuan,
 249:                 "coa_persediaan": item_coa_persediaan,
 250:                 "coa_hpp": item_coa_hpp,
 251:                 "keterangan": line.keterangan or body.keterangan,
 252:             })
 253: 
 254:         # ── Generate kode movement ────────────────────────────────────────────
 255:         mv_kode = body.kode.strip() if body.kode.strip() else generate_kode(
 256:             c, "inv_movement", transaction_date=body.tanggal
 257:         )
 258: 
 259:         now_str = get_current_time_str()
 260: 
 261:         # ── INSERT inv_movements header ───────────────────────────────────────
 262:         c.execute(
 263:             """INSERT INTO inv_movements
 264:                    (kode, tgl_transaksi, jenis, ref_dokumen, status,
 265:                     cost_center, keterangan, location_kode,
 266:                     created_at, created_by, branch_id)
 267:                VALUES (?, ?, 'IN', ?, 'POSTED', ?, ?, ?, ?, ?, ?)""",
 268:             (
 269:                 mv_kode, body.tanggal,
 270:                 f"RETURN-{mv_kode}",        # ref_dokumen — self-referencing return
 271:                 body.cost_center,
 272:                 body.keterangan,
 273:                 body.location_kode,
 274:                 now_str, actor, branch_id,
 275:             ),
 276:         )
 277: 
 278:         # ── Per-line mutations ────────────────────────────────────────────────
 279:         jnl_lines: list = []
 280:         total_value_sen = 0
 281: 
 282:         for idx, p in enumerate(prepared, start=1):
 283:             item_kode = p["item"]["kode"]
 284:             qty = p["qty"]
 285:             total_sen = p["total_sen"]
 286:             harga_satuan = p["harga_satuan"]
 287: 
 288:             # INSERT inv_movement_lines
 289:             c.execute(
 290:                 """INSERT INTO inv_movement_lines
 291:                        (header_kode, id, inv_item_kode, qty,
 292:                         harga_satuan, total, keterangan, branch_id, location_kode)
 293:                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
 294:                 (
 295:                     mv_kode, idx, item_kode, qty,
 296:                     harga_satuan, total_sen,
 297:                     p["keterangan"], branch_id, body.location_kode,
 298:                 ),
 299:             )
 300: 
 301:             # ==============================================================================
 302:             # [CONSOLIDATED TO core.inventory_valuation.upsert_stock_balance]
 303:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 304:             # c.execute(
 305:             #     "INSERT INTO inv_stock_balances "
 306:             #     "(inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?,?,?,?) "
 307:             #     "ON CONFLICT(inv_item_kode, location_kode, branch_id) "
 308:             #     "DO UPDATE SET stok_qty = stok_qty + ?",
 309:             #     (item_kode, body.location_kode, branch_id, qty, qty),
 310:             # )
 311:             # ==============================================================================
 312:             upsert_stock_balance(
 313:                 c,
 314:                 item_kode=item_kode,
 315:                 location_kode=body.location_kode,
 316:                 branch_id=branch_id,
 317:                 qty_delta=qty,
 318:             )
 319: 
 320:             # Valuator: apply_receipt (WS-2 wiring — receive_value → WA update)
 321:             apply_receipt(c, item_kode=item_kode, branch_id=branch_id, qty=qty, total_cost_sen=total_sen)
 322: 
 323:             # Accumulate journal lines
 324:             jnl_lines.append(JournalLine(
 325:                 coa_kode=p["coa_persediaan"],
 326:                 debit=from_sen(total_sen),
 327:                 cost_center="",
 328:                 keterangan=f"Pengembalian material proyek {body.cost_center}",
 329:             ))
 330:             jnl_lines.append(JournalLine(
 331:                 coa_kode=p["coa_hpp"],
 332:                 kredit=from_sen(total_sen),
 333:                 cost_center=body.cost_center,
 334:                 keterangan=f"Balik biaya proyek {body.cost_center}: {item_kode}",
 335:             ))
 336:             total_value_sen += total_sen
 337: 
 338:         # ── Write balanced journal ────────────────────────────────────────────
 339:         jnl_kode = write_journal(c, JournalPayload(
 340:             tanggal=body.tanggal,
 341:             no_dokumen=mv_kode,
 342:             modul=SystemModule.INVENTORY,
 343:             keterangan=f"Return material proyek {body.cost_center} → gudang {body.location_kode}",
 344:             cost_center=body.cost_center,
 345:             source_type="inv_movements",
 346:             source_kode=mv_kode,
 347:             created_by=actor,
 348:             lines=jnl_lines,
 349:         ))
 350: 
 351:         write_audit(
 352:             c, table="inv_movements", record_id=mv_kode,
 353:             action="INSERT", new_value={"kode": mv_kode, "jenis": "IN", "status": "POSTED"},
 354:             user=actor,
 355:         )
 356: 
 357:         return {
 358:             "ok": True,
 359:             "movement_kode": mv_kode,
 360:             "journal_kode": jnl_kode,
 361:             "total_value": from_sen(total_value_sen),
 362:         }
 363: 
 364: 
 365: @router.post("/inventory/project-returns/{mv_kode}/void")
 366: def void_project_material_return(
 367:     mv_kode: str,
 368:     body: VoidReturnBody,
 369:     user: dict = Depends(get_current_user),
 370: ):
 371:     """Void sebuah Pengembalian Material Proyek yang sudah POSTED.
 372: 
 373:     Reversal (atomic, fail-closed):
 374:       1. Validasi movement ada, POSTED, milik cabang ini
 375:       2. reverse_movement_value → valuation dikembalikan
 376:       3. inv_stock_balances dikurangi kembali
 377:       4. void_journal → jurnal dibatalkan
 378:       5. Status movement → VOID
 379:     """
 380:     actor = user.get("username") if isinstance(user, dict) else None
 381:     if not actor:
 382:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
 383: 
 384:     void_reason = (body.void_reason or "").strip()
 385:     if not void_reason:
 386:         raise HTTPException(400, "Alasan pembatalan (void_reason) wajib diisi.")
 387: 
 388:     with db() as c:
 389:         require_inventory_enabled(c)
 390:         branch_id = get_current_branch_id(c)
 391:         c.lock_transaction_key(f"inv-movement:{mv_kode}")
 392: 
 393:         mv = row(c.execute(
 394:             "SELECT * FROM inv_movements WHERE kode=?", (mv_kode,)
 395:         ).fetchone())
 396:         if not mv:
 397:             raise HTTPException(404, f"Movement '{mv_kode}' tidak ditemukan.")
 398: 
 399:         # ── GUARD: Branch isolation ───────────────────────────────────────────
 400:         if mv.get("branch_id") != branch_id:
 401:             raise HTTPException(
 402:                 403,
 403:                 "Void ditolak. Return movement ini milik cabang lain dan tidak dapat "
 404:                 "di-void dari node ini.",
 405:             )
 406: 
 407:         if mv["status"] == TransactionStatus.VOID.value:
 408:             raise HTTPException(400, "Movement sudah di-void.")
 409: 
 410:         # Hanya izinkan void movement yang merupakan return (ref_dokumen berformat RETURN-*)
 411:         if not (mv.get("ref_dokumen") or "").startswith("RETURN-"):
 412:             raise HTTPException(
 413:                 400,
 414:                 "Endpoint ini hanya dapat mem-void transaksi Pengembalian Material Proyek.",
 415:             )
 416: 
 417:         check_period_lock(c, mv["tgl_transaksi"])
 418: 
 419:         mv_lines = rows(c.execute(
 420:             "SELECT * FROM inv_movement_lines WHERE header_kode=? AND branch_id=?",
 421:             (mv_kode, branch_id),
 422:         ).fetchall())
 423: 
 424:         location_kode = mv.get("location_kode") or ""
 425: 
 426:         # ── GUARD: Pre-validate reversal — cek stok cukup ────────────────────
 427:         for ln in mv_lines:
 428:             stk = row(c.execute(
 429:                 "SELECT stok_qty FROM inv_stock_balances "
 430:                 "WHERE inv_item_kode=? AND location_kode=? AND branch_id=?",
 431:                 (ln["inv_item_kode"], location_kode, branch_id),
 432:             ).fetchone())
 433:             available = _quantize_qty(stk["stok_qty"] if stk else 0)
 434:             needed = _quantize_qty(ln["qty"])
 435:             if available - needed < Decimal("0"):
 436:                 raise HTTPException(
 437:                     400,
 438:                     f"Stok item '{ln['inv_item_kode']}' di lokasi '{location_kode}' "
 439:                     f"tidak mencukupi untuk reversal (tersedia: {available}, dibutuhkan: {needed}).",
 440:                 )
 441: 
 442:         # ── Reversal valuasi exact dari movement historis ─────────────────────
 443:         reverse_movement_value(c, original_movement_kode=mv_kode, actor=actor)
 444: 
 445:         # ── Kurangi stock balance ─────────────────────────────────────────────
 446:         for ln in mv_lines:
 447:             needed = _quantize_qty(ln["qty"])
 448:             adjust_location_stock_balance(
 449:                 c,
 450:                 item_kode=ln["inv_item_kode"],
 451:                 location_kode=location_kode,
 452:                 branch_id=branch_id,
 453:                 qty_delta=-needed,
 454:                 require_existing=True,
 455:                 insufficient_status_code=409,
 456:                 insufficient_detail=f"Race condition: stok item '{ln['inv_item_kode']}' berubah saat proses void.",
 457:                 missing_detail=f"Race condition: stok item '{ln['inv_item_kode']}' berubah saat proses void.",
 458:             )
 459: 
 460:         # ── Void jurnal terkait ───────────────────────────────────────────────
 461:         void_journal(c, mv_kode, void_reason, actor)
 462: 
 463:         # ── Update status movement ────────────────────────────────────────────
 464:         now = get_current_time_str()
 465:         c.execute(
 466:             "UPDATE inv_movements "
 467:             "SET status=?, void_reason=?, void_at=?, void_by=?, "
 468:             "updated_at=?, updated_by=?, version = version + 1 "
 469:             "WHERE kode=? AND branch_id=? AND status='POSTED'",
 470:             (TransactionStatus.VOID.value, void_reason, now, actor, now, actor, mv_kode, branch_id),
 471:         )
 472:         if c.rowcount != 1:
 473:             raise HTTPException(409, "Retur material proyek sudah di-void atau berubah status secara konkuren.")
 474: 
 475:         write_audit(
 476:             c, table="inv_movements", record_id=mv_kode,
 477:             action="UPDATE",
 478:             old_value={"status": "POSTED"},
 479:             new_value={"status": "VOID", "void_by": actor, "void_reason": void_reason},
 480:             user=actor,
 481:         )
 482: 
 483:         return {"ok": True, "movement_kode": mv_kode}
 484: 
 485: 
 486: @router.get("/inventory/project-returns")
 487: def list_project_material_returns(
 488:     from_date: Optional[str] = Query(None),
 489:     to_date: Optional[str] = Query(None),
 490:     cost_center: Optional[str] = Query(None),
 491:     limit: int = Query(500, ge=1, le=2000),
 492:     offset: int = Query(0, ge=0),
 493:     user: dict = Depends(get_current_user),
 494: ):
 495:     """Daftar transaksi Pengembalian Material Proyek milik cabang aktif."""
 496:     from fastapi.params import Param
 497:     if isinstance(from_date, Param):
 498:         from_date = from_date.default
 499:     if isinstance(to_date, Param):
 500:         to_date = to_date.default
 501:     if isinstance(cost_center, Param):
 502:         cost_center = cost_center.default
 503:     limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
 504:     with db() as c:
 505:         branch_id = get_current_branch_id(c)
 506:         params: list = [branch_id]
 507:         filters = ["m.branch_id = ?", "m.ref_dokumen LIKE 'RETURN-%'"]
 508: 
 509:         if from_date:
 510:             filters.append("m.tgl_transaksi >= ?")
 511:             params.append(from_date)
 512:         if to_date:
 513:             filters.append("m.tgl_transaksi <= ?")
 514:             params.append(to_date)
 515:         if cost_center:
 516:             filters.append("m.cost_center = ?")
 517:             params.append(cost_center)
 518: 
 519:         where = " AND ".join(filters)
 520:         sql = f"""
 521:             SELECT m.kode, m.tgl_transaksi, m.status, m.cost_center,
 522:                    m.location_kode, m.keterangan, m.created_by,
 523:                    COALESCE(SUM(ml.total), 0) AS total_value_sen
 524:               FROM inv_movements m
 525:               LEFT JOIN inv_movement_lines ml ON ml.header_kode = m.kode
 526:              WHERE {where}
 527:              GROUP BY m.kode
 528:              ORDER BY m.tgl_transaksi DESC, m.kode DESC
 529:              LIMIT ? OFFSET ?
 530:         """
 531:         params.extend([limit, offset])
 532:         result = rows(c.execute(sql, params).fetchall())
 533:         return [
 534:             {
 535:                 **dict(r),
 536:                 "total_value": from_sen(r["total_value_sen"]),
 537:             }
 538:             for r in result
 539:         ]
 540: 
 541: 
 542: @router.get("/inventory/project-returns/{mv_kode}")
 543: def get_project_material_return(
 544:     mv_kode: str,
 545:     user: dict = Depends(get_current_user),
 546: ):
 547:     """Detail satu transaksi Pengembalian Material Proyek."""
 548:     with db() as c:
 549:         branch_id = get_current_branch_id(c)
 550:         mv = row(c.execute(
 551:             "SELECT * FROM inv_movements WHERE kode=? AND branch_id=? AND ref_dokumen LIKE 'RETURN-%'",
 552:             (mv_kode, branch_id),
 553:         ).fetchone())
 554:         if not mv:
 555:             raise HTTPException(404, f"Return movement '{mv_kode}' tidak ditemukan.")
 556: 
 557:         mv_lines = rows(c.execute(
 558:             """SELECT ml.*, i.nama AS item_nama, i.satuan
 559:                  FROM inv_movement_lines ml
 560:                  JOIN inv_items i ON i.kode = ml.inv_item_kode
 561:                 WHERE ml.header_kode = ? AND ml.branch_id = ?""",
 562:             (mv_kode, branch_id),
 563:         ).fetchall())
 564: 
 565:         return {
 566:             **dict(mv),
 567:             "lines": [
 568:                 {
 569:                     **dict(ln),
 570:                     "total_display": from_sen(ln["total"]),
 571:                     "harga_satuan_display": from_sen(ln["harga_satuan"]),
 572:                 }
 573:                 for ln in mv_lines
 574:             ],
 575:         }
```

---

## 2. Pendaftaran Router & Guard (`routes/__init__.py` & `main.py`)

### `routes/__init__.py` (Baris 46–48, 99–101, 122–135, 375–378)

```python
  46: from .inventory_api    import router as inventory_router
  47: from .inventory_return_api import router as inventory_return_router  # WS-7
  48: from .customer_dp_api  import router as customer_dp_router           # WS-4
```

```python
  99:     (inventory_router, "M-146"),
 100:     (inventory_return_router, "M-146"),  # WS-7 project material return
 101:     (customer_dp_router, "sales"),          # WS-4 customer down payment
```

```python
 122: def _attach_get_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
 123:     excl = set(exclude_paths or ())
 124:     incl = set(include_paths) if include_paths is not None else None
 125:     for route in router_obj.routes:
 126:         methods = getattr(route, "methods", set()) or set()
 127:         if "GET" not in methods:
 128:             continue
 129:         path = getattr(route, "path", "")
 130:         if path in excl:
 131:             continue
 132:         if incl is not None and path not in incl:
 133:             continue
 134:         route.dependencies.append(guard_dep)
```

```python
 375:     _inv_public_lists = {"/inv/items", "/inv/categories", "/inv/locations"}
 376:     _attach_get_guard(inventory_router, Depends(require_module_view("M-146")), exclude_paths=_inv_public_lists)
 377:     _attach_get_guard(inventory_return_router, Depends(require_module_view("M-146")))
 378:     _attach_get_guard(fixed_asset_router, Depends(require_module_view("fixed_asset")))
```

### `main.py` (Baris 61, 219–243)

```python
  61: from routes import GL_ROUTERS, AUTH_ROUTER
```

```python
 219: # ── 4. DAFTARKAN ROUTER GL (routes package) ────────────────────────────────────
 220: from core.auth import require_module
 221: 
 222: for item in GL_ROUTERS:
 223:     if isinstance(item, tuple):
 224:         router, module_key = item
 225:         # Health probe (live/ready/version) TANPA guard: ConnectionManager dan
 226:         # orkestrator mem-poll TANPA header Authorization; probe infrastruktur
 227:         # tidak membocorkan data operasional apa pun. Sebelumnya poll ini selalu
 228:         # 401 sehingga frontend mengira sistem OFFLINE (memicu antrean mutasi).
 229:         if getattr(router, "prefix", "") == "/api/health":
 230:             app.include_router(router)
 231:             continue
 232:         deps = [Depends(get_current_user)]
 233:         if module_key:
 234:             deps.append(Depends(require_module(module_key)))
 235:         app.include_router(router, dependencies=deps)
 236:     else:
 237:         app.include_router(item, dependencies=[Depends(get_current_user)])
 238: 
 239: # Auth router TANPA guard: bootstrap/login/me adalah pintu masuk token.
 240: # Keamanan dijaga di dalam endpoint (bootstrap sekali-pakai, rate-limit login,
 241: # verifikasi token di /me) — lihat core/auth_login.py.
 242: app.include_router(AUTH_ROUTER)
```

---

## 3. Guard & Helper Terkait yang Dipanggil Langsung

### `core/settings.py` (Baris 50–72)

```python
  50:         s_val = get_setting(c, key, '')
  51:         if s_val != '':
  52:             return str(s_val).strip().lower() in ('1', 'true')
  53: 
  54:     row = c.execute(
  55:         "SELECT is_active FROM module_registry WHERE module_key IN ('M-146', 'inventory') "
  56:         "ORDER BY CASE WHEN module_key = 'M-146' THEN 0 ELSE 1 END LIMIT 1"
  57:     ).fetchone()
  58:     if row:
  59:         val = row['is_active'] if hasattr(row, '__getitem__') else getattr(row, 'is_active', 0)
  60:         return bool(int(val) == 1)
  61:     return False
  62: 
  63: 
  64: def require_inventory_enabled(c) -> None:
  65:     """Menolak operasional gudang/stok (HTTP 403) ketika inv_enabled nonaktif."""
  66:     if not is_inventory_enabled(c):
  67:         raise HTTPException(
  68:             403,
  69:             "Modul Inventori & Logistik saat ini dinonaktifkan (inv_enabled = 0). "
  70:             "Aktifkan di Pengaturan → Modul jika ingin mengelola stok gudang.",
  71:         )
```

### `core/auth.py` (Baris 252–313)

```python
 252: def require_module(module_key: str):
 253:     """
 254:     Dependency untuk Backend API Lock (Fase 3).
 255:     Mencegah metode Tulis (POST/PUT/DELETE) jika modul tidak aktif atau user tidak memiliki izin.
 256:     Jalur GET dibiarkan terbuka untuk transaksi lintas-tabel.
 257:     """
 258:     def _guard(request: Request, user: dict = Depends(get_current_user)):
 259:         if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
 260:             from core.db_adapter import db
 261:             with db() as c:
 262:                 # 1. Cek kunci modul fisik (Fail-closed: modul harus terdaftar dan aktif)
 263:                 row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
 264:                 if not row:
 265:                     raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
 266:                 if row['is_active'] == 0:
 267:                     raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
 268:                 
 269:                 # 2. Cek izin level user (kecuali admin/owner yang otomatis bypass)
 270:                 role = user.get("role", "viewer")
 271:                 if role not in ["admin", "owner"]:
 272:                     from core.permissions import get_effective_matrix, FLAG_FOR_METHOD
 273:                     matrix = get_effective_matrix(c, user)
 274:                     if matrix != "*":
 275:                         module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
 276:                         if not module_perms:
 277:                             raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
 278:                         
 279:                         req_flag = FLAG_FOR_METHOD.get(request.method)
 280:                         if req_flag and not module_perms.get(req_flag):
 281:                             action_name = "CREATE" if request.method == "POST" else ("EDIT" if request.method in ["PUT", "PATCH"] else "DELETE")
 282:                             raise HTTPException(status_code=403, detail=f"Akses Ditolak: Tidak memiliki izin {action_name} di modul '{module_key}'.")
 283:         return True
 284:     return _guard
 285: 
 286: 
 287: def require_module_view(module_key: str):
 288:     """
 289:     View-side module gate (owner-ratified 2026-09-17). Unlike require_module
 290:     (which enforces WRITE methods only), this enforces EVERY method: the
 291:     module must be active in module_registry AND the caller must hold a
 292:     'view' flag on the module in their effective matrix (reserved roles
 293:     bypass via '*'). Used for read-sensitive surfaces such as the Dashboard.
 294:     """
 295:     def _guard(request: Request, user: dict = Depends(get_current_user)):
 296:         from core.db_adapter import db
 297:         with db() as c:
 298:             row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
 299:             if not row:
 300:                 raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
 301:             if row['is_active'] == 0:
 302:                 raise HTTPException(status_code=403, detail=f"Modul '{module_key}' sedang dikunci (Tidak Aktif). Hubungi Admin.")
 303:             role = user.get("role", "")
 304:             if role not in ["admin", "owner"]:
 305:                 from core.permissions import get_effective_matrix
 306:                 matrix = get_effective_matrix(c, user)
 307:                 if matrix != "*":
 308:                     module_perms = matrix.get(module_key) if isinstance(matrix, dict) else None
 309:                     if not module_perms or not module_perms.get("can_view"):
 310:                         raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
 311:         return True
 312:     return _guard
```

### `core/utils/__init__.py` (Baris 18–45, 73–88)

```python
  18: def _require_iso_date(tanggal: str) -> str:
  19:     """Fail-closed: reject empty/None/malformed dates. Returns canonical YYYY-MM-DD string.
  20: 
  21:     Raises HTTPException(400) on:
  22:     - None, non-string, empty string
  23:     - Non-matching regex (format not YYYY-MM-DD)
  24:     - Invalid calendar date (e.g. 2026-02-30)
  25:     - Non-canonical representation
  26:     """
  27:     if not isinstance(tanggal, str) or not _ISO_DATE_RE.fullmatch(tanggal):
  28:         raise HTTPException(
  29:             400,
  30:             f"Tanggal tidak valid ({tanggal!r}). Wajib format ISO-8601 YYYY-MM-DD "
  31:             f"(fail-closed period lock)."
  32:         )
  33:     try:
  34:         parsed = _date.fromisoformat(tanggal)
  35:     except ValueError:
  36:         raise HTTPException(
  37:             400,
  38:             f"Tanggal tidak valid ({tanggal!r}): bukan tanggal kalender YYYY-MM-DD."
  39:         )
  40:     if parsed.isoformat() != tanggal:
  41:         raise HTTPException(
  42:             400,
  43:             f"Tanggal tidak kanonik: {tanggal!r}. Gunakan YYYY-MM-DD."
  44:         )
  45:     return tanggal
```

```python
  73: def check_period_lock(c, tanggal: str):
  74:     _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return`
  75:     periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
  76:     from core.settings import get_current_branch_id
  77:     branch_id = get_current_branch_id(c)
  78:     c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
  79:     if is_period_locked(c, tanggal):
  80:         row = c.execute(
  81:             "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
  82:         ).fetchone()
  83:         status_val = row["status"] if row else "LOCKED"
  84:         raise HTTPException(
  85:             status_code=400,
  86:             detail=f"Periode {periode} (Cabang {branch_id}) sudah ditutup ({status_val}). Transaksi tidak diizinkan."
  87:         )
```

### `core/inventory_valuation.py` (Baris 108–131, 314–375)

```python
 108: def get_valuation_unit_cost_sen(c, item_kode: str, branch_id: int) -> int:
 109:     """Biaya satuan tampilan dari valuasi per item–branch (legacy display only).
 110:     Bukan sumber nilai akuntansi. 0 bila qty <= 0."""
 111:     v = row(c.execute(
 112:         "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
 113:         "WHERE inv_item_kode = ? AND branch_id = ?",
 114:         (item_kode, branch_id)
 115:     ).fetchone())
 116:     if not v:
 117:         return 0
 118:     return _display_wa(int(v["inventory_value_sen"]), Decimal(str(v["qty_on_hand"])))
```

```python
 314: def reverse_movement_value(c, original_movement_kode: str, actor: str = 'system'):
 315:     """
 316:     Membalikkan (reversal) pergerakan nilai persediaan sesuai dokumen movement historis asli.
 317:     - Reversal IN: Mengeluarkan exact original receipt value.
 318:     - Reversal OUT: Mengembalikan exact original issue value.
 319:     """
 320:     mv = row(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (original_movement_kode,)).fetchone())
 321:     if not mv:
 322:         raise HTTPException(404, f"Movement '{original_movement_kode}' tidak ditemukan")
 323:     
 324:     branch_id = mv["branch_id"]
 325:     jenis = mv["jenis"]
 326:     lines = rows(c.execute("SELECT * FROM inv_movement_lines WHERE header_kode = ?", (original_movement_kode,)).fetchall())
 327: 
 328:     for ln in lines:
 329:         item_kode = ln["inv_item_kode"]
 330:         if is_jasa_item(c, item_kode):
 331:             continue
 332:         
 333:         c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
 334:         val = get_or_create_valuation(c, item_kode, branch_id)
 335:         q0 = _quantize_qty(val["qty_on_hand"])
 336:         v0 = int(val["inventory_value_sen"])
 337:         cur_ver = int(val["version"])
 338: 
 339:         line_qty = _quantize_qty(ln["qty"])
 340:         line_val = int(ln["total"])
 341: 
 342:         if jenis in ("IN", "ADJ+"):
 343:             # Membatalkan receipt -> kurangi exact line_qty dan line_val (tanpa clamp)
 344:             q1 = (q0 - line_qty).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
 345:             v1 = v0 - line_val
 346:             if q1 < 0:
 347:                 raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo kuantitas negatif untuk item '{item_kode}' (exact reversal ditolak)")
 348:             if v1 < 0:
 349:                 raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo nilai persediaan negatif untuk item '{item_kode}' (exact reversal ditolak, total asli {line_val} sen)")
 350:         elif jenis in ("OUT", "ADJ-"):
 351:             # Membatalkan issue -> kembalikan exact line_qty dan line_val
 352:             q1 = (q0 + line_qty).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
 353:             v1 = v0 + line_val
 354:         elif jenis == "TRANSFER":
 355:             # Transfer antar lokasi dalam cabang yang sama tidak mengubah saldo valuasi cabang
 356:             continue
 357:         else:
 358:             continue
 359: 
 360:         new_qty_float = float(q1)
 361:         c.execute(
 362:             "UPDATE inv_valuation_balances SET "
 363:             "qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
 364:             "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
 365:             (new_qty_float, v1, item_kode, branch_id, cur_ver)
 366:         )
 367:         if c.rowcount == 0:
 368:             raise HTTPException(409, f"Konflik konkurensi saat reversal valuasi persediaan item '{item_kode}'")
 369: 
 370:         display_wa = _display_wa(v1, q1)
 371:         c.execute(
 372:             "UPDATE inv_items SET harga_beli_wa = ?, updated_at = CURRENT_TIMESTAMP WHERE kode = ?",
 373:             (display_wa, item_kode)
 374:         )
 375:         assert_valuation_invariant(c, item_kode, branch_id)
```

### `core/money.py` (Baris 28–72)

```python
  28: def to_sen(value) -> int:
  29:     """
  30:     Terima int | str | Decimal | float, kembalikan int (sen).
  31:     PENTING: Semua nilai (termasuk int) akan dianggap sebagai nilai Rupiah lalu dikalikan 100.
  32:     Contoh:
  33:         to_sen(Decimal("15000.50"))  → 1500050
  34:         to_sen(1500050)              → 150005000
  35:         to_sen("15000.50")           → 1500050
  36:     Catatan:
  37:         - Nilai float TIDAK DIREKOMENDASIKAN sebagai input (presisi).
  38:           Kalau terpaksa, pastikan sudah di-round sebelumnya.
  39:         - Nilai negatif diizinkan (untuk jurnal kredit).
  40:         - None dikembalikan sebagai 0 sen.
  41:     """
  42:     if value is None:
  43:         return _ZERO_SEN
  44:     try:
  45:         d = Decimal(str(value))
  46:         sen = (d * _CENT).quantize(_QUANTIZE, rounding=ROUND_HALF_UP)
  47:         return int(sen)
  48:     except (InvalidOperation, ValueError, TypeError) as e:
  49:         import logging
  50:         logging.getLogger(__name__).error(f"Gagal konversi to_sen untuk nilai '{value}': {e}", exc_info=True)
  51:         raise ValueError(f"Nilai tidak valid untuk konversi mata uang: {value}")
  52: 
  53: 
  54: # ── READ PATH: DB (int sen) → Python Decimal (rupiah) ────────────────────────
  55: 
  56: def from_sen(value) -> Decimal:
  57:     """
  58:     Terima int | str dari DB, kembalikan Decimal (rupiah).
  59:     Contoh:
  60:         from_sen(1500050)  → Decimal("15000.50")
  61:         from_sen(0)        → Decimal("0.00")
  62:         from_sen(None)     → Decimal("0.00")
  63:     """
  64:     if value is None:
  65:         return Decimal("0.00")
  66:     try:
  67:         return Decimal(str(int(value))) / _CENT
  68:     except (InvalidOperation, ValueError, TypeError) as e:
  69:         import logging
  70:         logging.getLogger(__name__).error(f"Gagal konversi from_sen untuk nilai '{value}': {e}", exc_info=True)
  71:         raise ValueError(f"Nilai sen tidak valid: {value}")
```
