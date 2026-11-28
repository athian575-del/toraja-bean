# Ringkasan Observasi Tahap 1 — Sub-Wave UI-2B (Revisi Lengkap)

**Fokus:** Input Diskon Baris (`SOP-P2P-02B-09`) & Nota Fisik `'HILANG'` + Catatan  
**Mode:** STRICT READ-ONLY OBSERVASI TAHAP 1 (0 byte mutasi kode produksi, konfigurasi, atau database)  
**Baseline SHA-256 DB (`dbx\coffee - REMBRANDT.db`):** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

---

## 1. Indeks Laporan Observasi UI-2B

| Berkas Laporan | Isi Utama | Klaim yang Dibuktikan |
|---|---|---|
| `audit_reports/observasi_ui_2b/00_ringkasan_observasi_ui_2b.md` | Indeks, Gerbang Keselamatan SHA-256, Tabel `FROZEN`/`IsReadOnly`, Matriks Temuan A–F, Peta Pemanggil, Blast Radius & Opsi Keputusan Tahap 2 | Ringkasan terverifikasi seluruh Area A–F, identifikasi ketidaksinkronan backend & UI, serta daftar berkas `FROZEN` untuk otorisasi |
| `audit_reports/observasi_ui_2b/01_lampiran_backend_ddl_ui_2b.md` | Kutipan verbatim bernomor baris eksak `migrations/runner.py`, `routes/purchase_api.py`, `routes/report_pdf_api.py`, dan `templates/slip_klip_nota_a5.html` | Area A (diskon & pajak 2 jalur backend), Area C (kontrak nota fisik & Slip Klip backend/template), dan DDL 4 tabel relevan |
| `audit_reports/observasi_ui_2b/02_lampiran_frontend_ui_2b.md` | Output mentah `Select-String` (53 baris) + kutipan verbatim `PurchaseInvoicesPage.jsx`, `SlipKlipPreviewModal.jsx`, `PurchaseVoucherPreviewModal.jsx`, `purchase.js`, `enums.js`, `format.js` | Area B (preview, prefill PO, pajak, Instant Cash, tata letak tabel), Area D (peta pemanggil & UI nota fisik), Area E (tampilan hilir) |

---

## 2. Gerbang Keselamatan (Langkah 1 & Langkah 6)

### 2.1 Verifikasi Hash SHA-256 Database (`dbx\coffee - REMBRANDT.db`)
Perintah:
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256
```
- **Sebelum Observasi (Langkah 1):** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (Identik dengan baseline).
- **Sesudah Observasi (Langkah 6):** Dijalankan ulang tepat setelah penulisan berkas laporan selesai dan dilaporkan verbatim pada ringkasan eksekusi akhir (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`, 0 mutasi).

### 2.2 Status Working Tree (`git status --short`)
Output Langkah 1 menunjukkan tidak ada mutasi tambahan dari sesi observasi ini; berkas produksi yang sudah termodifikasi sebelumnya (`M ...` dan `?? ...` pra-observasi) tidak disentuh sama sekali. Verifikasi ulang `git status --short` dijalankan pada Langkah 6 untuk membuktikan hanya folder `audit_reports/observasi_ui_2b/` yang bertambah.

---

## 3. Status `FROZEN` & Atribut OS `IsReadOnly` (Area F)

Sumber otoritatif: `00_SYSTEMATRIBUT\frozen_list.txt` (baris 1–94) dan output `Get-Item` pada Langkah 1.

