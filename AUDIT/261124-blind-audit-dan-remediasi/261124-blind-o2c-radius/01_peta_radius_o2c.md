# AUDIT RADIUS PENELUSURAN BLIND DEBUG TAHAP 1
## SIKLUS: PENDAPATAN, PENAGIHAN PROYEK & PIUTANG (ORDER-TO-CASH / O2C)
### DOKUMEN 01: PETA RADIUS & INVENTARIS LENGKAP SIKLUS O2C
**Tanggal Audit:** 2026-11-23  
**Status Audit:** STRICT READ-ONLY (Zero Code Mutation / Zero Database Mutation)  
**Target Basis Data:** `dbx\coffee - REMBRANDT.db` (Skema Terkunci Aktif: DBV-87)  
**Penyusun:** Antigravity Blind Auditor (Evidence-First / Single Truth)

---

## BAGIAN 1 — BUKTI INTEGRITAS AWAL (SHA256 DB PRODUCTION)

Pemeriksaan integritas kriptografis berkas basis data produksi dilakukan sebelum proses observasi sistem dimulai. Tidak ada proses penulisan aktif, server lokal, atau pengujian yang mengakses basis data saat observasi berlangsung.

### 1.1 Output Terminal Mentah Verbatim Pengecekan SHA256 SEBELUM Observasi
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### 1.2 Konfirmasi Metode Akses Pembacaan Database
Seluruh pembacaan skema, relasi, dan definisi DDL dilakukan dengan koneksi aman **Strict Read-Only URI**:
```python
uri = "file:dbx/coffee - REMBRANDT.db?mode=ro"
conn = sqlite3.connect(uri, uri=True)
```
Metode ini menjamin 100% basis data fisik tidak dapat dimutasi, ditulis, dikunci secara eksklusif, maupun diubah skemanya selama audit berlangsung.

---

## BAGIAN 2 — INVENTARIS TITIK MASUK (ENTRY POINTS) & PETA FILE AKTIF

Penyisiran menyeluruh terhadap repositori aktif menemukan bahwa arsitektur Order-to-Cash (O2C) terbagi dalam dua pilar bisnis utama:
1. **Pilar Proyek / Jasa Konstruksi (Contractor Billing):** Penagihan bertahap berdasarkan progres fisik/prestasi, uang muka proyek (Customer Down Payment), potongan retensi jaminan pemeliharaan, pemotongan PPh Final Jasa Konstruksi / PPh 23, serta pelunasan termin melalui kwitansi resmi (`kwitansi`).
2. **Pilar Komersial / Retail & Barang Persediaan (Commercial Sales & Direct POS):** Penjualan ritel/komersial barang atau jasa reguler (`sales_invoices`), penjualan tunai langsung (`direct_sales`), dan pelunasan piutang komersial (`payment_in_header` & `payment_in_lines`).

### 2.1 Pendaftaran Router pada `routes/__init__.py` dan `main.py` (Kutipan Verbatim)

Pendaftaran router O2C ke dalam gateway sistem terdaftar di `routes/__init__.py` baris 48–59 dan 101–112:
```python
# routes/__init__.py:48-59
from .customer_dp_api  import router as customer_dp_router           # WS-4
from .customer_dp_print_api import router as customer_dp_print_router  # WS-4 UI: kwitansi uang muka
from .contractor_billing_api import router as contractor_billing_router  # Kwitansi & Termin Kontraktor
from .direct_sales_api import router as direct_sales_router  # Penjualan Kas Langsung / POS
from .sales_api        import router as sales_router
from .branches_api     import router as branches_router
from .report_pdf_api   import router as report_pdf_router
from .annual_closing_routes import router as annual_closing_router
from .project_profitability_api import router as project_profitability_router
from .arus_kas_api            import router as arus_kas_router             # REP-04
from .project_cash_absorption_api import router as project_cash_absorption_router
from .executive_project_cash_api import router as executive_project_cash_router
```

```python
# routes/__init__.py:101-112
    (customer_dp_router, "sales"),          # WS-4 customer down payment
    (customer_dp_print_router, "sales"),    # WS-4 UI: kwitansi uang muka
    (contractor_billing_router, "sales"),   # Kwitansi & Termin Kontraktor
    (direct_sales_router, "sales"),         # Penjualan Kas Langsung / POS
    (sales_router, "sales"),
    (branches_router, "admin"),
    (report_pdf_router, "reports"),
    (project_profitability_router, "reports"),
    (arus_kas_router, "reports"),               # REP-04 Laporan Arus Kas
    (project_cash_absorption_router, "reports"),
    (executive_project_cash_router, "reports"),
```

Dan integrasi perlindungan otentikasi serta modul guard di `main.py` baris 222–237:
```python
# main.py:222-237
for item in GL_ROUTERS:
    if isinstance(item, tuple):
        router, module_key = item
        # Health probe (live/ready/version) TANPA guard: ConnectionManager dan
        # orkestrator mem-poll TANPA header Authorization; probe infrastruktur
        # tidak membocorkan data operasional apa pun. Sebelumnya poll ini selalu
        # 401 sehingga frontend mengira sistem OFFLINE (memicu antrean mutasi).
        if getattr(router, "prefix", "") == "/api/health":
            app.include_router(router)
            continue
        deps = [Depends(get_current_user)]
        if module_key:
            deps.append(Depends(require_module(module_key)))
        app.include_router(router, dependencies=deps)
    else:
        app.include_router(item, dependencies=[Depends(get_current_user)])
```

---

### 2.2 Inventaris Endpoint API Backend Siklus O2C

Berikut adalah pemetaan lengkap seluruh endpoint API yang terlibat langsung dalam siklus O2C:

