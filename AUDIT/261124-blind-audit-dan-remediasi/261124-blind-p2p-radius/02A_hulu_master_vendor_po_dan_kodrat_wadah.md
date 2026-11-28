# LAPORAN PEMETAAN FASE 1 — HULU P2P: MASTER VENDOR, PURCHASE ORDER (PO), PO MATCHING, REALISASI RAB, DAN KODRAT WADAH DBV-87 (`02A`)

- **Cakupan:** Hulu P2P (`vendors`, `payment_terms`, `purchase_orders`, `purchase_order_lines`, `core/po_match_service.py`, serta rujukan aktif & DDL `vendor_bank_accounts`, `vendor_contracts`, `vendor_contract_billings`).
- **Sifat Audit:** Strict Read-Only (`mode=ro`, 0 mutasi kode/DB/konfigurasi, 0 pembacaan `*.md`/`docs/`/`tests/`/`audit_reports/` sebelumnya).
- **Target Database:** `dbx\coffee - REMBRANDT.db` (skema terkunci DBV-87).

---

## BAGIAN 1 — BUKTI KESELAMATAN AWAL

Pengecekan proses aktif (`python`/`py`/`node`/`uvicorn`/`vite`) dan hash SHA256 awal atas `dbx\coffee - REMBRANDT.db` sebelum observasi:

```powershell
PS> Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|py|node|uvicorn' -or $_.CommandLine -match 'uvicorn|main\.py|vite|rembrandt' } | Select-Object ProcessId, Name, CommandLine | Format-Table -AutoSize; (Get-FileHash -Path 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256).Hash

ProcessId Name           CommandLine                                                                                   
--------- ----           -----------                                                                                   
    20352 node.exe       "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__...
     1736 python.exe     C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravi...
    24708 node.exe       "C:\Program Files\nodejs\\node.exe"  "C:\Users\athia\AppData\Local\npm-cache\_npx\3dfbf5a9eea4a1b3\node_modules\.bin\\....
    20332 node.exe       "node"   "C:\Users\athia\AppData\Local\npm-cache\_npx\3dfbf5a9eea4a1b3\node_modules\.bin\\....
    22916 powershell.exe C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe -Command "try { $OutputEncoding =...


1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
```

- Tidak ada proses server `uvicorn`, `main.py`, maupun `vite` yang berjalan atau membuka `dbx\coffee - REMBRANDT.db`.
- SHA256 awal: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (100% identik dengan baseline).

---

## BAGIAN 2 — BEDAH MASTER VENDOR & TERMIN PEMBAYARAN (`routes/partner_api.py` & `core/models.py`)

### Kutipan Kode Verbatim

```sql
-- migrations/runner.py:476-511
    CREATE TABLE IF NOT EXISTS payment_terms (
        kode              TEXT PRIMARY KEY NOT NULL,
        hari_jatuh_tempo  INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL
    );

    CREATE TABLE IF NOT EXISTS vendors (
        kode           TEXT PRIMARY KEY NOT NULL,
        nama           TEXT NOT NULL,
        kontak_nama    TEXT DEFAULT '',
        kontak_jabatan TEXT DEFAULT '',
        alamat         TEXT DEFAULT '',
        kota           TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        provinsi       TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        kode_pos       TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        npwp           TEXT DEFAULT '',
        no_telp        TEXT DEFAULT '',
        email          TEXT DEFAULT '',
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        nominal_limit_kredit INTEGER DEFAULT 0,
        bank_nama      TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_rekening  TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_atas_nama TEXT DEFAULT '', -- TO BE DEPRECATED
        default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        is_pkp         INTEGER NOT NULL DEFAULT 0,
        default_wht_jenis TEXT DEFAULT '',
        is_active      INTEGER NOT NULL DEFAULT 1,
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by     TEXT DEFAULT 'system',
        updated_at     TEXT DEFAULT NULL,
        updated_by     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );
```

```python
# core/models.py:66-104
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
```

```python
# routes/partner_api.py:31-230
def sv(v, default=""):
    return str(v).strip() if v is not None else default

def fv(v, default=0.0):
    try: return float(v)
    except: return default

class PaymentTermBody(BaseModel):
    kode: str
    hari_jatuh_tempo: int = 0

DEFAULT_PAYMENT_TERMS = [
    ("COD", 0),
    ("NET 7", 7),
    ("NET 14", 14),
    ("NET 30", 30),
    ("NET 45", 45),
    ("NET 60", 60),
    ("NET 90", 90),
]

# ── PAYMENT TERMS ─────────────────────────────────────────────────────────────

@router.get("/payment-terms")
def get_payment_terms():
    with db() as c:
        terms = rows(c.execute("SELECT kode, hari_jatuh_tempo FROM payment_terms ORDER BY hari_jatuh_tempo").fetchall())
        if not terms:
            for kode, hari in DEFAULT_PAYMENT_TERMS:
                c.execute("INSERT OR IGNORE INTO payment_terms (kode, hari_jatuh_tempo) VALUES (?, ?)", (kode, hari))
            terms = rows(c.execute("SELECT kode, hari_jatuh_tempo FROM payment_terms ORDER BY hari_jatuh_tempo").fetchall())
        return terms

@router.post("/payment-terms")
def create_payment_term(body: PaymentTermBody, user: dict = Depends(get_current_user)):
    kode = body.kode.strip().upper()
    if not kode:
        raise HTTPException(status_code=400, detail="Kode termin pembayaran wajib diisi")
    if body.hari_jatuh_tempo < 0:
        raise HTTPException(status_code=400, detail="Hari jatuh tempo tidak boleh negatif")
    actor = (user or {}).get("username", "system")
    with db() as c:
        assert_head_branch(c, "Termin Pembayaran")
        existing = c.execute("SELECT kode FROM payment_terms WHERE kode = ?", (kode,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Termin '{kode}' sudah terdaftar")
        c.execute("INSERT INTO payment_terms (kode, hari_jatuh_tempo) VALUES (?, ?)", (kode, body.hari_jatuh_tempo))
        write_audit(
            c,
            "payment_terms",
            kode,
            "INSERT",
            None,
            {"kode": kode, "hari_jatuh_tempo": body.hari_jatuh_tempo},
            actor,
        )
    return {"status": "ok", "kode": kode, "hari_jatuh_tempo": body.hari_jatuh_tempo}

# ── VENDORS ───────────────────────────────────────────────────────────────────

@router.get("/vendors")
def get_vendors(
    q: str = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        query = "SELECT * FROM vendors WHERE is_active=1"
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
            if not validate_kode_format(c, 'vendor', b.kode):
                raise HTTPException(400, f"Format kode '{b.kode}' tidak sesuai aturan penomoran vendor.")
            # [REFACTOR] Rely on Pydantic VendorBody for uppercase
            kode = b.kode
        else:
            kode = generate_kode(c, 'vendor', b.nama)
        
        if b.npwp and not is_valid_npwp(b.npwp):
            raise HTTPException(
                400,
                "Format NPWP/NIK tidak valid. Harus 15 digit (format lama) atau 16 digit (format baru/NIK)."
            )

        try:
            c.execute(
                "INSERT INTO vendors(kode,nama,kontak_nama,kontak_jabatan,npwp,no_telp,email,alamat,kota,provinsi,kode_pos, "
                "bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,payment_term_kode,nominal_limit_kredit,is_pkp,default_wht_jenis,branch_id,anchor_1,anchor_2) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (kode, b.nama, b.kontak_nama, b.kontak_jabatan, b.npwp, b.no_telp, b.email, b.alamat, b.kota, b.provinsi, b.kode_pos,
                 b.bank_nama, b.bank_rekening, b.bank_atas_nama, b.default_coa_kode, b.payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, current_branch, b.anchor_1, b.anchor_2)
            )
            new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode.upper(),)).fetchone())
            write_audit(c, 'vendors', kode.upper(), 'INSERT', None, new_data, user.get('username', 'system'))
        except c.integrity_error():
            raise HTTPException(400, f"Kode vendor '{kode}' sudah ada.")
        except Exception as e:
            _log.error("Unhandled exception", exc_info=True)
            raise HTTPException(500, f"Terjadi kesalahan saat menyimpan data: {e}")
    return {"ok": True, "kode": kode}

@router.put("/vendors/{kode}")
def put_vendor(kode: str, b: VendorBody, user: dict = Depends(get_current_user)):
    now = get_current_time_str()
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat diubah di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        old_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode.upper(),)).fetchone())
        if b.npwp and not is_valid_npwp(b.npwp):
            raise HTTPException(
                400,
                "Format NPWP/NIK tidak valid. Harus 15 digit (format lama) atau 16 digit (format baru/NIK)."
            )
        c.execute(
            "UPDATE vendors SET nama=?,kontak_nama=?,kontak_jabatan=?,npwp=?,no_telp=?,email=?,alamat=?,kota=?,provinsi=?,kode_pos=?, "
            "bank_nama=?,bank_rekening=?,bank_atas_nama=?,default_coa_kode=?,payment_term_kode=?,nominal_limit_kredit=?,is_pkp=?,default_wht_jenis=?,updated_at=?,updated_by=?,anchor_1=?,anchor_2=? WHERE kode=?",
            (b.nama, b.kontak_nama, b.kontak_jabatan, b.npwp, b.no_telp, b.email, b.alamat, b.kota, b.provinsi, b.kode_pos,
             b.bank_nama, b.bank_rekening, b.bank_atas_nama, b.default_coa_kode, b.payment_term_kode, to_sen(b.nominal_limit_kredit), b.is_pkp, b.default_wht_jenis, now, user.get('username', 'system'), b.anchor_1, b.anchor_2, kode.upper())
        )
        new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode.upper(),)).fetchone())
        write_audit(c, 'vendors', kode.upper(), 'UPDATE', old_data, new_data, user.get('username', 'system'))
    return {"ok": True}

@router.delete("/vendors/{kode}")
def del_vendor(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat dihapus di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        kode_upper = kode.upper()
        old_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.vendor_kode=? AND jh.is_void=0", (kode_upper,))
        n_kb  = _scalar(c, "SELECT COUNT(*) FROM kasbon WHERE vendor_kode=?", (kode_upper,))
        n_pi  = _scalar(c, "SELECT COUNT(*) FROM purchase_invoices WHERE vendor_kode=?", (kode_upper,))
        n_po  = _scalar(c, "SELECT COUNT(*) FROM purchase_orders WHERE vendor_kode=?", (kode_upper,))
        n_bs  = _scalar(c, "SELECT COUNT(*) FROM bank_statement_lines WHERE vendor_kode=?", (kode_upper,))
        msgs = []
        if n_jnl: msgs.append(f"{n_jnl} transaksi GL")
        if n_kb:  msgs.append(f"{n_kb} kasbon aktif")
        if n_pi:  msgs.append(f"{n_pi} purchase invoice")
        if n_po:  msgs.append(f"{n_po} purchase order")
        if n_bs:  msgs.append(f"{n_bs} mutasi bank")
        if msgs:
            raise HTTPException(400, f"Vendor '{kode_upper}' masih digunakan di: {', '.join(msgs)}. Tidak bisa dihapus.")
        c.execute("UPDATE vendors SET is_active=0 WHERE kode=?", (kode_upper,))
        new_data = row(c.execute("SELECT * FROM vendors WHERE kode=?", (kode_upper,)).fetchone())
        write_audit(c, 'vendors', kode_upper, 'UPDATE', old_data, new_data, user.get('username', 'system'))
    return {"ok": True}

@router.get("/vendors/{kode}/precheck")
def precheck_vendor(kode: str):
    kode_upper = kode.upper()
    with db() as c:
        n_jnl = _scalar(c, "SELECT COUNT(*) FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode WHERE jl.vendor_kode=? AND jh.is_void=0", (kode_upper,))
        n_kb  = _scalar(c, "SELECT COUNT(*) FROM kasbon WHERE vendor_kode=?", (kode_upper,))
        n_pi  = _scalar(c, "SELECT COUNT(*) FROM purchase_invoices WHERE vendor_kode=?", (kode_upper,))
        n_po  = _scalar(c, "SELECT COUNT(*) FROM purchase_orders WHERE vendor_kode=?", (kode_upper,))
        n_bs  = _scalar(c, "SELECT COUNT(*) FROM bank_statement_lines WHERE vendor_kode=?", (kode_upper,))
        can   = (n_jnl + n_kb + n_pi + n_po + n_bs) == 0
        return {
            "can_delete": can,
            "reason": "Vendor masih digunakan di transaksi." if not can else "",
            "impact": {"gl": n_jnl, "kasbon": n_kb, "purchase": n_pi, "po": n_po, "bank": n_bs}
        }
```

```python
# routes/partner_api.py:382-395
@router.get("/template-vendor")
def template_vendor():
    check_openpyxl()
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Vendor"
    sh(ws, 1, ["kode*","nama*","kontak_nama","kontak_jabatan","payment_term_kode","nominal_limit_kredit","npwp","no_telp","email","alamat","kota","provinsi","kode_pos","bank_nama","bank_rekening","bank_atas_nama","default_coa_kode","is_pkp (1/0)","default_wht_jenis"])
    contoh = [
        ["VDR-001","PT Sumber Material","Budi","Manager","NET30",50000000,"01.234.567.8-901.000","021-5551234","vendor@email.com","Jl. Industri No.1","Jakarta","DKI Jakarta","10110","BCA","1234567890","PT Sumber Material","",1,"PPh23"],
        ["VDR-002","CV Jasa Angkutan","Siti","Staff","","", "","0812-9999-0000","","Jakarta","","","","","","","",0,""],
    ]
    for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
    ws.freeze_panes = "A2"; aw(ws)
    info_sheet(wb, ["PETUNJUK IMPORT VENDOR","","* Kolom bertanda * wajib diisi",
        "• kode: unik (contoh: VDR-001)","• Kode yang sudah ada akan dilewati","• Hapus baris contoh sebelum import"])
    return buf_response(wb, "template_vendor.xlsx")
```

```python
# routes/partner_api.py:414-489
@router.post("/import-vendor")
async def import_vendor(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    check_openpyxl()
    content = await file.read()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
    except Exception as e:
        _log.error("Unhandled exception", exc_info=True)
        raise HTTPException(400, f"File tidak valid: {e}")
    result = {"imported": 0, "skipped": 0, "errors": []}
    now = get_current_time_str()
    with db() as c:
        # ==============================================================================
        # [CONSOLIDATED TO core.settings.assert_head_branch]
        # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
        # current_branch = get_current_branch_id(c)
        # if current_branch != get_head_branch_id(c):
        #     raise HTTPException(403, "Otorisasi ditolak. Vendor hanya dapat dibuat di Kantor Pusat.")
        # ==============================================================================
        current_branch = assert_head_branch(c, "Vendor")

        for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not r or not r[1]: continue
            kode = sv(r[0]); nama = sv(r[1])
            if not nama: result["skipped"] += 1; continue
            
            final_kode = kode if kode else generate_kode(c, 'vendor', nama)
            
            try:
                kontak_nama = sv(r[2]) if len(r) > 2 else ""
                kontak_jabatan = sv(r[3]) if len(r) > 3 else ""
                payment_term_kode = sv(r[4]) if len(r) > 4 else None
                if payment_term_kode == "": payment_term_kode = None
                
                lim_raw = r[5] if len(r) > 5 else 0
                lim_val = 0
                if lim_raw is not None and str(lim_raw).strip() != "":
                    try:
                        lim_val = to_sen(Decimal(str(lim_raw).replace(",", "").strip()))
                    except (InvalidOperation, ValueError, TypeError) as exc:
                        _log.warning("Baris %s import vendor: nominal_limit_kredit invalid (%r): %s", i, lim_raw, exc)
                        result["skipped"] += 1
                        result["errors"].append(f"Baris {i}: nominal_limit_kredit tidak valid ({lim_raw!r})")
                        continue
                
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
                default_coa_kode = (sv(r[16]) if len(r) > 16 else "") or None
                is_pkp = 1 if len(r) > 17 and str(r[17] or '').strip() in ('1', 'true', 'True', 'Ya', 'Y') else 0
                default_wht_jenis = sv(r[18]) if len(r) > 18 else ""
                
                c.execute(
                    "INSERT INTO vendors(kode,nama,kontak_nama,kontak_jabatan,payment_term_kode,nominal_limit_kredit,npwp,no_telp,email,alamat,kota,provinsi,kode_pos,bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,is_pkp,default_wht_jenis, "
                    "created_at, created_by, updated_at, updated_by, branch_id) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, "
                    "?,?,?,?,?) "
                    "ON CONFLICT(kode) DO NOTHING",
                    (final_kode, nama, kontak_nama, kontak_jabatan, payment_term_kode, lim_val, npwp, no_telp, email, alamat, kota, provinsi, kode_pos, bank_nama, bank_rekening, bank_atas_nama, default_coa_kode, is_pkp, default_wht_jenis,
                     now, "admin-import", now, "admin-import", current_branch)
                )
                if c.rowcount:
                    result["imported"] += 1
                else:
                    result["skipped"] += 1; result["errors"].append(f"Baris {i}: kode '{final_kode}' sudah ada")
            except Exception as e:
                _log.error("Unhandled exception", exc_info=True)
                result["skipped"] += 1; result["errors"].append(f"Baris {i}: {e}")
    return result
```

