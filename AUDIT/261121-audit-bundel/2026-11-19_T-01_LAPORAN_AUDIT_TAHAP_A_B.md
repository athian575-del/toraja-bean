# LAPORAN AUDIT & USULAN BEDAH KODE — TIKET T-01 (TAHAP A & B)

**Tanggal:** 2026-11-19  
**Status:** Tahap A & Tahap B Selesai (Read-Only, Belum Ada Perubahan Kode)  
**Ruang Lingkup Tiket T-01:**
1. Menutup celah *double-booking* omzet usaha/proyek & subledger pada dropdown Kas Masuk langsung (`CASH_IN_SOURCE`).
2. Menutup celah *double-booking* omzet/subledger pada fitur Quick Adjustment di Rekonsiliasi Bank.
3. Memverifikasi dan menyelaraskan teks banner halaman Kwitansi Kontraktor agar 100% sesuai dengan perilaku jurnal aktual di backend.

---

## TAHAP A — BUKTI KODE AKTUAL & DATA DB PRODUCTION (VERBATIM)

### 1. `frontend-v2/src/components/CoaSelect.jsx` & Sumber Data `/api/coa`

- `CoaSelect.jsx` mengambil daftar akun melalui `getCoaList({ is_leaf: 1, is_active: 1 })` (plus `category_id` opsional) pada **baris 9–35**, dan **tidak** memuat `settings`.
- Endpoint backend `GET /api/coa` di `routes/coa_api.py` (**baris 163–185**) mengembalikan seluruh kolom tabel `coa` (`c.*`: `id`, `kode`, `nama`, `category_id`, `parent_id`, `is_leaf`, `is_contra`, `is_active`, `keterangan`, `anchor_1`, `anchor_2`, `branch_id`, `link_01`, `link_02`) beserta `cat.nama as category_nama`, `cat.normal_balance`, `cat.report_type`, `has_journal`, dan `kode_display`:

```python
# routes/coa_api.py (L163-185)
163: @router.get("/api/coa")
164: def get_coa_list(arah: Optional[str] = None, include_inactive: bool = False):
165:     with db() as c:
166:         sql = (
167:             "SELECT c.*, cat.nama as category_nama, cat.normal_balance, cat.report_type, "
168:             "EXISTS(SELECT 1 FROM journal_lines jl WHERE jl.coa_kode = c.kode) as has_journal "
169:             "FROM coa c "
170:             "JOIN coa_categories cat ON c.category_id = cat.id "
171:             "WHERE 1=1"
172:         )
```

- Cuplikan filter `CASH_BANK`, `CASH_IN_SOURCE`, dan `CASH_OUT_ALLOCATION` di `frontend-v2/src/components/CoaSelect.jsx` (**baris 107–141**):

```jsx
107:   } else if (filterType === 'CASH_BANK') {
108:     // Hanya akun Kas dan Bank (likuiditas penerima/sumber kas)
109:     options = options.filter(c => 
110:       c.anchor_1?.startsWith('ROLE_CASH') ||
111:       c.anchor_1?.startsWith('ROLE_BANK') ||
112:       (c.report_type === 'BS' && c.normal_balance === 'D' && (
113:         c.category_id === 1 || String(c.kode).startsWith('110') || String(c.kode).startsWith('111')
114:       ))
115:     );
116:   } else if (filterType === 'CASH_IN_SOURCE') {
117:     // Sumber penerimaan Kas Masuk: Pendapatan, Piutang Usaha/Karyawan, Uang Muka Pelanggan, Titipan, Setoran Modal
118:     // Blokir mutlak Kas/Bank (agar tidak looping kas tanpa transfer mutasi) dan Beban Operasional
119:     options = options.filter(c => {
120:       const isCashBank = c.anchor_1?.startsWith('ROLE_CASH') || c.anchor_1?.startsWith('ROLE_BANK') || String(c.kode).startsWith('110') || String(c.kode).startsWith('111');
121:       if (isCashBank) return false;
122:       const isExpense = c.report_type === 'PL' && c.normal_balance === 'D';
123:       if (isExpense) return false;
124:       return (
125:         (c.report_type === 'PL' && c.normal_balance === 'K') ||
126:         (c.report_type === 'BS' && c.normal_balance === 'K') ||
127:         (c.report_type === 'BS' && (c.anchor_1?.startsWith('ROLE_RECEIVABLE') || String(c.kode).startsWith('112') || String(c.kode).startsWith('113'))) ||
128:         (c.anchor_1 === 'ROLE_EQUITY_CAPITAL' || (c.report_type === 'BS' && String(c.kode).startsWith('330')))
129:       );
130:     });
131:   } else if (filterType === 'CASH_OUT_ALLOCATION') {
132:     // Alokasi pengeluaran Kas Keluar: Beban Operasional, HPP, Pembelian Aset Tetap, Uang Muka Vendor, Pelunasan Hutang, Prive
133:     // Blokir mutlak Kas/Bank (agar tidak looping kas) dan Pendapatan
134:     options = options.filter(c => {
135:       const isCashBank = c.anchor_1?.startsWith('ROLE_CASH') || c.anchor_1?.startsWith('ROLE_BANK') || String(c.kode).startsWith('110') || String(c.kode).startsWith('111');
136:       if (isCashBank) return false;
137:       const isRevenue = c.report_type === 'PL' && c.normal_balance === 'K';
138:       if (isRevenue) return false;
139:       return true;
140:     });
141:   }
```

---

### 2. `frontend-v2/src/pages/KasMasukPage.jsx` & Jalur Backend Kas Masuk

- Status berkas: `// [FULL FROZEN FILE]` (**baris 4**).
- Pemanggilan `CoaSelect` untuk baris pertama (`idx === 0` -> `CASH_BANK`, kolom Debit) dan baris sumber penerimaan (`idx >= 1` -> `CASH_IN_SOURCE`, kolom Kredit) (**baris 519–542**):

