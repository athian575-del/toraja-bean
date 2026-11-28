import re
from typing import Optional, Tuple
from fastapi import HTTPException
from .db_adapter import db


def get_setting(c, key: str, default: str = '') -> str:
    r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return r['value'] if r else default


def get_pkp_declaration(c) -> dict:
    """
    Single read door for the PKP declaration triple (TASK C,
    WP-2026-09-21-TASK-C). Returns stripped string values.

    ACCOUNTING NOTE (updated TASK I, WP-2026-09-21-TASK-I):
    pkp_effective_date is declaration metadata AND now also a write-time
    output-side boundary: assert_pkp_effective_for_date() enforces that
    sales invoices and customer DP records cannot carry PPN before the
    masa pajak of the PKP designation. Purchase side (PPN Masukan) remains
    switch-based per TASK E Option A. Never re-derive PKP status from the date.
    """
    return {
        'status_pkp': (get_setting(c, 'status_pkp', '0') or '0').strip(),
        'pkp_effective_date': (get_setting(c, 'pkp_effective_date') or '').strip(),
        'pkp_revoked_date': (get_setting(c, 'pkp_revoked_date') or '').strip(),
        'npwp': (get_setting(c, 'npwp') or '').strip(),
    }


def is_pph21_withholder(c) -> bool:
    """
    Menentukan apakah entitas wajib memotong PPh 21 (Badan Hukum / PT / CV)
    atau Non-Pemotong (UMKM / Usaha Perorangan).
    Default '1' (Pemotong) untuk menjaga backward compatibility entitas lama.
    """
    val = (get_setting(c, 'status_pemotong_pph21', '1') or '1').strip()
    return val == '1'


def is_inventory_enabled(c) -> bool:
    """
    Menentukan apakah fitur manajemen stok & gudang (modul inventori penuh) aktif.
    Memeriksa settings ('inv_enabled', fallback legacy 'inventory_enabled') terlebih dahulu;
    hanya memeriksa registry modul ('M-146', 'inventory') bila key settings belum terdefinisi.
    Fail-closed ke False.
    """
    for key in ('inv_enabled', 'inventory_enabled'):
        s_val = get_setting(c, key, '')
        if s_val != '':
            return str(s_val).strip().lower() in ('1', 'true')

    row = c.execute(
        "SELECT is_active FROM module_registry WHERE module_key IN ('M-146', 'inventory') "
        "ORDER BY CASE WHEN module_key = 'M-146' THEN 0 ELSE 1 END LIMIT 1"
    ).fetchone()
    if row:
        val = row['is_active'] if hasattr(row, '__getitem__') else getattr(row, 'is_active', 0)
        return bool(int(val) == 1)
    return False


def require_inventory_enabled(c) -> None:
    """Menolak operasional gudang/stok (HTTP 403) ketika inv_enabled nonaktif."""
    if not is_inventory_enabled(c):
        raise HTTPException(
            403,
            "Modul Inventori & Logistik saat ini dinonaktifkan (inv_enabled = 0). "
            "Aktifkan di Pengaturan → Modul jika ingin mengelola stok gudang.",
        )


def is_pkp_effective_for_date(c, tanggal: str) -> bool:
    """
    Evaluasi status PKP bertanggal untuk pembelian (AP) & penjualan (AR) sesuai PMK 164/2023.
    Mendukung model 1 interval [pkp_effective_date, pkp_revoked_date).
    - pkp_effective_date: hari pertama perusahaan berstatus PKP (inklusif).
    - pkp_revoked_date: hari pertama pencabutan status PKP (eksklusif).

    Fail-closed:
    - Jika status_pkp == '1' namun pkp_effective_date belum diisi, raise HTTP 400.
    - Mengembalikan True jika tanggal transaksi berada dalam interval PKP aktif atau historis.
    - Mengembalikan False jika di luar interval atau belum pernah PKP.
    """
    status_pkp = str(get_setting(c, 'status_pkp', '0') or '0').strip()
    effective = (get_setting(c, 'pkp_effective_date') or '').strip()
    revoked = (get_setting(c, 'pkp_revoked_date') or '').strip()

    if status_pkp == '1' and not effective:
        raise HTTPException(
            400,
            "Perusahaan terdaftar PKP namun tanggal efektif (pkp_effective_date) belum diisi. "
            "Lengkapi tanggal surat pengukuhan PKP pada Pengaturan \u25b8 Profil Perusahaan."
        )

    if not effective:
        return False

    t_str = str(tanggal)[:10]
    eff_str = str(effective)[:10]

    if t_str < eff_str:
        return False

    if revoked:
        rev_str = str(revoked)[:10]
        if t_str >= rev_str:
            return False

    if status_pkp != '1' and not revoked:
        return False

    return True


