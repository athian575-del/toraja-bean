from payroll.repositories.kasbon_repo import KasbonRepository
from core.money import to_sen, from_sen
from core import require_setting
from core.settings import get_setting, assert_leaf_coa, get_current_branch_id, get_head_branch_id
from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
from core.journal_service import write_journal, JournalPayload, JournalLine, void_journal
from core.audit_service import write_audit
from core.enums import TransactionStatus, SystemModule
from core.numbering import generate_kode
from core.utils import _scalar, check_period_lock
from fastapi import HTTPException

_STATUS_MAP = {
    'Outstanding': TransactionStatus.OUTSTANDING,
    'Sebagian':    TransactionStatus.PARTIAL,
    'Lunas':       TransactionStatus.LUNAS,
    'Void':        TransactionStatus.VOID,
}

def get_akun_kasbon_by_tipe(c, tipe: str) -> str:
    pt = c.execute(
        "SELECT settings_key_kasbon, label "
        "FROM personnel_types WHERE kode = ?",
        (tipe.upper(),)
    ).fetchone()
    if not pt:
        raise HTTPException(
            status_code=400,
            detail=f"Tipe kasbon '{tipe}' tidak terdaftar."
        )
    return require_setting(c, pt["settings_key_kasbon"], pt["label"])


def _get_kasbon_fungible_balance_sen(
    c, coa_kode: str,
    employee_kode: str | None,
    worker_kode: str | None,
    branch_id: int,
    as_of_date: str | None = None,
    exclude_source_kode: str | None = None,
) -> int:
    if not employee_kode and not worker_kode:
        return 0
    if employee_kode:
        person_cond = "jl.employee_kode=?"
        param = employee_kode
    else:
        person_cond = "jl.worker_kode=?"
        param = worker_kode

    date_cond = " AND jh.tanggal <= ?" if as_of_date else ""
    exclude_cond = " AND COALESCE(jh.source_kode, '') != ?" if exclude_source_kode else ""

    query = f"""
        SELECT COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS saldo_sen
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        WHERE jl.coa_kode = ?
          AND {person_cond}
          AND jl.branch_id = ?
          AND jh.branch_id = ?
          AND jh.is_void = 0
          AND COALESCE(jh.void_at,'') = ''
          AND COALESCE(jh.reversal_of_kode,'') = ''
          {date_cond}
          {exclude_cond}
    """
    params = [coa_kode, param, branch_id, branch_id]
    if as_of_date:
        params.append(as_of_date)
    if exclude_source_kode:
        params.append(exclude_source_kode)

    row_res = c.execute(query, tuple(params)).fetchone()
    if not row_res:
        return 0
    val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
    return int(val or 0)


