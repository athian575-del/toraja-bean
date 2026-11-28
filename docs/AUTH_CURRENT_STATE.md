# CATATAN STATUS AUTENTIKASI — PERSETUJUAN PEMILIK (2026-08-30)

Dokumen ini adalah rujukan tunggal untuk status autentikasi aplikasi coffee.co GL.
WAJIB dibaca sebelum menilai/melaporkan kondisi auth. JANGAN laporkan item di bawah
sebagai temuan/bug baru — ini KEPUTUSAN DESAIN YANG DISETUJUI PEMILIK.

## STATUS SAAT INI (SETUJU PEMILIK)

1. **Belum ada verifikasi username/password.** Implementasi saat ini (S-01 fix):
   `get_current_user` (core/auth.py) membaca `Authorization: Bearer <username>` dan
   melakukan lookup ke tabel `users` (identitas DB-backed). Tidak ada pemeriksaan
   `password_hash`.
2. **Ini DISengaja dan DITERIMA**, menunggu pembangunan sistem user-level +
   password di masa depan. Bukan defect aktif. Jangan diperbaiki sekarang.
3. **Fallback tanpa token ke user 'admin'** juga dipertahankan sebagai perilaku
   transisi yang disetujui, hingga UI login nyata dibangun.
4. Field `password_hash` pada tabel `users` memang kosong di produksi — konsisten
   dengan status di atas, bukan anomali data.

## KONSEKUENSI YANG MASIH BERLAKU (BUKAN MASALAH BARU)

- Siapa pun yang tahu sebuah username dapat meniru identitas itu via Bearer header.
- `X-User-ID` di luar payroll (31 pemakaian, lihat VERIFIKASI PERBAIKAN S-01 di
  docs/BEHAVIORAL_FIX_HANDOFF.md) tetap spoofable sampai dinormalisasi.

## RENCANA MASA DEPAN (SAAT PEMILIK MINTA)

- Bangun sistem login: verifikasi password (hash), level/role per user, sesi/token.
- Saat itu dibangun: hapus fallback-admin, wajibkan token nyata, normalisasi
  seluruh sisa X-User-ID.

Bukti terkait: docs/BEHAVIORAL_FIX_HANDOFF.md (addendum VERIFIKASI PERBAIKAN S-01),
scratch/rt_payroll_v2.log, docs/sign_offs/2026-08-30_S-01_Auth_Stub_Removal.md.

---

## UPDATE L3 (2026-08-31) — FALLBACK ADMIN DIHAPUS, TOKEN LOGIN AKTIF

Dipersintakan pemilik ("lanjut L3") pada sesi auditor 2026-08-31. Status baru:

1. **Fallback tanpa token DIHAPUS** dari `get_current_user` (core/auth.py).
   Request tanpa header `Authorization` → **401** "Header Authorization wajib diisi
   (Bearer token)". Item #3 status lama di atas tidak berlaku lagi.
2. **Login password nyata aktif** (`/api/auth/login` → token `gl-…`, verifikasi
   `password_hash` via `core/auth_login.py`). `/api/auth/me` memvalidasi token.
3. **Jalur legacy `Bearer <username>` DIPERTAHANKAN** sesuai sign-off L1 — tidak
   disentuh oleh L3 (hanya cabang no-token yang dihapus). Konsekuensi item #1
   "KONSEKUENSI" di atas tetap berlaku untuk jalur legacy ini.
4. Dua defect laten tersingkap (sebelumnya tertutupi fallback admin) dan diperbaiki
   minimal oleh auditor:
   - `routes/__init__.py`: `auth_router` ikut terbungkus guard global
     `Depends(get_current_user)` → bootstrap/login mustahil diakses tanpa token
     (chicken-and-egg). Kini didaftarkan terpisah di `main.py` tanpa guard.
   - `core/auth_login.py:59`: `c.commit()` dipanggil pada adapter DB yang tidak
     punya method `commit()` → login pertama selalu 500 dan secret tidak persist.
     Kini commit dilakukan via koneksi di dalam transaction adapter.
5. Bukti: scratch/rt_l3_verify.py + rt_l3_verify_run5.log (15/15 PASS), 7 skrip
   regresi exit=0, addendum L3 di docs/BEHAVIORAL_FIX_HANDOFF.md.

---

## UPDATE F1 (2026-09-07) — JALUR LEGACY `Bearer <username>` DIHAPUS

Sebagai bagian hardening auth (commit `ec9732c`, work order docs/WORK_ORDER_AUTH_HARDENING.md):

