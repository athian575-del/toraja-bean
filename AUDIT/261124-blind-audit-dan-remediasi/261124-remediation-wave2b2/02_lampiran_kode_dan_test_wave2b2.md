# LAMPIRAN KODE AKHIR & OUTPUT PYTEST — WAVE 2B-2 (`F-05A-02`)

Dokumen ini berisi kode akhir verbatim utuh seluruh fungsi yang diubah/ditambahkan pada 3 file target, isi utuh berkas uji bersih `tests/test_wave2b2_payroll_kasbon_guard.py`, serta output mentah utuh eksekusi `pytest` Foto Sebelum dan Foto Sesudah.

---

## 1. Isi Akhir Verbatim Utuh Fungsi yang Berubah

### A. `payroll/services/upah_service.py`

#### Baris `16-18` (Import `_require_iso_date`)
```python
from core.settings import get_setting, is_pph21_withholder, get_current_branch_id
from core.utils import iter_chunks, _require_iso_date
from payroll.core.payroll_calculator import calculate_payroll_internal
```

#### Baris `421-447` (Bagian kasbon di `_calculate_line` — preview non-blocking konsisten multi-baris)
```python
    p_ksb_sen = components["p_ksb_sen"]
    total_p_ksb_sen = pre.get("total_pot_kasbon", p_ksb_sen)
    is_kasbon_exceeded = False
    kasbon_warning = None
    if "saldo_kasbon" in pre:
        saldo_as_of = pre["saldo_kasbon"]
    else:
        from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
        branch_id = get_current_branch_id(c)
        akun_kasbon = get_akun_kasbon_by_tipe(c, "TUKANG")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=None,
            worker_kode=worker["worker_kode"],
            branch_id=branch_id,
            as_of_date=body.tanggal,
            exclude_source_kode=exclude_header,
        )
    effective_p_ksb_sen = max(p_ksb_sen, total_p_ksb_sen)
    if p_ksb_sen > 0 and effective_p_ksb_sen > saldo_as_of:
        is_kasbon_exceeded = True
        kasbon_warning = (
            f"Potongan kasbon (Rp {from_sen(effective_p_ksb_sen):,}) melebihi saldo kasbon tercatat "
            f"per {body.tanggal} (tersedia: Rp {from_sen(saldo_as_of):,})."
        )
```

#### Baris `693-718` (Agregasi `worker_pot_totals` di `_calculate_lines`)
```python
    worker_pot_totals = {}
    for line in body.lines:
        w_row = workers_map.get(line.member_id)
        if w_row:
            wk_k = w_row["worker_kode"]
            worker_pot_totals[wk_k] = worker_pot_totals.get(wk_k, 0) + to_sen(line.pot_kasbon)

    def _build_preloaded(w_row):
        if not w_row:
            return None
        wk_k = w_row["worker_kode"]
        return {
            "is_withholder": is_withholder,
            "mtd_resolver": _mtd_resolver,
            "ytd": ytd_map.get(wk_k, (0, 0, 0)),
            "saldo_kasbon": kasbon_map.get(wk_k, 0),
            "total_pot_kasbon": worker_pot_totals.get(wk_k, 0),
        }

    return [
        _calculate_line(
            c, body, line, context, workers_map.get(line.member_id), profiles_map, exclude_header,
            preloaded=_build_preloaded(workers_map.get(line.member_id)),
        )
        for line in body.lines
    ]
```

#### Baris `842-896` (`_enforce_kasbon_post_guard`)
```python
# [OVERRIDE FROZEN FUNCTION: _enforce_kasbon_post_guard — Wave 2B-2 F-05A-02 Hard Guard Anti-Saldo Kasbon Minus]
def _enforce_kasbon_post_guard(c, body, exclude_header=""):
    pot_by_worker = {}
    for line in body.lines:
        p_ksb_sen = to_sen(line.pot_kasbon)
        if p_ksb_sen < 0:
            raise HTTPException(400, "Potongan kasbon tidak boleh bernilai negatif.")
        if p_ksb_sen == 0:
            continue
        worker = _load_worker(c, line.member_id)
        wk = worker["worker_kode"]
        pot_by_worker[wk] = pot_by_worker.get(wk, 0) + p_ksb_sen

    if not pot_by_worker:
        return

    tanggal = _require_iso_date(body.tanggal)
    branch_id = get_current_branch_id(c)
    from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
    akun_kasbon = get_akun_kasbon_by_tipe(c, "TUKANG")

    for worker_kode in sorted(pot_by_worker.keys()):
        total_pot_sen = pot_by_worker[worker_kode]
        c.lock_transaction_key(f"kasbon-balance:{branch_id}:WORKER:{worker_kode}:{akun_kasbon}")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=None,
            worker_kode=worker_kode,
            branch_id=branch_id,
            as_of_date=tanggal,
            exclude_source_kode=exclude_header,
        )
        saldo_total = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=None,
            worker_kode=worker_kode,
            branch_id=branch_id,
            as_of_date=None,
            exclude_source_kode=exclude_header,
        )
        if total_pot_sen > saldo_as_of:
            raise HTTPException(
                400,
                f"Potongan kasbon pekerja '{worker_kode}' (Rp {from_sen(total_pot_sen):,}) "
                f"melebihi saldo kasbon aktif per {tanggal} (tersedia: Rp {from_sen(saldo_as_of):,}).",
            )
        if total_pot_sen > saldo_total:
            raise HTTPException(
                400,
                f"Potongan kasbon pekerja '{worker_kode}' (Rp {from_sen(total_pot_sen):,}) "
                f"melebihi sisa saldo kasbon keseluruhan (tersedia: Rp {from_sen(saldo_total):,}).",
            )
```

#### Baris `940-1010` (`UpahService.post_upah`)
```python
    @staticmethod
    def post_upah(c, body, actor: str = 'system'):
        from core.numbering import generate_kode

        body.status = _status(body.status)
        if body.cost_center:
            cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (body.cost_center,)).fetchone()
            if cc and (cc["status"] == "Non-Aktif" or cc["is_active"] == 0):
                raise HTTPException(400, f"Proyek '{body.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")

        group = c.execute(
            "SELECT is_active FROM labor_groups WHERE id=?", (body.group_id,)
        ).fetchone()
        if not group or not group["is_active"]:
            raise HTTPException(400, "Grup pekerja tidak ditemukan atau sudah dinonaktifkan")

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body)

        # [OVERRIDE FROZEN FUNCTION: post_upah — TASK 9 Backend Numbering Generator Integrity]
        no_dokumen = generate_kode(c, "upah", transaction_date=body.tanggal)
        body.no_dokumen = no_dokumen
        header_kode = UpahRepository.create_header(c, body)
        calculated = _calculate_lines(c, body)
        for index, item in enumerate(calculated, start=1):
            line_data = item["line"]
            UpahRepository.create_line(c, header_kode, index, line_data, item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE upah_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )

        if body.status == "Draft":
            c.execute("UPDATE upah_header SET status='Draft' WHERE kode=?", (header_kode,))
        else:
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            accounts = _journal_accounts(c, body.tipe_upah, calculated)
            journal_lines = []
            for item in calculated:
                _append_journal_lines(c, journal_lines, item, accounts, cost_center=body.cost_center)
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=body.no_dokumen,
                    modul=SystemModule.UPAH,
                    source_type="upah_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE upah_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            header = UpahRepository.get_header_by_kode(c, header_kode)
            for index, item in enumerate(calculated, start=1):
                _insert_statutory_snapshot(c, header, journal_kode, index, item)

            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "upah_header_kode", header_kode, expected_liability_sen)

        new_header = UpahRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "upah_header",
            header_kode,
            "INSERT",
            None,
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "id": header_kode, "no_dokumen": body.no_dokumen}
```

