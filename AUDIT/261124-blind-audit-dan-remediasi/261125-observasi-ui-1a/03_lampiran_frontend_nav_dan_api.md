# Lampiran 03 — Peta Frontend, Status FROZEN/IsReadOnly, Navigasi, & API Client

Berkas ini memuat bukti pencarian kode `frontend-v2/src/`, inventarisasi berkas & status `IsReadOnly`, daftar berkas `frontend-v2\` pada `00_SYSTEMATRIBUT\frozen_list.txt`, serta kutipan verbatim routing, sidebar, guard permission/setting `inv_enabled`, dan API client.

---

## 1. Pencarian `project-returns` & `inventory_return` di `frontend-v2/src/` (`Langkah 2.1`)

Perintah:
```powershell
Get-ChildItem "frontend-v2\src" -Recurse -File | Select-String -Pattern "project-returns|inventory_return"
```
Output mentah:
```text
(kosong — 0 kecocokan)
```
Fakta terverifikasi: Belum ada satu pun pemanggil endpoint `/api/inventory/project-returns` maupun simbol `inventory_return` di seluruh `frontend-v2/src/`.

---

## 2. Inventarisasi Berkas `frontend-v2/src/api/` & `frontend-v2/src/pages/` (`Langkah 2.2`)

Perintah:
```powershell
Get-ChildItem "frontend-v2\src" -File | Select-Object Name, IsReadOnly
Get-ChildItem "frontend-v2\src\api" -File | Select-Object Name, IsReadOnly
Get-ChildItem "frontend-v2\src\pages" -File | Select-Object Name, IsReadOnly
```
Output mentah:
```text
--- frontend-v2/src (root) ---

Name      IsReadOnly
----      ----------
App.css        False
App.jsx        False
index.css      False
main.jsx       False


--- frontend-v2/src/api ---

Name                   IsReadOnly
----                   ----------
admin.js                    False
annualClosing.js            False
asset.js                    False
auth.js                     False
bank.js                     False
bank_reconciliation.js      False
cash.js                     False
client.js                   False
coa.js                      False
contractor_billing.js       False
customer_dp.js              False
dashboard.js                False
direct_sales.js             False
enums.js                    False
field.js                    False
inventory.js                False
journal.js                  False
partner.js                  False
payroll.js                  False
petty_cash.js               False
project.js                  False
purchase.js                 False
purchase_order.js           False
rab.js                      False
reports.js                  False
settings.js                 False
tax.js                      False


--- frontend-v2/src/pages ---