| Berkas dalam Ruang Lingkup | Baris di `frozen_list.txt` | Header Internal | Status `FROZEN` | `IsReadOnly` (OS) | `Length` (Byte) | `LastWriteTime` |
|---|---|---|---|---|---|---|
| `00_SYSTEMATRIBUT\frozen_list.txt` | — | — | BUKAN FROZEN | `False` | 3441 | `2026-10-10 20:06:27` |
| `frontend-v2\src\pages\PurchaseInvoicesPage.jsx` | Baris 73 | Override comments (baris 3–4) | **FROZEN** | `False` | 101081 | `2026-11-25 22:33:07` |
| `frontend-v2\src\components\SlipKlipPreviewModal.jsx` | Tidak ada | — | **TERBUKA** | `False` | 19473 | `2026-10-13 15:02:08` |
| `frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx` | Tidak ada | — | **TERBUKA** | `False` | 14336 | `2026-11-19 18:34:26` |
| `frontend-v2\src\api\purchase.js` | Baris 64 | `// [FULL FROZEN FILE]` (baris 1) | **FROZEN** | `False` | 7614 | `2026-10-13 14:56:12` |
| `frontend-v2\src\api\enums.js` | Baris 51 | `// [FULL FROZEN FILE]` (baris 1) | **FROZEN** | `False` | 4899 | `2026-08-30 20:17:36` |
| `routes\purchase_api.py` | Baris 40 | `# [FULL FROZEN FILE]` (baris 1) | **FROZEN** | `False` | 141046 | `2026-11-25 17:46:16` |
| `routes\report_pdf_api.py` | Baris 81 | — | **FROZEN** | `False` | 160444 | `2026-11-25 16:44:03` |
| `templates\slip_klip_nota_a5.html` | Tidak ada | — | **TERBUKA** | `False` | 11510 | `2026-10-13 13:43:17` |
| `migrations\runner.py` | Baris 7 | — | **FROZEN** (READ-ONLY DDL) | `True` | 175754 | `2026-10-30 17:01:22` |

---

## 4. Matriks Temuan Terverifikasi (Area A–F)

### Area A — Kontrak Diskon & Pajak Baris di Backend (`routes/purchase_api.py`)
| Sub-Item | Jalur / Lokasi | Fakta Terverifikasi | Status |
|---|---|---|---|
| Validasi Pydantic `InvoiceLineBody` | `routes/purchase_api.py:52-103` | Dipakai oleh `InvoiceBody` (baris 122) dan `InstantCashBody` (baris 226). `nominal: Decimal` (> 0 via `prevent_negative_money` baris 88-93); `nominal_diskon: Decimal = 0` (`>= 0` dan `< nominal` via `prevent_discount_overflow` baris 95-103). | **SELARAS** |
| Validasi Runtime `SOP-P2P-02B-09` (Tempo) | `routes/purchase_api.py:928-956` -> `_prepare_purchase_line_amounts_and_taxes` (`342-418`) | `nom_sen = to_sen(line.nominal)`, `diskon_sen = to_sen(line.nominal_diskon)`. Menegakkan `nom_sen > 0`, `diskon_sen >= 0`, `diskon_sen < nom_sen` (`net_sen > 0`), anti-duplikasi `tax_code_norm` (baris 363-376), maks 1 tarif `PPN` per baris (`ppn_count > 1` -> HTTP 400, baris 398-404), dan validasi `requires_pkp` (baris 387-391). | **SELARAS** |
| Validasi Runtime `SOP-P2P-02B-09` (Instant Cash) | `routes/purchase_api.py:2312-2340` -> `_prepare_purchase_line_amounts_and_taxes` (`342-418`) | Memanggil helper yang sama persis (`_prepare_purchase_line_amounts_and_taxes`) dengan `nom_sen = to_sen(line.nominal)` dan `diskon_sen = to_sen(line.nominal_diskon or 0)`. | **SELARAS** |
| Urutan Hitung DPP Bersih, Pajak, Total, & Satuan Sen | `routes/purchase_api.py:361, 406, 946-951, 963-998, 2330-2428` | `net_sen = nom_sen - diskon_sen`. Pajak dihitung dari `net_sen`: `calc_commercial_tax(net_sen, applied_rate_bp)` (baris 406). Header `purchase_invoices.total_before_tax` menyimpan jumlah `net_sen`; `total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen` (baris 951 & 2335). DB `purchase_invoice_lines` menyimpan `nominal = nom_sen` (bruto), `nominal_diskon = diskon_sen`, `diskon_id = line.diskon_id` (baris 985-991 & 2400-2421). | **SELARAS** |
| Dampak GL, Inventory, & Tax Ledger | `routes/purchase_api.py:1113-1246` & `2533-2659` | GL mendebit akun baris sebesar `net_sen + absorb_sen` (baris 1178 & 2590), mengkredit `akun_hutang` sebesar `total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen` (baris 1186 & 2597), `tax_ledger_entries.dpp_sen = net_sen` (baris 1235 & 2649), dan `execute_invoice_inventory_flow` menerima `nom_sen` & `diskon_sen` (baris 1125-1126 & 2545-2546). | **SELARAS** |
| Catatan Batas Scope ("COA Non-Item") | `routes/purchase_api.py:904-906, 2288-2290` & `PurchaseInvoicesPage.jsx:531, 564, 1751-1755` | Fakta saat ini: kedua jalur backend dan form frontend mewajibkan `inv_item_kode` (tidak ada bypass Master Item untuk beban/aset tetap), dan frontend mengirim `coa_kode: ''` untuk auto-resolve kategori item. Tidak dirancang perubahannya pada UI-2B. | **OUT OF SCOPE (TERCATAT)** |