#### Baris `1012-1110` (`UpahService.put_upah`)
```python
    @staticmethod
    def put_upah(c, header_kode, body, actor: str = 'system'):
        c.lock_transaction_key(f"payroll-doc:{header_kode}")
        existing = UpahRepository.get_header_by_kode(c, header_kode)
        if not existing:
            raise HTTPException(404, "Data upah tidak ditemukan")
        if (existing["status"] or "").title() != "Draft":
            raise HTTPException(
                409, f"Dokumen dengan status '{existing['status']}' tidak dapat diedit. Hanya dokumen Draft yang dapat diperbarui."
            )
        
        old_header = dict(existing)

        # statutory_repo.void_posted(c, source_type="UPAH", source_kode=header_kode)

        body.status = _status(body.status)
        if body.cost_center:
            cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (body.cost_center,)).fetchone()
            if cc and (cc["status"] == "Non-Aktif" or cc["is_active"] == 0):
                raise HTTPException(400, f"Proyek '{body.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")

        group = c.execute(
            "SELECT is_active FROM labor_groups WHERE id=?", (body.group_id,)
        ).fetchone()
        if not group or not group["is_active"]:
            raise HTTPException(400, "Grup pekerja tidak ditemukan atau sudah dinonaktifkan")

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body, exclude_header=header_kode)

        c.execute("DELETE FROM upah_lines WHERE header_kode=?", (header_kode,))
        c.execute(
            """
            UPDATE upah_header
            SET tanggal=?, cost_center=?, group_id=?, tipe_upah=?, tgl_mulai=?,
                tgl_akhir=?, keterangan=?, status=?, updated_at=CURRENT_TIMESTAMP
            WHERE kode=? AND status='Draft'
            """,
            (
                body.tanggal,
                body.cost_center,
                body.group_id,
                body.tipe_upah,
                body.tgl_mulai,
                body.tgl_akhir,
                body.keterangan,
                body.status,
                header_kode,
            ),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Dokumen upah sudah berubah status secara konkuren.")
        body.no_dokumen = header_kode
        calculated = _calculate_lines(c, body, header_kode)
        for index, item in enumerate(calculated, start=1):
            line_data = item["line"]
            UpahRepository.create_line(c, header_kode, index, line_data, item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE upah_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )

        if body.status == "Posted":
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            accounts = _journal_accounts(c, body.tipe_upah, calculated)
            journal_lines = []
            for item in calculated:
                _append_journal_lines(c, journal_lines, item, accounts, cost_center=body.cost_center)
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=header_kode,
                    modul=SystemModule.UPAH,
                    source_type="upah_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE upah_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            header = UpahRepository.get_header_by_kode(c, header_kode)
            for index, item in enumerate(calculated, start=1):
                _insert_statutory_snapshot(c, header, journal_kode, index, item)

            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "upah_header_kode", header_kode, expected_liability_sen)
        
        new_header = UpahRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "upah_header",
            header_kode,
            "UPDATE",
            json.dumps(old_header, default=str),
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "id": header_kode, "no_dokumen": header_kode}
```

---

### B. `payroll/services/gaji_mingguan_service.py`

#### Baris `10-18` (Import `get_current_branch_id`, `_require_iso_date`)
```python
from core import require_setting
from core.enums import SystemModule
from core.audit_service import write_audit
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.money import from_sen, multiply_money, to_sen
from core.settings import get_current_branch_id
from core.utils import _require_iso_date
from payroll.domain.payroll_orchestrator import calculate_all
```

#### Baris `143-195` (`_enforce_kasbon_post_guard`)
```python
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
```

#### Baris `223-385` (`GajiMingguanService.post_gaji_mingguan` & `GajiMingguanService.put_gaji_mingguan`)
```python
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
```

---

### C. `payroll/services/gaji_service.py`

#### Baris `16-18` (Import `_require_iso_date`)
```python
from core.settings import get_setting, is_pph21_withholder, get_current_branch_id
from core.utils import iter_chunks, _require_iso_date
from payroll.core.payroll_calculator import calculate_payroll_internal
```

#### Baris `484-510` (Bagian kasbon di `_calculate_line`)
```python
    p_ksb = components["p_ksb"]
    total_p_ksb = pre.get("total_pot_kasbon", p_ksb)
    is_kasbon_exceeded = False
    kasbon_warning = None
    if "saldo_kasbon" in pre:
        saldo_as_of = pre["saldo_kasbon"]
    else:
        from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
        branch_id = get_current_branch_id(c)
        akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=source_line.employee_kode,
            worker_kode=None,
            branch_id=branch_id,
            as_of_date=body.tanggal,
            exclude_source_kode=exclude_header,
        )
    effective_p_ksb = max(p_ksb, total_p_ksb)
    if p_ksb > 0 and effective_p_ksb > saldo_as_of:
        is_kasbon_exceeded = True
        kasbon_warning = (
            f"Informasi: Potongan kasbon (Rp {from_sen(effective_p_ksb):,}) melebihi catatan saldo sistem "
            f"(tercatat: Rp {from_sen(saldo_as_of):,}). Tetap diproses sesuai instruksi operasional."
        )
```

#### Baris `811-832` (Agregasi `emp_pot_totals` di `_calculate_lines`)
```python
    emp_pot_totals = {}
    for line in body.lines:
        if line.employee_kode:
            emp_pot_totals[line.employee_kode] = emp_pot_totals.get(line.employee_kode, 0) + to_sen(line.pot_kasbon)

    return [
        _calculate_line(
            c, body, line, context, profiles_map.get(line.employee_kode),
            weekly_bruto=weekly_bruto_map.get(line.employee_kode, 0),
            exclude_header=exclude_header,
            exclude_weekly_kodes=exclude_weekly_kodes,
            preloaded={
                "employee": employees_map.get(line.employee_kode),
                "is_withholder": is_withholder,
                "mtd_resolver": _mtd_resolver,
                "ytd": ytd_map.get(line.employee_kode, (0, 0, 0)),
                "saldo_kasbon": kasbon_map.get(line.employee_kode, 0),
                "total_pot_kasbon": emp_pot_totals.get(line.employee_kode, 0),
            },
        )
        for line in body.lines
    ]
```

