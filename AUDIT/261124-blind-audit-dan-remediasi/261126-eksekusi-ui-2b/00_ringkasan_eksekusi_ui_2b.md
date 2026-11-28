# Ringkasan Eksekusi Tahap 3 — Sub-Wave UI-2B (`coffeecoGL DBV-87`)

**Target:** Input Diskon Baris (`SOP-P2P-02B-09`) & Status Nota Fisik `'HILANG'` + Catatan  
**Paket Disahkan Pemilik:** Opsi 1A + 2A + 3A + 4A *(Form Buat Faktur Baru tetap default `BELUM`)*  
**Ruang Lingkup Berkas Diubah:** Tepat 7 berkas (4 `FROZEN` berizin + 3 `TERBUKA`), 0 perubahan DDL, 0 mutasi DB produksi.

---

## 1. Indeks Berkas Laporan Eksekusi

| Berkas Laporan | Isi Utama | Klaim yang Dibuktikan |
|---|---|---|
| `audit_reports/eksekusi_ui_2b/00_ringkasan_eksekusi_ui_2b.md` | Indeks, Bukti Uji Kesetaraan, Gerbang Keselamatan Awal & Akhir, Matriks Foto Sebelum vs Sesudah, serta output mentah utuh Foto Sebelum, Verifikasi Python DDL kosong, `vite build`, dan `pytest` 3 suite | Kepatuhan SHA-256 DB produksi, ruang lingkup 7 berkas, kesetaraan helper, dan kelulusan penuh verifikasi backend + frontend |
| `audit_reports/eksekusi_ui_2b/01_lampiran_kode_backend_ui_2b.md` | Kutipan akhir verbatim bernomor baris eksak pada `routes\purchase_api.py`, `routes\report_pdf_api.py`, dan `templates\slip_klip_nota_a5.html` | Opsi 1A (validator `InvoiceBody` & `InstantCashBody`) dan Opsi 4A (`_purchase_slip_klip_context` + template cetak A5) |
| `audit_reports/eksekusi_ui_2b/02_lampiran_kode_frontend_ui_2b.md` | Kutipan akhir verbatim bernomor baris eksak pada `enums.js`, `PurchaseInvoicesPage.jsx`, `SlipKlipPreviewModal.jsx`, dan `PurchaseVoucherPreviewModal.jsx` | Zero-hardcode `NOTA_FISIK_STATUS`, Opsi 2A (diskon baris + DPP net + Instant Cash), Opsi 3A & 4A (3-status anti-timpa `'HILANG'` + catatan) |

---

## 2. Bukti Uji Kesetaraan (Aturan Wajib #5)

1. **`_normalize_nota_fisik_status_or_default` & `_normalize_nota_fisik_catatan` (`routes/purchase_api.py:105-122`)**
   - **Alasan berubah / dipakai bersama:** `InvoiceBody` (`L125-165`) dan `InstantCashBody` (`L245-293`) sebelumnya sama-sama tidak memiliki normalisasi/validasi `nota_fisik_status` dan `nota_fisik_catatan`. Keduanya memakai helper yang identik sementara `UpdateNotaFisikRequest` (`L167-177`) sengaja **tidak** digabung karena endpoint `PATCH` wajib menolak string kosong (`""`) pada `status`, sedangkan endpoint `POST` (`create_invoice` & `create_instant_cash`) men-default-kan `None`/kosong menjadi `'BELUM'`.
   - **Efek akuntansi:** Nol (atribut administratif arsip nota fisik pada header `purchase_invoices`; tidak mengubah nominal, pajak, jurnal GL, atau stok).
   - **Kontrak pemanggil:** Keduanya tetap menerima payload default lama (`nota_fisik_status='BELUM'`, `nota_fisik_catatan=''`) secara backward compatible, menormalisasi spasi/huruf kecil (`'ada'` -> `'ADA'`), dan menolak status invalid atau `'HILANG'` tanpa catatan dengan HTTP 422 Pydantic `ValidationError`.
   - **Sinkronisasi perubahan:** Terpasang pada `InvoiceBody` dan `InstantCashBody` secara simetris, selaras dengan guard runtime di `update_invoice_nota_fisik` (`L1429-1430`).

