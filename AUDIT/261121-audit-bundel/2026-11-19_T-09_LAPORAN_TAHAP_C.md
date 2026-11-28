# LAPORAN EKSEKUSI TAHAP C — TIKET T-09 (KEPUTUSAN K-12)
**Tanggal:** 2026-11-19  
**Tiket:** `T-09` — Perbaikan & Hardening Modul Setoran Pajak (`tax_settlement_service.py`, API, RBAC, & UI)  
**Keputusan Kunci:** `K-12` (Opsi A Bersih — Zero DDL Change, Zero Over-Engineering, Zero Hardcode, Zero Silent Fallback)

---

## 1. VERIFIKASI INTEGRITAS DB PRODUCTION (`dbx\coffee - REMBRANDT.db`)

DB Production hanya diakses *read-only* pada Tahap A/B dan sama sekali tidak disentuh pada Tahap C (seluruh `pytest` berjalan pada DB terisolasi `tmp_path` dengan data sintetik netral `SYN-*`).

| Tahap Pemeriksaan | Path Berkas | SHA256 |
|---|---|---|
| Baseline / `SHA256_BEFORE` | `C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db` | `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01` |
| `SHA256_AFTER` (Pasca-Eksekusi & Uji Regresi) | `C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db` | `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01` |

Output aktual `Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`:

```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Status Integritas DB Production:** **IDENTIK 100%** (0 byte berubah).

---

## 2. DAFTAR BERKAS YANG DIMODIFIKASI

### A. 4 Berkas Terotorisasi `[OVERRIDE FROZEN FILE]` (`K-12`)
1. [`routes/tax_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py) `[OVERRIDE FROZEN FILE]` — ANSI-SQL `is_active = 1`/`0`, `_require_actor(user)` (`HTTP 401`), validasi ketat Pydantic (`ge=0`, ISO date `tanggal`, format `YYYY-MM` pada `periode`, `reason` non-kosong, `Query` pattern pada `GET /settlements/preview` & `GET /settlements`).
2. [`gl_engine/reports.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py) `[OVERRIDE FROZEN FILE]` — Penghapusan `abs(tax_sen)` pada `commercial_tax_summary` (`L1298, L1300`) agar baris offset/reversal negatif (`REV-...` pasca `T-07`) mengurangi saldo pajak secara berarah.
3. [`payroll/services/gaji_service.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py) `[OVERRIDE FROZEN FILE]` — Penambahan guard pada `del_gaji` (`L905-923`) yang menolak void slip gaji (`HTTP 409`) bila sudah terdaftar pada `tax_settlement_lines` berstatus aktif (`Draft`/`Posted`).
4. [`payroll/services/upah_service.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py) `[OVERRIDE FROZEN FILE]` — Penambahan guard pada `del_upah` (`L842-860`) yang menolak void slip upah (`HTTP 409`) bila sudah terdaftar pada `tax_settlement_lines` berstatus aktif (`Draft`/`Posted`).

### B. Berkas Non-Frozen dalam Skop `K-12`
5. [`core/tax_settlement_service.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_settlement_service.py) — Hardening mesin setoran pajak (`_validate_periode_bounds`, `_validate_iso_date`, `validate_bank_account` berbasis `branch_id`, `check_period_lock` pada `create_settlement` & `post_settlement_payment`, `c.lock_transaction_key(...)`, pencabutan override `payload.kode`, penolakan angka negatif & validasi 1-per-1 `payload.lines` terhadap kandidat resmi server, isolasi `branch_id` di `get_settlement`/`post_settlement_payment`/`void_settlement`/`_resolve_bpjs_tk_settlement_debits`, sinkronisasi `tsh.tanggal = payment_date`, agregasi seluruh `line_id` BPJS TK tanpa `LIMIT 1` + zero silent fallback, resolusi `person_nama` untuk `labor_members`, guard `HTTP 409` saat void `Posted` tanpa jurnal GL, serta konversi SQL ke `:named` + rentang tanggal tanpa `substr`).
6. [`core/auth.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py) — Penambahan helper `require_any_module_write(*module_keys, block_field_mandor=False)` (`L384-436`) berbasis `user_permissions` (zero hardcode username/role selain `is_reserved_role` baku).
7. [`routes/__init__.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/__init__.py) — Pemisahan guard `tax_router` (`(tax_router, None)`): penambahan `_attach_write_guard`, rute `/api/tax/settlements*` menggunakan `require_any_module_view("admin", "reports", "payroll", block_field_mandor=True)` (`GET`) & `require_any_module_write("admin", "payroll", block_field_mandor=True)` (`POST/PUT/PATCH/DELETE`), sedangkan rute non-settlement tetap terkunci `require_module("admin")` untuk mutasi (`L297-319`).
8. [`frontend-v2/src/pages/RekapPajakPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/RekapPajakPage.jsx) — Pembersihan hardcode COA `'6660018'`/`'2230013'`, penggantian `toISOString().split('T')[0]` ke `getLocalDateStr()`, penggantian `window.prompt` void dengan modal `voidModal`, penambahan status & guard `period_lock` dari `/periods/`, kendali tombol tulis dari `user.effective_permissions`, dan penegasan judul/cakupan Setoran PPh 21 & BPJS (Payroll).
9. [`frontend-v2/src/App.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/App.jsx) — Penyelarasan rute `rep/tax` menjadi `moduleKey={['reports', 'admin', 'payroll']}` (`L248`).
10. [`frontend-v2/src/data/menuModules.js`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/data/menuModules.js) — Penyelarasan izin menu `"REP-07"` menjadi `["reports", "admin", "payroll"]` (`L75`).

### C. Berkas Pengujian & Log Audit
11. [`tests/test_t09_tax_settlement.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_t09_tax_settlement.py) — 7 skenario pengujian regresi terisolasi pada SQLite `tmp_path` + COA/tarif sintetik `SYN-*`.
12. [`AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md) — Pencatatan temuan `F-53` s.d. `F-59` (`F-53`..`F-58` `SELESAI`, `F-59` `OPEN`) serta keputusan `K-12`.

### D. Berkas di Luar Skop (`ZERO TOUCH`)
Seluruh berkas terlarang tetap tidak disentuh: `migrations/runner.py`, `routes/period_routes.py`, `routes/reports_api.py`, `routes/report_pdf_api.py`, `frontend-v2/src/pages/DasarPajakPage.jsx`, `frontend-v2/src/pages/LaporanPajakGajiPage.jsx`, `frontend-v2/src/pages/TutupBukuPage.jsx`, serta `dbx\coffee - REMBRANDT.db`.

---

## 3. CUPLIKAN KODE VERBATIM PASCA-EDIT (NOMOR BARIS AKURAT)

### 3.1. `gl_engine/reports.py` `[OVERRIDE FROZEN FILE]` (`L1292-1305`)
```python
1292:                 total_ppn_belum_diposting_sen += tax_sen
1293:             elif status_beban == "SELISIH_JURNAL":
1294:                 total_ppn_selisih_gl_sen += tax_sen
1295:         coa_k = record["coa_kode"]
1296:         if coa_k:
1297:             # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-53] Pertahankan tanda berarah agar baris reversal/offset negatif mengurangi saldo pajak.
1298:             commercial_by_coa[coa_k] = commercial_by_coa.get(coa_k, 0) + tax_sen
1299:         elif record["source_type"] == "SALES_PAYMENT":
1300:             unknown_tax_sen += tax_sen
1301:             unknown_row_count += 1
1302: 
1303:     gl_rows = tax_gl_recap(
1304:         c,
1305:         account_codes=list(commercial_by_coa),
```

### 3.2. `payroll/services/gaji_service.py` `[OVERRIDE FROZEN FILE]` (`L896-924`)
```python
896:     # [OVERRIDE FROZEN FUNCTION: del_gaji — V-06 Zero-Trust Actor Identity Injection]
897:     @staticmethod
898:     def del_gaji(c, header_kode, actor: str = 'system'):
899:         header = GajiRepository.get_header_by_kode(c, header_kode)
900:         if not header or header["status"] == "Void":
901:             return {"ok": True}
902:         from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
903:         if PayrollPaymentRepository.has_posted_payment(c, "gaji_header_kode", header_kode):
904:             raise HTTPException(409, "Gaji tidak dapat di-void karena sudah memiliki Payment Posted.")
905:         # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-54] Blokir void apabila sudah masuk dokumen setoran pajak aktif.
906:         settled_row = c.execute(
907:             """
908:             SELECT tsh.kode, tsh.status
909:             FROM tax_settlement_lines tsl
910:             JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
911:             WHERE tsl.source_type = 'GAJI'
912:               AND tsl.source_kode = ?
913:               AND tsl.branch_id = ?
914:               AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
915:             LIMIT 1
916:             """,
917:             (header_kode, header["branch_id"]),
918:         ).fetchone()
919:         if settled_row:
920:             raise HTTPException(
921:                 409,
922:                 f"Gaji tidak dapat di-void karena sudah masuk dalam dokumen setoran pajak '{settled_row['kode']}' (status: {settled_row['status']}). Batalkan setoran pajak terlebih dahulu.",
923:             )
```

### 3.3. `payroll/services/upah_service.py` `[OVERRIDE FROZEN FILE]` (`L833-860`)
```python
833:     # [OVERRIDE FROZEN FUNCTION: del_upah — V-06 Zero-Trust Actor Identity Injection]
834:     @staticmethod
835:     def del_upah(c, header_kode, actor: str = 'system'):
836:         header = UpahRepository.get_header_by_kode(c, header_kode)
837:         if not header or header["status"] == "Void":
838:             return {"ok": True}
839:         from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
840:         if PayrollPaymentRepository.has_posted_payment(c, "upah_header_kode", header_kode):
841:             raise HTTPException(409, "Upah tidak dapat di-void karena sudah memiliki Payment Posted.")
842:         # [OVERRIDE FROZEN FILE — TIKET T-09 K-12, F-54] Blokir void apabila sudah masuk dokumen setoran pajak aktif.
843:         settled_row = c.execute(
844:             """
845:             SELECT tsh.kode, tsh.status
846:             FROM tax_settlement_lines tsl
847:             JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
848:             WHERE tsl.source_type = 'UPAH'
849:               AND tsl.source_kode = ?
850:               AND tsl.branch_id = ?
851:               AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
852:             LIMIT 1
853:             """,
854:             (header_kode, header["branch_id"]),
855:         ).fetchone()
856:         if settled_row:
857:             raise HTTPException(
858:                 409,
859:                 f"Upah tidak dapat di-void karena sudah masuk dalam dokumen setoran pajak '{settled_row['kode']}' (status: {settled_row['status']}). Batalkan setoran pajak terlebih dahulu.",
860:             )
```

### 3.4. `routes/tax_api.py` `[OVERRIDE FROZEN FILE]`

Header & impor (`L1-15`):
```python
1: from core.time_helper import get_current_time_str, get_current_date_str
2: # =======================================================================
3: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
4: # This file is physically locked. Editing will cause Permission Denied.
5: # =======================================================================
6: # [OVERRIDE FROZEN FILE — TIKET T-09 K-12: Validasi Input, Fail-Closed Actor, & ANSI-SQL Portabilitas]
7: from fastapi import APIRouter, HTTPException, Depends, Query
8: from pydantic import BaseModel
9: from datetime import datetime, date
10: from core.db_adapter import db, rows, row
11: from core.utils import _scalar
12: from core.money import to_sen, from_sen
13: from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch
14: from core.auth import get_current_user
15: from core.audit_service import write_audit
```

Portabilitas ANSI-SQL `is_active = 1`/`0` (`L108-111`, `L391-394`, `L411-418`, `L559`, `L568-571`):
```python
108:     valid_jenis = _scalar(c, 
109:         "SELECT COUNT(*) FROM tax_jenis WHERE kode = ? AND is_active = 1",
110:         (payload.jenis,)
111:     )
```
```python
391:         c.execute(
392:             "UPDATE tax_rates SET is_active = 0, updated_at = ?, updated_by = ? WHERE id = ?",
393:             (now, username, id)
394:         )
```
```python
411:             conflict = row(c.execute(
412:                 """SELECT kode FROM tax_rates 
413:                    WHERE (kode = ? OR link_01 = ?) 
414:                      AND berlaku_mulai = ? 
415:                      AND is_active = 1
416:                      AND id <> ?""",
417:                 (base_code, base_code, existing["berlaku_mulai"], id)
418:             ).fetchone())
```
```python
559:         n_rates = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE jenis = ? AND is_active = 1", (kode,))
```
```python
568:         c.execute(
569:             "UPDATE tax_jenis SET is_active = 0, updated_at = ?, updated_by = ? WHERE kode = ?",
570:             (now, username, kode)
571:         )
```

