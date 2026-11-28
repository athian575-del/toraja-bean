# T-12 TAHAP C — HASIL EKSEKUSI K-15 (SAPU BERSIH PROYEK, PAYROLL, HYGIENE & BUILD)

**Tanggal Eksekusi:** 2026-11-19  
**Tiket:** `T-12` (Keputusan **`K-15`**)  
**Status Fase:** Tahap C Selesai — Menunggu Counter-Audit  
**Baseline DB Production (`dbx\coffee - REMBRANDT.db`):** `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` *(100% identik sebelum & sesudah eksekusi; zero DB mutation)*

---

## 1. RINGKASAN EKSEKUSI & INVENTARIS BERKAS DISENTUH

### A. Status `[OVERRIDE FROZEN FILE]`
- `core/po_match_service.py` — status `[FULL FROZEN FILE]`, diotorisasi **`[OVERRIDE FROZEN FILE]`** secara bedah presisi khusus fungsi `get_variance_report` (`F-27`). Berkas sudah dalam keadaan tidak terkunci OS (`IsReadOnly = False`); setelah counter-audit selesai, pengguna perlu menjalankan kembali penguncian (`01_LOCK_AI.bat`) sesuai protokol frozen.

### B. Berkas Kode, Test & Log yang Dimodifikasi/Dibuat
1. `frontend-v2/src/pages/ContractorBillingPage.jsx` (`F-07` poin 3): mengganti pembacaan key `coa_revenue_kode` -> `resolved_revenue_coa` pada `L2566`.
2. `routes/contractor_billing_api.py` (`F-07` poin 4): menambahkan `AND ph.branch_id = ?` pada kueri `dp_payments` (`L884`) dan `AND branch_id = ?` + `AND UPPER(status) = 'POSTED'` pada kueri `billed_termin_rows` (`L942, L944`) di `get_project_billing_context`.
3. `core/po_match_service.py` (`F-27` Opsi A, `[OVERRIDE FROZEN FILE]`): menambahkan kueri agregasi `realisasi_petty_cash` (`petty_cash_lines` JOIN `petty_cash pc` & `pc_ptj` + rantai `rab_*` APPROVED/aktif + isolasi `branch_id`) dan menyertakan `realisasi_invoice`, `realisasi_petty_cash`, `realisasi_total`, `deviasi_pagu_vs_realisasi`, serta `flag` pada `components` dan `total` di `get_variance_report`.
4. `routes/import_routes.py` (`F-23` Opsi A): mengimpor `validate_ptkp_for_entity`, menambah helper `_sync_imported_tax_profile`, memvalidasi PTKP sebelum `INSERT`/`UPDATE` pada `import_karyawan` dan `import_tukang`, menambahkan kolom-13 opsional `status_ptkp` pada `template_tukang` & `import_tukang` (mempertahankan `status_ptkp` worker eksisting jika file 12 kolom), memperbaiki `npwp_ada`, menyelaraskan `employees.status_ptkp`/`workers.status_ptkp` (`NULL` untuk Non-Pemotong tanpa PTKP) dan `personnel_tax_profiles.status_ptkp` (`'-'` jika kosong), serta menangkap `HTTPException` per baris.
5. `payroll/repositories/payroll_payment_repo.py` (`F-21` poin 2 Opsi 1): mengganti `INSERT OR IGNORE INTO sumber_dana` menjadi `INSERT INTO sumber_dana ... ON CONFLICT(kode) DO NOTHING` pada `ensure_corporate_sources` agar portabel SQLite & PostgreSQL.
6. `core/settings_hygiene.py` (`F-62` Opsi 1): mendaftarkan `"pajak_resto_aktif"` pada `DEAD_ORPHAN_CANDIDATES`.
7. `frontend-v2/package.json` (`F-09` Opsi 1): menghapus skrip yatim `"prebuild": "python ../tools/sync_sidebar.py --check"`.
8. `tests/test_t12_sapu_bersih.py`: berkas uji regresi terisolasi baru (`5` kasus uji menggunakan `tmp_path`).
9. `AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md`: pembaruan append-only status `F-07`, `F-09`, `F-10`, `F-12`, `F-21`, `F-23`, `F-27` -> `SELESAI`, backfill `F-60`, `F-61`, `F-62` & `K-13`, pencatatan `F-66`, `F-67`, `F-68` sebagai `OPEN`, serta penambahan **`K-15`**.

### C. Batas Larangan (`Zero-Touch Compliance`)
- `migrations/runner.py`: **TIDAK DISENTUH** (Zero DDL Change).
- `dbx\coffee - REMBRANDT.db`: **TIDAK DISENTUH** (SHA256 tetap identik).
- `payroll/repositories/employee_repo.py` & `payroll/repositories/worker_repo.py`: **TIDAK DISENTUH** (`F-68` dicatat `OPEN`).
- `F-66`, `F-67`, `F-68`: **TIDAK DIPERBAIKI** di `T-12` (tetap `OPEN` di log).
- `git diff`: **TIDAK DIGUNAKAN**.

