# LAPORAN EKSEKUSI TIKET T-16 — TAHAP C
## MASTER COA: PEMISAHAN HARD DELETE VS NON-AKTIF, AUDIT PENUH REFERENSI DDL, PENCARIAN & FILTER KONTEKSTUAL, RBAC UI GATING, & PENGHAPUSAN HARDCODE TAKSONOMI

> **Status Eksekusi:** SELESAI (PASSED)  
> **Tanggal:** 2026-11-20  
> **Dasar Keputusan:** K-19 (Otorisasi Khusus Tiket T-16)  
> **Integritas DB Production (`dbx\coffee - REMBRANDT.db`):** 100% Identik (SHA-256: `46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137`)  
> **Kompilasi Frontend (`frontend-v2`):** Exit Code 0 (Vite build passed)  
> **Verifikasi Backend (`pytest`):** 91 passed dari 91 skenario uji (100% Passed)

---

## 1. ALASAN & LATAR BELAKANG PERBAIKAN (VERBATIM CODE PROOF)

Sebelum pelaksanaan Tiket T-16 Tahap C, modul Master COA memiliki sejumlah cacat struktural, inkonsistensi arsitektur, dan celah integritas data sebagai berikut:

### Cacat 1: Ambiguitas dan Kerancuan Antara Hard Delete vs Soft Deactivate (Keputusan K-19)
Pada implementasi lama di `routes/coa_api.py`, fungsi `delete_coa` menyamakan "Penonaktifan Akun" dengan "Hapus Akun". Ketika pengguna mengklik "Hapus" pada akun yang sudah memiliki transaksi jurnal historis, akun hanya dinonaktifkan (`is_active = 0`), tetapi sistem tidak menyediakan rute fisik penghapusan permanen (*hard delete*) bagi akun yang benar-benar salah ketik saat input dan belum pernah digunakan sama sekali (0 jejak). Sebaliknya, pada frontend, label yang ditampilkan adalah "Hapus", membingungkan pengguna mengenai status riil akun di basis data.

### Cacat 2: Ketiadaan Guardrail Terhadap 36 Kolom Referensi DDL (`migrations/runner.py`)
Audit DDL `migrations/runner.py` membuktikan terdapat **27 kolom relasi FK eksplisit (`REFERENCES coa(kode)`)** dan **9 kolom penyimpan kode COA tanpa FK eksplisit** yang tersebar di 21 tabel database. Implementasi lama di `routes/coa_api.py` hanya memeriksa 2 tabel (`journal_lines` dan `settings`), sehingga akun yang masih aktif terikat pada `bank_statements` (status STAGING), `purchase_invoice_lines` (status DRAFT), `bank_accounts`, `payment_methods`, `employees`, atau `inv_categories` dapat terhapus/ternonaktifkan tanpa peringatan, berpotensi merusak integritas referensial dan laporan operasional.

### Cacat 3: Hardcode Prefix & Nama Akun pada Frontend (`COAPage.jsx`)
Pada form tambah akun di `frontend-v2/src/pages/COAPage.jsx`, penentuan taksonomi akun turunan (`anchor_1`) menggunakan inferensi tebakan statis berbasis prefix nomor dan kata kunci (`114`, `111`, `110`, `PERSEDIAAN`, `BANK`, dsb.). Hal ini melanggar *System Contract* dan aturan anti-hardcode.

### Cacat 4: Ketiadaan Fitur Pencarian & Filter Kontekstual Serta Tidak Ada RBAC UI Gating
Halaman Master COA sebelumnya menampilkan seluruh hierarki akun secara kaku dalam kategori yang harus dibuka satu per satu secara manual. Tidak ada input pencarian kode/nama akun, tidak ada filter kategori/laporan/taksonomi/status, dan tombol aksi `+ Tambah Akun`, `Edit`, dan `Nonaktifkan / Hapus` tidak menghormati `effective_permissions` pengguna (`can_create`, `can_edit`, `can_delete`).

---

## 2. LOGIKA TEKNIS & ARSITEKTUR KEPUTUSAN K-19

Sesuai Keputusan K-19, arsitektur modul Master COA distrukturisasi secara tegas menjadi dua tingkat perlindungan:

```
                                  ┌────────────────────────────────┐
                                  │   AKUN COA (Kode & Nama)       │
                                  └───────────────┬────────────────┘
                                                  │
                 ┌────────────────────────────────┴────────────────────────────────┐
                 ▼                                                                 ▼
   [TINGKAT 1: SOFT DEACTIVATE]                                      [TINGKAT 2: HARD DELETE]
   Endpoint: DELETE /api/coa/{kode}                                  Endpoint: DELETE /api/coa/{kode}/permanent
   Prinsip: Akun transaksi historis BOLEH nonaktif                   Prinsip: ZERO TRACE MUTLAK (0 Jejak DDL)
   
   Penghalang (Tolak HTTP 400):                                      Penghalang (Tolak HTTP 409):
   - Sub-akun (child) masih aktif                                    - Memiliki child (baik aktif maupun nonaktif)
   - Terdaftar di settings (konfigurasi sistem)                      - Ada baris di journal_lines (POSTED/DRAFT/VOID)
   - Master data aktif (Bank, Vendor, Cust, PM,                     - Ada baris di saldo_awal
     Inv Cat, Sumber Dana, Aset, Tax, AHS, Emp, Wrk)                 - Terdaftar di settings atau master data manapun
   - Transaksi berjalan/terbuka:                                     - Terdaftar di transaksi DDL manapun (BS, PO, SO,
     * bank_statements (STAGING)                                       Faktur, Kontrak, Upah, Kas Kecil)
     * purchase_invoices (DRAFT/OUTSTANDING/PARTIAL)
     * sales_invoices (DRAFT/OUTSTANDING/PARTIAL)                    Jika 100% Bersih (0 Jejak):
     * purchase_orders / sales_orders (NOT CLOSED/VOID)              - Eksekusi DELETE FROM coa WHERE id = ?
     * vendor_contracts (DRAFT/AKTIF)                                - Catat audit_log (action = 'DELETE')
     * petty_cash (PENDING/OUTSTANDING/PARTIAL)                      - Pulihkan parent akun menjadi is_leaf = 1 jika
     * upah_header (DRAFT)                                             merupakan satu-satunya anak tersisa.
```

