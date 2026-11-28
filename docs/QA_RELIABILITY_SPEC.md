# 🛡️ RELIABILITY SPECIFICATION

**Metadata**
- Reliability Spec Version: 1.1
- Effective Since: RC29
- Status: Frozen

> **"Reliability Specification memiliki prioritas lebih tinggi daripada implementasi. Jika implementasi bertentangan dengan Reliability Specification, implementasi yang harus diubah—bukan spesifikasinya—kecuali ada keputusan arsitektur yang terdokumentasi untuk merevisi spesifikasi tersebut."**
> 
> *— Technical Lead Directive*

**Change Rule:** Setiap perubahan terhadap Invariant wajib melalui Architecture Decision Record (ADR) dan pembaruan pengujian otomatis yang terkait.

Dokumen normatif ini mendefinisikan standar keandalan (reliability) tertinggi untuk ERP RC29. Kegagalan operasional adalah kepastian. Tugas sistem bukan menghindari kegagalan, melainkan memastikan bahwa kegagalan tersebut **tidak pernah merusak Invariant Sistem**.

---

## 1. INVARIANTS (Hukum Mutlak Sistem)
Kebenaran matematis dan logika bisnis yang **tidak boleh dilanggar** dalam kondisi apa pun.

### [INV-ACC-001] Accounting Period Invariant
*Tidak ada transaksi, operasi merge, atau antrean yang boleh mengubah, menambah, atau menghapus data pada periode akuntansi yang sudah CLOSED.*

### [INV-GL-001] General Ledger Invariant
`Σ Debit = Σ Kredit`
*Setiap Journal Header wajib memiliki baris (lines) yang balance (0). Transaksi tidak balance otomatis rollback.*

### [INV-DOC-001] Document Number Invariant
*Satu nomor dokumen (ID/Kode Unik) hanya boleh dimiliki oleh satu entitas transaksi. Tidak ada duplikasi parsial atau tabrakan.*

### [INV-FK-001] Logical Foreign Key Invariant
*Setiap transaksi wajib memiliki referensi bisnis yang valid (contoh: Invoice wajib memiliki Customer yang valid di database).*

### [INV-QUEUE-001] Queue State Invariant
*Satu antrean (Queue) hanya boleh berada pada **satu state**. (Impossible State: Berstatus `PROCESSING` sekaligus `FAILED` / `DONE`).*

### [INV-QUEUE-002] Queue Data Invariant
`Σ Transaksi Bisnis = Σ Posted + Σ Pending + Σ Failed`
*Tidak boleh ada transaksi yang hilang, menguap, atau menggantung tanpa status.*

### [INV-STOCK-001] Inventory Invariant
`Stock Akhir = Stock Awal + Σ Masuk - Σ Keluar`
*Tidak boleh ada mutasi gaib (Ghost Movement) di luar definisi resmi.*

### [INV-MERGE-001] Merge Determinism Invariant
*Merge harus bersifat **deterministik** dan **idempoten** sesuai kebijakan resolusi konflik yang berlaku. Eksekusi payload secara berulang harus menghasilkan state akhir yang sama.*

---

## 2. FAILURE MATRIX (Fungsional, Manusia, & Keamanan)

| ID | Severity | Component | Skenario | Trigger | Validates Invariant | Expected Result |
|---|---|---|---|---|---|---|
| **F-01** | High | API Gateway | Browser Crash | Klien mati mendadak saat request | `[INV-GL-001]` | Transaksi utuh atau batal bersih. |
| **F-02** | High | API Gateway | Duplicate Spam | User frustrasi klik 'Simpan' 5x | `[INV-DOC-001]` | Hanya 1 transaksi tercatat (Idempotent). |
| **F-03** | Critical | DB Core | Power Loss | Listrik mati saat DB Insert | `[INV-GL-001]` | Rollback bersih (Atomicity). |
| **F-04** | Medium | API Gateway | Clock Skew | Jam Klien mundur ekstrem | `[INV-ACC-001]` | Ditolak atau disesuaikan waktu server. |
| **F-05** | Critical | Merge Engine| Network Timeout| Koneksi putus di tengah payload | `[INV-MERGE-001]` | Rollback total HQ ke state awal. |
| **F-06** | High | Merge Engine| Double Sync | Cabang mengirim payload sama 2x | `[INV-MERGE-001]` | Data tidak ganda, merge diabaikan. |
| **F-07** | High | Merge Engine| Conflict Resolve | Cabang & HQ ubah data yang sama | `[INV-MERGE-001]` | Aturan resolusi konsisten, tidak crash. |
| **F-08** | Critical | Core Auth | Invalid Signature| Hash payload dimanipulasi | `[INV-MERGE-001]` | Startup atau proses merge ditolak keras. |

