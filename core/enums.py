from enum import Enum

class TransactionStatus(str, Enum):
    DRAFT = "DRAFT"
    DRAFT_TITLE = "Draft"
    PENDING = "PENDING"
    OUTSTANDING = "OUTSTANDING"
    PARTIAL = "PARTIAL"
    LUNAS = "LUNAS"
    PAID = "PAID"
    VOID = "VOID"
    POSTED = "POSTED"
    POSTED_TITLE = "Posted"

    @classmethod
    def get_indonesian_label(cls, status: str | None) -> str:
        _MAP = {
            "OUTSTANDING": "Belum Lunas",
            "PARTIAL":     "Bayar Sebagian",
            "LUNAS":       "Lunas",
            "PAID":        "Lunas",
            "VOID":        "Void",
            "POSTED":      "Terposting",
            "DRAFT":       "Draf",
            "PENDING":     "Menunggu",
        }
        if not status:
            return ""
        return _MAP.get(str(status).strip().upper(), str(status))


class SystemModule(str, Enum):
    """String konstanta terpusat untuk kolom modul di journal_header."""
    KASBON        = "KASBON"
    KAS_KECIL     = "KASKECIL"
    PURCHASE      = "PURCHASE"
    ASSET         = "ASSET"
    GAJI          = "GAJI"
    UPAH          = "UPAH"
    GAJI_MINGGUAN = "GAJI_MINGGUAN"
    BANK          = "BANK"
    INVENTORY     = "INVENTORY"
    SALES         = "SALES"
    PURCHASE_PAYMENT = "PURCHASE_PAYMENT"
    PAYROLL_PAYMENT = "PAYROLL_PAYMENT"
    SALES_RECEIPT = "SALES_RECEIPT"
    SETTINGS      = "SETTINGS"
    CLOSING       = "CLOSING"
    YEAR_END_CLOSING = "YEAR_END_CLOSING"
    TAX           = "TAX"