def assert_pkp_effective_for_date(c, tanggal: str) -> None:
    """
    PKP Temporal Guard sisi Penjualan/Output (AR) — PMK 164/2023.
    Memastikan bahwa pemungutan PPN Keluaran hanya sah jika tanggal transaksi
    berada dalam interval efektif PKP [pkp_effective_date, pkp_revoked_date).
    """
    if is_pkp_effective_for_date(c, tanggal):
        return

    status_pkp = str(get_setting(c, 'status_pkp', '0') or '0').strip()
    effective = (get_setting(c, 'pkp_effective_date') or '').strip()
    revoked = (get_setting(c, 'pkp_revoked_date') or '').strip()
    t_str = str(tanggal)[:10]

    if status_pkp != '1' and not revoked:
        raise HTTPException(
            400,
            "Perusahaan belum mendeklarasikan status PKP. "
            "Aktifkan opsi 'Perusahaan terdaftar PKP' pada Pengaturan \u25b8 Profil Perusahaan "
            "(setting: status_pkp) sebelum memungut PPN."
        )

    if effective and t_str < effective[:10]:
        raise HTTPException(
            400,
            f"PPN tidak dapat dipungut: transaksi tertanggal {tanggal} berada sebelum "
            f"masa pajak pengukuhan PKP ({effective}). PPN Keluaran hanya sah sejak "
            f"masa pajak pengukuhan (PMK 164/2023) (setting: status_pkp)."
        )

    if revoked and t_str >= revoked[:10]:
        raise HTTPException(
            400,
            f"PPN tidak dapat dipungut: transaksi tertanggal {tanggal} berada pada atau setelah "
            f"tanggal efektif pencabutan PKP ({revoked}) (setting: status_pkp)."
        )

    raise HTTPException(
        400,
        "Perusahaan belum mendeklarasikan status PKP (setting: status_pkp) pada tanggal transaksi tersebut."
    )


def get_current_branch_id_raw(c) -> int:

    val = get_setting(c, 'current_branch_id', '0')
    return int(val) if val.isdigit() else 0


def get_current_branch_id(c) -> int:
    branch_id = get_current_branch_id_raw(c)
    if branch_id == 0:
        raise HTTPException(
            400,
            "Sistem Terkunci: Posisi Node (current_branch_id) belum disetel (Masih 00000). "
            "Harap atur posisi di Pengaturan Sistem."
        )
    # Validasi branch_id ada di tabel branches
    row = c.execute("SELECT branch_id FROM branches WHERE branch_id=?", (branch_id,)).fetchone()
    if not row:
        raise HTTPException(
            400,
            f"Branch ID {branch_id} tidak valid atau tidak terdaftar di sistem."
        )
    return branch_id


def get_head_branch_id(c) -> int:
    val = get_setting(c, 'head_branch_id', '0')
    branch_id = int(val) if val.isdigit() else 0
    if branch_id == 0:
        raise HTTPException(
            400,
            "Sistem Terkunci: Kantor Pusat (head_branch_id) belum disetel (Masih 00000)."
        )
    row = c.execute("SELECT branch_id FROM branches WHERE branch_id=?", (branch_id,)).fetchone()
    if not row:
        raise HTTPException(
            400,
            f"Head Branch ID {branch_id} tidak valid atau tidak terdaftar di sistem."
        )
    return branch_id


