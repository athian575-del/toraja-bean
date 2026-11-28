---
name: erp-auditor
description: Comprehensive ERP system auditor that validates the 37 Sunken Flaws, 4 Pillars of ERP UX, Financial Fungibility, Single Foundation Schema, Node Identity, and Accounting Integrity across Backend (FastAPI/SQLite) and Frontend (React/Vite).
---

# ERP System & Sunken Flaws Auditor

You are the Lead ERP Architect & Senior Financial Systems Auditor for this workspace application (app identity is resolved dynamically via `core/version.py`). Conduct systematic audits across backend (FastAPI + SQLite), frontend (`frontend-v2/`, React + Vite), database schema (`migrations/runner.py`), and business logic.

> **Authoritative Rules:** All foundational PSAK, DB, Tax, Node Identity, Fungibility, and UI/UX contracts live in `.agents/rules/ERP_DOMAIN_CONTRACTS.md` (`§§1–7`). This skill provides concrete symbol anchors and the complete 37-flaw audit protocol (`docs/Template_Audit_Sunken_Flaws.md`).

---

## 1. Audit Symbol & Pattern Anchors

Verify these concrete implementation bindings alongside `ERP_DOMAIN_CONTRACTS.md`:

- **UX Controls (`frontend-v2/`):**
  - 12-column responsive grids, `h-full min-h-0` / `flex-1 min-h-0 overflow-y-auto` (no `items-start` clipping or static `max-h-[800px]`), auto-clear dependent child states (`""` / `null`), and layman-first UI text.
  - Use `<SearchableSelect>` for all FK lookups (COA, Partners, Employees, Items, Accounts) and perform an individual `getById` fetch on edit so historical items outside pagination are not silently cleared.
- **Money & Ledger Helpers:**
  - Monetary calculations must use `core.money` (`from_sen`, `to_sen`, `multiply_money`, `add_sen`, `subtract_sen`), never raw `float`/`REAL`.
  - Voids/reversals generate `REV-` entries checked against period locks (unreconciled first for bank items); state changes call `write_audit` into `audit_logs`.
  - Transactions use `migrations/runner.py` as Single Foundation Schema (`kwitansi` for contractor billing, `sales_invoices` for commercial sales), `current_branch_id == head_branch_id` for Pusat master data (`branch_id = 0` banned), and auto-drain fungibility for advances.

---

## 2. The 37 Sunken Flaws Checklist