2. **`calcPurchaseLineAmounts` (`frontend-v2/src/pages/PurchaseInvoicesPage.jsx:95-112`)**
   - **Alasan berubah / dipakai bersama:** Menggantikan perhitungan duplikat bruto (`jumlah * harga_satuan`) yang tersebar di `setLine`, ringkasan header/footer (`subtotal`, `ppnNominal`, `pb1Nominal`, `whtNominal`, `totalTagihan`), `handleSave`, serta input/toggle diskon dan kolom subtotal baris tabel.
   - **Efek akuntansi (preview UI vs backend):** Menghitung `grossSen = Math.round(Math.max(0, qty * hargaSat) * 100)`, `diskonSen` (`Math.round(grossSen * (nilaiSafe / 100))` untuk mode `'persen'` atau `Math.round(nilaiSafe * 100)` untuk `'nominal'`), `netSen = Math.max(0, grossSen - diskonSen)`, lalu menghitung `calcTaxBpSen(x.netSen / 100, tarif_bp)` dari nilai bersih pasca-diskon. Ini 100% setara dengan urutan backend `to_sen` -> `net_sen = nom_sen - diskon_sen` -> `calc_commercial_tax(net_sen, applied_rate_bp)` di `_prepare_purchase_line_amounts_and_taxes` (`routes/purchase_api.py:342-418`), termasuk untuk pencocokan `instantCashDiff` terhadap mutasi bank (`bsNominal`).
   - **Kontrak pemanggil & sinkronisasi:** `setLine` otomatis memperbarui `nominal_diskon` saat `jumlah` atau `harga_satuan` berubah; `handleSave` tetap memvalidasi `rawNilai` tanpa clamping diam-diam sehingga input negatif, persen `>= 100`, atau `diskonSen >= grossSen` ditolak sebelum memanggil API.

---

## 3. Gerbang Keselamatan Awal & Akhir

### 3.1 Hash SHA-256 Database Produksi (`dbx\coffee - REMBRANDT.db`)
- **Baseline:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Langkah 1 (Sebelum Eksekusi):** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Langkah 7.4 (Sesudah Eksekusi):** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` *(Identik, 0 mutasi)*.

### 3.2 Atribut `IsReadOnly` Awal (Langkah 1.1)
```text
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py | IsReadOnly=False | Length=141046
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py | IsReadOnly=False | Length=160444
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\enums.js | IsReadOnly=False | Length=4899
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx | IsReadOnly=False | Length=101081
C:\Users\athia\Documents\00CEPLOK 1\templates\slip_klip_nota_a5.html | IsReadOnly=False | Length=11510
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx | IsReadOnly=False | Length=19473
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx | IsReadOnly=False | Length=14336
```

### 3.3 `git status --short` & `git diff --stat` (Langkah 7.4)

Output `git diff --stat -- routes/purchase_api.py routes/report_pdf_api.py TEMPLATES/slip_klip_nota_a5.html frontend-v2/src/api/enums.js frontend-v2/src/pages/PurchaseInvoicesPage.jsx frontend-v2/src/components/SlipKlipPreviewModal.jsx frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx`:
```text
 TEMPLATES/slip_klip_nota_a5.html                   |  19 +
 frontend-v2/src/api/enums.js                       |   7 +
 .../src/components/PurchaseVoucherPreviewModal.jsx |  22 +-
 .../src/components/SlipKlipPreviewModal.jsx        |  57 ++-
 frontend-v2/src/pages/PurchaseInvoicesPage.jsx     | 557 ++++++++++++++++++---
 routes/purchase_api.py                             |  52 ++
 routes/report_pdf_api.py                           |   9 +
 7 files changed, 630 insertions(+), 93 deletions(-)
