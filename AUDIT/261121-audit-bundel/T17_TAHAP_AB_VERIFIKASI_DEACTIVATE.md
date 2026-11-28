# TIKET T-17 — TAHAP A & B (VERIFIKASI KODE NYATA STRICT READ-ONLY)
- **SHA256 DB Production (Sebelum):** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`

## 1. `frontend-v2/src/api/payroll.js` (Baris 1–20)
```javascript
   1: // [FULL FROZEN FILE] - Do not modify without OVERRIDE FROZEN FUNCTION
   2: import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';
   3: 
   4: // ── Employees (Karyawan Tetap) ─────────────────────────────────────
   5: export const getEmployees    = (activeOnly = 1) => GET(`/payroll/employees?active_only=${activeOnly}`);
   6: export const getEmployee     = (kode)        => GET(`/payroll/employees/${kode}`);
   7: export const createEmployee  = (body)        => POST('/payroll/employees', body);
   8: export const updateEmployee  = (kode, body)  => PUT(`/payroll/employees/${kode}`, body);
   9: export const deleteEmployee  = (kode)        => DEL(`/payroll/employees/${kode}`);
  10: 
  11: // ── Workers (Tukang/Pekerja Lapangan) ─────────────────────────────
  12: export const getWorkers      = (activeOnly = 1) => GET(`/payroll/workers?active_only=${activeOnly}`);
  13: export const getWorker       = (kode)        => GET(`/payroll/workers/${kode}`);
  14: export const createWorker    = (body)        => POST('/payroll/workers', body);
  15: export const updateWorker    = (kode, body)  => PUT(`/payroll/workers/${kode}`, body);
  16: export const deleteWorker    = (kode)        => DEL(`/payroll/workers/${kode}`);
  17: 
  18: // ── Labor Groups (Grup Kerja) ──────────────────────────────────────
  19: export const getLaborGroups  = ()            => GET('/payroll/groups');
  20: export const createLaborGroup = (body)       => POST('/payroll/groups', body);
```

## 2. `frontend-v2/src/pages/WorkersPage.jsx`
### 2.1. Import (Baris 1–35)
```javascript
   1: import { formatRp } from '../utils/format';
   2: import { CurrencyInput, MaskedInput, CreatableCombobox } from '../components/ui';
   3: // =======================================================================
   4: // [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
   5: // This file is physically locked. Editing will cause Permission Denied.
   6: // =======================================================================
   7: import { useState, useEffect, useCallback } from 'react';
   8: import { Card, Button } from '../components/ui';
   9: import { useToast } from '../context/ToastContext';
  10: // import { getWorkers, getWorker, createWorker, updateWorker, deleteWorker } from '../api/payroll';
  11: import { getWorkers, getWorker, createWorker, updateWorker } from '../api/payroll'; // deleteWorker diarsipkan (unused)
  12: import { exportMasterDataPdf } from '../api/reports';
  13: import { getTaxPtkpList } from '../api/tax';
  14: import { getSettings } from '../api/settings';
  15: 
  16: /* ==============================================================================
  17:  * [CONSOLIDATED TO src/utils/format]
  18:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  19:  * const formatRp = (val) =>
  20:  *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
  21:  * ============================================================================== */
  22: 
  23: const formatKtp = (val) => {
  24:   if (!val) return '—';
  25:   const digits = String(val).replace(/\D/g, '');
  26:   const match = digits.match(/.{1,4}/g);
  27:   return match ? match.join('-') : val;
  28: };
  29: 
  30: // PERON Visual Identity
  31: const inputClass = 'w-full px-3 py-2 bg-transparent border border-[var(--color-border)] hover:border-[var(--color-primary)] focus:border-[var(--color-primary)] focus:bg-[var(--color-bg)] transition-colors rounded-md text-sm focus:outline-none font-medium text-[var(--color-foreground)]';
  32: const inputDisabledClass = 'w-full px-3 py-2 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md text-sm font-medium text-[var(--color-muted)] cursor-not-allowed opacity-70';
  33: const labelClass = 'block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider';
  34: const sectionTitle = 'text-sm font-bold text-[var(--color-primary)] mb-3';
  35: 
