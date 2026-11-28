# OUTLINE — MANUAL BOOK TEKNIS
### coffee.co GL (Lima Telor Ceplok — Comfort Lunch) | RC29-v7 | DBV-84
*Disusun: 2026-09-18 | Sumber kebenaran: kode + migrations/runner.py + config/sidebar.json*

> **Status dokumen**: OUTLINE (Fase 0). Setiap bab akan ditulis per sesi dengan
> verifikasi silang ke kode sebelum dianggap final. Klaim yang tidak dapat
> diverifikasi akan ditandai `⚠️ UNVERIFIED`.

---

## BAGIAN A — ARSITEKTUR SISTEM
1. **Gambaran Umum Aplikasi** — aplikasi desktop ERP offline-first (Python/FastAPI backend + React/Vite frontend, di-bundle via Nuitka `--standalone`)
2. **Arsitektur Teknis**
   - 2.1 Pola arsitektur: FastAPI embedded + browser/webview frontend (core/database/browser.py)
   - 2.2 Struktur direktori proyek (routes/, core/, payroll/, banking/, gl_engine/, rab/, validation_engine/, frontend-v2/)
   - 2.3 Adapter database (core/db_adapter.py) & SQLite
   - 2.4 Alur request: Frontend → API Router → Service → DB Adapter
3. **Registry Modul (M-xxx)** — reproduksi penuh blok SYS/FIN/PAY/BNK/OPS/PUR/SAL/INV/RAB/REP/MIG/TOL dari MASTER_INDEX, diverifikasi ke file fisik
4. **Konvensi Kode & Protokol**
   - 4.1 Pipa uang (money-as-integer sen) — core/money.py
   - 4.2 Timezone & waktu (core/time_helper.py) — rujuk docs/2026-09-16_AUDIT_..._TIMEZONE.md
   - 4.3 Idempotensi (core/idempotency.py)
   - 4.4 Penomoran dokumen (core/numbering.py) + identitas cabang (branch_id)
5. **Mesin Validasi** — validation_engine (V-01 s.d. V-05), di-copy dari rules.py header
6. **Keamanan & Otorisasi** — core/auth.py, core/permissions.py, roles, superadmin recovery (tools/superadmin.py)
7. **Jejak Audit** — core/auditor.py, audit_service, audit_links

## BAGIAN B — DATABASE
8. **Kamus Database (Data Dictionary)** — semua tabel + kolom + tipe, diekstrak dari migrations/runner.py (sumber kebenaran, prinsip Single Foundation: CREATE only, tanpa ALTER)
9. **Matriks Tabel ↔ Modul** — sinkron dengan docs/DATABASE_TABLE_MATRIX.md & TABLE_TO_MODULE_TRACEABILITY.md
10. **Versi & Migrasi Skema** — DBV-84, jalur upgrade, verifikasi (core/database/verifier.py)

## BAGIAN C — PETA API (PER MODUL)
11. **FIN** — journal_api (POST /api/journal; GET /api/journal/{kode}/print-preview; POST /api/journal/{kode}/print), coa_api, saldo_awal_api, period_routes, transactions_api, settings/period lock
12. **BNK** — bank_account_api, bank_api_router (import mutasi, staging, posting, rekonsiliasi), petty_cash_api
13. **PUR** — purchase_api, tax_api
14. **OPS/SAL/INV** — partner_api, project_api, sales_api, inventory_api, fixed_asset_api, import_routes
15. **PAY** — payroll_api_router + services (gaji, gaji mingguan, upah, kasbon FIFO, pajak)
16. **RAB** — rab/routes (estimasi RAB, AHS)
17. **REP** — reports_api, dashboard_api, gl_engine/reports
18. **Sistem** — admin_routes, branches_api, misc_api, settings_api

> Untuk tiap modul: endpoint, method, payload schema, response, validasi,
> dan jurnal otomatis yang ditulisnya.

## BAGIAN D — ALUR BISNIS UANG (MONEY FLOW)
19. Siklus penjualan (invoice → piutang → penerimaan)
20. Siklus pembelian (PO → invoice match → hutang → pembayaran) — termasuk fitur `feature/po-invoice-match` yang sedang dikembangkan
21. Kas & bank (mutasi, staging BNK-02, rekonsiliasi, kas kecil dual-control)
22. Payroll (gaji kantor, upah lapangan, gaji mingguan, kasbon FIFO)
23. Perpajakan (PPN, PPh 21/23, tax engine)
24. Persediaan (FIFO, mutasi, stock opname, anti-negative inventory)
25. Tutup buku & periode (period lock, tutup buku tahunan)

## BAGIAN E — BUILD, DEPLOY & OPERASIONAL
26. Build distribusi (Build-Server.bat / .ps1, Nuitka standalone, tk-inter, data dirs)
27. Struktur output distribusi (Build_Output/main.dist) & version.json
28. Backup, restore & enkripsi database (tools/encrypt_database.py)
29. Mode offline & multi-cabang (rujuk docs/SOP_MULTI_BRANCH_OFFLINE.md, ADR_OFFLINE_BRANCH)
30. Troubleshooting & diagnostik (tools/inspect_db.py, db_audit.py, server_err.log)

## LAMPIRAN
- L1. Glosarium istilah (sinkron docs/AWAMPEDIA.md)
- L2. Registri test (folder tests/, 90+ file) sebagai bukti perilaku
- L3. Index dokumen sumber (docs/*.md yang dirujuk tiap bab)

---

### KEBIJAKAN AKURASI (DOCTRINE SUMBER KEBENARAN)
**ATURAN 1 — DOKUMEN LAMA BOLEH DIBACA, DILARANG DIPERCAYA UTUH.**
Semua file di `docs/` dan `PANDUAN/` adalah DOKUMEN LAMA yang belum tentu
ter-update (bukti nyata: klaim modul salah di BUKU_PANDUAN_UTAMA.md).
Peran dokumen lama HANYA sebagai: petunjuk arah (lead), daftar istilah, dan
draft mentah. Setiap fakta WAJIB diverifikasi ulang ke kode sebelum masuk buku.

Hierarki sumber kebenaran (urut dari terkuat):
1. **Kode aktual** (`routes/`, `core/`, `payroll/`, `banking/`, `frontend-v2/src/`) — sumber kebenaran utama
2. **`migrations/runner.py`** — sumber kebenaran skema DB (Single Foundation)
3. **`config/sidebar.json`** — sumber kebenaran menu & kode modul (dijaga test `test_menu_module_map.py`)
4. **`tests/`** — bukti perilaku yang diuji
5. **Dokumen lama** (`docs/`, `PANDUAN/`) — lead/inspirasi SAJA, tidak bukti

Konsekuensi penulisan:
- Setiap bab wajib mencantumkan sumber verifikasi (file kode yang dibaca + tanggal).
- Fakta yang berasal dari dokumen lama tanpa verifikasi kode ditandai `⚠️ UNVERIFIED`.
- Dokumen lama yang bertentangan dengan kode dicatat di tabel "Drift Documentation"
  (contoh kasus nyata: BUKU_PANDUAN_UTAMA.md menyebut Saldo Awal = FIN-02; kode
  sidebar.json resmi: Jurnal Umum = FIN-02, Saldo Awal = FIN-04).

