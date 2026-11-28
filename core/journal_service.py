from core.time_helper import get_current_time_str, get_current_date_str
# core/journal_service.py — Journal Gateway (RC24-v32 / DBV-19) + Advanced Reversal Protocol
# ─────────────────────────────────────────────────────────────────────────────
# STRICT RULES:
# 1. No soft-deletes (UPDATE is_void=1). All voids MUST generate Reversing Entries.
# 2. Financial amounts MUST be converted to INTEGER (cents) before insertion.
# 3. Period Lock MUST be verified before ANY insert.
# ─────────────────────────────────────────────────────────────────────────────

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Any
from decimal import Decimal
import logging
import re
from fastapi import HTTPException
from validation_engine import validate_journal_payload, JournalValidationError
from validation_engine.rules import _is_same_or_descendant_node
from core.money import to_sen, from_sen
from core.settings import get_current_branch_id

@dataclass
class JournalLine:
    coa_kode: str
    debit: Decimal = from_sen(0)
    kredit: Decimal = from_sen(0)
    keterangan: str = ''
    cost_center: str = ''
    customer_kode: str = ''
    vendor_kode: str = ''
    employee_kode: str = ''
    worker_kode: str = ''

    def __post_init__(self):
        if not isinstance(self.debit, Decimal):
            raise ValueError(f"JournalLine debit harus bertipe Decimal (Rupiah), bukan {type(self.debit)}")
        if not isinstance(self.kredit, Decimal):
            raise ValueError(f"JournalLine kredit harus bertipe Decimal (Rupiah), bukan {type(self.kredit)}")
        if self.debit < from_sen(0):
            raise ValueError("Nilai debit tidak boleh negatif (Negative Money Exploit diblokir).")
        if self.kredit < from_sen(0):
            raise ValueError("Nilai kredit tidak boleh negatif (Negative Money Exploit diblokir).")

@dataclass
class JournalPayload:
    tanggal: str
    no_dokumen: str
    modul: str
    lines: List[JournalLine]
    keterangan: str = ''
    cost_center: str = ''
    vendor_kode: str = ''
    customer_kode: str = ''
    source_type: str = ''
    source_kode: str = ''
    created_by: str = 'system'
    reversal_of_kode: str = ''
    no_ref_eksternal: str = ''
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'

# ── INTERNAL HELPERS ──────────────────────────────────────────────────────────

_log = logging.getLogger(__name__)

def _check_period_lock(c, tanggal: str) -> None:
    # Phase 1: removed silent `if not tanggal or len(tanggal) < 7: return` bypass.
    # check_period_lock is now fail-closed (raises HTTP 400 on empty/malformed dates).
    from core.utils import check_period_lock
    check_period_lock(c, tanggal)

# ── PUBLIC API ────────────────────────────────────────────────────────────────

def write_journal(c, payload: JournalPayload) -> str:
    _validate(c, payload)
    return _insert(c, payload)

