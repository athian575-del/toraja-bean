# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
"""
payroll/domain/pph21_calculator.py
DBV-71 Fase A — PPh 21 Engine (PMK 168/2023, standalone shadow)

Decision matrix (V5 final):
┌──────────────────────┬──────────────────────┬──────────────────────────────────┬──────────────┐
│ jenis_pegawai        │ Source               │ Metode                           │ Refund?      │
├──────────────────────┼──────────────────────┼──────────────────────────────────┼──────────────┤
│ Tetap (EMPLOYEE)     │ Gaji Jan–Nov         │ TER_BULANAN                      │ Tidak        │
│ Tetap (EMPLOYEE)     │ Gaji masa terakhir   │ PASAL_17_REKONSILIASI            │ Ya           │
│ Tetap (EMPLOYEE)     │ Gaji Mingguan        │ DEFERRED_TO_MONTHLY              │ Tidak        │
│ Tetap (EMPLOYEE)     │ Upah                 │ TER_BULANAN                      │ Tidak        │
│ Tidak Tetap / Harian │ Gaji Bulanan         │ TER_BULANAN                      │ Tidak        │
│ Tidak Tetap / Harian │ Upah (avg ≤ 2.5jt)  │ TER_HARIAN                       │ Tidak        │
│ Tidak Tetap / Harian │ Upah (avg > 2.5jt)  │ PASAL_17_50_PERSEN_HARIAN        │ Tidak        │
└──────────────────────┴──────────────────────┴──────────────────────────────────┴──────────────┘

Kontrak:
- Semua nominal INTEGER SEN.
- jenis_pegawai: 'Tetap' | 'Tidak Tetap' | 'Harian'
- source_type: 'GAJI' | 'UPAH' | 'GAJI_MINGGUAN'
- jumlah_hari_pajak: wajib > 0 untuk TER_HARIAN dan PASAL_17_50_PERSEN_HARIAN
- masa_terakhir: bool — True jika masa pajak Desember atau pegawai resign
- Refund hanya pada Tetap + GAJI + masa_terakhir
"""

from __future__ import annotations
from decimal import Decimal
from typing import Optional


from core.tax_policy import resolve_statutory_rate, _get_statutory_tx_cache


# ── Point-in-Time Regulatory Resolver ─────────────────────────────────────────

def _get_statutory_tax_rate(c, kode: str, tanggal: str) -> int:
    """
    Mengambil parameter statutori (tarif/cap/floor) dari tax_rates berdasarkan tanggal transaksi.
    Mendelegasikan ke implementasi sentral core.tax_policy.resolve_statutory_rate.
    ZERO FALLBACK: Wajib fail loudly jika parameter tidak ditemukan di DB.
    """
    return resolve_statutory_rate(c, kode, tanggal)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_ptkp(c, status_ptkp: str) -> int:
    """Ambil nominal PTKP tahunan (sen) dari tax_ptkp."""
    cache = _get_statutory_tx_cache(c)
    cache_key = ("ptkp", status_ptkp)
    if cache is not None and cache_key in cache:
        return cache[cache_key]
    row = c.execute(
        "SELECT nominal FROM tax_ptkp WHERE kode = ? AND is_active = 1",
        (status_ptkp,),
    ).fetchone()
    if row is None:
        raise ValueError(
            f"Status PTKP '{status_ptkp}' tidak ditemukan. "
            f"Periksa seed_tax.json atau isi kolom status_ptkp pegawai."
        )
    val = row["nominal"]
    if cache is not None:
        cache[cache_key] = val
    return val


def _get_ter_rate(c, kategori: str, bruto_sen: int, tanggal: str) -> tuple[int, str]:
    """
    Ambil rate_bp dari tax_ter_rates untuk kategori dan bruto tertentu.
    Mengembalikan (rate_bp, kode_ter).
    Loud failure jika tidak ada bracket yang cocok dan aktif.
    """
    cache = _get_statutory_tx_cache(c)
    cache_key = ("ter", kategori, bruto_sen, tanggal)
    if cache is not None and cache_key in cache:
        return cache[cache_key]
    row = c.execute(
        """
        SELECT rate_bp, kode_ter FROM tax_ter_rates
        WHERE kategori_ter = ?
          AND tipe_frekuensi = 'BULANAN'
          AND min_bruto_sen <= ?
          AND (max_bruto_sen = 0 OR max_bruto_sen >= ?)
          AND berlaku_mulai <= ?
          AND berlaku_sampai >= ?
          AND is_active = 1
        ORDER BY berlaku_mulai DESC, min_bruto_sen DESC
        LIMIT 1
        """,
        (kategori, bruto_sen, bruto_sen, tanggal, tanggal),
    ).fetchone()
    if row is None:
        raise ValueError(
            f"Bracket TER '{kategori}' untuk bruto {bruto_sen} sen tidak ditemukan "
            f"pada tanggal {tanggal}."
        )
    val = (row["rate_bp"], row["kode_ter"])
    if cache is not None:
        cache[cache_key] = val
    return val


