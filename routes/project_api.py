from core.time_helper import get_current_time_str, get_current_date_str
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# [AI CONTEXT] ACTIVE DATABASE TABLES: cost_centers, customers, journal_lines, purchase_invoices, sales_invoices, branches
# =======================================================================
import logging
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Query
from pydantic import BaseModel
from datetime import datetime
from core.db_adapter import db, rows, row
from core.models import CCBody
from core.numbering import generate_kode, validate_kode_format
from core.money import to_sen, from_sen
from core.utils import _scalar, check_openpyxl, normalize_limit_offset
from core.utils.excel_helper import sh, sd, aw, buf_response, info_sheet
import openpyxl
import io

from core.auth import get_current_user
from core.settings import get_current_branch_id, get_head_branch_id, assert_head_branch, assert_leaf_coa
from core.audit_service import write_audit

_log = logging.getLogger(__name__)


router = APIRouter(prefix="/api", tags=["project"])

class CCStatusBody(BaseModel):
    status: str  # Standardized to 'Aktif' / 'Non-Aktif'

# ── Cost Centers ──────────────────────────────────────────────────────────────

@router.get("/cost-centers")
def get_cc(limit: int = Query(500, ge=1, le=2000), offset: int = Query(0, ge=0)):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        ccs = rows(c.execute("SELECT * FROM cost_centers WHERE is_active=1 ORDER BY kode LIMIT ? OFFSET ?", (limit, offset)).fetchall())
        for cc in ccs:
            if 'nilai_kontrak' in cc:
                cc['nilai_kontrak'] = float(from_sen(cc['nilai_kontrak']))
        return ccs

