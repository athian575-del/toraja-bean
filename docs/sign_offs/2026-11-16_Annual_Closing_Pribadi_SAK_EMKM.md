# 2026-11-16 — Penyelarasan Tutup Buku Tahunan Entitas Perorangan (`PRIBADI` / SAK EMKM Bab 3, Tetap DBV-87)

**Tanggal:** 16 November 2026  
**Versi Skema:** DBV-87 (Single Foundation — Tanpa Kenaikan DBV)  
**Keputusan Bisnis:** Pilihan A — `akun_prive_pemilik` wajib dikonfigurasi saat `entity_legal_type == 'PRIBADI'` (aman bila saldo sepanjang tahun Rp 0).

---

## 1. Alasan & Latar Belakang

Sebelum perbaikan ini, dukungan entitas perorangan (`entity_legal_type == 'PRIBADI'`) baru tersedia di konfigurasi pengaturan (`routes/settings_api.py`, `AccountingSettingsTab.jsx`) dan perhitungan fasilitas omzet UMKM Rp 500 juta (`routes/reports_api.py`, `gl_engine/reports.py`), namun **belum tersambung ke mesin tutup buku dan koreksi lintas tahun**:

1. `routes/annual_closing_routes.py` (`_validate_closing_settings`, `approve_annual_closing`):
   - Selalu menuntut `akun_laba_ditahan` dan memindahkan `net_pl_sen` ke `akun_laba_ditahan` (asumsi tunggal `BADAN`), mengabaikan `akun_modal_pemilik` dan tidak menutup saldo `akun_prive_pemilik` ke Modal Pemilik (sehingga saldo Prive terbawa terus di *carry-forward* `saldo_awal` tahun berikutnya).
2. `routes/period_routes.py` (`evaluate_period_checklist`):
   - Memaksa `akun_laba_ditahan` sebagai setting wajib pada seluruh checklist bulanan dan pra-syarat tutup buku tahunan, sehingga entitas `PRIBADI` yang mengosongkan `akun_laba_ditahan` selalu terblokir.
3. `core/journal_service.py` (`void_journal`):
   - Void lintas tahun (PSAK 25) memaksa pos `PL` dialihkan ke `akun_laba_ditahan` tanpa memeriksa `entity_legal_type`.
4. `routes/settings_api.py` (`put_settings`):
   - Validasi `akun_prive_pemilik` masih mengizinkan kategori ekuitas ber-`normal_balance == 'D'` yang pada `gl_engine/statements.py` berisiko jatuh ke seksi `aset_lancar`, dan `akun_modal_pemilik` belum menolak kategori Kewajiban/Hutang.
5. Frontend (`AnnualClosingTab.jsx`, `NeracaPage.jsx`, `AccountingSettingsTab.jsx`, `UserGuidePage.jsx`):
   - Teks dan konfirmasi di `AnnualClosingTab.jsx` masih statis menyebut `"Laba Ditahan"`; `NeracaPage.jsx` masih merender blok kategori `"Laba Ditahan"` yang kosong; `AccountingSettingsTab.jsx` membiarkan dropdown `Akun Laba Ditahan` aktif saat mode `PRIBADI`; dan `UserGuidePage.jsx` masih men-hardcode badge `DBV-86 Verified`.

---

## 2. Logika Sistem

1. **Helper Terpusat (`core/settings.py`):**
   - `get_entity_legal_type(c)` menormalkan nilai `entity_legal_type` menjadi `'BADAN'` atau `'PRIBADI'`.
   - `assert_equity_coa(c, kode, label, *, contra=False)` memvalidasi COA leaf aktif bertipe `BS`, kategori `normal_balance == 'K'`, bukan kategori Kewajiban/Hutang/Liabilitas, serta menegakkan penanda kontra (`is_contra == 1` / `ROLE_EQUITY_PRIVE`) khusus untuk `akun_prive_pemilik` (dan menolaknya untuk akun Modal/Laba Ditahan/Laba Berjalan).
2. **Validasi Settings (`routes/settings_api.py`):**
   - Menegakkan keunikan nilai non-kosong antar `akun_laba_rugi_tahun_berjalan`, `akun_laba_ditahan`, `akun_modal_pemilik`, dan `akun_prive_pemilik`, serta memakai `assert_equity_coa()`.
