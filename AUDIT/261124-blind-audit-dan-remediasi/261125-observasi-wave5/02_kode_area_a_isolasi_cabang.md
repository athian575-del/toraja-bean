# 02 — Observasi Kode Aktif Verbatim Area A (Isolasi Multi-Cabang Global)

## 3.1.a `payroll/repositories/upah_repo.py`
`payroll/repositories/upah_repo.py` (L1-L73 dari 73 baris)

```python
   1: from payroll.utils.response_helpers import row, rows
   2: from core.settings import get_current_branch_id
   3: 
   4: class UpahRepository:
   5:     @staticmethod
   6:     def get_headers(c, group_id=None, cost_center=None, from_date=None, to_date=None, limit=50):
   7:         q = ("SELECT uh.*,lg.nama as group_nama,lg.kode as group_kode FROM upah_header uh "
   8:              "JOIN labor_groups lg ON lg.id=uh.group_id WHERE uh.status != 'Void'")
   9:         p = []
  10:         if group_id:    q += " AND uh.group_id=?";    p.append(group_id)
  11:         if cost_center: q += " AND uh.cost_center=?"; p.append(cost_center)
  12:         if from_date:   q += " AND uh.tanggal>=?";    p.append(from_date)
  13:         if to_date:     q += " AND uh.tanggal<=?";    p.append(to_date)
  14:         q += " ORDER BY uh.tanggal DESC LIMIT ?"; p.append(limit)
  15:         return rows(c.execute(q, p).fetchall())
  16: 
  17:     @staticmethod
  18:     def get_lines(c, header_kode):
  19:         return rows(c.execute(
  20:             "SELECT ul.*,lm.nama,lm.jabatan,lm.worker_kode,w.no_ktp,w.npwp,w.keahlian,"
  21:             "w.uang_makan_harian FROM upah_lines ul "
  22:             "JOIN labor_members lm ON lm.id=ul.member_id LEFT JOIN workers w ON w.kode=lm.worker_kode "
  23:             "WHERE ul.header_kode=? ORDER BY (CASE WHEN lm.jabatan='Mandor' THEN 1 ELSE 0 END) DESC,lm.jabatan,lm.nama", (header_kode,)
  24:         ).fetchall())
  25: 
  26:     @staticmethod
  27:     def get_biaya_lapangan(c, header_kode):
  28:         return rows(c.execute("SELECT * FROM upah_biaya_lapangan WHERE header_kode=?", (header_kode,)).fetchall())
  29: 
  30:     @staticmethod
  31:     def create_header(c, b):
  32:         # [REFACTOR] Menghapus kode cacing (inline patching). Pydantic sudah 100% matang.
  33:         branch_id = get_current_branch_id(c)
  34:         c.execute(
  35:             "INSERT INTO upah_header(kode,tanggal,cost_center,group_id,tipe_upah,tgl_mulai,tgl_akhir,keterangan,branch_id) "
  36:             "VALUES(?,?,?,?,?,?,?,?,?)",
  37:             (b.no_dokumen, b.tanggal, b.cost_center, b.group_id, b.tipe_upah, b.tgl_mulai, b.tgl_akhir, b.keterangan, branch_id)
  38:         )
  39:         return b.no_dokumen
  40: 
  41:     @staticmethod
  42:     def create_biaya_lapangan(c, header_kode, id_seq, bl, nominal_sen):
  43:         c.execute(
  44:             "INSERT INTO upah_biaya_lapangan(header_kode,id,kategori,nominal,coa_kode,keterangan) VALUES(?,?,?,?,?,?)",
  45:             (header_kode, id_seq, bl.kategori, nominal_sen, bl.coa_kode, bl.keterangan)
  46:         )
  47: 
  48:     @staticmethod
  49:     def create_line(c, header_kode, id_seq, l, components):
  50:         branch_id = get_current_branch_id(c)
  51:         c.execute(
  52:             "INSERT INTO upah_lines(header_kode,id,member_id,worker_kode,hari_kerja,hari_kerja_aktual,"
  53:             "upah_harian_default,upah_pokok,lembur_jam,upah_lembur_default,lembur,"
  54:             "uang_makan,uang_transport,uang_lain,uang_lain_ket,pot_kasbon,pot_lain,pot_lain_ket,"
  55:             "pot_bpjs_kes,pot_bpjs_tk,pot_pph21,pot_bpjs_tk_jht,pot_bpjs_tk_jp,branch_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
  56:             (header_kode, id_seq, l.member_id,
  57:              components.get("worker_kode") or getattr(l, "worker_kode", None) or (c.execute("SELECT worker_kode FROM labor_members WHERE id = :id", {"id": l.member_id}).fetchone() or {}).get("worker_kode"),
  58:              l.hari_kerja, l.hari_kerja,
  59:              components['u_harian_def_sen'], components['u_pokok_sen'], l.lembur_jam, 
  60:              components['u_lembur_def_sen'], components['u_lembur_sen'], components['u_makan_sen'], 
  61:              components['u_trans_sen'], components['u_lain_sen'], l.uang_lain_ket, 
  62:              components['p_ksb_sen'], components['p_lain_sen'], l.pot_lain_ket,
  63:              components['pot_bpjs_kes_sen'], components['pot_bpjs_tk_sen'], components['pot_pph21_sen'],
  64:              components['pot_bpjs_tk_jht_sen'], components['pot_bpjs_tk_jp_sen'], branch_id)
  65:         )
  66: 
  67:     @staticmethod
  68:     def void_header(c, header_kode):
  69:         c.execute("UPDATE upah_header SET status='Void' WHERE kode=?", (header_kode,))
  70: 
  71:     @staticmethod
  72:     def get_header_by_kode(c, header_kode):
  73:         return row(c.execute("SELECT * FROM upah_header WHERE kode=?", (header_kode,)).fetchone())
```

## 3.1.b `payroll/repositories/gaji_repo.py`
`payroll/repositories/gaji_repo.py` (L1-L55 dari 55 baris)

```python
   1: from payroll.utils.response_helpers import row, rows
   2: from core.settings import get_current_branch_id
   3: 
   4: class GajiRepository:
   5:     @staticmethod
   6:     def get_headers(c, limit=24):
   7:         return rows(c.execute(
   8:             "SELECT * FROM gaji_header WHERE status != 'Void' ORDER BY periode DESC LIMIT ?", (limit,)
   9:         ).fetchall())
  10: 
  11:     @staticmethod
  12:     def get_lines(c, header_kode):
  13:         return rows(c.execute(
  14:             "SELECT gl.*,e.nama AS employee_nama,e.jabatan,e.divisi,e.npwp,e.no_ktp,"
  15:             "e.tunj_makan_standar,e.tunj_transport_standar FROM gaji_lines gl "
  16:             "JOIN employees e ON e.kode=gl.employee_kode WHERE gl.header_kode=? ORDER BY e.nama", (header_kode,)
  17:         ).fetchall())
  18: 
  19:     @staticmethod
  20:     def create_header(c, b, no_dokumen=None):
  21:         doc_no = no_dokumen if no_dokumen else b.no_dokumen
  22:         branch_id = getattr(b, 'branch_id', None)
  23:         if branch_id is None:
  24:             branch_id = get_current_branch_id(c)
  25:         c.execute(
  26:             "INSERT INTO gaji_header(kode,periode,tanggal,keterangan,branch_id) VALUES(?,?,?,?,?)",
  27:             (doc_no, b.periode, b.tanggal, b.keterangan, branch_id)
  28:         )
  29:         return doc_no
  30: 
  31:     @staticmethod
  32:     def create_line(c, header_kode, id_seq, l, comps):
  33:         branch_id = get_current_branch_id(c)
  34:         c.execute(
  35:             "INSERT INTO gaji_lines(header_kode,id,employee_kode,gaji_pokok,tunj_jabatan,tunj_makan,"
  36:             "tunj_transport,lembur,tunj_lain,tunj_lain_ket,pot_bpjs_kes,pot_bpjs_tk,pot_pph21,"
  37:             "pot_kasbon,pot_lain,pot_lain_ket,hari_kerja,lembur_jam,hari_kerja_aktual,"
  38:             "pot_bpjs_tk_jht,pot_bpjs_tk_jp,pot_bpjs_kes_er,pot_bpjs_tk_er,pot_bpjs_tk_jht_er,"
  39:             "pot_bpjs_tk_jp_er,pot_bpjs_tk_jkk_er,pot_bpjs_tk_jkm_er,branch_id) "
  40:             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
  41:             (header_kode, id_seq, l.employee_kode, comps['gp'], comps['tj'], comps['tm'], comps['tt'], 
  42:              comps['lembur'], comps['tlain'], l.tunj_lain_ket, comps['p_bkes'], comps['p_btk'], 
  43:              comps['p_pph'], comps['p_ksb'], comps['p_lain'], l.pot_lain_ket, l.hari_kerja,
  44:              l.lembur_jam, l.hari_kerja, comps['p_btk_jht'], comps['p_btk_jp'],
  45:              comps['p_bkes_er'], comps['p_btk_er'], comps['p_btk_jht_er'], comps['p_btk_jp_er'],
  46:              comps['p_btk_jkk_er'], comps['p_btk_jkm_er'], branch_id)
  47:         )
  48: 
  49:     @staticmethod
  50:     def void_header(c, header_kode):
  51:         c.execute("UPDATE gaji_header SET status='Void' WHERE kode=?", (header_kode,))
  52: 
  53:     @staticmethod
  54:     def get_header_by_kode(c, header_kode):
  55:         return row(c.execute("SELECT * FROM gaji_header WHERE kode=?", (header_kode,)).fetchone())
```

## 3.1.c `payroll/repositories/gaji_mingguan_repo.py`
`payroll/repositories/gaji_mingguan_repo.py` (L1-L84 dari 84 baris)

```python
   1: from payroll.utils.response_helpers import row, rows
   2: from core.settings import get_current_branch_id
   3: 
   4: class GajiMingguanRepository:
   5:     @staticmethod
   6:     def get_headers(c, limit=24):
   7:         return rows(c.execute(
   8:             "SELECT *, kode as no_dokumen FROM gaji_mingguan_header WHERE status != 'Void' ORDER BY tanggal DESC, created_at DESC, kode DESC LIMIT ?", (limit,)
   9:         ).fetchall())
  10: 
  11:     @staticmethod
  12:     def get_lines(c, header_kode):
  13:         return rows(c.execute(
  14:             "SELECT gml.*, e.nama AS employee_nama, e.jabatan, e.divisi FROM gaji_mingguan_lines gml "
  15:             "JOIN employees e ON e.kode=gml.employee_kode WHERE gml.header_kode=? ORDER BY e.nama", (header_kode,)
  16:         ).fetchall())
  17: 
  18:     @staticmethod
  19:     def create_header(c, b, kode=None, actor: str = 'system'):
  20:         doc_no = kode if kode else getattr(b, 'no_dokumen', getattr(b, 'kode', ''))
  21:         branch_id = get_current_branch_id(c)
  22:         c.execute(
  23:             "INSERT INTO gaji_mingguan_header(kode,minggu_ke,tgl_mulai,tgl_akhir,tanggal,keterangan,created_by,branch_id) "
  24:             "VALUES(?,?,?,?,?,?,?,?)",
  25:             (doc_no, b.minggu_ke, b.tgl_mulai, b.tgl_akhir, b.tanggal, b.keterangan, actor, branch_id)
  26:         )
  27:         return doc_no
  28: 
  29:     @staticmethod
  30:     def create_line(c, header_kode, line_id, l, comps):
  31:         branch_id = get_current_branch_id(c)
  32:         c.execute(
  33:             "INSERT INTO gaji_mingguan_lines(header_kode,id,employee_kode,hari_masuk,insentif_harian,"
  34:             "total_insentif,bbm_parkir,lembur_jam,lembur_rate,total_lembur,pot_kasbon,pot_lain,pot_lain_ket,branch_id) "
  35:             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
  36:             (header_kode, line_id, l.employee_kode, l.hari_masuk, comps['rate_insentif_sen'], comps['t_insentif_sen'],
  37:              comps['bbm_parkir_sen'], l.lembur_jam, comps['rate_lembur_sen'], comps['t_lembur_sen'],
  38:              comps['p_ksb'], comps['p_lain'], l.pot_lain_ket, branch_id)
  39:         )
  40: 
  41:     @staticmethod
  42:     def void_header(c, kode):
  43:         c.execute("UPDATE gaji_mingguan_header SET status='Void' WHERE kode=?", (kode,))
  44: 
  45:     @staticmethod
  46:     def get_header_by_kode(c, kode):
  47:         return row(c.execute("SELECT * FROM gaji_mingguan_header WHERE kode=?", (kode,)).fetchone())
  48: 
  49:     @staticmethod
  50:     def get_consolidatable_headers(c):
  51:         """Mengambil daftar slip gaji mingguan Posted yang belum dikonsolidasi aktif ke gaji bulanan."""
  52:         branch_id = get_current_branch_id(c)
  53:         return rows(c.execute(
  54:             """
  55:             SELECT gmh.kode AS no_dokumen, gmh.*
  56:             FROM gaji_mingguan_header gmh
  57:             WHERE gmh.status = 'Posted'
  58:               AND (gmh.branch_id = :branch_id OR :branch_id = 0)
  59:               AND NOT EXISTS (
  60:                   SELECT 1 FROM payroll_consolidation_events pce
  61:                   WHERE pce.weekly_source_kode = gmh.kode
  62:                     AND pce.is_void = 0
  63:               )
  64:             ORDER BY gmh.tanggal DESC, gmh.kode DESC
  65:             """,
  66:             {"branch_id": branch_id},
  67:         ).fetchall())
  68: 
  69:     # [OVERRIDE FROZEN FUNCTION: get_bruto_by_employee_for_headers]
  70:     @staticmethod
  71:     def get_bruto_by_employee_for_headers(c, header_kodes):
  72:         if not header_kodes: return {}
  73:         placeholders = ",".join("?" * len(header_kodes))
  74:         q = f"""
  75:             SELECT gml.employee_kode, 
  76:                    SUM(gml.total_insentif + gml.bbm_parkir + gml.total_lembur) as total_bruto
  77:             FROM gaji_mingguan_lines gml
  78:             JOIN gaji_mingguan_header gmh ON gmh.kode = gml.header_kode
  79:             WHERE gml.header_kode IN ({placeholders})
  80:               AND gmh.status = 'Posted'
  81:             GROUP BY gml.employee_kode
  82:         """
  83:         result = c.execute(q, header_kodes).fetchall()
  84:         return {r["employee_kode"]: r["total_bruto"] for r in result}
```

## 3.2 `payroll/services/kasbon_service.py` (Full File — `_resolve_credit_coa` & seluruh query `bank_accounts`/`kasbon`)
`payroll/services/kasbon_service.py` (L1-L793 dari 793 baris)

