"""Authoritative tax-rate domain rules shared by API and invoice modules.

The UI is deliberately not trusted to decide whether a code is a payroll
parameter, a commercial tax, or which unit ``tarif_bp`` represents.
"""

from __future__ import annotations

from datetime import date
import re
from typing import Mapping
from fastapi import HTTPException
from core.db_adapter import row
from core.settings import get_setting, assert_pkp_effective_for_date, assert_tax_liability_coa


BPJS_RATE_CODES = frozenset({
    "BPJS_KES",
    "BPJS_KES_ER",
    "BPJS_TK_JHT",
    "BPJS_TK_JHT_ER",
    "BPJS_TK_JP",
    "BPJS_TK_JP_ER",
    "BPJS_TK_JKK_ER_1",
    "BPJS_TK_JKK_ER_2",
    "BPJS_TK_JKK_ER_3",
    "BPJS_TK_JKK_ER_4",
    "BPJS_TK_JKK_ER_5",
    "BPJS_TK_JKM_ER",
})
BPJS_AMOUNT_CODES = frozenset({"BPJS_KES_CAP", "BPJS_TK_JP_CAP"})
BPJS_CODES = BPJS_RATE_CODES | BPJS_AMOUNT_CODES

# Kept visible for legacy-database diagnosis, but never offered to AP/AR.
PAYROLL_LEGACY_CODES = frozenset({"PPH21"})
PPH21_STATUTORY_CODES = frozenset({
    "PPH21_BIAYA_JABATAN_RATE",
    "PPH21_BIAYA_JABATAN_CAP",
    "PPH21_PKP_FLOOR",
    "PPH21_TER_HARIAN_MIN",
    "PPH21_TER_HARIAN_MAX",
    "PPH21_UPAH_BULANAN_MAX",
    "PPH21_DPP_HARIAN_RATE",
    "PPH21_NON_NPWP_FACTOR",
})
COMMERCIAL_STATUTORY_CODES = frozenset({
    "PPH_FINAL_UMKM",
    "PPH_UMKM_PRIBADI_THRESHOLD",
    "PPH_UMKM_PLAFON_OMZET",
})
ALL_STATUTORY_CODES = PPH21_STATUTORY_CODES | BPJS_CODES | COMMERCIAL_STATUTORY_CODES
SYSTEM_MANAGED_CODES = BPJS_CODES | PAYROLL_LEGACY_CODES | PPH21_STATUTORY_CODES | COMMERCIAL_STATUTORY_CODES

PPH21_AMOUNT_CODES = frozenset({
    "PPH21_BIAYA_JABATAN_CAP",
    "PPH21_PKP_FLOOR",
    "PPH21_TER_HARIAN_MIN",
    "PPH21_TER_HARIAN_MAX",
    "PPH21_UPAH_BULANAN_MAX",
})
STATUTORY_AMOUNT_CODES = BPJS_AMOUNT_CODES | PPH21_AMOUNT_CODES | frozenset({
    "PPH_UMKM_PRIBADI_THRESHOLD",
    "PPH_UMKM_PLAFON_OMZET",
})

_CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9_-]{1,49}$")


def normalize_tax_code(value: str) -> str:
    return (value or "").strip().upper()


def get_statutory_base_code(kode: str) -> str:
    """Mengembalikan base statutory code jika kode memiliki suffix versi (misal: PPH21_BIAYA_JABATAN_CAP_2027 -> PPH21_BIAYA_JABATAN_CAP)."""
    norm = normalize_tax_code(kode)
    if norm in ALL_STATUTORY_CODES:
        return norm
    for base in sorted(ALL_STATUTORY_CODES, key=len, reverse=True):
        if norm.startswith(base + "_") or norm.startswith(base + "-"):
            return base
    return norm


def is_statutory_code(kode: str) -> bool:
    norm = normalize_tax_code(kode)
    return norm in ALL_STATUTORY_CODES or get_statutory_base_code(norm) in ALL_STATUTORY_CODES


def _get_statutory_tx_cache(c) -> dict | None:
    if c is None:
        return None
    tx_ver = getattr(getattr(c, "_conn", None), "total_changes", 0)
    cache = getattr(c, "_statutory_tx_cache", None)
    if not isinstance(cache, dict) or cache.get("_tx_ver") != tx_ver:
        cache = {"_tx_ver": tx_ver}
        try:
            setattr(c, "_statutory_tx_cache", cache)
        except Exception:
            return None
    return cache


