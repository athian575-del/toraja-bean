# TIKET T-17 — TAHAP C-2 (COUNTER-AUDIT FIX): BUKTI VERBATIM UTUH

Laporan ini dihasilkan otomatis dari berkas fisik di disk dan output terminal mentah tanpa pemotongan (`0` elipsis).

## 1. Verifikasi SHA256 `dbx\coffee - REMBRANDT.db` & Status Server Lokal

- **Baseline SHA256:** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`
- **SHA256 SEBELUM:** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`
- **SHA256 SESUDAH:** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`
- **Identik 100% dengan Baseline:** `True`
- **Frontend Status (`WorkersPage.jsx`, `EmployeesPage.jsx`):** `ZERO-TOUCH` (telah diinspeksi; `getWorkers(0)`, `getEmployees(0)`, seluruh props `<ViewPanel>`, dan tipe objek `selected` sudah benar 100%).

### Pemeriksaan Proses Lokal (`python.exe` / `uvicorn.exe` / `pythonw.exe`)
```text


ProcessId   : 19652
Name        : python.exe
CommandLine : C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\extensi
              ons\ms-python.python-2026.4.0-universal\python_files\run-jedi-language-server.py

ProcessId   : 2612
Name        : python.exe
CommandLine : C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\extensi
              ons\ms-python.python-2026.4.0-universal\python_files\lib\jedilsp\jedi\inference\compiled\subprocess\__mai
              n__.py 
              c:\Users\athia\.antigravity-ide\extensions\ms-python.python-2026.4.0-universal\python_files\lib\jedilsp 
              3.14.6
```

## 2. Salinan Verbatim Utuh Kode Nyata & Test Suite

### `payroll/repositories/employee_repo.py` (`get_all` L21–36, `deactivate` & `reactivate` L262–300)
```python
  21:     # [OVERRIDE FROZEN SECTION — T-17 K-21: Filter active_only pada get_all karyawan]
  22:     @staticmethod
  23:     def get_all(c, active_only: int = 1):
  24:         where_clause = "WHERE e.is_active=1 " if int(active_only) != 0 else ""
  25:         res = rows(c.execute(f"""
  26:             SELECT e.*, COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan 
  27:             FROM employees e
  28:             LEFT JOIN personnel_tax_profiles ptp ON e.kode = ptp.person_kode AND ptp.kat_emp = 'EMPLOYEE' AND ptp.is_active = 1
  29:             {where_clause}ORDER BY e.nama
  30:         """).fetchall())
  31:         for r in res:
  32:             r['gaji_pokok'] = from_sen(r.get('gaji_pokok') or 0)
  33:             r['tunj_jabatan_standar'] = from_sen(r.get('tunj_jabatan_standar') or 0)
  34:             r['tunj_transport_standar'] = from_sen(r.get('tunj_transport_standar') or 0)
  35:             r['tunj_makan_standar'] = from_sen(r.get('tunj_makan_standar') or 0)
  36:         return res

 262:     # [OVERRIDE FROZEN SECTION — T-17 K-21: Guard 404/double-deactivate & audit actor]
 263:     @staticmethod
 264:     def deactivate(c, kode, actor: str = "system"):
 265:         row = c.execute("SELECT kode, status, is_active FROM employees WHERE kode=?", (kode,)).fetchone()
 266:         if not row:
 267:             raise HTTPException(404, f"Karyawan {kode} tidak ditemukan")
 268:         if int(row["is_active"] or 0) == 0 and str(row["status"] or "").strip().upper() == "NON-AKTIF":
 269:             raise HTTPException(400, f"Karyawan {kode} sudah non-aktif")
 270:         c.execute(
 271:             "UPDATE employees SET is_active=0, status='Non-Aktif', updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
 272:             (actor, kode),
 273:         )
 274:         write_audit(
 275:             c, 'employees', kode, 'UPDATE',
 276:             {"is_active": row["is_active"], "status": row["status"]},
 277:             {"is_active": 0, "status": "Non-Aktif"},
 278:             user=actor,
 279:         )
 280:         return {"ok": True}
 281: 
 282:     # [OVERRIDE FROZEN SECTION — T-17 K-21: Aktifkan kembali karyawan non-aktif & audit actor]
 283:     @staticmethod
 284:     def reactivate(c, kode, actor: str = "system"):
 285:         row = c.execute("SELECT kode, status, is_active FROM employees WHERE kode=?", (kode,)).fetchone()
 286:         if not row:
 287:             raise HTTPException(404, f"Karyawan {kode} tidak ditemukan")
 288:         if int(row["is_active"] or 0) == 1 and str(row["status"] or "").strip().upper() == "AKTIF":
 289:             raise HTTPException(400, f"Karyawan {kode} sudah aktif")
 290:         c.execute(
 291:             "UPDATE employees SET is_active=1, status='Aktif', updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
 292:             (actor, kode),
 293:         )
 294:         write_audit(
 295:             c, 'employees', kode, 'UPDATE',
 296:             {"is_active": row["is_active"], "status": row["status"]},
 297:             {"is_active": 1, "status": "Aktif"},
 298:             user=actor,
 299:         )
 300:         return {"ok": True}
```

### `payroll/services/employee_service.py` (utuh L1–akhir)
```python
   1: # [AI CONTEXT] ACTIVE DATABASE TABLES: employees
   2: from payroll.repositories.employee_repo import EmployeeRepository
   3: from payroll.core.validation import validate_nik, validate_ptkp_for_entity
   4: from fastapi import HTTPException
   5: 
   6: class EmployeeService:
   7:     @staticmethod
   8:     def get_employees(c, active_only: int = 1):
   9:         return EmployeeRepository.get_all(c, active_only)
  10: 
  11:     @staticmethod
  12:     def post_employee(c, b):
  13:         validate_nik(b.no_ktp, "NIK Karyawan")
  14:         b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
  15:         return EmployeeRepository.create(c, b)
  16: 
  17:     @staticmethod
  18:     def put_employee(c, kode: str, b):
  19:         validate_nik(b.no_ktp, "NIK Karyawan")
  20:         b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
  21:         return EmployeeRepository.update(c, kode, b)
  22: 
  23:     @staticmethod
  24:     def update_employee_foto(c, kode: str, foto_path: str):
  25:         row = c.execute("SELECT kode, is_active FROM employees WHERE kode=?", (kode,)).fetchone()
  26:         if not row:
  27:             raise HTTPException(404, f"Karyawan dengan kode {kode} tidak ditemukan")
  28:         if not row['is_active']:
  29:             raise HTTPException(400, f"Karyawan {kode} sudah dinonaktifkan")
  30:             
  31:         EmployeeRepository.update_foto(c, kode, foto_path)
  32:         return {"ok": True}
  33: 
  34:     @staticmethod
  35:     def deactivate_employee(c, kode: str, actor: str = "system"):
  36:         return EmployeeRepository.deactivate(c, kode, actor=actor)
  37: 
  38:     @staticmethod
  39:     def reactivate_employee(c, kode: str, actor: str = "system"):
  40:         return EmployeeRepository.reactivate(c, kode, actor=actor)
