from payroll.utils.response_helpers import row, rows
from core.settings import get_current_branch_id

class UpahRepository:
    @staticmethod
    def get_headers(c, group_id=None, cost_center=None, from_date=None, to_date=None, limit=50):
        branch_id = get_current_branch_id(c)
        q = ("SELECT uh.*,lg.nama as group_nama,lg.kode as group_kode FROM upah_header uh "
             "JOIN labor_groups lg ON lg.id=uh.group_id WHERE uh.status != 'Void' AND uh.branch_id=?")
        p = [branch_id]
        if group_id:    q += " AND uh.group_id=?";    p.append(group_id)
        if cost_center: q += " AND uh.cost_center=?"; p.append(cost_center)
        if from_date:   q += " AND uh.tanggal>=?";    p.append(from_date)
        if to_date:     q += " AND uh.tanggal<=?";    p.append(to_date)
        q += " ORDER BY uh.tanggal DESC LIMIT ?"; p.append(limit)
        return rows(c.execute(q, p).fetchall())

    @staticmethod
    def get_lines(c, header_kode):
        branch_id = get_current_branch_id(c)
        return rows(c.execute(
            "SELECT ul.*,lm.nama,lm.jabatan,lm.worker_kode,w.no_ktp,w.npwp,w.keahlian,"
            "w.uang_makan_harian FROM upah_lines ul "
            "JOIN upah_header uh ON uh.kode=ul.header_kode "
            "JOIN labor_members lm ON lm.id=ul.member_id LEFT JOIN workers w ON w.kode=lm.worker_kode "
            "WHERE ul.header_kode=? AND uh.branch_id=? AND ul.branch_id=? "
            "ORDER BY (CASE WHEN lm.jabatan='Mandor' THEN 1 ELSE 0 END) DESC,lm.jabatan,lm.nama",
            (header_kode, branch_id, branch_id)
        ).fetchall())

    @staticmethod
    def get_biaya_lapangan(c, header_kode):
        branch_id = get_current_branch_id(c)
        return rows(c.execute(
            "SELECT ubl.* FROM upah_biaya_lapangan ubl "
            "JOIN upah_header uh ON uh.kode=ubl.header_kode "
            "WHERE ubl.header_kode=? AND uh.branch_id=?",
            (header_kode, branch_id)
        ).fetchall())

    @staticmethod
    def create_header(c, b):
        # [REFACTOR] Menghapus kode cacing (inline patching). Pydantic sudah 100% matang.
        branch_id = get_current_branch_id(c)
        c.execute(
            "INSERT INTO upah_header(kode,tanggal,cost_center,group_id,tipe_upah,tgl_mulai,tgl_akhir,keterangan,branch_id) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (b.no_dokumen, b.tanggal, b.cost_center, b.group_id, b.tipe_upah, b.tgl_mulai, b.tgl_akhir, b.keterangan, branch_id)
        )
        return b.no_dokumen

    @staticmethod
    def create_biaya_lapangan(c, header_kode, id_seq, bl, nominal_sen):
        c.execute(
            "INSERT INTO upah_biaya_lapangan(header_kode,id,kategori,nominal,coa_kode,keterangan) VALUES(?,?,?,?,?,?)",
            (header_kode, id_seq, bl.kategori, nominal_sen, bl.coa_kode, bl.keterangan)
        )

    @staticmethod
    def create_line(c, header_kode, id_seq, l, components):
        branch_id = get_current_branch_id(c)
        c.execute(
            "INSERT INTO upah_lines(header_kode,id,member_id,worker_kode,hari_kerja,hari_kerja_aktual,"
            "upah_harian_default,upah_pokok,lembur_jam,upah_lembur_default,lembur,"
            "uang_makan,uang_transport,uang_lain,uang_lain_ket,pot_kasbon,pot_lain,pot_lain_ket,"
            "pot_bpjs_kes,pot_bpjs_tk,pot_pph21,pot_bpjs_tk_jht,pot_bpjs_tk_jp,branch_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (header_kode, id_seq, l.member_id,
             components.get("worker_kode") or getattr(l, "worker_kode", None) or (c.execute("SELECT worker_kode FROM labor_members WHERE id = :id", {"id": l.member_id}).fetchone() or {}).get("worker_kode"),
             l.hari_kerja, l.hari_kerja,
             components['u_harian_def_sen'], components['u_pokok_sen'], l.lembur_jam, 
             components['u_lembur_def_sen'], components['u_lembur_sen'], components['u_makan_sen'], 
             components['u_trans_sen'], components['u_lain_sen'], l.uang_lain_ket, 
             components['p_ksb_sen'], components['p_lain_sen'], l.pot_lain_ket,
             components['pot_bpjs_kes_sen'], components['pot_bpjs_tk_sen'], components['pot_pph21_sen'],
             components['pot_bpjs_tk_jht_sen'], components['pot_bpjs_tk_jp_sen'], branch_id)
        )

    @staticmethod
    def void_header(c, header_kode):
        branch_id = get_current_branch_id(c)
        c.execute("UPDATE upah_header SET status='Void' WHERE kode=? AND branch_id=?", (header_kode, branch_id))

    @staticmethod
    def get_header_by_kode(c, header_kode):
        branch_id = get_current_branch_id(c)
        return row(c.execute("SELECT * FROM upah_header WHERE kode=? AND branch_id=?", (header_kode, branch_id)).fetchone())
