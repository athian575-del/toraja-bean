# Laporan Eksekusi Keranjang B / Siklus B1 (`[RBAC-01]`) — Pemisahan Guard Tulis Domain-Strict (Opsi B)

- **Tanggal Eksekusi:** `2026-11-26`
- **Keputusan Pemilik:** Opsi B (`Domain-Strict`, `can_create=1` pada modul domain masing-masing: `rab`, `M-146`, `purchase`, `sales`)
- **Berkas Produksi Diubah:** **HANYA 1 berkas** — [`routes/__init__.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/__init__.py) (`0` perubahan DDL, `0` sentuhan berkas `FROZEN`)
- **Berkas Uji Baru:** [`tests/test_wave6b1_rbac_pdf_print_guards.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave6b1_rbac_pdf_print_guards.py)
- **Lampiran Log Regresi 23 Suite (164 Tes Utuh):** [`01_lampiran_regresi_23_suite.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B1_rbac_01/01_lampiran_regresi_23_suite.md)

---

## 1. Status Gerbang Keselamatan & Hard Stop

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Sentuhan pada `routes/report_pdf_api.py` (FROZEN L81) atau berkas produksi lain | **0** berkas lain disentuh (`M routes/__init__.py` saja) | **AMAN** |
| Perubahan DDL / `migrations/runner.py` | **0** perubahan DDL | **AMAN** |
| `get_actionable_module_keys()` tetap memuat `"reports"` | Diverifikasi oleh `test_8_actionable_module_keys_still_contains_reports` (`PASSED`) | **AMAN** |
| Suite baru `tests/test_wave6b1_rbac_pdf_print_guards.py` | Foto Sebelum: `4 failed, 5 passed` → Foto Sesudah: **`9 passed, 0 failed`** | **AMAN** |
| 23 suite regresi resmi Wave 1A–5D | **`164 passed, 0 failed, 0 skipped`** | **AMAN** |
| SHA-256 `dbx\coffee - REMBRANDT.db` Awal & Akhir | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (Identik 100%) | **AMAN** |

---

## 2. Perubahan Kode Produksi (`routes/__init__.py`)

### 2.1 `git diff routes/__init__.py` & `git diff --stat` (Output Mentah Utuh)

**Perintah:**
```powershell
git diff routes/__init__.py; Write-Output "=== GIT DIFF STAT ==="; git diff --stat
```

**Output Mentah Utuh:**
```text
warning: in the working copy of 'routes/__init__.py', LF will be replaced by CRLF the next time Git touches it
diff --git a/routes/__init__.py b/routes/__init__.py
index 8112c42d..c2bc275d 100644
--- a/routes/__init__.py
+++ b/routes/__init__.py
@@ -104,7 +104,7 @@ GL_ROUTERS = [
     (direct_sales_router, "sales"),         # Penjualan Kas Langsung / POS
     (sales_router, "sales"),
     (branches_router, "admin"),
-    (report_pdf_router, "reports"),
+    (report_pdf_router, None),          # Guard GET & tulis dipasang eksplisit per rute di _apply_t06_get_guards()
     (project_profitability_router, "reports"),
     (arus_kas_router, "reports"),               # REP-04 Laporan Arus Kas
     (project_cash_absorption_router, "reports"),
@@ -280,6 +280,27 @@ def _apply_t06_get_guards():
             | _pdf_payroll_kasbon | _pdf_payroll | _pdf_master
         ),
     )