def resolve_statutory_rate(c, kode: str, tanggal: str | None = None) -> int:
    """
    Mengambil parameter statutori (tarif/cap/floor) dari tax_rates berdasarkan tanggal transaksi.
    Mencocokkan (kode = :base OR link_01 = :base) secara deterministik.
    ZERO FALLBACK: Wajib fail loudly jika parameter tidak ditemukan di DB.
    """
    from core.time_helper import get_current_date_str
    base = get_statutory_base_code(kode)
    clean_date = str(tanggal).strip()[:10] if (tanggal and str(tanggal).strip()) else get_current_date_str()
    cache = _get_statutory_tx_cache(c)
    cache_key = ("rate", base, clean_date)
    if cache is not None and cache_key in cache:
        return cache[cache_key]
    row = c.execute(
        """
        SELECT tarif_bp FROM tax_rates
        WHERE (kode = ? OR link_01 = ?)
          AND berlaku_mulai <= ?
          AND is_active = 1
        ORDER BY berlaku_mulai DESC, id DESC
        LIMIT 1
        """,
        (base, base, clean_date),
    ).fetchone()
    if row is None:
        raise ValueError(
            f"Parameter statutori pajak '{kode}' (base: '{base}') tidak ditemukan untuk tanggal transaksi {clean_date}. "
            f"Wajib didaftarkan pada Dasar Pajak (tax_rates) dan seed_tax.json."
        )
    val = row["tarif_bp"]
    if cache is not None:
        cache[cache_key] = val
    return val


def value_kind_for_code(kode: str) -> str:
    base = get_statutory_base_code(kode)
    if base in STATUTORY_AMOUNT_CODES:
        return "AMOUNT_SEN"
    if base == "PPH21_NON_NPWP_FACTOR":
        return "MULTIPLIER_10000"
    return "RATE_BP"


def domain_for_rate(jenis: str, kode: str) -> str:
    jenis = (jenis or "").strip().upper()
    base = get_statutory_base_code(kode)
    return "PAYROLL" if jenis == "BPJS" or base in PAYROLL_LEGACY_CODES or base in PPH21_STATUTORY_CODES else "COMMERCIAL"


def is_commercial_rate(rate: Mapping) -> bool:
    kode = str(rate.get("kode") or "")
    if is_statutory_code(kode):
        return False
    return domain_for_rate(str(rate.get("jenis") or ""), kode) == "COMMERCIAL"


def classify_commercial_tax_nature(jenis: str) -> str:
    """Klasifikasi eksplisit jenis pajak komersial menjadi PPN, PB1, atau PPH (fail-closed)."""
    j = str(jenis or "").strip().upper()
    if j in {"PPN", "PB1", "PPH"}:
        return j
    raise ValueError(f"Jenis pajak komersial '{j}' tidak didukung untuk faktur.")


def coa_policy_for_rate(jenis: str, kode: str) -> str:
    base = get_statutory_base_code(kode)
    jenis_upper = (jenis or "").strip().upper()
    if domain_for_rate(jenis, kode) == "PAYROLL" or base in COMMERCIAL_STATUTORY_CODES or jenis_upper == "PPN":
        return "NONE"
    if jenis_upper == "PB1":
        return "SALES_LIABILITY_REQUIRED_FOR_AR"
    return "PURCHASE_LIABILITY_REQUIRED_FOR_AP"


def enrich_tax_rate(rate: Mapping) -> dict:
    result = dict(rate)
    kode = normalize_tax_code(str(result.get("kode") or ""))
    jenis = str(result.get("jenis") or "").strip().upper()
    result["kode"] = kode
    result["jenis"] = jenis
    result["domain"] = domain_for_rate(jenis, kode)
    result["value_kind"] = value_kind_for_code(kode)
    result["coa_policy"] = coa_policy_for_rate(jenis, kode)
    base = get_statutory_base_code(kode)
    result["is_system"] = kode in SYSTEM_MANAGED_CODES
    result["is_statutory"] = is_statutory_code(kode)
    result["is_base_seed"] = kode in SYSTEM_MANAGED_CODES and kode == base and not result.get("link_01")
    issues = []
    has_coa = bool(result.get("coa_kode") or result.get("default_coa_kode"))
    if result["coa_policy"] == "PURCHASE_LIABILITY_REQUIRED_FOR_AP" and not has_coa:
        issues.append("Belum tersedia untuk pembelian: COA utang pemotongan belum diisi")
    elif result["coa_policy"] == "SALES_LIABILITY_REQUIRED_FOR_AR" and not has_coa:
        issues.append("Belum tersedia untuk penjualan (AR/POS): COA utang pajak daerah (PB1) belum diisi")
    result["validation_issues"] = issues
    base_commercial = result["domain"] == "COMMERCIAL" and not result["is_statutory"]
    purchase_ok = not issues if result["coa_policy"] == "PURCHASE_LIABILITY_REQUIRED_FOR_AP" else True
    sales_ok = not issues if result["coa_policy"] == "SALES_LIABILITY_REQUIRED_FOR_AR" else True
    result["is_ready_purchase"] = base_commercial and purchase_ok
    result["is_ready_sales"] = base_commercial and sales_ok
    return result


