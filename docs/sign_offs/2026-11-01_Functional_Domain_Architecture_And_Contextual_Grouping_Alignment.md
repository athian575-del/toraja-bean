# SIGN-OFF REPORT

### [2026-11-01] - Functional Domain Architecture & Contextual Grouping Alignment

---

### 1. Alasan & Latar Belakang
1. **Pola Sentralistis (Centralized Dump Antipattern)**: 
   Navigasi sistem sebelumnya mengumpulkan seluruh laporan operasional dari berbagai departemen ke dalam satu grup raksasa terpusat (`laporan`), serta menumpuk master data rekanan, aset, COA, dan pegawai ke dalam satu grup sentral (`master`). Hal ini bertentangan dengan standar ERP industri (SAP, Oracle, PSAK) yang menghendaki *Contextual Grouping* (laporan dan master data melekat pada siklus bisnis fungsionalnya).
2. **Pencampuran Siklus Pembelian & Penjualan**: 
   Transaksi Pembelian (AP) dan Penjualan (AR) sebelumnya disatukan di bawah grup `pembelian` dengan label `"Pembelian & Penjualan"`, mengaburkan batas wewenang operasional (*Segregation of Duties*).
3. **Disparitas Data Kanonikal Navigasi**:
   Berkas `config/sidebar.json` tertinggal (snapshot 18 Oktober 2026) dan kehilangan 5 modul aktif (`SAL-04`, `SAL-05`, `SAL-DP`, `PAY-17`, `REP-13`), sementara `frontend-v2/src/data/sidebar.json` memiliki label yang tidak selaras dengan kanonikal di `module-registry.json` (`"Uang Muka Belanja"` vs `"Kas Kecil"` pada baris 198 & 683).
4. **Cacat Pemetaan Modul & Kunci Hantu (Phantom Keys)**:
   Pada `frontend-v2/src/data/menuModules.js`, terdapat 10 modul berstatus *missing/unmapped* (`PAY-13..16`, `SYS-04..05`, `INV-05`, `OPS-05`, `OPS-07`, `SAL-03`), serta 3 kunci hantu (`OPS-04A`, `REP-08`, `REP-09`) yang merujuk pada artefak masa lalu sebelum unifikasi modul.

---

### 2. Logika Sistem
1. **Doktrin Enkapsulasi Domain Fungsional ERP**:
   - **Pemisahan Domain AP vs AR**: Memecah grup `pembelian` menjadi dua grup independen: **Pembelian & Hutang** (`pembelian`) dan **Penjualan & Piutang** (`penjualan`).
   - **Contextual Reporting & Master Data Embedding**:
     * Laporan Keuangan Pokok GL (`REP-01` s/d `REP-04`, `REP-CF`, `REP-07`) dan Master COA (`OPS-04`, `OPS-05`) melekat pada domain **Keuangan & Akuntansi** (`keuangan`).
     * Laporan SDM (`PAY-05` s/d `PAY-09`), Laporan Pajak PPh 21 (`PAY-17`), dan Master Pegawai/Tukang (`PAY-10` s/d `PAY-12`) melekat pada domain **SDM & Penggajian** (`sdm`).
     * Laporan Kartu Hutang (`REP-06`), Laporan Pengadaan (`REP-12`), dan Master Vendor (`OPS-07`) melekat pada domain **Pembelian & Hutang** (`pembelian`).
     * Laporan Kartu Piutang (`REP-05`), Laporan Posisi DP (`REP-10`), dan Master Pelanggan (`OPS-01`) melekat pada domain **Penjualan & Piutang** (`penjualan`).
     * Laporan Kas Proyek (`REP-11`, `REP-13`) melekat pada domain **Konstruksi & RAB** (`rab`).
     * Laporan Kas Kecil (`BNK-08`) dan Master Rekening (`BNK-01`) melekat pada domain **Perbankan & Kas** (`perbankan`).
     * Master Aset Tetap (`AST-01`, `AST-02`) dikelompokkan ke dalam domain tersendiri **Aset Tetap** (`aset`).
2. **Depresiasi Resmi Grup Sentralistis**:
   Grup `laporan` dan `master` pada `config/groups.json` diberi status `"deprecated"`. Generator kanonikal `tools/sync_sidebar.py` secara otomatis mengecualikan grup berstatus *deprecated* saat membangun pohon navigasi, sehingga tidak ada lagi menu penampung generik yang tampil.
3. **Penyelarasan 3 Pilar Hak Akses (RBAC)**:
   - `core/permissions.py`: Menjadi jangkar penentu kunci modul backend (*actionable module keys*) melalui `get_actionable_module_keys()`.
   - `frontend-v2/src/data/menuModules.js`: Memetakan seluruh 72 modul operasional secara lengkap tanpa ada kunci yang menggantung.
   - `frontend-v2/src/layouts/Sidebar.jsx`: Menyesuaikan `groupMapping` dengan menambahkan `sales: 'penjualan'` dan `fixed_asset: 'aset'`, serta menambahkan proteksi penonaktifan modul laporan (`hiddenPrefixes.push('REP-')`).

---

### 3. Perbandingan (Old vs New)

#### A. Definisi Kelompok Menu (`config/groups.json`)
*OLD CODE (Pola sentralistis & Pembelian-Penjualan tercampur):*
```json
    {
      "id": "pembelian",
      "order": 20,
      "label": "Pembelian & Penjualan",
      "status": "active"
    },
    {
      "id": "laporan",
      "order": 80,
      "label": "Laporan",
      "status": "active"
    },
    {
      "id": "master",
      "order": 90,
      "label": "Master Data",
      "status": "active"
    }
```