---

## 3. RECOVERY MATRIX (Infrastruktur & OS)

| ID | Severity | Component | Skenario | Trigger | Validates Invariant | Expected Result |
|---|---|---|---|---|---|---|
| **R-01** | Critical | DB Core | Disk Full | Hardisk penuh (0 bytes) | `[INV-GL-001]` | Graceful fail, rollback, alert. |
| **R-02** | High | OS Layer | Permission Denied| DB menjadi Read-Only | `[INV-QUEUE-002]` | Tolak operasi write dengan error jelas. |
| **R-03** | Critical | DB Core | Corrupt DB Cache | File Cache/Index rusak | `[INV-GL-001]` | Auto-Recovery atau tolak start (Stop on Error). |
| **R-04** | High | Queue Worker| Poison Queue | Payload JSON corrupt | `[INV-QUEUE-001]` | Buang ke Karantina, worker lanjut antrean lain. |

---

## 4. PERFORMANCE MATRIX (Limit & Degradasi)

| ID | Severity | Component | Skenario | Trigger | Validates Invariant | Expected Result |
|---|---|---|---|---|---|---|
| **P-01** | High | Queue Worker| Massive Queue | 100.000 queue pending | `[INV-QUEUE-002]` | Tidak OOM, worker memproses dalam batch. |
| **P-02** | High | Merge Engine| Massive Merge | Payload 500 MB | `[INV-MERGE-001]` | Parsing stabil, RAM tidak melonjak ekstrem. |

---

## 5. CONCURRENCY MATRIX (Race Conditions)

| ID | Severity | Component | Skenario | Trigger | Validates Invariant | Expected Result |
|---|---|---|---|---|---|---|
| **C-01** | Critical| API Gateway | Double Tab | 2 kasir bayar invoice yg sama serentak| `[INV-DOC-001]` | Transaksi 1 sukses, 2 gagal (Lock). |
| **C-02** | High | DB Core | Merge vs Posting | Cabang merge 10k, HQ jurnal 100| `[INV-GL-001]` | Operasi tulis konkuren selesai tanpa korupsi data. |

---

## 6. BACKUP & MIGRATION MATRIX

| ID | Severity | Component | Skenario | Trigger | Validates Invariant | Expected Result |
|---|---|---|---|---|---|---|
| **B-01** | Critical| Tooling | Restore Determinism| Backup ➔ Restore | N/A | Restore menghasilkan state database logis yang identik. |
| **B-02** | Critical| DB Core | Migration Reliably | DBV60 ➔ DBV61 ➔ Rollback ➔ DBV61 | N/A | State schema tetap benar tanpa korupsi. |

---

## 7. OBSERVABILITY (Jejak Kegagalan)
Setiap log error **WAJIB** mengandung data diagnostik berikut:
1. `Correlation ID` (Lacak eksekusi API ujung ke ujung)
2. `Queue ID` (Jika berasal dari *Worker*)
3. `Transaction ID` (Jika terkait dokumen tertentu)
4. `Node ID` / `Branch ID`
5. `Timestamp` (UTC / Absolut)
6. `Software Version` (Misal: RC29 Build 104)
7. `Schema Version` (Misal: DBV-60)

---

## 8. RELIABILITY BUDGET (Target Operasional RC29)

*Catatan: Target ini adalah pedoman operasional untuk versi ini dan dapat disesuaikan pada rilis mendatang.*

| Metric | Target |
| :--- | :--- |
| Data Loss (Kehilangan Transaksi) | **0** |
| Duplicate Posting (Data Ganda) | **0** |
| Unbalanced Journal | **0** |
| Impossible State Occurrence | **0** |
| Recovery Speed (Crash ke Normal) | `< 60 detik` |
| Startup with 100k Queue | `< 30 detik` |
| Merge Payload 500 MB | `< 5 menit` |

---

## 9. ACCEPTANCE RESULT (Lapis Pengujian)

Setiap tes wajib mengeluarkan log metrik (Traceability) alih-alih sekadar "PASS/FAIL":
`[Test ID] | [Status] | [Exec Time] | [Memory Peak] | [Rollback/Retry Count] | [Invariant Status]`

Jika satu tes gagal mempertahankan *Invariant*, kode **DILARANG MASUK PRODUCTION (Release Blocker)**. Lapisan eksekusi:
1. **Unit Test:** `INV-GL-001`, `INV-STOCK-001`, dll (Dieksekusi dalam menit).
2. **Integration Test:** `F-01`, `F-02`, `F-08` (Dieksekusi dalam belasan menit).
3. **Disaster/Chaos Test:** `F-03`, `R-01`, `R-03` (Dieksekusi manual/terjadwal).
