# validation_engine/errors.py — Custom exception untuk kegagalan validasi jurnal
# ─────────────────────────────────────────────────────────────────────────────
# Sengaja TIDAK import FastAPI / HTTPException di sini.
# Module ini harus bisa dipakai dan diuji secara independen dari web framework.
#
# journal_service.py bertugas menangkap JournalValidationError dan
# mengonversinya ke HTTPException 400 sebelum dikirim ke client.
# ─────────────────────────────────────────────────────────────────────────────


class JournalValidationError(Exception):
    """Raised oleh validation_engine.rules saat jurnal tidak lulus validasi.

    Attributes:
        code    : kode aturan yang dilanggar ('V-01', 'V-02', 'V-03')
        message : pesan error yang human-readable
    """

    def __init__(self, code: str, message: str):
        self.code    = code
        self.message = message
        super().__init__(f"[{code}] {message}")