```

### `payroll/repositories/worker_repo.py` (`get_all` L18–44, `deactivate` & `reactivate` L262–300)
```python
  18:     @staticmethod
  19:     def get_all(c, keahlian=None, active_only=1):
  20:         q = """
  21:             SELECT w.kode, w.nama, w.keahlian, w.status, w.upah_harian, w.upah_lembur_jam, w.uang_makan_harian, w.is_active,
  22:                 (SELECT GROUP_CONCAT(lg.nama, ', ') 
  23:                  FROM labor_members lm 
  24:                  JOIN labor_groups lg ON lg.id = lm.group_id 
  25:                  WHERE lm.worker_kode = w.kode AND lm.is_active = 1 AND lg.is_active = 1) AS grup_nama,
  26:                 (SELECT GROUP_CONCAT(lg.kode, ', ') 
  27:                  FROM labor_members lm 
  28:                  JOIN labor_groups lg ON lg.id = lm.group_id 
  29:                  WHERE lm.worker_kode = w.kode AND lm.is_active = 1 AND lg.is_active = 1) AS grup_kodes,
  30:                 COALESCE(ptp.skema_pemotongan, 'GROSS') AS skema_pemotongan
  31:             FROM workers w
  32:             LEFT JOIN personnel_tax_profiles ptp ON w.kode = ptp.person_kode AND ptp.kat_emp = 'WORKER' AND ptp.is_active = 1
  33:         """
  34:         p, cond = [], []
  35:         if active_only: cond.append("w.is_active=1")
  36:         if keahlian:    cond.append("w.keahlian=?"); p.append(keahlian)
  37:         if cond: q += " WHERE " + " AND ".join(cond)
  38:         q += " ORDER BY w.nama"
  39:         res = rows(c.execute(q, p).fetchall())
  40:         for r in res:
  41:             r['upah_harian'] = from_sen(r['upah_harian'] or 0)
  42:             r['upah_lembur_jam'] = from_sen(r['upah_lembur_jam'] or 0)
  43:             r['uang_makan_harian'] = from_sen(r['uang_makan_harian'] or 0)
  44:         return res

 262:     # [OVERRIDE FROZEN SECTION — T-17 K-21: Guard 404/double-deactivate & audit actor]
 263:     @staticmethod
 264:     def deactivate(c, kode, actor: str = "system"):
 265:         row = c.execute("SELECT kode, status, is_active FROM workers WHERE kode=?", (kode,)).fetchone()
 266:         if not row:
 267:             raise HTTPException(404, f"Pekerja {kode} tidak ditemukan")
 268:         if int(row["is_active"] or 0) == 0 and str(row["status"] or "").strip().upper() == "NON-AKTIF":
 269:             raise HTTPException(400, f"Pekerja {kode} sudah non-aktif")
 270:         c.execute(
 271:             "UPDATE workers SET is_active=0, status='Non-Aktif', updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
 272:             (actor, kode),
 273:         )
 274:         write_audit(
 275:             c, 'workers', kode, 'UPDATE',
 276:             {"is_active": row["is_active"], "status": row["status"]},
 277:             {"is_active": 0, "status": "Non-Aktif"},
 278:             user=actor,
 279:         )
 280:         return {"ok": True}
 281: 
 282:     # [OVERRIDE FROZEN SECTION — T-17 K-21: Aktifkan kembali pekerja non-aktif & audit actor]
 283:     @staticmethod
 284:     def reactivate(c, kode, actor: str = "system"):
 285:         row = c.execute("SELECT kode, status, is_active FROM workers WHERE kode=?", (kode,)).fetchone()
 286:         if not row:
 287:             raise HTTPException(404, f"Pekerja {kode} tidak ditemukan")
 288:         if int(row["is_active"] or 0) == 1 and str(row["status"] or "").strip().upper() == "AKTIF":
 289:             raise HTTPException(400, f"Pekerja {kode} sudah aktif")
 290:         c.execute(
 291:             "UPDATE workers SET is_active=1, status='Aktif', updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE kode=?",
 292:             (actor, kode),
 293:         )
 294:         write_audit(
 295:             c, 'workers', kode, 'UPDATE',
 296:             {"is_active": row["is_active"], "status": row["status"]},
 297:             {"is_active": 1, "status": "Aktif"},
 298:             user=actor,
 299:         )
 300:         return {"ok": True}
```

### `payroll/services/worker_service.py` (utuh L1–akhir)
```python
   1: from payroll.repositories.worker_repo import WorkerRepository
   2: from payroll.core.validation import validate_nik, validate_ptkp_for_entity
   3: from fastapi import HTTPException
   4: 
   5: class WorkerService:
   6:     @staticmethod
   7:     def get_workers(c, keahlian: str = None, active_only: int = 1):
   8:         return WorkerRepository.get_all(c, keahlian, active_only)
   9: 
  10:     @staticmethod
  11:     def get_keahlian_list(c):
  12:         return WorkerRepository.get_keahlian_list(c)
  13: 
  14:     @staticmethod
  15:     def get_worker(c, kode: str):
  16:         return WorkerRepository.get_by_kode(c, kode)
  17: 
  18:     @staticmethod
  19:     def post_worker(c, b):
  20:         validate_nik(b.no_ktp, "NIK Tukang")
  21:         b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
  22:         return WorkerRepository.create(c, b)
  23: 
  24:     @staticmethod
  25:     def put_worker(c, kode: str, b):
  26:         validate_nik(b.no_ktp, "NIK Tukang")
  27:         b.status_ptkp = validate_ptkp_for_entity(c, getattr(b, "status_ptkp", None))
  28:         return WorkerRepository.update(c, kode, b)
  29: 
  30:     @staticmethod
  31:     def update_worker_foto(c, kode: str, foto_path: str):
  32:         return WorkerRepository.update_foto(c, kode, foto_path)
  33: 
  34:     @staticmethod
  35:     def deactivate_worker(c, kode: str, actor: str = "system"):
  36:         # Ada logika bisnis pengecekan sebelum "hapus"
  37:         worker = WorkerRepository.get_by_kode(c, kode)
  38:         if WorkerRepository.is_active_mandor(c, worker['kode']):
  39:             raise HTTPException(400, "Tukang masih aktif sebagai Mandor. Pindahkan mandor grup sebelum menonaktifkan.")
  40:         return WorkerRepository.deactivate(c, kode, actor=actor)
  41: 
  42:     @staticmethod
  43:     def reactivate_worker(c, kode: str, actor: str = "system"):
  44:         return WorkerRepository.reactivate(c, kode, actor=actor)
```

### `payroll/routes/payroll_api_router.py` (helper `_extract_actor` & blok Workers L455–512, blok Employees L556–598)
```python
 455: # [OVERRIDE FROZEN SECTION — T-17 K-21: Ekstrak actor fail-closed untuk audit deactivate/reactivate]
 456: def _extract_actor(user: dict) -> str:
 457:     actor = (user.get("username") or "").strip() if isinstance(user, dict) else ""
 458:     if not actor:
 459:         raise HTTPException(401, "Identitas pengguna tidak valid")
 460:     return actor
 461: 
 462: 
 463: # ── Workers ────────────────────────────────────────────────────────────────────
 464: @router.get("/workers")
 465: def get_workers(keahlian: Optional[str] = None, active_only: int = 1, user: dict = Depends(get_current_user)):
 466:     with db() as c:
 467:         access = _resolve_personnel_directory_access(c, user)
 468:         data = worker_svc.WorkerService.get_workers(c, keahlian, active_only)
 469:         if access == "directory":
 470:             return [
 471:                 {
 472:                     "id": r.get("id"),
 473:                     "kode": r.get("kode"),
 474:                     "nama": r.get("nama"),
 475:                     "keahlian": r.get("keahlian"),
 476:                     "is_active": r.get("is_active"),
 477:                     "branch_id": r.get("branch_id"),
 478:                 }
 479:                 for r in data
 480:             ]
 481:         return data
 482: 
 483: @router.get("/workers/keahlian-list")
 484: def get_keahlian_list():
 485:     with db() as c: return worker_svc.WorkerService.get_keahlian_list(c)
 486: 
 487: @router.get("/workers/{kode}")
 488: def get_worker(kode: str):
 489:     with db() as c: return worker_svc.WorkerService.get_worker(c, kode)
 490: 
 491: @router.post("/workers")
 492: def post_worker(b: WorkerBody):
 493:     with db() as c: return worker_svc.WorkerService.post_worker(c, b)
 494: 
 495: @router.put("/workers/{kode}")
 496: def put_worker(kode: str, b: WorkerBody):
 497:     with db() as c: return worker_svc.WorkerService.put_worker(c, kode, b)
 498: 
 499: @router.patch("/workers/{kode}/foto")
 500: def update_worker_foto(kode: str, foto: FotoBody):
 501:     with db() as c: return worker_svc.WorkerService.update_worker_foto(c, kode, foto.foto_ktp)
 502: 
 503: # [OVERRIDE FROZEN SECTION — T-17 K-21: Guard actor & audit trail deactivate/reactivate worker]
 504: @router.delete("/workers/{kode}")
 505: def deactivate_worker(kode: str, user: dict = Depends(get_current_user)):
 506:     actor = _extract_actor(user)
 507:     with db() as c: return worker_svc.WorkerService.deactivate_worker(c, kode, actor=actor)
 508: 
 509: @router.put("/workers/{kode}/reactivate")
 510: def reactivate_worker(kode: str, user: dict = Depends(get_current_user)):
 511:     actor = _extract_actor(user)
 512:     with db() as c: return worker_svc.WorkerService.reactivate_worker(c, kode, actor=actor)

 556: # ── Employees ──────────────────────────────────────────────────────────────────
 557: # [OVERRIDE FROZEN SECTION — T-17 K-21: Teruskan active_only & guard actor deactivate/reactivate employee]
 558: @router.get("/employees")
 559: def get_employees(active_only: int = 1, user: dict = Depends(get_current_user)):
 560:     with db() as c:
 561:         access = _resolve_personnel_directory_access(c, user)
 562:         data = employee_svc.EmployeeService.get_employees(c, active_only)
 563:         if access == "directory":
 564:             return [
 565:                 {
 566:                     "id": r.get("id"),
 567:                     "kode": r.get("kode"),
 568:                     "nama": r.get("nama"),
 569:                     "jabatan": r.get("jabatan"),
 570:                     "divisi": r.get("divisi"),
 571:                     "is_active": r.get("is_active"),
 572:                     "branch_id": r.get("branch_id"),
 573:                 }
 574:                 for r in data
 575:             ]
 576:         return data
 577: 
 578: @router.post("/employees")
 579: def post_employee(b: EmployeeBody):
 580:     with db() as c: return employee_svc.EmployeeService.post_employee(c, b)
 581: 
 582: @router.put("/employees/{kode}")
 583: def put_employee(kode: str, b: EmployeeBody):
 584:     with db() as c: return employee_svc.EmployeeService.put_employee(c, kode, b)
 585: 
 586: @router.patch("/employees/{kode}/foto")
 587: def update_employee_foto(kode: str, foto: FotoBody):
 588:     with db() as c: return employee_svc.EmployeeService.update_employee_foto(c, kode, foto.foto_ktp)
 589: 
 590: @router.delete("/employees/{kode}")
 591: def deactivate_employee(kode: str, user: dict = Depends(get_current_user)):
 592:     actor = _extract_actor(user)
 593:     with db() as c: return employee_svc.EmployeeService.deactivate_employee(c, kode, actor=actor)
 594: 
 595: @router.put("/employees/{kode}/reactivate")
 596: def reactivate_employee(kode: str, user: dict = Depends(get_current_user)):
 597:     actor = _extract_actor(user)
 598:     with db() as c: return employee_svc.EmployeeService.reactivate_employee(c, kode, actor=actor)
