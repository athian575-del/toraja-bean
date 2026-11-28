# LAPORAN AUDIT HILIR BAGIAN B: LAPORAN PROYEK, LAPORAN KEUANGAN, AR AGING, KARTU PIUTANG, POSISI DP, CETAKAN PDF & VALIDASI UI
**Kode Dokumen:** `audit_reports/blind_o2c_radius/05B_audit_hilir_laporan_cetakan_ui.md`  
**Fokus Audit:** Laporan Subledger Piutang & DP, Kinerja Proyek, Arus Kas, Cetakan PDF/HTML, Validasi Frontend V2  
**Mode Operasional:** Strict Read-Only Audit (Zero Mutation, 0 Patch, DBV-87 Locked)  
**Waktu Audit:** 2026-11-24  

---

## BAGIAN 1: BUKTI INTEGRITAS AWAL (SHA256 DB PRODUCTION SEBELUM)

Audit ini dijalankan di bawah protokol ketat **Read-Only Default** tanpa melakukan mutasi kode sumber, skema DDL, maupun data biner fisik database SQLite produksi `dbx/coffee - REMBRANDT.db`.

Pemeriksaan nilai hash SHA256 basis data sebelum audit:
```powershell
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
*Status: Hash awal cocok 100% dengan baseline audit otoritatif.*

---

## BAGIAN 2: BEDAH VERBATIM LAPORAN SUBLEDGER & PROYEK

### 2.1. Laporan Posisi DP Pelanggan (`routes/reports_api.py`)
Fungsi `rep_dp_position` melayani endpoint `GET /api/reports/dp-position`.

Kutipan verbatim kode pada [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L860-L938):
```python
@router.get("/api/reports/dp-position")
def rep_dp_position(customer_kode: Optional[str] = None):
    with db() as c:
        branch_id = get_current_branch_id(c)
        today_str = get_current_date_str()
        today_date = datetime.strptime(today_str, "%Y-%m-%d").date()

        # ── 1. Scope of DP documents (anchor_1='DP', status<>'VOID', branch_id) ──
        # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
        # Selaraskan dengan alokasi kwitansi proyek (KWITANSI_DP_AMORTIZATION & KWITANSI_DP_APPLY)
        # serta kecualikan dokumen target yang berstatus VOID.
        doc_query = """
            SELECT 
                ph.kode,
                ph.tanggal,
                ph.customer_kode,
                COALESCE(cu.nama, '') AS customer_nama,
                ph.nominal_total,
                COALESCE(ph.anchor_2, '') AS anchor_2,
                COALESCE(SUM(
                    CASE
                        WHEN pl.header_kode IS NOT NULL
                         AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
                         AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
                        THEN pl.nominal_alokasi
                        ELSE 0
                    END
                ), 0) AS allocated
            FROM payment_in_header ph
            LEFT JOIN customers cu ON ph.customer_kode = cu.kode
            LEFT JOIN payment_in_lines pl
                   ON pl.header_kode = ph.kode
                  AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
            LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
            LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
            WHERE ph.anchor_1 = 'DP'
              AND ph.status <> 'VOID'
              AND ph.branch_id = ?
        """
        doc_params = [branch_id]
        if customer_kode:
            doc_query += " AND ph.customer_kode = ?"
            doc_params.append(customer_kode)

        doc_query += " GROUP BY ph.kode ORDER BY ph.tanggal DESC, ph.kode DESC"
        raw_docs = rows(c.execute(doc_query, tuple(doc_params)).fetchall())

        documents = []
        cust_agg = {}

        for r in raw_docs:
            nom_sen = int(r["nominal_total"] or 0)
            alloc_sen = int(r["allocated"] or 0)
            sisa_sen = nom_sen - alloc_sen
```

**Temuan Kritis Bedah Kode:**
1. **Kegagalan Penyaringan DP berstatus `anchor_2 = 'RESOLVED'`:**
   Pada klausul `WHERE ph.anchor_1 = 'DP' AND ph.status <> 'VOID' AND ph.branch_id = ?`, query **SAMA SEKALI TIDAK MENGECEK** nilai `ph.anchor_2`.
   Saat DP diselesaikan via `resolve_down_payment` (`routes/customer_dp_api.py`), jika DP tersebut pernah dialokasikan sebagian (`applied_sen > 0`), status header sengaja dipertahankan `'POSTED'` dan `anchor_2` diubah menjadi `'RESOLVED'`. Karena `resolve_down_payment` membukukan jurnal pembalik / penutupan langsung ke Buku Besar (`akun_uang_muka_customer` menjadi Rp 0) tanpa menyisipkan baris di `payment_in_lines`, maka `SUM(pl.nominal_alokasi)` hanya menghitung alokasi faktur lama. Akibatnya, `sisa_sen = nom_sen - alloc_sen` menghasilkan nilai sisa sisa uang muka yang seolah-olah masih aktif menggantung (Ghost Deposit Balance).
2. **Ketiadaan Parameter Cut-Off Tanggal (`as_of_date`):**
   Fungsi `rep_dp_position` hanya menerima `customer_kode: Optional[str] = None`. Tanggal acuan selalu di-hardcode ke `today_str = get_current_date_str()`. Pengguna tidak dapat menarik laporan posisi DP per tanggal lampau (misal per akhir bulan tutup buku).
3. **Asimetri Nilai Bruto Subledger vs Pokok GL:**
   Kolom `ph.nominal_total` adalah nilai bruto termasuk PPN (misal Rp 11.100.000), sedangkan saldo akun liabilitas kontrak GL `akun_uang_muka_customer` hanya mencatat pokok DPP (Rp 10.000.000). Tidak ada kolom rekonsiliasi atau pemisahan porsi PPN pada laporan ini.

---

### 2.2. Laporan Kartu Piutang & Ketiadaan AR Aging (`routes/reports_api.py` & `gl_engine/reports.py`)
Dalam `routes/reports_api.py`, endpoint piutang didefinisikan sebagai berikut:

Kutipan verbatim kode pada [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L87-L103):
```python
@router.get("/api/reports/kartu-piutang")
def rep_ar_sum(year: Optional[str] = None, month: Optional[str] = None):
    if not year:
        year = str(datetime.now().year)
    with db() as c:
        branch_id = get_current_branch_id(c)
        akun_piutang = get_setting(c, 'akun_piutang')
        if not akun_piutang:
            raise HTTPException(400, "Setting akun_piutang belum dikonfigurasi")
        start_date, end_date = period_bounds(year, month)
        return accounts_receivable_summary(
            c,
            control_coa_kode=akun_piutang,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        )
