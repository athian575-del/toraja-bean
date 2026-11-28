# OBSERVASI READ-ONLY TAHAP 0 — TITIK 2 (BLAST RADIUS `kwitansi` & `nominal_tagihan_sen = 0`)

- **Tanggal Observasi:** 2026-11-23
- **Konteks Sistem:** `coffeecoGL` (`RC29-v9` / `DBV-87`) — Persiapan Perbaikan Bertahap Modul Kwitansi & Termin Kontraktor
- **Mode:** Strict Read-Only
- **Seri Laporan:** File 2 dari 6 (`261123_01` s/d `261123_06`)

---

## [TITIK 2A] BLAST RADIUS `kwitansi` & `nominal_tagihan_sen` (HASIL GREP LENGKAP)

*(Kecualikan `tests/`, `*.md`, `seed*`, `docs/`, `AUDIT/`, `graphify-out/`, backup/archive.)*

```text
=== [2A] GREP kwitansi / nominal_tagihan_sen (EXCLUDE graphify-out) ===
./core/commercial_tax_settlement_service.py:203:                 if meta.get("kwitansi_kode"):
./core/commercial_tax_settlement_service.py:204:                     kw_docs.add(str(meta["kwitansi_kode"]).strip())
./core/commercial_tax_settlement_service.py:212:     kw_dates = _fetch_doc_dates(c, "kwitansi", kw_docs, branch_id)
./core/commercial_tax_settlement_service.py:241:                     or kw_dates.get(str(meta.get("kwitansi_kode") or "").strip(), "")
./core/db_adapter.py:97:             "kwitansi": {"kode", "tipe", "dp_mode", "tax_jenis_kode", "status", "branch_id"},
./core/journal_service.py:684:     [CONTRACTOR BILLING NETTO AMORTIZATION]: Untuk kwitansi termin kontraktor (anchor_1='KWITANSI_TERMIN'),
./core/database/verifier.py:60:         "kwitansi": ["kode", "tanggal", "cost_center", "customer_kode", "tipe", "dp_mode", "tax_jenis_kode", "nominal_tagihan_sen", "nominal_cair_sen", "status", "ref_bank_index", "branch_id"], # DBV-87
./core/database/verifier.py:63:         "vendor_contract_billings": ["kode", "tanggal", "vendor_contract_kode", "vendor_kode", "cost_center", "tipe", "dp_mode", "tax_jenis_kode", "nominal_tagihan_sen", "nominal_cair_sen", "status", "ref_bank_index", "branch_id"], # DBV-87
./frontend-v2/src/api/contractor_billing.js:35:   downloadFile(`/sales/contractor-billings/${encodeURIComponent(kode)}/receipt-preview`, `kwitansi-${kode}.pdf`);
./frontend-v2/src/api/customer_dp.js:30:   downloadFile(`/sales/down-payments/${encodeURIComponent(kode)}/receipt-preview`, `kwitansi-${kode}.pdf`);
./frontend-v2/src/api/customer_dp.js:33:   postDownloadFile(`/sales/down-payments/${encodeURIComponent(kode)}/receipt-print`, `kwitansi-${kode}.pdf`);
./frontend-v2/src/components/SalesReceiptPreviewModal.jsx:93:           Pilih dokumen penerimaan untuk melihat pratinjau kwitansi.
./frontend-v2/src/components/settings/NumberingSettingsTab.jsx:169:       ['PJ', 'customer', 'customer_dp', 'kwitansi'].includes(entity_name)
./frontend-v2/src/pages/ContractorBillingPage.jsx:175:       toast(err?.message || 'Gagal memuat riwayat kwitansi termin', 'error');
./frontend-v2/src/pages/ContractorBillingPage.jsx:652:     toast(`Menampilkan riwayat kwitansi termin resmi (Sah di GL) untuk proyek ${selectedProjectKode}`, 'info');
./frontend-v2/src/pages/ContractorBillingPage.jsx:894:       toast(err?.message || 'Gagal mengesahkan kwitansi ke Buku Besar.', 'error');
./frontend-v2/src/pages/ContractorBillingPage.jsx:946:       toast(err?.message || 'Gagal membatalkan kwitansi termin.', 'error');
./frontend-v2/src/pages/ContractorBillingPage.jsx:1000:     setRetentionKeterangan(`Pencairan saldo retensi masa pemeliharaan atas kwitansi ${item.kode}`);
./frontend-v2/src/pages/ContractorBillingPage.jsx:1320:                             Nomor dan tanggal BAP menjadi rujukan legal Berita Acara saat kwitansi disahkan menjadi piutang resmi di Buku Besar (GL).
./frontend-v2/src/pages/ContractorBillingPage.jsx:1407:                           title="Klik untuk membuka riwayat kwitansi termin yang telah disahkan ke Buku Besar (GL)"
./frontend-v2/src/pages/ContractorBillingPage.jsx:1978:                             <strong>Perhatian Kepatuhan Pajak (PKP Aktif):</strong> Perusahaan berstatus PKP aktif pada tanggal kwitansi ini, namun PPN tidak dikenakan. Pastikan termin ini memang transaksi Non-PKP / dibebaskan PPN sesuai ketentuan UU PPN.
./frontend-v2/src/pages/ContractorBillingPage.jsx:2547:                                       onClick={() => navigate(`/sales/payments?kwitansi=${encodeURIComponent(item.kode)}`)}
./frontend-v2/src/pages/ContractorBillingPage.jsx:2549:                                       title={`Catat penerimaan pembayaran untuk kwitansi ${item.kode} (Sisa: ${formatRp((item.sisa_piutang_sen ?? item.total_sen) / 100)})`}
./frontend-v2/src/pages/ContractorBillingPage.jsx:2614:                             ? 'Tidak ada kwitansi atau termin yang cocok dengan filter / pencarian ini.'
./frontend-v2/src/pages/ContractorBillingPage.jsx:2615:                             : 'Belum ada kwitansi termin yang dibuat.'}
./frontend-v2/src/pages/ContractorBillingPage.jsx:2707:               <li>Saldo <strong>Uang Muka (DP) Klien</strong> yang terpotong pada kwitansi ini akan dipulihkan secara utuh ke subledger.</li>
./frontend-v2/src/pages/ContractorBillingPage.jsx:2708:               <li>Status kwitansi akan terkunci permanen sebagai <strong>VOID</strong> dengan watermark pembatalan.</li>
./frontend-v2/src/pages/ContractorBillingPage.jsx:3023:                 Catatan: Progres fisik proyek dihitung dari nilai kontrak sebelum PPN (DPP). Karena kwitansi uang muka PKP mencatat kuota DP termasuk PPN yang sudah disetor di awal, pemotongan DP memisahkan porsi <strong>Pokok DP (Ex-PPN)</strong> sebagai pengurang DPP termin dan <strong>PPN DP</strong> sebagai pajak yang sudah dibayar di muka agar PPN tidak dipungut ganda.
./frontend-v2/src/pages/CustomerDownPaymentsPage.jsx:327:     if (!allocForm.invoice_kode || !selectedInvoice) { toast('Pilih faktur atau kwitansi tujuan alokasi', 'error'); return; }
./frontend-v2/src/pages/CustomerDownPaymentsPage.jsx:342:         ? { kwitansi_kode: selectedInvoice.kode, nominal_alokasi: String(alokasi) }
./frontend-v2/src/pages/CustomerDownPaymentsPage.jsx:435:       toast(e?.message || 'Gagal menghasilkan kwitansi', 'error');
./frontend-v2/src/pages/CustomerDownPaymentsPage.jsx:825:             {invLoading && <p className="text-xs text-[var(--color-muted)] mt-1">Memuat daftar faktur & kwitansi…</p>}
./frontend-v2/src/pages/SalesPaymentsPage.jsx:233:           ? { kwitansi_kode: selectedInv.kode }
./frontend-v2/src/pages/SalesPaymentsPage.jsx:239:         keterangan: form.keterangan || (isKwitansi ? `Pelunasan kwitansi proyek ${selectedInv.kode}` : `Pelunasan piutang`),
./frontend-v2/src/pages/SalesPaymentsPage.jsx:273:       toast(e?.message || 'Gagal membuat kwitansi', 'error');
./frontend-v2/src/pages/SalesPaymentsPage.jsx:378:     const targetKw = searchParams.get('kwitansi');
./gl_engine/policy.py:69:     "kwitansi": SourcePolicy(
./gl_engine/policy.py:70:         "kwitansi", (("status", "=", "POSTED"), ("is_active", "=", 1)), "tanggal"
./gl_engine/reports.py:1321:             "LEFT JOIN kwitansi kw ON kw.kode=tle.no_dokumen AND kw.branch_id=tle.branch_id "
./gl_engine/reports.py:1946:     1. konstruksi_dpp_sen: akrual prestasi fisik kwitansi (`bruto_prestasi_sen`, fallback `dpp_sen` untuk baris historis)
./gl_engine/reports.py:1949:     3. gl_standalone_sen: dari jurnal ROLE_REVENUE_MAIN yang BUKAN milik subledger sales_invoices/kwitansi
./gl_engine/reports.py:1950:        (diisolasi via source_type dan NOT EXISTS ke journal_kode subledger agar potongan DP/retensi kwitansi
./gl_engine/reports.py:1953:     kwitansi_filter = build_report_filter(
./gl_engine/reports.py:1954:         "kwitansi",
./gl_engine/reports.py:1964:         f"FROM kwitansi k "
./gl_engine/reports.py:1965:         f"WHERE {kwitansi_filter.sql} AND (k.branch_id = ? OR ? = 0)",
./gl_engine/reports.py:1966:         kwitansi_filter.params + (branch_id, branch_id),
./gl_engine/reports.py:2011:         "      'sales_invoices', 'sales_invoice', 'kwitansi', "
./gl_engine/reports.py:2020:         "      SELECT 1 FROM kwitansi k_link "
./gl_engine/reports.py:2126:     omzet_konstruksi_kwitansi_sen = curr["konstruksi_dpp_sen"]
./gl_engine/reports.py:2128:     ytd_konstruksi_kwitansi_sen = ytd["konstruksi_dpp_sen"]
./gl_engine/reports.py:2138:         omzet_konstruksi_effective_sen = omzet_konstruksi_kwitansi_sen
./gl_engine/reports.py:2181:     total_omzet_tahunan_gabungan_sen = ytd_netto_sen + ytd_konstruksi_kwitansi_sen
./gl_engine/reports.py:2194:         "omzet_konstruksi_sen": omzet_konstruksi_kwitansi_sen,
./gl_engine/reports.py:2196:         "ytd_konstruksi_sen": ytd_konstruksi_kwitansi_sen,
./gl_engine/reports.py:2227:         "omzet_konstruksi_kwitansi_sen": omzet_konstruksi_kwitansi_sen,
./gl_engine/reports.py:2233:         "ytd_konstruksi_kwitansi_sen": ytd_konstruksi_kwitansi_sen,
./migrations/runner - dbv87.py:2716:     CREATE TABLE IF NOT EXISTS kwitansi (
./migrations/runner - dbv87.py:2723:         source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
./migrations/runner - dbv87.py:2750:         nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
./migrations/runner - dbv87.py:2783:         CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
./migrations/runner - dbv87.py:2784:         CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
./migrations/runner - dbv87.py:2787:     CREATE INDEX IF NOT EXISTS idx_kwitansi_cc ON kwitansi(cost_center, status);
./migrations/runner - dbv87.py:2788:     CREATE INDEX IF NOT EXISTS idx_kwitansi_cust ON kwitansi(customer_kode, status);
./migrations/runner - dbv87.py:2789:     CREATE INDEX IF NOT EXISTS idx_kwitansi_source ON kwitansi(source_kwitansi_kode);
./migrations/runner - dbv87.py:2903:         nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
./migrations/runner - dbv87.py:2936:         CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
./migrations/runner - dbv87.py:2937:         CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
./migrations/runner - dbv87.py:2966:         VALUES(87, 'DBV-87: Tabel mandiri kwitansi, project_contract_addendums, vendor_contracts, vendor_contract_billings');
./migrations/runner.py:2716:     CREATE TABLE IF NOT EXISTS kwitansi (
./migrations/runner.py:2723:         source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
./migrations/runner.py:2750:         nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
./migrations/runner.py:2783:         CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
./migrations/runner.py:2784:         CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
./migrations/runner.py:2787:     CREATE INDEX IF NOT EXISTS idx_kwitansi_cc ON kwitansi(cost_center, status);
./migrations/runner.py:2788:     CREATE INDEX IF NOT EXISTS idx_kwitansi_cust ON kwitansi(customer_kode, status);
./migrations/runner.py:2789:     CREATE INDEX IF NOT EXISTS idx_kwitansi_source ON kwitansi(source_kwitansi_kode);
./migrations/runner.py:2903:         nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
./migrations/runner.py:2936:         CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
./migrations/runner.py:2937:         CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
./migrations/runner.py:2966:         VALUES(87, 'DBV-87: Tabel mandiri kwitansi, project_contract_addendums, vendor_contracts, vendor_contract_billings');
./routes/__init__.py:49: from .customer_dp_print_api import router as customer_dp_print_router  # WS-4 UI: kwitansi uang muka
./routes/__init__.py:102:     (customer_dp_print_router, "sales"),    # WS-4 UI: kwitansi uang muka
./routes/contractor_billing_api.py:2: # Modul Kwitansi & Termin Kontraktor Profesional (Tabel Mandiri kwitansi DBV-87)
./routes/contractor_billing_api.py:6: #   - Dokumen Kwitansi Proyek tersimpan mandiri di tabel `kwitansi` (bukan sales_invoices)
./routes/contractor_billing_api.py:91:     alasan: str = Field(..., min_length=3, description="Alasan pembatalan resmi kwitansi termin")
./routes/contractor_billing_api.py:123:     """Pemetaan mode DP dari payload UI ke enum fisik kolom dp_mode di tabel kwitansi."""
./routes/contractor_billing_api.py:183: def _resolve_kwitansi_retention(
./routes/contractor_billing_api.py:217:                     "Samakan kedua nilai atau kosongkan salah satu agar angka di kwitansi tidak kontradiktif.",
./routes/contractor_billing_api.py:274:                   FROM kwitansi
./routes/contractor_billing_api.py:298: def _calculate_kwitansi_monetary(
./routes/contractor_billing_api.py:316:     constraint DDL kwitansi: nominal_tagihan_sen == dpp_sen + ppn_sen.
./routes/contractor_billing_api.py:335:             "Selama perusahaan berstatus PKP aktif pada tanggal penagihan, kwitansi termin wajib mengenakan PPN "
./routes/contractor_billing_api.py:364: def _resolve_kwitansi_stored_totals(
./routes/contractor_billing_api.py:369:     """Membaca (bruto_sen, dpp_sen, ppn_sen, total_billing_sen) dari row kwitansi dengan fallback konsisten."""
./routes/contractor_billing_api.py:373:     total_billing_sen = int(inv.get("nominal_tagihan_sen") or (dpp_sen + ppn_sen))
./routes/contractor_billing_api.py:390: def _get_kwitansi_paid_map(
./routes/contractor_billing_api.py:395:     """Hitung total pelunasan aktif (kas/bank/settlement/PPh + KWITANSI_DP_APPLY) per kwitansi.
./routes/contractor_billing_api.py:398:     memotong piutang netto (`nominal_tagihan_sen`) untuk kedua kalinya.
./routes/contractor_billing_api.py:401:     # Catatan Audit: Pada DBV-87, alokasi pembayaran kwitansi termin memakai payment_in_lines.link_01
./routes/contractor_billing_api.py:403:     # eksplisit (kwitansi_kode REFERENCES kwitansi(kode) & is_dp_amortization) beserta indeksnya
./routes/contractor_billing_api.py:449: def _derive_kwitansi_payment_status(doc_status: Optional[str], total_sen: int, paid_sen: int) -> str:
./routes/contractor_billing_api.py:450:     """Turunkan status pelunasan dinamis tanpa mutasi CHECK constraint kwitansi.status."""
./routes/contractor_billing_api.py:460: def verify_kwitansi_outstanding(
./routes/contractor_billing_api.py:466:     """Validasi keabsahan & sisa piutang kwitansi proyek secara atomik (lock_transaction_key)."""
./routes/contractor_billing_api.py:469:         "SELECT * FROM kwitansi WHERE kode = ?",
./routes/contractor_billing_api.py:486:             f"Kwitansi '{kw_kode}' berstatus '{kw.get('status')}' — hanya kwitansi berstatus POSTED yang dapat dilunasi.",
./routes/contractor_billing_api.py:489:     paid_sen = _get_kwitansi_paid_map(c, branch_id, [kw_kode]).get(kw_kode, 0)
./routes/contractor_billing_api.py:490:     total_sen = int(kw.get("nominal_tagihan_sen") or 0)
./routes/contractor_billing_api.py:495:             f"Alokasi ({from_sen(alloc_sen)}) melebihi sisa piutang kwitansi {kw_kode} ({from_sen(sisa_sen)}).",
./routes/contractor_billing_api.py:513:                       LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
./routes/contractor_billing_api.py:588:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
./routes/contractor_billing_api.py:631:                       LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
./routes/contractor_billing_api.py:721:     """Membangun konteks data terstruktur untuk template WeasyPrint kwitansi_termin_kontraktor.html."""
./routes/contractor_billing_api.py:754:     # Baca kolom fisik tabel kwitansi secara langsung dengan fallback ke snapshot/legacy
./routes/contractor_billing_api.py:768:     total_sen = int(inv_row.get("nominal_tagihan_sen") or inv_row.get("total") or (dpp_sen + ppn_sen))
./routes/contractor_billing_api.py:945:                           LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
./routes/contractor_billing_api.py:998:                LEFT JOIN kwitansi kw ON kw.kode = pl.link_01
./routes/contractor_billing_api.py:1072:         # 3b. Hitung Riwayat Akumulasi Termin yang sudah POSTED untuk Proyek Ini dari tabel kwitansi
./routes/contractor_billing_api.py:1075:                       dp_potongan_sen, retensi_potongan_sen, dpp_sen, ppn_sen, nominal_tagihan_sen, link_02
./routes/contractor_billing_api.py:1076:                FROM kwitansi
./routes/contractor_billing_api.py:1095:             total_invoiced_netto_sen += int(b_row.get("nominal_tagihan_sen") or 0)
./routes/contractor_billing_api.py:1137:                       kw.progres_persen, kw.bruto_prestasi_sen, kw.nominal_tagihan_sen,
./routes/contractor_billing_api.py:1140:                FROM kwitansi kw
./routes/contractor_billing_api.py:1166:                 "total_sen": int(d_row.get("nominal_tagihan_sen") or 0),
./routes/contractor_billing_api.py:1241:     Membuat draft usulan kwitansi termin kontraktor pada tabel mandiri kwitansi (DBV-87):
./routes/contractor_billing_api.py:1242:     - kwitansi (status='DRAFT', tipe='TERMIN', link_02=JSON snapshot)
./routes/contractor_billing_api.py:1291:         ret_enabled, ret_persen, retention_sen = _resolve_kwitansi_retention(
./routes/contractor_billing_api.py:1294:         dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
./routes/contractor_billing_api.py:1322:             "SELECT kode FROM kwitansi WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
./routes/contractor_billing_api.py:1338:             "SELECT COUNT(*) as cnt FROM kwitansi WHERE cost_center = ? AND branch_id = ? AND UPPER(COALESCE(tipe, '')) = 'TERMIN'",
./routes/contractor_billing_api.py:1386:         # 8. INSERT ke tabel mandiri kwitansi dengan status DRAFT
./routes/contractor_billing_api.py:1393:             """INSERT INTO kwitansi (
./routes/contractor_billing_api.py:1400:                 nominal_tagihan_sen, nominal_cair_sen, status,
./routes/contractor_billing_api.py:1444:         write_audit(c, table="kwitansi", record_id=inv_kode, action="INSERT", new_value={"kode": inv_kode, "status": "DRAFT"}, user=actor)
./routes/contractor_billing_api.py:1448:             "message": f"Draf usulan penagihan '{inv_kode}' berhasil dibuat (Status: DRAFT / Bebas Jurnal GL). Nomor urut resmi kwitansi (KWT-...) belum diterbitkan hingga dokumen disahkan ke GL.",
./routes/contractor_billing_api.py:1468:     Mengupdate data draft usulan kwitansi termin sebelum disahkan ke GL:
./routes/contractor_billing_api.py:1469:     - Hanya diizinkan untuk dokumen berstatus DRAFT dan belum dijurnal pada tabel kwitansi.
./routes/contractor_billing_api.py:1479:             "SELECT * FROM kwitansi WHERE kode = ?",
./routes/contractor_billing_api.py:1484:             raise HTTPException(404, f"Draf kwitansi '{kode}' tidak ditemukan.")
./routes/contractor_billing_api.py:1486:             raise HTTPException(403, f"Draf kwitansi '{kode}' tidak ditemukan pada cabang aktif.")
./routes/contractor_billing_api.py:1531:         ret_enabled, ret_persen, retention_sen = _resolve_kwitansi_retention(
./routes/contractor_billing_api.py:1534:         dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share_sen, dp_vat_share_sen = _calculate_kwitansi_monetary(
./routes/contractor_billing_api.py:1598:             """UPDATE kwitansi
./routes/contractor_billing_api.py:1606:                    no_faktur_pajak = ?, nominal_tagihan_sen = ?, nominal_cair_sen = ?,
./routes/contractor_billing_api.py:1643:         write_audit(c, table="kwitansi", record_id=kode, action="UPDATE", old_value=inv, user=actor)
./routes/contractor_billing_api.py:1672:     Mengesahkan Kwitansi Termin dari DRAFT ke Buku Besar (GL) pada tabel mandiri kwitansi (DBV-87):
./routes/contractor_billing_api.py:1685:         # 1. Fetch Draf Kwitansi dari tabel kwitansi
./routes/contractor_billing_api.py:1687:             "SELECT * FROM kwitansi WHERE kode = ?",
./routes/contractor_billing_api.py:1703:         # 3. Ekstraksi Angka Moneter dari Kolom Fisik kwitansi
./routes/contractor_billing_api.py:1708:         bruto_sen, dpp_sen, ppn_sen, total_billing_sen = _resolve_kwitansi_stored_totals(
./routes/contractor_billing_api.py:1730:                 f"Proyek '{inv['cost_center']}' berstatus non-aktif dan tidak dapat memposting kwitansi termin.",
./routes/contractor_billing_api.py:1739:                FROM kwitansi
./routes/contractor_billing_api.py:1789:                 f"Komposisi potongan DP atau DPP kwitansi '{kode}' berubah sejak draf dibuat. "
./routes/contractor_billing_api.py:1797:                     "kwitansi termin wajib mengenakan PPN (ppn_enabled=True) sebelum disahkan ke Buku Besar."
./routes/contractor_billing_api.py:1800:         # e. Akun Utang PPN Keluaran (hanya jika kwitansi mengenakan PPN)
./routes/contractor_billing_api.py:1879:             raise HTTPException(400, "Jurnal komposit kwitansi termin tidak seimbang sebelum posting.")
./routes/contractor_billing_api.py:1882:         official_kode = generate_kode(c, "kwitansi", transaction_date=inv["tanggal"])
./routes/contractor_billing_api.py:1892:                 source_type="kwitansi",
./routes/contractor_billing_api.py:1909:             """UPDATE kwitansi
./routes/contractor_billing_api.py:1973:             table="kwitansi",
./routes/contractor_billing_api.py:2005:     Membatalkan (VOID) kwitansi termin resmi (POSTED) dan membukukan jurnal pembalik komposit PSAK 72 pada tabel kwitansi.
./routes/contractor_billing_api.py:2014:     - Memperbarui status kwitansi menjadi 'VOID' dan mencatat audit trail
./routes/contractor_billing_api.py:2021:         # 1. Fetch dokumen kwitansi
./routes/contractor_billing_api.py:2023:             "SELECT * FROM kwitansi WHERE kode = ?",
./routes/contractor_billing_api.py:2040:                 f"Hanya kwitansi termin resmi berstatus 'POSTED' yang dapat dibatalkan via VOID (Status: {inv['status']}). "
./routes/contractor_billing_api.py:2063:                 "Batalkan penerimaan pelunasan bank atau alokasi DP terlebih dahulu sebelum membatalkan kwitansi termin.",
./routes/contractor_billing_api.py:2096:             source_kw_kode = inv.get("source_kwitansi_kode") or inv.get("link_01") or ""
./routes/contractor_billing_api.py:2099:             total_tagihan_sen = int(inv.get("nominal_tagihan_sen") or (dpp_sen + ppn_sen))
./routes/contractor_billing_api.py:2181:             # Update kwitansi status menjadi VOID
./routes/contractor_billing_api.py:2183:                 """UPDATE kwitansi
./routes/contractor_billing_api.py:2214:             # Pulihkan status kwitansi termin induk sumber agar dapat dicairkan kembali
./routes/contractor_billing_api.py:2217:                     "UPDATE kwitansi SET is_retensi_claimed = 0, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
./routes/contractor_billing_api.py:2223:                 table="kwitansi",
./routes/contractor_billing_api.py:2235:                     f"Saldo retensi pada kwitansi termin '{source_kw_kode}' telah dipulihkan."
./routes/contractor_billing_api.py:2244:         # Guard: Cek apakah retensi kwitansi termin ini sudah dicairkan dan klaimnya masih aktif
./routes/contractor_billing_api.py:2247:                 "SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID'",
./routes/contractor_billing_api.py:2256:                     f"Batalkan terlebih dahulu dokumen klaim retensi '{ret_claim_kode}' sebelum membatalkan kwitansi termin ini."
./routes/contractor_billing_api.py:2262:         bruto_sen, dpp_sen, ppn_sen, total_billing_sen = _resolve_kwitansi_stored_totals(
./routes/contractor_billing_api.py:2383:             raise HTTPException(400, "Jurnal pembalik kwitansi tidak seimbang (Debit != Kredit).")
./routes/contractor_billing_api.py:2435:             # status kwitansi yang kini 'VOID' mengecualikan amortisasi pada seluruh agregasi saldo DP.
./routes/contractor_billing_api.py:2443:         # Reversal audit trail subledger pajak pemotongan DP saat kwitansi termin di-void
./routes/contractor_billing_api.py:2462:             """UPDATE kwitansi
./routes/contractor_billing_api.py:2472:         # Reversal audit trail subledger pajak saat kwitansi termin di-void
./routes/contractor_billing_api.py:2496:             table="kwitansi",
./routes/contractor_billing_api.py:2525:     """Menghapus dokumen draf kwitansi termin selama belum diposting ke GL dan belum ada alokasi pembayaran."""
./routes/contractor_billing_api.py:2531:             "SELECT * FROM kwitansi WHERE kode = ?",
./routes/contractor_billing_api.py:2570:         c.execute("DELETE FROM kwitansi WHERE kode = ?", (kode,))
./routes/contractor_billing_api.py:2573:         write_audit(c, table="kwitansi", record_id=kode, action="DELETE", old_value=inv, user=actor)
./routes/contractor_billing_api.py:2577:             "message": f"Dokumen kwitansi '{kode}' berhasil dibatalkan dan dihapus.",
./routes/contractor_billing_api.py:2592:     """Menampilkan daftar kwitansi & termin kontraktor yang terbit."""
./routes/contractor_billing_api.py:2620:                    kw.dpp_sen, kw.ppn_sen, kw.potongan_pph_sen, kw.nominal_tagihan_sen, kw.status, kw.keterangan,
./routes/contractor_billing_api.py:2625:                    kw.source_kwitansi_kode, kw.link_01, kw.link_02,
./routes/contractor_billing_api.py:2627:             FROM kwitansi kw
./routes/contractor_billing_api.py:2646:                 " AND kw.nominal_tagihan_sen > COALESCE(paid_agg.paid_sen, 0)"
./routes/contractor_billing_api.py:2654:         paid_map = _get_kwitansi_paid_map(c, branch_id, kw_kodes) if kw_kodes else {}
./routes/contractor_billing_api.py:2695:         # Batch retention claim lookup (hilangkan N+1 query per kwitansi)
./routes/contractor_billing_api.py:2715:                     f"""SELECT source_kwitansi_kode, kode, tanggal
./routes/contractor_billing_api.py:2716:                         FROM kwitansi
./routes/contractor_billing_api.py:2717:                         WHERE source_kwitansi_kode IN ({ph_q})
./routes/contractor_billing_api.py:2724:                     src = cr.get("source_kwitansi_kode")
./routes/contractor_billing_api.py:2733:             total_sen = int(r_item.get("nominal_tagihan_sen") or 0)
./routes/contractor_billing_api.py:2736:             payment_status = _derive_kwitansi_payment_status(doc_status, total_sen, total_paid_sen)
./routes/contractor_billing_api.py:2780:                 "source_invoice_kode": r_item.get("source_kwitansi_kode") or r_item.get("link_01") or "",
./routes/contractor_billing_api.py:2795:     """Merender kwitansi termin resmi format A4 via WeasyPrint."""
./routes/contractor_billing_api.py:2802:                FROM kwitansi kw
./routes/contractor_billing_api.py:2823:                 template_name="kwitansi_termin_kontraktor.html",
./routes/contractor_billing_api.py:2831:                         source_table="kwitansi",
./routes/contractor_billing_api.py:2888:     Mencairkan saldo retensi atas kwitansi termin kontraktor yang telah POSTED pada tabel kwitansi.
./routes/contractor_billing_api.py:2901:         # 1. Guard: Dokumen sumber harus POSTED & merupakan kwitansi termin
./routes/contractor_billing_api.py:2905:                FROM kwitansi kw
./routes/contractor_billing_api.py:2920:                 "Pencairan retensi hanya dapat dilakukan atas kwitansi yang sudah POSTED ke GL.",
./routes/contractor_billing_api.py:2935:                 f"Retensi kwitansi '{kode}' sudah pernah dicairkan.",
./routes/contractor_billing_api.py:3004:         retention_kode = generate_kode(c, "kwitansi", transaction_date=body.tanggal)
./routes/contractor_billing_api.py:3015:                 source_type="kwitansi",
./routes/contractor_billing_api.py:3026:         # 9. Sisipkan dokumen klaim retensi ke tabel kwitansi
./routes/contractor_billing_api.py:3043:             """INSERT INTO kwitansi (
./routes/contractor_billing_api.py:3045:                 source_kwitansi_kode, no_ref_eksternal, keterangan,
./routes/contractor_billing_api.py:3050:                 nominal_tagihan_sen, nominal_cair_sen, status, journal_kode,
./routes/contractor_billing_api.py:3087:         # 11. Tandai kwitansi termin sumber: retensi sudah dicairkan (idempoten guard)
./routes/contractor_billing_api.py:3089:             "UPDATE kwitansi SET is_retensi_claimed = 1, updated_at = CURRENT_TIMESTAMP, updated_by = ? "
./routes/contractor_billing_api.py:3094:             raise HTTPException(409, f"Retensi kwitansi '{kode}' sudah pernah dicairkan.")
./routes/contractor_billing_api.py:3099:             table="kwitansi",
./routes/contractor_billing_api.py:3110:                 f"Retensi atas kwitansi '{kode}' berhasil dicairkan. "
./routes/customer_dp_api.py:173:     kwitansi_kode: Optional[str] = None
./routes/customer_dp_api.py:187:         kwt = (self.kwitansi_kode or "").strip()
./routes/customer_dp_api.py:189:             raise ValueError("Alokasi DP wajib menunjuk tepat satu target: 'invoice_kode' atau 'kwitansi_kode'.")
./routes/customer_dp_api.py:191:             raise ValueError("Tidak boleh mengisi 'invoice_kode' dan 'kwitansi_kode' secara bersamaan.")
./routes/customer_dp_api.py:193:         self.kwitansi_kode = kwt or None
./routes/customer_dp_api.py:270:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
./routes/customer_dp_api.py:932:     # ── Fetch & guard target (sales_invoices ATAU kwitansi proyek) ─────────────
./routes/customer_dp_api.py:933:     from routes.contractor_billing_api import verify_kwitansi_outstanding
./routes/customer_dp_api.py:936:     target_kwt = (b.kwitansi_kode or "").strip() or None
./routes/customer_dp_api.py:938:         raise HTTPException(400, "Alokasi DP wajib menunjuk ke 'invoice_kode' atau 'kwitansi_kode'.")
./routes/customer_dp_api.py:940:         raise HTTPException(400, "Alokasi DP tidak boleh menunjuk invoice_kode dan kwitansi_kode sekaligus.")
./routes/customer_dp_api.py:965:         kwt = verify_kwitansi_outstanding(c, target_kwt, alokasi_sen_chk, current_branch)
./routes/customer_dp_api.py:1021:                 f"Nominal alokasi ({from_sen(alokasi_sen)}) melebihi sisa piutang kwitansi "
./routes/customer_dp_api.py:1060:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
./routes/customer_dp_api.py:1174:     # ── Recalculate invoice status (hanya untuk sales_invoices; kwitansi tetap POSTED) ─
./routes/customer_dp_api.py:1201:                     "kwitansi_kode": target_kwt or "",
./routes/customer_dp_api.py:1217:             "kwitansi_kode": target_kwt,
./routes/customer_dp_api.py:1228:         "kwitansi_kode": target_kwt,
./routes/customer_dp_api.py:1320:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
./routes/customer_dp_api.py:1420:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
./routes/customer_dp_api.py:1458:         "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
./routes/customer_dp_api.py:1756:                LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
./routes/customer_dp_api.py:1803:         kwitansi_kode=b.kwitansi_kode,
./routes/customer_dp_print_api.py:5: # UI baru (CustomerDownPaymentsPage) membutuhkan kwitansi agar penerimaan
./routes/customer_dp_print_api.py:8: # Pola dicerminkan dari kwitansi pelunasan penjualan di report_pdf_api.py
./routes/customer_dp_print_api.py:10: # Catatan guard: kwitansi DP TIDAK mewajikan alokasi == nominal (DP boleh
./routes/customer_dp_print_api.py:11: # belum dialokasikan saat kwitansi terbit) — berbeda dari kwitansi pelunasan.
./routes/customer_dp_print_api.py:33:     """Bangun konteks kwitansi uang muka pelanggan dari payment_in_header (anchor_1='DP')."""
./routes/customer_dp_print_api.py:76:            LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
./routes/partner_api.py:342:         # Sertakan pemeriksaan tabel kwitansi sebelum menonaktifkan/menghapus customer.
./routes/partner_api.py:346:         n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE customer_kode=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
./routes/partner_api.py:353:         if n_kwt: msgs.append(f"{n_kwt} kwitansi proyek")
./routes/partner_api.py:370:         n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE customer_kode=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
./routes/partner_api.py:377:             "impact": {"gl": n_jnl, "projects": n_cc, "sales": n_si, "kwitansi": n_kwt, "so": n_so, "bank": n_bs}
./routes/period_routes.py:439:     # 4b.2 Piutang Usaha (AR): SL = sisa tagihan faktur penjualan + kwitansi termin/retensi per tanggal cutoff.
./routes/period_routes.py:443:     #   (2) kwitansi (TERMIN/LANGSUNG/RETENSI) berstatus POSTED (atau di-VOID setelah cutoff).
./routes/period_routes.py:444:     # Pelunasan kwitansi dibaca dari payment_in_lines via pl.link_01 = kw.kode (termasuk
./routes/period_routes.py:506:         SELECT COALESCE(SUM(kw.nominal_tagihan_sen - COALESCE((
./routes/period_routes.py:551:         FROM kwitansi kw
./routes/project_api.py:171:     from routes.contractor_billing_api import _KWITANSI_RECEIVABLE_TYPES, _get_kwitansi_paid_map
./routes/project_api.py:175:         "SELECT COUNT(*) FROM kwitansi WHERE cost_center = ? AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
./routes/project_api.py:187:             SELECT kode, branch_id, nominal_tagihan_sen
./routes/project_api.py:188:             FROM kwitansi
./routes/project_api.py:204:                 paid_by_branch[bid] = _get_kwitansi_paid_map(c, bid, branch_kodes)
./routes/project_api.py:206:             if int(kr.get("nominal_tagihan_sen") or 0) - paid_sen > 0:
./routes/project_api.py:218:         FROM kwitansi
./routes/project_api.py:254:                FROM kwitansi
./routes/project_api.py:266:                 f"kwitansi yang sudah POSTED ({from_sen(total_posted_bruto_sen):,.2f}). "
./routes/project_api.py:267:                 "Lakukan pembatalan (VOID) atau koreksi resmi pada kwitansi terkait terlebih dahulu.",
./routes/project_api.py:272:                FROM kwitansi
./routes/project_api.py:345:         n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE cost_center=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
./routes/project_cash_absorption_api.py:92:     """Subquery jumlah alokasi DP ke faktur/kwitansi dengan batas tanggal alokasi point-in-time."""
./routes/project_cash_absorption_api.py:166:             LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
./routes/project_cash_absorption_api.py:384:             LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
./routes/project_cash_absorption_api.py:621:         LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
./routes/project_cash_absorption_api.py:652:     """Hitung DP yang diamortisasi ke kwitansi maupun faktur proyek berdasarkan tanggal alokasi aktual."""
./routes/project_cash_absorption_api.py:742:         LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
./routes/project_profitability_api.py:165:     # Tambahkan daftar kwitansi termin & retensi proyek (status='POSTED') ke rincian dokumen
./routes/project_profitability_api.py:169:         SELECT kode, tanggal, tipe, status, dpp_sen, ppn_sen, nominal_tagihan_sen,
./routes/project_profitability_api.py:171:         FROM kwitansi
./routes/project_profitability_api.py:178:         kw["total"] = from_sen(kw["nominal_tagihan_sen"])
./routes/report_pdf_api.py:2840:     # Dukung referensi pl.link_01 (kwitansi proyek) dan potongan PPh Bupot di link_02 JSON.
./routes/report_pdf_api.py:2848:            LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
./routes/report_pdf_api.py:2880:     # dengan alokasi faktur/kwitansi (+ potongan PPh jika ada) yang boleh dicetak resmi.
./routes/reports_api.py:431:             omzet_konstruksi_kwitansi_sen = canon["omzet_konstruksi_kwitansi_sen"]
./routes/reports_api.py:433:             res["omzet_konstruksi_bruto_sen"] = omzet_konstruksi_kwitansi_sen
./routes/reports_api.py:439:             total_sales_bruto_sen = canon["omzet_bruto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
./routes/reports_api.py:441:             total_sales_netto_sen = canon["omzet_netto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
./routes/reports_api.py:869:         # Selaraskan dengan alokasi kwitansi proyek (KWITANSI_DP_AMORTIZATION & KWITANSI_DP_APPLY)
./routes/reports_api.py:894:             LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
./routes/reports_api.py:970:         # Cakup alokasi DP ke sales_invoices maupun kwitansi (KWITANSI_DP_AMORTIZATION & KWITANSI_DP_APPLY).
./routes/reports_api.py:980:             LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
./routes/reports_api.py:1021:                 SELECT cost_center, COALESCE(SUM(nominal_tagihan_sen), 0) AS invoiced
./routes/reports_api.py:1022:                 FROM kwitansi
./routes/reports_api.py:1044:             # Invoiced value: SUM of active sales_invoices.total + POSTED kwitansi.nominal_tagihan_sen
./routes/sales_api.py:102:     kwitansi_kode: Optional[str] = None
./routes/sales_api.py:115:     # Izinkan pelunasan ke sales_invoices (invoice_kode) ATAU kwitansi proyek (kwitansi_kode) secara eksklusif.
./routes/sales_api.py:119:         kwt = (self.kwitansi_kode or '').strip()
./routes/sales_api.py:121:             raise ValueError("Alokasi wajib menunjuk tepat satu target: 'invoice_kode' atau 'kwitansi_kode'.")
./routes/sales_api.py:123:             raise ValueError("Tidak boleh mengisi 'invoice_kode' dan 'kwitansi_kode' secara bersamaan pada satu baris alokasi.")
./routes/sales_api.py:125:         self.kwitansi_kode = kwt or None
./routes/sales_api.py:268:     # For kwitansi termin (anchor_1='KWITANSI_TERMIN'), total is already Netto (DP already deducted at issuance).
./routes/sales_api.py:1296:     # sales_invoices (invoice_kode) vs kwitansi termin/retensi proyek (kwitansi_kode)
./routes/sales_api.py:1298:     from routes.contractor_billing_api import verify_kwitansi_outstanding, _KWITANSI_RECEIVABLE_TYPES
./routes/sales_api.py:1301:     intra_kwt_alloc: dict = {}   # kwitansi_kode -> total alokasi dalam payload ini
./routes/sales_api.py:1303:     kwitansi_meta: dict = {}     # cache query SELECT per kwitansi_kode
./routes/sales_api.py:1318:         clean_kwt = (line.kwitansi_kode or '').strip() or None
./routes/sales_api.py:1320:             raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode atau kwitansi_kode")
./routes/sales_api.py:1322:             raise HTTPException(400, "Satu baris alokasi tidak boleh menunjuk invoice_kode dan kwitansi_kode sekaligus")
./routes/sales_api.py:1364:             if clean_kwt not in kwitansi_meta:
./routes/sales_api.py:1367:                     "dpp_sen, ppn_sen, potongan_pph_sen, nominal_tagihan_sen "
./routes/sales_api.py:1368:                     "FROM kwitansi WHERE kode=?",
./routes/sales_api.py:1383:                 kwitansi_meta[clean_kwt] = kwt
./routes/sales_api.py:1385:             # Guard Anti-Double-Booking PPh: tolak PPh kas bila kwitansi sudah mencatat potongan_pph_sen
./routes/sales_api.py:1386:             if potongan_sen > 0 and int(kwitansi_meta[clean_kwt].get('potongan_pph_sen') or 0) > 0:
./routes/sales_api.py:1403:         verify_kwitansi_outstanding(c, kwt_kode, total_alloc_sen, branch_id)
./routes/sales_api.py:1467:             target_kode = (line.invoice_kode or '').strip() or (line.kwitansi_kode or '').strip()
./routes/sales_api.py:1468:             kwt_cc = kwitansi_meta.get(target_kode, {}).get("cost_center") if line.kwitansi_kode else None
./routes/sales_api.py:1481:         target_kode = (line.invoice_kode or '').strip() or (line.kwitansi_kode or '').strip()
./routes/sales_api.py:1482:         kwt_cc = kwitansi_meta.get(target_kode, {}).get("cost_center") if line.kwitansi_kode else None
./routes/sales_api.py:1535:         clean_kwt = (line.kwitansi_kode or '').strip() or None
./routes/sales_api.py:1563:                 kwt_ref = kwitansi_meta.get(clean_kwt) or {}
./routes/sales_api.py:1564:                 inv_total = int(kwt_ref.get("nominal_tagihan_sen") or 0)
./routes/sales_api.py:1567:                 target_meta = {"kwitansi_kode": clean_kwt}
./routes/sales_api.py:1642:         # Mencegah pembatalan silang untuk dokumen non-customer; mengizinkan pelunasan sales_invoices maupun kwitansi.
./routes/sales_api.py:1646:             "LEFT JOIN kwitansi k ON k.kode = pl.link_01 "
./routes/sales_api.py:1722: # Perluas filter agar mencakup pelunasan kwitansi proyek (link_01 -> kwitansi) dan kembalikan
./routes/sales_api.py:1723: # allocation_count / sales_count / kwitansi_count / target_kodes.
./routes/sales_api.py:1728:     kwitansi_kode: Optional[str] = None,
./routes/sales_api.py:1743:     if kwitansi_kode:
./routes/sales_api.py:1745:         params.append(kwitansi_kode)
./routes/sales_api.py:1761:             "LEFT JOIN kwitansi k_chk ON k_chk.kode = pil.link_01 "
./routes/sales_api.py:1782:                     f"LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 "
./routes/sales_api.py:1788:                     st = alloc_stats.setdefault(hk, {"total": 0, "sales": 0, "kwitansi": 0, "targets": [], "pph_sen": 0})
./routes/sales_api.py:1795:                         st["kwitansi"] += 1
./routes/sales_api.py:1814:         st = alloc_stats.get(pay["kode"], {"total": 0, "sales": 0, "kwitansi": 0, "targets": [], "pph_sen": 0})
./routes/sales_api.py:1817:         pay["kwitansi_count"] = st["kwitansi"]
./routes/sales_api.py:1824: # agregat piutang kwitansi proyek serta total gabungan secara terpisah tanpa double-counting.
./routes/sales_api.py:1872:             _derive_kwitansi_payment_status,
./routes/sales_api.py:1873:             _get_kwitansi_paid_map,
./routes/sales_api.py:1887:             f"SELECT kw.kode, kw.customer_kode, cu.nama AS customer_nama, kw.nominal_tagihan_sen, kw.status "
./routes/sales_api.py:1888:             f"FROM kwitansi kw "
./routes/sales_api.py:1893:         kw_paid_map = _get_kwitansi_paid_map(c, branch_id, [kr["kode"] for kr in kw_rows]) if kw_rows else {}
./routes/sales_api.py:1906:             "jumlah_kwitansi": 0,
./routes/sales_api.py:1907:             "total_kwitansi_sen": 0,
./routes/sales_api.py:1908:             "total_kwitansi_paid_sen": 0,
./routes/sales_api.py:1913:         tot_kw = int(kr["nominal_tagihan_sen"] or 0)
./routes/sales_api.py:1915:         pay_st = _derive_kwitansi_payment_status(kr["status"], tot_kw, paid_kw)
./routes/sales_api.py:1931:             "jumlah_kwitansi": 0,
./routes/sales_api.py:1932:             "total_kwitansi_sen": 0,
./routes/sales_api.py:1933:             "total_kwitansi_paid_sen": 0,
./routes/sales_api.py:1935:         entry["jumlah_kwitansi"] += 1
./routes/sales_api.py:1936:         entry["total_kwitansi_sen"] += tot_kw
./routes/sales_api.py:1937:         entry["total_kwitansi_paid_sen"] += paid_kw
./routes/sales_api.py:1943:         tot_kw = entry["total_kwitansi_sen"]
./routes/sales_api.py:1944:         paid_kw = entry["total_kwitansi_paid_sen"]
./routes/sales_api.py:1954:             "jumlah_kwitansi": entry["jumlah_kwitansi"],
./routes/sales_api.py:1955:             "total_kwitansi": _money_response(tot_kw),
./routes/sales_api.py:1956:             "total_kwitansi_paid": _money_response(paid_kw),
./routes/sales_api.py:1957:             "sisa_piutang_kwitansi": _money_response(tot_kw - paid_kw),
```

