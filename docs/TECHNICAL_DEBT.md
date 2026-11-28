# Daftar Technical Debt (Hutang Teknis)

Dokumen ini mencatat keputusan-keputusan arsitektural yang sengaja ditunda demi efisiensi operasional saat ini. Fitur/perbaikan di bawah ini hanya akan dieksekusi saat ekosistem sistem berubah (contoh: transisi ke Database Terenkripsi atau Cloud).

---

## 1. Gembok Fisik API untuk Kunci Modul (Surgical Backend Lock)

**Deskripsi Isu:**
Saat ini (RC24), fitur "Kunci Modul" yang ada di `master_setup_wizard.py` hanya mengubah nilai `is_active=0` di dalam tabel `module_registry` SQLite. Angka ini hanya dibaca oleh UI (Frontend) untuk menyembunyikan menu dari layar. Di sisi *Backend* (FastAPI), rute API sama sekali tidak memeriksa status ini, sehingga rentan terhadap eksekusi API paksa menggunakan *tools* eksternal seperti Postman.

**Alasan Sengaja Ditunda (Over-Engineering):**
Selama sistem cabang menggunakan **file SQLite lokal yang tidak dienkripsi** (`coffee.db`), membangun gembok API di *backend* adalah kesia-siaan. Ancaman "Hacker API" sangat tidak relevan karena pelaku bisa jauh lebih mudah mengunduh *DB Browser for SQLite* dan langsung menginjeksi atau mengedit tabel tanpa perlu repot melewati jalur API. Penguncian murni di ranah UI saat ini sudah lebih dari cukup untuk memenuhi Standar Operasional (SOP).

**Pemicu Eksekusi di Masa Depan:**
Hutang teknis ini WAJIB dibayar ketika sistem bertransisi menggunakan:
1. **Database Terenkripsi** (misal: SQLCipher) di level node cabang.
2. Aturan operasional di mana *user* tidak lagi memiliki akses fisik ke file `.db`.

**Panduan Implementasi (Jika Kelak Dieksekusi):**
- **Jangan Memblokir Buta:** Jangan matikan *router* sepenuhnya jika sebuah modul berstatus Off.
- **Biarkan Jalur GET Terbuka:** Transaksi lintas-tabel (seperti modul Penjualan butuh membaca data dari modul Bank) tetap harus berjalan lancar.
- **Blokir Jalur Mutasi:** Gembok hanya boleh ditujukan pada perintah Tulis/Mutasi (POST, PUT, DELETE) dari modul yang bersangkutan.

---

## 2. Jam Campur UTC/Lokal pada Jalur Auth (Lockout + last_login)

**Deskripsi Isu:**
`routes/auth_api.py` memakai `datetime.now()` (**waktu lokal**, mis. WIB) untuk `_now_str()`, `last_login`, `updated_at`, dan perhitungan `tanggal_kunci_berakhir` (baris 32-34, 110-113, 146-150). Padahal konvensi arsitektur aplikasi adalah **store in UTC** melalui `core.time_helper.get_current_time_str()` (dipakai `tools/superadmin.py`, `audit_service`, dan kolom `created_at` yang default SQLite `CURRENT_TIMESTAMP` = UTC).

Akibatnya satu baris audit dapat memuat dua basis waktu berbeda, contoh nyata di `dbx/coffee.db`:
`audit_log.timestamp = 2026-09-16 08:01:58` (UTC) dengan
`new_value.tanggal_kunci_berakhir = 2026-09-16 15:16:58` (lokal) — selisih 7 jam pada peristiwa yang sama.

**Dampak Saat Ini (belum fatal):**
- Lockout **masih berfungsi** karena penulisan (`datetime.now()`) dan pemeriksaan (`_parse_dt(...) > datetime.now()`) memakai basis yang sama (lokal-lokal). Tidak ada salah unlock dini/terlambat selama zona waktu mesin tidak berubah.
- Forensik/audit menyulitkan: pemeriksa harus tahu kolom mana UTC dan mana lokal. Perbandingan manual antara `audit_log.timestamp` dan `users.last_login`/`tanggal_kunci_berakhir` menghasilkan kesimpulan yang salah bila dianggap satu basis.
- Rapuh bila zona waktu mesin berubah (pindah lokasi, DST, atau mesin diset UTC): jendela kunci 15 menit bisa memanjang/memendek tak terduga.
- `users.updated_at`/`last_login` (lokal) tidak sebanding dengan `users.created_at` (UTC) di baris yang sama.

**Pemicu Eksekusi di Masa Depan:**
1. Adanya node cabang di zona waktu berbeda, atau mesin server diset ke UTC.
2. Audit kepatuhan yang memerlukan satu basis waktu tunggal.
3. Sebelum membangun laporan aktivitas login berbasis rentang waktu.

