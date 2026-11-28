# KODE AKHIR VERBATIM WAVE 5A — ISOLASI MULTI-CABANG PAYROLL, KASBON & AP

Seluruh kutipan di bawah adalah isi aktual bernomor baris pasca-perubahan tanpa pemotongan (`...`).

---

## 1. `payroll/repositories/upah_repo.py` (Full File, L1-86)

```python
1: from payroll.utils.response_helpers import row, rows
2: from core.settings import get_current_branch_id
3: 
4: class UpahRepository:
5:     @staticmethod
6:     def get_headers(c, group_id=None, cost_center=None, from_date=None, to_date=None, limit=50):
7:         branch_id = get_current_branch_id(c)
8:         q = ("SELECT uh.*,lg.nama as group_nama,lg.kode as group_kode FROM upah_header uh "
9:              "JOIN labor_groups lg ON lg.id=uh.group_id WHERE uh.status != 'Void' AND uh.branch_id=?")
10:         p = [branch_id]
11:         if group_id:    q += " AND uh.group_id=?";    p.append(group_id)
12:         if cost_center: q += " AND uh.cost_center=?"; p.append(cost_center)
13:         if from_date:   q += " AND uh.tanggal>=?";    p.append(from_date)
14:         if to_date:     q += " AND uh.tanggal<=?";    p.append(to_date)
15:         q += " ORDER BY uh.tanggal DESC LIMIT ?"; p.append(limit)
16:         return rows(c.execute(q, p).fetchall())
17: 
18:     @staticmethod
19:     def get_lines(c, header_kode):
20:         branch_id = get_current_branch_id(c)
21:         return rows(c.execute(
22:             "SELECT ul.*,lm.nama,lm.jabatan,lm.worker_kode,w.no_ktp,w.npwp,w.keahlian,"
23:             "w.uang_makan_harian FROM upah_lines ul "
24:             "JOIN upah_header uh ON uh.kode=ul.header_kode "
25:             "JOIN labor_members lm ON lm.id=ul.member_id LEFT JOIN workers w ON w.kode=lm.worker_kode "
26:             "WHERE ul.header_kode=? AND uh.branch_id=? AND ul.branch_id=? "
27:             "ORDER BY (CASE WHEN lm.jabatan='Mandor' THEN 1 ELSE 0 END) DESC,lm.jabatan,lm.nama",
28:             (header_kode, branch_id, branch_id)
29:         ).fetchall())
30: 
31:     @staticmethod
32:     def get_biaya_lapangan(c, header_kode):
33:         branch_id = get_current_branch_id(c)
34:         return rows(c.execute(
35:             "SELECT ubl.* FROM upah_biaya_lapangan ubl "
36:             "JOIN upah_header uh ON uh.kode=ubl.header_kode "
37:             "WHERE ubl.header_kode=? AND uh.branch_id=?",
38:             (header_kode, branch_id)
39:         ).fetchall())
40: 
41:     @staticmethod
42:     def create_header(c, b):
43:         # [REFACTOR] Menghapus kode cacing (inline patching). Pydantic sudah 100% matang.
44:         branch_id = get_current_branch_id(c)
45:         c.execute(
46:             "INSERT INTO upah_header(kode,tanggal,cost_center,group_id,tipe_upah,tgl_mulai,tgl_akhir,keterangan,branch_id) "
47:             "VALUES(?,?,?,?,?,?,?,?,?)",
48:             (b.no_dokumen, b.tanggal, b.cost_center, b.group_id, b.tipe_upah, b.tgl_mulai, b.tgl_akhir, b.keterangan, branch_id)
49:         )
50:         return b.no_dokumen
51: 
52:     @staticmethod
53:     def create_biaya_lapangan(c, header_kode, id_seq, bl, nominal_sen):
54:         c.execute(
55:             "INSERT INTO upah_biaya_lapangan(header_kode,id,kategori,nominal,coa_kode,keterangan) VALUES(?,?,?,?,?,?)",
56:             (header_kode, id_seq, bl.kategori, nominal_sen, bl.coa_kode, bl.keterangan)
57:         )
58: 
59:     @staticmethod
60:     def create_line(c, header_kode, id_seq, l, components):
61:         branch_id = get_current_branch_id(c)
62:         c.execute(
63:             "INSERT INTO upah_lines(header_kode,id,member_id,worker_kode,hari_kerja,hari_kerja_aktual,"
64:             "upah_harian_default,upah_pokok,lembur_jam,upah_lembur_default,lembur,"
65:             "uang_makan,uang_transport,uang_lain,uang_lain_ket,pot_kasbon,pot_lain,pot_lain_ket,"
66:             "pot_bpjs_kes,pot_bpjs_tk,pot_pph21,pot_bpjs_tk_jht,pot_bpjs_tk_jp,branch_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
67:             (header_kode, id_seq, l.member_id,
68:              components.get("worker_kode") or getattr(l, "worker_kode", None) or (c.execute("SELECT worker_kode FROM labor_members WHERE id = :id", {"id": l.member_id}).fetchone() or {}).get("worker_kode"),
69:              l.hari_kerja, l.hari_kerja,
70:              components['u_harian_def_sen'], components['u_pokok_sen'], l.lembur_jam, 
71:              components['u_lembur_def_sen'], components['u_lembur_sen'], components['u_makan_sen'], 
72:              components['u_trans_sen'], components['u_lain_sen'], l.uang_lain_ket, 
73:              components['p_ksb_sen'], components['p_lain_sen'], l.pot_lain_ket,
74:              components['pot_bpjs_kes_sen'], components['pot_bpjs_tk_sen'], components['pot_pph21_sen'],
75:              components['pot_bpjs_tk_jht_sen'], components['pot_bpjs_tk_jp_sen'], branch_id)
76:         )
77: 
78:     @staticmethod
79:     def void_header(c, header_kode):
80:         branch_id = get_current_branch_id(c)
81:         c.execute("UPDATE upah_header SET status='Void' WHERE kode=? AND branch_id=?", (header_kode, branch_id))
82: 
83:     @staticmethod
84:     def get_header_by_kode(c, header_kode):
85:         branch_id = get_current_branch_id(c)
86:         return row(c.execute("SELECT * FROM upah_header WHERE kode=? AND branch_id=?", (header_kode, branch_id)).fetchone())
```

---

## 2. `payroll/repositories/gaji_repo.py` (Full File, L1-62)