---

## [TITIK 2B] KODE VERBATIM DAMPAK `nominal_tagihan_sen = 0`

### 1. `routes/sales_api.py` & Helper Terkait di `routes/contractor_billing_api.py`

#### `routes/sales_api.py:100-133` (`PaymentInAllocation`)
```python
100: class PaymentInAllocation(BaseModel):
101:     invoice_kode: Optional[str] = None
102:     kwitansi_kode: Optional[str] = None
103:     nominal_alokasi: Decimal
104:     keterangan: str = ''
105:     potongan_pph: Optional[Decimal] = Decimal(0)
106:     pph_coa_kode: Optional[str] = None
107:     no_bukti_potong: Optional[str] = ""
108:     pph_jenis: Optional[str] = None
109:     # Nilai yang diizinkan:
110:     #   'PPH_FINAL'        — PPh Final Konstruksi (PP 9/2021). Dibukukan sebagai Beban Operasional (Laba Rugi).
111:     #   'PPH_23'           — PPh Pasal 23 (jasa/sewa non-konstruksi). Dibukukan sebagai Uang Muka Pajak (Aset Lancar).
112:     #   'PPH_FINAL_UMKM'   — PPh Final UMKM 0.5% (PP 55/2022).
113: 
114:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
115:     # Izinkan pelunasan ke sales_invoices (invoice_kode) ATAU kwitansi proyek (kwitansi_kode) secara eksklusif.
116:     @model_validator(mode='after')
117:     def validate_exclusive_receivable_target(self):
118:         inv = (self.invoice_kode or '').strip()
119:         kwt = (self.kwitansi_kode or '').strip()
120:         if not inv and not kwt:
121:             raise ValueError("Alokasi wajib menunjuk tepat satu target: 'invoice_kode' atau 'kwitansi_kode'.")
122:         if inv and kwt:
123:             raise ValueError("Tidak boleh mengisi 'invoice_kode' dan 'kwitansi_kode' secara bersamaan pada satu baris alokasi.")
124:         self.invoice_kode = inv or None
125:         self.kwitansi_kode = kwt or None
126:         return self
127: 
128:     @field_validator('nominal_alokasi', mode='after')
129:     @classmethod
130:     def prevent_negative_money(cls, v: Decimal):
131:         if v <= 0:
132:             raise ValueError("Nominal alokasi harus lebih besar dari 0.")
133:         return v
```

