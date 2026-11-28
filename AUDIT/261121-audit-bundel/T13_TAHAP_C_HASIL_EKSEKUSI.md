# TIKET T-13 — TAHAP C (EKSEKUSI SURGICAL): SAPU BERSIH MINOR (`K-16`: `F-66`, `F-67`, `F-68`, `F-69`)

> **Status Eksekusi:** `SELESAI — ALL PASS (71/71 pytest)`  
> **Tanggal Eksekusi:** `2026-11-19`  
> **Keputusan Terkait:** `K-16` (`00_LOG_TEMUAN_DAN_KEPUTUSAN.md`)  
> **Temuan Ditutup:** `F-66`, `F-67`, `F-68`, `F-69` (`SELESAI`)

---

## 1. VERIFIKASI SERVER MATI, INTEGRITAS DB PRODUCTION, & OVERRIDE `[FULL FROZEN FILE]`

### A. Status Proses Aplikasi / Server
Pemeriksaan via PowerShell `Get-CimInstance Win32_Process`:
- Hanya ditemukan `PID 18716` (`python.exe` -> `run-jedi-language-server.py`, language server IDE).
- Tidak ada proses `run_coffee.pyw` maupun `uvicorn` yang berjalan (**0 proses server aplikasi aktif**).

### B. Integritas Hash SHA256 DB Production (`dbx\coffee - REMBRANDT.db`)
- **Baseline Pasca `T-12`:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **SHA256 Awal Sesi `T-13` Tahap C:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **SHA256 Akhir Pasca Eksekusi & `pytest`:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **Status:** **IDENTIK 100%** (0 byte termutasi pada `dbx\coffee - REMBRANDT.db`).

### C. Kepatuhan `ZERO-TOUCH` & Matriks Override `[FULL FROZEN FILE]` (`K-16`)
- **`ZERO-TOUCH` Terjaga 100%:** `frontend-v2/`, `migrations/runner.py`, dan `dbx\coffee - REMBRANDT.db` tidak disentuh sama sekali.
- **Zero DDL Change, ANSI-SQL Portabel (SQLite + PostgreSQL), Zero Hardcode, Zero Silent Fallback.**

| Berkas | Status `frozen_list.txt` | Penanda Override & Target Fungsi |
|---|---|---|
| `routes/contractor_billing_api.py` | Non-frozen | `_get_kwitansi_paid_map`, `get_project_billing_context`, `create_contractor_billing`, `update_contractor_billing_draft`, `post_contractor_billing`, `void_contractor_billing`, `delete_contractor_billing_draft`, `list_contractor_billings`, `post_retention_claim` (`_get_project_active_dp_sen` terverifikasi sudah terisolasi `branch_id`) |
| `payroll/repositories/payroll_payment_repo.py` | Non-frozen | `list_payments` |
| `core/settings_hygiene.py` | Non-frozen | Import `DB_DRIVER`, `_is_postgresql_conn`, `_table_exists` |
| `core/po_match_service.py` | `[FULL FROZEN FILE]` (`L87`) | `# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-13 K-16: Guard status/branch_id komitmen PO & realisasi invoice pada get_variance_report]` (`L315`) pada `get_variance_report` |
| `payroll/repositories/employee_repo.py` | `[FULL FROZEN FILE]` (`L12`) | `# [OVERRIDE FROZEN FILE: payroll/repositories/employee_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]` (`L92`, `L139`) pada `create` & `update` |
| `payroll/repositories/worker_repo.py` | `[FULL FROZEN FILE]` (`L13`) | `# [OVERRIDE FROZEN FILE: payroll/repositories/worker_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]` (`L119`, `L166`) pada `create` & `update` |
| `tests/test_t13_sapu_bersih.py` | File Uji Baru | 7 skenario uji terisolasi (`F-66`, `F-67`, `F-68`, `F-69`) |

---

## 2. RINGKASAN PERUBAHAN SURGICAL

1. **`F-66` & `F-69` Bagian 2 (`routes/contractor_billing_api.py`):**
   - `get_project_billing_context` (`L782-787`, `L989-990`): Men-SELECT `tgl_mulai, tgl_selesai` dari `cost_centers` (tanpa filter `branch_id` karena master proyek korporat lintas cabang) dan mengembalikan `"tanggal_mulai": cc.get("tgl_mulai") or ""` serta `"tanggal_selesai": cc.get("tgl_selesai") or ""` di payload `project`.
   - Verifikasi `_get_project_active_dp_sen` (`L368-396`): Sudah menerima `branch_id: Optional[int] = None` (`active_branch = branch_id if branch_id is not None else get_current_branch_id(c)`) dan memfilter `AND ph.branch_id = ?` di `L386`; definisi dan pemanggilnya tidak diubah.
   - `create_contractor_billing` (`L1086-1094`, `L1158-1161`): Menambahkan `AND branch_id = ?` dan `AND UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')` pada `prev_invoiced_bruto_row`; menambahkan `AND branch_id = ?` serta `AND UPPER(COALESCE(tipe, '')) = 'TERMIN'` pada `termin_count_row` (tetap menghitung dokumen `VOID` agar penomoran `termin_ke` pasca-void tidak bertabrakan); nomor draf `L1142-1145` tetap global tanpa filter `branch_id`.
   - `update_contractor_billing_draft` (`L1309`, `L1342-1351`): Menormalkan guard status dengan `(inv.get("status") or "").upper() != "DRAFT"` dan menambahkan `AND branch_id = ?` + `AND UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')` pada `prev_invoiced_bruto_row`.
   - Hardening `branch_id` & `UPPER(...)` di `_get_kwitansi_paid_map` (`L286-287`), `post_contractor_billing` (`L1534`), `post_retention_claim` (`L2601`), `void_contractor_billing` (`L1828-1840`, `L1850-1853`, `L1964-1967`, `L2016-2019`, `L2050-2053`, `L2186-2199`, `L2207-2211`, `L2241-2244`), `delete_contractor_billing_draft` (`L2322-2329`), dan `list_contractor_billings` (`L2370-2381`, `L2396`, `L2428-2431`).
2. **`F-67` 2A (`payroll/repositories/payroll_payment_repo.py`):**
   - `list_payments` (`L172-183`): Menghapus `JOIN payroll_payment_lines l ON l.header_kode=p.kode` dan `GROUP BY p.kode`, menggantinya dengan `AND EXISTS (SELECT 1 FROM payroll_payment_lines l WHERE l.header_kode=p.kode)` pada `WHERE` (ANSI-SQL portabel PostgreSQL tanpa duplikasi baris dan tanpa melanggar aturan kolom non-agregat `GROUP BY`).
3. **`F-67` 2B (`core/settings_hygiene.py`):**
   - Menambahkan import `DB_DRIVER` (`L27`), helper deteksi dialect `_is_postgresql_conn` (`L115-122`), dan pemisahan query `_table_exists` (`L125-137`) antara `information_schema.tables` (`table_schema = current_schema() AND table_name = ?`) untuk PostgreSQL dan `sqlite_master` untuk SQLite tanpa blok `try/except` SQL.
4. **`F-67` 2C & `F-69` Bagian 1 (`core/po_match_service.py`):**
   - `get_variance_report` (`L315-465`): Men-SELECT `branch_id` dari `rab_project` (`L330`), menambahkan `JOIN purchase_orders po ON po.kode = pol.header_kode` dengan `WHERE po.branch_id = ? AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')` pada `komitmen` (`L358-365`), serta menambahkan `COALESCE(pi.is_active, 1) = 1`, `pi.branch_id = ?`, dan `UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')` pada `realisasi` (`L375-381`).
5. **`F-68` (`payroll/repositories/employee_repo.py` & `payroll/repositories/worker_repo.py`):**
   - `EmployeeRepository.create` (`L92-135`) & `EmployeeRepository.update` (`L139-253`): Mengambil `branch_id` pada `SELECT existing` (`L144`), menghitung `target_branch_id` (`int(existing["branch_id"])` jika `> 0` else `get_current_branch_id(c)`), serta menyertakan `branch_id`, `updated_at`, dan `ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE` pada `personnel_tax_profiles`.
   - `WorkerRepository.create` (`L119-162`) & `WorkerRepository.update` (`L166-253`): Menggunakan pola yang identik dengan `target_branch_id` sehingga data baru selalu tersimpan dengan `branch_id` cabang aktif dan baris historis ber-`branch_id = 0` sembuh otomatis saat `update` tanpa mutasi DB Production.

---

## 3. BUKTI VERBATIM KODE PASCA-EDIT (UTUH TANPA PEMOTONGAN)

### 3.1 `routes/contractor_billing_api.py`

#### `_get_kwitansi_paid_map` (`L274-310`) & `_get_project_active_dp_sen` (`L368-396`, verifikasi tidak diubah)
```python
274: def _get_kwitansi_paid_map(
275:     c,
276:     branch_id: int,
277:     kw_kodes: Optional[List[str]] = None,
278: ) -> Dict[str, int]:
279:     """Hitung total pelunasan aktif (kas/bank/settlement/PPh + KWITANSI_DP_APPLY) per kwitansi.
280: 
281:     Amortisasi DP awal penerbitan ('KWITANSI_DP_AMORTIZATION') dikecualikan agar tidak
282:     memotong piutang netto (`nominal_tagihan_sen`) untuk kedua kalinya.
283:     """
284:     where_parts = [
285:         "ph.branch_id = ?",
286:         "UPPER(COALESCE(ph.status, '')) <> 'VOID'",
287:         "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
288:         "pl.link_01 IS NOT NULL",
289:         "pl.link_01 <> ''",
290:         "NOT ("
291:         "    COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
292:         "    OR (COALESCE(ph.anchor_1, '') = 'DP' "
293:         "        AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
294:         ")",
295:     ]
296:     params: list = [branch_id]
297:     if kw_kodes:
298:         placeholders = ",".join("?" for _ in kw_kodes)
299:         where_parts.append(f"pl.link_01 IN ({placeholders})")
300:         params.extend(kw_kodes)
301: 
302:     agg_rows = rows(c.execute(
303:         f"""SELECT pl.link_01 AS kw_kode, COALESCE(SUM(pl.nominal_alokasi), 0) AS paid_sen
304:             FROM payment_in_lines pl
305:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
306:             WHERE {" AND ".join(where_parts)}
307:             GROUP BY pl.link_01""",
308:         tuple(params),
309:     ).fetchall())
310:     return {r["kw_kode"]: int(r["paid_sen"] or 0) for r in agg_rows if r.get("kw_kode")}
```

```python
368: def _get_project_active_dp_sen(c, cust_kode: str, project_kode: str, branch_id: Optional[int] = None) -> int:
369:     """Menghitung total sisa uang muka (DP) aktif yang POSTED dan belum diamortisasi."""
370:     active_branch = branch_id if branch_id is not None else get_current_branch_id(c)
371:     dp_rows = rows(c.execute(
372:         """SELECT ph.nominal_total,
373:                   COALESCE((
374:                       SELECT SUM(pl.nominal_alokasi)
375:                       FROM payment_in_lines pl
376:                       LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
377:                       LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
378:                       WHERE pl.header_kode = ph.kode 
379:                         AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
380:                         AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
381:                         AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
382:                   ), 0) as allocated_sen
383:            FROM payment_in_header ph
384:            WHERE ph.anchor_1 = 'DP'
385:              AND UPPER(ph.status) = 'POSTED'
386:              AND ph.branch_id = ?
387:              AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
388:              AND (ph.customer_kode = ? OR ph.link_01 = ?)""",
389:         (active_branch, cust_kode, project_kode),
390:     ).fetchall())
391:     total_active = 0
392:     for dp in dp_rows:
393:         nom_tot = int(dp.get("nominal_total") or 0)
394:         nom_alloc = int(dp.get("allocated_sen") or 0)
395:         total_active += max(0, nom_tot - nom_alloc)
396:     return total_active
```

