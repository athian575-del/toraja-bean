# LAPORAN AUDIT TAHAP A & B (STRICT READ-ONLY) — TIKET T-04

**Tanggal Audit:** 2026-11-19  
**Mode:** `STRICT READ-ONLY` (Zero Code Mutation, Zero DB Production Write, Zero DDL Change)  
**Target DB Production (Read-Only Check):** `dbx/coffee - REMBRANDT.db`

---

## 0. PRE-TASK DECLARATION & EKSTRAKSI DDL FISIK (`migrations/runner.py`)

### A. Deklarasi Cakupan
- **Modules:** `PAY-01` (Master Pekerja), `PAY-02` (Gaji Kantor), `PAY-03` (Upah Lapangan), `PAY-04` (Gaji Mingguan), `TAX-01` (Dasar Pajak & Konfigurasi), `FIN-02` (Kas Kecil), `INV-03` (Stock Opname / Stocktake), `RAB-01` (Anggaran Biaya Proyek).
- **Domain:** `PAY`, `TAX`, `FIN`, `INV`, `RAB` (Cross-Domain: **Ya** — `PAY <-> TAX`, `FIN <-> RAB`, `INV <-> GL`).
- **DB Tables Terdampak (Read/Write Logika Aplikasi — Tanpa Mengubah DDL):**
  - Target 1: `settings`, `employees`, `workers`, `personnel_tax_profiles`, `tax_ptkp`
  - Target 2: `settings`, `tax_rates`, `gaji_header`, `gaji_lines`, `upah_header`, `upah_lines`, `payroll_bpjs_results`, `payroll_pph21_results`
  - Target 3: `gaji_header`, `upah_header`, `gaji_mingguan_header` (beserta relasi pelunasan di `payment_out_header` sebagai pembanding)
  - Target 4A: `petty_cash`, `petty_cash_lines`, `rab_komponen`
  - Target 4B: `inv_stocktakes`, `inv_stocktake_lines`, `inv_locations`, `inv_stock_balances`, `inv_movements`, `inv_movement_lines`

### B. Ekstraksi DDL Fisik (`migrations/runner.py`)

#### 1. `employees` (`migrations/runner.py:887-925`)
```sql
    CREATE TABLE IF NOT EXISTS employees (
        id                     INTEGER PRIMARY KEY AUTOINCREMENT,
        kode                   TEXT UNIQUE NOT NULL,
        nama                   TEXT NOT NULL,
        jabatan                TEXT DEFAULT '',
        divisi                 TEXT DEFAULT '',
        no_ktp                 TEXT DEFAULT '',
        npwp                   TEXT DEFAULT '',
        npwp_ada               INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
        no_telp                TEXT DEFAULT '',
        kontak_darurat_nama    TEXT DEFAULT '',
        kontak_darurat_telp    TEXT DEFAULT '',
        golongan_darah         TEXT DEFAULT '',
        email                  TEXT DEFAULT NULL,
        alamat                 TEXT DEFAULT '',
        kota                   TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
        provinsi               TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
        kode_pos               TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
        foto_ktp               TEXT DEFAULT '',
        jenis_pegawai          TEXT DEFAULT NULL CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap')),
        status_ptkp            TEXT DEFAULT NULL,
        gaji_pokok             INTEGER DEFAULT 0,
        tunj_jabatan_standar   INTEGER DEFAULT 0,
        tunj_transport_standar INTEGER DEFAULT 0,
        tunj_makan_standar     INTEGER DEFAULT 0,
        tgl_masuk              TEXT DEFAULT NULL,
        status                 TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
        ikut_bpjs_kes          INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
        no_bpjs_kes            TEXT DEFAULT NULL,
        ikut_bpjs_tk           INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
        no_bpjs_tk             TEXT DEFAULT NULL,
        kelas_risiko_jkk       TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
        is_active              INTEGER DEFAULT 1,
        ...
    );
```
> **Fakta DDL:** `employees.status_ptkp` bernilai `TEXT DEFAULT NULL` (nullable).

#### 2. `workers` (`migrations/runner.py:940-975`)
```sql
    CREATE TABLE IF NOT EXISTS workers (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        kode                TEXT NOT NULL UNIQUE,
        nama                TEXT NOT NULL,
        keahlian            TEXT DEFAULT '',
        no_ktp              TEXT DEFAULT '',
        npwp                TEXT DEFAULT '',
        npwp_ada            INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
        no_telp             TEXT DEFAULT '',
        alamat              TEXT DEFAULT '',
        kota                TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
        provinsi            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
        kode_pos            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
        tgl_lahir           TEXT DEFAULT NULL,
        tgl_masuk           TEXT DEFAULT NULL,
        tgl_keluar          TEXT DEFAULT NULL,
        alasan_keluar       TEXT DEFAULT '',
        status              TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
        jenis_pegawai       TEXT NOT NULL DEFAULT 'Harian' CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap','Harian')),
        status_ptkp         TEXT DEFAULT NULL,
        ikut_bpjs_kes       INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
        no_bpjs_kes         TEXT DEFAULT NULL,
        ikut_bpjs_tk        INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
        no_bpjs_tk          TEXT DEFAULT NULL,
        kelas_risiko_jkk    TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
        ...
    );
```
> **Fakta DDL:** `workers.status_ptkp` bernilai `TEXT DEFAULT NULL` (nullable).

#### 3. `personnel_tax_profiles` (`migrations/runner.py:2623-2643`)
```sql
    CREATE TABLE IF NOT EXISTS personnel_tax_profiles (
        id               INTEGER PRIMARY KEY,
        person_kode      TEXT NOT NULL,
        kat_emp          TEXT NOT NULL CHECK(kat_emp IN ('EMPLOYEE','WORKER')),
        skema_pemotongan TEXT NOT NULL CHECK(skema_pemotongan IN ('GROSS', 'NETT')),
        npwp             TEXT DEFAULT '',
        status_ptkp      TEXT NOT NULL,
        berlaku_mulai    TEXT NOT NULL,
        berlaku_sampai   TEXT DEFAULT NULL,
        is_active        INTEGER DEFAULT 1,
        branch_id        INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1         TEXT DEFAULT NULL,
        anchor_2         TEXT DEFAULT NULL,
        created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by       TEXT DEFAULT 'system',
        updated_at       TEXT DEFAULT NULL,
        updated_by       TEXT DEFAULT NULL,
        link_01          TEXT DEFAULT NULL,
        link_02          TEXT DEFAULT NULL,
        UNIQUE(person_kode, berlaku_mulai)
    );
```
> **Fakta DDL Kritis:** Berbeda dari `employees`/`workers`, kolom `personnel_tax_profiles.status_ptkp` adalah **`TEXT NOT NULL`** (zero DDL change berlaku, sehingga pengisian/default harus ditangani di level aplikasi bila master PTKP dibiarkan `NULL`).