Name                              IsReadOnly
----                              ----------
.gitkeep                               False
ArusKasPage.jsx                        False
AsetDaftarPage.jsx                     False
AsetKategoriPage.jsx                   False
BankAccountsPage.jsx                   False
BankImportPage.jsx                     False
BankReconciliationPage.jsx             False
BankStatementsPage.jsx                 False
BranchesPage.jsx                       False
BukuBesarPage.jsx                      False
ClientsProjectsPage.jsx                False
COAPage.jsx                            False
CoaSetupPage.jsx                       False
ContractorBillingPage.jsx              False
CustomerDownPaymentsPage.jsx           False
DasarPajakPage.jsx                     False
DashboardPage.jsx                      False
DbStructPage.jsx                       False
DirectSalesPage.jsx                    False
DpPositionReportPage.jsx               False
EmployeesPage.jsx                      False
ExecutiveProjectCashPage.jsx           False
FieldUpahPage.jsx                      False
FirstRunWizardPage.jsx                 False
GajiKantorPage.jsx                     False
GajiMingguanPage.jsx                   False
ImportExportPage.jsx                   False
InventoryCategoriesPage.jsx            False
InventoryItemsPage.jsx                 False
InventoryLocationsPage.jsx             False
InventoryMovementsPage.jsx             False
InventoryStocktakePage.jsx             False
JournalPage.jsx                        False
KartuHutangPage.jsx                    False
KartuPiutangPage.jsx                   False
KasbonPage.jsx                         False
KasKecilLaporanPage.jsx                False
KasKecilPage.jsx                       False
KasKeluarPage.jsx                      False
KasMasukPage.jsx                       False
LabaRugiPage.jsx                       False
LaborGroupsPage.jsx                    False
LaporanPajakGajiPage.jsx               False
LapRepBiayaPage.jsx                    False
LapRepGrupPage.jsx                     False
LapRepIndividuPage.jsx                False
LapRepKasbonPage.jsx                   False
LapRepProyekPage.jsx                   False
LoginPage.jsx                          False
MaterialProcurementReportPage.jsx      False
NeracaPage.jsx                         False
OwnerPayrollReportPage.jsx             False
PayrollPaymentsPage.jsx                False
ProjectCashAbsorptionPage.jsx          False
ProjectLaborMatrixPage.jsx             False
ProjectLaborReportPage.jsx             False
PurchaseInvoicesPage.jsx               False
PurchaseOrdersPage.jsx                 False
PurchasePaymentsPage.jsx               False
RabPage.jsx                            False
RekapPajakPage.jsx                     False
RiwayatPage.jsx                        False
SaldoAwalPage.jsx                      False
SalesInvoicesPage.jsx                  False
SalesPaymentsPage.jsx                  False
SettingsPage.jsx                       False
ThemeSettingsPage.jsx                  False
TrialBalancePage.jsx                   False
TutupBukuPage.jsx                      False
UIKitDemo.jsx                          False
UpahLapanganPage.jsx                   False
UserGuidePage.jsx                      False
VendorsPage.jsx                        False
WorkersPage.jsx                        False
```

---

## 3. `00_SYSTEMATRIBUT\frozen_list.txt` (Seluruh Baris `frontend-v2/`) & Cek `IsReadOnly` (`Langkah 2.3`)

Kutipan verbatim baris `frontend-v2\` dari `00_SYSTEMATRIBUT\frozen_list.txt`:
```text
   1: # PROTOKOL OTORISASI FROZEN: 
   2: # Jika agen menemukan status frozen pada file di daftar ini, dan ada detail yang harus diperbaiki/refactor,
   3: # AGEN DILARANG MENGABAIKAN ATAU SKIP. Agen WAJIB melaporkan detail cacat tersebut 
   4: # dan MEMINTA OTORISASI dari pengguna (user) terlebih dahulu sebelum memodifikasinya.
   5: # File yang masuk daftar ini dikunci oleh OS (attrib +r).
   8: frontend-v2\src\pages\WorkersPage.jsx
   9: frontend-v2\src\pages\LaborGroupsPage.jsx
  10: frontend-v2\src\pages\EmployeesPage.jsx
  16: frontend-v2\src\pages\VendorsPage.jsx
  17: frontend-v2\src\pages\ClientsProjectsPage.jsx
  22: frontend-v2\src\pages\UpahLapanganPage.jsx
  24: frontend-v2\src\pages\InventoryItemsPage.jsx
  28: frontend-v2\src\pages\GajiMingguanPage.jsx
  33: frontend-v2\src\pages\BankAccountsPage.jsx
  34: frontend-v2\src\pages\TutupBukuPage.jsx
  35: frontend-v2\src\pages\InventoryCategoriesPage.jsx
  36: frontend-v2\src\pages\InventoryMovementsPage.jsx
  37: frontend-v2\src\pages\InventoryStocktakePage.jsx
  49: frontend-v2\src\api\payroll.js
  50: frontend-v2\src\pages\BankStatementsPage.jsx
  51: frontend-v2\src\api\enums.js
  52: frontend-v2\src\pages\KasKecilPage.jsx
  53: frontend-v2\src\pages\KasKeluarPage.jsx
  54: frontend-v2\src\pages\KasMasukPage.jsx
  55: frontend-v2\src\pages\AsetDaftarPage.jsx
  56: frontend-v2\src\pages\GajiKantorPage.jsx
  57: frontend-v2\src\pages\DasarPajakPage.jsx
  61: frontend-v2\src\api\bank.js
  62: frontend-v2\src\components\BankExportPanel.jsx
  64: frontend-v2\src\api\purchase.js
  65: frontend-v2\src\pages\SalesInvoicesPage.jsx
  66: frontend-v2\src\api\inventory.js
  67: frontend-v2\src\pages\BankReconciliationPage.jsx
  68: frontend-v2\src\api\bank_reconciliation.js
  70: frontend-v2\src\pages\PayrollPaymentsPage.jsx
  73: frontend-v2\src\pages\PurchaseInvoicesPage.jsx
  82: frontend-v2\src\pages\SalesPaymentsPage.jsx
  83: frontend-v2\src\pages\JournalPage.jsx
  89: frontend-v2\src\api\petty_cash.js
  90: frontend-v2\src\pages\KasKecilLaporanPage.jsx
  91: frontend-v2\src\pages\DpPositionReportPage.jsx
  92: frontend-v2\src\services\MutationRepository.js
  93: frontend-v2\src\services\MutationEngine.js
  94: frontend-v2\src\components\SyncQueueModal.jsx
