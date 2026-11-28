# SIGN OFF REPORT — PERBAIKAN TERPADU SUMBER DANA (`SD-KAS`), ZERO-COA/ELIMINASI FALLBACK, & HARDENING KASBON (`RC29-v9` / `DBV-87`)

- **Tanggal Sign Off:** 2026-11-17
- **Versi Aplikasi & Skema DB:** `RC29-v9` / `DBV-87` (`schema_version_int: 87`, sumber: `version.json` & `core/version.py`, tanpa mutasi DDL `migrations/runner.py`)
- **Dokumen Acuan:** `SELFBRIEF_PERBAIKAN_TERPADU.md`
- **Cakupan Target:**
  - **Kelompok A (`PAY`, `BNK`, `FIN`, `FE`):** Pemisahan COA Kas vs Bank, sinkronisasi otomatis `sumber_dana` (`SD-KAS` & `SD-{bank_kode}`), guard metode vs sumber dana pada payroll payment, dan UI manajemen `sumber_dana`.
  - **Kelompok B & #5 (`REP`, `SAL`, `PUR`, `INV`, `PAY`, `CFG`):** Eliminasi hardcoded/tebakan COA (`1150017`, `LIMIT 1`, `LIKE`) dan pensiun permanen 5 key settings legacy (`akun_piutang_karyawan`, `akun_pph23_piutang`, `akun_dp_pelanggan`, `akun_pendapatan`, `akun_selisih_pembulatan_persediaan`), termasuk perbaikan domain Kasbon `TUKANG` (`akun_kasbon_tk`), sterilisasi `seed_inventory.json`, dan pengaman konfirmasi pada skrip template PILAR.
  - **Kelompok C, Audit Produksi & Hardening Kasbon:** Perbaikan hang `test_fresh_db_baseline.py` & uji pra-eksis usang, penyelarasan fixture 10 file test ke canonical keys, audit & remediasi atomik DB produksi (`tools/audit_production_post_fix.py`), dan hardening lifecycle `DRAFT` kasbon (`payroll/services/kasbon_service.py`).

---

## Ringkasan Status Eksekusi & Verifikasi

| Area | Status | Berkas Utama Disentuh / Dibuat |
|---|---|---|
| **Kelompok A (Kas vs Bank & Sumber Dana)** | Selesai & Teruji | `core/settings.py`, `routes/settings_api.py`, `routes/bank_account_api.py`, `payroll/repositories/payroll_payment_repo.py`, `payroll/services/payroll_payment_service.py`, `payroll/routes/payroll_payment_router.py`, `frontend-v2/src/components/settings/AccountingSettingsTab.jsx`, `frontend-v2/src/pages/COAPage.jsx`, `frontend-v2/src/pages/PayrollPaymentsPage.jsx`, `frontend-v2/src/pages/BankAccountsPage.jsx`, `frontend-v2/src/api/payroll.js` |
| **Kelompok B & #5 (Zero Fallback & Retire 5 Legacy Keys)** | Selesai & Teruji | `core/settings_hygiene.py`, `routes/reports_api.py`, `routes/contractor_billing_api.py`, `routes/purchase_api.py`, `routes/sales_api.py`, `routes/customer_dp_api.py`, `routes/direct_sales_api.py`, `routes/inventory_api.py`, `payroll/services/upah_service.py`, `payroll/services/gaji_service.py`, `config/seed_settings.json`, `config/seed_inventory.json`, `seed_pilar_settings.py`, `tools/seed_coa_from_excel.py`, `tools/seed_coa_taxonomy.py`, `tools/remediate_production_anomalies.py` |
| **Kelompok C, Produksi & Hardening Kasbon** | Selesai & Teruji | `tools/audit_production_post_fix.py` (baru), `payroll/services/kasbon_service.py`, `tests/test_perbaikan_terpadu_a_b.py` (baru), `tests/test_kasbon_draft_lifecycle.py`, `tests/conftest.py`, `tests/test_fresh_db_baseline.py`, `tests/test_settings_hygiene.py`, `tests/test_k1_06_settings_dasar_pajak_and_ntpn.py`, `tests/test_tax_comprehensive_audit_closure.py`, `tests/test_coa_settings_parity.py`, `tests/test_customer_dp_alias_consolidation.py`, `tests/test_inv_coa_resolution_consolidation.py`, + 10 file fixture test terimbas |

