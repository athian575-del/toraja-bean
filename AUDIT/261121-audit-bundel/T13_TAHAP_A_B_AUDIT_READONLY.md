# TIKET T-13 — TAHAP A & B (STRICT READ-ONLY): SAPU BERSIH MINOR (`F-66`, `F-67`, `F-68`)

> **Status Sesi:** `STRICT READ-ONLY` (0 perubahan kode produksi, 0 perubahan test, 0 perubahan `00_LOG_TEMUAN_DAN_KEPUTUSAN.md`, 0 mutasi DB Production).  
> **Tanggal Audit:** `2026-11-19`  
> **Target Temuan:** `F-66`, `F-67`, `F-68`

---

## 0. VERIFIKASI SERVER & INTEGRITAS DB PRODUCTION (AWAL SESI)

### A. Verifikasi Proses Server Mati (`run_coffee.pyw` / `uvicorn`)
Perintah:
```powershell
Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|uvicorn' -or $_.CommandLine -match 'run_coffee|uvicorn' } | Select-Object ProcessId, Name, CommandLine | Format-List
```
Hasil observasi aktual:
- `PID 18716`: `python.exe` -> `run-jedi-language-server.py` (language server IDE)
- Tidak ada proses `run_coffee.pyw` maupun `uvicorn` yang aktif (**0 proses aplikasi/server berjalan**).

### B. Verifikasi Hash SHA256 DB Production (Awal Sesi)
- File: `C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db`
- SHA256 Awal: `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- Baseline T-12: `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- Status: **IDENTIK 100%**.

### C. Status File Target di `00_SYSTEMATRIBUT/frozen_list.txt`

| File Target | Status di `00_SYSTEMATRIBUT/frozen_list.txt` | Header di Kode Sumber |
|---|---|---|
| `routes/contractor_billing_api.py` | **Non-frozen** (tidak terdaftar) | Non-frozen (`L3` hanya komentar DDL Frozen) |
| `frontend-v2/src/pages/ContractorBillingPage.jsx` | **Non-frozen** (tidak terdaftar) | Non-frozen |
| `payroll/repositories/payroll_payment_repo.py` | **Non-frozen** (tidak terdaftar) | Non-frozen |
| `core/settings_hygiene.py` | **Non-frozen** (tidak terdaftar) | Non-frozen |
| `core/po_match_service.py` | **`[FULL FROZEN FILE]`** (`frozen_list.txt:87`) | `# [FULL FROZEN FILE]` (`L2`) + override `L85`, `L314` |
| `payroll/repositories/employee_repo.py` | **`[FULL FROZEN FILE]`** (`frozen_list.txt:12`) | `# [FULL FROZEN FILE]` (`L3`) |
| `payroll/repositories/worker_repo.py` | **`[FULL FROZEN FILE]`** (`frozen_list.txt:13`) | `# [FULL FROZEN FILE]` (`L3`) |

---

## TAHAP A — BUKTI VERBATIM TUNGGAL

---

## 1. TARGET `F-66` (`routes/contractor_billing_api.py` & `frontend-v2/src/pages/ContractorBillingPage.jsx`)

### 1.1 DDL Fisik `cost_centers` & `kwitansi` (`migrations/runner.py`)

#### `cost_centers` (`migrations/runner.py:451-474`)
```sql
451:     CREATE TABLE IF NOT EXISTS cost_centers (
452:         kode          TEXT PRIMARY KEY NOT NULL,
453:         nama          TEXT NOT NULL,
454:         keterangan    TEXT DEFAULT '',
455:         status        TEXT DEFAULT 'Aktif',
456:         tgl_mulai     TEXT DEFAULT '',
457:         tgl_selesai   TEXT DEFAULT '',
458:         nilai_kontrak INTEGER DEFAULT 0,
459:         tipe          TEXT DEFAULT '',
460:         customer_kode TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
461:         lokasi        TEXT DEFAULT '',
462:         no_ref_eksternal  TEXT DEFAULT '',
463:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
464:         created_by    TEXT DEFAULT 'system',
465:         updated_at    TEXT DEFAULT NULL,
466:         updated_by    TEXT DEFAULT NULL,
467:         version       INTEGER NOT NULL DEFAULT 1,
468:         is_active     INTEGER DEFAULT 1,
469:         anchor_1      TEXT DEFAULT NULL,
470:         anchor_2      TEXT DEFAULT NULL,
471:         branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
472:         link_01       TEXT DEFAULT NULL,
473:         link_02       TEXT DEFAULT NULL
474:     );
```
> **Fakta Skema:** Kolom tanggal periode proyek di DDL adalah `tgl_mulai` dan `tgl_selesai` (`TEXT DEFAULT ''`), bukan `tanggal_mulai` / `tanggal_selesai`.

#### `kwitansi` (`migrations/runner.py:2716-2789`)
```sql
2716:     CREATE TABLE IF NOT EXISTS kwitansi (
2717:         kode                     TEXT PRIMARY KEY NOT NULL,
2718:         tanggal                  TEXT NOT NULL,
2719:         cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
2720:         customer_kode            TEXT NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT,
2721:         tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
2722:         termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
2723:         source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
2724:         no_ref_eksternal         TEXT DEFAULT '',
2725:         no_bap                   TEXT DEFAULT '',
2726:         tanggal_bap              TEXT DEFAULT '',
2727:         kontak_nama              TEXT DEFAULT '',
2728:         kontak_jabatan           TEXT DEFAULT '',
2729:         lokasi                   TEXT DEFAULT '',
2730:         keterangan               TEXT DEFAULT '',
2731:         nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
2732:         progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
2733:         bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
2734:         dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
2735:                                  CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
2736:         dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
2737:         dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
2738:         retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
2739:         retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
2740:         retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
2741:         is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
2742:         dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
2743:         ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
2744:         tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
2745:         ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
2746:         no_faktur_pajak          TEXT DEFAULT '',
2747:         tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
2748:         potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
2749:         no_bukti_potong          TEXT DEFAULT '',
2750:         nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
2751:         nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
2752:         status                   TEXT NOT NULL DEFAULT 'DRAFT'
2753:                                  CHECK (status IN ('DRAFT','POSTED','VOID')),
2754:         tanggal_cair             TEXT DEFAULT '',
2755:         payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
2756:         bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
2757:         sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
2758:         ref_bank_index           TEXT DEFAULT NULL,
2759:         journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
2760:         reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
2761:         posted_at                TEXT DEFAULT '',
2762:         posted_by                TEXT DEFAULT '',
2763:         void_at                  TEXT DEFAULT NULL,
2764:         void_by                  TEXT DEFAULT NULL,
2765:         void_reason              TEXT DEFAULT '',
2766:         print_count              INTEGER NOT NULL DEFAULT 0,
2767:         last_printed_at          TEXT NOT NULL DEFAULT '',
2768:         version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
2769:         is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
2770:         is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
2771:         synced_at                TEXT DEFAULT NULL,
2772:         branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2773:         anchor_1                 TEXT DEFAULT NULL,
2774:         anchor_2                 TEXT DEFAULT NULL,
2775:         link_01                  TEXT DEFAULT NULL,
2776:         link_02                  TEXT DEFAULT NULL,
2777:         created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
2778:         created_by               TEXT NOT NULL DEFAULT 'system',
2779:         updated_at               TEXT DEFAULT NULL,
2780:         updated_by               TEXT DEFAULT NULL,
2781:         FOREIGN KEY (ref_bank_index, branch_id)
2782:             REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
2783:         CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
2784:         CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
2785:     );
2786: 
2787:     CREATE INDEX IF NOT EXISTS idx_kwitansi_cc ON kwitansi(cost_center, status);
2788:     CREATE INDEX IF NOT EXISTS idx_kwitansi_cust ON kwitansi(customer_kode, status);
2789:     CREATE INDEX IF NOT EXISTS idx_kwitansi_source ON kwitansi(source_kwitansi_kode);
```

### 1.2 Verbatim `routes/contractor_billing_api.py`