def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True, reversal_date: Optional[str] = None) -> str:
    """
    Void a journal by writing an append-only reversing entry (REV-<kode>).

    Phase 3 hardening:
    - Missing document raises HTTP 404 (was: silent return "") — KECUALI
      require_journal=False untuk caller yang mengelola dokumen yang sah
      memang belum berjurnal (unposted, mis. kas kecil PENDING, movement /
      stocktake non-jurnal): jadi no-op GL, caller melanjutkan void subledger.
    - Empty orig_lines (jurnal nol baris) SELALU no-op return "": membalik
      nol baris bersifat nihil secara double-entry (F1, 2026-09-21).
    - UPDATE void_at metadata runs BEFORE write_journal (guard-before-write).
    - Cross-fiscal-year voids require cross_year_approved=True (PSAK 25).
    - Intra-year voids unchanged.
    """
    # 1. Anti-Reversing-Reversal Guard
    if no_dokumen.startswith('REV-'):
        raise HTTPException(400, "Integritas Ditolak: Dokumen pembalik (REV-) tidak boleh dibatalkan.")

    # 2. Bentuk kode reversal, lalu fetch original sebelum double-reversal guard.
    rev_dokumen = f"REV-{no_dokumen}"

    # 3. Fetch original — 404 kecuali require_journal=False (dokumen unposted sah)
    c.execute("SELECT kode, tanggal, modul, source_type, source_kode, is_void FROM journal_header WHERE kode = ?", (no_dokumen,))
    orig_header = c.fetchone()
    if not orig_header:
        if require_journal:
            raise HTTPException(404, f"Jurnal '{no_dokumen}' tidak ditemukan.")
        # F1: dokumen sah-memang-belum-berjurnal (unposted) — tidak ada yang
        # dibalik di GL; caller melanjutkan void subledger.
        return ""

    if orig_header['is_void']:
        raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah dibatalkan sebelumnya.")

    # 3b. Bank Reconciliation Guard
    c.execute(
        "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
        (no_dokumen,)
    )
    locked_bs = c.fetchone()
    if locked_bs:
        raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")

    # 4. Double Reversal Guard
    c.execute("SELECT kode FROM journal_header WHERE kode = ?", (rev_dokumen,))
    check_rev = c.fetchone()
    if check_rev:
        raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah pernah dibatalkan oleh '{rev_dokumen}'.")

    # 5. Fetch original lines — jurnal nol baris = no-op (F1)
    c.execute("SELECT * FROM journal_lines WHERE header_kode = ?", (orig_header['kode'],))
    orig_lines = c.fetchall()
    if not orig_lines:
        # F1: jurnal nol baris bersifat nihil secara double-entry — tidak ada
        # yang dibalik. Selalu no-op (bukan error), tanpa tergantung flag.
        return ""

    # 6. Phase 3.3 — Cross-fiscal-year guard (PSAK 25 prior-period adjustment)
    rev_date_clean = (reversal_date or "").strip() if reversal_date is not None else ""
    if rev_date_clean:
        try:
            eff_date = datetime.strptime(rev_date_clean, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                400,
                f"Format tanggal pembatalan tidak valid: '{reversal_date}'. Gunakan format YYYY-MM-DD."
            )
        orig_tanggal = str(orig_header['tanggal'])[:10]
        if eff_date < orig_tanggal:
            raise HTTPException(
                400,
                f"Tanggal pembatalan ({eff_date}) tidak boleh mendahului tanggal jurnal asli ({orig_tanggal})."
            )
    else:
        eff_date = get_current_date_str()

    orig_year = str(orig_header['tanggal'])[:4]
    current_year = eff_date[:4]
    cross_year = (orig_year != current_year)

    if cross_year and not cross_year_approved:
        raise HTTPException(
            403,
            f"Void lintas tahun fiskal memerlukan otorisasi manajerial "
            f"(PSAK 25 - Koreksi Periode Sebelumnya). "
            f"Dokumen '{no_dokumen}' berasal dari tahun {orig_year}, "
            f"tahun berjalan {current_year}."
        )

    # 7. Enforce Period Lock on Both Original Document and Effective Reversal Date
    _check_period_lock(c, str(orig_header['tanggal'])[:10])
    _check_period_lock(c, eff_date)

    # 8. Build Reversal Lines
    # For cross-year void: PL lines are rerouted through Retained Earnings (PSAK 25).
    # BS lines are reversed as-is in both cases. Intra-year: all lines reversed as-is.
    if cross_year and cross_year_approved:
        from core.settings import get_entity_legal_type, require_setting, assert_leaf_coa
        entity_legal_type = get_entity_legal_type(c)
        if entity_legal_type == 'PRIBADI':
            re_kode = require_setting(c, 'akun_modal_pemilik', 'Modal Pemilik')
            assert_leaf_coa(c, re_kode, 'Modal Pemilik')
        else:
            re_kode = require_setting(c, 'akun_laba_ditahan', 'Laba Ditahan')
            assert_leaf_coa(c, re_kode, 'Laba Ditahan')

        # Get report_type for all unique COA codes in the original lines
        unique_coa = list({l['coa_kode'] for l in orig_lines})
        placeholders = ','.join(['?'] * len(unique_coa))
        coa_rows = c.execute(
            f"SELECT c.kode, cat.report_type "
            f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
            f"WHERE c.kode IN ({placeholders})",
            tuple(unique_coa)
        ).fetchall()
        report_type_map = {r['kode']: r['report_type'] for r in coa_rows}

        rev_lines = []
        for l in orig_lines:
            rt = report_type_map.get(l['coa_kode'])
            if rt is None:
                # D3: fail-closed — unknown/inactive COA must not silently route as BS.
                raise HTTPException(
                    400,
                    f"Void lintas tahun: COA '{l['coa_kode']}' tidak ditemukan atau tidak aktif "
                    f"di master akun cabang ini. Tidak dapat menentukan jenis laporan (BS/PL). "
                    f"Hubungi Admin untuk memeriksa master akun sebelum melanjutkan."
                )
            if rt == 'PL':
                # PSAK 25: PL side goes through Retained Earnings; dimension fields zeroed
                rev_lines.append(JournalLine(
                    coa_kode=re_kode,
                    debit=from_sen(l['kredit']),
                    kredit=from_sen(l['debit']),
                    keterangan=f"[KOREKSI TAHUN SEBELUMNYA] {l['keterangan'] or ''} (Ref: {no_dokumen} COA:{l['coa_kode']})",
                    cost_center='',
                    customer_kode='',
                    vendor_kode='',
                    employee_kode='',
                    worker_kode=''
                ))
            else:
                # BS: reversed as-is
                rev_lines.append(JournalLine(
                    coa_kode=l['coa_kode'],
                    debit=from_sen(l['kredit']),
                    kredit=from_sen(l['debit']),
                    keterangan=l['keterangan'],
                    cost_center=l['cost_center'],
                    customer_kode=l['customer_kode'],
                    vendor_kode=l['vendor_kode'],
                    employee_kode=l['employee_kode'],
                    worker_kode=l['worker_kode']
                ))
    else:
        # Intra-year: all lines reversed as-is (existing correct behavior — unchanged)
        rev_lines = []
        for l in orig_lines:
            rev_lines.append(JournalLine(
                coa_kode=l['coa_kode'],
                debit=from_sen(l['kredit']),
                kredit=from_sen(l['debit']),
                keterangan=l['keterangan'],
                cost_center=l['cost_center'],
                customer_kode=l['customer_kode'],
                vendor_kode=l['vendor_kode'],
                employee_kode=l['employee_kode'],
                worker_kode=l['worker_kode']
            ))

    rev_payload = JournalPayload(
        tanggal=eff_date,
        no_dokumen=rev_dokumen,
        modul=orig_header['modul'],
        lines=rev_lines,
        keterangan=f"[REVERSAL] {reason} (Ref: {no_dokumen})",
        source_type='reversal',
        source_kode=orig_header['kode'],
        created_by=void_by,
        reversal_of_kode=orig_header['kode']
    )

    # 9. Phase 3.2 — Guard-before-write: UPDATE void_at BEFORE write_journal
    # Eliminates orphan-reversal hazard (was: write first, then update).
    # F-13 (TASK-02, 2026-09-23): SET is_void=1 — kolom fisik wajib ikut
    # ditandai, bukan hanya metadata void_at/void_by/void_reason. Tanpa ini
    # checklist Trial Balance (filter jh.is_void=0 di routes/period_routes.py)
    # dan kueri sistem lain tetap menganggap jurnal aktif selamanya.
    now = get_current_time_str()
    c.execute(
        "UPDATE journal_header "
        "SET is_void=1, void_at=?, void_by=?, void_reason=? "
        "WHERE kode=? AND is_void=0",
        (now, void_by, reason, no_dokumen),
    )
    if c.rowcount != 1:
        raise HTTPException(400, f"Jurnal '{no_dokumen}' tidak dapat ditandai void atau sudah di-void.")

    # 10. Write Reversal (passes through _validate and _insert) — LAST
    rev_hid = write_journal(c, rev_payload)

    return rev_hid


