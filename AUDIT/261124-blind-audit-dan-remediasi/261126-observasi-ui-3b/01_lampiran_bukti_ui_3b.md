# LAMPIRAN BUKTI OBSERVASI TAHAP 1 — SUB-WAVE UI-3B (`F-05A-15`)

Dokumen ini berisi bukti mentah utuh hasil observasi *strict read-only* terhadap `frontend-v2\src\api\bank.js`, endpoint backend `410 Gone` pada `banking\routes\bank_api_router.py`, pemetaan pemanggil frontend di `frontend-v2\src`, dan status `FROZEN`.

---

## 1. Status `FROZEN` & Atribut OS (`00_SYSTEMATRIBUT\frozen_list.txt` & `Get-Item`)

### 1.1 Kutipan Verbatim `00_SYSTEMATRIBUT\frozen_list.txt` (Baris Terkait)
```text
1: # PROTOKOL OTORISASI FROZEN: 
2: # Jika agen menemukan status frozen pada file di daftar ini, dan ada detail yang harus diperbaiki/refactor,
3: # AGEN DILARANG MENGABAIKAN ATAU SKIP. Agen WAJIB melaporkan detail cacat tersebut 
4: # dan MEMINTA OTORISASI dari pengguna (user) terlebih dahulu sebelum memodifikasinya.
5: # File yang masuk daftar ini dikunci oleh OS (attrib +r).
...
50: frontend-v2\src\pages\BankStatementsPage.jsx
...
60: banking\routes\bank_api_router.py
61: frontend-v2\src\api\bank.js
```

### 1.2 Output Mentah `Get-Item` pada `frontend-v2\src\api\bank.js`
Perintah:
```powershell
Get-Item "frontend-v2\src\api\bank.js" | Select-Object FullName, IsReadOnly, Length
```
Output mentah:
```text
FullName   : C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\bank.js
IsReadOnly : False
Length     : 2177
```

---

## 2. Isi Utuh `frontend-v2\src\api\bank.js` (Baris 1–40)

Path: `frontend-v2\src\api\bank.js` (40 baris). Catatan: baris 1 tidak memuat header `[FULL FROZEN FILE]`; baris 32 memuat komentar `// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 31 / BUG M-2: Auth Bearer Download]`.

```javascript
1: import { GET, POST, PUT, DEL, uploadFile, downloadFile } from './client';
2: 
3: export const getBankAccounts       = (includeInactive = false) => GET(`/bank/accounts${includeInactive ? '?include_inactive=true' : ''}`);
4: export const createBankAccount     = (data)      => POST('/bank/accounts', data);
5: export const updateBankAccount     = (kode, data)=> PUT(`/bank/accounts/${kode}`, data);
6: export const deleteBankAccount     = (kode)      => DEL(`/bank/accounts/${kode}`);
7: export const reactivateBankAccount = (kode)      => PUT(`/bank/accounts/${kode}/reactivate`, {});
8: 
9: export const getBankImportLogs     = (accountId) => GET(accountId ? `/bank/import-logs?account_id=${accountId}` : '/bank/import-logs');
10: export const importBankCsv         = (kode, file) => uploadFile(`/bank/import-csv/${kode}`, file);
11: 
12: export const getBankStatements = (filters = {}) => {
13:   const params = new URLSearchParams();
14:   Object.entries(filters).forEach(([k, v]) => {
15:     if (v !== '' && v != null) params.append(k, v);
16:   });
17:   const qs = params.toString();
18:   return GET(`/bank/statements${qs ? '?' + qs : ''}`);
19: };
20: 
21: export const updateStatement = (id, data) => PUT(`/bank/statements/${id}`, data);
22: export const splitStatement  = (id, data) => POST(`/bank/statements/${id}/split`, data);
23: export const postStatements  = (ids)      => POST('/bank/statements/post', { ids });
24: export const recallStatements = (ids)     => POST('/bank/statements/recall', { ids });
25: 
26: /**
27:  * Export Data Penuh — download CSV dari backend.
28:  * Semua kolom teknis, semua status, tanpa limit.
29:  * Tujuan: transfer data / migrasi.
30:  */
31: export const printBankStatementReport = (params) => downloadFile(`/reports/pdf/bank-statement?` + new URLSearchParams(params), 'laporan-mutasi-bank.pdf');
32: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 31 / BUG M-2: Auth Bearer Download]
33: export const exportStatementsFull = (filters = {}) => {
34:   const params = new URLSearchParams();
35:   Object.entries(filters).forEach(([k, v]) => {
36:     if (v !== '' && v != null) params.append(k, v);
37:   });
38:   const qs = params.toString();
39:   return downloadFile(`/bank/statements/export-full${qs ? '?' + qs : ''}`, 'bank_statements_full.csv');
40: };
```