#### `get_project_billing_context` (`L766-1034`)
```python
766: @router.get("/api/sales/contractor-billings/project-context/{project_kode}")
767: def get_project_billing_context(
768:     project_kode: str,
769:     user: dict = Depends(get_current_user),
770: ):
771:     """
772:     Menyajikan data kontekstual proyek kontraktor:
773:     - Master Proyek (nilai_kontrak, customer, lokasi, no_ref_eksternal, coa pendapatan)
774:     - Master Customer (nama legal, npwp, alamat, kontak)
775:     - Saldo Uang Muka (DP) aktif yang POSTED
776:     - Rekapitulasi mutasi bank resmi penerimaan pembayaran proyek
777:     """
778:     with db() as c:
779:         branch_id = get_current_branch_id(c)
780: 
781:         # 1. Ambil Proyek (cost_centers)
782:         cc = row(c.execute(
783:             """SELECT kode, nama, keterangan, status, tgl_mulai, tgl_selesai,
784:                       nilai_kontrak, customer_kode, lokasi, no_ref_eksternal, anchor_1, branch_id
785:                FROM cost_centers
786:                WHERE kode = ?""", (project_kode,)
787:         ).fetchone())
788: 
789:         if not cc:
790:             raise HTTPException(404, f"Proyek '{project_kode}' tidak ditemukan.")
791: 
792:         cust_kode = cc.get("customer_kode") or ""
793:         cust = {}
794:         if cust_kode:
795:             cust = row(c.execute(
796:                 """SELECT kode, nama, kontak_nama, kontak_jabatan, alamat, kota, npwp, no_telp, email
797:                    FROM customers WHERE kode = ?""", (cust_kode,)
798:             ).fetchone()) or {}
799: 
800:         # 2. Hitung Sisa Uang Muka (DP) Aktif yang POSTED
801:         # payment_in_header anchor_1='DP', status='POSTED', tidak VOID
802:         dp_rows = rows(c.execute(
803:             """SELECT ph.kode, ph.tanggal, ph.nominal_total, ph.keterangan, ph.no_ref_eksternal,
804:                       ph.journal_kode, ph.link_02,
805:                       COALESCE((
806:                           SELECT SUM(pl.nominal_alokasi)
807:                           FROM payment_in_lines pl
808:                           LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
809:                           LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
810:                           WHERE pl.header_kode = ph.kode 
811:                             AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
812:                             AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
813:                             AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
814:                       ), 0) as allocated_sen
815:                FROM payment_in_header ph
816:                WHERE ph.anchor_1 = 'DP'
817:                  AND UPPER(ph.status) = 'POSTED'
818:                  AND ph.branch_id = ?
819:                  AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
820:                  AND (ph.customer_kode = ? OR ph.link_01 = ?)
821:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
822:             (branch_id, cust_kode, project_kode),
823:         ).fetchall())
824: 
825:         akun_dp = _resolve_dp_coa(c, required=False)
826:         active_dp_list = []
827:         total_active_dp_sen = 0
828:         total_active_dp_base_sen = 0
829:         total_active_dp_vat_sen = 0
830:         for dp in dp_rows:
831:             nom_tot = int(dp.get("nominal_total") or 0)
832:             nom_alloc = int(dp.get("allocated_sen") or 0)
833:             sisa_sen = max(0, nom_tot - nom_alloc)
834:             if sisa_sen > 0:
835:                 _dp_nom, dp_dpp_sen, _prev_base, sisa_base_sen = _resolve_dp_header_base_info(c, dp, akun_dp)
836:                 sisa_vat_sen = max(0, sisa_sen - sisa_base_sen)
837:                 total_active_dp_sen += sisa_sen
838:                 total_active_dp_base_sen += sisa_base_sen
839:                 total_active_dp_vat_sen += sisa_vat_sen
840:                 active_dp_list.append({
841:                     "kode": dp["kode"],
842:                     "tanggal": dp["tanggal"],
843:                     "ref": dp.get("no_ref_eksternal") or "-",
844:                     "keterangan": dp.get("keterangan") or "Uang Muka Proyek",
845:                     "nominal_total_sen": nom_tot,
846:                     "nominal_dpp_sen": dp_dpp_sen,
847:                     "allocated_sen": nom_alloc,
848:                     "sisa_sen": sisa_sen,
849:                     "sisa_base_sen": sisa_base_sen,
850:                     "sisa_vat_sen": sisa_vat_sen,
851:                 })
852: 
853:         # 3. Riwayat Mutasi Bank Resmi yang sudah POSTED untuk Proyek Tersebut
854:         # Jalur A: Pembayaran termin / faktur penjualan proyek (kecualikan amortisasi DP awal)
855:         termin_payments = rows(c.execute(
856:             """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
857:                       ph.no_ref_eksternal, pl.nominal_alokasi as nominal_sen,
858:                       COALESCE(pl.keterangan, ph.keterangan) as keterangan,
859:                       ba.bank_nama, ba.no_rekening
860:                FROM payment_in_lines pl
861:                JOIN payment_in_header ph ON ph.kode = pl.header_kode
862:                LEFT JOIN kwitansi kw ON kw.kode = pl.link_01
863:                LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode
864:                LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
865:                WHERE (kw.cost_center = ? OR si.cost_center = ?)
866:                  AND ph.branch_id = ?
867:                  AND UPPER(ph.status) = 'POSTED'
868:                  AND COALESCE(ph.anchor_1, '') <> 'DP'
869:                  AND COALESCE(pl.link_02, '') <> 'KWITANSI_DP_AMORTIZATION'
870:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
871:             (project_kode, project_kode, branch_id),
872:         ).fetchall())
873: 
874:         # Jalur B: Penerimaan Uang Muka (DP) yang POSTED
875:         dp_payments = rows(c.execute(
876:             """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
877:                       ph.no_ref_eksternal, ph.nominal_total as nominal_sen,
878:                       ph.keterangan as keterangan,
879:                       ba.bank_nama, ba.no_rekening
880:                FROM payment_in_header ph
881:                LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
882:                WHERE ph.anchor_1 = 'DP'
883:                  AND UPPER(ph.status) = 'POSTED'
884:                  AND ph.branch_id = ?
885:                  AND (ph.customer_kode = ? OR ph.link_01 = ?)
886:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
887:             (branch_id, cust_kode, project_kode),
888:         ).fetchall())
889: 
890:         seen_payments = set()
891:         payment_recap = []
892:         no_counter = 1
893: 
894:         # Masukkan DP terlebih dahulu
895:         for r_dp in dp_payments:
896:             k = r_dp["payment_kode"]
897:             if k not in seen_payments:
898:                 seen_payments.add(k)
899:                 b_name = r_dp.get("bank_nama") or r_dp.get("bank_account_kode") or "Bank Resmi"
900:                 b_rek = r_dp.get("no_rekening") or ""
901:                 bank_label = f"{b_name} (*{b_rek[-4:]})" if b_rek else b_name
902:                 payment_recap.append({
903:                     "no": no_counter,
904:                     "payment_kode": k,
905:                     "tanggal": r_dp["tanggal"],
906:                     "bank": bank_label,
907:                     "ref": r_dp.get("no_ref_eksternal") or "-",
908:                     "keterangan": r_dp.get("keterangan") or f"Uang Muka DP [{r_dp.get('no_ref_eksternal') or k}]",
909:                     "nilai_sen": int(r_dp.get("nominal_sen") or 0),
910:                 })
911:                 no_counter += 1
912: 
913:         # Masukkan pembayaran termin berikutnya
914:         for r_tp in termin_payments:
915:             k = r_tp["payment_kode"]
916:             if k not in seen_payments:
917:                 seen_payments.add(k)
918:                 b_name = r_tp.get("bank_nama") or r_tp.get("bank_account_kode") or "Bank Resmi"
919:                 b_rek = r_tp.get("no_rekening") or ""
920:                 bank_label = f"{b_name} (*{b_rek[-4:]})" if b_rek else b_name
921:                 payment_recap.append({
922:                     "no": no_counter,
923:                     "payment_kode": k,
924:                     "tanggal": r_tp["tanggal"],
925:                     "bank": bank_label,
926:                     "ref": r_tp.get("no_ref_eksternal") or "-",
927:                     "keterangan": r_tp.get("keterangan") or f"Pembayaran Termin [{r_tp.get('no_ref_eksternal') or k}]",
928:                     "nilai_sen": int(r_tp.get("nominal_sen") or 0),
929:                 })
930:                 no_counter += 1
931: 
932:         nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
933:         total_paid_bank_sen = sum(item["nilai_sen"] for item in payment_recap)
934:         remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_bank_sen)
935: 
936:         # 3b. Hitung Riwayat Akumulasi Termin yang sudah POSTED untuk Proyek Ini dari tabel kwitansi
937:         billed_termin_rows = rows(c.execute(
938:             """SELECT kode, tanggal, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
939:                       dp_potongan_sen, retensi_potongan_sen, dpp_sen, ppn_sen, nominal_tagihan_sen, link_02
940:                FROM kwitansi
941:                WHERE cost_center = ?
942:                  AND branch_id = ?
943:                  AND tipe IN ('TERMIN', 'LANGSUNG')
944:                  AND UPPER(status) = 'POSTED'
945:                ORDER BY tanggal ASC, kode ASC""",
946:             (project_kode, branch_id),
947:         ).fetchall())
948: 
949:         total_invoiced_bruto_sen = 0
950:         total_invoiced_netto_sen = 0
951:         total_dp_amortized_sen = 0
952:         total_dp_amortized_base_sen = 0
953:         total_dp_amortized_vat_sen = 0
954:         total_retention_accumulated_sen = 0
955:         cumulative_progres_persen = 0.0
956: 
957:         for b_row in billed_termin_rows:
958:             total_invoiced_bruto_sen += int(b_row.get("bruto_prestasi_sen") or 0)
959:             total_invoiced_netto_sen += int(b_row.get("nominal_tagihan_sen") or 0)
960:             row_dp_tot = int(b_row.get("dp_potongan_sen") or 0)
961:             total_dp_amortized_sen += row_dp_tot
962:             row_dp_base = row_dp_tot
963:             row_dp_vat = 0
964:             try:
965:                 b_snap = json.loads(b_row.get("link_02") or "{}") if isinstance(b_row.get("link_02"), str) else (b_row.get("link_02") or {})
966:                 b_calc = (b_snap.get("contractor_billing") or {}).get("calculator") or {}
967:                 if b_calc.get("dp_base_share_sen") is not None:
968:                     row_dp_base = int(b_calc["dp_base_share_sen"])
969:                     row_dp_vat = int(b_calc.get("dp_vat_share_sen") or max(0, row_dp_tot - row_dp_base))
970:             except Exception:
971:                 pass
972:             total_dp_amortized_base_sen += row_dp_base
973:             total_dp_amortized_vat_sen += row_dp_vat
974:             total_retention_accumulated_sen += int(b_row.get("retensi_potongan_sen") or 0)
975:             cumulative_progres_persen += float(b_row.get("progres_persen") or 0.0)
976: 
977:         remaining_contract_bruto_sen = max(0, nilai_kontrak_sen - total_invoiced_bruto_sen)
978:         remaining_progres_persen = max(0.0, 100.0 - cumulative_progres_persen)
979: 
980:         # Resolusi akun pendapatan proyek
981:         resolved_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
982: 
983:         return {
984:             "project": {
985:                 "kode": cc["kode"],
986:                 "nama": cc["nama"],
987:                 "keterangan": cc.get("keterangan") or "",
988:                 "status": cc.get("status") or "Aktif",
989:                 "tanggal_mulai": cc.get("tgl_mulai") or "",
990:                 "tanggal_selesai": cc.get("tgl_selesai") or "",
991:                 "nilai_kontrak_sen": nilai_kontrak_sen,
992:                 "customer_kode": cust_kode,
993:                 "lokasi": cc.get("lokasi") or "",
994:                 "no_ref_eksternal": cc.get("no_ref_eksternal") or "",
995:                 "anchor_1": cc.get("anchor_1") or "",
996:                 "resolved_revenue_coa": resolved_coa,
997:             },
998:             "customer": {
999:                 "kode": cust.get("kode") or cust_kode,
1000:                 "nama": cust.get("nama") or "-",
1001:                 "kontak_nama": cust.get("kontak_nama") or "",
1002:                 "kontak_jabatan": cust.get("kontak_jabatan") or "",
1003:                 "alamat": cust.get("alamat") or "",
1004:                 "kota": cust.get("kota") or "",
1005:                 "npwp": cust.get("npwp") or "",
1006:                 "no_telp": cust.get("no_telp") or "",
1007:             },
1008:             "active_dp_list": active_dp_list,
1009:             "total_active_dp_sen": total_active_dp_sen,
1010:             "total_active_dp_base_sen": total_active_dp_base_sen,
1011:             "total_active_dp_vat_sen": total_active_dp_vat_sen,
1012:             "payment_recap": payment_recap,
1013:             "total_paid_bank_sen": total_paid_bank_sen,
1014:             "remaining_contract_sen": remaining_contract_sen,
1015:             "billing_summary": {
1016:                 "nilai_kontrak_sen": nilai_kontrak_sen,
1017:                 "total_invoiced_bruto_sen": total_invoiced_bruto_sen,
1018:                 "total_invoiced_netto_sen": total_invoiced_netto_sen,
1019:                 "total_dp_amortized_sen": total_dp_amortized_sen,
1020:                 "total_dp_amortized_base_sen": total_dp_amortized_base_sen,
1021:                 "total_dp_amortized_vat_sen": total_dp_amortized_vat_sen,
1022:                 "total_retention_accumulated_sen": total_retention_accumulated_sen,
1023:                 "cumulative_progres_persen": round(cumulative_progres_persen, 2),
1024:                 "remaining_contract_bruto_sen": remaining_contract_bruto_sen,
1025:                 "remaining_progres_persen": round(remaining_progres_persen, 2),
1026:                 "total_posted_termin_count": len(billed_termin_rows),
1027:             },
1028:             "company_tax": {
1029:                 "status_pkp": str(get_setting(c, "status_pkp", "0") or "0").strip(),
1030:                 "pkp_effective_date": (get_setting(c, "pkp_effective_date", "") or "").strip(),
1031:                 "pkp_revoked_date": (get_setting(c, "pkp_revoked_date", "") or "").strip(),
1032:                 "company_ppn_tarif_bp": _resolve_company_ppn_tarif_bp(c),
1033:             },
1034:         }
```

#### `create_contractor_billing` (`L1039-1278`)
```python
1039: @router.post("/api/sales/contractor-billings")
1040: def create_contractor_billing(
1041:     body: ContractorBillingCreate,
1042:     user: dict = Depends(get_current_user),
1043: ):
1044:     """
1045:     Membuat draft usulan kwitansi termin kontraktor pada tabel mandiri kwitansi (DBV-87):
1046:     - kwitansi (status='DRAFT', tipe='TERMIN', link_02=JSON snapshot)
1047:     - Off-balance sheet: Belum membentuk jurnal GL hingga disahkan (POSTED)
1048:     """
1049:     with db() as c:
1050:         branch_id = get_current_branch_id(c)
1051:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
1052: 
1053:         # 1. Verifikasi Proyek & Klien
1054:         cc = row(c.execute(
1055:             """SELECT kode, nama, customer_kode, nilai_kontrak, lokasi, no_ref_eksternal, anchor_1
1056:                FROM cost_centers WHERE kode = ?""", (body.project_kode,)
1057:         ).fetchone())
1058:         if not cc:
1059:             raise HTTPException(404, f"Proyek '{body.project_kode}' tidak ditemukan.")
1060: 
1061:         cust_kode = body.customer_kode or cc.get("customer_kode")
1062:         if not cust_kode:
1063:             raise HTTPException(400, "Customer kode wajib diisi atau ditentukan pada Master Proyek.")
1064: 
1065:         cust = row(c.execute("SELECT kode, nama, npwp, alamat, kontak_nama, kontak_jabatan FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
1066:         if not cust:
1067:             raise HTTPException(404, f"Customer '{cust_kode}' tidak ditemukan.")
1068: 
1069:         # 2. Off-balance Sheet Draft (Sunken Flaw 9 Fix):
1070:         # Draf usulan opname termin belum menyentuh Buku Besar (GL), sehingga bebas diinput
1071:         # tanpa disandera oleh period lock. Period lock hanya ditegakkan saat pengesahan ke GL (Post).
1072: 
1073:         # 3. Hitung Kalkulator Moneter secara Presisi (Integer Sen)
1074:         nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
1075:         if nilai_kontrak_sen <= 0:
1076:             raise HTTPException(400, "Nilai kontrak proyek belum diisi pada Master Proyek (nilai_kontrak > 0).")
1077: 
1078:         if body.progres_persen <= 0:
1079:             raise HTTPException(400, "Bobot prestasi fisik pekerjaan harus lebih besar dari 0%.")
1080: 
1081:         bruto_sen = _calc_percent_of_sen(nilai_kontrak_sen, body.progres_persen)
1082:         if bruto_sen <= 0:
1083:             raise HTTPException(400, "Nilai bruto prestasi harus lebih besar dari 0.")
1084: 
1085:         # Guardrail Anti Over-Billing: Total pengajuan bruto tidak boleh melampaui sisa plafon nilai kontrak
1086:         prev_invoiced_bruto_row = c.execute(
1087:             """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) as total
1088:                FROM kwitansi
1089:                WHERE cost_center = ?
1090:                  AND branch_id = ?
1091:                  AND tipe IN ('TERMIN', 'LANGSUNG')
1092:                  AND UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')""",
1093:             (cc["kode"], branch_id),
1094:         ).fetchone()
1095:         prev_invoiced_bruto_sen = int(prev_invoiced_bruto_row["total"] if prev_invoiced_bruto_row else 0)
1096: 
1097:         remaining_plafon_bruto = max(0, nilai_kontrak_sen - prev_invoiced_bruto_sen)
1098:         if bruto_sen > remaining_plafon_bruto:
1099:             raise HTTPException(
1100:                 400,
1101:                 f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi sisa plafon nilai kontrak yang tersedia "
1102:                 f"({from_sen(remaining_plafon_bruto):,.2f}). Total pengajuan kumulatif (termasuk draf usulan aktif) tidak boleh melebihi nilai kontrak."
1103:             )
1104: 
1105:         dp_deduction_sen = max(0, int(body.dp_deduction_sen or 0))
1106:         if dp_deduction_sen > 0:
1107:             avail_dp_sen = _get_project_active_dp_sen(c, cust_kode, cc["kode"])
1108:             if dp_deduction_sen > avail_dp_sen:
1109:                 raise HTTPException(
1110:                     400,
1111:                     f"Potongan uang muka ({from_sen(dp_deduction_sen):,.2f}) melebihi saldo DP aktif yang tersedia "
1112:                     f"({from_sen(avail_dp_sen):,.2f}). Periksa kembali mutasi uang muka pelanggan."
1113:                 )
1114: 
1115:         retention_sen = max(0, int(body.retention_sen or 0))
1116:         dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
1117:             c,
1118:             body.tanggal,
1119:             cust_kode,
1120:             cc["kode"],
1121:             branch_id,
1122:             cust.get("npwp"),
1123:             bruto_sen,
1124:             dp_deduction_sen,
1125:             retention_sen,
1126:             bool(body.ppn_enabled),
1127:             body.ppn_tarif_bp,
1128:         )
1129: 
1130:         # 4. Selesaikan Akun Pendapatan Proyek (Zero-COA UI)
1131:         revenue_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
1132:         assert_leaf_coa(c, revenue_coa, "Akun Pendapatan Proyek")
1133: 
1134:         # 5. Selesaikan Akun Piutang Kontrol Global
1135:         ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
1136:         assert_leaf_coa(c, ar_coa, "Akun Piutang")
1137: 
1138:         # 6. Generate Nomor Dokumen Draf (Off-Balance Sheet, TANPA Membakar Nomor Urut Resmi KWT)
1139:         # Format: DFT-KWT-YYMM-XXX
1140:         yymm = datetime.strptime(body.tanggal, '%Y-%m-%d').strftime('%y%m')
1141:         prefix_draft = f"DFT-KWT-{yymm}-"
1142:         max_draft_row = c.execute(
1143:             "SELECT kode FROM kwitansi WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
1144:             (f"{prefix_draft}%",)
1145:         ).fetchone()
1146:         if max_draft_row and max_draft_row["kode"]:
1147:             try:
1148:                 last_seq = int(max_draft_row["kode"].split("-")[-1])
1149:                 next_seq = last_seq + 1
1150:             except Exception:
1151:                 next_seq = 1
1152:         else:
1153:             next_seq = 1
1154: 
1155:         inv_kode = f"{prefix_draft}{next_seq:03d}"
1156: 
1157:         # Hitung urutan termin_ke
1158:         termin_count_row = c.execute(
1159:             "SELECT COUNT(*) as cnt FROM kwitansi WHERE cost_center = ? AND branch_id = ? AND UPPER(COALESCE(tipe, '')) = 'TERMIN'",
1160:             (cc["kode"], branch_id),
1161:         ).fetchone()
1162:         termin_ke = (int(termin_count_row["cnt"]) if termin_count_row else 0) + 1
1163: 
1164:         mapped_dp_mode = _map_dp_mode(body.dp_deduction_mode)
1165: 
1166:         # 7. Bangun Snapshot JSON link_02
1167:         total_paid_recap_sen = sum(int(r.get("nilai_sen", 0)) for r in (body.payment_recap or []))
1168:         remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_recap_sen)
1169: 
1170:         snapshot_dict = {
1171:             "contractor_billing": {
1172:                 "version": "1.0",
1173:                 "project_kode": cc["kode"],
1174:                 "project_nama": cc["nama"],
1175:                 "spk_kontrak_no": body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1176:                 "bap_opname_no": body.bap_opname_no or "",
1177:                 "bap_tanggal": body.bap_tanggal or "",
1178:                 "pic_nama": body.pic_nama or "",
1179:                 "pic_jabatan": body.pic_jabatan or "Site Manager / PIC",
1180:                 "site_address": body.site_address or cc.get("lokasi") or "",
1181:                 "calculator": {
1182:                     "nilai_kontrak_sen": nilai_kontrak_sen,
1183:                     "bobot_progres_persen": body.progres_persen,
1184:                     "bruto_prestasi_sen": bruto_sen,
1185:                     "dp_deduction_mode": _unmap_dp_mode_to_ui(mapped_dp_mode),
1186:                     "dp_custom_percent": body.dp_custom_percent or 0.0,
1187:                     "dp_reference_kode": body.dp_reference_kode or "",
1188:                     "dp_deduction_sen": dp_deduction_sen,
1189:                     "dp_base_share_sen": dp_base_share_sen,
1190:                     "dp_vat_share_sen": dp_vat_share_sen,
1191:                     "retention_enabled": body.retention_enabled,
1192:                     "retention_persen": body.retention_persen or 0.0,
1193:                     "retention_sen": retention_sen,
1194:                     "dpp_sen": dpp_sen,
1195:                     "ppn_enabled": bool(body.ppn_enabled),
1196:                     "ppn_tarif_bp": ppn_tarif_bp,
1197:                     "ppn_sen": ppn_sen,
1198:                     "net_billing_sen": total_billing_sen,
1199:                 },
1200:                 "terbilang": terbilang_rupiah(total_billing_sen),
1201:             },
1202:             "payment_recap": body.payment_recap or [],
1203:             "total_paid_sen": total_paid_recap_sen,
1204:             "remaining_contract_sen": remaining_contract_sen,
1205:             "custom_notes": body.custom_notes or "",
1206:         }
1207:         link_02_json = json.dumps(snapshot_dict)
1208: 
1209:         # 8. INSERT ke tabel mandiri kwitansi dengan status DRAFT
1210:         keterangan_hdr = body.keterangan.strip() if body.keterangan else (
1211:             f"Draft Termin Fisik {body.progres_persen}% - {cc['nama']}"
1212:         )
1213: 
1214:         c.execute(
1215:             """INSERT INTO kwitansi (
1216:                 kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
1217:                 no_ref_eksternal, no_bap, tanggal_bap, kontak_nama, kontak_jabatan,
1218:                 lokasi, keterangan, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
1219:                 dp_mode, dp_potongan_persen, dp_potongan_sen,
1220:                 retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
1221:                 dpp_sen, ppn_enabled, tarif_bp, ppn_sen, no_faktur_pajak,
1222:                 nominal_tagihan_sen, nominal_cair_sen, status,
1223:                 branch_id, anchor_1, link_01, link_02, created_by
1224:             ) VALUES (
1225:                 ?, ?, ?, ?, 'TERMIN', ?,
1226:                 ?, ?, ?, ?, ?,
1227:                 ?, ?, ?, ?, ?,
1228:                 ?, ?, ?,
1229:                 ?, ?, ?, 0,
1230:                 ?, ?, ?, ?, ?,
1231:                 ?, ?, 'DRAFT',
1232:                 ?, 'KWITANSI_TERMIN', ?, ?, ?
1233:             )""",
1234:             (
1235:                 inv_kode, body.tanggal, cc["kode"], cust_kode, termin_ke,
1236:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1237:                 body.bap_opname_no or "",
1238:                 body.bap_tanggal or "",
1239:                 body.pic_nama or cust.get("kontak_nama") or "",
1240:                 body.pic_jabatan or cust.get("kontak_jabatan") or "Site Manager / PIC",
1241:                 body.site_address or cc.get("lokasi") or "",
1242:                 keterangan_hdr,
1243:                 nilai_kontrak_sen,
1244:                 body.progres_persen,
1245:                 bruto_sen,
1246:                 mapped_dp_mode,
1247:                 body.dp_custom_percent or 0.0,
1248:                 dp_deduction_sen,
1249:                 1 if body.retention_enabled else 0,
1250:                 body.retention_persen or 0.0,
1251:                 retention_sen,
1252:                 dpp_sen,
1253:                 1 if body.ppn_enabled else 0,
1254:                 ppn_tarif_bp if body.ppn_enabled else 0,
1255:                 ppn_sen,
1256:                 (body.no_faktur_pajak or "").strip(),
1257:                 total_billing_sen,
1258:                 total_billing_sen,
1259:                 branch_id,
1260:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1261:                 link_02_json,
1262:                 actor,
1263:             ),
1264:         )
1265: 
1266:         write_audit(c, table="kwitansi", record_id=inv_kode, action="INSERT", new_value={"kode": inv_kode, "status": "DRAFT"}, user=actor)
1267: 
1268:         return {
1269:             "status": "success",
1270:             "message": f"Draf usulan penagihan '{inv_kode}' berhasil dibuat (Status: DRAFT / Bebas Jurnal GL). Nomor urut resmi kwitansi (KWT-...) belum diterbitkan hingga dokumen disahkan ke GL.",
1271:             "kode": inv_kode,
1272:             "journal_kode": "",
1273:             "billing_status": "DRAFT",
1274:             "total_sen": total_billing_sen,
1275:             "dpp_sen": dpp_sen,
1276:             "ppn_sen": ppn_sen,
1277:             "progres_persen": body.progres_persen,
1278:         }
```