Pydantic schemas, validator, dan seluruh endpoint settlement + `/ter-rates` (`L578-770`):
```python
578: # ── TAX SETTLEMENT & STATUTORY (TAX-01) ────────────────────────────────────────
579: 
580: from typing import List, Optional
581: from core.tax_settlement_service import (
582:     get_settlement_preview,
583:     list_settlements,
584:     get_settlement,
585:     create_settlement,
586:     post_settlement_payment,
587:     void_settlement,
588: )
589: 
590: 
591: def _require_actor(user: dict) -> str:
592:     actor = (user.get("username") if isinstance(user, dict) else None) or ""
593:     actor = actor.strip()
594:     if not actor:
595:         raise HTTPException(401, "Identitas pengguna tidak ditemukan dalam token.")
596:     return actor
597: 
598: 
599: def _validate_iso_date_str(v: str, label: str) -> str:
600:     clean = (v or "").strip()
601:     try:
602:         parsed = date.fromisoformat(clean)
603:     except (TypeError, ValueError):
604:         raise ValueError(f"{label} wajib berformat YYYY-MM-DD yang valid.") from None
605:     if parsed.isoformat() != clean:
606:         raise ValueError(f"{label} wajib berformat YYYY-MM-DD yang valid.")
607:     return clean
608: 
609: 
610: def _validate_periode_str(v: str) -> str:
611:     clean = (v or "").strip()
612:     parts = clean.split("-")
613:     if len(clean) != 7 or len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
614:         raise ValueError("Periode wajib berformat YYYY-MM.")
615:     if not 1 <= int(parts[1]) <= 12:
616:         raise ValueError("Bulan pada periode harus antara 01 hingga 12.")
617:     return clean
618: 
619: 
620: class TaxSettlementLineCreate(BaseModel):
621:     source_type: str = "GAJI"
622:     source_kode: str
623:     person_kode: str
624:     kat_emp: str = "EMPLOYEE"
625:     nominal_bruto_sen: int = Field(0, ge=0)
626:     pot_bpjs_kes_sen: int = Field(0, ge=0)
627:     pot_bpjs_tk_sen: int = Field(0, ge=0)
628:     pot_pph21_sen: int = Field(0, ge=0)
629:     beban_bpjs_kes_er_sen: int = Field(0, ge=0)
630:     beban_bpjs_tk_er_sen: int = Field(0, ge=0)
631: 
632: 
633: class TaxSettlementCreateBody(BaseModel):
634:     tanggal: str
635:     periode: str
636:     keterangan: Optional[str] = ''
637:     kode: Optional[str] = None
638:     bank_account_kode: Optional[str] = None
639:     sumber_dana_kode: Optional[str] = None
640:     is_direct_post: bool = False
641:     ntpn_billing: Optional[str] = None
642:     lines: List[TaxSettlementLineCreate] = []
643: 
644:     @field_validator('kode', 'bank_account_kode', 'sumber_dana_kode', 'ntpn_billing', mode='before')
645:     @classmethod
646:     def empty_str_to_none(cls, v):
647:         if v == '':
648:             return None
649:         return v
650: 
651:     @field_validator('tanggal', mode='after')
652:     @classmethod
653:     def validate_tanggal(cls, v):
654:         return _validate_iso_date_str(v, "Tanggal dokumen")
655: 
656:     @field_validator('periode', mode='after')
657:     @classmethod
658:     def validate_periode(cls, v):
659:         return _validate_periode_str(v)
660: 
661: 
662: class TaxSettlementPostPaymentBody(BaseModel):
663:     bank_account_kode: str
664:     sumber_dana_kode: Optional[str] = None
665:     tanggal: Optional[str] = None
666:     ntpn_billing: Optional[str] = None
667: 
668:     @field_validator('bank_account_kode', mode='after')
669:     @classmethod
670:     def validate_bank_code(cls, v):
671:         if not v or not v.strip():
672:             raise ValueError('Rekening bank penyetor wajib dipilih.')
673:         return v.strip()
674: 
675:     @field_validator('sumber_dana_kode', 'tanggal', 'ntpn_billing', mode='before')
676:     @classmethod
677:     def empty_str_to_none(cls, v):
678:         if v == '':
679:             return None
680:         return v
681: 
682:     @field_validator('tanggal', mode='after')
683:     @classmethod
684:     def validate_tanggal(cls, v):
685:         if v is None:
686:             return None
687:         return _validate_iso_date_str(v, "Tanggal bayar")
688: 
689: 
690: class TaxSettlementVoidBody(BaseModel):
691:     reason: str
692: 
693:     @field_validator('reason', mode='after')
694:     @classmethod
695:     def validate_reason(cls, v):
696:         clean = (v or '').strip()
697:         if not clean:
698:             raise ValueError('Alasan pembatalan wajib diisi.')
699:         return clean
700: 
701: 
702: @router.get("/settlements/preview")
703: def get_settlement_preview_endpoint(
704:     periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
705:     user: dict = Depends(get_current_user),
706: ):
707:     with db() as c:
708:         branch_id = get_current_branch_id(c)
709:         return get_settlement_preview(c, periode, branch_id)
710: 
711: 
712: @router.get("/settlements")
713: def get_settlements_list_endpoint(
714:     periode: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
715:     user: dict = Depends(get_current_user),
716: ):
717:     with db() as c:
718:         branch_id = get_current_branch_id(c)
719:         return list_settlements(c, periode, branch_id)
720: 
721: 
722: @router.get("/settlements/{kode}")
723: def get_settlement_detail_endpoint(kode: str, user: dict = Depends(get_current_user)):
724:     with db() as c:
725:         branch_id = get_current_branch_id(c)
726:         return get_settlement(c, kode, branch_id)
727: 
728: 
729: @router.post("/settlements")
730: def post_settlement_create_endpoint(b: TaxSettlementCreateBody, user: dict = Depends(get_current_user)):
731:     username = _require_actor(user)
732:     with db() as c:
733:         branch_id = get_current_branch_id(c)
734:         return create_settlement(c, b, username, branch_id)
735: 
736: 
737: @router.post("/settlements/{kode}/post")
738: def post_settlement_execute_endpoint(kode: str, b: TaxSettlementPostPaymentBody, user: dict = Depends(get_current_user)):
739:     username = _require_actor(user)
740:     with db() as c:
741:         branch_id = get_current_branch_id(c)
742:         return post_settlement_payment(
743:             c, kode, b.bank_account_kode, b.sumber_dana_kode,
744:             username, branch_id, b.tanggal, b.ntpn_billing
745:         )
746: 
747: 
748: @router.post("/settlements/{kode}/void")
749: def post_settlement_void_endpoint(kode: str, b: TaxSettlementVoidBody, user: dict = Depends(get_current_user)):
750:     username = _require_actor(user)
751:     with db() as c:
752:         branch_id = get_current_branch_id(c)
753:         return void_settlement(c, kode, b.reason, username, branch_id)
754: 
755: 
756: @router.get("/ter-rates")
757: def get_tax_ter_rates():
758:     """Daftar referensi tarif efektif rata-rata (TER) PPh 21 PP 58/2023."""
759:     with db() as c:
760:         return rows(c.execute(
761:             """
762:             SELECT kode_ter, kategori_ter, tipe_frekuensi,
763:                    min_bruto_sen, max_bruto_sen, rate_bp,
764:                    berlaku_mulai, berlaku_sampai, is_active
765:             FROM tax_ter_rates
766:             WHERE is_active = 1
767:             ORDER BY kategori_ter, tipe_frekuensi, min_bruto_sen
768:             """
769:         ).fetchall())
```

### 3.5. `core/tax_settlement_service.py` (Non-Frozen)

Validator periode & ISO date serta `validate_bank_account` (`L1-46`, `L88-115`):
```python
1: import calendar
2: from datetime import date
3: import logging
4: from typing import Dict, List, Optional, Any
5: from fastapi import HTTPException
6: from core.time_helper import get_current_time_str, get_current_date_str
7: from core.db_adapter import db, rows, row
8: from core.money import to_sen, from_sen
9: from core.enums import SystemModule
10: from core.settings import require_setting, get_setting, get_current_branch_id
11: from core.audit_service import write_audit
12: from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
13: from core.utils import check_period_lock
14: 
15: _log = logging.getLogger(__name__)
16: 
17: 
18: def _validate_periode_bounds(periode: str) -> tuple[str, str]:
19:     """Validasi format periode YYYY-MM dan kembalikan (start_date, next_month_start) ANSI-SQL aman."""
20:     clean = (periode or "").strip()
21:     parts = clean.split("-")
22:     if len(clean) != 7 or len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
23:         raise HTTPException(400, f"Format periode '{periode}' tidak valid. Wajib YYYY-MM.")
24:     year_num = int(parts[0])
25:     month_num = int(parts[1])
26:     if not 1 <= month_num <= 12:
27:         raise HTTPException(400, f"Bulan pada periode '{periode}' tidak valid (01-12).")
28:     start_date = f"{year_num:04d}-{month_num:02d}-01"
29:     if month_num == 12:
30:         next_month_start = f"{year_num + 1:04d}-01-01"
31:     else:
32:         next_month_start = f"{year_num:04d}-{month_num + 1:02d}-01"
33:     return start_date, next_month_start
34: 
35: 
36: def _validate_iso_date(tanggal: str, label: str = "Tanggal") -> str:
37:     """Validasi format tanggal ISO YYYY-MM-DD secara ketat."""
38:     clean = (tanggal or "").strip()
39:     try:
40:         parsed = date.fromisoformat(clean)
41:     except (TypeError, ValueError):
42:         raise HTTPException(400, f"{label} '{tanggal}' tidak valid. Gunakan format YYYY-MM-DD.") from None
43:     if parsed.isoformat() != clean:
44:         raise HTTPException(400, f"{label} '{tanggal}' tidak valid. Gunakan format YYYY-MM-DD.")
45:     return clean
```
```python
88: def validate_bank_account(c, bank_account_kode: str, branch_id: Optional[int] = None) -> dict:
89:     """Validasi rekening bank untuk penyetoran pajak/BPJS (Universal COA & isolasi cabang)."""
90:     if not bank_account_kode or not bank_account_kode.strip():
91:         raise HTTPException(400, "Rekening bank penyetor wajib dipilih.")
92: 
93:     acc = c.execute(
94:         """
95:         SELECT kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id
96:         FROM bank_accounts
97:         WHERE kode = :kode
98:         """,
99:         {"kode": bank_account_kode.strip()},
100:     ).fetchone()
101:     if not acc:
102:         raise HTTPException(400, f"Rekening bank dengan kode '{bank_account_kode}' tidak ditemukan.")
103:     acc_dict = dict(acc)
104:     if branch_id and branch_id != 0:
105:         acc_branch = int(acc_dict.get("branch_id") or 0)
106:         if acc_branch != 0 and acc_branch != int(branch_id):
107:             raise HTTPException(
108:                 403,
109:                 f"Rekening bank '{bank_account_kode}' bukan milik cabang aktif (cabang {branch_id}).",
110:             )
111:     if not acc_dict.get("is_active"):
112:         raise HTTPException(400, f"Rekening bank '{bank_account_kode}' ({acc_dict.get('bank_nama')}) dalam status non-aktif.")
113:     if not acc_dict.get("coa_kode"):
114:         raise HTTPException(400, f"Rekening bank '{bank_account_kode}' belum memiliki konfigurasi Akun COA.")
115:     return acc_dict
```