#### Baris `926-978` (`_enforce_kasbon_post_guard`)
```python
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
```

#### Baris `1075-1245` (`GajiService.post_gaji` & `GajiService.put_gaji`)
```python
    @staticmethod
    def post_gaji(c, body, actor: str = 'system'):
        from core.numbering import generate_kode
        from core.settings import get_current_branch_id
        from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository

        body.status = _status(body.status)
        if not body.branch_id:
            body.branch_id = get_current_branch_id(c)
        weekly_kodes = getattr(body, "weekly_kodes", None) or []
        weekly_bruto_map = {}
        if body.status != "Draft" and weekly_kodes:
            weekly_bruto_map = GajiMingguanRepository.get_bruto_by_employee_for_headers(c, weekly_kodes)

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body)

        no_dokumen = generate_kode(c, "gaji", transaction_date=body.tanggal)
        header_kode = GajiRepository.create_header(c, body, no_dokumen)
        calculated = _calculate_lines(c, body, weekly_bruto_map=weekly_bruto_map, exclude_weekly_kodes=weekly_kodes)

        for index, item in enumerate(calculated, start=1):
            GajiRepository.create_line(c, header_kode, index, item["line"], item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE gaji_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )

        if body.status == "Draft":
            c.execute("UPDATE gaji_header SET status='Draft' WHERE kode=?", (header_kode,))
        else:
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            accounts = _journal_accounts(c, calculated)
            journal_lines = []
            for item in calculated:
                _append_journal_lines(c, journal_lines, item, accounts)
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=no_dokumen,
                    modul=SystemModule.GAJI,
                    source_type="gaji_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE gaji_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            header = GajiRepository.get_header_by_kode(c, header_kode)
            for index, item in enumerate(calculated, start=1):
                _insert_statutory_snapshot(c, header, journal_kode, index, item)

            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "gaji_header_kode", header_kode, expected_liability_sen)

            if weekly_kodes:
                for w_kode in weekly_kodes:
                    statutory_repo.insert_consolidation(
                        c,
                        weekly_source_kode=w_kode,
                        monthly_header_kode=header_kode,
                        branch_id=header["branch_id"],
                        consolidated_by=actor
                    )

        new_header = GajiRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "gaji_header",
            header_kode,
            "INSERT",
            None,
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "id": header_kode, "no_dokumen": no_dokumen}

    @staticmethod
    def put_gaji(c, header_kode, body, actor: str = 'system'):
        from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
        
        c.lock_transaction_key(f"payroll-doc:{header_kode}")
        existing = GajiRepository.get_header_by_kode(c, header_kode)
        if not existing:
            raise HTTPException(404, "Data gaji tidak ditemukan")
        if (existing["status"] or "").title() != "Draft":
            raise HTTPException(
                409, f"Dokumen dengan status '{existing['status']}' tidak dapat diedit. Hanya dokumen Draft yang dapat diperbarui."
            )
        
        # statutory_repo.void_posted(c, source_type="GAJI", source_kode=header_kode)

        body.status = _status(body.status)
        weekly_kodes = getattr(body, "weekly_kodes", None) or []
        weekly_bruto_map = {}
        if body.status != "Draft" and weekly_kodes:
            weekly_bruto_map = GajiMingguanRepository.get_bruto_by_employee_for_headers(c, weekly_kodes)

        if body.status == "Posted":
            _enforce_kasbon_post_guard(c, body, exclude_header=header_kode)

        old_header = dict(existing)
        c.execute("DELETE FROM gaji_lines WHERE header_kode=?", (header_kode,))
        c.execute(
            """
            UPDATE gaji_header
            SET tanggal=?, periode=?, keterangan=?, status=?, updated_at=CURRENT_TIMESTAMP
            WHERE kode=? AND status='Draft'
            """,
            (body.tanggal, body.periode, body.keterangan, body.status, header_kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Dokumen gaji sudah berubah status secara konkuren.")

        calculated = _calculate_lines(c, body, header_kode, weekly_bruto_map=weekly_bruto_map, exclude_weekly_kodes=weekly_kodes)
        for index, item in enumerate(calculated, start=1):
            GajiRepository.create_line(c, header_kode, index, item["line"], item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE gaji_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )

        if body.status == "Posted":
            from payroll.services.payroll_payment_service import verify_posted_payroll_liability_parity

            accounts = _journal_accounts(c, calculated)
            journal_lines = []
            for item in calculated:
                _append_journal_lines(c, journal_lines, item, accounts)
            journal_kode = write_journal(
                c,
                JournalPayload(created_by=actor, tanggal=body.tanggal,
                    no_dokumen=header_kode,
                    modul=SystemModule.GAJI,
                    source_type="gaji_header",
                    source_kode=header_kode,
                    lines=journal_lines,
                ),
            )
            c.execute("UPDATE gaji_header SET journal_ref_posting_kode=? WHERE kode=?", (journal_kode, header_kode))
            header = GajiRepository.get_header_by_kode(c, header_kode)
            for index, item in enumerate(calculated, start=1):
                _insert_statutory_snapshot(c, header, journal_kode, index, item)

            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "gaji_header_kode", header_kode, expected_liability_sen)

            if weekly_kodes:
                statutory_repo.void_consolidation(c, monthly_header_kode=header_kode)
                for w_kode in weekly_kodes:
                    statutory_repo.insert_consolidation(
                        c,
                        weekly_source_kode=w_kode,
                        monthly_header_kode=header_kode,
                        branch_id=header["branch_id"],
                        consolidated_by=actor
                    )

        new_header = GajiRepository.get_header_by_kode(c, header_kode)
        write_audit(
            c,
            "gaji_header",
            header_kode,
            "UPDATE",
            json.dumps(old_header, default=str),
            json.dumps(dict(new_header), default=str),
            user=actor,
        )
        return {"ok": True, "id": header_kode, "no_dokumen": header_kode}
```

---

## 2. Isi Utuh `tests/test_wave2b2_payroll_kasbon_guard.py` (0 Panggilan `_seed_data`)