def get_entity_legal_type(c) -> str:
    """Return normalized entity_legal_type ('BADAN' or 'PRIBADI')."""
    val = (get_setting(c, 'entity_legal_type', 'BADAN') or 'BADAN').strip().upper()
    return val if val in ('BADAN', 'PRIBADI') else 'BADAN'


def require_setting(c, key: str, label: str = None) -> str:
    val = get_setting(c, key)
    if not val:
        lbl = label if label else key
        raise HTTPException(
            400,
            f"Akun '{lbl}' belum dikonfigurasi di Settings. "
            f"Silakan isi Settings → Akun Sistem terlebih dahulu."
        )
    return val


def assert_leaf_coa(c, kode: str, label: str = 'COA'):
    if not kode:
        return
    c.execute("SELECT is_leaf, nama FROM coa WHERE kode=? AND is_active=1", (kode,))
    r = c.fetchone()
    if not r:
        raise HTTPException(400, f"{label} '{kode}' tidak ditemukan atau tidak aktif.")
    if r['is_leaf'] != 1:
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' adalah akun induk dan tidak bisa "
            f"dipakai langsung dalam transaksi. Pilih akun detail (anak)."
        )


def assert_equity_coa(c, kode: str, label: str, *, contra: bool = False) -> None:
    """Validate that a COA code is an active leaf Balance-Sheet Equity account.

    When contra=False: rejects liability categories and Prive contra accounts.
    When contra=True: requires Equity category (normal_balance='K') with contra marker.
    """
    assert_leaf_coa(c, kode, label)
    cat = c.execute("""
        SELECT c.nama, c.is_contra, c.anchor_1,
               cat.report_type, cat.normal_balance, cat.nama AS cat_nama
        FROM coa c
        JOIN coa_categories cat ON cat.id = c.category_id
        WHERE c.kode = ?
    """, (kode,)).fetchone()
    cat_nama_low = (cat.get('cat_nama') or '').lower() if cat else ''
    is_equity_bs = bool(
        cat
        and cat['report_type'] == 'BS'
        and cat['normal_balance'] == 'K'
        and 'kewajiban' not in cat_nama_low
        and 'hutang' not in cat_nama_low
        and 'liabilitas' not in cat_nama_low
    )
    has_contra_marker = bool(
        cat
        and (
            cat.get('is_contra') == 1
            or cat.get('anchor_1') == 'ROLE_EQUITY_PRIVE'
            or 'prive' in (cat.get('nama') or '').lower()
        )
    )
    if contra:
        if not is_equity_bs or not has_contra_marker:
            raise HTTPException(
                400,
                f"{label} '{kode}' harus merupakan akun Neraca Ekuitas Kontra (Prive) dengan saldo normal kategori Kredit.",
            )
    else:
        if not is_equity_bs or has_contra_marker:
            raise HTTPException(
                400,
                f"{label} '{kode}' harus merupakan akun Neraca (Ekuitas) dengan saldo normal Kredit.",
            )


def _is_cogs_coa_row(cat) -> bool:
    """Identify COGS/HPP accounts structurally via taxonomy anchor or category/account naming."""
    if not cat:
        return False
    anchor_val = (cat.get('anchor_1') if hasattr(cat, 'get') else cat['anchor_1']) or ''
    anchor_val = str(anchor_val).strip()
    if anchor_val == 'ROLE_COGS':
        return True
    if anchor_val:
        return False
    cat_nama_low = str((cat.get('cat_nama') if hasattr(cat, 'get') else cat['cat_nama']) or '').lower()
    coa_nama_low = str((cat.get('nama') if hasattr(cat, 'get') else cat['nama']) or '').lower()
    return any(
        tok in cat_nama_low or tok in coa_nama_low
        for tok in ('hpp', 'beban pokok', 'harga pokok')
    )


