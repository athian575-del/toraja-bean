from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, field_validator, model_validator

from core.audit_service import write_audit
from core.auth import get_current_user
from core.db_adapter import db
from core.idempotency import ensure_idempotency
from core.settings import assert_asset_coa, get_current_branch_id, get_head_branch_id
from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository as Repo
from payroll.services.payroll_payment_service import PayrollPaymentService

router = APIRouter(prefix="/api/payroll", tags=["payroll-payments"])


class PayrollPaymentLineBody(BaseModel):
    gaji_header_kode: Optional[str] = None
    upah_header_kode: Optional[str] = None
    gaji_mingguan_header_kode: Optional[str] = None
    line_id: int
    nominal: Decimal
    keterangan: str = ''

    @model_validator(mode='after')
    def exactly_one_target(self):
        if sum(bool(x) for x in (self.gaji_header_kode, self.upah_header_kode, self.gaji_mingguan_header_kode)) != 1:
            raise ValueError('Tepat satu target payroll harus diisi.')
        return self

    @field_validator('nominal')
    @classmethod
    def positive(cls, value):
        if value <= 0:
            raise ValueError('Nominal harus lebih besar dari nol.')
        return value


class PayrollPaymentBody(BaseModel):
    tanggal: str
    sumber_dana_kode: str
    penerima_worker_kode: Optional[str] = None
    penerima_employee_kode: Optional[str] = None
    payment_method_kode: str
    bank_account_kode: Optional[str] = None
    no_ref_eksternal: str = ''
    keterangan: str = ''
    lines: List[PayrollPaymentLineBody]

    @model_validator(mode='before')
    @classmethod
    def reject_legacy_amount(cls, data):
        if isinstance(data, dict) and data.get('bank_account_id') is not None:
            raise ValueError("Gunakan bank_account_kode, bukan bank_account_id.")
        return data


class SumberDanaBody(BaseModel):
    kode: str
    nama: str
    jenis: str
    coa_kode: str
    bank_account_kode: Optional[str] = None
    is_active: int = 1

    @field_validator('kode', 'nama', 'coa_kode')
    @classmethod
    def non_empty(cls, value):
        cleaned = (value or '').strip()
        if not cleaned:
            raise ValueError('Field wajib diisi.')
        return cleaned

    @field_validator('bank_account_kode')
    @classmethod
    def clean_bank_kode(cls, value):
        cleaned = (value or '').strip()
        return cleaned or None

    @field_validator('jenis')
    @classmethod
    def valid_jenis(cls, value):
        value = value.upper()
        if value not in {'CASH', 'BANK', 'EWALLET', 'GIRO_CLEARING'}:
            raise ValueError('Jenis sumber dana tidak valid.')
        return value

    @field_validator('is_active')
    @classmethod
    def valid_is_active(cls, value):
        if int(value) not in (0, 1):
            raise ValueError('is_active harus bernilai 0 atau 1.')
        return int(value)


class BankMatchBody(BaseModel):
    statement_index_id: str


