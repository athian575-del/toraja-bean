# OUTLINE — MANUAL BOOK PENGGUNA (USER MANUAL)
### coffee.co GL (Lima Telor Ceplok — Comfort Lunch) | RC29-v7
*Disusun: 2026-09-18 | Sumber kebenaran menu: config/sidebar.json (diverifikasi otomatis oleh tests/test_menu_module_map.py)*

> **Status dokumen**: OUTLINE (Fase 0). Struktur bab mengikuti menu sidebar RESMI
> aplikasi, bukan dokumen lama. Setiap bab mengikuti format TEMPLATE_PANDUAN.md.
> Bab yang memerlukan tangkapan layar ditandai `📷 [PERLU SCREENSHOT]`.

---

## BAGIAN 1 — MEMULAI
1. **Pengenalan Aplikasi** — apa itu coffee.co GL, prinsip "Pencegahan Kesalahan Input"
2. **Instalasi & Menjalankan Aplikasi** (main.exe, node identitas, pertama kali) 📷
3. **Login, Peran Pengguna & Hak Akses** 📷
4. **Pengaturan Awal** — Profil perusahaan (FIN-08), Cabang/Lokasi (SYS-03), Dasar Pajak (TAX-01)

## BAGIAN 2 — DASBOR & NAVIGASI
5. **Dasbor (FIN-01)** 📷
6. **Cara Baca Kode Modul & Nomor Dokumen** (maksud `FIN-02`, `BSL-YYMM-001`, dll.)

## BAGIAN 3 — PERBANKAN & KAS (BNK)
7. Master Rekening Bank (BNK-01) 📷
8. Import Mutasi Bank (BNK-02) 📷
9. Review Staging & Posting (BNK-03) 📷
10. Rekonsiliasi Bank (BNK-07) 📷
11. Kas Masuk (BNK-04) & Kas Keluar (BNK-05) 📷
12. Kas Kecil (BNK-06) — dual control, funding voucher, slip pengeluaran 📷
13. Laporan Kas Kecil (BNK-08)

## BAGIAN 4 — PEMBELIAN & PENJUALAN (PUR/OPS)
14. Purchase Orders (PUR-05) — termasuk pencocokan invoice PO (fitur terbaru) 📷
15. Tagihan Pembelian (PUR-02) & Pembayaran Hutang (PUR-04) 📷
16. Penjualan (OPS-02) — invoice, kuitansi resmi, DP pelanggan, void 📷

## BAGIAN 5 — AKUNTANSI (FIN)
17. Jurnal Umum (FIN-02) — double entry, wajib sub-ledger, reversal `REV-` 📷
18. Riwayat & Audit Trail (FIN-03) 📷
19. Saldo Awal & Koreksi (FIN-04) — dipakai sekali saat go-live 📷
20. Import/Export (FIN-05) & Struktur Database (FIN-06)
21. Tutup Buku & Periode (FIN-09) — period lock 📷

## BAGIAN 6 — MASTER DATA (OPS/PAY/AST/INV)
22. Master Data Terpadu (OPS-01) — proyek, vendor, customer, identitas 📷
23. Master COA (OPS-04) + Export/Import COA (OPS-04A) 📷
24. Master Karyawan (PAY-10), Tukang (PAY-11), Grup & Mandor (PAY-12) 📷
25. Daftar Aset (AST-01) & Kategori Aset (AST-02) — penyusutan 📷
26. Master Item (INV-01), Kategori & Lokasi (INV-02) 📷

## BAGIAN 7 — PERSEDIAAN (INV)
27. Mutasi Barang (INV-03) & Stock Opname (INV-04) 📷

## BAGIAN 8 — PENGGAJIAN (PAY)
28. Upah Lapangan (PAY-01) — pemotongan kasbon otomatis 📷
29. Gaji Kantor (PAY-02) & Gaji Mingguan (PAY-03) 📷
30. Kasbon (PAY-04) — siklus pinjam-lunas FIFO 📷

## BAGIAN 9 — ANGGARAN PROYEK (RAB)
31. Estimasi RAB (RAB-01) 📷

## BAGIAN 10 — LAPORAN (REP)
32. Trial Balance (REP-01), Laba Rugi (REP-02), Neraca (REP-03) 📷
33. Buku Besar (REP-04), Kartu Piutang (REP-05), Kartu Hutang (REP-06) 📷
34. Rekap Pajak (REP-07), Nilai Persediaan (REP-08), Kartu Stok Gudang (REP-09) 📷
35. Laporan Payroll — Per Grup (PAY-05), Per Proyek (PAY-06), Histori Individu (PAY-07), Outstanding Kasbon (PAY-08), Biaya TK (PAY-09) 📷

## BAGIAN 11 — PERAWATAN & TROUBLESHOOT UNTUK USER
36. Backup Database (SYS-01) & Audit Skema DB (SYS-02) 📷
37. Panduan Bawaan Aplikasi (FIN-07) — kamus COA & materi (folder PANDUAN)
38. Masalah Umum & Solusi (FAQ) — lupa password (superadmin), data tidak muncul, dll.

## LAMPIRAN
- L1. Glosarium istilah awam (AWAMPEDIA)
- L2. Matriks cepat: "Saya ingin ___, harus masuk menu mana?"

---

### FORMAT TIAP BAB (mengikuti PANDUAN/TEMPLATE_PANDUAN.md)
1. Lokasi Modul & Akses Menu (nama menu persis sesuai sidebar.json)
2. Prinsip Dasar & Mengapa Penting (bahasa awam, blok [!IMPORTANT] untuk aturan kritis)
3. Alur Langkah Kerja (numbered steps, `📷` di setiap langkah kunci)
4. Logika di Balik Layar (tanpa kode)
5. Matriks Pengambilan Keputusan (tabel kondisi lapangan → pilihan di sistem)

### TEMUAN DRIFT DOKUMENTASI (perlu koreksi saat penulisan penuh)

> **ATURAN DASAR (doctrine)**: Dokumen lama di `docs/` & `PANDUAN/` **boleh dibaca
> sebagai petunjuk arah, dilarang dipercaya utuh sebagai BENAR** — semuanya belum
> ter-update. Setiap fakta wajib diverifikasi ulang ke kode sebelum masuk buku.
> Hierarki kebenaran: kode > migrations/runner.py > sidebar.json > tests > dokumen lama.

| Dokumen lama | Klaim | Kondisi aktual (sidebar.json) |
|---|---|---|
| BUKU_PANDUAN_UTAMA.md | Saldo Awal = FIN-02, Jurnal Umum = FIN-03 | Jurnal Umum = **FIN-02**, Riwayat = FIN-03, Saldo Awal = **FIN-04** |
| BUKU_PANDUAN_UTAMA.md | "Penggajian ▸ Gaji Karyawan Tetap (PAY-03)" | PAY-03 = **Gaji Mingguan**; Gaji Kantor = PAY-02 |
| BUKU_PANDUAN_UTAMA.md | Versi RC24-v78 era | Saat ini RC29-v7 / DBV-84 |
| PANDUAN_JURNAL_UMUM_FIN_02.md | Lokasi menu "Buku Besar ▸ Jurnal Umum" | Nama grup sidebar perlu dicek langsung di UI ⚠️ (judul grup tidak terekam di sidebar.json) |
| Dokumen/nama file "kasbon FIFO" | Pelunasan kasbon memakai FIFO | `payroll/core/kasbon_fifo.py` DEPRECATED sejak DBV-54; pelunasan bersifat **fungible** (saldo gabungan) — bukti test `test_kasbon_settlement_and_fungible_balance` |
