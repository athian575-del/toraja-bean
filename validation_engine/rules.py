# validation_engine/rules.py — Aturan validasi jurnal (D-094, RC14)
# ─────────────────────────────────────────────────────────────────────────────
# Setiap aturan adalah fungsi independen yang bisa diuji secara unit.
# Semua fungsi raise JournalValidationError — tidak ada HTTPException di sini.
#
# ATURAN AKTIF:
#   V-01  Jurnal WAJIB balance (|Debit - Kredit| ≤ TOLERANCE)   → RULES.md #1
#   V-02  Semua COA WAJIB leaf node (bukan akun parent)         → D-092
#   V-03  no_dokumen WAJIB unik di journal_header               → RULES.md #2
#   V-05  total nominal WAJIB > 0                               → Audit Finding BUG-004
#
# Tambahkan aturan baru di sini sebagai fungsi check_xxx() lalu
# daftarkan di validate_journal_payload() di bagian bawah file ini.
# ─────────────────────────────────────────────────────────────────────────────

from core.money import from_sen, to_sen
from .errors import JournalValidationError

# Toleransi pembulatan floating-point untuk cek balance (Rp 0,01)
# validation_engine/rules.py — Aturan validasi jurnal
from .errors import JournalValidationError
from decimal import Decimal

# Toleransi pembulatan dihapus total. Harus balance absolut (0.00)
BALANCE_TOLERANCE: Decimal = from_sen(0)

def check_balance(payload) -> None:
    total_debit = sum(to_sen(l.debit) for l in payload.lines)
    total_kredit = sum(to_sen(l.kredit) for l in payload.lines)

    if abs(total_debit - total_kredit) > to_sen(BALANCE_TOLERANCE):
        raise JournalValidationError(
            "V-01",
            f"Jurnal '{payload.no_dokumen}' tidak balance: "
            f"Debit {from_sen(total_debit)} ≠ Kredit {from_sen(total_kredit)}"
        )

def check_coa_leaf(c, payload) -> None:
    # Kumpulkan semua coa_kode aktif dalam satu batch query
    active_kodes = [
        line.coa_kode
        for line in payload.lines
        if line.debit > from_sen(0) or line.kredit > from_sen(0)
    ]
    if not active_kodes:
        return

    placeholders = ','.join('?' * len(active_kodes))
    c.execute(
        f"SELECT kode, nama, is_leaf FROM coa WHERE kode IN ({placeholders}) AND is_active=1",
        tuple(active_kodes)
    )
    found = {r['kode']: r for r in c.fetchall()}

    for i, line in enumerate(payload.lines):
        if line.debit <= from_sen(0) and line.kredit <= from_sen(0):
            continue
        kode = line.coa_kode
        rec = found.get(kode)
        if not rec:
            raise JournalValidationError(
                "V-02",
                f"COA baris {i + 1} '{kode}' tidak ditemukan atau tidak aktif."
            )
        if rec['is_leaf'] != 1:
            raise JournalValidationError(
                "V-02",
                f"COA baris {i + 1} '{kode} — {rec['nama']}' adalah akun induk dan tidak bisa "
                f"dipakai langsung dalam transaksi. Pilih akun detail (anak)."
            )

def check_duplicate(c, payload) -> None:
    exists = c.execute(
        "SELECT 1 FROM journal_header WHERE kode=?",
        (payload.no_dokumen,)
    ).fetchone()

    if exists:
        raise JournalValidationError(
            "V-03",
            f"No. Dokumen '{payload.no_dokumen}' sudah digunakan. "
            f"Transaksi tidak boleh dicatat lebih dari satu kali."
        )

_SUBLEDGER_SETTING_KEYS = (
    'akun_um_vendor',
    'akun_hutang',
    'akun_uang_muka_customer',
    'akun_piutang',
    'akun_kas_kecil',
)