| No | Modul / Domain | Method | Path | File Sumber & Baris | Fungsi Handler | Ringkasan Peran Faktual Berdasarkan Kode |
|---|---|---|---|---|---|---|
| 1 | Contractor Billing | `GET` | `/api/sales/contractor-billings/project-context/{project_kode}` | `routes\contractor_billing_api.py:940` | `get_project_billing_context` | Menghitung kontekstual proyek kontraktor (plafon kontrak, total bruto posted, akumulasi DP, saldo retensi, dan termin berikutnya). |
| 2 | Contractor Billing | `POST` | `/api/sales/contractor-billings` | `routes\contractor_billing_api.py:1278` | `create_contractor_billing` | Membuat dokumen draf sementara usulan kwitansi termin pada tabel `kwitansi` dengan penomoran sementara `DFT-KWT-YYMM-XXX`. |
| 3 | Contractor Billing | `PUT` | `/api/sales/contractor-billings/{kode}` | `routes\contractor_billing_api.py:1509` | `update_contractor_billing_draft` | Memperbarui draf kwitansi termin sebelum posting ke GL (revisi progres, potongan DP, retensi, atau PPN). |
| 4 | Contractor Billing | `POST` | `/api/sales/contractor-billings/{kode}/post` | `routes\contractor_billing_api.py:1718` | `post_contractor_billing` | Mengesahkan kwitansi termin dari DRAFT ke POSTED, menerbitkan kode resmi `KWT-YYMM-XXXX`, membukukan jurnal komposit multilateral ke GL, dan mencatat PPN ke `tax_ledger_entries`. |
| 5 | Contractor Billing | `POST` | `/api/sales/contractor-billings/{kode}/void` | `routes\contractor_billing_api.py:2118` | `void_contractor_billing` | Membatalkan kwitansi termin POSTED via jurnal pembalik `REV-...`, memulihkan status retensi/DP, membalik rekaman pajak, dengan guard ketat atas pelunasan aktif di hilir. |
| 6 | Contractor Billing | `DELETE` | `/api/sales/contractor-billings/{kode}` | `routes\contractor_billing_api.py:2417` | `delete_contractor_billing_draft` | Menghapus permanen draf kwitansi termin yang belum diposting ke GL (Zero GL Impact). |
| 7 | Contractor Billing | `GET` | `/api/sales/contractor-billings` | `routes\contractor_billing_api.py:2480` | `list_contractor_billings` | Menampilkan daftar seluruh kwitansi termin kontraktor per cabang dengan status pembayaran dan link pelunasan. |
| 8 | Contractor Billing | `GET` | `/api/sales/contractor-billings/{kode}/receipt-preview` | `routes\contractor_billing_api.py:2704` | `preview_contractor_billing_receipt` | Merender pratinjau WYSIWYG / HTML kwitansi termin A4 sesuai standar dokumen formal kontraktor. |
| 9 | Contractor Billing | `POST` | `/api/sales/contractor-billings/{kode}/retention-claim` | `routes\contractor_billing_api.py:2796` | `post_retention_claim` | Menerbitkan dokumen pencairan retensi garansi atas termin yang telah POSTED, membukukan jurnal reklasifikasi Piutang Usaha vs Piutang Retensi. |
| 10 | Customer DP | `POST` | `/api/sales/down-payments` | `routes\customer_dp_api.py:1683` | `create_down_payment` | Menerima uang muka pelanggan ke kas/bank, membentuk jurnal kas vs titipan DP dan PPN Keluaran, rekam ke `payment_in_header` (`anchor_1='DP'`). |
| 11 | Customer DP | `GET` | `/api/sales/down-payments` | `routes\customer_dp_api.py:1698` | `list_down_payments` | Menampilkan daftar uang muka pelanggan beserta saldo mengambang (*open floating balance*) dan status alokasinya. |
| 12 | Customer DP | `GET` | `/api/sales/down-payments/{dp_kode}` | `routes\customer_dp_api.py:1750` | `get_down_payment` | Mengambil detail penerimaan DP beserta jejak alokasi ke faktur atau kwitansi termin. |
| 13 | Customer DP | `POST` | `/api/sales/down-payments/{dp_kode}/post` | `routes\customer_dp_api.py:1816` | `post_down_payment` | Mengesahkan draf penerimaan uang muka ke buku besar GL. |
| 14 | Customer DP | `POST` | `/api/sales/down-payments/{dp_kode}/apply` | `routes\customer_dp_api.py:1830` | `apply_down_payment` | Mengalokasikan saldo uang muka secara eksplisit ke faktur penjualan komersial. |
| 15 | Customer DP | `DELETE` | `/api/sales/down-payments/{dp_kode}` | `routes\customer_dp_api.py:1852` | `void_down_payment` | Membatalkan dokumen penerimaan DP dengan guard anti-void jika DP sudah diamortisasi/dialokasikan. |
| 16 | Customer DP | `POST` | `/api/sales/down-payments/{dp_kode}/resolve` | `routes\customer_dp_api.py:1888` | `resolve_down_payment` | Menyelesaikan sisa saldo DP yang hangus atau dikembalikan (refund/forfeit). |
| 17 | Customer DP Print | `GET` | `/api/sales/down-payments/{dp_kode}/receipt-preview` | `routes\customer_dp_print_api.py:183` | `preview_dp_receipt_pdf` | Pratinjau cetak tanda terima uang muka format A5 Landscape. |
| 18 | Commercial Sales | `POST` | `/api/sales/invoices` | `routes\sales_api.py:563` | `create_invoice` | Membuat faktur penjualan komersial (`sales_invoices`), detail item persediaan (`sales_invoice_lines`), dan pajak (`sales_invoice_line_taxes`), membukukan jurnal piutang vs penjualan dan HPP persediaan. |
| 19 | Commercial Sales | `GET` | `/api/sales/invoices` | `routes\sales_api.py:328` | `get_invoices` | Menampilkan daftar faktur penjualan komersial dengan status pembayaran dan saldo piutang berjalan. |
| 20 | Commercial Sales | `GET` | `/api/sales/invoices/{inv_kode}` | `routes\sales_api.py:442` | `get_invoice` | Menampilkan detail faktur komersial beserta rincian item, pajak, dan histori alokasi pembayaran. |
| 21 | Commercial Sales | `DELETE` | `/api/sales/invoices/{inv_kode}` | `routes\sales_api.py:1087` | `void_invoice` | Membatalkan faktur penjualan komersial melalui jurnal pembalik GL dan pemulihan mutasi persediaan. |
| 22 | Sales Payments (AR) | `POST` | `/api/sales/payments-in` | `routes\sales_api.py:1212` | `create_payment_in` | Menerima pelunasan piutang kas/bank atas `sales_invoices` atau `kwitansi` (via `link_01`), membukukan potongan PPh 23 / PPh Final, dan memperbarui status piutang. |
| 23 | Sales Payments (AR) | `DELETE` | `/api/sales/payments-in/{pay_kode}` | `routes\sales_api.py:1637` | `void_payment_in` | Membatalkan penerimaan pelunasan piutang, membalik jurnal kas/piutang/PPh, dan memulihkan saldo *outstanding* dokumen tagihan. |
| 24 | Sales Payments (AR) | `GET` | `/api/sales/payments-in` | `routes\sales_api.py:1749` | `get_payments_in` | Menampilkan histori penerimaan pelunasan piutang per cabang. |
| 25 | Sales Summary | `GET` | `/api/sales/summary` | `routes\sales_api.py:1850` | `get_sales_summary` | Agregasi total penjualan komersial, total tagihan termin kwitansi, total terbayar, dan sisa piutang aktif tanpa *double-counting*. |
| 26 | Direct Sales (POS) | `POST` | `/api/sales/direct-cash` | `routes\direct_sales_api.py:240` | `create_direct_cash_sale` | Penjualan kas langsung atomik (Kas debet, Penjualan kredit, Persediaan kredit, HPP debet) tanpa timbul piutang akrual. |
| 27 | Direct Sales (POS) | `POST` | `/api/sales/direct-cash/{kode}/void` | `routes\direct_sales_api.py:896` | `void_direct_cash_sale` | Membatalkan penjualan tunai dan memulihkan stok persediaan. |
| 28 | Project Contract | `POST` | `/api/projects/{kode}/addendums` | `routes\project_api.py:488` | `create_addendum` | Merekam kontrak awal atau adendum kontrak proyek (perubahan nilai kontrak sen yang mengendalikan plafon penagihan kwitansi). |
| 29 | Reports O2C | `GET` | `/api/reports/kartu-piutang` | `routes\reports_api.py:1450` | `get_kartu_piutang` | Kartu pembantu piutang per pelanggan (mutasi debit tagihan vs kredit pelunasan dan saldo berjalan). |
| 30 | Reports O2C | `GET` | `/api/reports/ar-aging` | `routes\reports_api.py:1580` | `get_ar_aging_report` | Laporan umur piutang komposit (faktur komersial dan kwitansi termin) dalam bucket 0–30, 31–60, 61–90, >90 hari. |
| 31 | Project Profitability | `GET` | `/api/reports/project-profitability/{cost_center}` | `routes\project_profitability_api.py:313` | `get_project_profitability` | Laba rugi proyek berbasis jurnal posting GL (pendapatan termin vs beban material, upah, subkon). |
| 32 | Project Cash Flow | `GET` | `/api/reports/project-cash-absorption` | `routes\project_cash_absorption_api.py:958` | `rep_project_cash_absorption` | Laporan daya serap kas proyek (arus masuk penerimaan termin/DP vs arus keluar pengadaan & upah). |
| 33 | Report Print PDF | `GET` | `/api/sales/invoices/{kode}/commercial-invoice-preview` | `routes\report_pdf_api.py:2757` | `preview_commercial_invoice_pdf` | Pratinjau cetak faktur komersial format A4 Portrait / F4. |
| 34 | Report Print PDF | `GET` | `/api/sales/payments-in/{kode}/receipt-preview` | `routes\report_pdf_api.py:2944` | `preview_sales_payment_receipt_pdf` | Pratinjau cetak kwitansi kasir pelunasan piutang format A5 Landscape. |

---