```

Dan untuk kartu piutang per pelanggan pada [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L752-L775):
```python
@router.get("/api/reports/ar")
def rep_ar(
    customer_kode: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    if not customer_kode:
        raise HTTPException(400, "customer_kode wajib diisi")
    if start_date is None or end_date is None:
        raise HTTPException(400, "start_date dan end_date wajib diisi")

    with db() as c:
        branch_id = get_current_branch_id(c)
        akun_piutang = get_setting(c, 'akun_piutang')
        if not akun_piutang:
            raise HTTPException(400, "Setting akun_piutang belum dikonfigurasi")
        return accounts_receivable_card(
            c,
            customer_kode=customer_kode,
            control_coa_kode=akun_piutang,
            start_date=start_date,
            end_date=end_date,
            branch_id=branch_id,
        )
```

Implementasi logika mesin GL di [gl_engine/reports.py](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py#L679-L726):
```python
def accounts_receivable_summary(
    c,
    *,
    control_coa_kode: str,
    start_date: str,
    end_date: str,
    branch_id: int,
) -> dict:
    prior = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date="0001-01-01",
        end_date=start_date,
        alias="jh",
        end_exclusive=True,
    )
    requested = build_report_filter(
        "journal_header",
        branch_id=branch_id,
        start_date=start_date,
        end_date=end_date,
        alias="jh",
    )
    raw = rows(
        c.execute(
            "SELECT jl.customer_kode,COALESCE(cu.nama,jl.customer_kode) AS customer_nama,"
            "COALESCE(SUM(jl.sa_delta),0) AS saldo_awal,"
            "COALESCE(SUM(jl.tagihan),0) AS tagihan,"
            "COALESCE(SUM(jl.dibayar),0) AS dibayar "
            "FROM ("
            "  SELECT jl.customer_kode,(jl.debit-jl.kredit) AS sa_delta,0 AS tagihan,0 AS dibayar "
            "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"  WHERE {prior.sql} AND jl.coa_kode=? AND jl.branch_id=? "
            "    AND jl.customer_kode IS NOT NULL AND jl.customer_kode<>'' "
            "  UNION ALL "
            "  SELECT jl.customer_kode,0 AS sa_delta,jl.debit AS tagihan,jl.kredit AS dibayar "
            "  FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
            f"  WHERE {requested.sql} AND jl.coa_kode=? AND jl.branch_id=? "
            "    AND jl.customer_kode IS NOT NULL AND jl.customer_kode<>'' "
            ") jl "
            "LEFT JOIN customers cu ON cu.kode=jl.customer_kode "
            "GROUP BY jl.customer_kode,cu.nama ORDER BY customer_nama",
            prior.params
            + (control_coa_kode, branch_id)
            + requested.params
            + (control_coa_kode, branch_id),
        ).fetchall()
    )
```

**Temuan Kritis Bedah Kode:**
1. **Ketiadaan Total Endpoint & Logika AR Aging (`/reports/ar-aging`):**
   Pemeriksaan menyeluruh pada `routes/` dan `gl_engine/` membuktikan bahwa fungsi `get_ar_aging_report` maupun rute `/reports/ar-aging` **TIDAK PERNAH DIIMPLEMENTASIKAN** di seluruh repositori.
2. **Arsitektur GL-Driven Murni (Buku Pembantu Berbasis Jurnal):**
   Kartu piutang di Ceplok ERP tidak membaca tabel operasional `sales_invoices` atau `kwitansi` secara langsung. Sistem membaca `journal_lines jl JOIN journal_header jh` dengan filter `jl.coa_kode = control_coa_kode` dan `jl.customer_kode IS NOT NULL`.
   - **Dual-Pillar Coverage:** Baik faktur komersial maupun kwitansi termin/retensi yang telah diposting otomatis menjurnal ke `control_coa_kode` dengan menyertakan `customer_kode`, sehingga tercakup secara natural.
   - **Anti-Ghost AR (POS Tunai):** Transaksi POS (`direct_sales_api.py`) mendebet Kas/Bank langsung dan tidak pernah menyentuh `akun_piutang`. POS otomatis steril dari Kartu Piutang.
   - **Anti-Double-Counting:** Alokasi DP (`KWITANSI_DP_APPLY` / `KWITANSI_DP_AMORTIZATION`) yang mengkredit piutang dan pelunasan kasir masuk sebagai `jl.kredit` (kolom `dibayar`), sehingga piutang berkurang secara presisi.
   - **Kepatuhan Historical Cut-Off:** Karena query menggunakan `prior.sql` dan `requested.sql` yang menyaring `jh.tanggal`, pelunasan di bulan depan **TIDAK AKAN** mengurangi piutang per tanggal cut-off akhir bulan berjalan.

---

### 2.3. Laporan Laba Rugi Kinerja Proyek (`routes/project_profitability_api.py`)
Kutipan verbatim kode pada [routes/project_profitability_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L42-L82):
```python
def _calculate_profitability_data(c, cost_center: str):
    cc = c.execute(
        """
        SELECT cc.*, cust.nama AS customer_nama
        FROM cost_centers cc
        LEFT JOIN customers cust ON cc.customer_kode = cust.kode
        WHERE cc.kode = ?
        """,
        (cost_center,)
    ).fetchone()

    if not cc:
        raise HTTPException(404, f"Proyek '{cost_center}' tidak ditemukan")

    gl_rows = rows(c.execute(
        """
        SELECT 
            jl.coa_kode,
            c.nama AS coa_nama,
            COALESCE(c.anchor_1, cat.anchor_1, '') AS anchor_1,
            COALESCE(c.anchor_2, cat.anchor_2, '') AS anchor_2,
            COALESCE(cat.normal_balance, 'D') AS normal_balance,
            COALESCE(cat.kode, '') AS category_kode,
            COALESCE(cat.nama, '') AS category_nama,
            COALESCE(cat.report_type, '') AS report_type,
            COALESCE(SUM(jl.debit), 0) AS debit_sen,
            COALESCE(SUM(jl.kredit), 0) AS kredit_sen
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        JOIN coa c ON c.kode = jl.coa_kode
        LEFT JOIN coa_categories cat ON cat.id = c.category_id
        WHERE jl.cost_center = ?
          AND jh.is_void = 0
          AND COALESCE(jh.void_at, '') = ''
          AND COALESCE(jh.reversal_of_kode, '') = ''
          AND jh.is_active = 1
        GROUP BY jl.coa_kode, c.nama, COALESCE(c.anchor_1, cat.anchor_1, ''), COALESCE(c.anchor_2, cat.anchor_2, ''), cat.normal_balance, cat.kode, cat.nama, cat.report_type
        ORDER BY jl.coa_kode ASC
        """,
        (cost_center,)
    ).fetchall())
```
Dan endpoint publiknya pada baris 313–326:
```python
@router.get("/project-profitability/{cost_center}")
def get_project_profitability(cost_center: str):
    """Menampilkan laporan laba rugi komparatif proyek berdasarkan posting GL."""
    with db() as c:
        return _calculate_profitability_data(c, cost_center)


@router.get("/project-profitability/{cost_center}/pdf")
def get_project_profitability_pdf(cost_center: str):
    """Mencetak dokumen resmi laporan laba rugi kinerja proyek format PDF."""
    with db() as c:
        data = _calculate_profitability_data(c, cost_center)
        proj = data["project"]
