# KEPUTUSAN ARSITEKTUR & ALUR AKUNTANSI PROYEK (KONTRAKTOR UMKM)
Tanggal Keputusan: 2026-10-09
Status: RATIFIED (Disetujui Pemilik)

---

## 1. Latar Belakang & Keputusan Strategis
Diputuskan menggunakan **Metode Langsung Sederhana (Direct Costing / Cash-Accrual Direct)**:
1. **100% Direct Costing (Beban Langsung HPP) — BUKAN WIP**:
   - Akun WIP (`1140011` maupun rencana akun baru `1140013`) **DITINGGALKAN / TIDAK DIGUNAKAN SAMA SEKALI**.
   - Tidak ada jurnal perantara atau jurnal penyesuaian WIP, baik untuk transaksi harian maupun tutup tahun buku 31 Desember.
   - Seluruh pengeluaran proyek kapan pun terjadinya langsung dibebankan ke pos HPP Proyek (`55000xx`) berdimensi Kode Proyek (`cost_center`).
2. **Pengeluaran Proyek Langsung ke HPP**:
   - Seluruh pembelian bahan langsung ke lokasi (semen, kabel, pipa, dll.), upah tukang, subkon, dan operasional proyek langsung didebet ke akun **HPP Proyek Lapangan (55000xx)** dengan menyertakan dimensi **Kode Proyek (`cost_center`)**.
   - Stok material proyek tidak dicatat sebagai persediaan mengendap di gudang (menerapkan prinsip *Ghost Movement* / *Direct Issue*).
3. **Penerimaan Termin Langsung ke Pendapatan**:
   - Seluruh penerimaan termin dari customer/klien dikreditkan langsung ke akun **Pendapatan Proyek (`4400010`)** dengan menyertakan dimensi **Kode Proyek (`cost_center`)**.
4. **Perhitungan Laba / Rugi Proyek**:
   $$\text{Laba/Rugi Proyek} = \text{Total Pendapatan Proyek} - \text{Total HPP Proyek (per Kode Proyek)}$$

---

## 2. Daftar Pendek Akun Standar Proyek (COA Reference)

| No. Akun | Nama Akun | Posisi Normal | Penggunaan Transaksi Proyek |
|---|---|---|---|
| **4400010** | Pendapatan Konstruksi / Fit-Out | Kredit | Penerimaan termin / penagihan pendapatan proyek (wajib kode proyek). |
| **5500010** | Beban Material Proyek | Debit | Pembelian semen, pasir, pipa, kabel, cat langsung ke site (wajib kode proyek). |
| **5500011** | Beban Upah Tukang Harian | Debit | Upah harian tukang di lapangan (wajib kode proyek). |
| **5500018** | Beban Upah Borongan Proyek | Debit | Upah mandor/tukang sistem borongan (wajib kode proyek). |
| **5500012** | Beban Jasa Subkontraktor | Debit | Pembayaran vendor spesialis/subkon (wajib kode proyek). |
| **5500013** | Beban Transportasi Material Proyek | Debit | Ongkos kirim / sewa armada antar bahan ke site (wajib kode proyek). |
| **5500014** | Beban Sewa Alat Proyek | Debit | Sewa scaffolding, stamper, molen, genset (wajib kode proyek). |
| **5500020** | Beban Akomodasi, Transportasi & Konsumsi Tim Proyek | Debit | Konsumsi lembur tukang, BBM lapangan (wajib kode proyek). |
| **1110010** | Bank Operasional | Debet/Kredit | Rekening bank penampung termin masuk dan pembayaran keluar. |
| **1100011** | Kas Kecil Proyek / Lapangan | Debet/Kredit | Dana tunai pegangan mandor/pengawas lapangan. |
| **1120010** | Piutang Usaha | Debet/Kredit | Digunakan jika menerbitkan Faktur Penjualan sebelum termin cair. |
| **2200010** | Hutang Usaha | Kredit/Debet | Digunakan jika membeli material dari toko material secara tempo/kredit. |

---

## 3. Peta Jalur Transaksi Uang Masuk Termin di Aplikasi Saat Ini

Uang termin dari pemilik proyek dapat dicatat melalui **3 pintu transaksi** yang tersedia:

1. **Jalur Faktur Penjualan (Sales Invoice) — Rekomendasi Resmi**:
   - Menu: **Penjualan > Faktur Penjualan** (`/sales/invoices`)
   - Kondisi: **Sudah 100% mendukung Kode Proyek** (`cost_center`).
   - Alur Jurnal Saat Terbit Faktur:
     - `Dr. 1120010 Piutang Usaha` (dengan kode proyek)
     - `Cr. 4400010 Pendapatan Konstruksi / Fit-Out` (dengan kode proyek)
   - Alur Saat Customer Membayar:
     - Menu: **Penerimaan Penjualan** (`/sales/payments`)
     - `Dr. 1110010 Bank Operasional`, `Cr. 1120010 Piutang Usaha`.
2. **Jalur Kas Masuk Langsung (Tanpa Faktur / Cash Basis)**:
   - Menu: **Kas & Bank > Kas Masuk** (`/cash-in`)
   - Kondisi: Backend sudah menerima `cost_center`, namun form baris jurnal belum menampilkan kolom dropdown proyek.
   - Jurnal: `Dr. Bank Operasional`, `Cr. 4400010 Pendapatan Konstruksi`.
3. **Jalur Jurnal Umum (JU / Memorial)**:
   - Menu: **Akuntansi > Jurnal Umum** (`/journals`)
   - Kondisi: Backend sudah mendukung, UI modal form baru memerlukan penambahan kolom pemilih proyek per baris.

---

## 4. Status Laporan Untung / Rugi Per Proyek
Aplikasi saat ini telah memiliki laporan siap pakai:
1. **Laporan Penyerapan Kas & Surplus/Defisit Proyek (REP-02)**:
   - Lokasi UI: **Laporan > Penyerapan Kas Proyek** (`/reports/project-cash-absorption`)
   - Tampilan: Tabel spreadsheet (satu baris per proyek) yang menyajikan:
     - *Plafon Kas Masuk* (Total Uang Masuk dari customer)
     - *Total Beban Incurred* (Material + Upah + Subkon + Ops)
     - *Sisa Kas Bebas / Selisih* (Surplus / Defisit Proyek)
     - *Status* (AMAN / DEFISIT)
2. **Laporan Laba Rugi Komparatif Proyek**:
   - Lokasi UI: **Laporan > Laba Rugi** tab **Laba Rugi Proyek** (`/reports/profit-loss`)
   - Tampilan: Rincian akun pendapatan vs rincian akun HPP per proyek.

---

## 5. Rencana Eksekusi Bertahap (Satu Langkah Per Sesi)
- [ ] **Langkah 1**: Tambahkan kolom pemilih proyek (`cost_center`) per baris di modal form Jurnal Umum (`JournalPage.jsx`).
- [ ] **Langkah 2**: Tambahkan validasi sentral di `validation_engine/rules.py`: Akun HPP Proyek (`55000xx`) dan Pendapatan Proyek (`44000xx`) wajib mengisi kode proyek.
- [ ] **Langkah 3**: Sinkronisasi input proyek pada modul penerimaan kas/termin dan verifikasi laporan untung-rugi per proyek.