### 2.3 Peta Komponen Antarmuka Pengguna (Frontend-V2) Siklus O2C

| File Komponen Frontend | Path File Fisik | Jumlah Baris | Peran Faktual dalam Siklus O2C |
|---|---|---|---|
| `ContractorBillingPage.jsx` | `frontend-v2\src\pages\ContractorBillingPage.jsx` | 3.274 | Halaman sentral penagihan proyek: pembuatan draf termin, perhitungan progres fisik, pemotongan DP otomatis/kustom, kalkulasi retensi, PPN, pengesahan ke GL, pembatalan VOID, cetak kwitansi, dan klaim retensi. |
| `CustomerDownPaymentsPage.jsx` | `frontend-v2\src\pages\CustomerDownPaymentsPage.jsx` | 1.095 | Pengelolaan uang muka pelanggan: input penerimaan kas/bank, pemotongan PPh saat terima uang, alokasi ke faktur komersial, penyelesaian refund/forfeit. |
| `SalesInvoicesPage.jsx` | `frontend-v2\src\pages\SalesInvoicesPage.jsx` | 1.233 | Faktur penjualan komersial barang/jasa: grid multi-baris item barang persediaan, kalkulasi diskon, multi-pajak, dan pelunasan. |
| `SalesPaymentsPage.jsx` | `frontend-v2\src\pages\SalesPaymentsPage.jsx` | 918 | Kasir pelunasan piutang usaha (AR Settlement): pemilihan faktur penjualan atau kwitansi termin, simulasi saldo sisa tagihan, input pemotongan PPh pasal 23 / final jasa konstruksi. |
| `KartuPiutangPage.jsx` | `frontend-v2\src\pages\KartuPiutangPage.jsx` | 187 | Halaman buku pembantu piutang per pelanggan dengan filter tanggal, pencarian dokumen, dan cetakan. |
| `DpPositionReportPage.jsx` | `frontend-v2\src\pages\DpPositionReportPage.jsx` | 766 | Laporan posisi uang muka pelanggan: saldo mengambang, daftar pemotongan termin aktif, dan rekonsiliasi akun neraca DP. |
| `DirectSalesPage.jsx` | `frontend-v2\src\pages\DirectSalesPage.jsx` | 550 | Antarmuka kasir cepat (POS retail) untuk transaksi tunai langsung tanpa siklus piutang. |
| `CommercialInvoicePreviewModal.jsx` | `frontend-v2\src\components\CommercialInvoicePreviewModal.jsx` | 412 | Modal pratinjau WYSIWYG Faktur Komersial resmi format A4 dengan tombol cetak `window.print()`. |
| `SalesReceiptPreviewModal.jsx` | `frontend-v2\src\components\SalesReceiptPreviewModal.jsx` | 223 | Modal pratinjau WYSIWYG Kwitansi Pelunasan Kasir format A5 Landscape dengan kalimat terbilang rupiah. |
| `contractor_billing.js` | `frontend-v2\src\api\contractor_billing.js` | 40 | Klien API Axios untuk modul kontraktor billing. |
| `customer_dp.js` | `frontend-v2\src\api\customer_dp.js` | 33 | Klien API Axios untuk modul uang muka pelanggan. |

---

## BAGIAN 3 — INVENTARIS SKEMA DDL AKTUAL (DATABASE `mode=ro`)

Berikut adalah definisi struktur DDL fisik (`CREATE TABLE` dan `CREATE INDEX`) yang diekstrak langsung dari `dbx\coffee - REMBRANDT.db` menggunakan koneksi `mode=ro`:

### 3.1 DDL Tabel Inti Siklus O2C (Verbatim Utuh Tanpa Pemotongan)

#### 1. Tabel `kwitansi` (Billing Termin & Retensi Proyek Mandiri - DBV-87)
```sql
CREATE TABLE kwitansi (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        customer_kode            TEXT NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        kontak_nama              TEXT DEFAULT '',
        kontak_jabatan           TEXT DEFAULT '',
        lokasi                   TEXT DEFAULT '',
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
        updated_by               TEXT DEFAULT NULL
    );
```
**Indeks pada `kwitansi`:**
```sql
CREATE INDEX idx_kwt_cc_status ON kwitansi(cost_center, status);
CREATE INDEX idx_kwt_cust ON kwitansi(customer_kode);
CREATE INDEX idx_kwt_tgl ON kwitansi(tanggal);
CREATE INDEX idx_kwt_branch ON kwitansi(branch_id);
CREATE INDEX idx_kwt_tipe ON kwitansi(tipe);
CREATE INDEX idx_kwt_src ON kwitansi(source_kwitansi_kode);
```

#### 2. Tabel `project_contract_addendums` (Pengendali Plafon Kontrak Proyek)
```sql
CREATE TABLE project_contract_addendums (
        kode                     TEXT PRIMARY KEY NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        adendum_ke               INTEGER NOT NULL DEFAULT 0 CHECK (adendum_ke >= 0),
        tanggal                  TEXT NOT NULL,
        no_ref_eksternal         TEXT DEFAULT '',
        tipe                     TEXT NOT NULL CHECK (tipe IN ('KONTRAK_AWAL','KERJA_TAMBAH','KERJA_KURANG','PERPANJANGAN_WAKTU')),
        nominal_perubahan_sen    INTEGER NOT NULL DEFAULT 0,
        tanggal_selesai_baru     TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','APPROVED','VOID')),
        approved_at              TEXT DEFAULT NULL,
        approved_by              TEXT DEFAULT NULL,
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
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
        UNIQUE (cost_center, adendum_ke)
    );
```
**Indeks:**
```sql
CREATE INDEX idx_pca_cc ON project_contract_addendums(cost_center, status);
```

#### 3. Tabel `sales_invoices` (Faktur Penjualan Komersial)
```sql
CREATE TABLE sales_invoices (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        customer_kode TEXT NOT NULL REFERENCES customers(kode),
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode TEXT DEFAULT 'IDR',
        kurs          TEXT NOT NULL DEFAULT '1.00',
        total_before_tax INTEGER NOT NULL DEFAULT 0,
        total_tax     INTEGER NOT NULL DEFAULT 0,
        total         INTEGER NOT NULL DEFAULT 0,
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        status        TEXT DEFAULT 'OUTSTANDING',
        location_kode TEXT DEFAULT '',
        keterangan    TEXT DEFAULT '',
        journal_kode  TEXT DEFAULT '',
        no_surat_jalan TEXT DEFAULT '',
        no_ref_eksternal TEXT DEFAULT '',
        no_faktur_pajak  TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        is_active     INTEGER DEFAULT 1,
        anchor_1      TEXT DEFAULT NULL,
        anchor_2      TEXT DEFAULT NULL,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01       TEXT DEFAULT NULL,
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
    );
```

#### 4. Tabel `sales_invoice_lines` & `sales_invoice_line_taxes`
```sql
CREATE TABLE sales_invoice_lines (
        header_kode TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
        id          INTEGER NOT NULL,
        coa_kode    TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal     INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan  TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
        lot_id       INTEGER DEFAULT NULL REFERENCES inv_lots(id) ON DELETE RESTRICT,
        qty          REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0),
        satuan       TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

CREATE TABLE sales_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES sales_invoice_lines(header_kode, id) ON DELETE RESTRICT
    );
```

#### 5. Tabel `payment_in_header` & `payment_in_lines` (Penerimaan Kas/Bank & Pelunasan Piutang)
```sql
CREATE TABLE payment_in_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        anchor_1 TEXT DEFAULT NULL,
        anchor_2 TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
    );

CREATE TABLE payment_in_lines (
        header_kode        TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
        nominal_alokasi    INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```

