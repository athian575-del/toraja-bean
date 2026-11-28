# Laporan Eksekusi Keranjang B — Siklus B3 (`[P2P-03]` & Whitespace `pm_coa`)

- **Tanggal:** 2026-11-26
- **Target:**
  1. `[P2P-03]` Cascade void mutasi stok pada `void_purchase_invoice` mencatat `actor` aktual (`void_by=actor`), serta `_void_movement_core` ikut mengisi `updated_at` dan `updated_by` (Opsi B terotorisasi pemilik).
  2. Perbaikan whitespace `pm_coa` pada `_assert_instant_cash_bank_payment_method`.
- **Berkas Produksi yang Diubah:**
  1. [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py) (`_assert_instant_cash_bank_payment_method` L492–503 dan `void_purchase_invoice` L1432)
  2. [routes/inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py) (`_void_movement_core` L1590–1593 — Opsi B terotorisasi pemilik saat klarifikasi 2026-11-26)
- **Berkas Tes Baru:**
  - [tests/test_wave6b3_p2p_void_actor_and_pm_coa.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave6b3_p2p_void_actor_and_pm_coa.py)
- **Lampiran Regresi 25 Suite:**
  - [01_lampiran_regresi_25_suite.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B3_p2p_03/01_lampiran_regresi_25_suite.md) (`178 passed, 0 failed, 0 skipped`)

---

## 1. Integritas Database Produksi (`SHA-256`)

**Perintah:**
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```

**Hash Awal (Sebelum Eksekusi):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Hash Akhir (Sesudah Perbaikan & Regresi 25 Suite):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## 2. `git diff` Utuh

**Perintah:**
```powershell
git diff routes/purchase_api.py routes/inventory_api.py
```

**Output Mentah Utuh:**
```diff
diff --git a/routes/inventory_api.py b/routes/inventory_api.py
index 0c5f876a..2d58e198 100644
--- a/routes/inventory_api.py
+++ b/routes/inventory_api.py
@@ -1588,8 +1588,8 @@ def _void_movement_core(
             )
 
     c.execute(
-        "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=? WHERE kode=? AND branch_id=? AND status='POSTED'",
-        (TransactionStatus.VOID.value, void_reason, now, void_by, movement_kode, branch_id),
+        "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=? WHERE kode=? AND branch_id=? AND status='POSTED'",
+        (TransactionStatus.VOID.value, void_reason, now, void_by, now, void_by, movement_kode, branch_id),
     )
     if c.rowcount != 1:
         raise HTTPException(status_code=409, detail="Movement sudah di-void atau berubah status secara konkuren.")
diff --git a/routes/purchase_api.py b/routes/purchase_api.py
index 3b440326..937bf4e6 100644
--- a/routes/purchase_api.py
+++ b/routes/purchase_api.py
@@ -489,12 +489,18 @@ def _assert_instant_cash_bank_payment_method(
             400,
             f"Metode pembayaran '{payment_method_kode}' berstatus non-tunai (is_non_cash=1) dan tidak dapat digunakan pada pembelian instant cash berbasis mutasi bank. Gunakan alur Faktur + Pelunasan.",
         )