#### 4. `upah_header`, `gaji_header`, dan `gaji_mingguan_header` (`migrations/runner.py:1019-1180`)
```sql
    CREATE TABLE IF NOT EXISTS upah_header (
        kode        TEXT PRIMARY KEY NOT NULL,
        tanggal     TEXT NOT NULL,
        group_id    INTEGER NOT NULL REFERENCES labor_groups(id),
        cost_center TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        tipe_upah   TEXT DEFAULT 'HARIAN',
        tgl_mulai   TEXT DEFAULT '',
        tgl_akhir   TEXT DEFAULT '',
        keterangan  TEXT DEFAULT '',
        status      TEXT DEFAULT 'Posted',
        payment_status      TEXT DEFAULT 'Unpaid',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        journal_ref_payment_kode TEXT DEFAULT NULL,
        anchor_1            TEXT DEFAULT NULL,
        anchor_2            TEXT DEFAULT NULL,
        created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced  INTEGER NOT NULL DEFAULT 0,
        synced_at  TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS gaji_header (
        kode       TEXT PRIMARY KEY NOT NULL,
        periode    TEXT NOT NULL,
        tanggal    TEXT NOT NULL,
        keterangan TEXT DEFAULT '',
        status     TEXT DEFAULT 'Posted',
        payment_status      TEXT DEFAULT 'Unpaid',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        journal_ref_payment_kode TEXT DEFAULT NULL,
        anchor_1            TEXT DEFAULT NULL,
        anchor_2            TEXT DEFAULT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced  INTEGER NOT NULL DEFAULT 0,
        synced_at  TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS gaji_mingguan_header (
        kode       TEXT PRIMARY KEY NOT NULL,
        minggu_ke  TEXT NOT NULL,
        tgl_mulai  TEXT NOT NULL,
        tgl_akhir  TEXT NOT NULL,
        tanggal    TEXT NOT NULL,
        keterangan TEXT DEFAULT '',
        status     TEXT DEFAULT 'Posted',
        payment_status      TEXT DEFAULT 'Unpaid',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        journal_ref_payment_kode TEXT DEFAULT NULL,
        anchor_1            TEXT DEFAULT NULL,
        anchor_2            TEXT DEFAULT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced  INTEGER NOT NULL DEFAULT 0,
        synced_at  TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );
```
> **Fakta DDL:** Ketiga tabel header akrual payroll (`upah_header`, `gaji_header`, `gaji_mingguan_header`) **TIDAK MEMILIKI** kolom `payment_method_kode`.

#### 5. `petty_cash_lines` & `rab_komponen` (`migrations/runner.py:1287-1302, 2080-2101`)
```sql
    CREATE TABLE IF NOT EXISTS petty_cash_lines (
        petty_cash_index_id TEXT NOT NULL REFERENCES petty_cash(index_id)    ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        tanggal_nota  TEXT NOT NULL,
        no_nota       TEXT DEFAULT '',
        keterangan    TEXT NOT NULL,
        nominal       INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL REFERENCES coa(kode)            ON DELETE RESTRICT,
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE RESTRICT,
        rab_ref_meta  TEXT DEFAULT '',
        created_by    TEXT DEFAULT 'system',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (petty_cash_index_id, id)
    );

    CREATE TABLE IF NOT EXISTS rab_komponen (
        kode          TEXT PRIMARY KEY NOT NULL,
        item_kode     TEXT NOT NULL REFERENCES rab_item(kode) ON DELETE CASCADE,
        tipe          TEXT NOT NULL CHECK(tipe IN ('BAHAN','JASA','ALAT')),
        source_worker_kode TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
        snapshot_rate    INTEGER DEFAULT NULL,
        is_overridden    INTEGER NOT NULL DEFAULT 0 CHECK(is_overridden IN (0,1)),
        override_reason  TEXT DEFAULT NULL,
        uraian        TEXT NOT NULL,
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        satuan_id     INTEGER NOT NULL REFERENCES rab_satuan(id),
        koefisien     REAL NOT NULL DEFAULT 0,
        harga_satuan  INTEGER NOT NULL DEFAULT 0,
        total         INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT,
        rab_ref_meta  TEXT DEFAULT '',
        created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by    INTEGER NOT NULL REFERENCES users(id),
        updated_at    TEXT,
        updated_by    INTEGER REFERENCES users(id),
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );
```

#### 6. `inv_stocktakes` & `inv_stocktake_lines` (`migrations/runner.py:2293-2331`)
```sql
        CREATE TABLE IF NOT EXISTS inv_stocktakes (
            kode         TEXT PRIMARY KEY NOT NULL,
            tgl_stocktake TEXT   NOT NULL,
            status       TEXT    NOT NULL DEFAULT 'DRAFT',
            keterangan   TEXT,
            void_reason  TEXT,
            void_at      TEXT,
            void_by      TEXT,
            created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by   TEXT    DEFAULT 'system',
            is_synced    INTEGER NOT NULL DEFAULT 0,
            synced_at    TEXT    DEFAULT NULL,
            updated_at   TEXT    DEFAULT NULL,
            updated_by   TEXT    DEFAULT NULL,
            version      INTEGER NOT NULL DEFAULT 1,
            is_active    INTEGER DEFAULT 1,
            anchor_1     TEXT DEFAULT NULL,
            anchor_2     TEXT DEFAULT NULL,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02      TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS inv_stocktake_lines (
            header_kode  TEXT NOT NULL REFERENCES inv_stocktakes(kode) ON DELETE CASCADE,
            id           INTEGER NOT NULL,
            inv_item_kode TEXT NOT NULL REFERENCES inv_items(kode),
            lot_id       INTEGER REFERENCES inv_lots(id),
            qty_sistem   REAL    NOT NULL DEFAULT 0,
            qty_fisik    REAL    NOT NULL DEFAULT 0,
            harga_wa     INTEGER NOT NULL DEFAULT 0,
            keterangan   TEXT,
            branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01      TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02 TEXT DEFAULT NULL,
            PRIMARY KEY (header_kode, id)
        );
```

---

## TAHAP A — BUKTI VERBATIM KODE AKTUAL & FAKTA DB PRODUCTION

### A.0 Fakta Data Read-Only DB Production (`dbx/coffee - REMBRANDT.db`)
Hasil query `SELECT` read-only menunjukkan kondisi data saat audit:
- **`settings` PPh 21 & BPJS:**
  - `status_pemotong_pph21 = '0'` (**Entitas saat ini Non-Pemotong PPh 21**), `status_pkp = '0'`.
  - `dasar_pengenaan_bpjs = '["gaji_pokok","tunj_jabatan"]'`, `dasar_pengenaan_bpjs_upah = '["upah_pokok"]'`.
  - Seluruh key COA BPJS terisi: `akun_beban_bpjs_kes = '6620013'`, `akun_beban_bpjs_tk = '5500019'`, `akun_beban_bpjs_tk_jht = '6620012'`, `akun_beban_bpjs_tk_jkk = '6620014'`, `akun_beban_bpjs_tk_jkm = '6620015'`, `akun_beban_bpjs_tk_jp = '6620016'`, `akun_hutang_bpjs_kes = '2240012'`, `akun_hutang_bpjs_tk = '2240017'`, `akun_hutang_bpjs_tk_jht = '2240011'`, `akun_hutang_bpjs_tk_jkk = '2240013'`, `akun_hutang_bpjs_tk_jkm = '2240014'`, `akun_hutang_bpjs_tk_jp = '2240015'`. *(Catatan: data DB produksi dapat berbeda pada database/cabang lain yang mengosongkan setting COA BPJS).*
- **`tax_ptkp`:** `8` baris aktif (`active_cnt = 8`).
- **`tax_rates` (BPJS & PPh 21):** Tarif BPJS (`BPJS_KES`, `BPJS_KES_CAP`, `BPJS_KES_ER`, `BPJS_TK_JHT`, `BPJS_TK_JHT_ER`, `BPJS_TK_JKK_ER_1..5`, `BPJS_TK_JKM_ER`, `BPJS_TK_JP`, `BPJS_TK_JP_ER`, `BPJS_TK_JP_CAP`) aktif dengan `berlaku_mulai` `'2015-07-01'` s.d. `'2024-01-01'`.
- **`employees` / `workers` / `personnel_tax_profiles`:** `employees = 3` (`empty_ptkp = 0`, `ikut_bpjs = 0`), `workers = 10` (`empty_ptkp = 0`, `ikut_bpjs = 0`), `personnel_tax_profiles = 13` (`empty_ptkp = 0`).
- **Dokumen Transaksi:** `gaji_header = 0`, `upah_header = 29`, `gaji_mingguan_header = 13`, `rab_komponen = 0`, `petty_cash_lines = 8` (`filled_rab = 0`), `inv_locations = 3` aktif (`LOCRMB-XXX001..003`), `inv_stocktakes = 0`, `inv_stocktake_lines = 0`.

---

### A.1 Target 1 — Relaksasi PTKP untuk Entitas Non-Pemotong PPh 21

1. **Penentuan Status Pemotong PPh 21 di Backend & Pengaturan:**
   - `core/settings.py:32-39`:
