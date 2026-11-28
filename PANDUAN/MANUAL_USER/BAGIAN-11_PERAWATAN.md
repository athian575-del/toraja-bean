# MANUAL BOOK PENGGUNA — BAGIAN 11: PERAWATAN & TROUBLESHOOT (SYS/FIN)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/misc_api.py`, `routes/admin_routes.py` (20 EP), `routes/import_routes.py` (13 EP), `routes/annual_closing_routes.py` (7 EP), halaman `ImportExportPage/DbStructPage` + alat recovery `tools/superadmin.py` + test `test_tutup_buku_ui_auth.py`.*

---

## BAB 36 — BACKUP (SYS-01), AUDIT SKEMA (SYS-02), IMPORT/EXPORT (FIN-05), STRUKTUR DB (FIN-06)

### 1. Lokasi Modul
* **SYS-01 Backup Database**, **SYS-02 Audit Skema DB** — di Control Panel (admin)
* **FIN-05 Import/Export** (`ImportExportPage.jsx` — judul: *Import / Export Alat Data*), **FIN-06 Struktur Database** (`DbStructPage.jsx`) 📷

### 2. Prinsip Dasar & Langkah 📷
* **Backup**: unduh salinan database terenkripsi (`.db`). **Lakukan sebelum input
  data besar atau update aplikasi.** Simpan salinan di luar komputer (flashdisk/cloud).
  * ⚠️ Catatan kejujuran: ada indikasi teknis pada fitur ini (lihat BUG_FOUND.md
    BUG-01..03) — sementara ini disarankan backup dilakukan saat tidak ada yang
    sedang menginput transaksi.
* **Audit Skema DB**: baca status struktur database vs blueprint resmi; unduh
  hasil audit (read-only). **Terapkan patch hanya dengan arahan** (endpoint apply-patch khusus admin).
* **Import/Export (FIN-05)**: ekspor data master & transaksi ke Excel; impor dengan
  template resmi. Import sync offline khusus perangkat sinkronisasi (wajib user berizin `admin`).
* **Struktur Database (FIN-06)**: peta tabel & isinya — read-only, untuk verifikasi data masuk.

### 3. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Sebelum input massal / update app | BACKUP dulu (SYS-01) |
| Ganti komputer | Backup → pasang aplikasi di komputer baru → pulihkan file DB (bantuan admin/panduan teknis) |
| Audit skema menampilkan ketidaksesuaian | Jangan patch mandiri — catat & konsultasikan |

---

## BAB 37 — PANDUAN BAWAAN APLIKASI (FIN-07)

Menu **Panduan** membuka buku panduan bawaan (`PANDUAN/`): Buku Panduan Utama,
kamus COA, dan materi bantuan — tersedia offline. *(File panduan internal ini
sedang diperbarui bertahap oleh proyek Manual Book ini — bila ada perbedaan dengan
perilaku aplikasi, ikuti perilaku aplikasi & dokumen MANUAL_BOOKS.)*

---

## BAB 38 — MASALAH UMUM & SOLUSI (FAQ)

| Masalah | Penyebab umum | Solusi |
| :--- | :--- | :--- |
| Lupa password user | — | Admin → user → reset-password. Admin hilang? Recovery via `tools/superadmin.py` di komputer tsb |
| Tanggal transaksi ditolak | Periode sudah dikunci (FIN-09) | Gunakan tanggal periode aktif atau minta buka kunci (beralasan) |
| Tombol simpan jurnal nonaktif | Belum balance / baris kosong / nominal 0 | Lengkapi Debit=Kredit, isi semua baris (V-01/02/05) |
| Jurnal ke Piutang/Hutang ditolak | Belum taut customer/vendor (V-04) | Pilih pihak pada baris tsb |
| Faktur pembelian ditolak "PO melampaui sisa" | Nilai faktur > sisa PO | Cek kuantitas/harga atau perbesar PO (versi/edit) |
| Stok tidak boleh keluar | Stok kurang (anti-negatif) | Transfer antar gudang / opname koreksi |
| Menu tidak muncul | Peran belum diberi izin lihat modul | Minta admin centang modul di template peran (ingat: persediaan = kunci `M-146`) |
| Tutup buku terblokir | 15 pemeriksaan (draft/pending/uns reconciled) | Baca pesan blocker → selesaikan di modul sumber → ulangi |
| Data tidak muncul di cabang | Node berbeda belum sinkron | Pastikan alur sync offline berjalan (user sync berizin admin) |
| Aplikasi error mendadak | — | Jangan panik: data terenkripsi & tiap aksi tercatat. Cek pesan, jalankan ulang; bila berulang laporkan (log terdapat di folder aplikasi) |

---
*Selesai Bagian 11 — SELURUH 38 BAB MANUAL PENGGUNA kini tertulis.*
*Antrian berikutnya: penyusunan ulang menjadi buku utuh + Manual Teknis blok berikutnya (BNK/PUR).*