```python
# routes/partner_api.py:570-583
@router.get("/export-vendor")
def export_vendor():
    check_openpyxl()
    with db() as c:
        data = rows(c.execute("SELECT kode,nama,kontak_nama,kontak_jabatan,payment_term_kode,nominal_limit_kredit,npwp,no_telp,email,alamat,kota,provinsi,kode_pos,bank_nama,bank_rekening,bank_atas_nama,default_coa_kode,is_pkp,default_wht_jenis FROM vendors WHERE is_active=1 ORDER BY nama").fetchall())
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Vendor"
    sh(ws, 1, ["kode*","nama*","kontak_nama","kontak_jabatan","payment_term_kode","nominal_limit_kredit","npwp","no_telp","email","alamat","kota","provinsi","kode_pos","bank_nama","bank_rekening","bank_atas_nama","default_coa_kode","is_pkp","default_wht_jenis"])
    keys = ['kode','nama','kontak_nama','kontak_jabatan','payment_term_kode','nominal_limit_kredit','npwp','no_telp','email','alamat','kota','provinsi','kode_pos','bank_nama','bank_rekening','bank_atas_nama','default_coa_kode','is_pkp','default_wht_jenis']
    for i, r in enumerate(data, 2):
        if 'nominal_limit_kredit' in r:
            r['nominal_limit_kredit'] = float(from_sen(r['nominal_limit_kredit']))
        sd(ws, i, [r.get(k,'') for k in keys], alt=(i%2==0))
    aw(ws)
    return buf_response(wb, "data_vendor.xlsx")
```

### 1. Validasi Master & Atribut Pajak/Akuntansi

- **`npwp`:** Pada `post_vendor` (`routes/partner_api.py:133-137`) dan `put_vendor` (`routes/partner_api.py:169-173`), `npwp` hanya divalidasi bila terisi (`if b.npwp and not is_valid_npwp(b.npwp)`). Helper `is_valid_npwp` (`core/tax_helper.py:20-31`) mengizinkan 15 digit raw, format bertitik `XX.XXX.XXX.X-XXX.XXX`, 16 digit NIK, dan string kosong. Pengisian string all-zero seperti `'000000000000000'` lolos di master vendor, baru ditolak pada transaksi bila `npwp_vendor_required = 1` melalui `assert_partner_tax_compliance` (`core/settings.py:575-602`). Pada `import_vendor`, `is_valid_npwp` sama sekali tidak dipanggil.
- **`is_pkp`:** Bertipe `Optional[int] = 0` di `VendorBody` (`core/models.py:84`) tanpa `@field_validator` pembatas `0/1`, serta tidak mensyaratkan `npwp` terisi saat `is_pkp = 1`. Pada sisi pembelian (`routes/purchase_api.py:703, 2023`), `is_pkp` dipakai sebagai guard keras ketika tarif pajak memiliki `requires_pkp = 1`.
- **`default_wht_jenis`:** Di `VendorBody` (`core/models.py:85`) bertipe `Optional[str] = None` tanpa validasi terhadap `tax_jenis`. Di `PurchaseInvoicesPage.jsx:317-322` nilai ini dipakai sebagai auto-prefill pilihan PPh di UI faktur pembelian.
- **`default_coa_kode`:** Di `VendorBody` (`core/models.py:81, 94-97`), hanya string kosong `''` yang diubah ke `None`. Tidak ada validasi Python untuk memastikan `default_coa_kode` eksis, `is_active = 1`, dan `is_leaf = 1` (atau berposisi Hutang/Beban yang sah). Penjagaan hanya mengandalkan FK DDL `REFERENCES coa(kode) ON DELETE SET NULL` (`migrations/runner.py:499`). Pada `post_vendor`, pelanggaran FK akan masuk ke `except c.integrity_error(): raise HTTPException(400, f"Kode vendor '{kode}' sudah ada.")` (`routes/partner_api.py:148-149`), sehingga error FK `default_coa_kode` atau `payment_term_kode` disamarkan sebagai duplikat kode vendor. Pada `put_vendor`, tidak ada blok `try/except`, sehingga FK error memicu HTTP 500 mentah. Selain itu, hasil pemindaian lintas kode menunjukkan **`vendors.default_coa_kode` tidak pernah dibaca atau dipakai oleh modul `purchase_order_api.py` maupun `purchase_api.py`** (faktur pembelian menggunakan `resolve_inventory_item_coa` atau `akun_hutang` dari settings).
- **`payment_term_kode`:** Di `VendorBody` (`core/models.py:82, 94-97`), hanya string kosong `''` yang diubah ke `None`, mengandalkan FK DDL `REFERENCES payment_terms(kode)` (`migrations/runner.py:494`). Dipakai di `routes/purchase_api.py:619, 2084` (`calculate_due_date`) untuk mengisi otomatis `tanggal_jatuh` faktur pembelian bila kosong, serta di UI `PurchaseOrdersPage.jsx:312-325` dan `PurchaseInvoicesPage.jsx:296-300`.
- **`nominal_limit_kredit`:** Di `VendorBody` (`core/models.py:83, 99-104`) bertipe `Decimal` dengan default `from_sen(0)` (`Decimal('0.00')`), divalidasi non-negatif, dan disimpan via `to_sen(b.nominal_limit_kredit)` (`routes/partner_api.py:144, 178`). Saat dibaca di `get_vendors` (`routes/partner_api.py:110`) dan `export_vendor` (`routes/partner_api.py:580`), nilainya dikonversi ke `float(from_sen(nilai_sen))`. **Hasil pemindaian lintas kode (`routes/`, `core/`, `frontend-v2/src/`): `nominal_limit_kredit` tidak pernah diperiksa sebagai guard di PO (`purchase_order_api.py`), Faktur Pembelian (`purchase_api.py`), maupun `po_match_service.py` — murni kolom informasi/pajangan.**
- **Data Aktual DB Production (`mode=ro`, 17 baris `vendors` dan 7 baris `payment_terms`):**

```sql
-- Query 1:
SELECT kode, nama, npwp, is_pkp, default_wht_jenis, default_coa_kode, payment_term_kode, nominal_limit_kredit, bank_nama, bank_rekening, bank_atas_nama, is_active, branch_id FROM vendors ORDER BY kode;

-- Query 2:
SELECT * FROM payment_terms ORDER BY hari_jatuh_tempo;
```

Output mentah (`py -` URI `mode=ro`):
```text
=== VENDORS ===
{'kode': 'SUPRMB-ANU005', 'nama': 'ANUGERAH ABADI, TOKO BANGUNAN ', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': 'COD', 'nominal_limit_kredit': 0, 'bank_nama': 'BCA', 'bank_rekening': '7611470758', 'bank_atas_nama': 'BENEDIKTUS RICHIE WIJAYA', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-ASO013', 'nama': 'ASOKA PAINT', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-BIN017', 'nama': 'BINTANG INDAH BERSINAR', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-CAS006', 'nama': 'CASH - UMUM', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': 'COD', 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-GAD011', 'nama': 'GADING SERPONG JAYA, TB.', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-HAR012', 'nama': 'HARAPAN INDAH PERKAKAS', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-HID002', 'nama': 'HIDUP JAYA UTAMA', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-JAY015', 'nama': 'JAYA ABADI SUKSES SELALU, CV.', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-KAR004', 'nama': 'KARYA INDAH GIPSUM', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': 'COD', 'nominal_limit_kredit': 0, 'bank_nama': 'BCA', 'bank_rekening': '5475020984', 'bank_atas_nama': 'WIDODO', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-MIN007', 'nama': 'MINI MARKET - WARUNG ', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': 'COD', 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-RAP014', 'nama': 'RAPHITA TAMA', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-SIN009', 'nama': 'SINAR HIDAYAH, TOKO LISTRIK', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-SIN010', 'nama': 'SINAR TERANG, TB.', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-SUM008', 'nama': 'SUMBER SEJAHTERA, TOKO BAUT', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': 'COD', 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-TER001', 'nama': 'TERANG SINAR BAJA SENTOSA, TOKO BESI', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': 'BCA', 'bank_rekening': '8015579877', 'bank_atas_nama': 'SUSANTI VERONIKA', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-VAL003', 'nama': 'VALERIANA MULYANI KANALI *ROCKWOOL', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': 'BCA', 'bank_rekening': '2684141855', 'bank_atas_nama': 'VALERIANA MULYANI KANALI', 'is_active': 1, 'branch_id': 10000}
{'kode': 'SUPRMB-WIN016', 'nama': 'WINS ABADI', 'npwp': '', 'is_pkp': 0, 'default_wht_jenis': '', 'default_coa_kode': None, 'payment_term_kode': None, 'nominal_limit_kredit': 0, 'bank_nama': '', 'bank_rekening': '', 'bank_atas_nama': '', 'is_active': 1, 'branch_id': 10000}
=== PAYMENT_TERMS ===
{'kode': 'COD', 'hari_jatuh_tempo': 0, 'link_02': None}
{'kode': 'NET 7', 'hari_jatuh_tempo': 7, 'link_02': None}
{'kode': 'NET 14', 'hari_jatuh_tempo': 14, 'link_02': None}
{'kode': 'NET 30', 'hari_jatuh_tempo': 30, 'link_02': None}
{'kode': 'NET 45', 'hari_jatuh_tempo': 45, 'link_02': None}
{'kode': 'NET 60', 'hari_jatuh_tempo': 60, 'link_02': None}
{'kode': 'NET 90', 'hari_jatuh_tempo': 90, 'link_02': None}
```

Fakta DB aktual: seluruh 17 vendor bertumpu pada HQ `branch_id = 10000`, seluruhnya `is_pkp = 0`, `npwp = ''`, `default_wht_jenis = ''`, `default_coa_kode = None`, `nominal_limit_kredit = 0`; 5 vendor memakai `payment_term_kode = 'COD'` dan 12 vendor `None`; serta 4 vendor menyimpan nomor rekening pada kolom legacy `vendors.bank_*` sementara `vendor_bank_accounts` berisi `0` baris.

### 2. Siklus Hidup Master (Hard Delete vs Non-Aktif & Referential Integrity)

- **Soft-Deactivate, Bukan Hard Delete:** `del_vendor` (`routes/partner_api.py:211`) mengeksekusi `UPDATE vendors SET is_active=0 WHERE kode=?`, bukan `DELETE FROM vendors`.
- **Tabel yang Diperiksa vs Yang Terlewat:** `del_vendor` (`routes/partner_api.py:198-202`) dan `precheck_vendor` (`routes/partner_api.py:220-224`) hanya memeriksa 5 tabel:
  1. `journal_lines` (join `journal_header` dengan `jh.is_void=0`)
  2. `kasbon` (tanpa filter status/void)
  3. `purchase_invoices` (tanpa filter `status <> 'VOID'`)
  4. `purchase_orders` (tanpa filter `status <> 'VOID'`)
  5. `bank_statement_lines` (tanpa filter status)
  Tabel yang **TIDAK diperiksa** meski memiliki kolom/FK `vendor_kode` (`migrations/runner.py:709, 1692, 1826, 2831, 2875`):
  - `payment_out_header` (pembayaran/uang muka langsung ke vendor)
  - `bank_statements` (staging/posted statement ber-`vendor_kode`)
  - `vendor_contracts` dan `vendor_contract_billings` (keduanya ber-FK `ON DELETE RESTRICT`)
  - `vendor_bank_accounts` (tidak dibersihkan/dinonaktifkan karena endpoint melakukan soft-delete)
  Sebaliknya, pada `purchase_invoices` dan `purchase_orders`, karena tidak memfilter `status != 'VOID'`, vendor yang transaksinya sudah di-`VOID` semua tetap diblokir permanen dari penonaktifan.
- **Absence of Existence Check (`put_vendor` & `del_vendor`):** Baik `put_vendor` (`routes/partner_api.py:168-182`) maupun `del_vendor` (`routes/partner_api.py:197-214`) tidak memeriksa `if not old_data: raise HTTPException(404)`. Update/delete terhadap kode fiktif mengembalikan `{"ok": True}` dan menulis entri `audit_log` dengan `old_value=None, new_value=None`.
- **Human-Error Recovery & Time-Shift:**
  - **Tidak ada mekanisme reaktivasi vendor non-aktif:** `get_vendors` (`routes/partner_api.py:99`) selalu memfilter `WHERE is_active=1`, `VendorBody` tidak memiliki field `is_active`, `put_vendor` tidak memperbarui `is_active`, dan tidak ada endpoint reaktivasi di `partner_api.py`. Jika staf salah menekan "Nonaktifkan" pada vendor yang belum bertransaksi (`is_active=0`), vendor tersebut hilang permanen dari UI maupun API list, dan pembuatan ulang dengan kode sama ditolak `PRIMARY KEY` (`vendors.kode`).
  - **Time-Shift pada Edit Master (`put_vendor`):** Mengubah `is_pkp`, `npwp`, `payment_term_kode`, `default_coa_kode`, atau `default_wht_jenis` pada vendor yang sudah memiliki PO/Faktur berjalan diperbolehkan langsung tanpa lock atau peringatan. Faktur lama tidak ikut bermutasi nilainya karena PPN/PPh faktur tersimpan di `purchase_invoice_line_taxes`, **namun** `create_invoice` membaca `vendors.is_pkp`, `vendors.npwp`, dan `vendors.payment_term_kode` saat faktur baru dibuat (`routes/purchase_api.py:589, 619, 636, 703`), sehingga PO lama yang diterbitkan sebelum perubahan bisa ditagihkan dengan rezim pajak/termin baru tanpa peringatan drift.

### 3. Import/Export Excel & Portabilitas SQL

- **Non-Atomic Batch pada `import_vendor` (`routes/partner_api.py:425-489`):** Seluruh loop berada di dalam satu `with db() as c:`, namun tiap baris membungkus operasi dengan blok `try` dan `except Exception` yang hanya menambah `result["skipped"] += 1` dan `result["errors"]`. Akibatnya jika baris 2 valid dan baris 3 error (misal FK `payment_term_kode` atau `default_coa_kode` invalid), fungsi tidak melakukan `raise` sehingga `db()` mengeksekusi `conn.commit()` (`core/db_adapter.py:196`). Baris 2 tersimpan permanen (**partial commit**, tidak all-or-nothing). Selain itu, `final_kode = generate_kode(c, 'vendor', nama)` (`routes/partner_api.py:440`) sudah meng-increment `numbering_rules.current_sequence` sebelum `INSERT INTO vendors` dijalankan; jika `INSERT` gagal di blok `try`, counter sequence tetap naik dan ter-commit.
- **Lubang Validasi pada `import_vendor`:** Tidak memanggil `validate_kode_format`, tidak memanggil `is_valid_npwp`, tidak menormalisasi `kode` ke huruf besar (`kode = sv(r[0])` tanpa `.upper()`), tidak memvalidasi `nominal_limit_kredit >= 0` (`to_sen` menerima nilai negatif!), dan kode template contoh (`routes/partner_api.py:388`) mencontohkan `VDR-001` & `NET30` yang bertentangan dengan prefix pabrik `SUP` / `SUPRMB` serta master termin `NET 30` (dengan spasi).
- **Portabilitas SQL & Moneter:**
  - `get_payment_terms` (`routes/partner_api.py:60`) menggunakan `INSERT OR IGNORE INTO payment_terms` (sintaks spesifik SQLite, non-ANSI/non-PostgreSQL).
  - Seluruh query di `partner_api.py` memakai placeholder `?` (diterjemahkan oleh adapter `core/db_adapter.py`, namun bukan `:param` SQLAlchemy).
  - `get_vendors` (`routes/partner_api.py:110`) dan `export_vendor` (`routes/partner_api.py:580`) mengembalikan `float(from_sen(v['nominal_limit_kredit']))`.
