# SIGN OFF REPORTS
Dokumen ini berisi riwayat penyelesaian (Sign-Off) modul-modul yang telah lolos audit dan terbukti berjalan sempurna.

### 2026-07-14 - Modul Master Vendor (Full Stack & Bugfix)
1. **Alasan & Latar Belakang:** 
   Modul Master Vendor sebelumnya rentan terhadap *Silent Data Loss* karena field operasional (seperti `email`, `wht_jenis`, `nominal_limit_kredit`) tidak dipetakan dengan baik antara UI dan Backend. Selain itu, UI sebelumnya menggunakan tabel gabungan yang tidak ergonomis. Ditemukan juga cacat kritis (*data corruption*) di mana nilai Rupiah dikalikan 100 secara berulang setiap kali diedit.

2. **Logika Sistem:** 
   - **Backend:** Menerapkan `VendorBody` Pydantic yang sangat ketat untuk memastikan tidak ada field yang hilang.
   - **Moneter:** Menegakkan kontrak moneter murni (Nilai Uang di DB = *Sen*). *Frontend* hanya berurusan dengan desimal/Rupiah murni. *Backend* bertindak sebagai "Penerjemah" menggunakan `to_sen()` saat *Save* dan `from_sen()` saat *Read* (`get_vendors`).
   - **Pajak:** Memisahkan flag `is_pkp` sebagai *Poka-Yoke* untuk mengatur validasi pajak di modul *Purchase* nantinya.

3. **Perbandingan (Old vs New):** 
   - *UI Lama:* `PartnerTable` yang tercampur (Vendor & Customer), sulit dibaca, dan berisiko salah klik.
   - *UI Baru:* `VendorTable` terisolasi, layout *Side-by-Side* Form 2 kolom yang lega, menggunakan `SearchableSelect` untuk akun COA/Termin Pembayaran, dan dilengkapi pelindung angka Rupiah.
   - *Backend Lama:* `get_vendors` melempar data SQLite mentah (Sen) ke UI.
   - *Backend Baru:* `get_vendors` melakukan translasi nilai mata uang menggunakan `from_sen()` sehingga UI selalu menerima format Rupiah yang aman.

### 2026-10-11 - Audit Sunken Flaws Modul Payroll (Tasks 1 s/d 10)
1. **Alasan & Latar Belakang:** 
   Modul Payroll (`M-004`: Kasbon, Upah Tukang, Gaji Kantor, Gaji Mingguan) memiliki sejumlah titik buta struktural: asimetri refund PPh 21 pada pekerja berstatus NETT yang menggelembungkan hak bayar, ketiadaan guard PUT pada dokumen VOID/POSTED, ketiadaan proteksi idempotensi dan aktor audit user riil pada pelunasan kasbon, kekakuan pembatasan saldo kasbon per-dokumen di Gaji Mingguan (melanggar PSAK Fungible Pool), penomoran dokumen upah yang dapat di-override dari klien, serta ketiadaan konstanta `DRAFT`/`DRAFT_TITLE` di `core/enums.py`.
2. **Logika Sistem:**
   - **PSAK Fungible Pool & Auto-Cap:** Saldo kasbon diperlakukan sebagai floating balance finansial dengan auto-cap ke saldo tersisa jika potongan melebihi batas.
   - **Netralisasi Refund Pajak NETT:** Pada skema NETT, refund PPh 21 mengoreksi beban pajak perusahaan dan tidak menambah take-home pay pekerja.
   - **Draft-Only Immutability:** Memblokir seluruh request HTTP PUT pada dokumen yang berstatus selain Draft (`HTTP 400`).
   - **Idempotency & User Actor:** Menegakkan header `Idempotency-Key` dan menyuntikkan `user["username"]` ke GL dan audit trail.
   - **Application Versioning Independence:** Menegaskan kontrak sistem bahwa penambahan enum `TransactionStatus` di Python adalah level aplikasi dan tidak menaikkan DBV (tetap DBV-86).
3. **Perbandingan (Old vs New):**
   - Laporan lengkap beserta cuplikan kode literal tersimpan di [`docs/sign_offs/2026-10-11_Payroll_Sunken_Flaws_Audit_Final_Signoff.md`](sign_offs/2026-10-11_Payroll_Sunken_Flaws_Audit_Final_Signoff.md).

