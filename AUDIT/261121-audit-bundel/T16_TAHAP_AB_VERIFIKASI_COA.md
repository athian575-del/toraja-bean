# TIKET T-16 — TAHAP A & B: VERIFIKASI ULANG & PRA-DESAIN STRICT READ-ONLY
**Fokus:** Master COA (Pemisahan Hard Delete vs Non-Aktif, Audit Penuh Referensi COA, Pencarian/Filter, & Hapus Hardcode Taksonomi)  
**Tanggal:** 2026-11-20  
**Status Sesi:** SELESAI (Strict Read-Only — Menunggu Review & Penguncian Desain K-19)

---

## 0. STATUS SISTEM & VERIFIKASI SHA256 PRODUCTION DB

### A. Status Proses Peladen (Server Process Check)
- **Perintah Pemeriksaan:** `Get-Process -Name *python*, *uvicorn*, *coffee*` & `Get-CimInstance Win32_Process`
- **Hasil Deteksi:**
  - `run_coffee.pyw`: **100% MATI** (Tidak berjalan)
  - `uvicorn`: **100% MATI** (Tidak berjalan)
  - Port 8000: **TERTUTUP**
  - Satu-satunya proses python yang aktif adalah extension background service IDE (PID 23180), bukan peladen aplikasi backend.

### B. Integritas SHA256 Database Fisik Production (`dbx\coffee - REMBRANDT.db`)
- **Baseline SHA256:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **SHA256 SEBELUM Sesi:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **SHA256 SESUDAH Sesi:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **Status Paritas:** **IDENTIK 100% (ZERO MUTATION)**  
Koneksi seluruh simulasi menggunakan URI parameter `file:dbx/coffee - REMBRANDT.db?mode=ro` dengan penegakan `PRAGMA query_only = ON;`.

---

## 1. AUDIT ULANG 100% REFERENSI COA DI `migrations/runner.py`

Pemindaian menyeluruh dilakukan terhadap seluruh 123 blok `CREATE TABLE` fisik pada `migrations/runner.py` (total 3.370 baris DDL).

### A. Daftar A — Semua Tabel dengan `REFERENCES coa` (FK Eksplisit)
Total ditemukan **27 kolom** pada **21 tabel** dengan Foreign Key eksplisit ke `coa`:

| No | Nama Tabel | Nama Kolom | Target Referensi | Aksi `ON DELETE` | Baris DDL di `migrations/runner.py` | Cuplikan Verbatim DDL Fisik |
|:---|:---|:---|:---|:---|:---:|:---|
| 1 | `payment_methods` | `default_coa_kode` | `coa(kode)` | `SET NULL` | 356 | `default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL` |
| 2 | `coa` | `parent_id` | `coa(id)` | `NO ACTION / RESTRICT` | 429 | `parent_id INTEGER DEFAULT NULL REFERENCES coa(id)` |
| 3 | `vendors` | `default_coa_kode` | `coa(kode)` | `SET NULL` | 499 | `default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL` |
| 4 | `customers` | `default_coa_kode` | `coa(kode)` | `SET NULL` | 530 | `default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL` |
| 5 | `journal_lines` | `coa_kode` | `coa(kode)` | `RESTRICT` | 588 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 6 | `saldo_awal` | `coa_kode` | `coa(kode)` | `RESTRICT` | 629 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 7 | `bank_accounts` | `coa_kode` | `coa(kode)` | `RESTRICT` | 678 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 8 | `bank_statements` | `coa_lawan` | `coa(kode)` | `SET NULL` | 699 | `coa_lawan TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL` |
| 9 | `bank_statement_lines` | `coa_kode` | `coa(kode)` | `RESTRICT` | 740 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 10 | `bank_reconciliation_lines` | `coa_kode` | `coa(kode)` | `RESTRICT` | 852 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 11 | `upah_biaya_lapangan` | `coa_kode` | `coa(kode)` | `RESTRICT` | 1087 | `coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 12 | `petty_cash_lines` | `coa_kode` | `coa(kode)` | `RESTRICT` | 1294 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 13 | `tax_jenis` | `default_coa_kode` | `coa(kode)` | `SET NULL` | 1313 | `default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL` |
| 14 | `tax_rates` | `coa_kode` | `coa(kode)` | `RESTRICT` | 1329 | `coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 15 | `purchase_invoice_lines` | `coa_kode` | `coa(kode)` | `RESTRICT` | 1428 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 16 | `sales_invoice_lines` | `coa_kode` | `coa(kode)` | `RESTRICT` | 1495 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 17 | `purchase_order_lines` | `coa_kode` | `coa(kode)` | `SET NULL` | 1566 | `coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL` |
| 18 | `sales_order_lines` | `coa_kode` | `coa(kode)` | `SET NULL` | 1608 | `coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL` |
| 19 | `asset_categories` | `coa_kode` | `coa(kode)` | `RESTRICT` | 1617 | `coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 20 | `asset_categories` | `coa_akumulasi` | `coa(kode)` | `RESTRICT` | 1618 | `coa_akumulasi TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 21 | `asset_categories` | `coa_beban` | `coa(kode)` | `RESTRICT` | 1619 | `coa_beban TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 22 | `sumber_dana` | `coa_kode` | `coa(kode)` | `RESTRICT` | 1737 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 23 | `ahs_coa_mapping_lines` | `coa_kode` | `coa(kode)` | `RESTRICT` | 2117 | `coa_kode TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 24 | `inv_categories` | `coa_persediaan_kode` | `coa(kode)` | `RESTRICT` | 2135 | `coa_persediaan_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 25 | `inv_categories` | `coa_hpp_kode` | `coa(kode)` | `RESTRICT` | 2136 | `coa_hpp_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 26 | `inv_categories` | `coa_penjualan_barang_kode` | `coa(kode)` | `RESTRICT` | 2139 | `coa_penjualan_barang_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |
| 27 | `vendor_contracts` | `coa_kode` | `coa(kode)` | `RESTRICT` | 2835 | `coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT` |

*(Catatan DDL: Baris 428 adalah `category_id INTEGER NOT NULL REFERENCES coa_categories(id)`, yang merupakan FK ke tabel kategori, bukan FK rekursif ke `coa`, sehingga dikecualikan).*

---

### B. Daftar B — Kolom Penyimpan Kode COA / Relasi Finansial Tanpa FK Eksplisit ke `coa`

#### 1. Kolom Menyimpan Kode COA Langsung (Plain String COA Kode)
| No | Nama Tabel | Nama Kolom | Tipe Data | Baris DDL | Deskripsi & Isi Kolom |
|:---|:---|:---|:---:|:---:|:---|
| 1 | `settings` | `value` | `TEXT` | 159 | Menyimpan kode COA default sistem (`akun_*`, `inv_coa_*`, dll.) |
| 2 | `payment_methods` | `akun_debet_default` | `TEXT` | 353 | Kode COA akun debet default metode pembayaran |
| 3 | `payment_methods` | `akun_kredit_default` | `TEXT` | 354 | Kode COA akun kredit default metode pembayaran |
| 4 | `employees` | `coa_beban_gaji_kode` | `TEXT` | 926 | Kode COA override beban gaji spesifik karyawan |
| 5 | `employees` | `coa_hutang_gaji_kode` | `TEXT` | 927 | Kode COA override utang gaji spesifik karyawan |
| 6 | `employees` | `coa_kasbon_kode` | `TEXT` | 928 | Kode COA override kasbon spesifik karyawan |
| 7 | `workers` | `coa_beban_gaji_kode` | `TEXT` | 975 | Kode COA override beban upah tukang |
| 8 | `workers` | `coa_hutang_gaji_kode` | `TEXT` | 976 | Kode COA override utang upah tukang |
| 9 | `workers` | `coa_kasbon_kode` | `TEXT` | 977 | Kode COA override kasbon tukang |

#### 2. Kolom Menyimpan Kode Rekening Bank (`bank_accounts.kode`) yang Terikat ke COA
Kolom-kolom ini berelasi langsung dengan `bank_accounts(kode)`, di mana `bank_accounts.coa_kode` merupakan FK ke `coa(kode)`:
| No | Nama Tabel | Nama Kolom | Tipe Data | Baris DDL | Relasi Foreign Key Fisik |
|:---|:---|:---|:---:|:---:|:---|
| 10 | `kasbon` | `bank_account_kode` | `TEXT` | 1234 | `REFERENCES bank_accounts(kode) ON DELETE RESTRICT` |
| 11 | `petty_cash` | `bank_account_kode` | `TEXT` | 1276 | `REFERENCES bank_accounts(kode) ON DELETE RESTRICT` |
| 12 | `payment_out_header` | `bank_account_kode` | `TEXT` | 1696 | `REFERENCES bank_accounts(kode)` |
| 13 | `sumber_dana` | `bank_account_kode` | `TEXT` | 1738 | `REFERENCES bank_accounts(kode) ON DELETE RESTRICT` |
| 14 | `payment_in_header` | `bank_account_kode` | `TEXT` | 1785 | `REFERENCES bank_accounts(kode)` |
| 15 | `tax_settlement_header` | `bank_account_kode` | `TEXT` | 2681 | `REFERENCES bank_accounts(kode) ON DELETE RESTRICT` |
| 16 | `kwitansi` | `bank_account_kode` | `TEXT` | 2756 | `REFERENCES bank_accounts(kode) ON DELETE RESTRICT` |
| 17 | `vendor_contract_billings` | `bank_account_kode` | `TEXT` | 2909 | `REFERENCES bank_accounts(kode) ON DELETE RESTRICT` |

*(Catatan DDL: Tabel `tax_ledger_entries` tidak menyimpan `coa_kode` langsung, melainkan `tax_jenis_kode REFERENCES tax_jenis(kode)`, dan `fixed_assets` menyimpan `category_id REFERENCES asset_categories(id)`).*

---

### C. Tabel Perbandingan Jujur (3 Kolom Guard)
Pemeriksaan faktual membandingkan logika guardrail di `routes/coa_api.py` (`delete_coa` & `/precheck`) dengan kebutuhan proteksi PSAK:

| No | Nama Tabel & Kolom | Saat Ini Dicek di `coa_api.py`? | Wajib Memblokir Non-Aktif (`is_active = 0`)? | Wajib Memblokir Hapus Permanen (`DELETE FROM coa`)? | Analisis & Bukti Faktual Kode |
|:---:|:---|:---:|:---:|:---:|:---|
| 1 | `coa.parent_id` | **YA** (Hanya `delete_coa` L414; `/precheck` L233 hanya cek child aktif) | **YA** (Jika masih punya child aktif) | **YA MUTLAK** (Jika masih ada child baik aktif maupun inaktif) | `delete_coa` menolak jika ada child apapun. `/precheck` hanya cek child aktif. |
| 2 | `settings.value` | **YA** (L438) | **YA** (Selama terdaftar di setting aktif) | **YA MUTLAK** | `delete_coa` cek `settings WHERE value = ?`. `/precheck` TIDAK CEK. |
| 3 | `bank_accounts.coa_kode` | **YA** (L421) | **YA** (Rekening bank master aktif) | **YA MUTLAK** | `delete_coa` cek `bank_accounts`. `/precheck` TIDAK CEK. |
| 4 | `vendors.default_coa_kode` | **YA** (L425) | **TIDAK** (Bisa dinonaktifkan jika dialihkan) | **YA MUTLAK** | DDL memakai `ON DELETE SET NULL`, namun PSAK mewajibkan master bersih sebelum akun dihapus fisik. `/precheck` TIDAK CEK. |
| 5 | `customers.default_coa_kode` | **YA** (L429) | **TIDAK** (Bisa dinonaktifkan jika dialihkan) | **YA MUTLAK** | DDL memakai `ON DELETE SET NULL`. `/precheck` TIDAK CEK. |
| 6 | `payment_methods.akun_debet/kredit` | **YA** (L433) | **YA** | **YA MUTLAK** | `delete_coa` cek `akun_debet_default` dan `akun_kredit_default`. `/precheck` TIDAK CEK. |
| 7 | `payment_methods.default_coa_kode` | **TIDAK PERNAH DICEK** ⚠️ | **YA** | **YA MUTLAK** | **CELAH BACKEND:** Kolom `default_coa_kode` di `payment_methods` luput dari pengecekan di `delete_coa`. |
| 8 | `inv_categories.coa_*` | **YA** (L444, hanya `is_active = 1`) | **YA** (Kategori inventori aktif) | **YA MUTLAK** (Semua baris, termasuk kategori inaktif) | `delete_coa` hanya mengecek `is_active = 1`. Jika kategori non-aktif, Hard Delete diizinkan dan akan crash FK SQLite. |
| 9 | `sumber_dana.coa_kode` | **YA** (L453, hanya `is_active = 1`) | **YA** (Sumber dana aktif) | **YA MUTLAK** (Semua baris sumber dana) | `delete_coa` hanya mengecek `is_active = 1`. |
| 10 | `asset_categories.coa_*` | **YA** (L461) | **YA** | **YA MUTLAK** | Dicek pada 3 kolom: `coa_kode`, `coa_akumulasi`, `coa_beban`. |
| 11 | `tax_rates.coa_kode` | **YA** (L466, hanya `is_active = 1`) | **YA** (Tarif pajak aktif) | **YA MUTLAK** (Semua baris tarif pajak) | `delete_coa` hanya cek `is_active = 1`. |
| 12 | `tax_jenis.default_coa_kode` | **YA** (L471, hanya `is_active = 1`) | **YA** (Jenis pajak aktif) | **YA MUTLAK** (Semua baris jenis pajak) | `delete_coa` hanya cek `is_active = 1`. |
| 13 | `journal_lines.coa_kode` | **PARSIAL & ANOMALI** ⚠️ | **TIDAK** (Akun berpembukuan boleh dinonaktifkan agar tidak dipakai lagi) | **YA MUTLAK** (1 baris saja = DILARANG HARD DELETE) | Di `delete_coa`, `_get_tx_count` dihitung tapi **TIDAK MEMBLOKIR** non-aktif (langsung `UPDATE is_active=0`). Namun di `/precheck`, `tx_count > 0` memblokir `can_deactivate`! |
| 14 | `saldo_awal.coa_kode` | **TIDAK PERNAH DICEK** ⚠️ | **TIDAK** | **YA MUTLAK** | **CELAH BACKEND:** `saldo_awal` memiliki `ON DELETE RESTRICT`, jika di-hard delete tanpa cek, SQLite melempar IntegrityError 500. |
| 15 | `bank_statement_lines.coa_kode` | **YA** (L519, hanya `STAGING` & `is_void = 0`) | **YA** (Bila ada baris staging aktif) | **YA MUTLAK** (Semua baris mutasi bank) | `delete_coa` hanya mengecek status `STAGING`. Baris `POSTED` tidak dicek (karena dianggap masuk jurnal). |
| 16 | `bank_reconciliation_lines.coa_kode`| **YA** (L503, hanya `is_reconciled = 0`) | **YA** (Rekonsiliasi gantung) | **YA MUTLAK** (Semua baris rekonsiliasi) | Baris rekonsiliasi yang sudah selesai tidak dicek di `delete_coa`. |
| 17 | `bank_statements.coa_lawan` | **TIDAK PERNAH DICEK** ⚠️ | **TIDAK** | **YA MUTLAK** | **CELAH BACKEND:** Rekening koran `coa_lawan` luput dari pengecekan. |
| 18 | `petty_cash_lines.coa_kode` | **YA** (L476, hanya `is_void = 0`) | **YA** (Kas kecil non-void) | **YA MUTLAK** (Termasuk baris void untuk audit trail) | `delete_coa` hanya cek `is_void = 0`. |
| 19 | `purchase_invoice_lines.coa_kode` | **YA** (L485, hanya `OUTSTANDING`) | **YA** (Faktur belum lunas) | **YA MUTLAK** (Semua baris faktur pembelian) | Faktur berstatus `PAID` / `VOID` tidak dicek di `delete_coa`. |
| 20 | `sales_invoice_lines.coa_kode` | **YA** (L494, hanya `OUTSTANDING`) | **YA** (Faktur belum lunas) | **YA MUTLAK** (Semua baris faktur penjualan) | Faktur berstatus `PAID` / `VOID` tidak dicek di `delete_coa`. |
| 21 | `purchase_order_lines.coa_kode` | **TIDAK PERNAH DICEK** ⚠️ | **YA** (Jika PO berstatus `APPROVED` / pending) | **YA MUTLAK** | **CELAH BACKEND:** PO baris luput dari pengecekan. |
| 22 | `sales_order_lines.coa_kode` | **TIDAK PERNAH DICEK** ⚠️ | **YA** (Jika SO berstatus `APPROVED` / pending) | **YA MUTLAK** | **CELAH BACKEND:** SO baris luput dari pengecekan. |
| 23 | `upah_biaya_lapangan.coa_kode` | **YA** (L508, hanya `status != 'VOID'`) | **YA** (Upah aktif) | **YA MUTLAK** (Termasuk yang VOID demi jejak audit) | Baris upah berstatus VOID tidak dicek di `delete_coa`. |
| 24 | `ahs_coa_mapping_lines.coa_kode` | **TIDAK PERNAH DICEK** ⚠️ | **YA** (Jika AHS mapping aktif) | **YA MUTLAK** | **CELAH BACKEND:** Mapping AHS (`ON DELETE RESTRICT`) luput dari pengecekan. |
| 25 | `vendor_contracts.coa_kode` | **TIDAK PERNAH DICEK** ⚠️ | **YA** (Kontrak aktif) | **YA MUTLAK** | **CELAH BACKEND:** Kontrak vendor (`ON DELETE RESTRICT`) luput dari pengecekan. |
| 26 | `employees.coa_*` (3 kolom) | **TIDAK PERNAH DICEK** ⚠️ | **YA** (Beban/utang/kasbon karyawan aktif) | **YA MUTLAK** | **CELAH BACKEND:** Override COA di master karyawan luput dari pengecekan. |
| 27 | `workers.coa_*` (3 kolom) | **TIDAK PERNAH DICEK** ⚠️ | **YA** (Beban/utang/kasbon tukang aktif) | **YA MUTLAK** | **CELAH BACKEND:** Override COA di master pekerja luput dari pengecekan. |

---

## 2. KUTIPAN KODE REAL UTUH BACKEND MASTER COA & RBAC

### A. Kode Real Utuh `routes/coa_api.py` (Baris 1 sampai 249)
```python
1: from core.time_helper import get_current_time_str, get_current_date_str
2: # =======================================================================
3: # [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
4: # This file is physically locked. Editing will cause Permission Denied.
5: # =======================================================================
6: # routes/coa_api.py — Chart of Accounts API (RC29-v4 / DBV-67)
7: import logging
8: from fastapi import APIRouter, HTTPException, Depends
9: from pydantic import BaseModel
10: from typing import Optional
11: from core.models import StrictBaseModel
12: from datetime import datetime
13: 
14: from core.db_adapter import db, rows
15: from core import coa_parser
16: from core.audit_service import write_audit
17: from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch
18: from core.auth import get_current_user
19: 
20: _log = logging.getLogger(__name__)
21: 
22: 
23: router = APIRouter()
24: 
25: # ── Pydantic Models ────────────────────────────────────────────────────────────
26: 
27: class COACreate(StrictBaseModel):
28:     """
29:     Payload pembuatan akun COA.
30:     Kode dikirim dalam 3 bagian terpisah (category, parent, child) — hanya angka.
31:     Sistem akan menggabungkan ketiganya menjadi kode raw (tanpa separator).
32:     """
33:     category:    str           # Contoh: "1"
34:     parent:      str           # Contoh: "1200"
35:     child:       str           # Contoh: "001"
36:     nama:        str
37:     category_id: int           # FK ke coa_categories.id
38:     parent_id:   Optional[int] = None  # FK ke coa.id — NULL jika root
39:     is_contra:   int = 0
40:     keterangan:  Optional[str] = None
41:     anchor_1:    Optional[str] = None  # Peran struktural taksonomi (ROLE_*)
42: 
43: class COAUpdate(StrictBaseModel):
44:     nama:        str
45:     is_contra:   int = 0
46:     keterangan:  Optional[str] = None
47:     anchor_1:    Optional[str] = None
48: 
49: class COAFormatPayload(BaseModel):
50:     category_length: Optional[object] = None
51:     parent_length:   Optional[object] = None
52:     child_length:    Optional[object] = None
53: 
54: # ── Internal Helpers ───────────────────────────────────────────────────────────
55: 
56: def _get_tx_count(c, coa_kode: str) -> int:
57:     c.execute("SELECT COUNT(*) as count FROM journal_lines WHERE coa_kode = ?", (coa_kode,))
58:     result = c.fetchone()
59:     return result["count"] if result else 0
60: 
61: def _get_children_active_count(c, parent_id: int) -> int:
62:     c.execute("SELECT COUNT(*) as count FROM coa WHERE parent_id = ? AND is_active = 1", (parent_id,))
63:     result = c.fetchone()
64:     return result["count"] if result else 0
65: 
66: def _validate_format_length(value, field: str) -> int:
67:     if value is None:
68:         raise HTTPException(status_code=400, detail=f"{field} wajib diisi.")
69:     if isinstance(value, bool) or not isinstance(value, int):
70:         raise HTTPException(status_code=400, detail=f"{field} harus integer.")
71:     if value < 1 or value > 5:
72:         raise HTTPException(status_code=400, detail=f"{field} harus antara 1 dan 5.")
73:     return value
74: 
75: def _set_and_lock_coa_format(category_length: int, parent_length: int, child_length: int) -> dict:
76:     now = get_current_time_str()
77:     with db() as c:
78:         # ==============================================================================
79:         # [CONSOLIDATED TO core.settings.assert_head_branch]
80:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
81:         # current_branch = get_current_branch_id(c)
82:         # if current_branch != get_head_branch_id(c):
83:         #     raise HTTPException(403, "Otorisasi ditolak. Format COA hanya dapat diatur di Kantor Pusat.")
84:         # ==============================================================================
85:         current_branch = assert_head_branch(c, "Format COA")
86: 
87:         c.execute("SELECT id, is_locked FROM coa_format WHERE id = 1")
88:         current = c.fetchone()
89:         if current and current["is_locked"] == 1:
90:             raise HTTPException(
91:                 status_code=400,
92:                 detail="Format COA sudah terkunci dan tidak bisa diubah."
93:             )
94: 
95:         if current:
96:             c.execute(
97:                 "UPDATE coa_format SET category_length = ?, parent_length = ?, child_length = ?, "
98:                 "is_locked = 1, locked_at = ?, locked_by = ? "
99:                 "WHERE id = 1",
100:                 (category_length, parent_length, child_length, now, "user_setup")
101:             )
102:         else:
103:             c.execute(
104:                 "INSERT INTO coa_format (id, category_length, parent_length, child_length, is_locked, locked_at, locked_by) "
105:                 "VALUES (1, ?, ?, ?, 1, ?, ?)",
106:                 (category_length, parent_length, child_length, now, "user_setup")
107:             )
108: 
109:     return {
110:         "configured": True,
111:         "category_length": category_length,
112:         "parent_length": parent_length,
113:         "child_length": child_length,
114:         "is_locked": 1,
115:     }
116: 
117: # Mapping query param arah ('DR'/'CR') → nilai normal_balance ('D'/'K')
118: # DR = Debet (aset, beban) | CR = Kredit (liabilitas, ekuitas, pendapatan)
119: _ARAH_MAP = {"DR": "D", "CR": "K"}
120: 
121: # ── Endpoints ──────────────────────────────────────────────────────────────────
122: 
123: @router.get("/api/coa/format")
124: def get_coa_format():
125:     """Ambil konfigurasi format kode COA. Return null jika belum dikonfigurasi."""
126:     fmt = coa_parser.get_format()
127:     if fmt is None:
128:         return {"configured": False, "is_locked": False}
129:     return {**fmt, "configured": True}
130: 
131: 
132: @router.post("/api/coa/format")
133: def set_and_lock_coa_format(payload: COAFormatPayload):
134:     category_length = _validate_format_length(payload.category_length, "category_length")
135:     parent_length   = _validate_format_length(payload.parent_length, "parent_length")
136:     child_length    = _validate_format_length(payload.child_length, "child_length")
137:     return _set_and_lock_coa_format(category_length, parent_length, child_length)
138: 
139: 
140: @router.get("/api/settings/coa-format")
141: def get_coa_format_legacy():
142:     """Legacy alias for backward compatibility."""
143:     return get_coa_format()
144: 
145: 
146: @router.post("/api/settings/coa-format")
147: def set_and_lock_coa_format_legacy(payload: COAFormatPayload):
148:     """Legacy alias for backward compatibility."""
149:     return set_and_lock_coa_format(payload)
150: 
151: 
152: @router.get("/api/coa-categories")
153: def get_coa_categories(include_inactive: bool = False):
154:     with db() as c:
155:         sql = "SELECT * FROM coa_categories"
156:         if not include_inactive:
157:             sql += " WHERE is_active = 1"
158:         sql += " ORDER BY urutan"
159:         c.execute(sql)
160:         return rows(c.fetchall())
161: 
162: 
163: @router.get("/api/coa")
164: def get_coa_list(arah: Optional[str] = None, include_inactive: bool = False):
165:     with db() as c:
166:         sql = (
167:             "SELECT c.*, cat.nama as category_nama, cat.normal_balance, cat.report_type, "
168:             "EXISTS(SELECT 1 FROM journal_lines jl WHERE jl.coa_kode = c.kode) as has_journal "
169:             "FROM coa c "
170:             "JOIN coa_categories cat ON c.category_id = cat.id "
171:             "WHERE 1=1"
172:         )
173:         if not include_inactive:
174:             sql += " AND c.is_active = 1"
175:         
176:         params = []
177:         if arah and arah.upper() in _ARAH_MAP:
178:             sql += " AND cat.normal_balance = ?"
179:             params.append(_ARAH_MAP[arah.upper()])
180:         sql += " ORDER BY c.kode"
181:         c.execute(sql, params)
182:         results = rows(c.fetchall())
183:         for r in results:
184:             r["kode_display"] = coa_parser.display(r["kode"])
185:         return results
186: 
187: 
188: @router.get("/api/coa/{kode}/info")
189: def get_coa_info(kode: str):
190:     with db() as c:
191:         c.execute("""
192:             SELECT c.*, cat.nama as category_nama, cat.normal_balance, cat.report_type
193:             FROM coa c
194:             JOIN coa_categories cat ON c.category_id = cat.id
195:             WHERE c.kode = ?
196:         """, (kode,))
197:         akun = c.fetchone()
198:         if not akun:
199:             raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
200: 
201:         c.execute("SELECT * FROM coa WHERE parent_id = ? AND is_active = 1", (akun["id"],))
202:         children = rows(c.fetchall())
203: 
204:         tx_count = _get_tx_count(c, akun["kode"])
205: 
206:         child_tx = [ch for ch in children if _get_tx_count(c, ch["kode"]) > 0]
207: 
208:         # Deteksi apakah akun terdaftar sebagai akun default di settings
209:         c.execute("SELECT key FROM settings WHERE value = ?", (akun["kode"],))
210:         used_in_settings = [r["key"] for r in c.fetchall()]
211: 
212:         coa_data = dict(akun)
213:         coa_data["kode_display"] = coa_parser.display(akun["kode"])
214: 
215:         return {
216:             "coa":              coa_data,
217:             "tx_total":         tx_count,
218:             "has_journal":      1 if tx_count > 0 else 0,
219:             "child_active":     len(children),
220:             "child_tx":         child_tx,
221:             "used_in_settings": used_in_settings,
222:         }
223: 
224: 
225: @router.get("/api/coa/{kode}/precheck")
226: def precheck_coa(kode: str):
227:     with db() as c:
228:         c.execute("SELECT id, kode FROM coa WHERE kode = ?", (kode,))
229:         akun = c.fetchone()
230:         if not akun:
231:             raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
232: 
233:         child_active = _get_children_active_count(c, akun["id"])
234:         tx_count     = _get_tx_count(c, akun["kode"])
235: 
236:         can_deactivate = child_active == 0 and tx_count == 0
237:         reason = ""
238:         if child_active > 0:
239:             reason = "Akun masih memiliki child aktif."
240:         elif tx_count > 0:
241:             reason = "Akun masih memiliki referensi di journal_lines."
242: 
243:         return {
244:             "can_deactivate": can_deactivate,
245:             "reason": reason,
246:             "impact": {"child_active": child_active, "tx_count": tx_count},
247:         }
248: 
249: 
250: @router.post("/api/coa")
```

---

### B. Registrasi & Guard RBAC Router `coa` pada `routes/__init__.py` dan `main.py`

#### 1. Registrasi Router di `routes/__init__.py`
Baris 13 & Baris 73:
```python
13: from .coa_api         import router as coa_router
...
73:     (coa_router, "coa"),
```

#### 2. Pengetatan RBAC Baca (GET Guard) di `routes/__init__.py`
Baris 382–386:
```python
382:     _attach_get_guard(
383:         coa_router,
384:         Depends(require_module_view("coa")),
385:         include_paths={"/api/coa/{kode}/info", "/api/coa/{kode}/precheck"},
386:     )
```
- Endpoint `/api/coa` (daftar COA) dan `/api/coa-categories` dibiarkan terbuka bagi seluruh user terautentikasi (GET) demi keperluan dropdown lintas modul transaksi.
- Endpoint sensitif `/api/coa/{kode}/info` dan `/api/coa/{kode}/precheck` dikunci secara ketat dengan `require_module_view("coa")`, mewajibkan izin `can_view` pada modul `coa`.

#### 3. Penegakan Metode Tulis (POST/PUT/DELETE) di `main.py` & `core/auth.py`
Pada `main.py` baris 220–238:
```python
222: for item in GL_ROUTERS:
223:     if isinstance(item, tuple):
224:         router, module_key = item
...
232:         deps = [Depends(get_current_user)]
233:         if module_key:
234:             deps.append(Depends(require_module(module_key)))
235:         app.include_router(router, dependencies=deps)
```
Pada `core/auth.py` baris 242–267 (`require_module("coa")`):
```python
242:     def _guard(request: Request, user: dict = Depends(get_current_user)):
243:         if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
...
247:                 row = c.execute("SELECT is_active FROM module_registry WHERE module_key = ?", (module_key,)).fetchone()
...
254:                 role = user.get("role", "viewer")
255:                 if role not in ["admin", "owner"]:
256:                     from core.permissions import get_effective_matrix, FLAG_FOR_METHOD
257:                     matrix = get_effective_matrix(c, user)
...
263:                         req_flag = FLAG_FOR_METHOD.get(request.method)
264:                         if req_flag and not module_perms.get(req_flag):
...
266:                             raise HTTPException(status_code=403, detail=f"Akses Ditolak: Tidak memiliki izin {action_name} di modul '{module_key}'.")
```
- Metode `POST` pada `/api/coa` memerlukan izin `can_create` pada modul `coa`.
- Metode `PUT` pada `/api/coa/{kode}` dan `/api/coa/{kode}/reactivate` memerlukan `can_edit`.
- Metode `DELETE` pada `/api/coa/{kode}` memerlukan `can_delete`.

---

### C. Pemindaian Pemanggil Lintas-Sistem (Grep Caller Audit)
Pemindaian dilakukan pada seluruh folder `frontend-v2/src/`, `core/`, `routes/`, `payroll/`, dan `banking/`:
- **`deleteCoa`:**
  1. `frontend-v2/src/api/coa.js:44` — deklarasi export API client
  2. `frontend-v2/src/pages/COAPage.jsx:4` — import statement
  3. `frontend-v2/src/pages/COAPage.jsx:586` — pemanggilan di fungsi `handleConfirmVoid`
- **`getCoaPrecheck`:**
  1. `frontend-v2/src/api/coa.js:30` — deklarasi export API client
  2. `frontend-v2/src/pages/COAPage.jsx:4` — import statement
  3. `frontend-v2/src/pages/COAPage.jsx:567` — pemanggilan di fungsi `handleVoid`
- **`getCoaInfo`:**
  1. `frontend-v2/src/api/coa.js:29` — deklarasi export API client
  2. `frontend-v2/src/pages/COAPage.jsx:4` — import statement
  3. `frontend-v2/src/pages/COAPage.jsx:469` — pemanggilan di `useEffect` modal edit
- **`reactivateCoa`:**
  1. `frontend-v2/src/api/coa.js:50` — deklarasi export API client
  2. `frontend-v2/src/pages/COAPage.jsx:4` — import statement
  3. `frontend-v2/src/pages/COAPage.jsx:607` — pemanggilan di fungsi `handleConfirmReactivate`

**Kesimpulan Zero Regression:**  
Fungsi `deleteCoa`, `getCoaPrecheck`, `getCoaInfo`, dan `reactivateCoa` **EKSKLUSIF HANYA DIPAKAI OLEH `COAPage.jsx`**. Tidak ada satu pun modul atau halaman lain yang memanggil endpoint precheck atau void/delete ini. Penambahan endpoint baru `hardDeleteCoa` dan restrukturisasi `precheck` terisolasi 100% dan bebas risiko regresi lintas-modul.

---

## 3. KUTIPAN KODE REAL UTUH SISA `frontend-v2/src/pages/COAPage.jsx`

### A. Baris 1 sampai 114
```javascript
1: import { useState, useEffect } from 'react';
2: import { Button, Modal, Card } from '../components/ui';
3: import { useToast } from '../context/ToastContext';
4: import { getCoaList, getCoaCategories, getCoaFormat, getCoaInfo, getCoaPrecheck, createCoa, updateCoa, deleteCoa, reactivateCoa } from '../api/coa';
5: import { exportMasterDataPdf } from '../api/reports';
6: 
7: function buildRows(categories, coaList, expandedCats, hideInactive) {
8:   const result = [];
9:   const sortedCategories = [...categories].sort((a, b) => (a.urutan || 0) - (b.urutan || 0));
10:   for (const cat of sortedCategories) {
11:     const isExpanded = expandedCats.has(cat.id);
12:     const catAccounts = coaList.filter(a => a.category_id === cat.id);
13:     const visibleAccounts = hideInactive ? catAccounts.filter(a => a.is_active === 1) : catAccounts;
14: 
15:     result.push({ 
16:       _type: 'cat', 
17:       id: cat.id, 
18:       kode: cat.kode, 
19:       nama: cat.nama, 
20:       normal_balance: cat.normal_balance,
21:       total_count: catAccounts.length,
22:       active_count: catAccounts.filter(a => a.is_active === 1).length,
23:       isExpanded
24:     });
25: 
26:     if (isExpanded) {
27:       if (visibleAccounts.length === 0) {
28:         result.push({ _type: 'empty_cat', id: `empty-${cat.id}`, catId: cat.id });
29:       } else {
30:         const parents = visibleAccounts.filter(a => !a.parent_id).sort((a, b) => a.kode.localeCompare(b.kode));
31:         for (const parent of parents) {
32:           result.push({ _type: 'parent', ...parent });
33:           const children = visibleAccounts.filter(a => a.parent_id === parent.id).sort((a, b) => a.kode.localeCompare(b.kode));
34:           for (const child of children) {
35:             result.push({ _type: 'child', ...child });
36:           }
37:         }
38:       }
39:     }
40:   }
41:   return result;
42: }
43: 
44: const SETTING_LABELS = {
45:   akun_piutang: 'Piutang Usaha (AR)',
46:   akun_hutang: 'Hutang Usaha (AP)',
47:   akun_kasbon_employee: 'Piutang Kasbon / Karyawan',
48:   akun_kas: 'Kas Tunai Utama',
49:   akun_kas_kecil: 'Uang Muka Operasional (Kas Kecil)',
50:   akun_um_vendor: 'Uang Muka Vendor / Pembelian',
51:   akun_uang_muka_customer: 'Uang Muka Customer (DP Customer)',
52:   akun_pph2529: 'PPh 25 Dibayar Dimuka',
53:   akun_ppn_masukan: 'PPN Masukan (Tax In)',
54:   akun_ppn_keluaran: 'PPN Keluaran (Tax Out)',
55:   akun_pph_dibayar_dimuka: 'PPh Dipotong Pelanggan',
56:   akun_pph21: 'Utang PPh 21 Payroll',
57:   akun_pph_final_umkm: 'Hutang PPh Final UMKM (PP 55/2022)',
58:   akun_beban_pph_final_konstruksi: 'Beban PPh Final Konstruksi (Dipotong Klien)',
59:   akun_hutang_pph_final_konstruksi: 'Hutang PPh 4(2) Konstruksi (Subkon)',
60:   akun_gaji: 'Beban Gaji/Upah Dasar',
61:   akun_hutang_gaji_employee: 'Hutang Gaji Karyawan',
62:   akun_potongan_lain: 'Potongan Lain Karyawan',
63:   akun_potongan_lain_tk: 'Potongan Lain Tenaga Kerja Lapangan',
64:   akun_beban_pph21: 'Beban PPh 21 Perusahaan',
65:   akun_hutang_bpjs_kes: 'Hutang BPJS Kesehatan',
66:   akun_hutang_bpjs_tk_jht: 'Hutang BPJS TK (JHT)',
67:   akun_hutang_bpjs_tk_jp: 'Hutang BPJS TK (JP)',
68:   akun_laba_rugi_tahun_berjalan: 'Laba Rugi Tahun Berjalan',
69:   akun_laba_ditahan: 'Akun Laba Ditahan (Retained Earnings)',
70:   akun_pph23: 'Hutang PPh 23',
71:   akun_pph23_piutang: 'Piutang PPh 23 (Legacy)',
72:   akun_pph_badan: 'Hutang PPh Badan',
73:   akun_beban_pph_final_umkm: 'Beban PPh Final UMKM (Dipotong Pelanggan)',
74:   akun_hutang_bpjs_tk: 'Hutang BPJS Ketenagakerjaan (Lapangan)',
75:   akun_hutang_bpjs_tk_jkk: 'Hutang BPJS TK (JKK)',
76:   akun_hutang_bpjs_tk_jkm: 'Hutang BPJS TK (JKM)',
77:   akun_beban_bpjs_kes: 'Beban BPJS Kesehatan',
78:   akun_beban_bpjs_tk: 'Beban BPJS Ketenagakerjaan (Lapangan)',
79:   akun_beban_bpjs_tk_jht: 'Beban BPJS TK (JHT)',
80:   akun_beban_bpjs_tk_jp: 'Beban BPJS TK (JP)',
81:   akun_beban_bpjs_tk_jkk: 'Beban BPJS TK (JKK)',
82:   akun_beban_bpjs_tk_jkm: 'Beban BPJS TK (JKM)',
83:   akun_beban_selisih_persediaan: 'Beban Selisih / Kerugian Persediaan (Stock Opname)',
84:   akun_selisih_pembulatan_persediaan: 'Selisih Persediaan (Cadangan Legacy)',
85:   akun_modal_pemilik: 'Modal Pemilik',
86:   akun_prive_pemilik: 'Prive Pemilik (Pengambilan Pribadi)',
87:   akun_tk_langsung: 'Beban Upah Harian Lapangan (HPP)',
88:   akun_tk_borongan: 'Beban Upah Borongan Proyek (HPP)',
89:   akun_hutang_upah_tk: 'Hutang Upah Tenaga Kerja',
90:   akun_kasbon_tk: 'Piutang Kasbon Tukang Lapangan',
91:   akun_piutang_karyawan: 'Piutang Karyawan',
92:   akun_beban_mhd: 'Biaya Yang Masih Harus Dibayar',
93:   akun_rugi_pelepasan_aset: 'Beban / Rugi Pelepasan Aset Tetap',
94:   akun_pendapatan_lain: 'Pendapatan Lain-Lain (Uang Muka Hangus)',
95:   akun_pendapatan_utama: 'Pendapatan Usaha / Penjualan Utama',
96:   akun_pendapatan_proyek: 'Pendapatan Jasa Proyek (Default Global)',
97:   akun_pendapatan: 'Pendapatan Usaha (Legacy)',
98:   inv_coa_persediaan: 'Persediaan Barang Default (Fallback Gudang)',
99:   inv_coa_hpp: 'HPP Barang Default (Fallback Gudang)',
100:   akun_piutang_retensi: 'Piutang Retensi Proyek',
101:   akun_dp_pelanggan: 'DP Pelanggan (Mirror Legacy)',
102:   akun_dana_kerja_mandor: 'Dana Kerja Mandor Proyek (Legacy)',
103:   akun_hpp: 'HPP Barang (Legacy)',
104: };
105: 
106: const HIDDEN_LEGACY_SETTING_KEYS = new Set([
107:   'akun_selisih_pembulatan_persediaan',
108:   'akun_pph23_piutang',
109:   'akun_dana_kerja_mandor',
110:   'akun_hpp',
111:   'akun_pajak_resto',
112:   'akun_service_charge',
113: ]);
114: 
```

---

### B. Baris 377 sampai 697
```javascript
377:     </div>
378:   );
379: }
380: 
381: export default function COAPage() {
382:   const { toast } = useToast();
383:   const [hideInactive, setHideInactive] = useState(false);
384:   const [expandedCats, setExpandedCats] = useState(new Set());
385:   const [coaList, setCoaList] = useState([]);
386:   const [categories, setCategories] = useState([]);
387:   const [format, setFormat] = useState(null);
388:   const [loading, setLoading] = useState(true);
389:   const [error, setError] = useState(null);
390: 
391:   const handleToggleCategory = (catId) => {
392:     setExpandedCats(prev => {
393:       const next = new Set(prev);
394:       if (next.has(catId)) {
395:         next.delete(catId);
396:       } else {
397:         next.add(catId);
398:       }
399:       return next;
400:     });
401:   };
402: 
403:   const allCategoryIds = categories.map(c => c.id);
404:   const isAllExpanded = categories.length > 0 && allCategoryIds.every(id => expandedCats.has(id));
405: 
406:   const handleToggleAllCategories = () => {
407:     if (isAllExpanded) {
408:       setExpandedCats(new Set());
409:     } else {
410:       setExpandedCats(new Set(allCategoryIds));
411:     }
412:   };
413: 
414:   const [showAdd, setShowAdd] = useState(false);
415:   const [addForm, setAddForm] = useState({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
416:   const [addLoading, setAddLoading] = useState(false);
417:   const [addError, setAddError] = useState(null);
418: 
419:   const [showEdit, setShowEdit] = useState(false);
420:   const [editTarget, setEditTarget] = useState(null);
421:   const [editLoading, setEditLoading] = useState(false);
422:   const [editError, setEditError] = useState(null);
423: 
424:   const [voidTarget, setVoidTarget] = useState(null);
425:   const [voidImpact, setVoidImpact] = useState(null);
426:   const [voidCheckingKode, setVoidCheckingKode] = useState(null);
427:   const [showVoidModal, setShowVoidModal] = useState(false);
428:   const [voidSubmitting, setVoidSubmitting] = useState(false);
429: 
430:   const [reactivateTarget, setReactivateTarget] = useState(null);
431:   const [showReactivateModal, setShowReactivateModal] = useState(false);
432:   const [reactivateSubmitting, setReactivateSubmitting] = useState(false);
433: 
434:   const loadData = () => {
435:     setLoading(true);
436:     setError(null);
437:     Promise.all([getCoaList({ include_inactive: true }), getCoaCategories(), getCoaFormat()])
438:       .then(([coaRes, catRes, fmtRes]) => {
439:         setCoaList(coaRes || []);
440:         setCategories(catRes || []);
441:         if (catRes && catRes.length > 0) {
442:           setExpandedCats(prev => prev.size === 0 ? new Set(catRes.map(c => c.id)) : prev);
443:         }
444:         if (!fmtRes || !fmtRes.category_length) {
445:           setFormat({ category_length: 0, parent_length: 0, child_length: 0 });
446:         } else {
447:           setFormat(fmtRes);
448:         }
449:       })
450:       .catch(err => {
451:         setError('Gagal memuat data: ' + err.message);
452:       })
453:       .finally(() => setLoading(false));
454:   };
455: 
456:   useEffect(() => {
457:     const timer = window.setTimeout(loadData, 0);
458:     return () => window.clearTimeout(timer);
459:   }, []);
460: 
461:   const editTargetKode = editTarget?.kode;
462: 
463:   useEffect(() => {
464:     if (showEdit && editTargetKode) {
465:        const kode = editTargetKode;
466:        const timer = window.setTimeout(() => {
467:          setEditError(null);
468:          setEditLoading(true);
469:          getCoaInfo(kode)
470:            .then(res => {
471:              setEditTarget(prev => ({ 
472:                ...prev, 
473:                is_contra: res.coa.is_contra === 1, 
474:                _kode: res.coa.kode_display || res.coa.kode, 
475:                nama: res.coa.nama, 
476:                keterangan: res.coa.keterangan || '',
477:                anchor_1: res.coa.anchor_1 || '',
478:                category_id: res.coa.category_id,
479:                tx_total: res.tx_total ?? 0,
480:                used_in_settings: res.used_in_settings || [],
481:              }));
482:            })
483:            .catch(err => setEditError('Gagal memuat detail akun: ' + err.message))
484:            .finally(() => setEditLoading(false));
485:        }, 0);
486:        return () => window.clearTimeout(timer);
487:     }
488:   }, [showEdit, editTargetKode]);
489: 
490:   const handleAddSubmit = async () => {
491:     setAddError(null);
492:     if (!addForm.category_id) return setAddError("Kategori wajib dipilih");
493:     if (!addForm.kodePart) return setAddError("Kode Baru wajib diisi");
494:     if (!addForm.nama) return setAddError("Nama Akun wajib diisi");
495:     
496:     const catLen = format.category_length;
497:     const parentLen = format.parent_length;
498:     const selectedCat = categories.find(c => c.id === parseInt(addForm.category_id));
499:     const selectedParent = addForm.parent_id ? coaList.find(a => a.id === parseInt(addForm.parent_id)) : null;
500: 
501:     let category, parent, child, parent_id;
502:     if (selectedParent) {
503:       category = selectedParent.kode.slice(0, catLen);
504:       parent   = selectedParent.kode.slice(catLen, catLen + parentLen);
505:       child    = addForm.kodePart.padStart(format.child_length, '0');
506:       parent_id = selectedParent.id;
507:     } else {
508:       category  = selectedCat.kode;
509:       parent    = addForm.kodePart.padStart(format.parent_length, '0');
510:       child     = '';
511:       parent_id = null;
512:     }
513: 
514:     const payload = { 
515:       category, 
516:       parent, 
517:       child, 
518:       nama: addForm.nama, 
519:       category_id: parseInt(addForm.category_id), 
520:       parent_id, 
521:       is_contra: addForm.is_contra ? 1 : 0,
522:       keterangan: addForm.keterangan || '',
523:       anchor_1: addForm.anchor_1 || null
524:     };
525:     
526:     try {
527:       setAddLoading(true);
528:       await createCoa(payload);
529:       setShowAdd(false);
530:       setAddForm({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
531:       toast('Akun berhasil ditambahkan', 'success');
532:       if (selectedCat) {
533:         setExpandedCats(prev => new Set(prev).add(selectedCat.id));
534:       }
535:       loadData();
536:     } catch (err) {
537:       setAddError(err.message || 'Gagal menambahkan akun');
538:     } finally {
539:       setAddLoading(false);
540:     }
541:   };
542: 
543:   const handleEditSubmit = async () => {
544:     setEditError(null);
545:     if (!editTarget.nama) return setEditError("Nama Akun wajib diisi");
546:     try {
547:       setEditLoading(true);
548:       await updateCoa(editTarget.kode, { 
549:         nama: editTarget.nama, 
550:         is_contra: editTarget.is_contra ? 1 : 0, 
551:         keterangan: editTarget.keterangan || '',
552:         anchor_1: editTarget.anchor_1 || null
553:       });
554:       setShowEdit(false);
555:       toast('Akun berhasil diperbarui', 'success');
556:       loadData();
557:     } catch(err) {
558:       setEditError(err.response?.data?.detail || err.detail || err.message || 'Gagal memperbarui akun');
559:     } finally {
560:       setEditLoading(false);
561:     }
562:   };
563: 
564:   const handleVoid = async (row) => {
565:     setVoidCheckingKode(row.kode);
566:     try {
567:       const check = await getCoaPrecheck(row.kode);
568:       if (check.impact?.child_active > 0) {
569:         toast(`Tidak dapat dinonaktifkan: Akun masih memiliki ${check.impact.child_active} sub-akun (child) aktif. Nonaktifkan sub-akun terlebih dahulu.`, 'error');
570:         return;
571:       }
572:       setVoidTarget(row);
573:       setVoidImpact(check.impact || { child_active: 0, tx_count: 0 });
574:       setShowVoidModal(true);
575:     } catch (e) {
576:       toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal memeriksa status akun.', 'error');
577:     } finally {
578:       setVoidCheckingKode(null);
579:     }
580:   };
581: 
582:   const handleConfirmVoid = async () => {
583:     if (!voidTarget) return;
584:     try {
585:       setVoidSubmitting(true);
586:       await deleteCoa(voidTarget.kode);
587:       toast(`Akun ${voidTarget.kode_display ?? voidTarget.kode} berhasil dinonaktifkan.`, 'success');
588:       setShowVoidModal(false);
589:       setVoidTarget(null);
590:       loadData();
591:     } catch (e) {
592:       toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal menonaktifkan akun.', 'error');
593:     } finally {
594:       setVoidSubmitting(false);
595:     }
596:   };
597: 
598:   const handleReactivate = (row) => {
599:     setReactivateTarget(row);
600:     setShowReactivateModal(true);
601:   };
602: 
603:   const handleConfirmReactivate = async () => {
604:     if (!reactivateTarget) return;
605:     try {
606:       setReactivateSubmitting(true);
607:       await reactivateCoa(reactivateTarget.kode);
608:       toast(`Akun ${reactivateTarget.kode_display ?? reactivateTarget.kode} berhasil diaktifkan kembali.`, 'success');
609:       setShowReactivateModal(false);
610:       setReactivateTarget(null);
611:       loadData();
612:     } catch (e) {
613:       toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal mengaktifkan akun.', 'error');
614:     } finally {
615:       setReactivateSubmitting(false);
616:     }
617:   };
618: 
619:   const isParentSelected = !!addForm.parent_id;
620:   const selectedCat = categories.find(c => c.id === parseInt(addForm.category_id));
621:   const selectedParent = isParentSelected ? coaList.find(a => a.id === parseInt(addForm.parent_id)) : null;
622:   const isFormatReady = format && format.category_length > 0;
623:   const maxLength = isParentSelected ? format?.child_length : format?.parent_length;
624: 
625:   let previewKode = '';
626:   if (isFormatReady && selectedCat) {
627:     if (isParentSelected && selectedParent) {
628:       previewKode = `${selectedParent.kode}${addForm.kodePart.padStart(format.child_length, '0')}`;
629:     } else {
630:       previewKode = `${selectedCat.kode}${addForm.kodePart.padStart(format.parent_length, '0')}`;
631:     }
632:   }
633: 
634:   const validParents = addForm.category_id 
635:     ? coaList.filter(a => a.category_id === parseInt(addForm.category_id) && !a.parent_id).sort((a,b) => a.kode.localeCompare(b.kode))
636:     : [];
637: 
638:   const displayRows = buildRows(categories, coaList, expandedCats, hideInactive);
639: 
640:   return (
641:     <div className="p-6 max-w-6xl mx-auto space-y-6">
642:       <div className="flex justify-between items-center">
643:         <div>
644:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Master COA</h1>
645:           <div className="flex items-center gap-3 mt-2">
646:             <label className="flex items-center gap-2 text-sm text-[var(--color-muted)] cursor-pointer select-none">
647:               <input
648:                 type="checkbox"
649:                 className="rounded border-[var(--color-border)] text-[var(--color-blue)] focus:ring-[var(--color-blue-light)]"
650:                 checked={hideInactive}
651:                 onChange={e => setHideInactive(e.target.checked)}
652:               />
653:               Sembunyikan akun tidak aktif
654:             </label>
655:             <span className="text-[var(--color-border)]">|</span>
656:             <button
657:               type="button"
658:               onClick={handleToggleAllCategories}
659:               className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-md border border-[var(--color-border)] bg-white hover:bg-[var(--color-bg)] text-[var(--color-navy)] shadow-xs transition-colors cursor-pointer"
660:               title={isAllExpanded ? "Tutup seluruh kategori" : "Buka seluruh kategori"}
661:             >
662:               <span className="text-[10px]">{isAllExpanded ? '▲' : '▼'}</span>
663:               <span>{isAllExpanded ? 'Tutup Semua Kategori' : 'Buka Semua Kategori'}</span>
664:             </button>
665:           </div>
666:         </div>
667:         <div className="flex gap-2">
668:           <Button variant="secondary" onClick={async () => {
669:             try {
670:               await exportMasterDataPdf('coa');
671:             } catch (err) {
672:               toast(err?.message || 'Gagal mengekspor PDF', 'error');
673:             }
674:           }}>📄 Ekspor PDF</Button>
675:           <Button variant="primary" onClick={() => {
676:               setAddError(null);
677:               setAddForm({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
678:               setShowAdd(true);
679:           }}>+ Tambah Akun</Button>
680:         </div>
681:       </div>
682: 
683:       {error && <div className="p-3 bg-red-50 text-[var(--color-red)] border border-red-200 rounded-md text-sm">{error}</div>}
684: 
685:       <Card padding="none">
686:         <COATable 
687:           rows={displayRows} 
688:           loading={loading}
689:           onEdit={(row) => { setEditTarget(row); setShowEdit(true); }}
690:           onVoid={(row) => handleVoid(row)} 
691:           onReactivate={(row) => handleReactivate(row)}
692:           voidCheckingKode={voidCheckingKode}
693:           onToggleCategory={handleToggleCategory}
694:           hideInactive={hideInactive}
695:         />
696:       </Card>
697: 
698:       {/* Add Modal */}
```

---

### C. Temuan Faktual Analisis UI/UX & RBAC pada `COAPage.jsx`

1. **RBAC UI Gating 100% Hilang (`effective_permissions`):**
   - Pada `COAPage.jsx`, hook autentikasi `useAuth` atau modul permission **TIDAK DIIMPOR DAN TIDAK DIGUNAKAN SAMA SEKALI**.
   - Tombol `+ Tambah Akun` (L675), tombol `Edit` (L689), tombol `Nonaktifkan` (`onVoid`, L690), dan tombol `Aktifkan Kembali` (`onReactivate`, L691) tampil terbuka untuk semua pengguna tanpa memeriksa `can_create`, `can_edit`, atau `can_delete`.
   - Ketika pengguna dengan izin `view-only` mengeklik tombol aksi, UI tetap membuka form/modal dan baru ditolak dengan pesan error teknis 403 Forbidden saat request dikirim ke backend.
   - **Rekomendasi Desain K-19:** Wajib mengimpor `useAuth()`, mengekstrak `effective_permissions.coa`, dan menyembunyikan/menonaktifkan tombol aksi jika `!can_create`, `!can_edit`, atau `!can_delete`.

2. **Perilaku `expandedCats` & Ketiadaan Fitur Pencarian/Filter:**
   - Saat halaman dibuka pertama kali, `expandedCats` mengembang seluruh kategori secara default (`setExpandedCats(new Set(catRes.map(c => c.id)))`).
   - Toolbar hanya memiliki checkbox `Sembunyikan akun tidak aktif` dan tombol `Tutup/Buka Semua Kategori`.
   - **TIDAK ADA kotak pencarian (search box)** dan **TIDAK ADA filter kategori / jenis laporan (BS/PL)**.
   - **Rekomendasi Desain K-19:**
     - Tambahkan input pencarian teks (`searchQuery`) untuk mencari kode atau nama akun.
     - Tambahkan filter dropdown Kategori / Tipe Akun.
     - **Auto-Expand:** Ketika pengguna mengetik query pencarian atau memilih filter, seluruh kategori yang memuat akun yang cocok WAJIB otomatis dimasukkan ke `expandedCats` (`auto-expand`), sehingga akun hasil pencarian tidak tersembunyi di dalam kategori yang tertutup.
     - Tampilkan badge jumlah akun yang cocok per kategori.

---

## 4. SIMULASI READ-ONLY PADA DB PRODUCTION (TANPA MUTASI)

Koneksi read-only dieksekusi dengan URI `file:dbx/coffee - REMBRANDT.db?mode=ro` dan `PRAGMA query_only = ON;`.

### A. Uji Akun Target `4410014` (`non alokasi`)
- **Metadata Akun di DB:**
  - `id`: `195`
  - `kode`: `4410014`
  - `nama`: `non alokasi`
  - `category_id`: `4` (Pendapatan)
  - `parent_id`: `17` (4400000 Pendapatan Usaha)
  - `is_leaf`: `1`
  - `is_active`: `1`
  - `anchor_1`: `ROLE_REVENUE_MAIN`
- **Hasil Kueri Independen pada Seluruh Tabel Referensi (Daftar A & Daftar B):**
  - `payment_methods.default_coa_kode`: **0 baris**
  - `coa.parent_id` (sub-akun / child): **0 baris**
  - `vendors.default_coa_kode`: **0 baris**
  - `customers.default_coa_kode`: **0 baris**
  - `journal_lines.coa_kode`: **0 baris**
  - `saldo_awal.coa_kode`: **0 baris**
  - `bank_accounts.coa_kode`: **0 baris**
  - `bank_statements.coa_lawan`: **0 baris**
  - `bank_statement_lines.coa_kode`: **0 baris**
  - `bank_reconciliation_lines.coa_kode`: **0 baris**
  - `upah_biaya_lapangan.coa_kode`: **0 baris**
  - `petty_cash_lines.coa_kode`: **0 baris**
  - `tax_jenis.default_coa_kode`: **0 baris**
  - `tax_rates.coa_kode`: **0 baris**
  - `purchase_invoice_lines.coa_kode`: **0 baris**
  - `sales_invoice_lines.coa_kode`: **0 baris**
  - `purchase_order_lines.coa_kode`: **0 baris**
  - `sales_order_lines.coa_kode`: **0 baris**
  - `asset_categories.coa_kode`: **0 baris**
  - `asset_categories.coa_akumulasi`: **0 baris**
  - `asset_categories.coa_beban`: **0 baris**
  - `sumber_dana.coa_kode`: **0 baris**
  - `ahs_coa_mapping_lines.coa_kode`: **0 baris**
  - `inv_categories.coa_persediaan_kode`: **0 baris**
  - `inv_categories.coa_hpp_kode`: **0 baris**
  - `inv_categories.coa_penjualan_barang_kode`: **0 baris**
  - `vendor_contracts.coa_kode`: **0 baris**
  - `settings.value`: **0 baris**
  - `payment_methods.akun_debet_default`: **0 baris**
  - `payment_methods.akun_kredit_default`: **0 baris**
  - `employees.coa_beban_gaji_kode`: **0 baris**
  - `employees.coa_hutang_gaji_kode`: **0 baris**
  - `employees.coa_kasbon_kode`: **0 baris**
  - `workers.coa_beban_gaji_kode`: **0 baris**
  - `workers.coa_hutang_gaji_kode`: **0 baris**
  - `workers.coa_kasbon_kode`: **0 baris**
  - Relasi tidak langsung rekening bank (`kasbon`, `petty_cash`, `payment_in/out`, `kwitansi`, dll.): **0 baris**

**Kesimpulan Uji `4410014`:**  
Akun `4410014` terbukti **100% BERSIH (0 JEJAK FISIK DI SELURUH DATABASE)**. Akun ini memenuhi syarat mutlak hukum akuntansi dan integritas relasional untuk **HAPUS PERMANEN (`DELETE FROM coa WHERE kode = '4410014'`)** tanpa melanggar FK `ON DELETE RESTRICT` maupun merusak jejak audit.

---

### B. Evaluasi Seluruh Akun COA di Production DB
Pada database aktif `dbx\coffee - REMBRANDT.db`, total baris tabel `coa` fisik adalah **187 akun** (184 Aktif, 3 Non-Aktif).  
*(Catatan Angka 211 pada teks tiket adalah estimasi/asumsi historis; fakta kode dan DB riil adalah 187 akun).*

Distribusi klasifikasi faktual 187 akun terhadap seluruh tabel transaksi dan master data:

| Kategori Klasifikasi Akun | Jumlah Akun | Persentase | Status Tindakan yang Diizinkan |
|:---|:---:|:---:|:---|
| **1. Zero Trace (Bersih Total)** | **67 akun** | 35.8% | **Boleh Hapus Permanen (Hard Delete)** ATAU Non-Aktif |
| **2. Transaksi Saja (Pernah Dijurnal / Dipakai Transaksi)** | **6 akun** | 3.2% | **HANYA Boleh Non-Aktif (`is_active = 0`)** (Dilarang Keras Hard Delete) |
| **3. Terkunci Master / Settings (Tanpa Transaksi)** | **62 akun** | 33.2% | **Terkunci** (Harus dialihkan di master/settings terlebih dahulu) |
| **4. Terkunci Keduanya (Transaksi + Master/Settings)** | **16 akun** | 8.6% | **HANYA Boleh Non-Aktif** setelah dialihkan di master/settings |
| **5. Akun Induk / Parent (Memiliki Sub-Akun / Child)** | **36 akun** | 19.3% | **Terkunci Mutlak** (Seluruh sub-akun wajib dinonaktifkan/dihapus terlebih dahulu) |
| **TOTAL KESELURUHAN** | **187 akun** | **100.0%** | — |

#### Rincian 6 Akun yang "Transaksi Saja" (Hanya Boleh Non-Aktif):
1. `4420010` — Pendapatan Bunga Bank (1 jurnal)
2. `5500015` — Beban Mobilisasi & Demobilisasi (5 jurnal, 1 kas kecil)
3. `5510013` — Beban Listrik, Air & Internet Workshop (1 jurnal)
4. `6630013` — Beban Telepon & Komunikasi (1 jurnal)
5. `6660011` — Beban Administrasi Bank (7 jurnal)
6. `6660015` — Beban PPh Final Bunga Bank (1 jurnal)

#### Sampel Akun "Zero Trace" (Kandidat Bersih Boleh Hard Delete):
Termasuk di dalamnya: `4410014` (`non alokasi`), `3300011` (`Prive Pemilik` inaktif), `3300014` (`Laba Rugi Tahun Berjalan` inaktif lama), `3300015` (`Saldo Laba Ditahan` inaktif lama), `1100011` (`Kas Kecil Proyek`), `1110011` (`Bank Payroll`), `1115010` (`Deposito Berjangka`), `2250010` (`Hutang Bank Jangka Pendek`), `4410011` (`Penjualan Kusen & Pintu Custom`), dll. (total 67 akun).

---

## 5. REKOMENDASI DESAIN ARSITEKTUR K-19 (MENUJU TAHAP C)

Berdasarkan temuan faktual audit di atas, rancangan bedah presisi untuk Tahap C meliputi:

1. **Pemisahan API Endpoint Backend:**
   - `PUT /api/coa/{kode}/deactivate`: Mengubah `is_active = 0` (hanya jika tidak memiliki child aktif dan tidak terikat transaksi gantung/staging/outstanding). Akun yang memiliki histori jurnal tetap diizinkan non-aktif.
   - `DELETE /api/coa/{kode}`: Melakukan `DELETE FROM coa WHERE id = ?` fisik (hanya jika akun berstatus **Zero Trace**: 0 histori jurnal/saldo awal, 0 referensi master/settings, dan 0 child).
   - Sinkronisasi `/api/coa/{kode}/precheck` agar memeriksa seluruh 27 tabel referensi secara utuh, dan mengembalikan status terpisah:
     `{ can_deactivate: bool, can_hard_delete: bool, reasons: list[str], blocking_references: dict }`.

2. **Penyempurnaan Ergonomi Antarmuka (`COAPage.jsx`):**
   - **Dua Tombol Aksi Terpisah di Modal/Tabel:**
     - Tombol **"Nonaktifkan"** (warna kuning/amber) jika akun pernah ada transaksi atau terikat histori.
     - Tombol **"Hapus Permanen"** (warna merah tajam) jika akun terbukti Zero Trace (bersih total).
   - **Input Pencarian & Filter:**
     - Kotak pencarian responsif (Search Input) dengan debouncing.
     - Dropdown filter: Kategori Akun, Status (Semua / Aktif / Non-Aktif / Zero Trace).
     - Auto-Expand seluruh kategori yang memiliki baris pencarian yang cocok.
   - **Penegakan RBAC UI:**
     - Membaca `effective_permissions.coa` dari `useAuth()`.
     - Menyembunyikan/menonaktifkan tombol tambah/edit/hapus jika pengguna tidak memiliki izin `can_create`, `can_edit`, atau `can_delete`.

3. **Pembersihan Hardcode Taksonomi:**
   - Memindahkan `TAXONOMY_OPTIONS` dan `TAXONOMY_BY_CATEGORY` dari baris 115–220 `COAPage.jsx` ke modul konfigurasi frontend tersentralisasi (`frontend-v2/src/config/coaTaxonomy.js`) atau menyediakannya via endpoint metadata backend `/api/coa/taxonomy-roles`.

---

## 6. VERIFIKASI AKHIR SHA256 PRODUCTION DATABASE
- **SHA256 Sebelum:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **SHA256 Sesudah:** `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`
- **Integritas:** **100% IDENTIK (ZERO MUTATION)**

---
**STATUS: STOP & WAIT.** Menunggu review dan arahan resmi penguncian desain **`K-19`** dari pengguna sebelum melangkah ke Tahap C (Eksekusi).