---

## 2. SALINAN KODE VERBATIM PASCA-EDIT (NOMOR BARIS LENGKAP, ZERO TRUNCATION)

### 2.1 `frontend-v2/src/pages/ContractorBillingPage.jsx` (`L2556-2570`)
```jsx
2556:             <div className="grid grid-cols-2 gap-3 pt-1 border-t border-[var(--color-border)]/50">
2557:               <div>
2558:                 <span className="text-[var(--color-muted)]">Periode Kontrak:</span>
2559:                 <p className="text-[var(--color-text)] font-medium">
2560:                   {projectCtx?.project?.tanggal_mulai || '-'} s/d {projectCtx?.project?.tanggal_selesai || '-'}
2561:                 </p>
2562:               </div>
2563:               <div>
2564:                 <span className="text-[var(--color-muted)]">Akun Pendapatan GL (COA Revenue):</span>
2565:                 <p className="font-mono font-medium text-[var(--color-blue)]">
2566:                   {projectCtx?.project?.resolved_revenue_coa || '-'}
2567:                 </p>
2568:               </div>
2569:             </div>
```

### 2.2 `routes/contractor_billing_api.py` (`L874-888` & `L936-947`)
```python
874:         # Jalur B: Penerimaan Uang Muka (DP) yang POSTED
875:         dp_payments = rows(c.execute(
876:             """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
877:                       ph.no_ref_eksternal, ph.nominal_total as nominal_sen,
878:                       ph.keterangan as keterangan,
879:                       ba.bank_nama, ba.no_rekening
880:                FROM payment_in_header ph
881:                LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
882:                WHERE ph.anchor_1 = 'DP'
883:                  AND UPPER(ph.status) = 'POSTED'
884:                  AND ph.branch_id = ?
885:                  AND (ph.customer_kode = ? OR ph.link_01 = ?)
886:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
887:             (branch_id, cust_kode, project_kode),
888:         ).fetchall())
```

```python
936:         # 3b. Hitung Riwayat Akumulasi Termin yang sudah POSTED untuk Proyek Ini dari tabel kwitansi
937:         billed_termin_rows = rows(c.execute(
938:             """SELECT kode, tanggal, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
939:                       dp_potongan_sen, retensi_potongan_sen, dpp_sen, ppn_sen, nominal_tagihan_sen, link_02
940:                FROM kwitansi
941:                WHERE cost_center = ?
942:                  AND branch_id = ?
943:                  AND tipe IN ('TERMIN', 'LANGSUNG')
944:                  AND UPPER(status) = 'POSTED'
945:                ORDER BY tanggal ASC, kode ASC""",
946:             (project_kode, branch_id),
947:         ).fetchall())
```

