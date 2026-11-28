# Lampiran 01 — Kontrak Backend Aktif Saldo Awal, Unlock, & Permission (`UI-1B`)

Berkas ini memuat kutipan kode sumber aktif 100% verbatim tanpa pemotongan (`...`) untuk `routes/saldo_awal_api.py`, pendaftaran router di `routes/__init__.py` & `main.py`, fungsi `require_permission` di `core/auth.py`, pengiriman `effective_permissions` di `routes/auth_api.py` & `core/permissions.py`, serta `GET /api/settings` & `check_annual_period_lock`.

---

## 1. `routes/saldo_awal_api.py` (Baris 1–366, Utuh)

```python
   1: from core.time_helper import get_current_time_str, get_current_date_str
   2: # [OVERRIDE FROZEN FILE — WAVE 5D: F-05B-03 Unlock & Guard Saldo Awal]
   3: # [OVERRIDE FROZEN FILE: routes/saldo_awal_api.py — WAVE 1A: Kecualikan baris pembalik (reversal_of_kode) pada precheck_saldo_awal]
   4: # routes/saldo_awal_api.py — Saldo Awal endpoints
   5: # KONTRAK RESMI SALDO AWAL (LANGKAH 30 / BUG K-2):
   6: # Standar periode saldo awal adalah tahunan 4-digit 'YYYY' (contoh: '2026').
   7: # Mesin laporan (gl_engine/reports.py), Dashboard KPI, dan Rekonsiliasi Bank
   8: # membaca saldo pembuka berbasis YYYY (dengan fallback legacy YYYY-01).
   9: import re
  10: from typing import Optional, Union, List
  11: from fastapi import APIRouter, HTTPException, Query, Header, Depends
  12: from datetime import datetime
  13: from decimal import Decimal
  14: from pydantic import field_validator
  15: from core.auth import get_current_user, require_permission
  16: from core.audit_service import write_audit
  17: from core.db_adapter import db, rows, row
  18: from core.settings import assert_leaf_coa, get_current_branch_id, get_setting
  19: from core.models import SaldoAwalBody, StrictBaseModel
  20: from core.money import from_sen, to_sen
  21: from core.idempotency import ensure_idempotency
  22: from core.utils import check_annual_period_lock
  23: 
  24: router = APIRouter()
  25: 
  26: 
  27: class SaldoAwalItem(StrictBaseModel):
  28:     coa_kode: str
  29:     periode: Optional[str] = None
  30:     debit: Decimal = from_sen(0)
  31:     kredit: Decimal = from_sen(0)
  32: 
  33:     @field_validator("debit", "kredit", mode="after")
  34:     @classmethod
  35:     def _cek_non_negatif(cls, v: Decimal) -> Decimal:
  36:         if v < 0:
  37:             raise ValueError("Nominal debit/kredit tidak boleh negatif.")
  38:         return v
  39: 
  40: 
  41: # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-04 / K-02, K-03, K-18)]
  42: # Catatan Audit: Pada DBV-87, validasi non-negatif (debit >= 0, kredit >= 0), larangan 1 akun
  43: # memiliki debit & kredit positif sekaligus, serta invariant Zero-Sum (SUM(debit) == SUM(kredit))
  44: # ditegakkan di lapisan aplikasi/Pydantic. Penambahan CHECK constraint level tabel di DDL
  45: # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
  46: class SaldoAwalBatchBody(StrictBaseModel):
  47:     periode: str
  48:     items: List[Union[SaldoAwalItem, SaldoAwalBody]]
  49: 
  50: 
  51: class SaldoAwalUnlockBody(StrictBaseModel):
  52:     unlock_reason: str
  53: 
  54: 
  55: def _assert_no_active_annual_closing(c, branch_id: int, val_periode: str) -> None:
  56:     row_ac = c.execute(
  57:         "SELECT kode, status FROM annual_closings "
  58:         "WHERE fiscal_year = ? AND branch_id = ? "
  59:         "AND status IN ('PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL')",
  60:         (int(val_periode), branch_id),
  61:     ).fetchone()
  62:     if row_ac:
  63:         raise HTTPException(
  64:             400,
  65:             f"Saldo awal tahun {val_periode} tidak dapat diubah/dikunci/dibuka karena tutup buku tahunan "
  66:             f"({row_ac['kode']}) berstatus '{row_ac['status']}'.",
  67:         )
  68: 
  69: 
  70: def _lock_key(branch_id: int, periode: str) -> str:
  71:     return f"saldo_awal_locked:{branch_id}:{periode}"
  72: 
  73: 
  74: def _is_saldo_awal_locked(c, branch_id: int, periode: str) -> bool:
  75:     return get_setting(c, _lock_key(branch_id, periode)) == '1'
  76: 
  77: 
  78: def _assert_saldo_awal_zero_sum(c, branch_id: int, val_periode: str) -> tuple[int, int]:
  79:     c.execute(
  80:         "SELECT COALESCE(SUM(sa.debit), 0), COALESCE(SUM(sa.kredit), 0) "
  81:         "FROM saldo_awal sa WHERE sa.periode=? AND sa.branch_id=?",
  82:         (val_periode, branch_id),
  83:     )
  84:     r = c.fetchone_raw()
  85:     total_dr = int(r[0] or 0) if r else 0
  86:     total_cr = int(r[1] or 0) if r else 0
  87:     if total_dr != total_cr:
  88:         raise HTTPException(
  89:             400,
  90:             f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
  91:         )
  92:     return total_dr, total_cr
  93: 
  94: 
  95: def _validate_periode_yyyy(periode: str) -> str:
  96:     if not periode or not re.match(r"^\d{4}$", str(periode).strip()):
  97:         raise HTTPException(400, "Periode saldo awal tidak valid. Wajib menggunakan format 4 digit tahun (YYYY).")
  98:     return str(periode).strip()
  99: 
 100: 
 101: def _year_bounds(periode: str) -> tuple[str, str]:
 102:     year = _validate_periode_yyyy(periode)
 103:     return f"{year}-01-01", f"{year}-12-31"
 104: 
 105: 
 106: # ==============================================================================
 107: # [CONSOLIDATED TO core.utils.check_annual_period_lock]
 108: # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 109: # def _check_period_lock_for_year(c, year: str, branch_id: int):
 110: #     c.execute(
 111: #         "SELECT COUNT(*) FROM period_lock WHERE periode LIKE ? AND branch_id = ? AND status = 'LOCKED'",
 112: #         (f"{year}-%", branch_id)
 113: #     )
 114: #     if c.fetchone_raw()[0] > 0:
 115: #         raise HTTPException(
 116: #             400,
 117: #             f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year} sudah mulai ditutup/terkunci."
 118: #         )
 119: # ==============================================================================
 120: 
 121: 
 122: @router.get("/api/saldo-awal")
 123: def get_saldo_awal(periode: str = Query(...)):
 124:     val_periode = _validate_periode_yyyy(periode)
 125:     with db() as c:
 126:         branch_id = get_current_branch_id(c)
 127:         locked = _is_saldo_awal_locked(c, branch_id, val_periode)
 128:         result = rows(c.execute(
 129:             "SELECT sa.*, c.nama AS coa_nama, c.nama, cat.normal_balance, cat.report_type, "
 130:             "cat.nama as kategori_nama "
 131:             "FROM saldo_awal sa "
 132:             "JOIN coa c ON c.kode=sa.coa_kode "
 133:             "JOIN coa_categories cat ON cat.id=c.category_id "
 134:             "WHERE sa.periode=? AND sa.branch_id=? ORDER BY sa.coa_kode",
 135:             (val_periode, branch_id)
 136:         ).fetchall())
 137:     for item in result:
 138:         item['debit'] = from_sen(item['debit'])
 139:         item['kredit'] = from_sen(item['kredit'])
 140:     return {
 141:         "data": result,
 142:         "items": result,
 143:         "locked": locked,
 144:         "periode": val_periode,
 145:     }
 146: 
 147: 
 148: @router.post("/api/saldo-awal/batch")
 149: @router.post("/api/saldo-awal")
 150: def post_saldo_awal(
 151:     b: Union[SaldoAwalBatchBody, SaldoAwalBody],
 152:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
 153:     user: dict = Depends(get_current_user),
 154: ):
 155:     now = get_current_time_str()
 156:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 157:     with db() as c:
 158:         branch_id = get_current_branch_id(c)
 159:         def _do_action():
 160:             val_periode = _validate_periode_yyyy(b.periode)
 161:             c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 162:             if _is_saldo_awal_locked(c, branch_id, val_periode):
 163:                 raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menambah atau mengubah data.")
 164:             check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 165:             _assert_no_active_annual_closing(c, branch_id, val_periode)
 166: 
 167:             if isinstance(b, SaldoAwalBatchBody):
 168:                 if not b.items:
 169:                     raise HTTPException(400, "Daftar akun saldo awal (items) tidak boleh kosong.")
 170:                 seen_coas = set()
 171:                 dup_coas = []
 172:                 for item in b.items:
 173:                     ck = (item.coa_kode or "").strip()
 174:                     if not ck:
 175:                         raise HTTPException(400, "Kode akun COA pada daftar saldo awal wajib diisi.")
 176:                     if ck in seen_coas:
 177:                         dup_coas.append(ck)
 178:                     seen_coas.add(ck)
 179:                 if dup_coas:
 180:                     raise HTTPException(
 181:                         400,
 182:                         f"Duplikasi kode akun COA ditemukan dalam satu pengiriman batch: {', '.join(dict.fromkeys(dup_coas))}.",
 183:                     )
 184: 
 185:                 total_dr = sum(to_sen(item.debit) for item in b.items)
 186:                 total_cr = sum(to_sen(item.kredit) for item in b.items)
 187:                 if total_dr != total_cr:
 188:                     raise HTTPException(
 189:                         400,
 190:                         f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
 191:                     )
 192:                 for item in b.items:
 193:                     ck = item.coa_kode.strip()
 194:                     dr_sen = to_sen(item.debit)
 195:                     cr_sen = to_sen(item.kredit)
 196:                     if dr_sen > 0 and cr_sen > 0:
 197:                         raise HTTPException(400, f"Akun '{ck}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
 198:                     assert_leaf_coa(c, ck, 'COA Saldo Awal')
 199:                     c.execute(
 200:                         "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
 201:                         "VALUES(?,?,?,?,?,?,?,?) "
 202:                         "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
 203:                         "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 204:                         (branch_id, ck, val_periode, dr_sen, cr_sen, actor, now, actor),
 205:                     )
 206:                 _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 207:                 write_audit(
 208:                     c, "saldo_awal", f"{branch_id}:{val_periode}", "UPDATE",
 209:                     None, {"periode": val_periode, "count": len(b.items), "total_sen": total_dr},
 210:                     user=actor,
 211:                 )
 212:                 return {"ok": True, "count": len(b.items)}
 213:             else:
 214:                 dr_sen = to_sen(b.debit)
 215:                 cr_sen = to_sen(b.kredit)
 216:                 if dr_sen > 0 and cr_sen > 0:
 217:                     raise HTTPException(400, f"Akun '{b.coa_kode}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
 218:                 assert_leaf_coa(c, b.coa_kode, 'COA Saldo Awal')
 219:                 c.execute(
 220:                     "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
 221:                     "VALUES(?,?,?,?,?,?,?,?) "
 222:                     "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
 223:                     "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 224:                     (branch_id, b.coa_kode, val_periode, dr_sen, cr_sen, actor, now, actor),
 225:                 )
 226:                 _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 227:                 write_audit(
 228:                     c, "saldo_awal", f"{branch_id}:{val_periode}:{b.coa_kode}", "UPDATE",
 229:                     None, {"coa_kode": b.coa_kode, "periode": val_periode, "debit": dr_sen, "kredit": cr_sen},
 230:                     user=actor,
 231:                 )
 232:                 return {"ok": True}
 233:         return ensure_idempotency(c, idempotency_key, _do_action)
 234: 
 235: 
 236: @router.delete("/api/saldo-awal/{coa_kode}/{periode}")
 237: def del_saldo_awal(coa_kode: str, periode: str, user: dict = Depends(get_current_user)):
 238:     val_periode = _validate_periode_yyyy(periode)
 239:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 240:     with db() as c:
 241:         branch_id = get_current_branch_id(c)
 242:         c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 243:         if _is_saldo_awal_locked(c, branch_id, val_periode):
 244:             raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menghapus data.")
 245:         check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 246:         _assert_no_active_annual_closing(c, branch_id, val_periode)
 247:         old_row = row(c.execute(
 248:             "SELECT debit, kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
 249:             (branch_id, coa_kode, val_periode),
 250:         ).fetchone())
 251:         now = get_current_time_str()
 252:         c.execute(
 253:             "UPDATE saldo_awal SET debit=0, kredit=0, updated_at=?, updated_by=? WHERE branch_id=? AND coa_kode=? AND periode=?",
 254:             (now, actor, branch_id, coa_kode, val_periode),
 255:         )
 256:         _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 257:         write_audit(
 258:             c, "saldo_awal", f"{branch_id}:{val_periode}:{coa_kode}", "DELETE",
 259:             old_row, {"coa_kode": coa_kode, "periode": val_periode, "debit": 0, "kredit": 0},
 260:             user=actor,
 261:         )
 262:     return {"ok": True}
 263: 
 264: 
 265: @router.get("/api/saldo-awal/{coa_kode}/{periode}/precheck")
 266: def precheck_saldo_awal(coa_kode: str, periode: str):
 267:     start_date, end_date = _year_bounds(periode)
 268:     with db() as c:
 269:         branch_id = get_current_branch_id(c)
 270:         c.execute(
 271:             "SELECT COUNT(*) FROM journal_lines jl "
 272:             "JOIN journal_header jh ON jh.kode=jl.header_kode "
 273:             "WHERE jl.coa_kode=? AND jh.tanggal>=? AND jh.tanggal<=? "
 274:             "AND jh.is_void=0 AND jh.is_active=1 AND COALESCE(jh.reversal_of_kode, '')='' "
 275:             "AND jh.branch_id=? AND jl.branch_id=?",
 276:             (coa_kode, start_date, end_date, branch_id, branch_id)
 277:         )
 278:         r = c.fetchone_raw()
 279:         n = r[0] if r and r[0] is not None else 0
 280:     return {"can_delete": True, "impact": {"tx": n}}
 281: 
 282: 
 283: @router.post("/api/saldo-awal/lock")
 284: def lock_saldo_awal(
 285:     periode: str = Query(...),
 286:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
 287:     user: dict = Depends(get_current_user),
 288: ):
 289:     val_periode = _validate_periode_yyyy(periode)
 290:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 291:     with db() as c:
 292:         branch_id = get_current_branch_id(c)
 293:         def _do_action():
 294:             c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 295:             check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 296:             _assert_no_active_annual_closing(c, branch_id, val_periode)
 297:             total_dr, total_cr = _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
 298: 
 299:             now = get_current_time_str()
 300:             lock_k = _lock_key(branch_id, val_periode)
 301:             c.execute(
 302:                 "INSERT INTO settings(key, value, updated_at, updated_by) "
 303:                 "VALUES(?, '1', ?, ?) "
 304:                 "ON CONFLICT(key) DO UPDATE SET "
 305:                 "value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 306:                 (lock_k, now, actor),
 307:             )
 308:             c.execute("DELETE FROM settings WHERE key = ?", (f"saldo_awal_locked:{branch_id}",))
 309:             write_audit(
 310:                 c, "settings", lock_k, "UPDATE",
 311:                 None, {"locked": "1", "periode": val_periode, "total_sen": total_dr},
 312:                 user=actor,
 313:             )
 314:             return {"ok": True, "message": "Saldo Awal berhasil dikunci."}
 315:         return ensure_idempotency(c, idempotency_key, _do_action)
 316: 
 317: 
 318: @router.post("/api/saldo-awal/unlock", dependencies=[Depends(require_permission("period_unlock"))])
 319: def unlock_saldo_awal(
 320:     body: SaldoAwalUnlockBody,
 321:     periode: str = Query(...),
 322:     user: dict = Depends(get_current_user),
 323: ):
 324:     val_periode = _validate_periode_yyyy(periode)
 325:     reason = (body.unlock_reason or "").strip()
 326:     if len(reason) < 10:
 327:         raise HTTPException(
 328:             400,
 329:             "Alasan pembukaan kunci saldo awal (unlock_reason) wajib diisi minimal 10 karakter non-spasi.",
 330:         )
 331:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
 332:     with db() as c:
 333:         branch_id = get_current_branch_id(c)
 334:         c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
 335:         if not _is_saldo_awal_locked(c, branch_id, val_periode):
 336:             raise HTTPException(
 337:                 400,
 338:                 f"Saldo awal tahun {val_periode} saat ini tidak dalam keadaan terkunci.",
 339:             )
 340:         check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
 341:         _assert_no_active_annual_closing(c, branch_id, val_periode)
 342: 
 343:         now = get_current_time_str()
 344:         lock_k = _lock_key(branch_id, val_periode)
 345:         c.execute(
 346:             "INSERT INTO settings(key, value, updated_at, updated_by) "
 347:             "VALUES(?, '0', ?, ?) "
 348:             "ON CONFLICT(key) DO UPDATE SET "
 349:             "value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
 350:             (lock_k, now, actor),
 351:         )
 352:         write_audit(
 353:             c,
 354:             "settings",
 355:             lock_k,
 356:             "UPDATE",
 357:             {"locked": "1", "periode": val_periode},
 358:             {"locked": "0", "periode": val_periode, "unlock_reason": reason, "actor": actor},
 359:             user=actor,
 360:         )
 361:         return {
 362:             "ok": True,
 363:             "periode": val_periode,
 364:             "locked": False,
 365:             "message": f"Kunci saldo awal tahun {val_periode} berhasil dibuka.",
 366:         }
```