```python
1: from payroll.utils.response_helpers import row, rows
2: from core.settings import get_current_branch_id
3: 
4: class GajiRepository:
5:     @staticmethod
6:     def get_headers(c, limit=24):
7:         branch_id = get_current_branch_id(c)
8:         return rows(c.execute(
9:             "SELECT * FROM gaji_header WHERE status != 'Void' AND branch_id=? ORDER BY periode DESC LIMIT ?", (branch_id, limit)
10:         ).fetchall())
11: 
12:     @staticmethod
13:     def get_lines(c, header_kode):
14:         branch_id = get_current_branch_id(c)
15:         return rows(c.execute(
16:             "SELECT gl.*,e.nama AS employee_nama,e.jabatan,e.divisi,e.npwp,e.no_ktp,"
17:             "e.tunj_makan_standar,e.tunj_transport_standar FROM gaji_lines gl "
18:             "JOIN gaji_header gh ON gh.kode=gl.header_kode "
19:             "JOIN employees e ON e.kode=gl.employee_kode "
20:             "WHERE gl.header_kode=? AND gh.branch_id=? AND gl.branch_id=? ORDER BY e.nama",
21:             (header_kode, branch_id, branch_id)
22:         ).fetchall())
23: 
24:     @staticmethod
25:     def create_header(c, b, no_dokumen=None):
26:         doc_no = no_dokumen if no_dokumen else b.no_dokumen
27:         branch_id = getattr(b, 'branch_id', None)
28:         if branch_id is None:
29:             branch_id = get_current_branch_id(c)
30:         c.execute(
31:             "INSERT INTO gaji_header(kode,periode,tanggal,keterangan,branch_id) VALUES(?,?,?,?,?)",
32:             (doc_no, b.periode, b.tanggal, b.keterangan, branch_id)
33:         )
34:         return doc_no
35: 
36:     @staticmethod
37:     def create_line(c, header_kode, id_seq, l, comps):
38:         branch_id = get_current_branch_id(c)
39:         c.execute(
40:             "INSERT INTO gaji_lines(header_kode,id,employee_kode,gaji_pokok,tunj_jabatan,tunj_makan,"
41:             "tunj_transport,lembur,tunj_lain,tunj_lain_ket,pot_bpjs_kes,pot_bpjs_tk,pot_pph21,"
42:             "pot_kasbon,pot_lain,pot_lain_ket,hari_kerja,lembur_jam,hari_kerja_aktual,"
43:             "pot_bpjs_tk_jht,pot_bpjs_tk_jp,pot_bpjs_kes_er,pot_bpjs_tk_er,pot_bpjs_tk_jht_er,"
44:             "pot_bpjs_tk_jp_er,pot_bpjs_tk_jkk_er,pot_bpjs_tk_jkm_er,branch_id) "
45:             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
46:             (header_kode, id_seq, l.employee_kode, comps['gp'], comps['tj'], comps['tm'], comps['tt'], 
47:              comps['lembur'], comps['tlain'], l.tunj_lain_ket, comps['p_bkes'], comps['p_btk'], 
48:              comps['p_pph'], comps['p_ksb'], comps['p_lain'], l.pot_lain_ket, l.hari_kerja,
49:              l.lembur_jam, l.hari_kerja, comps['p_btk_jht'], comps['p_btk_jp'],
50:              comps['p_bkes_er'], comps['p_btk_er'], comps['p_btk_jht_er'], comps['p_btk_jp_er'],
51:              comps['p_btk_jkk_er'], comps['p_btk_jkm_er'], branch_id)
52:         )
53: 
54:     @staticmethod
55:     def void_header(c, header_kode):
56:         branch_id = get_current_branch_id(c)
57:         c.execute("UPDATE gaji_header SET status='Void' WHERE kode=? AND branch_id=?", (header_kode, branch_id))
58: 
59:     @staticmethod
60:     def get_header_by_kode(c, header_kode):
61:         branch_id = get_current_branch_id(c)
62:         return row(c.execute("SELECT * FROM gaji_header WHERE kode=? AND branch_id=?", (header_kode, branch_id)).fetchone())
```

---

## 3. `payroll/repositories/gaji_mingguan_repo.py` (Full File, L1-95)

```python
1: from payroll.utils.response_helpers import row, rows
2: from core.settings import get_current_branch_id
3: 
4: class GajiMingguanRepository:
5:     @staticmethod
6:     def get_headers(c, limit=24):
7:         branch_id = get_current_branch_id(c)
8:         return rows(c.execute(
9:             "SELECT *, kode as no_dokumen FROM gaji_mingguan_header WHERE status != 'Void' AND branch_id=? ORDER BY tanggal DESC, created_at DESC, kode DESC LIMIT ?",
10:             (branch_id, limit)
11:         ).fetchall())
12: 
13:     @staticmethod
14:     def get_lines(c, header_kode):
15:         branch_id = get_current_branch_id(c)
16:         return rows(c.execute(
17:             "SELECT gml.*, e.nama AS employee_nama, e.jabatan, e.divisi FROM gaji_mingguan_lines gml "
18:             "JOIN gaji_mingguan_header gmh ON gmh.kode=gml.header_kode "
19:             "JOIN employees e ON e.kode=gml.employee_kode "
20:             "WHERE gml.header_kode=? AND gmh.branch_id=? AND gml.branch_id=? ORDER BY e.nama",
21:             (header_kode, branch_id, branch_id)
22:         ).fetchall())
23: 
24:     @staticmethod
25:     def create_header(c, b, kode=None, actor: str = 'system'):
26:         doc_no = kode if kode else getattr(b, 'no_dokumen', getattr(b, 'kode', ''))
27:         branch_id = get_current_branch_id(c)
28:         c.execute(
29:             "INSERT INTO gaji_mingguan_header(kode,minggu_ke,tgl_mulai,tgl_akhir,tanggal,keterangan,created_by,branch_id) "
30:             "VALUES(?,?,?,?,?,?,?,?)",
31:             (doc_no, b.minggu_ke, b.tgl_mulai, b.tgl_akhir, b.tanggal, b.keterangan, actor, branch_id)
32:         )
33:         return doc_no
34: 
35:     @staticmethod
36:     def create_line(c, header_kode, line_id, l, comps):
37:         branch_id = get_current_branch_id(c)
38:         c.execute(
39:             "INSERT INTO gaji_mingguan_lines(header_kode,id,employee_kode,hari_masuk,insentif_harian,"
40:             "total_insentif,bbm_parkir,lembur_jam,lembur_rate,total_lembur,pot_kasbon,pot_lain,pot_lain_ket,branch_id) "
41:             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
42:             (header_kode, line_id, l.employee_kode, l.hari_masuk, comps['rate_insentif_sen'], comps['t_insentif_sen'],
43:              comps['bbm_parkir_sen'], l.lembur_jam, comps['rate_lembur_sen'], comps['t_lembur_sen'],
44:              comps['p_ksb'], comps['p_lain'], l.pot_lain_ket, branch_id)
45:         )
46: 
47:     @staticmethod
48:     def void_header(c, kode):
49:         branch_id = get_current_branch_id(c)
50:         c.execute("UPDATE gaji_mingguan_header SET status='Void' WHERE kode=? AND branch_id=?", (kode, branch_id))
51: 
52:     @staticmethod
53:     def get_header_by_kode(c, kode):
54:         branch_id = get_current_branch_id(c)
55:         return row(c.execute("SELECT * FROM gaji_mingguan_header WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
56: 
57:     @staticmethod
58:     def get_consolidatable_headers(c):
59:         """Mengambil daftar slip gaji mingguan Posted yang belum dikonsolidasi aktif ke gaji bulanan."""
60:         branch_id = get_current_branch_id(c)
61:         return rows(c.execute(
62:             """
63:             SELECT gmh.kode AS no_dokumen, gmh.*
64:             FROM gaji_mingguan_header gmh
65:             WHERE gmh.status = 'Posted'
66:               AND gmh.branch_id = :branch_id
67:               AND NOT EXISTS (
68:                   SELECT 1 FROM payroll_consolidation_events pce
69:                   WHERE pce.weekly_source_kode = gmh.kode
70:                     AND pce.is_void = 0
71:               )
72:             ORDER BY gmh.tanggal DESC, gmh.kode DESC
73:             """,
74:             {"branch_id": branch_id},
75:         ).fetchall())
76: 
77:     # [OVERRIDE FROZEN FUNCTION: get_bruto_by_employee_for_headers]
78:     @staticmethod
79:     def get_bruto_by_employee_for_headers(c, header_kodes):
80:         if not header_kodes: return {}
81:         branch_id = get_current_branch_id(c)
82:         placeholders = ",".join("?" * len(header_kodes))
83:         q = f"""
84:             SELECT gml.employee_kode, 
85:                    SUM(gml.total_insentif + gml.bbm_parkir + gml.total_lembur) as total_bruto
86:             FROM gaji_mingguan_lines gml
87:             JOIN gaji_mingguan_header gmh ON gmh.kode = gml.header_kode
88:             WHERE gml.header_kode IN ({placeholders})
89:               AND gmh.status = 'Posted'
90:               AND gmh.branch_id = ?
91:               AND gml.branch_id = ?
92:             GROUP BY gml.employee_kode
93:         """
94:         result = c.execute(q, list(header_kodes) + [branch_id, branch_id]).fetchall()
95:         return {r["employee_kode"]: r["total_bruto"] for r in result}
```