```python
   1: from payroll.repositories.kasbon_repo import KasbonRepository
   2: from core.money import to_sen, from_sen
   3: from core import require_setting
   4: from core.settings import get_setting, assert_leaf_coa, get_current_branch_id, get_head_branch_id
   5: from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
   6: from core.journal_service import write_journal, JournalPayload, JournalLine, void_journal
   7: from core.audit_service import write_audit
   8: from core.enums import TransactionStatus, SystemModule
   9: from core.numbering import generate_kode
  10: from core.utils import _scalar, check_period_lock
  11: from fastapi import HTTPException
  12: 
  13: _STATUS_MAP = {
  14:     'Outstanding': TransactionStatus.OUTSTANDING,
  15:     'Sebagian':    TransactionStatus.PARTIAL,
  16:     'Lunas':       TransactionStatus.LUNAS,
  17:     'Void':        TransactionStatus.VOID,
  18: }
  19: 
  20: def get_akun_kasbon_by_tipe(c, tipe: str) -> str:
  21:     pt = c.execute(
  22:         "SELECT settings_key_kasbon, label "
  23:         "FROM personnel_types WHERE kode = ?",
  24:         (tipe.upper(),)
  25:     ).fetchone()
  26:     if not pt:
  27:         raise HTTPException(
  28:             status_code=400,
  29:             detail=f"Tipe kasbon '{tipe}' tidak terdaftar."
  30:         )
  31:     return require_setting(c, pt["settings_key_kasbon"], pt["label"])
  32: 
  33: 
  34: def _get_kasbon_fungible_balance_sen(
  35:     c, coa_kode: str,
  36:     employee_kode: str | None,
  37:     worker_kode: str | None,
  38:     branch_id: int,
  39:     as_of_date: str | None = None,
  40:     exclude_source_kode: str | None = None,
  41: ) -> int:
  42:     if not employee_kode and not worker_kode:
  43:         return 0
  44:     if employee_kode:
  45:         person_cond = "jl.employee_kode=?"
  46:         param = employee_kode
  47:     else:
  48:         person_cond = "jl.worker_kode=?"
  49:         param = worker_kode
  50: 
  51:     date_cond = " AND jh.tanggal <= ?" if as_of_date else ""
  52:     exclude_cond = " AND COALESCE(jh.source_kode, '') != ?" if exclude_source_kode else ""
  53: 
  54:     query = f"""
  55:         SELECT COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS saldo_sen
  56:         FROM journal_lines jl
  57:         JOIN journal_header jh ON jh.kode = jl.header_kode
  58:         WHERE jl.coa_kode = ?
  59:           AND {person_cond}
  60:           AND jl.branch_id = ?
  61:           AND jh.branch_id = ?
  62:           AND jh.is_void = 0
  63:           AND COALESCE(jh.void_at,'') = ''
  64:           AND COALESCE(jh.reversal_of_kode,'') = ''
  65:           {date_cond}
  66:           {exclude_cond}
  67:     """
  68:     params = [coa_kode, param, branch_id, branch_id]
  69:     if as_of_date:
  70:         params.append(as_of_date)
  71:     if exclude_source_kode:
  72:         params.append(exclude_source_kode)
  73: 
  74:     row_res = c.execute(query, tuple(params)).fetchone()
  75:     if not row_res:
  76:         return 0
  77:     val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
  78:     return int(val or 0)
  79: 
  80: 
  81: class KasbonService:
  82:     @staticmethod
  83:     def get_kasbon(c, tipe=None, from_date=None, to_date=None, status=None):
  84:         raw_rows = KasbonRepository.get_all(c, tipe, from_date, to_date, status=status)
  85:         branch_id = get_current_branch_id(c)
  86:         result = []
  87: 
  88:         # Cache saldo akhir pool per person entity (KASBON BUKAN PRODUK FISIK - Murni Saldo Finansial)
  89:         person_saldo_cache = {}
  90: 
  91:         for r in raw_rows:
  92:             item = dict(r)
  93:             item['no_dokumen'] = item.get('kode', '')
  94:             if item.get('worker_kode'):
  95:                 item['target_type'] = 'WORKER'
  96:                 item['target_nama'] = item.get('member_nama') or item.get('nama_penerima') or item.get('worker_kode')
  97:                 p_type = 'WORKER'
  98:                 p_kode = item['worker_kode']
  99:             else:
 100:                 item['target_type'] = 'EMPLOYEE'
 101:                 item['target_nama'] = item.get('emp_nama') or item.get('nama_penerima') or item.get('employee_kode') or ''
 102:                 p_type = 'EMPLOYEE'
 103:                 p_kode = item.get('employee_kode') or ''
 104: 
 105:             nom_sen = int(item.get('nominal') or 0)
 106:             item['nominal'] = float(from_sen(nom_sen))
 107: 
 108:             db_status = (item.get('status') or 'DRAFT').upper()
 109:             if db_status == 'DRAFT':
 110:                 item['saldo_outstanding'] = 0.0
 111:                 item['status'] = 'DRAFT'
 112:             elif db_status == 'VOID':
 113:                 item['saldo_outstanding'] = 0.0
 114:                 item['status'] = 'VOID'
 115:             else:
 116:                 pkey = (item.get('tipe', ''), p_type, p_kode)
 117:                 if pkey not in person_saldo_cache:
 118:                     if not p_kode or not item.get('tipe'):
 119:                         person_saldo_cache[pkey] = 0
 120:                     else:
 121:                         akun_kasbon = get_akun_kasbon_by_tipe(c, item['tipe'])
 122:                         emp_kode = p_kode if p_type == 'EMPLOYEE' else None
 123:                         wrk_kode = p_kode if p_type == 'WORKER' else None
 124:                         person_saldo_cache[pkey] = _get_kasbon_fungible_balance_sen(c, akun_kasbon, emp_kode, wrk_kode, branch_id)
 125: 
 126:                 ent_saldo_sen = person_saldo_cache[pkey]
 127:                 if ent_saldo_sen <= 0:
 128:                     item['saldo_outstanding'] = 0.0
 129:                     item['status'] = 'LUNAS'
 130:                 else:
 131:                     item['saldo_outstanding'] = float(from_sen(ent_saldo_sen))
 132:                     item['status'] = 'OUTSTANDING'
 133: 
 134:             result.append(item)
 135: 
 136:         return result
 137: 
 138:     @staticmethod
 139:     def _validate_staging_db_statement(c, ref_bank_index: str) -> dict:
 140:         """Validasi mutasi bank STAGING arah DB milik cabang aktif tanpa mengklaimnya."""
 141:         from core.settings import get_head_branch_id
 142:         branch_id = get_current_branch_id(c)
 143:         head_branch_id = get_head_branch_id(c)
 144:         stmt = c.execute(
 145:             """
 146:             SELECT bs.index_id, bs.status, bs.arah, bs.ref_module, bs.ref_kode,
 147:                    ba.kode AS bank_account_kode, ba.coa_kode
 148:             FROM bank_statements bs
 149:             JOIN bank_accounts ba
 150:               ON ba.id = bs.account_id AND ba.branch_id = :head_branch_id AND ba.is_active = 1
 151:             WHERE bs.index_id = :index_id AND bs.branch_id = :branch_id
 152:             """,
 153:             {"index_id": ref_bank_index, "branch_id": branch_id, "head_branch_id": head_branch_id},
 154:         ).fetchone()
 155:         if not stmt:
 156:             raise HTTPException(404, "Mutasi bank tidak ditemukan atau rekening bank tidak aktif pada cabang.")
 157:         if stmt["status"] != "STAGING":
 158:             raise HTTPException(409, f"Mutasi bank tidak valid: status '{stmt['status']}', bukan STAGING.")
 159:         if (stmt["ref_module"] or "").strip() or (stmt["ref_kode"] or "").strip():
 160:             raise HTTPException(409, f"Mutasi bank sudah diklaim oleh {stmt['ref_module']}#{stmt['ref_kode']}.")
 161:         if stmt["arah"] != "DB":
 162:             raise HTTPException(400, f"Arah mutasi bank harus 'DB', tercatat '{stmt['arah']}'.")
 163:         if not stmt["coa_kode"]:
 164:             raise HTTPException(400, "Rekening bank tidak memiliki COA terkait.")
 165:         return dict(stmt)
 166: 
 167:     @staticmethod
 168:     def _assert_no_draft_journal_conflict(c, kode: str, *, allow_voided_source: bool) -> None:
 169:         """Tolak operasi DRAFT bila masih terdapat jejak jurnal pada journal_header."""
 170:         existing = c.execute(
 171:             """
 172:             SELECT kode, is_void
 173:             FROM journal_header
 174:             WHERE (source_type = 'kasbon' AND source_kode = :kode)
 175:                OR (kode = :kode AND COALESCE(reversal_of_kode, '') = '')
 176:             LIMIT 1
 177:             """,
 178:             {"kode": kode},
 179:         ).fetchone()
 180:         if not existing:
 181:             return
 182:         if int(existing["is_void"] or 0) == 0:
 183:             raise HTTPException(
 184:                 409,
 185:                 f"Draf kasbon '{kode}' memiliki jurnal GL aktif ({existing['kode']}); "
 186:                 "lakukan void atau audit jurnal terlebih dahulu.",
 187:             )
 188:         if not allow_voided_source:
 189:             raise HTTPException(
 190:                 409,
 191:                 f"Kasbon '{kode}' sudah memiliki riwayat jurnal void ({existing['kode']}); "
 192:                 "buat dokumen kasbon baru untuk pencairan ulang.",
 193:             )
 194: 
 195:     @staticmethod
 196:     def _resolve_payment_source_coa(
 197:         c,
 198:         *,
 199:         payment_method_kode: str | None,
 200:         bank_account_kode: str | None = None,
 201:         sumber_dana_kode: str | None = None,
 202:         ref_bank_index: str | None = None,
 203:         is_disburse: bool = True,
 204:     ) -> str:
 205:         pm_kode = (payment_method_kode or '').strip()
 206:         if not pm_kode:
 207:             raise HTTPException(400, "Metode pembayaran wajib dipilih.")
 208: 
 209:         pm = c.execute(
 210:             "SELECT kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode "
 211:             "FROM payment_methods WHERE kode=? AND is_active=1",
 212:             (pm_kode,),
 213:         ).fetchone()
 214:         if not pm:
 215:             raise HTTPException(400, f"Metode pembayaran '{pm_kode}' tidak terdaftar atau tidak aktif.")
 216: 
 217:         branch_id = get_current_branch_id(c)
 218:         head_branch_id = get_head_branch_id(c)
 219:         sd_kode = (sumber_dana_kode or '').strip() or None
 220:         bak = (bank_account_kode or '').strip() or None
 221: 
 222:         sd = None
 223:         if sd_kode:
 224:             sd = c.execute(
 225:                 "SELECT kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id "
 226:                 "FROM sumber_dana WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
 227:                 (sd_kode, branch_id, head_branch_id),
 228:             ).fetchone()
 229:             if not sd:
 230:                 raise HTTPException(400, f"Sumber dana '{sd_kode}' tidak ditemukan atau tidak aktif.")
 231:             if not sd['coa_kode']:
 232:                 raise HTTPException(400, f"Sumber dana '{sd_kode}' tidak memiliki COA terkait.")
 233:             if sd['bank_account_kode']:
 234:                 sd_bank = c.execute(
 235:                     "SELECT coa_kode FROM bank_accounts WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
 236:                     (sd['bank_account_kode'], branch_id, head_branch_id),
 237:                 ).fetchone()
 238:                 if not sd_bank or not sd_bank['coa_kode']:
 239:                     raise HTTPException(
 240:                         400,
 241:                         f"Rekening bank '{sd['bank_account_kode']}' pada sumber dana '{sd_kode}' tidak aktif atau tidak memiliki COA.",
 242:                     )
 243:                 if bak and bak != sd['bank_account_kode']:
 244:                     raise HTTPException(400, f"Rekening bank '{bak}' tidak sesuai dengan sumber dana '{sd_kode}'.")
 245:             elif bak:
 246:                 raise HTTPException(400, f"Sumber dana '{sd_kode}' (jenis {sd['jenis']}) tidak menggunakan rekening bank '{bak}'.")
 247: 
 248:         acc = None
 249:         if bak:
 250:             acc = c.execute(
 251:                 "SELECT coa_kode FROM bank_accounts WHERE kode=? AND is_active=1 AND branch_id IN (?,?)",
 252:                 (bak, branch_id, head_branch_id),
 253:             ).fetchone()
 254:             if not acc or not acc['coa_kode']:
 255:                 raise HTTPException(400, f"Rekening bank '{bak}' tidak ditemukan atau tidak memiliki COA.")
 256: 
 257:         if ref_bank_index:
 258:             return KasbonService._validate_staging_db_statement(c, ref_bank_index)["coa_kode"]
 259: 
 260:         if sd:
 261:             if pm_kode.upper() == 'TRANSFER' and sd['jenis'] != 'BANK' and not sd['bank_account_kode']:
 262:                 raise HTTPException(400, "Metode transfer bank membutuhkan sumber dana bertipe BANK.")
 263:             return sd['coa_kode']
 264: 
 265:         if acc:
 266:             return acc['coa_kode']
 267: 
 268:         if pm_kode.upper() == 'TRANSFER':
 269:             raise HTTPException(400, "Untuk metode transfer bank, rekening bank atau sumber dana wajib dipilih.")
 270: 
 271:         if is_disburse:
 272:             pm_default_coa = (pm['default_coa_kode'] or pm['akun_kredit_default'] or pm['akun_debet_default'] or '').strip()
 273:         else:
 274:             pm_default_coa = (pm['default_coa_kode'] or pm['akun_debet_default'] or '').strip()
 275:         if pm_default_coa:
 276:             return pm_default_coa
 277: 
 278:         if int(pm['is_non_cash'] or 0) == 0:
 279:             cash_sources = c.execute(
 280:                 "SELECT coa_kode FROM sumber_dana "
 281:                 "WHERE jenis='CASH' AND is_active=1 AND branch_id IN (?,?)",
 282:                 (branch_id, head_branch_id),
 283:             ).fetchall()
 284:             unique_cash_coas = {r['coa_kode'] for r in cash_sources if r.get('coa_kode')}
 285:             if len(unique_cash_coas) == 1:
 286:                 return next(iter(unique_cash_coas))
 287:             return require_setting(c, 'akun_kas', 'Kas')
 288: 
 289:         raise HTTPException(
 290:             400,
 291:             f"Metode pembayaran '{pm_kode}' tidak memiliki akun COA default atau sumber dana yang valid.",
 292:         )
 293: 
 294:     @staticmethod
 295:     def _resolve_credit_coa(c, b):
 296:         return KasbonService._resolve_payment_source_coa(
 297:             c,
 298:             payment_method_kode=getattr(b, 'payment_method_kode', None),
 299:             bank_account_kode=getattr(b, 'bank_account_kode', None),
 300:             sumber_dana_kode=getattr(b, 'sumber_dana_kode', None),
 301:             ref_bank_index=getattr(b, 'ref_bank_index', None),
 302:             is_disburse=True,
 303:         )
 304: 
 305:     @staticmethod
 306:     def _resolve_kasbon_desc(c, keterangan, penerima_nama=None, worker_kode=None, employee_kode=None):
 307:         if keterangan and str(keterangan).strip():
 308:             return str(keterangan).strip()
 309:         nama = (penerima_nama or '').strip()
 310:         if not nama and worker_kode:
 311:             w = c.execute("SELECT nama FROM workers WHERE kode=?", (worker_kode,)).fetchone()
 312:             if w and w["nama"]:
 313:                 nama = w["nama"]
 314:         if not nama and employee_kode:
 315:             e = c.execute("SELECT nama FROM employees WHERE kode=?", (employee_kode,)).fetchone()
 316:             if e and e["nama"]:
 317:                 nama = e["nama"]
 318:         return f"Kasbon: {nama}" if nama else "Kasbon Karyawan"
 319: 
 320:     @staticmethod
 321:     def post_kasbon(c, b, actor: str = 'system'):
 322:         nom_sen = to_sen(b.nominal)
 323:         if nom_sen <= 0:
 324:             raise HTTPException(400, "Nominal kasbon harus lebih besar dari nol")
 325: 
 326:         is_direct = getattr(b, 'is_direct_disburse', False)
 327:         if is_direct:
 328:             check_period_lock(c, b.tanggal)
 329:         else:
 330:             from core.utils import _require_iso_date
 331:             _require_iso_date(b.tanggal)
 332:         if getattr(b, 'cost_center', None):
 333:             cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (b.cost_center,)).fetchone()
 334:             if cc and (cc["status"] == "Non-Aktif" or cc["is_active"] == 0):
 335:                 raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
 336:         get_akun_kasbon_by_tipe(c, b.tipe)
 337:         resolved_credit_coa = KasbonService._resolve_credit_coa(c, b)
 338: 
 339:         no_dok = generate_kode(c, 'kasbon', transaction_date=b.tanggal)
 340: 
 341:         is_direct = getattr(b, 'is_direct_disburse', False)
 342: 
 343:         if not is_direct:
 344:             KasbonRepository.create(c, b, no_dok, status='DRAFT', created_by=actor)
 345:             write_audit(
 346:                 c, "kasbon", no_dok, "INSERT",
 347:                 old_value=None,
 348:                 new_value={"kode": no_dok, "status": "DRAFT", "nominal_sen": nom_sen, "tanggal": b.tanggal},
 349:                 user=actor
 350:             )
 351:             return {"ok": True, "kode": no_dok, "status": "DRAFT"}
 352: 
 353:         # Direct Disburse
 354:         akun_kasbon = get_akun_kasbon_by_tipe(c, b.tipe)
 355:         akun_kredit = resolved_credit_coa
 356: 
 357:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
 358:         assert_leaf_coa(c, akun_kredit, 'Akun Kredit')
 359: 
 360:         from core.time_helper import get_current_time_str
 361:         posted_at = get_current_time_str()
 362:         KasbonRepository.create(c, b, no_dok, status='POSTED', posted_at=posted_at, posted_by=actor, created_by=actor)
 363: 
 364:         lines = [
 365:             JournalLine(akun_kasbon, debit=from_sen(nom_sen), worker_kode=b.worker_kode, employee_kode=b.employee_kode),
 366:             JournalLine(akun_kredit, kredit=from_sen(nom_sen))
 367:         ]
 368:         desc = KasbonService._resolve_kasbon_desc(c, getattr(b, 'keterangan', None), getattr(b, 'nama_penerima', None), b.worker_kode, b.employee_kode)
 369:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon', source_kode=no_dok, lines=lines, keterangan=desc))
 370: 
 371:         if b.ref_bank_index:
 372:             verify_and_claim_bank_statement(
 373:                 c,
 374:                 index_id=b.ref_bank_index,
 375:                 ref_module='kasbon',
 376:                 ref_kode=no_dok,
 377:                 nominal_sen=nom_sen,
 378:                 arah='DB',
 379:             )
 380: 
 381:         write_audit(
 382:             c, "kasbon", no_dok, "INSERT",
 383:             old_value=None,
 384:             new_value={"kode": no_dok, "status": "POSTED", "nominal_sen": nom_sen, "tanggal": b.tanggal},
 385:             user=actor
 386:         )
 387:         return {"ok": True, "kode": no_dok, "status": "POSTED"}
 388: 
 389:     @staticmethod
 390:     def put_kasbon(c, kode: str, b, actor: str = 'system'):
 391:         c.lock_transaction_key(f"kasbon:{kode}")
 392:         kb = KasbonRepository.get_by_kode(c, kode)
 393:         if not kb:
 394:             raise HTTPException(404, "Kasbon tidak ditemukan.")
 395: 
 396:         current_branch = get_current_branch_id(c)
 397:         if kb.get('branch_id', current_branch) != current_branch:
 398:             raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
 399: 
 400:         if kb.get('status') != 'DRAFT':
 401:             raise HTTPException(400, "Kasbon sudah cair, gunakan Void.")
 402: 
 403:         nom_sen = to_sen(b.nominal)
 404:         if nom_sen <= 0:
 405:             raise HTTPException(400, "Nominal kasbon harus lebih besar dari nol")
 406: 
 407:         from core.utils import _require_iso_date
 408:         _require_iso_date(b.tanggal)
 409: 
 410:         if getattr(b, 'cost_center', None):
 411:             cc = c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (b.cost_center,)).fetchone()
 412:             if cc and (cc["status"] == "Non-Aktif" or cc["is_active"] == 0):
 413:                 raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
 414: 
 415:         KasbonService._resolve_credit_coa(c, b)
 416: 
 417:         KasbonRepository.update(c, kode, b, updated_by=actor)
 418:         write_audit(
 419:             c, "kasbon", kode, "UPDATE",
 420:             old_value=dict(kb),
 421:             new_value={"kode": kode, "status": "DRAFT", "nominal_sen": nom_sen, "tanggal": b.tanggal},
 422:             user=actor
 423:         )
 424:         return {"ok": True, "kode": kode, "status": "DRAFT"}
 425: 
 426:     @staticmethod
 427:     def disburse_kasbon(c, kode: str, b=None, actor: str = 'system'):
 428:         c.lock_transaction_key(f"kasbon:{kode}")
 429:         kb = KasbonRepository.get_by_kode(c, kode)
 430:         if not kb:
 431:             raise HTTPException(404, "Kasbon tidak ditemukan.")
 432: 
 433:         current_branch = get_current_branch_id(c)
 434:         if kb.get('branch_id', current_branch) != current_branch:
 435:             raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
 436: 
 437:         if kb.get('status') != 'DRAFT':
 438:             raise HTTPException(400, f"Hanya kasbon dengan status DRAFT yang dapat dicairkan (status saat ini: {kb.get('status')}).")
 439: 
 440:         KasbonService._assert_no_draft_journal_conflict(c, kode, allow_voided_source=False)
 441: 
 442:         disburse_tanggal = (b.tanggal if b and b.tanggal else None) or kb['tanggal']
 443:         check_period_lock(c, disburse_tanggal)
 444: 
 445:         b_pm = b.payment_method_kode.strip() if b and b.payment_method_kode else None
 446:         payment_method_kode = b_pm or kb.get('link_02')
 447:         if not payment_method_kode:
 448:             raise HTTPException(400, "Metode pembayaran wajib diisi untuk pencairan kasbon.")
 449: 
 450:         if b_pm:
 451:             bank_account_kode = (
 452:                 b.bank_account_kode
 453:                 if b.bank_account_kode is not None
 454:                 else (kb.get('bank_account_kode') if b_pm == kb.get('link_02') else None)
 455:             )
 456:             sumber_dana_kode = (
 457:                 b.sumber_dana_kode
 458:                 if b.sumber_dana_kode is not None
 459:                 else (kb.get('sumber_dana_kode') if b_pm == kb.get('link_02') else None)
 460:             )
 461:         else:
 462:             bank_account_kode = (b.bank_account_kode if b and b.bank_account_kode else None) or kb.get('bank_account_kode')
 463:             sumber_dana_kode = (b.sumber_dana_kode if b and b.sumber_dana_kode else None) or kb.get('sumber_dana_kode')
 464: 
 465:         from types import SimpleNamespace
 466:         dummy_b = SimpleNamespace(
 467:             ref_bank_index=kb.get('ref_bank_index'),
 468:             payment_method_kode=payment_method_kode,
 469:             bank_account_kode=bank_account_kode,
 470:             sumber_dana_kode=sumber_dana_kode,
 471:         )
 472:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
 473:         akun_kredit = KasbonService._resolve_credit_coa(c, dummy_b)
 474: 
 475:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
 476:         assert_leaf_coa(c, akun_kredit, 'Akun Kredit')
 477: 
 478:         KasbonRepository.disburse(
 479:             c, kode, posted_by=actor,
 480:             bank_account_kode=bank_account_kode,
 481:             sumber_dana_kode=sumber_dana_kode,
 482:             tanggal=disburse_tanggal,
 483:             payment_method_kode=payment_method_kode
 484:         )
 485: 
 486:         nom_sen = int(kb['nominal'])
 487:         lines = [
 488:             JournalLine(akun_kasbon, debit=from_sen(nom_sen), worker_kode=kb.get('worker_kode'), employee_kode=kb.get('employee_kode')),
 489:             JournalLine(akun_kredit, kredit=from_sen(nom_sen))
 490:         ]
 491:         desc = KasbonService._resolve_kasbon_desc(c, kb.get('keterangan'), kb.get('nama_penerima'), kb.get('worker_kode'), kb.get('employee_kode'))
 492:         write_journal(c, JournalPayload(created_by=actor, tanggal=disburse_tanggal, no_dokumen=kode, modul=SystemModule.KASBON, source_type='kasbon', source_kode=kode, lines=lines, keterangan=desc))
 493: 
 494:         if kb.get('ref_bank_index'):
 495:             verify_and_claim_bank_statement(
 496:                 c,
 497:                 index_id=kb['ref_bank_index'],
 498:                 ref_module='kasbon',
 499:                 ref_kode=kode,
 500:                 nominal_sen=nom_sen,
 501:                 arah='DB',
 502:             )
 503: 
 504:         write_audit(
 505:             c, "kasbon", kode, "UPDATE",
 506:             old_value=dict(kb),
 507:             new_value={"kode": kode, "status": "POSTED", "disburse_tanggal": disburse_tanggal},
 508:             user=actor
 509:         )
 510:         return {"ok": True, "kode": kode, "status": "POSTED"}
 511: 
 512:     @staticmethod
 513:     def post_pelunasan(c, b, actor: str = 'system'):
 514:         nom_sen = to_sen(b.nominal)
 515:         if nom_sen <= 0:
 516:             raise HTTPException(400, "Nominal pelunasan harus lebih besar dari nol")
 517: 
 518:         branch_id = get_current_branch_id(c)
 519:         kb = KasbonRepository.get_by_kode(c, b.kasbon_kode)
 520:         if not kb:
 521:             raise HTTPException(404, "Kasbon tidak ditemukan atau tidak aktif")
 522:         if kb.get('status') == 'DRAFT':
 523:             raise HTTPException(400, "Kasbon masih berstatus DRAFT, belum dicairkan.")
 524: 
 525:         person_type = 'EMPLOYEE' if kb['employee_kode'] else 'WORKER'
 526:         person_kode = kb['employee_kode'] if kb['employee_kode'] else kb['worker_kode']
 527:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
 528: 
 529:         c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")
 530: 
 531:         saldo_sen = _get_kasbon_fungible_balance_sen(c, akun_kasbon, kb['employee_kode'], kb['worker_kode'], branch_id)
 532:         if saldo_sen <= 0 or nom_sen > saldo_sen:
 533:             raise HTTPException(400, f"Nilai pelunasan ({from_sen(nom_sen)}) melebihi sisa total kasbon entitas ({from_sen(saldo_sen)})")
 534: 
 535:         akun_kas = KasbonService._resolve_payment_source_coa(
 536:             c,
 537:             payment_method_kode=getattr(b, 'payment_method_kode', None),
 538:             bank_account_kode=getattr(b, 'bank_account_kode', None),
 539:             sumber_dana_kode=getattr(b, 'sumber_dana_kode', None),
 540:             is_disburse=False,
 541:         )
 542: 
 543:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
 544:         assert_leaf_coa(c, akun_kas, 'Akun Kas')
 545: 
 546:         lines = [
 547:             JournalLine(akun_kas, debit=from_sen(nom_sen)),
 548:             JournalLine(akun_kasbon, kredit=from_sen(nom_sen), worker_kode=kb['worker_kode'], employee_kode=kb['employee_kode'])
 549:         ]
 550:         no_dok = generate_kode(c, 'kasbon_pelunasan', transaction_date=b.tanggal)
 551:         desc = (b.keterangan or '').strip() or f"Pelunasan Kasbon {b.kasbon_kode}"
 552:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon_pelunasan', source_kode=no_dok, lines=lines, keterangan=desc))
 553:         write_audit(
 554:             c, "kasbon", b.kasbon_kode, "UPDATE",
 555:             old_value={"kasbon_kode": b.kasbon_kode},
 556:             new_value={"pelunasan_kode": no_dok, "nominal_sen": nom_sen, "tanggal": b.tanggal},
 557:             user=actor
 558:         )
 559:         return {"ok": True, "kode": no_dok}
 560: 
 561:     @staticmethod
 562:     def post_pelunasan_reimb(c, b, actor: str = 'system'):
 563:         nom_sen = to_sen(b.nominal)
 564:         if nom_sen <= 0:
 565:             raise HTTPException(400, "Nominal reimburs harus lebih besar dari nol")
 566: 
 567:         branch_id = get_current_branch_id(c)
 568:         kb = KasbonRepository.get_by_kode(c, b.kasbon_kode)
 569:         if not kb:
 570:             raise HTTPException(404, "Kasbon tidak ditemukan atau tidak aktif")
 571:         if kb.get('status') == 'DRAFT':
 572:             raise HTTPException(400, "Kasbon masih berstatus DRAFT, belum dicairkan.")
 573: 
 574:         person_type = 'EMPLOYEE' if kb['employee_kode'] else 'WORKER'
 575:         person_kode = kb['employee_kode'] if kb['employee_kode'] else kb['worker_kode']
 576:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
 577: 
 578:         c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")
 579: 
 580:         saldo_sen = _get_kasbon_fungible_balance_sen(c, akun_kasbon, kb['employee_kode'], kb['worker_kode'], branch_id)
 581:         if saldo_sen <= 0 or nom_sen > saldo_sen:
 582:             raise HTTPException(400, f"Nilai pelunasan ({from_sen(nom_sen)}) melebihi sisa total kasbon entitas ({from_sen(saldo_sen)})")
 583: 
 584:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
 585:         assert_leaf_coa(c, b.coa_beban, 'Akun Beban')
 586: 
 587:         lines = [
 588:             JournalLine(b.coa_beban, debit=from_sen(nom_sen)),
 589:             JournalLine(akun_kasbon, kredit=from_sen(nom_sen), worker_kode=kb['worker_kode'], employee_kode=kb['employee_kode'])
 590:         ]
 591:         no_dok = generate_kode(c, 'kasbon_reimbursement', transaction_date=b.tanggal)
 592:         desc = (b.keterangan or '').strip() or f"Reimbursement Kasbon {b.kasbon_kode}"
 593:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon_reimbursement', source_kode=no_dok, lines=lines, keterangan=desc))
 594:         write_audit(
 595:             c, "kasbon", b.kasbon_kode, "UPDATE",
 596:             old_value={"kasbon_kode": b.kasbon_kode},
 597:             new_value={"reimbursement_kode": no_dok, "nominal_sen": nom_sen, "tanggal": b.tanggal},
 598:             user=actor
 599:         )
 600:         return {"ok": True, "kode": no_dok}
 601: 
 602:     @staticmethod
 603:     def del_kasbon(c, kasbon_kode, actor: str = 'system'):
 604:         kb = KasbonRepository.get_by_kode(c, kasbon_kode)
 605:         if not kb:
 606:             raise HTTPException(404, "Kasbon tidak ditemukan atau sudah tidak aktif")
 607: 
 608:         status = (kb.get('status') or 'DRAFT').upper()
 609:         if status == 'VOID':
 610:             raise HTTPException(400, f"Kasbon '{kasbon_kode}' sudah berstatus VOID.")
 611: 
 612:         if status == 'DRAFT':
 613:             KasbonService._assert_no_draft_journal_conflict(c, kasbon_kode, allow_voided_source=True)
 614:             KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Hapus draf kasbon')
 615:             write_audit(
 616:                 c, "kasbon", kasbon_kode, "UPDATE",
 617:                 old_value=dict(kb),
 618:                 new_value={"status": "VOID", "is_active": 0, "void_reason": "Hapus draf kasbon"},
 619:                 user=actor
 620:             )
 621:             return {"ok": True}
 622: 
 623:         # Validasi period lock hanya untuk kasbon POSTED
 624:         check_period_lock(c, kb['tanggal'])
 625: 
 626:         # Anti-Negative Money Exploit (Sunken Flaw F4)
 627:         branch_id = get_current_branch_id(c)
 628:         person_type = 'EMPLOYEE' if kb.get('employee_kode') else 'WORKER'
 629:         person_kode = kb.get('employee_kode') or kb.get('worker_kode')
 630:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
 631: 
 632:         c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")
 633: 
 634:         pool_balance_sen = _get_kasbon_fungible_balance_sen(
 635:             c, akun_kasbon, kb.get('employee_kode'), kb.get('worker_kode'), branch_id
 636:         )
 637:         nom_sen = int(kb.get('nominal') or 0)
 638:         if pool_balance_sen < nom_sen:
 639:             raise HTTPException(
 640:                 status_code=409,
 641:                 detail=(
 642:                     f"Tidak dapat membatalkan kasbon {kasbon_kode}. "
 643:                     f"Sisa saldo kasbon entitas ({from_sen(pool_balance_sen):,.2f}) lebih kecil dari nominal dokumen ({from_sen(nom_sen):,.2f}). "
 644:                     f"Kasbon kemungkinan telah terpotong payroll atau dilunasi."
 645:                 )
 646:             )
 647: 
 648:         finalized_bs = c.execute(
 649:             "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
 650:             "FROM bank_statements bs "
 651:             "JOIN bank_reconciliation_header brh "
 652:             "  ON brh.account_id = bs.account_id "
 653:             " AND brh.periode = substr(bs.tanggal, 1, 7) "
 654:             " AND brh.branch_id = bs.branch_id "
 655:             "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
 656:             "  AND ((bs.ref_module = 'kasbon' AND bs.ref_kode = ?) "
 657:             "       OR (bs.ref_module = 'journal' AND bs.ref_kode = ?)) "
 658:             "LIMIT 1",
 659:             (branch_id, kasbon_kode, kb['kode']),
 660:         ).fetchone()
 661:         if finalized_bs:
 662:             raise HTTPException(
 663:                 status_code=409,
 664:                 detail=(
 665:                     f"Tidak dapat membatalkan kasbon {kasbon_kode}: mutasi bank '{finalized_bs['index_id']}' "
 666:                     f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi."
 667:                 ),
 668:             )
 669: 
 670:         unclaim_bank_statement_by_ref(c, ref_module='kasbon', ref_kode=kasbon_kode)
 671:         matched_jnl_bs = c.execute(
 672:             "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
 673:             (kb['kode'], branch_id),
 674:         ).fetchone()
 675:         if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=kb['kode']) and matched_jnl_bs:
 676:             c.execute(
 677:                 "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
 678:                 (matched_jnl_bs['index_id'], branch_id),
 679:             )
 680:         reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
 681:         KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Void kasbon')
 682:         write_audit(
 683:             c, "kasbon", kasbon_kode, "UPDATE",
 684:             old_value=dict(kb),
 685:             new_value={"status": "VOID", "is_active": 0, "void_reason": "Void kasbon", "reversal_journal": reversal_kode},
 686:             user=actor
 687:         )
 688:         return {"ok": True}
 689: 
 690:     @staticmethod
 691:     def get_mutasi(c, person_type: str, person_kode: str, as_of_date: str = None):
 692:         branch_id = get_current_branch_id(c)
 693:         pt = (person_type or '').strip().upper()
 694:         if pt not in ('WORKER', 'EMPLOYEE'):
 695:             raise HTTPException(400, "person_type harus 'WORKER' atau 'EMPLOYEE'")
 696: 
 697:         if pt == 'WORKER':
 698:             person = c.execute("SELECT nama FROM workers WHERE kode=?", (person_kode,)).fetchone()
 699:             nama = person['nama'] if person else person_kode
 700:             akun_kasbon = get_akun_kasbon_by_tipe(c, 'TUKANG')
 701:             person_col = 'worker_kode'
 702:         else:
 703:             person = c.execute("SELECT nama FROM employees WHERE kode=?", (person_kode,)).fetchone()
 704:             nama = person['nama'] if person else person_kode
 705:             akun_kasbon = get_akun_kasbon_by_tipe(c, 'KARYAWAN')
 706:             person_col = 'employee_kode'
 707: 
 708:         query = f"""
 709:             SELECT 
 710:                 jh.tanggal,
 711:                 jh.kode AS journal_kode,
 712:                 jh.modul,
 713:                 jh.source_type,
 714:                 jh.source_kode,
 715:                 COALESCE(NULLIF(jl.keterangan, ''), NULLIF(jh.keterangan, ''), '') AS keterangan,
 716:                 jl.debit,
 717:                 jl.kredit
 718:             FROM journal_lines jl
 719:             JOIN journal_header jh ON jh.kode = jl.header_kode
 720:             WHERE jl.coa_kode = ?
 721:               AND jl.{person_col} = ?
 722:               AND jl.branch_id = ?
 723:               AND jh.branch_id = ?
 724:               AND jh.is_void = 0
 725:               AND COALESCE(jh.void_at, '') = ''
 726:               AND COALESCE(jh.reversal_of_kode, '') = ''
 727:             ORDER BY jh.tanggal ASC, jh.created_at ASC, jh.kode ASC, jl.id ASC
 728:         """
 729:         raw_lines = c.execute(query, (akun_kasbon, person_kode, branch_id, branch_id)).fetchall()
 730: 
 731:         mutasi = []
 732:         saldo_sen = 0
 733:         saldo_as_of_sen = 0
 734:         has_as_of = bool(as_of_date)
 735:         tot_debit_sen = 0
 736:         tot_kredit_sen = 0
 737: 
 738:         for row in raw_lines:
 739:             deb_sen = int(row['debit'] or 0)
 740:             krd_sen = int(row['kredit'] or 0)
 741:             tot_debit_sen += deb_sen
 742:             tot_kredit_sen += krd_sen
 743:             saldo_sen += (deb_sen - krd_sen)
 744: 
 745:             is_future = bool(has_as_of and row['tanggal'] > as_of_date)
 746:             if not is_future:
 747:                 saldo_as_of_sen = saldo_sen
 748: 
 749:             modul_raw = str(row['modul'] or '').upper()
 750:             src_type = str(row['source_type'] or '').lower()
 751:             if 'kasbon_pelunasan' in src_type or 'kasbon_pelunasan' in modul_raw:
 752:                 kategori = 'Pelunasan Tunai'
 753:             elif 'reimbursement' in src_type or 'kasbon_reimbursement' in modul_raw:
 754:                 kategori = 'Reimbursement'
 755:             elif 'kasbon' in src_type or 'kasbon' in modul_raw:
 756:                 kategori = 'Penerbitan Kasbon'
 757:             elif 'upah' in src_type or 'upah' in modul_raw:
 758:                 kategori = 'Potongan Upah'
 759:             elif 'gaji_mingguan' in src_type or 'gaji_mingguan' in modul_raw:
 760:                 kategori = 'Potongan Gaji Mingguan'
 761:             elif 'gaji' in src_type or 'gaji' in modul_raw:
 762:                 kategori = 'Potongan Gaji Bulanan'
 763:             else:
 764:                 kategori = modul_raw or 'Jurnal'
 765: 
 766:             no_dok = row['source_kode'] or row['journal_kode']
 767: 
 768:             mutasi.append({
 769:                 "tanggal": row['tanggal'],
 770:                 "no_dokumen": no_dok,
 771:                 "journal_kode": row['journal_kode'],
 772:                 "kategori": kategori,
 773:                 "keterangan": row['keterangan'] or '-',
 774:                 "debit": float(from_sen(deb_sen)),
 775:                 "kredit": float(from_sen(krd_sen)),
 776:                 "saldo": float(from_sen(saldo_sen)),
 777:                 "is_future": is_future,
 778:             })
 779: 
 780:         return {
 781:             "person_type": pt,
 782:             "person_kode": person_kode,
 783:             "nama": nama,
 784:             "akun_kasbon": akun_kasbon,
 785:             "as_of_date": as_of_date,
 786:             "saldo_as_of_date": float(from_sen(saldo_as_of_sen)) if has_as_of else float(from_sen(saldo_sen)),
 787:             "saldo_outstanding": float(from_sen(saldo_sen)),
 788:             "total_pinjaman": float(from_sen(tot_debit_sen)),
 789:             "total_pelunasan": float(from_sen(tot_kredit_sen)),
 790:             "mutasi": mutasi,
 791:         }
 792: 
 793: 
```