`get_settlement_preview` (`L148-366`):
```python
148: def get_settlement_preview(c, periode: str, branch_id: int) -> dict:
149:     """
150:     Menghitung rekapitulasi kewajiban statutory (PPh 21 & BPJS) dari slip gaji/upah
151:     yang telah berstatus 'Posted' pada periode tertentu dan belum pernah disetor.
152:     Menggunakan `payroll_pph21_results` & `payroll_bpjs_results` sebagai 1 sumber kebenaran
153:     (termasuk PPh 21 skema NETT & kompensasi lebih bayar Desember), dengan fallback aman
154:     ke kolom baris slip gaji/upah bila snapshot historis tidak tersedia.
155:     """
156:     start_date, next_month_start = _validate_periode_bounds(periode)
157:     params = {
158:         "periode": periode.strip(),
159:         "branch_id": branch_id,
160:         "start_date": start_date,
161:         "next_month_start": next_month_start,
162:     }
163:     gaji_candidates = c.execute(
164:         """
165:         SELECT 
166:             'GAJI' AS source_type,
167:             gh.kode AS source_kode,
168:             gl.employee_kode AS person_kode,
169:             'EMPLOYEE' AS kat_emp,
170:             COALESCE(
171:                 ppr.current_bruto_sen,
172:                 COALESCE(gl.gaji_pokok,0) + COALESCE(gl.tunj_jabatan,0) + COALESCE(gl.tunj_makan,0) + 
173:                 COALESCE(gl.tunj_transport,0) + COALESCE(gl.lembur,0) + COALESCE(gl.tunj_lain,0)
174:             ) AS nominal_bruto_sen,
175:             COALESCE(pbr.pot_bpjs_kes_sen, gl.pot_bpjs_kes, 0) AS pot_bpjs_kes_sen,
176:             COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, gl.pot_bpjs_tk, 0) AS pot_bpjs_tk_sen,
177:             COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) AS pot_pph21_gross_sen,
178:             COALESCE(ppr.pph21_refund_sen, gl.pph21_refund_sen, 0) AS pph21_refund_sen,
179:             COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) AS pot_pph21_sen,
180:             COALESCE(pbr.pot_bpjs_kes_er_sen, gl.pot_bpjs_kes_er, 0) AS beban_bpjs_kes_er_sen,
181:             COALESCE(
182:                 pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
183:                 pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
184:                 gl.pot_bpjs_tk_er,
185:                 0
186:             ) AS beban_bpjs_tk_er_sen,
187:             e.nama AS person_nama
188:         FROM gaji_lines gl
189:         JOIN gaji_header gh ON gh.kode = gl.header_kode
190:         JOIN employees e ON e.kode = gl.employee_kode
191:         LEFT JOIN payroll_pph21_results ppr
192:           ON ppr.source_type = 'GAJI'
193:          AND ppr.source_kode = gh.kode
194:          AND ppr.line_id = gl.id
195:          AND ppr.is_void = 0
196:         LEFT JOIN payroll_bpjs_results pbr
197:           ON pbr.source_type = 'GAJI'
198:          AND pbr.source_kode = gh.kode
199:          AND pbr.line_id = gl.id
200:          AND pbr.is_void = 0
201:         WHERE gh.periode = :periode
202:           AND (gh.branch_id = :branch_id OR :branch_id = 0)
203:           AND UPPER(gh.status) = 'POSTED'
204:           AND (
205:               COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) > 0
206:               OR COALESCE(ppr.pph21_refund_sen, gl.pph21_refund_sen, 0) > 0
207:               OR COALESCE(pbr.pot_bpjs_kes_sen, gl.pot_bpjs_kes, 0) > 0
208:               OR COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, gl.pot_bpjs_tk, 0) > 0
209:               OR COALESCE(pbr.pot_bpjs_kes_er_sen, gl.pot_bpjs_kes_er, 0) > 0
210:               OR COALESCE(
211:                   pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
212:                   pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
213:                   gl.pot_bpjs_tk_er,
214:                   0
215:               ) > 0
216:           )
217:           AND NOT EXISTS (
218:               SELECT 1 FROM tax_settlement_lines tsl
219:               JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
220:               WHERE tsl.source_type = 'GAJI'
221:                 AND tsl.source_kode = gh.kode
222:                 AND tsl.person_kode = gl.employee_kode
223:                 AND (tsh.branch_id = :branch_id OR :branch_id = 0)
224:                 AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
225:           )
226:         ORDER BY gh.kode, gl.employee_kode
227:         """,
228:         params
229:     ).fetchall()
230: 
231:     upah_candidates = c.execute(
232:         """
233:         SELECT 
234:             'UPAH' AS source_type,
235:             uh.kode AS source_kode,
236:             COALESCE(
237:                 NULLIF(ul.worker_kode, ''),
238:                 ppr.person_kode,
239:                 NULLIF(lm.worker_kode, ''),
240:                 CAST(ul.member_id AS TEXT)
241:             ) AS person_kode,
242:             'WORKER' AS kat_emp,
243:             COALESCE(
244:                 ppr.current_bruto_sen,
245:                 COALESCE(ul.upah_pokok,0) + COALESCE(ul.lembur,0) + COALESCE(ul.uang_makan,0) + 
246:                 COALESCE(ul.uang_transport,0) + COALESCE(ul.uang_lain,0)
247:             ) AS nominal_bruto_sen,
248:             COALESCE(pbr.pot_bpjs_kes_sen, ul.pot_bpjs_kes, 0) AS pot_bpjs_kes_sen,
249:             COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, ul.pot_bpjs_tk, 0) AS pot_bpjs_tk_sen,
250:             COALESCE(ppr.pot_pph21_sen, ul.pot_pph21, 0) AS pot_pph21_gross_sen,
251:             COALESCE(ppr.pph21_refund_sen, ul.pph21_refund_sen, 0) AS pph21_refund_sen,
252:             COALESCE(ppr.pot_pph21_sen, ul.pot_pph21, 0) AS pot_pph21_sen,
253:             COALESCE(pbr.pot_bpjs_kes_er_sen, 0) AS beban_bpjs_kes_er_sen,
254:             COALESCE(
255:                 pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
256:                 pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
257:                 0
258:             ) AS beban_bpjs_tk_er_sen,
259:             COALESCE(
260:                 w.nama,
261:                 lm.nama,
262:                 NULLIF(ul.worker_kode, ''),
263:                 ppr.person_kode,
264:                 CAST(ul.member_id AS TEXT)
265:             ) AS person_nama
266:         FROM upah_lines ul
267:         JOIN upah_header uh ON uh.kode = ul.header_kode
268:         LEFT JOIN labor_members lm ON lm.id = ul.member_id
269:         LEFT JOIN workers w ON w.kode = COALESCE(NULLIF(ul.worker_kode, ''), NULLIF(lm.worker_kode, ''))
270:         LEFT JOIN payroll_pph21_results ppr
271:           ON ppr.source_type = 'UPAH'
272:          AND ppr.source_kode = uh.kode
273:          AND ppr.line_id = ul.id
274:          AND ppr.is_void = 0
275:         LEFT JOIN payroll_bpjs_results pbr
276:           ON pbr.source_type = 'UPAH'
277:          AND pbr.source_kode = uh.kode
278:          AND pbr.line_id = ul.id
279:          AND pbr.is_void = 0
280:         WHERE uh.tanggal >= :start_date
281:           AND uh.tanggal < :next_month_start
282:           AND (uh.branch_id = :branch_id OR :branch_id = 0)
283:           AND UPPER(uh.status) = 'POSTED'
284:           AND (
285:               COALESCE(ppr.pot_pph21_sen, ul.pot_pph21, 0) > 0
286:               OR COALESCE(ppr.pph21_refund_sen, ul.pph21_refund_sen, 0) > 0
287:               OR COALESCE(pbr.pot_bpjs_kes_sen, ul.pot_bpjs_kes, 0) > 0
288:               OR COALESCE(pbr.pot_bpjs_tk_jht_sen + pbr.pot_bpjs_tk_jp_sen, ul.pot_bpjs_tk, 0) > 0
289:               OR COALESCE(pbr.pot_bpjs_kes_er_sen, 0) > 0
290:               OR COALESCE(
291:                   pbr.pot_bpjs_tk_jht_er_sen + pbr.pot_bpjs_tk_jp_er_sen +
292:                   pbr.pot_bpjs_tk_jkk_er_sen + pbr.pot_bpjs_tk_jkm_er_sen,
293:                   0
294:               ) > 0
295:           )
296:           AND NOT EXISTS (
297:               SELECT 1 FROM tax_settlement_lines tsl
298:               JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
299:               WHERE tsl.source_type = 'UPAH'
300:                 AND tsl.source_kode = uh.kode
301:                 AND tsl.person_kode = COALESCE(
302:                     NULLIF(ul.worker_kode, ''),
303:                     ppr.person_kode,
304:                     NULLIF(lm.worker_kode, ''),
305:                     CAST(ul.member_id AS TEXT)
306:                 )
307:                 AND (tsh.branch_id = :branch_id OR :branch_id = 0)
308:                 AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
309:           )
310:         ORDER BY uh.kode, person_kode
311:         """,
312:         params
313:     ).fetchall()
314: 
315:     raw_lines = [dict(r) for r in gaji_candidates] + [dict(r) for r in upah_candidates]
316:     all_lines, tot_pph21_gross, tot_pph21_refund, excess_pph21_refund = _apply_pph21_refund_compensation(raw_lines)
317: 
318:     unconsolidated_rows = c.execute(
319:         """
320:         SELECT gmh.kode
321:         FROM gaji_mingguan_header gmh
322:         WHERE gmh.tanggal >= :start_date
323:           AND gmh.tanggal < :next_month_start
324:           AND (gmh.branch_id = :branch_id OR :branch_id = 0)
325:           AND UPPER(gmh.status) = 'POSTED'
326:           AND NOT EXISTS (
327:               SELECT 1 FROM payroll_consolidation_events pce
328:               WHERE pce.weekly_source_kode = gmh.kode AND pce.is_void = 0
329:           )
330:         ORDER BY gmh.kode
331:         """,
332:         params,
333:     ).fetchall()
334:     unconsolidated_weekly_kodes = [r["kode"] for r in unconsolidated_rows]
335: 
336:     tot_bruto = sum(l["nominal_bruto_sen"] for l in all_lines)
337:     tot_pph21 = sum(l["pot_pph21_sen"] for l in all_lines)
338:     tot_bpjs_kes = sum(l["pot_bpjs_kes_sen"] + l["beban_bpjs_kes_er_sen"] for l in all_lines)
339:     tot_bpjs_tk = sum(l["pot_bpjs_tk_sen"] + l["beban_bpjs_tk_er_sen"] for l in all_lines)
340:     grand_tot = tot_pph21 + tot_bpjs_kes + tot_bpjs_tk
341: 
342:     return {
343:         "periode": periode.strip(),
344:         "lines": all_lines,
345:         "unconsolidated_weekly_kodes": unconsolidated_weekly_kodes,
346:         "metrics": {
347:             "total_personel": len(all_lines),
348:             "total_bruto_sen": tot_bruto,
349:             "total_bruto": from_sen(tot_bruto),
350:             "total_pph21_gross_sen": tot_pph21_gross,
351:             "total_pph21_gross": from_sen(tot_pph21_gross),
352:             "total_pph21_refund_sen": tot_pph21_refund,
353:             "total_pph21_refund": from_sen(tot_pph21_refund),
354:             "excess_pph21_refund_sen": excess_pph21_refund,
355:             "excess_pph21_refund": from_sen(excess_pph21_refund),
356:             "total_pph21_sen": tot_pph21,
357:             "total_pph21": from_sen(tot_pph21),
358:             "total_bpjs_kes_sen": tot_bpjs_kes,
359:             "total_bpjs_kes": from_sen(tot_bpjs_kes),
360:             "total_bpjs_tk_sen": tot_bpjs_tk,
361:             "total_bpjs_tk": from_sen(tot_bpjs_tk),
362:             "grand_total_sen": grand_tot,
363:             "grand_total": from_sen(grand_tot),
364:             "unconsolidated_weekly_count": len(unconsolidated_weekly_kodes),
365:         }
366:     }
```

`list_settlements` & `get_settlement` (`L369-514`):
```python
369: def list_settlements(c, periode: Optional[str] = None, branch_id: Optional[int] = None) -> list:
370:     """Mengambil daftar berkas tax_settlement_header beserta ringkasan nilai dan data bank."""
371:     query = """
372:         SELECT 
373:             tsh.kode,
374:             tsh.tanggal,
375:             tsh.periode,
376:             tsh.keterangan,
377:             tsh.status,
378:             tsh.journal_ref_posting_kode,
379:             tsh.bank_account_kode,
380:             tsh.sumber_dana_kode,
381:             tsh.link_01 AS ntpn_billing,
382:             tsh.branch_id,
383:             tsh.created_at,
384:             tsh.created_by,
385:             tsh.updated_at,
386:             tsh.updated_by,
387:             ba.bank_nama,
388:             ba.no_rekening,
389:             ba.nama_rekening,
390:             COALESCE(SUM(tsl.nominal_bruto_sen), 0) AS total_bruto_sen,
391:             COALESCE(SUM(tsl.pot_pph21_sen), 0) AS total_pph21_sen,
392:             COALESCE(SUM(tsl.pot_bpjs_kes_sen + tsl.beban_bpjs_kes_er_sen), 0) AS total_bpjs_kes_sen,
393:             COALESCE(SUM(tsl.pot_bpjs_tk_sen + tsl.beban_bpjs_tk_er_sen), 0) AS total_bpjs_tk_sen,
394:             COALESCE(SUM(tsl.pot_pph21_sen + tsl.pot_bpjs_kes_sen + tsl.beban_bpjs_kes_er_sen + 
395:                          tsl.pot_bpjs_tk_sen + tsl.beban_bpjs_tk_er_sen), 0) AS grand_total_sen
396:         FROM tax_settlement_header tsh
397:         LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
398:         LEFT JOIN tax_settlement_lines tsl ON tsl.header_kode = tsh.kode
399:     """
400:     conditions = []
401:     params: Dict[str, Any] = {}
402:     if periode:
403:         _validate_periode_bounds(periode)
404:         conditions.append("tsh.periode = :periode")
405:         params["periode"] = periode.strip()
406:     if branch_id and branch_id != 0:
407:         conditions.append("tsh.branch_id = :branch_id")
408:         params["branch_id"] = branch_id
409: 
410:     if conditions:
411:         query += " WHERE " + " AND ".join(conditions)
412: 
413:     query += " GROUP BY tsh.kode ORDER BY tsh.tanggal DESC, tsh.kode DESC"
414: 
415:     raw = c.execute(query, params).fetchall()
416:     results = []
417:     for r in raw:
418:         d = dict(r)
419:         d["ntpn_billing"] = d.get("ntpn_billing") or d.get("link_01") or ""
420:         d["total_bruto"] = from_sen(d["total_bruto_sen"])
421:         d["total_pph21"] = from_sen(d["total_pph21_sen"])
422:         d["total_bpjs_kes"] = from_sen(d["total_bpjs_kes_sen"])
423:         d["total_bpjs_tk"] = from_sen(d["total_bpjs_tk_sen"])
424:         d["grand_total"] = from_sen(d["grand_total_sen"])
425:         results.append(d)
426:     return results
427: 
428: 
429: def get_settlement(c, kode: str, branch_id: Optional[int] = None) -> dict:
430:     """Mengambil satu dokumen settlement pajak beserta seluruh rincian barisnya."""
431:     params: Dict[str, Any] = {"kode": kode}
432:     branch_clause = ""
433:     if branch_id and branch_id != 0:
434:         branch_clause = " AND tsh.branch_id = :branch_id"
435:         params["branch_id"] = branch_id
436: 
437:     h_row = c.execute(
438:         f"""
439:         SELECT 
440:             tsh.*,
441:             ba.bank_nama,
442:             ba.no_rekening,
443:             ba.nama_rekening
444:         FROM tax_settlement_header tsh
445:         LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
446:         WHERE tsh.kode = :kode{branch_clause}
447:         """,
448:         params,
449:     ).fetchone()
450:     if not h_row:
451:         raise HTTPException(404, f"Dokumen settlement pajak '{kode}' tidak ditemukan.")
452: 
453:     header = dict(h_row)
454:     header["ntpn_billing"] = header.get("link_01") or ""
455:     lines_raw = c.execute(
456:         """
457:         SELECT 
458:             tsl.*,
459:             CASE 
460:                 WHEN tsl.kat_emp = 'EMPLOYEE' THEN (SELECT nama FROM employees WHERE kode = tsl.person_kode LIMIT 1)
461:                 ELSE COALESCE(
462:                     (SELECT nama FROM workers WHERE kode = tsl.person_kode LIMIT 1),
463:                     (SELECT lm.nama FROM labor_members lm WHERE CAST(lm.id AS TEXT) = tsl.person_kode LIMIT 1),
464:                     (SELECT lm.nama FROM upah_lines ul
465:                      JOIN labor_members lm ON lm.id = ul.member_id
466:                      WHERE ul.header_kode = tsl.source_kode
467:                        AND COALESCE(NULLIF(ul.worker_kode, ''), NULLIF(lm.worker_kode, ''), CAST(ul.member_id AS TEXT)) = tsl.person_kode
468:                      LIMIT 1)
469:                 )
470:             END AS person_nama
471:         FROM tax_settlement_lines tsl
472:         WHERE tsl.header_kode = :kode
473:         ORDER BY tsl.id ASC
474:         """,
475:         {"kode": kode},
476:     ).fetchall()
477: 
478:     lines = []
479:     for l in lines_raw:
480:         ld = dict(l)
481:         ld["nominal_bruto"] = from_sen(ld["nominal_bruto_sen"])
482:         ld["pot_pph21"] = from_sen(ld["pot_pph21_sen"])
483:         ld["pot_bpjs_kes"] = from_sen(ld["pot_bpjs_kes_sen"])
484:         ld["pot_bpjs_tk"] = from_sen(ld["pot_bpjs_tk_sen"])
485:         ld["beban_bpjs_kes_er"] = from_sen(ld["beban_bpjs_kes_er_sen"])
486:         ld["beban_bpjs_tk_er"] = from_sen(ld["beban_bpjs_tk_er_sen"])
487:         ld["total_setor_sen"] = (
488:             ld["pot_pph21_sen"] + ld["pot_bpjs_kes_sen"] + ld["beban_bpjs_kes_er_sen"] +
489:             ld["pot_bpjs_tk_sen"] + ld["beban_bpjs_tk_er_sen"]
490:         )
491:         ld["total_setor"] = from_sen(ld["total_setor_sen"])
492:         lines.append(ld)
493: 
494:     tot_bruto = sum(l["nominal_bruto_sen"] for l in lines)
495:     tot_pph21 = sum(l["pot_pph21_sen"] for l in lines)
496:     tot_bpjs_kes = sum(l["pot_bpjs_kes_sen"] + l["beban_bpjs_kes_er_sen"] for l in lines)
497:     tot_bpjs_tk = sum(l["pot_bpjs_tk_sen"] + l["beban_bpjs_tk_er_sen"] for l in lines)
498:     grand_tot = tot_pph21 + tot_bpjs_kes + tot_bpjs_tk
499: 
500:     header["lines"] = lines
501:     header["metrics"] = {
502:         "total_lines": len(lines),
503:         "total_bruto_sen": tot_bruto,
504:         "total_bruto": from_sen(tot_bruto),
505:         "total_pph21_sen": tot_pph21,
506:         "total_pph21": from_sen(tot_pph21),
507:         "total_bpjs_kes_sen": tot_bpjs_kes,
508:         "total_bpjs_kes": from_sen(tot_bpjs_kes),
509:         "total_bpjs_tk_sen": tot_bpjs_tk,
510:         "total_bpjs_tk": from_sen(tot_bpjs_tk),
511:         "grand_total_sen": grand_tot,
512:         "grand_total": from_sen(grand_tot),
513:     }
514:     return header
```

