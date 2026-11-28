# LAMPIRAN KODE VERBATIM, SKRIP UJI, DAN LOG PYTEST WAVE 3E

---

## BAGIAN A — ISI AKHIR VERBATIM BLOK BERUBAH DI `routes/partner_api.py`

### A.1 `routes/partner_api.py:1-30` (Import & Header)

```python
from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# [AI CONTEXT] ACTIVE DATABASE TABLES: vendors, customers, payment_terms, journal_lines, kasbon, purchase_invoices, purchase_orders, bank_statements, bank_statement_lines, branches
# =======================================================================
import logging
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Query
from core.tax_helper import is_valid_npwp
from decimal import Decimal, InvalidOperation
import io
import openpyxl
from datetime import datetime
from core.db_adapter import db, rows, row
from core.models import VendorBody, CustomerBody
from core.numbering import generate_kode, validate_kode_format
from core.utils import _scalar, check_openpyxl, normalize_limit_offset
from core.utils.excel_helper import sh, sd, aw, buf_response, info_sheet

from core.auth import get_current_user
from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch, assert_leaf_coa
from core.audit_service import write_audit
from core.money import to_sen, from_sen

_log = logging.getLogger(__name__)


router = APIRouter(prefix="/api", tags=["partner"])
```

### A.2 `routes/partner_api.py:89-375` (Helper Master Vendor, CRUD Vendor, Guard Referensi, & Reaktivasi)

```python
# ── VENDORS ───────────────────────────────────────────────────────────────────

def _normalize_optional_ref(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned if cleaned else None


def _validate_vendor_master_refs(
    c,
    *,
    payment_term_kode: str | None,
    default_coa_kode: str | None,
    nominal_limit_kredit,
    npwp: str | None,
) -> None:
    """Validasi terpusat referensi master dan aturan nilai vendor (Dipakai POST, PUT, dan Import)."""
    if nominal_limit_kredit is not None and nominal_limit_kredit < 0:
        raise HTTPException(400, "Limit kredit vendor tidak boleh bernilai negatif.")

    if npwp and not is_valid_npwp(npwp):
        raise HTTPException(
            400,
            "Format NPWP/NIK tidak valid. Harus 15 digit (format lama) atau 16 digit (format baru/NIK).",
        )

    term_kode = _normalize_optional_ref(payment_term_kode)
    if term_kode:
        term_row = c.execute(
            "SELECT kode FROM payment_terms WHERE kode = ?",
            (term_kode,),
        ).fetchone()
        if not term_row:
            raise HTTPException(
                400,
                f"Termin pembayaran '{term_kode}' tidak terdaftar di master payment_terms.",
            )

    coa_kode = _normalize_optional_ref(default_coa_kode)
    if coa_kode:
        assert_leaf_coa(c, coa_kode, "Default COA Vendor")


def _get_vendor_active_references(c, kode_upper: str) -> dict:
    """Hitung seluruh referensi transaksi aktif terhadap vendor berdasarkan skema DDL aktual."""
    n_jnl = _scalar(
        c,
        "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.vendor_kode=? AND jh.is_void=0",
        (kode_upper,),
    )
    n_kb = _scalar(
        c,
        "SELECT COUNT(*) FROM kasbon WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_pi = _scalar(
        c,
        "SELECT COUNT(*) FROM purchase_invoices WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_po = _scalar(
        c,
        "SELECT COUNT(*) FROM purchase_orders WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_bsl = _scalar(
        c,
        "SELECT COUNT(*) FROM bank_statement_lines WHERE vendor_kode=? AND COALESCE(is_void, 0) = 0",
        (kode_upper,),
    )
    n_pay = _scalar(
        c,
        "SELECT COUNT(*) FROM payment_out_header WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_vc = _scalar(
        c,
        "SELECT COUNT(*) FROM vendor_contracts WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_vcb = _scalar(
        c,
        "SELECT COUNT(*) FROM vendor_contract_billings WHERE vendor_kode=? AND COALESCE(status, '') <> 'VOID'",
        (kode_upper,),
    )
    n_bs = _scalar(
        c,
        "SELECT COUNT(*) FROM bank_statements WHERE vendor_kode=?",
        (kode_upper,),
    )

    msgs = []
    if n_jnl: msgs.append(f"{n_jnl} transaksi GL")
    if n_kb:  msgs.append(f"{n_kb} kasbon aktif")
    if n_pi:  msgs.append(f"{n_pi} purchase invoice")
    if n_po:  msgs.append(f"{n_po} purchase order")
    if n_bsl: msgs.append(f"{n_bsl} rincian mutasi bank")
    if n_pay: msgs.append(f"{n_pay} pembayaran keluar")
    if n_vc:  msgs.append(f"{n_vc} kontrak vendor")
    if n_vcb: msgs.append(f"{n_vcb} tagihan kontrak vendor")
    if n_bs:  msgs.append(f"{n_bs} mutasi rekening bank")

    impact = {
        "gl": n_jnl,
        "kasbon": n_kb,
        "purchase": n_pi,
        "po": n_po,
        "bank": n_bsl,
        "payment_out": n_pay,
        "vendor_contracts": n_vc,
        "vendor_contract_billings": n_vcb,
        "bank_statements": n_bs,
    }
    return {"msgs": msgs, "impact": impact, "can_delete": len(msgs) == 0}


@router.get("/vendors")
def get_vendors(
    q: str = None,
    include_inactive: bool = Query(False),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        query = "SELECT * FROM vendors WHERE 1=1"
        if not include_inactive:
            query += " AND is_active=1"
        params = []
        if q:
            query += " AND (nama LIKE ? OR kode LIKE ?)"
            params.extend((f"%{q}%", f"%{q}%"))
        query += " ORDER BY nama LIMIT ? OFFSET ?"
        params.extend((limit, offset))
            
        vendors = rows(c.execute(query, tuple(params)).fetchall())
        for v in vendors:
            if 'nominal_limit_kredit' in v:
                v['nominal_limit_kredit'] = float(from_sen(v['nominal_limit_kredit']))
        return vendors

@router.post("/vendors")
def post_vendor(b: VendorBody, user: dict = Depends(get_current_user)):
    actor = (user or {}).get('username', 'system')
    payment_term_kode = _normalize_optional_ref(b.payment_term_kode)
    default_coa_kode = _normalize_optional_ref(b.default_coa_kode)
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat dibuat di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        if b.kode:
            kode = b.kode.strip().upper()
            if not validate_kode_format(c, 'vendor', kode):
                raise HTTPException(400, f"Format kode '{kode}' tidak sesuai aturan penomoran vendor.")
            if c.execute("SELECT 1 FROM vendors WHERE kode=?", (kode,)).fetchone():
                raise HTTPException(400, f"Kode vendor '{kode}' sudah ada.")
        else:
            kode = None

        _validate_vendor_master_refs(
            c,
            payment_term_kode=payment_term_kode,
            default_coa_kode=default_coa_kode,
            nominal_limit_kredit=b.nominal_limit_kredit,
            npwp=b.npwp,
        )

        if not kode:
            kode = generate_kode(c, 'vendor', b.nama)

        try:
            c.execute(
                "INSERT INTO vendors(kode,nama,kontak_nama,kontak_jabatan,npwp,no_telp,email,alamat,kota,provinsi,kode_pos, "
                "bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,payment_term_kode,nominal_limit_kredit,is_pkp,default_wht_jenis,branch_id,anchor_1,anchor_2) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (kode, b.nama, b.kontak_nama, b.kontak_jabatan, b.npwp, b.no_telp, b.email, b.alamat, b.kota, b.provinsi, b.kode_pos,
                 b.bank_nama, b.bank_rekening, b.bank_atas_nama, default_coa_kode, payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, current_branch, b.anchor_1, b.anchor_2)
            )
            new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode.upper(),)).fetchone())
            write_audit(c, 'vendors', kode.upper(), 'INSERT', None, new_data, actor)
        except c.integrity_error() as exc:
            raise HTTPException(400, f"Pelanggaran integritas data vendor '{kode}': {exc}")
        except HTTPException:
            raise
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(500, f"Terjadi kesalahan saat menyimpan data: {e}")
    return {"ok": True, "kode": kode}

@router.put("/vendors/{kode}")
def put_vendor(kode: str, b: VendorBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    actor = (user or {}).get('username', 'system')
    payment_term_kode = _normalize_optional_ref(b.payment_term_kode)
    default_coa_kode = _normalize_optional_ref(b.default_coa_kode)
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat diubah di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        kode_upper = kode.strip().upper()
        old_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Vendor '{kode_upper}' tidak ditemukan.")

        _validate_vendor_master_refs(
            c,
            payment_term_kode=payment_term_kode,
            default_coa_kode=default_coa_kode,
            nominal_limit_kredit=b.nominal_limit_kredit,
            npwp=b.npwp,
        )

        c.execute(
            "UPDATE vendors SET nama=?,kontak_nama=?,kontak_jabatan=?,npwp=?,no_telp=?,email=?,alamat=?,kota=?,provinsi=?,kode_pos=?, "
            "bank_nama=?,bank_rekening=?,bank_atas_nama=?,default_coa_kode=?,payment_term_kode=?,nominal_limit_kredit=?,is_pkp=?,default_wht_jenis=?,updated_at=?,updated_by=?,anchor_1=?,anchor_2=? WHERE kode=?",
            (b.nama, b.kontak_nama, b.kontak_jabatan, b.npwp, b.no_telp, b.email, b.alamat, b.kota, b.provinsi, b.kode_pos,
             b.bank_nama, b.bank_rekening, b.bank_atas_nama, default_coa_kode, payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, now, actor, b.anchor_1, b.anchor_2, kode_upper)
        )
        new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'vendors', kode_upper, 'UPDATE', old_data, new_data, actor)
    return {"ok": True}

@router.delete("/vendors/{kode}")
def del_vendor(kode: str, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    actor = (user or {}).get('username', 'system')
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat dihapus di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        kode_upper = kode.strip().upper()
        old_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Vendor '{kode_upper}' tidak ditemukan.")

        refs = _get_vendor_active_references(c, kode_upper)
        if refs["msgs"]:
            raise HTTPException(400, f"Vendor '{kode_upper}' masih digunakan di: {', '.join(refs['msgs'])}. Tidak bisa dihapus.")
        c.execute("UPDATE vendors SET is_active=0, updated_at=?, updated_by=? WHERE kode=?", (now, actor, kode_upper))
        new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'vendors', kode_upper, 'UPDATE', old_data, new_data, actor)
    return {"ok": True}

@router.post("/vendors/{kode}/reactivate")
def reactivate_vendor(kode: str, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    actor = (user or {}).get('username', 'system')
    with db() as c:
        assert_head_branch(c, "Vendor")
        kode_upper = kode.strip().upper()
        old_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Vendor '{kode_upper}' tidak ditemukan.")
        c.execute("UPDATE vendors SET is_active=1, updated_at=?, updated_by=? WHERE kode=?", (now, actor, kode_upper))
        new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'vendors', kode_upper, 'UPDATE', old_data, new_data, actor)
    return {"ok": True, "kode": kode_upper, "is_active": 1}

@router.get("/vendors/{kode}/precheck")
def precheck_vendor(kode: str):
    kode_upper = kode.strip().upper()
    with db() as c:
        refs = _get_vendor_active_references(c, kode_upper)
        return {
            "can_delete": refs["can_delete"],
            "reason": "Vendor masih digunakan di transaksi." if not refs["can_delete"] else "",
            "impact": refs["impact"],
        }
```

