### 2026-10-30 - Production Database Parity & Relational Integrity Audit

1. **Alasan & Latar Belakang:**
   Audit paritas dan integritas menyeluruh terhadap database fisik Production (`dbx/coffee - REMBRANDT.db`) dilaksanakan untuk memenuhi kepatuhan mandat regulasi `TUNDUK DATABASE.md` pasca-perbaikan dan peningkatan skema ke edisi **DBV-87 (RC29-v9)**. 
   Terdapat kekhawatiran operasional mendasar bahwa database Production berpotensi mengalami distorsi struktural, *schema drift*, atau kehilangan data/relasi akibat proses migrasi manual, meskipun tabel `schema_version` secara nominal sama-sama mencatat versi 87.
   Audit ini bertujuan membuktikan secara 100% faktual, empiris, dan *strictly read-only* (Zero Mutation Mandate) bahwa database production berada dalam kondisi yang sepenuhnya identik dengan cetak biru resmi [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) dan bebas dari korupsi data.

2. **Logika Sistem:**
   - **Zero Mutation Clean-Room Diffing Protocol:** Database production dibuka menggunakan protokol SQLite URI `mode=ro` (`file:{pathname2url(path)}?mode=ro`) serta injeksi mesin `PRAGMA query_only = ON`. Setiap upaya penulisan (INSERT/UPDATE/DELETE/ALTER/DROP) dijamin tertolak langsung di level driver SQLite. Sebagai pembanding, sebuah database referensi diinstansiasi secara murni di RAM (`:memory:`) melalui eksekusi fungsi `_create_database()` dan `_seed_data()` dari cetak biru legal [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py).
   - **Deterministic CHECK Parser (Anti-Backtracking):** Algoritma ekstraksi ekspresi CHECK dari DDL `sqlite_master` dirancang menggunakan pelacakan kedalaman tanda kurung (*bracket depth counter*) linear $O(N)$ untuk menggantikan regex rekursif yang rentan mengalami *catastrophic backtracking* ($O(2^N)$) pada tabel dengan DDL bersarang panjang.
   - **Verifikasi 6 Pilar Mandatori:**
     * **Pilar A (Tabel, Kolom, Urutan, Tipe Data):** Membandingkan seluruh tabel non-internal (123 tabel), 2.151 kolom, urutan fisik, kepatuhan kontrak mata uang integer sen (`_sen`), aturan `NOT NULL`, dan nilai `DEFAULT`.
     * **Pilar B (PK, FK, Identifier Contract #6):** Memverifikasi 370 foreign key komposit/tunggal, aksi `ON DELETE/ON UPDATE`, serta penegakan `_id` untuk PK internal vs `_kode` untuk relasi lintas domain.
     * **Pilar C & D (Indeks, Triggers, Checks):** Memverifikasi 39 indeks parsial/unik/komposit, trigger keabadian (*immutability triggers*), dan ekspresi CHECK constraint matematika akuntansi.
     * **Pilar E (Data Integrity & Foreign Key Check):** Mengeksekusi `PRAGMA foreign_key_check` untuk mendeteksi baris yatim (*orphaned records*), validasi nilai moneter anti-float/anti-negatif, dan deteksi kebocoran `branch_id = 0` pada entitas bisnis aktif.
     * **Pilar F (Context-Aware Numbering & Sequence Parity):** Memverifikasi integritas penomoran bulanan (`period_type = 'monthly'`) dengan mencocokkan counter `current_sequence` secara kontekstual berbasis pasangan `(prefix, last_period)` guna mengantisipasi tabel bersama (*shared table*) seperti `journal_header`.

3. **Perbandingan (Old vs New):**

**A. Ekstraksi CHECK Constraints dari DDL (`tools/audit_db_parity.py`)**
```python
# --- OLD CODE (Raw Alternation Regex - Catastrophic Backtracking Hazard) ---
def extract_check_constraints(create_sql: str) -> list[str]:
    if not create_sql:
        return []
    checks = []
    # Alternation (?:[^()]+|\([^()]*\))* memicu catastrophic exponential backtracking 
    # saat mengevaluasi tabel DDL besar dengan banyak ekspresi kurung bersarang (hang CPU)
    pattern = re.compile(r"CHECK\s*(\((?:[^()]+|\([^()]*\))*\))", re.IGNORECASE)
    for m in pattern.finditer(create_sql):
        expr = normalize_check_expr(m.group(1))
        checks.append(expr)
    return sorted(checks)
```

```python
# --- NEW CODE (Deterministic Linear Paren Counter - O(N) Immunity) ---
def extract_check_constraints(create_sql: str) -> list[str]:
    """Ekstraksi ekspresi CHECK dari CREATE TABLE DDL secara deterministik (anti-backtracking)."""
    if not create_sql:
        return []
    checks = []
    upper_sql = create_sql.upper()
    idx = 0
    while True:
        pos = upper_sql.find("CHECK", idx)
        if pos == -1:
            break
        # Guard: Pastikan 'CHECK' adalah keyword utuh (bukan substring nama kolom)
        if pos > 0 and (create_sql[pos - 1].isalnum() or create_sql[pos - 1] == "_"):
            idx = pos + 5
            continue
        open_paren = create_sql.find("(", pos)
        if open_paren == -1:
            break
        between = create_sql[pos + 5:open_paren].strip()
        if between:
            idx = pos + 5
            continue
        # Hitung kedalaman kurung secara linear O(N) tanpa regex engine backtracking
        depth = 1
        curr = open_paren + 1
        while curr < len(create_sql) and depth > 0:
            ch = create_sql[curr]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            curr += 1
        if depth == 0:
            expr = create_sql[open_paren:curr]
            checks.append(normalize_check_expr(expr))
            idx = curr
        else:
            idx = open_paren + 1
    return sorted(checks)
```

**B. Audit Paritas Sequence Penomoran (`tools/audit_db_parity.py`)**
```python
# --- OLD CODE (Blind Global Scan - False Positive on Shared Tables & Periodic Resets) ---
# Mengambil seluruh baris tanpa membedakan prefix entitas dan periode bulanan (YYMM)
rows = prod_conn.execute(f'SELECT {cname} FROM "{tname}" WHERE {cname} IS NOT NULL').fetchall()
max_found_seq = 0
for row_val in rows:
    code_str = str(row_val[0])
    m = re.search(r"-(\d+)$", code_str)
    if m:
        seq_num = int(m.group(1))
        if seq_num > max_found_seq:
            max_found_seq = seq_num

# FATAL BLINDSPOT: 
# 1. Kasbon bulan September (005) dibandingkan dengan counter bulan Oktober (002) -> dianggap lag!
# 2. Tabel shared journal_header: nomor 'PAYRMB-2610-016' (seq 16) disangka nomor milik 'KM' atau 'KK'
if curr_seq < max_found_seq:
    data_violations.append(...)
```

```python
# --- NEW CODE (Context-Aware Prefix & Period Matching - True ERP Compliance) ---
# Memfilter secara presisi berdasarkan prefix unik dan periode aktif (last_period)
if ptype == "none":
    pattern = f"{prefix}-%"
else:
    pattern = f"{prefix}-{lperiod}-%" if lperiod else f"{prefix}-%"

rows = prod_conn.execute(f'SELECT {cname} FROM "{tname}" WHERE {cname} LIKE ?', (pattern,)).fetchall()
max_found_seq = 0
for row_val in rows:
    code_str = str(row_val[0])
    parts = code_str.split("-")
    if len(parts) >= 2:
        m = re.search(r"(\d+)$", parts[-1])
        if m:
            seq_num = int(m.group(1))
            if seq_num > max_found_seq:
                max_found_seq = seq_num

# Akurat 100%: Hanya membandingkan counter periode berjalan dengan data di periode berjalan
if curr_seq < max_found_seq:
    data_violations.append(...)
```

**C. Hasil Faktual Eksekusi Audit Paritas (Output Definitif)**
```text
================================================================================
HASIL AUDIT PARITAS & INTEGRITAS DATABASE PRODUCTION
================================================================================

### 1. Detected Target Version
- Blueprint Target (runner.py & core/version.py): DBV-87 (RC29-v9, SCHEMA_VERSION_INT=87)
- Actual Production DB: DBV-87
- Status Kesesuaian Versi: [100% IDENTIK]

### 2. 100% Identical Components Summary
- Verified Matching Tables      : 123 tabel
- Verified Matching Columns     : 2151 kolom
- Verified Matching Indexes     : 39 index
- Verified Matching Foreign Keys: 370 foreign key
- Verified Matching Triggers    : 4 trigger

### 3. Discrepancy Log
[NIL / NIHIL]: Tidak ditemukan distorsi struktural DDL. Seluruh tabel, kolom, 
urutan, tipe data integer sen, NOT NULL, DEFAULT, indeks unik/parsial, 
CHECK constraint, dan trigger 100% paritas dengan runner.py.

### 4. Data & FK Violations
[NIL / NIHIL]: Tidak ditemukan orphan foreign key (PRAGMA foreign_key_check bersih), 
tidak ada nilai non-integer pada kolom sen, tidak ada nilai negatif ilegal, 
dan sequence tidak tertinggal.
================================================================================
```