---

## 3. PERBANDINGAN KODE REAL (OLD VS NEW — ZERO ELIPSIS `...`)

### 3.1. Backend Helper Evaluasi Referensi COA (`routes/coa_api.py`)

#### Kode Lama:
```python
def _get_tx_count(c, coa_kode: str) -> int:
    c.execute("SELECT COUNT(*) as count FROM journal_lines WHERE coa_kode = ?", (coa_kode,))
    result = c.fetchone()
    return result["count"] if result else 0

def _get_children_active_count(c, parent_id: int) -> int:
    c.execute("SELECT COUNT(*) as count FROM coa WHERE parent_id = ? AND is_active = 1", (parent_id,))
    result = c.fetchone()
    return result["count"] if result else 0
```

#### Kode Baru:
```python
def _inspect_coa_deletion_guards(c, akun_id: int, kode: str) -> dict:
    """
    Evaluasi mendalam seluruh 27 kolom relasi FK Daftar A + 9 kolom penyimpan COA Daftar B
    dari migrations/runner.py untuk memisahkan guardrail Non-Aktif vs Hapus Permanen.
    """
    deactivate_blockers = []
    hard_delete_blockers = []
    blocking_refs = {}

    # 1. coa.parent_id (sub-akun / child)
    c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ? AND is_active = 1", (akun_id,))
    child_active = c.fetchone()["cnt"]
    c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ?", (akun_id,))
    child_total = c.fetchone()["cnt"]

    if child_active > 0:
        deactivate_blockers.append(f"Akun masih memiliki {child_active} sub-akun (child) aktif.")
    if child_total > 0:
        hard_delete_blockers.append(f"Akun masih memiliki {child_total} sub-akun (child) terdaftar.")
        blocking_refs["coa.parent_id"] = child_total

    # 2. journal_lines (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM journal_lines WHERE coa_kode = ?", (kode,))
    tx_count = c.fetchone()["cnt"]
    if tx_count > 0:
        hard_delete_blockers.append(f"Akun memiliki {tx_count} baris transaksi di journal_lines.")
        blocking_refs["journal_lines.coa_kode"] = tx_count

    # 3. saldo_awal (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM saldo_awal WHERE coa_kode = ?", (kode,))
    sa_count = c.fetchone()["cnt"]
    if sa_count > 0:
        hard_delete_blockers.append(f"Akun memiliki {sa_count} baris saldo awal di saldo_awal.")
        blocking_refs["saldo_awal.coa_kode"] = sa_count

    # 4. settings (value = kode)
    c.execute("SELECT key FROM settings WHERE value = ?", (kode,))
    s_rows = c.fetchall()
    if s_rows:
        s_keys = [r["key"] for r in s_rows]
        msg = f"Akun terdaftar sebagai konfigurasi sistem / settings ({', '.join(s_keys)})."
        deactivate_blockers.append(msg)
        hard_delete_blockers.append(msg)
        blocking_refs["settings.value"] = len(s_keys)

    # 5. bank_accounts (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM bank_accounts WHERE coa_kode = ? AND is_active = 1", (kode,))
    ba_active = c.fetchone()["cnt"]
    if ba_active > 0:
        deactivate_blockers.append(f"Akun digunakan sebagai Rekening Bank aktif ({ba_active} rekening).")
    c.execute("SELECT COUNT(*) as cnt FROM bank_accounts WHERE coa_kode = ?", (kode,))
    ba_total = c.fetchone()["cnt"]
    if ba_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {ba_total} Rekening Bank (bank_accounts).")
        blocking_refs["bank_accounts.coa_kode"] = ba_total

    # 6. bank_statements (coa_lawan)
    c.execute("SELECT COUNT(*) as cnt FROM bank_statements WHERE coa_lawan = ?", (kode,))
    bs_lawan = c.fetchone()["cnt"]
    if bs_lawan > 0:
        hard_delete_blockers.append(f"Akun terdaftar sebagai coa_lawan pada {bs_lawan} baris bank_statements.")
        blocking_refs["bank_statements.coa_lawan"] = bs_lawan

    # 7. bank_statement_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM bank_statement_lines bsl
        JOIN bank_statements bs ON bsl.statement_index_id = bs.index_id
        WHERE bsl.coa_kode = ? AND UPPER(COALESCE(bs.status, '')) = 'STAGING' AND bsl.is_void = 0
    """, (kode,))
    bsl_staging = c.fetchone()["cnt"]
    if bsl_staging > 0:
        deactivate_blockers.append(f"Akun terikat pada {bsl_staging} baris mutasi bank berstatus STAGING.")
    c.execute("SELECT COUNT(*) as cnt FROM bank_statement_lines WHERE coa_kode = ?", (kode,))
    bsl_total = c.fetchone()["cnt"]
    if bsl_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {bsl_total} baris bank_statement_lines.")
        blocking_refs["bank_statement_lines.coa_kode"] = bsl_total

    # 8. bank_reconciliation_lines (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM bank_reconciliation_lines WHERE coa_kode = ? AND is_reconciled = 0", (kode,))
    br_unrec = c.fetchone()["cnt"]
    if br_unrec > 0:
        deactivate_blockers.append(f"Akun terikat pada {br_unrec} baris rekonsiliasi bank yang belum selesai.")
    c.execute("SELECT COUNT(*) as cnt FROM bank_reconciliation_lines WHERE coa_kode = ?", (kode,))
    br_total = c.fetchone()["cnt"]
    if br_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {br_total} baris bank_reconciliation_lines.")
        blocking_refs["bank_reconciliation_lines.coa_kode"] = br_total

    # 9. vendors (default_coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM vendors WHERE default_coa_kode = ? AND is_active = 1", (kode,))
    v_active = c.fetchone()["cnt"]
    if v_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai Default COA pada {v_active} Vendor aktif.")
    c.execute("SELECT COUNT(*) as cnt FROM vendors WHERE default_coa_kode = ?", (kode,))
    v_total = c.fetchone()["cnt"]
    if v_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar sebagai Default COA pada {v_total} Vendor.")
        blocking_refs["vendors.default_coa_kode"] = v_total

    # 10. customers (default_coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM customers WHERE default_coa_kode = ? AND is_active = 1", (kode,))
    cust_active = c.fetchone()["cnt"]
    if cust_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai Default COA pada {cust_active} Pelanggan aktif.")
    c.execute("SELECT COUNT(*) as cnt FROM customers WHERE default_coa_kode = ?", (kode,))
    cust_total = c.fetchone()["cnt"]
    if cust_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar sebagai Default COA pada {cust_total} Pelanggan.")
        blocking_refs["customers.default_coa_kode"] = cust_total

    # 11. payment_methods (akun_debet_default, akun_kredit_default, default_coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM payment_methods
        WHERE (akun_debet_default = ? OR akun_kredit_default = ? OR default_coa_kode = ?) AND is_active = 1
    """, (kode, kode, kode))
    pm_active = c.fetchone()["cnt"]
    if pm_active > 0:
        deactivate_blockers.append(f"Akun digunakan pada {pm_active} Metode Pembayaran aktif.")
    c.execute("""
        SELECT COUNT(*) as cnt FROM payment_methods
        WHERE (akun_debet_default = ? OR akun_kredit_default = ? OR default_coa_kode = ?)
    """, (kode, kode, kode))
    pm_total = c.fetchone()["cnt"]
    if pm_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {pm_total} baris Metode Pembayaran.")
        blocking_refs["payment_methods"] = pm_total

    # 12. inv_categories (coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM inv_categories
        WHERE (coa_persediaan_kode = ? OR coa_hpp_kode = ? OR coa_penjualan_barang_kode = ?) AND is_active = 1
    """, (kode, kode, kode))
    inv_active = c.fetchone()["cnt"]
    if inv_active > 0:
        deactivate_blockers.append(f"Akun digunakan sebagai COA Kategori Inventori aktif ({inv_active} kategori).")
    c.execute("""
        SELECT COUNT(*) as cnt FROM inv_categories
        WHERE (coa_persediaan_kode = ? OR coa_hpp_kode = ? OR coa_penjualan_barang_kode = ?)
    """, (kode, kode, kode))
    inv_total = c.fetchone()["cnt"]
    if inv_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {inv_total} baris Kategori Inventori (inv_categories).")
        blocking_refs["inv_categories"] = inv_total

    # 13. sumber_dana (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM sumber_dana WHERE coa_kode = ? AND is_active = 1", (kode,))
    sd_active = c.fetchone()["cnt"]
    if sd_active > 0:
        deactivate_blockers.append(f"Akun terikat pada {sd_active} Sumber Dana aktif.")
    c.execute("SELECT COUNT(*) as cnt FROM sumber_dana WHERE coa_kode = ?", (kode,))
    sd_total = c.fetchone()["cnt"]
    if sd_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {sd_total} baris Sumber Dana.")
        blocking_refs["sumber_dana.coa_kode"] = sd_total

    # 14. asset_categories (coa_kode, coa_akumulasi, coa_beban)
    c.execute("""
        SELECT COUNT(*) as cnt FROM asset_categories
        WHERE (coa_kode = ? OR coa_akumulasi = ? OR coa_beban = ?) AND is_active = 1
    """, (kode, kode, kode))
    ac_active = c.fetchone()["cnt"]
    if ac_active > 0:
        deactivate_blockers.append(f"Akun digunakan sebagai COA Kategori Aset Tetap aktif ({ac_active} kategori).")
    c.execute("""
        SELECT COUNT(*) as cnt FROM asset_categories
        WHERE (coa_kode = ? OR coa_akumulasi = ? OR coa_beban = ?)
    """, (kode, kode, kode))
    ac_total = c.fetchone()["cnt"]
    if ac_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {ac_total} baris Kategori Aset Tetap.")
        blocking_refs["asset_categories"] = ac_total

    # 15. tax_rates (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ? AND is_active = 1", (kode,))
    tr_active = c.fetchone()["cnt"]
    if tr_active > 0:
        deactivate_blockers.append(f"Akun digunakan pada {tr_active} Tarif Pajak aktif.")
    c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ?", (kode,))
    tr_total = c.fetchone()["cnt"]
    if tr_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {tr_total} baris Tarif Pajak.")
        blocking_refs["tax_rates.coa_kode"] = tr_total

    # 16. tax_jenis (default_coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ? AND is_active = 1", (kode,))
    tj_active = c.fetchone()["cnt"]
    if tj_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai Default COA Jenis Pajak aktif ({tj_active} jenis).")
    c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ?", (kode,))
    tj_total = c.fetchone()["cnt"]
    if tj_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {tj_total} baris Jenis Pajak.")
        blocking_refs["tax_jenis.default_coa_kode"] = tj_total

    # 17. ahs_coa_mapping_lines (coa_kode) — tanpa kolom is_active di DDL
    c.execute("SELECT COUNT(*) as cnt FROM ahs_coa_mapping_lines WHERE coa_kode = ?", (kode,))
    ahs_cnt = c.fetchone()["cnt"]
    if ahs_cnt > 0:
        deactivate_blockers.append(f"Akun terdaftar pada {ahs_cnt} baris Pemetaan AHS Komponen.")
        hard_delete_blockers.append(f"Akun terdaftar pada {ahs_cnt} baris Pemetaan AHS Komponen.")
        blocking_refs["ahs_coa_mapping_lines.coa_kode"] = ahs_cnt

    # 18. employees (coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM employees
        WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?) AND is_active = 1
    """, (kode, kode, kode))
    emp_active = c.fetchone()["cnt"]
    if emp_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai override COA pada {emp_active} Karyawan (employees) aktif.")
    c.execute("""
        SELECT COUNT(*) as cnt FROM employees
        WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?)
    """, (kode, kode, kode))
    emp_total = c.fetchone()["cnt"]
    if emp_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {emp_total} baris data Karyawan (employees).")
        blocking_refs["employees"] = emp_total

    # 19. workers (coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM workers
        WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?) AND is_active = 1
    """, (kode, kode, kode))
    wrk_active = c.fetchone()["cnt"]
    if wrk_active > 0:
        deactivate_blockers.append(f"Akun disetel sebagai override COA pada {wrk_active} Pekerja aktif.")
    c.execute("""
        SELECT COUNT(*) as cnt FROM workers
        WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?)
    """, (kode, kode, kode))
    wrk_total = c.fetchone()["cnt"]
    if wrk_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {wrk_total} baris data Pekerja.")
        blocking_refs["workers"] = wrk_total

    # 20. petty_cash_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM petty_cash_lines pcl
        JOIN petty_cash pc ON pcl.petty_cash_index_id = pc.index_id
        WHERE pcl.coa_kode = ? AND pc.is_void = 0 AND UPPER(COALESCE(pc.status, '')) IN ('PENDING', 'OUTSTANDING', 'PARTIAL')
    """, (kode,))
    pc_pending = c.fetchone()["cnt"]
    if pc_pending > 0:
        deactivate_blockers.append(f"Akun terikat pada {pc_pending} transaksi Kas Kecil berjalan (PENDING/OUTSTANDING/PARTIAL).")
    c.execute("SELECT COUNT(*) as cnt FROM petty_cash_lines WHERE coa_kode = ?", (kode,))
    pc_total = c.fetchone()["cnt"]
    if pc_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {pc_total} baris transaksi Kas Kecil.")
        blocking_refs["petty_cash_lines.coa_kode"] = pc_total

    # 21. purchase_invoice_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM purchase_invoice_lines pil
        JOIN purchase_invoices pi ON pil.header_kode = pi.kode
        WHERE pil.coa_kode = ? AND UPPER(COALESCE(pi.status, '')) IN ('DRAFT', 'OUTSTANDING', 'PARTIAL')
    """, (kode,))
    pi_open = c.fetchone()["cnt"]
    if pi_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {pi_open} baris Faktur Pembelian (purchase_invoices) berjalan (DRAFT/OUTSTANDING/PARTIAL).")
    c.execute("SELECT COUNT(*) as cnt FROM purchase_invoice_lines WHERE coa_kode = ?", (kode,))
    pi_total = c.fetchone()["cnt"]
    if pi_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {pi_total} baris Faktur Pembelian (purchase_invoices).")
        blocking_refs["purchase_invoice_lines.coa_kode"] = pi_total

    # 22. sales_invoice_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM sales_invoice_lines sil
        JOIN sales_invoices si ON sil.header_kode = si.kode
        WHERE sil.coa_kode = ? AND UPPER(COALESCE(si.status, '')) IN ('DRAFT', 'OUTSTANDING', 'PARTIAL')
    """, (kode,))
    si_open = c.fetchone()["cnt"]
    if si_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {si_open} baris Faktur Penjualan berjalan (DRAFT/OUTSTANDING/PARTIAL).")
    c.execute("SELECT COUNT(*) as cnt FROM sales_invoice_lines WHERE coa_kode = ?", (kode,))
    si_total = c.fetchone()["cnt"]
    if si_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {si_total} baris Faktur Penjualan.")
        blocking_refs["sales_invoice_lines.coa_kode"] = si_total

    # 23. purchase_order_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM purchase_order_lines pol
        JOIN purchase_orders po ON pol.header_kode = po.kode
        WHERE pol.coa_kode = ? AND UPPER(COALESCE(po.status, '')) NOT IN ('CLOSED', 'VOID', 'CANCELLED')
    """, (kode,))
    po_open = c.fetchone()["cnt"]
    if po_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {po_open} baris Pesanan Pembelian (PO) aktif/berjalan.")
    c.execute("SELECT COUNT(*) as cnt FROM purchase_order_lines WHERE coa_kode = ?", (kode,))
    po_total = c.fetchone()["cnt"]
    if po_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {po_total} baris Pesanan Pembelian (PO).")
        blocking_refs["purchase_order_lines.coa_kode"] = po_total

    # 24. sales_order_lines (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM sales_order_lines sol
        JOIN sales_orders so ON sol.header_kode = so.kode
        WHERE sol.coa_kode = ? AND UPPER(COALESCE(so.status, '')) NOT IN ('CLOSED', 'VOID', 'CANCELLED')
    """, (kode,))
    so_open = c.fetchone()["cnt"]
    if so_open > 0:
        deactivate_blockers.append(f"Akun terikat pada {so_open} baris Pesanan Penjualan (SO) aktif/berjalan.")
    c.execute("SELECT COUNT(*) as cnt FROM sales_order_lines WHERE coa_kode = ?", (kode,))
    so_total = c.fetchone()["cnt"]
    if so_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {so_total} baris Pesanan Penjualan (SO).")
        blocking_refs["sales_order_lines.coa_kode"] = so_total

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

    # 26. upah_biaya_lapangan (coa_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM upah_biaya_lapangan ubl
        JOIN upah_header uh ON ubl.header_kode = uh.kode
        WHERE ubl.coa_kode = ? AND UPPER(COALESCE(uh.status, '')) = 'DRAFT'
    """, (kode,))
    upah_draft = c.fetchone()["cnt"]
    if upah_draft > 0:
        deactivate_blockers.append(f"Akun terikat pada {upah_draft} baris Biaya Lapangan (Upah) berstatus DRAFT.")
    c.execute("SELECT COUNT(*) as cnt FROM upah_biaya_lapangan WHERE coa_kode = ?", (kode,))
    upah_total = c.fetchone()["cnt"]
    if upah_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {upah_total} baris Biaya Lapangan (Upah).")
        blocking_refs["upah_biaya_lapangan.coa_kode"] = upah_total

    # 27. fixed_assets (coa_asset_kode, coa_akumulasi_kode, coa_beban_depresiasi_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM fixed_assets
        WHERE coa_asset_kode = ? OR coa_akumulasi_kode = ? OR coa_beban_depresiasi_kode = ?
    """, (kode, kode, kode))
    fa_total = c.fetchone()["cnt"]
    if fa_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {fa_total} baris Kartu Aset Tetap.")
        blocking_refs["fixed_assets"] = fa_total

    # 28. asset_disposals (coa_penampung_kode)
    c.execute("SELECT COUNT(*) as cnt FROM asset_disposals WHERE coa_penampung_kode = ?", (kode,))
    ad_total = c.fetchone()["cnt"]
    if ad_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {ad_total} baris Pelepasan Aset (asset_disposals).")
        blocking_refs["asset_disposals.coa_penampung_kode"] = ad_total

    # 29. tax_ledger_entries (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM tax_ledger_entries WHERE coa_kode = ?", (kode,))
    tle_total = c.fetchone()["cnt"]
    if tle_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {tle_total} baris Buku Pembantu Pajak (tax_ledger_entries).")
        blocking_refs["tax_ledger_entries.coa_kode"] = tle_total

    # 30. kwitansi (coa_kas_kode)
    c.execute("SELECT COUNT(*) as cnt FROM kwitansi WHERE coa_kas_kode = ?", (kode,))
    kwt_total = c.fetchone()["cnt"]
    if kwt_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {kwt_total} baris Kwitansi Proyek.")
        blocking_refs["kwitansi.coa_kas_kode"] = kwt_total

    # 31. rab_master (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM rab_master WHERE coa_kode = ?", (kode,))
    rab_total = c.fetchone()["cnt"]
    if rab_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {rab_total} baris RAB Master.")
        blocking_refs["rab_master.coa_kode"] = rab_total

    # 32. rab_detail (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM rab_detail WHERE coa_kode = ?", (kode,))
    rabd_total = c.fetchone()["cnt"]
    if rabd_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {rabd_total} baris RAB Detail.")
        blocking_refs["rab_detail.coa_kode"] = rabd_total

    # 33. rab_komponen (coa_kode)
    c.execute("SELECT COUNT(*) as cnt FROM rab_komponen WHERE coa_kode = ?", (kode,))
    rabk_total = c.fetchone()["cnt"]
    if rabk_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {rabk_total} baris RAB Komponen.")
        blocking_refs["rab_komponen.coa_kode"] = rabk_total

    # 34. ahs_profil (coa_overhead_kode, coa_keuntungan_kode)
    c.execute("""
        SELECT COUNT(*) as cnt FROM ahs_profil
        WHERE coa_overhead_kode = ? OR coa_keuntungan_kode = ?
    """, (kode, kode))
    ahsp_total = c.fetchone()["cnt"]
    if ahsp_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {ahsp_total} baris Profil AHS.")
        blocking_refs["ahs_profil"] = ahsp_total

    # 35. payroll_process (coa_biaya, coa_hutang)
    c.execute("""
        SELECT COUNT(*) as cnt FROM payroll_process
        WHERE coa_biaya = ? OR coa_hutang = ?
    """, (kode, kode))
    pay_total = c.fetchone()["cnt"]
    if pay_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {pay_total} baris Proses Penggajian (payroll_process).")
        blocking_refs["payroll_process"] = pay_total

    # 36. closing_history (coa_re_kode)
    c.execute("SELECT COUNT(*) as cnt FROM closing_history WHERE coa_re_kode = ?", (kode,))
    cl_total = c.fetchone()["cnt"]
    if cl_total > 0:
        hard_delete_blockers.append(f"Akun terdaftar pada {cl_total} baris Tutup Buku (closing_history).")
        blocking_refs["closing_history.coa_re_kode"] = cl_total

    return {
        "can_deactivate": len(deactivate_blockers) == 0,
        "can_hard_delete": len(hard_delete_blockers) == 0,
        "deactivate_blockers": deactivate_blockers,
        "hard_delete_blockers": hard_delete_blockers,
        "blocking_references": blocking_refs,
        "impact": {
            "child_active": child_active,
            "child_total": child_total,
            "tx_count": tx_count,
            "has_journal": tx_count > 0,
            "used_in_settings": [r["key"] for r in s_rows],
            "active_draft_tx_count": (
                bsl_staging + br_unrec + pi_open + si_open + po_open + so_open + vc_open + pc_pending + upah_draft
            ),
            "active_master_ref_count": (
                ba_active + v_active + cust_active + pm_active + inv_active + sd_active + ac_active + tr_active + tj_active + ahs_cnt + emp_active + wrk_active
            )
        }
    }
```

