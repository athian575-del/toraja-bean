# SCOPE AKTIF — SISTEM LOG DETAIL CLIENT
> Dokumen pengaman instruksi (context-loss guard). Satu-satunya acuan eksekusi
> scope ini. Keputusan dihasilkan sesi tanya-jawab terstruktur dengan pemilik.
> **Status: AKTIF — dieksekusi di Act mode.** Checkpoint commit wajib sebelum langkah apa pun.

## TUJUAN
Setiap aksi/error frontend tercatat faktual di `server_err.log` (bukan ingatan
staf) → dipakai masa monitoring pasif 1-2 minggu; tindak lanjut via chat.

## KEPUTUSAN TERKUNCI (pemilik, 2026-09-07)
1. **Cakupan log = Opsi 2**: error (API gagal + crash JS) **plus** jejak mutasi
   sukses (POST/PUT/DELETE, 1 baris). GET tidak dicatat. Full-telemetry DILARANG.
2. **Pagar anti-banjir**: dedup error identik (endpoint+msg) dalam jendela 10 detik.
3. **Pagar anti-bocor**: payload form TIDAK PERNAH dikirim/disimpan; field dipotong
   maks ±200 karakter; token/password tidak pernah masuk log.
4. **Endpoint**: `POST /api/log/client`, WAJIB token (`get_current_user`) →
   baris ter-atribusi username. Fire-and-forget dari frontend; gagal kirim log
   TIDAK BOLEH memicu error baru (anti-rekursi).
5. **Format baris**: `[CLIENT-OK]` / `[CLIENT-ERR]` + waktu, user, page, action,
   method, endpoint, status, idem (Idempotency-Key), msg ringkas.
6. **Rotasi log menggantikan hapus-5MB**: >5 MB → rename `server_err.old.log`
   (lama tertimpa) → mulai kosong. Default: hanya 1 file cadangan. Berlaku di
   `run_coffee.pyw` (mode launcher) DAN `main.py` (mode EXE; rotasi no-op bila
   file kecil — aman terhadap double-rotate saat launcher+backend berurutan).
7. **Karantina**: endpoint TIDAK masuk QUARANTINE_WHITELIST — masa wizard,
   tangkapan error frontend diam-diam nonaktif (anti-loop, permukaan kecil).

## BATASAN KERAS (dari sesi hardening — tetap berlaku)
- Commit checkpoint SEBELUM perubahan; commit per langkah + push.
- DILARANG ubah `migrations/runner.py` (FROZEN) & isi fungsi FROZEN mana pun.
- Tanpa perubahan skema DB. Tanpa fitur user management (DITUNDA sampai bug
  production beres — keputusan pemilik). SQLCipher tetap PARKED (aturan anti-noise
  `docs/PARKED_TASKS.md`); satu-satunya persiapan yang boleh: pin `sqlcipher3`
  di requirements.txt.
- pytest penuh HARUS tetap lulus (baseline: 216 passed).
- `server_err.log` cap 5MB perilaku lama (hapus) DIGANTI rotasi — bukan dihapus.

## LANGKAH EKSEKUSI
1. [x] Checkpoint commit kondisi bersih.
2. [x] Backend: endpoint `POST /api/log/client` (routes/misc_api.py; terdaftar via
       `(misc_router, None)` — tanpa module-key, non-admin aman). Level log pakai
       `.warning()` sengaja: root default WARNING agar telemetry selalu lolos.
       Terverifikasi: 401 tanpa token / 200 dengan token / baris terformat benar /
       newline injection dilucuti.
3. [x] Frontend: wrapper choke-point `apiCall` → `_apiCallInner` (semua jalur error
       ter-log), `[CLIENT-OK]` di dua titik sukses mutasi, hook global
       `error`/`unhandledrejection`, dedup 10 dtk, keepalive, silent-fail. npm build OK.
4. [x] Rotasi log: `run_coffee.pyw` + `main.py` (sebelum basicConfig; no-op aman).
       Uji fungsional: >5MB → `.old` utuh.
5. [x] Verifikasi: pytest penuh 216 PASSED; `npm run build` OK.
6. [x] Commit per langkah + push.

## DI LUAR SCOPE (jangan terseret masuk)
- CRUD user / level owner lock-unlock / F3b pairing code / E2-E5 / Fase SQLCipher
  unpark — semua DITUNDA (lihat keputusan pemilik & PARKED_TASKS.md).