```jsx
519:                   {form.lines.map((line, idx) => {
520:                     const isTargetLine = idx === 0;
521:                     return (
522:                       <tr key={idx} className={`border-b border-[var(--color-border)] group transition-all duration-200 ${isTargetLine ? 'bg-emerald-500/5 dark:bg-emerald-500/10' : ''}`}>
523:                         <td className="px-2 py-1.5">
524:                           <div className="flex items-center gap-1.5">
525:                             {isTargetLine ? (
526:                               <span className="text-[10px] font-bold text-emerald-700 dark:text-emerald-300 bg-emerald-500/20 px-1.5 py-0.5 rounded shrink-0" title="Akun Kas/Bank penerima dana">
527:                                 KAS/BANK
528:                               </span>
529:                             ) : (
530:                               <span className="text-[10px] font-bold text-blue-700 dark:text-blue-300 bg-blue-500/20 px-1.5 py-0.5 rounded shrink-0" title="Akun sumber penerimaan dana (Pendapatan/Piutang/DP/Modal)">
531:                                 SUMBER #{idx}
532:                               </span>
533:                             )}
534:                             <div className="flex-1 min-w-0">
535:                               <CoaSelect 
536:                                 value={line.coa_kode} 
537:                                 onChange={(v) => setLine(idx, 'coa_kode', v)}
538:                                 filterType={isTargetLine ? "CASH_BANK" : "CASH_IN_SOURCE"}
539:                               />
540:                             </div>
541:                           </div>
542:                         </td>
```

- `KasMasukPage.jsx` **tidak** memuat `coa` maupun `settings`; penyimpanan memanggil `createCashTransaction(body)` (`frontend-v2/src/api/cash.js:33`) -> `POST /api/transactions` (`routes/transactions_api.py:334-375`) -> `write_journal(c, payload)` (`core/journal_service.py:73-75`).
- Pada `core/journal_service.py` (**baris 404–466**), `_validate()` hanya memanggil `_check_cash_outward_guard` untuk `modul == 'KK'`, dan **belum ada** guard serupa untuk `modul == 'KM'`.

---

### 3. `core/reconciliation_service.py` & `frontend-v2/src/pages/BankReconciliationPage.jsx`

- Fungsi `execute_quick_adjustment` di `core/reconciliation_service.py` (**baris 446–587**), dipanggil oleh `POST /api/bank-lines/{bank_line_kode}/quick-adjust` (`banking/routes/bank_api_router.py:814-835`):

```python
# core/reconciliation_service.py (L493-558)
493:         # 3. Validasi contra_coa ada dan aktif
494:         target_coa = c.execute(
495:             "SELECT kode, nama FROM coa WHERE kode=? AND is_active=1",
496:             (contra_coa,),
497:         ).fetchone()
498:         if not target_coa:
499:             raise ValueError(f"COA lawan {contra_coa} tidak ditemukan atau tidak aktif.")
500: 
501:         # 4. Buat JournalPayload untuk write_journal
502:         from core.journal_service import JournalPayload, JournalLine, write_journal
503:         from core.money import from_sen
504:         from core.numbering import generate_kode
505: 
506:         jh_kode = generate_kode(c, "journal", transaction_date=bank_line["tanggal"])
507:         memo = _clean_text(keterangan) or bank_line["keterangan"] or f"Penyesuaian rekonsiliasi {kode}"
508:         nominal_dec = from_sen(bank_line["nominal"])
509: 
510:         # Bank arah CR = Uang Masuk ke Bank (Bank DEBIT, Pendapatan/Lawan KREDIT)
511:         # Bank arah DB = Uang Keluar dari Bank (Beban/Lawan DEBIT, Bank KREDIT)
```

- Tidak ada validasi `is_leaf`, `is_contra`, self-contra (`contra_coa == bank_line["bank_coa_kode"]`), maupun pembatasan taksonomi (`anchor_1`, `report_type`, `normal_balance`) sesuai arah `CR`/`DB`.
- Di UI `BankReconciliationPage.jsx`:
  - **Baris 118–146:** memuat `getCoaList({ is_leaf: 1, is_active: 1 })`, membentuk `coaOptions` tanpa filter taksonomi/arah (`L127-129`), serta menebak preset via regex nama (`L136-146`):
```jsx
127:   const coaOptions = useMemo(() => {
128:     return coaList.filter((c) => Number(c.is_leaf) === 1 && Number(c.is_active) === 1);
129:   }, [coaList]);
...
136:   const adminCoa = useMemo(() => {
137:     return coaOptions.find((c) => /administrasi.*bank|biaya.*bank|beban.*bank/i.test(c.nama));
138:   }, [coaOptions]);
140:   const taxCoa = useMemo(() => {
141:     return coaOptions.find((c) => /pajak.*bunga|pph.*bunga/i.test(c.nama));
142:   }, [coaOptions]);
144:   const interestCoa = useMemo(() => {
145:     return coaOptions.find((c) => /jasa.*giro|pendapatan.*bunga|bunga.*bank/i.test(c.nama));
146:   }, [coaOptions]);
```
  - **Baris 1123–1134:** `<select>` menampilkan seluruh `coaOptions` tanpa filter.

---

### 4. `routes/contractor_billing_api.py` (`post_contractor_billing`)

- `create_contractor_billing` (**baris 918–1156**) menyimpan dokumen awal berstatus `DRAFT` (`DFT-KWT-...`) secara *off-balance sheet* (belum menulis GL).
- `post_contractor_billing` (**baris 1382–1655**) **membentuk jurnal akrual GL penuh** (`modul="PJ"`, `source_type="kwitansi"`, nomor resmi `KWT-...`):

```python
# routes/contractor_billing_api.py (L1475-1564)
1482:         journal_lines = [
1483:             JournalLine(
1484:                 coa_kode=akun_piutang,
1485:                 debit=from_sen(total_billing_sen),
1486:                 keterangan=f"Hak Tagih Piutang Kwitansi Netto: {kode}",
1487:                 customer_kode=inv["customer_kode"],
1488:                 cost_center=inv["cost_center"],
1489:             )
1490:         ]
1492:         if dp_deduction_sen > 0 and akun_dp:
1493:             if total_dp_base_share > 0:
1494:                 journal_lines.append(
1495:                     JournalLine(
1496:                         coa_kode=akun_dp,
1497:                         debit=from_sen(total_dp_base_share),
1498:                         keterangan=f"Amortisasi Potongan DP Kwitansi (pokok): {kode}",
...
1504:         if retention_sen > 0 and akun_retensi:
1505:             journal_lines.append(
1506:                 JournalLine(
1507:                     coa_kode=akun_retensi,
1508:                     debit=from_sen(retention_sen),
1509:                     keterangan=f"Piutang Retensi Garansi Kwitansi: {kode}",
...
1515:         journal_lines.append(
1516:             JournalLine(
1517:                 coa_kode=revenue_coa,
1518:                 kredit=from_sen(bruto_sen),
1519:                 keterangan=f"Pengakuan Pendapatan Prestasi Fisik Proyek: {kode}",
...
1525:         if ppn_sen > 0 and akun_ppn:
1526:             journal_lines.append(
1527:                 JournalLine(
1528:                     coa_kode=akun_ppn,
1529:                     kredit=from_sen(ppn_sen),
1530:                     keterangan=f"Utang PPN Keluaran Kwitansi: {kode}",
...
1545:         official_kode = generate_kode(c, "kwitansi", transaction_date=inv["tanggal"])
1548:         jnl_kode = write_journal(
1549:             c,
1550:             JournalPayload(
1551:                 tanggal=inv["tanggal"],
1552:                 no_dokumen=generate_kode(c, "journal", transaction_date=inv["tanggal"]),
1553:                 modul="PJ",
1554:                 keterangan=f"Sahkan Kwitansi Termin: {official_kode} (Draf: {kode}) — {inv['keterangan'] or cc.get('nama', '')}",
1555:                 source_type="kwitansi",
1556:                 source_kode=official_kode,
```

