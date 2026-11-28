# validation_engine/__init__.py — Public API package validasi jurnal (RC14)
# ─────────────────────────────────────────────────────────────────────────────
# Cara pakai dari luar package:
#
#   from validation_engine import validate_journal_payload, JournalValidationError
#
# journal_service.py adalah SATU-SATUNYA caller dari validate_journal_payload().
# Route/modul lain tidak perlu import langsung dari sini.
# ─────────────────────────────────────────────────────────────────────────────

from .errors import JournalValidationError
from .rules  import (
    validate_journal_payload,
    check_balance,
    check_coa_leaf,
    check_duplicate,
    BALANCE_TOLERANCE,
)

__all__ = [
    # Exception
    "JournalValidationError",
    # Entry point utama (dipakai journal_service.py)
    "validate_journal_payload",
    # Rule functions (diekspor untuk unit testing)
    "check_balance",
    "check_coa_leaf",
    "check_duplicate",
    # Konstanta
    "BALANCE_TOLERANCE",
]