# DEAD CODE — DO NOT CALL (mass void by pattern; prohibited in ERP). Deletion deferred.
def void_journals_like(c, pattern: str, reason: str, void_by: str) -> None:
    c.execute("SELECT kode FROM journal_header WHERE kode LIKE ?", (pattern,))
    rows = c.fetchall()
    failed = []  # BUG-007 fix: kumpulkan semua kegagalan, jangan swallow diam-diam
    for row in rows:
        # Ignore if it's already a REV document to prevent crash during mass-void
        if not row['kode'].startswith('REV-'):
            try:
                void_journal(c, row['kode'], reason, void_by)
            except Exception as e:
                failed.append(f"{row['kode']}: {e}")
                _log.error("Gagal void massal jurnal %s: %s", row['kode'], e)
    if failed:
        # BUG-007 fix: raise setelah loop agar tidak ada partial void yang tidak terlaporkan
        raise HTTPException(
            400,
            f"Void massal gagal pada {len(failed)} jurnal: {'; '.join(failed)}"
        )


# ── INTERNAL ──────────────────────────────────────────────────────────────────

def _check_zombie_entities(c, lines: List[JournalLine], header_cost_center: str = '') -> None:
    customers = list({l.customer_kode for l in lines if l.customer_kode})
    vendors = list({l.vendor_kode for l in lines if l.vendor_kode})
    employees = list({l.employee_kode for l in lines if l.employee_kode})
    workers = list({l.worker_kode for l in lines if l.worker_kode})
    ccs = {l.cost_center for l in lines if l.cost_center}
    if header_cost_center:
        ccs.add(header_cost_center)
    cost_centers = list(ccs)

    if customers:
        placeholders = ','.join(['?'] * len(customers))
        rows = c.execute(f"SELECT kode FROM customers WHERE is_active=0 AND kode IN ({placeholders})", tuple(customers)).fetchall()
        if rows:
            raise HTTPException(400, f"Customer dinonaktifkan (Zombie Entity): {rows[0]['kode']}")
            
    if vendors:
        placeholders = ','.join(['?'] * len(vendors))
        rows = c.execute(f"SELECT kode FROM vendors WHERE is_active=0 AND kode IN ({placeholders})", tuple(vendors)).fetchall()
        if rows:
            raise HTTPException(400, f"Vendor dinonaktifkan (Zombie Entity): {rows[0]['kode']}")

    if employees:
        placeholders = ','.join(['?'] * len(employees))
        rows = c.execute(f"SELECT kode FROM employees WHERE is_active=0 AND kode IN ({placeholders})", tuple(employees)).fetchall()
        if rows:
            raise HTTPException(400, f"Pegawai dinonaktifkan (Zombie Entity): {rows[0]['kode']}")

    if workers:
        placeholders = ','.join(['?'] * len(workers))
        rows = c.execute(f"SELECT kode FROM workers WHERE is_active=0 AND kode IN ({placeholders})", tuple(workers)).fetchall()
        if rows:
            raise HTTPException(400, f"Pekerja dinonaktifkan (Zombie Entity): {rows[0]['kode']}")

    if cost_centers:
        placeholders = ','.join(['?'] * len(cost_centers))
        rows = c.execute(f"SELECT kode FROM cost_centers WHERE is_active=0 AND kode IN ({placeholders})", tuple(cost_centers)).fetchall()
        if rows:
            raise HTTPException(400, f"Cost Center dinonaktifkan (Zombie Entity): {rows[0]['kode']}")