class KasbonService:
    @staticmethod
    def get_kasbon(c, tipe=None, from_date=None, to_date=None, status=None):
        raw_rows = KasbonRepository.get_all(c, tipe, from_date, to_date, status=status)
        branch_id = get_current_branch_id(c)
        result = []

        # Cache saldo akhir pool per person entity (KASBON BUKAN PRODUK FISIK - Murni Saldo Finansial)
        person_saldo_cache = {}

        for r in raw_rows:
            item = dict(r)
            item['no_dokumen'] = item.get('kode', '')
            if item.get('worker_kode'):
                item['target_type'] = 'WORKER'
                item['target_nama'] = item.get('member_nama') or item.get('nama_penerima') or item.get('worker_kode')
                p_type = 'WORKER'
                p_kode = item['worker_kode']
            else:
                item['target_type'] = 'EMPLOYEE'
                item['target_nama'] = item.get('emp_nama') or item.get('nama_penerima') or item.get('employee_kode') or ''
                p_type = 'EMPLOYEE'
                p_kode = item.get('employee_kode') or ''

            nom_sen = int(item.get('nominal') or 0)
            item['nominal'] = float(from_sen(nom_sen))

            db_status = (item.get('status') or 'DRAFT').upper()
            if db_status == 'DRAFT':
                item['saldo_outstanding'] = 0.0
                item['status'] = 'DRAFT'
            elif db_status == 'VOID':
                item['saldo_outstanding'] = 0.0
                item['status'] = 'VOID'
            else:
                pkey = (item.get('tipe', ''), p_type, p_kode)
                if pkey not in person_saldo_cache:
                    if not p_kode or not item.get('tipe'):
                        person_saldo_cache[pkey] = 0
                    else:
                        akun_kasbon = get_akun_kasbon_by_tipe(c, item['tipe'])
                        emp_kode = p_kode if p_type == 'EMPLOYEE' else None
                        wrk_kode = p_kode if p_type == 'WORKER' else None
                        person_saldo_cache[pkey] = _get_kasbon_fungible_balance_sen(c, akun_kasbon, emp_kode, wrk_kode, branch_id)

                ent_saldo_sen = person_saldo_cache[pkey]
                if ent_saldo_sen <= 0:
                    item['saldo_outstanding'] = 0.0
                    item['status'] = 'LUNAS'
                else:
                    item['saldo_outstanding'] = float(from_sen(ent_saldo_sen))
                    item['status'] = 'OUTSTANDING'

            result.append(item)

        return result

    @staticmethod
    def _validate_staging_db_statement(c, ref_bank_index: str) -> dict:
        """Validasi mutasi bank STAGING arah DB milik cabang aktif tanpa mengklaimnya."""
        branch_id = get_current_branch_id(c)
        stmt = c.execute(
            """
            SELECT bs.index_id, bs.status, bs.arah, bs.ref_module, bs.ref_kode,
                   ba.kode AS bank_account_kode, ba.coa_kode
            FROM bank_statements bs
            JOIN bank_accounts ba
              ON ba.id = bs.account_id AND ba.branch_id = bs.branch_id AND ba.is_active = 1
            WHERE bs.index_id = :index_id AND bs.branch_id = :branch_id
            """,
            {"index_id": ref_bank_index, "branch_id": branch_id},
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
        branch_id = get_current_branch_id(c)
        existing = c.execute(
            """
            SELECT kode, is_void
            FROM journal_header
            WHERE branch_id = :branch_id
              AND (
                    (source_type = 'kasbon' AND source_kode = :kode)
                 OR (kode = :kode AND COALESCE(reversal_of_kode, '') = '')
              )
            LIMIT 1
            """,
            {"kode": kode, "branch_id": branch_id},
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

    @staticmethod
    def _resolve_payment_source_coa(
        c,
        *,
        payment_method_kode: str | None,
        bank_account_kode: str | None = None,
        sumber_dana_kode: str | None = None,
        ref_bank_index: str | None = None,
        is_disburse: bool = True,
    ) -> str:
        pm_kode = (payment_method_kode or '').strip()
        if not pm_kode:
            raise HTTPException(400, "Metode pembayaran wajib dipilih.")

        pm = c.execute(
            "SELECT kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode "
            "FROM payment_methods WHERE kode=? AND is_active=1",
            (pm_kode,),
        ).fetchone()
        if not pm:
            raise HTTPException(400, f"Metode pembayaran '{pm_kode}' tidak terdaftar atau tidak aktif.")

        branch_id = get_current_branch_id(c)
        head_branch_id = get_head_branch_id(c)
        sd_kode = (sumber_dana_kode or '').strip() or None
        bak = (bank_account_kode or '').strip() or None

        sd = None
        if sd_kode:
            sd = c.execute(
                "SELECT kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id "
                "FROM sumber_dana WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
                (sd_kode, branch_id, head_branch_id),
            ).fetchone()
            if not sd:
                raise HTTPException(400, f"Sumber dana '{sd_kode}' tidak ditemukan atau tidak aktif.")
            if not sd['coa_kode']:
                raise HTTPException(400, f"Sumber dana '{sd_kode}' tidak memiliki COA terkait.")
            if sd['bank_account_kode']:
                sd_bank = c.execute(
                    "SELECT coa_kode FROM bank_accounts WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
                    (sd['bank_account_kode'], branch_id, head_branch_id),
                ).fetchone()
                if not sd_bank or not sd_bank['coa_kode']:
                    raise HTTPException(
                        400,
                        f"Rekening bank '{sd['bank_account_kode']}' pada sumber dana '{sd_kode}' tidak aktif atau tidak memiliki COA.",
                    )
                if bak and bak != sd['bank_account_kode']:
                    raise HTTPException(400, f"Rekening bank '{bak}' tidak sesuai dengan sumber dana '{sd_kode}'.")
            elif bak:
                raise HTTPException(400, f"Sumber dana '{sd_kode}' (jenis {sd['jenis']}) tidak menggunakan rekening bank '{bak}'.")

        acc = None
        if bak:
            acc = c.execute(
                "SELECT coa_kode FROM bank_accounts WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
                (bak, branch_id, head_branch_id),
            ).fetchone()
            if not acc or not acc['coa_kode']:
                raise HTTPException(400, f"Rekening bank '{bak}' tidak ditemukan atau tidak memiliki COA.")

        if ref_bank_index:
            return KasbonService._validate_staging_db_statement(c, ref_bank_index)["coa_kode"]

        if sd:
            if pm_kode.upper() == 'TRANSFER' and sd['jenis'] != 'BANK' and not sd['bank_account_kode']:
                raise HTTPException(400, "Metode transfer bank membutuhkan sumber dana bertipe BANK.")
            return sd['coa_kode']

        if acc:
            return acc['coa_kode']

        if pm_kode.upper() == 'TRANSFER':
            raise HTTPException(400, "Untuk metode transfer bank, rekening bank atau sumber dana wajib dipilih.")

        if is_disburse:
            pm_default_coa = (pm['default_coa_kode'] or pm['akun_kredit_default'] or pm['akun_debet_default'] or '').strip()
        else:
            pm_default_coa = (pm['default_coa_kode'] or pm['akun_debet_default'] or '').strip()
        if pm_default_coa:
            return pm_default_coa

        if int(pm['is_non_cash'] or 0) == 0:
            cash_sources = c.execute(
                "SELECT coa_kode FROM sumber_dana "
                "WHERE jenis='CASH' AND is_active=1 AND branch_id IN (?,?)",
                (branch_id, head_branch_id),
            ).fetchall()
            unique_cash_coas = {r['coa_kode'] for r in cash_sources if r.get('coa_kode')}
            if len(unique_cash_coas) == 1:
                return next(iter(unique_cash_coas))
            return require_setting(c, 'akun_kas', 'Kas')

        raise HTTPException(
            400,
            f"Metode pembayaran '{pm_kode}' tidak memiliki akun COA default atau sumber dana yang valid.",
        )

    @staticmethod
    def _resolve_credit_coa(c, b):
        return KasbonService._resolve_payment_source_coa(
            c,
            payment_method_kode=getattr(b, 'payment_method_kode', None),
            bank_account_kode=getattr(b, 'bank_account_kode', None),
            sumber_dana_kode=getattr(b, 'sumber_dana_kode', None),
            ref_bank_index=getattr(b, 'ref_bank_index', None),
            is_disburse=True,
        )

    @staticmethod
    def _resolve_kasbon_desc(c, keterangan, penerima_nama=None, worker_kode=None, employee_kode=None):
        if keterangan and str(keterangan).strip():
            return str(keterangan).strip()
        nama = (penerima_nama or '').strip()
        if not nama and worker_kode:
            w = c.execute("SELECT nama FROM workers WHERE kode=?", (worker_kode,)).fetchone()
            if w and w["nama"]:
                nama = w["nama"]
        if not nama and employee_kode:
            e = c.execute("SELECT nama FROM employees WHERE kode=?", (employee_kode,)).fetchone()
            if e and e["nama"]:
                nama = e["nama"]
        return f"Kasbon: {nama}" if nama else "Kasbon Karyawan"

    @staticmethod
    def post_kasbon(c, b, actor: str = 'system'):
        nom_sen = to_sen(b.nominal)
        if nom_sen <= 0:
            raise HTTPException(400, "Nominal kasbon harus lebih besar dari nol")

        is_direct = getattr(b, 'is_direct_disburse', False)
        if is_direct:
            check_period_lock(c, b.tanggal)
        else:
            from core.utils import _require_iso_date
            _require_iso_date(b.tanggal)
        if getattr(b, 'cost_center', None):
            branch_id = get_current_branch_id(c)
            cc = c.execute(
                "SELECT status, is_active FROM cost_centers WHERE kode = ? AND branch_id = ?",
                (b.cost_center, branch_id),
            ).fetchone()
            if not cc:
                raise HTTPException(400, f"Proyek '{b.cost_center}' tidak ditemukan pada cabang aktif.")
            if cc["status"] == "Non-Aktif" or cc["is_active"] == 0:
                raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
        get_akun_kasbon_by_tipe(c, b.tipe)
        resolved_credit_coa = KasbonService._resolve_credit_coa(c, b)

        no_dok = generate_kode(c, 'kasbon', transaction_date=b.tanggal)

        is_direct = getattr(b, 'is_direct_disburse', False)

        if not is_direct:
            KasbonRepository.create(c, b, no_dok, status='DRAFT', created_by=actor)
            write_audit(
                c, "kasbon", no_dok, "INSERT",
                old_value=None,
                new_value={"kode": no_dok, "status": "DRAFT", "nominal_sen": nom_sen, "tanggal": b.tanggal},
                user=actor
            )
            return {"ok": True, "kode": no_dok, "status": "DRAFT"}

        # Direct Disburse
        akun_kasbon = get_akun_kasbon_by_tipe(c, b.tipe)
        akun_kredit = resolved_credit_coa

        assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
        assert_leaf_coa(c, akun_kredit, 'Akun Kredit')

        from core.time_helper import get_current_time_str
        posted_at = get_current_time_str()
        KasbonRepository.create(c, b, no_dok, status='POSTED', posted_at=posted_at, posted_by=actor, created_by=actor)

        lines = [
            JournalLine(akun_kasbon, debit=from_sen(nom_sen), worker_kode=b.worker_kode, employee_kode=b.employee_kode),
            JournalLine(akun_kredit, kredit=from_sen(nom_sen))
        ]
        desc = KasbonService._resolve_kasbon_desc(c, getattr(b, 'keterangan', None), getattr(b, 'nama_penerima', None), b.worker_kode, b.employee_kode)
        write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon', source_kode=no_dok, lines=lines, keterangan=desc))

        if b.ref_bank_index:
            verify_and_claim_bank_statement(
                c,
                index_id=b.ref_bank_index,
                ref_module='kasbon',
                ref_kode=no_dok,
                nominal_sen=nom_sen,
                arah='DB',
            )

        write_audit(
            c, "kasbon", no_dok, "INSERT",
            old_value=None,
            new_value={"kode": no_dok, "status": "POSTED", "nominal_sen": nom_sen, "tanggal": b.tanggal},
            user=actor
        )
        return {"ok": True, "kode": no_dok, "status": "POSTED"}

    @staticmethod
    def put_kasbon(c, kode: str, b, actor: str = 'system'):
        c.lock_transaction_key(f"kasbon:{kode}")
        kb = KasbonRepository.get_by_kode(c, kode)
        if not kb:
            raise HTTPException(404, "Kasbon tidak ditemukan.")

        current_branch = get_current_branch_id(c)
        if kb.get('branch_id', current_branch) != current_branch:
            raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")

        if kb.get('status') != 'DRAFT':
            raise HTTPException(400, "Kasbon sudah cair, gunakan Void.")

        nom_sen = to_sen(b.nominal)
        if nom_sen <= 0:
            raise HTTPException(400, "Nominal kasbon harus lebih besar dari nol")

        from core.utils import _require_iso_date
        _require_iso_date(b.tanggal)

        if getattr(b, 'cost_center', None):
            branch_id = get_current_branch_id(c)
            cc = c.execute(
                "SELECT status, is_active FROM cost_centers WHERE kode = ? AND branch_id = ?",
                (b.cost_center, branch_id),
            ).fetchone()
            if not cc:
                raise HTTPException(400, f"Proyek '{b.cost_center}' tidak ditemukan pada cabang aktif.")
            if cc["status"] == "Non-Aktif" or cc["is_active"] == 0:
                raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")

        KasbonService._resolve_credit_coa(c, b)

        KasbonRepository.update(c, kode, b, updated_by=actor)
        write_audit(
            c, "kasbon", kode, "UPDATE",
            old_value=dict(kb),
            new_value={"kode": kode, "status": "DRAFT", "nominal_sen": nom_sen, "tanggal": b.tanggal},
            user=actor
        )
        return {"ok": True, "kode": kode, "status": "DRAFT"}

    @staticmethod
    def disburse_kasbon(c, kode: str, b=None, actor: str = 'system'):
        c.lock_transaction_key(f"kasbon:{kode}")
        kb = KasbonRepository.get_by_kode(c, kode)
        if not kb:
            raise HTTPException(404, "Kasbon tidak ditemukan.")

        current_branch = get_current_branch_id(c)
        if kb.get('branch_id', current_branch) != current_branch:
            raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")

        if kb.get('status') != 'DRAFT':
            raise HTTPException(400, f"Hanya kasbon dengan status DRAFT yang dapat dicairkan (status saat ini: {kb.get('status')}).")

        KasbonService._assert_no_draft_journal_conflict(c, kode, allow_voided_source=False)

        disburse_tanggal = (b.tanggal if b and b.tanggal else None) or kb['tanggal']
        check_period_lock(c, disburse_tanggal)

        b_pm = b.payment_method_kode.strip() if b and b.payment_method_kode else None
        payment_method_kode = b_pm or kb.get('link_02')
        if not payment_method_kode:
            raise HTTPException(400, "Metode pembayaran wajib diisi untuk pencairan kasbon.")

        if b_pm:
            bank_account_kode = (
                b.bank_account_kode
                if b.bank_account_kode is not None
                else (kb.get('bank_account_kode') if b_pm == kb.get('link_02') else None)
            )
            sumber_dana_kode = (
                b.sumber_dana_kode
                if b.sumber_dana_kode is not None
                else (kb.get('sumber_dana_kode') if b_pm == kb.get('link_02') else None)
            )
        else:
            bank_account_kode = (b.bank_account_kode if b and b.bank_account_kode else None) or kb.get('bank_account_kode')
            sumber_dana_kode = (b.sumber_dana_kode if b and b.sumber_dana_kode else None) or kb.get('sumber_dana_kode')

        from types import SimpleNamespace
        dummy_b = SimpleNamespace(
            ref_bank_index=kb.get('ref_bank_index'),
            payment_method_kode=payment_method_kode,
            bank_account_kode=bank_account_kode,
            sumber_dana_kode=sumber_dana_kode,
        )
        akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
        akun_kredit = KasbonService._resolve_credit_coa(c, dummy_b)

        assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
        assert_leaf_coa(c, akun_kredit, 'Akun Kredit')

        KasbonRepository.disburse(
            c, kode, posted_by=actor,
            bank_account_kode=bank_account_kode,
            sumber_dana_kode=sumber_dana_kode,
            tanggal=disburse_tanggal,
            payment_method_kode=payment_method_kode
        )

        nom_sen = int(kb['nominal'])
        lines = [
            JournalLine(akun_kasbon, debit=from_sen(nom_sen), worker_kode=kb.get('worker_kode'), employee_kode=kb.get('employee_kode')),
            JournalLine(akun_kredit, kredit=from_sen(nom_sen))
        ]
        desc = KasbonService._resolve_kasbon_desc(c, kb.get('keterangan'), kb.get('nama_penerima'), kb.get('worker_kode'), kb.get('employee_kode'))
        write_journal(c, JournalPayload(created_by=actor, tanggal=disburse_tanggal, no_dokumen=kode, modul=SystemModule.KASBON, source_type='kasbon', source_kode=kode, lines=lines, keterangan=desc))

        if kb.get('ref_bank_index'):
            verify_and_claim_bank_statement(
                c,
                index_id=kb['ref_bank_index'],
                ref_module='kasbon',
                ref_kode=kode,
                nominal_sen=nom_sen,
                arah='DB',
            )

        write_audit(
            c, "kasbon", kode, "UPDATE",
            old_value=dict(kb),
            new_value={"kode": kode, "status": "POSTED", "disburse_tanggal": disburse_tanggal},
            user=actor
        )
        return {"ok": True, "kode": kode, "status": "POSTED"}

    @staticmethod
    def post_pelunasan(c, b, actor: str = 'system'):
        nom_sen = to_sen(b.nominal)
        if nom_sen <= 0:
            raise HTTPException(400, "Nominal pelunasan harus lebih besar dari nol")

        branch_id = get_current_branch_id(c)
        kb = KasbonRepository.get_by_kode(c, b.kasbon_kode)
        if not kb:
            other_kb = c.execute("SELECT branch_id FROM kasbon WHERE kode=? AND is_active=1", (b.kasbon_kode,)).fetchone()
            if other_kb and other_kb.get('branch_id', branch_id) != branch_id:
                raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
            raise HTTPException(404, "Kasbon tidak ditemukan atau tidak aktif")
        if kb.get('branch_id', branch_id) != branch_id:
            raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
        if kb.get('status') == 'DRAFT':
            raise HTTPException(400, "Kasbon masih berstatus DRAFT, belum dicairkan.")

        person_type = 'EMPLOYEE' if kb['employee_kode'] else 'WORKER'
        person_kode = kb['employee_kode'] if kb['employee_kode'] else kb['worker_kode']
        akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])

        c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")

        saldo_sen = _get_kasbon_fungible_balance_sen(c, akun_kasbon, kb['employee_kode'], kb['worker_kode'], branch_id)
        if saldo_sen <= 0 or nom_sen > saldo_sen:
            raise HTTPException(400, f"Nilai pelunasan ({from_sen(nom_sen)}) melebihi sisa total kasbon entitas ({from_sen(saldo_sen)})")

        akun_kas = KasbonService._resolve_payment_source_coa(
            c,
            payment_method_kode=getattr(b, 'payment_method_kode', None),
            bank_account_kode=getattr(b, 'bank_account_kode', None),
            sumber_dana_kode=getattr(b, 'sumber_dana_kode', None),
            is_disburse=False,
        )

        assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
        assert_leaf_coa(c, akun_kas, 'Akun Kas')

        lines = [
            JournalLine(akun_kas, debit=from_sen(nom_sen)),
            JournalLine(akun_kasbon, kredit=from_sen(nom_sen), worker_kode=kb['worker_kode'], employee_kode=kb['employee_kode'])
        ]
        no_dok = generate_kode(c, 'kasbon_pelunasan', transaction_date=b.tanggal)
        desc = (b.keterangan or '').strip() or f"Pelunasan Kasbon {b.kasbon_kode}"
        write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon_pelunasan', source_kode=no_dok, lines=lines, keterangan=desc))
        write_audit(
            c, "kasbon", b.kasbon_kode, "UPDATE",
            old_value={"kasbon_kode": b.kasbon_kode},
            new_value={"pelunasan_kode": no_dok, "nominal_sen": nom_sen, "tanggal": b.tanggal},
            user=actor
        )
        return {"ok": True, "kode": no_dok}

    @staticmethod
    def post_pelunasan_reimb(c, b, actor: str = 'system'):
        nom_sen = to_sen(b.nominal)
        if nom_sen <= 0:
            raise HTTPException(400, "Nominal reimburs harus lebih besar dari nol")

        branch_id = get_current_branch_id(c)
        kb = KasbonRepository.get_by_kode(c, b.kasbon_kode)
        if not kb:
            other_kb = c.execute("SELECT branch_id FROM kasbon WHERE kode=? AND is_active=1", (b.kasbon_kode,)).fetchone()
            if other_kb and other_kb.get('branch_id', branch_id) != branch_id:
                raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
            raise HTTPException(404, "Kasbon tidak ditemukan atau tidak aktif")
        if kb.get('branch_id', branch_id) != branch_id:
            raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
        if kb.get('status') == 'DRAFT':
            raise HTTPException(400, "Kasbon masih berstatus DRAFT, belum dicairkan.")

        person_type = 'EMPLOYEE' if kb['employee_kode'] else 'WORKER'
        person_kode = kb['employee_kode'] if kb['employee_kode'] else kb['worker_kode']
        akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])

        c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")

        saldo_sen = _get_kasbon_fungible_balance_sen(c, akun_kasbon, kb['employee_kode'], kb['worker_kode'], branch_id)
        if saldo_sen <= 0 or nom_sen > saldo_sen:
            raise HTTPException(400, f"Nilai pelunasan ({from_sen(nom_sen)}) melebihi sisa total kasbon entitas ({from_sen(saldo_sen)})")

        assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
        assert_leaf_coa(c, b.coa_beban, 'Akun Beban')

        lines = [
            JournalLine(b.coa_beban, debit=from_sen(nom_sen)),
            JournalLine(akun_kasbon, kredit=from_sen(nom_sen), worker_kode=kb['worker_kode'], employee_kode=kb['employee_kode'])
        ]
        no_dok = generate_kode(c, 'kasbon_reimbursement', transaction_date=b.tanggal)
        desc = (b.keterangan or '').strip() or f"Reimbursement Kasbon {b.kasbon_kode}"
        write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon_reimbursement', source_kode=no_dok, lines=lines, keterangan=desc))
        write_audit(
            c, "kasbon", b.kasbon_kode, "UPDATE",
            old_value={"kasbon_kode": b.kasbon_kode},
            new_value={"reimbursement_kode": no_dok, "nominal_sen": nom_sen, "tanggal": b.tanggal},
            user=actor
        )
        return {"ok": True, "kode": no_dok}

    @staticmethod
    def del_kasbon(c, kasbon_kode, actor: str = 'system'):
        branch_id = get_current_branch_id(c)
        kb = KasbonRepository.get_by_kode(c, kasbon_kode)
        if not kb:
            other_kb = c.execute("SELECT branch_id FROM kasbon WHERE kode=? AND is_active=1", (kasbon_kode,)).fetchone()
            if other_kb and other_kb.get('branch_id', branch_id) != branch_id:
                raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
            raise HTTPException(404, "Kasbon tidak ditemukan atau sudah tidak aktif")
        if kb.get('branch_id', branch_id) != branch_id:
            raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")

        status = (kb.get('status') or 'DRAFT').upper()
        if status == 'VOID':
            raise HTTPException(400, f"Kasbon '{kasbon_kode}' sudah berstatus VOID.")

        if status == 'DRAFT':
            KasbonService._assert_no_draft_journal_conflict(c, kasbon_kode, allow_voided_source=True)
            KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Hapus draf kasbon')
            write_audit(
                c, "kasbon", kasbon_kode, "UPDATE",
                old_value=dict(kb),
                new_value={"status": "VOID", "is_active": 0, "void_reason": "Hapus draf kasbon"},
                user=actor
            )
            return {"ok": True}

        # Validasi period lock hanya untuk kasbon POSTED
        check_period_lock(c, kb['tanggal'])

        # Anti-Negative Money Exploit (Sunken Flaw F4)
        branch_id = get_current_branch_id(c)
        person_type = 'EMPLOYEE' if kb.get('employee_kode') else 'WORKER'
        person_kode = kb.get('employee_kode') or kb.get('worker_kode')
        akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])

        c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")

        pool_balance_sen = _get_kasbon_fungible_balance_sen(
            c, akun_kasbon, kb.get('employee_kode'), kb.get('worker_kode'), branch_id
        )
        nom_sen = int(kb.get('nominal') or 0)
        if pool_balance_sen < nom_sen:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Tidak dapat membatalkan kasbon {kasbon_kode}. "
                    f"Sisa saldo kasbon entitas ({from_sen(pool_balance_sen):,.2f}) lebih kecil dari nominal dokumen ({from_sen(nom_sen):,.2f}). "
                    f"Kasbon kemungkinan telah terpotong payroll atau dilunasi."
                )
            )

        finalized_bs = c.execute(
            "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
            "FROM bank_statements bs "
            "JOIN bank_reconciliation_header brh "
            "  ON brh.account_id = bs.account_id "
            " AND brh.periode = substr(bs.tanggal, 1, 7) "
            " AND brh.branch_id = bs.branch_id "
            "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
            "  AND ((bs.ref_module = 'kasbon' AND bs.ref_kode = ?) "
            "       OR (bs.ref_module = 'journal' AND bs.ref_kode = ?)) "
            "LIMIT 1",
            (branch_id, kasbon_kode, kb['kode']),
        ).fetchone()
        if finalized_bs:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Tidak dapat membatalkan kasbon {kasbon_kode}: mutasi bank '{finalized_bs['index_id']}' "
                    f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi."
                ),
            )

        unclaim_bank_statement_by_ref(c, ref_module='kasbon', ref_kode=kasbon_kode)
        matched_jnl_bs = c.execute(
            "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
            (kb['kode'], branch_id),
        ).fetchone()
        if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=kb['kode']) and matched_jnl_bs:
            c.execute(
                "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                (matched_jnl_bs['index_id'], branch_id),
            )
        reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
        KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Void kasbon')
        write_audit(
            c, "kasbon", kasbon_kode, "UPDATE",
            old_value=dict(kb),
            new_value={"status": "VOID", "is_active": 0, "void_reason": "Void kasbon", "reversal_journal": reversal_kode},
            user=actor
        )
        return {"ok": True}

    @staticmethod
    def get_mutasi(c, person_type: str, person_kode: str, as_of_date: str = None):
        branch_id = get_current_branch_id(c)
        pt = (person_type or '').strip().upper()
        if pt not in ('WORKER', 'EMPLOYEE'):
            raise HTTPException(400, "person_type harus 'WORKER' atau 'EMPLOYEE'")

        if pt == 'WORKER':
            person = c.execute("SELECT nama FROM workers WHERE kode=?", (person_kode,)).fetchone()
            nama = person['nama'] if person else person_kode
            akun_kasbon = get_akun_kasbon_by_tipe(c, 'TUKANG')
            person_col = 'worker_kode'
        else:
            person = c.execute("SELECT nama FROM employees WHERE kode=?", (person_kode,)).fetchone()
            nama = person['nama'] if person else person_kode
            akun_kasbon = get_akun_kasbon_by_tipe(c, 'KARYAWAN')
            person_col = 'employee_kode'

        query = f"""
            SELECT 
                jh.tanggal,
                jh.kode AS journal_kode,
                jh.modul,
                jh.source_type,
                jh.source_kode,
                COALESCE(NULLIF(jl.keterangan, ''), NULLIF(jh.keterangan, ''), '') AS keterangan,
                jl.debit,
                jl.kredit
            FROM journal_lines jl
            JOIN journal_header jh ON jh.kode = jl.header_kode
            WHERE jl.coa_kode = ?
              AND jl.{person_col} = ?
              AND jl.branch_id = ?
              AND jh.branch_id = ?
              AND jh.is_void = 0
              AND COALESCE(jh.void_at, '') = ''
              AND COALESCE(jh.reversal_of_kode, '') = ''
            ORDER BY jh.tanggal ASC, jh.created_at ASC, jh.kode ASC, jl.id ASC
        """
        raw_lines = c.execute(query, (akun_kasbon, person_kode, branch_id, branch_id)).fetchall()

        mutasi = []
        saldo_sen = 0
        saldo_as_of_sen = 0
        has_as_of = bool(as_of_date)
        tot_debit_sen = 0
        tot_kredit_sen = 0

        for row in raw_lines:
            deb_sen = int(row['debit'] or 0)
            krd_sen = int(row['kredit'] or 0)
            tot_debit_sen += deb_sen
            tot_kredit_sen += krd_sen
            saldo_sen += (deb_sen - krd_sen)

            is_future = bool(has_as_of and row['tanggal'] > as_of_date)
            if not is_future:
                saldo_as_of_sen = saldo_sen

            modul_raw = str(row['modul'] or '').upper()
            src_type = str(row['source_type'] or '').lower()
            if 'kasbon_pelunasan' in src_type or 'kasbon_pelunasan' in modul_raw:
                kategori = 'Pelunasan Tunai'
            elif 'reimbursement' in src_type or 'kasbon_reimbursement' in modul_raw:
                kategori = 'Reimbursement'
            elif 'kasbon' in src_type or 'kasbon' in modul_raw:
                kategori = 'Penerbitan Kasbon'
            elif 'upah' in src_type or 'upah' in modul_raw:
                kategori = 'Potongan Upah'
            elif 'gaji_mingguan' in src_type or 'gaji_mingguan' in modul_raw:
                kategori = 'Potongan Gaji Mingguan'
            elif 'gaji' in src_type or 'gaji' in modul_raw:
                kategori = 'Potongan Gaji Bulanan'
            else:
                kategori = modul_raw or 'Jurnal'

            no_dok = row['source_kode'] or row['journal_kode']

            mutasi.append({
                "tanggal": row['tanggal'],
                "no_dokumen": no_dok,
                "journal_kode": row['journal_kode'],
                "kategori": kategori,
                "keterangan": row['keterangan'] or '-',
                "debit": float(from_sen(deb_sen)),
                "kredit": float(from_sen(krd_sen)),
                "saldo": float(from_sen(saldo_sen)),
                "is_future": is_future,
            })

        return {
            "person_type": pt,
            "person_kode": person_kode,
            "nama": nama,
            "akun_kasbon": akun_kasbon,
            "as_of_date": as_of_date,
            "saldo_as_of_date": float(from_sen(saldo_as_of_sen)) if has_as_of else float(from_sen(saldo_sen)),
            "saldo_outstanding": float(from_sen(saldo_sen)),
            "total_pinjaman": float(from_sen(tot_debit_sen)),
            "total_pelunasan": float(from_sen(tot_kredit_sen)),
            "mutasi": mutasi,
        }


