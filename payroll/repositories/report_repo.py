from payroll.utils.response_helpers import row, rows
from core.settings import get_current_branch_id, require_setting

class ReportRepository:
    @staticmethod
    def upah_per_grup(c, from_date, to_date, cost_center=None, group_id=None):
        branch_id = get_current_branch_id(c)
        q  = ("SELECT lg.kode, lg.nama as group_nama, SUM(ul.upah_pokok) as upah_pokok, "
              "SUM(ul.lembur) as lembur, SUM(ul.uang_makan) as uang_makan, "
              "SUM(ul.uang_transport) as uang_transport, SUM(ul.uang_lain) as uang_lain, "
              "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)) as total_bruto, "
              "SUM(COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)) as total_potongan, "
              "SUM(COALESCE(ul.pph21_refund_sen,0)) as total_refund, "
              "SUM(COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)-COALESCE(ul.pph21_refund_sen,0)) as pengurang_netto, "
              "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)-COALESCE(ul.pot_kasbon,0)-COALESCE(ul.pot_lain,0)-COALESCE(ul.pot_bpjs_kes,0)-COALESCE(ul.pot_bpjs_tk,0)-COALESCE(ul.pot_pph21,0)+COALESCE(ul.pph21_refund_sen,0)) as total_netto, "
              "COUNT(DISTINCT uh.kode) as jml_bayar, COUNT(DISTINCT ul.member_id) as jml_orang "
              "FROM upah_lines ul JOIN upah_header uh ON uh.kode=ul.header_kode AND uh.branch_id=ul.branch_id "
              "JOIN labor_groups lg ON lg.id=uh.group_id AND lg.branch_id=uh.branch_id "
              "WHERE uh.tanggal BETWEEN ? AND ? AND UPPER(uh.status)='POSTED' "
              "AND uh.branch_id=? AND ul.branch_id=?")
        ps = [from_date, to_date, branch_id, branch_id]
        if cost_center: q += " AND uh.cost_center=?"; ps.append(cost_center)
        if group_id:    q += " AND uh.group_id=?";    ps.append(group_id)
        q += " GROUP BY lg.id,lg.kode,lg.nama ORDER BY lg.kode"
        return rows(c.execute(q, ps).fetchall())

    @staticmethod
    def upah_detail(c, from_date, to_date, cost_center=None, group_id=None):
        branch_id = get_current_branch_id(c)
        q  = ("SELECT lg.kode as group_kode, lg.nama as group_nama, lm.nama, lm.jabatan, "
              "COALESCE(w.no_ktp,'') as no_ktp, COALESCE(w.npwp,'') as npwp, SUM(ul.upah_pokok) as upah_pokok, SUM(ul.lembur) as lembur, "
              "SUM(ul.uang_makan) as uang_makan, SUM(ul.uang_transport) as uang_transport, "
              "SUM(ul.uang_lain) as uang_lain, "
              "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)) as total_bruto, "
              "SUM(COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)) as total_potongan, "
              "SUM(COALESCE(ul.pph21_refund_sen,0)) as total_refund, "
              "SUM(COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)-COALESCE(ul.pph21_refund_sen,0)) as pengurang_netto, "
              "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)-COALESCE(ul.pot_kasbon,0)-COALESCE(ul.pot_lain,0)-COALESCE(ul.pot_bpjs_kes,0)-COALESCE(ul.pot_bpjs_tk,0)-COALESCE(ul.pot_pph21,0)+COALESCE(ul.pph21_refund_sen,0)) as total_netto "
              "FROM upah_lines ul JOIN upah_header uh ON uh.kode=ul.header_kode AND uh.branch_id=ul.branch_id "
              "JOIN labor_members lm ON lm.id=ul.member_id AND lm.branch_id=ul.branch_id "
              "LEFT JOIN workers w ON w.kode=lm.worker_kode AND w.branch_id=lm.branch_id "
              "JOIN labor_groups lg ON lg.id=uh.group_id AND lg.branch_id=uh.branch_id "
              "WHERE uh.tanggal BETWEEN ? AND ? AND UPPER(uh.status)='POSTED' "
              "AND uh.branch_id=? AND ul.branch_id=?")
        ps = [from_date, to_date, branch_id, branch_id]
        if cost_center: q += " AND uh.cost_center=?"; ps.append(cost_center)
        if group_id:    q += " AND uh.group_id=?";    ps.append(group_id)
        q += " GROUP BY lm.id,lm.nama,lm.jabatan,w.no_ktp,w.npwp,lg.id,lg.kode,lg.nama ORDER BY lg.kode,lm.jabatan,lm.nama,lm.id"
        return rows(c.execute(q, ps).fetchall())

    @staticmethod
    def upah_per_proyek(c, from_date, to_date, cost_center=None, group_id=None, detail=False):
        branch_id = get_current_branch_id(c)
        if detail:
            q = ("SELECT uh.cost_center, lg.kode as group_kode, lg.nama as group_nama, "
                 "lm.nama, lm.jabatan, COALESCE(w.no_ktp,'') as no_ktp, "
                 "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)) as total_bruto, "
                 "SUM(COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)) as total_potongan, "
                 "SUM(COALESCE(ul.pph21_refund_sen,0)) as total_refund, "
                 "SUM(COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)-COALESCE(ul.pph21_refund_sen,0)) as pengurang_netto, "
                 "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)-COALESCE(ul.pot_kasbon,0)-COALESCE(ul.pot_lain,0)-COALESCE(ul.pot_bpjs_kes,0)-COALESCE(ul.pot_bpjs_tk,0)-COALESCE(ul.pot_pph21,0)+COALESCE(ul.pph21_refund_sen,0)) as total_netto "
                 "FROM upah_lines ul JOIN upah_header uh ON uh.kode=ul.header_kode AND uh.branch_id=ul.branch_id "
                 "JOIN labor_members lm ON lm.id=ul.member_id AND lm.branch_id=ul.branch_id "
                 "LEFT JOIN workers w ON w.kode=lm.worker_kode AND w.branch_id=lm.branch_id "
                 "JOIN labor_groups lg ON lg.id=uh.group_id AND lg.branch_id=uh.branch_id "
                 "WHERE uh.tanggal BETWEEN ? AND ? AND UPPER(uh.status)='POSTED' "
                 "AND uh.branch_id=? AND ul.branch_id=?")
        else:
            q = ("SELECT uh.cost_center, lg.kode as group_kode, lg.nama as group_nama, "
                 "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)) as total_bruto, "
                 "SUM(COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)) as total_potongan, "
                 "SUM(COALESCE(ul.pph21_refund_sen,0)) as total_refund, "
                 "SUM(COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)-COALESCE(ul.pph21_refund_sen,0)) as pengurang_netto, "
                 "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)-COALESCE(ul.pot_kasbon,0)-COALESCE(ul.pot_lain,0)-COALESCE(ul.pot_bpjs_kes,0)-COALESCE(ul.pot_bpjs_tk,0)-COALESCE(ul.pot_pph21,0)+COALESCE(ul.pph21_refund_sen,0)) as total_netto, "
                 "COUNT(DISTINCT ul.member_id) as jml_orang "
                 "FROM upah_lines ul JOIN upah_header uh ON uh.kode=ul.header_kode AND uh.branch_id=ul.branch_id "
                 "JOIN labor_groups lg ON lg.id=uh.group_id AND lg.branch_id=uh.branch_id "
                 "WHERE uh.tanggal BETWEEN ? AND ? AND UPPER(uh.status)='POSTED' "
                 "AND uh.branch_id=? AND ul.branch_id=?")
        ps = [from_date, to_date, branch_id, branch_id]
        if cost_center: q += " AND uh.cost_center=?"; ps.append(cost_center)
        if group_id:    q += " AND uh.group_id=?";    ps.append(group_id)
        group_by = "uh.cost_center,lm.id,lm.nama,lm.jabatan,w.no_ktp,lg.id,lg.kode,lg.nama" if detail else "uh.cost_center,lg.id,lg.kode,lg.nama"
        order_by = "uh.cost_center,lg.kode" + (",lm.jabatan,lm.nama" if detail else "")
        q += f" GROUP BY {group_by} ORDER BY {order_by}"
        return rows(c.execute(q, ps).fetchall())

    @staticmethod
    def get_histori_member(c, member_id, from_date=None, to_date=None):
        branch_id = get_current_branch_id(c)
        q  = ("SELECT uh.tanggal, uh.kode as no_dokumen, uh.cost_center, uh.tgl_mulai, uh.tgl_akhir, "
              "ul.upah_pokok, ul.lembur, ul.uang_makan, ul.uang_transport, ul.uang_lain, "
              "ul.pot_kasbon, ul.pot_lain, ul.pot_bpjs_kes, ul.pot_bpjs_tk, ul.pot_pph21, ul.pph21_refund_sen, "
              "COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0) as total_bruto, "
              "COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0) as total_potongan, "
              "COALESCE(ul.pph21_refund_sen,0) as total_refund, "
              "COALESCE(ul.pot_kasbon,0)+COALESCE(ul.pot_lain,0)+COALESCE(ul.pot_bpjs_kes,0)+COALESCE(ul.pot_bpjs_tk,0)+COALESCE(ul.pot_pph21,0)-COALESCE(ul.pph21_refund_sen,0) as pengurang_netto, "
              "COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)-COALESCE(ul.pot_kasbon,0)-COALESCE(ul.pot_lain,0)-COALESCE(ul.pot_bpjs_kes,0)-COALESCE(ul.pot_bpjs_tk,0)-COALESCE(ul.pot_pph21,0)+COALESCE(ul.pph21_refund_sen,0) as netto "
              "FROM upah_lines ul JOIN upah_header uh ON uh.kode=ul.header_kode AND uh.branch_id=ul.branch_id "
              "WHERE ul.member_id=? AND UPPER(uh.status)='POSTED' AND uh.branch_id=? AND ul.branch_id=?")
        ps = [member_id, branch_id, branch_id]
        if from_date: q += " AND uh.tanggal>=?"; ps.append(from_date)
        if to_date:   q += " AND uh.tanggal<=?"; ps.append(to_date)
        q += " ORDER BY uh.tanggal,uh.kode"
        return rows(c.execute(q, ps).fetchall())

    @staticmethod
    def get_histori_employee(c, employee_kode, from_date=None, to_date=None):
        branch_id = get_current_branch_id(c)
        q = """
        SELECT * FROM (
            SELECT 
                gh.periode, 
                gh.tanggal, 
                gh.kode as no_dokumen, 
                (COALESCE(gl.gaji_pokok,0)+COALESCE(gl.tunj_jabatan,0)+COALESCE(gl.tunj_makan,0)+COALESCE(gl.tunj_transport,0)+COALESCE(gl.lembur,0)+COALESCE(gl.tunj_lain,0)) as total_bruto, 
                (COALESCE(gl.pot_bpjs_kes,0)+COALESCE(gl.pot_bpjs_tk,0)+COALESCE(gl.pot_pph21,0)+COALESCE(gl.pot_kasbon,0)+COALESCE(gl.pot_lain,0)) as total_potongan, 
                COALESCE(gl.pph21_refund_sen,0) as total_refund,
                (COALESCE(gl.pot_bpjs_kes,0)+COALESCE(gl.pot_bpjs_tk,0)+COALESCE(gl.pot_pph21,0)+COALESCE(gl.pot_kasbon,0)+COALESCE(gl.pot_lain,0)-COALESCE(gl.pph21_refund_sen,0)) as pengurang_netto,
                (COALESCE(gl.gaji_pokok,0)+COALESCE(gl.tunj_jabatan,0)+COALESCE(gl.tunj_makan,0)+COALESCE(gl.tunj_transport,0)+COALESCE(gl.lembur,0)+COALESCE(gl.tunj_lain,0)
                 -COALESCE(gl.pot_bpjs_kes,0)-COALESCE(gl.pot_bpjs_tk,0)-COALESCE(gl.pot_pph21,0)-COALESCE(gl.pot_kasbon,0)-COALESCE(gl.pot_lain,0)+COALESCE(gl.pph21_refund_sen,0)) as netto
            FROM gaji_lines gl 
            JOIN gaji_header gh ON gh.kode=gl.header_kode AND gh.branch_id=gl.branch_id
            WHERE gl.employee_kode=? AND UPPER(gh.status)='POSTED'
              AND gh.branch_id=? AND gl.branch_id=?
            
            UNION ALL
            
            SELECT 
                gmh.minggu_ke as periode, 
                gmh.tanggal, 
                gmh.kode as no_dokumen, 
                (COALESCE(gml.total_insentif,0)+COALESCE(gml.bbm_parkir,0)+COALESCE(gml.total_lembur,0)) as total_bruto,
                (COALESCE(gml.pot_kasbon,0)+COALESCE(gml.pot_lain,0)) as total_potongan,
                0 as total_refund,
                (COALESCE(gml.pot_kasbon,0)+COALESCE(gml.pot_lain,0)) as pengurang_netto,
                (COALESCE(gml.total_insentif,0)+COALESCE(gml.bbm_parkir,0)+COALESCE(gml.total_lembur,0)-COALESCE(gml.pot_kasbon,0)-COALESCE(gml.pot_lain,0)) as netto
            FROM gaji_mingguan_lines gml
            JOIN gaji_mingguan_header gmh ON gmh.kode=gml.header_kode AND gmh.branch_id=gml.branch_id
            WHERE gml.employee_kode=? AND UPPER(gmh.status)='POSTED'
              AND gmh.branch_id=? AND gml.branch_id=?
        )
        WHERE 1=1
        """
        ps = [employee_kode, branch_id, branch_id, employee_kode, branch_id, branch_id]
        if from_date: 
            q += " AND tanggal>=?"
            ps.append(from_date)
        if to_date:   
            q += " AND tanggal<=?"
            ps.append(to_date)
            
        q += " ORDER BY tanggal,no_dokumen"
        return rows(c.execute(q, ps).fetchall())

    @staticmethod
    def kasbon_outstanding(c, as_of_date=None):
        """Saldo kasbon fungible per orang dan cabang, bukan per dokumen."""
        branch_id = get_current_branch_id(c)
        type_rows = rows(c.execute(
            "SELECT kode, label, settings_key_kasbon FROM personnel_types "
            "WHERE kode IN ('KARYAWAN', 'TUKANG')"
        ).fetchall())
        type_config = {r["kode"]: r for r in type_rows}

        result = []
        person_sources = (
            ("KARYAWAN", "E", "employee_kode", "employees"),
            ("TUKANG", "M", "worker_kode", "workers"),
        )
        for tipe, prefix, person_column, person_table in person_sources:
            config = type_config.get(tipe)
            if not config or not str(config.get("settings_key_kasbon") or "").strip():
                raise ValueError(f"Mapping akun kasbon untuk tipe {tipe} tidak tersedia")
            akun_kasbon = require_setting(
                c,
                config["settings_key_kasbon"],
                config.get("label") or tipe,
            )
            date_filter = ""
            params = [tipe, prefix, akun_kasbon, branch_id, branch_id]
            if as_of_date:
                date_filter = " AND jh.tanggal <= ?"
                params.append(as_of_date)

            query = f"""
                SELECT ? AS tipe,
                       ? || ':' || jl.{person_column} AS source_kode,
                       jl.{person_column} AS person_kode,
                       {"jl.employee_kode" if tipe == "KARYAWAN" else "NULL"} AS employee_kode,
                       {"jl.worker_kode" if tipe == "TUKANG" else "NULL"} AS worker_kode,
                       COALESCE(p.nama, jl.{person_column}) AS nama,
                       SUM(jl.debit) - SUM(jl.kredit) AS sisa
                FROM journal_lines jl
                JOIN journal_header jh ON jh.kode = jl.header_kode
                LEFT JOIN {person_table} p
                  ON p.kode = jl.{person_column} AND p.branch_id = jl.branch_id
                WHERE jl.coa_kode = ?
                  AND jl.{person_column} IS NOT NULL
                  AND jl.branch_id = ?
                  AND jh.branch_id = ?
                  AND jh.is_void = 0
                  AND COALESCE(jh.void_at,'') = ''
                  AND COALESCE(jh.reversal_of_kode,'') = ''

                  {date_filter}
                GROUP BY jl.{person_column}, p.nama
                HAVING SUM(jl.debit) - SUM(jl.kredit) > 0
            """
            result.extend(rows(c.execute(query, params).fetchall()))

        return sorted(result, key=lambda r: (r["tipe"], r["person_kode"]))

    @staticmethod
    def summary_biaya_tk(c, from_date, to_date):
        branch_id = get_current_branch_id(c)
        upah = rows(c.execute(
            "SELECT uh.cost_center, "
            "SUM(COALESCE(ul.upah_pokok,0)+COALESCE(ul.lembur,0)+COALESCE(ul.uang_makan,0)+COALESCE(ul.uang_transport,0)+COALESCE(ul.uang_lain,0)) as total_upah "
            "FROM upah_lines ul JOIN upah_header uh ON uh.kode=ul.header_kode AND uh.branch_id=ul.branch_id "
            "WHERE uh.tanggal BETWEEN ? AND ? AND UPPER(uh.status)='POSTED' "
            "AND uh.branch_id=? AND ul.branch_id=? GROUP BY uh.cost_center ORDER BY uh.cost_center",
            (from_date, to_date, branch_id, branch_id)
        ).fetchall())
        gaji = row(c.execute(
            "SELECT COALESCE(SUM(total_gaji),0) as total_gaji FROM ("
            "SELECT COALESCE(SUM(COALESCE(gl.gaji_pokok,0)+COALESCE(gl.tunj_jabatan,0)+COALESCE(gl.tunj_makan,0)+COALESCE(gl.tunj_transport,0)+COALESCE(gl.lembur,0)+COALESCE(gl.tunj_lain,0)),0) as total_gaji "
            "FROM gaji_lines gl JOIN gaji_header gh ON gh.kode=gl.header_kode AND gh.branch_id=gl.branch_id "
            "WHERE gh.tanggal BETWEEN ? AND ? AND UPPER(gh.status)='POSTED' "
            "AND gh.branch_id=? AND gl.branch_id=? "
            "UNION ALL "
            "SELECT COALESCE(SUM(COALESCE(gml.total_insentif,0)+COALESCE(gml.bbm_parkir,0)+COALESCE(gml.total_lembur,0)),0) as total_gaji "
            "FROM gaji_mingguan_lines gml JOIN gaji_mingguan_header gmh ON gmh.kode=gml.header_kode AND gmh.branch_id=gml.branch_id "
            "WHERE gmh.tanggal BETWEEN ? AND ? AND UPPER(gmh.status)='POSTED' "
            "AND gmh.branch_id=? AND gml.branch_id=?"
            ") payroll_total",
            (from_date, to_date, branch_id, branch_id, from_date, to_date, branch_id, branch_id)
        ).fetchone())
        return upah, (gaji['total_gaji'] or 0) if gaji else 0

    @staticmethod
    def get_kasbon_report(c, employee_kode=None, worker_kode=None, cost_center=None, status=None, from_date=None, to_date=None,
                          ):
        if cost_center:
            raise ValueError("Saldo kasbon per orang tidak dapat dipecah per cost center")
        if status and status.upper() not in {"OPEN", "OUTSTANDING"}:
            return []

        balances = ReportRepository.kasbon_outstanding(c, as_of_date=to_date)
        result = []
        for balance in balances:
            if employee_kode and balance.get("employee_kode") != employee_kode:
                continue
            if worker_kode and balance.get("worker_kode") != worker_kode:
                continue
            result.append({
                **balance,
                "keterangan": "Saldo kasbon berjalan per orang",
                "as_of_date": to_date or "",
                "saldo_outstanding": int(balance["sisa"]),
                "current_status": "OUTSTANDING",
            })
        return result

