# AUDIT PRODUCTION READINESS — ERP coffee.co
# Tanggal: 2026-11-21 | Versi: RC29-v9 / DBV-87

> **Metode:** Pembacaan langsung seluruh berkas `.py` backend oleh AI Agent (Mode Review / Detektif)
> **Cakupan:** 78 berkas backend — **48/48 (100%) router aktif di `GL_ROUTERS` + `AUTH_ROUTER`**, seluruh service `core/`, `gl_engine/`, `payroll/`, `banking/`, dan `rab/`
> **Total Temuan Terverifikasi:** **120** (28 KRITIS, 44 TINGGI, 39 SEDANG, 9 RENDAH)
> **Status:** **SELESAI 100%** — Seluruh berkas yang sebelumnya gagal (quota error) telah selesai diaudit langsung. **0 berkas gagal diaudit.**

---

## DAFTAR ISI

1. [KOREKSI TEMUAN & CATATAN ARSITEKTUR](#koreksi-temuan)
2. [TEMUAN KRITIS (28)](#-kritis-28-temuan)
3. [TEMUAN TINGGI (44)](#-tinggi-44-temuan)
4. [TEMUAN SEDANG (39)](#-sedang-39-temuan)
5. [TEMUAN RENDAH (9)](#-rendah-9-temuan)
6. [OBSERVASI POSITIF](#observasi-positif)
7. [DAFTAR BERKAS YANG SUDAH DIAUDIT](#daftar-berkas-yang-sudah-diaudit)
8. [DAFTAR BERKAS YANG GAGAL / BELUM DIAUDIT](#daftar-berkas-yang-gagal--belum-diaudit)
9. [POLA LINTAS-MODUL](#pola-lintas-modul-cross-cutting)
10. [REKOMENDASI TINDAKAN](#rekomendasi-tindakan)

---

## KOREKSI TEMUAN

### 1. ~~Idempotency-Key tidak dikirim dari Frontend~~ → SALAH, DICABUT

**Klaim awal:** Frontend tidak mengirim header `Idempotency-Key`.

**Fakta setelah verifikasi:**
File `frontend-v2/src/api/client.js` baris 119–124:
```javascript
if (method === 'POST' || method === 'PUT' || method === 'PATCH') {
    try {
      opts.headers['Idempotency-Key'] = crypto.randomUUID();
    } catch {
      opts.headers['Idempotency-Key'] = Date.now().toString(36) + Math.random().toString(36).substr(2);
    }
}
```
Header `Idempotency-Key` **sudah diinjeksikan otomatis** di lapisan HTTP client untuk setiap request mutasi.

### 2. Catatan Arsitektur Auth/RBAC Terpusat (Pencegahan False Positive)

Seluruh router yang terdaftar pada `GL_ROUTERS` di `routes/__init__.py` (kecuali `/api/health`) secara otomatis menerima dependency `Depends(get_current_user)` dan `require_module(module_key)` pada saat registrasi di `main.py` baris 222–237. Selain itu, fungsi `_apply_t06_get_guards()` (`routes/__init__.py` baris 168–399) menyuntikkan guard baca `require_module_view(...)` secara terpusat ke endpoint `GET` pada file-file `[FULL FROZEN FILE]` (`reports_router`, `arus_kas_router`, `import_router`, `branches_router`, `fixed_asset_router`, `payroll_tax_report_router`, `coa_router`, dll.). Oleh karena itu, ketiadaan `Depends(get_current_user)` di signature fungsi route individual **BUKAN** celah autentikasi; laporan ini hanya mencatat celah auth/RBAC riil yang lolos dari lapisan terpusat tersebut (seperti K-12, K-15, T-39).

---

## 🔴 KRITIS (28 Temuan)

---

### K-01: Jebakan Migrasi Skema — Aplikasi Crash Saat Database Produksi Perlu Diubah

- **File:** `core/db_adapter.py` baris 78–124; `migrations/runner.py` baris 7–9
- **Severity:** KRITIS (Arsitektural)
- **Category:** Schema Migration Trap

**Bukti Kode:**

`migrations/runner.py` baris 7–9:
```python
# Kontrak Sistem:
# 1. Selalu DB baru. Tidak ada migrasi, tidak ada ALTER, tidak ada chain.
# 2. Jika DB aktif terdeteksi → STOP. Tidak ada penimpaan data.
```

`core/db_adapter.py` baris 88–124:
```python
actual_version = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()[0]
defects = []
if actual_version != SCHEMA_VERSION_INT:
    defects.append(f"schema_version={actual_version!r}, target={SCHEMA_VERSION_INT}")

required_columns = {
    "bank_statement_imports": {"kode", "account_id", "branch_id"},
    "kasbon": {"kode", "ref_bank_index", "branch_id"},
    # ...
}
for table_name, expected in required_columns.items():
    missing = sorted(expected - actual)
    if missing:
        defects.append(f"{table_name} kehilangan kolom {', '.join(missing)}")

if defects:
    raise RuntimeError(
        f"Database tidak kompatibel dengan DBV-{SCHEMA_VERSION_INT}: "
        + "; ".join(defects)
        + ". Tidak ada auto-migration. Gunakan salinan/backup dan proses migrasi terkontrol."
    )
```

**Mekanisme:** Arsitektur *Single Foundation* tanpa mesin migrasi otomatis. Jika skema perlu kolom baru setelah data riil masuk, database tidak bisa direset (data riil hilang) dan kode tidak bisa ALTER TABLE (dilarang arsitektur). Satu-satunya jalur = prosedur ETL manual.

**Dampak Produksi:** Deadlock arsitektural saat ada kebutuhan kolom baru untuk PSAK.

---

### K-02: Saldo Awal Single-Row POST Bypass Zero-Sum Check

- **File:** `routes/saldo_awal_api.py` baris 128–144
- **Severity:** KRITIS (Integritas Akuntansi)
- **Category:** Zero-Sum Invariant Breach

**Bukti Kode:**
```python
# Jalur single-item (SaldoAwalBody):
else:
    val_periode = _validate_periode_yyyy(b.periode)
    check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
    assert_leaf_coa(c, b.coa_kode, 'COA Saldo Awal')
    c.execute("INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,updated_at,updated_by) ...")
    # TIDAK ADA validasi total_dr == total_cr !!!
```

**Mekanisme:** Jalur `SaldoAwalBatchBody` memiliki validasi `total_dr == total_cr`, tapi jalur single-item `SaldoAwalBody` langsung INSERT tanpa validasi keseimbangan.

**Dampak Produksi:** Saldo pembuka GL tidak seimbang (Debit ≠ Kredit), merusak Neraca dan Trial Balance.

---

### K-03: Saldo Awal DELETE Merusak Keseimbangan Buku Besar

- **File:** `routes/saldo_awal_api.py` baris 148–163
- **Severity:** KRITIS (Integritas Akuntansi)
- **Category:** Unbalanced Ledger Mutation

**Bukti Kode:**
```python
@router.delete("/api/saldo-awal/{coa_kode}/{periode}")
def del_saldo_awal(coa_kode: str, periode: str):
    ...
    c.execute("UPDATE saldo_awal SET debit=0, kredit=0, updated_at=?, updated_by='system' WHERE branch_id=? AND coa_kode=? AND periode=?", (now, branch_id, coa_kode, val_periode))
    # TIDAK ADA verifikasi apakah sisa akun tetap seimbang setelah reset
```

**Mekanisme:** Menghapus saldo satu akun tanpa memverifikasi sisa akun tetap seimbang.

**Dampak Produksi:** Neraca saldo pembuka dalam kondisi defisit/surplus permanen yang tidak terdeteksi.

---

### K-04: Saldo Awal Lock Key Tanpa Periode — Multi-Year Denial of Service

- **File:** `routes/saldo_awal_api.py` baris 42–43
- **Severity:** KRITIS (Desain Lock)
- **Category:** Lock Scope Defect

**Bukti Kode:**
```python
def _lock_key(branch_id: int) -> str:
    return f"saldo_awal_locked:{branch_id}"
    # SEHARUSNYA: f"saldo_awal_locked:{branch_id}:{periode}"
```

**Mekanisme:** Setting key hanya di-key oleh `branch_id`, tanpa `periode`. `POST /api/saldo-awal/lock?periode=2025` → set `saldo_awal_locked:{branch_id} = '1'`.

**Dampak Produksi:** Mengunci saldo awal satu tahun fiskal = mengunci SELURUH tahun fiskal berikutnya (2026, 2027, dst.) untuk cabang tersebut. Memblokir roll-forward saldo pembuka tahunan.

---

### K-05: Customer DP — Negative PPh Exploit (Inflasi Kas Fiktif)

- **File:** `routes/customer_dp_api.py` baris 132–140, 722–744
- **Severity:** KRITIS (Integritas Moneter)
- **Category:** Negative Money Exploit

**Bukti Kode:**
```python
class PostCustomerDPBody(BaseModel):
    tanggal: Optional[str] = None
    ...
    potongan_pph: Optional[Decimal] = None
    # TIDAK ADA validator >= 0

# Saat posting:
if b and b.potongan_pph is not None:
    potongan_pph_sen = to_sen(b.potongan_pph)
net_bank_sen = nominal_total_sen - potongan_pph_sen
# Jika potongan_pph NEGATIF → net_bank_sen > nominal_total_sen
```

**Mekanisme:** `PostCustomerDPBody` tanpa validator `>= 0` pada `potongan_pph`. `net_bank_sen = nominal - potongan_pph` membengkak jika potongan_pph negatif.

**Dampak Produksi:** Debit kas/bank dengan dana fiktif yang melebihi nominal DP, baris pajak negatif merusak GL dan rekonsiliasi bank.

---

### K-06: Customer DP — Race Condition pada Alokasi (Missing Lock)

- **File:** `routes/customer_dp_api.py` baris 881–904
- **Severity:** KRITIS (Concurrency)
- **Category:** Missing lock_transaction_key

**Bukti Kode:**
```python
def _apply_dp_core(c, b: ApplyDPBody, actor: str) -> dict:
    dp_hdr = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (b.dp_kode,)).fetchone())
    ...
    alokasi_sen = to_sen(b.nominal_alokasi)
    sisa_dp_sen = _get_dp_sisa(c, b.dp_kode)
    # TIDAK ADA c.lock_transaction_key(f"customer-dp:{b.dp_kode}")
    # TIDAK ADA c.begin_write()
```

**Mekanisme:** `_apply_dp_core` membaca sisa DP tanpa lock. Dua request paralel baca sisa yang sama → double-spending.

**Dampak Produksi:** Over-alokasi saldo DP pelanggan melampaui nominal deposit riil.

---

### K-07: Petty Cash — Refund Global Race Condition (Missing Lock)

- **File:** `routes/petty_cash_api.py` baris 1602–1645
- **Severity:** KRITIS (Concurrency)
- **Category:** Missing lock_transaction_key

**Bukti Kode:**
```python
@router.post("/refund-global")
def refund_global(b: PettyCashGlobalRefundBody, ...):
    with db() as c:
        def _do_action():
            open_docs = c.execute(f"SELECT index_id, nominal, tanggal FROM petty_cash WHERE {cond} ...").fetchall()
            # TIDAK ADA c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")
            # Berbeda dari 'pertanggungjawaban' yang SUDAH BENAR pakai lock
```

**Mekanisme:** `refund_global` drains floating balances tanpa lock (berbeda dari `pertanggungjawaban` yang sudah benar).

**Dampak Produksi:** Concurrent `refund_global` + `pertanggungjawaban` untuk orang yang sama → double-drain → saldo kasbon negatif.

---

### K-08: Payroll Payment — Void Race Condition (Duplicate Reversal Journals)

- **File:** `payroll/services/payroll_payment_service.py` baris 566–593
- **Severity:** KRITIS (Integritas GL)
- **Category:** Missing lock_transaction_key / Race Condition

**Bukti Kode:**
```python
# void():
payment = Repo.get_payment(c, kode, get_current_branch_id(c))
...
if payment['status'] == 'POSTED':
    void_journal(c, payment['journal_kode'], 'Void pembayaran payroll', user_id)
c.execute("UPDATE payment_out_header SET status='VOID' WHERE kode=?", (kode,))
# TIDAK ADA c.begin_write() atau c.lock_transaction_key(f"payment_out:{kode}")
```

**Mekanisme:** Dua request bisa sama-sama membaca `status='POSTED'` sebelum salah satu memperbarui status.

**Dampak Produksi:** Duplikat jurnal pembalik (reversal) di General Ledger → saldo buku besar rusak ganda.

---

### K-09: Payroll Payment — Draft Race Condition (Double Allocation Beyond 100%)

- **File:** `payroll/services/payroll_payment_service.py` baris 447–474
- **Severity:** KRITIS (Concurrency)
- **Category:** Missing lock_transaction_key / begin_write

**Bukti Kode:**
```python
# create_draft():
outstanding = target['nominal_hak'] - Repo.posted_allocation_sen(...) - Repo.draft_allocation_sen(...)
if to_sen(line.nominal) > outstanding:
    raise HTTPException(409, f"Alokasi {target_kode} melebihi sisa hutang...")
kode = generate_kode(c, 'payment', transaction_date=body.tanggal)
...
c.execute("""INSERT INTO payment_out_header...
# TIDAK ADA c.begin_write() atau lock pada target payroll lines
```

**Mekanisme:** Dua draft bisa mengklaim hutang yang sama melampaui 100% karena tidak ada serialisasi.

**Dampak Produksi:** Over-alokasi draft pembayaran gaji, bayar lebih dari hutang.

---

### K-10: Inventory Valuation — Branch Isolation COGS Zero Bypass

- **File:** `core/inventory_valuation.py` baris 1134–1148
- **Severity:** KRITIS (Integritas Akuntansi)
- **Category:** Branch Isolation / False COGS Zero

**Bukti Kode:**
```python
wa_lama = item["harga_beli_wa"] or 0  # dari tabel GLOBAL inv_items
if wa_lama <= 0:
    wa_lama = get_valuation_unit_cost_sen(c, item["kode"], branch_id)
if wa_lama <= 0 and item.get("jenis") == 'FISIK':
    raise HTTPException(400, f"Item '{item['kode']}' memiliki WA Rp 0...")
# Jika Cabang A punya WA > 0, Cabang B lolos validasi tapi HPP = 0
```

**Mekanisme:** `harga_beli_wa` dibaca dari master global `inv_items` (lintas cabang). Jika Cabang A pernah beli → WA > 0 → Cabang B lolos validasi → HPP = 0 karena valuasi lokal = 0.

**Dampak Produksi:** Barang keluar gudang Cabang B tanpa COGS tercatat → distorsi laba rugi (PSAK 14).

---

### K-11: Hardcoded Production Kill-Switch (Time Bomb Juni 2027 & Clock-Skew Exit)

- **File:** `main.py` baris 87–102 (`verify_license_time`)
- **Severity:** KRITIS (Availability / Business Continuity)
- **Category:** Hardcoded Kill-Switch

**Bukti Kode:**
```python
if now.year > 2027 or (now.year == 2027 and now.month > 6):
    sys.exit(1)
...
if db_mtime > current_timestamp + 86400:
    sys.exit(1)
```

**Mekanisme:** Server berhenti paksa (`sys.exit(1)`) tanpa pesan error ke UI setelah Juni 2027, atau kapan saja timestamp berkas DB lebih maju >24 jam dari jam OS (terjadi saat migrasi DB antar mesin dengan beda zona waktu / drift NTP).

**Dampak Produksi:** Seluruh aplikasi ERP mati mendadak di produksi tanpa peringatan pada Juli 2027 atau saat pindah server.

---

### K-12: Unauthenticated Public Static Mounts (`/config`, `/uploads`, `/db-test`)

- **File:** `main.py` baris 245–246, 306–312
- **Severity:** KRITIS (Keamanan / Kebocoran Data)
- **Category:** Broken Access Control

**Bukti Kode:**
```python
app.mount("/config", StaticFiles(directory=CONFIG_DIR), name="config")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
...
@app.get("/db-test") / @app.get("/db_test.html")
```

**Mekanisme:** Mount statis dan rute diagnostik dipasang di luar `GL_ROUTERS`, sehingga melewati `Depends(get_current_user)`. Siapa pun di jaringan lokal/LAN dapat mengunduh `db_config.json`, `ui_settings.json`, `numbering_defaults.json`, serta seluruh berkas unggahan di `/uploads/` (termasuk foto KTP karyawan/tukang dan bukti transaksi).

**Dampak Produksi:** Kebocoran PII (KTP), konfigurasi path database, dan eksposur endpoint diagnostik ke pengguna tanpa autentikasi.

---

### K-13: Device-Mismatch Session Revocation Selalu Di-Rollback di `/api/auth/heartbeat`

- **File:** `routes/auth_api.py` baris 575–580
- **Severity:** KRITIS (Keamanan Sesi)
- **Category:** Transaction Rollback Bug

**Bukti Kode:**
```python
with db() as c:
    ...
    c.execute("UPDATE sessions SET revoked = 1, revoked_reason = 'device-mismatch' WHERE session_id = ?", (sid,))
    raise HTTPException(401, ...)
```

**Mekanisme:** `with db() as c:` otomatis menjalankan `rollback()` setiap kali exception (termasuk `HTTPException`) dilempar. Berbeda dengan `core/auth.py:133` yang memanggil `c.raw_conn().commit()` sebelum raise, `heartbeat()` tidak melakukan commit eksplisit.

**Dampak Produksi:** Sesi yang dibajak dari perangkat berbeda tidak pernah dicabut di database dan tetap aktif untuk request berikutnya.

---

### K-14: Contractor Billing — Missing Retention Cap Validation (Over-Claim Exploit) & Race Conditions

- **File:** `routes/contractor_billing_api.py` baris 1040, 1142, 1506, 1783, 2579–2783
- **Severity:** KRITIS (Integritas Finansial & Concurrency)
- **Category:** Missing Validation + Missing Lock

**Bukti Kode:**
```python
# post_retention_claim (baris 2620):
if body.nominal_retensi_sen <= 0:
    raise HTTPException(400, ...)
# TIDAK ADA validasi body.nominal_retensi_sen <= int(inv["retensi_potongan_sen"])!

# create_contractor_billing (1040), post_contractor_billing (1506),
# void_contractor_billing (1783), post_retention_claim (2579):
# SELURUHNYA tanpa c.lock_transaction_key(...) dan tanpa c.begin_write() / Idempotency-Key
# (meski verify_kwitansi_outstanding di baris 331 memakai kwt_lock_{kw_kode})
```

**Mekanisme:** (1) `post_retention_claim` tidak memvalidasi nominal klaim terhadap `retensi_potongan_sen` aktual pada termin, sehingga klaim Rp 1 miliar pada termin ber-retensi Rp 0 tetap lolos dan menjurnal AR + PPN fiktif. (2) Tanpa `lock_transaction_key`, dua request paralel pada `/post` dapat menduplikasi jurnal & double-drain DP; `/retention-claim` paralel melewati guard `is_retensi_claimed == 1`; `/void` beradu dengan pelunasan (`kwt_lock_{kw_kode}`); `create` beradu pada plafon kontrak & draft numbering `SELECT kode ... DESC LIMIT 1` (baris 1142).

**Dampak Produksi:** Piutang fiktif, klaim retensi ganda, jurnal termin ganda, dan potensi saldo DP proyek negatif.

---

### K-15: Settings & Numbering — Missing `require_reserved_role()` pada Endpoint Admin/OS Berbahaya

- **File:** `routes/settings_api.py` baris 739–789, 1067–1095
- **Severity:** KRITIS (Privilege Escalation / Destructive Ops)
- **Category:** Broken Access Control

**Bukti Kode:**
```python
# GET /api/settings/db-config (1062) & GET /api/settings/browse (1084) memakai require_reserved_role()
# NAMUN endpoint tulis berikut TIDAK memakai require_reserved_role():
@router.put("/api/numbering-rules/{entity_name}")       # baris 739
@router.post("/api/numbering-rules/bulk-reset")         # baris 775
@router.post("/api/settings/db-config")                 # baris 1067
@router.post("/api/settings/ensure-folder")             # baris 1089
```

**Mekanisme:** Pengguna non-admin yang hanya memiliki izin tulis modul `settings` dapat mengubah path file database aktif, membuat direktori sembarang pada filesystem OS, atau me-reset seluruh counter penomoran dokumen ke `0`.

**Dampak Produksi:** Pengambilalihan konfigurasi DB, manipulasi filesystem server, dan tabrakan nomor dokumen masif akibat reset counter.

---

### K-16: Live SQLite WAL File Copy Merusak Backup Produksi + Disk Leak

- **File:** `routes/misc_api.py` baris 191–203; `routes/admin_routes.py` baris 1117–1134
- **Severity:** KRITIS (Data Loss / Backup Corruption)
- **Category:** Unsafe File Copy on Active WAL DB

**Bukti Kode:**
```python
# routes/misc_api.py:191-203 (backup_db):
shutil.copy2(DB_PATH, backup_path)  # Tidak menyalin -wal/-shm, tidak memakai conn.backup()

# routes/admin_routes.py:1117-1134 (db_audit_download):
return FileResponse(DB_PATH, ...)   # Mengirim file mentah saat SQLite WAL aktif menulis
```

**Mekanisme:** SQLite berjalan dalam `PRAGMA journal_mode=WAL`. Menyalin berkas `.db` secara langsung saat transaksi berjalan meninggalkan halaman yang belum di-checkpoint di `-wal` atau menghasilkan salinan korup (*database disk image is malformed*). Selain itu, berkas `backup_{ts}.db` di `misc_api.py` tidak pernah dibersihkan.

**Dampak Produksi:** Backup produksi korup atau kehilangan transaksi terakhir saat dibutuhkan untuk disaster recovery; disk server penuh perlahan.

---

### K-17: Arbitrary Raw SQL Execution via `c.executescript(body.sql)`

- **File:** `routes/admin_routes.py` baris 1136–1148 (`POST /api/admin/db-audit/apply-patch`)
- **Severity:** KRITIS (Integritas Database & Audit)
- **Category:** Uncontrolled Raw SQL Execution

**Bukti Kode:**
```python
@router.post("/api/admin/db-audit/apply-patch")
def apply_db_audit_patch(body: ...):
    ...
    c.executescript(body.sql)
```

**Mekanisme:** Menjalankan string SQL bebas via `executescript()`. Di SQLite Python, `executescript()` memicu `COMMIT` implisit sebelum eksekusi sehingga **tidak atomik** jika statement di tengah gagal (bertentangan dengan komentar atomisitas di baris 1143). Juga melewati seluruh guard bisnis (`audit_log`, `period_lock`, `zero-sum`).

**Dampak Produksi:** Mutasi setengah jadi (partial apply) yang merusak konsistensi GL tanpa jejak audit jika terjadi kesalahan SQL.

---

### K-18: `import_saldo_awal` — Period-Lock Check Mati + Tanpa Zero-Sum Balance Check

- **File:** `routes/admin_routes.py` baris 950–1011
- **Severity:** KRITIS (Integritas Akuntansi)
- **Category:** Dead Guard + Unbalanced Ledger

**Bukti Kode:**
```python
# baris 983:
locked = c.execute("SELECT status FROM period_lock WHERE periode = ?", (periode,)).fetchone()
# `periode` di sini adalah 4-karakter 'YYYY' (misal '2026'),
# sedangkan tabel period_lock menyimpan format 'YYYY-MM' dan berkolom branch_id!
# Selain itu, tidak ada pengecekan SUM(debit) == SUM(kredit) sebelum commit.
```

**Mekanisme:** Query `period_lock` tidak pernah cocok karena ketidakcocokan format (`YYYY` vs `YYYY-MM`) dan ketiadaan filter `branch_id`. Impor Excel saldo awal juga tidak memverifikasi keseimbangan total debet vs kredit, men-hardcode `"admin-import"`, dan melewatkan `write_audit`.

**Dampak Produksi:** Saldo awal tahun terkunci tetap bisa ditimpa secara diam-diam dengan neraca tidak seimbang tanpa jejak audit.

---

### K-19: Kasbon — Double-Disburse Race Condition

- **File:** `payroll/services/kasbon_service.py` baris 240–311 (`post_kasbon`), 360–425 (`disburse_kasbon`)
- **Severity:** KRITIS (Concurrency / Integritas GL)
- **Category:** Missing lock_transaction_key

**Bukti Kode:**
```python
# disburse_kasbon (360-425):
# Membaca status DRAFT -> update ke POSTED -> write_journal(...)
# TANPA c.lock_transaction_key(f"kasbon:{kode}")
```

**Mekanisme:** Dua request pencairan paralel pada dokumen kasbon DRAFT yang sama dapat sama-sama lulus pengecekan status dan menulis dua jurnal pencairan kas/bank ke Buku Besar. Jalur direct disburse di `post_kasbon` juga tidak mengunci saldo kasbon personel.

**Dampak Produksi:** Pencairan ganda di GL dan penggandaan piutang kasbon karyawan/tukang.

---

### K-20: Payroll (`gaji`, `upah`, `gaji_mingguan`) — Post/Void Race Condition & Duplicate Draft Numbering

- **File:** `payroll/services/gaji_service.py` baris 819–954; `payroll/services/upah_service.py` baris 750–889; `payroll/services/gaji_mingguan_service.py` baris 33–50, 228–363
- **Severity:** KRITIS (Concurrency / Integritas GL)
- **Category:** Missing Lock / Race Condition

**Bukti Kode:**
```python
# put_gaji / del_gaji (gaji_service.py:819-954)
# put_upah / del_upah (upah_service.py:750-889)
# put_gaji_mingguan / del_gaji_mingguan (gaji_mingguan_service.py:228-363)
# SELURUHNYA tanpa c.lock_transaction_key(...) dan tanpa c.begin_write()!
# _generate_draft_gaji_mingguan_kode (baris 38): SELECT kode ... LIKE ... ORDER BY DESC LIMIT 1 tanpa lock
```

**Mekanisme:** `PUT` ke status `Posted` secara paralel dapat menulis jurnal beban & hutang gaji ganda. `DELETE` (void) dapat beradu dengan `payroll_payment_service` sehingga dokumen yang baru saja dibayar tetap ter-void. Penomoran draft gaji mingguan via `MAX LIKE` tanpa lock rawan tabrakan unik.

**Dampak Produksi:** Beban gaji dan hutang gaji tercatat ganda di Buku Besar, atau dokumen yang sudah dibayar berstatus VOID.

---

### K-21: Direct Cash Sale (POS) — Double-Void & Create Race Condition

- **File:** `routes/direct_sales_api.py` baris 256, 908–1014
- **Severity:** KRITIS (Concurrency / Stok & GL)
- **Category:** Missing Lock

**Bukti Kode:**
```python
# void_direct_cash_sale (baris 908-1014):
# Cek status == 'VOID' TANPA c.lock_transaction_key(f"direct-sale:{kode}") sebelum reversal
# create_direct_cash_sale (baris 256): tanpa c.begin_write() / lock
```

**Mekanisme:** Dua request void paralel pada transaksi POS yang sama dapat sama-sama melewati guard `status == 'VOID'`, memicu pengembalian stok ganda, jurnal reversal ganda, dan reversal tax ledger ganda.

**Dampak Produksi:** Inflasi stok gudang dan duplikasi jurnal pembalik penjualan tunai.

---

### K-22: Fixed Asset — Double-Depreciation & Double-Disposal Race Condition

- **File:** `routes/fixed_asset_api.py` baris 254–314 (`del_fixed_asset`), 432–494 (`post_depreciation`)
- **Severity:** KRITIS (Concurrency / Integritas GL)
- **Category:** Missing Lock

**Bukti Kode:**
```python
# post_depreciation (432-494) & del_fixed_asset (254-314):
# Membaca status jadwal / aset dan langsung memanggil write_journal(...)
# TANPA c.lock_transaction_key(...) dan TANPA c.begin_write()
```

**Mekanisme:** Eksekusi paralel posting depresiasi bulanan atau disposal aset dapat melewati pengecekan status dan menjurnal beban/akumulasi penyusutan atau rugi/laba pelepasan aset dua kali.

**Dampak Produksi:** Akumulasi penyusutan melampaui nilai perolehan aset dan distorsi Laba Rugi.

---

### K-23: Inventory Movement & Stocktake — Double-Void Race Condition & Cross-Location Stock Corruption

- **File:** `routes/inventory_return_api.py` baris 312–420; `routes/inventory_api.py` baris 1351–1518 (`_void_movement_core`), 1759/1795/1847/1853 (`_post_stocktake_core`), 1941–2039 (`void_stocktake`)
- **Severity:** KRITIS (Integritas Stok & Valuasi)
- **Category:** Missing Lock + Location Mismatch Bug

**Bukti Kode:**
```python
# 1) void_project_material_return (inventory_return_api.py:312),
#    _void_movement_core (inventory_api.py:1351),
#    void_stocktake (inventory_api.py:1941):
#    TIDAK mengunci c.lock_transaction_key(...) sebelum memeriksa status == 'VOID' / memulihkan stok!

# 2) _post_stocktake_core (inventory_api.py:1759 vs 1795 & 1853):
line_loc = _resolve_stocktake_line_location(ln.get("location_kode"), location_kode)  # DIHITUNG TAPI TIDAK DIPAKAI!
...
"SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
(item_kode, location_kode, branch_id)  # Memakai header location_kode, bukan line_loc!
adjust_location_stock_balance(..., location_kode=location_kode, ...)  # Memotong lokasi header, bukan line_loc!
```

**Mekanisme:** (1) Request void paralel pada mutasi inventori, retur proyek, atau stocktake dapat memicu pembalikan valuasi dan saldo stok ganda. (2) Pada stocktake multi-lokasi, `create_stocktake` (baris 1618), `update_stocktake` (baris 1701), dan `void_stocktake` (baris 1997) menggunakan `line_loc`, tetapi `_post_stocktake_core` mengabaikan `line_loc` dan selalu memotong stok dari lokasi header `location_kode`.

**Dampak Produksi:** Saldo stok antar-gudang melenceng permanen (gudang A terpotong, gudang B dipulihkan saat void) dan potensi duplikasi pembalikan stok/HPP.

---

### K-24: Inventory `GET /inv/items/{kode}` — Runtime Crash 500 (Query pada Koneksi DB Tertutup)

- **File:** `routes/inventory_api.py` baris 498–527 (`get_item`)
- **Severity:** KRITIS (Runtime Crash 500)
- **Category:** Indentation / Closed Connection Bug

**Bukti Kode:**
```python
with db() as c:
    ...
    r = row(c.fetchone())
if not r:
    raise HTTPException(status_code=404, ...)
has_transaction = c.execute("""SELECT 1 FROM inv_movement_lines ...""", ...).fetchone()  # BARIS 514 — DI LUAR `with db() as c:`!
```

**Mekanisme:** Blok `with db() as c:` berakhir pada baris 509 sehingga koneksi SQLite langsung ditutup. Baris 514 tetap memanggil `c.execute(...)` di luar context manager karena salah indentasi.

**Dampak Produksi:** Setiap pemanggilan `GET /inv/items/{kode}` langsung crash dengan `ProgrammingError: Cannot operate on a closed database` (HTTP 500).

---

### K-25: PDF Print RAB & Surat Jalan Mutasi — Runtime Crash 500 (`TypeError` Signature Mismatch)

- **File:** `routes/report_pdf_api.py` baris 1341–1358 (`print_rab_estimate`), 1562–1581 (`print_movement_voucher`); dibandingkan `core/audit_service.py` baris 131–142
- **Severity:** KRITIS (Runtime Crash 500 + Broken Audit)
- **Category:** Broken Function Signature + Hardcoded Actor

**Bukti Kode:**
```python
# routes/report_pdf_api.py:1348-1355 & 1569-1576:
rendered, audit = render_and_record_document(
    c, "rab_version", version_kode,
    user_id=1,
    reason="Cetak RAB Estimate",
    render_callback=...
)
# Definisi aktual core/audit_service.py:131-142:
def render_and_record_document(
    c, *, source_table: str, document_type: str, document_kode: str,
    branch_id: int, printed_by: str, render_callback,
    output_format: str = "PDF", metadata: dict | None = None,
):
```

**Mekanisme:** Kedua endpoint cetak resmi mengirim 3 argumen posisional dan keyword fiktif (`user_id=1`, `reason=...`) ke fungsi yang hanya menerima 1 argumen posisional (`c`) dan parameter keyword-only wajib (`source_table`, `document_type`, `document_kode`, `branch_id`, `printed_by`). Selain itu, keduanya tidak mengambil identitas user aktif (men-hardcode `generated_by = "System"`).

**Dampak Produksi:** `POST /api/rab/versions/{kode}/pdf-print` dan `POST /api/inventory/movements/{kode}/voucher-print` **100% gagal (HTTP 500 `TypeError`)** di setiap pemanggilan.

---

### K-26: Export PDF Master Data (`MASTER_DATA_CONFIG`) — Runtime Crash `KeyError`, Kolom Salah, & 0-Row di Cabang

- **File:** `routes/report_pdf_api.py` baris 1916–2154 (`get_master_data_report_pdf`)
- **Severity:** KRITIS (Runtime Crash 500 + Data Salah + Multi-Branch Broken)
- **Category:** Schema Column Drift + Multi-Branch Master Bug

**Bukti Kode:**
```python
# Baris 2064-2070 (bank-account) — kolom riil bank_accounts adalah `bank_nama` & `nama_rekening` (lihat baris 1765!):
"mapper": lambda r: {
    "nama_bank": r["nama_bank"],       # KeyError: 'nama_bank'!
    "atas_nama": r["atas_nama"],       # KeyError: 'atas_nama'!
}
# Baris 2098-2102 (saldo-awal) — kolom riil adalah `kredit`:
"credit": r.get("credit", 0)           # Selalu Rp 0!
# Baris 1947 & 1964 (vendor/customer) — kolom riil adalah `no_telp` (lihat baris 2164 & 2512):
"telepon": r.get("telepon") or "-"     # Selalu "-"!
# Baris 2120 (semua domain master):
query = f"SELECT * FROM {config['table']} WHERE branch_id = ? ORDER BY {config['order']}"
```

**Mekanisme:** (1) Domain `bank-account` langsung crash HTTP 500 `KeyError`. (2) Domain `saldo-awal` menampilkan kolom Kredit = Rp 0 pada seluruh baris; `vendor`/`customer` menampilkan telepon kosong `"-"` pada seluruh baris. (3) Karena master data (`coa`, `vendors`, `customers`, `employees`, `workers`, `inv_items`) menyimpan `branch_id = head_branch_id`, filter `WHERE branch_id = current_branch_id` mengembalikan **0 baris** di seluruh node cabang.

**Dampak Produksi:** Ekspor PDF master data gagal total pada rekening bank, salah angka pada saldo awal, dan kosong total pada seluruh cabang.

---

### K-27: RAB `DELETE /api/rab/items/{item_kode}` — Dead Recalculation Bug (Total RAB Permanen Inflasi)

- **File:** `rab/routes.py` baris 302–315; `rab/services.py` baris 42–56
- **Severity:** KRITIS (Integritas Kalkulasi Anggaran)
- **Category:** Logic Order Bug

**Bukti Kode:**
```python
# rab/routes.py:313-314:
repo.delete_item(conn, item_kode)
svc.recalculate_full_chain(conn, item_kode, user['id'])

# rab/services.py:42-46:
def recalculate_full_chain(conn, item_kode: str, updated_by: int) -> None:
    item = repo.get_item_by_kode(conn, item_kode)
    if not item:
        return  # SELALU RETURN DI SINI KARENA ITEM SUDAH DIHAPUS!
```

**Mekanisme:** `delete_item` menghapus baris item dari `rab_item` terlebih dahulu, baru memanggil `recalculate_full_chain(conn, item_kode)`. Karena baris sudah tiada, `get_item_by_kode` selalu mengembalikan `None` dan fungsi berhenti tanpa menghitung ulang subtotal kelompok, subtotal fase, maupun `total_rab`.

**Dampak Produksi:** Setiap penghapusan item pekerjaan RAB meninggalkan nilai `subtotal` dan `total_rab` menggelembung permanen dari nilai riil.

---

### K-28: Modul RAB — Cross-Branch IDOR Total & Double-Approve Race Condition

- **File:** `rab/routes.py` baris 114–443; `rab/services.py` baris 109–129; `rab/repositories.py` baris 116–391
- **Severity:** KRITIS (Keamanan Multi-Cabang & Concurrency)
- **Category:** Missing Branch Isolation + Missing Lock

**Bukti Kode:**
```python
# rab/routes.py:114-173 & rab/repositories.py:116-209:
# get_project_detail, update_project, delete_project, create_version, approve_version,
# get_full_rab_hierarchy, get_rekap_rab, serta SEMUA endpoint fase/kelompok/item/komponen
# TIDAK memfilter branch_id sama sekali (hanya WHERE kode = ?)!

# rab/services.py:118-129 (approve_version):
existing_approved = repo.get_approved_version(conn, version['project_kode'])
if existing_approved:
    raise ValueError(...)
repo.approve_version(conn, version_kode, approved_by, catatan)
# TANPA conn.lock_transaction_key / conn.begin_write()!
```

**Mekanisme:** (1) Seluruh operasi baca/ubah/hapus RAB berdasarkan `project_kode`, `version_kode`, `fase_kode`, `kelompok_kode`, `item_kode`, dan `komponen_kode` tidak memeriksa kecocokan `branch_id` node aktif. (2) `approve_version` tidak menggunakan lock sehingga dua request paralel pada V1 dan V2 dapat menyetujui dua versi RAB sekaligus untuk proyek yang sama; `create_version` juga membaca `MAX(nomor_versi)` tanpa lock.

**Dampak Produksi:** Kebocoran dan perusakan data RAB antar-cabang, serta potensi dua versi anggaran APPROVED bersamaan pada satu proyek.

---

## 🟠 TINGGI (44 Temuan)

---

### T-01: SQLite Single-Writer Lock Contention

- **File:** `core/db_adapter.py` baris 131–136
- **Severity:** TINGGI (Engine Limitation)
- **Category:** Database Concurrency

**Bukti Kode:**
```python
conn = _driver.connect(active_path, isolation_level="IMMEDIATE", timeout=30.0)
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("PRAGMA busy_timeout = 30000")
```

**Mekanisme:** SQLite single-writer model. `IMMEDIATE` lock + 30 detik timeout. Di jam sibuk, 5+ user menulis bersamaan → antrian serial → timeout.

**Dampak Produksi:** `OperationalError: database is locked` → HTTP 500 pada jam sibuk.

---

### T-02: LIKE Pattern 'Pemotongan DP Termin Kontraktor' — 13 Lokasi / 5 File

- **File:** `routes/sales_api.py` (baris 273, 341, 501, 1820), `routes/contractor_billing_api.py` (baris 293, 1837, 2207, 2390, 1976, 2253), `routes/period_routes.py` (baris 473, 531), `core/journal_service.py` (baris 698)
- **Severity:** TINGGI (Integritas Lintas-Modul)
- **Category:** LIKE on Free-Text Column

**Bukti Kode (contoh):**
```python
"AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
```

**Mekanisme:** Logika bisnis bergantung pada pencocokan teks literal `LIKE` pada kolom `keterangan` yang bisa diubah manual.

**Dampak Produksi:** Jika format teks berubah → piutang salah, tutup periode lolos, void guard gagal, zombie entity check gagal.

---

### T-03: Customer DP — Missing Lock pada Post/Void/Resolve

- **File:** `routes/customer_dp_api.py` baris 644–663, 1237–1256, 1347–1366
- **Severity:** TINGGI (Concurrency)

**Mekanisme:** `_post_dp_core`, `_void_dp_core`, `_resolve_dp_core` tanpa `lock_transaction_key` atau `begin_write()`.

**Dampak Produksi:** Race condition pada transisi DRAFT→POSTED, VOID, dan RESOLVED. Duplikat jurnal.

---

### T-04: Customer DP — Missing LIMIT pada list_down_payments

- **File:** `routes/customer_dp_api.py` baris 1627–1657
- **Severity:** TINGGI (Performa)

**Bukti Kode:**
```python
result = rows(c.execute(
    f"SELECT ph.*, c.nama as customer_nama FROM payment_in_header ph "
    f"LEFT JOIN customers c ON ph.customer_kode = c.kode "
    f"WHERE {' AND '.join(wheres)} ORDER BY ph.tanggal DESC, ph.kode DESC",
    tuple(params),
).fetchall())
# TIDAK ADA LIMIT
```

**Dampak Produksi:** Memuat seluruh tabel DP ke memori tanpa batas → OOM pada volume tinggi.

---

### T-05: Petty Cash — LIKE '%refund%' pada Teks Bebas

- **File:** `routes/petty_cash_api.py` baris 486, 533, 621–635
- **Severity:** TINGGI (Logika Bisnis)

**Bukti Kode:**
```python
WHERE pcl_sub.petty_cash_index_id = p.index_id
  AND (COALESCE(pcl_sub.link_02, '') = 'REFUND'
       OR LOWER(pcl_sub.keterangan) LIKE '%refund%')
```

**Dampak Produksi:** Expense "Pembelian tiket non-refundable" salah diklasifikasi sebagai refund.

---

### T-06: Petty Cash — N+1 Query Storm pada Summary Dashboard

- **File:** `routes/petty_cash_api.py` baris 477–489, 514–555
- **Severity:** TINGGI (Performa)

**Mekanisme:** Correlated `EXISTS` subquery di main query + 4 scalar queries per holder dalam Python loop.

**Dampak Produksi:** Latensi tinggi dan timeout pada endpoint summary.

---

### T-07: Petty Cash — Refund Global Tanpa Period Lock Check

- **File:** `routes/petty_cash_api.py` baris 1609–1705
- **Severity:** TINGGI (Kontrol Finansial)

**Bukti Kode:**
```python
today_str = date.today().isoformat()
...
write_journal(c, JournalPayload(created_by=actor, tanggal=today_str, ...))
# TIDAK ADA check_period_lock(c, today_str)
```

**Dampak Produksi:** Posting jurnal refund ke periode akuntansi yang sudah ditutup.

---

### T-08: Payroll Orchestrator — Negative bruto_pph_sen Tanpa Guard

- **File:** `payroll/domain/payroll_orchestrator.py` baris 52–59, 104
- **Severity:** TINGGI (Kalkulasi Pajak)

**Bukti Kode:**
```python
bruto_bpjs_sen: int = 0,
bruto_pph_sen: int = 0,
...
final_bruto_pph_sen = bruto_pph_sen + premi_er_pph_sen
# TIDAK ADA validasi bruto_pph_sen >= 0
```

**Dampak Produksi:** Bruto negatif → crash pada query TER bracket atau kalkulasi pajak rusak.

---

### T-09: Payroll Payment — Negative Line Exploit (Individual Lines)

- **File:** `payroll/services/payroll_payment_service.py` baris 440–442, 459–461, 473
- **Severity:** TINGGI (Integritas Alokasi)

**Bukti Kode:**
```python
total = sum((to_sen(x.nominal) for x in body.lines), 0)
if total <= 0:
    raise HTTPException(400, "Nominal pembayaran harus lebih besar dari nol.")
# Total dicek tapi BARIS INDIVIDUAL boleh negatif
# Baris negatif langsung INSERT ke payroll_payment_lines
```

**Dampak Produksi:** Inflasi saldo outstanding via alokasi negatif korup.

---

### T-10: Payroll Payment — Post Race Condition (Missing Header Lock)

- **File:** `payroll/services/payroll_payment_service.py` baris 501–525
- **Severity:** TINGGI (Concurrency)

**Mekanisme:** `post()` tidak lock payment header. Lock per-line diambil di dalam loop → deadlock potensial pada multi-line.

**Dampak Produksi:** Double-posting atau SQLITE_BUSY deadlock.

---

### T-11: Payroll Payment — Missing LIMIT pada /payables (N+1 Explosion)

- **File:** `payroll/services/payroll_payment_service.py` baris 262–284
- **Severity:** TINGGI (Performa)

**Mekanisme:** `fetchall()` tanpa LIMIT across 3 payroll tables + 2–3 queries per row.

**Dampak Produksi:** N+1 query explosion, memory saturation, timeout.

---

### T-12: Inventory — Ghost Movement Negative Money (Unvalidated total_line)

- **File:** `core/inventory_valuation.py` baris 1023–1044, 1074–1081
- **Severity:** TINGGI (Integritas Data)

**Bukti Kode:**
```python
c.execute(
    """INSERT INTO inv_movement_lines
           (header_kode, id, inv_item_kode, lot_id,
            qty, harga_satuan, total, keterangan, branch_id)
       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
    (no_mv_in, line_id, item["kode"], lot_id,
     qty_in, harga_satuan, total_line, branch_id)
)
# total_line TIDAK divalidasi >= 0 (bypass apply_receipt yang punya guard)
```

**Dampak Produksi:** Nilai negatif mencemari `inv_movement_lines` → audit `reconcile_valuation_balances` corrupt.

---

### T-13: Inventory — TOCTOU pada Stock Balance Read (Dirty Read Sebelum Lock)

- **File:** `core/inventory_valuation.py` baris 1127–1143
- **Severity:** TINGGI (Concurrency)

**Mekanisme:** Stok dibaca baris 1127 tanpa lock → lock baru di baris 1191. Di antara 1127–1191: generate_kode, INSERT movement, issue_value.

**Dampak Produksi:** False stock availability, pemborosan nomor dokumen, rollback setelah efek samping.

---

### T-14: Inventory — Missing LIMIT pada Valuation Report

- **File:** `core/inventory_valuation.py` baris 614–630
- **Severity:** TINGGI (Performa)

**Mekanisme:** `inventory_stock_value_rows` → `fetchall()` seluruh item aktif tanpa LIMIT.

**Dampak Produksi:** OOM pada ribuan item aktif.

---

### T-15: Inventory — Missing LIMIT pada Stock Card

- **File:** `core/inventory_valuation.py` baris 665–687
- **Severity:** TINGGI (Performa)

**Mekanisme:** `inventory_stock_card` → `fetchall()` tanpa LIMIT, seluruh movement history.

**Dampak Produksi:** Ribuan movement → response sangat lambat.

---

### T-16: Hardcoded COA Codes — project_cash_absorption_api.py

- **File:** `routes/project_cash_absorption_api.py` baris 958–963
- **Severity:** TINGGI (Arsitektur)

**Bukti Kode:**
```python
elif coa_k in ("5500011", "5500018", "5500019", "5510011"):
    upah_sen += net_debit
elif coa_k in ("5500012", "5500014"):
    subkon_sen += net_debit
elif coa_k in ("5500010", "5510010", "5510012"):
    bahan_sen += net_debit
```

**Dampak Produksi:** Pelanggaran ERP Domain Contract §2.5. Jika COA berubah → biaya salah klasifikasi.

---

### T-17: Hardcoded COA Codes — executive_project_cash_api.py

- **File:** `routes/executive_project_cash_api.py` baris 41–46
- **Severity:** TINGGI (Arsitektur)

**Bukti Kode:** Pola identik dengan T-16, hardcoded COA string 7-digit.

**Dampak Produksi:** Biaya langsung proyek salah klasifikasi jika COA direvisi.

---

### T-18: Semantic COA Prefix Heuristics — project_profitability_api.py

- **File:** `routes/project_profitability_api.py` baris 105, 113, 117
- **Severity:** TINGGI (Arsitektur)

**Bukti Kode:**
```python
if coa_k.startswith("4") or cat_code in ("4", "REV.O", "REV.N") ...:
    saldo = k - d
elif coa_k.startswith("5") or cat_code in ("5", "HPP.O"):
...
elif coa_k.startswith("6") or cat_code in ("6", "EXP.O"):
```

**Dampak Produksi:** Gagal jika COA menggunakan prefix non-standar. Pendapatan, HPP, dan Beban Operasional salah klasifikasi.

---

### T-19: Purchase Order — Missing begin_write pada Semua Operasi Tulis

- **File:** `routes/purchase_order_api.py` baris 88, 162, 257, 280
- **Severity:** TINGGI (Concurrency)

**Mekanisme:** `create`, `update`, `post`, `void` PO tanpa `c.begin_write()` atau `lock_transaction_key()`.

**Dampak Produksi:** Race condition pada transisi status PO. SQLITE_BUSY deadlock.

---

### T-20: Executive/Cash Absorption Reports — N+1 Query Storm + No LIMIT

- **File:** `routes/executive_project_cash_api.py` baris 109, 262–365; `routes/project_cash_absorption_api.py` baris 882–933
- **Severity:** TINGGI (Performa)

**Mekanisme:** Fetch semua cost centers tanpa LIMIT → 4–6 complex queries per project dalam loop.

**Dampak Produksi:** 50 proyek × 6 query = 300+ SQL per request. Latensi tinggi, lock contention.

---

### T-21: Project Labor Matrix — Cartesian Product Inflation Bug pada Saldo Kasbon Proyek

- **File:** `payroll/services/project_labor_matrix_service.py` baris 138–152
- **Severity:** TINGGI (Akurasi Laporan Eksekutif)
- **Category:** SQL Join Fan-Out / Calculation Bug

**Bukti Kode:**
```sql
SELECT uh.cost_center, SUM(k.nominal)
FROM kasbon k
JOIN upah_lines ul ON ul.worker_kode = k.worker_kode
JOIN upah_header uh ON uh.kode = ul.header_kode ...
GROUP BY uh.cost_center
```

**Mekanisme:** JOIN langsung `kasbon` ke `upah_lines` tanpa agregasi distinct melipatgandakan setiap dokumen kasbon sebanyak jumlah baris slip upah tukang tersebut (20 slip = inflasi 20×). Selain itu, menjumlahkan `k.nominal` bruto bukan sisa outstanding kasbon.

**Dampak Produksi:** Laporan matriks biaya tenaga kerja proyek menampilkan saldo kasbon proyek menggelembung puluhan kali lipat dari kenyataan.

---

### T-22: Material Procurement Report — Fabricated 50/50 Payment Split (`// 2`) untuk Faktur `SEBAGIAN`

- **File:** `routes/material_procurement_report_api.py` baris 189–197, 369, 402–404
- **Severity:** TINGGI (Integritas Laporan Hutang/Pengadaan)
- **Category:** Fabricated Financial Calculation

**Bukti Kode:**
```python
# baris 402-404:
elif status_bayar == "SEBAGIAN":
    total_paid_sen += total_sen // 2
    total_unpaid_sen += total_sen // 2
```

**Mekanisme:** Untuk faktur berstatus bayar sebagian (`SEBAGIAN`), laporan mengarang angka pembayaran persis 50% (`total_sen // 2`) bukannya menjumlahkan `paid_sen` riil dari `payment_out_lines`. Selain itu, query `payment_out_lines` (baris 189–197) melewatkan filter `poh.branch_id = ?`, dan saldo awal sebelum `start_date` (komentar baris 369) tidak pernah diimplementasikan.

**Dampak Produksi:** Laporan pengadaan & status pelunasan material menampilkan angka bayar/sisa hutang palsu.

---

### T-23: Laporan Pajak PPh 21 & PDF Gaji/Upah — Multi-Branch Master Join Bug (0 Baris / NULL di Cabang)

- **File:** `routes/payroll_tax_report_api.py` baris 112, 148, 245; `routes/report_pdf_api.py` baris 821, 901, 979–980, 1062–1063
- **Severity:** TINGGI (Multi-Branch Data Loss)
- **Category:** Master Data Branch Join Defect

**Bukti Kode:**
```sql
-- payroll_tax_report_api.py:112, 148, 245:
INNER JOIN employees e ON e.kode = gl.employee_kode AND e.branch_id = gl.branch_id
INNER JOIN workers w ON w.kode = ul.worker_kode AND w.branch_id = ul.branch_id

-- report_pdf_api.py:821, 901, 979-980, 1062-1063:
LEFT JOIN employees e ON e.kode = ... AND e.branch_id = ...
LEFT JOIN workers w ON w.kode = ... AND w.branch_id = ...
```

**Mekanisme:** Sesuai kontrak Node Identity (`ERP_DOMAIN_CONTRACTS §4.A`), master data `employees` dan `workers` ber-`branch_id = head_branch_id` (Kantor Pusat), sedangkan transaksi `gaji_lines`/`upah_lines` di cabang ber-`branch_id = branch_cabang`. Join `e.branch_id = gl.branch_id` tidak pernah cocok di node cabang.

**Dampak Produksi:** Laporan SPT/PPh 21 di node cabang mengembalikan **0 baris (kosong total)**, dan PDF laporan gaji/upah di cabang menampilkan Nama/NPWP `NULL`/`-`.

---

### T-24: Fixed Asset — Metode `SALDO_MENURUN` (`DB`) Diabaikan Total di `generate_schedule` (Pelanggaran PSAK 16)

- **File:** `routes/fixed_asset_api.py` baris 149–180, 359, 388–419
- **Severity:** TINGGI (Kepatuhan Akuntansi PSAK 16 + Concurrency)
- **Category:** Unimplemented Depreciation Method + Missing Lock

**Bukti Kode:**
```python
# Baris 359 memilih ac.metode, namun baris 388-419 TIDAK PERNAH memeriksa metode == 'DB' / 'SALDO_MENURUN':
# Seluruh aset dihitung paksa dengan garis lurus: dasar_penyusutan // (umur * 12)
```

**Mekanisme:** Aset berkategori Saldo Menurun (`DB`/`SALDO_MENURUN`) tetap dihitung secara Garis Lurus (*Straight-Line*) tanpa peringatan. Selain itu, `generate_schedule` tidak memiliki `lock_transaction_key` (request paralel menghasilkan jadwal ganda), dan `get_fixed_assets` (baris 149–180) menjalankan N+1 query akumulasi penyusutan tanpa LIMIT.

**Dampak Produksi:** Penyusutan aset tetap fiskal/komersial salah hitung dan menyimpang dari PSAK 16.

---

### T-25: Company Logo Upload — Stored XSS via `.svg` ke `/uploads/` Same-Origin

- **File:** `routes/company_logo_api.py` baris 12
- **Severity:** TINGGI (Keamanan Web / XSS)
- **Category:** Stored Cross-Site Scripting

**Bukti Kode:**
```python
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}  # baris 12
```

**Mekanisme:** Mengizinkan unggahan berkas `.svg` tanpa sanitasi XML/script dan tanpa validasi magic-byte, lalu menyimpannya langsung ke `UPLOAD_DIR` yang disajikan dari origin sama (`/uploads/...`) via `StaticFiles`. File SVG dapat menyisipkan `<script>` JavaScript.

**Dampak Produksi:** Stored XSS di domain ERP yang dapat mencuri token sesi/akses pengguna lain saat membuka URL gambar.

---

### T-26: Auth — Brute-Force Lockout Race Condition + Refresh Token Replay + Nested `with db()`

- **File:** `routes/auth_api.py` baris 171–252 (`login`), 483–513 (`refresh_token`), 647 (`me`)
- **Severity:** TINGGI (Keamanan Autentikasi & Concurrency)
- **Category:** Lost Update + Token Replay + Lock Contention

**Mekanisme:** (1) `login()` membaca `jumlah_gagal_login`, menginkremen di Python, lalu `UPDATE` tanpa `begin_write()`/`lock_transaction_key` sehingga serangan paralel menimpa nilai lama dan melewati `LOCK_THRESHOLD = 5`. (2) `refresh_token()` tidak mengunci sesi sehingga dua request refresh paralel dapat menukar token yang sama dua kali. (3) `me()` (baris 647) membuka blok `with db() as c_rev:` bersarang di dalam `with db() as c:`, berisiko self-deadlock/lock contention di SQLite.

**Dampak Produksi:** Bypass proteksi brute-force login, replay refresh token, dan galat `database is locked` saat cek sesi.

---

### T-27: Gaji Mingguan — Missing Consolidation Guard pada `del_gaji_mingguan`

- **File:** `payroll/services/gaji_mingguan_service.py` baris 322–363
- **Severity:** TINGGI (Integritas Pajak PPh 21 & Konsolidasi)
- **Category:** Missing Business State Guard

**Mekanisme:** `del_gaji_mingguan` tidak memeriksa tabel `payroll_consolidation_events` sebelum mem-void slip gaji mingguan `Posted` yang sudah dikonsolidasi ke dalam dokumen `gaji_header` bulanan.

**Dampak Produksi:** Slip mingguan berstatus VOID sementara nilainya masih terhitung di gaji bulanan & akumulasi PPh 21 YTD/MTD.

---

### T-28: Commercial Tax Settlement — All-Time Full-Table Scan `tax_ledger_entries` ke RAM + O(N²) Void Pairing

- **File:** `core/commercial_tax_settlement_service.py` baris 125–263 (`_resolve_ledger_entries`)
- **Severity:** TINGGI (Skalabilitas / Memory & CPU)
- **Category:** Unbounded Table Scan + Quadratic Loop

**Mekanisme:** Memuat SELURUH baris historis `tax_ledger_entries` milik cabang dari semua tahun ke memori Python (plus batch query tanggal seluruh jurnal/faktur terkait), baru menyaring ke 1 bulan di Python, dengan fallback pencocokan void berpola nested loop O(N²) pada baris 244–251.

**Dampak Produksi:** Setelah 1–2 tahun transaksi pajak, pembukaan halaman setor/rekap pajak komersial memicu spike RAM/CPU dan timeout.

---

### T-29: Report PDF — Cross-Branch IDOR (RAB, Mutasi Inventori, Stocktake, Faktur Penjualan) + 4-Level N+1 RAB

- **File:** `routes/report_pdf_api.py` baris 1218–1279 (`_rab_estimate_context`), 1364 (`_inventory_movement_context`), 1465 (`_stocktake_worksheet_context`), 2508–2536 (`_sales_invoice_context`)
- **Severity:** TINGGI (Isolasi Multi-Cabang & Performa)
- **Category:** Cross-Branch IDOR + Nested N+1

**Bukti Kode:**
```sql
-- baris 1368 (_inventory_movement_context): WHERE m.kode = ?   (TANPA AND m.branch_id = ?)
-- baris 1471 (_stocktake_worksheet_context): WHERE s.kode = ?  (TANPA AND s.branch_id = ?)
-- baris 2518 (_sales_invoice_context):       WHERE si.kode = ? (TANPA AND si.branch_id = ?)
-- baris 2535 (_sales_invoice_context lines): WHERE sil.header_kode = ? (TANPA AND sil.branch_id = ?)
```

**Mekanisme:** Keempat builder PDF tersebut tidak memvalidasi `branch_id == get_current_branch_id(c)` (berbeda dari `_purchase_invoice_voucher_context` dan `_sales_payment_receipt_context` yang sudah memfilter cabang). Selain itu, `_rab_estimate_context` (baris 1233–1279) menjalankan N+1 bersarang 4 tingkat (fase → kelompok → item → komponen).

**Dampak Produksi:** Pengguna cabang dapat meninjau/mencetak faktur penjualan, surat jalan, stocktake, dan RAB milik cabang lain; cetak RAB besar melambat ekstrem.

---

### T-30: Transactions API — Missing `lock_transaction_key` pada `del_transaction` & `begin_write()` pada `post_transaction`

- **File:** `routes/transactions_api.py` baris 337, 380
- **Severity:** TINGGI (Concurrency / GL Integrity)
- **Category:** Missing Lock

**Mekanisme:** `del_transaction` tidak mengunci `journal_kode` sebelum proses void sehingga dua permintaan void paralel berisiko menulis jurnal reversal ganda. `post_transaction` tidak memanggil `begin_write()` sebelum delegasi ke `write_journal`.

**Dampak Produksi:** Potensi duplikasi reversal jurnal manual atau `SQLITE_BUSY` pada jam sibuk.

---

### T-31: Field API — Cascading N+1 Query Storm pada `get_field_labor_groups`

- **File:** `routes/field_api.py` baris 154–200
- **Severity:** TINGGI (Performa)
- **Category:** Cascading N+1 Queries

**Mekanisme:** Untuk setiap grup kerja, endpoint mengeksekusi query daftar anggota; lalu untuk setiap anggota, mengeksekusi `_get_kasbon_fungible_balance_sen()` secara terpisah (20 grup × 15 tukang = 300+ query SQL dalam 1 request).

**Dampak Produksi:** Portal lapangan mandor lambat berat saat jumlah grup dan pekerja lapangan bertambah.

---

### T-32: Period & Annual Closing — Correlated Subqueries Dijalankan 12× di Dalam Annual Write Lock

- **File:** `routes/period_routes.py` baris 408–502 (`evaluate_period_checklist`); `routes/annual_closing_routes.py` baris 154–164
- **Severity:** TINGGI (Concurrency / Lock Timeout)
- **Category:** Heavy Queries Inside Write Lock

**Mekanisme:** `evaluate_period_checklist` menjalankan serangkaian correlated subquery AR/AP/GL yang berat. `annual_closing_routes` memanggil fungsi ini 12 kali beruntun (Jan–Des) sambil menahan transaction write lock `annual-closing`.

**Dampak Produksi:** Proses tutup buku tahunan memblokir seluruh pengguna lain dan rentan memicu `OperationalError: database is locked` timeout (>30 detik) pada data 1 tahun penuh.

---

### T-33: GL Engine Reports — N+1 Query Pattern di `commercial_tax_summary`

- **File:** `gl_engine/reports.py` baris 1044–1194
- **Severity:** TINGGI (Performa)
- **Category:** N+1 Query Pattern

**Mekanisme:** Di dalam loop per `journal_kode` unik pada rekap pajak komersial, fungsi menjalankan query bukti/rincian SQL terpisah ke database (1.000 faktur = 1.000+ query SQL).

**Dampak Produksi:** Halaman rekap pajak komersial melambat drastis pada volume bulanan tinggi.

---

### T-34: Payroll Services (`gaji` & `upah`) — N+1 Query Storm dalam Kalkulasi Baris

- **File:** `payroll/services/gaji_service.py` baris 547–555; `payroll/services/upah_service.py` baris 511–514
- **Severity:** TINGGI (Performa)
- **Category:** N+1 Query Pattern

**Mekanisme:** `_calculate_lines` mengeksekusi 6–7 query SQL terpisah per karyawan/tukang (master data, YTD, konsolidasi, saldo kasbon, tarif TER/BPJS). Pada 100 personel = 600–700 query SQL per klik "Hitung Draft".

**Dampak Produksi:** Latensi tinggi dan contention SQLite saat admin SDM menghitung gaji/upah massal.

---

### T-35: Contractor Billing — Unbounded GET + Correlated Subquery `LIKE` + N+1 Retention Lookup

- **File:** `routes/contractor_billing_api.py` baris 293, 1837, 2207, 2361–2481
- **Severity:** TINGGI (Performa & Fragility)
- **Category:** Unbounded Query + N+1 + Fragile `LIKE`

**Mekanisme:** `list_contractor_billings` mengambil seluruh kwitansi tanpa LIMIT, menyertakan correlated subquery dengan `LIKE 'Pemotongan DP Termin Kontraktor%'` pada teks keterangan bebas, dan mengeksekusi N+1 query lookup klaim retensi di baris 2438–2445.

**Dampak Produksi:** Degradasi performa tajam saat jumlah termin proyek bertambah serta rawan salah angka jika teks keterangan jurnal diedit.

---

### T-36: Reports API — N+1 Query Storm di `rep_dp_position`

- **File:** `routes/reports_api.py` baris 988–1027
- **Severity:** TINGGI (Performa)
- **Category:** N+1 Query Pattern

**Mekanisme:** Menjalankan 2 query SQL terpisah (`sales_invoices` dan `kwitansi`) di dalam loop untuk setiap proyek.

**Dampak Produksi:** Laporan posisi uang muka pelanggan melambat seiring bertambahnya proyek aktif & historis.

---

### T-37: Import Routes — Missing `assert_head_branch` pada `import_ter` + Missing Audit Trail + O(N×M) di `import_sync`

- **File:** `routes/import_routes.py` baris 143, 229, 351, 721–760
- **Severity:** TINGGI (Otorisasi Multi-Cabang, Audit, & Performa)
- **Category:** Missing Branch Authority Guard + Missing Audit + Quadratic Loop

**Mekanisme:** (1) `import_ter` (baris 351) tidak memanggil `assert_head_branch`, sehingga node cabang bisa menimpa tabel tarif pajak TER nasional. (2) `import_karyawan`, `import_tukang`, dan `import_ter` men-hardcode `"import-excel"` tanpa mencatat `write_audit`. (3) `import_sync` (baris 754) melakukan linear scan daftar lines untuk setiap header secara O(N×M).

**Dampak Produksi:** Tarif pajak nasional dapat dirusak dari cabang tanpa jejak audit, dan sinkronisasi offline batch besar melambat kuadratik.

---

### T-38: Branches API — Tuple Index `existing[1]` Bug + Non-Portable `sqlite3.IntegrityError` + Tanpa Audit

- **File:** `routes/branches_api.py` baris 97, 129
- **Severity:** TINGGI (Runtime Compatibility & Audit)
- **Category:** Adapter Contract Breach + Missing Audit

**Bukti Kode:**
```python
# baris 129:
if existing[1] == 0:   # Akses indeks tuple, melanggar kontrak dict-mapping _SQLiteAdapter!
# baris 97:
except sqlite3.IntegrityError:  # Tidak portabel ke PostgreSQL (wajib c.integrity_error())
```

**Mekanisme:** Mengakses kolom lewat indeks numerik `existing[1]` alih-alih key `existing['is_active']`, menangkap `sqlite3.IntegrityError` langsung, dan seluruh mutasi cabang (create/update/delete) tidak memanggil `write_audit`.

**Dampak Produksi:** Crash runtime pada driver mapping/PostgreSQL dan perubahan struktur cabang tidak tercatat di `audit_log`.

---

### T-39: Settings API — `GET /api/settings` Terbuka untuk Semua User + `POST /api/settings/ui` Tanpa `require_reserved_role()`

- **File:** `routes/settings_api.py` baris 167, 1162; `routes/__init__.py` baris 168–399
- **Severity:** TINGGI (Keamanan / Kebocoran Konfigurasi)
- **Category:** Excessive Data Exposure / Weak RBAC

**Mekanisme:** `GET /api/settings` tidak dilindungi guard baca di `_apply_t06_get_guards()`, sehingga setiap user terautentikasi (termasuk Mandor/Kasir) dapat membaca seluruh baris `settings` (NPWP perusahaan, matriks `permission_*`, pemetaan COA, rezim pajak). Selain itu, `POST /api/settings/ui` (baris 1162) memungkinkan user non-admin yang memiliki akses `settings` menimpa berkas global `config/ui_settings.json`.

**Dampak Produksi:** Eksposur konfigurasi internal dan risiko perubahan tema/konfigurasi UI global oleh non-administrator.

---

### T-40: Inventory API — Cross-Branch IDOR pada `get_lot`, `update_lot`, dan `get_valuation_reconciliation`

- **File:** `routes/inventory_api.py` baris 751–780, 1928–1938
- **Severity:** TINGGI (Isolasi Multi-Cabang)
- **Category:** Cross-Branch IDOR

**Bukti Kode:**
```sql
-- get_lot (753) & update_lot (768, 777):
SELECT ... FROM inv_lots WHERE id = ?            -- TANPA AND branch_id = ?
UPDATE inv_lots SET ... WHERE id = ?             -- TANPA AND branch_id = ?
```

**Mekanisme:** `get_lot` dan `update_lot` hanya menyaring `WHERE id = ?` tanpa `branch_id`, memungkinkan cabang membaca/mengubah metadata lot cabang lain. `get_valuation_reconciliation` (baris 1928) menerima parameter query `branch_id` sembarang tanpa validasi otoritas lintas-cabang.

**Dampak Produksi:** Kebocoran dan modifikasi data lot inventori lintas cabang.

---

### T-41: Modul RAB — 4-Level Nested N+1 Query & Missing Negative Value Validation

- **File:** `rab/routes.py` baris 176–191 (`get_full_rab_hierarchy`), 394–443 (`get_rekap_rab`); `rab/services.py` baris 144, 165–195
- **Severity:** TINGGI (Performa & Integritas Input)
- **Category:** Nested N+1 + Negative Money/Volume Exploit

**Mekanisme:** (1) `get_full_rab_hierarchy` dan `get_rekap_rab` mengeksekusi query bersarang 4 tingkat (fase → kelompok → item → komponen) tanpa batch fetch. (2) `create_item`, `update_item`, `create_komponen`, `update_komponen`, dan `import_ahs_to_item` tidak memvalidasi `volume >= 0`, `koefisien >= 0`, maupun `harga_satuan >= 0`.

**Dampak Produksi:** Nilai RAB bisa dimanipulasi menjadi negatif (distorsi anggaran proyek) dan pemuatan RAB proyek besar memicu ratusan query SQL.

---

### T-42: Payroll PDF Router — State Mutation pada HTTP `GET` + Missing DRAFT Print Guard (Kontrak §8.1)

- **File:** `payroll/routes/pdf_api_router.py` baris 202–207 (`print_upah_pdf`), 232–279 (`print_gaji_pdf`, `print_gaji_mingguan_pdf`), 527–554 (`print_payroll_disbursement`)
- **Severity:** TINGGI (Audit Cetak & Kepatuhan Kontrak Dokumen)
- **Category:** HTTP GET Side-Effect + Unprotected Draft Printing

**Bukti Kode:**
```python
@router.get("/upah/{kode}/print")                 # Mutasi DB di method GET!
def print_upah_pdf(kode: str):
    ...
    print_cnt = _increment_and_get_print_count(c, "upah_header", kode)
# Selain itu, print_gaji_pdf (232), print_gaji_mingguan_pdf (264), dan
# print_payroll_disbursement (527) TIDAK menolak status == 'DRAFT' (seharusnya HTTP 409)!
```

**Mekanisme:** (1) Endpoint `GET /upah/{kode}/print` mengubah `print_count` di database dan melewati pencatatan `document_print_log` resmi (serta dapat dipicu oleh user view-only atau prefetch browser). (2) Endpoint cetak resmi slip gaji bulanan, mingguan, dan bukti pencairan payroll tidak memblokir dokumen berstatus `DRAFT`, melanggar `ERP_DOMAIN_CONTRACTS §8.1`.

**Dampak Produksi:** Dokumen payroll DRAFT dapat dicetak sebagai bukti resmi tanpa watermark draft dan jejak cetak resmi tidak seragam.

---

### T-43: Report PDF — Unbounded PDF Registers & Slip Klip Tanpa Filter Wajib (OOM/CPU DoS WeasyPrint) + N+1

- **File:** `routes/report_pdf_api.py` baris 1586–1910, 2375–2384, 2874–3143
- **Severity:** TINGGI (Availability / Resource Exhaustion)
- **Category:** Unbounded PDF Rendering + Unchunked IN + N+1

**Mekanisme:** (1) `_purchase_slip_klip_context` (baris 3038) tidak mewajibkan satu pun filter (`kodes`/`start_kode`/`start_date`); memanggilnya tanpa parameter mengambil **seluruh tabel `purchase_invoices`** sepanjang sejarah ke WeasyPrint (CPU/RAM DoS), dan `kodes` memakai `IN ({placeholders})` tanpa chunking (>999 memicu error SQLite). (2) Register penjualan, pembelian, dan mutasi bank PDF tidak memiliki batas maksimum baris/rentang tanggal. (3) `_purchase_payment_disbursement_context` (baris 2375–2384) menjalankan N+1 query validasi `vendor_kode` per baris faktur.

**Dampak Produksi:** Satu klik cetak tanpa filter dapat membekukan proses server Python/WeasyPrint (OOM).

---

### T-44: Payroll Master Data CRUD — Missing Actor Injection (Audit Trail Tercatat `'system'`)

- **File:** `payroll/routes/payroll_api_router.py` baris 487–598; `payroll/services/group_service.py`; `payroll/services/member_service.py`
- **Severity:** TINGGI (Akuntabilitas Audit Trail)
- **Category:** Missing Actor Attribution

**Mekanisme:** Endpoint tulis `post_worker`, `put_worker`, `post_employee`, `put_employee`, `post_group`, `put_group`, `deactivate_group`, `post_member`, `put_member`, dan `deactivate_member` tidak menginjeksikan `user: dict = Depends(get_current_user)` untuk meneruskan username ke service/audit. Akibatnya `write_audit` mencatat aktor sebagai `'system'`.

**Dampak Produksi:** Perubahan gaji pokok, rekening bank, atau status karyawan/tukang tidak dapat ditelusuri siapa operator pelakunya di `audit_log`.

---

## 🟡 SEDANG (39 Temuan)

---

### S-01: Correlated Subquery per-Baris pada Daftar Faktur AP & AR

- **File:** `routes/purchase_api.py` baris 399–409; `routes/sales_api.py` baris 391–401
- **Severity:** SEDANG (Performa)

**Mekanisme:** 2× correlated subquery (SUM payment lines) per baris faktur pada daftar.

**Dampak Produksi:** Degradasi performa gradual seiring volume transaksi.

---

### S-02: Daftar Faktur Penjualan Tanpa LIMIT

- **File:** `routes/sales_api.py` baris 391–401 (`get_invoices`)
- **Severity:** SEDANG (Performa)

**Mekanisme:** Tanpa LIMIT, berbeda dari `purchase_api.py` yang sudah LIMIT 500.

**Dampak Produksi:** Memory bomb pada 10.000+ faktur.

---

### S-03: `GET /sales/payments-in` Tanpa LIMIT

- **File:** `routes/sales_api.py` baris 1726–1733
- **Severity:** SEDANG (Performa)

**Mekanisme:** `fetchall()` tanpa LIMIT + post-processing Python per baris.

**Dampak Produksi:** 1.200+ baris setelah 1 tahun produksi dimuat sekaligus.

---

### S-04: Parsing Metadata PPh pada link_02 — Silent Error Swallowing

- **File:** `routes/sales_api.py` baris 1757–1770
- **Severity:** SEDANG (Visibilitas Data)

**Bukti Kode:**
```python
try:
    meta = json.loads(link02_val)
    if isinstance(meta, dict):
        st["pph_sen"] += max(0, int(meta.get("potongan_pph_sen") or 0))
except (json.JSONDecodeError, ValueError, TypeError):
    pass  # SILENT — tidak ada logging
```

**Dampak Produksi:** Total potongan PPh pada daftar penerimaan bisa lebih kecil dari kenyataan.

---

### S-05: Numbering Sequence Scan LIMIT 50

- **File:** `core/numbering.py` baris 68
- **Severity:** SEDANG (Operational Error)

**Mekanisme:** `_get_db_max_seq` scan hanya 50 record terakhir. Jika >50 dokumen/tipe/bulan + counter tertinggal → tabrakan nomor.

**Dampak Produksi:** `IntegrityError` (UNIQUE constraint) → transaksi ditolak (bukan korupsi, hanya gagal operasional).

---

### S-06: Customer DP — Silent JSON Parse `try...except...pass`

- **File:** `routes/customer_dp_api.py` baris 718–720, 1669–1670, 1697–1698
- **Severity:** SEDANG (Visibilitas Data)

**Mekanisme:** JSON parsing dari `link_02` dibungkus `try...except Exception: pass`.

**Dampak Produksi:** DPP, PPN, PPh default ke 0 tanpa peringatan jika metadata rusak.

---

### S-07: Customer DP — Period Lock pada Draft (Sunken Flaw #9)

- **File:** `routes/customer_dp_api.py` baris 362
- **Severity:** SEDANG (UX / Kontrol)

**Mekanisme:** `check_period_lock(c, b.tanggal)` dipanggil SEBELUM mengecek `b.is_draft`.

**Dampak Produksi:** Draft (Zero GL Impact) diblokir jika tanggalnya di periode tertutup. Pelanggaran Sunken Flaw #9.

---

### S-08: Petty Cash — Settlement Drafts Tanpa LIMIT

- **File:** `routes/petty_cash_api.py` baris 1950–1980
- **Severity:** SEDANG (Performa)

**Mekanisme:** `fetchall()` semua pending drafts + query tambahan per draft untuk lines.

**Dampak Produksi:** Latensi tinggi saat banyak draft menumpuk.

---

### S-09: Petty Cash — Period Lock pada Draft (Sunken Flaw #9)

- **File:** `routes/petty_cash_api.py` baris 1236, 1337–1386
- **Severity:** SEDANG (UX / Kontrol)

**Mekanisme:** Identik dengan S-07. `check_period_lock` sebelum `b.is_draft`.

**Dampak Produksi:** Draft pertanggungjawaban diblokir di periode tertutup.

---

### S-10: Payroll Orchestrator — Float `jumlah_hari_pajak`

- **File:** `payroll/domain/payroll_orchestrator.py` baris 49, 109–111
- **Severity:** SEDANG (Presisi)

**Bukti Kode:**
```python
jumlah_hari_pajak: float = 0.0,  # float, bukan int/Decimal
```

**Dampak Produksi:** Float leakage ke DPP tax calculation + hash mismatch audit.

---

### S-11: Payroll Orchestrator — Hash Audit Trail Mismatch

- **File:** `payroll/domain/payroll_orchestrator.py` baris 122, 140–145
- **Severity:** SEDANG (Audit Trail)

**Mekanisme:** `pph21_hash_payload` merekam `bpjs_ee_setahun_sen` SEBELUM ditambah JHT/JP, tapi `calculate_pph21` dipanggil dengan nilai SETELAH ditambah.

**Dampak Produksi:** Hash kanonik `pph21_input_hash` diverge dari input aktual, breaking reproducibility audit.

---

### S-12: Payroll Payment — /payments Tanpa LIMIT

- **File:** `payroll/services/payroll_payment_service.py` baris 287–293
- **Severity:** SEDANG (Performa)

**Mekanisme:** `Repo.list_payments()` → `fetchall()` tanpa LIMIT, termasuk correlated subquery.

**Dampak Produksi:** Latensi meningkat seiring histori pembayaran menumpuk.

---

### S-13: Payroll Payment — Mandor Branch Check Terlalu Ketat

- **File:** `payroll/services/payroll_payment_service.py` baris 330–334
- **Severity:** SEDANG (Node Identity)

**Bukti Kode:**
```python
if row['worker_branch_id'] != branch_id:
    raise HTTPException(400, "Mandor penerima harus berada pada cabang yang sama.")
# Employee check di baris 414 BENAR: allows head_branch_id
# Worker check SALAH: rejects head_branch_id
```

**Dampak Produksi:** Pembayaran gagal untuk mandor yang di-create di Kantor Pusat.

---

### S-14: Banking — statement_service Missing begin_write

- **File:** `banking/services/statement_service.py` baris 12–14
- **Severity:** SEDANG (Concurrency)

**Mekanisme:** `update_statement` tanpa `begin_write()`. Lock escalation pada concurrent edit.

**Dampak Produksi:** HTTP 500 / `database is locked` saat concurrent statement edit.

---

### S-15: Inventory — Float Division Rounding (Banker's Rounding)

- **File:** `core/inventory_valuation.py` baris 951, 1178
- **Severity:** SEDANG (Presisi)

**Bukti Kode:**
```python
harga_satuan = int(round(total_line / qty_in)) if qty_in > 0 else 0
# Menggunakan built-in round() (Banker's Rounding) alih-alih ROUND_HALF_UP
```

**Dampak Produksi:** Potensi selisih 1 sen pada harga satuan movement.

---

### S-16: Inventory — Silent Error pada link_01 Parsing

- **File:** `core/inventory_valuation.py` baris 696–700
- **Severity:** SEDANG (Visibilitas Data)

**Bukti Kode:**
```python
try:
    target = json.loads(movement["link_01"]).get("target_location_kode")
except (TypeError, ValueError, AttributeError):
    target = None  # SILENT
```

**Dampak Produksi:** Transfer IN menghilang dari kartu stok lokasi tujuan tanpa peringatan.

---

### S-17: Project — Unbounded GET /cost-centers & Import Branch Bypass

- **File:** `routes/project_api.py` baris 34–41, 385
- **Severity:** SEDANG (Performa + Otorisasi)

**Mekanisme:** `GET /cost-centers` tanpa LIMIT. `import_cc` tanpa `assert_head_branch`.

**Dampak Produksi:** Cabang bisa import proyek tanpa otorisasi Kantor Pusat.

---

### S-18: Tax Settlement & Kasbon — Period Lock pada Draft (Sunken Flaw #9) + List Tanpa LIMIT

- **File:** `core/tax_settlement_service.py` baris 534; `core/commercial_tax_settlement_service.py` baris 941; `payroll/routes/payroll_api_router.py` baris 712
- **Severity:** SEDANG (Sunken Flaw #9 / UX + Performa)

**Mekanisme:** Ketiga jalur memanggil `check_period_lock(c, tanggal)` bahkan saat membuat dokumen `DRAFT` (`is_direct_post=False` / `is_direct_disburse=False`). Selain itu `list_settlements` dan `list_commercial_settlements` tidak memiliki `LIMIT`.

**Dampak Produksi:** Pengguna diblokir menyusun draft setor pajak atau draft kasbon pada periode yang sedang dikunci; daftar settlement tumbuh tanpa batas.

---

### S-19: Tax API — N+1 `_tax_reference_count` & Missing Lock pada SCD Type 2 Conflict Check

- **File:** `routes/tax_api.py` baris 193–201, 229–450
- **Severity:** SEDANG (Performa & Concurrency)

**Mekanisme:** `get_tax_rates` memanggil `_tax_reference_count()` per baris tarif pajak (N+1). Operasi SCD Type 2 (`post_tax_rate`, `put_tax_rate`, `reactivate_tax_rate`) melakukan pengecekan tumpang tindih tanggal efektif tanpa `lock_transaction_key`.

**Dampak Produksi:** Potensi dua tarif pajak statutori aktif bersamaan jika diedit paralel; overhead query daftar pajak.

---

### S-20: Partner API — Unbounded List, Float Excel Import, Missing `.upper()` Precheck, & `payment-terms` Tanpa Guard

- **File:** `routes/partner_api.py` baris 63, 202, 345, 432–434, 506–508
- **Severity:** SEDANG (Performa, Presisi, & Otorisasi)

**Mekanisme:** (1) `get_vendors` & `get_customers` ber-default `limit=None` (unbounded). (2) Import Excel (baris 432–434, 506–508) memakai `int(float(...) * 100)` dengan bare `except: pass` (risiko presisi float & silent zeroing). (3) `precheck_vendor`/`precheck_customer` (202, 345) tidak memanggil `.upper()` pada `kode`. (4) `POST /api/payment-terms` (63) tanpa `assert_head_branch` dan tanpa `write_audit`.

**Dampak Produksi:** Presisi plafon kredit Excel berisiko melenceng/nol diam-diam; cabang bisa membuat termin pembayaran tanpa otoritas Pusat.

---

### S-21: Bank Account API — Filter `coa.branch_id = ?` Melanggar Prinsip Universal COA (§4.B) + Lock Terlambat

- **File:** `routes/bank_account_api.py` baris 185, 216, 233, 242
- **Severity:** SEDANG (Kepatuhan PSAK Multi-Cabang & Concurrency)

**Mekanisme:** Query validasi COA memakai `AND branch_id = ?` (melanggar kontrak Universal COA `ERP_DOMAIN_CONTRACTS §4.B`). Selain itu, `create_account_with_coa` memanggil `lock_transaction_key` SETELAH `generate_next_child_code` dan INSERT COA.

**Dampak Produksi:** Validasi COA gagal jika kode cabang berbeda; potensi tabrakan kode akun anak bank pada pembuatan paralel.

---

### S-22: Arus Kas API — N+1 `reversal_of_kode` + Fallback Discovery `LIKE '%Kas%'`

- **File:** `routes/arus_kas_api.py` baris 250–254, 410
- **Severity:** SEDANG (Performa & Fragility)

**Mekanisme:** Menjalankan query SQL per baris untuk mengecek `reversal_of_kode` di dalam loop, serta fallback pencarian akun kas memakai `LIKE '%Kas%'` dan kode kategori hardcoded pada baris 410.

**Dampak Produksi:** Laporan arus kas melambat pada volume jurnal tinggi dan rentan salah klasifikasi bila nama akun kas disesuaikan.

---

### S-23: Annual Closing Routes — Cross-Branch Read IDOR + Silent `except Exception: pass` + Unbounded List

- **File:** `routes/annual_closing_routes.py` baris 325–337, 432, 462
- **Severity:** SEDANG (Isolasi Cabang & Observabilitas)

**Mekanisme:** Parameter query `branch_id` diterima langsung tanpa memeriksa otorisasi pemanggil untuk melihat cabang lain (cross-branch read IDOR). Daftar penutupan tahunan tanpa LIMIT, dan baris 432/462 menggunakan `except Exception: pass`.

**Dampak Produksi:** Cabang dapat membaca histori tutup buku cabang lain; kegagalan helper auth/guard tersembunyi tanpa log.

---

### S-24: COA API — Correlated `EXISTS(...)` Tanpa LIMIT + N+1 + `except c.integrity_error()` Di Luar `with db()`

- **File:** `routes/coa_api.py` baris 168, 206, 921
- **Severity:** SEDANG (Performa & Error Handling)

**Mekanisme:** `get_coa_list` menjalankan correlated subquery `EXISTS(...)` per baris COA tanpa LIMIT; `get_coa_info` menjalankan N+1 query; baris 921 menangkap `c.integrity_error()` di luar scope `with db() as c:` (bergantung pada variabel `c` yang sudah keluar dari context).

**Dampak Produksi:** Daftar COA melambat pada GL besar; blok penanganan error baris 921 rapuh terhadap refactoring.

---

### S-25: Period Routes — `get_all_periods` Tanpa LIMIT/Branch Filter + `tanggal LIKE ?`

- **File:** `routes/period_routes.py` baris 200–249, 1030, 1306
- **Severity:** SEDANG (Isolasi Cabang & Performa)

**Mekanisme:** `get_all_periods` (1030) mengembalikan seluruh periode tanpa LIMIT dan tanpa filter `branch_id`; `list_period_exceptions` (1306) tanpa LIMIT; pencocokan tanggal memakai `tanggal LIKE ?` (prefix string) yang menghambat pemanfaatan indeks range tertentu.

**Dampak Produksi:** Daftar periode mencampur status antar-cabang pada database multi-cabang.

---

### S-26: GL Engine Reports — Float Scaling Risk + Unbounded Queries + Silent `_safe_json_dict`

- **File:** `gl_engine/reports.py` baris 749, 918, 1037
- **Severity:** SEDANG (Presisi & Skalabilitas)

**Mekanisme:** Memakai `float(control["saldo_akhir"] * 100)` (risiko presisi IEEE-754 pada nominal sangat besar), query laporan GL tanpa batas baris, dan `except Exception: pass` di `_safe_json_dict`.

**Dampak Produksi:** Risiko selisih pembulatan pada laporan bernilai besar dan konsumsi memori tinggi pada rentang tanggal panjang.

---

### S-27: Direct Sales API — Missing `branch_id` Filter saat Lookup `inv_movements`

- **File:** `routes/direct_sales_api.py` baris 958
- **Severity:** SEDANG (Isolasi Multi-Cabang)

**Mekanisme:** Query `inv_movements WHERE ref_dokumen = ?` pada prosedur void penjualan langsung tidak menyertakan `AND branch_id = ?`.

**Dampak Produksi:** Jika nomor dokumen POS bentrok antar cabang di DB konsolidasi, void dapat menyentuh mutasi inventori cabang lain.

---

### S-28: Contractor Billing — Missing `branch_id` pada `cost_centers` + Silent Clamping Input Negatif

- **File:** `routes/contractor_billing_api.py` baris 782, 1054
- **Severity:** SEDANG (Isolasi Cabang & Validasi Input)

**Mekanisme:** Lookup `cost_centers WHERE kode = ?` tidak memfilter `branch_id`; nilai negatif pada `dp_deduction_sen` dan `retention_sen` diam-diam dijepit via `max(0, ...)` bukannya ditolak HTTP 400/422.

**Dampak Produksi:** Input cacat/negatif dari klien lolos diam-diam sebagai `0` tanpa memberi tahu pengguna.

---

### S-29: Reports API — Missing `branch_id` pada `anomali_si_row` + Forced `attachment` pada `rep_kaskecil_pdf`

- **File:** `routes/reports_api.py` baris 230, 513, 820
- **Severity:** SEDANG (Isolasi Cabang & Kepatuhan Kontrak §8.2)

**Mekanisme:** Query deteksi anomali `anomali_si_row` tidak memfilter `branch_id`. Selain itu, `rep_kaskecil_pdf` menggunakan `Content-Disposition: attachment` yang memaksa unduhan langsung, melanggar prinsip Screen-First Preview (`ERP_DOMAIN_CONTRACTS §8.2`).

**Dampak Produksi:** Laporan anomali menampilkan silang antar-cabang dan pengalaman cetak kas kecil tidak sesuai SOP preview.

---

### S-30: Payroll Tax Report — OS Clock `date.today()` + Aritmatika `float` & Truncation `int()` di Excel/CSV

- **File:** `routes/payroll_tax_report_api.py` baris 52, 272–329, 456–638
- **Severity:** SEDANG (Presisi Moneter & Timezone)

**Mekanisme:** Menggunakan `datetime.date.today()` (jam OS, bukan zona waktu cabang) serta mengonversi nominal ke `float` dan memotong via `int()` pada akumulasi ekspor Excel/CSV SPT PPh 21.

**Dampak Produksi:** Risiko selisih pembulatan rupiah pada rekap SPT masa PPh 21 dan pergeseran tanggal default di sekitar tengah malam.

---

### S-31: Project Labor Matrix — Unchunked `IN ({placeholders})` (>999 Crash SQLite) + `float` Totals

- **File:** `payroll/services/project_labor_matrix_service.py` baris 360
- **Severity:** SEDANG (Skalabilitas SQLite & Presisi)

**Mekanisme:** Menyusun `WHERE header_kode IN ({placeholders})` secara langsung untuk seluruh `upah_kodes` tanpa chunking, dan mengakumulasi `column_totals` dengan tipe `float`.

**Dampak Produksi:** Jika slip upah dalam 1 tahun melampaui 999 dokumen (batas default `SQLITE_MAX_VARIABLE_NUMBER`), laporan crash dengan `OperationalError: too many SQL variables`.

---

### S-32: Owner Payroll Summary — 39 Query per Request + Bug Rentang Tanggal Minggu ke-5 Februari

- **File:** `payroll/services/owner_payroll_summary_service.py` baris 55, 64–255
- **Severity:** SEDANG (Performa & Bug Kalender)

**Mekanisme:** Mengeksekusi 39 query SQL terpisah per pemanggilan ringkasan owner. Pada bulan Februari (28 hari), perhitungan rentang minggu ke-5 menghasilkan rentang terbalik `29 - 28 Feb`.

**Dampak Produksi:** Beban I/O tinggi pada dashboard owner dan label/filter minggu ke-5 Februari tidak valid.

---

### S-33: Auth Middleware — `UPDATE sessions SET last_seen_at` pada Request `GET` Memicu SQLite Write-Lock

- **File:** `core/auth.py` baris 144–149
- **Severity:** SEDANG (Concurrency / SQLite Contention)

**Mekanisme:** Setiap 60 detik per sesi aktif, verifikasi token pada endpoint `GET` (read-only) menjalankan `UPDATE sessions SET last_seen_at = ...` yang mengeskalasi koneksi ke write-lock SQLite.

**Dampak Produksi:** Request baca sederhana (`GET`) dapat memicu atau terblokir oleh `database is locked` saat ada transaksi tulis berjalan bersamaan.

---

### S-34: Misc API — `GET /api/version` Menjalankan `audit_integrity()` di Setiap Request

- **File:** `routes/misc_api.py` baris 136
- **Severity:** SEDANG (CPU/IO DoS Amplification)

**Mekanisme:** Endpoint informasi versi yang ringan menjalankan pemindaian `audit_integrity()` setiap kali dipanggil tanpa caching.

**Dampak Produksi:** Polling status/versi berulang oleh banyak tab browser membebani CPU dan I/O database secara tidak perlu.

---

### S-35: Admin Routes — `export_saldo_awal` & `export_coa_backup` Tanpa Filter `branch_id`

- **File:** `routes/admin_routes.py` baris 568, 1017
- **Severity:** SEDANG (Isolasi Multi-Cabang)

**Mekanisme:** Ekspor saldo awal (1017) dan backup COA (568) tidak memfilter `branch_id` (dan backup COA tanpa cut-off historis).

**Dampak Produksi:** Berkas ekspor dapat mencampurkan saldo dari cabang berbeda pada DB konsolidasi.

---

### S-36: Inventory Stocktake Import — Truncation Kuantitas Desimal via `int(qty_fisik_raw)`

- **File:** `routes/inventory_api.py` baris 2167
- **Severity:** SEDANG (Presisi Kuantitas)

**Mekanisme:** `import_stocktake` mengonversi `qty_fisik = int(qty_fisik_raw)`, memotong paksa kuantitas pecahan (misal `12.5 kg` → `12`), padahal mesin stocktake dan inventori mendukung Decimal 6 angka di belakang koma (`_quantize_qty`).

**Dampak Produksi:** Selisih fisik fiktif saat impor stock opname untuk material curah/pecahan (pasir, besi, kabel, semen, kopi).

---

### S-37: Payroll Upload Foto — Extension-Only Check + KTP di `/uploads/` Publik Tanpa Cleanup

- **File:** `payroll/routes/payroll_api_router.py` baris 395–406
- **Severity:** SEDANG (Keamanan File Upload & Privasi)

**Mekanisme:** `upload_foto` hanya memeriksa ekstensi nama berkas tanpa memverifikasi magic-byte gambar, menyimpan foto KTP langsung ke `/uploads/` yang dapat diakses publik tanpa login (terkait K-12), dan tidak menghapus foto lama saat diganti.

**Dampak Produksi:** Risiko unggahan file menyamar dan kebocoran/penumpukan berkas KTP personel.

---

### S-38: Field API & Inventory Return — Endpoint List Tanpa LIMIT

- **File:** `routes/field_api.py` baris 88 (`get_field_active_projects`); `routes/inventory_return_api.py` baris 423 (`list_project_material_returns`)
- **Severity:** SEDANG (Performa)

**Mekanisme:** Kedua endpoint memanggil `fetchall()` tanpa klausa `LIMIT` dan tanpa pagination.

**Dampak Produksi:** Payload JSON membesar tak terbatas seiring akumulasi proyek dan retur material.

---

### S-39: Penggunaan OS Clock (`datetime.now()` / `date.today()`) Alih-Alih `get_current_date_str()`

- **File:** `routes/settings_api.py` baris 422; `routes/fixed_asset_api.py` baris 299; `routes/inventory_api.py` baris 2110; `routes/report_pdf_api.py` baris 2131–2132
- **Severity:** SEDANG (Konsistensi Zona Waktu)

**Mekanisme:** Beberapa endpoint masih menggunakan jam OS lokal (`datetime.now()`/`date.today()`) alih-alih pembantu resmi `get_current_date_str()`/`get_current_time_str()` yang menghormati konfigurasi zona waktu cabang.

**Dampak Produksi:** Tanggal disposal aset atau penamaan dokumen bisa meleset 1 hari jika server berjalan di UTC/zona waktu berbeda.

---

## 🟢 RENDAH (9 Temuan)

---

### R-01: `GET /inv/locations` dan `GET /inv/lots` Tanpa LIMIT

- **File:** `routes/inventory_api.py` baris 268, 717
- **Severity:** RENDAH-SEDANG (Performa)

**Mekanisme:** Kedua endpoint `fetchall()` tanpa LIMIT. Lot bisa tumbuh signifikan.

**Dampak Produksi:** Potensi lambat setelah 1+ tahun produksi (12.000 lot).

---

### R-02: Dashboard N+1 Query pada kas_coas Loop

- **File:** `routes/dashboard_api.py` baris 119–143
- **Severity:** RENDAH (Performa Minor)

**Mekanisme:** 2 query per akun kas/bank dalam loop. Mitigasi: jumlah kas/bank umumnya kecil.

**Dampak Produksi:** Minor latency overhead.

---

### R-03: Project Import — Bare `except:` pada `fv()`

- **File:** `routes/project_api.py` baris 378–382
- **Severity:** RENDAH (Error Handling)

**Bukti Kode:**
```python
def fv(v, default=0):
    try:
        import decimal
        return int(decimal.Decimal(str(v or 0)))
    except:  # bare except
        return default
```

**Dampak Produksi:** Data corruption pada Excel import tersembunyi.

---

### R-04: Inventory — Race Condition pada get_or_create_valuation

- **File:** `core/inventory_valuation.py` baris 144–150
- **Severity:** RENDAH (Concurrency Minor)

**Mekanisme:** INSERT tanpa `ON CONFLICT DO NOTHING` → `IntegrityError` jika 2 thread init bersamaan.

**Dampak Produksi:** HTTP 500 sesekali saat inisialisasi item baru.

---

### R-05: Company Logo — Orphan File Storage Leak Saat Replace/Delete

- **File:** `routes/company_logo_api.py` baris 35–95
- **Severity:** RENDAH (Hygiene / Storage)

**Mekanisme:** File logo lama di `UPLOAD_DIR` tidak dihapus dari disk saat pengguna mengunggah logo baru atau menghapus logo.

**Dampak Produksi:** Akumulasi file yatim di folder `uploads/`.

---

### R-06: Inventory API — Format `created_by`/`updated_by` Tidak Konsisten (Int ID vs String Username)

- **File:** `routes/inventory_api.py` baris 180–490
- **Severity:** RENDAH (Konsistensi Audit)

**Mekanisme:** Endpoint kategori dan item (`put_category`, `delete_category`, `create_item`, `update_item`, `deactivate_item`) menyimpan integer `user['id']`, sedangkan movement & stocktake menyimpan string `user['username']`.

**Dampak Produksi:** Pencarian riwayat operator berdasarkan nama pengguna di kolom audit inventori tidak seragam.

---

### R-07: Payroll API Router — Dead/Misleading Code `b.branch_id` Fallback ke `0`

- **File:** `payroll/routes/payroll_api_router.py` baris 664, 682
- **Severity:** RENDAH (Code Hygiene)

**Mekanisme:** `post_gaji` dan `put_gaji` mengisi `b.branch_id = getattr(req.state.user, 'branch_id', 0)` yang selalu menghasilkan `0` (SYSTEM_ROOT) karena auth diinjeksikan lewat `Depends(get_current_user)`, bukan `req.state.user`. Untungnya `gaji_service` memakai `get_current_branch_id(c)`, namun kode ini menyesatkan.

**Dampak Produksi:** Risiko kebingungan saat pemeliharaan kode di masa depan.

---

### R-08: Project Labor Report — Konversi `float(from_sen(...))` pada Helper `to_rupiah`

- **File:** `payroll/services/project_labor_report_service.py`
- **Severity:** RENDAH (Presisi Minor)

**Mekanisme:** Helper penyajian `to_rupiah` mengonversi Decimal `from_sen(...)` menjadi `float` Python.

**Dampak Produksi:** Risiko artefak floating-point minor pada serialisasi JSON angka sangat besar.

---

### R-09: Banking Router — Dead Unreachable Code di Bawah `HTTPException(410)`

- **File:** `banking/routes/bank_api_router.py` baris 296–312 (`export_delegate`), 398–454 (`import_delegate`)
- **Severity:** RENDAH (Maintainability)

**Mekanisme:** Kedua endpoint langsung melempar `raise HTTPException(410, ...)` di baris pertama, meninggalkan puluhan baris kode impor/ekspor lama yang tidak pernah dapat dieksekusi di bawahnya.

**Dampak Produksi:** Menambah kebisingan audit dan membingungkan pengembang baru.

---

## OBSERVASI POSITIF

Sistem ini memiliki fondasi arsitektur yang kuat:

1. **Presisi Moneter Integer Sen** — Konsisten di mayoritas besar codebase via `to_sen()`/`from_sen()`.
2. **Journal Balance Guard** — `JournalLine.__post_init__` memblokir debit/kredit negatif; `journal_service.py` menolak jurnal tidak seimbang.
3. **Banking Architecture & CSV Import Validation CLEAR** — `posting_service.py` dipensiunkan benar; `banking/services/import_service.py` memverifikasi rantai saldo berjalan, kontrol DB/CR, nomor rekening, dan mengunci per rekening (`c.lock_transaction_key("bank-import:...")`).
4. **Centralized Auth & Frozen-File RBAC Injection** — `main.py` + `routes/__init__.py` (`_apply_t06_get_guards()`) menegakkan autentikasi dan guard baca/tulis terpusat bahkan untuk berkas `[FULL FROZEN FILE]`.
5. **Optimistic Concurrency** pada bank statement (`version + 1`, `WHERE version = ?`) dan stocktake update/post.
6. **Sequential Auto-Drain (Financial Fungibility)** — `pertanggungjawaban` dan DP allocation mengimplementasi drain berurutan sesuai PSAK.
7. **Non-Destructive Cascade Void** — `cascade_void_petty_cash` mempertahankan `petty_cash_lines` sebagai jejak audit.
8. **Subledger-GL Parity Guard** pada payroll (`verify_posted_payroll_liability_parity`).
9. **Inventory Precision** — Decimal 6 desimal (`_QTY_QUANTIZE`), exact full drain (saldo 0 absolut saat habis), negative stock guard multi-layer.
10. **Idempotency Key** — Sudah diinjeksikan otomatis di HTTP client untuk semua mutasi (`frontend-v2/src/api/client.js:119-124`).
11. **Print Audit Log Atomik (`core/audit_service.py`)** — `render_and_record_document` mengunci `copy_no`, menghitung SHA-256 PDF, dan mencatat `document_print_log` secara fail-closed (untuk endpoint yang memanggil signature-nya dengan benar).
12. **SQL Injection: CLEAR** — Parameterisasi ketat (`?`) di seluruh 78 berkas backend yang diaudit.
13. **Deactivation Safety** — `assert_cost_center_safe_to_deactivate` cek komprehensif (PO, Petty Cash, PI, SI, Kwitansi).
14. **Tax Subledger Recording** — `record_tax_ledger_entry` di DP, Sales, Purchase.
15. **Void Draft Cleanup** — Draft berstatus DRAFT dihapus bersih tanpa mencemari GL.
16. **Clean Read-Only Endpoints** — `routes/health_api.py`, `routes/docs_api.py`, `routes/purchase_report_api.py`, `routes/customer_dp_print_api.py`, `gl_engine/policy.py`, `payroll/services/employee_service.py`, `worker_service.py`, `report_service.py` bersih dari celah kritis.

---

## DAFTAR BERKAS YANG SUDAH DIAUDIT (78 Berkas — 100% Cakupan Backend)

| # | Berkas | Baris | Status / Metode Audit |
|---|---|---:|---|
| 1 | `main.py` | 396 | Langsung (Batch 2) |
| 2 | `routes/__init__.py` | 404 | Langsung (Batch 2–3) |
| 3 | `core/db_adapter.py` | 390 | Langsung (Batch 1) |
| 4 | `core/auth.py` | 437 | Langsung (Batch 2) |
| 5 | `core/audit_service.py` | 298 | Langsung (Batch 3) |
| 6 | `core/journal_service.py` | 712 | Langsung (Batch 1) |
| 7 | `core/money.py` | 60 | Langsung (Batch 1) |
| 8 | `core/numbering.py` | 261 | Langsung + Subagent (Batch 1) |
| 9 | `core/inventory_valuation.py` | 1232 | Subagent (Batch 1) |
| 10 | `core/tax_helper.py` | 345 | Langsung (Batch 1) |
| 11 | `core/tax_policy.py` | 417 | Langsung (Batch 1) |
| 12 | `core/tax_settlement_service.py` | 1057 | Langsung (Batch 2) |
| 13 | `core/commercial_tax_settlement_service.py` | 1531 | Langsung (Batch 2) |
| 14 | `core/reconciliation_service.py` | 1501 | Langsung (Batch 1) |
| 15 | `core/idempotency.py` | 68 | Langsung (Batch 1) |
| 16 | `core/version.py` | 51 | Langsung (Batch 1) |
| 17 | `core/po_match_service.py` | 465 | Subagent (Batch 1) |
| 18 | `migrations/runner.py` | 3370 | Skema DDL / Verifikasi Kolom |
| 19 | `gl_engine/policy.py` | 194 | Subagent + Langsung — **CLEAR** |
| 20 | `gl_engine/reports.py` | 2122 | Langsung (Batch 2) |
| 21 | `gl_engine/statements.py` | ~300 | Batch 1 |
| 22 | `routes/health_api.py` | 40 | Langsung (Batch 2) — **CLEAR** |
| 23 | `routes/docs_api.py` | 259 | Langsung (Batch 2) — **CLEAR** |
| 24 | `routes/auth_api.py` | 798 | Langsung (Batch 2) |
| 25 | `routes/settings_api.py` | 1187 | Langsung (Batch 2) |
| 26 | `routes/company_logo_api.py` | 123 | Langsung (Batch 2) |
| 27 | `routes/coa_api.py` | 1018 | Langsung (Batch 2) |
| 28 | `routes/journal_api.py` | 209 | Langsung (Batch 2) |
| 29 | `routes/transactions_api.py` | 434 | Langsung (Batch 2) |
| 30 | `routes/saldo_awal_api.py` | 221 | Subagent (Batch 1) |
| 31 | `routes/period_routes.py` | 1480 | Langsung Penuh (Batch 2) |
| 32 | `routes/annual_closing_routes.py` | 863 | Langsung Penuh (Batch 2) |
| 33 | `routes/reports_api.py` | 1058 | Langsung (Batch 2) |
| 34 | `routes/report_pdf_api.py` | 3223 | Langsung Penuh (Batch 2–3) |
| 35 | `routes/dashboard_api.py` | 239 | Subagent (Batch 1) |
| 36 | `routes/arus_kas_api.py` | 522 | Langsung (Batch 2) |
| 37 | `routes/fixed_asset_api.py` | 495 | Langsung Penuh (Batch 2–3) |
| 38 | `routes/misc_api.py` | 220 | Langsung (Batch 2) |
| 39 | `routes/admin_routes.py` | 1761 | Langsung (Batch 2) |
| 40 | `routes/import_routes.py` | 843 | Langsung (Batch 2) |
| 41 | `routes/branches_api.py` | 135 | Langsung (Batch 2) |
| 42 | `routes/partner_api.py` | 572 | Langsung (Batch 2) |
| 43 | `routes/project_api.py` | 450 | Subagent (Batch 1) |
| 44 | `routes/bank_account_api.py` | 471 | Langsung (Batch 2) |
| 45 | `routes/petty_cash_api.py` | 1998 | Subagent (Batch 1) |
| 46 | `routes/tax_api.py` | 974 | Langsung (Batch 2) |
| 47 | `routes/purchase_api.py` | 1550 | Langsung (Batch 1) |
| 48 | `routes/purchase_order_api.py` | 300 | Subagent (Batch 1) |
| 49 | `routes/purchase_report_api.py` | 277 | Langsung (Batch 2) — **CLEAR** |
| 50 | `routes/material_procurement_report_api.py` | 759 | Langsung (Batch 2) |
| 51 | `routes/sales_api.py` | 1850 | Langsung (Batch 1) |
| 52 | `routes/direct_sales_api.py` | 1014 | Langsung (Batch 2) |
| 53 | `routes/customer_dp_api.py` | 1810 | Subagent (Batch 1) |
| 54 | `routes/customer_dp_print_api.py` | 240 | Langsung (Batch 2) — **CLEAR** |
| 55 | `routes/contractor_billing_api.py` | 2807 | Langsung Penuh (Batch 2) |
| 56 | `routes/inventory_api.py` | 2258 | Langsung Penuh (Batch 2–3) |
| 57 | `routes/inventory_return_api.py` | 500 | Langsung (Batch 2) |
| 58 | `routes/field_api.py` | 502 | Langsung (Batch 2) |
| 59 | `routes/payroll_tax_report_api.py` | 862 | Langsung (Batch 2) |
| 60 | `routes/project_profitability_api.py` | 230 | Subagent (Batch 1) |
| 61 | `routes/project_cash_absorption_api.py` | 1000 | Subagent (Batch 1) |
| 62 | `routes/executive_project_cash_api.py` | 380 | Subagent (Batch 1) |
| 63 | `rab/routes.py` | 443 | Langsung (Batch 3) |
| 64 | `rab/services.py` | 198 | Langsung (Batch 3) |
| 65 | `rab/repositories.py` | 394 | Langsung (Batch 3) |
| 66 | `payroll/routes/payroll_api_router.py` | 933 | Langsung (Batch 3) |
| 67 | `payroll/routes/payroll_payment_router.py` | 311 | Langsung (Batch 3) |
| 68 | `payroll/routes/pdf_api_router.py` | 555 | Langsung (Batch 3) |
| 69 | `payroll/domain/payroll_orchestrator.py` | 186 | Subagent (Batch 1) |
| 70 | `payroll/services/payroll_payment_service.py` | 609 | Subagent (Batch 1) |
| 71 | `payroll/services/kasbon_service.py` | 689 | Langsung (Batch 2) |
| 72 | `payroll/services/gaji_service.py` | 954 | Langsung (Batch 2) |
| 73 | `payroll/services/upah_service.py` | 889 | Langsung (Batch 2) |
| 74 | `payroll/services/gaji_mingguan_service.py` | 363 | Langsung (Batch 2) |
| 75 | `payroll/services/project_labor_matrix_service.py` | 445 | Langsung (Batch 2) |
| 76 | `payroll/services/owner_payroll_summary_service.py` | 269 | Langsung (Batch 2) |
| 77 | `payroll/services/project_labor_report_service.py` + thin wrappers (`employee`/`worker`/`group`/`member`/`report`) | ~639 | Langsung (Batch 2) |
| 78 | `banking/routes/bank_api_router.py` + `banking/services/` (`import_service.py`, `posting_service.py`, `statement_service.py`) + `frontend-v2/src/api/client.js` | ~1414 | Langsung + Subagent (Batch 1 & 3) |

---

## DAFTAR BERKAS YANG GAGAL / BELUM DIAUDIT

**NIHIL (0 berkas gagal).**

Seluruh berkas yang sempat gagal akibat quota subagent pada Batch 1 telah diaudit langsung secara penuh (100% dari 48/48 router aktif pada `GL_ROUTERS` + `AUTH_ROUTER`). Catatan nama berkas yang dulu diduga terpisah di daftar lama:
- `payment_in_api.py` → berada di `routes/sales_api.py` (sudah diaudit penuh).
- `payment_out_api.py` → berada di `routes/purchase_api.py` (sudah diaudit penuh).
- `kwitansi_api.py` → berada di `routes/contractor_billing_api.py` (sudah diaudit penuh).
- `kasbon_api.py` / `employee_api.py` / `bpjs_api.py` → berada di `payroll/routes/payroll_api_router.py` + `payroll/services/` (sudah diaudit penuh).
- `vendor_api.py` / `customer_api.py` → berada di `routes/partner_api.py` (sudah diaudit penuh).
- `bank_api.py` → berada di `routes/bank_account_api.py` & `banking/routes/bank_api_router.py` (sudah diaudit penuh).

*(Utilitas CLI offline di luar runtime API web seperti `tools/*.py` tidak termasuk cakupan audit HTTP server produksi ini.)*

---

## POLA LINTAS-MODUL (CROSS-CUTTING)

### 1. Missing `c.begin_write()` / `c.lock_transaction_key()` — PALING PERVASIF (20+ File)

Pola risiko tertinggi untuk lingkungan multi-user produksi:
- `routes/customer_dp_api.py` — `_apply_dp_core`, `_post_dp_core`, `_void_dp_core`, `_resolve_dp_core` (K-06)
- `routes/petty_cash_api.py` — `refund_global`, `create`, `update`, `del` (K-07)
- `payroll/services/payroll_payment_service.py` — `create_draft`, `post`, `void` (K-08, K-09)
- `routes/contractor_billing_api.py` — `create`, `post`, `void`, `retention-claim` (K-14)
- `payroll/services/kasbon_service.py` — `post_kasbon`, `disburse_kasbon` (K-19)
- `payroll/services/gaji_service.py`, `upah_service.py`, `gaji_mingguan_service.py` — `put_*`, `del_*` (K-20)
- `routes/direct_sales_api.py` — `create`, `void` (K-21)
- `routes/fixed_asset_api.py` — `post_depreciation`, `del_fixed_asset`, `generate_schedule` (K-22, T-24)
- `routes/inventory_return_api.py` & `routes/inventory_api.py` — `void_project_material_return`, `_void_movement_core`, `void_stocktake` (K-23)
- `rab/services.py` — `approve_version`, `create_version` (K-28)
- `routes/auth_api.py` — `login` lockout counter, `refresh_token` (T-26)
- `routes/transactions_api.py` — `post_transaction`, `del_transaction` (T-30)
- `routes/purchase_order_api.py` — `create`, `update`, `post`, `void` (T-19)
- `routes/saldo_awal_api.py` — `post`, `del`, `lock` (K-02..K-04)
- `routes/tax_api.py` — SCD Type 2 conflict check (S-19)
- `banking/services/statement_service.py` — `update_statement` (S-14)

### 2. Multi-Branch Isolation & Master-Data Join Defects (10+ File)

- **Cross-Branch IDOR (tanpa filter `branch_id`):** `rab/routes.py` + `rab/repositories.py` (K-28), `routes/report_pdf_api.py` RAB/Movement/Stocktake/Sales Invoice (T-29), `routes/inventory_api.py` lots & valuation reconcile (T-40), `routes/annual_closing_routes.py` (S-23), `routes/period_routes.py` (S-25), `routes/direct_sales_api.py` (S-27), `routes/contractor_billing_api.py` (S-28), `routes/reports_api.py` (S-29), `routes/admin_routes.py` (S-35).
- **Master-Data Branch Join 0-Row Bug (karena master ber-`head_branch_id`):** `routes/report_pdf_api.py` `MASTER_DATA_CONFIG` (K-26), `routes/payroll_tax_report_api.py` & `routes/report_pdf_api.py` payroll PDFs (T-23), `routes/bank_account_api.py` COA filter (S-21), `core/inventory_valuation.py` global WA (K-10).
- **Missing `assert_head_branch`:** `routes/import_routes.py` `import_ter` (T-37), `routes/project_api.py` `import_cc` (S-17), `routes/partner_api.py` `payment-terms` (S-20).

### 3. Live Runtime Crash / Logic Bugs yang Sudah Pasti Gagal di Produksi

- `routes/inventory_api.py:514` (`GET /inv/items/{kode}`) — Closed DB connection crash 500 (K-24).
- `routes/report_pdf_api.py:1348, 1569` (Print PDF RAB & Surat Jalan) — `TypeError` signature mismatch 500 (K-25).
- `routes/report_pdf_api.py:2066, 2101` (Master Data PDF `bank-account`, `saldo-awal`, `vendor`/`customer`) — `KeyError` 500 & kolom selalu nol/kosong (K-26).
- `rab/routes.py:313–314` (`DELETE /api/rab/items/{item_kode}`) — Dead recalculation (K-27).
- `routes/auth_api.py:575–580` (`heartbeat`) — Revocation selalu di-rollback (K-13).
- `routes/inventory_api.py:1759/1795/1853` (`_post_stocktake_core`) — `line_loc` diabaikan, cross-location corruption (K-23).
- `payroll/services/project_labor_matrix_service.py:138–152` — Cartesian product inflasi N× kasbon proyek (T-21).
- `routes/material_procurement_report_api.py:402–404` — Fabricated `// 2` split untuk `SEBAGIAN` (T-22).

### 4. Missing `LIMIT` & N+1 / Full-Table Scan Bottlenecks (25+ Endpoint)

| Kategori | File & Endpoint Terdampak |
|---|---|
| **Unbounded GET / PDF** | `sales_api.py` (`/invoices`, `/payments-in`), `customer_dp_api.py`, `petty_cash_api.py`, `contractor_billing_api.py` (T-35), `report_pdf_api.py` (T-43: slip-klip tanpa filter wajib, registers), `commercial_tax_settlement_service.py` (T-28: all-time scan), `tax_settlement_service.py` (S-18), `partner_api.py` (S-20), `coa_api.py` (S-24), `period_routes.py` (S-25), `annual_closing_routes.py` (S-23), `field_api.py` & `inventory_return_api.py` (S-38), `inventory_api.py` (R-01), `saldo_awal_api.py`, `project_api.py`, `payroll_payment_service.py`, `inventory_valuation.py`, `fixed_asset_api.py` (T-24). |
| **N+1 Query Storms** | `executive_project_cash_api.py` & `project_cash_absorption_api.py` (T-20), `report_pdf_api.py` RAB 4-level & disbursement (T-29, T-43), `rab/routes.py` 4-level (T-41), `field_api.py` 300+ query (T-31), `gl_engine/reports.py` 1.000+ query (T-33), `gaji_service.py` & `upah_service.py` 600+ query (T-34), `contractor_billing_api.py` (T-35), `reports_api.py` (T-36), `fixed_asset_api.py` (T-24), `tax_api.py` (S-19), `arus_kas_api.py` (S-22), `coa_api.py` (S-24), `owner_payroll_summary_service.py` 39 query (S-32). |

### 5. `LIKE` Pattern pada Teks Bebas & Negative Money Exploits

- **`LIKE` rapuh (15+ lokasi):** `sales_api.py`, `contractor_billing_api.py`, `period_routes.py`, `journal_service.py`, `petty_cash_api.py`, `project_cash_absorption_api.py`, `executive_project_cash_api.py`, `arus_kas_api.py`.
- **Negative / Over-Claim Money:** `customer_dp_api.py` (K-05), `contractor_billing_api.py` retention over-claim & silent clamping (K-14, S-28), `payroll_orchestrator.py` (T-08), `payroll_payment_service.py` (T-09), `project_api.py` (T-12), `inventory_valuation.py`, `rab/services.py` (T-41).

---

## REKOMENDASI TINDAKAN (PRIORITAS EKSEKUSI CHAT BARU)

### Gelombang 1 — Blocker Kritis Wajib Sebelum Go-Live (Stop-Ship)

1. **Keamanan & Availability Dasar (K-11, K-12, K-13, K-15, K-16, K-17, T-25, T-26, T-39):**
   - Cabut/ganti time-bomb `verify_license_time()` (K-11).
   - Tutup static mount publik `/config`, `/uploads`, `/db-test` di balik endpoint terautentikasi (K-12) dan blokir `.svg` / tambah validasi magic-byte (T-25, S-37).
   - Commit eksplisit sebelum raise 401 di `/api/auth/heartbeat` (K-13) + kunci brute-force counter & refresh token (T-26).
   - Pasang `require_reserved_role()` pada `POST /db-config`, `ensure-folder`, `numbering-rules/*`, `settings/ui` (K-15, T-39) dan lindungi `GET /api/settings`.
   - Ganti `shutil.copy2` & `FileResponse(DB_PATH)` dengan SQLite Online Backup API `conn.backup()` + cleanup temp file (K-16).
   - Kunci/hapus atau batasi ketat `POST /api/admin/db-audit/apply-patch` (K-17).
2. **Perbaikan Bug Crash 500 & Salah Hitung Aktif (K-24, K-25, K-26, K-27, K-14, K-18, K-23, T-21, T-22, T-24):**
   - Perbaiki indentasi `get_item` (`routes/inventory_api.py:514`, K-24).
   - Perbaiki pemanggilan `render_and_record_document` di `print_rab_estimate` & `print_movement_voucher` (K-25).
   - Perbaiki kolom & filter cabang `MASTER_DATA_CONFIG` (K-26).
   - Pindahkan `recalculate_full_chain` / ambil `kelompok_kode` sebelum `delete_item` di `rab/routes.py` (K-27).
   - Tambah validasi batas maksimum `nominal_retensi_sen <= retensi_potongan_sen` (K-14).
   - Perbaiki `import_saldo_awal` (format `YYYY-MM` + `branch_id` + zero-sum check, K-18) dan `saldo_awal_api.py` (K-02..K-04).
   - Gunakan `line_loc` di `_post_stocktake_core` (K-23).
   - Perbaiki Cartesian product kasbon proyek (T-21), hapus split palsu `// 2` di laporan pengadaan (T-22), dan implementasikan `SALDO_MENURUN` PSAK 16 (T-24).
3. **Serialisasi Concurrency Finansial (K-06..K-09, K-14, K-19..K-23, K-28, T-19, T-30):**
   - Pasang `c.begin_write()` + `c.lock_transaction_key(...)` secara sistematis pada seluruh jalur create/post/void/disburse/claim/approve di DP, Petty Cash, Contractor Billing, Payroll Payment, Kasbon, Gaji/Upah/Mingguan, POS, Fixed Asset, Inventory Void/Stocktake, RAB Approve, PO, dan Transactions.
4. **Integritas Multi-Cabang & Akuntansi (K-10, K-28, T-23, T-27, T-29, T-40, T-42, T-44):**
   - Gunakan `get_valuation_unit_cost_sen` per cabang (K-10).
   - Hapus syarat `e.branch_id = gl.branch_id` / `w.branch_id = ul.branch_id` pada laporan pajak PPh 21 & PDF payroll (T-23).
   - Tambah filter `branch_id` di seluruh endpoint RAB (K-28), PDF RAB/Movement/Stocktake/Sales Invoice (T-29), Lot/Reconcile (T-40), serta guard consolidation di `del_gaji_mingguan` (T-27).
   - Ubah `GET /upah/{kode}/print` menjadi `POST` + tambah guard tolak cetak `DRAFT` (T-42) + injeksi `actor` pada CRUD master payroll (T-44).
5. **Kesiapan Skema DBV (K-01):** Pastikan seluruh kebutuhan skema final terakomodir sebelum go-live atau siapkan prosedur migrasi terkontrol.

### Gelombang 2 — Skalabilitas & Hygiene Produksi (Pasca-Blocker)

6. **Performa & Batas Data (T-20, T-28, T-31..T-36, T-41, T-43, S-01..S-03, S-18..S-26, S-31..S-34, S-38):**
   - Wajibkan filter / tambahkan `LIMIT` pada semua endpoint list & PDF (terutama `slip-klip` dan `commercial_tax_settlement_service` SQL date filter).
   - Ganti pola N+1 terberat (Field Groups, Payroll Calculate, RAB 4-level, Commercial Tax Summary, Executive Project Cash) dengan batch query / `GROUP BY`.
   - Pindahkan `evaluate_period_checklist` keluar dari annual write lock (T-32), chunk `IN (...)` >500 (S-31), dan hindari `UPDATE sessions` di jalur `GET` (S-33).
7. **Kepatuhan Kontrak ERP & Clean-Up (T-02, T-16..T-18, S-04..S-17, S-27..S-30, S-35..S-39, R-01..R-09):**
   - Hilangkan `LIKE` pada kolom keterangan bebas dan hardcode COA.
   - Pindahkan `check_period_lock` setelah guard `DRAFT` (Sunken Flaw #9: DP, Petty Cash, Tax Settlement, Kasbon).
   - Ganti OS clock ke `get_current_date_str()` (S-39), gunakan Decimal di `import_stocktake` (S-36), dan ganti bare `except: pass` dengan logging.

---

## MENGAPA CELAH-CELAH INI LOLOS

| Kondisi Produksi | Kondisi Pengembangan | Temuan Terkait |
|---|---|---|
| Skema perlu diubah setelah data riil masuk | Reset database kapan saja | K-01 |
| Melewati Juni 2027 / pindah server beda jam | Uji pada tahun 2026 di 1 laptop | K-11 |
| Pengguna jaringan LAN mengakses URL statis | Localhost developer saja | K-12, T-25, T-39 |
| Backup diambil saat transaksi aktif (WAL) | Backup saat server idle | K-16 |
| 3–10 user menulis bersamaan di jam sibuk | 1 pengembang, 1 request per waktu | T-01, K-06–K-09, K-14, K-19–K-23, K-28, T-26 |
| Staf mengedit keterangan transaksi manual | Semua data dibuat fungsi otomatis | T-02, T-05, T-35 |
| Puluhan ribu transaksi terakumulasi | Puluhan–ratusan baris data uji | T-20, T-28, T-31–T-36, T-43, S-01–S-03, S-31 |
| Saldo awal multi-tahun fiskal | Satu tahun pengujian | K-02–K-04, K-18 |
| Multi-cabang operasional (Kantor Pusat vs Cabang) | Single branch dev (`current == head`) | K-10, K-26, K-28, T-23, T-29, T-40, S-13, S-21 |
| Endpoint PDF/CRUD baru jarang diuji E2E pasca refactor | Refactor signature `audit_service` / kolom DB | K-24, K-25, K-26, K-27, K-13 |
| >50 dokumen/tipe/bulan & >999 slip/tahun | <10 dokumen/tipe | S-05, S-31 |
| COA disesuaikan per perusahaan klien | Satu COA standar pengembangan | T-16–T-18, S-22 |

---

*Dokumen ini diselesaikan pada 2026-11-21 pukul 23:52 WIB oleh AI Agent dalam Mode Review (100% read-only pada kode aplikasi). Tidak ada berkas kode produksi yang diubah.*