@router.get('/payables')
def get_payables(
    tipe: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    from fastapi.params import Param
    if isinstance(tipe, Param):
        tipe = tipe.default
    with db() as c:
        return PayrollPaymentService.list_payables(c, tipe, limit=limit, offset=offset)


@router.get('/payments')
def get_payments(
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    with db() as c:
        return PayrollPaymentService.list_payments(c, limit=limit, offset=offset)


@router.get('/payments/{kode}')
def get_payment(kode: str):
    with db() as c:
        return PayrollPaymentService.get_payment(c, kode)


def _extract_actor(user: dict) -> str:
    actor = (user.get("username") or user.get("user_id") or "").strip()
    if not actor:
        raise HTTPException(401, "Identitas operator sesi tidak valid.")
    return actor


@router.post('/payments')
def create_payment(body: PayrollPaymentBody, idempotency_key: Optional[str] = Header(None, alias='Idempotency-Key'), user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c:
        return ensure_idempotency(c, idempotency_key, lambda: PayrollPaymentService.create_draft(c, body, actor))


@router.post('/payments/create-and-post')
def create_and_post_payment(body: PayrollPaymentBody, idempotency_key: Optional[str] = Header(None, alias='Idempotency-Key'), user: dict = Depends(get_current_user)):
    """[PAY-13] Shortcut atomik: Buat draft lalu langsung posting dalam 1 transaksi.
    Mendukung tombol 'Simpan & Posting' di frontend — kas/bank langsung berkurang
    tanpa pengguna harus menemukan baris di tabel dan menekan Post secara manual.
    """
    actor = _extract_actor(user)
    with db() as c:
        return ensure_idempotency(c, idempotency_key, lambda: PayrollPaymentService.create_and_post(c, body, actor))



@router.put('/payments/{kode}')
def replace_payment_draft(kode: str, body: PayrollPaymentBody, idempotency_key: Optional[str] = Header(None, alias='Idempotency-Key'), user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c:
        return ensure_idempotency(c, idempotency_key, lambda: PayrollPaymentService.replace_draft(c, kode, body, actor))


@router.post('/payments/{kode}/post')
def post_payment(kode: str, idempotency_key: Optional[str] = Header(None, alias='Idempotency-Key'), user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c:
        return ensure_idempotency(c, idempotency_key, lambda: PayrollPaymentService.post(c, kode, actor))


@router.post('/payments/{kode}/void')
def void_payment(kode: str, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c:
        return PayrollPaymentService.void(c, kode, actor)


@router.post('/payments/{kode}/match-bank')
def match_payment_bank(kode: str, body: BankMatchBody):
    with db() as c:
        return PayrollPaymentService.match_bank(c, kode, body.statement_index_id)


@router.get('/sumber-dana')
def list_sumber_dana(include_inactive: bool = Query(False)):
    with db() as c:
        return Repo.list_sources(
            c,
            get_current_branch_id(c),
            get_head_branch_id(c),
            include_inactive=include_inactive,
        )


def _assert_master_authority(c):
    if get_current_branch_id(c) != get_head_branch_id(c):
        raise HTTPException(403, 'Master sumber dana hanya dapat dikelola oleh PUSAT.')


def _validate_sumber_dana_body(c, body: SumberDanaBody):
    forbid_anchors = ()
    if body.jenis == 'CASH':
        forbid_anchors = ('ROLE_BANK_ACCOUNT', 'ROLE_CLEARING_BANK')
    elif body.jenis == 'BANK':
        forbid_anchors = ('ROLE_CASH_PHYSICAL',)

    assert_asset_coa(
        c,
        body.coa_kode,
        'COA sumber dana',
        forbid_anchors=forbid_anchors,
    )
    if body.jenis in {'BANK', 'EWALLET'} and not body.bank_account_kode:
        raise HTTPException(400, 'BANK/EWALLET membutuhkan bank_account_kode.')
    if body.jenis == 'CASH' and body.bank_account_kode:
        raise HTTPException(400, 'CASH tidak boleh memiliki bank_account_kode.')
    if body.bank_account_kode:
        bank = c.execute(
            "SELECT kode, coa_kode, is_active FROM bank_accounts WHERE kode=?",
            (body.bank_account_kode,),
        ).fetchone()
        if not bank or not bank['is_active']:
            raise HTTPException(
                400,
                f"Rekening bank '{body.bank_account_kode}' tidak ditemukan atau tidak aktif.",
            )
        if bank['coa_kode'] != body.coa_kode:
            raise HTTPException(
                400,
                f"COA sumber dana ({body.coa_kode}) harus sama dengan COA rekening bank '{bank['kode']}' ({bank['coa_kode']}).",
            )


@router.post('/sumber-dana')
def create_sumber_dana(body: SumberDanaBody, user: dict = Depends(get_current_user)):
    actor = _extract_actor(user)
    with db() as c:
        _assert_master_authority(c)
        _validate_sumber_dana_body(c, body)
        branch_id = get_head_branch_id(c)
        try:
            c.execute(
                "INSERT INTO sumber_dana(kode,nama,jenis,coa_kode,bank_account_kode,is_active,branch_id,created_by) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (body.kode, body.nama, body.jenis, body.coa_kode, body.bank_account_kode, body.is_active, branch_id, actor),
            )
        except c.integrity_error():
            raise HTTPException(400, f"Kode sumber dana '{body.kode}' sudah terdaftar.")
        write_audit(c, 'sumber_dana', body.kode, 'INSERT', None, body.model_dump(), actor)
        return Repo.get_source(c, body.kode)


@router.put('/sumber-dana/{kode}')
def update_sumber_dana(kode: str, body: SumberDanaBody, user: dict = Depends(get_current_user)):
    if kode != body.kode:
        raise HTTPException(400, 'Kode sumber dana tidak boleh diubah.')
    actor = _extract_actor(user)
    with db() as c:
        _assert_master_authority(c)
        old = Repo.get_source(c, kode)
        if not old:
            raise HTTPException(404, 'Sumber dana tidak ditemukan.')
        _validate_sumber_dana_body(c, body)
        c.execute(
            "UPDATE sumber_dana SET nama=?,jenis=?,coa_kode=?,bank_account_kode=?,is_active=?,updated_at=CURRENT_TIMESTAMP,updated_by=? WHERE kode=?",
            (body.nama, body.jenis, body.coa_kode, body.bank_account_kode, body.is_active, actor, kode),
        )
        write_audit(c, 'sumber_dana', kode, 'UPDATE', old, body.model_dump(), actor)
        return Repo.get_source(c, kode)


@router.get('/kasbon-mutasi')
def get_kasbon_mutasi(
    person_type: str,
    person_kode: str,
    as_of_date: Optional[str] = Query(None, description="Batas tanggal evaluasi (YYYY-MM-DD)")
):
    with db() as c:
        from payroll.services.kasbon_service import KasbonService
        return KasbonService.get_mutasi(c, person_type=person_type, person_kode=person_kode, as_of_date=as_of_date)


@router.get('/reports/owner-summary')
def get_owner_payroll_summary(
    year: Optional[int] = Query(None, description="Tahun evaluasi (YYYY)"),
    month: Optional[int] = Query(None, description="Bulan evaluasi (1-12)"),
    from_date: Optional[str] = Query(None, description="Batas awal tanggal kustom (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="Batas akhir tanggal kustom (YYYY-MM-DD)")
):
    with db() as c:
        from payroll.services.owner_payroll_summary_service import OwnerPayrollSummaryService
        return OwnerPayrollSummaryService.get_summary(c, year=year, month=month, from_date=from_date, to_date=to_date)


@router.get('/reports/project-labor-analysis')
def get_project_labor_analysis(
    cost_center: Optional[str] = Query(None, description="Kode Cost Center / Proyek spesifik"),
    year: Optional[int] = Query(None, description="Tahun evaluasi (YYYY)"),
    month: Optional[int] = Query(None, description="Bulan evaluasi (1-12)"),
    from_date: Optional[str] = Query(None, description="Batas awal tanggal kustom (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="Batas akhir tanggal kustom (YYYY-MM-DD)")
):
    with db() as c:
        from payroll.services.project_labor_report_service import ProjectLaborReportService
        return ProjectLaborReportService.get_analysis(
            c,
            cost_center_kode=cost_center,
            year=year,
            month=month,
            from_date=from_date,
            to_date=to_date
        )


@router.get('/reports/project-labor-matrix')
def get_project_labor_matrix(
    year: Optional[int] = Query(None, description="Tahun evaluasi (YYYY)"),
    as_of_month: Optional[int] = Query(None, description="Batas bulan evaluasi (1-12)")
):
    with db() as c:
        from payroll.services.project_labor_matrix_service import ProjectLaborMatrixService
        return ProjectLaborMatrixService.get_matrix(c, year=year, as_of_month=as_of_month)