1. **Jalur legacy `Bearer <username>` DIHAPUS TOTAL** dari `core/auth.py` (`get_current_user`)
   dan `routes/auth_api.py` (`/api/auth/me`). Request dengan header `Authorization:
   Bearer <username-tanpa-gl->` → **401** "Format token tidak valid. Gunakan token
   gl- dari /api/auth/login." Item #3 pada section UPDATE L3 di atas tidak berlaku lagi.
2. **Token `gl-` kini Satu-Satunya jalur identitas**: diterbitkan `/api/auth/login`
   (HMAC-signed, TTL 12 jam). Siapa pun tanpa token sah → 401.
3. **Konsekuensi keamanan membaik**: "siapa pun yang tahu username bisa meniru
   identitas via Bearer header" (konsekuensi lama) **tidak lagi berlaku**.
4. **Tes disesuaikan**: seluruh tes HTTP memakai `Bearer gl-<token>` dengan
   `GL_AUTH_SECRET=coffee-test-secret` (satu-satunya source di conftest). Tolak
   penggunaan `Bearer admin` pada tes baru — jangan menghidupkan kembali jalur itu.

5. Kebijakan password: **minimal 8 karakter** (F4, commit `7ae86d8`) — tidak lagi 6.
   Berlaku di `core/auth_login.hash_password`, Pydantic (`OverrideAdminBody`,
   `PasswordBody`), dan validasi wizard frontend.

---

## UPDATE DBV-83 (2026-09-16) — SEMANTIK AUTENTIKASI & KUNCI AKUN TERSTRUKTUR

Ratifikasi standar waktu & toleransi identitas:
1. **Waktu Mesin 100% UTC**: `users.last_login`, `users.tanggal_kunci_berakhir`, `users.updated_at`, dan audit log ditulis & dibandingkan dalam UTC. UI mengonversi ke `branches.zona_waktu`.
2. **Username = Alamat**: Pencarian username bersifat case-insensitive dan toleran spasi luar (`TRIM(username) COLLATE NOCASE`). Indeks unik `uq_users_username_insensitive` aktif pada DBV-83. Ejaan canonical tersimpan di database digunakan untuk token dan audit.
3. **Password = Rahasia**: Sensitif byte-exact (besar/kecil & spasi diperhitungkan). Batas panjang baru: min 8, max 128 karakter.
4. **Semantik Kunci Akun (5x Gagal -> 15 Menit)**:
   - Jika kunci telah kedaluwarsa, percobaan login sukses mereset counter ke 0.
   - Jika salah 1x pasca kunci lewat, counter kembali ke 1 (status 401, BUKAN langsung terkunci lagi).
   - Password benar selama kunci masih AKTIF tetap ditolak 423.
5. **Respons Error Terstruktur**:
   - 401: `{"detail": "Username atau password salah.", "remaining_attempts": int}`.
   - 423: `{"detail": "Akun terkunci sementara.", "retry_after_seconds": int, "locked_until": "YYYY-MM-DD HH:MM:SS"}`.

---

## UPDATE PHASE 2 (2026-09-16) — KONTINUITAS SESI & PENYELAMATAN PEKERJAAN (NO DBV BUMP)

1. **Rolling Session (`POST /api/auth/heartbeat`)**:
   - Memperpanjang TTL token aktif (12 jam baru) tanpa menulis jejak audit atau menyentuh counter lock.
   - Hanya menerima token dengan scope `FULL_OPERATIONAL`; menolak token karantina (`SETUP_QUARANTINE`).
   - Frontend memanggilnya setiap 30 menit saat tab berstatus visible dan terotentikasi.
2. **Honest 401 & In-Place SessionGate (`client.js` + `MainLayout.jsx`)**:
   - Menghilangkan hard-redirect dan token wipe saat terjadi 401 operasional.
   - Melakukan 1x silent refresh (`/api/auth/refresh-token`) dengan modul pengaman single-flight promise (anti-stampede).
   - Jika refresh gagal: memicu event `REQUIRE_LOGIN` dan menampilkan `SessionGateOverlay` (modal prefilled username + input sandi). Seluruh state React (isi formulir terbuka) tetap utuh di bawah modal tanpa reload halaman.
3. **Draf Formulir Lokal (`DraftRepository.js` + `useDraft.js`)**:
   - Menggunakan IndexedDB `CoffeeGL_Mutation_DB` versi 4 dengan object store `drafts`.
   - Debounce 2000 ms pada setiap perubahan form.
   - Draf bertahan melintasi page reload, token expiry, dan logout. Draf hanya terhapus setelah transaksi sukses disubmit.
   - Menyediakan prompt restore (Lanjutkan / Buang) saat formulir dibuka kembali.
