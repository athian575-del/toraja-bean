# Laporan Eksekusi Tahap 3 — Sub-Wave UI-2A (Opsi A1 + B1 + C1 + D1)

**Tanggal Eksekusi:** 2026-11-25  
**Ruang Lingkup Modifikasi:** Tepat 3 berkas TERBUKA (`routes/__init__.py`, `frontend-v2/src/pages/PurchasePaymentsPage.jsx`, `frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx`), 0 berkas kode baru, 0 berkas FROZEN disentuh.  
**Status Akhir:** **SELESAI & TERVERIFIKASI** (RBAC Python assert lulus, Vite production build exit code 0, SHA-256 database identik baseline).

---

## 1. Indeks Laporan & Klaim yang Dibuktikan

| Berkas | Isi & Klaim yang Dibuktikan |
|---|---|
| [00_laporan_eksekusi_ui_2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_2a/00_laporan_eksekusi_ui_2a.md) | Indeks laporan, bukti SHA-256 `dbx\coffee - REMBRANDT.db` sebelum & sesudah, cek `IsReadOnly` & status `frozen_list.txt`, `git status --short` sebelum & sesudah, `git diff --stat`, output mentah penuh verifikasi Python RBAC `petty_cash_router`, output mentah penuh `npm --prefix frontend-v2 run build`, dan tabel verifikasi anti-regresi UI-2A. |
| [01_kode_akhir_ui_2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_2a/01_kode_akhir_ui_2a.md) | Kutipan kode akhir verbatim bernomor baris eksak tanpa pemotongan `...` untuk `routes/__init__.py` (baris 337–350), `frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx` (utuh baris 1–230), dan seluruh rentang berubah `frontend-v2/src/pages/PurchasePaymentsPage.jsx` beserta konteks lengkapnya. |

---

## 2. Gerbang Keselamatan Awal & Akhir

### A. Cek SHA-256 `dbx\coffee - REMBRANDT.db` (Sebelum & Sesudah)

- **Baseline yang ditetapkan:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Perintah:** `Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`

**Output mentah awal (sebelum perubahan):**

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Output mentah akhir (sesudah perubahan & build):**

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Status:** **IDENTIK BASELINE** (`0` mutasi database).

### B. Cek Atribut `IsReadOnly` & Status `00_SYSTEMATRIBUT\frozen_list.txt`

- **Perintah:** `Get-Item "routes\__init__.py", "frontend-v2\src\pages\PurchasePaymentsPage.jsx", "frontend-v2\src\components\PurchaseDisbursementPreviewModal.jsx" | Select-Object FullName, IsReadOnly | Format-Table -AutoSize`
- **Pengecekan `00_SYSTEMATRIBUT\frozen_list.txt` (baris 1–94):** Ketiga berkas target **tidak terdaftar** pada `frozen_list.txt` (status **TERBUKA**).

**Output mentah `Get-Item`:**

```text
FullName                                                                                            IsReadOnly
--------                                                                                            ----------
C:\Users\athia\Documents\00CEPLOK 1\routes\__init__.py                                                   False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx                       False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseDisbursementPreviewModal.jsx      False
```

### C. `git status --short` (Sebelum & Sesudah) dan `git diff --stat` (Sesudah)

**Output mentah `git status --short` (sebelum perubahan):**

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
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/api/purchase_order.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M routes/__init__.py
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? audit_reports/observasi_ui_2a/
?? database.sqlite
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? frontend-v2/src/pages/RabRealizationReportPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```

**Output mentah `git status --short` (sesudah perubahan):**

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
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/api/purchase_order.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M routes/__init__.py
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? audit_reports/observasi_ui_2a/
?? database.sqlite
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? frontend-v2/src/pages/RabRealizationReportPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```

**Output mentah `git diff --stat` (sesudah perubahan):**