@router.post("/cost-centers")
def post_cc(b: CCBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Proyek hanya dapat ditambahkan di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Proyek")
        if b.kode:
            if not validate_kode_format(c, 'cost_center', b.kode):
                raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan penomoran proyek.")
            kode = b.kode
        else:
            kode = generate_kode(c, 'cost_center', b.nama)
        clean_customer = b.customer_kode.strip() if b.customer_kode and b.customer_kode.strip() else None
        clean_anchor_1 = b.anchor_1.strip() if b.anchor_1 and b.anchor_1.strip() else None
        if clean_anchor_1:
            assert_leaf_coa(c, clean_anchor_1, "Akun Pendapatan Proyek")
            cat_row = c.execute("""
                SELECT cat.report_type, cat.normal_balance
                FROM coa c
                JOIN coa_categories cat ON cat.id = c.category_id
                WHERE c.kode = ?
            """, (clean_anchor_1,)).fetchone()
            if not cat_row or cat_row["report_type"] != "PL" or cat_row["normal_balance"] != "K":
                raise HTTPException(400, f"Akun Pendapatan Proyek '{clean_anchor_1}' harus merupakan akun Pendapatan (Laba Rugi Kredit).")
        try:
            c.execute(
                "INSERT INTO cost_centers"
                "(kode,nama,keterangan,status,tgl_mulai,tgl_selesai,"
                "nilai_kontrak,tipe,customer_kode,lokasi,no_ref_eksternal,anchor_1, "
                "created_at, created_by, updated_at, updated_by, branch_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (kode, b.nama, b.keterangan, b.status, b.tgl_mulai, b.tgl_selesai,
                 to_sen(b.nilai_kontrak), b.tipe, clean_customer, b.lokasi, b.no_ref_eksternal, clean_anchor_1,
                 now, "system", now, "system", current_branch)
            )
        except c.integrity_error():
            raise HTTPException(400, f"Kode '{kode}' sudah ada.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(500, f"Terjadi kesalahan database: {e}")
    return {"ok": True, "kode": kode}


def assert_cost_center_safe_to_deactivate(c, cc_kode: str):
    """
    Memastikan cost center / proyek aman untuk dinonaktifkan atau dihapus.
    Mencegah deadlock operasional di mana dokumen komitmen terbuka (PO, Petty Cash, Invoice)
    tersandera akibat proyek berstatus 'Non-Aktif' (PSAK & Operational Guard).
    """
    # 1. Cek Purchase Orders terbuka (DRAFT, OPEN, OUTSTANDING, PARTIAL)
    n_po = _scalar(
        c,
        """
        SELECT COUNT(DISTINCT po.kode)
        FROM purchase_orders po
        LEFT JOIN purchase_order_lines pol ON pol.header_kode = po.kode
        WHERE (po.cost_center = ? OR pol.cost_center = ?)
          AND UPPER(po.status) IN ('DRAFT', 'OPEN', 'OUTSTANDING', 'PARTIAL')
        """,
        (cc_kode, cc_kode)
    )
    if n_po > 0:
        raise HTTPException(
            400,
            f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_po} Purchase Order aktif/terbuka. "
            "Selesaikan, batalkan, atau tutup PO terkait terlebih dahulu."
        )

    # 2. Cek Petty Cash aktif / belum dipertanggungjawabkan
    n_pc = _scalar(
        c,
        """
        SELECT COUNT(DISTINCT pc.index_id)
        FROM petty_cash pc
        WHERE pc.cost_center = ?
          AND UPPER(pc.status) IN ('PENDING', 'OUTSTANDING', 'PARTIAL')
        """,
        (cc_kode,)
    )
    if n_pc > 0:
        raise HTTPException(
            400,
            f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_pc} transaksi Kas Kecil yang belum selesai."
        )

    # 3. Cek Purchase Invoices yang belum lunas (DRAFT, OUTSTANDING, PARTIAL)
    n_pi_open = _scalar(
        c,
        """
        SELECT COUNT(*)
        FROM purchase_invoices
        WHERE cost_center = ?
          AND UPPER(status) IN ('DRAFT', 'OUTSTANDING', 'PARTIAL')
        """,
        (cc_kode,)
    )
    if n_pi_open > 0:
        raise HTTPException(
            400,
            f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_pi_open} Faktur Pembelian belum lunas."
        )

    # 4. Cek Sales Invoices yang belum lunas (DRAFT, OUTSTANDING, PARTIAL)
    n_si_open = _scalar(
        c,
        """
        SELECT COUNT(*)
        FROM sales_invoices
        WHERE cost_center = ?
          AND UPPER(status) IN ('DRAFT', 'OUTSTANDING', 'PARTIAL')
        """,
        (cc_kode,)
    )
    if n_si_open > 0:
        raise HTTPException(
            400,
            f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_si_open} Faktur Penjualan belum lunas."
        )

    # 5. [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
    # Cek Kwitansi Termin Proyek yang masih DRAFT / memiliki sisa piutang / retensi belum dicairkan.
    from routes.contractor_billing_api import _KWITANSI_RECEIVABLE_TYPES, _get_kwitansi_paid_map

    n_kwt_draft = _scalar(
        c,
        "SELECT COUNT(*) FROM kwitansi WHERE cost_center = ? AND COALESCE(is_active, 1) = 1 AND UPPER(status) = 'DRAFT'",
        (cc_kode,),
    )
    if n_kwt_draft > 0:
        raise HTTPException(
            400,
            f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_kwt_draft} Kwitansi Proyek berstatus DRAFT.",
        )

    kwt_posted_rows = rows(
        c.execute(
            f"""
            SELECT kode, branch_id, nominal_tagihan_sen
            FROM kwitansi
            WHERE cost_center = ?
              AND COALESCE(is_active, 1) = 1
              AND UPPER(status) = 'POSTED'
              AND tipe IN ({','.join('?' for _ in _KWITANSI_RECEIVABLE_TYPES)})
            """,
            (cc_kode, *_KWITANSI_RECEIVABLE_TYPES),
        ).fetchall()
    )
    if kwt_posted_rows:
        paid_by_branch: dict = {}
        kwt_unpaid_cnt = 0
        for kr in kwt_posted_rows:
            bid = int(kr.get("branch_id") or 0)
            if bid not in paid_by_branch:
                branch_kodes = [x["kode"] for x in kwt_posted_rows if int(x.get("branch_id") or 0) == bid]
                paid_by_branch[bid] = _get_kwitansi_paid_map(c, bid, branch_kodes)
            paid_sen = int(paid_by_branch[bid].get(kr["kode"], 0))
            if int(kr.get("nominal_tagihan_sen") or 0) - paid_sen > 0:
                kwt_unpaid_cnt += 1
        if kwt_unpaid_cnt > 0:
            raise HTTPException(
                400,
                f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {kwt_unpaid_cnt} Kwitansi Proyek belum lunas.",
            )

    n_kwt_ret = _scalar(
        c,
        """
        SELECT COUNT(*)
        FROM kwitansi
        WHERE cost_center = ?
          AND COALESCE(is_active, 1) = 1
          AND UPPER(status) = 'POSTED'
          AND retensi_potongan_sen > 0
          AND COALESCE(is_retensi_claimed, 0) = 0
        """,
        (cc_kode,),
    )
    if n_kwt_ret > 0:
        raise HTTPException(
            400,
            f"Proyek '{cc_kode}' tidak dapat dinonaktifkan/dihapus karena masih memiliki {n_kwt_ret} Kwitansi Proyek dengan saldo retensi belum dicairkan.",
        )