`create_settlement`, `_resolve_bpjs_tk_settlement_debits`, `post_settlement_payment`, dan `void_settlement` (`L517-1043`):
```python
517: def create_settlement(c, payload, username: str, branch_id: int) -> dict:
518:     """
519:     Membuat dokumen penyelesaian pajak (Draft atau Langsung Post).
520:     Jika is_direct_post=True, bank_account_kode WAJIB disertakan dan valid.
521:     """
522:     now = get_current_time_str()
523:     tanggal = _validate_iso_date(payload.tanggal or get_current_date_str(), "Tanggal dokumen")
524:     periode = (payload.periode or "").strip()
525:     _validate_periode_bounds(periode)
526:     check_period_lock(c, tanggal)
527: 
528:     c.lock_transaction_key(f"tax-settlement:{branch_id}:{periode}")
529: 
530:     # Validasi awal rekening bank (jika direct post wajib; jika draft dan diisi tetap divalidasi)
531:     if payload.is_direct_post:
532:         if not payload.bank_account_kode:
533:             raise HTTPException(400, "Pencairan/penyetoran langsung memerlukan pilihan Rekening Bank penyetor.")
534:         validate_bank_account(c, payload.bank_account_kode, branch_id=branch_id)
535:     elif payload.bank_account_kode:
536:         validate_bank_account(c, payload.bank_account_kode, branch_id=branch_id)
537: 
538:     # Selalu terbitkan nomor resmi melalui mesin penomoran server (abaikan override kode klien)
539:     kode = _generate_settlement_kode(c, tanggal)
540: 
541:     preview = get_settlement_preview(c, periode, branch_id)
542:     candidate_lines = preview["lines"]
543:     candidate_map = {
544:         (item["source_type"], item["source_kode"], item["person_kode"]): item
545:         for item in candidate_lines
546:     }
547: 
548:     money_fields = (
549:         "nominal_bruto_sen",
550:         "pot_bpjs_kes_sen",
551:         "pot_bpjs_tk_sen",
552:         "pot_pph21_sen",
553:         "beban_bpjs_kes_er_sen",
554:         "beban_bpjs_tk_er_sen",
555:     )
556: 
557:     raw_payload_lines = payload.lines or []
558:     lines_to_insert: list[dict] = []
559:     if not raw_payload_lines:
560:         if not candidate_lines:
561:             raise HTTPException(400, f"Tidak ada data potongan pajak atau iuran BPJS yang siap disetor untuk periode {periode}.")
562:         lines_to_insert = candidate_lines
563:     else:
564:         seen_keys: set[tuple[str, str, str]] = set()
565:         for item in raw_payload_lines:
566:             item_dict = item if isinstance(item, dict) else item.model_dump()
567:             for mf in money_fields:
568:                 raw_val = item_dict.get(mf, 0)
569:                 if raw_val is None:
570:                     raw_val = 0
571:                 if int(raw_val) < 0:
572:                     raise HTTPException(400, f"Nilai '{mf}' pada rincian setoran pajak tidak boleh negatif.")
573: 
574:             stype = (item_dict.get("source_type") or "").strip().upper()
575:             skode = (item_dict.get("source_kode") or "").strip()
576:             pkode = (item_dict.get("person_kode") or "").strip()
577:             key = (stype, skode, pkode)
578:             if key in seen_keys:
579:                 raise HTTPException(400, f"Duplikasi baris setoran untuk {stype} '{skode}' - '{pkode}'.")
580:             seen_keys.add(key)
581: 
582:             auth_item = candidate_map.get(key)
583:             if not auth_item:
584:                 already_settled = c.execute(
585:                     """
586:                     SELECT tsh.kode, tsh.status
587:                     FROM tax_settlement_lines tsl
588:                     JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
589:                     WHERE tsl.source_type = :stype
590:                       AND tsl.source_kode = :skode
591:                       AND tsl.person_kode = :pkode
592:                       AND (tsh.branch_id = :branch_id OR :branch_id = 0)
593:                       AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
594:                     LIMIT 1
595:                     """,
596:                     {"stype": stype, "skode": skode, "pkode": pkode, "branch_id": branch_id},
597:                 ).fetchone()
598:                 if already_settled:
599:                     raise HTTPException(
600:                         409,
601:                         f"Data {stype} '{skode}' untuk '{pkode}' sudah terdaftar pada dokumen setoran '{already_settled['kode']}' ({already_settled['status']}).",
602:                     )
603:                 raise HTTPException(
604:                     400,
605:                     f"Baris setoran {stype} '{skode}' untuk '{pkode}' tidak valid, belum berstatus Posted, atau bukan milik cabang/periode {periode}.",
606:                 )
607: 
608:             if (item_dict.get("kat_emp") or "").strip().upper() != (auth_item.get("kat_emp") or "").strip().upper():
609:                 raise HTTPException(400, f"Kategori personel untuk {stype} '{skode}' - '{pkode}' tidak sesuai data server.")
610:             for mf in money_fields:
611:                 if int(item_dict.get(mf, 0) or 0) != int(auth_item.get(mf, 0) or 0):
612:                     raise HTTPException(
613:                         400,
614:                         f"Nominal '{mf}' untuk {stype} '{skode}' - '{pkode}' tidak cocok dengan perhitungan resmi server.",
615:                     )
616:             lines_to_insert.append(auth_item)
617: 
618:     # Insert Header
619:     clean_ntpn = (getattr(payload, "ntpn_billing", None) or "").strip() or None
620:     c.execute(
621:         """
622:         INSERT INTO tax_settlement_header (
623:             kode, tanggal, periode, keterangan, status, version, branch_id,
624:             created_at, created_by, bank_account_kode, sumber_dana_kode, link_01
625:         ) VALUES (
626:             :kode, :tanggal, :periode, :keterangan, 'Draft', 1, :branch_id,
627:             :created_at, :created_by, :bank_account_kode, :sumber_dana_kode, :link_01
628:         )
629:         """,
630:         {
631:             "kode": kode,
632:             "tanggal": tanggal,
633:             "periode": periode,
634:             "keterangan": payload.keterangan or f"Setoran Pajak & BPJS Masa {periode}",
635:             "branch_id": branch_id,
636:             "created_at": now,
637:             "created_by": username,
638:             "bank_account_kode": payload.bank_account_kode or None,
639:             "sumber_dana_kode": payload.sumber_dana_kode or None,
640:             "link_01": clean_ntpn,
641:         },
642:     )
643: 
644:     # Insert Lines (tanpa silent negative clamping)
645:     line_idx = 1
646:     for item in lines_to_insert:
647:         item_dict = item if isinstance(item, dict) else item.model_dump()
648:         for mf in money_fields:
649:             if int(item_dict.get(mf, 0) or 0) < 0:
650:                 raise HTTPException(400, f"Nilai '{mf}' tidak boleh negatif.")
651:         c.execute(
652:             """
653:             INSERT INTO tax_settlement_lines (
654:                 header_kode, id, source_type, source_kode, person_kode, kat_emp,
655:                 nominal_bruto_sen, pot_bpjs_kes_sen, pot_bpjs_tk_sen, pot_pph21_sen,
656:                 beban_bpjs_kes_er_sen, beban_bpjs_tk_er_sen, branch_id, created_at, created_by
657:             ) VALUES (
658:                 :header_kode, :id, :source_type, :source_kode, :person_kode, :kat_emp,
659:                 :nominal_bruto_sen, :pot_bpjs_kes_sen, :pot_bpjs_tk_sen, :pot_pph21_sen,
660:                 :beban_bpjs_kes_er_sen, :beban_bpjs_tk_er_sen, :branch_id, :created_at, :created_by
661:             )
662:             """,
663:             {
664:                 "header_kode": kode,
665:                 "id": line_idx,
666:                 "source_type": item_dict.get("source_type", "GAJI"),
667:                 "source_kode": item_dict.get("source_kode", ""),
668:                 "person_kode": item_dict.get("person_kode", ""),
669:                 "kat_emp": item_dict.get("kat_emp", "EMPLOYEE"),
670:                 "nominal_bruto_sen": int(item_dict.get("nominal_bruto_sen", 0) or 0),
671:                 "pot_bpjs_kes_sen": int(item_dict.get("pot_bpjs_kes_sen", 0) or 0),
672:                 "pot_bpjs_tk_sen": int(item_dict.get("pot_bpjs_tk_sen", 0) or 0),
673:                 "pot_pph21_sen": int(item_dict.get("pot_pph21_sen", 0) or 0),
674:                 "beban_bpjs_kes_er_sen": int(item_dict.get("beban_bpjs_kes_er_sen", 0) or 0),
675:                 "beban_bpjs_tk_er_sen": int(item_dict.get("beban_bpjs_tk_er_sen", 0) or 0),
676:                 "branch_id": branch_id,
677:                 "created_at": now,
678:                 "created_by": username,
679:             }
680:         )
681:         line_idx += 1
682: 
683:     write_audit(c, table="tax_settlement_header", record_id=kode, action="INSERT", old_value=None, new_value={"kode": kode, "status": "Draft"}, user=username)
684: 
685:     if payload.is_direct_post:
686:         return post_settlement_payment(
687:             c, kode, payload.bank_account_kode, payload.sumber_dana_kode,
688:             username, branch_id, tanggal, ntpn_billing=clean_ntpn
689:         )
690: 
691:     return {"ok": True, "kode": kode, "status": "Draft", "ntpn_billing": clean_ntpn or ""}
692: 
693: 
694: def _resolve_bpjs_tk_settlement_debits(c, lines: list[dict], periode: str, branch_id: int = 0) -> list[JournalLine]:
695:     """
696:     Memecah pelunasan liabilitas BPJS Ketenagakerjaan ke 4 sub-akun resmi
697:     (JHT, JP, JKK, JKM) berdasarkan agregasi seluruh baris aktif `payroll_bpjs_results`,
698:     dengan zero silent fallback: gagal eksplisit HTTP 400 apabila akun liabilitas wajib kosong.
699:     """
700:     akun_tk_agg = (get_setting(c, "akun_hutang_bpjs_tk") or "").strip()
701:     akun_jht = (get_setting(c, "akun_hutang_bpjs_tk_jht") or "").strip()
702:     akun_jp = (get_setting(c, "akun_hutang_bpjs_tk_jp") or "").strip()
703:     akun_jkk = (get_setting(c, "akun_hutang_bpjs_tk_jkk") or "").strip()
704:     akun_jkm = (get_setting(c, "akun_hutang_bpjs_tk_jkm") or "").strip()
705:     distinct_subs = ({akun_jht, akun_jp, akun_jkk, akun_jkm} - {"", akun_tk_agg})
706: 
707:     journal_ref_cache: dict[tuple[str, str], Optional[str]] = {}
708:     journal_credits_cache: dict[str, set[str]] = {}
709:     ordered_slots = ["JHT", "JP", "JKK", "JKM", "UMUM"]
710:     coa_slot_totals: dict[str, int] = {}
711:     coa_labels: dict[str, list[str]] = {}
712: 
713:     def _add_alloc(coa_kode: str, slot_label: str, amount_sen: int) -> None:
714:         if amount_sen <= 0:
715:             return
716:         coa_slot_totals[coa_kode] = coa_slot_totals.get(coa_kode, 0) + amount_sen
717:         labels = coa_labels.setdefault(coa_kode, [])
718:         if slot_label not in labels:
719:             labels.append(slot_label)
720: 
721:     def _source_credit_coas(source_type: str, source_kode: str, snap_jref: Optional[str]) -> set[str]:
722:         key = (source_type, source_kode)
723:         if key not in journal_ref_cache:
724:             jref = snap_jref
725:             if not jref:
726:                 tbl_map = {"GAJI": "gaji_header", "UPAH": "upah_header"}
727:                 tbl = tbl_map.get(source_type)
728:                 if tbl:
729:                     h_jref = c.execute(
730:                         f"SELECT journal_ref_posting_kode FROM {tbl} WHERE kode = :kode AND (branch_id = :branch_id OR :branch_id = 0)",
731:                         {"kode": source_kode, "branch_id": branch_id},
732:                     ).fetchone()
733:                     if h_jref:
734:                         jref = h_jref.get("journal_ref_posting_kode")
735:             journal_ref_cache[key] = jref
736:         jref = journal_ref_cache[key]
737:         if not jref:
738:             return set()
739:         if jref not in journal_credits_cache:
740:             cr_rows = c.execute(
741:                 "SELECT DISTINCT coa_kode FROM journal_lines WHERE header_kode = :jref AND kredit > 0",
742:                 {"jref": jref},
743:             ).fetchall()
744:             journal_credits_cache[jref] = {r["coa_kode"] for r in cr_rows if r.get("coa_kode")}
745:         return journal_credits_cache[jref]
746: 
747:     grouped_tk_totals: dict[tuple[str, str, str], int] = {}
748:     for l in lines:
749:         line_tk_sen = int(l["pot_bpjs_tk_sen"] or 0) + int(l["beban_bpjs_tk_er_sen"] or 0)
750:         if line_tk_sen <= 0:
751:             continue
752:         key = (l["source_type"], l["source_kode"], l["person_kode"])
753:         grouped_tk_totals[key] = grouped_tk_totals.get(key, 0) + line_tk_sen
754: 
755:     for (stype, skode, pkode), line_tk_sen in grouped_tk_totals.items():
756:         bpjs_rows = c.execute(
757:             """
758:             SELECT journal_ref_kode,
759:                    pot_bpjs_tk_jht_sen, pot_bpjs_tk_jp_sen,
760:                    pot_bpjs_tk_jht_er_sen, pot_bpjs_tk_jp_er_sen,
761:                    pot_bpjs_tk_jkk_er_sen, pot_bpjs_tk_jkm_er_sen
762:             FROM payroll_bpjs_results
763:             WHERE source_type = :stype
764:               AND source_kode = :skode
765:               AND person_kode = :pkode
766:               AND (branch_id = :branch_id OR :branch_id = 0)
767:               AND is_void = 0
768:             ORDER BY line_id ASC
769:             """,
770:             {
771:                 "stype": stype,
772:                 "skode": skode,
773:                 "pkode": pkode,
774:                 "branch_id": branch_id,
775:             },
776:         ).fetchall()
777: 
778:         if not bpjs_rows:
779:             agg_req = require_setting(c, "akun_hutang_bpjs_tk", "Akun Hutang BPJS Ketenagakerjaan")
780:             _add_alloc(agg_req, "UMUM", line_tk_sen)
781:             continue
782: 
783:         snap_jref = next((r["journal_ref_kode"] for r in bpjs_rows if r.get("journal_ref_kode")), None)
784:         credit_coas = _source_credit_coas(stype, skode, snap_jref)
785: 
786:         # Jika jurnal sumber benar-benar membukukan seluruh BPJS TK ke akun agregat tunggal
787:         if credit_coas and akun_tk_agg and akun_tk_agg in credit_coas and not (credit_coas & distinct_subs):
788:             _add_alloc(akun_tk_agg, "UMUM", line_tk_sen)
789:             continue
790: 
791:         jht_sen = sum(int(r["pot_bpjs_tk_jht_sen"] or 0) + int(r["pot_bpjs_tk_jht_er_sen"] or 0) for r in bpjs_rows)
792:         jp_sen = sum(int(r["pot_bpjs_tk_jp_sen"] or 0) + int(r["pot_bpjs_tk_jp_er_sen"] or 0) for r in bpjs_rows)
793:         jkk_sen = sum(int(r["pot_bpjs_tk_jkk_er_sen"] or 0) for r in bpjs_rows)
794:         jkm_sen = sum(int(r["pot_bpjs_tk_jkm_er_sen"] or 0) for r in bpjs_rows)
795:         sub_total_sen = jht_sen + jp_sen + jkk_sen + jkm_sen
796: 
797:         if sub_total_sen <= 0 or sub_total_sen > line_tk_sen:
798:             agg_req = require_setting(c, "akun_hutang_bpjs_tk", "Akun Hutang BPJS Ketenagakerjaan")
799:             _add_alloc(agg_req, "UMUM", line_tk_sen)
800:             continue
801: 
802:         sub_specs = (
803:             ("JHT", jht_sen, akun_jht, "akun_hutang_bpjs_tk_jht", "Akun Hutang BPJS TK (JHT)"),
804:             ("JP", jp_sen, akun_jp, "akun_hutang_bpjs_tk_jp", "Akun Hutang BPJS TK (JP)"),
805:             ("JKK", jkk_sen, akun_jkk, "akun_hutang_bpjs_tk_jkk", "Akun Hutang BPJS TK (JKK)"),
806:             ("JKM", jkm_sen, akun_jkm, "akun_hutang_bpjs_tk_jkm", "Akun Hutang BPJS TK (JKM)"),
807:         )
808:         for slot_label, amt_sen, sub_coa, setting_key, setting_label in sub_specs:
809:             if amt_sen <= 0:
810:                 continue
811:             if sub_coa:
812:                 _add_alloc(sub_coa, slot_label, amt_sen)
813:             elif stype == "UPAH" and akun_tk_agg and akun_tk_agg in credit_coas:
814:                 _add_alloc(akun_tk_agg, slot_label, amt_sen)
815:             else:
816:                 require_setting(c, setting_key, setting_label)
817: 
818:         residual_sen = line_tk_sen - sub_total_sen
819:         if residual_sen > 0:
820:             agg_req = require_setting(c, "akun_hutang_bpjs_tk", "Akun Hutang BPJS Ketenagakerjaan")
821:             _add_alloc(agg_req, "UMUM", residual_sen)
822: 
823:     result_lines: list[JournalLine] = []
824:     slot_rank = {name: idx for idx, name in enumerate(ordered_slots)}
825:     for coa_kode in sorted(
826:         coa_slot_totals.keys(),
827:         key=lambda k: min(slot_rank.get(lbl, 99) for lbl in coa_labels.get(k, ["UMUM"])),
828:     ):
829:         amt_sen = coa_slot_totals[coa_kode]
830:         if amt_sen <= 0:
831:             continue
832:         labels = [lbl for lbl in ordered_slots if lbl in coa_labels.get(coa_kode, []) and lbl != "UMUM"]
833:         suffix = f" ({'/'.join(labels)})" if labels else ""
834:         result_lines.append(
835:             JournalLine(
836:                 coa_kode,
837:                 debit=from_sen(amt_sen),
838:                 keterangan=f"Setoran Iuran BPJS Ketenagakerjaan{suffix} {periode}",
839:             )
840:         )
841:     return result_lines
842: 
843: 
844: def post_settlement_payment(
845:     c, kode: str, bank_account_kode: str, sumber_dana_kode: Optional[str],
846:     username: str, branch_id: int, payment_date: Optional[str] = None,
847:     ntpn_billing: Optional[str] = None,
848: ) -> dict:
849:     """
850:     Eksekusi pelunasan/penyetoran billing NTPN PPh 21 atau iuran BPJS.
851:     Menghasilkan Jurnal GL zero-sum:
852:     - Debit: Hutang Pajak / Hutang BPJS (termasuk 4 sub-akun BPJS TK: JHT, JP, JKK, JKM)
853:     - Kredit: COA Rekening Bank penyetor (bank_accounts.coa_kode).
854:     """
855:     now = get_current_time_str()
856:     tanggal = _validate_iso_date(payment_date or get_current_date_str(), "Tanggal bayar")
857:     check_period_lock(c, tanggal)
858: 
859:     c.lock_transaction_key(f"tax-settlement-doc:{kode}")
860: 
861:     params: Dict[str, Any] = {"kode": kode}
862:     branch_clause = ""
863:     if branch_id and branch_id != 0:
864:         branch_clause = " AND branch_id = :branch_id"
865:         params["branch_id"] = branch_id
866: 
867:     h_row = c.execute(f"SELECT * FROM tax_settlement_header WHERE kode = :kode{branch_clause}", params).fetchone()
868:     if not h_row:
869:         raise HTTPException(404, f"Dokumen settlement pajak '{kode}' tidak ditemukan.")
870:     header = dict(h_row)
871:     header["ntpn_billing"] = header.get("link_01") or ""
872:     if header["status"] != "Draft":
873:         raise HTTPException(400, f"Dokumen '{kode}' berstatus '{header['status']}' dan tidak dapat diposting.")
874: 
875:     # Validasi Bank Account dengan isolasi cabang
876:     doc_branch = int(header.get("branch_id") or branch_id or 0)
877:     bank_acc = validate_bank_account(c, bank_account_kode, branch_id=doc_branch)
878:     bank_coa = bank_acc["coa_kode"]
879: 
880:     # Hitung total dari lines
881:     lines = c.execute(
882:         "SELECT * FROM tax_settlement_lines WHERE header_kode = :kode ORDER BY id ASC",
883:         {"kode": kode},
884:     ).fetchall()
885:     if not lines:
886:         raise HTTPException(400, f"Dokumen '{kode}' tidak memiliki baris rincian pajak.")
887: 
888:     tot_pph21_sen = sum(l["pot_pph21_sen"] for l in lines)
889:     tot_bpjs_kes_sen = sum(l["pot_bpjs_kes_sen"] + l["beban_bpjs_kes_er_sen"] for l in lines)
890:     tot_bpjs_tk_sen = sum(l["pot_bpjs_tk_sen"] + l["beban_bpjs_tk_er_sen"] for l in lines)
891:     grand_total_sen = tot_pph21_sen + tot_bpjs_kes_sen + tot_bpjs_tk_sen
892: 
893:     if grand_total_sen <= 0:
894:         raise HTTPException(400, "Total nominal penyetoran pajak/BPJS harus lebih besar dari nol.")
895: 
896:     # Susun Jurnal GL Zero-Sum
897:     jnl_lines = []
898:     if tot_pph21_sen > 0:
899:         akun_pph21 = require_setting(c, "akun_pph21", "Akun Hutang PPh 21")
900:         jnl_lines.append(JournalLine(akun_pph21, debit=from_sen(tot_pph21_sen), keterangan=f"Setoran PPh 21 {header['periode']}"))
901: 
902:     if tot_bpjs_kes_sen > 0:
903:         akun_bpjs_kes = require_setting(c, "akun_hutang_bpjs_kes", "Akun Hutang BPJS Kesehatan")
904:         jnl_lines.append(JournalLine(akun_bpjs_kes, debit=from_sen(tot_bpjs_kes_sen), keterangan=f"Setoran Iuran BPJS Kesehatan {header['periode']}"))
905: 
906:     if tot_bpjs_tk_sen > 0:
907:         jnl_lines.extend(_resolve_bpjs_tk_settlement_debits(c, lines, header["periode"], branch_id=doc_branch))
908: 
909:     # Sisi Kredit: Rekening Bank Penyetor
910:     jnl_lines.append(JournalLine(bank_coa, kredit=from_sen(grand_total_sen), keterangan=f"Penyetoran via {bank_acc['bank_nama']} - {bank_acc['no_rekening']}"))
911: 
912:     # Write Journal via Central Engine
913:     clean_ntpn = (ntpn_billing if ntpn_billing is not None else header.get("link_01") or "").strip() or None
914:     base_ket = (header.get("keterangan") or f"Penyetoran Pajak & BPJS Periode {header['periode']}").strip()
915:     if clean_ntpn and f"NTPN: {clean_ntpn}" not in base_ket:
916:         final_ket = f"{base_ket} | NTPN: {clean_ntpn}" if base_ket else f"NTPN: {clean_ntpn}"
917:     else:
918:         final_ket = base_ket
919:     memo = final_ket
920:     jnl_payload = JournalPayload(
921:         modul=SystemModule.TAX,
922:         tanggal=tanggal,
923:         no_dokumen=kode,
924:         keterangan=memo,
925:         source_type="tax_settlement",
926:         source_kode=kode,
927:         lines=jnl_lines,
928:         created_by=username
929:     )
930:     jnl_kode = write_journal(c, jnl_payload)
931: 
932:     # Update Tax Settlement Header (selaraskan tanggal dokumen dengan tanggal posting/bayar)
933:     c.execute(
934:         f"""
935:         UPDATE tax_settlement_header
936:         SET status = 'Posted',
937:             tanggal = :tanggal,
938:             bank_account_kode = :bank_kode,
939:             sumber_dana_kode = :sumber_kode,
940:             journal_ref_posting_kode = :jnl_kode,
941:             keterangan = :keterangan,
942:             link_01 = :ntpn_billing,
943:             updated_at = :now,
944:             updated_by = :username
945:         WHERE kode = :kode{branch_clause}
946:         """,
947:         {
948:             "tanggal": tanggal,
949:             "bank_kode": bank_account_kode,
950:             "sumber_kode": sumber_dana_kode or None,
951:             "jnl_kode": jnl_kode,
952:             "keterangan": final_ket,
953:             "ntpn_billing": clean_ntpn,
954:             "now": now,
955:             "username": username,
956:             **params,
957:         },
958:     )
959: 
960:     write_audit(
961:         c, table="tax_settlement_header", record_id=kode, action="UPDATE",
962:         old_value=header,
963:         new_value={
964:             "status": "Posted",
965:             "tanggal": tanggal,
966:             "bank_account_kode": bank_account_kode,
967:             "journal_ref_posting_kode": jnl_kode,
968:             "keterangan": final_ket,
969:             "ntpn_billing": clean_ntpn,
970:         },
971:         user=username
972:     )
973: 
974:     return {
975:         "ok": True,
976:         "kode": kode,
977:         "status": "Posted",
978:         "tanggal": tanggal,
979:         "journal_ref_posting_kode": jnl_kode,
980:         "bank_account_kode": bank_account_kode,
981:         "ntpn_billing": clean_ntpn or "",
982:         "grand_total": from_sen(grand_total_sen),
983:     }
984: 
985: 
986: def void_settlement(c, kode: str, reason: str, username: str, branch_id: int) -> dict:
987:     """Membatalkan (Void) dokumen settlement pajak dan mereversal jurnal bila sudah posted."""
988:     clean_reason = (reason or "").strip()
989:     if not clean_reason:
990:         raise HTTPException(400, "Alasan pembatalan (void) wajib diisi.")
991: 
992:     now = get_current_time_str()
993:     c.lock_transaction_key(f"tax-settlement-doc:{kode}")
994: 
995:     params: Dict[str, Any] = {"kode": kode}
996:     branch_clause = ""
997:     if branch_id and branch_id != 0:
998:         branch_clause = " AND branch_id = :branch_id"
999:         params["branch_id"] = branch_id
1000: 
1001:     h_row = c.execute(f"SELECT * FROM tax_settlement_header WHERE kode = :kode{branch_clause}", params).fetchone()
1002:     if not h_row:
1003:         raise HTTPException(404, f"Dokumen settlement pajak '{kode}' tidak ditemukan.")
1004:     header = dict(h_row)
1005:     header["ntpn_billing"] = header.get("link_01") or ""
1006:     if header["status"] == "Void":
1007:         raise HTTPException(400, f"Dokumen '{kode}' sudah dibatalkan sebelumnya.")
1008: 
1009:     # Guard: Period Lock & Jurnal Wajib untuk Posted
1010:     rev_jnl = None
1011:     if header.get("status") == "Posted":
1012:         tgl_check = str(header.get("tanggal") or "")[:10]
1013:         if not tgl_check and header.get("periode"):
1014:             tgl_check = f"{header['periode']}-01"
1015:         if tgl_check:
1016:             check_period_lock(c, tgl_check)
1017: 
1018:         jnl_ref = (header.get("journal_ref_posting_kode") or "").strip()
1019:         if not jnl_ref:
1020:             raise HTTPException(
1021:                 409,
1022:                 f"Integritas Ditolak: Dokumen '{kode}' berstatus 'Posted' namun tidak memiliki referensi jurnal GL.",
1023:             )
1024:         rev_jnl = void_journal(
1025:             c,
1026:             no_dokumen=jnl_ref,
1027:             reason=f"Void Tax Settlement {kode}: {clean_reason}",
1028:             void_by=username,
1029:         )
1030: 
1031:     c.execute(
1032:         f"UPDATE tax_settlement_header SET status = 'Void', updated_at = :now, updated_by = :username WHERE kode = :kode{branch_clause}",
1033:         {"now": now, "username": username, **params},
1034:     )
1035: 
1036:     write_audit(
1037:         c, table="tax_settlement_header", record_id=kode, action="UPDATE",
1038:         old_value=header,
1039:         new_value={"status": "Void", "reversal_journal": rev_jnl, "reason": clean_reason},
1040:         user=username
1041:     )
1042: 
1043:     return {"ok": True, "kode": kode, "status": "Void", "reversal_journal": rev_jnl}
```