def get_tax_reference_count(c, kode: str) -> int:
    """Hitung referensi transaksi AKTIF (faktur AP/AR dan slip Payroll posted).
    Faktur VOID dan slip payroll Void dikecualikan dari penguncian audit."""
    from core.utils import _scalar
    normalized_code = normalize_tax_code(kode)
    purchase_refs = _scalar(
        c,
        """SELECT COUNT(*) FROM purchase_invoice_line_taxes plt
           JOIN purchase_invoices pi ON pi.kode = plt.invoice_kode
           WHERE plt.tax_rate_kode = ? AND pi.status <> 'VOID' AND pi.is_active = 1""",
        (normalized_code,),
    ) or 0
    sales_refs = _scalar(
        c,
        """SELECT COUNT(*) FROM sales_invoice_line_taxes silt
           JOIN sales_invoices si ON si.kode = silt.invoice_kode
           WHERE silt.tax_rate_kode = ? AND si.status <> 'VOID' AND si.is_active = 1""",
        (normalized_code,),
    ) or 0

    payroll_refs = 0
    base = get_statutory_base_code(normalized_code)
    if base in (PPH21_STATUTORY_CODES | BPJS_CODES):
        rate_row = c.execute("SELECT berlaku_mulai FROM tax_rates WHERE kode = ?", (normalized_code,)).fetchone()
        if rate_row:
            eff_date = rate_row["berlaku_mulai"]
            next_version = c.execute(
                """SELECT berlaku_mulai FROM tax_rates
                   WHERE (kode = ? OR link_01 = ?) AND berlaku_mulai > ? AND is_active = 1
                   ORDER BY berlaku_mulai ASC LIMIT 1""",
                (base, base, eff_date)
            ).fetchone()
            cutoff_date = next_version["berlaku_mulai"] if next_version else "9999-12-31"

            gaji_h = _scalar(
                c,
                """SELECT COUNT(*) FROM gaji_header
                   WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') AND tanggal >= ? AND tanggal < ?""",
                (eff_date, cutoff_date),
            ) or 0
            gaji_m = _scalar(
                c,
                """SELECT COUNT(*) FROM gaji_mingguan_header
                   WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') AND tanggal >= ? AND tanggal < ?""",
                (eff_date, cutoff_date),
            ) or 0
            upah_h = _scalar(
                c,
                """SELECT COUNT(*) FROM upah_header
                   WHERE UPPER(status) NOT IN ('VOID', 'DRAFT') AND tanggal >= ? AND tanggal < ?""",
                (eff_date, cutoff_date),
            ) or 0
            payroll_refs = int(gaji_h) + int(gaji_m) + int(upah_h)

    return int(purchase_refs) + int(sales_refs) + int(payroll_refs)