def _get_ter_harian_rate(c, avg_bruto_sehari_sen: int, tanggal: str) -> tuple[int, str]:
    """Ambil rate TER Harian berdasarkan rata-rata bruto per hari."""
    cache = _get_statutory_tx_cache(c)
    cache_key = ("ter_harian", avg_bruto_sehari_sen, tanggal)
    if cache is not None and cache_key in cache:
        return cache[cache_key]
    row = c.execute(
        """
        SELECT rate_bp, kode_ter FROM tax_ter_rates
        WHERE kategori_ter = 'HARIAN'
          AND tipe_frekuensi = 'HARIAN'
          AND min_bruto_sen <= ?
          AND (max_bruto_sen = 0 OR max_bruto_sen >= ?)
          AND berlaku_mulai <= ?
          AND berlaku_sampai >= ?
          AND is_active = 1
        ORDER BY berlaku_mulai DESC, min_bruto_sen DESC
        LIMIT 1
        """,
        (avg_bruto_sehari_sen, avg_bruto_sehari_sen, tanggal, tanggal),
    ).fetchone()
    if row is None:
        raise ValueError(
            f"Bracket TER Harian untuk avg bruto {avg_bruto_sehari_sen} sen tidak "
            f"ditemukan pada tanggal {tanggal}."
        )
    val = (row["rate_bp"], row["kode_ter"])
    if cache is not None:
        cache[cache_key] = val
    return val


def _get_brackets(c) -> list[dict]:
    """Ambil tabel bracket Pasal 17 yang aktif."""
    cache = _get_statutory_tx_cache(c)
    cache_key = ("brackets",)
    if cache is not None and cache_key in cache:
        return cache[cache_key]
    rows = c.execute(
        """
        SELECT threshold_min, threshold_max, rate_bp
        FROM tax_brackets WHERE is_active = 1
        ORDER BY threshold_min ASC
        """
    ).fetchall()
    if not rows:
        raise ValueError("Tabel tax_brackets kosong. Jalankan seed data Pasal 17.")
    val = [dict(r) for r in rows]
    if cache is not None:
        cache[cache_key] = val
    return val


def _slice_pkp_progressive(pkp_sen: int, brackets: list[dict]) -> tuple[int, list]:
    """
    Hitung pajak progresif Pasal 17.
    pkp_sen : PKP sudah di-floor ke ribuan (atas dasar Pasal 17 ayat 4).
    Mengembalikan (pajak_sen, detail_list).
    """
    total = 0
    details = []
    for b in brackets:
        lo = b["threshold_min"]
        hi = b["threshold_max"]  # 0 = unlimited
        rate = b["rate_bp"]
        if pkp_sen <= lo:
            break
        upper = pkp_sen if (hi == 0 or pkp_sen < hi) else hi
        layer = upper - lo
        tax   = (layer * rate) // 10000
        total += tax
        details.append({"layer_sen": layer, "rate_bp": rate, "tax_sen": tax})
        if hi == 0 or pkp_sen <= hi:
            break
    return total, details


def _ter_kategori(status_ptkp: str, npwp_ada: int) -> str:
    """
    Tentukan kategori TER (A/B/C) dari status PTKP.
    Ref: Lampiran A PMK 168/2023.
      Kategori A: TK/0, TK/1, K/0
      Kategori B: TK/2, TK/3, K/1, K/2, K/I/0
      Kategori C: K/3, K/I/1, K/I/2, K/I/3 dan selebihnya
    NPWP tidak ada → dikali 1.2 di luar fungsi ini, kategori tetap sama.
    """
    cat_a = {"TK/0", "TK/1", "K/0"}
    cat_b = {"TK/2", "TK/3", "K/1", "K/2", "K/I/0"}
    if status_ptkp in cat_a:
        return "A"
    if status_ptkp in cat_b:
        return "B"
    return "C"