```

Output pengecekan atribut `IsReadOnly` pada berkas frontend target & pendukung:
```text
frontend-v2\src\App.jsx | IsReadOnly=False
frontend-v2\src\layouts\Sidebar.jsx | IsReadOnly=False
frontend-v2\src\data\sidebar.json | IsReadOnly=False
frontend-v2\src\data\menuModules.js | IsReadOnly=False
frontend-v2\src\api\inventory.js | IsReadOnly=False
frontend-v2\src\api\project.js | IsReadOnly=False
frontend-v2\src\api\enums.js | IsReadOnly=False
frontend-v2\src\api\client.js | IsReadOnly=False
frontend-v2\src\pages\InventoryMovementsPage.jsx | IsReadOnly=False
frontend-v2\src\pages\InventoryItemsPage.jsx | IsReadOnly=False
frontend-v2\src\pages\InventoryCategoriesPage.jsx | IsReadOnly=False
frontend-v2\src\pages\InventoryLocationsPage.jsx | IsReadOnly=False
frontend-v2\src\pages\InventoryStocktakePage.jsx | IsReadOnly=False
```

---

## 4. Routing & Guard Inventori (`Langkah 2.4`)

### `frontend-v2/src/App.jsx` (Baris 25–30, 94–135, 209–214)

```jsx
  25: import InventoryItemsPage from './pages/InventoryItemsPage';
  26: import InventoryCategoriesPage from './pages/InventoryCategoriesPage';
  27: import InventoryLocationsPage from './pages/InventoryLocationsPage';
  28: import InventoryMovementsPage from './pages/InventoryMovementsPage';
  29: import InventoryStocktakePage from './pages/InventoryStocktakePage';
  30: import RabPage from './pages/RabPage';
```

```jsx
  94: function RequireModuleRoute({ moduleKey, children }) {
  95:   const { user } = useAuth();
  96:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
  97:   if (hasModuleView(moduleKey, user?.effective_permissions, isReserved)) {
  98:     return children;
  99:   }
 100:   return (
 101:     <div className="max-w-lg mx-auto mt-16 p-6 bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl text-center space-y-3 shadow-sm">
 102:       <div className="text-3xl">🔒</div>
 103:       <h2 className="text-lg font-bold text-[var(--color-text)]">Akses Modul Tidak Tersedia</h2>
 104:       <p className="text-sm text-[var(--color-muted)]">
 105:         Anda tidak memiliki izin lihat untuk modul ini. Hubungi Administrator apabila Anda memerlukan akses.
 106:       </p>
 107:       <div className="pt-2">
 108:         <Link
 109:           to="/dashboard"
 110:           className="inline-flex items-center px-4 py-2 rounded-lg bg-[var(--color-primary)] text-white text-sm font-medium hover:opacity-90 transition"
 111:         >
 112:           Kembali ke Beranda
 113:         </Link>
 114:       </div>
 115:     </div>
 116:   );
 117: }
 118: 
 119: function InventoryReadOnlyWrapper({ children }) {
 120:   const { settings } = useAppContext();
 121:   const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
 122:   return (
 123:     <>
 124:       {!invEnabled && (
 125:         <div className="mx-4 mt-3 mb-1 px-4 py-2.5 rounded-lg border border-amber-300 dark:border-amber-700/70 bg-amber-50 dark:bg-amber-950/40 text-amber-900 dark:text-amber-200 text-xs flex items-center gap-2 shadow-xs">
 126:           <span className="text-base shrink-0">🔒</span>
 127:           <span>
 128:             <strong>Mode Inventori Nonaktif (inv_enabled = 0)</strong> — Akses Baca Historis Saja. Penambahan, perubahan, mutasi, dan opname stok dikunci oleh sistem.
 129:           </span>
 130:         </div>
 131:       )}
 132:       {children}
 133:     </>
 134:   );
 135: }
```

```jsx
 209:           <Route path="inventory/items" element={<RequireModuleRoute moduleKey="M-146"><InventoryItemsPage /></RequireModuleRoute>} />
 210:           <Route path="inventory/categories" element={<RequireModuleRoute moduleKey="M-146"><InventoryCategoriesPage /></RequireModuleRoute>} />
 211:           <Route path="inventory/locations" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryLocationsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 212:           <Route path="inventory/movements" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryMovementsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 213:           <Route path="inventory/stocktake" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryStocktakePage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