---

## 4. `payroll/services/kasbon_service.py` (Seluruh Blok Fungsi yang Berubah)

### 4.1. `_validate_staging_db_statement` & `_assert_no_draft_journal_conflict` (L138-195)

```python
138:     @staticmethod
139:     def _validate_staging_db_statement(c, ref_bank_index: str) -> dict:
140:         """Validasi mutasi bank STAGING arah DB milik cabang aktif tanpa mengklaimnya."""
141:         branch_id = get_current_branch_id(c)
142:         stmt = c.execute(
143:             """
144:             SELECT bs.index_id, bs.status, bs.arah, bs.ref_module, bs.ref_kode,
145:                    ba.kode AS bank_account_kode, ba.coa_kode
146:             FROM bank_statements bs
147:             JOIN bank_accounts ba
148:               ON ba.id = bs.account_id AND ba.branch_id = bs.branch_id AND ba.is_active = 1
149:             WHERE bs.index_id = :index_id AND bs.branch_id = :branch_id
150:             """,
151:             {"index_id": ref_bank_index, "branch_id": branch_id},
152:         ).fetchone()
153:         if not stmt:
154:             raise HTTPException(404, "Mutasi bank tidak ditemukan atau rekening bank tidak aktif pada cabang.")
155:         if stmt["status"] != "STAGING":
156:             raise HTTPException(409, f"Mutasi bank tidak valid: status '{stmt['status']}', bukan STAGING.")
157:         if (stmt["ref_module"] or "").strip() or (stmt["ref_kode"] or "").strip():
158:             raise HTTPException(409, f"Mutasi bank sudah diklaim oleh {stmt['ref_module']}#{stmt['ref_kode']}.")
159:         if stmt["arah"] != "DB":
160:             raise HTTPException(400, f"Arah mutasi bank harus 'DB', tercatat '{stmt['arah']}'.")
161:         if not stmt["coa_kode"]:
162:             raise HTTPException(400, "Rekening bank tidak memiliki COA terkait.")
163:         return dict(stmt)
164: 
165:     @staticmethod
166:     def _assert_no_draft_journal_conflict(c, kode: str, *, allow_voided_source: bool) -> None:
167:         """Tolak operasi DRAFT bila masih terdapat jejak jurnal pada journal_header."""
168:         branch_id = get_current_branch_id(c)
169:         existing = c.execute(
170:             """
171:             SELECT kode, is_void
172:             FROM journal_header
173:             WHERE branch_id = :branch_id
174:               AND (
175:                     (source_type = 'kasbon' AND source_kode = :kode)
176:                  OR (kode = :kode AND COALESCE(reversal_of_kode, '') = '')
177:               )
178:             LIMIT 1
179:             """,
180:             {"kode": kode, "branch_id": branch_id},
181:         ).fetchone()
182:         if not existing:
183:             return
184:         if int(existing["is_void"] or 0) == 0:
185:             raise HTTPException(
186:                 409,
187:                 f"Draf kasbon '{kode}' memiliki jurnal GL aktif ({existing['kode']}); "
188:                 "lakukan void atau audit jurnal terlebih dahulu.",
189:             )
190:         if not allow_voided_source:
191:             raise HTTPException(
192:                 409,
193:                 f"Kasbon '{kode}' sudah memiliki riwayat jurnal void ({existing['kode']}); "
194:                 "buat dokumen kasbon baru untuk pencairan ulang.",
195:             )
```

### 4.2. `post_kasbon` & `put_kasbon` (L322-438)

