---
name: business-document-generator
description: Generate pixel-perfect, print-ready business documents (invoices, receipts/kwitansi, payslips, meeting minutes/notulen, inspection acts/BAP, financial reports) using HTML/CSS templates compiled via WeasyPrint, Typst, or Frontend WYSIWYG. Enforces Modern ERP Screen-First Ergonomics, Draft-Stage Isolation, and Explicit Print/Export Protocols.
---

# Modern ERP Business Document & Print Generator

Panduan baku dan arsitektur perancangan dokumen cetak resmi (Kwitansi, Faktur, Berita Acara / BAP, Risalah / Notulen Rapat, Slip Gaji, dan Laporan Keuangan/Operasional) sesuai standar ERP Modern (SAP Fiori, NetSuite, Odoo).

---

> **Kontrak Wajib:** Spesifikasi di skill ini melengkapi `.agents/rules/ERP_DOMAIN_CONTRACTS.md` (`§3.4` & `§8`) dengan matriks dokumen dan templat CSS Paged Media.

## 1. ATURAN RINGKAS LIFECYCLE, SCREEN-FIRST & ANATOMI

1. **Siklus DRAFT:** Sebelum `POST`, gunakan nomor `DFT-` (mis. `DFT-KWT-2610-001`), Zero GL Impact (tanpa `write_journal()`), watermark `DRAFT OPNAME — BUKAN BUKTI SAH` / `DRAFT — USULAN`, dan bebas cetak ulang tanpa mencatat `document_print_log`. Nomor resmi (mis. `SI-2610-001`) baru dibuat saat `POST`.
2. **Screen-First Preview:** Klik cetak/kwitansi **dilarang** memaksa auto-download `.pdf`. Wajib membuka modal pratinjau WYSIWYG dengan tombol sadar: **`🖨️ Cetak ke Printer`** (`window.print()`), **`⬇️ Unduh PDF`**, dan **`✖️ Tutup`**.
3. **Anatomi 7 Bagian Dokumen:** (1) Kop & Badge Dokumen, (2) Judul Fungsional, (3) *Two-Column Party Box*, (4) Tabel Rincian rata kanan angka / rata kiri deskripsi (`page-break-inside: avoid`), (5) Kotak Terbilang (`# ... Rupiah #`) & Summary Moneter, (6) Tanda Tangan Multi-Pihak & Kotak Meterai Rp 10.000, (7) Footer timestamp & paginasi.

---

## 2. TAKSONOMI GEOMETRI KERTAS & SPESIFIKASI DOKUMEN (STANDAR PASAR INDONESIA)

| Kategori Dokumen | Skema Sumber DB | Ukuran & Orientasi Kertas | Justifikasi Ergonomis & Komponen Wajib |
|---|---|---|---|
| **Kwitansi Pelunasan Kas Masuk (Kasir)** | `payment_in_header` | **A5 Landscape** (210 x 148 mm) | **Wajib Horizontal:** Kalimat terbilang bahasa Indonesia sangat panjang sehingga butuh lebar 210mm agar tidak terlipat berantakan. Memungkinkan Kotak Nominal Tebal di kiri bawah bersanding sejajar (*side-by-side*) dengan tanda tangan di kanan bawah. 1 lembar A4 dipotong tengah menghasilkan 2 kwitansi tanpa limbah kertas. |
| **Faktur Penjualan Komersial** | `sales_invoices` | **A4 Portrait** (210 x 297 mm) / Opsi **F4 Folio** | Menampung rincian baris barang/jasa yang panjang. **Multi-Page Safety:** Header tabel berulang (`thead { display: table-header-group; }`), blok total anti-terpotong (`page-break-inside: avoid`), dan paginasi footer. Kertas alternatif Indonesia adalah F4/Folio (bukan Letter Amerika). |
| **Kwitansi Prestasi & Termin Kontraktor** | `kwitansi` (`ContractorBilling`) | **A4 Portrait** (210 x 297 mm) | Dokumen opname fisik komposit: Memuat dasar SPK, BAP opname fisik, potongan DP pro-rata, retensi 5%, PPN 11%, rekapitulasi mutasi bank resmi, dan kotak meterai Rp 10.000. |
| **Struk Kasir Retail (Point of Sale)** | `sales_invoices` (Direct Sales) | **Roll Thermal 80mm / 58mm** | Struk kasir cepat satu kolom untuk belanja tunai langsung. Terisolasi ketat dari dokumen akuntansi korporat/back-office. |
| **Berita Acara Opname Fisik (BAP)** | Dokumen Proyek / Lapangan | **A4 Portrait** (210 x 297 mm) | Persentase progres opname lapangan, checklist item pekerjaan, tanda tangan Site Manager & Konsultan Pengawas. |
| **Risalah / Notulen Rapat Proyek** | Dokumen Koordinasi | **A4 Portrait** (210 x 297 mm) | Agenda rapat, daftar hadir pihak internal & eksternal, matriks keputusan/action items & PIC target. |
| **Slip Gaji / Upah (Payslip)** | `upah_header` / `gaji_header` / `gaji_mingguan_header` | **A5 Landscape** atau **A4** | Rincian upah pokok, tunjangan, potongan PPh21, BPJS, jam lembur, dan gaji bersih (*take home pay*). |

