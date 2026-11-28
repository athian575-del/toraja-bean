# Indeks & Ringkasan Observasi Tahap 1 (Strict Read-Only) — Sub-Wave UI-1B: UI Buka Kunci Saldo Awal

**Status:** STRICT READ-ONLY (0 modifikasi pada kode aplikasi, DB, konfigurasi, maupun berkas ter-track Git; perubahan Git saat ini murni baseline dari Sub-Wave UI-1A + folder laporan baru `audit_reports/observasi_ui_1b/`).  
**Folder Laporan:** `audit_reports/observasi_ui_1b/`

---

## 1. Indeks Berkas Lampiran & Klaim yang Dibuktikan

| Berkas | Klaim Utama yang Dibuktikan Secara Verbatim |
|---|---|
| [00_indeks_dan_ringkasan_ui_1b.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1b/00_indeks_dan_ringkasan_ui_1b.md) | Indeks berkas, bukti SHA-256 DB & `git status --short` (awal & akhir), matriks kontrak endpoint backend aktual (`POST /api/saldo-awal/unlock` & endpoint Saldo Awal terkait), tabel status `FROZEN` & `IsReadOnly`, serta daftar temuan dan usulan keputusan Tahap 2. |
| [01_lampiran_backend_saldo_awal.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1b/01_lampiran_backend_saldo_awal.md) | Isi utuh verbatim `routes/saldo_awal_api.py` (baris 1–366), pendaftaran router & guard di `routes/__init__.py` & `main.py`, `DEFAULT_ACTION_PERMISSIONS` + `require_permission` (`core/auth.py:183-251`), payload izin `/api/auth/login` & `/api/auth/me` (`routes/auth_api.py`, `core/permissions.py:300-327`), `GET /api/settings` (`routes/settings_api.py:164-198`), serta `check_annual_period_lock` (`core/utils/__init__.py:90-131`). |
| [02_lampiran_frontend_saldo_awal.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_1b/02_lampiran_frontend_saldo_awal.md) | Output `Select-String` (`"saldo-awal"`, `"period_unlock"`, `"permission_\|period_lock\|unlock"`), cek `00_SYSTEMATRIBUT\frozen_list.txt` & `IsReadOnly`, isi utuh `frontend-v2/src/context/AuthContext.jsx` (baris 1–125), cuplikan modal/aksi unlock `TutupBukuPage.jsx`, dan isi utuh verbatim `frontend-v2/src/pages/SaldoAwalPage.jsx` (baris 1–515). |

---

## 2. Bukti Integritas (`Langkah 0` & `Langkah 3`)

### A. SHA-256 Database Produksi (`dbx\coffee - REMBRANDT.db`)
Baseline wajib: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

- **Langkah 0 (Awal):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- **Langkah 3 (Pasca-penulisan lampiran):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### B. `git status --short`
- **Langkah 0 (Baseline awal):**
```text
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/observasi_ui_1a/
?? database.sqlite
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```
- **Setelah menulis laporan di `audit_reports/observasi_ui_1b/`:**
```text
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? database.sqlite
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```
Tidak ada perubahan tambahan selain folder baru `audit_reports/observasi_ui_1b/`.

---

## 3. Kontrak Endpoint Backend Aktif Saldo Awal (`Langkah 1`)

Router `routes/saldo_awal_api.py` (`APIRouter()`, baris 24) didaftarkan pada `routes/__init__.py:16, 76` sebagai `(saldo_awal_router, "coa_saldo_awal")` dengan view guard `_attach_get_guard(saldo_awal_router, Depends(require_module_view("coa_saldo_awal")))` (`routes/__init__.py:285`), lalu dipasang di `main.py:232-235` dengan `Depends(get_current_user)` dan `Depends(require_module("coa_saldo_awal"))` (menegakkan izin tulis modul `coa_saldo_awal` untuk `POST`/`PUT`/`DELETE`).

