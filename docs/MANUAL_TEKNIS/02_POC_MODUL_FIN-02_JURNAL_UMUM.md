# [PROOF OF CONCEPT] Bab Contoh: JURNAL UMUM (FIN-02)
### Sampel format kedua buku — ditulis dari verifikasi kode langsung, bukan salinan dokumen lama
*Verifikasi: 2026-09-18 | Kode dibaca: routes/journal_api.py, core/journal_service.py, validation_engine/rules.py, frontend-v2/src/pages/JournalPage.jsx, config/sidebar.json*

---

# A. VERSI MANUAL TEKNIS (untuk bab C-11 "FIN" pada Outline Teknis)

## A.1 Identitas Modul
| Atribut | Nilai | Sumber |
|---|---|---|
| Kode modul | FIN-02 | config/sidebar.json (idx_key) |
| Nama menu | Jurnal Umum | config/sidebar.json (label) |
| Router backend | `routes/journal_api.py` (FULL FROZEN — dilarang diedit) | header file |
| Service inti | `core/journal_service.py` (`write_journal`, `void_journal`) | import router |
| Validasi | `validation_engine/rules.py` (V-01 s.d. V-05) | file |
| Frontend | `frontend-v2/src/pages/JournalPage.jsx` (564 baris), `src/api/journal.js` | file |

## A.2 Endpoint API
| Method | Path | Fungsi |
|---|---|---|
| POST | `/api/journal` | **Satu-satunya** endpoint HTTP yang menulis jurnal (gateway) |
| GET | `/api/journal/{kode}/print-preview` | Pratinjau cetak "Bukti Memorial — Jurnal Umum" |
| POST | `/api/journal/{kode}/print` | Render & catat dokumen cetak via `render_and_record_document` |

Catatan: validasi & atomicity dijamin oleh `core.journal_service`, **bukan** oleh
endpoint (komentar resmi di header journal_api.py). Period lock dicek internal di
`journal_service._validate()` (fix BUG-011) — bukan lagi di router.

## A.3 Alur Tulis Jurnal (server-side)
1. Router menerima payload → memanggil `ensure_idempotency` (anti-kirim-ganda).
2. `_validate()`: period lock (`check_period_lock`) → aturan V-01…V-05 (bawah).
3. `_check_zombie_entities()`: menolak entitas (customer/vendor/person) yang sudah nonaktif.
4. `_insert()`: tulis `journal_header` + `journal_lines` dalam SATU transaksi atomik.
5. Nomor dokumen: prefix **`JU`** + tanggal (`getNextNumber('JU', tanggal)` di frontend).

## A.4 Aturan Validasi (validation_engine/rules.py)
| Kode | Aturan | Detail |
|---|---|---|
| V-01 | Balance absolut | Total Debit − Kredit harus = 0 (toleransi **0** — bukan 1 sen) |
| V-02 | COA leaf only | Akun induk (parent) ditolak; hanya akun detail (is_leaf=1) |
| V-03 | Anti ganda | `no_dokumen` harus unik di `journal_header` |
| V-04 | Wajib sub-ledger | Akun turunan Piutang/Uang Muka Customer → wajib `customer_kode`; Hutang/UM Vendor → wajib `vendor_kode`; Kas Kecil → wajib tepat satu (Karyawan XOR Tukang) |
| V-05 | Nominal > 0 | Total debit wajib > 0 |

## A.5 Protokol Void & Reversal (void_journal)
- Tidak ada delete/update nominal. Void menghasilkan dokumen pembalik **`REV-{no_dokumen}`**.
- Dokumen `REV-` **dilarang di-void** (ditolak hard: "Integritas Ditolak").
- Reversal wajib bertanggal HARI INI (bukan backdate) + cek period lock.
- Strict double-entry: jurnal asli (is_void=0) dan REV- (is_void=0) saling menetralkan.

---

# BAB 17 — JURNAL UMUM (FIN-02) — VERSI MANUAL USER
### Untuk Operator Keuangan & Akunting — coffee.co GL