#### `update_contractor_billing_draft` (`L1283-1494`)
```python
1283: @router.put("/api/sales/contractor-billings/{kode}")
1284: def update_contractor_billing_draft(
1285:     kode: str,
1286:     body: ContractorBillingCreate,
1287:     user: dict = Depends(get_current_user),
1288: ):
1289:     """
1290:     Mengupdate data draft usulan kwitansi termin sebelum disahkan ke GL:
1291:     - Hanya diizinkan untuk dokumen berstatus DRAFT dan belum dijurnal pada tabel kwitansi.
1292:     - Menghindari penghapusan-lalu-buat-ulang yang membakar nomor.
1293:     """
1294:     with db() as c:
1295:         branch_id = get_current_branch_id(c)
1296:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
1297: 
1298:         inv = row(c.execute(
1299:             "SELECT * FROM kwitansi WHERE kode = ?",
1300:             (kode,),
1301:         ).fetchone())
1302: 
1303:         if not inv:
1304:             raise HTTPException(404, f"Draf kwitansi '{kode}' tidak ditemukan.")
1305:         if inv["branch_id"] != branch_id:
1306:             raise HTTPException(403, f"Draf kwitansi '{kode}' tidak ditemukan pada cabang aktif.")
1307: 
1308:         # Immutability Guard: Dokumen yang sudah POSTED dilarang diubah
1309:         if (inv.get("status") or "").upper() != "DRAFT" or (inv.get("journal_kode") and inv["journal_kode"].strip()):
1310:             raise HTTPException(
1311:                 400,
1312:                 f"Kwitansi '{kode}' telah disahkan ke GL (Status: {inv['status']}) dan tidak dapat diedit.",
1313:             )
1314: 
1315:         # 1. Verifikasi Proyek & Klien
1316:         cc = row(c.execute(
1317:             "SELECT kode, nama, customer_kode, nilai_kontrak, lokasi, no_ref_eksternal, anchor_1 FROM cost_centers WHERE kode = ?",
1318:             (body.project_kode,)
1319:         ).fetchone())
1320:         if not cc:
1321:             raise HTTPException(404, f"Proyek '{body.project_kode}' tidak ditemukan.")
1322: 
1323:         cust_kode = body.customer_kode or cc.get("customer_kode")
1324:         if not cust_kode:
1325:             raise HTTPException(400, "Customer kode wajib diisi atau ditentukan pada Master Proyek.")
1326: 
1327:         # 2. Off-balance Sheet Draft: Bebas direvisi tanpa period lock
1328: 
1329:         # 3. Hitung Kalkulator Moneter
1330:         nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
1331:         if nilai_kontrak_sen <= 0:
1332:             raise HTTPException(400, "Nilai kontrak proyek belum diisi pada Master Proyek (nilai_kontrak > 0).")
1333: 
1334:         if body.progres_persen <= 0:
1335:             raise HTTPException(400, "Bobot prestasi fisik pekerjaan harus lebih besar dari 0%.")
1336: 
1337:         bruto_sen = _calc_percent_of_sen(nilai_kontrak_sen, body.progres_persen)
1338:         if bruto_sen <= 0:
1339:             raise HTTPException(400, "Nilai bruto prestasi harus lebih besar dari 0.")
1340: 
1341:         # Guardrail Anti Over-Billing: Total pengajuan bruto tidak boleh melampaui sisa plafon nilai kontrak
1342:         prev_invoiced_bruto_row = c.execute(
1343:             """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) as total
1344:                FROM kwitansi
1345:                WHERE cost_center = ?
1346:                  AND branch_id = ?
1347:                  AND tipe IN ('TERMIN', 'LANGSUNG')
1348:                  AND UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')
1349:                  AND kode != ?""",
1350:             (cc["kode"], branch_id, kode),
1351:         ).fetchone()
1352:         prev_invoiced_bruto_sen = int(prev_invoiced_bruto_row["total"] if prev_invoiced_bruto_row else 0)
1353: 
1354:         remaining_plafon_bruto = max(0, nilai_kontrak_sen - prev_invoiced_bruto_sen)
1355:         if bruto_sen > remaining_plafon_bruto:
1356:             raise HTTPException(
1357:                 400,
1358:                 f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi sisa plafon nilai kontrak yang tersedia "
1359:                 f"({from_sen(remaining_plafon_bruto):,.2f}). Total pengajuan kumulatif (termasuk draf usulan aktif) tidak boleh melebihi nilai kontrak."
1360:             )
1361: 
1362:         dp_deduction_sen = max(0, int(body.dp_deduction_sen or 0))
1363:         if dp_deduction_sen > 0:
1364:             avail_dp_sen = _get_project_active_dp_sen(c, cust_kode, cc["kode"])
1365:             if dp_deduction_sen > avail_dp_sen:
1366:                 raise HTTPException(
1367:                     400,
1368:                     f"Potongan uang muka ({from_sen(dp_deduction_sen):,.2f}) melebihi saldo DP aktif yang tersedia "
1369:                     f"({from_sen(avail_dp_sen):,.2f}). Periksa kembali mutasi uang muka pelanggan."
1370:                 )
1371: 
1372:         retention_sen = max(0, int(body.retention_sen or 0))
1373:         dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
1374:             c,
1375:             body.tanggal,
1376:             cust_kode,
1377:             cc["kode"],
1378:             branch_id,
1379:             None,
1380:             bruto_sen,
1381:             dp_deduction_sen,
1382:             retention_sen,
1383:             bool(body.ppn_enabled),
1384:             body.ppn_tarif_bp,
1385:             fetch_cust_npwp=True,
1386:         )
1387: 
1388:         mapped_dp_mode = _map_dp_mode(body.dp_deduction_mode)
1389: 
1390:         # 4. Bangun Snapshot JSON link_02 baru
1391:         total_paid_recap_sen = sum(int(r.get("nilai_sen", 0)) for r in (body.payment_recap or []))
1392:         remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_recap_sen)
1393: 
1394:         snapshot_dict = {
1395:             "contractor_billing": {
1396:                 "version": "1.0",
1397:                 "project_kode": cc["kode"],
1398:                 "project_nama": cc["nama"],
1399:                 "spk_kontrak_no": body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1400:                 "bap_opname_no": body.bap_opname_no or "",
1401:                 "bap_tanggal": body.bap_tanggal or "",
1402:                 "pic_nama": body.pic_nama or "",
1403:                 "pic_jabatan": body.pic_jabatan or "Site Manager / PIC",
1404:                 "site_address": body.site_address or cc.get("lokasi") or "",
1405:                 "calculator": {
1406:                     "nilai_kontrak_sen": nilai_kontrak_sen,
1407:                     "bobot_progres_persen": body.progres_persen,
1408:                     "bruto_prestasi_sen": bruto_sen,
1409:                     "dp_deduction_mode": _unmap_dp_mode_to_ui(mapped_dp_mode),
1410:                     "dp_custom_percent": body.dp_custom_percent or 0.0,
1411:                     "dp_reference_kode": body.dp_reference_kode or "",
1412:                     "dp_deduction_sen": dp_deduction_sen,
1413:                     "dp_base_share_sen": dp_base_share_sen,
1414:                     "dp_vat_share_sen": dp_vat_share_sen,
1415:                     "retention_enabled": body.retention_enabled,
1416:                     "retention_persen": body.retention_persen or 0.0,
1417:                     "retention_sen": retention_sen,
1418:                     "dpp_sen": dpp_sen,
1419:                     "ppn_enabled": bool(body.ppn_enabled),
1420:                     "ppn_tarif_bp": ppn_tarif_bp,
1421:                     "ppn_sen": ppn_sen,
1422:                     "net_billing_sen": total_billing_sen,
1423:                 },
1424:                 "terbilang": terbilang_rupiah(total_billing_sen),
1425:             },
1426:             "payment_recap": body.payment_recap or [],
1427:             "total_paid_sen": total_paid_recap_sen,
1428:             "remaining_contract_sen": remaining_contract_sen,
1429:             "custom_notes": body.custom_notes or "",
1430:         }
1431:         link_02_json = json.dumps(snapshot_dict)
1432: 
1433:         keterangan_hdr = body.keterangan.strip() if body.keterangan else (
1434:             f"Draft Termin Fisik {body.progres_persen}% - {cc['nama']}"
1435:         )
1436: 
1437:         c.execute(
1438:             """UPDATE kwitansi
1439:                SET tanggal = ?, customer_kode = ?, cost_center = ?,
1440:                    no_ref_eksternal = ?, no_bap = ?, tanggal_bap = ?,
1441:                    kontak_nama = ?, kontak_jabatan = ?, lokasi = ?, keterangan = ?,
1442:                    nilai_kontrak_sen = ?, progres_persen = ?, bruto_prestasi_sen = ?,
1443:                    dp_mode = ?, dp_potongan_persen = ?, dp_potongan_sen = ?,
1444:                    retensi_enabled = ?, retensi_persen = ?, retensi_potongan_sen = ?,
1445:                    dpp_sen = ?, ppn_enabled = ?, tarif_bp = ?, ppn_sen = ?,
1446:                    no_faktur_pajak = ?, nominal_tagihan_sen = ?, nominal_cair_sen = ?,
1447:                    link_01 = ?, link_02 = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ?
1448:                WHERE kode = ?""",
1449:             (
1450:                 body.tanggal,
1451:                 cust_kode,
1452:                 cc["kode"],
1453:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1454:                 body.bap_opname_no or "",
1455:                 body.bap_tanggal or "",
1456:                 body.pic_nama or "",
1457:                 body.pic_jabatan or "Site Manager / PIC",
1458:                 body.site_address or cc.get("lokasi") or "",
1459:                 keterangan_hdr,
1460:                 nilai_kontrak_sen,
1461:                 body.progres_persen,
1462:                 bruto_sen,
1463:                 mapped_dp_mode,
1464:                 body.dp_custom_percent or 0.0,
1465:                 dp_deduction_sen,
1466:                 1 if body.retention_enabled else 0,
1467:                 body.retention_persen or 0.0,
1468:                 retention_sen,
1469:                 dpp_sen,
1470:                 1 if body.ppn_enabled else 0,
1471:                 ppn_tarif_bp if body.ppn_enabled else 0,
1472:                 ppn_sen,
1473:                 (body.no_faktur_pajak or "").strip(),
1474:                 total_billing_sen,
1475:                 total_billing_sen,
1476:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1477:                 link_02_json,
1478:                 actor,
1479:                 kode,
1480:             ),
1481:         )
1482: 
1483:         write_audit(c, table="kwitansi", record_id=kode, action="UPDATE", old_value=inv, user=actor)
1484: 
1485:         return {
1486:             "status": "success",
1487:             "message": f"Draf usulan penagihan '{kode}' berhasil diperbarui.",
1488:             "kode": kode,
1489:             "billing_status": "DRAFT",
1490:             "total_sen": total_billing_sen,
1491:             "dpp_sen": dpp_sen,
1492:             "ppn_sen": ppn_sen,
1493:             "progres_persen": body.progres_persen,
1494:         }
```

