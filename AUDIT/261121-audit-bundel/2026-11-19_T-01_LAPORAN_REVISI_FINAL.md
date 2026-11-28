# LAPORAN VERIFIKASI FINAL & REVISI DIFF — TIKET T-01

**Tanggal:** 2026-11-19  
**Status:** Verifikasi Final Selesai (Read-Only Kode Aplikasi — Menunggu Izin Eksekusi Eksplisit User)  
**Dokumen Terkait:**
- [00_LOG_TEMUAN_DAN_KEPUTUSAN.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md)
- [2026-11-19_T-01_LAPORAN_AUDIT_TAHAP_A_B.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/2026-11-19_T-01_LAPORAN_AUDIT_TAHAP_A_B.md)

---

## BAGIAN 1 — HASIL VERIFIKASI WAJIB (READ-ONLY KODE AKTUAL)

### 1. Pencarian Seluruh Pemanggil `write_journal` & `modul="KM"` di Backend (`routes/`, `core/`, `banking/`, `payroll/`)

Hasil pencarian penuh seluruh berkas `.py` di `routes/`, `core/`, `banking/`, dan `payroll/`:

| File & Baris | Konteks / Modul Bisnis | Nilai `modul` di `JournalPayload` | Nilai `source_type` |
|---|---|---|---|
| `routes/transactions_api.py:348-373` | **Kas Masuk / Keluar / Jurnal Transaksi Manual** | `b.modul` (`'KM'`, `'KK'`, `'JU'`, `'PB'`, `'PJ'` per `_GL_MODULS` di `L24`) | `'transactions_api'` (`L355`) |
| `routes/journal_api.py:133-158` | Jurnal Umum Manual (`POST /api/journal`) | `b.modul` | `'journal_api'` (`L140`) |
| `routes/sales_api.py:836-839` | Faktur Penjualan Komersial | `SystemModule.SALES` (`"SALES"`) | — |
| `routes/sales_api.py:1233-1236` | **Pelunasan Piutang Penjualan** | `SystemModule.SALES_RECEIPT` (`"SALES_RECEIPT"`) | — |
| `routes/customer_dp_api.py:530, 767, 1027, 1412` | **Uang Muka (DP) Pelanggan** | `SystemModule.SALES_RECEIPT` (`"SALES_RECEIPT"`) | — |
| `routes/direct_sales_api.py:487-490` | **Penjualan Tunai / POS** | `SystemModule.SALES` (`"SALES"`) | — |
| `routes/contractor_billing_api.py:1548, 1800, 2032, 2546` | Kwitansi Termin & Retensi Kontraktor | `"PJ"` | `'kwitansi'` / `'reversal'` |
| `routes/petty_cash_api.py:937, 1049, 1148, 1403, 1611` | **Kas Kecil & Pengembalian Kas Kecil** | `SystemModule.KAS_KECIL` (`"KASKECIL"`) | — |
| `routes/petty_cash_api.py:1499` | Konversi Kas Kecil ke Kasbon | `SystemModule.KASBON` (`"KASBON"`) | — |
| `payroll/services/kasbon_service.py:291, 405, 477, 518` | **Kasbon & Pelunasan Kasbon** | `SystemModule.KASBON` (`"KASBON"`) | `'kasbon'`, `'kasbon_pelunasan'`, `'kasbon_reimbursement'` |
| `routes/purchase_api.py:894, 1410, 2186, 2223` | Pembelian & Pelunasan Hutang | `SystemModule.PURCHASE` / `SystemModule.PURCHASE_PAYMENT` | — |
| `core/reconciliation_service.py:550-558` | Quick Adjustment Rekonsiliasi Bank | `"JU"` | `'bank_statements'` (`L554`) |
| `routes/fixed_asset_api.py:303, 482` | Aset Tetap | `SystemModule.ASSET` (`"ASSET"`) | — |
| `routes/inventory_api.py:1312, 1801` & `routes/inventory_return_api.py:281` | Inventori & Retur Proyek | `SystemModule.INVENTORY` (`"INVENTORY"`) | — |
| `core/tax_settlement_service.py:748-757` | Setoran Pajak | `SystemModule.TAX` (`"TAX"`) | — |
| `routes/annual_closing_routes.py:573, 656, 797, 825` | Tutup Buku Tahunan | `SystemModule.YEAR_END_CLOSING` | — |
| `payroll/services/gaji_service.py`, `gaji_mingguan_service.py`, `upah_service.py`, `payroll_payment_service.py` | Gaji, Upah, & Pembayaran Payroll | `GAJI`, `GAJI_MINGGUAN`, `UPAH`, `PAYROLL_PAYMENT` | — |
| `core/journal_service.py:231-260` | `void_journal()` (Reversal) | `orig_header['modul']` | `'reversal'` (`L237`) |