#### `routes/sales_api.py:1363-1403` & `1562-1578` (`_create_payment_in_core`)
```python
1363:         else:
1364:             if clean_kwt not in kwitansi_meta:
1365:                 kwt = row(c.execute(
1366:                     "SELECT kode, customer_kode, cost_center, branch_id, is_active, status, tipe, "
1367:                     "dpp_sen, ppn_sen, potongan_pph_sen, nominal_tagihan_sen "
1368:                     "FROM kwitansi WHERE kode=?",
1369:                     (clean_kwt,)
1370:                 ).fetchone())
1371:                 if not kwt:
1372:                     raise HTTPException(404, f"Kwitansi '{clean_kwt}' tidak ditemukan")
1373:                 if not int(kwt.get('is_active') if kwt.get('is_active') is not None else 1):
1374:                     raise HTTPException(400, f"Kwitansi '{clean_kwt}' tidak aktif")
1375:                 if kwt.get('tipe') not in _KWITANSI_RECEIVABLE_TYPES:
1376:                     raise HTTPException(400, f"Kwitansi '{clean_kwt}' bertipe '{kwt.get('tipe')}' tidak dapat dilunasi sebagai piutang")
1377:                 if (kwt.get('status') or '').upper() != 'POSTED':
1378:                     raise HTTPException(400, f"Kwitansi '{clean_kwt}' berstatus '{kwt.get('status')}' — hanya status POSTED yang dapat dilunasi")
1379:                 if int(kwt['branch_id']) != branch_id:
1380:                     raise HTTPException(400, f"Kwitansi '{clean_kwt}' bukan milik cabang aktif")
1381:                 if kwt['customer_kode'] != b.customer_kode:
1382:                     raise HTTPException(400, "Kwitansi harus milik pelanggan yang sama dengan penerimaan")
1383:                 kwitansi_meta[clean_kwt] = kwt
1384: 
1385:             # Guard Anti-Double-Booking PPh: tolak PPh kas bila kwitansi sudah mencatat potongan_pph_sen
1386:             if potongan_sen > 0 and int(kwitansi_meta[clean_kwt].get('potongan_pph_sen') or 0) > 0:
1387:                 raise HTTPException(
1388:                     400,
1389:                     f"Kwitansi '{clean_kwt}' sudah memiliki potongan PPh saat penerbitan. "
1390:                     "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
1391:                 )
1392: 
1393:             intra_kwt_alloc[clean_kwt] = intra_kwt_alloc.get(clean_kwt, 0) + alokasi_sen
1394: 
1395:     # Validasi outstanding dengan total akumulasi intra-payload
1396:     akun_piutang = require_setting(c, 'akun_piutang', 'Piutang Usaha')
1397:     for inv_kode, total_alloc_sen in intra_si_alloc.items():
1398:         verify_invoice_outstanding(
1399:             c, 'sales_invoices', 'payment_in_lines', 'sales_invoice_kode',
1400:             inv_kode, total_alloc_sen
1401:         )
1402:     for kwt_kode, total_alloc_sen in intra_kwt_alloc.items():
1403:         verify_kwitansi_outstanding(c, kwt_kode, total_alloc_sen, branch_id)
```
```python
1562:             if clean_kwt:
1563:                 kwt_ref = kwitansi_meta.get(clean_kwt) or {}
1564:                 inv_total = int(kwt_ref.get("nominal_tagihan_sen") or 0)
1565:                 inv_dpp = int(kwt_ref.get("dpp_sen") or 0) or inv_total
1566:                 target_bupot_no = (line.no_bukti_potong or '').strip() or clean_kwt
1567:                 target_meta = {"kwitansi_kode": clean_kwt}
1568:             else:
1569:                 inv_ref = invoice_meta.get(clean_inv) or {}
1570:                 inv_total = inv_ref.get("total") or 0
1571:                 inv_dpp = inv_ref.get("net_dpp_sen") or inv_ref.get("total_before_tax") or 0
1572:                 target_bupot_no = (line.no_bukti_potong or '').strip() or pay_kode
1573:                 target_meta = {"invoice_kode": clean_inv or ""}
1574: 
1575:             if inv_total > 0 and inv_dpp > 0:
1576:                 dpp_potongan_sen = (alokasi_sen * inv_dpp + (inv_total // 2)) // inv_total
1577:             else:
1578:                 dpp_potongan_sen = alokasi_sen
```

