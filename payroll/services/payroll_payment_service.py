"""Payroll payment Draft → Posted lifecycle.

Payroll accrual remains owned by the three payroll services.  This service only
settles posted, cut-over eligible liabilities through the shared payment-out
header while keeping allocations at payroll-line granularity.
"""

from datetime import date
from decimal import Decimal
from fastapi import HTTPException

from core.audit_service import write_audit
from core.audit_links import claim_bank_statement, unclaim_bank_statement_by_ref
from core.enums import SystemModule
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.money import from_sen, to_sen
from core.numbering import generate_kode
from core.settings import get_current_branch_id, get_head_branch_id, get_setting, require_setting
from core.utils import check_period_lock, iter_chunks, normalize_limit_offset
from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository as Repo


_TARGETS = {
    "gaji_header_kode": ("gaji_header", "gaji_lines", "akun_hutang_gaji_employee", "employee_kode", "GAJI"),
    "upah_header_kode": ("upah_header", "upah_lines", "akun_hutang_upah_tk", "worker_kode", "UPAH"),
    "gaji_mingguan_header_kode": ("gaji_mingguan_header", "gaji_mingguan_lines", "akun_hutang_gaji_employee", "employee_kode", "GAJI_MINGGUAN"),
}

_SQL_LINE_NETTO_FORMULA = {
    "gaji_header_kode": (
        "gaji_pokok+tunj_jabatan+tunj_makan+tunj_transport+lembur+tunj_lain"
        "-pot_bpjs_kes-pot_bpjs_tk-pot_pph21-pot_kasbon-pot_lain+pph21_refund_sen"
    ),
    "upah_header_kode": (
        "upah_pokok+lembur+uang_makan+uang_transport+uang_lain"
        "-pot_kasbon-pot_lain-pot_bpjs_kes-pot_bpjs_tk-pot_pph21+pph21_refund_sen"
    ),
    "gaji_mingguan_header_kode": (
        "total_insentif+bbm_parkir+total_lembur-pot_kasbon-pot_lain"
    ),
}


def _sql_line_netto_formula(target_key: str) -> str:
    """Sumber tunggal kanonik rumus SQL nominal_hak (take-home pay) per tipe payroll."""
    if target_key not in _SQL_LINE_NETTO_FORMULA:
        raise HTTPException(400, f"Target payroll tidak dikenal: {target_key}")
    return _SQL_LINE_NETTO_FORMULA[target_key]


def verify_posted_payroll_liability_parity(
    c,
    target_key: str,
    header_kode: str,
    expected_liability_sen: int,
) -> None:
    """
    Guard fail-closed pasca-posting payroll:
    1. Pastikan header Posted memiliki journal_ref_posting_kode valid & non-void.
    2. Pastikan SUM(nominal_hak) baris subledger == expected_liability_sen == saldo Kredit GL akun hutang.
    """
    header_table, line_table, liability_setting_key, _, _ = _TARGETS[target_key]
    header_row = c.execute(
        f"SELECT status, journal_ref_posting_kode FROM {header_table} WHERE kode=?",
        (header_kode,),
    ).fetchone()
    if not header_row:
        raise HTTPException(
            500,
            f"Invariant Violation: Header payroll '{header_kode}' tidak ditemukan saat verifikasi parity.",
        )
    j_kode = str(header_row["journal_ref_posting_kode"] or "").strip()
    if (header_row["status"] or "") != "Posted" or not j_kode:
        raise HTTPException(
            500,
            f"Invariant Violation: Dokumen payroll '{header_kode}' berstatus '{header_row['status']}' tanpa journal_ref_posting_kode yang valid.",
        )

    j_hdr = c.execute(
        "SELECT kode, is_void FROM journal_header WHERE kode=?",
        (j_kode,),
    ).fetchone()
    if not j_hdr or int(j_hdr["is_void"] or 0) != 0:
        raise HTTPException(
            500,
            f"Invariant Violation: Jurnal posting '{j_kode}' untuk dokumen '{header_kode}' tidak ditemukan atau berstatus void.",
        )

    formula = _sql_line_netto_formula(target_key)
    sub_row = c.execute(
        f"SELECT COALESCE(SUM({formula}), 0) AS total_hak FROM {line_table} WHERE header_kode=?",
        (header_kode,),
    ).fetchone()
    subledger_sen = int(sub_row["total_hak"] or 0) if sub_row else 0
    expected_sen = int(expected_liability_sen or 0)
    if subledger_sen != expected_sen:
        raise HTTPException(
            500,
            f"Invariant Violation: Total subledger baris payroll ({subledger_sen} sen) tidak sama dengan jurnal Hutang Gaji/Upah ({expected_sen} sen) untuk '{header_kode}'.",
        )

    liability_coa = require_setting(c, liability_setting_key)
    gl_row = c.execute(
        "SELECT COALESCE(SUM(kredit - debit), 0) AS gl_sen FROM journal_lines WHERE header_kode=? AND coa_kode=?",
        (j_kode, liability_coa),
    ).fetchone()
    gl_sen = int(gl_row["gl_sen"] or 0) if gl_row else 0
    if gl_sen != subledger_sen:
        raise HTTPException(
            500,
            f"Invariant Violation: Total subledger baris payroll ({subledger_sen} sen) tidak sama dengan jurnal Hutang Gaji/Upah ({gl_sen} sen) pada '{j_kode}'.",
        )