```

**Temuan Kritis Bedah Kode:**
1. **Kebocoran Isolasi Cabang Multi-Tenant (`branch_id`):**
   Fungsi `_calculate_profitability_data` dan endpoint `get_project_profitability` **TIDAK MEMERIKSA `branch_id` SAMA SEKALI**. Tidak ada filter `WHERE cc.branch_id = ?` dan tidak ada validasi `if cc.branch_id != get_current_branch_id(c): raise HTTPException(403)`. Pengguna di Cabang B dapat melihat dan mencetak Laba Rugi proyek milik Cabang A hanya dengan memanggil `/api/reports/project-profitability/{kode}`.
2. **Blast Radius dari File 03B (`cost_center = NULL` pada Klaim Retensi):**
   Pada File 03B ditemukan bahwa jurnal pencairan retensi (`post_retention_claim`) mengosongkan kolom `cost_center` pada `journal_lines`.
   - **Dampak pada Pendapatan Proyek:** Nilai `total_pendapatan_sen` dihitung dari akun pendapatan (`ROLE_REVENUE` / `REV.O` / PL Kredit). Pendapatan proyek diakui pada saat penerbitan kwitansi termin awal (di mana `cost_center` terisi). Klaim retensi murni mutasi akun neraca (`Dr Piutang Usaha, Cr Piutang Retensi`), sehingga hilangnya `cost_center` pada klaim retensi **TIDAK MERUSAK** angka laba rugi pendapatan proyek.
   - **Dampak pada Subledger Piutang Retensi per Proyek:** Jika dilakukan audit buku besar akun `Piutang Retensi` per cost center, saldo piutang retensi proyek tidak akan pernah ter-offset menjadi nol karena baris pembaliknya bertuan `NULL`.

---

### 2.4. Penyerapan Kas Proyek & Arus Kas Masuk (`routes/project_cash_absorption_api.py` & `routes/arus_kas_api.py`)
Kutipan verbatim kalkulasi kas masuk termin di [routes/project_cash_absorption_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L767-L787):
```python
    out: Dict[str, int] = {}
    for r in rows(c.execute(
        f"""
        SELECT COALESCE(kw.cost_center, si.cost_center) AS cc_kode,
               COALESCE(SUM({expr}), 0) AS val
        FROM payment_in_lines pl
        JOIN payment_in_header ph ON ph.kode = pl.header_kode
        LEFT JOIN journal_header jrev
               ON ph.journal_kode IS NOT NULL AND ph.journal_kode <> ''
              AND jrev.reversal_of_kode = ph.journal_kode
              AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1
              AND jrev.branch_id = ph.branch_id
        LEFT JOIN kwitansi kw ON kw.kode = pl.link_01 AND kw.branch_id = ph.branch_id
        LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode AND si.branch_id = ph.branch_id
        WHERE {" AND ".join(clauses)}
        GROUP BY COALESCE(kw.cost_center, si.cost_center)
        """,
        tuple(params),
    ).fetchall()):
        if r["cc_kode"]:
            out[r["cc_kode"]] = int(r["val"] or 0)
    return out