#### `routes/sales_api.py:1870-1962` (`get_sales_summary`)
```python
1870:         from routes.contractor_billing_api import (
1871:             _KWITANSI_RECEIVABLE_TYPES,
1872:             _derive_kwitansi_payment_status,
1873:             _get_kwitansi_paid_map,
1874:         )
1875:         kw_wheres = [
1876:             "kw.branch_id = ?",
1877:             "COALESCE(kw.is_active, 1) = 1",
1878:             "kw.status = 'POSTED'",
1879:             f"kw.tipe IN ({','.join('?' for _ in _KWITANSI_RECEIVABLE_TYPES)})",
1880:         ]
1881:         kw_params: list = [branch_id, *_KWITANSI_RECEIVABLE_TYPES]
1882:         if periode:
1883:             kw_wheres.append("kw.tanggal LIKE ?")
1884:             kw_params.append(f"{periode}%")
1885: 
1886:         kw_rows = rows(c.execute(
1887:             f"SELECT kw.kode, kw.customer_kode, cu.nama AS customer_nama, kw.nominal_tagihan_sen, kw.status "
1888:             f"FROM kwitansi kw "
1889:             f"LEFT JOIN customers cu ON kw.customer_kode = cu.kode "
1890:             f"WHERE {' AND '.join(kw_wheres)}",
1891:             tuple(kw_params),
1892:         ).fetchall())
1893:         kw_paid_map = _get_kwitansi_paid_map(c, branch_id, [kr["kode"] for kr in kw_rows]) if kw_rows else {}
1894: 
1895:     by_cust: dict = {}
1896:     for r in data:
1897:         ck = r["customer_kode"]
1898:         total_si = int(r["total_invoice_sen"] or 0)
1899:         paid_si = int(r["total_paid_sen"] or 0)
1900:         by_cust[ck] = {
1901:             "customer_kode": ck,
1902:             "customer_nama": r["customer_nama"] or ck or "-",
1903:             "jumlah_invoice": int(r["jumlah_invoice"] or 0),
1904:             "total_invoice_sen": total_si,
1905:             "total_paid_sen": paid_si,
1906:             "jumlah_kwitansi": 0,
1907:             "total_kwitansi_sen": 0,
1908:             "total_kwitansi_paid_sen": 0,
1909:         }
1910: 
1911:     status_upper = (status or "").strip().upper()
1912:     for kr in kw_rows:
1913:         tot_kw = int(kr["nominal_tagihan_sen"] or 0)
1914:         paid_kw = int(kw_paid_map.get(kr["kode"], 0))
1915:         pay_st = _derive_kwitansi_payment_status(kr["status"], tot_kw, paid_kw)
1916:         if status_upper:
1917:             if status_upper == "OUTSTANDING" and pay_st != "BELUM_LUNAS":
1918:                 continue
1919:             elif status_upper in ("PARTIAL", "LUNAS", "BELUM_LUNAS") and pay_st != status_upper:
1920:                 continue
1921:             elif status_upper not in ("POSTED", "OUTSTANDING", "PARTIAL", "LUNAS", "BELUM_LUNAS"):
1922:                 continue
1923: 
1924:         ck = kr["customer_kode"]
1925:         entry = by_cust.setdefault(ck, {
1926:             "customer_kode": ck,
1927:             "customer_nama": kr.get("customer_nama") or ck or "-",
1928:             "jumlah_invoice": 0,
1929:             "total_invoice_sen": 0,
1930:             "total_paid_sen": 0,
1931:             "jumlah_kwitansi": 0,
1932:             "total_kwitansi_sen": 0,
1933:             "total_kwitansi_paid_sen": 0,
1934:         })
1935:         entry["jumlah_kwitansi"] += 1
1936:         entry["total_kwitansi_sen"] += tot_kw
1937:         entry["total_kwitansi_paid_sen"] += paid_kw
1938: 
1939:     result = []
1940:     for entry in sorted(by_cust.values(), key=lambda x: (x["customer_nama"] or "").lower()):
1941:         tot_si = entry["total_invoice_sen"]
1942:         paid_si = entry["total_paid_sen"]
1943:         tot_kw = entry["total_kwitansi_sen"]
1944:         paid_kw = entry["total_kwitansi_paid_sen"]
1945:         tot_all = tot_si + tot_kw
1946:         paid_all = paid_si + paid_kw
1947:         result.append({
1948:             "customer_kode": entry["customer_kode"],
1949:             "customer_nama": entry["customer_nama"],
1950:             "jumlah_invoice": entry["jumlah_invoice"],
1951:             "total_invoice": _money_response(tot_si),
1952:             "total_paid": _money_response(paid_si),
1953:             "sisa_piutang": _money_response(tot_si - paid_si),
1954:             "jumlah_kwitansi": entry["jumlah_kwitansi"],
1955:             "total_kwitansi": _money_response(tot_kw),
1956:             "total_kwitansi_paid": _money_response(paid_kw),
1957:             "sisa_piutang_kwitansi": _money_response(tot_kw - paid_kw),
1958:             "total_tagihan_gabungan": _money_response(tot_all),
1959:             "total_terbayar_gabungan": _money_response(paid_all),
1960:             "sisa_piutang_gabungan": _money_response(tot_all - paid_all),
1961:         })
1962:     return result
```

