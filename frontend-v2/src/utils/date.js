/**
 * [TIMEZONE-STANDARD] Helper tanggal terpusat.
 * Prinsip: "Store in UTC, Display in Local, Transact in Business Date."
 * Fungsi di sini SELALU memakai jam LOKAL browser (getFullYear/getMonth/getDate),
 * BUKAN toISOString() yang memaksa konversi UTC (penyebab bug Midnight Slip:
 * tanggal mundur 1 hari saat jam 00:00–06:59 WIB).
 * DILARANG memanggil .toISOString().slice(0, 10) di seluruh frontend.
 */

/**
 * Tanggal kalender lokal hari ini, format YYYY-MM-DD (tanggal bisnis).
 */
export const getLocalDateStr = (d = new Date()) => {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
};

/**
 * Periode bulan lokal saat ini, format YYYY-MM.
 */
export const getLocalMonthStr = (d = new Date()) => {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  return `${year}-${month}`;
};

/**
 * Tanggal awal bulan lokal, format YYYY-MM-DD.
 */
export const getLocalMonthStartStr = (d = new Date()) => {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  return `${year}-${month}-01`;
};

/**
 * Format string tanggal ISO (YYYY-MM-DD atau ISO UTC string) atau objek Date
 * ke format tampilan ramah pengguna (default: DD/MM/YYYY).
 * Mencegah bug Midnight Slip (timezone offset) dan mendukung periode YYYY-MM.
 * Fail-safe: jika dateStr kosong mengembalikan '-', jika tidak cocok pola ISO mengembalikan string aslinya.
 */
export const formatDate = (dateStr, format = 'DD/MM/YYYY') => {
  if (!dateStr) return '-';
  if (dateStr instanceof Date) {
    if (isNaN(dateStr.getTime())) return '-';
    dateStr = getLocalDateStr(dateStr);
  }
  const str = String(dateStr).trim();
  // Tangani format periode bulanan YYYY-MM
  if (/^\d{4}-\d{2}$/.test(str)) {
    try {
      const [y, m] = str.split('-');
      const dt = new Date(Number(y), Number(m) - 1, 1);
      return dt.toLocaleDateString('id-ID', { month: 'long', year: 'numeric' });
    } catch {
      return str;
    }
  }
  const cleanStr = str.slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(cleanStr)) return cleanStr;
  const [y, m, d] = cleanStr.split('-');
  if (format === 'DD/MM/YYYY') return `${d}/${m}/${y}`;
  return cleanStr;
};