def _target(line):
    def value(key):
        return line.get(key) if isinstance(line, dict) else getattr(line, key, None)

    found = [key for key in _TARGETS if value(key)]
    if len(found) != 1:
        raise HTTPException(400, "Setiap alokasi harus menunjuk tepat satu baris payroll.")
    return found[0], value(found[0])


def _allocation_key(line):
    target_key, header_kode = _target(line)
    line_id = line.get('line_id') if isinstance(line, dict) else getattr(line, 'line_id', None)
    return target_key, header_kode, line_id


def _reject_duplicate_allocations(lines):
    seen = set()
    for line in lines:
        key = _allocation_key(line)
        if key in seen:
            raise HTTPException(409, "Baris payroll yang sama tidak boleh dialokasikan lebih dari sekali dalam satu pembayaran.")
        seen.add(key)


def _header_state(c, kode):
    state = c.execute("SELECT * FROM payment_out_header WHERE kode=?", (kode,)).fetchone()
    return dict(state) if state else None


def _line_nominal(c, target_key, header_kode, line_id):
    header_table, line_table, _, person_field, _ = _TARGETS[target_key]
    formula = _sql_line_netto_formula(target_key)
    upah_join = "JOIN labor_members lm ON lm.id=l.member_id" if target_key == "upah_header_kode" else ""
    person_expr = "lm.worker_kode" if target_key == "upah_header_kode" else f"l.{person_field}"
    q = f"""
        SELECT h.kode, h.tanggal, h.status, h.branch_id, {person_expr} AS person_kode,
               ({formula}) AS nominal_hak
        FROM {line_table} l JOIN {header_table} h ON h.kode=l.header_kode {upah_join}
        WHERE l.header_kode=? AND l.id=?
    """
    result = c.execute(q, (header_kode, line_id)).fetchone()
    if not result:
        raise HTTPException(404, "Baris payroll tidak ditemukan.")
    return dict(result)


def _cutover(c):
    value = (get_setting(c, "payroll_payment_cutover_tanggal", "") or "").strip()
    if not value:
        raise HTTPException(409, "Setting payroll_payment_cutover_tanggal belum ditetapkan.")
    return value


def _parse_iso_date(value: str, label: str = "Tanggal") -> date:
    raw = str(value or "").strip()[:10]
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise HTTPException(400, f"{label} tidak valid ({value!r}); wajib format YYYY-MM-DD.")


def _sync_source_payment_status(c, payment_kode, journal_kode, user_id):
    """[PAY-13] Sinkronisasi payment_status ke header payroll asal setelah posting.

    Menelusuri setiap baris payroll_payment_lines dari payment yang baru diposting,
    lalu menghitung total sisa hutang per header asal. Hasil:
    - Sisa = 0  → payment_status = 'Paid',   journal_ref_payment_kode = journal_kode
    - Sisa > 0  → payment_status = 'Partial', journal_ref_payment_kode = journal_kode
    """
    lines = c.execute(
        "SELECT gaji_header_kode, upah_header_kode, gaji_mingguan_header_kode, line_id "
        "FROM payroll_payment_lines WHERE header_kode=?",
        (payment_kode,)
    ).fetchall()

    # Kumpulkan set header asal unik yang terdampak oleh payment ini
    touched_headers = {}  # {(target_key, header_kode): set(line_ids)}
    for line in lines:
        target_key = next(
            (k for k in _TARGETS if line[k]),
            None
        )
        if not target_key:
            continue
        header_kode = line[target_key]
        key = (target_key, header_kode)
        if key not in touched_headers:
            touched_headers[key] = set()
        touched_headers[key].add(line['line_id'])

    for (target_key, header_kode) in touched_headers:
        header_table = _TARGETS[target_key][0]
        line_table = _TARGETS[target_key][1]
        formula = _sql_line_netto_formula(target_key)

        # Total hak bruto seluruh baris di header ini
        total_hak_row = c.execute(
            f"SELECT COALESCE(SUM({formula}), 0) AS total_hak FROM {line_table} WHERE header_kode=?",
            (header_kode,)
        ).fetchone()
        total_hak = int(total_hak_row['total_hak']) if total_hak_row else 0

        # Total yang sudah dibayar (POSTED) untuk header ini (semua payment, termasuk yang baru)
        total_paid = Repo.posted_header_allocation_sen(c, target_key, header_kode)

        if total_paid >= total_hak:
            new_status = 'Paid'
            target_journal = journal_kode
        elif total_paid > 0:
            new_status = 'Partial'
            target_journal = journal_kode
        else:
            new_status = 'Unpaid'
            target_journal = None

        if target_journal is None and new_status in ('Paid', 'Partial'):
            # Ambil journal_kode dari payment POSTED yang masih aktif jika journal_kode tidak dikirim (misal saat void)
            last_posted_payment = c.execute(
                f"SELECT p.journal_kode FROM payment_out_header p "
                f"JOIN payroll_payment_lines l ON l.header_kode = p.kode "
                f"WHERE l.{target_key} = ? AND p.status = 'POSTED' "
                f"ORDER BY p.tanggal DESC, p.created_at DESC LIMIT 1",
                (header_kode,)
            ).fetchone()
            if last_posted_payment:
                target_journal = last_posted_payment['journal_kode']

        c.execute(
            f"UPDATE {header_table} SET payment_status=?, journal_ref_payment_kode=?, "
            f"updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
            (new_status, target_journal, user_id, header_kode)
        )


