from pydantic import BaseModel, field_validator
from typing import Optional, List
from decimal import Decimal

class PurchaseOrderLineModel(BaseModel):
    # Nomor baris disusun server saat baris disimpan (lihat enumerate di service).
    # Klien tidak perlu mengirim identitas penyimpanan untuk baris baru maupun edit.
    id: int = 0
    keterangan: str = ''
    harga: Decimal = Decimal('0.00')
    coa_kode: Optional[str] = None
    cost_center: Optional[str] = None
    inv_item_kode: Optional[str] = None
    lot_id: Optional[int] = None
    qty: Optional[float] = None
    satuan: Optional[str] = None
    rab_komponen_kode: Optional[str] = None
    rab_ref_meta: str = ''
    link_02: Optional[str] = None

    @field_validator('cost_center', 'coa_kode', 'inv_item_kode', 'rab_komponen_kode', 'link_02', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '' or v is None:
            return None
        return v

    @field_validator('qty', mode='before')
    @classmethod
    def clean_qty(cls, v):
        if v == '' or v is None:
            return None
        try:
            val = float(v)
            if val <= 0:
                raise ValueError("Kuantitas harus lebih besar dari 0.")
            return val
        except (ValueError, TypeError):
            raise ValueError("Kuantitas harus berupa angka valid lebih besar dari 0.")

    @field_validator('harga', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v < 0:
            raise ValueError("Harga tidak boleh negatif.")
        return v


class PurchaseOrderPayload(BaseModel):
    tanggal: str
    tanggal_jatuh: str = ''
    vendor_kode: str
    payment_term_kode: Optional[str] = None
    tanggal_target_kirim: str = ''
    alamat_pengiriman: str = ''
    cost_center: Optional[str] = None
    keterangan: str = ''
    link_01: Optional[str] = None
    link_02: Optional[str] = None
    anchor_1: Optional[str] = None
    anchor_2: Optional[str] = None
    lines: List[PurchaseOrderLineModel]

    @field_validator('cost_center', 'payment_term_kode', 'link_01', 'link_02', 'anchor_1', 'anchor_2', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '' or v is None:
            return None
        return v

    @field_validator('lines')
    @classmethod
    def validate_lines(cls, v):
        if not v:
            raise ValueError("Minimal 1 baris item harus diisi.")
        return v