---

### 5. `frontend-v2/src/pages/ContractorBillingPage.jsx` (Banner Status Jurnal)

- Pada Card 3 Ringkasan Penagihan (**baris 1677–1688**):

```jsx
1677:                   <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2.5">
1678:                     <h2 className="text-sm font-extrabold text-[var(--color-text)] uppercase tracking-wider flex items-center gap-1.5">
1679:                       <span>💰</span> Ringkasan Penagihan
1680:                     </h2>
1681:                     <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-[var(--color-green-light)] text-[var(--color-green)]">
1682:                       ZERO Jurnal GL (Aman)
1683:                     </span>
1684:                   </div>
1685: 
1686:                   <div className="p-2.5 bg-[var(--color-blue-light)] text-[var(--color-blue)] border border-[var(--color-blue)]/20 rounded-lg text-xs leading-relaxed">
1687:                     🛡️ <strong>Dokumen Penagihan Administratif:</strong> Menerbitkan kwitansi ini murni berfungsi sebagai permohonan pembayaran resmi ke klien/owner. Sistem sama sekali <em>tidak membukukan jurnal pendapatan</em> ke Buku Besar (GL) atau Laporan Laba Rugi, sehingga 100% aman dari risiko salah klik. Pendapatan/kas riil dicatat saat dana masuk di modul Bank.
1688:                   </div>
```

- Banner tersebut bertentangan langsung dengan `post_contractor_billing`, karena pengesahan kwitansi (`POSTED`) **membukukan pendapatan akrual & piutang usaha ke GL**, sedangkan yang bersifat *Zero GL* hanyalah dokumen `DRAFT` (`DFT-KWT-...`).

---

### 6. Data Aktual DB Production (Query Read-Only via `core.db_adapter.db()`)

Seluruh akun leaf aktif (`is_active = 1 AND is_leaf = 1`) di DB Production memiliki kolom `anchor_1` terisi 100% (tidak ada `NULL`).

#### A. Ringkasan Nilai Unik `(report_type, normal_balance, anchor_1, is_contra)`

| Kategori | `report_type` | `normal_balance` | `anchor_1` | `is_contra` | Jumlah |
|---|---|---|---|---|---|
| Aset | `BS` | `D` | `ROLE_ACCUM_AMORT` | 1 | 1 |
| Aset | `BS` | `D` | `ROLE_ACCUM_DEPR` | 1 | 3 |
| Aset | `BS` | `D` | `ROLE_ADVANCE_EMPLOYEE` | 0 | 2 |
| Aset | `BS` | `D` | `ROLE_ADVANCE_OWNER` | 0 | 1 |
| Aset | `BS` | `D` | `ROLE_BANK_ACCOUNT` | 0 | 2 |
| Aset | `BS` | `D` | `ROLE_CASH_PHYSICAL` | 0 | 2 |
| Aset | `BS` | `D` | `ROLE_CLEARING_BANK` | 0 | 1 |
| Aset | `BS` | `D` | `ROLE_CONTRA_ASSET` | 1 | 3 |
| Aset | `BS` | `D` | `ROLE_FIXED_ASSET` | 0 | 3 |
| Aset | `BS` | `D` | `ROLE_INTANGIBLE_ASSET` | 0 | 1 |
| Aset | `BS` | `D` | `ROLE_INVENTORY` | 0 | 4 |
| Aset | `BS` | `D` | `ROLE_INVENTORY_WIP` | 0 | 1 |
| Aset | `BS` | `D` | `ROLE_LONG_INVESTMENT` | 0 | 3 |
| Aset | `BS` | `D` | `ROLE_PREPAID_EXPENSE` | 0 | 1 |
| Aset | `BS` | `D` | `ROLE_PREPAYMENT_VENDOR` | 0 | 2 |
| Aset | `BS` | `D` | `ROLE_RECEIVABLE_RETENTION` | 0 | 1 |
| Aset | `BS` | `D` | `ROLE_RECEIVABLE_TRADE` | 0 | 1 |
| Aset | `BS` | `D` | `ROLE_SECURITY_DEPOSIT` | 0 | 2 |
| Aset | `BS` | `D` | `ROLE_SHORT_INVESTMENT` | 0 | 3 |
| Aset | `BS` | `D` | `ROLE_TAX_PREPAID` | 0 | 3 |
| Liabilitas | `BS` | `K` | `ROLE_BPJS_PAYABLE` | 0 | 6 |
| Liabilitas | `BS` | `K` | `ROLE_CUSTOMER_DP` | 0 | 1 |
| Liabilitas | `BS` | `K` | `ROLE_LOAN_PAYABLE` | 0 | 2 |
| Liabilitas | `BS` | `K` | `ROLE_PAYABLE_OTHER` | 0 | 2 |
| Liabilitas | `BS` | `K` | `ROLE_PAYABLE_RETENTION` | 0 | 1 |
| Liabilitas | `BS` | `K` | `ROLE_PAYABLE_TRADE` | 0 | 1 |
| Liabilitas | `BS` | `K` | `ROLE_PAYROLL_PAYABLE` | 0 | 1 |
| Liabilitas | `BS` | `K` | `ROLE_SECURITY_DEPOSIT` | 0 | 2 |
| Liabilitas | `BS` | `K` | `ROLE_TAX_PAYABLE` | 0 | 7 |
| Liabilitas | `BS` | `K` | `ROLE_WAGE_PAYABLE` | 0 | 1 |
| Ekuitas | `BS` | `K` | `ROLE_EQUITY_CAPITAL` | 0 | 1 |
| Ekuitas | `BS` | `K` | `ROLE_EQUITY_CURRENT` | 0 | 1 |
| Ekuitas | `BS` | `K` | `ROLE_EQUITY_PRIVE` | 1 | 2 |
| Ekuitas | `BS` | `K` | `ROLE_EQUITY_RETAINED` | 0 | 1 |
| Pendapatan | `PL` | `K` | `ROLE_REVENUE_MAIN` | 0 | 8 |
| Pendapatan | `PL` | `K` | `ROLE_REVENUE_OTHER` | 0 | 7 |
| HPP / Beban Pokok | `PL` | `D` | `ROLE_COGS` | 0 | 18 |
| Beban Operasional | `PL` | `D` | `ROLE_EXPENSE_CONTRA` | 1 | 1 |
| Beban Operasional | `PL` | `D` | `ROLE_EXPENSE_OPERATIONAL` | 0 | 32 |
| Beban Operasional | `PL` | `D` | `ROLE_EXPENSE_OTHER` | 0 | 13 |

