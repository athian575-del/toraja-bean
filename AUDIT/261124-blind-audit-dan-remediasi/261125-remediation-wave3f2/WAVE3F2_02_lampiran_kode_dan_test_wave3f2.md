# LAMPIRAN KODE VERBATIM, TEST SUITE, DAN LOG MENTAH PYTEST — WAVE 3F-2

---

## 1. ISI AKHIR VERBATIM BLOK BERUBAH DI `routes/purchase_api.py`

### A. `InvoiceLineBody` (`routes/purchase_api.py:51-103`)
```python
51: class InvoiceLineBody(BaseModel):
52:     coa_kode: str = ''
53:     cost_center: Optional[str] = None
54:     nominal: Decimal
55:     nominal_diskon: Decimal = 0
56:     diskon_id: Optional[int] = None
57:     taxes: List[str] = []
58:     keterangan: str = ''
59:     # --- INV integration (optional) ---
60:     inv_item_kode : str | None = None
61:     lot_id  : int | None = None
62:     qty     : float | None = None
63:     satuan  : str | None = None
64:     rab_komponen_kode: Optional[str] = None
65:     rab_ref_meta: str = ''
66: 
67:     @field_validator('cost_center', 'inv_item_kode', 'rab_komponen_kode', mode='before')
68:     @classmethod
69:     def empty_str_to_none(cls, v):
70:         if isinstance(v, str) and not v.strip():
71:             return None
72:         return v
73: 
74:     @field_validator('qty', mode='before')
75:     @classmethod
76:     def clean_qty(cls, v):
77:         if v == '' or v is None:
78:             return None
79:         try:
80:             val = float(v)
81:             if val <= 0:
82:                 raise ValueError("Kuantitas harus lebih besar dari 0.")
83:             return val
84:         except (ValueError, TypeError):
85:             raise ValueError("Kuantitas harus berupa angka valid.")
86: 
87:     @field_validator('nominal', mode='after')
88:     @classmethod
89:     def prevent_negative_money(cls, v: Decimal):
90:         if v <= 0:
91:             raise ValueError("Nominal baris harus lebih besar dari 0.")
92:         return v
93: 
94:     @field_validator('nominal_diskon', mode='after')
95:     @classmethod
96:     def prevent_discount_overflow(cls, v: Decimal, info):
97:         if v < 0:
98:             raise ValueError("Nominal diskon tidak boleh negatif.")
99:         nom = info.data.get('nominal')
100:         if nom is not None and v >= nom:
101:             raise ValueError("Nominal diskon harus lebih kecil dari nominal baris item (neto harus > 0).")
102:         return v
```