## 3.3 `routes/arus_kas_api.py` — `_collect_kas_coa`
`routes/arus_kas_api.py` (L340-L428 dari 534 baris)

```python
 340: def _collect_kas_coa(c, branch_id: int) -> list:
 341:     """
 342:     Kumpulkan semua COA kas/setara kas secara BLIND (Zero-Semantic Model).
 343:     Berdasarkan PSAK 2 / Arsitektur ERP Modern:
 344:     1. Rekening Bank aktif dari bank_accounts (Master Korporat Universal).
 345:     2. Akun kas fisik dari coa dengan anchor_1 = 'ROLE_CASH_PHYSICAL' dan is_active = 1.
 346:     
 347:     Guards Integritas Mutlak:
 348:     Akun Kasbon/Uang Muka Karyawan bertaksonomi 'ROLE_ADVANCE_EMPLOYEE' (Piutang) 
 349:     secara struktural DILARANG KERAS masuk ke dalam kas/setara kas, 
 350:     bahkan jika disalahkonfigurasi di settings atau dinamai mengandung kata 'Kas'.
 351:     """
 352:     # 1. Rekening Bank Resmi
 353:     bank_coas = rows(c.execute("""
 354:         SELECT ba.coa_kode, c.nama AS coa_nama, 'bank' AS tipe,
 355:                ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
 356:         FROM bank_accounts ba
 357:         JOIN coa c ON c.kode = ba.coa_kode
 358:         WHERE ba.is_active = 1
 359:     """).fetchall())
 360: 
 361:     all_coas = {r["coa_kode"]: r for r in bank_coas}
 362: 
 363:     # 2. Kas Fisik Murni berdasarkan taksonomi struktural (anchor_1 = 'ROLE_CASH_PHYSICAL')
 364:     kas_fisik_coas = rows(c.execute("""
 365:         SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe,
 366:                c.nama AS keterangan
 367:         FROM coa c
 368:         WHERE c.anchor_1 = 'ROLE_CASH_PHYSICAL' AND c.is_active = 1 AND c.is_leaf = 1
 369:     """).fetchall())
 370: 
 371:     has_taxonomy = len(kas_fisik_coas) > 0
 372:     for kf in kas_fisik_coas:
 373:         if kf["coa_kode"] not in all_coas:
 374:             all_coas[kf["coa_kode"]] = kf
 375: 
 376:     # 3. Fallback konfigurasi settings jika anchor_1 belum di-seed (backward-compatibility untuk tes/fixture unseeded)
 377:     if not has_taxonomy:
 378:         akun_kk = get_setting(c, "akun_kas_kecil", default=None)
 379:         if akun_kk and akun_kk not in all_coas:
 380:             c_row = row(c.execute(
 381:                 "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas_kecil' AS tipe, 'Kas Kecil' AS keterangan, c.anchor_1 "
 382:                 "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
 383:                 (akun_kk,)
 384:             ).fetchone())
 385:             # Guard: Tolak akun piutang/kasbon/advances
 386:             a1 = (c_row.get("anchor_1") or "").strip()
 387:             if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
 388:                 all_coas[akun_kk] = {
 389:                     "coa_kode": c_row["coa_kode"],
 390:                     "coa_nama": c_row["coa_nama"],
 391:                     "tipe": "kas_kecil",
 392:                     "keterangan": c_row["keterangan"],
 393:                 }
 394: 
 395:         akun_kas = get_setting(c, "akun_kas", default=None)
 396:         if akun_kas and akun_kas not in all_coas:
 397:             c_row = row(c.execute(
 398:                 "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, 'Kas Utama' AS keterangan, c.anchor_1 "
 399:                 "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
 400:                 (akun_kas,)
 401:             ).fetchone())
 402:             a1 = (c_row.get("anchor_1") or "").strip() if c_row else ""
 403:             if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
 404:                 all_coas[akun_kas] = {
 405:                     "coa_kode": c_row["coa_kode"],
 406:                     "coa_nama": c_row["coa_nama"],
 407:                     "tipe": "kas",
 408:                     "keterangan": c_row["keterangan"],
 409:                 }
 410: 
 411:     # 4. Fallback discovery jika database sepenuhnya kosong / master belum dikonfigurasi
 412:     if not all_coas:
 413:         fallback_coas = rows(c.execute("""
 414:             SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, c.nama AS keterangan
 415:             FROM coa c
 416:             JOIN coa_categories cat ON cat.id = c.category_id
 417:             WHERE c.is_active = 1 AND c.is_leaf = 1
 418:               AND cat.report_type = 'BS'
 419:               AND cat.normal_balance = 'D'
 420:               AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_ADVANCE%'
 421:               AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_RECEIVABLE%'
 422:               AND (UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_CASH%' OR UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_BANK%')
 423:         """).fetchall())
 424:         for fc in fallback_coas:
 425:             all_coas[fc["coa_kode"]] = fc
 426: 
 427:     return list(all_coas.values())
 428: 
```

## 3.4.a Petunjuk Lokasi P2P-02A-13 (`audit_reports/blind_p2p_radius/02A_hulu_master_vendor_po_dan_kodrat_wadah.md`)
`audit_reports/blind_p2p_radius/02A_hulu_master_vendor_po_dan_kodrat_wadah.md` (L1970-L1970 dari 1998 baris)

```markdown
1970: | `P2P-02A-13` | `get_variance_report` Blindspot Eksposur Komitmen & Terputus dari UI | `core/po_match_service.py:353-451`; `frontend-v2/src/pages/PurchaseOrdersPage.jsx:1123-1231`; `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` | `SEDANG` | **Cacat Desain Metrik & Keterputusan UI:** `komitmen_po` dihitung bruto (tidak dikurangi PO yang sudah difakturkan), `realisasi_invoice` memakai `pil.nominal` bruto sebelum diskon/PPN diserap, dan UI PO/PI tidak punya input `rab_komponen_kode` maupun tampilan laporan `rab-realization`. | Risiko *over-budget* kombinasi sisa PO + non-PO lolos sebagai `'OK'`, dan pengguna UI tidak bisa menautkan PO ke komponen RAB sama sekali. | `SURGICAL FIX` |
```

## 3.4.b Petunjuk Lokasi P2P-02B-12 (`audit_reports/blind_p2p_radius/02B_faktur_pembelian_instant_cash_dan_dp_vendor.md`)
`audit_reports/blind_p2p_radius/02B_faktur_pembelian_instant_cash_dan_dp_vendor.md` (L2142-L2142 dari 2194 baris)

```markdown
2142: | `P2P-02B-12` | **Agregasi `terbayar` & `bank_statements` di `get_invoices`/`get_invoice` Kurang Filter `branch_id`/`ref_module`** | `routes/purchase_api.py:L333,L414-418,L508-525` | **RENDAH** | Query ke `payment_out_header` tidak menyertakan `ph.branch_id=?`, dan `LEFT JOIN bank_statements` di `get_invoice` tidak menyaring `bs.ref_module='payment_out_header'`. | Risiko duplikasi baris `payments` di modal detail bila ada `ref_kode` sama di modul/cabang lain. | **`SURGICAL FIX`** |
```

## 3.4.c `core/po_match_service.py` — `_RAB_KOMPONEN_APPROVED_CTE` & `get_variance_report` (P2P-02A-13)
`core/po_match_service.py` (L351-L518 dari 518 baris)

```python
 351: # ── 6. LUNAK: Laporan realisasi tiga-tingkat RAB → PO → Invoice ──────────────
 352: 
 353: _RAB_KOMPONEN_APPROVED_CTE = """
 354:     SELECT rk2.kode FROM rab_komponen rk2
 355:     JOIN rab_item ri2 ON ri2.kode = rk2.item_kode
 356:     JOIN rab_kelompok rk_l2 ON rk_l2.kode = ri2.kelompok_kode
 357:     JOIN rab_fase rf2 ON rf2.kode = rk_l2.fase_kode
 358:     JOIN rab_version rv2 ON rv2.kode = rf2.version_kode
 359:     WHERE rv2.project_kode = ? AND rv2.status = 'APPROVED' AND rv2.is_active = 1
 360: """
 361: 
 362: 
 363: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
 364: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-13 K-16: Guard status/branch_id komitmen PO & realisasi invoice pada get_variance_report]
 365: def get_variance_report(c, project_kode: str) -> dict:
 366:     """
 367:     Per rab_komponen pada versi RAB APPROVED milik proyek:
 368:       pagu                 = rab_komponen.total (rencana)
 369:       komitmen             = Σ (harga × qty) purchase_order_lines yang menaut komponen
 370:       realisasi_invoice    = Σ purchase_invoice_lines.nominal (invoice aktif) yang menaut
 371:       realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
 372:       realisasi_total      = realisasi_invoice + realisasi_petty_cash
 373:       deviasi              = realisasi_total − pagu
 374:       flag                 = OK | RISK (komitmen > pagu) | OVER (realisasi_total > pagu)
 375:     Komitmen dan realisasi dilaporkan berdampingan (tidak digabung) agar
 376:     drift tiap tahap terbaca terpisah: rencana → pesan → tagih/kas kecil.
 377:     """
 378:     project = c.execute(
 379:         "SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = ?",
 380:         (project_kode,)
 381:     ).fetchone()
 382:     if project is None:
 383:         raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
 384:     project = dict(project)
 385:     project_branch_id = int(project.get("branch_id") or 0)
 386: 
 387:     rows = c.execute(
 388:         """
 389:         SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
 390:                rk.inv_item_kode
 391:         FROM rab_komponen rk
 392:         JOIN rab_item  ri ON ri.kode = rk.item_kode
 393:         JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
 394:         JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
 395:         JOIN rab_version rv ON rv.kode = rf.version_kode
 396:         WHERE rv.project_kode = ? AND rv.status = 'APPROVED' AND rv.is_active = 1
 397:         ORDER BY ri.kode, rk.kode
 398:         """,
 399:         (project_kode,)
 400:     ).fetchall()
 401: 
 402:     komitmen: dict[str, int] = {}
 403:     for r in c.execute(
 404:         f"""
 405:         SELECT pol.rab_komponen_kode AS k,
 406:                pol.harga             AS harga,
 407:                pol.qty               AS qty
 408:         FROM purchase_order_lines pol
 409:         JOIN purchase_orders po ON po.kode = pol.header_kode
 410:         WHERE po.branch_id = ?
 411:           AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')
 412:           AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
 413:         """,
 414:         (project_branch_id, project_kode)
 415:     ).fetchall():
 416:         d = dict(r)
 417:         k = d['k']
 418:         qty_raw = d['qty']
 419:         line_sen = multiply_money(int(d['harga'] or 0), qty_raw) if qty_raw else 0
 420:         komitmen[k] = komitmen.get(k, 0) + line_sen
 421:     realisasi = {
 422:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
 423:             f"""
 424:             SELECT pil.rab_komponen_kode AS k,
 425:                    COALESCE(SUM(pil.nominal), 0) AS v
 426:             FROM purchase_invoice_lines pil
 427:             JOIN purchase_invoices pi ON pi.kode = pil.header_kode
 428:             WHERE COALESCE(pi.is_active, 1) = 1
 429:               AND pi.branch_id = ?
 430:               AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
 431:               AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
 432:             GROUP BY pil.rab_komponen_kode
 433:             """,
 434:             (project_branch_id, project_kode)
 435:         ).fetchall()
 436:     }
 437:     realisasi_petty_cash = {
 438:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
 439:             """
 440:             SELECT pl.rab_komponen_kode AS k,
 441:                    COALESCE(SUM(pl.nominal), 0) AS v
 442:             FROM petty_cash_lines pl
 443:             JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
 444:             JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
 445:             JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
 446:             JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
 447:             JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
 448:             JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
 449:             JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
 450:             JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
 451:             WHERE rv_chk.project_kode = ?
 452:               AND UPPER(rv_chk.status) = 'APPROVED'
 453:               AND COALESCE(rv_chk.is_active, 1) = 1
 454:               AND UPPER(pc.tipe) = 'KELUAR'
 455:               AND COALESCE(pc.is_void, 0) = 0
 456:               AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
 457:               AND COALESCE(pc.is_active, 1) = 1
 458:               AND pc.branch_id = rp_chk.branch_id
 459:               AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
 460:               AND UPPER(pc_ptj.status) = 'LUNAS'
 461:               AND COALESCE(pc_ptj.is_void, 0) = 0
 462:               AND COALESCE(pc_ptj.is_active, 1) = 1
 463:               AND pc_ptj.branch_id = rp_chk.branch_id
 464:               AND pl.rab_komponen_kode IS NOT NULL
 465:             GROUP BY pl.rab_komponen_kode
 466:             """,
 467:             (project_kode,)
 468:         ).fetchall()
 469:     }
 470: 
 471:     components = []
 472:     tot_pagu = tot_kom = tot_rea_inv = tot_rea_pc = tot_rea_total = 0
 473:     for r in rows:
 474:         d = dict(r)
 475:         k = d['komponen_kode']
 476:         pagu = int(d['pagu'] or 0)
 477:         kom = komitmen.get(k, 0)
 478:         rea_inv = realisasi.get(k, 0)
 479:         rea_pc = realisasi_petty_cash.get(k, 0)
 480:         rea_total = rea_inv + rea_pc
 481:         tot_pagu += pagu
 482:         tot_kom += kom
 483:         tot_rea_inv += rea_inv
 484:         tot_rea_pc += rea_pc
 485:         tot_rea_total += rea_total
 486:         if rea_total > pagu:
 487:             flag = 'OVER'
 488:         elif kom > pagu:
 489:             flag = 'RISK'
 490:         else:
 491:             flag = 'OK'
 492:         components.append({
 493:             'komponen_kode': k,
 494:             'uraian': d['uraian'],
 495:             'tipe': d['tipe'],
 496:             'inv_item_kode': d['inv_item_kode'],
 497:             'pagu': pagu,
 498:             'komitmen_po': kom,
 499:             'realisasi_invoice': rea_inv,
 500:             'realisasi_petty_cash': rea_pc,
 501:             'realisasi_total': rea_total,
 502:             'deviasi_pagu_vs_realisasi': rea_total - pagu,
 503:             'flag': flag,
 504:         })
 505: 
 506:     return {
 507:         'project_kode': project_kode,
 508:         'nama_proyek': project['nama_proyek'],
 509:         'cost_center': project['cost_center'],
 510:         'components': components,
 511:         'total': {
 512:             'pagu': tot_pagu,
 513:             'komitmen_po': tot_kom,
 514:             'realisasi_invoice': tot_rea_inv,
 515:             'realisasi_petty_cash': tot_rea_pc,
 516:             'realisasi_total': tot_rea_total,
 517:         },
 518:     }
```

