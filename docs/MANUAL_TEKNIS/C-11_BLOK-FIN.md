# MANUAL BOOK TEKNIS — BAB C-11: BLOK FIN (AKUNTANSI UTAMA)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Modul FIN-02 (Jurnal Umum) sudah dibahas detail di `../02_POC_MODUL_FIN-02_JURNAL_UMUM.md`.
Bab ini melengkapi: COA, Transaksi/Kuitansi, Saldo Awal, Periode/Tutup Buku.*

---

## C-11.1 — MASTER COA (ops-04 / OPS-04A, router `routes/coa_api.py`)

| Method | Path | Fungsi |
|---|---|---|
| GET | `/api/coa` | Daftar COA (hierarki parent/leaf) |
| GET | `/api/coa/{kode}/info` | Info akun (kategori, normal balance, kebutuhan sub-ledger) |
| GET | `/api/coa/{kode}/precheck` | Cek dampak sebelum hapus/nonaktifkan akun |
| POST | `/api/coa` | Buat akun baru |
| PUT | `/api/coa/{kode}` | Ubah akun |
| DELETE | `/api/coa/{kode}` | Nonaktifkan (soft-delete; bukan hard delete) |
| PUT | `/api/coa/{kode}/reactivate` | Aktifkan kembali akun nonaktif |
| GET/POST | `/api/coa-categories` (+PUT/DELETE `{id}`) | Kelola kategori akun (normal balance, report_type) |
| GET/POST | `/api/coa/format` & `/api/settings/coa-format` | Format kode COA (mask/panjang) |

Catatan: GET/POST format di `coa_api.py`; import/export COA (OPS-04A) menempel di sini
+ `routes/import_routes.py`. Endpoint CRUD mewajibkan akun leaf untuk pemakaian transaksi
(kontrak V-02, ditegakkan juga oleh `core.settings.assert_leaf_coa`).

## C-11.2 — TRANSAKSI / RIWAYAT & KUITANSI (FIN-03, router `routes/transactions_api.py`)

| Method | Path | Fungsi |
|---|---|---|
| GET | `/api/transactions` | Daftar dokumen transaksi (filter: tanggal, modul, status void) |
| GET | `/api/transactions/next-number` | Nomor dokumen berikutnya (via core/numbering) |
| GET | `/api/transactions/{kode}` | Detail satu dokumen |
| GET | `/api/transactions/{kode}/cash-receipt-preview` | Pratinjau Kuitansi Penerimaan Kas |
| POST | `/api/transactions/{kode}/cash-receipt-print` | Render + rekam cetak (audit) |
| GET | `/api/transactions/{kode}/cash-disbursement-preview` | Pratinjau Bukti Pengeluaran Kas |
| POST | `/api/transactions/{kode}/cash-disbursement-print` | Render + rekam cetak (audit) |
| POST | `/api/transactions` | Buat dokumen kas masuk/keluar (menulis jurnal via journal_service) |
| DELETE | `/api/transactions/{id}` | Void transaksi |
| GET | `/api/transactions/{id}/precheck` | Cek dampak sebelum void |

Semua penulisan uang tetap lewat `write_journal()` — endpoint ini adalah pembungkus
dokumen + kuitansi, bukan jalur tulis jurnal kedua.

## C-11.3 — SALDO AWAL (FIN-04, router `routes/saldo_awal_api.py`)

Kontrak resmi (header file, "LANGKAH 30 / BUG K-2"):
- Periode saldo awal = **tahunan 4-digit `YYYY`**. Format lain DITOLAK (HTTP 400).
- Mesin laporan (`gl_engine/reports.py`), Dashboard KPI, dan Rekonsiliasi Bank membaca
  saldo pembuka berbasis YYYY (fallback legacy `YYYY-01`).