### Area B — Preview UI, Prefill PO, Pajak, Instant Cash, & Tabel Baris (`PurchaseInvoicesPage.jsx`)
| Sub-Item | Lokasi | Fakta Terverifikasi | Status |
|---|---|---|---|
| `emptyLine` & `handlePoSelect` | `PurchaseInvoicesPage.jsx:80` & `328-341` | `emptyLine` belum punya field diskon (`nominal_diskon`, `diskon_tipe`, `diskon_nilai`). `handlePoSelect` memetakan `inv_item_kode`, `item_jenis`, `deskripsi`, `jumlah`, `satuan`, `harga_satuan`, `coa_kode`, `rab_komponen_kode`, `rab_ref_meta` tanpa menginisialisasi diskon. | **GAP UI-2B** |
| Kalkulasi Subtotal, Pajak (`calcTaxBpSen`), & Grand Total | `PurchaseInvoicesPage.jsx:470-492` & `1043-1081` | `subtotal` (baris 470) dan `lineNet` untuk `ppnNominal`, `pb1Nominal`, `whtNominal` (baris 474, 481, 488) dihitung murni dari `jumlah * harga_satuan` (bruto), belum dikurangi `nominal_diskon`. Footer ringkasan modal (baris 1043-1081) juga belum menampilkan `Total Bruto` / `Total Diskon`. | **GAP UI-2B** |
| Validasi & Payload `handleSave` | `PurchaseInvoicesPage.jsx:527-615` | Validasi baris (527-544) belum memeriksa diskon negatif atau diskon `>= nominal` bruto. `linesPayload` (556-573) tidak mengirim `nominal_diskon`. Header payload `createInstantCashPurchase` (576-594) & `createPurchaseInvoice` (597-613) tidak mengirim `nota_fisik_status` / `nota_fisik_catatan`. | **GAP UI-2B** |
| Pencocokan Mutasi Bank (`bsNominal`) Instant Cash | `PurchaseInvoicesPage.jsx:495-498, 514-524, 1082-1105, 1625-1641` | `instantCashDiff = totalTagihan - selectedBsNominal`, toleransi `<= 0.005` (`isInstantCashValid`). Jika diskon baris ditambahkan di UI, `totalTagihan` wajib dihitung dari `net` sen per baris (`nomSen - diskonSen`) dan pajak `calcTaxBpSen` dari `net` (selaras persis dengan backend `to_sen` + `_prepare_purchase_line_amounts_and_taxes`), agar `instantCashDiff` cocok dengan `verify_and_claim_bank_statement(..., nominal_sen=total)` di baris 2349. | **RISIKO PRESISI / SINKRONISASI** |
| Pemilih Pajak UI vs Anti-Duplikasi / Maks 1 PPN | `PurchaseInvoicesPage.jsx:114, 555, 1458-1559` | Menggunakan 3 dropdown `<select>` terpisah pada header: `ppn_rate_kode` (filter `jenis === 'PPN'`, disabled bila Non-PKP), `pb1_rate_kode` (filter `jenis === 'PB1'`), dan `wht_rate_kode` (filter `jenis === 'PPH'`). `activeTaxes = [ppn, pb1, wht].filter(Boolean)` (baris 555). Tidak berpotensi mengirim >1 tarif PPN atau kode duplikat. | **SELARAS** |
| Tata Letak Tabel Baris & Kolom `Komponen RAB` | `PurchaseInvoicesPage.jsx:1703-1855` | Tabel `whitespace-nowrap` dalam wrapper `overflow-auto`. Kolom aktif saat ini: `No` (44px), `Master Barang / Jasa` (min 240px), `Pembebanan Akun` (min 120px), `Komponen RAB` kondisional `showRabCol` (min 200px), `Keterangan` (min 150px), `Qty` (min 85px), `Satuan` (min 70px), `Harga Satuan` (min 130px), `Subtotal` (min 130px), `Hapus` (44px). Total min-width `1013px` (tanpa RAB) / `1213px` (dengan RAB). Penambahan kolom Diskon akan menambah lebar tabel saat `showRabCol=true` dan memicu horizontal scroll pada viewport sempit jika tidak dirancang ringkas. | **PERLU DESAIN LAYOUT** |

