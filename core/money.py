# core/money.py — Konversi uang, driver-agnostic
# ─────────────────────────────────────────────────────────────────────────────
# KONTRAK GLOBAL:
#   Semua nilai uang di DB = INTEGER (sen).
#   Semua nilai uang di Python layer = int (sen).
#   Tidak ada Decimal di DB. Tidak ada REAL untuk uang.
#   Konversi ke/dari Decimal hanya untuk kalkulasi di Python, tidak di driver.
#
# ATURAN:
#   - Tidak ada import sqlite3 di file ini
#   - Tidak ada register_adapter / register_converter
#   - Tidak ada detect_types
#   - Portable: SQLite dan PostgreSQL memakai file ini tanpa modifikasi
# ─────────────────────────────────────────────────────────────────────────────

from decimal import Decimal, ROUND_HALF_UP, InvalidOperation


# ── KONSTANTA ─────────────────────────────────────────────────────────────────

_CENT      = Decimal("100")
_ZERO_SEN  = 0
_QUANTIZE  = Decimal("1")          # target: integer sen


# ── WRITE PATH: nilai Python → DB (int sen) ───────────────────────────────────

def to_sen(value) -> int:
    """
    Terima int | str | Decimal | float, kembalikan int (sen).
    PENTING: Semua nilai (termasuk int) akan dianggap sebagai nilai Rupiah lalu dikalikan 100.
    Contoh:
        to_sen(Decimal("15000.50"))  → 1500050
        to_sen(1500050)              → 150005000
        to_sen("15000.50")           → 1500050
    Catatan:
        - Nilai float TIDAK DIREKOMENDASIKAN sebagai input (presisi).
          Kalau terpaksa, pastikan sudah di-round sebelumnya.
        - Nilai negatif diizinkan (untuk jurnal kredit).
        - None dikembalikan sebagai 0 sen.
    """
    if value is None:
        return _ZERO_SEN
    try:
        d = Decimal(str(value))
        sen = (d * _CENT).quantize(_QUANTIZE, rounding=ROUND_HALF_UP)
        return int(sen)
    except (InvalidOperation, ValueError, TypeError) as e:
        import logging
        logging.getLogger(__name__).error(f"Gagal konversi to_sen untuk nilai '{value}': {e}", exc_info=True)
        raise ValueError(f"Nilai tidak valid untuk konversi mata uang: {value}")


# ── READ PATH: DB (int sen) → Python Decimal (rupiah) ────────────────────────

def from_sen(value) -> Decimal:
    """
    Terima int | str dari DB, kembalikan Decimal (rupiah).
    Contoh:
        from_sen(1500050)  → Decimal("15000.50")
        from_sen(0)        → Decimal("0.00")
        from_sen(None)     → Decimal("0.00")
    """
    if value is None:
        return Decimal("0.00")
    try:
        return Decimal(str(int(value))) / _CENT
    except (InvalidOperation, ValueError, TypeError) as e:
        import logging
        logging.getLogger(__name__).error(f"Gagal konversi from_sen untuk nilai '{value}': {e}", exc_info=True)
        raise ValueError(f"Nilai sen tidak valid: {value}")


# ── KALKULASI AMAN ────────────────────────────────────────────────────────────

def add_sen(*values) -> int:
    """Jumlahkan beberapa nilai sen."""
    return sum(int(v) for v in values)


def subtract_sen(a, b) -> int:
    """a - b dalam sen."""
    return int(a) - int(b)


def multiply_money(integer_sen: int, coefficient: float) -> int:
    """Mengalikan nilai uang (sen) dengan koefisien float, bulatkan ke sen terdekat menggunakan ROUND_HALF_UP."""
    try:
        d_val = Decimal(str(integer_sen))
        d_coef = Decimal(str(coefficient))
        result = (d_val * d_coef).quantize(_QUANTIZE, rounding=ROUND_HALF_UP)
        return int(result)
    except (InvalidOperation, ValueError, TypeError) as e:
        import logging
        logging.getLogger(__name__).error(f"Gagal multiply_money untuk {integer_sen} * {coefficient}: {e}", exc_info=True)
        raise ValueError("Gagal mengalikan nilai moneter")


def calc_tax_bp(nominal_sen: int, tarif_bp: int) -> int:
    """
    Hitung nilai pajak dari nominal (sen) dan tarif basis points (bp), di mana 10000 bp = 100%.
    Menggunakan pembulatan ROUND_HALF_UP ke sen terdekat sesuai standar akuntansi dan perpajakan DJP.
    """
    try:
        d_val = Decimal(str(nominal_sen))
        d_rate = Decimal(str(tarif_bp)) / Decimal("10000")
        result = (d_val * d_rate).quantize(_QUANTIZE, rounding=ROUND_HALF_UP)
        return int(result)
    except (InvalidOperation, ValueError, TypeError) as e:
        import logging
        logging.getLogger(__name__).error(f"Gagal calc_tax_bp untuk {nominal_sen} * {tarif_bp} bp: {e}", exc_info=True)
        raise ValueError("Gagal menghitung nilai pajak")


def kurs_to_decimal(kurs_text) -> Decimal:
    """
    Konversi nilai kurs dari TEXT (DB) ke Decimal untuk kalkulasi.
    Dipakai saat membaca kolom kurs dari hasil SELECT.

    Argumen:
        kurs_text: str | None — nilai TEXT dari kolom kurs di DB.
                   Contoh valid: '16250.75', '1.00', '1'
                   None → kembalikan Decimal('1.00') sebagai fallback aman.

    Return:
        Decimal — nilai kurs yang aman untuk kalkulasi.

    Contoh:
        kurs_to_decimal('16250.75')  → Decimal('16250.75')
        kurs_to_decimal('1.00')      → Decimal('1.00')
        kurs_to_decimal(None)        → Decimal('1.00')
    """
    if kurs_text is None or kurs_text == '':
        return Decimal('1.00')
    try:
        return Decimal(str(kurs_text))
    except (InvalidOperation, ValueError, TypeError) as e:
        import logging
        logging.getLogger(__name__).error(
            f"Gagal konversi kurs_to_decimal untuk nilai '{kurs_text}': {e}",
            exc_info=True
        )
        raise ValueError(f"Nilai kurs tidak valid: {kurs_text}")


def assert_positive(value, label: str = "nominal") -> None:
    """Raise ValueError jika nilai sen <= 0."""
    if to_sen(value) <= 0:
        raise ValueError(f"{label} harus lebih dari 0 (nilai: {value})")


# ── FORMAT DISPLAY (opsional, untuk API response) ─────────────────────────────

def fmt(sen_value, decimal_places: int = 2) -> str:
    """
    Format int sen ke string rupiah untuk display.
    fmt(1500050) → "15000.50"
    """
    d = from_sen(sen_value)
    return f"{d:.{decimal_places}f}"
