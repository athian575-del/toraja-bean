# Laporan Eksekusi Siklus Tambahan B6 — `[GUARD-SUBLEDGER-01]`

- **Tanggal:** 2026-11-27
- **Status Eksekusi:** SELESAI & TERVERIFIKASI (Backend + Frontend + Suite B6 + Regresi 30 Suite + Vite Production Build)
- **Kepatuhan Syarat Mutlak:**
  - `0` perubahan DDL (`migrations/runner.py` tidak disentuh).
  - `0` hardcode nomor COA (`get_manual_journal_blocked_coa_rules` membaca dinamis dari `settings` + taksonomi `coa.anchor_1` aktual).
  - Data-blind & Fail-closed (`HTTP 400` untuk entri manual akun kontrol subledger di `KK`/`KM`/`JU`; `HTTP 409` untuk mutasi setelan pajak fundamental setelah ada transaksi terposting).
  - `100%` lulus **74/74 tes baru B6** (`py -m pytest tests/test_wave6b6_module_entry_and_tax_lock_guards.py -v`), **263/263 tes regresi** seluruh **30 berkas suite** (`Wave 1A–5D` + `B1–B6`), dan **Vite Production Build** (`npm --prefix frontend-v2 run build`, `✓ 901 modules transformed.`, `✓ built in 3.69s`).

---

## Indeks Ringkas Bukti Laporan

| Berkas / Bagian | Klaim yang Dibuktikan |
|---|---|
| `00_laporan_b6.md` §1 | Peta berkas yang diubah/ditambahkan/tidak diubah beserta konfirmasi jalur `routes/journal_api.py`. |
| `00_laporan_b6.md` §2 | Kutipan kode verbatim pasca-perubahan Backend (`core/journal_service.py`, `routes/transactions_api.py`, `routes/settings_api.py`). |
| `00_laporan_b6.md` §3 | Kutipan kode verbatim pasca-perubahan Frontend (guard KK/KM/JU, kunci setelan pajak fundamental, dan banner SOP di KK, KM, JU, Pembelian, PO, Pelunasan AP, Aset Tetap, Setelan Pajak). |
| `00_laporan_b6.md` §4 | Output mentah utuh **Foto Sebelum** (`72 failed, 2 passed` sebelum implementasi backend B6 — baris 1–1485 tanpa pemotongan). |
| `00_laporan_b6.md` §5 | Output mentah utuh **Foto Sesudah** (`74 passed` setelah implementasi B6 — baris 1–97 tanpa pemotongan). |
| `00_laporan_b6.md` §6 | Perintah manual verifikasi SHA-256 DB produksi, inspeksi diff/status Git, commit, dan penguncian berkas (`01_LOCK_AI.bat`) untuk dijalankan pemilik. |
| [`01_lampiran_regresi_28_suite_dan_build.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B6_guard_subledger_dan_pajak/01_lampiran_regresi_28_suite_dan_build.md) | Output mentah utuh regresi penuh **30 suite / 263 item tes** (`263 passed`) dan output mentah utuh `npm --prefix frontend-v2 run build`. |

---

## §1. Daftar Berkas & Observasi Pra-Edit

### 1.1 Berkas Backend yang Diubah
1. [`core/journal_service.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py) — Sumber tunggal guard akun kontrol subledger `get_manual_journal_blocked_coa_rules`, `_check_manual_subledger_control_guard`, pemanggilan di `_validate` (ditempatkan sebelum `validate_journal_payload` agar guard kontrol subledger memunculkan pesan pengarahan modul tujuan mendahului V-04 generic), penyempurnaan `_check_cash_outward_guard`, `_check_cash_inward_guard`, dan `_check_general_journal_guard`.
2. [`routes/transactions_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py) — Perluasan backward-compatible endpoint `GET /api/transactions/subledger-coa-rules` dengan field `blocked_manual_coas`.
3. [`routes/settings_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py) — Penambahan `TAX_LOCKED_KEYS`, `has_posted_transactions_for_tax_lock`, ekspor metadata kunci (`tax_settings_locked`, `tax_locked_keys`, `tax_lock_reason`) pada `GET /api/settings`, dan gate fail-closed HTTP `409` pada `PUT /api/settings`.
4. **Catatan `routes/journal_api.py` (Read-Only / Tidak Perlu Diubah):** [`routes/journal_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/journal_api.py#L140-L165) pada `POST /api/journal` membentuk `JournalPayload(..., modul="JU", source_type="journal_api")` dan memanggil `write_journal(c, payload)`, sehingga otomatis terjaga oleh `_validate` -> `_check_manual_subledger_control_guard` dan `_check_general_journal_guard`.

### 1.2 Berkas Frontend yang Diubah
1. [`KasKeluarPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKeluarPage.jsx) — Pemblokiran UI `blocked_manual_coas.by_module.KK` (`excludeSet`, toast di `setLine`, blokir `canSave` + pesan baris di modal, `handleSave`), banner SOP halaman & modal.
2. [`KasMasukPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasMasukPage.jsx) — Pemblokiran UI `blocked_manual_coas.by_module.KM` (`excludeSet`, toast di `setLine`, blokir `canSave` + pesan baris di modal, `handleSave`), banner SOP halaman & modal.
3. [`JournalPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/JournalPage.jsx) — Pemblokiran UI `blocked_manual_coas.by_module.JU` (`excludeSet`, toast di `setLine`, blokir `canSave` + pesan baris di modal, `handleSave`), banner SOP halaman & modal.
4. [`AccountingSettingsTab.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/settings/AccountingSettingsTab.jsx) & [`SettingsPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SettingsPage.jsx) — Banner aturan penguncian setelan pajak fundamental, badge `🔒 Terkunci`, penguncian input `status_pkp`, `status_pemotong_pph21`, `tax_regime` saat `tax_settings_locked === true`, serta pembersihan metadata read-only pada payload `PUT /api/settings`.
5. [`PurchaseInvoicesPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx) — Banner pengingat SOP Pembelian (`1 faktur untuk 1 tujuan`, larangan mencampur barang stok & beban proyek langsung, aturan bonus barang).
6. [`PurchaseOrdersPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseOrdersPage.jsx) — Banner pengingat SOP PO Jasa flat tanpa retensi vs Kontrak Subkontraktor.
7. [`PurchasePaymentsPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchasePaymentsPage.jsx) — Banner pengingat SOP Pelunasan AP (`1 transfer bank = 1 BKK` & tanggal amplop `KAS_KECIL` `<=` tanggal bayar).
8. [`AsetDaftarPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/AsetDaftarPage.jsx) — Banner pengingat SOP Aset Tetap (`AST-01`) terkait jurnal/faktur perolehan aset di GL.
   *(Catatan `frontend-v2/src/api/cash.js`, `journal.js`, `settings.js`: tidak perlu diubah karena `getSubledgerCoaRules()`, `getSettings()`, dan `updateSettings()` sudah meneruskan seluruh payload JSON dari backend apa adanya.)*