```

Dan pada Laporan Arus Kas [routes/arus_kas_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py#L219-L238):
```python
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
```

**Temuan Kritis Bedah Kode:**
1. **Asimetri Perhitungan Kas Masuk: Kas Proyek (Bruto Alokasi) vs Arus Kas (Netto Bank):**
   - Di `project_cash_absorption_api.py`, `_calc_projects_termin_in_map` menjumlahkan `{expr}` yang bersumber dari `pl.nominal_alokasi`. Nilai ini adalah **piutang bruto yang dilunasi** (termasuk porsi potongan PPh 23 yang disetor klien).
   - Di `arus_kas_api.py`, sistem menerapkan metode langsung (*Direct Method*) dengan menyaring `WHERE jl.coa_kode IN ({kas_coas})`. Akun kas/bank hanya didebet sebesar **uang kas riil yang masuk bank** (netto setelah potongan PPh 23). Baris pemotongan PPh 23 masuk ke akun `Uang Muka PPh 23` sehingga otomatis tidak terbaca di arus kas. Hal ini 100% selaras dengan PSAK 2 (Arus Kas).
2. **Penanganan Klaim Retensi:**
   Saat klaim retensi dilunasi oleh klien, pelunasan kasir mencatat `pl.link_01 = retention_kode`. Query `_calc_projects_termin_in_map` melakukan `LEFT JOIN kwitansi kw ON kw.kode = pl.link_01`. Karena pada tabel `kwitansi` kolom `cost_center` terisi, maka pelunasan klaim retensi **berhasil dipetakan ke proyek**, sehingga kas masuk proyek tidak hilang.

---

## BAGIAN 3: BEDAH VERBATIM CETAKAN DOKUMEN & FRONTEND

### 3.1. Kwitansi Termin Kontraktor (`routes/contractor_billing_api.py` & `TEMPLATES/kwitansi_termin_kontraktor.html`)
Kutipan verbatim endpoint pratinjau di [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2711-L2758):
```python
    with db() as c:
        branch_id = get_current_branch_id(c)

        inv = row(c.execute(
            """SELECT kw.*, cc.nama as project_nama, cc.lokasi as project_lokasi,
                      cust.nama as customer_nama, cust.npwp as customer_npwp, cust.alamat as customer_alamat
               FROM kwitansi kw
               LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
               LEFT JOIN customers cust ON kw.customer_kode = cust.kode
               WHERE kw.kode = ?""",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")

        if int(inv.get("branch_id") or 0) != branch_id:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")

        context = _build_receipt_context(c, inv, generated_by="PREVIEW")

        try:
            rendered = render_business_document(
                context,
                output_format=output_format,
                preview=True,
                copy_no=0,
                template_name="kwitansi_termin_kontraktor.html",
            )

            # Jika dokumen sudah POSTED (resmi), catat jejak cetak ke document_print_log
            if inv.get("journal_kode") and inv.get("status") == "POSTED":
                try:
                    record_document_print(
                        c,
                        source_table="kwitansi",
                        document_type=_CONTRACTOR_RECEIPT_TYPE,
                        document_kode=kode,
                        branch_id=branch_id,
                        printed_by=user.get("username", "system") if isinstance(user, dict) else "system",
                        rendered_content=rendered.content,
                        renderer_version=rendered.renderer_version,
                        output_format=output_format,
                        metadata={"source": "receipt_preview", "status": "POSTED"}
                    )
                except Exception as e_log:
                    _log.warning("Gagal mencatat jejak cetak dokumen resmi: %s", e_log)
```

Dan penanganan Watermark di `_build_receipt_context` baris 836–851:
```python
    if raw_status == "VOID":
        doc_status = "VOID"
        watermark = "DOKUMEN DIBATALKAN (VOID)"
        doc_number = inv_row["kode"]
        doc_title = "KWITANSI PRESTASI (VOID)"
    elif is_draft:
        doc_status = "DRAFT"
        watermark = "DRAFT OPNAME — BUKAN BUKTI SAH"
        doc_number = f"{inv_row['kode']} [DRAFT USULAN]"
        doc_title = "USULAN PRESTASI PROYEK (DRAFT OPNAME)"
    else:
        doc_status = "POSTED"
        watermark = None
        doc_number = inv_row["kode"]
        doc_title = "KWITANSI PRESTASI PROYEK"
```

**Temuan Kritis Bedah Kode:**
1. **Side-Effect Mutasi DB pada Endpoint `GET`:**
   Pada baris 2742–2755, jika dokumen kwitansi berstatus `'POSTED'` dan memiliki `journal_kode`, endpoint `GET .../receipt-preview` mengeksekusi `record_document_print(...)`. Operasi pembacaan HTTP GET **mengubah state database** secara diam-diam dengan menyisipkan baris audit log cetak. Meskipun aman untuk dokumen DRAFT dan VOID (dikecualikan oleh `if`), ini melanggar kaidah *Idempotency of GET requests*.
2. **Proteksi Dokumen VOID & DRAFT:**
   Dokumen VOID dan DRAFT tidak diblokir dengan HTTP 409 pada endpoint pratinjau, melainkan dirender dengan **Watermark resmi**:
   - VOID: `"DOKUMEN DIBATALKAN (VOID)"` dan judul `"KWITANSI PRESTASI (VOID)"`.
   - DRAFT: `"DRAFT OPNAME — BUKAN BUKTI SAH"` dan judul `"USULAN PRESTASI PROYEK (DRAFT OPNAME)"`.
   Hal ini selaras dengan prinsip ERP Modern di mana staf berhak melihat dokumen yang dibatalkan tanpa risiko penyalahgunaan fisik.

---

### 3.2. Pratinjau Faktur Komersial & Resolusi Multi-Pajak (`routes/report_pdf_api.py` & `CommercialInvoicePreviewModal.jsx`)
Kutipan verbatim pemecahan pajak faktur di [routes/report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2680-L2706):
```python
    # [OVERRIDE FROZEN FILE — TIKET T-02 & T-10 K-13, 2026-11-19]
    # Gunakan ppn_sen, pb1_sen & pph_sen eksak berbasis tax_rates JOIN tax_jenis dan tampilkan Bruto/Diskon bila ada diskon (F-61).
    lines_bruto_sen = sum(int(l.get("nominal") or 0) for l in lines)
    lines_diskon_sen = sum(int(l.get("nominal_diskon") or 0) for l in lines)
    lines_net_sen = lines_bruto_sen - lines_diskon_sen
    dpp_sen = lines_net_sen if lines else int(inv.get("total_before_tax") or 0)
    ppn_sen, pb1_sen, pph_sen = _resolve_single_invoice_tax_breakdown(
        c, "sales_invoice_line_taxes", kode, dpp_sen, int(inv.get("total_tax") or 0), total_sen
    )
    expected_total_sen = lines_net_sen + ppn_sen + pb1_sen - pph_sen
    if expected_total_sen != total_sen:
        raise HTTPException(
            409,
            f"Total faktur ({total_sen}) tidak sama dengan DPP+pajak baris ({expected_total_sen}).",
        )

    sales_totals = []
    if lines_diskon_sen > 0:
        sales_totals.append({"label": "Total Bruto", "value": lines_bruto_sen, "kind": "money"})
        sales_totals.append({"label": "Diskon", "value": -lines_diskon_sen, "kind": "money"})
    sales_totals.append({"label": "DPP", "value": dpp_sen, "kind": "money"})
    if ppn_sen > 0:
        sales_totals.append({"label": "PPN", "value": ppn_sen, "kind": "money"})
    if pb1_sen > 0:
        sales_totals.append({"label": "PB1", "value": pb1_sen, "kind": "money"})
    if pph_sen > 0:
        sales_totals.append({"label": "Potongan PPh", "value": -pph_sen, "kind": "money"})
    sales_totals.append({"label": "Total Tagihan", "value": total_sen, "kind": "money"})
```

Dan di frontend [frontend-v2/src/components/CommercialInvoicePreviewModal.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CommercialInvoicePreviewModal.jsx#L77-L95):
```javascript
  const lineTaxes = lines.flatMap((l) => l.taxes || []);
  const ppnFromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  const pb1FromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  const pphFromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);

  const totalBruto = Number(inv.total_bruto ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
  const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
  const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
  const ppn = Number(inv.ppn ?? ppnFromLines);
  const pb1 = Number(inv.pb1 ?? pb1FromLines);
  const pph = Number(inv.pph ?? pphFromLines);
  const total = Number(inv.total ?? (subtotal + ppn + pb1 - pph));
```

**Temuan Kritis Bedah Kode:**
- **Blast Radius File 02B Teratasi Sempurna:**
  Meskipun tabel header `sales_invoices.total_tax` memiliki anomali historis pada faktur gabungan PPN+PPh, cetakan PDF backend (`report_pdf_api.py`) maupun modal pratinjau React (`CommercialInvoicePreviewModal.jsx`) **TIDAK PERNAH membaca `sales_invoices.total_tax` mentah-mentah**.
  Keduanya membaca tabel relasi baris `sales_invoice_line_taxes` dan mengelompokkan berdasarkan `jenis` (PPN, PB1, PPh). Hasil cetakan faktur menampilkan DPP, PPN (+), dan Potongan PPh (-) secara terpisah dengan penjumlahan yang seimbang terhadap Total Tagihan.

---

### 3.3. Pratinjau Tanda Terima DP & Kwitansi Kasir (`routes/customer_dp_print_api.py` & `routes/report_pdf_api.py`)
Kutipan verbatim di [routes/customer_dp_print_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_print_api.py#L46-L57):
```python
    # Branch isolation: dokumen milik cabang lain tidak boleh dirender dari node ini
    if int(pmt.get("branch_id") or 0) != get_current_branch_id(c):
        raise HTTPException(404, "Kwitansi uang muka tidak ditemukan")

    status_val = (pmt.get("status") or "POSTED").upper()
    dp_state = (pmt.get("anchor_2") or "").upper()

    if status_val == "VOID":
        raise HTTPException(
            409,
            "Uang muka berstatus VOID; dokumen yang telah dibatalkan tidak dapat dicetak.",
        )
```
Dan untuk kwitansi kasir di [routes/report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2827-L2886):
```python
    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13c] Branch isolation:
    # dokumen milik cabang lain tidak boleh dirender/dicetak dari node ini
    # (kontrak test_official_sales_receipt — 404, bukan 409/200).
    if int(pmt.get("branch_id") or 0) != get_current_branch_id(c):
        raise HTTPException(404, "Penerimaan pembayaran tidak ditemukan")
        
...
    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 13b] Guard fail-closed
    # (kontrak test_official_sales_receipt): hanya penerimaan POSTED dan seimbang
    # dengan alokasi faktur/kwitansi (+ potongan PPh jika ada) yang boleh dicetak resmi.
    status_val = (pmt.get("status") or "POSTED").upper()
    if status_val != "POSTED":
        raise HTTPException(
            409,
            f"Penerimaan berstatus {status_val}; hanya dokumen yang telah diposting yang dapat dicetak resmi.",
        )