## 3.4.d `frontend-v2/src/pages/PurchaseOrdersPage.jsx` — Tabel Baris Item PO (P2P-02A-13)
`frontend-v2/src/pages/PurchaseOrdersPage.jsx` (L1111-L1245 dari 1267 baris)

```jsx
1111:           {/* ITEM LINES - HIGH DENSITY ERP TABLE */}
1112:           <div className="border border-[var(--color-border)] rounded-lg overflow-hidden flex flex-col bg-[var(--color-bg)] shadow-sm">
1113:             <div className="bg-[var(--color-bg-alt)] px-4 py-2.5 border-b border-[var(--color-border)] flex justify-between items-center">
1114:               <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
1115:                 Rincian Barang & Jasa ({form.lines.length} Baris)
1116:               </span>
1117:               <Button type="button" size="sm" variant="secondary" onClick={addLine}>
1118:                 + Tambah Baris
1119:               </Button>
1120:             </div>
1121: 
1122:             <div className="max-h-[50vh] min-h-[200px] overflow-y-auto overflow-x-auto">
1123:               <table className="min-w-full divide-y divide-[var(--color-border)] text-sm">
1124:                 <thead className="bg-[var(--color-bg-alt)] sticky top-0 z-10 text-xs font-medium text-[var(--color-muted)]">
1125:                   <tr>
1126:                     <th className="px-3 py-2 text-left w-10">#</th>
1127:                     <th className="px-3 py-2 text-left w-56">Item Master (Opsional)</th>
1128:                     <th className="px-3 py-2 text-left min-w-[200px]">Deskripsi / Rincian Pekerjaan *</th>
1129:                     <th className="px-3 py-2 text-left w-44">Akun Beban (COA)</th>
1130:                     <th className="px-3 py-2 text-right w-24">Qty *</th>
1131:                     <th className="px-3 py-2 text-left w-32">Satuan</th>
1132:                     <th className="px-3 py-2 text-right w-36">Harga Satuan (Rp) *</th>
1133:                     <th className="px-3 py-2 text-right w-36">Subtotal (Rp)</th>
1134:                     <th className="px-3 py-2 text-center w-10"></th>
1135:                   </tr>
1136:                 </thead>
1137:                 <tbody className="divide-y divide-[var(--color-border)]">
1138:                   {form.lines.map((line, idx) => {
1139:                     const rowSubtotal = (parseFloat(line.qty) || 0) * (parseFloat(line.harga) || 0);
1140:                     return (
1141:                       <tr key={idx} className="hover:bg-[var(--color-bg-hover)] transition-colors">
1142:                         <td className="px-3 py-2.5 text-xs text-[var(--color-muted)] font-mono align-top pt-3">
1143:                           {idx + 1}
1144:                         </td>
1145:                         <td className="px-3 py-2 align-top">
1146:                           <AsyncSearchableSelect
1147:                             fetchOptions={fetchItemOptions}
1148:                             defaultOptions={itemOptions}
1149:                             value={line.inv_item_kode}
1150:                             onChange={(val) => handleItemSelect(idx, val)}
1151:                             placeholder="Pilih item..."
1152:                             className="text-xs"
1153:                           />
1154:                         </td>
1155:                         <td className="px-3 py-2 align-top">
1156:                           <input
1157:                             type="text"
1158:                             value={line.keterangan}
1159:                             onChange={e => setLine(idx, 'keterangan', e.target.value)}
1160:                             className={inputClass}
1161:                             placeholder="Deskripsi barang atau spesifikasi jasa..."
1162:                           />
1163:                         </td>
1164:                         <td className="px-3 py-2 align-top">
1165:                           <CoaSelect
1166:                             value={line.coa_kode}
1167:                             onChange={(v) => setLine(idx, 'coa_kode', v)}
1168:                             filterType="PURCHASE"
1169:                             className="text-xs"
1170:                           />
1171:                         </td>
1172:                         <td className="px-3 py-2 align-top">
1173:                           <input
1174:                             type="number"
1175:                             step="any"
1176:                             min="0"
1177:                             value={line.qty}
1178:                             onChange={e => setLine(idx, 'qty', e.target.value)}
1179:                             className={`${inputClass} text-right font-mono`}
1180:                           />
1181:                         </td>
1182:                         <td className="px-3 py-2 align-top">
1183:                           <div className="space-y-1">
1184:                             <input
1185:                               type="text"
1186:                               value={line.satuan}
1187:                               onChange={e => setLine(idx, 'satuan', e.target.value)}
1188:                               className={inputClass}
1189:                               placeholder="ls/unit/m2..."
1190:                             />
1191:                             {/* Quick unit chips */}
1192:                             <div className="flex flex-wrap gap-1">
1193:                               {QUICK_UNITS.slice(0, 4).map(u => (
1194:                                 <button
1195:                                   key={u}
1196:                                   type="button"
1197:                                   onClick={() => setLine(idx, 'satuan', u)}
1198:                                   className="text-[10px] px-1 py-0.5 rounded bg-[var(--color-bg-alt)] border border-[var(--color-border)] text-[var(--color-muted)] hover:text-[var(--color-text)] transition-colors"
1199:                                 >
1200:                                   {u}
1201:                                 </button>
1202:                               ))}
1203:                             </div>
1204:                           </div>
1205:                         </td>
1206:                         <td className="px-3 py-2 align-top">
1207:                           <CurrencyInput
1208:                             value={line.harga}
1209:                             onChange={(v) => setLine(idx, 'harga', v)}
1210:                             className={`${inputClass} text-right font-mono`}
1211:                           />
1212:                         </td>
1213:                         <td className="px-3 py-2 text-right font-mono font-semibold text-[var(--color-text)] align-top pt-3">
1214:                           {formatRp(rowSubtotal)}
1215:                         </td>
1216:                         <td className="px-3 py-2 text-center align-top pt-3">
1217:                           <button
1218:                             type="button"
1219:                             onClick={() => removeLine(idx)}
1220:                             className="text-rose-500 hover:text-rose-700 p-1 rounded hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
1221:                             title="Hapus baris"
1222:                           >
1223:                             <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
1224:                               <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
1225:                             </svg>
1226:                           </button>
1227:                         </td>
1228:                       </tr>
1229:                     );
1230:                   })}
1231:                 </tbody>
1232:               </table>
1233:             </div>
1234: 
1235:             {/* Bottom Total Summary Bar */}
1236:             <div className="bg-[var(--color-bg-alt)] px-6 py-3.5 border-t border-[var(--color-border)] flex flex-col sm:flex-row justify-between items-end sm:items-center gap-3">
1237:               <Button type="button" variant="secondary" size="sm" onClick={addLine} className="border-dashed">
1238:                 + Tambah Baris Baru
1239:               </Button>
1240:               <div className="flex items-center gap-6">
1241:                 <div className="text-right text-xs text-[var(--color-muted)]">
1242:                   <span>Total {form.lines.length} Baris Item</span>
1243:                 </div>
1244:                 <div className="text-right">
1245:                   <span className="text-xs text-[var(--color-muted)] block uppercase tracking-wider font-semibold">Total Nilai PO</span>
```

## 3.4.e `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` — State Baris & Payload Submit (P2P-02A-13)
`frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (L78-L118 dari 1709 baris)

```jsx
  78: // tetapi di-map ke 'keterangan' saat dikirim ke backend (sesuai InvoiceLineBody.keterangan).
  79: const emptyLine = () => ({ deskripsi: '', jumlah: '1', satuan: '', harga_satuan: '', inv_item_kode: '', item_jenis: '', coa_kode: '' });
  80: 
  81: export default function PurchaseInvoicesPage() {
  82:   const { toast } = useToast();
  83:   const { settings: appSettings } = useAppContext();
  84:   const [settings, setSettings] = useState(null);
  85:   const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
  86:   const [taxRates, setTaxRates] = useState([]);
  87:   const [projects, setProjects] = useState([]);
  88:   const [locations, setLocations] = useState([]);
  89:   const [paymentTerms, setPaymentTerms] = useState([]);
  90:   const [purchaseOrders, setPurchaseOrders] = useState([]);
  91:   const [selectedVendor, setSelectedVendor] = useState(null);
  92:   const vendorMapRef = useRef(new Map());
  93:   const [summary, setSummary] = useState(null);
  94:   const [loading, setLoading] = useState(true);
  95:   const [rows, setRows] = useState([]);
  96: 
  97:   const [detailOpen, setDetailOpen] = useState(false);
  98:   const [detailData, setDetailData] = useState(null);
  99:   const [detailLoading, setDetailLoading] = useState(false);
 100:   const [documentAction, setDocumentAction] = useState('');
 101: 
 102:   const [createOpen, setCreateOpen] = useState(false);
 103:   const [saving, setSaving] = useState(false);
 104:   const [errors, setErrors] = useState([]);
 105:   const [bankStatements, setBankStatements] = useState([]);
 106:   const [headerExpanded, setHeaderExpanded] = useState(true);
 107:   const [form, setForm] = useState({
 108:     vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
 109:     keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
 110:     no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
 111:     cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
 112:     is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
 113:   });
 114: 
 115:   const [voidLoading, setVoidLoading] = useState(null);
 116:   const [filterStatus, setFilterStatus] = useState('');
 117:   const [filterNotaFisik, setFilterNotaFisik] = useState('');
 118:   const [startDate, setStartDate] = useState(monthStart);
```

## 3.4.f `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` — Submit Handler `handleSave` (P2P-02A-13)
`frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (L470-L535 dari 1709 baris)

```jsx
 470:     setErrors([]);
 471:     setSaving(true);
 472:     try {
 473:       const activeTaxes = [form.ppn_rate_kode, form.pb1_rate_kode, form.wht_rate_kode].filter(Boolean);
 474:       const linesPayload = form.lines.map((l) => {
 475:         // BUG-002 fix: Hitung nominal dengan guard NaN agar tidak ada zero-value lines lolos
 476:         const qty = parseFloat(l.jumlah) || 0;
 477:         const hargaSat = parseFloat(l.harga_satuan) || 0;
 478:         const nominal = qty * hargaSat;
 479:         return {
 480:           keterangan: l.deskripsi || '',          // UI 'deskripsi' → backend 'keterangan'
 481:           nominal,                                   // Rupiah Decimal — backend to_sen() via Pydantic
 482:           coa_kode: '',                         // Otomatis diselesaikan oleh backend dari inv_categories.coa_hpp_kode
 483:           taxes: activeTaxes,
 484:           inv_item_kode: l.inv_item_kode,
 485:           qty,
 486:           satuan: l.satuan || '',
 487:           lot_id: l.lot_id || null,
 488:         };
 489:       });
 490: 
 491:       if (form.is_instant_cash) {
 492:         await createInstantCashPurchase({
 493:           vendor_kode: form.vendor_kode,
 494:           no_invoice: form.no_invoice || '',
 495:           tanggal: form.tanggal,
 496:           tanggal_jatuh: form.jatuh_tempo || form.tanggal,
 497:           keterangan: form.keterangan || '',
 498:           no_surat_jalan: form.no_surat_jalan || '',
 499:           no_ref_eksternal: form.no_ref_eksternal || '',
 500:           no_faktur_pajak: form.no_faktur_pajak || '',
 501:           po_kode: form.po_kode || null,
 502:           cost_center: form.cost_center || null,
 503:           mata_uang_kode: 'IDR',
 504:           kurs: String(form.kurs || '1.00'),
 505:           location_kode: invEnabled ? (form.location_kode || null) : null,
 506:           payment_method_kode: form.ref_bank_index ? 'TRANSFER' : (form.payment_method_kode || 'TRANSFER'),
 507:           tanggal_bayar: form.tanggal_bayar || form.tanggal,
 508:           ref_bank_index: form.ref_bank_index,
 509:           lines: linesPayload,
 510:         });
 511:         toast('Pembelian tunai langsung berhasil dicatat dan mutasi bank diklaim', 'success');
 512:       } else {
 513:         await createPurchaseInvoice({
 514:           vendor_kode: form.vendor_kode,
 515:           no_invoice: form.no_invoice || '',
 516:           tanggal: form.tanggal,
 517:           tanggal_jatuh: form.jatuh_tempo || '',
 518:           keterangan: form.keterangan || '',
 519:           no_surat_jalan: form.no_surat_jalan || '',
 520:           no_ref_eksternal: form.no_ref_eksternal || '',
 521:           no_faktur_pajak: form.no_faktur_pajak || '',
 522:           po_kode: form.po_kode || null,
 523:           cost_center: form.cost_center || null,
 524:           default_coa_kode: form.default_coa_kode || '',
 525:           mata_uang_kode: 'IDR',
 526:           kurs: String(form.kurs || '1.00'),
 527:           location_kode: invEnabled ? (form.location_kode || null) : null,
 528:           lines: linesPayload,
 529:         });
 530:         toast('Invoice pembelian berhasil dibuat', 'success');
 531:       }
 532:       setCreateOpen(false);
 533:       load();
 534:     } catch (e) {
 535:       toast(e?.message || 'Gagal menyimpan invoice', 'error');
```

## 3.4.g `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` — Tabel Baris Item PI (P2P-02A-13)
`frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (L1590-L1705 dari 1709 baris)

```jsx
1590:             ) : (
1591:               <div className="flex-1 min-h-0 overflow-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] custom-scrollbar">
1592:                 <table className="w-full text-left border-collapse whitespace-nowrap">
1593:                   <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] border-b border-[var(--color-border)] shadow-xs">
1594:                     <tr>
1595:                       <th className="px-2.5 py-2.5 w-11 text-center font-mono-num">No</th>
1596:                       <th className="px-3 py-2.5" style={{ minWidth: 240, width: '26%' }}>Master Barang / Jasa</th>
1597:                       <th className="px-2.5 py-2.5" style={{ minWidth: 120, width: 130 }}>Pembebanan Akun</th>
1598:                       <th className="px-2.5 py-2.5" style={{ minWidth: 150 }}>Keterangan / Uraian</th>
1599:                       <th className="px-2 py-2.5 w-24 text-right" style={{ minWidth: 85 }}>Qty</th>
1600:                       <th className="px-2 py-2.5 w-20 text-center" style={{ minWidth: 70 }}>Satuan</th>
1601:                       <th className="px-2.5 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Harga Satuan</th>
1602:                       <th className="px-3 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Subtotal</th>
1603:                       <th className="px-2.5 py-2.5 w-11 text-center"></th>
1604:                     </tr>
1605:                   </thead>
1606:                   <tbody className="divide-y divide-[var(--color-border)] text-xs">
1607:                     {form.lines.map((line, idx) => (
1608:                       <tr key={idx} className="group hover:bg-[var(--color-bg-hover)] transition-colors">
1609:                         <td className="px-2.5 py-2 text-center text-[var(--color-muted)] font-mono-num">{idx + 1}</td>
1610:                         <td className="px-2 py-2">
1611:                           <AsyncSearchableSelect
1612:                             value={line.inv_item_kode || ''}
1613:                             fetchOptions={fetchItemOptions}
1614:                             onChange={(val) => {
1615:                               setLine(idx, 'inv_item_kode', val);
1616:                               setLine(idx, 'coa_kode', '');
1617:                               getInventoryItems().then(data => {
1618:                                 const all = Array.isArray(data) ? data : (data.data || []);
1619:                                 const it = all.find(x => x.kode === val);
1620:                                 if (it) {
1621:                                   setLine(idx, 'deskripsi', it.nama);
1622:                                   setLine(idx, 'satuan', it.satuan_terkecil || it.satuan || '');
1623:                                   setLine(idx, 'item_jenis', it.jenis || '');
1624:                                 } else {
1625:                                   setLine(idx, 'item_jenis', '');
1626:                                 }
1627:                               });
1628:                             }}
1629:                             placeholder="-- Ketik untuk Cari Item --"
1630:                           />
1631:                         </td>
1632:                         <td className="px-2.5 py-2">
1633:                           <span className="inline-flex items-center px-2 py-1 rounded text-[11px] font-medium text-[var(--color-muted)] bg-[var(--color-bg-secondary)] border border-[var(--color-border)] whitespace-nowrap">
1634:                             {line.inv_item_kode ? 'Otomatis (Kategori)' : 'Pilih Master Item'}
1635:                           </span>
1636:                         </td>
1637:                         <td className="px-2 py-2">
1638:                           <input
1639:                             type="text"
1640:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1641:                             value={line.deskripsi}
1642:                             onChange={(e) => setLine(idx, 'deskripsi', e.target.value)}
1643:                             placeholder="Catatan / spesifikasi..."
1644:                           />
1645:                         </td>
1646:                         <td className="px-2 py-2">
1647:                           <CurrencyInput
1648:                             allowDecimal={true}
1649:                             min="0"
1650:                             step="any"
1651:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1652:                             value={line.jumlah}
1653:                             onChange={(e) => setLine(idx, 'jumlah', e.target.value)}
1654:                             placeholder="0"
1655:                           />
1656:                         </td>
1657:                         <td className="px-2 py-2">
1658:                           <input
1659:                             type="text"
1660:                             className="w-full px-1.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs text-center focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1661:                             value={line.satuan || ''}
1662:                             onChange={(e) => setLine(idx, 'satuan', e.target.value)}
1663:                             placeholder="-"
1664:                           />
1665:                         </td>
1666:                         <td className="px-2 py-2">
1667:                           <CurrencyInput
1668:                             min="0"
1669:                             step="any"
1670:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1671:                             value={line.harga_satuan}
1672:                             placeholder="0"
1673:                             onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)}
1674:                             onKeyDown={(e) => {
1675:                               if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
1676:                                 if (!line.inv_item_kode || !line.jumlah || parseFloat(line.jumlah) <= 0 || !line.harga_satuan || parseFloat(line.harga_satuan) <= 0) {
1677:                                   return;
1678:                                 }
1679:                                 e.preventDefault();
1680:                                 addLine();
1681:                               }
1682:                             }}
1683:                           />
1684:                         </td>
1685:                         <td className="px-3 py-2 text-right font-mono-num font-bold text-xs text-[var(--color-fg)]">
1686:                           {formatRp(parseFloat(line.jumlah || 0) * parseFloat(line.harga_satuan || 0))}
1687:                         </td>
1688:                         <td className="px-2 py-2 text-center">
1689:                           <button
1690:                             type="button"
1691:                             className="p-1 rounded text-[var(--color-muted)] hover:text-[var(--color-red)] hover:bg-[var(--color-red-light)] transition-colors"
1692:                             onClick={() => removeLine(idx)}
1693:                             title="Hapus Baris"
1694:                           >
1695:                             ✕
1696:                           </button>
1697:                         </td>
1698:                       </tr>
1699:                     ))}
1700:                   </tbody>
1701:                 </table>
1702:               </div>
1703:             )}
1704:           </div>
1705:         </div>
```

## 3.4.h `routes/purchase_api.py` — `_resolve_and_validate_purchase_line_coa` & `_assert_instant_cash_bank_payment_method`
`routes/purchase_api.py` (L271-L463 dari 2715 baris)

```python
 271: def _resolve_and_validate_purchase_line_coa(
 272:     c,
 273:     line: InvoiceLineBody,
 274:     *,
 275:     line_idx: int,
 276:     header_cost_center: Optional[str],
 277:     item_data: dict,
 278:     item_kode: str,
 279:     inv_enabled: bool,
 280: ) -> str:
 281:     """Auto-resolve atau validasi ketat manual override line.coa_kode (dipakai bersama create_invoice & create_instant_cash)."""
 282:     is_proyek = bool(line.cost_center or header_cost_center)
 283:     is_jasa = (item_data.get('jenis') == 'JASA')
 284:     manual_coa = (line.coa_kode or '').strip()
 285: 
 286:     if not manual_coa:
 287:         if is_proyek or is_jasa or not inv_enabled:
 288:             coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='HPP')
 289:             if not coa_target:
 290:                 raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA HPP yang dikonfigurasi.")
 291:         else:
 292:             coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
 293:             if not coa_target:
 294:                 raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA Persediaan yang dikonfigurasi.")
 295:         return coa_target
 296: 
 297:     akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
 298:     if manual_coa == akun_hutang:
 299:         raise HTTPException(
 300:             400,
 301:             f"Baris ke-{line_idx}: Akun '{manual_coa}' adalah akun Hutang Dagang dan tidak boleh digunakan pada baris pembelian."
 302:         )
 303: 
 304:     assert_leaf_coa(c, manual_coa, f"Baris ke-{line_idx}: Akun COA")
 305: 
 306:     coa_meta = row(c.execute(
 307:         "SELECT c.kode, c.nama, c.is_contra, cat.normal_balance, cat.nama AS cat_nama "
 308:         "FROM coa c "
 309:         "JOIN coa_categories cat ON cat.id = c.category_id "
 310:         "WHERE c.kode = ? AND c.is_active = 1",
 311:         (manual_coa,)
 312:     ).fetchone())
 313:     if not coa_meta:
 314:         raise HTTPException(400, f"Baris ke-{line_idx}: Akun COA '{manual_coa}' tidak valid atau tidak aktif.")
 315:     if int(coa_meta.get('is_contra') or 0) != 0:
 316:         raise HTTPException(
 317:             400,
 318:             f"Baris ke-{line_idx}: Akun '{manual_coa} — {coa_meta['nama']}' adalah akun kontra dan tidak dapat digunakan pada baris pembelian."
 319:         )
 320:     if str(coa_meta.get('normal_balance') or '').strip().upper() != 'D':
 321:         raise HTTPException(
 322:             400,
 323:             f"Baris ke-{line_idx}: Akun '{manual_coa} — {coa_meta['nama']}' bersaldo normal '{coa_meta.get('normal_balance')}' "
 324:             f"({coa_meta.get('cat_nama')}). Baris pembelian wajib menggunakan akun bersaldo normal Debet."
 325:         )
 326: 
 327:     if inv_enabled and not is_proyek and not is_jasa:
 328:         expected_inv_coa = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
 329:         if not expected_inv_coa:
 330:             raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA Persediaan yang dikonfigurasi.")
 331:         if manual_coa != expected_inv_coa:
 332:             raise HTTPException(
 333:                 400,
 334:                 f"Baris ke-{line_idx}: Item fisik '{item_kode}' masuk gudang persediaan dan wajib menggunakan COA Persediaan "
 335:                 f"'{expected_inv_coa}', bukan '{manual_coa}' (mencegah divergensi GL vs valuasi stok)."
 336:             )
 337: 
 338:     return manual_coa
 339: 
 340: 
 341: def _prepare_purchase_line_amounts_and_taxes(
 342:     c,
 343:     *,
 344:     line_idx: int,
 345:     nom_sen: int,
 346:     diskon_sen: int,
 347:     taxes: List[str],
 348:     tanggal: str,
 349:     vendor_kode: str,
 350:     vendor_is_pkp: Any,
 351: ) -> tuple[int, list, int, int, int, int]:
 352:     """Validasi nominal/diskon neto > 0 dan hitung pajak baris tanpa duplikasi kode pajak atau >1 tarif PPN."""
 353:     if nom_sen <= 0:
 354:         raise HTTPException(400, f"Baris ke-{line_idx}: Nominal baris harus lebih besar dari 0.")
 355:     if diskon_sen < 0 or diskon_sen >= nom_sen:
 356:         raise HTTPException(
 357:             400,
 358:             f"Baris ke-{line_idx}: Nominal diskon tidak boleh negatif atau >= nominal baris (neto harus > 0).",
 359:         )
 360:     net_sen = nom_sen - diskon_sen
 361: 
 362:     seen_tax_codes: set[str] = set()
 363:     cleaned_taxes: list[str] = []
 364:     for raw_tax_code in taxes or []:
 365:         tax_code_clean = (raw_tax_code or "").strip()
 366:         tax_code_norm = tax_code_clean.upper()
 367:         if not tax_code_norm:
 368:             raise HTTPException(400, f"Baris ke-{line_idx}: Kode pajak tidak boleh kosong.")
 369:         if tax_code_norm in seen_tax_codes:
 370:             raise HTTPException(
 371:                 400,
 372:                 f"Baris ke-{line_idx}: Duplikasi kode pajak '{tax_code_clean}' pada satu baris tidak diizinkan.",
 373:             )
 374:         seen_tax_codes.add(tax_code_norm)
 375:         cleaned_taxes.append(tax_code_clean)
 376: 
 377:     ppn_count = 0
 378:     line_taxes = []
 379:     line_tax_sen = 0
 380:     ppn_sen = 0
 381:     pb1_sen = 0
 382:     pph_sen = 0
 383: 
 384:     for tax_code_clean in cleaned_taxes:
 385:         tax_rate_obj = get_commercial_tax_rate(c, tax_code_clean, tanggal, context="PURCHASE")
 386:         if tax_rate_obj.get('requires_pkp') and not vendor_is_pkp:
 387:             raise HTTPException(
 388:                 400,
 389:                 f"Vendor '{vendor_kode}' berstatus Non-PKP. Pengenaan tarif '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP.",
 390:             )
 391:         applied_rate_bp = tax_rate_obj['tarif_bp']
 392:         try:
 393:             tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
 394:         except ValueError as exc:
 395:             raise HTTPException(400, str(exc)) from exc
 396: 
 397:         if tax_nature == 'PPN':
 398:             ppn_count += 1
 399:             if ppn_count > 1:
 400:                 raise HTTPException(
 401:                     400,
 402:                     f"Baris ke-{line_idx}: Lebih dari 1 tarif pajak bertipe PPN pada satu baris tidak diizinkan.",
 403:                 )
 404: 
 405:         t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
 406:         if tax_nature == 'PPN':
 407:             ppn_sen += t_sen
 408:         elif tax_nature == 'PB1':
 409:             pb1_sen += t_sen
 410:         else:
 411:             pph_sen += t_sen
 412: 
 413:         canonical_tax_code = tax_rate_obj.get('kode') or tax_code_clean
 414:         line_taxes.append((canonical_tax_code, t_sen, tax_rate_obj))
 415:         line_tax_sen += t_sen
 416: 
 417:     return net_sen, line_taxes, line_tax_sen, ppn_sen, pb1_sen, pph_sen
 418: 
 419: 
 420: def _assert_instant_cash_bank_payment_method(
 421:     c, payment_method_kode: str, current_branch: int, head_branch: int
 422: ) -> None:
 423:     """Guard data-blind: create_instant_cash hanya menerima metode pembayaran tunai/bank yang kompatibel dengan mutasi bank."""
 424:     pm = row(c.execute(
 425:         "SELECT kode, label, is_non_cash, akun_debet_default, akun_kredit_default, default_coa_kode "
 426:         "FROM payment_methods WHERE kode = ? AND is_active = 1",
 427:         (payment_method_kode,),
 428:     ).fetchone())
 429:     if not pm:
 430:         raise HTTPException(
 431:             400,
 432:             f"Metode pembayaran '{payment_method_kode}' tidak ditemukan atau tidak aktif.",
 433:         )
 434:     if int(pm.get('is_non_cash') or 0) == 1:
 435:         raise HTTPException(
 436:             400,
 437:             f"Metode pembayaran '{payment_method_kode}' berstatus non-tunai (is_non_cash=1) dan tidak dapat digunakan pada pembelian instant cash berbasis mutasi bank. Gunakan alur Faktur + Pelunasan.",
 438:         )
 439:     pm_coa = (
 440:         pm.get('akun_kredit_default')
 441:         or pm.get('default_coa_kode')
 442:         or pm.get('akun_debet_default')
 443:         or ''
 444:     ).strip()
 445:     if pm_coa:
 446:         coa_row = row(c.execute(
 447:             "SELECT kode, is_active, anchor_1 FROM coa WHERE kode = ?",
 448:             (pm_coa,),
 449:         ).fetchone())
 450:         is_active_coa = bool(coa_row and int(coa_row.get('is_active') or 0) == 1)
 451:         is_role_bank = bool(
 452:             coa_row and str(coa_row.get('anchor_1') or '').strip().upper() == 'ROLE_BANK_ACCOUNT'
 453:         )
 454:         is_registered_bank = bool(c.execute(
 455:             "SELECT 1 FROM bank_accounts WHERE coa_kode = ? AND is_active = 1 AND branch_id IN (?, ?) LIMIT 1",
 456:             (pm_coa, current_branch, head_branch),
 457:         ).fetchone())
 458:         if not is_active_coa or not (is_role_bank or is_registered_bank):
 459:             raise HTTPException(
 460:                 400,
 461:                 f"Metode pembayaran '{payment_method_kode}' terikat pada akun non-bank ('{pm_coa}') dan tidak dapat dipasangkan dengan mutasi bank. Gunakan alur Faktur + Pelunasan untuk pembayaran non-bank.",
 462:             )
 463: 
