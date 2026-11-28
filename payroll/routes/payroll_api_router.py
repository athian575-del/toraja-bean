# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# payroll/routes/payroll_routes.py — Modul Upah, Gaji, Kasbon (Modular)
from fastapi import APIRouter, HTTPException, UploadFile, File, Query, Header, Request, Depends
from core.auth import get_current_user, is_field_mandor_user
from core.idempotency import ensure_idempotency
from core.models import StrictBaseModel
from pydantic import field_validator, model_validator
from typing import Optional, List
import os, uuid
from decimal import Decimal

from core import db, UPLOAD_DIR
from core.money import from_sen
from core.utils import validate_safe_image_upload

import payroll.services.worker_service as worker_svc
import payroll.services.group_service as group_svc
import payroll.services.member_service as member_svc
import payroll.services.employee_service as employee_svc
import payroll.services.upah_service as upah_svc
import payroll.services.gaji_service as gaji_svc
import payroll.services.kasbon_service as kasbon_svc
import payroll.services.gaji_mingguan_service as gaji_mingguan_svc
import payroll.services.report_service as report_svc

router = APIRouter(prefix="/api/payroll", tags=["payroll"])
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ── Pydantic Models ────────────────────────────────────────────────────────────

class WorkerBody(StrictBaseModel):
    kode:                Optional[str]     = None
    nama:                str
    keahlian:            Optional[str]     = None
    no_ktp:              Optional[str]     = None
    npwp:                Optional[str]     = None
    npwp_ada:            Optional[int]     = 0
    no_telp:             Optional[str]     = None
    alamat:              Optional[str]     = None
    kota:                Optional[str]     = None
    provinsi:            Optional[str]     = None
    kode_pos:            Optional[str]     = None
    tgl_lahir:           Optional[str]     = None
    tgl_masuk:           Optional[str]     = None
    tgl_keluar:          Optional[str]     = None
    alasan_keluar:       Optional[str]     = None
    status:              Optional[str]     = 'Aktif'
    jenis_pegawai:       Optional[str]     = 'Harian'
    skema_pemotongan:    Optional[str]     = 'GROSS'
    status_ptkp:         Optional[str]     = None
    ikut_bpjs_kes:       Optional[int]     = 0
    no_bpjs_kes:         Optional[str]     = None
    ikut_bpjs_tk:        Optional[int]     = 0
    no_bpjs_tk:          Optional[str]     = None
    bank_nama:           Optional[str]     = None
    bank_rekening:       Optional[str]     = None
    bank_atas_nama:      Optional[str]     = None
    upah_harian:         Optional[Decimal] = from_sen(0)
    uang_makan_harian:   Optional[Decimal] = from_sen(0)
    upah_lembur_jam:     Optional[Decimal] = from_sen(0)
    kelas_risiko_jkk:    Optional[str]     = '4'
    coa_beban_gaji_kode: Optional[str]     = None
    coa_hutang_gaji_kode: Optional[str]    = None
    coa_kasbon_kode:     Optional[str]     = None
    anchor_1:            Optional[str]     = None
    anchor_2:            Optional[str]     = None
    kat_emp:             Optional[str]     = 'WORKER'
    nama_kontak_darurat: Optional[str]     = None
    telp_kontak_darurat: Optional[str]     = None
    foto_ktp:            Optional[str]     = None


    @field_validator('kode', 'nama', 'keahlian', mode='before')
    @classmethod
    def sanitize_strings(cls, v):
        return v.strip().upper() if isinstance(v, str) else v

    @field_validator('tgl_lahir', 'tgl_masuk', 'tgl_keluar', 'status_ptkp', 'no_bpjs_kes', 'no_bpjs_tk', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('upah_harian', 'uang_makan_harian', 'upah_lembur_jam', mode='after')
    @classmethod
    def prevent_negative_money(cls, v):
        if v is not None and v < 0:
            raise ValueError("Nilai uang tidak boleh negatif")
        return v

    # [OVERRIDE FROZEN FUNCTION: WorkerBody.normalize_ptkp — T-04 K-07]
    @field_validator('status_ptkp', mode='after')
    @classmethod
    def normalize_ptkp(cls, v):
        clean = str(v).strip() if v is not None else ""
        return clean or None

    @model_validator(mode='after')
    def validate_npwp_or_fallback_nik(self):
        if self.npwp_ada == 1:
            if not self.npwp or self.npwp.strip() == "":
                if self.no_ktp and self.no_ktp.strip() != "":
                    self.npwp = self.no_ktp
                else:
                    raise ValueError("Pekerja ditandai memiliki NPWP, namun kolom NPWP kosong. Harap isi NPWP atau No KTP (sebagai pengenal DJP).")
        return self


class GroupBody(StrictBaseModel):
    kode: Optional[str] = ''; nama: str; keterangan: Optional[str] = ''
    mandor_worker_kode: Optional[str] = None
    anggota_worker_kodes: Optional[List[str]] = []

    # [OVERRIDE FROZEN SECTION — RATIFIED 2026-09-09, LABOR-GROUPS AUDIT R2]
    # Sunken Flaw #24 (Empty String Foreign Key): string kosong pada referensi
    # FK wajib dinormalkan ke None/SQL NULL. Tanpa ini, "Buat Grup tanpa
    # mandor" mengirim "" yang melanggar FK workers(kode) (PRAGMA
    # foreign_keys=ON) lalu tertangkap generik di repo sebagai pesan salah
    # "Kode grup sudah ada". Pola sama dengan KasbonBody di file ini.
    @field_validator('kode', 'mandor_worker_kode', mode='before')
    @classmethod
    def empty_reference_to_none(cls, v):
        if isinstance(v, str) and v.strip() == '':
            return None
        return v

class BiayaLapanganItem(StrictBaseModel):
    kategori: str; nominal: Decimal = from_sen(0)
    coa_kode: Optional[str] = ''; keterangan: Optional[str] = ''

class MemberBody(StrictBaseModel):
    group_id: int; worker_kode: Optional[str] = None; nama: str; jabatan: str = 'Tukang'
    no_ktp: Optional[str] = ''; npwp: Optional[str] = ''; no_telp: Optional[str] = ''
    alamat: Optional[str] = ''; tgl_lahir: Optional[str] = ''; bank_nama: Optional[str] = ''
    bank_rekening: Optional[str] = ''; is_active: Optional[int] = 1

class FotoBody(StrictBaseModel):
    foto_ktp: Optional[str] = ''

class EmployeeBody(StrictBaseModel):
    kode:                    Optional[str]     = None
    nama:                    str
    jabatan:                 Optional[str]     = None
    divisi:                  Optional[str]     = None
    no_ktp:                  Optional[str]     = None
    npwp:                    Optional[str]     = None
    npwp_ada:                Optional[int]     = 0
    no_telp:                 Optional[str]     = None
    kontak_darurat_nama:     Optional[str]     = None
    kontak_darurat_telp:     Optional[str]     = None
    golongan_darah:          Optional[str]     = None
    email:                   Optional[str]     = None
    alamat:                  Optional[str]     = None
    kota:                    Optional[str]     = None
    provinsi:                Optional[str]     = None
    kode_pos:                Optional[str]     = None
    jenis_pegawai:           Optional[str]     = None
    skema_pemotongan:        Optional[str]     = 'GROSS'
    status_ptkp:             Optional[str]     = None
    gaji_pokok:              Optional[Decimal] = from_sen(0)
    tunj_jabatan_standar:    Optional[Decimal] = from_sen(0)
    tunj_transport_standar:  Optional[Decimal] = from_sen(0)
    tunj_makan_standar:      Optional[Decimal] = from_sen(0)
    tgl_masuk:               Optional[str]     = None
    tgl_lahir:               Optional[str]     = None
    tgl_keluar:              Optional[str]     = None
    alasan_keluar:           Optional[str]     = None
    status:                  Optional[str]     = 'Aktif'
    ikut_bpjs_kes:           Optional[int]     = 0
    no_bpjs_kes:             Optional[str]     = None
    ikut_bpjs_tk:            Optional[int]     = 0
    no_bpjs_tk:              Optional[str]     = None
    bank_nama:               Optional[str]     = None
    bank_rekening:           Optional[str]     = None
    bank_atas_nama:          Optional[str]     = None
    foto_ktp:                Optional[str]     = None
    coa_beban_gaji_kode:     Optional[str]     = None
    coa_hutang_gaji_kode:    Optional[str]     = None
    coa_kasbon_kode:         Optional[str]     = None
    anchor_1:                Optional[str]     = None
    anchor_2:                Optional[str]     = None
    kat_emp:                 Optional[str]     = 'EMPLOYEE'
    kelas_risiko_jkk:        Optional[str]     = '4'

    @field_validator('kode', 'nama', mode='before')
    @classmethod
    def sanitize_strings(cls, v):
        if v == '':
            return None
        return v.strip().upper() if isinstance(v, str) else v

    @field_validator('gaji_pokok', 'tunj_jabatan_standar', 'tunj_transport_standar', 'tunj_makan_standar', mode='after')
    @classmethod
    def prevent_negative_money(cls, v):
        if v is not None and v < 0:
            raise ValueError("Nilai uang tidak boleh negatif")
        return v

    @field_validator('email', 'jenis_pegawai', 'status_ptkp', 'tgl_masuk', 'tgl_lahir', 'tgl_keluar', 'no_bpjs_kes', 'no_bpjs_tk', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    # [OVERRIDE FROZEN FUNCTION: WorkerBody.normalize_ptkp — T-04 K-07]
    @field_validator('status_ptkp', mode='after')
    @classmethod
    def normalize_ptkp(cls, v):
        clean = str(v).strip() if v is not None else ""
        return clean or None

    @model_validator(mode='after')
    def validate_npwp_or_fallback_nik(self):
        if self.npwp_ada == 1:
            if not self.npwp or self.npwp.strip() == "":
                if self.no_ktp and self.no_ktp.strip() != "":
                    self.npwp = self.no_ktp
                else:
                    raise ValueError("Pegawai ditandai memiliki NPWP, namun kolom NPWP kosong. Harap isi NPWP atau No KTP (sebagai pengenal DJP).")
        return self

class UpahLine(StrictBaseModel):
    member_id: int; hari_kerja: float = 0.0; hari_kerja_aktual: float = 0.0
    upah_harian_default: Decimal = from_sen(0); upah_pokok: Decimal = from_sen(0)
    lembur_jam: float = 0.0; upah_lembur_default: Decimal = from_sen(0)
    lembur: Decimal = from_sen(0); uang_makan: Decimal = from_sen(0); uang_makan_harian: Decimal = from_sen(0)
    uang_transport: Decimal = from_sen(0); uang_lain: Decimal = from_sen(0)
    uang_lain_ket: Optional[str] = ''; pot_kasbon: Decimal = from_sen(0)
    pot_lain: Decimal = from_sen(0); pot_lain_ket: Optional[str] = ''
    pot_bpjs_kes: Decimal = from_sen(0); pot_bpjs_tk: Decimal = from_sen(0)
    pot_pph21: Decimal = from_sen(0)

    @field_validator('hari_kerja', 'hari_kerja_aktual', 'upah_harian_default', 'upah_pokok', 'lembur_jam', 'upah_lembur_default', 'lembur', 'uang_makan', 'uang_makan_harian', 'uang_transport', 'uang_lain', 'pot_kasbon', 'pot_lain', 'pot_bpjs_kes', 'pot_bpjs_tk', 'pot_pph21', mode='after')
    @classmethod
    def prevent_negative_money(cls, v):
        if v is not None and v < 0:
            raise ValueError("Nilai komponen upah tidak boleh negatif")
        return v

class UpahBody(StrictBaseModel):
    tanggal: str; no_dokumen: Optional[str] = None; group_id: int; cost_center: str
    tgl_mulai: str; tgl_akhir: str; keterangan: Optional[str] = ''
    # [REFACTOR] Single Source of Truth: Pydantic mengunci default tipe_upah secara tegas
    # [OVERRIDE FROZEN FUNCTION: UpahBody — T-04 K-07 Hapus field siluman payment_method_kode]
    tipe_upah: str = 'HARIAN'
    status: str = 'Posted'
    payment_status: Optional[str] = 'Unpaid'
    journal_ref_posting_kode: Optional[str] = None
    journal_ref_payment_kode: Optional[str] = None
    anchor_1: Optional[str] = None
    anchor_2: Optional[str] = None
    lines: List[UpahLine]

class GajiLine(StrictBaseModel):
    employee_kode: str; employee_nama: Optional[str] = ''; gaji_pokok: Decimal = from_sen(0); tunj_jabatan: Decimal = from_sen(0)
    tunj_makan_standar: Decimal = from_sen(0); tunj_transport_standar: Decimal = from_sen(0)
    tunj_makan: Decimal = from_sen(0); tunj_transport: Decimal = from_sen(0)
    lembur: Decimal = from_sen(0); tunj_lain: Decimal = from_sen(0)
    tunj_lain_ket: Optional[str] = ''; pot_bpjs_kes: Decimal = from_sen(0)
    pot_bpjs_tk: Decimal = from_sen(0); pot_pph21: Decimal = from_sen(0)
    pot_kasbon: Decimal = from_sen(0); pot_lain: Decimal = from_sen(0)
    pot_lain_ket: Optional[str] = ''; hari_kerja: float = 0.0
    lembur_jam: float = 0.0; hari_kerja_aktual: float = 0.0
    pot_bpjs_tk_jht: Decimal = from_sen(0); pot_bpjs_tk_jp: Decimal = from_sen(0)

    @field_validator('gaji_pokok', 'tunj_jabatan', 'tunj_makan_standar', 'tunj_transport_standar', 'tunj_makan', 'tunj_transport', 'lembur', 'tunj_lain', 'pot_bpjs_kes', 'pot_bpjs_tk', 'pot_pph21', 'pot_kasbon', 'pot_lain', 'hari_kerja', 'lembur_jam', 'hari_kerja_aktual', 'pot_bpjs_tk_jht', 'pot_bpjs_tk_jp', mode='after')
    @classmethod
    def prevent_negative_money(cls, v):
        if v is not None and v < 0:
            raise ValueError("Nilai komponen gaji tidak boleh negatif")
        return v

class GajiBody(StrictBaseModel):
    periode: str; tanggal: str; no_dokumen: Optional[str] = None; keterangan: Optional[str] = ''
    # [OVERRIDE FROZEN FUNCTION: GajiBody — T-04 K-07 Hapus field siluman payment_method_kode]
    status: str = 'Posted'
    payment_status: Optional[str] = 'Unpaid'
    journal_ref_posting_kode: Optional[str] = None
    journal_ref_payment_kode: Optional[str] = None
    anchor_1: Optional[str] = None
    anchor_2: Optional[str] = None
    branch_id: Optional[int] = 0
    weekly_kodes: Optional[List[str]] = []
    lines: List[GajiLine]

class AddWorkerBody(StrictBaseModel):
    worker_kode: str

class KasbonBody(StrictBaseModel):
    tanggal: str; no_dokumen: Optional[str] = None; tipe: str
    worker_kode: Optional[str] = None; employee_kode: Optional[str] = None
    vendor_kode: Optional[str] = None; nama_penerima: Optional[str] = ''
    cost_center: Optional[str] = None; nominal: Decimal; keterangan: Optional[str] = ''
    jatuh_tempo: Optional[str] = ''; ref_bank_index: Optional[str] = ''
    payment_method_kode: str
    bank_account_kode: Optional[str] = None
    sumber_dana_kode: Optional[str] = None
    is_direct_disburse: bool = False

    @field_validator('cost_center', 'ref_bank_index', 'worker_kode', 'employee_kode', 'vendor_kode', 'bank_account_kode', 'sumber_dana_kode', mode='before')
    @classmethod
    def empty_reference_to_none(cls, v):
        return None if v == '' else v

    @field_validator('nominal', mode='after')
    @classmethod
    def prevent_negative_money(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Nominal kasbon harus lebih besar dari nol")
        return v

    @model_validator(mode='after')
    def validate_bank_for_transfer(self):
        if self.payment_method_kode == 'TRANSFER' and not self.bank_account_kode:
            raise ValueError("Untuk metode TRANSFER, rekening bank sumber (bank_account_kode) wajib dipilih.")
        return self

class KasbonDisburseBody(StrictBaseModel):
    tanggal: Optional[str] = None
    payment_method_kode: Optional[str] = None
    bank_account_kode: Optional[str] = None
    sumber_dana_kode: Optional[str] = None

    @field_validator('bank_account_kode', 'sumber_dana_kode', mode='before')
    @classmethod
    def empty_reference_to_none(cls, v):
        return None if v == '' else v

class PelunasanBody(StrictBaseModel):
    kasbon_kode: str; tanggal: str; nominal: Decimal; sumber: Optional[str] = ''
    ref_dokumen: Optional[str] = ''; keterangan: Optional[str] = ''
    payment_method_kode: str
    bank_account_kode: Optional[str] = None

    @field_validator('bank_account_kode', mode='before')
    @classmethod
    def empty_reference_to_none(cls, v):
        return None if v == '' else v

    @field_validator('nominal', mode='after')
    @classmethod
    def prevent_negative_money(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Nominal pelunasan harus lebih besar dari nol")
        return v

    @model_validator(mode='after')
    def validate_bank_for_transfer(self):
        if self.payment_method_kode == 'TRANSFER' and not self.bank_account_kode:
            raise ValueError("Untuk metode TRANSFER, rekening bank sumber (bank_account_kode) wajib dipilih.")
        return self

class ReimbursBody(StrictBaseModel):
    kasbon_kode: str; tanggal: str; nominal: Decimal; coa_beban: str
    ref_dokumen: Optional[str] = ''; keterangan: Optional[str] = ''

    @field_validator('nominal', mode='after')
    @classmethod
    def prevent_negative_money(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Nominal reimburs harus lebih besar dari nol")
        return v

class GajiMingguanLine(StrictBaseModel):
    employee_kode: str; hari_masuk: float = 0.0
    insentif_harian: Decimal = from_sen(0); bbm_parkir: Decimal = from_sen(0)
    lembur_jam: float = 0.0; lembur_rate: Decimal = from_sen(0)
    pot_kasbon: Decimal = from_sen(0); pot_lain: Decimal = from_sen(0)
    pot_lain_ket: Optional[str] = ''

    @field_validator('hari_masuk', 'insentif_harian', 'bbm_parkir', 'lembur_jam', 'lembur_rate', 'pot_kasbon', 'pot_lain', mode='after')
    @classmethod
    def prevent_negative_money(cls, v):
        if v is not None and v < 0:
            raise ValueError("Nilai komponen gaji mingguan tidak boleh negatif")
        return v

class GajiMingguanBody(StrictBaseModel):
    minggu_ke: str; tgl_mulai: str; tgl_akhir: str; tanggal: str
    no_dokumen: Optional[str] = None; keterangan: Optional[str] = ''
    # [OVERRIDE FROZEN FUNCTION: GajiMingguanBody — T-04 K-07 Hapus field siluman payment_method_kode]
    status: str = 'Posted'
    payment_status: Optional[str] = 'Unpaid'
    journal_ref_posting_kode: Optional[str] = None
    journal_ref_payment_kode: Optional[str] = None
    anchor_1: Optional[str] = None
    anchor_2: Optional[str] = None
    lines: List[GajiMingguanLine]

# ── Upload Foto ────────────────────────────────────────────────────────────────
@router.post("/upload-foto")
async def upload_foto(file: UploadFile = File(...)):
    content = await file.read()
    ext = validate_safe_image_upload(file.filename or "", content, max_bytes=5 * 1024 * 1024)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    fname = f"{uuid.uuid4()}.{ext}"
    with open(os.path.join(UPLOAD_DIR, fname), 'wb') as f:
        f.write(content)
    return {"filename": fname, "url": f"/uploads/{fname}"}

# ── Directory Access Helper (T-06 K-09 Override) ───────────────────────────────
_DIRECTORY_FALLBACK_MODULES = ("kasbon", "purchase", "fixed_asset", "reports")


def _resolve_personnel_directory_access(c, user: dict) -> str:
    """
    Menentukan tingkat akses daftar karyawan/tukang:
    - Blokir Mandor Lapangan (403)
    - 'full' jika reserved role atau payroll.can_view=1 (modul aktif)
    - 'directory' (hanya field identitas non-PII/non-gaji) jika punya can_view
      pada salah satu dari ('kasbon', 'purchase', 'fixed_asset', 'reports')
    - Selain itu 403.
    """
    if is_field_mandor_user(user):
        raise HTTPException(
            status_code=403,
            detail="Akses Ditolak: Akun lapangan hanya berwenang mengakses Portal Lapangan.",
        )
    from core.permissions import is_reserved_role, get_effective_matrix

    role = (user.get("role") or "").strip() if isinstance(user, dict) else ""
    if is_reserved_role(role):
        return "full"

    matrix = get_effective_matrix(c, user)
    if matrix == "*":
        return "full"
    if not isinstance(matrix, dict):
        raise HTTPException(status_code=403, detail="Akses Ditolak: Tidak memiliki izin melihat data personel.")

    check_keys = ("payroll",) + _DIRECTORY_FALLBACK_MODULES
    placeholders = ",".join("?" for _ in check_keys)
    active_keys = {
        r["module_key"]
        for r in c.execute(
            f"SELECT module_key FROM module_registry WHERE module_key IN ({placeholders}) AND is_active = 1",
            check_keys,
        ).fetchall()
    }
    if "payroll" in active_keys and (matrix.get("payroll") or {}).get("can_view"):
        return "full"
    for k in _DIRECTORY_FALLBACK_MODULES:
        if k in active_keys and (matrix.get(k) or {}).get("can_view"):
            return "directory"
    raise HTTPException(status_code=403, detail="Akses Ditolak: Tidak memiliki izin melihat daftar personel.")


# [OVERRIDE FROZEN SECTION — T-17 K-21: Ekstrak actor fail-closed untuk audit deactivate/reactivate]
def _extract_actor(user: dict) -> str:
    actor = (user.get("username") or "").strip() if isinstance(user, dict) else ""
    if not actor:
        raise HTTPException(401, "Identitas pengguna tidak valid")
    return actor


# ── Workers ────────────────────────────────────────────────────────────────────
@router.get("/workers")
def get_workers(keahlian: Optional[str] = None, active_only: int = 1, user: dict = Depends(get_current_user)):
    with db() as c:
        access = _resolve_personnel_directory_access(c, user)
        data = worker_svc.WorkerService.get_workers(c, keahlian, active_only)
        if access == "directory":
            return [
                {
                    "id": r.get("id"),
                    "kode": r.get("kode"),
                    "nama": r.get("nama"),
                    "keahlian": r.get("keahlian"),
                    "is_active": r.get("is_active"),
                    "branch_id": r.get("branch_id"),
                }
                for r in data
            ]
        return data

@router.get("/workers/keahlian-list")
def get_keahlian_list():
    with db() as c: return worker_svc.WorkerService.get_keahlian_list(c)

@router.get("/workers/{kode}")
def get_worker(kode: str):
    with db() as c: return worker_svc.WorkerService.get_worker(c, kode)

@router.post("/workers")
def post_worker(b: WorkerBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return worker_svc.WorkerService.post_worker(c, b, actor=actor)

@router.put("/workers/{kode}")
def put_worker(kode: str, b: WorkerBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return worker_svc.WorkerService.put_worker(c, kode, b, actor=actor)

@router.patch("/workers/{kode}/foto")
def update_worker_foto(kode: str, foto: FotoBody):
    with db() as c: return worker_svc.WorkerService.update_worker_foto(c, kode, foto.foto_ktp)

# [OVERRIDE FROZEN SECTION — T-17 K-21: Guard actor & audit trail deactivate/reactivate worker]
@router.delete("/workers/{kode}")
def deactivate_worker(kode: str, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return worker_svc.WorkerService.deactivate_worker(c, kode, actor=actor)

@router.put("/workers/{kode}/reactivate")
def reactivate_worker(kode: str, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return worker_svc.WorkerService.reactivate_worker(c, kode, actor=actor)

# ── Labor Groups ───────────────────────────────────────────────────────────────
@router.get("/groups")
def get_groups():
    with db() as c: return group_svc.GroupService.get_groups(c)

@router.post("/groups")
def post_group(b: GroupBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return group_svc.GroupService.post_group(c, b, actor=actor)

@router.put("/groups/{kode}")
def put_group(kode: str, b: GroupBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return group_svc.GroupService.put_group(c, kode, b, actor=actor)

@router.delete("/groups/{kode}")
def deactivate_group(kode: str, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return group_svc.GroupService.deactivate_group(c, kode, actor=actor)

# ── Labor Members ──────────────────────────────────────────────────────────────
@router.get("/members")
def get_members(group_kode: Optional[str] = None):
    with db() as c: return member_svc.MemberService.get_members(c, group_kode)

@router.post("/members")
def post_member(b: MemberBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return member_svc.MemberService.post_member(c, b, actor=actor)

@router.post("/groups/{group_kode}/add-worker")
def add_worker_to_group(group_kode: str, body: AddWorkerBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return member_svc.MemberService.add_worker_to_group(c, group_kode, body, actor=actor)

@router.put("/members/{id}")
def put_member(id: int, b: MemberBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return member_svc.MemberService.put_member(c, id, b, actor=actor)

@router.patch("/members/{id}/foto")
def update_member_foto(id: int, foto: FotoBody, user: dict = Depends(get_current_user)):
    with db() as c: return member_svc.MemberService.update_member_foto(c, id, foto.foto_ktp)

@router.delete("/groups/{group_kode}/members/{worker_kode}")
def deactivate_member(group_kode: str, worker_kode: str, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return member_svc.MemberService.deactivate_member(c, group_kode, worker_kode, actor=actor)

# ── Employees ──────────────────────────────────────────────────────────────────
# [OVERRIDE FROZEN SECTION — T-17 K-21: Teruskan active_only & guard actor deactivate/reactivate employee]
@router.get("/employees")
def get_employees(active_only: int = 1, user: dict = Depends(get_current_user)):
    with db() as c:
        access = _resolve_personnel_directory_access(c, user)
        data = employee_svc.EmployeeService.get_employees(c, active_only)
        if access == "directory":
            return [
                {
                    "id": r.get("id"),
                    "kode": r.get("kode"),
                    "nama": r.get("nama"),
                    "jabatan": r.get("jabatan"),
                    "divisi": r.get("divisi"),
                    "is_active": r.get("is_active"),
                    "branch_id": r.get("branch_id"),
                }
                for r in data
            ]
        return data

@router.post("/employees")
def post_employee(b: EmployeeBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return employee_svc.EmployeeService.post_employee(c, b, actor=actor)

@router.put("/employees/{kode}")
def put_employee(kode: str, b: EmployeeBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return employee_svc.EmployeeService.put_employee(c, kode, b, actor=actor)

@router.patch("/employees/{kode}/foto")
def update_employee_foto(kode: str, foto: FotoBody):
    with db() as c: return employee_svc.EmployeeService.update_employee_foto(c, kode, foto.foto_ktp)

@router.delete("/employees/{kode}")
def deactivate_employee(kode: str, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return employee_svc.EmployeeService.deactivate_employee(c, kode, actor=actor)

@router.put("/employees/{kode}/reactivate")
def reactivate_employee(kode: str, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c: return employee_svc.EmployeeService.reactivate_employee(c, kode, actor=actor)

# ── Upah Lapangan ──────────────────────────────────────────────────────────────
@router.get("/upah")
def get_upah(group_id: Optional[int] = None, cost_center: Optional[str] = None,
             from_date: Optional[str] = None, to_date: Optional[str] = None, limit: int = 50):
    with db() as c: return upah_svc.UpahService.get_upah(c, group_id, cost_center, from_date, to_date, limit)

@router.get("/upah/{kode}")
def get_upah_detail(kode: str):
    with db() as c: return upah_svc.UpahService.get_upah_detail(c, kode)

@router.post("/upah/calculate")
def calculate_upah_draft(b: UpahBody):
    with db() as c: return upah_svc.UpahService.calculate_upah(c, b)

@router.post("/upah")
def post_upah(b: UpahBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        def _do_action():
            from core.utils import check_period_lock
            if b.status != 'Draft':
                check_period_lock(c, b.tanggal)
            return upah_svc.UpahService.post_upah(c, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

# [OVERRIDE FROZEN FUNCTION: del_upah — V-06 Zero-Trust Actor Identity Injection]
@router.delete("/upah/{kode}")
def del_upah(kode: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else "system"
    with db() as c: return upah_svc.UpahService.del_upah(c, kode, actor=actor)

@router.put("/upah/{kode}")
def put_upah(kode: str, b: UpahBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        def _do_action():
            from core.utils import check_period_lock
            if b.status != 'Draft':
                check_period_lock(c, b.tanggal)
            return upah_svc.UpahService.put_upah(c, kode, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

# ══════════════════════════════════════════════════════════════════════════════
# [AI CONTEXT] ACTIVE DATABASE TABLES FOR UPAH (TUKANG)
# MASTER REFERENCE: workers, labor_members
# TRANSACTION HEADER: upah_header
# TRANSACTION LINES: upah_lines
# ══════════════════════════════════════════════════════════════════════════════
# ── Gaji Kantor ────────────────────────────────────────────────────────────────
@router.get("/gaji")
def get_gaji(limit: int = 24):
    with db() as c: return gaji_svc.GajiService.get_gaji(c, limit)

@router.get("/gaji/draft")
def get_gaji_draft(periode: str):
    with db() as c: return gaji_svc.GajiService.generate_draft_gaji(c, periode)

@router.post("/gaji/calculate")
def calculate_gaji_draft(b: GajiBody):
    with db() as c: return gaji_svc.GajiService.calculate_draft_gaji(c, b)

@router.post("/gaji")
def post_gaji(b: GajiBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        def _do_action():
            from core.utils import check_period_lock
            if b.status != 'Draft':
                check_period_lock(c, b.tanggal)
            return gaji_svc.GajiService.post_gaji(c, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

# [OVERRIDE FROZEN FUNCTION: del_gaji — V-06 Zero-Trust Actor Identity Injection]
@router.delete("/gaji/{kode}")
def del_gaji(kode: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else "system"
    with db() as c: return gaji_svc.GajiService.del_gaji(c, kode, actor=actor)

@router.put("/gaji/{kode}")
def put_gaji(kode: str, b: GajiBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        def _do_action():
            from core.utils import check_period_lock
            if b.status != 'Draft':
                check_period_lock(c, b.tanggal)
            return gaji_svc.GajiService.put_gaji(c, kode, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

# ── Kasbon ─────────────────────────────────────────────────────────────────────
@router.get("/kasbon")
def get_kasbon(tipe: Optional[str] = None,
               status: Optional[str] = None,
               from_date: Optional[str] = None, to_date: Optional[str] = None):
    with db() as c:
        return kasbon_svc.KasbonService.get_kasbon(
            c,
            tipe=tipe,
            status=status,
            from_date=from_date,
            to_date=to_date,
        )

# [OVERRIDE FROZEN FUNCTION: post_kasbon, put_kasbon, disburse_kasbon, post_pelunasan, post_pelunasan_reimb, del_kasbon — TASK 9 Idempotency & User Actor Audit]
@router.post("/kasbon")
def post_kasbon(b: KasbonBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c: 
        def _do_action():
            from core.utils import check_period_lock, _require_iso_date
            if getattr(b, "is_direct_disburse", False):
                check_period_lock(c, b.tanggal)
            else:
                _require_iso_date(b.tanggal)
            return kasbon_svc.KasbonService.post_kasbon(c, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.put("/kasbon/{kode}")
def put_kasbon(kode: str, b: KasbonBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        def _do_action():
            return kasbon_svc.KasbonService.put_kasbon(c, kode, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.post("/kasbon/{kode}/disburse")
def disburse_kasbon(kode: str, b: Optional[KasbonDisburseBody] = None, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        def _do_action():
            return kasbon_svc.KasbonService.disburse_kasbon(c, kode, b=b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.post("/kasbon-lunas")
def post_pelunasan(b: PelunasanBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c: 
        def _do_action():
            from core.utils import check_period_lock
            check_period_lock(c, b.tanggal)
            return kasbon_svc.KasbonService.post_pelunasan(c, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.post("/kasbon-lunas-reimb")
def post_pelunasan_reimb(b: ReimbursBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c: 
        def _do_action():
            from core.utils import check_period_lock
            check_period_lock(c, b.tanggal)
            return kasbon_svc.KasbonService.post_pelunasan_reimb(c, b, actor=actor)
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.delete("/kasbon/{kode}")
def del_kasbon(kode: str, request: Request, user: dict = Depends(get_current_user)):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        return kasbon_svc.KasbonService.del_kasbon(c, kode, actor=actor)

# ══════════════════════════════════════════════════════════════════════════════
# [AI CONTEXT] ACTIVE DATABASE TABLES FOR GAJI MINGGUAN
# MASTER REFERENCE: employees (NOT workers)
# TRANSACTION HEADER: gaji_mingguan_header
# TRANSACTION LINES: gaji_mingguan_lines
# ══════════════════════════════════════════════════════════════════════════════
# ── Gaji Mingguan ──────────────────────────────────────────────────────────────
@router.get("/gaji-mingguan")
def get_gaji_mingguan(limit: int = 24):
    with db() as c: return gaji_mingguan_svc.GajiMingguanService.get_gaji_mingguan(c, limit)

@router.get("/gaji-mingguan/consolidatable")
def get_gaji_mingguan_consolidatable():
    from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
    with db() as c: return GajiMingguanRepository.get_consolidatable_headers(c)

@router.post("/gaji-mingguan")
def post_gaji_mingguan(b: GajiMingguanBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    with db() as c:
        def _do_action():
            from core.utils import check_period_lock
            if b.status != 'Draft':
                check_period_lock(c, b.tanggal)
            return gaji_mingguan_svc.GajiMingguanService.post_gaji_mingguan(c, b, user["username"])
        return ensure_idempotency(c, idempotency_key, _do_action)

# [OVERRIDE FROZEN FUNCTION: del_gaji_mingguan — V-06 Zero-Trust Actor Identity Injection]
@router.delete("/gaji-mingguan/{kode}")
def del_gaji_mingguan(kode: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else "system"
    with db() as c: return gaji_mingguan_svc.GajiMingguanService.del_gaji_mingguan(c, kode, actor=actor)

@router.put("/gaji-mingguan/{kode}")
def put_gaji_mingguan(kode: str, b: GajiMingguanBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    with db() as c:
        def _do_action():
            from core.utils import check_period_lock
            if b.status != 'Draft':
                check_period_lock(c, b.tanggal)
            return gaji_mingguan_svc.GajiMingguanService.put_gaji_mingguan(c, kode, b, user["username"])
        return ensure_idempotency(c, idempotency_key, _do_action)

# ── Laporan Payroll ────────────────────────────────────────────────────────────
@router.get("/reports/upah-per-grup")
def rep_upah_per_grup(from_date: Optional[str] = None, to_date: Optional[str] = None,
                       cost_center: Optional[str] = None, group_id: Optional[int] = None):
    with db() as c: return report_svc.ReportService.rep_upah_per_grup(c, from_date, to_date, cost_center, group_id)

@router.get("/reports/upah-detail")
def rep_upah_detail(from_date: Optional[str] = None, to_date: Optional[str] = None,
                    cost_center: Optional[str] = None, group_id: Optional[int] = None):
    with db() as c: return report_svc.ReportService.rep_upah_detail(c, from_date, to_date, cost_center, group_id)

@router.get("/reports/upah-per-proyek")
def rep_upah_per_proyek(from_date: Optional[str] = None, to_date: Optional[str] = None,
                        cost_center: Optional[str] = None, group_id: Optional[int] = None,
                        detail: bool = False):
    with db() as c: return report_svc.ReportService.rep_upah_per_proyek(c, from_date, to_date, cost_center, group_id, detail)

@router.get("/reports/histori-individu")
def rep_histori(worker_kode: Optional[str] = None, employee_kode: Optional[str] = None,
                from_date: Optional[str] = None, to_date: Optional[str] = None):
    with db() as c: return report_svc.ReportService.rep_histori(c, worker_kode, employee_kode, from_date, to_date)

@router.get("/reports/kasbon-outstanding")
def rep_kasbon_outstanding():
    with db() as c: return report_svc.ReportService.rep_kasbon_outstanding(c)

@router.get("/reports/biaya-tk-proyek")
def rep_biaya_tk(from_date: str = Query(...), to_date: str = Query(...)):
    with db() as c: return report_svc.ReportService.rep_biaya_tk(c, from_date, to_date)


# GET /api/payroll/reports/kasbon — Laporan Ringkasan Kasbon (JSON)
@router.get("/reports/kasbon")
def get_kasbon_report_json(
    employee_kode: Optional[str] = None,
    worker_kode: Optional[str] = None,
    cost_center: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None
):
    with db() as c:
        raw_rows = report_svc.ReportService.rep_kasbon_report(
            c,
            employee_kode=employee_kode,
            worker_kode=worker_kode,
            cost_center=cost_center,
            status=status,
            from_date=from_date,
            to_date=to_date
        )
        
        results = []
        for r in raw_rows:
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 11] FIX
            # KeyError 'no_dokumen': mapping legacy per-DOKUMEN diganti ke model
            # per-ORANG (DBV-76+, "Saldo kasbon fungible per orang dan cabang,
            # bukan per dokumen" — lihat ReportRepository.kasbon_outstanding).
            # Kontrak test payroll_report_outputs: source_kode/person_kode/
            # saldo_outstanding (Decimal), TANPA no_dokumen & nominal.
            results.append({
                "tipe": r["tipe"],
                "source_kode": r["source_kode"],
                "person_kode": r["person_kode"],
                "nama": r["nama"],
                "sisa": from_sen(r["sisa"]),
                "cost_center": r.get("cost_center") or "",
                "keterangan": r.get("keterangan") or "",
                "status": r.get("current_status"),
                "saldo_outstanding": from_sen(r["sisa"]),
                "as_of_date": r.get("as_of_date") or "",
            })
        return results


# GET /api/payroll/reports/kasbon/export — Laporan Ekspor Kasbon
from openpyxl import Workbook
from openpyxl.styles import Alignment
from core.utils.excel_helper import sh, sd, aw, buf_response
from datetime import datetime

# [OVERRIDE FROZEN FUNCTION: export_kasbon_report]
@router.get("/reports/kasbon/export")
def export_kasbon_report(
    employee_kode: Optional[str] = None,
    worker_kode: Optional[str] = None,
    cost_center: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None
):
    with db() as c:
        raw_rows = report_svc.ReportService.rep_kasbon_report(
            c,
            employee_kode=employee_kode,
            worker_kode=worker_kode,
            cost_center=cost_center,
            status=status,
            from_date=from_date,
            to_date=to_date
        )
        
        wb = Workbook()
        ws = wb.active
        ws.title = "Laporan Kasbon"
        
        headers = ["Kode Referensi", "ID Personel", "Nama Penerima", "Tipe", "Saldo Outstanding", "Cost Center", "Keterangan", "Status"]
        sh(ws, 1, headers)
        
        row_idx = 2
        for r in raw_rows:
            sisa_val = from_sen(r.get('saldo_outstanding', r.get('sisa', 0)))
            
            vals = [
                r.get('source_kode', ''),
                r.get('person_kode', ''),
                r.get('nama', ''),
                r.get('tipe', ''),
                int(sisa_val),
                r.get('cost_center', '') or '',
                r.get('keterangan', '') or '',
                r.get('current_status', 'OUTSTANDING')
            ]
            sd(ws, row_idx, vals, alt=(row_idx % 2 == 1))
            
            # Format column: Saldo Outstanding (5)
            ws.cell(row=row_idx, column=5).number_format = '#,##0'
            ws.cell(row=row_idx, column=5).alignment = Alignment(horizontal="right")
                
            row_idx += 1
            
        aw(ws)
        return buf_response(wb, f"laporan_kasbon_{datetime.now().strftime('%Y%m%d')}.xlsx")

