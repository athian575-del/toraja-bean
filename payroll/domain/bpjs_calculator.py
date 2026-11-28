# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
"""
payroll/domain/bpjs_calculator.py
DBV-71 Fase A — BPJS Statutory Calculator (standalone shadow engine)

Kontrak:
- Semua input dalam INTEGER SEN.
- Semua output dalam INTEGER SEN.
- kelas_risiko_jkk: '1'...'5' (dari employees/workers.kelas_risiko_jkk)
- Tarif dan cap diambil dari DB berdasarkan tanggal payroll (effective-dated).
- Loud failure jika policy tidak tersedia untuk tanggal yang diminta.

Tidak menyentuh layanan existing (gaji_service, upah_service, gaji_mingguan_service).
"""

from __future__ import annotations
from core.money import multiply_money
from core.tax_policy import resolve_statutory_rate


# ── Internal helpers ──────────────────────────────────────────────────────────

def _get_rate(c, kode: str, tanggal: str) -> int:
    """Ambil tarif_bp dari tax_rates via core.tax_policy.resolve_statutory_rate."""
    return resolve_statutory_rate(c, kode, tanggal)


def _get_cap(c, kode: str, tanggal: str) -> int:
    """Ambil cap nominal sen dari tax_rates via core.tax_policy.resolve_statutory_rate."""
    return resolve_statutory_rate(c, kode, tanggal)


def _jkk_kode(kelas: str) -> str:
    """Map kelas risiko JKK ('1'...'5') ke kode tax_rates."""
    mapping = {
        "1": "BPJS_TK_JKK_ER_1",
        "2": "BPJS_TK_JKK_ER_2",
        "3": "BPJS_TK_JKK_ER_3",
        "4": "BPJS_TK_JKK_ER_4",
        "5": "BPJS_TK_JKK_ER_5",
    }
    if kelas not in mapping:
        raise ValueError(
            f"kelas_risiko_jkk '{kelas}' tidak valid. Harus '1'...'5'."
        )
    return mapping[kelas]


# ── Public API ────────────────────────────────────────────────────────────────

