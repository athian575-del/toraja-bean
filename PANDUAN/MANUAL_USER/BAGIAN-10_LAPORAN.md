# MANUAL BOOK PENGGUNA — BAGIAN 10: LAPORAN (REP)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/reports_api.py` (17 EP), `routes/report_pdf_api.py` (33 EP cetak PDF), `gl_engine/reports.py`, `payroll` laporan (PAY-05..09), halaman `TrialBalancePage/LabaRugiPage/NeracaPage/BukuBesarPage/KartuPiutangPage/KartuHutangPage/RekapPajakPage` + halaman `LapRep*.jsx`.*

---

## BAB 32 — LAPORAN INTI: TRIAL BALANCE, LABA RUGI, NERACA (REP-01/02/03)

### 1. Lokasi Modul
* **REP-01** Trial Balance (`TrialBalancePage.jsx`), **REP-02** Laba Rugi (`LabaRugiPage.jsx`), **REP-03** Neraca (`NeracaPage.jsx`) 📷
* API: `trial-balance`, `laba-rugi`, `neraca`; cetak via report_pdf_api (33 endpoint PDF)

### 2. Prinsip Dasar
Ketiganya dibaca langsung dari jurnal (real-time) dengan saldo pembuka dari
**Saldo Awal tahunan (FIN-04)**:
* **Trial Balance**: daftar saldo semua akun; Debit total HARUS = Kredit total.
* **Laba Rugi**: akun pendapatan & beban (kategori report_type pendapatan/beban) → untung/rugi periode.
* **Neraca**: aset = kewajiban + ekuitas pada titik tanggal.

> [!IMPORTANT]
> - Laporan otomatis mengabaikan jurnal VOID. Baris void tampil tercoret di Buku Besar.
> - Selisih TB = indikasi masalah data — jangan pernah "paksa balance" dengan
>   jurnal asal; telusuri lewat Buku Besar akun yang berselisih.

### 3. Langkah Kerja 📷
1. Pilih periode/tanggal → buka laporan.
2. TB: pastikan ΣD = ΣK. Laba Rugi: baca laba bersih. Neraca: pastikan seimbang.
3. Cetak/PDF dari halaman masing-masing untuk lampiran pajak/management.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| TB tidak seimbang | Telusuri Buku Besar akun selisih → cek jurnal VOID/reversal |
| Laba rugi aneh melonjak | Cek jurnal manual FIN-02 di periode tsb (sering dari koreksi) |
| Neraca beda jauh dari kenyataan | Cek saldo awal (FIN-04) + penyusutan aset (AST) sudah posting |

---

## BAB 33 — BUKU BESAR & KARTU PIUTANG/HUTANG (REP-04/05/06)

### 1. Lokasi Modul
* **REP-04** Buku Besar (`BukuBesarPage.jsx`), **REP-05** Kartu Piutang (`KartuPiutangPage.jsx`), **REP-06** Kartu Hutang (`KartuHutangPage.jsx`) 📷
* Kartu (piutang/hutang) menampilkan ringkasan: **Total Tagihan, Total Dibayar, Sisa** (merah bila masih ada sisa)

### 2. Prinsip Dasar
* **Buku Besar** = riwayat mutasi satu akun (semua jurnal yang menyentuh akun tsb).
* **Kartu Piutang/Hutang** = riwayat per **customer/vendor**: tagihan → pelunasan → sisa.
  (Inilah buku pembantu yang WAJIB ditautkan di jurnal — aturan V-04.)

### 3. Langkah Kerja 📷
1. Buku Besar: pilih akun + periode → baca mutasi; baris void tampil tercoret.
2. Kartu Piutang: pilih customer (dropdown `KODE - Nama`) → ringkasan + rincian faktur/pelunasan.
3. Kartu Hutang: sama, per vendor.
4. PDF cetak tersedia untuk penagihan/konfirmasi saldo vendor.

---

## BAB 34 — REKAP PAJAK, NILAI PERSEDIAAN & KARTU STOK (REP-07/08/09)

### 1. Lokasi Modul
* **REP-07** Rekap Pajak (`RekapPajakPage.jsx`), **REP-08** Nilai Persediaan, **REP-09** Kartu Stok Gudang 📷
* API: `rekap-pajak`, `tax-summary`, `inventory/stock-value`, `inventory/stock-card`

### 2. Prinsip Dasar
* **Rekap Pajak** (judul di layar memakai "TAX-01"): kartu ringkasan **PPN Masukan,
  PPN Keluaran, selisih kurang/lebih bayar, PPh terutang** — bahan SPT Masa.
* **Nilai Persediaan**: total nilai stok (FIFO per lot) per periode — cocok dengan
  Neraca (posisi persediaan).
* **Kartu Stok**: mutasi per item per gudang (IN/OUT/ADJ/TRANSFER — badge sama dengan INV-03).

### 3. Langkah Kerja 📷
1. Rekap Pajak: pilih periode pajak → baca kartu ringkasan → ekspor/PDF.
2. Nilai Persediaan: pilih periode → bandingkan dengan akun persediaan di Neraca.
3. Kartu Stok: pilih item/lokasi → telusuri mutasinya.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| PPN keluaran < masukan terus-menerus | Periksa faktur penjualan belum terinput / DP belum dipakai |
| Nilai persediaan beda dengan Neraca | Jalankan valuation/reconcile (INV) → posting penyesuaian |
| Butuh riwayat stok satu item | Kartu Stok (REP-09), bukan menebak dari mutasi manual |

---

## BAB 35 — LAPORAN PENGGAJIAN (PAY-05 s.d. PAY-09)

### 1. Lokasi Modul
* **PAY-05** Per Grup, **PAY-06** Per Proyek, **PAY-07** Histori Individu, **PAY-08** Outstanding Kasbon, **PAY-09** Biaya TK — halaman `LapRepGrupPage/LapRepProyekPage/LapRepIndividuPage/LapRepKasbonPage/LapRepBiayaPage.jsx` 📷

### 2. Prinsip Dasar & Cara Pakai 📷
| Laporan | Gunanya |
|---|---|
| Per Grup (PAY-05) | Rekap upah per grup tukang per periode — kontrol pembayaran mandor |
| Per Proyek (PAY-06) | Total beban tenaga kerja per proyek (cocok dengan cost center) |
| Histori Individu (PAY-07) | Riwayat upah/gaji satu orang — bahan pengesahan/konfirmasi |
| Outstanding Kasbon (PAY-08) | Daftar kasbon belum lunas per orang — kontrol piutang karyawan |
| Biaya TK (PAY-09) | Beban tenaga kerja menyeluruh (gaji+upah+beban terkait) |

Semua laporan payroll punya versi PDF (router PDF payroll) untuk lampiran.

---
*Selesai Bagian 10 Laporan (bab 32–35). Berikutnya otomatis: Bagian 1-2 (Memulai & Navigasi) + Bagian 11 (Perawatan/SYS).*
