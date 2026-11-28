# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# [DEPRECATED — ERP-02 / W1-05]
# Kalkulator PPh 21 lama (pra-TER, penalti Non-NPWP hardcoded 12000 // 10000).
# Jalur aktif wajib menggunakan `payroll.domain.payroll_orchestrator.calculate_all`
# dan `payroll.domain.pph21_calculator.calculate_pph21` (PMK 168/2023 TER).

import logging
import warnings

__deprecated__ = True
_logger = logging.getLogger(__name__)
_DEPRECATION_MSG = (
    "payroll.core.tax_calculator bersifat usang (pre-TER); "
    "gunakan payroll.domain.payroll_orchestrator.calculate_all / "
    "payroll.domain.pph21_calculator.calculate_pph21."
)


def _warn_legacy_usage(func_name: str) -> None:
    msg = f"{func_name}: {_DEPRECATION_MSG}"
    warnings.warn(msg, DeprecationWarning, stacklevel=3)
    _logger.warning(msg)

def get_tax_brackets(c):
    """Baca tabel tax_brackets dari DB, urutkan berdasarkan threshold_min ASC."""
    from core import rows
    return rows(c.execute(
        "SELECT threshold_min, threshold_max, rate_bp FROM tax_brackets WHERE is_active=1 ORDER BY threshold_min ASC"
    ).fetchall())


def get_ptkp_nominal(c, status_ptkp: str) -> int:
    """Baca nominal PTKP (sen/tahun) dari DB berdasarkan kode status_ptkp. Fallback ke TK/0."""
    result = c.execute("SELECT nominal FROM tax_ptkp WHERE kode=? AND is_active=1", (status_ptkp or 'TK/0',)).fetchone()
    if result:
        return result['nominal']
    fallback = c.execute("SELECT nominal FROM tax_ptkp WHERE kode='TK/0' AND is_active=1").fetchone()
    return fallback['nominal'] if fallback else 5400000000  # Fallback keras: Rp 54.000.000/tahun (PTKP TK/0 per PMK 101/2016)


def _slice_pkp_progressive(pkp_sen: int, brackets: list) -> int:
    """
    Iris PKP (sen/tahun) ke dalam lapis-lapis tarif progresif.
    Return: total pajak setahun dalam sen.

    Aturan:
    - pkp_sen <= 0 → return 0 (tidak ada pajak)
    - threshold_max == 0 berarti lapis terakhir (tidak terbatas)
    - Lebar lapis = threshold_max - threshold_min (jika threshold_max > 0)
    - Jika threshold_max == 0, seluruh sisa PKP masuk ke lapis ini
    """
    if pkp_sen <= 0:
        _warn_legacy_usage("_slice_pkp_progressive")
        return 0
    _warn_legacy_usage("_slice_pkp_progressive")
    total_tax = 0
    sisa = pkp_sen
    for b in brackets:
        if sisa <= 0:
            break
        t_max = b['threshold_max']
        lebar = (t_max - b['threshold_min']) if t_max > 0 else sisa
        kena = min(sisa, lebar)
        total_tax += (kena * b['rate_bp']) // 10000
        sisa -= kena
    return total_tax