- **Isolasi Cabang:** Seluruh operasi write (`create_payment_term`, `post_vendor`, `put_vendor`, `del_vendor`, `import_vendor`) dijaga oleh `assert_head_branch(c, domain)` (`core/settings.py:717-727`) yang menolak cabang non-HQ dengan HTTP 403. Operasi read (`get_payment_terms`, `get_vendors`, `precheck_vendor`, `export_vendor`) terbuka di semua node dan tidak memfilter `branch_id` karena master vendor & termin berlaku konsolidasi dari HQ.

---

## BAGIAN 3 — BEDAH PURCHASE ORDER (PO) & SIKLUS HIDUPNYA (`routes/purchase_order_api.py` & `routes/purchase_order_models.py`)

### Kutipan Kode Verbatim

```sql
-- migrations/runner.py:1536-1576
    CREATE TABLE IF NOT EXISTS purchase_orders (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        vendor_kode   TEXT NOT NULL REFERENCES vendors(kode),
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        tanggal_target_kirim TEXT DEFAULT '',
        alamat_pengiriman TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        total         INTEGER NOT NULL DEFAULT 0,
        status        TEXT DEFAULT 'DRAFT',
        keterangan    TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS purchase_order_lines (
        header_kode TEXT NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE,
        id          INTEGER NOT NULL,
        keterangan  TEXT DEFAULT '',
        harga       INTEGER DEFAULT 0,
        coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```

```python
# routes/purchase_order_models.py:1-76
from pydantic import BaseModel, field_validator
from typing import Optional, List
from decimal import Decimal

class PurchaseOrderLineModel(BaseModel):
    # Nomor baris disusun server saat baris disimpan (lihat enumerate di service).
    # Klien tidak perlu mengirim identitas penyimpanan untuk baris baru maupun edit.
    id: int = 0
    keterangan: str = ''
    harga: Decimal = Decimal('0.00')
    coa_kode: Optional[str] = None
    cost_center: Optional[str] = None
    inv_item_kode: Optional[str] = None
    lot_id: Optional[int] = None
    qty: Optional[float] = None
    satuan: Optional[str] = None
    rab_komponen_kode: Optional[str] = None
    rab_ref_meta: str = ''
    link_02: Optional[str] = None

    @field_validator('cost_center', 'coa_kode', 'inv_item_kode', 'rab_komponen_kode', 'link_02', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '' or v is None:
            return None
        return v

    @field_validator('qty', mode='before')
    @classmethod
    def clean_qty(cls, v):
        if v == '' or v is None:
            return None
        try:
            val = float(v)
            if val <= 0:
                raise ValueError("Kuantitas harus lebih besar dari 0.")
            return val
        except (ValueError, TypeError):
            raise ValueError("Kuantitas harus berupa angka valid lebih besar dari 0.")

    @field_validator('harga', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v < 0:
            raise ValueError("Harga tidak boleh negatif.")
        return v


class PurchaseOrderPayload(BaseModel):
    tanggal: str
    tanggal_jatuh: str = ''
    vendor_kode: str
    payment_term_kode: Optional[str] = None
    tanggal_target_kirim: str = ''
    alamat_pengiriman: str = ''
    cost_center: Optional[str] = None
    keterangan: str = ''
    link_01: Optional[str] = None
    link_02: Optional[str] = None
    anchor_1: Optional[str] = None
    anchor_2: Optional[str] = None
    lines: List[PurchaseOrderLineModel]

    @field_validator('cost_center', 'payment_term_kode', 'link_01', 'link_02', 'anchor_1', 'anchor_2', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '' or v is None:
            return None
        return v

    @field_validator('lines')
    @classmethod
    def validate_lines(cls, v):
        if not v:
            raise ValueError("Minimal 1 baris item harus diisi.")
        return v
```

```python
# routes/purchase_order_api.py:1-155
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# routes/purchase_order_api.py — Purchase Orders (PO-MATCH, DBV-84)

from core.time_helper import get_current_time_str, get_current_date_str
import io
import re
from typing import Optional, List
from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Header, Query, Response, Depends
from core.auth import get_current_user

from core.db_adapter import db, rows, row
from core.money import to_sen
from core.idempotency import ensure_idempotency
from core.utils import _scalar, check_period_lock
from core.numbering import generate_kode
from core.settings import get_current_branch_id, assert_active_cost_center
from core.pdf_generator import render_business_document
from core.audit_service import render_and_record_document, write_audit
from routes.purchase_order_models import PurchaseOrderPayload
from core.po_match_service import get_po_consumption, get_po_item_variance, get_variance_report  # [PO-MATCH F3]

router = APIRouter(prefix="/api", tags=["Purchase Orders"])

def generate_po_number(c, tanggal: str) -> str:
    return generate_kode(c, "purchase_order", transaction_date=tanggal)

@router.get("/purchase/orders")
def list_purchase_orders(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        query = """
            SELECT po.kode, po.tanggal, po.tanggal_jatuh, po.vendor_kode, v.nama as vendor_nama,
                   po.total, po.status, po.keterangan
            FROM purchase_orders po
            LEFT JOIN vendors v ON po.vendor_kode = v.kode
            WHERE po.branch_id = ?
        """
        params = [branch_id]
        
        if start_date and end_date:
            query += " AND po.tanggal BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        if vendor_kode:
            query += " AND po.vendor_kode = ?"
            params.append(vendor_kode)
        if status:
            query += " AND po.status = ?"
            params.append(status)
            
        query += " ORDER BY po.tanggal DESC, po.kode DESC LIMIT 500"
        return rows(c.execute(query, params).fetchall())

@router.get("/purchase/orders/{kode}")
def get_purchase_order(kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        # [PO-MATCH F3b] FIX pre-existing: pola lama `row(c.execute(...))`
        # tanpa .fetchone() membuat seluruh GET detail PO crash
        # ('_SQLiteAdapter' object is not subscriptable).
        h = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not h:
            raise HTTPException(404, "Purchase Order tidak ditemukan")

        h['vendor'] = row(c.execute("SELECT kode, nama FROM vendors WHERE kode=?", (h['vendor_kode'],)).fetchone())
        h['lines'] = rows(c.execute("SELECT * FROM purchase_order_lines WHERE header_kode=? ORDER BY id", (kode,)).fetchall())

        # [PO-MATCH F3] Konsumsi kumulatif, sisa per baris item, dan varian
        # qty/harga PO vs invoice yang merujuknya (LUNAK — informatif).
        h['po_consumption'] = get_po_consumption(c, kode)
        h['item_variance'] = get_po_item_variance(c, kode)
        return h

@router.post("/purchase/orders")
def create_purchase_order(
    payload: PurchaseOrderPayload,
    idempotency_key: Optional[str] = Header(None),
    user: Optional[dict] = Depends(get_current_user)
):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        def _create():
            check_period_lock(c, payload.tanggal)

            if payload.tanggal_jatuh and payload.tanggal_jatuh < payload.tanggal:
                raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal PO")

            vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode = ?", (payload.vendor_kode,)).fetchone())
            if not vnd:
                raise HTTPException(404, f"Vendor '{payload.vendor_kode}' tidak ditemukan")
            if vnd.get('is_active') == 0:
                raise HTTPException(400, f"Vendor '{payload.vendor_kode}' sudah tidak aktif")

            cost_centers_to_check = set()
            if payload.cost_center:
                cost_centers_to_check.add(payload.cost_center)
            for line in payload.lines:
                if line.cost_center:
                    cost_centers_to_check.add(line.cost_center)
            for cc_kode in cost_centers_to_check:
                # ==============================================================================
                # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
                # if not cc:
                #     raise HTTPException(404, f"Cost center '{cc_kode}' tidak ditemukan")
                # if cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0:
                #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi komitmen PO ditolak.")
                # ==============================================================================
                assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)

            po_kode = generate_po_number(c, payload.tanggal)
            total_sen = sum(int(round(to_sen(line.harga) * line.qty)) for line in payload.lines if line.qty)

            c.execute("""
                INSERT INTO purchase_orders (
                    kode, tanggal, tanggal_jatuh, vendor_kode, payment_term_kode,
                    tanggal_target_kirim, alamat_pengiriman, cost_center, total, status,
                    keterangan, branch_id, link_01, link_02, anchor_1, anchor_2
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'DRAFT', ?, ?, ?, ?, ?, ?)
            """, (
                po_kode, payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
                payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
                payload.keterangan, branch_id, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2
            ))

            for i, line in enumerate(payload.lines, start=1):
                c.execute("""
                    INSERT INTO purchase_order_lines (
                        header_kode, id, keterangan, harga, coa_kode, cost_center,
                        inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    po_kode, i, line.keterangan, to_sen(line.harga), line.coa_kode, line.cost_center,
                    line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
                    line.rab_ref_meta, line.link_02
                ))

            write_audit(c, table='purchase_orders', record_id=po_kode, action='INSERT', new_value={
                "kode": po_kode, "total": total_sen, "status": "DRAFT", "vendor_kode": payload.vendor_kode
            }, user=actor)

            return {"message": "Purchase Order berhasil dibuat", "kode": po_kode}

        return ensure_idempotency(c, idempotency_key, _create)
```

```python
# routes/purchase_order_api.py:156-428
@router.put("/purchase/orders/{kode}")
def update_purchase_order(
    kode: str,
    payload: PurchaseOrderPayload,
    user: Optional[dict] = Depends(get_current_user)
):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, "PO tidak ditemukan")
        if po['status'] != 'DRAFT':
            raise HTTPException(400, "Hanya PO dengan status DRAFT yang bisa diubah")

        check_period_lock(c, po['tanggal'])
        if payload.tanggal != po['tanggal']:
            check_period_lock(c, payload.tanggal)

        if payload.tanggal_jatuh and payload.tanggal_jatuh < payload.tanggal:
            raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal PO")

        vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode = ?", (payload.vendor_kode,)).fetchone())
        if not vnd:
            raise HTTPException(404, f"Vendor '{payload.vendor_kode}' tidak ditemukan")
        if vnd.get('is_active') == 0:
            raise HTTPException(400, f"Vendor '{payload.vendor_kode}' sudah tidak aktif")

        cost_centers_to_check = set()
        if payload.cost_center:
            cost_centers_to_check.add(payload.cost_center)
        for line in payload.lines:
            if line.cost_center:
                cost_centers_to_check.add(line.cost_center)
        for cc_kode in cost_centers_to_check:
            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_active_cost_center]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
            # if not cc:
            #     raise HTTPException(404, f"Cost center '{cc_kode}' tidak ditemukan")
            # if cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0:
            #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi komitmen PO ditolak.")
            # ==============================================================================
            assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)

        total_sen = sum(int(round(to_sen(line.harga) * line.qty)) for line in payload.lines if line.qty)

        c.execute("""
            UPDATE purchase_orders SET
                tanggal=?, tanggal_jatuh=?, vendor_kode=?, payment_term_kode=?,
                tanggal_target_kirim=?, alamat_pengiriman=?, cost_center=?, total=?,
                keterangan=?, link_01=?, link_02=?, anchor_1=?, anchor_2=?
            WHERE kode=? AND branch_id=? AND status='DRAFT'
        """, (
            payload.tanggal, payload.tanggal_jatuh, payload.vendor_kode, payload.payment_term_kode,
            payload.tanggal_target_kirim, payload.alamat_pengiriman, payload.cost_center, total_sen,
            payload.keterangan, payload.link_01, payload.link_02, payload.anchor_1, payload.anchor_2,
            kode, branch_id
        ))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")

        c.execute("DELETE FROM purchase_order_lines WHERE header_kode=?", (kode,))
        for i, line in enumerate(payload.lines, start=1):
            c.execute("""
                INSERT INTO purchase_order_lines (
                    header_kode, id, keterangan, harga, coa_kode, cost_center,
                    inv_item_kode, lot_id, qty, satuan, rab_komponen_kode, rab_ref_meta, link_02
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                kode, i, line.keterangan, to_sen(line.harga), line.coa_kode, line.cost_center,
                line.inv_item_kode, line.lot_id, line.qty, line.satuan, line.rab_komponen_kode,
                line.rab_ref_meta, line.link_02
            ))

        write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={
            "kode": kode, "total": total_sen, "status": "DRAFT", "vendor_kode": payload.vendor_kode
        }, user=actor)

        return {"message": "Purchase Order berhasil diubah"}

@router.delete("/purchase/orders/{kode}")
def delete_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, "PO tidak ditemukan")
        if po['status'] != 'DRAFT':
            raise HTTPException(400, "Hanya PO dengan status DRAFT yang bisa dihapus")

        # Catatan: Dokumen DRAFT yang belum posted tidak mempengaruhi buku besar / GL.
        # Bebas dari period lock agar tidak menyandera pembatalan draf kerja pengguna.

        c.execute("DELETE FROM purchase_order_lines WHERE header_kode=?", (kode,))
        c.execute("DELETE FROM purchase_orders WHERE kode=? AND branch_id=? AND status='DRAFT'", (kode, branch_id))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")
        write_audit(c, table='purchase_orders', record_id=kode, action='DELETE', old_value=po, user=actor)
        return {"message": "Purchase Order berhasil dihapus"}

@router.post("/purchase/orders/{kode}/post")
def post_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, "PO tidak ditemukan")
        if po['status'] != 'DRAFT':
            raise HTTPException(400, "PO sudah di-post atau dibatalkan")

        check_period_lock(c, po['tanggal'])

        # Validasi vendor tetap aktif saat dokumen di-post
        vnd = row(c.execute("SELECT kode, is_active FROM vendors WHERE kode=?", (po['vendor_kode'],)).fetchone())
        if not vnd or vnd.get('is_active') == 0:
            raise HTTPException(400, f"Vendor '{po['vendor_kode']}' tidak ditemukan atau sudah tidak aktif")

        # Note: Purchase Orders DO NOT produce accounting journals. They are strictly commitments.
        c.execute("UPDATE purchase_orders SET status='OUTSTANDING' WHERE kode=? AND branch_id=? AND status='DRAFT'", (kode, branch_id))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah diposting atau berubah status secara konkuren.")
        write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={"status": "OUTSTANDING"}, user=actor)
        return {"message": "Purchase Order berhasil di-post"}

@router.post("/purchase/orders/{kode}/void")
def void_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):
    with db() as c:
        actor = user.get("username") if isinstance(user, dict) else "system"
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"po:{kode}")
        po = row(c.execute("SELECT * FROM purchase_orders WHERE kode=? AND branch_id=?", (kode, branch_id)).fetchone())
        if not po:
            raise HTTPException(404, "PO tidak ditemukan")
        if po['status'] == 'VOID':
            raise HTTPException(400, "PO sudah dibatalkan")
        if po['status'] in ('PARTIAL', 'CLOSED'):
            raise HTTPException(400, "PO yang sudah memiliki invoice aktif tidak dapat dibatalkan. Void invoice terlebih dahulu.")

        check_period_lock(c, po['tanggal'])
        c.execute("UPDATE purchase_orders SET status='VOID' WHERE kode=? AND branch_id=? AND status != 'VOID'", (kode, branch_id))
        if c.rowcount != 1:
            raise HTTPException(409, f"PO '{kode}' sudah dibatalkan secara konkuren.")
        write_audit(c, table='purchase_orders', record_id=kode, action='UPDATE', old_value=po, new_value={"status": "VOID"}, user=actor)
        return {"message": "Purchase Order berhasil dibatalkan"}

def _po_voucher_context(c, branch_id: int, kode: str) -> dict:
    po = row(c.execute("""
        SELECT po.*, v.nama as vendor_nama, v.alamat as vendor_alamat
        FROM purchase_orders po
        LEFT JOIN vendors v ON po.vendor_kode = v.kode
        WHERE po.kode=? AND po.branch_id=?
    """, (kode, branch_id)).fetchone())
    if not po:
        raise HTTPException(404, "Purchase Order tidak ditemukan")

    lines = rows(c.execute("""
        SELECT pol.*, i.nama as item_nama
        FROM purchase_order_lines pol
        LEFT JOIN inv_items i ON pol.inv_item_kode = i.kode
        WHERE pol.header_kode=? ORDER BY pol.id
    """, (kode,)).fetchall())

    branch = row(c.execute("SELECT nama, alamat, kota, telp, hp FROM branches WHERE branch_id=? AND is_active=1", (branch_id,)).fetchone())

    po_rows = []
    for line in lines:
        harga_sen = int(line.get("harga") or 0)
        qty_val = float(line.get("qty") or 0)
        line_total_sen = int(round(harga_sen * qty_val))
        po_rows.append({
            "item": line.get("item_nama") or line.get("keterangan"),
            "qty": f"{line.get('qty') or ''} {line.get('satuan') or ''}",
            "harga": harga_sen,
            "total": line_total_sen
        })

    context = {
        "branch": {
            "name": branch["nama"] if branch else "",
            "address": branch["alamat"] if branch else "",
            "contact": branch["telp"] if branch else "",
        },
        "document": {
            "type": "PURCHASE_ORDER",
            "title": "Purchase Order",
            "number": po["kode"],
            "date": po["tanggal"],
            "status": po["status"],
            "metadata": [
                {"label": "Vendor", "value": po.get("vendor_nama") or "-"},
                {"label": "Jatuh Tempo", "value": po.get("tanggal_jatuh") or "-"},
            ],
            "compact": False,
        },
        "columns": [
            {"key": "item", "label": "Item / Deskripsi"},
            {"key": "qty", "label": "Qty", "align": "center"},
            {"key": "harga", "label": "Harga Satuan", "kind": "money", "align": "right"},
            {"key": "total", "label": "Total", "kind": "money", "align": "right"},
        ],
        "rows": po_rows,
        "totals": [
            {"label": "Total Amount", "value": int(po["total"] or 0), "kind": "money"}
        ],
        "total_sen": int(po["total"] or 0),
        "notes": po.get("keterangan") or "",
        "signatures": [
            {"role": "Dibuat Oleh", "label": "Dibuat Oleh", "name": po.get("created_by", "")},
            {"role": "Disetujui Oleh", "label": "Disetujui Oleh", "name": ""}
        ],
        "generated_at": get_current_time_str(),
        "generated_by": "",
    }
    return context

@router.get("/purchase/orders/{kode}/po-preview")
def preview_po_pdf(kode: str):
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _po_voucher_context(c, branch_id, kode)
        rendered = render_business_document(context, output_format="PDF", preview=True, copy_no=0)
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'inline; filename="PO-{kode}-preview.pdf"',
            "X-Renderer-Version": rendered.renderer_version,
        },
    )

@router.post("/purchase/orders/{kode}/po-print")
def print_po_pdf(kode: str, user: dict = Depends(get_current_user)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        context = _po_voucher_context(c, branch_id, kode)
        context["generated_by"] = user["username"]
        
        rendered = render_and_record_document(
            c,
            source_table="purchase_orders",
            doc_id=kode,
            branch_id=branch_id,
            user_id=user["username"],
            context=context,
            output_format="PDF"
        )
    return Response(
        content=rendered.content,
        media_type=rendered.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="PO-{kode}.pdf"',
            "X-Renderer-Version": rendered.renderer_version,
        },
    )


# ── [PO-MATCH F3] LAPORAN REALISASI TIGA-TINGKAT: RAB → PO → Invoice ─────────
# LUNAK: tidak ada penolakan — semua deviasi ekonomi dilaporkan apa adanya
# (filosofi "report the drift, don't block" milik pemilik).
@router.get("/purchase/reports/rab-realization")
def get_rab_realization_report(project_kode: str = Query(...)):
    with db() as c:
        try:
            return get_variance_report(c, project_kode)
        except ValueError as ve:
            raise HTTPException(404, str(ve))
```