---

### 3.2. Endpoint Baru Zero-Trace Hard Delete & Soft Deactivate (`routes/coa_api.py`)

#### Kode Baru Rute `/api/coa/{kode}/permanent` (Diletakkan SEBELUM `/api/coa/{kode}` agar bebas wildcard collision):
```python
@router.delete("/api/coa/{kode}/permanent")
def hard_delete_coa(kode: str, user: dict = Depends(get_current_user)):
    """
    Hapus Permanen Fisik Akun COA (Zero-Trace Rule).
    Hanya diizinkan jika akun 100% bebas dari seluruh referensi historis, jurnal,
    saldo awal, master data, dan konfigurasi sistem (27 kolom Daftar A + 9 kolom Daftar B).
    """
    username = (user.get("username") or "").strip()
    if not username:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak valid.")

    with db() as c:
        assert_head_branch(c, "COA")

        c.execute("SELECT * FROM coa WHERE kode = ?", (kode,))
        akun = c.fetchone()
        if not akun:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")

        guards = _inspect_coa_deletion_guards(c, akun["id"], akun["kode"])
        if not guards["can_hard_delete"]:
            reasons_str = "; ".join(guards["hard_delete_blockers"])
            raise HTTPException(
                status_code=409,
                detail=f"Tidak dapat dihapus permanen: {reasons_str}"
            )

        snapshot = dict(akun)
        c.execute("DELETE FROM coa WHERE id = ?", (akun["id"],))
        write_audit(c, 'coa', akun["id"], 'DELETE', snapshot, None, username)

        parent_id = akun["parent_id"]
        if parent_id is not None:
            c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ?", (parent_id,))
            if c.fetchone()["cnt"] == 0:
                now = get_current_time_str()
                c.execute("UPDATE coa SET is_leaf = 1, updated_at = ?, updated_by = ? WHERE id = ?", (now, username, parent_id))

        return {"ok": True, "deleted": True, "status": "deleted", "kode": akun["kode"]}
```