| Method & URL Penuh | Guard Izin | Request Query / Body | Response Sukses | Kondisi Penolakan & Pesan Error Aktual |
|---|---|---|---|---|
| `POST /api/saldo-awal/unlock` (`saldo_awal_api.py:318`) | 1) `get_current_user` (`main.py:232`, `322`)<br>2) `require_module("coa_saldo_awal")` (`routes/__init__.py:76`, `main.py:234`, `core/auth.py:252-284`)<br>3) `Depends(require_permission("period_unlock"))` (`saldo_awal_api.py:318`, `core/auth.py:192, 204-250`) | Query: `periode: str` (wajib, `YYYY` 4 digit)<br>Body (`SaldoAwalUnlockBody`, `StrictBaseModel`, `51-52`): `{ unlock_reason: str }` (di handler baris `325-330`: `strip()` wajib `>= 10` karakter non-spasi) | `{"ok": True, "periode": val_periode, "locked": False, "message": f"Kunci saldo awal tahun {val_periode} berhasil dibuka."}` (`361-366`) | **403** (`require_module`): modul `coa_saldo_awal` nonaktif / user tidak punya izin `can_create`.<br>**403** (`require_permission("period_unlock")`, `core/auth.py:246-247`): role tidak ada di `settings['permission_period_unlock']` (seed default `["owner", "admin"]`, baris `192`): `"Akses Ditolak: Anda tidak memiliki izin untuk melakukan tindakan ini."` (atau nilai settings malformed/key tidak dikenal, baris `221-238`).<br>**422**: query `periode` hilang atau field `unlock_reason` hilang/bukan string/extra field (`StrictBaseModel`).<br>**400** (`_validate_periode_yyyy`, `95-98`): `"Periode saldo awal tidak valid. Wajib menggunakan format 4 digit tahun (YYYY)."`<br>**400** (`326-330`): `"Alasan pembukaan kunci saldo awal (unlock_reason) wajib diisi minimal 10 karakter non-spasi."`<br>**400** (`335-339`): `f"Saldo awal tahun {val_periode} saat ini tidak dalam keadaan terkunci."`<br>**400** (`check_annual_period_lock`, `core/utils/__init__.py:112-116`): `f"Saldo awal tidak dapat diubah karena periode pada tahun fiskal {year_str} sudah mulai ditutup/terkunci."` (jika ada bulan `LOCKED` atau `PENDING_APPROVAL`).<br>**400** (`_assert_no_active_annual_closing`, `55-67`): `f"Saldo awal tahun {val_periode} tidak dapat diubah/dikunci/dibuka karena tutup buku tahunan ({row_ac['kode']}) berstatus '{row_ac['status']}'."` (jika `annual_closings` berstatus `PENDING_APPROVAL`, `CLOSED`, atau `REOPEN_PENDING_APPROVAL`). |
| `GET /api/saldo-awal` (`saldo_awal_api.py:122`) | `get_current_user` + `require_module_view("coa_saldo_awal")` (`routes/__init__.py:285`) | Query: `periode: str` (wajib, `YYYY`) | `{"data": [...], "items": [...], "locked": bool, "periode": val_periode}` (`140-145`; `debit` & `kredit` dikonversi via `from_sen` ke Rupiah `Decimal`) | **403**: modul `coa_saldo_awal` nonaktif atau user tanpa `can_view`.<br>**400**: `_validate_periode_yyyy` (`95-98`).<br>**422**: query `periode` tidak dikirim. |
| `POST /api/saldo-awal/batch` (`saldo_awal_api.py:148`) | `get_current_user` + `require_module("coa_saldo_awal")` | Header opsional `Idempotency-Key`; Body `SaldoAwalBatchBody`: `{ periode: str, items: [{ coa_kode, debit, kredit }] }` (`46-48`) | `{"ok": True, "count": len(b.items)}` (`212`) | **400**: sudah terkunci (`162-163`), `check_annual_period_lock`, `_assert_no_active_annual_closing`, `items` kosong (`169`), `coa_kode` kosong (`175`), duplikat COA (`180-183`), tidak seimbang (`188-191`), debit & kredit positif bersamaan (`197`), non-leaf COA (`198`). **403**: izin modul. |
| `POST /api/saldo-awal/lock` (`saldo_awal_api.py:283`) | `get_current_user` + `require_module("coa_saldo_awal")` | Query: `periode: str` (`YYYY`); Header opsional `Idempotency-Key` | `{"ok": True, "message": "Saldo Awal berhasil dikunci."}` (`314`) | **400**: `_validate_periode_yyyy`, `check_annual_period_lock`, `_assert_no_active_annual_closing`, `_assert_saldo_awal_zero_sum` (`87-91`). **403**: izin modul. |

