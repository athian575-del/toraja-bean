# SIGN OFF: PARITAS PENGATURAN COA SISTEM & SEED SETTINGS (PAKET 1)
**Tanggal:** 2026-11-02  
**Status:** SELESAI & TERVERIFIKASI  
**Modul Terdampak:** `M-006` (`SYS` — Pengaturan Sistem & Akuntansi), `M-001` (`FIN` — Bagan Akun / COA)

---

## 1. ALASAN & LATAR BELAKANG

1. **Galat HTTP 400 pada Penyimpanan `akun_hutang_upah_tk`:**
   Pada modul penggajian upah lapangan, [`payroll/services/upah_service.py:450`](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py#L450) mewajibkan konfigurasi `akun_hutang_upah_tk`. Komponen antarmuka [`AccountingSettingsTab.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/settings/AccountingSettingsTab.jsx) telah menyediakan pilihan untuk key ini, namun backend [`routes/settings_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py) menolaknya dengan pesan `Key tidak dikenal dalam settings: ['akun_hutang_upah_tk']` karena tidak terdaftar dalam `_ALLOWED_SETTINGS_KEYS` maupun `_COA_KEYS`. Akibatnya, otorisasi pencairan upah lapangan berisiko gagal.

2. **Ketiadaan Validasi Akun Leaf (`is_leaf = 1`):**
   Key operasional aktif (`akun_tk_borongan`, `akun_hutang_bpjs_tk`, `akun_beban_bpjs_tk`, `inv_coa_persediaan`, `inv_coa_hpp`, dan `akun_piutang_retensi`) sebelumnya absen dari set `_COA_KEYS`, sehingga lolos dari validasi akun detail/leaf dan berpotensi memetakan akun header yang merusak buku besar.

3. **Absennya 7 Slot Dropdown Pengaturan COA di Antarmuka:**
   Terdapat 7 key pengaturan yang telah dipanggil secara aktif oleh logika backend (`fixed_asset_api`, `customer_dp_api`, `upah_service`, `core/settings.py`, `contractor_billing_api`), tetapi belum memiliki slot kontrol dropdown di [`AccountingSettingsTab.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/settings/AccountingSettingsTab.jsx).

4. **Penyanderaan Akun COA (Deadlock Lock-on-Use) di Bagan Akun:**
   Di [`COAPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/COAPage.jsx), akun yang terikat pada key pengaturan sistem dikunci dari pengeditan struktur atau void. Berkas [`config/seed_settings.json`](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_settings.json) sebelumnya mengisi nilai awal pada 4 key warisan/dormant yang tidak memiliki pemanggil aktif (`akun_beban_mhd`, `akun_pph23`, `akun_pph23_piutang`, `akun_piutang_karyawan`). Hal ini menyebabkan akun-akun tersebut tersandera di COA tanpa jalan keluar bagi pengguna untuk melepaskannya melalui UI Pengaturan.

---

## 2. LOGIKA SISTEM & KEPATUHAN STANDAR

1. **PSAK & Decision-Blind System (`ERP_DOMAIN_CONTRACTS.md` §2 & §3):**
   Sistem ERP tidak boleh mengasumsikan atau menebak nomor akun di kode transaksi melalui string hardcoded (`LIKE '%retensi%'`). Kesiapan slot pengaturan (*Account Determination Slots*) adalah kewajiban sistem agar otoritas penentuan akun berada 100% di tangan pengguna melalui SOP akuntansi perusahaan.
2. **Fail-Closed Whitelisting & Leaf Enforcement:**
   Setiap key pengaturan COA wajib terdaftar di `_ALLOWED_SETTINGS_KEYS` (mencegah field injection) dan `_COA_KEYS` (menjamin akun berstatus `is_leaf = 1` dan `is_active = 1`).
3. **Penyelarasan Label Bahasa Awam (`ERP_DOMAIN_CONTRACTS.md` §7.3):**
   Seluruh key COA dipetakan ke dalam konstanta `SETTING_LABELS` di antarmuka COA dengan terminologi bisnis fungsional yang seragam dengan form pengaturan.

---

## 3. PERBANDINGAN KODE (OLD VS NEW)

### A. [`routes/settings_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py)

#### 1. Validasi Leaf `_COA_KEYS`
**Sebelum:**
```python
_COA_KEYS = {
    'akun_kas', 'akun_piutang', 'akun_um_vendor', 'akun_kas_kecil',
    ...
    # [FIX] sebelumnya di whitelist tapi tidak divalidasi leaf:
    'akun_pph23_piutang', 'akun_rugi_pelepasan_aset',
    'akun_piutang_karyawan', 'akun_kasbon_tk',
    # [FIX] dipakai customer_dp_api.py:669 (forfeit DP):
    'akun_pendapatan_lain',
    'akun_modal_pemilik', 'akun_prive_pemilik',
}
```

**Sesudah:**
```python
_COA_KEYS = {
    'akun_kas', 'akun_piutang', 'akun_um_vendor', 'akun_kas_kecil',
    ...
    # [FIX] sebelumnya di whitelist tapi tidak divalidasi leaf:
    'akun_pph23_piutang', 'akun_rugi_pelepasan_aset',
    'akun_tk_borongan', 'akun_hutang_upah_tk',
    'akun_hutang_bpjs_tk', 'akun_beban_bpjs_tk',
    'inv_coa_persediaan', 'inv_coa_hpp', 'akun_piutang_retensi',
    'akun_piutang_karyawan', 'akun_kasbon_tk',
    # [FIX] dipakai customer_dp_api.py:669 (forfeit DP):
    'akun_pendapatan_lain',
    'akun_modal_pemilik', 'akun_prive_pemilik',
}
```

#### 2. Whitelist `_ALLOWED_SETTINGS_KEYS`
**Sebelum:**
```python
    # COA Aset & Ekuitas
    'akun_rugi_pelepasan_aset',
    'akun_laba_rugi_tahun_berjalan', 'akun_laba_ditahan',
    ...
    # COA Payroll & Tenaga Kerja
    'akun_gaji', 'akun_hutang_gaji_employee',
    'akun_kasbon_employee', 'akun_piutang_karyawan',
    'akun_potongan_lain', 'akun_potongan_lain_tk', 'akun_beban_mhd',
    'akun_tk_langsung', 'akun_tk_borongan',
    'akun_kasbon_tk', 'akun_beban_bpjs_tk',
```

**Sesudah:**
```python
    # COA Aset & Ekuitas
    'akun_rugi_pelepasan_aset', 'akun_piutang_retensi',
    'akun_laba_rugi_tahun_berjalan', 'akun_laba_ditahan',
    ...
    # COA Payroll & Tenaga Kerja
    'akun_gaji', 'akun_hutang_gaji_employee',
    'akun_kasbon_employee', 'akun_piutang_karyawan',
    'akun_potongan_lain', 'akun_potongan_lain_tk', 'akun_beban_mhd',
    'akun_tk_langsung', 'akun_tk_borongan', 'akun_hutang_upah_tk',
    'akun_kasbon_tk', 'akun_beban_bpjs_tk',
```

---

### B. [`config/seed_settings.json`](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_settings.json)

**Sebelum:**
```json
    { "key": "akun_pph23",              "value": "2230012" },
    ...
    { "key": "akun_pph23_piutang",      "value": "1150017" },
    ...
    { "key": "akun_beban_mhd",          "value": "2240010" },
```

**Sesudah:**
```json
    { "key": "akun_pph23",              "value": "" },
    ...
    { "key": "akun_pph23_piutang",      "value": "" },
    ...
    { "key": "akun_beban_mhd",          "value": "" },
    { "key": "akun_hutang_upah_tk",     "value": "2240010" },
    { "key": "akun_piutang_retensi",    "value": "1130013" },
```

---

### C. [`frontend-v2/src/components/settings/AccountingSettingsTab.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/settings/AccountingSettingsTab.jsx)

**Sebelum:**
Seksi Operasional Dasar dan Seksi Upah & Tenaga Kerja Lapangan belum memiliki slot input untuk 7 key aktif.

**Sesudah:**
Ditambahkan:
1. `akun_pendapatan_lain` (`['REVENUE']`): *Pendapatan Lain-Lain (Uang Muka Hangus)*
2. `akun_rugi_pelepasan_aset` (`['EXPENSE']`): *Beban / Rugi Pelepasan Aset Tetap*
3. `inv_coa_persediaan` (`['ASSET']`): *Persediaan Barang Default (Fallback Gudang)*
4. `inv_coa_hpp` (`['EXPENSE']`): *HPP Barang Default (Fallback Gudang)*
5. `akun_hutang_bpjs_tk` (`['LIABILITY']`): *Hutang BPJS Ketenagakerjaan (Lapangan)*
6. `akun_beban_bpjs_tk` (`['EXPENSE']`): *Beban BPJS Ketenagakerjaan (Lapangan)*
7. `akun_piutang_retensi` (`['ASSET']`): *Piutang Retensi Proyek*

---

### D. [`frontend-v2/src/pages/COAPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/COAPage.jsx)

Konstanta `SETTING_LABELS` diperluas dari 25 label menjadi 54 label lengkap yang mencakup 100% key COA sistem dengan bahasa Indonesia awam yang selaras dengan antarmuka Pengaturan.

---

## 4. HASIL UJI VERIFIKASI (REGRESSION HARNESS)

Pengujian deterministik di [`tests/test_coa_settings_parity.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_coa_settings_parity.py) dan [`tests/test_settings_audit.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_settings_audit.py) berhasil 100%:
- `test_put_settings_all_active_coa_keys`: **PASSED** (Semua 9 key COA baru berhasil disimpan dan diverifikasi nilainya di DB).
- `test_put_settings_rejects_non_leaf_coa`: **PASSED** (Akun header ditolak HTTP 400).
- `test_put_settings_rejects_unknown_key`: **PASSED** (Key di luar whitelist ditolak HTTP 400).
- `test_coa_info_used_in_settings_parity`: **PASSED** (Informasi pemetaan settings di `/api/coa/{kode}/info` terdeteksi secara presisi).
- Seluruh 5 pengujian audit log di `test_settings_audit.py`: **PASSED**.