def calculate_tax_deductions(
    komponen: dict, flags: dict, rates: dict, base_bpjs: list, base_pph: list,
    brackets: list = None, ptkp_nominal: int = 0,
    # ── MTD True-Up params ──────────────────────────────────────────────────
    # Kumulatif bulan ini dari slip-slip LAIN pekerja yang sama (sen).
    # Default 0 → backward-compatible: pekerja 1 grup = hasil identik dgn versi lama.
    ytd_bruto_bpjs: int = 0,        # Bruto basis BPJS slip-slip sebelumnya bulan ini
    ytd_bruto_pph: int = 0,         # Bruto basis PPh21 slip-slip sebelumnya bulan ini
    ytd_bpjs_tk_jht_paid: int = 0,  # BPJS TK JHT employee sudah dipotong bulan ini
    ytd_bpjs_tk_jp_paid: int = 0,   # BPJS TK JP employee sudah dipotong bulan ini
    ytd_pph21_paid: int = 0,        # PPh21 sudah dipotong bulan ini
) -> dict:
    """
    Hitung semua potongan pajak & BPJS untuk 1 baris slip upah.

    Pendekatan MTD True-Up:
      Total kewajiban bulan ini = hitung(total_bruto_bulan_ini)
      Potongan slip ini          = max(0, total_kewajiban - sudah_dipotong_sebelumnya)

    Ini memastikan PPh21 dan BPJS dihitung berdasarkan IDENTITAS PERSONAL
    pekerja lintas semua grup/proyek, bukan per-slip secara terisolasi.
    """
    _warn_legacy_usage("calculate_tax_deductions")
    bruto_bpjs = sum(komponen.get(k, 0) for k in base_bpjs)
    bruto_pph  = sum(komponen.get(k, 0) for k in base_pph)

    # Total kumulatif bulan ini (slip ini + slip sebelumnya dari pekerja yang sama)
    total_bruto_bpjs = bruto_bpjs + ytd_bruto_bpjs
    total_bruto_pph  = bruto_pph  + ytd_bruto_pph

    pot_bpjs_kes    = 0
    pot_bpjs_kes_er = 0
    pot_bpjs_tk     = 0
    pot_bpjs_tk_er  = 0
    pot_bpjs_tk_jht = 0
    pot_bpjs_tk_jp  = 0
    pot_bpjs_tk_jht_er  = 0
    pot_bpjs_tk_jp_er   = 0
    pot_bpjs_tk_jkk_er  = 0
    pot_bpjs_tk_jkm_er  = 0
    pot_pph21 = 0

    # ── BPJS Kesehatan ──────────────────────────────────────────────────────
    if flags.get('ikut_bpjs_kes') == 1:
        bpjs_kes_cap = rates.get('BPJS_KES_CAP', 0)
        # Hitung base efektif slip ini setelah mempertimbangkan sisa kuota cap bulan ini
        if bpjs_kes_cap > 0:
            ytd_kes_used    = min(ytd_bruto_bpjs, bpjs_kes_cap)
            remaining_cap   = max(0, bpjs_kes_cap - ytd_kes_used)
            kes_base_this   = min(bruto_bpjs, remaining_cap)
        else:
            kes_base_this = bruto_bpjs
        pot_bpjs_kes    = (kes_base_this * rates.get('BPJS_KES', 0))    // 10000
        pot_bpjs_kes_er = (kes_base_this * rates.get('BPJS_KES_ER', 0)) // 10000

    # ── BPJS Ketenagakerjaan ────────────────────────────────────────────────
    if flags.get('ikut_bpjs_tk') == 1:
        jp_cap = rates.get('BPJS_TK_JP_CAP', 0)
        # JP punya batas atas; JHT tidak (sesuai regulasi)
        if jp_cap > 0:
            ytd_jp_used     = min(ytd_bruto_bpjs, jp_cap)
            jp_remaining    = max(0, jp_cap - ytd_jp_used)
            jp_base_this    = min(bruto_bpjs, jp_remaining)
        else:
            jp_base_this = bruto_bpjs

        pot_bpjs_tk_jht    = (bruto_bpjs   * rates.get('BPJS_TK_JHT',    0)) // 10000
        pot_bpjs_tk_jp     = (jp_base_this * rates.get('BPJS_TK_JP',     0)) // 10000
        pot_bpjs_tk_jht_er = (bruto_bpjs   * rates.get('BPJS_TK_JHT_ER', 0)) // 10000
        pot_bpjs_tk_jp_er  = (jp_base_this * rates.get('BPJS_TK_JP_ER',  0)) // 10000
        pot_bpjs_tk_jkk_er = (bruto_bpjs   * rates.get('BPJS_TK_JKK_ER', 0)) // 10000
        pot_bpjs_tk_jkm_er = (bruto_bpjs   * rates.get('BPJS_TK_JKM_ER', 0)) // 10000
        pot_bpjs_tk        = pot_bpjs_tk_jht + pot_bpjs_tk_jp
        pot_bpjs_tk_er     = pot_bpjs_tk_jht_er + pot_bpjs_tk_jp_er + pot_bpjs_tk_jkk_er + pot_bpjs_tk_jkm_er

    # ── PPh 21 (True-Up berdasarkan total bruto bulan ini per identitas pekerja) ──
    if total_bruto_pph > 0 and brackets:
        # 1. Biaya Jabatan: 5% dari total bruto bulan ini, max cap per bulan
        bj_rate = rates.get('BIAYA_JABATAN', 500)
        bj_cap  = rates.get('BIAYA_JABATAN_CAP', 50000000)
        biaya_jabatan = min((total_bruto_pph * bj_rate) // 10000, bj_cap)

        # 2. Total JHT+JP employee bulan ini (YTD + slip sekarang)
        total_jht_jp_month = (ytd_bpjs_tk_jht_paid + ytd_bpjs_tk_jp_paid) + pot_bpjs_tk_jht + pot_bpjs_tk_jp

        # 3. Netto sebulan = total bruto bulan ini − biaya jabatan − JHT+JP employee
        netto_sebulan = total_bruto_pph - biaya_jabatan - total_jht_jp_month

        # 4. Setahunkan, hitung PKP, iris progresif
        netto_setahun  = netto_sebulan * 12
        pkp            = netto_setahun - ptkp_nominal
        pajak_setahun  = _slice_pkp_progressive(pkp, brackets)
        total_pph21_bulan = pajak_setahun // 12

        # 5. Penalti Non-NPWP (+20%)
        if flags.get('npwp_ada') != 1:
            total_pph21_bulan = (total_pph21_bulan * 12000) // 10000

        # 6. True-Up: potong hanya selisih dari yang sudah dipotong di slip-slip sebelumnya
        pot_pph21 = max(0, total_pph21_bulan - ytd_pph21_paid)

    elif total_bruto_pph > 0:
        # Fallback jika brackets tidak tersedia (backward compat)
        base_rate   = rates.get('PPH21', 0)
        npwp_factor = rates.get('PPH21_NON_NPWP_FACTOR', 10000)
        actual_rate = base_rate if flags.get('npwp_ada') == 1 else (base_rate * npwp_factor) // 10000
        total_pph21 = (total_bruto_pph * actual_rate) // 10000
        pot_pph21   = max(0, total_pph21 - ytd_pph21_paid)

    return {
        'pot_bpjs_kes':     pot_bpjs_kes,
        'pot_bpjs_kes_er':  pot_bpjs_kes_er,
        'pot_bpjs_tk':      pot_bpjs_tk,
        'pot_bpjs_tk_er':   pot_bpjs_tk_er,
        'pot_bpjs_tk_jht':  pot_bpjs_tk_jht,
        'pot_bpjs_tk_jp':   pot_bpjs_tk_jp,
        'pot_bpjs_tk_jht_er': pot_bpjs_tk_jht_er,
        'pot_bpjs_tk_jp_er':  pot_bpjs_tk_jp_er,
        'pot_bpjs_tk_jkk_er': pot_bpjs_tk_jkk_er,
        'pot_bpjs_tk_jkm_er': pot_bpjs_tk_jkm_er,
        'pot_pph21': pot_pph21,
    }


def get_active_tax_rates(c):
    from core import rows
    active_rates = {}
    for r in rows(c.execute("SELECT kode, tarif_bp FROM tax_rates WHERE is_active=1").fetchall()):
        active_rates[r['kode']] = r['tarif_bp']
    return active_rates