#### `routes/contractor_billing_api.py:449-501` (`_derive_kwitansi_payment_status`, `verify_kwitansi_outstanding`)
```python
449: def _derive_kwitansi_payment_status(doc_status: Optional[str], total_sen: int, paid_sen: int) -> str:
450:     """Turunkan status pelunasan dinamis tanpa mutasi CHECK constraint kwitansi.status."""
451:     if (doc_status or "").upper() != "POSTED":
452:         return "NONE"
453:     if total_sen <= 0 or paid_sen >= total_sen:
454:         return "LUNAS"
455:     if paid_sen > 0:
456:         return "PARTIAL"
457:     return "BELUM_LUNAS"
458: 
459: 
460: def verify_kwitansi_outstanding(
461:     c,
462:     kw_kode: str,
463:     alloc_sen: int,
464:     branch_id: int,
465: ) -> dict:
466:     """Validasi keabsahan & sisa piutang kwitansi proyek secara atomik (lock_transaction_key)."""
467:     c.lock_transaction_key(f"kwt_lock_{kw_kode}")
468:     kw = row(c.execute(
469:         "SELECT * FROM kwitansi WHERE kode = ?",
470:         (kw_kode,),
471:     ).fetchone())
472:     if not kw:
473:         raise HTTPException(404, f"Kwitansi proyek '{kw_kode}' tidak ditemukan.")
474:     if not int(kw.get("is_active") if kw.get("is_active") is not None else 1):
475:         raise HTTPException(400, f"Kwitansi '{kw_kode}' tidak aktif.")
476:     if int(kw.get("branch_id") or 0) != int(branch_id):
477:         raise HTTPException(400, f"Kwitansi '{kw_kode}' bukan milik cabang aktif.")
478:     if kw.get("tipe") not in _KWITANSI_RECEIVABLE_TYPES:
479:         raise HTTPException(
480:             400,
481:             f"Kwitansi '{kw_kode}' bertipe '{kw.get('tipe')}' tidak dapat dilunasi sebagai piutang.",
482:         )
483:     if (kw.get("status") or "").upper() != "POSTED":
484:         raise HTTPException(
485:             400,
486:             f"Kwitansi '{kw_kode}' berstatus '{kw.get('status')}' — hanya kwitansi berstatus POSTED yang dapat dilunasi.",
487:         )
488: 
489:     paid_sen = _get_kwitansi_paid_map(c, branch_id, [kw_kode]).get(kw_kode, 0)
490:     total_sen = int(kw.get("nominal_tagihan_sen") or 0)
491:     sisa_sen = max(0, total_sen - paid_sen)
492:     if alloc_sen > sisa_sen:
493:         raise HTTPException(
494:             400,
495:             f"Alokasi ({from_sen(alloc_sen)}) melebihi sisa piutang kwitansi {kw_kode} ({from_sen(sisa_sen)}).",
496:         )
497:     return {
498:         **kw,
499:         "total_paid_sen": paid_sen,
500:         "sisa_piutang_sen": sisa_sen,
501:     }
```

### 2. `gl_engine/reports.py`, `routes/reports_api.py`, & `routes/period_routes.py`

#### `gl_engine/reports.py:1313-1325` & `1937-1969`
```python
1313:             "SELECT jh.tanggal, tle.no_dokumen AS no_invoice, "
1314:             "CASE WHEN tle.modul_sumber='contractor_billing' THEN 'CONTRACTOR_BILLING' ELSE 'CONTRACTOR_RETENTION' END AS source_type, "
1315:             "COALESCE(cu.nama, tle.partner_kode, kw.customer_kode) AS partner_nama, COALESCE(tle.npwp_saat_transaksi, cu.npwp, '') AS partner_npwp, "
1316:             "'PPN' AS kode_pajak, tle.tax_jenis_kode AS tax_jenis, "
1317:             "'' AS coa_kode, "
1318:             "tle.dpp_sen, tle.tax_nominal_sen AS pajak_sen, "
1319:             "COALESCE(tle.link_02, '') AS link_02, jh.kode AS journal_kode "
1320:             "FROM tax_ledger_entries tle "
1321:             "LEFT JOIN kwitansi kw ON kw.kode=tle.no_dokumen AND kw.branch_id=tle.branch_id "
1322:             "JOIN journal_header jh ON jh.kode=COALESCE(NULLIF(kw.journal_kode, ''), tle.link_01) "
1323:             "LEFT JOIN customers cu ON cu.kode=COALESCE(NULLIF(tle.partner_kode, ''), kw.customer_kode) "
1324:             f"WHERE tle.modul_sumber IN ('contractor_billing', 'contractor_billing_retention') AND {jh_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
```
```python
1937: def _query_period_turnover_components(
1938:     c,
1939:     *,
1940:     p_start: str,
1941:     p_end: str,
1942:     branch_id: int,
1943: ) -> dict:
1944:     """
1945:     Kueri komponen omzet yang saling eksklusif (mutually exclusive) untuk satu rentang tanggal:
1946:     1. konstruksi_dpp_sen: akrual prestasi fisik kwitansi (`bruto_prestasi_sen`, fallback `dpp_sen` untuk baris historis)
1947:        serta konstruksi_termin_dpp_sen (`dpp_sen` penagihan bersih setelah potongan DP & retensi).
1948:     2. faktur_*: dari tabel sales_invoices + sales_invoice_lines.
1949:     3. gl_standalone_sen: dari jurnal ROLE_REVENUE_MAIN yang BUKAN milik subledger sales_invoices/kwitansi
1950:        (diisolasi via source_type dan NOT EXISTS ke journal_kode subledger agar potongan DP/retensi kwitansi
1951:        tidak bocor ke omzet UMKM melalui pengurangan aritmetika).
1952:     """
1953:     kwitansi_filter = build_report_filter(
1954:         "kwitansi",
1955:         branch_id=branch_id,
1956:         start_date=p_start,
1957:         end_date=p_end,
1958:         alias="k",
1959:     )
1960:     konstr_row = c.execute(
1961:         f"SELECT "
1962:         f"  COALESCE(SUM(CASE WHEN k.bruto_prestasi_sen > 0 THEN k.bruto_prestasi_sen ELSE k.dpp_sen END), 0) AS bruto_prestasi_sen, "
1963:         f"  COALESCE(SUM(k.dpp_sen), 0) AS termin_dpp_sen "
1964:         f"FROM kwitansi k "
1965:         f"WHERE {kwitansi_filter.sql} AND (k.branch_id = ? OR ? = 0)",
1966:         kwitansi_filter.params + (branch_id, branch_id),
1967:     ).fetchone()
1968:     konstruksi_dpp_sen = int(konstr_row["bruto_prestasi_sen"] if konstr_row else 0)
1969:     konstruksi_termin_dpp_sen = int(konstr_row["termin_dpp_sen"] if konstr_row else 0)
```