def assert_expense_coa(
    c,
    kode: str,
    label: str = 'Akun Beban',
    *,
    allow_contra: bool = False,
    allow_hpp: bool = True,
    allow_operational: bool = True,
) -> None:
    """Validate that a COA code is an active leaf Profit-Loss Expense/HPP account (PL / Debet)."""
    if not kode or not str(kode).strip():
        return
    assert_leaf_coa(c, kode, label)
    cat = c.execute("""
        SELECT c.nama, c.is_contra, c.anchor_1,
               cat.report_type, cat.normal_balance, cat.nama AS cat_nama
        FROM coa c
        JOIN coa_categories cat ON cat.id = c.category_id
        WHERE c.kode = ?
    """, (kode,)).fetchone()
    if not cat or cat['report_type'] != 'PL' or cat['normal_balance'] != 'D':
        cat_info = cat['cat_nama'] if cat else 'Tidak diketahui'
        raise HTTPException(
            400,
            f"{label} '{kode}' harus merupakan akun Beban/HPP (Laba Rugi, Saldo Normal Debet), "
            f"bukan akun {cat_info}.",
        )
    is_contra_val = int((cat.get('is_contra') if hasattr(cat, 'get') else cat['is_contra']) or 0)
    anchor_val = str((cat.get('anchor_1') if hasattr(cat, 'get') else cat['anchor_1']) or '').strip()
    if not allow_contra and (is_contra_val != 0 or anchor_val == 'ROLE_EXPENSE_CONTRA'):
        raise HTTPException(
            400,
            f"{label} '{kode} — {cat['nama']}' adalah akun kontra beban dan tidak dapat digunakan.",
        )
    is_cogs = _is_cogs_coa_row(cat)
    if not allow_hpp and is_cogs:
        raise HTTPException(
            400,
            f"{label} '{kode} — {cat['nama']}' merupakan akun HPP/Beban Pokok. "
            f"Gunakan akun Beban Operasional/Lain-lain non-HPP (PSAK 14).",
        )
    if not allow_operational and not is_cogs:
        raise HTTPException(
            400,
            f"{label} '{kode} — {cat['nama']}' merupakan akun Beban Operasional/Lain-lain, "
            f"bukan akun HPP/Beban Pokok (ROLE_COGS).",
        )


def assert_revenue_coa(c, kode: str, label: str = 'Akun Pendapatan') -> None:
    """Validate that a COA code is an active leaf non-contra Profit-Loss Revenue account (PL / Kredit)."""
    if not kode or not str(kode).strip():
        return
    assert_leaf_coa(c, kode, label)
    cat = c.execute("""
        SELECT c.nama, c.is_contra, c.anchor_1,
               cat.report_type, cat.normal_balance, cat.nama AS cat_nama
        FROM coa c
        JOIN coa_categories cat ON cat.id = c.category_id
        WHERE c.kode = ?
    """, (kode,)).fetchone()
    if not cat or cat['report_type'] != 'PL' or cat['normal_balance'] != 'K':
        cat_info = cat['cat_nama'] if cat else 'Tidak diketahui'
        raise HTTPException(
            400,
            f"{label} '{kode}' harus merupakan akun Pendapatan (Laba Rugi, Saldo Normal Kredit), "
            f"bukan akun {cat_info}.",
        )
    is_contra_val = int((cat.get('is_contra') if hasattr(cat, 'get') else cat['is_contra']) or 0)
    if is_contra_val != 0:
        raise HTTPException(
            400,
            f"{label} '{kode} — {cat['nama']}' adalah akun kontra pendapatan dan tidak dapat digunakan.",
        )


def assert_asset_coa(
    c,
    kode: str,
    label: str = 'COA Aset',
    *,
    forbid_anchors: tuple[str, ...] = (),
) -> None:
    """Validate that a COA code is an active non-contra leaf Balance-Sheet Asset account (BS / Debet)."""
    if not kode or not str(kode).strip():
        return
    assert_leaf_coa(c, kode, label)
    r = c.execute("""
        SELECT c.kode, c.nama, c.is_contra, c.anchor_1,
               cat.report_type, cat.normal_balance, cat.nama AS cat_nama
        FROM coa c
        JOIN coa_categories cat ON cat.id = c.category_id
        WHERE c.kode = ?
    """, (kode,)).fetchone()
    if not r or r['report_type'] != 'BS' or r['normal_balance'] != 'D':
        cat_info = r['cat_nama'] if r else 'Tidak diketahui'
        raise HTTPException(
            400,
            f"{label} '{kode}' harus merupakan akun Aset (Neraca, Saldo Normal Debet), "
            f"bukan akun {cat_info}.",
        )
    is_contra_val = int((r.get('is_contra') if hasattr(r, 'get') else r['is_contra']) or 0)
    if is_contra_val != 0:
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' adalah akun kontra aset dan tidak dapat digunakan sebagai {label}.",
        )
    anchor_val = str((r.get('anchor_1') if hasattr(r, 'get') else r['anchor_1']) or '').strip()
    if forbid_anchors and anchor_val in forbid_anchors:
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' bertaksonomi '{anchor_val}' dan tidak sesuai untuk {label}.",
        )