---

## 4. Status `FROZEN` & `IsReadOnly` Berkas Terkait (`Langkah 2.2`)

| Berkas | Terdaftar di `frozen_list.txt`? | Header `[FULL FROZEN FILE]`? | Atribut OS `IsReadOnly` | Catatan untuk Tahap 2 |
|---|---|---|---|---|
| `routes\saldo_awal_api.py` | **Ya (Baris 86)** | Tidak (memiliki marker `[OVERRIDE FROZEN FILE]`) | `False` | Backend sudah lengkap (Wave 5D); tidak perlu disentuh kecuali memilih Opsi A untuk action permissions. |
| `frontend-v2\src\pages\SaldoAwalPage.jsx` | **Tidak** | **Tidak** | `False` | Berkas target utama UI-1B (terbuka; helper `/saldo-awal` inline di baris 12–14). |
| `frontend-v2\src\context\AuthContext.jsx` | **Tidak** | **Tidak** | `False` | Menyimpan `role` & `effective_permissions` dari `/api/auth/me` dan `/login`. |
| `frontend-v2\src\pages\TutupBukuPage.jsx` | **Ya (Baris 34)** | **Ya (Baris 1)** | *(tidak diubah)* | Hanya dijadikan referensi pola modal buka kunci; dilarang disentuh. |

---

## 5. Daftar Temuan & Usulan Keputusan untuk Tahap 2 (`Langkah 1.3` & `Langkah 2.4`)

1. **Temuan Utama — Mekanisme Izin `period_unlock` Belum Diekspos ke Frontend (`0` hasil di `frontend-v2/src/`):**
   - Di backend, `POST /api/saldo-awal/unlock` memakai `require_permission("period_unlock")` (`core/auth.py:204-250`) yang membaca `settings['permission_period_unlock']` (default `["owner", "admin"]`, baris `192`).
   - Namun `/api/auth/login` (`auth_api.py:281-295`) dan `/api/auth/me` (`auth_api.py:677-689`) **hanya** mengirim `role` dan `effective_permissions` (matriks per-modul dari `core/permissions.py:300-326`), **TIDAK** mengirim daftar action permissions seperti `period_unlock`.
   - Di `GET /api/settings` (`settings_api.py:173-198`), key `permission_period_unlock` tidak termasuk `_PUBLIC_OPERATIONAL_SETTINGS_KEYS` (`165-170`), sehingga hanya diterima oleh role reserved atau user yang punya izin `settings.can_view`, serta bisa belum ada di tabel `settings` sebelum lazy-seed `require_permission` pertama kali berjalan (`core/auth.py:240-244`).
   - Di `frontend-v2/src/`, belum ada satu pun kode yang mengecek `period_unlock`; sebagai pembanding, `TutupBukuPage.jsx:627-640` menampilkan tombol `🔓 Buka Kembali` pada baris `LOCKED` tanpa menyembunyikannya per-role di frontend dan menyerahkan penegakan `403` ke backend.