### Modul: Jurnal Umum (FIN-02)

### 1. Lokasi Modul & Akses Menu
* **Kode Modul**: `FIN-02`
* **Nama Menu**: Jurnal Umum (grup menu Akuntansi di sidebar kiri)
📷 *[PERLU SCREENSHOT: sidebar + halaman Jurnal Umum]*

### 2. Prinsip Dasar & Mengapa Ini Penting
Jurnal Umum adalah pintu gerbang penyesuaian akuntansi (akrual, reklas, koreksi).
Transaksi harian (beli/jual/bayar) TIDAK lewat sini — sistem men-jurnal-nya otomatis.

> [!IMPORTANT]
> - Jurnal yang sudah tersimpan **tidak bisa diedit atau dihapus**. Salah angka? Gunakan tombol **Void** — sistem otomatis membuat "Jurnal Pembalik" berawalan `REV-` yang menetralkan jurnal lama secara transparan.
> - Jurnal pembalik `REV-` sendiri **tidak bisa dibatalkan**.
> - Sistem **menolak** selisih walau 1 rupiah: Total Debit harus persis sama dengan Total Kredit.

### 3. Alur Langkah Kerja 📷
1. Buka menu **Jurnal Umum** → klik tombol tambah jurnal baru.
2. Isi **Tanggal**. Sistem menampilkan nomor dokumen otomatis berawalan `JU`.
   *Jika bulan sudah di-tutup-buku, sistem menolak — pilih tanggal periode aktif.*
3. Isi **Keterangan** yang jelas (mis. "Koreksi selisih pembulatan gaji Sept").
4. Isi baris jurnal (minimal 2 baris tersedia otomatis):
   * Pilih **Akun COA** — hanya akun detail yang bisa dipilih, akun induk tidak ada di daftar.
   * Isi **Debit ATAU Kredit** (bukan keduanya) per baris.
   * Jika akun tergolong Piutang/Hutang/Uang Muka/Kas Kecil, sistem **mewajibkan** Anda menautkan Customer/Vendor/Personil sebelum bisa menyimpan (Layer 2 UI + Layer 3 database).
5. Perhatikan ringkasan bawah: status **Balance** harus hijau (selisih 0). Sistem memblokir tombol simpan jika belum seimbang atau ada baris kosong/negatif.
6. Klik **Simpan**. Nomor `JU-…` Anda langsung tercatat di daftar (kolom: Tanggal, No Dokumen, Modul, Keterangan, Total Debit, …).

### 4. Cara Aplikasi Memproses Data (tanpa kode)
* **Pipa Uang**: setiap angka dikonversi ke satuan "sen" integer — tidak ada selisih desimal koma.
* **Anti Ganda**: nomor dokumen yang sudah pernah ada tidak bisa dipakai lagi (V-03); pengiriman ganda karena jaringan juga dicegah (idempotensi).
* **Penutupan Periode**: sebelum menyimpan, sistem memeriksa apakah tanggal jatuh di bulan yang sudah dikunci; ya → ditolak.
* **Jejak Audit**: setiap jurnal & void tercatat siapa, kapan, dan alasannya.

### 5. Matriks Pengambilan Keputusan
| Kondisi di Lapangan | Yang Harus Dilakukan |
| :--- | :--- |
| Salah input nominal setelah tersimpan | Klik **Void** pada baris jurnal (beri alasan); buat jurnal baru yang benar |
| Jurnal ke akun Piutang ditolak | Pilih/tautkan **Customer** pada baris tersebut |
| Tanggal ditolak "periode terkunci" | Gunakan tanggal di periode aktif, atau minta admin buka periode (FIN-09) |
| Butuh pembatalan atas dokumen `REV-…` | Tidak bisa — minta buat jurnal koreksi baru |

---
*Kategori: Panduan Operator — Akuntansi | Verifikasi kode: RC29-v7 / DBV-84*
