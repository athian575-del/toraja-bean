# AGENTIC AI BRIEF: UNIVERSAL PRODUCTION DATABASE PARITY & INTEGRITY AUDIT

Execute a strictly READ-ONLY, 100% factual database parity and data-integrity audit. Your sole objective is to verify whether the manually migrated Production Database is 100% structurally and relationally identical to the active legal blueprint defined in `migrations/runner.py` and the current version target in `core/version.py`.

---

## 1. STRICT READ-ONLY & FROZEN FILE MANDATE

* **Zero Mutation on Production DB**: You are strictly forbidden from executing `ALTER`, `DROP`, `CREATE`, `INSERT`, `UPDATE`, `DELETE`, or `TRUNCATE` on the Production Database. Do not auto-fix, heal, or patch any discrepancies.
* **Driver-Level Engine Lock (MANDATORY)**: All connections to the Production Database MUST be physically locked at the SQLite engine level using the URI read-only parameter and explicit pragma:
  ```python
  from urllib.request import pathname2url
  prod_uri = f"file:{pathname2url(os.path.abspath(target_path))}?mode=ro"
  prod_conn = sqlite3.connect(prod_uri, uri=True, timeout=15.0)
  prod_conn.execute("PRAGMA query_only = ON;")
  ```
  This ensures any write operation is physically rejected by the SQLite C-engine driver.
* **Frozen Blueprint**: `migrations/runner.py` is a physically locked, frozen legal blueprint. Do not modify it under any circumstances. If you need to run a script to compare schemas, use a temporary, standalone read-only inspection script (e.g. `tools/audit_db_parity.py`).

---

## 2. DYNAMIC CLEAN-ROOM DIFFING (VERSION-AGNOSTIC)

Never hardcode or assume version numbers or table lists. Perform an exact, programmatic comparison by:

1. **Dynamic Active DB Path Resolution**:
   * Prior to querying the user, always resolve the active database path from `configdb/db_settings.json` via `core.database.db_resolver.resolve_db_path()`.
   * Present this detected active path (`db_folder` + `db_name`) as the primary recommended option to the user for explicit confirmation.
2. **In-Memory Blueprint Generation**:
   * Dynamically read the active target DBV from `core/version.py` / `config/seed_schema_version.json`.
   * Instantiate an isolated, temporary in-memory reference database (`:memory:`) configured with `conn.row_factory = sqlite3.Row` (or a dictionary-compatible adapter), generated directly by executing `_create_database(conn)` and `_seed_data(conn)` from `migrations/runner.py`. Note: `_seed_bundle_defaults()` accesses columns by dictionary key (`row['id']`); raw tuple cursors will throw a TypeError.
3. **Full Catalog Metadata Extraction**:
   * Extract catalog metadata from both the Legal Reference Blueprint and the Actual Production Database:
     - `sqlite_master` (tables, triggers, indexes, views)
     - `PRAGMA table_info` (columns, types, NOT NULL, DEFAULT, PK)
     - `PRAGMA index_list` and `PRAGMA index_info` (all explicit & unique indexes)
     - `PRAGMA foreign_key_list` (single & composite FK relations, target table/columns, ON DELETE / ON UPDATE actions)
4. **Verbatim & Normalized Comparison**:
   * Compare every single object verbatim against the dynamically generated reference.

---

## 3. MANDATORY VERIFICATION CHECKLIST

Verify and report exact 100% alignment across all legal pillars defined in `migrations/runner.py`:

### A. Tables, Columns & Order
* Check for missing or extra tables, exact column names, physical column ordering, data types (enforcing the strict `INTEGER` sen contract for all monetary columns), `NOT NULL` rules, and `DEFAULT` values.
* **Literal Normalization Guard**: When comparing `DEFAULT` values, normalize outer quotes and whitespace (e.g., `'DRAFT'` vs `'DRAFT'`, `0` vs `'0'`) to eliminate cosmetic false-positive alerts.

### B. Primary Keys, Foreign Keys & Identifier Contract
* Verify all PKs, composite PKs, and FKs (target table, target column, and `ON DELETE RESTRICT/SET NULL/CASCADE` rules).
* Verify strict compliance with **System Contract #6** (`_id` for internal table PK vs `_kode` for cross-domain FKs) and all composite foreign keys.

