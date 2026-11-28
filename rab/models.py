from pydantic import BaseModel, field_validator
from typing import Optional, List, Dict

# --- SCHEMAS UNTUK SATUAN ---

class SatuanCreate(BaseModel):
    kode: str
    nama: str
    keterangan: Optional[str] = None

class SatuanResponse(BaseModel):
    id: int
    kode: str
    nama: str
    keterangan: Optional[str] = None
    is_active: int

# --- SCHEMAS UNTUK AHS ---

class AHSKomponenCreate(BaseModel):
    tipe: str
    uraian: str
    satuan_id: int
    koefisien: float
    urutan: int = 0
    keterangan: Optional[str] = None
    inv_item_kode: Optional[str] = None

    @field_validator('tipe')
    @classmethod
    def validate_tipe(cls, v):
        if v not in ('BAHAN', 'JASA', 'ALAT'):
            raise ValueError("tipe must be one of 'BAHAN', 'JASA', 'ALAT'")
        return v

    # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-06 / T-41)]
    # Catatan Audit: Pada DBV-87, validasi non-negatif (koefisien >= 0, volume >= 0, harga_satuan >= 0)
    # pada tabel RAB ditegakkan di lapisan Pydantic & service. Penambahan CHECK constraint fisik di DDL
    # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
    @field_validator('koefisien')
    @classmethod
    def validate_koefisien(cls, v):
        if v < 0:
            raise ValueError("koefisien tidak boleh bernilai negatif")
        return v

class AHSKomponenResponse(BaseModel):
    id: int
    tipe: str
    uraian: str
    satuan_id: int
    satuan_kode: str
    koefisien: float
    urutan: int

class AHSCreate(BaseModel):
    kode: str
    nama: str
    satuan_id: int
    sumber: Optional[str] = None
    keterangan: Optional[str] = None
    komponen: List[AHSKomponenCreate]

class AHSResponse(BaseModel):
    id: int
    kode: str
    nama: str
    satuan_id: int
    satuan_kode: str
    sumber: Optional[str] = None
    is_active: int
    komponen: List[AHSKomponenResponse]

# --- SCHEMAS UNTUK PROJECT ---

class ProjectCreate(BaseModel):
    nama_proyek: Optional[str] = None
    nama: Optional[str] = None
    cost_center: Optional[str] = None
    tipe_bangunan: Optional[str] = None
    jumlah_lantai: Optional[int] = None
    luas_bangunan: Optional[int] = None
    luas_tanah: Optional[int] = None
    alamat: Optional[str] = None
    keterangan: Optional[str] = None

class ProjectResponse(BaseModel):
    kode: str
    nama_proyek: str
    nama: Optional[str] = None
    cost_center: Optional[str] = None
    cost_center_nama: Optional[str] = None
    customer_kode: Optional[str] = None
    customer_nama: Optional[str] = None
    tipe_bangunan: Optional[str] = None
    jumlah_lantai: Optional[int] = None
    luas_bangunan: Optional[int] = None
    luas_tanah: Optional[int] = None
    status: str

# --- SCHEMAS UNTUK VERSION ---

class VersionCreate(BaseModel):
    label: Optional[str] = None
    catatan: Optional[str] = None

class VersionResponse(BaseModel):
    kode: str
    project_kode: str
    parent_version_kode: Optional[str] = None
    nomor_versi: int
    label: Optional[str] = None
    status: str
    total_rab: int
    approved_by: Optional[int] = None
    approved_at: Optional[str] = None
    catatan: Optional[str] = None

class VersionApprove(BaseModel):
    catatan: Optional[str] = None

# --- SCHEMAS UNTUK HIERARKI RAB ---

class FaseCreate(BaseModel):
    fase_master_id: Optional[int] = None
    kode: Optional[str] = None
    nama: str
    urutan: int = 0

class FaseResponse(BaseModel):
    kode: str
    version_kode: str
    nama: str
    urutan: int
    subtotal: int

class KelompokCreate(BaseModel):
    kelompok_master_id: Optional[int] = None
    kode: Optional[str] = None
    nama: str
    urutan: int = 0

class KelompokResponse(BaseModel):
    kode: str
    fase_kode: str
    nama: str
    urutan: int
    subtotal: int