2. **Keadaan `SaldoAwalPage.jsx` Saat Ini (`baris 1–515`):**
   - **API helper inline (`12-14`):** `getSaldoAwal`, `saveSaldoAwalBatch`, dan `lockSaldoAwal` berada langsung di `SaldoAwalPage.jsx` (belum ada `unlockSaldoAwal`).
   - **Status terkunci (`73, 112, 362-366, 401-407`):** `isLocked` dibaca dari `r?.locked` pada `GET /api/saldo-awal?periode=YYYY`. Saat `isLocked === true`, tampil badge `🔒 Periode {periode} Terkunci` dan banner kuning, sedangkan seluruh aksi tulis (`Edit`, `Hapus`, `+ Tambah Baris Akun`, `Simpan Saldo Awal`, `🔒 Kunci Saldo Awal`, `Terapkan ke Draf`) dinonaktifkan.
   - **Periode (`63-65, 76-77, 124-151`):** menggunakan format 4 digit `YYYY` (`currentPeriod()` & validasi `/^\d{4}$/`), cocok 1:1 dengan `_validate_periode_yyyy` di backend.
   - **Belum ada tombol/modal Unlock:** baru ada `handleLock` (`153-170`) memakai `window.confirm`.
   - **Batas ruang lingkup PDF:** tombol `📄 Ekspor Saldo Awal` (`367-373`) memanggil `exportMasterDataPdf('saldo-awal')` (`reports.js:105-106`); sesuai brief, bagian ini **tidak disentuh** di UI-1B (masuk UI-3A).

### Usulan Keputusan untuk Tahap 2
1. **Visibilitas Tombol `🔓 Buka Kunci Saldo Awal` (Zero-Hardcode Role):**
   - **Opsi 1A (Frontend-Only, Selaras Pola `TutupBukuPage.jsx` + Dinamis Settings bila Ada — Disarankan jika Backend Tetap Terkunci):**
     - Bila `settings?.permission_period_unlock` tersedia di `useAppContext()` dan berupa JSON array valid: cek `allowedRoles.includes(user?.role)` secara dinamis tanpa hardcode nama role; jika key belum tersedia di `settings` (mis. user non-admin tanpa `settings.can_view` atau belum pernah lazy-seed) sementara user memiliki akses tulis modul `coa_saldo_awal`, tampilkan tombol saat `isLocked === true` dan biarkan backend `require_permission("period_unlock")` menegakkan `403` secara fail-closed (menampilkan pesan error backend via `toast`).
   - **Opsi 1B (Expose `action_permissions` di `/api/auth/me` & `/login`):**
     - Jika diizinkan menyentuh backend (`routes/auth_api.py` + `core/auth.py`), kembalikan `action_permissions` terhitung di payload `/auth/me` dan `/auth/login`, lalu `SaldoAwalPage.jsx` menyembunyikan tombol bila `!user?.action_permissions?.includes('period_unlock')`.
2. **Kontrak Modal Konfirmasi Buka Kunci & Validasi Input:**
   - Tambahkan helper `unlockSaldoAwal = (periode, body) => POST(\`/saldo-awal/unlock?periode=\${encodeURIComponent(periode)}\`, body);` di `SaldoAwalPage.jsx`.
   - Gunakan komponen `<Modal>` (bukan `window.prompt`) berisi peringatan risiko tinggi audit, `<textarea>` untuk `unlock_reason`, penghitung/indikator validasi **minimal 10 karakter non-spasi (`reason.trim().length >= 10`)**, serta tombol konfirmasi `disabled={unlocking || reason.trim().length < 10}` dengan `<fieldset disabled={unlocking}>`.
3. **Refresh State Pasca-Unlock & Error Handling:**
   - Saat sukses `POST /api/saldo-awal/unlock`: tutup modal, tampilkan `toast(res?.message || ... , 'success')`, dan panggil `loadRows()` agar `isLocked` tersinkron ulang menjadi `false` dari `GET /api/saldo-awal` (sehingga form edit, hapus, simpan batch, dan kunci kembali aktif).
   - Saat error (`400` bulan terkunci / annual closing aktif / alasan < 10 char, atau `403` tanpa izin `period_unlock`): tampilkan `e?.message` langsung melalui `toast(..., 'error')`.