class PayrollPaymentService:
    @staticmethod
    def list_payables(c, tipe=None, limit: int = 500, offset: int = 0):
        eff_limit, eff_offset = normalize_limit_offset(limit, offset)
        branch_id, cutover = get_current_branch_id(c), _cutover(c)
        fetch_cap = eff_limit + eff_offset
        candidates = []
        upah_pairs: set[tuple[int, str]] = set()
        emp_kodes: set[str] = set()

        for target_key, (header_table, line_table, _, person_field, label) in _TARGETS.items():
            if tipe and tipe.upper() != label:
                continue
            upah_join = "JOIN labor_members lm ON lm.id=l.member_id" if target_key == "upah_header_kode" else ""
            person_expr = "lm.worker_kode" if target_key == "upah_header_kode" else f"l.{person_field}"
            group_expr = "h.group_id AS kelompok_kerja_id," if target_key == "upah_header_kode" else ""
            formula = _sql_line_netto_formula(target_key)
            raw_rows = c.execute(f"""
                SELECT h.kode AS header_kode, h.tanggal, l.id AS line_id, {person_expr} AS person_kode, {group_expr}
                       ({formula}) AS nominal_hak,
                       COALESCE(alloc.paid_sen, 0) AS paid_sen,
                       COALESCE(alloc.reserved_sen, 0) AS reserved_sen
                FROM {line_table} l
                JOIN {header_table} h ON h.kode=l.header_kode {upah_join}
                LEFT JOIN (
                    SELECT ppl.{target_key} AS hdr_kode, ppl.line_id,
                           COALESCE(SUM(CASE WHEN poh.status='POSTED' THEN ppl.nominal ELSE 0 END), 0) AS paid_sen,
                           COALESCE(SUM(CASE WHEN poh.status='DRAFT' THEN ppl.nominal ELSE 0 END), 0) AS reserved_sen
                    FROM payroll_payment_lines ppl
                    JOIN payment_out_header poh ON poh.kode=ppl.header_kode
                    WHERE ppl.{target_key} IS NOT NULL AND poh.status IN ('POSTED', 'DRAFT')
                    GROUP BY ppl.{target_key}, ppl.line_id
                ) alloc ON alloc.hdr_kode = h.kode AND alloc.line_id = l.id
                WHERE h.status='Posted' AND h.tanggal>=? AND h.branch_id=?
                  AND ({formula}) > COALESCE(alloc.paid_sen, 0) + COALESCE(alloc.reserved_sen, 0)
                ORDER BY h.tanggal DESC, h.kode DESC, l.id ASC
                LIMIT ?
            """, (cutover, branch_id, fetch_cap)).fetchall()
            for item in raw_rows:
                d = dict(item)
                candidates.append((label, target_key, d))
                if target_key == "upah_header_kode":
                    upah_pairs.add((int(d["kelompok_kerja_id"]), d["person_kode"]))
                elif d.get("person_kode"):
                    emp_kodes.add(d["person_kode"])

        paged_candidates = candidates[eff_offset : eff_offset + eff_limit]

        upah_identity_map: dict[tuple[int, str], dict] = {}
        if upah_pairs:
            needed_gids = sorted({gid for gid, _ in upah_pairs})
            for chunk in iter_chunks(needed_gids, 500):
                ph = ",".join("?" for _ in chunk)
                id_rows = c.execute(f"""
                    SELECT lm.group_id AS kelompok_kerja_id, lm.worker_kode,
                           lm.nama AS nama_personel, lg.kode AS kelompok_kerja_kode,
                           lg.nama AS kelompok_kerja, lg.mandor_worker_kode, w.nama AS mandor_nama
                    FROM labor_members lm
                    JOIN labor_groups lg ON lg.id = lm.group_id
                    LEFT JOIN workers w ON w.kode = lg.mandor_worker_kode
                    WHERE lm.group_id IN ({ph})
                """, tuple(chunk)).fetchall()
                for ir in id_rows:
                    upah_identity_map[(int(ir["kelompok_kerja_id"]), ir["worker_kode"])] = dict(ir)

        emp_identity_map: dict[str, dict] = {}
        if emp_kodes:
            for chunk in iter_chunks(sorted(emp_kodes), 500):
                ph = ",".join("?" for _ in chunk)
                for er in c.execute(f"SELECT kode, nama AS nama_personel FROM employees WHERE kode IN ({ph})", tuple(chunk)).fetchall():
                    emp_identity_map[er["kode"]] = dict(er)

        output = []
        for label, target_key, d in paged_candidates:
            paid = int(d["paid_sen"] or 0)
            reserved = int(d["reserved_sen"] or 0)
            if target_key == "upah_header_kode":
                person = upah_identity_map.get((int(d["kelompok_kerja_id"]), d["person_kode"]), {})
            else:
                person = emp_identity_map.get(d["person_kode"], {})
            output.append({
                "tipe": label,
                target_key: d["header_kode"],
                "line_id": d["line_id"],
                "person_kode": d["person_kode"],
                "nama_personel": person.get("nama_personel") or d["person_kode"],
                "kelompok_kerja_id": person.get("kelompok_kerja_id"),
                "kelompok_kerja_kode": person.get("kelompok_kerja_kode"),
                "kelompok_kerja": person.get("kelompok_kerja") or "Karyawan",
                "mandor_worker_kode": person.get("mandor_worker_kode"),
                "mandor_nama": person.get("mandor_nama"),
                "tanggal": d["tanggal"],
                "nominal_hak": from_sen(d["nominal_hak"]),
                "total_dibayar": from_sen(paid),
                "sisa": from_sen(d["nominal_hak"] - paid - reserved),
                "payment_status": "Unpaid" if not paid else "Partial",
            })
        return output

    @staticmethod
    def list_payments(c, limit: int = 500, offset: int = 0):
        eff_limit, eff_offset = normalize_limit_offset(limit, offset)
        branch_id = get_current_branch_id(c)
        data = Repo.list_payments(c, branch_id, limit=eff_limit, offset=eff_offset)
        for item in data:
            item['nominal_total'] = from_sen(item['nominal_total'])
        return data

    @staticmethod
    def get_payment(c, kode):
        payment = Repo.get_payment(c, kode, get_current_branch_id(c))
        if not payment:
            raise HTTPException(404, "Dokumen pembayaran payroll tidak ditemukan.")
        payment['nominal_total'] = from_sen(payment['nominal_total'])
        payment['lines'] = Repo.get_lines(c, kode)
        for line in payment['lines']:
            line['nominal'] = from_sen(line['nominal'])
        return payment

    @staticmethod
    def _validate_penerima_mandor(c, penerima_worker_kode, lines, branch_id):
        """Validate collective Upah transfer without changing each worker's payroll liability."""
        penerima_worker_kode = (penerima_worker_kode or '').strip() or None
        if not penerima_worker_kode:
            return None
        group_ids = set()
        for line in lines:
            target_key, header_kode = _target(line)
            if target_key != 'upah_header_kode':
                raise HTTPException(400, "Penerima Mandor hanya dapat dipakai untuk pembayaran Upah Lapangan.")
            row = c.execute("""SELECT h.group_id, h.branch_id AS upah_branch_id,
                       lg.branch_id AS group_branch_id, lg.is_active AS group_is_active,
                       lg.mandor_worker_kode, w.branch_id AS worker_branch_id,
                       w.is_active AS worker_is_active, w.status AS worker_status
                FROM upah_header h JOIN labor_groups lg ON lg.id=h.group_id
                LEFT JOIN workers w ON w.kode=lg.mandor_worker_kode
                WHERE h.kode=?""",
                (header_kode,)).fetchone()
            if not row:
                raise HTTPException(400, "Kelompok kerja dokumen Upah tidak ditemukan.")
            group_ids.add(row['group_id'])
            if not row['mandor_worker_kode']:
                raise HTTPException(400, "Kelompok kerja belum memiliki Mandor.")
            if row['upah_branch_id'] != branch_id:
                raise HTTPException(400, "Dokumen Upah harus berada pada cabang transaksi aktif.")
            if row['worker_branch_id'] not in (branch_id, get_head_branch_id(c)):
                raise HTTPException(400, "Mandor penerima harus berada pada cabang yang sama atau Kantor Pusat.")
            if row['group_is_active'] != 1:
                raise HTTPException(400, "Kelompok kerja penerima sudah tidak aktif.")
            if row['worker_is_active'] != 1 or row['worker_status'] != 'Aktif':
                raise HTTPException(400, "Mandor penerima sudah tidak aktif.")
            if penerima_worker_kode != row['mandor_worker_kode']:
                raise HTTPException(400, "Penerima transfer harus Mandor dari kelompok kerja dokumen Upah.")
        if len(group_ids) != 1:
            raise HTTPException(400, "Transfer ke Mandor harus berasal dari satu kelompok kerja.")
        return penerima_worker_kode

    @staticmethod
    def _validate_method_and_source(c, method_kode: str, source, bank_account_kode=None):
        """Validasi kecocokan metode pembayaran vs sumber dana dan rekening bank."""
        pm = c.execute(
            "SELECT kode, is_non_cash FROM payment_methods WHERE kode=? AND is_active=1",
            (method_kode,),
        ).fetchone()
        if not pm:
            raise HTTPException(400, "Metode pembayaran tidak aktif atau tidak ditemukan.")

        m_upper = (method_kode or '').strip().upper()
        s_jenis = (source['jenis'] or '').strip().upper()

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
        elif m_upper != 'CASH_BANK':
            is_non_cash = int(pm['is_non_cash'] or 0)
            if is_non_cash == 1 and s_jenis == 'CASH':
                raise HTTPException(
                    400,
                    f"Metode '{m_upper}' tidak cocok dengan sumber dana Kas Tunai (CASH).",
                )

        if s_jenis in ('BANK', 'EWALLET') and bank_account_kode != source['bank_account_kode']:
            raise HTTPException(400, "Rekening payment harus sama dengan rekening pada sumber dana.")
        if s_jenis == 'CASH' and bank_account_kode:
            raise HTTPException(400, "Sumber dana CASH tidak memakai rekening bank.")
        if source.get('bank_account_kode'):
            bank = c.execute(
                "SELECT is_active FROM bank_accounts WHERE kode=?",
                (source['bank_account_kode'],),
            ).fetchone()
            if not bank or not bank['is_active']:
                raise HTTPException(400, f"Rekening bank '{source['bank_account_kode']}' tidak aktif.")

    @staticmethod
    def create_draft(c, body, user_id=None):
        if not user_id or not str(user_id).strip():
            raise HTTPException(400, "Identitas operator (user_id) diperlukan untuk transaksi pembayaran payroll.")
        user_id = str(user_id).strip()
        branch_id = get_current_branch_id(c)
        source = Repo.get_source(c, body.sumber_dana_kode)
        if not source or not source['is_active'] or source['branch_id'] not in (branch_id, get_head_branch_id(c)):
            raise HTTPException(400, "Sumber dana tidak aktif atau bukan milik cabang aktif.")
        PayrollPaymentService._validate_method_and_source(
            c, body.payment_method_kode, source, body.bank_account_kode
        )
        if not body.lines:
            raise HTTPException(400, "Minimal satu alokasi payroll diperlukan.")
        _reject_duplicate_allocations(body.lines)
        penerima_worker_kode = PayrollPaymentService._validate_penerima_mandor(
            c, getattr(body, 'penerima_worker_kode', None), body.lines, branch_id
        )
        penerima_employee_kode = (getattr(body, 'penerima_employee_kode', None) or '').strip() or None
        if penerima_employee_kode:
            emp = c.execute("SELECT kode, branch_id FROM employees WHERE kode=? AND is_active=1", (penerima_employee_kode,)).fetchone()
            if not emp:
                raise HTTPException(400, "Karyawan penerima transfer tidak ditemukan atau tidak aktif.")
            if emp['branch_id'] not in (branch_id, get_head_branch_id(c)):
                raise HTTPException(400, "Karyawan penerima transfer harus berada pada cabang yang sama.")
        elif not penerima_worker_kode:
            # Auto-resolve jika seluruh target alokasi merujuk ke satu penerima yang sama
            emp_codes = set()
            wrk_codes = set()
            for line in body.lines:
                t_key, t_kode = _target(line)
                if t_key == 'gaji_header_kode':
                    row_emp = c.execute("SELECT employee_kode FROM gaji_lines WHERE header_kode=? AND id=?", (t_kode, line.line_id)).fetchone()
                    if row_emp and row_emp['employee_kode']:
                        emp_codes.add(row_emp['employee_kode'])
                elif t_key == 'gaji_mingguan_header_kode':
                    row_emp = c.execute("SELECT employee_kode FROM gaji_mingguan_lines WHERE header_kode=? AND id=?", (t_kode, line.line_id)).fetchone()
                    if row_emp and row_emp['employee_kode']:
                        emp_codes.add(row_emp['employee_kode'])
                elif t_key == 'upah_header_kode':
                    row_wrk = c.execute("SELECT worker_kode FROM upah_lines WHERE header_kode=? AND id=?", (t_kode, line.line_id)).fetchone()
                    if row_wrk and row_wrk['worker_kode']:
                        wrk_codes.add(row_wrk['worker_kode'])

            if len(emp_codes) == 1 and not wrk_codes:
                penerima_employee_kode = next(iter(emp_codes))
            elif len(wrk_codes) == 1 and not emp_codes:
                penerima_worker_kode = next(iter(wrk_codes))

        total = sum((to_sen(x.nominal) for x in body.lines), 0)
        if total <= 0:
            raise HTTPException(400, "Nominal pembayaran harus lebih besar dari nol.")
        cutover = _cutover(c)
        check_period_lock(c, body.tanggal)
        payment_date = _parse_iso_date(body.tanggal, "Tanggal pembayaran")
        cutover_date = _parse_iso_date(cutover, "Tanggal cutover payroll")
        # Kunci seluruh dokumen & baris target dalam urutan kanonik sorted() untuk mencegah deadlock AB-BA
        lock_targets = sorted({
            (_target(line)[0], _target(line)[1], int(line.line_id))
            for line in body.lines
        })
        for t_key, t_kode, t_lid in lock_targets:
            c.lock_transaction_key(f"payroll-doc:{t_kode}")
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{t_key}:{t_kode}:{t_lid}")

        for line in body.lines:
            if to_sen(line.nominal) <= 0:
                raise HTTPException(400, "Nominal alokasi setiap baris pembayaran harus minimal Rp 0,01 (1 sen).")
            target_key, target_kode = _target(line)
            target = _line_nominal(c, target_key, target_kode, line.line_id)
            accrual_date = _parse_iso_date(target['tanggal'], f"Tanggal dokumen {target_kode}")
            if target['branch_id'] != branch_id or target['status'] != 'Posted' or accrual_date < cutover_date:
                raise HTTPException(400, "Target payroll harus Posted, satu cabang, dan berada sesudah cutover.")
            if payment_date < accrual_date:
                raise HTTPException(
                    400,
                    f"Tanggal pembayaran ({payment_date.isoformat()}) tidak boleh lebih awal dari "
                    f"tanggal akrual dokumen payroll {target_kode} ({accrual_date.isoformat()})."
                )
            outstanding = target['nominal_hak'] - Repo.posted_allocation_sen(c, target_key, target_kode, line.line_id) - Repo.draft_allocation_sen(c, target_key, target_kode, line.line_id)
            if to_sen(line.nominal) > outstanding:
                raise HTTPException(409, f"Alokasi {target_kode} melebihi sisa hutang atau sudah masuk draft pembayaran lain.")
        kode = generate_kode(c, 'payment', transaction_date=body.tanggal)
        status_pencairan = 'TIDAK_BERLAKU'
        # For Payroll Payment only, worker_kode and employee_kode serve as transfer beneficiary aliases.
        # payroll_payment_lines remain the sole statutory allocation per individual worker/employee.
        c.execute("""INSERT INTO payment_out_header(kode,tanggal,worker_kode,employee_kode,payment_method_kode,bank_account_kode,
                     sumber_dana_kode,nominal_total,keterangan,no_ref_eksternal,status,status_pencairan,branch_id,created_by)
                     VALUES(?,?,?,?,?,?,?,?,?,?, 'DRAFT',?,?,?)""",
                  (kode, body.tanggal, penerima_worker_kode, penerima_employee_kode, body.payment_method_kode, body.bank_account_kode, body.sumber_dana_kode,
                   total, body.keterangan or '', body.no_ref_eksternal or '', status_pencairan, branch_id, user_id))
        for idx, line in enumerate(body.lines, 1):
            target_key, target_kode = _target(line)
            c.execute(f"INSERT INTO payroll_payment_lines(header_kode,id,{target_key},line_id,nominal,keterangan,branch_id,created_by) VALUES(?,?,?,?,?,?,?,?)",
                      (kode, idx, target_kode, line.line_id, to_sen(line.nominal), line.keterangan or '', branch_id, user_id))
        write_audit(c, 'payment_out_header', kode, 'INSERT', None, _header_state(c, kode), user_id)
        return PayrollPaymentService.get_payment(c, kode)

    @staticmethod
    def replace_draft(c, kode, body, user_id=None):
        """Replace a draft by voiding it first; allocations are never deleted."""
        if not user_id or not str(user_id).strip():
            raise HTTPException(400, "Identitas operator (user_id) diperlukan untuk transaksi pembayaran payroll.")
        user_id = str(user_id).strip()
        c.lock_transaction_key(f"payroll-payment-hdr:{kode}")
        existing = Repo.get_payment(c, kode, get_current_branch_id(c))
        if not existing:
            raise HTTPException(404, "Dokumen pembayaran payroll tidak ditemukan.")
        if existing['status'] != 'DRAFT':
            raise HTTPException(409, "Hanya Payment Draft yang dapat diubah.")
        before = _header_state(c, kode)
        c.execute("UPDATE payment_out_header SET status='VOID' WHERE kode=?", (kode,))
        write_audit(c, 'payment_out_header', kode, 'UPDATE', before, _header_state(c, kode), user_id)
        return PayrollPaymentService.create_draft(c, body, user_id)


    @staticmethod
    def post(c, kode, user_id=None):
        if not user_id or not str(user_id).strip():
            raise HTTPException(400, "Identitas operator (user_id) diperlukan untuk posting pembayaran payroll.")
        user_id = str(user_id).strip()
        branch_id, cutover = get_current_branch_id(c), _cutover(c)
        c.lock_transaction_key(f"payroll-payment-hdr:{kode}")
        payment = Repo.get_payment(c, kode, branch_id)
        if not payment:
            raise HTTPException(404, "Dokumen pembayaran payroll tidak ditemukan.")
        if payment['status'] != 'DRAFT':
            raise HTTPException(409, "Hanya Payment Draft yang dapat diposting.")
        check_period_lock(c, payment['tanggal'])
        source = Repo.get_source(c, payment['sumber_dana_kode'])
        if not source or not source['is_active'] or source['branch_id'] not in (branch_id, get_head_branch_id(c)):
            raise HTTPException(400, "Sumber dana tidak valid.")
        PayrollPaymentService._validate_method_and_source(
            c, payment['payment_method_kode'], source, payment.get('bank_account_kode')
        )
        lines, journal_lines, total = Repo.get_lines(c, kode), [], 0
        if not lines:
            raise HTTPException(409, "Payment Draft tidak memiliki alokasi payroll.")
        _reject_duplicate_allocations(lines)
        PayrollPaymentService._validate_penerima_mandor(c, payment.get('worker_kode'), lines, branch_id)
        before = _header_state(c, kode)
        payment_date = _parse_iso_date(payment['tanggal'], "Tanggal pembayaran")
        cutover_date = _parse_iso_date(cutover, "Tanggal cutover payroll")
        # Kunci seluruh dokumen & baris alokasi dalam urutan kanonik sorted() untuk mencegah deadlock AB-BA
        alloc_lock_targets = sorted({
            (next(key for key in _TARGETS if a.get(key)), a[next(key for key in _TARGETS if a.get(key))], int(a['line_id']))
            for a in lines
        })
        for t_key, s_kode, t_lid in alloc_lock_targets:
            c.lock_transaction_key(f"payroll-doc:{s_kode}")
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{t_key}:{s_kode}:{t_lid}")

        for allocation in lines:
            target_key = next(key for key in _TARGETS if allocation.get(key))
            source_kode = allocation[target_key]
            target = _line_nominal(c, target_key, source_kode, allocation['line_id'])
            accrual_date = _parse_iso_date(target['tanggal'], f"Tanggal dokumen {source_kode}")
            if target['branch_id'] != branch_id or target['status'] != 'Posted' or accrual_date < cutover_date:
                raise HTTPException(400, "Target payroll harus Posted, satu cabang, dan berada sesudah cutover.")
            if payment_date < accrual_date:
                raise HTTPException(
                    400,
                    f"Tanggal pembayaran ({payment_date.isoformat()}) tidak boleh lebih awal dari "
                    f"tanggal akrual dokumen payroll {source_kode} ({accrual_date.isoformat()})."
                )
            allocated = int(allocation['nominal'])
            paid = Repo.posted_allocation_sen(c, target_key, source_kode, allocation['line_id'])
            if allocated <= 0 or allocated + paid > target['nominal_hak']:
                raise HTTPException(400, "Alokasi melebihi saldo hutang baris payroll.")
            liability = require_setting(c, _TARGETS[target_key][2])
            kwargs = {_TARGETS[target_key][3]: target['person_kode']}
            journal_lines.append(JournalLine(liability, debit=from_sen(allocated), keterangan=f"Pelunasan payroll {source_kode}", **kwargs))
            total += allocated
        if total != int(payment['nominal_total']):
            raise HTTPException(400, "Total alokasi tidak sama dengan nominal header.")
        journal_lines.append(JournalLine(source['coa_kode'], kredit=from_sen(total), keterangan=f"Pembayaran payroll {kode}"))
        journal_kode = write_journal(c, JournalPayload(tanggal=payment['tanggal'], no_dokumen=kode,
            modul=SystemModule.PAYROLL_PAYMENT, keterangan=payment['keterangan'], source_type='payment_out_header', source_kode=kode, lines=journal_lines, created_by=user_id, no_ref_eksternal=payment['no_ref_eksternal']))
        clearing = 'GIRO_DITERBITKAN' if source['jenis'] == 'GIRO_CLEARING' else 'TIDAK_BERLAKU'
        c.execute(
            "UPDATE payment_out_header SET status='POSTED', journal_kode=?, status_pencairan=? WHERE kode=? AND status='DRAFT'",
            (journal_kode, clearing, kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Payment Draft sudah diposting atau dibatalkan secara konkuren.")
        c.execute("UPDATE payroll_payment_lines SET updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE header_kode=?", (user_id, kode))
        # [PAY-13 FIX] Sinkronisasi payment_status ke header asal setelah posting.
        # Sebelumnya header upah/gaji tetap 'Unpaid' walaupun kas sudah dipotong.
        _sync_source_payment_status(c, kode, journal_kode, user_id)
        write_audit(c, 'payment_out_header', kode, 'UPDATE', before, _header_state(c, kode), user_id)
        return PayrollPaymentService.get_payment(c, kode)

    @staticmethod
    def create_and_post(c, body, user_id=None):
        """Atomik: Buat draft lalu langsung post dalam satu transaksi DB.
        Mendukung tombol 'Simpan & Posting' di frontend tanpa memerlukan 2 round-trip.
        """
        draft = PayrollPaymentService.create_draft(c, body, user_id)
        return PayrollPaymentService.post(c, draft['kode'], user_id)

    @staticmethod
    def void(c, kode, user_id=None):
        if not user_id or not str(user_id).strip():
            raise HTTPException(400, "Identitas operator (user_id) diperlukan untuk membatalkan (void) pembayaran payroll.")
        user_id = str(user_id).strip()
        c.lock_transaction_key(f"payroll-payment-hdr:{kode}")
        payment = Repo.get_payment(c, kode, get_current_branch_id(c))
        if not payment:
            raise HTTPException(404, "Dokumen pembayaran payroll tidak ditemukan.")
        if payment['status'] == 'VOID':
            raise HTTPException(409, "Dokumen sudah VOID.")
        if payment['status_pencairan'] == 'GIRO_CAIR':
            raise HTTPException(409, "Giro sudah cair; reversal clearing wajib dilakukan terlebih dahulu.")

        if payment['status'] != 'DRAFT':
            check_period_lock(c, str(payment['tanggal'])[:10])

        # [ANTI-DEADLOCK FIX] Lepas klaim mutasi bank SEBELUM void_journal.
        # Menghapus blokade 409 yang mengarah ke endpoint recall (410 Gone).
        unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=payment['journal_kode'])

        before = _header_state(c, kode)
        if payment['status'] == 'POSTED':
            void_journal(c, payment['journal_kode'], 'Void pembayaran payroll', user_id)
        c.execute("UPDATE payment_out_header SET status='VOID' WHERE kode=? AND status=?", (kode, payment['status']))
        if c.rowcount != 1:
            raise HTTPException(409, "Status payment berubah secara konkuren.")
        c.execute("UPDATE payroll_payment_lines SET updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE header_kode=?", (user_id, kode))
        # [PAY-13 SUNKEN FLAW 28 FIX] Resinkronisasi payment_status header asal saat payment di-VOID
        _sync_source_payment_status(c, kode, None, user_id)
        write_audit(c, 'payment_out_header', kode, 'UPDATE', before, _header_state(c, kode), user_id)
        return PayrollPaymentService.get_payment(c, kode)

    @staticmethod
    def match_bank(c, kode, statement_index_id):
        payment = Repo.get_payment(c, kode, get_current_branch_id(c))
        if not payment or payment['status'] != 'POSTED':
            raise HTTPException(409, "Hanya Payment Posted yang dapat dicocokkan ke mutasi bank.")
        if not payment['bank_account_kode']:
            raise HTTPException(400, "Payment ini tidak menggunakan rekening bank.")
        statement = c.execute("""SELECT s.* FROM bank_statements s
            JOIN bank_accounts a ON a.id=s.account_id AND a.branch_id=s.branch_id
            WHERE s.index_id=? AND a.kode=? AND s.branch_id=?""",
            (statement_index_id, payment['bank_account_kode'], payment['branch_id'])).fetchone()
        if not statement or statement['arah'] != 'DB' or int(statement['nominal']) != int(payment['nominal_total']):
            raise HTTPException(400, "Mutasi bank harus merupakan debit dengan rekening dan nominal yang sama.")
        claim_bank_statement(c, index_id=statement_index_id, ref_module='journal', ref_kode=payment['journal_kode'])
        return {"ok": True, "kode": kode, "statement_index_id": statement_index_id}
