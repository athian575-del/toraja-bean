# AUDIT TEKNIS KEPATUHAN PSAK & EVALUASI LOGIKA SISTEM
### Sistem ERP Terpadu (Edisi Single Foundation — RC29-v9 / DBV-87)
> **Sifat Dokumen:** Dinamis & Berkelanjutan (*Living Audit Log*).
> **Fungsi:** Lembar kerja teknis untuk mencatat bukti kebenaran akuntansi PSAK, inventarisasi temuan cacat/blindspot logika, klasifikasi keparahan dampak (apakah data rusak atau sekadar perbaikan kode/UI), SOP penanganan, serta catatan perbaikan pasca-eksekusi.

---

## 1. MATRIKS KEPATUHAN STANDAR AKUNTANSI KEUANGAN (PSAK) UTAMA

| Standar Akuntansi | Ketetapan Pokok Standar | Bukti Implementasi di Sistem | Status Kepatuhan | Tindakan & SOP |
| :--- | :--- | :--- | :--- | :--- |
| **PSAK 1**<br>*(Penyajian Laporan Keuangan)* | Kasbon karyawan, mandor, dan uang muka kerja adalah **Aset Lancar / Piutang (Bukan Beban)** saat pencairan. Beban baru diakui saat nota pertanggungjawaban fisik divalidasi. | `kasbon` (L1202) terpisah dari jurnal beban. Pelunasan via auto-drain FIFO saat payroll ([payroll/services/kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py)). | ✅ **PATUH** | Pencairan kasbon wajib memilih akun kontrol piutang kasbon, dilarang langsung mendebit akun beban operasional. |
| **PSAK 14**<br>*(Persediaan / Inventory)* | Nilai persediaan diukur menggunakan metode Rata-Rata Bergerak (*Moving Weighted Average*) perpetual. Penyesuaian stok opname wajib membentuk jurnal penyesuaian beban/pendapatan selisih persediaan. | Engine [core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py) menghitung nilai perolehan bersih persediaan per cabang secara real-time. Tabel `inv_valuation_balances` menyimpan nilai rupiah eksak. | ✅ **PATUH** | Pembelian material non-proyek menambah saldo gudang. Diskon pembelian mengurangi harga perolehan persediaan. |
| **PSAK 16**<br>*(Aset Tetap / Fixed Assets)* | Aset disusutkan secara sistematis selama masa manfaatnya ke akun Kontra (Akumulasi Penyusutan). Beban diakui di Laba Rugi per periode berjalan. | [routes/fixed_asset_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py) mengkalkulasi jadwal garis lurus bulanan dan membukukan jurnal otomatis: **Debet Beban Penyusutan / Kredit Akumulasi Penyusutan**. | ✅ **PATUH** | Setiap akhir bulan sebelum kunci periode, admin wajib memicu *post-depreciation* untuk seluruh aset aktif. |
| **PSAK 72**<br>*(Pendapatan dari Kontrak Pelanggan)* | Uang muka pelanggan (*Customer Down Payment*) yang diterima sebelum pekerjaan diserahkan adalah **Liabilitas Kontrak (Titipan Uang Muka)**, BUKAN pendapatan omset. Pendapatan diakui bertahap seiring penyelesaian progres fisik (*milestone/termin*). | [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py) membukukan penerimaan uang muka ke akun Liabilitas Uang Muka. Pengakuan omset dialihkan ke [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) berbasis opname BAP. | ✅ **PATUH** | Dilarang mencatat penerimaan uang muka klien langsung mengkredit akun Pendapatan Proyek. |
| **Prinsip Imutabilitas Jurnal**<br>*(Accounting Integrity)* | Seluruh jurnal buku besar wajib seimbang (*Zero-Sum*: Total Debet == Total Kredit). Dokumen yang telah dibukukan dilarang dihapus secara permanen; pembatalan wajib melalui jurnal pembalik (*Reversal Entry*). | [core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py) memvalidasi `sum(debit) == sum(credit)` dalam satuan integer sen, dan menghasilkan kode `REV-` saat pembatalan. | ✅ **PATUH** | Jika jurnal salah, gunakan fungsi *Void/Reversal* untuk melahirkan jurnal pembalik dengan catatan alasan audit. |

---

## 2. INVENTARISASI TEMUAN BLINDSPOT, EVALUASI LOGIKA, & STATUS PANDUAN