```python
# core/pdf_generator.py:18
_DOCUMENT_STATUSES = frozenset({"DRAFT", "POSTED", "VOID"})
```

```python
# core/pdf_generator.py:134-150
def prepare_document_context(
    context: dict[str, Any], *, preview: bool, copy_no: int
) -> dict[str, Any]:
    if not isinstance(copy_no, int) or isinstance(copy_no, bool) or copy_no < 0:
        raise DocumentRenderError("copy_no must be a non-negative integer")
    branch = _required_mapping(context.get("branch"), ("name",), "branch")
    document = _required_mapping(
        context.get("document"),
        ("type", "title", "number", "date", "status"),
        "document",
    )
    status = str(document["status"]).upper()
    if status not in _DOCUMENT_STATUSES:
        raise DocumentRenderError("document.status must be DRAFT, POSTED, or VOID")
    if not preview and copy_no < 1:
        raise DocumentRenderError("committed render requires copy_no >= 1")
```

```python
# core/audit_service.py:131-143
def render_and_record_document(
    c,
    *,
    source_table: str,
    document_type: str,
    document_kode: str,
    branch_id: int,
    printed_by: str,
    render_callback,
    output_format: str = "PDF",
    metadata: dict | None = None,
):
    """Lock a copy number, render it, then persist audit only after success."""
```

### 1. Struktur Harga, Kuantitas & Presisi Moneter

- **Validasi Input `harga` & `qty` (`routes/purchase_order_models.py:10, 15, 28-46`):**
  - `harga: Decimal = Decimal('0.00')` dengan validator `v < 0` -> raise `ValueError`. Artinya **harga = 0 diperbolehkan** di backend, meskipun frontend (`PurchaseOrdersPage.jsx:477`) menolak `harga <= 0`.
  - `qty: Optional[float] = None`. Jika `qty` dikirim `<= 0` atau non-angka, validator menolak. Namun jika `qty` tidak dikirim atau `""` atau `None`, `clean_qty` mengembalikan `None` (lolos!). Di `create_purchase_order` (`routes/purchase_order_api.py:122`) dan `update_purchase_order` (`routes/purchase_order_api.py:203`), baris dengan `qty = None` menghasilkan kontribusi `0` terhadap `total_sen` (`if line.qty`) dan disimpan sebagai `qty = NULL` di `purchase_order_lines`.
- **Kalkulasi Float vs Decimal & Risiko Pembulatan 1 Sen:**
  - Saat `create_purchase_order` (`line 122`) dan `update_purchase_order` (`line 203`): `total_sen = sum(int(round(to_sen(line.harga) * line.qty)) for line in payload.lines if line.qty)`. Di sini `to_sen(line.harga)` adalah `int` sen (`ROUND_HALF_UP`), tetapi dikalikan `line.qty` (`float` IEEE-754) dan dibulatkan dengan built-in Python `round()` (**Round-Half-to-Even**, bukan `ROUND_HALF_UP` dari `core/money.py:86-96` `multiply_money`)! Contoh pembuktian Python: untuk `harga = Rp 333,31` (`33331` sen) dan `qty = 1.5`, `round(33331 * 1.5)` = `49996`, sedangkan `Decimal` `ROUND_HALF_UP` = `49997` (selisih 1 sen).
  - Saat edit di UI (`frontend-v2/src/pages/PurchaseOrdersPage.jsx:401, 505`), harga sen dibagi `100` (`String(l.harga / 100)`), lalu dikirim kembali via `parseFloat(l.harga) || 0` yang bisa mengalami deviasi biner JS float sebelum masuk ke `Decimal` Pydantic.
  - Lebih parah di sisi pembacaan/agregasi (`core/po_match_service.py:177, 190` & `357`): SQL mengeksekusi `SUM(pol.harga * pol.qty)` (bertipe `REAL` karena `pol.qty` bertipe `REAL`), lalu di Python di-cast dengan `int(d['nilai_po'] or 0)` — **truncation (membuang pecahan sen)** alih-alih pembulatan! Untuk `harga = Rp 333,33` (`33333` sen) dan `qty = 1.5`: `purchase_orders.total` = `50000` sen, sementara `get_po_consumption` menghasilkan `nilai_po` = `int(49999.5)` = `49999` sen (selisih 1 sen antara header PO dan summary line item PO!).
- **Diskrepansi `purchase_orders.total` vs `purchase_order_lines`:** Selain kasus `int(SUM(pol.harga * pol.qty))` di atas, setiap baris hanya menyimpan `harga` dan `qty` tanpa kolom `subtotal_sen` di `purchase_order_lines`, sehingga jika suatu hari `total` header dibanding ulang via SQL `pol.harga * pol.qty`, pembulatan per baris bisa bergeser.
- **Tidak Mendukung PPN, PPh, maupun Diskon:** Baik tabel `purchase_orders` / `purchase_order_lines` maupun `PurchaseOrderPayload` / `PurchaseOrderLineModel` **tidak memiliki** kolom diskon, PPN, PB1, atau PPh. Nilai PO murni bruto/DPP sebelum pajak & diskon. Dampaknya ketika dibandingkan dengan faktur pembelian (`purchase_invoices.total` yang merupakan `dpp_net + PPN + PB1 - PPh`): `get_po_consumption` (`core/po_match_service.py:217-226`) menjumlah `pi.total` (sudah termasuk PPN/potongan PPh!) dan membandingkannya dengan `po.total` (murni DPP sebelum pajak!) di `sync_po_status` (`line 263`). Akibatnya faktur PPN 11% dapat membuat `total_ditagih >= total_po` dan menutup PO (`CLOSED`) **sebelum** seluruh barang DPP selesai dikirim/ditagih!
- **Cacat Fatal pada `preview_po_pdf` & `print_po_pdf` (`routes/purchase_order_api.py:308-416`):**
  1. `_po_voucher_context` (`line 350`) memasukkan `"status": po["status"]` mentah. Namun `prepare_document_context` (`core/pdf_generator.py:18, 145-147`) membatasi status hanya `{"DRAFT", "POSTED", "VOID"}`. Akibatnya, **setiap PO yang sudah di-POST (`OUTSTANDING`, `OPEN`, `PARTIAL`, `CLOSED`) akan gagal 100% saat Preview PDF** (`DocumentRenderError: document.status must be DRAFT, POSTED, or VOID`).
  2. `print_po_pdf` (`lines 400-408`) memanggil `render_and_record_document` dengan argumen yang salah total (`doc_id`, `user_id`, `context` — padahal signature di `core/audit_service.py:131-142` meminta `document_type`, `document_kode`, `printed_by`, `render_callback`), dan langsung mengakses `rendered.content` padahal `render_and_record_document` mengembalikan tuple `(rendered, audit)`. Jadi endpoint `POST /purchase/orders/{kode}/po-print` **selalu crash `TypeError` untuk semua status PO**.
  3. Di `_po_voucher_context` (`line 370`), penanda tangan `"Dibuat Oleh"` membaca `po.get("created_by", "")`, tetapi `create_purchase_order` (`lines 124-134`) tidak pernah menyisipkan `created_by` sehingga di DB nilainya selalu `'system'`.

### 2. State Machine PO & Guard Period Lock / Idempotency / Concurrency

- **Transisi Status PO:**
  - `POST /purchase/orders` -> `DRAFT` (`routes/purchase_order_api.py:129`)
  - `PUT /purchase/orders/{kode}` -> hanya jika `status == 'DRAFT'` (`line 169`), guarded `WHERE status='DRAFT'` + `c.lock_transaction_key(f"po:{kode}")` (`lines 165, 210, 217-218`)
  - `DELETE /purchase/orders/{kode}` -> hard delete `purchase_order_lines` & `purchase_orders` hanya jika `status == 'DRAFT'` (`lines 248, 254-257`)
  - `POST /purchase/orders/{kode}/post` -> `DRAFT -> OUTSTANDING` (`line 281`)
  - `sync_po_status` (dipanggil dari `create_invoice` dan `void_purchase_invoice`, `routes/purchase_api.py:1035, 1192`) -> mengubah `OUTSTANDING` menjadi `OPEN` (jika konsumsi 0), `PARTIAL`, atau `CLOSED` (`core/po_match_service.py:252-277`)
  - `POST /purchase/orders/{kode}/void` -> `-> VOID`, hanya jika `status != 'VOID'` dan `status not in ('PARTIAL', 'CLOSED')` (`routes/purchase_order_api.py:296-302`). Perhatikan: `DRAFT`, `OUTSTANDING`, dan `OPEN` semua diizinkan untuk di-`VOID`!
- **`idempotency_key`:** `create_purchase_order` menerima `idempotency_key: Optional[str] = Header(None)` (`line 85`) dan **benar-benar memanggil** `ensure_idempotency(c, idempotency_key, _create)` (`line 154`) dengan lock di `idempotency_keys`. (Catatan minor: tanpa `alias="Idempotency-Key"` tidak masalah di FastAPI karena `convert_underscores=True` by default, sehingga header `Idempotency-Key` tetap terikat.)
- **`check_period_lock`:**
  - `create_purchase_order`: memanggil `check_period_lock(c, payload.tanggal)` (`line 92`).
  - `update_purchase_order`: memanggil `check_period_lock` untuk tanggal lama dan tanggal baru (`lines 172-174`).
  - `delete_purchase_order`: **TIDAK memanggil `check_period_lock`** (`lines 251-252` sengaja membebaskan `DRAFT` agar tidak tersandera kunci periode).
  - `post_purchase_order`: memanggil `check_period_lock(c, po['tanggal'])` (`line 273`).
  - `void_purchase_order`: memanggil `check_period_lock(c, po['tanggal'])` (`line 301`). Akibatnya, PO yang dibuat di periode yang kini berstatus `LOCKED` tidak bisa di-`POST` maupun di-`VOID`, dan tidak bisa di-`PUT`.
- **Validasi Relasi pada `create_purchase_order` & `update_purchase_order`:**
  - `vendor_kode`: diperiksa eksis & `is_active != 0` (`lines 97-101, 179-183`). Juga diperiksa ulang saat `post_purchase_order` (`lines 276-278`).
  - `cost_center`: header & seluruh baris diperiksa via `assert_active_cost_center(c, cc_kode, context="Transaksi komitmen PO ditolak.", require_exists=True, missing_status_code=404)` (`lines 109-119, 191-201`).
  - `coa_kode`: **TIDAK divalidasi** di kode Python (tidak ada cek `coa` ada/aktif/`is_leaf=1`). Jika kode salah, FK DDL `ON DELETE SET NULL` memicu `IntegrityError` -> HTTP 500.
  - `inv_item_kode`: **TIDAK divalidasi** di kode Python (tidak ada cek `inv_items` ada/`is_active=1`).
  - `rab_komponen_kode`: **TIDAK divalidasi** di kode Python (tidak ada cek apakah komponen RAB milik `cost_center`/proyek yang dipilih atau versi `APPROVED`).
  - `payment_term_kode`: **TIDAK divalidasi** di kode Python dan **tidak dipakai** menghitung `tanggal_jatuh` di backend (berbeda dengan `purchase_api.py` yang memakai `calculate_due_date`).
- **Human-Error Recovery pada PO:**
  - Jika PO terlanjur di-`POST` (`OUTSTANDING`) padahal salah item/vendor/harga: `PUT` dan `DELETE` ditolak (`Hanya PO dengan status DRAFT yang bisa diubah/dihapus`). Selama belum ada faktur aktif, staf harus melakukan `VOID` (`POST /purchase/orders/{kode}/void`) lalu membuat PO baru. Namun **hati-hati**: jika periode tanggal PO sudah `LOCKED`, `void_purchase_order` juga ditolak karena `check_period_lock(c, po['tanggal'])` (`line 301`)!
  - Jika PO sudah berstatus `PARTIAL` (sudah ada faktur sebagian) dan sisa barang dibatalkan vendor (*short-close*): **TIDAK ADA mekanisme `close` / `short-close` di backend maupun UI.** `void_purchase_order` menolak `PARTIAL`/`CLOSED` (`line 298-299`), sehingga PO tertahan selamanya di status `PARTIAL` dengan sisa komitmen menggantung (kecuali user mem-void semua faktur terlebih dahulu atau menerbitkan faktur fiktif agar `CLOSED`). Lebih lanjut, `assert_cost_center_safe_to_deactivate` (`routes/project_api.py:99-116`) memblokir penutupan proyek jika masih ada PO berstatus `'DRAFT', 'OPEN', 'OUTSTANDING', 'PARTIAL'`, sehingga proyek juga ikut tersandera oleh PO `PARTIAL` yang tak bisa di-short-close!

---

## BAGIAN 4 — BEDAH PO MATCHING ENGINE & LAPORAN REALISASI RAB (`core/po_match_service.py`)

### Kutipan Kode Verbatim