def assert_inventory_asset_coa(c, kode: str, label: str = 'COA Persediaan') -> None:
    """Validate that a COA code is an active leaf non-contra Inventory Asset (BS / Debet, bukan Kas/Bank/Piutang)."""
    if not kode or not str(kode).strip():
        return
    assert_leaf_coa(c, kode, label)
    r = c.execute("""
        SELECT c.kode, c.nama, c.is_contra, c.anchor_1,
               cat.report_type, cat.normal_balance, cat.nama AS cat_nama
        FROM coa c
        JOIN coa_categories cat ON cat.id = c.category_id
        WHERE c.kode = ?
    """, (kode,)).fetchone()
    if not r or r['report_type'] != 'BS' or r['normal_balance'] != 'D':
        cat_info = r['cat_nama'] if r else 'Tidak diketahui'
        raise HTTPException(
            400,
            f"{label} '{kode}' harus merupakan akun Aset (Neraca, Saldo Normal Debet), "
            f"bukan akun {cat_info}.",
        )
    is_contra_val = int((r.get('is_contra') if hasattr(r, 'get') else r['is_contra']) or 0)
    if is_contra_val != 0:
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' adalah akun kontra aset dan tidak dapat digunakan sebagai {label}.",
        )
    anchor_val = str((r.get('anchor_1') if hasattr(r, 'get') else r['anchor_1']) or '').strip()
    nama_upper = (r['nama'] or '').upper()
    disallowed_anchors = {
        'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT', 'ROLE_CLEARING_BANK',
        'ROLE_RECEIVABLE_TRADE', 'ROLE_RECEIVABLE_RETENTION',
        'ROLE_ADVANCE_EMPLOYEE', 'ROLE_ADVANCE_OWNER', 'ROLE_PREPAYMENT_VENDOR',
        'ROLE_TAX_PREPAID',
    }
    if (
        anchor_val in disallowed_anchors
        or 'KAS' in nama_upper
        or 'BANK' in nama_upper
        or 'PIUTANG' in nama_upper
    ):
        raise HTTPException(
            400,
            f"Akun '{kode} — {r['nama']}' tidak valid untuk {label}. Akun Kas, Bank, atau Piutang tidak boleh digunakan.",
        )
    is_bank = c.execute("SELECT 1 FROM bank_accounts WHERE coa_kode = ?", (kode,)).fetchone()
    if is_bank:
        raise HTTPException(
            400,
            f"Akun '{kode}' terdaftar sebagai rekening Kas/Bank dan tidak dapat digunakan sebagai {label}.",
        )