3. **Mesin Tutup Buku Tahunan DBV-87 (`routes/annual_closing_routes.py`):**
   - `_validate_closing_settings(c)` mengembalikan `_ClosingAccounts`:
     - **`PRIBADI` (Pilihan A):** mewajibkan `akun_laba_rugi_tahun_berjalan`, `akun_modal_pemilik`, dan `akun_prive_pemilik` (seluruhnya harus berbeda dan lolos `assert_equity_coa()`).
     - **`BADAN`:** tetap mewajibkan `akun_laba_rugi_tahun_berjalan` dan `akun_laba_ditahan`.
   - `_compute_prive_net_debit_sen()` menghitung saldo bersih Prive (`saldo_awal` + mutasi tahun berjalan non-closing).
   - `approve_annual_closing()` Tahap 2 menggabungkan penutupan Laba/Rugi (`lr_berjalan` $\leftrightarrow$ `target_equity`) dan penutupan saldo Prive (`prive_pemilik` $\leftrightarrow$ `modal_pemilik`, jika saldo Prive $\neq 0$) ke dalam `closing_journal_2_kode` pada skema DBV-87 tanpa menambah kolom DDL baru:
     - Jika `net_pl_sen == 0` dan `prive != 0`, `closing_journal_2_kode` tetap dibuat dan `journal_2_disposition = 'POSTED'`.
     - Jika `net_pl_sen == 0` dan `prive == 0`, tidak ada jurnal nol dan `journal_2_disposition = 'NOT_REQUIRED_ZERO_BALANCE'`.
     - `approve_annual_reopen()` membalik seluruh baris `closing_journal_2_kode` dan `closing_journal_1_kode` serta mengenolkan rollover `saldo_awal` tahun `fy + 1`.
4. **Checklist Bulanan & Tahunan (`routes/period_routes.py`):**
   - Section 6 pada `evaluate_period_checklist()` bercabang berdasarkan `get_entity_legal_type(c)`: memeriksa `akun_modal_pemilik`, `akun_prive_pemilik`, dan `akun_laba_rugi_tahun_berjalan` saat `PRIBADI`, atau `akun_laba_ditahan` dan `akun_laba_rugi_tahun_berjalan` saat `BADAN`.
5. **Void Lintas Tahun PSAK 25 (`core/journal_service.py`):**
   - Pos `PL` pada void lintas tahun diarahkan ke `akun_modal_pemilik` saat `PRIBADI` atau `akun_laba_ditahan` saat `BADAN`.
6. **Frontend V2:**
   - `AnnualClosingTab.jsx` membaca `entity_legal_type` via `getSettings()` dan menyesuaikan label jurnal Tahap 2, dialog konfirmasi, panduan alur, serta teks petunjuk form.
   - `NeracaPage.jsx` menyembunyikan kategori ekuitas kosong (`lines.length === 0 && Number(total) === 0`), selaras dengan `report_pdf_api.py`.
   - `AccountingSettingsTab.jsx` menonaktifkan (`disabled`) dropdown `Akun Laba Ditahan` saat `PRIBADI` dengan keterangan ringkas.
   - `UserGuidePage.jsx` menampilkan versi sistem dinamis dari `/api/docs/user-guide`.

---

## 3. Perbandingan (Old vs New)

### A. Validasi & Jurnal Tahap 2 Tutup Buku Tahunan (`routes/annual_closing_routes.py`)

```python
# OLD (routes/annual_closing_routes.py:37-56 & 524-563 — hanya BADAN / Laba Ditahan):
def _validate_closing_settings(c) -> tuple[str, str]:
    lr_berjalan = require_setting(c, 'akun_laba_rugi_tahun_berjalan', 'Akun Laba Rugi Tahun Berjalan')
    laba_ditahan = require_setting(c, 'akun_laba_ditahan', 'Akun Laba Ditahan')
    ...
    return lr_berjalan, laba_ditahan

# Tahap 2 selalu ke laba_ditahan; akun_prive_pemilik tidak pernah ditutup:
if net_pl_sen > 0:
    lines = [
        JournalLine(coa_kode=lr_berjalan, debit=from_sen(net_pl_sen), kredit=Decimal("0"), ...),
        JournalLine(coa_kode=laba_ditahan, debit=Decimal("0"), kredit=from_sen(net_pl_sen), ...),
    ]
```