#### `routes/reports_api.py:421-450` & `971-1070`
```python
421:             # Single Source of Truth Aggregator (W1-01): Omzet Subledger, GL Standalone, & Plafon 4.8M
422:             canon = compute_canonical_turnover_and_tax_base(
423:                 c,
424:                 start_date=start_date,
425:                 end_date=end_date,
426:                 branch_id=branch_id,
427:                 tax_regime=tax_regime,
428:                 entity_legal_type=entity_legal_type,
429:             )
430: 
431:             omzet_konstruksi_kwitansi_sen = canon["omzet_konstruksi_kwitansi_sen"]
432:             res["omzet_konstruksi_sen"] = canon["omzet_konstruksi_effective_sen"]
433:             res["omzet_konstruksi_bruto_sen"] = omzet_konstruksi_kwitansi_sen
434:             res["omzet_konstruksi_termin_dpp_sen"] = canon["omzet_konstruksi_termin_dpp_sen"]
435:             res["omzet_konstruksi_diskon_sen"] = 0
436:             res["akun_beban_pph_final_konstruksi"] = get_setting(c, 'akun_beban_pph_final_konstruksi')
437:             res["akun_hutang_pph_final_konstruksi"] = get_setting(c, 'akun_hutang_pph_final_konstruksi')
438: 
439:             total_sales_bruto_sen = canon["omzet_bruto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
440:             total_sales_diskon_sen = canon["omzet_diskon_faktur_sen"]
441:             total_sales_netto_sen = canon["omzet_netto_faktur_sen"] + omzet_konstruksi_kwitansi_sen
442: 
443:             res["sales_line_base_sen"] = total_sales_netto_sen
444:             res["penjualan_bruto_sen"] = total_sales_bruto_sen
445:             res["diskon_penjualan_sen"] = total_sales_diskon_sen
446:             res["penjualan_netto_sen"] = total_sales_netto_sen
447: 
448:             res["omzet_bruto_sen"] = canon["omzet_bruto_sen"]
449:             res["omzet_diskon_sen"] = canon["omzet_diskon_sen"]
450:             res["omzet_netto_sen"] = canon["omzet_netto_sen"]
```
```python
971:         proj_query = """
972:             SELECT 
973:                 COALESCE(si.cost_center, kw.cost_center) AS cost_center,
974:                 COALESCE(cc.nama, '') AS nama,
975:                 COALESCE(cc.nilai_kontrak, 0) AS nilai_kontrak,
976:                 COALESCE(SUM(pl.nominal_alokasi), 0) AS dp_applied
977:             FROM payment_in_lines pl
978:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
979:             LEFT JOIN sales_invoices si ON pl.sales_invoice_kode = si.kode
980:             LEFT JOIN kwitansi kw ON pl.link_01 = kw.kode
981:             LEFT JOIN cost_centers cc ON cc.kode = COALESCE(si.cost_center, kw.cost_center)
982:             WHERE ph.anchor_1 = 'DP'
983:               AND ph.status <> 'VOID'
984:               AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
985:               AND (si.kode IS NULL OR COALESCE(UPPER(si.status), '') <> 'VOID')
986:               AND (kw.kode IS NULL OR COALESCE(UPPER(kw.status), '') <> 'VOID')
987:               AND ph.branch_id = ?
988:               AND COALESCE(si.cost_center, kw.cost_center) IS NOT NULL
989:               AND COALESCE(si.cost_center, kw.cost_center) <> ''
990:         """
991:         proj_params = [branch_id]
992:         if customer_kode:
993:             proj_query += " AND ph.customer_kode = ?"
994:             proj_params.append(customer_kode)
995: 
996:         proj_query += " GROUP BY COALESCE(si.cost_center, kw.cost_center) ORDER BY cost_center ASC"
997:         raw_projects = rows(c.execute(proj_query, tuple(proj_params)).fetchall())
998: 
999:         invoiced_si_map = {}
1000:         invoiced_kwt_map = {}
1001:         cc_kodes = [p["cost_center"] for p in raw_projects if p.get("cost_center")]
1002:         for chunk in iter_chunks(cc_kodes, 500):
1003:             ph = ",".join("?" for _ in chunk)
1004:             si_q = f"""
1005:                 SELECT cost_center, COALESCE(SUM(total), 0) AS invoiced
1006:                 FROM sales_invoices
1007:                 WHERE cost_center IN ({ph})
1008:                   AND is_active = 1
1009:                   AND status <> 'VOID'
1010:                   AND branch_id = ?
1011:             """
1012:             si_params = list(chunk) + [branch_id]
1013:             if customer_kode:
1014:                 si_q += " AND customer_kode = ?"
1015:                 si_params.append(customer_kode)
1016:             si_q += " GROUP BY cost_center"
1017:             for r_si in rows(c.execute(si_q, tuple(si_params)).fetchall()):
1018:                 invoiced_si_map[r_si["cost_center"]] = int(r_si["invoiced"] or 0)
1019: 
1020:             kwt_q = f"""
1021:                 SELECT cost_center, COALESCE(SUM(nominal_tagihan_sen), 0) AS invoiced
1022:                 FROM kwitansi
1023:                 WHERE cost_center IN ({ph})
1024:                   AND COALESCE(is_active, 1) = 1
1025:                   AND status = 'POSTED'
1026:                   AND tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
1027:                   AND branch_id = ?
1028:             """
1029:             kwt_params = list(chunk) + [branch_id]
1030:             if customer_kode:
1031:                 kwt_q += " AND customer_kode = ?"
1032:                 kwt_params.append(customer_kode)
1033:             kwt_q += " GROUP BY cost_center"
1034:             for r_kwt in rows(c.execute(kwt_q, tuple(kwt_params)).fetchall()):
1035:                 invoiced_kwt_map[r_kwt["cost_center"]] = int(r_kwt["invoiced"] or 0)
1036: 
1037:         projects = []
1038:         for p in raw_projects:
1039:             cc_kode = p["cost_center"]
1040:             cc_nama = p["nama"]
1041:             kontrak_sen = int(p["nilai_kontrak"] or 0)
1042:             dp_applied_sen = int(p["dp_applied"] or 0)
1043: 
1044:             # Invoiced value: SUM of active sales_invoices.total + POSTED kwitansi.nominal_tagihan_sen
1045:             invoiced_si_sen = invoiced_si_map.get(cc_kode, 0)
1046:             invoiced_kwt_sen = invoiced_kwt_map.get(cc_kode, 0)
1047:             invoiced_sen = invoiced_si_sen + invoiced_kwt_sen
1048: 
1049:             # Ratios and flag
1050:             if kontrak_sen > 0:
1051:                 dp_ratio = round(dp_applied_sen / kontrak_sen, 4)
1052:                 invoiced_ratio = round(invoiced_sen / kontrak_sen, 4)
1053:                 if dp_ratio >= PROJECT_DP_HIGH_THRESHOLD:
1054:                     p_flag = PROJECT_FLAG_DP_HIGH
1055:                 else:
1056:                     p_flag = ""
1057:             else:
1058:                 dp_ratio = 0.0
1059:                 invoiced_ratio = 0.0
1060:                 p_flag = ""
1061: 
1062:             projects.append({
1063:                 "cost_center": cc_kode,
1064:                 "nama": cc_nama,
1065:                 "nilai_kontrak": from_sen(kontrak_sen),
1066:                 "dp_applied": from_sen(dp_applied_sen),
1067:                 "invoiced_value": from_sen(invoiced_sen),
1068:                 "dp_ratio": dp_ratio,
1069:                 "invoiced_ratio": invoiced_ratio,
1070:                 "flag": p_flag,
```

#### `routes/period_routes.py:505-566` (`kwt_ar_row`)
```python
505:     kwt_ar_row = c.execute("""
506:         SELECT COALESCE(SUM(kw.nominal_tagihan_sen - COALESCE((
507:             SELECT SUM(pl.nominal_alokasi)
508:             FROM payment_in_lines pl
509:             JOIN payment_in_header ph ON pl.header_kode = ph.kode
510:             LEFT JOIN journal_header jh_app
511:                    ON COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
512:                   AND jh_app.source_type = 'dp_apply'
513:                   AND jh_app.source_kode = (ph.kode || '-' || pl.link_01)
514:                   AND jh_app.branch_id = ph.branch_id
515:                   AND COALESCE(jh_app.is_active, 1) = 1
516:             WHERE pl.link_01 = kw.kode
517:               AND ph.branch_id = kw.branch_id
518:               AND UPPER(COALESCE(ph.status, '')) <> 'DRAFT'
519:               AND (
520:                   ph.status <> 'VOID'
521:                   OR EXISTS (
522:                       SELECT 1 FROM journal_header jrev_ph
523:                       WHERE jrev_ph.reversal_of_kode = ph.journal_kode
524:                         AND jrev_ph.is_void = 0
525:                         AND substr(jrev_ph.tanggal, 1, 10) > ?
526:                   )
527:               )
528:               AND NOT (
529:                   COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
530:                   OR (
531:                       COALESCE(ph.anchor_1, '') = 'DP'
532:                       AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
533:                   )
534:               )
535:               AND (
536:                   jh_app.kode IS NULL
537:                   OR COALESCE(jh_app.is_void, 0) = 0
538:                   OR EXISTS (
539:                       SELECT 1 FROM journal_header jra
540:                       WHERE jra.reversal_of_kode = jh_app.kode
541:                         AND jra.is_void = 0
542:                         AND substr(jra.tanggal, 1, 10) > ?
543:                   )
544:               )
545:               AND CASE
546:                     WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
547:                     THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
548:                     ELSE substr(ph.tanggal, 1, 10)
549:                   END <= ?
550:         ), 0)), 0) AS sisa
551:         FROM kwitansi kw
552:         WHERE kw.branch_id = ? AND COALESCE(kw.is_active, 1) = 1
553:           AND kw.status <> 'DRAFT'
554:           AND kw.tipe IN ('TERMIN', 'LANGSUNG', 'RETENSI')
555:           AND NOT (
556:               kw.status = 'VOID'
557:               AND NOT EXISTS (
558:                   SELECT 1 FROM journal_header jrev
559:                   WHERE jrev.reversal_of_kode = kw.journal_kode
560:                     AND jrev.is_void = 0
561:                     AND substr(jrev.tanggal, 1, 10) > ?
562:               )
563:           )
564:           AND substr(kw.tanggal, 1, 10) <= ?
565:     """, (period_end_date, period_end_date, period_end_date, branch_id, period_end_date, period_end_date)).fetchone()
566:     sl_ar = (int(ar_row["sisa"]) if ar_row else 0) + (int(kwt_ar_row["sisa"]) if kwt_ar_row else 0)
```

### 3. `routes/project_api.py` (FROZEN, READ-ONLY)

#### `routes/project_api.py:169-231`, `251-283`, & `341-350`
```python
169:     # 5. [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
170:     # Cek Kwitansi Termin Proyek yang masih DRAFT / memiliki sisa piutang / retensi belum dicairkan.
171:     from routes.contractor_billing_api import _KWITANSI_RECEIVABLE_TYPES, _get_kwitansi_paid_map
172: 
173:     n_kwt_draft = _scalar(
174:         c,
175:         "SELECT COUNT(*) FROM kwitansi WHERE cost_center = ? AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
176:         (cc_kode,),
177:     )
178:     if n_kwt_draft > 0:
179:         raise HTTPException(
180:             400,
181:             f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_kwt_draft} Kwitansi Proyek berstatus DRAFT.",
182:         )
183: 
184:     kwt_posted_rows = rows(
185:         c.execute(
186:             f"""
187:             SELECT kode, branch_id, nominal_tagihan_sen
188:             FROM kwitansi
189:             WHERE cost_center = ?
190:               AND COALESCE(is_active, 1) = 1
191:               AND UPPER(status) = 'POSTED'
192:               AND tipe IN ({','.join('?' for _ in _KWITANSI_RECEIVABLE_TYPES)})
193:             """,
194:             (cc_kode, *_KWITANSI_RECEIVABLE_TYPES),
195:         ).fetchall()
196:     )
197:     if kwt_posted_rows:
198:         paid_by_branch: dict = {}
199:         kwt_unpaid_cnt = 0
200:         for kr in kwt_posted_rows:
201:             bid = int(kr.get("branch_id") or 0)
202:             if bid not in paid_by_branch:
203:                 branch_kodes = [x["kode"] for x in kwt_posted_rows if int(x.get("branch_id") or 0) == bid]
204:                 paid_by_branch[bid] = _get_kwitansi_paid_map(c, bid, branch_kodes)
205:             paid_sen = int(paid_by_branch[bid].get(kr["kode"], 0))
206:             if int(kr.get("nominal_tagihan_sen") or 0) - paid_sen > 0:
207:                 kwt_unpaid_cnt += 1
208:         if kwt_unpaid_cnt > 0:
209:             raise HTTPException(
210:                 400,
211:                 f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {kwt_unpaid_cnt} Kwitansi Proyek belum lunas.",
212:             )
213: 
214:     n_kwt_ret = _scalar(
215:         c,
216:         """
217:         SELECT COUNT(*)
218:         FROM kwitansi
219:         WHERE cost_center = ?
220:           AND COALESCE(is_active, 1) = 1
221:           AND UPPER(status) = 'POSTED'
222:           AND retensi_potongan_sen > 0
223:           AND COALESCE(is_retensi_claimed, 0) = 0
224:         """,
225:         (cc_kode,),
226:     )
227:     if n_kwt_ret > 0:
228:         raise HTTPException(
229:             400,
230:             f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_kwt_ret} Kwitansi Proyek dengan saldo retensi belum dicairkan.",
231:         )
```
```python
251:         new_nilai_kontrak_sen = to_sen(b.nilai_kontrak)
252:         posted_kwt_row = c.execute(
253:             """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) AS total_posted_bruto_sen
254:                FROM kwitansi
255:                WHERE cost_center = ?
256:                  AND COALESCE(is_active, 1) = 1
257:                  AND UPPER(status) = 'POSTED'
258:                  AND tipe IN ('TERMIN', 'LANGSUNG')""",
259:             (kode.upper(),),
260:         ).fetchone()
261:         total_posted_bruto_sen = int(posted_kwt_row["total_posted_bruto_sen"] if posted_kwt_row else 0)
262:         if new_nilai_kontrak_sen < total_posted_bruto_sen:
263:             raise HTTPException(
264:                 400,
265:                 f"Nilai kontrak baru ({from_sen(new_nilai_kontrak_sen):,.2f}) tidak boleh lebih kecil dari total prestasi bruto "
266:                 f"kwitansi yang sudah POSTED ({from_sen(total_posted_bruto_sen):,.2f}). "
267:                 "Lakukan pembatalan (VOID) atau koreksi resmi pada kwitansi terkait terlebih dahulu.",
268:             )
269:         ret_claimed_cnt = _scalar(
270:             c,
271:             """SELECT COUNT(*)
272:                FROM kwitansi
273:                WHERE cost_center = ?
274:                  AND COALESCE(is_active, 1) = 1
275:                  AND UPPER(status) = 'POSTED'
276:                  AND (tipe = 'RETENSI' OR COALESCE(is_retensi_claimed, 0) = 1)""",
277:             (kode.upper(),),
278:         )
279:         if ret_claimed_cnt > 0 and new_nilai_kontrak_sen <= 0:
280:             raise HTTPException(
281:                 400,
282:                 f"Nilai kontrak proyek '{kode.upper()}' tidak boleh dinolkan karena sudah terdapat klaim retensi berstatus POSTED.",
283:             )
```
```python
341:         # Integritas Data: Cek penggunaan sebelum hapus
342:         n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.cost_center=? AND jh.is_void=0", (kode_upper,))
343:         n_pi = _scalar(c, "SELECT COUNT(*) FROM purchase_invoices WHERE cost_center=?", (kode_upper,))
344:         n_si = _scalar(c, "SELECT COUNT(*) FROM sales_invoices WHERE cost_center=?", (kode_upper,))
345:         n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE cost_center=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
346:         n_po_all = _scalar(c, "SELECT COUNT(DISTINCT po.kode) FROM purchase_orders po LEFT JOIN purchase_order_lines pol ON pol.header_kode=po.kode WHERE (po.cost_center=? OR pol.cost_center=?)", (kode_upper, kode_upper))
347:         
348:         usage = n_jnl + n_pi + n_si + n_kwt + n_po_all
349:         if usage > 0:
350:             raise HTTPException(400, f"Proyek '{kode}' tidak bisa dihapus karena sudah digunakan di {usage} transaksi.")
```