# [OVERRIDE FROZEN FUNCTION: calculate_bpjs — T-04 K-07 Short-circuit bruto_bpjs_sen <= 0]
def calculate_bpjs(
    c,
    *,
    bruto_bpjs_sen: int,
    ikut_bpjs_kes: int,
    ikut_bpjs_tk: int,
    kelas_risiko_jkk: str,
    tanggal: str,
    mtd_bruto_before_sen: int = 0,
    mtd_jht_paid_before_sen: int = 0,
    mtd_jp_paid_before_sen: int = 0,
) -> dict:
    """
    Hitung BPJS employee + employer share.

    Parameters
    ----------
    c                      : DB cursor (dengan db adapter)
    bruto_bpjs_sen         : Bruto basis BPJS slip ini (INTEGER sen)
    ikut_bpjs_kes          : 1 = ikut BPJS Kesehatan
    ikut_bpjs_tk           : 1 = ikut BPJS Ketenagakerjaan
    kelas_risiko_jkk       : '1'...'5' dari master pegawai/pekerja
    tanggal                : Tanggal payroll (YYYY-MM-DD) — untuk efektif dating
    mtd_bruto_before_sen   : Akumulasi bruto BPJS slip-slip sebelumnya bulan ini
    mtd_jht_paid_before_sen: JHT employee sudah dipotong bulan ini
    mtd_jp_paid_before_sen : JP employee sudah dipotong bulan ini

    Returns
    -------
    dict dengan keys:
        pot_bpjs_kes_sen, pot_bpjs_tk_jht_sen, pot_bpjs_tk_jp_sen (employee)
        pot_bpjs_kes_er_sen, pot_bpjs_tk_jht_er_sen, pot_bpjs_tk_jp_er_sen,
        pot_bpjs_tk_jkk_er_sen, pot_bpjs_tk_jkm_er_sen (employer)
        bpjs_kes_base_sen, bpjs_tk_jp_base_sen
        jkk_risk_class (echo)
        regulation_version
    """
    result = {
        "pot_bpjs_kes_sen":       0,
        "pot_bpjs_kes_er_sen":    0,
        "pot_bpjs_tk_jht_sen":    0,
        "pot_bpjs_tk_jp_sen":     0,
        "pot_bpjs_tk_jht_er_sen": 0,
        "pot_bpjs_tk_jp_er_sen":  0,
        "pot_bpjs_tk_jkk_er_sen": 0,
        "pot_bpjs_tk_jkm_er_sen": 0,
        "bpjs_kes_base_sen":      0,
        "bpjs_tk_jp_base_sen":    0,
        "jkk_risk_class":         kelas_risiko_jkk,
        "regulation_version":     "PP44/2015+PP46/2015+DBV71",
    }

    if (bruto_bpjs_sen or 0) <= 0:
        return result

    # ── BPJS Kesehatan ────────────────────────────────────────────────────────
    if ikut_bpjs_kes == 1:
        kes_cap_sen  = _get_cap(c, "BPJS_KES_CAP", tanggal)
        kes_rate_ee  = _get_rate(c, "BPJS_KES",    tanggal)
        kes_rate_er  = _get_rate(c, "BPJS_KES_ER", tanggal)

        # Sisa kuota cap bulan ini
        used_cap  = min(mtd_bruto_before_sen, kes_cap_sen)
        remaining = max(0, kes_cap_sen - used_cap)
        kes_base  = min(bruto_bpjs_sen, remaining)

        result["bpjs_kes_base_sen"]   = kes_base
        result["pot_bpjs_kes_sen"]    = (kes_base * kes_rate_ee) // 10000
        result["pot_bpjs_kes_er_sen"] = (kes_base * kes_rate_er) // 10000

    # ── BPJS Ketenagakerjaan ──────────────────────────────────────────────────
    if ikut_bpjs_tk == 1:
        jht_rate_ee  = _get_rate(c, "BPJS_TK_JHT",    tanggal)
        jht_rate_er  = _get_rate(c, "BPJS_TK_JHT_ER", tanggal)
        jp_rate_ee   = _get_rate(c, "BPJS_TK_JP",     tanggal)
        jp_rate_er   = _get_rate(c, "BPJS_TK_JP_ER",  tanggal)
        jp_cap_sen   = _get_cap(c,  "BPJS_TK_JP_CAP", tanggal)
        jkk_rate_er  = _get_rate(c, _jkk_kode(kelas_risiko_jkk), tanggal)
        jkm_rate_er  = _get_rate(c, "BPJS_TK_JKM_ER", tanggal)

        # JHT: tidak ada cap
        result["pot_bpjs_tk_jht_sen"]    = (bruto_bpjs_sen * jht_rate_ee) // 10000
        result["pot_bpjs_tk_jht_er_sen"] = (bruto_bpjs_sen * jht_rate_er) // 10000

        # JP: ada cap, MTD true-up
        used_jp_cap = min(mtd_bruto_before_sen, jp_cap_sen)
        jp_remaining = max(0, jp_cap_sen - used_jp_cap)
        jp_base = min(bruto_bpjs_sen, jp_remaining)

        result["bpjs_tk_jp_base_sen"]   = jp_base
        result["pot_bpjs_tk_jp_sen"]    = (jp_base * jp_rate_ee) // 10000
        result["pot_bpjs_tk_jp_er_sen"] = (jp_base * jp_rate_er) // 10000

        # JKK & JKM: tidak ada cap
        result["pot_bpjs_tk_jkk_er_sen"] = (bruto_bpjs_sen * jkk_rate_er) // 10000
        result["pot_bpjs_tk_jkm_er_sen"] = (bruto_bpjs_sen * jkm_rate_er) // 10000

    return result