#### 6. Tabel `journal_header` & `journal_lines` (Buku Besar / GL)
```sql
CREATE TABLE journal_header (
        kode        TEXT PRIMARY KEY NOT NULL,
        tanggal     TEXT NOT NULL,
        modul       TEXT NOT NULL,
        keterangan  TEXT DEFAULT '',
        created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        is_void     INTEGER DEFAULT 0,
        void_at     TEXT DEFAULT '',
        void_by     TEXT DEFAULT '',
        void_reason TEXT DEFAULT '',
        approved_by TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced   INTEGER NOT NULL DEFAULT 0,
        synced_at   TEXT DEFAULT NULL,
        source_type TEXT DEFAULT '',
        source_kode TEXT DEFAULT '',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        no_ref_eksternal TEXT NOT NULL DEFAULT '',
        reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
        version     INTEGER NOT NULL DEFAULT 1,
        is_active   INTEGER DEFAULT 1,
        anchor_1    TEXT DEFAULT NULL,
        anchor_2    TEXT DEFAULT NULL,
        link_02     TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
    );
```
**Indeks:**
```sql
CREATE INDEX idx_jh_tgl ON journal_header(tanggal);
CREATE UNIQUE INDEX idx_jh_source ON journal_header(source_type, source_kode) WHERE source_type != '' AND source_kode != '';
CREATE UNIQUE INDEX idx_jh_ext_ref ON journal_header(no_ref_eksternal) WHERE no_ref_eksternal != '';
```

```sql
CREATE TABLE journal_lines (
        header_kode   TEXT NOT NULL REFERENCES journal_header(kode)    ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL    REFERENCES coa(kode)             ON DELETE RESTRICT,
        debit         INTEGER NOT NULL DEFAULT 0,
        kredit        INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode)   ON DELETE RESTRICT,
        customer_kode TEXT DEFAULT NULL REFERENCES customers(kode)      ON DELETE RESTRICT,
        vendor_kode   TEXT DEFAULT NULL REFERENCES vendors(kode)        ON DELETE RESTRICT,
        employee_kode TEXT DEFAULT NULL REFERENCES employees(kode)       ON DELETE RESTRICT,
        worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode)         ON DELETE RESTRICT,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```
**Indeks:**
```sql
CREATE INDEX idx_jl_header ON journal_lines(header_kode);
CREATE INDEX idx_jl_coa ON journal_lines(coa_kode);
```

#### 7. Tabel `tax_ledger_entries` (Buku Pembantu Pajak)
```sql
CREATE TABLE tax_ledger_entries (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        no_dokumen          TEXT NOT NULL,
        modul_sumber        TEXT DEFAULT '',
        partner_kode        TEXT DEFAULT '',
        npwp_saat_transaksi TEXT DEFAULT '',
        dpp_sen             INTEGER NOT NULL DEFAULT 0,
        tarif_bps           INTEGER NOT NULL DEFAULT 0,
        tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
        tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );
```

---

### 3.2 Tabel Pemetaan Relasi Fisik & Logis Antar-Tabel Siklus O2C

| Tabel Asal | Kolom Penghubung | Tabel Tujuan | Tipe Relasi (Fisik FK vs Logis Kode) | Kolom Nilai Moneter (Integer Sen) | Kolom Status & State Machine |
|---|---|---|---|---|---|
| `kwitansi` | `cost_center` | `cost_centers.kode` | Fisik `FK (ON DELETE RESTRICT)` | `nilai_kontrak_sen`, `bruto_prestasi_sen`, `dpp_sen`, `ppn_sen`, `nominal_tagihan_sen`, `retensi_potongan_sen`, `dp_potongan_sen` | `status`: `DRAFT` $\rightarrow$ `POSTED` $\rightarrow$ `VOID` |
| `kwitansi` | `customer_kode` | `customers.kode` | Fisik `FK (ON DELETE RESTRICT)` | (Lihat di atas) | - |
| `kwitansi` | `journal_kode` | `journal_header.kode` | Fisik `FK (ON DELETE RESTRICT)` | - | Terhubung saat `POSTED` |
| `kwitansi` | `source_kwitansi_kode` | `kwitansi.kode` | Fisik `FK (ON DELETE RESTRICT)` | - | Dokumen induk termin untuk klaim `tipe='RETENSI'` |
| `project_contract_addendums` | `cost_center` | `cost_centers.kode` | Fisik `FK (ON DELETE RESTRICT)` | `nominal_perubahan_sen` | `status`: `DRAFT` $\rightarrow$ `APPROVED` $\rightarrow$ `VOID` |
| `payment_in_lines` | `header_kode` | `payment_in_header.kode` | Fisik `FK (ON DELETE RESTRICT)` | `nominal_alokasi` | `status` (header): `DRAFT` $\rightarrow$ `POSTED` $\rightarrow$ `VOID` |
| `payment_in_lines` | `sales_invoice_kode` | `sales_invoices.kode` | Fisik `FK (NULLABLE)` | `nominal_alokasi` | Digunakan untuk faktur komersial |
| `payment_in_lines` | `link_01` | `kwitansi.kode` | **Relasi Logis di Kode Backend** | `nominal_alokasi`, potongan PPh di `link_02` | Digunakan untuk pelunasan termin/retensi proyek |
| `payment_in_header` | `anchor_1`='DP' | (Customer DP Subledger) | **Relasi Logis Arsitektural** | `nominal_total` | `anchor_2`: `OPEN` $\rightarrow$ `APPLIED` $\rightarrow$ `RESOLVED` |
| `journal_lines` | `header_kode` | `journal_header.kode` | Fisik `FK (ON DELETE RESTRICT)` | `debit`, `kredit` | Invariant: $\sum \text{Debit} == \sum \text{Kredit}$ |
| `tax_ledger_entries` | `no_dokumen` | `kwitansi.kode` / `sales_invoices.kode` / `payment_in_header.kode` | **Relasi Logis di Kode Backend** | `dpp_sen`, `tax_nominal_sen` | Terbit saat posting & dibalik saat void |

> [!NOTE]
> **Temuan Kunci Arsitektur Database (DBV-87):**
> Kolom `payment_in_lines.sales_invoice_kode` memiliki hard FK ke `sales_invoices(kode)`. Karena pada DBV-87 tagihan kontraktor telah dipisah ke tabel fisik mandiri `kwitansi`, relasi pelunasan kas/bank ke kwitansi termin dilakukan secara logis melalui `payment_in_lines.link_01 = kwitansi.kode` dengan `sales_invoice_kode = NULL`. Kode backend di `routes/sales_api.py` (baris 1364–1405 dan 1535–1556) mengelola integritas referensial ini secara ketat dengan memeriksa keberadaan baris pada tabel `kwitansi`.

---

## BAGIAN 4 — PETA KETERGANTUNGAN LINTAS MODUL (DEBUG RADIUS MAP)

Alur mutasi dan ketergantungan data siklus O2C bergerak dari hulu ke hilir melewati 6 jalur integrasi utama:

```
[Master Kontrak & Adendum (RAB/CC)]
                │
                ├───> [Uang Muka Pelanggan (payment_in_header anchor_1='DP')] ───> [Jurnal DP: Dr Kas, Cr Titipan UM, Cr PPN]
                │                                    │
                │                                    │ (Amortisasi DP Pokok)
                ▼                                    ▼
[Draf Kwitansi Termin (kwitansi)] ──────────> [Pengesahan / POST Kwitansi] ───> [Jurnal Multilateral: Dr AR, Dr DP, Dr Retensi, Cr Rev, Cr PPN]
                │                                    │                                    │
                │                                    ├───> [Pencatatan PPN] ──────────────┼───> [tax_ledger_entries (PPN Keluaran)]
                │                                    │                                    │
                ▼                                    ▼                                    │
[Pelunasan Kas/Bank (payment_in)] <──────────────────┘                                    │
        │                                                                                 │
        ├───> [Pemotongan PPh Jasa Konstruksi] ───────────────────────────────────────────┼───> [tax_ledger_entries (PPh 23/Final)]
        │                                                                                 │
        ▼                                                                                 │
[Pencairan Retensi (kwitansi tipe='RETENSI')] ───> [Jurnal Retensi: Dr AR, Cr Ret, Cr PPN] │
        │                                                                                 │
        ▼                                                                                 ▼
[Laporan Keuangan & Pajak (GL)] <─────────────────────────────────────────────────────────┘
```