#### `post_contractor_billing` (`L1505-1777`)
```python
1505: @router.post("/api/sales/contractor-billings/{kode}/post")
1506: def post_contractor_billing(
1507:     kode: str,
1508:     body: Optional[PostContractorBillingBody] = None,
1509:     user: dict = Depends(get_current_user),
1510: ):
1511:     """
1512:     Mengesahkan Kwitansi Termin dari DRAFT ke Buku Besar (GL) pada tabel mandiri kwitansi (DBV-87):
1513:     Membukukan Jurnal Multilateral Komposit:
1514:     - (Dr) Piutang Usaha Proyek  (Net Tagihan Bersih)
1515:     - (Dr) Titipan Uang Muka    (Amortisasi Potongan DP, jika ada)
1516:     - (Dr) Piutang Retensi      (Potongan Jaminan Garansi, jika ada)
1517:     - (Cr) Pendapatan Proyek    (Bruto Nilai Prestasi Fisik Penuh)
1518:     Total Debet == Total Kredit (Zero-Sum Invariant).
1519:     """
1520:     with db() as c:
1521:         branch_id = get_current_branch_id(c)
1522:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
1523: 
1524:         # 1. Fetch Draf Kwitansi dari tabel kwitansi
1525:         inv = row(c.execute(
1526:             "SELECT * FROM kwitansi WHERE kode = ?",
1527:             (kode,),
1528:         ).fetchone())
1529: 
1530:         if not inv:
1531:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
1532:         if inv["branch_id"] != branch_id:
1533:             raise HTTPException(403, f"Kwitansi termin '{kode}' bukan milik cabang aktif.")
1534:         if (inv.get("status") or "").upper() in (TransactionStatus.VOID.value, "VOID"):
1535:             raise HTTPException(400, f"Kwitansi termin '{kode}' telah di-void dan tidak dapat diposting.")
1536:         if inv.get("journal_kode") and inv["journal_kode"].strip():
1537:             raise HTTPException(400, f"Kwitansi termin '{kode}' sudah diposting sebelumnya dengan jurnal '{inv['journal_kode']}'.")
1538: 
1539:         # 2. Period Lock Check
1540:         check_period_lock(c, inv["tanggal"])
1541: 
1542:         # 3. Ekstraksi Angka Moneter dari Kolom Fisik kwitansi
1543:         dp_deduction_sen = max(0, int(inv.get("dp_potongan_sen") or 0))
1544:         retention_sen = max(0, int(inv.get("retensi_potongan_sen") or 0))
1545:         ppn_tarif_bp = int(inv.get("tarif_bp") or _resolve_company_ppn_tarif_bp(c, inv.get("tanggal")))
1546: 
1547:         bruto_sen, dpp_sen, ppn_sen, total_billing_sen = _resolve_kwitansi_stored_totals(
1548:             inv, dp_deduction_sen, retention_sen
1549:         )
1550: 
1551:         # 4. Resolve Akun COA yang Terlibat
1552:         # a. Akun Piutang Usaha Proyek
1553:         akun_piutang = require_setting(c, "akun_piutang", "Piutang Usaha")
1554:         assert_leaf_coa(c, akun_piutang, "Akun Piutang (akun_piutang)")
1555: 
1556:         # b. Akun Pendapatan Proyek
1557:         cc = row(c.execute(
1558:             "SELECT kode, nama, anchor_1 FROM cost_centers WHERE kode = ?",
1559:             (inv["cost_center"],),
1560:         ).fetchone()) or {}
1561: 
1562:         revenue_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
1563:         assert_leaf_coa(c, revenue_coa, "Akun Pendapatan Proyek")
1564: 
1565:         # c. Akun Uang Muka Pelanggan (jika ada potongan DP)
1566:         akun_dp = _resolve_dp_coa(c, required=True) if dp_deduction_sen > 0 else None
1567: 
1568:         # d. Akun Piutang Retensi Proyek (jika ada retensi garansi)
1569:         akun_retensi = _resolve_retention_ar_coa(c) if retention_sen > 0 else None
1570: 
1571:         dp_plan = (
1572:             _plan_dp_amortization_splits(c, inv["customer_kode"], inv["cost_center"], branch_id, dp_deduction_sen, akun_dp)
1573:             if dp_deduction_sen > 0 and akun_dp
1574:             else {"allocations": [], "total_base_share": 0, "total_vat_share": 0}
1575:         )
1576:         total_dp_base_share = int(dp_plan["total_base_share"])
1577:         total_dp_vat_share = int(dp_plan["total_vat_share"])
1578:         if total_dp_vat_share > 0 and (not bool(inv.get("ppn_enabled")) or ppn_sen <= 0):
1579:             if is_pkp_effective_for_date(c, inv["tanggal"]):
1580:                 raise HTTPException(
1581:                     400,
1582:                     "Potongan uang muka berasal dari DP ber-PPN. Selama status PKP aktif pada tanggal penagihan, "
1583:                     "kwitansi termin wajib mengenakan PPN (ppn_enabled=True) sebelum disahkan ke Buku Besar."
1584:                 )
1585: 
1586:         # e. Akun Utang PPN Keluaran (hanya jika kwitansi mengenakan PPN)
1587:         akun_ppn = None
1588:         cust_npwp = ""
1589:         if ppn_sen > 0:
1590:             akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
1591:             assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")
1592:             cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
1593:             cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
1594:             assert_pkp_effective_for_date(c, inv["tanggal"])
1595:             # [FAIL-CLOSED UPSTREAM GATEKEEPING] Validasi kepatuhan NPWP pelanggan sebelum posting GL
1596:             assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=True)
1597: 
1598:         # 5. Bangun Baris Jurnal Komposit
1599:         # (Dr) Piutang Usaha: total_billing_sen (DPP sisa + PPN atas DPP sisa)
1600:         # (Dr) Titipan Uang Muka: total_dp_base_share (porsi pokok DP yang telah diakui; PPN DP sudah dicatat saat DP diterima)
1601:         # (Dr) Piutang Retensi: retention_sen (jika ada)
1602:         # (Cr) Pendapatan Proyek: bruto_sen
1603:         # (Cr) Utang PPN Keluaran: ppn_sen (jika ada)
1604:         # Total Debet == Total Kredit (Zero-Sum Invariant)
1605:         journal_lines = [
1606:             JournalLine(
1607:                 coa_kode=akun_piutang,
1608:                 debit=from_sen(total_billing_sen),
1609:                 keterangan=f"Hak Tagih Piutang Kwitansi Netto: {kode}",
1610:                 customer_kode=inv["customer_kode"],
1611:                 cost_center=inv["cost_center"],
1612:             )
1613:         ]
1614: 
1615:         if dp_deduction_sen > 0 and akun_dp:
1616:             if total_dp_base_share > 0:
1617:                 journal_lines.append(
1618:                     JournalLine(
1619:                         coa_kode=akun_dp,
1620:                         debit=from_sen(total_dp_base_share),
1621:                         keterangan=f"Amortisasi Potongan DP Kwitansi (pokok): {kode}",
1622:                         customer_kode=inv["customer_kode"],
1623:                         cost_center=inv["cost_center"],
1624:                     )
1625:                 )
1626: 
1627:         if retention_sen > 0 and akun_retensi:
1628:             journal_lines.append(
1629:                 JournalLine(
1630:                     coa_kode=akun_retensi,
1631:                     debit=from_sen(retention_sen),
1632:                     keterangan=f"Piutang Retensi Garansi Kwitansi: {kode}",
1633:                     customer_kode=inv["customer_kode"],
1634:                     cost_center=inv["cost_center"],
1635:                 )
1636:             )
1637: 
1638:         journal_lines.append(
1639:             JournalLine(
1640:                 coa_kode=revenue_coa,
1641:                 kredit=from_sen(bruto_sen),
1642:                 keterangan=f"Pengakuan Pendapatan Prestasi Fisik Proyek: {kode}",
1643:                 customer_kode=inv["customer_kode"],
1644:                 cost_center=inv["cost_center"],
1645:             )
1646:         )
1647: 
1648:         if ppn_sen > 0 and akun_ppn:
1649:             journal_lines.append(
1650:                 JournalLine(
1651:                     coa_kode=akun_ppn,
1652:                     kredit=from_sen(ppn_sen),
1653:                     keterangan=f"Utang PPN Keluaran Kwitansi: {kode}",
1654:                     customer_kode=inv["customer_kode"],
1655:                     cost_center=inv["cost_center"],
1656:                 )
1657:             )
1658: 
1659:         # 6. Validasi Moneter Balance (Debit == Kredit)
1660:         check_lines = [
1661:             {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
1662:             for l in journal_lines
1663:         ]
1664:         if not verify_journal_balance(check_lines):
1665:             raise HTTPException(400, "Jurnal komposit kwitansi termin tidak seimbang sebelum posting.")
1666: 
1667:         # 7. Terbitkan Nomor Urut Resmi Kwitansi (KWT-YYMM-XXXX)
1668:         official_kode = generate_kode(c, "kwitansi", transaction_date=inv["tanggal"])
1669: 
1670:         # 8. Eksekusi Pembukuan Jurnal ke GL
1671:         jnl_kode = write_journal(
1672:             c,
1673:             JournalPayload(
1674:                 tanggal=inv["tanggal"],
1675:                 no_dokumen=generate_kode(c, "journal", transaction_date=inv["tanggal"]),
1676:                 modul="PJ",
1677:                 keterangan=f"Sahkan Kwitansi Termin: {official_kode} (Draf: {kode}) — {inv['keterangan'] or cc.get('nama', '')}",
1678:                 source_type="kwitansi",
1679:                 source_kode=official_kode,
1680:                 customer_kode=inv["customer_kode"],
1681:                 cost_center=inv["cost_center"],
1682:                 lines=journal_lines,
1683:                 mata_uang_kode="IDR",
1684:                 kurs="1.00",
1685:                 created_by=actor,
1686:             ),
1687:         )
1688: 
1689:         # 9. Promosikan Draf Kwitansi menjadi Dokumen Sah Ber-Nomor Urut Resmi (official_kode)
1690:         new_spk = (body.spk_kontrak_no.strip() if body and body.spk_kontrak_no else None) or inv.get("no_ref_eksternal") or ""
1691:         new_bap = (body.bap_opname_no.strip() if body and body.bap_opname_no else None) or inv.get("no_bap") or ""
1692:         new_bap_tgl = (body.bap_tanggal.strip() if body and body.bap_tanggal else None) or inv.get("tanggal_bap") or ""
1693: 
1694:         c.execute(
1695:             """UPDATE kwitansi
1696:                SET kode = ?,
1697:                    status = 'POSTED',
1698:                    journal_kode = ?,
1699:                    no_ref_eksternal = ?,
1700:                    no_bap = ?,
1701:                    tanggal_bap = ?,
1702:                    posted_at = CURRENT_TIMESTAMP,
1703:                    posted_by = ?,
1704:                    link_01 = ?,
1705:                    updated_at = CURRENT_TIMESTAMP,
1706:                    updated_by = ?
1707:                WHERE kode = ?""",
1708:             (official_kode, jnl_kode, new_spk, new_bap, new_bap_tgl, actor, kode, actor, kode),
1709:         )
1710: 
1711:         if ppn_sen > 0:
1712:             record_tax_ledger_entry(c, {
1713:                 "no_dokumen": official_kode,
1714:                 "modul_sumber": "contractor_billing",
1715:                 "partner_kode": inv["customer_kode"] or "",
1716:                 "npwp_saat_transaksi": cust_npwp,
1717:                 "dpp_sen": dpp_sen,
1718:                 "tarif_bps": ppn_tarif_bp,
1719:                 "tax_nominal_sen": ppn_sen,
1720:                 "tax_jenis_kode": "PPN",
1721:                 "journal_kode": jnl_kode,
1722:             })
1723: 
1724:         # 10. Auto-Drain Saldo DP Aktif di Subledger (payment_in_lines)
1725:         if dp_deduction_sen > 0 and dp_plan["allocations"]:
1726:             for item in dp_plan["allocations"]:
1727:                 max_id_row = c.execute(
1728:                     "SELECT COALESCE(MAX(id), 0) as max_id FROM payment_in_lines WHERE header_kode = ?",
1729:                     (item["dp_kode"],),
1730:                 ).fetchone()
1731:                 next_line_id = (max_id_row["max_id"] if max_id_row else 0) + 1
1732: 
1733:                 c.execute(
1734:                     """INSERT INTO payment_in_lines (
1735:                         header_kode, id, sales_invoice_kode, nominal_alokasi,
1736:                         keterangan, branch_id, link_01, link_02
1737:                     ) VALUES (?, ?, NULL, ?, ?, ?, ?, ?)""",
1738:                     (
1739:                         item["dp_kode"],
1740:                         next_line_id,
1741:                         item["potong_ini"],
1742:                         f"Pemotongan DP Termin Kontraktor {official_kode}",
1743:                         branch_id,
1744:                         official_kode,
1745:                         "KWITANSI_DP_AMORTIZATION",
1746:                     ),
1747:                 )
1748: 
1749:                 if item["exhausted"]:
1750:                     c.execute(
1751:                         "UPDATE payment_in_header SET anchor_2 = 'APPLIED' WHERE kode = ?",
1752:                         (item["dp_kode"],),
1753:                     )
1754: 
1755:         write_audit(
1756:             c,
1757:             table="kwitansi",
1758:             record_id=official_kode,
1759:             action="UPDATE",
1760:             old_value={"draft_kode": kode, "status": "DRAFT"},
1761:             new_value={"official_kode": official_kode, "journal_kode": jnl_kode, "status": "POSTED"},
1762:             user=actor,
1763:         )
1764: 
1765:         return {
1766:             "status": "success",
1767:             "message": f"Kwitansi termin berhasil disahkan ke Buku Besar dengan Nomor Resmi '{official_kode}' (Jurnal GL: {jnl_kode}). "
1768:                        f"Piutang Usaha Netto {from_sen(total_billing_sen)}, Potongan DP {from_sen(dp_deduction_sen)}, "
1769:                        f"Retensi {from_sen(retention_sen)}, dan Pendapatan {from_sen(bruto_sen)} telah dibukukan.",
1770:             "kode": official_kode,
1771:             "draft_kode": kode,
1772:             "journal_kode": jnl_kode,
1773:             "billing_status": "POSTED",
1774:             "total_sen": total_billing_sen,
1775:             "net_billing_sen": total_billing_sen,
1776:             "bruto_sen": bruto_sen,
1777:         }
```

