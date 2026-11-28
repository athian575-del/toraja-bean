# LAPORAN INDEPENDENT ZERO-TRUST COUNTER-AUDIT REMEDIASI PRODUCTION READINESS — ERP coffee.co

> **Tanggal Counter-Audit:** 2026-11-22 | **Versi Aktif:** `RC29-v9` / `DBV-87` ([core/version.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py), [version.json](file:///c:/Users/athia/Documents/00CEPLOK%201/version.json))  
> **Mode Operasional:** **MODE REVIEW (100% Read-Only pada Kode Produksi — Tanpa Membaca Berkas Test `tests/*`)**  
> **Metode Verifikasi:** Pemeriksaan langsung implementasi aktual di kode produksi (`.py`, `.jsx`) baris demi baris dari disk, dibandingkan terhadap skema DDL fisik [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) (`DBV-87`), [.agents/rules/AGENT_PROTOCOL.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENT_PROTOCOL.md), dan [.agents/rules/ERP_DOMAIN_CONTRACTS.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/ERP_DOMAIN_CONTRACTS.md).

---

## BAGIAN 1 — LATAR BELAKANG, SUMBER IDE, & REFERENSI HISTORIS

### 1.1 Mengapa Laporan Counter-Audit Ini Ada
1. **Skala Perubahan Masif Lintas Domain:** Pekerjaan remediasi Wave 1A, Wave 1B, Wave 1C, Wave 2, Wave 3, dan Wave 4 menyentuh puluhan berkas backend Python lintas 10 domain (`SYS`, `FIN`, `BNK`, `PAY`, `OPS`, `PUR`, `SAL`, `INV`, `RAB`, `REP`) serta 1 berkas frontend React (`frontend-v2/src/pages/UpahLapanganPage.jsx`).
2. **Keterbatasan Klaim Status & Unit Test (*Anti-Claim / Zero-Trust*):** Klaim `"SELESAI"` di dokumen rencana maupun kelulusan unit test tidak secara otomatis menjamin kode produksi benar secara logika bisnis, akuntansi PSAK, serialisasi concurrency (`lock_transaction_key` sebelum baca status + `rowcount == 1`), maupun isolasi multi-cabang (`head_branch_id` vs `current_branch_id` vs Universal COA). Pengujian otomatis bisa saja hanya menguji jalur bahagia (*happy path*), menggunakan fixture yang longgar, atau tidak menyentuh cabang kode yang rusak (seperti `DELETE /api/tax/rates/{id}` atau `DELETE /api/fixed-assets/{asset_id}` dengan jurnal pelepasan).
3. **Verifikasi Independen Berbasis Fakta Kode Fisik (*Verbatim Source Proof*):** Oleh karena itu, dilakukan counter-audit independen *zero-trust* dengan membaca langsung berkas kode produksi aktual dari disk saat ini — **tanpa membaca berkas `tests/*`** — untuk membuktikan secara verbatim setiap ID satu per satu.

### 1.2 Rantai Referensi & Sumber Ide Historis
- **Audit Awal (120 Temuan pada 78 Berkas Backend — 28 Kritis, 44 Tinggi, 39 Sedang, 9 Rendah):** [docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md)
- **Rencana & Klaim Eksekusi Remediasi (Wave 1A–4, Daftar Skip §0.B, Keputusan Owner `K-01`/`K-11`, Backlog `DBV-88`):** [docs/PLAN_REMEDIATION_PRODUCTION_READINESS_2026-11-22.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/PLAN_REMEDIATION_PRODUCTION_READINESS_2026-11-22.md)
- **Kontrak Otoritatif Sistem:**
  - Protokol Operasional & Disiplin Bukti: [.agents/rules/AGENT_PROTOCOL.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENT_PROTOCOL.md)
  - Kontrak Domain ERP, PSAK, Node Identity, Universal COA, 37 Sunken Flaws, & Dokumen Cetak: [.agents/rules/ERP_DOMAIN_CONTRACTS.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/ERP_DOMAIN_CONTRACTS.md)
  - Cetak Biru Skema Fisik (*Single Foundation Schema* `DBV-87`): [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)

---

## BAGIAN 2 — VERIFIKASI VERBATIM PER WAVE (LENGKAP PER ID)

---

### 2.1 WAVE 1A — 6 LIVE CRASH HTTP 500 & SALAH HITUNG AKTIF

#### 1. `K-24`
- **ID & Masalah Awal:** `K-24` — `GET /inv/items/{kode}` (`get_item` di `routes/inventory_api.py`): `if not r` dan query `has_transaction` berada di luar blok `with db() as c:` sehingga crash HTTP 500 (`Cannot operate on a closed database`).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/inventory_api.py:500-529](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L500-L529)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/items/{kode}")
def get_item(kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("""
            SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
            FROM inv_items i 
            LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? 
            WHERE i.kode = ?
            GROUP BY i.kode
        """, (branch_id, kode))
        r = row(c.fetchone())
        if not r:
            raise HTTPException(status_code=404, detail="Item tidak ditemukan")
        
        # [FIX-AUDIT] Inject has_transaction flag for frontend UI Immutability Lock
        has_transaction = c.execute("""
            SELECT 1 FROM inv_movement_lines WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM inv_stock_balances WHERE inv_item_kode = ? AND (stok_qty != 0 OR stok_booking != 0) UNION ALL
            SELECT 1 FROM inv_lots WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM purchase_invoice_lines WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM purchase_order_lines WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM sales_invoice_lines WHERE inv_item_kode = ? UNION ALL
            SELECT 1 FROM inv_stocktake_lines WHERE inv_item_kode = ?
            LIMIT 1
        """, (kode,) * 7).fetchone()

    r["harga_beli_wa"] = from_sen(r["harga_beli_wa"])
    r["has_transaction"] = bool(has_transaction)
    return r
```
- **Evaluasi Logika & Kontrak:** Blok `if not r:` (baris 512–513) dan query `has_transaction` (baris 516–525) sudah berada sepenuhnya di dalam `with db() as c:`. Katalog master `inv_items` dibaca lintas cabang sementara `inv_stock_balances` difilter `s.branch_id = ?` (`get_current_branch_id(c)`). Query `has_transaction` memeriksa 7 tabel transaksi lintas cabang untuk menjaga kunci immutability master item.

---

#### 2. `T-38`
- **ID & Masalah Awal:** `T-38` — `routes/branches_api.py`: akses indeks tuple `existing[1]` melanggar kontrak dict-mapping `_SQLiteAdapter`, penggunaan `sqlite3.IntegrityError` non-portabel, dan tidak adanya `write_audit` pada `create_branch`, `update_branch`, `delete_branch`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/branches_api.py:7-15](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/branches_api.py#L7-L15), [routes/branches_api.py:38-154](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/branches_api.py#L38-L154)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.post("/api/branches")
def create_branch(b: BranchBody, user: dict = Depends(get_current_user)):
    ...
        write_audit(
            c, "branches", b.branch_id, "INSERT", None,
            {"branch_id": b.branch_id, "kode": safe_kode, "nama": b.nama.strip(), "is_active": 1},
            user=user.get("username", "system"),
        )
    return {"ok": True}

@router.put("/api/branches/{id}")
def update_branch(id: int, b: BranchBody, user: dict = Depends(get_current_user)):
    ...
            write_audit(
                c, "branches", b.branch_id, "UPDATE", existing,
                {"branch_id": b.branch_id, "kode": safe_kode, "nama": b.nama.strip()},
                user=user.get("username", "system"),
            )
        except c.integrity_error() as e:
            ...

@router.delete("/api/branches/{id}")
def delete_branch(id: int, user: dict = Depends(get_current_user)):
    ...
        old_status = existing["is_active"]
        new_status = 0 if old_status == 1 else 1
        c.execute(
            "UPDATE branches SET is_active=?, updated_at=CURRENT_TIMESTAMP WHERE branch_id=?",
            (new_status, id)
        )
        write_audit(
            c, "branches", id, "UPDATE",
            {"branch_id": id, "is_active": old_status},
            {"branch_id": id, "is_active": new_status},
            user=user.get("username", "system"),
        )
```
- **Evaluasi Logika & Kontrak:** `import sqlite3` telah dihapus, kedua handler menggunakan `except c.integrity_error() as e:`, `delete_branch` mengakses `existing["is_active"]`, dan ketiga endpoint menyuntikkan `Depends(get_current_user)` serta memanggil `write_audit(c, "branches", ...)` di bawah `assert_head_branch`.

---

#### 3. `K-25`
- **ID & Masalah Awal:** `K-25` — `routes/report_pdf_api.py` (`print_rab_estimate`, `print_movement_voucher`, `get_bank_statement_report_pdf`): crash HTTP 500 `TypeError` karena salah signature `render_and_record_document`, hardcoded `"System"`, kolom fiktif `currency` pada `bank_accounts`, dan filter `branch_id` rekening bank.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/report_pdf_api.py:1332-1346](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1332-L1346), [routes/report_pdf_api.py:1390-1416](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1390-L1416), [routes/report_pdf_api.py:1620-1646](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1620-L1646), [routes/report_pdf_api.py:1827-1876](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1827-L1876)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/report_pdf_api.py:1334-1341 (_rab_estimate_context)
        "document": {
            "type": "RAB_ESTIMATE",
            "title": "Rencana Anggaran Biaya (RAB)",
            "subtitle": f"{version.get('nama_proyek')} (Versi {version.get('nomor_versi')})",
            "number": version['kode'],
            "date": get_current_date_str(),
            "status": version.get('status') or 'DRAFT',

# routes/report_pdf_api.py:1390-1408 (print_rab_estimate)
@router.post("/api/rab/versions/{version_kode}/pdf-print")
def print_rab_estimate(version_kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from core.audit_service import render_and_record_document
    actor = user.get("username", "system")
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _rab_estimate_context(c, version_kode, generated_by=actor)
            rendered, audit = render_and_record_document(
                c,
                source_table="rab_version",
                document_type="RAB_ESTIMATE",
                document_kode=version_kode,
                branch_id=branch_id,
                printed_by=actor,
                output_format=output_format,
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )

# routes/report_pdf_api.py:1831-1855 (get_bank_statement_report_pdf)
        head_branch_id = get_head_branch_id(c)
        ba = row(c.execute(
            "SELECT id, kode, bank_nama, no_rekening, nama_rekening, coa_kode "
            "FROM bank_accounts WHERE kode = ? AND branch_id = ?",
            (bank_account_kode, head_branch_id)
        ).fetchone())
        ...
        bs_sub_where = "account_id = ? AND branch_id = ? AND tanggal >= ? AND tanggal <= ?"
        params = [account_id, branch_id, start_date, end_date]
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Signature keyword-only `render_and_record_document` cocok 100% dengan [core/audit_service.py:131-142](file:///c:/Users/athia/Documents/00CEPLOK%201/core/audit_service.py#L131-L142) pada `print_rab_estimate` dan `print_movement_voucher`; `actor` diambil dari `Depends(get_current_user)`; kolom fiktif `currency` dihapus dari query `bank_accounts`; dan lookup `bank_accounts` memakai `head_branch_id`.
  2. **CELAH KRITIS 1 — Crash HTTP 500 saat Cetak RAB Berstatus `APPROVED`:** Di DDL [migrations/runner.py:2000](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2000), `rab_version.status` bernilai `'DRAFT'` atau `'APPROVED'`. Namun `_rab_estimate_context` (baris 1340) mengirim `"status": version.get('status') or 'DRAFT'` tanpa memetakan `'APPROVED' -> 'POSTED'`. Padahal `core/pdf_generator.py:18,145-147` mewajibkan `_DOCUMENT_STATUSES = frozenset({"DRAFT", "POSTED", "VOID"})` dan melempar `DocumentRenderError` jika status adalah `'APPROVED'`!
  3. **CELAH 2 — Asimetri `branch_id` `bank_accounts` vs `bank_statements`:** `bank_statements` di DDL (`migrations/runner.py:727-728`) memiliki FK komposit `FOREIGN KEY (account_id, branch_id) REFERENCES bank_accounts(id, branch_id)`. Karena `bank_accounts` ber-`branch_id = head_branch_id`, filter `bank_statements WHERE account_id = ? AND branch_id = current_branch_id` di node cabang selalu menghasilkan 0 baris. Selain itu, `LEFT JOIN bank_statement_lines bsl` di baris 1873 belum menyertakan `AND bsl.is_void = 0`.

---

#### 4. `K-26`
- **ID & Masalah Awal:** `K-26` — `routes/report_pdf_api.py` (`MASTER_DATA_CONFIG` & `get_master_data_report_pdf`): crash `KeyError` (`nama_bank`, `atas_nama`, `kategori_kode`), kolom salah (`credit`, `telepon`, `spesialisasi`, `nama_grup`, `pimpinan`), status `"APPROVED"` ditolak `_DOCUMENT_STATUSES`, dan filter `WHERE branch_id = current_branch_id` mengembalikan 0 baris di cabang.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/report_pdf_api.py:1987-2250](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1987-L2250)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    "employee": {
        "table": "employees",
        "scope": "hq_master",
        ...
    },
    "worker": {
        "table": "workers",
        "scope": "hq_master",
        ...
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama": r["nama"],
            "spesialisasi": r.get("keahlian") or "-",
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
    "fixed-asset": {
        "table": "fixed_assets",
        "scope": "branch",
        "select": "SELECT fa.*, ac.nama AS kategori_nama FROM fixed_assets fa LEFT JOIN asset_categories ac ON ac.id = fa.category_id",
        "branch_col": "fa.branch_id",
        ...
    },
    "bank-account": {
        "table": "bank_accounts",
        "scope": "hq_master",
        ...
        "mapper": lambda r: {
            "kode": r["kode"],
            "nama_bank": r["bank_nama"],
            "no_rekening": r["no_rekening"],
            "atas_nama": r["nama_rekening"],
            "status": "Aktif" if r["is_active"] else "Non-Aktif"
        }
    },
```
```python
        select_sql = config.get("select") or f"SELECT * FROM {config['table']}"
        scope = config.get("scope", "branch")
        if scope == "global":
            query = f"{select_sql} ORDER BY {config['order']}"
            rows_db = c.execute(query).fetchall()
        elif scope == "hq_master":
            target_branch_id = get_head_branch_id(c)
            branch_col = config.get("branch_col", "branch_id")
            query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
            rows_db = c.execute(query, (target_branch_id,)).fetchall()
        else:
            branch_col = config.get("branch_col", "branch_id")
            query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
            rows_db = c.execute(query, (branch_id,)).fetchall()
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Status dokumen sudah `"POSTED"` (baris 2230); seluruh 7 kolom mismatch terhadap DDL (`no_telp`, `keahlian`, JOIN `asset_categories`, `bank_nama`/`nama_rekening`, `nama`/`mandor_worker_kode`, `kredit`) sudah diperbaiki; `coa` menggunakan `"scope": "global"` (tanpa filter `branch_id`, patuh Universal COA §4.B); `vendor`, `customer`, `inventory`, `cost-center`, `bank-account` memakai `"hq_master"` (`head_branch_id`); dan `fixed-asset`, `labor-group`, `saldo-awal` memakai `"branch"` (`current_branch_id`).
  2. **CELAH DRIFT SCOPE `employee` & `worker`:** `MASTER_DATA_CONFIG` memfilter `employees` dan `workers` dengan `WHERE branch_id = head_branch_id` (`"scope": "hq_master"`). Namun di kode produksi riil, `EmployeeRepository.create` ([payroll/repositories/employee_repo.py:44](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/employee_repo.py#L44)) dan `WorkerRepository.create` ([payroll/repositories/worker_repo.py:80](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/worker_repo.py#L80)) menyimpan `branch_id = get_current_branch_id(c)` (tanpa `assert_head_branch`), dan `post_setup_node` ([routes/settings_api.py:715,729](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L715)) dalam mode `LOCAL` mengklaim `employees` dan `workers` ke `b.local_id`. Akibatnya, di node cabang (`current_branch_id != head_branch_id`), personel yang dibuat/diklaim di cabang tidak tampil pada PDF master data.

---

#### 5. `T-43` (Crash Slip-Klip)
- **ID & Masalah Awal:** `T-43` (crash slip-klip) — `routes/report_pdf_api.py` (`print_purchase_slip_klip` & `_purchase_slip_klip_context`): crash `DocumentRenderError: document is missing: date` dan crash `LookupError` karena memanggil `render_and_record_document(source_table="purchase_invoices", document_kode=number_range)`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/report_pdf_api.py:3143-3356](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L3143-L3356)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    return {
        "branch": branch_ctx,
        "document": {
            "type": "SLIP_KLIP_NOTA",
            "title": "Slip Rekap Bukti Klip Nota",
            "number": number_range,
            "number_range": number_range,
            "date": get_current_date_str(),
            "status": "POSTED",
        },
...
            rendered = render_business_document(
                context,
                output_format=output_format,
                preview=False,
                copy_no=1,
                template_name="slip_klip_nota_a5.html",
            )
            write_audit(
                c,
                "purchase_invoices",
                context["document"]["number_range"],
                "INSERT",
                None,
                {
                    "report_type": "SLIP_KLIP_NOTA",
                    "active_count": context["active_count"],
                    "void_count": context["void_count"],
                    "output_format": output_format,
                },
                user=username,
            )
```
- **Evaluasi Logika & Kontrak:** `"date": get_current_date_str()` sudah ditambahkan ke `context["document"]`, `render_and_record_document` diganti dengan `render_business_document(..., template_name="slip_klip_nota_a5.html")` + `write_audit`, dan pemanggilan tanpa satu pun filter (`kodes`/`start_kode`/`start_date`) ditolak dengan HTTP 400 di kedua fungsi. *(Evaluasi batas jumlah `kodes` pada aspek skalabilitas Wave 3 dibahas di §2.5 `T-43`).*

---

#### 6. `K-27`
- **ID & Masalah Awal:** `K-27` — `DELETE /api/rab/items/{item_kode}` (`rab/routes.py` & `rab/services.py`): memanggil `recalculate_full_chain(conn, item_kode)` setelah `repo.delete_item(conn, item_kode)` sehingga `get_item_by_kode` selalu `None` dan `total_rab` tidak pernah dihitung ulang.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [rab/routes.py:354-371](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py#L354-L371), [rab/services.py:27-57](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py#L27-L57)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# rab/routes.py:359-369
            item = repo.get_item_by_kode(conn, item_kode)
            if not item:
                raise HTTPException(status_code=404, detail="Item tidak ditemukan")
            repo.assert_rab_branch(item['branch_id'], user['branch_id'])
            kelompok_kode = item['kelompok_kode']
            fase_kode = conn.execute("SELECT fase_kode FROM rab_kelompok WHERE kode=?", (kelompok_kode,)).fetchone()['fase_kode']
            version_kode = repo.get_version_kode_by_fase(conn, fase_kode)
            repo.assert_version_is_draft(conn, version_kode)
            repo.delete_item(conn, item_kode)
            svc.recalculate_from_kelompok(conn, kelompok_kode, user['id'])

# rab/services.py:42-50
def recalculate_from_kelompok(conn, kelompok_kode: str, updated_by: int) -> None:
    """Memicu pembaruan nilai berantai mulai dari tingkat kelompok hingga ke versi RAB teratas."""
    recalculate_kelompok(conn, kelompok_kode, updated_by)

    fase_kode = repo.get_fase_kode_by_kelompok(conn, kelompok_kode)
    recalculate_fase(conn, fase_kode, updated_by)

    version_kode = repo.get_version_kode_by_fase(conn, fase_kode)
    recalculate_version(conn, version_kode, updated_by)
```
- **Evaluasi Logika & Kontrak:** `kelompok_kode = item['kelompok_kode']` diekstrak sebelum `repo.delete_item(conn, item_kode)`, lalu `svc.recalculate_from_kelompok` memperbarui secara berantai `rab_kelompok.subtotal`, `rab_fase.subtotal`, dan `rab_version.total_rab` dalam satu transaksi atomik.

---

### 2.2 WAVE 1B — KEAMANAN, AKSES, SESI, & BACKUP PRODUKSI

#### 1. `K-12`
- **ID & Masalah Awal:** `K-12` — `main.py`: static mount publik `/config` dan `/uploads` serta route diagnostik `/db-test` dapat diakses tanpa autentikasi (kebocoran `db_config.json` dan foto KTP di `/uploads/`).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [main.py:245-268](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L245-L268), [main.py:328-337](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L328-L337)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
_DISALLOWED_UPLOAD_EXTS = frozenset({".svg", ".html", ".htm", ".js", ".mjs", ".xml"})


@app.get("/uploads/{filename}")
def get_uploaded_file(filename: str, user: dict = Depends(get_current_user)):
    """Serve uploaded files only to authenticated users with path-traversal & active-content guards."""
    if not filename or filename in (".", "..") or os.path.basename(filename) != filename:
        raise HTTPException(status_code=404, detail="Berkas tidak ditemukan.")
    ext = os.path.splitext(filename)[1].lower()
    if ext in _DISALLOWED_UPLOAD_EXTS:
        raise HTTPException(status_code=403, detail="Tipe berkas tidak diizinkan.")
    real_dir = os.path.realpath(UPLOAD_DIR)
    real_target = os.path.realpath(os.path.join(real_dir, filename))
    if os.path.commonpath([real_dir, real_target]) != real_dir or real_target == real_dir:
        raise HTTPException(status_code=404, detail="Berkas tidak ditemukan.")
    if not os.path.isfile(real_target):
        raise HTTPException(status_code=404, detail="Berkas tidak ditemukan.")
    return FileResponse(
        real_target,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=300",
        },
    )
...
@app.get("/db-test", dependencies=[Depends(require_reserved_role())])
@app.get("/db_test.html", dependencies=[Depends(require_reserved_role())])
def db_test_tool():
    if os.environ.get("GL_ENABLE_DEV_TOOLS") != "1":
        return JSONResponse(status_code=404, content={"detail": "Not Found"})
```
- **Evaluasi Logika & Kontrak:** `app.mount("/config", ...)` dan `app.mount("/uploads", ...)` telah dihapus total. Endpoint `/uploads/{filename}` wajib terautentikasi (`Depends(get_current_user)`), memeriksa `os.path.basename(filename) == filename` dan `os.path.commonpath([real_dir, real_target]) == real_dir` (bebas bug prefix string `startswith`), memblokir ekstensi aktif (`.svg`, `.html`, `.js`, `.xml`), serta menyertakan `X-Content-Type-Options: nosniff`. Route `/db-test` dan `/db_test.html` dijaga `require_reserved_role()` sekaligus flag `GL_ENABLE_DEV_TOOLS == "1"`.

---

#### 2. `K-13`
- **ID & Masalah Awal:** `K-13` — `routes/auth_api.py` (`heartbeat`): saat `device-mismatch` terdeteksi, `UPDATE sessions SET revoked = 1` selalu ter-rollback karena `raise HTTPException(401)` dieksekusi di dalam `with db() as c:` tanpa `c.raw_conn().commit()`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/auth_api.py:582-592](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/auth_api.py#L582-L592)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        hdr_device = request.headers.get("X-Device-Id")
        if hdr_device:
            hdr_device = hdr_device.strip()
            if sess["device_id"] and hdr_device != sess["device_id"]:
                c.execute(
                    "UPDATE sessions SET revoked = 1, revoked_reason = 'device-mismatch' WHERE session_id = ?",
                    (sid,),
                )
                c.raw_conn().commit()
                raise HTTPException(401, "Device ID tidak cocok. Sesi telah dicabut.")
```
- **Evaluasi Logika & Kontrak:** `c.raw_conn().commit()` dipanggil tepat sebelum `raise HTTPException(401, ...)`, selaras dengan [core/auth.py:133](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py#L133) dan patuh kontrak `_SQLiteAdapter` (`ERP_DOMAIN_CONTRACTS §2.4`).

---

#### 3. `K-15`
- **ID & Masalah Awal:** `K-15` — `routes/settings_api.py`: endpoint `PUT /api/numbering-rules/{entity_name}`, `POST /api/numbering-rules/bulk-reset`, `POST /api/settings/db-config`, dan `POST /api/settings/ensure-folder` tidak memiliki `require_reserved_role()` dan `write_audit`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/settings_api.py:762-828](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L762-L828), [routes/settings_api.py:1106-1145](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L1106-L1145)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.put("/api/numbering-rules/{entity_name}", dependencies=[Depends(require_reserved_role())])
def put_numbering_rule(entity_name: str, b: NumberingRuleUpdateBody, user: dict = Depends(get_current_user)):
    ...
        write_audit(
            c, "numbering_rules", entity_name, "UPDATE",
            old_rule,
            {"prefix": prefix, "sequence_padding": b.sequence_padding, "reset_sequence": bool(b.reset_sequence)},
            user=actor,
        )
    return {"ok": True}

@router.post("/api/numbering-rules/bulk-reset", dependencies=[Depends(require_reserved_role())])
def post_bulk_reset_numbering(b: BulkNumberingResetBody, user: dict = Depends(get_current_user)):
    ...
        write_audit(
            c, "numbering_rules", "bulk-reset", "UPDATE",
            None, {"entities": list(b.entities)}, user=actor,
        )

@router.post("/api/settings/db-config", dependencies=[Depends(require_reserved_role())])
def post_db_config(b: DBConfigBody, user: dict = Depends(get_current_user)):
    save_db_config(b.db_folder, b.db_name)
    with db() as c:
        write_audit(
            c, "settings", "db-config", "UPDATE",
            None, {"db_folder": b.db_folder, "db_name": b.db_name},
            user=user.get("username", "system"),
        )
    return {"ok": True}

@router.post("/api/settings/ensure-folder", dependencies=[Depends(require_reserved_role())])
def post_ensure_folder(b: EnsureFolderBody, user: dict = Depends(get_current_user)):
    ok = ensure_directory(b.path)
    if not ok:
        raise HTTPException(400, "Gagal membuat folder. Pastikan path valid.")
    with db() as c:
        write_audit(
            c, "settings", "ensure-folder", "INSERT",
            None, {"path": b.path},
            user=user.get("username", "system"),
        )
    return {"ok": True}
```
- **Evaluasi Logika & Kontrak:** Keempat endpoint (plus `POST /api/settings/ui` di baris 1213) sudah diproteksi `dependencies=[Depends(require_reserved_role())]` dan mencatat `write_audit` dengan `user.get("username", "system")`. *(Catatan pertahanan-dalam minor: `ensure_directory` di `core/database/browser.py:54-61` masih mengizinkan reserved role membuat direktori pada path OS mana pun untuk keperluan pemilih folder DB desktop).*

---

#### 4. `K-16`
- **ID & Masalah Awal:** `K-16` — `routes/misc_api.py` (`backup_db`) dan `routes/admin_routes.py` (`db_audit_download`): menggunakan `shutil.copy2` dan `FileResponse(DB_PATH)` mentah pada SQLite WAL aktif yang menghasilkan backup korup dan kebocoran file di disk.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/db_adapter.py:383-416](file:///c:/Users/athia/Documents/00CEPLOK%201/core/db_adapter.py#L383-L416), [routes/misc_api.py:238-255](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/misc_api.py#L238-L255), [routes/admin_routes.py:1163-1186](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L1163-L1186)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# core/db_adapter.py:383-416
def create_safe_sqlite_snapshot() -> str:
    """Create a WAL-consistent temporary SQLite/SQLCipher snapshot using online backup API."""
    import tempfile
    if DB_DRIVER != "sqlite":
        raise RuntimeError("Snapshot SQLite hanya tersedia pada backend SQLite.")
    active_path = _get_active_db_path()
    if not active_path or not os.path.exists(active_path):
        raise FileNotFoundError("File database fisik aktif tidak ditemukan.")
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
    tmp_path = tmp.name
    tmp.close()
    src_conn = None
    dst_conn = None
    try:
        src_conn = _driver.connect(active_path, timeout=30.0)
        _apply_sqlcipher_key(src_conn)
        dst_conn = _driver.connect(tmp_path)
        _apply_sqlcipher_key(dst_conn)
        src_conn.backup(dst_conn)
        dst_conn.commit()
        return tmp_path
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise
    finally:
        if dst_conn is not None:
            dst_conn.close()
        if src_conn is not None:
            src_conn.close()
```
- **Evaluasi Logika & Kontrak:** Kedua endpoint menggunakan `create_safe_sqlite_snapshot()` yang memanggil SQLite Online Backup API `src_conn.backup(dst_conn)` (dengan dukungan `_apply_sqlcipher_key`), menutup kedua koneksi di `finally`, dan menghapus file sementara via `background=BackgroundTask(os.unlink, tmp_path)`.

---

#### 5. `K-17`
- **ID & Masalah Awal:** `K-17` — `POST /api/admin/db-audit/apply-patch` (`routes/admin_routes.py`): mengeksekusi SQL mentah bebas via `c.executescript(body.sql)` yang tidak atomik dan melewati seluruh guard audit/GL.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/admin_routes.py:1188-1207](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L1188-L1207)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.post("/db-audit/apply-patch")
def db_audit_apply_patch(body: PatchBody, user: dict = Depends(get_current_user)):
    import os
    _require_reserved_role(user)
    if os.environ.get("GL_ALLOW_RAW_SQL_PATCH") != "1":
        raise HTTPException(
            410,
            "Endpoint raw SQL patch dinonaktifkan demi integritas audit & GL.",
        )
```
- **Evaluasi Logika & Kontrak:** Endpoint dinonaktifkan secara default di produksi dengan HTTP 410 kecuali variabel lingkungan `GL_ALLOW_RAW_SQL_PATCH == "1"` diaktifkan secara eksplisit dan pemanggil memiliki reserved role.

---

#### 6. `T-25`
- **ID & Masalah Awal:** `T-25` — `routes/company_logo_api.py`: mengizinkan ekstensi `.svg` tanpa sanitasi dan tanpa validasi magic-byte (celah Stored XSS).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/company_logo_api.py:13-33](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/company_logo_api.py#L13-L33), [core/utils/__init__.py:128-160](file:///c:/Users/athia/Documents/00CEPLOK%201/core/utils/__init__.py#L128-L160)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# core/utils/__init__.py:128-160
_SAFE_IMAGE_EXTS = frozenset({"png", "jpg", "jpeg", "webp"})


def validate_safe_image_upload(
    filename: str, content: bytes, max_bytes: int = 5 * 1024 * 1024
) -> str:
    """Validate image extension, non-empty size limit, and magic bytes (PNG/JPEG/WEBP)."""
    ...
    is_png = content.startswith(b"\x89PNG\r\n\x1a\n")
    is_jpeg = content.startswith(b"\xff\xd8\xff")
    is_webp = len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"

    valid_magic = (
        (ext == "png" and is_png)
        or (ext in ("jpg", "jpeg") and is_jpeg)
        or (ext == "webp" and is_webp)
    )
    if not valid_magic:
        raise HTTPException(400, "Isi berkas tidak cocok dengan format gambar yang diizinkan (PNG/JPEG/WEBP).")
    return ext
```
- **Evaluasi Logika & Kontrak:** `.svg` telah dihapus dari `_ALLOWED_EXTENSIONS` dan `_SAFE_IMAGE_EXTS`. `upload_company_logo` memanggil `validate_safe_image_upload` yang memverifikasi kecocokan ekstensi dengan *magic bytes* biner (`PNG`, `JPEG`, `WEBP`).

---

#### 7. `T-26`
- **ID & Masalah Awal:** `T-26` — `routes/auth_api.py`: race condition pada brute-force lockout counter di `login()`, replay refresh token di `refresh_token()`, dan nested `with db() as c_rev:` di `me()`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/auth_api.py:171-260](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/auth_api.py#L171-L260) (`login`), [routes/auth_api.py:490-515](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/auth_api.py#L490-L515) (`refresh_token`), [routes/auth_api.py:644-664](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/auth_api.py#L644-L664) (`me`)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# login() — baris 172-175 & 254-257
        user_row = find_user_by_username(c, body.username)
        if user_row and user_row["is_active"] != 0:
            c.lock_transaction_key(f"auth-login:{user_row['id']}")
            user_row = find_user_by_username(c, body.username)
...
                            c.execute(
                                "UPDATE users SET jumlah_gagal_login = COALESCE(jumlah_gagal_login, 0) + 1 WHERE id=?",
                                (user["id"],),
                            )

# refresh_token() — baris 496-515
        c.lock_transaction_key(f"auth-session:{old_sid}")
        sess = c.execute(
            "SELECT device_id, revoked FROM sessions WHERE session_id = ?",
            (old_sid,),
        ).fetchone()
        ...
        c.execute(
            "UPDATE sessions SET revoked = 1, revoked_reason = 'rotate' WHERE session_id = ? AND revoked = 0",
            (old_sid,),
        )
        if c.rowcount != 1:
            raise HTTPException(401, "Sesi sudah dirotasi atau dicabut.")

# me() — baris 656-663
        header_device_id = request.headers.get("X-Device-Id")
        if header_device_id and session["device_id"] and header_device_id != session["device_id"]:
            c.execute(
                "UPDATE sessions SET revoked = 1, revoked_reason = 'device-mismatch' WHERE session_id = ?",
                (sid,),
            )
            c.raw_conn().commit()
            raise HTTPException(401, "Device ID tidak cocok. Sesi telah dicabut.")
```
- **Evaluasi Logika & Kontrak:** Ketiga titik kerentanan pada `routes/auth_api.py` sudah ditutup: (1) `login()` mengunci `auth-login:{user_row['id']}` lalu membaca ulang `user_row` sebelum memeriksa/menginkremen `jumlah_gagal_login`; (2) `refresh_token()` mengunci `auth-session:{old_sid}` sebelum membaca sesi dan memvalidasi `WHERE session_id = ? AND revoked = 0` dengan `if c.rowcount != 1: raise HTTPException(401, ...)`; (3) `me()` tidak lagi membuka koneksi DB bersarang, melainkan mengeksekusi `UPDATE` dan `c.raw_conn().commit()` pada koneksi `c` yang sama.

---

#### 8. `T-39`
- **ID & Masalah Awal:** `T-39` — `routes/settings_api.py`: `GET /api/settings` mengembalikan seluruh baris konfigurasi sensitif (`permission_*`, `npwp`, pemetaan COA) kepada setiap user login biasa, dan `POST /api/settings/ui` tanpa `require_reserved_role()`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/settings_api.py:164-198](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L164-L198), [routes/settings_api.py:1213-1241](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L1213-L1241)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
_SENSITIVE_SETTINGS_KEYS = frozenset({"auth_secret"})
_PUBLIC_OPERATIONAL_SETTINGS_KEYS = frozenset({
    "company_name", "nama_usaha", "nama_brand", "company_logo", "inv_enabled",
    "status_pkp", "pkp_effective_date", "pkp_revoked_date",
    "company_ppn_tarif_bp", "ppn_tarif_bp", "status_pemotong_pph21",
    "ppn_rate", "tax_regime", "tax_tier", "entity_legal_type", "fiscal_year",
})


@router.get("/api/settings")
def get_settings(user: dict = Depends(get_current_user)):
    from core.permissions import is_reserved_role, get_effective_matrix

    with db() as c:
        all_rows = c.execute("SELECT key, value FROM settings").fetchall()
        is_privileged = is_reserved_role(user.get("role"))
        if not is_privileged:
            matrix = get_effective_matrix(c, user)
            is_privileged = (
                matrix == "*"
                or (isinstance(matrix, dict) and bool((matrix.get("settings") or {}).get("can_view")))
            )

        if is_privileged:
            return {
                r["key"]: r["value"]
                for r in all_rows
                if r["key"] not in _SENSITIVE_SETTINGS_KEYS
            }
        return {
            r["key"]: r["value"]
            for r in all_rows
            if r["key"] in _PUBLIC_OPERATIONAL_SETTINGS_KEYS
        }
```
- **Evaluasi Logika & Kontrak:** Key-scoping di `GET /api/settings` menyembunyikan `auth_secret` dari semua pemanggil, dan bagi user non-admin yang tidak memiliki `settings.can_view`, hanya mengembalikan 16 kunci operasional dasar di `_PUBLIC_OPERATIONAL_SETTINGS_KEYS` (menyembunyikan `permission_*`, `npwp`, dan seluruh pemetaan COA internal). `POST /api/settings/ui` (baris 1213) sudah diproteksi `dependencies=[Depends(require_reserved_role())]` dan mencatat `write_audit`.

---

#### 9. `S-37`
- **ID & Masalah Awal:** `S-37` — `payroll/routes/payroll_api_router.py` (`upload_foto` & penggantian foto KTP): hanya memeriksa ekstensi nama berkas tanpa magic-byte, menyimpan foto KTP ke `/uploads/` publik, dan tidak menghapus foto lama saat diganti.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [payroll/routes/payroll_api_router.py:396-404](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L396-L404), [payroll/routes/payroll_api_router.py:499-501,554-556,595-597](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L499-L597), [payroll/repositories/employee_repo.py:159-208,274-276](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/employee_repo.py#L274-L276), [payroll/repositories/worker_repo.py:184-212,274-276](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/worker_repo.py#L274-L276), [payroll/repositories/member_repo.py:44-45](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/member_repo.py#L44-L45)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/routes/payroll_api_router.py:396-404
@router.post("/upload-foto")
async def upload_foto(file: UploadFile = File(...)):
    content = await file.read()
    ext = validate_safe_image_upload(file.filename or "", content, max_bytes=5 * 1024 * 1024)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    fname = f"{uuid.uuid4()}.{ext}"
    with open(os.path.join(UPLOAD_DIR, fname), 'wb') as f:
        f.write(content)
    return {"filename": fname, "url": f"/uploads/{fname}"}

# payroll/repositories/employee_repo.py:274-276 (dan identik di worker_repo.py:274-276 & member_repo.py:44-45)
    @staticmethod
    def update_foto(c, kode, foto_path):
        c.execute("UPDATE employees SET foto_ktp=? WHERE kode=?", (foto_path, kode))
        return {"ok": True}
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `upload_foto` sudah memvalidasi magic-byte PNG/JPEG/WEBP melalui `validate_safe_image_upload`, dan akses `/uploads/{filename}` sudah wajib login (`K-12`).
  2. **CELAH YANG BELUM DIKERJAKAN (Orphan KTP File Leak):** Berbeda dengan `company_logo_api.py` yang memanggil `remove_upload_file_if_exists(UPLOAD_DIR, old_val)`, **tidak satu pun** jalur penggantian foto KTP di `EmployeeRepository.update` / `update_foto`, `WorkerRepository.update` / `update_foto`, maupun `MemberRepository.update_foto` memanggil `remove_upload_file_if_exists`! Berkas foto KTP lama di `UPLOAD_DIR` tetap menumpuk yatim di disk saat foto karyawan/tukang diganti. Selain itu, ketiga endpoint `PATCH /workers/{kode}/foto`, `PATCH /members/{id}/foto`, dan `PATCH /employees/{kode}/foto` tidak mencatat `write_audit`.

---

#### 10. `R-05`
- **ID & Masalah Awal:** `R-05` — `routes/company_logo_api.py`: file logo lama di `UPLOAD_DIR` tidak dihapus dari disk saat pengguna mengunggah logo baru atau menghapus logo.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/company_logo_api.py:45-73](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/company_logo_api.py#L45-L73), [routes/company_logo_api.py:89-116](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/company_logo_api.py#L89-L116), [core/utils/__init__.py:163-179](file:///c:/Users/athia/Documents/00CEPLOK%201/core/utils/__init__.py#L163-L179)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/company_logo_api.py:70-71 (upload_company_logo)
    if old_val and old_val != logo_url:
        remove_upload_file_if_exists(UPLOAD_DIR, old_val)

# routes/company_logo_api.py:114-115 (delete_company_logo)
    if old_val:
        remove_upload_file_if_exists(UPLOAD_DIR, old_val)
```
- **Evaluasi Logika & Kontrak:** Baik `upload_company_logo` maupun `delete_company_logo` membaca `old_val` sebelum transaksi, menyelesaikan commit DB + `write_audit`, lalu menghapus file lama di `UPLOAD_DIR` melalui `remove_upload_file_if_exists` yang memverifikasi `os.path.commonpath([real_dir, real_target]) == real_dir`.

---

#### 11. Konfirmasi `K-11` (`verify_license_time` di `main.py` — Keputusan Owner)
- **ID & Masalah Awal:** `K-11` — `main.py:87-102` (`verify_license_time`): time-bomb Juni 2027 dan clock-skew exit. Sesuai keputusan owner pada 2026-11-22 (`"K11 biarkan silent diam-diam"`), fungsi ini wajib dibiarkan silent tanpa perubahan.
- **Status:** `TERVERIFIKASI` *(Sesuai Keputusan Owner: Tetap Silent)*
- **Lokasi Fisik Aktual:** [main.py:86-102](file:///c:/Users/athia/Documents/00CEPLOK%201/main.py#L86-L102)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# ── 0.5 ANTI-TAMPER TIME BOMB (LICENSE CHECK) ──────────────────────────────────
def verify_license_time():
    now = datetime.datetime.now()
    if now.year < 2020:
        sys.exit(1)
    if now.year > 2027 or (now.year == 2027 and now.month > 6):
        sys.exit(1)
    try:
        if DB_PATH and os.path.exists(DB_PATH):
            db_mtime = os.path.getmtime(DB_PATH)
            current_timestamp = time.time()
            if db_mtime > current_timestamp + 86400:
                sys.exit(1)
    except Exception:
        pass

verify_license_time()
```
- **Evaluasi Logika & Kontrak:** Terkonfirmasi 100% tidak diubah dan tetap silent (`sys.exit(1)`) sesuai instruksi eksplisit owner.

---

### 2.3 WAVE 1C — INTEGRITAS FINANSIAL, CONCURRENCY LOCK, & ISOLASI MULTI-CABANG KRITIS

#### 1. `K-02`
- **ID & Masalah Awal:** `K-02` — `routes/saldo_awal_api.py`: jalur single-row `POST /api/saldo-awal` (`SaldoAwalBody`) melakukan `INSERT/UPSERT` satu akun tanpa validasi keseimbangan zero-sum (`SUM(debit) == SUM(kredit)`).
- **Status:** `TIDAK DITEMUKAN (KLAIM PALSU)`
- **Lokasi Fisik Aktual:** [routes/saldo_awal_api.py:102-154](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L102-L154)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.post("/api/saldo-awal/batch")
@router.post("/api/saldo-awal")
def post_saldo_awal(b: Union[SaldoAwalBatchBody, SaldoAwalBody], idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")):
    now = get_current_time_str()
    with db() as c:
        branch_id = get_current_branch_id(c)
        def _do_action():
            val_periode = _validate_periode_yyyy(b.periode)
            if _is_saldo_awal_locked(c, branch_id, val_periode):
                raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menambah atau mengubah data.")
            
            if isinstance(b, SaldoAwalBatchBody):
                check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
                total_dr = sum(abs(to_sen(item.debit)) for item in b.items)
                total_cr = sum(abs(to_sen(item.kredit)) for item in b.items)
                if total_dr != total_cr:
                    raise HTTPException(
                        400,
                        f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)})."
                    )
                for item in b.items:
                    assert_leaf_coa(c, item.coa_kode, 'COA Saldo Awal')
                    c.execute(
                        "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,updated_at,updated_by) "
                        "VALUES(?,?,?,?,?,?,'system') "
                        "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                        "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                        (branch_id, item.coa_kode, val_periode, abs(to_sen(item.debit)), abs(to_sen(item.kredit)), now)
                    )
                return {"ok": True, "count": len(b.items)}
            else:
                check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
                assert_leaf_coa(c, b.coa_kode, 'COA Saldo Awal')
                c.execute(
                    "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,updated_at,updated_by) "
                    "VALUES(?,?,?,?,?,?,'system') "
                    "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                    "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                    (branch_id, b.coa_kode, val_periode, abs(to_sen(b.debit)), abs(to_sen(b.kredit)), now)
                )
                return {"ok": True}
        return ensure_idempotency(c, idempotency_key, _do_action)
```
- **Evaluasi Logika & Kontrak:**
  1. **Klaim selesai pada `K-02` TIDAK TERBUKTI di kode produksi:** Cabang `else:` (`SaldoAwalBody`, baris 137–152) sama sekali belum diubah — masih melakukan `INSERT ... ON CONFLICT DO UPDATE` untuk 1 akun tanpa memeriksa apakah total `SUM(debit) == SUM(kredit)` tabel `saldo_awal` pada `(branch_id, val_periode)` tetap seimbang!
  2. Bahkan pada cabang `SaldoAwalBatchBody` (baris 120–136), kode hanya memeriksa `total_dr == total_cr` dari payload `b.items` yang dikirim, **bukan** total seluruh tabel `saldo_awal` setelah UPSERT (sehingga batch parsial yang menimpa 2 akun existing dengan saldo lama berbeda tetap merusak keseimbangan tabel `saldo_awal`).
  3. Endpoint ini juga belum memakai `c.lock_transaction_key`, belum menginjeksi `user: dict = Depends(get_current_user)` (masih hardcode `'system'`), dan belum memanggil `write_audit`.

---

#### 2. `K-03`
- **ID & Masalah Awal:** `K-03` — `DELETE /api/saldo-awal/{coa_kode}/{periode}` (`del_saldo_awal` di `routes/saldo_awal_api.py`): me-reset `debit=0, kredit=0` pada satu akun tanpa memverifikasi sisa akun di `saldo_awal` tetap seimbang (`SUM(debit) == SUM(kredit)`).
- **Status:** `TIDAK DITEMUKAN (KLAIM PALSU)`
- **Lokasi Fisik Aktual:** [routes/saldo_awal_api.py:156-171](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L156-L171)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.delete("/api/saldo-awal/{coa_kode}/{periode}")
def del_saldo_awal(coa_kode: str, periode: str):
    val_periode = _validate_periode_yyyy(periode)
    with db() as c:
        branch_id = get_current_branch_id(c)
        if _is_saldo_awal_locked(c, branch_id, val_periode):
            raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menghapus data.")
        check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
        now = get_current_time_str()
        c.execute("UPDATE saldo_awal SET debit=0, kredit=0, updated_at=?, updated_by='system' WHERE branch_id=? AND coa_kode=? AND periode=?", (now, branch_id, coa_kode, val_periode))
    return {"ok": True}
```
- **Evaluasi Logika & Kontrak:** Sama sekali belum diperbaiki. Menghapus/meng-nolkan 1 akun langsung di-commit tanpa memeriksa apakah `SUM(debit) == SUM(kredit)` pada `(branch_id, val_periode)` pasca-reset tetap seimbang, masih men-hardcode `updated_by='system'`, tanpa `lock_transaction_key`, dan tanpa `write_audit`.

---

#### 3. `K-04`
- **ID & Masalah Awal:** `K-04` — `routes/saldo_awal_api.py`: `_lock_key(branch_id)` tanpa `periode` mengunci seluruh tahun fiskal berikutnya (Multi-Year DoS).
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/saldo_awal_api.py:42-52](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L42-L52), [routes/saldo_awal_api.py:191-229](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L191-L229), [routes/admin_routes.py:1003-1007](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L1003-L1007)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def _lock_key(branch_id: int, periode: str = "") -> str:
    if periode:
        return f"saldo_awal_locked:{branch_id}:{periode}"
    return f"saldo_awal_locked:{branch_id}"


def _is_saldo_awal_locked(c, branch_id: int, periode: str) -> bool:
    return (
        get_setting(c, _lock_key(branch_id, periode)) == '1'
        or get_setting(c, _lock_key(branch_id)) == '1'
    )
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `lock_saldo_awal` (baris 226) sudah menyimpan kunci per periode `saldo_awal_locked:{branch_id}:{val_periode}`, sehingga pada database baru penguncian tahun 2025 tidak mengunci tahun 2026.
  2. **CELAH FALLBACK KEY LAMA (baris 51 & `admin_routes.py:1005`):** `_is_saldo_awal_locked` masih mengecek `or get_setting(c, _lock_key(branch_id)) == '1'`. Pada database produksi yang pernah mengunci saldo awal sebelum perbaikan ini (sehingga baris `saldo_awal_locked:{branch_id} = '1'` ada di `settings`), fallback tersebut **tetap memblokir seluruh tahun fiskal baru selamanya** karena tidak ada migrasi/penghapusan key lama saat `lock_saldo_awal` atau startup.

---

#### 4. `K-05`
- **ID & Masalah Awal:** `K-05` — `routes/customer_dp_api.py`: `PostCustomerDPBody` tidak memvalidasi `potongan_pph >= 0` sehingga input `potongan_pph` negatif menggelembungkan `net_bank_sen = nominal_total_sen - potongan_pph_sen` (inflasi kas fiktif).
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/customer_dp_api.py:135-150](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L135-L150), [routes/customer_dp_api.py:735-779](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L735-L779)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
class PostCustomerDPBody(BaseModel):
    ...
    potongan_pph: Optional[Decimal] = None
    ...
    @field_validator("potongan_pph", mode="after")
    @classmethod
    def validate_potongan_pph(cls, v: Optional[Decimal]):
        if v is not None and v < 0:
            raise ValueError("Potongan PPh tidak boleh negatif.")
        return v
...
    # Override jika ada di payload konfirmasi
    if b and b.potongan_pph is not None:
        potongan_pph_sen = to_sen(b.potongan_pph)
    ...
    net_bank_sen = nominal_total_sen - potongan_pph_sen
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Validator `validate_potongan_pph` pada `PostCustomerDPBody` (baris 145–150) sudah menolak `potongan_pph < 0` (HTTP 422), menutup celah inflasi kas via PPh negatif.
  2. **CELAH BATAS ATAS di `_post_dp_core` (baris 736–758):** Berbeda dengan `CustomerDPBody` (baris 116) yang memvalidasi `potongan_pph < nominal_total`, `_post_dp_core` **tidak memeriksa `if potongan_pph_sen >= nominal_total_sen:`** setelah override `b.potongan_pph`. Jika pengguna mengirim `potongan_pph > nominal_total` saat `/post`, `net_bank_sen` menjadi negatif dan meledak sebagai unhandled `ValueError` (**HTTP 500**) di `JournalLine.__post_init__` (atau menghasilkan baris debet bank Rp 0 jika `potongan_pph == nominal_total`).

---

#### 5. `K-06`
- **ID & Masalah Awal:** `K-06` — `routes/customer_dp_api.py` (`_apply_dp_core`): membaca sisa DP tanpa `c.lock_transaction_key` dan tanpa `ensure_idempotency` (double-spending saldo DP).
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/customer_dp_api.py:895-997](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L895-L997), [routes/customer_dp_api.py:1763-1783](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1763-L1783)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def _apply_dp_core(c, b: ApplyDPBody, actor: str) -> dict:
    """Fase 2: Alokasi DP ke invoice (DR Deposits / CR AR)."""
    c.lock_transaction_key(f"customer-dp:{b.dp_kode}")
    # ── Fetch & guard DP header ───────────────────────────────────────────────
    dp_hdr = row(c.execute(
        "SELECT * FROM payment_in_header WHERE kode=?", (b.dp_kode,)
    ).fetchone())
...
    if target_inv:
        inv = row(c.execute(
            "SELECT * FROM sales_invoices WHERE kode=? AND branch_id=?",
            (target_inv, current_branch),
        ).fetchone())
    else:
        alokasi_sen_chk = to_sen(b.nominal_alokasi)
        kwt = verify_kwitansi_outstanding(c, target_kwt, alokasi_sen_chk, current_branch)
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `c.lock_transaction_key(f"customer-dp:{b.dp_kode}")` dipanggil di baris 897 **sebelum** membaca `dp_hdr` dan `_get_dp_sisa`, serta endpoint `/apply` dibungkus `ensure_idempotency` (baris 1782). Double-spending dari DP yang sama sudah tertutup.
  2. **Celah Residual pada Target `sales_invoices`:** Saat dialokasikan ke `kwitansi`, `verify_kwitansi_outstanding` mengunci `kwt_lock_{kw_kode}` dan memvalidasi kecocokan customer. Namun saat dialokasikan ke `sales_invoices` (`target_inv`, baris 933–944), kode belum memanggil `c.lock_transaction_key` untuk kode faktur penjualan target dan belum memvalidasi `inv["customer_kode"] == dp_hdr["customer_kode"]`.

---

#### 6. `K-07`
- **ID & Masalah Awal:** `K-07` — `routes/petty_cash_api.py` (`refund_global` & operasi mutasi kas kecil): `refund_global` menguras saldo mengambang tanpa `lock_transaction_key`, dan lookup `bank_accounts` memakai `branch_id` cabang aktif alih-alih `head_branch_id`.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/petty_cash_api.py:1284-1285](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1284-L1285), [routes/petty_cash_api.py:1643-1649](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1643-L1649), [routes/petty_cash_api.py:1719](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1719), [routes/petty_cash_api.py:1742-1915](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1742-L1915)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/petty_cash_api.py:1284-1285 (pertanggungjawaban)
            holder_lock = pemegang_emp or pemegang_worker
            c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")

# routes/petty_cash_api.py:1643-1649 (refund_global)
            branch_id = get_current_branch_id(c)
            holder_lock = f"EMP:{b.pemegang_employee_kode}" if b.pemegang_employee_kode else f"WRK:{b.pemegang_worker_kode}"
            c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")
            # 1. Validasi Akun Bank/Kas Tujuan
            bank_acc = row(c.execute("SELECT id FROM bank_accounts WHERE coa_kode=? AND branch_id=?", (b.akun_tujuan_kode, get_head_branch_id(c))).fetchone())
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `refund_global` sudah memanggil `c.lock_transaction_key` sebelum membaca `open_docs`, dan query `bank_accounts` di baris 1647 sudah menggunakan `get_head_branch_id(c)`.
  2. **CELAH KRITIS 1 — Ketidakcocokan Format Lock Key (`pertanggungjawaban` vs `refund_global`):**
     - `pertanggungjawaban` (baris 1284–1285) menggunakan `holder_lock = pemegang_emp or pemegang_worker` → kunci `petty-cash-settlement:10001:EMP-001`.
     - `refund_global` (baris 1644–1645) menambahkan prefix `EMP:`/`WRK:` → kunci `petty-cash-settlement:10001:EMP:EMP-001`.
     - Karena kedua string kunci berbeda, `pertanggungjawaban` dan `refund_global` untuk pemegang yang sama **tidak saling mengunci** pada advisory lock!
  3. **CELAH 2:** `del_petty_cash` / `cascade_void_petty_cash` (baris 1742–1915) dan `disburse_petty_cash` (baris 1138–1233) masih belum memanggil `lock_transaction_key`, serta `UPDATE petty_cash SET status=? WHERE index_id=?` di `refund_global` (baris 1719) belum memeriksa `rowcount == 1`.

---

#### 7. `K-08`
- **ID & Masalah Awal:** `K-08` — `payroll/services/payroll_payment_service.py` (`void`): membaca `status == 'POSTED'` dan memanggil `void_journal` tanpa `lock_transaction_key` dan tanpa guard `rowcount == 1` (risiko jurnal reversal ganda).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/services/payroll_payment_service.py:639-669](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L639-L669)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    @staticmethod
    def void(c, kode, user_id=None):
        if not user_id or not str(user_id).strip():
            raise HTTPException(400, "Identitas operator (user_id) diperlukan untuk membatalkan (void) pembayaran payroll.")
        user_id = str(user_id).strip()
        c.lock_transaction_key(f"payroll-payment-hdr:{kode}")
        payment = Repo.get_payment(c, kode, get_current_branch_id(c))
        if not payment:
            raise HTTPException(404, "Dokumen pembayaran payroll tidak ditemukan.")
        if payment['status'] == 'VOID':
            raise HTTPException(409, "Dokumen sudah VOID.")
        ...
        if payment['status'] == 'POSTED':
            void_journal(c, payment['journal_kode'], 'Void pembayaran payroll', user_id)
        c.execute("UPDATE payment_out_header SET status='VOID' WHERE kode=? AND status=?", (kode, payment['status']))
        if c.rowcount != 1:
            raise HTTPException(409, "Status payment berubah secara konkuren.")
```
- **Evaluasi Logika & Kontrak:** `c.lock_transaction_key(f"payroll-payment-hdr:{kode}")` dipanggil sebelum `Repo.get_payment`, dan `UPDATE payment_out_header SET status='VOID' WHERE kode=? AND status=?` disertai pemeriksaan `if c.rowcount != 1: raise HTTPException(409, ...)`.

---

#### 8. `K-09`
- **ID & Masalah Awal:** `K-09` — `payroll/services/payroll_payment_service.py` (`create_draft`): membaca sisa hutang gaji/upang tanpa lock pada dokumen/baris target sehingga dua draft paralel dapat mengalokasikan >100% hutang.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [payroll/services/payroll_payment_service.py:510-526](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L510-L526)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        for line in body.lines:
            target_key, target_kode = _target(line)
            c.lock_transaction_key(f"payroll-doc:{target_kode}")
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{target_key}:{target_kode}:{line.line_id}")
            target = _line_nominal(c, target_key, target_kode, line.line_id)
            ...
            outstanding = target['nominal_hak'] - Repo.posted_allocation_sen(c, target_key, target_kode, line.line_id) - Repo.draft_allocation_sen(c, target_key, target_kode, line.line_id)
            if to_sen(line.nominal) > outstanding:
                raise HTTPException(409, f"Alokasi {target_kode} melebihi sisa hutang atau sudah masuk draft pembayaran lain.")
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Kunci `payroll-doc:{target_kode}` dan `payroll-payment:{branch_id}:{target_key}:{target_kode}:{line.line_id}` diakuisisi sebelum membaca `_line_nominal` dan `outstanding`, dan nama kuncinya selaras 100% dengan `post()` serta `gaji_service`/`upah_service`/`gaji_mingguan_service`.
  2. **Celah Urutan Lock (Deadlock AB-BA pada PostgreSQL):** Loop `for line in body.lines:` mengakuisisi kunci mengikuti urutan mentah payload klien tanpa mengurutkan (`sorted(...)`) terlebih dahulu. Jika Request 1 mengirim `[A, B]` dan Request 2 mengirim `[B, A]`, keduanya berisiko deadlock AB-BA pada advisory lock per-key.

---

#### 9. `K-14`
- **ID & Masalah Awal:** `K-14` — `routes/contractor_billing_api.py`: `post_retention_claim` tidak memvalidasi `nominal_retensi_sen <= retensi_potongan_sen`, dan `create`/`post`/`void`/`retention-claim` tidak menggunakan `lock_transaction_key` & guard `rowcount == 1`.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/contractor_billing_api.py:1067,1156-1171](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1067), [routes/contractor_billing_api.py:1539,1726-1730](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1539), [routes/contractor_billing_api.py:1823,1992-1996,2271-2275](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1823), [routes/contractor_billing_api.py:2702,2728-2734,2892-2898](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2702)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# create_contractor_billing (1067 & 1156-1171)
        c.lock_transaction_key(f"kwt_create_{body.project_kode}")
...
        yymm = datetime.strptime(body.tanggal, '%Y-%m-%d').strftime('%y%m')
        prefix_draft = f"DFT-KWT-{yymm}-"
        max_draft_row = c.execute(
            "SELECT kode FROM kwitansi WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
            (f"{prefix_draft}%",)
        ).fetchone()

# post_retention_claim (2702, 2728-2734, 2892-2898)
        c.lock_transaction_key(f"kwt_lock_{kode}")
...
        if body.nominal_retensi_sen <= 0:
            raise HTTPException(400, "Nominal retensi harus lebih besar dari nol.")
        if int(inv.get("retensi_enabled") or 0) != 1 or int(inv.get("retensi_potongan_sen") or 0) <= 0:
            raise HTTPException(400, "Termin sumber tidak memiliki potongan retensi yang dapat diklaim.")
        if int(body.nominal_retensi_sen) > int(inv["retensi_potongan_sen"]):
            raise HTTPException(400, "Nominal klaim retensi melebihi potongan retensi pada termin sumber.")
...
        c.execute(
            "UPDATE kwitansi SET is_retensi_claimed = 1, updated_at = CURRENT_TIMESTAMP, updated_by = ? "
            "WHERE kode = ? AND is_retensi_claimed = 0",
            (actor, kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Retensi kwitansi '{kode}' sudah pernah dicairkan.")
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Validasi batas retensi (`retensi_enabled == 1`, `retensi_potongan_sen > 0`, `nominal_retensi_sen <= retensi_potongan_sen`), akuisisi `c.lock_transaction_key(f"kwt_lock_{kode}")` di awal `post_contractor_billing`, `void_contractor_billing`, dan `post_retention_claim` sebelum baca status, serta guard `WHERE ... AND status='DRAFT'/'POSTED'/'AND is_retensi_claimed = 0'` + `if c.rowcount != 1: raise HTTPException(409, ...)` semuanya terverifikasi aktif.
  2. **Celah Scope Lock Draft Numbering (`create_contractor_billing` baris 1067 vs 1157–1171):** Kunci yang diambil adalah per-proyek (`kwt_create_{body.project_kode}`), sedangkan nomor draft `DFT-KWT-{yymm}-{next_seq:03d}` bersifat **global lintas seluruh proyek pada bulan `yymm` yang sama**. Pembuatan draft paralel pada dua proyek berbeda tidak saling mengunci query `SELECT kode FROM kwitansi WHERE kode LIKE 'DFT-KWT-YYMM-%' ORDER BY kode DESC LIMIT 1`.

---

#### 10. `K-18`
- **ID & Masalah Awal:** `K-18` — `routes/admin_routes.py` (`import_saldo_awal`): query `period_lock` mati karena mencocokkan `'YYYY'` terhadap `'YYYY-MM'` tanpa `branch_id`, tidak ada validasi zero-sum `SUM(debit) == SUM(kredit)`, hardcode `"admin-import"`, dan tanpa `write_audit`.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/admin_routes.py:63-68](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L63-L68), [routes/admin_routes.py:962-1048](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L962-L1048)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def fv(v, default=0):
    try:
        import decimal
        return int(decimal.Decimal(str(v or 0)))
    except:
        return default
...
            debit   = to_sen(fv(r[3] if len(r) > 3 else 0))
            kredit  = to_sen(fv(r[4] if len(r) > 4 else 0))
...
            check_annual_period_lock(c, periode, branch_id, must_all_locked=False)
            if (
                get_setting(c, f"saldo_awal_locked:{branch_id}:{periode}") == "1"
                or get_setting(c, f"saldo_awal_locked:{branch_id}") == "1"
            ):
                raise HTTPException(400, f"Saldo Awal periode {periode} sudah dikunci.")
...
        for per in sorted(affected_periodes):
            tot_row = c.execute(
                "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
                "FROM saldo_awal WHERE branch_id=? AND periode=?",
                (branch_id, per),
            ).fetchone()
            total_dr = int(tot_row["dr"] or 0)
            total_cr = int(tot_row["cr"] or 0)
            if total_dr != total_cr:
                raise HTTPException(
                    400,
                    f"Saldo Awal periode {per} tidak seimbang: Total Debit ({from_sen(total_dr)}) != Total Kredit ({from_sen(total_cr)}).",
                )
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Query `period_lock` mati telah diganti `check_annual_period_lock(c, periode, branch_id, must_all_locked=False)`, keseimbangan `SUM(debit) == SUM(kredit)` divalidasi pada **seluruh tabel `saldo_awal`** untuk `(branch_id, per)` sebelum commit, kunci `saldo_awal_locked:{branch_id}:{periode}` diperiksa, `"admin-import"` diganti `actor = user.get("username", "system")`, dan `write_audit` dipanggil.
  2. **Celah Validasi Negatif & Desimal (`baris 63-68, 986-987`):** `import_saldo_awal` tidak menolak `debit < 0` atau `kredit < 0` (sehingga pasangan baris `-100.000` debet dan `-100.000` kredit tetap lolos zero-sum check dan masuk ke DB karena DDL `saldo_awal` tidak memiliki `CHECK (debit >= 0 AND kredit >= 0)`), serta helper `fv()` mengonversi ke `int(...)` sebelum `to_sen(...)` sehingga nilai sen desimal di Excel terpotong.

---

#### 11. `K-20`
- **ID & Masalah Awal:** `K-20` — `gaji_service.py`, `upah_service.py`, `gaji_mingguan_service.py`: `put_*` dan `del_*` tidak memiliki `lock_transaction_key` & guard `AND status='Draft'` + `rowcount == 1`, serta `_generate_draft_gaji_mingguan_kode` membaca `MAX LIKE` tanpa lock.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [payroll/services/gaji_service.py:1091-1119,1181-1182](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L1091-L1119), [payroll/services/upah_service.py:945-991,1043-1044](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py#L945-L991), [payroll/services/gaji_mingguan_service.py:33-50,166-178,229-279,326-327](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py#L33-L50)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/services/gaji_service.py:1091 & 1109-1119 (identik pada upah_service & gaji_mingguan_service)
        c.lock_transaction_key(f"payroll-doc:{header_kode}")
        existing = GajiRepository.get_header_by_kode(c, header_kode)
...
        c.execute(
            """
            UPDATE gaji_header
            SET tanggal=?, periode=?, keterangan=?, status=?, updated_at=CURRENT_TIMESTAMP
            WHERE kode=? AND status='Draft'
            """,
            (body.tanggal, body.periode, body.keterangan, body.status, header_kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Dokumen gaji sudah berubah status secara konkuren.")

# payroll/services/gaji_mingguan_service.py:33-50 (MASIH TANPA LOCK)
def _generate_draft_gaji_mingguan_kode(c, transaction_date: str = None) -> str:
    date_clean = (transaction_date or get_current_date_str()).replace("-", "")
    yymm = date_clean[2:6]
    prefix_draft = f"DFT-GJM-{yymm}-"
    max_row = c.execute(
        "SELECT kode FROM gaji_mingguan_header WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
        (f"{prefix_draft}%",)
    ).fetchone()
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Seluruh 6 fungsi `put_gaji`, `del_gaji`, `put_upah`, `del_upah`, `put_gaji_mingguan`, dan `del_gaji_mingguan` sudah mengakuisisi `c.lock_transaction_key(f"payroll-doc:{kode}")` sebelum membaca status, selaras dengan kunci `payroll_payment_service`, dan memiliki guard `WHERE kode=? AND status='Draft'` + `if c.rowcount != 1: raise HTTPException(409, ...)`.
  2. **Celah Tersisa:** `_generate_draft_gaji_mingguan_kode` (baris 33–50) dan pemanggilnya `post_gaji_mingguan` (baris 166–178) belum mengakuisisi `lock_transaction_key` sebelum menjalankan `SELECT kode FROM gaji_mingguan_header WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1`.

---

#### 12. `K-21`
- **ID & Masalah Awal:** `K-21` — `routes/direct_sales_api.py`: `void_direct_cash_sale` dan `create_direct_cash_sale` tidak memiliki `lock_transaction_key` / `AND status != 'VOID'` + `rowcount == 1`.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/direct_sales_api.py:240-264,665](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L240-L264), [routes/direct_sales_api.py:908-916,1001-1006](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L908-L916)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# void_direct_cash_sale (baris 909-915 & 1001-1006)
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"direct-sale:{kode}")
        actor = user.get("username", "system") if isinstance(user, dict) else "system"

        inv = row(c.execute(
            "SELECT * FROM sales_invoices WHERE kode = ? AND anchor_1 = 'DIRECT_CASH'",
            (kode,)
        ).fetchone())
...
        c.execute(
            "UPDATE sales_invoices SET status = 'VOID', updated_at = ?, updated_by = ? WHERE kode = ? AND status != 'VOID'",
            (now_str, actor, kode)
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Penjualan langsung '{kode}' sudah dibatalkan secara konkuren.")
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `void_direct_cash_sale` sudah mengunci `c.lock_transaction_key(f"direct-sale:{kode}")` sebelum membaca `sales_invoices` dan menegakkan `WHERE kode = ? AND status != 'VOID'` + `if c.rowcount != 1: raise HTTPException(409, ...)`.
  2. **Celah Residual:** `create_direct_cash_sale` hanya memakai `ensure_idempotency` (yang membutuhkan header `Idempotency-Key`) tanpa `c.begin_write()` / `c.lock_transaction_key` di awal sebelum pengecekan duplikat `b.no_invoice` manual dan pembacaan stok awal.

---

#### 13. `K-22`
- **ID & Masalah Awal:** `K-22` — `routes/fixed_asset_api.py` (`post_depreciation`, `del_fixed_asset`, `generate_schedule`): tidak menggunakan `lock_transaction_key(f"fixed-asset:{aid}")`, tidak memblokir aset `DISPOSED`, dan tanpa guard `WHERE id=? AND status='PENDING'` + `rowcount == 1`.
- **Status:** `PARSIAL / MASIH ADA CELAH` *(Concurrency lock & guard `rowcount` terpasang, namun ditemukan bug `NameError` pada `del_fixed_asset` baris 313)*
- **Lokasi Fisik Aktual:** [routes/fixed_asset_api.py:265-328](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L265-L328), [routes/fixed_asset_api.py:367-382](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L367-L382), [routes/fixed_asset_api.py:464-531](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L464-L531)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# del_fixed_asset (268-278 & 312-315)
        aid = _resolve_asset_id(c, asset_id)
        c.lock_transaction_key(f"fixed-asset:{aid}")
        fa = row(c.execute("SELECT * FROM fixed_assets WHERE id=?", (aid,)).fetchone())
        if not fa:
            raise HTTPException(404, "Aset tidak ditemukan.")
        if (fa["status"] or "").upper() == "DISPOSED":
            raise HTTPException(400, "Aset sudah berstatus Disposed.")
        c.execute("UPDATE depreciation_schedule SET status='VOID', updated_by=? WHERE asset_id=? AND status='PENDING'", (user["username"], aid,))
        c.execute("UPDATE fixed_assets SET status='DISPOSED', updated_by=? WHERE id=? AND status != 'DISPOSED'", (user["username"], aid,))
        if c.rowcount != 1:
            raise HTTPException(409, "Aset sudah di-dispose secara konkuren.")
...
        if lines:
            tanggal_skrg = get_current_date_str()
            check_period_lock(c, tanggal_skrg)

# post_depreciation (468-478 & 525-528)
            aid = _resolve_asset_id(c, asset_id)
            c.lock_transaction_key(f"fixed-asset:{aid}")
            fa = row(c.execute(...).fetchone())
            if (fa.get("status") or "").upper() == "DISPOSED":
                raise HTTPException(400, "Aset sudah berstatus DISPOSED.")
            ...
            c.execute("UPDATE depreciation_schedule SET status='POSTED',journal_kode=?,updated_by=? WHERE id=? AND status='PENDING'",
                      (jh_kode, user["username"], sched['id']))
            if c.rowcount != 1:
                raise HTTPException(409, f"Jadwal penyusutan periode {periode} sudah diposting.")
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `del_fixed_asset`, `generate_schedule`, dan `post_depreciation` ketiganya memanggil `c.lock_transaction_key(f"fixed-asset:{aid}")` sebelum membaca status aset/jadwal, menolak aset berstatus `DISPOSED`, serta memeriksa `WHERE ... AND status != 'DISPOSED'` / `AND status='PENDING'` dengan `if c.rowcount != 1: raise HTTPException(409, ...)`.
  2. **REGRESI TERKAIT (`S-39` di baris 313):** Pada `del_fixed_asset` baris 313, kode memanggil `get_current_date_str()` yang **tidak pernah diimpor** di [routes/fixed_asset_api.py:1-18](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L1-L18), menyebabkan `NameError` (HTTP 500) saat disposal aset menghasilkan baris jurnal (`if lines:`). Selain itu, `put_fixed_asset` (baris 231) belum mengunci `fixed-asset:{aid}`.

---

#### 14. `K-23`
- **ID & Masalah Awal:** `K-23` — `routes/inventory_api.py` (`_void_movement_core`, `void_stocktake`) dan `routes/inventory_return_api.py` (`void_project_material_return`): prosedur void tidak mengunci `lock_transaction_key` sebelum memeriksa status dan membalik stok/valuasi.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/inventory_api.py:1365-1369,1512-1517](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1365-L1369) (`_void_movement_core`), [routes/inventory_api.py:1961-2054](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1961-L2054) (`void_stocktake`), [routes/inventory_return_api.py:331-410](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_return_api.py#L331-L410) (`void_project_material_return`)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# 1. routes/inventory_api.py:1366 & 1512-1517 (_void_movement_core — SUDAH DIPERBAIKI)
    c.lock_transaction_key(f"inv-movement:{movement_kode}")
    c.execute("SELECT * FROM inv_movements WHERE kode = ? AND branch_id = ?", (movement_kode, branch_id))
...
    c.execute(
        "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=? WHERE kode=? AND branch_id=? AND status='POSTED'",
        (TransactionStatus.VOID.value, void_reason, now, void_by, movement_kode, branch_id),
    )
    if c.rowcount != 1:
        raise HTTPException(status_code=409, detail="Movement sudah di-void atau berubah status secara konkuren.")

# 2. routes/inventory_return_api.py:331-351 & 406-410 (void_project_material_return — BELUM DISENTUH!)
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)

        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode=?", (mv_kode,)
        ).fetchone())
        ...
        now = get_current_time_str()
        c.execute(
            "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=? WHERE kode=?",
            (TransactionStatus.VOID.value, void_reason, now, actor, mv_kode),
        )
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `_void_movement_core` di `routes/inventory_api.py` sudah mengunci `c.lock_transaction_key(f"inv-movement:{movement_kode}")` sebelum `SELECT` dan memeriksa `WHERE kode=? AND branch_id=? AND status='POSTED'` + `if c.rowcount != 1: raise HTTPException(409, ...)` (termasuk menutup edge-case `TRANSFER` same-CC). Sub-klaim `line_loc` stocktake juga terverifikasi aman (lihat Bagian 3.1 #6).
  2. **CELAH KRITIS YANG BELUM DISENTUH:**
     - `void_project_material_return` di `routes/inventory_return_api.py:331-410` (yang eksplisit disebut di `AUDIT_PRODUCTION_READINESS_2026-11-21.md` pada `K-23` baris 556 & 562) **sama sekali tidak disentuh**: tidak ada `c.lock_transaction_key(f"inv-movement:{mv_kode}")`, serta `UPDATE inv_movements` di baris 407 hanya `WHERE kode=?` tanpa `AND branch_id=? AND status='POSTED'` dan tanpa cek `c.rowcount != 1`!
     - `void_stocktake` di `routes/inventory_api.py:1961-2054` sudah memiliki `WHERE kode=? AND branch_id=? AND status='POSTED'` + `if c.rowcount == 0: raise 409` di akhir, namun belum memanggil `c.lock_transaction_key(f"inv-stocktake:{kode}")` di awal sebelum membalik valuasi dan stok.

---

#### 15. `K-28`
- **ID & Masalah Awal:** `K-28` — `rab/routes.py`, `rab/services.py`, `rab/repositories.py`: seluruh endpoint baca/tulis/hapus RAB tidak memfilter `branch_id` (Cross-Branch IDOR), serta `approve_version` dan `create_version` tidak menggunakan `lock_transaction_key` (risiko 2 versi RAB `APPROVED` sekaligus).
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [rab/repositories.py:7-10,117,208-215](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py#L7-L10), [rab/services.py:111-136](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py#L111-L136), [rab/routes.py:101-511](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py#L101-L511)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# rab/repositories.py:7-10
def assert_rab_branch(entity_branch_id: int, current_branch_id: int) -> None:
    if int(entity_branch_id) != int(current_branch_id):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Akses ditolak: data RAB milik cabang lain.")

# rab/services.py:111-136
def create_version(conn, project_kode: str, data: dict, created_by: int, branch_id: int) -> dict:
    """Buat versi baru (nomor_versi auto increment)."""
    conn.lock_transaction_key(f"rab-project:{project_kode}")
    nomor_terakhir = repo.get_latest_nomor_versi(conn, project_kode)
    ...

def approve_version(conn, version_kode: str, approved_by: int, catatan: str, branch_id: int) -> dict:
    """Approve versi — cek tidak ada versi lain yang sudah APPROVED."""
    version = repo.get_version_by_kode(conn, version_kode)
    if not version:
        raise ValueError("Version tidak ditemukan")
    conn.lock_transaction_key(f"rab-project:{version['project_kode']}")
    version = repo.get_version_by_kode(conn, version_kode)
    if not version:
        raise ValueError("Version tidak ditemukan")
    if version['status'] == 'APPROVED':
        raise ValueError("Version sudah APPROVED")
    existing_approved = repo.get_approved_version(conn, version['project_kode'])
    if existing_approved:
        raise ValueError(f"Sudah ada versi {existing_approved['nomor_versi']} yang APPROVED. Tidak bisa approve lebih dari satu versi.")
    repo.approve_version(conn, version_kode, approved_by, catatan)
    return repo.get_version_by_kode(conn, version_kode)
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Seluruh 23 endpoint transaksional (`project`, `version`, `fase`, `kelompok`, `item`, `komponen`, `full`, `rekap`) di `rab/routes.py` sudah menerapkan `assert_rab_branch` / filter `branch_id`; `create_version` dan `approve_version` keduanya mengakuisisi `conn.lock_transaction_key(f"rab-project:{project_kode}")` sebelum membaca `get_latest_nomor_versi` dan `get_approved_version`; serta join ke `cost_centers` tidak memfilter `cc.branch_id` (patuh HQ master).
  2. **Celah Residual:** (a) `rab/routes.py` membandingkan `entity['branch_id']` terhadap `user['branch_id']` (kolom tabel `users`, yang pada akun superadmin bawaan bisa bernilai `0` berbeda dari `get_current_branch_id(conn)`); (b) `repo.approve_version` (`rab/repositories.py:212`) hanya `WHERE kode=?` tanpa `AND status='DRAFT'` + `rowcount == 1`; (c) `delete_project` (`rab/routes.py:140-152`) belum mengakuisisi `lock_transaction_key(f"rab-project:{project_kode}")` sebelum memeriksa keberadaan versi `APPROVED`.

---

#### 16. `T-03`
- **ID & Masalah Awal:** `T-03` — `routes/customer_dp_api.py` (`_post_dp_core`, `_void_dp_core`, `_resolve_dp_core`, `void_down_payment`): tidak menggunakan `lock_transaction_key` dan guard `WHERE ... AND status=...` + `rowcount == 1`.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/customer_dp_api.py:659,831-838](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L659), [routes/customer_dp_api.py:1254,1346-1349](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1254), [routes/customer_dp_api.py:1365,1459,1507,1592](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1365), [routes/customer_dp_api.py:1785-1818](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1785-L1818)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# _post_dp_core (659 & 831-838)
    c.lock_transaction_key(f"customer-dp:{dp_kode}")
...
    c.execute(
        """UPDATE payment_in_header
           SET status = 'POSTED', anchor_2 = 'OPEN', journal_kode = ?,
               tanggal = ?, payment_method_kode = ?, bank_account_kode = ?,
               no_ref_eksternal = ?, link_02 = ?
           WHERE kode = ?""",
        (jnl_kode, tanggal_bayar, payment_method, bank_account, ref_eksternal, updated_link_02, dp_kode),
    )

# void_down_payment (1791 & 1800-1807)
        c.lock_transaction_key(f"customer-dp:{dp_kode}")
        ...
        if dp_hdr["status"] == "DRAFT" and not dp_hdr.get("journal_kode"):
            c.execute("DELETE FROM payment_in_lines WHERE header_kode=?", (dp_kode,))
            c.execute(
                "DELETE FROM payment_in_header WHERE kode=? AND status='DRAFT' AND COALESCE(journal_kode, '') = ''",
                (dp_kode,),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"DP '{dp_kode}' berubah status secara konkuren.")
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Keempat fungsi (`_post_dp_core:659`, `_void_dp_core:1254`, `_resolve_dp_core:1365`, `void_down_payment:1791`) sudah memanggil `c.lock_transaction_key(f"customer-dp:{dp_kode}")` sebelum membaca `dp_hdr`. Penghapusan DRAFT di `void_down_payment` (baris 1802–1807) juga sudah memakai `WHERE kode=? AND status='DRAFT' AND COALESCE(journal_kode, '') = ''` + `if c.rowcount != 1: raise HTTPException(409, ...)`.
  2. **Celah Guard `UPDATE` & Scope `anchor_1`:** Statements `UPDATE payment_in_header` di `_post_dp_core` (baris 836), `_void_dp_core` (baris 1347), dan `_resolve_dp_core` (baris 1460, 1508, 1593) masih menggunakan `WHERE kode = ?` tanpa `AND status = 'DRAFT'` / `AND status != 'VOID'` / `AND anchor_2 = 'NEEDS_RESOLUTION'` dan tanpa cek `c.rowcount != 1`. Selain itu, jalur DRAFT delete di `void_down_payment` (baris 1792–1807) belum memeriksa `dp_hdr.get("anchor_1") == "DP"` sebelum menghapus baris `payment_in_header`.

---

#### 17. `T-10`
- **ID & Masalah Awal:** `T-10` — `payroll/services/payroll_payment_service.py` (`post`): tidak mengunci header payment sebelum baca status, dan penguncian per-baris di dalam loop berisiko deadlock pada multi-line.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [payroll/services/payroll_payment_service.py:567-622](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L567-L622)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        c.lock_transaction_key(f"payroll-payment-hdr:{kode}")
        payment = Repo.get_payment(c, kode, branch_id)
        if not payment:
            raise HTTPException(404, "Dokumen pembayaran payroll tidak ditemukan.")
        if payment['status'] != 'DRAFT':
            raise HTTPException(409, "Hanya Payment Draft yang dapat diposting.")
        ...
        for allocation in lines:
            target_key = next(key for key in _TARGETS if allocation.get(key))
            source_kode = allocation[target_key]
            c.lock_transaction_key(f"payroll-doc:{source_kode}")
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{target_key}:{source_kode}:{allocation['line_id']}")
        ...
        c.execute(
            "UPDATE payment_out_header SET status='POSTED', journal_kode=?, status_pencairan=? WHERE kode=? AND status='DRAFT'",
            (journal_kode, clearing, kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Payment Draft sudah diposting atau dibatalkan secara konkuren.")
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `c.lock_transaction_key(f"payroll-payment-hdr:{kode}")` sudah dipanggil di baris 567 sebelum membaca status header, dan `UPDATE payment_out_header ... WHERE kode=? AND status='DRAFT'` + `if c.rowcount != 1: raise HTTPException(409, ...)` sudah terpasang di baris 617–622 (mencegah double-post).
  2. **Celah Urutan Lock Multi-Line:** Sama seperti `K-09`, iterasi `for allocation in lines:` mengikuti urutan `ORDER BY id` dari `Repo.get_lines` (urutan input klien), belum diurutkan secara kanonik (`sorted(...)` berdasarkan `(target_key, source_kode, line_id)`) sebelum mengambil advisory lock.

---

#### 18. `S-28`
- **ID & Masalah Awal:** `S-28` — `routes/contractor_billing_api.py`: input negatif pada `dp_deduction_sen` dan `retention_sen` diam-diam dijepit via `max(0, ...)` bukannya ditolak HTTP 400/422, serta verifikasi bahwa `cost_centers` tidak difilter `branch_id` (master HQ).
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/contractor_billing_api.py:63-80](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L63-L80), [routes/contractor_billing_api.py:797-802,1070-1073,1121,1131,1380,1390,2669-2682](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L797-L802)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
class ContractorBillingCreate(BaseModel):
    ...
    progres_persen: float = Field(..., ge=0.0, le=100.0)
    dp_deduction_mode: Optional[str] = "PRO_RATA"  # PRO_RATA, CUSTOM_PERCENT, FIXED_AMOUNT, NONE
    dp_custom_percent: Optional[float] = 0.0
    dp_reference_kode: Optional[str] = None
    dp_deduction_sen: Optional[int] = Field(0, ge=0)
    retention_enabled: Optional[bool] = True
    retention_persen: Optional[float] = 5.0
    retention_sen: Optional[int] = Field(0, ge=0)
    ppn_enabled: Optional[bool] = False
    ppn_tarif_bp: Optional[int] = None
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `progres_persen`, `dp_deduction_sen`, dan `retention_sen` sudah menggunakan `Field(..., ge=0)` dan silent clamping `max(0, ...)` di create/update telah dihapus. Seluruh 9 query `cost_centers` di `contractor_billing_api.py` bersih dari filter `branch_id` (patuh kontrak Master Data HQ §4.A).
  2. **Celah Field Numerik Lain di Model yang Sama:** Field `dp_custom_percent` (baris 72), `retention_persen` (baris 76), dan `ppn_tarif_bp` (baris 79 & `RetentionClaimBody` baris 2679) belum diberi `ge=0` / batas atas `le=100` (`le=10000` untuk `ppn_tarif_bp`), sehingga nilai negatif pada field tersebut lolos Pydantic dan memicu `IntegrityError` pada constraint `CHECK` DDL `kwitansi` (`migrations/runner.py:2736,2739,2744`).

---

### 2.4 WAVE 2 — AKURASI AKUNTANSI, PSAK, PAJAK, MULTI-CABANG & DOKUMEN CETAK (TINGGI)

#### 1. `K-10`
- **ID & Masalah Awal:** `K-10` — `core/inventory_valuation.py`: membaca `wa_lama = item["harga_beli_wa"]` dari tabel master global `inv_items` terlebih dahulu sebelum `get_valuation_unit_cost_sen(c, item["kode"], branch_id)`, sehingga cabang yang belum punya valuasi lokal lolos validasi dengan HPP = Rp 0.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/inventory_valuation.py:1226-1241](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L1226-L1241)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
            stok_lama_dec = _quantize_qty(stock_bal["stok_qty"] if stock_bal else 0)
            qty_out_dec = _to_decimal_qty(qty_out)
            wa_lama = get_valuation_unit_cost_sen(c, item["kode"], branch_id)

            if stok_lama_dec < qty_out_dec:
                raise HTTPException(
                    400,
                    f"Stok tidak cukup untuk {item_kode} di lokasi {location_kode}. Tersedia: {stok_lama_dec}, Dibutuhkan: {qty_out_dec}"
                )

            if wa_lama <= 0 and item.get("jenis") == 'FISIK':
                raise HTTPException(
                    400,
                    f"Item '{item['kode']}' memiliki Nilai Perolehan Rata-Rata (WA) Rp 0 pada cabang aktif. Tidak dapat membukukan HPP Persediaan fisik tanpa valuasi."
                )
```
- **Evaluasi Logika & Kontrak:** `wa_lama` kini diambil langsung dari `get_valuation_unit_cost_sen(c, item["kode"], branch_id)` (tabel `inv_valuation_balances` per cabang) tanpa fallback ke `inv_items.harga_beli_wa` global, dan menolak HTTP 400 bila `wa_lama <= 0` untuk item `'FISIK'`. Sesuai PSAK 14.

---

#### 2. `T-05`
- **ID & Masalah Awal:** `T-05` — `routes/petty_cash_api.py`: penggunaan `OR LOWER(pcl_sub.keterangan) LIKE '%refund%'` menyebabkan pengeluaran dengan kata `"non-refundable"` salah diklasifikasikan sebagai pengembalian kas kecil.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/petty_cash_api.py:167,486,538,548,645,653,659](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L486)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/petty_cash_api.py:485-487
            WHERE pcl_sub.petty_cash_index_id = pc.index_id
              AND COALESCE(pcl_sub.link_02, '') = 'REFUND'
              AND bs_sub.index_id IS NULL
# routes/petty_cash_api.py:645 & 653
                    WHEN COALESCE(pl.link_02, '') = 'REFUND' THEN
```
- **Evaluasi Logika & Kontrak:** Seluruh klausa `LOWER(keterangan) LIKE '%refund%'` di `routes/petty_cash_api.py` sudah dihapus dan diganti dengan marker struktural `COALESCE(link_02, '') = 'REFUND'`.

---

#### 3. `T-16`
- **ID & Masalah Awal:** `T-16` — `routes/project_cash_absorption_api.py`: kode akun COA 7-digit di-hardcode (`"5500011"`, `"5500012"`, `"5500010"`, dll.), melanggar `ERP_DOMAIN_CONTRACTS §2.5`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/project_cash_absorption_api.py:953-960,1035-1057](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L1035-L1057)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
                # Resolusi 100% Berbasis Taksonomi anchor_2, settings dinamis, & anchor_1 (Tanpa hardcode kode COA)
                if a2 in ("PILAR_UPAH", "UPAH"):
                    upah_sen += net_debit
                elif a2 in ("PILAR_SUBKON", "SUBKON"):
                    subkon_sen += net_debit
                elif a2 in ("PILAR_BAHAN", "BAHAN"):
                    bahan_sen += net_debit
                elif a2 in ("PILAR_OPS", "OPS"):
                    ops_sen += net_debit
                elif coa_k in upah_accounts or cat_k in ("HPP.T", "UPAH", "LABOR", "WAGE"):
                    upah_sen += net_debit
                elif a1.startswith("ROLE_EXPENSE"):
                    ops_sen += net_debit
                elif a1 == "ROLE_COGS" or cat_k in ("5", "HPP", "HPP.O"):
                    bahan_sen += net_debit
                else:
                    ops_sen += net_debit
```
- **Evaluasi Logika & Kontrak:** Seluruh hardcode kode COA 7-digit telah dihapus dan digantikan oleh resolusi berbasis taksonomi `anchor_2`, pengaturan dinamis `settings` (`akun_tk_langsung`, `akun_tk_borongan`), dan `anchor_1`.

---

#### 4. `T-17`
- **ID & Masalah Awal:** `T-17` — `routes/executive_project_cash_api.py`: kode akun COA 7-digit di-hardcode pada klasifikasi 4 pilar biaya langsung proyek.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/executive_project_cash_api.py:30-65,315-322](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/executive_project_cash_api.py#L30-L65)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        if a2 in ("PILAR_UPAH", "UPAH"):
            upah_sen += net_d
        elif a2 in ("PILAR_SUBKON", "SUBKON"):
            subkon_sen += net_d
        elif a2 in ("PILAR_BAHAN", "BAHAN"):
            bahan_sen += net_d
        elif a2 in ("PILAR_OPS", "OPS"):
            ops_sen += net_d
        elif coa_k in upah_set or cat_k in ("HPP.T", "UPAH", "LABOR", "WAGE"):
            upah_sen += net_d
        elif a1.startswith("ROLE_EXPENSE"):
            ops_sen += net_d
        elif a1 == "ROLE_COGS" or cat_k in ("5", "HPP", "HPP.O"):
            bahan_sen += net_d
        else:
            ops_sen += net_d
```
- **Evaluasi Logika & Kontrak:** Seluruh hardcode COA 7-digit telah dihapus dan diselaraskan 100% dengan `T-16`.

---

#### 5. `T-18`
- **ID & Masalah Awal:** `T-18` — `routes/project_profitability_api.py`: klasifikasi Pendapatan, HPP, dan Beban Operasional mengandalkan tebakan digit awal `coa_k.startswith("4"/"5"/"6")`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/project_profitability_api.py:97-145](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L97-L145)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        if (
            a1 in ("ROLE_REVENUE", "ROLE_REVENUE_MAIN", "ROLE_REVENUE_OTHER")
            or cat_code in ("4", "7", "REV.O", "REV.N")
            or (report_type == "PL" and normal_balance == "K")
        ):
            saldo = k - d
            total_pendapatan_sen += saldo
        elif coa_k in upah_accounts or a2 in ("PILAR_UPAH", "UPAH") or cat_code in ("HPP.T", "UPAH", "LABOR", "WAGE"):
            saldo = d - k
            total_upah_sen += saldo
        elif a1 == "ROLE_COGS" or a2 in ("PILAR_BAHAN", "BAHAN", "PILAR_SUBKON", "SUBKON") or cat_code in ("5", "HPP", "HPP.O"):
            saldo = d - k
            total_hpp_sen += saldo
        elif (
            a1 in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
            or a2 in ("PILAR_OPS", "OPS", "PILAR_GAJI_KANTOR")
            or cat_code in ("6", "8", "EXP.O", "EXP.N")
            or (report_type == "PL" and normal_balance == "D")
        ):
            saldo = d - k
            total_operasional_sen += saldo
```
- **Evaluasi Logika & Kontrak:** `coa_k.startswith("4"/"5"/"6")` telah dihapus seluruhnya dan diganti dengan `anchor_1`, `anchor_2`, `cat.report_type`, `cat.normal_balance`, serta `upah_accounts` dinamis dari `settings`.

---

#### 6. `T-21`
- **ID & Masalah Awal:** `T-21` — `payroll/services/project_labor_matrix_service.py`: JOIN langsung `kasbon` ke `upah_lines` melipatgandakan kasbon sebanyak N× slip upah (Cartesian fan-out) dan menjumlahkan `k.nominal` bruto alih-alih saldo sisa kasbon.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [payroll/services/project_labor_matrix_service.py:138-222](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/project_labor_matrix_service.py#L138-L222)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        if akun_kasbon_tk:
            q_kasbon = """
                WITH worker_kasbon AS (
                    SELECT
                        jl.worker_kode,
                        COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS sisa_sen
                    FROM journal_lines jl
                    JOIN journal_header jh ON jh.kode = jl.header_kode
                    WHERE jl.coa_kode = ?
                      AND jl.branch_id = ?
                      AND jh.branch_id = ?
                      AND jl.worker_kode IS NOT NULL
                      AND jl.worker_kode != ''
                      AND jh.is_void = 0
                      AND COALESCE(jh.void_at, '') = ''
                      AND COALESCE(jh.reversal_of_kode, '') = ''
                    GROUP BY jl.worker_kode
                    HAVING (COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0)) > 0
                ),
                worker_projects AS (
                    SELECT DISTINCT
                        uh.cost_center AS cc_kode,
                        COALESCE(NULLIF(ul.worker_kode, ''), lm.worker_kode) AS worker_kode
                    FROM upah_lines ul
                    JOIN upah_header uh ON uh.kode = ul.header_kode
                    LEFT JOIN labor_members lm ON lm.id = ul.member_id
                    WHERE uh.branch_id = ?
                      AND ul.branch_id = ?
                      AND UPPER(uh.status) = 'POSTED'
                      AND uh.cost_center IS NOT NULL
                      AND uh.cost_center != ''
                )
                SELECT
                    wp.cc_kode,
                    COALESCE(SUM(wk.sisa_sen), 0) AS total_kasbon_sen
                FROM worker_projects wp
                JOIN worker_kasbon wk ON wk.worker_kode = wp.worker_kode
                GROUP BY wp.cc_kode
            """
        else:
            q_kasbon = """
                WITH worker_kasbon AS (
                    SELECT
                        k.worker_kode,
                        COALESCE(SUM(k.nominal), 0) AS sisa_sen
                    FROM kasbon k
                    WHERE k.branch_id = ?
                      ...
                      AND UPPER(k.status) IN ('POSTED', 'APPROVED')
                    GROUP BY k.worker_kode
                ),
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Jalur utama (`if akun_kasbon_tk:`) sudah menghitung saldo sisa bersih per pekerja dari `journal_lines` (`SUM(debit) - SUM(kredit)`) dan memetakannya via `SELECT DISTINCT (cc_kode, worker_kode)` sehingga fan-out N× slip upah pada proyek yang sama hilang.
  2. **Celah Residual:** (a) Jalur fallback `else:` (baris 186–198, jika `akun_kasbon_tk` belum diset) masih menjumlahkan `SUM(k.nominal)` bruto dan memasukkan status `'APPROVED'`; (b) Jika 1 tukang yang memiliki sisa kasbon bekerja di 2 proyek berbeda (`Proyek A` dan `Proyek B`), `worker_projects` memetakan saldo kasbon penuh tukang tersebut ke kedua proyek sekaligus.

---

#### 7. `T-22`
- **ID & Masalah Awal:** `T-22` — `routes/material_procurement_report_api.py`: mengarang pembagian 50/50 (`total_sen // 2`) untuk faktur `SEBAGIAN`, melewatkan filter `poh.branch_id = ?`, dan membandingkan pembayaran header terhadap `line_total_sen`.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/material_procurement_report_api.py:84-90,189-246](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/material_procurement_report_api.py#L189-L246)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
                WHERE pol.purchase_invoice_kode IN ({placeholders})
                  AND poh.status != 'VOID'
                  AND poh.branch_id = ?
...
        header_paid_sen = sum(int(p["nominal_alokasi_sen"] or 0) for p in pays)
        status_bayar = "LUNAS" if (header_total_sen > 0 and header_paid_sen >= header_total_sen) else "SEBAGIAN"
        if status_bayar == "LUNAS":
            line_paid_sen = line_total_sen
            line_unpaid_sen = 0
        else:
            if header_total_sen > 0 and header_paid_sen > 0:
                line_paid_sen = min(
                    line_total_sen,
                    (line_total_sen * header_paid_sen + header_total_sen // 2) // header_total_sen,
                )
            else:
                line_paid_sen = 0
            line_unpaid_sen = max(0, line_total_sen - line_paid_sen)
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Split palsu `// 2` telah dihapus; `AND poh.branch_id = ?` sudah ditambahkan (baris 198); perbandingan `header_paid_sen >= header_total_sen` dan alokasi proporsional baris sudah menggunakan `header_total_sen`.
  2. **Celah Residual Status `DRAFT`:** Query `payment_out_header` di baris 197 menggunakan `AND poh.status != 'VOID'` (bukan `AND poh.status = 'POSTED'`), sehingga draft pembayaran (`status = 'DRAFT'`) ikut dihitung sebagai sudah dibayar (`paid_sen`). Selain itu, pada cabang `if not pays:` (baris 210–229), faktur dengan `doc_status` selain `'OUTSTANDING'` (misalnya `'PARTIAL'` atau `'DRAFT'`) tanpa baris di `payment_map` masih jatuh ke `"Lunas (Kas Kantor)"`.

---

#### 8. `T-23`
- **ID & Masalah Awal:** `T-23` — `routes/payroll_tax_report_api.py` & `routes/report_pdf_api.py`: JOIN master `employees` dan `workers` menggunakan `AND e.branch_id = gl.branch_id` / `AND w.branch_id = ul.branch_id`, menghasilkan 0 baris atau `NULL` di node cabang.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/payroll_tax_report_api.py:115-118,151-154,247-251](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/payroll_tax_report_api.py#L115-L118), [routes/report_pdf_api.py:822,902,980-981,1063-1064](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L822)
- **Bukti Kode Verbatim (Aktual di Disk):**
```sql
-- routes/payroll_tax_report_api.py:115-117, 151-153, 247-250
FROM gaji_lines gl
JOIN gaji_header gh ON gh.kode = gl.header_kode AND gh.branch_id = gl.branch_id
JOIN employees e ON e.kode = gl.employee_kode
...
FROM upah_lines ul
JOIN upah_header uh ON uh.kode = ul.header_kode AND uh.branch_id = ul.branch_id
JOIN labor_members lm ON lm.id = ul.member_id
LEFT JOIN workers w ON w.kode = COALESCE(NULLIF(ul.worker_kode,''), NULLIF(lm.worker_kode,''))
```
- **Evaluasi Logika & Kontrak:** Seluruh join ke tabel master `employees`, `workers`, dan `labor_members` pada `payroll_tax_report_api.py` dan `report_pdf_api.py` sudah bebas dari filter `branch_id` pada tabel master, sementara tabel transaksi (`gh`, `gmh`, `uh`) tetap difilter ke `branch_id` aktif.

---

#### 9. `T-24` (Formula `SALDO_MENURUN` / `DB` PSAK 16)
- **ID & Masalah Awal:** `T-24` — `routes/fixed_asset_api.py` (`generate_schedule`): metode penyusutan `SALDO_MENURUN` (`DB`) diabaikan dan semua aset dihitung dengan garis lurus.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/fixed_asset_api.py:405-452](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L405-L452)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
            metode = (fa.get('metode') or 'SL').strip().upper()
            is_declining_balance = metode in ('DB', 'SALDO_MENURUN')
            dasar_penyusutan = max(0, nilai_perolehan - nilai_residu)
            beban_per_bulan_sl = dasar_penyusutan // (umur * 12)
...
            total_months = umur * 12
            schedules, nb, akm = [], nilai_buku_skrg, akumulasi_berjalan
            beban_per_bulan_db = 0
            for i in range(total_months):
                if nb <= nilai_residu:
                    break
                if is_declining_balance and i % 12 == 0:
                    # PSAK 16 Double Declining Balance: tarif 2 / umur_ekonomis per tahun, proporsional bulanan
                    beban_per_bulan_db = int(
                        (Decimal(nb) * Decimal(2) / Decimal(total_months)).quantize(
                            Decimal('1'), rounding=ROUND_HALF_UP
                        )
                    )
                    if beban_per_bulan_db <= 0:
                        beban_per_bulan_db = 1

                is_last_month = (i == total_months - 1)
                sisa_susut = max(0, nb - nilai_residu)
                beban_bulan = beban_per_bulan_db if is_declining_balance else beban_per_bulan_sl
                beban    = sisa_susut if is_last_month else min(beban_bulan, sisa_susut)
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Metode `DB`/`SALDO_MENURUN` kini dikenali, menghitung tarif DDB tahunan `2 / umur_ekonomis` dibagi 12 (`Decimal(nb) * 2 / total_months`) dengan `ROUND_HALF_UP` ke integer sen tanpa `float`, menjaga `nilai_buku >= nilai_residu`, dan memastikan total penyusutan tepat sama dengan `nilai_perolehan - nilai_residu`.
  2. **Celah Regenerasi Jadwal & Periode Terakhir:** (a) Saat `generate_schedule` dipanggil ulang pada aset yang sudah memiliki $K$ bulan berstatus `POSTED`, loop tetap berjalan sebanyak `total_months = umur * 12` (bukan sisa `total_months - posted_months`), sehingga jadwal membengkak menjadi $K + 12 \times \text{umur}$ bulan; (b) Tidak ada switch-over ke garis lurus di tahun terakhir sehingga seluruh sisa buku di atas residu dibebankan sekaligus pada bulan terakhir (`is_last_month`).

---

#### 10. `T-27`
- **ID & Masalah Awal:** `T-27` — `payroll/services/gaji_mingguan_service.py` (`del_gaji_mingguan`): tidak memeriksa `payroll_consolidation_events` sebelum mem-void slip gaji mingguan yang sudah dikonsolidasi ke `gaji_header` bulanan.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/services/gaji_mingguan_service.py:337-354](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py#L337-L354)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        consolidation = c.execute(
            """
            SELECT pce.monthly_header_kode
            FROM payroll_consolidation_events pce
            JOIN gaji_header gh ON gh.kode = pce.monthly_header_kode
            WHERE pce.weekly_source_kode = ?
              AND pce.branch_id = ?
              AND pce.is_void = 0
              AND UPPER(gh.status) != 'VOID'
            LIMIT 1
            """,
            (kode, header["branch_id"]),
        ).fetchone()
        if consolidation:
            raise HTTPException(
                409,
                f"Gaji mingguan tidak dapat di-void karena sudah dikonsolidasi ke gaji bulanan '{consolidation['monthly_header_kode']}'. Batalkan konsolidasi terlebih dahulu.",
            )
```
- **Evaluasi Logika & Kontrak:** Guard memeriksa `pce.is_void = 0`, `pce.branch_id = header["branch_id"]`, dan `UPPER(gh.status) != 'VOID'` di bawah lock `payroll-doc:{kode}`, lalu menolak void dengan HTTP 409 jika sudah terkonsolidasi ke slip gaji bulanan aktif.

---

#### 11. `T-29`
- **ID & Masalah Awal:** `T-29` — `routes/report_pdf_api.py` (`_rab_estimate_context`, `_inventory_movement_context`, `_stocktake_worksheet_context`, `_sales_invoice_context`): keempat builder PDF tidak memfilter `branch_id` (Cross-Branch IDOR).
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/report_pdf_api.py:1239,1249-1286,1380-1388](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1239), [routes/report_pdf_api.py:1426,1444](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1426), [routes/report_pdf_api.py:1529,1547](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1529), [routes/report_pdf_api.py:2622,2639](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2622)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# _rab_estimate_context: header difilter branch_id (1239), 4 query anak tanpa branch_id (1249-1286)
           WHERE v.kode = ? AND v.branch_id = ?""", (version_kode, branch_id)

# preview_rab_estimate (1380-1388): HTTPException(404) tertangkap oleh except Exception -> HTTP 500!
@router.get("/api/rab/versions/{version_kode}/pdf-preview")
def preview_rab_estimate(version_kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _rab_estimate_context(c, version_kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            return _rab_estimate_response(rendered, None, version_kode, "inline")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

# _inventory_movement_context (1426, 1444), _stocktake_worksheet_context (1529, 1547), _sales_invoice_context (2622, 2639):
           WHERE m.kode = ? AND m.branch_id = ? ... WHERE l.header_kode = ? AND l.branch_id = ?
           WHERE s.kode = ? AND s.branch_id = ? ... WHERE l.header_kode = ? AND l.branch_id = ?
           WHERE si.kode = ? AND si.branch_id = ? ... WHERE sil.header_kode = ? AND sil.branch_id = ?
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Keempat builder PDF sudah memfilter `branch_id = get_current_branch_id(c)` pada query header (dan pada query lines untuk `_inventory_movement_context`, `_stocktake_worksheet_context`, serta `_sales_invoice_context`), sehingga akses lintas cabang ditolak.
  2. **Celah pada `preview_rab_estimate` (`baris 1387-1388`):** Endpoint `preview_rab_estimate` (serta `preview_movement_voucher:1617`, `preview_stocktake_worksheet:1596`, `preview_sales_invoice_pdf:2715`) menangkap `except Exception as e: raise HTTPException(500, ...)` **tanpa `except HTTPException: raise` terlebih dahulu**, sehingga penolakan HTTP 404 lintas cabang berubah menjadi **HTTP 500**! Selain itu, 4 query tabel anak di `_rab_estimate_context` (`rab_fase`, `rab_kelompok`, `rab_item`, `rab_komponen`) belum menyertakan `AND branch_id = ?`.

---

#### 12. `T-37`
- **ID & Masalah Awal:** `T-37` — `routes/import_routes.py`: `import_ter` tanpa `assert_head_branch`, ketiga endpoint import men-hardcode `"import-excel"` tanpa `write_audit`, dan `import_sync` melakukan linear scan O(N×M).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/import_routes.py:145-155,221-228](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py#L145-L155), [routes/import_routes.py:243-253,315,338](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py#L243-L253), [routes/import_routes.py:375,426-428,456](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py#L426-L428), [routes/import_routes.py:777-790](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py#L777-L790)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# import_ter (baris 426-428 & 456)
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        assert_head_branch(c, "Tarif TER Pajak")
...
                    write_audit(c, "tax_ter_rates", r["kode_ter"], "INSERT", None, ..., user=actor)

# import_sync (baris 777-790)
        lines_by_header = {}
        for l in lines:
            h_key = l.get("header_kode") or l.get("header_id")
            if h_key is not None:
                lines_by_header.setdefault(h_key, []).append(l)
...
            lookup_key = h.get("kode") or h.get("id") or no_dokumen
            h_lines = lines_by_header.get(lookup_key, [])
```
- **Evaluasi Logika & Kontrak:** `import_ter` sudah memanggil `assert_head_branch(c, "Tarif TER Pajak")`, ketiga endpoint import (`import_karyawan`, `import_tukang`, `import_ter`) sudah menyuntikkan `Depends(get_current_user)` dan mencatat `actor` ke kolom audit serta `write_audit`, dan `import_sync` sudah mengelompokkan baris secara O(N+M) melalui dictionary `lines_by_header`.

---

#### 13. `T-40`
- **ID & Masalah Awal:** `T-40` — `routes/inventory_api.py`: `get_lot` dan `update_lot` tidak memfilter `branch_id`, dan `get_valuation_reconciliation` menerima parameter `branch_id` cabang lain tanpa pemeriksaan otorisasi.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/inventory_api.py:754-796](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L754-L796), [routes/inventory_api.py:1936-1958](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1936-L1958)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/lots/{id}")
def get_lot(id: int):
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("SELECT * FROM inv_lots WHERE id = ? AND branch_id = ?", (id, branch_id))
...
@router.get("/valuation/reconcile")
def get_valuation_reconciliation(branch_id: Optional[int] = None, user: dict = Depends(get_current_user)):
    with db() as c:
        require_inventory_enabled(c)
        current_bid = get_current_branch_id(c)
        if branch_id is not None and branch_id != current_bid:
            from core.permissions import is_reserved_role
            head_bid = get_head_branch_id(c)
            if current_bid != head_bid and not is_reserved_role(user.get("role")):
                raise HTTPException(
                    status_code=403,
                    detail="Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat memeriksa rekonsiliasi cabang lain.",
                )
            bid = branch_id
        else:
            bid = current_bid
```
- **Evaluasi Logika & Kontrak:** `get_lot` dan `update_lot` (SELECT maupun UPDATE) sudah memfilter `AND branch_id = ?`, dan `get_valuation_reconciliation` menolak permintaan lintas cabang dari non-HQ / non-reserved role dengan HTTP 403.

---

#### 14. `T-42` (Backend + `frontend-v2/src/pages/UpahLapanganPage.jsx`)
- **ID & Masalah Awal:** `T-42` — `payroll/routes/pdf_api_router.py` & `frontend-v2/src/pages/UpahLapanganPage.jsx`: `GET /upah/{kode}/print` memutasi database (`_increment_and_get_print_count`) pada method `GET`, dan endpoint cetak resmi payroll tidak menolak dokumen berstatus `DRAFT` (HTTP 409).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/routes/pdf_api_router.py:202-286,305-320,339-356,604-636](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/pdf_api_router.py#L202-L286), [frontend-v2/src/pages/UpahLapanganPage.jsx:16,745-759](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx#L745-L759)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/routes/pdf_api_router.py:202-215 & 224-265
@router.get("/upah/{kode}/print")
def print_upah_pdf(kode: str):
    """Pratinjau / cetak draf slip upah (100% read-only, tanpa mutasi DB)."""
    ...
            is_draft = str(detail.get("status") or "").strip().upper() == "DRAFT"
            watermark = "DRAFT — BUKAN BUKTI SAH" if is_draft else ""
            return _render_payroll_pdf(_build_upah_slips(detail), 0, f"slip_upah_{kode}.pdf", watermark_override=watermark)

@router.post("/upah/{kode}/slip-print")
def print_upah_slip_official(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    ...
            status_norm = str(detail.get("status") or "").strip().upper()
            if status_norm == "DRAFT":
                raise HTTPException(409, "Dokumen upah masih berstatus DRAFT dan tidak dapat dicetak resmi.")
            if status_norm == "VOID":
                raise HTTPException(409, "Dokumen upah sudah berstatus VOID dan tidak dapat dicetak resmi.")
            ...
            rendered, audit = render_and_record_document(
                c,
                source_table="upah_header",
                document_type="UPAH_SLIP",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=actor,
                output_format=output_format,
                render_callback=...,
            )
```
```jsx
// frontend-v2/src/pages/UpahLapanganPage.jsx:745-755
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={async () => {
                      try {
                        await postDownloadFile(`/payroll/upah/${encodeURIComponent(detailData.kode)}/slip-print`, `slip_upah_${detailData.kode}.pdf`);
                      } catch (err) {
                        toast(err?.message || 'Gagal mencetak slip resmi', 'error');
                      }
                    }}
                    disabled={detailData.status === 'Draft' || detailData.status === PAYROLL_STATUS.DRAFT}
                    title={detailData.status === 'Draft' ? 'Posting dokumen terlebih dahulu untuk cetak resmi' : 'Cetak Slip Upah Resmi'}
                  >
```
- **Evaluasi Logika & Kontrak:**
  1. `GET /upah/{kode}/print` kini 100% read-only dan memberi watermark `"DRAFT — BUKAN BUKTI SAH"` pada dokumen draft.
  2. `POST /upah/{kode}/slip-print` menolak `DRAFT` & `VOID` dengan HTTP 409 (case-insensitive `.strip().upper()`) dan mencatat ke `document_print_log` via `render_and_record_document`.
  3. `print_gaji_pdf` (baris 311), `print_gaji_mingguan_pdf` (baris 346), dan `print_payroll_disbursement` (baris 613) semuanya menolak status `DRAFT` (case-insensitive) dengan HTTP 409.
  4. `UpahLapanganPage.jsx` menempatkan tombol cetak resmi di dalam modal detail (patuh Screen-First Preview §8.2), menonaktifkan tombol saat status `'Draft'`, dan memanggil `postDownloadFile('/payroll/upah/.../slip-print')`.

---

#### 15. `T-44`
- **ID & Masalah Awal:** `T-44` — `payroll/routes/payroll_api_router.py`, `group_service.py`, `member_service.py`, `employee_repo.py`, `worker_repo.py`: CRUD master personel/grup tidak menyuntikkan `Depends(get_current_user)` sehingga `audit_log` tercatat sebagai `'system'`, serta `EmployeeRepository.create` & `WorkerRepository.create` belum memanggil `write_audit`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/routes/payroll_api_router.py:454-458,489-608](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L489-L608), [payroll/repositories/employee_repo.py:39,88,97-108](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/employee_repo.py#L97-L108), [payroll/repositories/worker_repo.py:75,114,122-133](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/worker_repo.py#L122-L133)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/routes/payroll_api_router.py:489-498 & 585-594
@router.post("/workers")
def post_worker(b: WorkerBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return worker_svc.WorkerService.post_worker(c, b, actor=actor)

@router.put("/workers/{kode}")
def put_worker(kode: str, b: WorkerBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return worker_svc.WorkerService.put_worker(c, kode, b, actor=actor)
...
# payroll/repositories/employee_repo.py:97-108 (dan worker_repo.py:122-133)
        write_audit(
            c,
            'employees',
            kode,
            'INSERT',
            None,
            {
                "kode": kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
                "status": b.status, "gaji_pokok": to_sen(b.gaji_pokok), "branch_id": branch_id,
            },
            user=actor,
        )
```
- **Evaluasi Logika & Kontrak:** Seluruh endpoint tulis master (`post_worker`, `put_worker`, `deactivate_worker`, `reactivate_worker`, `post_group`, `put_group`, `deactivate_group`, `post_member`, `add_worker_to_group`, `put_member`, `deactivate_member`, `post_employee`, `put_employee`, `deactivate_employee`, `reactivate_employee`) sudah menyuntikkan `Depends(get_current_user)`, memvalidasi `actor = _extract_actor(user)`, dan meneruskannya ke `write_audit` (termasuk `write_audit` baru pada `EmployeeRepository.create` dan `WorkerRepository.create`).

---

### 2.5 WAVE 3 — SKALABILITAS, ANTI-CRASH SQLITE (>999 `IN`), LOCK CONTENTION, PAGINATION, & N+1 BATCHING

#### A. Chunked `IN` (Anti-Crash SQLite >999 Variabel)

##### 1. `S-03` (Chunked `IN`)
- **ID & Masalah Awal:** `S-03` (Chunked `IN`) — `routes/sales_api.py` (`get_payments_in`): query detail alokasi baris pembayaran menggunakan `WHERE pl.header_kode IN (...)` tanpa chunking, berisiko gagal pada >999 baris.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/sales_api.py:1774-1785](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1774-L1785), [core/utils/__init__.py:181-185](file:///c:/Users/athia/Documents/00CEPLOK%201/core/utils/__init__.py#L181-L185)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        pay_kodes = [pay["kode"] for pay in data]
        alloc_stats: dict = {}
        if pay_kodes:
            for chunk in iter_chunks(pay_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
                line_rows = rows(c.execute(
                    f"SELECT pl.header_kode, pl.sales_invoice_kode, pl.link_01, pl.link_02, kw.kode AS kw_found "
                    f"FROM payment_in_lines pl "
                    f"LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 "
                    f"WHERE pl.header_kode IN ({ph_q}) ORDER BY pl.id ASC",
                    tuple(chunk),
                ).fetchall())
```
- **Evaluasi Logika & Kontrak:** Menggunakan `iter_chunks(pay_kodes, 500)` sehingga setiap query mengikat maksimal 500 parameter (`<= 999`).

---

##### 2. `T-35` (Chunked `IN`)
- **ID & Masalah Awal:** `T-35` (Chunked `IN`) — `routes/contractor_billing_api.py` (`list_contractor_billings` & `_get_kwitansi_paid_map`): klausa `IN (...)` tanpa chunking berisiko melampaui batas 999 parameter SQLite.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/contractor_billing_api.py:301-311](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L301-L311), [routes/contractor_billing_api.py:2462-2495](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2462-L2495), [routes/contractor_billing_api.py:2515-2528](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2515-L2528)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        settlement_counts: Dict[str, int] = {}
        if kw_kodes:
            for chunk in iter_chunks(kw_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
                sc_rows = rows(c.execute(
                    f"""SELECT target_kode, COUNT(*) AS cnt FROM (
                            SELECT pl.sales_invoice_kode AS target_kode
                            FROM payment_in_lines pl
                            JOIN payment_in_header ph ON pl.header_kode = ph.kode
                            WHERE pl.sales_invoice_kode IN ({ph_q})
                              AND ph.branch_id = ?
                              ...
                            UNION ALL
                            SELECT pl.link_01 AS target_kode
                            FROM payment_in_lines pl
                            JOIN payment_in_header ph ON pl.header_kode = ph.kode
                            WHERE pl.link_01 IN ({ph_q})
                              AND COALESCE(pl.sales_invoice_kode, '') <> pl.link_01
                              AND ph.branch_id = ?
                              ...
                        ) t
                        GROUP BY target_kode""",
                    (*chunk, branch_id, *chunk, branch_id),
                ).fetchall())
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `_get_kwitansi_paid_map` (baris 301: maks 501 parameter) dan `retention_claim_map` (baris 2517: maks 501 parameter) sudah aman di bawah 999 parameter.
  2. **CELAH KRITIS (>999 Parameter pada `settlement_counts` baris 2464–2494):** Query `settlement_counts` menggunakan `iter_chunks(kw_kodes, 500)` tetapi menyisipkan `IN ({ph_q})` **dua kali** di dalam `UNION ALL` dan mengikat `(*chunk, branch_id, *chunk, branch_id)`. Saat halaman mengembalikan 500 kwitansi (nilai default `limit=500`), jumlah parameter yang dikirim dalam 1 query adalah **$500 + 1 + 500 + 1 = 1.002$ parameter (> 999)**! Ukuran chunk pada query `UNION ALL` ini wajib diturunkan menjadi $\le 450$ (misal `250` atau `400`).

---

##### 3. `T-43` (Chunked `IN`, Batas 366 Hari Register PDF, & Batch Vendor Validation)
- **ID & Masalah Awal:** `T-43` — `routes/report_pdf_api.py`: `kodes` pada `_purchase_slip_klip_context` memakai `IN (...)` tanpa chunking, register PDF penjualan/pembelian/mutasi bank tidak memiliki batas rentang tanggal/baris, dan `_purchase_payment_disbursement_context` menjalankan N+1 query validasi vendor.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/report_pdf_api.py:1217-1230,1659,1703,1826,1871,2469-2486,2986,3030,3170-3201](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1217-L1230)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/report_pdf_api.py:1217-1230
def _validate_pdf_register_date_range(start_date: str, end_date: str, max_days: int = 366) -> None:
    ...
    if (end_d - start_d).days > max_days:
        raise HTTPException(
            400,
            f"Rentang tanggal laporan PDF maksimal {max_days} hari (1 tahun) per permintaan.",
        )

# routes/report_pdf_api.py:2469-2478 (_purchase_payment_disbursement_context)
    inv_kodes = list(dict.fromkeys(r["purchase_invoice_kode"] for r in lines if r.get("purchase_invoice_kode")))
    inv_vendor_map: dict[str, str] = {}
    if inv_kodes:
        for chunk in iter_chunks(inv_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            for inv_r in c.execute(
                f"SELECT kode, vendor_kode FROM purchase_invoices WHERE kode IN ({ph}) AND branch_id=?",
                (*chunk, branch_id),
            ).fetchall():
                inv_vendor_map[inv_r["kode"]] = inv_r["vendor_kode"]

# routes/report_pdf_api.py:3170-3201 (_purchase_slip_klip_context)
    if has_kodes:
        rows = []
        unique_kodes = list(dict.fromkeys(kode_list))
        for chunk in iter_chunks(unique_kodes, 500):
            placeholders = ",".join("?" for _ in chunk)
            query = f"""
                SELECT pi.*, v.nama as vendor_nama
                FROM purchase_invoices pi
                LEFT JOIN vendors v ON v.kode = pi.vendor_kode
                WHERE pi.branch_id = ? AND pi.kode IN ({placeholders})
            """
            rows.extend(row(r) for r in c.execute(query, [branch_id, *chunk]).fetchall())
        rows.sort(key=lambda r: r["kode"])
    else:
        ...
            ORDER BY pi.kode ASC
            LIMIT 2000
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Chunking `iter_chunks(unique_kodes, 500)` (`[branch_id, *chunk]` = maks 501 params), eliminasi N+1 validasi vendor di `_purchase_payment_disbursement_context` via `iter_chunks(inv_kodes, 500)`, serta `_validate_pdf_register_date_range(..., max_days=366)` + `LIMIT 2000` pada register PDF penjualan, pembelian, dan mutasi bank semuanya sudah terimplementasi.
  2. **Celah Residual:** Pada `_purchase_slip_klip_context`, cabang `if has_kodes:` (baris 3170–3183) tidak membatasi `len(unique_kodes) <= 2000` (berbeda dari cabang `else:` yang memakai `LIMIT 2000`), dan cabang `has_date_range` (baris 3190–3192) belum memanggil `_validate_pdf_register_date_range`.

---

##### 4. `S-31` (Chunked `IN` + Non-Float Totals)
- **ID & Masalah Awal:** `S-31` — `payroll/services/project_labor_matrix_service.py`: query voucher pembayaran menggunakan `WHERE ppl.upah_header_kode IN ({placeholders})` tanpa chunking (>999 crash SQLite), dan `column_totals` diakumulasi dengan `float`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/services/project_labor_matrix_service.py:226-242,293-304,436-458](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/project_labor_matrix_service.py#L436-L458)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        column_totals_sen = {
            m: {"gross_sen": 0, "net_sen": 0, "kasbon_sen": 0}
            for m in range(1, 13)
        }
...
                col_sen = column_totals_sen[m]
                col_sen["gross_sen"] += m_gross
                col_sen["net_sen"] += m_net
                col_sen["kasbon_sen"] += m_kasbon
                col = column_totals[m]
                col["gross_incurred"] = to_rupiah(col_sen["gross_sen"])
                col["net_payout"] = to_rupiah(col_sen["net_sen"])
                col["kasbon_recovery"] = to_rupiah(col_sen["kasbon_sen"])
...
        if upah_kodes:
            for chunk in iter_chunks(upah_kodes, 500):
                placeholders = ",".join("?" for _ in chunk)
                ...
                params_vouchers = list(chunk) + [branch_id, branch_id]
                v_rows = c.execute(q_vouchers, tuple(params_vouchers)).fetchall()
```
- **Evaluasi Logika & Kontrak:** `upah_kodes` sudah di-chunk per 500 (maks 502 parameter SQL), dan seluruh akumulasi moneter `column_totals` dilakukan dalam integer sen (`column_totals_sen`) lalu dikonversi ke `Decimal` melalui `to_rupiah` (`from_sen`).

---

#### B. Lock Contention SQLite

##### 5. `T-32`
- **ID & Masalah Awal:** `T-32` — `routes/annual_closing_routes.py`: menjalankan `evaluate_period_checklist` 12 kali (Jan–Des) di dalam write-lock `annual-closing` sehingga memblokir seluruh pengguna lain dan berisiko `database is locked`.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/annual_closing_routes.py:194-228,430-456,553-589](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L194-L228)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    # T-32: Jalankan pre-check berat 12 bulan di mode read-only sebelum mengakuisisi write lock.
    with db() as c_pre:
        pre_branch_id = get_current_branch_id(c_pre)
        _validate_closing_settings(c_pre)
        ...
        _validate_annual_preconditions(c_pre, fy, pre_branch_id)

    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
        ...
        _validate_annual_preconditions_light(c, fy, branch_id)
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Pre-check 12 bulan (`_validate_annual_preconditions`) kini dieksekusi pada sesi read-only `c_pre` sebelum mengakuisisi write-lock `annual-closing:{branch_id}:{fy}`, diikuti `_validate_annual_preconditions_light` di dalam write-lock (memeriksa 12 periode `LOCKED`, `period_close_exceptions` `PENDING`/`REJECTED`, dan keseimbangan Trial Balance jurnal tahun berjalan).
  2. **Celah TOCTOU di `_validate_annual_preconditions_light`:** Karena dokumen berstatus `DRAFT` / `PENDING` sengaja diizinkan dibuat pada periode `LOCKED` (Sunken Flaw #9), di jeda singkat antara selesainya `c_pre` dan akuisisi lock pada `c`, user lain masih dapat menyimpan dokumen `DRAFT` baru pada tahun fiskal tersebut atau mencabut exception (`status = 'REVOKED'`) tanpa terdeteksi oleh `_validate_annual_preconditions_light`.

---

##### 6. `S-33`
- **ID & Masalah Awal:** `S-33` — `core/auth.py`: setiap 60 detik pada request `GET` menjalankan `UPDATE sessions SET last_seen_at` yang memicu write-lock SQLite dan bisa gagal/memblokir pembacaan saat transaksi tulis berjalan.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/auth.py:139-178](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py#L139-L178)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        # Throttle update last_seen_at: hanya jika stale > 300 detik (5 menit)
        now_utc = utc_now().replace(tzinfo=None)
        try:
            last_seen_dt = datetime.strptime(session["last_seen_at"], "%Y-%m-%d %H:%M:%S")
            is_stale = (now_utc - last_seen_dt).total_seconds() > 300
        except Exception:
            is_stale = True
...
        if is_stale:
            now_str = get_current_time_str()
            if request.method in ("GET", "HEAD", "OPTIONS"):
                try:
                    c.execute(
                        "UPDATE sessions SET last_seen_at = ? WHERE session_id = ?",
                        (now_str, sid),
                    )
                except Exception as exc:
                    _log.warning("Non-blocking last_seen_at update skipped on %s: %s", request.method, exc)
                    try:
                        c.raw_conn().rollback()
                    except Exception:
                        pass
```
- **Evaluasi Logika & Kontrak:** Throttle dinaikkan ke 300 detik (5 menit), dipindahkan ke bawah validasi user aktif dan gatekeeper karantina, serta dibungkus `try/except` non-blocking dengan `c.raw_conn().rollback()` (patuh `ERP_DOMAIN_CONTRACTS §2.4`) untuk request `GET`/`HEAD`/`OPTIONS`.

---

##### 7. `S-34`
- **ID & Masalah Awal:** `S-34` — `routes/misc_api.py` (`GET /api/version`): memanggil `audit_integrity()` tanpa cache pada setiap request polling versi.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/misc_api.py:21-59,168-184](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/misc_api.py#L21-L59)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
_SAI_CACHE_TTL_SECONDS = 300.0
_sai_cache_lock = threading.Lock()
_sai_cache_entry: dict | None = None


def invalidate_version_audit_cache() -> None:
    """Reset cache hasil audit_integrity() untuk /api/version."""
    global _sai_cache_entry
    with _sai_cache_lock:
        _sai_cache_entry = None


def _get_cached_audit_integrity() -> tuple[str, list]:
    """Jalankan audit_integrity() dengan cache memori TTL 5 menit per active DB."""
    global _sai_cache_entry
    db_key = (
        db_adapter._get_active_db_path()
        if getattr(db_adapter, "DB_DRIVER", "sqlite") == "sqlite"
        and hasattr(db_adapter, "_get_active_db_path")
        else "postgresql"
    )
    now_mono = time.monotonic()
    with _sai_cache_lock:
        if (
            _sai_cache_entry is not None
            and _sai_cache_entry["db_key"] == db_key
            and (now_mono - _sai_cache_entry["ts"]) < _SAI_CACHE_TTL_SECONDS
        ):
            return _sai_cache_entry["status"], _sai_cache_entry["details"]
```
- **Evaluasi Logika & Kontrak:** Hasil `audit_integrity()` di-cache secara thread-safe dengan TTL 300 detik (`time.monotonic()`) per path DB aktif beserta helper `invalidate_version_audit_cache()`.

---

#### C. Pagination (`LIMIT`/`OFFSET`) & Filter Rentang Tanggal

##### 8. `T-04`
- **ID & Masalah Awal:** `T-04` — `routes/customer_dp_api.py` (`list_down_payments`): `fetchall()` seluruh tabel DP tanpa `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/customer_dp_api.py:1643-1678](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1643-L1678)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/sales/down-payments")
def list_down_payments(
    customer_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    ...
        params.extend([eff_limit, eff_offset])
        result = rows(c.execute(
            f"SELECT ph.*, c.nama as customer_nama FROM payment_in_header ph "
            f"LEFT JOIN customers c ON ph.customer_kode = c.kode "
            f"WHERE {' AND '.join(wheres)} ORDER BY ph.tanggal DESC, ph.kode DESC LIMIT ? OFFSET ?",
            tuple(params),
        ).fetchall())
```
- **Evaluasi Logika & Kontrak:** Terpasang `normalize_limit_offset(limit, offset)` (`default=500, le=2000`) dan `LIMIT ? OFFSET ?`.

---

##### 9. `T-11`
- **ID & Masalah Awal:** `T-11` — `payroll/services/payroll_payment_service.py` (`list_payables` / `GET /payables`): `fetchall()` tanpa `LIMIT` across 3 tabel payroll disertai 2–3 query N+1 per baris.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/routes/payroll_payment_router.py:101-111](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_payment_router.py#L101-L111), [payroll/services/payroll_payment_service.py:252-347](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L252-L347)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    @staticmethod
    def list_payables(c, tipe=None, limit: int = 500, offset: int = 0):
        eff_limit, eff_offset = normalize_limit_offset(limit, offset)
        branch_id, cutover = get_current_branch_id(c), _cutover(c)
        fetch_cap = eff_limit + eff_offset
        for target_key, cfg in _TARGETS.items():
            ...
            rows = c.execute(f"""
                SELECT h.kode AS header_kode, h.tanggal, h.periode, l.id AS line_id, ({formula}) AS nominal_hak,
                       COALESCE(alloc.paid_sen, 0) AS paid_sen,
                       COALESCE(alloc.reserved_sen, 0) AS reserved_sen,
                       {select_extra}
                FROM {header_table} h
                JOIN {line_table} l ON l.header_kode=h.kode
                LEFT JOIN (
                    SELECT ppl.{target_key} AS hdr_kode, ppl.line_id,
                           COALESCE(SUM(CASE WHEN poh.status='POSTED' THEN ppl.nominal ELSE 0 END), 0) AS paid_sen,
                           COALESCE(SUM(CASE WHEN poh.status='DRAFT' THEN ppl.nominal ELSE 0 END), 0) AS reserved_sen
                    FROM payroll_payment_lines ppl
                    JOIN payment_out_header poh ON poh.kode=ppl.header_kode
                    WHERE ppl.{target_key} IS NOT NULL AND poh.status IN ('POSTED', 'DRAFT')
                    GROUP BY ppl.{target_key}, ppl.line_id
                ) alloc ON alloc.hdr_kode = h.kode AND alloc.line_id = l.id
                WHERE h.status='Posted' AND h.tanggal>=? AND h.branch_id=?
                  AND ({formula}) > COALESCE(alloc.paid_sen, 0) + COALESCE(alloc.reserved_sen, 0)
                ORDER BY h.tanggal DESC, h.kode DESC, l.id ASC
                LIMIT ?
            """, (cutover, branch_id, fetch_cap)).fetchall()
```
- **Evaluasi Logika & Kontrak:** Paginasi `limit`/`offset` aktif di router dan service, N+1 alokasi diganti subquery agregat `LEFT JOIN alloc`, dan N+1 nama personel/grup diganti batch `iter_chunks(..., 500)`.

---

##### 10. `T-15`
- **ID & Masalah Awal:** `T-15` — `core/inventory_valuation.py` (`inventory_stock_card`) & router kartu stok: `fetchall()` seluruh histori mutasi tanpa `LIMIT`.
- **Status:** `REGRESI / BUG BARU` *(sekaligus `PARSIAL / MASIH ADA CELAH`)*
- **Lokasi Fisik Aktual:** [core/inventory_valuation.py:660-838](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L660-L838), [routes/reports_api.py:733-750](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L733-L750), [routes/report_pdf_api.py:555](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L555)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# core/inventory_valuation.py:726-729 & 795-834
    opening_qty = Decimal("0")
    running_qty = Decimal("0")
    movements: List[Dict[str, Any]] = []
    has_more = False
...
    else:
        full_q = base_select + " ORDER BY m.tgl_transaksi, m.created_at, m.kode, ml.id"
        matched_idx = 0
        for movement in rows(c.execute(full_q, base_params).fetchall()):
            delta, effective_type, origin = _calc_delta(movement)
            if delta is None:
                continue
            if from_date and movement["tanggal"] < from_date:
                opening_qty += delta
                continue
            if matched_idx == 0:
                running_qty = opening_qty
            if matched_idx < offset:
                running_qty += delta
                matched_idx += 1
                continue
            if len(movements) >= limit:
                has_more = True
                break
            ...
    closing_qty = running_qty if (movements or offset > 0) else opening_qty
    return {
        "item_kode": item_kode,
        "opening_balance": float(opening_qty),
        "closing_balance": float(closing_qty),
        "movements": movements,
        "limit": limit,
        "offset": offset,
        "has_more": has_more,
    }
```
- **Evaluasi Logika & Kontrak:**
  1. **REGRESI / BUG BARU (`closing_balance = 0.0` pada `location_kode is not None`):** Pada cabang `else:` (`location_kode is not None`, baris 795–828), `running_qty` diinisialisasi `Decimal("0")` (baris 727) dan hanya disalin dari `opening_qty` saat `matched_idx == 0` di dalam loop mutasi periode berjalan (baris 805–806). Jika item memiliki `opening_qty > 0` sebelum `from_date`, **tidak ada mutasi** dalam rentang `[from_date, to_date]`, dan pemanggil meminta `offset > 0`, maka baris 806 tidak pernah dieksekusi dan baris 829 (`running_qty if (movements or offset > 0) else opening_qty`) memilih `running_qty` = **`0.0` (salah, seharusnya `opening_qty`)**!
  2. **Celah Unbounded Fetch pada `location_kode is not None`:** Cabang `else:` (baris 798) masih mengeksekusi `c.execute(full_q, base_params).fetchall()` tanpa klausa `LIMIT` di SQL (memuat seluruh histori mutasi sejak awal waktu hingga `to_date` ke RAM Python).
  3. **Celah Truncation PDF (`routes/report_pdf_api.py:555`):** `pdf_stock_card` memanggil `inventory_stock_card(c, item_kode, branch_id, location_kode, start_date, end_date)` tanpa argumen `limit`, sehingga kartu stok PDF terpotong diam-diam pada default 500 baris dan mencetak `closing_balance` baris ke-500 sebagai saldo akhir laporan.

---

##### 11. `T-28`
- **ID & Masalah Awal:** `T-28` — `core/commercial_tax_settlement_service.py` (`_resolve_ledger_entries`): memuat seluruh baris `tax_ledger_entries` sepanjang sejarah ke RAM lalu memfilter bulan di Python dengan nested loop O(N²) pada pairing void.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/commercial_tax_settlement_service.py:147-168,253-285](file:///c:/Users/athia/Documents/00CEPLOK%201/core/commercial_tax_settlement_service.py#L147-L168)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    if start_date and end_date:
        norm_tle = "(CASE WHEN substr(tle.no_dokumen, 1, 4) = 'REV-' THEN substr(tle.no_dokumen, 5) ELSE tle.no_dokumen END)"
        norm_other = "(CASE WHEN substr(tle_o.no_dokumen, 1, 4) = 'REV-' THEN substr(tle_o.no_dokumen, 5) ELSE tle_o.no_dokumen END)"
        query += f"""
          AND (
              jh_l1.kode IS NULL
              OR (substr(jh_l1.tanggal, 1, 10) >= ? AND substr(jh_l1.tanggal, 1, 10) <= ?)
              OR EXISTS (
                  SELECT 1
                  FROM tax_ledger_entries tle_o
                  LEFT JOIN journal_header jh_o
                         ON jh_o.branch_id = tle_o.branch_id
                        AND jh_o.kode = TRIM(tle_o.link_01)
                  WHERE tle_o.branch_id = tle.branch_id
                    AND UPPER(COALESCE(tle_o.tax_jenis_kode, '')) = ?
                    AND tle_o.modul_sumber IN ({ph})
                    AND (jh_o.kode IS NULL OR (substr(jh_o.tanggal, 1, 10) >= ? AND substr(jh_o.tanggal, 1, 10) <= ?))
                    AND {norm_other} = {norm_tle}
              )
          )
        """
...
    by_id = {int(e["id"]): e for e in non_voids}
    non_void_by_key: dict[tuple[str, str], list[dict]] = {}
    for oe in non_voids:
        non_void_by_key.setdefault((oe["_orig_doc"], oe["_base_modul"]), []).append(oe)
```
- **Evaluasi Logika & Kontrak:** Filter rentang tanggal (`start_date`..`end_date`) sudah didorong ke query SQL dengan `EXISTS` simetris untuk menjaga pasangan dokumen asli vs `REV-` lintas bulan, dan pencocokan void di Python sudah menggunakan dictionary `by_id` serta `non_void_by_key` berkompleksitas O(1).

---

##### 12. `S-02`
- **ID & Masalah Awal:** `S-02` — `routes/sales_api.py` (`get_invoices`): daftar faktur penjualan tidak memiliki `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/sales_api.py:328-408](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L328-L408)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/sales/invoices")
def get_invoices(
    customer_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    ...
                f"ORDER BY si.tanggal DESC, si.kode DESC LIMIT ? OFFSET ?",
```
- **Evaluasi Logika & Kontrak:** Terpasang `normalize_limit_offset` dan `LIMIT ? OFFSET ?` pada kedua jalur query di `get_invoices`.

---

##### 13. `S-03` (Pagination)
- **ID & Masalah Awal:** `S-03` (Pagination) — `routes/sales_api.py` (`get_payments_in`): `GET /sales/payments-in` tanpa `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/sales_api.py:1724-1772](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1724-L1772)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/sales/payments-in")
def get_payments_in(
    ...
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    ...
            f"ORDER BY p.tanggal DESC, p.kode DESC LIMIT ? OFFSET ?",
            tuple(params + [eff_limit, eff_offset])
```
- **Evaluasi Logika & Kontrak:** Terpasang `normalize_limit_offset` dan `LIMIT ? OFFSET ?`.

---

##### 14. `S-08`
- **ID & Masalah Awal:** `S-08` — `routes/petty_cash_api.py` (`get_settlement_drafts`): `fetchall()` seluruh draft pertanggungjawaban tanpa `LIMIT` disertai N+1 query untuk lines.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/petty_cash_api.py:1982-2023](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1982-L2023)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/settlement-drafts")
def get_settlement_drafts(
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    ...
               ORDER BY p.tanggal DESC, p.created_at DESC
               LIMIT ? OFFSET ?""",
            (branch_id, limit, offset)
        ).fetchall())
        lines_by_parent = {}
        draft_ids = [d['index_id'] for d in drafts if d.get('index_id')]
        for chunk in iter_chunks(draft_ids, 500):
```
- **Evaluasi Logika & Kontrak:** Terpasang `LIMIT ? OFFSET ?` serta batching rincian baris draft melalui `iter_chunks(draft_ids, 500)`.

---

##### 15. `S-12`
- **ID & Masalah Awal:** `S-12` — `payroll/services/payroll_payment_service.py` (`list_payments` / `GET /payments`): tanpa `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/routes/payroll_payment_router.py:114-120](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_payment_router.py#L114-L120), [payroll/services/payroll_payment_service.py:349-356](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L349-L356), [payroll/repositories/payroll_payment_repo.py:173-183](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/payroll_payment_repo.py#L173-L183)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/repositories/payroll_payment_repo.py:173-183
    @staticmethod
    def list_payments(c, branch_id, limit: int = 500, offset: int = 0):
        return c.execute(
            f"SELECT p.*, ... FROM payment_out_header p "
            f"WHERE p.anchor_1='PAYROLL_PAYMENT' AND p.branch_id=? "
            f"ORDER BY p.tanggal DESC, p.created_at DESC LIMIT ? OFFSET ?", (branch_id, limit, offset)
        ).fetchall()
```
- **Evaluasi Logika & Kontrak:** Terpasang `normalize_limit_offset` di service dan `LIMIT ? OFFSET ?` di repository.

---

##### 16. `S-18` (Pagination)
- **ID & Masalah Awal:** `S-18` (Pagination) — `core/tax_settlement_service.py` (`list_settlements`) & `core/commercial_tax_settlement_service.py` (`list_commercial_settlements`): tidak memiliki `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/tax_settlement_service.py:369-432](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_settlement_service.py#L369-L432), [core/commercial_tax_settlement_service.py:836-887](file:///c:/Users/athia/Documents/00CEPLOK%201/core/commercial_tax_settlement_service.py#L836-L887), [routes/tax_api.py:826-836,989-1007](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L826-L836)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# core/tax_settlement_service.py:377 & 426-430
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
...
        ORDER BY tsh.tanggal DESC, tsh.kode DESC
        LIMIT :limit OFFSET :offset

# core/commercial_tax_settlement_service.py:844 & 884-886
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
...
    query += " ORDER BY tsh.tanggal DESC, tsh.kode DESC LIMIT :limit OFFSET :offset"
```
- **Evaluasi Logika & Kontrak:** Kedua fungsi layanan dan endpoint router di `routes/tax_api.py` sudah mendukung `limit`/`offset` dengan `normalize_limit_offset` dan parameter bernama `:limit` / `:offset`.

---

##### 17. `S-20` (Pagination)
- **ID & Masalah Awal:** `S-20` (Pagination) — `routes/partner_api.py` (`get_vendors`, `get_customers`): default `limit=None` (unbounded).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/partner_api.py:91-111,234-254](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/partner_api.py#L91-L111)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/vendors")
def get_vendors(
    q: str = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    ...
        query += " ORDER BY nama LIMIT ? OFFSET ?"
        params.extend((limit, offset))
```
- **Evaluasi Logika & Kontrak:** Baik `get_vendors` maupun `get_customers` kini wajib menggunakan `normalize_limit_offset` (`default=500, max=2000`) dan `LIMIT ? OFFSET ?`.

---

##### 18. `S-23` (Pagination)
- **ID & Masalah Awal:** `S-23` (Pagination) — `routes/annual_closing_routes.py` (`list_annual_closings`): daftar penutupan tahunan tanpa `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/annual_closing_routes.py:376-392](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L376-L392)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("")
@router.get("/")
def list_annual_closings(
    branch_id: Optional[int] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Daftar riwayat tutup buku tahunan."""
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    with db() as c:
        bid = _resolve_authorized_branch_id(c, branch_id, user)
        res = rows(c.execute(
            "SELECT * FROM annual_closings WHERE branch_id = ? ORDER BY fiscal_year DESC LIMIT ? OFFSET ?",
            (bid, eff_limit, eff_offset)
        ).fetchall())
```
- **Evaluasi Logika & Kontrak:** Terpasang `normalize_limit_offset` dan `LIMIT ? OFFSET ?`.

---

##### 19. `S-25` (Pagination)
- **ID & Masalah Awal:** `S-25` (Pagination) — `routes/period_routes.py` (`get_all_periods`, `list_period_exceptions`): kedua endpoint list tanpa `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/period_routes.py:1041-1055,1316-1340](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py#L1041-L1055)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/")
def get_all_periods(
    branch_id: Optional[int] = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
    with db() as c:
        bid = _resolve_authorized_period_branch(c, branch_id, user)
        c.execute(
            "SELECT * FROM period_lock WHERE branch_id = ? ORDER BY periode DESC LIMIT ? OFFSET ?",
            (bid, eff_limit, eff_offset),
        )
```
- **Evaluasi Logika & Kontrak:** Baik `get_all_periods` maupun `list_period_exceptions` sudah menerapkan `normalize_limit_offset` dan `LIMIT ? OFFSET ?`.

---

##### 20. `S-38`
- **ID & Masalah Awal:** `S-38` — `routes/field_api.py` (`get_field_active_projects`, `get_field_labor_groups`) & `routes/inventory_return_api.py` (`list_project_material_returns`): memanggil `fetchall()` tanpa `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/field_api.py:89-165](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/field_api.py#L89-L165), [routes/inventory_return_api.py:423-476](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_return_api.py#L423-L476)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/field_api.py:89-104
@router.get("/projects")
def get_field_active_projects(
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    ...
            LIMIT ? OFFSET ?

# routes/inventory_return_api.py:423-467
@router.get("/inventory/project-returns")
def list_project_material_returns(
    ...
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    ...
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    ...
             LIMIT ? OFFSET ?
```
- **Evaluasi Logika & Kontrak:** Ketiga endpoint (`get_field_active_projects`, `get_field_labor_groups` dengan `default=200, le=1000`, dan `list_project_material_returns`) sudah menggunakan `normalize_limit_offset` dan `LIMIT ? OFFSET ?`.

---

##### 21. `R-01`
- **ID & Masalah Awal:** `R-01` — `routes/inventory_api.py` (`GET /inv/locations` & `GET /inv/lots`): `fetchall()` tanpa `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/inventory_api.py:266-271,716-722](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L266-L271)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/locations")
def get_locations(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0)):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        res = c.execute("SELECT * FROM inv_locations ORDER BY kode LIMIT ? OFFSET ?", (limit, offset)).fetchall()
        return rows(res)

@router.get("/lots")
def list_lots(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0)):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("SELECT * FROM inv_lots WHERE branch_id = ? ORDER BY id LIMIT ? OFFSET ?", (branch_id, limit, offset))
        return rows(c.fetchall())
```
- **Evaluasi Logika & Kontrak:** Kedua endpoint sudah dilengkapi `normalize_limit_offset` dan `LIMIT ? OFFSET ?`.

---

#### D. N+1 Query Batching

##### 22. `T-06`
- **ID & Masalah Awal:** `T-06` — `routes/petty_cash_api.py` (`get_petty_cash_summary`): correlated `EXISTS` subquery di main query ditambah 4 scalar query per pemegang di dalam loop Python.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/petty_cash_api.py:477-583](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L477-L583)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        base_condition = """
        (pc.is_void = 0 AND pc.tipe = 'KELUAR' AND (pc.status IN ('OUTSTANDING', 'PARTIAL') OR 
        (pc.status = 'LUNAS' AND EXISTS (
            SELECT 1 FROM petty_cash_lines pcl_sub
            JOIN journal_header jh_sub ON jh_sub.kode = pcl_sub.no_nota
            LEFT JOIN bank_statements bs_sub ON bs_sub.status='POSTED'
              AND bs_sub.branch_id=pc.branch_id AND bs_sub.ref_module='journal'
              AND bs_sub.ref_kode=jh_sub.kode
            WHERE pcl_sub.petty_cash_index_id = pc.index_id
              AND COALESCE(pcl_sub.link_02, '') = 'REFUND'
              AND bs_sub.index_id IS NULL
        ))))
        """
...
        query = f"""
            WITH eligible_pc AS (
                ...
                WHERE {base_condition} AND pc.branch_id = ?
            ),
            pc_agg AS (
                ...
                GROUP BY ep.employee_kode, ep.worker_kode, ep.target_type, ep.nama
                HAVING has_window_row = 1
            ),
            line_agg AS (
                ...
                GROUP BY ep.employee_kode, ep.worker_kode
            )
            SELECT ... FROM pc_agg pa LEFT JOIN line_agg la ...
        """
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** 4 scalar query per pemegang di dalam loop Python sudah dieliminasi menjadi 1 query CTE (`eligible_pc` + `pc_agg` + `line_agg`).
  2. **Celah Residual:** Correlated `EXISTS (...)` di dalam `base_condition` (baris 479–488) masih dieksekusi per baris `petty_cash` berstatus `'LUNAS'` di dalam CTE `eligible_pc` (dan `get_petty_cash` di baris 822–825 masih memanggil `_active_petty_cash_used_sen` di dalam loop).

---

##### 23. `T-20`
- **ID & Masalah Awal:** `T-20` — `routes/executive_project_cash_api.py` & `routes/project_cash_absorption_api.py`: mengambil seluruh `cost_centers` tanpa `LIMIT` lalu menjalankan 4–6 query kompleks per proyek di dalam loop.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/project_cash_absorption_api.py:492-751,923-1093](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L923-L1093), [routes/executive_project_cash_api.py:277-455](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/executive_project_cash_api.py#L277-L455)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/project_cash_absorption_api.py:923-966
@router.get("/api/reports/project-cash-absorption")
def rep_project_cash_absorption(
    cost_center: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    ...
            cc_query = "SELECT kode, nama, nilai_kontrak, customer_kode FROM cost_centers WHERE is_active=1 AND branch_id=? ORDER BY kode LIMIT ? OFFSET ?"
            projects_db = c.execute(cc_query, (branch_id, limit, offset)).fetchall()

        dp_applied_map = _calc_projects_dp_applied_map(c, branch_id, cc_kode=cc_filter)
        termin_in_map = _calc_projects_termin_in_map(c, branch_id, cc_kode=cc_filter)
```
- **Evaluasi Logika & Kontrak:** Seluruh query di dalam loop proyek pada kedua berkas laporan (`dp_applied`, `termin_in`, `gl_rev`, `direct_costs`, `unpaid_ap`) sudah diubah menjadi batch `GROUP BY` dengan `iter_chunks(cc_kodes, 500)`, sehingga terdapat 0 query SQL di dalam loop proyek, dan `rep_project_cash_absorption` sudah memiliki `LIMIT ? OFFSET ?`.

---

##### 24. `T-24` (N+1 & Pagination `get_fixed_assets`)
- **ID & Masalah Awal:** `T-24` (N+1 & Pagination) — `routes/fixed_asset_api.py` (`get_fixed_assets`): menjalankan N+1 query `SUM(beban_penyusutan)` per aset di dalam loop tanpa `LIMIT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/fixed_asset_api.py:149-191](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L149-L191)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/api/fixed-assets")
def get_fixed_assets(
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        assets = rows(c.execute(
            "SELECT fa.*, ac.nama as cat_nama, ac.metode, ac.coa_kode, ac.coa_akumulasi, ac.coa_beban "
            "FROM fixed_assets fa JOIN asset_categories ac ON ac.id=fa.category_id "
            "WHERE fa.branch_id=? ORDER BY fa.kode LIMIT ? OFFSET ?",
            (get_current_branch_id(c), limit, offset),
        ).fetchall())
        dep_by_asset = {}
        asset_ids = [a['id'] for a in assets if a.get('id') is not None]
        for chunk in iter_chunks(asset_ids, 500):
            ph = ",".join("?" for _ in chunk)
            for dr in c.execute(
                f"SELECT asset_id, COALESCE(SUM(beban_penyusutan),0) AS dep "
                f"FROM depreciation_schedule "
                f"WHERE asset_id IN ({ph}) AND status='POSTED' "
                f"GROUP BY asset_id",
                tuple(chunk),
            ).fetchall():
                dep_by_asset[dr['asset_id']] = int(dr['dep'] or 0)
```
- **Evaluasi Logika & Kontrak:** Terpasang `LIMIT ? OFFSET ?` dan agregasi `GROUP BY asset_id` via `iter_chunks(asset_ids, 500)` di luar loop.

---

##### 25. `T-31`
- **ID & Masalah Awal:** `T-31` — `routes/field_api.py` (`get_field_labor_groups`): cascading N+1 query (grup → anggota → `_get_kasbon_fungible_balance_sen` per anggota = 300+ query SQL).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/field_api.py:110-246](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/field_api.py#L110-L246)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        for chunk_gids in iter_chunks(group_ids, 500):
            ph = ",".join("?" for _ in chunk_gids)
            mem_rows = c.execute(
                f"""SELECT lm.group_id, lm.id, lm.nama, lm.jabatan, lm.worker_kode, ...
                FROM labor_members lm LEFT JOIN workers w ON (...)
                WHERE lm.group_id IN ({ph}) AND lm.is_active = 1
                ORDER BY (CASE WHEN lm.jabatan = 'Mandor' THEN 1 ELSE 0 END) DESC, lm.nama ASC""",
                tuple(chunk_gids),
            ).fetchall()
...
        if worker_kodes_set and coa_kasbon_tk:
            for chunk_wks in iter_chunks(sorted(worker_kodes_set), 500):
                ph_wk = ",".join("?" for _ in chunk_wks)
                kb_rows = c.execute(
                    f"""
                    SELECT jl.worker_kode,
                           COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS saldo_sen
                    FROM journal_lines jl
                    JOIN journal_header jh ON jh.kode = jl.header_kode
                    WHERE jl.coa_kode = ?
                      AND jl.worker_kode IN ({ph_wk})
                      AND jl.branch_id = ?
                      AND jh.branch_id = ?
                      AND jh.is_void = 0
                      AND COALESCE(jh.void_at,'') = ''
                      AND COALESCE(jh.reversal_of_kode,'') = ''
                    GROUP BY jl.worker_kode
                    """,
                    tuple([coa_kasbon_tk] + chunk_wks + [branch_id, branch_id]),
                ).fetchall()
```
- **Evaluasi Logika & Kontrak:** Kedua tingkat N+1 (`labor_members` dan saldo kasbon fungible) sudah di-batch dengan `iter_chunks(..., 500)`, dengan rumus saldo kasbon yang identik 100% terhadap `_get_kasbon_fungible_balance_sen`.

---

##### 26. `T-33`
- **ID & Masalah Awal:** `T-33` — `gl_engine/reports.py` (`commercial_tax_summary`): menjalankan query SQL bukti/rincian terpisah untuk setiap `journal_kode` unik di dalam loop (1.000 faktur = 1.000+ query).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [gl_engine/reports.py:1412-1559,1639-1824](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py#L1412-L1559)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    def _prewarm_commercial_tax_caches() -> tuple[dict[int, dict], dict[str, str], dict[str, dict], dict[str, int]]:
        from core.utils import iter_chunks
        ...
        for chunk in iter_chunks(all_jnl_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            jl_rows = rows(c.execute(
                f"SELECT jl.header_kode, jl.coa_kode, jl.debit, jl.kredit, jl.keterangan, "
                f"       jh.is_void, COALESCE(jh.is_active, 1) AS is_active "
                f"FROM journal_lines jl "
                f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                f"WHERE jl.header_kode IN ({ph})",
                tuple(chunk),
            ).fetchall())
```
- **Evaluasi Logika & Kontrak:** Fungsi `_prewarm_commercial_tax_caches()` mem-prefetch seluruh rincian `journal_lines`, `journal_header`, `payment_in_header`, `tax_ledger_entries`, dan `purchase_invoice_lines` via `iter_chunks(..., 500)` sebelum loop utama, sehingga terdapat 0 query SQL di dalam loop pemrosesan.

---

##### 27. `T-34`
- **ID & Masalah Awal:** `T-34` — `payroll/services/gaji_service.py` & `payroll/services/upah_service.py` (`_calculate_lines`): mengeksekusi query SQL berulang per karyawan/tukang di dalam loop kalkulasi gaji/upah.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [payroll/services/gaji_service.py:375,542-824](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L542-L824), [payroll/services/upah_service.py:320,484-708](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py#L484-L708), [payroll/domain/bpjs_calculator.py:108-130](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/bpjs_calculator.py#L108-L130), [payroll/domain/pph21_calculator.py:248-250](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/pph21_calculator.py#L248-L250)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/services/gaji_service.py:809-824 (prefetch level service)
    return [
        _calculate_line(
            c, body, line, context, profiles_map.get(line.employee_kode),
            weekly_bruto=weekly_bruto_map.get(line.employee_kode, 0),
            exclude_header=exclude_header,
            exclude_weekly_kodes=exclude_weekly_kodes,
            preloaded={
                "employee": employees_map.get(line.employee_kode),
                "is_withholder": is_withholder,
                "mtd_resolver": _mtd_resolver,
                "ytd": ytd_map.get(line.employee_kode, (0, 0, 0)),
                "saldo_kasbon": kasbon_map.get(line.employee_kode, 0),
            },
        )
        for line in body.lines
    ]

# Namun di dalam _calculate_line (gaji_service.py:375 & upah_service.py:320):
        orch_res = calculate_all(c=c, ...)
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** 6–7 query per orang di level service (`employees`/`workers`, `personnel_tax_profiles`, `weekly_bruto`, `mtd`, `ytd`, `saldo_kasbon`) sudah di-prefetch secara batch melalui `iter_chunks(..., 500)` dan disuntikkan ke `preloaded`.
  2. **Celah N+1 yang Tersisa di Domain Calculator:** Di dalam loop `_calculate_line`, pemanggilan `calculate_all(c=c, ...)` memanggil `calculate_bpjs` (`bpjs_calculator.py:108-130`) dan `calculate_pph21` (`pph21_calculator.py:248-250`) yang masih mengeksekusi **~14–18 query SQL per orang** ke `tax_rates`, `tax_ptkp`, `tax_brackets`, dan `tax_ter_rates` tanpa caching per transaksi.

---

##### 28. `T-35` (N+1 & Pagination `list_contractor_billings`)
- **ID & Masalah Awal:** `T-35` — `routes/contractor_billing_api.py` (`list_contractor_billings`): unbounded GET tanpa `LIMIT`, correlated subquery `LIKE 'Pemotongan DP Termin Kontraktor%'` pada SELECT, dan N+1 retention lookup di dalam loop.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/contractor_billing_api.py:2388-2588](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2388-L2588)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/api/sales/contractor-billings")
def list_contractor_billings(
    project_kode: Optional[str] = None,
    customer_kode: Optional[str] = None,
    only_outstanding: bool = False,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    eff_limit, eff_offset = normalize_limit_offset(limit, offset)
...
        retention_claim_map: Dict[str, dict] = {}
        if claim_lookup_kodes:
            for chunk in iter_chunks(claim_lookup_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
                claim_rows = rows(c.execute(
                    f"""SELECT source_kwitansi_kode, kode, tanggal
                        FROM kwitansi
                        WHERE source_kwitansi_kode IN ({ph_q})
                          AND branch_id = ?
                          AND tipe = 'RETENSI'
                          AND UPPER(COALESCE(status, '')) <> 'VOID'""",
                    (*chunk, branch_id),
                ).fetchall())
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** Paginasi `LIMIT ? OFFSET ?` sudah terpasang, correlated subquery di klausa `SELECT` sudah dipindahkan ke query batch `settlement_counts`, dan N+1 retention claim lookup sudah di-batch ke `retention_claim_map` (0 query di dalam loop baris 2534–2586).
  2. **Celah Residual:** Seperti dicatat pada §2.5.A #2, query batch `settlement_counts` (baris 2464–2495) mengikat `(*chunk, branch_id, *chunk, branch_id)` = 1.002 parameter saat `len(chunk) == 500` (>999), serta predikat `LIKE 'Pemotongan DP Termin Kontraktor%'` masih dipakai sebagai fallback legacy di dalam query batch tersebut.

---

##### 29. `T-36`
- **ID & Masalah Awal:** `T-36` — `routes/reports_api.py` (`rep_dp_position`): menjalankan 2 query SQL (`sales_invoices` dan `kwitansi`) di dalam loop untuk setiap proyek.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/reports_api.py:999-1071](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L999-L1071)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        invoiced_si_map = {}
        invoiced_kwt_map = {}
        cc_kodes = [p["cost_center"] for p in raw_projects if p.get("cost_center")]
        for chunk in iter_chunks(cc_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            si_q = f"""
                SELECT cost_center, COALESCE(SUM(total), 0) AS invoiced
                FROM sales_invoices
                WHERE cost_center IN ({ph})
                  AND is_active = 1
                  AND status <> 'VOID'
                  AND branch_id = ?
            """
            ...
            kwt_q = f"""
                SELECT cost_center, COALESCE(SUM(nominal_tagihan_sen), 0) AS invoiced
                FROM kwitansi
                WHERE cost_center IN ({ph})
                  AND COALESCE(is_active, 1) = 1
                  AND status = 'POSTED'
                  AND tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
                  AND branch_id = ?
            """
```
- **Evaluasi Logika & Kontrak:** Kedua query sudah di-batch dengan `iter_chunks(cc_kodes, 500)` dan `GROUP BY cost_center` sebelum loop proyek.

---

##### 30. `T-41` (4-Level Nested N+1 RAB)
- **ID & Masalah Awal:** `T-41` — `rab/repositories.py`, `rab/routes.py` (`get_full_rab_hierarchy`, `get_rekap_rab`), dan `routes/report_pdf_api.py` (`_rab_estimate_context`): mengeksekusi query N+1 bersarang 4 tingkat (fase → kelompok → item → komponen).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [rab/repositories.py:335-374](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py#L335-L374), [rab/routes.py:197-229,458-511](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py#L197-L229), [routes/report_pdf_api.py:1249-1289](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1249-L1289)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# rab/routes.py:205-218 (get_full_rab_hierarchy)
        fases = repo.get_fase_by_version(conn, version_kode)
        all_kelompoks = repo.get_all_kelompok_by_version(conn, version_kode)
        all_items = repo.get_all_items_by_version(conn, version_kode)
        all_komponens = repo.get_all_komponen_by_version(conn, version_kode)
        komponens_by_item = {}
        for komp in all_komponens:
            ik = komp.pop('item_kode', None)
            if ik:
                komponens_by_item.setdefault(ik, []).append(komp)
```
- **Evaluasi Logika & Kontrak:** Ketiga lokasi (`get_full_rab_hierarchy`, `get_rekap_rab`, dan `_rab_estimate_context`) kini mengambil seluruh hierarki dengan 3–4 query datar berdasarkan `version_kode` dan menyusun pohon hierarki menggunakan dictionary di memori Python (0 query di dalam loop).

---

##### 31. `S-01`
- **ID & Masalah Awal:** `S-01` — `routes/purchase_api.py` & `routes/sales_api.py` (`get_invoices`): 2× correlated subquery `SUM(nominal_alokasi)` per baris faktur pada daftar AP & AR.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/sales_api.py:370-436](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L370-L436), [routes/purchase_api.py:408-426](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L408-L426)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/purchase_api.py:408-426
        if data:
            pi_kodes = [d["kode"] for d in data]
            paid_map: dict[str, int] = {}
            for chunk in iter_chunks(pi_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
                agg_rows = c.execute(
                    f"SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS total_paid "
                    f"FROM payment_out_lines pl "
                    f"JOIN payment_out_header ph ON pl.header_kode = ph.kode "
                    f"WHERE pl.purchase_invoice_kode IN ({ph_q}) AND ph.status <> 'VOID' "
                    f"GROUP BY pl.purchase_invoice_kode",
                    tuple(chunk),
                ).fetchall()
```
- **Evaluasi Logika & Kontrak:** Correlated subquery per baris pada `SELECT` telah dihapus di kedua file dan diganti dengan batch agregasi `GROUP BY` via `iter_chunks(..., 500)` (serta `LEFT JOIN` agregat tunggal saat memfilter status `OUTSTANDING`/`PARTIAL` di `sales_api.py`).

---

##### 32. `S-19` (N+1 `get_tax_rates`)
- **ID & Masalah Awal:** `S-19` (N+1) — `routes/tax_api.py` (`get_tax_rates`): memanggil `_tax_reference_count()` per baris tarif pajak di dalam loop.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/tax_api.py:182-280](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L182-L280)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        purchase_counts: dict[str, int] = {}
        for pr in c.execute(
            """SELECT UPPER(TRIM(plt.tax_rate_kode)) AS k, COUNT(*) AS cnt
               FROM purchase_invoice_line_taxes plt
               JOIN purchase_invoices pi ON pi.kode = plt.invoice_kode
               WHERE pi.status <> 'VOID' AND pi.is_active = 1
               GROUP BY UPPER(TRIM(plt.tax_rate_kode))"""
        ).fetchall():
            if pr["k"]:
                purchase_counts[pr["k"]] = int(pr["cnt"] or 0)
```
- **Evaluasi Logika & Kontrak:** Loop `get_tax_rates` kini menggunakan 6 query agregasi batch di luar loop (0 query di dalam loop baris 255–279). *(Catatan: regresi `NameError` pada `delete_tax_rate` untuk bagian lock SCD Type 2 `S-19` dicatat secara lengkap di Wave 4 §2.6 #13).*

---

##### 33. `S-24` (N+1 & Correlated `EXISTS` di `coa_api.py`)
- **ID & Masalah Awal:** `S-24` (N+1 & Pagination) — `routes/coa_api.py` (`get_coa_list`, `get_coa_info`): correlated `EXISTS(...)` tanpa `LIMIT` di `get_coa_list` dan N+1 query `_get_tx_count` per child di `get_coa_info`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/coa_api.py:164-252](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/coa_api.py#L164-L252)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/api/coa")
def get_coa_list(
    arah: Optional[str] = None,
    include_inactive: bool = False,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    ...
        sql += " ORDER BY c.kode LIMIT ? OFFSET ?"
        ...
        for chunk in iter_chunks(coa_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            c.execute(f"SELECT DISTINCT coa_kode FROM journal_lines WHERE coa_kode IN ({ph})", tuple(chunk))
```
- **Evaluasi Logika & Kontrak:** Correlated `EXISTS` dihapus, `LIMIT ? OFFSET ?` ditambahkan, dan baik `get_coa_list` maupun `get_coa_info` telah di-batch menggunakan `iter_chunks(..., 500)`.

---

##### 34. `S-32` (Batching 39 Query `OwnerPayrollSummaryService`)
- **ID & Masalah Awal:** `S-32` (Batching) — `payroll/services/owner_payroll_summary_service.py`: menjalankan 39–40 query SQL terpisah per pemanggilan ringkasan owner.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/services/owner_payroll_summary_service.py:62-295](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/owner_payroll_summary_service.py#L62-L295)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        # Batch 1: Upah Tukang per tanggal (baris 62-76)
        # Batch 2: Gaji Mingguan per tanggal (baris 78-92)
        # Batch 3: Gaji Bulanan Kantor per tanggal (baris 94-109)
        # Batch 4: Realisasi Kas Keluar (payment_out_header + payroll_payment_lines) (baris 111-129)
        # Batch 5: Breakdown per Proyek (GROUP BY uh.cost_center) (baris 201-217)
        # Batch 6-8: Tren 6 Bulan (GROUP BY substr(tanggal, 1, 7)) (baris 245-278)
```
- **Evaluasi Logika & Kontrak:** Jumlah eksekusi SQL dipangkas dari 39–40 query menjadi tepat **9 query SQL** (1 `get_current_branch_id` + 8 query agregasi `GROUP BY`), dengan 0 query di dalam loop minggu maupun loop bulan.

---

### 2.6 WAVE 4 — KEPATUHAN KONTRAK ERP, SUNKEN FLAW #9, PRESISI, & HYGIENE (SEDANG & RENDAH)

#### 1. `S-04`
- **ID & Masalah Awal:** `S-04` — `routes/sales_api.py`: parsing metadata PPh pada `link_02` menelan error secara diam-diam (`except ...: pass`).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/sales_api.py:1797-1810](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1797-L1810)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
                    link02_val = lr.get("link_02") or ""
                    if isinstance(link02_val, str) and link02_val.strip().startswith("{"):
                        try:
                            meta = json.loads(link02_val)
                            if isinstance(meta, dict):
                                st["pph_sen"] += max(0, int(meta.get("potongan_pph_sen") or 0))
                        except (json.JSONDecodeError, ValueError, TypeError) as exc:
                            _log.warning("Gagal parsing JSON link_02 payment_in %s: %s", hk, exc)
                    elif isinstance(link02_val, str) and (link02_val.startswith("PPH:") or "|PPH:" in link02_val):
                        try:
                            pph_part = link02_val.split("PPH:", 1)[1].split("|", 1)[0]
                            st["pph_sen"] += int(pph_part)
                        except (ValueError, IndexError) as exc:
                            _log.warning("Gagal parsing PPH legacy link_02 payment_in %s: %s", hk, exc)
```
- **Evaluasi Logika & Kontrak:** Kedua blok `except` sudah mencatat `_log.warning(...)` secara eksplisit.

---

#### 2. `S-05`
- **ID & Masalah Awal:** `S-05` — `core/numbering.py` (`_get_db_max_seq`): membatasi scan hanya 50 baris (`LIMIT 50`), berisiko tabrakan nomor urut jika >50 dokumen/bulan dan counter tertinggal.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/numbering.py:55-87](file:///c:/Users/athia/Documents/00CEPLOK%201/core/numbering.py#L55-L87)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def _get_db_max_seq(c, table, col, prefix, date_part, period_type) -> int:
    """Mencari sequence tertinggi secara numerik di database untuk periode tertentu."""
    if period_type == 'none':
        pattern = f"{prefix}-%"
    else:
        pattern = f"{prefix}-{date_part}-%"

    # Scan seluruh record yang cocok dengan prefix/periode agar >50 dokumen/bulan tidak memicu tabrakan sequence.
    rows = c.execute(
        f"SELECT {col} FROM {table} WHERE {col} LIKE ?",
        (pattern,)
    ).fetchall()
```
- **Evaluasi Logika & Kontrak:** `LIMIT 50` telah dihapus sehingga `_get_db_max_seq` memindai seluruh kode pada prefix/periode terkait dan mencari nilai integer maksimum secara eksak.

---

#### 3. `S-06`
- **ID & Masalah Awal:** `S-06` — `routes/customer_dp_api.py`: parsing JSON `link_02` di 3 lokasi menggunakan `except Exception: pass`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/customer_dp_api.py:721-733,1682-1691,1710-1719](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L721-L733)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/customer_dp_api.py:721-733 (_post_dp_core)
    if dp_hdr.get("link_02"):
        try:
            meta = json.loads(dp_hdr["link_02"])
            ...
        except Exception as exc:
            _log.warning("Gagal parsing metadata link_02 DP %s saat posting: %s", dp_kode, exc)

# routes/customer_dp_api.py:1690-1691 & 1718-1719
                except Exception as exc:
                    _log.warning("Gagal parsing metadata link_02 DP %s di daftar DP: %s", r.get("kode"), exc)
...
            except Exception as exc:
                _log.warning("Gagal parsing metadata link_02 DP %s di detail DP: %s", dp_kode, exc)
```
- **Evaluasi Logika & Kontrak:** Ketiga lokasi kini mencatat `_log.warning(...)` beserta kode DP dan pesan error.

---

#### 4. `S-07`
- **ID & Masalah Awal:** `S-07` — `routes/customer_dp_api.py` (Sunken Flaw #9): `check_period_lock(c, b.tanggal)` dipanggil sebelum memeriksa `b.is_draft` sehingga dokumen DRAFT (Zero GL Impact) ikut terblokir pada periode terkunci.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/customer_dp_api.py:370-375](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L370-L375)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def _create_dp_core(c, b: CustomerDPBody, actor: str) -> dict:
    """Fase 1: Terima DP → journal + payment_in_header (anchor_1='DP') + payment_in_lines."""
    if not b.is_draft:
        check_period_lock(c, b.tanggal)
    else:
        _require_iso_date(b.tanggal)
```
- **Evaluasi Logika & Kontrak:** Pembuatan draft DP (`b.is_draft == True`) hanya memvalidasi `_require_iso_date(b.tanggal)` tanpa terblokir `check_period_lock`, sementara direct post dan `_post_dp_core` tetap memanggil `check_period_lock`. Patuh Sunken Flaw #9 (`ERP_DOMAIN_CONTRACTS §6.A.9`).

---

#### 5. `S-09`
- **ID & Masalah Awal:** `S-09` — `routes/petty_cash_api.py` (Sunken Flaw #9): pembuatan/update pengajuan kas kecil `PENDING` dan draft `pertanggungjawaban` diblokir `check_period_lock`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/petty_cash_api.py:939-942,1054-1060,1264-1267](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L939-L942)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# create_petty_cash (939-942)
            if b.is_direct_disburse:
                check_period_lock(c, b.tanggal)
            else:
                _require_iso_date(b.tanggal)

# update_petty_cash (1054-1060)
            if pc['status'] != TransactionStatus.PENDING.value:
                ...
                check_period_lock(c, pc['tanggal'])
                check_period_lock(c, b.tanggal)
            else:
                _require_iso_date(b.tanggal)

# pertanggungjawaban (1264-1267)
            if not b.is_draft:
                check_period_lock(c, b.tanggal)
            else:
                _require_iso_date(b.tanggal)
```
- **Evaluasi Logika & Kontrak:** Seluruh jalur draft/pending kas kecil bebas dari penyanderaan `period_lock` dan tetap memvalidasi `_require_iso_date`, sedangkan jalur pencairan/posting GL tetap memanggil `check_period_lock`.

---

#### 6. `S-10`
- **ID & Masalah Awal:** `S-10` — `payroll/domain/payroll_orchestrator.py` & `payroll/domain/pph21_calculator.py`: `jumlah_hari_pajak` bertipe `float` yang bocor ke perhitungan DPP harian (`current_dpp_sen`) dan hash input.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/domain/payroll_orchestrator.py:106-121,145](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/payroll_orchestrator.py#L106-L121), [payroll/domain/pph21_calculator.py:295-315](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/pph21_calculator.py#L295-L315)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/domain/payroll_orchestrator.py:106-109
    hari_pajak_dec = Decimal(str(0 if jumlah_hari_pajak is None else jumlah_hari_pajak))
    hari_pajak_str = format(hari_pajak_dec, "f")
    if "." in hari_pajak_str:
        hari_pajak_str = hari_pajak_str.rstrip("0").rstrip(".") or "0"

# payroll/domain/pph21_calculator.py:295-311
        hari_pajak_dec = Decimal(str(jumlah_hari_pajak))
        avg_sehari = int(Decimal(bruto_pph_sen) // hari_pajak_dec)

        if avg_sehari > ter_harian_max_sen:
            dpp_harian = avg_sehari * dpp_harian_rate_bp // 10000
            pajak_harian_sen, details = _slice_pkp_progressive(dpp_harian, brackets)
            pot = int(Decimal(pajak_harian_sen) * hari_pajak_dec) * npwp_numerator // 100
            return {
                ...
                "current_dpp_sen":      int(Decimal(dpp_harian) * hari_pajak_dec),
```
- **Evaluasi Logika & Kontrak:** `jumlah_hari_pajak` dinormalisasi ke `Decimal` (`hari_pajak_dec`), diformat kanonik untuk hash, dan `current_dpp_sen` dibungkus `int(Decimal(dpp_harian) * hari_pajak_dec)`.

---

#### 7. `S-11`
- **ID & Masalah Awal:** `S-11` — `payroll/domain/payroll_orchestrator.py`: `pph21_hash_payload` merekam `bpjs_ee_setahun_sen` sebelum ditambah JHT/JP, sedangkan `calculate_pph21` menerima nilai setelah ditambah JHT/JP.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/domain/payroll_orchestrator.py:110-152](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/payroll_orchestrator.py#L110-L152)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    effective_bpjs_ee_setahun_sen = (
        bpjs_ee_setahun_sen
        + bpjs_result.get("pot_bpjs_tk_jht_sen", 0)
        + bpjs_result.get("pot_bpjs_tk_jp_sen", 0)
    )

    pph21_hash_payload = {
        ...
        "bpjs_ee_setahun_sen":   effective_bpjs_ee_setahun_sen,
    }

    if hitung_pph21:
        pph21_result = calculate_pph21(
            c,
            ...
            bpjs_ee_setahun_sen=effective_bpjs_ee_setahun_sen,
            masa_pajak_count=masa_pajak_count,
        )
```
- **Evaluasi Logika & Kontrak:** Variabel `effective_bpjs_ee_setahun_sen` dihitung lebih dulu dan dipakai identik di `pph21_hash_payload` maupun argumen `calculate_pph21`.

---

#### 8. `S-13`
- **ID & Masalah Awal:** `S-13` — `payroll/services/payroll_payment_service.py`: `_validate_penerima_mandor` menolak mandor yang dibuat di Kantor Pusat (`head_branch_id`) saat transaksi pembayaran dilakukan di cabang.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/services/payroll_payment_service.py:393-396](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L393-L396)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
            if row['upah_branch_id'] != branch_id:
                raise HTTPException(400, "Dokumen Upah harus berada pada cabang transaksi aktif.")
            if row['worker_branch_id'] not in (branch_id, get_head_branch_id(c)):
                raise HTTPException(400, "Mandor penerima harus berada pada cabang yang sama atau Kantor Pusat.")
```
- **Evaluasi Logika & Kontrak:** Menerima mandor ber-`worker_branch_id` milik cabang aktif maupun `get_head_branch_id(c)` sambil tetap menjaga `upah_branch_id == branch_id`.

---

#### 9. `S-15`
- **ID & Masalah Awal:** `S-15` — `core/inventory_valuation.py`: pembulatan `harga_satuan` menggunakan built-in `int(round(total_line / qty_in))` (float division + Banker's Rounding) alih-alih `Decimal` `ROUND_HALF_UP`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/inventory_valuation.py:1045,1270](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L1045)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# Baris 1045 (IN):
            harga_satuan = int((Decimal(int(total_line)) / _to_decimal_qty(qty_in)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_in > 0 else 0

# Baris 1270 (OUT):
            harga_satuan_cogs = int((Decimal(int(hpp_line)) / _to_decimal_qty(qty_out)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_out > 0 else 0
```
- **Evaluasi Logika & Kontrak:** Tidak ada lagi built-in `round(` di seluruh `core/inventory_valuation.py`; pembulatan harga satuan menggunakan `Decimal` + `ROUND_HALF_UP`.

---

#### 10. `S-16`
- **ID & Masalah Awal:** `S-16` — `core/inventory_valuation.py`: parsing JSON `link_01` (`target_location_kode`) pada mutasi `TRANSFER` menelan exception tanpa log (`except ...: target = None`).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/inventory_valuation.py:679-686](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L679-L686)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        if jenis == "TRANSFER":
            target = None
            if movement.get("link_01"):
                try:
                    target = json.loads(movement["link_01"]).get("target_location_kode")
                except (TypeError, ValueError, AttributeError) as exc:
                    _log.warning("Gagal parsing metadata link_01 mutasi %s: %s", movement.get("kode"), exc)
                    target = None
```
- **Evaluasi Logika & Kontrak:** Kegagalan parsing JSON `link_01` kini tercatat melalui `_log.warning(...)`.

---

#### 11. `S-17`
- **ID & Masalah Awal:** `S-17` — `routes/project_api.py`: `GET /cost-centers` tanpa `LIMIT`, dan `POST /import` (`import_cc`) tanpa `assert_head_branch` serta tanpa `write_audit`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/project_api.py:34-42,355-356,386-388,423-433](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_api.py#L34-L42)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/cost-centers")
def get_cc(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0)):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        ccs = rows(c.execute("SELECT * FROM cost_centers WHERE is_active=1 ORDER BY kode LIMIT ? OFFSET ?", (limit, offset)).fetchall())
...
@router.post("/import")
async def import_cc(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    ...
    actor = (user or {}).get("username", "system")
    with db() as c:
        current_branch = assert_head_branch(c, "Proyek")
        ...
                if c.rowcount:
                    write_audit(
                        c, "cost_centers", final_kode, "INSERT",
                        None, {"kode": final_kode, "nama": nama, "status": status_str, "nilai_kontrak": nilai_sen},
                        actor,
                    )
```
- **Evaluasi Logika & Kontrak:** `GET /cost-centers` sudah dipaginasi (`LIMIT ? OFFSET ?`), dan `import_cc` sudah dilindungi `assert_head_branch(c, "Proyek")` serta mencatat `write_audit`.

---

#### 12. `S-18` (Sunken Flaw #9 pada Tax Settlement & Kasbon)
- **ID & Masalah Awal:** `S-18` — `core/tax_settlement_service.py`, `core/commercial_tax_settlement_service.py`, `payroll/routes/payroll_api_router.py`, dan `payroll/services/kasbon_service.py`: memanggil `check_period_lock` saat membuat/mengedit dokumen `DRAFT`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [core/tax_settlement_service.py:541-545](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_settlement_service.py#L541-L545), [core/commercial_tax_settlement_service.py:984-989](file:///c:/Users/athia/Documents/00CEPLOK%201/core/commercial_tax_settlement_service.py#L984-L989), [payroll/routes/payroll_api_router.py:713-732](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L713-L732), [payroll/services/kasbon_service.py:245-250,328-336](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py#L245-L250)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# core/tax_settlement_service.py:541-545
    tanggal = _validate_iso_date(payload.tanggal or get_current_date_str(), "Tanggal dokumen")
    periode = (payload.periode or "").strip()
    _validate_periode_bounds(periode)
    if payload.is_direct_post:
        check_period_lock(c, tanggal)

# core/commercial_tax_settlement_service.py:984-989
    tanggal = _validate_iso_date(payload.tanggal or get_current_date_str(), "Tanggal dokumen")
    ...
    if payload.is_direct_post:
        check_period_lock(c, tanggal)

# payroll/services/kasbon_service.py:245-250
        is_direct = getattr(b, 'is_direct_disburse', False)
        if is_direct:
            check_period_lock(c, b.tanggal)
        else:
            from core.utils import _require_iso_date
            _require_iso_date(b.tanggal)
```
- **Evaluasi Logika & Kontrak:** Seluruh jalur pembuatan/pengeditan `DRAFT` pada keempat berkas sudah melewati `check_period_lock` dan hanya memvalidasi format tanggal ISO, sementara jalur direct post/disburse tetap memanggil `check_period_lock`.

---

#### 13. `S-19` (SCD Type 2 Concurrency Lock di `routes/tax_api.py`)
- **ID & Masalah Awal:** `S-19` — `routes/tax_api.py` (`post_tax_rate`, `put_tax_rate`, `delete_tax_rate`, `reactivate_tax_rate`): pengecekan konflik SCD Type 2 tanpa `c.lock_transaction_key`.
- **Status:** `REGRESI / BUG BARU`
- **Lokasi Fisik Aktual:** [routes/tax_api.py:289-290](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L289-L290) (`post_tax_rate`), [routes/tax_api.py:394-395](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L394-L395) (`put_tax_rate`), **[routes/tax_api.py:468-481](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L468-L481) (`delete_tax_rate` — CRASH `NameError`)**, [routes/tax_api.py:513-520](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L513-L520) (`reactivate_tax_rate`)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.delete("/rates/{id}")
def delete_tax_rate(id: int, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        lock_scope = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else b.kode
        c.lock_transaction_key(f"tax-rate:{lock_scope}")
        n = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE id = ?", (id,))
        if not n:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
            
        old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
```
- **Evaluasi Logika & Kontrak:**
  1. `post_tax_rate` (baris 289–290), `put_tax_rate` (baris 394–395), dan `reactivate_tax_rate` (baris 513–520) sudah benar mengakuisisi `c.lock_transaction_key(f"tax-rate:{lock_scope}")`.
  2. **REGRESI KRITIS (`NameError` HTTP 500 pada `delete_tax_rate` baris 474):** Signature `delete_tax_rate(id: int, user: dict = Depends(get_current_user))` **tidak memiliki parameter `b`**, tetapi baris 474 mengakses `b.kode` (akibat salah salin dari `put_tax_rate`). Setiap pemanggilan `DELETE /api/tax/rates/{id}` pasti gagal 100% dengan `NameError: name 'b' is not defined` (HTTP 500). Seharusnya membaca `old_data` berdasarkan `id` terlebih dahulu seperti pada `reactivate_tax_rate` (baris 513–518), lalu mengunci `old_data["kode"]` dan membaca ulang `old_data`.

---

#### 14. `S-20` (Presisi Import, `.upper()` Precheck, & Guard `payment-terms`)
- **ID & Masalah Awal:** `S-20` — `routes/partner_api.py`: (1) `POST /api/payment-terms` tanpa `assert_head_branch` & `write_audit`, (2) `precheck_vendor`/`precheck_customer` tidak memanggil `.upper()`, (3) import Excel memakai `int(float(...) * 100)` dengan bare `except: pass`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/partner_api.py:64-87,216-230,363-378,448-457,525-534](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/partner_api.py#L64-L87)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.post("/payment-terms")
def create_payment_term(body: PaymentTermBody, user: dict = Depends(get_current_user)):
    ...
    actor = (user or {}).get("username", "system")
    with db() as c:
        assert_head_branch(c, "Termin Pembayaran")
        ...
        write_audit(
            c, "payment_terms", kode, "INSERT", None,
            {"kode": kode, "hari_jatuh_tempo": body.hari_jatuh_tempo}, actor,
        )
...
@router.get("/vendors/{kode}/precheck")
def precheck_vendor(kode: str):
    kode_upper = kode.upper()
...
                if lim_raw is not None and str(lim_raw).strip() != "":
                    try:
                        lim_val = to_sen(Decimal(str(lim_raw).replace(",", "").strip()))
                    except (InvalidOperation, ValueError, TypeError) as exc:
                        _log.warning("Baris %s import vendor: nominal_limit_kredit invalid (%r): %s", i, lim_raw, exc)
                        result["skipped"] += 1
                        result["errors"].append(f"Baris {i}: nominal_limit_kredit tidak valid ({lim_raw!r})")
                        continue
```
- **Evaluasi Logika & Kontrak:** Ketiga butir (`assert_head_branch` + `write_audit` pada `create_payment_term`, `kode.upper()` pada `precheck_vendor` & `precheck_customer`, serta `to_sen(Decimal(...))` + `_log.warning` pada import vendor & customer) terverifikasi penuh.

---

#### 15. `S-21`
- **ID & Masalah Awal:** `S-21` — `routes/bank_account_api.py`: query validasi COA menggunakan `AND branch_id = ?` (melanggar Universal COA `ERP_DOMAIN_CONTRACTS §4.B`), dan `create_account_with_coa` memanggil `lock_transaction_key` setelah `generate_next_child_code`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/bank_account_api.py:186-240](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/bank_account_api.py#L186-L240)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        c.lock_transaction_key(f"coa-parent:{b.coa_parent_id}")
        if clean_no:
            c.lock_transaction_key(f"bank-account:{current_branch}:number:{clean_no}")
            ...

        # Universal COA (§4.B): COA adalah master korporat, tidak difilter branch_id
        p = row(c.execute(
            "SELECT id, kode, category_id FROM coa WHERE id=? AND is_active=1",
            (b.coa_parent_id,),
        ).fetchone())
        if not p:
            raise HTTPException(400, f"COA parent ID '{b.coa_parent_id}' tidak ditemukan atau tidak aktif")

        coa_kode_baru = coa_parser.generate_next_child_code(c, b.coa_parent_id, current_branch)
        c.lock_transaction_key(f"bank-account:{current_branch}:coa:{coa_kode_baru}")
```
- **Evaluasi Logika & Kontrak:** `c.lock_transaction_key(f"coa-parent:{b.coa_parent_id}")` diambil di awal sebelum validasi parent COA, `generate_next_child_code`, dan `INSERT INTO coa`; serta seluruh query tabel `coa` di `bank_account_api.py` sudah bebas dari filter `branch_id`.

---

#### 16. `S-22`
- **ID & Masalah Awal:** `S-22` — `routes/arus_kas_api.py`: N+1 query `reversal_of_kode` di dalam loop, dan fallback pencarian akun kas memakai `LIKE '%Kas%'` / kode kategori hardcoded.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/arus_kas_api.py:248-266,412-425](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py#L248-L266)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    rev_kodes = sorted({str(r["reversal_of_kode"]) for r in rows_data if r.get("reversal_of_kode")})
    orig_source_map: dict[str, str] = {}
    if rev_kodes:
        for chunk in iter_chunks(rev_kodes, 500):
            ph_rev = ",".join("?" * len(chunk))
            for orig_row in rows(
                c.execute(f"SELECT kode, source_type FROM journal_header WHERE kode IN ({ph_rev})", tuple(chunk)).fetchall()
            ):
                if orig_row.get("kode") and orig_row.get("source_type"):
                    orig_source_map[orig_row["kode"]] = orig_row["source_type"]
...
    if not all_coas:
        fallback_coas = rows(c.execute("""
            SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, c.nama AS keterangan
            FROM coa c
            JOIN coa_categories cat ON cat.id = c.category_id
            WHERE c.is_active = 1 AND c.is_leaf = 1
              AND cat.report_type = 'BS'
              AND cat.normal_balance = 'D'
              AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_ADVANCE%'
              AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_RECEIVABLE%'
              AND (UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_CASH%' OR UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_BANK%')
        """).fetchall())
```
- **Evaluasi Logika & Kontrak:** Lookup `reversal_of_kode` sudah di-batch via `iter_chunks(rev_kodes, 500)`, dan fallback discovery akun kas/bank sudah menggunakan taksonomi `report_type = 'BS'`, `normal_balance = 'D'`, serta `ROLE_CASH%` / `ROLE_BANK%`.

---

#### 17. `S-23` (Isolasi Cabang & Logging di `annual_closing_routes.py`)
- **ID & Masalah Awal:** `S-23` — `routes/annual_closing_routes.py`: parameter `branch_id` diterima tanpa verifikasi otoritas cabang (Cross-Branch Read IDOR), dan JSON parsing menggunakan `except Exception: pass`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/annual_closing_routes.py:363-403,499-504,529-534](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L363-L403)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def _resolve_authorized_branch_id(c, requested_branch_id: Optional[int], user: dict) -> int:
    current_bid = get_current_branch_id(c)
    if requested_branch_id is not None and requested_branch_id != current_bid:
        from core.permissions import is_reserved_role
        if current_bid != get_head_branch_id(c) and not is_reserved_role((user or {}).get("role")):
            raise HTTPException(
                403,
                "Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat melihat tutup buku cabang lain.",
            )
        return requested_branch_id
    return current_bid
```
- **Evaluasi Logika & Kontrak:** `_resolve_authorized_branch_id` menolak akses cabang lain oleh user cabang non-reserved dengan HTTP 403 pada `list_annual_closings` dan `get_annual_closing_detail`, serta kedua blok parsing permission JSON sudah mencatat `_log.warning(...)`.

---

#### 18. `S-24` (Penanganan `HTTPException(403)` & Scope `c.integrity_error()` di `coa_api.py`)
- **ID & Masalah Awal:** `S-24` — `routes/coa_api.py` (`create_coa_category`): `except c.integrity_error()` berada di luar `with db() as c:` dan `except Exception` menimpa `HTTPException(403)` menjadi HTTP 500.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/coa_api.py:922-953](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/coa_api.py#L922-L953)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.post("/api/coa-categories")
def create_coa_category(b: COACategoryBody, user: dict = Depends(get_current_user)):
    _validate_category_body(b)
    now = get_current_time_str()
    with db() as c:
        try:
            current_branch = assert_head_branch(c, "Kategori COA")
            ...
        except HTTPException:
            c.raw_conn().rollback()
            raise
        except c.integrity_error():
            c.raw_conn().rollback()
            raise HTTPException(
                status_code=400,
                detail=f"Kode kategori '{b.kode}' sudah ada."
            )
        except Exception as e:
            c.raw_conn().rollback()
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
```
- **Evaluasi Logika & Kontrak:** Blok `try...except` berada di dalam `with db() as c:`, menangkap `except HTTPException:` terlebih dahulu (sehingga 403 dari `assert_head_branch` tidak tertimpa menjadi 500), dan memanggil `c.raw_conn().rollback()`.

---

#### 19. `S-25` (Isolasi Cabang & `tanggal LIKE ?` di `period_routes.py`)
- **ID & Masalah Awal:** `S-25` — `routes/period_routes.py`: `get_all_periods` tidak memfilter `branch_id` (dan rentan IDOR `?branch_id=`), serta query tanggal di `evaluate_period_checklist` (baris 200–254) menggunakan `tanggal LIKE ?`.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [routes/period_routes.py:201-254,293,1028-1055](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py#L1028-L1055)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# Bagian 1: Isolasi Cabang & Guard IDOR (SUDAH TERPASANG — baris 1028-1055)
def _resolve_authorized_period_branch(c, requested_branch_id: Optional[int], user: dict) -> int:
    current_bid = get_current_branch_id(c)
    if requested_branch_id is not None and requested_branch_id != 0 and requested_branch_id != current_bid:
        from core.permissions import is_reserved_role
        if current_bid != get_head_branch_id(c) and not is_reserved_role((user or {}).get("role")):
            raise HTTPException(
                status_code=403,
                detail="Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat mengakses periode cabang lain.",
            )
        return requested_branch_id
    return current_bid

# Bagian 2: Query tanggal di evaluate_period_checklist (MASIH LIKE ? — baris 201-254)
    c.execute("SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake LIKE ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (f"{periode}%", branch_id))
    c.execute("SELECT COUNT(*) FROM payment_in_header WHERE tanggal LIKE ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (f"{periode}%", branch_id))
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `_resolve_authorized_period_branch` sudah memfilter `branch_id` dan memblokir IDOR `?branch_id=` lintas cabang dengan HTTP 403 pada `get_all_periods`, `get_period_status`, `init_period`, dan `list_period_exceptions`.
  2. **Celah Residual:** Ke-9 query di `evaluate_period_checklist` (baris 201–254 dan 293) masih menggunakan `tanggal LIKE ?` (`f"{periode}%"`) alih-alih predikat rentang `>= month_start_date AND <= period_end_date`.

---

#### 20. `S-26`
- **ID & Masalah Awal:** `S-26` — `gl_engine/reports.py`: `_safe_json_dict` menggunakan `except Exception: pass` dan query laporan GL tidak memiliki batas baris.
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [gl_engine/reports.py:417-427,745-753,914-922,1032-1042,1932-1933](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py#L1032-L1042)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    def _safe_json_dict(raw_val) -> dict:
        if isinstance(raw_val, dict):
            return raw_val
        if not raw_val or not isinstance(raw_val, str):
            return {}
        try:
            parsed = json.loads(raw_val)
            return parsed if isinstance(parsed, dict) else {}
        except Exception as exc:
            _log.warning("Gagal parsing JSON metadata di commercial_tax_summary: %s", exc)
            return {}
```
- **Evaluasi Logika & Kontrak:**
  1. **Yang sudah benar:** `_safe_json_dict` (baris 1032–1042) sudah mencatat `_log.warning(...)`, dan baris 752 & 921 (`int(control["saldo_akhir"] * 100)`) terverifikasi menggunakan `Decimal` (bukan `float`).
  2. **Celah Residual:** `accounts_receivable_summary` (baris 745) dan `accounts_payable_summary` (baris 914) masih memanggil `general_ledger(...)` penuh (yang menarik seluruh baris `mutations` akun kontrol ke memori Python tanpa `LIMIT` di baris 417–427) hanya untuk mengambil satu angka `control["saldo_akhir"]`, serta masih ada 1 silent `except Exception: return all_k` di `get_liabilitas_kategori_kode` (baris 1932–1933).

---

#### 21. `S-27`
- **ID & Masalah Awal:** `S-27` — `routes/direct_sales_api.py`: lookup `inv_movements WHERE ref_dokumen = ?` saat void penjualan tunai tidak memfilter `AND branch_id = ?`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/direct_sales_api.py:957-961](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L957-L961)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        # 1. Cascade Void Movements
        movements_to_void = rows(c.execute(
            "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = ? AND status = 'POSTED'",
            (f"POS-{kode}", branch_id)
        ).fetchall())
```
- **Evaluasi Logika & Kontrak:** Query cascade void sudah menyertakan `AND branch_id = ? AND status = 'POSTED'`.

---

#### 22. `S-29`
- **ID & Masalah Awal:** `S-29` — `routes/reports_api.py`: query deteksi `anomali_si_row` tidak memfilter `branch_id`, dan `rep_kaskecil_pdf` memaksa `Content-Disposition: attachment` (melanggar Screen-First Preview `ERP_DOMAIN_CONTRACTS §8.2`).
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/reports_api.py:230-242,514-525,813-835](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L230-L242)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        anomali_si_row = c.execute(
            "SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS total_sen "
            "FROM sales_invoices "
            "WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1 AND (branch_id = ? OR ? = 0)",
            (branch_id, branch_id),
        ).fetchone()
...
@router.get("/api/reports/kaskecil/pdf")
def rep_kaskecil_pdf(
    start_date: str = Query(...),
    end_date: str = Query(...),
    pemegang_id: Optional[str] = None,
    preview: bool = Query(True),
):
    ...
    disp = "inline" if preview else "attachment"
```
- **Evaluasi Logika & Kontrak:** Kedua query `anomali_si_row` (`rep_pajak` & `rep_tax_summary`) sudah memfilter `(branch_id = ? OR ? = 0)` dan `rep_kaskecil_pdf` sudah ber-default `preview=True` (`Content-Disposition: inline`).

---

#### 23. `S-30`
- **ID & Masalah Awal:** `S-30` — `routes/payroll_tax_report_api.py`: menggunakan `datetime.date.today()` (jam OS) serta konversi `float` dan pemotongan `int()` pada ekspor Excel/CSV SPT PPh 21.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/payroll_tax_report_api.py:33-35,57,278-357,465-467,726-728](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/payroll_tax_report_api.py#L33-L35)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def _round_rupiah_int(val: Any) -> int:
    """Bulatkan nominal rupiah ke integer terdekat (ROUND_HALF_UP) tanpa truncation int(float)."""
    return int(Decimal(str(val or 0)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
...
    now = datetime.date.fromisoformat(get_current_date_str()[:10])
```
- **Evaluasi Logika & Kontrak:** `date.today()` telah diganti `get_current_date_str()`, akumulasi dilakukan dalam integer sen lalu dikonversi via `from_sen` (`Decimal`), dan pembulatan rupiah di Excel/CSV menggunakan `_round_rupiah_int` (`ROUND_HALF_UP`).

---

#### 24. `S-32` (Bug Kalender Minggu ke-5 Februari)
- **ID & Masalah Awal:** `S-32` — `payroll/services/owner_payroll_summary_service.py`: pada bulan Februari 28 hari, perhitungan Minggu ke-5 menghasilkan rentang tanggal terbalik `29 - 28 Feb`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/services/owner_payroll_summary_service.py:48-57](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/owner_payroll_summary_service.py#L48-L57)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        weeks_def = [
            (1, 1, 7),
            (2, 8, 14),
            (3, 15, 21),
            (4, 22, 28),
        ]
        if days_in_month >= 29:
            weeks_def.append((5, 29, days_in_month))
```
- **Evaluasi Logika & Kontrak:** Minggu ke-5 hanya ditambahkan jika `days_in_month >= 29`, sehingga Februari non-kabisat memiliki tepat 4 minggu (`1..28`) dan Februari kabisat memiliki minggu ke-5 (`29..29`).

---

#### 25. `S-35`
- **ID & Masalah Awal:** `S-35` — `routes/admin_routes.py` (`export_coa_backup` & `export_saldo_awal`): tidak memfilter `branch_id` pada mutasi jurnal dan saldo awal.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/admin_routes.py:549-610,1050-1073](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L549-L610)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# export_coa_backup (baris 549-572)
        branch_id = get_current_branch_id(c)
        head_branch_id = get_head_branch_id(c)
        ...
            FROM journal_lines jl
            JOIN journal_header jh ON jh.kode = jl.header_kode
            WHERE jh.is_void = 0
              AND jl.branch_id = ?
              AND jh.branch_id = ?

# export_saldo_awal (baris 1054-1065)
        branch_id = get_current_branch_id(c)
        q = (
            "SELECT sa.coa_kode,c.nama,sa.periode,sa.debit,sa.kredit,cat.normal_balance "
            "FROM saldo_awal sa "
            "JOIN coa c ON c.kode=sa.coa_kode "
            "JOIN coa_categories cat ON cat.id=c.category_id "
            "WHERE sa.branch_id=?"
        )
```
- **Evaluasi Logika & Kontrak:** `coa` tetap dibaca secara universal (§4.B), `bank_accounts` difilter `head_branch_id`, sedangkan mutasi `journal_lines` di `export_coa_backup` dan `saldo_awal` di `export_saldo_awal` difilter ke `branch_id` aktif.

---

#### 26. `S-36`
- **ID & Masalah Awal:** `S-36` — `routes/inventory_api.py` (`import_stocktake` & `StocktakeLineBody`): mengonversi `qty_fisik = int(qty_fisik_raw)` yang memotong kuantitas pecahan desimal.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/inventory_api.py:1535-1540,2185-2197](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1535-L1540)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
class StocktakeLineBody(BaseModel):
    inv_item_kode: str
    lot_id: int | None = None
    qty_fisik: Decimal
    keterangan: str | None = None
    location_kode: str | None = None
...
            item_kode = str(item_kode_raw)
            qty_fisik = _quantize_qty(qty_fisik_raw)
```
- **Evaluasi Logika & Kontrak:** `StocktakeLineBody.qty_fisik` sudah bertipe `Decimal` dan `import_stocktake` memproses kuantitas melalui `_quantize_qty` (6 desimal `ROUND_HALF_UP`), selaras dengan kolom `REAL` di DDL `inv_stocktake_lines`.

---

#### 27. `S-39`
- **ID & Masalah Awal:** `S-39` — Penggunaan jam OS lokal (`datetime.now()` / `date.today()`) alih-alih `get_current_date_str()` / `get_current_time_str()` di `routes/settings_api.py`, `routes/fixed_asset_api.py`, `routes/inventory_api.py`, `routes/report_pdf_api.py`, `routes/petty_cash_api.py`, dan `routes/dashboard_api.py`.
- **Status:** `REGRESI / BUG BARU`
- **Lokasi Fisik Aktual:** **[routes/fixed_asset_api.py:1-18,312-315](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L1-L18)** (`NameError` di runtime); 5 berkas lainnya ([routes/settings_api.py:1,445](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L445), [routes/inventory_api.py:1,2129](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L2129), [routes/report_pdf_api.py:23,2227-2228](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2227-L2228), [routes/petty_cash_api.py:1,1055,1681](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1055), [routes/dashboard_api.py:14,59](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/dashboard_api.py#L59)) bersih.
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/fixed_asset_api.py:1-18 (TIDAK ADA import get_current_date_str!)
# [FULL FROZEN FILE] routes/fixed_asset_api.py — Fixed Asset: kategori, aset, jadwal penyusutan
from datetime import date
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Header, Depends
from core.idempotency import ensure_idempotency
from core.auth import get_current_user
from core.db_adapter import db, rows, row
from core.settings import assert_leaf_coa, get_current_branch_id, get_head_branch_id
from core.journal_service import JournalPayload, JournalLine, write_journal
from core.models import AssetCategoryBody, FixedAssetBody
from core.enums import SystemModule
from core.money import from_sen, to_sen
from decimal import Decimal, ROUND_HALF_UP
from core.utils import check_period_lock, iter_chunks, normalize_limit_offset
from core.numbering import generate_kode
from core.audit_service import write_audit

# routes/fixed_asset_api.py:312-315 (del_fixed_asset)
        if lines:
            tanggal_skrg = get_current_date_str()
            check_period_lock(c, tanggal_skrg)
            jp = JournalPayload(tanggal=tanggal_skrg,
```
- **Evaluasi Logika & Kontrak:**
  1. Pada 5 berkas (`settings_api.py`, `inventory_api.py`, `report_pdf_api.py`, `petty_cash_api.py`, `dashboard_api.py`), penggantian ke `get_current_date_str()` / `get_current_time_str()` sudah benar beserta statement `import`-nya.
  2. **REGRESI KRITIS di `routes/fixed_asset_api.py:313`:** Pada `del_fixed_asset`, `date.today().isoformat()` diganti menjadi `get_current_date_str()`, **tetapi `from core.time_helper import get_current_date_str` lupa ditambahkan di bagian atas file**! Akibatnya, setiap pelepasan/disposal aset tetap yang membentuk jurnal pelepasan (`if lines:`) akan langsung crash dengan `NameError: name 'get_current_date_str' is not defined` (HTTP 500).

---

#### 28. `R-02`
- **ID & Masalah Awal:** `R-02` — `routes/dashboard_api.py`: menjalankan 2 query SQL per akun kas/bank di dalam loop `kas_coas`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/dashboard_api.py:120-166](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/dashboard_api.py#L120-L166)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        kas_coa_kodes = [it.get("coa_kode") for it in kas_coas if it.get("coa_kode")]
        kas_mut_map: dict[str, int] = {}
        kas_sa_map: dict[str, int] = {}
        if kas_coa_kodes:
            for chunk in iter_chunks(kas_coa_kodes, 500):
                ph_k = ",".join("?" * len(chunk))
                for mr in rows(c.execute(
                    f"SELECT jl.coa_kode, COALESCE(SUM(jl.debit) - SUM(jl.kredit), 0) AS net "
                    ...
                    f"GROUP BY jl.coa_kode",
                    list(chunk) + list(jh_params) + [branch_id],
                ).fetchall()):
                    kas_mut_map[mr["coa_kode"]] = int(mr["net"] or 0)
```
- **Evaluasi Logika & Kontrak:** Loop N+1 sudah diganti dengan 2 query batch `GROUP BY` per chunk 500 akun.

---

#### 29. `R-03`
- **ID & Masalah Awal:** `R-03` — `routes/project_api.py`: helper `fv()` pada import Excel proyek menggunakan bare `except:` tanpa logging.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/project_api.py:378-384](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_api.py#L378-L384)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    def fv(v, default=0):
        try:
            import decimal
            return int(decimal.Decimal(str(v or 0)))
        except (decimal.InvalidOperation, ValueError, TypeError) as exc:
            _log.warning("Nilai angka invalid pada import proyek (%r): %s", v, exc)
            return default
```
- **Evaluasi Logika & Kontrak:** Bare `except:` telah diganti dengan `(decimal.InvalidOperation, ValueError, TypeError)` dan mencatat `_log.warning(...)`.

---

#### 30. `R-06`
- **ID & Masalah Awal:** `R-06` — `routes/inventory_api.py`: endpoint kategori dan item (`put_category`, `delete_category`, `create_item`, `update_item`, `deactivate_item`) menyimpan integer `user['id']` ke kolom audit, tidak konsisten dengan movement/stocktake yang menyimpan `user['username']`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [routes/inventory_api.py:157,230,260,439,544,641,695-708](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L157)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# put_category (157), create_item (439), update_item (544), deactivate_item (695)
    user_actor = u.get('username') or str(u['id'])
...
    user_kode = u.get('username', 'system')
...
        actor = u.get('username') or str(u['id'])
```
- **Evaluasi Logika & Kontrak:** Seluruh endpoint kategori, lokasi, item, dan lot di `routes/inventory_api.py` kini seragam menyimpan string `username`.

---

#### 31. `R-07`
- **ID & Masalah Awal:** `R-07` — `payroll/routes/payroll_api_router.py`: `post_gaji` dan `put_gaji` memuat dead/misleading code `b.branch_id = getattr(req.state.user, 'branch_id', 0)`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/routes/payroll_api_router.py:670-696](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L670-L696)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.post("/gaji")
def post_gaji(b: GajiBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        def _do_action():
            from core.utils import check_period_lock
            if b.status != 'Draft':
                check_period_lock(c, b.tanggal)
            return gaji_svc.GajiService.post_gaji(c, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)
```
- **Evaluasi Logika & Kontrak:** Baris `b.branch_id = getattr(req.state.user, 'branch_id', 0)` telah dihapus bersih dari `post_gaji` maupun `put_gaji`.

---

#### 32. `R-08`
- **ID & Masalah Awal:** `R-08` — `payroll/services/project_labor_report_service.py`: helper `to_rupiah` mengonversi `Decimal` `from_sen(...)` menjadi `float`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [payroll/services/project_labor_report_service.py:16-17](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/project_labor_report_service.py#L16-L17)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def to_rupiah(sen: int) -> Decimal:
    return from_sen(sen or 0)
```
- **Evaluasi Logika & Kontrak:** `to_rupiah` mengembalikan `Decimal` langsung dari `from_sen(sen or 0)` tanpa konversi ke `float`.

---

#### 33. `R-09`
- **ID & Masalah Awal:** `R-09` — `banking/routes/bank_api_router.py`: puluhan baris dead unreachable code di bawah `raise HTTPException(410, ...)` pada `export_delegate` dan `import_delegate`.
- **Status:** `TERVERIFIKASI`
- **Lokasi Fisik Aktual:** [banking/routes/bank_api_router.py:288-295,374-380](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/routes/bank_api_router.py#L288-L295)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.get("/export-delegate")
def export_delegate(account_id: int, periode: Optional[str] = None,
                    user: dict = Depends(get_current_user)):
    raise HTTPException(
        410,
        "Delegasi COA dari staging bank telah dihentikan. Transaksi bisnis harus "
        "direkonsiliasikan ke jurnal modul asal.",
    )
...
@router.post("/import-delegate")
async def import_delegate(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    raise HTTPException(
        410,
        "Impor COA ke staging bank telah dihentikan. Buat jurnal pada modul yang "
        "berwenang lalu lakukan rekonsiliasi bank.",
    )
```
- **Evaluasi Logika & Kontrak:** Seluruh dead code di bawah `raise HTTPException(410, ...)` pada kedua fungsi telah dihapus bersih.

---

## BAGIAN 3 — VERIFIKASI ULANG ITEM YANG DI-SKIP & TEMUAN AUDIT YANG TERLEWAT DI PLAN

---

### 3.1 Verifikasi Ulang 5 Temuan yang Diklaim *False Positive* & 4 Sub-Klaim Dibantah (§0.B PLAN)

#### 1. `K-19` (`kasbon_service.py` & `kasbon_repo.py`)
- **ID & Masalah Awal:** `K-19` — Klaim `PLAN §0.B.1`: *"Sudah atomik via `KasbonRepository.disburse` (`WHERE status='DRAFT'` + `rowcount != 1 -> 409`, `kasbon_repo.py:80-84`) + `journal_header` PK + `ensure_idempotency`."*
- **Status:** `PARSIAL / MASIH ADA CELAH` *(Double-disburse dokumen yang sama memang terblokir, tetapi masih terdapat celah TOCTOU stale-read `put_kasbon` vs `disburse_kasbon` tanpa `version` guard)*
- **Lokasi Fisik Aktual:** [payroll/services/kasbon_service.py:319-362,365-430](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py#L365-L430), [payroll/repositories/kasbon_repo.py:62-84](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/kasbon_repo.py#L62-L84)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/services/kasbon_service.py:365-413
    @staticmethod
    def disburse_kasbon(c, kode: str, b=None, actor: str = 'system'):
        kb = KasbonRepository.get_by_kode(c, kode)
        ...
        if kb.get('status') != 'DRAFT':
            raise HTTPException(400, "Kasbon sudah cair, tidak bisa dicairkan ulang.")
        KasbonService._assert_no_draft_journal_conflict(c, kode, allow_voided_source=False)
        disburse_tanggal = (b.tanggal if b and b.tanggal else None) or kb['tanggal']
        check_period_lock(c, disburse_tanggal)
        ...
        KasbonRepository.disburse(c, kode, posted_by=actor, ...)
        nom_sen = int(kb['nominal'])
        ...
        write_journal(c, JournalPayload(..., no_dokumen=kode, ..., source_type='kasbon', source_kode=kode, ...))

# payroll/repositories/kasbon_repo.py:80-84
        sql = f"UPDATE kasbon SET {', '.join(updates)} WHERE kode=? AND branch_id=? AND status='DRAFT' AND is_active=1"
        c.execute(sql, tuple(params))
        if c.rowcount != 1:
            from fastapi import HTTPException
            raise HTTPException(409, "Konflik pencairan: status kasbon bukan DRAFT atau sudah dicairkan.")
```
- **Evaluasi Logika & Kontrak:**
  1. **Bagian yang benar aman:** Dua request `disburse_kasbon` paralel atas dokumen yang sama memang ditolak secara atomik oleh `WHERE kode=? AND branch_id=? AND status='DRAFT' AND is_active=1` + `if c.rowcount != 1: raise HTTPException(409, ...)`, ditambah `UNIQUE INDEX idx_jh_source(source_type, source_kode)` pada `journal_header` (`migrations/runner.py:577-579`).
  2. **Lubang TOCTOU `put_kasbon` vs `disburse_kasbon`:** `disburse_kasbon` membaca `kb = KasbonRepository.get_by_kode(c, kode)` di baris 366 **sebelum** transaksi tulis dibuka di `check_period_lock` (baris 380). Jika `put_kasbon` mengubah `nominal` draft kasbon (mis. Rp 100.000 → Rp 500.000) tepat sebelum baris 380, `KasbonRepository.disburse` tetap berhasil (`rowcount == 1` karena tidak memeriksa `AND version = ?`), lalu baris 406 menulis jurnal GL menggunakan `kb['nominal']` lama (Rp 100.000) sementara tabel `kasbon` berstatus `POSTED` dengan nominal Rp 500.000 (Subledger $\neq$ GL).

---

#### 2. `T-07` (`petty_cash_api.py` & `core/journal_service.py`)
- **ID & Masalah Awal:** `T-07` — Klaim `PLAN §0.B.2`: *"`write_journal` sudah memanggil `_check_period_lock` secara fail-closed (`core/journal_service.py:400-401`)."*
- **Status:** `TERVERIFIKASI` *(Benar Aman / False Positive Terkonfirmasi)*
- **Lokasi Fisik Aktual:** [routes/petty_cash_api.py:1730-1737](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1730-L1737), [core/journal_service.py:65-75,396-401](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L396-L401)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# core/journal_service.py:396-401
    ANNUAL_CLOSING_BYPASS = frozenset({
        'annual_closing_j1', 'annual_closing_j2',
        'annual_closing_reversal_j1', 'annual_closing_reversal_j2'
    })
    if payload.source_type not in ANNUAL_CLOSING_BYPASS:
        _check_period_lock(c, payload.tanggal)
```
- **Evaluasi Logika & Kontrak:** `refund_global` selalu memanggil `write_journal(..., source_type='petty_cash_refund', ...)` di dalam transaksi `with db() as c:`. Karena `write_journal` secara wajib menjalankan `_check_period_lock(c, payload.tanggal)` tanpa flag bypass, setiap percobaan refund pada periode terkunci pasti ditolak HTTP 400 dan seluruh transaksi di-rollback.

---

#### 3. `T-09` (`payroll_payment_service.py` & `payroll_payment_router.py`)
- **ID & Masalah Awal:** `T-09` — Klaim `PLAN §0.B.3`: *"`PayrollPaymentLineBody` sudah memvalidasi `nominal > 0` (`payroll_payment_router.py:32-37`)."*
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [payroll/routes/payroll_payment_router.py:32-37](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_payment_router.py#L32-L37), [payroll/services/payroll_payment_service.py:503-505,536-539](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L503-L505), [migrations/runner.py:1758](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1758)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# payroll/routes/payroll_payment_router.py:32-37
    @field_validator('nominal')
    @classmethod
    def positive(cls, value):
        if value <= 0:
            raise ValueError('Nominal harus lebih besar dari nol.')
        return value

# payroll/services/payroll_payment_service.py:536-539
        for idx, line in enumerate(body.lines, 1):
            _, target_kode = _target(line)
            c.execute(f"INSERT INTO payroll_payment_lines(...,nominal,...) VALUES(...,?,?,...)",
                      (kode, idx, target_kode, line.line_id, to_sen(line.nominal), ...))
```
- **Evaluasi Logika & Kontrak:**
  1. **Bagian yang benar aman:** Nilai `nominal <= 0` pada baris individual memang ditolak oleh validator Pydantic `PayrollPaymentLineBody.positive` (HTTP 422), dan tidak ada caller produksi yang memanggil `create_draft` di luar router tersebut.
  2. **Lubang Sub-Sen (`0 < nominal < 0.005`):** Jika klien mengirim multi-baris di mana satu baris bernilai pecahan sub-sen positif seperti `Decimal("0.001")`, validator Pydantic `value <= 0` meloloskannya, namun `to_sen(Decimal("0.001"))` menghasilkan `0` sen. Karena `create_draft` tidak memvalidasi `if to_sen(line.nominal) <= 0:` per baris (berbeda dari `post()` baris 605), `INSERT INTO payroll_payment_lines` menabrak constraint DDL `CHECK(nominal > 0)` (`migrations/runner.py:1758`).

---

#### 4. `T-13` (`core/inventory_valuation.py`)
- **ID & Masalah Awal:** `T-13` — Klaim `PLAN §0.B.4`: *"Lock otoritatif sudah ada di `issue_value:268` & `adjust_location_stock_balance:765` dengan rollback otomatis."*
- **Status:** `TERVERIFIKASI` *(Benar Aman / False Positive Terkonfirmasi)*
- **Lokasi Fisik Aktual:** [core/inventory_valuation.py:271-306,859-879,1221-1285](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L271-L306)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# core/inventory_valuation.py:271 & 299-306 (issue_value)
    c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
    val = get_or_create_valuation(c, item_kode, branch_id)
    ...
    c.execute(
        "UPDATE inv_valuation_balances SET qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
        "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
        (new_qty_float, v1, item_kode, branch_id, cur_ver)
    )
    if c.rowcount == 0:
        raise HTTPException(409, ...)

# core/inventory_valuation.py:859-879 (adjust_location_stock_balance)
    c.lock_transaction_key(f"inventory-stock:{branch_id}:{location_kode}:{item_kode}")
    existing = row(c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?", ...).fetchone())
    ...
    if new_qty < Decimal("0"):
        raise HTTPException(insufficient_status_code, ...)
```
- **Evaluasi Logika & Kontrak:** Seluruh pengurangan saldo valuasi (`issue_value`) dan stok fisik lokasi (`adjust_location_stock_balance`) mengunci `lock_transaction_key`, membaca ulang saldo di dalam lock, memeriksa kecukupan stok (`new_qty < 0`) serta optimistic lock `version = ?`, dan me-rollback seluruh transaksi (termasuk `generate_kode`) jika terjadi konflik.

---

#### 5. `S-14` (`banking/services/statement_service.py`)
- **ID & Masalah Awal:** `S-14` — Klaim `PLAN §0.B.5`: *"Tidak ada lock escalation pada `isolation_level="IMMEDIATE"`; optimistic locking `WHERE version=?` sudah aktif."*
- **Status:** `TERVERIFIKASI` *(Benar Aman / False Positive Terkonfirmasi)*
- **Lokasi Fisik Aktual:** [core/db_adapter.py:131](file:///c:/Users/athia/Documents/00CEPLOK%201/core/db_adapter.py#L131), [banking/services/statement_service.py:19-44](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/services/statement_service.py#L19-L44), [banking/repositories/statement_repo.py:137-144](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/repositories/statement_repo.py#L137-L144)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def update_statement_fields(c, stmt_index_id: str, updates: list, params: list, expected_version: int) -> bool:
    params.extend((stmt_index_id, get_current_branch_id(c), expected_version))
    c.execute(
        f"UPDATE bank_statements SET {', '.join(updates)} "
        "WHERE index_id=? AND branch_id=? AND version=? AND status='STAGING'",
        params,
    )
    return c.rowcount == 1
```
- **Evaluasi Logika & Kontrak:** `update_statement_fields` menegakkan atomic compare-and-swap `WHERE index_id=? AND branch_id=? AND version=? AND status='STAGING'` dengan pengecekan `c.rowcount == 1` (`OptimisticLockConflict` → HTTP 409).

---

#### 6. Sub-Klaim Dibantah #1: `K-23` Bagian `line_loc` Stocktake
- **ID & Masalah Awal:** Sub-klaim `K-23` — Klaim `PLAN §0.B.6`: *"`K-23` bagian `line_loc` stocktake sudah diblokir HTTP 400 di `inventory_api.py:1534-1542`."*
- **Status:** `TERVERIFIKASI` *(Benar Aman / Sub-Klaim Terkonfirmasi)*
- **Lokasi Fisik Aktual:** [routes/inventory_api.py:1543-1551,1616,1699,1768,2017,2248](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1543-L1551)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def _resolve_stocktake_line_location(line_loc: str | None, header_loc: str) -> str:
    clean_line = (line_loc or "").strip()
    clean_header = (header_loc or "").strip()
    if clean_line and clean_line != clean_header:
        raise HTTPException(
            status_code=400,
            detail="Lokasi gudang baris harus sama dengan lokasi gudang header stock opname.",
        )
    return clean_header
```
- **Evaluasi Logika & Kontrak:** `_resolve_stocktake_line_location` dipanggil pada seluruh jalur (`create_stocktake:1616`, `update_stocktake:1699`, `_post_stocktake_core:1768`, `void_stocktake:2017`), dan `import_stocktake:2248` menyuntikkan `location_kode` header secara langsung. Tidak ada jalur yang mengizinkan `line_loc != location_kode`.

---

#### 7. Sub-Klaim Dibantah #2: `T-41` Validasi Negatif RAB (`rab/models.py` & `rab/services.py`)
- **ID & Masalah Awal:** Sub-klaim `T-41` — Klaim `PLAN §0.B.6`: *"`T-41` validasi negatif RAB sudah ada di `rab/models.py:36-266`."*
- **Status:** `PARSIAL / MASIH ADA CELAH`
- **Lokasi Fisik Aktual:** [rab/models.py:36-41,163-175,208-220,230-242,256-266](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/models.py#L256-L266), [rab/services.py:142-166](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py#L142-L166)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# rab/models.py:256-266
class ImportAHSRequest(BaseModel):
    ahs_master_id: int
    harga_per_komponen: Dict[str, int]

    @field_validator('harga_per_komponen')
    @classmethod
    def validate_harga_komponen(cls, v):
        for k, val in v.items():
            if val < 0:
                raise ValueError(f"Harga komponen '{k}' tidak boleh bernilai negatif")
        return v

# rab/services.py:142-156 (import_ahs_to_item)
def import_ahs_to_item(conn, item_kode: str, ahs_master_id: int, harga_per_komponen: dict, created_by: int, branch_id: int) -> dict:
    ...
    ahs_komps = repo.get_ahs_komponen(conn, ahs_master_id)
    for k in ahs_komps:
        harga = harga_per_komponen.get(k['uraian'], 0)
        harga = int(harga)
        total = hitung_total_komponen(k['koefisien'], harga)
```
- **Evaluasi Logika & Kontrak:**
  1. **Bagian yang benar aman:** Seluruh model Pydantic di `rab/models.py` (`AHSKomponenCreate`, `KomponenCreate`, `ItemCreate`, `ItemUpdate`, `ImportAHSRequest`) memang sudah memvalidasi `koefisien >= 0`, `volume >= 0`, `harga_satuan >= 0`, dan `harga_per_komponen >= 0`.
  2. **Lubang pada Layer Service (`import_ahs_to_item`):** Fungsi `import_ahs_to_item` di `rab/services.py:142-156` tidak memvalidasi `k['koefisien'] >= 0` saat menyalin komponen dari tabel `rab_ahs_komponen` (yang tidak memiliki constraint `CHECK (koefisien >= 0)` di `migrations/runner.py:1962`), dan tidak memvalidasi `harga >= 0` di tingkat service.

---

#### 8. Sub-Klaim Dibantah #3: `S-26` Klaim `float(...)` di `gl_engine/reports.py:749`
- **ID & Masalah Awal:** Sub-klaim `S-26` — Klaim `PLAN §0.B.6`: *"`gl_engine/reports.py:749` memakai `Decimal` (bukan `float`)."*
- **Status:** `TERVERIFIKASI` *(Benar Aman / Sub-Klaim Terkonfirmasi)*
- **Lokasi Fisik Aktual:** [gl_engine/reports.py:459,745-753,914-922](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py#L745-L753)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# gl_engine/reports.py:459 (general_ledger)
        "saldo_akhir": from_sen(running_sen),

# gl_engine/reports.py:745-753 (accounts_receivable_summary)
    control = general_ledger(
        c,
        coa_kode=control_coa_kode,
        start_date=start_date,
        end_date=end_date,
        branch_id=branch_id,
    )
    control_sen = int(control["saldo_akhir"] * 100)
```
- **Evaluasi Logika & Kontrak:** `from_sen(running_sen)` mengembalikan `Decimal`, sehingga `int(control["saldo_akhir"] * 100)` murni perkalian `Decimal * int` tanpa `float`.

---

#### 9. Sub-Klaim Dibantah #4: `S-28` Filter `branch_id` pada `cost_centers`
- **ID & Masalah Awal:** Sub-klaim `S-28` — Klaim `PLAN §0.B.6`: *"`cost_centers` adalah master HQ sehingga tidak boleh difilter `branch_id = current_branch_id`."*
- **Status:** `TERVERIFIKASI` *(Benar Aman / Sub-Klaim Terkonfirmasi)*
- **Lokasi Fisik Aktual:** [routes/project_api.py:55,238,276,297,388](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_api.py#L55), [routes/settings_api.py:711,727](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L711), [routes/contractor_billing_api.py:797-802](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L797-L802)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# routes/project_api.py:55
        current_branch = assert_head_branch(c, "Proyek")

# routes/settings_api.py:710-713 (post_setup_node)
        master_tables = [
            "coa", "coa_categories", "coa_format", "cost_centers", 
            "inv_categories", "tax_rates", "rab_fase_master", "rab_satuan"
        ]
```
- **Evaluasi Logika & Kontrak:** `cost_centers` dibuat eksklusif di Kantor Pusat (`branch_id = head_branch_id`). Memasang filter `WHERE cost_centers.branch_id = current_branch_id` di `contractor_billing_api.py` justru akan mematikan pembuatan termin proyek di seluruh cabang.

---

### 3.2 Verifikasi 9 Temuan Audit yang Tidak Muncul pada Target Wave di `PLAN`

#### 1. `K-01` (Single Foundation Schema vs Auto-Migration)
- **ID & Masalah Awal:** `K-01` — Arsitektur *Single Foundation* tanpa mesin auto-migration (`core/db_adapter.py:78-124`, `migrations/runner.py:7-9`).
- **Status:** `TERVERIFIKASI` *(Dipertahankan Sesuai Keputusan Owner & `ERP_DOMAIN_CONTRACTS §1.1`)*
- **Lokasi Fisik Aktual:** [core/db_adapter.py:88-124](file:///c:/Users/athia/Documents/00CEPLOK%201/core/db_adapter.py#L88-L124), [migrations/runner.py:7-11](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L7-L11)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    if defects:
        raise RuntimeError(
            f"Database tidak kompatibel dengan DBV-{SCHEMA_VERSION_INT}: "
            + "; ".join(defects)
            + ". Tidak ada auto-migration. Gunakan salinan/backup dan proses migrasi terkontrol."
        )
```
- **Evaluasi Logika & Kontrak:** Sesuai keputusan eksplisit owner (`PLAN §0.D`) dan kontrak `ERP_DOMAIN_CONTRACTS §1.1` (*Single Foundation Schema*).

---

#### 2. `T-01` (SQLite Single-Writer Lock Contention)
- **ID & Masalah Awal:** `T-01` — `core/db_adapter.py:131-136`: keterbatasan model single-writer SQLite pada `isolation_level="IMMEDIATE"` + `busy_timeout = 30000`.
- **Status:** `TERVERIFIKASI` *(Dimitigasi lewat konfigurasi WAL + `busy_timeout=30000` + Wave 3 `T-32`/`S-33`/`S-34`)*
- **Lokasi Fisik Aktual:** [core/db_adapter.py:131-136](file:///c:/Users/athia/Documents/00CEPLOK%201/core/db_adapter.py#L131-L136)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
                conn = _driver.connect(active_path, isolation_level="IMMEDIATE", timeout=30.0)
                _apply_sqlcipher_key(conn)
                conn.row_factory = None
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA busy_timeout = 30000")
                conn.execute("PRAGMA foreign_keys = ON")
```
- **Evaluasi Logika & Kontrak:** Konfigurasi koneksi SQLite sudah optimal (`WAL`, `busy_timeout = 30000`, `foreign_keys = ON`), dilengkapi dukungan dual-adapter PostgreSQL di `core/db_adapter.py:293-381`.

---

#### 3. `T-02` (`LIKE 'Pemotongan DP Termin Kontraktor%'` pada 4 Berkas)
- **ID & Masalah Awal:** `T-02` — Pencocokan teks `LIKE 'Pemotongan DP Termin Kontraktor%'` pada kolom `keterangan` di `routes/sales_api.py`, `routes/contractor_billing_api.py`, `routes/period_routes.py`, dan `core/journal_service.py`.
- **Status:** `TIDAK DITEMUKAN (MASIH TERBUKA DI LUAR PLAN)`
- **Lokasi Fisik Aktual:** [core/journal_service.py:695-699](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L695-L699), [routes/sales_api.py:275,383,425,537,1860](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L275), [routes/contractor_billing_api.py:293,1859,2231,2416,2477,2490](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L293), [routes/period_routes.py:474,532](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py#L474)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# core/journal_service.py:695-699 (pola yang sama muncul di 14 klausa SQL lintas 4 file)
        "AND NOT ("
        "  COALESCE(l.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
        "  OR (COALESCE(h.anchor_1, '') = 'DP' "
        "      AND COALESCE(l.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
        ")"
```
- **Evaluasi Logika & Kontrak:** Meskipun data baru sudah memakai marker struktural `COALESCE(link_02, '') = 'KWITANSI_DP_AMORTIZATION'`, klausa fallback `OR (... AND COALESCE(keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')` masih aktif di 14 lokasi pada 4 berkas tersebut.

---

#### 4. `T-08` (Payroll Orchestrator — Negative `bruto_pph_sen` Tanpa Guard)
- **ID & Masalah Awal:** `T-08` — `payroll/domain/payroll_orchestrator.py`: `calculate_all` tidak memvalidasi `bruto_pph_sen >= 0` dan `bruto_bpjs_sen >= 0`.
- **Status:** `TIDAK DITEMUKAN (MASIH TERBUKA DI LUAR PLAN)`
- **Lokasi Fisik Aktual:** [payroll/domain/payroll_orchestrator.py:53-54,89-105,135-152](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/payroll_orchestrator.py#L53-L54)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
    bruto_bpjs_sen: int = 0,
    bruto_pph_sen: int = 0,
    ...
    final_bruto_pph_sen = bruto_pph_sen + premi_er_pph_sen
```
- **Evaluasi Logika & Kontrak:** Masih belum memiliki guard `if bruto_bpjs_sen < 0 or bruto_pph_sen < 0: raise ValueError(...)` di `calculate_all`.

---

#### 5. `T-12` (Inventory Ghost Movement — Unvalidated `total_line >= 0`)
- **ID & Masalah Awal:** `T-12` — `core/inventory_valuation.py`: jalur Ghost Movement (`else:` saat pembelian langsung ke `cost_center` proyek) melakukan `INSERT INTO inv_movement_lines` tanpa memvalidasi `total_line >= 0` / `harga_satuan >= 0`.
- **Status:** `TIDAK DITEMUKAN (MASIH TERBUKA DI LUAR PLAN)`
- **Lokasi Fisik Aktual:** [core/inventory_valuation.py:1030-1045,1116-1191](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L1116-L1191)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
        else:
            # 10. GHOST MOVEMENT: IN lalu OUT ke Proyek (Fisik keluar, tanpa jurnal atau valuator)
            no_mv_in = generate_kode(c, "inv_movement", transaction_date=tanggal)
            ...
            c.execute(
                """INSERT INTO inv_movement_lines
                       (header_kode, id, inv_item_kode, lot_id,
                        qty, harga_satuan, total, keterangan, branch_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                (no_mv_in, line_id, item["kode"], lot_id,
                 qty_in, harga_satuan, total_line, branch_id)
            )
```
- **Evaluasi Logika & Kontrak:** Berbeda dengan cabang non-proyek yang memanggil `apply_receipt -> receive_value` (yang menolak `v_in < 0` di baris 212), cabang Ghost Movement masih belum memeriksa `if int(total_line) < 0: raise HTTPException(400, ...)`.

---

#### 6. `T-14` (`inventory_stock_value_rows` Tanpa `LIMIT`)
- **ID & Masalah Awal:** `T-14` — `core/inventory_valuation.py` (`inventory_stock_value_rows`): mengambil seluruh item aktif via `fetchall()` tanpa `LIMIT`.
- **Status:** `TIDAK DITEMUKAN (MASIH TERBUKA DI LUAR PLAN)`
- **Lokasi Fisik Aktual:** [core/inventory_valuation.py:608-633](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L608-L633)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def inventory_stock_value_rows(c, branch_id: int, location_kode: Optional[str] = None) -> List[Dict[str, Any]]:
    ...
           WHERE i.is_active = 1
           GROUP BY i.kode, i.nama, i.satuan, i.category_kode,
                    v.qty_on_hand, v.inventory_value_sen
           ORDER BY i.category_kode, i.kode
    """, params).fetchall())
```
- **Evaluasi Logika & Kontrak:** Masih belum memiliki parameter atau klausa `LIMIT`/`OFFSET`.

---

#### 7. `T-19` (`routes/purchase_order_api.py` Tanpa `lock_transaction_key` / Status Guard)
- **ID & Masalah Awal:** `T-19` — `routes/purchase_order_api.py`: `create`, `update`, `delete`, `post`, dan `void` PO tidak menggunakan `begin_write()` / `lock_transaction_key()` maupun guard `WHERE ... AND status=...` + `rowcount == 1`.
- **Status:** `TIDAK DITEMUKAN (MASIH TERBUKA DI LUAR PLAN)`
- **Lokasi Fisik Aktual:** [routes/purchase_order_api.py:82-295](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_order_api.py#L255-L295)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
# post_purchase_order (255-276) & void_purchase_order (278-294)
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        ...
        c.execute("UPDATE purchase_orders SET status='OUTSTANDING' WHERE kode=? AND branch_id=?", (kode, branch_id))
...
        c.execute("UPDATE purchase_orders SET status='VOID' WHERE kode=? AND branch_id=?", (kode, branch_id))
```
- **Evaluasi Logika & Kontrak:** Seluruh operasi tulis di `routes/purchase_order_api.py` belum disentuh (tidak ada `c.lock_transaction_key(f"po:{kode}")` dan tidak ada `AND status='DRAFT'` + `if c.rowcount != 1: raise HTTPException(409, ...)`).

---

#### 8. `T-30` (`routes/transactions_api.py` — Missing `lock_transaction_key` pada `del_transaction`)
- **ID & Masalah Awal:** `T-30` — `routes/transactions_api.py`: `del_transaction` tidak memanggil `lock_transaction_key` sebelum membaca `journal_header`, dan `post_transaction` tidak memanggil `begin_write()`.
- **Status:** `TIDAK DITEMUKAN (MASIH TERBUKA DI LUAR PLAN)` *(dengan mitigasi atomic guard di `void_journal`)*
- **Lokasi Fisik Aktual:** [routes/transactions_api.py:334-404](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py#L377-L404), [core/journal_service.py:250-257](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L250-L257)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
@router.delete("/api/transactions/{id}")
def del_transaction(id: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") or user.get("user_id") or "system"
    with db() as c:
        branch_id = get_current_branch_id(c)
        h = row(c.execute(
            "SELECT kode, modul, is_void, tanggal, source_type, source_kode FROM journal_header WHERE kode=? AND branch_id=?",
            (id, branch_id),
        ).fetchone())
        ...
        void_journal(c, h['kode'], reason='Hapus manual', void_by=actor)
```
- **Evaluasi Logika & Kontrak:** `routes/transactions_api.py` belum menambahkan `c.lock_transaction_key(f"journal:{id}")` sebelum `SELECT` di `del_transaction` (meskipun duplikasi reversal jurnal tetap tertahan oleh `UPDATE journal_header SET is_void=1 WHERE kode=? AND is_void=0` + `if c.rowcount != 1: raise HTTPException(409, ...)` di `core/journal_service.py:250-257`).

---

#### 9. `R-04` (`get_or_create_valuation` Race Condition)
- **ID & Masalah Awal:** `R-04` — `core/inventory_valuation.py` (`get_or_create_valuation`): melakukan `SELECT` lalu `INSERT INTO inv_valuation_balances` tanpa `ON CONFLICT DO NOTHING`.
- **Status:** `TIDAK DITEMUKAN (MASIH TERBUKA DI LUAR PLAN)`
- **Lokasi Fisik Aktual:** [core/inventory_valuation.py:138-161,429](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L138-L161)
- **Bukti Kode Verbatim (Aktual di Disk):**
```python
def get_or_create_valuation(c, item_kode: str, branch_id: int) -> dict:
    rec = row(c.execute(
        "SELECT inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version "
        "FROM inv_valuation_balances WHERE inv_item_kode = ? AND branch_id = ?",
        (item_kode, branch_id)
    ).fetchone())
    if not rec:
        c.execute(
            "INSERT INTO inv_valuation_balances "
            "(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version) "
            "VALUES (?, ?, 0, 0, 1)",
            (item_kode, branch_id)
        )
```
- **Evaluasi Logika & Kontrak:** Masih belum menggunakan `INSERT ... ON CONFLICT(inv_item_kode, branch_id) DO NOTHING`, dan `apply_stocktake` (baris 429) masih memanggil `get_or_create_valuation` sebelum mengambil lock.

---

## BAGIAN 4 — REKAPITULASI EKSEKUTIF

### 4.1 Tabel Rekapitulasi Hitungan Nyata (120 ID Unik Audit + 135 Sub-Pemeriksaan Wave/Bagian)

#### A. Rekapitulasi Berdasarkan 120 ID Unik (`AUDIT_PRODUCTION_READINESS_2026-11-21.md`)

| Kategori Status Counter-Audit | Jumlah ID Unik | Persentase | Daftar ID Unik |
|---|---:|---:|---|
| **`TERVERIFIKASI`** *(Termasuk 2 Keputusan Owner `K-01`, `K-11` & 3 False Positive Terkonfirmasi `T-07`, `T-13`, `S-14`)* | **76** | **63,3%** | `K-01`, `K-08`, `K-10`, `K-11`, `K-12`, `K-13`, `K-15`, `K-16`, `K-17`, `K-24`, `K-27`, `T-01`, `T-04`, `T-05`, `T-07`, `T-11`, `T-13`, `T-16`, `T-17`, `T-18`, `T-20`, `T-23`, `T-25`, `T-26`, `T-27`, `T-28`, `T-31`, `T-33`, `T-36`, `T-37`, `T-38`, `T-39`, `T-40`, `T-42`, `T-44`, `S-01`, `S-02`, `S-03`, `S-04`, `S-05`, `S-06`, `S-07`, `S-08`, `S-09`, `S-10`, `S-11`, `S-12`, `S-13`, `S-14`, `S-15`, `S-16`, `S-17`, `S-18`, `S-20`, `S-21`, `S-22`, `S-23`, `S-24`, `S-27`, `S-29`, `S-30`, `S-31`, `S-32`, `S-33`, `S-34`, `S-35`, `S-36`, `S-38`, `R-01`, `R-02`, `R-03`, `R-05`, `R-06`, `R-07`, `R-08`, `R-09` |
| **`PARSIAL / MASIH ADA CELAH`** | **32** | **26,7%** | `K-04`, `K-05`, `K-06`, `K-07`, `K-09`, `K-14`, `K-18`, `K-19`, `K-20`, `K-21`, `K-22`, `K-23`, `K-25`, `K-26`, `K-28`, `T-03`, `T-06`, `T-09`, `T-10`, `T-21`, `T-22`, `T-24`, `T-29`, `T-32`, `T-34`, `T-35`, `T-41`, `T-43`, `S-25`, `S-26`, `S-28`, `S-37` |
| **`TIDAK DITEMUKAN (KLAIM PALSU DI PLAN / MASIH TERBUKA DI LUAR PLAN)`** | **9** | **7,5%** | **Klaim Palsu di Wave 1C (2 ID):** `K-02`, `K-03`<br>**Terlewat dari Target Wave di PLAN (7 ID):** `T-02`, `T-08`, `T-12`, `T-14`, `T-19`, `T-30`, `R-04` |
| **`REGRESI / BUG BARU`** | **3** | **2,5%** | `S-19` (`routes/tax_api.py:474` `NameError: name 'b' is not defined`), `S-39` (`routes/fixed_asset_api.py:313` `NameError: name 'get_current_date_str' is not defined`), `T-15` (`core/inventory_valuation.py:727,805,829` bug `closing_balance = 0.0` pada `location_kode` + `offset > 0`) |
| **TOTAL ID UNIK AUDIT** | **120** | **100,0%** | *(Catatan: `76 + 32 + 9 + 3 = 120` ID unik)* |

#### B. Rekapitulasi Per Wave & Bagian (Seluruh 135 Sub-Pemeriksaan)

| Wave / Bagian | Total Sub-Item Diperiksa | `TERVERIFIKASI` | `PARSIAL / MASIH ADA CELAH` | `TIDAK DITEMUKAN (KLAIM PALSU / MASIH TERBUKA)` | `REGRESI / BUG BARU` |
|---|---:|---:|---:|---:|---:|
| **Wave 1A** (§2.1) | 6 | 4 (`K-24`, `T-38`, `T-43` crash, `K-27`) | 2 (`K-25`, `K-26`) | 0 | 0 |
| **Wave 1B** (§2.2) | 11 | 10 (`K-12`, `K-13`, `K-15`, `K-16`, `K-17`, `T-25`, `T-26`, `T-39`, `R-05`, `K-11`) | 1 (`S-37`) | 0 | 0 |
| **Wave 1C** (§2.3) | 18 | 1 (`K-08`) | 15 (`K-04`, `K-05`, `K-06`, `K-07`, `K-09`, `K-14`, `K-18`, `K-20`, `K-21`, `K-22`, `K-23`, `K-28`, `T-03`, `T-10`, `S-28`) | 2 (`K-02`, `K-03`) | 0 |
| **Wave 2** (§2.4) | 15 | 11 (`K-10`, `T-05`, `T-16`, `T-17`, `T-18`, `T-23`, `T-27`, `T-37`, `T-40`, `T-42`, `T-44`) | 4 (`T-21`, `T-22`, `T-24`, `T-29`) | 0 | 0 |
| **Wave 3** (§2.5) | 34 | 27 | 6 (`T-35` chunk, `T-43` cap, `T-32`, `T-06`, `T-34`, `T-35` N+1) | 0 | 1 (`T-15`) |
| **Wave 4** (§2.6) | 33 | 29 | 2 (`S-25`, `S-26`) | 0 | 2 (`S-19`, `S-39`) |
| **Bagian 3.1 — Skip / Sub-Klaim** (§3.1) | 9 | 6 (`T-07`, `T-13`, `S-14`, Sub `K-23`, Sub `S-26`, Sub `S-28`) | 3 (`K-19`, `T-09`, Sub `T-41`) | 0 | 0 |
| **Bagian 3.2 — Terlewat di PLAN** (§3.2) | 9 | 2 (`K-01`, `T-01`) | 0 | 7 (`T-02`, `T-08`, `T-12`, `T-14`, `T-19`, `T-30`, `R-04`) | 0 |
| **TOTAL SUB-PEMERIKSAAN** | **135** | **90** | **33** | **9** | **3** |

---

### 4.2 Daftar Prioritas Temuan Terbuka untuk Ditindaklanjuti

#### Prioritas 0 — Regresi / Live Crash HTTP 500 Baru & Klaim Palsu Kritis (Wajib Segera Diperbaiki)
1. **`S-19` (`REGRESI / BUG BARU` — Crash `NameError` 100% pada `DELETE /api/tax/rates/{id}`):**
   - Lokasi: [routes/tax_api.py:468-476](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L468-L476) (`delete_tax_rate`).
   - Masalah: Menggunakan `b.kode` padahal fungsi hanya menerima `(id: int, user: dict)`. Baca `old_data` berdasarkan `id` terlebih dahulu seperti pada `reactivate_tax_rate` (baris 513–520).
2. **`S-39` / `K-22` (`REGRESI / BUG BARU` — Crash `NameError` 100% pada `DELETE /api/fixed-assets/{asset_id}`):**
   - Lokasi: [routes/fixed_asset_api.py:1-18,313](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L313) (`del_fixed_asset`).
   - Masalah: Memanggil `get_current_date_str()` di baris 313 tanpa mengimpor `from core.time_helper import get_current_date_str` di header berkas.
3. **`K-25` (`PARSIAL` — Crash HTTP 500 `DocumentRenderError` saat Cetak PDF RAB Berstatus `APPROVED`):**
   - Lokasi: [routes/report_pdf_api.py:1340,1387](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1340).
   - Masalah: `_rab_estimate_context` mengirim `"status": "APPROVED"` ke `render_business_document` yang hanya menerima `{"DRAFT", "POSTED", "VOID"}` (`core/pdf_generator.py:18`). Petakan `'APPROVED' -> 'POSTED'`, dan tambahkan `except HTTPException: raise` pada `preview_rab_estimate` (`T-29`).
4. **`K-02` & `K-03` (`TIDAK DITEMUKAN / KLAIM PALSU` — Bypass Zero-Sum Saldo Awal):**
   - Lokasi: [routes/saldo_awal_api.py:113-171](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L113-L171).
   - Masalah: Jalur single-row `POST /api/saldo-awal` (`SaldoAwalBody`) dan `DELETE /api/saldo-awal/{coa_kode}/{periode}` masih mengubah satu akun tanpa memverifikasi keseimbangan `SUM(debit) == SUM(kredit)` tabel `saldo_awal`, tanpa `lock_transaction_key`, tanpa `Depends(get_current_user)`, dan tanpa `write_audit`.
5. **`K-07` (`PARSIAL` — Ketidakcocokan Lock Key `pertanggungjawaban` vs `refund_global`):**
   - Lokasi: [routes/petty_cash_api.py:1284-1285,1644-1645](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1284-L1285).
   - Masalah: `pertanggungjawaban` mengunci `petty-cash-settlement:{branch_id}:{kode}` sedangkan `refund_global` mengunci `petty-cash-settlement:{branch_id}:EMP:{kode}` / `WRK:{kode}`. Seragamkan format lock key dan tambahkan lock pada `del_petty_cash` / `cascade_void_petty_cash`.
6. **`K-23` (`PARSIAL` — `void_project_material_return` & `void_stocktake` Belum Mengunci `lock_transaction_key`):**
   - Lokasi: [routes/inventory_return_api.py:331-410](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_return_api.py#L331-L410) dan [routes/inventory_api.py:1961-2054](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1961-L2054).
   - Masalah: Tambahkan `c.lock_transaction_key(f"inv-movement:{mv_kode}")` dan `WHERE kode=? AND branch_id=? AND status='POSTED'` + `if c.rowcount != 1: raise HTTPException(409, ...)` pada `void_project_material_return`, serta `c.lock_transaction_key(f"inv-stocktake:{kode}")` pada `void_stocktake`.
7. **`T-35` (`PARSIAL` — `iter_chunks(..., 500)` Mengikat 1.002 Parameter pada `UNION ALL`):**
   - Lokasi: [routes/contractor_billing_api.py:2464-2495](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2464-L2495).
   - Masalah: Turunkan ukuran chunk `iter_chunks(kw_kodes, 250)` pada query `settlement_counts` karena `*chunk` dipakai 2 kali dalam 1 statement SQL.
8. **`T-15` (`REGRESI / BUG BARU` — `closing_balance = 0.0` pada `inventory_stock_card`):**
   - Lokasi: [core/inventory_valuation.py:727,795-834](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L795-L834).
   - Masalah: Pastikan `running_qty = opening_qty` dieksekusi meskipun tidak ada mutasi pada rentang `[from_date, to_date]` saat `location_kode is not None` dan `offset > 0`.

#### Prioritas 1 — Celah Concurrency, Validasi Input, & Akuntansi Residual
9. **`K-04` & `K-18`:** Bersihkan key legacy `saldo_awal_locked:{branch_id}` saat `lock_saldo_awal` per-periode dijalankan; tolak nilai `debit < 0` atau `kredit < 0` dan jangan memotong desimal di `fv()` pada `import_saldo_awal` ([routes/admin_routes.py:63-68,986-987](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L986-L987)).
10. **`K-05`, `K-06`, `T-03`:** Tambahkan guard `if potongan_pph_sen >= nominal_total_sen: raise HTTPException(400, ...)` di `_post_dp_core` (`routes/customer_dp_api.py:736-758`); kunci `sales_invoices` target & cek kecocokan customer di `_apply_dp_core` (`:933-944`); tambahkan `AND status=...` + `rowcount == 1` pada `UPDATE` di `_post_dp_core`, `_void_dp_core`, `_resolve_dp_core`, dan cek `anchor_1 == 'DP'` saat hapus DRAFT di `void_down_payment`.
11. **`K-09`, `T-10`, `K-20`, `K-14`:** Urutkan (`sorted(...)`) target lock payroll di `create_draft` & `post` (`payroll_payment_service.py:510,588`); tambahkan lock untuk `_generate_draft_gaji_mingguan_kode` (`gaji_mingguan_service.py:33-50`) dan lock global bulanan `kwt_draft_seq:{yymm}` di `create_contractor_billing` (`contractor_billing_api.py:1156`).
12. **`T-22`, `T-24`, `S-28`, `S-37`:** Filter `AND poh.status = 'POSTED'` di `material_procurement_report_api.py:197`; kurangi `posted_months` saat regenerasi jadwal `generate_schedule` di `fixed_asset_api.py:424`; tambahkan `ge=0` pada `dp_custom_percent`, `retention_persen`, `ppn_tarif_bp` di `contractor_billing_api.py:72-79,2679`; dan panggil `remove_upload_file_if_exists` saat ganti foto KTP di `employee_repo.py`/`worker_repo.py`/`member_repo.py`.
13. **7 Item Audit Awal yang Belum Masuk Wave PLAN (`T-02`, `T-08`, `T-12`, `T-14`, `T-19`, `T-30`, `R-04`):** Jadwalkan gelombang penutupan khusus untuk guard `bruto_pph_sen >= 0` (`T-08`), guard `total_line >= 0` Ghost Movement (`T-12`), `lock_transaction_key` & status guard di `purchase_order_api.py` (`T-19`) serta `transactions_api.py` (`T-30`), `ON CONFLICT DO NOTHING` di `get_or_create_valuation` (`R-04`), dan `LIMIT` pada `inventory_stock_value_rows` (`T-14`).


---

## BAGIAN 5 — MAP DETAIL PERBAIKAN KODE VERBATIM (URUT DARI PALING SULIT KE PALING MUDAH) & SPESIFIKASI PEROMBAKAN DDL `DBV-88` (GUARDRAIL KETAT GEMINI FLASH)

---

### 5.1 PROTOKOL EKSEKUSI & GUARDRAIL MUTLAK UNTUK GEMINI FLASH (ANTI-ASUMSI & ANTI-KLAIM SEPIHAK)

Setiap agen eksekutor (khususnya **Gemini Flash**) yang mengeksekusi peta perbaikan ini **WAJIB TUNDUK TANPA PENGECUALIAN** pada 6 aturan operasional berikut:

1. **LARANGAN MUTLAK ASUMSI, IMPROVISASI, & METODE CACING:**
   - Gemini Flash **DILARANG** mengarang nama kolom, mengarang fungsi helper, mengubah nama key JSON respons API, atau membuat filter negatif "tambal sulam" (*metode cacing*) untuk menyembunyikan keterbatasan DDL.
   - Gemini Flash hanya boleh mengubah baris pada berkas dan rentang baris yang dideklarasikan di setiap Sub-Task menggunakan blok `KODE LAMA (TARGET VERBATIM)` dan `KODE BARU (REPLACEMENT VERBATIM)` di bawah ini.
2. **PEMISAHAN TEGAS KEBUTUHAN UPDATE DBV (`TRACK B — DBV-88`) vs PERBAIKAN KODE APLIKASI (`TRACK A — DBV-87`):**
   - Seluruh keterbatasan struktur tabel/kolom/constraint/indeks DDL fisik pada `migrations/runner.py` telah dipisahkan di **§5.2 (TRACK B — Spesifikasi Perombakan DDL `DBV-88`)**.
   - Selama berada di `DBV-87`, Gemini Flash **DILARANG** menyentuh `migrations/runner.py` secara diam-diam dan wajib bekerja lurus pada **§5.3 (TRACK A — Peta Perbaikan Kode Aplikasi Verbatim)**.
3. **ATURAN PEMECAHAN TASK SULIT (ANTI-BIAS & ANTI-LUPA KONTEKS):**
   - Task yang masif dan sulit (**TIER 1** dan **TIER 2**) **SUDAH DIPECAH** menjadi Sub-Task atomik (`Sub-Task 1.1A`, `1.1B`, `1.1C`, `1.1D`, dst.).
   - **DILARANG KERAS** menggabungkan atau mengerjakan beberapa Sub-Task sulit sekaligus dalam satu langkah edit! Setiap Sub-Task membawa blok konteks kontrak PSAK/ERP tersendiri agar Gemini Flash tidak kehilangan konteks bisnis saat mengeksekusi pecahan tersebut.
4. **ATURAN PENGERJAAN TASK MUDAH:**
   - Task kategori mudah (**TIER 4** dan **TIER 5**) boleh dikerjakan dalam satu giliran per kelompok berkas, namun wajib mematuhi guardrail bukti verbatim yang sama ketatnya (nol ruang asumsi, nol halusinasi, nol *overengineering*).
5. **PROTOKOL PEMBUKTIAN VERBATIM WAJIB PER 1 BAGIAN (NO MEMORY / NO CLAIM):**
   - Setiap kali **1 Sub-Task** selesai diedit, Gemini Flash **WAJIB**:
     1. Memanggil `read_file` langsung dari disk pada berkas dan rentang baris yang baru saja diubah.
     2. Menuliskan **Laporan Pembuktian Verbatim** yang menampilkan kutipan kode aktual hasil pembacaan disk saat itu juga (**BUKAN** dari ingatan/memori, **BUKAN** dari dokumentasi/rencana, **BUKAN** dari artifact lama, dan **BUKAN** dari pencarian sebelumnya).
     3. Menandai Sub-Task tersebut `[x] SELESAI — TERBUKTI VERBATIM DARI DISK`.
     4. Baru diizinkan melangkah ke Sub-Task berikutnya.
6. **PENEGAKAN HUKUM AKUNTANSI PSAK & KONTRAK ERP (`ERP_DOMAIN_CONTRACTS.md`):**
   - Setiap jurnal dan saldo awal wajib memenuhi $\sum \text{Debet} == \sum \text{Kredit}$ (*Zero-Sum Invariant*).
   - Seluruh nilai moneter di database wajib `INTEGER` satuan sen (`to_sen` / `from_sen` via `Decimal` + `ROUND_HALF_UP`, nol `float`).
   - Urutan concurrency wajib: `c.lock_transaction_key(...)` **SEBELUM** membaca status/saldo (`SELECT`), diikuti `UPDATE ... WHERE ... AND status = ...` dan `if c.rowcount != 1: raise HTTPException(409, ...)`.
   - Isolasi cabang wajib membedakan: **Universal COA** (`coa` tanpa filter `branch_id`), **Master Data HQ** (`vendors`, `customers`, `cost_centers`, `inv_items`, `bank_accounts` ber-`branch_id = head_branch_id`), dan **Data Operasional Cabang** (`branch_id = get_current_branch_id(c)`).

---

### 5.2 TRACK B (DIPISAH TEGAS) — SPESIFIKASI DETAIL PEROMBAKAN DDL `DBV-88` (`migrations/runner.py`)

> **PERINGATAN KERAS:** Bagian §5.2 ini adalah spesifikasi resmi perombakan skema fisik database untuk edisi **`DBV-88`** mendatang ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py), [core/version.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py), [version.json](file:///c:/Users/athia/Documents/00CEPLOK%201/version.json)). **JANGAN** dikerjakan secara diam-diam dengan metode cacing di `DBV-87`, dan **JANGAN** mengubah `migrations/runner.py` tanpa perintah eksplisit upgrade `DBV-88` dari Owner.

#### Ringkasan Matriks Perombakan Tabel & Kolom `DBV-88`

| Kode DDL | Tabel Fisik (`migrations/runner.py`) | Baris DDL Saat Ini | Terkait ID Audit | Jenis Perombakan (`TABLE` / `COLUMN` / `CONSTRAINT` / `INDEX`) | Spesifikasi Eksak Kolom / Tipe / Default / Constraint Baru |
|---|---|---|---|---|---|
| **DDL-01** | `bank_statements`<br>`bank_statement_imports`<br>`bank_reconciliation_header` | `:689-734`<br>`:772-792`<br>`:794-831` | `K-25` | Perubahan `FOREIGN KEY` Komposit | Ganti `FOREIGN KEY (account_id, branch_id) REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT` menjadi:<br>`FOREIGN KEY (account_id) REFERENCES bank_accounts(id) ON DELETE RESTRICT`<br>*(Kolom `account_id INTEGER NOT NULL` dan `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)` tetap dipertahankan)*. |
| **DDL-02** | `rab_version` | `:1994-2019` | `K-28` | Penambahan `CHECK` & Partial `UNIQUE INDEX` | 1. Kolom `nomor_versi INTEGER NOT NULL DEFAULT 1 CHECK (nomor_versi >= 1)`<br>2. Kolom `total_rab INTEGER NOT NULL DEFAULT 0 CHECK (total_rab >= 0)`<br>3. Indeks: `CREATE UNIQUE INDEX IF NOT EXISTS idx_rab_version_one_approved ON rab_version(project_kode) WHERE status = 'APPROVED';` |
| **DDL-03** | `depreciation_schedule` | `:1664-1685` | `K-22`, `T-24` | Penambahan `CHECK` Non-Negatif, `CHECK` Status, & Partial `UNIQUE INDEX` | 1. `nilai_buku_awal INTEGER NOT NULL DEFAULT 0 CHECK (nilai_buku_awal >= 0)`<br>2. `beban_penyusutan INTEGER NOT NULL DEFAULT 0 CHECK (beban_penyusutan >= 0)`<br>3. `akumulasi INTEGER NOT NULL DEFAULT 0 CHECK (akumulasi >= 0)`<br>4. `nilai_buku_akhir INTEGER NOT NULL DEFAULT 0 CHECK (nilai_buku_akhir >= 0)`<br>5. `status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'POSTED', 'VOID'))`<br>6. Indeks: `CREATE UNIQUE INDEX IF NOT EXISTS idx_dep_sched_active_period ON depreciation_schedule(asset_id, periode) WHERE status != 'VOID';` |
| **DDL-04** | `saldo_awal` | `:627-640` | `K-02`, `K-03`, `K-18` | Penambahan `CHECK` Non-Negatif & Mutual Exclusion Debet/Kredit | 1. `debit INTEGER NOT NULL DEFAULT 0 CHECK (debit >= 0)`<br>2. `kredit INTEGER NOT NULL DEFAULT 0 CHECK (kredit >= 0)`<br>3. Table-level `CHECK (NOT (debit > 0 AND kredit > 0))` |
| **DDL-05** | `inv_movement_lines` | `:2240-2256` | `T-12` | Penambahan `CHECK` Kuantitas & Moneter Non-Negatif | 1. `qty REAL NOT NULL CHECK (qty > 0)`<br>2. `harga_satuan INTEGER NOT NULL DEFAULT 0 CHECK (harga_satuan >= 0)`<br>3. `total INTEGER NOT NULL DEFAULT 0 CHECK (total >= 0)` |
| **DDL-06** | `rab_ahs_komponen`<br>`rab_item`<br>`rab_komponen` | `:1955-1971`<br>`:2059-2077`<br>`:2080-2102` | `T-41` | Penambahan `CHECK` Koefisien, Volume, & Harga Non-Negatif | 1. `rab_ahs_komponen.koefisien REAL NOT NULL DEFAULT 0 CHECK (koefisien >= 0)`<br>2. `rab_item.volume REAL NOT NULL DEFAULT 0 CHECK (volume >= 0)`<br>3. `rab_item.harga_satuan INTEGER NOT NULL DEFAULT 0 CHECK (harga_satuan >= 0)`<br>4. `rab_item.total_harga INTEGER NOT NULL DEFAULT 0 CHECK (total_harga >= 0)`<br>5. `rab_komponen.koefisien REAL NOT NULL DEFAULT 0 CHECK (koefisien >= 0)`<br>6. `rab_komponen.harga_satuan INTEGER NOT NULL DEFAULT 0 CHECK (harga_satuan >= 0)`<br>7. `rab_komponen.total INTEGER NOT NULL DEFAULT 0 CHECK (total >= 0)` |
| **DDL-07** | `payment_in_lines` | `:1804-1815` | `T-02`, `T-35` | Penambahan Kolom `kwitansi_kode`, `is_dp_amortization`, `CHECK`, & `INDEX` | 1. `kwitansi_kode TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT`<br>2. `is_dp_amortization INTEGER NOT NULL DEFAULT 0 CHECK (is_dp_amortization IN (0, 1))`<br>3. `nominal_alokasi INTEGER NOT NULL DEFAULT 0 CHECK (nominal_alokasi >= 0)`<br>4. `CREATE INDEX IF NOT EXISTS idx_pil_sales_inv ON payment_in_lines(sales_invoice_kode);`<br>5. `CREATE INDEX IF NOT EXISTS idx_pil_kwitansi ON payment_in_lines(kwitansi_kode);`<br>6. `CREATE INDEX IF NOT EXISTS idx_pil_link01 ON payment_in_lines(link_01);` |

#### Rincian Bukti DDL `DBV-87` vs Cetak Biru DDL `DBV-88` per Item

##### 1. `DDL-01` — Pelepasan FK Komposit `(account_id, branch_id)` pada `bank_statements`, `bank_statement_imports`, & `bank_reconciliation_header` (`K-25`)
- **Bukti DDL `DBV-87` Saat Ini ([migrations/runner.py:672-687,726-729,790-791,829-831](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L672-L831)):**
```sql
    CREATE TABLE IF NOT EXISTS bank_accounts (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        ...
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL,
        UNIQUE (id, branch_id)
    );
    -- Pada bank_statements (:727-728), bank_statement_imports (:790-791), bank_reconciliation_header (:830):
        FOREIGN KEY (account_id, branch_id)
            REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT
```
- **Mengapa DDL Ini Membatasi Sistem:** Sesuai `ERP_DOMAIN_CONTRACTS §4.A.4`, `bank_accounts` adalah master data HQ yang selalu memiliki `branch_id = head_branch_id` (misal `10001`). Namun mutasi rekening koran (`bank_statements`), impor CSV (`bank_statement_imports`), dan rekonsiliasi bank (`bank_reconciliation_header`) yang dioperasikan di node Cabang (`branch_id = 10002`) menyertakan `branch_id` cabang. Akibat FK komposit `(account_id, branch_id) -> bank_accounts(id, branch_id)`, SQLite (`PRAGMA foreign_keys = ON`) menolak mutasi cabang terhadap rekening HQ, atau memaksa query laporan seperti `get_bank_statement_report_pdf` (`routes/report_pdf_api.py:1835-1855`) mengalami kontradiksi antara `head_branch_id` dan `current_branch_id`.
- **Definisi DDL `DBV-88` yang Dibutuhkan:**
  - Pada `bank_statements`, `bank_statement_imports`, dan `bank_reconciliation_header`:
    - Pertahankan `account_id INTEGER NOT NULL`
    - Pertahankan `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)`
    - Ganti klausa FK komposit menjadi:
      `FOREIGN KEY (account_id) REFERENCES bank_accounts(id) ON DELETE RESTRICT`

##### 2. `DDL-02` — Partial Unique Index Single-Approved Version & Check Non-Negatif pada `rab_version` (`K-28`)
- **Bukti DDL `DBV-87` Saat Ini ([migrations/runner.py:1994-2019](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1994-L2019)):**
```sql
    CREATE TABLE IF NOT EXISTS rab_version (
        kode           TEXT PRIMARY KEY NOT NULL,
        parent_version_kode TEXT REFERENCES rab_version(kode) ON DELETE SET NULL,
        project_kode   TEXT NOT NULL REFERENCES rab_project(kode),
        nomor_versi    INTEGER NOT NULL DEFAULT 1,
        label          TEXT,
        status         TEXT NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','APPROVED')),
        total_rab      INTEGER NOT NULL DEFAULT 0,
        ...
        CONSTRAINT unique_project_versi UNIQUE(project_kode, nomor_versi)
    );
```
- **Definisi DDL `DBV-88` yang Dibutuhkan:**
  - Kolom `nomor_versi`: tipe `INTEGER`, `NOT NULL`, `DEFAULT 1`, constraint `CHECK (nomor_versi >= 1)`.
  - Kolom `total_rab`: tipe `INTEGER` (satuan Rupiah penuh sesuai kontrak modul RAB), `NOT NULL`, `DEFAULT 0`, constraint `CHECK (total_rab >= 0)`.
  - Indeks Unik Parsial:
    ```sql
    CREATE UNIQUE INDEX IF NOT EXISTS idx_rab_version_one_approved
        ON rab_version(project_kode)
        WHERE status = 'APPROVED';
    ```

##### 3. `DDL-03` — Constraint Integritas & Partial Unique Index pada `depreciation_schedule` (`K-22`, `T-24`)
- **Bukti DDL `DBV-87` Saat Ini ([migrations/runner.py:1664-1685](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1664-L1685)):**
```sql
    CREATE TABLE IF NOT EXISTS depreciation_schedule (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_id         INTEGER NOT NULL REFERENCES fixed_assets(id),
        periode          TEXT NOT NULL,
        nilai_buku_awal  INTEGER NOT NULL DEFAULT 0,
        beban_penyusutan INTEGER NOT NULL DEFAULT 0,
        akumulasi        INTEGER NOT NULL DEFAULT 0,
        nilai_buku_akhir INTEGER NOT NULL DEFAULT 0,
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
        status           TEXT DEFAULT 'PENDING',
        ...
    );
```
- **Definisi DDL `DBV-88` yang Dibutuhkan:**
  - `nilai_buku_awal`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (nilai_buku_awal >= 0)`
  - `beban_penyusutan`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (beban_penyusutan >= 0)`
  - `akumulasi`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (akumulasi >= 0)`
  - `nilai_buku_akhir`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (nilai_buku_akhir >= 0)`
  - `status`: tipe `TEXT`, `NOT NULL`, `DEFAULT 'PENDING'`, `CHECK (status IN ('PENDING', 'POSTED', 'VOID'))`
  - Indeks Unik Parsial (mencegah duplikasi jadwal aktif pada periode yang sama namun tetap mengizinkan histori `VOID` sesuai Sunken Flaw #8):
    ```sql
    CREATE UNIQUE INDEX IF NOT EXISTS idx_dep_sched_active_period
        ON depreciation_schedule(asset_id, periode)
        WHERE status != 'VOID';
    ```

##### 4. `DDL-04` — Check Non-Negatif & Larangan Dual-Sided Row pada `saldo_awal` (`K-02`, `K-03`, `K-18`)
- **Bukti DDL `DBV-87` Saat Ini ([migrations/runner.py:627-640](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L627-L640)):**
```sql
    CREATE TABLE IF NOT EXISTS saldo_awal (
        branch_id  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        coa_kode   TEXT    NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        periode    TEXT    NOT NULL,
        debit      INTEGER NOT NULL DEFAULT 0,
        kredit     INTEGER NOT NULL DEFAULT 0,
        ...
        PRIMARY KEY (branch_id, coa_kode, periode)
    );
```
- **Definisi DDL `DBV-88` yang Dibutuhkan:**
  - `debit`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (debit >= 0)`
  - `kredit`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (kredit >= 0)`
  - Constraint tabel: `CHECK (NOT (debit > 0 AND kredit > 0))` (1 baris akun saldo awal hanya boleh memiliki saldo Debet atau saldo Kredit, tidak boleh keduanya positif sekaligus).

##### 5. `DDL-05` & `DDL-06` — Check Non-Negatif pada `inv_movement_lines` (`T-12`) dan Tabel RAB (`T-41`)
- **Definisi DDL `DBV-88` yang Dibutuhkan:**
  - Tabel `inv_movement_lines` (`migrations/runner.py:2240-2256`):
    - `qty`: tipe `REAL`, `NOT NULL`, `CHECK (qty > 0)`
    - `harga_satuan`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (harga_satuan >= 0)`
    - `total`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (total >= 0)`
  - Tabel `rab_ahs_komponen` (`:1955-1971`), `rab_item` (`:2059-2077`), `rab_komponen` (`:2080-2102`):
    - `koefisien`: tipe `REAL`, `NOT NULL`, `DEFAULT 0`, `CHECK (koefisien >= 0)`
    - `volume`: tipe `REAL`, `NOT NULL`, `DEFAULT 0`, `CHECK (volume >= 0)`
    - `harga_satuan`: tipe `INTEGER`, `NOT NULL`, `DEFAULT 0`, `CHECK (harga_satuan >= 0)`
    - `total_harga` / `total`: tipe `INTEGER`, `NOT NULL`, `DEFAULT 0`, `CHECK (total_harga >= 0)` / `CHECK (total >= 0)`

##### 6. `DDL-07` — Kolom Eksplisit & Indeks pada `payment_in_lines` (`T-02`, `T-35`)
- **Bukti DDL `DBV-87` Saat Ini ([migrations/runner.py:1804-1815](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1804-L1815)):**
```sql
    CREATE TABLE IF NOT EXISTS payment_in_lines (
        header_kode        TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
        link_01            TEXT DEFAULT NULL,
        nominal_alokasi    INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```
- **Definisi DDL `DBV-88` yang Dibutuhkan:**
  - `kwitansi_kode`: tipe `TEXT`, `DEFAULT NULL`, `REFERENCES kwitansi(kode) ON DELETE RESTRICT` (menggantikan penggunaan polimorfik tanpa FK pada `link_01`).
  - `is_dp_amortization`: tipe `INTEGER` (boolean 0/1), `NOT NULL`, `DEFAULT 0`, `CHECK (is_dp_amortization IN (0, 1))` (menggantikan pencocokan string `LIKE 'Pemotongan DP Termin Kontraktor%'` pada `keterangan` dan overload `link_02`).
  - `nominal_alokasi`: tipe `INTEGER` (sen), `NOT NULL`, `DEFAULT 0`, `CHECK (nominal_alokasi >= 0)`.
  - Indeks performa:
    ```sql
    CREATE INDEX IF NOT EXISTS idx_pil_sales_inv ON payment_in_lines(sales_invoice_kode);
    CREATE INDEX IF NOT EXISTS idx_pil_kwitansi  ON payment_in_lines(kwitansi_kode);
    CREATE INDEX IF NOT EXISTS idx_pil_link01    ON payment_in_lines(link_01);
    ```

---

### 5.3 TRACK A — MAP DETAIL PERBAIKAN KODE APLIKASI VERBATIM (`DBV-87` — URUT DARI PALING SULIT KE PALING MUDAH)

> **INSTRUKSI URUTAN EKSEKUSI:** Kerjakan berurutan mulai dari **TIER 1 (Paling Sulit — Dipecah Per Sub-Task Atomik)** hingga **TIER 5 (Paling Mudah)**. Setiap Sub-Task memiliki kotak status `[ ]` yang hanya boleh diubah menjadi `[x]` setelah bukti verbatim hasil `read_file` dari disk ditulis.
> **STATUS EKSEKUSI TERKINI (CHECKPOINT):**
> - **[x] TIER 1 (Baris 4290–4966 — `Sub-Task 1.1A` s/d `1.4B`):** **100% SELESAI & TERVERIFIKASI VERBATIM DARI DISK.** Agen sesi berikutnya **DILARANG** membaca ulang atau mengeksekusi ulang baris 4290–4966. **LANGSUNG LOMPAT KE BARIS 4968 (`## TIER 2`)!**
> - **[ ] TIER 2 (Mulai Baris 4968 — `Sub-Task 2.1A` s/d `2.4C`):** **TARGET AKTIF BERIKUTNYA.**

---

## [x] TIER 1 — PALING SULIT & KOMPLEKS (100% SELESAI — JANGAN DIBACA / DIEKSEKUSI ULANG, LOMPAT KE TIER 2 BARIS 4968)

---

### [x] TASK 1.1 — Integritas Zero-Sum Saldo Awal PSAK, Migrasi Kunci Per-Periode, & Guard Impor (`K-02`, `K-03`, `K-04`, `K-18`) — SELESAI

> **Konteks Hukum Akuntansi PSAK & ERP (Wajib Diingat di Setiap Pecahan Sub-Task 1.1A–1.1D):**
> 1. Tabel `saldo_awal` (`PRIMARY KEY (branch_id, coa_kode, periode)`) menyimpan neraca saldo pembuka tahunan (`periode` = 4 digit `'YYYY'`, `debit` & `kredit` dalam integer sen).
> 2. **Zero-Sum Invariant (`ERP_DOMAIN_CONTRACTS §2.3`):** Setiap mutasi (baik `POST` batch, `POST` single-row, `DELETE` reset akun, maupun `import_saldo_awal`) **WAJIB** menjaga agar setelah operasi tersebut dijalankan di dalam transaksi `with db() as c:`, total seluruh tabel `saldo_awal` pada `(branch_id, val_periode)` memenuhi $\sum \text{debit} == \sum \text{kredit}$. Jika tidak seimbang, transaksi **WAJIB GAGAL (HTTP 400)** dan otomatis ter-rollback!
> 3. **Serialisasi Concurrency:** Wajib memanggil `c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")` sebelum memeriksa status kunci dan sebelum memodifikasi `saldo_awal`.
> 4. **Audit & Aktor:** Wajib menyuntikkan `user: dict = Depends(get_current_user)`, menggunakan `actor = user.get("username", "system")` (dilarang hardcode `'system'`), dan memanggil `write_audit`.

#### [x] Sub-Task 1.1A (`K-04`) — Migrasi Bersih Kunci Per-Periode & Lock pada `lock_saldo_awal`
- **File Target:** [routes/saldo_awal_api.py:8-21,42-53,191-229](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L42-L53)
- **Konteks Sub-Task 1.1A:** Saat ini `_is_saldo_awal_locked` (baris 48–52) memeriksa `or get_setting(c, _lock_key(branch_id)) == '1'`. Jika database lama pernah menyimpan `saldo_awal_locked:{branch_id} = '1'`, maka seluruh tahun fiskal baru ikut terkunci permanen. Solusi non-cacing di aplikasi: hanya periksa key spesifik periode `saldo_awal_locked:{branch_id}:{periode}`, dan saat `lock_saldo_awal` dijalankan untuk suatu periode, bersihkan key legacy `saldo_awal_locked:{branch_id}` tanpa periode agar tidak meracuni tahun lain, disertai `lock_transaction_key`, `actor`, dan `write_audit`.
- **KODE LAMA (TARGET VERBATIM — `routes/saldo_awal_api.py:8-21` & `:42-53`):**
```python
from typing import Optional, Union, List
from fastapi import APIRouter, HTTPException, Query, Header
from datetime import datetime
from decimal import Decimal
from pydantic import field_validator
from core.db_adapter import db, rows, row
from core.settings import assert_leaf_coa, get_current_branch_id, get_setting
from core.models import SaldoAwalBody, StrictBaseModel
from core.money import from_sen, to_sen
from core.idempotency import ensure_idempotency
from core.utils import check_annual_period_lock
```
```python
def _lock_key(branch_id: int, periode: str = "") -> str:
    if periode:
        return f"saldo_awal_locked:{branch_id}:{periode}"
    return f"saldo_awal_locked:{branch_id}"


def _is_saldo_awal_locked(c, branch_id: int, periode: str) -> bool:
    return (
        get_setting(c, _lock_key(branch_id, periode)) == '1'
        or get_setting(c, _lock_key(branch_id)) == '1'
    )
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/saldo_awal_api.py:8-21` & `:42-68`):**
```python
from typing import Optional, Union, List
from fastapi import APIRouter, HTTPException, Query, Header, Depends
from datetime import datetime
from decimal import Decimal
from pydantic import field_validator
from core.auth import get_current_user
from core.audit_service import write_audit
from core.db_adapter import db, rows, row
from core.settings import assert_leaf_coa, get_current_branch_id, get_setting
from core.models import SaldoAwalBody, StrictBaseModel
from core.money import from_sen, to_sen
from core.idempotency import ensure_idempotency
from core.utils import check_annual_period_lock
```
```python
def _lock_key(branch_id: int, periode: str) -> str:
    return f"saldo_awal_locked:{branch_id}:{periode}"


def _is_saldo_awal_locked(c, branch_id: int, periode: str) -> bool:
    return get_setting(c, _lock_key(branch_id, periode)) == '1'


def _assert_saldo_awal_zero_sum(c, branch_id: int, val_periode: str) -> tuple[int, int]:
    c.execute(
        "SELECT COALESCE(SUM(sa.debit), 0), COALESCE(SUM(sa.kredit), 0) "
        "FROM saldo_awal sa WHERE sa.periode=? AND sa.branch_id=?",
        (val_periode, branch_id),
    )
    r = c.fetchone_raw()
    total_dr = int(r[0] or 0) if r else 0
    total_cr = int(r[1] or 0) if r else 0
    if total_dr != total_cr:
        raise HTTPException(
            400,
            f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
        )
    return total_dr, total_cr
```
- **KODE LAMA (TARGET VERBATIM — `routes/saldo_awal_api.py:191-229`):**
```python
@router.post("/api/saldo-awal/lock")
def lock_saldo_awal(periode: str = Query(...), idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")):
    val_periode = _validate_periode_yyyy(periode)
    with db() as c:
        branch_id = get_current_branch_id(c)
        def _do_action():
            # ==============================================================================
            # [CONSOLIDATED TO core.utils.check_annual_period_lock]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # _check_period_lock_for_year(c, val_periode, branch_id)
            # ==============================================================================
            check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
            # Pengecekan saldo D=K dengan nilai positif absolut sesuai PSAK
            c.execute(
                "SELECT COALESCE(SUM(sa.debit), 0), COALESCE(SUM(sa.kredit), 0) "
                "FROM saldo_awal sa "
                "WHERE sa.periode=? AND sa.branch_id=?", (val_periode, branch_id)
            )
            r = c.fetchone_raw()
            total_dr = r[0] if r else 0
            total_cr = r[1] if r else 0
            if total_dr != total_cr:
                from core.money import from_sen
                raise HTTPException(
                    400,
                    f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)})."
                )
        
            # Simpan state locked
            now = get_current_time_str()
            c.execute(
                "INSERT INTO settings(key, value, updated_at, updated_by) "
                "VALUES(?, '1', ?, 'system') "
                "ON CONFLICT(key) DO UPDATE SET "
                "value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                (_lock_key(branch_id, val_periode), now)
            )
            return {"ok": True, "message": "Saldo Awal berhasil dikunci."}
        return ensure_idempotency(c, idempotency_key, _do_action)
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/saldo_awal_api.py:lock_saldo_awal`):**
```python
@router.post("/api/saldo-awal/lock")
def lock_saldo_awal(
    periode: str = Query(...),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    val_periode = _validate_periode_yyyy(periode)
    actor = (user or {}).get("username", "system")
    with db() as c:
        branch_id = get_current_branch_id(c)
        def _do_action():
            c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
            check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
            total_dr, total_cr = _assert_saldo_awal_zero_sum(c, branch_id, val_periode)

            now = get_current_time_str()
            lock_k = _lock_key(branch_id, val_periode)
            c.execute(
                "INSERT INTO settings(key, value, updated_at, updated_by) "
                "VALUES(?, '1', ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET "
                "value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                (lock_k, now, actor),
            )
            c.execute("DELETE FROM settings WHERE key = ?", (f"saldo_awal_locked:{branch_id}",))
            write_audit(
                c, "settings", lock_k, "UPDATE",
                None, {"locked": "1", "periode": val_periode, "total_sen": total_dr},
                user=actor,
            )
            return {"ok": True, "message": "Saldo Awal berhasil dikunci."}
        return ensure_idempotency(c, idempotency_key, _do_action)
```
- **Guardrail Verifikasi Sub-Task 1.1A:** Stop setelah edit ini, panggil `read_file` pada `routes/saldo_awal_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 1.1B**.

---

#### [x] Sub-Task 1.1B (`K-02`) — Penegakan Zero-Sum Tabel Penuh pada `post_saldo_awal` (Batch & Single-Row)
- **File Target:** [routes/saldo_awal_api.py:102-154](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L102-L154)
- **Konteks Sub-Task 1.1B:** Baik jalur `SaldoAwalBatchBody` maupun jalur single-row `SaldoAwalBody` wajib mengunci `c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")`, menolak baris yang mengisi `debit > 0` dan `kredit > 0` sekaligus pada 1 akun, menyimpan dengan `actor = user.get("username", "system")`, lalu memanggil `_assert_saldo_awal_zero_sum(c, branch_id, val_periode)` terhadap **seluruh tabel `saldo_awal`** pada `(branch_id, val_periode)` sebelum transaksi selesai, serta mencatat `write_audit`.
- **KODE LAMA (TARGET VERBATIM — `routes/saldo_awal_api.py:102-154`):**
```python
@router.post("/api/saldo-awal/batch")
@router.post("/api/saldo-awal")
def post_saldo_awal(b: Union[SaldoAwalBatchBody, SaldoAwalBody], idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")):
    now = get_current_time_str()
    with db() as c:
        branch_id = get_current_branch_id(c)
        def _do_action():
            val_periode = _validate_periode_yyyy(b.periode)
            if _is_saldo_awal_locked(c, branch_id, val_periode):
                raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menambah atau mengubah data.")
            
            if isinstance(b, SaldoAwalBatchBody):
                # ==============================================================================
                # [CONSOLIDATED TO core.utils.check_annual_period_lock]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # _check_period_lock_for_year(c, val_periode, branch_id)
                # ==============================================================================
                check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
                total_dr = sum(abs(to_sen(item.debit)) for item in b.items)
                total_cr = sum(abs(to_sen(item.kredit)) for item in b.items)
                if total_dr != total_cr:
                    raise HTTPException(
                        400,
                        f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)})."
                    )
                for item in b.items:
                    assert_leaf_coa(c, item.coa_kode, 'COA Saldo Awal')
                    c.execute(
                        "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,updated_at,updated_by) "
                        "VALUES(?,?,?,?,?,?,'system') "
                        "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                        "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                        (branch_id, item.coa_kode, val_periode, abs(to_sen(item.debit)), abs(to_sen(item.kredit)), now)
                    )
                return {"ok": True, "count": len(b.items)}
            else:
                # ==============================================================================
                # [CONSOLIDATED TO core.utils.check_annual_period_lock]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # _check_period_lock_for_year(c, val_periode, branch_id)
                # ==============================================================================
                check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
                assert_leaf_coa(c, b.coa_kode, 'COA Saldo Awal')
                c.execute(
                    "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,updated_at,updated_by) "
                    "VALUES(?,?,?,?,?,?,'system') "
                    "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                    "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                    (branch_id, b.coa_kode, val_periode, abs(to_sen(b.debit)), abs(to_sen(b.kredit)), now)
                )
                return {"ok": True}
        return ensure_idempotency(c, idempotency_key, _do_action)
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/saldo_awal_api.py:post_saldo_awal`):**
```python
@router.post("/api/saldo-awal/batch")
@router.post("/api/saldo-awal")
def post_saldo_awal(
    b: Union[SaldoAwalBatchBody, SaldoAwalBody],
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    now = get_current_time_str()
    actor = (user or {}).get("username", "system")
    with db() as c:
        branch_id = get_current_branch_id(c)
        def _do_action():
            val_periode = _validate_periode_yyyy(b.periode)
            c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
            if _is_saldo_awal_locked(c, branch_id, val_periode):
                raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menambah atau mengubah data.")
            check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)

            if isinstance(b, SaldoAwalBatchBody):
                total_dr = sum(to_sen(item.debit) for item in b.items)
                total_cr = sum(to_sen(item.kredit) for item in b.items)
                if total_dr != total_cr:
                    raise HTTPException(
                        400,
                        f"Saldo Awal Tidak Seimbang: Total Debit (Rp {from_sen(total_dr)}) harus sama dengan Total Kredit (Rp {from_sen(total_cr)}).",
                    )
                for item in b.items:
                    dr_sen = to_sen(item.debit)
                    cr_sen = to_sen(item.kredit)
                    if dr_sen > 0 and cr_sen > 0:
                        raise HTTPException(400, f"Akun '{item.coa_kode}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
                    assert_leaf_coa(c, item.coa_kode, 'COA Saldo Awal')
                    c.execute(
                        "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
                        "VALUES(?,?,?,?,?,?,?,?) "
                        "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                        "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                        (branch_id, item.coa_kode, val_periode, dr_sen, cr_sen, actor, now, actor),
                    )
                _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
                write_audit(
                    c, "saldo_awal", f"{branch_id}:{val_periode}", "UPDATE",
                    None, {"periode": val_periode, "count": len(b.items), "total_sen": total_dr},
                    user=actor,
                )
                return {"ok": True, "count": len(b.items)}
            else:
                dr_sen = to_sen(b.debit)
                cr_sen = to_sen(b.kredit)
                if dr_sen > 0 and cr_sen > 0:
                    raise HTTPException(400, f"Akun '{b.coa_kode}' tidak boleh memiliki saldo Debit dan Kredit positif sekaligus.")
                assert_leaf_coa(c, b.coa_kode, 'COA Saldo Awal')
                c.execute(
                    "INSERT INTO saldo_awal(branch_id,coa_kode,periode,debit,kredit,created_by,updated_at,updated_by) "
                    "VALUES(?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                    "debit=excluded.debit, kredit=excluded.kredit, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                    (branch_id, b.coa_kode, val_periode, dr_sen, cr_sen, actor, now, actor),
                )
                _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
                write_audit(
                    c, "saldo_awal", f"{branch_id}:{val_periode}:{b.coa_kode}", "UPDATE",
                    None, {"coa_kode": b.coa_kode, "periode": val_periode, "debit": dr_sen, "kredit": cr_sen},
                    user=actor,
                )
                return {"ok": True}
        return ensure_idempotency(c, idempotency_key, _do_action)
```
- **Guardrail Verifikasi Sub-Task 1.1B:** Stop setelah edit ini, panggil `read_file` pada `routes/saldo_awal_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 1.1C**.

---

#### [x] Sub-Task 1.1C (`K-03`) — Penegakan Zero-Sum, Lock, & Audit pada `del_saldo_awal`
- **File Target:** [routes/saldo_awal_api.py:156-171](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L156-L171)
- **Konteks Sub-Task 1.1C:** Saat satu akun di-reset ke `debit=0, kredit=0` melalui `DELETE /api/saldo-awal/{coa_kode}/{periode}`, kode wajib mengunci `saldo-awal:{branch_id}:{val_periode}`, mencatat `updated_by = actor`, memanggil `_assert_saldo_awal_zero_sum(c, branch_id, val_periode)` (sehingga jika sisa akun menjadi tidak seimbang, operasi ditolak HTTP 400 dan di-rollback), serta mencatat `write_audit`.
- **KODE LAMA (TARGET VERBATIM — `routes/saldo_awal_api.py:156-171`):**
```python
@router.delete("/api/saldo-awal/{coa_kode}/{periode}")
def del_saldo_awal(coa_kode: str, periode: str):
    val_periode = _validate_periode_yyyy(periode)
    with db() as c:
        branch_id = get_current_branch_id(c)
        if _is_saldo_awal_locked(c, branch_id, val_periode):
            raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menghapus data.")
        # ==============================================================================
        # [CONSOLIDATED TO core.utils.check_annual_period_lock]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # _check_period_lock_for_year(c, val_periode, branch_id)
        # ==============================================================================
        check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
        now = get_current_time_str()
        c.execute("UPDATE saldo_awal SET debit=0, kredit=0, updated_at=?, updated_by='system' WHERE branch_id=? AND coa_kode=? AND periode=?", (now, branch_id, coa_kode, val_periode))
    return {"ok": True}
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/saldo_awal_api.py:del_saldo_awal`):**
```python
@router.delete("/api/saldo-awal/{coa_kode}/{periode}")
def del_saldo_awal(coa_kode: str, periode: str, user: dict = Depends(get_current_user)):
    val_periode = _validate_periode_yyyy(periode)
    actor = (user or {}).get("username", "system")
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"saldo-awal:{branch_id}:{val_periode}")
        if _is_saldo_awal_locked(c, branch_id, val_periode):
            raise HTTPException(400, "Saldo Awal sudah dikunci. Tidak dapat menghapus data.")
        check_annual_period_lock(c, val_periode, branch_id, must_all_locked=False)
        old_row = row(c.execute(
            "SELECT debit, kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
            (branch_id, coa_kode, val_periode),
        ).fetchone())
        now = get_current_time_str()
        c.execute(
            "UPDATE saldo_awal SET debit=0, kredit=0, updated_at=?, updated_by=? WHERE branch_id=? AND coa_kode=? AND periode=?",
            (now, actor, branch_id, coa_kode, val_periode),
        )
        _assert_saldo_awal_zero_sum(c, branch_id, val_periode)
        write_audit(
            c, "saldo_awal", f"{branch_id}:{val_periode}:{coa_kode}", "DELETE",
            old_row, {"coa_kode": coa_kode, "periode": val_periode, "debit": 0, "kredit": 0},
            user=actor,
        )
    return {"ok": True}
```
- **Guardrail Verifikasi Sub-Task 1.1C:** Stop setelah edit ini, panggil `read_file` pada `routes/saldo_awal_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 1.1D**.

---

#### [x] Sub-Task 1.1D (`K-18`) — Guard Negatif, Presisi `Decimal` Sen, & Lock pada `import_saldo_awal`
- **File Target:** [routes/admin_routes.py:984-1012](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L984-L1012)
- **Konteks Sub-Task 1.1D:** Di `import_saldo_awal`, `fv()` memotong nilai `Decimal` menjadi `int` sebelum `to_sen()`, tidak menolak `debit < 0` atau `kredit < 0`, tidak menolak baris dengan `debit > 0` dan `kredit > 0` sekaligus, dan belum memanggil `c.lock_transaction_key(f"saldo-awal:{branch_id}:{periode}")`.
- **KODE LAMA (TARGET VERBATIM — `routes/admin_routes.py:984-1012`):**
```python
            kode    = str(r[0]).strip()
            periode = str(r[2]).strip() if len(r) > 2 and r[2] else ""
            debit   = to_sen(fv(r[3] if len(r) > 3 else 0))
            kredit  = to_sen(fv(r[4] if len(r) > 4 else 0))

            if not kode or not periode:
                result["skipped"] += 1
                continue

            if not re.match(r"^\d{4}$", periode):
                raise HTTPException(
                    400,
                    f"Baris {i}: Periode saldo awal '{periode}' tidak valid. Wajib menggunakan format 4 digit tahun (YYYY), contoh: '2026'."
                )

            if not c.execute("SELECT 1 FROM coa WHERE kode=?", (kode,)).fetchone():
                result["errors"].append(f"Baris {i}: COA '{kode}' tidak ditemukan — dilewati")
                result["skipped"] += 1
                continue
            check_annual_period_lock(c, periode, branch_id, must_all_locked=False)
            if (
                get_setting(c, f"saldo_awal_locked:{branch_id}:{periode}") == "1"
                or get_setting(c, f"saldo_awal_locked:{branch_id}") == "1"
            ):
                raise HTTPException(400, f"Saldo Awal periode {periode} sudah dikunci.")
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/admin_routes.py:984-1025`):**
```python
            kode    = str(r[0]).strip()
            periode = str(r[2]).strip() if len(r) > 2 and r[2] else ""
            try:
                raw_dr = Decimal(str((r[3] if len(r) > 3 and r[3] is not None else 0) or 0).replace(",", "").strip())
                raw_cr = Decimal(str((r[4] if len(r) > 4 and r[4] is not None else 0) or 0).replace(",", "").strip())
            except Exception:
                raise HTTPException(400, f"Baris {i}: Nilai debit/kredit bukan angka yang valid.")
            if raw_dr < 0 or raw_cr < 0:
                raise HTTPException(400, f"Baris {i}: Nilai debit/kredit saldo awal tidak boleh negatif.")
            debit  = to_sen(raw_dr)
            kredit = to_sen(raw_cr)
            if debit > 0 and kredit > 0:
                raise HTTPException(400, f"Baris {i}: Akun '{kode}' tidak boleh memiliki Debit dan Kredit positif sekaligus.")

            if not kode or not periode:
                result["skipped"] += 1
                continue

            if not re.match(r"^\d{4}$", periode):
                raise HTTPException(
                    400,
                    f"Baris {i}: Periode saldo awal '{periode}' tidak valid. Wajib menggunakan format 4 digit tahun (YYYY), contoh: '2026'."
                )

            c.lock_transaction_key(f"saldo-awal:{branch_id}:{periode}")
            if not c.execute("SELECT 1 FROM coa WHERE kode=?", (kode,)).fetchone():
                result["errors"].append(f"Baris {i}: COA '{kode}' tidak ditemukan — dilewati")
                result["skipped"] += 1
                continue
            check_annual_period_lock(c, periode, branch_id, must_all_locked=False)
            if get_setting(c, f"saldo_awal_locked:{branch_id}:{periode}") == "1":
                raise HTTPException(400, f"Saldo Awal periode {periode} sudah dikunci.")
```
- **Guardrail Verifikasi Sub-Task 1.1D:** Stop setelah edit ini, panggil `read_file` pada `routes/admin_routes.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 1.2**.

---

### [x] TASK 1.2 — Akurasi `closing_balance` Kartu Stok Lokasi & Proteksi Truncation PDF (`T-15`) — SELESAI

#### [x] Sub-Task 1.2A (`T-15`) — Perbaikan Bug `closing_balance = 0.0` pada `inventory_stock_card` (`location_kode is not None`)
- **File Target:** [core/inventory_valuation.py:795-830](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L795-L830)
- **Konteks Sub-Task 1.2A:** Pada cabang `else:` (`location_kode is not None`), `running_qty` mulai dari `Decimal("0")` dan baru diset `running_qty = opening_qty` jika ada minimal 1 baris mutasi di dalam periode (`if matched_idx == 0:`). Akibatnya, jika `opening_qty > 0`, 0 mutasi pada periode berjalan, dan `offset > 0`, baris 829 (`closing_qty = running_qty if (movements or offset > 0) else opening_qty`) mengembalikan `0.0`! Solusi presisi: gunakan flag `running_initialized = False` dan jika selesai loop `not running_initialized`, set `running_qty = opening_qty` sehingga `closing_qty = running_qty` selalu akurat di semua kombinasi `offset` dan jumlah mutasi.
- **KODE LAMA (TARGET VERBATIM — `core/inventory_valuation.py:795-830`):**
```python
    else:
        full_q = base_select + " ORDER BY m.tgl_transaksi, m.created_at, m.kode, ml.id"
        matched_idx = 0
        for movement in rows(c.execute(full_q, base_params).fetchall()):
            delta, effective_type, origin = _calc_delta(movement)
            if delta is None:
                continue
            if from_date and movement["tanggal"] < from_date:
                opening_qty += delta
                continue
            if matched_idx == 0:
                running_qty = opening_qty
            if matched_idx < offset:
                running_qty += delta
                matched_idx += 1
                continue
            if len(movements) >= limit:
                has_more = True
                break
            running_qty += delta
            matched_idx += 1
            movements.append({
                "kode": movement["kode"],
                "tanggal": movement["tanggal"],
                "jenis": effective_type,
                "qty": float(_to_decimal_qty(movement["qty"])),
                "harga_satuan": from_sen(movement["harga_satuan"]),
                "total": from_sen(movement["total"]),
                "location_kode": origin,
                "ref_dokumen": movement["ref_dokumen"],
                "keterangan": movement["keterangan"],
                "running_balance": float(running_qty),
            })

    closing_qty = running_qty if (movements or offset > 0) else opening_qty
```
- **KODE BARU (REPLACEMENT VERBATIM — `core/inventory_valuation.py:795-833`):**
```python
    else:
        full_q = base_select + " ORDER BY m.tgl_transaksi, m.created_at, m.kode, ml.id"
        matched_idx = 0
        running_initialized = False
        for movement in rows(c.execute(full_q, base_params).fetchall()):
            delta, effective_type, origin = _calc_delta(movement)
            if delta is None:
                continue
            if from_date and movement["tanggal"] < from_date:
                opening_qty += delta
                continue
            if not running_initialized:
                running_qty = opening_qty
                running_initialized = True
            if matched_idx < offset:
                running_qty += delta
                matched_idx += 1
                continue
            if len(movements) >= limit:
                has_more = True
                break
            running_qty += delta
            matched_idx += 1
            movements.append({
                "kode": movement["kode"],
                "tanggal": movement["tanggal"],
                "jenis": effective_type,
                "qty": float(_to_decimal_qty(movement["qty"])),
                "harga_satuan": from_sen(movement["harga_satuan"]),
                "total": from_sen(movement["total"]),
                "location_kode": origin,
                "ref_dokumen": movement["ref_dokumen"],
                "keterangan": movement["keterangan"],
                "running_balance": float(running_qty),
            })
        if not running_initialized:
            running_qty = opening_qty

    closing_qty = running_qty if (movements or offset > 0) else opening_qty
```
- **Guardrail Verifikasi Sub-Task 1.2A:** Stop setelah edit ini, panggil `read_file` pada `core/inventory_valuation.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 1.2B**.

---

#### [x] Sub-Task 1.2B (`T-15`) — Pencegahan Silent Truncation 500 Baris pada PDF Kartu Stok
- **File Target:** [routes/report_pdf_api.py:553-560](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L553-L560)
- **Konteks Sub-Task 1.2B:** `pdf_stock_card` memanggil `inventory_stock_card(c, item_kode, branch_id, location_kode, start_date, end_date)` dengan default `limit=500`. Naikkan ke batas maksimum `limit=2000` dan tolak HTTP 400 bila mutasi dalam rentang melebihi 2.000 baris (`card.get("has_more")`) agar laporan cetak PDF tidak pernah mencetak `closing_balance` palsu akibat pemotongan diam-diam.
- **KODE LAMA (TARGET VERBATIM — `routes/report_pdf_api.py:553-560`):**
```python
            branch_id = get_current_branch_id(c)
            branch_ctx = _get_branch_context(c, branch_id)
            card = inventory_stock_card(c, item_kode, branch_id, location_kode, start_date, end_date)
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/report_pdf_api.py:553-565`):**
```python
            branch_id = get_current_branch_id(c)
            branch_ctx = _get_branch_context(c, branch_id)
            card = inventory_stock_card(
                c, item_kode, branch_id, location_kode, start_date, end_date, limit=2000, offset=0
            )
            if card.get("has_more"):
                raise HTTPException(
                    400,
                    "Mutasi kartu stok melebihi 2.000 baris. Persempit rentang tanggal untuk mencetak PDF yang akurat.",
                )
```
- **Guardrail Verifikasi Sub-Task 1.2B:** Stop setelah edit ini, panggil `read_file` pada `routes/report_pdf_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 1.3**.

---

### [x] TASK 1.3 — Eliminasi N+1 Query Kalkulator Domain BPJS & PPh 21 + Guard Negatif Bruto (`T-34`, `T-08`) — SELESAI

#### [x] Sub-Task 1.3A (`T-08`) — Guard Non-Negatif `bruto_bpjs_sen` & `bruto_pph_sen` di `payroll_orchestrator.py`
- **File Target:** [payroll/domain/payroll_orchestrator.py:72-92](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/payroll_orchestrator.py#L72-L92)
- **Konteks Sub-Task 1.3A:** `calculate_all` menerima `bruto_bpjs_sen` dan `bruto_pph_sen` tanpa validasi `>= 0`. Jika bernilai negatif, kalkulasi TER bulanan dapat menghasilkan refund PPh 21 ilegal di luar masa Desember atau menabrak constraint `CHECK` DDL.
- **KODE LAMA (TARGET VERBATIM — `payroll/domain/payroll_orchestrator.py:72-92`):**
```python
    if not tanggal:
        tanggal = get_current_date_str()

    # ── STEP 1: Hitung BPJS ──────────────────────────────────────────────
    bpjs_result = calculate_bpjs(
```
- **KODE BARU (REPLACEMENT VERBATIM — `payroll/domain/payroll_orchestrator.py:72-98`):**
```python
    if not tanggal:
        tanggal = get_current_date_str()
    if int(bruto_bpjs_sen or 0) < 0:
        raise ValueError("bruto_bpjs_sen tidak boleh bernilai negatif.")
    if int(bruto_pph_sen or 0) < 0:
        raise ValueError("bruto_pph_sen tidak boleh bernilai negatif.")

    # ── STEP 1: Hitung BPJS ──────────────────────────────────────────────
    bpjs_result = calculate_bpjs(
```
- **Guardrail Verifikasi Sub-Task 1.3A:** Stop setelah edit ini, panggil `read_file` pada `payroll/domain/payroll_orchestrator.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 1.3B**.

---

#### [x] Sub-Task 1.3B (`T-34`) — Per-Connection Statutory Tax Cache untuk Mengeliminasi 14–18 Query/Orang di `calculate_bpjs` & `calculate_pph21`
- **File Target:** [core/tax_policy.py:85-120](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py#L85-L120) dan [payroll/domain/pph21_calculator.py:45-135](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/pph21_calculator.py#L45-L135)
- **Konteks Sub-Task 1.3B:** Di dalam loop `_calculate_lines`, `calculate_bpjs` dan `calculate_pph21` memanggil `resolve_statutory_rate(c, base_code, transaction_date)` serta `_get_ptkp(c, status_ptkp)`, `_get_brackets(c)`, `_get_ter_rate(c, kategori, bruto)`, dan `_get_ter_harian_rate(c, avg_sehari)` berulang kali pada koneksi `c` yang sama. Dengan menyimpan cache dictionary ringan pada objek adapter koneksi `c` (`getattr(c, "_payroll_stat_cache", None)` — yang otomatis hidup hanya selama 1 transaksi `with db() as c:` dan otomatis hilang saat koneksi ditutup!), 100 baris personel tidak akan mengulang query `tax_rates`, `tax_ptkp`, dan `tax_brackets` yang sama, tanpa risiko stale cache lintas request!
- **Langkah Verifikasi Sebelum Edit Sub-Task 1.3B:** Baca `core/tax_policy.py:80-130` dan `payroll/domain/pph21_calculator.py:45-140` terlebih dahulu, pasang memoization berbasis `cache = getattr(c, "_statutory_tx_cache", None)` pada `c` (hanya ketika `c` adalah adapter per-request di dalam `with db() as c:`), lalu baca ulang dari disk dan tulis bukti verbatimnya.

---

### [x] TASK 1.4 — Regenerasi Jadwal Penyusutan DDB PSAK 16 Pasca-Posted & Lock `put_fixed_asset` (`T-24`, `K-22`) — SELESAI

#### [x] Sub-Task 1.4A (`K-22`) — Tambahkan `c.lock_transaction_key(f"fixed-asset:{aid}")` pada `put_fixed_asset`
- **File Target:** [routes/fixed_asset_api.py:230-242](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L230-L242)
- **KODE LAMA (TARGET VERBATIM — `routes/fixed_asset_api.py:230-242`):**
```python
@router.put("/api/fixed-assets/{asset_id}")
def put_fixed_asset(asset_id: str, b: FixedAssetBody, user: dict = Depends(get_current_user)):
    with db() as c:
        aid = _resolve_asset_id(c, asset_id)
        c.execute(
            "SELECT COUNT(*) FROM depreciation_schedule WHERE asset_id=? AND status='POSTED'", (aid,)
        )
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/fixed_asset_api.py:230-243`):**
```python
@router.put("/api/fixed-assets/{asset_id}")
def put_fixed_asset(asset_id: str, b: FixedAssetBody, user: dict = Depends(get_current_user)):
    with db() as c:
        aid = _resolve_asset_id(c, asset_id)
        c.lock_transaction_key(f"fixed-asset:{aid}")
        c.execute(
            "SELECT COUNT(*) FROM depreciation_schedule WHERE asset_id=? AND status='POSTED'", (aid,)
        )
```
- **Guardrail Verifikasi Sub-Task 1.4A:** Stop setelah edit ini, panggil `read_file` pada `routes/fixed_asset_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 1.4B**.

---

#### [x] Sub-Task 1.4B (`T-24`) — Perhitungan Sisa Bulan (`remaining_months`) & Switch-Over Garis Lurus Tahun Terakhir pada `generate_schedule`
- **File Target:** [routes/fixed_asset_api.py:385-452](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L385-L452)
- **Konteks Sub-Task 1.4B:** Saat `generate_schedule` dipanggil ulang ketika sudah ada $K$ baris berstatus `'POSTED'`, jumlah bulan baru yang boleh dijadwalkan adalah `remaining_months = max(0, total_months - posted_count)` (bukan `total_months` penuh), dan pada metode `DB` / `SALDO_MENURUN`, setiap awal tahun buku (`(posted_count + i) % 12 == 0`), bandingkan beban bulanan DDB `Decimal(nb) * 2 / Decimal(total_months)` dengan beban garis lurus sisa umur `Decimal(max(0, nb - nilai_residu)) / Decimal(remaining_months - i)` (switch-over PSAK 16 agar tidak terjadi lonjakan 13× pada bulan terakhir).
- **KODE LAMA (TARGET VERBATIM — `routes/fixed_asset_api.py:390-445`):**
```python
            c.execute(
                "SELECT COALESCE(SUM(beban_penyusutan),0), MAX(periode) "
                "FROM depreciation_schedule WHERE asset_id=? AND status='POSTED'", (aid,)
            )
            r = c.fetchone_raw()
            posted_dep  = r[0] if (r and r[0] is not None) else 0
            last_posted = r[1] if (r and r[1] is not None) else None
...
            total_months = umur * 12
            schedules, nb, akm = [], nilai_buku_skrg, akumulasi_berjalan
            beban_per_bulan_db = 0
            for i in range(total_months):
                if nb <= nilai_residu:
                    break
                if is_declining_balance and i % 12 == 0:
                    # PSAK 16 Double Declining Balance: tarif 2 / umur_ekonomis per tahun, proporsional bulanan
                    beban_per_bulan_db = int(
                        (Decimal(nb) * Decimal(2) / Decimal(total_months)).quantize(
                            Decimal('1'), rounding=ROUND_HALF_UP
                        )
                    )
                    if beban_per_bulan_db <= 0:
                        beban_per_bulan_db = 1

                is_last_month = (i == total_months - 1)
                sisa_susut = max(0, nb - nilai_residu)
                beban_bulan = beban_per_bulan_db if is_declining_balance else beban_per_bulan_sl
                beban    = sisa_susut if is_last_month else min(beban_bulan, sisa_susut)
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/fixed_asset_api.py:390-455`):**
```python
            c.execute(
                "SELECT COALESCE(SUM(beban_penyusutan),0), MAX(periode), COUNT(*) "
                "FROM depreciation_schedule WHERE asset_id=? AND status='POSTED'", (aid,)
            )
            r = c.fetchone_raw()
            posted_dep   = r[0] if (r and r[0] is not None) else 0
            last_posted  = r[1] if (r and r[1] is not None) else None
            posted_count = int(r[2] or 0) if (r and len(r) > 2 and r[2] is not None) else 0
...
            total_months = umur * 12
            remaining_months = max(0, total_months - posted_count)
            schedules, nb, akm = [], nilai_buku_skrg, akumulasi_berjalan
            beban_per_bulan_db = 0
            for i in range(remaining_months):
                if nb <= nilai_residu:
                    break
                if is_declining_balance and (i == 0 or (posted_count + i) % 12 == 0):
                    # PSAK 16 Double Declining Balance dengan switch-over ke Straight-Line saat SL sisa umur >= DDB
                    ddb_monthly = int(
                        (Decimal(nb) * Decimal(2) / Decimal(total_months)).quantize(
                            Decimal('1'), rounding=ROUND_HALF_UP
                        )
                    )
                    months_left = max(1, remaining_months - i)
                    sl_remaining = int(
                        (Decimal(max(0, nb - nilai_residu)) / Decimal(months_left)).quantize(
                            Decimal('1'), rounding=ROUND_HALF_UP
                        )
                    )
                    beban_per_bulan_db = max(1, ddb_monthly, sl_remaining)

                is_last_month = (i == remaining_months - 1)
                sisa_susut = max(0, nb - nilai_residu)
                beban_bulan = beban_per_bulan_db if is_declining_balance else beban_per_bulan_sl
                beban    = sisa_susut if is_last_month else min(beban_bulan, sisa_susut)
```
- **Guardrail Verifikasi Sub-Task 1.4B:** Stop setelah edit ini, panggil `read_file` pada `routes/fixed_asset_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TIER 2**.

---

## [x] TIER 2 — MENENGAH-SULIT (CONCURRENCY LOCK ORDERING, ATOMIC CAS `rowcount == 1`, & STATE MACHINE — DIPECAH PER MODUL)

---

### [x] TASK 2.1 — Customer DP Concurrency & Monetary Guard (`K-05`, `K-06`, `T-03`)

#### [x] Sub-Task 2.1A (`K-05` & `T-03` Bagian `_post_dp_core`) — Guard Batas Atas `potongan_pph_sen < nominal_total_sen` & Atomic `WHERE status = 'DRAFT'`
- **File Target:** [routes/customer_dp_api.py:735-762,831-839](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L735-L762)
- **KODE LAMA (TARGET VERBATIM — `routes/customer_dp_api.py:755-760` & `:831-839`):**
```python
    # Hitung kas bersih yang masuk rekening
    net_bank_sen = nominal_total_sen - potongan_pph_sen
```
```python
    c.execute(
        """UPDATE payment_in_header
           SET status = 'POSTED', anchor_2 = 'OPEN', journal_kode = ?,
               tanggal = ?, payment_method_kode = ?, bank_account_kode = ?,
               no_ref_eksternal = ?, link_02 = ?
           WHERE kode = ?""",
        (jnl_kode, tanggal_bayar, payment_method, bank_account, ref_eksternal, updated_link_02, dp_kode),
    )
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/customer_dp_api.py:755-765` & `:831-843`):**
```python
    if potongan_pph_sen < 0:
        raise HTTPException(400, "Potongan PPh tidak boleh negatif.")
    if potongan_pph_sen >= nominal_total_sen:
        raise HTTPException(400, "Potongan PPh tidak boleh sama dengan atau melebihi nominal total DP.")

    # Hitung kas bersih yang masuk rekening
    net_bank_sen = nominal_total_sen - potongan_pph_sen
```
```python
    c.execute(
        """UPDATE payment_in_header
           SET status = 'POSTED', anchor_2 = 'OPEN', journal_kode = ?,
               tanggal = ?, payment_method_kode = ?, bank_account_kode = ?,
               no_ref_eksternal = ?, link_02 = ?
           WHERE kode = ? AND status = 'DRAFT'""",
        (jnl_kode, tanggal_bayar, payment_method, bank_account, ref_eksternal, updated_link_02, dp_kode),
    )
    if c.rowcount != 1:
        raise HTTPException(409, f"DP '{dp_kode}' sudah diposting atau berubah status secara konkuren.")
```
- **Guardrail Verifikasi Sub-Task 2.1A:** Stop setelah edit ini, panggil `read_file` pada `routes/customer_dp_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 2.1B**.

---

#### [x] Sub-Task 2.1B (`K-06`) — Lock Target `sales_invoices` & Validasi Kecocokan Customer di `_apply_dp_core`
- **File Target:** [routes/customer_dp_api.py:933-945](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L933-L945)
- **KODE LAMA (TARGET VERBATIM — `routes/customer_dp_api.py:933-945`):**
```python
    if target_inv:
        inv = row(c.execute(
            "SELECT * FROM sales_invoices WHERE kode=? AND branch_id=?",
            (target_inv, current_branch),
        ).fetchone())
        if not inv:
            raise HTTPException(404, f"Invoice penjualan '{target_inv}' tidak ditemukan di cabang ini.")
        if inv["status"] == "VOID":
            raise HTTPException(400, f"Invoice '{target_inv}' sudah VOID.")
        if inv["status"] == "LUNAS":
            raise HTTPException(400, f"Invoice '{target_inv}' sudah LUNAS.")
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/customer_dp_api.py:933-951`):**
```python
    if target_inv:
        c.lock_transaction_key(f"sales-invoice:{target_inv}")
        inv = row(c.execute(
            "SELECT * FROM sales_invoices WHERE kode=? AND branch_id=?",
            (target_inv, current_branch),
        ).fetchone())
        if not inv:
            raise HTTPException(404, f"Invoice penjualan '{target_inv}' tidak ditemukan di cabang ini.")
        if inv.get("customer_kode") != dp_hdr.get("customer_kode"):
            raise HTTPException(
                400,
                f"Customer pada DP ({dp_hdr.get('customer_kode')}) tidak cocok dengan customer pada invoice ({inv.get('customer_kode')}).",
            )
        if inv["status"] == "VOID":
            raise HTTPException(400, f"Invoice '{target_inv}' sudah VOID.")
        if inv["status"] == "LUNAS":
            raise HTTPException(400, f"Invoice '{target_inv}' sudah LUNAS.")
```
- **Guardrail Verifikasi Sub-Task 2.1B:** Stop setelah edit ini, panggil `read_file` pada `routes/customer_dp_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 2.1C**.

---

#### [x] Sub-Task 2.1C (`T-03`) — Atomic Status Guard `rowcount == 1` pada `_void_dp_core`, `_resolve_dp_core`, & Guard `anchor_1 == 'DP'` pada `void_down_payment`
- **File Target:** [routes/customer_dp_api.py:1345-1350,1458-1463,1506-1511,1591-1596,1791-1808](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L1345-L1350)
- **KODE LAMA (TARGET VERBATIM — `routes/customer_dp_api.py:1346-1349`, `:1459-1462`, `:1507-1510`, `:1592-1595`, `:1795-1803`):**
```python
# _void_dp_core (:1346-1349):
    c.execute(
        "UPDATE payment_in_header SET status='VOID', anchor_2='RESOLVED' WHERE kode=?",
        (dp_kode,),
    )
# _resolve_dp_core (:1459-1462, :1507-1510, :1592-1595):
            c.execute(
                "UPDATE payment_in_header SET status='VOID', anchor_2='RESOLVED' WHERE kode=?",
                (b.dp_kode,),
            )
...
        c.execute(
            "UPDATE payment_in_header SET status=?, anchor_2='RESOLVED' WHERE kode=?",
            (new_status, b.dp_kode),
        )
# void_down_payment (:1795-1803):
        if not dp_hdr:
            raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
```
- **KODE BARU (REPLACEMENT VERBATIM):**
```python
# _void_dp_core:
    c.execute(
        "UPDATE payment_in_header SET status='VOID', anchor_2='RESOLVED' WHERE kode=? AND status != 'VOID'",
        (dp_kode,),
    )
    if c.rowcount != 1:
        raise HTTPException(409, f"DP '{dp_kode}' sudah dibatalkan secara konkuren.")

# _resolve_dp_core (pada ketiga titik UPDATE 1459, 1507, 1592):
    c.execute(
        "UPDATE payment_in_header SET status=?, anchor_2='RESOLVED' WHERE kode=? AND anchor_2='NEEDS_RESOLUTION'",
        (..., b.dp_kode),
    )
    if c.rowcount != 1:
        raise HTTPException(409, f"DP '{b.dp_kode}' sudah diselesaikan secara konkuren.")

# void_down_payment:
        if not dp_hdr or dp_hdr.get("anchor_1") != "DP":
            raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
```
- **Guardrail Verifikasi Sub-Task 2.1C:** Stop setelah edit ini, panggil `read_file` pada `routes/customer_dp_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 2.2**.

---

### [x] TASK 2.2 — Penyeragaman Lock Key Petty Cash & Eliminasi Correlated `EXISTS` (`K-07`, `T-06`)

#### [x] Sub-Task 2.2A (`K-07`) — Penyeragaman `holder_lock` antara `refund_global` dan `pertanggungjawaban` + Lock `disburse_petty_cash` & `del_petty_cash`
- **File Target:** [routes/petty_cash_api.py:1145-1155,1284-1286,1643-1646,1718-1721,1851-1860](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1643-L1646)
- **Konteks Sub-Task 2.2A:** `pertanggungjawaban` (baris 1284) memakai `holder_lock = pemegang_emp or pemegang_worker` sedangkan `refund_global` (baris 1644) memakai `f"EMP:{b.pemegang_employee_kode}" if b.pemegang_employee_kode else f"WRK:{b.pemegang_worker_kode}"`. Seragamkan keduanya ke format ber-prefix `EMP:{kode}` / `WRK:{kode}` agar tidak pernah bentrok jika ada kode karyawan & pekerja serupa dan agar `pertanggungjawaban` serta `refund_global` mengambil advisory lock yang **100% identik**! Tambahkan pula guard `AND status IN ('OUTSTANDING', 'PARTIAL')` + `if c.rowcount != 1: raise HTTPException(409, ...)` di `refund_global:1719` serta `c.lock_transaction_key` di `disburse_petty_cash` dan `del_petty_cash`.
- **KODE LAMA (TARGET VERBATIM — `routes/petty_cash_api.py:1284-1285` & `:1719`):**
```python
            holder_lock = pemegang_emp or pemegang_worker
            c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")
```
```python
                c.execute("UPDATE petty_cash SET status=? WHERE index_id=?", (new_status, doc['index_id']))
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/petty_cash_api.py:1284-1285` & `:1719-1725`):**
```python
            holder_lock = f"EMP:{pemegang_emp}" if pemegang_emp else f"WRK:{pemegang_worker}"
            c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")
```
```python
                c.execute(
                    "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=? AND status IN ('OUTSTANDING', 'PARTIAL')",
                    (new_status, doc['index_id'], branch_id),
                )
                if c.rowcount != 1:
                    raise HTTPException(409, f"Status kasbon '{doc['index_id']}' berubah secara konkuren.")
```
- **KODE LAMA (TARGET VERBATIM — `routes/petty_cash_api.py:1851-1860`):**
```python
@router.delete("/{index_id}")
def del_petty_cash(index_id: str, user: dict = Depends(get_current_user)):
    actor = _actor_username(user)
    with db() as c:
        pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone())
        if not pc:
            raise HTTPException(404, "Transaksi tidak ditemukan.")
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/petty_cash_api.py:1851-1864`):**
```python
@router.delete("/{index_id}")
def del_petty_cash(index_id: str, user: dict = Depends(get_current_user)):
    actor = _actor_username(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"petty-cash-doc:{branch_id}:{index_id}")
        pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone())
        if not pc:
            raise HTTPException(404, "Transaksi tidak ditemukan.")
        holder_lock = f"EMP:{pc['employee_kode']}" if pc.get("employee_kode") else f"WRK:{pc.get('worker_kode')}"
        c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")
```
- **Guardrail Verifikasi Sub-Task 2.2A:** Stop setelah edit ini, panggil `read_file` pada `routes/petty_cash_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 2.2B**.

---

#### [x] Sub-Task 2.2B (`T-06`) — Eliminasi Correlated `EXISTS` pada `get_petty_cash_summary`
- **File Target:** [routes/petty_cash_api.py:477-520](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L477-L520)
- **Konteks Sub-Task 2.2B:** Ganti correlated `EXISTS (SELECT 1 FROM petty_cash_lines pcl_sub ...)` di `base_condition` dengan CTE pra-agregasi `unreconciled_refund_pc AS (SELECT DISTINCT pcl_sub.petty_cash_index_id FROM petty_cash_lines pcl_sub JOIN journal_header jh_sub ON jh_sub.kode = pcl_sub.no_nota LEFT JOIN bank_statements bs_sub ON bs_sub.status='POSTED' AND bs_sub.branch_id=? AND bs_sub.ref_module='journal' AND bs_sub.ref_kode=jh_sub.kode WHERE COALESCE(pcl_sub.link_02, '') = 'REFUND' AND bs_sub.index_id IS NULL)` lalu `LEFT JOIN unreconciled_refund_pc urp ON urp.petty_cash_index_id = pc.index_id`.
- **Guardrail Verifikasi Sub-Task 2.2B:** Stop setelah edit ini, panggil `read_file` pada `routes/petty_cash_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 2.3**.

---

### [x] TASK 2.3 — Payroll Concurrency Lock Ordering, Sub-Sen Guard, & Kasbon TOCTOU (`K-09`, `T-10`, `T-09`, `K-20`, `K-19`)

#### [x] Sub-Task 2.3A (`K-09`, `T-10`, `T-09`) — Pengurutan Deterministik `sorted(...)` Lock Target & Guard Sub-Sen `to_sen(line.nominal) <= 0` di `payroll_payment_service.py`
- **File Target:** [payroll/services/payroll_payment_service.py:503-526,588-606](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py#L503-L526)
- **KODE LAMA (TARGET VERBATIM — `payroll/services/payroll_payment_service.py:510-515` & `:588-594`):**
```python
        for line in body.lines:
            target_key, target_kode = _target(line)
            c.lock_transaction_key(f"payroll-doc:{target_kode}")
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{target_key}:{target_kode}:{line.line_id}")
            target = _line_nominal(c, target_key, target_kode, line.line_id)
```
```python
        for allocation in lines:
            target_key = next(key for key in _TARGETS if allocation.get(key))
            source_kode = allocation[target_key]
            c.lock_transaction_key(f"payroll-doc:{source_kode}")
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{target_key}:{source_kode}:{allocation['line_id']}")
            target = _line_nominal(c, target_key, source_kode, allocation['line_id'])
```
- **KODE BARU (REPLACEMENT VERBATIM — `payroll/services/payroll_payment_service.py:510-525` & `:588-603`):**
```python
        # Kunci seluruh dokumen & baris target dalam urutan kanonik sorted() untuk mencegah deadlock AB-BA
        lock_targets = sorted({
            (_target(line)[0], _target(line)[1], int(line.line_id))
            for line in body.lines
        })
        for t_key, t_kode, t_lid in lock_targets:
            c.lock_transaction_key(f"payroll-doc:{t_kode}")
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{t_key}:{t_kode}:{t_lid}")

        for line in body.lines:
            if to_sen(line.nominal) <= 0:
                raise HTTPException(400, "Nominal alokasi setiap baris pembayaran harus minimal Rp 0,01 (1 sen).")
            target_key, target_kode = _target(line)
            target = _line_nominal(c, target_key, target_kode, line.line_id)
```
```python
        # Kunci seluruh dokumen & baris alokasi dalam urutan kanonik sorted() untuk mencegah deadlock AB-BA
        alloc_lock_targets = sorted({
            (next(key for key in _TARGETS if a.get(key)), a[next(key for key in _TARGETS if a.get(key))], int(a['line_id']))
            for a in lines
        })
        for t_key, s_kode, t_lid in alloc_lock_targets:
            c.lock_transaction_key(f"payroll-doc:{s_kode}")
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{t_key}:{s_kode}:{t_lid}")

        for allocation in lines:
            target_key = next(key for key in _TARGETS if allocation.get(key))
            source_kode = allocation[target_key]
            target = _line_nominal(c, target_key, source_kode, allocation['line_id'])
```
- **Guardrail Verifikasi Sub-Task 2.3A:** Stop setelah edit ini, panggil `read_file` pada `payroll/services/payroll_payment_service.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 2.3B**.

---

#### [x] Sub-Task 2.3B (`K-20`) — Lock Penomoran Draft `_generate_draft_gaji_mingguan_kode`
- **File Target:** [payroll/services/gaji_mingguan_service.py:33-50](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py#L33-L50)
- **KODE LAMA (TARGET VERBATIM — `payroll/services/gaji_mingguan_service.py:33-42`):**
```python
def _generate_draft_gaji_mingguan_kode(c, transaction_date: str = None) -> str:
    """Generate nomor draf sementara: DFT-GJM-YYMM-XXX (Off-Balance Sheet, TANPA membakar counter numbering_rules)."""
    date_clean = (transaction_date or get_current_date_str()).replace("-", "")
    yymm = date_clean[2:6]
    prefix_draft = f"DFT-GJM-{yymm}-"
    max_row = c.execute(
        "SELECT kode FROM gaji_mingguan_header WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
        (f"{prefix_draft}%",)
    ).fetchone()
```
- **KODE BARU (REPLACEMENT VERBATIM — `payroll/services/gaji_mingguan_service.py:33-43`):**
```python
def _generate_draft_gaji_mingguan_kode(c, transaction_date: str = None) -> str:
    """Generate nomor draf sementara: DFT-GJM-YYMM-XXX (Off-Balance Sheet, TANPA membakar counter numbering_rules)."""
    date_clean = (transaction_date or get_current_date_str()).replace("-", "")
    yymm = date_clean[2:6]
    c.lock_transaction_key(f"gjm-draft-seq:{yymm}")
    prefix_draft = f"DFT-GJM-{yymm}-"
    max_row = c.execute(
        "SELECT kode FROM gaji_mingguan_header WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
        (f"{prefix_draft}%",)
    ).fetchone()
```
- **Guardrail Verifikasi Sub-Task 2.3B:** Stop setelah edit ini, panggil `read_file` pada `payroll/services/gaji_mingguan_service.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 2.3C**.

---

#### [x] Sub-Task 2.3C (`K-19`) — Tutup Celah TOCTOU `put_kasbon` vs `disburse_kasbon`
- **File Target:** [payroll/services/kasbon_service.py:319-330,365-372](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py#L365-L372)
- **Konteks Sub-Task 2.3C:** Panggil `c.lock_transaction_key(f"kasbon:{kode}")` **sebelum** `kb = KasbonRepository.get_by_kode(c, kode)` pada `put_kasbon` (baris 320) dan `disburse_kasbon` (baris 366) sehingga `put_kasbon` dan `disburse_kasbon` tidak pernah membaca snapshot `kb['nominal']` yang basi.
- **KODE LAMA (TARGET VERBATIM — `payroll/services/kasbon_service.py:319-323` & `:365-368`):**
```python
    @staticmethod
    def put_kasbon(c, kode: str, b, actor: str = 'system'):
        kb = KasbonRepository.get_by_kode(c, kode)
```
```python
    @staticmethod
    def disburse_kasbon(c, kode: str, b=None, actor: str = 'system'):
        kb = KasbonRepository.get_by_kode(c, kode)
```
- **KODE BARU (REPLACEMENT VERBATIM — `payroll/services/kasbon_service.py:319-324` & `:365-369`):**
```python
    @staticmethod
    def put_kasbon(c, kode: str, b, actor: str = 'system'):
        c.lock_transaction_key(f"kasbon:{kode}")
        kb = KasbonRepository.get_by_kode(c, kode)
```
```python
    @staticmethod
    def disburse_kasbon(c, kode: str, b=None, actor: str = 'system'):
        c.lock_transaction_key(f"kasbon:{kode}")
        kb = KasbonRepository.get_by_kode(c, kode)
```
- **Guardrail Verifikasi Sub-Task 2.3C:** Stop setelah edit ini, panggil `read_file` pada `payroll/services/kasbon_service.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 2.4**.

---

### [x] TASK 2.4 — Lock & Atomic CAS Guard pada Inventory Return, Stocktake, PO, POS, Transactions, & Valuation Init (`K-23`, `T-19`, `T-30`, `K-21`, `R-04`)

#### [x] Sub-Task 2.4A (`K-23`) — Lock & Atomic `rowcount == 1` pada `void_project_material_return` & `void_stocktake`
- **File Target:** [routes/inventory_return_api.py:331-351,406-412](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_return_api.py#L331-L412) dan [routes/inventory_api.py:1961-1975](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1961-L1975)
- **KODE LAMA (TARGET VERBATIM — `routes/inventory_return_api.py:331-339` & `:406-411`):**
```python
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)

        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode=?", (mv_kode,)
        ).fetchone())
```
```python
        now = get_current_time_str()
        c.execute(
            "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=? WHERE kode=?",
            (TransactionStatus.VOID.value, void_reason, now, actor, mv_kode),
        )
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/inventory_return_api.py:331-340` & `:406-414`):**
```python
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"inv-movement:{mv_kode}")

        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode=?", (mv_kode,)
        ).fetchone())
```
```python
        now = get_current_time_str()
        c.execute(
            "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=? WHERE kode=? AND branch_id=? AND status='POSTED'",
            (TransactionStatus.VOID.value, void_reason, now, actor, mv_kode, branch_id),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Retur material proyek sudah di-void atau berubah status secara konkuren.")
```
- **KODE LAMA (TARGET VERBATIM — `routes/inventory_api.py:1964-1972`):**
```python
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        now = get_current_time_str()

        c.execute("SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/inventory_api.py:1964-1973`):**
```python
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        now = get_current_time_str()
        c.lock_transaction_key(f"inv-stocktake:{kode}")

        c.execute("SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
```
- **Guardrail Verifikasi Sub-Task 2.4A:** Stop setelah edit ini, panggil `read_file` pada kedua berkas, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 2.4B**.

---

#### [x] Sub-Task 2.4B (`T-19`) — Concurrency Lock & Status CAS Guard pada `routes/purchase_order_api.py`
- **File Target:** [routes/purchase_order_api.py:156-295](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_order_api.py#L156-L295)
- **Konteks Sub-Task 2.4B:** Tambahkan `c.lock_transaction_key(f"po:{kode}")` sebelum `SELECT * FROM purchase_orders` pada `update_purchase_order` (baris 162), `delete_purchase_order` (baris 239), `post_purchase_order` (baris 258), dan `void_purchase_order` (baris 281); serta tambahkan `AND status='DRAFT'` + `if c.rowcount != 1: raise HTTPException(409, ...)` pada `UPDATE`/`DELETE` di `update_purchase_order`, `delete_purchase_order`, `post_purchase_order`, dan `AND status != 'VOID'` + `if c.rowcount != 1: raise HTTPException(409, ...)` pada `void_purchase_order`.
- **KODE LAMA (TARGET VERBATIM — `routes/purchase_order_api.py:255-295`):**
```python
@router.post("/purchase/orders/{kode}/post")
def post_purchase_order(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, f"PO '{kode}' tidak ditemukan.")
        if po["status"] != "DRAFT":
            raise HTTPException(400, f"Hanya PO berstatus DRAFT yang dapat diposting (status saat ini: {po['status']}).")
        ...
        c.execute("UPDATE purchase_orders SET status='OUTSTANDING' WHERE kode=? AND branch_id=?", (kode, branch_id))
        ...
@router.post("/purchase/orders/{kode}/void")
def void_purchase_order(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        ...
        c.execute("UPDATE purchase_orders SET status='VOID' WHERE kode=? AND branch_id=?", (kode, branch_id))
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/purchase_order_api.py:post_purchase_order` & `void_purchase_order`):**
```python
@router.post("/purchase/orders/{kode}/post")
def post_purchase_order(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, f"PO '{kode}' tidak ditemukan.")
        if po["status"] != "DRAFT":
            raise HTTPException(400, f"Hanya PO berstatus DRAFT yang dapat diposting (status saat ini: {po['status']}).")
        ...
        c.execute("UPDATE purchase_orders SET status='OUTSTANDING' WHERE kode=? AND branch_id=? AND status='DRAFT'", (kode, branch_id))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")
        ...
@router.post("/purchase/orders/{kode}/void")
def void_purchase_order(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        ...
        c.execute("UPDATE purchase_orders SET status='VOID' WHERE kode=? AND branch_id=? AND status != 'VOID'", (kode, branch_id))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah dibatalkan secara konkuren.")
```
- **Guardrail Verifikasi Sub-Task 2.4B:** Stop setelah edit ini (termasuk `lock_transaction_key(f"po:{kode}")` pada `update_purchase_order:162` dan `delete_purchase_order:239`), panggil `read_file` pada `routes/purchase_order_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 2.4C**.

---

#### [x] Sub-Task 2.4C (`T-30`, `K-21`, `R-04`) — Lock `transactions_api.py`, `begin_write()` POS `direct_sales_api.py`, & `ON CONFLICT DO NOTHING` di `get_or_create_valuation`
- **File Target:**
  1. [routes/transactions_api.py:338-346,378-388](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py#L378-L388) (`T-30`)
  2. [routes/direct_sales_api.py:257-264](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L257-L264) (`K-21`)
  3. [core/inventory_valuation.py:138-161,428-431](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L138-L161) (`R-04`)
- **KODE LAMA (TARGET VERBATIM 1 — `routes/transactions_api.py:378-388`):**
```python
@router.delete("/api/transactions/{id}")
def del_transaction(id: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") or user.get("user_id") or "system"
    with db() as c:
        branch_id = get_current_branch_id(c)
        h = row(c.execute(
            "SELECT kode, modul, is_void, tanggal, source_type, source_kode FROM journal_header WHERE kode=? AND branch_id=?",
            (id, branch_id),
        ).fetchone())
```
- **KODE BARU (REPLACEMENT VERBATIM 1 — `routes/transactions_api.py:378-389`):**
```python
@router.delete("/api/transactions/{id}")
def del_transaction(id: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") or user.get("user_id") or "system"
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"journal:{id}")
        h = row(c.execute(
            "SELECT kode, modul, is_void, tanggal, source_type, source_kode FROM journal_header WHERE kode=? AND branch_id=?",
            (id, branch_id),
        ).fetchone())
```
- **KODE LAMA (TARGET VERBATIM 2 — `routes/direct_sales_api.py:257-263`):**
```python
    with db() as c:
        def _do_action():
            branch_id = get_current_branch_id(c)
            actor = user.get("username", "system") if isinstance(user, dict) else "system"
            now_str = get_current_time_str()
            check_period_lock(c, b.tanggal)
```
- **KODE BARU (REPLACEMENT VERBATIM 2 — `routes/direct_sales_api.py:257-264`):**
```python
    with db() as c:
        def _do_action():
            c.begin_write()
            branch_id = get_current_branch_id(c)
            actor = user.get("username", "system") if isinstance(user, dict) else "system"
            now_str = get_current_time_str()
            check_period_lock(c, b.tanggal)
```
- **KODE LAMA (TARGET VERBATIM 3 — `core/inventory_valuation.py:138-161`):**
```python
def get_or_create_valuation(c, item_kode: str, branch_id: int) -> dict:
    rec = row(c.execute(
        "SELECT inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version "
        "FROM inv_valuation_balances WHERE inv_item_kode = ? AND branch_id = ?",
        (item_kode, branch_id)
    ).fetchone())
    if not rec:
        c.execute(
            "INSERT INTO inv_valuation_balances "
            "(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version) "
            "VALUES (?, ?, 0, 0, 1)",
            (item_kode, branch_id)
        )
        rec = {
            "inv_item_kode": item_kode,
            "branch_id": branch_id,
            "qty_on_hand": 0,
            "inventory_value_sen": 0,
            "version": 1,
        }
    return rec
```
- **KODE BARU (REPLACEMENT VERBATIM 3 — `core/inventory_valuation.py:138-161`):**
```python
def get_or_create_valuation(c, item_kode: str, branch_id: int) -> dict:
    rec = row(c.execute(
        "SELECT inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version "
        "FROM inv_valuation_balances WHERE inv_item_kode = ? AND branch_id = ?",
        (item_kode, branch_id)
    ).fetchone())
    if not rec:
        c.execute(
            "INSERT INTO inv_valuation_balances "
            "(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version) "
            "VALUES (?, ?, 0, 0, 1) "
            "ON CONFLICT(inv_item_kode, branch_id) DO NOTHING",
            (item_kode, branch_id)
        )
        rec = row(c.execute(
            "SELECT inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version "
            "FROM inv_valuation_balances WHERE inv_item_kode = ? AND branch_id = ?",
            (item_kode, branch_id)
        ).fetchone())
    return rec
```
- **Guardrail Verifikasi Sub-Task 2.4C:** Stop setelah edit ini, panggil `read_file` pada ketiga berkas, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TIER 3**.

---

## [x] TIER 3 — MENENGAH (ISOLASI CABANG, KONTRAK LAPORAN PDF, & GUARD TUTUP BUKU TAHUNAN)

---

### [x] TASK 3.1 — RAB Branch Resolution, Atomic Approve, & Guard Negatif Service (`K-28`, `T-41`)

#### [x] Sub-Task 3.1A (`K-28`, `T-41`) — Atomic `WHERE kode=? AND status='DRAFT'` di `rab/repositories.py`, Lock `delete_project`, & Guard Negatif `import_ahs_to_item` (SELESAI — TERBUKTI VERBATIM DARI DISK)
- **File Target:** [rab/repositories.py:208-215](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py#L208-L215), [rab/routes.py:140-152](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py#L140-L152), [rab/services.py:142-160](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py#L142-L160)
- **KODE LAMA (TARGET VERBATIM 1 — `rab/repositories.py:208-215`):**
```python
def approve_version(conn: sqlite3.Connection, version_kode: str, approved_by: int, catatan: Optional[str]) -> None:
    """Mengubah status versi RAB menjadi APPROVED dan mencatat waktu serta pelaku persetujuan."""
    now = get_current_time_str()
    sql = """
        UPDATE rab_version SET status='APPROVED', approved_by=?, approved_at=?, catatan=?, updated_at=?, updated_by=? WHERE kode=?
    """
    conn.execute(sql, (approved_by, now, catatan, now, approved_by, version_kode))
```
- **KODE BARU (REPLACEMENT VERBATIM 1 — `rab/repositories.py:208-218`):**
```python
def approve_version(conn: sqlite3.Connection, version_kode: str, approved_by: int, catatan: Optional[str]) -> None:
    """Mengubah status versi RAB menjadi APPROVED dan mencatat waktu serta pelaku persetujuan."""
    now = get_current_time_str()
    sql = """
        UPDATE rab_version SET status='APPROVED', approved_by=?, approved_at=?, catatan=?, updated_at=?, updated_by=?
        WHERE kode=? AND status='DRAFT'
    """
    conn.execute(sql, (approved_by, now, catatan, now, approved_by, version_kode))
    if conn.rowcount != 1:
        raise ValueError("Version sudah APPROVED atau berubah status secara konkuren")
```
- **KODE LAMA (TARGET VERBATIM 2 — `rab/routes.py:145-151`):**
```python
        try:
            existing = repo.get_project_by_kode(conn, project_kode)
            if not existing:
                raise HTTPException(status_code=404, detail="Project tidak ditemukan")
            repo.assert_rab_branch(existing['branch_id'], user['branch_id'])
            repo.delete_project(conn, project_kode)
```
- **KODE BARU (REPLACEMENT VERBATIM 2 — `rab/routes.py:145-152`):**
```python
        try:
            conn.lock_transaction_key(f"rab-project:{project_kode}")
            existing = repo.get_project_by_kode(conn, project_kode)
            if not existing:
                raise HTTPException(status_code=404, detail="Project tidak ditemukan")
            repo.assert_rab_branch(existing['branch_id'], user['branch_id'])
            repo.delete_project(conn, project_kode)
```
- **KODE LAMA (TARGET VERBATIM 3 — `rab/services.py:148-156`):**
```python
    ahs_komps = repo.get_ahs_komponen(conn, ahs_master_id)
    for k in ahs_komps:
        harga = harga_per_komponen.get(k['uraian'], 0)
        harga = int(harga)
        total = hitung_total_komponen(k['koefisien'], harga)
```
- **KODE BARU (REPLACEMENT VERBATIM 3 — `rab/services.py:148-160`):**
```python
    ahs_komps = repo.get_ahs_komponen(conn, ahs_master_id)
    for k in ahs_komps:
        harga = int(harga_per_komponen.get(k['uraian'], 0))
        koef = float(k['koefisien'] or 0)
        if harga < 0 or koef < 0:
            raise ValueError(f"Harga satuan atau koefisien komponen '{k['uraian']}' tidak boleh bernilai negatif")
        total = hitung_total_komponen(koef, harga)
```
- **Guardrail Verifikasi Sub-Task 3.1A:** Stop setelah edit ini, panggil `read_file` pada ketiga berkas RAB, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 3.2**.

---

### [x] TASK 3.2 — Report PDF Status Mapping `'APPROVED' -> 'POSTED'`, Scope Personel Cabang, `except HTTPException: raise`, & Cap 2000 `kodes` Slip-Klip (`K-25`, `K-26`, `T-29`, `T-43`)

#### [x] Sub-Task 3.2A (`K-25`, `T-29`) — Petakan Status RAB `'APPROVED' -> 'POSTED'`, Filter `branch_id` Anak RAB, & `except HTTPException: raise` di `preview_rab_estimate` (SELESAI — TERBUKTI VERBATIM DARI DISK)
- **File Target:** [routes/report_pdf_api.py:1248-1288,1334-1344,1380-1389](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1334-L1389)
- **KODE LAMA (TARGET VERBATIM — `routes/report_pdf_api.py:1333-1342` & `:1380-1388`):**
```python
    return {
        "branch": branch_ctx,
        "document": {
            "type": "RAB_ESTIMATE",
            "title": "Rencana Anggaran Biaya (RAB)",
            "subtitle": f"{version.get('nama_proyek')} (Versi {version.get('nomor_versi')})",
            "number": version['kode'],
            "date": get_current_date_str(),
            "status": version.get('status') or 'DRAFT',
```
```python
@router.get("/api/rab/versions/{version_kode}/pdf-preview")
def preview_rab_estimate(version_kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _rab_estimate_context(c, version_kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            return _rab_estimate_response(rendered, None, version_kode, "inline")
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/report_pdf_api.py:1333-1345` & `:1380-1391`):**
```python
    raw_rab_status = (version.get('status') or 'DRAFT').strip().upper()
    doc_status = "POSTED" if raw_rab_status == "APPROVED" else raw_rab_status
    return {
        "branch": branch_ctx,
        "document": {
            "type": "RAB_ESTIMATE",
            "title": "Rencana Anggaran Biaya (RAB)",
            "subtitle": f"{version.get('nama_proyek')} (Versi {version.get('nomor_versi')})",
            "number": version['kode'],
            "date": get_current_date_str(),
            "status": doc_status,
```
```python
@router.get("/api/rab/versions/{version_kode}/pdf-preview")
def preview_rab_estimate(version_kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _rab_estimate_context(c, version_kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            return _rab_estimate_response(rendered, None, version_kode, "inline")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")
```
- **Guardrail Verifikasi Sub-Task 3.2A:** Stop setelah edit ini, panggil `read_file` pada `routes/report_pdf_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 3.2B**.

---

#### [x] Sub-Task 3.2B (`K-25`, `K-26`, `T-43`) — Filter `bsl.is_void = 0`, Scope `employee`/`worker` Cabang+HQ, & Cap 2000 `kodes` Slip-Klip (SELESAI — TERBUKTI VERBATIM DARI DISK)
- **File Target:** [routes/report_pdf_api.py:1872-1875,2024-2055,2210-2222,3170-3195](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L1872-L1875)
- **KODE LAMA (TARGET VERBATIM 1 — `routes/report_pdf_api.py:1872-1875`):**
```python
            ) bs
            LEFT JOIN bank_statement_lines bsl ON bsl.statement_index_id = bs.index_id
            ORDER BY bs.tanggal ASC, bs.index_id ASC, bsl.id ASC
```
- **KODE BARU (REPLACEMENT VERBATIM 1 — `routes/report_pdf_api.py:1872-1875`):**
```python
            ) bs
            LEFT JOIN bank_statement_lines bsl ON bsl.statement_index_id = bs.index_id AND bsl.is_void = 0
            ORDER BY bs.tanggal ASC, bs.index_id ASC, bsl.id ASC
```
- **KODE LAMA (TARGET VERBATIM 2 — `routes/report_pdf_api.py:2211-2221`):**
```python
        elif scope == "hq_master":
            target_branch_id = get_head_branch_id(c)
            branch_col = config.get("branch_col", "branch_id")
            query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
            rows_db = c.execute(query, (target_branch_id,)).fetchall()
```
- **KODE BARU (REPLACEMENT VERBATIM 2 — `routes/report_pdf_api.py:2211-2224`):**
```python
        elif scope == "hq_master":
            target_branch_id = get_head_branch_id(c)
            branch_col = config.get("branch_col", "branch_id")
            if domain in ("employee", "worker") and branch_id != target_branch_id:
                query = f"{select_sql} WHERE {branch_col} IN (?, ?) ORDER BY {config['order']}"
                rows_db = c.execute(query, (branch_id, target_branch_id)).fetchall()
            else:
                query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
                rows_db = c.execute(query, (target_branch_id,)).fetchall()
```
- **KODE LAMA (TARGET VERBATIM 3 — `routes/report_pdf_api.py:3170-3193`):**
```python
    if has_kodes:
        rows = []
        unique_kodes = list(dict.fromkeys(kode_list))
        for chunk in iter_chunks(unique_kodes, 500):
```
```python
        if start_date and start_date.strip() and end_date and end_date.strip():
            conditions.append("pi.tanggal >= ? AND pi.tanggal <= ?")
            params.extend([start_date.strip(), end_date.strip()])
```
- **KODE BARU (REPLACEMENT VERBATIM 3 — `routes/report_pdf_api.py:3170-3198`):**
```python
    if has_kodes:
        rows = []
        unique_kodes = list(dict.fromkeys(kode_list))
        if len(unique_kodes) > 2000:
            raise HTTPException(400, "Maksimal 2.000 kode nota per permintaan cetak Slip Klip.")
        for chunk in iter_chunks(unique_kodes, 500):
```
```python
        if start_date and start_date.strip() and end_date and end_date.strip():
            _validate_pdf_register_date_range(start_date.strip(), end_date.strip())
            conditions.append("pi.tanggal >= ? AND pi.tanggal <= ?")
            params.extend([start_date.strip(), end_date.strip()])
```
- **Guardrail Verifikasi Sub-Task 3.2B:** Stop setelah edit ini, panggil `read_file` pada `routes/report_pdf_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 3.3**.

---

### [x] TASK 3.3 — Precondition Light Check Tutup Buku Tahunan & Konversi `tanggal LIKE ?` ke Range Tanggal (`T-32`, `S-25`)

#### [x] Sub-Task 3.3A (`T-32`) — Cek Dokumen `DRAFT` Baru & Exception `REVOKED` di `_validate_annual_preconditions_light` (SELESAI — TERBUKTI VERBATIM DARI DISK)
- **File Target:** [routes/annual_closing_routes.py:194-228](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L194-L228)
- **KODE LAMA (TARGET VERBATIM — `routes/annual_closing_routes.py:199-216`):**
```python
    unapproved_exc = c.execute(
        "SELECT COUNT(*) FROM period_close_exceptions "
        "WHERE periode BETWEEN ? AND ? AND branch_id = ? "
        "AND status IN ('PENDING', 'REJECTED')",
        (expected_periods[0], expected_periods[-1], branch_id),
    ).fetchone_raw()[0]
    if int(unapproved_exc or 0) > 0:
        raise HTTPException(
            400,
            f"Terdapat {unapproved_exc} exception tutup periode yang belum disetujui pada tahun {fiscal_year}.",
        )
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/annual_closing_routes.py:199-232`):**
```python
    unapproved_exc = c.execute(
        "SELECT COUNT(*) FROM period_close_exceptions "
        "WHERE periode BETWEEN ? AND ? AND branch_id = ? "
        "AND status IN ('PENDING', 'REJECTED', 'REVOKED')",
        (expected_periods[0], expected_periods[-1], branch_id),
    ).fetchone_raw()[0]
    if int(unapproved_exc or 0) > 0:
        raise HTTPException(
            400,
            f"Terdapat {unapproved_exc} exception tutup periode berstatus PENDING/REJECTED/REVOKED pada tahun {fiscal_year}.",
        )

    y_start, y_end = f"{fiscal_year}-01-01", f"{fiscal_year}-12-31"
    draft_cnt = c.execute(
        """SELECT
            (SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT') +
            (SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING') +
            (SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT')
        """,
        (y_start, y_end, branch_id) * 4,
    ).fetchone_raw()[0]
    if int(draft_cnt or 0) > 0:
        raise HTTPException(400, f"Terdapat {draft_cnt} dokumen DRAFT/PENDING baru pada tahun {fiscal_year}.")
```
- **Guardrail Verifikasi Sub-Task 3.3A:** Stop setelah edit ini, panggil `read_file` pada `routes/annual_closing_routes.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 3.3B**.

---

#### [x] Sub-Task 3.3B (`S-25`) — Konversi 9 Query `tanggal LIKE ?` Menjadi Range `>= month_start_date AND <= period_end_date` di `evaluate_period_checklist` (SELESAI — TERBUKTI VERBATIM DARI DISK)
- **File Target:** [routes/period_routes.py:200-255,290-296](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py#L200-L255)
- **KODE LAMA (TARGET VERBATIM — `routes/period_routes.py:201-254` & `:290-295`):**
```python
    c.execute("SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake LIKE ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (f"{periode}%", branch_id))
    draft_st = c.fetchone_raw()[0]
    if draft_st > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_st} dokumen Stock Opname berstatus DRAFT."})

    c.execute("SELECT COUNT(*) FROM payment_in_header WHERE tanggal LIKE ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (f"{periode}%", branch_id))
    draft_pi = c.fetchone_raw()[0]
    if draft_pi > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_pi} dokumen Penerimaan Pembayaran (Payment In) berstatus DRAFT."})

    c.execute("SELECT COUNT(*) FROM payment_out_header WHERE tanggal LIKE ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (f"{periode}%", branch_id))
    draft_po = c.fetchone_raw()[0]
    if draft_po > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_po} dokumen Pengeluaran Pembayaran (Payment Out) berstatus DRAFT."})

    # DP menggantung: Uang Muka dengan proyek non-aktif yang belum diselesaikan (Forfeit / Refund)
    c.execute(
        "SELECT COUNT(*) FROM payment_in_header WHERE tanggal LIKE ? AND branch_id = ? AND anchor_1 = 'DP' AND anchor_2 = 'NEEDS_RESOLUTION'",
        (f"{periode}%", branch_id)
    )
    unresolved_dp = c.fetchone_raw()[0]
    if unresolved_dp > 0:
        pending_items.append({
            "category": "UNRESOLVED_DP",
            "message": (
                f"Terdapat {unresolved_dp} Uang Muka Pelanggan (DP) pada proyek non-aktif "
                f"yang belum diselesaikan (Forfeit / Refund). Selesaikan di halaman Uang Muka Pelanggan."
            )
        })

    c.execute("SELECT COUNT(*) FROM petty_cash WHERE tanggal LIKE ? AND branch_id = ? AND UPPER(status) = 'PENDING'", (f"{periode}%", branch_id))
    draft_pc = c.fetchone_raw()[0]
    if draft_pc > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_pc} pengajuan Kas Kecil berstatus PENDING."})

    c.execute("SELECT COUNT(*) FROM upah_header WHERE tanggal LIKE ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (f"{periode}%", branch_id))
    draft_up = c.fetchone_raw()[0]
    if draft_up > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_up} dokumen Upah Tukang berstatus DRAFT."})

    c.execute("SELECT COUNT(*) FROM gaji_header WHERE (tanggal LIKE ? OR periode = ?) AND branch_id = ? AND UPPER(status) = 'DRAFT'", (f"{periode}%", periode, branch_id))
    draft_gj = c.fetchone_raw()[0]
    if draft_gj > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_gj} dokumen Gaji Bulanan berstatus DRAFT."})

    c.execute("SELECT COUNT(*) FROM gaji_mingguan_header WHERE tanggal LIKE ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (f"{periode}%", branch_id))
    draft_gm = c.fetchone_raw()[0]
    if draft_gm > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_gm} dokumen Gaji Mingguan berstatus DRAFT."})
```
```python
    unreconciled_bs_rows = rows(c.execute("""
        SELECT index_id, tanggal, nominal, arah, keterangan 
        FROM bank_statements 
        WHERE (tanggal LIKE ? OR periode = ?) AND branch_id = ? 
        AND status = 'STAGING'
    """, (f"{periode}%", periode, branch_id)).fetchall())
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/period_routes.py:201-254` & `:290-296`):**
```python
    c.execute("SELECT COUNT(*) FROM inv_stocktakes WHERE tgl_stocktake >= ? AND tgl_stocktake <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_st = c.fetchone_raw()[0]
    if draft_st > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_st} dokumen Stock Opname berstatus DRAFT."})

    c.execute("SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_pi = c.fetchone_raw()[0]
    if draft_pi > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_pi} dokumen Penerimaan Pembayaran (Payment In) berstatus DRAFT."})

    c.execute("SELECT COUNT(*) FROM payment_out_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_po = c.fetchone_raw()[0]
    if draft_po > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_po} dokumen Pengeluaran Pembayaran (Payment Out) berstatus DRAFT."})

    # DP menggantung: Uang Muka dengan proyek non-aktif yang belum diselesaikan (Forfeit / Refund)
    c.execute(
        "SELECT COUNT(*) FROM payment_in_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND anchor_1 = 'DP' AND anchor_2 = 'NEEDS_RESOLUTION'",
        (month_start_date, period_end_date, branch_id)
    )
    unresolved_dp = c.fetchone_raw()[0]
    if unresolved_dp > 0:
        pending_items.append({
            "category": "UNRESOLVED_DP",
            "message": (
                f"Terdapat {unresolved_dp} Uang Muka Pelanggan (DP) pada proyek non-aktif "
                f"yang belum diselesaikan (Forfeit / Refund). Selesaikan di halaman Uang Muka Pelanggan."
            )
        })

    c.execute("SELECT COUNT(*) FROM petty_cash WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'PENDING'", (month_start_date, period_end_date, branch_id))
    draft_pc = c.fetchone_raw()[0]
    if draft_pc > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_pc} pengajuan Kas Kecil berstatus PENDING."})

    c.execute("SELECT COUNT(*) FROM upah_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_up = c.fetchone_raw()[0]
    if draft_up > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_up} dokumen Upah Tukang berstatus DRAFT."})

    c.execute("SELECT COUNT(*) FROM gaji_header WHERE ((tanggal >= ? AND tanggal <= ?) OR periode = ?) AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, periode, branch_id))
    draft_gj = c.fetchone_raw()[0]
    if draft_gj > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_gj} dokumen Gaji Bulanan berstatus DRAFT."})

    c.execute("SELECT COUNT(*) FROM gaji_mingguan_header WHERE tanggal >= ? AND tanggal <= ? AND branch_id = ? AND UPPER(status) = 'DRAFT'", (month_start_date, period_end_date, branch_id))
    draft_gm = c.fetchone_raw()[0]
    if draft_gm > 0:
        pending_items.append({"category": "DRAFT", "message": f"Terdapat {draft_gm} dokumen Gaji Mingguan berstatus DRAFT."})
```
```python
    unreconciled_bs_rows = rows(c.execute("""
        SELECT index_id, tanggal, nominal, arah, keterangan 
        FROM bank_statements 
        WHERE ((tanggal >= ? AND tanggal <= ?) OR periode = ?) AND branch_id = ? 
        AND status = 'STAGING'
    """, (month_start_date, period_end_date, periode, branch_id)).fetchall())
```
- **Guardrail Verifikasi Sub-Task 3.3B:** Stop setelah edit ini, panggil `read_file` pada `routes/period_routes.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 3.4**.

---

### [x] TASK 3.4 — Filter `poh.status = 'POSTED'` Laporan Pengadaan Material, Fallback Kasbon Matriks TK, & Logging `gl_engine/reports.py` (`T-22`, `T-21`, `S-26`)

#### [x] Sub-Task 3.4A (`T-22`) — Filter `UPPER(poh.status) = 'POSTED'` pada `routes/material_procurement_report_api.py` (SELESAI — TERBUKTI VERBATIM DARI DISK)
- **File Target:** [routes/material_procurement_report_api.py:196-230](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/material_procurement_report_api.py#L196-L230)
- **KODE LAMA (TARGET VERBATIM — `routes/material_procurement_report_api.py:196-200` & `:210-213`):**
```python
                WHERE pol.purchase_invoice_kode IN ({placeholders})
                  AND poh.status != 'VOID'
                  AND poh.branch_id = ?
```
```python
        if not pays:
            if doc_status == 'OUTSTANDING':
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/material_procurement_report_api.py:196-200` & `:210-213`):**
```python
                WHERE pol.purchase_invoice_kode IN ({placeholders})
                  AND UPPER(COALESCE(poh.status, '')) = 'POSTED'
                  AND poh.branch_id = ?
```
```python
        if not pays:
            if doc_status in ('OUTSTANDING', 'PARTIAL', 'DRAFT'):
```
- **Guardrail Verifikasi Sub-Task 3.4A:** Stop setelah edit ini, panggil `read_file` pada `routes/material_procurement_report_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **Sub-Task 3.4B**.

---

#### [x] Sub-Task 3.4B (`T-21`, `S-26`) — Perbaikan Fallback `else:` Sisa Kasbon di `project_labor_matrix_service.py` & Logging `get_liabilitas_kategori_kode` di `gl_engine/reports.py` (SELESAI — TERBUKTI VERBATIM DARI DISK)
- **File Target:** [payroll/services/project_labor_matrix_service.py:185-205](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/project_labor_matrix_service.py#L185-L205) dan [gl_engine/reports.py:1931-1934](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py#L1931-L1934)
- **KODE LAMA (TARGET VERBATIM 1 — `payroll/services/project_labor_matrix_service.py:187-198`):**
```python
                WITH worker_kasbon AS (
                    SELECT
                        k.worker_kode,
                        COALESCE(SUM(k.nominal), 0) AS sisa_sen
                    FROM kasbon k
                    WHERE k.branch_id = ?
                      AND k.worker_kode IS NOT NULL
                      AND k.worker_kode != ''
                      AND k.is_active = 1
                      AND UPPER(k.status) IN ('POSTED', 'APPROVED')
                    GROUP BY k.worker_kode
                ),
```
- **KODE BARU (REPLACEMENT VERBATIM 1 — `payroll/services/project_labor_matrix_service.py:187-199`):**
```python
                WITH worker_kasbon AS (
                    SELECT
                        k.worker_kode,
                        MAX(0, COALESCE(SUM(k.nominal), 0) - COALESCE((
                            SELECT SUM(pol.nominal_alokasi)
                            FROM payment_out_lines pol
                            JOIN payment_out_header poh ON poh.kode = pol.header_kode
                            WHERE pol.kasbon_kode = k.kode AND UPPER(poh.status) = 'POSTED'
                        ), 0)) AS sisa_sen
                    FROM kasbon k
                    WHERE k.branch_id = ?
                      AND k.worker_kode IS NOT NULL
                      AND k.worker_kode != ''
                      AND k.is_active = 1
                      AND UPPER(k.status) = 'POSTED'
                    GROUP BY k.worker_kode
                ),
```
- **KODE LAMA (TARGET VERBATIM 2 — `gl_engine/reports.py:1931-1934`):**
```python
        return liab if liab else all_k
    except Exception:
        return all_k
```
- **KODE BARU (REPLACEMENT VERBATIM 2 — `gl_engine/reports.py:1931-1935`):**
```python
        return liab if liab else all_k
    except Exception as exc:
        _log.warning("Gagal memuat konfigurasi balance_sheet di get_liabilitas_kategori_kode: %s", exc)
        return all_k
```
- **Guardrail Verifikasi Sub-Task 3.4B:** Stop setelah edit ini, panggil `read_file` pada kedua berkas, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TIER 4**.

---

## [x] TIER 4 — MUDAH-MENENGAH (VALIDASI INPUT, CHUNK SIZE SQLITE, PAGINATION TUNGGAL, & CLEANUP FILE)

---

### [x] TASK 4.1 — Contractor Billing: Lock Draft Sequence Bulanan, Guard Field Negatif, & Chunk Size `UNION ALL` $\le 250$ (`K-14`, `S-28`, `T-35`)

#### [x] Sub-Task 4.1A (`K-14`, `S-28`, `T-35`) — `routes/contractor_billing_api.py` *(SELESAI — TERBUKTI VERBATIM DARI DISK)*
- **File Target:** [routes/contractor_billing_api.py:70-80,1155-1160,2462-2466,2675-2680](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L70-L80)
- **KODE LAMA (TARGET VERBATIM 1 — `routes/contractor_billing_api.py:70-80` & `:2675-2680`):**
```python
    progres_persen: float = Field(..., ge=0.0, le=100.0)
    dp_deduction_mode: Optional[str] = "PRO_RATA"  # PRO_RATA, CUSTOM_PERCENT, FIXED_AMOUNT, NONE
    dp_custom_percent: Optional[float] = 0.0
    dp_reference_kode: Optional[str] = None
    dp_deduction_sen: Optional[int] = Field(0, ge=0)
    retention_enabled: Optional[bool] = True
    retention_persen: Optional[float] = 5.0
    retention_sen: Optional[int] = Field(0, ge=0)
    ppn_enabled: Optional[bool] = False
    ppn_tarif_bp: Optional[int] = None
```
```python
class RetentionClaimBody(BaseModel):
    ...
    nominal_retensi_sen: int
    ...
    ppn_tarif_bp: Optional[int] = None
```
- **KODE BARU (REPLACEMENT VERBATIM 1 — `routes/contractor_billing_api.py:70-80` & `:2675-2680`):**
```python
    progres_persen: float = Field(..., ge=0.0, le=100.0)
    dp_deduction_mode: Optional[str] = "PRO_RATA"  # PRO_RATA, CUSTOM_PERCENT, FIXED_AMOUNT, NONE
    dp_custom_percent: Optional[float] = Field(0.0, ge=0.0, le=100.0)
    dp_reference_kode: Optional[str] = None
    dp_deduction_sen: Optional[int] = Field(0, ge=0)
    retention_enabled: Optional[bool] = True
    retention_persen: Optional[float] = Field(5.0, ge=0.0, le=100.0)
    retention_sen: Optional[int] = Field(0, ge=0)
    ppn_enabled: Optional[bool] = False
    ppn_tarif_bp: Optional[int] = Field(None, ge=0, le=10000)
```
```python
class RetentionClaimBody(BaseModel):
    ...
    nominal_retensi_sen: int
    ...
    ppn_tarif_bp: Optional[int] = Field(None, ge=0, le=10000)
```
- **KODE LAMA (TARGET VERBATIM 2 — `routes/contractor_billing_api.py:1156-1161` & `:2463-2466`):**
```python
        yymm = datetime.strptime(body.tanggal, '%Y-%m-%d').strftime('%y%m')
        prefix_draft = f"DFT-KWT-{yymm}-"
```
```python
        if kw_kodes:
            for chunk in iter_chunks(kw_kodes, 500):
                ph_q = ",".join("?" for _ in chunk)
```
- **KODE BARU (REPLACEMENT VERBATIM 2 — `routes/contractor_billing_api.py:1156-1162` & `:2463-2466`):**
```python
        yymm = datetime.strptime(body.tanggal, '%Y-%m-%d').strftime('%y%m')
        c.lock_transaction_key(f"kwt_draft_seq:{yymm}")
        prefix_draft = f"DFT-KWT-{yymm}-"
```
```python
        if kw_kodes:
            for chunk in iter_chunks(kw_kodes, 250):
                ph_q = ",".join("?" for _ in chunk)
```
- **Guardrail Verifikasi Sub-Task 4.1A:** Stop setelah edit ini, panggil `read_file` pada `routes/contractor_billing_api.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 4.2**.

---

### [x] TASK 4.2 — Cleanup File Foto KTP Lama di `UPLOAD_DIR` Saat Replace (`S-37`)

#### [x] Sub-Task 4.2A (`S-37`) — Panggil `remove_upload_file_if_exists` pada `EmployeeRepository.update_foto`, `WorkerRepository.update_foto`, & `MemberRepository.update_foto` *(SELESAI — TERBUKTI VERBATIM DARI DISK)*
- **File Target:**
  1. [payroll/repositories/employee_repo.py:273-277](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/employee_repo.py#L273-L277)
  2. [payroll/repositories/worker_repo.py:273-277](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/worker_repo.py#L273-L277)
  3. [payroll/repositories/member_repo.py:43-46](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/member_repo.py#L43-L46)
- **KODE LAMA (TARGET VERBATIM 1 — `payroll/repositories/employee_repo.py:273-277`):**
```python
    @staticmethod
    def update_foto(c, kode, foto_path):
        c.execute("UPDATE employees SET foto_ktp=? WHERE kode=?", (foto_path, kode))
        return {"ok": True}
```
- **KODE BARU (REPLACEMENT VERBATIM 1 — `payroll/repositories/employee_repo.py:273-282`):**
```python
    @staticmethod
    def update_foto(c, kode, foto_path):
        from core.database.data_paths import UPLOAD_DIR
        from core.utils import remove_upload_file_if_exists
        old_row = c.execute("SELECT foto_ktp FROM employees WHERE kode=?", (kode,)).fetchone()
        old_foto = old_row["foto_ktp"] if old_row else ""
        c.execute("UPDATE employees SET foto_ktp=? WHERE kode=?", (foto_path, kode))
        if old_foto and old_foto != foto_path:
            remove_upload_file_if_exists(UPLOAD_DIR, old_foto)
        return {"ok": True}
```
- **KODE LAMA (TARGET VERBATIM 2 — `payroll/repositories/worker_repo.py:273-277`):**
```python
    @staticmethod
    def update_foto(c, kode, foto_path):
        c.execute("UPDATE workers SET foto_ktp=? WHERE kode=?", (foto_path, kode))
        return {"ok": True}
```
- **KODE BARU (REPLACEMENT VERBATIM 2 — `payroll/repositories/worker_repo.py:273-282`):**
```python
    @staticmethod
    def update_foto(c, kode, foto_path):
        from core.database.data_paths import UPLOAD_DIR
        from core.utils import remove_upload_file_if_exists
        old_row = c.execute("SELECT foto_ktp FROM workers WHERE kode=?", (kode,)).fetchone()
        old_foto = old_row["foto_ktp"] if old_row else ""
        c.execute("UPDATE workers SET foto_ktp=? WHERE kode=?", (foto_path, kode))
        if old_foto and old_foto != foto_path:
            remove_upload_file_if_exists(UPLOAD_DIR, old_foto)
        return {"ok": True}
```
- **KODE LAMA (TARGET VERBATIM 3 — `payroll/repositories/member_repo.py:43-46`):**
```python
    @staticmethod
    def update_foto(c, member_id, foto_path):
        c.execute("UPDATE labor_members SET foto_ktp=? WHERE id=?", (foto_path, member_id))
```
- **KODE BARU (REPLACEMENT VERBATIM 3 — `payroll/repositories/member_repo.py:43-51`):**
```python
    @staticmethod
    def update_foto(c, member_id, foto_path):
        from core.database.data_paths import UPLOAD_DIR
        from core.utils import remove_upload_file_if_exists
        old_row = c.execute("SELECT foto_ktp FROM labor_members WHERE id=?", (member_id,)).fetchone()
        old_foto = old_row["foto_ktp"] if old_row else ""
        c.execute("UPDATE labor_members SET foto_ktp=? WHERE id=?", (foto_path, member_id))
        if old_foto and old_foto != foto_path:
            remove_upload_file_if_exists(UPLOAD_DIR, old_foto)
```
- **Guardrail Verifikasi Sub-Task 4.2A:** Stop setelah edit ini, panggil `read_file` pada ketiga berkas repository, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 4.3**.

---

### [x] TASK 4.3 — Guard Negatif Ghost Movement & `LIMIT` pada `inventory_stock_value_rows` (`T-12`, `T-14`)

#### [x] Sub-Task 4.3A (`T-12`, `T-14`) — `core/inventory_valuation.py` *(SELESAI — TERBUKTI VERBATIM DARI DISK)*
- **File Target:** [core/inventory_valuation.py:608-635,1040-1048](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L608-L635)
- **KODE LAMA (TARGET VERBATIM 1 — `core/inventory_valuation.py:1043-1047`):**
```python
            if total_line is None:
                ...
                total_line = (nom_sen - diskon_sen) + absorb_sen

            harga_satuan = int((Decimal(int(total_line)) / _to_decimal_qty(qty_in)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_in > 0 else 0
```
- **KODE BARU (REPLACEMENT VERBATIM 1 — `core/inventory_valuation.py:1043-1050`):**
```python
            if total_line is None:
                ...
                total_line = (nom_sen - diskon_sen) + absorb_sen
            if int(total_line or 0) < 0:
                raise HTTPException(400, f"Total nilai baris inventori '{item['kode']}' tidak boleh negatif.")

            harga_satuan = int((Decimal(int(total_line)) / _to_decimal_qty(qty_in)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_in > 0 else 0
```
- **KODE LAMA (TARGET VERBATIM 2 — `core/inventory_valuation.py:608-634`):**
```python
def inventory_stock_value_rows(c, branch_id: int, location_kode: Optional[str] = None) -> List[Dict[str, Any]]:
    ...
           WHERE i.is_active = 1
           GROUP BY i.kode, i.nama, i.satuan, i.category_kode,
                    v.qty_on_hand, v.inventory_value_sen
           ORDER BY i.category_kode, i.kode
    """, params).fetchall())
```
- **KODE BARU (REPLACEMENT VERBATIM 2 — `core/inventory_valuation.py:608-636`):**
```python
def inventory_stock_value_rows(
    c, branch_id: int, location_kode: Optional[str] = None, limit: int = 2000, offset: int = 0
) -> List[Dict[str, Any]]:
    eff_limit, eff_offset = normalize_limit_offset(limit, offset, default_limit=2000, max_limit=5000)
    ...
           WHERE i.is_active = 1
           GROUP BY i.kode, i.nama, i.satuan, i.category_kode,
                    v.qty_on_hand, v.inventory_value_sen
           ORDER BY i.category_kode, i.kode
           LIMIT ? OFFSET ?
    """, params + [eff_limit, eff_offset]).fetchall())
```
- **Guardrail Verifikasi Sub-Task 4.3A:** Stop setelah edit ini, panggil `read_file` pada `core/inventory_valuation.py`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TIER 5**.

---

## [x] TIER 5 — PALING MUDAH (PERBAIKAN BEDAH 1–5 BARIS UNTUK LIVE CRASH HTTP 500 `NameError`)

---

### [x] TASK 5.1 — Perbaikan Live Crash `NameError: name 'get_current_date_str' is not defined` (`S-39` / `K-22`)

#### [x] Sub-Task 5.1A (`S-39` / `K-22`) — Tambahkan Import `get_current_date_str` di `routes/fixed_asset_api.py` *(SELESAI — TERBUKTI VERBATIM DARI DISK)*
- **File Target:** [routes/fixed_asset_api.py:1-18](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L1-L18)
- **Konteks Sub-Task 5.1A:** Baris 313 di `del_fixed_asset` memanggil `tanggal_skrg = get_current_date_str()`, tetapi fungsi tersebut belum diimpor di bagian atas `routes/fixed_asset_api.py`.
- **KODE LAMA (TARGET VERBATIM — `routes/fixed_asset_api.py:1-7`):**
```python
# [FULL FROZEN FILE] routes/fixed_asset_api.py — Fixed Asset: kategori, aset, jadwal penyusutan
from datetime import date
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Header, Depends
from core.idempotency import ensure_idempotency
from core.auth import get_current_user
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/fixed_asset_api.py:1-8`):**
```python
# [FULL FROZEN FILE] routes/fixed_asset_api.py — Fixed Asset: kategori, aset, jadwal penyusutan
from datetime import date
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Header, Depends
from core.time_helper import get_current_date_str
from core.idempotency import ensure_idempotency
from core.auth import get_current_user
```
- **Guardrail Verifikasi Sub-Task 5.1A:** Stop setelah edit ini, panggil `read_file` pada `routes/fixed_asset_api.py:1-20` dan `:310-320`, tulis bukti verbatim aktual dari disk, tandai `[x]`, baru lanjut ke **TASK 5.2**.

---

### [x] TASK 5.2 — Perbaikan Live Crash `NameError: name 'b' is not defined` pada `delete_tax_rate` (`S-19`)

#### [x] Sub-Task 5.2A (`S-19`) — Ambil `old_data` Berdasarkan `id` Sebelum `lock_transaction_key` di `routes/tax_api.py` *(SELESAI — TERBUKTI VERBATIM DARI DISK)*
- **File Target:** [routes/tax_api.py:468-482](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py#L468-L482)
- **Konteks Sub-Task 5.2A:** `delete_tax_rate(id: int, user: dict = Depends(get_current_user))` tidak memiliki parameter `b`, tetapi baris 474 mengakses `b.kode`. Gunakan pola 2-tahap yang sama persis dengan `reactivate_tax_rate` (baris 513–520): baca `old_data` berdasarkan `id`, hitung `lock_scope` dari `old_data["kode"]`, panggil `c.lock_transaction_key(f"tax-rate:{lock_scope}")`, lalu baca ulang `old_data` di dalam lock.
- **KODE LAMA (TARGET VERBATIM — `routes/tax_api.py:468-482`):**
```python
@router.delete("/rates/{id}")
def delete_tax_rate(id: int, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        lock_scope = get_statutory_base_code(b.kode) if is_statutory_code(b.kode) else b.kode
        c.lock_transaction_key(f"tax-rate:{lock_scope}")
        n = _scalar(c, "SELECT COUNT(*) FROM tax_rates WHERE id = ?", (id,))
        if not n:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
            
        old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
```
- **KODE BARU (REPLACEMENT VERBATIM — `routes/tax_api.py:468-484`):**
```python
@router.delete("/rates/{id}")
def delete_tax_rate(id: int, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    username = _require_actor(user)
    with db() as c:
        _assert_hq_only(c)
        old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
        lock_scope = get_statutory_base_code(old_data["kode"]) if is_statutory_code(old_data["kode"]) else old_data["kode"]
        c.lock_transaction_key(f"tax-rate:{lock_scope}")
        old_data = row(c.execute("SELECT * FROM tax_rates WHERE id = ?", (id,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Tax rate id={id} tidak ditemukan.")
```
- **Guardrail Verifikasi Sub-Task 5.2A:** Stop setelah edit ini, panggil `read_file` pada `routes/tax_api.py:468-506`, tulis bukti verbatim aktual dari disk, dan tandai `[x]`.