### B. Helper `_prepare_purchase_line_amounts_and_taxes` & `_assert_instant_cash_bank_payment_method` (`routes/purchase_api.py:341-462`)
```python
341: def _prepare_purchase_line_amounts_and_taxes(
342:     c,
343:     *,
344:     line_idx: int,
345:     nom_sen: int,
346:     diskon_sen: int,
347:     taxes: List[str],
348:     tanggal: str,
349:     vendor_kode: str,
350:     vendor_is_pkp: Any,
351: ) -> tuple[int, list, int, int, int, int]:
352:     """Validasi nominal/diskon neto > 0 dan hitung pajak baris tanpa duplikasi kode pajak atau >1 tarif PPN."""
353:     if nom_sen <= 0:
354:         raise HTTPException(400, f"Baris ke-{line_idx}: Nominal baris harus lebih besar dari 0.")
355:     if diskon_sen < 0 or diskon_sen >= nom_sen:
356:         raise HTTPException(
357:             400,
358:             f"Baris ke-{line_idx}: Nominal diskon tidak boleh negatif atau >= nominal baris (neto harus > 0).",
359:         )
360:     net_sen = nom_sen - diskon_sen
361: 
362:     seen_tax_codes: set[str] = set()
363:     cleaned_taxes: list[str] = []
364:     for raw_tax_code in taxes or []:
365:         tax_code_clean = (raw_tax_code or "").strip()
366:         tax_code_norm = tax_code_clean.upper()
367:         if not tax_code_norm:
368:             raise HTTPException(400, f"Baris ke-{line_idx}: Kode pajak tidak boleh kosong.")
369:         if tax_code_norm in seen_tax_codes:
370:             raise HTTPException(
371:                 400,
372:                 f"Baris ke-{line_idx}: Duplikasi kode pajak '{tax_code_clean}' pada satu baris tidak diizinkan.",
373:             )
374:         seen_tax_codes.add(tax_code_norm)
375:         cleaned_taxes.append(tax_code_clean)
376: 
377:     ppn_count = 0
378:     line_taxes = []
379:     line_tax_sen = 0
380:     ppn_sen = 0
381:     pb1_sen = 0
382:     pph_sen = 0
383: 
384:     for tax_code_clean in cleaned_taxes:
385:         tax_rate_obj = get_commercial_tax_rate(c, tax_code_clean, tanggal, context="PURCHASE")
386:         if tax_rate_obj.get('requires_pkp') and not vendor_is_pkp:
387:             raise HTTPException(
388:                 400,
389:                 f"Vendor '{vendor_kode}' berstatus Non-PKP. Pengenaan tarif '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP.",
390:             )
391:         applied_rate_bp = tax_rate_obj['tarif_bp']
392:         try:
393:             tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
394:         except ValueError as exc:
395:             raise HTTPException(400, str(exc)) from exc
396: 
397:         if tax_nature == 'PPN':
398:             ppn_count += 1
399:             if ppn_count > 1:
400:                 raise HTTPException(
401:                     400,
402:                     f"Baris ke-{line_idx}: Lebih dari 1 tarif pajak bertipe PPN pada satu baris tidak diizinkan.",
403:                 )
404: 
405:         t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
406:         if tax_nature == 'PPN':
407:             ppn_sen += t_sen
408:         elif tax_nature == 'PB1':
409:             pb1_sen += t_sen
410:         else:
411:             pph_sen += t_sen
412: 
413:         canonical_tax_code = tax_rate_obj.get('kode') or tax_code_clean
414:         line_taxes.append((canonical_tax_code, t_sen, tax_rate_obj))
415:         line_tax_sen += t_sen
416: 
417:     return net_sen, line_taxes, line_tax_sen, ppn_sen, pb1_sen, pph_sen
418: 
419: 
420: def _assert_instant_cash_bank_payment_method(
421:     c, payment_method_kode: str, current_branch: int, head_branch: int
422: ) -> None:
423:     """Guard data-blind: create_instant_cash hanya menerima metode pembayaran tunai/bank yang kompatibel dengan mutasi bank."""
424:     pm = row(c.execute(
425:         "SELECT kode, label, is_non_cash, akun_debet_default, akun_kredit_default, default_coa_kode "
426:         "FROM payment_methods WHERE kode = ? AND is_active = 1",
427:         (payment_method_kode,),
428:     ).fetchone())
429:     if not pm:
430:         raise HTTPException(
431:             400,
432:             f"Metode pembayaran '{payment_method_kode}' tidak ditemukan atau tidak aktif.",
433:         )
434:     if int(pm.get('is_non_cash') or 0) == 1:
435:         raise HTTPException(
436:             400,
437:             f"Metode pembayaran '{payment_method_kode}' berstatus non-tunai (is_non_cash=1) dan tidak dapat digunakan pada pembelian instant cash berbasis mutasi bank. Gunakan alur Faktur + Pelunasan.",
438:         )
439:     pm_coa = (
440:         pm.get('akun_kredit_default')
441:         or pm.get('default_coa_kode')
442:         or pm.get('akun_debet_default')
443:         or ''
444:     ).strip()
445:     if pm_coa:
446:         coa_row = row(c.execute(
447:             "SELECT kode, is_active, anchor_1 FROM coa WHERE kode = ?",
448:             (pm_coa,),
449:         ).fetchone())
450:         is_active_coa = bool(coa_row and int(coa_row.get('is_active') or 0) == 1)
451:         is_role_bank = bool(
452:             coa_row and str(coa_row.get('anchor_1') or '').strip().upper() == 'ROLE_BANK_ACCOUNT'
453:         )
454:         is_registered_bank = bool(c.execute(
455:             "SELECT 1 FROM bank_accounts WHERE coa_kode = ? AND is_active = 1 AND branch_id IN (?, ?) LIMIT 1",
456:             (pm_coa, current_branch, head_branch),
457:         ).fetchone())
458:         if not is_active_coa or not (is_role_bank or is_registered_bank):
459:             raise HTTPException(
460:                 400,
461:                 f"Metode pembayaran '{payment_method_kode}' terikat pada akun non-bank ('{pm_coa}') dan tidak dapat dipasangkan dengan mutasi bank. Gunakan alur Faktur + Pelunasan untuk pembayaran non-bank.",
462:             )
```

### C. Bagian Berubah di `create_invoice` (`routes/purchase_api.py:901-922` & `1158-1166`)
```python
901:                 nom_sen = to_sen(line.nominal)
902:                 diskon_sen = to_sen(line.nominal_diskon)
903:                 net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
904:                     _prepare_purchase_line_amounts_and_taxes(
905:                         c,
906:                         line_idx=i + 1,
907:                         nom_sen=nom_sen,
908:                         diskon_sen=diskon_sen,
909:                         taxes=line.taxes,
910:                         tanggal=b.tanggal,
911:                         vendor_kode=b.vendor_kode,
912:                         vendor_is_pkp=v.get('is_pkp'),
913:                     )
914:                 )
915:                 total_ppn_sen += line_ppn_sen
916:                 total_pb1_sen += line_pb1_sen
917:                 total_pph_sen += line_pph_sen
918: 
919:                 total_before_tax += net_sen
920:                 total_diskon_sen += diskon_sen
921:                 total_tax += line_tax_sen
922:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
```

```python
1158:             # CR Hutang AP dari DPP Neto + PPN + PB1 - WHT
1159:             ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
1160:             jnl_lines.append(JournalLine(
1161:                 coa_kode=akun_hutang,
1162:                 kredit=from_sen(ap_credit_sen),
1163:                 keterangan=f"Hutang: {inv_kode}",
1164:                 vendor_kode=b.vendor_kode,
1165:             ))
```

### D. Bagian Berubah di `void_payment_out` (`routes/purchase_api.py:2038-2050`)
```python
2038:         lines = rows(c.execute("SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode=?", (pay_kode,)).fetchall())
2039:         for line in lines:
2040:             inv_kode_ref = line['purchase_invoice_kode']
2041:             if inv_kode_ref:
2042:                 c.execute(
2043:                     "UPDATE purchase_invoices SET link_01=NULL WHERE kode=? AND link_01=?",
2044:                     (inv_kode_ref, pay_kode),
2045:                 )
2046:                 _update_invoice_status(c, inv_kode_ref)
2047:         
2048:         write_audit(c, table='payment_out_header', record_id=pay_kode, action='UPDATE', old_value=pay, user=actor)
2049:     
2050:     return {"ok": True}
```