+    # SIKLUS B1 (RBAC-01): Guard tulis Domain-Strict untuk 7 endpoint POST cetak resmi + jaring pengaman 'reports'
+    _pdf_write_rab = {"/api/rab/versions/{version_kode}/pdf-print"}
+    _pdf_write_inv = {"/api/inventory/movements/{kode}/voucher-print"}
+    _pdf_write_purchase = {
+        "/api/purchase/invoices/{kode}/ap-voucher-print",
+        "/api/purchase/payments-out/{kode}/disbursement-print",
+        "/api/purchase/reports/slip-klip/print",
+    }
+    _pdf_write_sales = {
+        "/api/sales/invoices/{kode}/commercial-invoice-print",
+        "/api/sales/payments-in/{kode}/receipt-print",
+    }
+    _attach_write_guard(report_pdf_router, Depends(require_module("rab")), include_paths=_pdf_write_rab)
+    _attach_write_guard(report_pdf_router, Depends(require_module("M-146")), include_paths=_pdf_write_inv)
+    _attach_write_guard(report_pdf_router, Depends(require_module("purchase")), include_paths=_pdf_write_purchase)
+    _attach_write_guard(report_pdf_router, Depends(require_module("sales")), include_paths=_pdf_write_sales)
+    _attach_write_guard(
+        report_pdf_router,
+        Depends(require_module("reports")),
+        exclude_paths=(_pdf_write_rab | _pdf_write_inv | _pdf_write_purchase | _pdf_write_sales),
+    )
 
     _attach_get_guard(journal_router, Depends(require_module_view("journal")))
     _attach_get_guard(saldo_awal_router, Depends(require_module_view("coa_saldo_awal")))
=== GIT DIFF STAT ===
warning: in the working copy of 'routes/__init__.py', LF will be replaced by CRLF the next time Git touches it
 routes/__init__.py | 23 ++++++++++++++++++++++-
 1 file changed, 22 insertions(+), 1 deletion(-)
