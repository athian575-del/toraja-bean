from core.time_helper import get_current_time_str, get_current_date_str
# [FULL FROZEN FILE] - File ini telah dikunci untuk melindungi integritas sistem pengamanan (Cross-Checking) dan Sub-Ledger.
from fastapi import APIRouter, HTTPException, Header, Depends, Query, Response
from fastapi.responses import StreamingResponse
from core.idempotency import ensure_idempotency
import csv
import io
import re
from pydantic import BaseModel, field_validator, Field
from typing import Optional, List
from datetime import datetime, timezone
from decimal import Decimal

from core import db, rows, row, require_setting
from core.settings import get_current_branch_id, get_head_branch_id, get_setting, assert_active_cost_center
from core.numbering import generate_kode
from core.audit_links import claim_bank_statement
from core.auth import get_current_user
from core.journal_service import JournalPayload, JournalLine, write_journal, void_journal
from core.utils import _scalar, _require_iso_date, check_period_lock, iter_chunks, normalize_limit_offset
from core.enums import SystemModule, TransactionStatus
from core.money import to_sen, from_sen
from core.auth import get_current_user, require_permission
from core.audit_service import render_and_record_document, write_audit
from core.pdf_generator import render_business_document
from payroll.services.kasbon_service import get_akun_kasbon_by_tipe

router = APIRouter(prefix="/api/petty-cash", tags=["petty-cash"])

# ── PYDANTIC MODELS ────────────────────────────────────────────────────────────