```python
322:     @staticmethod
323:     def post_kasbon(c, b, actor: str = 'system'):
324:         nom_sen = to_sen(b.nominal)
325:         if nom_sen <= 0:
326:             raise HTTPException(400, "Nominal kasbon harus lebih besar dari nol")
327: 
328:         is_direct = getattr(b, 'is_direct_disburse', False)
329:         if is_direct:
330:             check_period_lock(c, b.tanggal)
331:         else:
332:             from core.utils import _require_iso_date
333:             _require_iso_date(b.tanggal)
334:         if getattr(b, 'cost_center', None):
335:             branch_id = get_current_branch_id(c)
336:             cc = c.execute(
337:                 "SELECT status, is_active FROM cost_centers WHERE kode = ? AND branch_id = ?",
338:                 (b.cost_center, branch_id),
339:             ).fetchone()
340:             if not cc:
341:                 raise HTTPException(400, f"Proyek '{b.cost_center}' tidak ditemukan pada cabang aktif.")
342:             if cc["status"] == "Non-Aktif" or cc["is_active"] == 0:
343:                 raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
344:         get_akun_kasbon_by_tipe(c, b.tipe)
345:         resolved_credit_coa = KasbonService._resolve_credit_coa(c, b)
346: 
347:         no_dok = generate_kode(c, 'kasbon', transaction_date=b.tanggal)
348: 
349:         is_direct = getattr(b, 'is_direct_disburse', False)
350: 
351:         if not is_direct:
352:             KasbonRepository.create(c, b, no_dok, status='DRAFT', created_by=actor)
353:             write_audit(
354:                 c, "kasbon", no_dok, "INSERT",
355:                 old_value=None,
356:                 new_value={"kode": no_dok, "status": "DRAFT", "nominal_sen": nom_sen, "tanggal": b.tanggal},
357:                 user=actor
358:             )
359:             return {"ok": True, "kode": no_dok, "status": "DRAFT"}
360: 
361:         # Direct Disburse
362:         akun_kasbon = get_akun_kasbon_by_tipe(c, b.tipe)
363:         akun_kredit = resolved_credit_coa
364: 
365:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
366:         assert_leaf_coa(c, akun_kredit, 'Akun Kredit')
367: 
368:         from core.time_helper import get_current_time_str
369:         posted_at = get_current_time_str()
370:         KasbonRepository.create(c, b, no_dok, status='POSTED', posted_at=posted_at, posted_by=actor, created_by=actor)
371: 
372:         lines = [
373:             JournalLine(akun_kasbon, debit=from_sen(nom_sen), worker_kode=b.worker_kode, employee_kode=b.employee_kode),
374:             JournalLine(akun_kredit, kredit=from_sen(nom_sen))
375:         ]
376:         desc = KasbonService._resolve_kasbon_desc(c, getattr(b, 'keterangan', None), getattr(b, 'nama_penerima', None), b.worker_kode, b.employee_kode)
377:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon', source_kode=no_dok, lines=lines, keterangan=desc))
378: 
379:         if b.ref_bank_index:
380:             verify_and_claim_bank_statement(
381:                 c,
382:                 index_id=b.ref_bank_index,
383:                 ref_module='kasbon',
384:                 ref_kode=no_dok,
385:                 nominal_sen=nom_sen,
386:                 arah='DB',
387:             )
388: 
389:         write_audit(
390:             c, "kasbon", no_dok, "INSERT",
391:             old_value=None,
392:             new_value={"kode": no_dok, "status": "POSTED", "nominal_sen": nom_sen, "tanggal": b.tanggal},
393:             user=actor
394:         )
395:         return {"ok": True, "kode": no_dok, "status": "POSTED"}
396: 
397:     @staticmethod
398:     def put_kasbon(c, kode: str, b, actor: str = 'system'):
399:         c.lock_transaction_key(f"kasbon:{kode}")
400:         kb = KasbonRepository.get_by_kode(c, kode)
401:         if not kb:
402:             raise HTTPException(404, "Kasbon tidak ditemukan.")
403: 
404:         current_branch = get_current_branch_id(c)
405:         if kb.get('branch_id', current_branch) != current_branch:
406:             raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
407: 
408:         if kb.get('status') != 'DRAFT':
409:             raise HTTPException(400, "Kasbon sudah cair, gunakan Void.")
410: 
411:         nom_sen = to_sen(b.nominal)
412:         if nom_sen <= 0:
413:             raise HTTPException(400, "Nominal kasbon harus lebih besar dari nol")
414: 
415:         from core.utils import _require_iso_date
416:         _require_iso_date(b.tanggal)
417: 
418:         if getattr(b, 'cost_center', None):
419:             branch_id = get_current_branch_id(c)
420:             cc = c.execute(
421:                 "SELECT status, is_active FROM cost_centers WHERE kode = ? AND branch_id = ?",
422:                 (b.cost_center, branch_id),
423:             ).fetchone()
424:             if not cc:
425:                 raise HTTPException(400, f"Proyek '{b.cost_center}' tidak ditemukan pada cabang aktif.")
426:             if cc["status"] == "Non-Aktif" or cc["is_active"] == 0:
427:                 raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
428: 
429:         KasbonService._resolve_credit_coa(c, b)
430: 
431:         KasbonRepository.update(c, kode, b, updated_by=actor)
432:         write_audit(
433:             c, "kasbon", kode, "UPDATE",
434:             old_value=dict(kb),
435:             new_value={"kode": kode, "status": "DRAFT", "nominal_sen": nom_sen, "tanggal": b.tanggal},
436:             user=actor
437:         )
438:         return {"ok": True, "kode": kode, "status": "DRAFT"}
```

### 4.3. `post_pelunasan`, `post_pelunasan_reimb`, & `del_kasbon` (L526-718)