def _check_coa_lines(c, lines: List[JournalLine]) -> None:
    # N+1 Query Optimization
    unique_koas = list({l.coa_kode for l in lines if l.debit > from_sen(0) or l.kredit > from_sen(0)})
    if not unique_koas:
        return

    placeholders = ','.join(['?'] * len(unique_koas))
    c.execute(
        f"""SELECT c.kode, c.is_leaf, c.is_active, c.is_contra, 
                   cat.normal_balance, cat.nama AS kategori
            FROM coa c
            JOIN coa_categories cat ON cat.id = c.category_id
            WHERE c.kode IN ({placeholders})""", 
        tuple(unique_koas)
    )
    
    rows = c.fetchall()
    coa_dict = {row['kode']: row for row in rows}

    for l in lines:
        if l.debit == from_sen(0) and l.kredit == from_sen(0):
            continue

        if l.coa_kode not in coa_dict:
            raise HTTPException(400, f"COA '{l.coa_kode}' tidak ditemukan atau tidak valid.")
        
        row = coa_dict[l.coa_kode]

        if not row['is_active']:
            raise HTTPException(400, f"COA '{l.coa_kode}' tidak aktif.")
        if not row['is_leaf']:
            raise HTTPException(400, f"COA '{l.coa_kode}' adalah akun struktural (bukan leaf).")

        nb_raw = row['normal_balance']
        is_contra = row['is_contra']
        kategori  = row['kategori']
        nb_efektif = ('K' if nb_raw == 'D' else 'D') if is_contra else nb_raw

        if nb_efektif == 'D' and l.kredit > from_sen(0) and l.debit == from_sen(0):
            _log.warning("COA '%s' (%s%s) normal balance DEBIT, tapi diisi KREDIT.", l.coa_kode, kategori, ' [kontra]' if is_contra else '')
        elif nb_efektif == 'K' and l.debit > from_sen(0) and l.kredit == from_sen(0):
            _log.warning("COA '%s' (%s%s) normal balance KREDIT, tapi diisi DEBIT.", l.coa_kode, kategori, ' [kontra]' if is_contra else '')