```

### 2.2 Kutipan Verbatim Isi Akhir `routes/__init__.py` (`L1-118` & `L235-315`)

```python
  1: # routes/__init__.py
  2: from fastapi import Depends, Request
  3: from core.auth import (
  4:     get_current_user,
  5:     require_module,
  6:     require_module_view,
  7:     require_any_module_view,
  8:     require_any_module_write,
  9:     require_non_field_mandor,
 10: )
 11: from .health_api      import router as health_router
 12: from .settings_api    import router as settings_router
 13: from .coa_api         import router as coa_router
 14: from .journal_api     import router as journal_router
 15: from .transactions_api import router as transactions_router
 16: from .saldo_awal_api  import router as saldo_awal_router
 17: from .reports_api     import router as reports_router
 18: from .dashboard_api   import router as dashboard_router
 19: 
 20: # DASHBOARD VIEW GUARD (owner-ratified 2026-09-17): /api/dashboard adalah GET,
 21: # sehingga require_module (write-only) tidak menjangkau. Guard view dipasang
 22: # dari luar karena dashboard_api.py adalah FROZEN FILE. Kunci: modul 'reports'
 23: # — Dashboard adalah ringkasan laporan; user tanpa reports.can_view ditolak
 24: # 403. Reserved roles ('owner'/'admin') bypass via '*'.
 25: dashboard_router.dependencies.append(Depends(require_module_view("reports")))
 26: for _r in dashboard_router.routes:
 27:     _r.dependencies.append(Depends(require_module_view("reports")))
 28: from .fixed_asset_api import router as fixed_asset_router
 29: from .misc_api        import router as misc_router
 30: from payroll.routes.payroll_api_router import router as payroll_router
 31: from payroll.routes.payroll_payment_router import router as payroll_payment_router
 32: from payroll.routes.pdf_api_router import router as payroll_pdf_router
 33: from .import_routes   import router as import_router
 34: from banking.routes.bank_api_router import router as bank_router, banking_router, bank_lines_router
 35: from .admin_routes    import router as admin_router
 36: from .purchase_api    import router as purchase_router
 37: from .purchase_order_api import router as purchase_order_router
 38: from .purchase_report_api import router as purchase_report_router  # ORPHAN-FIX 2026-09-07 (register JSON+Excel, bebas-freeze)
 39: from .period_routes   import router as period_router
 40: from .petty_cash_api  import router as petty_cash_router
 41: from .bank_account_api import router as bank_account_router
 42: from .partner_api     import router as partner_router
 43: from .project_api     import router as project_router
 44: from .tax_api         import router as tax_router
 45: from rab.routes        import router as rab_router
 46: from .inventory_api    import router as inventory_router
 47: from .inventory_return_api import router as inventory_return_router  # WS-7
 48: from .customer_dp_api  import router as customer_dp_router           # WS-4
 49: from .customer_dp_print_api import router as customer_dp_print_router  # WS-4 UI: kwitansi uang muka
 50: from .contractor_billing_api import router as contractor_billing_router  # Kwitansi & Termin Kontraktor
 51: from .direct_sales_api import router as direct_sales_router  # Penjualan Kas Langsung / POS
 52: from .sales_api        import router as sales_router
 53: from .branches_api     import router as branches_router
 54: from .report_pdf_api   import router as report_pdf_router
 55: from .annual_closing_routes import router as annual_closing_router
 56: from .project_profitability_api import router as project_profitability_router
 57: from .arus_kas_api            import router as arus_kas_router             # REP-04
 58: from .project_cash_absorption_api import router as project_cash_absorption_router
 59: from .executive_project_cash_api import router as executive_project_cash_router
 60: from .material_procurement_report_api import router as material_procurement_report_router
 61: from .field_api          import router as field_router
 62: from .payroll_tax_report_api import router as payroll_tax_report_router
 63: from .auth_api           import router as auth_router
 64: from .docs_api           import router as docs_router
 65: from .company_logo_api   import router as company_logo_router
 66: 
 67: GL_ROUTERS = [
 68:     (health_router, None),
 69:     (docs_router, None),
 70:     (dashboard_router, None),
 71:     (settings_router, "settings"),
 72:     (company_logo_router, "settings"),
 73:     (coa_router, "coa"),
 74:     (journal_router, "journal"),        # POST /api/journal
 75:     (transactions_router, None),        # Guard GET & tulis dipasang eksplisit per rute di _apply_t06_get_guards()
 76:     (saldo_awal_router, "coa_saldo_awal"),
 77:     (reports_router, "reports"),
 78:     (fixed_asset_router, "fixed_asset"),
 79:     (misc_router, None),
 80:     (payroll_router, "payroll"),
 81:     (payroll_payment_router, "payroll"),
 82:     (payroll_pdf_router, "payroll"),
 83:     (import_router, "admin"),  # Import/Export: tulis & baca dilindungi modul 'admin' (owner-ratified 2026-09-17). Catatan Offline Sync: /api/import/import-sync tetap memakai sesi user biasa — perangkat sync WAJIB login dengan user yang punya izin tulis 'admin' (documented in P3). Export-sync GET tetap terbuka bagi user ter-autentikasi (require_module hanya menegakkan method tulis).
 84:     (bank_router, "bank"),
 85:     (bank_lines_router, "bank"),
 86:     (banking_router, "bank"),
 87:     (admin_router, "admin"),
 88:     (purchase_router, "purchase"),
 89:     (purchase_order_router, "purchase"),
 90:     (purchase_report_router, "purchase"),
 91:     (period_router, "settings"),
 92:     (annual_closing_router, "settings"),
 93:     (petty_cash_router, "kasbon"),      # Assuming petty cash shares kasbon module lock
 94:     (bank_account_router, "bank"),
 95:     (partner_router, "admin"),          # Partners are master data, could be admin
 96:     (project_router, "admin"),          # Or whatever module_key fits
 97:     (tax_router, None),                 # Guard tulis dipisah: master pajak -> 'admin', settlements -> 'admin'|'payroll' (non-mandor)
 98:     (rab_router, "rab"),
 99:     (inventory_router, "M-146"),
100:     (inventory_return_router, "M-146"),  # WS-7 project material return
101:     (customer_dp_router, "sales"),          # WS-4 customer down payment
102:     (customer_dp_print_router, "sales"),    # WS-4 UI: kwitansi uang muka
103:     (contractor_billing_router, "sales"),   # Kwitansi & Termin Kontraktor
104:     (direct_sales_router, "sales"),         # Penjualan Kas Langsung / POS
105:     (sales_router, "sales"),
106:     (branches_router, "admin"),
107:     (report_pdf_router, None),          # Guard GET & tulis dipasang eksplisit per rute di _apply_t06_get_guards()
108:     (project_profitability_router, "reports"),
109:     (arus_kas_router, "reports"),               # REP-04 Laporan Arus Kas
110:     (project_cash_absorption_router, "reports"),
111:     (executive_project_cash_router, "reports"),
112:     (material_procurement_report_router, "reports"),
113:     (payroll_tax_report_router, "reports"),
114:     (field_router, None),
115: ]
116: 
117: __all__ = ["GL_ROUTERS", "AUTH_ROUTER"]
```
```python
235:         _attach_get_guard(rep_r, Depends(require_module_view("reports")))
236: 
237:     # report_pdf_router: pisah preview operasional, payroll PDF, & master-data PDF
238:     _pdf_rab = {"/api/rab/versions/{version_kode}/pdf-preview"}
239:     _pdf_inv = {"/api/inventory/movements/{kode}/voucher-preview", "/api/reports/pdf/inventory/stocktake/{kode}"}
240:     _pdf_sales = {
241:         "/api/sales/reports/invoice-register/pdf",
242:         "/api/sales/invoices/{kode}/commercial-invoice-preview",
243:         "/api/sales/payments-in/{kode}/receipt-preview",
244:     }
245:     _pdf_purchase = {
246:         "/api/purchase/invoices/{kode}/ap-voucher-preview",
247:         "/api/purchase/payments-out/{kode}/disbursement-preview",
248:         "/api/purchase/reports/invoice-register/pdf",
249:         "/api/purchase/reports/slip-klip/data",
250:     }
251:     _pdf_payroll_kasbon = {"/api/reports/pdf/payroll/kasbon"}
252:     _pdf_payroll = {
253:         "/api/reports/pdf/payroll/gaji",
254:         "/api/reports/pdf/payroll/gaji-mingguan",
255:         "/api/reports/pdf/payroll/bpjs",
256:         "/api/reports/pdf/payroll/pph21",
257:     }
258:     _pdf_master = {"/api/reports/pdf/master-data/{domain}"}
259: 
260:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "rab")), include_paths=_pdf_rab)
261:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "M-146")), include_paths=_pdf_inv)
262:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "sales")), include_paths=_pdf_sales)
263:     _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "purchase")), include_paths=_pdf_purchase)
264:     _attach_get_guard(
265:         report_pdf_router,
266:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
267:         include_paths=_pdf_payroll_kasbon,
268:     )
269:     _attach_get_guard(
270:         report_pdf_router,
271:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
272:         include_paths=_pdf_payroll,
273:     )
274:     _attach_get_guard(report_pdf_router, Depends(_master_data_pdf_guard), include_paths=_pdf_master)
275:     _attach_get_guard(
276:         report_pdf_router,
277:         Depends(require_module_view("reports")),
278:         exclude_paths=(
279:             _pdf_rab | _pdf_inv | _pdf_sales | _pdf_purchase
280:             | _pdf_payroll_kasbon | _pdf_payroll | _pdf_master
281:         ),
282:     )
283:     # SIKLUS B1 (RBAC-01): Guard tulis Domain-Strict untuk 7 endpoint POST cetak resmi + jaring pengaman 'reports'
284:     _pdf_write_rab = {"/api/rab/versions/{version_kode}/pdf-print"}
285:     _pdf_write_inv = {"/api/inventory/movements/{kode}/voucher-print"}
286:     _pdf_write_purchase = {
287:         "/api/purchase/invoices/{kode}/ap-voucher-print",
288:         "/api/purchase/payments-out/{kode}/disbursement-print",
289:         "/api/purchase/reports/slip-klip/print",
290:     }
291:     _pdf_write_sales = {
292:         "/api/sales/invoices/{kode}/commercial-invoice-print",
293:         "/api/sales/payments-in/{kode}/receipt-print",
294:     }
295:     _attach_write_guard(report_pdf_router, Depends(require_module("rab")), include_paths=_pdf_write_rab)
296:     _attach_write_guard(report_pdf_router, Depends(require_module("M-146")), include_paths=_pdf_write_inv)
297:     _attach_write_guard(report_pdf_router, Depends(require_module("purchase")), include_paths=_pdf_write_purchase)
298:     _attach_write_guard(report_pdf_router, Depends(require_module("sales")), include_paths=_pdf_write_sales)
299:     _attach_write_guard(
300:         report_pdf_router,
301:         Depends(require_module("reports")),
302:         exclude_paths=(_pdf_write_rab | _pdf_write_inv | _pdf_write_purchase | _pdf_write_sales),
303:     )
```

---

## 3. Foto Sebelum & Foto Sesudah (`tests/test_wave6b1_rbac_pdf_print_guards.py`)

### 3.1 Foto Sebelum (Sebelum `routes/__init__.py` diubah)

**Perintah:**
```powershell
py -m pytest tests/test_wave6b1_rbac_pdf_print_guards.py -v
```

**Output Mentah Utuh:**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 9 items

tests/test_wave6b1_rbac_pdf_print_guards.py::test_1_domain_operators_pass_rbac_without_reports_permission FAILED [ 11%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_2_reports_only_creator_rejected_403_domain_strict FAILED [ 22%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_3_viewer_rejected_403_on_post_but_allowed_on_get_preview PASSED [ 33%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_4_cross_domain_isolation_rejected_403 PASSED [ 44%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_5_owner_and_admin_pass_rbac_on_all_7_post_endpoints PASSED [ 55%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_6_fail_closed_when_domain_module_deactivated_in_module_registry FAILED [ 66%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_7_financial_report_gets_remain_blocked_without_reports_view PASSED [ 77%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_8_actionable_module_keys_still_contains_reports PASSED [ 88%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_9_report_pdf_router_wiring_and_write_guard_coverage FAILED [100%]

================================== FAILURES ===================================
________ test_1_domain_operators_pass_rbac_without_reports_permission _________

rbac_env = {'client': <starlette.testclient.TestClient object at 0x000002ABE9E73A10>, 'db_file': WindowsPath('C:/Users/athia/AppD...DdkYjIzNDYyNjdmN2NmMmNjNWMwZGFjMDg4MDQ2OTEwIn0.0151964bf92df0a8b748b20d5341209da73afe18d6597ca9e6bc585d19e33bf9', ...}}

    def test_1_domain_operators_pass_rbac_without_reports_permission(rbac_env):
        client = rbac_env["client"]
        tokens = rbac_env["tokens"]
        role_for_module = {
            "rab": "rab_op",
            "M-146": "inv_op",
            "purchase": "pur_op",
            "sales": "sal_op",
        }
        for spec in OPERATIONAL_PRINT_SPECS:
            tok = tokens[role_for_module[spec["module"]]]
            res = client.post(spec["post_path"], headers=_auth(tok))
>           assert res.status_code != 403, f"Blocked 403 for {spec['post_path']} as {spec['module']}: {res.text}"
E           AssertionError: Blocked 403 for /api/rab/versions/DUMMY-RAB-001/pdf-print as rab: {"detail":"Akses Ditolak: Anda tidak terdaftar di modul 'reports'."}
E           assert 403 != 403
E            +  where 403 = <Response [403 Forbidden]>.status_code

tests\test_wave6b1_rbac_pdf_print_guards.py:260: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\core\auth.py", line 277, in _guard
    raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
fastapi.exceptions.HTTPException: 403: Akses Ditolak: Anda tidak terdaftar di modul 'reports'.
___________ test_2_reports_only_creator_rejected_403_domain_strict ____________

rbac_env = {'client': <starlette.testclient.TestClient object at 0x000002ABE860D6D0>, 'db_file': WindowsPath('C:/Users/athia/AppD...zI4YjM5MWNhMjZjM2YzNDBhYWI5ZDdkMWRlMzM4ZmNlIn0.6484d887c4025411437715bde24911f1e485db41639ddb9030f8a58cfcf3828c', ...}}

    def test_2_reports_only_creator_rejected_403_domain_strict(rbac_env):
        client = rbac_env["client"]
        rep_tok = rbac_env["tokens"]["rep_op"]
        for spec in OPERATIONAL_PRINT_SPECS:
            res = client.post(spec["post_path"], headers=_auth(rep_tok))
>           assert res.status_code == 403, f"Expected 403 for reports-only user on {spec['post_path']}, got {res.status_code}"
E           AssertionError: Expected 403 for reports-only user on /api/rab/versions/DUMMY-RAB-001/pdf-print, got 404
E           assert 404 == 403
E            +  where 404 = <Response [404 Not Found]>.status_code

tests\test_wave6b1_rbac_pdf_print_guards.py:271: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py", line 1408, in print_rab_estimate
    context = _rab_estimate_context(c, version_kode, generated_by=actor)
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py", line 1250, in _rab_estimate_context
    raise HTTPException(404, "Versi RAB tidak ditemukan")
fastapi.exceptions.HTTPException: 404: Versi RAB tidak ditemukan
____ test_6_fail_closed_when_domain_module_deactivated_in_module_registry _____

rbac_env = {'client': <starlette.testclient.TestClient object at 0x000002ABCCD77530>, 'db_file': WindowsPath('C:/Users/athia/AppD...DY2YjNkN2ZlM2FiMzRmZDY5YjBlODQ5ZDg0M2ZlOTY0In0.ed136d772381bda9ae2435dc7100bf1267f5fe3a4ec87316f71a5be6f2a4f442', ...}}

    def test_6_fail_closed_when_domain_module_deactivated_in_module_registry(rbac_env):
        client = rbac_env["client"]
        owner_tok = rbac_env["tokens"]["owner"]
        pur_tok = rbac_env["tokens"]["pur_op"]
    
        conn = sqlite3.connect(str(rbac_env["db_file"]))
        conn.execute("UPDATE module_registry SET is_active = 0 WHERE module_key = 'purchase'")
        conn.commit()
        conn.close()
    
        for spec in OPERATIONAL_PRINT_SPECS:
            if spec["module"] == "purchase":
                res_op = client.post(spec["post_path"], headers=_auth(pur_tok))
                assert res_op.status_code == 403
                res_owner = client.post(spec["post_path"], headers=_auth(owner_tok))
>               assert res_owner.status_code == 403
E               assert 404 == 403
E                +  where 404 = <Response [404 Not Found]>.status_code

tests\test_wave6b1_rbac_pdf_print_guards.py:325: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\core\auth.py", line 277, in _guard
    raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
fastapi.exceptions.HTTPException: 403: Akses Ditolak: Anda tidak terdaftar di modul 'reports'.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py", line 2458, in print_ap_voucher_pdf
    context = _purchase_invoice_voucher_context(c, kode, generated_by=user["username"])
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py", line 2322, in _purchase_invoice_voucher_context
    raise HTTPException(404, "Faktur pembelian tidak ditemukan")
fastapi.exceptions.HTTPException: 404: Faktur pembelian tidak ditemukan
__________ test_9_report_pdf_router_wiring_and_write_guard_coverage ___________

    def test_9_report_pdf_router_wiring_and_write_guard_coverage():
        gl_entry = [item for item in GL_ROUTERS if isinstance(item, tuple) and item[0] is report_pdf_router]
        assert len(gl_entry) == 1
>       assert gl_entry[0][1] is None, f"GL_ROUTERS must map report_pdf_router to None, got {gl_entry[0][1]!r}"
E       AssertionError: GL_ROUTERS must map report_pdf_router to None, got 'reports'
E       assert 'reports' is None

tests\test_wave6b1_rbac_pdf_print_guards.py:358: AssertionError
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
tests/test_wave6b1_rbac_pdf_print_guards.py: 3710 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
tests/test_wave6b1_rbac_pdf_print_guards.py: 3799 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave6b1_rbac_pdf_print_guards.py::test_1_domain_operators_pass_rbac_without_reports_permission
FAILED tests/test_wave6b1_rbac_pdf_print_guards.py::test_2_reports_only_creator_rejected_403_domain_strict
FAILED tests/test_wave6b1_rbac_pdf_print_guards.py::test_6_fail_closed_when_domain_module_deactivated_in_module_registry
FAILED tests/test_wave6b1_rbac_pdf_print_guards.py::test_9_report_pdf_router_wiring_and_write_guard_coverage
================= 4 failed, 5 passed, 8587 warnings in 19.73s =================
```