```python
# core/po_match_service.py:1-155
# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# core/po_match_service.py — PO ↔ Invoice Soft-Link + RAB Variance Report
# [RC29-v6 / DBV-82]
# ══════════════════════════════════════════════════════════════════════════════
# FILOSOFI KONTROL (keputusan pemilik, 2026-09-02):
#   Tiga tingkat kekerasan:
#   1. KERAS   — integritas struktural (PO harus ada/aktif/branch cocok).
#                Pelanggaran = ValueError → route menerjemahkan jadi HTTP 422.
#   2. KERAS   — penempatan barang (aturan atomicity penerimaan):
#                baris FISIK/RAKITAN ber-qty wajib location_kode;
#                baris terikat komponen RAB wajib cost_center (intent proyek).
#   3. LUNAK   — deviasi ekonomi (qty, harga, merk, nilai antara RAB→PO→Invoice)
#                TIDAK PERNAH ditolak. Semua deviasi diekspos lewat laporan
#                varian. Keputusan menindak = manusia membaca laporan.
#   (BOM ketat per-kategori khas industri pabrik/perakitan dapat ditambahkan
#    di sini sebagai mode ketat — tanpa mengubah kontrak fungsi.)
#
# ATURAN DOMAIN:
#   - PO tetap OPSIONAL. Invoice tanpa po_kode = jalur langsung yang sah.
#     Kalau po_kode diisi, rujukan divalidasi sungguhan (2-way match ringan).
#   - Status PO: DRAFT → OPEN → PARTIAL → CLOSED. sync_po_status idempoten,
#     dipanggil saat invoice dibuat DAN saat invoice di-void (PO terbuka lagi).
#   - Semua fungsi murni: menerima cursor, tanpa import HTTP concerns.
#   - Barang stock-managed: jenis FISIK & RAKITAN. JASA tidak menyentuh gudang.
# ══════════════════════════════════════════════════════════════════════════════

import logging
from typing import List, Optional, Any

_log = logging.getLogger(__name__)

# Status PO yang masih boleh menerima invoice (DRAFT boleh — keputusan pemilik; OUTSTANDING saat PO diposting).
PO_MATCHABLE_STATUSES = ('DRAFT', 'OPEN', 'PARTIAL', 'OUTSTANDING')
JENIS_STOCK_MANAGED = ('FISIK', 'RAKITAN')


def _get(obj: Any, key: str, default=None):
    """Ambil atribut dari pydantic model ATAU dict (test & handler beda bentuk)."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


# ── 1. KERAS: Integritas struktural rujukan PO ───────────────────────────────

def validate_po_link(c, po_kode: Optional[str], branch_id: int) -> dict:
    """
    Validasi rujukan po_kode pada invoice. KERAS: ValueError bila PO tidak
    ada / nonaktif / beda branch. Status DRAFT diizinkan (log informatif).
    Return: dict PO (untuk dipakai handler bila perlu).
    """
    if not po_kode:
        return None  # jalur langsung tanpa PO = sah

    row = c.execute(
        "SELECT kode, status, branch_id, total FROM purchase_orders WHERE kode = ?",
        (po_kode,)
    ).fetchone()
    if row is None:
        raise ValueError(f"PO '{po_kode}' tidak ditemukan. Rujukan PO pada invoice harus dokumen yang benar-benar ada.")
    po = dict(row)
    if int(po.get('branch_id', 0)) != int(branch_id):
        raise ValueError(
            f"PO '{po_kode}' milik branch {po.get('branch_id')}, "
            f"sedangkan invoice dibuat pada branch {branch_id}. Rujukan lintas branch ditolak."
        )
    if po.get('status') not in PO_MATCHABLE_STATUSES:
        raise ValueError(
            f"PO '{po_kode}' berstatus {po.get('status')} (sudah tertutup). "
            f"Status yang masih bisa dirujuk: {', '.join(PO_MATCHABLE_STATUSES)}."
        )
    if po.get('status') == 'DRAFT':
        # LUNAK: tidak diblokir (keputusan pemilik), hanya jejak audit log.
        _log.info("Invoice merujuk PO %s yang masih DRAFT (diizinkan, informatif).", po_kode)
    return po


# ── 2. KERAS: Penempatan barang (atomicity penerimaan) ───────────────────────

# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-05 K-08: Kepatuhan inv_enabled & Validasi Lokasi]
def validate_placement(c, location_kode: Optional[str], lines: List[Any],
                       header_cost_center: Optional[str] = None,
                       branch_id: Optional[int] = None) -> None:
    """
    Pastikan penempatan barang & komponen RAB valid:
    - Saat inv_enabled = True:
      * Jika location_kode diisi, wajib eksis di inv_locations, is_active=1, dan sesuai branch_id.
      * Baris item stock-managed (FISIK/RAKITAN) wajib qty > 0 dan header location_kode WAJIB.
    - Saat inv_enabled = False:
      * Tidak mewajibkan location_kode maupun qty > 0 (pembelian langsung ke beban/HPP tanpa gudang).
    - Baris terikat komponen RAB (intent proyek) -> cost_center (baris atau header) WAJIB.
    """
    from core.settings import is_inventory_enabled, get_current_branch_id

    inv_enabled = is_inventory_enabled(c)
    lok = (location_kode or '').strip()
    bid = branch_id if branch_id is not None else get_current_branch_id(c)

    if inv_enabled and lok:
        loc_row = c.execute(
            "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
            (lok,),
        ).fetchone()
        if not loc_row:
            raise ValueError(f"Lokasi gudang '{lok}' tidak ditemukan di master inv_locations.")
        loc_d = dict(loc_row)
        if int(loc_d.get('is_active') or 0) != 1:
            raise ValueError(f"Lokasi gudang '{lok}' berstatus tidak aktif.")
        if int(loc_d.get('branch_id') or 0) != int(bid):
            raise ValueError(f"Lokasi gudang '{lok}' bukan milik cabang aktif ({bid}).")

    for ln in lines or []:
        item_kode = _get(ln, 'inv_item_kode')
        if not item_kode:
            continue  # baris non-item (beban umum) — tidak menyentuh gudang
        qty = _get(ln, 'qty')
        try:
            qty_f = float(qty) if qty is not None else 0.0
        except (TypeError, ValueError):
            qty_f = 0.0

        item = c.execute(
            "SELECT jenis, nama FROM inv_items WHERE kode = ?", (item_kode,)
        ).fetchone()
        jenis = dict(item)['jenis'] if item else 'FISIK'

        if inv_enabled and jenis in JENIS_STOCK_MANAGED:
            nama = dict(item)['nama'] if item else item_kode
            if qty_f <= 0:
                raise ValueError(
                    f"Item fisik '{nama}' ({item_kode}) wajib memiliki qty > 0 saat modul inventori aktif."
                )
            if not lok:
                raise ValueError(
                    f"Item fisik '{nama}' ({item_kode}) ber-qty {qty_f:g} wajib memiliki "
                    f"penempatan gudang (location_kode) agar penerimaan barang tercatat "
                    f"atomis — barang tidak boleh melayang tanpa lokasi."
                )

        rab_komp = _get(ln, 'rab_komponen_kode')
        cc = _get(ln, 'cost_center') or header_cost_center
        if rab_komp and not (cc and str(cc).strip()):
            raise ValueError(
                f"Baris terikat komponen RAB '{rab_komp}' wajib menentukan cost_center "
                f"proyek (di baris atau header) — biaya proyek harus tahu tempatnya."
            )
```

```python
# core/po_match_service.py:156-300
def get_po_consumption(c, po_kode: str) -> dict:
    """
    Kumulatif yang sudah ditagih dari PO ini (invoice aktif ber-po_kode).
    Return:
    {
      'items': {inv_item_kode: {'qty_po', 'qty_ditagih', 'sisa_qty',
                                'harga_po', 'nilai_po', 'nilai_ditagih'}},
      'total_po': int(sen), 'total_ditagih': int(sen)
    }
    """
    po = c.execute(
        "SELECT total FROM purchase_orders WHERE kode = ?", (po_kode,)
    ).fetchone()
    total_po = int(dict(po)['total']) if po else 0

    items: dict = {}
    for r in c.execute(
        """
        SELECT pol.inv_item_kode        AS item,
               SUM(pol.qty)             AS qty_po,
               MAX(pol.harga)           AS harga_po,
               SUM(pol.harga * pol.qty) AS nilai_po
        FROM purchase_order_lines pol
        WHERE pol.header_kode = ? AND pol.inv_item_kode IS NOT NULL
        GROUP BY pol.inv_item_kode
        """,
        (po_kode,)
    ).fetchall():
        d = dict(r)
        items[d['item']] = {
            'qty_po': float(d['qty_po'] or 0),
            'qty_ditagih': 0.0,
            'sisa_qty': float(d['qty_po'] or 0),
            'harga_po': int(d['harga_po'] or 0),
            'nilai_po': int(d['nilai_po'] or 0),
            'nilai_ditagih': 0,
        }

    for r in c.execute(
        """
        SELECT pil.inv_item_kode AS item,
               SUM(pil.qty)      AS qty_tagih,
               SUM(pil.nominal)  AS nilai_tagih
        FROM purchase_invoice_lines pil
        JOIN purchase_invoices pi ON pi.kode = pil.header_kode
        WHERE pi.po_kode = ? AND pi.is_active = 1 AND pi.status != 'VOID' AND pil.inv_item_kode IS NOT NULL
        GROUP BY pil.inv_item_kode
        """,
        (po_kode,)
    ).fetchall():
        d = dict(r)
        entry = items.setdefault(d['item'], {
            'qty_po': 0.0, 'qty_ditagih': 0.0, 'sisa_qty': 0.0,
            'harga_po': 0, 'nilai_po': 0, 'nilai_ditagih': 0,
        })
        entry['qty_ditagih'] = float(d['qty_tagih'] or 0)
        entry['nilai_ditagih'] = int(d['nilai_tagih'] or 0)
        entry['sisa_qty'] = entry['qty_po'] - entry['qty_ditagih']

    total_ditagih = c.execute(
        """
        SELECT COALESCE(SUM(pi.total), 0) AS t
        FROM purchase_invoices pi
        WHERE pi.po_kode = ? AND pi.is_active = 1 AND pi.status != 'VOID'
        """,
        (po_kode,)
    ).fetchone()
    return {
        'items': items,
        'total_po': total_po,
        'total_ditagih': int(dict(total_ditagih)['t']),
    }


# ── 4. LUNAK: Lifecycle status PO (idempoten) ────────────────────────────────

def sync_po_status(c, po_kode: str) -> Optional[str]:
    """
    Hitung konsumsi kumulatif lalu set status PO:
      konsumsi 0           → OPEN
      0 < konsumsi < penuh → PARTIAL
      terpenuhi (qty per item terpenuhi ATAU nilai tercapai) → CLOSED
    Idempoten: hanya UPDATE bila status berubah. Dipanggil saat invoice
    dibuat DAN saat invoice di-void (PO otomatis terbuka kembali).
    Return: status baru (atau None bila PO tidak ada).
    """
    po = c.execute(
        "SELECT status, branch_id FROM purchase_orders WHERE kode = ?", (po_kode,)
    ).fetchone()
    if po is None:
        return None
    current = dict(po)['status']

    cons = get_po_consumption(c, po_kode)
    items = cons['items']

    if not items:
        # Jalur PO Non-Item (Jasa/Beban/Deskripsi tanpa master inv_item_kode)
        if cons['total_po'] > 0 and cons['total_ditagih'] >= cons['total_po']:
            new_status = 'CLOSED'
        elif cons['total_ditagih'] > 0:
            new_status = 'PARTIAL'
        else:
            new_status = 'OPEN'
    else:
        # Jalur PO Item Fisik / Campuran
        qty_terpenuhi = all(v['sisa_qty'] <= 0 for v in items.values())
        nilai_tercapai = cons['total_po'] > 0 and cons['total_ditagih'] >= cons['total_po']
        if qty_terpenuhi or nilai_tercapai:
            new_status = 'CLOSED'
        elif cons['total_ditagih'] > 0 or any(v['qty_ditagih'] > 0 for v in items.values()):
            new_status = 'PARTIAL'
        else:
            new_status = 'OPEN'

    if new_status != current:
        c.execute(
            "UPDATE purchase_orders SET status = ? WHERE kode = ?",
            (new_status, po_kode)
        )
        _log.info("PO %s status: %s -> %s (sync_po_status)", po_kode, current, new_status)
    return new_status


# ── 5. LUNAK: Varian qty/harga per item pada satu PO ─────────────────────────

def get_po_item_variance(c, po_kode: str) -> List[dict]:
    """
    Drift qty & harga antara PO dan kumpulan invoice yang merujuknya.
    Deviasi TIDAK ditolak — inilah datanya (untuk UI/report/audit).
    """
    cons = get_po_consumption(c, po_kode)
    out = []
    for item, v in sorted(cons['items'].items()):
        out.append({
            'inv_item_kode': item,
            'qty_po': v['qty_po'],
            'qty_ditagih': v['qty_ditagih'],
            'deviasi_qty': round(v['qty_ditagih'] - v['qty_po'], 6),
            'harga_po': v['harga_po'],
            'deviasi_nilai': v['nilai_ditagih'] - v['nilai_po'],
            'flag': 'OVER' if (v['qty_ditagih'] > v['qty_po'] or v['nilai_ditagih'] > v['nilai_po']) else 'SESUAI',
        })
    return out
```

```python
# core/po_match_service.py:302-465
# ── 6. LUNAK: Laporan realisasi tiga-tingkat RAB → PO → Invoice ──────────────

_RAB_KOMPONEN_APPROVED_CTE = """
    SELECT rk2.kode FROM rab_komponen rk2
    JOIN rab_item ri2 ON ri2.kode = rk2.item_kode
    JOIN rab_kelompok rk_l2 ON rk_l2.kode = ri2.kelompok_kode
    JOIN rab_fase rf2 ON rf2.kode = rk_l2.fase_kode
    JOIN rab_version rv2 ON rv2.kode = rf2.version_kode
    WHERE rv2.project_kode = ? AND rv2.status = 'APPROVED' AND rv2.is_active = 1
"""


# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-13 K-16: Guard status/branch_id komitmen PO & realisasi invoice pada get_variance_report]
def get_variance_report(c, project_kode: str) -> dict:
    """
    Per rab_komponen pada versi RAB APPROVED milik proyek:
      pagu                 = rab_komponen.total (rencana)
      komitmen             = Σ (harga × qty) purchase_order_lines yang menaut komponen
      realisasi_invoice    = Σ purchase_invoice_lines.nominal (invoice aktif) yang menaut
      realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
      realisasi_total      = realisasi_invoice + realisasi_petty_cash
      deviasi              = realisasi_total − pagu
      flag                 = OK | RISK (komitmen > pagu) | OVER (realisasi_total > pagu)
    Komitmen dan realisasi dilaporkan berdampingan (tidak digabung) agar
    drift tiap tahap terbaca terpisah: rencana → pesan → tagih/kas kecil.
    """
    project = c.execute(
        "SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = ?",
        (project_kode,)
    ).fetchone()
    if project is None:
        raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
    project = dict(project)
    project_branch_id = int(project.get("branch_id") or 0)

    rows = c.execute(
        """
        SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
               rk.inv_item_kode
        FROM rab_komponen rk
        JOIN rab_item  ri ON ri.kode = rk.item_kode
        JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
        JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
        JOIN rab_version rv ON rv.kode = rf.version_kode
        WHERE rv.project_kode = ? AND rv.status = 'APPROVED' AND rv.is_active = 1
        ORDER BY ri.kode, rk.kode
        """,
        (project_kode,)
    ).fetchall()

    komitmen = {
        dict(r)['k']: int(dict(r)['v']) for r in c.execute(
            f"""
            SELECT pol.rab_komponen_kode AS k,
                   COALESCE(SUM(pol.harga * pol.qty), 0) AS v
            FROM purchase_order_lines pol
            JOIN purchase_orders po ON po.kode = pol.header_kode
            WHERE po.branch_id = ?
              AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')
              AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
            GROUP BY pol.rab_komponen_kode
            """,
            (project_branch_id, project_kode)
        ).fetchall()
    }
    realisasi = {
        dict(r)['k']: int(dict(r)['v']) for r in c.execute(
            f"""
            SELECT pil.rab_komponen_kode AS k,
                   COALESCE(SUM(pil.nominal), 0) AS v
            FROM purchase_invoice_lines pil
            JOIN purchase_invoices pi ON pi.kode = pil.header_kode
            WHERE COALESCE(pi.is_active, 1) = 1
              AND pi.branch_id = ?
              AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
              AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
            GROUP BY pil.rab_komponen_kode
            """,
            (project_branch_id, project_kode)
        ).fetchall()
    }
    realisasi_petty_cash = {
        dict(r)['k']: int(dict(r)['v']) for r in c.execute(
            """
            SELECT pl.rab_komponen_kode AS k,
                   COALESCE(SUM(pl.nominal), 0) AS v
            FROM petty_cash_lines pl
            JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
            JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
            JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
            JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
            JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
            JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
            JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
            JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
            WHERE rv_chk.project_kode = ?
              AND UPPER(rv_chk.status) = 'APPROVED'
              AND COALESCE(rv_chk.is_active, 1) = 1
              AND UPPER(pc.tipe) = 'KELUAR'
              AND COALESCE(pc.is_void, 0) = 0
              AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
              AND COALESCE(pc.is_active, 1) = 1
              AND pc.branch_id = rp_chk.branch_id
              AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
              AND UPPER(pc_ptj.status) = 'LUNAS'
              AND COALESCE(pc_ptj.is_void, 0) = 0
              AND COALESCE(pc_ptj.is_active, 1) = 1
              AND pc_ptj.branch_id = rp_chk.branch_id
              AND pl.rab_komponen_kode IS NOT NULL
            GROUP BY pl.rab_komponen_kode
            """,
            (project_kode,)
        ).fetchall()
    }

    components = []
    tot_pagu = tot_kom = tot_rea_inv = tot_rea_pc = tot_rea_total = 0
    for r in rows:
        d = dict(r)
        k = d['komponen_kode']
        pagu = int(d['pagu'] or 0)
        kom = komitmen.get(k, 0)
        rea_inv = realisasi.get(k, 0)
        rea_pc = realisasi_petty_cash.get(k, 0)
        rea_total = rea_inv + rea_pc
        tot_pagu += pagu
        tot_kom += kom
        tot_rea_inv += rea_inv
        tot_rea_pc += rea_pc
        tot_rea_total += rea_total
        if rea_total > pagu:
            flag = 'OVER'
        elif kom > pagu:
            flag = 'RISK'
        else:
            flag = 'OK'
        components.append({
            'komponen_kode': k,
            'uraian': d['uraian'],
            'tipe': d['tipe'],
            'inv_item_kode': d['inv_item_kode'],
            'pagu': pagu,
            'komitmen_po': kom,
            'realisasi_invoice': rea_inv,
            'realisasi_petty_cash': rea_pc,
            'realisasi_total': rea_total,
            'deviasi_pagu_vs_realisasi': rea_total - pagu,
            'flag': flag,
        })

    return {
        'project_kode': project_kode,
        'nama_proyek': project['nama_proyek'],
        'cost_center': project['cost_center'],
        'components': components,
        'total': {
            'pagu': tot_pagu,
            'komitmen_po': tot_kom,
            'realisasi_invoice': tot_rea_inv,
            'realisasi_petty_cash': tot_rea_pc,
            'realisasi_total': tot_rea_total,
        },
    }
```