#### B. Detail Kelompok Akun Kunci di DB Production

- **Pendapatan (`4xxx`, `PL` / `K`, `is_contra = 0`):**
  - `ROLE_REVENUE_MAIN` (8 akun): `4400010` Pendapatan Konstruksi / Fit-Out, `4400011` Pendapatan Jasa Desain Arsitektur, `4400012` Pendapatan Jasa Pengawasan (Supervisi), `4410010` Penjualan Kabinet & Furniture Custom, `4410011` Penjualan Kusen & Pintu Custom, `4410012` Penjualan Perkakas, Material & Perlengkapan Retail, `4410013` Penjualan Furniture Lepas & Produk Standar, `4410014` non alokasi.
  - `ROLE_REVENUE_OTHER` (7 akun): `4420010` Pendapatan Bunga Bank, `4420011` Pendapatan Lain-lain, `4420012` Laba Pelepasan Aset Tetap, `4420013` Pendapatan Denda dari Subkontraktor, `4420014` Klaim Asuransi Diterima, `4420015` Pendapatan Bunga & Bagi Hasil Investasi, `4420016` Laba Penjualan Investasi.
- **Piutang/Uang Muka/Utang Subledger (`BS`):**
  - Piutang subledger: `1120010` Piutang Usaha (`ROLE_RECEIVABLE_TRADE`), `1130010` Piutang Retensi Proyek (`ROLE_RECEIVABLE_RETENTION`).
  - Kasbon/Kas Kecil subledger: `1125010` Piutang Kasbon (`ROLE_ADVANCE_EMPLOYEE`), `1125020` Dana Kerja / Uang Muka Operasional (`ROLE_ADVANCE_EMPLOYEE`).
  - Utang & DP subledger: `2200010` Hutang Usaha (`ROLE_PAYABLE_TRADE`), `2220010` Uang Muka Pelanggan (`ROLE_CUSTOMER_DP`), `2260010` Hutang Retensi Subkontraktor (`ROLE_PAYABLE_RETENTION`), `2230010..2230016` Utang Pajak (`ROLE_TAX_PAYABLE`), `2240010..2240017` Utang Gaji/Upah/BPJS (`ROLE_PAYROLL_PAYABLE`, `ROLE_WAGE_PAYABLE`, `ROLE_BPJS_PAYABLE`).
  - Non-subledger sah untuk kas masuk: `2250010`/`2250011` Hutang Bank (`ROLE_LOAN_PAYABLE`), `2270010`/`2270011` Jaminan Diterima (`ROLE_SECURITY_DEPOSIT`), `2280010` Titipan Dana Non-Usaha (`ROLE_PAYABLE_OTHER`), `2290010` Hutang kepada Pemilik (`ROLE_PAYABLE_OTHER`).
- **Ekuitas (`BS` / `K`):**
  - `3300010` Modal Pemilik (`ROLE_EQUITY_CAPITAL`, `is_contra = 0`)
  - `3300012` Laba (Rugi) Tahun Berjalan (`ROLE_EQUITY_CURRENT`, `is_contra = 0`)
  - `3300013` Saldo Laba Ditahan (`ROLE_EQUITY_RETAINED`, `is_contra = 0`)
  - `3310010` PRIVE CASH & `3310011` PRIVE Aneka Tagihan (`ROLE_EQUITY_PRIVE`, `is_contra = 1`)
- **Biaya Admin / Pajak Bunga / Bunga Pinjaman Bank (`PL` / `D`):**
  - `6660011` Beban Administrasi Bank (`ROLE_EXPENSE_OPERATIONAL`, `is_contra = 0`)
  - `6660015` Beban PPh Final Bunga Bank (`ROLE_EXPENSE_OPERATIONAL`, `is_contra = 0`)
  - `6670010` Beban Bunga Pinjaman Bank (`ROLE_EXPENSE_OTHER`, `is_contra = 0`)
  - `6670024` Selisih Persediaan / Pembulatan Stock Opname (`ROLE_EXPENSE_OTHER`, `is_contra = 0`)
- **`settings` & `bank_accounts`:**
  - `settings` menyimpan mapping dinamis `akun_kas`, `akun_kas_kecil`, `akun_kasbon_employee`, `akun_kasbon_tk`, `akun_piutang`, `akun_piutang_retensi`, `akun_uang_muka_customer`, `akun_hutang`, `akun_pendapatan_utama`, `akun_pendapatan_proyek`, `akun_pendapatan_lain`, `akun_modal_pemilik`, `akun_prive_pemilik`, `akun_laba_ditahan`, `akun_laba_rugi_tahun_berjalan`, dll., tetapi **belum memiliki** key khusus untuk biaya admin bank, pendapatan bunga bank, atau pajak bunga bank.
  - `bank_accounts` memiliki 1 rekening aktif (`BNKRMB-BCA001` -> `1110010`).

---

## TAHAP B — LAPORAN TEMUAN & USULAN BEDAH KODE (DIFF)

### Bagian 1: Temuan Sampingan & Pelanggaran PSAK / ERP Modern