```text
warning: in the working copy of 'frontend-v2/src/App.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/data/menuModules.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/layouts/Sidebar.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/InventoryMovementsPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/PurchaseInvoicesPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/SaldoAwalPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/__init__.py', LF will be replaced by CRLF the next time Git touches it
 frontend-v2/src/App.jsx                            |   4 +
 frontend-v2/src/api/inventory.js                   |  13 +
 frontend-v2/src/api/purchase_order.js              |   3 +
 frontend-v2/src/api/rab.js                         |  51 ++++
 .../PurchaseDisbursementPreviewModal.jsx           |  32 ++-
 frontend-v2/src/data/menuModules.js                |   2 +
 frontend-v2/src/data/sidebar.json                  |  28 ++
 frontend-v2/src/layouts/Sidebar.jsx                |   6 +-
 frontend-v2/src/pages/InventoryMovementsPage.jsx   |  31 ++-
 frontend-v2/src/pages/PurchaseInvoicesPage.jsx     | 169 +++++++++++-
 frontend-v2/src/pages/PurchaseOrdersPage.jsx       |  91 +++++-
 frontend-v2/src/pages/PurchasePaymentsPage.jsx     | 304 ++++++++++++++++++---
 frontend-v2/src/pages/SaldoAwalPage.jsx            | 128 ++++++++-
 routes/__init__.py                                 |  20 +-
 14 files changed, 809 insertions(+), 73 deletions(-)
```

*Catatan:* Selain berkas pra-sesi yang sudah berstatus `M` sebelum eksekusi UI-2A dimulai, berkas yang dimodifikasi pada sesi UI-2A tepat hanya 3 berkas target (`routes/__init__.py`, `PurchasePaymentsPage.jsx`, `PurchaseDisbursementPreviewModal.jsx`) serta berkas laporan pada `audit_reports/eksekusi_ui_2a/`.

---

## 3. Verifikasi Python RBAC Read-Only (`petty_cash_router`)

- **Perintah:**

```powershell
py -c "import routes; from routes import petty_cash_router
for r in petty_cash_router.routes:
    if 'GET' in (getattr(r, 'methods', set()) or set()):
        deps = []
        for d in r.dependencies:
            fn = d.dependency
            fv = fn.__code__.co_freevars if hasattr(fn, '__code__') else ()
            vals = {k: c.cell_contents for k, c in zip(fv, fn.__closure__ or ())}
            deps.append((fn.__qualname__, vals))
        print(f'{r.path} -> {deps}')
summary_routes = [r for r in petty_cash_router.routes if getattr(r, 'path', '') == '/api/petty-cash/summary' and 'GET' in (getattr(r, 'methods', set()) or set())]
assert len(summary_routes) == 1
s_deps = [(d.dependency.__qualname__, {k: c.cell_contents for k, c in zip(d.dependency.__code__.co_freevars, d.dependency.__closure__ or ())}) for d in summary_routes[0].dependencies]
assert any('require_any_module_view' in q and v.get('keys') == ('kasbon', 'purchase') for q, v in s_deps), s_deps
assert not any('require_module_view' in q for q, _ in s_deps), s_deps
other_get = [r for r in petty_cash_router.routes if getattr(r, 'path', '') != '/api/petty-cash/summary' and 'GET' in (getattr(r, 'methods', set()) or set())]
assert len(other_get) > 0
for r in other_get:
    o_deps = [(d.dependency.__qualname__, {k: c.cell_contents for k, c in zip(d.dependency.__code__.co_freevars, d.dependency.__closure__ or ())}) for d in r.dependencies]
    assert any('require_module_view' in q and v.get('module_key') == 'kasbon' for q, v in o_deps), (r.path, o_deps)
print('RBAC_PETTY_CASH_ASSERT_OK')
"
```

- **Exit code:** `0`
- **Output mentah utuh:**

```text
/api/petty-cash/summary -> [('require_any_module_view.<locals>._guard', {'block_field_mandor': False, 'keys': ('kasbon', 'purchase')})]
/api/petty-cash/entity-ledger -> [('require_module_view.<locals>._guard', {'module_key': 'kasbon'})]
/api/petty-cash/ledger/{target_type}/{target_id}/export -> [('require_module_view.<locals>._guard', {'module_key': 'kasbon'})]
/api/petty-cash -> [('require_module_view.<locals>._guard', {'module_key': 'kasbon'})]
/api/petty-cash/{index_id}/funding-voucher-preview -> [('require_module_view.<locals>._guard', {'module_key': 'kasbon'})]
/api/petty-cash/{index_id}/expense-slip-preview -> [('require_module_view.<locals>._guard', {'module_key': 'kasbon'})]
/api/petty-cash/ops-items -> [('require_module_view.<locals>._guard', {'module_key': 'kasbon'})]
/api/petty-cash/settlement-drafts -> [('require_module_view.<locals>._guard', {'module_key': 'kasbon'})]
RBAC_PETTY_CASH_ASSERT_OK
```

