# INVARIANT.md — Offline Mutation Engine
# Dokumen ini BUKAN dokumentasi. Ini adalah KONTRAK.
# Setiap perubahan pada file engine WAJIB membuktikan bahwa seluruh invariant di bawah ini tetap lulus.

---

## I-1: No Lost Mutation

**Pernyataan**: Setelah `enqueue()` mengembalikan `{ mutationId, status }`, mutasi tersebut HARUS ada di IndexedDB. Tidak ada kondisi apa pun — termasuk crash, leader change, GC, atau quota error — yang boleh menghilangkan mutasi yang sudah di-acknowledge.

**Alasan**: Kehilangan mutasi pada sistem ERP offline berarti kehilangan transaksi keuangan. Ini adalah kegagalan fatal.

**Cara membuktikan**: Property test `enqueue(n)` → `count(DB) === n`. Durability test: enqueue → force close → restart → mutasi ada.

**Test**: `tests/property/`, `tests/durability/`

---

## I-2: No Double Execution

**Pernyataan**: Setiap mutasi hanya boleh dikirim ke server (`fetch()`) tepat SATU KALI per siklus eksekusi. Jika server menerima request dua kali, itu harus ditangani oleh idempotency backend, bukan diizinkan oleh engine.

**Alasan**: Double execution pada transaksi keuangan (invoice, payment) menyebabkan data ganda yang sangat sulit diperbaiki.

**Cara membuktikan**: Multi-tab stress test: 20 tab enqueue bersamaan → 0 duplikasi di server mock. Lease fencing mencegah zombie leader mengirim ulang.

**Test**: `tests/multitab/`, `tests/crash/`, `tests/linearizability/`

---

## I-3: No Cycle

**Pernyataan**: Dependency graph tidak boleh mengandung siklus dalam kondisi apa pun. `detectCycle()` harus dipanggil sebelum setiap `enqueue()` yang memiliki `depends_on`. Jika siklus terdeteksi, `enqueue()` HARUS melempar error dan menolak mutasi.

**Alasan**: Siklus menyebabkan deadlock permanen: A menunggu B, B menunggu A. Tidak ada recovery yang bisa menyelamatkan kondisi ini.

**Cara membuktikan**: Property test dengan graf acak. Fuzz test dengan urutan enqueue/cancel acak.

**Test**: `tests/property/`, `tests/fuzz/`

---

## I-4: No State Skip

**Pernyataan**: State machine hanya boleh bertransisi melalui jalur yang telah didefinisikan. Transisi yang sah:
- `QUEUED → SYNCING` (lease acquired)
- `SYNCING → SYNCED` (fetch OK + lease valid)
- `SYNCING → FAILED` (4xx permanent)
- `SYNCING → CONFLICT` (409/412)
- `SYNCING → QUEUED` (retry, network error)
- `SYNCING → RECOVERY_REQUIRED` (zombie detected on startup)
- `RECOVERY_REQUIRED → LOOKUP_PENDING` (reconciliation started)
- `LOOKUP_PENDING → SYNCED` (server confirms success)
- `LOOKUP_PENDING → QUEUED` (server confirms not found)
- `QUEUED → FAILED_DEPENDENCY` (parent failed/cancelled)

Semua transisi lain adalah BUG.

**Alasan**: State skip menyebabkan audit trail yang tidak konsisten dan recovery yang nondeterministik.

**Cara membuktikan**: History validation: setiap audit trail diperiksa, tidak ada transisi ilegal. Fuzz test: ribuan operasi acak, state selalu valid.

**Test**: `tests/history/`, `tests/fuzz/`, `tests/chaos/`

---

## I-5: Lease Fencing

**Pernyataan**: Setiap operasi `commit` (perubahan status di DB setelah fetch) HARUS memvalidasi bahwa `lease_generation` pada record === `LeaderElection.generation` saat ini. Jika tidak cocok, commit HARUS ditolak secara diam-diam (fenced out). Tidak ada pengecualian.

**Alasan**: Tanpa fencing, leader lama yang hidup kembali setelah laptop sleep bisa menimpa pekerjaan leader baru. Ini menyebabkan data corruption dan double execution.

**Cara membuktikan**: Crash injection di titik C-4 dan C-5. Multi-tab sleep/wake scenario.

**Test**: `tests/crash/`, `tests/multitab/`, `tests/chaos/`

---

## I-6: Deterministic Recovery

**Pernyataan**: Diberikan state IndexedDB yang sama, proses `reconcileStartupState()` HARUS menghasilkan state akhir yang identik, berapa pun kali dijalankan, di browser mana pun.

**Alasan**: Recovery nondeterministik berarti bug yang tidak dapat direproduksi. Debugging menjadi tidak mungkin.

**Cara membuktikan**: Property test: `restore()` × 3 → state identik. QG-13: hash seluruh DB setelah 4x restore → identik.

**Test**: `tests/property/`, `tests/crash/`, `tests/replay/`

---

## I-7: Deterministic Scheduling

**Pernyataan**: `createExecutionPlan(list)` dipanggil dua kali dengan input identik HARUS menghasilkan output yang byte-for-byte sama. Urutan sorting: Priority → Depth → NextRetryAt → CreatedAt → MutationID.

**Alasan**: Scheduler nondeterministik menyebabkan recovery di dua browser menghasilkan urutan eksekusi berbeda. Ini membuat debugging produksi tidak mungkin.

**Cara membuktikan**: SHA-256 hash output 1.000 iterasi × 5 browser → semua identik.

**Test**: `tests/determinism/`, `tests/property/`

---

## I-8: Recovery Idempotency

**Pernyataan**: Reconciliation yang dijalankan berulang kali pada state yang sama TIDAK BOLEH mengubah state akhir. `reconcileStartupState()` → `reconcileStartupState()` → state identik.

**Alasan**: Jika recovery mengubah state setiap kali dijalankan, maka crash selama recovery akan menghasilkan state yang berbeda setiap kali. Ini membuat sistem tidak dapat dipulihkan.

**Cara membuktikan**: Property test: enqueue(x) → restore() × N → state identik untuk semua N.

**Test**: `tests/property/`, `tests/crash/` (C-6, C-7)