1. **Hardcode Prefix Angka COA di `frontend-v2/src/components/CoaSelect.jsx`:**
   - **Lokasi:** `L113` (`CASH_BANK`), `L120`, `L127`, `L128` (`CASH_IN_SOURCE`), `L135` (`CASH_OUT_ALLOCATION`).
   - **Dampak:** Mengandalkan prefix string kode (`'110'`, `'111'`, `'112'`, `'113'`, `'330'`) dan `category_id === 1`. Di `L128`, prefix `'330'` ikut meloloskan `Laba Tahun Berjalan` dan `Saldo Laba Ditahan` (melanggar hukum tutup buku PSAK); di `L127`, prefix `'112'` ikut meloloskan akun kontra aset (`is_contra = 1`) seperti `Cadangan Kerugian Piutang` dan `Cadangan Kerugian Kasbon`.
2. **Ketiadaan Guard Backend untuk Kas Masuk (`modul == 'KM'`) & Hardcode di `_check_cash_outward_guard`:**
   - **Lokasi:** `core/journal_service.py` (`L404-466`) & `routes/transactions_api.py` (`L334-375`).
   - **Dampak:** `_validate()` hanya memvalidasi `modul == 'KK'`, dan `_check_cash_outward_guard` masih memakai hardcode `'11000%'` / `'11100%'` (`L443-445`). Untuk `modul == 'KM'`, backend menerima sembarang baris kredit maupun pembalikan arah kas tanpa penolakan.
3. **Forced PDF Download pada Tombol Preview di `KasMasukPage.jsx`:**
   - **Lokasi:** `frontend-v2/src/pages/KasMasukPage.jsx` (`L141-151`) & `frontend-v2/src/api/cash.js` (`L35-39`).
   - **Dampak:** `handlePreview()` memanggil `previewCashReceipt` -> `downloadFile(...)` yang memaksa unduh berkas `*-PREVIEW.pdf`, melanggar kontrak *Screen-First Preview* (meski `CashDocumentPreviewModal` sudah tersedia di `L379`).
4. **Regex Tebakan Nama Akun & Ketidakcocokan Properti Laporan di `BankReconciliationPage.jsx`:**
   - **Lokasi:** `frontend-v2/src/pages/BankReconciliationPage.jsx` (`L136-146` untuk regex `adminCoa`/`taxCoa`/`interestCoa`; `L239-275` untuk tab laporan).
   - **Dampak:** Preset tombol mengandalkan tebakan nama COA; tab Laporan membaca key `bank_masuk`, `bank_keluar`, `gl_debet`, `gl_kredit`, `bank_keterangan`, `gl_journal_kode`, `gl_contra_coa`, sedangkan backend `get_reconciliation_report` (`core/reconciliation_service.py:1105-1127`) mengembalikan `nominal_bank`, `nominal_buku`, `keterangan_bank`, `matched_journal_kode`, `contra_coa_kode`, `tipe_mutasi`.
5. **Bug Universal COA & Hardcode `void_by` di `core/reconciliation_service.py`:**
   - **Lokasi:** `core/reconciliation_service.py` (`L1004` pada `_find_contra_coa` memakai `AND c.branch_id = jl.branch_id`; `L668` pada `execute_unmatch` men-hardcode `void_by="system"`).
   - **Dampak:** Nama contra COA gagal ter-resolve di node Cabang (melanggar kontrak Universal COA), dan audit trail unmatch tidak merekam user pelaksana.
6. **Ketidaksesuaian Info & Filter Cabang di Modul Kwitansi Kontraktor:**
   - **Lokasi:** `frontend-v2/src/pages/ContractorBillingPage.jsx` (`L649` menyebut nomor resmi `SI-XXXX-XXXX` alih-alih `KWT-...`; `L2533` membaca `coa_revenue_kode` yang tidak ada di payload backend `resolved_revenue_coa` di `contractor_billing_api.py:875`), serta `routes/contractor_billing_api.py` (`L758-770` & `L819-828` tidak memfilter `branch_id` pada `dp_payments` dan `billed_termin_rows`).

---

### Bagian 2: Perbandingan `[KODE SAAT INI]` vs `[USULAN KODE PERBAIKAN]` (3 Target T-01)

#### Target 1: `CoaSelect.jsx` (`CASH_IN_SOURCE`) + Guard Backend `modul == 'KM'` (`core/journal_service.py`)

**Alasan PSAK & ERP:**
- Pendapatan usaha/proyek (`ROLE_REVENUE_MAIN`) wajib diakui melalui modul Penjualan/Kwitansi/POS agar akrual, PPN, HPP/persediaan, subledger piutang, dan plafon kontrak konsisten (bebas *double-booking*).
- Akun kontrol subledger (`ROLE_RECEIVABLE_TRADE`, `ROLE_RECEIVABLE_RETENTION`, `ROLE_CUSTOMER_DP`, `ROLE_PAYABLE_TRADE`, `ROLE_PAYABLE_RETENTION`, `ROLE_TAX_PAYABLE`, `ROLE_PAYROLL_PAYABLE`, `ROLE_WAGE_PAYABLE`, `ROLE_BPJS_PAYABLE`, `ROLE_ADVANCE_EMPLOYEE`) wajib bergerak via modul transaksinya.
- Kas Masuk manual tetap mengizinkan sumber sah non-operasional & non-subledger: `ROLE_REVENUE_OTHER`, `ROLE_EQUITY_CAPITAL`, `ROLE_LOAN_PAYABLE`, `ROLE_PAYABLE_OTHER`, `ROLE_SECURITY_DEPOSIT` (serta `ROLE_ADVANCE_OWNER` dan `ROLE_SHORT_INVESTMENT` — *lihat Bagian 3*).

**1A. Frontend (`frontend-v2/src/components/CoaSelect.jsx` — `L116-130`):**