### 2.3 `core/po_match_service.py` (`L314-458` — `[OVERRIDE FROZEN FILE]`)
```python
314: # [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
315: def get_variance_report(c, project_kode: str) -> dict:
316:     """
317:     Per rab_komponen pada versi RAB APPROVED milik proyek:
318:       pagu                 = rab_komponen.total (rencana)
319:       komitmen             = Σ (harga × qty) purchase_order_lines yang menaut komponen
320:       realisasi_invoice    = Σ purchase_invoice_lines.nominal (invoice aktif) yang menaut
321:       realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
322:       realisasi_total      = realisasi_invoice + realisasi_petty_cash
323:       deviasi              = realisasi_total − pagu
324:       flag                 = OK | RISK (komitmen > pagu) | OVER (realisasi_total > pagu)
325:     Komitmen dan realisasi dilaporkan berdampingan (tidak digabung) agar
326:     drift tiap tahap terbaca terpisah: rencana → pesan → tagih/kas kecil.
327:     """
328:     project = c.execute(
329:         "SELECT kode, nama_proyek, cost_center, status FROM rab_project WHERE kode = ?",
330:         (project_kode,)
331:     ).fetchone()
332:     if project is None:
333:         raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
334:     project = dict(project)
335: 
336:     rows = c.execute(
337:         """
338:         SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
339:                rk.inv_item_kode
340:         FROM rab_komponen rk
341:         JOIN rab_item  ri ON ri.kode = rk.item_kode
342:         JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
343:         JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
344:         JOIN rab_version rv ON rv.kode = rf.version_kode
345:         WHERE rv.project_kode = ? AND rv.status = 'APPROVED' AND rv.is_active = 1
346:         ORDER BY ri.kode, rk.kode
347:         """,
348:         (project_kode,)
349:     ).fetchall()
350: 
351:     komitmen = {
352:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
353:             f"""
354:             SELECT pol.rab_komponen_kode AS k,
355:                    SUM(pol.harga * pol.qty) AS v
356:             FROM purchase_order_lines pol
357:             WHERE pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
358:             GROUP BY pol.rab_komponen_kode
359:             """,
360:             (project_kode,)
361:         ).fetchall()
362:     }
363:     realisasi = {
364:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
365:             f"""
366:             SELECT pil.rab_komponen_kode AS k,
367:                    SUM(pil.nominal) AS v
368:             FROM purchase_invoice_lines pil
369:             JOIN purchase_invoices pi ON pi.kode = pil.header_kode
370:             WHERE pi.is_active = 1 AND pi.status != 'VOID'
371:               AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
372:             GROUP BY pil.rab_komponen_kode
373:             """,
374:             (project_kode,)
375:         ).fetchall()
376:     }
377:     realisasi_petty_cash = {
378:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
379:             """
380:             SELECT pl.rab_komponen_kode AS k,
381:                    COALESCE(SUM(pl.nominal), 0) AS v
382:             FROM petty_cash_lines pl
383:             JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
384:             JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
385:             JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
386:             JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
387:             JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
388:             JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
389:             JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
390:             JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
391:             WHERE rv_chk.project_kode = ?
392:               AND UPPER(rv_chk.status) = 'APPROVED'
393:               AND COALESCE(rv_chk.is_active, 1) = 1
394:               AND UPPER(pc.tipe) = 'KELUAR'
395:               AND COALESCE(pc.is_void, 0) = 0
396:               AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
397:               AND COALESCE(pc.is_active, 1) = 1
398:               AND pc.branch_id = rp_chk.branch_id
399:               AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
400:               AND UPPER(pc_ptj.status) = 'LUNAS'
401:               AND COALESCE(pc_ptj.is_void, 0) = 0
402:               AND COALESCE(pc_ptj.is_active, 1) = 1
403:               AND pc_ptj.branch_id = rp_chk.branch_id
404:               AND pl.rab_komponen_kode IS NOT NULL
405:             GROUP BY pl.rab_komponen_kode
406:             """,
407:             (project_kode,)
408:         ).fetchall()
409:     }
410: 
411:     components = []
412:     tot_pagu = tot_kom = tot_rea_inv = tot_rea_pc = tot_rea_total = 0
413:     for r in rows:
414:         d = dict(r)
415:         k = d['komponen_kode']
416:         pagu = int(d['pagu'] or 0)
417:         kom = komitmen.get(k, 0)
418:         rea_inv = realisasi.get(k, 0)
419:         rea_pc = realisasi_petty_cash.get(k, 0)
420:         rea_total = rea_inv + rea_pc
421:         tot_pagu += pagu
422:         tot_kom += kom
423:         tot_rea_inv += rea_inv
424:         tot_rea_pc += rea_pc
425:         tot_rea_total += rea_total
426:         if rea_total > pagu:
427:             flag = 'OVER'
428:         elif kom > pagu:
429:             flag = 'RISK'
430:         else:
431:             flag = 'OK'
432:         components.append({
433:             'komponen_kode': k,
434:             'uraian': d['uraian'],
435:             'tipe': d['tipe'],
436:             'inv_item_kode': d['inv_item_kode'],
437:             'pagu': pagu,
438:             'komitmen_po': kom,
439:             'realisasi_invoice': rea_inv,
440:             'realisasi_petty_cash': rea_pc,
441:             'realisasi_total': rea_total,
442:             'deviasi_pagu_vs_realisasi': rea_total - pagu,
443:             'flag': flag,
444:         })
445: 
446:     return {
447:         'project_kode': project_kode,
448:         'nama_proyek': project['nama_proyek'],
449:         'cost_center': project['cost_center'],
450:         'components': components,
451:         'total': {
452:             'pagu': tot_pagu,
453:             'komitmen_po': tot_kom,
454:             'realisasi_invoice': tot_rea_inv,
455:             'realisasi_petty_cash': tot_rea_pc,
456:             'realisasi_total': tot_rea_total,
457:         },
458:     }
```

### 2.4 `routes/import_routes.py` (`L15-17`, `L59-81`, `L112-347`)
```python
15: from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch
16: from payroll.core.validation import validate_ptkp_for_entity
17: from datetime import datetime, timedelta
```

```python
59: @router.get("/template-tukang")
60: def template_tukang():
61:     check_openpyxl()
62:     with db() as c:
63:         groups = rows(c.execute("SELECT id,kode,nama FROM labor_groups WHERE is_active=1 ORDER BY kode").fetchall())
64:     wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Tukang"
65:     cols = ["group_kode*","nama*","jabatan* (Mandor/Tukang/Kenek)","no_ktp","npwp","no_telp",
66:             "alamat","tgl_lahir (YYYY-MM-DD)","bank_nama","bank_rekening","is_active (1/0)","bank_atas_nama",
67:             "status_ptkp (opsional jika non-pemotong)"]
68:     sh(ws, 1, cols)
69:     contoh = [
70:         ["GRP-01","Ahmad Mandor","Mandor","3271000000000001","","0812-0000-0001","Jakarta","1985-06-15","BCA","1234567890",1,"Ahmad Mandor",""],
71:         ["GRP-01","Budi Tukang","Tukang","3271000000000002","","","","","","",1,"",""],
72:     ]
73:     for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
74:     ws.freeze_panes = "A2"; aw(ws)
75:     ws_grp = wb.create_sheet("Daftar Grup (Referensi)")
76:     sh(ws_grp, 1, ["Kode Grup","Nama Grup"])
77:     for i, g in enumerate(groups, 2): sd(ws_grp, i, [g['kode'], g['nama']], alt=(i%2==0))
78:     if not groups:
79:         ws_grp.cell(row=2, column=1, value="(belum ada grup - buat dulu di aplikasi)")
80:     ws_grp.column_dimensions['A'].width = 15; ws_grp.column_dimensions['B'].width = 30
81:     return buf_response(wb, "template_tukang.xlsx")
```