---

## 4. Verifikasi Build Vite (`npm --prefix frontend-v2 run build`)

- **Perintah:** `npm --prefix frontend-v2 run build`
- **Exit code:** `0`
- **Output mentah utuh:**

```text
> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 920 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                               0.48 kB │ gzip:   0.31 kB
dist/assets/image_20261119_155742-add-a-close-up-of-the-two-tea-cups-clinking-in-the-blur-background-focus-DVvdrNgX.jpg     153.38 kB
dist/assets/image_20261119_155742-add-a-close-up-of-the-two-tea-cups-clinking-in-the-BGUsL9ZA.jpg                           180.93 kB
dist/assets/image_20261119_135924_1-C--wXhRF.jpg                                                                            229.12 kB
dist/assets/image_20261119_140131-DRowY6EB.jpg                                                                              244.62 kB
dist/assets/image_20261119_155742-CcxKzDaT.jpg                                                                              258.46 kB
dist/assets/image_20261119_231604-DEDlgsro.jpg                                                                              270.40 kB
dist/assets/image_20261119_140212-Dbx0Rvz6.jpg                                                                              280.40 kB
dist/assets/image_20261119_135924-p8XJzPX7.jpg                                                                              290.18 kB
dist/assets/image_20261119_141230-nxQJYz7e.jpg                                                                              316.87 kB
dist/assets/image_20261119_155617-CJ5asAqs.jpg                                                                              358.60 kB
dist/assets/image_20261119_135925-0j4B_fxR.jpg                                                                              370.02 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg                                                            796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                                                                    1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                                                                    2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                                                                    2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg                                                          2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                                                                      2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg                                                          2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg                                                          2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg                                                      2,591.98 kB
dist/assets/Gemini_Generated_Image_i2rb3fi2rb3fi2rb-DhL67wSK.jpg                                                          2,610.08 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                                                                    2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg                                                      2,626.07 kB
dist/assets/Gemini_Generated_Image_shneooshneooshne-BrWFnAHS.jpg                                                          2,722.60 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg                                                      2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg                                                          2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg                                                          2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg                                                          2,753.67 kB
dist/assets/Gemini_Generated_Image_n7powmn7powmn7po-CCOchP6F.jpg                                                          2,768.29 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg                                                          2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg                                                          2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg                                                          2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg                                                          2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                                                                    2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                                                                                   2,842.29 kB
dist/assets/Gemini_Generated_Image_110ain110ain110a-CHubcTjU.jpg                                                          2,847.54 kB
dist/assets/Gemini_Generated_Image_67ov9b67ov9b67ov-DN-dKxTR.jpg                                                          2,855.61 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg                                                          2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                                                                                   2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                                                                    2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg                                                          2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg                                                          2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg                                                          2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg                                                          2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg                                                      2,940.98 kB
dist/assets/Gemini_Generated_Image_11qfs511qfs511qf-CzhZun0h.jpg                                                          2,963.26 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg                                                          2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                                                                    2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                                                                    2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                                                                                   2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg                                                          3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg                                                          3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg                                                          3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg                                                          3,013.95 kB
dist/assets/Gemini_Generated_Image_b6tncub6tncub6tn-CIUirxlv.jpg                                                          3,019.83 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg                                                      3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg                                                      3,027.08 kB
dist/assets/Gemini_Generated_Image_6i57p36i57p36i57-BLph11iz.jpg                                                          3,029.11 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg                                                          3,039.40 kB
dist/assets/Gemini_Generated_Image_110ain110ain110a (1)-1SaCqWLZ.jpg                                                      3,043.56 kB
dist/assets/login-scene-12-BQygVYiK.jpg                                                                                   3,053.37 kB
dist/assets/Gemini_Generated_Image_j3s41mj3s41mj3s4-iD9P9FEf.jpg                                                          3,065.96 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg                                                          3,066.83 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (3)-DmaG2FKm.jpg                                                      3,074.44 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg                                                      3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg                                                          3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                                                                                   3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg                                                          3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg                                                          3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg                                                          3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg                                                          3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg                                                          3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg                                                          3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg                                                          3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg                                                      3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg                                                          3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                                                                    3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg                                                          3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg                                                          3,173.66 kB
dist/assets/Gemini_Generated_Image_ossmr3ossmr3ossm-B92S-C0K.jpg                                                          3,180.01 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                                                                                   3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg                                                          3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg                                                          3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg                                                          3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg                                                          3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg                                                          3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg                                                          3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg                                                          3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg                                                          3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg                                                          3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg                                                          3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg                                                          3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg                                                          3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg                                                          3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg                                                          3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg                                                          3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg                                                          3,299.43 kB
dist/assets/Gemini_Generated_Image_reutdpreutdpreut-D23FdAt5.jpg                                                          3,303.66 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg                                                          3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg                                                          3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg                                                          3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg                                                          3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg                                                          3,366.40 kB
dist/assets/Gemini_Generated_Image_rv695rrv695rrv69-DsCqWvnB.jpg                                                          3,370.70 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg                                                          3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg                                                          3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg                                                          3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg                                                          3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg                                                          3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg                                                          3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg                                                          3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg                                                          3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg                                                          3,442.26 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (2)-C1FKO6wm.jpg                                                      3,443.20 kB
dist/assets/Gemini_Generated_Image_28jldy28jldy28jl-CUqxOEj3.jpg                                                          3,444.25 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg                                                          3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg                                                          3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg                                                          3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg                                                          3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg                                                          3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg                                                          3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg                                                          3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg                                                          3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg                                                          3,525.49 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl-DAIMW5RV.jpg                                                          3,530.73 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg                                                          3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg                                                          3,544.19 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (1)-DFmGU1fk.jpg                                                      3,553.62 kB
dist/assets/Gemini_Generated_Image_rgp4gkrgp4gkrgp4-DCo46Lqk.jpg                                                          3,554.52 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg                                                          3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg                                                          3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg                                                          3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg                                                          3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg                                                          3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg                                                          3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg                                                          3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg                                                          3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg                                                          3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg                                                          3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg                                                          3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg                                                          3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg                                                          3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg                                                          3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg                                                          3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg                                                          3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg                                                          3,689.73 kB
dist/assets/Gemini_Generated_Image_cu3fwxcu3fwxcu3f-31gcs4zj.jpg                                                          3,691.79 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg                                                          3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg                                                          3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg                                                          3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg                                                          3,728.59 kB
dist/assets/Gemini_Generated_Image_22c47s22c47s22c4-DZVEmvms.jpg                                                          3,742.48 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg                                                          3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg                                                          3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg                                                          3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg                                                          3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg                                                          3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg                                                          3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg                                                          3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg                                                          3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg                                                          3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg                                                          3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg                                                          3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg                                                          3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg                                                          3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg                                                          3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg                                                          3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg                                                          4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg                                                          4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg                                                          4,083.58 kB
dist/assets/Gemini_Generated_Image_q2r8f7q2r8f7q2r8-ClEuY2di.png                                                         12,703.89 kB
dist/assets/index-DuVtruea.css                                                                                              215.59 kB │ gzip:  29.02 kB
dist/assets/index-B8ihECbM.js                                                                                             2,970.87 kB │ gzip: 659.03 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 3.41s
[PLUGIN_TIMINGS] JavaScript callbacks ran for 2.4s of this 3.4s build (69%).
The slowest callbacks, timed inside each callback (the wait before a callback starts is excluded, the time it awaits is included):
  - plugin vite:prepare-out-dir renderStart (36%, 1.2s, 1 call)
Additional callback time came from the callbacks below and from callbacks under 1s.
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (174 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
```