---

## 2. Pendaftaran `saldo_awal_router` & Guard (`routes/__init__.py` & `main.py`)

### `routes/__init__.py` (Baris 14–18, 74–78, 284–286)

```python
  14: from .journal_api     import router as journal_router
  15: from .transactions_api import router as transactions_router
  16: from .saldo_awal_api  import router as saldo_awal_router
  17: from .reports_api     import router as reports_router
  18: from .dashboard_api   import router as dashboard_router
```

```python
  74:     (journal_router, "journal"),        # POST /api/journal
  75:     (transactions_router, "journal_entry"),
  76:     (saldo_awal_router, "coa_saldo_awal"),
  77:     (reports_router, "reports"),
  78:     (fixed_asset_router, "fixed_asset"),
```

```python
 284:     _attach_get_guard(journal_router, Depends(require_module_view("journal")))
 285:     _attach_get_guard(saldo_awal_router, Depends(require_module_view("coa_saldo_awal")))
 286:     _attach_get_guard(
```

### `main.py` (Baris 222–237)

```python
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
```

---

## 3. `core/auth.py` — `DEFAULT_ACTION_PERMISSIONS` & `require_permission` (Baris 183–251)

```python
 183: # ── TASK F (WP-2026-09-21-TASK-F) — G-3: Option KEYS-IN-SETTINGS ──────────────
 184: # Seed default = peta STUB_PERMISSION_MAP lama (perilaku identik, nol perubahan
 185: # default). Truth source sesungguhnya: settings `permission_<action_key>` = JSON
 186: # list role yang diizinkan. Owner dapat mengubahnya via PUT /api/settings (yang
 187: # kini ter-autentikasi + ter-audit lewat TASK D) TANPA deploy ulang.
 188: DEFAULT_ACTION_PERMISSIONS = {
 189:     "period_init":                ["owner", "admin"],
 190:     "period_lock":                ["owner", "admin"],
 191:     "period_approve":             ["owner", "admin"],  # Diselaraskan: admin termasuk pemegang wewenang pengesahan
 192:     "period_unlock":              ["owner", "admin"],  # Diselaraskan: admin termasuk pemegang wewenang pembukaan
 193:     "period_self_approve":        [],                   # SoD default ketat: kosong secara default (F-PC-01 / V-14)
 194:     "period_exception_request":   ["owner", "admin"],
 195:     "period_exception_approve":   ["owner"],
 196:     "period_exception_revoke":    ["owner"],
 197:     "annual_closing_request":     ["owner", "admin"],
 198:     "annual_closing_approve":     ["owner"],
 199:     "annual_reopen_request":      ["owner", "admin"],
 200:     "annual_reopen_approve":      ["owner"],
 201: }
 202: 
 203: 
 204: def require_permission(action_key: str):
 205:     """
 206:     Lapis 3 — fail-closed, DB-backed action-key guard (TASK F; sebelumnya stub
 207:     passthrough). Truth source: settings `permission_<action_key>` (G-3 Option
 208:     KEYS-IN-SETTINGS).
 209:     - Unknown action_key → HTTP 403 (fail-closed; nama key disebut di detail).
 210:     - Key dikenal tapi settings hilang → di-seed lazy dari
 211:       DEFAULT_ACTION_PERMISSIONS (eks-STUB_PERMISSION_MAP).
 212:     - Nilai settings malformed / bukan list → HTTP 403 (fail-closed).
 213:     - Role HARUS tercantum dalam list (owner/admin tidak bypass otomatis — peta
 214:       seed sudah meng-grant admin eksplisit hanya pada kunci yang memang boleh;
 215:       perilaku identik dengan STUB sebelumnya).
 216:     """
 217:     def _permission_checker(user: dict = Depends(get_current_user)):
 218:         import json
 219:         key = str(action_key or "").strip()
 220:         if key not in DEFAULT_ACTION_PERMISSIONS:
 221:             raise HTTPException(
 222:                 status_code=403,
 223:                 detail=f"Akses Ditolak: action key '{key}' tidak dikenal (fail-closed).",
 224:             )
 225:         from core.db_adapter import db
 226:         skey = f"permission_{key}"
 227:         with db() as c:
 228:             row = c.execute("SELECT value FROM settings WHERE key = ?", (skey,)).fetchone()
 229:             if row:
 230:                 try:
 231:                     allowed = json.loads(row["value"])
 232:                     if not isinstance(allowed, list):
 233:                         raise ValueError("bukan list role")
 234:                 except (TypeError, ValueError):
 235:                     raise HTTPException(
 236:                         status_code=403,
 237:                         detail=f"Akses Ditolak: nilai '{skey}' tidak valid (fail-closed).",
 238:                     )
 239:             else:
 240:                 allowed = list(DEFAULT_ACTION_PERMISSIONS[key])
 241:                 c.execute(
 242:                     "INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)",
 243:                     (skey, json.dumps(allowed)),
 244:                 )
 245:         role = (user.get("role") or "") if isinstance(user, dict) else ""
 246:         if role not in allowed:
 247:             raise HTTPException(status_code=403, detail="Akses Ditolak: Anda tidak memiliki izin untuk melakukan tindakan ini.")
 248:         return True
 249: 
 250:     return _permission_checker
```

