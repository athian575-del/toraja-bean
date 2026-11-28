# Laporan Eksekusi Keranjang B / Siklus B2 (`[BRANCH-01]`)

## Indeks Ringkas Bukti

| Bagian / Berkas | Klaim yang Dibuktikan |
|---|---|
| `00_laporan_b2.md` §1 | SHA-256 `dbx\coffee - REMBRANDT.db` sebelum dan sesudah eksekusi tetap identik (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`). |
| `00_laporan_b2.md` §2 | `git diff` hanya menyentuh 2 berkas produksi target (`routes/report_pdf_api.py` dan `routes/arus_kas_api.py`) sesuai ruang lingkup; 0 perubahan DDL. |
| `00_laporan_b2.md` §3 | Isi akhir utuh fungsi yang berubah (`_purchase_payment_disbursement_context` dan `_collect_kas_coa` + import `get_head_branch_id`) serta bukti verbatim isolasi `branch_id` pada pemanggil di `routes/arus_kas_api.py` dan `routes/dashboard_api.py`. |
| `00_laporan_b2.md` §4 | Foto Sebelum `py -m pytest tests/test_wave6b2_branch_hq_bank_accounts.py -v` membuktikan kegagalan lookup `bank_accounts` HQ di node Non-HQ (`4 failed, 1 passed`). |
| `00_laporan_b2.md` §5 | Foto Sesudah `py -m pytest tests/test_wave6b2_branch_hq_bank_accounts.py -v` lulus 100% (`5 passed, 0 failed`). |
| [01_lampiran_regresi_24_suite.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B2_branch_01/01_lampiran_regresi_24_suite.md) | Output mentah utuh 24 suite regresi resmi (23 suite Wave 1A–5D + `tests/test_wave6b1_rbac_pdf_print_guards.py`): `173 passed, 0 failed, 0 skipped`. |
| `00_laporan_b2.md` §6 | Output mentah utuh `git status --short` membuktikan hanya `routes/__init__.py` (B1) + 2 berkas target B2 yang termodifikasi di kode produksi. |

---

## 1. Verifikasi Integritas Database Produksi (SHA-256 Awal & Akhir)

**Perintah Awal (sebelum perubahan):**
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```
**Output Mentah Utuh Awal:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

**Perintah Akhir (setelah seluruh edit dan uji regresi 24 suite selesai):**
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```
**Output Mentah Utuh Akhir:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## 2. `git diff routes/report_pdf_api.py routes/arus_kas_api.py` (Mentah Utuh)

**Perintah:**
```powershell
git diff routes/report_pdf_api.py routes/arus_kas_api.py
```
**Output Mentah Utuh:**
```diff
warning: in the working copy of 'routes/arus_kas_api.py', LF will be replaced by CRLF the next time Git touches it
diff --git a/routes/arus_kas_api.py b/routes/arus_kas_api.py
index c4af7f2c..7d8738e0 100644
--- a/routes/arus_kas_api.py
+++ b/routes/arus_kas_api.py
@@ -20,7 +20,7 @@ from typing import Optional
 from fastapi import APIRouter, HTTPException, Query
 from core.db_adapter import db, rows, row
 from core.money import from_sen, to_sen
-from core.settings import get_current_branch_id, get_setting
+from core.settings import get_current_branch_id, get_head_branch_id, get_setting
 from core.utils import iter_chunks
 from gl_engine.policy import build_report_filter
 from gl_engine.reports import period_bounds, general_ledger
@@ -484,7 +484,8 @@ def _collect_kas_coa(c, branch_id: int) -> list:
     secara struktural DILARANG KERAS masuk ke dalam kas/setara kas, 
     bahkan jika disalahkonfigurasi di settings atau dinamai mengandung kata 'Kas'.
     """
-    # 1. Rekening Bank Resmi
+    # 1. Rekening Bank Resmi (Master Korporat HQ)
+    head_branch_id = get_head_branch_id(c)
     bank_coas = rows(c.execute("""
         SELECT ba.coa_kode, c.nama AS coa_nama, 'bank' AS tipe,
                ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
@@ -492,7 +493,7 @@ def _collect_kas_coa(c, branch_id: int) -> list:
         JOIN coa c ON c.kode = ba.coa_kode
         WHERE ba.is_active = 1
           AND ba.branch_id = ?
-    """, (branch_id,)).fetchall())
+    """, (head_branch_id,)).fetchall())
 
     all_coas = {r["coa_kode"]: r for r in bank_coas}
 