```python
# NEW (routes/annual_closing_routes.py:51-110 & 579-662 — bercabang BADAN vs PRIBADI SAK EMKM):
def _validate_closing_settings(c) -> _ClosingAccounts:
    entity_legal_type = get_entity_legal_type(c)
    lr_berjalan = require_setting(c, 'akun_laba_rugi_tahun_berjalan', 'Akun Laba Rugi Tahun Berjalan')
    assert_equity_coa(c, lr_berjalan, 'Akun Laba Rugi Tahun Berjalan')
    if entity_legal_type == 'PRIBADI':
        modal_pemilik = require_setting(c, 'akun_modal_pemilik', 'Akun Modal Pemilik')
        prive_pemilik = require_setting(c, 'akun_prive_pemilik', 'Akun Prive Pemilik')
        ...
        assert_equity_coa(c, modal_pemilik, 'Akun Modal Pemilik')
        assert_equity_coa(c, prive_pemilik, 'Akun Prive Pemilik', contra=True)
        return _ClosingAccounts('PRIBADI', lr_berjalan, modal_pemilik, prive_pemilik)
    ...

# Tahap 2 menggabungkan alokasi Laba/Rugi ke target_equity + penutupan Prive ke Modal Pemilik:
if is_pribadi and closing_cfg.prive_pemilik:
    prive_net_dr_sen = _compute_prive_net_debit_sen(c, closing_cfg.prive_pemilik, fy, branch_id)
    if prive_net_dr_sen > 0:
        jnl_lines_2.append(JournalLine(coa_kode=closing_cfg.target_equity, debit=from_sen(prive_net_dr_sen), kredit=Decimal("0"), ...))
        jnl_lines_2.append(JournalLine(coa_kode=closing_cfg.prive_pemilik, debit=Decimal("0"), kredit=from_sen(prive_net_dr_sen), ...))
```

### B. Void Lintas Tahun PSAK 25 (`core/journal_service.py`)

```python
# OLD (core/journal_service.py:157-160):
if cross_year and cross_year_approved:
    from core.settings import require_setting, assert_leaf_coa
    re_kode = require_setting(c, 'akun_laba_ditahan', 'Laba Ditahan')
    assert_leaf_coa(c, re_kode, 'Laba Ditahan')
```

```python
# NEW (core/journal_service.py:157-166):
if cross_year and cross_year_approved:
    from core.settings import get_entity_legal_type, require_setting, assert_leaf_coa
    entity_legal_type = get_entity_legal_type(c)
    if entity_legal_type == 'PRIBADI':
        re_kode = require_setting(c, 'akun_modal_pemilik', 'Modal Pemilik')
        assert_leaf_coa(c, re_kode, 'Modal Pemilik')
    else:
        re_kode = require_setting(c, 'akun_laba_ditahan', 'Laba Ditahan')
        assert_leaf_coa(c, re_kode, 'Laba Ditahan')
```

### C. Pengamanan UI Pengaturan Akun Ekuitas (`AccountingSettingsTab.jsx`)

```javascript
// OLD (AccountingSettingsTab.jsx:574):
{renderCoaSelect('akun_laba_ditahan', 'Akun Laba Ditahan (Retained Earnings)', '...', ['EQUITY'])}
```

```javascript
// NEW (AccountingSettingsTab.jsx:580-589):
{renderCoaSelect(
  'akun_laba_ditahan',
  'Akun Laba Ditahan (Retained Earnings)',
  'Akun akumulasi laba tahun-tahun sebelumnya yang ditahan di ekuitas.',
  ['EQUITY'],
  {
    disabled: entityType === 'PRIBADI',
    disabledNote: 'Dimatikan untuk Usaha Perorangan — tutup buku otomatis masuk ke Modal Pemilik.',
  }
)}
```

---

## 4. Bukti Verifikasi

* **Backend Pytest (`py -m pytest tests/test_f07_annual_closing.py tests/test_annual_closing_role_delegation.py tests/test_void_reversal_integrity.py tests/test_tax_profile_tier_and_lock.py tests/test_trial_balance_cumulative.py tests/test_task1_ap_pk_gl_checklist.py -v`):** `42 passed in 4.53s`.
* **Frontend Production Build (`npm run build` di `frontend-v2/`):** `sidebar contract is synchronized`, `✓ 742 modules transformed`, `✓ built in 937ms`.