def assert_tax_withholding_coa(c, kode: str, pph_jenis: str, label: str = "Akun Potongan PPh") -> None:
    """Memvalidasi kepatuhan akuntansi akun potongan PPh:
    1. Wajib akun leaf dan aktif.
    2. Potongan PPh Final (PPH_FINAL, PPH_FINAL_UMKM, UMKM_FINAL) wajib akun Beban Operasional (PL / Debet).
    3. Potongan PPh 23 wajib akun Aset Lancar / Uang Muka Pajak (BS / Debet).
    Mencegah anomali Negative Money / pendebetan akun Liabilitas (2230016).
    """
    if not kode:
        return
    c.execute(
        "SELECT c.is_leaf, c.nama, cat.report_type, cat.normal_balance, cat.nama as cat_nama "
        "FROM coa c "
        "JOIN coa_categories cat ON cat.id = c.category_id "
        "WHERE c.kode = ? AND c.is_active = 1",
        (kode,),
    )
    r = c.fetchone()
    if not r:
        raise HTTPException(400, f"{label} '{kode}' tidak ditemukan atau tidak aktif.")
    if r['is_leaf'] != 1:
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' adalah akun induk dan tidak bisa "
            f"dipakai langsung dalam transaksi. Pilih akun detail (anak)."
        )

    jenis_upper = (pph_jenis or "").upper().strip()
    if jenis_upper in ("PPH_FINAL", "PPH_FINAL_UMKM", "UMKM_FINAL", "PPH_UMKM", "UMKM", "KONSTRUKSI_FINAL"):
        if r['report_type'] != 'PL' or r['normal_balance'] != 'D':
            raise HTTPException(
                400,
                f"{label} '{kode} — {r['nama']}' tidak valid untuk pemotongan {jenis_upper}. "
                f"Potongan PPh Final penjualan wajib menggunakan akun Beban Operasional (Laba Rugi, Saldo Normal Debet), "
                f"bukan akun {r['cat_nama']} (Neraca)."
            )
    elif jenis_upper == "PPH_23":
        if r['report_type'] != 'BS' or r['normal_balance'] != 'D':
            raise HTTPException(
                400,
                f"{label} '{kode} — {r['nama']}' tidak valid untuk pemotongan {jenis_upper}. "
                f"Potongan PPh 23 penjualan wajib menggunakan akun Aset Lancar / Uang Muka Pajak (Neraca, Saldo Normal Debet), "
                f"bukan akun {r['cat_nama']}."
            )
    else:
        raise HTTPException(
            400,
            f"{label} ditolak: Jenis pemotongan PPh '{pph_jenis}' tidak dikenali. "
            f"Pilihan jenis PPh yang sah: 'PPH_23', 'PPH_FINAL', atau 'PPH_FINAL_UMKM'."
        )


def assert_tax_liability_coa(
    c,
    kode: str,
    label: str = "Akun Utang Pajak",
    account_role_desc: str = "utang pajak",
) -> None:
    """Memvalidasi akun liabilitas pajak (active, leaf, non-contra, BS, saldo normal Kredit, golongan Liabilitas)."""
    if not kode:
        raise HTTPException(400, f"{label} wajib diisi.")
    c.execute(
        "SELECT c.is_leaf, c.is_contra, c.nama, cat.kode as cat_kode, cat.report_type, cat.normal_balance, cat.nama as cat_nama "
        "FROM coa c "
        "JOIN coa_categories cat ON cat.id = c.category_id "
        "WHERE c.kode = ? AND c.is_active = 1",
        (kode,),
    )
    r = c.fetchone()
    if not r:
        raise HTTPException(400, f"{label} '{kode}' tidak ditemukan atau tidak aktif di COA.")
    if r['is_leaf'] != 1:
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' adalah akun induk dan tidak bisa "
            f"dipakai langsung dalam transaksi. Pilih akun detail (leaf)."
        )
    if r['is_contra'] != 0:
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' tidak valid: akun ini berstatus akun kontra (is_contra=1). "
            f"Akun {account_role_desc} wajib berupa akun Liabilitas murni."
        )
    if r['report_type'] != 'BS' or r['normal_balance'] != 'K':
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' tidak valid. "
            f"Akun {account_role_desc} wajib berupa akun Liabilitas (Neraca, Saldo Normal Kredit), "
            f"bukan akun {r['cat_nama']} ({r['report_type']}/{r['normal_balance']})."
        )
    cat_k = str(r['cat_kode'] or '').upper().strip()
    cat_n = str(r['cat_nama'] or '').lower().strip()
    is_equity = cat_k.startswith(('3', 'MOD')) or any(w in cat_n for w in ('modal', 'ekuitas', 'equity'))
    is_liability = cat_k.startswith(('2', 'LIA')) or any(w in cat_n for w in ('liabilitas', 'kewajiban', 'hutang', 'utang', 'liability'))
    if is_equity or not is_liability:
        raise HTTPException(
            400,
            f"{label} '{kode} — {r['nama']}' tidak valid: kategori akun '{r['cat_nama']}' ({r['cat_kode']}) "
            f"bukan golongan Liabilitas / Kewajiban."
        )