### Area C — Kontrak Nota Fisik (`BELUM`/`ADA`/`HILANG` + `nota_fisik_catatan`) di Backend & Template
| Sub-Item | Lokasi | Fakta Terverifikasi | Status |
|---|---|---|---|
| DDL `purchase_invoices` | `migrations/runner.py:1405-1407` | `nota_fisik_status TEXT NOT NULL DEFAULT 'BELUM' CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG'))`, `nota_fisik_catatan TEXT`. | **SIAP (3 STATUS)** |
| `UpdateNotaFisikRequest` & `update_invoice_nota_fisik` | `routes/purchase_api.py:131-141, 1418-1487` | Validasi `status` upper-trimmed ke `('BELUM', 'ADA', 'HILANG')` (422 Pydantic). Guard runtime (baris 1429-1430): `if status_clean == 'HILANG' and not catatan_clean: raise HTTPException(422, "Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG")`. Mengupdate `nota_fisik_status`, `nota_fisik_catatan`, serta menulis audit trail. | **LENGKAP** |
| `InvoiceBody` & `create_invoice` (`POST /purchase/invoices`) | `routes/purchase_api.py:119-120, 964-973` | **TIDAK SINKRON (TEMUAN HARD STOP):** `InvoiceBody` menerima `nota_fisik_status: str = 'BELUM'` dan `nota_fisik_catatan: str = ''`, tetapi **tidak ada validator** status maupun guard "`HILANG` wajib catatan". `create_invoice` langsung meng-INSERT kedua field ke DB: `'HILANG'` tanpa catatan lolos tersimpan, dan status invalid/lowercase memicu SQLite `CHECK` constraint error (500) alih-alih HTTP 422. | **CACAT SINKRONISASI BACKEND** |
| `InstantCashBody` & `create_instant_cash` (`POST /purchase/instant-cash`) | `routes/purchase_api.py:224-225, 2368-2396` | **TIDAK SINKRON (TEMUAN HARD STOP):** Sama seperti `create_invoice`, `InstantCashBody` menerima `nota_fisik_status` dan `nota_fisik_catatan`, tetapi **tidak ada validator** status maupun guard "`HILANG` wajib catatan"; `create_instant_cash` langsung meng-INSERT ke DB. | **CACAT SINKRONISASI BACKEND** |
| `get_purchase_slip_klip_data` & `print_purchase_slip_klip` | `routes/report_pdf_api.py:3195-3411` | `_purchase_slip_klip_context` mengirim `"nota_fisik_status": nota_status` (baris 3287), tetapi **tidak menyertakan `nota_fisik_catatan`** dan **tidak menghitung `hilang_count` / `belum_count`** (hanya `ada_count`, baris 3276-3277). | **GAP SLIP KLIP BACKEND** |
| `templates/slip_klip_nota_a5.html` | `templates/slip_klip_nota_a5.html:314-328` | Hanya memeriksa `{% if row.nota_fisik_status == 'ADA' %}` -> `☑`; selain itu (`BELUM` maupun `HILANG`) dirender sama persis sebagai kotak kosong `☐` dengan title `"Centang manual saat fisik diklip"`, dan `nota_fisik_catatan` tidak dirender. | **GAP TEMPLATE CETAK** |

