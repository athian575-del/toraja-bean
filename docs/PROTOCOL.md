# PROTOCOL.md — Aturan Validasi & Konvensi (darurat / keamanan)

> File ini registar otoritas *perubahan aturan validasi/konvensi* — sesuai
> routing matrix `MASTER_INDEX.txt` ("Perubahan Aturan Validasi/Konvensi →
> PROTOCOL.md & CHANGELOG"). Direborn dari perubahan sesi hardening 2026-09-07.

## Konvensi Keamanan / Validasi (aktif sejak 2026-09-07)

| # | Aturan | Berlaku di | Referensi commit |
|---|---|---|---|
| 1 | **Token `gl-` mandatori**: jalur legacy `Bearer <username>` DIHAPUS. Header tanpa token sah → 401. | `core/auth.py` (`get_current_user`), `routes/auth_api.py` (`/api/auth/me`) | F1 `ec9732c` |
| 2 | **Password minimal 8** karakter (tidak lagi 6). Berlaku di seluruh jalur: hash, Pydantic (OverrideAdmin, bootstrap), wizard frontend. | `core/auth_login.hash_password`, `routes/auth_api.py`, `FirstRunWizardPage.jsx`, `LoginPage.jsx` | F4 `7ae86d8` |
| 3 | **`/api/setup-node` wajib auth token** (gatekeeper karantina; whitelist tetap mengizinkan token karantina). | `routes/settings_api.py` (decorator) | F3a `4b633f6` |
| 4 | **Client telemetry pagar**: endpoint `/api/log/client` wajib token, field dipotong maks 200 char, tanpa payload form; frontend anti-banjir (dedup 10 dtk) & anti-rekursi. | `routes/misc_api.py`, `frontend-v2/src/api/client.js` | log-detail `635891f`, `afb655c` |

## Standard Terms & Runbook: Menangani Legacy Database — 2026-09-07

### A. GLOSARIUM (istilah baku + penjelasan)

| Istilah baku | Penjelasan | Istilah pribadi pemilik yang ekuivalen (HANYA penerjemahan percakapan — DILARANG dipakai di dokumen) |
|---|---|---|
| **Legacy database** | File DB yang lahir dari edisi blueprint lama, atau dibuat/dimodifikasi di luar prosedur resmi saat ini | "DB lama di luar sana" |
| **Static seed data** (seed permanen) | Data bawaan yang dimasukkan saat DB lahir dan tidak pernah berubah sepanjang hidup DB: `numbering_rules`, `module_registry`, `payment_methods`, `personnel_types`, `tax_*`, `settings` | — |
| **Bootstrap placeholder** (placeholder awal, transien) | Data bawaan yang **memang dirancang diganti/dihapus** oleh prosedur resmi saat onboarding. Contoh: akun `admin` digantikan kredensialnya lewat First-Run Wizard. | "seed user lama" |
| **Integrity baseline** (baseline integritas) | Daftar nilai/kondisi acuan pengecekan kesehatan DB. Hanya boleh memuat static seed data. | "penanda integritas" |
| **Schema registry** (registri skema) | Isi tabel `schema_version` — daftar edisi + catatan kelahiran DB. Merupakan *provenance record* (rekam asal-usul). | "stamp DBV" |
| **Runtime-generated values** | Nilai yang dibuat sistem saat operasi (contoh nomor dokumen `INV-…`), bukan bagian seed. Tidak pernah jadi baseline. | "data informasi bisnis" |
| **Controlled data migration script** (script migrasi data terkendali) | Script eksternal satu arah yang mengubah DB legacy agar sesuai konvensi saat ini; dijalankan pada **salinan**, dengan verifikasi hasil dan jejak audit, sebelum menyentuh asli. **LARANGAN ISTILAH: jangan tulis "injection script"** — dalam keamanan komputer "injection" berarti serangan (SQL injection); berisiko dibaca salah oleh agent AI sebagai praktik berbahaya. | "injection script" |
| **Runbook** | Buku prosedur langkah-demi-langkah saat kejadian tertentu. | "playbook" |

### B. KONTEKS — KASUS TERDOKUMENTASI (2026-09-07)

`dbx/coffee.db` lahir 2026-09-05 06:54 membawa **schema registry** 6 baris berformat lama, padahal `config/seed_schema_version.json` sudah single-edition sejak 00:07 (commit `3b1e598`) → DB lahir dari edisi blueprint lain. Wizard 13:56 mengganti bootstrap placeholder `'admin'` → `'ADMIN'`. Hasil: DML check mismatch → backend menolak startup → frontend "Gagal Terhubung ke Backend". DB tersebut ternyata **instance kosong** (tanpa data bisnis).

### C. EXPECTED BEHAVIOR (perilaku yang diharapkan — BUKAN bug baru)

Membuka **legacy database** (kategori B) dengan aplikasi saat ini → startup gagal: `[DML] Tabel 'users': nilai wajib 'admin' ... belum ada` → backend mati → "Gagal Terhubung ke Backend". **Jangan investigasi ulang; jangan "perbaiki" lewat aplikasi.**

### D. KLASIFIKASI PENANGANAN

- **Kategori A — fresh/default birth** (DB lahir dari blueprint saat ini): fokus pengembangan — semua mode default harus berjalan dengan benar.
- **Kategori B — legacy database**: remediasi **nanti** via **controlled data migration script** (lihat glosarium), dijalankan pada salinan, tanpa merusak isi asli. **Dilarang** memakai metode aplikasi saat ini terhadap kategori B.

### E. ATURAN INTEGRITY BASELINE

1. Baseline integritas **hanya boleh memuat static seed data**.
2. **Bootstrap placeholder DILARANG** masuk baseline. `seed_manifest.json` kini memuat entry `users` yang melanggar aturan ini — perbaikan terjadwal.
3. Kaidah uji sebelum menambah baseline: *"apakah nilai ini bisa diubah oleh prosedur resmi?"* Jika ya → keluar dari baseline.
4. **Runtime-generated values** (nomor dokumen, dsb.) tidak pernah bagian baseline.

### F. GAP TERBUKA (terjadwal, belum dieksekusi)

Verifier saat ini hanya memeriksa `MAX(schema_version)` — **belum mengaudit isi schema registry** terhadap blueprint. Dua DB yang sama-sama mengaku "DBV-82" bisa lahir dari edisi berbeda tanpa terdeteksi.

### G. CHECKLIST CONTROLLED DATA MIGRATION (kategori B — untuk masa depan)

1. Bekerja HANYA pada salinan; asli tidak boleh disentuh.
2. Expected: startup gagal dengan DML mismatch users — normal.
3. Script migrasi: format hash password tetap `pbkdf2` (`core.auth_login.hash_password`), satu arah, ada verifikasi pasca-migrasi, dan jejak audit tertulis.
4. Setelah migrasi lolos verifikasi → baru boleh dipakai aplikasi.

## Riwayat
- 2026-09-07 — File buat (sinkronisasi routing matrix; aturan #1–#4 terdokumentasi dari sesi hardening & log-detail).
- 2026-09-07 — Tambah section "Standard Terms & Runbook" (anti-misinterpretasi istilah; klasifikasi DB legacy vs fresh; aturan integrity baseline; gap terbuka verifier).