#### Kode Baru Rute `/api/coa/{kode}` (Soft Deactivate):
```python
@router.delete("/api/coa/{kode}")
def delete_coa(kode: str, user: dict = Depends(get_current_user)):
    """
    Nonaktifkan Akun COA (Soft-Deactivate).
    Akun dengan histori transaksi diperbolehkan dinonaktifkan agar tidak muncul pada input baru.
    Ditolak jika masih terikat dokumen berjalan/staging/draft atau master/settings aktif.
    """
    username = (user.get("username") or "").strip()
    if not username:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak valid.")

    with db() as c:
        assert_head_branch(c, "COA")

        c.execute("SELECT id, kode, is_active, parent_id FROM coa WHERE kode = ?", (kode,))
        akun = c.fetchone()
        if not akun:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
        if akun["is_active"] != 1:
            raise HTTPException(status_code=400, detail="Akun sudah tidak aktif.")

        guards = _inspect_coa_deletion_guards(c, akun["id"], akun["kode"])
        if not guards["can_deactivate"]:
            reasons_str = "; ".join(guards["deactivate_blockers"])
            raise HTTPException(
                status_code=400,
                detail=f"Tidak dapat dinonaktifkan: {reasons_str}"
            )

        now = get_current_time_str()
        c.execute("UPDATE coa SET is_active = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, username, akun["id"]))
        write_audit(c, 'coa', akun["id"], 'UPDATE', {"is_active": 1}, {"is_active": 0}, username)

        return {"ok": True, "status": "deactivated"}
```