---

## 3. Verifikasi Endpoint Backend (`410 Gone` & Daftar Route Bank)

### 3.1 Output Mentah `Select-String` Endpoint `410` & `/statements/post|/statements/recall` di `banking\` dan `routes\`
Perintah:
```powershell
Get-ChildItem -Path "banking","routes" -Recurse -Include *.py | Select-String -Pattern "/statements/post|/statements/recall|410"
```
Output mentah:
```text
banking\routes\bank_api_router.py:272:@router.post("/statements/post")
banking\routes\bank_api_router.py:275:        410,
banking\routes\bank_api_router.py:280:@router.post("/statements/recall")
banking\routes\bank_api_router.py:283:        410,
banking\routes\bank_api_router.py:292:        410,
banking\routes\bank_api_router.py:377:        410,
routes\admin_routes.py:1202:            410,
```

### 3.2 Output Mentah `Select-String` Dekorator Router Bank (`routes\bank_account_api.py`, `banking\routes\bank_api_router.py`)
Perintah:
```powershell
Select-String -Path "routes\bank_account_api.py","banking\routes\bank_api_router.py" -Pattern "@router\.|410"
```
Output mentah:
```text
routes\bank_account_api.py:93:@router.get("/bank/accounts")
routes\bank_account_api.py:107:@router.post("/bank/accounts")
routes\bank_account_api.py:167:@router.post("/bank/accounts/with-coa")
routes\bank_account_api.py:273:@router.put("/bank/accounts/{kode}")
routes\bank_account_api.py:354:@router.delete("/bank/accounts/{kode}")
routes\bank_account_api.py:393:@router.put("/bank/accounts/{kode}/reactivate")
banking\routes\bank_api_router.py:181:@router.post("/import-csv/{account_kode}")
banking\routes\bank_api_router.py:207:@router.get("/statements")
banking\routes\bank_api_router.py:225:@router.get("/statements/{stmt_index_id}")
banking\routes\bank_api_router.py:238:@router.put("/statements/{stmt_index_id}")
banking\routes\bank_api_router.py:249:@router.post("/statements/{stmt_index_id}/split")
banking\routes\bank_api_router.py:260:@router.delete("/statements/{stmt_index_id}/split")
banking\routes\bank_api_router.py:272:@router.post("/statements/post")
banking\routes\bank_api_router.py:275:        410,
banking\routes\bank_api_router.py:280:@router.post("/statements/recall")
banking\routes\bank_api_router.py:283:        410,
banking\routes\bank_api_router.py:288:@router.get("/export-delegate")
banking\routes\bank_api_router.py:292:        410,
banking\routes\bank_api_router.py:297:@router.get("/statements/export-full")
banking\routes\bank_api_router.py:374:@router.post("/import-delegate")
banking\routes\bank_api_router.py:377:        410,
banking\routes\bank_api_router.py:382:@router.get("/stats")
banking\routes\bank_api_router.py:388:@router.get("/import-logs")
banking\routes\bank_api_router.py:404:@router.get("/reconciliations")
banking\routes\bank_api_router.py:421:@router.get("/reconciliations/report")
banking\routes\bank_api_router.py:441:@router.post("/reconciliations/finalize")
banking\routes\bank_api_router.py:460:@router.get("/reconciliations/{kode}/statement-preview")
banking\routes\bank_api_router.py:481:@router.post("/reconciliations/{kode}/statement-print")
banking\routes\bank_api_router.py:518:@router.get("/lines/unreconciled")
banking\routes\bank_api_router.py:560:@router.get("/lines/{bank_line_kode}/candidates")
banking\routes\bank_api_router.py:633:@router.post("/lines/match")
```

### 3.3 Kutipan Verbatim `banking\routes\bank_api_router.py` (Prefix & Handler `410 Gone` / Statements Terkait)
Prefix router (baris 64):
```python
64: router = APIRouter(prefix="/api/bank", tags=["bank"])
```