### 3.6. `core/auth.py` (`L384-436`)
```python
384: def require_any_module_write(*module_keys: str, block_field_mandor: bool = False):
385:     """
386:     Fail-closed multi-module write gate: lolos jika role reserved ('owner'/'admin')
387:     ATAU minimal satu module_key aktif di module_registry dan user memegang izin
388:     tulis untuk metode HTTP terkait (POST->can_create, PUT/PATCH->can_edit,
389:     DELETE->can_delete) pada effective matrix user.
390:     """
391:     keys = tuple(k for k in module_keys if k)
392: 
393:     def _guard(request: Request, user: dict = Depends(get_current_user)):
394:         if request.method not in ["POST", "PUT", "DELETE", "PATCH"]:
395:             return True
396: 
397:         from core.db_adapter import db
398:         from core.permissions import is_reserved_role, get_effective_matrix, FLAG_FOR_METHOD
399: 
400:         role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
401:         if block_field_mandor and is_field_mandor_user(user):
402:             raise HTTPException(
403:                 status_code=403,
404:                 detail="Akses Ditolak: Akun lapangan tidak diizinkan melakukan mutasi kantor ini.",
405:             )
406:         if not keys:
407:             raise HTTPException(status_code=403, detail="Akses Ditolak: Konfigurasi modul kosong.")
408: 
409:         with db() as c:
410:             placeholders = ",".join("?" for _ in keys)
411:             active_rows = c.execute(
412:                 f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
413:                 keys,
414:             ).fetchall()
415:             active_keys = {r["module_key"] for r in active_rows}
416:             if not active_keys:
417:                 raise HTTPException(
418:                     status_code=403,
419:                     detail=f"Modul {list(keys)} sedang dikunci (Tidak Aktif). Hubungi Admin.",
420:                 )
421:             if is_reserved_role(role):
422:                 return True
423:             matrix = get_effective_matrix(c, user)
424:             if matrix == "*":
425:                 return True
426:             req_flag = FLAG_FOR_METHOD.get(request.method)
427:             if isinstance(matrix, dict) and req_flag:
428:                 for k in keys:
429:                     if k in active_keys and (matrix.get(k) or {}).get(req_flag):
430:                         return True
431:         raise HTTPException(
432:             status_code=403,
433:             detail=f"Akses Ditolak: Anda tidak memiliki izin tulis pada modul {list(keys)}.",
434:         )
435: 
436:     return _guard
```