### Bukti Verifikasi Aktual
1. **Regresi Terpadu Pasca-Edit Terakhir (`py -m pytest` 35 file terkait):**
   - Hasil: **`198 passed, 0 failed, 0 skipped`** (`53.24s`), mencakup seluruh suite Kelompok A/B/#5/C, pajak, settings hygiene, contractor billing, inventori, payroll payment, dan kasbon lifecycle.
   - *(Catatan run penuh sebelumnya sebelum hardening terakhir `kasbon_service.py`: `1018 collected` -> `978 passed, 39 failed pra-existing di luar cakupan, 1 skipped` `test_sales_invoice_write_path_integrity.py::test_create_invoice_persists_total_tax_when_ppn_applied`.)*
2. **Build Frontend V2 (`npm --prefix frontend-v2 run build`):**
   - `sync_sidebar.py --check`: `sidebar contract is synchronized`.
   - `vite build`: **`830 modules transformed`**, selesai dalam **`2.38s`**, exit code `0`. *(Setelah build ini, hanya backend `kasbon_service.py` dan berkas uji yang disentuh.)*
3. **Audit & Penyelarasan DB Produksi (`dbx\coffee - REMBRANDT.db` via `tools/audit_production_post_fix.py`):**
   - Backup fisik tercatat: `dbx\coffee - REMBRANDT.bak_postfix_20261117_232653.db` dan `dbx\coffee - REMBRANDT.bak_postfix_20261117_234308.db`.
   - Kondisi `POST-APPLY`: `integrity_check = ok`, `foreign_key_check = 0 pelanggaran`, `journal_lines = 401 baris` (`Debit = Kredit = 25818156878 sen`, `Selisih = 0 sen`), `settings = 103 baris` (5 legacy keys dihapus tanpa konflik), `SD-KAS` diselaraskan dari `1110010` ke `1100010` (`Sumber Dana & Bank : SELARAS 100%`), dan label `kasbon` void historis `KSBRMB-2609-001` & `KSBRMB-2609-002` diselaraskan dari `'DRAFT'` (`is_active=0`, `REV-*` aktif) menjadi `'VOID'` (`kasbon void drift: 0`).
   - Audit GL `1100010` (`ALL GL`): `0` baris; seluruh `34` dokumen `POSTED` `PAYRMB-*` mengkredit `'1110010' - 'Bank Operasional 1270290350'`.

---

## Bagian 1 — Kelompok A (`PAY`, `BNK`, `FIN`, `FE`): Pemisahan Kas vs Bank, Sinkronisasi `sumber_dana`, & Validasi Payroll Payment

### 1. Alasan & Latar Belakang
- Di database produksi, `SD-KAS` (`jenis='CASH'`) terekam permanen memakai COA `1110010` (Bank BCA) sementara `settings.akun_kas` telah dipindahkan ke `1100010` (Kas Kantor). `ensure_corporate_sources` hanya berjalan bila tabel kosong, dan tidak ada sinkronisasi hilir dari `put_settings` (`akun_kas`) maupun CRUD `bank_account_api.py` ke tabel `sumber_dana`.
- UI `AccountingSettingsTab.jsx` sebelumnya tidak melarang akun Bank/Clearing dipilih ke slot `akun_kas`, sementara `PayrollPaymentsPage.jsx` memakai `(m.is_non_cash === 1 ? s.jenis !== 'CASH' : s.jenis === 'CASH')` pada `onChange` yang bentrok dengan `seed_payment_methods.json` (`TRANSFER` memiliki `is_non_cash = 0`), dan backend `PayrollPaymentService` belum memvalidasi kompatibilitas metode vs sumber dana.
- Endpoint `POST/PUT /api/payroll/sumber-dana` di `payroll_payment_router.py` juga belum memiliki validasi domain COA/bank serta belum memiliki UI manajemen di `BankAccountsPage.jsx`.