---

## 4. Payload Izin Auth & `GET /api/settings` & `check_annual_period_lock`

### `routes/auth_api.py` (`login` Baris 281–295 & `me` Baris 676–689)

```python
 281:                     from core.permissions import effective_permissions_payload
 282:                     perm_payload = effective_permissions_payload(c, user)
 283:                     outcome = ("ok", {
 284:                         "ok": True,
 285:                         "token": token,
 286:                         "session_id": sid,
 287:                         "username": canonical_username,
 288:                         "nama": user["nama"],
 289:                         "role": perm_payload["role"],
 290:                         "effective_permissions": perm_payload["effective_permissions"],
 291:                         "access_scope": user["access_scope"],
 292:                         "branch_id": user["branch_id"],
 293:                         "worker_kode": user.get("anchor_1"),
 294:                         "zona_waktu": zona_waktu,
 295:                     })
```

```python
 677:         from core.permissions import effective_permissions_payload
 678:         perm_payload = effective_permissions_payload(c, user)
 679:         u["role"] = perm_payload["role"]
 680:         u["effective_permissions"] = perm_payload["effective_permissions"]
 681:         u["worker_kode"] = user.get("anchor_1")
 682: 
 683:         branch_row = c.execute(
 684:             "SELECT zona_waktu FROM branches WHERE branch_id = ?",
 685:             (u.get("branch_id", 0),),
 686:         ).fetchone()
 687:         u["zona_waktu"] = (branch_row["zona_waktu"] if branch_row and branch_row["zona_waktu"] else "Asia/Jakarta")
 688: 
 689:         return u
```