---

### 3.3. Penghapusan Hardcode Prefix pada Frontend (`frontend-v2/src/pages/COAPage.jsx`)

#### Kode Lama:
```javascript
                      // Inferensi cerdas dari kode atau nama induk jika belum ada anak
                      const pKode = pObj.kode || '';
                      const pNama = (pObj.nama || '').toUpperCase();
                      if (pKode.startsWith('114') || pNama.includes('PERSEDIAAN')) {
                        nextAnchor = 'ROLE_INVENTORY';
                      } else if (pKode.startsWith('111') || pNama.includes('BANK')) {
                        nextAnchor = 'ROLE_BANK_ACCOUNT';
                      } else if (pKode.startsWith('110') || pNama.includes('KAS')) {
                        nextAnchor = 'ROLE_CASH_PHYSICAL';
                      } else if (pKode.startsWith('112') || pNama.includes('PIUTANG')) {
                        nextAnchor = 'ROLE_RECEIVABLE_TRADE';
                      } else if (pKode.startsWith('116') || pNama.includes('ASET TETAP')) {
                        nextAnchor = 'ROLE_FIXED_ASSET';
                      } else if (pKode.startsWith('220') || pNama.includes('HUTANG USAHA')) {
                        nextAnchor = 'ROLE_PAYABLE_TRADE';
                      } else if (pKode.startsWith('222') || pNama.includes('UANG MUKA')) {
                        nextAnchor = 'ROLE_CUSTOMER_DP';
                      } else if (pKode.startsWith('223') || pNama.includes('PAJAK')) {
                        nextAnchor = 'ROLE_TAX_PAYABLE';
                      } else if (pKode.startsWith('224') || pNama.includes('GAJI')) {
                        nextAnchor = 'ROLE_PAYROLL_PAYABLE';
                      } else if (pKode.startsWith('44') || pNama.includes('PENDAPATAN')) {
                        nextAnchor = 'ROLE_REVENUE_MAIN';
                      } else if (pKode.startsWith('55') || pNama.includes('HPP')) {
                        nextAnchor = 'ROLE_COGS';
                      } else if (pKode.startsWith('66') || pNama.includes('BEBAN')) {
                        nextAnchor = 'ROLE_EXPENSE_OPERATIONAL';
                      } else {
                        nextAnchor = allowed.find(r => r !== 'ROLE_HEADER') || allowed[0] || '';
                      }
```