-    pm_coa = (
-        pm.get('akun_kredit_default')
-        or pm.get('default_coa_kode')
-        or pm.get('akun_debet_default')
-        or ''
-    ).strip()
+    pm_coa = next(
+        (
+            str(val).strip()
+            for val in (
+                pm.get('akun_kredit_default'),
+                pm.get('default_coa_kode'),
+                pm.get('akun_debet_default'),
+            )
+            if val is not None and str(val).strip()
+        ),
+        '',
+    )
     if pm_coa:
         coa_row = row(c.execute(
             "SELECT kode, is_active, anchor_1 FROM coa WHERE kode = ?",
@@ -1423,7 +1429,7 @@ def void_purchase_invoice(inv_kode: str, user: dict = Depends(get_current_user))
                 movement_kode=mv["kode"],
                 void_reason=f"Cascade void dari invoice {inv['kode']}", allow_source_cascade=True,
                 branch_id=inv.get('branch_id', current_branch),
-                void_by='system'
+                void_by=actor
             )
 
         # Void journal
```

---

## 3. Isi Akhir Utuh Bagian yang Diubah

### A. `_assert_instant_cash_bank_payment_method` — [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L473-L521) (`L473–521`)
```python
def _assert_instant_cash_bank_payment_method(
    c, payment_method_kode: str, current_branch: int, head_branch: int
) -> None:
    """Guard data-blind: create_instant_cash hanya menerima metode pembayaran tunai/bank yang kompatibel dengan mutasi bank."""
    pm = row(c.execute(
        "SELECT kode, label, is_non_cash, akun_debet_default, akun_kredit_default, default_coa_kode "
        "FROM payment_methods WHERE kode = ? AND is_active = 1",
        (payment_method_kode,),
    ).fetchone())
    if not pm:
        raise HTTPException(
            400,
            f"Metode pembayaran '{payment_method_kode}' tidak ditemukan atau tidak aktif.",
        )
    if int(pm.get('is_non_cash') or 0) == 1:
        raise HTTPException(
            400,
            f"Metode pembayaran '{payment_method_kode}' berstatus non-tunai (is_non_cash=1) dan tidak dapat digunakan pada pembelian instant cash berbasis mutasi bank. Gunakan alur Faktur + Pelunasan.",
        )
    pm_coa = next(
        (
            str(val).strip()
            for val in (
                pm.get('akun_kredit_default'),
                pm.get('default_coa_kode'),
                pm.get('akun_debet_default'),
            )
            if val is not None and str(val).strip()
        ),
        '',
    )
    if pm_coa:
        coa_row = row(c.execute(
            "SELECT kode, is_active, anchor_1 FROM coa WHERE kode = ?",
            (pm_coa,),
        ).fetchone())
        is_active_coa = bool(coa_row and int(coa_row.get('is_active') or 0) == 1)
        is_role_bank = bool(
            coa_row and str(coa_row.get('anchor_1') or '').strip().upper() == 'ROLE_BANK_ACCOUNT'
        )
        is_registered_bank = bool(c.execute(
            "SELECT 1 FROM bank_accounts WHERE coa_kode = ? AND is_active = 1 AND branch_id IN (?, ?) LIMIT 1",
            (pm_coa, current_branch, head_branch),
        ).fetchone())
        if not is_active_coa or not (is_role_bank or is_registered_bank):
            raise HTTPException(
                400,
                f"Metode pembayaran '{payment_method_kode}' terikat pada akun non-bank ('{pm_coa}') dan tidak dapat dipasangkan dengan mutasi bank. Gunakan alur Faktur + Pelunasan untuk pembayaran non-bank.",
            )
```

### B. Blok Cascade Void pada `void_purchase_invoice` — [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1410-L1434) (`L1410–1434`)
```python
        # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
        # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
        # otorisasi pemilik 2026-09-02] FIX pre-existing: urutan unwind HARUS
        # LIFO (ghost OUT dibatalkan sebelum IN). Urutan lama (IN dulu) selalu
        # gagal "stok tidak cukup untuk reversal" pada invoice ghost-movement
        # proyek karena stok neto memang nol.
        movements_to_void = rows(
            c.execute(
                "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED' ORDER BY kode DESC",
                (f"INV-{inv_kode}",)
            ).fetchall()
        )
        for mv in movements_to_void:
            # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
            # otorisasi pemilik 2026-09-02] FIX pre-existing crash: signature
            # _void_movement_core kini mewajibkan branch_id (drift antar file
            # frozen) — tanpa itu SEMUA void invoice ber-movement gagal TypeError.
            _void_movement_core(
                c,
                movement_kode=mv["kode"],
                void_reason=f"Cascade void dari invoice {inv['kode']}", allow_source_cascade=True,
                branch_id=inv.get('branch_id', current_branch),
                void_by=actor
            )
```

### C. Blok Update & Audit pada `_void_movement_core` — [routes/inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1590-L1610) (`L1590–1610`)
```python
    c.execute(
        "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=? WHERE kode=? AND branch_id=? AND status='POSTED'",
        (TransactionStatus.VOID.value, void_reason, now, void_by, now, void_by, movement_kode, branch_id),
    )
    if c.rowcount != 1:
        raise HTTPException(status_code=409, detail="Movement sudah di-void atau berubah status secara konkuren.")
    void_journal(c, mv["kode"], void_reason, void_by, require_journal=False)
    write_audit(
        c,
        "inv_movements",
        movement_kode,
        "UPDATE",
        old_value={"status": "POSTED"},
        new_value={
            "status": TransactionStatus.VOID.value,
            "void_reason": void_reason,
            "void_by": void_by,
        },
        user=void_by,
    )
```

---

## 4. Foto Sebelum (`pytest` sebelum edit produksi)

**Perintah:**
```powershell
py -m pytest tests/test_wave6b3_p2p_void_actor_and_pm_coa.py -v
```

**Output Mentah Utuh:**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor FAILED [ 20%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-A-1110001] FAILED [ 40%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-B-1110001] FAILED [ 60%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-C-1120099] FAILED [ 80%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_allows_valid_bank_cross_bank_and_multibank PASSED [100%]

================================== FAILURES ===================================
_____ test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor _____

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-396\\test_p2p03_void_purchase_invoi0\\b3_synthetic.db'

    def test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor(isolated_db):
        created = create_invoice(
            InvoiceBody(
                no_invoice="",
                tanggal="2026-11-26",
                vendor_kode="VND-B3",
                location_kode="GUD-B3",
                keterangan="Pembelian stok fisik B3",
                lines=[
                    InvoiceLineBody(
                        inv_item_kode="ITM-B3",
                        qty=5,
                        satuan="KG",
                        nominal=Decimal("100000"),
                    )
                ],
            ),
            idempotency_key=None,
            user={"username": "creator_b3"},
        )
        assert created["ok"] is True
        inv_kode = created["kode"]
    
        with db() as c:
            inv_before = c.execute(
                "SELECT kode, status, journal_kode FROM purchase_invoices WHERE kode = ?",
                (inv_kode,),
            ).fetchone()
            assert inv_before is not None
            assert inv_before["status"] == "OUTSTANDING"
            orig_jnl_kode = inv_before["journal_kode"]
            assert orig_jnl_kode
    
            mv_before = c.execute(
                "SELECT kode, status FROM inv_movements WHERE ref_dokumen = ?",
                (f"INV-{inv_kode}",),
            ).fetchall()
            assert len(mv_before) == 1
            assert mv_before[0]["status"] == "POSTED"
            mv_kode = mv_before[0]["kode"]
    
        void_res = void_purchase_invoice(
            inv_kode=inv_kode,
            user={"username": "auditor_p2p_b3"},
        )
        assert void_res == {"ok": True}
    
        with db() as c:
            mv_after = c.execute(
                "SELECT kode, status, void_by, updated_by, updated_at FROM inv_movements WHERE kode = ?",
                (mv_kode,),
            ).fetchone()
            assert mv_after is not None
            assert mv_after["status"] == "VOID"
>           assert mv_after["void_by"] == "auditor_p2p_b3"
E           AssertionError: assert 'system' == 'auditor_p2p_b3'
E             
E             - auditor_p2p_b3
E             + system

tests\test_wave6b3_p2p_void_actor_and_pm_coa.py:196: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1140001' (Aset Lancar) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '2110001' (Kewajiban Lancar) normal balance KREDIT, tapi diisi DEBIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave6b3_p2p_void_actor_and_pm_coa.py", line 196, in test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor
    assert mv_after["void_by"] == "auditor_p2p_b3"
AssertionError: assert 'system' == 'auditor_p2p_b3'
  
  - auditor_p2p_b3
  + system
_ test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-A-1110001] _

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-396\\test_pm_coa_whitespace_blocks_0\\b3_synthetic.db'
pm_kode = 'PM-WS-A', expected_coa = '1110001'

    @pytest.mark.parametrize(
        ("pm_kode", "expected_coa"),
        [
            ("PM-WS-A", "1110001"),
            ("PM-WS-B", "1110001"),
            ("PM-WS-C", "1120099"),
        ],
    )
    def test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa(isolated_db, pm_kode, expected_coa):
        with db() as c:
>           with pytest.raises(HTTPException) as exc_info:
E           Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave6b3_p2p_void_actor_and_pm_coa.py:245: Failed
_ test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-B-1110001] _

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-396\\test_pm_coa_whitespace_blocks_1\\b3_synthetic.db'
pm_kode = 'PM-WS-B', expected_coa = '1110001'

    @pytest.mark.parametrize(
        ("pm_kode", "expected_coa"),
        [
            ("PM-WS-A", "1110001"),
            ("PM-WS-B", "1110001"),
            ("PM-WS-C", "1120099"),
        ],
    )
    def test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa(isolated_db, pm_kode, expected_coa):
        with db() as c:
>           with pytest.raises(HTTPException) as exc_info:
E           Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave6b3_p2p_void_actor_and_pm_coa.py:245: Failed
_ test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-C-1120099] _

isolated_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-396\\test_pm_coa_whitespace_blocks_2\\b3_synthetic.db'
pm_kode = 'PM-WS-C', expected_coa = '1120099'

    @pytest.mark.parametrize(
        ("pm_kode", "expected_coa"),
        [
            ("PM-WS-A", "1110001"),
            ("PM-WS-B", "1110001"),
            ("PM-WS-C", "1120099"),
        ],
    )
    def test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa(isolated_db, pm_kode, expected_coa):
        with db() as c:
>           with pytest.raises(HTTPException) as exc_info:
E           Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave6b3_p2p_void_actor_and_pm_coa.py:245: Failed
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================= 4 failed, 1 passed, 1079 warnings in 10.47s =================
```

---

## 5. Foto Sesudah (`pytest` B3 setelah perbaikan)

**Perintah:**
```powershell
py -m pytest tests/test_wave6b3_p2p_void_actor_and_pm_coa.py -v
```

**Output Mentah Utuh:**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor PASSED [ 20%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-A-1110001] PASSED [ 40%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-B-1110001] PASSED [ 60%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa[PM-WS-C-1120099] PASSED [ 80%]
tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_pm_coa_whitespace_allows_valid_bank_cross_bank_and_multibank PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave6b3_p2p_void_actor_and_pm_coa.py::test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 5 passed, 1079 warnings in 9.30s =======================
```

---

## 6. `git status --short`

**Perintah:**
```powershell
git status --short
```

**Output Mentah Utuh:**
```text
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
 M routes/arus_kas_api.py
 M routes/inventory_api.py
 M routes/purchase_api.py
 M routes/report_pdf_api.py
?? audit_reports/eksekusi_keranjang_b/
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
?? tests/test_wave6b2_branch_hq_bank_accounts.py
?? tests/test_wave6b3_p2p_void_actor_and_pm_coa.py
```