diff --git a/routes/report_pdf_api.py b/routes/report_pdf_api.py
index d12cb099..ce9e4ca8 100644
--- a/routes/report_pdf_api.py
+++ b/routes/report_pdf_api.py
@@ -2489,6 +2489,7 @@ def print_ap_voucher_pdf(kode: str, output_format: str = "PDF", user: dict = Dep
 
 def _purchase_payment_disbursement_context(c, kode: str, generated_by: str = "") -> dict:
     branch_id = get_current_branch_id(c)
+    head_branch_id = get_head_branch_id(c)
     pmt = row(c.execute(
         """SELECT p.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
                   b.telp as branch_telp, b.hp as branch_hp, v.nama as vendor_nama,
@@ -2496,9 +2497,9 @@ def _purchase_payment_disbursement_context(c, kode: str, generated_by: str = "")
            FROM payment_out_header p
            JOIN branches b ON p.branch_id = b.branch_id
            LEFT JOIN vendors v ON p.vendor_kode = v.kode
-           LEFT JOIN bank_accounts ba ON ba.kode = p.bank_account_kode AND ba.branch_id = p.branch_id
+           LEFT JOIN bank_accounts ba ON ba.kode = p.bank_account_kode AND ba.branch_id = ?
            LEFT JOIN journal_header jh ON jh.kode = p.journal_kode AND jh.branch_id = p.branch_id
-           WHERE p.kode = ? AND p.branch_id = ?""", (kode, branch_id)
+           WHERE p.kode = ? AND p.branch_id = ?""", (head_branch_id, kode, branch_id)
     ).fetchone())
     
     if not pmt:
```

---

## 3. Isi Akhir Utuh Berkas Target & Bukti Isolasi Pemanggil

### A. `routes/report_pdf_api.py` (`L35` & `_purchase_payment_disbursement_context`, `L2490-2596`)

```python
# L35:
from core.settings import get_current_branch_id, get_head_branch_id

# L2490-2596:
def _purchase_payment_disbursement_context(c, kode: str, generated_by: str = "") -> dict:
    branch_id = get_current_branch_id(c)
    head_branch_id = get_head_branch_id(c)
    pmt = row(c.execute(
        """SELECT p.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota,
                  b.telp as branch_telp, b.hp as branch_hp, v.nama as vendor_nama,
                  ba.bank_nama, jh.created_by as journal_created_by, jh.approved_by as journal_approved_by
           FROM payment_out_header p
           JOIN branches b ON p.branch_id = b.branch_id
           LEFT JOIN vendors v ON p.vendor_kode = v.kode
           LEFT JOIN bank_accounts ba ON ba.kode = p.bank_account_kode AND ba.branch_id = ?
           LEFT JOIN journal_header jh ON jh.kode = p.journal_kode AND jh.branch_id = p.branch_id
           WHERE p.kode = ? AND p.branch_id = ?""", (head_branch_id, kode, branch_id)
    ).fetchone())
    
    if not pmt:
        raise HTTPException(404, "Pembayaran hutang tidak ditemukan")
        
    branch_ctx = {
        "name": pmt["branch_nama"],
        "address": "\n".join(value for value in (pmt.get("branch_alamat"), pmt.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (pmt.get("branch_telp"), pmt.get("branch_hp")) if value),
    }
    
    lines = [row(l) for l in c.execute(
        """SELECT pl.*, pi.keterangan as inv_keterangan, pi.tanggal as inv_tanggal
           FROM payment_out_lines pl
           LEFT JOIN purchase_invoices pi ON pl.purchase_invoice_kode = pi.kode
           WHERE pl.header_kode = ? AND pl.branch_id = ?
           ORDER BY pl.id""", (kode, branch_id)
    ).fetchall()]

    inv_kodes = list(dict.fromkeys(r["purchase_invoice_kode"] for r in lines if r.get("purchase_invoice_kode")))
    inv_vendor_map: dict[str, str] = {}
    if inv_kodes:
        for chunk in iter_chunks(inv_kodes, 500):
            ph = ",".join("?" for _ in chunk)
            for inv_r in c.execute(
                f"SELECT kode, vendor_kode FROM purchase_invoices WHERE kode IN ({ph}) AND branch_id=?",
                (*chunk, branch_id),
            ).fetchall():
                inv_vendor_map[inv_r["kode"]] = inv_r["vendor_kode"]

    printable_rows = []
    allocated_sum = 0
    for r in lines:
        inv_kode = r.get("purchase_invoice_kode")
        if inv_kode:
            if inv_kode not in inv_vendor_map or inv_vendor_map[inv_kode] != pmt["vendor_kode"]:
                raise HTTPException(409, f"Faktur {inv_kode} bukan dokumen milik vendor {pmt['vendor_kode']}")
        nominal = int(r.get("nominal_alokasi") or 0)
        allocated_sum += nominal
        printable_rows.append({
            "no": r["id"],
            "invoice": r.get("purchase_invoice_kode") or "-",
            "keterangan": r.get("keterangan") or r.get("inv_keterangan") or "Pelunasan Tagihan",
            "nominal": nominal,
        })
        
    total_sen = int(pmt.get("nominal_total") or 0)
    if allocated_sum != total_sen:
        raise HTTPException(409, f"Total alokasi ({allocated_sum}) tidak sama dengan total pembayaran ({total_sen})")
    
    raw_status = (pmt.get("status") or "").upper()
    if raw_status == "VOID":
        doc_status = "VOID"
    elif raw_status == "POSTED":
        doc_status = "POSTED"
    else:
        doc_status = "DRAFT"
    
    return {
        "branch": branch_ctx,
        "document": {
            "type": "AP_DISBURSEMENT_SLIP",
            "title": "Bukti Pembayaran Hutang Usaha",
            "subtitle": "Pengeluaran Kas/Bank",
            "number": pmt["kode"],
            "date": pmt["tanggal"],
            "status": doc_status,
            "metadata": [
                {"label": "Dibayarkan kepada", "value": f"{pmt.get('vendor_kode') or ''} - {pmt.get('vendor_nama') or ''}".strip(" -")},
                {"label": "Metode Pembayaran", "value": pmt.get("payment_method_kode") or "-"},
                {"label": "Rekening Bank", "value": f"{pmt.get('bank_account_kode') or ''} - {pmt.get('bank_nama') or ''}".strip(" -") or "-"},
                {"label": "No. Referensi", "value": pmt.get("no_ref_eksternal") or "-"},
            ],
        },
        "columns": [
            {"key": "no", "label": "No", "width": "12mm", "align": "center"},
            {"key": "invoice", "label": "No. Faktur", "width": "35mm"},
            {"key": "keterangan", "label": "Keterangan"},
            {"key": "nominal", "label": "Alokasi Bayar", "kind": "money", "align": "right", "width": "35mm"},
        ],
        "rows": printable_rows,
        "totals": [
            {"label": "Total Pembayaran", "value": total_sen, "kind": "money"},
        ],
        "total_sen": total_sen,
        "notes": pmt.get("keterangan") or "",
        "signatures": [
            {"role": "Dibayarkan oleh", "name": pmt.get("created_by") or pmt.get("journal_created_by") or "Kasir"},
            {"role": "Diterima oleh", "name": pmt.get("vendor_nama") or ""},
            {"role": "Disetujui oleh", "name": pmt.get("journal_approved_by") or ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }
```

### B. `routes/arus_kas_api.py` (`L20-27` & `_collect_kas_coa`, `L475-564`)

```python
# L20-27:
from fastapi import APIRouter, HTTPException, Query
from core.db_adapter import db, rows, row
from core.money import from_sen, to_sen
from core.settings import get_current_branch_id, get_head_branch_id, get_setting
from core.utils import iter_chunks
from gl_engine.policy import build_report_filter
from gl_engine.reports import period_bounds, general_ledger

# L475-564:
def _collect_kas_coa(c, branch_id: int) -> list:
    """
    Kumpulkan semua COA kas/setara kas secara BLIND (Zero-Semantic Model).
    Berdasarkan PSAK 2 / Arsitektur ERP Modern:
    1. Rekening Bank aktif dari bank_accounts (Master Korporat Universal).
    2. Akun kas fisik dari coa dengan anchor_1 = 'ROLE_CASH_PHYSICAL' dan is_active = 1.
    
    Guards Integritas Mutlak:
    Akun Kasbon/Uang Muka Karyawan bertaksonomi 'ROLE_ADVANCE_EMPLOYEE' (Piutang) 
    secara struktural DILARANG KERAS masuk ke dalam kas/setara kas, 
    bahkan jika disalahkonfigurasi di settings atau dinamai mengandung kata 'Kas'.
    """
    # 1. Rekening Bank Resmi (Master Korporat HQ)
    head_branch_id = get_head_branch_id(c)
    bank_coas = rows(c.execute("""
        SELECT ba.coa_kode, c.nama AS coa_nama, 'bank' AS tipe,
               ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
        FROM bank_accounts ba
        JOIN coa c ON c.kode = ba.coa_kode
        WHERE ba.is_active = 1
          AND ba.branch_id = ?
    """, (head_branch_id,)).fetchall())

    all_coas = {r["coa_kode"]: r for r in bank_coas}

    # 2. Kas Fisik Murni berdasarkan taksonomi struktural (anchor_1 = 'ROLE_CASH_PHYSICAL')
    kas_fisik_coas = rows(c.execute("""
        SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe,
               c.nama AS keterangan
        FROM coa c
        WHERE c.anchor_1 = 'ROLE_CASH_PHYSICAL' AND c.is_active = 1 AND c.is_leaf = 1
    """).fetchall())

    has_taxonomy = len(kas_fisik_coas) > 0
    for kf in kas_fisik_coas:
        if kf["coa_kode"] not in all_coas:
            all_coas[kf["coa_kode"]] = kf

    # 3. Fallback konfigurasi settings jika anchor_1 belum di-seed (backward-compatibility untuk tes/fixture unseeded)
    if not has_taxonomy:
        akun_kk = get_setting(c, "akun_kas_kecil", default=None)
        if akun_kk and akun_kk not in all_coas:
            c_row = row(c.execute(
                "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas_kecil' AS tipe, 'Kas Kecil' AS keterangan, c.anchor_1 "
                "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
                (akun_kk,)
            ).fetchone())
            # Guard: Tolak akun piutang/kasbon/advances
            a1 = (c_row.get("anchor_1") or "").strip() if c_row else ""
            if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
                all_coas[akun_kk] = {
                    "coa_kode": c_row["coa_kode"],
                    "coa_nama": c_row["coa_nama"],
                    "tipe": "kas_kecil",
                    "keterangan": c_row["keterangan"],
                }

        akun_kas = get_setting(c, "akun_kas", default=None)
        if akun_kas and akun_kas not in all_coas:
            c_row = row(c.execute(
                "SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, 'Kas Utama' AS keterangan, c.anchor_1 "
                "FROM coa c WHERE c.kode = ? AND c.is_active = 1",
                (akun_kas,)
            ).fetchone())
            a1 = (c_row.get("anchor_1") or "").strip() if c_row else ""
            if c_row and not a1.startswith("ROLE_ADVANCE") and not a1.startswith("ROLE_RECEIVABLE"):
                all_coas[akun_kas] = {
                    "coa_kode": c_row["coa_kode"],
                    "coa_nama": c_row["coa_nama"],
                    "tipe": "kas",
                    "keterangan": c_row["keterangan"],
                }

    # 4. Fallback discovery jika database sepenuhnya kosong / master belum dikonfigurasi
    if not all_coas:
        fallback_coas = rows(c.execute("""
            SELECT c.kode AS coa_kode, c.nama AS coa_nama, 'kas' AS tipe, c.nama AS keterangan
            FROM coa c
            JOIN coa_categories cat ON cat.id = c.category_id
            WHERE c.is_active = 1 AND c.is_leaf = 1
              AND cat.report_type = 'BS'
              AND cat.normal_balance = 'D'
              AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_ADVANCE%'
              AND COALESCE(c.anchor_1, '') NOT LIKE 'ROLE_RECEIVABLE%'
              AND (UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_CASH%' OR UPPER(COALESCE(c.anchor_1, '')) LIKE 'ROLE_BANK%')
        """).fetchall())
        for fc in fallback_coas:
            all_coas[fc["coa_kode"]] = fc

    return list(all_coas.values())
```

### C. Bukti Isolasi `branch_id` pada Pemanggil `_collect_kas_coa`

1. **`routes/arus_kas_api.py`** (`cash_flow_statement` L272–363, `_resolve_kas_saldo_awal_sen` L566–586, `_calc_opening_kas` L589–619, `_calc_neraca_kas` L622–645):
   - `cash_flow_statement` memanggil `_collect_kas_coa(c, branch_id)` (L272), lalu seluruh query GL dan `saldo_awal` memfilter berdasarkan `branch_id` aktif (bukan `head_branch_id`):
```python
# routes/arus_kas_api.py L285-315:
    opening_sen = _calc_opening_kas(c, coa_kode_list, year, start_date, branch_id)

    # ── 3. Semua mutasi kas/bank pada periode (standar Historical Cut-Off & kebal annual_closing%) ──
    period_jf = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    rows_data = rows(c.execute(f"""
        SELECT
            jh.source_type,
            jh.kode   AS jh_kode,
            jh.tanggal,
            jh.keterangan,
            jl.coa_kode,
            c.nama    AS coa_nama,
            jl.debit,
            jl.kredit,
            jh.reversal_of_kode
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        JOIN coa c ON c.kode = jl.coa_kode
        WHERE jl.coa_kode IN ({placeholders})
          AND {period_jf.sql}
          AND jl.branch_id = ?
          AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'
        ORDER BY jh.tanggal ASC, jh.kode ASC
    """, coa_kode_list + list(period_jf.params) + [branch_id]).fetchall())

# routes/arus_kas_api.py L573-585 (_resolve_kas_saldo_awal_sen):
    sa_row = c.execute(f"""
        SELECT COALESCE(SUM(
            COALESCE(sa_year.debit, sa_mon.debit, 0)
            - COALESCE(sa_year.kredit, sa_mon.kredit, 0)
        ), 0) AS net
        FROM coa
        LEFT JOIN saldo_awal sa_year
          ON sa_year.coa_kode = coa.kode AND sa_year.periode = ? AND sa_year.branch_id = ?
        LEFT JOIN saldo_awal sa_mon
          ON sa_mon.coa_kode = coa.kode AND sa_mon.periode = ? AND sa_mon.branch_id = ?
        WHERE coa.kode IN ({ph})
    """, [str(year), branch_id, f"{year}-01", branch_id] + coa_kode_list).fetchone()
```

2. **`routes/dashboard_api.py`** (`get_dashboard` L63, L78–85, L115–149):
   - Memanggil `_collect_kas_coa(c, branch_id)` pada L115 dengan `branch_id = get_current_branch_id(c)`, lalu mutasi GL (`jl.branch_id = ?` + `jh_filter`) dan `saldo_awal` (`sa_year.branch_id = ?` & `sa_mon.branch_id = ?`) 100% difilter `branch_id` aktif:
```python
# routes/dashboard_api.py L113-149:
        # Kas & Setara Kas Murni (PSAK 2 / Laporan Arus Kas / Neraca)
        # Sumber kebenaran universal: _collect_kas_coa (bank_accounts aktif + settings akun_kas & akun_kas_kecil)
        kas_coas = _collect_kas_coa(c, branch_id)
        liquid_groups = []
        bank_items = []
        petty_items = []
        cash_bank_val = to_money(0)
        cash_petty_val = to_money(0)

        kas_coa_kodes = [it.get("coa_kode") for it in kas_coas if it.get("coa_kode")]
        kas_mut_map: dict[str, int] = {}
        kas_sa_map: dict[str, int] = {}
        if kas_coa_kodes:
            for chunk in iter_chunks(kas_coa_kodes, 500):
                ph_k = ",".join("?" * len(chunk))
                for mr in rows(c.execute(
                    f"SELECT jl.coa_kode, COALESCE(SUM(jl.debit) - SUM(jl.kredit), 0) AS net "
                    f"FROM journal_lines jl "
                    f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                    f"WHERE jl.coa_kode IN ({ph_k}) AND {jh_filter.sql} "
                    f"AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id = ? "
                    f"GROUP BY jl.coa_kode",
                    list(chunk) + list(jh_params) + [branch_id],
                ).fetchall()):
                    kas_mut_map[mr["coa_kode"]] = int(mr["net"] or 0)
                for sr in rows(c.execute(
                    f"SELECT coa.kode AS coa_kode, "
                    f"COALESCE(SUM(COALESCE(sa_year.debit, sa_mon.debit, 0) - COALESCE(sa_year.kredit, sa_mon.kredit, 0)), 0) AS net "
                    f"FROM coa "
                    f"LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode = coa.kode AND sa_year.periode = ? AND sa_year.branch_id = ? "
                    f"LEFT JOIN saldo_awal sa_mon ON sa_mon.coa_kode = coa.kode AND sa_mon.periode = ? AND sa_mon.branch_id = ? "
                    f"WHERE coa.kode IN ({ph_k}) "
                    f"GROUP BY coa.kode",
                    [str(year), branch_id, f"{year}-01", branch_id] + list(chunk),
                ).fetchall()):
                    kas_sa_map[sr["coa_kode"]] = int(sr["net"] or 0)
```

---

## 4. Foto Sebelum (Sebelum Perbaikan 2 Berkas Target)

**Perintah:**
```powershell
py -m pytest tests/test_wave6b2_branch_hq_bank_accounts.py -v
```
**Output Mentah Utuh (`4 failed, 1 passed`):**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave6b2_branch_hq_bank_accounts.py::test_bkk_disbursement_context_non_hq_uses_hq_bank_master_and_isolates_hq_doc FAILED [ 20%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_bkk_disbursement_context_hq_returns_bank_nama PASSED [ 40%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_collect_kas_coa_and_arus_kas_non_hq_includes_hq_bank_and_isolates_gl FAILED [ 60%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_dashboard_non_hq_includes_hq_bank_with_strict_branch_gl_isolation FAILED [ 80%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_strict_two_way_anti_leakage_hq_vs_non_hq FAILED [100%]

================================== FAILURES ===================================
_ test_bkk_disbursement_context_non_hq_uses_hq_bank_master_and_isolates_hq_doc _

branch_env = <function branch_env.<locals>._activate at 0x000002C7695F6DA0>

    def test_bkk_disbursement_context_non_hq_uses_hq_bank_master_and_isolates_hq_doc(branch_env):
        branch_env(CBG_BRANCH_ID)
    
        with db() as c:
            ctx = _purchase_payment_disbursement_context(c, "PMT-CBG-01", generated_by="tester")
    
        assert ctx["branch"]["name"] == "Cabang Operasional 01"
        meta_map = {m["label"]: m["value"] for m in ctx["document"]["metadata"]}
>       assert meta_map["Rekening Bank"] == "BNK-001 - Bank BCA Pusat"
E       AssertionError: assert 'BNK-001' == 'BNK-001 - Bank BCA Pusat'
E         
E         - BNK-001 - Bank BCA Pusat
E         + BNK-001

tests\test_wave6b2_branch_hq_bank_accounts.py:223: AssertionError
__ test_collect_kas_coa_and_arus_kas_non_hq_includes_hq_bank_and_isolates_gl __

branch_env = <function branch_env.<locals>._activate at 0x000002C7695F7950>

    def test_collect_kas_coa_and_arus_kas_non_hq_includes_hq_bank_and_isolates_gl(branch_env):
        branch_env(CBG_BRANCH_ID)
    
        with db() as c:
            kas_coas = _collect_kas_coa(c, CBG_BRANCH_ID)
    
        coa_map = {r["coa_kode"]: r for r in kas_coas}
>       assert "11101" in coa_map, "Rekening bank aktif HQ wajib terdeteksi di node Cabang Non-HQ"
E       AssertionError: Rekening bank aktif HQ wajib terdeteksi di node Cabang Non-HQ
E       assert '11101' in {'11001': {'coa_kode': '11001', 'coa_nama': 'Kas Fisik Operasional', 'keterangan': 'Kas Fisik Operasional', 'tipe': 'kas'}}

tests\test_wave6b2_branch_hq_bank_accounts.py:250: AssertionError
___ test_dashboard_non_hq_includes_hq_bank_with_strict_branch_gl_isolation ____

branch_env = <function branch_env.<locals>._activate at 0x000002C7695F7CC0>

    def test_dashboard_non_hq_includes_hq_bank_with_strict_branch_gl_isolation(branch_env):
        branch_env(CBG_BRANCH_ID)
    
        dash = get_dashboard(year="2026")
        # Bank Cabang = SA 500.000 + 300.000 - 100.000 = 700.000
        # Kas Cabang  = SA 100.000 = 100.000
>       assert dash["cash_bank"] == Decimal("700000.00")
E       AssertionError: assert Decimal('0') == Decimal('700000.00')
E        +  where Decimal('700000.00') = Decimal('700000.00')

tests\test_wave6b2_branch_hq_bank_accounts.py:276: AssertionError
________________ test_strict_two_way_anti_leakage_hq_vs_non_hq ________________

branch_env = <function branch_env.<locals>._activate at 0x000002C7695F7690>

    def test_strict_two_way_anti_leakage_hq_vs_non_hq(branch_env):
        branch_env(CBG_BRANCH_ID)
    
        # 1. Node Cabang (20000) hanya melihat mutasi/saldo Cabang (0 kebocoran HQ)
        arus_cbg = rep_arus_kas(year="2026", month="03")
        dash_cbg = get_dashboard(year="2026")
>       assert arus_cbg["saldo_kas_akhir"] == Decimal("800000.00")
E       AssertionError: assert Decimal('100000') == Decimal('800000.00')
E        +  where Decimal('800000.00') = Decimal('800000.00')

tests\test_wave6b2_branch_hq_bank_accounts.py:293: AssertionError
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================= 4 failed, 1 passed, 1078 warnings in 9.39s ==================
```

---

## 5. Foto Sesudah (Setelah Perbaikan 2 Berkas Target)

**Perintah:**
```powershell
py -m pytest tests/test_wave6b2_branch_hq_bank_accounts.py -v
```
**Output Mentah Utuh (`5 passed, 0 failed`):**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave6b2_branch_hq_bank_accounts.py::test_bkk_disbursement_context_non_hq_uses_hq_bank_master_and_isolates_hq_doc PASSED [ 20%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_bkk_disbursement_context_hq_returns_bank_nama PASSED [ 40%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_collect_kas_coa_and_arus_kas_non_hq_includes_hq_bank_and_isolates_gl PASSED [ 60%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_dashboard_non_hq_includes_hq_bank_with_strict_branch_gl_isolation PASSED [ 80%]
tests/test_wave6b2_branch_hq_bank_accounts.py::test_strict_two_way_anti_leakage_hq_vs_non_hq PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 5 passed, 1078 warnings in 9.29s =======================
```

**Uji Regresi Penuh (24 Suite: 23 Suite Resmi Wave 1A–5D + `tests/test_wave6b1_rbac_pdf_print_guards.py`):**
- Hasil: `173 passed, 0 failed, 0 skipped` (log mentah utuh dilampirkan di [01_lampiran_regresi_24_suite.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B2_branch_01/01_lampiran_regresi_24_suite.md)).

---

## 6. Status Git (`git status --short`)

**Perintah:**
```powershell
git status --short
```
**Output Mentah Utuh:**
```text
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M routes/__init__.py
 M routes/arus_kas_api.py
 M routes/report_pdf_api.py
?? audit_reports/eksekusi_keranjang_b/
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/eksekusi_ui_2b/
?? audit_reports/eksekusi_ui_2c/
?? audit_reports/eksekusi_ui_2d/
?? audit_reports/eksekusi_ui_3a/
?? audit_reports/eksekusi_ui_3b/
?? audit_reports/observasi_keranjang_b/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? audit_reports/observasi_ui_2a/
?? audit_reports/observasi_ui_2b/
?? audit_reports/observasi_ui_2c/
?? audit_reports/observasi_ui_2d/
?? audit_reports/observasi_ui_3a/
?? audit_reports/observasi_ui_3b/
?? audit_reports/scan_radius_terpadu/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave6b1_rbac_pdf_print_guards.py
?? tests/test_wave6b2_branch_hq_bank_accounts.py
```