### 1. `validate_po_link` & `validate_placement`

- **2-Way Match Tidak Ditegakkan sebagai Guard (`validate_po_link`, lines 51-80):**
  - Fungsi hanya memeriksa 3 syarat struktural: PO eksis, `po.branch_id == branch_id`, dan `po.status in ('DRAFT', 'OPEN', 'PARTIAL', 'OUTSTANDING')`. Bahkan PO yang masih `DRAFT` tetap diloloskan (hanya dicatat `_log.info`).
  - **Yang TIDAK divalidasi:**
    1. **Vendor match (`pi.vendor_kode == po.vendor_kode`):** Faktur atas Vendor B dapat menaut PO milik Vendor A tanpa ditolak!
    2. **Qty cap (`qty_faktur <= sisa_qty`):** Faktur dapat menagih qty melebihi sisa PO, bahkan item yang tidak ada di PO (masuk ke `items.setdefault(d['item'], ...)` di `get_po_consumption`). Tidak ada *hard block* maupun *silent auto-cap*; deviasi hanya dilaporkan di `get_po_item_variance`.
    3. **Harga unit:** Kenaikan maupun penurunan harga di faktur diterima tanpa syarat.
    4. **Jalur `instant-cash` (`routes/purchase_api.py:1891-2476`):** `InstantCashBody` memiliki field `po_kode: Optional[str] = None` (`line 219`) dan menyimpannya ke `purchase_invoices.po_kode` (`line 2112`), tetapi fungsi `create_instant_cash` **TIDAK PERNAH memanggil `validate_po_link` maupun `sync_po_status`**! Pembelian tunai langsung yang menaut `po_kode` melewati validasi branch/status PO dan tidak memperbarui status PO!
- **Perilaku `validate_placement` (`lines 86-151`):**
  - Jika `inv_enabled = True`: `location_kode` harus aktif & se-branch dengan `branch_id`; baris ber-`inv_item_kode` bertipe `FISIK`/`RAKITAN` wajib `qty > 0` dan wajib memiliki `location_kode`.
  - Jika `inv_enabled = False` (seperti kondisi production DB saat ini: `inv_enabled = '0'`): kewajiban `location_kode` dan `qty > 0` dilonggarkan; hanya guard `rab_komponen_kode -> cost_center wajib` yang tetap aktif. Catatan: `validate_placement` hanya memverifikasi bahwa `cost_center` tidak kosong, tidak memverifikasi apakah `cost_center` sesuai dengan `rab_project.cost_center` milik `rab_komponen_kode` tersebut!

### 2. `get_po_consumption` & `sync_po_status`

- **Anarki Label Status `OUTSTANDING` vs `OPEN`:**
  - `post_purchase_order` (`routes/purchase_order_api.py:281`) mengeset status menjadi `'OUTSTANDING'`.
  - `sync_po_status` (`core/po_match_service.py:259, 269`) mengeset status menjadi `'OPEN'` ketika konsumsi kembali 0 (misal saat faktur di-`VOID` atau saat `sync_po_status` dipanggil pada PO dengan 0 konsumsi).
  - **Dampak di Backend & UI:**
    - `list_purchase_orders` (`routes/purchase_order_api.py:55-57`) memfilter `AND po.status = ?`. Ketika di UI `PurchaseOrdersPage.jsx:656` pengguna mengklik chip filter **`OUTSTANDING`**, frontend mengirim `status=OUTSTANDING` ke API, sehingga PO yang pernah punya faktur lalu faktur tersebut di-`VOID` (berstatus `'OPEN'`) **hilang dari daftar filter `OUTSTANDING`!** (Meskipun di `PurchaseOrdersPage.jsx:248, 663` chip counter & KPI di client menghitung `r.status === 'OUTSTANDING' || r.status === 'OPEN'`, serta tombol `VOID` di `PurchaseOrdersPage.jsx:911` hanya muncul jika `detailData.status === 'OUTSTANDING'` — jadi **PO berstatus `'OPEN'` tidak punya tombol VOID di UI!**).
    - Di `PurchaseInvoicesPage.jsx:1320-1326`, dropdown tautan PO memanggil `getPurchaseOrders()` tanpa filter status, sehingga PO berstatus `DRAFT`, `CLOSED`, maupun `VOID` ikut muncul di daftar pilihan UI (baru ditolak 422 di backend saat submit jika `CLOSED`/`VOID`).
- **Filter `VOID` & `branch_id` pada `get_po_consumption` (`lines 156-227`):**
  - Menghitung faktur aktif (`pi.is_active = 1 AND pi.status != 'VOID'`). Tidak memfilter `pi.branch_id` di query konsumsi, bergantung pada `validate_po_link` agar invoice lintas branch tidak menaut PO (kecuali via celah `create_instant_cash` yang tidak memanggil `validate_po_link`!).
  - Catatan penting pada kondisi tutup PO (`line 262-265`): `if qty_terpenuhi or nilai_tercapai: new_status = 'CLOSED'`. Bila sebuah PO punya 2 item (Item A dan Item B) dan Item A ditagih 100% plus item tambahan non-PO sehingga `total_ditagih >= total_po` (atau karena PPN 11% pada faktur membuat `pi.total >= po.total`), maka `nilai_tercapai = True` langsung menutup PO menjadi `CLOSED` meski Item B belum pernah ditagih!

### 3. `get_po_item_variance` & `get_variance_report`

- **Risiko Double-Counting vs Komitmen Bruto:**
  - `get_variance_report` (`core/po_match_service.py:316-465`) **tidak menggabungkan** `komitmen_po` dengan `realisasi_total` (`realisasi_total = realisasi_invoice + realisasi_petty_cash`), sehingga `realisasi_total` bebas dari *double-counting* antara PO dan Invoice.
  - **Namun** `komitmen_po` dihitung sebagai jumlah bruto seluruh baris PO berstatus `('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')` (`line 361`), **tidak dikurangi** porsi PO yang sudah berubah menjadi Invoice. Akibatnya:
    1. Kolom `komitmen_po` tetap menampilkan angka penuh bahkan untuk PO `CLOSED` (yang seluruhnya sudah menjadi `realisasi_invoice`).
    2. Jika pembaca laporan menjumlahkan `komitmen_po + realisasi_total` untuk melihat sisa anggaran, terjadi *double-counting*.
    3. `flag` hanya memeriksa `rea_total > pagu` -> `'OVER'` dan `kom > pagu` -> `'RISK'`. Kombinasi `sisa komitmen PO terbuka + realisasi non-PO/petty cash` yang secara agregat menembus pagu **tidak terdeteksi** sebagai `'RISK'`.
- **Konsistensi Sumber Data & Moneter:**
  - `komitmen`: memfilter `po.branch_id = ?` (`project_branch_id`) dan status PO aktif/selesai (mengecualikan `DRAFT` dan `VOID`). Namun `SUM(pol.harga * pol.qty)` di-cast via `int(dict(r)['v'])` yang memotong pecahan sen, serta memunculkan status `'APPROVED'` yang tidak pernah ada di `purchase_order_api.py` / `sync_po_status`.
  - `realisasi_invoice`: memfilter `COALESCE(pi.is_active, 1) = 1 AND pi.branch_id = ? AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')`, menjumlahkan `pil.nominal` (**bruto baris sebelum `pil.nominal_diskon` dan sebelum PPN non-kreditabel bila perusahaan non-PKP**). Jadi apabila faktur mendapat diskon baris atau menanggung PPN non-kreditabel (PSAK 14/16), angka `realisasi_invoice` di laporan RAB berbeda dari beban aktual yang masuk ke Buku Besar!
  - `realisasi_petty_cash`: memfilter `pc`/`pc_ptj` non-void, `is_active = 1`, `pc_ptj.status = 'LUNAS'`, dan `branch_id = rp_chk.branch_id`.
  - **Keterputusan UI:** Hasil pencarian di `frontend-v2/src/` menunjukkan endpoint `GET /api/purchase/reports/rab-realization` **belum memiliki pemanggil di frontend**, dan `PurchaseOrdersPage.jsx` **tidak memiliki input `rab_komponen_kode`** baik di form Create/Edit maupun di modal Detail.

---

## BAGIAN 5 — AUDIT KODRAT WADAH & JALUR ALTERNATIF (OUT-OF-THE-BOX)

### Kutipan Kode Verbatim Wadah Terkait

```sql
-- migrations/runner.py:1824-1833
    CREATE TABLE IF NOT EXISTS vendor_bank_accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vendor_kode TEXT NOT NULL REFERENCES vendors(kode) ON DELETE CASCADE,
        bank_kode TEXT NOT NULL REFERENCES master_banks(kode),
        nomor_rekening TEXT NOT NULL,
        atas_nama TEXT NOT NULL,
        is_primary INTEGER DEFAULT 0,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );
```

```sql
-- migrations/runner.py:2826-2942
    CREATE TABLE IF NOT EXISTS vendor_contracts (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        tanggal_mulai            TEXT DEFAULT '',
        tanggal_selesai          TEXT DEFAULT '',
        vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        rab_item_kode            TEXT DEFAULT NULL REFERENCES rab_item(kode) ON DELETE SET NULL,
        rab_komponen_kode        TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        coa_kode                 TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        uraian                   TEXT NOT NULL,
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen > 0),
        dp_persen                REAL NOT NULL DEFAULT 0 CHECK (dp_persen >= 0 AND dp_persen <= 100),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        masa_pemeliharaan_hari   INTEGER NOT NULL DEFAULT 0 CHECK (masa_pemeliharaan_hari >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','AKTIF','SELESAI','VOID')),
        approved_at              TEXT DEFAULT NULL,
        approved_by              TEXT DEFAULT NULL,
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_vc_cc ON vendor_contracts(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_vc_vendor ON vendor_contracts(vendor_kode, status);

    CREATE TABLE IF NOT EXISTS vendor_contract_billings (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        vendor_contract_kode     TEXT NOT NULL REFERENCES vendor_contracts(kode) ON DELETE RESTRICT,
        vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_billing_kode      TEXT DEFAULT NULL REFERENCES vendor_contract_billings(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
        progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
        is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
        dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
        ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
        tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
        ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
        no_faktur_pajak          TEXT DEFAULT '',
        tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
        no_bukti_potong          TEXT DEFAULT '',
        nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
        nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','POSTED','VOID')),
        tanggal_cair             TEXT DEFAULT '',
        payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        ref_bank_index           TEXT DEFAULT NULL,
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        posted_at                TEXT DEFAULT '',
        posted_by                TEXT DEFAULT '',
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
    );

    CREATE INDEX IF NOT EXISTS idx_vcb_contract ON vendor_contract_billings(vendor_contract_kode, status);
    CREATE INDEX IF NOT EXISTS idx_vcb_cc ON vendor_contract_billings(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_vcb_vendor ON vendor_contract_billings(vendor_kode, status);
```

```python
# routes/coa_api.py:567-580
    # 25. vendor_contracts (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM vendor_contracts
        WHERE coa_kode = ? AND UPPER(COALESCE(status, '')) IN ('DRAFT', 'AKTIF')
    """, (kode,))
    vc_open = c.fetchone()["cnt"]
    if vc_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {vc_open} Kontrak Vendor aktif/berjalan.")
    c.execute("SELECT COUNT(*) as cnt FROM vendor_contracts WHERE coa_kode = ?", (kode,))
    vc_total = c.fetchone()["cnt"]
    if vc_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {vc_total} baris Kontrak Vendor.")
        blocking_refs["vendor_contracts.coa_kode"] = vc_total
```

### 1. `vendor_bank_accounts` vs Kolom Legacy `vendors.bank_*`

- **Kondisi Kode & DB:**
  - `migrations/runner.py:496-498` memberi komentar `-- TO BE DEPRECATED` pada `vendors.bank_nama`, `vendors.bank_rekening`, `vendors.bank_atas_nama`.
  - Namun **seluruh aplikasi aktif** (`routes/partner_api.py:142-144, 176-178, 386, 466-479, 574-577`, `routes/import_routes.py:596`, `core/models.py:78-80`, `frontend-v2/src/pages/VendorsPage.jsx:570-586, 829-873`) **100% hanya membaca/menulis kolom legacy `vendors.bank_*`**.
  - Tabel `vendor_bank_accounts` (`migrations/runner.py:1824-1833`) memiliki **0 pemanggil** di seluruh `routes/`, `core/`, `frontend-v2/src/` dan berisi **0 baris** di DB Production (`mode=ro`), sementara 4 vendor produksi (`SUPRMB-ANU005`, `SUPRMB-KAR004`, `SUPRMB-TER001`, `SUPRMB-VAL003`) menyimpan rekeningnya di kolom legacy.
  - Lebih jauh, `routes/report_pdf_api.py:2460-2555` (`_purchase_payment_disbursement_context`) maupun `routes/purchase_api.py` **tidak mencetak/memvalidasi rekening tujuan vendor** baik dari kolom legacy maupun dari `vendor_bank_accounts`.
- **Dampak:** Jika 1 vendor punya lebih dari 1 rekening bank (misal rekening giro PT vs rekening pribadi pemilik/mandor), kolom legacy `vendors.bank_*` tidak bisa menampung banyak rekening. Sementara jika tetap bertahan di kolom legacy, tabel `vendor_bank_accounts` menganggur permanen dan transaksi pembayaran tidak punya referensi rekening tujuan transfer vendor yang tervalidasi terhadap `master_banks`.

### 2. `vendor_contracts` & `vendor_contract_billings` (Subkontraktor Konstruksi/Interior)

- **Perbandingan Kapabilitas DDL DBV-87 vs Wadah `purchase_orders` + `purchase_invoices`:**
  - `vendor_contracts` + `vendor_contract_billings` sudah disiapkan di DBV-87 (beserta entri `config/numbering_defaults.json:355-371` `SPK`/`KWS`, `numbering_rules` di DB `SPKRMB`/`KWSRMB`, `core/database/verifier.py:62-63`, `routes/coa_api.py:567-580`, dan `NumberingSettingsTab.jsx:163`), **tetapi belum ada satu pun router API atau halaman UI yang mengoperasikannya** (tabel produksi berisi `0` baris).
  - Kontrak subkontraktor membutuhkan: `dp_persen` & amortisasi DP (`DP_AMORTISASI`/`DP_SEBAGAI_TERMIN`/`CUSTOM_NOMINAL`), `progres_persen`, `bruto_prestasi_sen`, `retensi_enabled`/`retensi_persen`/`retensi_potongan_sen`/`masa_pemeliharaan_hari`/`is_retensi_claimed`, nomor & tanggal `BAP` (`no_bap`, `tanggal_bap`), serta pemisahan `nominal_tagihan_sen` vs `nominal_cair_sen`.
  - Sementara `purchase_orders` + `purchase_invoices` hanya didesain untuk pembelian item/jasa komersial (`qty * harga`), tidak memiliki field progres %, masa pemeliharaan, potongan amortisasi DP termin, maupun akun/subledger Utang Retensi.
