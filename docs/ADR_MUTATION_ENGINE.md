# Architecture Decision Records — Offline Mutation Engine

Dokumen ini mencatat keputusan arsitektur besar yang telah dibekukan.
Tujuannya bukan dokumentasi, tetapi agar keputusan tidak berubah karena pergantian anggota tim.

Setiap ADR bersifat **permanen** kecuali dibatalkan oleh ADR baru yang memiliki justifikasi lebih kuat.

---

## ADR-001: Offline First

**Keputusan**: Aplikasi bekerja sepenuhnya dengan data lokal (IndexedDB) sebagai sumber utama. Sinkronisasi ke server adalah proses di belakang layar, bukan prasyarat operasi.

**Alasan**: ERP ini digunakan di cabang-cabang yang sering kehilangan koneksi internet. Menunggu server berarti menghentikan operasi bisnis.

**Konsekuensi**: Semua mutasi (POST/PUT/DELETE) harus di-queue secara lokal terlebih dahulu. Konflik harus ditangani secara eksplisit.

---

## ADR-002: Mutation Engine (bukan Queue)

**Keputusan**: Sistem sinkronisasi bukan FIFO queue biasa, melainkan Mutation Execution Engine berbasis DAG (Directed Acyclic Graph) dengan dependency resolution.

**Alasan**: Transaksi ERP memiliki ketergantungan (Invoice bergantung pada Customer). Queue FIFO tidak dapat menjamin urutan eksekusi yang benar. DAG memastikan parent selalu dieksekusi sebelum child.

**Konsekuensi**: Setiap mutasi dapat memiliki `depends_on` (array HARD dependency). Scheduler harus menghormati topologi.

---

## ADR-003: Lease & Leader Election

**Keputusan**: Hanya satu tab browser yang boleh menjalankan scheduler dan mengirim mutasi ke server. Koordinasi menggunakan Web Locks API dengan fallback. Setiap lease memiliki `owner`, `generation`, dan `expire_at`.

**Alasan**: Tanpa leader election, dua tab bisa mengirim mutasi yang sama ke server (double execution).

**Konsekuensi**: Setiap commit harus memvalidasi `lease_generation`. Leader lama yang hidup kembali di-fence-out secara otomatis.

---

## ADR-004: Transaction Boundary

**Keputusan**: Setiap transisi status mutasi (beserta audit log, retry metadata, lease update) harus berada dalam satu Dexie transaction. EventBus.emit() selalu dipanggil DI LUAR transaksi.

**Alasan**: Crash di tengah operasi non-atomic menghasilkan state inkonsisten (misal: status berubah tapi audit tidak tercatat).

**Konsekuensi**: `MutationRepository.runTransaction()` adalah satu-satunya cara untuk menulis ke DB selama operasi state machine.

---

## ADR-005: Retry Policy

**Keputusan**: Exponential backoff dengan cap 5 menit. Token Bucket global (50 burst, 5/detik) untuk mencegah retry storm. Pembagian retry/no-retry berdasarkan HTTP status code yang eksplisit.

**Alasan**: Retry tanpa batas dan tanpa throttling bisa menumbangkan server yang baru pulih.

**Konsekuensi**: 408, 429, 502, 503, 504 = retry. 400, 403, 404, 422, 507 = permanent failure. 409, 412 = conflict.

---

## ADR-006: Dependency Graph (Immutable)

**Keputusan**: `depends_on` bersifat immutable setelah enqueue. Hasil resolusi disimpan terpisah di `dependency_resolution`. Reverse adjacency index (`depends_on_ids`) digunakan untuk lookup anak.

**Alasan**: Mengubah `depends_on` menghancurkan kemampuan audit dan forensik. Jika depends_on berubah, tidak ada cara untuk mengetahui state awal graph.

**Konsekuensi**: `detectCycle()` dijalankan sebelum setiap enqueue. Reverse index memungkinkan wakeup anak tanpa full-scan.

---

## ADR-007: Scheduler Ordering (Deterministic)

**Keputusan**: Urutan sorting absolut: Priority → Dependency Depth → Next Retry At → Created At → Mutation ID. Tidak ada randomisasi. Tidak ada tie-breaking yang bergantung pada implementasi browser.

**Alasan**: Scheduler nondeterministik menghasilkan urutan eksekusi berbeda di browser berbeda, membuat debugging tidak mungkin.

**Konsekuensi**: Output scheduler harus dapat diverifikasi dengan SHA-256 hash. 1.000 iterasi × 5 browser → hash identik.

---

## ADR-008: Backend Idempotency Contract

**Keputusan**: Frontend mengirim `Idempotency-Key` (UUID) dan `Mutation-ID` di setiap request. Backend HARUS menyimpan kunci ini minimal 7 hari dan menolak eksekusi ganda.

**Alasan**: Network timeout bisa menyebabkan client retry padahal server sudah commit. Tanpa idempotency, data keuangan terduplikasi.

**Konsekuensi**: Backend harus menyediakan `GET /api/request-status/{idempotency_key}` untuk reconciliation.

---

## ADR-009: Recovery Protocol

**Keputusan**: Saat startup, item `SYNCING` dengan lease kedaluwarsa tidak langsung di-replay. Alurnya: `SYNCING → RECOVERY_REQUIRED → LOOKUP_PENDING → (lookup result) → SYNCED atau QUEUED`.

**Alasan**: Replay langsung tanpa lookup bisa menyebabkan double execution jika server sebenarnya sudah commit sebelum crash.

**Konsekuensi**: Recovery harus idempoten (dijalankan berulang menghasilkan state identik) dan tahan terhadap crash pada dirinya sendiri.
