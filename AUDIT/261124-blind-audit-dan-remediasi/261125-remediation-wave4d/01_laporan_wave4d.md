# Laporan Eksekusi Wave 4D — Cetakan PDF Mutasi & Kontrak API/UI POS + Stocktake

## 1. Indeks Berkas & Klaim yang Dibuktikan

| Berkas / Bagian | Klaim yang Dibuktikan |
|---|---|
| `routes/report_pdf_api.py` (`_inventory_movement_context`, L1431-1536) | Klasifikasi eksplisit 5 jenis mutasi (`IN`, `OUT`, `TRANSFER`, `ADJ+`, `ADJ-`), fallback `lokasi` baris ke header `inv_movements.location_kode`, serta ekstraksi aman `link_01` untuk `TRANSFER` (`Lokasi Asal` / `Lokasi Tujuan` + format `asal -> tujuan`). |
| `routes/inventory_api.py` (`list_items` L408-439, `_is_paired_ghost_movement` L1370-1400, `list_stocktakes` L1656-1670) | Filter opsional `location_kode` pada `GET /inv/items` (backward-compatible), kolom terhitung `jumlah_item` ANSI-SQL pada `GET /inv/stocktakes`, serta syarat ketiadaan jurnal GL `source_type='inv_movements'` pada `_is_paired_ghost_movement`. |
| `frontend-v2/src/pages/DirectSalesPage.jsx` (L246-260, L389-395, L770-785) | Perbaikan blocker checkout `+ Item Bebas`, reload katalog berdasarkan `locationKode` saat `invEnabled`, serta pembacaan `item.stok_qty ?? item.stok_tersedia` dengan penyembunyian badge stok pada item `JASA`. |
| `frontend-v2/src/pages/InventoryStocktakePage.jsx` (L75-83, L292-363) | Sinkronisasi item per `form.location_kode`, tampil `—` untuk `Stok Sistem` & `Selisih (+/-)` saat lokasi belum dipilih, hapus tooltip agregat lama, dan perbarui catatan kaki sesuai perilaku backend. |
| `frontend-v2/src/api/inventory.js` (L18-26, tidak diubah) | `getInventoryItems(params = {})` sudah meneruskan `URLSearchParams(params)` secara backward-compatible (`GET('/inv/items?location_kode=...')`). |
| `tests/test_wave4d_pdf_and_ui_contracts.py` (L1-411) | Tes Zero-Contamination berbasis `_create_database` murni (0 `_seed_data`), 2 cabang, 2 lokasi (`LOC-A`, `LOC-B`), dan data sintetik non-konvensional. |
| [02_lampiran_kode_dan_test_wave4d.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave4d/02_lampiran_kode_dan_test_wave4d.md) | Kutipan verbatim utuh seluruh fungsi berubah, file uji penuh, serta output mentah penuh pytest Foto Sebelum dan Foto Sesudah. |

---

## 2. Verifikasi Integritas Database & Status Lock File (`Pra-Cek` & `Pasca-Cek`)

### A. SHA-256 `dbx\coffee - REMBRANDT.db`
- **Baseline:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Pra-Cek & Pasca-Cek (Output Mentah):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### B. Status `IsReadOnly` File Target (Output Mentah)
```text
FullName                                                                             IsReadOnly
--------                                                                             ----------
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py                              False
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py                               False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx             False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\InventoryStocktakePage.jsx      False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\inventory.js                      False
```

---

## 3. Bukti Kontrak `render_business_document` (`document.type`)

Dari pembacaan langsung `core/pdf_generator.py` (L134-147) dan `TEMPLATES/base_document.html` (L8), `render_business_document` **tidak** memiliki enum ketat atas `document.type`; `prepare_document_context` hanya mewajibkan `document.type` tidak kosong (`None` / `""`), dan template merendernya di footer kiri halaman:

```python
# core/pdf_generator.py L140-147
    document = _required_mapping(
        context.get("document"),
        ("type", "title", "number", "date", "status"),
        "document",
    )
    status = str(document["status"]).upper()
    if status not in _DOCUMENT_STATUSES:
        raise DocumentRenderError("document.status must be DRAFT, POSTED, or VOID")
```

```html
<!-- TEMPLATES/base_document.html L8 -->
    @page { size: A4 {% if document.orientation == 'landscape' or orientation == 'landscape' %}landscape{% else %}portrait{% endif %}; margin: {% if document.compact %}10mm 10mm 9mm{% elif document.orientation == 'landscape' or orientation == 'landscape' %}10mm 12mm 12mm 12mm{% else %}17mm 14mm 16mm{% endif %}; @bottom-left { content: "{{ document.type }} / {{ document.number }}"; font: 8pt Arial, sans-serif; color: #555; } @bottom-right { content: "Halaman " counter(page) " / " counter(pages); font: 8pt Arial, sans-serif; color: #555; } }
```

Nilai `document.type` yang dipakai pada `_inventory_movement_context`:
- `IN` -> `RECEIVING_NOTE`
- `OUT` -> `DELIVERY_NOTE`
- `TRANSFER` -> `TRANSFER_NOTE`
- `ADJ+` -> `STOCK_ADJUSTMENT_IN`
- `ADJ-` -> `STOCK_ADJUSTMENT_OUT`