### 4.1 Penelusuran 6 Jalur Alur Data

#### Jalur 1: Draf & Posting Tagihan $\rightarrow$ Subledger & Jurnal GL
- **Hulu:** User membuat draf tagihan termin kontraktor via `POST /api/sales/contractor-billings` (`routes/contractor_billing_api.py:1278`). Data divalidasi terhadap master proyek (`cost_centers`) dan riwayat addendum kontrak (`project_contract_addendums`).
- **Posting:** Saat dipanggil `POST /api/sales/contractor-billings/{kode}/post` (`routes/contractor_billing_api.py:1718`), sistem:
  1. Mengunci transaksi dengan `c.lock_transaction_key(f"kwt_lock_{kode}")`.
  2. Memeriksa kunci periode via `check_period_lock(c, inv["tanggal"])`.
  3. Memvalidasi bahwa akumulasi bruto termin tidak melampaui sisa plafon kontrak aktif proyek (`active_nilai_kontrak_sen`).
  4. Menyusun baris jurnal multilateral zero-sum:
     - (Dr) Piutang Usaha Proyek (`nominal_tagihan_sen`)
     - (Dr) Titipan Uang Muka (`total_dp_base_share`)
     - (Dr) Piutang Retensi (`retensi_potongan_sen`)
     - (Cr) Pendapatan Proyek (`bruto_prestasi_sen`)
     - (Cr) Utang PPN Keluaran (`ppn_sen`)
  5. Menulis jurnal ke `journal_header` & `journal_lines` via `write_journal`.
  6. Mengubah status draf menjadi `POSTED` dan memperbarui nomor sementara `DFT-...` menjadi nomor definitif `KWT-YYMM-XXXX`.

#### Jalur 2: Uang Muka (DP) $\rightarrow$ Pengakuan & Pemotongan pada Tagihan
- **Pengakuan DP:** Diterima melalui `POST /api/sales/down-payments` (`routes/customer_dp_api.py:1683`). Tercatat di `payment_in_header` dengan `anchor_1 = 'DP'` dan `anchor_2 = 'OPEN'`. Jurnal membukukan: Dr Kas/Bank, Dr Beban PPh (jika ada potong), Cr Titipan Uang Muka (DPP), Cr Utang PPN Keluaran (PPN DP).
- **Pemotongan pada Termin:** Saat draf kwitansi termin dibuat dengan `dp_mode = 'DP_AMORTISASI'` atau `'CUSTOM_NOMINAL'`, backend mengeksekusi `_plan_dp_amortization_splits` (`routes/contractor_billing_api.py:440`). Sistem memotong saldo DP secara FIFO/fungible. Bagian pokok DP diamortisasi ke pendapatan, sementara bagian PPN DP dilewati agar tidak terjadi pemungutan PPN ganda (*anti-double-taxation*).

#### Jalur 3: Retensi $\rightarrow$ Pencatatan saat Tagihan & Pelepasan/Pelunasan
- **Pencatatan Retensi:** Pada saat pengesahan termin di Jalur 1, jika `retensi_enabled = 1`, porsi jaminan (misal 5%) didebetkan ke akun neraca `Piutang Retensi` (`akun_piutang_retensi`) dan mengurangi nominal kas yang ditagihkan (`nominal_tagihan_sen`).
- **Pelepasan/Pencairan:** Saat masa garansi/pemeliharaan berakhir, kontraktor mengajukan klaim retensi via `POST /api/sales/contractor-billings/{kode}/retention-claim` (`routes/contractor_billing_api.py:2796`). Sistem membentuk dokumen kwitansi baru bertipe `RETENSI` yang menunjuk ke kwitansi termin sumber (`source_kwitansi_kode`), membukukan jurnal reklasifikasi:
  - (Dr) Piutang Usaha Proyek
  - (Cr) Piutang Retensi
  - (Cr) Utang PPN Keluaran (jika retensi dikenakan PPN saat pencairan)
- Dokumen klaim retensi kemudian dilunasi melalui kasir penerimaan kas/bank di Jalur 4.

#### Jalur 4: Pelunasan Piutang $\rightarrow$ Kas/Bank, PPh, Pengurangan Saldo Piutang & GL
- **Alokasi Pelunasan:** Kasir menginput penerimaan kas/bank melalui `POST /api/sales/payments-in` (`routes/sales_api.py:1212`).
- Payload dapat mengalokasikan pembayaran ke `kwitansi_kode` (kwitansi termin atau klaim retensi).
- **Pemotongan PPh:** Jika pelanggan memotong PPh Final Jasa Konstruksi atau PPh 23, kasir menginput nominal potongan dan nomor bukti potong. Jurnal pelunasan mencatat:
  - (Dr) Kas/Bank (Nominal Netto yang masuk rekening)
  - (Dr) Beban PPh Final Jasa Konstruksi / Uang Muka PPh 23
  - (Cr) Piutang Usaha Proyek (Nominal Bruto yang dilunasi)
- Sistem memvalidasi bahwa total alokasi tidak melampaui sisa tagihan via `verify_kwitansi_outstanding`.
- Pemotongan PPh dicatat ke buku pembantu pajak `tax_ledger_entries`.

#### Jalur 5: Pembatalan (Void / Reversal) $\rightarrow$ Guards, Kunci Periode & Pemulihan
- **Guard Hilir Aktif:** Endpoint `POST /api/sales/contractor-billings/{kode}/void` (`routes/contractor_billing_api.py:2118`) memblokir pembatalan kwitansi jika:
  1. Terdapat pelunasan aktif di `payment_in_lines` (`ph.status <> 'VOID'`).
  2. Terdapat mutasi rekening koran di `bank_statements`.
  3. Dokumen klaim retensi atas termin tersebut telah terbit dan masih aktif.
  4. Pajak atas kwitansi telah disetorkan ke kas negara (`assert_commercial_tax_not_settled`).
- **Eksekusi Reversal:** Jika seluruh guard lolos, sistem memanggil `void_journal` (`core/journal_service.py:77`) yang menegakkan *period lock* pada tanggal asli dan tanggal void, membukukan jurnal pembalik append-only bertanda `REV-...`, membalik status kwitansi menjadi `VOID`, mereverse entri di `tax_ledger_entries`, dan memulihkan saldo amortisasi DP.

#### Jalur 6: Hilir $\rightarrow$ Laporan Pajak, Laporan Proyek, Laporan Keuangan, Cetakan & Multi-Cabang
- **Laporan Proyek:** `routes/project_profitability_api.py` membaca langsung dari tabel jurnal GL (`journal_lines`) yang memiliki `cost_center = ?`, sehingga pendapatan proyek diakui murni dari posting sah akrual kwitansi, bukan draf.
- **Laporan Piutang:** `routes/reports_api.py:1580` (`get_ar_aging_report`) dan `routes/sales_api.py:1850` (`get_sales_summary`) mengagregasi saldo tagihan dari `sales_invoices` dan `kwitansi` dikurangi alokasi di `payment_in_lines`, menjamin sinkronisasi subledger vs GL.
- **Isolasi Cabang:** Setiap query di seluruh modul membubuhkan `WHERE branch_id = ?`, memblokir kebocoran data antar-cabang.

---

### 4.2 Identifikasi Titik Rawan Integrasi (Integration Vulnerabilities)

1. **Dualitas Target Pelunasan pada `payment_in_lines`:**
   Kolom `sales_invoice_kode` memiliki constraint FK keras ke tabel `sales_invoices`, sedangkan target kwitansi disimpan di `link_01`. Jika ada query laporan yang hanya melakukan `JOIN payment_in_lines pl ON pl.sales_invoice_kode = si.kode`, pelunasan kwitansi termin proyek tidak akan terhitung. Modul baru wajib selalu menyertakan `LEFT JOIN kwitansi kw ON kw.kode = pl.link_01`.