```python
def is_pph21_withholder(c) -> bool:
    """
    Cek apakah perusahaan adalah pemotong PPh 21.
    Default '1' jika setting belum ada (aman / konservatif sesuai aturan pajak Indonesia).
    """
    val = (get_setting(c, 'status_pemotong_pph21', '1') or '1').strip()
    return val == '1'
```
   - `routes/settings_api.py:67, 292-345` mengelola `status_pemotong_pph21` dalam `_FLAG_KEYS`, dan `frontend-v2/src/components/settings/AccountingSettingsTab.jsx:45, 58-61` membalik nilai `'0'`/`'1'` melalui `updateSettings`.

2. **Pydantic Validator yang Memaksa `status_ptkp` Wajib Secara Unconditional (`payroll/routes/payroll_api_router.py`):**
   - `WorkerBody` (`payroll/routes/payroll_api_router.py:52, 80-99`):
```python
    status_ptkp:         Optional[str]     = None
...
    @field_validator('tgl_lahir', 'tgl_masuk', 'tgl_keluar', 'status_ptkp', 'no_bpjs_kes', 'no_bpjs_tk', mode='before')
...
    @field_validator('status_ptkp', mode='after')
    @classmethod
    def validate_ptkp_not_empty(cls, v):
        if not v or str(v).strip() == "":
            raise ValueError("Status PTKP tidak boleh kosong. Wajib diisi untuk perhitungan pajak.")
        return v
```
   - `EmployeeBody` (`payroll/routes/payroll_api_router.py:162, 202-214`):
```python
    status_ptkp:             Optional[str]     = None
...
    @field_validator('email', 'jenis_pegawai', 'status_ptkp', 'tgl_masuk', 'tgl_lahir', 'tgl_keluar', 'no_bpjs_kes', 'no_bpjs_tk', mode='before')
...
    @field_validator('status_ptkp', mode='after')
    @classmethod
    def validate_ptkp_not_empty(cls, v):
        if not v or str(v).strip() == "":
            raise ValueError("Status PTKP tidak boleh kosong. Wajib diisi untuk perhitungan pajak.")
        return v
```
   - Endpoint `POST/PUT /workers` (`L422-427`) dan `POST/PUT /employees` (`L485-490`) meneruskan `b` ke `WorkerService` (`payroll/services/worker_service.py`) dan `EmployeeService` (`payroll/services/employee_service.py`), yang membuka koneksi `c` di router (`with db() as c:`).

3. **Sinkronisasi ke `personnel_tax_profiles` (`NOT NULL`) & Excel Import:**
   - `payroll/repositories/employee_repo.py:96-123, 200-226` & `payroll/repositories/worker_repo.py:123-150, 200-227`:
```python
            UPDATE personnel_tax_profiles 
            SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp 
            WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
            ...
            "ptkp": b.status_ptkp or "TK/0",
```
   - Sementara pada `routes/import_routes.py:140-169` (`import_karyawan`), kolom Excel ke-15 (`r[14]`) ditulis langsung ke `employees.status_ptkp` (`str(r[14] or '').strip() if len(r) > 14 else ''`) tanpa sinkronisasi ke `personnel_tax_profiles`.

4. **Kalkulator Payroll & Urutan Cek `is_pph21_withholder`:**
   - `payroll/services/gaji_service.py:324-354` dan `payroll/services/upah_service.py:274-304`:
```python
    orch_res = calculate_all(
        c=c,
        ...
        status_ptkp=tax_profile["status_ptkp"],
        ...
    )

    is_withholder = is_pph21_withholder(c)
    if not is_withholder:
        orch_res["pph21"]["pot_pph21_sen"] = 0
        orch_res["pph21"]["pph21_refund_sen"] = 0
        orch_res["pph21"]["current_dpp_sen"] = 0
        orch_res["pph21"]["rate_applied_bp"] = 0
```
   - Di dalam `payroll/domain/pph21_calculator.py:48-59, 247`:
```python
def _get_ptkp(c, status_ptkp: str) -> int:
    """Ambil nominal PTKP tahunan (sen) dari tax_ptkp."""
    row = c.execute(
        "SELECT nominal FROM tax_ptkp WHERE kode = ? AND is_active = 1",
        (status_ptkp,),
    ).fetchone()
    if row is None:
        raise ValueError(
            f"Status PTKP '{status_ptkp}' tidak ditemukan. "
            f"Periksa seed_tax.json atau isi kolom status_ptkp pegawai."
        )
    return row["nominal"]
...
    ptkp_sen  = _get_ptkp(c, status_ptkp)
```
   - `payroll/domain/payroll_orchestrator.py:128` langsung memanggil `calculate_pph21(...)` tanpa memeriksa apakah PPh 21 perlu dihitung, sehingga `_get_ptkp(c, status_ptkp)` tetap dieksekusi meskipun `is_pph21_withholder(c) == False`. Jika `status_ptkp` bernilai `None`/`''`/kode non-aktif (mis. bila relaksasi PTKP mengizinkan NULL pada master dan terbawa ke `tax_profile`), `ValueError` meledak menjadi **HTTP 500**.

5. **Laporan Pajak & Frontend Form Master Pegawai/Pekerja:**
   - `frontend-v2/src/pages/EmployeesPage.jsx:566-570, 911-913`:
```jsx
    if (!form.status_ptkp) {
      toast('Status PTKP wajib dipilih (Aturan PPh 21)', 'error'); return;
    }
```
   - `frontend-v2/src/pages/WorkersPage.jsx:493-497, 939`:
```jsx
                   if (!form.status_ptkp) { toast('Status PTKP wajib dipilih', 'error'); return; }
```
   - `routes/payroll_tax_report_api.py:93, 135, 225, 280, 306` memakai `COALESCE(e.status_ptkp, 'TK/0')` / `COALESCE(w.status_ptkp, 'TK/0')`, dan `frontend-v2/src/pages/LaporanPajakGajiPage.jsx:440, 551` memakai `{emp.status_ptkp || 'TK/0'}`.

---

### A.2 Target 2 — Guard BPJS agar Tidak HTTP 500

1. **Parsing Pengaturan Dasar BPJS (`gaji_service.py:56-70`, `upah_service.py:61-77`):**
```python
def _load_tax_context(c):
    return {
        "rates": {},
        "base_bpjs": json.loads(
            get_setting(c, "dasar_pengenaan_bpjs", '["gaji_pokok"]')
        ),
        "base_pph": json.loads(
            get_setting(
                c,
                "dasar_pengenaan_pph",
                '["gaji_pokok", "tunj_jabatan", "tunj_makan", '
                '"tunj_transport", "lembur", "tunj_lain"]',
            )
        ),
    }
```
   - Jika key `dasar_pengenaan_bpjs` atau `dasar_pengenaan_bpjs_upah` di tabel `settings` bernilai string kosong `""`, JSON corrupt, atau `null`, `json.loads` melempar `json.JSONDecodeError` (unhandled -> **HTTP 500**). Jika ter-parse sebagai non-list, iterasi `for key in tax_context["base_bpjs"]` (`gaji_service.py:307`, `upah_service.py:257`) melempar `TypeError` (**HTTP 500**).

2. **Nilai `kelas_risiko_jkk` & Parameter `calculate_bpjs` (`gaji_service.py:330-332`, `upah_service.py:280-282`, `bpjs_calculator.py:33-46, 104-125`):**
   - Di `gaji_service.py:330` & `upah_service.py:280`:
```python
        kelas_risiko_jkk=employee.get("kelas_risiko_jkk", "4"),
        ikut_bpjs_kes=employee.get("ikut_bpjs_kes", 0),
        ikut_bpjs_tk=employee.get("ikut_bpjs_tk", 0),
```
   - `dict.get("kelas_risiko_jkk", "4")` mengembalikan `None` jika kolom ada di row DB bernilai `None`/`""`.
   - Di `payroll/domain/bpjs_calculator.py:23-46, 104-125`:
```python
def _get_rate(c, kode: str, tanggal: str) -> int:
    return resolve_statutory_rate(c, kode, tanggal)

def _get_cap(c, kode: str, tanggal: str) -> int:
    return resolve_statutory_rate(c, kode, tanggal)

def _jkk_kode(kelas: str) -> str:
    mapping = {
        "1": "BPJS_TK_JKK_ER_1",
        "2": "BPJS_TK_JKK_ER_2",
        "3": "BPJS_TK_JKK_ER_3",
        "4": "BPJS_TK_JKK_ER_4",
        "5": "BPJS_TK_JKK_ER_5",
    }
    if kelas not in mapping:
        raise ValueError(
            f"kelas_risiko_jkk '{kelas}' tidak valid. Harus '1'...'5'."
        )
    return mapping[kelas]
```
   - `core/tax_policy.py:109-113` (`resolve_statutory_rate`) melempar `ValueError` jika `tarif_bp` tidak ditemukan atau tanggal transaksi mendahului `berlaku_mulai`. Baik `ValueError` dari `_jkk_kode` maupun `resolve_statutory_rate` tidak ditangani di `calculate_bpjs`, `calculate_all`, `gaji_service.py`, `upah_service.py`, maupun `payroll_api_router.py`, sehingga otomatis menghasilkan **HTTP 500**.
   - Selain itu, saat `ikut_bpjs_kes == 1` atau `ikut_bpjs_tk == 1` namun `bruto_bpjs_sen <= 0` (mis. hari kerja = 0 / komponen dasar BPJS = 0), `calculate_bpjs` tetap mengeksekusi query `tax_rates`, dan jika ada baris tarif BPJS yang tidak berlaku pada `tanggal` tersebut tetap memicu `ValueError` -> **HTTP 500** meski hasil iurannya pasti `0`.
   - Catatan positif pada kondisi `0`: saat `ikut_bpjs_kes == 0` dan `ikut_bpjs_tk == 0`, `bpjs_calculator.py:104, 117` langsung melewati lookup `tax_rates` dan mengembalikan seluruh nilai BPJS = `0`.

3. **Resolusi Akun COA BPJS Saat Penjurnalan (`gaji_service.py:520-558`, `upah_service.py:479-530`):**
   - `gaji_service.py:525-558`:
```python
    used = lambda key: any(item["tax"].get(key, 0) for item in calculated)
    ...
    mapping = {
        "pot_bpjs_kes": ("bpjs_kes", "akun_hutang_bpjs_kes"),
        "pot_bpjs_kes_er": ("beban_bpjs_kes", "akun_beban_bpjs_kes"),
        "pot_bpjs_tk_jht": ("hutang_jht", "akun_hutang_bpjs_tk_jht"),
        "pot_bpjs_tk_jp": ("hutang_jp", "akun_hutang_bpjs_tk_jp"),
        "pot_bpjs_tk_jht_er": ("beban_jht", "akun_beban_bpjs_tk_jht"),
        "pot_bpjs_tk_jp_er": ("beban_jp", "akun_beban_bpjs_tk_jp"),
        "pot_bpjs_tk_jkk_er": ("beban_jkk", "akun_beban_bpjs_tk_jkk"),
        "pot_bpjs_tk_jkm_er": ("beban_jkm", "akun_beban_bpjs_tk_jkm"),
    }
    liability_mapping = {
        "pot_bpjs_kes_er": ("bpjs_kes", "akun_hutang_bpjs_kes"),
        "pot_bpjs_tk_jht_er": ("hutang_jht", "akun_hutang_bpjs_tk_jht"),
        "pot_bpjs_tk_jp_er": ("hutang_jp", "akun_hutang_bpjs_tk_jp"),
        "pot_bpjs_tk_jkk_er": ("hutang_jkk", "akun_hutang_bpjs_tk_jkk"),
        "pot_bpjs_tk_jkm_er": ("hutang_jkm", "akun_hutang_bpjs_tk_jkm"),
    }
```
   - `upah_service.py:497-530`:
```python
    if used("pot_bpjs_kes") or used("pot_bpjs_kes_er"):
        accounts["bpjs_kes"] = require_setting(c, "akun_hutang_bpjs_kes")
    if used("pot_bpjs_kes_er"):
        accounts["beban_bpjs_kes"] = require_setting(c, "akun_beban_bpjs_kes")

    tk_agg_hutang = (get_setting(c, "akun_hutang_bpjs_tk") or "").strip()
    tk_agg_beban = (get_setting(c, "akun_beban_bpjs_tk") or "").strip()
    if used("pot_bpjs_tk") or used("pot_bpjs_tk_er"):
        accounts["bpjs_tk"] = tk_agg_hutang or (get_setting(c, "akun_hutang_bpjs_tk_jht") or "").strip() or require_setting(c, "akun_hutang_bpjs_tk")
    if used("pot_bpjs_tk_er"):
        accounts["beban_bpjs_tk"] = tk_agg_beban or (get_setting(c, "akun_beban_bpjs_tk_jht") or "").strip() or require_setting(c, "akun_beban_bpjs_tk")
```
   - **Verifikasi guard COA eksisting:** Jika seluruh komponen BPJS bernilai `0`, `used(...)` mengembalikan `False` sehingga `require_setting` tidak dipanggil (COA BPJS kosong tidak memblokir transaksi non-BPJS). Jika BPJS `> 0` tetapi setting COA kosong/`None`, `require_setting` (`core/settings.py:195-204`) melempar `HTTPException(400, ...)` dan jika kode COA tidak aktif/non-leaf `write_journal` (`core/journal_service.py:402-408`) melempar `HTTPException(400, ...)`.
   - **Celah baru pada `gaji_service.py` / `upah_service.py` saat `status == 'Draft'` vs `'Posted'` & Validasi COA:** Pada `upah_service.py` `calculate_upah` / draft dan `gaji_service.py` `calculate_draft_gaji` / draft, akun tidak diperiksa (hanya diperiksa saat `_journal_accounts` di `post`/`put` Posted). Yang berpotensi meledak **HTTP 500** justru sebelum penjurnalan — yaitu di `_load_tax_context`, `_jkk_kode`, dan `resolve_statutory_rate`!
   - `payroll/services/gaji_mingguan_service.py` hanya mengelola `insentif_harian`, `bbm_parkir`, `lembur`, `pot_kasbon`, `pot_lain` (tidak memanggil `calculate_bpjs` atau `calculate_all`), sedangkan `payroll/core/payroll_calculator.py:4-33` hanya melakukan penjumlahan aritmetika murni (`pot_bpjs_kes + pot_bpjs_tk`) dengan catatan `int(payload.get(...) or 0)` aman kecuali `payload` bukan dict.

---

### A.3 Target 3 — Hapus Field Siluman `payment_method_kode` di Akrual Payroll

1. **DDL (`migrations/runner.py`):** Kolom `payment_method_kode` **TIDAK ADA** pada `upah_header` (`L1019-1045`), `gaji_header` (`L1093-1115`), maupun `gaji_mingguan_header` (`L1156-1180`).
2. **Backend Schema, Service, dan Field Route:**
   - `payroll/routes/payroll_api_router.py:249`:
```python
class UpahBody(StrictBaseModel):
    tanggal: str; no_dokumen: Optional[str] = None; group_id: int; cost_center: str
    tgl_mulai: str; tgl_akhir: str; keterangan: Optional[str] = ''
    # [REFACTOR] Single Source of Truth: Pydantic mengunci default tipe_upah secara tegas
    tipe_upah: str = 'HARIAN'
    payment_method_kode: str
```
     -> **`payment_method_kode: str` wajib diisi!** Caller yang tidak mengirimkannya akan gagal **HTTP 422**.
   - `payroll/routes/payroll_api_router.py:279`:
```python
class GajiBody(StrictBaseModel):
    periode: str; tanggal: str; no_dokumen: Optional[str] = None; keterangan: Optional[str] = ''
    payment_method_kode: Optional[str] = 'TRANSFER'
```
   - `payroll/routes/payroll_api_router.py:386`:
```python
class GajiMingguanBody(StrictBaseModel):
    minggu_ke: str; tgl_mulai: str; tgl_akhir: str; tanggal: str
    no_dokumen: Optional[str] = None; keterangan: Optional[str] = ''
    # Deprecated compatibility input: posting payroll records an accrual only.
    payment_method_kode: Optional[str] = None
```
   - `payroll/services/gaji_service.py:661`:
```python
            "tanggal": "",
            "payment_method_kode": "TRANSFER",
            "keterangan": f"Gaji Bulan {periode}",
            "lines": lines,
```
   - `routes/field_api.py:391`:
```python
        upah_body = UpahBody(
            ...
            payment_method_kode="TUNAI",
            ...
        )
```
   - **Repositories:** `payroll/repositories/gaji_repo.py`, `payroll/repositories/upah_repo.py`, dan `payroll/repositories/gaji_mingguan_repo.py` sama sekali tidak membaca maupun menulis `payment_method_kode`.
   - **Backward Compatibility Pydantic:** `core/models.py:12` mendefinisikan `StrictBaseModel` dengan `model_config = ConfigDict(allow_inf_nan=False)` (default Pydantic `extra='ignore'`). Jadi jika `payment_method_kode` dihapus dari `UpahBody`, `GajiBody`, dan `GajiMingguanBody`, payload lama yang masih menyertakan `payment_method_kode` akan diabaikan secara mulus tanpa 422, sekaligus caller baru tanpa field tersebut juga valid.

3. **Frontend Akrual Payroll:**
   - `frontend-v2/src/pages/GajiKantorPage.jsx`: `L148` (`payment_method_kode: 'TRANSFER'`), `L278` (`payment_method_kode: form.payment_method_kode`), `L486` (`payment_method_kode: row.payment_method_kode || 'TRANSFER'`), `L1546` (`payment_method_kode: 'TRANSFER'`).
   - `frontend-v2/src/pages/UpahLapanganPage.jsx`: `L91` (`payment_method_kode: form.payment_method_kode`), `L210` (`payment_method_kode: 'TRANSFER'`), `L367` (`payment_method_kode: 'TRANSFER'`), `L710` (`payment_method_kode: 'TRANSFER'`).
   - `frontend-v2/src/pages/GajiMingguanPage.jsx`: `L404` (`payment_method_kode: 'TRANSFER'`), `L456` (`payment_method_kode: 'TRANSFER'`), `L745` (`payment_method_kode: form.payment_method_kode`), dan `L1219` (`Status: Belum Dibayar (Utang) • Transfer`).

---

### A.4 Target 4 — Perbaikan *Silent Field Drops* (`rab_komponen_kode` & `location_kode`)

#### 1. `rab_komponen_kode` pada `petty_cash_lines`
1. **Backend Pydantic & Endpoint (`routes/petty_cash_api.py`):**
   - `PettyCashLineModel` (`routes/petty_cash_api.py:72-84`) tidak memiliki field `rab_komponen_kode` maupun `rab_ref_meta`:
```python
class PettyCashLineModel(BaseModel):
    tanggal_nota: str
    no_nota: Optional[str] = ''
    keterangan: str
    nominal: Decimal
    coa_kode: str
    cost_center: Optional[str] = None

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v
```
   - `pertanggungjawaban` — Draft path (`routes/petty_cash_api.py:1291-1299`): men-hardcode `None, ''`:
```python
                    c.execute(
                        "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
                        "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
                        "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            ptjwb_id, idx + 1, line.tanggal_nota, line.no_nota or '',
                            line.keterangan, to_sen(line.nominal), line.coa_kode, line.cost_center,
                            None, '', actor, b.petty_cash_index_id
                        )
                    )
```
   - `pertanggungjawaban` — Posted path (`routes/petty_cash_api.py:1349, 1365-1373`): `remaining_lines` menghilangkan `rab_komponen_kode`, dan INSERT men-hardcode `None, ''`:
```python
        remaining_lines = [{"tanggal_nota": l.tanggal_nota, "no_nota": l.no_nota, "keterangan": l.keterangan, "coa_kode": l.coa_kode, "cost_center": l.cost_center, "nominal_sen": to_sen(l.nominal)} for l in b.lines]
...
                    c.execute(
                        "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
                        "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
                        "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            doc['index_id'], max_id, line['tanggal_nota'], line['no_nota'],
                            line['keterangan'], alloc_amount, line['coa_kode'], line['cost_center'],
                            None, '', actor, ptjwb_id,
                        ),
                    )
```
   - **Validasi FK `rab_komponen(kode)`:** DDL memiliki `REFERENCES rab_komponen(kode) ON DELETE RESTRICT`, namun `pertanggungjawaban` tidak pernah memvalidasi apakah `rab_komponen_kode` ada di tabel `rab_komponen` atau terikat pada proyek `line.cost_center` (berbeda dengan `core/po_match_service.py:118-124` yang mewajibkan `cost_center` saat `rab_komponen_kode` diisi). Tanpa validasi aplikasi, `rab_komponen_kode` ilegal akan memicu `sqlite3.IntegrityError` (HTTP 500).
   - **GET/Detail/Print/RAB Integration:**
     - `get_settlement_drafts` (`routes/petty_cash_api.py:1885`) menggunakan `SELECT pl.*` (sudah mengembalikan `rab_komponen_kode` jika tersimpan).
     - `_petty_cash_expense_context` (`routes/petty_cash_api.py:328-336`) belum me-SELECT `pl.rab_komponen_kode`.
     - `core/po_match_service.py:333-346` (`get_variance_report`) hanya mengakumulasi `realisasi` dari `purchase_invoice_lines`, belum menyertakan `petty_cash_lines`.

2. **Frontend (`frontend-v2/src/pages/KasKecilPage.jsx`):**
   - `emptySettlementLine` (`L42-44`): `{ tanggal_nota: ..., no_nota: '--', keterangan: '', nominal: '', coa_kode: '', cost_center: '', item_kode: '', is_ops: false }` (belum ada `rab_komponen_kode`).
   - Load draft (`L516-526`): tidak memetakan `l.rab_komponen_kode`.
   - Submit draft/posted (`L563-570`, `L609-616`): memetakan baris tanpa normalisasi `rab_komponen_kode: line.rab_komponen_kode || null`, dan tabel modal pertanggungjawaban (`L2403-2523`) belum memiliki input pemilihan komponen RAB ketika proyek dipilih.

#### 2. `location_kode` pada `inv_stocktake_lines`
1. **Backend Pydantic, CRUD, Posting & Void (`routes/inventory_api.py`):**
   - `StocktakeLineBody` (`routes/inventory_api.py:1464-1468`) tidak memiliki field `location_kode`:
```python
class StocktakeLineBody(BaseModel):
    inv_item_kode: str
    lot_id: int | None = None
    qty_fisik: int
    keterangan: str | None = None
```
   - `create_stocktake` (`L1543-1569`), `update_stocktake` (`L1624-1650`), dan `import_stocktake` (`L2125-2138`) semuanya melakukan:
```python
                "INSERT INTO inv_stocktake_lines "
                "(header_kode, id, inv_item_kode, lot_id, qty_sistem, qty_fisik, harga_wa, keterangan, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
```
     sehingga `inv_stocktake_lines.location_kode` selalu dibiarkan `NULL` di database dan pengecekan `inv_stock_balances` (`L1543`, `L1624`, `L2125`) hanya memakai `location_kode` header.
   - `_post_stocktake_core` (`L1664, L1718, L1768-1777`): hanya memakai `location_kode = st.get("location_kode")` header untuk validasi `inv_locations`, cek stale `inv_stock_balances`, penulisan `inv_movement_lines.location_kode`, serta pengurangan `inv_stock_balances`.
   - `void_stocktake` (`L1892, L1915-1917`): mengembalikan `inv_stock_balances` hanya memakai `header_location_kode = st["location_kode"]`, mengabaikan `ln.get("location_kode")`.
   - `get_stocktake` (`L1498`): `SELECT * FROM inv_stocktake_lines` mengembalikan kolom `location_kode`, namun nilainya selalu `null`.
   - `_stocktake_worksheet_context` (`routes/report_pdf_api.py:1482-1503`): me-SELECT `l.*`, namun array `printable_rows` tidak meneruskan `location_kode` baris.