`[KODE SAAT INI]`
```jsx
  } else if (filterType === 'CASH_IN_SOURCE') {
    // Sumber penerimaan Kas Masuk: Pendapatan, Piutang Usaha/Karyawan, Uang Muka Pelanggan, Titipan, Setoran Modal
    // Blokir mutlak Kas/Bank (agar tidak looping kas tanpa transfer mutasi) dan Beban Operasional
    options = options.filter(c => {
      const isCashBank = c.anchor_1?.startsWith('ROLE_CASH') || c.anchor_1?.startsWith('ROLE_BANK') || String(c.kode).startsWith('110') || String(c.kode).startsWith('111');
      if (isCashBank) return false;
      const isExpense = c.report_type === 'PL' && c.normal_balance === 'D';
      if (isExpense) return false;
      return (
        (c.report_type === 'PL' && c.normal_balance === 'K') ||
        (c.report_type === 'BS' && c.normal_balance === 'K') ||
        (c.report_type === 'BS' && (c.anchor_1?.startsWith('ROLE_RECEIVABLE') || String(c.kode).startsWith('112') || String(c.kode).startsWith('113'))) ||
        (c.anchor_1 === 'ROLE_EQUITY_CAPITAL' || (c.report_type === 'BS' && String(c.kode).startsWith('330')))
      );
    });
```

`[USULAN KODE PERBAIKAN]` *(Zero Hardcode, berbasis `anchor_1`, `report_type`, `normal_balance`, `is_contra`)*
```jsx
  } else if (filterType === 'CASH_IN_SOURCE') {
    // Sumber penerimaan Kas Masuk sah (PSAK & integritas subledger):
    // Hanya pendapatan non-operasional, setoran modal, pinjaman/titipan/jaminan non-subledger,
    // serta pengembalian uang muka pemilik / pencairan investasi jangka pendek.
    // Blokir Kas/Bank, Pendapatan Usaha/Proyek (ROLE_REVENUE_MAIN), seluruh subledger AR/AP/DP/Tax/Payroll/Kasbon,
    // laba ditahan/berjalan, prive, beban, dan akun kontra.
    const ALLOWED_CASH_IN_ROLES = new Set([
      'ROLE_REVENUE_OTHER',
      'ROLE_EQUITY_CAPITAL',
      'ROLE_LOAN_PAYABLE',
      'ROLE_PAYABLE_OTHER',
      'ROLE_SECURITY_DEPOSIT',
      'ROLE_ADVANCE_OWNER',
      'ROLE_SHORT_INVESTMENT',
    ]);
    options = options.filter((c) => {
      if (Number(c.is_contra || 0) !== 0) return false;
      const a1 = c.anchor_1 || '';
      if (!ALLOWED_CASH_IN_ROLES.has(a1)) return false;
      if (a1 === 'ROLE_REVENUE_OTHER') {
        return c.report_type === 'PL' && c.normal_balance === 'K';
      }
      if (a1 === 'ROLE_EQUITY_CAPITAL' || a1 === 'ROLE_LOAN_PAYABLE' || a1 === 'ROLE_PAYABLE_OTHER') {
        return c.report_type === 'BS' && c.normal_balance === 'K';
      }
      if (a1 === 'ROLE_SECURITY_DEPOSIT') {
        return c.report_type === 'BS';
      }
      if (a1 === 'ROLE_ADVANCE_OWNER' || a1 === 'ROLE_SHORT_INVESTMENT') {
        return c.report_type === 'BS' && c.normal_balance === 'D';
      }
      return false;
    });
```

**1B. Backend (`core/journal_service.py` — di `_validate()` `L405`):**

`[KODE SAAT INI]` (`L404-406`)
```python
        _check_coa_lines(c, payload.lines)
        _check_cash_outward_guard(c, payload)
```

`[USULAN KODE PERBAIKAN]` *(Menambahkan `_check_cash_inward_guard(c, payload)` dengan ANSI-SQL `COALESCE` & tanpa hardcode kode akun)*
```python
        _check_coa_lines(c, payload.lines)
        _check_cash_outward_guard(c, payload)
        _check_cash_inward_guard(c, payload)
```
Dengan helper baru:
```python
def _check_cash_inward_guard(c, payload: JournalPayload) -> None:
    """
    Guardrail Kas Masuk (KM):
    1. Minimal satu baris Kas/Bank di posisi DEBIT; Kas/Bank dilarang di posisi KREDIT.
    2. Baris KREDIT (sumber) dilarang menggunakan akun omzet utama/proyek atau akun kontrol subledger.
    Reversal entry dikecualikan.
    """
    if (payload.modul or '').strip().upper() != 'KM':
        return
    if (
        (payload.source_type or '').strip().lower() == 'reversal'
        or payload.reversal_of_kode
        or (payload.no_dokumen or '').startswith('REV-')
    ):
        return

    ba_rows = c.execute(
        "SELECT coa_kode FROM bank_accounts WHERE is_active = 1 AND coa_kode IS NOT NULL"
    ).fetchall()
    kas_bank_set = {r['coa_kode'] for r in ba_rows if r['coa_kode']}
    sett_kas = c.execute("SELECT value FROM settings WHERE key = 'akun_kas'").fetchone()
    if sett_kas and sett_kas['value']:
        kas_bank_set.add(sett_kas['value'])

    protected_keys = (
        'akun_pendapatan_utama', 'akun_pendapatan_proyek',
        'akun_piutang', 'akun_piutang_retensi', 'akun_uang_muka_customer',
        'akun_hutang', 'akun_kasbon_employee', 'akun_kasbon_tk',
        'akun_laba_ditahan', 'akun_laba_rugi_tahun_berjalan',
    )
    placeholders_k = ','.join(['?'] * len(protected_keys))
    prot_rows = c.execute(
        f"SELECT value FROM settings WHERE key IN ({placeholders_k}) AND COALESCE(value, '') <> ''",
        protected_keys,
    ).fetchall()
    protected_coa_set = {r['value'] for r in prot_rows if r['value']}

    unique_coas = list({l.coa_kode for l in payload.lines if l.coa_kode})
    placeholders_c = ','.join(['?'] * len(unique_coas))
    coa_meta = {
        r['kode']: r
        for r in c.execute(
            f"SELECT c.kode, c.nama, COALESCE(c.anchor_1, '') AS anchor_1, c.is_contra, "
            f"cat.report_type, cat.normal_balance "
            f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
            f"WHERE c.kode IN ({placeholders_c})",
            tuple(unique_coas),
        ).fetchall()
    }

    ALLOWED_SOURCE_ROLES = {
        'ROLE_REVENUE_OTHER', 'ROLE_EQUITY_CAPITAL',
        'ROLE_LOAN_PAYABLE', 'ROLE_PAYABLE_OTHER',
        'ROLE_SECURITY_DEPOSIT', 'ROLE_ADVANCE_OWNER', 'ROLE_SHORT_INVESTMENT',
    }
    CASH_BANK_ROLES = {'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT'}

    has_kas_debit = False
    for line in payload.lines:
        meta = coa_meta.get(line.coa_kode)
        if not meta:
            continue
        is_cash_bank = (line.coa_kode in kas_bank_set) or (meta['anchor_1'] in CASH_BANK_ROLES)
        if is_cash_bank:
            if line.kredit > from_sen(0):
                raise HTTPException(
                    400,
                    "Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.",
                )
            if line.debit > from_sen(0):
                has_kas_debit = True
            continue

        if line.kredit > from_sen(0):
            if (
                line.coa_kode in protected_coa_set
                or int(meta['is_contra'] or 0) != 0
                or meta['anchor_1'] not in ALLOWED_SOURCE_ROLES
            ):
                raise HTTPException(
                    400,
                    f"Validasi Kas Masuk Gagal: Akun '{line.coa_kode} — {meta['nama']}' "
                    f"tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.",
                )

    if not has_kas_debit:
        raise HTTPException(
            400,
            "Validasi Kas Masuk Gagal: Transaksi Kas Masuk wajib mendebet setidaknya satu Akun Kas/Bank.",
        )
```