```

## 3.4.i `routes/purchase_api.py` — `_update_invoice_status`, `get_invoices`, `get_invoice` (P2P-02B-12)
`routes/purchase_api.py` (L549-L754 dari 2715 baris)

```python
 549: def _update_invoice_status(c, invoice_kode: str):
 550:     """Recalculate status invoice berdasarkan total pembayaran."""
 551:     inv = row(c.execute("SELECT total, status FROM purchase_invoices WHERE kode=?", (invoice_kode,)).fetchone())
 552:     if not inv or inv['status'] == TransactionStatus.VOID.value:
 553:         return
 554:     paid = _scalar(c, "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl JOIN payment_out_header ph ON pl.header_kode = ph.kode WHERE pl.purchase_invoice_kode=? AND ph.status <> 'VOID'", (invoice_kode,))
 555:     if paid >= inv['total']:
 556:         new_status = TransactionStatus.LUNAS.value
 557:     elif paid > 0:
 558:         new_status = TransactionStatus.PARTIAL.value
 559:     else:
 560:         new_status = TransactionStatus.OUTSTANDING.value
 561:     c.execute("UPDATE purchase_invoices SET status=? WHERE kode=?", (new_status, invoice_kode))
 562: 
 563: 
 564: # ── TAX RATES ─────────────────────────────────────────────────────────────────
 565: 
 566: @router.get("/purchase/tax-rates")
 567: def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):
 568:     """List tarif pajak aktif, opsional filter jenis dan tanggal berlaku."""
 569:     wheres = ["tr.is_active=1"]
 570:     params = []
 571:     if jenis:
 572:         wheres.append("tr.jenis=?"); params.append(jenis)
 573:     if tanggal:
 574:         wheres.append("tr.berlaku_mulai<=?"); params.append(tanggal)
 575:     with db() as c:
 576:         result = rows(c.execute(
 577:             f"SELECT tr.*, tj.default_coa_kode FROM tax_rates tr "
 578:             f"LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
 579:             f"WHERE {' AND '.join(wheres)} ORDER BY tr.jenis, tr.kode",
 580:             params
 581:         ).fetchall())
 582:         enriched = [enrich_tax_rate(rate) for rate in result if is_commercial_rate(rate)]
 583:         return [rate for rate in enriched if rate["is_ready_purchase"]]
 584: 
 585: 
 586: # ── PURCHASE INVOICES ─────────────────────────────────────────────────────────
 587: 
 588: @router.get("/purchase/invoices")
 589: def get_invoices(
 590:     vendor_kode: Optional[str] = None,
 591:     status: Optional[str] = None,
 592:     periode: Optional[str] = None,
 593: ):
 594:     wheres = []
 595:     params = []
 596:     if status:
 597:         wheres.append("pi.status=?")
 598:         params.append(status)
 599:     else:
 600:         wheres.append(f"pi.status <> '{TransactionStatus.VOID.value}'")
 601: 
 602:     if vendor_kode:
 603:         wheres.append("pi.vendor_kode=?")
 604:         params.append(vendor_kode)
 605:     if periode:
 606:         wheres.append("pi.tanggal LIKE ?")
 607:         params.append(f"{periode}%")
 608:     elif not vendor_kode and not status:
 609:         # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
 610:         # agar tidak full-table-scan saat data ratusan ribu baris.
 611:         # Caller yang butuh semua data wajib kirim periode atau status eksplisit.
 612:         cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
 613:         wheres.append("pi.tanggal >= ?")
 614:         params.append(cutoff)
 615:     with db() as c:
 616:         # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
 617:         # Daftar invoice pembelian wajib terisolasi per cabang aktif node.
 618:         wheres.append("pi.branch_id=?")
 619:         params.append(get_current_branch_id(c))
 620:         data = rows(c.execute(
 621:             f"SELECT pi.*, v.nama as vendor_nama "
 622:             f"FROM purchase_invoices pi "
 623:             f"LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
 624:             f"WHERE {' AND '.join(wheres)} "
 625:             f"ORDER BY pi.tanggal DESC, pi.kode DESC "
 626:             f"LIMIT 500",
 627:             params
 628:         ).fetchall())
 629:         if data:
 630:             pi_kodes = [d["kode"] for d in data]
 631:             paid_map: dict[str, int] = {}
 632:             for chunk in iter_chunks(pi_kodes, 500):
 633:                 ph_q = ",".join("?" for _ in chunk)
 634:                 agg_rows = c.execute(
 635:                     f"SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS total_paid "
 636:                     f"FROM payment_out_lines pl "
 637:                     f"JOIN payment_out_header ph ON pl.header_kode = ph.kode "
 638:                     f"WHERE pl.purchase_invoice_kode IN ({ph_q}) AND ph.status <> 'VOID' "
 639:                     f"GROUP BY pl.purchase_invoice_kode",
 640:                     tuple(chunk),
 641:                 ).fetchall()
 642:                 for ar in agg_rows:
 643:                     paid_map[ar["purchase_invoice_kode"]] = int(ar["total_paid"] or 0)
 644:             for d in data:
 645:                 paid_val = paid_map.get(d["kode"], 0)
 646:                 d["total_paid"] = paid_val
 647:                 d["sisa_hutang"] = int(d["total"] or 0) - paid_val
 648:     return [_invoice_response(d) for d in data]
 649: 
 650: 
 651: # [OVERRIDE FROZEN FILE — TIKET T-02B, 2026-11-19]
 652: # Perbaikan get_invoice: sertakan jenis pajak (tax_rates JOIN tax_jenis) serta ringkasan
 653: # total_bruto, total_diskon, dpp_net, ppn, dan pph secara eksak (backward compatible).
 654: @router.get("/purchase/invoices/{inv_kode}")
 655: def get_invoice(inv_kode: str):
 656:     with db() as c:
 657:         branch_id = get_current_branch_id(c)
 658:         inv = row(c.execute(
 659:             "SELECT pi.*, v.nama as vendor_nama "
 660:             "FROM purchase_invoices pi "
 661:             "LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
 662:             "WHERE pi.kode=? AND pi.branch_id=?", (inv_kode, branch_id)
 663:         ).fetchone())
 664:         if not inv:
 665:             raise HTTPException(404, "Invoice tidak ditemukan")
 666: 
 667:         inv['lines'] = rows(c.execute(
 668:             "SELECT pil.* "
 669:             "FROM purchase_invoice_lines pil "
 670:             "WHERE pil.header_kode=? ORDER BY pil.id",
 671:             (inv_kode,)
 672:         ).fetchall())
 673:         total_bruto_sen = (
 674:             sum(int(line.get('nominal') or 0) for line in inv['lines'])
 675:             if inv['lines']
 676:             else int(inv.get('total_before_tax') or 0)
 677:         )
 678:         total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
 679:         dpp_net_sen = (
 680:             (total_bruto_sen - total_diskon_sen)
 681:             if inv['lines']
 682:             else int(inv.get('total_before_tax') or 0)
 683:         )
 684:         tax_row_count = 0
 685:         raw_ppn_sen = 0
 686:         raw_pb1_sen = 0
 687:         raw_pph_sen = 0
 688: 
 689:         for line in inv['lines']:
 690:             line['nominal'] = _money_response(line['nominal'])
 691:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
 692:             line['taxes'] = rows(c.execute(
 693:                 "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
 694:                 "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
 695:                 "FROM purchase_invoice_line_taxes t "
 696:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
 697:                 "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
 698:                 "WHERE t.invoice_kode = ? AND t.line_id = ?",
 699:                 (inv_kode, line['id'])
 700:             ).fetchall())
 701:             for tax in line['taxes']:
 702:                 t_sen = int(tax.get('tax_nominal') or 0)
 703:                 tax_row_count += 1
 704:                 tax_jenis = str(tax.get('jenis') or '').upper()
 705:                 if tax_jenis == 'PPN':
 706:                     raw_ppn_sen += t_sen
 707:                 elif tax_jenis == 'PB1':
 708:                     raw_pb1_sen += t_sen
 709:                 elif tax_jenis == 'PPH':
 710:                     raw_pph_sen += t_sen
 711:                 tax['tax_nominal'] = _money_response(t_sen)
 712: 
 713:         ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
 714:             dpp_sen=dpp_net_sen,
 715:             total_tax_hdr=int(inv.get('total_tax') or 0),
 716:             total_sen=int(inv.get('total') or 0),
 717:             tax_row_count=tax_row_count,
 718:             ppn_sen=raw_ppn_sen,
 719:             pb1_sen=raw_pb1_sen,
 720:             pph_sen=raw_pph_sen,
 721:         )
 722:         inv['total_bruto'] = _money_response(total_bruto_sen)
 723:         inv['total_diskon'] = _money_response(total_diskon_sen)
 724:         inv['dpp_net'] = _money_response(dpp_net_sen)
 725:         inv['ppn'] = _money_response(ppn_sen)
 726:         inv['pb1'] = _money_response(pb1_sen)
 727:         inv['pph'] = _money_response(pph_sen)
 728: 
 729:         inv['payments'] = rows(c.execute(
 730:             "SELECT p.*, pl.nominal_alokasi, bs.index_id as bank_index "
 731:             "FROM payment_out_lines pl "
 732:             "JOIN payment_out_header p ON pl.header_kode=p.kode "
 733:             "LEFT JOIN bank_statements bs ON p.kode=bs.ref_kode "
 734:             "WHERE pl.purchase_invoice_kode=? AND p.status <> 'VOID' ORDER BY p.tanggal",
 735:             (inv_kode,)
 736:         ).fetchall())
 737:         for pay in inv['payments']:
 738:             pay['nominal_total'] = _money_response(pay['nominal_total'])
 739:             pay['nominal_alokasi'] = _money_response(pay['nominal_alokasi'])
 740: 
 741:         total_paid = _scalar(c,
 742:             "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
 743:             "JOIN payment_out_header ph ON pl.header_kode = ph.kode "
 744:             "WHERE pl.purchase_invoice_kode=? AND ph.status <> 'VOID'",
 745:             (inv_kode,)
 746:         )
 747:         inv['total_paid'] = total_paid
 748:         inv['sisa_hutang'] = inv['total'] - total_paid
 749: 
 750:         # Auto-match candidates
 751:         inv['bank_candidates'] = _auto_match_bank_stmt(c, inv['vendor_kode'], inv['total'] - total_paid, inv['tanggal'])
 752: 
 753:     return _invoice_response(inv)
 754: 