**Kesimpulan Verifikasi 1:**
- **TIDAK ADA** modul operasional (`SALES_RECEIPT`, `SALES`, `KASKECIL`, `KASBON`, `PURCHASE`, `PAYROLL`) yang memanggil `write_journal` dengan `modul="KM"`.
- Satu-satunya pintu Kas Masuk manual adalah `routes/transactions_api.py` (`modul="KM"`, `source_type="transactions_api"`).
- Dengan memfilter `(payload.modul or '').strip().upper() == 'KM'` **dan** `(payload.source_type or '').strip().lower() == 'transactions_api'` (serta mengecualikan `reversal`), `_check_cash_inward_guard` **100% terisolasi** hanya pada Kas Masuk manual dan tidak mungkin memblokir Pelunasan Piutang, DP Pelanggan, Penjualan Tunai, maupun Pengembalian Kas Kecil.

---

### 2. Tipe Data & Import di `core/journal_service.py`

Bukti kode aktual di `core/journal_service.py`:
- **Baris 18:** `from core.money import to_sen, from_sen` (sudah ter-import).
- **Baris 21–41 (`JournalLine`):** `debit` dan `kredit` bertipe `Decimal` dengan default `from_sen(0)` (`__post_init__` memvalidasi `isinstance(..., Decimal)`).
- **Baris 404–466 (`_validate` dan `_check_cash_outward_guard`):**
```python
404:         _check_coa_lines(c, payload.lines)
405:         _check_cash_outward_guard(c, payload)
...
451:     has_kas_kredit = False
452:     for line in payload.lines:
453:         if line.coa_kode in kas_bank_set:
454:             if line.debit > from_sen(0):
455:                 raise HTTPException(
456:                     400,
457:                     "Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran)."
458:                 )
459:             if line.kredit > from_sen(0):
460:                 has_kas_kredit = True
```
**Kesimpulan Verifikasi 2:** Perbandingan `line.debit > from_sen(0)` dan `line.kredit > from_sen(0)` di `_check_cash_inward_guard` konsisten 100% dengan tipe `Decimal` pada `JournalLine` dan `from_sen` sudah ter-import di baris 18.

---

### 3. Urutan Deklarasi Variabel di `frontend-v2/src/pages/BankReconciliationPage.jsx`

Bukti kode aktual (`L99-146` dan `L420-424`):
- `L99`: `const [adjustingCoa, setAdjustingCoa] = useState('');`
- `L100`: `const [adjustingMemo, setAdjustingMemo] = useState('');`
- `L113-116`: `const selectedAccount = useMemo(() => accounts.find(...) || null, [accounts, selectedAccountId]);`
- `L118-125`: `useEffect(() => { getCoaList({ is_leaf: 1, is_active: 1 })... }, []);`
- `L127-129`: `const coaOptions = useMemo(() => coaList.filter(...), [coaList]);`
- `L131-134`: `const isMutasiOut = useMemo(() => { if (!selectedLine) return false; return selectedLine.tipe_mutasi === 'OUT' || selectedLine.arah === 'DB'; }, [selectedLine]);`
- `L136-138`: `adminCoa` (`useMemo`)
- `L140-142`: `taxCoa` (`useMemo`)
- `L144-146`: `interestCoa` (`useMemo`)
- `L421-424`:
```jsx
421:   const selectLine = (line) => {
422:     setSelectedLine(line);
423:     loadCandidates(line);
424:   };
```
**Kesimpulan Verifikasi 3:** Menempatkan state `settingsMap` di sekitar `L101` (bersama `useEffect` fetch `getSettings()`) dan menempatkan `quickAdjustCoaOptions` setelah `L134` (`isMutasiOut`) menjamin seluruh dependensi (`coaOptions`, `isMutasiOut`, `selectedAccount`, `settingsMap`) sudah terdeklarasi lebih dulu tanpa risiko `ReferenceError`. Menambahkan `setAdjustingCoa(''); setAdjustingMemo('');` di dalam `selectLine` (`L421-424`) aman karena `setAdjustingCoa` dan `setAdjustingMemo` dideklarasikan di `L99-100`.

---

### 4. Verifikasi Baris Aktual & CSS Variables di `frontend-v2/src/pages/ContractorBillingPage.jsx`