```

### 2.2. `confirmDeleteAction` (Baris 746–766)
```javascript
 746: 
 747:   const confirmDeleteAction = async () => {
 748:     if (loading || loadError) {
 749:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
 750:       return;
 751:     }
 752:     if (!selectedWorker) return;
 753:     setDeleting(selectedWorker.kode);
 754:     try {
 755:       await updateWorker(selectedWorker.kode, { status: 'Non-Aktif', is_active: 0 });
 756:       toast(`Pekerja ${selectedWorker.nama} dinonaktifkan.`, 'success');
 757:       setShowDeleteConfirm(false);
 758:       setSelected(null);
 759:       setPanelMode(null);
 760:       load();
 761:     } catch (e) {
 762:       toast(e?.message || 'Gagal menonaktifkan pekerja', 'error');
 763:     } finally {
 764:       setDeleting(null);
 765:     }
 766:   };
```

### 2.3. Modal Konfirmasi Nonaktifkan (Baris 1014–1039)
```javascript
1014:         {/* Delete Confirmation Modal */}
1015:         {showDeleteConfirm && selectedWorker && (
1016:           <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center fade-in">
1017:             <Card padding="md" className="max-w-md w-full bg-[var(--color-bg)] border border-[var(--color-border)] shadow-xl">
1018:               <div className="flex items-center gap-3 mb-3">
1019:                 <span className="text-2xl">⚠️</span>
1020:                 <h4 className="text-lg font-bold text-[var(--color-red)]">Nonaktifkan Pekerja?</h4>
1021:               </div>
1022:               <p className="text-sm text-[var(--color-foreground)] mb-2">
1023:                 Anda yakin ingin menonaktifkan pekerja <strong className="font-bold">{selectedWorker.nama}</strong> ({selectedWorker.kode})?
1024:               </p>
1025:               <p className="text-xs text-[var(--color-muted)] mb-5">
1026:                 Data historis upah lapangan tidak akan hilang, namun pekerja tidak akan muncul lagi di pemanggilan aktif.
1027:               </p>
1028:               <div className="flex justify-end gap-2">
1029:                 <Button size="sm" variant="outline" onClick={() => setShowDeleteConfirm(false)}>
1030:                   Batal
1031:                 </Button>
1032:                 <Button size="sm" variant="danger" onClick={confirmDeleteAction} loading={Boolean(deleting)}>
1033:                   Ya, Nonaktifkan
1034:                 </Button>
1035:               </div>
1036:             </Card>
1037:           </div>
1038:         )}
1039:       </div>
```

### 2.4. Cek `Aktifkan` / `reactivate` / `useAuth` / `effective_permissions` di `WorkersPage.jsx`
```text
(0 kecocokan)
```

## 3. `frontend-v2/src/pages/EmployeesPage.jsx`
### 3.1. Import (Baris 1–25)
```javascript
   1: import { formatRp } from '../utils/format';
   2: import { CurrencyInput, MaskedInput } from '../components/ui';
   3: // [FULL FROZEN FILE] - Do not modify without OVERRIDE FROZEN FUNCTION
   4: // =======================================================================
   5: // [AI CONTEXT] ACTIVE DATABASE TABLES: employees
   6: // =======================================================================
   7: import { useState, useEffect, useCallback } from 'react';
   8: import { Card, Button, CreatableCombobox } from '../components/ui';
   9: import { useToast } from '../context/ToastContext';
  10: import { getEmployees, createEmployee, updateEmployee, deleteEmployee } from '../api/payroll';
  11: // import { getCoaList } from '../api/coa'; // ARCHIVED: unused
  12: import { exportMasterDataPdf } from '../api/reports';
  13: import { getTaxPtkpList } from '../api/tax';
  14: import { getSettings } from '../api/settings';
  15: 
  16: // ── Helpers ───────────────────────────────────────────────────────────────────
  17: /* ==============================================================================
  18:  * [CONSOLIDATED TO src/utils/format]
  19:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  20:  * const formatRp = (val) =>
  21:  *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
  22:  * ============================================================================== */
  23: 
  24: const fmt = (v, fallback = '—') => (v && String(v).trim() !== '') ? v : fallback;
  25: const fmtDate = (v) => {
```

### 3.2. `confirmDeleteAction` (Baris 995–1021)
```javascript
 995:       return;
 996:     }
 997:     if (!emp) return;
 998:     setShowDeleteConfirm(true);
 999:   };
