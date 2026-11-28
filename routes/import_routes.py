from core.time_helper import get_current_time_str, get_current_date_str
# import_routes.py — Import/Export Excel untuk master data
import logging
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from core.auth import get_current_user
from fastapi.responses import StreamingResponse
import io
import json
from decimal import Decimal, InvalidOperation
from core import db, rows
from core.money import to_sen, from_sen
from core.numbering import generate_kode
from core.utils import check_openpyxl, _scalar, is_period_locked
from core.utils.excel_helper import sh, sd, aw, info_sheet, buf_response
from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch
from core.audit_service import write_audit
from payroll.core.validation import validate_ptkp_for_entity
from datetime import datetime, timedelta

_log = logging.getLogger(__name__)


router = APIRouter(prefix="/api/import", tags=["import"])

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    OPENPYXL_OK = True
except ImportError:
    OPENPYXL_OK = False



# ── Template Download ──────────────────────────────────────────────────────────

@router.get("/template-karyawan")
def template_karyawan():
    check_openpyxl()
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Karyawan"
    cols = ["kode*","nama*","jabatan","divisi","no_ktp","npwp","no_telp","alamat",
            "gaji_pokok","tgl_masuk (YYYY-MM-DD)","status (Aktif/Non-Aktif)","bpjs_kes","bpjs_tk","email","status_ptkp","bank_nama","bank_rekening"]
    sh(ws, 1, cols)
    contoh = [
        ["KRY-001","Budi Santoso","Manager Proyek","Teknik","3271234567890001","12.345.678.9-001.000","0812-3456-7890","Jl. Contoh No.1","15000000","2023-01-15","Aktif","","","budi@email.com","K/1","BCA","1234567890"],
        ["KRY-002","Siti Rahayu","Admin Keuangan","Finance","3271234567890002","","0812-9876-5432","","8000000","2023-03-01","Aktif","","","siti@email.com","TK/0","",""],
    ]
    for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
    ws.freeze_panes = "A2"; aw(ws)
    ws_info = wb.create_sheet("Petunjuk")
    info = [["PETUNUUK PENGISIAN"],[""],["Kolom bertanda * wajib diisi"],
            ["kode: unik, tidak boleh sama (contoh: KRY-001)"],
            ["gaji_pokok: angka tanpa titik/koma (contoh: 10000000)"],
            ["tgl_masuk: format YYYY-MM-DD (contoh: 2024-01-15)"],
            ["status: tulis 'Aktif' atau 'Non-Aktif'"],["Hapus baris contoh sebelum import"]]
    for i, r in enumerate(info, 1):
        ws_info.cell(row=i, column=1, value=r[0]).font = Font(bold=(i==1))
    ws_info.column_dimensions['A'].width = 60
    return buf_response(wb, "template_karyawan.xlsx")