#### `void_contractor_billing` (`L1782-2283`)
```python
1782: @router.post("/api/sales/contractor-billings/{kode}/void")
1783: def void_contractor_billing(
1784:     kode: str,
1785:     body: VoidContractorBillingBody,
1786:     user: dict = Depends(get_current_user),
1787: ):
1788:     """
1789:     Membatalkan (VOID) kwitansi termin resmi (POSTED) dan membukukan jurnal pembalik komposit PSAK 72 pada tabel kwitansi.
1790:     - Menolak void jika ada pembayaran kas/bank aktif di payment_in_lines
1791:     - Memverifikasi period lock untuk tanggal void
1792:     - Membukukan Jurnal Pembalik Multilateral PSAK 72:
1793:         (Debet) Pendapatan Proyek (bruto)
1794:         (Kredit) Piutang Usaha Netto
1795:         (Kredit) Titipan Uang Muka (jika ada pemotongan DP)
1796:         (Kredit) Piutang Retensi (jika ada retensi)
1797:     - Memulihkan saldo subledger DP Klien di payment_in_lines & payment_in_header
1798:     - Memperbarui status kwitansi menjadi 'VOID' dan mencatat audit trail
1799:     """
1800:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
1801:     with db() as c:
1802:         branch_id = get_current_branch_id(c)
1803: 
1804:         # 1. Fetch dokumen kwitansi
1805:         inv = row(c.execute(
1806:             "SELECT * FROM kwitansi WHERE kode = ?",
1807:             (kode,),
1808:         ).fetchone())
1809: 
1810:         if not inv:
1811:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
1812: 
1813:         if inv["branch_id"] != branch_id:
1814:             raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")
1815: 
1816:         # Guard: Sudah di-void
1817:         if inv["status"] == "VOID" or inv["status"] == TransactionStatus.VOID.value:
1818:             raise HTTPException(400, f"Kwitansi termin '{kode}' sudah dibatalkan (VOID) sebelumnya.")
1819: 
1820:         if inv["status"] != "POSTED":
1821:             raise HTTPException(
1822:                 400,
1823:                 f"Hanya kwitansi termin resmi berstatus 'POSTED' yang dapat dibatalkan via VOID (Status: {inv['status']}). "
1824:                 "Untuk draf sementara (DFT-...), gunakan menu Hapus Draf.",
1825:             )
1826: 
1827:         # 2. Guard: Cek pelunasan kas/bank aktif dan alokasi DP lanjutan
1828:         active_settlement = c.execute(
1829:             """SELECT COUNT(*) as cnt FROM payment_in_lines pl
1830:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
1831:                WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
1832:                  AND ph.branch_id = ?
1833:                  AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
1834:                  AND NOT (
1835:                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
1836:                      OR (COALESCE(ph.anchor_1, '') = 'DP'
1837:                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
1838:                  )""",
1839:             (kode, kode, branch_id),
1840:         ).fetchone()["cnt"]
1841: 
1842:         if active_settlement > 0:
1843:             raise HTTPException(
1844:                 400,
1845:                 "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki transaksi pembayaran/pelunasan bank atau alokasi DP lanjutan yang aktif. "
1846:                 "Batalkan penerimaan pelunasan bank atau alokasi DP terlebih dahulu sebelum membatalkan kwitansi termin.",
1847:             )
1848: 
1849:         # Guard: Mutasi Bank (Bank Statements)
1850:         bank_stmt_count = c.execute(
1851:             "SELECT COUNT(*) as cnt FROM bank_statements WHERE ref_kode = ? AND branch_id = ?",
1852:             (kode, branch_id),
1853:         ).fetchone()["cnt"]
1854:         if bank_stmt_count > 0:
1855:             raise HTTPException(
1856:                 400,
1857:                 "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki mutasi bank aktif yang tertaut. "
1858:                 "Batalkan pelunasan Bank terlebih dahulu.",
1859:             )
1860: 
1861:         # 3. Validasi Period Lock untuk Tanggal Terbit Asli dan Tanggal Void
1862:         check_period_lock(c, str(inv["tanggal"])[:10])
1863:         tgl_void = (body.tanggal_void or "").strip() or get_current_date_str()
1864:         check_period_lock(c, tgl_void)
1865: 
1866:         # ── CABANG 1: Dokumen adalah Pencairan Retensi (tipe = 'RETENSI') ───
1867:         if inv["tipe"] == "RETENSI":
1868:             source_kw_kode = inv.get("source_kwitansi_kode") or inv.get("link_01") or ""
1869:             dpp_sen = int(inv.get("dpp_sen") or 0)
1870:             ppn_sen = int(inv.get("ppn_sen") or 0)
1871:             total_tagihan_sen = int(inv.get("nominal_tagihan_sen") or (dpp_sen + ppn_sen))
1872: 
1873:             # Resolve COA
1874:             ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
1875:             assert_leaf_coa(c, ar_coa, "Akun Piutang")
1876: 
1877:             retention_ar_coa = _resolve_retention_ar_coa(c)
1878: 
1879:             ppn_out_coa = None
1880:             if ppn_sen > 0:
1881:                 ppn_out_coa = require_setting(c, "akun_ppn_keluaran", "Utang PPN Keluaran")
1882:                 assert_leaf_coa(c, ppn_out_coa, "Akun Utang PPN Keluaran")
1883: 
1884:             # Jurnal Pembalik Retensi Simetris:
1885:             # (Dr) Piutang Retensi: dpp_sen (memulihkan saldo retensi di Neraca)
1886:             # (Dr) Utang PPN Keluaran: ppn_sen (jika ada)
1887:             # (Cr) Piutang Usaha: total_tagihan_sen (menghapus hak tagih retensi)
1888:             reversal_lines = [
1889:                 JournalLine(
1890:                     coa_kode=retention_ar_coa,
1891:                     debit=from_sen(dpp_sen),
1892:                     keterangan=f"Reversal Klaim Retensi: {kode} — Pemulihan Saldo Retensi",
1893:                     customer_kode=inv["customer_kode"],
1894:                 ),
1895:             ]
1896:             if ppn_sen > 0 and ppn_out_coa:
1897:                 reversal_lines.append(
1898:                     JournalLine(
1899:                         coa_kode=ppn_out_coa,
1900:                         debit=from_sen(ppn_sen),
1901:                         keterangan=f"Reversal PPN Retensi: {kode}",
1902:                         customer_kode=inv["customer_kode"],
1903:                     )
1904:                 )
1905:             reversal_lines.append(
1906:                 JournalLine(
1907:                     coa_kode=ar_coa,
1908:                     kredit=from_sen(total_tagihan_sen),
1909:                     keterangan=f"Reversal Piutang Retensi: {kode} — {body.alasan.strip()}",
1910:                     customer_kode=inv["customer_kode"],
1911:                 )
1912:             )
1913: 
1914:             # Validasi zero-sum jurnal pembalik
1915:             check_lines = [
1916:                 {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
1917:                 for l in reversal_lines
1918:             ]
1919:             if not verify_journal_balance(check_lines):
1920:                 raise HTTPException(400, "Jurnal pembalik pencairan retensi tidak seimbang.")
1921: 
1922:             # Bukukan Jurnal Pembalik ke GL
1923:             raw_rev_jnl = generate_kode(c, "journal", transaction_date=tgl_void)
1924:             rev_jnl_kode = write_journal(
1925:                 c,
1926:                 JournalPayload(
1927:                     tanggal=tgl_void,
1928:                     no_dokumen=raw_rev_jnl,
1929:                     modul="PJ",
1930:                     keterangan=f"Pembatalan (VOID) Klaim Retensi {kode} — {body.alasan.strip()}",
1931:                     source_type="reversal",
1932:                     source_kode=inv.get("journal_kode") or kode,
1933:                     reversal_of_kode=inv.get("journal_kode") or "",
1934:                     customer_kode=inv["customer_kode"],
1935:                     cost_center=inv["cost_center"],
1936:                     lines=reversal_lines,
1937:                     mata_uang_kode="IDR",
1938:                     kurs="1.00",
1939:                     created_by=actor,
1940:                 ),
1941:             )
1942: 
1943:             # Tandai jurnal asli sebagai VOID
1944:             if inv.get("journal_kode"):
1945:                 now_ts = get_current_time_str()
1946:                 c.execute(
1947:                     """UPDATE journal_header
1948:                        SET is_void = 1, void_at = ?, void_by = ?, void_reason = ?
1949:                        WHERE kode = ? AND is_void = 0""",
1950:                     (now_ts, actor, body.alasan.strip(), inv["journal_kode"]),
1951:                 )
1952: 
1953:             # Update kwitansi status menjadi VOID
1954:             c.execute(
1955:                 """UPDATE kwitansi
1956:                    SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
1957:                        void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
1958:                        updated_at = CURRENT_TIMESTAMP, updated_by = ?
1959:                    WHERE kode = ?""",
1960:                 (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
1961:             )
1962: 
1963:             # Reversal audit trail subledger pajak saat klaim retensi di-void
1964:             existing_tax_entries = rows(c.execute(
1965:                 "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'contractor_billing_retention' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
1966:                 (kode, branch_id)
1967:             ).fetchall())
1968:             for te in existing_tax_entries:
1969:                 record_tax_ledger_entry(c, {
1970:                     "no_dokumen": f"REV-{kode}",
1971:                     "modul_sumber": "contractor_billing_retention_void",
1972:                     "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
1973:                     "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
1974:                     "dpp_sen": -int(te["dpp_sen"]),
1975:                     "tarif_bps": int(te["tarif_bps"]),
1976:                     "tax_nominal_sen": -int(te["tax_nominal_sen"]),
1977:                     "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
1978:                     "branch_id": branch_id,
1979:                     "journal_kode": rev_jnl_kode,
1980:                     "link_01": rev_jnl_kode,
1981:                     "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
1982:                 }, allow_offset=True)
1983: 
1984:             # Pulihkan status kwitansi termin induk sumber agar dapat dicairkan kembali
1985:             if source_kw_kode:
1986:                 c.execute(
1987:                     "UPDATE kwitansi SET is_retensi_claimed = 0, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
1988:                     (actor, source_kw_kode),
1989:                 )
1990: 
1991:             write_audit(
1992:                 c,
1993:                 table="kwitansi",
1994:                 record_id=kode,
1995:                 action="UPDATE",
1996:                 old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
1997:                 new_value={"status": "VOID", "reversal_journal_kode": rev_jnl_kode, "void_reason": body.alasan.strip()},
1998:                 user=actor,
1999:             )
2000: 
2001:             return {
2002:                 "status": "success",
2003:                 "message": (
2004:                     f"Dokumen pencairan retensi '{kode}' berhasil dibatalkan (VOID). "
2005:                     f"Saldo retensi pada kwitansi termin '{source_kw_kode}' telah dipulihkan."
2006:                 ),
2007:                 "kode": kode,
2008:                 "status_billing": "VOID",
2009:                 "reversal_journal_kode": rev_jnl_kode,
2010:                 "source_invoice_kode": source_kw_kode,
2011:             }
2012: 
2013:         # ── CABANG 2: Dokumen adalah Kwitansi Termin Biasa ('TERMIN' / 'LANGSUNG') ──
2014:         # Guard: Cek apakah retensi kwitansi termin ini sudah dicairkan dan klaimnya masih aktif
2015:         if int(inv.get("is_retensi_claimed") or 0) == 1:
2016:             active_ret_claim = c.execute(
2017:                 "SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID'",
2018:                 (kode, branch_id),
2019:             ).fetchone()
2020:             if active_ret_claim:
2021:                 ret_claim_kode = active_ret_claim["kode"]
2022:                 raise HTTPException(
2023:                     400,
2024:                     f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena retensinya telah dicairkan "
2025:                     f"pada dokumen '{ret_claim_kode}'. "
2026:                     f"Batalkan terlebih dahulu dokumen klaim retensi '{ret_claim_kode}' sebelum membatalkan kwitansi termin ini."
2027:                 )
2028: 
2029:         dp_deduction_sen = max(0, int(inv.get("dp_potongan_sen") or 0))
2030:         retention_sen = max(0, int(inv.get("retensi_potongan_sen") or 0))
2031: 
2032:         bruto_sen, dpp_sen, ppn_sen, total_billing_sen = _resolve_kwitansi_stored_totals(
2033:             inv, dp_deduction_sen, retention_sen
2034:         )
2035: 
2036:         # 5. Resolve Akun COA yang terlibat (persis seperti saat posting)
2037:         akun_piutang = require_setting(c, "akun_piutang", "Piutang Usaha")
2038:         assert_leaf_coa(c, akun_piutang, "Akun Piutang (akun_piutang)")
2039: 
2040:         cc = row(c.execute(
2041:             "SELECT anchor_1 FROM cost_centers WHERE kode = ?", (inv["cost_center"],)
2042:         ).fetchone()) if inv["cost_center"] else None
2043:         revenue_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1") if cc else None)
2044:         assert_leaf_coa(c, revenue_coa, "Akun Pendapatan Proyek")
2045: 
2046:         akun_dp = _resolve_dp_coa(c, required=True) if dp_deduction_sen > 0 else None
2047: 
2048:         akun_retensi = _resolve_retention_ar_coa(c) if retention_sen > 0 else None
2049: 
2050:         existing_dp_tax_entries = rows(c.execute(
2051:             "SELECT * FROM tax_ledger_entries WHERE modul_sumber = 'customer_dp_apply' AND link_01 = ? AND branch_id = ? AND (no_dokumen NOT LIKE 'REV-%')",
2052:             (kode, branch_id),
2053:         ).fetchall())
2054:         if existing_dp_tax_entries:
2055:             dp_vat_rev_sen = min(
2056:                 max(sum(-int(te["tax_nominal_sen"] or 0) for te in existing_dp_tax_entries), 0),
2057:                 dp_deduction_sen,
2058:             )
2059:             dp_base_rev_sen = dp_deduction_sen - dp_vat_rev_sen
2060:         else:
2061:             dp_vat_rev_sen = 0
2062:             dp_base_rev_sen = dp_deduction_sen
2063:             if inv.get("journal_kode") and akun_dp:
2064:                 posted_dp_row = row(c.execute(
2065:                     "SELECT COALESCE(SUM(debit), 0) AS dp_dr FROM journal_lines WHERE header_kode = ? AND coa_kode = ?",
2066:                     (inv["journal_kode"], akun_dp),
2067:                 ).fetchone())
2068:                 if posted_dp_row and int(posted_dp_row.get("dp_dr") or 0) > 0:
2069:                     dp_base_rev_sen = int(posted_dp_row["dp_dr"])
2070: 
2071:         akun_ppn = None
2072:         if ppn_sen > 0 or dp_vat_rev_sen > 0:
2073:             akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
2074:             assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")
2075: 
2076:         # 6. Susun Baris Jurnal Pembalik PSAK 72 (Reversal Entry)
2077:         # (Debet)  Pendapatan Proyek: bruto_sen
2078:         # (Debet)  Utang PPN Keluaran: ppn_sen (jika ada)
2079:         # (Kredit) Piutang Usaha Netto: total_billing_sen (DPP + PPN)
2080:         # (Kredit) Uang Muka Pelanggan: dp_base_rev_sen
2081:         # (Kredit) Utang PPN Keluaran: dp_vat_rev_sen (reversal offset PPN DP PKP)
2082:         # (Kredit) Piutang Retensi: retention_sen
2083:         reversal_lines = [
2084:             JournalLine(
2085:                 coa_kode=revenue_coa,
2086:                 debit=from_sen(bruto_sen),
2087:                 keterangan=f"Reversal Pendapatan Proyek: {kode} — {body.alasan.strip()}",
2088:                 customer_kode=inv["customer_kode"],
2089:                 cost_center=inv["cost_center"],
2090:             ),
2091:         ]
2092: 
2093:         if ppn_sen > 0 and akun_ppn:
2094:             reversal_lines.append(
2095:                 JournalLine(
2096:                     coa_kode=akun_ppn,
2097:                     debit=from_sen(ppn_sen),
2098:                     keterangan=f"Reversal Utang PPN Keluaran Kwitansi: {kode}",
2099:                     customer_kode=inv["customer_kode"],
2100:                     cost_center=inv["cost_center"],
2101:                 )
2102:             )
2103: 
2104:         reversal_lines.append(
2105:             JournalLine(
2106:                 coa_kode=akun_piutang,
2107:                 kredit=from_sen(total_billing_sen),
2108:                 keterangan=f"Reversal Piutang Kwitansi Netto: {kode}",
2109:                 customer_kode=inv["customer_kode"],
2110:                 cost_center=inv["cost_center"],
2111:             )
2112:         )
2113: 
2114:         if dp_deduction_sen > 0 and akun_dp:
2115:             if dp_base_rev_sen > 0:
2116:                 reversal_lines.append(
2117:                     JournalLine(
2118:                         coa_kode=akun_dp,
2119:                         kredit=from_sen(dp_base_rev_sen),
2120:                         keterangan=f"Reversal Pemotongan DP Kwitansi (pokok): {kode}",
2121:                         customer_kode=inv["customer_kode"],
2122:                         cost_center=inv["cost_center"],
2123:                     )
2124:                 )
2125:             if dp_vat_rev_sen > 0 and akun_ppn:
2126:                 reversal_lines.append(
2127:                     JournalLine(
2128:                         coa_kode=akun_ppn,
2129:                         kredit=from_sen(dp_vat_rev_sen),
2130:                         keterangan=f"Reversal Offset PPN Amortisasi DP Kwitansi: {kode}",
2131:                         customer_kode=inv["customer_kode"],
2132:                         cost_center=inv["cost_center"],
2133:                     )
2134:                 )
2135: 
2136:         if retention_sen > 0 and akun_retensi:
2137:             reversal_lines.append(
2138:                 JournalLine(
2139:                     coa_kode=akun_retensi,
2140:                     kredit=from_sen(retention_sen),
2141:                     keterangan=f"Reversal Piutang Retensi: {kode}",
2142:                     customer_kode=inv["customer_kode"],
2143:                     cost_center=inv["cost_center"],
2144:                 )
2145:             )
2146: 
2147:         # Validasi zero-sum jurnal pembalik
2148:         check_lines = [
2149:             {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
2150:             for l in reversal_lines
2151:         ]
2152:         if not verify_journal_balance(check_lines):
2153:             raise HTTPException(400, "Jurnal pembalik kwitansi tidak seimbang (Debit != Kredit).")
2154: 
2155:         # 7. Bukukan Jurnal Pembalik ke GL
2156:         rev_jnl_kode = write_journal(
2157:             c,
2158:             JournalPayload(
2159:                 tanggal=tgl_void,
2160:                 no_dokumen=generate_kode(c, "journal", transaction_date=tgl_void),
2161:                 modul="PJ",
2162:                 keterangan=f"Pembatalan (VOID) Kwitansi Termin {kode} — {body.alasan.strip()}",
2163:                 source_type="reversal",
2164:                 source_kode=inv.get("journal_kode") or kode,
2165:                 reversal_of_kode=inv.get("journal_kode") or "",
2166:                 customer_kode=inv["customer_kode"],
2167:                 cost_center=inv["cost_center"],
2168:                 lines=reversal_lines,
2169:                 mata_uang_kode="IDR",
2170:                 kurs="1.00",
2171:                 created_by=actor,
2172:             ),
2173:         )
2174: 
2175:         # Tandai jurnal asli sebagai VOID jika ada
2176:         if inv.get("journal_kode"):
2177:             now_ts = get_current_time_str()
2178:             c.execute(
2179:                 """UPDATE journal_header
2180:                    SET is_void = 1, void_at = ?, void_by = ?, void_reason = ?
2181:                    WHERE kode = ? AND is_void = 0""",
2182:                 (now_ts, actor, body.alasan.strip(), inv["journal_kode"]),
2183:             )
2184: 
2185:         # 8. Pemulihan Subledger Uang Muka (DP) Klien (Amortisasi Penerbitan)
2186:         affected_dp_rows = rows(c.execute(
2187:             """SELECT DISTINCT pl.header_kode
2188:                FROM payment_in_lines pl
2189:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
2190:                WHERE (pl.link_01 = ? OR pl.sales_invoice_kode = ?)
2191:                  AND ph.branch_id = ?
2192:                  AND ph.anchor_1 = 'DP'
2193:                  AND (
2194:                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2195:                      OR (COALESCE(ph.anchor_1, '') = 'DP'
2196:                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2197:                  )""",
2198:             (kode, kode, branch_id),
2199:         ).fetchall())
2200: 
2201:         affected_headers = [r["header_kode"] for r in affected_dp_rows]
2202: 
2203:         if affected_headers:
2204:             # Pertahankan baris payment_in_lines sebagai jejak audit non-destructive;
2205:             # status kwitansi yang kini 'VOID' mengecualikan amortisasi pada seluruh agregasi saldo DP.
2206:             for dp_hdr_kode in affected_headers:
2207:                 c.execute(
2208:                     "UPDATE payment_in_header SET anchor_2 = 'OPEN' "
2209:                     "WHERE kode = ? AND branch_id = ? AND UPPER(COALESCE(status, '')) <> 'VOID' AND COALESCE(anchor_2, '') <> 'RESOLVED'",
2210:                     (dp_hdr_kode, branch_id),
2211:                 )
2212: 
2213:         # Reversal audit trail subledger pajak pemotongan DP saat kwitansi termin di-void
2214:         for te in existing_dp_tax_entries:
2215:             record_tax_ledger_entry(c, {
2216:                 "no_dokumen": f"REV-{te['no_dokumen']}",
2217:                 "modul_sumber": "customer_dp_apply_void",
2218:                 "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
2219:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
2220:                 "dpp_sen": -int(te["dpp_sen"]),
2221:                 "tarif_bps": int(te["tarif_bps"]),
2222:                 "tax_nominal_sen": -int(te["tax_nominal_sen"]),
2223:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
2224:                 "branch_id": branch_id,
2225:                 "journal_kode": rev_jnl_kode,
2226:                 "link_01": rev_jnl_kode,
2227:                 "link_02": json.dumps({"reversal_of_doc": te["no_dokumen"], "original_tax_entry_id": te["id"], "invoice_kode": kode}),
2228:             }, allow_offset=True)
2229: 
2230:         # 9. Update Status Dokumen Kwitansi menjadi 'VOID'
2231:         c.execute(
2232:             """UPDATE kwitansi
2233:                SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
2234:                    void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
2235:                    updated_at = CURRENT_TIMESTAMP, updated_by = ?
2236:                WHERE kode = ?""",
2237:             (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
2238:         )
2239: 
2240:         # Reversal audit trail subledger pajak saat kwitansi termin di-void
2241:         existing_tax_entries = rows(c.execute(
2242:             "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'contractor_billing' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
2243:             (kode, branch_id)
2244:         ).fetchall())
2245:         for te in existing_tax_entries:
2246:             record_tax_ledger_entry(c, {
2247:                 "no_dokumen": f"REV-{kode}",
2248:                 "modul_sumber": "contractor_billing_void",
2249:                 "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
2250:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
2251:                 "dpp_sen": -int(te["dpp_sen"]),
2252:                 "tarif_bps": int(te["tarif_bps"]),
2253:                 "tax_nominal_sen": -int(te["tax_nominal_sen"]),
2254:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
2255:                 "branch_id": branch_id,
2256:                 "journal_kode": rev_jnl_kode,
2257:                 "link_01": rev_jnl_kode,
2258:                 "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
2259:             }, allow_offset=True)
2260: 
2261:         # 10. Audit Trail
2262:         write_audit(
2263:             c,
2264:             table="kwitansi",
2265:             record_id=kode,
2266:             action="UPDATE",
2267:             old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
2268:             new_value={
2269:                 "status": "VOID",
2270:                 "reversal_journal_kode": rev_jnl_kode,
2271:                 "reason": body.alasan.strip(),
2272:                 "void_date": tgl_void,
2273:             },
2274:             user=actor,
2275:         )
2276: 
2277:         return {
2278:             "status": "success",
2279:             "message": f"Kwitansi termin '{kode}' berhasil dibatalkan (VOID). Jurnal pembalik '{rev_jnl_kode}' telah dibukukan ke GL dan saldo DP Klien telah dipulihkan.",
2280:             "kode": kode,
2281:             "status_billing": "VOID",
2282:             "reversal_journal_kode": rev_jnl_kode,
2283:         }
```

