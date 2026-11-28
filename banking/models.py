# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
from pydantic import BaseModel, field_validator, ConfigDict
from core.models import StrictBaseModel
from typing import Literal, Optional, List
from decimal import Decimal, ROUND_HALF_UP

class StatementUpdateBody(StrictBaseModel):
    model_config = ConfigDict(extra='forbid')
    version: int
    nama_pihak: Optional[str] = None
    @field_validator('nama_pihak', mode='before')
    @classmethod
    def nullify_empty_string(cls, v):
        return None if v == "" else v

class SplitLineModel(StrictBaseModel):
    coa_kode: str
    cost_center: Optional[str] = None
    nominal: Decimal
    arah: Literal['DB', 'CR']
    keterangan: Optional[str] = ''
    customer_kode: Optional[str] = None
    vendor_kode: Optional[str] = None
    employee_kode: Optional[str] = None
    worker_kode: Optional[str] = None

    @field_validator('cost_center', 'customer_kode', 'vendor_kode', 'employee_kode', 'worker_kode', mode='before')
    @classmethod
    def nullify_empty_string_split(cls, v):
        return None if v == "" else v

    @field_validator('nominal', mode='after')
    @classmethod
    def nominal_must_be_positive(cls, v: Decimal) -> Decimal:
        """CRIT-03: Block negative/zero split lines to prevent malformed journal legs."""
        if v <= Decimal('0'):
            raise ValueError('Nominal split harus lebih besar dari 0')
        return v

class SplitBody(StrictBaseModel):
    version: int
    lines: List[SplitLineModel]

class PostBody(StrictBaseModel):
    ids: List[str]


class ManualMatchBody(StrictBaseModel):
    bank_line_kode: str
    journal_kode: str
    journal_line_id: int


class BankReconciliationFinalizeBody(StrictBaseModel):
    account_id: int
    periode: str
    approved_by: str
    notes: str = ''

    @field_validator('approved_by')
    @classmethod
    def approved_by_required(cls, value: str) -> str:
        cleaned = ' '.join(value.strip().split())
        if not cleaned:
            raise ValueError('approved_by wajib diisi')
        return cleaned