### `core/permissions.py` (`effective_permissions_payload`, Baris 300–327)

```python
 300: def effective_permissions_payload(c: sqlite3.Cursor | Any, user_row: Any) -> dict[str, Any]:
 301:     """
 302:     Returns wire shape:
 303:     {"role": ..., "effective_permissions": "*" | {module: ["view", "create", ...]}}
 304:     """
 305:     role = ""
 306:     if user_row:
 307:         if isinstance(user_row, dict) or hasattr(user_row, "__getitem__"):
 308:             role = user_row["role"]
 309:         else:
 310:             role = getattr(user_row, "role", "")
 311:     role = (role or "").strip()
 312: 
 313:     if is_reserved_role(role):
 314:         return {"role": role, "effective_permissions": "*"}
 315: 
 316:     matrix = load_template_matrix(c, role)
 317:     eff: dict[str, list[str]] = {}
 318:     for mod_key, flags_dict in matrix.items():
 319:         granted = [
 320:             FLAG_TO_JSON[f]
 321:             for f in FLAGS
 322:             if flags_dict.get(f, 0) == 1 and f in FLAG_TO_JSON
 323:         ]
 324:         if granted:
 325:             eff[mod_key] = granted
 326:     return {"role": role, "effective_permissions": eff}
```

### `routes/settings_api.py` (Baris 164–198)