### C. Indexes & Partial Unique Indexes
* Verify 100% parity across all standard indexes, composite indexes, expression indexes, and conditional (`WHERE`) partial unique indexes defined in the blueprint.

### D. Immutability Triggers & CHECK Constraints
* Verify that all table-level and column-level CHECK constraints match verbatim, and confirm the existence and exact SQL definition of all append-only/immutability triggers defined in `migrations/runner.py`.
* **Deterministic CHECK Parser Guard (Anti-Catastrophic-Backtracking)**:
  - **PROHIBITED**: Using nested or alternating regular expressions (such as `CHECK\s*(\((?:[^()]+|\([^()]*\))*\))`) to extract `CHECK` clauses from DDL. On large table definitions with nested parentheses, this causes exponential regex backtracking ($O(2^N)$) and freezes process execution indefinitely.
  - **MANDATORY**: Use a deterministic linear ($O(N)$) bracket-depth counter loop to extract parenthesized `CHECK (...)` clauses safely and instantaneously.

### E. Migrated Data Relational Integrity & Placement
* Run read-only `PRAGMA foreign_key_check` on Production to expose any orphaned records, broken FKs, or data misplaced into wrong tables/columns during manual migration.
* Verify that all existing migrated rows strictly satisfy current CHECK constraints and monetary integer rules (no float/REAL in monetary columns, no negative amounts where forbidden).
* Verify that no operational business transactions (`journal_header`, `kasbon`, `petty_cash`, `purchase_orders`, `purchase_invoices`, `sales_invoices`, `upah_header`, `gaji_kantor_header`, `fixed_assets`, `kwitansi`, `vendor_contracts`, `project_contract_addendums`) possess `branch_id = 0` (SYSTEM_ROOT / NULL STATE). For master data, only flag records that are operational/branch-scoped and improperly retain `branch_id = 0` outside of legitimate system seeds/global corporate masters (`branches` root 0, system default `admin`, and national units like `rab_satuan`).

### F. System Seeds, Versions & Sequences
* Verify that `schema_version` in Production matches all versions registered in `migrations/runner.py` and `config/seed_schema_version.json` up to the latest active DBV.
* Verify mandatory seed records (`action_registry`, `module_registry`, `numbering_rules`, `settings`).
* Verify that `sqlite_sequence` does not lag behind `MAX(id)` for tables utilizing `AUTOINCREMENT`.
* **Context-Aware Numbering Rules Evaluation Guard (Anti-False-Positive)**:
  - The ERP system uses **monthly periodic sequence resets** (`period_type = 'monthly'`) formatted as `[PREFIX]-[YYMM]-[SEQ]`.
  - Furthermore, multiple distinct business entities share the **same physical table** (e.g. `journal_header` is shared by `payment`, `journal`, `KM`, `KK`, `petty_cash_pertanggungjawaban`).
  - **MANDATORY RULE**: When auditing `numbering_rules.current_sequence`, NEVER perform a global unconstrained `SELECT MAX(sequence)` across the entire table. The evaluation MUST be strictly scoped to the entity's distinct `prefix` and its active period (`last_period`) using `WHERE col LIKE '{prefix}-{last_period}-%'`.
  - Do not cross-compare numbers across different monthly cycles (e.g., September's 5 transactions do not invalidate October's counter of 2) or between different entities sharing a table.

---

## 4. REPORTING FORMAT (ZERO AMBIGUITY)

Do not overengineer or propose architectural changes. Output your report strictly as a factual audit matrix:

* **Detected Target Version**: State the active DBV dynamically detected from `migrations/runner.py` & `core/version.py` vs. the highest version found in Production's `schema_version`.
* **100% Identical Components**: Summary count of verified tables, columns, indexes, triggers, and FKs.
* **Discrepancy Log Table**:
  `| Category | Object Name | Legal Blueprint Standard (runner.py) | Actual Production DB State | Write/Integrity Risk |`
* **Data & FK Violations Table**:
  `| Anomaly Type | Table | Target / Column | Row Count | Sample Keys (kode/id) | Detailed Explanation |`

If you need the exact file path of the Production Database before running the read-only comparison, resolve `configdb/db_settings.json` first, then stop and ask the user to confirm.

