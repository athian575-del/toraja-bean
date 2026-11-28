// [FULL FROZEN FILE]
/**
 * @file src/api/enums.js
 * @description Sumber kebenaran tunggal untuk semua konstanta enum yang dipakai
 * di seluruh frontend. Nilai-nilai ini harus 100% identik dengan yang ada di
 * backend: core/enums.py dan status yang dikembalikan oleh masing-masing API.
 *
 * ATURAN:
 * - DILARANG menulis string status (contoh: 'OUTSTANDING', 'VOID') secara
 *   hardcoded di file JSX manapun.
 * - Selalu import dari file ini.
 * - Jika backend menambah nilai enum baru → tambahkan di sini PERTAMA,
 *   sebelum dipakai di file manapun.
 *
 * REFERENSI BACKEND:
 *   - Enum status transaksi  : core/enums.py → class TransactionStatus
 *   - Status bank statement  : routes/bank_api.py (STAGING, POSTED)
 *   - Field AR invoice       : routes/sales_api.py → _invoice_response_ar()
 *   - Field AP invoice       : routes/purchase_api.py (inv['sisa_hutang'])
 */

// ── TransactionStatus (core/enums.py) ─────────────────────────────────────────
export const TX = {
  OUTSTANDING:  'OUTSTANDING',
  PARTIAL:      'PARTIAL',
  LUNAS:        'LUNAS',
  VOID:         'VOID',
  POSTED:       'POSTED',
};

// ── Nota Fisik Status (purchase_invoices.nota_fisik_status) ───────────────────
export const NOTA_FISIK_STATUS = {
  BELUM:  'BELUM',
  ADA:    'ADA',
  HILANG: 'HILANG',
};

// ── Bank Statement Status (bank_api.py) ───────────────────────────────────────
export const BANK_STATUS = {
  STAGING: 'STAGING',
  POSTED:  'POSTED',
  ALL:     'ALL',
};

// ── Finance Status (Kas Kecil dll) ────────────────────────────────────────────
export const FIN_STATUS = {
  OPEN:   'OPEN',
  CLOSED: 'CLOSED',
  VOID:   'VOID',
};

// ── Petty Cash Status (petty_cash.status — DDL DEFAULT 'OUTSTANDING') ─────────
// Sumber kebenaran: migrations/runner.py & core/enums.py TransactionStatus
export const PETTY_CASH_STATUS = {
  OUTSTANDING: 'OUTSTANDING', // Status default saat kas kecil baru dibuat
  PARTIAL:     'PARTIAL',     // Sudah ada pertanggungjawaban sebagian
  LUNAS:       'LUNAS',       // Pertanggungjawaban penuh selesai
  VOID:        'VOID',        // Dibatalkan
  KONVERSI:    'KONVERSI',    // Sisa dikonversi ke Kasbon
};

// ── Inventory Jenis (inv_items.jenis) ─────────────────────────────────────────
// Sumber kebenaran: migrations/runner.py CHECK constraint pada kolom jenis
export const INV_JENIS = {
  FISIK:   'FISIK',
  JASA:    'JASA',
  RAKITAN: 'RAKITAN',
};

// ── Payroll Status ────────────────────────────────────────────────────────────
export const PAYROLL_STATUS = {
  DRAFT: 'Draft',
  VOID: 'VOID',
};

// ── Asset Status ──────────────────────────────────────────────────────────────
export const ASSET_STATUS = {
  AKTIF: 'AKTIF',
  NON_AKTIF: 'NON_AKTIF',
  DISPOSED: 'DISPOSED',
};

export const DEP_STATUS = {
  PENDING: 'PENDING',
  POSTED: 'POSTED',
  VOID: 'VOID',
};

// ── API Response Fields — AR (routes/sales_api.py) ────────────────────────────
// Diverifikasi dari: sales_api.py baris 197-200 (_invoice_response_ar)
// dan sales_api.py baris 299 (inv['sisa_piutang'])
export const AR_FIELD = {
  KODE:           'kode',
  CUSTOMER_NAMA:  'customer_nama',
  CUSTOMER_KODE:  'customer_kode',
  TOTAL:          'total',
  SISA_PIUTANG:   'sisa_piutang',   // ← BUKAN sisa_tagihan
  STATUS:         'status',
  TANGGAL:        'tanggal',
};

// ── API Response Fields — AP (routes/purchase_api.py) ─────────────────────────
// Diverifikasi dari: purchase_api.py baris 334 (inv['sisa_hutang'])
export const AP_FIELD = {
  KODE:         'kode',
  VENDOR_NAMA:  'vendor_nama',
  VENDOR_KODE:  'vendor_kode',
  TOTAL:        'total',
  SISA_HUTANG:  'sisa_hutang',   // ← BUKAN sisa_tagihan
  STATUS:       'status',
  TANGGAL:      'tanggal',
};

// ── API Response Fields — Bank Statement (bank_api.py) ────────────────────────
export const BS_FIELD = {
  INDEX_ID:       'index_id',
  TANGGAL:        'tanggal',
  KETERANGAN:     'keterangan',
  NOMINAL:        'nominal',
  ARAH:           'arah',          // 'CR' | 'DB'
  STATUS:         'status',        // STAGING | POSTED
  COA_LAWAN:      'coa_lawan',
  CUSTOMER_KODE:  'customer_kode',
  VENDOR_KODE:    'vendor_kode',
  REF_KODE:       'ref_kode',
  NAMA_PIHAK:     'nama_pihak',
  SALDO_SETELAH:  'saldo_setelah',
  VERSION:        'version',
};
