# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# ==============================================================================
# MASTER REFERENCE: employees
# TRANSACTION HEADER: gaji_mingguan_header
# TRANSACTION LINES: gaji_mingguan_lines
# ==============================================================================
import json
from fastapi import HTTPException

from core import require_setting
from core.enums import SystemModule
from core.audit_service import write_audit
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.money import from_sen, multiply_money, to_sen
from core.settings import get_current_branch_id
from core.utils import _require_iso_date
from payroll.domain.payroll_orchestrator import calculate_all
from payroll.repositories import statutory_repo
from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
from core.time_helper import get_current_time_str, get_current_date_str


_MONEY_KEYS = [
    "insentif_harian",
    "total_insentif",
    "bbm_parkir",
    "lembur_rate",
    "total_lembur",
    "pot_kasbon",
    "pot_lain",
]



def _generate_draft_gaji_mingguan_kode(c, transaction_date: str = None) -> str:
    """Generate nomor draf sementara: DFT-GJM-YYMM-XXX (Off-Balance Sheet, TANPA membakar counter numbering_rules)."""
    date_clean = (transaction_date or get_current_date_str()).replace("-", "")
    yymm = date_clean[2:6]
    c.lock_transaction_key(f"gjm-draft-seq:{yymm}")
    prefix_draft = f"DFT-GJM-{yymm}-"
    max_row = c.execute(
        "SELECT kode FROM gaji_mingguan_header WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1",
        (f"{prefix_draft}%",)
    ).fetchone()
    if max_row and max_row["kode"]:
        try:
            last_seq = int(max_row["kode"].split("-")[-1])
            next_seq = last_seq + 1
        except Exception:
            next_seq = 1
    else:
        next_seq = 1
    return f"{prefix_draft}{str(next_seq).zfill(3)}"

def _status(value):
    normalized = (value or "Posted").title()
    if normalized not in {"Draft", "Posted"}:
        raise HTTPException(400, "Status gaji mingguan harus Draft atau Posted")
    return normalized


def _load_employee(c, employee_kode):
    employee = c.execute(
        "SELECT kelas_risiko_jkk, ikut_bpjs_kes, ikut_bpjs_tk, status_ptkp, npwp_ada FROM employees WHERE kode=? AND status='Aktif' AND is_active=1", (employee_kode,)
    ).fetchone()
    if not employee:
        raise HTTPException(400, f"Pegawai '{employee_kode}' tidak aktif atau tidak ditemukan")
    return employee


# [OVERRIDE FROZEN FUNCTION: _calculate_line — T-03 K-06 Cabut Silent Auto-Cap]
def _calculate_line(c, line, tanggal):
    components = {
        "rate_insentif_sen": to_sen(line.insentif_harian),
        "t_insentif_sen": multiply_money(
            to_sen(line.insentif_harian), line.hari_masuk
        ),
        "bbm_parkir_sen": to_sen(line.bbm_parkir),
        "rate_lembur_sen": to_sen(line.lembur_rate),
        "t_lembur_sen": multiply_money(to_sen(line.lembur_rate), line.lembur_jam),
        "p_ksb": to_sen(line.pot_kasbon),
        "p_lain": to_sen(line.pot_lain),
    }
    bruto = (
        components["t_insentif_sen"]
        + components["bbm_parkir_sen"]
        + components["t_lembur_sen"]
    )
    netto = bruto - components["p_ksb"] - components["p_lain"]
    if netto < 0:
        raise HTTPException(
            400,
            f"Total potongan melebihi pendapatan pegawai {line.employee_kode}",
        )

    employee = _load_employee(c, line.employee_kode)
    orch_res = None
    
    return components, bruto, netto, orch_res


def _journal_accounts(c):
    return {
        "gaji": require_setting(c, "akun_gaji"),
        "hutang": require_setting(c, "akun_hutang_gaji_employee"),
        "kasbon": require_setting(c, "akun_kasbon_employee"),
        "pot_lain": require_setting(c, "akun_potongan_lain"),
    }


def _append_journal_lines(lines, line, components, bruto, netto, accounts):
    employee_kode = line.employee_kode
    if bruto:
        lines.append(
            JournalLine(
                accounts["gaji"], debit=from_sen(bruto), employee_kode=employee_kode
            )
        )
    if components["p_ksb"]:
        lines.append(
            JournalLine(
                accounts["kasbon"],
                kredit=from_sen(components["p_ksb"]),
                employee_kode=employee_kode,
            )
        )
    if components["p_lain"]:
        lines.append(
            JournalLine(
                accounts["pot_lain"],
                kredit=from_sen(components["p_lain"]),
                employee_kode=employee_kode,
            )
        )
    if netto:
        lines.append(
            JournalLine(
                accounts["hutang"], kredit=from_sen(netto), employee_kode=employee_kode
            )
        )


