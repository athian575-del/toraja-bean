"""Retired staging-posting operations.

Bank statements are external evidence.  They may only be claimed by the
reconciliation service after a journal has been made in its authoritative
module.  They must never create or void a journal themselves.
"""


def post_statements(ids: list):
    return {
        "ok": False,
        "posted": 0,
        "errors": [
            {
                "id": statement_id,
                "error": (
                    "Posting jurnal dari staging bank telah dihentikan. Buat jurnal "
                    "pada modul sumber lalu lakukan rekonsiliasi bank."
                ),
            }
            for statement_id in ids
        ],
    }


def recall_statements(ids: list, user_id: str):
    return {
        "ok": False,
        "recalled": 0,
        "errors": [
            {
                "id": statement_id,
                "error": (
                    "Recall yang membatalkan jurnal telah dihentikan. Lepaskan "
                    "pencocokan melalui proses unmatch yang berotorisasi; jurnal "
                    "bisnis tidak boleh di-void dari statement bank."
                ),
            }
            for statement_id in ids
        ],
    }
