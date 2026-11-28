# Lampiran 01 — Kode Akhir Verbatim 6 Berkas Modifikasi (Sub-Wave UI-1A)

Berkas ini memuat kutipan kode akhir aktual tanpa pemotongan (`...`) pada rentang baris yang berubah beserta nomor baris eksak untuk seluruh 6 berkas yang dimodifikasi dalam ruang lingkup.

---

## 1. `frontend-v2/src/api/inventory.js` (Baris 55–75)

```js
  55: export const getStockDetail  = (kode) => GET(`/inv/stock/${kode}`);
  56: 
  57: // ── Lokasi Gudang ──────────────────────────────────────────────────
  58: // Backend: GET/POST /inv/locations  |  PUT/DELETE /inv/locations/{id}
  59: export const getInventoryLocations  = ()           => GET('/inv/locations');
  60: export const createInventoryLocation = (body)      => POST('/inv/locations', body);
  61: export const updateInventoryLocation = (id, body)  => PUT(`/inv/locations/${id}`, body);
  62: export const deleteInventoryLocation = (id)        => DEL(`/inv/locations/${id}`);
  63: 
  64: // ── Retur Material Proyek (WS-7) ───────────────────────────────────
  65: // Backend: GET/POST /api/inventory/project-returns  |  GET /api/inventory/project-returns/{mv_kode}  |  POST .../void
  66: export const getProjectMaterialReturns = (params = {}) => {
  67:   const q = new URLSearchParams(params).toString();
  68:   return GET(`/inventory/project-returns${q ? '?' + q : ''}`);
  69: };
  70: export const getProjectMaterialReturn = (mvKode) =>
  71:   GET(`/inventory/project-returns/${encodeURIComponent(mvKode)}`);
  72: export const createProjectMaterialReturn = (body) =>
  73:   POST('/inventory/project-returns', body);
  74: export const voidProjectMaterialReturn = (mvKode, body) =>
  75:   POST(`/inventory/project-returns/${encodeURIComponent(mvKode)}/void`, body);
```

---

## 2. `frontend-v2/src/pages/InventoryMovementsPage.jsx` (Baris 1–16 & 225–251)

```jsx
   1: import { getLocalDateStr, formatDate } from '../utils/date';
   2: import { CurrencyInput } from '../components/ui';
   3: // [FULL FROZEN FILE]
   4: // [AI CONTEXT] ACTIVE DATABASE TABLES:
   5: // Master Reference: inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, keterangan, location_kode, link_01)
   6: // Transaction Lines: inv_movement_lines (inv_item_kode, qty, harga_satuan, no_lot, expired_date, keterangan)
   7: import { useState, useEffect, useCallback } from 'react';
   8: import { Link } from 'react-router-dom';
   9: import { Card, DataTable, Button, Modal, SearchableSelect } from '../components/ui';
  10: import { useToast } from '../context/ToastContext';
  11: import { getInventoryMovements, createInventoryMovement, getInventoryItems, getInventoryLocations, voidInventoryMovement, previewMovementVoucher, printMovementVoucher } from '../api/inventory';
  12: import { getProjects } from '../api/project';
  13: import { useUnsaved } from '../context/UnsavedContext';
  14: import { TX, INV_JENIS } from '../api/enums';
  15: 
  16: /* ==============================================================================
```

```jsx
 225:     },
 226:     {
 227:       key: '_actions', label: '', width: '150px',
 228:       render: (_, row) => {
 229:         const isProjectReturn = Boolean(row.ref_dokumen && String(row.ref_dokumen).startsWith('RETURN-'));
 230:         return (
 231:           <div className="flex gap-1 justify-end">
 232:             <Button size="sm" variant="ghost" onClick={() => { setPrintData(row); setPrintOpen(true); }} className="text-[var(--color-blue-dark)] hover:bg-[var(--color-blue-light)]">📄 Cetak</Button>
 233:             {isProjectReturn ? (
 234:               <Link
 235:                 to="/inventory/project-returns"
 236:                 className="inline-flex items-center px-2 py-1 rounded text-xs font-medium text-[var(--color-primary)] hover:bg-[var(--color-primary-light)]"
 237:               >
 238:                 ↩ Retur Proyek
 239:               </Link>
 240:             ) : (
 241:               row.status === TX.POSTED && (
 242:                 <Button size="sm" variant="ghost" onClick={() => openVoidModal(row)} loading={voiding === row.kode}
 243:                   className="text-[var(--color-red)] hover:bg-[var(--color-red-light)] hover:text-[var(--color-red-dark)]">Batalkan</Button>
 244:               )
 245:             )}
 246:           </div>
 247:         );
 248:       },
 249:     },
 250:   ];
 251: 
```

---

## 3. `frontend-v2/src/App.jsx` (Baris 25–31 & 210–216)

```jsx
  25: import InventoryItemsPage from './pages/InventoryItemsPage';
  26: import InventoryCategoriesPage from './pages/InventoryCategoriesPage';
  27: import InventoryLocationsPage from './pages/InventoryLocationsPage';
  28: import InventoryMovementsPage from './pages/InventoryMovementsPage';
  29: import InventoryProjectReturnsPage from './pages/InventoryProjectReturnsPage';
  30: import InventoryStocktakePage from './pages/InventoryStocktakePage';
  31: import RabPage from './pages/RabPage';
```