---

#### Target 2: `core/reconciliation_service.py` (`execute_quick_adjustment`) + Sinkronisasi UI `BankReconciliationPage.jsx`

**Alasan PSAK & ERP:**
- Quick Adjustment rekonsiliasi bank hanya sah untuk penyesuaian perbankan/rekonsiliasi (jasa giro/bunga bank, biaya administrasi bank, pajak atas bunga bank, selisih pembulatan bank).
- Menolak mutlak seluruh akun Neraca (`BS`: Kas/Bank, Piutang Usaha/Retensi, Uang Muka Pelanggan, Hutang Usaha/Pajak/Gaji, Ekuitas), HPP (`ROLE_COGS`), dan Pendapatan Usaha/Proyek (`ROLE_REVENUE_MAIN`), sekaligus memastikan kesesuaian arah mutasi (`CR` -> `PL/K` `ROLE_REVENUE_OTHER`, `DB` -> `PL/D` `ROLE_EXPENSE_OPERATIONAL`/`ROLE_EXPENSE_OTHER`).

**2A. Backend (`core/reconciliation_service.py` — `L493-499`):**

`[KODE SAAT INI]`
```python
        # 3. Validasi contra_coa ada dan aktif
        target_coa = c.execute(
            "SELECT kode, nama FROM coa WHERE kode=? AND is_active=1",
            (contra_coa,),
        ).fetchone()
        if not target_coa:
            raise ValueError(f"COA lawan {contra_coa} tidak ditemukan atau tidak aktif.")
```

`[USULAN KODE PERBAIKAN]` *(ANSI-SQL portabel `COALESCE`, zero hardcode)*
```python
        # 3. Validasi contra_coa: aktif, leaf, non-contra, bukan rekening bank sendiri,
        # dan sesuai arah mutasi untuk penyesuaian rekonsiliasi bank (anti double-booking omzet/subledger).
        if contra_coa == bank_line["bank_coa_kode"]:
            raise ValueError("COA lawan tidak boleh sama dengan COA rekening bank yang direkonsiliasi.")

        target_coa = c.execute(
            "SELECT c.kode, c.nama, c.is_leaf, c.is_contra, "
            "COALESCE(c.anchor_1, '') AS anchor_1, "
            "cat.report_type, cat.normal_balance "
            "FROM coa c "
            "JOIN coa_categories cat ON cat.id = c.category_id "
            "WHERE c.kode=? AND c.is_active=1",
            (contra_coa,),
        ).fetchone()
        if not target_coa:
            raise ValueError(f"COA lawan {contra_coa} tidak ditemukan atau tidak aktif.")
        if int(target_coa["is_leaf"] or 0) != 1:
            raise ValueError(f"COA lawan {contra_coa} adalah akun induk dan tidak dapat dipakai dalam transaksi.")
        if int(target_coa["is_contra"] or 0) != 0:
            raise ValueError(f"COA lawan {contra_coa} adalah akun kontra dan tidak diizinkan untuk penyesuaian bank.")

        if bank_line["arah"] == "CR":
            if (
                target_coa["report_type"] != "PL"
                or target_coa["normal_balance"] != "K"
                or target_coa["anchor_1"] != "ROLE_REVENUE_OTHER"
            ):
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi masuk. "
                    "Hanya akun Pendapatan Non-Operasional/Bunga Bank (ROLE_REVENUE_OTHER) yang diizinkan; "
                    "penerimaan penjualan/piutang/DP wajib diproses melalui modul terkait dan dicocokkan."
                )
        else:
            if (
                target_coa["report_type"] != "PL"
                or target_coa["normal_balance"] != "D"
                or target_coa["anchor_1"] not in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
            ):
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi keluar. "
                    "Hanya akun Beban Operasional/Lain-lain non-HPP yang diizinkan; "
                    "pembayaran utang/kasbon/prive wajib diproses melalui modul terkait."
                )
```

**2B. Frontend (`frontend-v2/src/pages/BankReconciliationPage.jsx` — `L127-129` & `L1129`):**

`[KODE SAAT INI]` (`L127-129`)
```jsx
  const coaOptions = useMemo(() => {
    return coaList.filter((c) => Number(c.is_leaf) === 1 && Number(c.is_active) === 1);
  }, [coaList]);
```

`[USULAN KODE PERBAIKAN]`
```jsx
  const coaOptions = useMemo(() => {
    return coaList.filter((c) => Number(c.is_leaf) === 1 && Number(c.is_active) === 1);
  }, [coaList]);

  const quickAdjustCoaOptions = useMemo(() => {
    return coaOptions.filter((c) => {
      if (Number(c.is_contra || 0) !== 0) return false;
      if (selectedAccount?.coa_kode && c.kode === selectedAccount.coa_kode) return false;
      if (isMutasiOut) {
        return (
          c.report_type === 'PL' &&
          c.normal_balance === 'D' &&
          (c.anchor_1 === 'ROLE_EXPENSE_OPERATIONAL' || c.anchor_1 === 'ROLE_EXPENSE_OTHER')
        );
      }
      return (
        c.report_type === 'PL' &&
        c.normal_balance === 'K' &&
        c.anchor_1 === 'ROLE_REVENUE_OTHER'
      );
    });
  }, [coaOptions, isMutasiOut, selectedAccount]);
```
Serta gunakan `quickAdjustCoaOptions.map(...)` di dropdown `<select>` (`L1129`) dan reset `setAdjustingCoa('')` di `selectLine(line)` (`L421`).