### 2. Logika Sistem
- **Pemisahan Taksonomi Kas vs Bank:** `assert_asset_coa(..., forbid_anchors=...)` pada `settings_api.py`, `bank_account_api.py`, `payroll_payment_router.py`, dan filter `AccountingSettingsTab.jsx` menegakkan bahwa slot `akun_kas` / `CASH` menolak `ROLE_BANK_ACCOUNT` & `ROLE_CLEARING_BANK`, sedangkan master rekening bank & sumber dana `BANK` menolak `ROLE_CASH_PHYSICAL`.
- **Sinkronisasi Satu Pintu `sumber_dana`:** `PayrollPaymentRepository.sync_kas_source` dan `sync_bank_source` menjaga `SD-KAS` selalu mengikuti `settings.akun_kas` (atau menonaktifkannya bila kosong, dan menghormati Fresh DB Zero-COA), serta menjaga `SD-{bank_kode}` selalu sinkron dengan `bank_accounts` saat create/update/deactivate/reactivate.
- **Guard Metode vs Sumber Dana (`create_draft` & `post`):** `PayrollPaymentService._validate_method_and_source` dan `isSourceCompatibleWithMethod` di `PayrollPaymentsPage.jsx` menyatukan aturan (`TRANSFER`/`BANK_TRANSFER`/`GIRO` -> non-`CASH`, `TUNAI`/`CASH`/`KAS_KECIL` -> `CASH`, menolak `POTONG_DP`/`SETTLEMENT`, memastikan rekening aktif) tanpa mengubah `is_non_cash` pada `seed_payment_methods.json`.
- **UI & API Sumber Dana:** `payroll_payment_router.py` memvalidasi `SumberDanaBody` melalui `_validate_sumber_dana_body` dan `BankAccountsPage.jsx` menyediakan tabel + modal CRUD Master Sumber Dana Pembayaran melalui `src/api/payroll.js`.

### 3. Perbandingan (Old vs New)

```python
# OLD (Terdokumentasi di SELFBRIEF_PERBAIKAN_TERPADU.md pra-perbaikan):
# 1. PayrollPaymentRepository.ensure_corporate_sources hanya berjalan saat COUNT(*)=0
#    tanpa sinkronisasi saat put_settings('akun_kas') atau update bank_accounts.
# 2. PayrollPaymentService tidak memanggil validasi kompatibilitas metode vs sumber dana.
# 3. PayrollPaymentsPage.jsx#L662-665 memakai `(m.is_non_cash === 1 ? s.jenis !== 'CASH' : s.jenis === 'CASH')`
#    yang bertabrakan dengan seed_payment_methods.json (`TRANSFER.is_non_cash == 0`).
```

```python
# NEW — Guard akun_kas & sinkronisasi SD-KAS (routes/settings_api.py#L552-L556, #L599-L604):
if k == 'akun_kas':
    assert_asset_coa(
        c, v, 'Kas Tunai Utama',
        forbid_anchors=('ROLE_BANK_ACCOUNT', 'ROLE_CLEARING_BANK'),
    )
...
if 'akun_kas' in data:
    hb_row = c.execute("SELECT value FROM settings WHERE key = 'head_branch_id'").fetchone()
    hb_id = int(hb_row['value']) if hb_row and str(hb_row['value'] or '').isdigit() else 0
    if hb_id > 0 and c.execute("SELECT 1 FROM branches WHERE branch_id = ?", (hb_id,)).fetchone():
        from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
        PayrollPaymentRepository.sync_kas_source(c, data['akun_kas'], hb_id, actor=username)
```