*NEW CODE (Domain mandiri & grup sentralistis didepresiasi):*
```json
    {
      "id": "pembelian",
      "order": 30,
      "label": "Pembelian & Hutang",
      "status": "active"
    },
    {
      "id": "penjualan",
      "order": 40,
      "label": "Penjualan & Piutang",
      "status": "active"
    },
    {
      "id": "aset",
      "order": 75,
      "label": "Aset Tetap",
      "status": "active"
    },
    {
      "id": "laporan",
      "order": 900,
      "label": "Laporan (Deprecated)",
      "status": "deprecated"
    },
    {
      "id": "master",
      "order": 910,
      "label": "Master Data (Deprecated)",
      "status": "deprecated"
    }
```

#### B. Registrasi Modul Kanonikal (`config/module-registry.json`)
*OLD CODE (Contoh: Laporan Keuangan & SDM dibuang ke grup 'laporan'):*
```json
  "REP-01": {
    "index": "REP-01",
    "group": "laporan",
    "order": 10,
    "label": "Trial Balance"
  },
  "PAY-17": {
    "index": "PAY-17",
    "group": "laporan",
    "order": 138,
    "label": "Laporan Pajak (PPh 21)"
  }
```

*NEW CODE (Laporan melekat pada domain fungsionalnya masing-masing):*
```json
  "REP-01": {
    "index": "REP-01",
    "group": "keuangan",
    "order": 50,
    "label": "Trial Balance"
  },
  "PAY-17": {
    "index": "PAY-17",
    "group": "sdm",
    "order": 140,
    "label": "Laporan Pajak (PPh 21)"
  }
```

#### C. Pemetaan Izin Frontend (`frontend-v2/src/data/menuModules.js`)
*OLD CODE (10 kunci tidak terpetakan & 3 kunci hantu):*
```javascript
  // [ARCHIVED / REMOVED - NOT IN sidebar.json] "PAY-13": "payroll",
  "OPS-04A": "coa",
  "REP-08": "reports",
  "REP-09": "reports",
  // SAL-03, OPS-05, OPS-07, INV-05, SYS-04, SYS-05 tidak ada
```

*NEW CODE (72 modul terpetakan 100% tanpa residu):*
```javascript
  "SAL-03": "sales",     // Penerimaan Penjualan
  "OPS-05": "coa",       // Saldo Awal COA
  "OPS-07": "admin",     // Master Vendor
  "PAY-13": "payroll",   // Pembayaran Payroll
  "INV-05": "M-146",     // Master Gudang & Lokasi
  "PAY-14": "reports",   // Beban Upah & Gaji
  "PAY-15": "reports",   // Analisis TK Proyek
  "PAY-16": "reports",   // Matriks Biaya Proyek
  "SYS-05": "admin",     // Audit Skema DB
  "SYS-04": "settings",  // Pengaturan Tema
```

#### D. Penjaga Kelompok Sidebar (`frontend-v2/src/layouts/Sidebar.jsx`)
*OLD CODE:*
```javascript
const groupMapping = {
  bank: 'perbankan',
  purchase: 'pembelian',
  journal: 'keuangan',
  rab: 'rab',
  'M-146': 'inventory',
  reports: 'laporan',
  settings: 'pengaturan',
  payroll: 'sdm'
};
```

*NEW CODE:*
```javascript
const groupMapping = {
  bank: 'perbankan',
  purchase: 'pembelian',
  sales: 'penjualan',
  journal: 'keuangan',
  rab: 'rab',
  'M-146': 'inventory',
  settings: 'pengaturan',
  payroll: 'sdm',
  fixed_asset: 'aset',
};
// Di dalam getInactiveRules:
if (key === 'reports') hiddenPrefixes.push('REP-');
```

---

### 4. Bukti Verifikasi Pengujian

Seluruh pengujian dijalankan dan diverifikasi melalui harness deterministik:

1. **Uji Kontrak Navigasi & Integritas Menu (`test_sidebar_contract.py` & `test_menu_module_map.py`):**
   * `test_sidebar_matches_canonical_registry`: **PASSED** (Pohon navigasi kanonikal identik)
   * `test_visible_go_menu_routes_are_explicit_components`: **PASSED** (Semua route terdaftar di `App.jsx`)
   * `test_sidebar_module_keys_are_unique`: **PASSED** (Seluruh `idx_key` unik)
   * `test_menu_module_map_completeness`: **PASSED** (72 modul terpetakan tanpa missing/extra)
   * `test_menu_module_map_actionable_keys`: **PASSED** (Semua modul merujuk ke actionable keys)
   * **Hasil: 5 PASSED (100%)**

2. **Uji Wiring Komponen UI Penjualan (`test_ws4_customer_dp_ui_wiring.py`):**
   * **Hasil: 4 PASSED (100%)**

3. **Uji Matriks Peran & Rekonsiliasi Registry (`test_template_matrix_fix.py`, `test_registry_reconcile.py`, `test_role_templates.py`):**
   * **Hasil: 25 PASSED (100%)**

4. **Uji Kompilasi & Build Produksi Frontend V2 (`npm run build`):**
   * Prebuild: `sidebar contract is synchronized`
   * Vite Production Build: `✓ 740 modules transformed. built in 1.34s (0 errors)`