- **`editingDraftKode` (`L55`):** `const [editingDraftKode, setEditingDraftKode] = useState('');` — **EKSIS**.
- **`handlePostBilling` (`L645-657`):**
```jsx
645:   const handlePostBilling = async (kode) => {
646:     if (
647:       !window.confirm(
648:         `Sahkan Draf Usulan Penagihan ${kode} ke Buku Besar (GL)?\n\n` +
649:         `1. Sistem akan menerbitkan Nomor Urut Resmi Faktur / Kwitansi (SI-XXXX-XXXX).\n` +
650:         `2. Jurnal Akrual Komposit (Piutang Bersih, Potongan DP, Retensi, dan Pendapatan Proyek) akan dibukukan secara permanen ke Buku Besar (GL).\n` +
```
- **CSS Variables (`frontend-v2/src/index.css`):**
  - `L35`: `--color-green-light: #ecfdf5;` | `L32`: `--color-green: #10b981;`
  - `L39`: `--color-blue-light: #eef4fc;` | `L36`: `--color-blue: #0A4B9C;`
  - `L44`: `--color-amber: #f59e0b;` | `L46`: `--color-amber-dark: #92400e;` | `L47`: `--color-amber-light: #fffbeb;`
  Seluruh CSS variable tersebut **terbukti eksis** dan sudah dipakai di `ContractorBillingPage.jsx` (`L867`, `L1200`, `L1681`, `L1686`).

---

## BAGIAN 2 — REVISI DIFF FINAL (TERKUNCI SESUAI KEPUTUSAN USER)

### Target 1: `frontend-v2/src/components/CoaSelect.jsx` + Backend Guard `KM` (`core/journal_service.py`)

#### 1A. `frontend-v2/src/components/CoaSelect.jsx` (`L107-141`)

`[KODE SAAT INI]`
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

`[USULAN KODE PERBAIKAN]` *(100% bebas hardcode prefix `'110'`/`'111'`/`'112'`/`'113'`/`'330'` dan bebas `category_id === 1`)*
```jsx
  } else if (filterType === 'CASH_BANK') {
    // Hanya akun Kas dan Bank (berbasis taksonomi resmi, tanpa hardcode prefix/category_id)
    options = options.filter((c) => {
      if (Number(c.is_contra || 0) !== 0) return false;
      const a1 = c.anchor_1 || '';
      return (
        c.report_type === 'BS' &&
        c.normal_balance === 'D' &&
        (a1 === 'ROLE_CASH_PHYSICAL' || a1 === 'ROLE_BANK_ACCOUNT')
      );
    });
  } else if (filterType === 'CASH_IN_SOURCE') {
    // Sumber penerimaan Kas Masuk sah (PSAK & integritas subledger):
    // Hanya pendapatan non-operasional, setoran modal, pinjaman/titipan/jaminan non-subledger,
    // pengembalian uang muka pemilik, dan pencairan investasi jangka pendek.
    // Blokir Kas/Bank, Pendapatan Usaha/Proyek (ROLE_REVENUE_MAIN), seluruh akun subledger AR/AP/DP/Tax/Payroll/Kasbon,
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
  } else if (filterType === 'CASH_OUT_ALLOCATION') {
    // Alokasi pengeluaran Kas Keluar: blokir Kas/Bank (berbasis taksonomi) dan Pendapatan
    options = options.filter((c) => {
      const a1 = c.anchor_1 || '';
      const isCashBank = a1 === 'ROLE_CASH_PHYSICAL' || a1 === 'ROLE_BANK_ACCOUNT';
      if (isCashBank) return false;
      const isRevenue = c.report_type === 'PL' && c.normal_balance === 'K';
      if (isRevenue) return false;
      return true;
    });
  }
```

#### 1B. `core/journal_service.py` (`_validate` `L404-406` + `_check_cash_inward_guard`)

`[KODE SAAT INI]` (`L404-406`)
```python
        _check_coa_lines(c, payload.lines)
        _check_cash_outward_guard(c, payload)
```