### Area D — Peta Pemanggil & UI Nota Fisik Lintas Komponen
| Komponen / File | Lokasi | Fakta Terverifikasi | Status |
|---|---|---|---|
| `frontend-v2/src/api/purchase.js` | Baris 24–25 | `updatePurchaseInvoiceNotaFisik(kode, body)` memanggil `PATCH /purchase/invoices/${encodeURIComponent(kode)}/nota-fisik` dan membungkus response dengan `mapPurchaseInvoice`. | **SIAP** |
| `frontend-v2/src/api/enums.js` | Baris 1–122 | Belum memiliki konstanta enum `NOTA_FISIK_STATUS` (`BELUM`, `ADA`, `HILANG`). | **GAP ENUM** |
| `PurchaseInvoicesPage.jsx` — Filter Daftar | Baris 160, 186, 804–809 | Sudah memiliki 3 opsi dropdown filter: `BELUM`, `ADA`, `HILANG`. | **SIAP (3 STATUS)** |
| `PurchaseInvoicesPage.jsx` — Kolom Tabel Daftar | Baris 190–208, 670–693 | Kolom `nota_fisik_status` memakai checkbox biner `const isAda = (v === 'ADA')` (`Ada` vs `Belum`). `handleToggleRowNotaFisik` hanya mengirim `'ADA'` atau `'BELUM'` (dan mengosongkan `catatan: ''` saat uncheck). Status `'HILANG'` tampil sebagai `Belum` dan dapat tertimpa jika checkbox diklik! (`NOTA_FISIK_COLORS` di baris 72-76 belum dipakai di kolom). | **RISIKO TIMPA `'HILANG'`** |
| `PurchaseInvoicesPage.jsx` — Modal Detail Faktur | Baris 200-202, 860–876 | Hanya menampilkan checkbox biner `detailData.nota_fisik_status === 'ADA'` (`✔ Nota Fisik Ada` vs `Belum Ada`). Tidak ada tampilan/pilihan `'HILANG'`, tidak ada tampilan atau input `nota_fisik_catatan`, dan `setDetailData` di baris 201 & 223 tidak menyinkronkan `nota_fisik_catatan`. | **GAP UI-2B** |
| `PurchaseInvoicesPage.jsx` — Form Buat Faktur | Baris 112–118, 576–615 | Tidak menyediakan input `nota_fisik_status` / `nota_fisik_catatan` saat pembuatan faktur (mengandalkan default backend `'BELUM'`). | **BELUM TERSEDIA** |
| `SlipKlipPreviewModal.jsx` | Baris 74–107, 284, 330–345 | `handleTogglePhysicalStatus` bersifat biner: `nextStatus = currentStatus === 'ADA' ? 'BELUM' : 'ADA'`, dan mengirim `catatan: nextStatus === 'ADA' ? 'Diverifikasi langsung dari preview layar' : ''`. Pada baris `'HILANG'`, `isAda` bernilai `false`, sehingga di layar tampil `☐ Belum` dan di cetakan (`print:inline-block`) tampil `☐ BELUM`. Klik checkbox pada faktur `'HILANG'` langsung menimpa status `'HILANG'` menjadi `'ADA'` tanpa peringatan! | **RISIKO TINGGI TIMPA `'HILANG'`** |

### Area E — Tampilan Diskon & Nota Fisik di Hilir Cetak / Detail
| Komponen | Lokasi | Tampilan Diskon | Tampilan Nota Fisik |
|---|---|---|---|
| `PurchaseVoucherPreviewModal.jsx` | Baris 48–54, 160–163, 181–233 | **SUDAH MENDUKUNG DISKON:** Menghitung `totalBruto`, `totalDiskon`, `subtotal` (`dpp_net`), menampilkan sub-baris `Diskon: -Rp ... | Netto: Rp ...` bila `lineDiskon > 0` (baris 192-196), serta baris ringkasan `Total Bruto` dan `Diskon` bila `totalDiskon > 0` (baris 218-229). | **BELUM DUKUNG `'HILANG'`:** Baris 161-162 hanya `inv.nota_fisik_status === 'ADA' ? '✔ ADA' : 'BELUM'`. Status `'HILANG'` tampil `'BELUM'` dan `nota_fisik_catatan` tidak tampil. |
| Modal Detail Faktur (`PurchaseInvoicesPage.jsx`) | Baris 860–876, 894–937 | **SUDAH MENDUKUNG DISKON:** Menampilkan sub-baris `Diskon: -Rp ... | Netto: Rp ...` bila `lDiskon > 0` (baris 909-913), serta baris `Total Harga Kotor` dan `Potongan Diskon` di `<tfoot>` bila `total_diskon > 0` (baris 923-936). | **BELUM DUKUNG `'HILANG'`:** Baris 862-875 hanya checkbox biner `ADA` / `Belum Ada` dan tidak menampilkan `nota_fisik_catatan`. |