```python
# NEW — Guard metode vs sumber dana pada create_draft & post (payroll/services/payroll_payment_service.py#L276-L309):
if m_upper in ('POTONG_DP', 'SETTLEMENT'):
    raise HTTPException(400, f"Metode '{m_upper}' tidak berlaku untuk pembayaran payroll.")
elif m_upper in ('TRANSFER', 'BANK_TRANSFER', 'GIRO'):
    if s_jenis not in ('BANK', 'EWALLET', 'GIRO_CLEARING'):
        raise HTTPException(
            400,
            f"Metode '{m_upper}' harus menggunakan sumber dana non-tunai (Bank/E-Wallet/Giro), bukan '{s_jenis}'.",
        )
elif m_upper in ('TUNAI', 'CASH', 'KAS_KECIL'):
    if s_jenis != 'CASH':
        raise HTTPException(
            400,
            f"Metode '{m_upper}' harus menggunakan sumber dana Kas Tunai (CASH), bukan '{s_jenis}'.",
        )
```

```javascript
// NEW — Filter tunggal metode vs sumber dana (frontend-v2/src/pages/PayrollPaymentsPage.jsx#L33-L48):
const isSourceCompatibleWithMethod = (method, source) => {
  if (!source) return false;
  if (!method) return true;
  const mKode = String(method.kode || '').toUpperCase();
  const sJenis = String(source.jenis || '').toUpperCase();
  if (PAYROLL_EXCLUDED_METHODS.has(mKode)) return false;
  if (mKode === 'TUNAI' || mKode === 'CASH' || mKode === 'KAS_KECIL') return sJenis === 'CASH';
  if (mKode === 'TRANSFER' || mKode === 'BANK_TRANSFER' || mKode === 'GIRO') {
    return sJenis === 'BANK' || sJenis === 'EWALLET' || sJenis === 'GIRO_CLEARING';
  }
  if (mKode === 'CASH_BANK') return true;
  if (typeof method.is_non_cash === 'number') {
    return method.is_non_cash === 1 ? sJenis !== 'CASH' : true;
  }
  return true;
};
```

---

## Bagian 2 — Kelompok B & #5 (`REP`, `SAL`, `PUR`, `INV`, `PAY`, `CFG`): Eliminasi COA Tebakan/Hardcoded & Pensiun 5 Key Legacy

### 1. Alasan & Latar Belakang
- Beberapa modul masih menyimpan fallback ke kode COA literal `'1150017'`, menebak akun via `ORDER BY c.kode ASC LIMIT 1` atau `LIKE '%uang muka%pelanggan%'`, serta membaca 5 key settings legacy (`akun_piutang_karyawan`, `akun_pph23_piutang`, `akun_dp_pelanggan`, `akun_pendapatan`, `akun_selisih_pembulatan_persediaan`).
- Selain itu, `upah_service.py` (domain `TUKANG`) sebelumnya mengambil piutang kasbon kelebihannya dari `akun_piutang_karyawan`, tercampur dengan domain `EMPLOYEE`.
- `config/seed_inventory.json` masih menyertakan field COA hardcoded pada kategori `UMUM`, dan skrip manual PILAR di `tools/` berisiko dijalankan pada DB non-PILAR tanpa konfirmasi eksplisit.