#### `delete_contractor_billing_draft` (`L2288-2345`)
```python
2288: @router.delete("/api/sales/contractor-billings/{kode}")
2289: def delete_contractor_billing_draft(
2290:     kode: str,
2291:     user: dict = Depends(get_current_user),
2292: ):
2293:     """Menghapus dokumen draf kwitansi termin selama belum diposting ke GL dan belum ada alokasi pembayaran."""
2294:     with db() as c:
2295:         branch_id = get_current_branch_id(c)
2296: 
2297:         inv = row(c.execute(
2298:             "SELECT * FROM kwitansi WHERE kode = ?",
2299:             (kode,),
2300:         ).fetchone())
2301: 
2302:         if not inv:
2303:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
2304:         if inv["branch_id"] != branch_id:
2305:             raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")
2306: 
2307:         # Immutability Guard: Dokumen yang sudah diposting ke GL tidak boleh di-DELETE
2308:         if inv.get("journal_kode") and inv["journal_kode"].strip():
2309:             raise HTTPException(
2310:                 400,
2311:                 f"Kwitansi termin '{kode}' sudah diposting ke Buku Besar (Jurnal: {inv['journal_kode']}). "
2312:                 "Transaksi keuangan yang telah dijurnal tidak boleh dihapus fisik.",
2313:             )
2314: 
2315:         if inv.get("status") != "DRAFT":
2316:             raise HTTPException(
2317:                 400,
2318:                 f"Dokumen '{kode}' bukan draf usulan sementara (Status: {inv.get('status')}). "
2319:                 "Hanya dokumen berstatus DRAFT yang dapat dibatalkan dan dihapus.",
2320:             )
2321: 
2322:         settlement_count = c.execute(
2323:             """SELECT COUNT(*) as cnt FROM payment_in_lines pl
2324:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
2325:                WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
2326:                  AND ph.branch_id = ?
2327:                  AND UPPER(COALESCE(ph.status, '')) <> 'VOID'""",
2328:             (kode, kode, branch_id),
2329:         ).fetchone()["cnt"]
2330: 
2331:         if settlement_count > 0:
2332:             raise HTTPException(
2333:                 400,
2334:                 f"Kwitansi '{kode}' tidak dapat dihapus karena sudah memiliki riwayat alokasi penerimaan pembayaran bank.",
2335:             )
2336: 
2337:         c.execute("DELETE FROM kwitansi WHERE kode = ?", (kode,))
2338: 
2339:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
2340:         write_audit(c, table="kwitansi", record_id=kode, action="DELETE", old_value=inv, user=actor)
2341: 
2342:         return {
2343:             "status": "success",
2344:             "message": f"Dokumen kwitansi '{kode}' berhasil dibatalkan dan dihapus.",
2345:         }
```

#### `list_contractor_billings` (`L2350-2470`)
```python
2350: @router.get("/api/sales/contractor-billings")
2351: def list_contractor_billings(
2352:     project_kode: Optional[str] = None,
2353:     customer_kode: Optional[str] = None,
2354:     only_outstanding: bool = False,
2355:     user: dict = Depends(get_current_user),
2356: ):
2357:     """Menampilkan daftar kwitansi & termin kontraktor yang terbit."""
2358:     with db() as c:
2359:         branch_id = get_current_branch_id(c)
2360: 
2361:         query = """
2362:             SELECT kw.kode, kw.tanggal, kw.customer_kode, kw.cost_center,
2363:                    kw.dpp_sen, kw.ppn_sen, kw.potongan_pph_sen, kw.nominal_tagihan_sen, kw.status, kw.keterangan,
2364:                    kw.journal_kode, kw.no_ref_eksternal, kw.no_bap, kw.tanggal_bap,
2365:                    kw.kontak_nama, kw.kontak_jabatan, kw.lokasi, kw.nilai_kontrak_sen,
2366:                    kw.progres_persen, kw.bruto_prestasi_sen, kw.dp_potongan_sen,
2367:                    kw.retensi_potongan_sen, kw.is_retensi_claimed, kw.tipe,
2368:                    kw.source_kwitansi_kode, kw.link_01, kw.link_02,
2369:                    cust.nama as customer_nama, cust.npwp as customer_npwp, cc.nama as project_nama,
2370:                    COALESCE((
2371:                        SELECT COUNT(*) FROM payment_in_lines pl
2372:                        JOIN payment_in_header ph ON pl.header_kode = ph.kode
2373:                        WHERE (pl.sales_invoice_kode = kw.kode OR pl.link_01 = kw.kode)
2374:                          AND ph.branch_id = kw.branch_id
2375:                          AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
2376:                          AND NOT (
2377:                              COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2378:                              OR (COALESCE(ph.anchor_1, '') = 'DP'
2379:                                  AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2380:                          )
2381:                    ), 0) as settlement_count
2382:             FROM kwitansi kw
2383:             LEFT JOIN customers cust ON kw.customer_kode = cust.kode
2384:             LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
2385:             WHERE kw.branch_id = ?
2386:         """
2387:         params = [branch_id]
2388: 
2389:         if project_kode:
2390:             query += " AND kw.cost_center = ?"
2391:             params.append(project_kode)
2392:         if customer_kode:
2393:             query += " AND kw.customer_kode = ?"
2394:             params.append(customer_kode)
2395:         if only_outstanding:
2396:             query += " AND UPPER(COALESCE(kw.status, '')) = 'POSTED' AND COALESCE(kw.is_active, 1) = 1 AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')"
2397: 
2398:         query += " ORDER BY kw.tanggal DESC, kw.kode DESC"
2399:         billing_rows = rows(c.execute(query, tuple(params)).fetchall())
2400:         paid_map = _get_kwitansi_paid_map(
2401:             c,
2402:             branch_id,
2403:             [r_item["kode"] for r_item in billing_rows] if billing_rows else None,
2404:         )
2405: 
2406:         result = []
2407:         for r_item in billing_rows:
2408:             link_02_raw = r_item.get("link_02") or "{}"
2409:             try:
2410:                 snapshot = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
2411:             except Exception:
2412:                 snapshot = {}
2413: 
2414:             is_retention_claim = (r_item.get("tipe") == "RETENSI")
2415:             doc_status = (r_item.get("status") or "OUTSTANDING").upper()
2416:             total_sen = int(r_item.get("nominal_tagihan_sen") or 0)
2417:             total_paid_sen = int(paid_map.get(r_item["kode"], 0))
2418:             sisa_piutang_sen = max(0, total_sen - total_paid_sen) if doc_status == "POSTED" else 0
2419:             payment_status = _derive_kwitansi_payment_status(doc_status, total_sen, total_paid_sen)
2420: 
2421:             if only_outstanding and sisa_piutang_sen <= 0:
2422:                 continue
2423: 
2424:             # Resolve retensi claim info jika retensi termin sudah dicairkan
2425:             retention_claimed_at = snapshot.get("retention_claimed_at")
2426:             retention_claim_kode = snapshot.get("retention_claim_kode")
2427:             if int(r_item.get("is_retensi_claimed") or 0) == 1 and not retention_claimed_at:
2428:                 claim_row = c.execute(
2429:                     "SELECT kode, tanggal FROM kwitansi WHERE source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID' LIMIT 1",
2430:                     (r_item["kode"], branch_id)
2431:                 ).fetchone()
2432:                 if claim_row:
2433:                     retention_claimed_at = claim_row["tanggal"]
2434:                     retention_claim_kode = claim_row["kode"]
2435: 
2436:             result.append({
2437:                 "kode": r_item["kode"],
2438:                 "tanggal": r_item["tanggal"],
2439:                 "customer_kode": r_item["customer_kode"],
2440:                 "customer_nama": r_item.get("customer_nama") or "-",
2441:                 "customer_npwp": r_item.get("customer_npwp") or "",
2442:                 "project_kode": r_item["cost_center"],
2443:                 "project_nama": r_item.get("project_nama") or "-",
2444:                 "spk_no": r_item.get("no_ref_eksternal") or r_item.get("link_01") or "-",
2445:                 "progres_persen": float(r_item.get("progres_persen") or 0.0),
2446:                 "bruto_sen": int(r_item.get("bruto_prestasi_sen") or 0),
2447:                 "dpp_sen": int(r_item.get("dpp_sen") or 0),
2448:                 "ppn_sen": int(r_item.get("ppn_sen") or 0),
2449:                 "potongan_pph_sen": int(r_item.get("potongan_pph_sen") or 0),
2450:                 "total_sen": total_sen,
2451:                 "total_paid_sen": total_paid_sen,
2452:                 "sisa_piutang_sen": sisa_piutang_sen,
2453:                 "total": from_sen(total_sen),
2454:                 "total_paid": from_sen(total_paid_sen),
2455:                 "sisa_piutang": from_sen(sisa_piutang_sen),
2456:                 "payment_status": payment_status,
2457:                 "retention_sen": int(r_item.get("retensi_potongan_sen") or 0),
2458:                 "retention_claimed_at": retention_claimed_at,
2459:                 "retention_claim_kode": retention_claim_kode,
2460:                 "tipe": r_item.get("tipe") or "TERMIN",
2461:                 "status": doc_status,
2462:                 "journal_kode": r_item.get("journal_kode") or "",
2463:                 "keterangan": r_item.get("keterangan") or "",
2464:                 "has_settlement": total_paid_sen > 0 or int(r_item.get("settlement_count") or 0) > 0,
2465:                 "is_retention_claim": is_retention_claim,
2466:                 "source_invoice_kode": r_item.get("source_kwitansi_kode") or r_item.get("link_01") or "",
2467:                 "snapshot": snapshot,
2468:             })
2469: 
2470:         return result
```

#### `post_retention_claim` (`L2567-2796`)
```python
2567: @router.post("/api/sales/contractor-billings/{kode}/retention-claim")
2568: def post_retention_claim(
2569:     kode: str,
2570:     body: RetentionClaimBody,
2571:     user: dict = Depends(get_current_user),
2572: ):
2573:     """
2574:     Mencairkan saldo retensi atas kwitansi termin kontraktor yang telah POSTED pada tabel kwitansi.
2575: 
2576:     Jurnal GL (Zero-Sum):
2577:       Dr  Piutang Usaha      = dpp_retensi + ppn_retensi
2578:       Cr  Piutang Retensi    = dpp_retensi
2579:       Cr  Utang PPN Keluaran = ppn_retensi  (jika ppn_enabled)
2580:     """
2581:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
2582: 
2583:     with db() as c:
2584:         branch_id = get_current_branch_id(c)
2585: 
2586:         # 1. Guard: Dokumen sumber harus POSTED & merupakan kwitansi termin
2587:         inv = row(c.execute(
2588:             """SELECT kw.*, cc.anchor_1 as project_anchor, cc.kode as project_kode,
2589:                       cust.npwp as customer_npwp
2590:                FROM kwitansi kw
2591:                LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
2592:                LEFT JOIN customers cust ON kw.customer_kode = cust.kode
2593:                WHERE kw.kode = ? AND kw.tipe IN ('TERMIN', 'LANGSUNG')""",
2594:             (kode,),
2595:         ).fetchone())
2596: 
2597:         if not inv:
2598:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
2599:         if int(inv.get("branch_id") or 0) != branch_id:
2600:             raise HTTPException(403, f"Kwitansi termin '{kode}' bukan milik cabang aktif.")
2601:         if (inv.get("status") or "").upper() not in ("POSTED", "OUTSTANDING", "PARTIAL"):
2602:             raise HTTPException(
2603:                 400,
2604:                 f"Kwitansi '{kode}' berstatus '{inv.get('status')}'. "
2605:                 "Pencairan retensi hanya dapat dilakukan atas kwitansi yang sudah POSTED ke GL.",
2606:             )
2607: 
2608:         # 2. Guard: Validasi nominal retensi
2609:         if body.nominal_retensi_sen <= 0:
2610:             raise HTTPException(400, "Nominal retensi harus lebih besar dari nol.")
2611: 
2612:         # Guard: Cegah pencairan retensi ganda (idempoten)
2613:         if int(inv.get("is_retensi_claimed") or 0) == 1:
2614:             raise HTTPException(
2615:                 409,
2616:                 f"Retensi kwitansi '{kode}' sudah pernah dicairkan.",
2617:             )
2618: 
2619:         # 3. Hitung Komponen Moneter (Integer Sen)
2620:         dpp_sen = int(body.nominal_retensi_sen)
2621:         ppn_tarif_bp = int(body.ppn_tarif_bp or _resolve_company_ppn_tarif_bp(c, body.tanggal))
2622:         if body.ppn_enabled:
2623:             assert_pkp_effective_for_date(c, body.tanggal)
2624:             ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
2625:         else:
2626:             ppn_sen = 0
2627:         total_tagihan_sen = dpp_sen + ppn_sen
2628: 
2629:         # 4. Resolve COA — semua wajib ada di settings
2630:         ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
2631:         assert_leaf_coa(c, ar_coa, "Akun Piutang Usaha")
2632: 
2633:         retention_ar_coa = _resolve_retention_ar_coa(c)
2634: 
2635:         ppn_out_coa = None
2636:         if ppn_sen > 0:
2637:             assert_pkp_effective_for_date(c, body.tanggal)
2638:             ppn_out_coa = require_setting(c, "akun_ppn_keluaran", "Utang PPN Keluaran")
2639:             assert_leaf_coa(c, ppn_out_coa, "Akun Utang PPN Keluaran")
2640: 
2641:         # 5. Cek Period Lock
2642:         check_period_lock(c, body.tanggal)
2643: 
2644:         # 6. Bangun Journal Lines (Zero-Sum: debit == kredit)
2645:         ket_base = body.keterangan.strip() or f"Pencairan Retensi Termin {kode}"
2646: 
2647:         journal_lines = [
2648:             # Dr Piutang Usaha = DPP Retensi + PPN
2649:             JournalLine(
2650:                 coa_kode=ar_coa,
2651:                 debit=from_sen(total_tagihan_sen),
2652:                 keterangan=f"{ket_base} — Piutang",
2653:                 customer_kode=inv["customer_kode"],
2654:             ),
2655:             # Cr Piutang Retensi = DPP Retensi (kliring akun neraca)
2656:             JournalLine(
2657:                 coa_kode=retention_ar_coa,
2658:                 kredit=from_sen(dpp_sen),
2659:                 keterangan=f"{ket_base} — Kliring Retensi",
2660:                 customer_kode=inv["customer_kode"],
2661:             ),
2662:         ]
2663:         cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
2664:         cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
2665:         if ppn_sen > 0:
2666:             assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=True)
2667:             journal_lines.append(
2668:                 JournalLine(
2669:                     coa_kode=ppn_out_coa,
2670:                     kredit=from_sen(ppn_sen),
2671:                     keterangan=f"{ket_base} — PPN Keluaran",
2672:                     customer_kode=inv["customer_kode"],
2673:                 )
2674:             )
2675: 
2676:         # Invariant guard: total debit wajib = total kredit
2677:         check_lines = [
2678:             {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
2679:             for l in journal_lines
2680:         ]
2681:         if not verify_journal_balance(check_lines):
2682:             raise HTTPException(400, f"Jurnal pencairan retensi {kode} tidak seimbang.")
2683: 
2684:         # 7. Generate nomor dokumen & jurnal resmi
2685:         retention_kode = generate_kode(c, "kwitansi", transaction_date=body.tanggal)
2686:         raw_jnl_kode = generate_kode(c, "journal", transaction_date=body.tanggal)
2687: 
2688:         # 8. Tulis Jurnal GL
2689:         jnl_kode = write_journal(
2690:             c,
2691:             JournalPayload(
2692:                 tanggal=body.tanggal,
2693:                 no_dokumen=raw_jnl_kode,
2694:                 modul="PJ",
2695:                 keterangan=f"Pencairan Retensi: {retention_kode} (Sumber: {kode})",
2696:                 source_type="kwitansi",
2697:                 source_kode=retention_kode,
2698:                 customer_kode=inv["customer_kode"],
2699:                 cost_center=inv.get("cost_center"),
2700:                 lines=journal_lines,
2701:                 mata_uang_kode="IDR",
2702:                 kurs="1.00",
2703:                 created_by=actor,
2704:             ),
2705:         )
2706: 
2707:         # 9. Sisipkan dokumen klaim retensi ke tabel kwitansi
2708:         retention_snap = {
2709:             "contractor_billing": {
2710:                 "version": "1.0",
2711:                 "type": "RETENTION_CLAIM",
2712:                 "source_invoice_kode": kode,
2713:                 "project_kode": inv.get("cost_center") or "",
2714:                 "calculator": {
2715:                     "dpp_retensi_sen": dpp_sen,
2716:                     "ppn_tarif_bp": ppn_tarif_bp,
2717:                     "ppn_sen": ppn_sen,
2718:                     "total_tagihan_sen": total_tagihan_sen,
2719:                 },
2720:             }
2721:         }
2722: 
2723:         c.execute(
2724:             """INSERT INTO kwitansi (
2725:                 kode, tanggal, customer_kode, cost_center, tipe, termin_ke,
2726:                 source_kwitansi_kode, no_ref_eksternal, keterangan,
2727:                 nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
2728:                 dp_mode, dp_potongan_persen, dp_potongan_sen,
2729:                 retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
2730:                 dpp_sen, ppn_enabled, tarif_bp, ppn_sen,
2731:                 nominal_tagihan_sen, nominal_cair_sen, status, journal_kode,
2732:                 posted_at, posted_by, branch_id, anchor_1, anchor_2, link_01, link_02, created_by
2733:             ) VALUES (
2734:                 ?, ?, ?, ?, 'RETENSI', 1,
2735:                 ?, ?, ?,
2736:                 0, 0, 0,
2737:                 'NONE', 0, 0,
2738:                 0, 0, 0, 0,
2739:                 ?, ?, ?, ?,
2740:                 ?, ?, 'POSTED', ?,
2741:                 CURRENT_TIMESTAMP, ?, ?, 'KWITANSI_TERMIN', 'POSTED', ?, ?, ?
2742:             )""",
2743:             (
2744:                 retention_kode, body.tanggal, inv["customer_kode"], inv.get("cost_center"),
2745:                 kode, inv.get("no_ref_eksternal") or "", ket_base,
2746:                 dpp_sen, 1 if body.ppn_enabled else 0, ppn_tarif_bp if body.ppn_enabled else 0, ppn_sen,
2747:                 total_tagihan_sen, total_tagihan_sen, jnl_kode,
2748:                 actor, branch_id, kode, json.dumps(retention_snap), actor,
2749:             ),
2750:         )
2751: 
2752:         # 10. Rekam di Tax Ledger (PPN Keluaran atas Retensi)
2753:         if ppn_sen > 0:
2754:             record_tax_ledger_entry(c, {
2755:                 "no_dokumen": retention_kode,
2756:                 "modul_sumber": "contractor_billing_retention",
2757:                 "partner_kode": inv.get("customer_kode") or "",
2758:                 "npwp_saat_transaksi": cust_npwp,
2759:                 "dpp_sen": dpp_sen,
2760:                 "tarif_bps": ppn_tarif_bp,
2761:                 "tax_nominal_sen": ppn_sen,
2762:                 "tax_jenis_kode": "PPN",
2763:                 "branch_id": branch_id,
2764:                 "link_01": retention_kode,
2765:                 "link_02": json.dumps({"source_invoice": kode}),
2766:             })
2767: 
2768:         # 11. Tandai kwitansi termin sumber: retensi sudah dicairkan (idempoten guard)
2769:         c.execute(
2770:             "UPDATE kwitansi SET is_retensi_claimed = 1, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
2771:             (actor, kode),
2772:         )
2773: 
2774:         # 12. Audit Trail
2775:         write_audit(
2776:             c,
2777:             table="kwitansi",
2778:             record_id=retention_kode,
2779:             action="INSERT",
2780:             old_value={"source": kode, "type": "RETENTION_CLAIM"},
2781:             new_value={"kode": retention_kode, "journal_kode": jnl_kode, "total_sen": total_tagihan_sen},
2782:             user=actor,
2783:         )
2784: 
2785:         return {
2786:             "status": "success",
2787:             "message": (
2788:                 f"Retensi atas kwitansi '{kode}' berhasil dicairkan. "
2789:                 f"Dokumen: {retention_kode} | Jurnal: {jnl_kode}"
2790:             ),
2791:             "retention_kode": retention_kode,
2792:             "journal_kode": jnl_kode,
2793:             "dpp_sen": dpp_sen,
2794:             "ppn_sen": ppn_sen,
2795:             "total_tagihan_sen": total_tagihan_sen,
2796:         }
```

