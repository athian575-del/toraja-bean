from core.time_helper import get_current_time_str, get_current_date_str
# admin_routes.py — Admin Tools: Import/Export Master Data
import logging
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Request, Depends
from fastapi.responses import StreamingResponse
from typing import Optional
import io
import openpyxl

from core.db_adapter import db, rows, row
from core.utils import check_openpyxl
from core.utils.excel_helper import sh, sd, aw, info_sheet, buf_response
from core.settings import assert_leaf_coa, get_current_branch_id, get_head_branch_id, assert_head_branch
from core.money import to_sen, from_sen
from core.numbering import get_next_preview
from core.auth import get_current_user, require_module_view, require_any_module_view, require_reserved_role
from core import coa_parser
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

def _require_reserved_role(user: dict) -> None:
    from core.permissions import is_reserved_role
    if not user or not is_reserved_role(user.get("role")):
        raise HTTPException(403, "Akses ditolak: hanya Owner/Superuser.")

class UserCreateBody(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    nama: str = Field(..., min_length=3, max_length=100)
    template_name: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)
    worker_kode: Optional[str] = Field(None, max_length=50)

class UserUpdateBody(BaseModel):
    nama: Optional[str] = Field(None, min_length=3, max_length=100)
    is_active: Optional[int] = Field(None)
    template_name: Optional[str] = Field(None, min_length=2, max_length=50)
    worker_kode: Optional[str] = Field(None, max_length=50)

class ResetPasswordBody(BaseModel):
    temp_password: str = Field(..., min_length=8, max_length=128)