`[USULAN KODE PERBAIKAN]` *(Terisolasi ketat hanya untuk `modul == 'KM'` dan `source_type == 'transactions_api'`, menggunakan `from_sen(0)` dan ANSI-SQL `COALESCE`)*
```python
        _check_coa_lines(c, payload.lines)
        _check_cash_outward_guard(c, payload)
        _check_cash_inward_guard(c, payload)
```
Dengan helper baru setelah `_check_cash_outward_guard`:
```python
def _check_cash_inward_guard(c, payload: JournalPayload) -> None:
    """
    Direction & Anti-Double-Booking Guard pada Kas Masuk manual (transactions_api, modul == 'KM'):
    1. Minimal satu akun Kas/Bank di posisi DEBIT; Kas/Bank dilarang di posisi KREDIT.
    2. Baris KREDIT (sumber) hanya mengizinkan taksonomi non-omzet-usaha dan non-kontrol-subledger.
    Reversal entry & modul operasional (SALES_RECEIPT, SALES, KASKECIL, KASBON) tidak terpengaruh.
    """
    if (payload.modul or '').strip().upper() != 'KM':
        return
    if (payload.source_type or '').strip().lower() != 'transactions_api':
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

### Target 2: `core/reconciliation_service.py` + `frontend-v2/src/pages/BankReconciliationPage.jsx`

#### 2A. `core/reconciliation_service.py` (`L493-499` pada `execute_quick_adjustment`)

`[KODE SAAT INI]` (`L493-499`)
```python
        # 3. Validasi contra_coa ada dan aktif
        target_coa = c.execute(
            "SELECT kode, nama FROM coa WHERE kode=? AND is_active=1",
            (contra_coa,),
        ).fetchone()
        if not target_coa:
            raise ValueError(f"COA lawan {contra_coa} tidak ditemukan atau tidak aktif.")
```

`[USULAN KODE PERBAIKAN]` *(Opsi A + blokir dinamis akun terikat modul di `settings`, tanpa menambah key baru di `settings`, ANSI-SQL `COALESCE`)*
```python
        # 3. Validasi contra_coa: aktif, leaf, non-contra, bukan rekening bank sendiri,
        # sesuai arah mutasi, dan bukan akun modul bisnis/pajak/gaji/HPP.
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
                    "Hanya akun Pendapatan Non-Operasional/Bunga Bank (ROLE_REVENUE_OTHER) yang diizinkan."
                )
        else:
            if (
                target_coa["report_type"] != "PL"
                or target_coa["normal_balance"] != "D"
                or target_coa["anchor_1"] not in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
            ):
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi keluar. "
                    "Hanya akun Beban Operasional/Lain-lain non-HPP yang diizinkan."
                )

            blocked_expense_keys = (
                "akun_gaji",
                "akun_beban_pph21",
                "akun_beban_pph_final_umkm",
                "akun_beban_pph_final_konstruksi",
                "inv_coa_hpp",
            )
            placeholders_b = ",".join("?" for _ in blocked_expense_keys)
            blocked_rows = c.execute(
                f"SELECT key, value FROM settings "
                f"WHERE key IN ({placeholders_b}) AND COALESCE(value, '') <> ''",
                blocked_expense_keys,
            ).fetchall()
            blocked_coas = {r["value"]: r["key"] for r in blocked_rows if r["value"]}
            if contra_coa in blocked_coas:
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' terikat pengaturan modul "
                    f"({blocked_coas[contra_coa]}) dan tidak diizinkan untuk Quick Adjustment rekonsiliasi bank."
                )