### A.3 `routes/partner_api.py:558-725` (`import_vendor` Atomik 2 Fase)

```python
@router.post("/import-vendor")
async def import_vendor(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    check_openpyxl()
    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")

    now = get_current_time_str()
    actor = (user or {}).get("username", "admin-import")
    errors = []
    prepared_rows = []
    seen_kodes = set()

    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat dibuat di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        # Fase 1: STRICT READ-ONLY — validasi seluruh baris sebelum generate_kode atau INSERT
        for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not r or all(cell is None or str(cell).strip() == "" for cell in r):
                continue

            kode_raw = sv(r[0]) if len(r) > 0 else ""
            nama = sv(r[1]) if len(r) > 1 else ""
            if not nama:
                errors.append(f"Baris {i}: nama vendor wajib diisi")
                continue

            kode_norm = kode_raw.upper() if kode_raw else ""
            if kode_norm:
                if not validate_kode_format(c, 'vendor', kode_norm):
                    errors.append(f"Baris {i}: format kode '{kode_norm}' tidak sesuai aturan penomoran vendor.")
                elif kode_norm in seen_kodes:
                    errors.append(f"Baris {i}: duplikat kode '{kode_norm}' di dalam file import.")
                else:
                    seen_kodes.add(kode_norm)
                    if c.execute("SELECT 1 FROM vendors WHERE kode=?", (kode_norm,)).fetchone():
                        errors.append(f"Baris {i}: kode '{kode_norm}' sudah terdaftar di database.")

            kontak_nama = sv(r[2]) if len(r) > 2 else ""
            kontak_jabatan = sv(r[3]) if len(r) > 3 else ""
            payment_term_kode = _normalize_optional_ref(sv(r[4]) if len(r) > 4 else None)

            lim_raw = r[5] if len(r) > 5 else None
            lim_dec = Decimal("0")
            lim_ok = True
            if lim_raw is not None and str(lim_raw).strip() != "":
                try:
                    lim_dec = Decimal(str(lim_raw).replace(",", "").strip())
                    if not lim_dec.is_finite():
                        raise InvalidOperation("Non-finite decimal")
                except (InvalidOperation, ValueError, TypeError) as exc:
                    _log.warning("Baris %s import vendor: nominal_limit_kredit invalid (%r): %s", i, lim_raw, exc)
                    errors.append(f"Baris {i}: nominal_limit_kredit tidak valid ({lim_raw!r})")
                    lim_ok = False

            if lim_ok and lim_dec < 0:
                errors.append(f"Baris {i}: nominal_limit_kredit tidak boleh negatif ({lim_raw!r})")
                lim_ok = False

            lim_val = to_sen(lim_dec) if lim_ok else 0

            npwp = sv(r[6]) if len(r) > 6 else ""
            no_telp = sv(r[7]) if len(r) > 7 else ""
            email = sv(r[8]) if len(r) > 8 else ""
            alamat = sv(r[9]) if len(r) > 9 else ""
            kota = sv(r[10]) if len(r) > 10 else ""
            provinsi = sv(r[11]) if len(r) > 11 else ""
            kode_pos = sv(r[12]) if len(r) > 12 else ""
            bank_nama = sv(r[13]) if len(r) > 13 else ""
            bank_rekening = sv(r[14]) if len(r) > 14 else ""
            bank_atas_nama = sv(r[15]) if len(r) > 15 else ""
            default_coa_kode = _normalize_optional_ref(sv(r[16]) if len(r) > 16 else None)
            is_pkp = 1 if len(r) > 17 and str(r[17] or '').strip() in ('1', 'true', 'True', 'Ya', 'Y') else 0
            default_wht_jenis = sv(r[18]) if len(r) > 18 else ""

            try:
                _validate_vendor_master_refs(
                    c,
                    payment_term_kode=payment_term_kode,
                    default_coa_kode=default_coa_kode,
                    nominal_limit_kredit=lim_dec if lim_ok else None,
                    npwp=npwp,
                )
            except HTTPException as he:
                errors.append(f"Baris {i}: {he.detail}")

            prepared_rows.append({
                "kode": kode_norm or None,
                "nama": nama,
                "kontak_nama": kontak_nama,
                "kontak_jabatan": kontak_jabatan,
                "payment_term_kode": payment_term_kode,
                "nominal_limit_kredit_sen": lim_val,
                "npwp": npwp,
                "no_telp": no_telp,
                "email": email,
                "alamat": alamat,
                "kota": kota,
                "provinsi": provinsi,
                "kode_pos": kode_pos,
                "bank_nama": bank_nama,
                "bank_rekening": bank_rekening,
                "bank_atas_nama": bank_atas_nama,
                "default_coa_kode": default_coa_kode,
                "is_pkp": is_pkp,
                "default_wht_jenis": default_wht_jenis,
            })

        if errors:
            raise HTTPException(
                400,
                detail={
                    "message": f"Import vendor dibatalkan secara atomik: ditemukan {len(errors)} kesalahan.",
                    "errors": errors,
                },
            )

        # Fase 2: Hanya berjalan saat 0 error — generate_kode & INSERT atomik
        imported = 0
        for item in prepared_rows:
            final_kode = item["kode"] if item["kode"] else generate_kode(c, 'vendor', item["nama"])
            c.execute(
                "INSERT INTO vendors(kode,nama,kontak_nama,kontak_jabatan,payment_term_kode,nominal_limit_kredit,npwp,no_telp,email,alamat,kota,provinsi,kode_pos,bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,is_pkp,default_wht_jenis, "
                "created_at, created_by, updated_at, updated_by, branch_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, "
                "?,?,?,?,?)",
                (
                    final_kode,
                    item["nama"],
                    item["kontak_nama"],
                    item["kontak_jabatan"],
                    item["payment_term_kode"],
                    item["nominal_limit_kredit_sen"],
                    item["npwp"],
                    item["no_telp"],
                    item["email"],
                    item["alamat"],
                    item["kota"],
                    item["provinsi"],
                    item["kode_pos"],
                    item["bank_nama"],
                    item["bank_rekening"],
                    item["bank_atas_nama"],
                    item["default_coa_kode"],
                    item["is_pkp"],
                    item["default_wht_jenis"],
                    now,
                    actor,
                    now,
                    actor,
                    current_branch,
                ),
            )
            new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (final_kode,)).fetchone())
            write_audit(c, 'vendors', final_kode, 'INSERT', None, new_data, actor)
            imported += 1

    return {"imported": imported, "skipped": 0, "errors": []}
```