def _floor_pkp(netto_setahun_sen: int, ptkp_sen: int, floor_sen: int) -> int:
    """
    PKP = (netto_setahun - PTKP) dibulatkan turun ke ribuan rupiah terdekat (Pasal 17 ayat 4).
    floor_sen = parameter statutori PPH21_PKP_FLOOR (contoh: 100_000 sen = Rp 1.000).
    """
    raw = max(0, netto_setahun_sen - ptkp_sen)
    return (raw // floor_sen) * floor_sen


# ── Public API ────────────────────────────────────────────────────────────────

def calculate_pph21(
    c,
    *,
    jenis_pegawai: str,
    source_type: str,
    bruto_pph_sen: int,
    status_ptkp: str,
    npwp_ada: int,
    tanggal: str,
    jumlah_hari_pajak: float = 0.0,
    masa_terakhir: bool = False,
    ytd_bruto_before_sen: int = 0,
    ytd_tax_paid_before_sen: int = 0,
    mtd_bruto_before_sen: int = 0,
    mtd_tax_paid_before_sen: int = 0,
    # Potongan statutory untuk netto (digunakan pada rekonsiliasi)
    bpjs_ee_setahun_sen: int = 0,
    masa_pajak_count: int = 12,
) -> dict:
    """
    Hitung PPh 21 sesuai PMK 168/2023.

    Parameters
    ----------
    jenis_pegawai          : 'Tetap' | 'Tidak Tetap' | 'Harian'
    source_type            : 'GAJI' | 'UPAH' | 'GAJI_MINGGUAN'
    bruto_pph_sen          : Bruto dasar PPh slip ini (INTEGER sen)
    status_ptkp            : e.g. 'TK/0', 'K/1'
    npwp_ada               : 0 atau 1
    tanggal                : Tanggal payroll (YYYY-MM-DD)
    masa_terakhir          : True = Desember atau resign
    jumlah_hari_pajak      : Wajib > 0 untuk metode harian
    ytd_bruto_before_sen   : YTD bruto sebelum slip ini (untuk rekonsiliasi)
    ytd_tax_paid_before_sen: YTD PPh yang sudah dipotong
    mtd_bruto_before_sen   : MTD bruto bulan ini sebelum slip ini
    mtd_tax_paid_before_sen: MTD PPh bulan ini sebelum slip ini
    bpjs_ee_setahun_sen    : Total BPJS employee setahun (untuk Netto Rekonsiliasi)

    Returns
    -------
    dict dengan keys:
        metode_pajak, kategori_ter, rate_kode, rate_applied_bp,
        ptkp_nominal_sen, jumlah_hari_pajak (echo),
        current_dpp_sen, bracket_details_json,
        pot_pph21_sen, pph21_refund_sen,
        regulation_version
    """

    # ── GAJI_MINGGUAN → selalu DEFERRED ──────────────────────────────────────
    if source_type == "GAJI_MINGGUAN":
        return {
            "metode_pajak":         "DEFERRED_TO_MONTHLY",
            "kategori_ter":         None,
            "rate_kode":            None,
            "rate_applied_bp":      0,
            "ptkp_nominal_sen":     0,
            "jumlah_hari_pajak":    0,
            "current_dpp_sen":      0,
            "bracket_details_json": None,
            "pot_pph21_sen":        0,
            "pph21_refund_sen":     0,
            "regulation_version":   "PMK168/2023+DBV71",
        }

    ptkp_sen  = _get_ptkp(c, status_ptkp)
    brackets  = _get_brackets(c)
    non_npwp_factor_bp = _get_statutory_tax_rate(c, "PPH21_NON_NPWP_FACTOR", tanggal)
    npwp_numerator = (non_npwp_factor_bp // 100) if npwp_ada != 1 else 100

    # Resolusi parameter statutori secara dinamis berdasarkan tanggal transaksi
    bj_rate_bp = _get_statutory_tax_rate(c, "PPH21_BIAYA_JABATAN_RATE", tanggal)
    bj_cap_monthly_sen = _get_statutory_tax_rate(c, "PPH21_BIAYA_JABATAN_CAP", tanggal)
    pkp_floor_sen = _get_statutory_tax_rate(c, "PPH21_PKP_FLOOR", tanggal)
    ter_harian_min_sen = _get_statutory_tax_rate(c, "PPH21_TER_HARIAN_MIN", tanggal)
    ter_harian_max_sen = _get_statutory_tax_rate(c, "PPH21_TER_HARIAN_MAX", tanggal)
    upah_bulanan_max_sen = _get_statutory_tax_rate(c, "PPH21_UPAH_BULANAN_MAX", tanggal)
    dpp_harian_rate_bp = _get_statutory_tax_rate(c, "PPH21_DPP_HARIAN_RATE", tanggal)

    # ── Upah (Tidak Tetap atau Harian — termasuk Worker Tetap lihat V5 §5) ──
    if source_type == "UPAH" and jenis_pegawai in ("Tidak Tetap", "Harian"):
        # jumlah_hari_pajak wajib
        if not jumlah_hari_pajak or jumlah_hari_pajak <= 0:
            raise ValueError(
                "jumlah_hari_pajak wajib diisi > 0 untuk perhitungan pajak harian "
                "(jenis_pegawai Tidak Tetap/Harian, source_type UPAH)."
            )

        total_bruto_bulan_ini = mtd_bruto_before_sen + bruto_pph_sen
        if total_bruto_bulan_ini > upah_bulanan_max_sen:
            # Ambang batas kumulatif > Rp 10.000.000 sebulan (PMK 168/2023 Pasal 14 ayat 2)
            # [OVERRIDE FROZEN FUNCTION: calculate_pph21 — Pembulatan ke bawah ribuan rupiah Pasal 17 ayat 4]
            dpp_bulanan = max(0, total_bruto_bulan_ini - (ptkp_sen // 12))
            pkp_setahun = (dpp_bulanan * 12 // pkp_floor_sen) * pkp_floor_sen
            pajak_setahun, details = _slice_pkp_progressive(pkp_setahun, brackets)
            pajak_setahun = pajak_setahun * npwp_numerator // 100
            pajak_sebulan = pajak_setahun // 12
            selisih = max(0, pajak_sebulan - mtd_tax_paid_before_sen)
            return {
                "metode_pajak":         "PASAL_17_REKONSILIASI",
                "kategori_ter":         None,
                "rate_kode":            None,
                "rate_applied_bp":      0,
                "ptkp_nominal_sen":     ptkp_sen,
                "jumlah_hari_pajak":    jumlah_hari_pajak,
                "current_dpp_sen":      dpp_bulanan,
                "bracket_details_json": str(details),
                "pot_pph21_sen":        selisih,
                "pph21_refund_sen":     0,
                "regulation_version":   "PMK168/2023+DBV71",
            }

        hari_pajak_dec = Decimal(str(jumlah_hari_pajak))
        avg_sehari = int(Decimal(bruto_pph_sen) // hari_pajak_dec)

        if avg_sehari > ter_harian_max_sen:
            # Pasal 17 × DPP harian (dinamis via PPH21_DPP_HARIAN_RATE), diagregasi per hari
            dpp_harian = avg_sehari * dpp_harian_rate_bp // 10000
            pajak_harian_sen, details = _slice_pkp_progressive(dpp_harian, brackets)
            pot = int(Decimal(pajak_harian_sen) * hari_pajak_dec) * npwp_numerator // 100
            return {
                "metode_pajak":         "PASAL_17_50_PERSEN_HARIAN",
                "kategori_ter":         None,
                "rate_kode":            None,
                "rate_applied_bp":      0,
                "ptkp_nominal_sen":     0,
                "jumlah_hari_pajak":    float(hari_pajak_dec),
                "current_dpp_sen":      int(Decimal(dpp_harian) * hari_pajak_dec),
                "bracket_details_json": str(details),
                "pot_pph21_sen":        pot,
                "pph21_refund_sen":     0,
                "regulation_version":   "PMK168/2023+DBV71",
            }
        else:
            # TER Harian — bracket berdasarkan avg bruto sehari
            rate_bp, kode_ter = _get_ter_harian_rate(c, avg_sehari, tanggal)
            pot = (bruto_pph_sen * rate_bp // 10000) * npwp_numerator // 100
            return {
                "metode_pajak":         "TER_HARIAN",
                "kategori_ter":         "HARIAN",
                "rate_kode":            kode_ter,
                "rate_applied_bp":      rate_bp,
                "ptkp_nominal_sen":     0,
                "jumlah_hari_pajak":    float(hari_pajak_dec),
                "current_dpp_sen":      bruto_pph_sen,
                "bracket_details_json": None,
                "pot_pph21_sen":        pot,
                "pph21_refund_sen":     0,
                "regulation_version":   "PMK168/2023+DBV71",
            }

    # ── Gaji (semua jenis) + Upah Worker Tetap → TER Bulanan ─────────────────
    # (source_type == 'GAJI' atau source_type == 'UPAH' dengan jenis Tetap)

    # Masa terakhir Pegawai Tetap → Pasal 17 Rekonsiliasi
    if masa_terakhir and jenis_pegawai == "Tetap" and source_type == "GAJI":
        bruto_setahun = ytd_bruto_before_sen + bruto_pph_sen
        active_months = max(1, min(12, int(masa_pajak_count or 12)))
        bj_cap        = bj_cap_monthly_sen * active_months  # cap prorata bulan bekerja
        bj            = min(bruto_setahun * bj_rate_bp // 10000, bj_cap)
        netto_setahun = bruto_setahun - bj - bpjs_ee_setahun_sen
        pkp           = _floor_pkp(netto_setahun, ptkp_sen, pkp_floor_sen)
        pajak_setahun, details = _slice_pkp_progressive(pkp, brackets)
        pajak_setahun = pajak_setahun * npwp_numerator // 100

        ytd_paid = ytd_tax_paid_before_sen
        selisih  = pajak_setahun - ytd_paid

        if selisih > 0:
            return {
                "metode_pajak":         "PASAL_17_REKONSILIASI",
                "kategori_ter":         None,
                "rate_kode":            None,
                "rate_applied_bp":      0,
                "ptkp_nominal_sen":     ptkp_sen,
                "jumlah_hari_pajak":    0,
                "current_dpp_sen":      pkp,
                "bracket_details_json": str(details),
                "pot_pph21_sen":        selisih,
                "pph21_refund_sen":     0,
                "regulation_version":   "PMK168/2023+DBV71",
            }
        elif selisih < 0:
            return {
                "metode_pajak":         "PASAL_17_REKONSILIASI",
                "kategori_ter":         None,
                "rate_kode":            None,
                "rate_applied_bp":      0,
                "ptkp_nominal_sen":     ptkp_sen,
                "jumlah_hari_pajak":    0,
                "current_dpp_sen":      pkp,
                "bracket_details_json": str(details),
                "pot_pph21_sen":        0,
                "pph21_refund_sen":     abs(selisih),
                "regulation_version":   "PMK168/2023+DBV71",
            }
        else:
            return {
                "metode_pajak":         "PASAL_17_REKONSILIASI",
                "kategori_ter":         None,
                "rate_kode":            None,
                "rate_applied_bp":      0,
                "ptkp_nominal_sen":     ptkp_sen,
                "jumlah_hari_pajak":    0,
                "current_dpp_sen":      pkp,
                "bracket_details_json": str(details),
                "pot_pph21_sen":        0,
                "pph21_refund_sen":     0,
                "regulation_version":   "PMK168/2023+DBV71",
            }

    # ── Default: TER Bulanan (Jan–Nov Tetap, semua masa Tidak Tetap, Upah Tetap)
    kategori      = _ter_kategori(status_ptkp, npwp_ada)
    bruto_bulanan = mtd_bruto_before_sen + bruto_pph_sen
    rate_bp, kode_ter = _get_ter_rate(c, kategori, bruto_bulanan, tanggal)
    pajak_bulanan = (bruto_bulanan * rate_bp // 10000) * npwp_numerator // 100
    selisih = pajak_bulanan - mtd_tax_paid_before_sen
    pot = max(0, selisih)
    refund = max(0, -selisih)

    return {
        "metode_pajak":         "TER_BULANAN",
        "kategori_ter":         kategori,
        "rate_kode":            kode_ter,
        "rate_applied_bp":      rate_bp,
        "ptkp_nominal_sen":     ptkp_sen,
        "jumlah_hari_pajak":    0,
        "current_dpp_sen":      bruto_bulanan,
        "bracket_details_json": None,
        "pot_pph21_sen":        pot,
        "pph21_refund_sen":     refund,
        "regulation_version":   "PMK168/2023+DBV71",
    }