### 2. Logika Sistem
- **Fail-Closed & Canonical Only:** `reports_api.py` membuang literal `'1150017'` dan `'akun_pph23_piutang'` (`UNCONFIGURED` bila `akun_pph_dibayar_dimuka` kosong); `contractor_billing_api.py` membuang `LIMIT 1` / `LIKE` dan mewajibkan `HTTPException(400)` melalui `_resolve_project_revenue_coa`, `_resolve_dp_coa`, serta `_resolve_retention_ar_coa` (`assert_asset_coa`). Seluruh fallback legacy di `sales_api.py`, `purchase_api.py`, `customer_dp_api.py`, `direct_sales_api.py`, `inventory_api.py`, dan `core/settings.py` dibersihkan ke key kanoniknya.
- **Pemisahan Kasbon Tukang vs Karyawan:** `upah_service.py` memakai `accounts["kasbon"]` (`akun_kasbon_tk`), sedangkan `gaji_service.py` memakai `accounts["kasbon"]` (`akun_kasbon_employee`).
- **Pensiun 5 Key Legacy:** seluruh 5 key dipindah ke `SUPERSEDED_LEGACY_RULES` (`clear_mode: "DELETE_ROW"`, `BACKEND_MIRROR_PAIRS = {}`) di `core/settings_hygiene.py`, dihapus dari `_COA_KEYS` / `_ALLOWED_SETTINGS_KEYS` & `config/seed_settings.json`, serta otomatis dibersihkan via `DELETE` + `audit_log` saat key kanonik disimpan di `settings_api.py`.
- **Zero-COA Seeding & Pengaman Skrip PILAR:** field `coa_*` pada `config/seed_inventory.json` dihapus, dan skrip manual PILAR diberi guard `--confirm-pilar-template` / validasi kesesuaian COA DB.

### 3. Perbandingan (Old vs New)

```python
# OLD (Terdokumentasi di SELFBRIEF_PERBAIKAN_TERPADU.md pra-perbaikan):
# 1. routes/reports_api.py#L223, #L435:
#    pph23_coa = get_setting(c, 'akun_pph_dibayar_dimuka') or get_setting(c, 'akun_pph23_piutang') or '1150017'
# 2. routes/contractor_billing_api.py#L118-126, #L164-170:
#    Fallback ORDER BY c.kode ASC LIMIT 1 (PL/K) & LIKE '%uang muka%pelanggan%' / LIKE '%dp%pelanggan%'.
# 3. payroll/services/upah_service.py#L578 & gaji_service.py#L602:
#    Memanggil fallback akun_piutang_karyawan yang menyatukan domain TUKANG ke karyawan.
```

```python
# NEW — Panel PPh 23 jujur fail-closed tanpa literal '1150017' (routes/reports_api.py#L223-L243):
pph23_coa = (get_setting(c, 'akun_pph_dibayar_dimuka') or '').strip()
if pph23_coa:
    pph23_status = "CONFIGURED"
    ...
else:
    pph23_status = "UNCONFIGURED"
    pph23_records = []
```

```python
# NEW — Resolusi kanonik retensi & DP kontraktor tanpa LIKE / fallback (routes/contractor_billing_api.py#L145-L179):
def _resolve_dp_coa(c, required: bool = False) -> Optional[str]:
    akun_dp = (get_setting(c, "akun_uang_muka_customer", "") or "").strip()
    if not akun_dp:
        if required:
            raise HTTPException(
                400,
                "Pengaturan 'Uang Muka Pelanggan' (akun_uang_muka_customer) belum dikonfigurasi untuk memotong DP.",
            )
        return None
    ...

def _resolve_retention_ar_coa(c) -> str:
    coa_k = require_setting(c, "akun_piutang_retensi", "Piutang Retensi Proyek")
    assert_asset_coa(c, coa_k, "Akun Piutang Retensi Proyek")
    return coa_k
```

```python
# NEW — Pensiun 5 key legacy dengan DELETE + audit_log (routes/settings_api.py#L521-L537, #L591-L597):
canonical_retired_pairs = {
    'akun_beban_selisih_persediaan': 'akun_selisih_pembulatan_persediaan',
    'akun_pph_dibayar_dimuka': 'akun_pph23_piutang',
    'akun_kasbon_employee': 'akun_piutang_karyawan',
    'akun_uang_muka_customer': 'akun_dp_pelanggan',
    'akun_pendapatan_utama': 'akun_pendapatan',
}
retired_deletes = []
for canonical_key, legacy_key in canonical_retired_pairs.items():
    if canonical_key in data:
        legacy_row = c.execute(
            "SELECT value FROM settings WHERE key = ?",
            (legacy_key,),
        ).fetchone()
        if legacy_row is not None:
            c.execute("DELETE FROM settings WHERE key = ?", (legacy_key,))
            retired_deletes.append((legacy_key, legacy_row['value']))
```