```python
 164: _SENSITIVE_SETTINGS_KEYS = frozenset({"auth_secret"})
 165: _PUBLIC_OPERATIONAL_SETTINGS_KEYS = frozenset({
 166:     "company_name", "nama_usaha", "nama_brand", "company_logo", "inv_enabled",
 167:     "status_pkp", "pkp_effective_date", "pkp_revoked_date",
 168:     "company_ppn_tarif_bp", "ppn_tarif_bp", "status_pemotong_pph21",
 169:     "ppn_rate", "tax_regime", "tax_tier", "entity_legal_type", "fiscal_year",
 170: })
 171: 
 172: 
 173: @router.get("/api/settings")
 174: def get_settings(user: dict = Depends(get_current_user)):
 175:     from core.permissions import is_reserved_role, get_effective_matrix
 176: 
 177:     with db() as c:
 178:         all_rows = c.execute("SELECT key, value FROM settings").fetchall()
 179:         is_privileged = is_reserved_role(user.get("role"))
 180:         if not is_privileged:
 181:             matrix = get_effective_matrix(c, user)
 182:             is_privileged = (
 183:                 matrix == "*"
 184:                 or (isinstance(matrix, dict) and bool((matrix.get("settings") or {}).get("can_view")))
 185:             )
 186: 
 187:         if is_privileged:
 188:             return {
 189:                 r["key"]: r["value"]
 190:                 for r in all_rows
 191:                 if r["key"] not in _SENSITIVE_SETTINGS_KEYS
 192:             }
 193:         return {
 194:             r["key"]: r["value"]
 195:             for r in all_rows
 196:             if r["key"] in _PUBLIC_OPERATIONAL_SETTINGS_KEYS
 197:         }
```