4. **Pengiriman Zona Waktu Konsisten**:
   - `/api/auth/me`, `/api/auth/login`, `/api/auth/refresh-token`, dan `/api/auth/heartbeat` konsisten mengembalikan `zona_waktu` yang dibaca dari relasi `branches.branch_id` (fallback `'Asia/Jakarta'`).

---

## UPDATE PHASE 3 (2026-09-17) — SESSION HARDENING & DEVICE BINDING (DBV-84)

1. **Blueprint Tabel `sessions`**:
   - Skema (identik dengan blueprint `migrations/runner.py` DBV-84): `session_id TEXT PRIMARY KEY`, `username TEXT NOT NULL` (kanonik, tanpa FK — konsistensi dijaga di lapisan aplikasi), `device_id TEXT NOT NULL`, `user_agent TEXT DEFAULT ''`, `created_at TEXT NOT NULL`, `last_seen_at TEXT NOT NULL` (keduanya ditulis via `core/time_helper.get_current_time_str()` — UTC naive, sesuai standar ratified), `revoked INTEGER DEFAULT 0`, `revoked_reason TEXT DEFAULT ''`.
   - Indeks: `idx_sessions_username` pada `sessions(username)`.
   - Total tabel database: 119 tabel.
2. **Identitas Sesi Wajib (`sid`)**:
   - Seluruh token `gl-` memuat klaim `"sid"`. Token tanpa `sid` langsung ditolak 401.
   - `verify_token_full(token, secret)` mengembalikan `(username, scope, sid)`.
   - Validasi sesi fisik di backend: jika baris sesi dicabut (`revoked == 1`) atau tidak ditemukan, permintaan ditolak 401 ("Sesi telah dicabut").
3. **Pengikatan Perangkat (Device Binding)**:
   - Header `X-Device-Id` dikirim oleh klien frontend (`frontend-v2/src/api/auth.js` dan `client.js`).
   - Jika header `X-Device-Id` hadir dan tidak cocok dengan `sessions.device_id`, sesi langsung dicabut otomatis (`revoked = 1, revoked_reason = 'device-mismatch'`) dan ditolak 401 ("Device ID tidak cocok").
4. **Throttle `last_seen_at`**:
   - Pembaruan stempel waktu aktivitas sesi (`last_seen_at`) di-throttle hanya jika telah usang lebih dari 60 detik (mengurangi beban tulis SQLite).
5. **Rotasi Sesi pada Refresh**:
   - `POST /api/auth/refresh-token` mencabut `sid` lama (`revoked_reason = 'rotate'`) dan menerbitkan sesi baru dengan `device_id` yang sama.
6. **Heartbeat dengan Identitas Sama**:
   - `POST /api/auth/heartbeat` mempertahankan `sid` yang sama (sliding TTL) dan memperbarui `last_seen_at` (jika usang > 60 detik).
7. **Server-Side Logout**:
   - `POST /api/auth/logout` mencabut sesi aktif (`revoked_reason = 'logout'`), mencatat jejak audit `LOGOUT`, dan membersihkan cookie.
   - Rute `("POST", "/api/auth/logout")` terdaftar di `QUARANTINE_WHITELIST`.
8. **Penggantian Kata Sandi (`POST /api/auth/change-password`)**:
   - Memvalidasi kata sandi saat ini tanpa menyentuh counter gagal login / lockout.
   - Meng-hash kata sandi baru (panjang 8-128 karakter via Pydantic).
   - Mencabut semua sesi user lainnya (`revoked_reason = 'password-change'`), menjaga sesi pemanggil tetap aktif.
   - Mencatat jejak audit `PASSWORD_CHANGE` tanpa memuat kata sandi atau hash.
   - Dilengkapi form "Keamanan & Kata Sandi" di `frontend-v2/src/components/settings/ProfileSettingsTab.jsx`.
9. **Transpor Cookie & Perlindungan CSRF**:
   - Cookie HTTP-Only `gl_session` diterbitkan pada login, refresh, heartbeat, dan ganti password (`SameSite=Strict`, `Path=/`, `Secure` bila `GL_FORCE_HTTPS=1`).
   - Fallback header `Authorization: Bearer gl-...` tetap didukung penuh untuk backward compatibility.
   - Middleware CSRF (`main.py` + `core/auth.py:is_csrf_violation`) melindungi seluruh request mutasi (POST/PUT/PATCH/DELETE) yang hanya terautentikasi melalui cookie.