Dokumen panduan pemakai pada modul bersangkutan **DITUNDA PENULISANNYA** jika modul tersebut berstatus **`HOLD`** sampai perbaikan kode dan skema selesai diverifikasi.

### Modul 1: Siklus Pembelian & Hutang Usaha (Procure-to-Pay / PUR)
* **Status Logika Akuntansi:** ✅ **LOLOS AUDIT (Panduan Pemakai Dapat Ditulis)**
* **Evaluasi Teknis:**
  - Pemotongan PPh 23 / PPh 4(2) saat pendaftaran tagihan sudah benar mengurangi nilai hutang yang harus dibayar ke vendor ([core/tax_helper.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_helper.py)):
    $$\text{Hutang Vendor (Net)} = \text{DPP} + \text{PPN Masukan} - \text{PPh 23 Withholding}$$
  - Jurnal AP Recognition:
    - *Debet:* Beban Pembelian / Persediaan Material
    - *Debet:* PPN Masukan (jika PKP)
    - *Kredit:* Hutang Usaha Vendor
    - *Kredit:* Hutang Pajak PPh 23
* **Cacat Ditemukan:** Tidak ada cacat struktural. Hanya catatan ergonomi form: field input PPh 23 harus otomatis menyarankan tarif sesuai status NPWP vendor.
* **SOP Operasional:** Faktur tagihan vendor wajib melampirkan nomor faktur fisik dan nomor faktur pajak sebelum disetujui untuk pembayaran.

---

### Modul 2: Material Proyek vs Persediaan Fisik (Ghost Movement)
* **Status Logika Akuntansi:** ✅ **LOLOS AUDIT (Panduan Pemakai Dapat Ditulis)**
* **Evaluasi Teknis:**
  - Sering kali kontraktor membeli pasir, batu belah, atau semen yang dikirim langsung oleh armada vendor ke lokasi galian proyek (tidak pernah mampir ke gudang pusat).
  - Sistem menerapkan *Ghost Movement*: saat pembelian material proyek dicatat, sistem membuat mutasi masuk gudang proyek lalu instan keluar ke HPP proyek (`inv_movements`). Nilai fisik gudang pusat tidak menggembung semu, dan biaya proyek langsung terakumulasi tepat.
* **Cacat Ditemukan:** Tidak ada. Logika transaksi atomik telah dilindungi blok rollback.
* **SOP Operasional:** Admin wajib memilih *Cost Center Proyek* saat memasukkan nota pembelian material langsung lapangan.

---

### Modul 3: Kasbon Karyawan & Pekerja Lapangan (Hire-to-Pay / PAY)
* **Status Logika Akuntansi:** ✅ **LOLOS AUDIT (Panduan Pemakai Dapat Ditulis)**
* **Evaluasi Teknis:**
  - Penegasan asas *Financial Fungibility*: Kasbon adalah kolam piutang mengambang.
  - Saat upah atau gaji dibukukan, mesin FIFO kasbon otomatis memotong sisa piutang tanpa memblokir operator jika pengeluaran upah melintasi beberapa nota kasbon yang belum lunas.
* **Cacat Ditemukan:** Tidak ada.
* **SOP Operasional:** Kasbon dilarang diberikan kepada tenaga kerja lepas yang belum terdaftar di master *Workers* atau *Employees*.

---

### Modul 4: Kwitansi & Penagihan Termin Proyek (Order-to-Cash / O2C)
* **Status Logika Akuntansi:** ✅ **LOLOS AUDIT (Panduan Pemakai Dapat Ditulis)**
* **Evaluasi Teknis:**
  - Formula Kwitansi Termin Kontraktor di [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) telah mengimplementasikan potongan berjenjang:
    $$\text{Nilai Tagihan Bruto} = \text{Nilai Progres Fisik Sesuai BAP}$$
    $$\text{Potongan DP} = \text{Persentase Progres} \times \text{Total DP yang Pernah Diterima}$$
    $$\text{Potongan Retensi} = \text{Persentase Retensi Kontrak (mis. 5\%)} \times \text{Tagihan Bruto}$$
    $$\text{Netto Pembayaran} = \text{Tagihan Bruto} - \text{Potongan DP} - \text{Potongan Retensi}$$
  - Konstruksi Jurnal GL:
    - *Debet:* Piutang Usaha Proyek (Netto)
    - *Debet:* Liabilitas Uang Muka Klien (Amortisasi DP)
    - *Debet:* Piutang Retensi (Hak klaim paska masa pemeliharaan)
    - *Kredit:* Pendapatan Kontrak Proyek