---

## 5. Peta Pemanggil Frontend (`Select-String`)

Output mentah lengkap (53 kecocokan) dimuat di `02_lampiran_frontend_ui_2b.md` §1. Ringkasan pemanggil di luar berkas penjualan (`SalesInvoicesPage.jsx`, `DirectSalesPage.jsx`, `CommercialInvoicePreviewModal.jsx`):
1. `frontend-v2/src/api/purchase.js:24`: Definisi `updatePurchaseInvoiceNotaFisik`.
2. `frontend-v2/src/pages/PurchaseInvoicesPage.jsx`: Pemanggil `updatePurchaseInvoiceNotaFisik` (baris 11, 194), filter/state/aksi `nota_fisik_status` & `nota_fisik_catatan` (baris 160, 186, 199, 201, 221, 223, 670, 687, 866, 868, 870, 871), pembacaan `nominal_diskon` pada Modal Detail (baris 897), serta pemanggil `<SlipKlipPreviewModal />` (baris 25, 1010).
3. `frontend-v2/src/components/SlipKlipPreviewModal.jsx`: Pemanggil `updatePurchaseInvoiceNotaFisik` (baris 5, 78) dan pembacaan/mutasi `nota_fisik_status` (baris 88, 90, 284, 336).
4. `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx`: Pembacaan `nominal_diskon` (baris 49, 184) dan `nota_fisik_status` (baris 161, 162).

---

## 6. Analisis Blast Radius & Opsi Keputusan untuk Tahap 2