### E. Bagian Berubah di `create_instant_cash` (`routes/purchase_api.py:2174-2178` & `2268-2290`)
```python
2174:             current_branch = get_current_branch_id(c)
2175:             from core.settings import get_head_branch_id
2176:             head_branch = get_head_branch_id(c)
2177:             _assert_instant_cash_bank_payment_method(c, b.payment_method_kode, current_branch, head_branch)
```

```python
2268:                 nom_sen = to_sen(line.nominal)
2269:                 diskon_sen = to_sen(line.nominal_diskon or 0)
2270:                 net_sen, line_taxes, line_tax_sen, line_ppn_sen, line_pb1_sen, line_pph_sen = (
2271:                     _prepare_purchase_line_amounts_and_taxes(
2272:                         c,
2273:                         line_idx=i + 1,
2274:                         nom_sen=nom_sen,
2275:                         diskon_sen=diskon_sen,
2276:                         taxes=line.taxes,
2277:                         tanggal=b.tanggal,
2278:                         vendor_kode=b.vendor_kode,
2279:                         vendor_is_pkp=vnd.get('is_pkp'),
2280:                     )
2281:                 )
2282:                 total_ppn_sen += line_ppn_sen
2283:                 total_pb1_sen += line_pb1_sen
2284:                 total_pph_sen += line_pph_sen
2285: 
2286:                 total_before_tax += net_sen
2287:                 total_diskon_sen += diskon_sen
2288:                 total_tax += line_tax_sen
2289:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data))
```

---

## 2. ISI PENUH VERBATIM `tests/test_wave3f2_purchase_line_tax_and_links.py` (Baris 1–445)