#### A. `get_project_billing_context` (`routes/contractor_billing_api.py:766-1032`)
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
783:             """SELECT kode, nama, keterangan, status, nilai_kontrak, customer_kode,
784:                       lokasi, no_ref_eksternal, anchor_1, branch_id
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
989:                 "nilai_kontrak_sen": nilai_kontrak_sen,
990:                 "customer_kode": cust_kode,
991:                 "lokasi": cc.get("lokasi") or "",
992:                 "no_ref_eksternal": cc.get("no_ref_eksternal") or "",
993:                 "anchor_1": cc.get("anchor_1") or "",
994:                 "resolved_revenue_coa": resolved_coa,
995:             },
996:             "customer": {
997:                 "kode": cust.get("kode") or cust_kode,
998:                 "nama": cust.get("nama") or "-",
999:                 "kontak_nama": cust.get("kontak_nama") or "",
1000:                 "kontak_jabatan": cust.get("kontak_jabatan") or "",
1001:                 "alamat": cust.get("alamat") or "",
1002:                 "kota": cust.get("kota") or "",
1003:                 "npwp": cust.get("npwp") or "",
1004:                 "no_telp": cust.get("no_telp") or "",
1005:             },
1006:             "active_dp_list": active_dp_list,
1007:             "total_active_dp_sen": total_active_dp_sen,
1008:             "total_active_dp_base_sen": total_active_dp_base_sen,
1009:             "total_active_dp_vat_sen": total_active_dp_vat_sen,
1010:             "payment_recap": payment_recap,
1011:             "total_paid_bank_sen": total_paid_bank_sen,
1012:             "remaining_contract_sen": remaining_contract_sen,
1013:             "billing_summary": {
1014:                 "nilai_kontrak_sen": nilai_kontrak_sen,
1015:                 "total_invoiced_bruto_sen": total_invoiced_bruto_sen,
1016:                 "total_invoiced_netto_sen": total_invoiced_netto_sen,
1017:                 "total_dp_amortized_sen": total_dp_amortized_sen,
1018:                 "total_dp_amortized_base_sen": total_dp_amortized_base_sen,
1019:                 "total_dp_amortized_vat_sen": total_dp_amortized_vat_sen,
1020:                 "total_retention_accumulated_sen": total_retention_accumulated_sen,
1021:                 "cumulative_progres_persen": round(cumulative_progres_persen, 2),
1022:                 "remaining_contract_bruto_sen": remaining_contract_bruto_sen,
1023:                 "remaining_progres_persen": round(remaining_progres_persen, 2),
1024:                 "total_posted_termin_count": len(billed_termin_rows),
1025:             },
1026:             "company_tax": {
1027:                 "status_pkp": str(get_setting(c, "status_pkp", "0") or "0").strip(),
1028:                 "pkp_effective_date": (get_setting(c, "pkp_effective_date", "") or "").strip(),
1029:                 "pkp_revoked_date": (get_setting(c, "pkp_revoked_date", "") or "").strip(),
1030:                 "company_ppn_tarif_bp": _resolve_company_ppn_tarif_bp(c),
1031:             },
1032:         }
```

#### B. `create_contractor_billing` (`routes/contractor_billing_api.py:1037-1275`)
```python
1037: @router.post("/api/sales/contractor-billings")
1038: def create_contractor_billing(
1039:     body: ContractorBillingCreate,
1040:     user: dict = Depends(get_current_user),
1041: ):
1042:     """
1043:     Membuat draft usulan kwitansi termin kontraktor pada tabel mandiri kwitansi (DBV-87):
1044:     - kwitansi (status='DRAFT', tipe='TERMIN', link_02=JSON snapshot)
1045:     - Off-balance sheet: Belum membentuk jurnal GL hingga disahkan (POSTED)
1046:     """
1047:     with db() as c:
1048:         branch_id = get_current_branch_id(c)
1049:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
1050: 
1051:         # 1. Verifikasi Proyek & Klien
1052:         cc = row(c.execute(
1053:             """SELECT kode, nama, customer_kode, nilai_kontrak, lokasi, no_ref_eksternal, anchor_1
1054:                FROM cost_centers WHERE kode = ?""", (body.project_kode,)
1055:         ).fetchone())
1056:         if not cc:
1057:             raise HTTPException(404, f"Proyek '{body.project_kode}' tidak ditemukan.")
1058: 
1059:         cust_kode = body.customer_kode or cc.get("customer_kode")
1060:         if not cust_kode:
1061:             raise HTTPException(400, "Customer kode wajib diisi atau ditentukan pada Master Proyek.")
1062: 
1063:         cust = row(c.execute("SELECT kode, nama, npwp, alamat, kontak_nama, kontak_jabatan FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
1064:         if not cust:
1065:             raise HTTPException(404, f"Customer '{cust_kode}' tidak ditemukan.")
1066: 
1067:         # 2. Off-balance Sheet Draft (Sunken Flaw 9 Fix):
1068:         # Draf usulan opname termin belum menyentuh Buku Besar (GL), sehingga bebas diinput
1069:         # tanpa disandera oleh period lock. Period lock hanya ditegakkan saat pengesahan ke GL (Post).
1070: 
1071:         # 3. Hitung Kalkulator Moneter secara Presisi (Integer Sen)
1072:         nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
1073:         if nilai_kontrak_sen <= 0:
1074:             raise HTTPException(400, "Nilai kontrak proyek belum diisi pada Master Proyek (nilai_kontrak > 0).")
1075: 
1076:         if body.progres_persen <= 0:
1077:             raise HTTPException(400, "Bobot prestasi fisik pekerjaan harus lebih besar dari 0%.")
1078: 
1079:         bruto_sen = _calc_percent_of_sen(nilai_kontrak_sen, body.progres_persen)
1080:         if bruto_sen <= 0:
1081:             raise HTTPException(400, "Nilai bruto prestasi harus lebih besar dari 0.")
1082: 
1083:         # Guardrail Anti Over-Billing: Total pengajuan bruto tidak boleh melampaui sisa plafon nilai kontrak
1084:         prev_invoiced_bruto_row = c.execute(
1085:             """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) as total
1086:                FROM kwitansi
1087:                WHERE cost_center = ? 
1088:                  AND tipe IN ('TERMIN', 'LANGSUNG') 
1089:                  AND status IN ('POSTED', 'DRAFT')""",
1090:             (cc["kode"],),
1091:         ).fetchone()
1092:         prev_invoiced_bruto_sen = int(prev_invoiced_bruto_row["total"] if prev_invoiced_bruto_row else 0)
1093: 
1094:         remaining_plafon_bruto = max(0, nilai_kontrak_sen - prev_invoiced_bruto_sen)
1095:         if bruto_sen > remaining_plafon_bruto:
1096:             raise HTTPException(
1097:                 400,
1098:                 f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi sisa plafon nilai kontrak yang tersedia "
1099:                 f"({from_sen(remaining_plafon_bruto):,.2f}). Total pengajuan kumulatif (termasuk draf usulan aktif) tidak boleh melebihi nilai kontrak."
1100:             )
1101: 
1102:         dp_deduction_sen = max(0, int(body.dp_deduction_sen or 0))
1103:         if dp_deduction_sen > 0:
1104:             avail_dp_sen = _get_project_active_dp_sen(c, cust_kode, cc["kode"])
1105:             if dp_deduction_sen > avail_dp_sen:
1106:                 raise HTTPException(
1107:                     400,
1108:                     f"Potongan uang muka ({from_sen(dp_deduction_sen):,.2f}) melebihi saldo DP aktif yang tersedia "
1109:                     f"({from_sen(avail_dp_sen):,.2f}). Periksa kembali mutasi uang muka pelanggan."
1110:                 )
1111: 
1112:         retention_sen = max(0, int(body.retention_sen or 0))
1113:         dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
1114:             c,
1115:             body.tanggal,
1116:             cust_kode,
1117:             cc["kode"],
1118:             branch_id,
1119:             cust.get("npwp"),
1120:             bruto_sen,
1121:             dp_deduction_sen,
1122:             retention_sen,
1123:             bool(body.ppn_enabled),
1124:             body.ppn_tarif_bp,
1125:         )
1126: 
1127:         # 4. Selesaikan Akun Pendapatan Proyek (Zero-COA UI)
1128:         revenue_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
1129:         assert_leaf_coa(c, revenue_coa, "Akun Pendapatan Proyek")
1130: 
1131:         # 5. Selesaikan Akun Piutang Kontrol Global
1132:         ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
1133:         assert_leaf_coa(c, ar_coa, "Akun Piutang")
1134: 
1135:         # 6. Generate Nomor Dokumen Draf (Off-Balance Sheet, TANPA Membakar Nomor Urut Resmi KWT)
1136:         # Format: DFT-KWT-YYMM-XXX
1137:         yymm = datetime.strptime(body.tanggal, '%Y-%m-%d').strftime('%y%m')
1138:         prefix_draft = f"DFT-KWT-{yymm}-"
1139:         max_draft_row = c.execute(
1140:             "SELECT kode FROM kwitansi WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
1141:             (f"{prefix_draft}%",)
1142:         ).fetchone()
1143:         if max_draft_row and max_draft_row["kode"]:
1144:             try:
1145:                 last_seq = int(max_draft_row["kode"].split("-")[-1])
1146:                 next_seq = last_seq + 1
1147:             except Exception:
1148:                 next_seq = 1
1149:         else:
1150:             next_seq = 1
1151: 
1152:         inv_kode = f"{prefix_draft}{next_seq:03d}"
1153: 
1154:         # Hitung urutan termin_ke
1155:         termin_count_row = c.execute(
1156:             "SELECT COUNT(*) as cnt FROM kwitansi WHERE cost_center = ? AND tipe = 'TERMIN'",
1157:             (cc["kode"],),
1158:         ).fetchone()
1159:         termin_ke = (int(termin_count_row["cnt"]) if termin_count_row else 0) + 1
1160: 
1161:         mapped_dp_mode = _map_dp_mode(body.dp_deduction_mode)
1162: 
1163:         # 7. Bangun Snapshot JSON link_02
1164:         total_paid_recap_sen = sum(int(r.get("nilai_sen", 0)) for r in (body.payment_recap or []))
1165:         remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_recap_sen)
1166: 
1167:         snapshot_dict = {
1168:             "contractor_billing": {
1169:                 "version": "1.0",
1170:                 "project_kode": cc["kode"],
1171:                 "project_nama": cc["nama"],
1172:                 "spk_kontrak_no": body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1173:                 "bap_opname_no": body.bap_opname_no or "",
1174:                 "bap_tanggal": body.bap_tanggal or "",
1175:                 "pic_nama": body.pic_nama or "",
1176:                 "pic_jabatan": body.pic_jabatan or "Site Manager / PIC",
1177:                 "site_address": body.site_address or cc.get("lokasi") or "",
1178:                 "calculator": {
1179:                     "nilai_kontrak_sen": nilai_kontrak_sen,
1180:                     "bobot_progres_persen": body.progres_persen,
1181:                     "bruto_prestasi_sen": bruto_sen,
1182:                     "dp_deduction_mode": _unmap_dp_mode_to_ui(mapped_dp_mode),
1183:                     "dp_custom_percent": body.dp_custom_percent or 0.0,
1184:                     "dp_reference_kode": body.dp_reference_kode or "",
1185:                     "dp_deduction_sen": dp_deduction_sen,
1186:                     "dp_base_share_sen": dp_base_share_sen,
1187:                     "dp_vat_share_sen": dp_vat_share_sen,
1188:                     "retention_enabled": body.retention_enabled,
1189:                     "retention_persen": body.retention_persen or 0.0,
1190:                     "retention_sen": retention_sen,
1191:                     "dpp_sen": dpp_sen,
1192:                     "ppn_enabled": bool(body.ppn_enabled),
1193:                     "ppn_tarif_bp": ppn_tarif_bp,
1194:                     "ppn_sen": ppn_sen,
1195:                     "net_billing_sen": total_billing_sen,
1196:                 },
1197:                 "terbilang": terbilang_rupiah(total_billing_sen),
1198:             },
1199:             "payment_recap": body.payment_recap or [],
1200:             "total_paid_sen": total_paid_recap_sen,
1201:             "remaining_contract_sen": remaining_contract_sen,
1202:             "custom_notes": body.custom_notes or "",
1203:         }
1204:         link_02_json = json.dumps(snapshot_dict)
1205: 
1206:         # 8. INSERT ke tabel mandiri kwitansi dengan status DRAFT
1207:         keterangan_hdr = body.keterangan.strip() if body.keterangan else (
1208:             f"Draft Termin Fisik {body.progres_persen}% - {cc['nama']}"
1209:         )
1210: 
1211:         c.execute(
1212:             """INSERT INTO kwitansi (
1213:                 kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
1214:                 no_ref_eksternal, no_bap, tanggal_bap, kontak_nama, kontak_jabatan,
1215:                 lokasi, keterangan, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
1216:                 dp_mode, dp_potongan_persen, dp_potongan_sen,
1217:                 retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
1218:                 dpp_sen, ppn_enabled, tarif_bp, ppn_sen, no_faktur_pajak,
1219:                 nominal_tagihan_sen, nominal_cair_sen, status,
1220:                 branch_id, anchor_1, link_01, link_02, created_by
1221:             ) VALUES (
1222:                 ?, ?, ?, ?, 'TERMIN', ?,
1223:                 ?, ?, ?, ?, ?,
1224:                 ?, ?, ?, ?, ?,
1225:                 ?, ?, ?,
1226:                 ?, ?, ?, 0,
1227:                 ?, ?, ?, ?, ?,
1228:                 ?, ?, 'DRAFT',
1229:                 ?, 'KWITANSI_TERMIN', ?, ?, ?
1230:             )""",
1231:             (
1232:                 inv_kode, body.tanggal, cc["kode"], cust_kode, termin_ke,
1233:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1234:                 body.bap_opname_no or "",
1235:                 body.bap_tanggal or "",
1236:                 body.pic_nama or cust.get("kontak_nama") or "",
1237:                 body.pic_jabatan or cust.get("kontak_jabatan") or "Site Manager / PIC",
1238:                 body.site_address or cc.get("lokasi") or "",
1239:                 keterangan_hdr,
1240:                 nilai_kontrak_sen,
1241:                 body.progres_persen,
1242:                 bruto_sen,
1243:                 mapped_dp_mode,
1244:                 body.dp_custom_percent or 0.0,
1245:                 dp_deduction_sen,
1246:                 1 if body.retention_enabled else 0,
1247:                 body.retention_persen or 0.0,
1248:                 retention_sen,
1249:                 dpp_sen,
1250:                 1 if body.ppn_enabled else 0,
1251:                 ppn_tarif_bp if body.ppn_enabled else 0,
1252:                 ppn_sen,
1253:                 (body.no_faktur_pajak or "").strip(),
1254:                 total_billing_sen,
1255:                 total_billing_sen,
1256:                 branch_id,
1257:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1258:                 link_02_json,
1259:                 actor,
1260:             ),
1261:         )
1262: 
1263:         write_audit(c, table="kwitansi", record_id=inv_kode, action="INSERT", new_value={"kode": inv_kode, "status": "DRAFT"}, user=actor)
1264: 
1265:         return {
1266:             "status": "success",
1267:             "message": f"Draf usulan penagihan '{inv_kode}' berhasil dibuat (Status: DRAFT / Bebas Jurnal GL). Nomor urut resmi kwitansi (KWT-...) belum diterbitkan hingga dokumen disahkan ke GL.",
1268:             "kode": inv_kode,
1269:             "journal_kode": "",
1270:             "billing_status": "DRAFT",
1271:             "total_sen": total_billing_sen,
1272:             "dpp_sen": dpp_sen,
1273:             "ppn_sen": ppn_sen,
1274:             "progres_persen": body.progres_persen,
1275:         }
```

#### C. `update_contractor_billing_draft` (`routes/contractor_billing_api.py:1280-1490`)
```python
1280: @router.put("/api/sales/contractor-billings/{kode}")
1281: def update_contractor_billing_draft(
1282:     kode: str,
1283:     body: ContractorBillingCreate,
1284:     user: dict = Depends(get_current_user),
1285: ):
1286:     """
1287:     Mengupdate data draft usulan kwitansi termin sebelum disahkan ke GL:
1288:     - Hanya diizinkan untuk dokumen berstatus DRAFT dan belum dijurnal pada tabel kwitansi.
1289:     - Menghindari penghapusan-lalu-buat-ulang yang membakar nomor.
1290:     """
1291:     with db() as c:
1292:         branch_id = get_current_branch_id(c)
1293:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
1294: 
1295:         inv = row(c.execute(
1296:             "SELECT * FROM kwitansi WHERE kode = ?",
1297:             (kode,),
1298:         ).fetchone())
1299: 
1300:         if not inv:
1301:             raise HTTPException(404, f"Draf kwitansi '{kode}' tidak ditemukan.")
1302:         if inv["branch_id"] != branch_id:
1303:             raise HTTPException(403, f"Draf kwitansi '{kode}' tidak ditemukan pada cabang aktif.")
1304: 
1305:         # Immutability Guard: Dokumen yang sudah POSTED dilarang diubah
1306:         if inv["status"] != "DRAFT" or (inv.get("journal_kode") and inv["journal_kode"].strip()):
1307:             raise HTTPException(
1308:                 400,
1309:                 f"Kwitansi '{kode}' telah disahkan ke GL (Status: {inv['status']}) dan tidak dapat diedit.",
1310:             )
1311: 
1312:         # 1. Verifikasi Proyek & Klien
1313:         cc = row(c.execute(
1314:             "SELECT kode, nama, customer_kode, nilai_kontrak, lokasi, no_ref_eksternal, anchor_1 FROM cost_centers WHERE kode = ?",
1315:             (body.project_kode,)
1316:         ).fetchone())
1317:         if not cc:
1318:             raise HTTPException(404, f"Proyek '{body.project_kode}' tidak ditemukan.")
1319: 
1320:         cust_kode = body.customer_kode or cc.get("customer_kode")
1321:         if not cust_kode:
1322:             raise HTTPException(400, "Customer kode wajib diisi atau ditentukan pada Master Proyek.")
1323: 
1324:         # 2. Off-balance Sheet Draft: Bebas direvisi tanpa period lock
1325: 
1326:         # 3. Hitung Kalkulator Moneter
1327:         nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
1328:         if nilai_kontrak_sen <= 0:
1329:             raise HTTPException(400, "Nilai kontrak proyek belum diisi pada Master Proyek (nilai_kontrak > 0).")
1330: 
1331:         if body.progres_persen <= 0:
1332:             raise HTTPException(400, "Bobot prestasi fisik pekerjaan harus lebih besar dari 0%.")
1333: 
1334:         bruto_sen = _calc_percent_of_sen(nilai_kontrak_sen, body.progres_persen)
1335:         if bruto_sen <= 0:
1336:             raise HTTPException(400, "Nilai bruto prestasi harus lebih besar dari 0.")
1337: 
1338:         # Guardrail Anti Over-Billing: Total pengajuan bruto tidak boleh melampaui sisa plafon nilai kontrak
1339:         prev_invoiced_bruto_row = c.execute(
1340:             """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) as total
1341:                FROM kwitansi
1342:                WHERE cost_center = ? 
1343:                  AND tipe IN ('TERMIN', 'LANGSUNG') 
1344:                  AND status IN ('POSTED', 'DRAFT')
1345:                  AND kode != ?""",
1346:             (cc["kode"], kode),
1347:         ).fetchone()
1348:         prev_invoiced_bruto_sen = int(prev_invoiced_bruto_row["total"] if prev_invoiced_bruto_row else 0)
1349: 
1350:         remaining_plafon_bruto = max(0, nilai_kontrak_sen - prev_invoiced_bruto_sen)
1351:         if bruto_sen > remaining_plafon_bruto:
1352:             raise HTTPException(
1353:                 400,
1354:                 f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi sisa plafon nilai kontrak yang tersedia "
1355:                 f"({from_sen(remaining_plafon_bruto):,.2f}). Total pengajuan kumulatif (termasuk draf usulan aktif) tidak boleh melebihi nilai kontrak."
1356:             )
1357: 
1358:         dp_deduction_sen = max(0, int(body.dp_deduction_sen or 0))
1359:         if dp_deduction_sen > 0:
1360:             avail_dp_sen = _get_project_active_dp_sen(c, cust_kode, cc["kode"])
1361:             if dp_deduction_sen > avail_dp_sen:
1362:                 raise HTTPException(
1363:                     400,
1364:                     f"Potongan uang muka ({from_sen(dp_deduction_sen):,.2f}) melebihi saldo DP aktif yang tersedia "
1365:                     f"({from_sen(avail_dp_sen):,.2f}). Periksa kembali mutasi uang muka pelanggan."
1366:                 )
1367: 
1368:         retention_sen = max(0, int(body.retention_sen or 0))
1369:         dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
1370:             c,
1371:             body.tanggal,
1372:             cust_kode,
1373:             cc["kode"],
1374:             branch_id,
1375:             None,
1376:             bruto_sen,
1377:             dp_deduction_sen,
1378:             retention_sen,
1379:             bool(body.ppn_enabled),
1380:             body.ppn_tarif_bp,
1381:             fetch_cust_npwp=True,
1382:         )
1383: 
1384:         mapped_dp_mode = _map_dp_mode(body.dp_deduction_mode)
1385: 
1386:         # 4. Bangun Snapshot JSON link_02 baru
1387:         total_paid_recap_sen = sum(int(r.get("nilai_sen", 0)) for r in (body.payment_recap or []))
1388:         remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_recap_sen)
1389: 
1390:         snapshot_dict = {
1391:             "contractor_billing": {
1392:                 "version": "1.0",
1393:                 "project_kode": cc["kode"],
1394:                 "project_nama": cc["nama"],
1395:                 "spk_kontrak_no": body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1396:                 "bap_opname_no": body.bap_opname_no or "",
1397:                 "bap_tanggal": body.bap_tanggal or "",
1398:                 "pic_nama": body.pic_nama or "",
1399:                 "pic_jabatan": body.pic_jabatan or "Site Manager / PIC",
1400:                 "site_address": body.site_address or cc.get("lokasi") or "",
1401:                 "calculator": {
1402:                     "nilai_kontrak_sen": nilai_kontrak_sen,
1403:                     "bobot_progres_persen": body.progres_persen,
1404:                     "bruto_prestasi_sen": bruto_sen,
1405:                     "dp_deduction_mode": _unmap_dp_mode_to_ui(mapped_dp_mode),
1406:                     "dp_custom_percent": body.dp_custom_percent or 0.0,
1407:                     "dp_reference_kode": body.dp_reference_kode or "",
1408:                     "dp_deduction_sen": dp_deduction_sen,
1409:                     "dp_base_share_sen": dp_base_share_sen,
1410:                     "dp_vat_share_sen": dp_vat_share_sen,
1411:                     "retention_enabled": body.retention_enabled,
1412:                     "retention_persen": body.retention_persen or 0.0,
1413:                     "retention_sen": retention_sen,
1414:                     "dpp_sen": dpp_sen,
1415:                     "ppn_enabled": bool(body.ppn_enabled),
1416:                     "ppn_tarif_bp": ppn_tarif_bp,
1417:                     "ppn_sen": ppn_sen,
1418:                     "net_billing_sen": total_billing_sen,
1419:                 },
1420:                 "terbilang": terbilang_rupiah(total_billing_sen),
1421:             },
1422:             "payment_recap": body.payment_recap or [],
1423:             "total_paid_sen": total_paid_recap_sen,
1424:             "remaining_contract_sen": remaining_contract_sen,
1425:             "custom_notes": body.custom_notes or "",
1426:         }
1427:         link_02_json = json.dumps(snapshot_dict)
1428: 
1429:         keterangan_hdr = body.keterangan.strip() if body.keterangan else (
1430:             f"Draft Termin Fisik {body.progres_persen}% - {cc['nama']}"
1431:         )
1432: 
1433:         c.execute(
1434:             """UPDATE kwitansi
1435:                SET tanggal = ?, customer_kode = ?, cost_center = ?,
1436:                    no_ref_eksternal = ?, no_bap = ?, tanggal_bap = ?,
1437:                    kontak_nama = ?, kontak_jabatan = ?, lokasi = ?, keterangan = ?,
1438:                    nilai_kontrak_sen = ?, progres_persen = ?, bruto_prestasi_sen = ?,
1439:                    dp_mode = ?, dp_potongan_persen = ?, dp_potongan_sen = ?,
1440:                    retensi_enabled = ?, retensi_persen = ?, retensi_potongan_sen = ?,
1441:                    dpp_sen = ?, ppn_enabled = ?, tarif_bp = ?, ppn_sen = ?,
1442:                    no_faktur_pajak = ?, nominal_tagihan_sen = ?, nominal_cair_sen = ?,
1443:                    link_01 = ?, link_02 = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ?
1444:                WHERE kode = ?""",
1445:             (
1446:                 body.tanggal,
1447:                 cust_kode,
1448:                 cc["kode"],
1449:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1450:                 body.bap_opname_no or "",
1451:                 body.bap_tanggal or "",
1452:                 body.pic_nama or "",
1453:                 body.pic_jabatan or "Site Manager / PIC",
1454:                 body.site_address or cc.get("lokasi") or "",
1455:                 keterangan_hdr,
1456:                 nilai_kontrak_sen,
1457:                 body.progres_persen,
1458:                 bruto_sen,
1459:                 mapped_dp_mode,
1460:                 body.dp_custom_percent or 0.0,
1461:                 dp_deduction_sen,
1462:                 1 if body.retention_enabled else 0,
1463:                 body.retention_persen or 0.0,
1464:                 retention_sen,
1465:                 dpp_sen,
1466:                 1 if body.ppn_enabled else 0,
1467:                 ppn_tarif_bp if body.ppn_enabled else 0,
1468:                 ppn_sen,
1469:                 (body.no_faktur_pajak or "").strip(),
1470:                 total_billing_sen,
1471:                 total_billing_sen,
1472:                 body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
1473:                 link_02_json,
1474:                 actor,
1475:                 kode,
1476:             ),
1477:         )
1478: 
1479:         write_audit(c, table="kwitansi", record_id=kode, action="UPDATE", old_value=inv, user=actor)
1480: 
1481:         return {
1482:             "status": "success",
1483:             "message": f"Draf usulan penagihan '{kode}' berhasil diperbarui.",
1484:             "kode": kode,
1485:             "billing_status": "DRAFT",
1486:             "total_sen": total_billing_sen,
1487:             "dpp_sen": dpp_sen,
1488:             "ppn_sen": ppn_sen,
1489:             "progres_persen": body.progres_persen,
1490:         }
```

#### D. Fungsi Lain di `routes/contractor_billing_api.py` (`post_contractor_billing`, `void_contractor_billing`, `delete_contractor_billing_draft`, `list_contractor_billings`, `post_retention_claim`, `_get_kwitansi_paid_map`, `verify_kwitansi_outstanding`)

- **`_get_kwitansi_paid_map` & `verify_kwitansi_outstanding` (`L274-365`)**: Sudah memfilter `ph.branch_id = ?`, `UPPER(COALESCE(ph.status, '')) <> 'DRAFT'`, dan `kw.branch_id == branch_id` (di Python). *(Catatan minor: `L286` memakai `ph.status <> 'VOID'` tanpa `UPPER`, meski `status` dikunci oleh aturan/uppercase).*
- **`post_contractor_billing` (`L1501-1773`)**:
```python
1501: @router.post("/api/sales/contractor-billings/{kode}/post")
1502: def post_contractor_billing(
1503:     kode: str,
1504:     body: Optional[PostContractorBillingBody] = None,
1505:     user: dict = Depends(get_current_user),
1506: ):
1507:     """
1508:     Mengesahkan Kwitansi Termin dari DRAFT ke Buku Besar (GL) pada tabel mandiri kwitansi (DBV-87):
1509:     Membukukan Jurnal Multilateral Komposit:
1510:     - (Dr) Piutang Usaha Proyek  (Net Tagihan Bersih)
1511:     - (Dr) Titipan Uang Muka    (Amortisasi Potongan DP, jika ada)
1512:     - (Dr) Piutang Retensi      (Potongan Jaminan Garansi, jika ada)
1513:     - (Cr) Pendapatan Proyek    (Bruto Nilai Prestasi Fisik Penuh)
1514:     Total Debet == Total Kredit (Zero-Sum Invariant).
1515:     """
1516:     with db() as c:
1517:         branch_id = get_current_branch_id(c)
1518:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
1519: 
1520:         # 1. Fetch Draf Kwitansi dari tabel kwitansi
1521:         inv = row(c.execute(
1522:             "SELECT * FROM kwitansi WHERE kode = ?",
1523:             (kode,),
1524:         ).fetchone())
1525: 
1526:         if not inv:
1527:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
1528:         if inv["branch_id"] != branch_id:
1529:             raise HTTPException(403, f"Kwitansi termin '{kode}' bukan milik cabang aktif.")
1530:         if inv["status"] == TransactionStatus.VOID.value or inv["status"] == "VOID":
1531:             raise HTTPException(400, f"Kwitansi termin '{kode}' telah di-void dan tidak dapat diposting.")
1532:         if inv.get("journal_kode") and inv["journal_kode"].strip():
1533:             raise HTTPException(400, f"Kwitansi termin '{kode}' sudah diposting sebelumnya dengan jurnal '{inv['journal_kode']}'.")
1534: 
1535:         # 2. Period Lock Check
1536:         check_period_lock(c, inv["tanggal"])
1537: 
1538:         # 3. Ekstraksi Angka Moneter dari Kolom Fisik kwitansi
1539:         dp_deduction_sen = max(0, int(inv.get("dp_potongan_sen") or 0))
1540:         retention_sen = max(0, int(inv.get("retensi_potongan_sen") or 0))
1541:         ppn_tarif_bp = int(inv.get("tarif_bp") or _resolve_company_ppn_tarif_bp(c, inv.get("tanggal")))
1542: 
1543:         bruto_sen, dpp_sen, ppn_sen, total_billing_sen = _resolve_kwitansi_stored_totals(
1544:             inv, dp_deduction_sen, retention_sen
1545:         )
1546: 
1547:         # 4. Resolve Akun COA yang Terlibat
1548:         # a. Akun Piutang Usaha Proyek
1549:         akun_piutang = require_setting(c, "akun_piutang", "Piutang Usaha")
1550:         assert_leaf_coa(c, akun_piutang, "Akun Piutang (akun_piutang)")
1551: 
1552:         # b. Akun Pendapatan Proyek
1553:         cc = row(c.execute(
1554:             "SELECT kode, nama, anchor_1 FROM cost_centers WHERE kode = ?",
1555:             (inv["cost_center"],),
1556:         ).fetchone()) or {}
1557: 
1558:         revenue_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
1559:         assert_leaf_coa(c, revenue_coa, "Akun Pendapatan Proyek")
1560: 
1561:         # c. Akun Uang Muka Pelanggan (jika ada potongan DP)
1562:         akun_dp = _resolve_dp_coa(c, required=True) if dp_deduction_sen > 0 else None
1563: 
1564:         # d. Akun Piutang Retensi Proyek (jika ada retensi garansi)
1565:         akun_retensi = _resolve_retention_ar_coa(c) if retention_sen > 0 else None
1566: 
1567:         dp_plan = (
1568:             _plan_dp_amortization_splits(c, inv["customer_kode"], inv["cost_center"], branch_id, dp_deduction_sen, akun_dp)
1569:             if dp_deduction_sen > 0 and akun_dp
1570:             else {"allocations": [], "total_base_share": 0, "total_vat_share": 0}
1571:         )
1572:         total_dp_base_share = int(dp_plan["total_base_share"])
1573:         total_dp_vat_share = int(dp_plan["total_vat_share"])
1574:         if total_dp_vat_share > 0 and (not bool(inv.get("ppn_enabled")) or ppn_sen <= 0):
1575:             if is_pkp_effective_for_date(c, inv["tanggal"]):
1576:                 raise HTTPException(
1577:                     400,
1578:                     "Potongan uang muka berasal dari DP ber-PPN. Selama status PKP aktif pada tanggal penagihan, "
1579:                     "kwitansi termin wajib mengenakan PPN (ppn_enabled=True) sebelum disahkan ke Buku Besar."
1580:                 )
1581: 
1582:         # e. Akun Utang PPN Keluaran (hanya jika kwitansi mengenakan PPN)
1583:         akun_ppn = None
1584:         cust_npwp = ""
1585:         if ppn_sen > 0:
1586:             akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
1587:             assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")
1588:             cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
1589:             cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
1590:             assert_pkp_effective_for_date(c, inv["tanggal"])
1591:             # [FAIL-CLOSED UPSTREAM GATEKEEPING] Validasi kepatuhan NPWP pelanggan sebelum posting GL
1592:             assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=True)
1593: 
1594:         # 5. Bangun Baris Jurnal Komposit
1595:         # (Dr) Piutang Usaha: total_billing_sen (DPP sisa + PPN atas DPP sisa)
1596:         # (Dr) Titipan Uang Muka: total_dp_base_share (porsi pokok DP yang telah diakui; PPN DP sudah dicatat saat DP diterima)
1597:         # (Dr) Piutang Retensi: retention_sen (jika ada)
1598:         # (Cr) Pendapatan Proyek: bruto_sen
1599:         # (Cr) Utang PPN Keluaran: ppn_sen (jika ada)
1600:         # Total Debet == Total Kredit (Zero-Sum Invariant)
1601:         journal_lines = [
1602:             JournalLine(
1603:                 coa_kode=akun_piutang,
1604:                 debit=from_sen(total_billing_sen),
1605:                 keterangan=f"Hak Tagih Piutang Kwitansi Netto: {kode}",
1606:                 customer_kode=inv["customer_kode"],
1607:                 cost_center=inv["cost_center"],
1608:             )
1609:         ]
1610: 
1611:         if dp_deduction_sen > 0 and akun_dp:
1612:             if total_dp_base_share > 0:
1613:                 journal_lines.append(
1614:                     JournalLine(
1615:                         coa_kode=akun_dp,
1616:                         debit=from_sen(total_dp_base_share),
1617:                         keterangan=f"Amortisasi Potongan DP Kwitansi (pokok): {kode}",
1618:                         customer_kode=inv["customer_kode"],
1619:                         cost_center=inv["cost_center"],
1620:                     )
1621:                 )
1622: 
1623:         if retention_sen > 0 and akun_retensi:
1624:             journal_lines.append(
1625:                 JournalLine(
1626:                     coa_kode=akun_retensi,
1627:                     debit=from_sen(retention_sen),
1628:                     keterangan=f"Piutang Retensi Garansi Kwitansi: {kode}",
1629:                     customer_kode=inv["customer_kode"],
1630:                     cost_center=inv["cost_center"],
1631:                 )
1632:             )
1633: 
1634:         journal_lines.append(
1635:             JournalLine(
1636:                 coa_kode=revenue_coa,
1637:                 kredit=from_sen(bruto_sen),
1638:                 keterangan=f"Pengakuan Pendapatan Prestasi Fisik Proyek: {kode}",
1639:                 customer_kode=inv["customer_kode"],
1640:                 cost_center=inv["cost_center"],
1641:             )
1642:         )
1643: 
1644:         if ppn_sen > 0 and akun_ppn:
1645:             journal_lines.append(
1646:                 JournalLine(
1647:                     coa_kode=akun_ppn,
1648:                     kredit=from_sen(ppn_sen),
1649:                     keterangan=f"Utang PPN Keluaran Kwitansi: {kode}",
1650:                     customer_kode=inv["customer_kode"],
1651:                     cost_center=inv["cost_center"],
1652:                 )
1653:             )
1654: 
1655:         # 6. Validasi Moneter Balance (Debit == Kredit)
1656:         check_lines = [
1657:             {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
1658:             for l in journal_lines
1659:         ]
1660:         if not verify_journal_balance(check_lines):
1661:             raise HTTPException(400, "Jurnal komposit kwitansi termin tidak seimbang sebelum posting.")
1662: 
1663:         # 7. Terbitkan Nomor Urut Resmi Kwitansi (KWT-YYMM-XXXX)
1664:         official_kode = generate_kode(c, "kwitansi", transaction_date=inv["tanggal"])
1665: 
1666:         # 8. Eksekusi Pembukuan Jurnal ke GL
1667:         jnl_kode = write_journal(
1668:             c,
1669:             JournalPayload(
1670:                 tanggal=inv["tanggal"],
1671:                 no_dokumen=generate_kode(c, "journal", transaction_date=inv["tanggal"]),
1672:                 modul="PJ",
1673:                 keterangan=f"Sahkan Kwitansi Termin: {official_kode} (Draf: {kode}) — {inv['keterangan'] or cc.get('nama', '')}",
1674:                 source_type="kwitansi",
1675:                 source_kode=official_kode,
1676:                 customer_kode=inv["customer_kode"],
1677:                 cost_center=inv["cost_center"],
1678:                 lines=journal_lines,
1679:                 mata_uang_kode="IDR",
1680:                 kurs="1.00",
1681:                 created_by=actor,
1682:             ),
1683:         )
1684: 
1685:         # 9. Promosikan Draf Kwitansi menjadi Dokumen Sah Ber-Nomor Urut Resmi (official_kode)
1686:         new_spk = (body.spk_kontrak_no.strip() if body and body.spk_kontrak_no else None) or inv.get("no_ref_eksternal") or ""
1687:         new_bap = (body.bap_opname_no.strip() if body and body.bap_opname_no else None) or inv.get("no_bap") or ""
1688:         new_bap_tgl = (body.bap_tanggal.strip() if body and body.bap_tanggal else None) or inv.get("tanggal_bap") or ""
1689: 
1690:         c.execute(
1691:             """UPDATE kwitansi
1692:                SET kode = ?,
1693:                    status = 'POSTED',
1694:                    journal_kode = ?,
1695:                    no_ref_eksternal = ?,
1696:                    no_bap = ?,
1697:                    tanggal_bap = ?,
1698:                    posted_at = CURRENT_TIMESTAMP,
1699:                    posted_by = ?,
1700:                    link_01 = ?,
1701:                    updated_at = CURRENT_TIMESTAMP,
1702:                    updated_by = ?
1703:                WHERE kode = ?""",
1704:             (official_kode, jnl_kode, new_spk, new_bap, new_bap_tgl, actor, kode, actor, kode),
1705:         )
1706: 
1707:         if ppn_sen > 0:
1708:             record_tax_ledger_entry(c, {
1709:                 "no_dokumen": official_kode,
1710:                 "modul_sumber": "contractor_billing",
1711:                 "partner_kode": inv["customer_kode"] or "",
1712:                 "npwp_saat_transaksi": cust_npwp,
1713:                 "dpp_sen": dpp_sen,
1714:                 "tarif_bps": ppn_tarif_bp,
1715:                 "tax_nominal_sen": ppn_sen,
1716:                 "tax_jenis_kode": "PPN",
1717:                 "journal_kode": jnl_kode,
1718:             })
1719: 
1720:         # 10. Auto-Drain Saldo DP Aktif di Subledger (payment_in_lines)
1721:         if dp_deduction_sen > 0 and dp_plan["allocations"]:
1722:             for item in dp_plan["allocations"]:
1723:                 max_id_row = c.execute(
1724:                     "SELECT COALESCE(MAX(id), 0) as max_id FROM payment_in_lines WHERE header_kode = ?",
1725:                     (item["dp_kode"],),
1726:                 ).fetchone()
1727:                 next_line_id = (max_id_row["max_id"] if max_id_row else 0) + 1
1728: 
1729:                 c.execute(
1730:                     """INSERT INTO payment_in_lines (
1731:                         header_kode, id, sales_invoice_kode, nominal_alokasi,
1732:                         keterangan, branch_id, link_01, link_02
1733:                     ) VALUES (?, ?, NULL, ?, ?, ?, ?, ?)""",
1734:                     (
1735:                         item["dp_kode"],
1736:                         next_line_id,
1737:                         item["potong_ini"],
1738:                         f"Pemotongan DP Termin Kontraktor {official_kode}",
1739:                         branch_id,
1740:                         official_kode,
1741:                         "KWITANSI_DP_AMORTIZATION",
1742:                     ),
1743:                 )
1744: 
1745:                 if item["exhausted"]:
1746:                     c.execute(
1747:                         "UPDATE payment_in_header SET anchor_2 = 'APPLIED' WHERE kode = ?",
1748:                         (item["dp_kode"],),
1749:                     )
1750: 
1751:         write_audit(
1752:             c,
1753:             table="kwitansi",
1754:             record_id=official_kode,
1755:             action="UPDATE",
1756:             old_value={"draft_kode": kode, "status": "DRAFT"},
1757:             new_value={"official_kode": official_kode, "journal_kode": jnl_kode, "status": "POSTED"},
1758:             user=actor,
1759:         )
1760: 
1761:         return {
1762:             "status": "success",
1763:             "message": f"Kwitansi termin berhasil disahkan ke Buku Besar dengan Nomor Resmi '{official_kode}' (Jurnal GL: {jnl_kode}). "
1764:                        f"Piutang Usaha Netto {from_sen(total_billing_sen)}, Potongan DP {from_sen(dp_deduction_sen)}, "
1765:                        f"Retensi {from_sen(retention_sen)}, dan Pendapatan {from_sen(bruto_sen)} telah dibukukan.",
1766:             "kode": official_kode,
1767:             "draft_kode": kode,
1768:             "journal_kode": jnl_kode,
1769:             "billing_status": "POSTED",
1770:             "total_sen": total_billing_sen,
1771:             "net_billing_sen": total_billing_sen,
1772:             "bruto_sen": bruto_sen,
1773:         }
```

- **`void_contractor_billing` (`L1778-2277`)**:
```python
1778: @router.post("/api/sales/contractor-billings/{kode}/void")
1779: def void_contractor_billing(
1780:     kode: str,
1781:     body: VoidContractorBillingBody,
1782:     user: dict = Depends(get_current_user),
1783: ):
1784:     """
1785:     Membatalkan (VOID) kwitansi termin resmi (POSTED) dan membukukan jurnal pembalik komposit PSAK 72 pada tabel kwitansi.
1786:     - Menolak void jika ada pembayaran kas/bank aktif di payment_in_lines
1787:     - Memverifikasi period lock untuk tanggal void
1788:     - Membukukan Jurnal Pembalik Multilateral PSAK 72:
1789:         (Debet) Pendapatan Proyek (bruto)
1790:         (Kredit) Piutang Usaha Netto
1791:         (Kredit) Titipan Uang Muka (jika ada pemotongan DP)
1792:         (Kredit) Piutang Retensi (jika ada retensi)
1793:     - Memulihkan saldo subledger DP Klien di payment_in_lines & payment_in_header
1794:     - Memperbarui status kwitansi menjadi 'VOID' dan mencatat audit trail
1795:     """
1796:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
1797:     with db() as c:
1798:         branch_id = get_current_branch_id(c)
1799: 
1800:         # 1. Fetch dokumen kwitansi
1801:         inv = row(c.execute(
1802:             "SELECT * FROM kwitansi WHERE kode = ?",
1803:             (kode,),
1804:         ).fetchone())
1805: 
1806:         if not inv:
1807:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
1808: 
1809:         if inv["branch_id"] != branch_id:
1810:             raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")
1811: 
1812:         # Guard: Sudah di-void
1813:         if inv["status"] == "VOID" or inv["status"] == TransactionStatus.VOID.value:
1814:             raise HTTPException(400, f"Kwitansi termin '{kode}' sudah dibatalkan (VOID) sebelumnya.")
1815: 
1816:         if inv["status"] != "POSTED":
1817:             raise HTTPException(
1818:                 400,
1819:                 f"Hanya kwitansi termin resmi berstatus 'POSTED' yang dapat dibatalkan via VOID (Status: {inv['status']}). "
1820:                 "Untuk draf sementara (DFT-...), gunakan menu Hapus Draf.",
1821:             )
1822: 
1823:         # 2. Guard: Cek pelunasan kas/bank aktif dan alokasi DP lanjutan
1824:         active_settlement = c.execute(
1825:             """SELECT COUNT(*) as cnt FROM payment_in_lines pl
1826:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
1827:                WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
1828:                  AND ph.status <> 'VOID'
1829:                  AND NOT (
1830:                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
1831:                      OR (COALESCE(ph.anchor_1, '') = 'DP'
1832:                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
1833:                  )""",
1834:             (kode, kode),
1835:         ).fetchone()["cnt"]
1836: 
1837:         if active_settlement > 0:
1838:             raise HTTPException(
1839:                 400,
1840:                 "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki transaksi pembayaran/pelunasan bank atau alokasi DP lanjutan yang aktif. "
1841:                 "Batalkan penerimaan pelunasan bank atau alokasi DP terlebih dahulu sebelum membatalkan kwitansi termin.",
1842:             )
1843: 
1844:         # Guard: Mutasi Bank (Bank Statements)
1845:         bank_stmt_count = c.execute(
1846:             "SELECT COUNT(*) as cnt FROM bank_statements WHERE ref_kode = ?",
1847:             (kode,),
1848:         ).fetchone()["cnt"]
1849:         if bank_stmt_count > 0:
1850:             raise HTTPException(
1851:                 400,
1852:                 "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki mutasi bank aktif yang tertaut. "
1853:                 "Batalkan pelunasan Bank terlebih dahulu.",
1854:             )
1855: 
1856:         # 3. Validasi Period Lock untuk Tanggal Terbit Asli dan Tanggal Void
1857:         check_period_lock(c, str(inv["tanggal"])[:10])
1858:         tgl_void = (body.tanggal_void or "").strip() or get_current_date_str()
1859:         check_period_lock(c, tgl_void)
1860: 
1861:         # ── CABANG 1: Dokumen adalah Pencairan Retensi (tipe = 'RETENSI') ───
1862:         if inv["tipe"] == "RETENSI":
1863:             source_kw_kode = inv.get("source_kwitansi_kode") or inv.get("link_01") or ""
1864:             dpp_sen = int(inv.get("dpp_sen") or 0)
1865:             ppn_sen = int(inv.get("ppn_sen") or 0)
1866:             total_tagihan_sen = int(inv.get("nominal_tagihan_sen") or (dpp_sen + ppn_sen))
1867: 
1868:             # Resolve COA
1869:             ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
1870:             assert_leaf_coa(c, ar_coa, "Akun Piutang")
1871: 
1872:             retention_ar_coa = _resolve_retention_ar_coa(c)
1873: 
1874:             ppn_out_coa = None
1875:             if ppn_sen > 0:
1876:                 ppn_out_coa = require_setting(c, "akun_ppn_keluaran", "Utang PPN Keluaran")
1877:                 assert_leaf_coa(c, ppn_out_coa, "Akun Utang PPN Keluaran")
1878: 
1879:             # Jurnal Pembalik Retensi Simetris:
1880:             # (Dr) Piutang Retensi: dpp_sen (memulihkan saldo retensi di Neraca)
1881:             # (Dr) Utang PPN Keluaran: ppn_sen (jika ada)
1882:             # (Cr) Piutang Usaha: total_tagihan_sen (menghapus hak tagih retensi)
1883:             reversal_lines = [
1884:                 JournalLine(
1885:                     coa_kode=retention_ar_coa,
1886:                     debit=from_sen(dpp_sen),
1887:                     keterangan=f"Reversal Klaim Retensi: {kode} — Pemulihan Saldo Retensi",
1888:                     customer_kode=inv["customer_kode"],
1889:                 ),
1890:             ]
1891:             if ppn_sen > 0 and ppn_out_coa:
1892:                 reversal_lines.append(
1893:                     JournalLine(
1894:                         coa_kode=ppn_out_coa,
1895:                         debit=from_sen(ppn_sen),
1896:                         keterangan=f"Reversal PPN Retensi: {kode}",
1897:                         customer_kode=inv["customer_kode"],
1898:                     )
1899:                 )
1900:             reversal_lines.append(
1901:                 JournalLine(
1902:                     coa_kode=ar_coa,
1903:                     kredit=from_sen(total_tagihan_sen),
1904:                     keterangan=f"Reversal Piutang Retensi: {kode} — {body.alasan.strip()}",
1905:                     customer_kode=inv["customer_kode"],
1906:                 )
1907:             )
1908: 
1909:             # Validasi zero-sum jurnal pembalik
1910:             check_lines = [
1911:                 {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
1912:                 for l in reversal_lines
1913:             ]
1914:             if not verify_journal_balance(check_lines):
1915:                 raise HTTPException(400, "Jurnal pembalik pencairan retensi tidak seimbang.")
1916: 
1917:             # Bukukan Jurnal Pembalik ke GL
1918:             raw_rev_jnl = generate_kode(c, "journal", transaction_date=tgl_void)
1919:             rev_jnl_kode = write_journal(
1920:                 c,
1921:                 JournalPayload(
1922:                     tanggal=tgl_void,
1923:                     no_dokumen=raw_rev_jnl,
1924:                     modul="PJ",
1925:                     keterangan=f"Pembatalan (VOID) Klaim Retensi {kode} — {body.alasan.strip()}",
1926:                     source_type="reversal",
1927:                     source_kode=inv.get("journal_kode") or kode,
1928:                     reversal_of_kode=inv.get("journal_kode") or "",
1929:                     customer_kode=inv["customer_kode"],
1930:                     cost_center=inv["cost_center"],
1931:                     lines=reversal_lines,
1932:                     mata_uang_kode="IDR",
1933:                     kurs="1.00",
1934:                     created_by=actor,
1935:                 ),
1936:             )
1937: 
1938:             # Tandai jurnal asli sebagai VOID
1939:             if inv.get("journal_kode"):
1940:                 now_ts = get_current_time_str()
1941:                 c.execute(
1942:                     """UPDATE journal_header
1943:                        SET is_void = 1, void_at = ?, void_by = ?, void_reason = ?
1944:                        WHERE kode = ? AND is_void = 0""",
1945:                     (now_ts, actor, body.alasan.strip(), inv["journal_kode"]),
1946:                 )
1947: 
1948:             # Update kwitansi status menjadi VOID
1949:             c.execute(
1950:                 """UPDATE kwitansi
1951:                    SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
1952:                        void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
1953:                        updated_at = CURRENT_TIMESTAMP, updated_by = ?
1954:                    WHERE kode = ?""",
1955:                 (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
1956:             )
1957: 
1958:             # Reversal audit trail subledger pajak saat klaim retensi di-void
1959:             existing_tax_entries = rows(c.execute(
1960:                 "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing_retention' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
1961:                 (kode,)
1962:             ).fetchall())
1963:             for te in existing_tax_entries:
1964:                 record_tax_ledger_entry(c, {
1965:                     "no_dokumen": f"REV-{kode}",
1966:                     "modul_sumber": "contractor_billing_retention_void",
1967:                     "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
1968:                     "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
1969:                     "dpp_sen": -int(te["dpp_sen"]),
1970:                     "tarif_bps": int(te["tarif_bps"]),
1971:                     "tax_nominal_sen": -int(te["tax_nominal_sen"]),
1972:                     "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
1973:                     "branch_id": branch_id,
1974:                     "journal_kode": rev_jnl_kode,
1975:                     "link_01": rev_jnl_kode,
1976:                     "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
1977:                 }, allow_offset=True)
1978: 
1979:             # Pulihkan status kwitansi termin induk sumber agar dapat dicairkan kembali
1980:             if source_kw_kode:
1981:                 c.execute(
1982:                     "UPDATE kwitansi SET is_retensi_claimed = 0, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
1983:                     (actor, source_kw_kode),
1984:                 )
1985: 
1986:             write_audit(
1987:                 c,
1988:                 table="kwitansi",
1989:                 record_id=kode,
1990:                 action="UPDATE",
1991:                 old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
1992:                 new_value={"status": "VOID", "reversal_journal_kode": rev_jnl_kode, "void_reason": body.alasan.strip()},
1993:                 user=actor,
1994:             )
1995: 
1996:             return {
1997:                 "status": "success",
1998:                 "message": (
1999:                     f"Dokumen pencairan retensi '{kode}' berhasil dibatalkan (VOID). "
2000:                     f"Saldo retensi pada kwitansi termin '{source_kw_kode}' telah dipulihkan."
2001:                 ),
2002:                 "kode": kode,
2003:                 "status_billing": "VOID",
2004:                 "reversal_journal_kode": rev_jnl_kode,
2005:                 "source_invoice_kode": source_kw_kode,
2006:             }
2007: 
2008:         # ── CABANG 2: Dokumen adalah Kwitansi Termin Biasa ('TERMIN' / 'LANGSUNG') ──
2009:         # Guard: Cek apakah retensi kwitansi termin ini sudah dicairkan dan klaimnya masih aktif
2010:         if int(inv.get("is_retensi_claimed") or 0) == 1:
2011:             active_ret_claim = c.execute(
2012:                 "SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND tipe = 'RETENSI' AND status != 'VOID'",
2013:                 (kode,),
2014:             ).fetchone()
2015:             if active_ret_claim:
2016:                 ret_claim_kode = active_ret_claim["kode"]
2017:                 raise HTTPException(
2018:                     400,
2019:                     f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena retensinya telah dicairkan "
2020:                     f"pada dokumen '{ret_claim_kode}'. "
2021:                     f"Batalkan terlebih dahulu dokumen klaim retensi '{ret_claim_kode}' sebelum membatalkan kwitansi termin ini."
2022:                 )
2023: 
2024:         dp_deduction_sen = max(0, int(inv.get("dp_potongan_sen") or 0))
2025:         retention_sen = max(0, int(inv.get("retensi_potongan_sen") or 0))
2026: 
2027:         bruto_sen, dpp_sen, ppn_sen, total_billing_sen = _resolve_kwitansi_stored_totals(
2028:             inv, dp_deduction_sen, retention_sen
2029:         )
2030: 
2031:         # 5. Resolve Akun COA yang terlibat (persis seperti saat posting)
2032:         akun_piutang = require_setting(c, "akun_piutang", "Piutang Usaha")
2033:         assert_leaf_coa(c, akun_piutang, "Akun Piutang (akun_piutang)")
2034: 
2035:         cc = row(c.execute(
2036:             "SELECT anchor_1 FROM cost_centers WHERE kode = ?", (inv["cost_center"],)
2037:         ).fetchone()) if inv["cost_center"] else None
2038:         revenue_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1") if cc else None)
2039:         assert_leaf_coa(c, revenue_coa, "Akun Pendapatan Proyek")
2040: 
2041:         akun_dp = _resolve_dp_coa(c, required=True) if dp_deduction_sen > 0 else None
2042: 
2043:         akun_retensi = _resolve_retention_ar_coa(c) if retention_sen > 0 else None
2044: 
2045:         existing_dp_tax_entries = rows(c.execute(
2046:             "SELECT * FROM tax_ledger_entries WHERE modul_sumber = 'customer_dp_apply' AND link_01 = ? AND (no_dokumen NOT LIKE 'REV-%')",
2047:             (kode,),
2048:         ).fetchall())
2049:         if existing_dp_tax_entries:
2050:             dp_vat_rev_sen = min(
2051:                 max(sum(-int(te["tax_nominal_sen"] or 0) for te in existing_dp_tax_entries), 0),
2052:                 dp_deduction_sen,
2053:             )
2054:             dp_base_rev_sen = dp_deduction_sen - dp_vat_rev_sen
2055:         else:
2056:             dp_vat_rev_sen = 0
2057:             dp_base_rev_sen = dp_deduction_sen
2058:             if inv.get("journal_kode") and akun_dp:
2059:                 posted_dp_row = row(c.execute(
2060:                     "SELECT COALESCE(SUM(debit), 0) AS dp_dr FROM journal_lines WHERE header_kode = ? AND coa_kode = ?",
2061:                     (inv["journal_kode"], akun_dp),
2062:                 ).fetchone())
2063:                 if posted_dp_row and int(posted_dp_row.get("dp_dr") or 0) > 0:
2064:                     dp_base_rev_sen = int(posted_dp_row["dp_dr"])
2065: 
2066:         akun_ppn = None
2067:         if ppn_sen > 0 or dp_vat_rev_sen > 0:
2068:             akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
2069:             assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")
2070: 
2071:         # 6. Susun Baris Jurnal Pembalik PSAK 72 (Reversal Entry)
2072:         # (Debet)  Pendapatan Proyek: bruto_sen
2073:         # (Debet)  Utang PPN Keluaran: ppn_sen (jika ada)
2074:         # (Kredit) Piutang Usaha Netto: total_billing_sen (DPP + PPN)
2075:         # (Kredit) Uang Muka Pelanggan: dp_base_rev_sen
2076:         # (Kredit) Utang PPN Keluaran: dp_vat_rev_sen (reversal offset PPN DP PKP)
2077:         # (Kredit) Piutang Retensi: retention_sen
2078:         reversal_lines = [
2079:             JournalLine(
2080:                 coa_kode=revenue_coa,
2081:                 debit=from_sen(bruto_sen),
2082:                 keterangan=f"Reversal Pendapatan Proyek: {kode} — {body.alasan.strip()}",
2083:                 customer_kode=inv["customer_kode"],
2084:                 cost_center=inv["cost_center"],
2085:             ),
2086:         ]
2087: 
2088:         if ppn_sen > 0 and akun_ppn:
2089:             reversal_lines.append(
2090:                 JournalLine(
2091:                     coa_kode=akun_ppn,
2092:                     debit=from_sen(ppn_sen),
2093:                     keterangan=f"Reversal Utang PPN Keluaran Kwitansi: {kode}",
2094:                     customer_kode=inv["customer_kode"],
2095:                     cost_center=inv["cost_center"],
2096:                 )
2097:             )
2098: 
2099:         reversal_lines.append(
2100:             JournalLine(
2101:                 coa_kode=akun_piutang,
2102:                 kredit=from_sen(total_billing_sen),
2103:                 keterangan=f"Reversal Piutang Kwitansi Netto: {kode}",
2104:                 customer_kode=inv["customer_kode"],
2105:                 cost_center=inv["cost_center"],
2106:             )
2107:         )
2108: 
2109:         if dp_deduction_sen > 0 and akun_dp:
2110:             if dp_base_rev_sen > 0:
2111:                 reversal_lines.append(
2112:                     JournalLine(
2113:                         coa_kode=akun_dp,
2114:                         kredit=from_sen(dp_base_rev_sen),
2115:                         keterangan=f"Reversal Pemotongan DP Kwitansi (pokok): {kode}",
2116:                         customer_kode=inv["customer_kode"],
2117:                         cost_center=inv["cost_center"],
2118:                     )
2119:                 )
2120:             if dp_vat_rev_sen > 0 and akun_ppn:
2121:                 reversal_lines.append(
2122:                     JournalLine(
2123:                         coa_kode=akun_ppn,
2124:                         kredit=from_sen(dp_vat_rev_sen),
2125:                         keterangan=f"Reversal Offset PPN Amortisasi DP Kwitansi: {kode}",
2126:                         customer_kode=inv["customer_kode"],
2127:                         cost_center=inv["cost_center"],
2128:                     )
2129:                 )
2130: 
2131:         if retention_sen > 0 and akun_retensi:
2132:             reversal_lines.append(
2133:                 JournalLine(
2134:                     coa_kode=akun_retensi,
2135:                     kredit=from_sen(retention_sen),
2136:                     keterangan=f"Reversal Piutang Retensi: {kode}",
2137:                     customer_kode=inv["customer_kode"],
2138:                     cost_center=inv["cost_center"],
2139:                 )
2140:             )
2141: 
2142:         # Validasi zero-sum jurnal pembalik
2143:         check_lines = [
2144:             {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
2145:             for l in reversal_lines
2146:         ]
2147:         if not verify_journal_balance(check_lines):
2148:             raise HTTPException(400, "Jurnal pembalik kwitansi tidak seimbang (Debit != Kredit).")
2149: 
2150:         # 7. Bukukan Jurnal Pembalik ke GL
2151:         rev_jnl_kode = write_journal(
2152:             c,
2153:             JournalPayload(
2154:                 tanggal=tgl_void,
2155:                 no_dokumen=generate_kode(c, "journal", transaction_date=tgl_void),
2156:                 modul="PJ",
2157:                 keterangan=f"Pembatalan (VOID) Kwitansi Termin {kode} — {body.alasan.strip()}",
2158:                 source_type="reversal",
2159:                 source_kode=inv.get("journal_kode") or kode,
2160:                 reversal_of_kode=inv.get("journal_kode") or "",
2161:                 customer_kode=inv["customer_kode"],
2162:                 cost_center=inv["cost_center"],
2163:                 lines=reversal_lines,
2164:                 mata_uang_kode="IDR",
2165:                 kurs="1.00",
2166:                 created_by=actor,
2167:             ),
2168:         )
2169: 
2170:         # Tandai jurnal asli sebagai VOID jika ada
2171:         if inv.get("journal_kode"):
2172:             now_ts = get_current_time_str()
2173:             c.execute(
2174:                 """UPDATE journal_header
2175:                    SET is_void = 1, void_at = ?, void_by = ?, void_reason = ?
2176:                    WHERE kode = ? AND is_void = 0""",
2177:                 (now_ts, actor, body.alasan.strip(), inv["journal_kode"]),
2178:             )
2179: 
2180:         # 8. Pemulihan Subledger Uang Muka (DP) Klien (Amortisasi Penerbitan)
2181:         affected_dp_rows = rows(c.execute(
2182:             """SELECT DISTINCT pl.header_kode
2183:                FROM payment_in_lines pl
2184:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
2185:                WHERE (pl.link_01 = ? OR pl.sales_invoice_kode = ?)
2186:                  AND ph.anchor_1 = 'DP'
2187:                  AND (
2188:                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2189:                      OR (COALESCE(ph.anchor_1, '') = 'DP'
2190:                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2191:                  )""",
2192:             (kode, kode),
2193:         ).fetchall())
2194: 
2195:         affected_headers = [r["header_kode"] for r in affected_dp_rows]
2196: 
2197:         if affected_headers:
2198:             # Pertahankan baris payment_in_lines sebagai jejak audit non-destructive;
2199:             # status kwitansi yang kini 'VOID' mengecualikan amortisasi pada seluruh agregasi saldo DP.
2200:             for dp_hdr_kode in affected_headers:
2201:                 c.execute(
2202:                     "UPDATE payment_in_header SET anchor_2 = 'OPEN' "
2203:                     "WHERE kode = ? AND status <> 'VOID' AND COALESCE(anchor_2, '') <> 'RESOLVED'",
2204:                     (dp_hdr_kode,),
2205:                 )
2206: 
2207:         # Reversal audit trail subledger pajak pemotongan DP saat kwitansi termin di-void
2208:         for te in existing_dp_tax_entries:
2209:             record_tax_ledger_entry(c, {
2210:                 "no_dokumen": f"REV-{te['no_dokumen']}",
2211:                 "modul_sumber": "customer_dp_apply_void",
2212:                 "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
2213:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
2214:                 "dpp_sen": -int(te["dpp_sen"]),
2215:                 "tarif_bps": int(te["tarif_bps"]),
2216:                 "tax_nominal_sen": -int(te["tax_nominal_sen"]),
2217:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
2218:                 "branch_id": branch_id,
2219:                 "journal_kode": rev_jnl_kode,
2220:                 "link_01": rev_jnl_kode,
2221:                 "link_02": json.dumps({"reversal_of_doc": te["no_dokumen"], "original_tax_entry_id": te["id"], "invoice_kode": kode}),
2222:             }, allow_offset=True)
2223: 
2224:         # 9. Update Status Dokumen Kwitansi menjadi 'VOID'
2225:         c.execute(
2226:             """UPDATE kwitansi
2227:                SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
2228:                    void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
2229:                    updated_at = CURRENT_TIMESTAMP, updated_by = ?
2230:                WHERE kode = ?""",
2231:             (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
2232:         )
2233: 
2234:         # Reversal audit trail subledger pajak saat kwitansi termin di-void
2235:         existing_tax_entries = rows(c.execute(
2236:             "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
2237:             (kode,)
2238:         ).fetchall())
2239:         for te in existing_tax_entries:
2240:             record_tax_ledger_entry(c, {
2241:                 "no_dokumen": f"REV-{kode}",
2242:                 "modul_sumber": "contractor_billing_void",
2243:                 "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
2244:                 "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
2245:                 "dpp_sen": -int(te["dpp_sen"]),
2246:                 "tarif_bps": int(te["tarif_bps"]),
2247:                 "tax_nominal_sen": -int(te["tax_nominal_sen"]),
2248:                 "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
2249:                 "branch_id": branch_id,
2250:                 "journal_kode": rev_jnl_kode,
2251:                 "link_01": rev_jnl_kode,
2252:                 "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
2253:             }, allow_offset=True)
2254: 
2255:         # 10. Audit Trail
2256:         write_audit(
2257:             c,
2258:             table="kwitansi",
2259:             record_id=kode,
2260:             action="UPDATE",
2261:             old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
2262:             new_value={
2263:                 "status": "VOID",
2264:                 "reversal_journal_kode": rev_jnl_kode,
2265:                 "reason": body.alasan.strip(),
2266:                 "void_date": tgl_void,
2267:             },
2268:             user=actor,
2269:         )
2270: 
2271:         return {
2272:             "status": "success",
2273:             "message": f"Kwitansi termin '{kode}' berhasil dibatalkan (VOID). Jurnal pembalik '{rev_jnl_kode}' telah dibukukan ke GL dan saldo DP Klien telah dipulihkan.",
2274:             "kode": kode,
2275:             "status_billing": "VOID",
2276:             "reversal_journal_kode": rev_jnl_kode,
2277:         }
```

- **`delete_contractor_billing_draft` (`L2282-2337`), `list_contractor_billings` (`L2342-2461`), & `post_retention_claim` (`L2558-2787`)**:
```python
2282: @router.delete("/api/sales/contractor-billings/{kode}")
2283: def delete_contractor_billing_draft(
2284:     kode: str,
2285:     user: dict = Depends(get_current_user),
2286: ):
2287:     """Menghapus dokumen draf kwitansi termin selama belum diposting ke GL dan belum ada alokasi pembayaran."""
2288:     with db() as c:
2289:         branch_id = get_current_branch_id(c)
2290: 
2291:         inv = row(c.execute(
2292:             "SELECT * FROM kwitansi WHERE kode = ?",
2293:             (kode,),
2294:         ).fetchone())
2295: 
2296:         if not inv:
2297:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
2298:         if inv["branch_id"] != branch_id:
2299:             raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")
2300: 
2301:         # Immutability Guard: Dokumen yang sudah diposting ke GL tidak boleh di-DELETE
2302:         if inv.get("journal_kode") and inv["journal_kode"].strip():
2303:             raise HTTPException(
2304:                 400,
2305:                 f"Kwitansi termin '{kode}' sudah diposting ke Buku Besar (Jurnal: {inv['journal_kode']}). "
2306:                 "Transaksi keuangan yang telah dijurnal tidak boleh dihapus fisik.",
2307:             )
2308: 
2309:         if inv.get("status") != "DRAFT":
2310:             raise HTTPException(
2311:                 400,
2312:                 f"Dokumen '{kode}' bukan draf usulan sementara (Status: {inv.get('status')}). "
2313:                 "Hanya dokumen berstatus DRAFT yang dapat dibatalkan dan dihapus.",
2314:             )
2315: 
2316:         settlement_count = c.execute(
2317:             """SELECT COUNT(*) as cnt FROM payment_in_lines pl
2318:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
2319:                WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?) AND ph.status <> 'VOID'""",
2320:             (kode, kode),
2321:         ).fetchone()["cnt"]
2322: 
2323:         if settlement_count > 0:
2324:             raise HTTPException(
2325:                 400,
2326:                 f"Kwitansi '{kode}' tidak dapat dihapus karena sudah memiliki riwayat alokasi penerimaan pembayaran bank.",
2327:             )
2328: 
2329:         c.execute("DELETE FROM kwitansi WHERE kode = ?", (kode,))
2330: 
2331:         actor = user.get("username", "system") if isinstance(user, dict) else "system"
2332:         write_audit(c, table="kwitansi", record_id=kode, action="DELETE", old_value=inv, user=actor)
2333: 
2334:         return {
2335:             "status": "success",
2336:             "message": f"Dokumen kwitansi '{kode}' berhasil dibatalkan dan dihapus.",
2337:         }
```

```python
2342: @router.get("/api/sales/contractor-billings")
2343: def list_contractor_billings(
2344:     project_kode: Optional[str] = None,
2345:     customer_kode: Optional[str] = None,
2346:     only_outstanding: bool = False,
2347:     user: dict = Depends(get_current_user),
2348: ):
2349:     """Menampilkan daftar kwitansi & termin kontraktor yang terbit."""
2350:     with db() as c:
2351:         branch_id = get_current_branch_id(c)
2352: 
2353:         query = """
2354:             SELECT kw.kode, kw.tanggal, kw.customer_kode, kw.cost_center,
2355:                    kw.dpp_sen, kw.ppn_sen, kw.potongan_pph_sen, kw.nominal_tagihan_sen, kw.status, kw.keterangan,
2356:                    kw.journal_kode, kw.no_ref_eksternal, kw.no_bap, kw.tanggal_bap,
2357:                    kw.kontak_nama, kw.kontak_jabatan, kw.lokasi, kw.nilai_kontrak_sen,
2358:                    kw.progres_persen, kw.bruto_prestasi_sen, kw.dp_potongan_sen,
2359:                    kw.retensi_potongan_sen, kw.is_retensi_claimed, kw.tipe,
2360:                    kw.source_kwitansi_kode, kw.link_01, kw.link_02,
2361:                    cust.nama as customer_nama, cust.npwp as customer_npwp, cc.nama as project_nama,
2362:                    COALESCE((
2363:                        SELECT COUNT(*) FROM payment_in_lines pl
2364:                        JOIN payment_in_header ph ON pl.header_kode = ph.kode
2365:                        WHERE (pl.sales_invoice_kode = kw.kode OR pl.link_01 = kw.kode)
2366:                          AND ph.status <> 'VOID'
2367:                          AND NOT (
2368:                              COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2369:                              OR (COALESCE(ph.anchor_1, '') = 'DP'
2370:                                  AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2371:                          )
2372:                    ), 0) as settlement_count
2373:             FROM kwitansi kw
2374:             LEFT JOIN customers cust ON kw.customer_kode = cust.kode
2375:             LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
2376:             WHERE kw.branch_id = ?
2377:         """
2378:         params = [branch_id]
2379: 
2380:         if project_kode:
2381:             query += " AND kw.cost_center = ?"
2382:             params.append(project_kode)
2383:         if customer_kode:
2384:             query += " AND kw.customer_kode = ?"
2385:             params.append(customer_kode)
2386:         if only_outstanding:
2387:             query += " AND kw.status = 'POSTED' AND COALESCE(kw.is_active, 1) = 1 AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')"
2388: 
2389:         query += " ORDER BY kw.tanggal DESC, kw.kode DESC"
2390:         billing_rows = rows(c.execute(query, tuple(params)).fetchall())
2391:         paid_map = _get_kwitansi_paid_map(
2392:             c,
2393:             branch_id,
2394:             [r_item["kode"] for r_item in billing_rows] if billing_rows else None,
2395:         )
2396: 
2397:         result = []
2398:         for r_item in billing_rows:
2399:             link_02_raw = r_item.get("link_02") or "{}"
2400:             try:
2401:                 snapshot = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
2402:             except Exception:
2403:                 snapshot = {}
2404: 
2405:             is_retention_claim = (r_item.get("tipe") == "RETENSI")
2406:             doc_status = (r_item.get("status") or "OUTSTANDING").upper()
2407:             total_sen = int(r_item.get("nominal_tagihan_sen") or 0)
2408:             total_paid_sen = int(paid_map.get(r_item["kode"], 0))
2409:             sisa_piutang_sen = max(0, total_sen - total_paid_sen) if doc_status == "POSTED" else 0
2410:             payment_status = _derive_kwitansi_payment_status(doc_status, total_sen, total_paid_sen)
2411: 
2412:             if only_outstanding and sisa_piutang_sen <= 0:
2413:                 continue
2414: 
2415:             # Resolve retensi claim info jika retensi termin sudah dicairkan
2416:             retention_claimed_at = snapshot.get("retention_claimed_at")
2417:             retention_claim_kode = snapshot.get("retention_claim_kode")
2418:             if int(r_item.get("is_retensi_claimed") or 0) == 1 and not retention_claimed_at:
2419:                 claim_row = c.execute(
2420:                     "SELECT kode, tanggal FROM kwitansi WHERE source_kwitansi_kode = ? AND tipe = 'RETENSI' AND status != 'VOID' LIMIT 1",
2421:                     (r_item["kode"],)
2422:                 ).fetchone()
2423:                 if claim_row:
2424:                     retention_claimed_at = claim_row["tanggal"]
2425:                     retention_claim_kode = claim_row["kode"]
2426: 
2427:             result.append({
2428:                 "kode": r_item["kode"],
2429:                 "tanggal": r_item["tanggal"],
2430:                 "customer_kode": r_item["customer_kode"],
2431:                 "customer_nama": r_item.get("customer_nama") or "-",
2432:                 "customer_npwp": r_item.get("customer_npwp") or "",
2433:                 "project_kode": r_item["cost_center"],
2434:                 "project_nama": r_item.get("project_nama") or "-",
2435:                 "spk_no": r_item.get("no_ref_eksternal") or r_item.get("link_01") or "-",
2436:                 "progres_persen": float(r_item.get("progres_persen") or 0.0),
2437:                 "bruto_sen": int(r_item.get("bruto_prestasi_sen") or 0),
2438:                 "dpp_sen": int(r_item.get("dpp_sen") or 0),
2439:                 "ppn_sen": int(r_item.get("ppn_sen") or 0),
2440:                 "potongan_pph_sen": int(r_item.get("potongan_pph_sen") or 0),
2441:                 "total_sen": total_sen,
2442:                 "total_paid_sen": total_paid_sen,
2443:                 "sisa_piutang_sen": sisa_piutang_sen,
2444:                 "total": from_sen(total_sen),
2445:                 "total_paid": from_sen(total_paid_sen),
2446:                 "sisa_piutang": from_sen(sisa_piutang_sen),
2447:                 "payment_status": payment_status,
2448:                 "retention_sen": int(r_item.get("retensi_potongan_sen") or 0),
2449:                 "retention_claimed_at": retention_claimed_at,
2450:                 "retention_claim_kode": retention_claim_kode,
2451:                 "tipe": r_item.get("tipe") or "TERMIN",
2452:                 "status": doc_status,
2453:                 "journal_kode": r_item.get("journal_kode") or "",
2454:                 "keterangan": r_item.get("keterangan") or "",
2455:                 "has_settlement": total_paid_sen > 0 or int(r_item.get("settlement_count") or 0) > 0,
2456:                 "is_retention_claim": is_retention_claim,
2457:                 "source_invoice_kode": r_item.get("source_kwitansi_kode") or r_item.get("link_01") or "",
2458:                 "snapshot": snapshot,
2459:             })
2460: 
2461:         return result
```

```python
2558: @router.post("/api/sales/contractor-billings/{kode}/retention-claim")
2559: def post_retention_claim(
2560:     kode: str,
2561:     body: RetentionClaimBody,
2562:     user: dict = Depends(get_current_user),
2563: ):
2564:     """
2565:     Mencairkan saldo retensi atas kwitansi termin kontraktor yang telah POSTED pada tabel kwitansi.
2566: 
2567:     Jurnal GL (Zero-Sum):
2568:       Dr  Piutang Usaha      = dpp_retensi + ppn_retensi
2569:       Cr  Piutang Retensi    = dpp_retensi
2570:       Cr  Utang PPN Keluaran = ppn_retensi  (jika ppn_enabled)
2571:     """
2572:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
2573: 
2574:     with db() as c:
2575:         branch_id = get_current_branch_id(c)
2576: 
2577:         # 1. Guard: Dokumen sumber harus POSTED & merupakan kwitansi termin
2578:         inv = row(c.execute(
2579:             """SELECT kw.*, cc.anchor_1 as project_anchor, cc.kode as project_kode,
2580:                       cust.npwp as customer_npwp
2581:                FROM kwitansi kw
2582:                LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
2583:                LEFT JOIN customers cust ON kw.customer_kode = cust.kode
2584:                WHERE kw.kode = ? AND kw.tipe IN ('TERMIN', 'LANGSUNG')""",
2585:             (kode,),
2586:         ).fetchone())
2587: 
2588:         if not inv:
2589:             raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
2590:         if int(inv.get("branch_id") or 0) != branch_id:
2591:             raise HTTPException(403, f"Kwitansi termin '{kode}' bukan milik cabang aktif.")
2592:         if inv.get("status") not in ("POSTED", "OUTSTANDING", "PARTIAL"):
2593:             raise HTTPException(
2594:                 400,
2595:                 f"Kwitansi '{kode}' berstatus '{inv.get('status')}'. "
2596:                 "Pencairan retensi hanya dapat dilakukan atas kwitansi yang sudah POSTED ke GL.",
2597:             )
2598: 
2599:         # 2. Guard: Validasi nominal retensi
2600:         if body.nominal_retensi_sen <= 0:
2601:             raise HTTPException(400, "Nominal retensi harus lebih besar dari nol.")
2602: 
2603:         # Guard: Cegah pencairan retensi ganda (idempoten)
2604:         if int(inv.get("is_retensi_claimed") or 0) == 1:
2605:             raise HTTPException(
2606:                 409,
2607:                 f"Retensi kwitansi '{kode}' sudah pernah dicairkan.",
2608:             )
2609: 
2610:         # 3. Hitung Komponen Moneter (Integer Sen)
2611:         dpp_sen = int(body.nominal_retensi_sen)
2612:         ppn_tarif_bp = int(body.ppn_tarif_bp or _resolve_company_ppn_tarif_bp(c, body.tanggal))
2613:         if body.ppn_enabled:
2614:             assert_pkp_effective_for_date(c, body.tanggal)
2615:             ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
2616:         else:
2617:             ppn_sen = 0
2618:         total_tagihan_sen = dpp_sen + ppn_sen
2619: 
2620:         # 4. Resolve COA — semua wajib ada di settings
2621:         ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
2622:         assert_leaf_coa(c, ar_coa, "Akun Piutang Usaha")
2623: 
2624:         retention_ar_coa = _resolve_retention_ar_coa(c)
2625: 
2626:         ppn_out_coa = None
2627:         if ppn_sen > 0:
2628:             assert_pkp_effective_for_date(c, body.tanggal)
2629:             ppn_out_coa = require_setting(c, "akun_ppn_keluaran", "Utang PPN Keluaran")
2630:             assert_leaf_coa(c, ppn_out_coa, "Akun Utang PPN Keluaran")
2631: 
2632:         # 5. Cek Period Lock
2633:         check_period_lock(c, body.tanggal)
2634: 
2635:         # 6. Bangun Journal Lines (Zero-Sum: debit == kredit)
2636:         ket_base = body.keterangan.strip() or f"Pencairan Retensi Termin {kode}"
2637: 
2638:         journal_lines = [
2639:             # Dr Piutang Usaha = DPP Retensi + PPN
2640:             JournalLine(
2641:                 coa_kode=ar_coa,
2642:                 debit=from_sen(total_tagihan_sen),
2643:                 keterangan=f"{ket_base} — Piutang",
2644:                 customer_kode=inv["customer_kode"],
2645:             ),
2646:             # Cr Piutang Retensi = DPP Retensi (kliring akun neraca)
2647:             JournalLine(
2648:                 coa_kode=retention_ar_coa,
2649:                 kredit=from_sen(dpp_sen),
2650:                 keterangan=f"{ket_base} — Kliring Retensi",
2651:                 customer_kode=inv["customer_kode"],
2652:             ),
2653:         ]
2654:         cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
2655:         cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
2656:         if ppn_sen > 0:
2657:             assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=True)
2658:             journal_lines.append(
2659:                 JournalLine(
2660:                     coa_kode=ppn_out_coa,
2661:                     kredit=from_sen(ppn_sen),
2662:                     keterangan=f"{ket_base} — PPN Keluaran",
2663:                     customer_kode=inv["customer_kode"],
2664:                 )
2665:             )
2666: 
2667:         # Invariant guard: total debit wajib = total kredit
2668:         check_lines = [
2669:             {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
2670:             for l in journal_lines
2671:         ]
2672:         if not verify_journal_balance(check_lines):
2673:             raise HTTPException(400, f"Jurnal pencairan retensi {kode} tidak seimbang.")
2674: 
2675:         # 7. Generate nomor dokumen & jurnal resmi
2676:         retention_kode = generate_kode(c, "kwitansi", transaction_date=body.tanggal)
2677:         raw_jnl_kode = generate_kode(c, "journal", transaction_date=body.tanggal)
2678: 
2679:         # 8. Tulis Jurnal GL
2680:         jnl_kode = write_journal(
2681:             c,
2682:             JournalPayload(
2683:                 tanggal=body.tanggal,
2684:                 no_dokumen=raw_jnl_kode,
2685:                 modul="PJ",
2686:                 keterangan=f"Pencairan Retensi: {retention_kode} (Sumber: {kode})",
2687:                 source_type="kwitansi",
2688:                 source_kode=retention_kode,
2689:                 customer_kode=inv["customer_kode"],
2690:                 cost_center=inv.get("cost_center"),
2691:                 lines=journal_lines,
2692:                 mata_uang_kode="IDR",
2693:                 kurs="1.00",
2694:                 created_by=actor,
2695:             ),
2696:         )
2697: 
2698:         # 9. Sisipkan dokumen klaim retensi ke tabel kwitansi
2699:         retention_snap = {
2700:             "contractor_billing": {
2701:                 "version": "1.0",
2702:                 "type": "RETENTION_CLAIM",
2703:                 "source_invoice_kode": kode,
2704:                 "project_kode": inv.get("cost_center") or "",
2705:                 "calculator": {
2706:                     "dpp_retensi_sen": dpp_sen,
2707:                     "ppn_tarif_bp": ppn_tarif_bp,
2708:                     "ppn_sen": ppn_sen,
2709:                     "total_tagihan_sen": total_tagihan_sen,
2710:                 },
2711:             }
2712:         }
2713: 
2714:         c.execute(
2715:             """INSERT INTO kwitansi (
2716:                 kode, tanggal, customer_kode, cost_center, tipe, termin_ke,
2717:                 source_kwitansi_kode, no_ref_eksternal, keterangan,
2718:                 nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
2719:                 dp_mode, dp_potongan_persen, dp_potongan_sen,
2720:                 retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
2721:                 dpp_sen, ppn_enabled, tarif_bp, ppn_sen,
2722:                 nominal_tagihan_sen, nominal_cair_sen, status, journal_kode,
2723:                 posted_at, posted_by, branch_id, anchor_1, anchor_2, link_01, link_02, created_by
2724:             ) VALUES (
2725:                 ?, ?, ?, ?, 'RETENSI', 1,
2726:                 ?, ?, ?,
2727:                 0, 0, 0,
2728:                 'NONE', 0, 0,
2729:                 0, 0, 0, 0,
2730:                 ?, ?, ?, ?,
2731:                 ?, ?, 'POSTED', ?,
2732:                 CURRENT_TIMESTAMP, ?, ?, 'KWITANSI_TERMIN', 'POSTED', ?, ?, ?
2733:             )""",
2734:             (
2735:                 retention_kode, body.tanggal, inv["customer_kode"], inv.get("cost_center"),
2736:                 kode, inv.get("no_ref_eksternal") or "", ket_base,
2737:                 dpp_sen, 1 if body.ppn_enabled else 0, ppn_tarif_bp if body.ppn_enabled else 0, ppn_sen,
2738:                 total_tagihan_sen, total_tagihan_sen, jnl_kode,
2739:                 actor, branch_id, kode, json.dumps(retention_snap), actor,
2740:             ),
2741:         )
2742: 
2743:         # 10. Rekam di Tax Ledger (PPN Keluaran atas Retensi)
2744:         if ppn_sen > 0:
2745:             record_tax_ledger_entry(c, {
2746:                 "no_dokumen": retention_kode,
2747:                 "modul_sumber": "contractor_billing_retention",
2748:                 "partner_kode": inv.get("customer_kode") or "",
2749:                 "npwp_saat_transaksi": cust_npwp,
2750:                 "dpp_sen": dpp_sen,
2751:                 "tarif_bps": ppn_tarif_bp,
2752:                 "tax_nominal_sen": ppn_sen,
2753:                 "tax_jenis_kode": "PPN",
2754:                 "branch_id": branch_id,
2755:                 "link_01": retention_kode,
2756:                 "link_02": json.dumps({"source_invoice": kode}),
2757:             })
2758: 
2759:         # 11. Tandai kwitansi termin sumber: retensi sudah dicairkan (idempoten guard)
2760:         c.execute(
2761:             "UPDATE kwitansi SET is_retensi_claimed = 1, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
2762:             (actor, kode),
2763:         )
2764: 
2765:         # 12. Audit Trail
2766:         write_audit(
2767:             c,
2768:             table="kwitansi",
2769:             record_id=retention_kode,
2770:             action="INSERT",
2771:             old_value={"source": kode, "type": "RETENTION_CLAIM"},
2772:             new_value={"kode": retention_kode, "journal_kode": jnl_kode, "total_sen": total_tagihan_sen},
2773:             user=actor,
2774:         )
2775: 
2776:         return {
2777:             "status": "success",
2778:             "message": (
2779:                 f"Retensi atas kwitansi '{kode}' berhasil dicairkan. "
2780:                 f"Dokumen: {retention_kode} | Jurnal: {jnl_kode}"
2781:             ),
2782:             "retention_kode": retention_kode,
2783:             "journal_kode": jnl_kode,
2784:             "dpp_sen": dpp_sen,
2785:             "ppn_sen": ppn_sen,
2786:             "total_tagihan_sen": total_tagihan_sen,
2787:         }
```

### 1.3 Verbatim `frontend-v2/src/pages/ContractorBillingPage.jsx` (`2536-2595`)
Hasil `grep` seluruh file `ContractorBillingPage.jsx` untuk `tanggal_mulai|tanggal_selesai|tgl_mulai|tgl_selesai` hanya menemukan **1 baris (`L2560`)**:
```jsx
2536:             <div className="grid grid-cols-2 gap-3 pt-1">
2537:               <div>
2538:                 <span className="text-[var(--color-muted)]">Klien / Pemberi Kerja:</span>
2539:                 <p className="font-semibold text-[var(--color-text)]">
2540:                   {projectCtx?.customer?.nama || '-'}
2541:                 </p>
2542:                 {projectCtx?.customer?.kontak_nama && (
2543:                   <p className="text-[11px] text-[var(--color-muted)]">
2544:                     PIC: {projectCtx?.customer?.kontak_nama} ({projectCtx?.customer?.kontak_jabatan || 'PIC'})
2545:                   </p>
2546:                 )}
2547:               </div>
2548:               <div>
2549:                 <span className="text-[var(--color-muted)]">Lokasi Pelaksanaan:</span>
2550:                 <p className="font-semibold text-[var(--color-text)]">
2551:                   {projectCtx?.project?.lokasi || siteAddress || '-'}
2552:                 </p>
2553:               </div>
2554:             </div>
2555: 
2556:             <div className="grid grid-cols-2 gap-3 pt-1 border-t border-[var(--color-border)]/50">
2557:               <div>
2558:                 <span className="text-[var(--color-muted)]">Periode Kontrak:</span>
2559:                 <p className="text-[var(--color-text)] font-medium">
2560:                   {projectCtx?.project?.tanggal_mulai || '-'} s/d {projectCtx?.project?.tanggal_selesai || '-'}
2561:                 </p>
2562:               </div>
2563:               <div>
2564:                 <span className="text-[var(--color-muted)]">Akun Pendapatan GL (COA Revenue):</span>
2565:                 <p className="font-mono font-medium text-[var(--color-blue)]">
2566:                   {projectCtx?.project?.resolved_revenue_coa || '-'}
2567:                 </p>
2568:               </div>
2569:             </div>
2570:           </div>
2571: 
2572:           {/* 4 Pilar Plafon Fisik & Keuangan */}
2573:           <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
2574:             <div className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
2575:               <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase block">Total Nilai Kontrak</span>
2576:               <span className="text-sm font-extrabold text-[var(--color-text)] block mt-0.5">
2577:                 {formatRp(nilaiKontrakRp)}
2578:               </span>
2579:               <span className="text-[10px] text-[var(--color-muted)]">100% Plafon Proyek</span>
2580:             </div>
2581:             <div className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
2582:               <span className="text-[10px] font-bold text-[var(--color-green)] uppercase block">✓ Sah di GL</span>
2583:               <span className="text-sm font-extrabold text-[var(--color-green)] block mt-0.5">
2584:                 {formatRp(totalInvoicedBrutoRp)}
2585:               </span>
2586:               <span className="text-[10px] text-[var(--color-muted)]">
2587:                 {cumulativeProgresPersen}% ({billingSummary.total_posted_termin_count || 0} termin)
2588:               </span>
2589:             </div>
2590:             <div className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
2591:               <span className="text-[10px] font-bold text-[var(--color-amber-dark)] uppercase block">⏳ Draf Terbuka</span>
2592:               <span className="text-sm font-extrabold text-[var(--color-amber-dark)] block mt-0.5">
2593:                 {formatRp(pendingDraftBrutoRp)}
2594:               </span>
2595:               <span className="text-[10px] text-[var(--color-muted)]">
```

**Ringkasan Bukti `F-66`:**
1. `ContractorBillingPage.jsx:2560` membaca `projectCtx?.project?.tanggal_mulai` dan `projectCtx?.project?.tanggal_selesai`, sedangkan `get_project_billing_context` (`routes/contractor_billing_api.py:783-786, 984-995`) belum men-SELECT `tgl_mulai, tgl_selesai` dari `cost_centers` dan belum memetakannya ke `"tanggal_mulai"` / `"tanggal_selesai"` pada dict `"project"`.
2. `create_contractor_billing` (`L1084-1091` & `L1155-1158`) dan `update_contractor_billing_draft` (`L1339-1347`) melakukan agregasi plafon & `termin_ke` pada `kwitansi` tanpa `AND branch_id = ?` (serta `status IN ('POSTED', 'DRAFT')` tanpa `UPPER(...)`).
3. Fungsi lain di `contractor_billing_api.py`:
   - `void_contractor_billing` (`L1824-1835`), `delete_contractor_billing_draft` (`L2316-2321`), `list_contractor_billings` (`L2363-2372`): subquery `payment_in_lines` + `payment_in_header` memakai `ph.status <> 'VOID'` tanpa `UPPER(...)` dan tanpa `AND ph.branch_id = ?`.
   - `void_contractor_billing` (`L2011-2014`) & `list_contractor_billings` (`L2420`): query `kwitansi` `tipe = 'RETENSI'` memakai `status != 'VOID'` tanpa `UPPER(...)` dan tanpa `AND branch_id = ?`.
   - `list_contractor_billings` (`L2387`): `kw.status = 'POSTED'` tanpa `UPPER(kw.status)`.
   - `void_contractor_billing` (`L1845-1848`, `L1960`, `L2046`, `L2236`): query `bank_statements` (`ref_kode = ?`) dan `tax_ledger_entries` (`no_dokumen = ?` / `link_01 = ?`) juga belum menyertakan `AND branch_id = ?` (dicatat juga pada bagian temuan `F-69`).

---

## 2. TARGET `F-67` (Portabilitas PostgreSQL & Guard PO Void)

### 2A. `payroll/repositories/payroll_payment_repo.py`

#### Verbatim Utuh `payroll/repositories/payroll_payment_repo.py:1-250`
```python
1: """Persistence queries for the payroll payment lifecycle (DBV-76)."""
2: 
3: from payroll.utils.response_helpers import row, rows
4: 
5: 
6: class PayrollPaymentRepository:
7:     @staticmethod
8:     def get_source(c, kode):
9:         return row(c.execute("SELECT * FROM sumber_dana WHERE kode=?", (kode,)).fetchone())
10: 
11:     @staticmethod
12:     def sync_kas_source(c, kas_coa: str, head_branch_id: int, actor: str = 'system'):
13:         """Sinkronisasi SD-KAS agar selalu mengikuti settings.akun_kas (CASH)."""
14:         if not head_branch_id or int(head_branch_id) <= 0:
15:             return None
16:         kas_coa = (kas_coa or '').strip()
17:         existing = PayrollPaymentRepository.get_source(c, 'SD-KAS')
18:         if not kas_coa:
19:             if existing and existing['is_active']:
20:                 c.execute(
21:                     "UPDATE sumber_dana SET is_active=0, updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode='SD-KAS'",
22:                     (actor,),
23:                 )
24:             return PayrollPaymentRepository.get_source(c, 'SD-KAS')
25: 
26:         if not existing:
27:             c.execute("""
28:                 INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
29:                 VALUES ('SD-KAS', 'Kas Operasional', 'CASH', ?, NULL, 1, ?, ?)
30:             """, (kas_coa, head_branch_id, actor))
31:         elif (
32:             existing['coa_kode'] != kas_coa
33:             or existing['jenis'] != 'CASH'
34:             or existing['bank_account_kode'] is not None
35:             or int(existing['is_active'] or 0) != 1
36:             or int(existing['branch_id'] or 0) != int(head_branch_id)
37:         ):
38:             c.execute("""
39:                 UPDATE sumber_dana
40:                 SET jenis='CASH', coa_kode=?, bank_account_kode=NULL, is_active=1,
41:                     branch_id=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
42:                 WHERE kode='SD-KAS'
43:             """, (kas_coa, head_branch_id, actor))
44:         return PayrollPaymentRepository.get_source(c, 'SD-KAS')
45: 
46:     @staticmethod
47:     def sync_bank_source(
48:         c,
49:         bank_kode: str,
50:         bank_nama: str,
51:         no_rekening: str,
52:         coa_kode: str,
53:         is_active: int,
54:         head_branch_id: int,
55:         actor: str = 'system',
56:     ):
57:         """Sinkronisasi sumber_dana SD-{bank_kode} dan status aktif dengan master bank_accounts."""
58:         if not head_branch_id or int(head_branch_id) <= 0:
59:             return None
60:         sd_kode = f"SD-{bank_kode}"
61:         sd_nama = f"{bank_nama} - {no_rekening}"
62:         active_flag = 1 if int(is_active or 0) == 1 else 0
63:         existing = PayrollPaymentRepository.get_source(c, sd_kode)
64:         if not existing:
65:             if active_flag == 1:
66:                 c.execute("""
67:                     INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
68:                     VALUES (?, ?, 'BANK', ?, ?, 1, ?, ?)
69:                 """, (sd_kode, sd_nama, coa_kode, bank_kode, head_branch_id, actor))
70:         else:
71:             c.execute("""
72:                 UPDATE sumber_dana
73:                 SET nama=?, jenis='BANK', coa_kode=?, bank_account_kode=?, is_active=?,
74:                     branch_id=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
75:                 WHERE kode=?
76:             """, (sd_nama, coa_kode, bank_kode, active_flag, head_branch_id, actor, sd_kode))
77: 
78:         # Pastikan sumber dana lain yang terikat ke bank ini tidak tetap aktif saat bank dinonaktifkan
79:         # atau menyimpan coa_kode yang usang setelah update master rekening bank.
80:         if active_flag == 0:
81:             c.execute("""
82:                 UPDATE sumber_dana
83:                 SET is_active=0, updated_at=CURRENT_TIMESTAMP, updated_by=?
84:                 WHERE bank_account_kode=? AND is_active=1
85:             """, (actor, bank_kode))
86:         else:
87:             c.execute("""
88:                 UPDATE sumber_dana
89:                 SET coa_kode=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
90:                 WHERE bank_account_kode=? AND kode<>? AND coa_kode<>?
91:             """, (coa_kode, actor, bank_kode, sd_kode, coa_kode))
92:         return PayrollPaymentRepository.get_source(c, sd_kode)
93: 
94:     @staticmethod
95:     def ensure_corporate_sources(c, head_branch_id):
96:         """Auto-provision corporate payment sources from active settings and bank_accounts."""
97:         if not head_branch_id or int(head_branch_id) <= 0:
98:             return
99:         # 1. Kas Operasional (CASH) dari settings.akun_kas (kosong di Fresh DB -> tidak membuat SD-KAS)
100:         kas_setting = c.execute("SELECT value FROM settings WHERE key='akun_kas'").fetchone()
101:         kas_coa = (kas_setting['value'] if kas_setting else '').strip()
102:         if kas_coa:
103:             c.execute("""
104:                 INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
105:                 VALUES ('SD-KAS', 'Kas Operasional', 'CASH', ?, NULL, 1, ?, 'system')
106:                 ON CONFLICT(kode) DO NOTHING
107:             """, (kas_coa, head_branch_id))
108: 
109:         # 2. Rekening Bank (BANK) dari master bank_accounts aktif
110:         banks = c.execute("SELECT kode, bank_nama, no_rekening, coa_kode FROM bank_accounts WHERE is_active=1").fetchall()
111:         for b in banks:
112:             sd_kode = f"SD-{b['kode']}"
113:             sd_nama = f"{b['bank_nama']} - {b['no_rekening']}"
114:             c.execute("""
115:                 INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
116:                 VALUES (?, ?, 'BANK', ?, ?, 1, ?, 'system')
117:                 ON CONFLICT(kode) DO NOTHING
118:             """, (sd_kode, sd_nama, b['coa_kode'], b['kode'], head_branch_id))
119: 
120:     @staticmethod
121:     def list_sources(c, branch_id, head_branch_id, include_inactive: bool = False):
122:         PayrollPaymentRepository.ensure_corporate_sources(c, head_branch_id)
123:         active_sql = "" if include_inactive else " AND is_active=1"
124:         return rows(c.execute(
125:             f"SELECT * FROM sumber_dana WHERE branch_id IN (?,?){active_sql} ORDER BY is_active DESC, nama",
126:             (branch_id, head_branch_id),
127:         ).fetchall())
128: 
129:     @staticmethod
130:     def _penerima_expr():
131:         return """
132:             COALESCE(
133:                 w.nama,
134:                 e.nama,
135:                 CASE 
136:                     WHEN (
137:                         SELECT COUNT(DISTINCT coalesce(gml.employee_kode, gl.employee_kode, ul.worker_kode))
138:                         FROM payroll_payment_lines l_sub
139:                         LEFT JOIN gaji_mingguan_lines gml ON gml.header_kode = l_sub.gaji_mingguan_header_kode AND gml.id = l_sub.line_id
140:                         LEFT JOIN gaji_lines gl ON gl.header_kode = l_sub.gaji_header_kode AND gl.id = l_sub.line_id
141:                         LEFT JOIN upah_lines ul ON ul.header_kode = l_sub.upah_header_kode AND ul.id = l_sub.line_id
142:                         WHERE l_sub.header_kode = p.kode
143:                     ) = 1 THEN (
144:                         SELECT coalesce(e2.nama, w2.nama)
145:                         FROM payroll_payment_lines l_sub2
146:                         LEFT JOIN gaji_mingguan_lines gml2 ON gml2.header_kode = l_sub2.gaji_mingguan_header_kode AND gml2.id = l_sub2.line_id
147:                         LEFT JOIN gaji_lines gl2 ON gl2.header_kode = l_sub2.gaji_header_kode AND gl2.id = l_sub2.line_id
148:                         LEFT JOIN upah_lines ul2 ON ul2.header_kode = l_sub2.upah_header_kode AND ul2.id = l_sub2.line_id
149:                         LEFT JOIN employees e2 ON e2.kode = coalesce(gml2.employee_kode, gl2.employee_kode)
150:                         LEFT JOIN workers w2 ON w2.kode = ul2.worker_kode
151:                         WHERE l_sub2.header_kode = p.kode
152:                         LIMIT 1
153:                     )
154:                     ELSE NULL
155:                 END
156:             )
157:         """
158: 
159:     @staticmethod
160:     def get_payment(c, kode, branch_id):
161:         penerima_sql = PayrollPaymentRepository._penerima_expr()
162:         return row(c.execute(
163:             f"SELECT p.*, s.nama AS sumber_dana_nama, s.jenis AS sumber_dana_jenis, "
164:             f"{penerima_sql} AS penerima_transfer_nama "
165:             f"FROM payment_out_header p "
166:             f"LEFT JOIN sumber_dana s ON s.kode=p.sumber_dana_kode "
167:             f"LEFT JOIN workers w ON w.kode=p.worker_kode "
168:             f"LEFT JOIN employees e ON e.kode=p.employee_kode "
169:             f"WHERE p.kode=? AND p.branch_id=?", (kode, branch_id)
170:         ).fetchone())
171: 
172:     @staticmethod
173:     def list_payments(c, branch_id):
174:         penerima_sql = PayrollPaymentRepository._penerima_expr()
175:         return rows(c.execute(
176:             f"SELECT p.*, s.nama AS sumber_dana_nama, s.jenis AS sumber_dana_jenis, "
177:             f"{penerima_sql} AS penerima_transfer_nama FROM payment_out_header p "
178:             f"JOIN payroll_payment_lines l ON l.header_kode=p.kode "
179:             f"LEFT JOIN sumber_dana s ON s.kode=p.sumber_dana_kode "
180:             f"LEFT JOIN workers w ON w.kode=p.worker_kode "
181:             f"LEFT JOIN employees e ON e.kode=p.employee_kode "
182:             f"WHERE p.branch_id=? GROUP BY p.kode ORDER BY p.tanggal DESC, p.created_at DESC", (branch_id,)
183:         ).fetchall())
184: 
185:     @staticmethod
186:     def get_lines(c, header_kode):
187:         return rows(c.execute("SELECT * FROM payroll_payment_lines WHERE header_kode=? ORDER BY id", (header_kode,)).fetchall())
188: 
189:     @staticmethod
190:     def posted_allocation_sen(c, target_column, header_kode, line_id):
191:         sql = f"""
192:             SELECT COALESCE(SUM(l.nominal),0) AS nominal
193:             FROM payroll_payment_lines l
194:             JOIN payment_out_header h ON h.kode=l.header_kode
195:             WHERE l.{target_column}=? AND l.line_id=? AND h.status='POSTED'
196:         """
197:         return int(c.execute(sql, (header_kode, line_id)).fetchone()["nominal"] or 0)
198: 
199:     @staticmethod
200:     def draft_allocation_sen(c, target_column, header_kode, line_id):
201:         sql = f"""
202:             SELECT COALESCE(SUM(l.nominal),0) AS nominal
203:             FROM payroll_payment_lines l
204:             JOIN payment_out_header h ON h.kode=l.header_kode
205:             WHERE l.{target_column}=? AND l.line_id=? AND h.status='DRAFT'
206:         """
207:         return int(c.execute(sql, (header_kode, line_id)).fetchone()["nominal"] or 0)
208: 
209:     @staticmethod
210:     def get_active_payment_draft_kode(c, target_column, header_kode):
211:         """Mencari kode payment draft aktif yang mengalokasikan slip payroll ini."""
212:         sql = f"""
213:             SELECT h.kode FROM payroll_payment_lines l
214:             JOIN payment_out_header h ON h.kode=l.header_kode
215:             WHERE l.{target_column}=? AND h.status='DRAFT' LIMIT 1
216:         """
217:         row_res = c.execute(sql, (header_kode,)).fetchone()
218:         return row_res['kode'] if row_res else None
219: 
220:     @staticmethod
221:     def has_posted_payment(c, target_column, header_kode):
222:         # 1. Cek apakah ada Payment Draft aktif yang mengalokasikan slip payroll ini (Sunken Flaw F13)
223:         draft_kode = PayrollPaymentRepository.get_active_payment_draft_kode(c, target_column, header_kode)
224:         if draft_kode:
225:             from fastapi import HTTPException
226:             raise HTTPException(
227:                 status_code=409,
228:                 detail=f"Dokumen payroll tidak dapat di-void karena sedang dialokasikan dalam Draf Pembayaran '{draft_kode}'. Batalkan atau sesuaikan draf pembayaran terlebih dahulu."
229:             )
230: 
231:         # 2. Cek apakah ada Payment Posted
232:         sql = f"""
233:             SELECT 1 FROM payroll_payment_lines l
234:             JOIN payment_out_header h ON h.kode=l.header_kode
235:             WHERE l.{target_column}=? AND h.status='POSTED' LIMIT 1
236:         """
237:         return c.execute(sql, (header_kode,)).fetchone() is not None
238: 
239:     @staticmethod
240:     def posted_header_allocation_sen(c, target_column, header_kode):
241:         """[PAY-13] Total sen yang sudah dibayar (POSTED) untuk SELURUH baris
242:         milik satu header payroll. Digunakan untuk kalkulasi Paid vs Partial.
243:         """
244:         sql = f"""
245:             SELECT COALESCE(SUM(l.nominal), 0) AS nominal
246:             FROM payroll_payment_lines l
247:             JOIN payment_out_header h ON h.kode=l.header_kode
248:             WHERE l.{target_column}=? AND h.status='POSTED'
249:         """
250:         return int(c.execute(sql, (header_kode,)).fetchone()["nominal"] or 0)
```
> **Analisis Portabilitas `payroll_payment_repo.py`:**
> - `list_payments` (`L173-183`) menggabungkan `JOIN payroll_payment_lines l ON l.header_kode=p.kode` dan `GROUP BY p.kode`, padahal tidak memilih satu kolom pun dari `l`, namun memilih kolom tidak teragregasi `s.nama`, `s.jenis`, `w.nama`, `e.nama` dari tabel `LEFT JOIN`. Di PostgreSQL, query ini ditolak (`column "s.nama" must appear in the GROUP BY clause or be used in an aggregate function`). Mengganti `JOIN ... GROUP BY p.kode` menjadi `EXISTS (SELECT 1 FROM payroll_payment_lines l WHERE l.header_kode=p.kode)` di klausa `WHERE` menghapus `GROUP BY` sepenuhnya dan 100% portabel ANSI-SQL.
> - Seluruh method lain di `payroll_payment_repo.py` sudah tidak mengandung `sqlite_master`, `substr`, `INSERT OR IGNORE`, maupun `GROUP BY` bermasalah (`ensure_corporate_sources` sudah memakai `ON CONFLICT(kode) DO NOTHING` sejak `T-12`).

#### DDL Fisik `payment_out_header`, `payment_out_lines`, `sumber_dana`, `payroll_payment_lines`, `workers`, `employees` (`migrations/runner.py`)

- **`employees` (`migrations/runner.py:887-938`)**:
```sql
887:     CREATE TABLE IF NOT EXISTS employees (
888:         id                     INTEGER PRIMARY KEY AUTOINCREMENT,
889:         kode                   TEXT UNIQUE NOT NULL,
890:         nama                   TEXT NOT NULL,
891:         jabatan                TEXT DEFAULT '',
892:         divisi                 TEXT DEFAULT '',
893:         no_ktp                 TEXT DEFAULT '',
894:         npwp                   TEXT DEFAULT '',
895:         npwp_ada               INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
896:         no_telp                TEXT DEFAULT '',
897:         kontak_darurat_nama    TEXT DEFAULT '',
898:         kontak_darurat_telp    TEXT DEFAULT '',
899:         golongan_darah         TEXT DEFAULT '',
900:         email                  TEXT DEFAULT NULL,
901:         alamat                 TEXT DEFAULT '',
902:         kota                   TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
903:         provinsi               TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
904:         kode_pos               TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
905:         foto_ktp               TEXT DEFAULT '',
906:         jenis_pegawai          TEXT DEFAULT NULL CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap')),
907:         status_ptkp            TEXT DEFAULT NULL,
908:         gaji_pokok             INTEGER DEFAULT 0,
909:         tunj_jabatan_standar   INTEGER DEFAULT 0,
910:         tunj_transport_standar INTEGER DEFAULT 0,
911:         tunj_makan_standar     INTEGER DEFAULT 0,
912:         tgl_masuk              TEXT DEFAULT NULL,
913:         status                 TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
914:         ikut_bpjs_kes          INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
915:         no_bpjs_kes            TEXT DEFAULT NULL,
916:         ikut_bpjs_tk           INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
917:         no_bpjs_tk             TEXT DEFAULT NULL,
918:         kelas_risiko_jkk       TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
919:         is_active              INTEGER DEFAULT 1,
920:         tgl_lahir              TEXT DEFAULT NULL,
921:         tgl_keluar             TEXT DEFAULT NULL,
922:         alasan_keluar          TEXT DEFAULT '',
923:         bank_nama              TEXT DEFAULT '', -- TO BE DEPRECATED
924:         bank_rekening          TEXT DEFAULT '', -- TO BE DEPRECATED
925:         bank_atas_nama         TEXT DEFAULT '', -- TO BE DEPRECATED
926:         coa_beban_gaji_kode    TEXT DEFAULT NULL,
927:         coa_hutang_gaji_kode   TEXT DEFAULT NULL,
928:         coa_kasbon_kode        TEXT DEFAULT NULL,
929:         anchor_1               TEXT DEFAULT NULL,
930:         anchor_2               TEXT DEFAULT NULL,
931:         kat_emp                TEXT DEFAULT 'EMPLOYEE',
932:         created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
933:         created_by             TEXT DEFAULT 'system',
934:         updated_at             TEXT DEFAULT NULL,
935:         updated_by             TEXT DEFAULT NULL,
936:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
937:         link_02 TEXT DEFAULT NULL
938:     );
```

- **`workers` (`migrations/runner.py:940-987`)**:
```sql
940:     CREATE TABLE IF NOT EXISTS workers (
941:         id                  INTEGER PRIMARY KEY AUTOINCREMENT,
942:         kode                TEXT NOT NULL UNIQUE,
943:         nama                TEXT NOT NULL,
944:         keahlian            TEXT DEFAULT '',
945:         no_ktp              TEXT DEFAULT '',
946:         npwp                TEXT DEFAULT '',
947:         npwp_ada            INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
948:         no_telp             TEXT DEFAULT '',
949:         alamat              TEXT DEFAULT '',
950:         kota                TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
951:         provinsi            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
952:         kode_pos            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
953:         tgl_lahir           TEXT DEFAULT NULL,
954:         tgl_masuk           TEXT DEFAULT NULL,
955:         tgl_keluar          TEXT DEFAULT NULL,
956:         alasan_keluar       TEXT DEFAULT '',
957:         status              TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
958:         jenis_pegawai       TEXT NOT NULL DEFAULT 'Harian' CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap','Harian')),
959:         status_ptkp         TEXT DEFAULT NULL,
960:         ikut_bpjs_kes       INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
961:         no_bpjs_kes         TEXT DEFAULT NULL,
962:         ikut_bpjs_tk        INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
963:         no_bpjs_tk          TEXT DEFAULT NULL,
964:         kelas_risiko_jkk    TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
965:         bank_nama           TEXT DEFAULT '',
966:         bank_rekening       TEXT DEFAULT '',
967:         bank_atas_nama      TEXT DEFAULT '',
968:         upah_harian         INTEGER DEFAULT 0,
969:         uang_makan_harian   INTEGER DEFAULT 0,
970:         upah_lembur_jam     INTEGER DEFAULT 0,
971:         foto_ktp            TEXT DEFAULT '',
972:         nama_kontak_darurat TEXT DEFAULT '',
973:         telp_kontak_darurat TEXT DEFAULT '',
974:         is_active           INTEGER DEFAULT 1,
975:         coa_beban_gaji_kode TEXT DEFAULT NULL,
976:         coa_hutang_gaji_kode TEXT DEFAULT NULL,
977:         coa_kasbon_kode     TEXT DEFAULT NULL,
978:         anchor_1            TEXT DEFAULT NULL,
979:         anchor_2            TEXT DEFAULT NULL,
980:         kat_emp             TEXT DEFAULT 'WORKER',
981:         created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
982:         created_by          TEXT DEFAULT 'system',
983:         updated_at          TEXT DEFAULT NULL,
984:         updated_by          TEXT DEFAULT NULL,
985:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
986:         link_02 TEXT DEFAULT NULL
987:     );
```

- **`payment_out_header` (`migrations/runner.py:1689-1716`)**:
```sql
1689:     CREATE TABLE IF NOT EXISTS payment_out_header (
1690:         kode               TEXT PRIMARY KEY NOT NULL,
1691:         tanggal            TEXT NOT NULL,
1692:         vendor_kode        TEXT DEFAULT NULL REFERENCES vendors(kode),
1693:         employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
1694:         worker_kode        TEXT DEFAULT NULL REFERENCES workers(kode),
1695:         payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
1696:         bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode), -- opsional, untuk pembayaran via bank
1697:         mata_uang_kode     TEXT DEFAULT 'IDR',
1698:         kurs               TEXT NOT NULL DEFAULT '1.00',
1699:         nominal_total      INTEGER NOT NULL DEFAULT 0,
1700:         keterangan         TEXT DEFAULT '',
1701:         no_ref_eksternal   TEXT DEFAULT '',
1702:         journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
1703:         status             TEXT DEFAULT 'DRAFT',
1704:         sumber_dana_kode   TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
1705:         status_pencairan   TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
1706:                            CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
1707:         created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
1708:         created_by         TEXT DEFAULT 'system',
1709:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1710:         link_01 TEXT DEFAULT NULL,
1711:         link_02 TEXT DEFAULT NULL,
1712:     anchor_1 TEXT DEFAULT NULL,
1713:     anchor_2 TEXT DEFAULT NULL,
1714:     print_count INTEGER DEFAULT 0,
1715:     last_printed_at TEXT DEFAULT ''
1716:     );
```

- **`payment_out_lines` (`migrations/runner.py:1718-1729`)**:
```sql
1718:     CREATE TABLE IF NOT EXISTS payment_out_lines (
1719:         header_kode          TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
1720:         id                   INTEGER NOT NULL,
1721:         purchase_invoice_kode TEXT DEFAULT NULL REFERENCES purchase_invoices(kode),
1722:         kasbon_kode          TEXT DEFAULT NULL REFERENCES kasbon(kode),
1723:         nominal_alokasi      INTEGER NOT NULL DEFAULT 0,
1724:         keterangan           TEXT DEFAULT '',
1725:         branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1726:         created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
1727:         link_02 TEXT DEFAULT NULL,
1728:         PRIMARY KEY (header_kode, id)
1729:     );
```

- **`sumber_dana` (`migrations/runner.py:1733-1749`)**:
```sql
1733:     CREATE TABLE IF NOT EXISTS sumber_dana (
1734:         kode              TEXT PRIMARY KEY NOT NULL,
1735:         nama              TEXT NOT NULL,
1736:         jenis             TEXT NOT NULL CHECK(jenis IN ('CASH','BANK','EWALLET','GIRO_CLEARING')),
1737:         coa_kode          TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1738:         bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
1739:         is_active         INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
1740:         branch_id         INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1741:         anchor_1          TEXT DEFAULT NULL,
1742:         anchor_2          TEXT DEFAULT NULL,
1743:         link_01           TEXT DEFAULT NULL,
1744:         link_02           TEXT DEFAULT NULL,
1745:         created_at        TEXT DEFAULT CURRENT_TIMESTAMP,
1746:         created_by        TEXT DEFAULT 'system',
1747:         updated_at        TEXT DEFAULT NULL,
1748:         updated_by        TEXT DEFAULT NULL
1749:     );
```

- **`payroll_payment_lines` (`migrations/runner.py:1751-1778`)**:
```sql
1751:     CREATE TABLE IF NOT EXISTS payroll_payment_lines (
1752:         header_kode               TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
1753:         id                        INTEGER NOT NULL,
1754:         gaji_header_kode          TEXT DEFAULT NULL,
1755:         upah_header_kode          TEXT DEFAULT NULL,
1756:         gaji_mingguan_header_kode TEXT DEFAULT NULL,
1757:         line_id                   INTEGER NOT NULL,
1758:         nominal                   INTEGER NOT NULL CHECK(nominal > 0),
1759:         keterangan                TEXT DEFAULT '',
1760:         branch_id                 INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1761:         anchor_1                  TEXT DEFAULT NULL,
1762:         anchor_2                  TEXT DEFAULT NULL,
1763:         link_01                   TEXT DEFAULT NULL,
1764:         link_02                   TEXT DEFAULT NULL,
1765:         created_at                TEXT DEFAULT CURRENT_TIMESTAMP,
1766:         created_by                TEXT DEFAULT 'system',
1767:         updated_at                TEXT DEFAULT NULL,
1768:         updated_by                TEXT DEFAULT NULL,
1769:         PRIMARY KEY (header_kode, id),
1770:         CHECK ((gaji_header_kode IS NOT NULL) + (upah_header_kode IS NOT NULL) + (gaji_mingguan_header_kode IS NOT NULL) = 1),
1771:         FOREIGN KEY (gaji_header_kode, line_id) REFERENCES gaji_lines(header_kode, id) ON DELETE RESTRICT,
1772:         FOREIGN KEY (upah_header_kode, line_id) REFERENCES upah_lines(header_kode, id) ON DELETE RESTRICT,
1773:         FOREIGN KEY (gaji_mingguan_header_kode, line_id) REFERENCES gaji_mingguan_lines(header_kode, id) ON DELETE RESTRICT
1774:     );
1775:     CREATE INDEX IF NOT EXISTS idx_payroll_payment_gaji_line ON payroll_payment_lines(gaji_header_kode, line_id);
1776:     CREATE INDEX IF NOT EXISTS idx_payroll_payment_upah_line ON payroll_payment_lines(upah_header_kode, line_id);
1777:     CREATE INDEX IF NOT EXISTS idx_payroll_payment_mingguan_line ON payroll_payment_lines(gaji_mingguan_header_kode, line_id);
```

### 2B. `core/settings_hygiene.py` & Deteksi Dialect di `core/db_adapter.py`

#### Verbatim Utuh `core/settings_hygiene.py:1-523`
```python
1: """
2: core/settings_hygiene.py — Audit & Pembersihan Terukur Konfigurasi `settings` (COA & Legacy Keys).
3: 
4: Prinsip:
5: 1. Read-only audit by default (`audit_settings_hygiene`): mengukur seluruh tautan lintas tabel
6:    (COA, journal_lines aktif/total, inv_categories, bank_accounts, master mitra, dan key settings lain)
7:    tanpa memodifikasi satu baris pun.
8: 2. Fail-closed validation: tidak mempromosikan akun COA yang melanggar PSAK (non-leaf, non-aktif,
9:    is_contra=1, HPP pada slot non-HPP, atau kategori laporan keliru) dan tidak menimpa konflik
10:    ketika key kanonik & key legacy berisi kode berbeda.
11: 3. Mutual safety dengan backend runtime: key mirror yang masih diwajibkan modul aktif
12:    (seperti `akun_piutang_karyawan` pada Payroll upah_service) tidak dihapus, melainkan diaudit
13:    paritasnya terhadap sibling kanonik UI.
14: 4. Full audit trail: setiap mutasi melalui `apply_settings_hygiene` wajib mencatat `audit_log`.
15: """
16: 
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
27: from core.settings import assert_asset_coa, assert_expense_coa, assert_leaf_coa, assert_revenue_coa
28: from core.time_helper import get_current_time_str
29: 
30: # Key legacy yang telah digantikan oleh key kanonik modern di UI Pengaturan.
31: # Seluruh key legacy di bawah sudah dipensiunkan dari backend runtime dan seed_settings.json
32: # sehingga wajib dihapus (DELETE_ROW) setelah nilainya diverifikasi/dimigrasikan ke key kanonik.
33: SUPERSEDED_LEGACY_RULES: Dict[str, Dict[str, str]] = {
34:     "akun_selisih_pembulatan_persediaan": {
35:         "canonical_key": "akun_beban_selisih_persediaan",
36:         "clear_mode": "DELETE_ROW",
37:         "validator": "EXPENSE_NON_HPP",
38:         "reason": "Digantikan oleh slot kanonik 'akun_beban_selisih_persediaan' (PSAK 14 non-HPP, non-kontra).",
39:     },
40:     "akun_pph23_piutang": {
41:         "canonical_key": "akun_pph_dibayar_dimuka",
42:         "clear_mode": "DELETE_ROW",
43:         "validator": "BS_ASSET_NON_CONTRA",
44:         "reason": "Digantikan oleh slot kanonik 'akun_pph_dibayar_dimuka' di Pengaturan Akuntansi.",
45:     },
46:     "akun_piutang_karyawan": {
47:         "canonical_key": "akun_kasbon_employee",
48:         "clear_mode": "DELETE_ROW",
49:         "validator": "BS_ASSET_NON_CONTRA",
50:         "reason": "Digantikan oleh slot kanonik 'akun_kasbon_employee' (dan 'akun_kasbon_tk' khusus Tukang).",
51:     },
52:     "akun_dp_pelanggan": {
53:         "canonical_key": "akun_uang_muka_customer",
54:         "clear_mode": "DELETE_ROW",
55:         "validator": "BS_LIABILITY_NON_CONTRA",
56:         "reason": "Digantikan oleh slot kanonik 'akun_uang_muka_customer' di Pengaturan Akuntansi.",
57:     },
58:     "akun_pendapatan": {
59:         "canonical_key": "akun_pendapatan_utama",
60:         "clear_mode": "DELETE_ROW",
61:         "validator": "PL_REVENUE_NON_CONTRA",
62:         "reason": "Digantikan oleh slot kanonik 'akun_pendapatan_utama' / 'akun_pendapatan_proyek'.",
63:     },
64: }
65: 
66: # Key yatim/usang yang tidak memiliki konsumen aktif di backend maupun UI Pengaturan.
67: # Catatan: `akun_kasbon_karyawan` dicek dinamis terhadap `personnel_types.settings_key_kasbon`
68: # agar tidak pernah terhapus jika masih ditunjuk tabel jenis personalia.
69: DEAD_ORPHAN_CANDIDATES: Dict[str, str] = {
70:     "akun_dana_kerja_mandor": "Key warisan lama tanpa pembaca aktif di backend maupun _ALLOWED_SETTINGS_KEYS.",
71:     "akun_hpp": "Digantikan oleh inv_categories.coa_hpp_kode dan fallback UI inv_coa_hpp.",
72:     "akun_pajak_resto": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
73:     "akun_service_charge": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
74:     "pajak_resto_aktif": "Flag modul F&B lama; pajak daerah PB1 kini dikelola langsung melalui master tax_rates/tax_jenis.",
75: }
76: 
77: # Seluruh key alias/mirror lama sudah dipensiunkan ke SUPERSEDED_LEGACY_RULES.
78: BACKEND_MIRROR_PAIRS: Dict[str, Dict[str, str]] = {}
79: 
80: # Seluruh key akun COA resmi yang diakui sistem saat ini (selain SUPERSEDED, DEAD_ORPHAN, BACKEND_MIRROR).
81: ACTIVE_CANONICAL_COA_KEYS: frozenset[str] = frozenset({
82:     "akun_kas", "akun_piutang", "akun_um_vendor", "akun_kas_kecil",
83:     "akun_hutang", "akun_beban_mhd", "akun_tk_langsung", "akun_gaji",
84:     "akun_ppn_masukan", "akun_ppn_keluaran", "akun_pph21", "akun_pph23",
85:     "akun_pph_dibayar_dimuka", "akun_pph2529", "akun_pph_badan",
86:     "akun_uang_muka_customer", "akun_pph_final_umkm", "akun_beban_pph_final_umkm",
87:     "akun_beban_pph_final_konstruksi", "akun_hutang_pph_final_konstruksi",
88:     "akun_hutang_gaji_employee", "akun_kasbon_employee",
89:     "akun_potongan_lain", "akun_potongan_lain_tk", "akun_beban_pph21",
90:     "akun_hutang_bpjs_kes", "akun_hutang_bpjs_tk_jht", "akun_hutang_bpjs_tk_jp",
91:     "akun_hutang_bpjs_tk_jkk", "akun_hutang_bpjs_tk_jkm",
92:     "akun_beban_bpjs_kes", "akun_beban_bpjs_tk_jht", "akun_beban_bpjs_tk_jp",
93:     "akun_beban_bpjs_tk_jkk", "akun_beban_bpjs_tk_jkm",
94:     "akun_laba_rugi_tahun_berjalan", "akun_laba_ditahan",
95:     "akun_rugi_pelepasan_aset", "akun_tk_borongan", "akun_hutang_upah_tk",
96:     "akun_hutang_bpjs_tk", "akun_beban_bpjs_tk",
97:     "inv_coa_persediaan", "inv_coa_hpp", "akun_piutang_retensi",
98:     "akun_kasbon_tk", "akun_pendapatan_lain",
99:     "akun_pendapatan_utama", "akun_pendapatan_proyek",
100:     "akun_beban_selisih_persediaan",
101:     "akun_modal_pemilik", "akun_prive_pemilik",
102: })
103: 
104: 
105: def _load_seed_setting_keys() -> set[str]:
106:     cfg_path = os.path.join(BASE_DIR, "config", "seed_settings.json")
107:     if not os.path.exists(cfg_path):
108:         return set()
109:     with open(cfg_path, "r", encoding="utf-8") as f:
110:         data = json.load(f)
111:     return {str(item.get("key") or "") for item in data.get("settings", []) if item.get("key")}
112: 
113: 
114: def _table_exists(c, table_name: str) -> bool:
115:     row = c.execute(
116:         "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
117:         (table_name,),
118:     ).fetchone()
119:     return row is not None
120: 
121: 
122: def _scalar_count(c, sql: str, params: Tuple[Any, ...]) -> int:
123:     val = c.execute(sql, params).scalar()
124:     return int(val or 0)
125: 
126: 
127: def _validate_liability_non_contra(c, kode: str) -> None:
128:     assert_leaf_coa(c, kode, "COA Liabilitas")
129:     cat = c.execute(
130:         """
131:         SELECT c.nama, c.is_contra, cat.report_type, cat.normal_balance, cat.nama AS cat_nama
132:         FROM coa c
133:         JOIN coa_categories cat ON cat.id = c.category_id
134:         WHERE c.kode = ?
135:         """,
136:         (kode,),
137:     ).fetchone()
138:     if not cat or cat["report_type"] != "BS" or cat["normal_balance"] != "K" or int(cat["is_contra"] or 0) != 0:
139:         cat_info = cat["cat_nama"] if cat else "Tidak diketahui"
140:         raise HTTPException(
141:             400,
142:             f"COA '{kode}' harus merupakan akun Liabilitas aktif (Neraca, Kredit, non-kontra), bukan '{cat_info}'.",
143:         )
144: 
145: 
146: def _validate_target_coa(c, validator_kind: str, coa_kode: str) -> Tuple[bool, str]:
147:     try:
148:         if validator_kind == "EXPENSE_NON_HPP":
149:             assert_expense_coa(c, coa_kode, "COA Target", allow_hpp=False)
150:         elif validator_kind == "BS_ASSET_NON_CONTRA":
151:             assert_asset_coa(c, coa_kode, "COA Aset")
152:         elif validator_kind == "BS_LIABILITY_NON_CONTRA":
153:             _validate_liability_non_contra(c, coa_kode)
154:         elif validator_kind == "PL_REVENUE_NON_CONTRA":
155:             assert_revenue_coa(c, coa_kode, "COA Pendapatan")
156:         else:
157:             assert_leaf_coa(c, coa_kode, "COA Target")
158:         return True, ""
159:     except HTTPException as exc:
160:         return False, str(exc.detail)
161: 
162: 
163: def inspect_coa_links(c, coa_kode: str, *, exclude_setting_key: Optional[str] = None) -> Dict[str, Any]:
164:     """Ukur seluruh tautan data lintas tabel terhadap sebuah kode akun COA tanpa mutasi."""
165:     kode_clean = str(coa_kode or "").strip()
166:     if not kode_clean:
167:         return {"coa_exists": False}
168: 
169:     coa_row = None
170:     if _table_exists(c, "coa") and _table_exists(c, "coa_categories"):
171:         coa_row = c.execute(
172:             """
173:             SELECT c.kode, c.nama, c.is_leaf, c.is_contra, c.is_active, c.anchor_1,
174:                    cat.nama AS cat_nama, cat.report_type, cat.normal_balance
175:             FROM coa c
176:             LEFT JOIN coa_categories cat ON cat.id = c.category_id
177:             WHERE c.kode = ?
178:             """,
179:             (kode_clean,),
180:         ).fetchone()
181: 
182:     jnl_stats = {"total_lines": 0, "active_lines": 0, "active_debit_sen": 0, "active_kredit_sen": 0}
183:     if _table_exists(c, "journal_lines") and _table_exists(c, "journal_header"):
184:         jr = c.execute(
185:             """
186:             SELECT COUNT(*) AS total_lines,
187:                    COALESCE(SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN 1 ELSE 0 END), 0) AS active_lines,
188:                    COALESCE(SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN jl.debit ELSE 0 END), 0) AS active_debit_sen,
189:                    COALESCE(SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN jl.kredit ELSE 0 END), 0) AS active_kredit_sen
190:             FROM journal_lines jl
191:             LEFT JOIN journal_header jh ON jh.kode = jl.header_kode
192:             WHERE jl.coa_kode = ?
193:             """,
194:             (kode_clean,),
195:         ).fetchone()
196:         if jr:
197:             jnl_stats = {
198:                 "total_lines": int(jr["total_lines"] or 0),
199:                 "active_lines": int(jr["active_lines"] or 0),
200:                 "active_debit_sen": int(jr["active_debit_sen"] or 0),
201:                 "active_kredit_sen": int(jr["active_kredit_sen"] or 0),
202:             }
203: 
204:     ref_checks: List[Tuple[str, str, Tuple[Any, ...]]] = [
205:         ("inv_categories", "SELECT COUNT(*) FROM inv_categories WHERE coa_persediaan_kode=? OR coa_hpp_kode=? OR coa_penjualan_barang_kode=?", (kode_clean, kode_clean, kode_clean)),
206:         ("asset_categories", "SELECT COUNT(*) FROM asset_categories WHERE coa_kode=? OR coa_akumulasi=? OR coa_beban=?", (kode_clean, kode_clean, kode_clean)),
207:         ("bank_accounts", "SELECT COUNT(*) FROM bank_accounts WHERE coa_kode=?", (kode_clean,)),
208:         ("vendors", "SELECT COUNT(*) FROM vendors WHERE default_coa_kode=?", (kode_clean,)),
209:         ("customers", "SELECT COUNT(*) FROM customers WHERE default_coa_kode=?", (kode_clean,)),
210:         ("sumber_dana", "SELECT COUNT(*) FROM sumber_dana WHERE coa_kode=?", (kode_clean,)),
211:         ("tax_rates", "SELECT COUNT(*) FROM tax_rates WHERE coa_kode=?", (kode_clean,)),
212:         ("payment_methods", "SELECT COUNT(*) FROM payment_methods WHERE akun_debet_default=? OR akun_kredit_default=?", (kode_clean, kode_clean)),
213:     ]
214:     table_refs: Dict[str, int] = {}
215:     for tbl, sql, params in ref_checks:
216:         if _table_exists(c, tbl):
217:             cnt = _scalar_count(c, sql, params)
218:             if cnt > 0:
219:                 table_refs[tbl] = cnt
220: 
221:     other_settings: List[str] = []
222:     if _table_exists(c, "settings"):
223:         rows_other = c.execute(
224:             "SELECT key FROM settings WHERE value = ? ORDER BY key",
225:             (kode_clean,),
226:         ).fetchall()
227:         other_settings = [
228:             r["key"] for r in rows_other
229:             if r["key"] != exclude_setting_key
230:         ]
231: 
232:     return {
233:         "coa_exists": coa_row is not None,
234:         "coa_nama": coa_row["nama"] if coa_row else None,
235:         "coa_active": int(coa_row["is_active"]) if coa_row and coa_row["is_active"] is not None else None,
236:         "is_leaf": int(coa_row["is_leaf"]) if coa_row and coa_row["is_leaf"] is not None else None,
237:         "is_contra": int(coa_row["is_contra"]) if coa_row and coa_row["is_contra"] is not None else None,
238:         "anchor_1": coa_row["anchor_1"] if coa_row else None,
239:         "report_type": coa_row["report_type"] if coa_row else None,
240:         "normal_balance": coa_row["normal_balance"] if coa_row else None,
241:         "cat_nama": coa_row["cat_nama"] if coa_row else None,
242:         "journal_lines_total": jnl_stats["total_lines"],
243:         "journal_lines_active": jnl_stats["active_lines"],
244:         "active_debit_sen": jnl_stats["active_debit_sen"],
245:         "active_kredit_sen": jnl_stats["active_kredit_sen"],
246:         "table_refs": table_refs,
247:         "other_settings_keys": other_settings,
248:     }
249: 
250: 
251: def _get_personnel_settings_keys(c) -> set[str]:
252:     if not _table_exists(c, "personnel_types"):
253:         return set()
254:     rows_pt = c.execute(
255:         "SELECT settings_key_kasbon FROM personnel_types WHERE settings_key_kasbon IS NOT NULL"
256:     ).fetchall()
257:     return {str(r["settings_key_kasbon"]).strip() for r in rows_pt if str(r["settings_key_kasbon"] or "").strip()}
258: 
259: 
260: def audit_settings_hygiene(c) -> Dict[str, Any]:
261:     """
262:     Audit 100% READ-ONLY atas key tersembunyi/legacy pada tabel `settings`
263:     beserta pengukuran tautan COA lintas tabel.
264:     """
265:     seed_keys = _load_seed_setting_keys()
266:     personnel_keys = _get_personnel_settings_keys(c)
267: 
268:     settings_rows = c.execute("SELECT key, value FROM settings ORDER BY key").fetchall()
269:     settings_map: Dict[str, str] = {r["key"]: str(r["value"] or "") for r in settings_rows}
270: 
271:     items: List[Dict[str, Any]] = []
272:     unknown_coa_keys: List[Dict[str, Any]] = []
273: 
274:     # 1. Superseded legacy keys -> canonical keys
275:     for legacy_key, rule in SUPERSEDED_LEGACY_RULES.items():
276:         if legacy_key not in settings_map:
277:             continue
278:         legacy_val = settings_map.get(legacy_key, "").strip()
279:         canon_key = rule["canonical_key"]
280:         canon_val = settings_map.get(canon_key, "").strip()
281:         if not legacy_val:
282:             if rule["clear_mode"] == "DELETE_ROW":
283:                 items.append({
284:                     "key": legacy_key,
285:                     "value": "",
286:                     "classification": "SUPERSEDED_LEGACY",
287:                     "canonical_key": canon_key,
288:                     "canonical_value": canon_val,
289:                     "clear_mode": "DELETE_ROW",
290:                     "action": "CLEAR_REDUNDANT",
291:                     "reason": f"Baris kosong key legacy yang sudah dipensiunkan; siap dihapus. {rule['reason']}",
292:                     "links": {"coa_exists": False},
293:                 })
294:             continue
295:         links = inspect_coa_links(c, legacy_val, exclude_setting_key=legacy_key)
296:         is_valid, valid_err = _validate_target_coa(c, rule["validator"], legacy_val)
297: 
298:         if not canon_val:
299:             if is_valid:
300:                 action = "MIGRATE_AND_CLEAR"
301:                 reason = f"Memindahkan nilai '{legacy_val}' ke key kanonik '{canon_key}' dan mengosongkan key lama."
302:             else:
303:                 action = "REVIEW_INVALID_COA"
304:                 reason = f"Nilai legacy '{legacy_val}' tidak lolos validasi PSAK ({valid_err}); butuh tinjauan manual."
305:         elif canon_val == legacy_val:
306:             action = "CLEAR_REDUNDANT"
307:             reason = f"Key kanonik '{canon_key}' sudah bernilai sama ('{canon_val}'); key legacy siap dikosongkan."
308:         else:
309:             action = "REVIEW_CONFLICT"
310:             reason = (
311:                 f"Konflik nilai: '{legacy_key}'='{legacy_val}' berbeda dari '{canon_key}'='{canon_val}'. "
312:                 "Tidak ditimpa otomatis demi keamanan."
313:             )
314: 
315:         items.append({
316:             "key": legacy_key,
317:             "value": legacy_val,
318:             "classification": "SUPERSEDED_LEGACY",
319:             "canonical_key": canon_key,
320:             "canonical_value": canon_val,
321:             "clear_mode": rule["clear_mode"],
322:             "action": action,
323:             "reason": reason,
324:             "links": links,
325:         })
326: 
327:     # 2. Dead orphan candidates (tidak punya pembaca runtime)
328:     dynamic_dead = dict(DEAD_ORPHAN_CANDIDATES)
329:     if "akun_kasbon_karyawan" in settings_map and "akun_kasbon_karyawan" not in personnel_keys:
330:         dynamic_dead["akun_kasbon_karyawan"] = (
331:             "Tidak direferensikan di personnel_types.settings_key_kasbon maupun backend/UI aktif."
332:         )
333: 
334:     for dead_key, desc in dynamic_dead.items():
335:         if dead_key not in settings_map:
336:             continue
337:         dead_val = settings_map.get(dead_key, "").strip()
338:         if dead_key in personnel_keys:
339:             continue
340:         if dead_key in seed_keys and not dead_val:
341:             continue
342:         links = inspect_coa_links(c, dead_val, exclude_setting_key=dead_key) if dead_val else {"coa_exists": False}
343:         items.append({
344:             "key": dead_key,
345:             "value": dead_val,
346:             "classification": "DEAD_ORPHAN",
347:             "canonical_key": None,
348:             "canonical_value": None,
349:             "clear_mode": "EMPTY_VALUE" if dead_key in seed_keys else "DELETE_ROW",
350:             "action": "DELETE_DEAD_ORPHAN",
351:             "reason": desc,
352:             "links": links,
353:         })
354: 
355:     # 3. Backend-required mirror keys (hanya pantau sinkronisasi, DILARANG dihapus)
356:     for mirror_key, meta in BACKEND_MIRROR_PAIRS.items():
357:         if mirror_key not in settings_map:
358:             continue
359:         m_val = settings_map.get(mirror_key, "").strip()
360:         canon_key = meta["canonical_key"]
361:         c_val = settings_map.get(canon_key, "").strip()
362:         links = inspect_coa_links(c, m_val, exclude_setting_key=mirror_key) if m_val else {"coa_exists": False}
363: 
364:         if m_val == c_val:
365:             action = "MIRROR_SYNCED"
366:             reason = f"Selaras dengan '{canon_key}'. {meta['reason']}"
367:         elif not m_val and c_val:
368:             action = "MIRROR_EMPTY_SYNC_RECOMMENDED"
369:             reason = f"Mirror kosong sedangkan '{canon_key}'='{c_val}'. {meta['reason']}"
370:         elif m_val and not c_val:
371:             action = "CANONICAL_EMPTY_MIRROR_SET"
372:             reason = f"Mirror='{m_val}' terisi namun '{canon_key}' masih kosong. {meta['reason']}"
373:         else:
374:             action = "MIRROR_DRIFT"
375:             reason = f"Nilai berbeda ('{mirror_key}'='{m_val}' vs '{canon_key}'='{c_val}'). {meta['reason']}"
376: 
377:         items.append({
378:             "key": mirror_key,
379:             "value": m_val,
380:             "classification": "BACKEND_MIRROR_REQUIRED",
381:             "canonical_key": canon_key,
382:             "canonical_value": c_val,
383:             "clear_mode": "KEEP",
384:             "action": action,
385:             "reason": reason,
386:             "links": links,
387:         })
388: 
389:     # 4. Deteksi key akun COA asing lain yang belum terdaftar di tabel aturan di atas
390:     recognized_coa_keys = (
391:         ACTIVE_CANONICAL_COA_KEYS
392:         | set(SUPERSEDED_LEGACY_RULES.keys())
393:         | set(DEAD_ORPHAN_CANDIDATES.keys())
394:         | set(BACKEND_MIRROR_PAIRS.keys())
395:         | personnel_keys
396:         | {"akun_kasbon_karyawan"}
397:     )
398:     for k, val in settings_map.items():
399:         if (k.startswith("akun_") or k.startswith("inv_coa_")) and k not in recognized_coa_keys:
400:             links = inspect_coa_links(c, val.strip(), exclude_setting_key=k) if val.strip() else {"coa_exists": False}
401:             unknown_coa_keys.append({
402:                 "key": k,
403:                 "value": val.strip(),
404:                 "classification": "UNKNOWN_COA_KEY",
405:                 "action": "REVIEW_UNKNOWN",
406:                 "reason": "Key bertema akun COA tidak terdaftar di katalog resmi aplikasi.",
407:                 "links": links,
408:             })
409: 
410:     summary: Dict[str, int] = {}
411:     for entry in items:
412:         act = entry["action"]
413:         summary[act] = summary.get(act, 0) + 1
414:     for entry in unknown_coa_keys:
415:         act = entry["action"]
416:         summary[act] = summary.get(act, 0) + 1
417: 
418:     return {
419:         "total_settings": len(settings_rows),
420:         "personnel_settings_keys": sorted(personnel_keys),
421:         "items": items,
422:         "unknown_coa_keys": unknown_coa_keys,
423:         "summary": summary,
424:     }
425: 
426: 
427: def _upsert_setting_with_audit(c, key: str, new_val: str, *, actor: str, now_ts: str) -> None:
428:     old_row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
429:     old_val = old_row["value"] if old_row else None
430:     if old_row is None:
431:         c.execute(
432:             """INSERT INTO settings (key, value, created_at, created_by, updated_at, updated_by)
433:                VALUES (?, ?, ?, ?, ?, ?)""",
434:             (key, new_val, now_ts, actor, now_ts, actor),
435:         )
436:         write_audit(c, "settings", key, "INSERT", None, {"value": new_val}, user=actor)
437:     elif old_val != new_val:
438:         c.execute(
439:             "UPDATE settings SET value = ?, updated_at = ?, updated_by = ? WHERE key = ?",
440:             (new_val, now_ts, actor, key),
441:         )
442:         write_audit(c, "settings", key, "UPDATE", {"value": old_val}, {"value": new_val}, user=actor)
443: 
444: 
445: def _clear_or_delete_setting_with_audit(
446:     c, key: str, *, clear_mode: str, actor: str, now_ts: str
447: ) -> None:
448:     old_row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
449:     if old_row is None:
450:         return
451:     old_val = old_row["value"]
452:     if clear_mode == "EMPTY_VALUE":
453:         if old_val != "":
454:             c.execute(
455:                 "UPDATE settings SET value = '', updated_at = ?, updated_by = ? WHERE key = ?",
456:                 (now_ts, actor, key),
457:             )
458:             write_audit(c, "settings", key, "UPDATE", {"value": old_val}, {"value": ""}, user=actor)
459:     else:
460:         c.execute("DELETE FROM settings WHERE key = ?", (key,))
461:         write_audit(c, "settings", key, "DELETE", {"value": old_val}, None, user=actor)
462: 
463: 
464: def apply_settings_hygiene(
465:     c,
466:     *,
467:     actor: str = "SETTINGS_HYGIENE",
468:     sync_mirrors: bool = False,
469: ) -> Dict[str, Any]:
470:     """
471:     Eksekusi pembersihan terukur di dalam transaksi aktif pemanggil dan catat setiap mutasi ke `audit_log`.
472:     Hanya mengeksekusi aksi yang lolos verifikasi penuh; konflik atau COA tidak valid ditahan.
473:     """
474:     before = audit_settings_hygiene(c)
475:     now_ts = get_current_time_str()
476:     applied: List[Dict[str, Any]] = []
477:     skipped: List[Dict[str, Any]] = []
478: 
479:     for item in before["items"]:
480:         action = item["action"]
481:         key = item["key"]
482:         val = item["value"]
483:         canon_key = item.get("canonical_key")
484:         clear_mode = item.get("clear_mode", "DELETE_ROW")
485: 
486:         if action == "MIGRATE_AND_CLEAR" and canon_key:
487:             _upsert_setting_with_audit(c, canon_key, val, actor=actor, now_ts=now_ts)
488:             _clear_or_delete_setting_with_audit(c, key, clear_mode=clear_mode, actor=actor, now_ts=now_ts)
489:             applied.append({"key": key, "action": action, "target_key": canon_key, "value": val})
490:         elif action == "CLEAR_REDUNDANT":
491:             _clear_or_delete_setting_with_audit(c, key, clear_mode=clear_mode, actor=actor, now_ts=now_ts)
492:             applied.append({"key": key, "action": action, "target_key": canon_key, "value": val})
493:         elif action == "DELETE_DEAD_ORPHAN":
494:             _clear_or_delete_setting_with_audit(c, key, clear_mode=clear_mode, actor=actor, now_ts=now_ts)
495:             applied.append({"key": key, "action": action, "old_value": val})
496:         elif sync_mirrors and action in ("MIRROR_EMPTY_SYNC_RECOMMENDED", "CANONICAL_EMPTY_MIRROR_SET"):
497:             if action == "MIRROR_EMPTY_SYNC_RECOMMENDED":
498:                 ok_leaf, leaf_err = _validate_target_coa(c, "LEAF", item["canonical_value"])
499:                 if not ok_leaf:
500:                     skipped.append({"key": key, "action": "REVIEW_INVALID_COA", "reason": leaf_err})
501:                     continue
502:                 _upsert_setting_with_audit(c, key, item["canonical_value"], actor=actor, now_ts=now_ts)
503:                 applied.append({"key": key, "action": "SYNC_MIRROR", "value": item["canonical_value"]})
504:             else:
505:                 ok_leaf, leaf_err = _validate_target_coa(c, "LEAF", val)
506:                 if not ok_leaf:
507:                     skipped.append({"key": key, "action": "REVIEW_INVALID_COA", "reason": leaf_err})
508:                     continue
509:                 _upsert_setting_with_audit(c, canon_key, val, actor=actor, now_ts=now_ts)
510:                 applied.append({"key": canon_key, "action": "SYNC_CANONICAL_FROM_MIRROR", "value": val})
511:         elif action in ("REVIEW_INVALID_COA", "REVIEW_CONFLICT", "MIRROR_DRIFT"):
512:             skipped.append({"key": key, "action": action, "reason": item["reason"]})
513: 
514:     for unk in before["unknown_coa_keys"]:
515:         skipped.append({"key": unk["key"], "action": unk["action"], "reason": unk["reason"]})
516: 
517:     after = audit_settings_hygiene(c)
518:     return {
519:         "before": before,
520:         "applied": applied,
521:         "skipped": skipped,
522:         "after": after,
523:     }
```

#### Mekanisme Deteksi Dialect di `core/db_adapter.py` (`core/db_adapter.py:16-28, 204-280, 315-381`)
*(Catatan: berkas `core/db.py` tidak ada di repositori; modul koneksi DB resmi proyek ini adalah `core/db_adapter.py`.)*
```python
16: import os
17: import logging
18: from contextlib import contextmanager
19: 
20: _log = logging.getLogger(__name__)
21: 
22: 
23: DATABASE_URL = os.environ.get("DATABASE_URL", "")
24: DB_DRIVER    = "postgresql" if DATABASE_URL.startswith("postgresql") else "sqlite"
```
```python
315:     class _PostgreSQLAdapter:
316:         def __init__(self, conn):
317:             self._conn = conn
318:             self._cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
319: 
320:         @staticmethod
321:         def _translate(sql: str) -> str:
322:             return sql.replace("?", "%s")
```
> **Fakta Deteksi Dialect:**
> 1. `core.db_adapter.DB_DRIVER` bernilai `"postgresql"` atau `"sqlite"` berdasarkan `DATABASE_URL`.
> 2. Adapter runtime adalah `_PostgreSQLAdapter` (PostgreSQL, `raw_conn()` dari modul `psycopg2`) vs `_SQLiteAdapter` (SQLite, `raw_conn()` dari modul `sqlite3`/`sqlcipher3`).
> 3. `_PostgreSQLAdapter._translate` menerjemahkan `?` -> `%s` secara otomatis, sehingga query `SELECT 1 FROM information_schema.tables WHERE table_schema = current_schema() AND table_name = ?` berjalan aman di PostgreSQL tanpa gagal transaksi (`InFailedSqlTransaction`).
> 4. Di SQLite, `information_schema` tidak tersedia, sehingga `_table_exists` wajib memilih `information_schema.tables` saat dialect/adapter adalah PostgreSQL dan `sqlite_master` saat SQLite — tanpa `try/except` SQL yang dapat membatalkan transaksi PostgreSQL.

### 2C. `core/po_match_service.py` (`[FULL FROZEN FILE]`)

#### Verbatim Utuh `_RAB_KOMPONEN_APPROVED_CTE` & `get_variance_report` (`core/po_match_service.py:304-458`)
```python
304: _RAB_KOMPONEN_APPROVED_CTE = """
305:     SELECT rk2.kode FROM rab_komponen rk2
306:     JOIN rab_item ri2 ON ri2.kode = rk2.item_kode
307:     JOIN rab_kelompok rk_l2 ON rk_l2.kode = ri2.kelompok_kode
308:     JOIN rab_fase rf2 ON rf2.kode = rk_l2.fase_kode
309:     JOIN rab_version rv2 ON rv2.kode = rf2.version_kode
310:     WHERE rv2.project_kode = ? AND rv2.status = 'APPROVED' AND rv2.is_active = 1
311: """
312: 
313: 
314: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
315: def get_variance_report(c, project_kode: str) -> dict:
316:     """
317:     Per rab_komponen pada versi RAB APPROVED milik proyek:
318:       pagu                 = rab_komponen.total (rencana)
319:       komitmen             = Σ (harga × qty) purchase_order_lines yang menaut komponen
320:       realisasi_invoice    = Σ purchase_invoice_lines.nominal (invoice aktif) yang menaut
321:       realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
322:       realisasi_total      = realisasi_invoice + realisasi_petty_cash
323:       deviasi              = realisasi_total − pagu
324:       flag                 = OK | RISK (komitmen > pagu) | OVER (realisasi_total > pagu)
325:     Komitmen dan realisasi dilaporkan berdampingan (tidak digabung) agar
326:     drift tiap tahap terbaca terpisah: rencana → pesan → tagih/kas kecil.
327:     """
328:     project = c.execute(
329:         "SELECT kode, nama_proyek, cost_center, status FROM rab_project WHERE kode = ?",
330:         (project_kode,)
331:     ).fetchone()
332:     if project is None:
333:         raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
334:     project = dict(project)
335: 
336:     rows = c.execute(
337:         """
338:         SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
339:                rk.inv_item_kode
340:         FROM rab_komponen rk
341:         JOIN rab_item  ri ON ri.kode = rk.item_kode
342:         JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
343:         JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
344:         JOIN rab_version rv ON rv.kode = rf.version_kode
345:         WHERE rv.project_kode = ? AND rv.status = 'APPROVED' AND rv.is_active = 1
346:         ORDER BY ri.kode, rk.kode
347:         """,
348:         (project_kode,)
349:     ).fetchall()
350: 
351:     komitmen = {
352:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
353:             f"""
354:             SELECT pol.rab_komponen_kode AS k,
355:                    SUM(pol.harga * pol.qty) AS v
356:             FROM purchase_order_lines pol
357:             WHERE pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
358:             GROUP BY pol.rab_komponen_kode
359:             """,
360:             (project_kode,)
361:         ).fetchall()
362:     }
363:     realisasi = {
364:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
365:             f"""
366:             SELECT pil.rab_komponen_kode AS k,
367:                    SUM(pil.nominal) AS v
368:             FROM purchase_invoice_lines pil
369:             JOIN purchase_invoices pi ON pi.kode = pil.header_kode
370:             WHERE pi.is_active = 1 AND pi.status != 'VOID'
371:               AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
372:             GROUP BY pil.rab_komponen_kode
373:             """,
374:             (project_kode,)
375:         ).fetchall()
376:     }
377:     realisasi_petty_cash = {
378:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
379:             """
380:             SELECT pl.rab_komponen_kode AS k,
381:                    COALESCE(SUM(pl.nominal), 0) AS v
382:             FROM petty_cash_lines pl
383:             JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
384:             JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
385:             JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
386:             JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
387:             JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
388:             JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
389:             JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
390:             JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
391:             WHERE rv_chk.project_kode = ?
392:               AND UPPER(rv_chk.status) = 'APPROVED'
393:               AND COALESCE(rv_chk.is_active, 1) = 1
394:               AND UPPER(pc.tipe) = 'KELUAR'
395:               AND COALESCE(pc.is_void, 0) = 0
396:               AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
397:               AND COALESCE(pc.is_active, 1) = 1
398:               AND pc.branch_id = rp_chk.branch_id
399:               AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
400:               AND UPPER(pc_ptj.status) = 'LUNAS'
401:               AND COALESCE(pc_ptj.is_void, 0) = 0
402:               AND COALESCE(pc_ptj.is_active, 1) = 1
403:               AND pc_ptj.branch_id = rp_chk.branch_id
404:               AND pl.rab_komponen_kode IS NOT NULL
405:             GROUP BY pl.rab_komponen_kode
406:             """,
407:             (project_kode,)
408:         ).fetchall()
409:     }
410: 
411:     components = []
412:     tot_pagu = tot_kom = tot_rea_inv = tot_rea_pc = tot_rea_total = 0
413:     for r in rows:
414:         d = dict(r)
415:         k = d['komponen_kode']
416:         pagu = int(d['pagu'] or 0)
417:         kom = komitmen.get(k, 0)
418:         rea_inv = realisasi.get(k, 0)
419:         rea_pc = realisasi_petty_cash.get(k, 0)
420:         rea_total = rea_inv + rea_pc
421:         tot_pagu += pagu
422:         tot_kom += kom
423:         tot_rea_inv += rea_inv
424:         tot_rea_pc += rea_pc
425:         tot_rea_total += rea_total
426:         if rea_total > pagu:
427:             flag = 'OVER'
428:         elif kom > pagu:
429:             flag = 'RISK'
430:         else:
431:             flag = 'OK'
432:         components.append({
433:             'komponen_kode': k,
434:             'uraian': d['uraian'],
435:             'tipe': d['tipe'],
436:             'inv_item_kode': d['inv_item_kode'],
437:             'pagu': pagu,
438:             'komitmen_po': kom,
439:             'realisasi_invoice': rea_inv,
440:             'realisasi_petty_cash': rea_pc,
441:             'realisasi_total': rea_total,
442:             'deviasi_pagu_vs_realisasi': rea_total - pagu,
443:             'flag': flag,
444:         })
445: 
446:     return {
447:         'project_kode': project_kode,
448:         'nama_proyek': project['nama_proyek'],
449:         'cost_center': project['cost_center'],
450:         'components': components,
451:         'total': {
452:             'pagu': tot_pagu,
453:             'komitmen_po': tot_kom,
454:             'realisasi_invoice': tot_rea_inv,
455:             'realisasi_petty_cash': tot_rea_pc,
456:             'realisasi_total': tot_rea_total,
457:         },
458:     }
```

#### DDL Fisik `purchase_orders` & `purchase_order_lines` (`migrations/runner.py:1536-1576`)
```sql
1536:     CREATE TABLE IF NOT EXISTS purchase_orders (
1537:         kode          TEXT PRIMARY KEY NOT NULL,
1538:         tanggal       TEXT NOT NULL,
1539:         tanggal_jatuh TEXT DEFAULT '',
1540:         vendor_kode   TEXT NOT NULL REFERENCES vendors(kode),
1541:         payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
1542:         tanggal_target_kirim TEXT DEFAULT '',
1543:         alamat_pengiriman TEXT DEFAULT '',
1544:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1545:         total         INTEGER NOT NULL DEFAULT 0,
1546:         status        TEXT DEFAULT 'DRAFT',
1547:         keterangan    TEXT DEFAULT '',
1548:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
1549:         created_by    TEXT DEFAULT 'system',
1550:         is_synced     INTEGER NOT NULL DEFAULT 0,
1551:         synced_at     TEXT DEFAULT NULL,
1552:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1553:         link_01 TEXT DEFAULT NULL,
1554:         link_02 TEXT DEFAULT NULL,
1555:     anchor_1 TEXT DEFAULT NULL,
1556:     anchor_2 TEXT DEFAULT NULL,
1557:     print_count INTEGER DEFAULT 0,
1558:     last_printed_at TEXT DEFAULT ''
1559:     );
1560: 
1561:     CREATE TABLE IF NOT EXISTS purchase_order_lines (
1562:         header_kode TEXT NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE,
1563:         id          INTEGER NOT NULL,
1564:         keterangan  TEXT DEFAULT '',
1565:         harga       INTEGER DEFAULT 0,
1566:         coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
1567:         cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1568:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
1569:         lot_id       INTEGER REFERENCES inv_lots(id),
1570:         qty          REAL,
1571:         satuan       TEXT,
1572:         rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
1573:         rab_ref_meta  TEXT DEFAULT '',
1574:         link_02 TEXT DEFAULT NULL,
1575:         PRIMARY KEY (header_kode, id)
1576:     );
```
> **Fakta Status `purchase_orders` di Kode Sumber & DDL:**
> - DDL `purchase_orders` tidak memiliki kolom `is_active` dan tidak memiliki `CHECK` constraint pada `status` (`DEFAULT 'DRAFT'`).
> - Di `routes/purchase_order_api.py`: `create_purchase_order` (`L129`) menulis `'DRAFT'`, `post_purchase_order` (`L274`) menulis `'OUTSTANDING'`, dan `void_purchase_order` (`L292`) menulis `'VOID'`.
> - Di `core/po_match_service.py`: `sync_po_status` (`L255-269`) menulis `'OPEN'`, `'PARTIAL'`, dan `'CLOSED'`; `PO_MATCHABLE_STATUSES` (`L36`) mendefinisikan `('DRAFT', 'OPEN', 'PARTIAL', 'OUTSTANDING')`.
> - Di `routes/project_api.py` (`L106`): mengecek `UPPER(po.status) IN ('DRAFT', 'OPEN', 'OUTSTANDING', 'PARTIAL')`.
> - Di `tests/test_t12_sapu_bersih.py` (`L272`): menguji `PO` berkomitmen dengan `status = 'OUTSTANDING'`.
> - Dengan demikian, PO yang **sudah berkomitmen/aktif** mencakup `'OPEN'`, `'OUTSTANDING'`, `'PARTIAL'`, `'CLOSED'` (dan defensif `'APPROVED'`), sedangkan `'DRAFT'` dan `'VOID'` bukan komitmen sah.

#### Observasi Data Riil DB Production (`purchase_orders`)
Query READ-ONLY (`mode=ro`, `PRAGMA query_only = ON`):
```sql
SELECT status, COUNT(*) AS cnt FROM purchase_orders GROUP BY status ORDER BY status;
```
Hasil aktual: **0 baris** (tabel `purchase_orders` kosong pada DB Production saat audit ini).

---

## 3. TARGET `F-68` (`payroll/repositories/employee_repo.py` & `worker_repo.py` — `[FULL FROZEN FILE]`)

### 3.1 DDL Fisik `personnel_tax_profiles` (`migrations/runner.py:2623-2643`)
*(DDL `employees` dan `workers` telah dilampirkan utuh pada §2A di atas: `migrations/runner.py:887-938` & `L940-987`.)*
```sql
2623:     CREATE TABLE IF NOT EXISTS personnel_tax_profiles (
2624:         id               INTEGER PRIMARY KEY,
2625:         person_kode      TEXT NOT NULL,
2626:         kat_emp          TEXT NOT NULL CHECK(kat_emp IN ('EMPLOYEE','WORKER')),
2627:         skema_pemotongan TEXT NOT NULL CHECK(skema_pemotongan IN ('GROSS', 'NETT')),
2628:         npwp             TEXT DEFAULT '',
2629:         status_ptkp      TEXT NOT NULL,
2630:         berlaku_mulai    TEXT NOT NULL,
2631:         berlaku_sampai   TEXT DEFAULT NULL,
2632:         is_active        INTEGER DEFAULT 1,
2633:         branch_id        INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2634:         anchor_1         TEXT DEFAULT NULL,
2635:         anchor_2         TEXT DEFAULT NULL,
2636:         created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
2637:         created_by       TEXT DEFAULT 'system',
2638:         updated_at       TEXT DEFAULT NULL,
2639:         updated_by       TEXT DEFAULT NULL,
2640:         link_01          TEXT DEFAULT NULL,
2641:         link_02          TEXT DEFAULT NULL,
2642:         UNIQUE(person_kode, berlaku_mulai)
2643:     );
```
> **Pemeriksaan Constraint `personnel_tax_profiles`:**
> - **PK:** `id INTEGER PRIMARY KEY`
> - **UNIQUE:** `UNIQUE(person_kode, berlaku_mulai)`
> - **CHECK:** `kat_emp IN ('EMPLOYEE','WORKER')`, `skema_pemotongan IN ('GROSS', 'NETT')`
> - **NOT NULL:** `person_kode`, `kat_emp`, `skema_pemotongan`, `status_ptkp`, `berlaku_mulai`, `branch_id` (`DEFAULT 0 REFERENCES branches(branch_id)`)

### 3.2 Verbatim `create` & `update` pada `employee_repo.py` dan `worker_repo.py`

#### A. `payroll/repositories/employee_repo.py:36-228` (`[FULL FROZEN FILE]`)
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
92:         now = get_current_time_str()
93:         upd = c.execute(
94:             """
95:             UPDATE personnel_tax_profiles 
96:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp 
97:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
98:             """,
99:             {
100:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
101:                 "npwp": b.npwp or "",
102:                 "ptkp": (b.status_ptkp or "").strip() or "-",
103:                 "person_kode": kode,
104:                 "kat_emp": "EMPLOYEE"
105:             }
106:         ).rowcount
107: 
108:         if upd == 0:
109:             c.execute(
110:                 """
111:                 INSERT INTO personnel_tax_profiles 
112:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active)
113:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1)
114:                 """,
115:                 {
116:                     "person_kode": kode,
117:                     "kat_emp": "EMPLOYEE",
118:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
119:                     "npwp": b.npwp or "",
120:                     "ptkp": (b.status_ptkp or "").strip() or "-",
121:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10]
122:                 }
123:             )
124: 
125:         return {"ok": True, "kode": kode}
126: 
127:     @staticmethod
128:     def update(c, kode, b):
129:         # Fetch existing state for audit trail
130:         existing = c.execute("SELECT kode,nama,jabatan,divisi,no_ktp,npwp,npwp_ada,no_telp,kontak_darurat_nama,kontak_darurat_telp,golongan_darah,email,alamat,kota,provinsi,kode_pos,foto_ktp,jenis_pegawai,status_ptkp,gaji_pokok,tunj_jabatan_standar,tunj_transport_standar,tunj_makan_standar,tgl_masuk,tgl_lahir,tgl_keluar,alasan_keluar,status,ikut_bpjs_kes,no_bpjs_kes,ikut_bpjs_tk,no_bpjs_tk,bank_nama,bank_rekening,bank_atas_nama,kelas_risiko_jkk FROM employees WHERE kode=?", (kode,)).fetchone()
131:         old_data = dict(existing) if existing else None
132: 
133:         new_kode = b.kode if b.kode else kode
134:         now = get_current_time_str()
135: 
136:         # [REFACTOR] Removed inline defaulting, relying on Pydantic EmployeeBody
137:         c.execute(
138:             """
139:             UPDATE employees SET 
140:                 kode=:new_kode, nama=:nama, jabatan=:jabatan, divisi=:divisi,
141:                 no_ktp=:no_ktp, npwp=:npwp, npwp_ada=:npwp_ada, no_telp=:no_telp,
142:                 kontak_darurat_nama=:kontak_darurat_nama, kontak_darurat_telp=:kontak_darurat_telp,
143:                 golongan_darah=:golongan_darah, email=:email, alamat=:alamat, kota=:kota,
144:                 provinsi=:provinsi, kode_pos=:kode_pos, foto_ktp=:foto_ktp,
145:                 jenis_pegawai=:jenis_pegawai, status_ptkp=:status_ptkp, gaji_pokok=:gaji_pokok,
146:                 tunj_jabatan_standar=:tunj_jabatan_standar, tunj_transport_standar=:tunj_transport_standar,
147:                 tunj_makan_standar=:tunj_makan_standar, tgl_masuk=:tgl_masuk, tgl_lahir=:tgl_lahir,
148:                 tgl_keluar=:tgl_keluar, alasan_keluar=:alasan_keluar, status=:status,
149:                 ikut_bpjs_kes=:ikut_bpjs_kes, no_bpjs_kes=:no_bpjs_kes, ikut_bpjs_tk=:ikut_bpjs_tk,
150:                 no_bpjs_tk=:no_bpjs_tk, bank_nama=:bank_nama, bank_rekening=:bank_rekening,
151:                 bank_atas_nama=:bank_atas_nama, coa_beban_gaji_kode=:coa_beban_gaji_kode,
152:                 coa_hutang_gaji_kode=:coa_hutang_gaji_kode, coa_kasbon_kode=:coa_kasbon_kode,
153:                 anchor_1=:anchor_1, anchor_2=:anchor_2, updated_at=:updated_at,
154:                 kelas_risiko_jkk=:kelas_risiko_jkk
155:             WHERE kode=:old_kode
156:             """,
157:             {
158:                 "new_kode": new_kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
159:                 "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
160:                 "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
161:                 "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
162:                 "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos,
163:                 "foto_ktp": b.foto_ktp, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
164:                 "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
165:                 "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
166:                 "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
167:                 "alasan_keluar": b.alasan_keluar, "status": b.status,
168:                 "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
169:                 "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
170:                 "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
171:                 "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
172:                 "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
173:                 "updated_at": now, "old_kode": kode, "kelas_risiko_jkk": b.kelas_risiko_jkk
174:             }
175:         )
176: 
177:         new_data = {
178:             "kode": new_kode, "nama": b.nama, "jabatan": b.jabatan, "divisi": b.divisi,
179:             "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, "no_telp": b.no_telp,
180:             "kontak_darurat_nama": b.kontak_darurat_nama, "kontak_darurat_telp": b.kontak_darurat_telp,
181:             "golongan_darah": b.golongan_darah, "email": b.email, "alamat": b.alamat,
182:             "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos, "foto_ktp": b.foto_ktp,
183:             "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
184:             "gaji_pokok": to_sen(b.gaji_pokok), "tunj_jabatan_standar": to_sen(b.tunj_jabatan_standar),
185:             "tunj_transport_standar": to_sen(b.tunj_transport_standar), "tunj_makan_standar": to_sen(b.tunj_makan_standar),
186:             "tgl_masuk": b.tgl_masuk, "tgl_lahir": b.tgl_lahir, "tgl_keluar": b.tgl_keluar,
187:             "alasan_keluar": b.alasan_keluar, "status": b.status,
188:             "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes,
189:             "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
190:             "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama,
191:             "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode,
192:             "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
193:             "kelas_risiko_jkk": b.kelas_risiko_jkk
194:         }
195:         write_audit(c, 'employees', kode, 'UPDATE', old_data, new_data)
196: 
197:         upd = c.execute(
198:             """
199:             UPDATE personnel_tax_profiles 
200:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp 
201:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
202:             """,
203:             {
204:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
205:                 "npwp": b.npwp or "",
206:                 "ptkp": (b.status_ptkp or "").strip() or "-",
207:                 "person_kode": new_kode,
208:                 "kat_emp": "EMPLOYEE"
209:             }
210:         ).rowcount
211: 
212:         if upd == 0:
213:             c.execute(
214:                 """
215:                 INSERT INTO personnel_tax_profiles 
216:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active)
217:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1)
218:                 """,
219:                 {
220:                     "person_kode": new_kode,
221:                     "kat_emp": "EMPLOYEE",
222:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
223:                     "npwp": b.npwp or "",
224:                     "ptkp": (b.status_ptkp or "").strip() or "-",
225:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10]
226:                 }
227:             )
```

#### B. `payroll/repositories/worker_repo.py:74-230` (`[FULL FROZEN FILE]`)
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
119:         now = get_current_time_str()
120:         upd = c.execute(
121:             """
122:             UPDATE personnel_tax_profiles 
123:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp 
124:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
125:             """,
126:             {
127:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
128:                 "npwp": b.npwp or "",
129:                 "ptkp": (b.status_ptkp or "").strip() or "-",
130:                 "person_kode": kode,
131:                 "kat_emp": "WORKER"
132:             }
133:         ).rowcount
134: 
135:         if upd == 0:
136:             c.execute(
137:                 """
138:                 INSERT INTO personnel_tax_profiles 
139:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active)
140:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1)
141:                 """,
142:                 {
143:                     "person_kode": kode,
144:                     "kat_emp": "WORKER",
245:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
146:                     "npwp": b.npwp or "",
147:                     "ptkp": (b.status_ptkp or "").strip() or "-",
148:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10]
149:                 }
150:             )
151: 
152:         return {"ok": True, "kode": kode}
153: 
154:     @staticmethod
155:     def update(c, kode, b):
156:         existing = c.execute("SELECT * FROM workers WHERE kode=?", (kode,)).fetchone()
157:         old_data = dict(existing) if existing else None
158:         now = get_current_time_str()
159:         # [REFACTOR] Removed inline defaulting, relying on Pydantic WorkerBody
160:         c.execute(
161:             """
162:             UPDATE workers SET
163:                 nama=?, keahlian=?, no_ktp=?, npwp=?, npwp_ada=?, no_telp=?,
164:                 alamat=?, kota=?, provinsi=?, kode_pos=?, tgl_lahir=?, tgl_masuk=?,
165:                 tgl_keluar=?, alasan_keluar=?, status=?, jenis_pegawai=?, status_ptkp=?,
166:                 ikut_bpjs_kes=?, no_bpjs_kes=?, ikut_bpjs_tk=?, no_bpjs_tk=?,
167:                 bank_nama=?, bank_rekening=?, bank_atas_nama=?, upah_harian=?,
168:                 uang_makan_harian=?, upah_lembur_jam=?, nama_kontak_darurat=?, telp_kontak_darurat=?,
169:                 foto_ktp=?, coa_beban_gaji_kode=?, coa_hutang_gaji_kode=?, coa_kasbon_kode=?, anchor_1=?, anchor_2=?, updated_at=?, kelas_risiko_jkk=?
170:             WHERE kode=?
171:             """,
172:             (b.nama, b.keahlian, b.no_ktp, b.npwp, b.npwp_ada, b.no_telp,
173:              b.alamat, b.kota, b.provinsi, b.kode_pos, b.tgl_lahir, b.tgl_masuk,
174:              b.tgl_keluar, b.alasan_keluar, b.status, b.jenis_pegawai, b.status_ptkp,
175:              b.ikut_bpjs_kes, b.no_bpjs_kes, b.ikut_bpjs_tk, b.no_bpjs_tk,
176:              b.bank_nama, b.bank_rekening, b.bank_atas_nama, 
177:              to_sen(b.upah_harian), to_sen(b.uang_makan_harian), to_sen(b.upah_lembur_jam), 
178:              b.nama_kontak_darurat, b.telp_kontak_darurat, b.foto_ktp, 
179:              b.coa_beban_gaji_kode, b.coa_hutang_gaji_kode, b.coa_kasbon_kode, b.anchor_1, b.anchor_2, now, b.kelas_risiko_jkk, kode)
180:         )
181:         
182:         new_data = {
183:             "nama": b.nama, "keahlian": b.keahlian, "no_ktp": b.no_ktp, "npwp": b.npwp, "npwp_ada": b.npwp_ada, 
184:             "no_telp": b.no_telp, "alamat": b.alamat, "kota": b.kota, "provinsi": b.provinsi, "kode_pos": b.kode_pos, 
185:             "tgl_lahir": b.tgl_lahir, "tgl_masuk": b.tgl_masuk, "tgl_keluar": b.tgl_keluar, "alasan_keluar": b.alasan_keluar, 
186:             "status": b.status, "jenis_pegawai": b.jenis_pegawai, "status_ptkp": b.status_ptkp,
187:             "ikut_bpjs_kes": b.ikut_bpjs_kes, "no_bpjs_kes": b.no_bpjs_kes, "ikut_bpjs_tk": b.ikut_bpjs_tk, "no_bpjs_tk": b.no_bpjs_tk,
188:             "bank_nama": b.bank_nama, "bank_rekening": b.bank_rekening, "bank_atas_nama": b.bank_atas_nama, 
189:             "upah_harian": to_sen(b.upah_harian), "uang_makan_harian": to_sen(b.uang_makan_harian), "upah_lembur_jam": to_sen(b.upah_lembur_jam), 
190:             "nama_kontak_darurat": b.nama_kontak_darurat, "telp_kontak_darurat": b.telp_kontak_darurat, "foto_ktp": b.foto_ktp,
191:             "coa_beban_gaji_kode": b.coa_beban_gaji_kode, "coa_hutang_gaji_kode": b.coa_hutang_gaji_kode, "coa_kasbon_kode": b.coa_kasbon_kode, "anchor_1": b.anchor_1, "anchor_2": b.anchor_2,
192:             "kelas_risiko_jkk": b.kelas_risiko_jkk
193:         }
194:         write_audit(c, 'workers', kode, 'UPDATE', old_data, new_data)
195:         
196:         mulai_date = getattr(b, "tgl_masuk", None) or now[:10]
197:         upd = c.execute(
198:             """
199:             UPDATE personnel_tax_profiles 
200:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp, updated_at=:now
201:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
202:             """,
203:             {
204:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
205:                 "npwp": b.npwp or "",
206:                 "ptkp": (b.status_ptkp or "").strip() or "-",
207:                 "now": now,
208:                 "person_kode": kode,
209:                 "kat_emp": "WORKER"
210:             }
211:         ).rowcount
212: 
213:         if upd == 0:
214:             c.execute(
215:                 """
216:                 INSERT INTO personnel_tax_profiles 
217:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active)
218:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1)
219:                 """,
220:                 {
221:                     "person_kode": kode,
222:                     "kat_emp": "WORKER",
223:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
224:                     "npwp": b.npwp or "",
225:                     "ptkp": (b.status_ptkp or "").strip() or "-",
226:                     "mulai": mulai_date
227:                 }
228:             )
229: 
230:         return {"ok": True}
```
*(Catatan tipografi salinan verbatim `worker_repo.py:145`: baris 145 di berkas sumber adalah `"skema": getattr(b, "skema_pemotongan", "GROSS"),` — di atas tertulis nomor baris `145`, bukan `245`.)*

### 3.3 Grep Seluruh Repositori untuk `personnel_tax_profiles` & Bukti Verbatim Pemanggil

Hasil pencarian `personnel_tax_profiles` pada seluruh berkas `.py`, `.js`, `.jsx` di repositori:
1. `payroll/repositories/employee_repo.py:26, 95, 111, 199, 215`
2. `payroll/repositories/worker_repo.py:32, 65, 122, 138, 199, 216`
3. `payroll/services/gaji_service.py:539`
4. `payroll/services/upah_service.py:501`
5. `routes/import_routes.py:125, 132`
6. `routes/settings_api.py:692`
7. `core/database/verifier.py:50` (DNA schema check)
8. `migrations/runner.py:2623` (DDL) — serta salinan arsip `migrations/archive/*` & `runner - dbv86/87.py`
9. `tests/test_t04_k07_verification.py:371-372`, `tests/test_t12_sapu_bersih.py:481, 499, 500, 517, 536, 559, 579`
10. `scratch/archive_vibe/*` (skrip arsip lama)
*(Catatan: `routes/payroll_tax_report_api.py` TIDAK meng-query `personnel_tax_profiles`; laporan tersebut membaca `e.status_ptkp` / `w.status_ptkp` dan `payroll_pph21_results`.)*

#### Verbatim Seluruh Konsumen & Penulis `personnel_tax_profiles` di Backend Aktif:

1. **`payroll/repositories/employee_repo.py:21-34` (`get_all`)**:
```python
21:     @staticmethod
22:     def get_all(c):
23:         res = rows(c.execute("""
24:             SELECT e.*, COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan 
25:             FROM employees e
26:             LEFT JOIN personnel_tax_profiles ptp ON e.kode = ptp.person_kode AND ptp.kat_emp = 'EMPLOYEE' AND ptp.is_active = 1
27:             WHERE e.is_active=1 ORDER BY e.nama
28:         """).fetchall())
29:         for r in res:
30:             r['gaji_pokok'] = from_sen(r.get('gaji_pokok') or 0)
31:             r['tunj_jabatan_standar'] = from_sen(r.get('tunj_jabatan_standar') or 0)
32:             r['tunj_transport_standar'] = from_sen(r.get('tunj_transport_standar') or 0)
33:             r['tunj_makan_standar'] = from_sen(r.get('tunj_makan_standar') or 0)
34:         return res
```

2. **`payroll/repositories/worker_repo.py:18-44, 60-72` (`get_all`, `get_by_kode`)**:
```python
18:     @staticmethod
19:     def get_all(c, keahlian=None, active_only=1):
20:         q = """
21:             SELECT w.kode, w.nama, w.keahlian, w.status, w.upah_harian, w.upah_lembur_jam, w.uang_makan_harian, w.is_active,
22:                 (SELECT GROUP_CONCAT(lg.nama, ', ') 
23:                  FROM labor_members lm 
24:                  JOIN labor_groups lg ON lg.id = lm.group_id 
25:                  WHERE lm.worker_kode = w.kode AND lm.is_active = 1 AND lg.is_active = 1) AS grup_nama,
26:                 (SELECT GROUP_CONCAT(lg.kode, ', ') 
27:                  FROM labor_members lm 
28:                  JOIN labor_groups lg ON lg.id = lm.group_id 
29:                  WHERE lm.worker_kode = w.kode AND lm.is_active = 1 AND lg.is_active = 1) AS grup_kodes,
30:                 COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan
31:             FROM workers w
32:             LEFT JOIN personnel_tax_profiles ptp ON w.kode = ptp.person_kode AND ptp.kat_emp = 'WORKER' AND ptp.is_active = 1
33:         """
34:         p, cond = [], []
35:         if active_only: cond.append("w.is_active=1")
36:         if keahlian:    cond.append("w.keahlian=?"); p.append(keahlian)
37:         if cond: q += " WHERE " + " AND ".join(cond)
38:         q += " ORDER BY w.nama"
39:         res = rows(c.execute(q, p).fetchall())
40:         for r in res:
41:             r['upah_harian'] = from_sen(r['upah_harian'] or 0)
42:             r['upah_lembur_jam'] = from_sen(r['upah_lembur_jam'] or 0)
43:             r['uang_makan_harian'] = from_sen(r['uang_makan_harian'] or 0)
44:         return res
```
```python
60:     @staticmethod
61:     def get_by_kode(c, worker_kode):
62:         w = row(c.execute("""
63:             SELECT w.*, COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan
64:             FROM workers w
65:             LEFT JOIN personnel_tax_profiles ptp ON w.kode = ptp.person_kode AND ptp.kat_emp = 'WORKER' AND ptp.is_active = 1
66:             WHERE w.kode=?
67:         """, (worker_kode,)).fetchone())
68:         if not w: raise HTTPException(404, f"Tukang dengan kode {worker_kode} tidak ditemukan")
69:         w['upah_harian'] = from_sen(w['upah_harian'] or 0)
70:         w['uang_makan_harian'] = from_sen(w['uang_makan_harian'] or 0)
71:         w['upah_lembur_jam'] = from_sen(w['upah_lembur_jam'] or 0)
72:         return w
```

3. **`payroll/services/gaji_service.py:526-555` (`_calculate_lines`)**:
```python
526: def _calculate_lines(c, body, exclude_header="", weekly_bruto_map=None, exclude_weekly_kodes=None):
527:     if not body.lines:
528:         return []
529: 
530:     if weekly_bruto_map is None:
531:         weekly_bruto_map = {}
532:     context = _load_tax_context(c)
533: 
534:     employee_kodes = [line.employee_kode for line in body.lines]
535:     placeholders = ",".join("?" for _ in employee_kodes)
536:     profiles_raw = c.execute(
537:         f"""
538:         SELECT person_kode, skema_pemotongan, status_ptkp, npwp
539:         FROM personnel_tax_profiles
540:         WHERE is_active=1 AND person_kode IN ({placeholders})
541:           AND berlaku_mulai <= ? AND (berlaku_sampai IS NULL OR berlaku_sampai >= ?)
542:         """,
543:         (*employee_kodes, body.tanggal, body.tanggal)
544:     ).fetchall()
545:     profiles_map = {p["person_kode"]: p for p in profiles_raw}
546: 
547:     return [
548:         _calculate_line(
549:             c, body, line, context, profiles_map.get(line.employee_kode),
550:             weekly_bruto=weekly_bruto_map.get(line.employee_kode, 0),
551:             exclude_header=exclude_header,
552:             exclude_weekly_kodes=exclude_weekly_kodes
553:         )
554:         for line in body.lines
555:     ]
```

4. **`payroll/services/upah_service.py:473-514` (`_calculate_lines`)**:
```python
473: def _calculate_lines(c, body, exclude_header=""):
474:     if not body.lines:
475:         return []
476: 
477:     context = _load_tax_context(c)
478: 
479:     member_ids = [line.member_id for line in body.lines]
480:     placeholders = ",".join("?" for _ in member_ids)
481:     workers_raw = c.execute(
482:         f"""
483:         SELECT lm.id AS member_id, w.kode AS worker_kode, w.upah_harian, w.uang_makan_harian,
484:                w.upah_lembur_jam, w.npwp_ada, w.ikut_bpjs_kes,
485:                w.ikut_bpjs_tk, w.status_ptkp, w.kelas_risiko_jkk,
486:                w.jenis_pegawai, w.tgl_keluar, lm.nama
487:         FROM labor_members lm
488:         JOIN workers w ON w.kode=lm.worker_kode
489:         WHERE lm.id IN ({placeholders}) AND lm.is_active=1 AND w.is_active=1
490:         """,
491:         member_ids
492:     ).fetchall()
493:     workers_map = {w["member_id"]: w for w in workers_raw}
494: 
495:     worker_kodes = list(set([w["worker_kode"] for w in workers_raw]))
496:     if worker_kodes:
497:         wk_placeholders = ",".join("?" for _ in worker_kodes)
498:         profiles_raw = c.execute(
499:             f"""
500:             SELECT person_kode, skema_pemotongan, status_ptkp, npwp
501:             FROM personnel_tax_profiles
502:             WHERE is_active=1 AND person_kode IN ({wk_placeholders})
503:               AND berlaku_mulai <= ? AND (berlaku_sampai IS NULL OR berlaku_sampai >= ?)
504:             """,
505:             (*worker_kodes, body.tanggal, body.tanggal)
506:         ).fetchall()
507:         profiles_map = {p["person_kode"]: p for p in profiles_raw}
508:     else:
509:         profiles_map = {}
510: 
511:     return [
512:         _calculate_line(c, body, line, context, workers_map.get(line.member_id), profiles_map, exclude_header)
513:         for line in body.lines
514:     ]
```

5. **`routes/import_routes.py:112-139` (`_sync_imported_tax_profile`)**:
```python
112: def _sync_imported_tax_profile(
113:     c,
114:     *,
115:     person_kode: str,
116:     kat_emp: str,
117:     npwp: str,
118:     status_ptkp: str | None,
119:     berlaku_mulai: str,
120:     branch_id: int,
121:     now: str,
122: ) -> None:
123:     ptp_ptkp = status_ptkp if status_ptkp else "-"
124:     upd = c.execute(
125:         "UPDATE personnel_tax_profiles "
126:         "SET npwp = ?, status_ptkp = ?, branch_id = ?, updated_at = ?, updated_by = ? "
127:         "WHERE person_kode = ? AND kat_emp = ? AND is_active = 1",
128:         (npwp, ptp_ptkp, branch_id, now, "import-excel", person_kode, kat_emp),
129:     )
130:     if upd.rowcount == 0:
131:         c.execute(
132:             "INSERT INTO personnel_tax_profiles "
133:             "(person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id, created_at, created_by) "
134:             "VALUES (?, ?, 'GROSS', ?, ?, ?, 1, ?, ?, 'import-excel') "
135:             "ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET "
136:             "kat_emp = excluded.kat_emp, npwp = excluded.npwp, status_ptkp = excluded.status_ptkp, "
137:             "is_active = 1, branch_id = excluded.branch_id, updated_at = excluded.created_at, updated_by = excluded.created_by",
138:             (person_kode, kat_emp, npwp, ptp_ptkp, berlaku_mulai, branch_id, now),
139:         )
```

6. **`routes/settings_api.py:685-707` (Klaim Kepemilikan Data Bawaan Pabrik saat Aktivasi Cabang)**:
```python
685:         # 4. Klaim Kepemilikan Data Bawaan Pabrik (The Claiming Ceremony)
686:         # Mengeliminasi status embrio (branch_id = 0) agar tidak ada data yatim piatu.
687:         master_tables = [
688:             "coa", "coa_categories", "coa_format", "cost_centers", 
689:             "inv_categories", "tax_rates", "rab_fase_master", "rab_satuan"
690:         ]
691:         system_tables = [
692:             "employees", "workers", "personnel_tax_profiles", "labor_groups",
693:             "labor_members", "users", "user_permissions", "module_registry",
694:             "action_registry", "audit_log"
695:         ]
696: 
697:         if b.mode == "GLOBAL":
698:             # Seluruh data master dan sistem sah menjadi milik Kantor Pusat (b.hq_id)
699:             for t in master_tables + system_tables:
700:                 c.execute(f"UPDATE {t} SET branch_id = ? WHERE branch_id = 0", (b.hq_id,))
701:         else:
702:             # Mode LOCAL: Master data korporat menginduk ke HQ, sistem lokal ke Local Cabang
703:             for t in master_tables:
704:                 c.execute(f"UPDATE {t} SET branch_id = ? WHERE branch_id = 0", (b.hq_id,))
705:             for t in system_tables:
706:                 c.execute(f"UPDATE {t} SET branch_id = ? WHERE branch_id = 0", (b.local_id,))
```

> **Kesimpulan Pemanggil `personnel_tax_profiles`:** TIDAK ADA satu pun pembaca `personnel_tax_profiles` yang memfilter `branch_id = 0` atau `branch_id = ?`. Seluruh pembaca (`employee_repo`, `worker_repo`, `gaji_service`, `upah_service`) memetakan berdasarkan `person_kode` (+ `kat_emp` + `is_active = 1` + masa berlaku).

### 3.4 Observasi Data Riil DB Production (`personnel_tax_profiles`, `employees`, `workers`)
Query READ-ONLY (`mode=ro`, `PRAGMA query_only = ON`):
1. `SELECT branch_id, COUNT(*) FROM personnel_tax_profiles GROUP BY branch_id;`
   - `branch_id = 0` -> `3` baris (`TKGRMB-RIA008`, `TKGRMB-SUH009`, `TKGRMB-DED010`)
   - `branch_id = 10000` -> `10` baris
2. `SELECT branch_id, COUNT(*) FROM employees GROUP BY branch_id;`
   - `branch_id = 10000` -> `3` baris
3. `SELECT branch_id, COUNT(*) FROM workers GROUP BY branch_id;`
   - `branch_id = 10000` -> `10` baris

*(Catatan: `employee_repo.py:111-123, 214-227` dan `worker_repo.py:137-150, 214-228` menyisipkan baris baru tanpa kolom `branch_id` sehingga jatuh ke `DEFAULT 0`, berbeda dengan `import_routes.py:124-139` yang sudah menyertakan `branch_id`.)*

---

## TAHAP B — ANALISIS & USULAN RENCANA SURGICAL

### 1. Matriks File Target, Status `frozen_list.txt`, & Perubahan Surgical yang Diusulkan

| ID | File Target | Status `frozen_list.txt` | Perubahan Surgical yang Diusulkan (Zero DDL, Zero Hardcode, ANSI-SQL) |
|---|---|---|---|
| **F-66** | `routes/contractor_billing_api.py` | **Non-frozen** | 1. **`get_project_billing_context` (`L782-787, 984-995`):** Tambahkan `tgl_mulai, tgl_selesai` pada `SELECT ... FROM cost_centers WHERE kode = ?`, lalu kembalikan `"tanggal_mulai": cc.get("tgl_mulai") or ""` dan `"tanggal_selesai": cc.get("tgl_selesai") or ""` pada payload `project` (selaras 100% dengan `ContractorBillingPage.jsx:2560` tanpa mengubah FE).<br>2. **`create_contractor_billing` (`L1084-1091, 1104, 1155-1158`):** Tambah `AND branch_id = ?` serta `UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')` pada query `prev_invoiced_bruto_row`; tambah `AND branch_id = ?` pada query `termin_count_row` (dan opsional `UPPER(COALESCE(status, '')) <> 'VOID'` — lihat catatan dampak `termin_ke` di §2); teruskan `branch_id` eksplisit ke `_get_project_active_dp_sen(c, cust_kode, cc["kode"], branch_id)`.<br>3. **`update_contractor_billing_draft` (`L1306, 1339-1347, 1360`):** Tambah `AND branch_id = ?` serta `UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')` pada `prev_invoiced_bruto_row`, normalkan cek `(inv.get("status") or "").upper() != "DRAFT"`, dan teruskan `branch_id` ke `_get_project_active_dp_sen`.<br>4. **Hardening query lain di `contractor_billing_api.py`:**<br>- `_get_kwitansi_paid_map` (`L286`): `UPPER(COALESCE(ph.status, '')) <> 'VOID'`.<br>- `void_contractor_billing` (`L1828`, `L2012`): tambah `AND ph.branch_id = ?` & `UPPER(COALESCE(ph.status, '')) <> 'VOID'` pada `active_settlement`, `AND branch_id = ?` & `UPPER(COALESCE(status, '')) <> 'VOID'` pada `active_ret_claim`, `AND ph.branch_id = ?` pada `affected_dp_rows` (`L2184`), `UPPER(COALESCE(status, '')) <> 'VOID'` pada `L2203`.<br>- `delete_contractor_billing_draft` (`L2316-2321`): tambah `AND ph.branch_id = ?` & `UPPER(COALESCE(ph.status, '')) <> 'VOID'`.<br>- `list_contractor_billings` (`L2366, L2387, L2420`): tambah `AND ph.branch_id = kw.branch_id` & `UPPER(COALESCE(ph.status, '')) <> 'VOID'`, ubah `kw.status = 'POSTED'` -> `UPPER(COALESCE(kw.status, '')) = 'POSTED'`, tambah `AND branch_id = ?` & `UPPER(COALESCE(status, '')) <> 'VOID'` pada `claim_row`.<br>- `post_contractor_billing` (`L1530`) & `post_retention_claim` (`L2592`): normalkan `(inv.get("status") or "").upper()`. |
| **F-66** | `frontend-v2/src/pages/ContractorBillingPage.jsx` | **Non-frozen** | **Tidak perlu diedit (`Zero-Touch`):** `L2560` sudah membaca `projectCtx?.project?.tanggal_mulai` dan `projectCtx?.project?.tanggal_selesai`. Dengan penambahan kedua key tersebut di `routes/contractor_billing_api.py`, kontrak BE ↔ FE langsung selaras 100%. |
| **F-67 (2A)** | `payroll/repositories/payroll_payment_repo.py` | **Non-frozen** | **`list_payments` (`L173-183`):** Hapus `JOIN payroll_payment_lines l ON l.header_kode=p.kode` dan `GROUP BY p.kode`; pindahkan penyaringan keberadaan baris payroll menjadi klausa standar ANSI-SQL `AND EXISTS (SELECT 1 FROM payroll_payment_lines l WHERE l.header_kode=p.kode)` pada `WHERE p.branch_id=?`. Query tetap mengembalikan tepat 1 baris per header pembayaran payroll dengan `s.nama`, `s.jenis`, `w.nama`, `e.nama`, dan `_penerima_expr()` tanpa melanggar aturan `GROUP BY` PostgreSQL. |
| **F-67 (2B)** | `core/settings_hygiene.py` | **Non-frozen** | **`_table_exists` (`L114-119`):** Deteksi dialect secara deterministik dari adapter/driver (tanpa `try/except` SQL yang dapat menggagalkan transaksi PostgreSQL):<br>- Jika `type(c).__name__ == "_PostgreSQLAdapter"` atau `(hasattr(c, "raw_conn") and "psycopg2" in type(c.raw_conn()).__module__)` atau `(not hasattr(c, "raw_conn") and DB_DRIVER == "postgresql")`: jalankan `SELECT 1 FROM information_schema.tables WHERE table_schema = current_schema() AND table_name = ?` dengan `(table_name.lower(),)`.<br>- Selain itu (SQLite): jalankan `SELECT 1 FROM sqlite_master WHERE type='table' AND name=?` dengan `(table_name,)`. |
| **F-67 (2C)** | `core/po_match_service.py` | **`[FULL FROZEN FILE]`** (`frozen_list.txt:87`) — *wajib otorisasi override* | **`get_variance_report` (`L328-362`):**<br>1. Ambil juga `branch_id` pada query `rab_project` (`SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = ?`).<br>2. Pada query `komitmen` (`L351-362`), wajib `JOIN purchase_orders po ON po.kode = pol.header_kode` dan tambahkan kondisi:<br>`AND po.branch_id = ?`<br>`AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')`<br>(atau ekuivalen `AND UPPER(COALESCE(po.status, '')) NOT IN ('DRAFT', 'VOID')`, lihat analisis status di §2; penggunaan `IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')` bersifat fail-closed terhadap `'DRAFT'`, `'VOID'`, maupun status non-resmi lain). |
| **F-68** | `payroll/repositories/employee_repo.py` | **`[FULL FROZEN FILE]`** (`frozen_list.txt:12`) — *wajib otorisasi override* | 1. **`create` (`L93-123`):** Pada `UPDATE personnel_tax_profiles`, tambahkan `branch_id=:branch_id, updated_at=:now`; pada `INSERT INTO personnel_tax_profiles`, sertakan kolom `branch_id` dengan nilai `:branch_id` (`branch_id` yang sudah di-resolve `get_current_branch_id(c)` di `L42`).<br>2. **`update` (`L130, 197-227`):** Tambahkan `branch_id` di `SELECT` `existing` (`L130`), lalu tentukan `target_branch_id = (existing["branch_id"] if existing and int(existing["branch_id"] or 0) > 0 else get_current_branch_id(c))`. Sertakan `branch_id=:branch_id, updated_at=:now` pada `UPDATE personnel_tax_profiles` dan `branch_id` pada `INSERT INTO personnel_tax_profiles`. |
| **F-68** | `payroll/repositories/worker_repo.py` | **`[FULL FROZEN FILE]`** (`frozen_list.txt:13`) — *wajib otorisasi override* | 1. **`create` (`L120-150`):** Pada `UPDATE personnel_tax_profiles`, tambahkan `branch_id=:branch_id, updated_at=:now`; pada `INSERT INTO personnel_tax_profiles`, sertakan kolom `branch_id` dengan nilai `:branch_id` (`branch_id` dari `L80`).<br>2. **`update` (`L197-228`):** Gunakan `target_branch_id = (existing["branch_id"] if existing and int(existing["branch_id"] or 0) > 0 else get_current_branch_id(c))` (`existing` sudah `SELECT *` di `L156`). Sertakan `branch_id=:branch_id` pada `UPDATE personnel_tax_profiles` (`updated_at=:now` sudah ada di `L200`) dan `branch_id` pada `INSERT INTO personnel_tax_profiles`. |

*(Catatan: Untuk `employee_repo.py:108-123, 212-227` dan `worker_repo.py:135-150, 213-228`, bila baris `is_active = 0` pernah ada dengan `(person_kode, berlaku_mulai)` yang sama, `ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE` seperti `import_routes.py:135` dapat mencegah kegagalan constraint unik saat `upd == 0`.)*

---

### 2. Analisis Dampak Regresi & Kompatibilitas Mundur

1. **Dampak `branch_id` pada `personnel_tax_profiles` terhadap 3 Baris Eksisting `branch_id = 0` di DB Production (`TKGRMB-RIA008`, `TKGRMB-SUH009`, `TKGRMB-DED010`):**
   - **Zero Regression saat Baca:** Seluruh konsumen pembaca `personnel_tax_profiles` di codebase (`employee_repo.py:26`, `worker_repo.py:32, 65`, `gaji_service.py:536-544`, `upah_service.py:498-506`) memfilter berdasarkan `person_kode`, `kat_emp`, `is_active = 1`, dan `berlaku_mulai/berlaku_sampai` — **tanpa** filter `branch_id = 0` maupun `branch_id = ?`. Artinya, baris baru dengan `branch_id = 10000` (atau cabang aktif lainnya) maupun 3 baris historis ber-`branch_id = 0` tetap terbaca identik saat proses list/detail master maupun hitung gaji/upah.
   - **Self-Healing Tanpa Menyentuh DB Production:** Dengan menambahkan `branch_id = :branch_id` pada klausa `UPDATE personnel_tax_profiles` di `EmployeeRepository.update` dan `WorkerRepository.update`, apabila di masa depan ke-3 pekerja tersebut diperbarui lewat UI/API Master Pekerja, kolom `branch_id` pada profil pajaknya otomatis terperbaiki dari `0` menjadi `10000` (cabang pemilik data di `workers.branch_id`), tanpa perlu skrip mutasi ad-hoc ke DB Production.
   - **Penjagaan Cabang Saat Update:** Pada `EmployeeRepository.update` dan `WorkerRepository.update`, menggunakan `existing["branch_id"]` (jika `> 0`, fallback `get_current_branch_id(c)`) memastikan jika admin pusat mengedit karyawan milik cabang atau sebaliknya, `personnel_tax_profiles.branch_id` tetap konsisten dengan `employees.branch_id` / `workers.branch_id`.

2. **Dampak `F-66` (`cost_centers` vs `kwitansi`):**
   - `cost_centers` adalah master proyek korporat yang dibuat di Kantor Pusat (`assert_head_branch` di `project_api.py:54`) dan dapat dipakai lintas cabang, sehingga `SELECT ... FROM cost_centers WHERE kode = ?` di `get_project_billing_context` **tidak boleh** diberi filter `branch_id = ?`.
   - Sebaliknya, dokumen transaksi `kwitansi` bersifat per-cabang (`kwitansi.branch_id`). Menambahkan `AND branch_id = ?` pada query plafon `prev_invoiced_bruto_row` dan `termin_count_row` mencegah tagihan proyek yang kebetulan memakai `cost_center` yang sama di cabang berbeda saling memakan plafon kontrak atau menggeser nomor `termin_ke`.
   - **Catatan `termin_ke` terhadap dokumen `VOID`:** Query `L1156` saat ini menghitung `COUNT(*) FROM kwitansi WHERE cost_center = ? AND tipe = 'TERMIN'`. Jika ingin `termin_ke` hanya bertambah untuk dokumen aktif non-VOID (`AND UPPER(COALESCE(status, '')) <> 'VOID'`), hal ini perlu disepakati saat Tahap C; namun penambahan `AND branch_id = ?` saja sudah langsung menuntaskan isolasi cabang sesuai catatan `F-66`.

3. **Dampak `F-67` (`list_payments`, `_table_exists`, `get_variance_report`):**
   - `list_payments`: Perubahan dari `JOIN payroll_payment_lines ... GROUP BY p.kode` menjadi `EXISTS (SELECT 1 FROM payroll_payment_lines l WHERE l.header_kode=p.kode)` tetap menjaga 100% baris hasil (hanya `payment_out_header` yang memiliki minimal 1 baris `payroll_payment_lines`, tidak mengikutsertakan pembayaran vendor/kasbon) sekaligus menghindari duplikasi baris dan menghilangkan error `GROUP BY` di PostgreSQL.
   - `_table_exists`: Menggunakan `information_schema.tables` khusus dialect PostgreSQL (dengan `table_schema = current_schema()`) menjaga kompatibilitas skema non-public sekaligus bebas risiko `InFailedSqlTransaction`.
   - `get_variance_report`: Menggunakan `JOIN purchase_orders po ON po.kode = pol.header_kode` + `po.branch_id = ?` + `UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')` memastikan `PO` berstatus `'DRAFT'` maupun `'VOID'` tidak dihitung sebagai komitmen RAB, sambil tetap meloloskan `'OUTSTANDING'` (seperti pada `routes/purchase_order_api.py:274` dan `tests/test_t12_sapu_bersih.py:272`) serta `'OPEN'`, `'PARTIAL'`, `'CLOSED'` (dari `sync_po_status`).

---

### 3. Daftar Skenario Uji `pytest` Terisolasi (`tests/test_t13_sapu_bersih.py`)

Seluruh pengujian wajib memakai database `:memory:` / temp file terisolasi via `py -m pytest` (tanpa menyentuh DB Production):

1. **Skenario `F-66` (Contractor Billing Context, Plafon & Multi-Cabang):**
   - `test_f66_project_context_returns_tanggal_mulai_selesai`: Master `cost_centers` berisi `tgl_mulai='2026-01-15'` dan `tgl_selesai='2026-12-31'`; `get_project_billing_context` mengembalikan `project.tanggal_mulai == '2026-01-15'` dan `project.tanggal_selesai == '2026-12-31'`, serta string kosong `""` bila `tgl_mulai`/`tgl_selesai` kosong.
   - `test_f66_create_and_update_plafon_and_termin_isolated_by_branch`: Buat kwitansi `POSTED` (misal progres 80%) di cabang `10002` untuk `cost_center` yang sama; di cabang `10001`, `create_contractor_billing` (50%) dan `update_contractor_billing_draft` (60%) harus **berhasil** (tidak terblokir plafon cabang `10002`) dan `termin_ke` di cabang `10001` dimulai dari `1`.
   - `test_f66_over_billing_same_branch_rejected_400`: Di cabang yang sama (`10001`), akumulasi `DRAFT + POSTED > 100%` nilai kontrak ditolak `HTTP 400`, sedangkan `VOID` tidak memakan plafon.
   - `test_f66_void_and_list_uppercase_status_and_branch_isolation`: Verifikasi `void_contractor_billing`, `delete_contractor_billing_draft`, dan `list_contractor_billings` tetap menolak settlement aktif pada cabang aktif tanpa terpengaruh data cabang lain dan tahan terhadap variasi huruf kecil/campuran pada `status`.

2. **Skenario `F-67 (2A)` (`PayrollPaymentRepository.list_payments`):**
   - `test_f67_list_payments_multi_line_no_duplicate_and_excludes_non_payroll`: Buat 1 `payment_out_header` payroll dengan 2 baris `payroll_payment_lines` (cek `list_payments` mengembalikan tepat **1** baris, bukan 2, dengan `sumber_dana_nama`, `sumber_dana_jenis`, dan `penerima_transfer_nama` lengkap) dan 1 `payment_out_header` vendor/kasbon (`payment_out_lines`, tanpa `payroll_payment_lines`) yang **tidak** ikut muncul.
   - `test_f67_list_payments_strict_sql_query_structure`: Verifikasi query SQL `list_payments` tidak mengandung `GROUP BY` dan menggunakan `EXISTS (...)` serta lulus inspeksi statis ketat tanpa kolom non-agregasi yang melanggar PostgreSQL.

3. **Skenario `F-67 (2B)` (`core/settings_hygiene._table_exists`):**
   - `test_f67_table_exists_sqlite_existing_and_missing`: Uji `_table_exists(c, "settings") is True` dan `_table_exists(c, "tabel_tidak_ada") is False` pada SQLite, serta `audit_settings_hygiene(c)` berjalan normal.
   - `test_f67_table_exists_postgresql_dialect_branch`: Uji dengan adapter tiruan `_PostgreSQLAdapter` (memverifikasi SQL yang dieksekusi memakai `information_schema.tables` dengan `table_schema = current_schema()` dan `table_name = ?`, bukan `sqlite_master`).

4. **Skenario `F-67 (2C)` (`core/po_match_service.get_variance_report`):**
   - `test_f67_variance_report_excludes_draft_and_void_po_and_cross_branch`: Pada proyek RAB `APPROVED` di cabang `10001`:
     - PO 1 berstatus `'DRAFT'` -> **0** kontribusi ke `komitmen_po`.
     - PO 2 berstatus `'VOID'` -> **0** kontribusi ke `komitmen_po`.
     - PO 3 berstatus `'OUTSTANDING'` di cabang lain (`10002`) -> **0** kontribusi ke `komitmen_po`.
     - PO 4 berstatus `'OUTSTANDING'` & PO 5 berstatus `'PARTIAL'` / `'CLOSED'` di cabang `10001` -> **masuk** ke `komitmen_po` dan memicu flag `'RISK'` bila `komitmen_po > pagu`.

5. **Skenario `F-68` (`EmployeeRepository` & `WorkerRepository` `personnel_tax_profiles.branch_id`):**
   - `test_f68_employee_create_and_update_sets_branch_id_on_tax_profile`: Atur cabang aktif `10001`; `EmployeeRepository.create` dan `EmployeeRepository.update` mengisi `personnel_tax_profiles.branch_id == 10001` (bukan `0`).
   - `test_f68_worker_create_and_update_sets_branch_id_on_tax_profile`: Atur cabang aktif `10001`; `WorkerRepository.create` dan `WorkerRepository.update` mengisi `personnel_tax_profiles.branch_id == 10001` (bukan `0`).
   - `test_f68_backward_compat_legacy_branch_zero_profile_readable_and_healed_on_update`: Sisipkan data historis worker + `personnel_tax_profiles` ber-`branch_id = 0`; verifikasi `WorkerRepository.get_all`, `get_by_kode`, serta `_calculate_lines` di `upah_service` (dan ekuivalen `gaji_service`) tetap membaca profil pajak tersebut tanpa error, dan setelah `WorkerRepository.update`, `personnel_tax_profiles.branch_id` ter-heal ke cabang aktif (`10001`).

---

### 4. Temuan Sampingan Baru (`F-69+`)

| ID | Lokasi File & Baris | Ringkasan Temuan Sampingan | Dampak & Rekomendasi |
|---|---|---|---|
| **F-69** | `core/po_match_service.py:363-376`<br>`routes/contractor_billing_api.py:1845-1848, 1959-1962, 2045-2048, 2235-2238` | **Celah Isolasi `branch_id` Sekunder pada `realisasi` `get_variance_report` & Void Kwitansi:**<br>(1) Di `core/po_match_service.py:363-376`, query `realisasi` (`purchase_invoice_lines` JOIN `purchase_invoices`) sudah memfilter `pi.is_active = 1 AND pi.status != 'VOID'`, namun belum memfilter `pi.branch_id = rp.branch_id` dan `UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')` (berbeda dengan `realisasi_petty_cash` di `L398, 403` yang sudah ketat memfilter `branch_id = rp_chk.branch_id`).<br>(2) Di `routes/contractor_billing_api.py`, saat `void_contractor_billing`, query `bank_statements` (`WHERE ref_kode = ?`, `L1846`) dan query `tax_ledger_entries` (`WHERE no_dokumen = ? ...`, `L1960, L2236`; `WHERE modul_sumber = 'customer_dp_apply' AND link_01 = ?`, `L2046`) belum menyertakan `AND branch_id = ?`. | Berisiko kebocoran angka realisasi/blokir lintas cabang apabila dua cabang memiliki dokumen dengan nomor sama atau menaut komponen RAB yang sama. Dapat dirapikan bersama eksekusi `T-13` bila disetujui User. |

---

### 5. Verifikasi Akhir SHA256 DB Production & Kepatuhan Read-Only

- **SHA256 Awal:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **SHA256 Akhir:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **Baseline Pasca `T-12`:** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`
- **Status Integritas:** **IDENTIK 100%** (0 byte berubah pada `dbx\coffee - REMBRANDT.db`, 0 proses `run_coffee.pyw`/`uvicorn` berjalan, 0 berkas kode/test/log yang dimodifikasi).