### 6.1 Risiko Khusus yang Teridentifikasi
1. **Ketidaksinkronan Kontrak Backend Nota Fisik (Temuan Hard Stop #2):**
   `InvoiceBody` (`create_invoice`) dan `InstantCashBody` (`create_instant_cash`) sama-sama menerima `nota_fisik_status` dan `nota_fisik_catatan`, namun belum menegakkan normalisasi enum (`BELUM`/`ADA`/`HILANG`) dan guard "`HILANG` wajib catatan" seperti yang ditegakkan pada `UpdateNotaFisikRequest` + `update_invoice_nota_fisik` (HTTP 422).
2. **Penimpaan Tidak Sengaja Status `'HILANG'` oleh Checkbox Biner:**
   Baik `PurchaseInvoicesPage.jsx` (tabel daftar baris 670–693 & modal detail baris 860–876) maupun `SlipKlipPreviewModal.jsx` (baris 74–107, 330–345) merender status `'HILANG'` seolah `'BELUM'` (checkbox tidak tercentang). Mengklik checkbox tersebut langsung memanggil `PATCH .../nota-fisik` dengan status `'ADA'` dan menimpa catatan kronologi kehilangan.
3. **Presisi Kalkulasi Diskon UI vs Instant Cash (`bsNominal`) & Pembulatan Sen:**
   Backend menghitung `nom_sen = to_sen(nominal)`, `diskon_sen = to_sen(nominal_diskon)`, `net_sen = nom_sen - diskon_sen`, lalu `calc_commercial_tax(net_sen, bp)`. Di UI (`PurchaseInvoicesPage.jsx:470-498`), `subtotal`, `ppnNominal`, `pb1Nominal`, `whtNominal`, `totalTagihan`, dan `instantCashDiff` saat ini memakai bruto. Jika diskon ditambahkan dalam mode Persen (`%`) atau Nominal (`Rp`), kalkulasi UI wajib membulatkan `nominal_diskon` dan `net` konsisten ke presisi sen sebelum menghitung pajak dengan `calcTaxBpSen` dan mengirim `nominal_diskon` ke backend, agar tidak terjadi selisih 1 sen/Rupiah yang ditolak `verify_and_claim_bank_statement`.
4. **Kepadatan Kolom Tabel Baris Saat `showRabCol` Aktif:**
   Ketika proyek dipilih dan memiliki komponen RAB (`showRabCol = true`), lebar minimum tabel baris sudah mencapai `1213px`. Menambahkan kolom Diskon (Rp/% dan/atau Netto) harus menghindari pemotongan input `CurrencyInput` maupun label header.
5. **Ketidakkonsistenan Output Slip Klip & AP Voucher untuk `'HILANG'`:**
   `routes/report_pdf_api.py` (`_purchase_slip_klip_context`) belum mengirim `nota_fisik_catatan` dan `hilang_count`, `templates/slip_klip_nota_a5.html` belum membedakan `'HILANG'` dari `'BELUM'`, dan `PurchaseVoucherPreviewModal.jsx` masih merender `'HILANG'` sebagai `'BELUM'`.

### 6.2 Opsi Keputusan Tahap 2

#### Keputusan 1 — Penyelarasan Backend Nota Fisik pada `POST /purchase/invoices` & `POST /purchase/instant-cash`
- **Opsi 1A (Direkomendasikan — Konsistensi Penuh 3 Jalur):** Tambahkan validator terpusat pada `InvoiceBody` dan `InstantCashBody` (atau helper bersama yang dipakai juga oleh `UpdateNotaFisikRequest`) untuk menormalisasi `nota_fisik_status` (`BELUM`/`ADA`/`HILANG`, gagal -> HTTP 422), men-trim `nota_fisik_catatan`, serta menolak `'HILANG'` tanpa catatan dengan HTTP 422.
- **Opsi 1B (Minimal):** Biarkan `create_invoice` / `create_instant_cash` seperti sekarang dan hanya tambahkan guard jika form Create di UI ikut mengirim `nota_fisik_status` (tidak disarankan karena API publik tetap punya celah inkonsistensi).

#### Keputusan 2 — Model Input Diskon Baris pada `PurchaseInvoicesPage.jsx`
- **Opsi 2A (Direkomendasikan — Selaras `SalesInvoicesPage` / `InvoiceLineBody`):** Tambahkan kontrol diskon per baris dengan mode `Rp` / `%` (terkonversi ke `nominal_diskon` Rupiah bulat/sen valid `< nominal` bruto baris), tampilkan `Netto` baris, tampilkan ringkasan `Total Bruto` & `Potongan Diskon` di footer Create Modal, inisialisasi di `emptyLine` dan `handlePoSelect`, validasi di `handleSave` (`0 <= nominal_diskon < nominal`), dan hitung `subtotal` (DPP net), `calcTaxBpSen`, serta `instantCashDiff` dari `net` per baris.
- **Opsi 2B (Nominal Rupiah Saja):** Hanya input `CurrencyInput` `nominal_diskon` (Rp) tanpa toggle `%`, lebih hemat lebar kolom saat `showRabCol` aktif.

#### Keputusan 3 — Mekanisme UI 3-Status Nota Fisik (`BELUM` / `ADA` / `HILANG` + Catatan)
- **Opsi 3A (Direkomendasikan — Aman terhadap Penimpaan `'HILANG'`):**
  - Di `enums.js`: tambahkan `NOTA_FISIK_STATUS = { BELUM: 'BELUM', ADA: 'ADA', HILANG: 'HILANG' }`.
  - Di `PurchaseInvoicesPage.jsx` Tabel Daftar: tampilkan badge 3 status menggunakan `NOTA_FISIK_COLORS` (`BELUM` / `ADA` / `HILANG`) + tombol aksi cepat / modal ringkas untuk ubah status & catatan (tidak memakai checkbox biner untuk `'HILANG'`, atau mengunci checkbox saat `'HILANG'` dan mengarahkan ke editor status+catatan).
  - Di `PurchaseInvoicesPage.jsx` Modal Detail: sediakan pemilih 3 status (`BELUM`, `ADA`, `HILANG`) + textarea `nota_fisik_catatan` (wajib saat `HILANG`) + tombol simpan perubahan.
  - Di `SlipKlipPreviewModal.jsx`: tampilkan badge khusus untuk `'HILANG'` (non-checkbox agar tidak tertimpa klik biner, atau pemilih/konfirmasi jelas) dan sinkronkan `(kode, newStatus, newCatatan)` ke `onNotaStatusChanged`.
  - Di `PurchaseInvoicesPage.jsx` Form Buat Faktur: opsional tambahkan pemilih `nota_fisik_status` + `nota_fisik_catatan` di header (atau tetap default `'BELUM'` saat buat, lalu verifikasi pasca-buat).
- **Opsi 3B (Hanya Modal Detail untuk `'HILANG'`, Daftar/Slip Klip Read-Only Badge untuk `'HILANG'`):** Tabel daftar dan Slip Klip tetap punya toggle cepat hanya antara `BELUM <-> ADA` (jika status saat ini `'HILANG'`, tampilkan badge merah `HILANG` yang terkunci dari toggle 1-klik dan hanya bisa diubah lewat Modal Detail Faktur).

#### Keputusan 4 — Pembaruan Hilir Cetak (`PurchaseVoucherPreviewModal.jsx`, `report_pdf_api.py`, `slip_klip_nota_a5.html`)
- **Opsi 4A (Direkomendasikan):** Perbarui `PurchaseVoucherPreviewModal.jsx` agar merender status `'HILANG'` + `nota_fisik_catatan`; perbarui `_purchase_slip_klip_context` (`routes/report_pdf_api.py`) agar menyertakan `nota_fisik_catatan` dan `hilang_count`; perbarui `templates/slip_klip_nota_a5.html` & `SlipKlipPreviewModal.jsx` agar status `'HILANG'` tampil eksplisit (bukan kotak kosong `☐ BELUM`).
- **Opsi 4B:** Tunda perubahan backend `report_pdf_api.py` dan hanya perbaiki `PurchaseVoucherPreviewModal.jsx` + `SlipKlipPreviewModal.jsx` di frontend.

---

### 6.3 Daftar Eksplisit Berkas `FROZEN` yang Wajib Diminta Izin Pemilik Sebelum Tahap 3

Sebelum eksekusi Tahap 3 dimulai, otorisasi eksplisit dari pemilik wajib diminta untuk berkas-berkas berstatus `FROZEN` berikut (sesuai cakupan Opsi Keputusan Tahap 2 yang dipilih):

1. **`frontend-v2\src\pages\PurchaseInvoicesPage.jsx`** (`frozen_list.txt` baris 73, `IsReadOnly=False`) — Wajib untuk UI input diskon baris, kalkulasi DPP net / Instant Cash, pembaruan Modal Detail / Tabel Daftar 3-status nota fisik + catatan.
2. **`routes\purchase_api.py`** (`frozen_list.txt` baris 40, `IsReadOnly=False`) — Wajib jika Opsi 1A disetujui (penyelarasan validator `nota_fisik_status` & guard `'HILANG'` wajib catatan pada `InvoiceBody` / `InstantCashBody`, **tanpa** menyentuh `[FROZEN SECTION]` WHT logic & `_get_vendor_dp_balance_sen`).
3. **`frontend-v2\src\api\enums.js`** (`frozen_list.txt` baris 51, `IsReadOnly=False`) — Wajib jika menambahkan konstanta `NOTA_FISIK_STATUS` agar tidak hardcode string status di JSX.
4. **`routes\report_pdf_api.py`** (`frozen_list.txt` baris 81, `IsReadOnly=False`) — Wajib hanya jika Opsi 4A disetujui untuk menyertakan `nota_fisik_catatan` & `hilang_count` di `_purchase_slip_klip_context`.
5. **`frontend-v2\src\api\purchase.js`** (`frozen_list.txt` baris 64, `IsReadOnly=False`) — Saat ini `updatePurchaseInvoiceNotaFisik` sudah ada dan siap dipakai; izin hanya diperlukan bila kontrak mapper/param diubah (kemungkinan besar **tidak perlu diubah**).

*(Berkas `TERBUKA` yang tidak masuk `frozen_list.txt`: `SlipKlipPreviewModal.jsx`, `PurchaseVoucherPreviewModal.jsx`, `templates/slip_klip_nota_a5.html`. Berkas `migrations/runner.py` berstatus `FROZEN` + `IsReadOnly=True` dan **TIDAK perlu diubah** karena kolom `nominal_diskon`, `nota_fisik_status`, dan `nota_fisik_catatan` sudah ada di DDL aktif).*