```python
526:     @staticmethod
527:     def post_pelunasan(c, b, actor: str = 'system'):
528:         nom_sen = to_sen(b.nominal)
529:         if nom_sen <= 0:
530:             raise HTTPException(400, "Nominal pelunasan harus lebih besar dari nol")
531: 
532:         branch_id = get_current_branch_id(c)
533:         kb = KasbonRepository.get_by_kode(c, b.kasbon_kode)
534:         if not kb:
535:             other_kb = c.execute("SELECT branch_id FROM kasbon WHERE kode=? AND is_active=1", (b.kasbon_kode,)).fetchone()
536:             if other_kb and other_kb.get('branch_id', branch_id) != branch_id:
537:                 raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
538:             raise HTTPException(404, "Kasbon tidak ditemukan atau tidak aktif")
539:         if kb.get('branch_id', branch_id) != branch_id:
540:             raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
541:         if kb.get('status') == 'DRAFT':
542:             raise HTTPException(400, "Kasbon masih berstatus DRAFT, belum dicairkan.")
543: 
544:         person_type = 'EMPLOYEE' if kb['employee_kode'] else 'WORKER'
545:         person_kode = kb['employee_kode'] if kb['employee_kode'] else kb['worker_kode']
546:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
547: 
548:         c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")
549: 
550:         saldo_sen = _get_kasbon_fungible_balance_sen(c, akun_kasbon, kb['employee_kode'], kb['worker_kode'], branch_id)
551:         if saldo_sen <= 0 or nom_sen > saldo_sen:
552:             raise HTTPException(400, f"Nilai pelunasan ({from_sen(nom_sen)}) melebihi sisa total kasbon entitas ({from_sen(saldo_sen)})")
553: 
554:         akun_kas = KasbonService._resolve_payment_source_coa(
555:             c,
556:             payment_method_kode=getattr(b, 'payment_method_kode', None),
557:             bank_account_kode=getattr(b, 'bank_account_kode', None),
558:             sumber_dana_kode=getattr(b, 'sumber_dana_kode', None),
559:             is_disburse=False,
560:         )
561: 
562:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
563:         assert_leaf_coa(c, akun_kas, 'Akun Kas')
564: 
565:         lines = [
566:             JournalLine(akun_kas, debit=from_sen(nom_sen)),
567:             JournalLine(akun_kasbon, kredit=from_sen(nom_sen), worker_kode=kb['worker_kode'], employee_kode=kb['employee_kode'])
568:         ]
569:         no_dok = generate_kode(c, 'kasbon_pelunasan', transaction_date=b.tanggal)
570:         desc = (b.keterangan or '').strip() or f"Pelunasan Kasbon {b.kasbon_kode}"
571:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon_pelunasan', source_kode=no_dok, lines=lines, keterangan=desc))
572:         write_audit(
573:             c, "kasbon", b.kasbon_kode, "UPDATE",
574:             old_value={"kasbon_kode": b.kasbon_kode},
575:             new_value={"pelunasan_kode": no_dok, "nominal_sen": nom_sen, "tanggal": b.tanggal},
576:             user=actor
577:         )
578:         return {"ok": True, "kode": no_dok}
579: 
580:     @staticmethod
581:     def post_pelunasan_reimb(c, b, actor: str = 'system'):
582:         nom_sen = to_sen(b.nominal)
583:         if nom_sen <= 0:
584:             raise HTTPException(400, "Nominal reimburs harus lebih besar dari nol")
585: 
586:         branch_id = get_current_branch_id(c)
587:         kb = KasbonRepository.get_by_kode(c, b.kasbon_kode)
588:         if not kb:
589:             other_kb = c.execute("SELECT branch_id FROM kasbon WHERE kode=? AND is_active=1", (b.kasbon_kode,)).fetchone()
590:             if other_kb and other_kb.get('branch_id', branch_id) != branch_id:
591:                 raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
592:             raise HTTPException(404, "Kasbon tidak ditemukan atau tidak aktif")
593:         if kb.get('branch_id', branch_id) != branch_id:
594:             raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
595:         if kb.get('status') == 'DRAFT':
596:             raise HTTPException(400, "Kasbon masih berstatus DRAFT, belum dicairkan.")
597: 
598:         person_type = 'EMPLOYEE' if kb['employee_kode'] else 'WORKER'
599:         person_kode = kb['employee_kode'] if kb['employee_kode'] else kb['worker_kode']
600:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
601: 
602:         c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")
603: 
604:         saldo_sen = _get_kasbon_fungible_balance_sen(c, akun_kasbon, kb['employee_kode'], kb['worker_kode'], branch_id)
605:         if saldo_sen <= 0 or nom_sen > saldo_sen:
606:             raise HTTPException(400, f"Nilai pelunasan ({from_sen(nom_sen)}) melebihi sisa total kasbon entitas ({from_sen(saldo_sen)})")
607: 
608:         assert_leaf_coa(c, akun_kasbon, 'Akun Kasbon')
609:         assert_leaf_coa(c, b.coa_beban, 'Akun Beban')
610: 
611:         lines = [
612:             JournalLine(b.coa_beban, debit=from_sen(nom_sen)),
613:             JournalLine(akun_kasbon, kredit=from_sen(nom_sen), worker_kode=kb['worker_kode'], employee_kode=kb['employee_kode'])
614:         ]
615:         no_dok = generate_kode(c, 'kasbon_reimbursement', transaction_date=b.tanggal)
616:         desc = (b.keterangan or '').strip() or f"Reimbursement Kasbon {b.kasbon_kode}"
617:         write_journal(c, JournalPayload(created_by=actor, tanggal=b.tanggal, no_dokumen=no_dok, modul=SystemModule.KASBON, source_type='kasbon_reimbursement', source_kode=no_dok, lines=lines, keterangan=desc))
618:         write_audit(
619:             c, "kasbon", b.kasbon_kode, "UPDATE",
620:             old_value={"kasbon_kode": b.kasbon_kode},
621:             new_value={"reimbursement_kode": no_dok, "nominal_sen": nom_sen, "tanggal": b.tanggal},
622:             user=actor
623:         )
624:         return {"ok": True, "kode": no_dok}
625: 
626:     @staticmethod
627:     def del_kasbon(c, kasbon_kode, actor: str = 'system'):
628:         branch_id = get_current_branch_id(c)
629:         kb = KasbonRepository.get_by_kode(c, kasbon_kode)
630:         if not kb:
631:             other_kb = c.execute("SELECT branch_id FROM kasbon WHERE kode=? AND is_active=1", (kasbon_kode,)).fetchone()
632:             if other_kb and other_kb.get('branch_id', branch_id) != branch_id:
633:                 raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
634:             raise HTTPException(404, "Kasbon tidak ditemukan atau sudah tidak aktif")
635:         if kb.get('branch_id', branch_id) != branch_id:
636:             raise HTTPException(403, "Otorisasi ditolak. Kasbon milik cabang lain.")
637: 
638:         status = (kb.get('status') or 'DRAFT').upper()
639:         if status == 'VOID':
640:             raise HTTPException(400, f"Kasbon '{kasbon_kode}' sudah berstatus VOID.")
641: 
642:         if status == 'DRAFT':
643:             KasbonService._assert_no_draft_journal_conflict(c, kasbon_kode, allow_voided_source=True)
644:             KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Hapus draf kasbon')
645:             write_audit(
646:                 c, "kasbon", kasbon_kode, "UPDATE",
647:                 old_value=dict(kb),
648:                 new_value={"status": "VOID", "is_active": 0, "void_reason": "Hapus draf kasbon"},
649:                 user=actor
650:             )
651:             return {"ok": True}
652: 
653:         # Validasi period lock hanya untuk kasbon POSTED
654:         check_period_lock(c, kb['tanggal'])
655: 
656:         # Anti-Negative Money Exploit (Sunken Flaw F4)
657:         branch_id = get_current_branch_id(c)
658:         person_type = 'EMPLOYEE' if kb.get('employee_kode') else 'WORKER'
659:         person_kode = kb.get('employee_kode') or kb.get('worker_kode')
660:         akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])
661: 
662:         c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")
663: 
664:         pool_balance_sen = _get_kasbon_fungible_balance_sen(
665:             c, akun_kasbon, kb.get('employee_kode'), kb.get('worker_kode'), branch_id
666:         )
667:         nom_sen = int(kb.get('nominal') or 0)
668:         if pool_balance_sen < nom_sen:
669:             raise HTTPException(
670:                 status_code=409,
671:                 detail=(
672:                     f"Tidak dapat membatalkan kasbon {kasbon_kode}. "
673:                     f"Sisa saldo kasbon entitas ({from_sen(pool_balance_sen):,.2f}) lebih kecil dari nominal dokumen ({from_sen(nom_sen):,.2f}). "
674:                     f"Kasbon kemungkinan telah terpotong payroll atau dilunasi."
675:                 )
676:             )
677: 
678:         finalized_bs = c.execute(
679:             "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
680:             "FROM bank_statements bs "
681:             "JOIN bank_reconciliation_header brh "
682:             "  ON brh.account_id = bs.account_id "
683:             " AND brh.periode = substr(bs.tanggal, 1, 7) "
684:             " AND brh.branch_id = bs.branch_id "
685:             "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
686:             "  AND ((bs.ref_module = 'kasbon' AND bs.ref_kode = ?) "
687:             "       OR (bs.ref_module = 'journal' AND bs.ref_kode = ?)) "
688:             "LIMIT 1",
689:             (branch_id, kasbon_kode, kb['kode']),
690:         ).fetchone()
691:         if finalized_bs:
692:             raise HTTPException(
693:                 status_code=409,
694:                 detail=(
695:                     f"Tidak dapat membatalkan kasbon {kasbon_kode}: mutasi bank '{finalized_bs['index_id']}' "
696:                     f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi."
697:                 ),
698:             )
699: 
700:         unclaim_bank_statement_by_ref(c, ref_module='kasbon', ref_kode=kasbon_kode)
701:         matched_jnl_bs = c.execute(
702:             "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
703:             (kb['kode'], branch_id),
704:         ).fetchone()
705:         if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=kb['kode']) and matched_jnl_bs:
706:             c.execute(
707:                 "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
708:                 (matched_jnl_bs['index_id'], branch_id),
709:             )
710:         reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
711:         KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Void kasbon')
712:         write_audit(
713:             c, "kasbon", kasbon_kode, "UPDATE",
714:             old_value=dict(kb),
715:             new_value={"status": "VOID", "is_active": 0, "void_reason": "Void kasbon", "reversal_journal": reversal_kode},
716:             user=actor
717:         )
718:         return {"ok": True}
```

