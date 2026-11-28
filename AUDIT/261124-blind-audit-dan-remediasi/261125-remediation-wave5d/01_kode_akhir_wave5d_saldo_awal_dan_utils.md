# Kode Akhir Verbatim Wave 5D — Saldo Awal, Utils, Rekonsiliasi, & Reports

## 1. `core/utils/__init__.py` (Baris 90–172)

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
131: 
132: 
133: def get_saldo_awal_totals_sen(
134:     c, branch_id: int, fiscal_year: str | int, coa_kode: str | None = None
135: ) -> tuple[int, int]:
136:     """
137:     Membaca saldo awal periode YYYY dengan fallback deterministik ke YYYY-01
138:     tanpa double-counting (prioritas YYYY per coa_kode, fallback YYYY-01 hanya
139:     bila YYYY tidak ada untuk coa_kode tersebut).
140:     - Jika coa_kode diisi: kembalikan (debit_sen, kredit_sen) akun tersebut.
141:     - Jika coa_kode None: kembalikan (sum_debit_sen, sum_kredit_sen) seluruh akun
142:       di saldo_awal untuk cabang & tahun fiskal tersebut (termasuk akun non-aktif).
143:     """
144:     year_str = str(fiscal_year).strip()[:4]
145:     legacy_period = f"{year_str}-01"
146:     if coa_kode is not None:
147:         r = c.execute(
148:             "SELECT debit, kredit FROM saldo_awal "
149:             "WHERE branch_id = ? AND coa_kode = ? AND periode IN (?, ?) "
150:             "ORDER BY CASE WHEN periode = ? THEN 1 ELSE 2 END LIMIT 1",
151:             (branch_id, coa_kode, year_str, legacy_period, year_str),
152:         ).fetchone()
153:         if not r:
154:             return 0, 0
155:         return int(r["debit"] or 0), int(r["kredit"] or 0)
156: 
157:     r = c.execute(
158:         "SELECT COALESCE(SUM(COALESCE(sa_y.debit, sa_m.debit, 0)), 0) AS dr, "
159:         "       COALESCE(SUM(COALESCE(sa_y.kredit, sa_m.kredit, 0)), 0) AS cr "
160:         "FROM ("
161:         "    SELECT DISTINCT coa_kode FROM saldo_awal "
162:         "    WHERE branch_id = ? AND periode IN (?, ?)"
163:         ") k "
164:         "LEFT JOIN saldo_awal sa_y "
165:         "  ON sa_y.branch_id = ? AND sa_y.coa_kode = k.coa_kode AND sa_y.periode = ? "
166:         "LEFT JOIN saldo_awal sa_m "
167:         "  ON sa_m.branch_id = ? AND sa_m.coa_kode = k.coa_kode AND sa_m.periode = ?",
168:         (branch_id, year_str, legacy_period, branch_id, year_str, branch_id, legacy_period),
169:     ).fetchone()
170:     if not r:
171:         return 0, 0
172:     return int(r["dr"] or 0), int(r["cr"] or 0)
```

---

## 2. `gl_engine/reports.py` (Baris 1–6 & Baris 111–119)

```python
1: # gl_engine/reports.py — Pure functions for financial reports (RC24-v32 / DBV-82)
2: # [OVERRIDE FROZEN FILE — WAVE 5D: F-05B-03 Lookup Saldo Awal YYYY-01]
3: # [OVERRIDE FROZEN FILE: gl_engine/reports.py — T-15 K-18: Kelengkapan commercial_tax_summary terhadap customer_dp*, contractor_billing*, & signed GL balance]
4: # [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Penanganan PB1 Penjualan & Pembelian di commercial_tax_summary]
5: # [OVERRIDE FROZEN FILE — WAVE 1A: Selaraskan helper internal commercial_tax_summary dengan build_report_filter cut-off]
```

```python
111: 
112:         # Saldo pembuka tahunan YYYY (Opsi A) sebagai sumber utama, fallback ke format YYYY-01
113:         sa_periode = f"{year}-01"
114:         # params: month_filter (m), branch_id (m), prior_filter (p), branch_id (p), sa_year, branch_id, sa_mon, branch_id
115:         params = (
116:             month_filter.params + (branch_id,)
117:             + prior_filter.params + (branch_id,)
118:             + (str(year), branch_id, sa_periode, branch_id)
119:         )
```

---

## 3. `core/reconciliation_service.py` (Baris 12, Baris 903–905, Baris 1305–1307)

```python
12: from core.utils import check_period_lock, get_saldo_awal_totals_sen
```

```python
903:         sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, period[:4], account["coa_kode"])
904:         book_opening = sa_dr - sa_cr
```

```python
1305:         sa_dr, sa_cr = get_saldo_awal_totals_sen(c, branch_id, period[:4], account["coa_kode"])
1306:         book_opening = sa_dr - sa_cr
```

---

## 4. `routes/saldo_awal_api.py` (Baris 1–68, 160–166, 240–247, 293–366)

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
```

```python
160:             val_periode = _validate_periode_yyyy(b.periode)
161:             c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
162:             if _is_saldo_awal_locked(c, branch_id, val_periode):
163:                 raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menambah atau mengubah data.")
164:             check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
165:             _assert_no_active_annual_closing(c, branch_id, val_periode)
```

```python
240:     with db() as c:
241:         branch_id = get_current_branch_id(c)
242:         c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
243:         if _is_saldo_awal_locked(c, branch_id, val_periode):
244:             raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menghapus data.")
245:         check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
246:         _assert_no_active_annual_closing(c, branch_id, val_periode)
```

```python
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

## 5. `routes/reports_api.py` (Baris 1–6 & Baris 29–39)

```python
1: from core.time_helper import get_current_time_str, get_current_date_str
2: # [FULL FROZEN FILE] routes/reports_api.py — Laporan GL (RC24-v32 / DBV-19)
3: # [OVERRIDE FROZEN FILE — WAVE 5D: F-05B-13 rep_tb exclude_closing]
4: # [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Dukungan Akun PB1 pada Rekap Pajak]
5: # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Penyelarasan pph_final_umkm_dibayar F-73 pada rep_pajak]
6: # [OVERRIDE FROZEN FILE — WAVE 5B: Hardening rep_dp_position]
```

```python
29: @router.get("/api/reports/trial-balance")
30: def rep_tb(year: Optional[str] = None, month: Optional[str] = None, exclude_closing: bool = False):
31:     if not year:
32:         year = str(datetime.now().year)
33:     with db() as c:
34:         branch_id = get_current_branch_id(c)
35:         data = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=exclude_closing)
36:         td = sum((r['mutasi_debit']  for r in data), from_sen(0))
37:         tk = sum((r['mutasi_kredit'] for r in data), from_sen(0))
38:         return {"rows": data, "total_debit": td, "total_kredit": tk, "is_balance": td == tk}
```