class PettyCashBody(BaseModel):
    tanggal: str
    tipe: str
    pemegang_employee_kode: Optional[str] = None
    pemegang_worker_kode:   Optional[str] = None
    nominal: Decimal
    keterangan: Optional[str] = ''
    cost_center: Optional[str] = None
    ref_bank_index: Optional[str] = None
    bank_account_kode: Optional[str] = None
    sumber_dana_kode: Optional[str] = None
    sumber_coa_kode: Optional[str] = None
    is_direct_disburse: bool = False

    @field_validator('cost_center', 'ref_bank_index', 'bank_account_kode', 'sumber_dana_kode', 'sumber_coa_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('nominal', mode='after')
    @classmethod
    def nominal_positive(cls, v):
        if v <= 0:
            raise ValueError("Nominal harus lebih besar dari 0")
        return v

class PettyCashDisburseBody(BaseModel):
    bank_account_kode: Optional[str] = None
    sumber_coa_kode: Optional[str] = None
    ref_bank_index: Optional[str] = None

    @field_validator('bank_account_kode', 'sumber_coa_kode', 'ref_bank_index', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

# [OVERRIDE FROZEN FUNCTION: PettyCashLineModel — T-04 K-07 Persistensi rab_komponen_kode]
class PettyCashLineModel(BaseModel):
    tanggal_nota: str
    no_nota: Optional[str] = ''
    keterangan: str
    nominal: Decimal
    coa_kode: str
    cost_center: Optional[str] = None
    rab_komponen_kode: Optional[str] = None
    rab_ref_meta: str = ''

    @field_validator('cost_center', 'rab_komponen_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v.strip() if isinstance(v, str) else v

    @field_validator('nominal', mode='after')
    @classmethod
    def nominal_positive(cls, v):
        if v <= 0:
            raise ValueError("Nominal harus lebih besar dari 0")
        return v

class PettyCashPertjwbBody(BaseModel):
    tanggal: str
    petty_cash_index_id: Optional[str] = None
    pemegang_employee_kode: Optional[str] = None
    pemegang_worker_kode: Optional[str] = None
    keterangan: Optional[str] = ''
    lines: List[PettyCashLineModel] = Field(min_length=1)
    is_draft: bool = False
    draft_id: Optional[str] = None

class PettyCashGlobalRefundBody(BaseModel):
    pemegang_employee_kode: Optional[str] = None
    pemegang_worker_kode: Optional[str] = None
    akun_tujuan_kode: str
    nominal: Decimal = Field(gt=0, description="Wajib bernilai positif")
    ref_bank_index: Optional[str] = None
    tanggal: Optional[str] = None

    @field_validator('pemegang_employee_kode', 'pemegang_worker_kode', 'ref_bank_index', 'tanggal', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

# ── HELPERS ───────────────────────────────────────────────────────────────────

def get_pemegang_inisial(pemegang_employee_kode: Optional[str], pemegang_worker_kode: Optional[str]) -> str:
    with db() as c:
        if pemegang_employee_kode:
            r = row(c.execute("SELECT kode FROM employees WHERE kode=?", (pemegang_employee_kode,)).fetchone())
            return r['kode'][:3].upper() if r else 'XXX'
        elif pemegang_worker_kode:
            r = row(c.execute("SELECT nama FROM workers WHERE kode=?", (pemegang_worker_kode,)).fetchone())
            return r['nama'][:3].upper() if r else 'XXX'
        return 'XXX'


def _actor_username(user: dict) -> str:
    username = str((user or {}).get("username") or "").strip()
    if not username:
        raise HTTPException(401, "Identitas pengguna tidak tersedia.")
    return username


def _active_petty_cash_used_sen(c, petty_cash_index_id: str) -> int:
    """Hitung total nominal petty_cash_lines aktif (mengecualikan pertanggungjawaban VOID)."""
    return int(
        _scalar(
            c,
            "SELECT COALESCE(SUM(pl.nominal), 0) "
            "FROM petty_cash_lines pl "
            "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
            "WHERE pl.petty_cash_index_id = ? "
            "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
            (petty_cash_index_id,),
        )
        or 0
    )


def _has_active_petty_cash_settlement(c, petty_cash_index_id: str) -> bool:
    """Cek apakah dokumen KELUAR masih memiliki pertanggungjawaban/pemakaian aktif."""
    if _active_petty_cash_used_sen(c, petty_cash_index_id) > 0:
        return True
    active_child = _scalar(
        c,
        "SELECT 1 FROM petty_cash_lines pl "
        "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
        "LEFT JOIN journal_header jh_ref ON jh_ref.kode = pl.no_nota AND COALESCE(pl.link_02, '') = 'REFUND' "
        "WHERE pl.petty_cash_index_id = ? "
        "AND ("
        "  (pc_ptj.index_id IS NOT NULL AND pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID') "
        "  OR ("
        "    COALESCE(pl.link_02, '') = 'REFUND' "
        "    AND COALESCE(jh_ref.is_void, 0) = 0 "
        "    AND NOT EXISTS ("
        "      SELECT 1 FROM petty_cash_lines rev "
        "      WHERE rev.petty_cash_index_id = pl.petty_cash_index_id "
        "      AND rev.no_nota = 'REV-' || pl.no_nota"
        "    )"
        "  )"
        ") "
        "LIMIT 1",
        (petty_cash_index_id,),
    )
    return bool(active_child)


def _resolve_source_coa(
    c,
    bank_account_kode: Optional[str] = None,
    sumber_coa_kode: Optional[str] = None,
) -> tuple[str, Optional[str]]:
    """
    Resolve funding source COA and bank_account_kode.
    Returns: (effective_coa_kode, resolved_bank_account_kode).
    - If bank_account_kode is provided: validate against active bank_accounts, return (ba.coa_kode, ba.kode).
    - If sumber_coa_kode is provided:
        - if equals akun_kas: return (akun_kas, None)
        - if matches bank_accounts.kode or bank_accounts.coa_kode: return (ba.coa_kode, ba.kode)
        - otherwise raise HTTPException(400, "Sumber dana harus Kas Utama atau rekening bank aktif yang terdaftar.")
    - If neither is provided: defaults to Kas Utama (require_setting(c, 'akun_kas', 'Kas'), None).
    """
    akun_kas = require_setting(c, 'akun_kas', 'Kas')

    if bank_account_kode and str(bank_account_kode).strip():
        bak = str(bank_account_kode).strip()
        bank_acc = row(c.execute(
            "SELECT kode, coa_kode FROM bank_accounts WHERE kode=? AND is_active=1",
            (bak,)
        ).fetchone())
        if not bank_acc or not bank_acc.get("coa_kode"):
            raise HTTPException(400, f"Rekening bank '{bak}' tidak ditemukan atau tidak aktif.")
        return bank_acc["coa_kode"], bank_acc["kode"]

    if sumber_coa_kode and str(sumber_coa_kode).strip():
        requested = str(sumber_coa_kode).strip()
        if requested == akun_kas:
            return akun_kas, None

        bank_acc = row(c.execute(
            "SELECT kode, coa_kode FROM bank_accounts WHERE (kode=? OR coa_kode=?) AND is_active=1",
            (requested, requested)
        ).fetchone())
        if not bank_acc or not bank_acc.get("coa_kode"):
            raise HTTPException(400, "Sumber dana harus Kas Utama atau rekening bank aktif yang terdaftar.")
        return bank_acc["coa_kode"], bank_acc["kode"]

    return akun_kas, None



















def _petty_cash_funding_context(
    c,
    index_id: str,
    branch_id: int,
    generated_by: str = "",
) -> dict:
    pc = c.execute(
        "SELECT p.*,b.nama AS branch_nama,b.alamat AS branch_alamat,"
        "b.kota AS branch_kota,b.telp AS branch_telp,b.hp AS branch_hp,"
        "COALESCE(e.nama,w.nama) AS holder_name,"
        "COALESCE(e.kode,w.kode) AS holder_code,"
        "CASE WHEN p.employee_kode IS NOT NULL THEN 'Karyawan' ELSE 'Pekerja' END AS holder_type,"
        "coa.nama AS source_coa_nama,cc.nama AS cost_center_nama,ba.bank_nama,ba.no_rekening,ba.nama_rekening "
        "FROM petty_cash p JOIN branches b ON b.branch_id=p.branch_id "
        "LEFT JOIN employees e ON e.kode=p.employee_kode "
        "LEFT JOIN workers w ON w.kode=p.worker_kode "
        "LEFT JOIN coa ON coa.kode=p.link_01 "
        "LEFT JOIN bank_accounts ba ON ba.kode=p.bank_account_kode "
        "LEFT JOIN cost_centers cc ON cc.kode=p.cost_center "
        "WHERE p.index_id=? AND p.branch_id=? AND p.tipe='KELUAR'",
        (index_id, branch_id),
    ).fetchone()
    if not pc:
        raise HTTPException(404, "Dokumen pengisian kas kecil tidak ditemukan pada cabang aktif")
    if not pc["holder_name"] or not pc["holder_code"]:
        raise HTTPException(409, "Pemegang dana pada dokumen kas kecil tidak valid")
    nominal = int(pc["nominal"])
    if nominal <= 0:
        raise HTTPException(409, "Nominal pengisian kas kecil harus lebih besar dari nol")

    if pc.get("bank_nama"):
        source_label = f"{pc['bank_nama']} - {pc['no_rekening']} ({pc['nama_rekening']})"
    else:
        source_label = pc["source_coa_nama"] or pc["link_01"] or "Belum ditetapkan"
    status = "VOID" if int(pc["is_void"]) else (
        "DRAFT" if pc["status"] == TransactionStatus.PENDING.value else "POSTED"
    )
    metadata = [
        {"label": "Status Proses", "value": pc["status"]},
        {"label": "Sumber Dana", "value": source_label},
        {"label": "Pusat Biaya", "value": pc["cost_center_nama"] or pc["cost_center"]},
    ]
    return {
        "branch": {
            "name": pc["branch_nama"],
            "address": "\n".join(
                value for value in (pc["branch_alamat"], pc["branch_kota"]) if value
            ),
            "contact": " / ".join(
                value for value in (pc["branch_telp"], pc["branch_hp"]) if value
            ),
        },
        "document": {
            "type": "PETTY_CASH_FUNDING_VOUCHER",
            "title": "Voucher Pengisian Kas Kecil",
            "subtitle": "Penyerahan Dana Uang Muka Operasional",
            "number": pc["index_id"],
            "date": pc["tanggal"],
            "status": status,
            "metadata": [item for item in metadata if item["value"]],
        },
        "columns": [
            {"key": "holder_code", "label": "Kode", "width": "23mm"},
            {"key": "holder_name", "label": "Pemegang Dana"},
            {"key": "holder_type", "label": "Jenis", "width": "24mm"},
            {"key": "source", "label": "Sumber Dana"},
            {"key": "nominal", "label": "Nominal", "kind": "money", "align": "right"},
        ],
        "rows": [{
            "holder_code": pc["holder_code"],
            "holder_name": pc["holder_name"],
            "holder_type": pc["holder_type"],
            "source": source_label,
            "nominal": nominal,
        }],
        "totals": [{"label": "Total Diserahkan", "value": nominal, "kind": "money"}],
        "total_sen": nominal,
        "notes": pc["keterangan"],
        "signatures": [
            {"role": "Diserahkan oleh", "name": pc["posted_by"] or ""},
            {"role": "Diterima oleh", "name": pc["holder_name"]},
            {"role": "Disetujui oleh", "name": ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
        "official_print_allowed": bool(pc["posted_at"] and pc["posted_by"] and (pc.get("bank_account_kode") or pc["link_01"])),
    }


def _petty_cash_document_response(
    rendered,
    index_id: str,
    disposition: str,
    audit: dict | None = None,
):
    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "-", index_id).strip("-") or "petty-cash"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_id}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)


def _petty_cash_expense_context(
    c,
    index_id: str,
    branch_id: int,
    generated_by: str = "",
) -> dict:
    settlement = c.execute(
        "SELECT p.*,b.nama AS branch_nama,b.alamat AS branch_alamat,"
        "b.kota AS branch_kota,b.telp AS branch_telp,b.hp AS branch_hp,"
        "COALESCE(e.nama,w.nama) AS holder_name,"
        "COALESCE(e.kode,w.kode) AS holder_code,"
        "jh.kode AS journal_kode,jh.is_void AS journal_is_void "
        "FROM petty_cash p JOIN branches b ON b.branch_id=p.branch_id "
        "LEFT JOIN employees e ON e.kode=p.employee_kode "
        "LEFT JOIN workers w ON w.kode=p.worker_kode "
        "JOIN journal_header jh ON jh.kode=p.index_id AND jh.branch_id=p.branch_id "
        "AND jh.source_type='petty_cash' AND jh.source_kode=p.index_id "
        "WHERE p.index_id=? AND p.branch_id=? AND p.tipe='PERTANGGUNGJAWABAN'",
        (index_id, branch_id),
    ).fetchone()
    if not settlement:
        raise HTTPException(404, "Dokumen pertanggungjawaban kas kecil tidak ditemukan pada cabang aktif")

    detail = c.execute(
        "SELECT pl.petty_cash_index_id AS funding_index_id,pl.id,pl.tanggal_nota,"
        "pl.no_nota,pl.keterangan,pl.nominal,pl.coa_kode,coa.nama AS coa_nama,"
        "pl.cost_center,cc.nama AS cost_center_nama,pl.rab_komponen_kode "
        "FROM petty_cash_lines pl "
        "JOIN petty_cash funding ON funding.index_id=pl.petty_cash_index_id "
        "JOIN coa ON coa.kode=pl.coa_kode "
        "LEFT JOIN cost_centers cc ON cc.kode=pl.cost_center "
        "WHERE pl.link_02=? AND funding.branch_id=? "
        "ORDER BY pl.tanggal_nota,pl.no_nota,pl.petty_cash_index_id,pl.id",
        (index_id, branch_id),
    ).fetchall()
    if not detail:
        raise HTTPException(409, "Pertanggungjawaban tidak memiliki rincian nota yang dapat dicetak")
    total_detail = sum(int(line["nominal"]) for line in detail)
    if total_detail <= 0 or total_detail != int(settlement["nominal"]):
        raise HTTPException(409, "Total rincian pertanggungjawaban tidak sama dengan nilai header")

    funding_references = list(dict.fromkeys(line["funding_index_id"] for line in detail))
    consolidated = {}
    for line in detail:
        identity = (
            line["tanggal_nota"], line["no_nota"], line["keterangan"],
            line["coa_kode"], line["coa_nama"], line["cost_center"],
            line["cost_center_nama"], line["rab_komponen_kode"],
        )
        if identity not in consolidated:
            consolidated[identity] = {
                "tanggal_nota": line["tanggal_nota"],
                "no_nota": line["no_nota"],
                "keterangan": line["keterangan"],
                "coa_kode": line["coa_kode"],
                "coa_nama": line["coa_nama"],
                "cost_center": line["cost_center"],
                "cost_center_nama": line["cost_center_nama"],
                "rab_komponen_kode": line["rab_komponen_kode"],
                "nominal": 0,
            }
        consolidated[identity]["nominal"] += int(line["nominal"])
    printable_detail = list(consolidated.values())
    status = "VOID" if (
        int(settlement["is_void"]) or int(settlement["journal_is_void"])
    ) else "POSTED"
    return {
        "branch": {
            "name": settlement["branch_nama"],
            "address": "\n".join(
                value for value in (settlement["branch_alamat"], settlement["branch_kota"]) if value
            ),
            "contact": " / ".join(
                value for value in (settlement["branch_telp"], settlement["branch_hp"]) if value
            ),
        },
        "document": {
            "type": "PETTY_CASH_EXPENSE_SLIP",
            "title": "Voucher Pertanggungjawaban Kas Kecil",
            "subtitle": "Rekapitulasi Nota Pengeluaran Operasional",
            "number": settlement["index_id"],
            "date": settlement["tanggal"],
            "status": status,
            "metadata": [
                {"label": "Pemegang", "value": f"{settlement['holder_code']} - {settlement['holder_name']}"},
                {"label": "Sumber Dana", "value": ", ".join(funding_references)},
                {"label": "Jurnal", "value": settlement["journal_kode"]},
            ],
        },
        "columns": [
            {"key": "tanggal_nota", "label": "Tanggal", "width": "25mm"},
            {"key": "no_nota", "label": "No. Nota", "width": "23mm"},
            {"key": "coa", "label": "Akun"},
            {"key": "keterangan", "label": "Uraian"},
            {"key": "cost_center", "label": "Pusat Biaya", "width": "27mm"},
            {"key": "nominal", "label": "Nominal", "kind": "money", "align": "right"},
        ],
        "rows": [
            {
                "tanggal_nota": line["tanggal_nota"],
                "no_nota": line["no_nota"],
                "coa": f"{line['coa_kode']} - {line['coa_nama']}",
                "keterangan": line["keterangan"],
                "cost_center": line["cost_center_nama"] or line["cost_center"] or "-",
                "nominal": int(line["nominal"]),
            }
            for line in printable_detail
        ],
        "totals": [{"label": "Total Dipertanggungjawabkan", "value": total_detail, "kind": "money"}],
        "total_sen": total_detail,
        "notes": settlement["keterangan"],
        "signatures": [
            {"role": "Dipertanggungjawabkan oleh", "name": settlement["holder_name"] or ""},
            {"role": "Diperiksa oleh", "name": settlement["created_by"] or ""},
            {"role": "Disetujui oleh", "name": ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }


# ── ROUTES ────────────────────────────────────────────────────────────────────

@router.get("/summary")
def get_petty_cash_summary(start_date: Optional[str] = None, end_date: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        
        date_filter = ""
        params = [branch_id]
        if start_date:
            date_filter += " AND p.tanggal >= ?"
            params.append(start_date)
        if end_date:
            date_filter += " AND p.tanggal <= ?"
            params.append(end_date)
            
        base_condition = """
        (pc.is_void = 0 AND pc.tipe = 'KELUAR' AND (pc.status IN ('OUTSTANDING', 'PARTIAL') OR 
        (pc.status = 'LUNAS' AND urp.petty_cash_index_id IS NOT NULL)))
        """

        win_checks = ["1=1"]
        win_params = []
        if start_date:
            win_checks.append("ep.tanggal >= ?")
            win_params.append(start_date)
        if end_date:
            win_checks.append("ep.tanggal <= ?")
            win_params.append(end_date)
        win_expr = " AND ".join(win_checks)

        query = f"""
            WITH unreconciled_refund_pc AS (
                SELECT DISTINCT pcl_sub.petty_cash_index_id
                FROM petty_cash_lines pcl_sub
                JOIN journal_header jh_sub ON jh_sub.kode = pcl_sub.no_nota
                LEFT JOIN bank_statements bs_sub ON bs_sub.status='POSTED'
                  AND bs_sub.branch_id=? AND bs_sub.ref_module='journal'
                  AND bs_sub.ref_kode=jh_sub.kode
                WHERE COALESCE(pcl_sub.link_02, '') = 'REFUND'
                  AND bs_sub.index_id IS NULL
            ),
            eligible_pc AS (
                SELECT
                    pc.index_id,
                    pc.employee_kode,
                    pc.worker_kode,
                    pc.nominal,
                    pc.tanggal,
                    CASE WHEN pc.employee_kode IS NOT NULL THEN 'EMPLOYEE' ELSE 'WORKER' END AS target_type,
                    COALESCE(e.nama, w.nama, 'Unknown') AS nama
                FROM petty_cash pc
                LEFT JOIN employees e ON e.kode = pc.employee_kode
                LEFT JOIN workers w ON w.kode = pc.worker_kode
                LEFT JOIN unreconciled_refund_pc urp ON urp.petty_cash_index_id = pc.index_id
                WHERE {base_condition} AND pc.branch_id = ?
            ),
            pc_agg AS (
                SELECT
                    ep.employee_kode,
                    ep.worker_kode,
                    ep.target_type,
                    ep.nama,
                    COALESCE(SUM(CASE WHEN ({win_expr}) THEN ep.nominal ELSE 0 END), 0) AS total_nominal,
                    COALESCE(SUM(ep.nominal), 0) AS all_time_nominal,
                    MAX(CASE WHEN ({win_expr}) THEN 1 ELSE 0 END) AS has_window_row
                FROM eligible_pc ep
                GROUP BY ep.employee_kode, ep.worker_kode, ep.target_type, ep.nama
                HAVING has_window_row = 1
            ),
            line_agg AS (
                SELECT
                    ep.employee_kode,
                    ep.worker_kode,
                    COALESCE(SUM(CASE
                        WHEN ({win_expr}) AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
                        THEN pl.nominal ELSE 0
                    END), 0) AS total_terpakai,
                    COALESCE(SUM(CASE
                        WHEN ({win_expr}) AND COALESCE(pl.link_02, '') = 'REFUND' AND bs_recon.index_id IS NULL AND jh_r.kode IS NOT NULL
                        THEN pl.nominal ELSE 0
                    END), 0) AS unreconciled_amount,
                    COALESCE(SUM(CASE
                        WHEN (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
                        THEN pl.nominal ELSE 0
                    END), 0) AS all_time_terpakai
                FROM eligible_pc ep
                JOIN petty_cash_lines pl ON pl.petty_cash_index_id = ep.index_id
                LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
                LEFT JOIN journal_header jh_r ON jh_r.kode = pl.no_nota AND COALESCE(pl.link_02, '') = 'REFUND'
                LEFT JOIN bank_statements bs_recon ON bs_recon.status = 'POSTED'
                  AND bs_recon.branch_id = ? AND bs_recon.ref_module = 'journal'
                  AND bs_recon.ref_kode = jh_r.kode
                GROUP BY ep.employee_kode, ep.worker_kode
            )
            SELECT
                pa.employee_kode,
                pa.worker_kode,
                pa.target_type,
                pa.nama,
                pa.total_nominal,
                pa.all_time_nominal,
                COALESCE(la.total_terpakai, 0) AS total_terpakai,
                COALESCE(la.unreconciled_amount, 0) AS unreconciled_amount,
                COALESCE(la.all_time_terpakai, 0) AS all_time_terpakai
            FROM pc_agg pa
            LEFT JOIN line_agg la
              ON COALESCE(pa.employee_kode, '') = COALESCE(la.employee_kode, '')
             AND COALESCE(pa.worker_kode, '') = COALESCE(la.worker_kode, '')
            ORDER BY pa.nama ASC
        """
        cte_params = [branch_id, branch_id] + win_params + win_params + win_params + win_params + [branch_id]
        results = rows(c.execute(query, tuple(cte_params)).fetchall())
        for r in results:
            total_nominal_sen = int(r.pop('all_time_nominal', 0) or 0)
            all_time_terpakai_sen = int(r.pop('all_time_terpakai', 0) or 0)
            total_terpakai = int(r.get('total_terpakai') or 0)
            unreconciled_amount = int(r.get('unreconciled_amount') or 0)

            r['total_nominal'] = from_sen(r['total_nominal'])
            r['total_terpakai'] = from_sen(total_terpakai)
            r['sisa_saldo'] = r['total_nominal'] - r['total_terpakai']
            r['sisa_saldo_global'] = from_sen(total_nominal_sen - all_time_terpakai_sen)
            r['unreconciled_amount'] = from_sen(unreconciled_amount)
            r['has_unreconciled_refund'] = unreconciled_amount > 0

        return results

@router.get("/entity-ledger")
def get_entity_ledger(
    target_type: str,
    target_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 10,
    offset: int = 0
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        from core.settings import get_head_branch_id
        head_branch_id = get_head_branch_id(c)
        col = "employee_kode" if target_type == 'EMPLOYEE' else "worker_kode"
        
        date_filter_pc = ""
        date_filter_pl = ""
        params_pc = [branch_id, target_id]
        params_pl = [branch_id, target_id]
        
        if start_date:
            date_filter_pc += " AND tanggal >= ?"
            date_filter_pl += " AND pl.tanggal_nota >= ?"
            params_pc.append(start_date)
            params_pl.append(start_date)
        if end_date:
            date_filter_pc += " AND tanggal <= ?"
            date_filter_pl += " AND pl.tanggal_nota <= ?"
            params_pc.append(end_date)
            params_pl.append(end_date)

        query = f"""
            SELECT 
                pc.index_id as id,
                pc.tanggal,
                'Pencairan Kas Kecil' as keterangan, 
                pc.index_id as referensi,
                'in' as tipe, 
                pc.nominal,
                1 as is_reconciled,
                pc.created_at as sort_time,
                pc.bank_account_kode,
                pc.link_01 as sumber_coa_kode,
                0 as is_refund
            FROM petty_cash pc
            WHERE pc.branch_id = ? AND pc.{col} = ?
              AND pc.status NOT IN ('PENDING', 'VOID') AND pc.is_void = 0 {date_filter_pc}
            
            UNION ALL
            
            SELECT 
                pl.id as id, 
                pl.tanggal_nota as tanggal, 
                pl.keterangan, 
                pl.no_nota as referensi,
                'out' as tipe, 
                pl.nominal,
                CASE 
                    WHEN COALESCE(pl.link_02, '') = 'REFUND' THEN
                        CASE WHEN bs_recon.index_id IS NOT NULL THEN 1 ELSE 0 END
                    ELSE 1
                END as is_reconciled,
                pl.created_at as sort_time,
                NULL as bank_account_kode,
                NULL as sumber_coa_kode,
                CASE 
                    WHEN COALESCE(pl.link_02, '') = 'REFUND' THEN 1
                    ELSE 0
                END as is_refund
            FROM petty_cash_lines pl
            JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
            LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
            LEFT JOIN journal_header jh ON jh.kode = pl.no_nota AND COALESCE(pl.link_02, '') = 'REFUND'
            LEFT JOIN bank_statements bs_recon ON bs_recon.status='POSTED'
              AND bs_recon.branch_id=pc.branch_id AND bs_recon.ref_module='journal'
              AND bs_recon.ref_kode=jh.kode
            WHERE pc.branch_id = ? AND pc.{col} = ?
              AND pc.status NOT IN ('PENDING', 'VOID') AND pc.is_void = 0
              AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID')) {date_filter_pl}
            
            ORDER BY tanggal DESC, sort_time DESC
            LIMIT ? OFFSET ?
        """
        
        all_params = params_pc + params_pl + [limit, offset]
        results = rows(c.execute(query, all_params).fetchall())
        
        for r in results:
            r['nominal'] = from_sen(r['nominal'])
            if r['tipe'] == 'in':
                bank_info = None
                if r.get('bank_account_kode'):
                    bank_info = row(c.execute(
                        "SELECT bank_nama, no_rekening FROM bank_accounts WHERE kode=? AND is_active=1",
                        (r['bank_account_kode'],)
                    ).fetchone())
                elif r.get('sumber_coa_kode'):
                    bank_info = row(c.execute(
                        "SELECT bank_nama, no_rekening FROM bank_accounts WHERE coa_kode=? AND is_active=1",
                        (r['sumber_coa_kode'],)
                    ).fetchone())
                if bank_info:
                    r['sumber_nama'] = f"{bank_info['bank_nama']} - {bank_info['no_rekening']}"
                else:
                    r['sumber_nama'] = "Kas Utama"












            
        return results

@router.get("/ledger/{target_type}/{target_id}/export")
def export_entity_ledger(
    target_type: str,
    target_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        col = "employee_kode" if target_type == 'EMPLOYEE' else "worker_kode"
        
        date_filter_pc = ""
        date_filter_pl = ""
        params_pc = [branch_id, target_id]
        params_pl = [branch_id, target_id]
        
        if start_date:
            date_filter_pc += " AND tanggal >= ?"
            date_filter_pl += " AND pl.tanggal_nota >= ?"
            params_pc.append(start_date)
            params_pl.append(start_date)
        if end_date:
            date_filter_pc += " AND tanggal <= ?"
            date_filter_pl += " AND pl.tanggal_nota <= ?"
            params_pc.append(end_date)
            params_pl.append(end_date)

        query = f"""
            SELECT 
                pc.index_id as id,
                pc.tanggal,
                'Pencairan Kas Kecil' as keterangan, 
                pc.index_id as referensi,
                'in' as tipe, 
                pc.nominal,
                pc.created_at as sort_time
            FROM petty_cash pc
            WHERE pc.branch_id = ? AND pc.{col} = ?
              AND pc.status NOT IN ('PENDING', 'VOID') AND pc.is_void = 0 {date_filter_pc}
            
            UNION ALL
            
            SELECT 
                pl.id as id, 
                pl.tanggal_nota as tanggal, 
                pl.keterangan, 
                pl.no_nota as referensi,
                'out' as tipe, 
                pl.nominal,
                pl.created_at as sort_time
            FROM petty_cash_lines pl
            JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
            LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
            WHERE pc.branch_id = ? AND pc.{col} = ?
              AND pc.status NOT IN ('PENDING', 'VOID') AND pc.is_void = 0
              AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID')) {date_filter_pl}
            
            ORDER BY tanggal ASC, sort_time ASC
        """
        
        all_params = params_pc + params_pl
        results = rows(c.execute(query, all_params).fetchall())

    output = io.StringIO()
    writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
    writer.writerow(['Tanggal', 'Referensi', 'Tipe', 'Nominal (Rp)', 'Keterangan'])

    for r in results:
        nominal_rp = from_sen(r['nominal'])
        tipe_label = 'Debit (Masuk)' if r['tipe'] == 'in' else 'Kredit (Keluar)'
        writer.writerow([r['tanggal'], r['referensi'], tipe_label, nominal_rp, r['keterangan']])

    output.seek(0)
    ts_compact = re.sub(r"\D", "", get_current_time_str())[:14] or get_current_date_str().replace("-", "")
    filename = f"Buku_Kas_{target_id}_{ts_compact}.csv"
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("")
def get_petty_cash(
    employee_kode: Optional[str] = None,
    worker_kode:   Optional[str] = None,
    tipe:   Optional[str] = None,
    status: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    wheres = []
    params = []
    if employee_kode:
        wheres.append("employee_kode=?"); params.append(employee_kode)
    if worker_kode:
        wheres.append("worker_kode=?"); params.append(worker_kode)
    if tipe:
        wheres.append("tipe=?"); params.append(tipe)
    if status:
        wheres.append("status=?"); params.append(status)
    if start_date:
        wheres.append("tanggal >= ?"); params.append(start_date)
    if end_date:
        wheres.append("tanggal <= ?"); params.append(end_date)

    with db() as c:
        wheres.insert(0, "branch_id=?")
        params.insert(0, get_current_branch_id(c))
        params.extend([limit, offset])
        results = rows(c.execute(
            f"SELECT * FROM petty_cash WHERE {' AND '.join(wheres)} ORDER BY tanggal DESC, index_id DESC LIMIT ? OFFSET ?",
            params
        ).fetchall())
        for r in results:
            r['nominal'] = from_sen(r['nominal'])
            terpakai_sen = _active_petty_cash_used_sen(c, r['index_id'])
            r['total_terpakai'] = from_sen(terpakai_sen)
        return results


@router.get("/{index_id}/funding-voucher-preview")
def preview_petty_cash_funding_voucher(
    index_id: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _petty_cash_funding_context(c, index_id, branch_id)
        rendered = render_business_document(
            context,
            output_format=output_format,
            preview=True,
            copy_no=0,
        )
    return _petty_cash_document_response(rendered, index_id, "inline")


@router.post("/{index_id}/funding-voucher-print")
def print_petty_cash_funding_voucher(
    index_id: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
    user: dict = Depends(get_current_user),
):
    printed_by = user["username"]
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _petty_cash_funding_context(c, index_id, branch_id, printed_by)
        if not context["official_print_allowed"]:
            raise HTTPException(
                409,
                "Kas kecil belum dicairkan; gunakan preview untuk memeriksa draft",
            )
        rendered, audit = render_and_record_document(
            c,
            source_table="petty_cash",
            document_type="PETTY_CASH_FUNDING_VOUCHER",
            document_kode=index_id,
            branch_id=branch_id,
            printed_by=printed_by,
            output_format=output_format,
            metadata={"petty_cash_status": context["document"]["status"]},
            render_callback=lambda copy_no: render_business_document(
                context,
                output_format=output_format,
                preview=False,
                copy_no=copy_no,
            ),
        )
    return _petty_cash_document_response(rendered, index_id, "attachment", audit)


@router.get("/{index_id}/expense-slip-preview")
def preview_petty_cash_expense_slip(
    index_id: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _petty_cash_expense_context(c, index_id, branch_id)
        rendered = render_business_document(
            context,
            output_format=output_format,
            preview=True,
            copy_no=0,
        )
    return _petty_cash_document_response(rendered, index_id, "inline")


@router.post("/{index_id}/expense-slip-print")
def print_petty_cash_expense_slip(
    index_id: str,
    output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
    user: dict = Depends(get_current_user),
):
    printed_by = user["username"]
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _petty_cash_expense_context(c, index_id, branch_id, printed_by)
        rendered, audit = render_and_record_document(
            c,
            source_table="petty_cash",
            document_type="PETTY_CASH_EXPENSE_SLIP",
            document_kode=index_id,
            branch_id=branch_id,
            printed_by=printed_by,
            output_format=output_format,
            metadata={"petty_cash_status": context["document"]["status"]},
            render_callback=lambda copy_no: render_business_document(
                context,
                output_format=output_format,
                preview=False,
                copy_no=copy_no,
            ),
        )
    return _petty_cash_document_response(rendered, index_id, "attachment", audit)

@router.post("")
def create_petty_cash(
    b: PettyCashBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    if bool(b.pemegang_employee_kode) == bool(b.pemegang_worker_kode):
        raise HTTPException(400, "Isi tepat satu pemegang: pemegang_employee_kode ATAU pemegang_worker_kode.")
    if b.ref_bank_index and b.tipe != 'KELUAR':
        raise HTTPException(400, "ref_bank_index hanya valid untuk kas kecil tipe KELUAR.")
    actor = _actor_username(user)
    inisial  = get_pemegang_inisial(b.pemegang_employee_kode, b.pemegang_worker_kode)
    with db() as c:
        def _do_action():
            if b.is_direct_disburse:
                check_period_lock(c, b.tanggal)
            else:
                _require_iso_date(b.tanggal)
            if b.cost_center:
                # ==============================================================================
                # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (b.cost_center,)).fetchone())
                # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
                #     raise HTTPException(400, f"Proyek '{b.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
                # ==============================================================================
                assert_active_cost_center(c, b.cost_center, context="Transaksi biaya")
            
            if b.is_direct_disburse:
                disable_direct = c.execute("SELECT value FROM settings WHERE key = 'disable_direct_disburse'").fetchone()
                if disable_direct and str(disable_direct['value'] or '').strip().lower() in ('true', '1', 'yes'):
                    raise HTTPException(400, "Direct disburse saat ini dinonaktifkan oleh pengaturan sistem.")
                    
            branch_id = get_current_branch_id(c)
            from core.settings import get_head_branch_id
            head_branch_id = get_head_branch_id(c)
            # Generate index_id lebih awal agar ref_kode tersedia untuk gatekeeper
            index_id = generate_kode(c, 'kas_kecil', transaction_date=b.tanggal)

            bank_coa = None
            resolved_bank_account_kode = None
            if b.ref_bank_index and b.is_direct_disburse:
                # Verifikasi + klaim atomik via Single Gatekeeper (anti-swallowed balance)
                from core.audit_links import verify_and_claim_bank_statement
                bank_info = verify_and_claim_bank_statement(
                    c,
                    index_id=b.ref_bank_index,
                    ref_module='petty_cash',
                    ref_kode=index_id,
                    nominal_sen=to_sen(b.nominal),
                    arah='DB',
                )
                bank_coa = bank_info['coa_kode']
                resolved_bank_account_kode = bank_info['bank_account_kode']
            elif b.ref_bank_index:
                # Non-direct-disburse: hanya ambil info rekening tanpa klaim
                bank_row = row(c.execute(
                    "SELECT ba.kode AS bank_account_kode, ba.coa_kode FROM bank_statements bs "
                    "JOIN bank_accounts ba ON ba.id=bs.account_id "
                    "WHERE bs.index_id=? AND bs.branch_id=? AND ba.is_active=1",
                    (b.ref_bank_index, branch_id),
                ).fetchone())
                if not bank_row or not bank_row.get('coa_kode'):
                    raise HTTPException(404, "Mutasi bank tidak valid atau rekening bank tidak aktif pada cabang")
                bank_coa = bank_row['coa_kode']
                resolved_bank_account_kode = bank_row['bank_account_kode']

            status = TransactionStatus.OUTSTANDING.value if b.is_direct_disburse else TransactionStatus.PENDING.value
            effective_source_coa = bank_coa
            if not b.ref_bank_index and (b.is_direct_disburse or b.bank_account_kode or b.sumber_coa_kode):
                effective_source_coa, resolved_bank_account_kode = _resolve_source_coa(c, b.bank_account_kode, b.sumber_coa_kode)
            posted_at = get_current_time_str() if b.is_direct_disburse else ''
            posted_by = actor if b.is_direct_disburse else ''

            c.execute(
                "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
                "pemegang_inisial,nominal,keterangan,cost_center,ref_bank_index,branch_id,status,link_01,bank_account_kode,sumber_dana_kode,"
                "created_by,posted_at,posted_by) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (index_id, b.tanggal, b.tipe, b.pemegang_employee_kode, b.pemegang_worker_kode,
                 inisial, to_sen(b.nominal), b.keterangan, b.cost_center, b.ref_bank_index, branch_id,
                 status, effective_source_coa, resolved_bank_account_kode, b.sumber_dana_kode, actor, posted_at, posted_by)
            )
            # Klaim sudah dilakukan di dalam verify_and_claim_bank_statement (untuk is_direct_disburse)

            if b.tipe == 'KELUAR' and b.is_direct_disburse:
                write_journal(c, JournalPayload(tanggal=b.tanggal, no_dokumen=index_id, modul=SystemModule.KAS_KECIL,
                    keterangan=(b.keterangan or '').strip() or f"Dana Operasional: {inisial or 'Kas Kecil'}", cost_center=b.cost_center,
                    source_type='petty_cash',
                    source_kode=index_id,
                    created_by=actor,
                    lines=[
                        JournalLine(require_setting(c, 'akun_kas_kecil', 'Kas Kecil'), debit=b.nominal,
                                    employee_kode=b.pemegang_employee_kode, worker_kode=b.pemegang_worker_kode),
                        JournalLine(effective_source_coa, kredit=b.nominal),
                    ]
                ))

            return {"ok": True, "index_id": index_id, "status": status}
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.put("/{index_id}")
def update_petty_cash(
    index_id: str,
    b: PettyCashBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    if bool(b.pemegang_employee_kode) == bool(b.pemegang_worker_kode):
        raise HTTPException(400, "Isi tepat satu pemegang: pemegang_employee_kode ATAU pemegang_worker_kode.")
    if b.ref_bank_index and b.tipe != 'KELUAR':
        raise HTTPException(400, "ref_bank_index hanya valid untuk kas kecil tipe KELUAR.")
    actor = _actor_username(user)
    inisial = get_pemegang_inisial(b.pemegang_employee_kode, b.pemegang_worker_kode)
    with db() as c:
        def _do_action():
            current_branch = get_current_branch_id(c)
            c.lock_transaction_key(f"petty-cash-doc:{current_branch}:{index_id}")
            pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone())
            if not pc:
                raise HTTPException(404, "Kas kecil tidak ditemukan.")

            if pc.get('branch_id', current_branch) != current_branch:
                raise HTTPException(403, "Otorisasi ditolak. Kas kecil ini milik cabang lain.")

            # SOP-3F3-01: Penegakan Append-Only (hanya draf PENDING aktif yang boleh diedit)
            raw_status = str(pc.get('status') or '').strip().upper()
            is_void_flag = int(pc.get('is_void') or 0) == 1

            if is_void_flag or raw_status == TransactionStatus.VOID.value:
                raise HTTPException(
                    400,
                    "Dokumen kas kecil berstatus VOID (sudah dibatalkan) bersifat final dan tidak dapat diedit. "
                    "Silakan buat dokumen kas kecil baru bila diperlukan.",
                )

            if raw_status == 'KONVERSI' or pc.get("ref_kasbon_kode"):
                raise HTTPException(
                    400,
                    "Dokumen kas kecil berstatus KONVERSI sudah final (telah dikonversi ke kasbon) sehingga tidak dapat diedit. "
                    "Silakan buat dokumen kas kecil baru bila diperlukan.",
                )

            if raw_status in (TransactionStatus.PARTIAL.value, TransactionStatus.LUNAS.value):
                raise HTTPException(
                    400,
                    f"Kas kecil berstatus {raw_status} sudah memiliki pertanggungjawaban atau pelunasan aktif sehingga tidak dapat diedit langsung demi menjaga jejak audit. "
                    "Silakan batalkan (Void) pertanggungjawaban/refund terkait dan dokumen kas kecilnya terlebih dahulu sebelum membuat transaksi baru.",
                )

            if raw_status == TransactionStatus.OUTSTANDING.value:
                if _has_active_petty_cash_settlement(c, index_id):
                    raise HTTPException(
                        400,
                        "Kas kecil berstatus OUTSTANDING sudah dicairkan dan memiliki pertanggungjawaban/pelunasan aktif sehingga tidak dapat diedit langsung demi menjaga jejak audit. "
                        "Silakan batalkan (Void) pertanggungjawaban/refund terkait dan dokumen kas kecilnya terlebih dahulu sebelum membuat transaksi baru.",
                    )
                raise HTTPException(
                    400,
                    "Kas kecil berstatus OUTSTANDING sudah dicairkan dan tercatat di buku besar sehingga tidak dapat diedit langsung demi menjaga jejak audit. "
                    "Silakan batalkan (Void) transaksi kas kecil ini terlebih dahulu, lalu buat dokumen kas kecil baru.",
                )

            if raw_status != TransactionStatus.PENDING.value:
                raise HTTPException(
                    400,
                    f"Kas kecil berstatus {raw_status} sudah terposting/final dan tidak dapat diedit langsung demi menjaga jejak audit. "
                    "Silakan batalkan (Void) transaksi tersebut terlebih dahulu lalu buat dokumen kas kecil baru.",
                )

            if _has_active_petty_cash_settlement(c, index_id):
                raise HTTPException(
                    400,
                    "Kas kecil sudah memiliki pertanggungjawaban atau pelunasan aktif sehingga tidak dapat diedit langsung. "
                    "Silakan batalkan (Void) pertanggungjawaban/refund terkait dan dokumen kas kecilnya terlebih dahulu sebelum membuat transaksi baru.",
                )

            _require_iso_date(b.tanggal)
            if b.cost_center:
                assert_active_cost_center(c, b.cost_center, context="Transaksi biaya")

            bank_coa = None
            resolved_bank_account_kode = None
            if b.ref_bank_index:
                bank_row = row(c.execute(
                    "SELECT ba.kode AS bank_account_kode, ba.coa_kode FROM bank_statements bs "
                    "JOIN bank_accounts ba ON ba.id=bs.account_id "
                    "WHERE bs.index_id=? AND bs.branch_id=? AND bs.arah='DB' "
                    "AND bs.status='STAGING' AND COALESCE(TRIM(bs.ref_module),'')='' "
                    "AND COALESCE(TRIM(bs.ref_kode),'')='' AND ba.is_active=1",
                    (b.ref_bank_index, current_branch),
                ).fetchone())
                if not bank_row or not bank_row.get("coa_kode"):
                    raise HTTPException(404, "Mutasi bank tidak valid atau sudah diklaim oleh modul lain")
                bank_coa = bank_row["coa_kode"]
                resolved_bank_account_kode = bank_row["bank_account_kode"]

            effective_source_coa = bank_coa
            if not b.ref_bank_index and (b.bank_account_kode or b.sumber_coa_kode):
                effective_source_coa, resolved_bank_account_kode = _resolve_source_coa(c, b.bank_account_kode, b.sumber_coa_kode)

            if b.sumber_dana_kode:
                sd_row = row(c.execute(
                    "SELECT kode FROM sumber_dana WHERE kode=? AND is_active=1",
                    (b.sumber_dana_kode,),
                ).fetchone())
                if not sd_row:
                    raise HTTPException(400, f"Sumber dana '{b.sumber_dana_kode}' tidak ditemukan atau tidak aktif.")

            cursor = c.execute(
                """UPDATE petty_cash
                   SET tanggal=?, tipe=?, employee_kode=?, worker_kode=?, pemegang_inisial=?,
                       nominal=?, keterangan=?, cost_center=?, ref_bank_index=?, link_01=?,
                       bank_account_kode=?, sumber_dana_kode=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
                   WHERE index_id=? AND branch_id=? AND status=? AND COALESCE(is_void, 0)=0""",
                (
                    b.tanggal,
                    b.tipe,
                    b.pemegang_employee_kode,
                    b.pemegang_worker_kode,
                    inisial,
                    to_sen(b.nominal),
                    b.keterangan,
                    b.cost_center,
                    b.ref_bank_index,
                    effective_source_coa,
                    resolved_bank_account_kode,
                    b.sumber_dana_kode,
                    actor,
                    index_id,
                    current_branch,
                    TransactionStatus.PENDING.value,
                ),
            )
            if cursor.rowcount != 1:
                raise HTTPException(409, "Konflik pembaruan draf: status kas kecil telah berubah.")

            updated_pc = row(c.execute(
                "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=?",
                (index_id, current_branch),
            ).fetchone())
            write_audit(
                c,
                table="petty_cash",
                record_id=index_id,
                action="UPDATE",
                old_value=pc,
                new_value=updated_pc,
                user=actor,
            )

            return {"ok": True, "index_id": index_id, "status": TransactionStatus.PENDING.value}
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.post("/{index_id}/disburse")
def disburse_petty_cash(
    index_id: str,
    b: PettyCashDisburseBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = _actor_username(user)
    with db() as c:
        def _do_action():
            current_branch = get_current_branch_id(c)
            c.lock_transaction_key(f"petty-cash-doc:{current_branch}:{index_id}")
            pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone())
            if not pc:
                raise HTTPException(404, "Kas kecil tidak ditemukan.")

            if pc.get('branch_id', current_branch) != current_branch:
                raise HTTPException(403, "Otorisasi ditolak. Kas kecil ini milik cabang lain.")

            if pc['status'] != TransactionStatus.PENDING.value:
                raise HTTPException(400, f"Hanya kas kecil PENDING yang dapat dicairkan (status saat ini: {pc['status']}).")

            if pc['tipe'] != 'KELUAR':
                raise HTTPException(400, "Pencairan hanya berlaku untuk kas kecil KELUAR.")

            # Fleksibilitas wewenang operasional: Siapapun pemegang hak akses kas kecil (termasuk staf merangkap) dapat mencairkan draf.
            # Identitas pembuat (created_by) dan pencair (posted_by) tetap tercatat mandiri di audit trail.




            check_period_lock(c, pc['tanggal'])

            today_str = get_current_date_str()

            # Conditionally resolve bank account or kas
            from core.settings import get_head_branch_id
            head_branch_id = get_head_branch_id(c)
            bank_coa = None
            resolved_bank_account_kode = None
            effective_ref_bank = b.ref_bank_index or pc.get('ref_bank_index')
            if effective_ref_bank:
                bank_row = row(c.execute(
                    "SELECT ba.kode AS bank_account_kode, ba.coa_kode, bs.nominal FROM bank_statements bs "
                    "JOIN bank_accounts ba ON ba.id=bs.account_id "
                    "WHERE bs.index_id=? AND bs.branch_id=? AND bs.arah='DB' "
                    "AND ( "
                    "  (bs.status='STAGING' AND COALESCE(TRIM(bs.ref_module),'')='') "
                    "  OR "
                    "  (bs.status='POSTED' AND bs.ref_module='petty_cash' AND bs.ref_kode=?) "
                    ") AND ba.is_active=1",
                    (effective_ref_bank, current_branch, index_id),
                ).fetchone())
                if not bank_row or not bank_row.get("coa_kode"):
                    raise HTTPException(404, "Mutasi bank tidak valid atau sudah diklaim oleh modul lain")
                if int(bank_row.get("nominal", 0)) != int(pc["nominal"]):
                    raise HTTPException(
                        400,
                        f"Nominal transaksi ({from_sen(int(pc['nominal']))}) tidak sama dengan nominal mutasi bank "
                        f"({from_sen(int(bank_row.get('nominal', 0)))}). Nominal transaksi wajib persis sesuai rekening koran."
                    )
                bank_coa = bank_row["coa_kode"]
                resolved_bank_account_kode = bank_row["bank_account_kode"]
                claim_bank_statement(
                    c,
                    index_id=effective_ref_bank,
                    ref_module='petty_cash',
                    ref_kode=index_id,
                )
            else:
                bank_coa, resolved_bank_account_kode = _resolve_source_coa(c, b.bank_account_kode, b.sumber_coa_kode)

            # Conditional Update (TOCTOU protection)
            cursor = c.execute(
                "UPDATE petty_cash SET status=?, link_01=?, bank_account_kode=?, ref_bank_index=?, posted_at=CURRENT_TIMESTAMP, posted_by=?, "
                "updated_at=CURRENT_TIMESTAMP, updated_by=? WHERE index_id=? AND status=?",
                (TransactionStatus.OUTSTANDING.value, bank_coa, resolved_bank_account_kode, effective_ref_bank, actor, actor,
                 index_id, TransactionStatus.PENDING.value)
            )
            if cursor.rowcount == 0:
                raise HTTPException(409, "Konflik pencairan: status telah berubah (kemungkinan race condition).")

            journal_tgl = pc['tanggal'] or today_str
            new_journal_kode = generate_kode(c, 'journal', transaction_date=journal_tgl)
            write_journal(c, JournalPayload(tanggal=journal_tgl, no_dokumen=new_journal_kode, modul=SystemModule.KAS_KECIL,
                keterangan=(pc['keterangan'] or '').strip() or f"Dana Operasional: {pc.get('pemegang_inisial') or 'Kas Kecil'}", cost_center=pc['cost_center'],
                source_type='petty_cash',
                source_kode=index_id,
                created_by=actor,
                lines=[
                    JournalLine(require_setting(c, 'akun_kas_kecil', 'Kas Kecil'), debit=from_sen(pc['nominal']),
                                employee_kode=pc['employee_kode'], worker_kode=pc['worker_kode']),
                    JournalLine(bank_coa, kredit=from_sen(pc['nominal'])),
                ]
            ))

            return {"ok": True, "index_id": index_id, "journal_kode": new_journal_kode}
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.post("/pertanggungjawaban")
def pertanggungjawaban(
    b: PettyCashPertjwbBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = _actor_username(user)
    with db() as c:
        def _do_action():
            branch_id = get_current_branch_id(c)
            if not (b.petty_cash_index_id or '').strip():
                emp_p = (b.pemegang_employee_kode or '').strip() or None
                wrk_p = (b.pemegang_worker_kode or '').strip() or None
                if not (bool(emp_p) ^ bool(wrk_p)):
                    raise HTTPException(400, "Wajib menyertakan petty_cash_index_id ATAU tepat satu pemegang (pemegang_employee_kode / pemegang_worker_kode)")
                cond_h = "employee_kode=?" if emp_p else "worker_kode=?"
                h_val = emp_p or wrk_p
                pc_trigger = row(c.execute(f"SELECT * FROM petty_cash WHERE {cond_h} AND branch_id=? AND tipe='KELUAR' AND status IN ('OUTSTANDING','PARTIAL') AND is_void=0 AND is_active=1 ORDER BY tanggal ASC, created_at ASC LIMIT 1", (h_val, branch_id)).fetchone())
                if not pc_trigger:
                    raise HTTPException(404, "Tidak ditemukan voucher dana kas kecil terbuka untuk pemegang ini pada cabang aktif")
                b.petty_cash_index_id = pc_trigger['index_id']
            else:
                pc_trigger = row(c.execute(
                    "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=? "
                    "AND tipe='KELUAR' AND is_void=0 AND is_active=1",
                    (b.petty_cash_index_id, branch_id),
                ).fetchone())
                if not pc_trigger:
                    raise HTTPException(404, "Kas kecil tidak ditemukan pada cabang aktif")
            if not b.is_draft:
                check_period_lock(c, b.tanggal)
            else:
                _require_iso_date(b.tanggal)
            if pc_trigger['status'] not in (
                TransactionStatus.OUTSTANDING.value,
                TransactionStatus.PARTIAL.value,
            ):
                raise HTTPException(
                    400,
                    f"Kas kecil berstatus {pc_trigger['status']} tidak dapat dipertanggungjawabkan.",
                )
            if any(line.tanggal_nota > b.tanggal for line in b.lines):
                raise HTTPException(400, "Tanggal nota tidak boleh melewati tanggal pertanggungjawaban")

            pemegang_emp = pc_trigger['employee_kode']
            pemegang_worker = pc_trigger['worker_kode']
            if bool(pemegang_emp) == bool(pemegang_worker):
                raise HTTPException(409, "Dokumen kas kecil harus memiliki tepat satu pemegang")
            pemegang_inisial = get_pemegang_inisial(pemegang_emp, pemegang_worker)
            holder_lock = f"EMP:{pemegang_emp}" if pemegang_emp else f"WRK:{pemegang_worker}"
            c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")

            for line in b.lines:
                coa = row(c.execute(
                    "SELECT kode FROM coa WHERE kode=? AND is_active=1 AND is_leaf=1",
                    (line.coa_kode,),
                ).fetchone())
                if not coa:
                    raise HTTPException(400, f"COA beban {line.coa_kode} tidak valid atau tidak aktif")

                if line.cost_center:
                    # ==============================================================================
                    # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (line.cost_center,)).fetchone())
                    # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
                    #     raise HTTPException(400, f"Proyek '{line.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
                    # ==============================================================================
                    assert_active_cost_center(c, line.cost_center, context="Transaksi biaya")

                if line.rab_komponen_kode:
                    if not line.cost_center:
                        raise HTTPException(
                            400,
                            f"Baris nota yang menaut komponen RAB '{line.rab_komponen_kode}' wajib memilih Pusat Biaya / Proyek.",
                        )
                    valid_rab = c.execute(
                        """
                        SELECT rk.kode
                        FROM rab_komponen rk
                        JOIN rab_item ri ON ri.kode = rk.item_kode
                        JOIN rab_kelompok rkel ON rkel.kode = ri.kelompok_kode
                        JOIN rab_fase rf ON rf.kode = rkel.fase_kode
                        JOIN rab_version rv ON rv.kode = rf.version_kode
                        JOIN rab_project rp ON rp.kode = rv.project_kode
                        WHERE rk.kode = :komponen_kode
                          AND rp.cost_center = :cost_center
                          AND rp.branch_id = :branch_id
                          AND rv.status = 'APPROVED'
                          AND COALESCE(rv.is_active, 1) = 1
                        """,
                        {
                            "komponen_kode": line.rab_komponen_kode,
                            "cost_center": line.cost_center,
                            "branch_id": branch_id,
                        },
                    ).fetchone()
                    if not valid_rab:
                        raise HTTPException(
                            400,
                            f"Komponen RAB '{line.rab_komponen_kode}' tidak ditemukan, belum APPROVED, atau bukan milik proyek '{line.cost_center}'.",
                        )

            total_nota_dec = sum((l.nominal for l in b.lines), from_sen(0))
            total_nota_sen = sum(to_sen(l.nominal) for l in b.lines)

            # ── AUTO-DRAIN / SPILL-OVER LOGIC (FUNGIBLE PIUTANG POOL) ──
            if pemegang_emp:
                cond = "employee_kode=?"
                param = pemegang_emp
            else:
                cond = "worker_kode=?"
                param = pemegang_worker
            
            open_docs = c.execute(f"""
                SELECT index_id, nominal, tanggal 
                FROM petty_cash 
                WHERE {cond} 
                  AND tipe='KELUAR' 
                  AND status IN ('OUTSTANDING', 'PARTIAL') 
                  AND is_void=0 AND is_active=1 AND branch_id=?
                ORDER BY tanggal ASC, created_at ASC
            """, (param, branch_id)).fetchall()

            docs_with_sisa = []
            global_sisa = 0
            for doc in open_docs:
                dana_terpakai = _active_petty_cash_used_sen(c, doc['index_id'])
                doc_sisa = doc['nominal'] - dana_terpakai
                if doc_sisa > 0:
                    docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
                    global_sisa += doc_sisa

            if b.is_draft:
                if b.draft_id:
                    existing_draft = row(c.execute(
                        "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=? AND tipe='PERTANGGUNGJAWABAN' AND status='PENDING' AND is_void=0",
                        (b.draft_id, branch_id)
                    ).fetchone())
                    if not existing_draft:
                        raise HTTPException(404, "Draf pertanggungjawaban tidak ditemukan atau sudah tidak aktif")
                    ptjwb_id = b.draft_id
                    c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id=?", (ptjwb_id,))
                    c.execute(
                        "UPDATE petty_cash SET tanggal=?, nominal=?, keterangan=?, updated_at=CURRENT_TIMESTAMP, updated_by=? "
                        "WHERE index_id=? AND branch_id=?",
                        (b.tanggal, total_nota_sen, b.keterangan or '', actor, ptjwb_id, branch_id)
                    )
                else:
                    ts_compact = re.sub(r"\D", "", get_current_time_str())[:14] or get_current_date_str().replace("-", "")
                    ptjwb_id = f"DRF-PTJWB-{ts_compact}"
                    c.execute(
                        "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
                        "pemegang_inisial,nominal,keterangan,status,created_by,posted_at,posted_by,branch_id,link_02) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            ptjwb_id, b.tanggal, 'PERTANGGUNGJAWABAN', pemegang_emp,
                            pemegang_worker, pemegang_inisial, total_nota_sen,
                            b.keterangan or '', TransactionStatus.PENDING.value,
                            actor, '', '', branch_id, b.petty_cash_index_id
                        )
                    )

                for idx, line in enumerate(b.lines):
                    c.execute(
                        "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
                        "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
                        "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            ptjwb_id, idx + 1, line.tanggal_nota, line.no_nota or '',
                            line.keterangan, to_sen(line.nominal), line.coa_kode, line.cost_center,
                            line.rab_komponen_kode, line.rab_ref_meta or '', actor, b.petty_cash_index_id
                        )
                    )

                return {
                    "ok": True,
                    "draft_id": ptjwb_id,
                    "is_draft": True,
                    "total_nota": str(total_nota_dec),
                    "total_nota_sen": total_nota_sen,
                    "pesan": "Draf pertanggungjawaban berhasil disimpan sebagai catatan kerja.",
                }

            if total_nota_sen > global_sisa:
                raise HTTPException(
                    400,
                    f"Total nota melebihi sisa dana kas kecil gabungan ({from_sen(global_sisa)}). "
                    "Auto-Drain dibatalkan karena plafon tidak cukup."
                )

            if b.draft_id:
                existing_draft = row(c.execute(
                    "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=? AND tipe='PERTANGGUNGJAWABAN' AND status='PENDING' AND is_void=0",
                    (b.draft_id, branch_id)
                ).fetchone())
                if not existing_draft:
                    raise HTTPException(404, "Draf pertanggungjawaban tidak ditemukan atau sudah tidak aktif")
                draft_id = b.draft_id
                c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id=?", (draft_id,))
                c.execute("DELETE FROM petty_cash WHERE index_id=? AND branch_id=?", (draft_id, branch_id))
            
            ptjwb_id = generate_kode(c, 'petty_cash_pertanggungjawaban', transaction_date=b.tanggal)
            posted_at = get_current_time_str()

            raw_desc = (b.keterangan or '').strip()
            final_desc = raw_desc if raw_desc else f"Pertanggungjawaban Kas Kecil: {pemegang_inisial}"
            c.execute(
                "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
                "pemegang_inisial,nominal,keterangan,status,created_by,posted_at,posted_by,branch_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    ptjwb_id, b.tanggal, 'PERTANGGUNGJAWABAN', pemegang_emp,
                    pemegang_worker, pemegang_inisial, total_nota_sen,
                    final_desc, TransactionStatus.LUNAS.value,
                    actor, posted_at, actor, branch_id,
                ),
            )
            beban_lines = []
            
            remaining_lines = [
                {
                    "tanggal_nota": l.tanggal_nota,
                    "no_nota": l.no_nota,
                    "keterangan": l.keterangan,
                    "coa_kode": l.coa_kode,
                    "cost_center": l.cost_center,
                    "rab_komponen_kode": l.rab_komponen_kode,
                    "rab_ref_meta": l.rab_ref_meta or '',
                    "nominal_sen": to_sen(l.nominal),
                }
                for l in b.lines
            ]
            
            for doc in docs_with_sisa:
                if not remaining_lines:
                    break
                
                doc_sisa = doc['sisa']
                used_in_this_doc = 0
                max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
                
                while remaining_lines and doc_sisa > 0:
                    line = remaining_lines[0]
                    alloc_amount = min(line['nominal_sen'], doc_sisa)
                    
                    max_id += 1
                    c.execute(
                        "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
                        "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
                        "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            doc['index_id'], max_id, line['tanggal_nota'], line['no_nota'],
                            line['keterangan'], alloc_amount, line['coa_kode'], line['cost_center'],
                            line['rab_komponen_kode'], line['rab_ref_meta'], actor, ptjwb_id,
                        ),
                    )
                    
                    beban_lines.append(JournalLine(
                        coa_kode=line['coa_kode'], debit=from_sen(alloc_amount), 
                        keterangan=line['keterangan'], cost_center=line['cost_center']
                    ))
                    
                    used_in_this_doc += alloc_amount
                    doc_sisa -= alloc_amount
                    line['nominal_sen'] -= alloc_amount
                    
                    if line['nominal_sen'] <= 0:
                        remaining_lines.pop(0)

                # Update doc status
                dana_terpakai_sebelumnya = doc['nominal'] - doc['sisa']
                new_terpakai = dana_terpakai_sebelumnya + used_in_this_doc
                status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
                c.execute(
                    "UPDATE petty_cash SET status=?,updated_at=CURRENT_TIMESTAMP,updated_by=? "
                    "WHERE index_id=? AND branch_id=?",
                    (status, actor, doc['index_id'], branch_id),
                )
                if c.rowcount != 1:
                    raise HTTPException(409, "Status sumber dana berubah saat pertanggungjawaban diproses")

            # 3. JURNAL GLOBAL SPILL-OVER
            beban_lines.append(JournalLine(require_setting(c, 'akun_kas_kecil', 'Kas Kecil'), kredit=total_nota_dec,
                                           employee_kode=pemegang_emp, worker_kode=pemegang_worker))

            write_journal(c, JournalPayload(tanggal=b.tanggal, no_dokumen=ptjwb_id, modul=SystemModule.KAS_KECIL,
                keterangan=final_desc,
                source_type='petty_cash',
                source_kode=ptjwb_id,
                created_by=actor,
                lines=beban_lines
            ))

            return {
                "ok": True,
                "settlement_id": ptjwb_id,
                "total_nota": str(total_nota_dec),
                "total_nota_sen": total_nota_sen,
                "pesan": "Pertanggungjawaban berhasil diproses",
            }
        return ensure_idempotency(c, idempotency_key, _do_action)

# [FROZEN SECTION] Modul konversi kas kecil ke kasbon telah dikunci.
@router.post("/{index_id}/konversi-kasbon")
def konversi(
    index_id: str,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = _actor_username(user)
    with db() as c:
        def _do_action():
            branch_id = get_current_branch_id(c)
            c.lock_transaction_key(f"petty-cash-convert:{branch_id}:{index_id}")

            pc = row(c.execute(
                "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=? AND is_void=0 AND is_active=1",
                (index_id, branch_id)
            ).fetchone())
            if not pc:
                raise HTTPException(404, "Kas kecil tidak ditemukan atau bukan milik cabang aktif.")

            eligible_states = {
                TransactionStatus.OUTSTANDING.value,
                TransactionStatus.PARTIAL.value,
            }
            if pc["status"] not in eligible_states:
                raise HTTPException(
                    400,
                    f"Kas kecil berstatus {pc['status']} tidak dapat dikonversi ke kasbon."
                )

            check_period_lock(c, pc['tanggal'])

            if pc.get("ref_kasbon_kode"):
                raise HTTPException(400, "Sudah pernah dikonversi ke kasbon sebelumnya.")

            has_emp = bool(pc.get("employee_kode"))
            has_wrk = bool(pc.get("worker_kode"))
            if not (has_emp ^ has_wrk):
                raise HTTPException(400, "Kas kecil harus memiliki tepat satu pemegang personil (Karyawan ATAU Tukang).")

            total_nota_val = _active_petty_cash_used_sen(c, pc["index_id"])

            sisa_sen = int(pc["nominal"]) - int(total_nota_val or 0)
            if sisa_sen <= 0:
                raise HTTPException(400, "Tidak ada sisa untuk dikonversi.")
            sisa_dec = from_sen(sisa_sen)

            if has_emp:
                tipe_kasbon = 'KARYAWAN'
                emp = row(c.execute("SELECT kode, nama FROM employees WHERE kode=?", (pc["employee_kode"],)).fetchone())
                nama_penerima = emp["nama"] if emp else f"Emp-{pc['employee_kode']}"
                emp_kode = pc["employee_kode"]
                wrk_kode = None
            else:
                tipe_kasbon = 'TUKANG'
                wrk = row(c.execute("SELECT kode, nama FROM workers WHERE kode=?", (pc["worker_kode"],)).fetchone())
                nama_penerima = wrk["nama"] if wrk else f"Wrk-{pc['worker_kode']}"
                emp_kode = None
                wrk_kode = pc["worker_kode"]

            akun_kasbon = get_akun_kasbon_by_tipe(c, tipe_kasbon)
            akun_kk = require_setting(c, "akun_kas_kecil", "Kas Kecil")

            tanggal = pc["tanggal"]
            no_kb = generate_kode(c, 'kasbon', transaction_date=tanggal)

            c.execute(
                """INSERT INTO kasbon(kode, tanggal, tipe, worker_kode, employee_kode,
                   nama_penerima, cost_center, nominal, keterangan, no_ref_eksternal, branch_id, is_synced)
                   VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                (no_kb, tanggal, tipe_kasbon, wrk_kode, emp_kode,
                 nama_penerima, pc["cost_center"] or None,
                 sisa_sen, f"Konversi sisa kas kecil {pc['index_id']}",
                 pc.get("ref_bank_index") or "", branch_id)
            )

            write_journal(c, JournalPayload(created_by=actor, tanggal=tanggal, no_dokumen=no_kb, modul=SystemModule.KASBON,
                keterangan=f"Konversi sisa KK {pc['index_id']} ke Kasbon",
                cost_center=pc["cost_center"] or "",
                source_type='kasbon',
                source_kode=no_kb,
                lines=[
                    JournalLine(coa_kode=akun_kasbon, debit=sisa_dec, employee_kode=emp_kode, worker_kode=wrk_kode),
                    JournalLine(coa_kode=akun_kk, kredit=sisa_dec, employee_kode=emp_kode, worker_kode=wrk_kode),
                ]
            ))
            c.execute("UPDATE petty_cash SET ref_kasbon_kode=?, status='KONVERSI' WHERE index_id=? AND branch_id=?", (no_kb, pc["index_id"], branch_id))
            if c.rowcount != 1:
                raise HTTPException(409, "Gagal memperbarui status kas kecil.")

            return {"ok": True, "no_kasbon": no_kb, "kasbon_kode": no_kb, "nominal": sisa_dec}
        return ensure_idempotency(c, idempotency_key, _do_action)

@router.post("/refund-global")
def refund_global(b: PettyCashGlobalRefundBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    if bool(b.pemegang_employee_kode) == bool(b.pemegang_worker_kode):
        raise HTTPException(400, "Isi tepat satu pemegang: pemegang_employee_kode ATAU pemegang_worker_kode.")
    
    actor = _actor_username(user)
    
    with db() as c:
        def _do_action():
            branch_id = get_current_branch_id(c)
            head_branch_id = get_head_branch_id(c)
            holder_lock = f"EMP:{b.pemegang_employee_kode}" if b.pemegang_employee_kode else f"WRK:{b.pemegang_worker_kode}"
            c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")

            refund_date = (b.tanggal or "").strip() or get_current_date_str()
            check_period_lock(c, refund_date)

            # 1. Validasi Akun Bank/Kas Tujuan (Data-Blind, Zero-Hardcode)
            akun_kk = require_setting(c, "akun_kas_kecil", "Kas Kecil")
            target_coa_kode = (b.akun_tujuan_kode or "").strip()
            if not target_coa_kode:
                raise HTTPException(400, "Akun tujuan pengembalian kas kecil wajib diisi.")
            if target_coa_kode == akun_kk:
                raise HTTPException(400, "Akun tujuan tidak boleh sama dengan akun Kas Kecil.")

            coa_row = row(c.execute(
                "SELECT c.kode, c.is_active, c.is_leaf, c.is_contra, "
                "COALESCE(c.anchor_1, '') AS anchor_1, "
                "cat.report_type, cat.normal_balance "
                "FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
                "WHERE c.kode = ?",
                (target_coa_kode,),
            ).fetchone())
            if (
                not coa_row
                or int(coa_row.get("is_active") or 0) != 1
                or int(coa_row.get("is_leaf") or 0) != 1
                or int(coa_row.get("is_contra") or 0) != 0
                or coa_row.get("report_type") != "BS"
                or coa_row.get("normal_balance") != "D"
            ):
                raise HTTPException(
                    400,
                    "Rekening/akun tujuan tidak valid. Harap pilih akun Kas/Bank aktif (leaf, non-kontra).",
                )

            is_active_bank_coa = bool(row(c.execute(
                "SELECT id FROM bank_accounts WHERE coa_kode = ? AND is_active = 1 AND branch_id = ?",
                (target_coa_kode, head_branch_id),
            ).fetchone()))
            akun_kas_setting = (get_setting(c, "akun_kas", "") or "").strip()
            is_sumber_dana_cash = bool(_scalar(
                c,
                "SELECT 1 FROM sumber_dana WHERE coa_kode = ? AND is_active = 1 "
                "AND UPPER(jenis) = 'CASH' AND branch_id IN (?, ?) LIMIT 1",
                (target_coa_kode, branch_id, head_branch_id),
            ))
            is_cash_physical = (
                coa_row["anchor_1"] == "ROLE_CASH_PHYSICAL"
                or (akun_kas_setting != "" and target_coa_kode == akun_kas_setting)
                or is_sumber_dana_cash
            )
            if not (is_active_bank_coa or is_cash_physical):
                raise HTTPException(400, "Rekening tujuan tidak valid. Harap pilih akun Bank atau Kas Fisik aktif.")
            
            # 2. Identifikasi Entitas (Pemegang Kas)
            if b.pemegang_employee_kode:
                cond, param = "employee_kode=?", b.pemegang_employee_kode
                pemegang_inisial = get_pemegang_inisial(b.pemegang_employee_kode, None)
            else:
                cond, param = "worker_kode=?", b.pemegang_worker_kode
                pemegang_inisial = get_pemegang_inisial(None, b.pemegang_worker_kode)

            # 3. Kumpulkan Seluruh Dokumen yang Masih Terbuka (Floating Pool) s.d. tanggal refund
            open_docs = c.execute(f"""
                SELECT index_id, nominal, tanggal 
                FROM petty_cash 
                WHERE {cond} AND tipe='KELUAR' AND status IN ('OUTSTANDING', 'PARTIAL') AND is_void=0 AND is_active=1 AND branch_id=? AND tanggal <= ?
                ORDER BY tanggal ASC, created_at ASC
            """, (param, branch_id, refund_date)).fetchall()

            docs_with_sisa = []
            global_sisa = 0
            for doc in open_docs:
                dana_terpakai = _active_petty_cash_used_sen(c, doc['index_id'])
                doc_sisa = doc['nominal'] - dana_terpakai
                if doc_sisa > 0:
                    docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
                    global_sisa += doc_sisa

            pengembalian_sen = to_sen(b.nominal)
            if pengembalian_sen > global_sisa:
                raise HTTPException(400, f"Nominal pengembalian (Rp {b.nominal}) melebihi sisa aktual gabungan (Rp {from_sen(global_sisa)}).")

            from core.numbering import generate_kode
            
            # 4. Generate Kode Pembayaran (Payment Receipt) untuk Jurnal Pelunasan
            jnl_kode = generate_kode(c, 'payment', transaction_date=refund_date)

            if b.ref_bank_index:
                from core.audit_links import verify_and_claim_bank_statement
                bank_info = verify_and_claim_bank_statement(
                    c,
                    index_id=b.ref_bank_index,
                    ref_module='petty_cash_refund',
                    ref_kode=jnl_kode,
                    nominal_sen=pengembalian_sen,
                    arah='CR',
                )
                if bank_info.get('coa_kode') != target_coa_kode:
                    raise HTTPException(400, f"Akun tujuan ({target_coa_kode}) tidak sesuai dengan COA rekening bank mutasi ({bank_info.get('coa_kode')}).")

            # 5. Logika Auto-Drain & Injeksi Virtual Line (Anti-Silent Mutation)
            remaining_refund = pengembalian_sen
            for doc in docs_with_sisa:
                if remaining_refund <= 0: break
                
                doc_sisa = doc['sisa']
                alloc_amount = min(remaining_refund, doc_sisa)
                
                max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
                
                # INJEKSI VIRTUAL LINE AGAR RUMUS SUBLEDGER SINKRON
                c.execute(
                    "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by, link_02) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (doc['index_id'], max_id + 1, refund_date, jnl_kode, 'Pengembalian Sisa (Refund Fisik)', alloc_amount, target_coa_kode, None, None, b.ref_bank_index or '', actor, 'REFUND')
                )
                
                # UPDATE STATUS
                new_terpakai = (doc['nominal'] - doc_sisa) + alloc_amount
                new_status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
                c.execute(
                    "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=? AND status IN ('OUTSTANDING', 'PARTIAL')",
                    (new_status, doc['index_id'], branch_id),
                )
                if c.rowcount != 1:
                    raise HTTPException(409, f"Status kasbon '{doc['index_id']}' berubah secara konkuren.")
                remaining_refund -= alloc_amount

            # 6. Pembuatan Jurnal Pembukuan Otomatis
            from core.journal_service import JournalPayload, JournalLine, write_journal
            from core.enums import SystemModule
            
            write_journal(c, JournalPayload(created_by=actor, tanggal=refund_date, no_dokumen=jnl_kode, modul=SystemModule.KAS_KECIL,
                keterangan=f"Refund Global Kas Kecil: {pemegang_inisial}",
                source_type='petty_cash_refund', source_kode=jnl_kode,
                lines=[
                    JournalLine(target_coa_kode, debit=b.nominal),
                    JournalLine(akun_kk, kredit=b.nominal, employee_kode=b.pemegang_employee_kode, worker_kode=b.pemegang_worker_kode)
                ]
            ))

            return {
                "ok": True,
                "kode": jnl_kode,
                "journal_kode": jnl_kode,
                "pesan": f"Global Refund Rp {b.nominal} berhasil diproses via Auto-Drain.",
            }
        return ensure_idempotency(c, idempotency_key, _do_action)


@router.delete("/refund/{refund_kode}")
def void_petty_cash_refund(
    refund_kode: str,
    reason: str = "Void Refund Kas Kecil",
    user: dict = Depends(get_current_user),
):
    actor = _actor_username(user)
    eff_reason = (reason or "").strip() or f"Void Refund Kas Kecil {refund_kode}"
    with db() as c:
        branch_id = get_current_branch_id(c)

        # 1. Verifikasi jurnal sumber ada dan belum di-void
        jh = row(c.execute(
            "SELECT * FROM journal_header "
            "WHERE kode = ? AND source_type = 'petty_cash_refund' AND branch_id = ?",
            (refund_kode, branch_id),
        ).fetchone())
        if not jh:
            raise HTTPException(404, f"Dokumen refund kas kecil '{refund_kode}' tidak ditemukan pada cabang aktif.")
        if int(jh.get("is_void") or 0) == 1:
            raise HTTPException(400, f"Refund kas kecil '{refund_kode}' sudah dibatalkan sebelumnya.")

        # 2. Check period lock pada tanggal jurnal sumber
        check_period_lock(c, jh["tanggal"])

        # 3. Ambil baris asli subledger refund & pastikan konsisten fail-closed
        orig_lines = rows(c.execute(
            "SELECT pcl.*, pc.employee_kode, pc.worker_kode, pc.nominal AS parent_nominal, "
            "pc.is_void AS parent_is_void, pc.status AS parent_status "
            "FROM petty_cash_lines pcl "
            "JOIN petty_cash pc ON pc.index_id = pcl.petty_cash_index_id "
            "WHERE pcl.no_nota = ? AND COALESCE(pcl.link_02, '') = 'REFUND' AND pc.branch_id = ? "
            "ORDER BY pcl.petty_cash_index_id ASC, pcl.id ASC",
            (refund_kode, branch_id),
        ).fetchall())
        if not orig_lines:
            raise HTTPException(409, f"Baris subledger untuk refund '{refund_kode}' tidak ditemukan; pembatalan ditolak.")
        if any(int(line.get("nominal") or 0) <= 0 for line in orig_lines):
            raise HTTPException(409, f"Nominal baris subledger refund '{refund_kode}' tidak valid; pembatalan ditolak.")

        existing_rev = _scalar(
            c,
            "SELECT COUNT(*) FROM petty_cash_lines pcl "
            "JOIN petty_cash pc ON pc.index_id = pcl.petty_cash_index_id "
            "WHERE pcl.no_nota = ? AND pc.branch_id = ?",
            (f"REV-{refund_kode}", branch_id),
        )
        if int(existing_rev or 0) > 0:
            raise HTTPException(409, f"Baris pembalik subledger 'REV-{refund_kode}' sudah ada; pembatalan ditolak.")

        holders = sorted({
            (f"EMP:{line['employee_kode']}" if line.get("employee_kode") else f"WRK:{line.get('worker_kode')}")
            for line in orig_lines
        })
        if len(holders) != 1 or holders[0].endswith(":None"):
            raise HTTPException(409, "Pemegang dana pada baris subledger refund tidak konsisten.")

        # 4. Lock transaksi pemegang dana konsisten dengan refund_global & del_petty_cash
        c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holders[0]}")

        # 5. Guard finalisasi rekonsiliasi bank (petty_cash_refund & journal)
        finalized_bs = c.execute(
            "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
            "FROM bank_statements bs "
            "JOIN bank_reconciliation_header brh "
            "  ON brh.account_id = bs.account_id "
            " AND brh.periode = substr(bs.tanggal, 1, 7) "
            " AND brh.branch_id = bs.branch_id "
            "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
            "  AND bs.ref_module IN ('petty_cash_refund', 'journal') "
            "  AND bs.ref_kode = ? LIMIT 1",
            (branch_id, refund_kode),
        ).fetchone()
        if finalized_bs:
            raise HTTPException(
                409,
                f"Tidak dapat membatalkan refund {refund_kode}: mutasi bank '{finalized_bs['index_id']}' "
                f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi.",
            )

        # 6. Dual-unclaim bank_statements sebelum void_journal
        from core.audit_links import unclaim_bank_statement_by_ref
        for mod in ("petty_cash_refund", "journal"):
            matched_bs = c.execute(
                "SELECT index_id FROM bank_statements WHERE ref_module = ? AND ref_kode = ? AND branch_id = ?",
                (mod, refund_kode, branch_id),
            ).fetchone()
            if unclaim_bank_statement_by_ref(c, ref_module=mod, ref_kode=refund_kode) and matched_bs:
                c.execute(
                    "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                    (matched_bs["index_id"], branch_id),
                )

        # 7. Void jurnal refund (membuat jurnal balik REV-{refund_kode})
        rev_journal_kode = void_journal(c, no_dokumen=refund_kode, reason=eff_reason, void_by=actor)

        # 8. Catat pembatalan subledger secara append-only (baris kontra negatif)
        affected_doc_ids = []
        seen_docs = set()
        for orig in orig_lines:
            pid = orig["petty_cash_index_id"]
            if pid not in seen_docs:
                seen_docs.add(pid)
                affected_doc_ids.append(pid)
            max_id = _scalar(
                c,
                "SELECT COALESCE(MAX(id), 0) FROM petty_cash_lines WHERE petty_cash_index_id = ?",
                (pid,),
            )
            c.execute(
                "INSERT INTO petty_cash_lines("
                "petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, "
                "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by, link_02"
                ") VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    pid,
                    int(max_id) + 1,
                    orig["tanggal_nota"],
                    f"REV-{refund_kode}",
                    f"Reversal void refund kas kecil {refund_kode}",
                    -int(orig["nominal"]),
                    orig["coa_kode"],
                    orig.get("cost_center"),
                    orig.get("rab_komponen_kode"),
                    orig.get("rab_ref_meta") or "",
                    actor,
                    "",
                ),
            )

        # 9. Hitung ulang status setiap petty_cash induk terdampak
        for pid in affected_doc_ids:
            parent = row(c.execute(
                "SELECT nominal, status, is_void FROM petty_cash WHERE index_id = ? AND branch_id = ?",
                (pid, branch_id),
            ).fetchone())
            if not parent or int(parent.get("is_void") or 0) == 1:
                raise HTTPException(409, f"Dokumen kas kecil induk '{pid}' tidak ditemukan atau sudah VOID.")
            used_sen = _active_petty_cash_used_sen(c, pid)
            if used_sen < 0:
                raise HTTPException(409, f"Saldo pemakaian kas kecil '{pid}' menjadi negatif; pembatalan ditolak.")
            if used_sen == 0:
                new_status = TransactionStatus.OUTSTANDING.value
            elif used_sen < int(parent["nominal"]):
                new_status = TransactionStatus.PARTIAL.value
            else:
                new_status = TransactionStatus.LUNAS.value
            c.execute(
                "UPDATE petty_cash SET status = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? "
                "WHERE index_id = ? AND branch_id = ?",
                (new_status, actor, pid, branch_id),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"Gagal memperbarui status dokumen kas kecil '{pid}'.")

        # 10. Audit trail
        write_audit(
            c,
            table="journal_header",
            record_id=refund_kode,
            action="UPDATE",
            old_value=jh,
            new_value={
                "is_void": 1,
                "reversal_kode": rev_journal_kode,
                "affected_petty_cash": affected_doc_ids,
            },
            user=actor,
        )

        return {
            "ok": True,
            "refund_kode": refund_kode,
            "reversal_kode": rev_journal_kode,
            "affected_petty_cash": affected_doc_ids,
            "pesan": f"Refund kas kecil {refund_kode} berhasil dibatalkan.",
        }

def cascade_void_petty_cash(c, index_id: str, branch_id: int, actor: str, reason: str = 'Void kas kecil'):
    """
    Void kas kecil secara tuntas & non-destructive (Zero-Hanging Residual):
    - Jika tipe PERTANGGUNGJAWABAN: void jurnal beban GL, tandai dokumen pertanggungjawaban VOID
      sebelum menghitung ulang status dana induk (OUTSTANDING / PARTIAL), dan pertahankan baris
      petty_cash_lines sebagai jejak audit.
    - Jika tipe KELUAR (Advance): unclaim bank jika ada, void jurnal pencairan,
      cascade-void semua pertanggungjawaban anak beserta jurnal bebannya, dan pertahankan rincian nota.
    """
    pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=? AND branch_id=?", (index_id, branch_id)).fetchone())
    if not pc:
        return {"ok": False, "reason": "not_found"}

    if pc.get('is_void') == 1 or pc.get('status') == TransactionStatus.VOID.value:
        return {"ok": True, "already_void": True}

    if pc['tipe'] == 'PERTANGGUNGJAWABAN':
        # 1. Void GL Journal pertanggungjawaban
        from core.audit_links import unclaim_bank_statement_by_ref
        linked_journals = c.execute(
            "SELECT kode FROM journal_header "
            "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
            "AND is_void = 0 AND branch_id = ?",
            (pc['index_id'], pc['index_id'], branch_id)
        ).fetchall()
        for j in linked_journals:
            fin_jnl_bs = c.execute(
                "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
                "FROM bank_statements bs "
                "JOIN bank_reconciliation_header brh "
                "  ON brh.account_id = bs.account_id "
                " AND brh.periode = substr(bs.tanggal, 1, 7) "
                " AND brh.branch_id = bs.branch_id "
                "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
                "  AND bs.ref_module = 'journal' AND bs.ref_kode = ? LIMIT 1",
                (branch_id, j['kode']),
            ).fetchone()
            if fin_jnl_bs:
                raise HTTPException(
                    409,
                    f"Mutasi bank '{fin_jnl_bs['index_id']}' berada pada periode rekonsiliasi ({fin_jnl_bs['periode']}) yang sudah difinalisasi.",
                )
        for j in linked_journals:
            matched_jnl_bs = c.execute(
                "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                (j['kode'], branch_id),
            ).fetchone()
            if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=j['kode']) and matched_jnl_bs:
                c.execute(
                    "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                    (matched_jnl_bs['index_id'], branch_id),
                )
            void_journal(c, j['kode'], reason=reason, void_by=actor)

        # 2. Cari dana induk yang dialokasikan nota pertanggungjawaban ini
        parent_docs = c.execute(
            "SELECT DISTINCT petty_cash_index_id FROM petty_cash_lines WHERE link_02 = ?",
            (index_id,)
        ).fetchall()

        # 3. WAJIB KRITIS: Tandai dokumen pertanggungjawaban sebagai VOID SEBELUM hitung ulang induk,
        # sementara baris petty_cash_lines dipertahankan utuh (non-destructive audit trail).
        c.execute(
            "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
            (actor, index_id, branch_id)
        )

        # 4. Hitung ulang status dana induk menggunakan saldo aktif (mengecualikan pertanggungjawaban VOID)
        for p in parent_docs:
            pid = p['petty_cash_index_id']
            parent = row(c.execute("SELECT nominal, status, is_void FROM petty_cash WHERE index_id = ? AND branch_id = ?", (pid, branch_id)).fetchone())
            if parent and not parent.get('is_void'):
                used_sen = _active_petty_cash_used_sen(c, pid)
                if used_sen == 0:
                    new_status = TransactionStatus.OUTSTANDING.value
                elif used_sen < parent['nominal']:
                    new_status = TransactionStatus.PARTIAL.value
                else:
                    new_status = TransactionStatus.LUNAS.value
                c.execute(
                    "UPDATE petty_cash SET status = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
                    (new_status, actor, pid, branch_id)
                )
        return {"ok": True, "type": "PERTANGGUNGJAWABAN"}

    else:
        # Tipe KELUAR / Advance
        from core.audit_links import unclaim_bank_statement_by_ref
        child_ptjwb_rows = c.execute(
            "SELECT DISTINCT link_02, no_nota FROM petty_cash_lines WHERE petty_cash_index_id = ? AND link_02 IS NOT NULL AND link_02 != ''",
            (index_id,)
        ).fetchall()
        linked_journals = c.execute(
            "SELECT kode FROM journal_header "
            "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
            "AND is_void = 0 AND branch_id = ?",
            (pc['index_id'], pc['index_id'], branch_id)
        ).fetchall()

        # Guard fail-closed: pastikan seluruh mutasi bank terkait tidak berada pada periode yang sudah difinalisasi
        ref_pairs = [('petty_cash', index_id)]
        for j in linked_journals:
            ref_pairs.append(('journal', j['kode']))
        for ch in child_ptjwb_rows:
            ptj_id = ch['link_02']
            if ptj_id == 'REFUND' and ch['no_nota']:
                active_ref = c.execute(
                    "SELECT 1 FROM journal_header WHERE kode = ? AND branch_id = ? AND is_void = 0",
                    (ch['no_nota'], branch_id),
                ).fetchone()
                if active_ref:
                    ref_pairs.append(('petty_cash_refund', ch['no_nota']))
                    ref_pairs.append(('journal', ch['no_nota']))
            elif ptj_id and ptj_id != 'REFUND':
                ptj_j_rows = c.execute(
                    "SELECT kode FROM journal_header WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) AND is_void = 0 AND branch_id = ?",
                    (ptj_id, ptj_id, branch_id)
                ).fetchall()
                for pj in ptj_j_rows:
                    ref_pairs.append(('journal', pj['kode']))
        for r_mod, r_kod in ref_pairs:
            fin_bs = c.execute(
                "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
                "FROM bank_statements bs "
                "JOIN bank_reconciliation_header brh "
                "  ON brh.account_id = bs.account_id "
                " AND brh.periode = substr(bs.tanggal, 1, 7) "
                " AND brh.branch_id = bs.branch_id "
                "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
                "  AND bs.ref_module = ? AND bs.ref_kode = ? LIMIT 1",
                (branch_id, r_mod, r_kod),
            ).fetchone()
            if fin_bs:
                raise HTTPException(
                    409,
                    f"Tidak dapat membatalkan kas kecil {index_id}: mutasi bank '{fin_bs['index_id']}' "
                    f"berada pada periode rekonsiliasi bank ({fin_bs['periode']}) yang sudah difinalisasi.",
                )

        unclaim_bank_statement_by_ref(c, ref_module='petty_cash', ref_kode=index_id)

        # 1. Cascade-void semua dokumen pertanggungjawaban turunan beserta jurnal bebannya
        for ch in child_ptjwb_rows:
            ptj_id = ch['link_02']
            if ptj_id == 'REFUND':
                refund_jnl = ch['no_nota']
                if refund_jnl:
                    refund_jh = c.execute(
                        "SELECT is_void FROM journal_header WHERE kode = ? AND branch_id = ?",
                        (refund_jnl, branch_id),
                    ).fetchone()
                    if refund_jh and int(refund_jh['is_void'] or 0) == 1:
                        continue
                    unclaim_bank_statement_by_ref(c, ref_module='petty_cash_refund', ref_kode=refund_jnl)
                    matched_ref_bs = c.execute(
                        "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                        (refund_jnl, branch_id),
                    ).fetchone()
                    if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=refund_jnl) and matched_ref_bs:
                        c.execute(
                            "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                            (matched_ref_bs['index_id'], branch_id),
                        )
                    void_journal(c, refund_jnl, reason=f"Cascade void refund dari induk {index_id}", void_by=actor)
            else:
                ptj_journals = c.execute(
                    "SELECT kode FROM journal_header WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) AND is_void = 0 AND branch_id = ?",
                    (ptj_id, ptj_id, branch_id)
                ).fetchall()
                for j in ptj_journals:
                    matched_ptj_bs = c.execute(
                        "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                        (j['kode'], branch_id),
                    ).fetchone()
                    if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=j['kode']) and matched_ptj_bs:
                        c.execute(
                            "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                            (matched_ptj_bs['index_id'], branch_id),
                        )
                    void_journal(c, j['kode'], reason=f"Cascade void dari induk {index_id}", void_by=actor)
                c.execute(
                    "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
                    (actor, ptj_id, branch_id)
                )

        # 2. Pertahankan baris petty_cash_lines milik kas kecil induk sebagai audit trail
        # (Jurnal beban & dokumen anak telah di-void secara kaskade di atas)

        # 3. Void jurnal pencairan kas kecil itu sendiri
        for j in linked_journals:
            matched_jnl_bs = c.execute(
                "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                (j['kode'], branch_id),
            ).fetchone()
            if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=j['kode']) and matched_jnl_bs:
                c.execute(
                    "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                    (matched_jnl_bs['index_id'], branch_id),
                )
            void_journal(c, j['kode'], reason=reason, void_by=actor)

        # 4. Tandai kas kecil induk sebagai VOID
        c.execute(
            "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
            (actor, index_id, branch_id)
        )
        return {"ok": True, "type": "KELUAR"}


@router.delete("/{index_id}")
def del_petty_cash(index_id: str, user: dict = Depends(get_current_user)):
    actor = _actor_username(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"petty-cash-doc:{branch_id}:{index_id}")
        pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone())
        if not pc:
            raise HTTPException(404)
        holder_lock = f"EMP:{pc['employee_kode']}" if pc.get("employee_kode") else f"WRK:{pc.get('worker_kode')}"
        c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")

        # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
        current_branch = get_current_branch_id(c)
        if pc.get('branch_id', current_branch) != current_branch:
            raise HTTPException(403, "Otorisasi ditolak. Kas kecil ini milik cabang lain.")
        # ────────────────────────────────────────────────────────────────────

        # ── GUARD: Hanging Settlement Prevention ──────────────────────────────
        if pc['status'] == TransactionStatus.VOID.value or pc.get('is_void') == 1:
            return {"ok": True, "message": "Dokumen sudah dibatalkan sebelumnya."}
        # Status OUTSTANDING, PARTIAL, LUNAS, atau PERTANGGUNGJAWABAN dapat di-void
        if pc['tipe'] == 'KELUAR' and pc['status'] != TransactionStatus.PENDING.value:
            if pc['status'] != TransactionStatus.OUTSTANDING.value or _has_active_petty_cash_settlement(c, index_id):
                raise HTTPException(
                    400,
                    "PERINGATAN, SUDAH ADA DOKUMEN TRANSAKSI, PEMBATALAN akan membuat PENCATATAN tidak SINKRON dan berakibat PERTANGGUNG JAWABAN RUSAK. "
                    "Gunakan formulir SPJ Pertanggungjawaban atau Pengembalian Sisa (Refund)."
                )
        #
        #
        #
            
        has_lines = 0
        #
        #
        # ────────────────────────────────────────────────────────────────────

        if pc['status'] == TransactionStatus.PENDING.value:
            if pc.get("ref_bank_index"):
                fin_pc_bs = c.execute(
                    "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
                    "FROM bank_statements bs "
                    "JOIN bank_reconciliation_header brh "
                    "  ON brh.account_id = bs.account_id "
                    " AND brh.periode = substr(bs.tanggal, 1, 7) "
                    " AND brh.branch_id = bs.branch_id "
                    "WHERE bs.index_id = ? AND bs.branch_id = ? AND bs.status = 'POSTED' LIMIT 1",
                    (pc["ref_bank_index"], current_branch),
                ).fetchone()
                if fin_pc_bs:
                    raise HTTPException(
                        409,
                        f"Mutasi bank '{fin_pc_bs['index_id']}' berada pada periode rekonsiliasi ({fin_pc_bs['periode']}) yang sudah difinalisasi.",
                    )
                from core.audit_links import unclaim_bank_statement
                try:
                    unclaim_bank_statement(
                        c,
                        index_id=pc["ref_bank_index"],
                        ref_module='petty_cash',
                        ref_kode=index_id,
                    )
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=str(e))
            c.execute(
                "UPDATE petty_cash SET is_void=1,status='VOID',updated_at=CURRENT_TIMESTAMP,updated_by=? "
                "WHERE index_id=? AND status='PENDING'",
                (actor, index_id),
            )
            if c.rowcount != 1:
                raise HTTPException(409, "Konflik pembatalan draft: status telah berubah.")
            return {"ok": True}

        _actor_role = (user or {}).get('role', '')
        if not (_actor_role in ('owner', 'admin')) and pc['tanggal'] != get_current_date_str():
            raise HTTPException(400, "Void hanya bisa dilakukan pada hari yang sama dengan tanggal transaksi.")

        check_period_lock(c, pc['tanggal'])
        if pc.get("ref_kasbon_kode"):
            raise HTTPException(400, "Kas kecil ini sudah dikonversi ke kasbon — void kasbon terkait terlebih dahulu sebelum menghapus.")
            
        cascade_void_petty_cash(c, index_id, current_branch, actor, reason='Void Kas Kecil')
        return {"ok": True}
        if False:
            from core.audit_links import unclaim_bank_statement
            try:
                unclaim_bank_statement(c, index_id=pc["ref_bank_index"], ref_module='petty_cash', ref_kode=index_id)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

        # Void SEMUA jurnal GL aktif yang terikat ke dokumen kas kecil ini (pencairan JRNRMB maupun pertanggungjawaban)
        linked_journals = c.execute(
            "SELECT kode FROM journal_header "
            "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
            "AND is_void = 0 AND branch_id = ?",
            (pc['index_id'], pc['index_id'], current_branch)
        ).fetchall()
        for j in linked_journals:
            void_journal(c, j['kode'], reason='Hapus kas kecil', void_by=actor)
        









        c.execute(
            "UPDATE petty_cash SET is_void=1,status='VOID',updated_at=CURRENT_TIMESTAMP,updated_by=? WHERE index_id=?",
            (actor, index_id),
        )
        return {"ok": True}


@router.get("/ops-items")
def get_petty_cash_ops_items():
    with db() as c:
        from core.settings import get_head_branch_id
        head_branch = get_head_branch_id(c)
        prefix = get_setting(c, 'petty_cash_item_prefix', '[ops]')
        
        query = """
            SELECT 
                i.kode,
                i.nama,
                i.satuan,
                i.category_kode,
                cat.nama AS category_nama,
                cat.coa_hpp_kode AS coa_kode,
                coa.nama AS coa_nama
            FROM inv_items i
            JOIN inv_categories cat ON cat.kode = i.category_kode
            LEFT JOIN coa ON coa.kode = cat.coa_hpp_kode
            WHERE i.is_active = 1 
              AND i.jenis = 'JASA'
              AND LOWER(i.nama) LIKE LOWER(?)
            ORDER BY i.nama ASC
        """
        search_pattern = f"{prefix}%"
        items = rows(c.execute(query, (search_pattern,)).fetchall())

        return {
            "prefix": prefix,
            "items": items
        }


@router.get("/settlement-drafts")
def get_settlement_drafts(
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        drafts = rows(c.execute(
            """SELECT p.*, 
                      COALESCE(e.nama, w.nama, 'Tanpa Nama') AS holder_name,
                      COALESCE(e.kode, w.kode, '-') AS holder_code,
                      p.link_02 AS funding_index_id
               FROM petty_cash p
               LEFT JOIN employees e ON e.kode = p.employee_kode
               LEFT JOIN workers w ON w.kode = p.worker_kode
               WHERE p.branch_id = ? AND p.tipe = 'PERTANGGUNGJAWABAN' AND p.status = 'PENDING' AND p.is_void = 0
               ORDER BY p.tanggal DESC, p.created_at DESC
               LIMIT ? OFFSET ?""",
            (branch_id, limit, offset)
        ).fetchall())
        lines_by_parent = {}
        draft_ids = [d['index_id'] for d in drafts if d.get('index_id')]
        for chunk in iter_chunks(draft_ids, 500):
            ph = ",".join("?" for _ in chunk)
            all_lines = rows(c.execute(
                f"""SELECT pl.*, coa.nama AS coa_nama, cc.nama AS cost_center_nama
                    FROM petty_cash_lines pl
                    LEFT JOIN coa ON coa.kode = pl.coa_kode
                    LEFT JOIN cost_centers cc ON cc.kode = pl.cost_center
                    WHERE pl.petty_cash_index_id IN ({ph})
                    ORDER BY pl.id ASC""",
                tuple(chunk)
            ).fetchall())
            for l in all_lines:
                l['nominal'] = from_sen(l['nominal'])
                lines_by_parent.setdefault(l['petty_cash_index_id'], []).append(l)

        for d in drafts:
            d['nominal'] = from_sen(d['nominal'])
            d['lines'] = lines_by_parent.get(d['index_id'], [])
        return drafts


@router.delete("/settlement-drafts/{index_id}")
def delete_settlement_draft(index_id: str, user: dict = Depends(get_current_user)):
    actor = _actor_username(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        draft = row(c.execute(
            "SELECT * FROM petty_cash WHERE index_id = ? AND branch_id = ? "
            "AND tipe = 'PERTANGGUNGJAWABAN' AND status = 'PENDING' AND is_void = 0",
            (index_id, branch_id)
        ).fetchone())
        if not draft:
            raise HTTPException(404, "Draf pertanggungjawaban tidak ditemukan.")
        c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id = ?", (index_id,))
        c.execute("DELETE FROM petty_cash WHERE index_id = ? AND branch_id = ?", (index_id, branch_id))
        write_audit(c, table='petty_cash', record_id=index_id, action='DELETE', old_value=draft, user=actor)
        return {"ok": True, "pesan": f"Draf {index_id} berhasil dihapus."}