---

## 4. Ringkasan Perubahan Bedah Backend & Frontend

1. **`routes/report_pdf_api.py` (`_inventory_movement_context`, L1431-1536)**:
   - Memetakan secara eksplisit seluruh 5 jenis mutasi (`IN`, `OUT`, `TRANSFER`, `ADJ+`, `ADJ-`) ke `(document.type, document.title, Jenis Mutasi)`.
   - Menambahkan parsing JSON aman pada `mov.get("link_01")` saat `jenis == "TRANSFER"` untuk membaca `target_location_kode`.
   - Mengisi `asal = r.get("location_kode") or mov.get("location_kode") or "-"` dan untuk `TRANSFER` dengan `target_location` mengisi kolom `lokasi` menjadi `f"{asal} -> {target_location}"`, serta menambahkan metadata `Lokasi Asal` dan `Lokasi Tujuan`.
2. **`routes/inventory_api.py`**:
   - `list_items` (L408-439): Menambahkan parameter `location_kode: Optional[str] = Query(None, max_length=100)`; jika non-kosong setelah `.strip()`, membatasi `LEFT JOIN inv_stock_balances` dengan `AND s.location_kode = ?`. Jika kosong/`None`, tetap menjumlahkan seluruh lokasi pada cabang aktif.
   - `_is_paired_ghost_movement` (L1370-1400): Memastikan baik movement kandidat maupun movement pasangan tidak memiliki baris pada `journal_header` dengan `source_type = 'inv_movements'`.
   - `list_stocktakes` (L1656-1670): Menambahkan subquery skalar ANSI-SQL `(SELECT COUNT(*) FROM inv_stocktake_lines l WHERE l.header_kode = s.kode AND l.branch_id = s.branch_id) AS jumlah_item`.
3. **`frontend-v2/src/pages/DirectSalesPage.jsx`**:
   - Menambahkan `useEffect` (L249-260) untuk memuat ulang `/inv/items?location_kode=...` saat `invEnabled` aktif dan `locationKode` berubah.
   - Mengganti validasi `if (!l.inv_item_kode && !l.coa_kode)` (L391) menjadi `if (!l.inv_item_kode && !String(l.keterangan || l.item_nama || '').trim())`.
   - Memperbarui badge stok kartu katalog (L775-784) menggunakan `item.stok_qty ?? item.stok_tersedia` dan menyembunyikan badge untuk item bertipe `JASA`.
4. **`frontend-v2/src/pages/InventoryStocktakePage.jsx`**:
   - Menambahkan `useEffect` (L75-83) memanggil `getInventoryItems({ location_kode: form.location_kode })` saat modal terbuka dan lokasi dipilih/diubah.
   - Menampilkan `—` pada kolom `Stok Sistem` dan `Selisih (+/-)` ketika `form.location_kode` belum dipilih; menampilkan `selItem.stok_qty` per lokasi tanpa tooltip peringatan agregat saat lokasi sudah dipilih (L295-341).
   - Memperbarui catatan kaki form (L361-363) agar selaras dengan aturan backend (defisit `-` masuk jurnal penyesuaian saat finalisasi; surplus `+` wajib via mutasi `IN` resmi).

---

## 5. Ringkasan Foto Sebelum vs Foto Sesudah (`pytest`)

- **Foto Sebelum** (`py -m pytest tests/test_wave4d_pdf_and_ui_contracts.py -v`, sebelum edit produksi): **4 failed**.
  - `test_movement_voucher_pdf_all_5_types_and_location_resolution`: `AssertionError: assert '-' == 'LOC-A'`
  - `test_list_items_location_filter_and_branch_isolation`: `AssertionError: assert 15.0 == 10.0`
  - `test_list_stocktakes_jumlah_item_and_branch_isolation`: `403` (fixture belum mendaftarkan `M-146` pada `module_registry` sebelum diperbaiki di langkah uji berikutnya; sebelum edit produksi, kolom `jumlah_item` juga belum ada di query).
  - `test_paired_ghost_movement_hardening`: `AssertionError: assert True is False` pada mutasi manual berjurnal.
- **Foto Sesudah** (`py -m pytest tests/test_wave4d_pdf_and_ui_contracts.py -v`, setelah perbaikan): **4 passed in 7.51s**.
  - Seluruh output mentah penuh terlampir di [02_lampiran_kode_dan_test_wave4d.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave4d/02_lampiran_kode_dan_test_wave4d.md).

---

## 6. Output Mentah Penuh `npm --prefix frontend-v2 run build`

```text
> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 918 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                               0.48 kB │ gzip:   0.32 kB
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
dist/assets/index-Dx3F5CUU.css                                                                                              214.97 kB │ gzip:  28.97 kB
dist/assets/index-CozqwIXh.js                                                                                             2,921.75 kB │ gzip: 649.49 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 3.40s
[PLUGIN_TIMINGS] JavaScript callbacks ran for 2.2s of this 3.3s build (66%).
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (174 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
```

---

## 7. Output Mentah `git status --short`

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
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M routes/direct_sales_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/report_pdf_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
```
