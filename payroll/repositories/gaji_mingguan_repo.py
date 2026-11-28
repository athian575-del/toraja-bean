from payroll.utils.response_helpers import row, rows
from core.settings import get_current_branch_id

class GajiMingguanRepository:
    @staticmethod
    def get_headers(c, limit=24):
        branch_id = get_current_branch_id(c)
        return rows(c.execute(
            "SELECT *, kode as no_dokumen FROM gaji_mingguan_header WHERE status != 'Void' AND branch_id=? ORDER BY tanggal DESC, created_at DESC, kode DESC LIMIT ?",
            (branch_id, limit)
        ).fetchall())

    @staticmethod
    def get_lines(c, header_kode):
        branch_id = get_current_branch_id(c)
        return rows(c.execute(
            "SELECT gml.*, e.nama AS employee_nama, e.jabatan, e.divisi FROM gaji_mingguan_lines gml "
            "JOIN gaji_mingguan_header gmh ON gmh.kode=gml.header_kode "
            "JOIN employees e ON e.kode=gml.employee_kode "
            "WHERE gml.header_kode=? AND gmh.branch_id=? AND gml.branch_id=? ORDER BY e.nama",
            (header_kode, branch_id, branch_id)
        ).fetchall())

    @staticmethod
    def create_header(c, b, kode=None, actor: str = 'system'):
        doc_no = kode if kode else getattr(b, 'no_dokumen', getattr(b, 'kode', ''))
        branch_id = get_current_branch_id(c)
        c.execute(
            "INSERT INTO gaji_mingguan_header(kode,minggu_ke,tgl_mulai,tgl_akhir,tanggal,keterangan,created_by,branch_id) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (doc_no, b.minggu_ke, b.tgl_mulai, b.tgl_akhir, b.tanggal, b.keterangan, actor, branch_id)
        )
        return doc_no

    @staticmethod
    def create_line(c, header_kode, line_id, l, comps):
        branch_id = get_current_branch_id(c)
        c.execute(
            "INSERT INTO gaji_mingguan_lines(header_kode,id,employee_kode,hari_masuk,insentif_harian,"
            "total_insentif,bbm_parkir,lembur_jam,lembur_rate,total_lembur,pot_kasbon,pot_lain,pot_lain_ket,branch_id) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (header_kode, line_id, l.employee_kode, l.hari_masuk, comps['rate_insentif_sen'], comps['t_insentif_sen'],
             comps['bbm_parkir_sen'], l.lembur_jam, comps['rate_lembur_sen'], comps['t_lembur_sen'],
             comps['p_ksb'], comps['p_lain'], l.pot_lain_ket, branch_id)
        )

    @staticmethod
    def void_header(c, kode):
        branch_id = get_current_branch_id(c)
        c.execute("UPDATE gaji_mingguan_header SET status='Void' WHERE kode=? AND branch_id=?", (kode, branch_id))

    @staticmethod
    def get_header_by_kode(c, kode):
        branch_id = get_current_branch_id(c)
        return row(c.execute("SELECT * FROM gaji_mingguan_header WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())

    @staticmethod
    def get_consolidatable_headers(c):
        """Mengambil daftar slip gaji mingguan Posted yang belum dikonsolidasi aktif ke gaji bulanan."""
        branch_id = get_current_branch_id(c)
        return rows(c.execute(
            """
            SELECT gmh.kode AS no_dokumen, gmh.*
            FROM gaji_mingguan_header gmh
            WHERE gmh.status = 'Posted'
              AND gmh.branch_id = :branch_id
              AND NOT EXISTS (
                  SELECT 1 FROM payroll_consolidation_events pce
                  WHERE pce.weekly_source_kode = gmh.kode
                    AND pce.is_void = 0
              )
            ORDER BY gmh.tanggal DESC, gmh.kode DESC
            """,
            {"branch_id": branch_id},
        ).fetchall())

    # [OVERRIDE FROZEN FUNCTION: get_bruto_by_employee_for_headers]
    @staticmethod
    def get_bruto_by_employee_for_headers(c, header_kodes):
        if not header_kodes: return {}
        branch_id = get_current_branch_id(c)
        placeholders = ",".join("?" * len(header_kodes))
        q = f"""
            SELECT gml.employee_kode, 
                   SUM(gml.total_insentif + gml.bbm_parkir + gml.total_lembur) as total_bruto
            FROM gaji_mingguan_lines gml
            JOIN gaji_mingguan_header gmh ON gmh.kode = gml.header_kode
            WHERE gml.header_kode IN ({placeholders})
              AND gmh.status = 'Posted'
              AND gmh.branch_id = ?
              AND gml.branch_id = ?
            GROUP BY gml.employee_kode
        """
        result = c.execute(q, list(header_kodes) + [branch_id, branch_id]).fetchall()
        return {r["employee_kode"]: r["total_bruto"] for r in result}