### 3.7. `routes/__init__.py` (`L1-10`, `L97`, `L142-155`, `L297-319`)
```python
1: # routes/__init__.py
2: from fastapi import Depends, Request
3: from core.auth import (
4:     get_current_user,
5:     require_module,
6:     require_module_view,
7:     require_any_module_view,
8:     require_any_module_write,
9:     require_non_field_mandor,
10: )
```
```python
97:     (tax_router, None),                 # Guard tulis dipisah: master pajak -> 'admin', settlements -> 'admin'|'payroll' (non-mandor)
```
```python
142: def _attach_write_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
143:     excl = set(exclude_paths or ())
144:     incl = set(include_paths) if include_paths is not None else None
145:     write_methods = {"POST", "PUT", "PATCH", "DELETE"}
146:     for route in router_obj.routes:
147:         methods = getattr(route, "methods", set()) or set()
148:         if not (methods & write_methods):
149:             continue
150:         path = getattr(route, "path", "")
151:         if path in excl:
152:             continue
153:         if incl is not None and path not in incl:
154:             continue
155:         route.dependencies.append(guard_dep)
```
```python
297:     # 3. Pajak, Bank, Kas Kecil, & Periode
298:     _tax_settlement_paths = {
299:         "/api/tax/settlements/preview",
300:         "/api/tax/settlements",
301:         "/api/tax/settlements/{kode}",
302:         "/api/tax/settlements/{kode}/post",
303:         "/api/tax/settlements/{kode}/void",
304:     }
305:     _attach_get_guard(
306:         tax_router,
307:         Depends(require_any_module_view("admin", "reports", "payroll", block_field_mandor=True)),
308:         include_paths=_tax_settlement_paths,
309:     )
310:     _attach_write_guard(
311:         tax_router,
312:         Depends(require_any_module_write("admin", "payroll", block_field_mandor=True)),
313:         include_paths=_tax_settlement_paths,
314:     )
315:     _attach_write_guard(
316:         tax_router,
317:         Depends(require_module("admin")),
318:         exclude_paths=_tax_settlement_paths,
319:     )
```

### 3.8. Frontend (`RekapPajakPage.jsx`, `App.jsx`, `menuModules.js`)

`frontend-v2/src/App.jsx` (`L248`) & `frontend-v2/src/data/menuModules.js` (`L75`):
```jsx
248:           <Route path="rep/tax" element={<RequireModuleRoute moduleKey={['reports', 'admin', 'payroll']}><RekapPajakPage /></RequireModuleRoute>} />
```
```javascript
75:   "REP-07": ["reports", "admin", "payroll"], // Rekap Pajak
```