- **Jawaban Tegas Pertanyaan *Out-of-the-Box*:**
  - **(a) Apakah memaksa tagihan termin subkontraktor ber-retensi masuk ke wadah `purchase_orders` / `purchase_invoices` melanggar kodrat wadah? YA, MELANGGAR KODRAT WADAH.** Alasannya:
    1. Pada `purchase_invoices`, seluruh nilai baris (`nominal`) diakui sebagai Beban/HPP (`DR Beban / CR Hutang Usaha`) dan tidak ada mekanisme menahan **Utang Retensi** (`retensi_potongan_sen`) ke akun liabilitas jangka panjang/terpisah ataupun melacak status pelepasan retensi (`is_retensi_claimed`) setelah `masa_pemeliharaan_hari` berakhir.
    2. Jika pengguna menurunkan nominal invoice menjadi neto setelah retensi (misal Rp 95 juta padahal prestasi Rp 100 juta dengan retensi 5%), maka **HPP/Beban proyek tercatat understate Rp 5 juta**, **Utang Retensi tidak tercatat di Neraca**, dan realisasi RAB mencatat serapan lebih kecil sebelum masa pemeliharaan selesai.
    3. `PurchaseOrdersPage.jsx:569` bahkan secara eksplisit mempromosikan diri di subtitle UI: *"Kelola komitmen pesanan pembelian, kontrak subkontraktor, dan realisasi penagihan — PUR-05"*, yang mendorong pengguna mencampurkan subkontrak ke wadah PO material biasa.
  - **(b) Selama rute `vendor_contracts` / `vendor_contract_billings` belum dibangun (DBV-87), apakah ada jalur alternatif operasional yang bersih atau justru memicu distorsi akuntansi?**
    - **Tidak ada jalur alternatif murni di dalam alur `purchase_invoices` yang bebas distorsi apabila ada retensi & amortisasi DP.** Untuk kontrak subkon tanpa retensi/DP (termin flat per progres), PO Jasa + `purchase_invoices` masih dapat dipakai sebagai jalur sementara tanpa merusak Neraca, **tetapi untuk subkon ber-retensi/DP**, memaksakannya lewat `purchase_invoices` memicu distorsi akuntansi: Utang Retensi tidak terpisah di buku pembantu, atau pengakuan beban/PPN atas bruto BAP menjadi tidak akurat (karena PPN/PPh jasa konstruksi terutang atas nilai tagihan/termin yang ditagihkan, sementara di `purchase_invoice_lines` tidak ada pemisahan `bruto_prestasi`, `dp_potongan`, dan `retensi_potongan`). Satu-satunya cara mencatat beban bruto dan Utang Retensi secara akurat saat ini adalah lewat jurnal manual `JU` (yang memutus jejak subledger AP, BAP, dan pelunasan faktur).

### 3. Ketiadaan `payment_terms` Enforcement & `nominal_limit_kredit`

- `payment_term_kode` pada `vendors` dan `purchase_orders`: di `purchase_api.py` (`create_invoice` & `create_instant_cash`), `calculate_due_date` memakai `vendors.payment_term_kode` (bukan `purchase_orders.payment_term_kode`) jika `tanggal_jatuh` invoice kosong. Pada `purchase_order_api.py`, `payment_term_kode` sama sekali tidak dipakai menghitung `tanggal_jatuh` di backend (murni hitungan UI JS), dan jika invoice menaut PO yang punya `payment_term_kode` berbeda dari master vendor, backend invoice tetap mengacu pada master vendor, bukan PO.
- `nominal_limit_kredit`: 100% pasif di seluruh backend dan frontend; tidak ada perhitungan saldo AP vendor berjalan vs plafon kredit.

### 4. Kejanggalan Desain & Alur Tambahan (Out-of-the-Box Verbatim Evidence)

1. **Cetak & Preview PDF PO Rusak Permanen untuk Semua PO Aktif:** `preview_po_pdf` dan `print_po_pdf` di `routes/purchase_order_api.py:350, 383, 400-408` bertabrakan kontrak dengan `core/pdf_generator.py:18, 145-147` (menolak status `OUTSTANDING`/`OPEN`/`PARTIAL`/`CLOSED`) dan `core/audit_service.py:131-142` (argumen salah & unpack tuple). Di produksi, fungsi cetak resmi PO tidak bisa digunakan setelah PO di-POST.
2. **Celah By-Pass di `create_instant_cash` (`routes/purchase_api.py:219, 2112`):** Pembelian tunai langsung menerima `po_kode` dan menyimpannya ke `purchase_invoices.po_kode`, tetapi tidak memanggil `validate_po_link` ataupun `sync_po_status`. Akibatnya: faktur instant-cash bisa menaut PO `VOID`, `CLOSED`, atau milik cabang lain, dan tidak mengupdate progres konsumsi/status PO!
3. **Rantai RAB -> PO -> Realisasi Terputus di UI:** `PurchaseOrdersPage.jsx` tidak menyediakan input `rab_komponen_kode` di baris PO dan tidak ada halaman pemanggil `/purchase/reports/rab-realization` di `frontend-v2/src/`. Di DB Production pun `purchase_orders` masih `0` baris.
4. **Anomali `purchase_orders` vs `purchase_invoices` (Skema & Audit):** Tabel `purchase_orders` tidak memiliki kolom `is_active`, `version`, `updated_at`, `updated_by`, maupun `void_reason` (`migrations/runner.py:1536-1559`), serta `create_purchase_order` tidak mengisi `created_by` sehingga selalu `'system'`. Selain itu `purchase_invoices.po_kode` menggunakan `ON DELETE SET NULL` (`migrations/runner.py:1404`), yang berisiko memutus tautan historis jika suatu saat ada penghapusan row PO.

---

## BAGIAN 6 — PENILAIAN SIMULASI LOGIKA AKUNTANSI (ANGKA KONKRET)

### Simulasi 1 — PO Pecahan & Pembulatan Moneter + 2-Way Match Parsial

- **Skenario Utama:** PO 1 baris item material (`ITM-0001`): `qty = 3.33`, `harga = Rp 150.000` (`15.000.000` sen); serta uji kasus pecahan sen `harga = Rp 333,33` (`33.333` sen), `qty = 1.50`.
  - Dilanjutkan: Edit PO -> Post PO -> Faktur 1 (`qty = 2.00`, harga naik menjadi `Rp 160.000`, total `Rp 320.000`) -> Faktur 2 (`qty = 1.50` — melebihi sisa `1.33`, harga `Rp 150.000`, total `Rp 225.000`).
- **Trace Baris-per-Baris Kode Aktual:**
  1. **Create PO (`routes/purchase_order_api.py:122, 143`):**
     - `to_sen(Decimal('150000')) = 15000000` sen; `int(round(15000000 * 3.33)) = 49950000` sen (`Rp 499.500,00`, sama dengan `Decimal` eksak `49950000` sen).
     - *Catatan uji kasus pecahan sen (`Rp 333,33 * 1.50`):* `purchase_orders.total = int(round(33333 * 1.5)) = 50000` sen (`Rp 500,00`), **tetapi** `get_po_consumption` (`core/po_match_service.py:177, 190`) memakai `int(SUM(pol.harga * pol.qty))` = `int(49999.5)` = **`49999` sen (`Rp 499,99`)** -> terjadi **selisih 1 sen** akibat truncation SQL float!
  2. **Edit PO (`PurchaseOrdersPage.jsx:401, 505` -> `purchase_order_api.py:203`):**
     - Selama `status == 'DRAFT'`, `update_purchase_order` menghitung ulang `total_sen` dengan rumus yang sama (`int(round(to_sen(line.harga) * line.qty))`) dan mengganti seluruh baris `purchase_order_lines`.
  3. **Post PO (`routes/purchase_order_api.py:281`):**
     - Status berubah `DRAFT -> OUTSTANDING` (tanpa jurnal GL).
     - Jika staf menekan Preview PDF (`line 383`), sistem **GAGAL** (`DocumentRenderError: document.status must be DRAFT, POSTED, or VOID`).
  4. **Faktur 1 (`qty = 2.00`, harga naik ke `Rp 160.000`, `nominal = 32000000` sen):**
     - `validate_po_link(c, po_kode, branch_id)` (`core/po_match_service.py:51-80`): memeriksa eksistensi PO, `branch_id`, dan `status in ('DRAFT', 'OPEN', 'PARTIAL', 'OUTSTANDING')`. Status `'OUTSTANDING'` **LOLOS**. Kenaikan harga dari `Rp 150.000` ke `Rp 160.000` **tidak dicek dan tidak ditolak**.
     - `sync_po_status` (`core/po_match_service.py:232-277`): `qty_po = 3.33`, `qty_ditagih = 2.0`, `sisa_qty = 1.33`, `total_po = 49950000`, `total_ditagih = 32000000` -> `qty_terpenuhi = False`, `nilai_tercapai = False`, `total_ditagih > 0` -> status PO berubah menjadi **`PARTIAL`**.
  5. **Faktur 2 (`qty = 1.50`, harga `Rp 150.000`, `nominal = 22500000` sen — melebihi sisa `1.33`):**
     - `validate_po_link` (`line 72`): status `'PARTIAL'` ada di `PO_MATCHABLE_STATUSES` -> **LOLOS tanpa blokir ataupun warning!** Sistem tidak membandingkan `1.50` terhadap `sisa_qty = 1.33`.
     - `sync_po_status` (`lines 262-265`): `qty_ditagih = 2.0 + 1.5 = 3.50`, `sisa_qty = 3.33 - 3.50 = -0.17 <= 0` -> `qty_terpenuhi = True` (dan `total_ditagih = 54500000 >= 49950000` -> `nilai_tercapai = True`) -> status PO berubah menjadi **`CLOSED`**.
     - `get_po_item_variance` (`core/po_match_service.py:290-298`): menghasilkan `deviasi_qty = 0.17`, `deviasi_nilai = 54500000 - 49950000 = 4550000` (`Rp 45.500`), `flag = 'OVER'`.
- **Vonis Simulasi 1:** **`RISIKO KONDISIONAL` / `ANOMALI / CACAT`** — Deviasi harga & over-qty memang disengaja lunak sesuai filosofi dokumen (`core/po_match_service.py:15-17`), **namun** terdapat cacat nyata: (a) pembulatan float `round()` / truncation `int(pol.harga * pol.qty)` memicu selisih 1 sen pada harga pecahan, (b) `sync_po_status` membandingkan `pi.total` (gross + PPN - PPh) terhadap `po.total` (DPP murni), sehingga PO multi-item dapat prematurely `CLOSED` akibat PPN, dan (c) PDF PO `OUTSTANDING`/`PARTIAL`/`CLOSED` tidak bisa dicetak.

### Simulasi 2 — Human-Error Recovery & Time-Shift pada Master Vendor & PO

- **Kasus A (Vendor sudah dipakai di `purchase_invoices`):**
  1. **Hapus Vendor (`DELETE /vendors/{kode}`, `routes/partner_api.py:184-214`):** `n_pi >= 1` memicu `HTTPException(400, f"Vendor '{kode_upper}' masih digunakan di: {', '.join(msgs)}. Tidak bisa dihapus.")`. **DITOLAK** (sesuai harapan, meski jika invoice-nya sudah `VOID`, penghapusan tetap tertolak karena tidak memfilter `status != 'VOID'`).
  2. **Ubah `is_pkp` dari `0` ke `1` (`PUT /vendors/{kode}`, `routes/partner_api.py:155-182`):** **LOLOS tanpa validasi NPWP wajib** (even jika `npwp = ''`) dan tanpa warning bahwa vendor sudah punya transaksi historis. Faktur lama tetap `0` PPN, namun faktur baru langsung mengizinkan PPN Masukan (`routes/purchase_api.py:703`) dan UI `PurchaseInvoicesPage.jsx:305-314` otomatis memilih tarif PPN.
  3. **Import Excel Vendor (1 baris valid + 1 baris error, `routes/partner_api.py:414-489`):** Di dalam satu `with db() as c:`, baris valid dieksekusi `INSERT` dan menambah `result["imported"] = 1`, baris error masuk ke `except Exception` (atau `continue` pada error `nominal_limit_kredit`) dan menambah `result["errors"]`. Endpoint mengembalikan HTTP 200 dengan partial commit: **baris valid tetap ter-commit ke database, tidak rollback atomik!**
- **Kasus B (PO di bulan `2026-09` yang `LOCKED`, serta PO `PARTIAL` batal kirim sisa 40%):**
  1. **Edit / Post / Void PO di bulan `2026-09` (`LOCKED`):**
     - `PUT /purchase/orders/{kode}` (`routes/purchase_order_api.py:172`): `check_period_lock(c, po['tanggal'])` melempar **HTTP 400** (`Periode 2026-09 (Cabang 10000) sudah ditutup (LOCKED). Transaksi tidak diizinkan.`).
     - `POST /purchase/orders/{kode}/post` (`line 273`): `check_period_lock(c, po['tanggal'])` melempar **HTTP 400** — **padahal PO tidak menjurnal ke GL!** (`line 280`: *"Purchase Orders DO NOT produce accounting journals"*).
     - `POST /purchase/orders/{kode}/void` (`line 301`): `check_period_lock(c, po['tanggal'])` melempar **HTTP 400** — PO komitmen non-GL tersandera selamanya jika periode sudah ditutup!
     - *(Catatan DB Production aktual: di `dbx\coffee - REMBRANDT.db`, periode `2026-01` s/d `2026-03` berstatus `LOCKED`, sedangkan `2026-09` berstatus `OPEN`.)*
  2. **PO `PARTIAL` (60% difakturkan, sisa 40% batal kirim):**
     - `void_purchase_order` (`routes/purchase_order_api.py:298-299`) menolak `PARTIAL` dengan HTTP 400.
     - Tidak ada endpoint `close` / `short-close` di `purchase_order_api.py`.
     - Akibatnya: PO tetap berstatus `PARTIAL` selamanya, sisa komitmen 40% terus tampil di UI Detail (`PurchaseOrdersPage.jsx:808`), nilai bruto PO 100% terus dihitung sebagai `komitmen_po` di `get_variance_report`, dan `cost_center` proyeknya **diblokir untuk dinonaktifkan** oleh `assert_cost_center_safe_to_deactivate` (`routes/project_api.py:107`).
- **Vonis Simulasi 2:** **`ANOMALI / CACAT`** — Tidak ada reaktivasi vendor non-aktif, `import_vendor` melakukan partial commit tanpa validasi `is_valid_npwp`, PO non-GL tersandera `check_period_lock` saat post/void, dan ketiadaan *short-close* menyandera PO `PARTIAL` serta penutupan proyeknya.

### Simulasi 3 — Realisasi RAB -> PO -> Invoice (`get_variance_report`)

- **Skenario Angka:**
  - `pagu` komponen RAB = `Rp 50.000.000` (`5.000.000.000` sen).
  - PO (`POSTED` -> status `'OUTSTANDING'`, lalu setelah faktur menjadi `'PARTIAL'`) = `Rp 40.000.000` (`4.000.000.000` sen), menaut `rab_komponen_kode`.
  - Faktur 1 (terkait PO) = `Rp 25.000.000` (`OUTSTANDING`, menaut `rab_komponen_kode`).
  - Faktur 2 (pembelian langsung non-PO) = `Rp 5.000.000` (`OUTSTANDING`, menaut `rab_komponen_kode`).
  - Petty Cash (KELUAR + SPJ `PERTANGGUNGJAWABAN` `LUNAS` non-void) = `Rp 2.000.000`, menaut `rab_komponen_kode`.
- **Perhitungan Ekspektasi Bisnis:**
  - Realisasi aktual = `Rp 25.000.000 + Rp 5.000.000 + Rp 2.000.000 = Rp 32.000.000`.
  - Sisa komitmen PO yang belum difakturkan = `Rp 40.000.000 - Rp 25.000.000 = Rp 15.000.000`.
  - Total serapan efektif (realisasi + sisa komitmen PO terbuka) = `Rp 32.000.000 + Rp 15.000.000 = Rp 47.000.000` (sisa anggaran bebas = `Rp 3.000.000`).