---

## 5. `routes/purchase_api.py` (4 Fungsi Terkait P2P-02B-12)

### 5.1. `_update_invoice_status` (L549-570)

```python
549: # [OVERRIDE FROZEN FILE — WAVE 5A: P2P-02B-12 Isolasi branch_id & ref_module AP]
550: def _update_invoice_status(c, invoice_kode: str):
551:     """Recalculate status invoice berdasarkan total pembayaran."""
552:     inv = row(c.execute("SELECT total, status, branch_id FROM purchase_invoices WHERE kode=?", (invoice_kode,)).fetchone())
553:     if not inv or inv['status'] == TransactionStatus.VOID.value:
554:         return
555:     paid = _scalar(
556:         c,
557:         "SELECT COALESCE(SUM(pl.nominal_alokasi),0) "
558:         "FROM payment_out_lines pl "
559:         "JOIN payment_out_header ph ON pl.header_kode = ph.kode "
560:         "WHERE pl.purchase_invoice_kode=? AND ph.branch_id = ? "
561:         "AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')",
562:         (invoice_kode, inv['branch_id']),
563:     )
564:     if paid >= inv['total']:
565:         new_status = TransactionStatus.LUNAS.value
566:     elif paid > 0:
567:         new_status = TransactionStatus.PARTIAL.value
568:     else:
569:         new_status = TransactionStatus.OUTSTANDING.value
570:     c.execute("UPDATE purchase_invoices SET status=? WHERE kode=? AND branch_id=?", (new_status, invoice_kode, inv['branch_id']))
```

### 5.2. `get_invoices` (L597-660)

```python
597: @router.get("/purchase/invoices")
598: def get_invoices(
599:     vendor_kode: Optional[str] = None,
600:     status: Optional[str] = None,
601:     periode: Optional[str] = None,
602: ):
603:     wheres = []
604:     params = []
605:     if status:
606:         wheres.append("pi.status=?")
607:         params.append(status)
608:     else:
609:         wheres.append(f"pi.status <> '{TransactionStatus.VOID.value}'")
610: 
611:     if vendor_kode:
612:         wheres.append("pi.vendor_kode=?")
613:         params.append(vendor_kode)
614:     if periode:
615:         wheres.append("pi.tanggal LIKE ?")
616:         params.append(f"{periode}%")
617:     elif not vendor_kode and not status:
618:         # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
619:         # agar tidak full-table-scan saat data ratusan ribu baris.
620:         # Caller yang butuh semua data wajib kirim periode atau status eksplisit.
621:         cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
622:         wheres.append("pi.tanggal >= ?")
623:         params.append(cutoff)
624:     with db() as c:
625:         # [OVERRIDE FROZEN FILE — WAVE 5A: P2P-02B-12 Isolasi branch_id & ref_module AP]
626:         # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
627:         # Daftar invoice pembelian wajib terisolasi per cabang aktif node.
628:         branch_id = get_current_branch_id(c)
629:         wheres.append("pi.branch_id=?")
630:         params.append(branch_id)
631:         data = rows(c.execute(
632:             f"SELECT pi.*, v.nama as vendor_nama "
633:             f"FROM purchase_invoices pi "
634:             f"LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
635:             f"WHERE {' AND '.join(wheres)} "
636:             f"ORDER BY pi.tanggal DESC, pi.kode DESC "
637:             f"LIMIT 500",
638:             params
639:         ).fetchall())
640:         if data:
641:             pi_kodes = [d["kode"] for d in data]
642:             paid_map: dict[str, int] = {}
643:             for chunk in iter_chunks(pi_kodes, 500):
644:                 ph_q = ",".join("?" for _ in chunk)
645:                 agg_rows = c.execute(
646:                     f"SELECT pl.purchase_invoice_kode, SUM(pl.nominal_alokasi) AS total_paid "
647:                     f"FROM payment_out_lines pl "
648:                     f"JOIN payment_out_header ph ON pl.header_kode = ph.kode "
649:                     f"WHERE pl.purchase_invoice_kode IN ({ph_q}) AND ph.branch_id = ? "
650:                     f"AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT') "
651:                     f"GROUP BY pl.purchase_invoice_kode",
652:                     tuple(chunk) + (branch_id,),
653:                 ).fetchall()
654:                 for ar in agg_rows:
655:                     paid_map[ar["purchase_invoice_kode"]] = int(ar["total_paid"] or 0)
656:             for d in data:
657:                 paid_val = paid_map.get(d["kode"], 0)
658:                 d["total_paid"] = paid_val
659:                 d["sisa_hutang"] = int(d["total"] or 0) - paid_val
660:     return [_invoice_response(d) for d in data]
```

### 5.3. `get_invoice` (L663-769)