```

## 3.4.j `routes/purchase_api.py` — `void_purchase_invoice` (cek `payment_out_lines` & `bank_statements`)
`routes/purchase_api.py` (L1239-L1382 dari 2715 baris)

```python
1239: @router.delete("/purchase/invoices/{inv_kode}")
1240: def void_purchase_invoice(inv_kode: str, user: dict = Depends(get_current_user)):
1241:     actor = user.get("username") if isinstance(user, dict) else None
1242:     if not actor:
1243:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1244:     with db() as c:
1245:         inv = row(c.execute("SELECT * FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone())
1246:         if not inv:
1247:             raise HTTPException(404)
1248: 
1249:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1250:         # Void hanya boleh dilakukan oleh cabang pemilik invoice.
1251:         current_branch = get_current_branch_id(c)
1252:         if inv.get('branch_id', current_branch) != current_branch:
1253:             raise HTTPException(
1254:                 403,
1255:                 "Otorisasi ditolak. Invoice ini milik cabang lain dan tidak dapat di-void dari node ini."
1256:             )
1257:         # ────────────────────────────────────────────────────────────────────
1258: 
1259:         if inv['status'] != 'DRAFT':
1260:             check_period_lock(c, inv['tanggal'])
1261:         if inv['status'] == TransactionStatus.VOID.value:
1262:             raise HTTPException(400, "Invoice sudah di-void")
1263:         if inv['status'] in (TransactionStatus.PARTIAL.value, TransactionStatus.LUNAS.value):
1264:             raise HTTPException(400, "Tidak bisa void invoice yang sudah ada pembayaran. Void pembayaran dulu.")
1265: 
1266:         settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_out_lines pl JOIN payment_out_header ph ON pl.header_kode = ph.kode WHERE pl.purchase_invoice_kode=? AND ph.status <> 'VOID'", (inv_kode,))
1267:         if settlement_count > 0:
1268:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")
1269: 
1270:         # ── GUARD: Hanging Settlement Liability ──────────────────────────────
1271:         bank_settlement_count = _scalar(c, "SELECT COUNT(*) FROM bank_statements WHERE ref_kode=?", (inv_kode,))
1272:         if bank_settlement_count > 0:
1273:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki mutasi bank (Bank Statement) aktif yang tertaut. Batalkan pelunasan Bank terlebih dahulu.")
1274: 
1275:         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
1276:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1277:         has_ppn_ledger = bool(_scalar(
1278:             c,
1279:             "SELECT 1 FROM tax_ledger_entries "
1280:             "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'purchase' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1281:             (inv_kode, current_branch),
1282:         ))
1283:         assert_commercial_tax_not_settled(
1284:             c,
1285:             current_branch,
1286:             no_dokumen=inv_kode,
1287:             tanggal=str(inv.get("tanggal") or ""),
1288:             has_ppn=has_ppn_ledger,
1289:             affects_umkm=False,
1290:         )
1291: 
1292:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — WS-2 Cascade Void of Auto-Movements, 2026-09-04]
1293:         # Guard Blok A removed because _void_movement_core cascade-voids movements and their auto-generated
1294:         # journals safely (void_journal). Blocking on the movement's own journal prevented any non-project invoice
1295:         # from being voided. Physical stock availability is strictly enforced by _void_movement_core and Guard Blok B.
1296: 
1297:         # ── GUARD BLOK B: Cek lot barang dari invoice sudah keluar gudang ──────
1298:         lots_already_out = _scalar(c,
1299:             """SELECT COUNT(*) FROM inv_movement_lines iml_out
1300:                JOIN inv_movements im_out ON im_out.kode = iml_out.header_kode
1301:                WHERE im_out.jenis IN ('OUT', 'TRANSFER')
1302:                  AND im_out.status = 'POSTED'
1303:                  AND iml_out.lot_id IN (
1304:                      SELECT iml_in.lot_id
1305:                      FROM inv_movement_lines iml_in
1306:                      JOIN inv_movements im_in ON im_in.kode = iml_in.header_kode
1307:                      WHERE im_in.ref_dokumen = ?
1308:                        AND iml_in.lot_id IS NOT NULL
1309:                  )""",
1310:             (f"INV-{inv_kode}",)
1311:         )
1312:         if lots_already_out > 0:
1313:             raise HTTPException(400,
1314:                 "Void gagal: sebagian atau seluruh barang dari invoice ini "
1315:                 "sudah dikeluarkan dari gudang. Void tidak dapat dilanjutkan."
1316:             )
1317: 
1318:         # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
1319:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
1320:         # otorisasi pemilik 2026-09-02] FIX pre-existing: urutan unwind HARUS
1321:         # LIFO (ghost OUT dibatalkan sebelum IN). Urutan lama (IN dulu) selalu
1322:         # gagal "stok tidak cukup untuk reversal" pada invoice ghost-movement
1323:         # proyek karena stok neto memang nol.
1324:         movements_to_void = rows(
1325:             c.execute(
1326:                 "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED' ORDER BY kode DESC",
1327:                 (f"INV-{inv_kode}",)
1328:             ).fetchall()
1329:         )
1330:         for mv in movements_to_void:
1331:             # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
1332:             # otorisasi pemilik 2026-09-02] FIX pre-existing crash: signature
1333:             # _void_movement_core kini mewajibkan branch_id (drift antar file
1334:             # frozen) — tanpa itu SEMUA void invoice ber-movement gagal TypeError.
1335:             _void_movement_core(
1336:                 c,
1337:                 movement_kode=mv["kode"],
1338:                 void_reason=f"Cascade void dari invoice {inv['kode']}", allow_source_cascade=True,
1339:                 branch_id=inv.get('branch_id', current_branch),
1340:                 void_by='system'
1341:             )
1342: 
1343:         # Void journal
1344:         rev_jnl_kode = ""
1345:         if inv['journal_kode']:
1346:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
1347: 
1348:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1349:         # Netralisir residu subledger pajak saat invoice di-void secara non-destructive (tanpa DELETE FROM).
1350:         tax_rows_reversed = reverse_tax_ledger_entries(
1351:             c,
1352:             modul_sumber_in=("purchase", "purchase_invoice", "purchase_invoice_wht"),
1353:             branch_id=inv.get('branch_id', current_branch),
1354:             no_dokumen=inv_kode,
1355:             reversal_ref=rev_jnl_kode or inv_kode,
1356:             created_by=actor,
1357:         )
1358: 
1359:         if tax_rows_reversed:
1360:             write_audit(
1361:                 c,
1362:                 table='tax_ledger_entries',
1363:                 record_id=inv_kode,
1364:                 action='INSERT',
1365:                 old_value={"reversed_entries": tax_rows_reversed, "reason": f"Cascade void invoice {inv_kode}"},
1366:                 user=actor
1367:             )
1368: 
1369:         now = get_current_time_str()
1370:         c.execute(
1371:             "UPDATE purchase_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
1372:             (TransactionStatus.VOID.value, now, actor, inv_kode)
1373:         )
1374:         write_audit(c, table='purchase_invoices', record_id=inv_kode, action='UPDATE', old_value=inv, user=actor)
1375: 
1376:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3, otorisasi
1377:         # pemilik 2026-09-02] LUNAK: PO yang ditaut invoice yang di-void terbuka
1378:         # kembali (CLOSED/PARTIAL → dihitung ulang dari konsumsi kumulatif).
1379:         if inv.get('po_kode'):
1380:             sync_po_status(c, inv['po_kode'])
1381:     return {"ok": True}
1382: 
```

## 3.4.k `routes/purchase_api.py` — `_create_payment_out_core`, `void_payment_out`, `get_payments_out`, `get_summary`
`routes/purchase_api.py` (L1513-L2145 dari 2715 baris)

```python
1513: def _create_payment_out_core(c, b: PaymentOutBody, actor: str):
1514:     check_period_lock(c, b.tanggal)
1515:     norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
1516:     nominal_total_sen = to_sen(b.nominal_total)
1517:     if nominal_total_sen <= 0:
1518:         raise HTTPException(400, "Nominal pembayaran harus > 0")
1519: 
1520:     if not b.lines:
1521:         raise HTTPException(400, "Minimal 1 baris alokasi (lines)")
1522: 
1523:     seen_invoice_kodes = set()
1524:     for line in b.lines:
1525:         clean_inv = (line.invoice_kode or '').strip()
1526:         if clean_inv:
1527:             norm_inv = clean_inv.upper()
1528:             if norm_inv in seen_invoice_kodes:
1529:                 raise HTTPException(
1530:                     400,
1531:                     f"Duplikasi invoice '{clean_inv}' dalam satu payload pembayaran tidak diizinkan."
1532:                 )
1533:             seen_invoice_kodes.add(norm_inv)
1534: 
1535:     if any(line.invoice_kode for line in b.lines) and not b.vendor_kode:
1536:         raise HTTPException(
1537:             400,
1538:             "Pembayaran invoice pembelian membutuhkan vendor_kode pada header.",
1539:         )
1540: 
1541:     branch_id = get_current_branch_id(c)
1542: 
1543:     pm = row(c.execute(
1544:         "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
1545:         (b.payment_method_kode,)
1546:     ).fetchone())
1547:     if not pm:
1548:         raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid")
1549: 
1550:     # MASTER CONTRACT: POTONG_DP dan KAS_KECIL adalah internal settlement.
1551:     # is_non_cash=1 berarti event payment-out ini tidak membuat mutasi rekening
1552:     # bank/kas baru; saldo yang dikredit berasal dari aset/subledger yang sudah
1553:     # terbentuk sebelumnya. Ini bukan klasifikasi jenis COA yang dikredit.
1554:     if b.payment_method_kode in {'POTONG_DP', 'KAS_KECIL'} and int(pm.get('is_non_cash') or 0) != 1:
1555:         raise HTTPException(
1556:             409,
1557:             f"Konfigurasi master '{b.payment_method_kode}' tidak valid: internal settlement wajib is_non_cash=1.",
1558:         )
1559: 
1560:     from core.numbering import generate_kode
1561:     pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal)
1562: 
1563:     docs_with_sisa = []
1564:     stored_bank_kode = None
1565: 
1566:     if b.payment_method_kode == 'POTONG_DP':
1567:         if not b.vendor_kode:
1568:             raise HTTPException(400, "Pembayaran POTONG_DP membutuhkan vendor_kode.")
1569:         if b.bank_account_kode or b.employee_kode or b.worker_kode:
1570:             raise HTTPException(400, "Pembayaran POTONG_DP tidak boleh mengisi akun bank, karyawan, atau pekerja.")
1571:         for line in b.lines:
1572:             if not line.invoice_kode or line.kasbon_kode:
1573:                 raise HTTPException(400, "Alokasi POTONG_DP hanya untuk invoice pembelian, bukan kasbon.")
1574: 
1575:         akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
1576:         c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")
1577: 
1578:         dp_balance_as_of_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=b.tanggal)
1579:         if dp_balance_as_of_sen <= 0 or nominal_total_sen > dp_balance_as_of_sen:
1580:             raise HTTPException(
1581:                 400,
1582:                 f"Saldo uang muka vendor per {b.tanggal} ({from_sen(dp_balance_as_of_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
1583:             )
1584:         dp_balance_total_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=None)
1585:         if dp_balance_total_sen <= 0 or nominal_total_sen > dp_balance_total_sen:
1586:             raise HTTPException(
1587:                 400,
1588:                 f"Total saldo uang muka vendor ({from_sen(dp_balance_total_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
1589:             )
1590: 
1591:         credit_line = JournalLine(
1592:             coa_kode=akun_um,
1593:             kredit=b.nominal_total,
1594:             keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
1595:             vendor_kode=b.vendor_kode
1596:         )
1597: 
1598:     elif b.payment_method_kode == 'KAS_KECIL':
1599:         if not (bool(b.employee_kode) ^ bool(b.worker_kode)):
1600:             raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan tepat satu pemegang: employee_kode ATAU worker_kode.")
1601:         if not b.vendor_kode:
1602:             raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan vendor_kode.")
1603:         for line in b.lines:
1604:             if not line.invoice_kode or line.kasbon_kode:
1605:                 raise HTTPException(400, "Alokasi pembayaran Kas Kecil hanya untuk tagihan pembelian.")
1606: 
1607:         pemegang_emp = b.employee_kode
1608:         pemegang_worker = b.worker_kode
1609:         person_type = 'EMPLOYEE' if pemegang_emp else 'WORKER'
1610:         person_kode = pemegang_emp if pemegang_emp else pemegang_worker
1611: 
1612:         c.lock_transaction_key(f"petty-cash-balance:{branch_id}:{person_type}:{person_kode}")
1613: 
1614:         akun_kk = require_setting(c, 'akun_kas_kecil', 'Kas Kecil')
1615:         credit_line = JournalLine(
1616:             coa_kode=akun_kk,
1617:             kredit=b.nominal_total,
1618:             keterangan=f"Pembayaran via Kas Kecil: {pay_kode}",
1619:             employee_kode=pemegang_emp,
1620:             worker_kode=pemegang_worker
1621:         )
1622: 
1623:         cond = "employee_kode=?" if pemegang_emp else "worker_kode=?"
1624:         open_docs = c.execute(f"""
1625:             SELECT index_id, nominal, tanggal 
1626:             FROM petty_cash 
1627:             WHERE {cond} 
1628:               AND tipe='KELUAR' 
1629:               AND status IN ('OUTSTANDING', 'PARTIAL') 
1630:               AND is_void=0
1631:               AND is_active=1
1632:               AND branch_id=?
1633:               AND tanggal <= ?
1634:             ORDER BY tanggal ASC, created_at ASC, index_id ASC
1635:         """, (person_kode, branch_id, b.tanggal)).fetchall()
1636: 
1637:         global_sisa = 0
1638:         for doc in open_docs:
1639:             dana_terpakai = _scalar(
1640:                 c,
1641:                 "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
1642:                 "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
1643:                 "WHERE pl.petty_cash_index_id=? "
1644:                 "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
1645:                 (doc['index_id'],),
1646:             )
1647:             doc_sisa = doc['nominal'] - dana_terpakai
1648:             if doc_sisa > 0:
1649:                 docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
1650:                 global_sisa += doc_sisa
1651: 
1652:         if nominal_total_sen > global_sisa:
1653:             raise HTTPException(
1654:                 400,
1655:                 f"Total pembayaran melebihi sisa dana kas kecil gabungan ({from_sen(global_sisa)})."
1656:             )
1657: 
1658:     else:
1659:         # Multi-Brankas (Kas Fisik) atau Bank
1660:         if b.payment_method_kode in ('CASH', 'TUNAI') and (b.settlement_coa_kode or '').strip():
1661:             cash_coa = b.settlement_coa_kode.strip()
1662:             assert_leaf_coa(c, cash_coa, "Akun Kas")
1663:             credit_coa = cash_coa
1664:             stored_bank_kode = None
1665:         else:
1666:             credit_coa = resolve_bank_coa(
1667:                 c, b.bank_account_kode, pm['akun_debet_default'], payment_method_kode=b.payment_method_kode
1668:             )
1669:             stored_bank_kode = b.bank_account_kode
1670: 
1671:         credit_line = JournalLine(
1672:             coa_kode=credit_coa,
1673:             kredit=b.nominal_total,
1674:             keterangan=f"Pembayaran Keluar {pay_kode}"
1675:         )
1676: 
1677:     # Validasi alokasi & invoice ownership (Finding X-04)
1678:     sum_alokasi_sen = 0
1679:     debit_lines = []
1680:     akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
1681: 
1682:     for line in b.lines:
1683:         alokasi_sen = to_sen(line.nominal_alokasi)
1684:         if alokasi_sen <= 0:
1685:             raise HTTPException(400, "Nominal alokasi baris harus > 0")
1686:         sum_alokasi_sen += alokasi_sen
1687: 
1688:         if line.invoice_kode:
1689:             clean_inv = line.invoice_kode.strip()
1690:             inv = row(c.execute(
1691:                 "SELECT kode, vendor_kode, branch_id, is_active, status, tanggal FROM purchase_invoices WHERE kode=?",
1692:                 (clean_inv,)
1693:             ).fetchone())
1694:             if not inv or inv.get('is_active', 1) != 1 or inv.get('branch_id', branch_id) != branch_id:
1695:                 raise HTTPException(400, f"Invoice '{clean_inv}' tidak valid atau bukan milik cabang aktif.")
1696:             if inv.get('status') == 'VOID':
1697:                 raise HTTPException(400, f"Invoice '{clean_inv}' telah di-void.")
1698:             if inv.get('vendor_kode') != b.vendor_kode:
1699:                 raise HTTPException(400, f"Invoice '{clean_inv}' milik vendor '{inv.get('vendor_kode')}', tidak cocok dengan vendor pembayaran '{b.vendor_kode}'.")
1700:             if inv.get('tanggal') and inv['tanggal'] > b.tanggal:
1701:                 raise HTTPException(
1702:                     400,
1703:                     f"Pelanggaran Kronologis (Cut-Off): Invoice '{clean_inv}' bertanggal {inv['tanggal']} tidak boleh dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
1704:                 )
1705: 
1706:             verify_invoice_outstanding(c, 'purchase_invoices', 'payment_out_lines', 'purchase_invoice_kode', clean_inv, alokasi_sen)
1707: 
1708:             debit_lines.append(
1709:                 JournalLine(
1710:                     coa_kode=akun_hutang,
1711:                     debit=line.nominal_alokasi,
1712:                     keterangan=f"Pelunasan {clean_inv}",
1713:                     vendor_kode=b.vendor_kode or inv.get('vendor_kode')
1714:                 )
1715:             )
1716:         elif line.kasbon_kode:
1717:             tipe_kasbon = 'TUKANG' if getattr(b, 'worker_kode', None) else 'KARYAWAN'
1718:             emp_k = getattr(b, 'employee_kode', None)
1719:             wrk_k = getattr(b, 'worker_kode', None)
1720:             kb = c.execute("SELECT tipe, employee_kode, worker_kode, tanggal FROM kasbon WHERE kode=?", (line.kasbon_kode,)).fetchone()
1721:             if kb:
1722:                 if kb["tipe"]:
1723:                     tipe_kasbon = kb["tipe"]
1724:                 if not emp_k and kb["employee_kode"]:
1725:                     emp_k = kb["employee_kode"]
1726:                 if not wrk_k and kb["worker_kode"]:
1727:                     wrk_k = kb["worker_kode"]
1728:                 if kb["tanggal"] and kb["tanggal"] > b.tanggal:
1729:                     raise HTTPException(
1730:                         400,
1731:                         f"Pelanggaran Kronologis (Cut-Off): Kasbon '{line.kasbon_kode}' bertanggal {kb['tanggal']} tidak boleh dicairkan/dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
1732:                     )
1733:             from payroll.services.kasbon_service import get_akun_kasbon_by_tipe
1734:             akun_kasbon = get_akun_kasbon_by_tipe(c, tipe_kasbon)
1735:             debit_lines.append(
1736:                 JournalLine(
1737:                     coa_kode=akun_kasbon,
1738:                     debit=line.nominal_alokasi,
1739:                     keterangan=f"Kasbon {line.kasbon_kode}",
1740:                     employee_kode=emp_k,
1741:                     worker_kode=wrk_k
1742:                 )
1743:             )
1744:         else:
1745:             raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode atau kasbon_kode")
1746: 
1747:     if sum_alokasi_sen != nominal_total_sen:
1748:         raise HTTPException(400, f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak sama dengan nominal bayar ({from_sen(nominal_total_sen)})")
1749: 
1750:     journal_lines = [credit_line] + debit_lines
1751: 
1752:     jnl_kode = write_journal(c, JournalPayload(
1753:         tanggal=b.tanggal,
1754:         no_dokumen=pay_kode,
1755:         modul=SystemModule.PURCHASE_PAYMENT,
1756:         keterangan=f"Payment Out: {b.keterangan}",
1757:         source_type='payment_out_header',
1758:         source_kode=pay_kode,
1759:         lines=journal_lines,
1760:         mata_uang_kode=b.mata_uang_kode,
1761:         kurs=b.kurs
1762:     ))
1763: 
1764:     clean_vendor = (b.vendor_kode or '').strip() or None
1765:     clean_employee = (b.employee_kode or '').strip() or None
1766:     clean_worker = (b.worker_kode or '').strip() or None
1767:     clean_bank = (stored_bank_kode or '').strip() or None
1768: 
1769:     # ==============================================================================
1770:     # [FROZEN SECTION OVERRIDE — Sunken Flaw #37 Fix: Explicit 'POSTED' status on payment_out_header]
1771:     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS (Celah: status tidak di-insert -> fallback DDL 'DRAFT'):
1772:     # c.execute(
1773:     #     "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, journal_kode, branch_id) "
1774:     #     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1775:     #     (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', jnl_kode, branch_id)
1776:     # )
1777:     # ==============================================================================
1778:     c.execute(
1779:         "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, status, journal_kode, branch_id) "
1780:         "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1781:         (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', 'POSTED', jnl_kode, branch_id)
1782:     )
1783: 
1784:     for idx, line in enumerate(b.lines, start=1):
1785:         alokasi_sen = to_sen(line.nominal_alokasi)
1786:         clean_inv = (line.invoice_kode or '').strip() or None
1787:         clean_kasbon = (line.kasbon_kode or '').strip() or None
1788:         c.execute(
1789:             "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, kasbon_kode, nominal_alokasi, keterangan, branch_id) "
1790:             "VALUES(?,?,?,?,?,?,?)",
1791:             (pay_kode, idx, clean_inv, clean_kasbon, alokasi_sen, line.keterangan, branch_id)
1792:         )
1793:         if clean_inv:
1794:             _update_invoice_status(c, clean_inv)
1795: 
1796:     # ── EKSEKUSI AUTO-DRAIN KAS KECIL (VIRTUAL PERTANGGUNGJAWABAN) ──
1797:     if b.payment_method_kode == 'KAS_KECIL':
1798:         remaining_alloc = nominal_total_sen
1799:         for doc in docs_with_sisa:
1800:             if remaining_alloc <= 0:
1801:                 break
1802: 
1803:             doc_sisa = doc['sisa']
1804:             alloc_amount = min(remaining_alloc, doc_sisa)
1805: 
1806:             max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
1807: 
1808:             # Insert virtual receipt representing this purchase payment
1809:             c.execute(
1810:                 "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
1811:                 "VALUES(?,?,?,?,?,?,?,?,?,?)",
1812:                 (doc['index_id'], max_id + 1, b.tanggal, pay_kode, f"Bayar Pembelian via Kas Kecil: {pay_kode}", alloc_amount, akun_hutang, None, None, '')
1813:             )
1814: 
1815:             # Update status
1816:             dana_terpakai_sebelumnya = doc['nominal'] - doc['sisa']
1817:             new_terpakai = dana_terpakai_sebelumnya + alloc_amount
1818:             status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
1819:             c.execute("UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?", (status, doc['index_id'], branch_id))
1820: 
1821:             remaining_alloc -= alloc_amount
1822:     # ────────────────────────────────────────────────────────────────
1823: 
1824:     # Audit Trail
1825:     write_audit(c, table='payment_out_header', record_id=pay_kode, action='INSERT', new_value=b.model_dump() if hasattr(b, "model_dump") else b.dict(), user=actor)
1826: 
1827:     return {"ok": True, "kode": pay_kode, "journal_kode": jnl_kode}
1828: 
1829: # [OVERRIDE FROZEN FUNCTION: void_payment_out — WS-3 Zero-Trust Actor Identity Purge]
1830: @router.delete("/purchase/payments-out/{pay_kode}")
1831: def void_payment_out(
1832:     pay_kode: str,
1833:     user: dict = Depends(get_current_user),
1834: ):
1835:     actor = user.get("username") if isinstance(user, dict) else None
1836:     if not actor:
1837:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1838:     with db() as c:
1839:         pay = row(c.execute("SELECT * FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone())
1840:         if not pay:
1841:             raise HTTPException(404, "Pembayaran tidak ditemukan")
1842:         if pay['status'] == 'VOID':
1843:             raise HTTPException(400, "Pembayaran sudah di-void")
1844: 
1845:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1846:         current_branch = get_current_branch_id(c)
1847:         if pay.get('branch_id', current_branch) != current_branch:
1848:             raise HTTPException(
1849:                 403,
1850:                 "Otorisasi ditolak. Pembayaran ini milik cabang lain dan tidak dapat di-void dari node ini."
1851:             )
1852:         # ────────────────────────────────────────────────────────────────────
1853: 
1854:         # ── GUARD: Domain Isolation Barrier (PUR-04 / Flaw #10 Domain Leakage) ──
1855:         # Mencegah pembatalan silang untuk dokumen Payroll Tenaga Kerja / Gaji dari modul Pembelian.
1856:         has_payroll_lines = bool(_scalar(
1857:             c,
1858:             "SELECT 1 FROM payroll_payment_lines WHERE header_kode=? LIMIT 1",
1859:             (pay_kode,)
1860:         ))
1861:         has_ap_lines = bool(_scalar(
1862:             c,
1863:             "SELECT 1 FROM payment_out_lines WHERE header_kode=? LIMIT 1",
1864:             (pay_kode,)
1865:         ))
1866:         is_ap_payment = bool((pay.get('vendor_kode') or '').strip()) or has_ap_lines
1867:         is_payroll = has_payroll_lines or (bool(pay.get('worker_kode')) and not is_ap_payment)
1868:         if is_payroll:
1869:             raise HTTPException(
1870:                 400,
1871:                 "Dokumen ini adalah bukti pembayaran Payroll / Upah Tenaga Kerja dan tidak dapat dibatalkan dari modul Pembelian."
1872:             )
1873:         # ────────────────────────────────────────────────────────────────────
1874: 
1875:         if pay['status'] != 'DRAFT':
1876:             check_period_lock(c, pay['tanggal'])
1877: 
1878:         # KAS_KECIL fail-closed preflight. Semua invariants subledger diperiksa
1879:         # sebelum journal reversal atau perubahan status header dilakukan.
1880:         kas_kecil_original_lines = []
1881:         if pay['payment_method_kode'] == 'KAS_KECIL':
1882:             if not pay.get('journal_kode'):
1883:                 raise HTTPException(409, "Void KAS_KECIL ditolak: jurnal sumber tidak ditemukan.")
1884: 
1885:             kas_kecil_original_lines = rows(c.execute(
1886:                 "SELECT pcl.* FROM petty_cash_lines pcl "
1887:                 "JOIN petty_cash pc ON pc.index_id=pcl.petty_cash_index_id "
1888:                 "WHERE pcl.no_nota=? AND pc.branch_id=? "
1889:                 "ORDER BY pcl.petty_cash_index_id, pcl.id",
1890:                 (pay_kode, current_branch),
1891:             ).fetchall())
1892:             if not kas_kecil_original_lines:
1893:                 raise HTTPException(
1894:                     409,
1895:                     "Void KAS_KECIL ditolak: baris subledger sumber tidak ditemukan; GL dan header tidak diubah.",
1896:                 )
1897: 
1898:             if any(int(line['nominal']) <= 0 for line in kas_kecil_original_lines):
1899:                 raise HTTPException(
1900:                     409,
1901:                     "Void KAS_KECIL ditolak: nominal baris subledger sumber tidak valid.",
1902:                 )
1903: 
1904:             subledger_total = sum(int(line['nominal']) for line in kas_kecil_original_lines)
1905:             if subledger_total != int(pay['nominal_total']):
1906:                 raise HTTPException(
1907:                     409,
1908:                     f"Void KAS_KECIL ditolak: total subledger ({subledger_total}) tidak sama dengan pembayaran ({int(pay['nominal_total'])}).",
1909:                 )
1910: 
1911:             existing_reversal = _scalar(
1912:                 c,
1913:                 "SELECT COUNT(*) FROM petty_cash_lines pcl "
1914:                 "JOIN petty_cash pc ON pc.index_id=pcl.petty_cash_index_id "
1915:                 "WHERE pcl.no_nota=? AND pc.branch_id=?",
1916:                 (f"REV-{pay_kode}", current_branch),
1917:             )
1918:             if int(existing_reversal or 0) > 0:
1919:                 raise HTTPException(
1920:                     409,
1921:                     "Void KAS_KECIL ditolak: reversal subledger sudah ada sementara header belum VOID.",
1922:                 )
1923: 
1924:         # ── SOLUSI-1: UNCLAIM BANK STATEMENT SEBELUM void_journal ──────────────────────
1925:         # [ANTI-SUNKEN-FLAW] URUTAN KRITIS: unclaim_bank_statement WAJIB dipanggil
1926:         # SEBELUM void_journal. Alasan: void_journal memiliki guard rekonsiliasi yang
1927:         # memblokir void jika bank_statement masih berstatus POSTED dengan ref_kode
1928:         # yang cocok (= pay_kode = journal.no_dokumen). Jika unclaim dilakukan setelah,
1929:         # guard tersebut salah mengenali ini sebagai rekonsiliasi bank dan menolak void.
1930:         jnl_kode = pay.get('journal_kode') or ''
1931:         finalized_bs = c.execute(
1932:             "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
1933:             "FROM bank_statements bs "
1934:             "JOIN bank_reconciliation_header brh "
1935:             "  ON brh.account_id = bs.account_id "
1936:             " AND brh.periode = substr(bs.tanggal, 1, 7) "
1937:             " AND brh.branch_id = bs.branch_id "
1938:             "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
1939:             "  AND ((bs.ref_module = 'payment_out_header' AND bs.ref_kode = ?) "
1940:             "       OR (? <> '' AND bs.ref_module = 'journal' AND bs.ref_kode = ?)) "
1941:             "LIMIT 1",
1942:             (current_branch, pay_kode, jnl_kode, jnl_kode),
1943:         ).fetchone()
1944:         if finalized_bs:
1945:             raise HTTPException(
1946:                 409,
1947:                 f"Tidak dapat membatalkan pembayaran {pay_kode}: mutasi bank '{finalized_bs['index_id']}' "
1948:                 f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi."
1949:             )
1950: 
1951:         if pay['journal_kode']:
1952:             is_voided = _scalar(c, "SELECT kode FROM journal_header WHERE reversal_of_kode=?", (pay['journal_kode'],))
1953:             if is_voided:
1954:                 raise HTTPException(400, "Pembayaran sudah di-void")
1955: 
1956:         unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)
1957:         # ─────────────────────────────────────────────────────────────────────────────────
1958: 
1959:         if pay['journal_kode']:
1960:             matched_jnl_bs = c.execute(
1961:                 "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
1962:                 (pay['journal_kode'], current_branch),
1963:             ).fetchone()
1964:             if unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode']) and matched_jnl_bs:
1965:                 c.execute(
1966:                     "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
1967:                     (matched_jnl_bs["index_id"], current_branch),
1968:                 )
1969:             from core.journal_service import void_journal
1970:             void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment out {pay_kode}", void_by=actor)
1971:         
1972:         c.execute("UPDATE payment_out_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
1973:         
1974:         # ── VOID KAS KECIL AUTO-DRAIN (IF APPLICABLE) ──
1975:         if pay['payment_method_kode'] == 'KAS_KECIL':
1976:             # Append-only subledger: baris pemakaian asli tidak boleh dihapus.
1977:             # Pembatalan direkam sebagai baris kontra dengan nominal negatif dan
1978:             # nomor bukti REV-<payment>, sehingga asal reversal dapat ditelusuri
1979:             # tanpa kolom baru atau perubahan migrations/runner.py.
1980:             original_lines = kas_kecil_original_lines
1981:             affected_doc_ids = sorted({line['petty_cash_index_id'] for line in original_lines})
1982: 
1983:             for original in original_lines:
1984:                 idx_id = original['petty_cash_index_id']
1985:                 max_id = _scalar(
1986:                     c,
1987:                     "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?",
1988:                     (idx_id,),
1989:                 )
1990:                 c.execute(
1991:                     "INSERT INTO petty_cash_lines("
1992:                     "petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, "
1993:                     "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by"
1994:                     ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
1995:                     (
1996:                         idx_id,
1997:                         max_id + 1,
1998:                         original['tanggal_nota'],
1999:                         f"REV-{pay_kode}",
2000:                         f"Reversal void pembayaran Kas Kecil {pay_kode}",
2001:                         -int(original['nominal']),
2002:                         original['coa_kode'],
2003:                         original.get('cost_center'),
2004:                         original.get('rab_komponen_kode'),
2005:                         original.get('rab_ref_meta') or '',
2006:                         user.get('username') or 'system',  # [OVERRIDE bagian 10] identitas dari auth dependency
2007:                     ),
2008:                 )
2009: 
2010:             # Status dokumen selalu diturunkan kembali dari jumlah baris bertanda.
2011:             for idx_id in affected_doc_ids:
2012:                 doc = row(c.execute(
2013:                     "SELECT nominal FROM petty_cash WHERE index_id=? AND branch_id=?",
2014:                     (idx_id, current_branch),
2015:                 ).fetchone())
2016:                 terpakai = int(_scalar(
2017:                     c,
2018:                     "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
2019:                     "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
2020:                     "WHERE pl.petty_cash_index_id=? "
2021:                     "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
2022:                     (idx_id,),
2023:                 ) or 0)
2024:                 if terpakai < 0:
2025:                     raise HTTPException(409, f"Saldo pemakaian kas kecil '{idx_id}' menjadi negatif; void dibatalkan.")
2026:                 if terpakai == 0:
2027:                     status = TransactionStatus.OUTSTANDING.value
2028:                 elif terpakai >= int(doc['nominal']):
2029:                     status = TransactionStatus.LUNAS.value
2030:                 else:
2031:                     status = TransactionStatus.PARTIAL.value
2032:                 c.execute(
2033:                     "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?",
2034:                     (status, idx_id, current_branch),
2035:                 )
2036:         # ────────────────────────────────────────────────
2037: 
2038:         lines = rows(c.execute("SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode=?", (pay_kode,)).fetchall())
2039:         for line in lines:
2040:             inv_kode_ref = line['purchase_invoice_kode']
2041:             if inv_kode_ref:
2042:                 c.execute(
2043:                     "UPDATE purchase_invoices SET link_01=NULL WHERE kode=? AND link_01=?",
2044:                     (inv_kode_ref, pay_kode),
2045:                 )
2046:                 _update_invoice_status(c, inv_kode_ref)
2047:         
2048:         write_audit(c, table='payment_out_header', record_id=pay_kode, action='UPDATE', old_value=pay, user=actor)
2049:     
2050:     return {"ok": True}
2051: 
2052: @router.get("/purchase/payments-out")
2053: def get_payments_out(
2054:     vendor_kode: Optional[str] = None,
2055:     status: Optional[str] = None,
2056:     periode: Optional[str] = None,
2057: ):
2058:     wheres = []
2059:     params = []
2060:     if vendor_kode:
2061:         wheres.append("p.vendor_kode=?")
2062:         params.append(vendor_kode)
2063:     if status:
2064:         wheres.append("p.status=?")
2065:         params.append(status)
2066:     if periode:
2067:         wheres.append("p.tanggal LIKE ?")
2068:         params.append(f"{periode}%")
2069:     elif not vendor_kode and not status:
2070:         # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
2071:         cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
2072:         wheres.append("p.tanggal >= ?")
2073:         params.append(cutoff)
2074: 
2075:     with db() as c:
2076:         # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
2077:         # Pembayaran hutang terisolasi per cabang aktif node.
2078:         wheres.append("p.branch_id=?")
2079:         params.append(get_current_branch_id(c))
2080: 
2081:         # [DOMAIN ISOLATION GUARD: PUR-04 / Flaw #10 Domain Leakage]
2082:         # Hanya tampilkan pengeluaran yang terikat pada domain Pembelian (Vendor / Faktur Pembelian).
2083:         # Mencegah pengeluaran Payroll (Upah Tukang / Gaji Karyawan) atau Kasbon murni bocor ke register Pembelian.
2084:         wheres.append(
2085:             "(p.vendor_kode IS NOT NULL OR EXISTS ("
2086:             "SELECT 1 FROM payment_out_lines pol "
2087:             "WHERE pol.header_kode = p.kode AND pol.purchase_invoice_kode IS NOT NULL))"
2088:         )
2089: 
2090:         where_clause = f"WHERE {' AND '.join(wheres)}" if wheres else ""
2091:         data = rows(c.execute(
2092:             f"SELECT p.*, v.nama as vendor_nama, "
2093:             f"COALESCE(pm.label, p.payment_method_kode) as payment_method_label, "
2094:             f"(SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode = p.kode AND purchase_invoice_kode IS NOT NULL ORDER BY id ASC LIMIT 1) as first_invoice_kode, "
2095:             f"(SELECT COUNT(DISTINCT purchase_invoice_kode) FROM payment_out_lines WHERE header_kode = p.kode AND purchase_invoice_kode IS NOT NULL) as invoice_count "
2096:             f"FROM payment_out_header p "
2097:             f"LEFT JOIN vendors v ON p.vendor_kode=v.kode "
2098:             f"LEFT JOIN payment_methods pm ON p.payment_method_kode=pm.kode "
2099:             f"{where_clause} ORDER BY p.tanggal DESC, p.kode DESC LIMIT 500",
2100:             params
2101:         ).fetchall())
2102:     for d in data:
2103:         d['nominal_total'] = _money_response(d['nominal_total'])
2104:     return data
2105: 
2106: # ── VENDOR DP BALANCE ─────────────────────────────────────────────────────────
2107: 
2108: # ── SUMMARY ───────────────────────────────────────────────────────────────────
2109: 
2110: @router.get("/purchase/summary")
2111: def get_summary():
2112:     with db() as c:
2113:         branch_id = get_current_branch_id(c)
2114:         outstanding = _scalar(c,
2115:             f"SELECT COALESCE(SUM(total),0) FROM purchase_invoices WHERE status='{TransactionStatus.OUTSTANDING.value}' AND branch_id=?", (branch_id,)
2116:         )
2117:         partial = _scalar(c,
2118:             f"SELECT COALESCE(SUM(total),0) FROM purchase_invoices WHERE status='{TransactionStatus.PARTIAL.value}' AND branch_id=?", (branch_id,)
2119:         )
2120:         total_paid_amount = _scalar(c,
2121:             "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
2122:             "JOIN payment_out_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
2123:             "WHERE pl.purchase_invoice_kode IS NOT NULL AND ph.branch_id=?", (branch_id,)
2124:         )
2125:         # Sisa hutang partial = total partial invoices - payments on those invoices
2126:         partial_paid = _scalar(c,
2127:             "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
2128:             "JOIN payment_out_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
2129:             "JOIN purchase_invoices pi ON pl.purchase_invoice_kode=pi.kode "
2130:             f"WHERE pi.status='{TransactionStatus.PARTIAL.value}' AND pi.branch_id=? AND ph.branch_id=?", (branch_id, branch_id)
2131:         )
2132:         count_outstanding = _scalar(c,
2133:             f"SELECT COUNT(*) FROM purchase_invoices WHERE status='{TransactionStatus.OUTSTANDING.value}' AND branch_id=?", (branch_id,)
2134:         )
2135:         count_partial = _scalar(c,
2136:             f"SELECT COUNT(*) FROM purchase_invoices WHERE status='{TransactionStatus.PARTIAL.value}' AND branch_id=?", (branch_id,)
2137:         )
2138:     return {
2139:         "total_hutang": _money_response(outstanding + partial - partial_paid),
2140:         "outstanding": _money_response(outstanding),
2141:         "partial": _money_response(partial - partial_paid),
2142:         "count_outstanding": count_outstanding,
2143:         "count_partial": count_partial,
2144:     }
2145: 
```

## 3.4.l `routes/purchase_api.py` — `create_instant_cash`
`routes/purchase_api.py` (L2149-L2715 dari 2715 baris)

```python
2149: @router.post("/purchase/instant-cash")
2150: def create_instant_cash(
2151:     b: InstantCashBody,
2152:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
2153:     user: Optional[dict] = Depends(get_current_user),
2154: ):
2155:     if not b.lines:
2156:         raise HTTPException(400, "Minimal 1 baris item")
2157:     if not b.ref_bank_index:
2158:         raise HTTPException(400, "ref_bank_index wajib diisi")
2159: 
2160:     with db() as c:
2161:         def _do_action():
2162:             actor = user.get("username") if isinstance(user, dict) else "system"
2163:             tgl_faktur = (b.tanggal or '').strip()
2164:             tgl_bayar = (b.tanggal_bayar or '').strip()
2165:             if not tgl_bayar or tgl_bayar < tgl_faktur:
2166:                 raise HTTPException(
2167:                     400,
2168:                     f"Pelanggaran Kronologis (Cut-Off): Tanggal pembayaran ({tgl_bayar or '-'}) tidak boleh lebih awal dari tanggal faktur ({tgl_faktur})."
2169:                 )
2170:             check_period_lock(c, b.tanggal)
2171:             if b.tanggal_bayar and b.tanggal_bayar != b.tanggal:
2172:                 check_period_lock(c, b.tanggal_bayar)
2173:             norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
2174:             current_branch = get_current_branch_id(c)
2175:             from core.settings import get_head_branch_id
2176:             head_branch = get_head_branch_id(c)
2177:             _assert_instant_cash_bank_payment_method(c, b.payment_method_kode, current_branch, head_branch)
2178: 
2179:             # [OVERRIDE FROZEN FILE: create_instant_cash — T-05 K-08: Kepatuhan inv_enabled & lokasi]
2180:             inv_enabled = is_inventory_enabled(c)
2181:             effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None
2182: 
2183:             # ── STEP A: Validasi sebelum tulis DB ─────────────────────────────────
2184:             try:
2185:                 validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
2186:                 validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
2187:             except ValueError as ve:
2188:                 raise HTTPException(422, str(ve))
2189: 
2190:             cost_centers_to_check = set()
2191:             if b.cost_center:
2192:                 cost_centers_to_check.add(b.cost_center)
2193:             for line in b.lines:
2194:                 if line.cost_center:
2195:                     cost_centers_to_check.add(line.cost_center)
2196:             for cc_kode in cost_centers_to_check:
2197:                 # ==============================================================================
2198:                 # [CONSOLIDATED TO core.settings.assert_active_cost_center]
2199:                 # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2200:                 # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
2201:                 # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
2202:                 #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
2203:                 # ==============================================================================
2204:                 assert_active_cost_center(c, cc_kode, context="Transaksi biaya")
2205: 
2206:             vnd = row(c.execute(
2207:                 "SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1",
2208:                 (b.vendor_kode,)
2209:             ).fetchone())
2210:             if not vnd:
2211:                 raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan atau tidak aktif")
2212:             vendor_npwp = vnd.get('npwp', '')
2213: 
2214:             # ==============================================================================
2215:             # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
2216:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2217:             # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
2218:             # if npwp_required == '1' and not vendor_npwp:
2219:             #     raise HTTPException(
2220:             #         400,
2221:             #         f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
2222:             #     )
2223:             # ==============================================================================
2224:             assert_partner_tax_compliance(c, 'vendor', b.vendor_kode, vendor_npwp)
2225: 
2226:             company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)
2227: 
2228:             # ── STEP B: Hitung pajak & total ──────────────────────────────────────────
2229:             total_before_tax = 0
2230:             total_ppn_sen = 0
2231:             total_pb1_sen = 0
2232:             total_pph_sen = 0
2233:             total_tax = 0
2234:             total_diskon_sen = 0
2235:             prepared_lines = []
2236: 
2237:             for i, line in enumerate(b.lines):
2238:                 if not line.cost_center:
2239:                     line.cost_center = b.cost_center
2240:                 if not line.keterangan:
2241:                     line.keterangan = b.keterangan
2242: 
2243:                 # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
2244:                 item_kode = (line.inv_item_kode or '').strip()
2245:                 if not item_kode:
2246:                     raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")
2247: 
2248:                 item_data = row(c.execute(
2249:                     "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
2250:                     (item_kode,)
2251:                 ).fetchone())
2252:                 if not item_data:
2253:                     raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")
2254: 
2255:                 line.inv_item_kode = item_kode
2256: 
2257:                 # Smart COA Auto-Resolve & Guard Override (Strict Single Truth & Foreign Key Safety)
2258:                 line.coa_kode = _resolve_and_validate_purchase_line_coa(
2259:                     c,
2260:                     line,
2261:                     line_idx=i + 1,
2262:                     header_cost_center=b.cost_center,
2263:                     item_data=item_data,
2264:                     item_kode=item_kode,
2265:                     inv_enabled=inv_enabled,
2266:                 )
2267: 
2268:                 nom_sen = to_sen(line.nominal)
2269:                 diskon_sen = to_sen(line.nominal_diskon or 0)
2270:                 net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
2271:                     _prepare_purchase_line_amounts_and_taxes(
2272:                         c,
2273:                         line_idx=i + 1,
2274:                         nom_sen=nom_sen,
2275:                         diskon_sen=diskon_sen,
2276:                         taxes=line.taxes,
2277:                         tanggal=b.tanggal,
2278:                         vendor_kode=b.vendor_kode,
2279:                         vendor_is_pkp=vnd.get('is_pkp'),
2280:                     )
2281:                 )
2282:                 total_ppn_sen += line_ppn_sen
2283:                 total_pb1_sen += line_pb1_sen
2284:                 total_pph_sen += line_pph_sen
2285: 
2286:                 total_before_tax += net_sen
2287:                 total_diskon_sen += diskon_sen
2288:                 total_tax += line_tax_sen
2289:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
2290: 
2291:             total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
2292:             if total <= 0:
2293:                 raise HTTPException(
2294:                     400,
2295:                     "Total invoice setelah diskon dan pajak harus lebih besar dari 0"
2296:                 )
2297: 
2298:             # ── STEP B2: Centralized Bank Claim (Single Gatekeeper) ───────────────────
2299:             pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal_bayar)
2300:             bs_row = verify_and_claim_bank_statement(
2301:                 c,
2302:                 index_id=b.ref_bank_index,
2303:                 ref_module='payment_out_header',
2304:                 ref_kode=pay_kode,
2305:                 nominal_sen=total,
2306:                 arah='DB',
2307:             )
2308:             bank_coa = bs_row['coa_kode']
2309:             bank_account_kode = bs_row['bank_account_kode']
2310: 
2311:             # ── STEP C: INSERT purchase_invoices (status LUNAS) ───────────────────────
2312:             inv_kode = b.no_invoice.strip()
2313:             if not inv_kode:
2314:                 inv_kode = generate_kode(c, 'purchase_invoice', transaction_date=b.tanggal)
2315: 
2316:             # ==============================================================================
2317:             # [CONSOLIDATED TO core.time_helper.calculate_due_date]
2318:             # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2319:             # b.tanggal_jatuh langsung dipassing ke INSERT INTO purchase_invoices
2320:             # ==============================================================================
2321:             tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, vnd.get('payment_term_kode'))
2322: 
2323:             c.execute(
2324:                 "INSERT INTO purchase_invoices"
2325:                 "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
2326:                 "mata_uang_kode, kurs, "
2327:                 "total_before_tax, total_tax, total, status, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
2328:                 "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
2329:                 "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
2330:                 (
2331:                     inv_kode,
2332:                     b.tanggal,
2333:                     tanggal_jatuh,
2334:                     b.vendor_kode,
2335:                     b.cost_center,
2336:                     b.mata_uang_kode or 'IDR',
2337:                     str(b.kurs or '1.00'),
2338:                     total_before_tax,
2339:                     total_tax,
2340:                     total,
2341:                     TransactionStatus.LUNAS.value,
2342:                     b.keterangan,
2343:                     b.no_surat_jalan or '',
2344:                     b.no_ref_eksternal or '',
2345:                     b.no_faktur_pajak or '',
2346:                     effective_location_kode,
2347:                     b.nota_fisik_status,
2348:                     b.nota_fisik_catatan,
2349:                     b.po_kode,
2350:                     get_current_branch_id(c),
2351:                 )
2352:             )
2353: 
2354:             # ── STEP D: INSERT purchase_invoice_lines & INV Auto-Movement ─────────────
2355:             for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data) in enumerate(prepared_lines, start=1):
2356:                 c.execute(
2357:                     "INSERT INTO purchase_invoice_lines"
2358:                     "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, branch_id) "
2359:                     "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
2360:                     (
2361:                         inv_kode,
2362:                         index,
2363:                         line.coa_kode,
2364:                         line.cost_center,
2365:                         nom_sen,
2366:                         diskon_sen,
2367:                         line.diskon_id,
2368:                         line.keterangan,
2369:                         line.inv_item_kode,
2370:                         line.lot_id,
2371:                         line.qty,
2372:                         line.satuan,
2373:                         line.rab_komponen_kode,
2374:                         line.rab_ref_meta,
2375:                         get_current_branch_id(c),
2376:                     )
2377:                 )
2378:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2379:                     c.execute(
2380:                         "INSERT INTO purchase_invoice_line_taxes"
2381:                         "(invoice_kode, line_id, tax_rate_kode, tax_nominal) "
2382:                         "VALUES(?, ?, ?, ?)",
2383:                         (inv_kode, index, tax_id_val, t_sen)
2384:                     )
2385: 
2386:                 # --- INV auto-movement (jenis=IN) & Valuasi PSAK 14 ---
2387:                 if is_inventory_enabled(c) and line.inv_item_kode is not None and item_data and item_data.get('jenis') != 'JASA':
2388:                     # ==============================================================================
2389:                     # [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
2390:                     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
2391:                     # item = item_data
2392:                     # qty_in = line.qty or 0
2393:                     # net_sen = nom_sen - diskon_sen
2394:                     # absorb_sen = sum(t for _tk, t, _tr in line_taxes if _tr['jenis'] == 'PPN') if not company_is_pkp else 0
2395:                     # total_line = net_sen + absorb_sen
2396:                     # harga_satuan = int(round(total_line / qty_in)) if qty_in > 0 else 0
2397:                     # if not line.cost_center:
2398:                     #     apply_receipt(
2399:                     #         c,
2400:                     #         item_kode=item["kode"],
2401:                     #         branch_id=get_current_branch_id(c),
2402:                     #         qty=qty_in,
2403:                     #         total_cost_sen=total_line,
2404:                     #     )
2405:                     # coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
2406:                     # if not coa_persediaan or not coa_hpp:
2407:                     #     raise HTTPException(400, "COA inventori belum dikonfigurasi")
2408:                     # now_str = get_current_time_str()
2409:                     # no_mv = generate_kode(c, "inv_movement", transaction_date=b.tanggal)
2410:                     # c.execute(
2411:                     #     """INSERT INTO inv_movements
2412:                     #            (kode, tgl_transaksi, jenis,
2413:                     #             ref_dokumen, status, cost_center,
2414:                     #             keterangan, location_kode, created_at, created_by, branch_id)
2415:                     #        VALUES (?, ?, 'IN', ?, 'POSTED', ?,
2416:                     #                ?, ?, ?, 'system', ?)""",
2417:                     #     (no_mv, b.tanggal,
2418:                     #      f"INV-{inv_kode}",
2419:                     #      line.cost_center or b.cost_center or None,
2420:                     #      f"Auto dari instant cash {inv_kode}", b.location_kode,
2421:                     #      now_str, get_current_branch_id(c))
2422:                     # )
2423:                     # c.execute(
2424:                     #     """INSERT INTO inv_movement_lines
2425:                     #            (header_kode, id, inv_item_kode, lot_id,
2426:                     #             qty, harga_satuan, total, keterangan, branch_id)
2427:                     #        VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
2428:                     #     (no_mv, index, item["kode"], line.lot_id,
2429:                     #      qty_in, harga_satuan, total_line, get_current_branch_id(c))
2430:                     # )
2431:                     # c.execute(
2432:                     #     "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?) "
2433:                     #     "ON CONFLICT(inv_item_kode, location_kode, branch_id) DO UPDATE SET stok_qty = stok_qty + ?",
2434:                     #     (item["kode"], b.location_kode, get_current_branch_id(c), qty_in, qty_in)
2435:                     # )
2436:                     # if line.lot_id is not None:
2437:                     #     c.execute(
2438:                     #         "UPDATE inv_lots SET qty_sisa = qty_sisa + ? WHERE id = ?",
2439:                     #         (qty_in, line.lot_id)
2440:                     #     )
2441:                     # cc_val = line.cost_center
2442:                     # if not cc_val:
2443:                     #     write_journal(c, JournalPayload(
2444:                     #         tanggal      = b.tanggal,
2445:                     #         no_dokumen   = no_mv,
2446:                     #         modul        = SystemModule.INVENTORY,
2447:                     #         keterangan   = f"Auto movement IN dari invoice {inv_kode}",
2448:                     #         cost_center  = '',
2449:                     #         source_type  = 'inv_movements',
2450:                     #         source_kode  = no_mv,
2451:                     #         lines        = [
2452:                     #             JournalLine(coa_kode=coa_persediaan, debit=from_sen(total_line), keterangan=f"Persediaan Masuk: INV-{inv_kode}"),
2453:                     #             JournalLine(coa_kode=coa_hpp, kredit=from_sen(total_line), keterangan=f"HPP Persediaan Masuk: INV-{inv_kode}"),
2454:                     #         ]
2455:                     #     ))
2456:                     # else:
2457:                     #     no_mv_out = generate_kode(c, "inv_movement", transaction_date=b.tanggal)
2458:                     #     c.execute(
2459:                     #         """INSERT INTO inv_movements
2460:                     #                (kode, tgl_transaksi, jenis,
2461:                     #                 ref_dokumen, status, cost_center,
2462:                     #                 keterangan, location_kode, created_at, created_by, branch_id)
2463:                     #            VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
2464:                     #                    ?, ?, ?, 'system', ?)""",
2465:                     #         (no_mv_out, b.tanggal,
2466:                     #          f"INV-{inv_kode}", cc_val,
2467:                     #          f"Auto issue ke Proyek {cc_val} (Ghost)", b.location_kode,
2468:                     #          now_str, get_current_branch_id(c))
2469:                     #     )
2470:                     #     c.execute(
2471:                     #         """INSERT INTO inv_movement_lines
2472:                     #                (header_kode, id, inv_item_kode, lot_id,
2473:                     #                 qty, harga_satuan, total, keterangan, branch_id)
2474:                     #            VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
2475:                     #         (no_mv_out, index, item["kode"], line.lot_id,
2476:                     #          qty_in, harga_satuan, total_line, get_current_branch_id(c))
2477:                     #     )
2478:                     #     c.execute(
2479:                     #         "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
2480:                     #         "WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
2481:                     #         (qty_in, item["kode"], b.location_kode, get_current_branch_id(c))
2482:                     #     )
2483:                     #     if line.lot_id is not None:
2484:                     #         c.execute(
2485:                     #             "UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ?",
2486:                     #             (qty_in, line.lot_id)
2487:                     #         )
2488:                     # ==============================================================================
2489:                     execute_invoice_inventory_flow(
2490:                         c,
2491:                         direction='IN',
2492:                         invoice_kode=inv_kode,
2493:                         tanggal=b.tanggal,
2494:                         location_kode=effective_location_kode,
2495:                         lines_data=[{
2496:                             "line_id": index,
2497:                             "inv_item_kode": line.inv_item_kode,
2498:                             "qty": line.qty or 0,
2499:                             "lot_id": line.lot_id,
2500:                             "cost_center": line.cost_center,
2501:                             "nom_sen": nom_sen,
2502:                             "diskon_sen": diskon_sen,
2503:                             "line_taxes": line_taxes,
2504:                             "company_is_pkp": company_is_pkp,
2505:                             "item_data": item_data,
2506:                             "header_cost_center": b.cost_center,
2507:                         }],
2508:                         actor='system'
2509:                     )
2510:                 # --- end INV auto-movement ---
2511: 
2512:             # ── STEP E: GL Journal pembelian (DR Beban+PPN / CR Hutang + tax helper WHT) ──────────
2513:             akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
2514:             jnl_lines_inv = []
2515: 
2516:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
2517:                 net_sen = nom_sen - diskon_sen
2518:                 absorb_sen = 0
2519:                 tax_jnl = []
2520:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2521:                     if t_sen > 0 and tax_rate_obj:
2522:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
2523:                         if tax_nature == 'PPN' and not company_is_pkp:
2524:                             absorb_sen += t_sen
2525:                             continue
2526:                         if tax_nature == 'PB1':
2527:                             absorb_sen += t_sen
2528:                             continue
2529:                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)
2530:                         if tax_nature == 'PPN':
2531:                             tax_jnl.append(JournalLine(
2532:                                 coa_kode=tax_coa,
2533:                                 debit=from_sen(t_sen),
2534:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
2535:                                 vendor_kode=b.vendor_kode,
2536:                             ))
2537:                         else:
2538:                             tax_jnl.append(JournalLine(
2539:                                 coa_kode=tax_coa,
2540:                                 kredit=from_sen(t_sen),
2541:                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
2542:                                 vendor_kode=b.vendor_kode,
2543:                             ))
2544:                 jnl_lines_inv.append(JournalLine(
2545:                     coa_kode=line.coa_kode,
2546:                     debit=from_sen(net_sen + absorb_sen),
2547:                     keterangan=line.keterangan or b.keterangan,
2548:                     cost_center=line.cost_center,
2549:                     vendor_kode=b.vendor_kode,
2550:                 ))
2551:                 jnl_lines_inv.extend(tax_jnl)
2552: 
2553:             ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
2554:             jnl_lines_inv.append(JournalLine(
2555:                 coa_kode=akun_hutang,
2556:                 kredit=from_sen(ap_credit_sen),
2557:                 keterangan=f"Hutang: {inv_kode}",
2558:                 vendor_kode=b.vendor_kode,
2559:             ))
2560: 
2561:             check_lines_inv = [
2562:                 {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
2563:                 for l in jnl_lines_inv
2564:             ]
2565:             if not verify_journal_balance(check_lines_inv):
2566:                 raise HTTPException(400, "Jurnal purchase instant tidak seimbang sebelum posting.")
2567: 
2568:             jnl_kode_inv = write_journal(c, JournalPayload(
2569:                 tanggal=b.tanggal,
2570:                 no_dokumen=inv_kode,
2571:                 modul=SystemModule.PURCHASE,
2572:                 keterangan=f"Invoice Tunai {inv_kode} - {b.vendor_kode}",
2573:                 cost_center=b.cost_center,
2574:                 source_type='purchase_invoices',
2575:                 source_kode=inv_kode,
2576:                 lines=jnl_lines_inv,
2577:             ))
2578: 
2579:             c.execute(
2580:                 "UPDATE purchase_invoices SET journal_kode=? WHERE kode=?",
2581:                 (jnl_kode_inv, inv_kode)
2582:             )
2583: 
2584:             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
2585:                 net_sen = nom_sen - diskon_sen
2586:                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
2587:                     if t_sen > 0 and tax_rate_obj:
2588:                         # [OVERRIDE FROZEN SECTION — TIKET T-02 & T-10 K-13, 2026-11-19]
2589:                         # Non-PKP: PPN vendor diserap ke biaya/persediaan (PSAK 14/16),
2590:                         # PB1 (pajak daerah non-creditable) selalu diserap ke biaya/persediaan AP -> jangan catat ke tax_ledger_entries.
2591:                         # Pemotongan PPh (WHT) tetap dicatat normal.
2592:                         if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
2593:                             continue
2594:                         # =======================================================================
2595:                         # [FROZEN SECTION] DO NOT MODIFY WHT LOGIC UNDER ANY CIRCUMSTANCES.
2596:                         # =======================================================================
2597:                         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Pengayaan link_02 untuk resolusi COA & rate_kode]
2598:                         tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
2599:                         tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
2600:                         record_tax_ledger_entry(c, {
2601:                         "no_dokumen": inv_kode,
2602:                         "modul_sumber": "purchase",
2603:                         "partner_kode": b.vendor_kode,
2604:                         "npwp_saat_transaksi": vendor_npwp,
2605:                         "dpp_sen": net_sen,
2606:                         "tarif_bps": tax_rate_obj['tarif_bp'],
2607:                         "tax_nominal_sen": t_sen,
2608:                         "tax_jenis_kode": tax_rate_obj['jenis'],
2609:                         "journal_kode": jnl_kode_inv,
2610:                         "link_02": json.dumps({
2611:                             "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
2612:                             "coa_kode": tax_coa_meta,
2613:                             "tax_nature": tax_nature_meta,
2614:                         }),
2615:                     })
2616: 
2617:             # ── STEP F: GL Journal pembayaran (DR Hutang / CR Bank) ────────────────
2618:             jnl_kode_pay = write_journal(c, JournalPayload(
2619:                 tanggal=b.tanggal_bayar,
2620:                 no_dokumen=pay_kode,
2621:                 modul=SystemModule.PURCHASE_PAYMENT,
2622:                 keterangan=f"Bayar Tunai {inv_kode} - {b.vendor_kode}",
2623:                 cost_center=b.cost_center,
2624:                 source_type='payment_out_header',
2625:                 source_kode=pay_kode,
2626:                 lines=[
2627:                     # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 5]
2628:                     # FIX pre-existing crash: total (int sen) wajib konversi from_sen
2629:                     # (kontrak journal_service: debit/kredit WAJIB Decimal Rupiah).
2630:                     JournalLine(
2631:                         coa_kode=akun_hutang,
2632:                         debit=from_sen(total),
2633:                         keterangan=f"Pelunasan {inv_kode}",
2634:                         vendor_kode=b.vendor_kode,
2635:                     ),
2636:                     JournalLine(
2637:                         coa_kode=bank_coa,
2638:                         kredit=from_sen(total),
2639:                         keterangan=f"Bayar {inv_kode}",
2640:                     ),
2641:                 ],
2642:             ))
2643: 
2644:             # ── STEP G: INSERT payments ────────────────────────────────────────────────
2645:             c.execute(
2646:                 # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 6] FIX
2647:                 # pre-existing crash 500: INSERT INTO `payments` — tabel DIHAPUS
2648:                 # sejak migrasi DBV-57 (diganti payment_out_header/_lines) →
2649:                 # "no such table: payments" di SEMUA request instant-cash. Port ke
2650:                 # skema DBV-57+; link bank statement via verify_and_claim_bank_statement (STEP B2).
2651:                 # [SOLUSI-2b] link_01 = ref_bank_index untuk relasi timbal balik payment ↔ mutasi bank
2652:                 "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, "
2653:                 "bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, status, journal_kode, branch_id, link_01) "
2654:                 "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
2655:                 (
2656:                     pay_kode,
2657:                     b.tanggal_bayar,
2658:                     b.vendor_kode,
2659:                     b.payment_method_kode,
2660:                     bank_account_kode,
2661:                     b.mata_uang_kode,
2662:                     str(b.kurs),
2663:                     total,
2664:                     b.keterangan,
2665:                     'POSTED',
2666:                     jnl_kode_pay,
2667:                     get_current_branch_id(c),
2668:                     b.ref_bank_index
2669:                 )
2670:             )
2671:             c.execute(
2672:                 "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, "
2673:                 "nominal_alokasi, keterangan, branch_id) VALUES(?,?,?,?,?,?)",
2674:                 (
2675:                     pay_kode,
2676:                     1,
2677:                     inv_kode,
2678:                     total,
2679:                     f"Bayar Tunai {inv_kode}",
2680:                     get_current_branch_id(c)
2681:                 )
2682:             )
2683:             # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 8b] Audit
2684:             # link: purchase_invoices.link_01 ↔ pay_kode (konvensi lintas modul,
2685:             # kontrak f08: "link_01 tertaut ke payment_out_header").
2686:             c.execute("UPDATE purchase_invoices SET link_01=? WHERE kode=?", (pay_kode, inv_kode))
2687: 
2688:             # ── STEP H: Bank Claim Verified ──────────────────────────────────────────
2689:             # Mutasi bank telah diklaim secara atomik oleh Single Gatekeeper di STEP B2.
2690: 
2691:             # ── STEP I: Update status invoice ───────────────────────────────────────
2692:             _update_invoice_status(c, inv_kode)
2693: 
2694:             if b.po_kode:
2695:                 sync_po_status(c, b.po_kode)
2696: 
2697:             write_audit(
2698:                 c,
2699:                 table='purchase_invoices',
2700:                 record_id=inv_kode,
2701:                 action='INSERT',
2702:                 new_value={"kode": inv_kode, "tanggal": b.tanggal, "vendor_kode": b.vendor_kode, "total": total, "status": TransactionStatus.LUNAS.value},
2703:                 user=actor,
2704:             )
2705:             write_audit(
2706:                 c,
2707:                 table='payment_out_header',
2708:                 record_id=pay_kode,
2709:                 action='INSERT',
2710:                 new_value={"kode": pay_kode, "tanggal": b.tanggal_bayar, "vendor_kode": b.vendor_kode, "nominal_total": total, "status": "POSTED"},
2711:                 user=actor,
2712:             )
2713: 
2714:             return {"ok": True, "inv_kode": inv_kode, "pay_kode": pay_kode}
2715:         return ensure_idempotency(c, idempotency_key, _do_action)
```

## 3.5 Titik Query Tanpa Filter `branch_id` pada `routes/project_profitability_api.py`
Catatan: Isi lengkap `routes/project_profitability_api.py` (L1-L431) berada di `03_kode_area_b_laporan_proyek_dan_aruskas.md`. Berikut daftar seluruh titik query di `routes/project_profitability_api.py` yang TIDAK menyaring `branch_id`:

## Query 1 — Master `cost_centers` (`_calculate_profitability_data`)
`routes/project_profitability_api.py` (L43-L52 dari 431 baris)

```python
  43:     cc = c.execute(
  44:         """
  45:         SELECT cc.*, cust.nama AS customer_nama
  46:         FROM cost_centers cc
  47:         LEFT JOIN customers cust ON cc.customer_kode = cust.kode
  48:         WHERE cc.kode = ?
  49:         """,
  50:         (cost_center,)
  51:     ).fetchone()
  52: 