Blok route `statements` aktif & `410 Gone` (`banking\routes\bank_api_router.py`, baris 207–296 dan 374–380):
```python
207: @router.get("/statements")
208: def get_statements(
209:     account_id:  Optional[int] = None,
210:     periode:     Optional[str] = None,
211:     status:      Optional[str] = None,
212:     flag_export: Optional[int] = None,
213:     limit: int = 500,
214:     offset: int = 0,
215:     user: dict = Depends(get_current_user),
216: ):
217:     with db() as c:
218:         if limit < 1 or limit > 2000 or offset < 0:
219:             raise HTTPException(400, "limit harus 1..2000 dan offset tidak boleh negatif")
220:         data = get_statements_filtered(
221:             c, account_id, periode, status, flag_export, limit=limit, offset=offset
222:         )
223:     return [statement_money_response(s) for s in data]
...
238: @router.put("/statements/{stmt_index_id}")
239: def update_statement_endpoint(stmt_index_id: str, b: StatementUpdateBody,
240:                               user: dict = Depends(get_current_user)):
241:     try:
242:         update_statement(stmt_index_id, b)
243:     except OptimisticLockConflict as e:
244:         raise HTTPException(status_code=409, detail=str(e))
245:     except ValueError as e:
246:         raise HTTPException(status_code=400, detail=str(e))
247:     return {"ok": True}
248: 
249: @router.post("/statements/{stmt_index_id}/split")
250: def split_statement_endpoint(stmt_index_id: str, b: SplitBody,
251:                              user: dict = Depends(get_current_user)):
252:     try:
253:         split_statement(stmt_index_id, b)
254:     except OptimisticLockConflict as e:
255:         raise HTTPException(409, str(e))
256:     except ValueError as e:
257:         raise HTTPException(400, str(e))
258:     return {"ok": True}
...
272: @router.post("/statements/post")
273: def post_statements_endpoint(b: PostBody, user: dict = Depends(get_current_user)):
274:     raise HTTPException(
275:         410,
276:         "Posting jurnal dari staging bank telah dihentikan. Buat jurnal pada modul "
277:         "sumber lalu lakukan rekonsiliasi bank.",
278:     )
279: 
280: @router.post("/statements/recall")
281: def recall_statements_endpoint(b: PostBody, user: dict = Depends(get_current_user)):
282:     raise HTTPException(
283:         410,
284:         "Recall yang membatalkan jurnal telah dihentikan. Statement bank tidak "
285:         "berwenang melakukan void atas jurnal bisnis.",
286:     )
287: 
288: @router.get("/export-delegate")
289: def export_delegate(account_id: int, periode: Optional[str] = None,
290:                     user: dict = Depends(get_current_user)):
291:     raise HTTPException(
292:         410,
293:         "Delegasi COA dari staging bank telah dihentikan. Transaksi bisnis harus "
294:         "direkonsiliasikan ke jurnal modul asal.",
295:     )
...
374: @router.post("/import-delegate")
375: async def import_delegate(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
376:     raise HTTPException(
377:         410,
378:         "Impor COA ke staging bank telah dihentikan. Buat jurnal pada modul yang "
379:         "berwenang lalu lakukan rekonsiliasi bank.",
380:     )
```

---

## 4. Peta Pemanggil Frontend Lengkap (`frontend-v2\src`)