```

**Temuan Kritis Bedah Kode:**
- Pada Tanda Terima DP (`customer_dp_print_api.py`), dokumen `VOID` ditolak tegas dengan HTTP 409. Dokumen `DRAFT` atau `WAITING_PAYMENT` bermutasi menjadi "Surat Permintaan Uang Muka" (Proforma DP).
- Pada Kwitansi Kasir Pelunasan (`_sales_payment_receipt_context`), dokumen non-`POSTED` (termasuk `DRAFT` dan `VOID`) ditolak fail-closed dengan HTTP 409.

---

## BAGIAN 4: DAFTAR TEMUAN & ANALISIS RISIKO HILIR LAPORAN, CETAKAN & UI

| No | Klasifikasi | Modul / Lokasi Berkas | Baris | Uraian Masalah & Dampak Operasional |
|---|---|---|---|---|
| 1 | **CACAT / ANOMALI NYATA** | `routes/reports_api.py` (`rep_dp_position`) | 895–898, 911–913 | **Saldo Hantu pada DP Parsial `RESOLVED`:** Query tidak menyaring `anchor_2 <> 'RESOLVED'`. DP yang dialokasikan sebagian lalu sisanya di-forfeit/refund tetap menampilkan sisa saldo liabilitas di laporan, sementara akun GL liabilitas sudah Rp 0. |
| 2 | **CACAT / ANOMALI NYATA** | `routes/reports_api.py` (`rep_dp_position`) | 860–862 | **Ketiadaan Fitur Cut-Off Tanggal (`as_of_date`):** Laporan posisi DP tidak dapat ditarik per tanggal historis lampau; tanggal selalu merujuk ke hari ini (`get_current_date_str()`). |
| 3 | **CACAT / ANOMALI NYATA** | `routes/project_profitability_api.py` | 48–51, 313–324 | **Kebocoran Isolasi Cabang Multi-Tenant:** `get_project_profitability` dan `get_project_profitability_pdf` tidak memfilter `branch_id`. Pengguna Cabang B dapat mengintip dan mencetak laporan Laba Rugi proyek milik Cabang A. |
| 4 | **CACAT / ANOMALI NYATA** | `routes/reports_api.py` | N/A | **Ketiadaan Endpoint & Laporan AR Aging:** Endpoint `/reports/ar-aging` (`get_ar_aging_report`) sama sekali tidak ada di kode aplikasi aktif. |
| 5 | **RISIKO KONDISIONAL** | `routes/contractor_billing_api.py` | 2742–2757 | **Side-Effect Mutasi DB pada HTTP GET Preview:** Endpoint `GET /receipt-preview` untuk kwitansi POSTED mengeksekusi `record_document_print`, melanggar prinsip *idempotency* HTTP GET. |
| 6 | **RISIKO KONDISIONAL** | `routes/project_cash_absorption_api.py` | 769–771, 1057 | **Asimetri Nilai Kas Masuk Proyek (Bruto Alokasi vs Kas Riil):** Kas masuk proyek menghitung `pl.nominal_alokasi` (termasuk potongan PPh non-kas), berbeda dari Laporan Arus Kas yang menghitung kas riil masuk bank. |
| 7 | **RISIKO KONDISIONAL** | `routes/project_cash_absorption_api.py` | 108, 142, 541, 726, dll. | **Ketergantungan Fungsi SQL Non-Portabel (`substr`):** Lebih dari 30 klausa query menggunakan fungsi spesifik SQLite `substr()` alih-alih fungsi standar ANSI `SUBSTRING()`. |
| 8 | **RISIKO KONDISIONAL** | `routes/project_profitability_api.py` | 113, 123, 130 | **Ketergantungan Kode Kategori COA Lama:** Masih menyertakan fallback hardcode kategori string `"4"`, `"5"`, `"6"`, `"7"`, `"8"` di samping taksonomi anchor. |
| 9 | **KONFIRMASI AMAN / SELARAS** | `routes/reports_api.py` (`rep_ar_sum`, `rep_ar`) | 87–103, 752–775 | **Kepatuhan Historical Cut-Off & Anti-Ghost AR:** Kartu Piutang 100% berbasis GL, mengecualikan pelunasan lintas periode masa depan, dan steril dari transaksi POS tunai. |
| 10 | **KONFIRMASI AMAN / SELARAS** | `routes/report_pdf_api.py` & `CommercialInvoicePreviewModal.jsx` | 2685–2706 & 77–95 | **Penyajian Multi-Pajak Faktur Komersial:** Rincian PPN, PB1, dan PPh dipecah akurat dari tabel baris pajak, kebal dari anomali `total_tax` header. |
| 11 | **KONFIRMASI AMAN / SELARAS** | `routes/customer_dp_print_api.py` & `routes/report_pdf_api.py` | 47, 53, 2830, 2881 | **Proteksi Dokumen VOID & Isolasi Cabang Cetakan:** Dokumen dibatalkan diblokir atau diberi watermark resmi, serta akses lintas cabang ditolak fail-closed (404/403). |
| 12 | **KONFIRMASI AMAN / SELARAS** | `routes/arus_kas_api.py` | 219–238 | **Integritas PSAK 2 Direct Cash Flow:** Arus kas masuk murni membaca mutasi debet akun kas/bank, steril dari pemotongan PPh non-kas dan zero-double counting pada amortisasi DP. |

---

## BAGIAN 5: PENILAIAN SIMULASI LOGIKA AKUNTANSI (5 SKENARIO KONKRET)

### SIMULASI 5B-1: Uji Saldo Hantu `/reports/dp-position` pada DP Parsial `RESOLVED` + Rekonsiliasi Bruto vs Pokok GL
#### 1. Skenario & Input Konkret
- Pelanggan PT Konstruksi Mandiri membayar DP Ber-PPN sebesar Rp 11.100.000 (Pokok DPP Rp 10.000.000 + PPN Keluaran 11% Rp 1.100.000) pada 2026-10-10 (`kode = DP-2610-001`).
- Pada 2026-10-25, DP dialokasikan sebesar Rp 4.440.000 (Bruto: Pokok Rp 4.000.000 + PPN Rp 440.000) ke Faktur Komersial `INV-2610-001`.
- Pada 2026-11-15, proyek dibatalkan. Sisa uang muka sebesar Rp 6.660.000 (Pokok Rp 6.000.000 + PPN Rp 660.000) diselesaikan melalui `resolve_down_payment` dengan tindakan `FORFEIT` (diakui sebagai Pendapatan Lain-Lain karena wanprestasi).
- State database:
  - `payment_in_header`: `status = 'POSTED'`, `anchor_1 = 'DP'`, `anchor_2 = 'RESOLVED'`, `nominal_total = 11100000`.
  - `payment_in_lines`: hanya ada 1 baris alokasi aktif (ke `INV-2610-001`) senilai Rp 4.440.000.
  - GL Buku Besar: Jurnal `RSV-DP-2610-001` telah mendebet `akun_uang_muka_customer` Rp 6.000.000, mendebet `akun_ppn_keluaran` Rp 660.000, dan mengkredit `akun_pendapatan_lain` Rp 6.660.000. Saldo berjalan akun liabilitas `akun_uang_muka_customer` di GL bernilai **Rp 0,00**.
- Pengguna membuka laporan `/reports/dp-position`.

#### 2. Ekspektasi PSAK & ERP Modern
- Menurut PSAK 72 (Pendapatan dari Kontrak dengan Pelanggan), liabilitas kontrak atas uang muka yang telah diselesaikan (baik via pengakuan pendapatan forfeitur maupun pengembalian kas refund) telah gugur seluruhnya.
- Laporan subledger uang muka pelanggan wajib menampilkan sisa liabilitas **Rp 0,00** dan rekonsil 100% dengan saldo akun GL `akun_uang_muka_customer`.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. Permintaan masuk ke `rep_dp_position` ([routes/reports_api.py:860-905](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L860-L905)).
2. Query `doc_query` dijalankan:
   ```sql
   WHERE ph.anchor_1 = 'DP'
     AND ph.status <> 'VOID'
     AND ph.branch_id = ?
   ```
   Karena `ph.status` adalah `'POSTED'`, dokumen `DP-2610-001` **lolos kualifikasi query**. Query sama sekali tidak memfilter `anchor_2 <> 'RESOLVED'`.
3. Subquery agregasi baris:
   ```sql
   COALESCE(SUM(
       CASE
           WHEN pl.header_kode IS NOT NULL
            AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
            AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
           THEN pl.nominal_alokasi
           ELSE 0
       END
   ), 0) AS allocated
   ```
   Karena `resolve_down_payment` tidak menambahkan baris pada `payment_in_lines`, nilai `allocated` yang dikembalikan adalah **4440000** (hanya alokasi `INV-2610-001`).
4. Loop baris 911–913:
   ```python
   nom_sen = int(r["nominal_total"] or 0) # 11100000
   alloc_sen = int(r["allocated"] or 0)    # 4440000
   sisa_sen = nom_sen - alloc_sen         # 11100000 - 4440000 = 6660000 (Rp 6.660.000)
   ```
5. Dokumen dimasukkan ke daftar keluaran:
   ```json
   {
     "kode": "DP-2610-001",
     "nominal_total": "111000.00",
     "allocated": "44400.00",
     "sisa": "66600.00",
     "anchor_2": "RESOLVED",
     "flag": ""
   }
   ```
6. Pada frontend [frontend-v2/src/pages/DpPositionReportPage.jsx:126](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DpPositionReportPage.jsx#L126), ringkasan KPI `totalSisa` menjumlahkan seluruh `doc.sisa`. Kartu metrik menampilkan bahwa perusahaan masih memiliki kewajiban uang muka aktif sebesar Rp 6.660.000.

#### 4. Penilaian & Vonis
**VONIS: CACAT / ANOMALI NYATA (CRITICAL SUBLEDGER GHOST BALANCE)**  
Laporan Subledger Posisi DP menampilkan saldo hantu (*ghost balance*) Rp 6.660.000 untuk dokumen yang sejatinya sudah tuntas di-resolve. Angka subledger terdistorsi dan tidak rekonsil dengan Buku Besar GL (selisih Rp 6.660.000).

---

### SIMULASI 5B-2: Uji Time-Shift Cut-Off & Dual-Pillar AR pada Kartu Piutang & AR Aging
#### 1. Skenario & Input Konkret
- Pada tanggal 2026-11-20 diterbitkan 4 dokumen penjualan:
  1. Faktur Komersial `INV-001` senilai Rp 10.000.000.
  2. Kwitansi Termin Proyek `KWT-001` senilai Rp 41.625.000.
  3. Kwitansi Klaim Retensi `KWT-RET-001` senilai Rp 2.800.000.
  4. Penjualan Langsung POS `POS-001` senilai Rp 179.200 (tunai).
- Total piutang usaha yang sah per 2026-11-20 adalah Rp 10.000.000 + Rp 41.625.000 + Rp 2.800.000 = **Rp 54.425.000** (POS tidak menimbulkan piutang).
- Pada tanggal 2026-12-05, pelanggan melunasi penuh `INV-001` (Rp 10.000.000) dan `KWT-001` (Rp 41.625.000) via kasir penerimaan kas `RCPT-001` dan `RCPT-002`. Status kedua dokumen berubah menjadi `'LUNAS'`.
- Akuntan menarik laporan Kartu Piutang (`get_kartu_piutang` / `accounts_receivable_summary`) dan laporan umur piutang (`get_ar_aging_report`) per tanggal cut-off **2026-11-30**.

#### 2. Ekspektasi PSAK & ERP Modern
- Sesuai prinsip *Historical Cut-Off*, laporan piutang per 2026-11-30 wajib menampilkan saldo piutang sebesar **Rp 54.425.000**.
- Pelunasan yang terjadi pada bulan Desember **DILARANG KERAS** mempengaruhi atau memangkas saldo piutang per 30 November.
- Penjualan POS tunai dilarang menyusup ke Kartu Piutang (*Zero Ghost AR*).
- Saldo akhir kartu piutang subledger wajib seimbang 100% dengan akun kontrol GL `akun_piutang` per 2026-11-30.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Pemeriksaan `get_ar_aging_report` (`/reports/ar-aging`):**
   Fungsi dan rute ini **TIDAK DITEMUKAN** di seluruh repositori. Panggilan API ke `/reports/ar-aging` menghasilkan HTTP 404 Not Found.
2. **Pemeriksaan `accounts_receivable_summary` di `gl_engine/reports.py`:**
   - Parameter `start_date="2026-11-01"`, `end_date="2026-11-30"`.
   - Query membaca `journal_lines jl JOIN journal_header jh` dengan filter `jl.coa_kode = control_coa_kode`.
   - `INV-001`, `KWT-001`, dan `KWT-RET-001` saat diposting pada 2026-11-20 telah mendebet akun kontrol piutang dengan menyertakan `jl.customer_kode`. Ketiganya masuk ke `COALESCE(SUM(jl.tagihan), 0)` periode November sebesar Rp 54.425.000.
   - `POS-001` diposting mendebet Kas/Bank dan mengkredit Pendapatan; sama sekali tidak menyentuh `control_coa_kode` piutang. Terbukti steril dari Kartu Piutang.
   - Pelunasan `RCPT-001` dan `RCPT-002` memiliki `jh.tanggal = '2026-12-05'`. Karena klausul `requested.sql` membatasi `jh.tanggal <= '2026-11-30'`, jurnal pelunasan Desember **TIDAK TERBACA** pada mutasi kredit November (`dibayar = 0`).
   - Saldo akhir subledger yang dihitung pada baris 733:
     `ending_sen = opening_sen (0) + billed_sen (54425000) - paid_sen (0) = 54425000`.
   - Rekonsiliasi GL baris 745–760:
     `general_ledger` untuk akun kontrol per 2026-11-30 menghasilkan `control_sen = 54425000`.
     `difference_sen = 54425000 - 54425000 = 0` (`is_reconciled = True`).

#### 4. Penilaian & Vonis
**VONIS: SELARAS DENGAN PSAK PADA KARTU PIUTANG, CACAT PADA KETIADAAN AR AGING**  
Kartu Piutang Ceplok ERP terbukti tangguh dan kebal distorsi *time-shift* karena arsitekturnya murni digerakkan oleh Buku Besar GL point-in-time. Namun ketiadaan laporan AR Aging merupakan cacat kelengkapan fitur ERP.

---

### SIMULASI 5B-3: Uji Blast Radius Laporan Proyek & Arus Kas: Klaim Retensi Tanpa `cost_center` + Pelunasan Ber-PPh
#### 1. Skenario & Input Konkret
- Proyek `PRJ-01` memiliki transaksi:
  1. Penerimaan DP Ber-PPh: Bruto Rp 22.200.000, dipotong PPh 23 Rp 530.000, kas bersih masuk rekening bank Rp 21.670.000.
  2. Kwitansi Termin 1: Bruto prestasi Rp 50.000.000, potongan retensi 5% (Rp 2.500.000), PPN 11% Rp 5.225.000, tagihan bersih Rp 52.725.000.
  3. Kwitansi Klaim Retensi `KWT-RET-01` senilai Rp 2.800.000 diposting via `post_retention_claim`. Terjadi anomali File 03B di mana `cost_center` pada `journal_lines` klaim retensi bernilai `NULL`.
  4. Pelunasan kasir termin oleh klien: Tagihan Rp 52.725.000 dipotong PPh 23 Rp 950.000, uang kas masuk bank Rp 51.775.000.
- Audit output pada `project_profitability_api`, `project_cash_absorption_api`, `executive_project_cash_api`, dan `arus_kas_api`.

#### 2. Ekspektasi PSAK & ERP Modern
- **Laba Rugi Proyek:** Pendapatan proyek harus mencerminkan nilai kontrak yang diselesaikan (Rp 50.000.000). Klaim retensi tidak boleh menambah pendapatan ganda karena hanya mencairkan piutang yang tertahan.
- **Arus Kas Masuk Bank (PSAK 2):** Laporan arus kas wajib mencerminkan arus uang riil masuk bank: DP Rp 21.670.000 dan Termin Rp 51.775.000. Potongan PPh non-tunai tidak boleh diakui sebagai arus kas masuk.
- **Penyerapan Kas Proyek:** Kas masuk proyek harus mencerminkan hak penerimaan proyek secara utuh.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Laba Rugi Proyek (`project_profitability_api.py`):**
   - Query membaca `journal_lines jl WHERE jl.cost_center = 'PRJ-01'` pada akun kategori pendapatan.
   - Pendapatan termin diakui Rp 50.000.000 dari jurnal kwitansi termin awal (di mana `jl.cost_center = 'PRJ-01'`).
   - Jurnal klaim retensi (`post_retention_claim`) hanya menyentuh `Dr Piutang Usaha, Cr Piutang Retensi, Cr PPN`. Tidak menyentuh akun pendapatan. Sehingga hilangnya `cost_center` pada klaim retensi **TIDAK MERUSAK** angka pendapatan Laba Rugi proyek.
2. **Penyerapan Kas Proyek (`project_cash_absorption_api.py`):**
   - Kas masuk termin dihitung di `_calc_projects_termin_in_map` ([baris 767-787](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L767-L787)):
     Query melakukan `LEFT JOIN kwitansi kw ON kw.kode = pl.link_01`. Karena pada tabel `kwitansi` kolom `cost_center` terisi `'PRJ-01'`, maka pelunasan termin dan pelunasan klaim retensi **tetap terpetakan ke PRJ-01**.
   - Nilai kas masuk yang dihitung adalah `pl.nominal_alokasi` (nilai piutang bruto sebelum potongan PPh).
3. **Laporan Arus Kas (`arus_kas_api.py`):**
   - Query membaca `WHERE jl.coa_kode IN ({kas_coas})`.
   - Pada jurnal penerimaan DP: baris debet kas bernilai Rp 21.670.000.
   - Pada jurnal pelunasan termin: baris debet kas bernilai Rp 51.775.000.
   - Baris potongan PPh 23 (debet akun Uang Muka PPh) bukan merupakan COA kas, sehingga tidak dijumlahkan ke arus kas.
   - Total arus kas operasional masuk tercatat tepat Rp 73.445.000 (bersih kas masuk bank). Bebas *double-counting*.

#### 4. Penilaian & Vonis
**VONIS: SELARAS PADA ARUS KAS & PENDAPATAN PROYEK, RISIKO KONDISIONAL PADA SUBLEDGER BUKU BESAR RETENSI**  
Arus kas dan pendapatan proyek terisolasi dengan benar dari anomali klaim retensi. Namun hilangnya `cost_center` pada jurnal klaim retensi tetap meninggalkan cacat residual pada Buku Besar akun Piutang Retensi jika diaudit spesifik per cost center.

---

### SIMULASI 5B-4: Uji Cetakan Faktur Komersial Ber-PPN + PPh & Uji Cetakan Dokumen `VOID` / `DRAFT`
#### 1. Skenario & Input Konkret
- Diterbitkan Faktur Komersial `INV-COMM-001` dengan DPP Rp 10.000.000, PPN 11% Rp 1.100.000, dan potongan PPh 23 2% Rp 200.000. Total tagihan bersih adalah Rp 10.900.000.
- Faktur ini dicetak via pratinjau PDF `preview_commercial_invoice_pdf` dan antarmuka React `CommercialInvoicePreviewModal.jsx`.
- Selanjutnya, diuji upaya pencetakan dokumen dengan status `VOID` dan `DRAFT` pada ke-4 endpoint pratinjau/cetak O2C:
  1. Faktur Komersial (`report_pdf_api.py`).
  2. Kwitansi Kasir Pelunasan (`report_pdf_api.py`).
  3. Kwitansi Termin Kontraktor (`contractor_billing_api.py`).
  4. Tanda Terima DP (`customer_dp_print_api.py`).

#### 2. Ekspektasi PSAK & ERP Modern
- Cetakan faktur komersial harus memisahkan DPP, PPN (+), dan PPh (-), dan tidak boleh menampilkan angka pajak yang membingungkan akibat salah tafsir kolom `total_tax`.
- Dokumen VOID dan DRAFT tidak boleh disalahgunakan sebagai bukti transaksi sah (wajib diblokir 409 atau diberi watermark proteksi legal permanen).

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Cetakan Faktur Komersial Ber-PPN + PPh:**
   - Di `report_pdf_api.py` [baris 2685-2693](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2685-L2706):
     Fungsi `_resolve_single_invoice_tax_breakdown` membaca tabel relasi `sales_invoice_line_taxes`.
     Didapatkan `ppn_sen = 1100000`, `pb1_sen = 0`, `pph_sen = 200000`.
     `expected_total_sen = 10000000 + 1100000 - 200000 = 10900000`. Cocok 100% dengan `inv.total`.
     Kotak total faktur menampilkan: DPP Rp 10.000.000, PPN Rp 1.100.000, Potongan PPh -Rp 200.000, Total Tagihan Rp 10.900.000.
   - Di `CommercialInvoicePreviewModal.jsx` [baris 77-95](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/CommercialInvoicePreviewModal.jsx#L77-L95):
     Array `lineTaxes` difilter berdasarkan `jenis === 'PPN'` (Rp 1.100.000) dan `jenis === 'PPH'` (Rp 200.000). Total kalkulasi layar: `subtotal (10jt) + ppn (1.1jt) - pph (200rb) = 10.900.000`. Tampilan layar dan PDF selaras sempurna.
2. **Uji Dokumen VOID & DRAFT pada 4 Endpoint:**
   - *Faktur Komersial:*
     Pratinjau PDF merender watermark `"DOKUMEN DIBATALKAN (VOID)"` jika void, dan `"DRAFT"` jika draft. Endpoint cetak resmi `POST .../commercial-invoice-print` [baris 2783](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2783) memblokir draft: `raise HTTPException(409, "Faktur masih DRAFT...")`.
   - *Kwitansi Kasir Pelunasan:*
     Endpoint `_sales_payment_receipt_context` [baris 2881-2886](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2881-L2886) menolak dokumen selain `POSTED` dengan `HTTPException(409)`. Dokumen VOID dan DRAFT tidak dapat dicetak sama sekali.
   - *Kwitansi Termin Kontraktor:*
     Dokumen VOID dicetak dengan watermark `"DOKUMEN DIBATALKAN (VOID)"` dan judul `"KWITANSI PRESTASI (VOID)"`. Dokumen DRAFT dicetak dengan watermark `"DRAFT OPNAME — BUKAN BUKTI SAH"`. Jejak cetak resmi hanya dicatat jika status `'POSTED'`.
   - *Tanda Terima DP:*
     Dokumen VOID ditolak dengan `HTTPException(409)`. Dokumen DRAFT bermutasi menjadi "Surat Permintaan Uang Muka" (Proforma DP).

#### 4. Penilaian & Vonis
**VONIS: SELARAS DENGAN STANDAR DOKUMEN CETAK & DUAL OUTPUT PATH**  
Pemecahan pajak pada faktur komersial terbukti akurat dan matematis, serta seluruh dokumen berstatus DRAFT/VOID memiliki proteksi legal yang mencegah manipulasi transaksi.

---

### SIMULASI 5B-5: Uji Isolasi Multi-Cabang, Zero Hardcode COA & Portabilitas ANSI-SQL Lintas Laporan & Cetakan
#### 1. Skenario & Input Konkret
- Perusahaan memiliki Cabang A (`branch_id = 10001`) dan Cabang B (`branch_id = 10002`).
- Pengguna login pada sesi Cabang B, kemudian mencoba mengakses:
  1. Laporan posisi DP Cabang A (`/api/reports/dp-position`).
  2. Kartu Piutang Cabang A (`/api/reports/kartu-piutang`).
  3. Laporan Laba Rugi Proyek Cabang A (`/api/reports/project-profitability/PRJ-A-01`).
  4. Pratinjau Faktur Penjualan Cabang A (`/api/sales/invoices/INV-A-01/commercial-invoice-preview`).
  5. Pratinjau Kwitansi Kasir Cabang A (`/api/sales/payments-in/RCPT-A-01/receipt-preview`).
  6. Pratinjau Kwitansi Termin Cabang A (`/api/sales/contractor-billings/KWT-A-01/receipt-preview`).
  7. Pratinjau Kwitansi DP Cabang A (`/api/sales/down-payments/DP-A-01/receipt-preview`).
- Dilakukan audit kode terhadap keberadaan hardcode kode COA dan fungsi non-portabel SQLite.

#### 2. Ekspektasi PSAK & Kontrak Arsitektur ERP
- **Kontrak Node Identity (§4 ERP Domain Contracts):** Setiap cabang adalah entitas data terisolasi. Upaya mengakses data transaksi cabang lain wajib ditolak dengan HTTP 403 atau 404 (Fail-Closed).
- **Zero Hardcode COA:** Dilarang menggunakan prefix angka string kaku atau regex nama akun.
- **Portabilitas ANSI-SQL:** Menghindari fungsi dialek non-standar yang mengunci sistem ke SQLite.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Uji Penetrasi Akses Cabang B ke Data Cabang A:**
   - `/reports/dp-position`: Aman. Menyaring `WHERE ph.branch_id = ?` (Cabang B hanya melihat DP miliknya).
   - `/reports/kartu-piutang`: Aman. Menyaring `jl.branch_id = ?` (Cabang B hanya melihat piutang miliknya).
   - `/api/sales/invoices/...`: Aman. Menyaring `WHERE si.kode = ? AND si.branch_id = ?` (HTTP 404).
   - `/api/sales/payments-in/...`: Aman. Validasi `int(pmt.branch_id) != current_branch` (HTTP 404).
   - `/api/sales/contractor-billings/...`: Aman. Validasi `int(inv.branch_id) != branch_id` (HTTP 404).
   - `/api/sales/down-payments/...`: Aman. Validasi `int(pmt.branch_id) != current_branch` (HTTP 404).
   - **`/api/reports/project-profitability/PRJ-A-01`:** **JEBOL / BOCOR!**
     Pada [routes/project_profitability_api.py:42-51](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L42-L51), query `SELECT cc.* FROM cost_centers cc WHERE cc.kode = ?` sama sekali tidak memeriksa `branch_id`. Pengguna Cabang B dapat menarik seluruh rincian Laba Rugi proyek Cabang A tanpa rintangan.
2. **Audit Hardcode COA:**
   Sebagian besar modul telah bermigrasi ke `anchor_1`, `anchor_2`, dan `get_setting(...)`. Namun pada `project_profitability_api.py` [baris 113-130](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L113-L130) dan `project_cash_absorption_api.py` [baris 1089](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L1089), masih ditemukan pemeriksaan kode kategori string hardcode: `cat_code in ("4", "7", "REV.O", "REV.N")`, `cat_k in ("5", "HPP", "HPP.O")`, dan `cat_k in ("6", "8", "EXP.O", "EXP.N")`.
3. **Audit Portabilitas ANSI-SQL:**
   Ditemukan penggunaan fungsi SQLite `substr(tanggal, 1, 10)` sebanyak lebih dari 30 kemunculan pada `routes/project_cash_absorption_api.py` yang tidak kompatibel langsung dengan dialek ANSI-SQL standar (`SUBSTRING`).

#### 4. Penilaian & Vonis
**VONIS: CACAT NYATA PADA ISOLASI LAPORAN PROYEK, RISIKO KONDISIONAL PADA HARDCODE KATEGORI & SQL**  
Endpoint Laporan Kinerja Proyek terbukti bocor lintas cabang. Seluruh cetakan dokumen resmi aman dan terisolasi ketat.

---

## BAGIAN 6: BUKTI INTEGRITAS AKHIR (SHA256 DB PRODUCTION SESUDAH & STATUS GIT)

Audit ini diselesaikan tanpa melakukan penulisan kode perbaikan apa pun, tanpa memodifikasi database produksi, dan seluruh skrip analisis sementara telah dibersihkan secara tuntas.

### Output Terminal Mentah Verbatim SHA256 Sesudah:
```powershell
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
*Bukti Paritas DB: Hash SESUDAH identik 100% dengan hash SEBELUM (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`). 0 byte bermutasi.*

### Output Terminal Mentah Verbatim `git status --short`:
```shell
?? audit_reports/blind_o2c_radius/05B_audit_hilir_laporan_cetakan_ui.md
```
*Status Workspace: Bersih total. Satu-satunya file baru di workspace adalah dokumen laporan audit 05B ini.*

---
*Laporan Audit Selesai Disusun — Agen Berhenti Sesuai Protokol Strict Read-Only.*