### 4. `routes/project_cash_absorption_api.py` & `routes/project_profitability_api.py`
*(Tidak membaca/membagi `nominal_tagihan_sen` di `project_cash_absorption_api.py`; hanya membaca kolom `kw.kode`, `kw.cost_center`, `kw.status`, `kw.is_active`, `kw.tanggal`, `kw.reversal_journal_kode`, `kw.void_at`.)*

#### `routes/project_cash_absorption_api.py:126-180` & `663-751`
```python
126:     kw_valid = (
127:         "COALESCE(pl.link_02, '') IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY') "
128:         "AND kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 "
129:         "AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT' "
130:         "AND (COALESCE(pl.link_02, '') <> 'KWITANSI_DP_APPLY' OR jh_app.kode IS NULL OR COALESCE(jh_app.is_void, 0) = 0"
131:     )
132:     if end_date:
133:         kw_valid += (
134:             " OR EXISTS (SELECT 1 FROM journal_header jra "
135:             "WHERE jra.reversal_of_kode = jh_app.kode AND jra.is_void = 0 "
136:             "AND COALESCE(jra.is_active, 1) = 1 AND jra.branch_id = ph.branch_id "
137:             f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
138:         )
139:         params.append(end_date)
140:     kw_valid += ")"
141:     kw_eff_void = (
142:         "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
143:         "WHERE jrk.kode = kw.reversal_journal_kode AND jrk.is_void = 0 "
144:         "AND COALESCE(jrk.is_active, 1) = 1 AND jrk.branch_id = kw.branch_id), "
145:         "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
146:     )
147:     kw_eff_date = (
148:         "CASE WHEN COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY' "
149:         "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
150:         "ELSE substr(kw.tanggal, 1, 10) END"
151:     )
152:     if end_date:
153:         kw_valid += (
154:             f" AND (UPPER(COALESCE(kw.status, '')) = 'POSTED' "
155:             f"OR (UPPER(COALESCE(kw.status, '')) = 'VOID' AND {kw_eff_void} IS NOT NULL AND {kw_eff_void} {rev_op} ?))"
156:         )
157:         kw_valid += f" AND {kw_eff_date} {cut_op} ?"
158:         params.extend([end_date, end_date])
159:     else:
160:         kw_valid += " AND UPPER(COALESCE(kw.status, '')) = 'POSTED'"
161: 
162:     sql = f"""
163:         COALESCE((
164:             SELECT SUM(pl.nominal_alokasi)
165:             FROM payment_in_lines pl
166:             LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
167:             LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
168:             LEFT JOIN journal_header jrev_si
169:                    ON si.journal_kode IS NOT NULL AND si.journal_kode <> ''
170:                   AND jrev_si.reversal_of_kode = si.journal_kode
171:                   AND jrev_si.is_void = 0 AND COALESCE(jrev_si.is_active, 1) = 1
172:                   AND jrev_si.branch_id = si.branch_id
173:             LEFT JOIN journal_header jh_app
174:                    ON jh_app.source_type = 'dp_apply'
175:                   AND jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
176:                   AND jh_app.branch_id = ph.branch_id
177:                   AND COALESCE(jh_app.is_active, 1) = 1
178:             WHERE pl.header_kode = ph.kode
179:               AND (({si_valid}) OR ({kw_valid}))
180:         ), 0)
```
```python
663: def _calc_projects_termin_in_map(
664:     c,
665:     branch_id: int,
666:     *,
667:     cc_kode: Optional[str] = None,
668:     start_date: Optional[str] = None,
669:     end_date: Optional[str] = None,
670:     end_exclusive: bool = False,
671: ) -> Dict[str, int]:
672:     """Hitung kas masuk termin non-DP per proyek dengan cut-off historis & pembalikan lintas periode (batched)."""
673:     clauses = [
674:         "COALESCE(ph.anchor_1, '') <> 'DP'",
675:         "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
676:         "ph.branch_id = ?",
677:         "COALESCE(pl.link_02, '') <> 'KWITANSI_DP_AMORTIZATION'",
678:         "COALESCE(kw.cost_center, si.cost_center) IS NOT NULL",
679:         "( (kw.kode IS NOT NULL AND COALESCE(kw.is_active, 1) = 1 AND UPPER(COALESCE(kw.status, '')) <> 'DRAFT') "
680:         "  OR (si.kode IS NOT NULL AND COALESCE(si.is_active, 1) = 1 AND UPPER(COALESCE(si.status, '')) <> 'DRAFT') )",
681:     ]
682: 
683:     if start_date is None and end_date is None:
684:         clauses.append("UPPER(ph.status) = 'POSTED'")
685:         expr = "pl.nominal_alokasi"
686:         params: list = [branch_id]
687:     elif start_date and start_date != "0001-01-01" and end_date and not end_exclusive:
688:         expr = """
689:             CASE
690:                 WHEN substr(ph.tanggal, 1, 10) >= ? AND substr(ph.tanggal, 1, 10) <= ?
691:                      AND (
692:                          UPPER(ph.status) = 'POSTED'
693:                          OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) > ?)
694:                      )
695:                 THEN pl.nominal_alokasi
696:                 WHEN substr(ph.tanggal, 1, 10) < ?
697:                      AND UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL
698:                      AND substr(jrev.tanggal, 1, 10) >= ? AND substr(jrev.tanggal, 1, 10) <= ?
699:                 THEN -pl.nominal_alokasi
700:                 ELSE 0
701:             END
702:         """
703:         params = [
704:             start_date, end_date, end_date,
705:             start_date, start_date, end_date,
706:             branch_id,
707:         ]
708:     else:
709:         cut_op = _cutoff_op(end_exclusive)
710:         rev_op = _reverse_cutoff_op(end_exclusive)
711:         expr = "pl.nominal_alokasi"
712:         params = [branch_id]
713:         if start_date:
714:             clauses.append("substr(ph.tanggal, 1, 10) >= ?")
715:             params.append(start_date)
716:         if end_date:
717:             clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
718:             clauses.append(
719:                 f"(UPPER(ph.status) = 'POSTED' "
720:                 f"OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) {rev_op} ?))"
721:             )
722:             params.extend([end_date, end_date])
723:         else:
724:             clauses.append("UPPER(ph.status) = 'POSTED'")
725: 
726:     if cc_kode:
727:         clauses.append("COALESCE(kw.cost_center, si.cost_center) = ?")
728:         params.append(cc_kode)
729: 
730:     out: Dict[str, int] = {}
731:     for r in rows(c.execute(
732:         f"""
733:         SELECT COALESCE(kw.cost_center, si.cost_center) AS cc_kode,
734:                COALESCE(SUM({expr}), 0) AS val
735:         FROM payment_in_lines pl
736:         JOIN payment_in_header ph ON ph.kode = pl.header_kode
737:         LEFT JOIN journal_header jrev
738:                ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
739:               AND jrev.reversal_of_kode = ph.journal_kode
740:               AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
741:               AND jrev.branch_id = ph.branch_id
742:         LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
743:         LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
744:         WHERE {" AND ".join(clauses)}
745:         GROUP BY COALESCE(kw.cost_center, si.cost_center)
746:         """,
747:         tuple(params),
748:     ).fetchall()):
749:         if r["cc_kode"]:
750:             out[r["cc_kode"]] = int(r["val"] or 0)
751:     return out
```

#### `routes/project_profitability_api.py:164-181`
```python
164:     # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
165:     # Tambahkan daftar kwitansi termin & retensi proyek (status='POSTED') ke rincian dokumen
166:     # di bawah key terpisah contractor_billings tanpa mengubah sales_invoices.
167:     contractor_billings = rows(c.execute(
168:         """
169:         SELECT kode, tanggal, tipe, status, dpp_sen, ppn_sen, nominal_tagihan_sen,
170:                retensi_potongan_sen, is_retensi_claimed, progres_persen, no_faktur_pajak, keterangan
171:         FROM kwitansi
172:         WHERE cost_center = ? AND status = 'POSTED' AND COALESCE(is_active, 1) = 1
173:         ORDER BY tanggal DESC, kode DESC
174:         """,
175:         (cost_center,)
176:     ).fetchall())
177:     for kw in contractor_billings:
178:         kw["total"] = from_sen(kw["nominal_tagihan_sen"])
179:         kw["dpp"] = from_sen(kw["dpp_sen"])
180:         kw["ppn"] = from_sen(kw["ppn_sen"])
181:         kw["retensi"] = from_sen(kw["retensi_potongan_sen"])
```

### 5. `TEMPLATES/kwitansi_termin_kontraktor.html` & Mapping `routes/contractor_billing_api.py`

#### `TEMPLATES/kwitansi_termin_kontraktor.html:490-537`
```html
490:   <!-- TOTAL & TERBILANG BOX -->
491:   <div class="summary-container">
492:     <div class="terbilang-cell">
493:       <div class="terbilang-card">
494:         <div class="terbilang-title">Jumlah Uang Yang Ditagihkan (Terbilang):</div>
495:         <div class="terbilang-text"># {{ calculator.terbilang }} #</div>
496:       </div>
497:       {% if custom_notes %}
498:       <div class="custom-notes">Catatan: {{ custom_notes }}</div>
499:       {% endif %}
500:     </div>
501:     <div class="totals-cell">
502:       <table class="totals-table">
503:         <tr>
504:           <td>Bruto Prestasi Fisik</td>
505:           <td class="text-right font-bold">{{ calculator.bruto_prestasi_sen|format_sen }}</td>
506:         </tr>
507:         <tr>
508:           <td>
509:             Potongan Pokok DP{% if calculator.dp_vat_share_sen is defined and calculator.dp_vat_share_sen > 0 %}<br><small style="font-size: 6.5pt; color: #475569;">Total DP {{ calculator.dp_deduction_sen|format_sen }} (PPN DP {{ calculator.dp_vat_share_sen|format_sen }} sudah disetor)</small>{% endif %}
510:           </td>
511:           <td class="text-right text-danger">
512:             -{{ (calculator.dp_base_share_sen if calculator.dp_base_share_sen is defined else calculator.dp_deduction_sen)|format_sen }}
513:           </td>
514:         </tr>
515:         <tr>
516:           <td>Potongan Retensi</td>
517:           <td class="text-right text-danger">
518:             -{{ calculator.retention_sen|format_sen }}
519:           </td>
520:         </tr>
521:         {% if calculator.ppn_sen is defined and calculator.ppn_sen > 0 %}
522:         <tr>
523:           <td>Dasar Pengenaan Pajak (DPP)</td>
524:           <td class="text-right font-bold">{{ calculator.dpp_sen|format_sen }}</td>
525:         </tr>
526:         <tr>
527:           <td>PPN {{ calculator.ppn_tarif_label or '' }} {% if document.no_faktur_pajak %}<br><small style="font-size: 6.5pt; color: #475569;">Faktur: {{ document.no_faktur_pajak }}</small>{% endif %}</td>
528:           <td class="text-right font-bold" style="color: #0369a1;">+{{ calculator.ppn_sen|format_sen }}</td>
529:         </tr>
530:         {% endif %}
531:         <tr class="grand-total">
532:           <td>TOTAL TAGIHAN TERMIN</td>
533:           <td class="text-right">{{ calculator.net_billing_sen|format_sen }}</td>
534:         </tr>
535:       </table>
536:     </div>
537:   </div>
```