### `core/utils/__init__.py` (`check_annual_period_lock`, Baris 90–131)

```python
  90: def check_annual_period_lock(c, year: str | int, branch_id: int = None, must_all_locked: bool = False) -> None:
  91:     """
  92:     Validasi status penguncian tahun fiskal terpusat:
  93:     - must_all_locked=False: Tolak jika ADA bulan berstatus LOCKED atau PENDING_APPROVAL (untuk Saldo Awal).
  94:     - must_all_locked=True: Tolak jika BELUM SEMUA 12 bulan berstatus LOCKED (untuk Annual Closing).
  95:     """
  96:     if branch_id is None:
  97:         from core.settings import get_current_branch_id
  98:         branch_id = get_current_branch_id(c)
  99:     year_str = str(year).strip()[:4]
 100:     p_start = f"{year_str}-01"
 101:     p_end = f"{year_str}-12"
 102:     if not must_all_locked:
 103:         # Mode Saldo Awal: Tolak jika ADA bulan yang LOCKED atau PENDING_APPROVAL
 104:         c.execute(
 105:             "SELECT COUNT(*) FROM period_lock "
 106:             "WHERE periode >= ? AND periode <= ? AND branch_id = ? "
 107:             "AND status IN ('LOCKED', 'PENDING_APPROVAL')",
 108:             (p_start, p_end, branch_id)
 109:         )
 110:         row = c.fetchone_raw()
 111:         count = row[0] if row else 0
 112:         if count > 0:
 113:             raise HTTPException(
 114:                 400,
 115:                 f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year_str} sudah mulai ditutup/terkunci."
 116:             )
 117:     else:
 118:         # Mode Tutup Buku Tahunan: Wajib SEMUA 12 bulan LOCKED
 119:         c.execute(
 120:             "SELECT COUNT(*) FROM period_lock "
 121:             "WHERE periode >= ? AND periode <= ? AND branch_id = ? AND status = 'LOCKED'",
 122:             (p_start, p_end, branch_id)
 123:         )
 124:         row = c.fetchone_raw()
 125:         count = row[0] if row else 0
 126:         if count < 12:
 127:             raise HTTPException(
 128:                 400,
 129:                 f"Tutup buku tahunan memerlukan seluruh 12 bulan pada tahun {year_str} berstatus LOCKED."
 130:             )
```