# [OVERRIDE FROZEN FUNCTION: _enforce_kasbon_post_guard — Wave 2B-2 F-05A-02 Hard Guard Anti-Saldo Kasbon Minus]
def _enforce_kasbon_post_guard(c, body, exclude_header=""):
    pot_by_emp = {}
    for line in body.lines:
        p_ksb_sen = to_sen(line.pot_kasbon)
        if p_ksb_sen < 0:
            raise HTTPException(400, "Potongan kasbon tidak boleh bernilai negatif.")
        if p_ksb_sen == 0:
            continue
        _load_employee(c, line.employee_kode)
        pot_by_emp[line.employee_kode] = pot_by_emp.get(line.employee_kode, 0) + p_ksb_sen

    if not pot_by_emp:
        return

    tanggal = _require_iso_date(body.tanggal)
    branch_id = get_current_branch_id(c)
    from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
    akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")

    for emp_kode in sorted(pot_by_emp.keys()):
        total_pot_sen = pot_by_emp[emp_kode]
        c.lock_transaction_key(f"kasbon-balance:{branch_id}:EMPLOYEE:{emp_kode}:{akun_kasbon}")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=emp_kode,
            worker_kode=None,
            branch_id=branch_id,
            as_of_date=tanggal,
            exclude_source_kode=exclude_header,
        )
        saldo_total = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=emp_kode,
            worker_kode=None,
            branch_id=branch_id,
            as_of_date=None,
            exclude_source_kode=exclude_header,
        )
        if total_pot_sen > saldo_as_of:
            raise HTTPException(
                400,
                f"Potongan kasbon pegawai '{emp_kode}' (Rp {from_sen(total_pot_sen):,}) "
                f"melebihi saldo kasbon aktif per {tanggal} (tersedia: Rp {from_sen(saldo_as_of):,}).",
            )
        if total_pot_sen > saldo_total:
            raise HTTPException(
                400,
                f"Potongan kasbon pegawai '{emp_kode}' (Rp {from_sen(total_pot_sen):,}) "
                f"melebihi sisa saldo kasbon keseluruhan (tersedia: Rp {from_sen(saldo_total):,}).",
            )