class KomponenCreate(BaseModel):
    tipe: str
    uraian: str
    satuan_id: int
    koefisien: float
    harga_satuan: int
    keterangan: Optional[str] = None
    inv_item_kode: Optional[str] = None
    source_worker_kode: Optional[str] = None

    @field_validator('tipe')
    @classmethod
    def validate_tipe(cls, v):
        if v not in ('BAHAN', 'JASA', 'ALAT'):
            raise ValueError("tipe must be one of 'BAHAN', 'JASA', 'ALAT'")
        return v

    # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-06 / T-41)]
    # Catatan Audit: Pada DBV-87, validasi non-negatif (koefisien >= 0, volume >= 0, harga_satuan >= 0)
    # pada tabel RAB ditegakkan di lapisan Pydantic & service. Penambahan CHECK constraint fisik di DDL
    # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
    @field_validator('koefisien')
    @classmethod
    def validate_koefisien(cls, v):
        if v < 0:
            raise ValueError("koefisien tidak boleh bernilai negatif")
        return v

    @field_validator('harga_satuan')
    @classmethod
    def validate_harga_satuan(cls, v):
        if v < 0:
            raise ValueError("harga_satuan tidak boleh bernilai negatif")
        return v

class KomponenResponse(BaseModel):
    kode: str
    tipe: str
    uraian: str
    satuan_id: int
    satuan_kode: str
    koefisien: float
    harga_satuan: int
    total: int
    source_worker_kode: Optional[str] = None
    snapshot_rate: Optional[int] = None
    is_overridden: int = 0
    override_reason: Optional[str] = None

class ItemCreate(BaseModel):
    ahs_master_id: Optional[int] = None
    uraian: str
    satuan_id: int
    volume: float
    harga_satuan: int
    mode_biaya: str = 'GABUNGAN'
    urutan: int = 0
    keterangan: Optional[str] = None

    @field_validator('mode_biaya')
    @classmethod
    def validate_mode_biaya(cls, v):
        if v not in ('BAHAN', 'JASA', 'GABUNGAN'):
            raise ValueError("mode_biaya must be one of 'BAHAN', 'JASA', 'GABUNGAN'")
        return v

    @field_validator('volume')
    @classmethod
    def validate_volume(cls, v):
        if v < 0:
            raise ValueError("volume tidak boleh bernilai negatif")
        return v

    @field_validator('harga_satuan')
    @classmethod
    def validate_harga_satuan(cls, v):
        if v < 0:
            raise ValueError("harga_satuan tidak boleh bernilai negatif")
        return v

class ItemUpdate(BaseModel):
    uraian: Optional[str] = None
    volume: Optional[float] = None
    harga_satuan: Optional[int] = None
    mode_biaya: Optional[str] = None
    urutan: Optional[int] = None
    keterangan: Optional[str] = None

    @field_validator('volume')
    @classmethod
    def validate_volume(cls, v):
        if v is not None and v < 0:
            raise ValueError("volume tidak boleh bernilai negatif")
        return v

    @field_validator('harga_satuan')
    @classmethod
    def validate_harga_satuan(cls, v):
        if v is not None and v < 0:
            raise ValueError("harga_satuan tidak boleh bernilai negatif")
        return v

class ItemResponse(BaseModel):
    kode: str
    kelompok_kode: str
    uraian: str
    satuan_id: int
    satuan_kode: str
    volume: float
    harga_satuan: int
    mode_biaya: str
    total_harga: int
    urutan: int

class ImportAHSRequest(BaseModel):
    ahs_master_id: int
    harga_per_komponen: Dict[str, int]

    @field_validator('harga_per_komponen')
    @classmethod
    def validate_harga_komponen(cls, v):
        for k, val in v.items():
            if val < 0:
                raise ValueError(f"Harga komponen '{k}' tidak boleh bernilai negatif")
        return v

# --- SCHEMAS UNTUK LAPORAN ---

class RekapItemResponse(BaseModel):
    uraian: str
    satuan_kode: str
    volume: float
    harga_satuan: int
    total_harga: int

class RekapKelompokResponse(BaseModel):
    kode: str
    nama: str
    subtotal: int
    items: List[RekapItemResponse]

class RekapFaseResponse(BaseModel):
    kode: str
    nama: str
    subtotal: int
    kelompoks: List[RekapKelompokResponse]

class RekapRABResponse(BaseModel):
    project_nama: str
    version_nomor: int
    status: str
    total_rab: int
    fases: List[RekapFaseResponse]