---

## 3. MATRIKS STANDAR SISTEM LAPORAN (REPORT SUBSYSTEM MATRIX)

Menerapkan **Hukum Jumlah Kolom (Rule of Column Count)** untuk menentukan orientasi layar dan cetak:

| Kelompok Laporan | Presentasi di Layar (Screen View) | Tata Letak Cetak (Print Layout) | Alasan Ergonomis & Keterbacaan |
|---|---|---|---|
| **Laporan Keuangan Formal** (Neraca, Laba Rugi) | Konteks periode dan cabang di bagian atas; hierarki akun jelas; subtotal kelompok akun mudah dipindai (*easy to scan*). | **A4 Portrait** (210 x 297 mm) | **$\le$ 3 Kolom:** Menghindari *eye tracking fatigue* akibat jarak horizontal nama akun ke angka nominal terlalu jauh. Gunakan penekanan terukur (*restrained emphasis*) pada subtotal. |
| **Neraca Saldo (Trial Balance)** | Kode Akun, Nama Akun, Debet, Kredit dalam tabel rapi; total debet dan kredit seimbang di akhir. | **A4 Portrait** | Kolom debit dan kredit terjaga sejajar presisi dan grand total terlihat jelas di baris penutup. |
| **Buku Besar & Kartu Akun (General Ledger)** | Identitas akun & rentang tanggal jelas di atas; baris tabel memuat Tgl, No Bukti, Keterangan, Debet, Kredit, Saldo Berjalan. | **A4 Landscape** (297 x 210 mm) | **$\ge$ 6 Kolom:** Memberi ruang 297mm lapang agar teks keterangan transaksi tidak terpotong (*truncated*). Wajib header tabel berulang di tiap halaman; akun dan periode diulang di footer. |
| **Laporan Piutang & Hutang (Aging AR/AP & Kartu)** | Pisahkan identitas mitra (Customer/Vendor) dari baris faktur terbuka; tanggal jatuh tempo dan saldo mudah dibandingkan. | **A4 Landscape** | Tabel aging melebar ke samping (Current, 1-30, 31-60, 61-90, >90 hari). Indikator *overdue* wajib terbaca jelas pada cetakan monokrom. |
| **Laporan Persediaan (Kartu Stok & Mutasi)** | Identifikasi item barang, gudang/lokasi, dan periode sebelum tabel mutasi/saldo; satuan dan kuantitas menonjol. | **A4 Landscape** untuk kartu stok rincian mutasi; **A4 Portrait** untuk ringkasan nilai saldo persediaan. | Mencegah kolom kuantitas IN, OUT, dan BALANCE terhimpit. |
| **Laporan Pajak & Payroll (PPh21, Gaji)** | Tampilkan periode dan entitas di awal; kelompokkan angka per jenis pajak, kelompok pekerja, atau komponen upah. | **A4 Landscape** untuk register rincian gaji; **A4 Portrait** untuk rekapitulasi ringkasan eksekutif. | Menjaga detail karyawan dan rincian potongan BPJS/PPh21 terpisah visual dari grand total. |
| **Laporan Kas & Operasional (Arus Kas, Kasbon)** | Akun brankas, proyek, atau cabang di heading; arus kas masuk, keluar, dan saldo akhir memiliki prioritas visual tegas. | **A4 Portrait** untuk ringkasan arus kas; **A4 Landscape** untuk register transaksi kas harian. | Menjaga keterbacaan aliran kas masuk dan keluar secara beruntun. |