```

### `frontend-v2/src/pages/WorkersPage.jsx` (`ZERO-TOUCH` — L638–845 & L925–akhir mencakup `<ViewPanel ... />` hingga modal delete)
```jsx
 638: export default function WorkersPage() {
 639:   const { toast } = useToast();
 640:   const { user } = useAuth();
 641:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
 642:   const effPerms = user?.effective_permissions;
 643:   const hasPerm = useCallback(
 644:     (action) => {
 645:       if (isReserved || effPerms === '*') return true;
 646:       if (!effPerms || typeof effPerms !== 'object') return false;
 647:       const perms = effPerms.payroll;
 648:       return Array.isArray(perms) && perms.includes(action);
 649:     },
 650:     [isReserved, effPerms]
 651:   );
 652:   const canCreate = useMemo(() => hasPerm('create'), [hasPerm]);
 653:   const canEdit   = useMemo(() => hasPerm('edit'), [hasPerm]);
 654:   const canDelete = useMemo(() => hasPerm('delete'), [hasPerm]);
 655: 
 656:   const [rows, setRows]                   = useState([]);
 657:   const [loading, setLoading]             = useState(true);
 658:   const [saving, setSaving]               = useState(false);
 659:   const [uploading, setUploading]         = useState(false);
 660:   const [deleting, setDeleting]           = useState(null);
 661:   const [reactivating, setReactivating]   = useState(null);
 662:   const [search, setSearch]               = useState('');
 663:   const [filterStatus, setFilterStatus]   = useState('Semua');
 664:   const [filterKeahlian, setFilterKeahlian] = useState('');
 665:   const [selectedWorker, setSelected]     = useState(null);
 666:   const [panelMode, setPanelMode]         = useState(null); // null | 'view' | 'edit'
 667:   const [detailLoading, setDetailLoading] = useState(false);
 668:   const [form, setForm]                   = useState({ ...INITIAL_FORM });
 669:   const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
 670:   const [ptkpList, setPtkpList]                   = useState([]);
 671:   const [isPemotongPPh21, setIsPemotongPPh21]     = useState(true);
 672:   const [loadError, setLoadError]                 = useState(null);
 673: 
 674:   const load = useCallback(() => {
 675:     setLoading(true);
 676:     Promise.allSettled([
 677:       getWorkers(0),
 678:       getTaxPtkpList(),
 679:       getSettings()
 680:     ])
 681:       .then(([workerRes, ptkpRes, settRes]) => {
 682:         const errors = [];
 683:         if (workerRes.status === 'fulfilled') {
 684:           const val = workerRes.value;
 685:           setRows(Array.isArray(val) ? val : (val?.data || []));
 686:         } else {
 687:           errors.push(`Daftar pekerja: ${workerRes.reason?.message || 'Gagal memuat'}`);
 688:         }
 689: 
 690:         if (ptkpRes.status === 'fulfilled') {
 691:           const val = ptkpRes.value;
 692:           setPtkpList(Array.isArray(val) ? val : (val?.data || []));
 693:         } else {
 694:           errors.push(`Master PTKP: ${ptkpRes.reason?.message || 'Gagal memuat'}`);
 695:         }
 696: 
 697:         if (settRes.status === 'fulfilled') {
 698:           const sVal = settRes.value?.data || settRes.value || {};
 699:           const rawFlag = sVal.status_pemotong_pph21;
 700:           setIsPemotongPPh21(String(rawFlag ?? '1').trim() === '1');
 701:         }
 702: 
 703:         if (errors.length > 0) {
 704:           const combinedMsg = errors.join('; ');
 705:           setLoadError(combinedMsg);
 706:           toast(combinedMsg, 'error');
 707:         } else {
 708:           setLoadError(null);
 709:         }
 710:       })
 711:       .catch((e) => {
 712:         const msg = e?.message || 'Gagal memuat data pekerja atau master PTKP';
 713:         setLoadError(msg);
 714:         toast(msg, 'error');
 715:       })
 716:       .finally(() => setLoading(false));
 717:   }, [toast]);
 718: 
 719:   useEffect(() => {
 720:     const timer = window.setTimeout(load, 0);
 721:     return () => window.clearTimeout(timer);
 722:   }, [load]);
 723: 
 724:   const COMMON_BANKS = ['BCA', 'MANDIRI', 'BNI', 'BRI', 'BSI', 'CIMB NIAGA', 'DANAMON', 'PERMATA', 'BTN', 'PANIN', 'OCBC NISP', 'MEGA', 'BTPN / JENIUS', 'BANK JAGO', 'SEABANK'];
 725:   const uniqueKeahlian = Array.from(new Set(rows.map(r => r.keahlian).filter(Boolean))).sort();
 726:   const uniqueBank = Array.from(new Set([...COMMON_BANKS, ...rows.map(r => r.bank_nama).filter(Boolean)])).sort();
 727: 
 728:   const filtered = rows.filter((r) => {
 729:     const matchSearch = !search || 
 730:       r.nama?.toLowerCase().includes(search.toLowerCase()) ||
 731:       r.kode?.toLowerCase().includes(search.toLowerCase()) ||
 732:       r.keahlian?.toLowerCase().includes(search.toLowerCase());
 733:     
 734:     const matchStatus = filterStatus === 'Semua' || 
 735:       (filterStatus === 'Aktif' && r.status === 'Aktif' && r.is_active !== 0) ||
 736:       (filterStatus === 'Non-Aktif' && (r.status === 'Non-Aktif' || r.is_active === 0));
 737:     const matchKeahlian = !filterKeahlian || r.keahlian === filterKeahlian;
 738: 
 739:     return matchSearch && matchStatus && matchKeahlian;
 740:   });
 741: 
 742:   const handleSelectRow = async (row) => {
 743:     setDetailLoading(true);
 744:     try {
 745:       const detail = await getWorker(row.kode);
 746:       setSelected(detail.data || detail);
 747:       setPanelMode('view');
 748:     } catch (e) {
 749:       toast(e?.message || 'Gagal memuat detail pekerja', 'error');
 750:     } finally {
 751:       setDetailLoading(false);
 752:     }
 753:   };
 754: 
 755:   const handleEdit = () => {
 756:     if (loading || loadError) {
 757:       toast(loading ? 'Sedang memuat data, harap tunggu.' : `Tidak dapat mengubah data pekerja: ${loadError}. Harap muat ulang terlebih dahulu.`, 'error');
 758:       return;
 759:     }
 760:     if (!selectedWorker) return;
 761:     setForm({ ...INITIAL_FORM, ...selectedWorker });
 762:     setPanelMode('edit');
 763:   };
 764: 
 765:   const handleCreate = () => {
 766:     if (loading || loadError) {
 767:       toast(loading ? 'Sedang memuat data, harap tunggu.' : `Tidak dapat menambah pekerja baru: ${loadError}. Harap muat ulang terlebih dahulu.`, 'error');
 768:       return;
 769:     }
 770:     setSelected(null);
 771:     setForm({ ...INITIAL_FORM });
 772:     setPanelMode('edit');
 773:   };
 774: 
 775:   const confirmDeleteAction = async () => {
 776:     if (loading || loadError) {
 777:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
 778:       return;
 779:     }
 780:     if (!selectedWorker) return;
 781:     setDeleting(selectedWorker.kode);
 782:     try {
 783:       // [OVERRIDE FROZEN SECTION — T-17 K-21: Panggil DELETE /payroll/workers/{kode} via deleteWorker]
 784:       await deleteWorker(selectedWorker.kode);
 785:       toast(`Pekerja ${selectedWorker.nama} dinonaktifkan.`, 'success');
 786:       setShowDeleteConfirm(false);
 787:       setSelected(null);
 788:       setPanelMode(null);
 789:       load();
 790:     } catch (e) {
 791:       toast(e?.message || 'Gagal menonaktifkan pekerja', 'error');
 792:     } finally {
 793:       setDeleting(null);
 794:     }
 795:   };
 796: 
 797:   const handleReactivate = async (worker) => {
 798:     if (loading || loadError) {
 799:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
 800:       return;
 801:     }
 802:     if (!worker) return;
 803:     setReactivating(worker.kode);
 804:     try {
 805:       await reactivateWorker(worker.kode);
 806:       toast(`Pekerja ${worker.nama} berhasil diaktifkan kembali.`, 'success');
 807:       setSelected(prev => (prev && prev.kode === worker.kode ? { ...prev, status: 'Aktif', is_active: 1 } : prev));
 808:       load();
 809:     } catch (e) {
 810:       toast(e?.message || 'Gagal mengaktifkan kembali pekerja', 'error');
 811:     } finally {
 812:       setReactivating(null);
 813:     }
 814:   };
 815: 
 816:   return (
 817:     <div className="flex h-full min-h-0 bg-[var(--color-bg-alt)]">
 818:       {/* ── Left: List ──────────────────────────────────────────────────────── */}
 819:       <div className={`w-full md:w-[400px] flex-shrink-0 flex flex-col bg-[var(--color-bg)] border-r border-[var(--color-border)] ${panelMode ? 'hidden md:flex' : 'flex'}`}>
 820:         <div className="p-4 border-b border-[var(--color-border)] flex-shrink-0 bg-[var(--color-bg)] z-10">
 821:           <div className="flex items-center justify-between mb-4">
 822:             <div>
 823:               <h2 className="text-xl font-bold m-0 leading-none">Pekerja</h2>
 824:               <p className="text-sm text-[var(--color-muted)] m-0 mt-1">Master Data</p>
 825:             </div>
 826:             <div className="flex gap-2">
 827:               <Button size="sm" variant="secondary" onClick={async () => {
 828:                 try {
 829:                   await exportMasterDataPdf('worker');
 830:                 } catch (err) {
 831:                   toast(err?.message || 'Gagal mengekspor PDF', 'error');
 832:                 }
 833:               }}>📄 Ekspor</Button>
 834:               {canCreate && (
 835:                 <Button size="sm" onClick={handleCreate} disabled={loading || !!loadError}>+ Pekerja</Button>
 836:               )}
 837:             </div>
 838:           </div>
 839:           <div className="space-y-3">
 840:             <div className="relative">
 841:               <input
 842:                 type="text"
 843:                 placeholder="Cari pekerja..."
 844:                 className="w-full px-3 py-1.5 pl-8 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:border-[var(--color-primary)] transition-colors"
 845:                 value={search}

 925:       {/* ── Right: Detail / Form ──────────────────────────────────────────────── */}
 926:       <div className={`flex-1 min-h-0 flex flex-col bg-[var(--color-bg)] ${!panelMode ? 'hidden md:flex items-center justify-center' : 'flex'}`}>
 927:         {!panelMode ? (
 928:           <div className="text-center text-[var(--color-muted)] max-w-sm p-6">
 929:             <div className="text-4xl mb-4">👷</div>
 930:             <h3 className="text-lg font-bold mb-2">Master Pekerja</h3>
 931:             <p className="text-sm">Pilih pekerja dari daftar untuk melihat detail atau klik + Pekerja untuk menambah baru.</p>
 932:           </div>
 933:         ) : panelMode === 'view' ? (
 934:           <div className="flex-1 flex flex-col min-h-0">
 935:             <div className="flex items-center gap-3 p-4 border-b border-[var(--color-border)] sticky top-0 bg-[var(--color-bg)] z-10 md:hidden">
 936:               <Button variant="ghost" size="icon" onClick={() => setPanelMode(null)}>
 937:                 <span className="text-xl">←</span>
 938:               </Button>
 939:               <h2 className="text-lg font-bold flex-1 m-0">Detail Pekerja</h2>
 940:             </div>
 941:             
 942:             <div className="flex-1 overflow-y-auto p-4 md:p-6 min-h-0">
 943:               {detailLoading ? (
 944:                 <div className="flex justify-center items-center h-40">
 945:                   <div className="w-8 h-8 border-3 border-[var(--color-primary)] border-t-transparent rounded-full animate-spin" />
 946:                 </div>
 947:               ) : selectedWorker ? (
 948:                 <ViewPanel 
 949:                   worker={selectedWorker} 
 950:                   onEdit={handleEdit} 
 951:                   onDelete={() => setShowDeleteConfirm(true)} 
 952:                   onReactivate={handleReactivate}
 953:                   deleting={deleting} 
 954:                   reactivating={reactivating}
 955:                   ptkpList={ptkpList}
 956:                   disabled={loading || !!loadError}
 957:                   canEdit={canEdit}
 958:                   canDelete={canDelete}
 959:                 />
 960:               ) : null}
 961:             </div>
 962:           </div>
 963:         ) : (
 964:           <div className="flex-1 flex flex-col min-h-0">
 965:             <div className="flex-1 overflow-y-auto p-4 md:p-8">
 966:                <EditPanel 
 967:                  form={form}
 968:                  setForm={setForm}
 969:                  isEditMode={!!selectedWorker}
 970:                  saving={saving}
 971:                  uploading={uploading}
 972:                  keahlianSuggestions={uniqueKeahlian}
 973:                  bankSuggestions={uniqueBank}
 974:                  disabled={loading || !!loadError}
 975:                  ptkpList={ptkpList}
 976:                  isPemotongPPh21={isPemotongPPh21}
 977:                  onFileUpload={async (e) => {
 978:                    const file = e.target.files[0];
 979:                    if (!file) return;
 980:                    setUploading(true);
 981:                    const formData = new FormData();
 982:                    formData.append('file', file);
 983:                    try {
 984:                      const res = await fetch('/api/payroll/upload-foto', {
 985:                        method: 'POST',
 986:                        body: formData,
 987:                        headers: { 'Authorization': `Bearer ${localStorage.getItem('gl_token')}` }
 988:                      });
 989:                      if (!res.ok) throw new Error('Upload gagal');
 990:                      const data = await res.json();
 991:                      setForm(p => ({ ...p, foto_ktp: data.url }));
 992:                      toast('Foto KTP berhasil diupload', 'success');
 993:                    } catch (err) {
 994:                      toast(err.message || 'Gagal mengupload foto', 'error');
 995:                    } finally {
 996:                      setUploading(false);
 997:                    }
 998:                  }}
 999:                  onSave={async () => {
1000:                    if (loading || loadError) {
1001:                      toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}. Harap muat ulang data terlebih dahulu.`, 'error');
1002:                      return;
1003:                    }
1004:                    if (!form.nama) { toast('Nama wajib diisi', 'error'); return; }
1005:                    if (isPemotongPPh21 && !form.status_ptkp) { toast('Status PTKP wajib dipilih', 'error'); return; }
1006:                    if (form.no_ktp && form.no_ktp.replace(/\D/g, '').length !== 16) {
1007:                      toast('No. KTP harus 16 digit angka', 'error'); return;
1008:                    }
1009:                    
1010:                    const uh = Math.round(Number(form.upah_harian)) || 0;
1011:                    const um = Math.round(Number(form.uang_makan_harian)) || 0;
1012:                    const ul = Math.round(Number(form.upah_lembur_jam)) || 0;
1013: 
1014:                    if (uh < 0 || um < 0 || ul < 0) {
1015:                      toast('Nilai upah tidak boleh negatif', 'error'); return;
1016:                    }
1017: 
1018:                    setSaving(true);
1019:                    try {
1020:                      const payload = { 
1021:                        ...form,
1022:                        status_ptkp: form.status_ptkp || null,
1023:                        upah_harian: uh,
1024:                        uang_makan_harian: um,
1025:                        upah_lembur_jam: ul
1026:                      };
1027:                      if (payload.npwp_ada === 0) payload.npwp = '';
1028:                      if (payload.ikut_bpjs_kes === 0) payload.no_bpjs_kes = '';
1029:                      if (payload.ikut_bpjs_tk === 0) payload.no_bpjs_tk = '';
1030:                      if (payload.status === 'Aktif') {
1031:                        payload.tgl_keluar = '';
1032:                        payload.alasan_keluar = '';
1033:                      }
1034:                      
1035:                      if (selectedWorker) {
1036:                        await updateWorker(selectedWorker.kode, payload);
1037:                        toast('Pekerja berhasil diupdate', 'success');
1038:                        setSelected(prev => ({ ...prev, ...payload }));
1039:                        setPanelMode('view');
1040:                        load();
1041:                      } else {
1042:                        /* const res = */ await createWorker(payload);
1043:                        toast('Pekerja berhasil dibuat', 'success');
1044:                        setPanelMode(null);
1045:                        setSelected(null);
1046:                        load();
1047:                      }
1048:                    } catch (e) {
1049:                      toast(e?.message || 'Gagal menyimpan pekerja', 'error');
1050:                    } finally {
1051:                      setSaving(false);
1052:                      setDetailLoading(false);
1053:                    }
1054:                  }}
1055:                  onCancel={() => {
1056:                    if (selectedWorker) {
1057:                      setForm({ ...INITIAL_FORM, ...selectedWorker });
1058:                      setPanelMode('view');
1059:                    } else {
1060:                      setPanelMode(null);
1061:                    }
1062:                  }}
1063:                />
1064:             </div>
1065:           </div>
1066:         )}
1067: 
1068:         {/* Delete Confirmation Modal */}
1069:         {showDeleteConfirm && selectedWorker && (
1070:           <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center fade-in">
1071:             <Card padding="md" className="max-w-md w-full bg-[var(--color-bg)] border border-[var(--color-border)] shadow-xl">
1072:               <div className="flex items-center gap-3 mb-3">
1073:                 <span className="text-2xl">⚠️</span>
1074:                 <h4 className="text-lg font-bold text-[var(--color-red)]">Nonaktifkan Pekerja?</h4>
1075:               </div>
1076:               <p className="text-sm text-[var(--color-foreground)] mb-2">
1077:                 Anda yakin ingin menonaktifkan pekerja <strong className="font-bold">{selectedWorker.nama}</strong> ({selectedWorker.kode})?
1078:               </p>
1079:               <p className="text-xs text-[var(--color-muted)] mb-5">
1080:                 Data historis upah lapangan tidak akan hilang, namun pekerja tidak akan muncul lagi di pemanggilan aktif.
1081:               </p>
1082:               <div className="flex justify-end gap-2">
1083:                 <Button size="sm" variant="outline" onClick={() => setShowDeleteConfirm(false)}>
1084:                   Batal
1085:                 </Button>
1086:                 <Button size="sm" variant="danger" onClick={confirmDeleteAction} loading={Boolean(deleting)}>
1087:                   Ya, Nonaktifkan
1088:                 </Button>
1089:               </div>
1090:             </Card>
1091:           </div>
1092:         )}
1093:       </div>
1094:     </div>
1095:   );
1096: }
```

### `frontend-v2/src/pages/EmployeesPage.jsx` (`ZERO-TOUCH` — L758–870 & L1180–akhir mencakup `<ViewPanel ... />` hingga modal delete)
```jsx
 758: export default function EmployeesPage() {
 759:   const { toast } = useToast();
 760:   const { user } = useAuth();
 761:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
 762:   const effPerms = user?.effective_permissions;
 763:   const hasPerm = useCallback(
 764:     (action) => {
 765:       if (isReserved || effPerms === '*') return true;
 766:       if (!effPerms || typeof effPerms !== 'object') return false;
 767:       const perms = effPerms.payroll;
 768:       return Array.isArray(perms) && perms.includes(action);
 769:     },
 770:     [isReserved, effPerms]
 771:   );
 772:   const canCreate = useMemo(() => hasPerm('create'), [hasPerm]);
 773:   const canEdit   = useMemo(() => hasPerm('edit'), [hasPerm]);
 774:   const canDelete = useMemo(() => hasPerm('delete'), [hasPerm]);
 775: 
 776:   const [rows, setRows] = useState([]);
 777:   const [loading, setLoading] = useState(true);
 778:   const [saving, setSaving] = useState(false);
 779:   const [uploading, setUploading] = useState(false);
 780:   const [deleting, setDeleting] = useState(null);
 781:   const [reactivating, setReactivating] = useState(null);
 782:   const [search, setSearch] = useState('');
 783:   const [filterStatus, setFilterStatus] = useState('Semua'); // 'Semua' | 'Aktif' | 'Non-Aktif'
 784:   const [filterDivisi, setFilterDivisi] = useState(''); // '' means all
 785:   const [selectedEmployee, setSelected] = useState(null); // the full employee row from list
 786:   const [panelMode, setPanelMode] = useState(null); // null | 'view' | 'edit'
 787:   const [form, setForm] = useState({ ...INITIAL_FORM });
 788:   const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
 789:   const [ptkpList, setPtkpList] = useState([]);
 790:   const [isPemotongPPh21, setIsPemotongPPh21] = useState(true);
 791:   const [loadError, setLoadError] = useState(null);
 792: 
 793:   const load = useCallback(() => {
 794:     setLoading(true);
 795:     Promise.allSettled([
 796:       getEmployees(0),
 797:       getTaxPtkpList(),
 798:       getSettings()
 799:     ])
 800:       .then(([empRes, ptkpRes, settRes]) => {
 801:         const errors = [];
 802:         if (empRes.status === 'fulfilled') {
 803:           const val = empRes.value;
 804:           setRows(Array.isArray(val) ? val : (val?.data || []));
 805:         } else {
 806:           errors.push(`Daftar karyawan: ${empRes.reason?.message || 'Gagal memuat'}`);
 807:         }
 808: 
 809:         if (ptkpRes.status === 'fulfilled') {
 810:           const val = ptkpRes.value;
 811:           setPtkpList(Array.isArray(val) ? val : (val?.data || []));
 812:         } else {
 813:           errors.push(`Master PTKP: ${ptkpRes.reason?.message || 'Gagal memuat'}`);
 814:         }
 815: 
 816:         if (settRes.status === 'fulfilled') {
 817:           const sVal = settRes.value?.data || settRes.value || {};
 818:           const rawFlag = sVal.status_pemotong_pph21;
 819:           setIsPemotongPPh21(String(rawFlag ?? '1').trim() === '1');
 820:         }
 821: 
 822:         if (errors.length > 0) {
 823:           const combinedMsg = errors.join('; ');
 824:           setLoadError(combinedMsg);
 825:           toast(combinedMsg, 'error');
 826:         } else {
 827:           setLoadError(null);
 828:         }
 829:       })
 830:       .catch((e) => {
 831:         const msg = e?.message || 'Gagal memuat data karyawan atau master PTKP';
 832:         setLoadError(msg);
 833:         toast(msg, 'error');
 834:       })
 835:       .finally(() => setLoading(false));
 836:   }, [toast]);
 837: 
 838:   useEffect(() => {
 839:     const timer = window.setTimeout(load, 0);
 840:     return () => window.clearTimeout(timer);
 841:   }, [load]);
 842: 
 843:   // [OVERRIDE FROZEN FUNCTION] 2026-09-08: RESTORASI blok orkestrasi CRUD
 844:   // Sumber kebenaran: git f3d1ec5~1 (versi terakhir sehat; blok hilang saat
 845:   // refaktor f3d1ec5). Perbaikan minimal atas blok asli:
 846:   // (a) key token -> gl_token agar selaras client.js.
 847:   const COMMON_BANKS = ['BCA', 'MANDIRI', 'BNI', 'BRI', 'BSI', 'CIMB NIAGA', 'DANAMON', 'PERMATA', 'BTN', 'PANIN', 'OCBC NISP', 'MEGA', 'BTPN / JENIUS', 'BANK JAGO', 'SEABANK'];
 848:   const uniqueDivisi = Array.from(new Set(rows.map(r => r.divisi).filter(Boolean))).sort();
 849:   const uniqueJabatan = Array.from(new Set(rows.map(r => r.jabatan).filter(Boolean))).sort();
 850:   const uniqueBank = Array.from(new Set([...COMMON_BANKS, ...rows.map(r => r.bank_nama).filter(Boolean)])).sort();
 851: 
 852:   const filtered = rows.filter((r) => {
 853:     const matchSearch = !search ||
 854:       r.nama?.toLowerCase().includes(search.toLowerCase()) ||
 855:       r.kode?.toLowerCase().includes(search.toLowerCase()) ||
 856:       r.jabatan?.toLowerCase().includes(search.toLowerCase());
 857: 
 858:     const matchStatus = filterStatus === 'Semua' || r.status === filterStatus;
 859:     const matchDivisi = !filterDivisi || r.divisi === filterDivisi;
 860: 
 861:     return matchSearch && matchStatus && matchDivisi;
 862:   });
 863: 
 864:   const handleSelectRow = (row) => {
 865:     setSelected(row);
 866:     setPanelMode('view');
 867:   };
 868: 
 869:   const handleStartEdit = () => {
 870:     if (loading || loadError) {

1180:                   className={`p-4 cursor-pointer hover:bg-[var(--color-bg-alt)] transition-colors ${selectedEmployee?.kode === row.kode && !panelMode?.includes('edit') ? 'bg-[var(--color-bg-alt)] border-l-4 border-l-[var(--color-primary)]' : 'border-l-4 border-l-transparent'}`}
1181:                 >
1182:                   <div className="flex justify-between items-start mb-1">
1183:                     <span className="font-bold text-[var(--color-foreground)]">{row.nama}</span>
1184:                     <span className="text-xs font-mono px-2 py-0.5 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded text-[var(--color-muted)]">{row.kode}</span>
1185:                   </div>
1186:                   <div className="flex flex-wrap gap-2 text-xs">
1187:                     {row.jabatan && (
1188:                       <span className="px-2 py-0.5 bg-[var(--color-primary)]/10 text-[var(--color-primary)] rounded">
1189:                         {row.jabatan}
1190:                       </span>
1191:                     )}
1192:                     {row.divisi && (
1193:                       <span className="px-2 py-0.5 bg-[var(--color-bg-alt)] border border-[var(--color-border)] text-[var(--color-muted)] rounded">
1194:                         {row.divisi}
1195:                       </span>
1196:                     )}
1197:                     {row.anchor_1 === 'MINGGUAN_MURNI' && (
1198:                       <span className="px-2 py-0.5 bg-[var(--color-warning)]/15 text-[var(--color-warning)] rounded font-semibold">
1199:                         Mingguan
1200:                       </span>
1201:                     )}
1202:                     {row.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' && (
1203:                       <span className="px-2 py-0.5 bg-[var(--color-info)]/15 text-[var(--color-info)] rounded font-semibold">
1204:                         Campuran
1205:                       </span>
1206:                     )}
1207:                     <span className={`px-2 py-0.5 rounded ${row.status === 'Aktif' || row.is_active !== 0 ? 'bg-[color-mix(in_srgb,var(--color-success)_10%,transparent)] text-[var(--color-success)]' : 'bg-[var(--color-muted)]/10 text-[var(--color-muted)]'}`}>
1208:                       {row.status || (row.is_active !== 0 ? 'Aktif' : 'Non-Aktif')}
1209:                     </span>
1210:                   </div>
1211:                 </div>
1212:               ))}
1213:             </div>
1214:           )}
1215:         </div>
1216:       </div>
1217: 
1218:       {/* ── Right: Detail / Form ──────────────────────────────────────────────── */}
1219:       <div className={`flex-1 min-h-0 flex flex-col bg-[var(--color-bg)] ${!panelMode ? 'hidden md:flex items-center justify-center' : 'flex'}`}>
1220:         {!panelMode ? (
1221:           <div className="text-center text-[var(--color-muted)] max-w-sm p-6">
1222:             <div className="text-4xl mb-4">👔</div>
1223:             <h3 className="text-lg font-bold mb-2">Master Karyawan</h3>
1224:             <p className="text-sm">Pilih karyawan dari daftar untuk melihat detail atau klik + Karyawan untuk menambah baru.</p>
1225:           </div>
1226:         ) : panelMode === 'view' ? (
1227:           <div className="flex-1 flex flex-col min-h-0">
1228:             <div className="flex items-center gap-3 p-4 border-b border-[var(--color-border)] sticky top-0 bg-[var(--color-bg)] z-10 md:hidden">
1229:               <Button variant="ghost" size="icon" onClick={() => setPanelMode(null)}>
1230:                 <span className="text-xl">←</span>
1231:               </Button>
1232:               <h2 className="text-lg font-bold flex-1 m-0">Detail Karyawan</h2>
1233:             </div>
1234:             
1235:             <div className="flex-1 overflow-y-auto p-4 md:p-6 min-h-0 custom-scrollbar">
1236:               {selectedEmployee ? (
1237:                 <ViewPanel
1238:                   emp={selectedEmployee}
1239:                   onEdit={handleStartEdit}
1240:                   onDelete={handleDelete}
1241:                   onReactivate={handleReactivate}
1242:                   deleting={deleting}
1243:                   reactivating={reactivating}
1244:                   ptkpList={ptkpList}
1245:                   disabled={loading || !!loadError}
1246:                   canEdit={canEdit}
1247:                   canDelete={canDelete}
1248:                 />
1249:               ) : null}
1250:             </div>
1251:           </div>
1252:         ) : (
1253:           <div className="flex-1 flex flex-col min-h-0">
1254:             <div className="flex items-center gap-3 p-4 border-b border-[var(--color-border)] sticky top-0 bg-[var(--color-bg)] z-10 md:hidden">
1255:               <Button variant="ghost" size="icon" onClick={handleCancelEdit}>
1256:                 <span className="text-xl">←</span>
1257:               </Button>
1258:               <h2 className="text-lg font-bold flex-1 m-0">{selectedEmployee ? 'Edit Karyawan' : 'Tambah Karyawan'}</h2>
1259:             </div>
1260:             <div className="flex-1 overflow-y-auto p-4 md:p-6 min-h-0 custom-scrollbar">
1261:               <EditPanel
1262:                 form={form}
1263:                 setForm={setForm}
1264:                 onSave={handleSave}
1265:                 onCancel={handleCancelEdit}
1266:                 saving={saving}
1267:                 uploading={uploading}
1268:                 onFileUpload={handleFileUpload}
1269:                 isEditMode={!!selectedEmployee}
1270:                 jabatanSuggestions={uniqueJabatan}
1271:                 divisiSuggestions={uniqueDivisi}
1272:                 bankSuggestions={uniqueBank}
1273:                 disabled={loading || !!loadError}
1274:                 ptkpList={ptkpList}
1275:                 isPemotongPPh21={isPemotongPPh21}
1276:               />
1277:             </div>
1278:           </div>
1279:         )}
1280:       </div>
1281: 
1282:       {/* Modal Konfirmasi Hapus / Nonaktifkan Karyawan (E-6) */}
1283:       {showDeleteConfirm && selectedEmployee && (
1284:         <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center fade-in">
1285:           <Card padding="md" className="max-w-md w-full bg-[var(--color-bg)] border border-[var(--color-border)] shadow-xl">
1286:             <div className="flex items-center gap-3 mb-3">
1287:               <span className="text-2xl">⚠️</span>
1288:               <h4 className="text-lg font-bold text-[var(--color-red)]">Nonaktifkan Karyawan?</h4>
1289:             </div>
1290:             <p className="text-sm text-[var(--color-foreground)] mb-2">
1291:               Anda yakin ingin menonaktifkan karyawan <strong className="font-bold">{selectedEmployee.nama}</strong> ({selectedEmployee.kode})?
1292:             </p>
1293:             <p className="text-xs text-[var(--color-muted)] mb-5">
1294:               Data historis penggajian tidak akan hilang, namun karyawan tidak akan muncul lagi di pemanggilan aktif.
1295:             </p>
1296:             <div className="flex justify-end gap-2">
1297:               <Button size="sm" variant="outline" onClick={() => setShowDeleteConfirm(false)}>
1298:                 Batal
1299:               </Button>
1300:               <Button size="sm" variant="danger" onClick={confirmDeleteAction} loading={Boolean(deleting)}>
1301:                 Ya, Nonaktifkan
1302:               </Button>
1303:             </div>
1304:           </Card>
1305:         </div>
1306:       )}
1307:     </div>
1308:   );
1309: }
```

### `tests/test_t17_worker_deactivate.py` (utuh L1–akhir)
```python
   1: import json
   2: import shutil
   3: import sqlite3
   4: import pytest
   5: from fastapi import Depends, FastAPI
   6: from fastapi.responses import JSONResponse
   7: from fastapi.testclient import TestClient
   8: 
   9: import core.database as core_database
  10: import routes.misc_api as misc_api
  11: from core.auth import get_current_user, is_csrf_violation, require_module
  12: from core.auth_login import create_token, hash_password
  13: from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
  14: from core.permissions import ensure_default_templates
  15: from migrations.runner import _create_database, _seed_data
  16: from routes import AUTH_ROUTER, GL_ROUTERS
  17: 
  18: 
  19: def _build_template_db(db_file: str) -> None:
  20:     conn = sqlite3.connect(db_file)
  21:     conn.row_factory = None
  22:     adapter = _SQLiteAdapter(conn)
  23:     _create_database(adapter)
  24:     _seed_data(adapter)
  25: 
  26:     adapter.execute(
  27:         "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
  28:         (10000, "PST", "Kantor Pusat Test", 1),
  29:     )
  30:     adapter.execute(
  31:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '10000')"
  32:     )
  33:     adapter.execute(
  34:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '10000')"
  35:     )
  36:     adapter.execute(
  37:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', 'test-secret-t17-key-0123456789abcdef')"
  38:     )
  39:     ensure_default_templates(adapter)
  40: 
  41:     # Seed workers (regular worker & active mandor) + employee
  42:     adapter.execute(
  43:         """INSERT OR IGNORE INTO workers
  44:            (kode, nama, keahlian, status, is_active, branch_id)
  45:            VALUES
  46:            ('WRK-T17-01', 'Tukang Biasa', 'Sipil', 'Aktif', 1, 10000),
  47:            ('WRK-T17-M1', 'Mandor Aktif', 'Mandor', 'Aktif', 1, 10000)"""
  48:     )
  49:     adapter.execute(
  50:         """INSERT OR IGNORE INTO labor_groups
  51:            (id, kode, nama, mandor_worker_kode, is_active, branch_id)
  52:            VALUES (1, 'GRP-T17', 'Grup Mandor T17', 'WRK-T17-M1', 1, 10000)"""
  53:     )
  54:     adapter.execute(
  55:         """INSERT OR IGNORE INTO employees
  56:            (kode, nama, jabatan, divisi, status, is_active, branch_id)
  57:            VALUES ('EMP-T17-01', 'Karyawan Uji', 'Staf', 'FIN', 'Aktif', 1, 10000)"""
  58:     )
  59: 
  60:     # Custom template without can_delete on payroll (but has can_edit=1)
  61:     adapter.execute(
  62:         """INSERT OR IGNORE INTO users
  63:            (username, nama, password_hash, role, is_active, branch_id, created_by)
  64:            VALUES ('TPL:PayrollNoDel', 'PayrollNoDel', '', 'template', 0, 10000, 'system')"""
  65:     )
  66:     no_del_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:PayrollNoDel'").fetchone()
  67:     adapter.execute(
  68:         """INSERT OR IGNORE INTO user_permissions
  69:            (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
  70:            VALUES (?, 'payroll', 10000, 1, 1, 1, 0, 0, 0, 'system')""",
  71:         (no_del_tpl["id"],),
  72:     )
  73: 
  74:     # Custom template view-only on payroll (can_edit=0, can_delete=0)
  75:     adapter.execute(
  76:         """INSERT OR IGNORE INTO users
  77:            (username, nama, password_hash, role, is_active, branch_id, created_by)
  78:            VALUES ('TPL:PayrollViewOnly', 'PayrollViewOnly', '', 'template', 0, 10000, 'system')"""
  79:     )
  80:     view_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:PayrollViewOnly'").fetchone()
  81:     adapter.execute(
  82:         """INSERT OR IGNORE INTO user_permissions
  83:            (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
  84:            VALUES (?, 'payroll', 10000, 1, 0, 0, 0, 0, 0, 'system')""",
  85:         (view_tpl["id"],),
  86:     )
  87: 
  88:     pw = hash_password("Password123!")
  89:     adapter.execute(
  90:         """INSERT OR IGNORE INTO users
  91:            (username, nama, password_hash, role, is_active, branch_id, anchor_1, created_by)
  92:            VALUES
  93:            ('admin_t17', 'Admin T17', ?, 'admin', 1, 10000, NULL, 'system'),
  94:            ('nodel_t17', 'NoDel T17', ?, 'PayrollNoDel', 1, 10000, NULL, 'system'),
  95:            ('view_t17', 'View T17', ?, 'PayrollViewOnly', 1, 10000, NULL, 'system'),
  96:            ('mandor_t17', 'Mandor T17', ?, 'Mandor Lapangan', 1, 10000, 'WRK-T17-M1', 'system')""",
  97:         (pw, pw, pw, pw),
  98:     )
  99: 
 100:     conn.commit()
 101:     conn.close()
 102: 
 103: 
 104: def _create_test_app() -> FastAPI:
 105:     test_app = FastAPI(title="coffee.co GL (T-17 Test)")
 106: 
 107:     @test_app.middleware("http")
 108:     async def _csrf_mw(request, call_next):
 109:         if is_csrf_violation(request):
 110:             return JSONResponse(status_code=403, content={"detail": "CSRF validation failed."})
 111:         return await call_next(request)
 112: 
 113:     for item in GL_ROUTERS:
 114:         if isinstance(item, tuple):
 115:             router, module_key = item
 116:             if getattr(router, "prefix", "") == "/api/health":
 117:                 test_app.include_router(router)
 118:                 continue
 119:             deps = [Depends(get_current_user)]
 120:             if module_key:
 121:                 deps.append(Depends(require_module(module_key)))
 122:             test_app.include_router(router, dependencies=deps)
 123:         else:
 124:             test_app.include_router(item, dependencies=[Depends(get_current_user)])
 125: 
 126:     test_app.include_router(AUTH_ROUTER)
 127:     return test_app
 128: 
 129: 
 130: app = _create_test_app()
 131: 
 132: 
 133: @pytest.fixture(scope="session")
 134: def template_db_path(tmp_path_factory):
 135:     base = tmp_path_factory.mktemp("t17_worker_deactivate")
 136:     db_path = str(base / "template.sqlite")
 137:     _build_template_db(db_path)
 138:     return db_path
 139: 
 140: 
 141: @pytest.fixture(autouse=True)
 142: def isolated_db(tmp_path, monkeypatch, template_db_path):
 143:     test_db = str(tmp_path / "test_t17.sqlite")
 144:     shutil.copy2(template_db_path, test_db)
 145:     monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
 146:     monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
 147:     monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
 148:     invalidate_schema_cache()
 149:     yield test_db
 150:     invalidate_schema_cache()
 151: 
 152: 
 153: def _auth_headers(username: str) -> dict[str, str]:
 154:     with db() as c:
 155:         token = create_token(username, "test-secret-t17-key-0123456789abcdef", c=c)
 156:     return {"Authorization": f"Bearer {token}"}
 157: 
 158: 
 159: def test_01_deactivate_worker_and_employee_success():
 160:     client = TestClient(app)
 161:     headers = _auth_headers("admin_t17")
 162: 
 163:     # Deactivate worker via DELETE /api/payroll/workers/{kode}
 164:     res_w = client.delete("/api/payroll/workers/WRK-T17-01", headers=headers)
 165:     assert res_w.status_code == 200, res_w.text
 166:     assert res_w.json()["ok"] is True
 167: 
 168:     # Deactivate employee via DELETE /api/payroll/employees/{kode}
 169:     res_e = client.delete("/api/payroll/employees/EMP-T17-01", headers=headers)
 170:     assert res_e.status_code == 200, res_e.text
 171:     assert res_e.json()["ok"] is True
 172: 
 173:     with db() as c:
 174:         w = c.execute("SELECT status, is_active FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
 175:         assert w["is_active"] == 0 and w["status"] == "Non-Aktif"
 176:         e = c.execute("SELECT status, is_active FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
 177:         assert e["is_active"] == 0 and e["status"] == "Non-Aktif"
 178: 
 179: 
 180: def test_02_deactivate_active_mandor_rejected_400():
 181:     client = TestClient(app)
 182:     headers = _auth_headers("admin_t17")
 183: 
 184:     res = client.delete("/api/payroll/workers/WRK-T17-M1", headers=headers)
 185:     assert res.status_code == 400, res.text
 186:     assert "Mandor" in res.json()["detail"]
 187: 
 188: 
 189: def test_03_deactivate_worker_and_employee_rbac_403():
 190:     client = TestClient(app)
 191:     headers = _auth_headers("nodel_t17")
 192: 
 193:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=headers).status_code == 403
 194:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=headers).status_code == 403
 195: 
 196: 
 197: def test_04_reactivate_worker_and_employee_lifecycle_and_rbac():
 198:     client = TestClient(app)
 199:     admin_h = _auth_headers("admin_t17")
 200:     view_h  = _auth_headers("view_t17")
 201: 
 202:     # Deactivate first
 203:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
 204:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200
 205: 
 206:     # View-only user (can_edit=0) blocked 403
 207:     assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=view_h).status_code == 403
 208:     assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=view_h).status_code == 403
 209: 
 210:     # Admin reactivates both
 211:     assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=admin_h).status_code == 200
 212:     assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=admin_h).status_code == 200
 213: 
 214:     with db() as c:
 215:         w = c.execute("SELECT status, is_active FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
 216:         assert w["is_active"] == 1 and w["status"] == "Aktif"
 217:         e = c.execute("SELECT status, is_active FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
 218:         assert e["is_active"] == 1 and e["status"] == "Aktif"
 219: 
 220:     # Reactivating already-active fails 400; missing fails 404
 221:     assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=admin_h).status_code == 400
 222:     assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=admin_h).status_code == 400
 223:     assert client.put("/api/payroll/workers/NOT-EXIST/reactivate", headers=admin_h).status_code == 404
 224:     assert client.put("/api/payroll/employees/NOT-EXIST/reactivate", headers=admin_h).status_code == 404
 225: 
 226: 
 227: def test_05_active_only_filter_on_employees_and_workers():
 228:     client = TestClient(app)
 229:     admin_h = _auth_headers("admin_t17")
 230: 
 231:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
 232:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200
 233: 
 234:     # Default (active_only=1) dan active_only=1 menyembunyikan yang non-aktif
 235:     for url in ("/api/payroll/employees", "/api/payroll/employees?active_only=1"):
 236:         res = client.get(url, headers=admin_h)
 237:         assert res.status_code == 200, res.text
 238:         kodes = {r["kode"] for r in res.json()}
 239:         assert "EMP-T17-01" not in kodes
 240: 
 241:     for url in ("/api/payroll/workers", "/api/payroll/workers?active_only=1"):
 242:         res = client.get(url, headers=admin_h)
 243:         assert res.status_code == 200, res.text
 244:         kodes = {r["kode"] for r in res.json()}
 245:         assert "WRK-T17-01" not in kodes
 246: 
 247:     # active_only=0 menampilkan kembali item non-aktif dengan status & is_active akurat
 248:     res_emp0 = client.get("/api/payroll/employees?active_only=0", headers=admin_h)
 249:     assert res_emp0.status_code == 200, res_emp0.text
 250:     emp_map = {r["kode"]: r for r in res_emp0.json()}
 251:     assert "EMP-T17-01" in emp_map
 252:     assert emp_map["EMP-T17-01"]["is_active"] == 0
 253:     assert emp_map["EMP-T17-01"]["status"] == "Non-Aktif"
 254: 
 255:     res_wrk0 = client.get("/api/payroll/workers?active_only=0", headers=admin_h)
 256:     assert res_wrk0.status_code == 200, res_wrk0.text
 257:     wrk_map = {r["kode"]: r for r in res_wrk0.json()}
 258:     assert "WRK-T17-01" in wrk_map
 259:     assert wrk_map["WRK-T17-01"]["is_active"] == 0
 260:     assert wrk_map["WRK-T17-01"]["status"] == "Non-Aktif"
 261: 
 262: 
 263: def test_06_deactivate_missing_404_and_double_deactivate_400():
 264:     client = TestClient(app)
 265:     admin_h = _auth_headers("admin_t17")
 266: 
 267:     assert client.delete("/api/payroll/workers/NOT-EXIST", headers=admin_h).status_code == 404
 268:     assert client.delete("/api/payroll/employees/NOT-EXIST", headers=admin_h).status_code == 404
 269: 
 270:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
 271:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 400
 272: 
 273:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200
 274:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 400
 275: 
 276: 
 277: def test_07_mandor_lapangan_blocked_403_on_deactivate_and_reactivate():
 278:     client = TestClient(app)
 279:     admin_h = _auth_headers("admin_t17")
 280:     mandor_h = _auth_headers("mandor_t17")
 281: 
 282:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=mandor_h).status_code == 403
 283:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=mandor_h).status_code == 403
 284: 
 285:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
 286:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200
 287: 
 288:     assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=mandor_h).status_code == 403
 289:     assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=mandor_h).status_code == 403
 290: 
 291: 
 292: def test_08_audit_actor_updated_by_and_audit_log_for_deactivate_and_reactivate():
 293:     client = TestClient(app)
 294:     admin_h = _auth_headers("admin_t17")
 295: 
 296:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
 297:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200
 298: 
 299:     with db() as c:
 300:         w = c.execute("SELECT updated_by FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
 301:         e = c.execute("SELECT updated_by FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
 302:         assert w["updated_by"] == "admin_t17"
 303:         assert e["updated_by"] == "admin_t17"
 304: 
 305:         w_aud = c.execute(
 306:             "SELECT action, old_value, new_value, user FROM audit_log "
 307:             "WHERE table_name = 'workers' AND record_id = 'WRK-T17-01' ORDER BY id DESC LIMIT 1"
 308:         ).fetchone()
 309:         assert w_aud["action"] == "UPDATE"
 310:         assert w_aud["user"] == "admin_t17"
 311:         assert json.loads(w_aud["old_value"]) == {"is_active": 1, "status": "Aktif"}
 312:         assert json.loads(w_aud["new_value"]) == {"is_active": 0, "status": "Non-Aktif"}
 313: 
 314:         e_aud = c.execute(
 315:             "SELECT action, old_value, new_value, user FROM audit_log "
 316:             "WHERE table_name = 'employees' AND record_id = 'EMP-T17-01' ORDER BY id DESC LIMIT 1"
 317:         ).fetchone()
 318:         assert e_aud["action"] == "UPDATE"
 319:         assert e_aud["user"] == "admin_t17"
 320:         assert json.loads(e_aud["old_value"]) == {"is_active": 1, "status": "Aktif"}
 321:         assert json.loads(e_aud["new_value"]) == {"is_active": 0, "status": "Non-Aktif"}
 322: 
 323:     assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=admin_h).status_code == 200
 324:     assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=admin_h).status_code == 200
 325: 
 326:     with db() as c:
 327:         w = c.execute("SELECT updated_by FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
 328:         e = c.execute("SELECT updated_by FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
 329:         assert w["updated_by"] == "admin_t17"
 330:         assert e["updated_by"] == "admin_t17"
 331: 
 332:         w_aud = c.execute(
 333:             "SELECT action, old_value, new_value, user FROM audit_log "
 334:             "WHERE table_name = 'workers' AND record_id = 'WRK-T17-01' ORDER BY id DESC LIMIT 1"
 335:         ).fetchone()
 336:         assert w_aud["action"] == "UPDATE"
 337:         assert w_aud["user"] == "admin_t17"
 338:         assert json.loads(w_aud["old_value"]) == {"is_active": 0, "status": "Non-Aktif"}
 339:         assert json.loads(w_aud["new_value"]) == {"is_active": 1, "status": "Aktif"}
 340: 
 341:         e_aud = c.execute(
 342:             "SELECT action, old_value, new_value, user FROM audit_log "
 343:             "WHERE table_name = 'employees' AND record_id = 'EMP-T17-01' ORDER BY id DESC LIMIT 1"
 344:         ).fetchone()
 345:         assert e_aud["action"] == "UPDATE"
 346:         assert e_aud["user"] == "admin_t17"
 347:         assert json.loads(e_aud["old_value"]) == {"is_active": 0, "status": "Non-Aktif"}
 348:         assert json.loads(e_aud["new_value"]) == {"is_active": 1, "status": "Aktif"}
```

## 3. Output Mentah Penuh `py -m pytest tests/ -v`
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 99 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  1%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  2%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  4%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [  5%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [  6%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [  7%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [  8%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [  9%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 10%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 11%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 12%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 13%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 14%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 15%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 16%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 17%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 18%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 19%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 20%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 21%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 22%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 23%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 24%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 25%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 26%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 27%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 28%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 29%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 30%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 31%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 32%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 33%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 34%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 35%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 36%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 37%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 38%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 39%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 40%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 41%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 42%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 43%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 44%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 45%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 46%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 47%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 48%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 49%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 50%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 51%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 52%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 53%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 54%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 55%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 56%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 57%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 58%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 59%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 60%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 61%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 62%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 63%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 64%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 65%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 66%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 67%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 68%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 69%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 70%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 71%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 72%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 73%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 74%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 75%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 76%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 77%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 78%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 79%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [ 80%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 81%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 82%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 83%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn PASSED [ 84%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 85%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 86%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [ 87%]
tests/test_t16_master_coa.py::test_01_hard_delete_zero_trace_success PASSED [ 88%]
tests/test_t16_master_coa.py::test_02_hard_delete_fail_closed_guardrails PASSED [ 89%]
tests/test_t16_master_coa.py::test_03_soft_deactivate_behavior PASSED    [ 90%]
tests/test_t16_master_coa.py::test_04_rbac_enforcement PASSED            [ 91%]
tests/test_t17_worker_deactivate.py::test_01_deactivate_worker_and_employee_success PASSED [ 92%]
tests/test_t17_worker_deactivate.py::test_02_deactivate_active_mandor_rejected_400 PASSED [ 93%]
tests/test_t17_worker_deactivate.py::test_03_deactivate_worker_and_employee_rbac_403 PASSED [ 94%]
tests/test_t17_worker_deactivate.py::test_04_reactivate_worker_and_employee_lifecycle_and_rbac PASSED [ 95%]
tests/test_t17_worker_deactivate.py::test_05_active_only_filter_on_employees_and_workers PASSED [ 96%]
tests/test_t17_worker_deactivate.py::test_06_deactivate_missing_404_and_double_deactivate_400 PASSED [ 97%]
tests/test_t17_worker_deactivate.py::test_07_mandor_lapangan_blocked_403_on_deactivate_and_reactivate PASSED [ 98%]
tests/test_t17_worker_deactivate.py::test_08_audit_actor_updated_by_and_audit_log_for_deactivate_and_reactivate PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 4272 warnings
tests/test_t15_commercial_tax_summary.py: 3738 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 4300 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
tests/test_t14_commercial_tax_settlement.py: 46 warnings
tests/test_t15_commercial_tax_summary.py: 3782 warnings
tests/test_t16_master_coa.py: 33 warnings
tests/test_t17_worker_deactivate.py: 33 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py: 4 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
tests/test_t12_sapu_bersih.py: 1 warning
tests/test_t14_commercial_tax_settlement.py: 7 warnings
tests/test_t15_commercial_tax_summary.py: 3 warnings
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
===================== 99 passed, 16396 warnings in 54.48s =====================
```