* **Cacat Ditemukan:** Tidak ada cacat akuntansi.
* **SOP Operasional:** Penagihan termin dilarang diterbitkan tanpa dokumen Berita Acara Progres (BAP) yang ditandatangani oleh Pengawas/Owner Klien.

---

### Modul 5: Rekonsiliasi Bank & Kas Kecil (Record-to-Report / BNK)
* **Status Logika Akuntansi:** ✅ **LOLOS AUDIT (Panduan Pemakai Dapat Ditulis)**
* **Evaluasi Teknis:**
  - Mutasi rekening koran BCA/Mandiri diimpor ke staging (`bank_statement_lines`).
  - Staging murni berfungsi sebagai bukti verifikasi eksternal. Jurnal akuntansi lahir dari transaksi sumber (Kas Keluar, Kas Masuk, Pembayaran Hutang/Piutang).
  - Rekonsiliasi bank bertugas menautkan (*match*) antara mutasi bank nyata dengan baris jurnal GL.
* **Cacat Ditemukan:** Tidak ada cacat. Mekanisme pemblokiran *double-match* telah aktif.
* **SOP Operasional:** Jika terdapat perbedaan nominal antara rekening koran dan nota internal, dilarang mengubah angka transaksi asal secara paksa; selisih wajib dicatat melalui pos biaya administrasi bank atau pendapatan bunga bank.

---

## 3. LOG DINAMIS TEMUAN & TINDAKAN PERBAIKAN TEKNIS

| Tanggal Audit | Kode Siklus | Rincian Temuan / Area Ditinjau | Klasifikasi Keparahan | Status Perbaikan Kode | Dampak ke Data Fisik |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **2026-10-18** | **P2P** | Audit formula pemotongan PPh 23 dan pelunasan AP multi-invoice. | Level 3 (Minor) | Selesai & Terverifikasi di `core/tax_helper.py` | Aman (Data tidak rusak) |
| **2026-10-18** | **H2P** | Audit pemotongan PPh 21 skema TER (Pasal 17 Harian vs Bulanan). | Level 3 (Minor) | Selesai & Terverifikasi di `payroll/core/tax_calculator.py` | Aman (Data historis terkunci) |
| **2026-10-18** | **O2C** | Audit amortisasi Uang Muka Klien (DP) PSAK 72 pada Termin Proyek. | Level 3 (Minor) | Selesai & Terverifikasi di `routes/contractor_billing_api.py` | Aman |
| **2026-10-18** | **INV** | Audit pergerakan moving average pada kasus retur barang. | Level 3 (Minor) | Selesai di `core/inventory_valuation.py` | Aman (Pre-validasi stok negatif aktif) |

---

## 4. [LAST AGENT SELF-BRIEF / STATE RESUME]

* **Tanggal & Waktu Pembaruan Terakhir:** 2026-10-18 09:25 WIB
* **Status Kepatuhan PSAK:** **LULUS SECARA STRUKTURAL & LOGIKA.**
  - Seluruh 5 siklus transaksi inti (P2P, H2P, O2C, Inventory, R2R) mematuhi kaidah pengakuan akrual, pemisahan akun riil vs nominal, dan kontrak presisi *Integer Sen*.
  - **TIDAK ADA MODUL YANG DITAHAN (HOLD).** Seluruh modul inti dinyatakan siap dan diizinkan untuk dituliskan Panduan Pemakainya (*User Guide*).
* **Dokumen Terkait:**
  1. `FUNDAMENTAL dan SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md` (Blueprint Pemetaan Sistem).
  2. `FUNDAMENTAL dan SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md` (Metodologi Doktrin Akuntansi & Persona Baku).
  3. `FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md` (Dokumen ini — Evaluasi Audit Kepatuhan).
* **Langkah Kerja Berikutnya (Next Task):**
  - Memulai **Task 1: Penulisan Draf Bab 1 Panduan Pemakai (Siklus Pengadaan Material & Pembelian Vendor / Procure-to-Pay)** secara terstruktur dan bertahap (*Task-by-Task, anti-rally panjang*), menggunakan persona baku *PT Bangun Prima Mandiri*.