```

### `frontend-v2/src/layouts/Sidebar.jsx` (Baris 10–25, 112–148, 252–282)

```jsx
  10: const groupMapping = {
  11:   bank: 'perbankan',
  12:   purchase: 'pembelian',
  13:   sales: 'penjualan',
  14:   journal: 'keuangan',
  15:   rab: 'rab',
  16:   'M-146': 'inventory',
  17:   settings: 'pengaturan',
  18:   payroll: 'sdm',
  19:   fixed_asset: 'aset',
  20: };
```

```jsx
 112: const MASTER_CLUSTERS = [
 113:   { id: 'm-mitra', label: 'Mitra & Entitas', keys: ['OPS-01', 'OPS-07'] },
 114:   { id: 'm-fin', label: 'Keuangan & Perbankan', keys: ['BNK-01', 'OPS-04', 'OPS-05'] },
 115:   { id: 'm-sdm', label: 'SDM & Tenaga Kerja', keys: ['PAY-10', 'PAY-11', 'PAY-12'] },
 116:   { id: 'm-log', label: 'Logistik & Inventori', keys: ['INV-01', 'INV-02', 'INV-05'] },
 117:   { id: 'm-ast', label: 'Aset & Inventaris', keys: ['AST-01', 'AST-02'] },
 118: ];
 119: 
 120: /**
 121:  * Sub-kluster untuk Transaksi Harian sesuai Alur Operasional
 122:  */
 123: const TRANSAKSI_CLUSTERS = [
 124:   { id: 't-kas', label: 'Kas & Perbankan', keys: ['BNK-04', 'BNK-05', 'BNK-06', 'BNK-02', 'BNK-03', 'BNK-07'] },
 125:   { id: 't-pur', label: 'Pembelian & Hutang (AP)', keys: ['PUR-05', 'PUR-02', 'PUR-04'] },
 126:   { id: 't-sal', label: 'Penjualan & Piutang (AR)', keys: ['OPS-02', 'SAL-DP', 'SAL-04', 'SAL-03', 'SAL-05'] },
 127:   { id: 't-rab', label: 'Konstruksi & Proyek', keys: ['RAB-01'] },
 128:   { id: 't-pay', label: 'SDM & Penggajian', keys: ['PAY-01', 'PAY-03', 'PAY-02', 'PAY-04', 'PAY-13'] },
 129:   { id: 't-inv', label: 'Gudang & Inventori', keys: ['INV-03', 'INV-04'] },
 130:   { id: 't-gl', label: 'Buku Besar & Akuntansi', keys: ['FIN-02', 'FIN-04', 'FIN-03'] },
 131: ];