def assert_purchase_tax_liability_coa(c, kode: str, label: str = "Akun Utang PPh Pembelian") -> None:
    """Memvalidasi akun pemotongan pajak pembelian (wrapper kompatibel atas assert_tax_liability_coa)."""
    assert_tax_liability_coa(
        c,
        kode,
        label=label,
        account_role_desc="utang pemotongan PPh pembelian",
    )



def assert_partner_tax_compliance(c, partner_type: str, partner_kode: str, existing_npwp: str = None, force_required: bool = False) -> None:
    """
    Validasi kepatuhan NPWP mitra (vendor/customer) fail-closed.
    partner_type: 'vendor' atau 'customer'.
    force_required: Jika True, paksa validasi NPWP terlepas dari setting npwp_{partner_type}_required.
    """
    p_type = str(partner_type).strip().lower()
    setting_key = f"npwp_{p_type}_required"
    label = f"NPWP {p_type.capitalize()} Wajib"
    npwp_required = require_setting(c, setting_key, label)
    is_required = force_required or str(npwp_required).strip().lower() in ('1', 'true')
    if is_required:
        npwp_val = existing_npwp
        if npwp_val is None:
            table = "vendors" if p_type == "vendor" else "customers"
            row = c.execute(f"SELECT npwp FROM {table} WHERE kode = ?", (partner_kode,)).fetchone()
            npwp_val = row["npwp"] if row else None
        # Pengetatan NPWP dummy:
        # Karakter strip '-', string kosong, placeholder tanpa digit, atau digit kurang dari 15
        # (standar format NPWP 15 digit atau NIK 16 digit DJP) serta all-zeros ditolak fail-closed.
        digits_only = re.sub(r'\D', '', str(npwp_val or ''))
        is_dummy = not digits_only or len(digits_only) < 15 or set(digits_only) == {'0'}
        if is_dummy:
            entity_label = "Vendor" if p_type == "vendor" else "Customer"
            raise HTTPException(
                400,
                f"{entity_label} '{partner_kode}' wajib memiliki NPWP/NIK valid berdasarkan pengaturan sistem."
            )


def assert_active_cost_center(
    c,
    cost_center_kode: str,
    context: str = "Transaksi biaya",
    require_exists: bool = False,
    missing_status_code: int = 404,
) -> None:
    """
    Menolak transaksi biaya jika cost center / proyek berstatus Non-Aktif atau is_active=0.
    Fail-closed: Proyek non-aktif ditolak dengan HTTP 400.
    """
    if not cost_center_kode:
        return
    cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cost_center_kode,)).fetchone()
    if require_exists and not cc:
        if missing_status_code == 400:
            raise HTTPException(400, f"Proyek '{cost_center_kode}' tidak ditemukan atau sudah selesai/non-aktif.")
        raise HTTPException(missing_status_code, f"Cost center '{cost_center_kode}' tidak ditemukan")
    if cc:
        status = cc.get('status') if hasattr(cc, 'get') else cc['status']
        is_act = cc.get('is_active') if hasattr(cc, 'get') else cc['is_active']
        status_clean = str(status).strip() if status else ""
        # Fail-closed: Hanya status 'Aktif' dan is_active == 1 yang diizinkan untuk transaksi baru.
        # Menolak status 'Non-Aktif', 'CLOSED', 'SUSPENDED', 'Selesai', atau is_active != 1.
        if status_clean.lower() != 'aktif' or is_act in (0, '0', False, None):
            action_msg = context if context.endswith("ditolak.") else f"{context} baru ditolak."
            raise HTTPException(400, f"Proyek '{cost_center_kode}' sudah berstatus Non-Aktif/Selesai. {action_msg}")