2. **Frontend (`frontend-v2/src/pages/InventoryStocktakePage.jsx`):**
   - `emptyLine` (`L40`): `{ inv_item_kode: '', qty_fisik: '', keterangan: '' }` — tanpa `location_kode`.
   - `handleSave` (`L96-105`): mengirim `location_kode: form.location_kode` di header, namun payload `lines` hanya `{ inv_item_kode, qty_fisik, keterangan }` tanpa `location_kode`.

---

## TAHAP B — TEMUAN, USULAN PERBAIKAN, STATUS FROZEN & KEPUTUSAN USER

### B.1 Ringkasan Temuan & Usulan Kode (`[KODE SAAT INI]` vs `[USULAN KODE PERBAIKAN]`)

> Seluruh usulan perbaikan mengikuti **Zero Hardcode**, **Zero DDL Change**, dan **ANSI-SQL Portabel** (`COALESCE`, `CASE WHEN`, tanpa fungsi tanggal/dialek khusus SQLite).

#### Temuan `F-22` & `F-23` (Target 1 — Relaksasi PTKP Non-Pemotong PPh 21)
- **Akar Masalah:**
  1. Validasi PTKP wajib dikunci mati di Pydantic (`WorkerBody` & `EmployeeBody`) tanpa melihat `is_pph21_withholder(c)` dan di Frontend (`EmployeesPage.jsx` & `WorkersPage.jsx`).
  2. `gaji_service.py` & `upah_service.py` memanggil `calculate_all` (`pph21_calculator._get_ptkp`) sebelum memeriksa `is_pph21_withholder(c)` — berpotensi **HTTP 500 `ValueError`** saat entitas non-pemotong atau bila `status_ptkp` bernilai `None`/kosong (termasuk melalui `import_routes.py:165`).
- **Usulan Perbaikan (Ringkas & Presisi):**
  - Pindahkan kewajiban `status_ptkp` dari validator statis Pydantic ke `EmployeeService` & `WorkerService` (yang punya akses `c` DB):
```python
# [KODE SAAT INI] payroll/routes/payroll_api_router.py:94-99 & 209-214
    @field_validator('status_ptkp', mode='after')
    @classmethod
    def validate_ptkp_not_empty(cls, v):
        if not v or str(v).strip() == "":
            raise ValueError("Status PTKP tidak boleh kosong. Wajib diisi untuk perhitungan pajak.")
        return v

# [USULAN KODE PERBAIKAN] payroll/routes/payroll_api_router.py (izinkan None saat parse; normalisasi)
    @field_validator('status_ptkp', mode='after')
    @classmethod
    def normalize_ptkp(cls, v):
        return str(v).strip() if v and str(v).strip() else None

# [USULAN KODE PERBAIKAN] payroll/services/employee_service.py & worker_service.py (cek dinamis DB)
from core.settings import is_pph21_withholder

def _validate_ptkp_for_entity(c, status_ptkp: str | None) -> None:
    clean_ptkp = (status_ptkp or "").strip() or None
    if is_pph21_withholder(c) and not clean_ptkp:
        raise HTTPException(400, "Status PTKP wajib diisi karena entitas berstatus Pemotong PPh 21.")
    if clean_ptkp:
        exists = c.execute(
            "SELECT 1 FROM tax_ptkp WHERE kode = :kode AND is_active = 1",
            {"kode": clean_ptkp},
        ).fetchone()
        if not exists:
            raise HTTPException(400, f"Status PTKP '{clean_ptkp}' tidak ditemukan atau tidak aktif.")
```
  - Di `gaji_service.py:324-354` & `upah_service.py:274-304`, cek `is_withholder = is_pph21_withholder(c)` **sebelum** menjalankan kalkulasi PPh 21 (`calculate_all` diberi flag `hitung_pph21=is_withholder` pada `payroll_orchestrator.py`, atau lewat wrapper try/except `ValueError -> HTTPException(400)`):
```python
# [KODE SAAT INI] payroll/services/gaji_service.py:324-354 (sama di upah_service.py:274-304)
    orch_res = calculate_all(
        c=c, ..., status_ptkp=tax_profile["status_ptkp"], ...
    )
    is_withholder = is_pph21_withholder(c)
    if not is_withholder:
        orch_res["pph21"]["pot_pph21_sen"] = 0
        ...

# [USULAN KODE PERBAIKAN]
    is_withholder = is_pph21_withholder(c)
    effective_ptkp = (tax_profile.get("status_ptkp") or "").strip()
    if is_withholder and not effective_ptkp:
        raise HTTPException(400, f"Status PTKP pegawai '{source_line.employee_kode}' wajib diisi karena perusahaan adalah Pemotong PPh 21.")
    try:
        orch_res = calculate_all(
            c=c, ..., status_ptkp=effective_ptkp, hitung_pph21=is_withholder, ...
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
```
  - Di `payroll/domain/payroll_orchestrator.py`: tambahkan parameter opsional `hitung_pph21: bool = True`. Jika `False`, lewati pemanggilan `calculate_pph21` dan kembalikan blok `pph21` bernilai nol (`pot_pph21_sen=0, pph21_refund_sen=0, current_dpp_sen=0, rate_applied_bp=0, metode_pajak='NON_PEMOTONG', kategori_ter='-', rate_kode='NON_PEMOTONG'`).
  - Di `frontend-v2/src/pages/EmployeesPage.jsx` & `WorkersPage.jsx`: muat `status_pemotong_pph21` (default `'1'` bila belum dimuat) dari `GET /api/settings`; tampilkan label `Status PTKP *` + blokir submit kosong hanya bila `isPemotongPPh21 === true`, dan jadikan opsional `(Opsional — Non-Pemotong PPh 21)` bila `false`.

#### Temuan `F-24` (Target 2 — Guard BPJS agar Tidak HTTP 500)
- **Akar Masalah:** `json.loads` tanpa guard di `_load_tax_context`, `dict.get("kelas_risiko_jkk", "4")` yang mengembalikan `None`, unhandled `ValueError` dari `_jkk_kode` & `resolve_statutory_rate` di `bpjs_calculator.py`, serta query tarif tetap dijalankan saat `bruto_bpjs_sen <= 0`.
- **Usulan Perbaikan:**
```python
# [KODE SAAT INI] gaji_service.py:56-70 (dan upah_service.py:61-77)
def _load_tax_context(c):
    return {
        "rates": {},
        "base_bpjs": json.loads(get_setting(c, "dasar_pengenaan_bpjs", '["gaji_pokok"]')),
        ...
    }

# [USULAN KODE PERBAIKAN] helper bersama untuk parse setting JSON array secara aman
def _parse_json_list_setting(c, key: str, default_list: list[str], label: str) -> list[str]:
    raw = get_setting(c, key, "")
    if not raw or not str(raw).strip():
        return list(default_list)
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        raise HTTPException(400, f"Konfigurasi '{label}' ({key}) tidak valid (bukan JSON array).")
    if not isinstance(parsed, list):
        raise HTTPException(400, f"Konfigurasi '{label}' ({key}) harus berupa daftar komponen.")
    return [str(x).strip() for x in parsed if str(x).strip()]
```
```python
# [KODE SAAT INI] gaji_service.py:330-332 & upah_service.py:280-282
        kelas_risiko_jkk=employee.get("kelas_risiko_jkk", "4"),

# [USULAN KODE PERBAIKAN]
        kelas_risiko_jkk=str(employee.get("kelas_risiko_jkk") or "4").strip() or "4",
```
```python
# [KODE SAAT INI] payroll/domain/bpjs_calculator.py:104-121
    if ikut_bpjs_kes == 1:
        kes_cap_sen  = _get_cap(c, "BPJS_KES_CAP", tanggal)
        ...
    if ikut_bpjs_tk == 1:
        jht_rate_ee  = _get_rate(c, "BPJS_TK_JHT", tanggal)
        ...

# [USULAN KODE PERBAIKAN] Short-circuit jika bruto_bpjs_sen <= 0 + pesan bisnis jelas
    if bruto_bpjs_sen <= 0:
        return result
```
  - Selain itu, seluruh panggilan `calculate_bpjs` / `calculate_all` di `gaji_service.py` dan `upah_service.py` wajib menangkap `ValueError` / `TypeError` dan mengubahnya menjadi `HTTPException(400, detail=str(e))` sehingga kegagalan tarif `tax_rates` atau `kelas_risiko_jkk` tidak pernah menghasilkan `HTTP 500`. Guard `_journal_accounts` dipertahankan (BPJS = 0 tidak meminta COA BPJS; BPJS > 0 tanpa COA BPJS melempar `HTTP 400` dari `require_setting`).