---

## Bagian 3 — Kelompok C, Audit DB Produksi (`tools/audit_production_post_fix.py`), & Hardening Kasbon (`payroll/services/kasbon_service.py`)

### 1. Alasan & Latar Belakang
- Dibutuhkan alat audit produksi read-only-by-default & `--apply` atomik untuk memverifikasi keutuhan `coffee - REMBRANDT.db`, membersihkan 5 key legacy, menyinkronkan `SD-KAS` (`1110010` -> `1100010`), dan menyelaraskan 2 kasbon non-aktif warisan (`KSBRMB-2609-001` & `KSBRMB-2609-002`) yang sudah memiliki `is_active = 0` dan jurnal pembalik `REV-KSBRMB-*` namun label `status`-nya tertinggal `'DRAFT'`.
- Pada audit kode `payroll/services/kasbon_service.py`, ditemukan: (a) duplikasi query mutasi bank + baris mati `is_direct = True` setelah `return` pada `post_kasbon`, (b) belum adanya validasi `ref_bank_index` pada mode `DRAFT`, dan (c) belum adanya guard terhadap jurnal aktif/void saat `del_kasbon` (`DRAFT`) atau `disburse_kasbon`.

### 2. Logika Sistem
- `tools/audit_production_post_fix.py` secara default membuka koneksi `?mode=ro`; saat `--apply` membuat backup fisik `.bak_postfix_<timestamp>.db`, menjalankan hygiene 5 key retired, menyinkronkan `SD-KAS`/`SD-{bank_kode}`, serta menyelaraskan baris `kasbon` dengan `is_active=0 AND status<>'VOID'` hanya jika `safe_to_align` (`journal_header` tidak ada atau sudah `is_void=1` / ber-reversal) disertai `audit_log` dan `PRAGMA foreign_key_check`.
- `payroll/services/kasbon_service.py` mengekstrak helper bersama `_validate_staging_db_statement` (dipakai pada `_resolve_credit_coa`, `post_kasbon` mode `DRAFT`, dan `put_kasbon` tanpa mengklaim `bank_statements`) serta `_assert_no_draft_journal_conflict` (dipakai pada `del_kasbon` mode `DRAFT` untuk menolak `409` bila ada jurnal aktif dan pada `disburse_kasbon` untuk mencegah tabrakan `idx_jh_source`).

### 3. Perbandingan (Old vs New)

```python
# OLD (tools/audit_production_post_fix.py L246-248 sebelum penyelarasan kasbon void):
"kasbon_summary": c.execute(
    "SELECT status, COUNT(*) AS cnt, COALESCE(SUM(nominal), 0) AS total_sen FROM kasbon GROUP BY status ORDER BY status"
).fetchall(),
```

```python
# NEW (tools/audit_production_post_fix.py#L246-L273, #L456-L509):
"kasbon_summary": c.execute(
    "SELECT status, is_active, COUNT(*) AS cnt, COALESCE(SUM(nominal), 0) AS total_sen "
    "FROM kasbon GROUP BY status, is_active ORDER BY is_active DESC, status"
).fetchall(),
"kasbon_void_drift": [
    {
        **r,
        "safe_to_align": bool(
            not r["jh_kode"] or int(r["jh_is_void"] or 0) == 1 or bool(r["rev_kode"])
        ),
    }
    for r in c.execute(
        """
        SELECT k.kode, k.tanggal, k.status, k.is_active, k.nominal,
               k.updated_at, k.updated_by, k.void_at, k.void_by, k.void_reason,
               jh.kode AS jh_kode, jh.is_void AS jh_is_void,
               jh.void_at AS jh_void_at, jh.void_by AS jh_void_by,
               rev.kode AS rev_kode
        FROM kasbon k
        LEFT JOIN journal_header jh
               ON jh.source_type = 'kasbon' AND jh.source_kode = k.kode
        LEFT JOIN journal_header rev
               ON rev.reversal_of_kode = jh.kode AND rev.is_void = 0
        WHERE k.is_active = 0 AND k.status <> 'VOID'
        ORDER BY k.kode
        """
    ).fetchall()
],
```