@router.get("/template-tukang")
def template_tukang():
    check_openpyxl()
    with db() as c:
        groups = rows(c.execute("SELECT id,kode,nama FROM labor_groups WHERE is_active=1 ORDER BY kode").fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Tukang"
    cols = ["group_kode*","nama*","jabatan* (Mandor/Tukang/Kenek)","no_ktp","npwp","no_telp",
            "alamat","tgl_lahir (YYYY-MM-DD)","bank_nama","bank_rekening","is_active (1/0)","bank_atas_nama",
            "status_ptkp (opsional jika non-pemotong)"]
    sh(ws, 1, cols)
    contoh = [
        ["GRP-01","Ahmad Mandor","Mandor","3271000000000001","","0812-0000-0001","Jakarta","1985-06-15","BCA","1234567890",1,"Ahmad Mandor",""],
        ["GRP-01","Budi Tukang","Tukang","3271000000000002","","","","","","",1,"",""],
    ]
    for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
    ws.freeze_panes = "A2"; aw(ws)
    ws_grp = wb.create_sheet("Daftar Grup (Referensi)")
    sh(ws_grp, 1, ["Kode Grup","Nama Grup"])
    for i, g in enumerate(groups, 2): sd(ws_grp, i, [g['kode'], g['nama']], alt=(i%2==0))
    if not groups:
        ws_grp.cell(row=2, column=1, value="(belum ada grup - buat dulu di aplikasi)")
    ws_grp.column_dimensions['A'].width = 15; ws_grp.column_dimensions['B'].width = 30
    return buf_response(wb, "template_tukang.xlsx")

@router.get("/template-ter")
def template_ter():
    check_openpyxl()
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Tarif TER"
    cols = ["Kode TER*","Kategori TER*","Frekuensi*","Batas Bawah Bruto (Rp)*","Batas Atas Bruto (Rp)*","Tarif (%)*","Berlaku Mulai*"]
    sh(ws, 1, cols)
    contoh = [
        ["TER-B-01", "B", "BULANAN", "0", "6200000", "0", "2024-01-01"],
        ["TER-B-02", "B", "BULANAN", "6200000", "100000000", "2.5", "2024-01-01"],
        ["TER-B-03", "B", "BULANAN", "100000000", "0", "15.0", "2024-01-01"]
    ]
    for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
    ws.freeze_panes = "A2"; aw(ws)
    info = [
        "PETUNJUK IMPORT TARIF TER",
        "",
        "* Kolom bertanda * wajib diisi",
        "• Kategori TER: A, B, C, HARIAN",
        "• Batas Bruto: dalam satuan Rupiah penuh (contoh: 6200000 = Rp6,2 juta)",
        "• Tarif: dalam satuan persen (contoh: 0.25 = 0,25%)",
        "• Batas Atas Bruto = 0 berarti 'sampai tak terhingga'",
        "• Berlaku Mulai: format YYYY-MM-DD",
        "• Hapus baris contoh sebelum import"
    ]
    info_sheet(wb, info)
    return buf_response(wb, "template_tarif_ter.xlsx")

# ── Import ─────────────────────────────────────────────────────────────────────

def _sync_imported_tax_profile(
    c,
    *,
    person_kode: str,
    kat_emp: str,
    npwp: str,
    status_ptkp: str | None,
    berlaku_mulai: str,
    branch_id: int,
    now: str,
    actor: str = "system",
) -> None:
    ptp_ptkp = status_ptkp if status_ptkp else "-"
    upd = c.execute(
        "UPDATE personnel_tax_profiles "
        "SET npwp = ?, status_ptkp = ?, branch_id = ?, updated_at = ?, updated_by = ? "
        "WHERE person_kode = ? AND kat_emp = ? AND is_active = 1",
        (npwp, ptp_ptkp, branch_id, now, actor, person_kode, kat_emp),
    )
    if upd.rowcount == 0:
        c.execute(
            "INSERT INTO personnel_tax_profiles "
            "(person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id, created_at, created_by) "
            "VALUES (?, ?, 'GROSS', ?, ?, ?, 1, ?, ?, ?) "
            "ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET "
            "kat_emp = excluded.kat_emp, npwp = excluded.npwp, status_ptkp = excluded.status_ptkp, "
            "is_active = 1, branch_id = excluded.branch_id, updated_at = excluded.created_at, updated_by = excluded.created_by",
            (person_kode, kat_emp, npwp, ptp_ptkp, berlaku_mulai, branch_id, now, actor),
        )


@router.post("/karyawan")
async def import_karyawan(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
        raise HTTPException(400, "Tipe file tidak valid. Harus format Excel (.xlsx)")
    check_openpyxl()
    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    results = {"imported": 0, "skipped": 0, "errors": []}
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Master Data hanya dapat diimpor di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Master Data")

        for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not r or not r[0] or not r[1]: continue
            kode = str(r[0]).strip(); nama = str(r[1]).strip()
            if not kode or not nama: results["skipped"] += 1; continue
            try:
                now = get_current_time_str()
                npwp_val = str(r[5] or '').strip()
                npwp_ada_val = 1 if npwp_val else 0
                raw_ptkp = str(r[14] or '').strip() if len(r) > 14 else ''
                clean_ptkp = validate_ptkp_for_entity(c, raw_ptkp)
                tgl_masuk_val = str(r[9] or '').strip()
                existing_emp = c.execute("SELECT kode FROM employees WHERE kode=?", (kode,)).fetchone()
                c.execute(
                    "INSERT INTO employees"
                    "(kode,nama,jabatan,divisi,no_ktp,npwp,npwp_ada,no_telp,alamat,gaji_pokok,tgl_masuk,status,ikut_bpjs_kes,no_bpjs_kes,ikut_bpjs_tk,no_bpjs_tk, "
                    "email, status_ptkp, bank_nama, bank_rekening, "
                    "created_at, created_by, updated_at, updated_by, branch_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(kode) DO UPDATE SET "
                    "nama=excluded.nama, jabatan=excluded.jabatan, divisi=excluded.divisi, no_ktp=excluded.no_ktp, "
                    "npwp=excluded.npwp, npwp_ada=excluded.npwp_ada, no_telp=excluded.no_telp, alamat=excluded.alamat, "
                    "gaji_pokok=excluded.gaji_pokok, tgl_masuk=excluded.tgl_masuk, status=excluded.status, "
                    "ikut_bpjs_kes=excluded.ikut_bpjs_kes, no_bpjs_kes=excluded.no_bpjs_kes, "
                    "ikut_bpjs_tk=excluded.ikut_bpjs_tk, no_bpjs_tk=excluded.no_bpjs_tk, "
                    "email=excluded.email, status_ptkp=excluded.status_ptkp, bank_nama=excluded.bank_nama, "
                    "bank_rekening=excluded.bank_rekening, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
                    (kode, nama,
                     str(r[2] or '').strip(), str(r[3] or '').strip(),
                     str(r[4] or '').strip(), npwp_val, npwp_ada_val,
                     str(r[6] or '').strip(), str(r[7] or '').strip(),
                     to_sen(Decimal(str(r[8]).strip() or '0')) if r[8] else to_sen(0),
                     tgl_masuk_val, str(r[10] or 'Aktif').strip(),
                     1 if str(r[11] or '').strip() not in ('', '-', '0') else 0,
                     str(r[11] or '').strip() if str(r[11] or '').strip() not in ('', '-', '0') else None,
                     1 if str(r[12] or '').strip() not in ('', '-', '0') else 0,
                     str(r[12] or '').strip() if str(r[12] or '').strip() not in ('', '-', '0') else None,
                     str(r[13] or '').strip() if len(r) > 13 else '',
                     clean_ptkp,
                     str(r[15] or '').strip() if len(r) > 15 else '',
                     str(r[16] or '').strip() if len(r) > 16 else '',
                     now, actor, now, actor, current_branch)
                )
                if c.rowcount:
                    _sync_imported_tax_profile(
                        c,
                        person_kode=kode,
                        kat_emp="EMPLOYEE",
                        npwp=npwp_val,
                        status_ptkp=clean_ptkp,
                        berlaku_mulai=(tgl_masuk_val[:10] if tgl_masuk_val else now[:10]),
                        branch_id=current_branch,
                        now=now,
                        actor=actor,
                    )
                    write_audit(
                        c,
                        "employees",
                        kode,
                        "UPDATE" if existing_emp else "INSERT",
                        None,
                        {"kode": kode, "nama": nama, "source": "import-excel"},
                        user=actor,
                    )
                    results["imported"] += 1
                else:
                    results["skipped"] += 1
                    results["errors"].append(f"Baris {i}: Gagal menyimpan/update Kode '{kode}'")
            except HTTPException as he:
                results["skipped"] += 1
                results["errors"].append(f"Baris {i}: {he.detail}")
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
    return results

@router.post("/tukang")
async def import_tukang(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
        raise HTTPException(400, "Tipe file tidak valid. Harus format Excel (.xlsx)")
    check_openpyxl()
    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    results = {"imported": 0, "skipped": 0, "errors": []}
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Master Data hanya dapat diimpor di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Master Data")

        group_map = {r['kode']: r['id'] for r in c.execute(
            "SELECT kode,id FROM labor_groups WHERE is_active=1"
        ).fetchall()}
        for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not r or not r[0] or not r[1]: continue
            gkode = str(r[0]).strip(); nama = str(r[1]).strip()
            jabatan = str(r[2] or 'Tukang').strip()
            if gkode not in group_map:
                results["skipped"] += 1
                results["errors"].append(f"Baris {i}: Grup '{gkode}' tidak ditemukan"); continue
            if jabatan not in ('Mandor','Tukang','Kenek'): jabatan = 'Tukang'
            try:
                no_ktp = str(r[3] or '').strip()
                existing = c.execute(
                    "SELECT id FROM labor_members WHERE group_id=? AND LOWER(nama)=LOWER(?) AND is_active=1",
                    (group_map[gkode], nama)
                ).fetchone()
                if existing:
                    results["skipped"] += 1
                    results["errors"].append(f"Baris {i}: '{nama}' di grup '{gkode}' sudah ada, dilewati"); continue
                now = get_current_time_str()
                npwp_val = str(r[4] or '').strip()
                npwp_ada_val = 1 if npwp_val else 0
                has_ptkp_col = len(r) > 12
                raw_ptkp = str(r[12] or '').strip() if has_ptkp_col else ''
                clean_ptkp = validate_ptkp_for_entity(c, raw_ptkp)

                worker_kode = None
                existing_worker_ptkp = None
                if no_ktp:
                    found = c.execute("SELECT kode, status_ptkp FROM workers WHERE no_ktp=? LIMIT 1", (no_ktp,)).fetchone()
                    if found:
                        worker_kode = found["kode"]
                        existing_worker_ptkp = found["status_ptkp"]

                if not worker_kode:
                    worker_kode = generate_kode(c, 'worker', nama)
                    final_worker_ptkp = clean_ptkp
                    c.execute(
                        "INSERT INTO workers(kode,nama,keahlian,no_ktp,npwp,npwp_ada,no_telp,alamat,tgl_lahir,"
                        "status,jenis_pegawai,status_ptkp,ikut_bpjs_kes,ikut_bpjs_tk,bank_nama,bank_rekening,bank_atas_nama,is_active,"
                        "created_at,created_by,updated_at,updated_by,branch_id) "
                        "VALUES(?,?,?,?,?,?,?,?,?,'Aktif','Harian',?,0,0,?,?,?,1,?,?,?,?,?)",
                        (worker_kode, nama, jabatan.upper(), no_ktp, npwp_val, npwp_ada_val,
                         str(r[5] or '').strip(), str(r[6] or '').strip(), str(r[7] or '').strip(),
                         final_worker_ptkp,
                         str(r[8] or '').strip(), str(r[9] or '').strip(),
                         str(r[11] or '').strip() if len(r) > 11 else '',
                         now, actor, now, actor, current_branch)
                    )
                    write_audit(
                        c, "workers", worker_kode, "INSERT", None,
                        {"kode": worker_kode, "nama": nama, "source": "import-excel"}, user=actor,
                    )
                else:
                    if has_ptkp_col:
                        final_worker_ptkp = clean_ptkp
                        c.execute(
                            "UPDATE workers SET nama=?, keahlian=?, npwp=?, npwp_ada=?, no_telp=?, alamat=?, tgl_lahir=?, "
                            "status_ptkp=?, bank_nama=?, bank_rekening=?, bank_atas_nama=?, updated_at=?, updated_by=? WHERE kode=?",
                            (nama, jabatan.upper(), npwp_val, npwp_ada_val, str(r[5] or '').strip(), str(r[6] or '').strip(),
                             str(r[7] or '').strip(), final_worker_ptkp, str(r[8] or '').strip(), str(r[9] or '').strip(),
                             str(r[11] or '').strip() if len(r) > 11 else '', now, actor, worker_kode)
                        )
                    else:
                        final_worker_ptkp = existing_worker_ptkp
                        c.execute(
                            "UPDATE workers SET nama=?, keahlian=?, npwp=?, npwp_ada=?, no_telp=?, alamat=?, tgl_lahir=?, "
                            "bank_nama=?, bank_rekening=?, bank_atas_nama=?, updated_at=?, updated_by=? WHERE kode=?",
                            (nama, jabatan.upper(), npwp_val, npwp_ada_val, str(r[5] or '').strip(), str(r[6] or '').strip(),
                             str(r[7] or '').strip(), str(r[8] or '').strip(), str(r[9] or '').strip(),
                             str(r[11] or '').strip() if len(r) > 11 else '', now, actor, worker_kode)
                        )
                    write_audit(
                        c, "workers", worker_kode, "UPDATE", None,
                        {"kode": worker_kode, "nama": nama, "source": "import-excel"}, user=actor,
                    )

                _sync_imported_tax_profile(
                    c,
                    person_kode=worker_kode,
                    kat_emp="WORKER",
                    npwp=npwp_val,
                    status_ptkp=final_worker_ptkp,
                    berlaku_mulai=now[:10],
                    branch_id=current_branch,
                    now=now,
                    actor=actor,
                )

                c.execute(
                    "INSERT INTO labor_members"
                    "(group_id,worker_kode,nama,jabatan,is_active, "
                    "created_at, created_by, updated_at, updated_by, branch_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (group_map[gkode], worker_kode, nama, jabatan,
                     1 if len(r) > 10 and str(r[10]).strip() in ('1','true','True','Aktif') else 0,
                     now, actor, now, actor, current_branch)
                )
                results["imported"] += 1
            except HTTPException as he:
                results["skipped"] += 1
                results["errors"].append(f"Baris {i}: {he.detail}")
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
    return results


@router.post("/ter")
async def import_ter(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
        raise HTTPException(400, "Tipe file tidak valid. Harus format Excel (.xlsx)")
    check_openpyxl()
    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")
    
    results = {"imported": 0, "skipped": 0, "errors": []}
    groups_to_close = set()
    rows_to_insert = []

    for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not r or not r[0] or not r[1]: continue
        try:
            kode_ter = str(r[0]).strip()
            kategori_ter = str(r[1]).strip().upper()
            frekuensi = str(r[2] or '').strip().upper()
            if kategori_ter not in ('A', 'B', 'C', 'HARIAN') or frekuensi not in ('BULANAN', 'HARIAN'):
                results["skipped"] += 1; results["errors"].append(f"Baris {i}: Kategori/Frekuensi tidak valid")
                continue

            bawah_dec = Decimal(str(r[3] if r[3] is not None else 0).strip() or '0')
            atas_dec = Decimal(str(r[4] if r[4] is not None else 0).strip() or '0')
            tarif_dec = Decimal(str(r[5] if r[5] is not None else 0).strip() or '0')
            berlaku_mulai = str(r[6] or '').strip()
            datetime.strptime(berlaku_mulai, "%Y-%m-%d")

            min_bruto_sen = to_sen(bawah_dec)
            max_bruto_sen = to_sen(atas_dec)
            rate_bp = int((tarif_dec * Decimal("100")).to_integral_value())

            if min_bruto_sen < 0 or max_bruto_sen < 0:
                raise ValueError("Batas bruto tidak boleh negatif")
            if max_bruto_sen != 0 and max_bruto_sen < min_bruto_sen:
                raise ValueError("Batas atas bruto harus >= batas bawah bruto (atau 0 untuk tak terhingga)")
            if not (0 <= rate_bp <= 10000):
                raise ValueError("Tarif harus berada di antara 0% dan 100%")

            groups_to_close.add((kategori_ter, frekuensi, berlaku_mulai))
            rows_to_insert.append({
                "kode_ter": kode_ter, "kategori_ter": kategori_ter, "tipe_frekuensi": frekuensi,
                "min_bruto_sen": min_bruto_sen, "max_bruto_sen": max_bruto_sen, "rate_bp": rate_bp,
                "berlaku_mulai": berlaku_mulai
            })
        except (InvalidOperation, ValueError, TypeError, IndexError) as e:
            results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")

    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        assert_head_branch(c, "Tarif TER Pajak")
        if not rows_to_insert:
            return results
        # SCD2: Tutup masa berlaku bracket lama
        for kat, frek, tgl in groups_to_close:
            try:
                tgl_obj = datetime.strptime(tgl, "%Y-%m-%d")
                h_min_1 = (tgl_obj - timedelta(days=1)).strftime("%Y-%m-%d")
                c.execute(
                    "UPDATE tax_ter_rates SET berlaku_sampai = ? "
                    "WHERE kategori_ter = ? AND tipe_frekuensi = ? AND berlaku_sampai = '9999-12-31' AND berlaku_mulai < ?",
                    (h_min_1, kat, frek, tgl)
                )
            except Exception as e:
                _log.error(f"Error SCD2 TER: {e}")

        # Insert bracket baru
        for r in rows_to_insert:
            try:
                res = c.execute(
                    "INSERT OR IGNORE INTO tax_ter_rates ("
                    "kode_ter, kategori_ter, tipe_frekuensi, min_bruto_sen, max_bruto_sen, rate_bp, "
                    "berlaku_mulai, berlaku_sampai, is_active, created_by) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, '9999-12-31', 1, ?)",
                    (r["kode_ter"], r["kategori_ter"], r["tipe_frekuensi"], r["min_bruto_sen"], 
                     r["max_bruto_sen"], r["rate_bp"], r["berlaku_mulai"], actor)
                )
                if res.rowcount:
                    write_audit(
                        c, "tax_ter_rates", r["kode_ter"], "INSERT", None,
                        {"kode_ter": r["kode_ter"], "kategori_ter": r["kategori_ter"], "rate_bp": r["rate_bp"]},
                        user=actor,
                    )
                    results["imported"] += 1
                else:
                    results["skipped"] += 1
            except Exception as e:
                results["skipped"] += 1; results["errors"].append(f"Gagal simpan {r['kode_ter']}: {e}")

    return results

# ── Export ─────────────────────────────────────────────────────────────────────

@router.get("/export-karyawan")
def export_karyawan(user: dict = Depends(get_current_user)):
    check_openpyxl()
    with db() as c:
        data = rows(c.execute(
            "SELECT kode,nama,jabatan,divisi,no_ktp,npwp,no_telp,alamat,gaji_pokok,tgl_masuk,status,no_bpjs_kes as bpjs_kes,no_bpjs_tk as bpjs_tk, email, status_ptkp, bank_nama, bank_rekening "
            "FROM employees WHERE is_active=1 ORDER BY nama"
        ).fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Karyawan"
    cols = ["Kode","Nama","Jabatan","Divisi","No. KTP","NPWP","No. Telp","Alamat","Gaji Pokok","Tgl Masuk","Status","BPJS Kes","BPJS TK","Email","Status PTKP","Bank Nama","Bank Rekening"]
    sh(ws, 1, cols)
    keys = ['kode','nama','jabatan','divisi','no_ktp','npwp','no_telp','alamat','gaji_pokok','tgl_masuk','status','bpjs_kes','bpjs_tk','email','status_ptkp','bank_nama','bank_rekening']
    for i, r in enumerate(data, 2):
        vals = [r.get(k,'') for k in keys]
        vals[8] = from_sen(vals[8])
        sd(ws, i, vals, alt=(i%2==0))
    aw(ws)
    return buf_response(wb, "data_karyawan.xlsx")

@router.get("/export-tukang")
def export_tukang(user: dict = Depends(get_current_user)):
    check_openpyxl()
    with db() as c:
        data = rows(c.execute(
            "SELECT g.kode as gkode,g.nama as gnama,m.nama,m.jabatan,w.no_ktp,w.npwp,w.no_telp,w.alamat,"
            "w.tgl_lahir,w.bank_nama,w.bank_rekening,w.bank_atas_nama,"
            "CASE m.is_active WHEN 1 THEN 'Aktif' ELSE 'Non-Aktif' END as status "
            "FROM labor_members m "
            "JOIN labor_groups g ON g.id=m.group_id "
            "LEFT JOIN workers w ON w.kode=m.worker_kode "
            "ORDER BY g.kode,m.jabatan,m.nama"
        ).fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Tukang & Mandor"
    sh(ws, 1, ["Grup Kode","Grup Nama","Nama","Jabatan","No. KTP","NPWP","No. Telp","Alamat",
               "Tgl Lahir","Bank Nama","Bank Rekening","Bank Atas Nama","Status"])
    keys = ['gkode','gnama','nama','jabatan','no_ktp','npwp','no_telp','alamat',
            'tgl_lahir','bank_nama','bank_rekening','bank_atas_nama','status']
    cur_group = None
    for i, r in enumerate(data, 2):
        sd(ws, i, [r.get(k,'') for k in keys], alt=(i%2==0))
        if r.get('gkode') != cur_group:
            ws.cell(row=i, column=1).font = Font(bold=True)
            ws.cell(row=i, column=2).font = Font(bold=True)
            cur_group = r.get('gkode')
    aw(ws)
    return buf_response(wb, "data_tukang.xlsx")

@router.get("/export-ter")
def export_ter(user: dict = Depends(get_current_user)):
    check_openpyxl()
    with db() as c:
        data = rows(c.execute(
            "SELECT kode_ter, kategori_ter, tipe_frekuensi, min_bruto_sen, max_bruto_sen, rate_bp, berlaku_mulai "
            "FROM tax_ter_rates WHERE is_active=1 ORDER BY kategori_ter, min_bruto_sen"
        ).fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Tarif TER"
    cols = ["Kode TER","Kategori TER","Frekuensi","Batas Bawah Bruto (Rp)","Batas Atas Bruto (Rp)","Tarif (%)","Berlaku Mulai"]
    sh(ws, 1, cols)
    for i, r in enumerate(data, 2):
        batas_bawah = r["min_bruto_sen"] / 100.0
        batas_atas = r["max_bruto_sen"] / 100.0
        tarif = r["rate_bp"] / 100.0
        
        batas_bawah_fmt = int(batas_bawah) if batas_bawah.is_integer() else batas_bawah
        batas_atas_fmt = int(batas_atas) if batas_atas.is_integer() else batas_atas
        
        vals = [r["kode_ter"], r["kategori_ter"], r["tipe_frekuensi"], batas_bawah_fmt, batas_atas_fmt, tarif, r["berlaku_mulai"]]
        sd(ws, i, vals, alt=(i%2==0))
    aw(ws)
    return buf_response(wb, "export_tarif_ter.xlsx")


@router.get("/export-coa")
def export_coa():
    """Ekspor COA 11-kolom siap import selaras dengan routes/admin_routes."""
    from routes.admin_routes import export_coa as _admin_export_coa
    return _admin_export_coa()

@router.get("/export-coa-backup")
def export_coa_backup():
    """Ekspor Backup Lengkap COA (Audit & Saldo) selaras dengan routes/admin_routes."""
    from routes.admin_routes import export_coa_backup as _admin_export_coa_backup
    return _admin_export_coa_backup()

@router.get("/export-bulk")
def export_bulk(entities: str):
    check_openpyxl()
    from core import coa_parser
    ents = entities.split(',')
    wb = openpyxl.Workbook()
    # Remove default sheet
    default_ws = wb.active
    wb.remove(default_ws)
    
    with db() as c:
        if 'coa' in ents:
            ws = wb.create_sheet("COA")
            c.execute("SELECT category_length, parent_length, child_length FROM coa_format WHERE id = 1")
            fmt = c.fetchone()
            if fmt:
                data = rows(c.execute("""
                    SELECT c.kode, c.nama, c.category_id, c.is_contra, p.kode as parent_kode 
                    FROM coa c LEFT JOIN coa p ON c.parent_id = p.id
                    WHERE c.is_active=1 ORDER BY c.kode
                """).fetchall())
                sh(ws, 1, ["kategori_*", "parent_*", "child_*", "nama_*", "category_id", "kode_induk", "is_contra", "keterangan"])
                for i, r in enumerate(data, 2):
                    kode = r["kode"]; cat_len = fmt["category_length"]; par_len = fmt["parent_length"]
                    sd(ws, i, [
                        kode[:cat_len], kode[cat_len:cat_len+par_len], kode[cat_len+par_len:],
                        r["nama"], r["category_id"], coa_parser.display(r["parent_kode"]) if r["parent_kode"] else "", r["is_contra"], ""
                    ], alt=(i%2==0))
                aw(ws)

        if 'bank' in ents:
            ws = wb.create_sheet("Rekening Bank")
            data = rows(c.execute("SELECT ba.*, c.nama as coa_nama FROM bank_accounts ba JOIN coa c ON c.kode=ba.coa_kode ORDER BY ba.bank_nama").fetchall())
            sh(ws, 1, ["Nama Bank","No Rekening","Atas Nama","COA Kode","COA Nama"])
            for i, r in enumerate(data, 2): sd(ws, i, [r['bank_nama'], r['no_rekening'], r['nama_rekening'], r['coa_kode'], r['coa_nama']], alt=(i%2==0))
            aw(ws)

        if 'vendors' in ents:
            ws = wb.create_sheet("Vendor")
            data = rows(c.execute("SELECT * FROM vendors WHERE is_active=1 ORDER BY nama").fetchall())
            sh(ws, 1, ["Kode","Nama","NPWP","No. Telp","Email","Alamat","Bank Nama","Rekening","Atas Nama"])
            keys = ['kode','nama','npwp','no_telp','email','alamat','bank_nama','bank_rekening','bank_atas_nama']
            for i, r in enumerate(data, 2): sd(ws, i, [r.get(k,'') for k in keys], alt=(i%2==0))
            aw(ws)

        if 'customers' in ents:
            ws = wb.create_sheet("Customer")
            data = rows(c.execute("SELECT * FROM customers WHERE is_active=1 ORDER BY nama").fetchall())
            sh(ws, 1, ["Kode","Nama","NPWP","No. Telp","Email","Alamat","Bank Nama","Rekening","Atas Nama"])
            keys = ['kode','nama','npwp','no_telp','email','alamat','bank_nama','bank_rekening','bank_atas_nama']
            for i, r in enumerate(data, 2): sd(ws, i, [r.get(k,'') for k in keys], alt=(i%2==0))
            aw(ws)

        if 'cc' in ents:
            ws = wb.create_sheet("Proyek CC")
            data = rows(c.execute("SELECT * FROM cost_centers ORDER BY kode").fetchall())
            sh(ws, 1, ["Kode","Nama","Status","Tipe","Customer Kode","Nilai Kontrak","Tgl Mulai","Tgl Selesai"])
            keys = ['kode','nama','status','tipe','customer_kode','nilai_kontrak','tgl_mulai','tgl_selesai']
            for i, r in enumerate(data, 2):
                vals = [r.get(k,'') for k in keys]
                vals[5] = from_sen(vals[5])
                sd(ws, i, vals, alt=(i%2==0))
            aw(ws)

        if 'employees' in ents:
            ws = wb.create_sheet("Karyawan")
            data = rows(c.execute("SELECT * FROM employees WHERE is_active=1 ORDER BY nama").fetchall())
            sh(ws, 1, ["Kode","Nama","Jabatan","Divisi","Gaji Pokok","Status","Bank","Rekening","Email","Status PTKP"])
            keys = ['kode','nama','jabatan','divisi','gaji_pokok','status','bank_nama','bank_rekening','email','status_ptkp']
            for i, r in enumerate(data, 2):
                vals = [r.get(k,'') for k in keys]
                vals[4] = from_sen(vals[4])
                sd(ws, i, vals, alt=(i%2==0))
            aw(ws)

        if 'workers' in ents:
            ws = wb.create_sheet("Tukang")
            data = rows(c.execute("SELECT * FROM workers WHERE is_active=1 ORDER BY nama").fetchall())
            sh(ws, 1, ["Kode","Nama","Keahlian","Upah Harian","No KTP","No Telp","Bank","Rekening"])
            keys = ['kode','nama','keahlian','upah_harian','no_ktp','no_telp','bank_nama','bank_rekening']
            for i, r in enumerate(data, 2): sd(ws, i, [r.get(k,'') for k in keys], alt=(i%2==0))
            aw(ws)

    return buf_response(wb, "Bulk_Export_Master.xlsx")


# ── Smart Sync (JSON) ──────────────────────────────────────────────────────────

@router.get("/export-sync")
def export_sync(prefix: str, start_date: str = "", end_date: str = ""):
    """
    Ekspor jurnal berdasarkan prefix dokumen (misal: JRN-D1-)
    dan rentang tanggal.
    """
    if not prefix:
        raise HTTPException(400, "Prefix wajib diisi")
    
    with db() as c:
        query_header = "SELECT * FROM journal_header WHERE kode LIKE ? AND is_void = 0 "
        params_header = [f"{prefix}%"]
        
        if start_date:
            query_header += " AND tanggal >= ?"
            params_header.append(start_date)
        if end_date:
            query_header += " AND tanggal <= ?"
            params_header.append(end_date)
            
        query_header += " ORDER BY tanggal, created_at, kode"
        
        headers = rows(c.execute(query_header, params_header).fetchall())
        
        if not headers:
            return {"headers": [], "lines": []}
            
        # Using a join to fetch corresponding lines safely without limits of IN clause
        query_lines = """
            SELECT l.* 
            FROM journal_lines l
            JOIN journal_header h ON l.header_kode = h.kode
            WHERE h.kode LIKE ? AND h.is_void = 0
        """
        params_lines = [f"{prefix}%"]
        
        if start_date:
            query_lines += " AND h.tanggal >= ?"
            params_lines.append(start_date)
        if end_date:
            query_lines += " AND h.tanggal <= ?"
            params_lines.append(end_date)
            
        query_lines += " ORDER BY h.tanggal, h.kode, l.id"
        
        lines = rows(c.execute(query_lines, params_lines).fetchall())
        
        return {
            "headers": headers,
            "lines": lines
        }


def validate_coa(c, kode_list: list) -> list:
    placeholders = ",".join("?" * len(kode_list))
    rows = c.execute(
        f"SELECT kode FROM coa WHERE kode IN ({placeholders}) AND is_leaf = 1 AND is_active = 1",
        kode_list
    ).fetchall()
    valid = {row["kode"] for row in rows}
    return [k for k in kode_list if k not in valid]

def _parse_positive_branch_id(raw_value) -> int:
    """Validate an explicit operational branch_id (> 0, non-bool integer)."""
    if raw_value is None or isinstance(raw_value, bool):
        raise ValueError("branch_id wajib eksplisit dan tidak boleh kosong/0")
    branch_id = int(raw_value)
    if branch_id <= 0:
        raise ValueError("branch_id harus bernilai > 0 (bukan SYSTEM_ROOT)")
    return branch_id


def _resolve_sync_branch_id(header: dict, lines: list[dict]) -> int:
    """Enforce explicit, consistent branch_id between sync header and all lines."""
    header_branch_id = _parse_positive_branch_id(header.get("branch_id"))
    for line in lines:
        line_branch_id = _parse_positive_branch_id(line.get("branch_id"))
        if line_branch_id != header_branch_id:
            raise ValueError(
                f"branch_id baris ({line_branch_id}) tidak konsisten dengan header ({header_branch_id})"
            )
    return header_branch_id


def _normalize_sync_lines(lines: list[dict]) -> list[dict]:
    """Normalize debit/kredit sen integers and enforce PSAK zero-sum invariant."""
    normalized = []
    for l in lines:
        raw_d = l.get("debit", 0)
        raw_k = l.get("kredit", 0)
        if raw_d is None or raw_k is None or isinstance(raw_d, bool) or isinstance(raw_k, bool):
            raise ValueError("TOLAK: Payload terkorupsi (nilai debit/kredit bukan integer positif)")
        debit_sen = int(raw_d)
        kredit_sen = int(raw_k)
        if debit_sen < 0 or kredit_sen < 0:
            raise ValueError("TOLAK: Payload terkorupsi (nilai debit/kredit tidak boleh negatif)")
        normalized.append({**l, "debit_sen": debit_sen, "kredit_sen": kredit_sen})

    total_debit = sum(l["debit_sen"] for l in normalized)
    total_kredit = sum(l["kredit_sen"] for l in normalized)
    if total_debit != total_kredit:
        raise ValueError(
            f"TOLAK (PSAK 1): Jurnal asimetris! Debit {from_sen(total_debit)} vs Kredit {from_sen(total_kredit)}"
        )
    return normalized


@router.post("/import-sync")
async def import_sync(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """
    Import data jurnal JSON dari delegasi.
    ID re-mapping untuk header dan lines, mengamankan Audit Trail dengan prefix asli.
    """
    if not file.filename.endswith('.json'):
        raise HTTPException(400, "File harus berekstensi .json")
        
    content = await file.read()
    try:
        data = json.loads(content.decode('utf-8'))
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"JSON tidak valid: {e}")
        
    headers = data.get("headers", [])
    lines = data.get("lines", [])
    
    if not headers:
        return {"imported": 0, "skipped": 0, "errors": ["Data headers kosong"]}
        
    results = {"imported": 0, "skipped": 0, "errors": []}
    
    with db() as c:
        c.begin_write()
        now = get_current_time_str()
        lines_by_header = {}
        for l in lines:
            h_key = l.get("header_kode") or l.get("header_id")
            if h_key is not None:
                lines_by_header.setdefault(h_key, []).append(l)

        for h in headers:
            no_dokumen = h.get("kode") or h.get("no_dokumen")
            if not no_dokumen:
                continue

            # Ambil lines terkait dalam O(1) per header
            lookup_key = h.get("kode") or h.get("id") or no_dokumen
            h_lines = lines_by_header.get(lookup_key, [])
            if not h_lines:
                results["skipped"] += 1
                results["errors"].append(f"Dokumen {no_dokumen} tidak memiliki lines")
                continue

            try:
                import_date = h.get("tanggal")
                if import_date:
                    c.lock_transaction_key(f"accounting-period:{str(import_date)[:7]}")
                if is_period_locked(c, import_date):
                    results["skipped"] += 1
                    continue
                invalid_coa = validate_coa(c, [l.get("coa_kode") for l in h_lines])
                if invalid_coa:
                    results["skipped"] += 1
                    results["errors"].append({"doc": no_dokumen, "invalid_coa": invalid_coa})
                    continue

                # --- ERP GUARD: ZERO-SUM (PSAK 1) & BRANCH-IDENTITY VALIDATION ---
                # Replikator sinkronisasi (Raw SQL) mem-bypass journal_service agar
                # timestamp/identitas cabang asal tetap terjaga; validasi sen integer,
                # keseimbangan debit==kredit, dan branch_id eksplisit ditegakkan di sini.
                normalized_lines = _normalize_sync_lines(h_lines)
                sync_branch_id = _resolve_sync_branch_id(h, normalized_lines)
            except (ValueError, TypeError) as e:
                results["skipped"] += 1
                results["errors"].append({"doc": no_dokumen, "error": str(e)})
                continue
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                results["skipped"] += 1
                results["errors"].append(f"Dokumen {no_dokumen} error: {str(e)}")
                continue

            source_type = str(h.get("source_type") or "OFFLINE_SYNC").strip() or "OFFLINE_SYNC"
            raw_source_kode = h.get("source_kode")
            source_kode = "" if raw_source_kode is None else str(raw_source_kode).strip()
            raw_ext_ref = h.get("no_ref_eksternal")
            no_ref_eksternal = (
                str(raw_ext_ref).strip()
                if raw_ext_ref not in (None, "")
                else str(no_dokumen)
            )

            c.execute("SAVEPOINT sp_import_sync_doc")
            try:
                # Insert header tanpa menyertakan ID (Auto Increment/Re-mapping)
                try:
                    c.execute("""
                        INSERT INTO journal_header
                        (kode, tanggal, modul, keterangan, is_void, void_at, void_by, void_reason, approved_by, branch_id, source_type, source_kode, created_at, created_by, updated_at, updated_by, no_ref_eksternal, reversal_of_kode)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        no_dokumen, h.get("tanggal"), h.get("modul"), h.get("keterangan", ""),
                        h.get("is_void", 0), h.get("void_at", ""), h.get("void_by", ""),
                        h.get("void_reason", ""), h.get("approved_by", ""), sync_branch_id,
                        source_type, source_kode,
                        now, "system-sync", now, "system-sync",
                        no_ref_eksternal, h.get("reversal_of_kode")
                    ))
                except c.integrity_error():
                    c.execute("ROLLBACK TO SAVEPOINT sp_import_sync_doc")
                    c.execute("RELEASE SAVEPOINT sp_import_sync_doc")
                    results["skipped"] += 1
                    continue
                
                # Insert lines menggunakan nilai integer sen yang sudah dinormalisasi
                for index, l in enumerate(normalized_lines, start=1):
                    c.execute("""
                        INSERT INTO journal_lines
                        (header_kode, id, coa_kode, debit, kredit, keterangan, cost_center, customer_kode, vendor_kode, employee_kode, worker_kode, created_at, created_by, updated_at, updated_by, branch_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        no_dokumen, index, l.get("coa_kode"), l["debit_sen"], l["kredit_sen"],
                        l.get("keterangan", ""), l.get("cost_center"), l.get("customer_kode"),
                        l.get("vendor_kode"), l.get("employee_kode"), l.get("worker_kode"),
                        now, "system-sync", now, "system-sync", sync_branch_id
                    ))
                
                c.execute("RELEASE SAVEPOINT sp_import_sync_doc")
                results["imported"] += 1
            except Exception as e:
                c.execute("ROLLBACK TO SAVEPOINT sp_import_sync_doc")
                c.execute("RELEASE SAVEPOINT sp_import_sync_doc")
                _log.error("Unhandled exception", exc_info=True)
                results["skipped"] += 1
                results["errors"].append(f"Dokumen {no_dokumen} error: {str(e)}")
                
    return results