1000: 
1001:   const confirmDeleteAction = async () => {
1002:     if (loading || loadError) {
1003:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
1004:       return;
1005:     }
1006:     if (!selectedEmployee) return;
1007:     setDeleting(selectedEmployee.kode);
1008:     try {
1009:       await deleteEmployee(selectedEmployee.kode);
1010:       toast('Karyawan berhasil dinonaktifkan/dihapus', 'success');
1011:       setSelected(null);
1012:       setPanelMode(null);
1013:       setShowDeleteConfirm(false);
1014:       load();
1015:     } catch (e) {
1016:       toast(e?.message || 'Gagal menghapus', 'error');
1017:     } finally {
1018:       setDeleting(null);
1019:     }
1020:   };
1021: 
```

### 3.3. Modal Konfirmasi Nonaktifkan (Baris 1227–1252)
```javascript
1227:       {/* Modal Konfirmasi Hapus / Nonaktifkan Karyawan (E-6) */}
1228:       {showDeleteConfirm && selectedEmployee && (
1229:         <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center fade-in">
1230:           <Card padding="md" className="max-w-md w-full bg-[var(--color-bg)] border border-[var(--color-border)] shadow-xl">
1231:             <div className="flex items-center gap-3 mb-3">
1232:               <span className="text-2xl">⚠️</span>
1233:               <h4 className="text-lg font-bold text-[var(--color-red)]">Nonaktifkan Karyawan?</h4>
1234:             </div>
1235:             <p className="text-sm text-[var(--color-foreground)] mb-2">
1236:               Anda yakin ingin menonaktifkan karyawan <strong className="font-bold">{selectedEmployee.nama}</strong> ({selectedEmployee.kode})?
1237:             </p>
1238:             <p className="text-xs text-[var(--color-muted)] mb-5">
1239:               Data historis penggajian tidak akan hilang, namun karyawan tidak akan muncul lagi di pemanggilan aktif.
1240:             </p>
1241:             <div className="flex justify-end gap-2">
1242:               <Button size="sm" variant="outline" onClick={() => setShowDeleteConfirm(false)}>
1243:                 Batal
1244:               </Button>
1245:               <Button size="sm" variant="danger" onClick={confirmDeleteAction} loading={Boolean(deleting)}>
1246:                 Ya, Nonaktifkan
1247:               </Button>
1248:             </div>
1249:           </Card>
1250:         </div>
1251:       )}
1252:     </div>
```

### 3.4. Cek `Aktifkan` / `reactivate` / `useAuth` / `effective_permissions` di `EmployeesPage.jsx`
```text
(0 kecocokan)
```

## 4. Backend Deactivate & RBAC
### 4.1. `payroll/routes/payroll_api_router.py` — Worker Endpoints (Baris 480–498) & Employee Endpoints (Baris 560–578)
```python
 480: def get_worker(kode: str):
 481:     with db() as c: return worker_svc.WorkerService.get_worker(c, kode)
 482: 
 483: @router.post("/workers")
 484: def post_worker(b: WorkerBody):
 485:     with db() as c: return worker_svc.WorkerService.post_worker(c, b)
 486: 
 487: @router.put("/workers/{kode}")
 488: def put_worker(kode: str, b: WorkerBody):
 489:     with db() as c: return worker_svc.WorkerService.put_worker(c, kode, b)
 490: 
 491: @router.patch("/workers/{kode}/foto")
 492: def update_worker_foto(kode: str, foto: FotoBody):
 493:     with db() as c: return worker_svc.WorkerService.update_worker_foto(c, kode, foto.foto_ktp)
 494: 
 495: @router.delete("/workers/{kode}")
 496: def deactivate_worker(kode: str):
 497:     with db() as c: return worker_svc.WorkerService.deactivate_worker(c, kode)
 498: 

 560:         return data
 561: 
 562: @router.post("/employees")
 563: def post_employee(b: EmployeeBody):
 564:     with db() as c: return employee_svc.EmployeeService.post_employee(c, b)
 565: 
 566: @router.put("/employees/{kode}")
 567: def put_employee(kode: str, b: EmployeeBody):
 568:     with db() as c: return employee_svc.EmployeeService.put_employee(c, kode, b)
 569: 
 570: @router.patch("/employees/{kode}/foto")
 571: def update_employee_foto(kode: str, foto: FotoBody):
 572:     with db() as c: return employee_svc.EmployeeService.update_employee_foto(c, kode, foto.foto_ktp)
 573: 
 574: @router.delete("/employees/{kode}")
 575: def deactivate_employee(kode: str):
 576:     with db() as c: return employee_svc.EmployeeService.deactivate_employee(c, kode)
 577: 
 578: # ── Upah Lapangan ──────────────────────────────────────────────────────────────