class GajiMingguanService:
    @staticmethod
    def get_gaji_mingguan(c, limit=24):
        headers = GajiMingguanRepository.get_headers(c, limit)
        for header in headers:
            lines = GajiMingguanRepository.get_lines(c, header["kode"])
            total_take_home = from_sen(0)
            for line in lines:
                for key in _MONEY_KEYS:
                    if key in line and line[key] is not None:
                        line[key] = from_sen(line[key])
                line["take_home_pay"] = (
                    line["total_insentif"]
                    + line["bbm_parkir"]
                    + line["total_lembur"]
                    - line["pot_kasbon"]
                    - line["pot_lain"]
                )
                total_take_home += line["take_home_pay"]
            header["no_dokumen"] = header["kode"]
            header["total_pekerja"] = len(lines)
            header["total_take_home"] = total_take_home
            header["lines"] = lines
        return headers

    @staticmethod
    def post_gaji_mingguan(c, body, actor: str = 'system'):
        from core.numbering import generate_kode

        body.status = _status(body.status)
        is_draft = body.status == "Draft"
        if not is_draft:
            _enforce_kasbon_post_guard(c, body)
        if is_draft:
            no_dokumen = _generate_draft_gaji_mingguan_kode(c, body.tanggal)
        else:
            no_dokumen = generate_kode(
                c, "gaji_mingguan", transaction_date=body.tanggal
            )

        header_kode = GajiMingguanRepository.create_header(c, body, no_dokumen, actor)
        calculated = []
        for index, line in enumerate(body.lines, start=1):
            components, bruto, netto, orch_res = _calculate_line(c, line, body.tanggal)
            GajiMingguanRepository.create_line(
                c, header_kode, index, line, components
            )
            calculated.append((line, components, bruto, netto, orch_res))

        if is_draft:
            c.execute(
                "UPDATE gaji_mingguan_header SET status='Draft' WHERE kode=?",
                (header_kode,),
            )
        else:
            accounts = _journal_accounts(c)
            journal_lines = []
            for line, components, bruto, netto, orch_res in calculated:
                _append_journal_lines(
                    journal_lines, line, components, bruto, netto, accounts
                )
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=no_dokumen,
                    modul=SystemModule.GAJI_MINGGUAN,
                    source_type="gaji_mingguan_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE gaji_mingguan_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            expected_liability_sen = sum(int(netto or 0) for _, _, _, netto, _ in calculated)
            verify_posted_payroll_liability_parity(c, "gaji_mingguan_header_kode", header_kode, expected_liability_sen)

        new_header = GajiMingguanRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "gaji_mingguan_header",
            header_kode,
            "INSERT",
            None,
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "kode": header_kode}

    @staticmethod
    def put_gaji_mingguan(c, header_kode, body, actor: str = 'system'):
        c.lock_transaction_key(f"payroll-doc:{header_kode}")
        existing = GajiMingguanRepository.get_header_by_kode(c, header_kode)
        if not existing:
            raise HTTPException(404, "Data gaji mingguan tidak ditemukan")
        if (existing["status"] or "").title() != "Draft":
            raise HTTPException(
                409, f"Dokumen dengan status '{existing['status']}' tidak dapat diedit. Hanya dokumen Draft yang dapat diperbarui."
            )
            
        old_header = dict(existing)
        body.status = _status(body.status)
        is_promoting = body.status == "Posted" and header_kode.startswith("DFT-")

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body, exclude_header=header_kode)

        if is_promoting:
            from core.numbering import generate_kode
            final_kode = generate_kode(c, "gaji_mingguan", transaction_date=body.tanggal)
        else:
            final_kode = header_kode

        c.execute(
            "DELETE FROM gaji_mingguan_lines WHERE header_kode=?", (header_kode,)
        )
        if final_kode != header_kode:
            c.execute(
                "DELETE FROM gaji_mingguan_lines WHERE header_kode=?", (final_kode,)
            )

        c.execute(
            """
            UPDATE gaji_mingguan_header
            SET kode=?, minggu_ke=?, tgl_mulai=?, tgl_akhir=?, tanggal=?,
                keterangan=?, status=?, updated_at=?, updated_by=?,
                link_01=COALESCE(?, link_01)
            WHERE kode=? AND status='Draft'
            """,
            (
                final_kode,
                body.minggu_ke,
                body.tgl_mulai,
                body.tgl_akhir,
                body.tanggal,
                body.keterangan,
                body.status,
                get_current_time_str(),
                actor,
                header_kode if final_kode != header_kode else None,
                header_kode,
            ),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Dokumen gaji mingguan sudah berubah status secara konkuren.")

        calculated = []
        for index, line in enumerate(body.lines, start=1):
            components, bruto, netto, orch_res = _calculate_line(c, line, body.tanggal)
            GajiMingguanRepository.create_line(
                c, final_kode, index, line, components
            )
            calculated.append((line, components, bruto, netto, orch_res))

        if body.status == "Posted":
            accounts = _journal_accounts(c)
            journal_lines = []
            for line, components, bruto, netto, orch_res in calculated:
                _append_journal_lines(
                    journal_lines, line, components, bruto, netto, accounts
                )
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=final_kode,
                    modul=SystemModule.GAJI_MINGGUAN,
                    source_type="gaji_mingguan_header",
                    source_kode=final_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE gaji_mingguan_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, final_kode))
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            expected_liability_sen = sum(int(netto or 0) for _, _, _, netto, _ in calculated)
            verify_posted_payroll_liability_parity(c, "gaji_mingguan_header_kode", final_kode, expected_liability_sen)
        
        new_header = GajiMingguanRepository.get_header_by_kode(c, final_kode)
        write_audit(
            c,
            "gaji_mingguan_header",
            final_kode,
            "UPDATE",
            json.dumps(old_header, default=str),
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "kode": final_kode}

    @staticmethod
    def del_gaji_mingguan(c, kode, actor: str = 'system'):
        c.lock_transaction_key(f"payroll-doc:{kode}")
        header = GajiMingguanRepository.get_header_by_kode(c, kode)
        if not header:
            return {"ok": True}
        if header["status"] == "Void":
            return {"ok": True}

        from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
        if PayrollPaymentRepository.has_posted_payment(c, "gaji_mingguan_header_kode", kode):
            raise HTTPException(409, "Gaji mingguan tidak dapat di-void karena sudah memiliki Payment Posted.")

        consolidation = c.execute(
            """
            SELECT pce.monthly_header_kode
            FROM payroll_consolidation_events pce
            JOIN gaji_header gh ON gh.kode = pce.monthly_header_kode
            WHERE pce.weekly_source_kode = ?
              AND pce.branch_id = ?
              AND pce.is_void = 0
              AND UPPER(gh.status) != 'VOID'
            LIMIT 1
            """,
            (kode, header["branch_id"]),
        ).fetchone()
        if consolidation:
            raise HTTPException(
                409,
                f"Gaji mingguan tidak dapat di-void karena sudah dikonsolidasi ke gaji bulanan '{consolidation['monthly_header_kode']}'. Batalkan konsolidasi terlebih dahulu.",
            )

        # DRAFT (off-balance sheet, belum dijurnal ke GL):
        if (header["status"] or "").title() == "Draft" or kode.startswith("DFT-"):
            c.execute("DELETE FROM gaji_mingguan_lines WHERE header_kode=?", (kode,))
            c.execute("DELETE FROM gaji_mingguan_header WHERE kode=?", (kode,))
            write_audit(
                c,
                "gaji_mingguan_header",
                kode,
                "DELETE",
                json.dumps(dict(header), default=str),
                None,
                user=actor,
            )
            return {"ok": True, "message": f"Draf {kode} berhasil dibatalkan dan dihapus"}

        # POSTED (resmi dibukukan ke GL):
        if header["status"] == "Posted":
            void_journal(c, no_dokumen=kode, reason="Void gaji mingguan", void_by=actor)
            GajiMingguanRepository.void_header(c, kode)
            write_audit(
                c,
                "gaji_mingguan_header",
                kode,
                "UPDATE",
                json.dumps(dict(header), default=str),
                '{"status": "Void"}',
                user=actor,
            )
            return {"ok": True}

        return {"ok": True}