### 1.3 Berkas Tes Baru
- [`test_wave6b6_module_entry_and_tax_lock_guards.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave6b6_module_entry_and_tax_lock_guards.py) — 74 item tes sintetik terisolasi (`_create_database`, tanpa `_seed_data`, kode COA sintetik `91xxxxx`–`95xxxxx`).

---

## §2. Kutipan Kode Verbatim Backend (Pasca-Perubahan)

### 2.1 `core/journal_service.py` (baris 418–828)
```python
        if payload.source_type not in ANNUAL_CLOSING_BYPASS:
            _check_period_lock(c, payload.tanggal)
        _check_manual_subledger_control_guard(c, payload)
        validate_journal_payload(c, payload)
        _check_zombie_entities(c, payload.lines, payload.cost_center)
        _check_coa_lines(c, payload.lines)
        _check_cash_outward_guard(c, payload)
        _check_cash_inward_guard(c, payload)
        _check_general_journal_guard(c, payload)
    except JournalValidationError as e:
        raise HTTPException(400, e.message)


_MANUAL_JOURNAL_SOURCE_TYPES = frozenset({'transactions_api', 'journal_api'})
_MODUL_DISPLAY_LABELS = {
    'KK': 'Kas Keluar (KK)',
    'KM': 'Kas Masuk (KM)',
    'JU': 'Jurnal Umum (JU)',
}
_MANUAL_BLOCKED_SUBLEDGER_SPECS = (
    {
        'category': 'KASBON',
        'label': 'Kasbon Karyawan/Tukang',
        'settings_keys': ('akun_kasbon_employee', 'akun_kasbon_tk'),
        'anchors': ('ROLE_ADVANCE_EMPLOYEE', 'ROLE_ADVANCE_MANDOR'),
        'target_module': 'Payroll → Kasbon',
        'modules': ('KK', 'KM', 'JU'),
    },
    {
        'category': 'KAS_KECIL',
        'label': 'Kas Kecil / Dana Kerja',
        'settings_keys': ('akun_kas_kecil',),
        'anchors': (),
        'target_module': 'Kas Kecil',
        'modules': ('KK', 'KM', 'JU'),
    },
    {
        'category': 'PAYROLL_PAYABLE',
        'label': 'Hutang Gaji & Hutang Upah',
        'settings_keys': ('akun_hutang_gaji_employee', 'akun_hutang_upah_tk'),
        'anchors': ('ROLE_PAYROLL_PAYABLE', 'ROLE_WAGE_PAYABLE'),
        'target_module': 'Payroll → Gaji / Upah & Pembayaran Payroll',
        'modules': ('KK', 'KM', 'JU'),
    },
    {
        'category': 'AP',
        'label': 'Hutang Usaha (AP)',
        'settings_keys': ('akun_hutang',),
        'anchors': ('ROLE_PAYABLE_TRADE',),
        'target_module': 'Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)',
        'modules': ('KK', 'KM', 'JU'),
    },
    {
        'category': 'AR',
        'label': 'Piutang Usaha & Piutang Retensi (AR)',
        'settings_keys': ('akun_piutang', 'akun_piutang_retensi'),
        'anchors': ('ROLE_RECEIVABLE_TRADE', 'ROLE_RECEIVABLE_RETENTION'),
        'target_module': 'Penjualan / Kwitansi Proyek → Penerimaan Piutang',
        'modules': ('KK', 'KM', 'JU'),
    },
    {
        'category': 'CUSTOMER_DP',
        'label': 'Uang Muka Pelanggan (DP Customer)',
        'settings_keys': ('akun_uang_muka_customer',),
        'anchors': ('ROLE_CUSTOMER_DP',),
        'target_module': 'Penjualan → Uang Muka (DP) Pelanggan',
        'modules': ('KK', 'KM', 'JU'),
    },
    {
        'category': 'INVENTORY',
        'label': 'Persediaan Barang (Inventory)',
        'settings_keys': ('inv_coa_persediaan', 'akun_persediaan'),
        'anchors': ('ROLE_INVENTORY', 'ROLE_INVENTORY_WIP'),
        'target_module': 'Pembelian / Penjualan / Modul Inventori',
        'modules': ('KK', 'KM', 'JU'),
    },
    {
        'category': 'REVENUE_MAIN',
        'label': 'Pendapatan Usaha Utama / Proyek',
        'settings_keys': ('akun_pendapatan_utama', 'akun_pendapatan_proyek'),
        'anchors': ('ROLE_REVENUE_MAIN',),
        'target_module': 'Penjualan / POS / Kwitansi Proyek',
        'modules': ('KM',),
    },
)


def _is_reversal_payload(payload: JournalPayload) -> bool:
    return (
        (payload.source_type or '').strip().lower() == 'reversal'
        or bool(payload.reversal_of_kode)
        or (payload.no_dokumen or '').startswith('REV-')
    )


def _resolve_manual_guard_module(payload: JournalPayload) -> Optional[str]:
    if _is_reversal_payload(payload):
        return None
    st = (payload.source_type or '').strip().lower()
    if st not in _MANUAL_JOURNAL_SOURCE_TYPES:
        return None
    mod = (payload.modul or '').strip().upper()
    if mod in ('KK', 'KM'):
        return mod
    if mod == 'JU' or st == 'journal_api':
        return 'JU'
    return None


def get_manual_journal_blocked_coa_rules(c) -> dict:
    """
    Sumber tunggal aturan akun kontrol subledger yang diblokir pada entri manual
    KK, KM, dan JU. 100% data-blind: membaca settings keys & taksonomi coa.anchor_1
    aktual dari database tanpa hardcode nomor akun.
    """
    all_setting_keys = sorted({
        sk
        for spec in _MANUAL_BLOCKED_SUBLEDGER_SPECS
        for sk in spec['settings_keys']
    } | {'akun_um_vendor'})
    placeholders = ','.join(['?'] * len(all_setting_keys))
    sett_rows = c.execute(
        f"SELECT key, value FROM settings WHERE key IN ({placeholders}) AND COALESCE(value, '') <> ''",
        tuple(all_setting_keys),
    ).fetchall()
    settings_map = {r['key']: str(r['value']).strip() for r in sett_rows if r['value']}

    coa_rows = c.execute(
        "SELECT id, kode, nama, parent_id, COALESCE(anchor_1, '') AS anchor_1, is_active FROM coa"
    ).fetchall()
    coa_by_kode = {r['kode']: r for r in coa_rows}
    coa_by_id = {r['id']: r for r in coa_rows}

    akun_um_vendor = settings_map.get('akun_um_vendor', '')

    by_module: dict[str, dict[str, dict]] = {'KK': {}, 'KM': {}, 'JU': {}}
    by_coa: dict[str, dict] = {}

    for r in coa_rows:
        if int(r['is_active'] or 0) != 1:
            continue
        kode = r['kode']
        nama = r['nama']
        anchor = str(r['anchor_1'] or '').strip()

        # DP Vendor tetap diizinkan pada KK & JU (wajib vendor_kode via V-04).
        if (
            anchor == 'ROLE_PREPAYMENT_VENDOR'
            or (
                akun_um_vendor
                and _is_same_or_descendant_node(kode, akun_um_vendor, coa_by_kode, coa_by_id)
            )
        ):
            continue

        matched_specs = []
        for spec in _MANUAL_BLOCKED_SUBLEDGER_SPECS:
            via_setting = any(
                settings_map.get(sk)
                and _is_same_or_descendant_node(kode, settings_map[sk], coa_by_kode, coa_by_id)
                for sk in spec['settings_keys']
            )
            via_anchor = bool(anchor and anchor in spec['anchors'])
            if via_setting or via_anchor:
                matched_specs.append(spec)

        if not matched_specs:
            continue

        for mod in ('KK', 'KM', 'JU'):
            for spec in matched_specs:
                if mod not in spec['modules']:
                    continue
                mod_label = _MODUL_DISPLAY_LABELS[mod]
                reason = (
                    f"Dilarang menginput akun '{kode} — {nama}' ({spec['label']}) "
                    f"melalui {mod_label}. Gunakan modul {spec['target_module']} "
                    f"agar subledger dan Buku Besar tetap selaras."
                )
                entry = {
                    'coa_kode': kode,
                    'coa_nama': nama,
                    'category': spec['category'],
                    'label': spec['label'],
                    'target_module': spec['target_module'],
                    'reason': reason,
                }
                by_module[mod][kode] = entry
                if kode not in by_coa:
                    by_coa[kode] = {
                        'coa_kode': kode,
                        'coa_nama': nama,
                        'category': spec['category'],
                        'label': spec['label'],
                        'target_module': spec['target_module'],
                        'blocked_modules': list(spec['modules']),
                        'reason': reason,
                    }
                break

    return {
        'by_module': by_module,
        'by_coa': by_coa,
    }


def _check_manual_subledger_control_guard(
    c,
    payload: JournalPayload,
    modul_override: Optional[str] = None,
) -> None:
    if _is_reversal_payload(payload):
        return
    st = (payload.source_type or '').strip().lower()
    if st not in _MANUAL_JOURNAL_SOURCE_TYPES:
        return
    target_mod = modul_override or _resolve_manual_guard_module(payload)
    if target_mod not in ('KK', 'KM', 'JU'):
        return

    blocked_map = get_manual_journal_blocked_coa_rules(c)['by_module'].get(target_mod, {})
    if not blocked_map:
        return

    for line in payload.lines:
        if line.debit <= from_sen(0) and line.kredit <= from_sen(0):
            continue
        rule = blocked_map.get(line.coa_kode)
        if rule:
            raise HTTPException(400, rule['reason'])


def _check_cash_outward_guard(c, payload: JournalPayload) -> None:
    """
    Direction Guardrail: Anti-Reversed Bank Balance pada Kas Keluar (KK) berbasis taksonomi.
    Pada voucher Kas Keluar (modul == 'KK'), uang keluar dari kas/bank entitas:
    1. Untuk entri manual (transactions_api/journal_api), tolak akun kontrol subledger.
    2. Akun Kas/Bank WAJIB berada di posisi KREDIT (kredit > 0).
    3. Akun Kas/Bank DILARANG berada di posisi DEBIT (debit > 0) — arahkan ke JU.
    Catatan: Reversal entry (source_type == 'reversal' atau reversal_of_kode)
    dikecualikan karena membalik arah jurnal asli untuk memulihkan saldo.
    """
    if (payload.modul or '').strip().upper() != 'KK':
        return

    # Reversal dikecualikan
    if _is_reversal_payload(payload):
        return

    _check_manual_subledger_control_guard(c, payload, modul_override='KK')

    ba_rows = c.execute(
        "SELECT coa_kode FROM bank_accounts WHERE is_active = 1 AND coa_kode IS NOT NULL"
    ).fetchall()
    kas_bank_set = {r['coa_kode'] for r in ba_rows if r['coa_kode']}

    sett_kas = c.execute(
        "SELECT value FROM settings WHERE key = 'akun_kas' AND COALESCE(value, '') <> ''"
    ).fetchone()
    if sett_kas and sett_kas['value']:
        kas_bank_set.add(sett_kas['value'])

    unique_coas = list({l.coa_kode for l in payload.lines if l.coa_kode})
    if unique_coas:
        placeholders_c = ','.join(['?'] * len(unique_coas))
        coa_meta = {
            r['kode']: r
            for r in c.execute(
                f"SELECT c.kode, COALESCE(c.anchor_1, '') AS anchor_1, c.is_contra, "
                f"cat.report_type, cat.normal_balance "
                f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
                f"WHERE c.kode IN ({placeholders_c})",
                tuple(unique_coas),
            ).fetchall()
        }
    else:
        coa_meta = {}

    CASH_BANK_ROLES = {'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT'}
    has_kas_kredit = False
    for line in payload.lines:
        meta = coa_meta.get(line.coa_kode)
        if not meta:
            continue
        is_cash_bank = (
            int(meta['is_contra'] or 0) == 0
            and meta['report_type'] == 'BS'
            and meta['normal_balance'] == 'D'
            and (line.coa_kode in kas_bank_set or meta['anchor_1'] in CASH_BANK_ROLES)
        )
        if is_cash_bank:
            if line.debit > from_sen(0):
                raise HTTPException(
                    400,
                    "Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran). "
                    "Untuk transfer antar-kas/bank atau setor/tarik tunai, gunakan modul Jurnal Umum (JU)."
                )
            if line.kredit > from_sen(0):
                has_kas_kredit = True

    if not has_kas_kredit:
        raise HTTPException(
            400,
            "Validasi Kas Keluar Gagal: Transaksi Kas Keluar wajib mengkredit setidaknya satu Akun Kas/Bank."
        )


def _check_cash_inward_guard(c, payload: JournalPayload) -> None:
    """
    Direction & Anti-Double-Booking Guard pada Kas Masuk manual (transactions_api/journal_api, modul == 'KM'):
    1. Tolak akun kontrol subledger & pendapatan usaha utama dengan pengarahan modul tujuan.
    2. Minimal satu akun Kas/Bank di posisi DEBIT; Kas/Bank dilarang di posisi KREDIT (arahkan ke JU).
    3. Baris KREDIT (sumber) hanya mengizinkan taksonomi non-omzet-usaha dan non-kontrol-subledger.
    Reversal entry & modul operasional (SALES_RECEIPT, SALES, KASKECIL, KASBON) tidak terpengaruh.
    """
    if (payload.modul or '').strip().upper() != 'KM':
        return
    if _is_reversal_payload(payload):
        return
    if (payload.source_type or '').strip().lower() not in _MANUAL_JOURNAL_SOURCE_TYPES:
        return

    _check_manual_subledger_control_guard(c, payload, modul_override='KM')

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
                    "Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit. "
                    "Untuk transfer antar-kas/bank atau setor/tarik tunai, gunakan modul Jurnal Umum (JU).",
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


def _check_general_journal_guard(c, payload: JournalPayload) -> None:
    """
    Guard Jurnal Umum (JU) untuk entri manual (transactions_api modul JU atau journal_api):
    Menolak akun kontrol subledger (Debit maupun Kredit) dengan pesan pengarahan modul tujuan.
    Tetap mengizinkan transfer antar-kas/bank, DP Vendor (wajib vendor_kode via V-04), dan penyesuaian umum.
    """
    if _resolve_manual_guard_module(payload) != 'JU':
        return
    _check_manual_subledger_control_guard(c, payload, modul_override='JU')
```

### 2.2 `routes/transactions_api.py` (baris 166–177)
```python
@router.get("/api/transactions/subledger-coa-rules")
def get_subledger_coa_rules():
    """
    Metadata aturan subledger vendor (data-blind dari settings + traversal parent_id)
    serta daftar akun kontrol subledger yang diblokir pada entri manual KK/KM/JU.
    """
    with db() as c:
        base_rules = resolve_subledger_coa_rules(c)
        return {
            **base_rules,
            "blocked_manual_coas": get_manual_journal_blocked_coa_rules(c),
        }
```

### 2.3 `routes/settings_api.py` (baris 165–267 dan 457–487)
```python
TAX_LOCKED_KEYS = ("status_pkp", "status_pemotong_pph21", "tax_regime")
```
```python
def has_posted_transactions_for_tax_lock(c) -> dict:
    """
    Mengecek secara baca-saja apakah database sudah memiliki transaksi aktif terposting.
    Digunakan sebagai gate fail-closed untuk mengunci perubahan setelan pajak fundamental
    (status_pkp, status_pemotong_pph21, tax_regime) setelah transaksi berjalan.
    """
    checks = (
        (
            "journal_header",
            "SELECT 1 FROM journal_header "
            "WHERE COALESCE(is_active, 1) = 1 "
            "  AND COALESCE(is_void, 0) = 0 "
            "  AND COALESCE(void_at, '') = '' "
            "  AND COALESCE(reversal_of_kode, '') = '' "
            "LIMIT 1",
        ),
        (
            "sales_invoices",
            "SELECT 1 FROM sales_invoices "
            "WHERE UPPER(COALESCE(status, '')) NOT IN ('DRAFT', 'VOID') "
            "  AND COALESCE(is_active, 1) = 1 "
            "LIMIT 1",
        ),
        (
            "purchase_invoices",
            "SELECT 1 FROM purchase_invoices "
            "WHERE UPPER(COALESCE(status, '')) NOT IN ('DRAFT', 'VOID') "
            "  AND COALESCE(is_active, 1) = 1 "
            "LIMIT 1",
        ),
        (
            "kwitansi",
            "SELECT 1 FROM kwitansi "
            "WHERE UPPER(COALESCE(status, '')) = 'POSTED' "
            "  AND COALESCE(is_active, 1) = 1 "
            "LIMIT 1",
        ),
        (
            "gaji_header",
            "SELECT 1 FROM gaji_header "
            "WHERE UPPER(COALESCE(status, '')) NOT IN ('DRAFT', 'VOID') "
            "LIMIT 1",
        ),
        (
            "upah_header",
            "SELECT 1 FROM upah_header "
            "WHERE UPPER(COALESCE(status, '')) NOT IN ('DRAFT', 'VOID') "
            "LIMIT 1",
        ),
    )
    for source_name, sql in checks:
        if c.execute(sql).fetchone():
            return {
                "locked": True,
                "source": source_name,
                "reason": (
                    "Setelan pajak fundamental (status_pkp, status_pemotong_pph21, tax_regime) "
                    "dikunci otomatis karena sudah terdapat transaksi terposting."
                ),
            }
    return {"locked": False, "source": "", "reason": ""}


@router.get("/api/settings")
def get_settings(user: dict = Depends(get_current_user)):
    from core.permissions import is_reserved_role, get_effective_matrix

    with db() as c:
        all_rows = c.execute("SELECT key, value FROM settings").fetchall()
        tax_lock_status = has_posted_transactions_for_tax_lock(c)
        is_privileged = is_reserved_role(user.get("role"))
        if not is_privileged:
            matrix = get_effective_matrix(c, user)
            is_privileged = (
                matrix == "*"
                or (isinstance(matrix, dict) and bool((matrix.get("settings") or {}).get("can_view")))
            )

        if is_privileged:
            result = {
                r["key"]: r["value"]
                for r in all_rows
                if r["key"] not in _SENSITIVE_SETTINGS_KEYS
            }
        else:
            result = {
                r["key"]: r["value"]
                for r in all_rows
                if r["key"] in _PUBLIC_OPERATIONAL_SETTINGS_KEYS
            }
        result["tax_settings_locked"] = bool(tax_lock_status["locked"])
        result["tax_locked_keys"] = list(TAX_LOCKED_KEYS)
        result["tax_lock_reason"] = tax_lock_status["reason"]
        return result
```
```python
        # Guard Fail-Closed: Kunci setelan pajak fundamental setelah terdapat transaksi terposting
        tax_keys_in_payload = [k for k in TAX_LOCKED_KEYS if k in data]
        if tax_keys_in_payload:
            stored_tax_map = {
                r['key']: r['value']
                for r in c.execute(
                    "SELECT key, value FROM settings WHERE key IN ('status_pkp', 'status_pemotong_pph21', 'tax_regime')"
                ).fetchall()
            }
            changed_tax_keys = []
            for tk in tax_keys_in_payload:
                new_val = str(data[tk] or '').strip()
                if tk == 'status_pkp':
                    cur_val = '1' if str(stored_tax_map.get(tk, '0') or '0').strip() == '1' else '0'
                elif tk == 'status_pemotong_pph21':
                    raw_cur = stored_tax_map.get(tk)
                    cur_val = '1' if str('1' if raw_cur is None else raw_cur).strip() == '1' else '0'
                else:
                    cur_val = str(stored_tax_map.get(tk, '') or '').strip().upper()
                    new_val = new_val.upper()
                if new_val != cur_val:
                    changed_tax_keys.append(tk)
            if changed_tax_keys:
                tax_lock_status = has_posted_transactions_for_tax_lock(c)
                if tax_lock_status["locked"]:
                    raise HTTPException(
                        409,
                        f"Setelan pajak fundamental ('{changed_tax_keys[0]}') tidak dapat diubah setelah "
                        f"terdapat transaksi terposting (dilarang mengubah rezim pajak di tengah jalan). "
                        f"Gunakan database baru sejak awal periode."
                    )
```

---

## §3. Kutipan Kode Verbatim Frontend (Pasca-Perubahan)

### 3.1 `frontend-v2/src/pages/KasKeluarPage.jsx` (baris 87–94, 199–203, 254–267, 416–418, 557–564, 622–627)
```jsx
  const blockedKkMap = useMemo(
    () => subledgerRules?.blocked_manual_coas?.by_module?.KK || {},
    [subledgerRules]
  );
  const blockedKkSet = useMemo(
    () => new Set(Object.keys(blockedKkMap)),
    [blockedKkMap]
  );
```
```jsx
  const setLine = (idx, field, val) => {
    if (field === 'coa_kode' && val && blockedKkMap[val]) {
      toast(blockedKkMap[val].reason, 'error');
      return;
    }
```
```jsx
  const blockedLineIdx = form.lines.findIndex(
    (l) => l.coa_kode && blockedKkMap[l.coa_kode]
  );
  const blockedLineRule = blockedLineIdx !== -1 ? blockedKkMap[form.lines[blockedLineIdx].coa_kode] : null;
  const canSave     = isBalanced && allCoaFilled && allVendorFilled && !blockedLineRule && form.tanggal && !saving;

  const handleSave = async () => {
    if (!canSave) return;

    // Guard Frontend Akun Kontrol Subledger
    if (blockedLineRule) {
      toast(blockedLineRule.reason, 'error');
      return;
    }
```
```jsx
      <div className="p-3 rounded-xl bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
        <span className="font-semibold">Batasan Modul Kas Keluar (KK):</span> Hanya untuk pengeluaran operasional/biaya langsung dan setor DP Vendor. Dilarang menginput Kasbon, Kas Kecil, Pelunasan Hutang/Gaji, atau Persediaan dari sini — gunakan modul resminya. Untuk transfer antar-kas/bank, gunakan <strong>Jurnal Umum (JU)</strong>.
      </div>
```
```jsx
        <div className="mb-3 p-2.5 rounded-lg bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200 shrink-0">
          <span className="font-semibold">SOP Kas Keluar (KK):</span> Hanya untuk pengeluaran operasional/biaya langsung &amp; DP Vendor. Akun kontrol subledger (Kasbon, Kas Kecil, Hutang/Piutang, Gaji, Persediaan) dikecualikan agar subledger &amp; Buku Besar tetap selaras. Untuk transfer antar-kas/bank, gunakan <strong>Jurnal Umum (JU)</strong>.
          {blockedLineRule && (
            <div className="mt-1.5 font-semibold text-rose-700 dark:text-rose-300">
              ⚠ Baris #{blockedLineIdx + 1}: {blockedLineRule.reason}
            </div>
          )}
        </div>
```
```jsx
                              <CoaSelect 
                                value={line.coa_kode} 
                                onChange={(v) => setLine(idx, 'coa_kode', v)}
                                filterType={isSourceLine ? "CASH_BANK" : "CASH_OUT_ALLOCATION"}
                                excludeSet={blockedKkSet}
                              />
```

### 3.2 `frontend-v2/src/pages/KasMasukPage.jsx` (baris 82–95, 192–196, 223–235, 368–370, 499–506, 564–569)
```jsx
  const blockedKmMap = useMemo(
    () => subledgerRules?.blocked_manual_coas?.by_module?.KM || {},
    [subledgerRules]
  );
  const blockedKmSet = useMemo(
    () => new Set(Object.keys(blockedKmMap)),
    [blockedKmMap]
  );

  useEffect(() => {
    getSubledgerCoaRules()
      .then((res) => setSubledgerRules(res || null))
      .catch(() => {});
  }, []);
```
```jsx
  const setLine = (idx, field, val) => {
    if (field === 'coa_kode' && val && blockedKmMap[val]) {
      toast(blockedKmMap[val].reason, 'error');
      return;
    }
```
```jsx
  const blockedLineIdx = form.lines.findIndex(
    (l) => l.coa_kode && blockedKmMap[l.coa_kode]
  );
  const blockedLineRule = blockedLineIdx !== -1 ? blockedKmMap[form.lines[blockedLineIdx].coa_kode] : null;
  const canSave     = isBalanced && allCoaFilled && !blockedLineRule && form.tanggal && !saving;

  const handleSave = async () => {
    if (!canSave) return;

    if (blockedLineRule) {
      toast(blockedLineRule.reason, 'error');
      return;
    }
```
```jsx
      <div className="p-3 rounded-xl bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
        <span className="font-semibold">Batasan Modul Kas Masuk (KM):</span> Hanya untuk penerimaan kas non-operasional (setoran modal, pinjaman, pendapatan lain-lain). Dilarang menginput Piutang Usaha, DP Pelanggan, Penjualan Utama/Proyek, Kasbon, Kas Kecil, atau Persediaan dari sini — gunakan modul resminya. Untuk transfer antar-kas/bank, gunakan <strong>Jurnal Umum (JU)</strong>.
      </div>
```
```jsx
        <div className="mb-3 p-2.5 rounded-lg bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200 shrink-0">
          <span className="font-semibold">SOP Kas Masuk (KM):</span> Hanya untuk penerimaan non-subledger &amp; non-omzet utama (modal, pinjaman, pendapatan lain). Penerimaan piutang, DP pelanggan, atau penjualan dicatat di modul Penjualan/Kwitansi Proyek. Untuk transfer antar-kas/bank, gunakan <strong>Jurnal Umum (JU)</strong>.
          {blockedLineRule && (
            <div className="mt-1.5 font-semibold text-rose-700 dark:text-rose-300">
              ⚠ Baris #{blockedLineIdx + 1}: {blockedLineRule.reason}
            </div>
          )}
        </div>
```
```jsx
                              <CoaSelect 
                                value={line.coa_kode} 
                                onChange={(v) => setLine(idx, 'coa_kode', v)}
                                filterType={isTargetLine ? "CASH_BANK" : "CASH_IN_SOURCE"}
                                excludeSet={blockedKmSet}
                              />
```

### 3.3 `frontend-v2/src/pages/JournalPage.jsx` (baris 73–80, 211–215, 255–267, 500–502, 703–710, 764)
```jsx
  const blockedJuMap = useMemo(
    () => subledgerRules?.blocked_manual_coas?.by_module?.JU || {},
    [subledgerRules]
  );
  const blockedJuSet = useMemo(
    () => new Set(Object.keys(blockedJuMap)),
    [blockedJuMap]
  );
```
```jsx
  const setLine = (idx, field, val) => {
    if (field === 'coa_kode' && val && blockedJuMap[val]) {
      toast(blockedJuMap[val].reason, 'error');
      return;
    }
```
```jsx
  const blockedLineIdx = form.lines.findIndex(
    (l) => l.coa_kode && blockedJuMap[l.coa_kode]
  );
  const blockedLineRule = blockedLineIdx !== -1 ? blockedJuMap[form.lines[blockedLineIdx].coa_kode] : null;
  const canSave = isBalanced && allCoaFilled && allVendorFilled && !blockedLineRule && form.tanggal && !saving;

  const handleSave = async () => {
    if (!canSave) return;

    if (blockedLineRule) {
      toast(blockedLineRule.reason, 'error');
      return;
    }
```
```jsx
      <div className="p-3 rounded-xl bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
        <span className="font-semibold">Batasan Jurnal Umum (JU):</span> Gunakan untuk transfer antar-kas/bank, koreksi/penyesuaian umum, dan DP Vendor. Dilarang menginput akun kontrol subledger (Kasbon, Kas Kecil, Hutang/Piutang, Gaji/Upah, DP Pelanggan, Persediaan) melalui JU — gunakan modul operasional resminya.
      </div>
```
```jsx
        <div className="mb-3 p-2.5 rounded-lg bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
          <span className="font-semibold">SOP Jurnal Umum (JU):</span> Diizinkan untuk transfer antar-kas/bank, penyesuaian non-subledger, dan setor DP Vendor (wajib pilih Vendor). Akun kontrol subledger (Kasbon, Kas Kecil, Hutang/Piutang, Gaji/Upah, DP Pelanggan, Persediaan) diblokir agar subledger tetap sinkron dengan Buku Besar.
          {blockedLineRule && (
            <div className="mt-1.5 font-semibold text-rose-700 dark:text-rose-300">
              ⚠ Baris #{blockedLineIdx + 1}: {blockedLineRule.reason}
            </div>
          )}
        </div>
```
```jsx
                        <CoaSelect value={line.coa_kode} onChange={(v) => setLine(idx, 'coa_kode', v)} excludeSet={blockedJuSet} />
```

### 3.4 `frontend-v2/src/pages/SettingsPage.jsx` (baris 76–79) & `frontend-v2/src/components/settings/AccountingSettingsTab.jsx` (baris 43–66, 192–206, 342–364, 433–455, 471–499)
```jsx
      delete changedData['company_logo']; // Dikelola langsung oleh upload-logo API
      delete changedData['tax_settings_locked']; // Metadata read-only dari backend
      delete changedData['tax_locked_keys'];
      delete changedData['tax_lock_reason'];
```
```jsx
  const isTaxLocked = String(form['tax_profile_locked'] || '0').trim() === '1';
  const isPostedTaxLocked = Boolean(form['tax_settings_locked']);
  const isFundamentalTaxDisabled = isTaxLocked || isPostedTaxLocked;
  const taxLockReason = form['tax_lock_reason'] || 'Setelan pajak fundamental dikunci otomatis karena sudah terdapat transaksi terposting.';
  const isPKP = String(form['status_pkp'] || '0').trim() === '1';
  const isPPh21Active = String(form['status_pemotong_pph21'] ?? '1').trim() === '1';
  const entityType = String(form['entity_legal_type'] || 'BADAN').trim().toUpperCase();

  // ── Dual-Mode Adapter handlers: kirim flags mandiri tanpa tax_tier ──────────
  const handlePKPToggle = useCallback((newStatus) => {
    if (isPostedTaxLocked) { toast(taxLockReason, 'error'); return; }
    if (isTaxLocked) { toast('Profil perpajakan sedang terkunci. Buka kunci profil terlebih dahulu.', 'error'); return; }
    if (newStatus === '1' && String(form['pkp_revoked_date'] || '').trim()) {
      toast('Reaktivasi PKP kedua belum didukung (model histori satu interval).', 'error');
      return;
    }
    setSettingValue('status_pkp', newStatus);
  }, [isPostedTaxLocked, taxLockReason, isTaxLocked, toast, setSettingValue, form]);

  const handlePPh21Toggle = useCallback(() => {
    if (isPostedTaxLocked) { toast(taxLockReason, 'error'); return; }
    if (isTaxLocked) { toast('Profil perpajakan sedang terkunci. Buka kunci profil terlebih dahulu.', 'error'); return; }
    setSettingValue('status_pemotong_pph21', isPPh21Active ? '0' : '1');
  }, [isPostedTaxLocked, taxLockReason, isTaxLocked, isPPh21Active, toast, setSettingValue]);
```
```jsx
        <div className={`p-3.5 rounded-xl border text-xs leading-relaxed ${
          isPostedTaxLocked
            ? 'bg-amber-50/90 dark:bg-amber-950/40 border-amber-300 dark:border-amber-700 text-amber-950 dark:text-amber-200'
            : 'bg-blue-50/70 dark:bg-blue-950/30 border-blue-200 dark:border-blue-800/60 text-blue-900 dark:text-blue-200'
        }`}>
          <div className="font-semibold flex items-center gap-2">
            <span>{isPostedTaxLocked ? '🔒 Setelan Pajak Fundamental Terkunci (Transaksi Sudah Berjalan)' : 'ℹ️ Aturan Penetapan Setelan Pajak Fundamental'}</span>
          </div>
          <p className="mt-1">
            Setelan pajak fundamental (<strong>Status PPN / PKP</strong>, <strong>Pemotong PPh 21</strong>, dan <strong>Rezim PPh Usaha Tahunan</strong>) hanya boleh ditetapkan pada awal database baru sebelum ada transaksi terposting.
            {isPostedTaxLocked && (
              <> <strong>Status saat ini:</strong> {taxLockReason} Pengaturan non-pajak lain tetap dapat diubah dan disimpan seperti biasa.</>
            )}
          </p>
        </div>
```
```jsx
              <ToggleSwitch
                id="toggle-status-pkp"
                isActive={isPKP}
                onToggle={() => handlePKPToggle(isPKP ? '0' : '1')}
                disabled={isFundamentalTaxDisabled}
                activeColor="bg-emerald-500"
              />
```
```jsx
              <ToggleSwitch
                id="toggle-pph21-withholder"
                isActive={isPPh21Active}
                onToggle={handlePPh21Toggle}
                disabled={isFundamentalTaxDisabled}
                activeColor="bg-blue-500"
              />
```
```jsx
          <select
            id="tax-regime-select"
            value={form.tax_regime || 'CORPORATE_NORMAL'}
            onChange={(e) => {
              if (isPostedTaxLocked) { toast(taxLockReason, 'error'); return; }
              setSettingValue('tax_regime', e.target.value);
            }}
            disabled={isFundamentalTaxDisabled}
            className="w-full px-3 py-2 bg-[var(--color-card)] dark:bg-[#11141d] border border-[var(--color-border)] dark:border-gray-700 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] text-[var(--color-text)] disabled:opacity-60 disabled:cursor-not-allowed appearance-none"
          >
```

### 3.5 Banner SOP Modul Operasional (Pembelian, PO, Pelunasan AP, Aset Tetap)
- `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (baris 845–847):
```jsx
      <div className="p-3 rounded-xl bg-blue-50/80 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800/60 text-xs text-blue-900 dark:text-blue-200">
        <span className="font-semibold">Pengingat SOP Pembelian:</span> 1 faktur untuk 1 tujuan — jangan campur barang stok gudang dan beban langsung proyek dalam 1 faktur; bila ada bonus barang sejenis, gabungkan ke qty agar HPP rata-rata akurat.
      </div>
```
- `frontend-v2/src/pages/PurchaseOrdersPage.jsx` (baris 608–610):
```jsx
      <div className="p-3 rounded-xl bg-blue-50/80 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800/60 text-xs text-blue-900 dark:text-blue-200">
        <span className="font-semibold">Pengingat SOP PO:</span> PO Jasa khusus untuk pekerjaan flat tanpa retensi; subkontraktor dengan skema retensi dicatat melalui modul Kontrak Subkontraktor secara terpisah.
      </div>
```
- `frontend-v2/src/pages/PurchasePaymentsPage.jsx` (baris 681–683):
```jsx
      <div className="p-3 rounded-xl bg-blue-50/80 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800/60 text-xs text-blue-900 dark:text-blue-200">
        <span className="font-semibold">Pengingat SOP Pelunasan AP:</span> Gunakan pola <strong>1 transfer bank = 1 BKK</strong> untuk kelancaran rekonsiliasi 1-ke-1, serta pastikan amplop Kas Kecil (<code>KAS_KECIL</code>) bertanggal &le; tanggal bayar.
      </div>
```
- `frontend-v2/src/pages/AsetDaftarPage.jsx` (baris 323–325):
```jsx
      <div className="p-3 rounded-xl bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
        <span className="font-semibold">Pengingat SOP Aset Tetap:</span> Pencatatan di daftar Aset Tetap belum otomatis menjurnal perolehan ke Buku Besar (GL); pastikan jurnal/faktur perolehan aset sudah dibukukan dengan nominal yang sama.
      </div>
```

---

## §4. Output Mentah Utuh — Foto Sebelum (Sebelum Perbaikan Backend B6)

- **Perintah:** `py -m pytest tests/test_wave6b6_module_entry_and_tax_lock_guards.py -v --tb=short`
- **Status:** `Command exited with code 1` — `72 failed, 2 passed, 1078 warnings in 65.22s (0:01:05)`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 74 items

tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120001-Payroll \u2192 Kasbon] FAILED [  1%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120002-Payroll \u2192 Kasbon] FAILED [  2%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120003-Payroll \u2192 Kasbon] FAILED [  4%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9100003-Kas Kecil] FAILED [  5%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [  6%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [  8%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] FAILED [  9%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 10%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 12%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] FAILED [ 13%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori] FAILED [ 14%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140002-Pembelian / Penjualan / Modul Inventori] FAILED [ 16%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_allows_operational_expense_and_vendor_dp_and_rejects_cash_vs_cash FAILED [ 17%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9120001-Payroll \u2192 Kasbon] FAILED [ 18%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9100003-Kas Kecil] FAILED [ 20%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 21%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] FAILED [ 22%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] FAILED [ 24%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410001-Penjualan / POS / Kwitansi Proyek] FAILED [ 25%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410002-Penjualan / POS / Kwitansi Proyek] FAILED [ 27%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori] FAILED [ 28%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_allows_capital_and_other_revenue_and_rejects_cash_vs_cash FAILED [ 29%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120001-Payroll \u2192 Kasbon] FAILED [ 31%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120002-Payroll \u2192 Kasbon] FAILED [ 32%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120003-Payroll \u2192 Kasbon] FAILED [ 33%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9100003-Kas Kecil] FAILED [ 35%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [ 36%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [ 37%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] FAILED [ 39%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 40%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 41%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] FAILED [ 43%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140001-Pembelian / Penjualan / Modul Inventori] FAILED [ 44%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140002-Pembelian / Penjualan / Modul Inventori] FAILED [ 45%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120001-Payroll \u2192 Kasbon] FAILED [ 47%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120002-Payroll \u2192 Kasbon] FAILED [ 48%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120003-Payroll \u2192 Kasbon] FAILED [ 50%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9100003-Kas Kecil] FAILED [ 51%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [ 52%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [ 54%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] FAILED [ 55%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 56%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 58%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] FAILED [ 59%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori] FAILED [ 60%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori] FAILED [ 62%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120001-Payroll \u2192 Kasbon] FAILED [ 63%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120002-Payroll \u2192 Kasbon] FAILED [ 64%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120003-Payroll \u2192 Kasbon] FAILED [ 66%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9100003-Kas Kecil] FAILED [ 67%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [ 68%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [ 70%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] FAILED [ 71%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 72%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 74%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] FAILED [ 75%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140001-Pembelian / Penjualan / Modul Inventori] FAILED [ 77%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140002-Pembelian / Penjualan / Modul Inventori] FAILED [ 78%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120001-Payroll \u2192 Kasbon] FAILED [ 79%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120002-Payroll \u2192 Kasbon] FAILED [ 81%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120003-Payroll \u2192 Kasbon] FAILED [ 82%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9100003-Kas Kecil] FAILED [ 83%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [ 85%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] FAILED [ 86%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] FAILED [ 87%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 89%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] FAILED [ 90%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] FAILED [ 91%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori] FAILED [ 93%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori] FAILED [ 94%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_allows_cash_bank_transfer_vendor_dp_and_general_adjustments PASSED [ 95%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_subledger_coa_rules_endpoint_backward_compatible_and_exports_blocked_rules FAILED [ 97%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_operational_modules_and_reversals_are_never_blocked PASSED [ 98%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_fundamental_tax_settings_lock_behavior FAILED [100%]

================================== FAILURES ===================================
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120001-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:230: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120002-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:230: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120003-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:230: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9100003-Kas Kecil] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:233: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Kas Kecil' in 'Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).'
E    +  where 'Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).' = HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 187, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:230: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '9220001' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:230: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '9220002' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:233: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)' in 'Baris 2 (COA 9210001): Wajib mengisi Vendor.'
E    +  where 'Baris 2 (COA 9210001): Wajib mengisi Vendor.' = HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9210001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9210001): Wajib mengisi Vendor.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:233: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan / Kwitansi Proyek → Penerimaan Piutang' in 'Baris 2 (COA 9110001): Wajib mengisi Customer.'
E    +  where 'Baris 2 (COA 9110001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9110001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9110001): Wajib mengisi Customer.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:230: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:233: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan → Uang Muka (DP) Pelanggan' in 'Baris 2 (COA 9230001): Wajib mengisi Customer.'
E    +  where 'Baris 2 (COA 9230001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9230001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9230001): Wajib mengisi Customer.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:230: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140002-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:230: in test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
__ test_kk_allows_operational_expense_and_vendor_dp_and_rejects_cash_vs_cash __
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:281: in test_kk_allows_operational_expense_and_vendor_dp_and_rejects_cash_vs_cash
    assert "Jurnal Umum (JU)" in exc_cash.value.detail
E   AssertionError: assert 'Jurnal Umum (JU)' in 'Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran).'
E    +  where 'Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran).' = HTTPException(status_code=400, detail='Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran).').detail
E    +    where HTTPException(status_code=400, detail='Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran).') = <ExceptionInfo HTTPException(status_code=400, detail='Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran).') tblen=8>.value
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9130001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9130001): Wajib mengisi Vendor.
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 422, in _validate
    _check_cash_outward_guard(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 489, in _check_cash_outward_guard
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran).
_ test_km_rejects_subledger_and_main_revenue_with_module_guidance[9120001-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:310: in test_km_rejects_subledger_and_main_revenue_with_module_guidance
    assert expected_target in exc.value.detail
E   assert 'Payroll → Kasbon' in "Validasi Kas Masuk Gagal: Akun '9120001 — Kasbon Karyawan Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung."
E    +  where "Validasi Kas Masuk Gagal: Akun '9120001 — Kasbon Karyawan Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung." = HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9120001 — Kasbon Karyawan Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.").detail
E    +    where HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9120001 — Kasbon Karyawan Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.") = <ExceptionInfo HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9120001 — Kasbon Karyawan Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.") tblen=8>.value
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9120001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 423, in _validate
    _check_cash_inward_guard(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 584, in _check_cash_inward_guard
    raise HTTPException(
    ...<3 lines>...
    )
fastapi.exceptions.HTTPException: 400: Validasi Kas Masuk Gagal: Akun '9120001 — Kasbon Karyawan Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.
_ test_km_rejects_subledger_and_main_revenue_with_module_guidance[9100003-Kas Kecil] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:310: in test_km_rejects_subledger_and_main_revenue_with_module_guidance
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Kas Kecil' in 'Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).'
E    +  where 'Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).' = HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 187, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).
_ test_km_rejects_subledger_and_main_revenue_with_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:310: in test_km_rejects_subledger_and_main_revenue_with_module_guidance
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan / Kwitansi Proyek → Penerimaan Piutang' in 'Baris 2 (COA 9110001): Wajib mengisi Customer.'
E    +  where 'Baris 2 (COA 9110001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9110001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9110001): Wajib mengisi Customer.
_ test_km_rejects_subledger_and_main_revenue_with_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:310: in test_km_rejects_subledger_and_main_revenue_with_module_guidance
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan → Uang Muka (DP) Pelanggan' in 'Baris 2 (COA 9230001): Wajib mengisi Customer.'
E    +  where 'Baris 2 (COA 9230001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9230001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9230001): Wajib mengisi Customer.
_ test_km_rejects_subledger_and_main_revenue_with_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:310: in test_km_rejects_subledger_and_main_revenue_with_module_guidance
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)' in 'Baris 2 (COA 9210001): Wajib mengisi Vendor.'
E    +  where 'Baris 2 (COA 9210001): Wajib mengisi Vendor.' = HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9210001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9210001): Wajib mengisi Vendor.
_ test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410001-Penjualan / POS / Kwitansi Proyek] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:310: in test_km_rejects_subledger_and_main_revenue_with_module_guidance
    assert expected_target in exc.value.detail
E   assert 'Penjualan / POS / Kwitansi Proyek' in "Validasi Kas Masuk Gagal: Akun '9410001 — Pendapatan Utama Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung."
E    +  where "Validasi Kas Masuk Gagal: Akun '9410001 — Pendapatan Utama Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung." = HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9410001 — Pendapatan Utama Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.").detail
E    +    where HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9410001 — Pendapatan Utama Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.") = <ExceptionInfo HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9410001 — Pendapatan Utama Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.") tblen=8>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 423, in _validate
    _check_cash_inward_guard(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 584, in _check_cash_inward_guard
    raise HTTPException(
    ...<3 lines>...
    )
fastapi.exceptions.HTTPException: 400: Validasi Kas Masuk Gagal: Akun '9410001 — Pendapatan Utama Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.
_ test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410002-Penjualan / POS / Kwitansi Proyek] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:310: in test_km_rejects_subledger_and_main_revenue_with_module_guidance
    assert expected_target in exc.value.detail
E   assert 'Penjualan / POS / Kwitansi Proyek' in "Validasi Kas Masuk Gagal: Akun '9410002 — Pendapatan Proyek Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung."
E    +  where "Validasi Kas Masuk Gagal: Akun '9410002 — Pendapatan Proyek Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung." = HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9410002 — Pendapatan Proyek Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.").detail
E    +    where HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9410002 — Pendapatan Proyek Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.") = <ExceptionInfo HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9410002 — Pendapatan Proyek Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.") tblen=8>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 423, in _validate
    _check_cash_inward_guard(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 584, in _check_cash_inward_guard
    raise HTTPException(
    ...<3 lines>...
    )
fastapi.exceptions.HTTPException: 400: Validasi Kas Masuk Gagal: Akun '9410002 — Pendapatan Proyek Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.
_ test_km_rejects_subledger_and_main_revenue_with_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:310: in test_km_rejects_subledger_and_main_revenue_with_module_guidance
    assert expected_target in exc.value.detail
E   assert 'Pembelian / Penjualan / Modul Inventori' in "Validasi Kas Masuk Gagal: Akun '9140001 — Persediaan Settings Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung."
E    +  where "Validasi Kas Masuk Gagal: Akun '9140001 — Persediaan Settings Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung." = HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9140001 — Persediaan Settings Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.").detail
E    +    where HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9140001 — Persediaan Settings Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.") = <ExceptionInfo HTTPException(status_code=400, detail="Validasi Kas Masuk Gagal: Akun '9140001 — Persediaan Settings Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.") tblen=8>.value
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9140001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 423, in _validate
    _check_cash_inward_guard(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 584, in _check_cash_inward_guard
    raise HTTPException(
    ...<3 lines>...
    )
fastapi.exceptions.HTTPException: 400: Validasi Kas Masuk Gagal: Akun '9140001 — Persediaan Settings Sintetik' tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.
______ test_km_allows_capital_and_other_revenue_and_rejects_cash_vs_cash ______
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:342: in test_km_allows_capital_and_other_revenue_and_rejects_cash_vs_cash
    assert "Jurnal Umum (JU)" in exc_cash.value.detail
E   AssertionError: assert 'Jurnal Umum (JU)' in 'Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.'
E    +  where 'Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.' = HTTPException(status_code=400, detail='Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.').detail
E    +    where HTTPException(status_code=400, detail='Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.') = <ExceptionInfo HTTPException(status_code=400, detail='Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.') tblen=8>.value
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100002' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 423, in _validate
    _check_cash_inward_guard(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 570, in _check_cash_inward_guard
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120001-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120002-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120003-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9100003-Kas Kecil] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Kas Kecil' in 'Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).'
E    +  where 'Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).' = HTTPException(status_code=400, detail='Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).').detail
E    +    where HTTPException(status_code=400, detail='Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 187, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA '9220001' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA '9220002' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)' in 'Baris 1 (COA 9210001): Wajib mengisi Vendor.'
E    +  where 'Baris 1 (COA 9210001): Wajib mengisi Vendor.' = HTTPException(status_code=400, detail='Baris 1 (COA 9210001): Wajib mengisi Vendor.').detail
E    +    where HTTPException(status_code=400, detail='Baris 1 (COA 9210001): Wajib mengisi Vendor.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 1 (COA 9210001): Wajib mengisi Vendor.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 9210001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 9210001): Wajib mengisi Vendor.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan / Kwitansi Proyek → Penerimaan Piutang' in 'Baris 1 (COA 9110001): Wajib mengisi Customer.'
E    +  where 'Baris 1 (COA 9110001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 1 (COA 9110001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 1 (COA 9110001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 1 (COA 9110001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 9110001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 9110001): Wajib mengisi Customer.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan → Uang Muka (DP) Pelanggan' in 'Baris 1 (COA 9230001): Wajib mengisi Customer.'
E    +  where 'Baris 1 (COA 9230001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 1 (COA 9230001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 1 (COA 9230001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 1 (COA 9230001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 9230001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 9230001): Wajib mengisi Customer.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140001-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140002-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120001-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9120001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120002-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9120002' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120003-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9120003' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9100003-Kas Kecil] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Kas Kecil' in 'Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).'
E    +  where 'Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).' = HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 187, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)' in 'Baris 2 (COA 9210001): Wajib mengisi Vendor.'
E    +  where 'Baris 2 (COA 9210001): Wajib mengisi Vendor.' = HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9210001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9210001): Wajib mengisi Vendor.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan / Kwitansi Proyek → Penerimaan Piutang' in 'Baris 2 (COA 9110001): Wajib mengisi Customer.'
E    +  where 'Baris 2 (COA 9110001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9110001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9110001): Wajib mengisi Customer.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9110002' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan → Uang Muka (DP) Pelanggan' in 'Baris 2 (COA 9230001): Wajib mengisi Customer.'
E    +  where 'Baris 2 (COA 9230001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9230001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9230001): Wajib mengisi Customer.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9140001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9140002' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120001-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120002-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120003-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9100003-Kas Kecil] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Kas Kecil' in 'Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).'
E    +  where 'Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).' = HTTPException(status_code=400, detail='Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).').detail
E    +    where HTTPException(status_code=400, detail='Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 187, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 161, in post_journal
    return ensure_idempotency(c, idempotency_key, _do_post)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 158, in _do_post
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA '9220001' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA '9220002' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)' in 'Baris 1 (COA 9210001): Wajib mengisi Vendor.'
E    +  where 'Baris 1 (COA 9210001): Wajib mengisi Vendor.' = HTTPException(status_code=400, detail='Baris 1 (COA 9210001): Wajib mengisi Vendor.').detail
E    +    where HTTPException(status_code=400, detail='Baris 1 (COA 9210001): Wajib mengisi Vendor.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 1 (COA 9210001): Wajib mengisi Vendor.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 9210001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 161, in post_journal
    return ensure_idempotency(c, idempotency_key, _do_post)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 158, in _do_post
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 9210001): Wajib mengisi Vendor.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan / Kwitansi Proyek → Penerimaan Piutang' in 'Baris 1 (COA 9110001): Wajib mengisi Customer.'
E    +  where 'Baris 1 (COA 9110001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 1 (COA 9110001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 1 (COA 9110001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 1 (COA 9110001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 9110001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 161, in post_journal
    return ensure_idempotency(c, idempotency_key, _do_post)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 158, in _do_post
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 9110001): Wajib mengisi Customer.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan → Uang Muka (DP) Pelanggan' in 'Baris 1 (COA 9230001): Wajib mengisi Customer.'
E    +  where 'Baris 1 (COA 9230001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 1 (COA 9230001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 1 (COA 9230001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 1 (COA 9230001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 9230001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 161, in post_journal
    return ensure_idempotency(c, idempotency_key, _do_post)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 158, in _do_post
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 9230001): Wajib mengisi Customer.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140001-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140002-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9100001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120001-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9120001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120002-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9120002' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120003-Payroll \u2192 Kasbon] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9120003' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9100003-Kas Kecil] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Kas Kecil' in 'Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).'
E    +  where 'Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).' = HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 187, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 161, in post_journal
    return ensure_idempotency(c, idempotency_key, _do_post)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 158, in _do_post
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9100003): Wajib mengisi Karyawan/Tukang (Personil).
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)' in 'Baris 2 (COA 9210001): Wajib mengisi Vendor.'
E    +  where 'Baris 2 (COA 9210001): Wajib mengisi Vendor.' = HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9210001): Wajib mengisi Vendor.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9210001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 161, in post_journal
    return ensure_idempotency(c, idempotency_key, _do_post)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 158, in _do_post
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9210001): Wajib mengisi Vendor.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan / Kwitansi Proyek → Penerimaan Piutang' in 'Baris 2 (COA 9110001): Wajib mengisi Customer.'
E    +  where 'Baris 2 (COA 9110001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9110001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9110001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 161, in post_journal
    return ensure_idempotency(c, idempotency_key, _do_post)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 158, in _do_post
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9110001): Wajib mengisi Customer.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9110002' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:386: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    assert expected_target in exc.value.detail
E   AssertionError: assert 'Penjualan → Uang Muka (DP) Pelanggan' in 'Baris 2 (COA 9230001): Wajib mengisi Customer.'
E    +  where 'Baris 2 (COA 9230001): Wajib mengisi Customer.' = HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.').detail
E    +    where HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.') = <ExceptionInfo HTTPException(status_code=400, detail='Baris 2 (COA 9230001): Wajib mengisi Customer.') tblen=7>.value
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 183, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
validation_engine.errors.JournalValidationError: [V-04] Baris 2 (COA 9230001): Wajib mengisi Customer.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 161, in post_journal
    return ensure_idempotency(c, idempotency_key, _do_post)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\journal_api.py", line 158, in _do_post
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 2 (COA 9230001): Wajib mengisi Customer.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9140001' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori] _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:379: in test_ju_rejects_subledger_on_both_sides_and_both_endpoints
    with pytest.raises(HTTPException) as exc:
E   Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9140002' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_subledger_coa_rules_endpoint_backward_compatible_and_exports_blocked_rules _
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:429: in test_subledger_coa_rules_endpoint_backward_compatible_and_exports_blocked_rules
    assert isinstance(blocked, dict)
E   assert False
E    +  where False = isinstance(None, dict)
_________________ test_fundamental_tax_settings_lock_behavior _________________
tests\test_wave6b6_module_entry_and_tax_lock_guards.py:507: in test_fundamental_tax_settings_lock_behavior
    assert initial["tax_settings_locked"] is False
E   KeyError: 'tax_settings_locked'
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120001-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120002-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120003-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9100003-Kas Kecil]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140002-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_allows_operational_expense_and_vendor_dp_and_rejects_cash_vs_cash
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9120001-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9100003-Kas Kecil]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410001-Penjualan / POS / Kwitansi Proyek]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410002-Penjualan / POS / Kwitansi Proyek]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_allows_capital_and_other_revenue_and_rejects_cash_vs_cash
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120001-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120002-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120003-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9100003-Kas Kecil]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140001-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140002-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120001-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120002-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120003-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9100003-Kas Kecil]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120001-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120002-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120003-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9100003-Kas Kecil]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140001-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140002-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120001-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120002-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120003-Payroll \u2192 Kasbon]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9100003-Kas Kecil]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori]
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_subledger_coa_rules_endpoint_backward_compatible_and_exports_blocked_rules
FAILED tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_fundamental_tax_settings_lock_behavior
=========== 72 failed, 2 passed, 1078 warnings in 65.22s (0:01:05) ============
```

---

## §5. Output Mentah Utuh — Foto Sesudah (Setelah Perbaikan B6)

- **Perintah:** `py -m pytest tests/test_wave6b6_module_entry_and_tax_lock_guards.py -v`
- **Status:** `Command exited with code 0` — `74 passed, 1078 warnings in 69.55s (0:01:09)`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 74 items

tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120001-Payroll \u2192 Kasbon] PASSED [  1%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120002-Payroll \u2192 Kasbon] PASSED [  2%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9120003-Payroll \u2192 Kasbon] PASSED [  4%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9100003-Kas Kecil] PASSED [  5%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [  6%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [  8%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [  9%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 10%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 12%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 13%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 14%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance[9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 16%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_kk_allows_operational_expense_and_vendor_dp_and_rejects_cash_vs_cash PASSED [ 17%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9120001-Payroll \u2192 Kasbon] PASSED [ 18%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9100003-Kas Kecil] PASSED [ 20%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 21%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 22%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 24%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410001-Penjualan / POS / Kwitansi Proyek] PASSED [ 25%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9410002-Penjualan / POS / Kwitansi Proyek] PASSED [ 27%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_rejects_subledger_and_main_revenue_with_module_guidance[9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 28%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_km_allows_capital_and_other_revenue_and_rejects_cash_vs_cash PASSED [ 29%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120001-Payroll \u2192 Kasbon] PASSED [ 31%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120002-Payroll \u2192 Kasbon] PASSED [ 32%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9120003-Payroll \u2192 Kasbon] PASSED [ 33%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9100003-Kas Kecil] PASSED [ 35%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 36%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 37%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 39%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 40%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 41%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 43%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 44%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-debit-9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 45%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120001-Payroll \u2192 Kasbon] PASSED [ 47%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120002-Payroll \u2192 Kasbon] PASSED [ 48%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9120003-Payroll \u2192 Kasbon] PASSED [ 50%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9100003-Kas Kecil] PASSED [ 51%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 52%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 54%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 55%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 56%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 58%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 59%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 60%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[transactions_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 62%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120001-Payroll \u2192 Kasbon] PASSED [ 63%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120002-Payroll \u2192 Kasbon] PASSED [ 64%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9120003-Payroll \u2192 Kasbon] PASSED [ 66%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9100003-Kas Kecil] PASSED [ 67%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 68%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 70%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 71%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 72%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 74%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 75%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 77%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-debit-9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 78%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120001-Payroll \u2192 Kasbon] PASSED [ 79%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120002-Payroll \u2192 Kasbon] PASSED [ 81%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9120003-Payroll \u2192 Kasbon] PASSED [ 82%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9100003-Kas Kecil] PASSED [ 83%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220001-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 85%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9220002-Payroll \u2192 Gaji / Upah & Pembayaran Payroll] PASSED [ 86%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9210001-Pembelian \u2192 Faktur Pembelian / Pelunasan Hutang (AP)] PASSED [ 87%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110001-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 89%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9110002-Penjualan / Kwitansi Proyek \u2192 Penerimaan Piutang] PASSED [ 90%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9230001-Penjualan \u2192 Uang Muka (DP) Pelanggan] PASSED [ 91%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140001-Pembelian / Penjualan / Modul Inventori] PASSED [ 93%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_rejects_subledger_on_both_sides_and_both_endpoints[journal_api-kredit-9140002-Pembelian / Penjualan / Modul Inventori] PASSED [ 94%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_ju_allows_cash_bank_transfer_vendor_dp_and_general_adjustments PASSED [ 95%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_subledger_coa_rules_endpoint_backward_compatible_and_exports_blocked_rules PASSED [ 97%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_operational_modules_and_reversals_are_never_blocked PASSED [ 98%]
tests/test_wave6b6_module_entry_and_tax_lock_guards.py::test_fundamental_tax_settings_lock_behavior PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================ 74 passed, 1078 warnings in 69.55s (0:01:09) =================
```