def resolve_inventory_item_coa(
    c,
    category_kode: Optional[str],
    target: str = 'HPP',
    require_leaf: bool = False,
) -> str:
    """
    Auto-resolve COA bertingkat untuk item inventori menggunakan kunci kanonik:
    - target == 'HPP': ambil inv_categories.coa_hpp_kode, fallback ke setting 'inv_coa_hpp'.
    - target == 'PERSEDIAAN': ambil inv_categories.coa_persediaan_kode, fallback ke setting 'inv_coa_persediaan'.
    - target == 'PENJUALAN': ambil inv_categories.coa_penjualan_barang_kode, fallback ke setting 'akun_pendapatan_utama'.
    - target == 'SELISIH': ambil setting 'akun_beban_selisih_persediaan', fallback ke inv_categories.coa_hpp_kode lalu 'inv_coa_hpp'.
    - target == 'SURPLUS': ambil setting 'akun_pendapatan_lain', fallback ke 'akun_pendapatan_utama' (PSAK 1).
    - Jika require_leaf=True dan akun ditemukan: panggil assert_leaf_coa.
    """
    target_upper = (target or 'HPP').strip().upper()
    col_map = {
        'HPP': 'coa_hpp_kode',
        'PERSEDIAAN': 'coa_persediaan_kode',
        'PENJUALAN': 'coa_penjualan_barang_kode',
        'SELISIH': 'coa_hpp_kode',
    }
    fallback_map = {
        'HPP': ['inv_coa_hpp'],
        'PERSEDIAAN': ['inv_coa_persediaan'],
        'PENJUALAN': ['akun_pendapatan_utama'],
        'SELISIH': ['akun_beban_selisih_persediaan', 'inv_coa_hpp'],
        'SURPLUS': ['akun_pendapatan_lain', 'akun_pendapatan_utama'],
    }
    col_name = col_map.get(target_upper, 'coa_hpp_kode')
    resolved = ""

    if target_upper == 'SURPLUS':
        for fb_key in fallback_map['SURPLUS']:
            val = get_setting(c, fb_key, "")
            if val:
                resolved = str(val).strip()
                break
        if resolved and require_leaf:
            assert_leaf_coa(c, resolved)
        return resolved

    if target_upper == 'SELISIH':
        val = get_setting(c, 'akun_beban_selisih_persediaan', "")
        if val:
            resolved = str(val).strip()

    if not resolved and category_kode:
        row_cat = c.execute(
            f"SELECT {col_name} FROM inv_categories WHERE kode = ?",
            (category_kode,)
        ).fetchone()
        if row_cat:
            val = row_cat[col_name] if hasattr(row_cat, '__getitem__') else getattr(row_cat, col_name, None)
            if val:
                resolved = str(val).strip()

    if not resolved:
        for fb_key in fallback_map.get(target_upper, []):
            val = get_setting(c, fb_key, "")
            if val:
                resolved = str(val).strip()
                break

    if resolved and require_leaf:
        assert_leaf_coa(c, resolved)

    return resolved


def resolve_inventory_item_accounts(
    c,
    category_kode: Optional[str],
    require_leaf: bool = False
) -> Tuple[str, str]:
    """
    Mengembalikan (coa_persediaan, coa_hpp) untuk kategori inventori tertentu.
    """
    coa_persediaan = resolve_inventory_item_coa(c, category_kode, target='PERSEDIAAN', require_leaf=require_leaf)
    coa_hpp = resolve_inventory_item_coa(c, category_kode, target='HPP', require_leaf=require_leaf)
    return coa_persediaan, coa_hpp


def assert_head_branch(c, domain: str = "Master Data") -> int:
    """
    Memastikan bahwa node yang sedang aktif adalah Kantor Pusat (head_branch_id).
    Jika node adalah Cabang (current_branch_id != head_branch_id), tolak dengan HTTP 403.
    Mengembalikan branch_id Kantor Pusat jika lolos.
    """
    cur = get_current_branch_id(c)
    head = get_head_branch_id(c)
    if cur != head:
        raise HTTPException(403, f"Otorisasi ditolak. {domain} hanya dapat dikelola di Kantor Pusat.")
    return head