def validate_tax_definition(
    *, kode: str, jenis: str, tarif_bp: int, coa_kode: str | None, berlaku_mulai: str
) -> tuple[str, str, str | None]:
    """Validate one current master definition without guessing accounting intent."""
    normalized_code = normalize_tax_code(kode)
    normalized_jenis = (jenis or "").strip().upper()
    normalized_coa = (coa_kode or "").strip() or None

    if not _CODE_RE.fullmatch(normalized_code):
        raise ValueError("Kode hanya boleh berisi huruf kapital, angka, '-' atau '_' (maksimal 50 karakter).")
    if normalized_jenis not in {"PPN", "PPH", "BPJS", "PB1"}:
        raise ValueError("Jenis tarif harus PPN, PPH, BPJS, atau PB1 karena hanya domain tersebut yang didukung engine.")
    try:
        parsed_date = date.fromisoformat(berlaku_mulai)
    except (TypeError, ValueError):
        raise ValueError("Berlaku mulai wajib berupa tanggal ISO YYYY-MM-DD.") from None
    if parsed_date.isoformat() != berlaku_mulai:
        raise ValueError("Berlaku mulai wajib berupa tanggal ISO YYYY-MM-DD.")

    base = get_statutory_base_code(normalized_code)
    if normalized_jenis == "BPJS" and base not in BPJS_CODES:
        raise ValueError(f"Kode BPJS '{normalized_code}' tidak dikenali payroll engine.")
    if base in BPJS_CODES and normalized_jenis != "BPJS":
        raise ValueError(f"Kode '{normalized_code}' wajib menggunakan jenis BPJS.")
    if (base in PAYROLL_LEGACY_CODES or base in PPH21_STATUTORY_CODES) and normalized_jenis != "PPH":
        raise ValueError(f"Kode '{normalized_code}' wajib menggunakan jenis PPH.")

    kind = value_kind_for_code(normalized_code)
    if kind == "RATE_BP" and not 0 <= tarif_bp <= 10_000:
        raise ValueError("Tarif persentase harus berada pada rentang 0–10.000 basis points (0–100%).")
    if kind == "AMOUNT_SEN" and tarif_bp <= 0:
        raise ValueError("Batas nominal parameter harus lebih besar dari nol sen.")
    if kind == "MULTIPLIER_10000" and not 10_000 <= tarif_bp <= 20_000:
        raise ValueError("Faktor pengali harus berada pada rentang 1,00x–2,00x.")

    coa_policy = coa_policy_for_rate(normalized_jenis, normalized_code)
    if coa_policy == "NONE" and normalized_coa:
        raise ValueError("COA tidak boleh diisi untuk parameter payroll atau PPN; akun ditentukan oleh Pengaturan Akuntansi.")
    return normalized_code, normalized_jenis, normalized_coa


_PPH_JENIS_UMKM_ALIASES = frozenset({"PPH_FINAL_UMKM", "UMKM_FINAL", "PPH_UMKM", "UMKM"})
_PPH_JENIS_KONSTRUKSI_ALIASES = frozenset({"PPH_FINAL", "PPH_FINAL_KONSTRUKSI", "KONSTRUKSI_FINAL"})


def normalize_pph_jenis(raw_jenis: str | None) -> str:
    """Kanonisasi label jenis potongan PPh pada pelunasan.

    Alias UMKM -> 'PPH_FINAL_UMKM'; alias konstruksi -> 'PPH_FINAL'; selainnya (mis. 'PPH_23')
    dikembalikan apa adanya (uppercase). Label yang disimpan ke metadata dengan begitu selalu
    sama dengan perlakuan akun yang dipakai jurnal.
    """
    jenis = (raw_jenis or "").strip().upper()
    if jenis in _PPH_JENIS_UMKM_ALIASES:
        return "PPH_FINAL_UMKM"
    if jenis in _PPH_JENIS_KONSTRUKSI_ALIASES:
        return "PPH_FINAL"
    return jenis


CONSTRUCTION_FINAL_BASE_CODES = frozenset({
    "PPH4A2-KONSTR-KECIL",
    "PPH4A2-KONSTR-NON",
    "PPH4A2_KONSTRUKSI",
})


def _construction_final_base(norm_code: str) -> str | None:
    """Kode dasar PPh Final Konstruksi untuk kode persis atau berversi (suffix `_2026` / `-2026`)."""
    if norm_code in CONSTRUCTION_FINAL_BASE_CODES:
        return norm_code
    for base in CONSTRUCTION_FINAL_BASE_CODES:
        if norm_code.startswith(base + "_") or norm_code.startswith(base + "-"):
            return base
    return None