```python
import sqlite3
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.purchase_api import router as purchase_router


def _setup_empty_ddl_with_synthetic_masters(db_path: str) -> None:
    """Bangun DB uji murni dari _create_database tanpa _seed_data, lalu isi master sintetik."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = OFF")
    _create_database(conn)

    # Branch HQ sintetik
    conn.execute(
        "INSERT INTO branches (branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (10001, "BR-SYN", "Cabang Sintetik Utama", "Jl. Sintetik No. 1", "021-0001"),
    )

    # Settings dinamis (tanpa _seed_data)
    settings_rows = [
        ("current_branch_id", "10001"),
        ("head_branch_id", "10001"),
        ("mata_uang_dasar", "IDR"),
        ("inv_enabled", "0"),
        ("npwp_vendor_required", "0"),
        ("status_pkp", "1"),
        ("pkp_effective_date", "2020-01-01"),
        ("akun_hutang", "AP-SYN-01"),
        ("akun_ppn_masukan", "PPN-IN-SYN"),
    ]
    for k, v in settings_rows:
        conn.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    # User & Module Registry
    conn.execute(
        "INSERT INTO users (id, username, nama, role, is_active, branch_id) VALUES (?, ?, ?, ?, 1, ?)",
        (1, "staf_pur_sintetik", "Staf Pembelian Sintetik", "admin", 10001),
    )
    conn.execute(
        "INSERT INTO module_registry (module_key, label, is_active, branch_id) VALUES ('purchase', 'Purchase', 1, 10001)"
    )

    # Numbering rules sintetik (non-konvensional)
    numbering_rows = [
        ("purchase_invoice", "Faktur Pembelian Sintetik", "PISYN", 3, "monthly", "purchase_invoices", "kode"),
        ("payment", "Pembayaran Sintetik", "PAYSYN", 3, "monthly", "payment_out_header", "kode"),
        ("journal", "Jurnal Sintetik", "JRSYN", 3, "monthly", "journal_header", "kode"),
    ]
    for ent, lbl, pref, pad, ptype, tbl, col in numbering_rows:
        conn.execute(
            """
            INSERT INTO numbering_rules (
                entity_name, label, prefix, sequence_padding, period_type,
                table_name, column_name, current_sequence, last_period, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, '', 1)
            """,
            (ent, lbl, pref, pad, ptype, tbl, col),
        )

    # COA Categories & Accounts sintetik
    conn.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (1, 'CAT-SYN-EXP', 'Beban Sintetik', 'D', 'PL', 10001)"
    )
    conn.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (2, 'CAT-SYN-AST', 'Aset Lancar Sintetik', 'D', 'BS', 10001)"
    )
    conn.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (3, 'CAT-SYN-LIA', 'Liabilitas Sintetik', 'K', 'BS', 10001)"
    )
    coa_rows = [
        (1, "EXP-SYN-01", "Beban Pembelian Sintetik", 1, None),
        (2, "PPN-IN-SYN", "PPN Masukan Sintetik", 2, None),
        (3, "AP-SYN-01", "Hutang Dagang Sintetik", 3, None),
        (4, "PPH-LIA-SYN", "Utang PPh 23 Sintetik", 3, None),
        (5, "BNK-SYN-01", "Bank Sintetik Satu", 2, None),
        (6, "BNK-SYN-02", "Bank Sintetik Dua", 2, None),
        (7, "CAS-SYN-01", "Kas Fisik Sintetik", 2, "ROLE_CASH_PHYSICAL"),
    ]
    for cid, ckode, cnama, cat_id, anchor1 in coa_rows:
        conn.execute(
            "INSERT INTO coa (id, kode, nama, category_id, parent_id, is_leaf, is_active, anchor_1, branch_id) VALUES (?, ?, ?, ?, NULL, 1, 1, ?, 10001)",
            (cid, ckode, cnama, cat_id, anchor1),
        )

    # Pajak sintetik (PPN-A, PPN-B, PPH-23, PB1)
    conn.execute(
        "INSERT INTO tax_jenis (kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PPN', 'PPN Sintetik', 1, 1, NULL)"
    )
    conn.execute(
        "INSERT INTO tax_jenis (kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PPH', 'PPh Sintetik', 0, 1, 'PPH-LIA-SYN')"
    )
    conn.execute(
        "INSERT INTO tax_jenis (kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PB1', 'PB1 Sintetik', 0, 1, NULL)"
    )
    tax_rate_rows = [
        ("SYN-PPN-A", "PPN Sintetik A 11%", "PPN", 1100, None),
        ("SYN-PPN-B", "PPN Sintetik B 12%", "PPN", 1200, None),
        ("SYN-PPH-23", "PPh 23 Sintetik 2%", "PPH", 200, "PPH-LIA-SYN"),
        ("SYN-PB1", "PB1 Sintetik 10%", "PB1", 1000, None),
    ]
    for tk, tnama, tjenis, tbp, tcoa in tax_rate_rows:
        conn.execute(
            "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) VALUES (?, ?, ?, ?, ?, '2020-01-01', 1, 10001)",
            (tk, tnama, tjenis, tbp, tcoa),
        )

    # Payment methods sintetik (non-konvensional)
    pm_rows = [
        ("PM-BANK-SYN", "Metode Bank Bebas Rekening", 1, "", "", 0, None),
        ("PM-BANK-COA", "Metode Bank Terikat COA", 1, "BNK-SYN-01", "", 0, None),
        ("PM-CASH-SYN", "Metode Kas Fisik Sintetik", 1, "CAS-SYN-01", "", 0, None),
        ("PM-NC-SYN", "Metode Non-Tunai Sintetik", 1, "", "", 1, None),
        ("PM-INACT-SYN", "Metode Nonaktif Sintetik", 0, "", "", 0, None),
    ]
    for pk, plbl, pact, pdeb, pkred, pnc, pdef in pm_rows:
        conn.execute(
            """
            INSERT INTO payment_methods (
                kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (pk, plbl, pact, pdeb, pkred, pnc, pdef),
        )

    # Bank accounts sintetik (multi-bank)
    conn.execute(
        "INSERT INTO bank_accounts (id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) VALUES (1, 'BA-SYN-01', 'Bank Sintetik Satu', '1110001', 'PT Sintetik', 'BNK-SYN-01', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO bank_accounts (id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) VALUES (2, 'BA-SYN-02', 'Bank Sintetik Dua', '2220002', 'PT Sintetik', 'BNK-SYN-02', 1, 10001)"
    )

    # Vendor & Item sintetik
    conn.execute(
        "INSERT INTO vendors (kode, nama, is_pkp, is_active, branch_id) VALUES ('VND-SYN-01', 'Vendor Sintetik PKP', 1, 1, 10001)"
    )
    conn.execute(
        "INSERT INTO inv_categories (kode, nama, coa_hpp_kode, is_active, branch_id) VALUES ('ICAT-SYN', 'Kategori Sintetik', 'EXP-SYN-01', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES ('ITM-SYN-01', 'Item Sintetik', 'FISIK', 'ICAT-SYN', 'PCS', 1, 10001)"
    )

    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()


@pytest.fixture()
def pur_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3f2_synthetic.db"
    _setup_empty_ddl_with_synthetic_masters(str(db_file))

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(purchase_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "staf_pur_sintetik",
        "role": "admin",
        "branch_id": 10001,
    }
    client = TestClient(app, raise_server_exceptions=False)
    try:
        yield client, str(db_file)
    finally:
        invalidate_schema_cache()


def _insert_staging_bank_stmt(index_id: str, account_id: int, nominal_sen: int, tanggal: str = "2026-10-10") -> None:
    with db() as c:
        c.execute(
            """
            INSERT INTO bank_statements (
                index_id, account_id, tanggal, keterangan, nominal, arah,
                saldo_setelah, status, periode, branch_id
            ) VALUES (?, ?, ?, ?, ?, 'DB', ?, 'STAGING', ?, 10001)
            """,
            (index_id, account_id, tanggal, f"Mutasi {index_id}", nominal_sen, 100_000_000, tanggal[:7]),
        )


def _base_line(nominal: str = "500000.00", nominal_diskon: str = "0.00", taxes=None) -> dict:
    return {
        "coa_kode": "EXP-SYN-01",
        "nominal": nominal,
        "nominal_diskon": nominal_diskon,
        "taxes": taxes if taxes is not None else [],
        "keterangan": "Baris Uji Sintetik",
        "inv_item_kode": "ITM-SYN-01",
        "qty": 1.0,
        "satuan": "PCS",
    }


def _invoice_payload(lines, no_invoice: str = "", tanggal: str = "2026-10-10") -> dict:
    return {
        "no_invoice": no_invoice,
        "tanggal": tanggal,
        "tanggal_jatuh": tanggal,
        "vendor_kode": "VND-SYN-01",
        "keterangan": "Faktur Uji Sintetik",
        "lines": lines,
    }


def _instant_cash_payload(
    lines,
    ref_bank_index: str,
    payment_method_kode: str = "PM-BANK-SYN",
    no_invoice: str = "",
    tanggal: str = "2026-10-10",
) -> dict:
    return {
        "no_invoice": no_invoice,
        "tanggal": tanggal,
        "tanggal_jatuh": tanggal,
        "tanggal_bayar": tanggal,
        "vendor_kode": "VND-SYN-01",
        "payment_method_kode": payment_method_kode,
        "ref_bank_index": ref_bank_index,
        "keterangan": "Instant Cash Uji Sintetik",
        "lines": lines,
    }


def test_purchase_rejects_zero_nominal_and_full_discount_in_multiline(pur_env):
    client, _ = pur_env
    _insert_staging_bank_stmt("BS-ZERO-1", 1, 50_000_000)
    _insert_staging_bank_stmt("BS-FULL-DISC", 1, 50_000_000)
    _insert_staging_bank_stmt("BS-VALID-PARTIAL", 1, 57_500_000)

    with db() as c:
        inv_before = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()

    # 1. nominal = 0 di baris 2 (create_invoice & create_instant_cash)
    lines_zero = [_base_line("500000.00"), _base_line("0.00")]
    r_inv_zero = client.post("/api/purchase/invoices", json=_invoice_payload(lines_zero))
    assert r_inv_zero.status_code in (400, 422), r_inv_zero.text

    r_ic_zero = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload(lines_zero, "BS-ZERO-1"),
    )
    assert r_ic_zero.status_code in (400, 422), r_ic_zero.text

    # 2. nominal = 100.000, nominal_diskon = 100.000 (net_sen = 0) di baris 2
    lines_full_disc = [_base_line("500000.00"), _base_line("100000.00", "100000.00")]
    r_inv_disc = client.post("/api/purchase/invoices", json=_invoice_payload(lines_full_disc))
    assert r_inv_disc.status_code in (400, 422), r_inv_disc.text

    r_ic_disc = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload(lines_full_disc, "BS-FULL-DISC"),
    )
    assert r_ic_disc.status_code in (400, 422), r_ic_disc.text

    with db() as c:
        inv_after_fail = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()
        bs1 = c.execute("SELECT status FROM bank_statements WHERE index_id='BS-ZERO-1'").fetchone()["status"]
        bs2 = c.execute("SELECT status FROM bank_statements WHERE index_id='BS-FULL-DISC'").fetchone()["status"]
    assert inv_after_fail == inv_before
    assert bs1 == "STAGING"
    assert bs2 == "STAGING"

    # 3. nominal = 100.000, nominal_diskon = 25.000 (net_sen = 75.000 > 0) -> LOLOS HTTP 200
    lines_valid = [_base_line("500000.00"), _base_line("100000.00", "25000.00")]
    r_inv_ok = client.post("/api/purchase/invoices", json=_invoice_payload(lines_valid))
    assert r_inv_ok.status_code == 200, r_inv_ok.text
    inv_kode_1 = r_inv_ok.json()["kode"]

    r_ic_ok = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload(lines_valid, "BS-VALID-PARTIAL"),
    )
    assert r_ic_ok.status_code == 200, r_ic_ok.text
    inv_kode_2 = r_ic_ok.json()["inv_kode"]

    with db() as c:
        for ik in (inv_kode_1, inv_kode_2):
            inv_row = c.execute("SELECT total, total_before_tax, journal_kode FROM purchase_invoices WHERE kode=?", (ik,)).fetchone()
            assert inv_row["total_before_tax"] == 57_500_000
            assert inv_row["total"] == 57_500_000
            sums = c.execute(
                "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k FROM journal_lines WHERE header_kode=?",
                (inv_row["journal_kode"],),
            ).fetchone()
            assert sums["d"] == sums["k"] == 57_500_000


def test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line(pur_env):
    client, _ = pur_env
    _insert_staging_bank_stmt("BS-DUP-TAX", 1, 11_100_000)
    _insert_staging_bank_stmt("BS-TWO-PPN", 1, 12_300_000)
    _insert_staging_bank_stmt("BS-VALID-TAX", 1, 10_900_000)

    with db() as c:
        inv_before = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()

    # 1. Duplikasi kode pajak (persis maupun beda spasi/casing) -> HTTP 400 (bukan 409/500)
    for dup_list in (["SYN-PPN-A", "SYN-PPN-A"], ["SYN-PPN-A", " syn-ppn-a "]):
        lines_dup = [_base_line("100000.00", taxes=dup_list)]
        ri = client.post("/api/purchase/invoices", json=_invoice_payload(lines_dup))
        assert ri.status_code == 400, f"create_invoice dup {dup_list} expected 400, got {ri.status_code}: {ri.text}"

        ric = client.post("/api/purchase/instant-cash", json=_instant_cash_payload(lines_dup, "BS-DUP-TAX"))
        assert ric.status_code == 400, f"instant_cash dup {dup_list} expected 400, got {ric.status_code}: {ric.text}"

    # 2. Dua tarif bertipe PPN pada satu baris yang sama -> HTTP 400
    lines_two_ppn = [_base_line("100000.00", taxes=["SYN-PPN-A", "SYN-PPN-B"])]
    ri2 = client.post("/api/purchase/invoices", json=_invoice_payload(lines_two_ppn))
    assert ri2.status_code == 400, ri2.text

    ric2 = client.post("/api/purchase/instant-cash", json=_instant_cash_payload(lines_two_ppn, "BS-TWO-PPN"))
    assert ric2.status_code == 400, ric2.text

    with db() as c:
        inv_after_fail = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()
    assert inv_after_fail == inv_before

    # 3. Kombinasi multi-pajak SAH (PPN + PPh 23) -> LOLOS HTTP 200
    lines_ok = [_base_line("100000.00", taxes=["SYN-PPN-A", "SYN-PPH-23"])]
    ri_ok = client.post("/api/purchase/invoices", json=_invoice_payload(lines_ok))
    assert ri_ok.status_code == 200, ri_ok.text
    inv_1 = ri_ok.json()["kode"]

    ric_ok = client.post("/api/purchase/instant-cash", json=_instant_cash_payload(lines_ok, "BS-VALID-TAX"))
    assert ric_ok.status_code == 200, ric_ok.text
    inv_2 = ric_ok.json()["inv_kode"]

    with db() as c:
        for ik in (inv_1, inv_2):
            inv_row = c.execute("SELECT total, journal_kode FROM purchase_invoices WHERE kode=?", (ik,)).fetchone()
            assert inv_row["total"] == 10_900_000
            tax_rows = c.execute(
                "SELECT tax_rate_kode, tax_nominal FROM purchase_invoice_line_taxes WHERE invoice_kode=? ORDER BY tax_rate_kode",
                (ik,),
            ).fetchall()
            assert [(r["tax_rate_kode"], r["tax_nominal"]) for r in tax_rows] == [
                ("SYN-PPH-23", 200_000),
                ("SYN-PPN-A", 1_100_000),
            ]
            sums = c.execute(
                "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k FROM journal_lines WHERE header_kode=?",
                (inv_row["journal_kode"],),
            ).fetchone()
            assert sums["d"] == sums["k"] == 11_100_000


def test_create_invoice_hutang_description_uses_generated_inv_kode(pur_env):
    client, _ = pur_env
    res = client.post(
        "/api/purchase/invoices",
        json=_invoice_payload([_base_line("250000.00")], no_invoice=""),
    )
    assert res.status_code == 200, res.text
    inv_kode = res.json()["kode"]
    assert inv_kode.startswith("PISYN-")

    with db() as c:
        inv_row = c.execute("SELECT journal_kode FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()
        ap_line = c.execute(
            "SELECT keterangan, kredit FROM journal_lines WHERE header_kode=? AND coa_kode='AP-SYN-01' AND kredit > 0",
            (inv_row["journal_kode"],),
        ).fetchone()
    assert ap_line is not None
    assert ap_line["keterangan"] == f"Hutang: {inv_kode}"


def test_void_payment_out_clears_orphan_purchase_invoice_link_01(pur_env):
    client, _ = pur_env
    _insert_staging_bank_stmt("BS-SYN-VOID", 1, 30_000_000)

    r_ic = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload([_base_line("300000.00")], "BS-SYN-VOID", payment_method_kode="PM-BANK-SYN"),
    )
    assert r_ic.status_code == 200, r_ic.text
    inv_kode = r_ic.json()["inv_kode"]
    pay_kode = r_ic.json()["pay_kode"]

    with db() as c:
        link_before = c.execute("SELECT link_01 FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()["link_01"]
    assert link_before == pay_kode

    r_void = client.delete(f"/api/purchase/payments-out/{pay_kode}")
    assert r_void.status_code == 200, r_void.text

    with db() as c:
        pay_st = c.execute("SELECT status FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()["status"]
        inv_after = c.execute("SELECT status, link_01 FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()
        bs_after = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-SYN-VOID'").fetchone()

    assert pay_st == "VOID"
    assert inv_after["status"] == "OUTSTANDING"
    assert inv_after["link_01"] is None
    assert bs_after["status"] == "STAGING"
    assert bs_after["ref_module"] == ""
    assert bs_after["ref_kode"] == ""


def test_instant_cash_payment_method_data_blind_bank_guard(pur_env):
    client, _ = pur_env
    _insert_staging_bank_stmt("BS-GUARD-1", 1, 20_000_000)
    _insert_staging_bank_stmt("BS-GUARD-2", 2, 20_000_000)

    bad_methods = ["PM-TIDAK-ADA", "PM-INACT-SYN", "PM-NC-SYN", "PM-CASH-SYN"]
    for pm_kode in bad_methods:
        for bs_idx in ("BS-GUARD-1", "BS-GUARD-2"):
            r = client.post(
                "/api/purchase/instant-cash",
                json=_instant_cash_payload([_base_line("200000.00")], bs_idx, payment_method_kode=pm_kode),
            )
            assert r.status_code == 400, f"{pm_kode} + {bs_idx} expected 400, got {r.status_code}: {r.text}"

    with db() as c:
        assert c.execute("SELECT status FROM bank_statements WHERE index_id='BS-GUARD-1'").fetchone()["status"] == "STAGING"
        assert c.execute("SELECT status FROM bank_statements WHERE index_id='BS-GUARD-2'").fetchone()["status"] == "STAGING"

    # Multi-bank dengan PM-BANK-SYN (default COA kosong) untuk BA-SYN-01 dan BA-SYN-02
    r_b1 = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload([_base_line("200000.00")], "BS-GUARD-1", payment_method_kode="PM-BANK-SYN"),
    )
    assert r_b1.status_code == 200, r_b1.text

    r_b2 = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload([_base_line("200000.00")], "BS-GUARD-2", payment_method_kode="PM-BANK-SYN"),
    )
    assert r_b2.status_code == 200, r_b2.text

    # Metode bank terikat COA bank aktif (PM-BANK-COA -> BNK-SYN-01) tetap lolos HTTP 200
    _insert_staging_bank_stmt("BS-GUARD-3", 1, 20_000_000)
    r_b3 = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload([_base_line("200000.00")], "BS-GUARD-3", payment_method_kode="PM-BANK-COA"),
    )
    assert r_b3.status_code == 200, r_b3.text
```