---

## BAGIAN B — ISI PENUH `tests/test_wave3e_partner_vendor_integrity.py`

```python
import io
import os
import sqlite3
from decimal import Decimal

import openpyxl
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.partner_api import router as partner_router


VENDOR_EXCEL_HEADERS = [
    "kode*",
    "nama*",
    "kontak_nama",
    "kontak_jabatan",
    "payment_term_kode",
    "nominal_limit_kredit",
    "npwp",
    "no_telp",
    "email",
    "alamat",
    "kota",
    "provinsi",
    "kode_pos",
    "bank_nama",
    "bank_rekening",
    "bank_atas_nama",
    "default_coa_kode",
    "is_pkp (1/0)",
    "default_wht_jenis",
]


def _make_vendor_xlsx(rows_data: list[list]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Vendor"
    ws.append(VENDOR_EXCEL_HEADERS)
    for row_vals in rows_data:
        ws.append(row_vals)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


@pytest.fixture()
def isolated_partner_client(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3e_empty_ddl.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    raw_conn = sqlite3.connect(str(db_file), isolation_level="IMMEDIATE")
    try:
        raw_conn.execute("PRAGMA foreign_keys = ON")
        adapter = _SQLiteAdapter(raw_conn)
        _create_database(adapter)
        raw_conn.commit()
    finally:
        raw_conn.close()

    with db() as c:
        c.execute(
            "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, ?)",
            (10001, "HQSYN", "Kantor Pusat Sintetik", 1),
        )
        c.execute(
            "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, ?)",
            (20002, "BRSYN", "Cabang Sintetik", 1),
        )
        c.execute("INSERT INTO settings(key, value) VALUES(?, ?)", ("current_branch_id", "10001"))
        c.execute("INSERT INTO settings(key, value) VALUES(?, ?)", ("head_branch_id", "10001"))

        c.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            (1, "CAT-SYN-K", "Liabilitas Sintetik", "K", "BS", 1, 10001),
        )
        c.execute(
            "INSERT INTO coa(id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (1, "HDR-SYN-00", "Header Utang Sintetik", 1, None, 0, 1, 10001),
        )
        c.execute(
            "INSERT INTO coa(id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (2, "AP-SYN-01", "Utang Usaha Sintetik", 1, 1, 1, 1, 10001),
        )
        c.execute(
            "INSERT INTO coa(id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (3, "INACT-SYN-01", "Akun Nonaktif Sintetik", 1, 1, 1, 0, 10001),
        )

        c.execute(
            "INSERT INTO payment_terms(kode, hari_jatuh_tempo) VALUES(?, ?)",
            ("TERM-SYN-30", 30),
        )
        c.execute(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("vendor", "Vendor Sintetik", "VSYN", 3, "none", "vendors", "kode", 0, "", 1),
        )
        c.execute(
            "INSERT INTO module_registry(module_key, label, is_active, branch_id) VALUES(?, ?, ?, ?)",
            ("admin", "Admin Sintetik", 1, 10001),
        )

    app = FastAPI()
    app.include_router(partner_router)
    app.dependency_overrides[get_current_user] = lambda: {"username": "wave3e_tester", "role": "admin"}
    client = TestClient(app)

    try:
        yield client
    finally:
        invalidate_schema_cache()


def test_post_and_put_vendor_fk_validation_and_no_error_masking(isolated_partner_client):
    client = isolated_partner_client

    # 1. post_vendor dengan payment_term_kode tidak ada -> HTTP 400 menyebut termin
    resp = client.post(
        "/api/vendors",
        json={
            "kode": "VSYN-001",
            "nama": "Vendor Termin Salah",
            "payment_term_kode": "TERM-GHOST",
            "default_coa_kode": "AP-SYN-01",
        },
    )
    assert resp.status_code == 400
    detail_low = str(resp.json()["detail"]).lower()
    assert "termin" in detail_low
    assert "sudah ada" not in detail_low

    # 2. post_vendor dengan default_coa_kode tidak ada / non-leaf / non-aktif -> HTTP 400 menyebut COA/akun
    for bad_coa in ("COA-GHOST", "HDR-SYN-00", "INACT-SYN-01"):
        resp = client.post(
            "/api/vendors",
            json={
                "kode": "VSYN-002",
                "nama": "Vendor COA Salah",
                "payment_term_kode": "TERM-SYN-30",
                "default_coa_kode": bad_coa,
            },
        )
        assert resp.status_code == 400
        detail_low = str(resp.json()["detail"]).lower()
        assert ("coa" in detail_low) or ("akun" in detail_low)
        assert "sudah ada" not in detail_low

    # 3. post_vendor valid
    resp = client.post(
        "/api/vendors",
        json={
            "kode": "VSYN-001",
            "nama": "Vendor Valid Pertama",
            "payment_term_kode": "TERM-SYN-30",
            "default_coa_kode": "AP-SYN-01",
            "nominal_limit_kredit": "250000.00",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["kode"] == "VSYN-001"

    # 4. post_vendor duplikat kode -> HTTP 400 menyebut duplikat
    resp = client.post(
        "/api/vendors",
        json={
            "kode": "VSYN-001",
            "nama": "Vendor Duplikat",
            "payment_term_kode": "TERM-SYN-30",
            "default_coa_kode": "AP-SYN-01",
        },
    )
    assert resp.status_code == 400
    assert "sudah ada" in str(resp.json()["detail"]).lower()

    # 5. put_vendor kode tidak ada -> HTTP 404 (0 audit_log ditulis)
    resp = client.put(
        "/api/vendors/VSYN-404",
        json={"nama": "Tidak Ada"},
    )
    assert resp.status_code == 404
    with db() as c:
        cnt = c.execute(
            "SELECT COUNT(*) AS cnt FROM audit_log WHERE table_name='vendors' AND record_id='VSYN-404'"
        ).fetchone()["cnt"]
        assert cnt == 0

    # 6. put_vendor dengan termin invalid atau COA invalid/non-leaf/non-aktif -> HTTP 400 (bukan 500)
    resp = client.put(
        "/api/vendors/VSYN-001",
        json={
            "nama": "Update Termin Invalid",
            "payment_term_kode": "TERM-GHOST",
            "default_coa_kode": "AP-SYN-01",
        },
    )
    assert resp.status_code == 400

    for bad_coa in ("COA-GHOST", "HDR-SYN-00", "INACT-SYN-01"):
        resp = client.put(
            "/api/vendors/VSYN-001",
            json={
                "nama": "Update COA Invalid",
                "payment_term_kode": "TERM-SYN-30",
                "default_coa_kode": bad_coa,
            },
        )
        assert resp.status_code == 400

    # 7. put_vendor valid
    resp = client.put(
        "/api/vendors/VSYN-001",
        json={
            "nama": "Vendor Valid Updated",
            "payment_term_kode": "TERM-SYN-30",
            "default_coa_kode": "AP-SYN-01",
            "nominal_limit_kredit": "500000.00",
        },
    )
    assert resp.status_code == 200


def test_import_vendor_atomic_all_or_nothing_and_validation(isolated_partner_client):
    client = isolated_partner_client

    # Pre-seed 1 vendor existing untuk uji duplikat terhadap DB
    resp = client.post(
        "/api/vendors",
        json={
            "kode": "VSYN-EX01",
            "nama": "Vendor Existing DB",
            "payment_term_kode": "TERM-SYN-30",
            "default_coa_kode": "AP-SYN-01",
        },
    )
    assert resp.status_code == 200

    def _valid_row(kode_val="", nama_val="Vendor Auto Baris 1"):
        return [
            kode_val,
            nama_val,
            "Kontak",
            "Staff",
            "TERM-SYN-30",
            100000,
            "01.234.567.8-901.000",
            "021-111",
            "a@syn.test",
            "Jl Sintetik",
            "Kota",
            "Prov",
            "10001",
            "Bank A",
            "123",
            "PT A",
            "AP-SYN-01",
            1,
            "",
        ]

    # Semua skenario error: 1 baris valid (kode kosong -> auto-number) + 1 baris error
    error_cases = [
        # (a) format NPWP invalid saat diisi
        [
            _valid_row("", "Valid Sebelum NPWP Error"),
            ["VSYN-ERR1", "Vendor NPWP Salah", "", "", "TERM-SYN-30", 0, "12345", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (b) format kode invalid
        [
            _valid_row("", "Valid Sebelum Kode Error"),
            ["SALAH-001", "Vendor Kode Salah", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (c1) nominal_limit_kredit negatif
        [
            _valid_row("", "Valid Sebelum Limit Negatif"),
            ["VSYN-ERR2", "Vendor Limit Negatif", "", "", "TERM-SYN-30", -1500, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (c2) nominal_limit_kredit non-angka
        [
            _valid_row("", "Valid Sebelum Limit Teks"),
            ["VSYN-ERR3", "Vendor Limit Teks", "", "", "TERM-SYN-30", "bukan-angka", "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (d) payment_term_kode tidak terdaftar
        [
            _valid_row("", "Valid Sebelum Termin Error"),
            ["VSYN-ERR4", "Vendor Termin Tidak Ada", "", "", "TERM-NOPE", 0, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (e1) default_coa_kode tidak terdaftar
        [
            _valid_row("", "Valid Sebelum COA Tidak Ada"),
            ["VSYN-ERR5", "Vendor COA Tidak Ada", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "COA-NOPE", 0, ""],
        ],
        # (e2) default_coa_kode non-leaf
        [
            _valid_row("", "Valid Sebelum COA Non-Leaf"),
            ["VSYN-ERR6", "Vendor COA Non-Leaf", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "HDR-SYN-00", 0, ""],
        ],
        # (f1) duplikat kode antar-baris dalam file (case-insensitive)
        [
            _valid_row("", "Valid Sebelum Duplikat File"),
            _valid_row("vsyn-dup1", "Vendor Dup A"),
            _valid_row("VSYN-DUP1", "Vendor Dup B"),
        ],
        # (f2) duplikat kode terhadap DB
        [
            _valid_row("", "Valid Sebelum Duplikat DB"),
            _valid_row("vsyn-ex01", "Vendor Tabrak DB"),
        ],
    ]

    for idx, rows_data in enumerate(error_cases):
        xlsx_bytes = _make_vendor_xlsx(rows_data)
        resp = client.post(
            "/api/import-vendor",
            files={"file": (f"err_{idx}.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert resp.status_code == 400, f"Kasus error ke-{idx} harus ditolak HTTP 400, dapat {resp.status_code}: {resp.text}"
        with db() as c:
            cnt = c.execute("SELECT COUNT(*) AS cnt FROM vendors").fetchone()["cnt"]
            seq = c.execute("SELECT current_sequence FROM numbering_rules WHERE entity_name='vendor'").fetchone()["current_sequence"]
            assert cnt == 1, f"Partial commit terdeteksi pada kasus ke-{idx}: vendors count={cnt}"
            assert seq == 0, f"Sequence counter terbakar pada kasus ke-{idx}: current_sequence={seq}"

    # Batch 100% valid: campuran kode manual lowercase + kode kosong auto-generate
    valid_xlsx = _make_vendor_xlsx([
        _valid_row("vsyn-man01", "Vendor Manual Lowercase"),
        _valid_row("", "Vendor Auto Numbered"),
    ])
    resp = client.post(
        "/api/import-vendor",
        files={"file": ("valid.xlsx", valid_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["imported"] == 2

    with db() as c:
        all_vendors = c.execute("SELECT kode, nama, nominal_limit_kredit FROM vendors ORDER BY kode").fetchall()
        kodes = [r["kode"] for r in all_vendors]
        assert "VSYN-EX01" in kodes
        assert "VSYN-MAN01" in kodes
        auto_kodes = [k for k in kodes if k not in ("VSYN-EX01", "VSYN-MAN01")]
        assert len(auto_kodes) == 1
        assert auto_kodes[0].startswith("VSYN-")
        for k in ("VSYN-MAN01", auto_kodes[0]):
            aud_cnt = c.execute(
                "SELECT COUNT(*) AS cnt FROM audit_log WHERE table_name='vendors' AND record_id=? AND action='INSERT'",
                (k,),
            ).fetchone()["cnt"]
            assert aud_cnt == 1


def test_del_vendor_and_precheck_404_and_active_references(isolated_partner_client):
    client = isolated_partner_client

    # 1. del_vendor kode fiktif -> HTTP 404 (0 audit_log ditulis)
    resp = client.delete("/api/vendors/VSYN-FIKTIF")
    assert resp.status_code == 404
    with db() as c:
        cnt = c.execute(
            "SELECT COUNT(*) AS cnt FROM audit_log WHERE table_name='vendors' AND record_id='VSYN-FIKTIF'"
        ).fetchone()["cnt"]
        assert cnt == 0

    # Buat 4 vendor untuk masing-masing skenario referensi
    for k in ("VSYN-PAY", "VSYN-CON", "VSYN-BIL", "VSYN-VOID"):
        r = client.post("/api/vendors", json={"kode": k, "nama": f"Nama {k}"})
        assert r.status_code == 200

    with db() as c:
        c.execute(
            "INSERT INTO cost_centers(kode, nama, branch_id) VALUES(?, ?, ?)",
            ("CC-SYN-01", "Proyek Sintetik", 10001),
        )
        c.execute(
            "INSERT INTO payment_methods(kode, label, is_active) VALUES(?, ?, ?)",
            ("PM-SYN", "Transfer Sintetik", 1),
        )

        # Vendor dengan payment_out_header (status='POSTED')
        c.execute(
            "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            ("PAY-SYN-01", "2026-10-01", "VSYN-PAY", "PM-SYN", 100000, "POSTED", 10001),
        )

        # Vendor dengan vendor_contracts (status='AKTIF')
        c.execute(
            "INSERT INTO vendor_contracts(kode, tanggal, vendor_kode, cost_center, uraian, nilai_kontrak_sen, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            ("SPK-SYN-01", "2026-10-01", "VSYN-CON", "CC-SYN-01", "Kontrak Sintetik", 500000, "AKTIF", 10001),
        )

        # Vendor dengan vendor_contract_billings (status='POSTED')
        c.execute(
            "INSERT INTO vendor_contracts(kode, tanggal, vendor_kode, cost_center, uraian, nilai_kontrak_sen, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            ("SPK-SYN-02", "2026-10-01", "VSYN-BIL", "CC-SYN-01", "Kontrak Void Utk Billing", 500000, "VOID", 10001),
        )
        c.execute(
            "INSERT INTO vendor_contract_billings(kode, tanggal, vendor_contract_kode, vendor_kode, cost_center, tipe, "
            "dpp_sen, ppn_sen, potongan_pph_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("KWS-SYN-01", "2026-10-02", "SPK-SYN-02", "VSYN-BIL", "CC-SYN-01", "TERMIN", 100000, 0, 0, 100000, 100000, "POSTED", 10001),
        )

        # Vendor yang HANYA memiliki purchase_invoices status='VOID' dan purchase_orders status='VOID'
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            ("PI-VOID-01", "2026-10-01", "VSYN-VOID", 100000, "VOID", 10001),
        )
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, total, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            ("PO-VOID-01", "2026-10-01", "VSYN-VOID", 100000, "VOID", 10001),
        )

    # Cek precheck & DELETE untuk masing-masing vendor aktif
    for k in ("VSYN-PAY", "VSYN-CON", "VSYN-BIL"):
        pre = client.get(f"/api/vendors/{k}/precheck")
        assert pre.status_code == 200
        assert pre.json()["can_delete"] is False

        d = client.delete(f"/api/vendors/{k}")
        assert d.status_code == 400

    # Cek precheck & DELETE untuk vendor yang hanya punya VOID
    pre_void = client.get("/api/vendors/VSYN-VOID/precheck")
    assert pre_void.status_code == 200
    assert pre_void.json()["can_delete"] is True

    del_void = client.delete("/api/vendors/VSYN-VOID")
    assert del_void.status_code == 200
    with db() as c:
        row_v = c.execute("SELECT is_active FROM vendors WHERE kode='VSYN-VOID'").fetchone()
        assert row_v["is_active"] == 0


def test_vendor_soft_deactivate_and_reactivate_lifecycle(isolated_partner_client):
    client = isolated_partner_client

    assert client.post("/api/vendors", json={"kode": "VSYN-LIFE", "nama": "Vendor Lifecycle"}).status_code == 200

    # Soft deactivate
    assert client.delete("/api/vendors/VSYN-LIFE").status_code == 200
    with db() as c:
        v_row = c.execute("SELECT kode, is_active FROM vendors WHERE kode='VSYN-LIFE'").fetchone()
        assert v_row is not None
        assert v_row["is_active"] == 0

    # Default GET /api/vendors tidak menampilkan vendor non-aktif
    active_list = client.get("/api/vendors").json()
    assert all(v["kode"] != "VSYN-LIFE" for v in active_list)

    # GET /api/vendors?include_inactive=true menampilkan vendor non-aktif dengan is_active=0
    all_list = client.get("/api/vendors?include_inactive=true").json()
    matched = [v for v in all_list if v["kode"] == "VSYN-LIFE"]
    assert len(matched) == 1
    assert matched[0]["is_active"] == 0

    # POST /api/vendors/{kode}/reactivate -> HTTP 200, is_active=1, audit_log tercatat
    re_resp = client.post("/api/vendors/VSYN-LIFE/reactivate")
    assert re_resp.status_code == 200
    with db() as c:
        v_row = c.execute("SELECT is_active FROM vendors WHERE kode='VSYN-LIFE'").fetchone()
        assert v_row["is_active"] == 1
        aud_cnt = c.execute(
            "SELECT COUNT(*) AS cnt FROM audit_log WHERE table_name='vendors' AND record_id='VSYN-LIFE' AND action='UPDATE'"
        ).fetchone()["cnt"]
        assert aud_cnt >= 2  # deactivate + reactivate

    # Muncul kembali di default GET /api/vendors
    active_after = client.get("/api/vendors").json()
    assert any(v["kode"] == "VSYN-LIFE" and v["is_active"] == 1 for v in active_after)

    # Reaktivasi kode fiktif -> HTTP 404
    assert client.post("/api/vendors/VSYN-NOPE/reactivate").status_code == 404


def test_vendor_write_and_reactivate_head_branch_guard(isolated_partner_client):
    client = isolated_partner_client

    assert client.post("/api/vendors", json={"kode": "VSYN-HQ01", "nama": "Vendor HQ"}).status_code == 200

    # Pindah posisi ke cabang non-HQ (20002)
    with db() as c:
        c.execute("UPDATE settings SET value='20002' WHERE key='current_branch_id'")

    assert client.post("/api/vendors", json={"kode": "VSYN-BR01", "nama": "Vendor Cabang"}).status_code == 403
    assert client.put("/api/vendors/VSYN-HQ01", json={"nama": "Edit Cabang"}).status_code == 403
    assert client.delete("/api/vendors/VSYN-HQ01").status_code == 403

    xlsx_bytes = _make_vendor_xlsx([["VSYN-BR02", "Import Cabang"]])
    imp_resp = client.post(
        "/api/import-vendor",
        files={"file": ("cabang.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert imp_resp.status_code == 403

    assert client.post("/api/vendors/VSYN-HQ01/reactivate").status_code == 403


def test_anti_regression_vendor_crud_and_export(isolated_partner_client):
    client = isolated_partner_client

    payload = {
        "kode": "vsyn-full1",
        "nama": "PT Vendor Lengkap",
        "kontak_nama": "Andi",
        "kontak_jabatan": "Direktur",
        "npwp": "01.234.567.8-901.000",
        "no_telp": "021-555000",
        "email": "andi@vendor.test",
        "alamat": "Jl. Merdeka 1",
        "kota": "Jakarta",
        "provinsi": "DKI Jakarta",
        "kode_pos": "10110",
        "bank_nama": "Bank Sintetik",
        "bank_rekening": "99887766",
        "bank_atas_nama": "PT Vendor Lengkap",
        "default_coa_kode": "AP-SYN-01",
        "payment_term_kode": "TERM-SYN-30",
        "nominal_limit_kredit": "1250000.50",
        "is_pkp": 1,
        "default_wht_jenis": "PPh23",
    }
    create_resp = client.post("/api/vendors", json=payload)
    assert create_resp.status_code == 200
    assert create_resp.json()["kode"] == "VSYN-FULL1"

    # Edit
    edit_payload = dict(payload)
    edit_payload["nama"] = "PT Vendor Lengkap Revisi"
    edit_payload["nominal_limit_kredit"] = "2500000.75"
    assert client.put("/api/vendors/VSYN-FULL1", json=edit_payload).status_code == 200

    # List
    listed = client.get("/api/vendors?q=VSYN-FULL1").json()
    assert len(listed) == 1
    v = listed[0]
    assert v["kode"] == "VSYN-FULL1"
    assert v["nama"] == "PT Vendor Lengkap Revisi"
    assert v["default_coa_kode"] == "AP-SYN-01"
    assert v["payment_term_kode"] == "TERM-SYN-30"
    assert v["nominal_limit_kredit"] == pytest.approx(2500000.75)
    assert v["is_pkp"] == 1

    # Export
    exp_resp = client.get("/api/export-vendor")
    assert exp_resp.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(exp_resp.content))
    ws = wb.active
    exported_rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(exported_rows) == 1
    assert exported_rows[0][0] == "VSYN-FULL1"
    assert exported_rows[0][1] == "PT Vendor Lengkap Revisi"
    assert exported_rows[0][5] == pytest.approx(2500000.75)

    # Precheck -> Deactivate -> Reactivate
    assert client.get("/api/vendors/VSYN-FULL1/precheck").json()["can_delete"] is True
    assert client.delete("/api/vendors/VSYN-FULL1").status_code == 200
    assert client.post("/api/vendors/VSYN-FULL1/reactivate").status_code == 200
    listed_after = client.get("/api/vendors?q=VSYN-FULL1").json()
    assert len(listed_after) == 1
    assert listed_after[0]["nama"] == "PT Vendor Lengkap Revisi"
    assert listed_after[0]["default_coa_kode"] == "AP-SYN-01"
```