```

## Query 2 — Agregasi `journal_lines` + `journal_header` (`_calculate_profitability_data`)
`routes/project_profitability_api.py` (L56-L83 dari 431 baris)

```python
  56:     gl_rows = rows(c.execute(
  57:         """
  58:         SELECT 
  59:             jl.coa_kode,
  60:             c.nama AS coa_nama,
  61:             COALESCE(c.anchor_1, cat.anchor_1, '') AS anchor_1,
  62:             COALESCE(c.anchor_2, cat.anchor_2, '') AS anchor_2,
  63:             COALESCE(cat.normal_balance, 'D') AS normal_balance,
  64:             COALESCE(cat.kode, '') AS category_kode,
  65:             COALESCE(cat.nama, '') AS category_nama,
  66:             COALESCE(cat.report_type, '') AS report_type,
  67:             COALESCE(SUM(jl.debit), 0) AS debit_sen,
  68:             COALESCE(SUM(jl.kredit), 0) AS kredit_sen
  69:         FROM journal_lines jl
  70:         JOIN journal_header jh ON jh.kode = jl.header_kode
  71:         JOIN coa c ON c.kode = jl.coa_kode
  72:         LEFT JOIN coa_categories cat ON cat.id = c.category_id
  73:         WHERE jl.cost_center = ?
  74:           AND jh.is_void = 0
  75:           AND COALESCE(jh.void_at, '') = ''
  76:           AND COALESCE(jh.reversal_of_kode, '') = ''
  77:           AND jh.is_active = 1
  78:         GROUP BY jl.coa_kode, c.nama, COALESCE(c.anchor_1, cat.anchor_1, ''), COALESCE(c.anchor_2, cat.anchor_2, ''), cat.normal_balance, cat.kode, cat.nama, cat.report_type
  79:         ORDER BY jl.coa_kode ASC
  80:         """,
  81:         (cost_center,)
  82:     ).fetchall())
  83: 