def _load_subledger_context(c):
    placeholders = ','.join('?' for _ in _SUBLEDGER_SETTING_KEYS)
    c.execute(
        f"SELECT key, value FROM settings WHERE key IN ({placeholders})",
        _SUBLEDGER_SETTING_KEYS,
    )
    settings = {r['key']: r['value'] for r in c.fetchall()}

    c.execute("SELECT id, kode, parent_id, is_active FROM coa")
    coa_rows = c.fetchall()
    coa_by_kode = {r['kode']: r for r in coa_rows}
    coa_by_id = {r['id']: r for r in coa_rows}
    return settings, coa_rows, coa_by_kode, coa_by_id


def _is_same_or_descendant_node(
    kode: str,
    ancestor_kode: str,
    coa_by_kode: dict,
    coa_by_id: dict,
) -> bool:
    """Cek apakah `kode` adalah akun yang sama atau turunan dari `ancestor_kode` via parent_id traversal."""
    if not ancestor_kode or not kode:
        return False
    if kode == ancestor_kode:
        return True
    anc_row = coa_by_kode.get(ancestor_kode)
    if not anc_row:
        return False
    anc_id = anc_row['id']
    cur_row = coa_by_kode.get(kode)
    if not cur_row:
        return False
    visited = set()
    parent_id = cur_row['parent_id']
    while parent_id is not None:
        if parent_id in visited:
            break  # Cegah infinite loop
        visited.add(parent_id)
        if parent_id == anc_id:
            return True
        p_row = coa_by_id.get(parent_id)
        if not p_row:
            break
        parent_id = p_row['parent_id']
    return False


def resolve_subledger_coa_rules(c) -> dict:
    """
    Sumber tunggal aturan COA subledger vendor (data-blind dari settings + traversal parent_id).
    Menggunakan logika traversal yang sama persis dengan check_subledger() V-04.
    """
    settings, coa_rows, coa_by_kode, coa_by_id = _load_subledger_context(c)
    akun_um_vendor = (settings.get('akun_um_vendor') or '').strip()
    akun_hutang = (settings.get('akun_hutang') or '').strip()

    vendor_kodes = {
        r['kode']
        for r in coa_rows
        if int(r['is_active'] or 0) == 1
        and (
            _is_same_or_descendant_node(r['kode'], akun_um_vendor, coa_by_kode, coa_by_id)
            or _is_same_or_descendant_node(r['kode'], akun_hutang, coa_by_kode, coa_by_id)
        )
    }
    return {
        "vendor_coa_kodes": sorted(vendor_kodes),
        "akun_um_vendor_kode": akun_um_vendor,
        "akun_hutang_kode": akun_hutang,
    }


def check_subledger(c, payload) -> None:
    settings, _, coa_by_kode, coa_by_id = _load_subledger_context(c)

    for i, line in enumerate(payload.lines):
        if line.debit <= from_sen(0) and line.kredit <= from_sen(0):
            continue

        kode = line.coa_kode
        req = ''
        if _is_same_or_descendant_node(kode, settings.get('akun_um_vendor'), coa_by_kode, coa_by_id): req = 'vendor'
        elif _is_same_or_descendant_node(kode, settings.get('akun_uang_muka_customer'), coa_by_kode, coa_by_id): req = 'customer'
        elif _is_same_or_descendant_node(kode, settings.get('akun_kas_kecil'), coa_by_kode, coa_by_id): req = 'person'
        elif _is_same_or_descendant_node(kode, settings.get('akun_piutang'), coa_by_kode, coa_by_id): req = 'customer'
        elif _is_same_or_descendant_node(kode, settings.get('akun_hutang'), coa_by_kode, coa_by_id): req = 'vendor'

        if req == 'customer' and not line.customer_kode:
            raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
        if req == 'vendor' and not line.vendor_kode:
            raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
        if req == 'person' and not (bool(line.employee_kode) ^ bool(line.worker_kode)):
            raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")

def check_min_amount(payload) -> None:
    total_debit = sum(to_sen(l.debit) for l in payload.lines)
    if total_debit <= 0:
        raise JournalValidationError(
            "V-05",
            f"Jurnal '{payload.no_dokumen}' tidak valid: Total nominal harus lebih besar dari 0."
        )

def validate_journal_payload(c, payload) -> None:
    check_balance(payload)
    check_coa_leaf(c, payload)
    check_duplicate(c, payload)
    check_subledger(c, payload)
    check_min_amount(payload)