```

```jsx
 144: export default function Sidebar({ isOpen }) {
 145:   const { isGlobalNode, settings } = useAppContext();
 146:   const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
```

```jsx
 252:   const { hiddenGroups, hiddenPrefixes, hiddenExacts } = getInactiveRules(activeModules);
 253: 
 254:   // Filter groups dan item dengan keamanan hak akses & node identity
 255:   const filteredGroups = useMemo(() => {
 256:     return orderedSidebarGroups.map(group => {
 257:       if (hiddenGroups.has(group.id)) return null;
 258: 
 259:       const filteredItems = removeDanglingSublabels(group.items.map(item => {
 260:         if (item.hidden) return null;
 261:         if (item.nav_id && hiddenExacts.has(item.nav_id)) return null;
 262:         if (item.idx_key && hiddenPrefixes.some(prefix => item.idx_key.startsWith(prefix))) return null;
 263:         
 264:         // Node Identity Constraint
 265:         if (!isGlobalNode && (item.idx_key === 'FIN-05' || item.idx_key === 'SYS-03')) return null;
 266: 
 267:         // Inventory Mode (inv_enabled = 0): Sembunyikan operasional gudang, pertahankan Katalog (INV-01 & INV-02)
 268:         if (!invEnabled && (item.idx_key === 'INV-03' || item.idx_key === 'INV-04' || item.idx_key === 'INV-05')) return null;
 269: 
 270:         // Role-Template Permission Filter
 271:         if (item.idx_key && !isItemVisible(item.idx_key, user?.effective_permissions, isReserved)) return null;
 272: 
 273:         return item;
 274:       }));
 275: 
 276:       const hasItems = filteredItems.some(i => i && i.type !== 'sublabel');
 277:       if (!hasItems) return null;
 278: 
 279:       return { ...group, items: filteredItems };
 280:     }).filter(Boolean);
 281:   }, [hiddenGroups, hiddenExacts, hiddenPrefixes, isGlobalNode, user?.effective_permissions, isReserved, invEnabled]);
```

### `frontend-v2/src/data/sidebar.json` (Baris 382–460, Grup `inventory`)

```json
 382:     {
 383:       "id": "inventory",
 384:       "label": "Inventori & Logistik",
 385:       "order": 50,
 386:       "icon": "📦",
 387:       "toggleable": true,
 388:       "default_open": false,
 389:       "items": [
 390:         {
 391:           "type": "item",
 392:           "idx_key": "INV-01",
 393:           "label": "Master Item",
 394:           "icon": "🗂",
 395:           "nav_id": "nav-inventory-items",
 396:           "action": {
 397:             "type": "go",
 398:             "args": [
 399:               "inventory",
 400:               "items"
 401:             ]
 402:           }
 403:         },
 404:         {
 405:           "type": "item",
 406:           "idx_key": "INV-02",
 407:           "label": "Kategori Barang",
 408:           "icon": "🏷️",
 409:           "nav_id": "nav-inventory-categories",
 410:           "action": {
 411:             "type": "go",
 412:             "args": [
 413:               "inventory",
 414:               "categories"
 415:             ]
 416:           }
 417:         },
 418:         {
 419:           "type": "item",
 420:           "idx_key": "INV-05",
 421:           "label": "Master Gudang & Lokasi",
 422:           "icon": "🏢",
 423:           "nav_id": "nav-inventory-locations",
 424:           "action": {
 425:             "type": "go",
 426:             "args": [
 427:               "inventory",
 428:               "locations"
 429:             ]
 430:           }
 431:         },
 432:         {
 433:           "type": "item",
 434:           "idx_key": "INV-03",
 435:           "label": "Mutasi Barang",
 436:           "icon": "🔄",
 437:           "nav_id": "nav-inventory-movements",
 438:           "action": {
 439:             "type": "go",
 440:             "args": [
 441:               "inventory",
 442:               "movements"
 443:             ]
 444:           }
 445:         },
 446:         {
 447:           "type": "item",
 448:           "idx_key": "INV-04",
 449:           "label": "Stock Opname",
 450:           "icon": "📋",
 451:           "nav_id": "nav-inventory-stocktake",
 452:           "action": {
 453:             "type": "go",
 454:             "args": [
 455:               "inventory",
 456:               "stocktake"
 457:             ]
 458:           }
 459:         }
 460:       ]
 461:     },
```

### `frontend-v2/src/data/menuModules.js` (Baris 59–65, 113–156)

```js
  59:   // Inventori
  60:   "INV-01": "M-146", // Master Item
  61:   "INV-02": "M-146", // Kategori & Lokasi
  62:   "INV-03": "M-146", // Mutasi Barang
  63:   "INV-04": "M-146", // Stock Opname
  64:   "INV-05": "M-146", // Master Gudang & Lokasi
```

```js
 113: export function hasModuleView(modKey, effPerms, isReserved) {
 114:   if (isReserved || effPerms === "*") {
 115:     return true;
 116:   }
 117:   if (modKey === null) {
 118:     return true;
 119:   }
 120:   if (!modKey) {
 121:     return false;
 122:   }
 123:   if (!effPerms || typeof effPerms !== "object") {
 124:     return false;
 125:   }
 126:   const keys = Array.isArray(modKey) ? modKey : [modKey];
 127:   return keys.some((k) => {
 128:     const perms = effPerms[k];
 129:     return Array.isArray(perms) && perms.includes("view");
 130:   });
 131: }
 132: 
 133: /**
 134:  * Determines if a single menu item is visible to the acting user.
 135:  * @param {string} idxKey - The item's unique key from sidebar.json.
 136:  * @param {Object|string} effPerms - The effective_permissions from session ('*' or object).
 137:  * @param {boolean} isReserved - True if the user has a reserved role (owner, admin).
 138:  * @returns {boolean}
 139:  */
 140: export function isItemVisible(idxKey, effPerms, isReserved) {
 141:   if (isReserved || effPerms === "*") {
 142:     return true;
 143:   }
 144:   if (!idxKey) {
 145:     return true;
 146:   }
 147:   const modKey = MENU_ITEM_MODULES[idxKey];
 148:   if (modKey === null) {
 149:     return true;
 150:   }
 151:   if (!modKey) {
 152:     // Unmapped item (should not exist in prod, covered by tests)
 153:     return false;
 154:   }
 155:   return hasModuleView(modKey, effPerms, isReserved);
 156: }
```

---

## 5. API Client Terkait (`Langkah 2.5`)

### `frontend-v2/src/api/inventory.js` (Baris 1–62, Utuh)

```js
   1: import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';
   2: 
   3: // ── Kategori Inventori ─────────────────────────────────────────────
   4: // Backend: GET/POST /inv/categories  |  PUT/DELETE /inv/categories/{kode}
   5: export const getInventoryCategories  = (params = {}) => {
   6:   const q = new URLSearchParams(params).toString();
   7:   return GET(`/inv/categories${q ? '?' + q : ''}`);
   8: };
   9: export const createInventoryCategory = (body)       => POST('/inv/categories', body);
  10: export const updateInventoryCategory = (kode, body) => PUT(`/inv/categories/${kode}`, body);
  11: export const deleteInventoryCategory = (kode)       => DEL(`/inv/categories/${kode}`);
  12: 
  13: // ── Master Item ────────────────────────────────────────────────────
  14: // Backend: GET/POST /inv/items  |  PUT/DELETE /inv/items/{kode}
  15: // [FIX-11] Cache keyed per branch_id untuk mencegah stale data saat switch cabang
  16: let invItemsCacheByBranch = {};
  17: export const clearInventoryCache = () => { invItemsCacheByBranch = {}; };
  18: export const getInventoryItems = async (params = {}) => {
  19:   const q = new URLSearchParams(params).toString();
  20:   if (q) return GET(`/inv/items?${q}`); // bypass cache if searching
  21:   const branchId = localStorage.getItem('currentBranchId') || '__default__';
  22:   if (!invItemsCacheByBranch[branchId]) {
  23:     invItemsCacheByBranch[branchId] = GET('/inv/items').catch(e => { delete invItemsCacheByBranch[branchId]; throw e; });
  24:   }
  25:   return invItemsCacheByBranch[branchId];
  26: };
  27: export const createInventoryItem = (body)       => { invItemsCacheByBranch = {}; return POST('/inv/items', body); };
  28: export const updateInventoryItem = (kode, body) => { invItemsCacheByBranch = {}; return PUT(`/inv/items/${kode}`, body); };
  29: export const deleteInventoryItem = (kode)       => { invItemsCacheByBranch = {}; return DEL(`/inv/items/${kode}`); };
  30: 
  31: // ── Mutasi Barang ──────────────────────────────────────────────────
  32: // Backend MovementInput: { tgl_transaksi, jenis, location_kode, lines[], ref_dokumen, keterangan }
  33: export const getInventoryMovements   = (params = {}) => {
  34:   const q = new URLSearchParams(params).toString();
  35:   return GET(`/inv/movements${q ? '?' + q : ''}`);
  36: };
  37: export const createInventoryMovement = (body) => POST('/inv/movements', body);
  38: export const voidInventoryMovement   = (kode, body) => POST(`/inv/movements/${kode}/void`, body);
  39: export const previewMovementVoucher = (kode) => downloadFile(`/inventory/movements/${encodeURIComponent(kode)}/voucher-preview?output_format=PDF`, `mutasi_barang_${kode}_PREVIEW.pdf`);
  40: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
  41: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
  42: export const printMovementVoucher   = (kode) => postDownloadFile(`/inventory/movements/${encodeURIComponent(kode)}/voucher-print?output_format=PDF`, `mutasi_barang_${kode}.pdf`);
  43: 
  44: // ── Stock Opname ───────────────────────────────────────────────────
  45: // Backend: /inv/stocktakes (PLURAL)
  46: // StocktakeBody: { tgl_stocktake, location_kode, keterangan, lines[{inv_item_kode, qty_fisik, lot_id?}] }
  47: export const getStocktakes    = ()     => GET('/inv/stocktakes');
  48: export const createStocktake  = (body) => POST('/inv/stocktakes', body);
  49: export const finalizeStocktake = (kode) => POST(`/inv/stocktakes/${kode}/post`, {});
  50: export const voidStocktake    = (kode, body) => POST(`/inv/stocktakes/${encodeURIComponent(kode)}/void`, body);
  51: export const getStocktakeWorksheetPDF = (kode) => downloadFile(`/reports/pdf/inventory/stocktake/${encodeURIComponent(kode)}`, `SO_${kode}.pdf`);
  52: 
  53: // ── Stock Summary ──────────────────────────────────────────────────
  54: export const getStockSummary = ()     => GET('/inv/stock');
  55: export const getStockDetail  = (kode) => GET(`/inv/stock/${kode}`);
  56: 
  57: // ── Lokasi Gudang ──────────────────────────────────────────────────
  58: // Backend: GET/POST /inv/locations  |  PUT/DELETE /inv/locations/{id}
  59: export const getInventoryLocations  = ()           => GET('/inv/locations');
  60: export const createInventoryLocation = (body)      => POST('/inv/locations', body);
  61: export const updateInventoryLocation = (id, body)  => PUT(`/inv/locations/${id}`, body);
  62: export const deleteInventoryLocation = (id)        => DEL(`/inv/locations/${id}`);
```

### `frontend-v2/src/api/project.js` (Baris 1–13, Utuh)

```js
   1: import { GET, POST, PUT, DEL } from './client';
   2: 
   3: // ── Proyek / Cost Center ───────────────────────────────────────────
   4: let projectsCache = null;
   5: export const getProjects = async () => {
   6:   if (!projectsCache) {
   7:     projectsCache = GET('/cost-centers').catch(e => { projectsCache = null; throw e; });
   8:   }
   9:   return projectsCache;
  10: };
  11: export const createProject = (body)       => { projectsCache = null; return POST('/cost-centers', body); };
  12: export const updateProject = (kode, body) => { projectsCache = null; return PUT(`/cost-centers/${kode}`, body); };
  13: export const deleteProject = (kode)       => { projectsCache = null; return DEL(`/cost-centers/${kode}`); };
```

### `frontend-v2/src/api/enums.js` (Baris 1–62)

```js
   1: // [FULL FROZEN FILE]
   2: /**
   3:  * @file src/api/enums.js
   4:  * @description Sumber kebenaran tunggal untuk semua konstanta enum yang dipakai
   5:  * di seluruh frontend. Nilai-nilai ini harus 100% identik dengan yang ada di
   6:  * backend: core/enums.py dan status yang dikembalikan oleh masing-masing API.
   7:  *
   8:  * ATURAN:
   9:  * - DILARANG menulis string status (contoh: 'OUTSTANDING', 'VOID') secara
  10:  *   hardcoded di file JSX manapun.
  11:  * - Selalu import dari file ini.
  12:  * - Jika backend menambah nilai enum baru → tambahkan di sini PERTAMA,
  13:  *   sebelum dipakai di file manapun.
  14:  *
  15:  * REFERENSI BACKEND:
  16:  *   - Enum status transaksi  : core/enums.py → class TransactionStatus
  17:  *   - Status bank statement  : routes/bank_api.py (STAGING, POSTED)
  18:  *   - Field AR invoice       : routes/sales_api.py → _invoice_response_ar()
  19:  *   - Field AP invoice       : routes/purchase_api.py (inv['sisa_hutang'])
  20:  */
  21: 
  22: // ── TransactionStatus (core/enums.py) ─────────────────────────────────────────
  23: export const TX = {
  24:   OUTSTANDING:  'OUTSTANDING',
  25:   PARTIAL:      'PARTIAL',
  26:   LUNAS:        'LUNAS',
  27:   VOID:         'VOID',
  28:   POSTED:       'POSTED',
  29: };
  30: 
  31: // ── Bank Statement Status (bank_api.py) ───────────────────────────────────────
  32: export const BANK_STATUS = {
  33:   STAGING: 'STAGING',
  34:   POSTED:  'POSTED',
  35:   ALL:     'ALL',
  36: };
  37: 
  38: // ── Finance Status (Kas Kecil dll) ────────────────────────────────────────────
  39: export const FIN_STATUS = {
  40:   OPEN:   'OPEN',
  41:   CLOSED: 'CLOSED',
  42:   VOID:   'VOID',
  43: };
  44: 
  45: // ── Petty Cash Status (petty_cash.status — DDL DEFAULT 'OUTSTANDING') ─────────
  46: // Sumber kebenaran: migrations/runner.py & core/enums.py TransactionStatus
  47: export const PETTY_CASH_STATUS = {
  48:   OUTSTANDING: 'OUTSTANDING', // Status default saat kas kecil baru dibuat
  49:   PARTIAL:     'PARTIAL',     // Sudah ada pertanggungjawaban sebagian
  50:   LUNAS:       'LUNAS',       // Pertanggungjawaban penuh selesai
  51:   VOID:        'VOID',        // Dibatalkan
  52:   KONVERSI:    'KONVERSI',    // Sisa dikonversi ke Kasbon
  53: };
  54: 
  55: // ── Inventory Jenis (inv_items.jenis) ─────────────────────────────────────────
  56: // Sumber kebenaran: migrations/runner.py CHECK constraint pada kolom jenis
  57: export const INV_JENIS = {
  58:   FISIK:   'FISIK',
  59:   JASA:    'JASA',
  60:   RAKITAN: 'RAKITAN',
  61: };
```

### `frontend-v2/src/api/client.js` (Baris 5, 112–135, 240–303)

```js
   5: const BASE = '/api';
```

```js
 112: async function _apiCallInner(method, path, body = null, isRetry = false) {
 113:   const opts = {
 114:     method,
 115:     headers: { 'Content-Type': 'application/json' },
 116:     credentials: 'include',
 117:   };
 118: 
 119:   if (method === 'POST' || method === 'PUT' || method === 'PATCH') {
 120:     try {
 121:       opts.headers['Idempotency-Key'] = crypto.randomUUID();
 122:     } catch {
 123:       opts.headers['Idempotency-Key'] = Date.now().toString(36) + Math.random().toString(36).substr(2);
 124:     }
 125:   }
 126: 
 127:   if (body) opts.body = JSON.stringify(body);
 128: 
 129:   const url = path.startsWith('/inv/') ? path : BASE + path;
 130: 
 131:   const token = localStorage.getItem('gl_token');
 132:   if (token) opts.headers['Authorization'] = 'Bearer ' + token;
 133:   const deviceId = localStorage.getItem('coffeeco_device_id');
 134:   if (deviceId) opts.headers['X-Device-Id'] = deviceId;
 135: 
```

```js
 240:   if (!r.ok) {
 241:     if ((r.status === 502 || r.status === 504) && isMutation) {
 242:       console.warn(`[Transport Resolver] 502/504 Bad Gateway (parsed). Queueing ${method} ${url}`);
 243:       return await returnQueued(MutationEngine.enqueue({
 244:         method,
 245:         url,
 246:         payload: body,
 247:         headers: opts.headers,
 248:         priority: MUTATION_PRIORITY.NORMAL
 249:       }));
 250:     }
 251: 
 252:     let fallback = 'Terjadi kesalahan sistem (Error tidak diketahui)';
 253:     if (r.status === 502 || r.status === 504) fallback = 'Koneksi ke server backend gagal. Pastikan backend berjalan.';
 254:     else if (r.status === 404) fallback = 'Endpoint API tidak ditemukan (404)';
 255:     else if (r.status === 500) fallback = 'Internal Server Error (500)';
 256:     else if (r.status === 409) fallback = 'Konflik versi data. Seseorang mungkin telah mengubah data ini.';
 257:     
 258:     let errorMsg;
 259:     if (Array.isArray(d?.detail)) {
 260:       errorMsg = d.detail.map((x) => x.msg || JSON.stringify(x)).join(', ');
 261:     } else if (typeof d?.detail === 'object' && d?.detail !== null) {
 262:       errorMsg = d.detail.detail || JSON.stringify(d.detail);
 263:     } else if (typeof d?.detail === 'string') {
 264:       errorMsg = d.detail;
 265:     } else {
 266:       errorMsg = text ? text : fallback;
 267:     }
 268:     const err = new Error(errorMsg);
 269:     err.status = r.status; // attach machine-readable status without altering message text
 270:     if (typeof d?.detail === 'object' && d?.detail !== null && !Array.isArray(d.detail)) {
 271:       if (d.detail.remaining_attempts !== undefined) err.remaining_attempts = d.detail.remaining_attempts;
 272:       if (d.detail.retry_after_seconds !== undefined) err.retry_after_seconds = d.detail.retry_after_seconds;
 273:       if (d.detail.locked_until !== undefined) err.locked_until = d.detail.locked_until;
 274:     }
 275:     throw err;
 276:   }
 277: 
 278:   if (isMutation) _telemetry('OK', { method, endpoint: url, status: r.status });
 279:   return d;
 280: }
 281: 
 282: // Wrapper telemetry: SATU choke point untuk semua jalur error _apiCallInner
 283: // (network, parse, HTTP). Antrean offline tidak pernah throw → tidak ter-log.
 284: async function apiCall(method, path, body = null) {
 285:   const url = path.startsWith('/inv/') ? path : BASE + path;
 286:   try {
 287:     return await _apiCallInner(method, path, body);
 288:   } catch (err) {
 289:     _telemetry('ERR', {
 290:       method,
 291:       endpoint: url,
 292:       status: err?.status ?? null, // dead regex replaced by the attached property
 293:       msg: err?.message || 'unknown error',
 294:     });
 295:     throw err;
 296:   }
 297: }
 298: 
 299: export const GET = (path) => apiCall('GET', path);
 300: export const POST = (path, body) => apiCall('POST', path, body);
 301: export const PUT = (path, body) => apiCall('PUT', path, body);
 302: export const PATCH = (path, body) => apiCall('PATCH', path, body);
 303: export const DEL = (path) => apiCall('DELETE', path);
```