```

## Query 3 — Subledger `sales_invoices` (`_calculate_profitability_data`)
`routes/project_profitability_api.py` (L152-L161 dari 431 baris)

```python
 152:     sales_invoices = rows(c.execute(
 153:         """
 154:         SELECT kode, tanggal, total, status, no_faktur_pajak, keterangan
 155:         FROM sales_invoices
 156:         WHERE cost_center = ? AND status <> 'VOID' AND is_active = 1
 157:         ORDER BY tanggal DESC
 158:         """,
 159:         (cost_center,)
 160:     ).fetchall())
 161:     for si in sales_invoices:
```

## Query 4 — Subledger `kwitansi` (`_calculate_profitability_data`)
`routes/project_profitability_api.py` (L167-L177 dari 431 baris)

```python
 167:     contractor_billings = rows(c.execute(
 168:         """
 169:         SELECT kode, tanggal, tipe, status, dpp_sen, ppn_sen, nominal_tagihan_sen,
 170:                retensi_potongan_sen, is_retensi_claimed, progres_persen, no_faktur_pajak, keterangan
 171:         FROM kwitansi
 172:         WHERE cost_center = ? AND status = 'POSTED' AND COALESCE(is_active, 1) = 1
 173:         ORDER BY tanggal DESC, kode DESC
 174:         """,
 175:         (cost_center,)
 176:     ).fetchall())
 177:     for kw in contractor_billings:
```

## Query 5 — Subledger `purchase_invoices` + `purchase_invoice_lines` (`_calculate_profitability_data`)
`routes/project_profitability_api.py` (L183-L204 dari 431 baris)

```python
 183:     purchase_invoices = rows(c.execute(
 184:         """
 185:         SELECT DISTINCT pi.kode, pi.tanggal,
 186:                COALESCE(
 187:                    (SELECT SUM(pil.nominal - pil.nominal_diskon)
 188:                     FROM purchase_invoice_lines pil
 189:                     WHERE pil.header_kode = pi.kode
 190:                       AND (pil.cost_center = :cc OR (pil.cost_center IS NULL AND pi.cost_center = :cc))),
 191:                    pi.total
 192:                ) AS total_proyek,
 193:                pi.total AS total_dokumen,
 194:                pi.status, v.nama AS vendor_nama, pi.keterangan
 195:         FROM purchase_invoices pi
 196:         JOIN vendors v ON v.kode = pi.vendor_kode
 197:         WHERE (pi.cost_center = :cc
 198:                OR EXISTS (SELECT 1 FROM purchase_invoice_lines pil WHERE pil.header_kode = pi.kode AND pil.cost_center = :cc))
 199:           AND pi.status <> 'VOID' AND pi.is_active = 1
 200:         ORDER BY pi.tanggal DESC
 201:         """,
 202:         {"cc": cost_center}
 203:     ).fetchall())
 204:     for pi in purchase_invoices:
```

## Query 6 — Subledger `upah_header` + `upah_lines` (`_calculate_profitability_data`)
`routes/project_profitability_api.py` (L208-L221 dari 431 baris)

```python
 208:     upah_slips = rows(c.execute(
 209:         """
 210:         SELECT uh.kode, uh.tanggal, lg.nama AS group_nama, uh.tipe_upah, uh.status,
 211:                COALESCE(SUM(ul.upah_pokok + ul.lembur + ul.uang_makan + ul.uang_transport + ul.uang_lain), 0) AS total_bruto
 212:         FROM upah_header uh
 213:         JOIN labor_groups lg ON lg.id = uh.group_id
 214:         LEFT JOIN upah_lines ul ON ul.header_kode = uh.kode
 215:         WHERE uh.cost_center = ? AND uh.status = 'Posted'
 216:         GROUP BY uh.kode, uh.tanggal, lg.nama, uh.tipe_upah, uh.status
 217:         ORDER BY uh.tanggal DESC
 218:         """,
 219:         (cost_center,)
 220:     ).fetchall())
 221:     for us in upah_slips:
```

## Query 7 — Subledger `petty_cash_lines` + `petty_cash` (`_calculate_profitability_data`)
`routes/project_profitability_api.py` (L224-L236 dari 431 baris)

```python
 224:     petty_cash_expenses = rows(c.execute(
 225:         """
 226:         SELECT pl.petty_cash_index_id, pl.tanggal_nota, pl.keterangan, pl.nominal, pl.coa_kode
 227:         FROM petty_cash_lines pl
 228:         JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
 229:         LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
 230:         WHERE pl.cost_center = ? AND pc.is_void = 0 AND pc.status <> 'VOID'
 231:           AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
 232:         ORDER BY pl.tanggal_nota DESC
 233:         """,
 234:         (cost_center,)
 235:     ).fetchall())
 236:     for pe in petty_cash_expenses:
```

