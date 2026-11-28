/**
 * [FORMATTER-STANDARD] Helper format mata uang dan angka terpusat.
 * Menggunakan instance singleton Intl.NumberFormat untuk efisiensi render
 * dan mencegah lonjakan alokasi memori di seluruh React V2.
 */

const IDR_FORMATTER = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
});

const IDR_DECIMAL_FORMATTER = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});

const NUMBER_FORMATTER = new Intl.NumberFormat('id-ID');

/**
 * Format angka atau string numerik ke format mata uang Rupiah (contoh: 'Rp 1.000.000').
 * Fail-safe: jika kosong / tidak valid mengembalikan 'Rp 0'.
 * Secara otomatis mendukung angka berkoma / pecahan sen hingga 2 desimal.
 */
export const formatRupiah = (val) => {
  if (val === null || val === undefined || val === '') return 'Rp 0';
  const num = Number(val);
  if (isNaN(num)) return 'Rp 0';
  const hasDecimals = num % 1 !== 0;
  return hasDecimals ? IDR_DECIMAL_FORMATTER.format(num) : IDR_FORMATTER.format(num);
};

// Alias untuk kompatibilitas nama lokal formatRp dan formatUang
export const formatRp = formatRupiah;
export const formatUang = formatRupiah;

/**
 * Format angka dengan pemisah ribuan standar Indonesia (contoh: '1.000.000').
 * Fail-safe: jika kosong / tidak valid mengembalikan '0'.
 */
export const formatNumber = (val) => {
  if (val === null || val === undefined || val === '') return '0';
  const num = Number(val);
  if (isNaN(num)) return '0';
  return NUMBER_FORMATTER.format(num);
};

/**
 * Format angka untuk field isian teks (contoh: '1.000.000' atau '').
 * Fail-safe: jika kosong mengembalikan ''.
 */
export const formatInput = (val) => {
  if (val === null || val === undefined || val === '') return '';
  const num = Number(val);
  if (isNaN(num)) return '';
  return NUMBER_FORMATTER.format(num);
};

const SATUAN_KATA = ['', 'Satu', 'Dua', 'Tiga', 'Empat', 'Lima', 'Enam', 'Tujuh', 'Delapan', 'Sembilan', 'Sepuluh', 'Sebelas'];

/**
 * Konversi angka bulat ke kata-kata bahasa Indonesia (Terbilang).
 */
export const terbilang = (n) => {
  n = Math.floor(Math.abs(Number(n) || 0));
  if (n < 12) return SATUAN_KATA[n];
  if (n < 20) return `${terbilang(n - 10)} Belas`;
  if (n < 100) return `${terbilang(Math.floor(n / 10))} Puluh ${terbilang(n % 10)}`.trim();
  if (n < 200) return `Seratus ${terbilang(n - 100)}`.trim();
  if (n < 1000) return `${terbilang(Math.floor(n / 100))} Ratus ${terbilang(n % 100)}`.trim();
  if (n < 2000) return `Seribu ${terbilang(n - 1000)}`.trim();
  if (n < 1000000) return `${terbilang(Math.floor(n / 1000))} Ribu ${terbilang(n % 1000)}`.trim();
  if (n < 1000000000) return `${terbilang(Math.floor(n / 1000000))} Juta ${terbilang(n % 1000000)}`.trim();
  if (n < 1000000000000) return `${terbilang(Math.floor(n / 1000000000))} Miliar ${terbilang(n % 1000000000)}`.trim();
  if (n < 1000000000000000) return `${terbilang(Math.floor(n / 1000000000000))} Triliun ${terbilang(n % 1000000000000)}`.trim();
  return String(n);
};

/**
 * Format terbilang rupiah standar (contoh: "Empat Puluh Ribu Rupiah").
 */
export const terbilangRupiah = (val) => {
  const num = Math.floor(Number(val) || 0);
  if (num === 0) return 'Nol Rupiah';
  const prefix = num < 0 ? 'Minus ' : '';
  return `${prefix}${terbilang(Math.abs(num))} Rupiah`.trim();
};

/**
 * Hitung pajak berbasis basis point (bp) dalam satuan sen integer (ROUND_HALF_UP),
 * identik 1-ke-1 dengan core.money.calc_tax_bp(nominal_sen, tarif_bp).
 */
export const calcTaxBpSen = (nominalRupiah, tarifBp) => {
  const netSen = Math.floor(Math.max(0, Number(nominalRupiah) || 0) * 100 + 0.5);
  const bp = Math.max(0, Math.trunc(Number(tarifBp) || 0));
  return Math.floor((netSen * bp + 5000) / 10000);
};

/**
 * Hitung pajak berbasis basis point (bp) dalam satuan Rupiah (ketelitian sen).
 */
export const calcTaxBp = (nominalRupiah, tarifBp) => {
  return calcTaxBpSen(nominalRupiah, tarifBp) / 100;
};