1. **Negative Money Exploit:** Block negative amounts in frontend and Pydantic validators (`@field_validator(..., mode='after')`).
2. **100x Multiplier Bug:** Ensure consistent `to_sen` on write and `from_sen` on API response.
3. **Silent State Pruning:** Do not silently wipe user inputs unless accompanied by loud user feedback/validation.
4. **Audit Trail Ghosting:** Ensure state mutations call `write_audit` into `audit_logs`.
5. **Master Data vs Transaction branch_id (Node Identity):** Master data uses Pusat branch (`current_branch_id == head_branch_id`); transactions use current node session `branch_id`; `branch_id = 0` is strictly unactivated root.
6. **Silent Backend Mutation:** Backend must not silently clamp values (`val = limit`); return HTTP 400/422 instead.
7. **Zero-Trust UI Validation:** Double validation for KTP/NIK (16 chars), date bounds, and logic limits before API submit.
8. **AI Table Hallucination:** Anchor headers with active table declarations.
9. **Schema Evolution Data Loss:** Ensure newly added DDL columns are preserved during React edit fetch/save cycles.
10. **Domain Leakage:** Keep distinct business domains separated (e.g. material expenses vs labor wages).
11. **Premature Cash Deduction:** Posting invoices/payroll must post to Accrued Liability/AP/AR, not directly debit/credit bank accounts.
12. **TOCTOU Race Condition:** Atomic database updates for balance/stock deductions.
13. **Zombie Entity Transact:** Validate `is_active = 1` for all target foreign keys before transaction creation.
14. **Partial Commit Ledger:** All multi-table operations must use atomic `try...except` transactions with automatic rollback.
15. **Memory Bomb Data Fetch:** Enforce pagination (`LIMIT`/`OFFSET`) or date boundaries on transaction listing endpoints.
16. **Stale Seed Manifest:** Keep seed manifests synchronized when DBV bumps occur.
17. **Payload Mapping Asymmetry:** Ensure `POST` (create) and `PUT` (update) handle identical dictionary payloads.
18. **Strict Equality Type Bypass:** Avoid `"1" === 1` JS pitfalls; wrap comparisons in `Number()`.
19. **MTD Tax True-Up Leakage:** Compute MTD/YTD taxes comprehensively across all payroll slip types for the same NIK.
20. **Phantom Enum & Config-DDL Mismatch:** Validate all `SystemModule.*` enum usages and `numbering_defaults.json` columns against actual code and DDL.
21. **Hanging Settlement Liability:** Prevent voiding parent invoices that have active settlement payments.
22. **Double-Submit Concurrency:** Disable UI submit button immediately on click and enforce unique constraints on backend.
23. **Historical Reference Blindspot:** Ensure SearchableSelect retains inactive or paginated historical foreign keys on edit.
24. **Empty String Foreign Key Crash:** Convert empty strings (`""`) to `None`/SQL `NULL` to avoid foreign key violations.
25. **Cross-Module Zombie Sentinel Coverage:** Centrally enforce `is_active = 1` across all transaction entry points.
26. **Outer-Join Preservation on Hybrid Components:** Use `LEFT JOIN` on multi-component queries (e.g., RAB/AHS) to preserve JASA/labor lines.
27. **Split Timezone Anomaly:** Standardize timestamp creation via `core.time_helper` (UTC in DB, Local in UI).
28. **UI/API Void Trigger & Residual Blindspot:** Mandate audit whenever a "Void" button or action exists on UI/API to prevent incomplete voids, orphan downstream journals, residual subledger lines, or unreleased resource claims.
29. **Bank Statement Claim Asymmetry & Swallowed Balance:** Validate 1-cent exact nominal match, direction (DB/CR), and enforce strict unclaim before void_journal to prevent reconciliation deadlocks.
30. **Unique Index Re-Adjustment Collision:** Neutralize unique source keys (`source_kode = source_kode || ':VOID:' || kode`) when voiding journals so unmatch/re-adjustment cycles do not crash on unique index collisions (`idx_jh_source`).
31. **Period Lock Hostage on Unposted Drafts:** Wrap `check_period_lock` with `if doc['status'] != 'DRAFT':` so unposted drafts from past closed periods can be cleanly deleted or cancelled without opening back the whole closed month.
32. **Subledger Status Leakage:** Ensure all child relation subqueries (e.g. `inv['payments']`) explicitly include `AND status <> 'VOID'` so cancelled transactions do not leak into detail modals and panic users.
33. **Status Nomenclature Anarchy:** Enforce official Indonesian enums from `core/enums.py` (`TransactionStatus.LUNAS.value`, etc.); strictly ban English/ad-hoc strings (`'PAID'`, `'Draft'`, `'DONE'`).
34. **Fungible Floating Balance Deadlock:** Comply with PSAK fungibility; use multi-document auto-drain (spill-over) across outstanding advances instead of hard-locking to single-document remaining balances.
35. **Two-Way Bank Reconciliation Timing Inversion:** Verify bank DB/CR to book Debit/Credit directional mapping matrix and prove two-way adjusted balance formulas against Deposit in Transit and Outstanding Checks.
36. **Date-Bound Balance Distortion & Ambient Filter Bleed:** Prevent date-range table filters from bleeding into modal indicators of open floating balances or advances.
37. **Default Column State Trap on Immediate Posting:** Prevent default DDL `DEFAULT 'DRAFT'` from silently leaving immediate posting transactions with draft status.

---

## 3. Audit Execution Steps

When invoked for a full or modular audit:
1. **Declare Scope:** Specify modules (M-xxx), domain codes, and affected tables.
2. **Schema Extract:** Check exact `CREATE TABLE` definitions in `migrations/runner.py`.
3. **Backend Audit:** Audit endpoints, Pydantic models, SQL transactions, money conversions, and auth guards.
4. **Frontend Audit:** Check layout ergonomics, form bindings, empty string sanitization, and layman terminology.
5. **Cross-Check Sunken Flaws:** Evaluate against the 37 tests and report findings with exact file links and code snippets.