`frontend-v2/src/pages/RekapPajakPage.jsx` (`L16-120`, `L183-362`, `L406-445`, `L520-546`, `L652-672`, `L834-840`, `L900-915`, `L969-1000`, `L1102-1148`):
```jsx
16: import { getLocalDateStr } from '../utils/date';
17: 
18: export default function RekapPajakPage() {
19:   const [activeTab, setActiveTab] = useState('settlement'); // 'settlement' | 'rekap'
20:   const [loading, setLoading] = useState(false);
21:   const [year, setYear] = useState(new Date().getFullYear().toString());
22:   const [month, setMonth] = useState((new Date().getMonth() + 1).toString().padStart(2, '0'));
23:   const { toast } = useToast();
24:   const { user } = useAuth();
25: 
26:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
27:   const effPerms = user?.effective_permissions;
28:   const canWriteSettlement = useMemo(() => {
29:     if (isReserved || effPerms === '*') return true;
30:     if (!effPerms || typeof effPerms !== 'object') return false;
31:     return ['admin', 'payroll'].some(
32:       (mod) => Array.isArray(effPerms[mod]) && effPerms[mod].includes('create')
33:     );
34:   }, [isReserved, effPerms]);
35: 
36:   // ── REKAPITULASI STATE ───────────────────────────────────────────────────────
37:   const [rekapData, setRekapData] = useState(null);
38: 
39:   // ── SETTLEMENT STATE ─────────────────────────────────────────────────────────
40:   const [settlements, setSettlements] = useState([]);
41:   const [bankAccounts, setBankAccounts] = useState([]);
42:   const [periods, setPeriods] = useState([]);
43:   const currentPeriode = `${year}-${month}`;
44: 
45:   // Modal Buat Setoran
46:   const [createModal, setCreateModal] = useState({
47:     isOpen: false,
48:     loading: false,
49:     previewData: null,
50:     isDirectPost: false,
51:     bankAccountKode: '',
52:     tanggal: getLocalDateStr(),
53:     keterangan: '',
54:     ntpnBilling: '',
55:   });
56: 
57:   // Modal Eksekusi Setoran (Draft -> Posted)
58:   const [execModal, setExecModal] = useState({
59:     isOpen: false,
60:     loading: false,
61:     settlement: null,
62:     bankAccountKode: '',
63:     tanggal: getLocalDateStr(),
64:     ntpnBilling: '',
65:   });
66: 
67:   // Modal Detail Rincian
68:   const [detailModal, setDetailModal] = useState({
69:     isOpen: false,
70:     loading: false,
71:     data: null,
72:   });
73: 
74:   // Modal Konfirmasi Pembatalan (Void)
75:   const [voidModal, setVoidModal] = useState({
76:     isOpen: false,
77:     loading: false,
78:     kode: '',
79:     status: '',
80:     reason: '',
81:   });
82: 
83:   // Fetch Bank Accounts & Periods
84:   const loadBankAccounts = useCallback(async () => {
85:     try {
86:       const res = await getBankAccounts();
87:       const list = Array.isArray(res) ? res : res.data || [];
88:       setBankAccounts(list.filter((b) => b.is_active));
89:     } catch (err) {
90:       console.error('Gagal memuat master rekening bank:', err);
91:     }
92:   }, []);
93: 
94:   const loadPeriods = useCallback(async () => {
95:     try {
96:       const res = await GET('/periods/');
97:       const rawPeriods = res?.data || (Array.isArray(res) ? res : []);
98:       setPeriods(Array.isArray(rawPeriods) ? rawPeriods : []);
99:     } catch {
100:       setPeriods([]);
101:     }
102:   }, []);
103: 
104:   const isPeriodLocked = useCallback((dateOrPeriode) => {
105:     if (!dateOrPeriode) return false;
106:     const p = String(dateOrPeriode).slice(0, 7);
107:     const found = periods.find((item) => item.periode === p);
108:     return Boolean(found && (found.status === 'LOCKED' || found.status === 'PENDING_APPROVAL'));
109:   }, [periods]);
110: 
111:   const getPeriodStatus = useCallback((dateOrPeriode) => {
112:     if (!dateOrPeriode) return null;
113:     const p = String(dateOrPeriode).slice(0, 7);
114:     return periods.find((item) => item.periode === p)?.status || null;
115:   }, [periods]);
116: 
117:   const isCreateDateLocked = isPeriodLocked(createModal.tanggal);
118:   const isExecDateLocked = isPeriodLocked(execModal.tanggal);
119:   const selectedPeriodeStatus = getPeriodStatus(currentPeriode);
120:   const isSelectedPeriodeLocked = isPeriodLocked(currentPeriode);
```
```jsx
210:   const handleSubmitCreate = async () => {
211:     if (!canWriteSettlement) return;
212:     if (isPeriodLocked(createModal.tanggal)) {
213:       toast(`Periode tanggal ${createModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
214:       return;
215:     }
```
```jsx
260:   const handleSubmitExec = async () => {
261:     if (!canWriteSettlement) return;
262:     if (isPeriodLocked(execModal.tanggal)) {
263:       toast(`Periode tanggal ${execModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
264:       return;
265:     }
```
```jsx
299:   const handleOpenVoidModal = (s) => {
300:     if (!canWriteSettlement) return;
301:     if (s.status === 'Posted' && isPeriodLocked(s.tanggal)) {
302:       toast(`Dokumen ${s.kode} berada pada periode terkunci (${String(s.tanggal).slice(0, 7)}) dan tidak dapat di-void.`, 'error');
303:       return;
304:     }
305:     setVoidModal({
306:       isOpen: true,
307:       loading: false,
308:       kode: s.kode,
309:       status: s.status,
310:       reason: '',
311:     });
312:   };
313: 
314:   const handleConfirmVoid = async () => {
315:     const reason = (voidModal.reason || '').trim();
316:     if (!reason) {
317:       toast('Alasan pembatalan wajib diisi.', 'error');
318:       return;
319:     }
320:     setVoidModal((prev) => ({ ...prev, loading: true }));
321:     try {
322:       await voidSettlement(voidModal.kode, reason);
323:       toast(`Berkas ${voidModal.kode} berhasil dibatalkan.`, 'success');
324:       setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' });
325:       fetchSettlements();
326:     } catch (err) {
327:       toast(err.message || 'Gagal membatalkan berkas setoran', 'error');
328:     } finally {
329:       setVoidModal((prev) => ({ ...prev, loading: false }));
330:     }
331:   };
```
```jsx
338:           <h2 className="text-xl font-bold text-[var(--color-text)]">Modul Perpajakan & Setoran PPh 21 / BPJS (Payroll)</h2>
339:           <p className="text-xs text-[var(--color-muted)]">
340:             Penyetoran kewajiban PPh 21 & BPJS (Payroll) via bank serta laporan rekapitulasi PPN/PPh Buku Besar.
341:           </p>
342:         </div>
343:         <div className="flex gap-2 items-center flex-wrap">
344:           {!canWriteSettlement && (
345:             <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-[var(--color-bg-subtle)] text-[var(--color-muted)] border border-[var(--color-border)]">
346:               Mode Baca Saja
347:             </span>
348:           )}
349:           <Button
350:             variant={activeTab === 'settlement' ? 'primary' : 'secondary'}
351:             onClick={() => setActiveTab('settlement')}
352:           >
353:             💳 Setoran PPh 21 & BPJS (Payroll)
354:           </Button>
```
```jsx
406:           {activeTab === 'settlement' && (
407:             <div style={{ marginLeft: 'auto' }} className="flex items-center gap-2 flex-wrap">
408:               {selectedPeriodeStatus && (
409:                 <span
410:                   className={`px-2.5 py-1 rounded text-xs font-semibold ${
411:                     isSelectedPeriodeLocked
412:                       ? 'bg-red-100 text-red-800 dark:bg-red-950/40 dark:text-red-300'
413:                       : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300'
414:                   }`}
415:                 >
416:                   Periode {currentPeriode}: {selectedPeriodeStatus}
417:                 </span>
418:               )}
419:               {canWriteSettlement && (
420:                 <Button variant="primary" onClick={handleOpenCreateModal}>
421:                   + Buat Setoran PPh 21 & BPJS (Payroll)
422:                 </Button>
423:               )}
424:             </div>
425:           )}
```
```jsx
661:               <Card>
662:                 <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPh Final Dipotong Klien</h4>
663:                 <h2 style={{ margin: 0, color: 'var(--purple)' }}>{formatUang(rekapData.pph_final_konstruksi_klien)}</h2>
664:                 <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Akun: {rekapData.akun_beban_pph_final_konstruksi || '-'}</div>
665:               </Card>
666:               <Card>
667:                 <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPh Final Dipotong dari Subkon</h4>
668:                 <h2 style={{ margin: 0, color: 'var(--green)' }}>{formatUang(rekapData.pph_final_konstruksi_subkon)}</h2>
669:                 <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Akun: {rekapData.akun_hutang_pph_final_konstruksi || '-'}</div>
670:               </Card>
```
```jsx
1102:       {/* ── MODAL KONFIRMASI PEMBATALAN (VOID) ───────────────────────────────── */}
1103:       {voidModal.isOpen && (
1104:         <Modal
1105:           title={
1106:             voidModal.status === 'Posted'
1107:               ? `Void & Reversal Jurnal Setoran: ${voidModal.kode}`
1108:               : `Batalkan Berkas Draft: ${voidModal.kode}`
1109:           }
1110:           onClose={() => !voidModal.loading && setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' })}
1111:         >
1112:           <div className="space-y-4">
1113:             <p className="text-xs text-[var(--color-muted)]">
1114:               {voidModal.status === 'Posted'
1115:                 ? 'Tindakan ini akan membatalkan dokumen setoran pajak secara non-destructive dan membuat jurnal pembalik resmi di Buku Besar.'
1116:                 : 'Tindakan ini akan membatalkan berkas draft sehingga potongan gaji/upah terkait dapat dimasukkan kembali ke berkas setoran baru.'}
1117:             </p>
1118:             <div>
1119:               <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
1120:                 Alasan Pembatalan *
1121:               </label>
1122:               <textarea
1123:                 rows={3}
1124:                 className="input-field w-full"
1125:                 placeholder="Tuliskan alasan pembatalan (wajib diisi)..."
1126:                 value={voidModal.reason}
1127:                 onChange={(e) => setVoidModal((prev) => ({ ...prev, reason: e.target.value }))}
1128:               />
1129:             </div>
1130:             <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
1131:               <Button
1132:                 variant="secondary"
1133:                 disabled={voidModal.loading}
1134:                 onClick={() => setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' })}
1135:               >
1136:                 Batal
1137:               </Button>
1138:               <Button
1139:                 variant="danger"
1140:                 disabled={voidModal.loading || !voidModal.reason.trim()}
1141:                 onClick={handleConfirmVoid}
1142:               >
1143:                 {voidModal.loading ? 'Memproses...' : 'Konfirmasi Pembatalan'}
1144:               </Button>
1145:             </div>
1146:           </div>
1147:         </Modal>
1148:       )}
```

---

## 4. HASIL PENGUJIAN PYTEST (OUTPUT TERMINAL MENTAH)

### 4.1. Uji Unit & Integrasi Tiket T-09 (`py -m pytest tests/test_t09_tax_settlement.py -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 7 items

tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 14%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 28%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 42%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 57%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 71%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 85%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 1050 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 1054 warnings
tests/test_t09_tax_settlement.py: 12 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 7 passed, 2116 warnings in 8.33s =======================
```

### 4.2. Regresi Penuh Seluruh Test Suite (`py -m pytest tests/ -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 39 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  2%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  5%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  7%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 10%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 12%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 15%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 17%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 20%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 23%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 25%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 28%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 30%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 33%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 35%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 38%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 41%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 43%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 46%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 48%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 51%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 53%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 56%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 58%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 61%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 64%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 66%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 69%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 71%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 74%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 76%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 79%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 82%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 84%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 87%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 89%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 92%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 94%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 97%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 1575 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 1583 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================ 39 passed, 3259 warnings in 75.28s (0:01:15) =================
```

---

## 5. HASIL BUILD FRONTEND (OUTPUT TERMINAL MENTAH)

Perintah: `Push-Location frontend-v2; npx vite build; Pop-Location` (Exit code `0`):

```text
vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.32 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg        796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg      2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                  2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg      2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg      2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg  2,591.98 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg  2,626.07 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg  2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg      2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg      2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg      2,753.67 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg      2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg      2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg      2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg      2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                               2,842.29 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg      2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                               2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg      2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg      2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg      2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg      2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg  2,940.98 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg      2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                               2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg      3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg      3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg      3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg      3,013.95 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg  3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg  3,027.08 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg      3,039.40 kB
dist/assets/login-scene-12-BQygVYiK.jpg                               3,053.37 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg      3,066.83 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg  3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg      3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                               3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg      3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg      3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg      3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg      3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg      3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg      3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg      3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg  3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg      3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg      3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg      3,173.66 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                               3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg      3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg      3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg      3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg      3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg      3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg      3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg      3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg      3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg      3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg      3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg      3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg      3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg      3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg      3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg      3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg      3,299.43 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg      3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg      3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg      3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg      3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg      3,366.40 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg      3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg      3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg      3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg      3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg      3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg      3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg      3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg      3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg      3,442.26 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg      3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg      3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg      3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg      3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg      3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg      3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg      3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg      3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg      3,525.49 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg      3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg      3,544.19 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg      3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg      3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg      3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg      3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg      3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg      3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg      3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg      3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg      3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg      3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg      3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg      3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg      3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg      3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg      3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg      3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg      3,689.73 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg      3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg      3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg      3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg      3,728.59 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg      3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg      3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg      3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg      3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg      3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg      3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg      3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg      3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg      3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg      3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg      3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg      3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg      3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg      3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg      3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg      4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg      4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg      4,083.58 kB
dist/assets/index-DJFc5XBL.css                                          214.38 kB │ gzip:  28.87 kB
dist/assets/index-cVuCcDdq.js                                         2,856.42 kB │ gzip: 636.96 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 7.20s
[PLUGIN_TIMINGS] JavaScript callbacks ran for 2.2s of this 5.1s build (44%).
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (141 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
```

> **Catatan Kejujuran Verifikasi Browser Runtime:** Verifikasi bundel Frontend V2 telah lulus melalui `npx vite build` (`✓ 885 modules transformed`, `✓ built in 7.20s`). Pengujian interaksi UI langsung di peramban (seperti klik tombol Buat Setoran, dialog konfirmasi Void, dan badge `Periode ...: LOCKED` dengan sesi pengguna `payroll` vs `reports`) belum dieksekusi karena sesi audit ini tidak menjalankan browser interaktif terhadap server aktif.


---

## 6. APPEND PATCH AKHIR (VERIFIKASI AKHIR PASCA-PATCH MINI)

### 6.1. Salinan Verbatim `core/tax_settlement_service.py`

#### `_generate_settlement_kode` (`L48-85` — sudah parameterisasi `:pattern`, nol `?`)
```python
48: def _generate_settlement_kode(c, tanggal: str) -> str:
49:     """Bentuk kode dokumen penyetoran pajak:
50:     1. Rezim 2 (Node Teraktivasi / Disisipkan Kode Cabang): Delegasi penuh ke mesin numbering terpusat.
51:     2. Rezim 1 (Mode Default Bawaan Pabrik / Unit Test): Fallback dinamis berbasis default_prefix.
52:     """
53:     from core.numbering import _load_default_prefix_map
54:     default_prefix = _load_default_prefix_map().get("tax_settlement", "TS")
55:     eff_date = tanggal or get_current_date_str()
56:     rule = c.execute(
57:         "SELECT prefix FROM numbering_rules WHERE entity_name = 'tax_settlement' AND is_active = 1"
58:     ).fetchone()
59:     if rule:
60:         rule_prefix = (rule["prefix"] if isinstance(rule, dict) else rule[0]) or ""
61:         # Rezim 2: Prefix sudah disisipkan kode cabang oleh setup-node (bukan default pabrik)
62:         if rule_prefix and rule_prefix != default_prefix:
63:             from core.numbering import generate_kode
64:             return generate_kode(c, "tax_settlement", transaction_date=eff_date)
65: 
66:         base_prefix = rule_prefix or default_prefix
67:     else:
68:         base_prefix = default_prefix
69: 
70:     # Rezim 1: Mode Default bawaan pabrik (Pra-aktivasi cabang / environment test)
71:     dt_part = eff_date.replace("-", "")[2:6]
72:     pattern = f"{base_prefix}-{dt_part}-%"
73:     last = c.execute(
74:         "SELECT kode FROM tax_settlement_header WHERE kode LIKE :pattern ORDER BY kode DESC LIMIT 1",
75:         {"pattern": pattern},
76:     ).fetchone()
77:     last_kode = (last["kode"] if isinstance(last, dict) else last[0]) if last else None
78:     if last_kode:
79:         try:
80:             seq = int(str(last_kode).split("-")[-1]) + 1
81:         except Exception:
82:             seq = 1
83:     else:
84:         seq = 1
85:     return f"{base_prefix}-{dt_part}-{seq:03d}"
```

#### `list_settlements` (`L369-433` — `GROUP BY` lengkap seluruh kolom non-agregat `tsh.*` & `ba.*`)
```python
369: def list_settlements(c, periode: Optional[str] = None, branch_id: Optional[int] = None) -> list:
370:     """Mengambil daftar berkas tax_settlement_header beserta ringkasan nilai dan data bank."""
371:     query = """
372:         SELECT 
373:             tsh.kode,
374:             tsh.tanggal,
375:             tsh.periode,
376:             tsh.keterangan,
377:             tsh.status,
378:             tsh.journal_ref_posting_kode,
379:             tsh.bank_account_kode,
380:             tsh.sumber_dana_kode,
381:             tsh.link_01 AS ntpn_billing,
382:             tsh.branch_id,
383:             tsh.created_at,
384:             tsh.created_by,
385:             tsh.updated_at,
386:             tsh.updated_by,
387:             ba.bank_nama,
388:             ba.no_rekening,
389:             ba.nama_rekening,
390:             COALESCE(SUM(tsl.nominal_bruto_sen), 0) AS total_bruto_sen,
391:             COALESCE(SUM(tsl.pot_pph21_sen), 0) AS total_pph21_sen,
392:             COALESCE(SUM(tsl.pot_bpjs_kes_sen + tsl.beban_bpjs_kes_er_sen), 0) AS total_bpjs_kes_sen,
393:             COALESCE(SUM(tsl.pot_bpjs_tk_sen + tsl.beban_bpjs_tk_er_sen), 0) AS total_bpjs_tk_sen,
394:             COALESCE(SUM(tsl.pot_pph21_sen + tsl.pot_bpjs_kes_sen + tsl.beban_bpjs_kes_er_sen + 
395:                          tsl.pot_bpjs_tk_sen + tsl.beban_bpjs_tk_er_sen), 0) AS grand_total_sen
396:         FROM tax_settlement_header tsh
397:         LEFT JOIN bank_accounts ba ON ba.kode = tsh.bank_account_kode
398:         LEFT JOIN tax_settlement_lines tsl ON tsl.header_kode = tsh.kode
399:     """
400:     conditions = []
401:     params: Dict[str, Any] = {}
402:     if periode:
403:         _validate_periode_bounds(periode)
404:         conditions.append("tsh.periode = :periode")
405:         params["periode"] = periode.strip()
406:     if branch_id and branch_id != 0:
407:         conditions.append("tsh.branch_id = :branch_id")
408:         params["branch_id"] = branch_id
409: 
410:     if conditions:
411:         query += " WHERE " + " AND ".join(conditions)
412: 
413:     query += """
414:         GROUP BY
415:             tsh.kode, tsh.tanggal, tsh.periode, tsh.keterangan, tsh.status,
416:             tsh.journal_ref_posting_kode, tsh.bank_account_kode, tsh.sumber_dana_kode,
417:             tsh.link_01, tsh.branch_id, tsh.created_at, tsh.created_by,
418:             tsh.updated_at, tsh.updated_by, ba.bank_nama, ba.no_rekening, ba.nama_rekening
419:         ORDER BY tsh.tanggal DESC, tsh.kode DESC
420:     """
421: 
422:     raw = c.execute(query, params).fetchall()
423:     results = []
424:     for r in raw:
425:         d = dict(r)
426:         d["ntpn_billing"] = d.get("ntpn_billing") or d.get("link_01") or ""
427:         d["total_bruto"] = from_sen(d["total_bruto_sen"])
428:         d["total_pph21"] = from_sen(d["total_pph21_sen"])
429:         d["total_bpjs_kes"] = from_sen(d["total_bpjs_kes_sen"])
430:         d["total_bpjs_tk"] = from_sen(d["total_bpjs_tk_sen"])
431:         d["grand_total"] = from_sen(d["grand_total_sen"])
432:         results.append(d)
433:     return results
```

### 6.2. Salinan Verbatim `frontend-v2/src/pages/RekapPajakPage.jsx`

#### Baris Impor (`L1-16`)
```jsx
1: import { useState, useEffect, useMemo, useCallback } from 'react';
2: import { Card, Button, Modal, SearchableSelect } from '../components/ui';
3: import { GET } from '../api/client';
4: import { useToast } from '../context/ToastContext';
5: import { useAuth } from '../context/AuthContext';
6: import { getBankAccounts } from '../api/bank';
7: import {
8:   getSettlementPreview,
9:   getSettlements,
10:   getSettlementDetail,
11:   createSettlement,
12:   postSettlementPayment,
13:   voidSettlement,
14: } from '../api/tax';
15: import { formatUang } from '../utils/format';
16: import { getLocalDateStr } from '../utils/date';
```

#### `canWriteSettlement`, Guard Period Lock, `handleOpenVoidModal`, & Tombol Aksi Tabel
```jsx
26:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
27:   const effPerms = user?.effective_permissions;
28:   const canWriteSettlement = useMemo(() => {
29:     if (isReserved || effPerms === '*') return true;
30:     if (!effPerms || typeof effPerms !== 'object') return false;
31:     return ['admin', 'payroll'].some(
32:       (mod) => Array.isArray(effPerms[mod]) && effPerms[mod].includes('create')
33:     );
34:   }, [isReserved, effPerms]);
```
```jsx
104:   const isPeriodLocked = useCallback((dateOrPeriode) => {
105:     if (!dateOrPeriode) return false;
106:     const p = String(dateOrPeriode).slice(0, 7);
107:     const found = periods.find((item) => item.periode === p);
108:     return Boolean(found && (found.status === 'LOCKED' || found.status === 'PENDING_APPROVAL'));
109:   }, [periods]);
110: 
111:   const getPeriodStatus = useCallback((dateOrPeriode) => {
112:     if (!dateOrPeriode) return null;
113:     const p = String(dateOrPeriode).slice(0, 7);
114:     return periods.find((item) => item.periode === p)?.status || null;
115:   }, [periods]);
116: 
117:   const isCreateDateLocked = isPeriodLocked(createModal.tanggal);
118:   const isExecDateLocked = isPeriodLocked(execModal.tanggal);
119:   const selectedPeriodeStatus = getPeriodStatus(currentPeriode);
120:   const isSelectedPeriodeLocked = isPeriodLocked(currentPeriode);
```
```jsx
299:   const handleOpenVoidModal = (s) => {
300:     if (!canWriteSettlement) return;
301:     if (s.status === 'Posted' && isPeriodLocked(s.tanggal)) {
302:       toast(`Dokumen ${s.kode} berada pada periode terkunci (${String(s.tanggal).slice(0, 7)}) dan tidak dapat di-void.`, 'error');
303:       return;
304:     }
305:     setVoidModal({
306:       isOpen: true,
307:       loading: false,
308:       kode: s.kode,
309:       status: s.status,
310:       reason: '',
311:     });
312:   };
313: 
314:   const handleConfirmVoid = async () => {
315:     const reason = (voidModal.reason || '').trim();
316:     if (!reason) {
317:       toast('Alasan pembatalan wajib diisi.', 'error');
318:       return;
319:     }
320:     setVoidModal((prev) => ({ ...prev, loading: true }));
321:     try {
322:       await voidSettlement(voidModal.kode, reason);
323:       toast(`Berkas ${voidModal.kode} berhasil dibatalkan.`, 'success');
324:       setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' });
325:       fetchSettlements();
326:     } catch (err) {
327:       toast(err.message || 'Gagal membatalkan berkas setoran', 'error');
328:     } finally {
329:       setVoidModal((prev) => ({ ...prev, loading: false }));
330:     }
331:   };
```
```jsx
406:           {activeTab === 'settlement' && (
407:             <div style={{ marginLeft: 'auto' }} className="flex items-center gap-2 flex-wrap">
408:               {selectedPeriodeStatus && (
409:                 <span
410:                   className={`px-2.5 py-1 rounded text-xs font-semibold ${
411:                     isSelectedPeriodeLocked
412:                       ? 'bg-red-100 text-red-800 dark:bg-red-950/40 dark:text-red-300'
413:                       : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300'
414:                   }`}
415:                 >
416:                   Periode {currentPeriode}: {selectedPeriodeStatus}
417:                 </span>
418:               )}
419:               {canWriteSettlement && (
420:                 <Button variant="primary" onClick={handleOpenCreateModal}>
421:                   + Buat Setoran PPh 21 & BPJS (Payroll)
422:                 </Button>
423:               )}
424:             </div>
425:           )}
```
```jsx
520:                         <td className="p-2.5 text-right space-x-1.5">
521:                           <Button size="small" variant="secondary" onClick={() => handleViewDetail(s.kode)}>
522:                             Rincian
523:                           </Button>
524:                           {canWriteSettlement && s.status === 'Draft' && (
525:                             <>
526:                               <Button size="small" variant="primary" onClick={() => handleOpenExecModal(s)}>
527:                                 💳 Eksekusi Setor
528:                               </Button>
529:                               <Button size="small" variant="danger" onClick={() => handleOpenVoidModal(s)}>
530:                                 Batal
531:                               </Button>
532:                             </>
533:                           )}
534:                           {canWriteSettlement && s.status === 'Posted' && (
535:                             <Button
536:                               size="small"
537:                               variant="danger"
538:                               disabled={isPeriodLocked(s.tanggal)}
539:                               title={isPeriodLocked(s.tanggal) ? 'Periode dokumen sudah terkunci' : 'Batalkan (Void)'}
540:                               onClick={() => handleOpenVoidModal(s)}
541:                             >
542:                               Void
543:                             </Button>
544:                           )}
545:                         </td>
```

#### Guard Tanggal Terkunci & `isOpen` pada `createModal`, `execModal`, `detailModal`, dan `voidModal`
```jsx
210:   const handleSubmitCreate = async () => {
211:     if (!canWriteSettlement) return;
212:     if (isPeriodLocked(createModal.tanggal)) {
213:       toast(`Periode tanggal ${createModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
214:       return;
215:     }
216:     if (createModal.isDirectPost && !createModal.bankAccountKode) {
217:       toast('Pilih rekening bank penyetor untuk eksekusi langsung', 'error');
218:       return;
219:     }
```
```jsx
260:   const handleSubmitExec = async () => {
261:     if (!canWriteSettlement) return;
262:     if (isPeriodLocked(execModal.tanggal)) {
263:       toast(`Periode tanggal ${execModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
264:       return;
265:     }
266:     if (!execModal.bankAccountKode) {
267:       toast('Rekening bank penyetor wajib dipilih!', 'error');
268:       return;
269:     }
```
```jsx
755:       {/* ── MODAL BUAT BERKAS SETORAN ─────────────────────────────────────────── */}
756:       {createModal.isOpen && (
757:         <Modal
758:           isOpen={createModal.isOpen}
759:           title={`Buat Berkas Penyetoran Pajak & BPJS (${currentPeriode})`}
760:           onClose={() => setCreateModal((prev) => ({ ...prev, isOpen: false }))}
761:         >
```
```jsx
827:                   <div>
828:                     <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Tanggal Dokumen</label>
829:                     <input
830:                       type="date"
831:                       className="input-field w-full"
832:                       value={createModal.tanggal}
833:                       onChange={(e) => setCreateModal((prev) => ({ ...prev, tanggal: e.target.value }))}
834:                     />
835:                     {isCreateDateLocked && (
836:                       <p className="text-[11px] text-[var(--color-red)] mt-1">
837:                         Periode untuk tanggal {createModal.tanggal} berstatus terkunci ({getPeriodStatus(createModal.tanggal)}). Pilih tanggal pada periode terbuka.
838:                       </p>
839:                     )}
840:                   </div>
```
```jsx
896:                 <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
897:                   <Button variant="secondary" onClick={() => setCreateModal((prev) => ({ ...prev, isOpen: false }))}>
898:                     Batal
899:                   </Button>
900:                   <Button
901:                     variant="primary"
902:                     disabled={
903:                       createModal.loading ||
904:                       isCreateDateLocked ||
905:                       (createModal.previewData?.lines?.length || 0) === 0 ||
906:                       (createModal.isDirectPost && !createModal.bankAccountKode)
907:                     }
908:                     onClick={handleSubmitCreate}
909:                   >
910:                     {createModal.loading
911:                       ? 'Menyimpan...'
912:                       : createModal.isDirectPost
913:                       ? '💳 Setor via Bank Sekarang'
914:                       : 'Simpan Berkas Draft'}
915:                   </Button>
916:                 </div>
```
```jsx
923:       {/* ── MODAL EKSEKUSI SETORAN (DRAFT -> POSTED) ──────────────────────────── */}
924:       {execModal.isOpen && (
925:         <Modal
926:           isOpen={execModal.isOpen}
927:           title={`Eksekusi Penyetoran Bank: ${execModal.settlement?.kode}`}
928:           onClose={() => setExecModal((prev) => ({ ...prev, isOpen: false }))}
929:         >
```
```jsx
961:               <div>
962:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
963:                   Tanggal Bayar / NTPN
964:                 </label>
965:                 <input
966:                   type="date"
967:                   className="input-field w-full"
968:                   value={execModal.tanggal}
969:                   onChange={(e) => setExecModal((prev) => ({ ...prev, tanggal: e.target.value }))}
970:                 />
971:                 {isExecDateLocked && (
972:                   <p className="text-[11px] text-[var(--color-red)] mt-1">
973:                     Periode untuk tanggal bayar {execModal.tanggal} berstatus terkunci ({getPeriodStatus(execModal.tanggal)}).
974:                   </p>
975:                 )}
976:               </div>
```
```jsx
992:             <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
993:               <Button variant="secondary" onClick={() => setExecModal((prev) => ({ ...prev, isOpen: false }))}>
994:                 Tutup
995:               </Button>
996:               <Button
997:                 variant="primary"
998:                 disabled={execModal.loading || isExecDateLocked || !execModal.bankAccountKode}
999:                 onClick={handleSubmitExec}
1000:               >
1001:                 {execModal.loading ? 'Memproses...' : '💳 Konfirmasi Pelunasan Bank'}
1002:               </Button>
1003:             </div>
1004:           </div>
1005:         </Modal>
1006:       )}
1007: 
1008:       {/* ── MODAL RINCIAN BERKAS SETORAN ──────────────────────────────────────── */}
1009:       {detailModal.isOpen && (
1010:         <Modal
1011:           isOpen={detailModal.isOpen}
1012:           title={`Rincian Penyetoran Pajak: ${detailModal.data?.kode || ''}`}
1013:           onClose={() => setDetailModal({ isOpen: false, loading: false, data: null })}
1014:         >
```
```jsx
1105:       {/* ── MODAL KONFIRMASI PEMBATALAN (VOID) ───────────────────────────────── */}
1106:       {voidModal.isOpen && (
1107:         <Modal
1108:           isOpen={voidModal.isOpen}
1109:           title={
1110:             voidModal.status === 'Posted'
1111:               ? `Void & Reversal Jurnal Setoran: ${voidModal.kode}`
1112:               : `Batalkan Berkas Draft: ${voidModal.kode}`
1113:           }
1114:           onClose={() => !voidModal.loading && setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' })}
1115:         >
1116:           <div className="space-y-4">
1117:             <p className="text-xs text-[var(--color-muted)]">
1118:               {voidModal.status === 'Posted'
1119:                 ? 'Tindakan ini akan membatalkan dokumen setoran pajak secara non-destructive dan membuat jurnal pembalik resmi di Buku Besar.'
1120:                 : 'Tindakan ini akan membatalkan berkas draft sehingga potongan gaji/upah terkait dapat dimasukkan kembali ke berkas setoran baru.'}
1121:             </p>
1122:             <div>
1123:               <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
1124:                 Alasan Pembatalan *
1125:               </label>
1126:               <textarea
1127:                 rows={3}
1128:                 className="input-field w-full"
1129:                 placeholder="Tuliskan alasan pembatalan (wajib diisi)..."
1130:                 value={voidModal.reason}
1131:                 onChange={(e) => setVoidModal((prev) => ({ ...prev, reason: e.target.value }))}
1132:               />
1133:             </div>
1134:             <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
1135:               <Button
1136:                 variant="secondary"
1137:                 disabled={voidModal.loading}
1138:                 onClick={() => setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' })}
1139:               >
1140:                 Batal
1141:               </Button>
1142:               <Button
1143:                 variant="danger"
1144:                 disabled={voidModal.loading || !voidModal.reason.trim()}
1145:                 onClick={handleConfirmVoid}
1146:               >
1147:                 {voidModal.loading ? 'Memproses...' : 'Konfirmasi Pembatalan'}
1148:               </Button>
1149:             </div>
1150:           </div>
1151:         </Modal>
1152:       )}
```

### 6.3. Output Mentah Verifikasi Ulang

#### `py -m pytest tests/ -v`
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 39 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  2%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  5%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  7%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 10%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 12%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 15%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 17%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 20%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 23%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 25%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 28%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 30%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 33%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 35%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 38%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 41%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 43%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 46%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 48%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 51%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 53%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 56%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 58%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 61%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 64%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 66%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 69%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 71%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 74%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 76%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 79%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 82%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 84%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 87%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 89%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 92%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 94%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 97%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 1575 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 1583 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 39 passed, 3259 warnings in 56.14s ======================
```

#### `Push-Location frontend-v2; npx vite build; Pop-Location`
```text
vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.32 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg        796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg      2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                  2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg      2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg      2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg  2,591.98 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg  2,626.07 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg  2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg      2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg      2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg      2,753.67 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg      2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg      2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg      2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg      2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                               2,842.29 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg      2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                               2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg      2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg      2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg      2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg      2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg  2,940.98 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg      2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                               2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg      3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg      3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg      3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg      3,013.95 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg  3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg  3,027.08 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg      3,039.40 kB
dist/assets/login-scene-12-BQygVYiK.jpg                               3,053.37 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg      3,066.83 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg  3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg      3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                               3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg      3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg      3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg      3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg      3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg      3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg      3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg      3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg  3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg      3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg      3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg      3,173.66 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                               3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg      3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg      3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg      3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg      3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg      3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg      3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg      3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg      3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg      3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg      3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg      3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg      3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg      3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg      3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg      3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg      3,299.43 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg      3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg      3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg      3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg      3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg      3,366.40 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg      3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg      3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg      3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg      3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg      3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg      3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg      3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg      3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg      3,442.26 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg      3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg      3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg      3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg      3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg      3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg      3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg      3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg      3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg      3,525.49 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg      3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg      3,544.19 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg      3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg      3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg      3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg      3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg      3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg      3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg      3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg      3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg      3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg      3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg      3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg      3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg      3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg      3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg      3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg      3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg      3,689.73 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg      3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg      3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg      3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg      3,728.59 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg      3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg      3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg      3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg      3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg      3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg      3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg      3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg      3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg      3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg      3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg      3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg      3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg      3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg      3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg      3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg      4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg      4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg      4,083.58 kB
dist/assets/index-DJFc5XBL.css                                          214.38 kB │ gzip:  28.87 kB
dist/assets/index--r7Q08hu.js                                         2,856.49 kB │ gzip: 636.98 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 2.94s
```

#### `Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`
```text
Algorithm : SHA256
Hash      : 659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