```python
663: # [OVERRIDE FROZEN FILE — WAVE 5A: P2P-02B-12 Isolasi branch_id & ref_module AP]
664: # [OVERRIDE FROZEN FILE — TIKET T-02B, 2026-11-19]
665: # Perbaikan get_invoice: sertakan jenis pajak (tax_rates JOIN tax_jenis) serta ringkasan
666: # total_bruto, total_diskon, dpp_net, ppn, dan pph secara eksak (backward compatible).
667: @router.get("/purchase/invoices/{inv_kode}")
668: def get_invoice(inv_kode: str):
669:     with db() as c:
670:         branch_id = get_current_branch_id(c)
671:         inv = row(c.execute(
672:             "SELECT pi.*, v.nama as vendor_nama "
673:             "FROM purchase_invoices pi "
674:             "LEFT JOIN vendors v ON pi.vendor_kode=v.kode "
675:             "WHERE pi.kode=? AND pi.branch_id=?", (inv_kode, branch_id)
676:         ).fetchone())
677:         if not inv:
678:             raise HTTPException(404, "Invoice tidak ditemukan")
679: 
680:         inv['lines'] = rows(c.execute(
681:             "SELECT pil.* "
682:             "FROM purchase_invoice_lines pil "
683:             "WHERE pil.header_kode=? ORDER BY pil.id",
684:             (inv_kode,)
685:         ).fetchall())
686:         total_bruto_sen = (
687:             sum(int(line.get('nominal') or 0) for line in inv['lines'])
688:             if inv['lines']
689:             else int(inv.get('total_before_tax') or 0)
690:         )
691:         total_diskon_sen = sum(int(line.get('nominal_diskon') or 0) for line in inv['lines'])
692:         dpp_net_sen = (
693:             (total_bruto_sen - total_diskon_sen)
694:             if inv['lines']
695:             else int(inv.get('total_before_tax') or 0)
696:         )
697:         tax_row_count = 0
698:         raw_ppn_sen = 0
699:         raw_pb1_sen = 0
700:         raw_pph_sen = 0
701: 
702:         for line in inv['lines']:
703:             line['nominal'] = _money_response(line['nominal'])
704:             line['nominal_diskon'] = _money_response(line['nominal_diskon'])
705:             line['taxes'] = rows(c.execute(
706:                 "SELECT t.*, tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp, "
707:                 "UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis "
708:                 "FROM purchase_invoice_line_taxes t "
709:                 "LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode "
710:                 "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
711:                 "WHERE t.invoice_kode = ? AND t.line_id = ?",
712:                 (inv_kode, line['id'])
713:             ).fetchall())
714:             for tax in line['taxes']:
715:                 t_sen = int(tax.get('tax_nominal') or 0)
716:                 tax_row_count += 1
717:                 tax_jenis = str(tax.get('jenis') or '').upper()
718:                 if tax_jenis == 'PPN':
719:                     raw_ppn_sen += t_sen
720:                 elif tax_jenis == 'PB1':
721:                     raw_pb1_sen += t_sen
722:                 elif tax_jenis == 'PPH':
723:                     raw_pph_sen += t_sen
724:                 tax['tax_nominal'] = _money_response(t_sen)
725: 
726:         ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
727:             dpp_sen=dpp_net_sen,
728:             total_tax_hdr=int(inv.get('total_tax') or 0),
729:             total_sen=int(inv.get('total') or 0),
730:             tax_row_count=tax_row_count,
731:             ppn_sen=raw_ppn_sen,
732:             pb1_sen=raw_pb1_sen,
733:             pph_sen=raw_pph_sen,
734:         )
735:         inv['total_bruto'] = _money_response(total_bruto_sen)
736:         inv['total_diskon'] = _money_response(total_diskon_sen)
737:         inv['dpp_net'] = _money_response(dpp_net_sen)
738:         inv['ppn'] = _money_response(ppn_sen)
739:         inv['pb1'] = _money_response(pb1_sen)
740:         inv['pph'] = _money_response(pph_sen)
741: 
742:         inv['payments'] = rows(c.execute(
743:             "SELECT p.*, pl.nominal_alokasi, bs.index_id as bank_index "
744:             "FROM payment_out_lines pl "
745:             "JOIN payment_out_header p ON pl.header_kode=p.kode "
746:             "LEFT JOIN bank_statements bs ON bs.ref_kode = p.kode "
747:             "AND bs.ref_module = 'payment_out_header' AND bs.branch_id = p.branch_id "
748:             "WHERE pl.purchase_invoice_kode=? AND p.branch_id = ? "
749:             "AND UPPER(COALESCE(p.status, '')) NOT IN ('VOID', 'DRAFT') ORDER BY p.tanggal",
750:             (inv_kode, branch_id)
751:         ).fetchall())
752:         for pay in inv['payments']:
753:             pay['nominal_total'] = _money_response(pay['nominal_total'])
754:             pay['nominal_alokasi'] = _money_response(pay['nominal_alokasi'])
755: 
756:         total_paid = _scalar(c,
757:             "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
758:             "JOIN payment_out_header ph ON pl.header_kode = ph.kode "
759:             "WHERE pl.purchase_invoice_kode=? AND ph.branch_id = ? "
760:             "AND UPPER(COALESCE(ph.status, '')) NOT IN ('VOID', 'DRAFT')",
761:             (inv_kode, branch_id)
762:         )
763:         inv['total_paid'] = total_paid
764:         inv['sisa_hutang'] = inv['total'] - total_paid
765: 
766:         # Auto-match candidates
767:         inv['bank_candidates'] = _auto_match_bank_stmt(c, inv['vendor_kode'], inv['total'] - total_paid, inv['tanggal'])
768: 
769:     return _invoice_response(inv)
```

### 5.4. `void_purchase_invoice` (L1254-1404)