```python
112: def _sync_imported_tax_profile(
113:     c,
114:     *,
115:     person_kode: str,
116:     kat_emp: str,
117:     npwp: str,
118:     status_ptkp: str | None,
119:     berlaku_mulai: str,
120:     branch_id: int,
121:     now: str,
122: ) -> None:
123:     ptp_ptkp = status_ptkp if status_ptkp else "-"
124:     upd = c.execute(
125:         "UPDATE personnel_tax_profiles "
126:         "SET npwp = ?, status_ptkp = ?, branch_id = ?, updated_at = ?, updated_by = ? "
127:         "WHERE person_kode = ? AND kat_emp = ? AND is_active = 1",
128:         (npwp, ptp_ptkp, branch_id, now, "import-excel", person_kode, kat_emp),
129:     )
130:     if upd.rowcount == 0:
131:         c.execute(
132:             "INSERT INTO personnel_tax_profiles "
133:             "(person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id, created_at, created_by) "
134:             "VALUES (?, ?, 'GROSS', ?, ?, ?, 1, ?, ?, 'import-excel') "
135:             "ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET "
136:             "kat_emp = excluded.kat_emp, npwp = excluded.npwp, status_ptkp = excluded.status_ptkp, "
137:             "is_active = 1, branch_id = excluded.branch_id, updated_at = excluded.created_at, updated_by = excluded.created_by",
138:             (person_kode, kat_emp, npwp, ptp_ptkp, berlaku_mulai, branch_id, now),
139:         )
140: 
141: 
142: @router.post("/karyawan")
143: async def import_karyawan(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
144:     if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
145:         raise HTTPException(400, "Tipe file tidak valid. Harus format Excel (.xlsx)")
146:     check_openpyxl()
147:     content = await file.read()
148:     try:
149:         wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
150:     except Exception as e:
151:         _log.error("Unhandled exception", exc_info=True)
152:         raise HTTPException(400, f"File tidak valid: {e}")
153:     results = {"imported": 0, "skipped": 0, "errors": []}
154:     with db() as c:
155:         # ==============================================================================
156:         # [CONSOLIDATED TO core.settings.assert_head_branch]
157:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
158:         # current_branch = get_current_branch_id(c)
159:         # if current_branch != get_head_branch_id(c):
160:         #     raise HTTPException(403, "Otorisasi ditolak. Master Data hanya dapat diimpor di Kantor Pusat.")
161:         # ==============================================================================
162:         current_branch = assert_head_branch(c, "Master Data")
163: 
164:         for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
165:             if not r or not r[0] or not r[1]: continue
166:             kode = str(r[0]).strip(); nama = str(r[1]).strip()
167:             if not kode or not nama: results["skipped"] += 1; continue
168:             try:
169:                 now = get_current_time_str()
170:                 npwp_val = str(r[5] or '').strip()
171:                 npwp_ada_val = 1 if npwp_val else 0
172:                 raw_ptkp = str(r[14] or '').strip() if len(r) > 14 else ''
173:                 clean_ptkp = validate_ptkp_for_entity(c, raw_ptkp)
174:                 tgl_masuk_val = str(r[9] or '').strip()
175:                 c.execute(
176:                     "INSERT INTO employees"
177:                     "(kode,nama,jabatan,divisi,no_ktp,npwp,npwp_ada,no_telp,alamat,gaji_pokok,tgl_masuk,status,ikut_bpjs_kes,no_bpjs_kes,ikut_bpjs_tk,no_bpjs_tk, "
178:                     "email, status_ptkp, bank_nama, bank_rekening, "
179:                     "created_at, created_by, updated_at, updated_by, branch_id) "
180:                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
181:                     "ON CONFLICT(kode) DO UPDATE SET "
182:                     "nama=excluded.nama, jabatan=excluded.jabatan, divisi=excluded.divisi, no_ktp=excluded.no_ktp, "
183:                     "npwp=excluded.npwp, npwp_ada=excluded.npwp_ada, no_telp=excluded.no_telp, alamat=excluded.alamat, "
184:                     "gaji_pokok=excluded.gaji_pokok, tgl_masuk=excluded.tgl_masuk, status=excluded.status, "
185:                     "ikut_bpjs_kes=excluded.ikut_bpjs_kes, no_bpjs_kes=excluded.no_bpjs_kes, "
186:                     "ikut_bpjs_tk=excluded.ikut_bpjs_tk, no_bpjs_tk=excluded.no_bpjs_tk, "
187:                     "email=excluded.email, status_ptkp=excluded.status_ptkp, bank_nama=excluded.bank_nama, "
188:                     "bank_rekening=excluded.bank_rekening, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
189:                     (kode, nama,
190:                      str(r[2] or '').strip(), str(r[3] or '').strip(),
191:                      str(r[4] or '').strip(), npwp_val, npwp_ada_val,
192:                      str(r[6] or '').strip(), str(r[7] or '').strip(),
193:                      to_sen(Decimal(str(r[8]).strip() or '0')) if r[8] else to_sen(0),
194:                      tgl_masuk_val, str(r[10] or 'Aktif').strip(),
195:                      1 if str(r[11] or '').strip() not in ('', '-', '0') else 0,
196:                      str(r[11] or '').strip() if str(r[11] or '').strip() not in ('', '-', '0') else None,
197:                      1 if str(r[12] or '').strip() not in ('', '-', '0') else 0,
198:                      str(r[12] or '').strip() if str(r[12] or '').strip() not in ('', '-', '0') else None,
199:                      str(r[13] or '').strip() if len(r) > 13 else '',
200:                      clean_ptkp,
201:                      str(r[15] or '').strip() if len(r) > 15 else '',
202:                      str(r[16] or '').strip() if len(r) > 16 else '',
203:                      now, "import-excel", now, "import-excel", current_branch)
204:                 )
205:                 if c.rowcount:
206:                     _sync_imported_tax_profile(
207:                         c,
208:                         person_kode=kode,
209:                         kat_emp="EMPLOYEE",
210:                         npwp=npwp_val,
211:                         status_ptkp=clean_ptkp,
212:                         berlaku_mulai=(tgl_masuk_val[:10] if tgl_masuk_val else now[:10]),
213:                         branch_id=current_branch,
214:                         now=now,
215:                     )
216:                     results["imported"] += 1
217:                 else:
218:                     results["skipped"] += 1
219:                     results["errors"].append(f"Baris {i}: Gagal menyimpan/update Kode '{kode}'")
220:             except HTTPException as he:
221:                 results["skipped"] += 1
222:                 results["errors"].append(f"Baris {i}: {he.detail}")
223:             except Exception as e:
224:                 _log.error("Unhandled exception", exc_info=True)
225:                 results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
226:     return results
227: 
228: @router.post("/tukang")
229: async def import_tukang(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
230:     if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
231:         raise HTTPException(400, "Tipe file tidak valid. Harus format Excel (.xlsx)")
232:     check_openpyxl()
233:     content = await file.read()
234:     try:
235:         wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
236:     except Exception as e:
237:         _log.error("Unhandled exception", exc_info=True)
238:         raise HTTPException(400, f"File tidak valid: {e}")
239:     results = {"imported": 0, "skipped": 0, "errors": []}
240:     with db() as c:
241:         # ==============================================================================
242:         # [CONSOLIDATED TO core.settings.assert_head_branch]
243:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
244:         # current_branch = get_current_branch_id(c)
245:         # if current_branch != get_head_branch_id(c):
246:         #     raise HTTPException(403, "Otorisasi ditolak. Master Data hanya dapat diimpor di Kantor Pusat.")
247:         # ==============================================================================
248:         current_branch = assert_head_branch(c, "Master Data")
249: 
250:         group_map = {r['kode']: r['id'] for r in c.execute(
251:             "SELECT kode,id FROM labor_groups WHERE is_active=1"
252:         ).fetchall()}
253:         for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
254:             if not r or not r[0] or not r[1]: continue
255:             gkode = str(r[0]).strip(); nama = str(r[1]).strip()
256:             jabatan = str(r[2] or 'Tukang').strip()
257:             if gkode not in group_map:
258:                 results["skipped"] += 1
259:                 results["errors"].append(f"Baris {i}: Grup '{gkode}' tidak ditemukan"); continue
260:             if jabatan not in ('Mandor','Tukang','Kenek'): jabatan = 'Tukang'
261:             try:
262:                 no_ktp = str(r[3] or '').strip()
263:                 existing = c.execute(
264:                     "SELECT id FROM labor_members WHERE group_id=? AND LOWER(nama)=LOWER(?) AND is_active=1",
265:                     (group_map[gkode], nama)
266:                 ).fetchone()
267:                 if existing:
268:                     results["skipped"] += 1
269:                     results["errors"].append(f"Baris {i}: '{nama}' di grup '{gkode}' sudah ada, dilewati"); continue
270:                 now = get_current_time_str()
271:                 npwp_val = str(r[4] or '').strip()
272:                 npwp_ada_val = 1 if npwp_val else 0
273:                 has_ptkp_col = len(r) > 12
274:                 raw_ptkp = str(r[12] or '').strip() if has_ptkp_col else ''
275:                 clean_ptkp = validate_ptkp_for_entity(c, raw_ptkp)
276: 
277:                 worker_kode = None
278:                 existing_worker_ptkp = None
279:                 if no_ktp:
280:                     found = c.execute("SELECT kode, status_ptkp FROM workers WHERE no_ktp=? LIMIT 1", (no_ktp,)).fetchone()
281:                     if found:
282:                         worker_kode = found["kode"]
283:                         existing_worker_ptkp = found["status_ptkp"]
284: 
285:                 if not worker_kode:
286:                     worker_kode = generate_kode(c, 'worker', nama)
287:                     final_worker_ptkp = clean_ptkp
288:                     c.execute(
289:                         "INSERT INTO workers(kode,nama,keahlian,no_ktp,npwp,npwp_ada,no_telp,alamat,tgl_lahir,"
290:                         "status,jenis_pegawai,status_ptkp,ikut_bpjs_kes,ikut_bpjs_tk,bank_nama,bank_rekening,bank_atas_nama,is_active,"
291:                         "created_at,created_by,updated_at,updated_by,branch_id) "
292:                         "VALUES(?,?,?,?,?,?,?,?,?,'Aktif','Harian',?,0,0,?,?,?,1,?,?,?,?,?)",
293:                         (worker_kode, nama, jabatan.upper(), no_ktp, npwp_val, npwp_ada_val,
294:                          str(r[5] or '').strip(), str(r[6] or '').strip(), str(r[7] or '').strip(),
295:                          final_worker_ptkp,
296:                          str(r[8] or '').strip(), str(r[9] or '').strip(),
297:                          str(r[11] or '').strip() if len(r) > 11 else '',
298:                          now, "import-excel", now, "import-excel", current_branch)
299:                     )
300:                 else:
301:                     if has_ptkp_col:
302:                         final_worker_ptkp = clean_ptkp
303:                         c.execute(
304:                             "UPDATE workers SET nama=?, keahlian=?, npwp=?, npwp_ada=?, no_telp=?, alamat=?, tgl_lahir=?, "
305:                             "status_ptkp=?, bank_nama=?, bank_rekening=?, bank_atas_nama=?, updated_at=?, updated_by=? WHERE kode=?",
306:                             (nama, jabatan.upper(), npwp_val, npwp_ada_val, str(r[5] or '').strip(), str(r[6] or '').strip(),
307:                              str(r[7] or '').strip(), final_worker_ptkp, str(r[8] or '').strip(), str(r[9] or '').strip(),
308:                              str(r[11] or '').strip() if len(r) > 11 else '', now, "import-excel", worker_kode)
309:                         )
310:                     else:
311:                         final_worker_ptkp = existing_worker_ptkp
312:                         c.execute(
313:                             "UPDATE workers SET nama=?, keahlian=?, npwp=?, npwp_ada=?, no_telp=?, alamat=?, tgl_lahir=?, "
314:                             "bank_nama=?, bank_rekening=?, bank_atas_nama=?, updated_at=?, updated_by=? WHERE kode=?",
315:                             (nama, jabatan.upper(), npwp_val, npwp_ada_val, str(r[5] or '').strip(), str(r[6] or '').strip(),
316:                              str(r[7] or '').strip(), str(r[8] or '').strip(), str(r[9] or '').strip(),
317:                              str(r[11] or '').strip() if len(r) > 11 else '', now, "import-excel", worker_kode)
318:                         )
319: 
320:                 _sync_imported_tax_profile(
321:                     c,
322:                     person_kode=worker_kode,
323:                     kat_emp="WORKER",
324:                     npwp=npwp_val,
325:                     status_ptkp=final_worker_ptkp,
326:                     berlaku_mulai=now[:10],
327:                     branch_id=current_branch,
328:                     now=now,
329:                 )
330: 
331:                 c.execute(
332:                     "INSERT INTO labor_members"
333:                     "(group_id,worker_kode,nama,jabatan,is_active, "
334:                     "created_at, created_by, updated_at, updated_by, branch_id) "
335:                     "VALUES(?,?,?,?,?,?,?,?,?,?)",
336:                     (group_map[gkode], worker_kode, nama, jabatan,
337:                      1 if len(r) > 10 and str(r[10]).strip() in ('1','true','True','Aktif') else 0,
338:                      now, "import-excel", now, "import-excel", current_branch)
339:                 )
340:                 results["imported"] += 1
341:             except HTTPException as he:
342:                 results["skipped"] += 1
343:                 results["errors"].append(f"Baris {i}: {he.detail}")
344:             except Exception as e:
345:                 _log.error("Unhandled exception", exc_info=True)
346:                 results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
347:     return results
```