---

### 3.2 `payroll/repositories/payroll_payment_repo.py` (`list_payments`, `L172-183`)

```python
172:     @staticmethod
173:     def list_payments(c, branch_id):
174:         penerima_sql = PayrollPaymentRepository._penerima_expr()
175:         return rows(c.execute(
176:             f"SELECT p.*, s.nama AS sumber_dana_nama, s.jenis AS sumber_dana_jenis, "
177:             f"{penerima_sql} AS penerima_transfer_nama FROM payment_out_header p "
178:             f"LEFT JOIN sumber_dana s ON s.kode=p.sumber_dana_kode "
179:             f"LEFT JOIN workers w ON w.kode=p.worker_kode "
180:             f"LEFT JOIN employees e ON e.kode=p.employee_kode "
181:             f"WHERE p.branch_id=? AND EXISTS (SELECT 1 FROM payroll_payment_lines l WHERE l.header_kode=p.kode) "
182:             f"ORDER BY p.tanggal DESC, p.created_at DESC", (branch_id,)
183:         ).fetchall())
```

---

### 3.3 `core/settings_hygiene.py` (Imports `L17-29`, `_is_postgresql_conn` & `_table_exists` `L115-137`)

```python
17: from __future__ import annotations
18: 
19: import json
20: import os
21: from typing import Any, Dict, List, Optional, Tuple
22: 
23: from fastapi import HTTPException
24: 
25: from core.audit_service import write_audit
26: from core.database.app_paths import BASE_DIR
27: from core.db_adapter import DB_DRIVER
28: from core.settings import assert_asset_coa, assert_expense_coa, assert_leaf_coa, assert_revenue_coa
29: from core.time_helper import get_current_time_str
```

```python
115: def _is_postgresql_conn(c) -> bool:
116:     if type(c).__name__ == "_PostgreSQLAdapter":
117:         return True
118:     if hasattr(c, "raw_conn"):
119:         return "psycopg2" in type(c.raw_conn()).__module__
120:     if "psycopg2" in type(c).__module__:
121:         return True
122:     return "sqlite" not in type(c).__module__ and DB_DRIVER == "postgresql"
123: 
124: 
125: def _table_exists(c, table_name: str) -> bool:
126:     if _is_postgresql_conn(c):
127:         row = c.execute(
128:             "SELECT 1 FROM information_schema.tables "
129:             "WHERE table_schema = current_schema() AND table_name = ?",
130:             (table_name.lower(),),
131:         ).fetchone()
132:     else:
133:         row = c.execute(
134:             "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
135:             (table_name,),
136:         ).fetchone()
137:     return row is not None
```

---

### 3.4 `core/po_match_service.py` — `[FULL FROZEN FILE]` Override (`get_variance_report`, `L314-465`)

```python
314: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
315: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-13 K-16: Guard status/branch_id komitmen PO & realisasi invoice pada get_variance_report]
316: def get_variance_report(c, project_kode: str) -> dict:
317:     """
318:     Per rab_komponen pada versi RAB APPROVED milik proyek:
319:       pagu                 = rab_komponen.total (rencana)
320:       komitmen             = Σ (harga × qty) purchase_order_lines yang menaut komponen
321:       realisasi_invoice    = Σ purchase_invoice_lines.nominal (invoice aktif) yang menaut
322:       realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
323:       realisasi_total      = realisasi_invoice + realisasi_petty_cash
324:       deviasi              = realisasi_total − pagu
325:       flag                 = OK | RISK (komitmen > pagu) | OVER (realisasi_total > pagu)
326:     Komitmen dan realisasi dilaporkan berdampingan (tidak digabung) agar
327:     drift tiap tahap terbaca terpisah: rencana → pesan → tagih/kas kecil.
328:     """
329:     project = c.execute(
330:         "SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = ?",
331:         (project_kode,)
332:     ).fetchone()
333:     if project is None:
334:         raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
335:     project = dict(project)
336:     project_branch_id = int(project.get("branch_id") or 0)
337: 
338:     rows = c.execute(
339:         """
340:         SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
341:                rk.inv_item_kode
342:         FROM rab_komponen rk
343:         JOIN rab_item  ri ON ri.kode = rk.item_kode
344:         JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
345:         JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
346:         JOIN rab_version rv ON rv.kode = rf.version_kode
347:         WHERE rv.project_kode = ? AND rv.status = 'APPROVED' AND rv.is_active = 1
348:         ORDER BY ri.kode, rk.kode
349:         """,
350:         (project_kode,)
351:     ).fetchall()
352: 
353:     komitmen = {
354:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
355:             f"""
356:             SELECT pol.rab_komponen_kode AS k,
357:                    COALESCE(SUM(pol.harga * pol.qty), 0) AS v
358:             FROM purchase_order_lines pol
359:             JOIN purchase_orders po ON po.kode = pol.header_kode
360:             WHERE po.branch_id = ?
361:               AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')
362:               AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
363:             GROUP BY pol.rab_komponen_kode
364:             """,
365:             (project_branch_id, project_kode)
366:         ).fetchall()
367:     }
368:     realisasi = {
369:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
370:             f"""
371:             SELECT pil.rab_komponen_kode AS k,
372:                    COALESCE(SUM(pil.nominal), 0) AS v
373:             FROM purchase_invoice_lines pil
374:             JOIN purchase_invoices pi ON pi.kode = pil.header_kode
375:             WHERE COALESCE(pi.is_active, 1) = 1
376:               AND pi.branch_id = ?
377:               AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
378:               AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
379:             GROUP BY pil.rab_komponen_kode
380:             """,
381:             (project_branch_id, project_kode)
382:         ).fetchall()
383:     }
384:     realisasi_petty_cash = {
385:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
386:             """
387:             SELECT pl.rab_komponen_kode AS k,
388:                    COALESCE(SUM(pl.nominal), 0) AS v
389:             FROM petty_cash_lines pl
390:             JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
391:             JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
392:             JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
393:             JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
394:             JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
395:             JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
396:             JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
397:             JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
398:             WHERE rv_chk.project_kode = ?
399:               AND UPPER(rv_chk.status) = 'APPROVED'
400:               AND COALESCE(rv_chk.is_active, 1) = 1
401:               AND UPPER(pc.tipe) = 'KELUAR'
402:               AND COALESCE(pc.is_void, 0) = 0
403:               AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
404:               AND COALESCE(pc.is_active, 1) = 1
405:               AND pc.branch_id = rp_chk.branch_id
406:               AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
407:               AND UPPER(pc_ptj.status) = 'LUNAS'
408:               AND COALESCE(pc_ptj.is_void, 0) = 0
409:               AND COALESCE(pc_ptj.is_active, 1) = 1
410:               AND pc_ptj.branch_id = rp_chk.branch_id
411:               AND pl.rab_komponen_kode IS NOT NULL
412:             GROUP BY pl.rab_komponen_kode
413:             """,
414:             (project_kode,)
415:         ).fetchall()
416:     }
417: 
418:     components = []
419:     tot_pagu = tot_kom = tot_rea_inv = tot_rea_pc = tot_rea_total = 0
420:     for r in rows:
421:         d = dict(r)
422:         k = d['komponen_kode']
423:         pagu = int(d['pagu'] or 0)
424:         kom = komitmen.get(k, 0)
425:         rea_inv = realisasi.get(k, 0)
426:         rea_pc = realisasi_petty_cash.get(k, 0)
427:         rea_total = rea_inv + rea_pc
428:         tot_pagu += pagu
429:         tot_kom += kom
430:         tot_rea_inv += rea_inv
431:         tot_rea_pc += rea_pc
432:         tot_rea_total += rea_total
433:         if rea_total > pagu:
434:             flag = 'OVER'
435:         elif kom > pagu:
436:             flag = 'RISK'
437:         else:
438:             flag = 'OK'
439:         components.append({
440:             'komponen_kode': k,
441:             'uraian': d['uraian'],
442:             'tipe': d['tipe'],
443:             'inv_item_kode': d['inv_item_kode'],
444:             'pagu': pagu,
445:             'komitmen_po': kom,
446:             'realisasi_invoice': rea_inv,
447:             'realisasi_petty_cash': rea_pc,
448:             'realisasi_total': rea_total,
449:             'deviasi_pagu_vs_realisasi': rea_total - pagu,
450:             'flag': flag,
451:         })
452: 
453:     return {
454:         'project_kode': project_kode,
455:         'nama_proyek': project['nama_proyek'],
456:         'cost_center': project['cost_center'],
457:         'components': components,
458:         'total': {
459:             'pagu': tot_pagu,
460:             'komitmen_po': tot_kom,
461:             'realisasi_invoice': tot_rea_inv,
462:             'realisasi_petty_cash': tot_rea_pc,
463:             'realisasi_total': tot_rea_total,
464:         },
465:     }
```

---

### 3.5 `payroll/repositories/employee_repo.py` — `[FULL FROZEN FILE]` Override (`create` & `update`, `L36-253`)