| Method | Path | Fungsi |
|---|---|---|
| GET | `/api/saldo-awal?periode=YYYY` | Daftar saldo awal tahun (join COA + kategori) |
| POST | `/api/saldo-awal` | Upsert baris saldo (ON CONFLICT branch+coa+periode → update); `Idempotency-Key` didukung; ditolak jika sudah dikunci (`saldo_awal_locked:{branch_id}`) |
| DELETE | `/api/saldo-awal/{coa_kode}/{periode}` | Nol-kan baris (bukan delete fisik); ditolak jika terkunci |
| GET | `/api/saldo-awal/{coa_kode}/{periode}/precheck` | Hitung jumlah transaksi journal yang menempel pada akun di tahun tsb |
| POST | `/api/saldo-awal/lock?periode=YYYY` | Kunci: validasi Σ(debit−kredit)=0 dulu; selisih ditolak dengan pesan nominal persis |

Invariant: nilai disimpan `abs(to_sen(...))` — positif absolut, konsisten PSAK.
Lock state per-cabang (`branch_id`).

## C-11.4 — PERIODE & TUTUP BUKU (FIN-09, router `routes/period_routes.py`, FULL FROZEN)

Prefix: `/api/periods` — 14 endpoint. Skema Pydantic: `periode` regex `^\d{4}-\d{2}$`;
`exception_type` hanya `BANK_UNRECONCILED | KASBON_OUTSTANDING`;
`unlock_reason` wajib min. 10 karakter.

### Siklus status periode
```
(init) → open → [lock] → pending approval → [approve] → LOCKED
                                      ↘ [unlock + alasan] → open
```

| Method | Path | Hak akses (`require_permission`) |
|---|---|---|
| GET | `/` , `/status` | — |
| POST | `/init` | `period_init` |
| POST/PUT | `/{periode}/lock` | `period_lock` |
| POST/PUT | `/{periode}/approve` | `period_approve` |
| POST/PUT | `/{periode}/unlock` | `period_unlock` |
| GET | `/exceptions` , `/exceptions/list` | — |
| POST | `/exceptions` | `period_exception_request` |
| POST | `/exceptions/{kode}/decision` | `period_exception_approve` |
| POST | `/exceptions/{kode}/revoke` | `period_exception_revoke` |

### Checklist kunci periode — `evaluate_period_checklist()` (15 blocker)
Blocker yang diperiksa sebelum periode boleh dikunci:
1. Trial Balance zero-sum (Σ debit == Σ kredit, jurnal is_void=0, per branch)
2. Purchase invoices DRAFT/UNPOSTED
3. Sales invoices DRAFT
4. Inventory movements DRAFT
5. Stocktakes DRAFT
6. Payment In DRAFT
7. Payment Out DRAFT
8. Kas kecil PENDING/OUTSTANDING
9. Upah lapangan DRAFT
10. Penggajian bulanan DRAFT
11. Penggajian mingguan DRAFT
12. Jadwal penyusutan aset PENDING (belum diposting)
13. Mutasi bank belum terekonsiliasi tanpa Exception disetujui
14. Konfigurasi saldo kasbon tidak valid
15. Blocker ke-15: rujuk langsung `routes/period_routes.py` `blockers.append` terakhir ⚠️ UNVERIFIED-DETAIL

### Keterkaitan
- Period lock DITEGAKKAN di `core/journal_service._validate()` → `_check_period_lock(c, tanggal)`
  sehingga SEMUA penulisan jurnal (modul mana pun) otomatis terkunci. Router tidak
  melakukan pengecekan sendiri (fix BUG-011).
- Sequence kunci bertahap: approve menuntut N-1 sudah locked (`get_prev_period()`).
- Exception dibuat dengan `evidence_ref` (min 3 char) + `reason` (min 10 char);
  keputusan APPROVED/REJECTED + `decision_note` tercatat.

## C-11.5 — Kaitan antar-komponen FIN (ringkas)
```
saldo_awal (YYYY) ──► gl_engine (saldo pembuka laporan)
journal_api ──► journal_service.write_journal ──► journal_header/lines
transactions_api ──► (dokumen kas + kuitansi) ──► write_journal
period_routes ──► period lock ──► dipakai _check_period_lock di journal_service
coa_api ──► is_leaf/normal_balance ──► dipakai validation_engine (V-02) & laporan
```

---
*Berikutnya: C-12 Blok BNK (Perbankan & Kas) atau C-13 Blok PUR.*


