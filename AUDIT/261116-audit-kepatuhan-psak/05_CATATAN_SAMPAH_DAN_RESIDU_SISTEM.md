# CATATAN PEMISAHAN: SAMPAH PERMANEN, DOMAIN TERPISAH F&B, DAN CATATAN AKHIR FITUR BELUM LENGKAP
**Tanggal Penyusunan:** 16 November 2026  
**Versi Sistem:** RC29-v9 / DBV-87 (Single Foundation)  
**Prinsip Arsitektur:**
1. **Sampah Permanen** → dihapus total dari seed, manifest, UI, dan whitelist API.
2. **Fitur F&B / Resto** → dipisahkan tegas sebagai domain tersendiri; **POS F&B dilarang dipaksa memakai modul POS Retail (`direct_sales_api.py`)**.
3. **Fitur Belum Lengkap** → dicatat sebagai **Catatan Akhir** untuk ditinjau & diselesaikan pada sesi/chat terpisah setelah pembersihan sampah dan pemisahan F&B tuntas.

---

## BAGIAN 1 — 🗑️ SAMPAH PERMANEN (5 KUNCI WARISAN USANG — SUDAH BERSIH TOTAL)

Kelima kunci ini murni residu peninggalan lama yang sudah tergantikan atau sengaja dikunci mati oleh kontrak sistem.