#### Temuan `F-25` (Target 3 — Hapus Field Siluman `payment_method_kode` di Akrual Payroll)
- **Usulan Perbaikan:**
```python
# [KODE SAAT INI] payroll/routes/payroll_api_router.py:249, 279, 386
class UpahBody(StrictBaseModel):
    ...
    payment_method_kode: str
class GajiBody(StrictBaseModel):
    ...
    payment_method_kode: Optional[str] = 'TRANSFER'
class GajiMingguanBody(StrictBaseModel):
    ...
    payment_method_kode: Optional[str] = None

# [USULAN KODE PERBAIKAN]
# Hapus field payment_method_kode dari UpahBody, GajiBody, dan GajiMingguanBody.
# StrictBaseModel (ConfigDict(allow_inf_nan=False)) memakai extra='ignore',
# sehingga payload lama yang masih mengirim payment_method_kode tidak error 422 (backward-compatible),
# sedangkan payload baru tanpa payment_method_kode diizinkan penuh.
```
  - Bersihkan juga `"payment_method_kode": "TRANSFER"` di `payroll/services/gaji_service.py:661`, `payment_method_kode="TUNAI"` di `routes/field_api.py:391`, serta state/payload/tampilan `payment_method_kode` / `• Transfer` di `GajiKantorPage.jsx` (`L148, 278, 486, 1546`), `UpahLapanganPage.jsx` (`L91, 210, 367, 710`), dan `GajiMingguanPage.jsx` (`L404, 456, 745, 1219` -> ubah teks `L1219` menjadi `Status: Belum Dibayar (Utang)`).

#### Temuan `F-26` & `F-27` (Target 4A — Silent Field Drop `rab_komponen_kode` di `petty_cash_lines`)
- **Usulan Perbaikan:**
```python
# [KODE SAAT INI] routes/petty_cash_api.py:72-84
class PettyCashLineModel(BaseModel):
    tanggal_nota: str
    no_nota: Optional[str] = ''
    keterangan: str
    nominal: Decimal
    coa_kode: str
    cost_center: Optional[str] = None

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

# [USULAN KODE PERBAIKAN]
class PettyCashLineModel(BaseModel):
    tanggal_nota: str
    no_nota: Optional[str] = ''
    keterangan: str
    nominal: Decimal
    coa_kode: str
    cost_center: Optional[str] = None
    rab_komponen_kode: Optional[str] = None
    rab_ref_meta: str = ''

    @field_validator('cost_center', 'rab_komponen_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v
```
  - Di `routes/petty_cash_api.py` dalam fungsi `pertanggungjawaban` (validasi loop baris sebelum branch draft/posted):
    - Jika `line.rab_komponen_kode` terisi:
      1. Wajib pastikan `line.cost_center` terisi (tolak `HTTP 400` jika kosong).
      2. Validasi dengan query ANSI-SQL bahwa `rab_komponen.kode = :kode` eksis pada versi RAB berstatus `'APPROVED'` dan `is_active = 1` milik proyek `cost_center` tersebut (`JOIN rab_item ... JOIN rab_version ... JOIN rab_project`), tolak `HTTP 400` jika tidak valid (mencegah `IntegrityError` 500 dari `ON DELETE RESTRICT`).
    - Pada Draft path (`L1291-1299`): ganti `None, ''` menjadi `line.rab_komponen_kode, line.rab_ref_meta or ''`.
    - Pada Posted path (`L1349, L1365-1373`): sertakan `"rab_komponen_kode": l.rab_komponen_kode, "rab_ref_meta": l.rab_ref_meta or ''` pada `remaining_lines`, lalu ganti `None, ''` pada INSERT (`L1371`) menjadi `line['rab_komponen_kode'], line['rab_ref_meta']`.
  - Di `frontend-v2/src/pages/KasKecilPage.jsx`: tambahkan `rab_komponen_kode: ''` di `emptySettlementLine` (`L42`), pemetaan `loadDraft` (`L516`), normalisasi submit (`L563, L609`), serta dropdown komponen RAB per baris (aktif saat `line.cost_center` dipilih, auto-clear ke `''` saat `cost_center` berubah/kosong).

#### Temuan `F-28` (Target 4B — Silent Field Drop `location_kode` di `inv_stocktake_lines`)
- **Usulan Perbaikan:**
```python
# [KODE SAAT INI] routes/inventory_api.py:1464-1468
class StocktakeLineBody(BaseModel):
    inv_item_kode: str
    lot_id: int | None = None
    qty_fisik: int
    keterangan: str | None = None

# [USULAN KODE PERBAIKAN]
class StocktakeLineBody(BaseModel):
    inv_item_kode: str
    lot_id: int | None = None
    qty_fisik: int
    keterangan: str | None = None
    location_kode: str | None = None
```
  - Pada `create_stocktake` (`L1543-1569`), `update_stocktake` (`L1624-1650`), dan `import_stocktake` (`L2125-2138`):
    - Selesaikan lokasi efektif baris: `line_loc = (ln.location_kode or "").strip() or body.location_kode`. Validasi `line_loc` terhadap `inv_locations WHERE kode = :kode AND branch_id = :branch_id AND is_active = 1`.
    - Cek `qty_sistem` terhadap `line_loc` dan simpan `line_loc` ke kolom `location_kode` pada `INSERT INTO inv_stocktake_lines`.
  - Pada `_post_stocktake_core` (`L1718, L1768-1777`) & `void_stocktake` (`L1915-1917`): gunakan `line_loc = ln.get("location_kode") or st.get("location_kode")` secara konsisten saat cek saldo `inv_stock_balances`, pengurangan adjustment, dan pemulihan saat void (serta kelompokkan `inv_movements` per lokasi bila suatu saat baris memiliki lokasi berbeda dari header, atau batasi sementara bahwa `line_loc` wajib valid & tercatat pada mutasi).
  - Di `frontend-v2/src/pages/InventoryStocktakePage.jsx`: tambahkan `location_kode` pada `emptyLine` (`L40`) dan sertakan `location_kode: l.location_kode || form.location_kode` pada `handleSave` (`L100-104`).

---

### B.2 Daftar Status `[FULL FROZEN FILE]` & OS `IsReadOnly` Seluruh File Terdampak