---

## 5. Tabel Verifikasi Anti-Regresi UI-2A

| Area / Poin Cek | Implementasi & Lokasi Kode | Status |
|---|---|---|
| **B1 Backend RBAC (`routes/__init__.py`)** | Baris `339–348`: `/api/petty-cash/summary` memakai `require_any_module_view("kasbon", "purchase")` via `include_paths`; path GET lain di `petty_cash_router` tetap memakai `require_module_view("kasbon")` via `exclude_paths`. Terverifikasi lewat `py -c` assert (`RBAC_PETTY_CASH_ASSERT_OK`). | **LULUS** |
| **A1 State & Query Filter Riwayat (`PurchasePaymentsPage.jsx`)** | Baris `61–65, 120–138, 160–165`: `historyPeriode`, `historyStatus`, `historySearch`, `loadHistory` mengirim `params` hanya untuk key terisi (`periode`, `status`) dengan penjaga `historyRequestSeq`. Perubahan filter/cari me-reset `historyPage` ke `1`. | **LULUS** |
| **A1 Toolbar, Badge, EmptyText, & Paginasi Riwayat** | Baris `548–565, 728–789, 820–841`: Toolbar `<input type="month">` + tombol cepat `30 Hari Terakhir`, `<select>` status (`TX.POSTED`, `TX.VOID`), input cari lokal (`kode`, `vendor_nama`, `vendor_kode`, `first_invoice_kode`, `no_ref_eksternal`), badge `{filteredHistory.length}`, `emptyText` kontekstual, dan paginasi memakai `filteredHistory`. | **LULUS** |
| **B1 Pratinjau Saldo `KAS_KECIL` (`PurchasePaymentsPage.jsx`)** | Baris `11, 76–79, 184, 203–205, 225, 230–232, 317–369, 506, 526–528, 1056–1160`: `getPettyCashSummary` dipanggil dengan `end_date: form.tanggal` + penjaga `pettyCashRequestSeq`; dicocokkan via `employee_kode` / `worker_kode`; nilai Rupiah dipakai langsung tanpa `/ 100`; reset saat `openCreate`, `handleMethodChange`, `handlePayInvoiceDirect`, dan ganti tipe/orang; peringatan amber non-pemblokir bila `curNominal > sisa_saldo`; error/403 ditangani non-destruktif (`Pratinjau saldo tidak tersedia`). | **LULUS** |
| **C1 Sinkronisasi `no_ref_eksternal` & Bersih-Bersih UI** | `PurchasePaymentsPage.jsx` baris `622–630` menampilkan `Ref: {row.no_ref_eksternal}` pada kolom `No Dokumen`; baris `659` memakai `title="Pratinjau & Cetak Bukti Kas Keluar (A5 Landscape)"`; *dead code* `handleDisbursement`, `documentAction`, serta import `previewPurchasePaymentDisbursement`/`printPurchasePaymentDisbursement` dihapus; `PurchaseDisbursementPreviewModal.jsx` baris `56, 178` membaca `pmt.no_ref_eksternal \|\| pmt.no_referensi`. | **LULUS** |
| **D1 Cetak WYSIWYG + `⬇ Unduh PDF` + `onPrinted` (`PurchaseDisbursementPreviewModal.jsx`)** | Baris `6–8, 14–18, 36–52, 55, 79–84` & `PurchasePaymentsPage.jsx:1172–1177`: tombol `🖨️ Cetak ke Printer (A5)` (`window.print()`) dipertahankan; tombol `⬇ Unduh PDF` memanggil `printPurchasePaymentDisbursement` saat `TX.POSTED` (+ toast sukses + `onPrinted?.()` -> `loadHistory`) dan `previewPurchasePaymentDisbursement` selain `TX.POSTED`; error ditangani fail-closed via `toast(..., 'error')`; `isVoid` memakai `TX.VOID \|\| 'Dibatalkan'`. | **LULUS** |
| **Zero-Touch Scope & Batas Eksekusi** | Hanya 3 berkas target yang diubah, 0 berkas `FROZEN` disentuh, `routes/purchase_api.py`, `routes/petty_cash_api.py`, `routes/report_pdf_api.py`, `main.py`, `purchase.js`, `petty_cash.js` tidak diubah, dan tidak ada perintah di luar BATAS EKSEKUSI yang dijalankan. | **LULUS** |
