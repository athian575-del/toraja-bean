# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
import logging
from payroll.utils.response_helpers import row, rows
from core.numbering import generate_kode, validate_kode_format
from fastapi import HTTPException


_log = logging.getLogger(__name__)

class GroupRepository:
    @staticmethod
    def get_all(c):
        return rows(c.execute(
            """
            SELECT lg.*, w.nama as mandor_nama, w.kode as mandor_worker_kode,
                   COUNT(lm.id) as jumlah_anggota
            FROM labor_groups lg
            LEFT JOIN workers w ON w.kode=lg.mandor_worker_kode
            LEFT JOIN labor_members lm ON lm.group_id = lg.id AND lm.is_active = 1
            WHERE lg.is_active=1
            GROUP BY lg.id
            ORDER BY lg.kode
            """
        ).fetchall())

    @staticmethod
    def get_id_by_kode(c, kode):
        row = c.execute("SELECT id FROM labor_groups WHERE kode=?", (kode,)).fetchone()
        if not row:
            raise HTTPException(404, f"Group {kode} not found")
        return row['id']

    @staticmethod
    def create(c, b):
        from core.settings import get_current_branch_id
        # [REFACTOR] Removed inline defaulting, relying on Pydantic
        kode = b.kode if b.kode else generate_kode(c, 'labor_group', b.nama)
        if b.kode and not validate_kode_format(c, 'labor_group', b.kode):
            raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan.")
        branch_id = get_current_branch_id(c)
        # [OVERRIDE FROZEN SECTION — RATIFIED 2026-09-09, LABOR-GROUPS AUDIT R2]
        # is_active kini ditulis eksplisit (defensive, tidak bergantung pada
        # DEFAULT DDL) — Sunken Flaw #25 zombie sentinel coverage.
        try:
            gid = c.execute(
                "INSERT INTO labor_groups(kode,nama,keterangan,mandor_worker_kode,is_active,branch_id) "
                "VALUES(?,?,?,?,1,?) RETURNING id",
                (kode, b.nama, b.keterangan, b.mandor_worker_kode, branch_id)
            ).scalar()
            return gid, kode
        except c.integrity_error() as e:
            # [OVERRIDE FROZEN SECTION — RATIFIED 2026-09-09, LABOR-GROUPS AUDIT R2]
            # Bedakan UNIQUE(kode) vs FK violation agar pesan error tidak
            # menyesatkan (Sunken Flaw #6: no silent/misleading mutation).
            _msg = str(e).lower()
            if 'unique' in _msg:
                raise HTTPException(400, f"Kode grup '{kode}' sudah ada")
            if 'foreign key' in _msg:
                raise HTTPException(
                    400,
                    f"Mandor dengan kode '{b.mandor_worker_kode}' tidak ditemukan di data pekerja.",
                )
            raise HTTPException(400, f"Gagal menyimpan grup: constraint database dilanggar ({e})")
        except Exception as e:
            _log.error(f"Unhandled exception saat insert labor_group kode={kode}", exc_info=True)
            raise HTTPException(500, f"Gagal menyimpan data grup: {e}")

    @staticmethod
    def update(c, kode, b):
        c.execute(
            "UPDATE labor_groups SET nama=?,keterangan=?,mandor_worker_kode=?,updated_at=CURRENT_TIMESTAMP WHERE kode=?",
            (b.nama, b.keterangan, b.mandor_worker_kode, kode)
        )

    @staticmethod
    def deactivate(c, kode):
        c.execute("UPDATE labor_groups SET is_active=0, updated_at=CURRENT_TIMESTAMP WHERE kode=?", (kode,))
