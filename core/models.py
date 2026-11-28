# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# ==============================================================================
# CORE MODULE: models.py
# Pydantic schemas for the entire application
# ==============================================================================
# core/models.py — Pydantic models untuk GL routes
from core.money import from_sen, to_sen
from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, List, Dict
from decimal import Decimal

class StrictBaseModel(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

class SettingsBody(StrictBaseModel):
    data: Dict[str, str]



class COAPrecheckBody(StrictBaseModel):
    action: str
    kode: Optional[str] = ''
    new_kode: Optional[str] = ''
    parent_id: Optional[int] = None
    category_id: Optional[int] = None

class CCBody(StrictBaseModel):
    kode: Optional[str] = None
    nama: str
    keterangan: Optional[str] = ''
    status: Optional[str] = 'Aktif'
    tgl_mulai: Optional[str] = None   # BUG-010 fix: None bukan '' agar filter tanggal tidak anomali
    tgl_selesai: Optional[str] = None  # BUG-010 fix: None bukan ''
    nilai_kontrak: Optional[Decimal] = from_sen(0)
    tipe: Optional[str] = ''
    customer_kode: Optional[str] = ''
    lokasi: Optional[str] = ''
    no_ref_eksternal: Optional[str] = ''
    anchor_1: Optional[str] = None

    @field_validator('kode', mode='before')
    @classmethod
    def sanitize_kode(cls, v):
        return v.strip().upper() if v else v

    @field_validator('status', mode='before')
    @classmethod
    def sanitize_status(cls, v):
        if v in ('Aktif', True, 'TRUE', 1, '1'):
            return 'Aktif'
        return 'Non-Aktif'

    @field_validator('customer_kode', 'anchor_1', mode='before')
    @classmethod
    def empty_string_to_none(cls, v):
        return None if v == '' else v

    @field_validator('nilai_kontrak', mode='after')
    @classmethod
    def prevent_negative_kontrak(cls, v):
        if v is not None and v < 0:
            raise ValueError("Nilai kontrak tidak boleh bernilai negatif")
        return v


class VendorBody(StrictBaseModel):
    kode: Optional[str] = None
    nama: str
    kontak_nama: Optional[str] = None
    kontak_jabatan: Optional[str] = None
    alamat: Optional[str] = None
    kota: Optional[str] = None
    provinsi: Optional[str] = None
    kode_pos: Optional[str] = None
    npwp: Optional[str] = None
    no_telp: Optional[str] = None
    email: Optional[str] = None
    bank_nama: Optional[str] = None
    bank_rekening: Optional[str] = None
    bank_atas_nama: Optional[str] = None
    default_coa_kode: Optional[str] = None
    payment_term_kode: Optional[str] = None
    nominal_limit_kredit: Optional[Decimal] = from_sen(0)
    is_pkp: Optional[int] = 0
    default_wht_jenis: Optional[str] = None
    anchor_1: Optional[str] = None
    anchor_2: Optional[str] = None

    @field_validator('kode', mode='before')
    @classmethod
    def sanitize_kode(cls, v):
        return v.strip().upper() if v else v

    @field_validator('payment_term_kode', 'default_coa_kode', mode='before')
    @classmethod
    def empty_string_to_none(cls, v):
        return None if v == '' else v

    @field_validator('nominal_limit_kredit', mode='after')
    @classmethod
    def prevent_negative_limit(cls, v):
        if v is not None and v < 0:
            raise ValueError("Limit kredit tidak boleh bernilai negatif")
        return v

class CustomerBody(StrictBaseModel):
    kode: Optional[str] = None
    nama: str
    kontak_nama: Optional[str] = None
    kontak_jabatan: Optional[str] = None
    alamat: Optional[str] = None
    kota: Optional[str] = None
    provinsi: Optional[str] = None
    kode_pos: Optional[str] = None
    npwp: Optional[str] = None
    no_telp: Optional[str] = None
    email: Optional[str] = None
    bank_nama: Optional[str] = None
    bank_rekening: Optional[str] = None
    bank_atas_nama: Optional[str] = None
    default_coa_kode: Optional[str] = None
    payment_term_kode: Optional[str] = None
    nominal_limit_kredit: Optional[Decimal] = from_sen(0)
    is_pkp: Optional[int] = 0
    default_wht_jenis: Optional[str] = None
    anchor_1: Optional[str] = None
    anchor_2: Optional[str] = None

    @field_validator('kode', mode='before')
    @classmethod
    def sanitize_kode(cls, v):
        return v.strip().upper() if v else v

    @field_validator('payment_term_kode', 'default_coa_kode', mode='before')
    @classmethod
    def empty_string_to_none(cls, v):
        return None if v == '' else v

    @field_validator('nominal_limit_kredit', mode='after')
    @classmethod
    def prevent_negative_limit(cls, v):
        if v is not None and v < 0:
            raise ValueError("Limit kredit tidak boleh bernilai negatif")
        return v

class JLine(StrictBaseModel):
    coa_kode: str
    debit: Decimal = from_sen(0)
    kredit: Decimal = from_sen(0)
    keterangan: Optional[str] = ''
    cost_center: Optional[str] = None
    customer_kode: Optional[str] = None
    vendor_kode: Optional[str] = None
    employee_kode: Optional[str] = None
    worker_kode: Optional[str] = None

    @field_validator('cost_center', 'customer_kode', 'vendor_kode', 'employee_kode', 'worker_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('debit', 'kredit', mode='after')
    @classmethod
    def prevent_negative_jline(cls, v: Decimal):
        if v < 0:
            raise ValueError("Nominal debit/kredit tidak boleh bernilai negatif.")
        return v

class TrxBody(StrictBaseModel):
    tanggal: str
    no_dokumen: Optional[str] = None
    modul: str
    keterangan: Optional[str] = ''
    cost_center: Optional[str] = None   # BUG-001 fix: NULL agar tidak trigger FK constraint
    vendor_kode: Optional[str] = None   # BUG-001 fix: NULL agar tidak trigger FK constraint
    customer_kode: Optional[str] = None # BUG-001 fix: NULL agar tidak trigger FK constraint
    no_ref_eksternal: Optional[str] = ''
    anchor_1: Optional[str] = None
    lines: List[JLine]

    @field_validator('cost_center', 'vendor_kode', 'customer_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

class SaldoAwalBody(StrictBaseModel):
    coa_kode: str
    periode: str
    debit: Decimal = from_sen(0)
    kredit: Decimal = from_sen(0)

    @field_validator("debit", "kredit", mode="after")
    @classmethod
    def _cek_non_negatif(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("Nominal debit/kredit tidak boleh negatif.")
        return v

class AssetCategoryBody(StrictBaseModel):
    nama: str
    coa_kode: Optional[str] = None        # BUG-004 fix: NULL bukan '' — FK ke coa(kode)
    coa_akumulasi: Optional[str] = None   # BUG-004 fix: NULL bukan '' — FK ke coa(kode)
    coa_beban: Optional[str] = None       # BUG-004 fix: NULL bukan '' — FK ke coa(kode)
    coa_aset: Optional[str] = None        # BUG-004 fix: NULL bukan '' — FK ke coa(kode)
    metode: Optional[str] = 'SL'
    metode_depresiasi: Optional[str] = 'SL'

class FixedAssetBody(StrictBaseModel):
    kode: Optional[str] = ''
    nama: str
    category_id: Optional[int] = None
    category_kode: Optional[str] = None
    tanggal_beli: Optional[str] = ''
    tanggal_perolehan: Optional[str] = ''
    nilai_perolehan: Decimal
    nilai_residu: Optional[Decimal] = from_sen(0)
    akumulasi_awal: Optional[Decimal] = from_sen(0)
    umur_ekonomis: Optional[int] = 1
    tanggal_awal: Optional[str] = ''
    keterangan: Optional[str] = ''
    nomor_seri: Optional[str] = ''
    inv_location_kode: Optional[str] = ''
    pic_employee_kode: Optional[str] = ''
    version: Optional[int] = 1
    is_active: Optional[int] = 1

    @field_validator('nilai_perolehan', 'nilai_residu', 'akumulasi_awal', mode='after')
    @classmethod
    def prevent_negative_asset_values(cls, v: Optional[Decimal]):
        if v is not None and v < 0:
            raise ValueError("Nilai aset tidak boleh bernilai negatif.")
        return v

class DBConfigBody(StrictBaseModel):
    db_folder: str
    db_name: str

class ModuleRegistryUpdateBody(StrictBaseModel):
    is_active: int