@router.put("/cost-centers/{kode}")
def put_cc(kode: str, b: CCBody, user: dict = Depends(get_current_user)):
    with db() as c:
        now = get_current_time_str()
        current_branch = assert_head_branch(c, "Proyek")

        old_data = row(c.execute("SELECT * FROM cost_centers WHERE kode=?", (kode.upper(),)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Proyek '{kode}' tidak ditemukan")

        status_str = 'Aktif' if b.status in ('Aktif', True, 'TRUE', 1, '1') else 'Non-Aktif'
        is_active_val = 1 if status_str == 'Aktif' else 0

        # Mencegah deadlock operasional jika proyek dinonaktifkan sementara masih ada komitmen terbuka
        if ((old_data.get('status') or '').strip().lower() == 'aktif' or int(old_data.get('is_active') or 0) == 1) and status_str == 'Non-Aktif':
            assert_cost_center_safe_to_deactivate(c, kode.upper())

        new_nilai_kontrak_sen = to_sen(b.nilai_kontrak)
        posted_kwt_row = c.execute(
            """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) AS total_posted_bruto_sen
               FROM kwitansi
               WHERE cost_center = ?
                 AND COALESCE(is_active, 1) = 1
                 AND UPPER(status) = 'POSTED'
                 AND tipe IN ('TERMIN', 'LANGSUNG')""",
            (kode.upper(),),
        ).fetchone()
        total_posted_bruto_sen = int(posted_kwt_row["total_posted_bruto_sen"] if posted_kwt_row else 0)
        if new_nilai_kontrak_sen < total_posted_bruto_sen:
            raise HTTPException(
                400,
                f"Nilai kontrak baru ({from_sen(new_nilai_kontrak_sen):,.2f}) tidak boleh lebih kecil dari total prestasi bruto "
                f"kwitansi yang sudah POSTED ({from_sen(total_posted_bruto_sen):,.2f}). "
                "Lakukan pembatalan (VOID) atau koreksi resmi pada kwitansi terkait terlebih dahulu.",
            )
        ret_claimed_cnt = _scalar(
            c,
            """SELECT COUNT(*)
               FROM kwitansi
               WHERE cost_center = ?
                 AND COALESCE(is_active, 1) = 1
                 AND UPPER(status) = 'POSTED'
                 AND (tipe = 'RETENSI' OR COALESCE(is_retensi_claimed, 0) = 1)""",
            (kode.upper(),),
        )
        if ret_claimed_cnt > 0 and new_nilai_kontrak_sen <= 0:
            raise HTTPException(
                400,
                f"Nilai kontrak proyek '{kode.upper()}' tidak boleh dinolkan karena sudah terdapat klaim retensi berstatus POSTED.",
            )

        clean_customer = b.customer_kode.strip() if b.customer_kode and b.customer_kode.strip() else None
        clean_anchor_1 = b.anchor_1.strip() if b.anchor_1 and b.anchor_1.strip() else None
        if clean_anchor_1:
            assert_leaf_coa(c, clean_anchor_1, "Akun Pendapatan Proyek")
            cat_row = c.execute("""
                SELECT cat.report_type, cat.normal_balance
                FROM coa c
                JOIN coa_categories cat ON cat.id = c.category_id
                WHERE c.kode = ?
            """, (clean_anchor_1,)).fetchone()
            if not cat_row or cat_row["report_type"] != "PL" or cat_row["normal_balance"] != "K":
                raise HTTPException(400, f"Akun Pendapatan Proyek '{clean_anchor_1}' harus merupakan akun Pendapatan (Laba Rugi Kredit).")
        c.execute(
            "UPDATE cost_centers SET nama=?,keterangan=?,status=?,is_active=?,tgl_mulai=?,tgl_selesai=?,"
            "nilai_kontrak=?,tipe=?,customer_kode=?,lokasi=?,no_ref_eksternal=?,anchor_1=?,updated_at=? WHERE kode=?",
            (b.nama, b.keterangan, status_str, is_active_val, b.tgl_mulai, b.tgl_selesai,
             to_sen(b.nilai_kontrak), b.tipe, clean_customer, b.lokasi, b.no_ref_eksternal, clean_anchor_1, now, kode.upper())
        )
        new_data = row(c.execute("SELECT * FROM cost_centers WHERE kode=?", (kode.upper(),)).fetchone())
        write_audit(c, 'cost_centers', kode.upper(), 'UPDATE', old_data, new_data, user.get('username', 'system'))
    return {"ok": True}

@router.put("/cost-centers/{kode}/status")
def set_cc_status(kode: str, body: CCStatusBody, user: dict = Depends(get_current_user)):
    with db() as c:
        current_branch = assert_head_branch(c, "Status proyek")

        old_data = row(c.execute("SELECT * FROM cost_centers WHERE kode=?", (kode.upper(),)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Proyek '{kode}' tidak ditemukan")

        status_str = 'Aktif' if body.status in ('Aktif', True, 'TRUE', 1, '1') else 'Non-Aktif'
        is_active_val = 1 if status_str == 'Aktif' else 0

        # Mencegah deadlock operasional jika status diubah ke Non-Aktif
        if ((old_data.get('status') or '').strip().lower() == 'aktif' or int(old_data.get('is_active') or 0) == 1) and status_str == 'Non-Aktif':
            assert_cost_center_safe_to_deactivate(c, kode.upper())

        c.execute("UPDATE cost_centers SET status=?, is_active=? WHERE kode=?", (status_str, is_active_val, kode.upper()))
        new_data = row(c.execute("SELECT * FROM cost_centers WHERE kode=?", (kode.upper(),)).fetchone())
        write_audit(c, 'cost_centers', kode.upper(), 'UPDATE', old_data, new_data, user.get('username', 'system'))
    return {"ok": True}

@router.delete("/cost-centers/{kode}")
def del_cc(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        current_branch = assert_head_branch(c, "Proyek")

        kode_upper = kode.upper()
        old_data = row(c.execute("SELECT * FROM cost_centers WHERE kode=?", (kode_upper,)).fetchone())
        if not old_data:
            raise HTTPException(404, f"Proyek '{kode}' tidak ditemukan")

        # Cek komitmen aktif terlebih dahulu
        assert_cost_center_safe_to_deactivate(c, kode_upper)

        # Integritas Data: Cek penggunaan sebelum hapus
        n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.cost_center=? AND jh.is_void=0", (kode_upper,))
        n_pi = _scalar(c, "SELECT COUNT(*) FROM purchase_invoices WHERE cost_center=?", (kode_upper,))
        n_si = _scalar(c, "SELECT COUNT(*) FROM sales_invoices WHERE cost_center=?", (kode_upper,))
        n_kwt = _scalar(c, "SELECT COUNT(*) FROM kwitansi WHERE cost_center=? AND COALESCE(is_active,1)=1 AND status <> 'VOID'", (kode_upper,))
        n_po_all = _scalar(c, "SELECT COUNT(DISTINCT po.kode) FROM purchase_orders po LEFT JOIN purchase_order_lines pol ON pol.header_kode=po.kode WHERE (po.cost_center=? OR pol.cost_center=?)", (kode_upper, kode_upper))
        
        usage = n_jnl + n_pi + n_si + n_kwt + n_po_all
        if usage > 0:
            raise HTTPException(400, f"Proyek '{kode}' tidak bisa dihapus karena sudah digunakan di {usage} transaksi.")
            
        c.execute("UPDATE cost_centers SET status='Non-Aktif', is_active=0 WHERE kode=?", (kode_upper,))
        new_data = row(c.execute("SELECT * FROM cost_centers WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'cost_centers', kode_upper, 'UPDATE', old_data, new_data, user.get('username', 'system'))
    return {"ok": True}

# ── EXCEL TEMPLATES ───────────────────────────────────────────────────────────

@router.get("/template")
def template_cc():
    check_openpyxl()
    with db() as c:
        customers = rows(c.execute("SELECT kode,nama FROM customers WHERE is_active=1 ORDER BY kode").fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Cost Center"
    sh(ws, 1, ["kode*","nama*","status (Aktif/Non-Aktif)","tipe (JASA/BAHAN/KEDUANYA)",
               "nilai_kontrak","customer_kode","lokasi","tgl_mulai (YYYY-MM-DD)","tgl_selesai (YYYY-MM-DD)","keterangan"])
    contoh = [
        ["PRY-001","Proyek Renovasi Gedung A","Aktif","JASA","500000000","CST-001","Jakarta","2024-01-01","2024-06-30","Renovasi interior"],
        ["PRY-002","Proyek Supply Material","Aktif","BAHAN","","","Bekasi","2024-03-01","",""],
        ["KANTOR","Operasional Kantor","Aktif","","","","","","","Overhead & biaya kantor"],
    ]
    for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
    ws.freeze_panes = "A2"; aw(ws)
    if customers:
        ws2 = wb.create_sheet("Referensi Customer")
        sh(ws2, 1, ["Kode","Nama"])
        for i, cu in enumerate(customers, 2): sd(ws2, i, [cu["kode"],cu["nama"]], alt=(i%2==0))
        aw(ws2)
    info_sheet(wb, ["PETUNJUK IMPORT COST CENTER / PROYEK","","* Kolom bertanda * wajib diisi",
        "• kode: unik (contoh: PRY-001, KANTOR)",
        "• status: tulis 'Aktif' atau 'Non-Aktif'",
        "• nilai_kontrak: angka tanpa titik/koma, kosong = 0",
        "• customer_kode: harus sesuai kode customer yang ada (opsional)",
        "• Kode yang sudah ada akan dilewati","• Hapus baris contoh sebelum import"])
    return buf_response(wb, "template_cost_center.xlsx")

# ── EXCEL IMPORT ──────────────────────────────────────────────────────────────

@router.post("/import")
async def import_cc(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    check_openpyxl()
    
    # Proteksi OOM (Max 5MB)
    MAX_FILE_SIZE = 5 * 1024 * 1024
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "Ukuran file terlalu besar (Maksimal 5MB).")
        
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")
    result = {"imported": 0, "skipped": 0, "errors": []}
    now = get_current_time_str()
    
    def sv(v, default=""): return str(v).strip() if v is not None else default
    def parse_date(v):
        if not v: return ""
        if isinstance(v, datetime): return v.strftime("%Y-%m-%d")
        return sv(v)
    def fv(v, default=0):
        try:
            import decimal
            return int(decimal.Decimal(str(v or 0)))
        except (decimal.InvalidOperation, ValueError, TypeError) as exc:
            _log.warning("Nilai angka invalid pada import proyek (%r): %s", v, exc)
            return default
        
    actor = (user or {}).get("username", "system")
    with db() as c:
        current_branch = assert_head_branch(c, "Proyek")
        cust_set = {r['kode'] for r in c.execute("SELECT kode FROM customers").fetchall()}
        for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not r or not r[1]: continue
            kode = sv(r[0]); nama = sv(r[1])
            if not nama: result["skipped"] += 1; continue
            
            final_kode = kode if kode else generate_kode(c, 'cost_center', nama)
            
            cust_kode_raw = sv(r[5] if len(r) > 5 else "")
            cust_kode = None if cust_kode_raw == "" else cust_kode_raw
            if cust_kode and cust_kode not in cust_set:
                result["skipped"] += 1
                result["errors"].append(f"Baris {i}: customer_kode '{cust_kode}' tidak ditemukan"); continue
            try:
                # v19 Audit Trail
                status_raw = sv(r[2]).upper()
                status_str = 'Aktif' if status_raw in ('TRUE', 'AKTIF', '1') else 'Non-Aktif'
                nilai_sen = to_sen(fv(r[4]))
                c.execute(
                    "INSERT INTO cost_centers(kode,nama,status,tipe,nilai_kontrak,customer_kode,lokasi,tgl_mulai,tgl_selesai,keterangan, "
                    "created_at, created_by, updated_at, updated_by, branch_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(kode) DO NOTHING",
                    (final_kode, nama,
                     status_str,
                     sv(r[3]),
                     nilai_sen,
                     cust_kode,
                     sv(r[6]),
                     parse_date(r[7]),
                     parse_date(r[8]),
                     sv(r[9]),
                     now, actor, now, actor, current_branch)
                )
                if c.rowcount:
                    write_audit(
                        c,
                        "cost_centers",
                        final_kode,
                        "INSERT",
                        None,
                        {"kode": final_kode, "nama": nama, "status": status_str, "nilai_kontrak": nilai_sen},
                        actor,
                    )
                    result["imported"] += 1
                else:
                    result["skipped"] += 1; result["errors"].append(f"Baris {i}: kode '{final_kode}' sudah ada")
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                result["skipped"] += 1; result["errors"].append(f"Baris {i}: {e}")
    return result

# ── EXCEL EXPORT ──────────────────────────────────────────────────────────────

@router.get("/export")
def export_cc():
    check_openpyxl()
    with db() as c:
        data = rows(c.execute(
            "SELECT cc.kode,cc.nama,cc.status,cc.tipe,cc.nilai_kontrak,"
            "cc.customer_kode,cu.nama as customer_nama,"
            "cc.lokasi,cc.tgl_mulai,cc.tgl_selesai,cc.keterangan "
            "FROM cost_centers cc LEFT JOIN customers cu ON cu.kode=cc.customer_kode ORDER BY cc.kode"
        ).fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Cost Center"
    sh(ws, 1, ["kode*","nama*","status (Aktif/Non-Aktif)","tipe (JASA/BAHAN/KEDUANYA)",
               "nilai_kontrak","customer_kode","lokasi","tgl_mulai (YYYY-MM-DD)","tgl_selesai (YYYY-MM-DD)","keterangan"])
    for i, r in enumerate(data, 2):
        sd(ws, i, [r.get("kode",""), r.get("nama",""), r.get("status",""), r.get("tipe",""),
            (r.get("nilai_kontrak", 0) or 0) / 100, r.get("customer_kode",""), r.get("lokasi",""),
            r.get("tgl_mulai",""), r.get("tgl_selesai",""), r.get("keterangan","")], alt=(i%2==0))
    aw(ws)
    return buf_response(wb, "export_cost_center.xlsx")