### 4.1 Output Mentah `Select-String` 1: `postStatements|recallStatements`
Perintah:
```powershell
Get-ChildItem -Path "frontend-v2\src" -Recurse -File | Select-String -Pattern "postStatements|recallStatements" | ForEach-Object { "$($_.Path):$($_.LineNumber):$($_.Line)" }
```
Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\bank.js:23:export const postStatements  = (ids)      => POST('/bank/statements/post', { ids });
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\bank.js:24:export const recallStatements = (ids)     => POST('/bank/statements/recall', { ids });
```
*(Catatan: Pencarian spesifik dengan `-Include *.js,*.jsx` menghasilkan baris yang sama persis; tidak ditemukan pemanggil maupun impor di berkas frontend mana pun di luar deklarasi ekspor pada `frontend-v2\src\api\bank.js`.)*

### 4.2 Output Mentah `Select-String` 2: `api/bank`
Perintah:
```powershell
Get-ChildItem -Path "frontend-v2\src" -Recurse -File | Select-String -Pattern "api/bank" | ForEach-Object { "$($_.Path):$($_.LineNumber):$($_.Line)" }
```
Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\BankExportPanel.jsx:3:import { exportStatementsFull } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\CommercialInvoicePreviewModal.jsx:7:import { getBankAccounts } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BankAccountsPage.jsx:5:import { getBankAccounts, createBankAccount, updateBankAccount, deleteBankAccount, reactivateBankAccount } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BankImportPage.jsx:3:import { getBankAccounts, getBankImportLogs, importBankCsv } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BankReconciliationPage.jsx:13:} from '../api/bank_reconciliation';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BankReconciliationPage.jsx:14:import { getBankAccounts } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BankStatementsPage.jsx:6:import { getBankStatements, getBankAccounts, printBankStatementReport } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\CustomerDownPaymentsPage.jsx:17:import { getBankAccounts } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasbonPage.jsx:11:import { getBankAccounts } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:18:import { getBankAccounts, getBankStatements } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:15:import { getBankStatements } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:618:      const bsNominal = parseFloat(selectedBs.nominal || 0); // nominal dari API /api/bank/statements sudah dalam Rupiah (via from_sen)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:12:import { getBankAccounts } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\RekapPajakPage.jsx:6:import { getBankAccounts } from '../api/bank';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesPaymentsPage.jsx:12:import { getBankAccounts } from '../api/bank';
```