```python
import json
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter
from core.money import from_sen, to_sen
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from payroll.routes.payroll_api_router import (
    GajiBody,
    GajiLine,
    GajiMingguanBody,
    GajiMingguanLine,
    KasbonBody,
    PelunasanBody,
    UpahBody,
    UpahLine,
)
from payroll.services.gaji_mingguan_service import GajiMingguanService
from payroll.services.gaji_service import GajiService
from payroll.services.kasbon_service import KasbonService, _get_kasbon_fungible_balance_sen
from payroll.services.upah_service import UpahService


def _setup_clean_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, isolation_level="IMMEDIATE", timeout=30.0)
    conn.row_factory = None
    conn.execute("PRAGMA foreign_keys = ON")
    c = _SQLiteAdapter(conn)

    # DDL kosong SAJA — DILARANG memanggil _seed_data
    _create_database(c)

    # 2 Cabang untuk verifikasi isolasi branch_id
    c.execute(
        "INSERT INTO branches (branch_id, kode, nama) VALUES (?, ?, ?)",
        (10000, "BR-PUSAT", "Kantor Pusat Uji"),
    )
    c.execute(
        "INSERT INTO branches (branch_id, kode, nama) VALUES (?, ?, ?)",
        (20000, "BR-CAB2", "Cabang Kedua Uji"),
    )

    # Kategori COA & COA sintetik non-konvensional (zero-hardcode proof)
    c.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (1, 'ASET', 'Aset', 'D', 'BS', 10000)"
    )
    c.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (2, 'LIAB', 'Kewajiban', 'K', 'BS', 10000)"
    )
    c.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (3, 'BEBAN', 'Beban', 'D', 'PL', 10000)"
    )

    coas = [
        ("X-KAS-01", "Kas Sintetik", 1, 10000),
        ("X-KSB-TK", "Piutang Kasbon Tukang Sintetik", 1, 10000),
        ("X-KSB-EMP", "Piutang Kasbon Karyawan Sintetik", 1, 10000),
        ("X-HUT-TK", "Hutang Upah Tukang Sintetik", 2, 10000),
        ("X-HUT-EMP", "Hutang Gaji Karyawan Sintetik", 2, 10000),
        ("X-POT-01", "Potongan Lain Sintetik", 2, 10000),
        ("X-UPH-01", "Beban Upah Langsung Sintetik", 3, 10000),
        ("X-GAJ-01", "Beban Gaji Kantor Sintetik", 3, 10000),
    ]
    for kode, nama, cat_id, br in coas:
        c.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, 1, ?)",
            (kode, nama, cat_id, br),
        )

    # Settings dinamis (non-pemotong PPh 21 agar tidak bergantung tabel tarif pajak statis)
    settings_rows = [
        ("current_branch_id", "10000"),
        ("head_branch_id", "10000"),
        ("status_pemotong_pph21", "0"),
        ("dasar_pengenaan_bpjs", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_pph", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_bpjs_upah", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_pph_upah", json.dumps(["gaji_pokok"])),
        ("akun_kas", "X-KAS-01"),
        ("akun_kasbon_tk", "X-KSB-TK"),
        ("akun_kasbon_employee", "X-KSB-EMP"),
        ("akun_tk_langsung", "X-UPH-01"),
        ("akun_tk_borongan", "X-UPH-01"),
        ("akun_hutang_upah_tk", "X-HUT-TK"),
        ("akun_gaji", "X-GAJ-01"),
        ("akun_hutang_gaji_employee", "X-HUT-EMP"),
        ("akun_potongan_lain", "X-POT-01"),
        ("akun_potongan_lain_tk", "X-POT-01"),
    ]
    for k, v in settings_rows:
        c.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    # Personnel types
    c.execute(
        "INSERT INTO personnel_types (kode, label, settings_key_kasbon) VALUES ('TUKANG', 'Kasbon Tukang', 'akun_kasbon_tk')"
    )
    c.execute(
        "INSERT INTO personnel_types (kode, label, settings_key_kasbon) VALUES ('KARYAWAN', 'Kasbon Karyawan', 'akun_kasbon_employee')"
    )

    # Payment methods
    c.execute(
        "INSERT INTO payment_methods (kode, label, is_active, akun_debet_default, akun_kredit_default) VALUES ('TUNAI', 'Tunai', 1, 'X-KAS-01', 'X-KAS-01')"
    )

    # Numbering rules (prefix non-default agar lolos validate_prefix_is_configured)
    rules = [
        ("upah", "Upah Uji", "UPHTST", 3, "monthly", "upah_header", "kode"),
        ("gaji", "Gaji Uji", "GAJTST", 3, "monthly", "gaji_header", "kode"),
        ("gaji_mingguan", "Gaji Mingguan Uji", "GJMTST", 3, "monthly", "gaji_mingguan_header", "kode"),
        ("kasbon", "Kasbon Uji", "KSBTST", 3, "monthly", "kasbon", "kode"),
        ("kasbon_pelunasan", "Pelunasan Kasbon Uji", "LNSTST", 3, "monthly", "journal_header", "kode"),
        ("journal", "Jurnal Uji", "JRNTST", 3, "monthly", "journal_header", "kode"),
    ]
    for ent, lbl, pfx, pad, ptype, tbl, col in rules:
        c.execute(
            "INSERT INTO numbering_rules (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ent, lbl, pfx, pad, ptype, tbl, col),
        )

    # Cost center & master pekerja/karyawan
    c.execute(
        "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES ('CC-TST-01', 'Proyek Uji', 'Aktif', 1, 10000)"
    )

    # Workers & labor group/members (2 member rows untuk WKR-001 agar uji multi-baris bekerja juga lintas member_id)
    c.execute(
        "INSERT INTO workers (kode, nama, jenis_pegawai, upah_harian, uang_makan_harian, upah_lembur_jam, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
        "VALUES ('WKR-001', 'Tukang Satu', 'Harian', 20000000, 0, 0, 0, 0, 1, 10000)"
    )
    c.execute(
        "INSERT INTO workers (kode, nama, jenis_pegawai, upah_harian, uang_makan_harian, upah_lembur_jam, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
        "VALUES ('WKR-002', 'Tukang Dua', 'Harian', 20000000, 0, 0, 0, 0, 1, 10000)"
    )
    c.execute(
        "INSERT INTO labor_groups (id, kode, nama, is_active, branch_id) VALUES (1, 'GRP-01', 'Tim Uji', 1, 10000)"
    )
    c.execute(
        "INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (1, 1, 'WKR-001', 'Tukang Satu', 'Tukang', 1, 10000)"
    )
    c.execute(
        "INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (2, 1, 'WKR-001', 'Tukang Satu (Shift 2)', 'Tukang', 1, 10000)"
    )
    c.execute(
        "INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (3, 1, 'WKR-002', 'Tukang Dua', 'Tukang', 1, 10000)"
    )

    # Employees
    c.execute(
        "INSERT INTO employees (kode, nama, jenis_pegawai, gaji_pokok, status, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
        "VALUES ('EMP-001', 'Pegawai Satu', 'Tetap', 500000000, 'Aktif', 0, 0, 1, 10000)"
    )
    c.execute(
        "INSERT INTO employees (kode, nama, jenis_pegawai, gaji_pokok, status, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
        "VALUES ('EMP-002', 'Pegawai Dua', 'Tetap', 500000000, 'Aktif', 0, 0, 1, 10000)"
    )

    # Tax profiles (wajib untuk upah_service & gaji_service)
    c.execute(
        "INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('WKR-001', 'WORKER', 'GROSS', 'TK/0', '2026-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('WKR-002', 'WORKER', 'GROSS', 'TK/0', '2026-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('EMP-001', 'EMPLOYEE', 'GROSS', 'TK/0', '2026-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('EMP-002', 'EMPLOYEE', 'GROSS', 'TK/0', '2026-01-01', 1, 10000)"
    )

    conn.commit()
    return conn


@pytest.fixture
def clean_db(tmp_path):
    db_file = tmp_path / "wave2b2_clean.db"
    conn = _setup_clean_db(str(db_file))
    adapter = _SQLiteAdapter(conn)
    yield adapter
    conn.close()


def _disburse_kasbon(c, *, tanggal: str, tipe: str, nominal_rp: Decimal, worker_kode=None, employee_kode=None) -> str:
    body = KasbonBody(
        tanggal=tanggal,
        tipe=tipe,
        worker_kode=worker_kode,
        employee_kode=employee_kode,
        nominal=nominal_rp,
        keterangan="Kasbon Uji",
        payment_method_kode="TUNAI",
        is_direct_disburse=True,
    )
    res = KasbonService.post_kasbon(c, body, actor="tester")
    c.raw_conn().commit()
    return res["kode"]


def _gl_kasbon_balance_sen(c, coa_kode: str, *, worker_kode=None, employee_kode=None, branch_id=10000) -> int:
    if worker_kode:
        row = c.execute(
            "SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS bal "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
            "WHERE jl.coa_kode=? AND jl.worker_kode=? AND jl.branch_id=? AND jh.branch_id=?",
            (coa_kode, worker_kode, branch_id, branch_id),
        ).fetchone()
    else:
        row = c.execute(
            "SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS bal "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
            "WHERE jl.coa_kode=? AND jl.employee_kode=? AND jl.branch_id=? AND jh.branch_id=?",
            (coa_kode, employee_kode, branch_id, branch_id),
        ).fetchone()
    return int(row["bal"] or 0)


def _assert_all_journals_balanced(c):
    unbalanced = c.execute(
        "SELECT header_kode, SUM(debit) AS d, SUM(kredit) AS k "
        "FROM journal_lines GROUP BY header_kode HAVING SUM(debit) != SUM(kredit)"
    ).fetchall()
    assert unbalanced == []


def _make_upah_body(tanggal: str, status: str, lines: list[UpahLine]) -> UpahBody:
    return UpahBody(
        tanggal=tanggal,
        group_id=1,
        cost_center="CC-TST-01",
        tgl_mulai=tanggal,
        tgl_akhir=tanggal,
        keterangan="Upah Uji",
        tipe_upah="HARIAN",
        status=status,
        lines=lines,
    )


def _make_upah_line(member_id: int, pot_kasbon_rp: Decimal, hari_kerja: float = 5.0, upah_harian_rp: Decimal = Decimal("200000")) -> UpahLine:
    return UpahLine(
        member_id=member_id,
        hari_kerja=hari_kerja,
        upah_harian_default=upah_harian_rp,
        pot_kasbon=pot_kasbon_rp,
    )


def _make_gaji_body(tanggal: str, status: str, lines: list[GajiLine]) -> GajiBody:
    return GajiBody(
        periode=tanggal[:7],
        tanggal=tanggal,
        keterangan="Gaji Uji",
        status=status,
        branch_id=10000,
        lines=lines,
    )


def _make_gaji_line(employee_kode: str, pot_kasbon_rp: Decimal, hari_kerja: float = 20.0) -> GajiLine:
    return GajiLine(
        employee_kode=employee_kode,
        hari_kerja=hari_kerja,
        pot_kasbon=pot_kasbon_rp,
    )


def _make_gjm_body(tanggal: str, status: str, lines: list[GajiMingguanLine]) -> GajiMingguanBody:
    return GajiMingguanBody(
        minggu_ke="2026-W41",
        tgl_mulai=tanggal,
        tgl_akhir=tanggal,
        tanggal=tanggal,
        keterangan="Gaji Mingguan Uji",
        status=status,
        lines=lines,
    )


def _make_gjm_line(employee_kode: str, pot_kasbon_rp: Decimal, insentif_rp: Decimal = Decimal("100000"), hari: float = 5.0) -> GajiMingguanLine:
    return GajiMingguanLine(
        employee_kode=employee_kode,
        hari_masuk=hari,
        insentif_harian=insentif_rp,
        pot_kasbon=pot_kasbon_rp,
    )


# ── (a) UPAH LAPANGAN ─────────────────────────────────────────────────────────

def test_upah_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
    c = clean_db
    # Saldo 0 -> potong Rp 300.000 wajib ditolak 400 tanpa efek samping
    body_zero = _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))])
    with pytest.raises(HTTPException) as exc:
        UpahService.post_upah(c, body_zero, actor="tester")
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM upah_header").fetchone()["n"] == 0
    assert c.execute("SELECT COUNT(*) AS n FROM upah_lines").fetchone()["n"] == 0
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0

    # Saldo Rp 200.000 -> potong Rp 300.000 wajib ditolak 400 tanpa efek samping
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")
    body_partial = _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))])
    with pytest.raises(HTTPException) as exc2:
        UpahService.post_upah(c, body_partial, actor="tester")
    assert exc2.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM upah_header").fetchone()["n"] == 0
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header WHERE modul='UPAH'").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == to_sen(Decimal("200000"))


def test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked(clean_db):
    c = clean_db
    ksb_kode = _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")

    # Skenario 1: Draft dibuat dengan potongan Rp 300.000 (melebihi saldo 200rb) -> promote ditolak
    draft_res = UpahService.post_upah(
        c,
        _make_upah_body("2026-10-08", "Draft", [_make_upah_line(1, Decimal("300000"))]),
        actor="tester",
    )
    c.raw_conn().commit()
    kode_1 = draft_res["id"]

    with pytest.raises(HTTPException) as exc:
        UpahService.put_upah(
            c,
            kode_1,
            _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))]),
            actor="tester",
        )
    assert exc.value.status_code == 400
    hdr = c.execute("SELECT status FROM upah_header WHERE kode=?", (kode_1,)).fetchone()
    assert hdr["status"] == "Draft"
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header WHERE modul='UPAH'").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == to_sen(Decimal("200000"))

    # Skenario 2: Draft dibuat saat saldo cukup (200rb), lalu kasbon dilunasi tunai sebelum promote -> promote wajib ditolak
    draft_res_2 = UpahService.post_upah(
        c,
        _make_upah_body("2026-10-09", "Draft", [_make_upah_line(1, Decimal("200000"))]),
        actor="tester",
    )
    c.raw_conn().commit()
    kode_2 = draft_res_2["id"]

    KasbonService.post_pelunasan(
        c,
        PelunasanBody(
            kasbon_kode=ksb_kode,
            tanggal="2026-10-05",
            nominal=Decimal("200000"),
            payment_method_kode="TUNAI",
        ),
        actor="tester",
    )
    c.raw_conn().commit()

    with pytest.raises(HTTPException) as exc2:
        UpahService.put_upah(
            c,
            kode_2,
            _make_upah_body("2026-10-09", "Posted", [_make_upah_line(1, Decimal("200000"))]),
            actor="tester",
        )
    assert exc2.value.status_code == 400
    hdr2 = c.execute("SELECT status FROM upah_header WHERE kode=?", (kode_2,)).fetchone()
    assert hdr2["status"] == "Draft"
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0


def test_upah_multiline_same_worker_aggregation_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")

    # 2 baris untuk worker WKR-001 (member_id 1 dan 2) @ Rp 150.000 = Rp 300.000 > saldo Rp 200.000
    body = _make_upah_body(
        "2026-10-08",
        "Posted",
        [_make_upah_line(1, Decimal("150000")), _make_upah_line(2, Decimal("150000"))],
    )
    with pytest.raises(HTTPException) as exc:
        UpahService.post_upah(c, body, actor="tester")
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM upah_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == to_sen(Decimal("200000"))


def test_upah_cutoff_future_kasbon_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-15", tipe="TUKANG", nominal_rp=Decimal("500000"), worker_kode="WKR-001")

    body = _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))])
    with pytest.raises(HTTPException) as exc:
        UpahService.post_upah(c, body, actor="tester")
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM upah_header").fetchone()["n"] == 0


def test_upah_valid_deduction_and_preview_warning(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")

    # Preview over-limit tetap informatif tanpa crash
    preview = UpahService.calculate_upah(
        c, _make_upah_body("2026-10-08", "Draft", [_make_upah_line(1, Decimal("300000"))])
    )
    assert preview["lines"][0]["is_kasbon_exceeded"] is True
    assert preview["lines"][0]["kasbon_warning"]

    # Potongan sah (Rp 200.000 == saldo Rp 200.000) berhasil Posted seimbang
    res = UpahService.post_upah(
        c, _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("200000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert res["ok"] is True
    _assert_all_journals_balanced(c)
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0


# ── (b) GAJI KANTOR ───────────────────────────────────────────────────────────

def test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
    c = clean_db
    # Saldo 0 -> potong Rp 700.000 ditolak 400
    with pytest.raises(HTTPException) as exc:
        GajiService.post_gaji(
            c, _make_gaji_body("2026-10-25", "Posted", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
        )
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == 0

    # Saldo Rp 500.000 -> potong Rp 700.000 ditolak 400
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")
    with pytest.raises(HTTPException) as exc2:
        GajiService.post_gaji(
            c, _make_gaji_body("2026-10-25", "Posted", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
        )
    assert exc2.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == to_sen(Decimal("500000"))


def test_gaji_promote_draft_exceeds_balance_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")

    draft_res = GajiService.post_gaji(
        c, _make_gaji_body("2026-10-25", "Draft", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
    )
    c.raw_conn().commit()
    kode = draft_res["id"]

    with pytest.raises(HTTPException) as exc:
        GajiService.put_gaji(
            c, kode, _make_gaji_body("2026-10-25", "Posted", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
        )
    assert exc.value.status_code == 400
    assert c.execute("SELECT status FROM gaji_header WHERE kode=?", (kode,)).fetchone()["status"] == "Draft"
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header WHERE modul='GAJI'").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == to_sen(Decimal("500000"))


def test_gaji_multiline_and_cutoff_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-15", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")

    # Cut-off: kasbon tgl 2026-10-15 tidak boleh dipotong gaji tgl 2026-10-08
    with pytest.raises(HTTPException) as exc_cut:
        GajiService.post_gaji(
            c, _make_gaji_body("2026-10-08", "Posted", [_make_gaji_line("EMP-001", Decimal("300000"))]), actor="tester"
        )
    assert exc_cut.value.status_code == 400

    # Multi-baris: tgl 2026-10-25 saldo 500rb, 2 baris @ 350rb = 700rb -> ditolak 400
    with pytest.raises(HTTPException) as exc_mul:
        GajiService.post_gaji(
            c,
            _make_gaji_body(
                "2026-10-25",
                "Posted",
                [_make_gaji_line("EMP-001", Decimal("350000")), _make_gaji_line("EMP-001", Decimal("350000"))],
            ),
            actor="tester",
        )
    assert exc_mul.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_header").fetchone()["n"] == 0


def test_gaji_valid_deduction_and_preview_warning(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")

    preview = GajiService.calculate_draft_gaji(
        c, _make_gaji_body("2026-10-25", "Draft", [_make_gaji_line("EMP-001", Decimal("700000"))])
    )
    assert preview["lines"][0]["is_kasbon_exceeded"] is True
    assert preview["lines"][0]["kasbon_warning"]

    res = GajiService.post_gaji(
        c, _make_gaji_body("2026-10-25", "Posted", [_make_gaji_line("EMP-001", Decimal("500000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert res["ok"] is True
    _assert_all_journals_balanced(c)
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == 0


# ── (c) GAJI MINGGUAN ─────────────────────────────────────────────────────────

def test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
    c = clean_db
    # Saldo 0 -> potong Rp 250.000 ditolak 400
    with pytest.raises(HTTPException) as exc:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
        )
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_mingguan_header").fetchone()["n"] == 0
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == 0

    # Saldo Rp 100.000 -> potong Rp 250.000 ditolak 400
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")
    with pytest.raises(HTTPException) as exc2:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
        )
    assert exc2.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_mingguan_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == to_sen(Decimal("100000"))


def test_gaji_mingguan_promote_draft_exceeds_balance_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")

    draft_res = GajiMingguanService.post_gaji_mingguan(
        c, _make_gjm_body("2026-10-08", "Draft", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
    )
    c.raw_conn().commit()
    kode = draft_res["kode"]
    assert kode.startswith("DFT-GJM-")

    with pytest.raises(HTTPException) as exc:
        GajiMingguanService.put_gaji_mingguan(
            c, kode, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
        )
    assert exc.value.status_code == 400
    hdr = c.execute("SELECT status, kode FROM gaji_mingguan_header WHERE kode=?", (kode,)).fetchone()
    assert hdr["status"] == "Draft"
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header WHERE modul='GAJI_MINGGUAN'").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == to_sen(Decimal("100000"))


def test_gaji_mingguan_multiline_and_cutoff_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-15", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")

    # Cut-off: kasbon tgl 2026-10-15 tidak boleh dipotong tgl 2026-10-08
    with pytest.raises(HTTPException) as exc_cut:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("100000"))]), actor="tester"
        )
    assert exc_cut.value.status_code == 400

    # Multi-baris: tgl 2026-10-20 saldo 100rb, 2 baris @ 75rb = 150rb -> ditolak 400
    with pytest.raises(HTTPException) as exc_mul:
        GajiMingguanService.post_gaji_mingguan(
            c,
            _make_gjm_body(
                "2026-10-20",
                "Posted",
                [_make_gjm_line("EMP-001", Decimal("75000")), _make_gjm_line("EMP-001", Decimal("75000"))],
            ),
            actor="tester",
        )
    assert exc_mul.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_mingguan_header").fetchone()["n"] == 0


def test_gaji_mingguan_valid_deduction_posts_balanced(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")

    res = GajiMingguanService.post_gaji_mingguan(
        c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("100000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert res["ok"] is True
    _assert_all_journals_balanced(c)
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == 0


# ── (d) PEMULIHAN SETELAH VOID & BEBAS BIAS REV-* & ISOLASI CABANG ─────────────

def test_void_restores_kasbon_balance_without_rev_bias_across_modules(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")

    # 1. Potong seluruh Rp 200.000 pada upah 2026-10-08
    uph1 = UpahService.post_upah(
        c, _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("200000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0

    # 2. Void upah -> terbentuk jurnal REV-*, saldo kasbon kembali tepat 200.000 (bukan 400.000)
    UpahService.del_upah(c, uph1["id"], actor="tester")
    c.raw_conn().commit()
    rev_count = c.execute(
        "SELECT COUNT(*) AS n FROM journal_header WHERE reversal_of_kode=?", (uph1["id"],)
    ).fetchone()["n"]
    assert rev_count == 1
    assert _get_kasbon_fungible_balance_sen(c, "X-KSB-TK", None, "WKR-001", 10000, as_of_date="2026-10-10") == to_sen(Decimal("200000"))

    # 3. Tidak boleh memotong 250.000 meski ada REV-* (uji anti bias REV-*!)
    with pytest.raises(HTTPException) as exc:
        UpahService.post_upah(
            c, _make_upah_body("2026-10-10", "Posted", [_make_upah_line(1, Decimal("250000"))]), actor="tester"
        )
    assert exc.value.status_code == 400

    # 4. Potong sah Rp 200.000 kembali berhasil
    uph2 = UpahService.post_upah(
        c, _make_upah_body("2026-10-10", "Posted", [_make_upah_line(1, Decimal("200000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert uph2["ok"] is True
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0


def test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated(clean_db):
    c = clean_db
    # Cabang 20000 punya kasbon EMP-001 Rp 300.000, cabang 10000 saldo 0 -> cabang 10000 wajib ditolak
    c.execute("UPDATE settings SET value='20000' WHERE key='current_branch_id'")
    c.raw_conn().commit()
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("300000"), employee_kode="EMP-001")

    c.execute("UPDATE settings SET value='10000' WHERE key='current_branch_id'")
    c.raw_conn().commit()
    with pytest.raises(HTTPException) as exc_br:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("100000"))]), actor="tester"
        )
    assert exc_br.value.status_code == 400

    # Di cabang 10000: kasbon 2026-10-01 Rp 200.000, potong habis tgl 2026-10-15, lalu backdate 2026-10-08 -> wajib ditolak 400!
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("200000"), employee_kode="EMP-002")
    GajiMingguanService.post_gaji_mingguan(
        c, _make_gjm_body("2026-10-15", "Posted", [_make_gjm_line("EMP-002", Decimal("200000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-002") == 0

    with pytest.raises(HTTPException) as exc_back:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-002", Decimal("100000"))]), actor="tester"
        )
    assert exc_back.value.status_code == 400
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-002") == 0
```