---

#### Target 3: Banner Halaman Kwitansi Kontraktor (`frontend-v2/src/pages/ContractorBillingPage.jsx` — `L1681-1688`)

**Alasan PSAK & ERP:**
- Menyelaraskan teks UI 100% dengan `create_contractor_billing` (`DRAFT`, Zero-GL) dan `post_contractor_billing` (`POSTED`, menerbitkan `KWT-...` dan membukukan jurnal akrual `modul="PJ"` ke Piutang Usaha, Amortisasi DP, Piutang Retensi, Pendapatan Proyek, dan PPN Keluaran).

`[KODE SAAT INI]` (`L1681-1688`)
```jsx
                    <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-[var(--color-green-light)] text-[var(--color-green)]">
                      ZERO Jurnal GL (Aman)
                    </span>
                  </div>

                  <div className="p-2.5 bg-[var(--color-blue-light)] text-[var(--color-blue)] border border-[var(--color-blue)]/20 rounded-lg text-xs leading-relaxed">
                    🛡️ <strong>Dokumen Penagihan Administratif:</strong> Menerbitkan kwitansi ini murni berfungsi sebagai permohonan pembayaran resmi ke klien/owner. Sistem sama sekali <em>tidak membukukan jurnal pendapatan</em> ke Buku Besar (GL) atau Laporan Laba Rugi, sehingga 100% aman dari risiko salah klik. Pendapatan/kas riil dicatat saat dana masuk di modul Bank.
                  </div>
```

`[USULAN KODE PERBAIKAN]`
```jsx
                    <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]">
                      {editingDraftKode ? 'Mode Edit Draf (Belum GL)' : 'Tahap 1: Draf (Zero GL)'}
                    </span>
                  </div>

                  <div className="p-2.5 bg-[var(--color-blue-light)] text-[var(--color-blue)] border border-[var(--color-blue)]/20 rounded-lg text-xs leading-relaxed">
                    🛡️ <strong>Alur 2 Tahap (Draf → Pengesahan Akrual GL):</strong> Menyimpan formulir ini hanya membuat <strong>Draf Usulan (<code>DFT-KWT-...</code>)</strong> yang berstatus <em>Zero GL</em> (belum memengaruhi Buku Besar maupun Laba Rugi, aman diedit/dihapus). Saat Anda menekan <strong>Sahkan GL</strong> pada daftar penagihan, sistem menerbitkan nomor resmi (<code>KWT-...</code>) dan <strong>membukukan jurnal akrual</strong> ke GL (Debet Piutang Usaha / Amortisasi DP / Piutang Retensi, Kredit Pendapatan Proyek &amp; PPN Keluaran). Penerimaan dana di modul Bank selanjutnya dicatat sebagai pelunasan piutang tersebut.
                  </div>
```

---

### Bagian 3: Daftar Risiko & Hal yang Perlu Diputuskan User

1. **Ambiguitas Granularitas Taksonomi pada Quick Adjustment (`ROLE_REVENUE_OTHER`, `ROLE_EXPENSE_OPERATIONAL`, `ROLE_EXPENSE_OTHER`):**
   - **Fakta DB:** Akun `Pendapatan Bunga Bank` (`ROLE_REVENUE_OTHER`) berbagi `anchor_1` yang sama dengan 6 akun non-bank lain (mis. `Laba Pelepasan Aset Tetap`, `Pendapatan Denda Subkontraktor`, `Klaim Asuransi`). Akun `Beban Administrasi Bank` & `Beban PPh Final Bunga Bank` berbagi `ROLE_EXPENSE_OPERATIONAL` dengan 30 beban operasional lain (gaji, sewa, listrik, dll.). Saat ini belum ada key `settings` khusus untuk akun bunga/admin bank.
   - **Pilihan Keputusan:**
     - **Opsi A (Tanpa ubah skema/settings):** Gunakan filter taksonomi seperti pada Target 2 di atas. Celah *double-booking* omzet usaha (`ROLE_REVENUE_MAIN`) dan seluruh akun Neraca/subledger (`BS`) tertutup 100%, namun akun PL operasional/lain-lain non-bank masih ikut terlihat di dropdown.
     - **Opsi B (Presisi tinggi):** Tambahkan pengecualian akun operasional terikat `settings` (`akun_gaji`, `akun_beban_pph21`, `akun_beban_bpjs_*`, `inv_coa_hpp`) pada validasi `DB`, atau tambahkan key konfigurasi khusus (mis. `akun_pendapatan_bunga_bank`, `akun_biaya_admin_bank`, `akun_pajak_bunga_bank`) di `_ALLOWED_SETTINGS_KEYS` (`routes/settings_api.py`).
2. **Keputusan Whitelist `ROLE_ADVANCE_OWNER` & `ROLE_SHORT_INVESTMENT` di `CASH_IN_SOURCE` (Target 1):**
   - Usulan Target 1 memblokir total `ROLE_ADVANCE_EMPLOYEE` (Kasbon Karyawan & Kas Kecil) karena punya modul subledger sendiri, namun tetap meloloskan `ROLE_ADVANCE_OWNER` (pengembalian pinjaman pemilik) dan `ROLE_SHORT_INVESTMENT` (pencairan investasi jangka pendek). Mohon konfirmasi apakah kedua role tersebut tetap diizinkan di Kas Masuk langsung atau ingin dikeluarkan ke Jurnal Umum (`JU`).
3. **Cakupan Tambahan di `CoaSelect.jsx` & `ContractorBillingPage.jsx`:**
   - Mohon konfirmasi apakah saat eksekusi nanti:
     - Hardcode prefix `'110'`/`'111'` pada `CASH_BANK` (`L113`) dan `CASH_OUT_ALLOCATION` (`L135`) di `CoaSelect.jsx` ikut dibersihkan menjadi berbasis `anchor_1`.
     - Dialog konfirmasi `handlePostBilling` di `ContractorBillingPage.jsx` (`L649`: `SI-XXXX-XXXX` -> `KWT-XXXX-XXXX`) ikut diperbaiki bersamaan dengan Target 3.