class TemplateCreateBody(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    base_template: str = Field(default="", max_length=50)

class TemplateMatrixBody(BaseModel):
    matrix: Dict[str, Dict[str, int]]

class TemplateRenameBody(BaseModel):
    new_name: str = Field(..., min_length=2, max_length=50)

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.get("/next-number", dependencies=[Depends(require_module_view("admin"))])
def get_next_number(type: str, nama: Optional[str] = ''):
    with db() as c:
        preview = get_next_preview(c, type, nama)
    return {"type": type, "next": preview}

def sv(v, default=""):
    return str(v).strip() if v is not None else default

def fv(v, default=0):
    try:
        import decimal
        return int(decimal.Decimal(str(v or 0)))
    except:
        return default

def _header_key(v):
    return sv(v).lower().replace(" ", "_")

def clean_and_pad(input_val, target_len):
    """
    Logika Poin 4: Normalisasi format otomatis dengan peringatan.
    """
    val = str(input_val or "").strip()
    # Handle numeric excel values (1.0 -> 1)
    if val.endswith(".0"):
        val = val[:-2]
    
    if not val: return None, "EMPTY"
    
    curr_len = len(val)
    
    # Aturan 1: Jika panjang sudah pas
    if curr_len == target_len:
        return val, "OK"
    
    # Aturan 2: Target 2 digit, input 1 digit (Contoh: '1' -> '01')
    if target_len == 2 and curr_len == 1:
        return val.zfill(2), "ADJUSTED_LEADING"
        
    # Aturan 3: Target 3 digit, input 1 digit (Contoh: '1' -> '100')
    if target_len == 3 and curr_len == 1:
        return val.ljust(3, '0'), "ADJUSTED_TRAILING"
        
    # Aturan 4: Jika 1 digit untuk target > 3, atau ketidakcocokan lainnya
    return val, "INVALID_LENGTH"



# ═══════════════════════════════════════════════════════
@router.get("/template-coa", dependencies=[Depends(require_any_module_view("admin", "coa"))])
def template_coa():
    check_openpyxl()
    with db() as c:
        c.execute("SELECT id, kode, nama, report_type, normal_balance FROM coa_categories ORDER BY urutan")
        kategori = rows(c.fetchall())
    
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "KATEGORI"
    sh(ws, 1, ["Kode*", "Nama*", "Normal Balance* (D/K)", "Report Type* (BS/PL)", "Urutan"])
    for i, k in enumerate(kategori, 2):
        sd(ws, i, [k["kode"], k["nama"], k["normal_balance"], k["report_type"], i-1], alt=(i % 2 == 0))
    aw(ws)

    ws2 = wb.create_sheet("COA_MASTER")
    headers = ["kategori_*", "parent_*", "child_*", "nama_*", "category_id", "kode_induk", "is_contra", "keterangan", "normal_balance", "report_type", "anchor_1"]
    sh(ws2, 1, headers)
    
    contoh = [
        ["1", "101", "001", "Kas Besar", 1, "1-101", 0, "", "D", "BS", "ROLE_CASH_PHYSICAL"],
        ["4", "010", "", "Pendapatan Jasa (Induk)", 4, "", 0, "", "K", "PL", "ROLE_HEADER"],
        ["1", "210", "001", "Akumulasi Penyusutan", 1, "1-210", 1, "Akun Kontra", "K", "BS", "ROLE_CONTRA_ASSET"],
    ]
    for i, r in enumerate(contoh, 2): sd(ws2, i, r, alt=(i % 2 == 0))
    ws2.freeze_panes = "A2"; aw(ws2)
    
    info_sheet(wb, [
        "PETUNJUK IMPORT COA (STRUKTUR TAKSONOMI)",
        "",
        "* Kolom bertanda _* atau * wajib diisi",
        "• kategori: angka digit pertama",
        "• parent: digit tengah",
        "• child: digit akhir (kosongkan jika akun Induk)",
        "• is_contra: isi 1 jika akun kontra, 0 jika normal",
        "• anchor_1: peran struktural akun untuk otomasi laporan (opsional tapi disarankan):",
        "   - ROLE_HEADER (Otomatis untuk akun induk)",
        "   - ROLE_CASH_PHYSICAL (Kas fisik/kas kecil likuid)",
        "   - ROLE_BANK_ACCOUNT (Rekening bank)",
        "   - ROLE_ADVANCE_EMPLOYEE / ROLE_ADVANCE_MANDOR (Kasbon / Uang muka operasional)",
        "   - ROLE_RECEIVABLE_TRADE (Piutang usaha)",
        "   - ROLE_INVENTORY (Persediaan)",
        "   - ROLE_FIXED_ASSET / ROLE_ACCUM_DEPR (Aset tetap / Akumulasi penyusutan)",
        "   - ROLE_PAYABLE_TRADE (Hutang usaha)",
        "   - ROLE_EQUITY / ROLE_RETAINED_EARNINGS (Modal / Laba ditahan)",
        "   - ROLE_REVENUE (Pendapatan operasional) / ROLE_COGS (HPP)",
        "• Pastikan mengisi sheet KATEGORI terlebih dahulu jika ada kategori baru.",
    ])
    return buf_response(wb, "template_coa.xlsx")

@router.post("/import-coa")
async def import_coa(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    """
    Import COA dari template 2-sheet:
      Sheet 'KATEGORI'   → upsert coa_categories (Pass 0)
      Sheet 'COA_MASTER' → insert akun (Pass 1: parent, Pass 2: child)
    Data dipercaya valid. Validasi hanya format teknis.
    """
    import openpyxl, io
    from datetime import datetime

    VALID_NB = {"D", "K"}
    VALID_RT = {"BS", "PL"}
    now = get_current_time_str()

    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak bisa dibaca: {e}")

    if "KATEGORI" not in wb.sheetnames:
        raise HTTPException(400, "Sheet 'KATEGORI' tidak ditemukan di file.")
    if "COA_MASTER" not in wb.sheetnames:
        raise HTTPException(400, "Sheet 'COA_MASTER' tidak ditemukan di file.")

    stats = {
        "kategori_upserted": 0,
        "kategori_skipped":  0,
        "kategori_errors":   [],
        "coa_inserted":      0,
        "coa_updated":       0,
        "coa_skipped":       0,
        "coa_errors":        [],
    }

    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Import COA hanya dapat dilakukan di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Import COA")

        # ── PASS 0: Seed coa_categories dari sheet KATEGORI ──────────────────
        ws_kat = wb["KATEGORI"]
        for i, row in enumerate(ws_kat.iter_rows(min_row=2, values_only=True), start=2):
            if not row or row[0] is None:
                continue
            kode = str(row[0]).strip()
            nama = str(row[1]).strip() if row[1] else ""
            nb   = str(row[2]).strip().upper() if row[2] else ""
            rt   = str(row[3]).strip().upper() if row[3] else ""
            try:
                urutan = int(row[4]) if row[4] is not None else 0
            except (ValueError, TypeError):
                urutan = 0

            if not kode or not nama:
                stats["kategori_errors"].append(f"Baris {i}: kode atau nama kosong — dilewati.")
                continue
            if nb not in VALID_NB:
                stats["kategori_errors"].append(
                    f"Baris {i} kode '{kode}': normal_balance '{nb}' tidak valid (D/K) — dilewati.")
                continue
            if rt not in VALID_RT:
                stats["kategori_errors"].append(
                    f"Baris {i} kode '{kode}': report_type '{rt}' tidak valid (BS/PL) — dilewati.")
                continue

            existing = c.execute(
                "SELECT id, normal_balance, report_type FROM coa_categories WHERE kode = ?",
                (kode,)
            ).fetchone()

            if existing:
                ex = existing
                # Jika kategori sudah punya akun COA → blokir perubahan NB dan RT
                has_coa = c.execute(
                    "SELECT COUNT(*) FROM coa WHERE category_id = ?", (ex["id"],)
                ).scalar()
                if has_coa and (ex["normal_balance"] != nb or ex["report_type"] != rt):
                    stats["kategori_errors"].append(
                        f"Kategori '{kode}' sudah punya {has_coa} akun — "
                        f"normal_balance/report_type tidak bisa diubah.")
                    stats["kategori_skipped"] += 1
                    continue
                # Update nama dan urutan (aman), NB/RT hanya jika belum ada akun
                c.execute(
                    "UPDATE coa_categories SET nama=?, normal_balance=?, report_type=?, "
                    "urutan=?, updated_at=? WHERE kode=?",
                    (nama, nb, rt, urutan, now, kode)
                )
            else:
                c.execute(
                    "INSERT INTO coa_categories(kode, nama, normal_balance, report_type, urutan, "
                    "created_at, created_by, branch_id) VALUES(?,?,?,?,?,?,?,?)",
                    (kode, nama, nb, rt, urutan, now, "import", current_branch)
                )
            stats["kategori_upserted"] += 1

        # Build cat_map setelah Pass 0
        cat_map = {
            str(r["kode"]): r["id"]
            for r in c.execute(
                "SELECT id, kode FROM coa_categories"
            ).fetchall()
        }

        # ── PASS 1 & 2: Import COA_MASTER ────────────────────────────────────
        ws_coa = wb["COA_MASTER"]
        
        # Identifikasi indeks kolom anchor_1 dari baris header (row 1)
        header_cells = [str(cell.value).strip().lower() if cell.value is not None else "" for cell in ws_coa[1]]
        anchor_idx = None
        for idx, col_name in enumerate(header_cells):
            if col_name in ("anchor_1", "peran_struktural", "anchor", "peran"):
                anchor_idx = idx
                break
        if anchor_idx is None and len(header_cells) > 10:
            anchor_idx = 10

        coa_data = []
        for i, row in enumerate(ws_coa.iter_rows(min_row=2, values_only=True), start=2):
            if not row or row[0] is None:
                continue
            kat    = str(row[0]).replace(".0", "").strip() if row[0] is not None else ""
            parent = str(row[1]).replace(".0", "").strip() if row[1] is not None else ""
            child  = str(row[2]).replace(".0", "").strip() if row[2] is not None else ""
            nama   = str(row[3]).strip() if row[3] else ""
            cat_id_str = str(row[4]).strip() if row[4] is not None else ""
            is_contra  = int(row[6]) if row[6] is not None else 0
            keterangan = str(row[7]).strip() if row[7] else ""
            nb = str(row[8]).strip().upper() if row[8] else ""
            rt = str(row[9]).strip().upper() if row[9] else ""

            anchor_val = None
            if anchor_idx is not None and len(row) > anchor_idx and row[anchor_idx] is not None:
                av = str(row[anchor_idx]).strip()
                if av:
                    anchor_val = av

            if not kat or not parent or not nama:
                continue

            is_parent = (child == "" or child is None)
            if is_parent and not anchor_val:
                anchor_val = "ROLE_HEADER"

            cat_id = cat_map.get(kat)
            if not cat_id:
                stats["coa_errors"].append(
                    f"Baris {i} akun '{parent}/{child}': "
                    f"kategori '{kat}' tidak ditemukan — dilewati.")
                stats["coa_skipped"] += 1
                continue

            coa_data.append({
                "row": i, "kat": kat, "parent": parent, "child": child,
                "nama": nama, "cat_id": cat_id, "is_contra": is_contra,
                "keterangan": keterangan, "nb": nb, "rt": rt,
                "is_parent": is_parent,
                "anchor_1": anchor_val,
            })

        fmt_row = c.execute(
            "SELECT category_length, parent_length, child_length, is_locked FROM coa_format WHERE id=1"
        ).fetchone()
        is_locked = fmt_row and fmt_row["is_locked"] == 1

        def _infer_format_from_import(items):
            """Turunkan panjang segmen dari data COA yang diunggah."""
            segment_values = {
                "category_length": [item["kat"] for item in items],
                "parent_length": [item["parent"] for item in items],
                "child_length": [item["child"] for item in items if item["child"]],
            }
            inferred = {}
            labels = {
                "category_length": "kategori",
                "parent_length": "induk",
                "child_length": "sub/child",
            }
            for key, values in segment_values.items():
                lengths = {len(value) for value in values}
                if not lengths:
                    raise HTTPException(
                        400,
                        "Format COA tidak dapat dikunci: tidak ada akun child untuk menentukan panjang sub/child."
                    )
                if len(lengths) != 1:
                    listed = ", ".join(str(length) for length in sorted(lengths))
                    raise HTTPException(
                        400,
                        f"Format COA tidak konsisten pada segmen {labels[key]} "
                        f"({listed} digit). Perbaiki file import terlebih dahulu."
                    )
                length = lengths.pop()
                if length < 1 or length > 5:
                    raise HTTPException(
                        400,
                        f"Panjang segmen {labels[key]} harus antara 1 dan 5 digit."
                    )
                inferred[key] = length
            return inferred

        # Format pada impor pertama mengikuti struktur file, bukan nilai contoh/default.
        # Import yang hanya berisi akun induk tidak memberikan informasi cukup
        # untuk menentukan panjang child, sehingga tetap diizinkan tanpa lock.
        has_child_items = any(item["child"] for item in coa_data)
        if is_locked:
            fmt = fmt_row
        elif has_child_items:
            fmt = _infer_format_from_import(coa_data)
        else:
            fmt = fmt_row or {"category_length": 1, "parent_length": 4, "child_length": 2}
        validate_against_import_format = not is_locked and has_child_items

        def _build_kode(cat, par, chd, fmt):
            """Bangun kode akun secara ketat terhadap format terkunci atau format impor."""
            if is_locked or validate_against_import_format:
                if len(str(cat)) != fmt['category_length']:
                    raise ValueError(f"Panjang kategori harus {fmt['category_length']} digit")
                if len(str(par)) != fmt['parent_length']:
                    raise ValueError(f"Panjang induk harus {fmt['parent_length']} digit")
                if chd and len(str(chd)) != fmt['child_length']:
                    raise ValueError(f"Panjang sub-akun harus {fmt['child_length']} digit")
                
                base_kode = f"{cat}{par}"
                return f"{base_kode}{chd}" if chd else base_kode
            # Akun induk saja belum cukup untuk menentukan panjang child.
            # Pertahankan normalisasi awal tanpa mengunci format.
            par_padded = str(par).zfill(fmt["parent_length"])
            base_kode = f"{cat}{par_padded}"
            if chd:
                return f"{base_kode}{str(chd).zfill(fmt['child_length'])}"
            return base_kode

        def _insert_coa(item):
            try:
                kode = _build_kode(item["kat"], item["parent"], item["child"], fmt)
            except ValueError as e:
                stats["coa_errors"].append(
                    f"Baris {item['row']} ditolak: {str(e)} — "
                    f"Kode salah (Kat:'{item['kat']}', Induk:'{item['parent']}', Sub:'{item['child']}').")
                stats["coa_skipped"] += 1
                return

            existing = c.execute(
                "SELECT id, anchor_1 FROM coa WHERE kode=?", (kode,)
            ).fetchone()
            if existing:
                if item.get("anchor_1"):
                    c.execute(
                        "UPDATE coa SET anchor_1 = ?, updated_at = ? WHERE id = ?",
                        (item["anchor_1"], now, existing["id"])
                    )
                    stats["coa_updated"] += 1
                else:
                    stats["coa_skipped"] += 1
                return
            parent_id = None
            if not item["is_parent"]:
                # PERBAIKAN: Bangun ulang kode parent secara utuh (Kategori + Parent) untuk pencarian
                try:
                    parent_kode = _build_kode(item["kat"], item["parent"], "", fmt)
                except ValueError:
                    parent_kode = None
                p = c.execute(
                    "SELECT id FROM coa WHERE kode=?", (parent_kode,)
                ).fetchone() if parent_kode else None
                if not p:
                    stats["coa_errors"].append(
                        f"Baris {item['row']} child '{kode}': "
                        f"parent '{parent_kode}' belum ada di DB — dilewati.")
                    stats["coa_skipped"] += 1
                    return
                parent_id = p["id"]
            c.execute(
                "INSERT INTO coa(kode, nama, category_id, parent_id, "
                "is_contra, is_leaf, is_active, "
                "keterangan, created_at, created_by, branch_id, anchor_1) "
                "VALUES(?,?,?,?,?,?,1,?,?,?,?,?)",
                (kode, item["nama"], item["cat_id"], parent_id,
                 item["is_contra"],
                 1 if not item["is_parent"] else 0,
                 item["keterangan"], now, "import", current_branch, item.get("anchor_1"))
            )
            stats["coa_inserted"] += 1

        # Pass 1: parents dulu
        for item in [x for x in coa_data if x["is_parent"]]:
            _insert_coa(item)

        # Pass 2: children
        for item in [x for x in coa_data if not x["is_parent"]]:
            _insert_coa(item)
            
        # Kunci format jika ada akun yang dimasukkan dan belum terkunci.
        # Gunakan helper parser agar baris coa_format juga dibuat pada database
        # baru, bukan hanya di-UPDATE apabila baris id=1 sudah ada. Nilainya
        # berasal dari struktur file impor.
        if stats["coa_inserted"] > 0 and not is_locked and has_child_items:
            coa_parser._lock_format_with_conn(
                c,
                "0" * fmt["category_length"],
                "0" * fmt["parent_length"],
                "0" * fmt["child_length"],
                locked_by="import_coa",
            )

    return {
        "ok": True,
        "summary": {
            "kategori_upserted": stats["kategori_upserted"],
            "kategori_skipped":  stats["kategori_skipped"],
            "coa_inserted":      stats["coa_inserted"],
            "coa_updated":       stats["coa_updated"],
            "coa_skipped":       stats["coa_skipped"],
        },
        "errors": stats["kategori_errors"] + stats["coa_errors"],
    }

@router.get("/export-coa", dependencies=[Depends(require_any_module_view("admin", "coa"))])
def export_coa():
    check_openpyxl()
    from core import coa_parser
    with db() as c:
        fmt = coa_parser.get_format()
        if not fmt:
            fmt = {"category_length": 1, "parent_length": 4, "child_length": 2}
        c.execute("""
            SELECT id, kode, nama, report_type, normal_balance FROM coa_categories ORDER BY urutan
        """)
        kategori = rows(c.fetchall())
        c.execute("""
            SELECT c.kode, c.nama, c.category_id, c.is_contra, c.keterangan, c.anchor_1, p.kode as parent_kode,
                   cat.normal_balance, cat.report_type
            FROM coa c 
            LEFT JOIN coa p ON c.parent_id = p.id
            LEFT JOIN coa_categories cat ON c.category_id = cat.id
            ORDER BY c.kode
        """)
        data = rows(c.fetchall())
    
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "KATEGORI"
    sh(ws, 1, ["Kode*", "Nama*", "Normal Balance* (D/K)", "Report Type* (BS/PL)", "Urutan"])
    for i, k in enumerate(kategori, 2):
        sd(ws, i, [k["kode"], k["nama"], k["normal_balance"], k["report_type"], i-1], alt=(i % 2 == 0))
    aw(ws)

    ws2 = wb.create_sheet("COA_MASTER")
    headers = ["kategori_*", "parent_*", "child_*", "nama_*", "category_id", "kode_induk", "is_contra", "keterangan", "normal_balance", "report_type", "anchor_1"]
    sh(ws2, 1, headers)
    
    c_len = fmt["category_length"]
    p_len = fmt["parent_length"]
    
    for i, r in enumerate(data, 2):
        k = str(r["kode"])
        
        # Format kode induk pakai hyphen (misal: 1-1000)
        parent_kode_fmt = ""
        if r["parent_kode"]:
            pk = str(r["parent_kode"])
            parent_kode_fmt = f"{pk[:c_len]}-{pk[c_len:c_len+p_len]}"
            
        sd(ws2, i, [
            str(k[:c_len]), 
            str(k[c_len:c_len+p_len]), 
            str(k[c_len+p_len:]) if k[c_len+p_len:] else "",
            str(r["nama"]), 
            str(r["category_id"]), 
            parent_kode_fmt,
            int(r["is_contra"]) if r["is_contra"] is not None else 0, 
            str(r["keterangan"] or ""),
            str(r["normal_balance"] or ""),
            str(r["report_type"] or ""),
            str(r["anchor_1"] or "")
        ], alt=(i % 2 == 0))
        
    ws2.freeze_panes = "A2"; aw(ws2)
    from datetime import datetime
    date_prefix = datetime.now().strftime("%Y%m%d")
    return buf_response(wb, f"{date_prefix}_COA_master_import_ready.xlsx")


@router.get("/export-coa-backup", dependencies=[Depends(require_any_module_view("admin", "coa"))])
def export_coa_backup(end_date: Optional[str] = None):
    check_openpyxl()
    from core import coa_parser
    from core.money import from_sen
    with db() as c:
        branch_id = get_current_branch_id(c)
        head_branch_id = get_head_branch_id(c)
        fmt = coa_parser.get_format()
        if not fmt:
            fmt = {"category_length": 1, "parent_length": 4, "child_length": 2}
        c.execute("""
            SELECT id, kode, nama, report_type, normal_balance, urutan, is_active, branch_id 
            FROM coa_categories 
            ORDER BY urutan
        """)
        kategori = rows(c.fetchall())

        # Saldo per akun dari journal_lines yang aktif (terisolasi cabang aktif + opsional cut-off end_date)
        bal_sql = """
            SELECT 
                jl.coa_kode,
                COUNT(jl.id) AS tx_count,
                COALESCE(SUM(jl.debit), 0) AS total_debit,
                COALESCE(SUM(jl.kredit), 0) AS total_kredit
            FROM journal_lines jl
            JOIN journal_header jh ON jh.kode = jl.header_kode
            WHERE jh.is_void = 0
              AND jl.branch_id = ?
              AND jh.branch_id = ?
        """
        bal_params: list = [branch_id, branch_id]
        if end_date:
            bal_sql += " AND jh.tanggal <= ?"
            bal_params.append(end_date)
        bal_sql += " GROUP BY jl.coa_kode"
        c.execute(bal_sql, tuple(bal_params))
        balance_map = {
            r["coa_kode"]: {
                "tx_count": r["tx_count"],
                "total_debit": r["total_debit"],
                "total_kredit": r["total_kredit"],
            }
            for r in rows(c.fetchall())
        }

        c.execute("""
            SELECT c.id, c.kode, c.nama, c.category_id, c.parent_id, c.is_leaf, c.is_contra, c.is_active,
                   c.keterangan, c.anchor_1, c.branch_id, c.created_at, c.created_by, c.updated_at,
                   p.kode as parent_kode,
                   cat.kode as category_kode, cat.nama as category_nama,
                   cat.normal_balance, cat.report_type
            FROM coa c 
            LEFT JOIN coa p ON c.parent_id = p.id
            LEFT JOIN coa_categories cat ON c.category_id = cat.id
            ORDER BY c.kode
        """)
        data = rows(c.fetchall())

        # Konfigurasi aktif tabel settings
        c.execute("SELECT key, value FROM settings")
        settings_dict = {r["key"]: r["value"] for r in rows(c.fetchall())}

        # Master Bank Accounts (HQ master)
        c.execute(
            "SELECT kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active FROM bank_accounts WHERE branch_id = ? ORDER BY kode",
            (head_branch_id,),
        )
        bank_accounts_data = rows(c.fetchall())

        # Master Inventory Categories
        c.execute("SELECT kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active FROM inv_categories ORDER BY kode")
        inv_categories_data = rows(c.fetchall())

        # Master Asset Categories
        c.execute("SELECT id, nama, coa_kode, coa_akumulasi, coa_beban, metode, is_active FROM asset_categories ORDER BY id")
        asset_categories_data = rows(c.fetchall())

        # Master Payment Methods
        c.execute("SELECT kode, label, default_coa_kode, akun_debet_default, akun_kredit_default, is_non_cash, is_active FROM payment_methods ORDER BY kode")
        payment_methods_data = rows(c.fetchall())

    wb = openpyxl.Workbook()
    # ── Sheet 1: KATEGORI ───────────────────────────────────────────────
    ws1 = wb.active; ws1.title = "KATEGORI"
    sh(ws1, 1, ["Kode*", "Nama*", "Normal Balance* (D/K)", "Report Type* (BS/PL)", "Urutan", "Status", "Branch ID", "Jumlah Akun", "Total Saldo (Rp)"])
    
    cat_stats = {str(k["kode"]): {"count": 0, "saldo_sen": 0} for k in kategori}
    total_debit_all = 0
    total_kredit_all = 0
    taxonomy_stats = {}

    c_len = fmt["category_length"]
    p_len = fmt["parent_length"]

    for r in data:
        k_code = str(r["kode"])
        cat_k = str(r["category_kode"])
        bal = balance_map.get(k_code, {"tx_count": 0, "total_debit": 0, "total_kredit": 0})
        deb = bal["total_debit"]
        kre = bal["total_kredit"]
        total_debit_all += deb
        total_kredit_all += kre
        
        nb = r["normal_balance"] or "D"
        saldo_sen = (deb - kre) if nb == "D" else (kre - deb)
        
        if cat_k in cat_stats:
            cat_stats[cat_k]["count"] += 1
            cat_stats[cat_k]["saldo_sen"] += saldo_sen
            
        role = r["anchor_1"] or "UNASSIGNED"
        if role not in taxonomy_stats:
            taxonomy_stats[role] = {"count": 0, "saldo_sen": 0}
        taxonomy_stats[role]["count"] += 1
        taxonomy_stats[role]["saldo_sen"] += saldo_sen

    for i, k in enumerate(kategori, 2):
        st = cat_stats.get(str(k["kode"]), {"count": 0, "saldo_sen": 0})
        sd(ws1, i, [
            k["kode"], k["nama"], k["normal_balance"], k["report_type"], k["urutan"],
            "AKTIF" if k["is_active"] else "NON-AKTIF",
            k["branch_id"],
            st["count"],
            float(from_sen(st["saldo_sen"]))
        ], alt=(i % 2 == 0))
    ws1.freeze_panes = "A2"; aw(ws1)

    # ── Sheet 2: COA_MASTER_LENGKAP ─────────────────────────────────────
    ws2 = wb.create_sheet("COA_MASTER_LENGKAP")
    headers2 = [
        "kategori_*", "parent_*", "child_*", "nama_*", "category_id", "kode_induk",
        "is_contra", "keterangan", "normal_balance", "report_type", "anchor_1",
        "Total Debet (Rp)", "Total Kredit (Rp)", "Saldo Akhir (Rp)", "Posisi Saldo",
        "Saldo (Sen)", "Jumlah Transaksi (Tx)", "ID Akun", "Is Leaf", "Is Active",
        "Branch ID", "Created At", "Created By", "Updated At"
    ]
    sh(ws2, 1, headers2)

    for i, r in enumerate(data, 2):
        k = str(r["kode"])
        parent_kode_fmt = ""
        if r["parent_kode"]:
            pk = str(r["parent_kode"])
            parent_kode_fmt = f"{pk[:c_len]}-{pk[c_len:c_len+p_len]}"
        
        bal = balance_map.get(k, {"tx_count": 0, "total_debit": 0, "total_kredit": 0})
        deb = bal["total_debit"]
        kre = bal["total_kredit"]
        nb = r["normal_balance"] or "D"
        saldo_sen = (deb - kre) if nb == "D" else (kre - deb)
        posisi = nb if saldo_sen >= 0 else ("K" if nb == "D" else "D")

        sd(ws2, i, [
            str(k[:c_len]), 
            str(k[c_len:c_len+p_len]), 
            str(k[c_len+p_len:]) if k[c_len+p_len:] else "",
            str(r["nama"]), 
            str(r["category_id"]), 
            parent_kode_fmt,
            int(r["is_contra"]) if r["is_contra"] is not None else 0, 
            str(r["keterangan"] or ""),
            str(r["normal_balance"] or ""),
            str(r["report_type"] or ""),
            str(r["anchor_1"] or ""),
            float(from_sen(deb)),
            float(from_sen(kre)),
            float(from_sen(abs(saldo_sen))),
            posisi,
            saldo_sen,
            bal["tx_count"],
            r["id"],
            int(r["is_leaf"]),
            int(r["is_active"]),
            r["branch_id"],
            str(r["created_at"] or ""),
            str(r["created_by"] or ""),
            str(r["updated_at"] or "")
        ], alt=(i % 2 == 0))
    ws2.freeze_panes = "A2"; aw(ws2)

    # ── Sheet 3: RINGKASAN_AUDIT_TAKSONOMI ──────────────────────────────
    ws3 = wb.create_sheet("RINGKASAN_AUDIT_TAKSONOMI")
    sh(ws3, 1, ["Peran Struktural (anchor_1)", "Jumlah Akun", "Total Saldo Bersih (Rp)", "Status Audit"])
    
    row_idx = 2
    for role, st in sorted(taxonomy_stats.items(), key=lambda x: x[0]):
        status = "TERSTRUKTUR" if role != "UNASSIGNED" else "BELUM ADA PERAN"
        sd(ws3, row_idx, [
            role,
            st["count"],
            float(from_sen(st["saldo_sen"])),
            status
        ], alt=(row_idx % 2 == 0))
        row_idx += 1
    
    row_idx += 1
    sd(ws3, row_idx, ["TOTAL DEBIT BUKU BESAR (GL)", "-", float(from_sen(total_debit_all)), "KONTRAK ZERO-SUM"])
    row_idx += 1
    sd(ws3, row_idx, ["TOTAL KREDIT BUKU BESAR (GL)", "-", float(from_sen(total_kredit_all)), "KONTRAK ZERO-SUM"])
    row_idx += 1
    diff = total_debit_all - total_kredit_all
    sd(ws3, row_idx, ["SELISIH DEBIT - KREDIT", "-", float(from_sen(diff)), "SEIMBANG (0)" if diff == 0 else "TIDAK SEIMBANG!"])
    ws3.freeze_panes = "A2"; aw(ws3)

    # ── Sheet 4: PENGATURAN_AKUN_GLOBAL ─────────────────────────────────
    ws4 = wb.create_sheet("PENGATURAN_AKUN_GLOBAL")
    sh(ws4, 1, [
        "Modul / Kelompok", "Kunci Pengaturan (Key)", "Deskripsi Fungsional Akun",
        "Kode Akun Aktif", "Nama Akun COA Terpilih", "Normal Balance", "Tipe Laporan",
        "Peran Struktural (anchor_1)", "Status Konfigurasi"
    ])

    coa_by_code = {str(r["kode"]): r for r in data}

    SETTINGS_ACCOUNTS_MAP = [
        # Operasional Dasar
        ("Operasional Dasar", "akun_piutang", "Piutang Usaha (AR) - Default Invoice Penjualan"),
        ("Operasional Dasar", "akun_hutang", "Hutang Usaha (AP) - Default Tagihan Pembelian/Vendor"),
        ("Operasional Dasar", "akun_kas", "Kas & Bank Utama (Default Global Operasional)"),
        ("Operasional Dasar", "akun_kas_kecil", "Uang Muka Operasional Kas Kecil (Floating Balances)"),
        ("Operasional Dasar", "akun_kasbon_employee", "Piutang Kasbon Karyawan Kantor"),
        ("Operasional Dasar", "akun_um_vendor", "Uang Muka Vendor / Pembelian (DP Vendor)"),
        ("Operasional Dasar", "akun_uang_muka_customer", "Uang Muka Pelanggan / DP Penjualan"),
        ("Operasional Dasar", "akun_pph2529", "PPh 25/29 Dibayar Dimuka (Angsuran Pajak Badan)"),

        # Perpajakan & Rezim
        ("Perpajakan", "tax_regime", "Rezim Perpajakan Usaha Aktif (PPh Badan / UMKM / Konstruksi)"),
        ("Perpajakan", "akun_ppn_masukan", "PPN Masukan (Pajak Masukan dari Pembelian)"),
        ("Perpajakan", "akun_ppn_keluaran", "PPN Keluaran (Pajak Keluaran dari Penjualan)"),
        ("Perpajakan", "akun_pph_dibayar_dimuka", "PPh Dipotong Pelanggan (PPh 23/Lainnya Dibayar Dimuka)"),
        ("Perpajakan", "akun_pph21", "Hutang PPh 21 (Withholding Tax Karyawan/Pekerja)"),
        ("Perpajakan", "akun_pph23", "Hutang PPh 23 (Withholding Tax Jasa Vendor)"),
        ("Perpajakan", "akun_pph_final_umkm", "Hutang PPh Final UMKM 0,5% (PP 55/2022)"),
        ("Perpajakan", "akun_beban_pph_final_konstruksi", "Beban PPh Final Jasa Konstruksi (Dipotong Klien)"),
        ("Perpajakan", "akun_hutang_pph_final_konstruksi", "Hutang PPh Final Jasa Konstruksi (Dipotong dari Subkon)"),
        ("Perpajakan", "akun_pph_badan", "Beban/Kewajiban PPh Badan Tahunan"),

        # Payroll & Ketenagakerjaan
        ("Payroll Kantor", "akun_gaji", "Beban Gaji Pokok & Upah Dasar Karyawan Kantor"),
        ("Payroll Kantor", "akun_hutang_gaji_employee", "Hutang Gaji Karyawan (Net Take-Home-Pay)"),
        ("Payroll Kantor", "akun_potongan_lain", "Potongan Lain Karyawan (Pengurang Beban Gaji/Disiplin)"),
        ("Payroll Kantor", "akun_beban_pph21", "Beban PPh 21 Ditanggung Perusahaan (Skema Nett)"),
        ("Payroll Kantor", "akun_hutang_bpjs_kes", "Hutang BPJS Kesehatan (Iuran Pegawai & Perusahaan)"),
        ("Payroll Kantor", "akun_beban_bpjs_kes", "Beban BPJS Kesehatan Bagian Perusahaan"),
        ("Payroll Kantor", "akun_hutang_bpjs_tk_jht", "Hutang BPJS TK - Jaminan Hari Tua (JHT)"),
        ("Payroll Kantor", "akun_beban_bpjs_tk_jht", "Beban BPJS TK - Jaminan Hari Tua (JHT) Perusahaan"),
        ("Payroll Kantor", "akun_hutang_bpjs_tk_jp", "Hutang BPJS TK - Jaminan Pensiun (JP)"),
        ("Payroll Kantor", "akun_beban_bpjs_tk_jp", "Beban BPJS TK - Jaminan Pensiun (JP) Perusahaan"),
        ("Payroll Kantor", "akun_hutang_bpjs_tk_jkk", "Hutang BPJS TK - Jaminan Kecelakaan Kerja (JKK)"),
        ("Payroll Kantor", "akun_beban_bpjs_tk_jkk", "Beban BPJS TK - Jaminan Kecelakaan Kerja (JKK)"),
        ("Payroll Kantor", "akun_hutang_bpjs_tk_jkm", "Hutang BPJS TK - Jaminan Kematian (JKM)"),
        ("Payroll Kantor", "akun_beban_bpjs_tk_jkm", "Beban BPJS TK - Jaminan Kematian (JKM)"),

        # Upah & Tenaga Kerja Lapangan (Proyek)
        ("Tenaga Kerja Proyek", "akun_tk_langsung", "Beban Upah Harian Lapangan / Tukang (HPP Proyek)"),
        ("Tenaga Kerja Proyek", "akun_tk_borongan", "Beban Upah Borongan Mandor / Subkon (HPP Proyek)"),
        ("Tenaga Kerja Proyek", "akun_hutang_upah_tk", "Hutang Upah Tenaga Kerja Lapangan"),
        ("Tenaga Kerja Proyek", "akun_kasbon_tk", "Piutang Kasbon Tenaga Kerja / Tukang Lapangan"),
        ("Tenaga Kerja Proyek", "akun_potongan_lain_tk", "Potongan Lain Tenaga Kerja Lapangan"),
        ("Tenaga Kerja Proyek", "akun_beban_mhd", "Beban Masih Harus Dibayar (Akrual Proyek)"),
        ("Tenaga Kerja Proyek", "akun_beban_bpjs_tk", "Beban BPJS Ketenagakerjaan Proyek/Jasa Konstruksi"),
        ("Tenaga Kerja Proyek", "akun_hutang_bpjs_tk", "Hutang BPJS Ketenagakerjaan Proyek"),

        # Ekuitas, Tutup Buku & Persediaan
        ("Ekuitas & Tutup Buku", "akun_laba_rugi_tahun_berjalan", "Laba (Rugi) Bersih Tahun Berjalan"),
        ("Ekuitas & Tutup Buku", "akun_laba_ditahan", "Saldo Laba Ditahan (Retained Earnings)"),
        ("Ekuitas & Tutup Buku", "akun_beban_selisih_persediaan", "Beban Selisih / Kerugian Persediaan (Stock Opname)"),
        ("Ekuitas & Tutup Buku", "akun_rugi_pelepasan_aset", "Rugi/Laba Pelepasan & Penghapusan Aset Tetap"),
        ("Ekuitas & Tutup Buku", "akun_pendapatan_lain", "Pendapatan Lain-lain Non-Operasional"),
    ]

    # Key legacy/mirror hanya diekspor bila masih terisi di database agar anomali tersembunyi tetap terlihat
    LEGACY_SETTINGS_ACCOUNTS_MAP = [
        ("Legacy / Mirror Terdeteksi", "akun_selisih_pembulatan_persediaan", "Selisih Persediaan (Cadangan Legacy)"),
        ("Legacy / Mirror Terdeteksi", "akun_pph23_piutang", "Piutang PPh 23 (Legacy)"),
        ("Legacy / Mirror Terdeteksi", "akun_piutang_karyawan", "Piutang Karyawan (Mirror Kasbon Karyawan)"),
        ("Legacy / Mirror Terdeteksi", "akun_dp_pelanggan", "DP Pelanggan (Mirror Uang Muka Pelanggan)"),
        ("Legacy / Mirror Terdeteksi", "akun_dana_kerja_mandor", "Dana Kerja Mandor Proyek (Orphan Legacy)"),
        ("Legacy / Mirror Terdeteksi", "akun_hpp", "HPP Barang (Orphan Legacy)"),
    ]
    export_settings_map = list(SETTINGS_ACCOUNTS_MAP) + [
        item for item in LEGACY_SETTINGS_ACCOUNTS_MAP
        if str(settings_dict.get(item[1], "") or "").strip()
    ]

    for i, (grp, skey, desc) in enumerate(export_settings_map, 2):
        val = str(settings_dict.get(skey, "") or "").strip()
        if val and val in coa_by_code:
            acc = coa_by_code[val]
            sd(ws4, i, [
                grp, skey, desc, val, acc["nama"],
                acc["normal_balance"] or "",
                acc["report_type"] or "",
                acc["anchor_1"] or "-",
                "TERKONFIGURASI"
            ], alt=(i % 2 == 0))
        elif val:
            if skey == "tax_regime":
                sd(ws4, i, [grp, skey, desc, val, f"Rezim: {val}", "-", "-", "-", "TERKONFIGURASI (REZIM)"], alt=(i % 2 == 0))
            else:
                sd(ws4, i, [grp, skey, desc, val, "[KODE TIDAK TERDAFTAR DI COA]", "-", "-", "-", "PERIKSA KEMBALI"], alt=(i % 2 == 0))
        else:
            sd(ws4, i, [
                grp, skey, desc, "-", "-", "-", "-", "-", "KOSONG (MENGIKUT DEFAULT / OPSIONAL)"
            ], alt=(i % 2 == 0))
    ws4.freeze_panes = "A2"; aw(ws4)

    # ── Sheet 5: PEMETAAN_MODUL_OPERASIONAL ─────────────────────────────
    ws5 = wb.create_sheet("PEMETAAN_MODUL_OPERASIONAL")
    sh(ws5, 1, [
        "Modul Operasional", "Kode Entitas", "Nama Master / Keterangan",
        "Peran / Fungsi Akun", "Kode Akun Terpilih", "Nama Akun di COA",
        "Status Akun di COA", "Status Entitas", "Catatan Tambahan"
    ])

    op_row_idx = 2

    # 1. Bank Accounts
    for b in bank_accounts_data:
        c_code = str(b["coa_kode"] or "").strip()
        c_acc = coa_by_code.get(c_code)
        acc_nama = c_acc["nama"] if c_acc else ("-" if not c_code else "[TIDAK TERDAFTAR]")
        acc_status = ("AKTIF" if c_acc["is_active"] else "NON-AKTIF") if c_acc else "-"
        sd(ws5, op_row_idx, [
            "Kas & Bank", b["kode"], b["bank_nama"],
            "Buku Besar Rekening Bank", c_code or "-", acc_nama,
            acc_status, "AKTIF" if b["is_active"] else "NON-AKTIF",
            f"No. Rek: {b['no_rekening']} a.n {b['nama_rekening']}"
        ], alt=(op_row_idx % 2 == 0))
        op_row_idx += 1

    # 2. Inventory Categories
    for ic in inv_categories_data:
        slots = [
            ("Akun Aset Persediaan", str(ic["coa_persediaan_kode"] or "").strip()),
            ("Akun Beban Pokok (HPP)", str(ic["coa_hpp_kode"] or "").strip()),
            ("Akun Penjualan Barang", str(ic["coa_penjualan_barang_kode"] or "").strip()),
        ]
        for role_name, c_code in slots:
            c_acc = coa_by_code.get(c_code)
            acc_nama = c_acc["nama"] if c_acc else ("-" if not c_code else "[TIDAK TERDAFTAR]")
            acc_status = ("AKTIF" if c_acc["is_active"] else "NON-AKTIF") if c_acc else "-"
            sd(ws5, op_row_idx, [
                "Persediaan & Logistik", ic["kode"], ic["nama"],
                role_name, c_code or "-", acc_nama,
                acc_status, "AKTIF" if ic["is_active"] else "NON-AKTIF",
                "-"
            ], alt=(op_row_idx % 2 == 0))
            op_row_idx += 1

    # 3. Asset Categories
    for ac in asset_categories_data:
        slots = [
            ("Akun Aset Tetap Fisik", str(ac["coa_kode"] or "").strip(), f"Metode: {ac['metode']}"),
            ("Akun Akumulasi Penyusutan", str(ac["coa_akumulasi"] or "").strip(), "-"),
            ("Akun Beban Penyusutan", str(ac["coa_beban"] or "").strip(), "-"),
        ]
        for role_name, c_code, extra in slots:
            c_acc = coa_by_code.get(c_code)
            acc_nama = c_acc["nama"] if c_acc else ("-" if not c_code else "[TIDAK TERDAFTAR]")
            acc_status = ("AKTIF" if c_acc["is_active"] else "NON-AKTIF") if c_acc else "-"
            sd(ws5, op_row_idx, [
                "Aset Tetap", str(ac["id"]), ac["nama"],
                role_name, c_code or "-", acc_nama,
                acc_status, "AKTIF" if ac["is_active"] else "NON-AKTIF",
                extra
            ], alt=(op_row_idx % 2 == 0))
            op_row_idx += 1

    # 4. Payment Methods
    for pm in payment_methods_data:
        c_code = str(pm["default_coa_kode"] or "").strip()
        c_acc = coa_by_code.get(c_code)
        acc_nama = c_acc["nama"] if c_acc else ("-" if not c_code else "[TIDAK TERDAFTAR]")
        acc_status = ("AKTIF" if c_acc["is_active"] else "NON-AKTIF") if c_acc else "-"
        sd(ws5, op_row_idx, [
            "Metode Pembayaran", pm["kode"], pm["label"],
            "Akun Default Pelunasan Kas/Bank", c_code or "-", acc_nama,
            acc_status, "AKTIF" if pm["is_active"] else "NON-AKTIF",
            f"Non-Cash: {'Ya' if pm['is_non_cash'] else 'Tidak'} | Debet: {pm['akun_debet_default'] or '-'} | Kredit: {pm['akun_kredit_default'] or '-'}"
        ], alt=(op_row_idx % 2 == 0))
        op_row_idx += 1

    ws5.freeze_panes = "A2"; aw(ws5)

    from datetime import datetime
    date_prefix = datetime.now().strftime("%Y%m%d")
    return buf_response(wb, f"{date_prefix}_COA_finance_audit_backup.xlsx")
    # ═══════════════════════════════════════════════════════
# SALDO AWAL
# ═══════════════════════════════════════════════════════

@router.get("/template-saldo-awal", dependencies=[Depends(require_any_module_view("admin", "coa"))])
def template_saldo_awal():
    check_openpyxl()
    with db() as c:
        coa_list = rows(c.execute(
            "SELECT c.kode, c.nama, cat.nama as kategori_nama, cat.normal_balance "
            "FROM coa c JOIN coa_categories cat ON cat.id=c.category_id "
            "WHERE c.is_active=1 ORDER BY c.kode"
        ).fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Saldo Awal"
    sh(ws, 1, ["coa_kode*","nama_akun (info)","periode* (YYYY)","debit*","kredit*"])
    contoh = [["11100","Kas","2024","5000000","0"],["11200","Bank BCA","2024","50000000","0"],["21100","Hutang Usaha","2024","0","10000000"]]
    for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
    ws.freeze_panes = "A2"; aw(ws)
    ws2 = wb.create_sheet("Referensi COA")
    sh(ws2, 1, ["Kode","Nama","Kategori","Normal Balance"])
    for i, c2 in enumerate(coa_list, 2):
        sd(ws2, i, [c2["kode"],c2["nama"],c2["kategori_nama"],c2["normal_balance"]], alt=(i%2==0))
    aw(ws2)
    info_sheet(wb, ["PETUNJUK IMPORT SALDO AWAL","","* Kolom bertanda * wajib diisi",
        "• coa_kode: harus ada di COA (lihat sheet Referensi COA)",
        "• periode: format YYYY, contoh: 2024",
        "• saldo: angka positif",
        "• Jika kode+periode sudah ada, nilai akan di-UPDATE (INSERT OR REPLACE)"])
    return buf_response(wb, "template_saldo_awal.xlsx")

@router.post("/import-saldo-awal")
async def import_saldo_awal(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    check_openpyxl()
    from decimal import Decimal
    from core.utils import check_annual_period_lock
    from core.settings import get_setting
    from core.audit_service import write_audit
    actor = user.get("username", "system")
    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")
    result = {"imported": 0, "updated": 0, "skipped": 0, "errors": []}
    with db() as c:
        branch_id = get_current_branch_id(c)
        coa_set = {r['kode'] for r in c.execute("SELECT kode FROM coa WHERE is_active=1").fetchall()}
        affected_periodes = set()
        now = get_current_time_str()
        for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not r or not r[0]: continue
            kode    = sv(r[0])
            periode = sv(r[2] if len(r) > 2 else "")
            try:
                raw_dr = Decimal(str((r[3] if len(r) > 3 and r[3] is not None else 0) or 0).replace(",", "").strip())
                raw_cr = Decimal(str((r[4] if len(r) > 4 and r[4] is not None else 0) or 0).replace(",", "").strip())
            except Exception:
                raise HTTPException(400, f"Baris {i}: Nilai debit/kredit bukan angka yang valid.")
            if raw_dr < 0 or raw_cr < 0:
                raise HTTPException(400, f"Baris {i}: Nilai debit/kredit saldo awal tidak boleh negatif.")
            debit   = to_sen(raw_dr)
            kredit  = to_sen(raw_cr)
            if debit > 0 and kredit > 0:
                raise HTTPException(400, f"Baris {i}: Akun '{kode}' tidak boleh memiliki Debit dan Kredit positif sekaligus.")
            if not kode or not periode: result["skipped"] += 1; continue
            if kode not in coa_set:
                result["skipped"] += 1
                result["errors"].append(f"Baris {i}: kode COA '{kode}' tidak ditemukan"); continue
            try:
                assert_leaf_coa(c, kode, f"COA '{kode}'")
            except Exception as ve:
                _log.error("Unhandled exception", exc_info=True)
                result["skipped"] += 1
                result["errors"].append(f"Baris {i}: {ve.detail if hasattr(ve,'detail') else ve}"); continue
            if len(periode) != 4 or not periode.isdigit():
                result["skipped"] += 1
                result["errors"].append(f"Baris {i}: periode harus format YYYY, dapat '{periode}'"); continue

            c.lock_transaction_key(f"saldo-awal:{branch_id}:{periode}")
            check_annual_period_lock(c, periode, branch_id, must_all_locked=False)
            if get_setting(c, f"saldo_awal_locked:{branch_id}:{periode}") == "1":
                raise HTTPException(400, f"Saldo Awal periode {periode} sudah dikunci.")

            existing = c.execute(
                "SELECT debit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
                (branch_id, kode, periode)
            ).fetchone()
            c.execute(
                "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit, created_by, updated_at, updated_by) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
                "debit = excluded.debit, "
                "kredit = excluded.kredit, "
                "updated_at = excluded.updated_at, "
                "updated_by = excluded.updated_by",
                (branch_id, kode, periode, debit, kredit, actor, now, actor)
            )
            affected_periodes.add(periode)
            if existing: result["updated"] += 1
            else:        result["imported"] += 1

        for per in sorted(affected_periodes):
            tot_row = c.execute(
                "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
                "FROM saldo_awal WHERE branch_id=? AND periode=?",
                (branch_id, per),
            ).fetchone()
            total_dr = int(tot_row["dr"] or 0)
            total_cr = int(tot_row["cr"] or 0)
            if total_dr != total_cr:
                raise HTTPException(
                    400,
                    f"Saldo Awal periode {per} tidak seimbang: Total Debit ({from_sen(total_dr)}) != Total Kredit ({from_sen(total_cr)}).",
                )

        if affected_periodes:
            write_audit(
                c, "saldo_awal", f"{branch_id}", "INSERT",
                None,
                {"imported": result["imported"], "updated": result["updated"], "periodes": sorted(affected_periodes)},
                user=actor,
            )
    return result

@router.get("/export-saldo-awal", dependencies=[Depends(require_module_view("admin"))])
def export_saldo_awal(periode: Optional[str] = None):
    check_openpyxl()
    with db() as c:
        branch_id = get_current_branch_id(c)
        q = (
            "SELECT sa.coa_kode,c.nama,sa.periode,sa.debit,sa.kredit,cat.normal_balance "
            "FROM saldo_awal sa "
            "JOIN coa c ON c.kode=sa.coa_kode "
            "JOIN coa_categories cat ON cat.id=c.category_id "
            "WHERE sa.branch_id=?"
        )
        ps: list = [branch_id]
        if periode:
            q += " AND sa.periode=?"
            ps.append(periode)
        q += " ORDER BY sa.periode,sa.coa_kode"
        data = rows(c.execute(q, ps).fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Saldo Awal"
    sh(ws, 1, ["COA Kode","Nama Akun","Periode","Debit","Kredit","Normal Balance"])
    for i, r in enumerate(data, 2):
        sd(ws, i, [r["coa_kode"],r["nama"],r["periode"],(r["debit"] or 0) / 100,(r["kredit"] or 0) / 100,r["normal_balance"]], alt=(i%2==0))
    aw(ws)
    return buf_response(wb, f"export_saldo_awal{'_'+periode if periode else ''}.xlsx")

# ═══════════════════════════════════════════════════════
# STATUS
# ═══════════════════════════════════════════════════════

@router.get("/status", dependencies=[Depends(require_module_view("admin"))])
def admin_status():
    from core.database import DB_PATH, verify_physical_schema
    audit = verify_physical_schema(DB_PATH)
    with db() as c:
        def count(sql):
            c.execute(sql)
            return c.fetchone_raw()[0]
        trx    = count("SELECT COUNT(*) FROM journal_header WHERE is_void=0")
        coa_ct = count("SELECT COUNT(*) FROM coa WHERE is_active=1")
        vdr_ct = count("SELECT COUNT(*) FROM vendors WHERE is_active=1")
        cst_ct = count("SELECT COUNT(*) FROM customers WHERE is_active=1")
        cc_ct  = count("SELECT COUNT(*) FROM cost_centers")
        sal_ct = count("SELECT COUNT(*) FROM saldo_awal")
        emp_ct = count("SELECT COUNT(*) FROM employees WHERE is_active=1")
        mbr_ct = count("SELECT COUNT(*) FROM labor_members WHERE is_active=1")
        schema = count("SELECT MAX(version) FROM schema_version")
    return {
        "schema_version": schema,
        "physical_audit": audit,
        "transaksi_aktif": trx,
        "aman_import": trx == 0,
        "peringatan": "Ada transaksi aktif — import massal dapat mempengaruhi laporan." if trx > 0 else None,
        "master": {
            "coa": coa_ct, "vendor": vdr_ct, "customer": cst_ct,
            "cost_center": cc_ct, "saldo_awal": sal_ct,
            "karyawan": emp_ct, "tukang": mbr_ct
        }
    }


# ═══════════════════════════════════════════════════════
# SCHEMA DRIFT & AUTO-PATCHING (CONNECTED MODE)
# ═══════════════════════════════════════════════════════

from pydantic import BaseModel

_log = logging.getLogger(__name__)


class PatchBody(BaseModel):
    sql: str

@router.get("/db-audit/data", dependencies=[Depends(require_module_view("admin"))])
def db_audit_data():
    import inspect
    import os
    import json
    from core.database import DB_PATH, BASE_DIR
    import migrations.runner as runner
    
    # Baca version.json secara dinamis
    version_info = {}
    vpath = os.path.join(BASE_DIR, "version.json")
    if os.path.exists(vpath):
        try:
            with open(vpath, "r", encoding="utf-8") as f:
                version_info = json.load(f)
        except Exception:
            _log.error("Unhandled exception", exc_info=True)
            pass
            
    # Baca expected schema (runner.py) secara dinamis via inspect/file fallback
    try:
        expected_schema = inspect.getsource(runner)
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        rpath = os.path.join(BASE_DIR, "migrations", "runner.py")
        if os.path.exists(rpath):
            try:
                with open(rpath, "r", encoding="utf-8") as f:
                    expected_schema = f.read()
            except Exception:
                _log.error("Unhandled exception", exc_info=True)
                expected_schema = f"# Error reading runner file fallback: {e}"
        else:
            expected_schema = f"# Error reading runner source: {e}"
            
    return {
        "db_path": DB_PATH,
        "version_info": version_info,
        "expected_schema": expected_schema
    }

@router.get("/db-audit/download", dependencies=[Depends(require_reserved_role())])
def db_audit_download():
    import os
    from fastapi.responses import FileResponse
    from starlette.background import BackgroundTask
    from core.db_adapter import create_safe_sqlite_snapshot
    try:
        tmp_path = create_safe_sqlite_snapshot()
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc))
    except RuntimeError as exc:
        raise HTTPException(501, str(exc))
    headers = {
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        "Pragma": "no-cache",
        "Expires": "0"
    }
    return FileResponse(
        tmp_path,
        media_type="application/x-sqlite3",
        filename="coffeecoGL_audit.db",
        headers=headers,
        background=BackgroundTask(os.unlink, tmp_path),
    )

@router.post("/db-audit/apply-patch")
def db_audit_apply_patch(body: PatchBody, user: dict = Depends(get_current_user)):
    import os
    _require_reserved_role(user)
    if os.environ.get("GL_ALLOW_RAW_SQL_PATCH") != "1":
        raise HTTPException(
            410,
            "Endpoint raw SQL patch dinonaktifkan demi integritas audit & GL.",
        )
    if not body.sql.strip():
        raise HTTPException(400, "Script SQL patch kosong.")
    try:
        with db() as c:
            # Mengeksekusi script SQL patch secara atomik dalam transaksi aman
            c.executescript(body.sql)
        return {"ok": True, "message": "SQL Patch berhasil diterapkan ke database fisik secara instan."}
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"Gagal mengeksekusi SQL Patch: {str(e)}")


# ═══════════════════════════════════════════════════════
# USER & ROLE-TEMPLATE MANAGEMENT
# ═══════════════════════════════════════════════════════

@router.get("/workers-lookup", dependencies=[Depends(require_module_view("admin"))])
def get_workers_lookup():
    """Mengambil daftar mandor/tukang aktif untuk opsi penautan pengguna di SYS-01."""
    with db() as c:
        rows = c.execute(
            """SELECT kode, nama, keahlian
               FROM workers
               WHERE status = 'Aktif'
               ORDER BY nama ASC"""
        ).fetchall()
        return [{"kode": r["kode"], "nama": r["nama"], "keahlian": r["keahlian"] or ""} for r in rows]


@router.get("/users", dependencies=[Depends(require_module_view("admin"))])
def list_users(user: dict = Depends(get_current_user)):
    """Daftar pengguna dengan visibilitas hierarki (owner-ratified 2026-09-18).

    Kontrak wire: {"users": [...], "can_manage": bool} — frontend membaca
    `.users`; sebelumnya endpoint mengembalikan array telanjang sehingga
    daftar SELALU kosong di UI (temuan F8).

    ATURAN 1: Role reserved ('owner'/'admin' = level tertinggi) melihat SEMUA
    pengguna dan memperoleh can_manage=True.

    ATURAN 2: Level di bawah hanya melihat pengguna yang matriks templatenya
    STRICT-SUBSET dari matriks efektif aktor (bawahannya). Yang TIDAK pernah
    ditampilkan: level setara (matriks identik), diri sendiri, akun reserved,
    dan pengguna ber-template tak dikenal/kosong (F4 — fail-closed, agar role
    warisan tidak bocor ke semua orang). Prinsip subset sama dengan
    `delegation_allowed` — tanpa perubahan skema (DBV tetap 84).

    Guard `require_module_view('admin')` (F2): pengguna tanpa izin lihat modul
    'admin' ditolak 403 — mencegah enumerasi username/last_login/status
    lockout oleh role yang tidak berwenang (mis. Kasir).
    """
    from core.permissions import (
        is_reserved_role, get_effective_matrix, load_template_matrix,
        matrix_is_subset,
    )
    with db() as c:
        all_rows = c.execute(
            """SELECT u.id, u.username, u.nama, u.role, u.is_active, u.last_login,
                      u.jumlah_gagal_login, u.tanggal_kunci_berakhir, u.branch_id,
                      u.anchor_1 AS worker_kode,
                      w.nama AS worker_nama
               FROM users u
               LEFT JOIN workers w ON w.kode = u.anchor_1
               WHERE u.username NOT LIKE 'TPL:%'
               ORDER BY u.id ASC"""
        ).fetchall()

        # ATURAN 1: reserved = puncak hierarki -> semua pengguna + hak kelola
        if is_reserved_role(user.get("role")):
            return {"users": [dict(r) for r in all_rows], "can_manage": True}

        # ATURAN 2: hanya bawahan strict-subset; level setara disembunyikan
        actor_matrix = get_effective_matrix(c, user)
        actor_username = (user.get("username") or "").lower()
        visible: list[dict] = []
        for r in all_rows:
            target_role = (r["role"] or "").strip()
            if is_reserved_role(target_role):
                continue
            if (r["username"] or "").lower() == actor_username:
                continue
            target_matrix = load_template_matrix(c, target_role)
            if not target_matrix:
                continue  # F4 — template tak dikenal/kosong: fail-closed
            if target_matrix == actor_matrix:
                continue  # level setara
            if matrix_is_subset(target_matrix, actor_matrix):
                visible.append(dict(r))
        return {"users": visible, "can_manage": False}


@router.post("/users")
def create_user(body: UserCreateBody, user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    from core.permissions import (
        LOCKED_TEMPLATE, RESERVED_ROLES, TEMPLATE_PREFIX,
        delegation_allowed, get_template_pseudo_user
    )
    from core.auth_login import find_user_by_username, hash_password
    from core.audit_service import write_audit

    tpl_name = body.template_name.strip()
    if tpl_name.lower() == LOCKED_TEMPLATE.lower():
        raise HTTPException(400, "Template 'Owner' dilindungi dan hanya untuk pemilik sistem.")

    uname = body.username.strip()
    if uname.upper().startswith(TEMPLATE_PREFIX):
        raise HTTPException(400, "Username tidak boleh diawali dengan 'TPL:'.")
    if uname.lower() in {r.lower() for r in RESERVED_ROLES}:
        raise HTTPException(400, f"Username '{uname}' tidak diizinkan karena merupakan role sistem khusus.")

    with db() as c:
        pseudo = get_template_pseudo_user(c, tpl_name)
        if not pseudo:
            raise HTTPException(404, f"Template '{tpl_name}' tidak ditemukan.")

        if not delegation_allowed(c, user, tpl_name):
            raise HTTPException(403, f"Akses ditolak: Anda tidak berwenang memberikan template '{tpl_name}'.")

        existing = find_user_by_username(c, uname)
        if existing:
            raise HTTPException(409, f"Username '{uname}' sudah digunakan.")

        pw_hash = hash_password(body.password)
        now_str = get_current_time_str()
        branch_id = user.get("branch_id") or get_current_branch_id(c)

        worker_kode_val = (body.worker_kode.strip() if body.worker_kode and body.worker_kode.strip() else None)

        c.execute(
            """INSERT INTO users
               (username, nama, password_hash, role, is_active, jumlah_gagal_login,
                tanggal_kunci_berakhir, branch_id, created_at, created_by, anchor_1)
               VALUES (?, ?, ?, ?, 1, 0, NULL, ?, ?, ?, ?)""",
            (uname, body.nama.strip(), pw_hash, tpl_name, branch_id, now_str, user.get("username", "system"), worker_kode_val),
        )
        new_id = c.execute(
            "SELECT id FROM users WHERE username = ?", (uname,)
        ).fetchone()["id"]
        write_audit(
            c, table="users", record_id=new_id, action="INSERT",
            old_value=None,
            new_value={"username": uname, "nama": body.nama.strip(), "role": tpl_name, "is_active": 1, "worker_kode": worker_kode_val, "event": "USER_CREATE"},
            user=user.get("username", "system"),
        )
        return {
            "ok": True,
            "message": f"User '{uname}' berhasil dibuat.",
            "user": {
                "id": new_id,
                "username": uname,
                "nama": body.nama.strip(),
                "role": tpl_name,
                "is_active": 1,
                "worker_kode": worker_kode_val,
            },
        }


@router.put("/users/{user_id}")
def update_user(user_id: int, body: UserUpdateBody, user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    from core.permissions import (
        LOCKED_TEMPLATE, delegation_allowed, get_template_pseudo_user, is_reserved_role
    )
    from core.audit_service import write_audit

    with db() as c:
        target = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not target:
            raise HTTPException(404, "User tidak ditemukan.")
        if target["username"].startswith("TPL:"):
            raise HTTPException(400, "Tidak dapat mengubah template pseudo-user melalui endpoint ini.")

        if is_reserved_role(target["role"]):
            raise HTTPException(403, "Akses ditolak: Akun reserved (Owner/Admin) tidak dapat diubah melalui endpoint ini.")

        is_self = (target["username"].lower() == user.get("username", "").lower())

        old_state = {
            "nama": target["nama"],
            "role": target["role"],
            "is_active": target["is_active"],
            "worker_kode": target["anchor_1"] if "anchor_1" in target.keys() else None,
        }
        new_state = dict(old_state)

        if is_self:
            if body.is_active is not None and body.is_active != target["is_active"]:
                raise HTTPException(400, "Anda tidak dapat menonaktifkan akun Anda sendiri.")
            if body.template_name is not None and body.template_name != target["role"]:
                raise HTTPException(400, "Anda tidak dapat mengubah role akun Anda sendiri.")

        if body.nama is not None:
            new_state["nama"] = body.nama.strip()

        if body.worker_kode is not None:
            wk_val = body.worker_kode.strip() if body.worker_kode.strip() else None
            new_state["worker_kode"] = wk_val

        sessions_revoked_count = 0
        if body.is_active is not None:
            new_state["is_active"] = int(body.is_active)
            if new_state["is_active"] == 0 and target["is_active"] == 1:
                c.execute(
                    "UPDATE sessions SET revoked = 1, revoked_reason = 'admin-disable' WHERE username = ? AND revoked = 0",
                    (target["username"],),
                )
                sessions_revoked_count = c.rowcount

        if body.template_name is not None:
            tpl_name = body.template_name.strip()
            if tpl_name.lower() == LOCKED_TEMPLATE.lower():
                raise HTTPException(400, "Template 'Owner' dilindungi dan hanya untuk pemilik sistem.")
            pseudo = get_template_pseudo_user(c, tpl_name)
            if not pseudo:
                raise HTTPException(404, f"Template '{tpl_name}' tidak ditemukan.")
            if not delegation_allowed(c, user, tpl_name):
                raise HTTPException(403, f"Akses ditolak: Anda tidak berwenang memberikan template '{tpl_name}'.")
            new_state["role"] = tpl_name

        now_str = get_current_time_str()
        c.execute(
            "UPDATE users SET nama = ?, role = ?, is_active = ?, anchor_1 = ?, updated_at = ?, updated_by = ? WHERE id = ?",
            (new_state["nama"], new_state["role"], new_state["is_active"], new_state["worker_kode"], now_str, user.get("username", "system"), user_id),
        )

        audit_payload = {
            "username": target["username"],
            "nama": new_state["nama"],
            "role": new_state["role"],
            "is_active": new_state["is_active"],
            "worker_kode": new_state["worker_kode"],
            "event": "USER_DISABLE" if new_state["is_active"] == 0 and target["is_active"] == 1 else "USER_UPDATE",
        }
        if sessions_revoked_count > 0:
            audit_payload["sessions_revoked"] = sessions_revoked_count

        write_audit(
            c, table="users", record_id=user_id, action="UPDATE",
            old_value=old_state,
            new_value=audit_payload,
            user=user.get("username", "system"),
        )

        return {
            "ok": True,
            "message": f"User '{target['username']}' berhasil diperbarui.",
            "user": {
                "id": user_id,
                "username": target["username"],
                "nama": new_state["nama"],
                "role": new_state["role"],
                "is_active": new_state["is_active"],
                "worker_kode": new_state["worker_kode"],
            },
        }


@router.post("/users/{user_id}/reset-password")
def reset_user_password(user_id: int, body: ResetPasswordBody, user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    from core.permissions import is_reserved_role
    from core.auth_login import hash_password
    from core.audit_service import write_audit

    with db() as c:
        target = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not target:
            raise HTTPException(404, "User tidak ditemukan.")
        if target["username"].startswith("TPL:"):
            raise HTTPException(400, "Tidak dapat mereset password template pseudo-user.")
        if is_reserved_role(target["role"]):
            raise HTTPException(403, "Akses ditolak: Password akun reserved (Owner/Admin) tidak dapat direset melalui endpoint ini.")

        new_hash = hash_password(body.temp_password)
        now_str = get_current_time_str()

        c.execute(
            """UPDATE users SET password_hash = ?, jumlah_gagal_login = 0,
                      tanggal_kunci_berakhir = NULL, updated_at = ?, updated_by = ?
               WHERE id = ?""",
            (new_hash, now_str, user.get("username", "system"), user_id),
        )

        c.execute(
            "UPDATE sessions SET revoked = 1, revoked_reason = 'password-reset' WHERE username = ? AND revoked = 0",
            (target["username"],),
        )
        revoked_count = c.rowcount

        write_audit(
            c, table="users", record_id=user_id, action="UPDATE",
            old_value={"event": "PRE_PASSWORD_RESET"},
            new_value={"username": target["username"], "sessions_revoked": revoked_count, "event": "PASSWORD_RESET"},
            user=user.get("username", "system"),
        )

        return {
            "ok": True,
            "message": f"Password untuk user '{target['username']}' berhasil direset.",
            "sessions_revoked": revoked_count,
        }


@router.get("/templates")
def list_templates(user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    from core.permissions import (
        LOCKED_TEMPLATE, ensure_default_templates, load_template_matrix,
        get_actionable_module_keys
    )

    with db() as c:
        ensure_default_templates(c)

        # REGISTRY DECORATIVE-ROW CLEANUP (owner-ratified 2026-09-17):
        # sub-modul dekoratif tidak pernah dipakai enforcement (tidak ada
        # router GL_ROUTERS yang memetakannya) dan membingungkan admin.
        # Hapus SEKALI (version-gated) dari DB lama; seed config tidak lagi
        # memasangnya (TASK 5a). Baris user_permissions yang menunjuk
        # sub-modul ini tidak pernah ditegakkan — menghapusnya berdampak
        # nol. Operasi seed data, bukan schema change — DBV tetap 84.
        _cl = c.execute(
            "SELECT value FROM settings WHERE key = 'registry_decorative_cleanup_v1'"
        ).fetchone()
        if not _cl or str(_cl["value"]) != "1":
            _decorative = (
                "bank_statement", "bank_payment_in", "bank_payment_out",
                "bank_recon", "payroll_karyawan", "payroll_tukang",
                "coa_master", "kasbon_request", "kasbon_settlement",
                "fixed_asset_master", "fixed_asset_depreciation",
                "journal_approval", "reports_finance", "reports_inventory",
                "reports_project", "admin_users", "admin_roles",
                "settings_general", "settings_branch", "purchase_invoice",
                "purchase_payment",
            )
            _ph = ",".join("?" * len(_decorative))
            c.execute(f"DELETE FROM user_permissions WHERE module_key IN ({_ph})", _decorative)
            c.execute(f"DELETE FROM module_registry WHERE module_key IN ({_ph})", _decorative)
            c.execute(
                "UPDATE settings SET value = '1' WHERE key = 'registry_decorative_cleanup_v1'"
            )
            c.execute(
                "INSERT OR IGNORE INTO settings (key, value, created_by) "
                "VALUES ('registry_decorative_cleanup_v1', '1', 'system')"
            )

        pseudo_rows = c.execute(
            "SELECT id, username, nama FROM users WHERE username LIKE 'TPL:%' ORDER BY id ASC"
        ).fetchall()

        actionable = get_actionable_module_keys()
        actionable_set = set(actionable)
        reg_rows = c.execute("SELECT module_key, label FROM module_registry").fetchall()
        labels_map = {r["module_key"]: r["label"] for r in reg_rows if r["module_key"] in actionable_set}

        module_keys_info = [
            {"module_key": k, "label": labels_map.get(k, k)}
            for k in actionable
        ]

        templates = []
        for p in pseudo_rows:
            tpl_name = p["username"][4:]
            matrix = load_template_matrix(c, tpl_name)
            count_row = c.execute(
                "SELECT COUNT(*) as cnt FROM users WHERE role = ? AND username NOT LIKE 'TPL:%'",
                (tpl_name,),
            ).fetchone()
            u_count = count_row["cnt"] if count_row else 0
            is_locked = (tpl_name == LOCKED_TEMPLATE)
            templates.append({
                "name": tpl_name,
                "locked": is_locked,
                "users_count": u_count,
                "matrix": matrix,
            })

        return {
            "templates": templates,
            "module_keys": module_keys_info,
        }


@router.post("/templates")
def create_template(body: TemplateCreateBody, user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    from core.permissions import validate_template_name, template_username, LOCKED_TEMPLATE, load_template_matrix
    from core.audit_service import write_audit

    with db() as c:
        canonical_name = validate_template_name(c, body.name)
        uname = template_username(canonical_name)
        now_str = get_current_time_str()
        current_branch = get_current_branch_id(c)

        c.execute(
            """INSERT INTO users
               (username, nama, password_hash, role, is_active, branch_id, created_at, created_by)
               VALUES (?, ?, '', 'template', 0, ?, ?, ?)""",
            (uname, canonical_name, current_branch, now_str, user.get("username", "system")),
        )
        new_id = c.execute(
            "SELECT id FROM users WHERE username = ?", (uname,)
        ).fetchone()["id"]

        # CLONE-FROM-BASE (owner request 2026-09-17): template baru dapat
        # dibuat berdasarkan posisi template lain. Cloning dari template
        # terkunci 'Owner' DITOLAK (400) — template berizin penuh hanya untuk
        # role reserved. Base tidak dikenal -> 404. Matriks base kosong
        # diperbolehkan (hasil: template kosong yang sah).
        base_name = (body.base_template or "").strip()
        base_matrix = {}
        if base_name:
            if base_name.lower() == LOCKED_TEMPLATE.lower():
                raise HTTPException(400, f"Template '{LOCKED_TEMPLATE}' tidak dapat diduplikasi.")
            base_matrix = load_template_matrix(c, base_name)
            base_pseudo = c.execute(
                "SELECT id FROM users WHERE username = ?", (template_username(base_name),)
            ).fetchone()
            if not base_pseudo:
                raise HTTPException(404, f"Template dasar '{base_name}' tidak ditemukan.")
            for mod_key, flags in base_matrix.items():
                c.execute(
                    """INSERT INTO user_permissions
                       (user_id, module_key, branch_id, can_view, can_create, can_edit,
                        can_delete, can_post, can_void, created_by)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        new_id,
                        mod_key,
                        current_branch,
                        flags.get("can_view", 0),
                        flags.get("can_create", 0),
                        flags.get("can_edit", 0),
                        flags.get("can_delete", 0),
                        flags.get("can_post", 0),
                        flags.get("can_void", 0),
                        user.get("username", "system"),
                    ),
                )

        write_audit(
            c, table="users", record_id=new_id, action="INSERT",
            old_value=None,
            new_value={"name": canonical_name, "username": uname, "base_template": base_name, "event": "TEMPLATE_CREATE"},
            user=user.get("username", "system"),
        )

        return {
            "ok": True,
            "message": f"Template '{canonical_name}' berhasil dibuat.",
            "template": {
                "name": canonical_name,
                "locked": False,
                "users_count": 0,
                "matrix": base_matrix,
            },
        }


@router.put("/templates/{name}/matrix")
def update_template_matrix(name: str, body: TemplateMatrixBody, user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    from core.permissions import (
        LOCKED_TEMPLATE, FLAGS, get_actionable_module_keys,
        get_template_pseudo_user
    )
    from core.audit_service import write_audit

    if name == LOCKED_TEMPLATE:
        raise HTTPException(403, f"Template '{LOCKED_TEMPLATE}' terkunci dan tidak dapat diubah.")

    actionable_keys = set(get_actionable_module_keys())

    for mod_key, flags in body.matrix.items():
        if mod_key not in actionable_keys:
            raise HTTPException(400, f"Module key '{mod_key}' tidak valid untuk template.")
        for flag, val in flags.items():
            if flag not in FLAGS:
                raise HTTPException(400, f"Flag '{flag}' tidak valid.")

    with db() as c:
        pseudo = get_template_pseudo_user(c, name)
        if not pseudo:
            raise HTTPException(404, f"Template '{name}' tidak ditemukan.")

        pseudo_id = pseudo["id"]

        current_branch = get_current_branch_id(c)
        old_rows = c.execute(
            "SELECT module_key, can_view, can_create, can_edit, can_delete, can_post, can_void FROM user_permissions WHERE user_id = ?",
            (pseudo_id,),
        ).fetchall()
        old_summary = {r["module_key"]: [f for f in FLAGS if r[f] == 1] for r in old_rows}

        c.execute("DELETE FROM user_permissions WHERE user_id = ?", (pseudo_id,))

        new_summary = {}
        for mod_key, flags in body.matrix.items():
            active_flags = [f for f in FLAGS if flags.get(f, 0) == 1]
            if active_flags:
                new_summary[mod_key] = active_flags
                c.execute(
                    """INSERT INTO user_permissions
                       (user_id, module_key, branch_id, can_view, can_create, can_edit,
                        can_delete, can_post, can_void, created_by)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        pseudo_id,
                        mod_key,
                        current_branch,
                        flags.get("can_view", 0),
                        flags.get("can_create", 0),
                        flags.get("can_edit", 0),
                        flags.get("can_delete", 0),
                        flags.get("can_post", 0),
                        flags.get("can_void", 0),
                        user.get("username", "system"),
                    ),
                )

        write_audit(
            c, table="user_permissions", record_id=pseudo_id, action="UPDATE",
            old_value={"template": name, "matrix": old_summary},
            new_value={"template": name, "matrix": new_summary, "event": "TEMPLATE_UPDATE"},
            user=user.get("username", "system"),
        )

        return {
            "ok": True,
            "message": f"Matriks izin template '{name}' berhasil diperbarui.",
        }


@router.put("/templates/{name}/rename")
def rename_template(name: str, body: TemplateRenameBody, user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    from core.permissions import (
        LOCKED_TEMPLATE, validate_template_name, get_template_pseudo_user, template_username
    )
    from core.audit_service import write_audit

    if name == LOCKED_TEMPLATE:
        raise HTTPException(403, f"Template '{LOCKED_TEMPLATE}' terkunci dan tidak dapat diubah.")

    with db() as c:
        pseudo = get_template_pseudo_user(c, name)
        if not pseudo:
            raise HTTPException(404, f"Template '{name}' tidak ditemukan.")

        new_canonical_name = validate_template_name(c, body.new_name, current_name=name)
        new_uname = template_username(new_canonical_name)
        now_str = get_current_time_str()

        c.execute(
            "UPDATE users SET username = ?, nama = ?, updated_at = ?, updated_by = ? WHERE id = ?",
            (new_uname, new_canonical_name, now_str, user.get("username", "system"), pseudo["id"]),
        )

        c.execute(
            "UPDATE users SET role = ?, updated_at = ?, updated_by = ? WHERE role = ?",
            (new_canonical_name, now_str, user.get("username", "system"), name),
        )
        users_affected = c.rowcount

        write_audit(
            c, table="users", record_id=pseudo["id"], action="UPDATE",
            old_value={"name": name, "username": pseudo["username"]},
            new_value={"name": new_canonical_name, "username": new_uname, "users_affected": users_affected, "event": "TEMPLATE_RENAME"},
            user=user.get("username", "system"),
        )

        return {
            "ok": True,
            "message": f"Template '{name}' berhasil diubah namanya menjadi '{new_canonical_name}'.",
            "name": new_canonical_name,
            "users_affected": users_affected,
        }


@router.delete("/templates/{name}")
def delete_template(name: str, user: dict = Depends(get_current_user)):
    _require_reserved_role(user)
    from core.permissions import LOCKED_TEMPLATE, get_template_pseudo_user
    from core.audit_service import write_audit

    if name == LOCKED_TEMPLATE:
        raise HTTPException(403, f"Template '{LOCKED_TEMPLATE}' terkunci dan tidak dapat dihapus.")

    with db() as c:
        pseudo = get_template_pseudo_user(c, name)
        if not pseudo:
            raise HTTPException(404, f"Template '{name}' tidak ditemukan.")

        count_row = c.execute(
            "SELECT COUNT(*) as cnt FROM users WHERE role = ? AND username NOT LIKE 'TPL:%'",
            (name,),
        ).fetchone()
        u_count = count_row["cnt"] if count_row else 0
        if u_count > 0:
            raise HTTPException(
                409,
                f"Template '{name}' tidak dapat dihapus karena masih digunakan oleh {u_count} user. Pindahkan user terlebih dahulu."
            )

        pseudo_id = pseudo["id"]
        c.execute("DELETE FROM users WHERE id = ?", (pseudo_id,))

        write_audit(
            c, table="users", record_id=pseudo_id, action="DELETE",
            old_value={"name": name, "username": pseudo["username"]},
            new_value={"event": "TEMPLATE_DELETE"},
            user=user.get("username", "system"),
        )

        return {
            "ok": True,
            "message": f"Template '{name}' berhasil dihapus.",
        }