| No | Key Sampah | Alasan Dihapus Permanen | Status Pembersihan |
|---|---|---|---|
| 1 | `modul_invoice_aktif` | Digantikan penuh oleh `module_registry` (`sales`, `purchase`) + `require_module` ([core/auth.py:233-265](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py#L233-L265)). | ✅ Dihapus dari [seed_settings.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_settings.json), [seed_manifest.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_manifest.json), dan `_ALLOWED_SETTINGS_KEYS` ([routes/settings_api.py:69-118](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L69-L118)). |
| 2 | `modul_po_aktif` | Digantikan penuh oleh `module_registry` (`purchase`). | ✅ Dihapus dari [seed_settings.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_settings.json), [seed_manifest.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_manifest.json), dan `_ALLOWED_SETTINGS_KEYS` ([routes/settings_api.py:69-118](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L69-L118)). |
| 3 | `modul_aset_aktif` | Digantikan penuh oleh `module_registry` (`fixed_asset`). | ✅ Dihapus dari [seed_settings.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_settings.json), [seed_manifest.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_manifest.json), dan `_ALLOWED_SETTINGS_KEYS` ([routes/settings_api.py:69-118](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L69-L118)). |
| 4 | `inv_enabled` | Digantikan penuh oleh `module_registry` (`M-146`). | ✅ Dihapus dari [seed_settings.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_settings.json) dan `_ALLOWED_SETTINGS_KEYS` ([routes/settings_api.py:69-118](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L69-L118)). |
| 5 | `inv_allow_negative` | Stok minus dikunci mati oleh engine valuasi Moving Weighted Average PSAK 14 ([core/inventory_valuation.py:960-1022](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L960-L1022), [routes/inventory_api.py:1234-1239](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1234-L1239)). | ✅ Dihapus dari [seed_settings.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_settings.json) dan `_ALLOWED_SETTINGS_KEYS` ([routes/settings_api.py:69-118](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L69-L118)). *(Tes regresi di [tests/test_no_negative_inventory.py:151-164](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_no_negative_inventory.py#L151-L164) dipertahankan untuk memastikan baris warisan DB lama tetap ditolak).* |

---

## BAGIAN 2 — 🍽️ DOMAIN TERPISAH: F&B / RESTO (DIPISAHKAN DARI POS RETAIL)

POS F&B **tidak boleh** digabung atau dipaksa masuk ke POS Dagangan Retail ([routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py) & [DirectSalesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DirectSalesPage.jsx)) karena perbedaan fundamental:
1. **Perlakuan Pajak Berbeda:** POS Retail saat ini hanya memproses `PPN` (menambah tagihan ke `akun_ppn_keluaran`) dan selain `PPN` diperlakukan sebagai pemotongan `PPh` yang **mengurangi** total tagihan ([direct_sales_api.py:335-359](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L335-L359)). Sementara POS F&B membutuhkan pajak daerah `PB1` dan `Service Charge` yang **menambah** tagihan pelanggan dan dikreditkan ke akun kewajiban masing-masing (non-PKP).
2. **Perlakuan Stok & Operasional Berbeda:** POS Retail memotong stok barang jadi 1:1 (`FISIK`), sedangkan POS F&B membutuhkan konsep menu/resep (BOM), meja/order, dan *service charge*.

### Status Elemen F&B yang Dipisahkan dari Modul Umum/Retail:
| Elemen F&B | Lokasi Sebelumnya | Status Pemisahan Saat Ini |
|---|---|---|
| `pajak_resto_aktif` | [seed_settings.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_settings.json), [seed_manifest.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_manifest.json), [settings_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L69-L118) | ✅ Dikeluarkan dari `seed_settings.json`, `seed_manifest.json`, dan `_ALLOWED_SETTINGS_KEYS`. |
| `akun_pajak_resto` | [AccountingSettingsTab.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/settings/AccountingSettingsTab.jsx), [settings_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L25-L118) | ✅ Dikeluarkan dari UI Settings umum (`AccountingSettingsTab.jsx`), `_COA_KEYS`, dan `_ALLOWED_SETTINGS_KEYS`. |
| `akun_service_charge` | [AccountingSettingsTab.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/settings/AccountingSettingsTab.jsx), [settings_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L25-L118) | ✅ Dikeluarkan dari UI Settings umum (`AccountingSettingsTab.jsx`), `_COA_KEYS`, dan `_ALLOWED_SETTINGS_KEYS`. |
| `PB1` & `PB1-10` (Master Pajak) | [seed_tax.json:18-31](file:///c:/Users/athia/Documents/00CEPLOK%201/config/seed_tax.json#L18-L31), [core/tax_policy.py:141,235](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py#L141) | ℹ️ Terdaftar sebagai *seed* jenis/tarif master pajak `PB1`, **belum terhubung ke POS Retail** dan jangan digunakan pada `direct_sales_api.py`. Disiapkan hanya bila modul POS F&B mandiri dibangun terpisah. |

---

## BAGIAN 3 — 📝 CATATAN AKHIR: FITUR BELUM LENGKAP (AGENDA CHAT BARU)

Item di bawah ini **bukan sampah** dan **bukan F&B**. Fitur sudah aktif di Settings & Laporan, namun belum tuntas di mesin Tutup Buku Tahunan — dicatat sebagai agenda pengecekan di chat baru:

1. **Tutup Buku Tahunan Entitas Perorangan (`entity_legal_type == 'PRIBADI'`, SAK EMKM Bab 3):**
   - **Sudah Berjalan:**
     - Pilihan `BADAN` / `PRIBADI` & input `akun_modal_pemilik` / `akun_prive_pemilik` di [AccountingSettingsTab.jsx:240-270,581-593](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/settings/AccountingSettingsTab.jsx#L240-L270).
     - Validasi ketat akun Ekuitas Kredit (`akun_modal_pemilik`) dan Ekuitas Kontra (`akun_prive_pemilik`) di [routes/settings_api.py:328-340,520-540](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L328-L340).
     - Perhitungan omzet bebas PPh Rp 500 juta untuk `PRIBADI` di [routes/reports_api.py:190-199](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L190-L199).
   - **Yang Belum Lengkap (Target Pengecekan Chat Baru):**
     - Di [routes/annual_closing_routes.py:37-56,524-563](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L37-L56), jurnal penutup Tahap 2 masih selalu menuntut & menutup ke `akun_laba_ditahan` tanpa percabangan untuk `entity_legal_type == 'PRIBADI'` (penutupan laba/rugi ke `akun_modal_pemilik` dan penutupan saldo `akun_prive_pemilik` ke `akun_modal_pemilik`).