def _validate(c, payload: JournalPayload) -> None:
    try:
        if not (payload.source_type or '').strip():
            raise JournalValidationError("A-01", "source_type wajib diisi untuk jejak audit.")

        if not re.match(r"^\d{4}-\d{2}-\d{2}$", payload.tanggal):
            raise JournalValidationError("A-02", f"Format tanggal tidak valid: '{payload.tanggal}'. Gunakan YYYY-MM-DD.")

        # BUG-006 fix: Pre-check no_ref_eksternal duplikat sebelum INSERT.
        # Mencegah crash IntegrityError 409 tanpa pesan informatif.
        # idx_jh_ext_ref adalah UNIQUE WHERE no_ref_eksternal != '' — perlu dicek manual.
        ext_ref = (payload.no_ref_eksternal or '').strip()
        if ext_ref:
            existing = c.execute(
                "SELECT kode FROM journal_header WHERE no_ref_eksternal = ?",
                (ext_ref,)
            ).fetchone()
            if existing:
                raise JournalValidationError(
                    "A-06",
                    f"No. Referensi Eksternal '{ext_ref}' sudah digunakan oleh dokumen "
                    f"'{existing['kode']}'. Gunakan nomor referensi yang unik."
                )

        ANNUAL_CLOSING_BYPASS = frozenset({
            'annual_closing_j1', 'annual_closing_j2',
            'annual_closing_reversal_j1', 'annual_closing_reversal_j2'
        })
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


def _insert(c, payload: JournalPayload) -> str:
    normalized_lines = [
        (line, to_sen(line.debit), to_sen(line.kredit))
        for line in payload.lines
    ]
    total_debit = sum(debit_sen for _, debit_sen, _ in normalized_lines)
    total_kredit = sum(kredit_sen for _, _, kredit_sen in normalized_lines)

    if total_debit != total_kredit:
        raise HTTPException(
            400,
            f"Jurnal tidak seimbang setelah konversi sen! "
            f"Total Debit: {from_sen(total_debit)}, Total Kredit: {from_sen(total_kredit)}"
        )

    try:
        branch_id = get_current_branch_id(c)
        ext_ref = payload.no_ref_eksternal.strip() if payload.no_ref_eksternal else ""
        rev_kode = payload.reversal_of_kode if payload.reversal_of_kode else None
        source_kode = payload.source_kode if payload.source_kode else ""
        c.execute(
            """INSERT INTO journal_header
               (kode,tanggal,modul,keterangan,source_type,source_kode,created_by,branch_id,no_ref_eksternal,reversal_of_kode)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (payload.no_dokumen, payload.tanggal, payload.modul, payload.keterangan,
             payload.source_type, source_kode, payload.created_by, branch_id, ext_ref, rev_kode)
        )

        # BUG-009 fix: blok UPDATE ini dihapus — source_kode sekarang selalu diisi
        # oleh caller (journal_api.py) sebelum masuk ke _insert().
        # Menghilangkan 2-round-trip dan potensi state inkonsisten jika UPDATE gagal.


        header_cc = (payload.cost_center or "").strip() or None
        fallback_report_types: dict[str, str] = {}
        if header_cc:
            fallback_coas = list({
                l.coa_kode
                for l, debit_sen, kredit_sen in normalized_lines
                if (debit_sen != 0 or kredit_sen != 0)
                and not (l.cost_center or "").strip()
                and l.coa_kode
            })
            if fallback_coas:
                placeholders = ",".join(["?"] * len(fallback_coas))
                rt_rows = c.execute(
                    f"SELECT c.kode, cat.report_type "
                    f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
                    f"WHERE c.kode IN ({placeholders})",
                    tuple(fallback_coas),
                ).fetchall()
                fallback_report_types = {r["kode"]: r["report_type"] for r in rt_rows}

        line_id = 0
        for l, debit_sen, kredit_sen in normalized_lines:
            if debit_sen != 0 or kredit_sen != 0:
                line_id += 1
                line_cc = (l.cost_center or "").strip() or None
                if line_cc is not None:
                    cc = line_cc
                elif header_cc is not None and fallback_report_types.get(l.coa_kode) == "PL":
                    cc = header_cc
                else:
                    cc = None
                ck = l.customer_kode or payload.customer_kode or None
                vk = l.vendor_kode or payload.vendor_kode or None
                ek = l.employee_kode or None
                wk = l.worker_kode or None

                c.execute(
                    """INSERT INTO journal_lines
                       (header_kode,id,coa_kode,debit,kredit,keterangan,cost_center,customer_kode,vendor_kode,employee_kode,worker_kode,branch_id)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (payload.no_dokumen, line_id, l.coa_kode, debit_sen, kredit_sen, l.keterangan, cc, ck, vk, ek, wk, branch_id)
                )

        return payload.no_dokumen

    except c.integrity_error() as e:
        if 'no_dokumen' in str(e) or 'kode' in str(e):
            raise HTTPException(400, f"No. Dokumen '{payload.no_dokumen}' sudah digunakan.")
        raise