- **Trace Kode Aktual (`core/po_match_service.py:353-451`):**
  - `pagu` (`line 423`): `5_000_000_000` (`Rp 50.000.000`).
  - `kom` (`lines 353-367`): status PO adalah `'PARTIAL'` (masuk di `IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')`) -> `komitmen_po = 4_000_000_000` (`Rp 40.000.000`, yaitu **nilai bruto PO awal, tidak dikurangi Rp 25.000.000 yang sudah menjadi faktur**).
  - `rea_inv` (`lines 368-383`): `2_500_000_000 + 500_000_000 = 3_000_000_000` (`Rp 30.000.000`).
  - `rea_pc` (`lines 384-416`): `200_000_000` (`Rp 2.000.000`).
  - `rea_total` (`line 427`): `3_000_000_000 + 200_000_000 = 3_200_000_000` (`Rp 32.000.000`).
  - `deviasi_pagu_vs_realisasi` (`line 449`): `3_200_000_000 - 5_000_000_000 = -1_800_000_000` (`-Rp 18.000.000`).
  - `flag` (`lines 433-438`): `3_200_000_000 > 5_000_000_000` (False) dan `4_000_000_000 > 5_000_000_000` (False) -> **`'OK'`**.
- **Evaluasi Hasil:**
  1. `realisasi_total` bernilai **`Rp 32.000.000`** — **TIDAK terjadi double-counting** di dalam `realisasi_total` karena `komitmen_po` (`Rp 40.000.000`) tidak dijumlahkan ke `realisasi_total`.
  2. **Namun ada 2 celah pelaporan & 1 celah UI:**
     - **Komitmen bruto tidak dikurangi realisasi PO-linked:** `komitmen_po` tetap menampilkan `Rp 40.000.000` (bukan sisa komitmen `Rp 15.000.000`), sehingga angka serapan total `Rp 47.000.000` tidak ditampilkan dan jika `realisasi_non_po` tinggi (misal `Rp 20.000.000` + sisa PO `Rp 15.000.000` + invoice PO `Rp 25.000.000` = `Rp 60.000.000`), `flag` tetap `'OK'` selama `kom <= 50jt` dan `rea_total <= 50jt`!
     - **Bruto vs Net pada `pil.nominal`:** Jika ada diskon baris atau PPN non-kreditabel, `realisasi_invoice` mengambil `pil.nominal` bruto bukan beban neto aktual.
     - **Keterputusan UI:** Jika PO dan Faktur dibuat melalui UI `PurchaseOrdersPage.jsx` dan `PurchaseInvoicesPage.jsx`, keduanya tidak memiliki field input `rab_komponen_kode`, sehingga `komitmen_po` dan `realisasi_invoice` akan bernilai **`0`** kecuali disuntikkan langsung ke API/DB.
- **Vonis Simulasi 3:** **`RISIKO KONDISIONAL`** — Bebas *double-counting* pada `realisasi_total`, namun *blindspot* eksposur anggaran (`sisa komitmen PO + realisasi`) dan keterputusan UI membuat metrik komitmen PO di laporan RAB rawan menyesatkan atau kosong di operasional harian.

---

## BAGIAN 7 — RINGKASAN TEMUAN FILE 02A & KLASIFIKASI FILTER PROPORSIONALITAS

| ID Temuan | Judul Singkat | Lokasi Kode Verbatim | Tingkat Keparahan | Akar Mengapa Gagal (Gejala vs Cacat Alur/Desain) | Dampak Akuntansi / Operasional (Blast Radius) | Klasifikasi Proporsionalitas |
|---|---|---|---|---|---|---|
| `P2P-02A-01` | Preview & Cetak PDF PO Crash untuk Semua PO Posted | `routes/purchase_order_api.py:350, 383, 400-408`; `core/pdf_generator.py:18, 145-147`; `core/audit_service.py:131-142` | `KRITIS` | **Cacat Alur / Kontrak API:** `purchase_order_api.py` melempar status PO (`OUTSTANDING`/`OPEN`/`PARTIAL`/`CLOSED`) ke renderer yang hanya menerima `DRAFT/POSTED/VOID`, serta memanggil `render_and_record_document` dengan argumen & return-type lama. | Fitur cetak & preview PO PDF gagal 100% setelah PO di-POST; `po-print` selalu crash `TypeError` di semua status. | `SURGICAL FIX` |
| `P2P-02A-02` | `create_instant_cash` By-Pass `validate_po_link` & `sync_po_status` | `routes/purchase_api.py:219, 1916-1921, 2112, 2455-2456` | `KRITIS` | **Cacat Alur / Tambalan Terlewat:** Saat PO-Match ditambahkan ke `create_invoice` dan `void_purchase_invoice`, jalur `create_instant_cash` diberi field `po_kode` di `InstantCashBody` & `INSERT`, tetapi tidak dipasangi hook `validate_po_link` & `sync_po_status`. | Pembelian tunai bisa menaut PO `VOID`/`CLOSED`/cabang lain dan tidak pernah memperbarui status/konsumsi PO. | `SURGICAL FIX` |
| `P2P-02A-03` | Anarki Status `OUTSTANDING` vs `OPEN` di PO | `routes/purchase_order_api.py:55-57, 281`; `core/po_match_service.py:36, 259, 269`; `frontend-v2/src/pages/PurchaseOrdersPage.jsx:656, 911` | `TINGGI` | **Cacat Desain Status:** `post_purchase_order` menulis `OUTSTANDING`, sedangkan `sync_po_status` menulis `OPEN` saat konsumsi 0 (misal setelah faktur di-void). | PO berstatus `OPEN` hilang dari filter API `status=OUTSTANDING` dan kehilangan tombol `VOID` di UI detail. | `SURGICAL FIX` |
| `P2P-02A-04` | Tidak Ada Mekanisme Short-Close pada PO `PARTIAL` | `routes/purchase_order_api.py:288-306`; `routes/project_api.py:99-116`; `core/po_match_service.py:252-277` | `TINGGI` | **Cacat Rancangan Alur:** Siklus PO hanya menyediakan `VOID` (ditolak jika `PARTIAL`) dan `CLOSED` otomatis jika 100% tertagih, tanpa aksi tutup paksa (*short-close*) bila vendor batal kirim sisa barang. | Sisa komitmen PO `PARTIAL` menggantung selamanya dan menyandera penutupan `cost_center` proyek terkait. | `SURGICAL FIX` |
| `P2P-02A-05` | `sync_po_status` Bandingkan `pi.total` (Gross+PPN-PPh) vs `po.total` (DPP Murni) | `core/po_match_service.py:215-226, 262-265`; `routes/purchase_order_api.py:122` | `TINGGI` | **Cacat Desain Matching:** PO tidak mengenal pajak/diskon (`po.total` = DPP), sementara `get_po_consumption` menjumlah `pi.total` (DPP + PPN - PPh) dan `sync_po_status` menutup PO jika `total_ditagih >= total_po`. | Faktur ber-PPN 11% dapat menutup PO (`CLOSED`) lebih cepat sebelum seluruh kuantitas/DPP PO ditagih. | `SURGICAL FIX` |
| `P2P-02A-06` | Pembulatan Float `round()` & Truncation `int(SUM(pol.harga * pol.qty))` | `routes/purchase_order_api.py:122, 203, 331`; `core/po_match_service.py:177, 190, 357`; `frontend-v2/src/pages/PurchaseOrdersPage.jsx:401, 505` | `SEDANG` | **Luput Standardisasi Moneter:** Perhitungan PO melewati `core/money.py` (`multiply_money`/`Decimal ROUND_HALF_UP`), memakai float Python `round()` dan `int(REAL)` di pembacaan SQL. | Terjadi selisih 1 sen antara `purchase_orders.total` dan `get_po_consumption`/`get_variance_report` pada harga/qty pecahan. | `SURGICAL FIX` |
| `P2P-02A-07` | `check_period_lock` Menyandera `post` & `void` PO Non-GL | `routes/purchase_order_api.py:273, 280, 301` | `SEDANG` | **Benturan Aturan:** Meski kode sendiri mencatat PO bukan jurnal GL (`line 280`), `post` dan `void` tetap memanggil `check_period_lock(c, po['tanggal'])`. | PO lama di periode `LOCKED` tidak dapat disahkan maupun dibatalkan, mengunci operasional & penutupan proyek. | `SURGICAL FIX` |
| `P2P-02A-08` | `validate_po_link` Tidak Cek Kecocokan `vendor_kode` & `qty` Sisa | `core/po_match_service.py:51-80` | `SEDANG` | **Desain Lunak Terlalu Longgar:** `validate_po_link` tidak memeriksa `po.vendor_kode == pi.vendor_kode` maupun peringatan/batas sisa qty. | Faktur untuk Vendor B dapat menaut PO milik Vendor A dan merusak pelacakan konsumsi PO. | `SURGICAL FIX` |
| `P2P-02A-09` | Wadah `vendor_contracts` & `vendor_contract_billings` Kosong Tanpa Router/UI | `migrations/runner.py:2826-2942`; `config/numbering_defaults.json:355-371`; `routes/coa_api.py:567-580` | `TINGGI` | **Cacat Rancangan / Modul Belum Dibangun:** DDL DBV-87 sudah siap untuk kontrak subkontraktor (DP, progres, BAP, retensi, masa pemeliharaan), tetapi router & UI belum ada; UI PO mempromosikan diri untuk subkontraktor. | Memaksa subkontrak ber-retensi ke PO/PI melanggar kodrat wadah dan menghilangkan pencatatan Utang Retensi dari Neraca. | `PARKIR SADAR (DBV-88)` / `JALUR ALTERNATIF OPERASIONAL` (PO Jasa hanya untuk kontrak flat tanpa retensi; subkon ber-retensi wajib via jurnal manual `JU` sampai modul SPK dibangun) |
| `P2P-02A-10` | Wadah `vendor_bank_accounts` Menganggur vs Kolom Legacy `vendors.bank_*` | `migrations/runner.py:496-498, 1824-1833`; `routes/partner_api.py:142-144, 176-178, 574`; `frontend-v2/src/pages/VendorsPage.jsx:570-586` | `SEDANG` | **Migrasi Skema Setengah Jalan:** Tabel relasional `vendor_bank_accounts` sudah dibuat di DDL, tetapi seluruh CRUD & UI masih mengikat 3 kolom legacy yang bertanda `TO BE DEPRECATED`. | Vendor tidak bisa memiliki >1 rekening bank dan pencairan pembayaran tidak memvalidasi rekening tujuan vendor. | `PARKIR SADAR (DBV-88)` / `JALUR ALTERNATIF OPERASIONAL` (gunakan 1 rekening utama di kolom legacy `vendors.bank_*` hingga multi-bank diaktifkan) |
| `P2P-02A-11` | `import_vendor` Partial Commit, Tanpa Validasi NPWP/Kode, & Error FK Tersamar | `routes/partner_api.py:148-149, 168-182, 414-489`; `core/models.py:66-104` | `TINGGI` | **Luput Validasi & Transaksi:** Loop Excel menelan exception per baris di dalam satu transaksi DB, tidak memanggil `is_valid_npwp`/`validate_kode_format`, dan `post_vendor` menyamarkan FK error sebagai duplikat kode. | Import sebagian ter-commit saat ada baris gagal (plus sequence counter naik sia-sia), serta master kotor masuk tanpa validasi NPWP/COA/termin. | `SURGICAL FIX` |
| `P2P-02A-12` | Tidak Ada Reaktivasi Vendor Non-Aktif & Lubang Guard `del_vendor` | `routes/partner_api.py:99, 168-230` | `SEDANG` | **Cacat Alur Master:** `del_vendor` mengeset `is_active=0` tanpa ada endpoint/UI reaktivasi dan tanpa cek 404; `del_vendor`/`precheck` mengabaikan `payment_out_header` & `vendor_contracts`, namun memblokir dokumen `VOID`. | Staf salah nonaktifkan vendor tidak bisa memulihkannya (dan tidak bisa buat ulang kode yang sama); vendor dengan histori `VOID` ikut terblokir permanen. | `SURGICAL FIX` |
| `P2P-02A-13` | `get_variance_report` Blindspot Eksposur Komitmen & Terputus dari UI | `core/po_match_service.py:353-451`; `frontend-v2/src/pages/PurchaseOrdersPage.jsx:1123-1231`; `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` | `SEDANG` | **Cacat Desain Metrik & Keterputusan UI:** `komitmen_po` dihitung bruto (tidak dikurangi PO yang sudah difakturkan), `realisasi_invoice` memakai `pil.nominal` bruto sebelum diskon/PPN diserap, dan UI PO/PI tidak punya input `rab_komponen_kode` maupun tampilan laporan `rab-realization`. | Risiko *over-budget* kombinasi sisa PO + non-PO lolos sebagai `'OK'`, dan pengguna UI tidak bisa menautkan PO ke komponen RAB sama sekali. | `SURGICAL FIX` |
| `P2P-02A-14` | Atribut Pasif Tanpa Penegakan: `nominal_limit_kredit`, `default_coa_kode`, & `payment_term_kode` PO | `core/models.py:81-83`; `routes/partner_api.py:110, 580`; `routes/purchase_order_api.py:126, 139`; `routes/purchase_api.py:589, 619` | `RENDAH` | **Desain Fitur Tidak Tuntas:** Field disediakan di master vendor & UI, termasuk `float(from_sen(v['nominal_limit_kredit']))`, tetapi `nominal_limit_kredit` dan `vendors.default_coa_kode` tidak dipakai di PO/Faktur, dan `payment_term_kode` PO tidak dihitung backend. | Ekspektasi pengguna atas plafon kredit vendor dan auto-termin PO di backend tidak terpenuhi; konversi `float` pada `from_sen` melanggar disiplin moneter. | `JALUR ALTERNATIF OPERASIONAL` / `SURGICAL FIX` |
| `P2P-02A-15` | `purchase_orders` Minus Audit Mutasi (`created_by` Selalu `'system'`, Tanpa `coa_kode`/`inv_item_kode` Guard) | `routes/purchase_order_api.py:124-146, 205-231, 370`; `migrations/runner.py:1536-1559` | `RENDAH` | **Luput Validasi & Audit:** `create_purchase_order` tidak mengisi `created_by`, tidak memvalidasi `coa_kode`/`inv_item_kode`/`rab_komponen_kode` sebelum INSERT, dan `qty` boleh `None` di Pydantic. | Cetakan PO selalu menampilkan pembuat `'system'`, input COA/item invalid memicu HTTP 500 FK error, dan baris PO bisa tersimpan dengan `qty = NULL`. | `SURGICAL FIX` |

---

## BAGIAN 8 — BUKTI KESELAMATAN AKHIR

Output terminal mentah SHA256 `dbx\coffee - REMBRANDT.db` SESUDAH observasi, `git status --short audit_reports/blind_p2p_radius/`, `git status -u --short audit_reports/blind_p2p_radius/`, daftar file di `audit_reports\blind_p2p_radius`, dan `git diff --stat` pada berkas target:

```powershell
PS> (Get-FileHash -Path 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256).Hash; git status --short audit_reports/blind_p2p_radius/; git status -u --short audit_reports/blind_p2p_radius/; Get-ChildItem -Name audit_reports\blind_p2p_radius
1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
?? audit_reports/blind_p2p_radius/
?? audit_reports/blind_p2p_radius/01_peta_radius_p2p.md
?? audit_reports/blind_p2p_radius/02A_hulu_master_vendor_po_dan_kodrat_wadah.md
01_peta_radius_p2p.md
02A_hulu_master_vendor_po_dan_kodrat_wadah.md
```

```powershell
PS> git diff --stat -- routes/partner_api.py core/models.py routes/purchase_order_api.py routes/purchase_order_models.py core/po_match_service.py
 core/po_match_service.py     | 146 ++++++++++++++++++++++++++++++++++---------
 routes/partner_api.py        |  97 ++++++++++++++++++----------
 routes/purchase_order_api.py |  20 ++++--
 3 files changed, 195 insertions(+), 68 deletions(-)
```

Catatan status working tree: seluruh `M` pada `git diff --stat` / `git status --short` merupakan status pra-eksisting repositori sebelum sesi ini (termasuk konversi LF/CRLF pada working copy); 0 berkas kode, konfigurasi, maupun database dimodifikasi pada sesi ini. Satu-satunya berkas baru yang dibuat pada sesi ini adalah `audit_reports/blind_p2p_radius/02A_hulu_master_vendor_po_dan_kodrat_wadah.md`, dan SHA256 `dbx\coffee - REMBRANDT.db` sebelum dan sesudah observasi identik 100%: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.