```python
36:     @staticmethod
37:     def create(c, b):
38:         from core.settings import get_current_branch_id
39:         kode = b.kode if b.kode else generate_kode(c, 'employee', b.nama)
40:         if b.kode and not validate_kode_format(c, 'employee', b.kode):
41:             raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan.")
42:         branch_id = get_current_branch_id(c)
43:         try:
44:             # [REFACTOR] Removed inline defaulting, relying on Pydantic EmployeeBody
45:             c.execute(
46:                 """
47:                 INSERT INTO employees (
48:                     kode, nama, jabatan, divisi, no_ktp, npwp, npwp_ada, no_telp,
49:                     kontak_darurat_nama, kontak_darurat_telp, golongan_darah, email,
50:                     alamat, kota, provinsi, kode_pos, foto_ktp, jenis_pegawai,
51:                     status_ptkp, gaji_pokok, tunj_jabatan_standar, tunj_transport_standar,
52:                     tunj_makan_standar, tgl_masuk, tgl_lahir, tgl_keluar, alasan_keluar,
53:                     status, ikut_bpjs_kes, no_bpjs_kes, ikut_bpjs_tk, no_bpjs_tk,
54:                     bank_nama, bank_rekening, bank_atas_nama, coa_beban_gaji_kode,
55:                     coa_hutang_gaji_kode, coa_kasbon_kode, anchor_1, anchor_2, kat_emp, kelas_risiko_jkk, branch_id
56:                 ) VALUES (
57:                     :kode, :nama, :jabatan, :divisi, :no_ktp, :npwp, :npwp_ada, :no_telp,
58:                     :kontak_darurat_nama, :kontak_darurat_telp, :golongan_darah, :email,
59:                     :alamat, :kota, :provinsi, :kode_pos, :foto_ktp, :jenis_pegawai,
60:                     :status_ptkp, :gaji_pokok, :tunj_jabatan_standar, :tunj_transport_standar,
61:                     :tunj_makan_standar, :tgl_masuk, :tgl_lahir, :tgl_keluar, :alasan_keluar,
62:                     :status, :ikut_bpjs_kes, :no_bpjs_kes, :ikut_bpjs_tk, :no_bpjs_tk,
63:                     :bank_nama, :bank_rekening, :bank_atas_nama, :coa_beban_gaji_kode,
64:                     :coa_hutang_gaji_kode, :coa_kasbon_kode, :anchor_1, :anchor_2, :kat_emp, :kelas_risiko_jkk, :branch_id
65:                 )
66:                 """,
67:                 {
68:                     "kode": kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
69:                     "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
70:                     "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
71:                     "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
72:                     "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos,
73:                     "foto_ktp": b.foto_ktp, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
74:                     "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
75:                     "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
76:                     "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
77:                     "alasan_keluar": b.alasan_keluar, "status": b.status,
78:                     "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
79:                     "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
80:                     "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
81:                     "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
82:                     "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
83:                     "kat_emp": 'EMPLOYEE', "kelas_risiko_jkk": b.kelas_risiko_jkk, "branch_id": branch_id
84:                 }
85:             )
86:         except c.integrity_error():
87:             raise HTTPException(400, f"Kode karyawan '{kode}' sudah ada")
88:         except Exception as e:
89:             _log.error(f"Unhandled exception saat insert employee kode={kode}", exc_info=True)
90:             raise HTTPException(500, f"Gagal menyimpan data karyawan: {e}")
91:             
92:         # [OVERRIDE FROZEN FILE: payroll/repositories/employee_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
93:         now = get_current_time_str()
94:         upd = c.execute(
95:             """
96:             UPDATE personnel_tax_profiles 
97:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
98:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
99:             """,
100:             {
101:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
102:                 "npwp": b.npwp or "",
103:                 "ptkp": (b.status_ptkp or "").strip() or "-",
104:                 "branch_id": branch_id,
105:                 "now": now,
106:                 "person_kode": kode,
107:                 "kat_emp": "EMPLOYEE"
108:             }
109:         ).rowcount
110: 
111:         if upd == 0:
112:             c.execute(
113:                 """
114:                 INSERT INTO personnel_tax_profiles 
115:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
116:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
117:                 ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
118:                     kat_emp=excluded.kat_emp,
119:                     skema_pemotongan=excluded.skema_pemotongan,
120:                     npwp=excluded.npwp,
121:                     status_ptkp=excluded.status_ptkp,
122:                     is_active=1,
123:                     branch_id=excluded.branch_id,
124:                     updated_at=CURRENT_TIMESTAMP
125:                 """,
126:                 {
127:                     "person_kode": kode,
128:                     "kat_emp": "EMPLOYEE",
129:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
130:                     "npwp": b.npwp or "",
131:                     "ptkp": (b.status_ptkp or "").strip() or "-",
132:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
133:                     "branch_id": branch_id
134:                 }
135:             )
136: 
137:         return {"ok": True, "kode": kode}
138: 
139:     # [OVERRIDE FROZEN FILE: payroll/repositories/employee_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
140:     @staticmethod
141:     def update(c, kode, b):
142:         from core.settings import get_current_branch_id
143:         # Fetch existing state for audit trail
144:         existing = c.execute("SELECT kode,nama,jabatan,divisi,no_ktp,npwp,npwp_ada,no_telp,kontak_darurat_nama,kontak_darurat_telp,golongan_darah,email,alamat,kota,provinsi,kode_pos,foto_ktp,jenis_pegawai,status_ptkp,gaji_pokok,tunj_jabatan_standar,tunj_transport_standar,tunj_makan_standar,tgl_masuk,tgl_lahir,tgl_keluar,alasan_keluar,status,ikut_bpjs_kes,no_bpjs_kes,ikut_bpjs_tk,no_bpjs_tk,bank_nama,bank_rekening,bank_atas_nama,kelas_risiko_jkk,branch_id FROM employees WHERE kode=?", (kode,)).fetchone()
145:         old_data = dict(existing) if existing else None
146:         target_branch_id = int(existing["branch_id"]) if existing and int(existing["branch_id"] or 0) > 0 else get_current_branch_id(c)
147: 
148:         new_kode = b.kode if b.kode else kode
149:         now = get_current_time_str()
150: 
151:         # [REFACTOR] Removed inline defaulting, relying on Pydantic EmployeeBody
152:         c.execute(
153:             """
154:             UPDATE employees SET 
155:                 kode=:new_kode, nama=:nama, jabatan=:jabatan, divisi=:divisi,
156:                 no_ktp=:no_ktp, npwp=:npwp, npwp_ada=:npwp_ada, no_telp=:no_telp,
157:                 kontak_darurat_nama=:kontak_darurat_nama, kontak_darurat_telp=:kontak_darurat_telp,
158:                 golongan_darah=:golongan_darah, email=:email, alamat=:alamat, kota=:kota,
159:                 provinsi=:provinsi, kode_pos=:kode_pos, foto_ktp=:foto_ktp,
160:                 jenis_pegawai=:jenis_pegawai, status_ptkp=:status_ptkp, gaji_pokok=:gaji_pokok,
161:                 tunj_jabatan_standar=:tunj_jabatan_standar, tunj_transport_standar=:tunj_transport_standar,
162:                 tunj_makan_standar=:tunj_makan_standar, tgl_masuk=:tgl_masuk, tgl_lahir=:tgl_lahir,
163:                 tgl_keluar=:tgl_keluar, alasan_keluar=:alasan_keluar, status=:status,
164:                 ikut_bpjs_kes=:ikut_bpjs_kes, no_bpjs_kes=:no_bpjs_kes, ikut_bpjs_tk=:ikut_bpjs_tk,
165:                 no_bpjs_tk=:no_bpjs_tk, bank_nama=:bank_nama, bank_rekening=:bank_rekening,
166:                 bank_atas_nama=:bank_atas_nama, coa_beban_gaji_kode=:coa_beban_gaji_kode,
167:                 coa_hutang_gaji_kode=:coa_hutang_gaji_kode, coa_kasbon_kode=:coa_kasbon_kode,
168:                 anchor_1=:anchor_1, anchor_2=:anchor_2, updated_at=:updated_at,
169:                 kelas_risiko_jkk=:kelas_risiko_jkk
170:             WHERE kode=:old_kode
171:             """,
172:             {
173:                 "new_kode": new_kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
174:                 "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
175:                 "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
176:                 "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
177:                 "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos,
178:                 "foto_ktp": b.foto_ktp, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
179:                 "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
180:                 "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
181:                 "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
182:                 "alasan_keluar": b.alasan_keluar, "status": b.status,
183:                 "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
184:                 "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
185:                 "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
186:                 "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
187:                 "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
188:                 "updated_at": now, "old_kode": kode, "kelas_risiko_jkk": b.kelas_risiko_jkk
189:             }
190:         )
191: 
192:         new_data = {
193:             "kode": new_kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
194:             "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
195:             "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
196:             "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
197:             "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos, "foto_ktp": b.foto_ktp,
198:             "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
199:             "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
200:             "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
201:             "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
202:             "alasan_keluar": b.alasan_keluar, "status": b.status,
203:             "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
204:             "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
205:             "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
206:             "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
207:             "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
208:             "kelas_risiko_jkk": b.kelas_risiko_jkk
209:         }
210:         write_audit(c, 'employees', kode, 'UPDATE', old_data, new_data)
211: 
212:         upd = c.execute(
213:             """
214:             UPDATE personnel_tax_profiles 
215:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
216:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
217:             """,
218:             {
219:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
220:                 "npwp": b.npwp or "",
221:                 "ptkp": (b.status_ptkp or "").strip() or "-",
222:                 "branch_id": target_branch_id,
223:                 "now": now,
224:                 "person_kode": new_kode,
225:                 "kat_emp": "EMPLOYEE"
226:             }
227:         ).rowcount
228: 
229:         if upd == 0:
230:             c.execute(
231:                 """
232:                 INSERT INTO personnel_tax_profiles 
233:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
234:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
235:                 ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
236:                     kat_emp=excluded.kat_emp,
237:                     skema_pemotongan=excluded.skema_pemotongan,
238:                     npwp=excluded.npwp,
239:                     status_ptkp=excluded.status_ptkp,
240:                     is_active=1,
241:                     branch_id=excluded.branch_id,
242:                     updated_at=CURRENT_TIMESTAMP
243:                 """,
244:                 {
245:                     "person_kode": new_kode,
246:                     "kat_emp": "EMPLOYEE",
247:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
248:                     "npwp": b.npwp or "",
249:                     "ptkp": (b.status_ptkp or "").strip() or "-",
250:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
251:                     "branch_id": target_branch_id
252:                 }
253:             )
```

---

### 3.6 `payroll/repositories/worker_repo.py` — `[FULL FROZEN FILE]` Override (`create` & `update`, `L74-255`)

```python
74:     @staticmethod
75:     def create(c, b):
76:         from core.settings import get_current_branch_id
77:         kode = b.kode if b.kode else generate_kode(c, 'worker', b.nama)
78:         if b.kode and not validate_kode_format(c, 'worker', b.kode):
79:             raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan.")
80:         branch_id = get_current_branch_id(c)
81:         try:
82:             # [REFACTOR] Removed inline defaulting, relying on Pydantic WorkerBody
83:             c.execute(
84:                 """
85:                 INSERT INTO workers (
86:                     kode, nama, keahlian, no_ktp, npwp, npwp_ada, no_telp,
87:                     alamat, kota, provinsi, kode_pos, tgl_lahir, tgl_masuk,
88:                     tgl_keluar, alasan_keluar, status, jenis_pegawai, status_ptkp,
89:                     ikut_bpjs_kes, no_bpjs_kes, ikut_bpjs_tk, no_bpjs_tk,
90:                     bank_nama, bank_rekening, bank_atas_nama, upah_harian,
91:                     uang_makan_harian, upah_lembur_jam, nama_kontak_darurat, telp_kontak_darurat,
92:                     foto_ktp, coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode, anchor_1, anchor_2, kat_emp, kelas_risiko_jkk, branch_id
93:                 ) VALUES (
94:                     ?, ?, ?, ?, ?, ?, ?,
95:                     ?, ?, ?, ?, ?, ?,
96:                     ?, ?, ?, ?, ?,
97:                     ?, ?, ?, ?,
98:                     ?, ?, ?,
99:                     ?, ?, ?,
100:                     ?, ?, ?,
101:                     ?, ?, ?, ?, ?, ?, ?, ?
102:                 )
103:                 """,
104:                 (kode, b.nama, b.keahlian, b.no_ktp, b.npwp, b.npwp_ada, b.no_telp,
105:                  b.alamat, b.kota, b.provinsi, b.kode_pos, b.tgl_lahir, b.tgl_masuk,
106:                  b.tgl_keluar, b.alasan_keluar, b.status, b.jenis_pegawai, b.status_ptkp,
107:                  b.ikut_bpjs_kes, b.no_bpjs_kes, b.ikut_bpjs_tk, b.no_bpjs_tk,
108:                  b.bank_nama, b.bank_rekening, b.bank_atas_nama, 
109:                  to_sen(b.upah_harian), to_sen(b.uang_makan_harian), to_sen(b.upah_lembur_jam), 
110:                  b.nama_kontak_darurat, b.telp_kontak_darurat, b.foto_ktp,
111:                  b.coa_beban_gaji_kode, b.coa_hutang_gaji_kode, b.coa_kasbon_kode, b.anchor_1, b.anchor_2, 'WORKER', b.kelas_risiko_jkk, branch_id)
112:             )
113:         except c.integrity_error():
114:             raise HTTPException(400, f"Kode tukang '{kode}' sudah ada")
115:         except Exception as e:
116:             _log.error(f"Unhandled exception saat insert worker kode={kode}", exc_info=True)
117:             raise HTTPException(500, f"Gagal menyimpan data tukang: {e}")
118: 
119:         # [OVERRIDE FROZEN FILE: payroll/repositories/worker_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
120:         now = get_current_time_str()
121:         upd = c.execute(
122:             """
123:             UPDATE personnel_tax_profiles 
124:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
125:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
126:             """,
127:             {
128:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
129:                 "npwp": b.npwp or "",
130:                 "ptkp": (b.status_ptkp or "").strip() or "-",
131:                 "branch_id": branch_id,
132:                 "now": now,
133:                 "person_kode": kode,
134:                 "kat_emp": "WORKER"
135:             }
136:         ).rowcount
137: 
138:         if upd == 0:
139:             c.execute(
140:                 """
141:                 INSERT INTO personnel_tax_profiles 
142:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
143:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
144:                 ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
145:                     kat_emp=excluded.kat_emp,
146:                     skema_pemotongan=excluded.skema_pemotongan,
147:                     npwp=excluded.npwp,
148:                     status_ptkp=excluded.status_ptkp,
149:                     is_active=1,
150:                     branch_id=excluded.branch_id,
151:                     updated_at=CURRENT_TIMESTAMP
152:                 """,
153:                 {
154:                     "person_kode": kode,
155:                     "kat_emp": "WORKER",
156:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
157:                     "npwp": b.npwp or "",
158:                     "ptkp": (b.status_ptkp or "").strip() or "-",
159:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10],
160:                     "branch_id": branch_id
161:                 }
162:             )
163: 
164:         return {"ok": True, "kode": kode}
165: 
166:     # [OVERRIDE FROZEN FILE: payroll/repositories/worker_repo.py — T-13 K-16: Persistensi branch_id pada personnel_tax_profiles]
167:     @staticmethod
168:     def update(c, kode, b):
169:         from core.settings import get_current_branch_id
170:         existing = c.execute("SELECT * FROM workers WHERE kode=?", (kode,)).fetchone()
171:         old_data = dict(existing) if existing else None
172:         target_branch_id = int(existing["branch_id"]) if existing and int(existing["branch_id"] or 0) > 0 else get_current_branch_id(c)
173:         now = get_current_time_str()
174:         # [REFACTOR] Removed inline defaulting, relying on Pydantic WorkerBody
175:         c.execute(
176:             """
177:             UPDATE workers SET
178:                 nama=?, keahlian=?, no_ktp=?, npwp=?, npwp_ada=?, no_telp=?,
179:                 alamat=?, kota=?, provinsi=?, kode_pos=?, tgl_lahir=?, tgl_masuk=?,
180:                 tgl_keluar=?, alasan_keluar=?, status=?, jenis_pegawai=?, status_ptkp=?,
181:                 ikut_bpjs_kes=?, no_bpjs_kes=?, ikut_bpjs_tk=?, no_bpjs_tk=?,
182:                 bank_nama=?, bank_rekening=?, bank_atas_nama=?, upah_harian=?,
183:                 uang_makan_harian=?, upah_lembur_jam=?, nama_kontak_darurat=?, telp_kontak_darurat=?,
184:                 foto_ktp=?, coa_beban_gaji_kode=?, coa_hutang_gaji_kode=?, coa_kasbon_kode=?, anchor_1=?, anchor_2=?, updated_at=?, kelas_risiko_jkk=?
185:             WHERE kode=?
186:             """,
187:             (b.nama, b.keahlian, b.no_ktp, b.npwp, b.npwp_ada, b.no_telp,
188:              b.alamat, b.kota, b.provinsi, b.kode_pos, b.tgl_lahir, b.tgl_masuk,
189:              b.tgl_keluar, b.alasan_keluar, b.status, b.jenis_pegawai, b.status_ptkp,
190:              b.ikut_bpjs_kes, b.no_bpjs_kes, b.ikut_bpjs_tk, b.no_bpjs_tk,
191:              b.bank_nama, b.bank_rekening, b.bank_atas_nama, 
192:              to_sen(b.upah_harian), to_sen(b.uang_makan_harian), to_sen(b.upah_lembur_jam), 
193:              b.nama_kontak_darurat, b.telp_kontak_darurat, b.foto_ktp, 
194:              b.coa_beban_gaji_kode, b.coa_hutang_gaji_kode, b.coa_kasbon_kode, b.anchor_1, b.anchor_2, now, b.kelas_risiko_jkk, kode)
195:         )
196:         
197:         new_data = {
198:             "nama": b.nama, "keahlian": b.keahlian, "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, 
199:             "no_telp": b.no_telp, "alamat": b.alamat, "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos, 
200:             "tgl_lahir": b.tgl_lahir, "tgl_masuk": b.tgl_masuk, "tgl_keluar": b.tgl_keluar, "alasan_keluar": b.alasan_keluar, 
201:             "status": b.status, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
202:             "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes, "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
203:             "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama, 
204:             "upah_harian": to_sen(b.upah_harian), "uang_makan_harian": to_sen(b.uang_makan_harian), "upah_lembur_jam": to_sen(b.upah_lembur_jam), 
205:             "nama_kontak_darurat": b.nama_kontak_darurat, "telp_kontak_darurat": b.telp_kontak_darurat, "foto_ktp": b.foto_ktp,
206:             "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode, "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
207:             "kelas_risiko_jkk": b.kelas_risiko_jkk
208:         }
209:         write_audit(c, 'workers', kode, 'UPDATE', old_data, new_data)
210:         
211:         mulai_date = getattr(b, "tgl_masuk", None) or now[:10]
212:         upd = c.execute(
213:             """
214:             UPDATE personnel_tax_profiles 
215:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, branch_id=:branch_id, updated_at=:now
216:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
217:             """,
218:             {
219:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
220:                 "npwp": b.npwp or "",
221:                 "ptkp": (b.status_ptkp or "").strip() or "-",
222:                 "branch_id": target_branch_id,
223:                 "now": now,
224:                 "person_kode": kode,
225:                 "kat_emp": "WORKER"
226:             }
227:         ).rowcount
228: 
229:         if upd == 0:
230:             c.execute(
231:                 """
232:                 INSERT INTO personnel_tax_profiles 
233:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id)
234:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1, :branch_id)
235:                 ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET
236:                     kat_emp=excluded.kat_emp,
237:                     skema_pemotongan=excluded.skema_pemotongan,
238:                     npwp=excluded.npwp,
239:                     status_ptkp=excluded.status_ptkp,
240:                     is_active=1,
241:                     branch_id=excluded.branch_id,
242:                     updated_at=CURRENT_TIMESTAMP
243:                 """,
244:                 {
245:                     "person_kode": kode,
246:                     "kat_emp": "WORKER",
247:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
248:                     "npwp": b.npwp or "",
249:                     "ptkp": (b.status_ptkp or "").strip() or "-",
250:                     "mulai": mulai_date,
251:                     "branch_id": target_branch_id
252:                 }
253:             )
254: 
255:         return {"ok": True}
```

---

## 4. HASIL PENGUJIAN REGRESSION HARNESS (`py -m pytest tests/ -v`)

Perintah eksekusi:
```powershell
py -m pytest tests/ -v
```

Output terminal utuh:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 71 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  1%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  2%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  4%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  5%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [  7%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [  8%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [  9%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 11%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 12%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 14%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 15%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 16%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 18%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 19%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 21%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 22%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 23%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 25%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 26%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 28%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 29%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 30%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 32%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 33%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 35%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 36%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 38%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 39%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 40%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 42%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 43%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 45%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 46%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 47%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 49%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 50%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 52%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 53%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 54%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 56%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 57%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 59%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 60%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 61%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 63%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 64%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 66%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 67%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 69%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 70%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 71%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 73%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 74%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 76%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 77%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 78%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 80%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 81%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 83%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 84%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 85%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 87%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 88%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 90%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 91%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 92%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 94%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 95%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 97%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 98%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 2625 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 2641 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py: 4 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
tests/test_t12_sapu_bersih.py: 1 warning
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 3 warnings
tests/test_t12_sapu_bersih.py: 18 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 1 warning
tests/test_t12_sapu_bersih.py: 6 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 71 passed, 5448 warnings in 27.91s ======================
```

---

## 5. VERIFIKASI AKHIR DB PRODUCTION & PROSES SERVER

```text
Algorithm : SHA256
Hash      : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- **Proses Python / Server:** Hanya IDE `run-jedi-language-server.py` (`PID 18716`); **0** proses `run_coffee.pyw` / `uvicorn`.
- **Log Audit (`00_LOG_TEMUAN_DAN_KEPUTUSAN.md`):** `F-66`, `F-67`, `F-68` -> `SELESAI`, `F-69` -> `SELESAI`, keputusan `K-16` tercatat secara *append-only*.