```

### 4.2. `payroll/services/employee_service.py` (Baris 1–37)
```python
   1: # [AI CONTEXT] ACTIVE DATABASE TABLES: employees
   2: from payroll.repositories.employee_repo import EmployeeRepository
   3: from payroll.core.validation import validate_nik, validate_ptkp_for_entity
   4: from fastapi import HTTPException
   5: 
   6: class EmployeeService:
   7:     @staticmethod
   8:     def get_employees(c):
   9:         return EmployeeRepository.get_all(c)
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
  35:     def deactivate_employee(c, kode: str):
  36:         EmployeeRepository.deactivate(c, kode)
  37:         return {"ok": True}
```

### 4.3. `payroll/repositories/employee_repo.py` — `deactivate` (Baris 260–264)
```python
 260:     @staticmethod
 261:     def deactivate(c, kode):
 262:         c.execute("UPDATE employees SET is_active=0, status='Non-Aktif', updated_at=CURRENT_TIMESTAMP WHERE kode=?", (kode,))
 263:         write_audit(c, 'employees', kode, 'UPDATE',
 264:                     {"is_active": 1, "status": "Aktif"}, {"is_active": 0, "status": "Non-Aktif"})
```

### 4.4. `routes/__init__.py` — Guard RBAC Payroll (Baris 168–225)
```python
 168: def _apply_t06_get_guards():
 169:     # 1. Payroll Kantor — blokir Mandor Lapangan pada seluruh metode (GET/POST/PUT/DELETE)
 170:     for pr in (payroll_router, payroll_payment_router, payroll_pdf_router):
 171:         _attach_all_methods_guard(pr, Depends(require_non_field_mandor()))
 172: 
 173:     # payroll_router: /employees & /workers direduksi PII langsung di handler
 174:     _kasbon_payroll_paths = {
 175:         "/api/payroll/kasbon",
 176:         "/api/payroll/reports/kasbon",
 177:         "/api/payroll/reports/kasbon/export",
 178:         "/api/payroll/reports/kasbon-outstanding",
 179:     }
 180:     _attach_get_guard(
 181:         payroll_router,
 182:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
 183:         include_paths=_kasbon_payroll_paths,
 184:     )
 185:     _attach_get_guard(
 186:         payroll_router,
 187:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
 188:         exclude_paths=_kasbon_payroll_paths | {"/api/payroll/employees", "/api/payroll/workers"},
 189:     )
 190: 
 191:     # payroll_payment_router
 192:     _attach_get_guard(
 193:         payroll_payment_router,
 194:         Depends(require_any_module_view("payroll", "bank", block_field_mandor=True)),
 195:         include_paths={"/api/payroll/sumber-dana"},
 196:     )
 197:     _attach_get_guard(
 198:         payroll_payment_router,
 199:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
 200:         include_paths={"/api/payroll/kasbon-mutasi"},
 201:     )
 202:     _attach_get_guard(
 203:         payroll_payment_router,
 204:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
 205:         exclude_paths={"/api/payroll/sumber-dana", "/api/payroll/kasbon-mutasi"},
 206:     )
 207: 
 208:     # payroll_pdf_router
 209:     _attach_get_guard(
 210:         payroll_pdf_router,
 211:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
 212:         include_paths={"/api/payroll/kasbon/{kode}/voucher-preview"},
 213:     )
 214:     _attach_get_guard(
 215:         payroll_pdf_router,
 216:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
 217:         exclude_paths={"/api/payroll/kasbon/{kode}/voucher-preview"},
 218:     )
 219: 
 220:     # payroll_tax_report_router (ketat: hanya payroll, blokir Mandor & Kasir)
 221:     _attach_get_guard(
 222:         payroll_tax_report_router,
 223:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
 224:     )
 225: 
```

## 5. Status Frozen (`00_SYSTEMATRIBUT/frozen_list.txt`)
```text
   8: frontend-v2\src\pages\WorkersPage.jsx
  10: frontend-v2\src\pages\EmployeesPage.jsx
  11: payroll\routes\payroll_api_router.py
  12: payroll\repositories\employee_repo.py
  13: payroll\repositories\worker_repo.py
  49: frontend-v2\src\api\payroll.js
```

## 6. Verifikasi Integritas SHA256 Akhir
- **SHA256 DB Production (Sesudah):** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`
- **Status SHA256:** `IDENTIK 100%`