#### `routes/contractor_billing_api.py:754-778` & `854-872` (`_build_receipt_context`)
```python
754:     # Baca kolom fisik tabel kwitansi secara langsung dengan fallback ke snapshot/legacy
755:     bruto_sen = int(inv_row.get("bruto_prestasi_sen") or calc.get("bruto_prestasi_sen") or inv_row.get("total_before_tax") or 0)
756:     dp_deduction_sen = int(inv_row.get("dp_potongan_sen") or calc.get("dp_deduction_sen") or 0)
757:     retention_sen = int(inv_row.get("retensi_potongan_sen") or calc.get("retention_sen") or 0)
758:     nilai_kontrak_sen = int(inv_row.get("nilai_kontrak_sen") or calc.get("nilai_kontrak_sen") or 0)
759:     progres_persen = float(inv_row.get("progres_persen") or calc.get("bobot_progres_persen") or 0.0)
760:     dp_base_share_sen = int(
761:         calc["dp_base_share_sen"]
762:         if calc.get("dp_base_share_sen") is not None
763:         else dp_deduction_sen
764:     )
765:     dp_vat_share_sen = int(calc.get("dp_vat_share_sen") or 0)
766:     dpp_sen = int(inv_row.get("dpp_sen") or inv_row.get("total_before_tax") or calc.get("dpp_sen") or (bruto_sen - dp_base_share_sen - retention_sen))
767:     ppn_sen = int(inv_row.get("ppn_sen") or inv_row.get("total_tax") or calc.get("ppn_sen") or 0)
768:     total_sen = int(inv_row.get("nominal_tagihan_sen") or inv_row.get("total") or (dpp_sen + ppn_sen))
769:     dp_mode = inv_row.get("dp_mode") or calc.get("dp_deduction_mode") or "NONE"
770:     retensi_enabled = bool(inv_row.get("retensi_enabled") if inv_row.get("retensi_enabled") is not None else calc.get("retention_enabled", False))
771:     retensi_persen = float(inv_row.get("retensi_persen") if inv_row.get("retensi_persen") is not None else calc.get("retention_persen", 0.0))
772:     ppn_enabled = bool(inv_row.get("ppn_enabled") if inv_row.get("ppn_enabled") is not None else (ppn_sen > 0 or calc.get("ppn_enabled")))
773:     ppn_tarif_bp = int(inv_row.get("tarif_bp") or calc.get("ppn_tarif_bp") or _resolve_company_ppn_tarif_bp(c, inv_row.get("tanggal")))
774:     ppn_pct = round(ppn_tarif_bp / 100, 2)
775:     ppn_tarif_label = f"{int(ppn_pct) if ppn_pct.is_integer() else ppn_pct}%"
776: 
777:     total_paid_sen = int(snapshot.get("total_paid_sen") or sum(int(r.get("nilai_sen", 0)) for r in payment_recap))
778:     remaining_contract_sen = int(snapshot.get("remaining_contract_sen") or max(0, nilai_kontrak_sen - total_paid_sen))
```
```python
854:         "calculator": {
855:             "nilai_kontrak_sen": nilai_kontrak_sen,
856:             "progres_persen": progres_persen,
857:             "bruto_prestasi_sen": bruto_sen,
858:             "dp_deduction_sen": dp_deduction_sen,
859:             "dp_base_share_sen": dp_base_share_sen,
860:             "dp_vat_share_sen": dp_vat_share_sen,
861:             "dp_deduction_mode": dp_mode,
862:             "retention_enabled": retensi_enabled,
863:             "retention_persen": retensi_persen,
864:             "retention_sen": retention_sen,
865:             "dpp_sen": dpp_sen,
866:             "ppn_enabled": ppn_enabled,
867:             "ppn_tarif_bp": ppn_tarif_bp,
868:             "ppn_tarif_label": ppn_tarif_label,
869:             "ppn_sen": ppn_sen,
870:             "net_billing_sen": total_sen,
871:             "terbilang": terbilang_rupiah(total_sen),
872:         },
```

### 6. `frontend-v2/src/pages/ContractorBillingPage.jsx` (`L2432-2477` & `L2540-2602`)
```jsx
2432:                           <td className="p-2.5 text-right font-extrabold text-[var(--color-text)]">
2433:                             <div>{formatRp(item.total_sen / 100)}</div>
2434:                             {item.status === 'POSTED' && item.tipe !== 'DP' && (
2435:                               <div className="text-[10px] font-normal text-[var(--color-muted)] font-mono mt-0.5">
2436:                                 Bayar: {formatRp((item.total_paid_sen || 0) / 100)} · Sisa:{' '}
2437:                                 <span className={(item.sisa_piutang_sen ?? item.total_sen) > 0 ? 'font-bold text-[var(--color-red)]' : 'font-bold text-[var(--color-green)]'}>
2438:                                   {formatRp((item.sisa_piutang_sen ?? item.total_sen) / 100)}
2439:                                 </span>
2440:                               </div>
2441:                             )}
2442:                           </td>
2443:                           <td className="p-2.5 text-center text-[10px] font-mono">
2444:                             {item.journal_kode ? (
2445:                               <span className="font-bold text-[var(--color-green)]">{item.journal_kode}</span>
2446:                             ) : (
2447:                               <span className="text-[var(--color-muted)] italic font-semibold">- Zero GL -</span>
2448:                             )}
2449:                           </td>
2450:                           <td className="p-2.5 text-center">
2451:                             {item.status === 'VOID' ? (
2452:                               <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)]/30">
2453:                                 VOID (Dibatalkan)
2454:                               </span>
2455:                             ) : item.journal_kode ? (
2456:                               <div className="flex flex-col items-center gap-1">
2457:                                 <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/30">
2458:                                   POSTED (Sah di GL)
2459:                                 </span>
2460:                                 {item.tipe !== 'DP' && item.payment_status && item.payment_status !== 'NONE' && (
2461:                                   <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold border ${
2462:                                     item.payment_status === 'LUNAS'
2463:                                       ? 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/30'
2464:                                       : item.payment_status === 'PARTIAL'
2465:                                         ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border-[var(--color-blue)]/30'
2466:                                         : 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/30'
2467:                                   }`}>
2468:                                     {item.payment_status === 'BELUM_LUNAS' ? 'BELUM LUNAS' : item.payment_status}
2469:                                   </span>
2470:                                 )}
2471:                               </div>
2472:                             ) : (
2473:                               <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]/40 animate-pulse">
2474:                                 DRAFT (Belum Sah)
2475:                               </span>
2476:                             )}
2477:                           </td>
```
```jsx
2540:                                 <>
2541:                                   <span className="px-2 py-0.5 text-[10px] font-bold text-[var(--color-green)] bg-[var(--color-surface)] border border-[var(--color-green)] rounded">
2542:                                     ✓ Sah di GL
2543:                                   </span>
2544:                                   {item.status === 'POSTED' && item.tipe !== 'DP' && Number(item.sisa_piutang_sen ?? item.total_sen) > 0 && (
2545:                                     <button
2546:                                       type="button"
2547:                                       onClick={() => navigate(`/sales/payments?kwitansi=${encodeURIComponent(item.kode)}`)}
2548:                                       className="px-2.5 py-1 bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/40 rounded hover:opacity-85 text-[11px] font-bold flex items-center gap-1 shadow-xs"
2549:                                       title={`Catat penerimaan pembayaran untuk kwitansi ${item.kode} (Sisa: ${formatRp((item.sisa_piutang_sen ?? item.total_sen) / 100)})`}
2550:                                     >
2551:                                       💳 Terima Pembayaran
2552:                                     </button>
2553:                                   )}
2554:                                   <button
2555:                                     type="button"
2556:                                     onClick={() => handleOpenPreview(item.kode)}
2557:                                     className="px-2.5 py-1 bg-[var(--color-blue-light)] text-[var(--color-blue)] rounded hover:opacity-80 text-[11px] font-bold flex items-center gap-1 shadow-sm"
2558:                                     title="Lihat Dokumen Kwitansi Resmi Bersih"
2559:                                   >
2560:                                     👁 Kwitansi Resmi
2561:                                   </button>
2562:                                   <button
2563:                                     type="button"
2564:                                     onClick={() => downloadReceiptPdf(item.kode)}
2565:                                     className="px-2 py-1 bg-[var(--color-surface)] border border-[var(--color-border)] text-[var(--color-text)] rounded hover:bg-[var(--color-surface-hover)] text-[11px] font-semibold flex items-center gap-1"
2566:                                     title="Unduh PDF Resmi"
2567:                                   >
2568:                                     ⬇ PDF
2569:                                   </button>
2570:                                   <button
2571:                                     type="button"
2572:                                     disabled={item.has_settlement || Boolean(item.retention_claimed_at)}
2573:                                     onClick={() => handleOpenVoidModal(item.kode)}
2574:                                     className={`px-2 py-1 rounded text-[11px] font-semibold flex items-center gap-1 shadow-xs transition ${item.has_settlement || item.retention_claimed_at
2575:                                         ? 'text-[var(--color-muted)] border border-[var(--color-border)] opacity-50 cursor-not-allowed'
2576:                                         : 'text-[var(--color-red)] border border-[var(--color-red)]/40 hover:bg-[var(--color-red-light)]'
2577:                                       }`}
2578:                                     title={
2579:                                       item.has_settlement
2580:                                         ? 'Tidak dapat dibatalkan: Kwitansi memiliki pelunasan bank aktif'
2581:                                         : item.retention_claimed_at
2582:                                           ? `Tidak dapat dibatalkan: Retensi telah dicairkan pada dokumen ${item.retention_claim_kode || ''}. Batalkan klaim retensi terlebih dahulu.`
2583:                                           : 'Batalkan Kwitansi Termin & Terbitkan Jurnal Pembalik GL'
2584:                                     }
2585:                                   >
2586:                                     🚫 Batalkan / Void
2587:                                   </button>
2588:                                   {item.retention_claimed_at ? (
2589:                                     <span className="px-2 py-0.5 text-[10px] font-semibold text-[var(--color-blue-dark)] bg-[var(--color-blue-light)] border border-[var(--color-blue)]/30 rounded" title={`Retensi telah dicairkan pada ${item.retention_claimed_at} (Klaim: ${item.retention_claim_kode || '-'})`}>
2590:                                       💎 Retensi Dicairkan
2591:                                     </span>
2592:                                   ) : item.retention_sen > 0 ? (
2593:                                     <button
2594:                                       type="button"
2595:                                       onClick={() => handleOpenRetentionModal(item)}
2596:                                       className="px-2 py-1 bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)] rounded hover:opacity-85 text-[11px] font-bold flex items-center gap-1 shadow-xs"
2597:                                       title={`Cairkan Retensi Garansi senilai ${formatRp(item.retention_sen / 100)}`}
2598:                                     >
2599:                                       💎 Cairkan Retensi
2600:                                     </button>
2601:                                   ) : null}
2602:                                 </>
```

---

### Ringkasan Faktual Titik 2
- `_derive_kwitansi_payment_status` (`routes/contractor_billing_api.py:453`) sudah mengembalikan `'LUNAS'` jika `total_sen <= 0`; `verify_kwitansi_outstanding` (`L491-496`) menghasilkan `sisa_sen = 0` dan menolak `alloc_sen > 0`, serta `list_contractor_billings` (`only_outstanding=True`, `L2646`) dan `project_api.py` (`L206`) otomatis mengecualikannya dari piutang belum lunas.
- Di `routes/sales_api.py` (`L1575-1578`), pembagian oleh `inv_total` dijaga oleh `if inv_total > 0 and inv_dpp > 0:`, sehingga tidak memicu division-by-zero bila `nominal_tagihan_sen = 0`; pelunasan kas (`nominal_alokasi <= 0`) juga ditolak di `PaymentInAllocation` (`L131`).
- Di `gl_engine/reports.py` (`L1962`), omzet konstruksi mengambil `CASE WHEN k.bruto_prestasi_sen > 0 THEN k.bruto_prestasi_sen ELSE k.dpp_sen END`, sementara `routes/reports_api.py` (`L1050-1057`) hanya membagi `dp_applied_sen / kontrak_sen` dan `invoiced_sen / kontrak_sen` dengan guard `if kontrak_sen > 0:`.
- Di `routes/contractor_billing_api.py` (`L768`), `_build_receipt_context` memakai ekspresi `inv_row.get("nominal_tagihan_sen") or inv_row.get("total") or (dpp_sen + ppn_sen)` (jika `nominal_tagihan_sen = 0`, `dpp_sen + ppn_sen` juga `0` sesuai `CHECK`, dan `terbilang_rupiah(0)` dipanggil); di UI `ContractorBillingPage.jsx` (`L2433-2439`, `L2544`), `total_sen = 0` menyembunyikan tombol `Terima Pembayaran` dan menampilkan `Sisa: Rp 0` serta badge `LUNAS`.
