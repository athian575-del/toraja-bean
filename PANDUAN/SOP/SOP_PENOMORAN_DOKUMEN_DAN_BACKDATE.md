# SOP Penomoran Dokumen & Penanganan Transaksi Mundur (Backdate)

Dokumen ini adalah panduan operasional bagi Staf Akuntansi, Admin, dan Auditor untuk memahami bagaimana sistem ERP menangani penomoran dokumen, khususnya ketika terjadi perubahan tanggal (transaksi mundur/backdate) pada dokumen yang masih berstatus DRAFT.

---

## 1. Konsep Dasar: Nomor Dokumen vs Tanggal Akuntansi

Sistem membedakan secara tegas antara identitas fisik dokumen dengan tanggal pengakuan keuangannya:
* **Nomor Dokumen (`kode`)**: Merupakan identitas unik fisik atau jejak waktu pembuatan dokumen (*Audit Trail*). Contoh: `GAJ-2608-001` berarti dokumen ini secara fisik pertama kali diketik/di-draft pada bulan Agustus 2026.
* **Tanggal Pembukuan (`tanggal`)**: Merupakan tanggal efektif pengakuan finansial di Buku Besar (General Ledger). Contoh: `2026-07-28`. Laporan Keuangan (Neraca & Laba Rugi) 100% menggunakan kolom ini.

---

## 2. Mengapa Nomor DRAFT Tidak Berubah Saat Tanggal Diedit?

Jika Anda membuat DRAFT di bulan Agustus (mendapat nomor `2608-001`), lalu Anda menyadari salah bulan dan **mengedit tanggalnya menjadi bulan Januari (`2026-01-15`)**, maka:
* Nomor dokumen **TETAP** `2608-001`.
* Hal ini disengaja oleh sistem untuk melindungi **Integritas Database (Foreign Keys)**. Jika nomor dokumen berubah di tengah jalan, baris detail transaksi di dalamnya bisa kehilangan relasi induknya (menjadi *orphan records*).
* Saat DRAFT ini di-**Posting**, seluruh nilai transaksinya akan **masuk secara akurat ke laporan keuangan bulan Januari 2026**, BUKAN Agustus. Sistem laporan keuangan hanya membaca kolom *Tanggal Pembukuan*, bukan awalan nomor dokumen.

---

## 3. Apa yang Terjadi pada Nomor Selanjutnya?

Jangan khawatir, nomor transaksi Anda tidak akan rusak atau hilang:
* **Transaksi Agustus Berikutnya:** Sistem akan melanjutkan ke nomor urut `2608-002`, `2608-003`, dst. secara normal dan berurutan.
* **Transaksi Januari Berikutnya:** Jika Anda membuat dokumen baru yang sejak awal di-set bertanggal Januari, sistem akan menerbitkan nomor `2601-001`, `2601-002`, dst. secara otomatis.
* Tidak ada nomor ganda (*duplicate*) dan tidak ada kekacauan pada perhitungan laba rugi.

---

## 4. Cara Melacak Nomor yang Terasa "Hilang" / "Nyangkut"

Jika auditor atau staf kebingungan melihat daftar transaksi Agustus dimulai dari nomor `002` (mencari ke mana nomor `001` pergi):
1. Buka menu **Daftar Transaksi** terkait.
2. Pastikan filter tanggal diatur ke **Semua Periode (All)**.
3. Ketikkan nomor yang dicari pada kotak *Search* (misal: `2608-001`).
4. Dokumen akan langsung muncul. Anda akan melihat bahwa kolom **Tanggal Transaksi** dokumen tersebut berada di bulan lampau (misal: Januari 2026), meskipun nomor depannya adalah `2608`.

---

## 5. Panduan Praktik Terbaik (Best Practice)

* **Jika Ingin Nomor Sesuai Bulan (Opsional):** Jika kebijakan perusahaan mewajibkan nomor dokumen harus persis sama dengan bulan transaksinya secara visual, maka **JANGAN MENGEDIT TANGGAL DRAFT**. Silakan HAPUS draft yang salah tersebut, dan buat DRAFT BARU dengan mengisi tanggal yang benar sejak awal sebelum disimpan.
* **Mencegah Kebingungan:** Tambahkan memo pada kolom `Keterangan` saat mengedit draft mundur, contoh: *"Catatan susulan bulan Januari yang diinput pada batch Agustus"*.
