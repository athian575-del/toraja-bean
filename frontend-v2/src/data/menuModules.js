/**
 * frontend-v2/src/data/menuModules.js
 * 
 * Complete static map from every idx_key in config/sidebar.json to either:
 * - the backend module_key that governs its pages (from routes.GL_ROUTERS), or
 * - null (always visible, e.g. Dashboard FIN-01, Panduan FIN-07).
 *
 * Caveat C1: Menu hiding is cosmetic for users with DevTools; backend write-protection
 * via require_module is the physical security boundary.
 */

export const MENU_ITEM_MODULES = {
  // Utama
  "MAIN-01": "reports", // Dashboard (owner-ratified 2026-09-17: guarded by the 'reports' module — sync with sidebar.json)

  // Perbankan
  "BNK-01": "bank", // Master Rekening Bank
  "BNK-02": "bank", // Import Mutasi Bank
  "BNK-03": "bank", // Review Staging & Posting
  "BNK-07": "bank", // Rekonsiliasi Bank
  "BNK-04": "journal_entry", // Kas Masuk (/transactions)
  "BNK-05": "journal_entry", // Kas Keluar (/transactions)
  "BNK-06": "kasbon", // Kas Kecil (/api/petty-cash)

  // Pembelian & Penjualan
  "PUR-05": "purchase", // Purchase Orders
  "PUR-02": "purchase", // Tagihan Pembelian
  "PUR-04": "purchase", // Pembayaran Hutang
  "OPS-02": "sales", // Penjualan
  "SAL-DP": "sales", // Uang Muka Pelanggan
  "SAL-04": "sales", // Kwitansi & Termin Proyek
  "SAL-05": "sales", // Penjualan Kas / POS
  "SAL-03": "sales", // Penerimaan Penjualan

  // Keuangan
  "FIN-02": "journal", // Jurnal Umum
  "FIN-03": ["journal_entry", "reports"], // Riwayat & Audit Trail
  "FIN-04": "coa_saldo_awal", // Saldo Awal & Koreksi

  // Konstruksi & RAB
  "RAB-01": "rab", // Estimasi RAB

  // Master Data
  "OPS-01": "admin", // Master Data Terpadu
  "OPS-04": "coa", // Master COA
  "OPS-05": "coa", // Saldo Awal COA
  "OPS-07": "admin", // Master Vendor
  "PAY-10": "payroll", // Master Karyawan
  "PAY-11": "payroll", // Master Tukang
  "PAY-12": "payroll", // Grup & Mandor
  "PAY-01": "payroll", // Upah Lapangan
  "PAY-02": "payroll", // Gaji Kantor
  "PAY-03": "payroll", // Gaji Mingguan
  "PAY-04": "kasbon", // Kasbon
  "PAY-13": "payroll", // Pembayaran Payroll
  "AST-01": "fixed_asset", // Daftar Aset
  "AST-02": "fixed_asset", // Kategori Aset

  // Inventori
  "INV-01": "M-146", // Master Item
  "INV-02": "M-146", // Kategori & Lokasi
  "INV-03": "M-146", // Mutasi Barang
  "INV-06": "M-146", // Retur Material Proyek
  "INV-04": "M-146", // Stock Opname
  "INV-05": "M-146", // Master Gudang & Lokasi

  // Laporan
  "REP-01": "reports", // Trial Balance
  "REP-02": "reports", // Laba Rugi
  "REP-03": "reports", // Neraca
  "REP-CF": "reports", // Arus Kas
  "REP-04": "reports", // Buku Besar
  "REP-05": "reports", // Kartu Piutang
  "REP-06": "reports", // Kartu Hutang
  "BNK-08": "reports", // Laporan Kas Kecil
  "REP-07": ["reports", "admin", "payroll"], // Rekap Pajak
  "REP-10": "reports", // Posisi DP Pelanggan
  "REP-11": "reports", // Pemantauan Kas & Penyerapan Proyek
  "REP-12": "reports", // Pengadaan & Alokasi Barang
  "REP-13": "reports", // Cockpit Laba Kas Proyek (Eksekutif)
  "REP-14": ["reports", "purchase", "rab"], // Realisasi RAB vs PO & Faktur
  "PAY-05": "payroll", // Laporan SDM - Per Grup
  "PAY-06": "payroll", // Laporan SDM - Per Proyek
  "PAY-07": "payroll", // Laporan SDM - Histori Individu
  "PAY-08": ["payroll", "kasbon"], // Laporan SDM - Outstanding Kasbon
  "PAY-09": "payroll", // Laporan SDM - Biaya TK
  "PAY-17": "payroll", // Laporan Pajak (PPh 21) Karyawan & Tukang
  "PAY-14": "payroll", // Laporan SDM - Ringkasan Beban Upah & Gaji
  "PAY-15": "payroll", // Laporan SDM - Analisis Tenaga Kerja Proyek
  "PAY-16": "payroll", // Laporan SDM - Matriks Biaya Tenaga Kerja Proyek

  // Alat Data
  "FIN-05": "admin", // Import / Export
  "FIN-06": "admin", // Struktur Database
  "SYS-01": "admin", // Backup Database
  "SYS-02": "admin", // Audit Skema DB
  "SYS-05": "admin", // Audit Skema DB

  // Pengaturan
  "FIN-08": "settings", // Pengaturan
  "TAX-01": "admin", // Dasar Pajak
  "FIN-09": "settings", // Tutup Buku & Periode
  "SYS-03": "admin", // Cabang / Lokasi
  "SYS-04": "settings", // Pengaturan Tema
  "FIN-07": null, // Panduan
};

/**
 * Checks whether user holds 'view' flag on a moduleKey (string or array of moduleKeys).
 * @param {string|string[]|null} modKey
 * @param {Object|string} effPerms
 * @param {boolean} isReserved
 * @returns {boolean}
 */
export function hasModuleView(modKey, effPerms, isReserved) {
  if (isReserved || effPerms === "*") {
    return true;
  }
  if (modKey === null) {
    return true;
  }
  if (!modKey) {
    return false;
  }
  if (!effPerms || typeof effPerms !== "object") {
    return false;
  }
  const keys = Array.isArray(modKey) ? modKey : [modKey];
  return keys.some((k) => {
    const perms = effPerms[k];
    return Array.isArray(perms) && perms.includes("view");
  });
}

/**
 * Determines if a single menu item is visible to the acting user.
 * @param {string} idxKey - The item's unique key from sidebar.json.
 * @param {Object|string} effPerms - The effective_permissions from session ('*' or object).
 * @param {boolean} isReserved - True if the user has a reserved role (owner, admin).
 * @returns {boolean}
 */
export function isItemVisible(idxKey, effPerms, isReserved) {
  if (isReserved || effPerms === "*") {
    return true;
  }
  if (!idxKey) {
    return true;
  }
  const modKey = MENU_ITEM_MODULES[idxKey];
  if (modKey === null) {
    return true;
  }
  if (!modKey) {
    // Unmapped item (should not exist in prod, covered by tests)
    return false;
  }
  return hasModuleView(modKey, effPerms, isReserved);
}

/**
 * Determines if a group has at least one visible item.
 * @param {string} groupId - The group's ID.
 * @param {Array} items - The items array in the group.
 * @param {Object|string} effPerms - The effective_permissions from session.
 * @param {boolean} isReserved - True if the user has a reserved role.
 * @returns {boolean}
 */
export function isGroupVisible(groupId, items, effPerms, isReserved) {
  if (!Array.isArray(items)) return false;
  return items.some(
    (item) => item.type === "item" && isItemVisible(item.idx_key, effPerms, isReserved)
  );
}