```python
1254: # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — WS-3 Zero-Trust Actor Identity Purge]
1255: @router.delete("/purchase/invoices/{inv_kode}")
1256: # [OVERRIDE FROZEN FILE — WAVE 5A: P2P-02B-12 Isolasi branch_id & ref_module AP]
1257: def void_purchase_invoice(inv_kode: str, user: dict = Depends(get_current_user)):
1258:     actor = user.get("username") if isinstance(user, dict) else None
1259:     if not actor:
1260:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1261:     with db() as c:
1262:         inv = row(c.execute("SELECT * FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone())
1263:         if not inv:
1264:             raise HTTPException(404)
1265: 
1266:         # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
1267:         # Void hanya boleh dilakukan oleh cabang pemilik invoice.
1268:         current_branch = get_current_branch_id(c)
1269:         if inv.get('branch_id', current_branch) != current_branch:
1270:             raise HTTPException(
1271:                 403,
1272:                 "Otorisasi ditolak. Invoice ini milik cabang lain dan tidak dapat di-void dari node ini."
1273:             )
1274:         # ────────────────────────────────────────────────────────────────────
1275: 
1276:         if inv['status'] != 'DRAFT':
1277:             check_period_lock(c, inv['tanggal'])
1278:         if inv['status'] == TransactionStatus.VOID.value:
1279:             raise HTTPException(400, "Invoice sudah di-void")
1280:         if inv['status'] in (TransactionStatus.PARTIAL.value, TransactionStatus.LUNAS.value):
1281:             raise HTTPException(400, "Tidak bisa void invoice yang sudah ada pembayaran. Void pembayaran dulu.")
1282: 
1283:         settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_out_lines pl JOIN payment_out_header ph ON pl.header_kode = ph.kode WHERE pl.purchase_invoice_kode=? AND ph.branch_id = ? AND ph.status <> 'VOID'", (inv_kode, current_branch))
1284:         if settlement_count > 0:
1285:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")
1286: 
1287:         # ── GUARD: Hanging Settlement Liability ──────────────────────────────
1288:         bank_settlement_count = _scalar(
1289:             c,
1290:             "SELECT COUNT(*) FROM bank_statements "
1291:             "WHERE branch_id = ? AND status = 'POSTED' "
1292:             "AND ref_module IN ('purchase_invoices', 'journal') AND ref_kode IN (?, ?)",
1293:             (current_branch, inv_kode, inv.get('journal_kode') or inv_kode),
1294:         )
1295:         if bank_settlement_count > 0:
1296:             raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki mutasi bank (Bank Statement) aktif yang tertaut. Batalkan pelunasan Bank terlebih dahulu.")
1297: 
1298:         # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
1299:         from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
1300:         has_ppn_ledger = bool(_scalar(
1301:             c,
1302:             "SELECT 1 FROM tax_ledger_entries "
1303:             "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'purchase' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
1304:             (inv_kode, current_branch),
1305:         ))
1306:         assert_commercial_tax_not_settled(
1307:             c,
1308:             current_branch,
1309:             no_dokumen=inv_kode,
1310:             tanggal=str(inv.get("tanggal") or ""),
1311:             has_ppn=has_ppn_ledger,
1312:             affects_umkm=False,
1313:         )
1314: 
1315:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — WS-2 Cascade Void of Auto-Movements, 2026-09-04]
1316:         # Guard Blok A removed because _void_movement_core cascade-voids movements and their auto-generated
1317:         # journals safely (void_journal). Blocking on the movement's own journal prevented any non-project invoice
1318:         # from being voided. Physical stock availability is strictly enforced by _void_movement_core and Guard Blok B.
1319: 
1320:         # ── GUARD BLOK B: Cek lot barang dari invoice sudah keluar gudang ──────
1321:         lots_already_out = _scalar(c,
1322:             """SELECT COUNT(*) FROM inv_movement_lines iml_out
1323:                JOIN inv_movements im_out ON im_out.kode = iml_out.header_kode
1324:                WHERE im_out.jenis IN ('OUT', 'TRANSFER')
1325:                  AND im_out.status = 'POSTED'
1326:                  AND iml_out.lot_id IN (
1327:                      SELECT iml_in.lot_id
1328:                      FROM inv_movement_lines iml_in
1329:                      JOIN inv_movements im_in ON im_in.kode = iml_in.header_kode
1330:                      WHERE im_in.ref_dokumen = ?
1331:                        AND iml_in.lot_id IS NOT NULL
1332:                  )""",
1333:             (f"INV-{inv_kode}",)
1334:         )
1335:         if lots_already_out > 0:
1336:             raise HTTPException(400,
1337:                 "Void gagal: sebagian atau seluruh barang dari invoice ini "
1338:                 "sudah dikeluarkan dari gudang. Void tidak dapat dilanjutkan."
1339:             )
1340: 
1341:         # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
1342:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
1343:         # otorisasi pemilik 2026-09-02] FIX pre-existing: urutan unwind HARUS
1344:         # LIFO (ghost OUT dibatalkan sebelum IN). Urutan lama (IN dulu) selalu
1345:         # gagal "stok tidak cukup untuk reversal" pada invoice ghost-movement
1346:         # proyek karena stok neto memang nol.
1347:         movements_to_void = rows(
1348:             c.execute(
1349:                 "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED' ORDER BY kode DESC",
1350:                 (f"INV-{inv_kode}",)
1351:             ).fetchall()
1352:         )
1353:         for mv in movements_to_void:
1354:             # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3b,
1355:             # otorisasi pemilik 2026-09-02] FIX pre-existing crash: signature
1356:             # _void_movement_core kini mewajibkan branch_id (drift antar file
1357:             # frozen) — tanpa itu SEMUA void invoice ber-movement gagal TypeError.
1358:             _void_movement_core(
1359:                 c,
1360:                 movement_kode=mv["kode"],
1361:                 void_reason=f"Cascade void dari invoice {inv['kode']}", allow_source_cascade=True,
1362:                 branch_id=inv.get('branch_id', current_branch),
1363:                 void_by='system'
1364:             )
1365: 
1366:         # Void journal
1367:         rev_jnl_kode = ""
1368:         if inv['journal_kode']:
1369:             rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)
1370: 
1371:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
1372:         # Netralisir residu subledger pajak saat invoice di-void secara non-destructive (tanpa DELETE FROM).
1373:         tax_rows_reversed = reverse_tax_ledger_entries(
1374:             c,
1375:             modul_sumber_in=("purchase", "purchase_invoice", "purchase_invoice_wht"),
1376:             branch_id=inv.get('branch_id', current_branch),
1377:             no_dokumen=inv_kode,
1378:             reversal_ref=rev_jnl_kode or inv_kode,
1379:             created_by=actor,
1380:         )
1381: 
1382:         if tax_rows_reversed:
1383:             write_audit(
1384:                 c,
1385:                 table='tax_ledger_entries',
1386:                 record_id=inv_kode,
1387:                 action='INSERT',
1388:                 old_value={"reversed_entries": tax_rows_reversed, "reason": f"Cascade void invoice {inv_kode}"},
1389:                 user=actor
1390:             )
1391: 
1392:         now = get_current_time_str()
1393:         c.execute(
1394:             "UPDATE purchase_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
1395:             (TransactionStatus.VOID.value, now, actor, inv_kode)
1396:         )
1397:         write_audit(c, table='purchase_invoices', record_id=inv_kode, action='UPDATE', old_value=inv, user=actor)
1398: 
1399:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — PO-MATCH F3, otorisasi
1400:         # pemilik 2026-09-02] LUNAK: PO yang ditaut invoice yang di-void terbuka
1401:         # kembali (CLOSED/PARTIAL → dihitung ulang dari konsumsi kumulatif).
1402:         if inv.get('po_kode'):
1403:             sync_po_status(c, inv['po_kode'])
1404:     return {"ok": True}
```