---

## §6. Perintah Manual Wajib Pemilik (Verifikasi DB, Git, & Kunci File)

Sesuai batasan lingkungan (`AGENT_PROTOCOL.md` §6.A & §6.D), perintah verifikasi SHA-256 DB produksi, inspeksi/commit Git, dan penguncian berkas tidak dijalankan oleh agen. Jalankan perintah berikut secara manual:

```powershell
# 1. Verifikasi hash SHA-256 DB produksi tidak berubah
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256

# 2. Tinjau status & diff perubahan
git --no-pager status --short
git --no-pager diff --stat

# 3. Kunci kembali berkas terbekukan (jika diperlukan oleh protokol lock proyek)
.\01_LOCK_AI.bat

# 4. Commit perubahan bila sudah terverifikasi
git add core/journal_service.py routes/transactions_api.py routes/settings_api.py frontend-v2/src/pages/KasKeluarPage.jsx frontend-v2/src/pages/KasMasukPage.jsx frontend-v2/src/pages/JournalPage.jsx frontend-v2/src/pages/SettingsPage.jsx frontend-v2/src/components/settings/AccountingSettingsTab.jsx frontend-v2/src/pages/PurchaseInvoicesPage.jsx frontend-v2/src/pages/PurchaseOrdersPage.jsx frontend-v2/src/pages/PurchasePaymentsPage.jsx frontend-v2/src/pages/AsetDaftarPage.jsx tests/test_wave6b6_module_entry_and_tax_lock_guards.py audit_reports/eksekusi_keranjang_b/B6_guard_subledger_dan_pajak/
git commit -m "chore(b6): enforce subledger control guards, SOP banners, and tax lock [GUARD-SUBLEDGER-01]"
```