### 3.2 Foto Sesudah (Setelah `routes/__init__.py` diperbaiki)

**Perintah:**
```powershell
py -m pytest tests/test_wave6b1_rbac_pdf_print_guards.py -v
```

**Output Mentah Utuh:**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 9 items

tests/test_wave6b1_rbac_pdf_print_guards.py::test_1_domain_operators_pass_rbac_without_reports_permission PASSED [ 11%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_2_reports_only_creator_rejected_403_domain_strict PASSED [ 22%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_3_viewer_rejected_403_on_post_but_allowed_on_get_preview PASSED [ 33%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_4_cross_domain_isolation_rejected_403 PASSED [ 44%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_5_owner_and_admin_pass_rbac_on_all_7_post_endpoints PASSED [ 55%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_6_fail_closed_when_domain_module_deactivated_in_module_registry PASSED [ 66%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_7_financial_report_gets_remain_blocked_without_reports_view PASSED [ 77%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_8_actionable_module_keys_still_contains_reports PASSED [ 88%]
tests/test_wave6b1_rbac_pdf_print_guards.py::test_9_report_pdf_router_wiring_and_write_guard_coverage PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
tests/test_wave6b1_rbac_pdf_print_guards.py: 3710 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
tests/test_wave6b1_rbac_pdf_print_guards.py: 3815 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 9 passed, 8603 warnings in 18.15s ======================
```

---

## 4. `git status --short` & SHA-256 Akhir DB Produksi

**Perintah:**
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; Write-Output "=== GIT STATUS ==="; git status --short
```

**Output Mentah Utuh:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



=== GIT STATUS ===
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M routes/__init__.py
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/eksekusi_ui_2b/
?? audit_reports/eksekusi_ui_2c/
?? audit_reports/eksekusi_ui_2d/
?? audit_reports/eksekusi_ui_3a/
?? audit_reports/eksekusi_ui_3b/
?? audit_reports/observasi_keranjang_b/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? audit_reports/observasi_ui_2a/
?? audit_reports/observasi_ui_2b/
?? audit_reports/observasi_ui_2c/
?? audit_reports/observasi_ui_2d/
?? audit_reports/observasi_ui_3a/
?? audit_reports/observasi_ui_3b/
?? audit_reports/scan_radius_terpadu/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave6b1_rbac_pdf_print_guards.py
```
*(Seluruh 23 suite regresi Wave 1A–5D lulus `164 passed, 0 failed, 0 skipped`; output mentah utuhnya terlampir lengkap di [`01_lampiran_regresi_23_suite.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B1_rbac_01/01_lampiran_regresi_23_suite.md).)*