```jsx
 210:           <Route path="inventory/items" element={<RequireModuleRoute moduleKey="M-146"><InventoryItemsPage /></RequireModuleRoute>} />
 211:           <Route path="inventory/categories" element={<RequireModuleRoute moduleKey="M-146"><InventoryCategoriesPage /></RequireModuleRoute>} />
 212:           <Route path="inventory/locations" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryLocationsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 213:           <Route path="inventory/movements" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryMovementsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 214:           <Route path="inventory/project-returns" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryProjectReturnsPage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 215:           <Route path="inventory/stocktake" element={<RequireModuleRoute moduleKey="M-146"><InventoryReadOnlyWrapper><InventoryStocktakePage /></InventoryReadOnlyWrapper></RequireModuleRoute>} />
 216:           <Route path="rab" element={<RequireModuleRoute moduleKey="rab"><RabPage /></RequireModuleRoute>} />
```

---

## 4. `frontend-v2/src/layouts/Sidebar.jsx` (Baris 123–132 & 264–274)

```jsx
 123: const TRANSAKSI_CLUSTERS = [
 124:   { id: 't-kas', label: 'Kas & Perbankan', keys: ['BNK-04', 'BNK-05', 'BNK-06', 'BNK-02', 'BNK-03', 'BNK-07'] },
 125:   { id: 't-pur', label: 'Pembelian & Hutang (AP)', keys: ['PUR-05', 'PUR-02', 'PUR-04'] },
 126:   { id: 't-sal', label: 'Penjualan & Piutang (AR)', keys: ['OPS-02', 'SAL-DP', 'SAL-04', 'SAL-03', 'SAL-05'] },
 127:   { id: 't-rab', label: 'Konstruksi & Proyek', keys: ['RAB-01'] },
 128:   { id: 't-pay', label: 'SDM & Penggajian', keys: ['PAY-01', 'PAY-03', 'PAY-02', 'PAY-04', 'PAY-13'] },
 129:   { id: 't-inv', label: 'Gudang & Inventori', keys: ['INV-03', 'INV-06', 'INV-04'] },
 130:   { id: 't-gl', label: 'Buku Besar & Akuntansi', keys: ['FIN-02', 'FIN-04', 'FIN-03'] },
 131: ];
```

```jsx
 264:         // Node Identity Constraint
 265:         if (!isGlobalNode && (item.idx_key === 'FIN-05' || item.idx_key === 'SYS-03')) return null;
 266: 
 267:         // Inventory Mode (inv_enabled = 0): Sembunyikan operasional gudang, pertahankan Katalog (INV-01 & INV-02)
 268:         if (!invEnabled && (item.idx_key === 'INV-03' || item.idx_key === 'INV-06' || item.idx_key === 'INV-04' || item.idx_key === 'INV-05')) return null;
 269: 
 270:         // Role-Template Permission Filter
 271:         if (item.idx_key && !isItemVisible(item.idx_key, user?.effective_permissions, isReserved)) return null;
 272: 
 273:         return item;
 274:       }));
```

---

## 5. `frontend-v2/src/data/sidebar.json` (Baris 431–474)

```json
 431:         {
 432:           "type": "item",
 433:           "idx_key": "INV-03",
 434:           "label": "Mutasi Barang",
 435:           "icon": "🔄",
 436:           "nav_id": "nav-inventory-movements",
 437:           "action": {
 438:             "type": "go",
 439:             "args": [
 440:               "inventory",
 441:               "movements"
 442:             ]
 443:           }
 444:         },
 445:         {
 446:           "type": "item",
 447:           "idx_key": "INV-06",
 448:           "label": "Retur Material Proyek",
 449:           "icon": "↩️",
 450:           "nav_id": "nav-inventory-project-returns",
 451:           "action": {
 452:             "type": "go",
 453:             "args": [
 454:               "inventory",
 455:               "project-returns"
 456:             ]
 457:           }
 458:         },
 459:         {
 460:           "type": "item",
 461:           "idx_key": "INV-04",
 462:           "label": "Stock Opname",
 463:           "icon": "📋",
 464:           "nav_id": "nav-inventory-stocktake",
 465:           "action": {
 466:             "type": "go",
 467:             "args": [
 468:               "inventory",
 469:               "stocktake"
 470:             ]
 471:           }
 472:         }
 473:       ]
 474:     },
```

---

## 6. `frontend-v2/src/data/menuModules.js` (Baris 59–67)

```js
  59:   // Inventori
  60:   "INV-01": "M-146", // Master Item
  61:   "INV-02": "M-146", // Kategori & Lokasi
  62:   "INV-03": "M-146", // Mutasi Barang
  63:   "INV-06": "M-146", // Retur Material Proyek
  64:   "INV-04": "M-146", // Stock Opname
  65:   "INV-05": "M-146", // Master Gudang & Lokasi
  66: 
  67:   // Laporan
```