---

## BAGIAN C — LOG MENTAH UTUH PYTEST FOTO SEBELUM

Perintah: `py -m pytest tests/test_wave3e_partner_vendor_integrity.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave3e_partner_vendor_integrity.py::test_post_and_put_vendor_fk_validation_and_no_error_masking FAILED [ 16%]
tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation FAILED [ 33%]
tests/test_wave3e_partner_vendor_integrity.py::test_del_vendor_and_precheck_404_and_active_references FAILED [ 50%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_soft_deactivate_and_reactivate_lifecycle FAILED [ 66%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard FAILED [ 83%]
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export FAILED [100%]

================================== FAILURES ===================================
_________ test_post_and_put_vendor_fk_validation_and_no_error_masking _________

isolated_partner_client = <starlette.testclient.TestClient object at 0x0000019699EB3A10>

    def test_post_and_put_vendor_fk_validation_and_no_error_masking(isolated_partner_client):
        client = isolated_partner_client
    
        # 1. post_vendor dengan payment_term_kode tidak ada -> HTTP 400 menyebut termin
        resp = client.post(
            "/api/vendors",
            json={
                "kode": "VSYN-001",
                "nama": "Vendor Termin Salah",
                "payment_term_kode": "TERM-GHOST",
                "default_coa_kode": "AP-SYN-01",
            },
        )
        assert resp.status_code == 400
        detail_low = str(resp.json()["detail"]).lower()
>       assert "termin" in detail_low
E       assert 'termin' in "kode vendor 'vsyn-001' sudah ada."

tests\test_wave3e_partner_vendor_integrity.py:141: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\partner_api.py", line 140, in post_vendor
    c.execute(
    ~~~~~~~~~^
        "INSERT INTO vendors(kode,nama,kontak_nama,kontak_jabatan,npwp,no_telp,email,alamat,kota,provinsi,kode_pos, "
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<2 lines>...
         b.bank_nama, b.bank_rekening, b.bank_atas_nama, b.default_coa_kode, b.payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, current_branch, b.anchor_1, b.anchor_2)
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 214, in execute
    self._cur = self._conn.execute(sql, params)
                ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^
sqlite3.IntegrityError: FOREIGN KEY constraint failed

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\partner_api.py", line 149, in post_vendor
    raise HTTPException(400, f"Kode vendor '{kode}' sudah ada.")
fastapi.exceptions.HTTPException: 400: Kode vendor 'VSYN-001' sudah ada.
___________ test_import_vendor_atomic_all_or_nothing_and_validation ___________

isolated_partner_client = <starlette.testclient.TestClient object at 0x0000019698D4B9D0>

    def test_import_vendor_atomic_all_or_nothing_and_validation(isolated_partner_client):
        client = isolated_partner_client
    
        # Pre-seed 1 vendor existing untuk uji duplikat terhadap DB
        resp = client.post(
            "/api/vendors",
            json={
                "kode": "VSYN-EX01",
                "nama": "Vendor Existing DB",
                "payment_term_kode": "TERM-SYN-30",
                "default_coa_kode": "AP-SYN-01",
            },
        )
        assert resp.status_code == 200
    
        def _valid_row(kode_val="", nama_val="Vendor Auto Baris 1"):
            return [
                kode_val,
                nama_val,
                "Kontak",
                "Staff",
                "TERM-SYN-30",
                100000,
                "01.234.567.8-901.000",
                "021-111",
                "a@syn.test",
                "Jl Sintetik",
                "Kota",
                "Prov",
                "10001",
                "Bank A",
                "123",
                "PT A",
                "AP-SYN-01",
                1,
                "",
            ]
    
        # Semua skenario error: 1 baris valid (kode kosong -> auto-number) + 1 baris error
        error_cases = [
            # (a) format NPWP invalid saat diisi
            [
                _valid_row("", "Valid Sebelum NPWP Error"),
                ["VSYN-ERR1", "Vendor NPWP Salah", "", "", "TERM-SYN-30", 0, "12345", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
            ],
            # (b) format kode invalid
            [
                _valid_row("", "Valid Sebelum Kode Error"),
                ["SALAH-001", "Vendor Kode Salah", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
            ],
            # (c1) nominal_limit_kredit negatif
            [
                _valid_row("", "Valid Sebelum Limit Negatif"),
                ["VSYN-ERR2", "Vendor Limit Negatif", "", "", "TERM-SYN-30", -1500, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
            ],
            # (c2) nominal_limit_kredit non-angka
            [
                _valid_row("", "Valid Sebelum Limit Teks"),
                ["VSYN-ERR3", "Vendor Limit Teks", "", "", "TERM-SYN-30", "bukan-angka", "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
            ],
            # (d) payment_term_kode tidak terdaftar
            [
                _valid_row("", "Valid Sebelum Termin Error"),
                ["VSYN-ERR4", "Vendor Termin Tidak Ada", "", "", "TERM-NOPE", 0, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
            ],
            # (e1) default_coa_kode tidak terdaftar
            [
                _valid_row("", "Valid Sebelum COA Tidak Ada"),
                ["VSYN-ERR5", "Vendor COA Tidak Ada", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "COA-NOPE", 0, ""],
            ],
            # (e2) default_coa_kode non-leaf
            [
                _valid_row("", "Valid Sebelum COA Non-Leaf"),
                ["VSYN-ERR6", "Vendor COA Non-Leaf", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "HDR-SYN-00", 0, ""],
            ],
            # (f1) duplikat kode antar-baris dalam file (case-insensitive)
            [
                _valid_row("", "Valid Sebelum Duplikat File"),
                _valid_row("vsyn-dup1", "Vendor Dup A"),
                _valid_row("VSYN-DUP1", "Vendor Dup B"),
            ],
            # (f2) duplikat kode terhadap DB
            [
                _valid_row("", "Valid Sebelum Duplikat DB"),
                _valid_row("vsyn-ex01", "Vendor Tabrak DB"),
            ],
        ]
    
        for idx, rows_data in enumerate(error_cases):
            xlsx_bytes = _make_vendor_xlsx(rows_data)
            resp = client.post(
                "/api/import-vendor",
                files={"file": (f"err_{idx}.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            )
>           assert resp.status_code == 400, f"Kasus error ke-{idx} harus ditolak HTTP 400, dapat {resp.status_code}: {resp.text}"
E           AssertionError: Kasus error ke-0 harus ditolak HTTP 400, dapat 200: {"imported":2,"skipped":0,"errors":[]}
E           assert 200 == 400
E            +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3e_partner_vendor_integrity.py:328: AssertionError
___________ test_del_vendor_and_precheck_404_and_active_references ____________

isolated_partner_client = <starlette.testclient.TestClient object at 0x000001969A06D310>

    def test_del_vendor_and_precheck_404_and_active_references(isolated_partner_client):
        client = isolated_partner_client
    
        # 1. del_vendor kode fiktif -> HTTP 404 (0 audit_log ditulis)
        resp = client.delete("/api/vendors/VSYN-FIKTIF")
>       assert resp.status_code == 404
E       assert 200 == 404
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3e_partner_vendor_integrity.py:369: AssertionError
____________ test_vendor_soft_deactivate_and_reactivate_lifecycle _____________

isolated_partner_client = <starlette.testclient.TestClient object at 0x000001969A0163F0>

    def test_vendor_soft_deactivate_and_reactivate_lifecycle(isolated_partner_client):
        client = isolated_partner_client
    
        assert client.post("/api/vendors", json={"kode": "VSYN-LIFE", "nama": "Vendor Lifecycle"}).status_code == 200
    
        # Soft deactivate
        assert client.delete("/api/vendors/VSYN-LIFE").status_code == 200
        with db() as c:
            v_row = c.execute("SELECT kode, is_active FROM vendors WHERE kode='VSYN-LIFE'").fetchone()
            assert v_row is not None
            assert v_row["is_active"] == 0
    
        # Default GET /api/vendors tidak menampilkan vendor non-aktif
        active_list = client.get("/api/vendors").json()
        assert all(v["kode"] != "VSYN-LIFE" for v in active_list)
    
        # GET /api/vendors?include_inactive=true menampilkan vendor non-aktif dengan is_active=0
        all_list = client.get("/api/vendors?include_inactive=true").json()
        matched = [v for v in all_list if v["kode"] == "VSYN-LIFE"]
>       assert len(matched) == 1
E       assert 0 == 1
E        +  where 0 = len([])

tests\test_wave3e_partner_vendor_integrity.py:470: AssertionError
_____________ test_vendor_write_and_reactivate_head_branch_guard ______________

isolated_partner_client = <starlette.testclient.TestClient object at 0x000001969A015E00>

    def test_vendor_write_and_reactivate_head_branch_guard(isolated_partner_client):
        client = isolated_partner_client
    
        assert client.post("/api/vendors", json={"kode": "VSYN-HQ01", "nama": "Vendor HQ"}).status_code == 200
    
        # Pindah posisi ke cabang non-HQ (20002)
        with db() as c:
            c.execute("UPDATE settings SET value='20002' WHERE key='current_branch_id'")
    
        assert client.post("/api/vendors", json={"kode": "VSYN-BR01", "nama": "Vendor Cabang"}).status_code == 403
        assert client.put("/api/vendors/VSYN-HQ01", json={"nama": "Edit Cabang"}).status_code == 403
        assert client.delete("/api/vendors/VSYN-HQ01").status_code == 403
    
        xlsx_bytes = _make_vendor_xlsx([["VSYN-BR02", "Import Cabang"]])
        imp_resp = client.post(
            "/api/import-vendor",
            files={"file": ("cabang.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert imp_resp.status_code == 403
    
>       assert client.post("/api/vendors/VSYN-HQ01/reactivate").status_code == 403
E       AssertionError: assert 404 == 403
E        +  where 404 = <Response [404 Not Found]>.status_code
E        +    where <Response [404 Not Found]> = post('/api/vendors/VSYN-HQ01/reactivate')
E        +      where post = <starlette.testclient.TestClient object at 0x000001969A015E00>.post

tests\test_wave3e_partner_vendor_integrity.py:512: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\partner_api.py", line 123, in post_vendor
    current_branch = assert_head_branch(c, "Vendor")
  File "C:\Users\athia\Documents\00CEPLOK 1\core\settings.py", line 726, in assert_head_branch
    raise HTTPException(403, f"Otorisasi ditolak. {domain} hanya dapat dikelola di Kantor Pusat.")
fastapi.exceptions.HTTPException: 403: Otorisasi ditolak. Vendor hanya dapat dikelola di Kantor Pusat.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\partner_api.py", line 166, in put_vendor
    current_branch = assert_head_branch(c, "Vendor")
  File "C:\Users\athia\Documents\00CEPLOK 1\core\settings.py", line 726, in assert_head_branch
    raise HTTPException(403, f"Otorisasi ditolak. {domain} hanya dapat dikelola di Kantor Pusat.")
fastapi.exceptions.HTTPException: 403: Otorisasi ditolak. Vendor hanya dapat dikelola di Kantor Pusat.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\partner_api.py", line 194, in del_vendor
    current_branch = assert_head_branch(c, "Vendor")
  File "C:\Users\athia\Documents\00CEPLOK 1\core\settings.py", line 726, in assert_head_branch
    raise HTTPException(403, f"Otorisasi ditolak. {domain} hanya dapat dikelola di Kantor Pusat.")
fastapi.exceptions.HTTPException: 403: Otorisasi ditolak. Vendor hanya dapat dikelola di Kantor Pusat.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\partner_api.py", line 433, in import_vendor
    current_branch = assert_head_branch(c, "Vendor")
  File "C:\Users\athia\Documents\00CEPLOK 1\core\settings.py", line 726, in assert_head_branch
    raise HTTPException(403, f"Otorisasi ditolak. {domain} hanya dapat dikelola di Kantor Pusat.")
fastapi.exceptions.HTTPException: 403: Otorisasi ditolak. Vendor hanya dapat dikelola di Kantor Pusat.
_________________ test_anti_regression_vendor_crud_and_export _________________

isolated_partner_client = <starlette.testclient.TestClient object at 0x0000019699EB6E70>

    def test_anti_regression_vendor_crud_and_export(isolated_partner_client):
        client = isolated_partner_client
    
        payload = {
            "kode": "vsyn-full1",
            "nama": "PT Vendor Lengkap",
            "kontak_nama": "Andi",
            "kontak_jabatan": "Direktur",
            "npwp": "01.234.567.8-901.000",
            "no_telp": "021-555000",
            "email": "andi@vendor.test",
            "alamat": "Jl. Merdeka 1",
            "kota": "Jakarta",
            "provinsi": "DKI Jakarta",
            "kode_pos": "10110",
            "bank_nama": "Bank Sintetik",
            "bank_rekening": "99887766",
            "bank_atas_nama": "PT Vendor Lengkap",
            "default_coa_kode": "AP-SYN-01",
            "payment_term_kode": "TERM-SYN-30",
            "nominal_limit_kredit": "1250000.50",
            "is_pkp": 1,
            "default_wht_jenis": "PPh23",
        }
        create_resp = client.post("/api/vendors", json=payload)
        assert create_resp.status_code == 200
        assert create_resp.json()["kode"] == "VSYN-FULL1"
    
        # Edit
        edit_payload = dict(payload)
        edit_payload["nama"] = "PT Vendor Lengkap Revisi"
        edit_payload["nominal_limit_kredit"] = "2500000.75"
        assert client.put("/api/vendors/VSYN-FULL1", json=edit_payload).status_code == 200
    
        # List
        listed = client.get("/api/vendors?q=VSYN-FULL1").json()
        assert len(listed) == 1
        v = listed[0]
        assert v["kode"] == "VSYN-FULL1"
        assert v["nama"] == "PT Vendor Lengkap Revisi"
        assert v["default_coa_kode"] == "AP-SYN-01"
        assert v["payment_term_kode"] == "TERM-SYN-30"
        assert v["nominal_limit_kredit"] == pytest.approx(2500000.75)
        assert v["is_pkp"] == 1
    
        # Export
        exp_resp = client.get("/api/export-vendor")
        assert exp_resp.status_code == 200
        wb = openpyxl.load_workbook(io.BytesIO(exp_resp.content))
        ws = wb.active
        exported_rows = list(ws.iter_rows(min_row=2, values_only=True))
        assert len(exported_rows) == 1
        assert exported_rows[0][0] == "VSYN-FULL1"
        assert exported_rows[0][1] == "PT Vendor Lengkap Revisi"
        assert exported_rows[0][5] == pytest.approx(2500000.75)
    
        # Precheck -> Deactivate -> Reactivate
        assert client.get("/api/vendors/VSYN-FULL1/precheck").json()["can_delete"] is True
        assert client.delete("/api/vendors/VSYN-FULL1").status_code == 200
>       assert client.post("/api/vendors/VSYN-FULL1/reactivate").status_code == 200
E       AssertionError: assert 404 == 200
E        +  where 404 = <Response [404 Not Found]>.status_code
E        +    where <Response [404 Not Found]> = post('/api/vendors/VSYN-FULL1/reactivate')
E        +      where post = <starlette.testclient.TestClient object at 0x0000019699EB6E70>.post

tests\test_wave3e_partner_vendor_integrity.py:574: AssertionError
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
tests/test_wave3e_partner_vendor_integrity.py: 108 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
tests/test_wave3e_partner_vendor_integrity.py: 151 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation
tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation
tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave3e_partner_vendor_integrity.py::test_post_and_put_vendor_fk_validation_and_no_error_masking
FAILED tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation
FAILED tests/test_wave3e_partner_vendor_integrity.py::test_del_vendor_and_precheck_404_and_active_references
FAILED tests/test_wave3e_partner_vendor_integrity.py::test_vendor_soft_deactivate_and_reactivate_lifecycle
FAILED tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard
FAILED tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export
====================== 6 failed, 1343 warnings in 9.15s =======================
```

---

## BAGIAN D — LOG MENTAH UTUH PYTEST FOTO SESUDAH

Perintah: `py -m pytest tests/test_wave3e_partner_vendor_integrity.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave3e_partner_vendor_integrity.py::test_post_and_put_vendor_fk_validation_and_no_error_masking PASSED [ 16%]
tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation PASSED [ 33%]
tests/test_wave3e_partner_vendor_integrity.py::test_del_vendor_and_precheck_404_and_active_references PASSED [ 50%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_soft_deactivate_and_reactivate_lifecycle PASSED [ 66%]
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard PASSED [ 83%]
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave3e_partner_vendor_integrity.py: 114 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave3e_partner_vendor_integrity.py: 179 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3e_partner_vendor_integrity.py: 36 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_wave3e_partner_vendor_integrity.py::test_import_vendor_atomic_all_or_nothing_and_validation
tests/test_wave3e_partner_vendor_integrity.py::test_vendor_write_and_reactivate_head_branch_guard
tests/test_wave3e_partner_vendor_integrity.py::test_anti_regression_vendor_crud_and_export
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 6 passed, 1415 warnings in 9.77s =======================
```