def classify_commercial_pph_treatment(rate_kode: str, tax_regime: str | None = None) -> str:
    """
    Klasifikasi perlakuan akuntansi tarif PPh komersial yang didukung engine.
    Ditentukan HANYA oleh kode tarif pada transaksi (bukan setelan profil perusahaan):
    - 'PPH_FINAL': Beban PPh Final Konstruksi (Laba Rugi)
    - 'PPH_FINAL_UMKM': Beban PPh Final UMKM (Laba Rugi)
    - 'PPH_23': Uang Muka PPh 23 (Aset Lancar / Neraca)

    `tax_regime` dipertahankan sebagai parameter agar pemanggil lama tidak rusak,
    tetapi DIABAIKAN: rezim usaha tidak boleh membajak akun transaksi
    (mis. sewa alat berobjek PPh 23 pada kontraktor).
    """
    norm_code = normalize_tax_code(rate_kode)
    base_code = get_statutory_base_code(norm_code)

    # 1. PPh Final UMKM (PP 55/2022) — kode statutori, versi ikut dikenali
    if base_code == "PPH_FINAL_UMKM":
        return "PPH_FINAL_UMKM"

    # 2. PPh Final Jasa Konstruksi (PP 9/2021) — kode persis atau berversi
    if _construction_final_base(norm_code):
        return "PPH_FINAL"

    # 3. Default PPh Withholding komersial (PPh 23 Jasa/Sewa)
    return "PPH_23"



def get_commercial_tax_rate(
    c,
    tax_kode: str,
    transaction_date: str,
    context: str = "PURCHASE"
) -> dict:
    """
    Satu pintu pembacaan tarif pajak komersial AP/AR dengan penegakan tanggal efektif dan proteksi domain:
    - Validasi keberadaan tarif aktif di database tax_rates (LEFT JOIN tax_jenis tj).
    - Memastikan tarif berdomain komersial (bukan parameter payroll/BPJS).
    - Menolak transaksi jika tanggal transaksi mendahului tanggal berlaku_mulai tarif.
    - Konteks PURCHASE (AP):
        * Memastikan tarif PPh telah memiliki coa_kode (utang pemotongan pembelian).
    - Konteks SALES (AR):
        * Menolak pemungutan PPN jika status_pkp perusahaan belum aktif (HTTP 400).
        * Memvalidasi batas masa pajak PKP via assert_pkp_effective_for_date (PMK 164/2023).
    """
    t = row(c.execute(
        "SELECT tr.*, tj.requires_pkp, tj.default_coa_kode FROM tax_rates tr "
        "LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode "
        "WHERE tr.kode=? AND tr.is_active=1", (tax_kode,)
    ).fetchone())
    if not t:
        raise HTTPException(400, f"Tax rate {tax_kode} tidak ditemukan atau tidak aktif")
    if not is_commercial_rate(t):
        ctx_upper = (context or "PURCHASE").strip().upper()
        module_label = "invoice penjualan" if ctx_upper in ("SALES", "AR", "PENJUALAN") else "invoice pembelian"
        raise HTTPException(400, f"Kode {tax_kode} adalah parameter payroll/BPJS dan tidak boleh digunakan pada {module_label}")
    if t['berlaku_mulai'] > transaction_date:
        raise HTTPException(400, f"Tarif {t['nama']} belum berlaku pada {transaction_date}")

    try:
        tax_nature = classify_commercial_tax_nature(t.get('jenis'))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    ctx_upper = (context or "PURCHASE").strip().upper()
    coa_to_use = (t.get('coa_kode') or t.get('default_coa_kode') or '').strip()
    if ctx_upper in ("SALES", "AR", "PENJUALAN"):
        if tax_nature == 'PPN':
            assert_pkp_effective_for_date(c, transaction_date)
        elif tax_nature == 'PB1':
            if not coa_to_use:
                raise HTTPException(
                    400,
                    f"Tarif {tax_kode} (PB1) belum memiliki COA utang pajak daerah pada Master Tarif atau Jenis Pajak. "
                    "Lengkapi master tarif sebelum transaksi penjualan."
                )
            assert_tax_liability_coa(
                c,
                coa_to_use,
                label=f"Akun Utang Pajak Daerah ({tax_kode})",
                account_role_desc="utang pajak daerah (PB1)",
            )
            t['coa_kode'] = coa_to_use
    else:
        if tax_nature == 'PPH' and not coa_to_use:
            raise HTTPException(
                400,
                f"Tarif {tax_kode} belum memiliki COA utang pemotongan pembelian. Lengkapi master tarif sebelum posting."
            )
        if not t.get('coa_kode') and coa_to_use and tax_nature == 'PPH':
            t['coa_kode'] = coa_to_use
    return t


def calc_commercial_tax(nominal_sen: int, tarif_bp: int) -> int:
    """Hitung pajak dengan pembulatan ROUND_HALF_UP ke sen terdekat melalui core.money.calc_tax_bp."""
    from core.money import calc_tax_bp
    return calc_tax_bp(nominal_sen, tarif_bp)