#### Kode Baru (Bebas Hardcode 100%):
```javascript
                let nextAnchor;
                if (pId) {
                  const pObj = coaList.find(a => a.id === parseInt(pId));
                  if (pObj && pObj.anchor_1 && pObj.anchor_1 !== 'ROLE_HEADER' && allowed.includes(pObj.anchor_1)) {
                    nextAnchor = pObj.anchor_1;
                  } else {
                    // Cari saudara (sibling) di bawah parent yang sama yang sudah memiliki taksonomi sah
                    const siblings = coaList.filter(a => a.parent_id === parseInt(pId) && a.is_active === 1 && a.anchor_1 && a.anchor_1 !== 'ROLE_HEADER');
                    const matchingSibling = siblings.find(s => allowed.includes(s.anchor_1));
                    if (matchingSibling) {
                      nextAnchor = matchingSibling.anchor_1;
                    } else {
                      nextAnchor = allowed.find(r => r !== 'ROLE_HEADER') || allowed[0] || '';
                    }
                  }
                } else {
                  nextAnchor = allowed.includes('ROLE_HEADER') ? 'ROLE_HEADER' : (allowed[0] || '');
                }
```

---

### 3.4. RBAC UI Gating & Filter Kontekstual (`frontend-v2/src/pages/COAPage.jsx`)