---

## 3. LOG MENTAH UTUH PYTEST — FOTO SEBELUM

Perintah: `py -m pytest tests/test_wave3f2_purchase_line_tax_and_links.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_zero_nominal_and_full_discount_in_multiline FAILED [ 20%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line FAILED [ 40%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_create_invoice_hutang_description_uses_generated_inv_kode FAILED [ 60%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_void_payment_out_clears_orphan_purchase_invoice_link_01 FAILED [ 80%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_instant_cash_payment_method_data_blind_bank_guard FAILED [100%]

================================== FAILURES ===================================
______ test_purchase_rejects_zero_nominal_and_full_discount_in_multiline ______

pur_env = (<starlette.testclient.TestClient object at 0x000001BD0E8B8050>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-363\\test_purchase_rejects_zero_nom0\\wave3f2_synthetic.db')

    def test_purchase_rejects_zero_nominal_and_full_discount_in_multiline(pur_env):
        client, _ = pur_env
        _insert_staging_bank_stmt("BS-ZERO-1", 1, 50_000_000)
        _insert_staging_bank_stmt("BS-FULL-DISC", 1, 50_000_000)
        _insert_staging_bank_stmt("BS-VALID-PARTIAL", 1, 57_500_000)
    
        with db() as c:
            inv_before = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()
    
        # 1. nominal = 0 di baris 2 (create_invoice & create_instant_cash)
        lines_zero = [_base_line("500000.00"), _base_line("0.00")]
        r_inv_zero = client.post("/api/purchase/invoices", json=_invoice_payload(lines_zero))
>       assert r_inv_zero.status_code in (400, 422), r_inv_zero.text
E       AssertionError: {"ok":true,"kode":"PISYN-2610-001","total":500000}
E       assert 200 in (400, 422)
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3f2_purchase_line_tax_and_links.py:245: AssertionError
_____ test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line _____

pur_env = (<starlette.testclient.TestClient object at 0x000001BD0E54F9D0>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-363\\test_purchase_rejects_duplicat0\\wave3f2_synthetic.db')

    def test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line(pur_env):
        client, _ = pur_env
        _insert_staging_bank_stmt("BS-DUP-TAX", 1, 11_100_000)
        _insert_staging_bank_stmt("BS-TWO-PPN", 1, 12_300_000)
        _insert_staging_bank_stmt("BS-VALID-TAX", 1, 10_900_000)
    
        with db() as c:
            inv_before = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()
    
        # 1. Duplikasi kode pajak (persis maupun beda spasi/casing) -> HTTP 400 (bukan 409/500)
        for dup_list in (["SYN-PPN-A", "SYN-PPN-A"], ["SYN-PPN-A", " syn-ppn-a "]):
            lines_dup = [_base_line("100000.00", taxes=dup_list)]
            ri = client.post("/api/purchase/invoices", json=_invoice_payload(lines_dup))
>           assert ri.status_code == 400, f"create_invoice dup {dup_list} expected 400, got {ri.status_code}: {ri.text}"
E           AssertionError: create_invoice dup ['SYN-PPN-A', 'SYN-PPN-A'] expected 400, got 500: Internal Server Error
E           assert 500 == 400
E            +  where 500 = <Response [500 Internal Server Error]>.status_code

tests\test_wave3f2_purchase_line_tax_and_links.py:310: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py", line 1134, in create_invoice
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py", line 866, in _do_action
    c.execute(
    ~~~~~~~~~^
        "INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES(?,?,?,?)",
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        (inv_kode, index, tax_id_val, t_sen)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 214, in execute
    self._cur = self._conn.execute(sql, params)
                ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^
sqlite3.IntegrityError: UNIQUE constraint failed: purchase_invoice_line_taxes.invoice_kode, purchase_invoice_line_taxes.line_id, purchase_invoice_line_taxes.tax_rate_kode
_______ test_create_invoice_hutang_description_uses_generated_inv_kode ________

pur_env = (<starlette.testclient.TestClient object at 0x000001BD0F93AAD0>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-363\\test_create_invoice_hutang_des0\\wave3f2_synthetic.db')

    def test_create_invoice_hutang_description_uses_generated_inv_kode(pur_env):
        client, _ = pur_env
        res = client.post(
            "/api/purchase/invoices",
            json=_invoice_payload([_base_line("250000.00")], no_invoice=""),
        )
        assert res.status_code == 200, res.text
        inv_kode = res.json()["kode"]
        assert inv_kode.startswith("PISYN-")
    
        with db() as c:
            inv_row = c.execute("SELECT journal_kode FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()
            ap_line = c.execute(
                "SELECT keterangan, kredit FROM journal_lines WHERE header_kode=? AND coa_kode='AP-SYN-01' AND kredit > 0",
                (inv_row["journal_kode"],),
            ).fetchone()
        assert ap_line is not None
>       assert ap_line["keterangan"] == f"Hutang: {inv_kode}"
E       AssertionError: assert 'Hutang: ' == 'Hutang: PISYN-2610-001'
E         
E         - Hutang: PISYN-2610-001
E         + Hutang:

tests\test_wave3f2_purchase_line_tax_and_links.py:373: AssertionError
________ test_void_payment_out_clears_orphan_purchase_invoice_link_01 _________

pur_env = (<starlette.testclient.TestClient object at 0x000001BD0E7BE650>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-363\\test_void_payment_out_clears_o0\\wave3f2_synthetic.db')

    def test_void_payment_out_clears_orphan_purchase_invoice_link_01(pur_env):
        client, _ = pur_env
        _insert_staging_bank_stmt("BS-SYN-VOID", 1, 30_000_000)
    
        r_ic = client.post(
            "/api/purchase/instant-cash",
            json=_instant_cash_payload([_base_line("300000.00")], "BS-SYN-VOID", payment_method_kode="PM-BANK-SYN"),
        )
        assert r_ic.status_code == 200, r_ic.text
        inv_kode = r_ic.json()["inv_kode"]
        pay_kode = r_ic.json()["pay_kode"]
    
        with db() as c:
            link_before = c.execute("SELECT link_01 FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()["link_01"]
        assert link_before == pay_kode
    
        r_void = client.delete(f"/api/purchase/payments-out/{pay_kode}")
        assert r_void.status_code == 200, r_void.text
    
        with db() as c:
            pay_st = c.execute("SELECT status FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()["status"]
            inv_after = c.execute("SELECT status, link_01 FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()
            bs_after = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-SYN-VOID'").fetchone()
    
        assert pay_st == "VOID"
        assert inv_after["status"] == "OUTSTANDING"
>       assert inv_after["link_01"] is None
E       AssertionError: assert 'PAYSYN-2610-001' is None

tests\test_wave3f2_purchase_line_tax_and_links.py:402: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA 'AP-SYN-01' (Liabilitas Sintetik) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA 'BNK-SYN-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
___________ test_instant_cash_payment_method_data_blind_bank_guard ____________

pur_env = (<starlette.testclient.TestClient object at 0x000001BD0F9DC770>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-363\\test_instant_cash_payment_meth0\\wave3f2_synthetic.db')

    def test_instant_cash_payment_method_data_blind_bank_guard(pur_env):
        client, _ = pur_env
        _insert_staging_bank_stmt("BS-GUARD-1", 1, 20_000_000)
        _insert_staging_bank_stmt("BS-GUARD-2", 2, 20_000_000)
    
        bad_methods = ["PM-TIDAK-ADA", "PM-INACT-SYN", "PM-NC-SYN", "PM-CASH-SYN"]
        for pm_kode in bad_methods:
            for bs_idx in ("BS-GUARD-1", "BS-GUARD-2"):
                r = client.post(
                    "/api/purchase/instant-cash",
                    json=_instant_cash_payload([_base_line("200000.00")], bs_idx, payment_method_kode=pm_kode),
                )
>               assert r.status_code == 400, f"{pm_kode} + {bs_idx} expected 400, got {r.status_code}: {r.text}"
E               AssertionError: PM-TIDAK-ADA + BS-GUARD-1 expected 400, got 500: Internal Server Error
E               assert 500 == 400
E                +  where 500 = <Response [500 Internal Server Error]>.status_code

tests\test_wave3f2_purchase_line_tax_and_links.py:420: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA 'AP-SYN-01' (Liabilitas Sintetik) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA 'BNK-SYN-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py", line 2628, in create_instant_cash
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py", line 2558, in _do_action
    c.execute(
    ~~~~~~~~~^
        # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 6] FIX
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<22 lines>...
        )
        ^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 214, in execute
    self._cur = self._conn.execute(sql, params)
                ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^
sqlite3.IntegrityError: FOREIGN KEY constraint failed
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 60 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 90 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_zero_nominal_and_full_discount_in_multiline
FAILED tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line
FAILED tests/test_wave3f2_purchase_line_tax_and_links.py::test_create_invoice_hutang_description_uses_generated_inv_kode
FAILED tests/test_wave3f2_purchase_line_tax_and_links.py::test_void_payment_out_clears_orphan_purchase_invoice_link_01
FAILED tests/test_wave3f2_purchase_line_tax_and_links.py::test_instant_cash_payment_method_data_blind_bank_guard
====================== 5 failed, 1224 warnings in 7.14s =======================
```