2. **Kesesuaian Pengakuan DPP Pajak pada Termin Ber-DP:**
   Sesuai ketentuan UU PPN dan PPh, DPP pada kwitansi termin adalah netto setelah dipotong DP. PPN DP sudah dipungut di muka saat penerimaan DP. Jika termin mengenakan PPN atas bruto penuh tanpa mengurangkan amortisasi DP, terjadi pemungutan PPN berganda. Titik kritis ini telah dijaga ketat di `routes/contractor_billing_api.py:1844-1882`.
3. **Plafon Nilai Kontrak vs Adendum:**
   Plafon penagihan kwitansi divalidasi terhadap `cost_centers.nilai_kontrak` yang dimutasi oleh `project_contract_addendums`. Jika ada adendum pekerjaan tambah/kurang yang belum berstatus `APPROVED`, penagihan kwitansi tidak boleh mendahului pengesahan adendum tersebut.

---

## BAGIAN 5 — MATRIKS STATUS FILE TERKUNCI (FROZEN) VS TERBUKA

Berdasarkan berkas otoritatif `00_SYSTEMATRIBUT\frozen_list.txt` (94 baris), berikut adalah matriks pemetaan status perlindungan file-file aktif yang berada di dalam radius O2C:

### 5.1 Kutipan Verbatim Protokol `frozen_list.txt`
```text
# PROTOKOL OTORISASI FROZEN: 
# Jika agen menemukan status frozen pada file di daftar ini, dan ada detail yang harus diperbaiki/refactor,
# AGEN DILARANG MENGABAIKAN ATAU SKIP. Agen WAJIB melaporkan detail cacat tersebut 
# dan MEMINTA OTORISASI dari pengguna (user) terlebih dahulu sebelum memodifikasinya.
# File yang masuk daftar ini dikunci oleh OS (attrib +r).
```

### 5.2 Matriks Klasifikasi Status File O2C