| No | Path File | Target | Marker di Kode | Ada di `frozen_list.txt`? | OS `IsReadOnly` |
|---|---|---|---|---|---|
| 1 | `payroll/routes/payroll_api_router.py` | T1, T3 | `[FULL FROZEN FILE]` | Ya | `False` |
| 2 | `payroll/services/employee_service.py` | T1 | `-` | Tidak | `False` |
| 3 | `payroll/services/worker_service.py` | T1 | `-` | Tidak | `False` |
| 4 | `payroll/repositories/employee_repo.py` | T1 | `[FULL FROZEN FILE]` | Ya | `False` |
| 5 | `payroll/repositories/worker_repo.py` | T1 | `[FULL FROZEN FILE]` | Ya | `False` |
| 6 | `payroll/services/gaji_service.py` | T1, T2, T3 | `[FULL FROZEN FILE]` | Ya | `False` |
| 7 | `payroll/services/upah_service.py` | T1, T2 | `-` | Ya | `False` |
| 8 | `payroll/services/gaji_mingguan_service.py` | T2, T3 | `[FULL FROZEN FILE]` | Ya | `False` |
| 9 | `payroll/domain/payroll_orchestrator.py` | T1, T2 | `[FULL FROZEN FILE]` | Ya | `False` |
| 10 | `payroll/domain/pph21_calculator.py` | T1 | `[FULL FROZEN FILE]` | Ya | `False` |
| 11 | `payroll/domain/bpjs_calculator.py` | T2 | `[FULL FROZEN FILE]` | Ya | `False` |
| 12 | `core/settings.py` | T1, T2 | `-` | Tidak | `False` |
| 13 | `core/tax_policy.py` | T2 | `-` | Tidak | `False` |
| 14 | `routes/field_api.py` | T3 | `-` | Tidak | `False` |
| 15 | `routes/import_routes.py` | T1 (side) | `-` | Tidak | `False` |
| 16 | `routes/payroll_tax_report_api.py` | T1 (side) | `-` | Tidak | `False` |
| 17 | `routes/petty_cash_api.py` | T4A | `[FULL FROZEN FILE]` | Ya | `False` |
| 18 | `core/po_match_service.py` | T4A (side) | `[FULL FROZEN FILE]` | Ya | `False` |
| 19 | `routes/inventory_api.py` | T4B | `[FULL FROZEN FILE]` | Ya | `False` |
| 20 | `routes/report_pdf_api.py` | T4B (side) | `[FULL FROZEN FILE]` | Ya | `False` |
| 21 | `frontend-v2/src/pages/EmployeesPage.jsx` | T1 | `[FULL FROZEN FILE]` | Ya | `False` |
| 22 | `frontend-v2/src/pages/WorkersPage.jsx` | T1 | `[FULL FROZEN FILE]` | Ya | `False` |
| 23 | `frontend-v2/src/pages/GajiKantorPage.jsx` | T3 | `[FULL FROZEN FILE]` | Ya | `False` |
| 24 | `frontend-v2/src/pages/UpahLapanganPage.jsx` | T3 | `-` | Ya | `False` |
| 25 | `frontend-v2/src/pages/GajiMingguanPage.jsx` | T3 | `[FULL FROZEN FILE]` | Ya | `False` |
| 26 | `frontend-v2/src/pages/KasKecilPage.jsx` | T4A | `-` | Ya | `False` |
| 27 | `frontend-v2/src/pages/InventoryStocktakePage.jsx` | T4B | `[FULL FROZEN FILE]` | Ya | `False` |
| 28 | `frontend-v2/src/pages/LaporanPajakGajiPage.jsx` | T1 (side) | `-` | Tidak | `False` |
| 29 | `migrations/runner.py` | Referensi DDL | `[FULL FROZEN FILE]` | Ya | **`True`** *(Read-Only OS, tidak diubah)* |

> **Catatan Otorisasi Tahap C:** Mayoritas file terdampak berstatus `[FULL FROZEN FILE]` / tercantum di `00_SYSTEMATRIBUT/frozen_list.txt` meski `IsReadOnly=False`. Sesuai protokol `frozen_list.txt`, eksekusi Tahap C wajib mendapat otorisasi eksplisit User atas daftar file yang disentuh.

---

### B.3 Risiko & Keputusan Bisnis yang Perlu Dikunci User Sebelum Tahap C

1. **Keputusan Target 1 — Pengisian `personnel_tax_profiles.status_ptkp` (`NOT NULL`) & Tampilan Laporan Pajak Saat Non-Pemotong:**
   - DDL `personnel_tax_profiles.status_ptkp` bersifat `TEXT NOT NULL`, sedangkan `employees.status_ptkp` & `workers.status_ptkp` adalah `TEXT DEFAULT NULL`.
   - **Opsi A (Direkomendasikan — Zero DDL Change):** Master `employees`/`workers` menyimpan `NULL` ketika entitas Non-Pemotong dan PTKP dikosongkan user; `employee_repo`/`worker_repo` tetap menyimpan `"TK/0"` ke `personnel_tax_profiles.status_ptkp` (sudah berlaku saat ini: `b.status_ptkp or "TK/0"`) sebagai placeholder skema, sementara `gaji_service`/`upah_service` melewati kalkulasi PPh 21 saat `is_pph21_withholder(c) == False`.
   - **Pertanyaan tambahan:** Apakah `import_routes.py` (`F-23`) dan fallback `'TK/0'` di `payroll_tax_report_api.py` (`F-29`, agar tampil `"-"` saat `status_ptkp IS NULL` pada Non-Pemotong) ikut dibetulkan di T-04 atau ditunda?
2. **Keputusan Target 2 — Guard BPJS & Penanganan Draft vs Posted:**
   - Apakah pada tahap Draft/Calculate tetap mengizinkan kalkulasi jika COA BPJS belum diisi (hanya wajib saat `Posted` di `_journal_accounts`), atau perlu validasi COA BPJS sejak `/calculate` ketika `ikut_bpjs_* == 1`?
   - Mengonfirmasi konversi seluruh `ValueError` / `JSONDecodeError` / `TypeError` di `_load_tax_context`, `_jkk_kode`, dan `resolve_statutory_rate` menjadi `HTTPException(400, ...)` serta *short-circuit* BPJS = `0` bila `bruto_bpjs_sen <= 0`.
3. **Keputusan Target 3 — `payment_method_kode` pada `UpahBody`, `GajiBody`, `GajiMingguanBody`:**
   - Mengonfirmasi penghapusan total field `payment_method_kode` dari ketiga Pydantic model (`UpahBody`, `GajiBody`, `GajiMingguanBody`), `gaji_service.py:661`, `routes/field_api.py:391`, serta `GajiKantorPage.jsx`, `UpahLapanganPage.jsx`, `GajiMingguanPage.jsx` — dengan `StrictBaseModel` (`extra='ignore'`) menjaga kompatibilitas mundur payload lama yang masih mengirim key tersebut.
4. **Keputusan Target 4A — `rab_komponen_kode` pada `petty_cash_lines`:**
   - **Pencairan ke RAB:** Saat ini `core/po_match_service.py:333-346` (`get_variance_report`) hanya menjumlahkan realisasi RAB dari `purchase_invoice_lines`, belum dari `petty_cash_lines`. Mohon konfirmasi apakah di T-04 cukup memperbaiki persistensi + validasi FK `rab_komponen_kode` di `petty_cash_api.py` + UI `KasKecilPage.jsx` *(atau sekalian memasukkan `petty_cash_lines` ke `get_variance_report` di `core/po_match_service.py`)*.
   - **API Daftar Komponen RAB untuk Modal Kas Kecil:** Pastikan apakah UI Kas Kecil memuat daftar komponen RAB aktif proyek dari endpoint RAB eksisting (saat `cost_center` baris dipilih) atau cukup input/dropdown ketika proyek memiliki RAB `APPROVED`.
5. **Keputusan Target 4B — `location_kode` pada `inv_stocktake_lines`:**
   - **Single-Location Header vs Multi-Location Lines:** Di `inv_stocktakes` (header) ada `location_kode` wajib (`StocktakeBody.location_kode: str`). Jika baris `StocktakeLineBody` mengisi `location_kode` opsional (default mewarisi `body.location_kode`), apakah:
     - **Opsi 1:** Setiap baris wajib mengikuti lokasi gudang header (disimpan eksplisit ke `inv_stocktake_lines.location_kode` sebagai denormalisasi/audit snapshot konsisten), **atau**
     - **Opsi 2:** Setiap baris boleh memiliki `location_kode` berbeda dari header (yang berarti `_post_stocktake_core` & `void_stocktake` harus mengelompokkan `inv_movements` per `location_kode` karena `inv_movements` hanya punya 1 kolom `location_kode` di header)?
