# ocr/models.py
"""
Pydantic Models untuk Staging OCR Nota & Ekstraksi AI
"""

from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class ReceiptItemExtraction(BaseModel):
    item_name: str = Field(..., description="Nama barang/jasa dari teks nota")
    qty: float = Field(default=1.0, description="Kuantitas")
    satuan: Optional[str] = Field(default="", description="Satuan barang (pcs, sak, kg, dll)")
    harga_satuan: Decimal = Field(default=Decimal("0"), description="Harga satuan dalam Rupiah")
    total_harga: Decimal = Field(default=Decimal("0"), description="Total harga baris dalam Rupiah")
    suggested_inv_item_kode: Optional[str] = None
    suggested_rab_komponen_kode: Optional[str] = None
    suggested_coa_kode: Optional[str] = None
    suggested_cost_center: Optional[str] = None
    keterangan: Optional[str] = ""

    @field_validator(
        "suggested_inv_item_kode",
        "suggested_rab_komponen_kode",
        "suggested_coa_kode",
        "suggested_cost_center",
        mode="before"
    )
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


class ReceiptExtractionResult(BaseModel):
    merchant_name: str = Field(default="", description="Nama toko atau penyedia barang/jasa")
    transaction_date: str = Field(default="", description="Format tanggal transaksi YYYY-MM-DD")
    no_nota: str = Field(default="", description="Nomor nota atau faktur pada kertas fisik")
    subtotal: Decimal = Field(default=Decimal("0"))
    tax: Decimal = Field(default=Decimal("0"))
    discount: Decimal = Field(default=Decimal("0"))
    total: Decimal = Field(default=Decimal("0"))
    items: List[ReceiptItemExtraction] = Field(default_factory=list)
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0)
    ai_notes: str = Field(default="", description="Catatan jika nota terlipat, robek, atau buram")
    raw_ai_json: str = Field(default="", description="Dump payload JSON mentah dari provider AI")
    ai_provider: str = Field(default="OLLAMA")
    ai_model: str = Field(default="")


class DraftLineUpdateBody(BaseModel):
    id: Optional[int] = None
    item_name: str
    qty: float = 1.0
    satuan: Optional[str] = ""
    harga_satuan: Decimal = Decimal("0")
    total_harga: Decimal = Decimal("0")
    suggested_inv_item_kode: Optional[str] = None
    suggested_rab_komponen_kode: Optional[str] = None
    suggested_coa_kode: Optional[str] = None
    suggested_cost_center: Optional[str] = None
    keterangan: Optional[str] = ""

    @field_validator(
        "suggested_inv_item_kode",
        "suggested_rab_komponen_kode",
        "suggested_coa_kode",
        "suggested_cost_center",
        mode="before"
    )
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


class DraftUpdateBody(BaseModel):
    merchant_name: Optional[str] = None
    transaction_date: Optional[str] = None
    no_nota: Optional[str] = None
    subtotal: Optional[Decimal] = None
    tax: Optional[Decimal] = None
    discount: Optional[Decimal] = None
    total: Optional[Decimal] = None
    reporter_name: Optional[str] = None
    employee_kode: Optional[str] = None
    worker_kode: Optional[str] = None
    suggested_vendor_kode: Optional[str] = None
    suggested_cost_center: Optional[str] = None
    target_module: Optional[str] = None
    review_notes: Optional[str] = None
    lines: Optional[List[DraftLineUpdateBody]] = None

    @field_validator(
        "employee_kode",
        "worker_kode",
        "suggested_vendor_kode",
        "suggested_cost_center",
        mode="before"
    )
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


class DraftApproveBody(BaseModel):
    target_module: str = Field(..., description="'PETTY_CASH' atau 'PURCHASE_INVOICE'")
    tanggal: Optional[str] = None
    no_ref_eksternal: Optional[str] = None
    keterangan: Optional[str] = None
    cost_center: Optional[str] = None
    
    # Parameter Khusus PETTY_CASH
    petty_cash_index_id: Optional[str] = None
    pemegang_employee_kode: Optional[str] = None
    pemegang_worker_kode: Optional[str] = None

    # Parameter Khusus PURCHASE_INVOICE
    vendor_kode: Optional[str] = None
    is_instant_cash: bool = False
    ref_bank_index: Optional[str] = None
    tanggal_bayar: Optional[str] = None
    location_kode: Optional[str] = None
    po_kode: Optional[str] = None

    @field_validator(
        "petty_cash_index_id",
        "pemegang_employee_kode",
        "pemegang_worker_kode",
        "vendor_kode",
        "ref_bank_index",
        "location_kode",
        "po_kode",
        "cost_center",
        mode="before"
    )
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


class DraftRejectBody(BaseModel):
    reason: str = Field(..., min_length=1, description="Alasan penolakan draft nota")