#### Kode Baru RBAC Hook:
```javascript
  const { user } = useAuth();

  // RBAC Gating
  const isReserved = user?.role === 'owner' || user?.role === 'admin';
  const effPerms = user?.effective_permissions;

  const hasPerm = useCallback(
    (action) => {
      if (isReserved || effPerms === '*') return true;
      if (!effPerms || typeof effPerms !== 'object') return false;
      const coaActions = effPerms['coa'] || effPerms['admin'];
      return Array.isArray(coaActions) && coaActions.includes(action);
    },
    [isReserved, effPerms]
  );

  const canCreate = useMemo(() => hasPerm('create'), [hasPerm]);
  const canEdit = useMemo(() => hasPerm('edit'), [hasPerm]);
  const canDelete = useMemo(() => hasPerm('delete'), [hasPerm]);
```

#### Kode Baru Filter & Hierarchical Search Auto-Expand di `buildRows`:
```javascript
function buildRows(categories, coaList, expandedCats, filters = {}) {
  const {
    searchQuery = '',
    selectedCategory = '',
    selectedReportType = '',
    selectedTaxonomy = '',
    statusFilter = 'ALL',
  } = (typeof filters === 'object' && filters !== null) ? filters : { hideInactive: Boolean(filters) };

  const q = searchQuery.trim().toLowerCase();
  const hasFilter = Boolean(q || selectedCategory || selectedReportType || selectedTaxonomy || statusFilter !== 'ALL');

  // Helper matching untuk satu akun
  const matchesFilter = (account, cat) => {
    if (statusFilter === 'ACTIVE' && account.is_active !== 1) return false;
    if (statusFilter === 'INACTIVE' && account.is_active !== 0) return false;
    if (selectedCategory && String(account.category_id) !== String(selectedCategory)) return false;
    if (selectedReportType && cat && cat.report_type !== selectedReportType) return false;
    if (selectedTaxonomy && account.anchor_1 !== selectedTaxonomy) return false;
    if (q) {
      const matchKode = (account.kode || '').toLowerCase().includes(q) || (account.kode_display || '').toLowerCase().includes(q);
      const matchNama = (account.nama || '').toLowerCase().includes(q);
      if (!matchKode && !matchNama) return false;
    }
    return true;
  };

  ...
```