| File Kode / Modul | Lokasi File | Status OS & Doktrin | Nomor Baris di `frozen_list.txt` | Keterangan Operasional |
|---|---|---|---|---|
| `core\numbering.py` | Backend Core | **`TERKUNCI (FROZEN)`** | Baris 6 | Penomoran transaksi bulanan |
| `migrations\runner.py` | Migrations | **`TERKUNCI (FROZEN)`** | Baris 7 | DDL Single Foundation skema database |
| `routes\partner_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 18 | Master data Pelanggan & Vendor |
| `routes\project_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 19 | Master Proyek & Cost Center |
| `routes\tax_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 31 | Konfigurasi tarif & jenis pajak |
| `routes\coa_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 32 | Bagan Akun (COA) |
| `core\tax_helper.py` | Backend Helper | **`TERKUNCI (FROZEN)`** | Baris 38 | Pencatatan buku pembantu pajak |
| `routes\sales_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 39 | Faktur Komersial & Kasir Pelunasan |
| `routes\reports_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 42 | Laporan Keuangan, Aging AR & Kartu Piutang |
| `gl_engine\reports.py` | Backend Engine | **`TERKUNCI (FROZEN)`** | Baris 43 | Engine Neraca, Laba Rugi & Buku Besar |
| `routes\period_routes.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 44 | Kunci Periode & Tutup Buku |
| `frontend-v2\src\pages\SalesInvoicesPage.jsx` | Frontend UI | **`TERKUNCI (FROZEN)`** | Baris 65 | Halaman Faktur Penjualan Komersial |
| `core\models.py` | Backend Models | **`TERKUNCI (FROZEN)`** | Baris 74 | Skema Pydantic resmi sistem |
| `routes\journal_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 75 | Gateway entri jurnal manual |
| `routes\report_pdf_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 81 | Generator dokumen cetak PDF laporan |
| `frontend-v2\src\pages\SalesPaymentsPage.jsx` | Frontend UI | **`TERKUNCI (FROZEN)`** | Baris 82 | Halaman Kasir Penerimaan Pelunasan |
| `routes\project_profitability_api.py` | Backend Router | **`TERKUNCI (FROZEN)`** | Baris 88 | Laporan Laba Rugi Kinerja Proyek |
| `frontend-v2\src\pages\DpPositionReportPage.jsx` | Frontend UI | **`TERKUNCI (FROZEN)`** | Baris 91 | Laporan Posisi Saldo DP Pelanggan |
| `routes\contractor_billing_api.py` | Backend Router | **`TERBUKA`** | *(Tidak ada di list)* | Modul Kwitansi Termin & Retensi Kontraktor |
| `routes\customer_dp_api.py` | Backend Router | **`TERBUKA`** | *(Tidak ada di list)* | Modul Uang Muka Pelanggan (PSAK 72) |
| `routes\customer_dp_print_api.py` | Backend Router | **`TERBUKA`** | *(Tidak ada di list)* | Pratinjau & Cetak Kwitansi DP |
| `routes\direct_sales_api.py` | Backend Router | **`TERBUKA`** | *(Tidak ada di list)* | Penjualan Kas Langsung (POS Retail) |
| `core\journal_service.py` | Backend Core | **`TERBUKA`** | *(Tidak ada di list)* | Layanan penulisan & pembalikan jurnal GL |
| `core\commercial_tax_settlement_service.py` | Backend Core | **`TERBUKA`** | *(Tidak ada di list)* | Validasi & rekonsiliasi setoran pajak komersial |
| `frontend-v2\src\pages\ContractorBillingPage.jsx` | Frontend UI | **`TERBUKA`** | *(Tidak ada di list)* | Halaman Kwitansi & Termin Proyek |
| `frontend-v2\src\pages\CustomerDownPaymentsPage.jsx` | Frontend UI | **`TERBUKA`** | *(Tidak ada di list)* | Halaman Uang Muka Pelanggan |
| `frontend-v2\src\pages\KartuPiutangPage.jsx` | Frontend UI | **`TERBUKA`** | *(Tidak ada di list)* | Halaman Buku Pembantu Piutang |
| `frontend-v2\src\components\CommercialInvoicePreviewModal.jsx` | Frontend Component | **`TERBUKA`** | *(Tidak ada di list)* | Modal Pratinjau Faktur Penjualan |
| `frontend-v2\src\components\SalesReceiptPreviewModal.jsx` | Frontend Component | **`TERBUKA`** | *(Tidak ada di list)* | Modal Pratinjau Kwitansi Kasir |

---

## BAGIAN 6 — PENILAIAN SIMULASI LOGIKA AKUNTANSI (TRACE ARSITEKTURAL END-TO-END)

### SIMULASI 1A — ALUR KOMPOSIT END-TO-END
*(Kontrak $\rightarrow$ Uang Muka $\rightarrow$ Termin dengan Potongan UM, Retensi, PPN & PPh $\rightarrow$ Pelunasan Parsial Non-Bulat $\rightarrow$ Pelepasan Retensi)*

#### 1. Skenario & Parameter Input
- **Nilai Kontrak Proyek (CC-001):** Rp 100.000.000 (10.000.000.000 sen).
- **Uang Muka Pelanggan (DP 20%):** Rp 20.000.000 (2.000.000.000 sen) + PPN 11% Rp 2.200.000 = Kas Diterima Rp 22.200.000.
- **Termin 1 (Prestasi Fisik 50% = Bruto Rp 50.000.000 / 5.000.000.000 sen):**
  - Pemotongan DP Pokok proporsional (20% x Rp 50.000.000) = Rp 10.000.000 (1.000.000.000 sen).
  - Potongan Retensi Garansi (5% x Rp 50.000.000) = Rp 2.500.000 (250.000.000 sen).
  - DPP Tagihan Netto = Rp 50.000.000 - Rp 10.000.000 - Rp 2.500.000 = Rp 37.500.000 (3.750.000.000 sen).
  - PPN Termin (11% x Rp 37.500.000) = Rp 4.125.000 (412.500.000 sen).
  - Total Nominal Tagihan Kwitansi = Rp 37.500.000 + Rp 4.125.000 = Rp 41.625.000 (4.162.500.000 sen).
- **Pelunasan Termin 1 (Dua Tahap Parsial Non-Bulat):**
  - *Pelunasan Tahap 1:* Pelanggan membayar alokasi Rp 25.000.000 (2.500.000.000 sen). Dipotong PPh Final Jasa Konstruksi (2,65% atas porsi DPP proporsional Rp 22.522.523) = Rp 596.847. Net kas masuk bank = Rp 24.403.153.
  - *Pelunasan Tahap 2:* Pelanggan melunasi sisa tagihan Rp 16.625.000 (1.662.500.000 sen). Dipotong PPh Final Jasa Konstruksi (2,65% atas sisa porsi DPP Rp 14.977.477) = Rp 396.903. Net kas masuk bank = Rp 16.228.097.
- **Pencairan Retensi (Klaim Rp 2.500.000):**
  - DPP Retensi = Rp 2.500.000 + PPN 11% Rp 275.000 = Total Tagihan Retensi Rp 2.775.000.

#### 2. Ekspektasi Wajib Menurut PSAK & ERP Modern
1. **Zero-Sum Jurnal:** Setiap langkah pembukuan wajib memiliki $\sum \text{Debit} == \sum \text{Kredit}$ dengan presisi integer sen.
2. **Pencegahan Pemungutan Pajak Berganda (*No Double Taxation*):** PPN atas porsi DP telah dipungut saat penerimaan DP, sehingga termin hanya mengenakan PPN atas sisa DPP yang belum dipungut.
3. **Pengakuan Pendapatan Bruto (PSAK 72):** Pendapatan proyek wajib diakui sebesar nilai bruto prestasi fisik (Rp 50.000.000), bukan nilai kas netto.
4. **Kliring Retensi:** Akun neraca Piutang Retensi wajib bertambah saat termin terbit dan berkurang habis (*zero balance*) saat klaim retensi disahkan.

#### 3. Perilaku Aktual Kode (Bukti Verbatim Bernomor Baris)
- **Pengesahan Termin 1:** Di `routes/contractor_billing_api.py:1915-1970`:
  ```python
  if total_billing_sen > 0:
      journal_lines.append(JournalLine(coa_kode=akun_piutang, debit=from_sen(total_billing_sen), ...))
  if dp_deduction_sen > 0 and akun_dp:
      journal_lines.append(JournalLine(coa_kode=akun_dp, debit=from_sen(total_dp_base_share), ...))
  if retention_sen > 0 and akun_retensi:
      journal_lines.append(JournalLine(coa_kode=akun_retensi, debit=from_sen(retention_sen), ...))
  journal_lines.append(JournalLine(coa_kode=revenue_coa, kredit=from_sen(bruto_sen), ...))
  if ppn_sen > 0 and akun_ppn:
      journal_lines.append(JournalLine(coa_kode=akun_ppn, kredit=from_sen(ppn_sen), ...))
  ```
  *Evaluasi:* 
  Debit = Rp 41.625.000 (Piutang) + Rp 10.000.000 (Titipan DP) + Rp 2.500.000 (Piutang Retensi) = **Rp 54.125.000**.  
  Kredit = Rp 50.000.000 (Pendapatan Proyek) + Rp 4.125.000 (Utang PPN) = **Rp 54.125.000**.  
  **Terbukti Zero-Sum Invariant seimbang eksak.**

- **Pelunasan Parsial & Perhitungan PPh Proporsional:** Di `routes/sales_api.py:1589-1595`:
  ```python
  if inv_total > 0 and inv_dpp > 0:
      dpp_potongan_sen = int(
          (
              Decimal(alokasi_sen) * Decimal(inv_dpp) / Decimal(inv_total)
          ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
      )
  ```
  *Evaluasi:* Perhitungan proporsi DPP terhadap alokasi parsial menggunakan `Decimal` dengan pembulatan `ROUND_HALF_UP` integer sen, mencegah selisih desimal float.

- **Pencairan Retensi:** Di `routes/contractor_billing_api.py:2899-2926`:
  Membukukan Dr Piutang Usaha (Rp 2.775.000), Cr Piutang Retensi (Rp 2.500.000), Cr Utang PPN (Rp 275.000).  
  *Evaluasi:* Akun Piutang Retensi terkliring sempurna kembali ke nol di buku besar GL.

#### 4. Penilaian & Vonis Simulasi 1A
**VONIS: `SELARAS` (Kepatuhan Penuh PSAK 72 & Ketentuan Perpajakan Indonesia)**  
*Catatan audit lanjutan untuk File 03:* Memastikan sinkronisasi tampilan sisa cicilan pada antarmuka kasir `frontend-v2/src/pages/SalesPaymentsPage.jsx` saat menangani tagihan komposit termin.

---

### SIMULASI 1B — ALUR PEMBATALAN (VOID/REVERSAL), KUNCI PERIODE & ISOLASI CABANG
*(Pengujian Keamanan Pembatalan Kwitansi Termin yang Telah POSTED)*

#### 1. Skenario & Kondisi Pengujian
1. Mencoba membatalkan kwitansi termin yang sudah POSTED ketika telah terdapat pembayaran kas/bank aktif di `payment_in_lines`.
2. Mencoba membatalkan kwitansi termin di mana tanggal kwitansi atau tanggal void berada pada bulan yang statusnya `LOCKED` di tabel `period_lock`.
3. Mencoba membatalkan kwitansi termin dari cabang yang berbeda (`inv['branch_id'] != current_branch_id`).

#### 2. Ekspektasi Wajib Menurut PSAK & ERP Modern
1. **Fail-Closed Downstream Guard:** Sistem wajib menolak pembatalan dengan pesan kesalahan eksplisit jika ada transaksi hilir (pelunasan/mutasi bank) yang masih aktif.
2. **Kepatuhan Kunci Periode (Period Lock):** Dilarang membukukan jurnal pembalik pada periode yang telah disetujui tutup buku. Pembatalan lintas tahun wajib memerlukan otorisasi manajerial (PSAK 25).
3. **Isolasi Mutlak Multi-Cabang:** Pengguna dari Cabang A dilarang membatalkan atau memodifikasi dokumen milik Cabang B (HTTP 403 Forbidden).
4. **Non-Destructive Audit Trail:** Dilarang melakukan `DELETE` baris database; pembatalan hanya boleh dilakukan via pembalikan status dan penjurnalan *append-only* (`REV-...`).

#### 3. Perilaku Aktual Kode (Bukti Verbatim Bernomor Baris)
- **Guard Pelunasan Hilir Aktif:** Di `routes/contractor_billing_api.py:2173-2193`:
  ```python
  active_settlement = c.execute(
      """SELECT COUNT(*) as cnt FROM payment_in_lines pl
         JOIN payment_in_header ph ON pl.header_kode = ph.kode
         WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
           AND ph.branch_id = ?
           AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
           AND NOT (
               COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
               OR (COALESCE(ph.anchor_1, '') = 'DP'
                   AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
           )""",
      (kode, kode, branch_id),
  ).fetchone()["cnt"]

  if active_settlement > 0:
      raise HTTPException(
          400,
          "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki transaksi pembayaran/pelunasan bank atau alokasi DP lanjutan yang aktif. "
          "Batalkan penerimaan pelunasan bank atau alokasi DP terlebih dahulu sebelum membatalkan kwitansi termin.",
      )
  ```
- **Guard Kunci Periode & PSAK 25 Lintas Tahun:** Di `core/journal_service.py:158-170`:
  ```python
  if cross_year and not cross_year_approved:
      raise HTTPException(
          403,
          f"Void lintas tahun fiskal memerlukan otorisasi manajerial "
          f"(PSAK 25 - Koreksi Periode Sebelumnya). "
          f"Dokumen '{no_dokumen}' berasal dari tahun {orig_year}, "
          f"tahun berjalan {current_year}."
      )

  # 7. Enforce Period Lock on Both Original Document and Effective Reversal Date
  _check_period_lock(c, str(orig_header['tanggal'])[:10])
  _check_period_lock(c, eff_date)
  ```
- **Guard Isolasi Cabang:** Di `routes/contractor_billing_api.py:2150-2152`:
  ```python
  if inv["branch_id"] != branch_id:
      raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")
  ```

#### 4. Penilaian & Vonis Simulasi 1B
**VONIS: `SELARAS` (Proteksi Berlapis Sangat Ketat / Zero Data Destruction)**  
*Catatan audit lanjutan untuk File 04:* Memeriksa perilaku antarmuka pengguna (`frontend-v2`) ketika menampilkan tombol VOID agar secara reaktif menonaktifkan tombol atau memberikan peringatan jika dokumen telah memiliki pembayaran hilir aktif.

---

## BAGIAN 7 — RENCANA PEMECAHAN AUDIT FILE 02 S/D FILE 05 (TERUKUR & ANTI-TERPOTONG)

Mengingat volume kode aktif siklus O2C mencapai lebih dari **15.000 baris kode** yang tersebar di Backend dan Frontend, untuk menjamin bukti audit disajikan secara **verbatim utuh tanpa pemotongan (`...`)**, susunan blueprint pemecahan audit lanjutan dibagi ke dalam file dan sub-file spesifik sebagai berikut:

### 1. File 02: Audit Hulu (Draf, Revisi, Plafon Kontrak, Validasi Input & Pengesahan ke GL)
- **Ruang Lingkup:** Siklus draf penagihan, perhitungan bobot progres fisik BAP, validasi sisa plafon kontrak aktif terhadap adendum (`project_contract_addendums`), dan perakitan jurnal multilateral saat posting ke GL.
- **Daftar Target Berkas & Rentang Baris Eksak:**
  - `routes\contractor_billing_api.py` (Baris 940–2050): Handler `get_project_billing_context`, `create_contractor_billing`, `update_contractor_billing_draft`, dan `post_contractor_billing`.
  - `routes\project_api.py` (Baris 480–620): Handler adendum kontrak proyek & sinkronisasi nilai kontrak.
  - `frontend-v2\src\pages\ContractorBillingPage.jsx` (Baris 1–1200): Form draf termin, logika re-kalkulasi progres, dan validasi input sebelum submit.

### 2. File 03A: Audit Interaksi Lintas Modul (Uang Muka Pelanggan & Amortisasi Termin)
- **Ruang Lingkup:** Siklus penerimaan Down Payment (PSAK 72), pengakuan PPN DP, penanganan withholding PPh DP, strategi alokasi amortisasi DP bertahap melintasi termin kwitansi, dan pencegahan *double-taxation*.
- **Daftar Target Berkas & Rentang Baris Eksak:**
  - `routes\customer_dp_api.py` (Baris 350–980 & 1680–1850): Handler penerimaan DP, kalkulasi PPN/PPh, dan fungsi `_plan_dp_amortization_splits`.
  - `routes\contractor_billing_api.py` (Baris 440–600): Logika amortisasi DP ke termin kwitansi.
  - `frontend-v2\src\pages\CustomerDownPaymentsPage.jsx` (Baris 1–1095): Antarmuka penerimaan dan monitoring DP.

### 3. File 03B: Audit Interaksi Lintas Modul (Pelunasan Piutang Kas/Bank & Retensi)
- **Ruang Lingkup:** Kasir penerimaan pelunasan piutang komersial dan termin proyek (`payment_in`), perhitungan proporsional potongan PPh pasal 23 / final jasa konstruksi, pencairan retensi garansi pemeliharaan, dan kliring saldo piutang.
- **Daftar Target Berkas & Rentang Baris Eksak:**
  - `routes\sales_api.py` (Baris 1210–1620): Handler `create_payment_in`, relasi `link_01` kwitansi, dan pemotongan PPh.
  - `routes\contractor_billing_api.py` (Baris 2795–2980): Handler `post_retention_claim`.
  - `frontend-v2\src\pages\SalesPaymentsPage.jsx` (Baris 1–918): Antarmuka kasir pelunasan AR.

### 4. File 04: Audit Pembatalan (Void/Reversal), Kunci Periode & Cut-Off Tutup Buku
- **Ruang Lingkup:** Mekanisme pembatalan kwitansi dan pelunasan kas/bank, integritas guard hilir aktif, eksekusi pembalikan jurnal GL append-only (`REV-...`), kepatuhan PSAK 25 lintas tahun fiskal, dan penegakan kunci periode.
- **Daftar Target Berkas & Rentang Baris Eksak:**
  - `routes\contractor_billing_api.py` (Baris 2118–2415): Handler `void_contractor_billing`.
  - `routes\sales_api.py` (Baris 1630–1745): Handler `void_payment_in`.
  - `core\journal_service.py` (Baris 75–280): Implementasi `void_journal` dan guard-before-write.
  - `routes\period_routes.py` (Baris 1060–1300): Handler penguncian dan persetujuan periode.

### 5. File 05A: Audit Hilir (Pelaporan Pajak, Buku Pembantu & Kepatuhan Fiskal)
- **Ruang Lingkup:** Rekonsiliasi subledger pajak vs GL, pencatatan entri ke `tax_ledger_entries`, verifikasi NPWP mitra sebelum posting GL, dan integrasi setoran pajak komersial.
- **Daftar Target Berkas & Rentang Baris Eksak:**
  - `core\tax_helper.py` (Baris 1–320): Fungsi `record_tax_ledger_entry` dan `reverse_tax_ledger_entries`.
  - `core\commercial_tax_settlement_service.py` (Baris 1–250): Guard setoran pajak komersial.
  - `routes\tax_api.py` (Baris 250–500): Endpoint settlement dan ringkasan pajak komersial.

### 6. File 05B: Audit Hilir (Laporan Kinerja Proyek, Laporan Keuangan, Cetakan & UI)
- **Ruang Lingkup:** Laporan laba rugi proyek berbasis GL, laporan daya serap kas, aging piutang, kartu piutang pelanggan, format cetak resmi (Kwitansi A4 WeasyPrint & Tanda Terima A5 Landscape), serta evaluasi ergonomi viewport UI.
- **Daftar Target Berkas & Rentang Baris Eksak:**
  - `routes\project_profitability_api.py` (Baris 1–350): Laporan laba rugi proyek.
  - `routes\project_cash_absorption_api.py` (Baris 1–300): Laporan arus kas penyerapan proyek.
  - `routes\reports_api.py` (Baris 1400–1650): Kartu piutang dan AR Aging.
  - `routes\report_pdf_api.py` (Baris 2700–3000): Template dan generator PDF WeasyPrint.
  - `frontend-v2\src\components\CommercialInvoicePreviewModal.jsx` & `SalesReceiptPreviewModal.jsx`.

---

## BAGIAN 8 — BUKTI INTEGRITAS AKHIR (SHA256 DB PRODUCTION & STATUS GIT)

### 8.1 Output Terminal Mentah Verbatim Pengecekan SHA256 SESUDAH Observasi
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Konfirmasi Integritas:**  
SHA256 SEBELUM : `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`  
SHA256 SESUDAH : `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`  
**Status: 100% IDENTIK. ZERO DATABASE MUTATION TERBUKTI SECARA KRIPTOGRAFIS.**

### 8.2 Output Verbatim `git status --short`
```text
?? audit_reports/blind_o2c_radius/01_peta_radius_o2c.md
```
*(Tidak ada file kode aplikasi, konfigurasi, skema, atau tes yang termutasi selama pelaksanaan Tahap 1).*

---
**AKHIR DOKUMEN 01 — STOP. MENUNGGU INSTRUKSI PENGGUNA UNTUK TAHAP SELANJUTNYA.**