```

Output `git status --short`:
```text
 M TEMPLATES/slip_klip_nota_a5.html
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/enums.js
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/api/purchase_order.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SlipKlipPreviewModal.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M routes/__init__.py
 M routes/purchase_api.py
 M routes/report_pdf_api.py
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/eksekusi_ui_2b/
?? database.sqlite
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? frontend-v2/src/pages/RabRealizationReportPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```
*(Seluruh mutasi berkas produksi sesi UI-2B terbatas tepat pada 7 berkas target; berkas `M`/`??` lainnya sudah eksis sebelum UI-2B dan tidak disentuh).*

---

## 4. Matriks Foto Sebelum vs Foto Sesudah

| Paket | Komponen / Jalur | Foto Sebelum | Foto Sesudah |
|---|---|---|---|
| **Opsi 1A** | `InvoiceBody` & `InstantCashBody` (`routes/purchase_api.py`) | Meloloskan `nota_fisik_status='HILANG'` dengan catatan kosong `''`, meloloskan `'RUSAK'`, dan tidak menormalisasi `'ada'` -> `'ADA'`. | Normalisasi `.strip().upper()` (kosong/`None` -> `'BELUM'`), menolak status di luar `('BELUM','ADA','HILANG')` (`ValidationError` / HTTP 422), dan menolak `'HILANG'` tanpa catatan (`ValidationError` / HTTP 422). |
| **Opsi 2A** | Diskon Baris & Instant Cash (`PurchaseInvoicesPage.jsx`) | `emptyLine` dan `handlePoSelect` tanpa diskon; `subtotal`, pajak (`calcTaxBpSen`), `totalTagihan`, dan `instantCashDiff` dihitung dari bruto; `handleSave` tidak mengirim `nominal_diskon`; tabel tidak punya kolom Diskon. | Input Diskon baris (`Rp` / `%`) berbasis sen integer (`calcPurchaseLineAmounts`), preview netto baris + footer `Bruto` / `- Diskon` kondisional, pajak & `instantCashDiff` dihitung dari `netSen`, validasi `0 <= diskon < bruto` di `handleSave`, dan payload mengirim `nominal_diskon` pada Tempo maupun Instant Cash. Header form create tetap default `BELUM`. |
| **Opsi 3A** | Nota Fisik 3-Status Anti-Timpa (`enums.js`, `PurchaseInvoicesPage.jsx`, `SlipKlipPreviewModal.jsx`) | Belum ada enum `NOTA_FISIK_STATUS`; tabel daftar, Modal Detail, dan Slip Klip memakai checkbox biner `ADA` vs `BELUM` yang berisiko menimpa status `'HILANG'` + catatan kronologi. | `NOTA_FISIK_STATUS` diekspor di `enums.js`; tabel daftar & Slip Klip merender badge terkunci `⚠ Hilang` / `⚠ HILANG` (non-checkbox) dengan guard defensif anti-timpa; Modal Detail menyediakan editor 3 status (`BELUM`/`ADA`/`HILANG`) + textarea catatan wajib saat `HILANG` + sinkronisasi `nota_fisik_catatan` ke `rows`, `detailData`, dan `selectedVoucherData`. |
| **Opsi 4A** | Hilir Cetak (`routes/report_pdf_api.py`, `templates/slip_klip_nota_a5.html`, `SlipKlipPreviewModal.jsx`, `PurchaseVoucherPreviewModal.jsx`) | `_purchase_slip_klip_context` tidak mengirim `nota_fisik_catatan`, `hilang_count`, `belum_count`; template A5 dan AP Voucher merender `'HILANG'` seperti `'BELUM'` (`☐` / `'BELUM'`). | `_purchase_slip_klip_context` mengirim `nota_fisik_catatan`, `hilang_count`, `belum_count`; `slip_klip_nota_a5.html` merender badge merah `.chk-hilang`, `Catatan Hilang:`, dan `hilang_count`; `SlipKlipPreviewModal` (layar & print) dan `PurchaseVoucherPreviewModal` merender `HILANG` + catatan kronologi secara eksplisit. |

---

## 5. Output Mentah Utuh Bukti Verifikasi

### 5.1 Foto Sebelum (Langkah 1.2 — Python Terisolasi Temp DB `_create_database`, 0 `_seed_data`)
```text
InvoiceBody('HILANG', '') -> ALLOWED: status='HILANG', catatan=''
InvoiceBody('RUSAK', '') -> ALLOWED: status='RUSAK', catatan=''
InvoiceBody('ada', '') -> ALLOWED: status='ada', catatan=''
InstantCashBody('HILANG', '') -> ALLOWED: status='HILANG', catatan=''
InstantCashBody('RUSAK', '') -> ALLOWED: status='RUSAK', catatan=''
InstantCashBody('ada', '') -> ALLOWED: status='ada', catatan=''
TOP_KEYS: ['active_count', 'ada_count', 'branch', 'columns', 'document', 'generated_at', 'generated_by', 'items', 'rows', 'signatures', 'total_aktif_sen', 'void_count']
COUNTS: {'active_count': 3, 'void_count': 1, 'ada_count': 1, 'has_hilang_count': False, 'has_belum_count': False}
ITEM: {'kode': 'PI-01', 'status': 'ADA', 'has_catatan': False}
ITEM: {'kode': 'PI-02', 'status': 'BELUM', 'has_catatan': False}
ITEM: {'kode': 'PI-03', 'status': 'HILANG', 'has_catatan': False}
ITEM: {'kode': 'PI-04', 'status': 'BELUM', 'has_catatan': False}
```

### 5.2 Foto Sesudah & Verifikasi End-to-End Terisolasi (Langkah 7.1 — Temp DB `_create_database`, 0 `_seed_data`)
```text
COA '219901' (Hutang Sintetik) normal balance KREDIT, tapi diisi DEBIT.
COA '119901' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
=== 1. PYDANTIC VALIDATION CHECK (InvoiceBody & InstantCashBody) ===
InvoiceBody normalize: ADA 'Ada stempel' BELUM BELUM HILANG 'Hilang saat kurir'
InvoiceBody invalid_status -> REJECTED: Value error, Status nota fisik hanya boleh 'BELUM', 'ADA', atau 'HILANG'
InvoiceBody hilang_no_catatan -> REJECTED: Value error, Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG
InstantCashBody normalize: ADA 'Ada stempel' BELUM BELUM HILANG 'Hilang saat kurir'
InstantCashBody invalid_status -> REJECTED: Value error, Status nota fisik hanya boleh 'BELUM', 'ADA', atau 'HILANG'
InstantCashBody hilang_no_catatan -> REJECTED: Value error, Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG
=== 2. E2E create_invoice & create_instant_cash WITH DISCOUNT + TAX + NOTA FISIK ===
create_invoice result: {'ok': True, 'kode': 'PI-SYN-2611-001', 'total': Decimal('190750')}
create_instant_cash result: {'ok': True, 'inv_kode': 'PI-SYN-2611-002', 'pay_kode': 'PAY-SYN-2611-001'}
TEMPO_DETAIL: {'kode': 'PI-SYN-2611-001', 'total_bruto': Decimal('200000'), 'total_diskon': Decimal('25000'), 'dpp_net': Decimal('175000'), 'ppn': Decimal('19250'), 'pph': Decimal('3500'), 'total': Decimal('190750'), 'nota_fisik_status': 'HILANG', 'nota_fisik_catatan': 'Nota fisik hilang di ekspedisi'}
IC_DETAIL: {'kode': 'PI-SYN-2611-002', 'status': 'LUNAS', 'total_bruto': Decimal('500000'), 'total_diskon': Decimal('50000'), 'dpp_net': Decimal('450000'), 'ppn': Decimal('49500'), 'pph': Decimal('9000'), 'total': Decimal('490500'), 'nota_fisik_status': 'ADA', 'nota_fisik_catatan': 'Diverifikasi kasir'}
GL_BALANCE: [{'header_kode': 'PAY-SYN-2611-001', 'd': 49050000, 'k': 49050000}, {'header_kode': 'PI-SYN-2611-001', 'd': 19425000, 'k': 19425000}, {'header_kode': 'PI-SYN-2611-002', 'd': 49950000, 'k': 49950000}]
=== 3. SLIP KLIP CONTEXT & TEMPLATE RENDER CHECK ===
SLIP_COUNTS: {'active_count': 3, 'void_count': 1, 'ada_count': 1, 'hilang_count': 1, 'belum_count': 1, 'total_aktif_sen': 69125000}
SLIP_ITEM: {'kode': 'PI-SYN-2611-001', 'is_void': False, 'nota_fisik_status': 'HILANG', 'nota_fisik_catatan': 'Nota fisik hilang di ekspedisi'}
SLIP_ITEM: {'kode': 'PI-SYN-2611-002', 'is_void': False, 'nota_fisik_status': 'ADA', 'nota_fisik_catatan': 'Diverifikasi kasir'}
SLIP_ITEM: {'kode': 'PI-SYN-BELUM', 'is_void': False, 'nota_fisik_status': 'BELUM', 'nota_fisik_catatan': ''}
SLIP_ITEM: {'kode': 'PI-SYN-VOID', 'is_void': True, 'nota_fisik_status': 'BELUM', 'nota_fisik_catatan': ''}
HTML_HAS_CHK_HILANG: True
HTML_HAS_CATATAN_HILANG: True
HTML_HAS_SUMMARY_HILANG: True
```

### 5.3 Hasil Build Frontend (`npm --prefix frontend-v2 run build`, Langkah 7.2 — Exit Code 0)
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
dist/assets/index-CCJk99-A.css                                                                                              215.65 kB │ gzip:  29.03 kB
dist/assets/index-CAY3WQnt.js                                                                                             2,978.95 kB │ gzip: 661.02 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 4.99s
[PLUGIN_TIMINGS] JavaScript callbacks ran for 3.6s of this 5.0s build (71%).
The slowest callbacks, timed inside each callback (the wait before a callback starts is excluded, the time it awaits is included):
  - plugin vite:prepare-out-dir renderStart (27%, 1.4s, 1 call)
Additional callback time came from the callbacks below and from callbacks under 1s.
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (174 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
```

### 5.4 Hasil Regresi Pytest 3 Suite Resmi (`py -m pytest ...`, Langkah 7.3 — 17 Passed)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collected 17 items

tests\test_wave3c_purchase_integrity.py ........                         [ 47%]
tests\test_wave3f2_purchase_line_tax_and_links.py .....                  [ 76%]
tests\test_wave4d_pdf_and_ui_contracts.py ....                           [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 538 warnings
tests/test_wave3c_purchase_integrity.py: 96 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 60 warnings
tests/test_wave4d_pdf_and_ui_contracts.py: 276 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 538 warnings
tests/test_wave3c_purchase_integrity.py: 182 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 108 warnings
tests/test_wave4d_pdf_and_ui_contracts.py: 300 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================ 17 passed, 2103 warnings in 68.89s (0:01:08) =================
```