```

#### 2B. `frontend-v2/src/pages/BankReconciliationPage.jsx` (`L14-15`, `L99-135`, `L421-424`, `L1129`)

`[KODE SAAT INI]` (`L127-134` & `L421-424` & `L1129-1133`)
```jsx
127:   const coaOptions = useMemo(() => {
128:     return coaList.filter((c) => Number(c.is_leaf) === 1 && Number(c.is_active) === 1);
129:   }, [coaList]);
130: 
131:   const isMutasiOut = useMemo(() => {
132:     if (!selectedLine) return false;
133:     return selectedLine.tipe_mutasi === 'OUT' || selectedLine.arah === 'DB';
134:   }, [selectedLine]);
...
421:   const selectLine = (line) => {
422:     setSelectedLine(line);
423:     loadCandidates(line);
424:   };
...
1129:                           {coaOptions.map((acc) => (
```

`[USULAN KODE PERBAIKAN]` *(Aman dari TDZ / `ReferenceError`: `settingsMap` di state atas, `quickAdjustCoaOptions` setelah `isMutasiOut`)*
- Tambah import di `L15`: `import { getSettings } from '../api/settings';`
- Tambah state di `L102`: `const [settingsMap, setSettingsMap] = useState({});`
- Muat `getSettings()` di `useEffect` `L118-125`:
```jsx
  useEffect(() => {
    getCoaList({ is_leaf: 1, is_active: 1 })
      .then((res) => {
        const data = res?.data || res || [];
        setCoaList(data);
      })
      .catch(() => {});
    getSettings()
      .then((res) => setSettingsMap(res || {}))
      .catch(() => {});
  }, []);
```
- Tempatkan `quickAdjustCoaOptions` **tepat setelah `isMutasiOut` (`L134`)**:
```jsx
  const quickAdjustCoaOptions = useMemo(() => {
    const blockedExpenseCoas = new Set(
      [
        settingsMap?.akun_gaji,
        settingsMap?.akun_beban_pph21,
        settingsMap?.akun_beban_pph_final_umkm,
        settingsMap?.akun_beban_pph_final_konstruksi,
        settingsMap?.inv_coa_hpp,
      ].filter(Boolean)
    );
    return coaOptions.filter((c) => {
      if (Number(c.is_contra || 0) !== 0) return false;
      if (selectedAccount?.coa_kode && c.kode === selectedAccount.coa_kode) return false;
      if (isMutasiOut) {
        if (blockedExpenseCoas.has(c.kode)) return false;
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
  }, [coaOptions, isMutasiOut, selectedAccount, settingsMap]);
```
- Di `selectLine` (`L421-424`), reset pilihan saat ganti mutasi:
```jsx
  const selectLine = (line) => {
    setSelectedLine(line);
    setAdjustingCoa('');
    setAdjustingMemo('');
    loadCandidates(line);
  };
```
- Di dropdown `<select>` (`L1129`), ganti `coaOptions.map(...)` menjadi `quickAdjustCoaOptions.map(...)`.

---

### Target 3: `frontend-v2/src/pages/ContractorBillingPage.jsx` (`L649` & `L1681-1688`)

`[KODE SAAT INI]`
```jsx
649:         `1. Sistem akan menerbitkan Nomor Urut Resmi Faktur / Kwitansi (SI-XXXX-XXXX).\n` +
...
1681:                     <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-[var(--color-green-light)] text-[var(--color-green)]">
1682:                       ZERO Jurnal GL (Aman)
1683:                     </span>
1684:                   </div>
1685: 
1686:                   <div className="p-2.5 bg-[var(--color-blue-light)] text-[var(--color-blue)] border border-[var(--color-blue)]/20 rounded-lg text-xs leading-relaxed">
1687:                     🛡️ <strong>Dokumen Penagihan Administratif:</strong> Menerbitkan kwitansi ini murni berfungsi sebagai permohonan pembayaran resmi ke klien/owner. Sistem sama sekali <em>tidak membukukan jurnal pendapatan</em> ke Buku Besar (GL) atau Laporan Laba Rugi, sehingga 100% aman dari risiko salah klik. Pendapatan/kas riil dicatat saat dana masuk di modul Bank.
1688:                   </div>
```

`[USULAN KODE PERBAIKAN]` *(Variabel `editingDraftKode` & CSS variables terverifikasi eksis di `ContractorBillingPage.jsx` & `index.css`)*
```jsx
649:         `1. Sistem akan menerbitkan Nomor Urut Resmi Kwitansi Termin (KWT-XXXX-XXXX).\n` +
...
1681:                     <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]">
1682:                       {editingDraftKode ? 'Mode Edit Draf (Belum GL)' : 'Tahap 1: Draf (Zero GL)'}
1683:                     </span>
1684:                   </div>
1685: 
1686:                   <div className="p-2.5 bg-[var(--color-blue-light)] text-[var(--color-blue)] border border-[var(--color-blue)]/20 rounded-lg text-xs leading-relaxed">
1687:                     🛡️ <strong>Alur 2 Tahap (Draf → Pengesahan Akrual GL):</strong> Menyimpan formulir ini hanya membuat <strong>Draf Usulan (<code>DFT-KWT-...</code>)</strong> yang berstatus <em>Zero GL</em> (belum memengaruhi Buku Besar maupun Laba Rugi, aman diedit/dihapus). Saat Anda menekan <strong>Sahkan GL</strong> pada daftar penagihan, sistem menerbitkan nomor resmi (<code>KWT-...</code>) dan <strong>membukukan jurnal akrual</strong> ke GL (Debet Piutang Usaha / Amortisasi DP / Piutang Retensi, Kredit Pendapatan Proyek &amp; PPN Keluaran). Penerimaan dana di modul Bank selanjutnya dicatat sebagai pelunasan piutang tersebut.
1688:                   </div>
```

---

## STATUS AKHIR

**BERHENTI TOTAL.** Seluruh verifikasi kode aktual dan revisi diff T-01 telah dikunci di dokumentasi audit. Tidak ada satu baris pun kode aplikasi yang dimodifikasi. Menunggu perintah eksekusi eksplisit dari User.