```python
# OLD (payroll/services/kasbon_service.py L138-156, L223-252, L491-493 sebelum refactor):
if getattr(b, 'ref_bank_index', None):
    ...
    stmt = c.execute(
        "SELECT account_id FROM bank_statements "
        "WHERE index_id=? AND branch_id=? AND status='STAGING' "
        "AND COALESCE(TRIM(ref_module),'')='' AND COALESCE(TRIM(ref_kode),'')=''",
        (b.ref_bank_index, branch_id)
    ).fetchone()
    ...
# Pada post_kasbon DRAFT: tidak memvalidasi ref_bank_index; pada direct disburse L252:
if b.ref_bank_index:
    is_direct = True  # post_kasbon selalu direct disburse
    verify_and_claim_bank_statement(...)
# Pada del_kasbon DRAFT: langsung mem-void tanpa cek journal_header aktif.
```

```python
# NEW (payroll/services/kasbon_service.py#L137-L196, #L263-L294, #L370, #L537-L538):
@staticmethod
def _validate_staging_db_statement(c, ref_bank_index: str) -> dict:
    """Validasi mutasi bank STAGING arah DB milik cabang aktif tanpa mengklaimnya."""
    from core.settings import get_head_branch_id
    branch_id = get_current_branch_id(c)
    head_branch_id = get_head_branch_id(c)
    stmt = c.execute(
        """
        SELECT bs.index_id, bs.status, bs.arah, bs.ref_module, bs.ref_kode,
               ba.kode AS bank_account_kode, ba.coa_kode
        FROM bank_statements bs
        JOIN bank_accounts ba
          ON ba.id = bs.account_id AND ba.branch_id = :head_branch_id AND ba.is_active = 1
        WHERE bs.index_id = :index_id AND bs.branch_id = :branch_id
        """,
        {"index_id": ref_bank_index, "branch_id": branch_id, "head_branch_id": head_branch_id},
    ).fetchone()
    if not stmt:
        raise HTTPException(404, "Mutasi bank tidak ditemukan atau rekening bank tidak aktif pada cabang.")
    if stmt["status"] != "STAGING":
        raise HTTPException(409, f"Mutasi bank tidak valid: status '{stmt['status']}', bukan STAGING.")
    if (stmt["ref_module"] or "").strip() or (stmt["ref_kode"] or "").strip():
        raise HTTPException(409, f"Mutasi bank sudah diklaim oleh {stmt['ref_module']}#{stmt['ref_kode']}.")
    if stmt["arah"] != "DB":
        raise HTTPException(400, f"Arah mutasi bank harus 'DB', tercatat '{stmt['arah']}'.")
    if not stmt["coa_kode"]:
        raise HTTPException(400, "Rekening bank tidak memiliki COA terkait.")
    return dict(stmt)

@staticmethod
def _assert_no_draft_journal_conflict(c, kode: str, *, allow_voided_source: bool) -> None:
    """Tolak operasi DRAFT bila masih terdapat jejak jurnal pada journal_header."""
    existing = c.execute(
        """
        SELECT kode, is_void
        FROM journal_header
        WHERE (source_type = 'kasbon' AND source_kode = :kode)
           OR (kode = :kode AND COALESCE(reversal_of_kode, '') = '')
        LIMIT 1
        """,
        {"kode": kode},
    ).fetchone()
    if not existing:
        return
    if int(existing["is_void"] or 0) == 0:
        raise HTTPException(
            409,
            f"Draf kasbon '{kode}' memiliki jurnal GL aktif ({existing['kode']}); "
            "lakukan void atau audit jurnal terlebih dahulu.",
        )
    if not allow_voided_source:
        raise HTTPException(
            409,
            f"Kasbon '{kode}' sudah memiliki riwayat jurnal void ({existing['kode']}); "
            "buat dokumen kasbon baru untuk pencairan ulang.",
        )
```