---

## 4. PENYELARASAN DUAL OUTPUT PATH & ERGONOMI CETAK MONOKROM

### A. Penyelarasan Dual Output Path (Browser Print vs WeasyPrint Server)
Sistem memiliki dua jalur keluaran laporan:
1. Cetak langsung dari browser (`window.print()`) di `frontend-v2`.
2. Unduh berkas PDF dari server WeasyPrint (`routes/report_pdf_api.py`).

**Standar Baku:** Keduanya wajib menggunakan *design token*, margin, tipografi, dan pemotongan halaman yang seragam (*pixel-identical*):
- Layar menampilkan area filter kontrol di atas, diikuti lembar kertas laporan di bawahnya.
- Saat tombol cetak ditekan, komponen kontrol otomatis disembunyikan (`@media print { .no-print { display: none !important; } }`).
- Parameter filter yang aktif **wajib bermutasi menjadi teks sub-header resmi dokumen** (contoh: *"Periode: 01 Okt 2026 s.d. 31 Okt 2026 | Entitas: Kantor Pusat (ID: 10000)"*).

### B. Keterbacaan Cetak Monokrom (Grayscale & Laser Printer Friendly)
Mayoritas laporan kantor dicetak menggunakan printer laser monokrom (hitam-putih):
- DILARANG HANYA mengandalkan warna merah (`text-red-600`) untuk saldo minus atau status jatuh tempo (*overdue*).
- Format akuntansi baku untuk nilai negatif/pengurang wajib menggunakan **tanda kurung**: `(Rp 15.000.000)`.
- Indikator status wajib dilengkapi batas garis (*border*) atau teks tebal (*bold*) agar kontrasnya tidak pudar saat dicetak monokrom.

---

## 5. PANDUAN TEKNIS CSS PAGED MEDIA (ANTI-ORPHAN & MULTI-PAGE)

```css
/* Aturan Geometri Kertas Portrait */
@page {
  size: A4 portrait;
  margin: 12mm 14mm 14mm 14mm;
  @bottom-right {
    content: "Halaman " counter(page) " dari " counter(pages);
    font: 7.5pt 'Helvetica Neue', Arial, sans-serif;
    color: #718096;
  }
}

/* Aturan Geometri Kertas Landscape (Buku Besar / Mutasi Stok / Register) */
@page landscape-report {
  size: A4 landscape;
  margin: 10mm 12mm 12mm 12mm;
  @bottom-right {
    content: "Halaman " counter(page) " dari " counter(pages);
    font: 7.5pt 'Helvetica Neue', Arial, sans-serif;
    color: #718096;
  }
}

/* Proteksi Tabel Multi-Halaman */
table.data-table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  display: table-header-group; /* Otomatis berulang di halaman lanjutan */
}

tr {
  page-break-inside: avoid; /* Mencegah baris terbelah dua di tengah teks */
}

/* Proteksi Blok Total & Tanda Tangan */
.summary-container,
.sign-section {
  page-break-inside: avoid; /* Mencegah tanda tangan terlempar sendirian ke halaman baru */
}

/* Format Angka Monokrom Akuntansi */
.money-negative {
  font-family: monospace;
  font-weight: 700;
}
.money-negative::before {
  content: "(";
}
.money-negative::after {
  content: ")";
}

/* Watermark Pengaman DRAFT */
.watermark-draft {
  position: fixed;
  inset: 40% 0 auto;
  text-align: center;
  transform: rotate(-25deg);
  color: rgba(220, 38, 38, 0.12);
  font-size: 52pt;
  font-weight: 800;
  letter-spacing: 4px;
  z-index: -1;
}
```
