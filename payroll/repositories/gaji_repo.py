from payroll.utils.response_helpers import row, rows
from core.settings import get_current_branch_id

class GajiRepository:
    @staticmethod
    def get_headers(c, limit=24):
        branch_id = get_current_branch_id(c)
        return rows(c.execute(
            "SELECT * FROM gaji_header WHERE status != 'Void' AND branch_id=? ORDER BY periode DESC LIMIT ?", (branch_id, limit)
        ).fetchall())

    @staticmethod
    def get_lines(c, header_kode):
        branch_id = get_current_branch_id(c)
        return rows(c.execute(
            "SELECT gl.*,e.nama AS employee_nama,e.jabatan,e.divisi,e.npwp,e.no_ktp,"
            "e.tunj_makan_standar,e.tunj_transport_standar FROM gaji_lines gl "
            "JOIN gaji_header gh ON gh.kode=gl.header_kode "
            "JOIN employees e ON e.kode=gl.employee_kode "
            "WHERE gl.header_kode=? AND gh.branch_id=? AND gl.branch_id=? ORDER BY e.nama",
            (header_kode, branch_id, branch_id)
        ).fetchall())

    @staticmethod
    def create_header(c, b, no_dokumen=None):
        doc_no = no_dokumen if no_dokumen else b.no_dokumen
        branch_id = getattr(b, 'branch_id', None)
        if branch_id is None:
            branch_id = get_current_branch_id(c)
        c.execute(
            "INSERT INTO gaji_header(kode,periode,tanggal,keterangan,branch_id) VALUES(?,?,?,?,?)",
            (doc_no, b.periode, b.tanggal, b.keterangan, branch_id)
        )
        return doc_no

    @staticmethod
    def create_line(c, header_kode, id_seq, l, comps):
        branch_id = get_current_branch_id(c)
        c.execute(
            "INSERT INTO gaji_lines(header_kode,id,employee_kode,gaji_pokok,tunj_jabatan,tunj_makan,"
            "tunj_transport,lembur,tunj_lain,tunj_lain_ket,pot_bpjs_kes,pot_bpjs_tk,pot_pph21,"
            "pot_kasbon,pot_lain,pot_lain_ket,hari_kerja,lembur_jam,hari_kerja_aktual,"
            "pot_bpjs_tk_jht,pot_bpjs_tk_jp,pot_bpjs_kes_er,pot_bpjs_tk_er,pot_bpjs_tk_jht_er,"
            "pot_bpjs_tk_jp_er,pot_bpjs_tk_jkk_er,pot_bpjs_tk_jkm_er,branch_id) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (header_kode, id_seq, l.employee_kode, comps['gp'], comps['tj'], comps['tm'], comps['tt'], 
             comps['lembur'], comps['tlain'], l.tunj_lain_ket, comps['p_bkes'], comps['p_btk'], 
             comps['p_pph'], comps['p_ksb'], comps['p_lain'], l.pot_lain_ket, l.hari_kerja,
             l.lembur_jam, l.hari_kerja, comps['p_btk_jht'], comps['p_btk_jp'],
             comps['p_bkes_er'], comps['p_btk_er'], comps['p_btk_jht_er'], comps['p_btk_jp_er'],
             comps['p_btk_jkk_er'], comps['p_btk_jkm_er'], branch_id)
        )

    @staticmethod
    def void_header(c, header_kode):
        branch_id = get_current_branch_id(c)
        c.execute("UPDATE gaji_header SET status='Void' WHERE kode=? AND branch_id=?", (header_kode, branch_id))

    @staticmethod
    def get_header_by_kode(c, header_kode):
        branch_id = get_current_branch_id(c)
        return row(c.execute("SELECT * FROM gaji_header WHERE kode=? AND branch_id=?", (header_kode, branch_id)).fetchone())