### 2.5 `payroll/repositories/payroll_payment_repo.py` (`L94-119`)
```python
94:     @staticmethod
95:     def ensure_corporate_sources(c, head_branch_id):
96:         """Auto-provision corporate payment sources from active settings and bank_accounts."""
97:         if not head_branch_id or int(head_branch_id) <= 0:
98:             return
99:         # 1. Kas Operasional (CASH) dari settings.akun_kas (kosong di Fresh DB -> tidak membuat SD-KAS)
100:         kas_setting = c.execute("SELECT value FROM settings WHERE key='akun_kas'").fetchone()
101:         kas_coa = (kas_setting['value'] if kas_setting else '').strip()
102:         if kas_coa:
103:             c.execute("""
104:                 INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
105:                 VALUES ('SD-KAS', 'Kas Operasional', 'CASH', ?, NULL, 1, ?, 'system')
106:                 ON CONFLICT(kode) DO NOTHING
107:             """, (kas_coa, head_branch_id))
108: 
109:         # 2. Rekening Bank (BANK) dari master bank_accounts aktif
110:         banks = c.execute("SELECT kode, bank_nama, no_rekening, coa_kode FROM bank_accounts WHERE is_active=1").fetchall()
111:         for b in banks:
112:             sd_kode = f"SD-{b['kode']}"
113:             sd_nama = f"{b['bank_nama']} - {b['no_rekening']}"
114:             c.execute("""
115:                 INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
116:                 VALUES (?, ?, 'BANK', ?, ?, 1, ?, 'system')
117:                 ON CONFLICT(kode) DO NOTHING
118:             """, (sd_kode, sd_nama, b['coa_kode'], b['kode'], head_branch_id))
```