def resolve_bank_coa(
    c,
    bank_account_kode: Optional[str],
    default_payment_method_coa: Optional[str],
    fallback_setting_key: str = 'akun_kas',
    fallback_default: str = 'Kas',
    payment_method_kode: Optional[str] = None,
) -> str:
    """
    Menentukan akun Buku Besar (COA) untuk transaksi kas/bank secara terpusat.
    Mencegah silent fallback ke kas fisik jika metode transaksi adalah perbankan (TRANSFER).
    """
    bank_account_kode_clean = (
        bank_account_kode.strip()
        if bank_account_kode and isinstance(bank_account_kode, str)
        else None
    )
    if payment_method_kode and payment_method_kode.upper() == 'TRANSFER' and not bank_account_kode_clean:
        raise HTTPException(
            400,
            "Metode pembayaran TRANSFER mewajibkan pemilihan rekening bank (bank_account_kode)."
        )

    if bank_account_kode_clean:
        from core.settings import get_head_branch_id
        ba = c.execute(
            "SELECT coa_kode, is_active FROM bank_accounts WHERE kode=? AND branch_id=?",
            (bank_account_kode_clean, get_head_branch_id(c)),
        ).fetchone()
        if not ba:
            raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' tidak ditemukan.")
        if not ba['is_active']:
            raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' berstatus non-aktif.")
        if not ba['coa_kode']:
            raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' tidak memiliki pemetaan COA.")
        return ba['coa_kode']

    from core.settings import require_setting
    return default_payment_method_coa or require_setting(c, fallback_setting_key, fallback_default)


def verify_invoice_outstanding(c, invoice_table: str, line_table: str, fk_col: str, invoice_kode: str, alokasi_sen: int) -> int:
    """
    Memverifikasi saldo sisa tagihan/piutang dalam transaksi aktif untuk mencegah
    Overpayment / Negative Outstanding Balance (Sunken Flaw #1 & #5).
    [UPDATED - BUG-PUR-SLS-OVP-01]: Mengecualikan pembayaran berstatus 'VOID'.
    [CONTRACTOR BILLING NETTO AMORTIZATION]: Untuk kwitansi termin kontraktor (anchor_1='KWITANSI_TERMIN'),
    nilai tagihan total sudah berupa Netto (potongan DP sudah diamortisasi langsung ke GL).
    Baris alokasi DP (h.anchor_1 = 'DP') di subledger tidak boleh memotong saldo piutang untuk kedua kalinya.
    """
    c.lock_transaction_key(f"inv_lock_{invoice_kode}")
    cols = "kode, total, status, anchor_1" if invoice_table == "sales_invoices" else "kode, total, status"
    inv = c.execute(f"SELECT {cols} FROM {invoice_table} WHERE kode=?", (invoice_kode,)).fetchone()
    if not inv or inv['status'] == 'VOID':
        raise HTTPException(404, f"Invoice {invoice_kode} tidak ditemukan/void")
    header_table = line_table.replace('_lines', '_header')
    extra_filter = (
        "AND NOT ("
        "  COALESCE(l.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
        "  OR (COALESCE(h.anchor_1, '') = 'DP' "
        "      AND COALESCE(l.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
        ")"
    ) if inv.get('anchor_1') == 'KWITANSI_TERMIN' else ""
    paid_row = c.execute(
        f"SELECT COALESCE(SUM(l.nominal_alokasi),0) AS paid_amount "
        f"FROM {line_table} l "
        f"JOIN {header_table} h ON h.kode = l.header_kode "
        f"WHERE l.{fk_col}=? AND h.status <> 'VOID' {extra_filter}",
        (invoice_kode,)
    ).fetchone()
    paid = int(paid_row['paid_amount']) if paid_row else 0
    sisa = int(inv['total']) - paid
    if alokasi_sen > sisa:
        raise HTTPException(400, f"Alokasi ({from_sen(alokasi_sen)}) melebihi sisa outstanding invoice {invoice_kode} ({from_sen(sisa)}).")
    return sisa