---

## 4. LOG MENTAH UTUH PYTEST — FOTO SESUDAH

Perintah: `py -m pytest tests/test_wave3f2_purchase_line_tax_and_links.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_zero_nominal_and_full_discount_in_multiline PASSED [ 20%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line PASSED [ 40%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_create_invoice_hutang_description_uses_generated_inv_kode PASSED [ 60%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_void_payment_out_clears_orphan_purchase_invoice_link_01 PASSED [ 80%]
tests/test_wave3f2_purchase_line_tax_and_links.py::test_instant_cash_payment_method_data_blind_bank_guard PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 60 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave3f2_purchase_line_tax_and_links.py: 108 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
PASSED tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_zero_nominal_and_full_discount_in_multiline
PASSED tests/test_wave3f2_purchase_line_tax_and_links.py::test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line
PASSED tests/test_wave3f2_purchase_line_tax_and_links.py::test_create_invoice_hutang_description_uses_generated_inv_kode
PASSED tests/test_wave3f2_purchase_line_tax_and_links.py::test_void_payment_out_clears_orphan_purchase_invoice_link_01
PASSED tests/test_wave3f2_purchase_line_tax_and_links.py::test_instant_cash_payment_method_data_blind_bank_guard
====================== 5 passed, 1242 warnings in 8.68s =======================
```
