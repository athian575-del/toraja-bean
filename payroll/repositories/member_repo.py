from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
from payroll.utils.response_helpers import row, rows
from datetime import datetime

class MemberRepository:
    @staticmethod
    def get_all(c, group_kode=None):
        # [OVERRIDE FROZEN SECTION — RATIFIED 2026-09-09, LABOR-GROUPS AUDIT R2]
        # Tambah `w.nama as worker_nama`: kontrak API eksplisit untuk UI
        # (Bug #3 audit R1). Normalisasi di payroll.js tetap ada sebagai
        # jaring pengaman dan tidak diubah.
        q, p = """SELECT m.*, g.nama as group_nama, w.keahlian, w.nama as worker_nama 
                  FROM labor_members m 
                  JOIN labor_groups g ON g.id=m.group_id
                  LEFT JOIN workers w ON w.kode=m.worker_kode
                  WHERE m.is_active = 1""", []
        if group_kode: q += " AND g.kode=?"; p = [group_kode]
        q += " ORDER BY g.kode,m.jabatan,m.nama"
        return rows(c.execute(q, p).fetchall())

    @staticmethod
    def create(c, b, worker_data=None):
        from core.settings import get_current_branch_id
        nama = worker_data['nama'] if worker_data else b.nama
        branch_id = get_current_branch_id(c)
        c.execute(
            "INSERT INTO labor_members(group_id,worker_kode,nama,jabatan,branch_id) VALUES(?,?,?,?,?)",
            (b.group_id, b.worker_kode, nama, b.jabatan, branch_id)
        )

    @staticmethod
    def update(c, member_id, b):
        now = get_current_time_str()
        c.execute(
            "UPDATE labor_members SET group_id=?,nama=?,jabatan=?,is_active=?,updated_at=? WHERE id=?",
            (b.group_id, b.nama, b.jabatan, b.is_active, now, member_id)
        )

    @staticmethod
    def update_foto(c, member_id, foto_path):
        # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-08 / labor_members.foto_ktp)]
        # Skema DBV-87 tidak memiliki kolom `foto_ktp` pada tabel `labor_members`.
        # Dilarang menulis ke kolom DDL yang tidak ada; fail-closed jujur HTTP 501 hingga keputusan DBV-88.
        from fastapi import HTTPException
        raise HTTPException(
            status_code=501,
            detail=(
                "Fitur foto KTP anggota grup belum tersedia pada skema DBV-87 "
                "(menunggu update DDL DBV-88); gunakan foto KTP pada Master Pekerja."
            ),
        )

    @staticmethod
    def deactivate(c, group_id, worker_kode):
        c.execute("UPDATE labor_members SET is_active=0, updated_at=CURRENT_TIMESTAMP WHERE group_id=? AND worker_kode=?", (group_id, worker_kode))

    @staticmethod
    def set_mandor(c, group_id, worker_kode):
        c.execute("UPDATE labor_groups SET mandor_worker_kode=? WHERE id=?", (worker_kode, group_id))
        c.execute("UPDATE labor_members SET jabatan='Tukang' WHERE group_id=? AND worker_kode!=? AND is_active=1", (group_id, worker_kode))
