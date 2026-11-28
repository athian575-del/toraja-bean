# Architecture Decision Record (ADR): Offline Branch Integration

## 1. Konteks dan Latar Belakang
Sistem COFFEE AUDIT 2 beroperasi menggunakan arsitektur *Offline-First* tersentralisasi, di mana Cabang (Branch) memiliki database fisik SQLite yang terpisah dari Pusat (HQ). Sinkronisasi dilakukan secara asinkron. Arsitektur ini menuntut disiplin tingkat tinggi untuk menghindari inkonsistensi data, *Race Conditions*, dan *Split-Brain Problem*.

ADR ini merekam kesepakatan final mengenai batasan wewenang Cabang dan bagaimana Pusat menangani sinkronisasi data lintas-node.

## 2. Keputusan Arsitektural Utama (The Golden Rules)

### A. Aliran Data Forward-Only (Maju Terus)
*   **Masalah:** Sistem sinkronisasi dua arah (*bi-directional sync*) pada dokumen yang sama memicu konflik jika kedua belah pihak melakukan modifikasi bersamaan.
*   **Keputusan:** Cabang hanya bertindak sebagai kolektor *Transaksi Berjalan* (Pemasukan, Pengeluaran fisik, Penerimaan Barang).
*   **Larangan Mutlak:** Cabang **dilarang** mengedit/menghapus transaksi historis yang sudah di-sync (`is_synced = 1`). Segala bentuk koreksi (misal: Retur, Batal) **harus** melalui "Dokumen Baru" atau dieksekusi oleh Pusat.

### B. Penyelesaian Hutang (AP Ghosting) & Status Lunas
*   **Konteks:** Tagihan vendor (AP) yang dicatat di Cabang seringkali dibayar langsung oleh Pusat (bisa dengan nominal yang lebih atau kurang karena potongan).
*   **Mekanisme Status:** Tabel `purchase_invoices` menggunakan kolom `status` (misal: `OUTSTANDING`, `PAID`) yang berubah secara otomatis berdasarkan alokasi dari `payment_out_header`.
*   **Resolusi:** Saat Pusat mengeksekusi pelunasan, Pusat bertindak sebagai *Source of Truth*. Pusat mengirimkan payload "Penyelesaian" kembali ke Cabang (Sinkronisasi turun) yang berisi jurnal pembayaran. Ini akan mengubah `status` invoice di layar Cabang menjadi `PAID`, sehingga hutang menggantung otomatis hilang.

### C. Asimetri Jurnal & Kas Kecil (Tanpa Akun Bank)
*   **Konteks:** Database Cabang sengaja dikosongkan dari tabel rahasia perbankan (`bank_statements` dll).
*   **Masalah:** Bagaimana mencatat uang masuk untuk Top-Up Kas Kecil tanpa akun Bank?
*   **Keputusan:** Menggunakan mekanisme Akun Perantara (Clearing) yaitu **Rekening Koran (R/K) Pusat**. 
    - Jurnal Cabang (Saat Top-Up): `Debit: Kas Kecil`, `Kredit: R/K Pusat`
    - Jurnal Pusat (Saat Transfer): `Debit: R/K Cabang`, `Kredit: Bank Pusat`
    - Secara konsolidasi, kedua akun ini saling menghilangkan (Nol). Cabang dilarang memiliki akun "Bank".

### D. Penanganan Retur (Sistem Sinyal / Semaphore)
*   **Konteks:** Cabang menemukan barang cacat pada transaksi yang sudah terkunci (sudah *Sync* minggu lalu).
*   **Solusi `link_01`:** Sistem menggunakan kolom bebas `link_01` sebagai sistem *flagging* lintas node.
    - Cabang menginput "Form Retur" yang memicu update `link_01` pada transaksi aslinya menjadi (misalnya): `RETUR_PENDING:ID_RETUR`.
    - Karena `link_01` terpisah murni dari kolom `status` pembayaran, perubahan ini sangat aman.
    - Pusat menerima sinyal ini saat *Sync*, lalu menahan pembayaran ke vendor sambil menunggu fisik barang retur tiba dari cabang. Setelah fisik tiba, Pusat memproses Jurnal Retur yang sesungguhnya.

### E. Otoritas Tunggal Master Data (Master Data Drift)
*   **Konteks:** Penciptaan entitas master (Vendor, Customer, COA) oleh Cabang secara offline berisiko menciptakan duplikasi (misal: "CV Maju" vs "CV. Maju").
*   **Keputusan:** Akses *Create/Update/Delete* (CUD) untuk Data Master **dikunci mutlak** di Cabang. Jika cabang membutuhkan vendor baru, mereka wajib melapor ke Pusat. Pusat akan mengirimkan *Update Payload* ke Cabang. Ini mengorbankan kecepatan demi integritas data absolut.

---
**Tanggal Disetujui:** 2026-07-07
**Oleh:** CFO / CIO Arsitektur COFFEE AUDIT 2