### STATUS: DISELESAIKAN PADA DBV-83 (2026-09-16)
Hutang teknis ini telah lunas dibayar pada blueprint DBV-83:
- `_now_str()` di `routes/auth_api.py` murni mendelegasikan ke `core/time_helper.get_current_time_str()` (UTC).
- Perbandingan batas kunci menggunakan `utc_now()` (UTC naive).
- Database baru dibangun dari blueprint DBV-83 sehingga seluruh stempel waktu konsisten UTC dari awal.

---

## 3. Bahaya Spasi Tersembunyi pada Password (First-Run Handover)

**Deskripsi Isu:**
Pada `frontend-v2/src/pages/FirstRunWizardPage.jsx`, username dan nama di-`trim()`, sedangkan password **tidak** (dan memang tidak boleh di-trim diam-diam). Password dengan spasi awal/akhir akibat copy-paste, autofill, atau IME akan ter-hash **apa adanya**; pemilik kemudian mengetik versi "tanpa spasi" dan selalu ditolak, tanpa pesan yang menjelaskan sebabnya.

Sudah ditambal (2026-09-16) dengan **penolakan eksplisit** di wizard (`password !== password.trim()` -> pesan "Kata sandi tidak boleh diawali atau diakhiri spasi."), sehingga password ber-spasi tidak pernah tercipta tanpa disadari. Juga diselaraskan: petunjuk "minimal 6 karakter" di UI diubah menjadi 8 sesuai kebijakan F4.

**Sisa Hutang:**
- Belum ada validasi setara di sisi **API** (`/api/auth/override-admin`, `/api/auth/bootstrap`): klien non-UI masih bisa membuat password ber-spasi.
- Akun yang sudah ada dengan password ber-spasi tetap sah dan **tidak boleh** ditolak saat login (jangan tambah trim/reject di jalur login).
- Belum ada tombol "lihat password" (reveal) di wizard, yang akan mempermudah pengguna memeriksa sendiri.

**Panduan Implementasi (Jika Kelak Dieksekusi):**
- Tambahkan validator Pydantic di `routes/auth_api.py` untuk jalur **pembuatan** password saja, dengan pesan yang sama seperti UI.
- Jangan menyentuh jalur login: `verify_password` harus tetap menerima apa pun yang diketik, termasuk spasi.
- Bila kelak ditambah reveal password, pastikan tidak ada logging password (kontrak `docs/AUTH_CURRENT_STATE.md`).

---

## 4. Pengiriman Zona Waktu, Server-Side Logout & Session Revocation

### STATUS: DISELESAIKAN PADA PHASE 2 & 3 (DBV-84, 2026-09-17)
- **A2 Lunas (Phase 2)**: Kolom `branches.zona_waktu` kini dikirimkan secara konsisten melalui `/api/auth/me`, `/login`, `/refresh-token`, dan `/heartbeat`. Frontend (`LoginPage.jsx`) membaca `gl_user.zona_waktu` dari sesi login sebelumnya dengan fallback timezone browser atau `Asia/Jakarta`. Key mati `branch_zona_waktu` telah dihapus total.
- **Server-Side Session Revocation & Logout Lunas (Phase 3 / DBV-84)**:
  - Blueprint `sessions` table diimplementasikan pada DBV-84.
  - Endpoint `POST /api/auth/logout` aktif mencabut sesi fisik di server (`revoked_reason = 'logout'`), mencatat jejak audit `LOGOUT`, dan membersihkan cookie `gl_session`.
  - Rute `("POST", "/api/auth/logout")` dikembalikan ke `QUARANTINE_WHITELIST` (pengguna dalam karantina tetap diizinkan logout).
  - Endpoint `POST /api/auth/change-password` memvalidasi password lama, meng-hash password baru, mencabut semua sesi user lainnya (`reason = 'password-change'`), dan mencatat audit `PASSWORD_CHANGE` tanpa membocorkan rahasia.
  - Pengikatan perangkat (`X-Device-Id`) aktif: deteksi mismatch mencabut sesi otomatis (`reason = 'device-mismatch'`).
  - Cookie HTTP-Only `gl_session` diterbitkan dan dilindungi oleh CSRF middleware pada metode mutasi unsafe.
- **Hutang Aktif Terisolasi (W3) → STATUS: DISELESAIKAN (OPSI A, 2026-09-17)**: Test kini menulis saldo awal dengan kontrak ratified `YYYY` (`periode='2026'`) sehingga menguji jalur utama `sa_year` pada `trial_balance` (ratifikasi LANGKAH 30 / BUG K-2), bukan jalur fallback warisan. Validator `_validate_periode_yyyy` (4 digit YYYY) tidak diubah. Verdict: `310 passed, 1 skipped, 0 failed` — suite hijau penuh.