### 4.3 Output Mentah `Select-String` Tambahan: Seluruh Nama Ekspor `bank.js` di `frontend-v2\src`
Perintah:
```powershell
Get-ChildItem -Path "frontend-v2\src" -Recurse -Include *.js,*.jsx | Select-String -Pattern "getBankAccounts|createBankAccount|updateBankAccount|deleteBankAccount|reactivateBankAccount|getBankImportLogs|importBankCsv|getBankStatements|updateStatement|splitStatement|postStatements|recallStatements|printBankStatementReport|exportStatementsFull"
```
Output mentah utuh:
```text
frontend-v2\src\api\bank.js:3:export const getBankAccounts       = (includeInactive = false) => GET(`/bank/accounts${includeInactive ? '?include_inactive=true' : ''}`);
frontend-v2\src\api\bank.js:4:export const createBankAccount     = (data)      => POST('/bank/accounts', data);
frontend-v2\src\api\bank.js:5:export const updateBankAccount     = (kode, data)=> PUT(`/bank/accounts/${kode}`, data);
frontend-v2\src\api\bank.js:6:export const deleteBankAccount     = (kode)      => DEL(`/bank/accounts/${kode}`);
frontend-v2\src\api\bank.js:7:export const reactivateBankAccount = (kode)      => PUT(`/bank/accounts/${kode}/reactivate`, {});
frontend-v2\src\api\bank.js:9:export const getBankImportLogs     = (accountId) => GET(accountId ? `/bank/import-logs?account_id=${accountId}` : '/bank/import-logs');
frontend-v2\src\api\bank.js:10:export const importBankCsv         = (kode, file) => uploadFile(`/bank/import-csv/${kode}`, file);
frontend-v2\src\api\bank.js:12:export const getBankStatements = (filters = {}) => {
frontend-v2\src\api\bank.js:21:export const updateStatement = (id, data) => PUT(`/bank/statements/${id}`, data);
frontend-v2\src\api\bank.js:22:export const splitStatement  = (id, data) => POST(`/bank/statements/${id}/split`, data);
frontend-v2\src\api\bank.js:23:export const postStatements  = (ids)      => POST('/bank/statements/post', { ids });
frontend-v2\src\api\bank.js:24:export const recallStatements = (ids)     => POST('/bank/statements/recall', { ids });
frontend-v2\src\api\bank.js:31:export const printBankStatementReport = (params) => downloadFile(`/reports/pdf/bank-statement?` + new URLSearchParams(params), 'laporan-mutasi-bank.pdf');
frontend-v2\src\api\bank.js:33:export const exportStatementsFull = (filters = {}) => {
frontend-v2\src\components\BankExportPanel.jsx:3:import { exportStatementsFull } from '../api/bank';
frontend-v2\src\components\BankExportPanel.jsx:165:    exportStatementsFull({
frontend-v2\src\components\CommercialInvoicePreviewModal.jsx:7:import { getBankAccounts } from '../api/bank';
frontend-v2\src\components\CommercialInvoicePreviewModal.jsx:41:        getBankAccounts().catch(() => []),
frontend-v2\src\pages\BankAccountsPage.jsx:5:import { getBankAccounts, createBankAccount, updateBankAccount, deleteBankAccount, reactivateBankAccount } from '../api/bank';
frontend-v2\src\pages\BankAccountsPage.jsx:41:      getBankAccounts(true),
frontend-v2\src\pages\BankAccountsPage.jsx:56:    Promise.all([getBankAccounts(true), getSumberDana(true)])
frontend-v2\src\pages\BankAccountsPage.jsx:123:      updateBankAccount(editTarget.kode, {
frontend-v2\src\pages\BankAccountsPage.jsx:134:      createBankAccount({
frontend-v2\src\pages\BankAccountsPage.jsx:150:      deleteBankAccount(row.kode)
frontend-v2\src\pages\BankAccountsPage.jsx:161:      reactivateBankAccount(row.kode)
frontend-v2\src\pages\BankImportPage.jsx:3:import { getBankAccounts, getBankImportLogs, importBankCsv } from '../api/bank';
frontend-v2\src\pages\BankImportPage.jsx:23:        getBankAccounts(),
frontend-v2\src\pages\BankImportPage.jsx:24:        getBankImportLogs()
frontend-v2\src\pages\BankImportPage.jsx:57:      const res = await importBankCsv(selectedKode, fileToSend);
frontend-v2\src\pages\BankImportPage.jsx:77:      const newLogs = await getBankImportLogs();
frontend-v2\src\pages\BankReconciliationPage.jsx:14:import { getBankAccounts } from '../api/bank';
frontend-v2\src\pages\BankReconciliationPage.jsx:204:        const response = await getBankAccounts();
frontend-v2\src\pages\BankStatementsPage.jsx:6:import { getBankStatements, getBankAccounts, printBankStatementReport } from '../api/bank';
frontend-v2\src\pages\BankStatementsPage.jsx:38:        getBankStatements({ periode }),
frontend-v2\src\pages\BankStatementsPage.jsx:39:        getBankAccounts(true)
frontend-v2\src\pages\BankStatementsPage.jsx:67:      await printBankStatementReport({
frontend-v2\src\pages\CustomerDownPaymentsPage.jsx:17:import { getBankAccounts } from '../api/bank';
frontend-v2\src\pages\CustomerDownPaymentsPage.jsx:196:    getBankAccounts().then((r) => setBankAccounts(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
frontend-v2\src\pages\KasbonPage.jsx:11:import { getBankAccounts } from '../api/bank';
frontend-v2\src\pages\KasbonPage.jsx:95:    Promise.all([getKasbon(), getWorkers(), getEmployees(), getBankAccounts(), getPaymentMethods(), getSumberDana()])
frontend-v2\src\pages\KasKecilPage.jsx:18:import { getBankAccounts, getBankStatements } from '../api/bank';
frontend-v2\src\pages\KasKecilPage.jsx:139:    getBankAccounts(false).then(r => setActiveBanks(r.data || r)).catch(console.error);
frontend-v2\src\pages\KasKecilPage.jsx:140:    getBankStatements({ status: 'STAGING' }).then(r => setBankStatements(r.data || r)).catch(console.error);
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:15:import { getBankStatements } from '../api/bank';
frontend-v2\src\pages\PurchaseInvoicesPage.jsx:339:      const res = await getBankStatements({ status: 'STAGING' });
frontend-v2\src\pages\PurchasePaymentsPage.jsx:12:import { getBankAccounts } from '../api/bank';
frontend-v2\src\pages\PurchasePaymentsPage.jsx:98:      getBankAccounts(),
frontend-v2\src\pages\RekapPajakPage.jsx:6:import { getBankAccounts } from '../api/bank';
frontend-v2\src\pages\RekapPajakPage.jsx:170:      const res = await getBankAccounts();
frontend-v2\src\pages\SalesPaymentsPage.jsx:12:import { getBankAccounts } from '../api/bank';
frontend-v2\src\pages\SalesPaymentsPage.jsx:88:      getBankAccounts(),
```