### 2.6 `core/settings_hygiene.py` (`L69-75`)
```python
69: DEAD_ORPHAN_CANDIDATES: Dict[str, str] = {
70:     "akun_dana_kerja_mandor": "Key warisan lama tanpa pembaca aktif di backend maupun _ALLOWED_SETTINGS_KEYS.",
71:     "akun_hpp": "Digantikan oleh inv_categories.coa_hpp_kode dan fallback UI inv_coa_hpp.",
72:     "akun_pajak_resto": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
73:     "akun_service_charge": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
74:     "pajak_resto_aktif": "Flag modul F&B lama; pajak daerah PB1 kini dikelola langsung melalui master tax_rates/tax_jenis.",
75: }
```

### 2.7 `frontend-v2/package.json` (`L1-12`)
```json
1: {
2:   "name": "frontend-v2",
3:   "private": true,
4:   "version": "0.0.0",
5:   "type": "module",
6:   "scripts": {
7:     "dev": "vite",
8:     "build": "vite build",
9:     "lint": "eslint .",
10:     "preview": "vite preview"
11:   },
12:   "dependencies": {
```

---

## 3. BUKTI EKSEKUSI TERMINAL MENTAH

### 3.1 Full Regression Suite (`py -m pytest tests/ -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 64 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  1%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  4%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  6%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [  7%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [  9%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 10%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 12%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 14%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 15%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 17%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 18%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 20%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 21%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 23%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 25%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 26%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 28%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 29%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 31%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 32%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 34%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 35%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 37%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 39%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 40%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 42%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 43%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 45%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 46%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 48%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 50%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 51%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 53%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 54%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 56%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 57%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 59%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 60%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 62%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 64%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 65%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 67%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 68%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 70%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 71%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 73%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 75%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 76%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 78%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 79%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 81%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 82%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 84%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 85%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 87%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 89%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 90%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 92%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 93%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 95%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 96%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 98%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 2625 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 2641 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py: 4 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
tests/test_t12_sapu_bersih.py: 1 warning
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 3 warnings
tests/test_t12_sapu_bersih.py: 18 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 1 warning
tests/test_t12_sapu_bersih.py: 6 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 64 passed, 5448 warnings in 27.77s ======================
```

### 3.2 Production Build Frontend (`Set-Location "frontend-v2"; npm run build`)
```text
> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 885 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                           0.48 kB │ gzip:   0.32 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg        796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg      2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                  2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg      2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg      2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg  2,591.98 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg  2,626.07 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg  2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg      2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg      2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg      2,753.67 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg      2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg      2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg      2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg      2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                               2,842.29 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg      2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                               2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg      2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg      2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg      2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg      2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg  2,940.98 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg      2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                               2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg      3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg      3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg      3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg      3,013.95 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg  3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg  3,027.08 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg      3,039.40 kB
dist/assets/login-scene-12-BQygVYiK.jpg                               3,053.37 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg      3,066.83 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg  3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg      3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                               3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg      3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg      3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg      3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg      3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg      3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg      3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg      3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg  3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg      3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg      3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg      3,173.66 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                               3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg      3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg      3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg      3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg      3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg      3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg      3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg      3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg      3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg      3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg      3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg      3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg      3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg      3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg      3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg      3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg      3,299.43 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg      3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg      3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg      3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg      3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg      3,366.40 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg      3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg      3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg      3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg      3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg      3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg      3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg      3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg      3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg      3,442.26 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg      3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg      3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg      3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg      3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg      3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg      3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg      3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg      3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg      3,525.49 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg      3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg      3,544.19 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg      3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg      3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg      3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg      3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg      3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg      3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg      3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg      3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg      3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg      3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg      3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg      3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg      3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg      3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg      3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg      3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg      3,689.73 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg      3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg      3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg      3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg      3,728.59 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg      3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg      3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg      3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg      3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg      3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg      3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg      3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg      3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg      3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg      3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg      3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg      3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg      3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg      3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg      3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg      4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg      4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg      4,083.58 kB
dist/assets/index-DJFc5XBL.css                                          214.38 kB │ gzip:  28.87 kB
dist/assets/index-BItEXObQ.js                                         2,860.28 kB │ gzip: 637.52 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 2.69s
```
*(Exit code: `0` — `npm run build` sukses bersih setelah penghapusan `"prebuild"` pada `frontend-v2/package.json`.)*

### 3.3 Grep Kebersihan (`coa_revenue_kode`, `INSERT OR IGNORE`, `sync_sidebar`)
```text
=== GREP 1: coa_revenue_kode in frontend-v2/src ===
Matches: 0
=== GREP 2: INSERT OR IGNORE in payroll/repositories/payroll_payment_repo.py ===
Matches: 0
=== GREP 3: sync_sidebar repo-wide (exclude .git, .venv, node_modules, AUDIT, archive, __pycache__, dist, dbx, graphify-out) ===
.\MASTER_INDEX.txt:83:sinkronisasi menu sidebar, verifikasi integritas kontrak              → tools/sync_sidebar.py
.\MASTER_INDEX.txt:250:M-611 | tools/sync_sidebar.py | TOL (Sinkronisasi Kontrak & Sidebar Navigasi)
.\Build_Output\main.dist\config\README.md:105:`tools/sync_sidebar.py --check` serta `tests/test_sidebar_contract.py`.
.\config\README.md:105:`tools/sync_sidebar.py --check` serta `tests/test_sidebar_contract.py`.
.\docs\REPORTING_EXECUTION_STATE.md:272:  - `tools/sync_sidebar.py`
.\docs\REPORTING_EXECUTION_STATE.md:277:  - `python tools\sync_sidebar.py --write`
.\docs\REPORTING_EXECUTION_STATE.md:278:  - `python tools\sync_sidebar.py --check`
.\docs\plans\2026-08-29_ACCOUNTING_ERP_COUNTER_AUDIT_EXECUTION_EVIDENCE.md:398:- **Dampak:** `tools/sync_sidebar.py --check` dan `npm run build` gagal sebelum Vite.
.\docs\plans\2026-08-29_ACCOUNTING_ERP_SOURCE_AND_DOCUMENTATION_SYNCHRONIZATION_EXECUTION_PLAN.md:171:- `python tools/sync_sidebar.py --check` lulus;
.\docs\plans\2026-08-29_ACCOUNTING_ERP_SOURCE_AND_DOCUMENTATION_SYNCHRONIZATION_EXECUTION_PLAN.md:252:python tools\sync_sidebar.py --write
.\docs\plans\2026-08-29_ACCOUNTING_ERP_SOURCE_AND_DOCUMENTATION_SYNCHRONIZATION_EXECUTION_PLAN.md:253:python tools\sync_sidebar.py --check
.\docs\plans\2026-08-29_ACCOUNTING_ERP_SOURCE_AND_DOCUMENTATION_SYNCHRONIZATION_EXECUTION_PLAN.md:595:python tools\sync_sidebar.py --check
.\docs\plans\2026-08-29_ACCOUNTING_ERP_SOURCE_AND_DOCUMENTATION_SYNCHRONIZATION_EXECUTION_PLAN.md:776:   python tools\sync_sidebar.py --check
.\docs\sign_offs\2026-10-11_Refactor_Task_1_sd_12_Consolidation_and_Hardening.md:195:   - Perintah: `python tools/sync_sidebar.py --check`
.\docs\sign_offs\2026-11-01_Functional_Domain_Architecture_And_Contextual_Grouping_Alignment.md:31:   Grup `laporan` dan `master` pada `config/groups.json` diberi status `"deprecated"`. Generator kanonikal `tools/sync_sidebar.py` secara otomatis mengecualikan grup berstatus *dep
.\docs\sign_offs\2026-11-17_Perbaikan_Terpadu_Sumber_Dana_COA_Dan_Kasbon.md:26:   - `sync_sidebar.py --check`: `sidebar contract is synchronized`.
.\scratch\archive_vibe\GEMINI_FIX_INSTRUCTIONS.md:247:   `python ../tools/sync_sidebar.py --check` — it MUST stay green (proof you
.\scratch\archive_vibe\MENU_AUDIT_REPORT.md:4593:> python ../tools/sync_sidebar.py --check
```

### 3.4 Verifikasi SHA256 DB Production (`dbx\coffee - REMBRANDT.db`)
- **Sebelum Eksekusi Tahap C:**
  ```text
  Algorithm : SHA256
  Hash      : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
  Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
  ```
- **Sesudah Seluruh Edit, Build Frontend, dan Full Pytest Suite:**
  ```text
  Algorithm : SHA256
  Hash      : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
  Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
  ```