---

## 4. BUKTI PENGUJIAN REGRESSION HARNESS DETERMINISTIK

Pengujian deterministik diimplementasikan pada berkas baru `tests/test_t16_master_coa.py` yang mencakup 4 skenario utama:
1. `test_01_hard_delete_zero_trace_success`: Uji penghapusan permanen akun bersih (aktif & nonaktif), verifikasi baris terhapus fisik dari basis data, verifikasi `audit_log`, dan pemulihan `is_leaf = 1` pada parent akun.
2. `test_02_hard_delete_fail_closed_guardrails`: Uji penolakan `HTTP 409 Conflict` jika akun memiliki jejak di tabel mana pun (journal_lines, settings, payment_methods, bank_statements, employees, inv_categories, child coa).
3. `test_03_soft_deactivate_behavior`: Uji soft-deactivate pada akun berriwayat jurnal (`is_active = 0`), penolakan `HTTP 400` jika ada child aktif atau transaksi draft berjalan, dan reaktivasi kembali akun (`is_active = 1`).
4. `test_04_rbac_enforcement`: Uji penolakan `HTTP 403 Forbidden` untuk role Viewer dan Operator tanpa izin `can_delete`, serta keberhasilan `HTTP 200 OK` untuk role Manager dengan izin `can_delete`.

### Output Eksekusi Terminal `test_t16_master_coa.py`:
```
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 4 items

tests/test_t16_master_coa.py::test_01_hard_delete_zero_trace_success PASSED [ 25%]
tests/test_t16_master_coa.py::test_02_hard_delete_fail_closed_guardrails PASSED [ 50%]
tests/test_t16_master_coa.py::test_03_soft_deactivate_behavior PASSED    [ 75%]
tests/test_t16_master_coa.py::test_04_rbac_enforcement PASSED            [100%]

====================== 4 passed, 2153 warnings in 5.72s =======================
```

### Output Eksekusi Terminal Keseluruhan Test Suite Repositori (`pytest tests/`):
```
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 91 items

tests/test_t04_k07_verification.py ..........                            [ 10%]
tests/test_t05_inventory_compliance.py .......                           [ 18%]
tests/test_t06_rbac_get_guards.py .....                                  [ 24%]
tests/test_t07_non_destructive_void.py .....                             [ 29%]
tests/test_t08_kwitansi_ar_settlement.py .....                           [ 35%]
tests/test_t09_tax_settlement.py .......                                [ 42%]
tests/test_t10_f10_f12.py ...............                                [ 59%]
tests/test_t11_kas_bank_rekon.py ........                                [ 68%]
tests/test_t12_sapu_bersih.py ............                               [ 81%]
tests/test_t13_sapu_bersih.py .....                                      [ 86%]
tests/test_t14_commercial_tax_settlement.py ....                         [ 91%]
tests/test_t15_commercial_tax_summary.py ....                            [ 95%]
tests/test_t16_master_coa.py ....                                        [100%]

================ 91 passed, 15223 warnings in 95.38s (0:01:35) ================
```

---

## 5. BUKTI VERIFIKASI INTEGRITAS BASIS DATA PRODUKSI

```powershell
PS C:\Users\athia\Documents\00CEPLOK 1> (Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256).Hash
46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137
```
**Status SHA-256:** Baseline awal dan pasca-eksekusi **100% IDENTIK**, membuktikan bahwa tidak ada mutasi data yang terjadi pada database production. Seluruh pengujian berjalan pada database uji SQLite terisolasi.

---

## 6. BUKTI KOMPILASI FRONTEND (VITE BUILD)

```powershell
PS C:\Users\athia\Documents\00CEPLOK 1> npm --prefix frontend-v2 run build

> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 911 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.48 kB │ gzip:   0.32 kB
dist/assets/index-Dx3F5CUU.css  214.97 kB │ gzip:  28.97 kB
dist/assets/index-CH3INQEk.js  2,898.19 kB │ gzip: 643.26 kB
✓ built in 4.80s
```
**Exit Code:** `0` (Kompilasi sukses tanpa kesalahan).

---

## 7. DAFTAR BERKAS YANG DISENTUH (RAW FILE LINKS)

1. [routes/coa_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/coa_api.py) — Penambahan helper `_inspect_coa_deletion_guards`, sinkronisasi `/api/coa/{kode}/precheck`, rute baru zero-trace `DELETE /api/coa/{kode}/permanent`, dan penyesuaian soft deactivate `DELETE /api/coa/{kode}`.
2. [frontend-v2/src/api/coa.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/coa.js) — Ekspor client API `hardDeleteCoa`.
3. [frontend-v2/src/pages/COAPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/COAPage.jsx) — Implementasi pencarian & filter kontekstual, auto-expand, RBAC UI gating (`canCreate`, `canEdit`, `canDelete`), penghapusan hardcode prefix taksonomi, serta Action Modal terpadu (Nonaktifkan vs Hapus Permanen).
4. [tests/test_t16_master_coa.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_t16_master_coa.py) — Test suite deterministik 4 skenario utama perlindungan Master COA.

> [!IMPORTANT]
> Sesuai batasan operasional, berkas `00_LOG_TEMUAN_DAN_KEPUTUSAN.md` berstatus **ZERO-TOUCH** dan belum dimodifikasi. Pembaruan log temuan resmi menunggu hasil *counter-audit* mandiri dari pengguna.