---

## 3. Output Mentah Penuh Eksekusi `pytest`

### A. Foto Sebelum (`py -m pytest tests/test_wave2b2_payroll_kasbon_guard.py -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 15 items

tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_direct_post_exceeds_zero_and_partial_balance_blocked FAILED [  6%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked FAILED [ 13%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_multiline_same_worker_aggregation_blocked FAILED [ 20%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_cutoff_future_kasbon_blocked FAILED [ 26%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_valid_deduction_and_preview_warning PASSED [ 33%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked FAILED [ 40%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_promote_draft_exceeds_balance_blocked FAILED [ 46%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_multiline_and_cutoff_blocked FAILED [ 53%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_valid_deduction_and_preview_warning PASSED [ 60%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked FAILED [ 66%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_promote_draft_exceeds_balance_blocked FAILED [ 73%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_multiline_and_cutoff_blocked FAILED [ 80%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_valid_deduction_posts_balanced PASSED [ 86%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_void_restores_kasbon_balance_without_rev_bias_across_modules FAILED [ 93%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated FAILED [100%]

================================== FAILURES ===================================
_______ test_upah_direct_post_exceeds_zero_and_partial_balance_blocked ________

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BD350E350>

    def test_upah_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
        c = clean_db
        # Saldo 0 -> potong Rp 300.000 wajib ditolak 400 tanpa efek samping
        body_zero = _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))])
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:304: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-TK' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_____ test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked ______

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDC00770>

    def test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked(clean_db):
        c = clean_db
        ksb_kode = _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")
    
        # Skenario 1: Draft dibuat dengan potongan Rp 300.000 (melebihi saldo 200rb) -> promote ditolak
        draft_res = UpahService.post_upah(
            c,
            _make_upah_body("2026-10-08", "Draft", [_make_upah_line(1, Decimal("300000"))]),
            actor="tester",
        )
        c.raw_conn().commit()
        kode_1 = draft_res["id"]
    
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:336: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-TK' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_____________ test_upah_multiline_same_worker_aggregation_blocked _____________

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDC05130>

    def test_upah_multiline_same_worker_aggregation_blocked(clean_db):
        c = clean_db
        _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")
    
        # 2 baris untuk worker WKR-001 (member_id 1 dan 2) @ Rp 150.000 = Rp 300.000 > saldo Rp 200.000
        body = _make_upah_body(
            "2026-10-08",
            "Posted",
            [_make_upah_line(1, Decimal("150000")), _make_upah_line(2, Decimal("150000"))],
        )
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:393: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-TK' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-TK' (Aset) normal balance DEBIT, tapi diisi KREDIT.
___________________ test_upah_cutoff_future_kasbon_blocked ____________________

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDA838A0>

    def test_upah_cutoff_future_kasbon_blocked(clean_db):
        c = clean_db
        _disburse_kasbon(c, tanggal="2026-10-15", tipe="TUKANG", nominal_rp=Decimal("500000"), worker_kode="WKR-001")
    
        body = _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))])
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:405: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-TK' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_______ test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked ________

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDD74D70>

    def test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
        c = clean_db
        # Saldo 0 -> potong Rp 700.000 ditolak 400
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:437: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-EMP' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_______________ test_gaji_promote_draft_exceeds_balance_blocked _______________

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDE0C210>

    def test_gaji_promote_draft_exceeds_balance_blocked(clean_db):
        c = clean_db
        _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")
    
        draft_res = GajiService.post_gaji(
            c, _make_gaji_body("2026-10-25", "Draft", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
        )
        c.raw_conn().commit()
        kode = draft_res["id"]
    
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:466: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-EMP' (Aset) normal balance DEBIT, tapi diisi KREDIT.
___________________ test_gaji_multiline_and_cutoff_blocked ____________________

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDBB3B90>

    def test_gaji_multiline_and_cutoff_blocked(clean_db):
        c = clean_db
        _disburse_kasbon(c, tanggal="2026-10-15", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")
    
        # Cut-off: kasbon tgl 2026-10-15 tidak boleh dipotong gaji tgl 2026-10-08
>       with pytest.raises(HTTPException) as exc_cut:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:481: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-EMP' (Aset) normal balance DEBIT, tapi diisi KREDIT.
___ test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked ___

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDC43890>

    def test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
        c = clean_db
        # Saldo 0 -> potong Rp 250.000 ditolak 400
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:526: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-EMP' (Aset) normal balance DEBIT, tapi diisi KREDIT.
__________ test_gaji_mingguan_promote_draft_exceeds_balance_blocked ___________

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BD33C7AD0>

    def test_gaji_mingguan_promote_draft_exceeds_balance_blocked(clean_db):
        c = clean_db
        _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")
    
        draft_res = GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Draft", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
        )
        c.raw_conn().commit()
        kode = draft_res["kode"]
        assert kode.startswith("DFT-GJM-")
    
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:557: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-EMP' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_______________ test_gaji_mingguan_multiline_and_cutoff_blocked _______________

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDD17F50>

    def test_gaji_mingguan_multiline_and_cutoff_blocked(clean_db):
        c = clean_db
        _disburse_kasbon(c, tanggal="2026-10-15", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")
    
        # Cut-off: kasbon tgl 2026-10-15 tidak boleh dipotong tgl 2026-10-08
>       with pytest.raises(HTTPException) as exc_cut:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:573: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-EMP' (Aset) normal balance DEBIT, tapi diisi KREDIT.
______ test_void_restores_kasbon_balance_without_rev_bias_across_modules ______

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDC4EED0>

    def test_void_restores_kasbon_balance_without_rev_bias_across_modules(clean_db):
        c = clean_db
        _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")
    
        # 1. Potong seluruh Rp 200.000 pada upah 2026-10-08
        uph1 = UpahService.post_upah(
            c, _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("200000"))]), actor="tester"
        )
        c.raw_conn().commit()
        assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0
    
        # 2. Void upah -> terbentuk jurnal REV-*, saldo kasbon kembali tepat 200.000 (bukan 400.000)
        UpahService.del_upah(c, uph1["id"], actor="tester")
        c.raw_conn().commit()
        rev_count = c.execute(
            "SELECT COUNT(*) AS n FROM journal_header WHERE reversal_of_kode=?", (uph1["id"],)
        ).fetchone()["n"]
        assert rev_count == 1
        assert _get_kasbon_fungible_balance_sen(c, "X-KSB-TK", None, "WKR-001", 10000, as_of_date="2026-10-10") == to_sen(Decimal("200000"))
    
        # 3. Tidak boleh memotong 250.000 meski ada REV-* (uji anti bias REV-*!)
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:630: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-TK' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-UPH-01' (Beban) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA 'X-HUT-TK' (Kewajiban) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-TK' (Aset) normal balance DEBIT, tapi diisi KREDIT.
__ test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated __

clean_db = <core.db_adapter._SQLiteAdapter object at 0x0000018BEDC4EAB0>

    def test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated(clean_db):
        c = clean_db
        # Cabang 20000 punya kasbon EMP-001 Rp 300.000, cabang 10000 saldo 0 -> cabang 10000 wajib ditolak
        c.execute("UPDATE settings SET value='20000' WHERE key='current_branch_id'")
        c.raw_conn().commit()
        _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("300000"), employee_kode="EMP-001")
    
        c.execute("UPDATE settings SET value='10000' WHERE key='current_branch_id'")
        c.raw_conn().commit()
>       with pytest.raises(HTTPException) as exc_br:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b2_payroll_kasbon_guard.py:654: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-KAS-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KSB-EMP' (Aset) normal balance DEBIT, tapi diisi KREDIT.
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 57 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 57 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_direct_post_exceeds_zero_and_partial_balance_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_multiline_same_worker_aggregation_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_cutoff_future_kasbon_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_promote_draft_exceeds_balance_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_multiline_and_cutoff_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_promote_draft_exceeds_balance_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_multiline_and_cutoff_blocked
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_void_restores_kasbon_balance_without_rev_bias_across_modules
FAILED tests/test_wave2b2_payroll_kasbon_guard.py::test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated
================= 12 failed, 3 passed, 114 warnings in 17.06s =================
```

### B. Foto Sesudah (`py -m pytest tests/test_wave2b2_payroll_kasbon_guard.py -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 15 items

tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [  6%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked PASSED [ 13%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_multiline_same_worker_aggregation_blocked PASSED [ 20%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_cutoff_future_kasbon_blocked PASSED [ 26%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_upah_valid_deduction_and_preview_warning PASSED [ 33%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 40%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_promote_draft_exceeds_balance_blocked PASSED [ 46%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_multiline_and_cutoff_blocked PASSED [ 53%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_valid_deduction_and_preview_warning PASSED [ 60%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked PASSED [ 66%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_promote_draft_exceeds_balance_blocked PASSED [ 73%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_multiline_and_cutoff_blocked PASSED [ 80%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_gaji_mingguan_valid_deduction_posts_balanced PASSED [ 86%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_void_restores_kasbon_balance_without_rev_bias_across_modules PASSED [ 93%]
tests/test_wave2b2_payroll_kasbon_guard.py::test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 57 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 57 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 15 passed, 114 warnings in 20.78s ======================
```
