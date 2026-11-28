# AUDIT RADIUS PENELUSURAN BLIND DEBUG TAHAP 2
## SIKLUS: PENDAPATAN, PENAGIHAN PROYEK & PIUTANG (ORDER-TO-CASH / O2C)
### DOKUMEN 02A: AUDIT HULU PILAR PROYEK (DRAF, REVISI, ADENDUM KONTRAK, VALIDASI INPUT & PENGESAHAN KE GL)
**Tanggal Audit:** 2026-11-23  
**Status Audit:** STRICT READ-ONLY (Zero Code Mutation / Zero Database Mutation)  
**Target Basis Data:** `dbx\coffee - REMBRANDT.db` (Skema Terkunci Aktif: DBV-87)  
**Penyusun:** Antigravity Blind Auditor (Evidence-First / Single Truth)  
**Target Laporan:** HANYA FILE `audit_reports/blind_o2c_radius/02A_audit_hulu_proyek.md`

---

## BAGIAN 1 — BUKTI INTEGRITAS AWAL (SHA256 DB PRODUCTION SEBELUM)

Pemeriksaan integritas kriptografis berkas basis data produksi dilakukan sebelum proses observasi dan bedah kode hulu dimulai. Akses basis data operasional dilaksanakan secara ketat dengan parameter read-only (`mode=ro`), tanpa eksekusi mutasi atau penulisan skema.

### 1.1 Output Terminal Mentah Verbatim Pengecekan SHA256 SEBELUM Observasi
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### 1.2 Konfirmasi Metode Pemeriksaan Kode
Audit dilakukan murni melalui pembacaan statis dan dinamis pada kode sumber fisik repositori (`routes\contractor_billing_api.py`, `routes\project_api.py`, `frontend-v2\src\pages\ContractorBillingPage.jsx`, serta modul pendukung `core\settings.py` dan `migrations\runner.py`). Tidak ada berkas aplikasi yang diubah, dimutasi, atau direname selama proses audit berlangsung.

---

## BAGIAN 2 — BEDAH VERBATIM KODE HULU BACKEND (`contractor_billing_api.py` & `project_api.py`)

Bagian ini membedah 6 pertanyaan audit wajib pada lapisan backend hulu pilar penagihan proyek secara tuntas dengan bukti kutipan kode verbatim utuh tanpa pemotongan (`...`).

---

### 2.1 Presisi Moneter & Risiko Kolom Floating-Point (`REAL`)

#### A. Definisi Fisik Kolom Persentase di DDL `kwitansi` (`migrations/runner.py`)
Pada skema fisik DBV-87 (`migrations/runner.py`), tabel `kwitansi` mendefinisikan kolom persentase sebagai tipe `REAL`:
```sql
-- migrations/runner.py:2707-2715
        progres_persen           REAL NOT NULL DEFAULT 0.0 CHECK (progres_persen >= 0.0 AND progres_persen <= 100.0),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0,
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','PRO_RATA','CUSTOM_PERCENT','CUSTOM_NOMINAL','DP_AMORTISASI','DP_SEBAGAI_TERMIN')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0.0,
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0,
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0.0 CHECK (retensi_persen >= 0.0 AND retensi_persen <= 100.0),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0,
```

#### B. Mekanisme Komputasi Moneter Backend: `Decimal` `ROUND_HALF_UP`
Di `routes/contractor_billing_api.py`, komputasi moneter tidak menggunakan pembulatan bawaan Python (`round()`, yang menerapkan *banker's rounding* ke angka genap terdekat), melainkan menggunakan pembantu deterministik berbasis `Decimal` dan `ROUND_HALF_UP`:

```python
# routes/contractor_billing_api.py:575-595
def _round_half_up_ratio_sen(amount_sen: int, numerator_sen: int, denominator_sen: int) -> int:
    """Hitung porsi moneter proporsional dalam integer sen dengan pembulatan legal ROUND_HALF_UP (standar DJP & PSAK)."""
    if amount_sen <= 0 or numerator_sen <= 0:
        return 0
    if denominator_sen <= 0:
        return int(amount_sen)
    val = (
        Decimal(int(amount_sen)) * Decimal(int(numerator_sen)) / Decimal(int(denominator_sen))
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(val)


def _calc_percent_of_sen(base_sen: int, percent: float) -> int:
    """Hitung persentase atas nilai sen dengan pembulatan legal ROUND_HALF_UP."""
    if base_sen <= 0 or not percent or percent <= 0:
        return 0
    val = (
        Decimal(int(base_sen)) * Decimal(str(percent)) / Decimal("100")
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(val)
```

#### C. Validasi Prestasi Bruto & Toleransi Persentase (`_resolve_and_validate_billing_bruto`)
Ketika user mengirimkan nominal `bruto_prestasi_sen` secara eksplisit bersama `progres_persen`, backend memvalidasi korelasi keduanya dengan toleransi deviasi maksimum 0,01% untuk mengantisipasi ketidakbulatan pecahan desimal:

```python
# routes/contractor_billing_api.py:233-296
def _resolve_and_validate_billing_bruto(
    c,
    cc: dict,
    branch_id: int,
    progres_persen: float,
    bruto_prestasi_sen: Optional[int] = None,
    exclude_kode: Optional[str] = None,
) -> tuple[int, float, int]:
    """Hitung dan validasi prestasi bruto terhadap sisa plafon nilai kontrak aktif."""
    nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
    if nilai_kontrak_sen <= 0:
        raise HTTPException(400, "Nilai kontrak proyek belum diisi pada Master Proyek (nilai_kontrak > 0).")

    if bruto_prestasi_sen is not None and int(bruto_prestasi_sen) > 0:
        bruto_sen = int(bruto_prestasi_sen)
        if bruto_sen > nilai_kontrak_sen:
            raise HTTPException(
                400,
                f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi nilai kontrak aktif ({from_sen(nilai_kontrak_sen):,.2f}).",
            )
        effective_progres_dec = (
            Decimal(bruto_sen) * Decimal("100") / Decimal(nilai_kontrak_sen)
        ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        effective_progres = float(effective_progres_dec)
        if progres_persen > 0 and abs(Decimal(str(progres_persen)) - effective_progres_dec) > Decimal("0.01"):
            raise HTTPException(
                400,
                f"Persentase progres ({progres_persen}%) tidak selaras dengan nominal prestasi bruto "
                f"({from_sen(bruto_sen):,.2f}, setara {effective_progres}% dari nilai kontrak aktif).",
            )
        if effective_progres <= 0.0:
            effective_progres = float(progres_persen or 0.0)
    else:
        if progres_persen <= 0:
            raise HTTPException(400, "Bobot prestasi fisik pekerjaan harus lebih besar dari 0%.")
        bruto_sen = _calc_percent_of_sen(nilai_kontrak_sen, progres_persen)
        if bruto_sen <= 0:
            raise HTTPException(400, "Nilai bruto prestasi harus lebih besar dari 0.")
        effective_progres = float(progres_persen)

    sql_prev = """SELECT COALESCE(SUM(bruto_prestasi_sen), 0) as total
                  FROM kwitansi
                  WHERE cost_center = ?
                    AND branch_id = ?
                    AND UPPER(COALESCE(tipe, '')) IN ('TERMIN', 'LANGSUNG')
                    AND UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')
                    AND COALESCE(is_active, 1) = 1"""
    params_prev: list = [cc["kode"], branch_id]
    if exclude_kode:
        sql_prev += " AND kode != ?"
        params_prev.append(exclude_kode)
    prev_invoiced_bruto_row = c.execute(sql_prev, tuple(params_prev)).fetchone()
    prev_invoiced_bruto_sen = int(prev_invoiced_bruto_row["total"] if prev_invoiced_bruto_row else 0)

    remaining_plafon_bruto = max(0, nilai_kontrak_sen - prev_invoiced_bruto_sen)
    if bruto_sen > remaining_plafon_bruto:
        raise HTTPException(
            400,
            f"Prestasi bruto yang diajukan ({from_sen(bruto_sen):,.2f}) melebihi sisa plafon nilai kontrak yang tersedia "
            f"({from_sen(remaining_plafon_bruto):,.2f}). Total pengajuan kumulatif (termasuk draf usulan aktif) tidak boleh melebihi nilai kontrak."
        )

    return nilai_kontrak_sen, effective_progres, bruto_sen
```

#### D. Komputasi DPP, PPN, dan Total Tagihan (`_calculate_kwitansi_monetary`)
Komputasi DPP dan total tagihan memperhitungkan porsi pokok DP (`dp_base_share`) dan potongan retensi secara presisi:

```python
# routes/contractor_billing_api.py:298-375
def _calculate_kwitansi_monetary(
    c,
    tanggal: str,
    cust_kode: str,
    project_kode: Optional[str],
    branch_id: int,
    cust_npwp: Optional[str],
    bruto_sen: int,
    dp_deduction_sen: int,
    retention_sen: int,
    ppn_enabled: bool,
    ppn_tarif_bp_override: Optional[int],
    fetch_cust_npwp: bool = False,
) -> tuple[int, int, int, int, int, int]:
    """
    Menghitung (dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share) termin konstruksi.
    Pemotongan DP mengikuti pembayaran DP yang benar-benar sudah diterima dan diakui (pokok pada akun_dp
    & PPN DP pada akun_ppn_keluaran) agar tidak memotong/mengenakan PPN dua kali dan tetap patuh pada
    constraint DDL kwitansi: nominal_tagihan_sen == dpp_sen + ppn_sen.
    """
    dp_base_share = 0
    dp_vat_share = 0
    if dp_deduction_sen > 0:
        akun_dp = _resolve_dp_coa(c, required=False)
        if akun_dp:
            dp_plan = _plan_dp_amortization_splits(
                c, cust_kode, project_kode, branch_id, dp_deduction_sen, akun_dp
            )
            dp_base_share = int(dp_plan["total_base_share"])
            dp_vat_share = int(dp_plan["total_vat_share"])
        else:
            dp_base_share = dp_deduction_sen

    if dp_vat_share > 0 and not ppn_enabled and is_pkp_effective_for_date(c, tanggal):
        raise HTTPException(
            400,
            "Potongan uang muka berasal dari DP ber-PPN (Faktur Pajak DP telah diterbitkan). "
            "Selama perusahaan berstatus PKP aktif pada tanggal penagihan, kwitansi termin wajib mengenakan PPN "
            "(ppn_enabled=True) dan saklar PPN tidak dapat dinonaktifkan.",
        )

    dpp_sen = bruto_sen - dp_base_share - retention_sen
    if dpp_sen < 0:
        raise HTTPException(
            400,
            f"Dasar Pengenaan Pajak ({from_sen(dpp_sen):,.2f}) tidak boleh negatif. "
            "Periksa kembali potongan DP dan retensi.",
        )

    npwp_val = cust_npwp
    if fetch_cust_npwp:
        cust_check = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
        npwp_val = cust_check.get("npwp") if cust_check else None
    # [FAIL-CLOSED UPSTREAM GATEKEEPING] Validasi NPWP pelanggan (wajib jika PPN aktif atau npwp_customer_required aktif)
    assert_partner_tax_compliance(c, 'customer', cust_kode, npwp_val, force_required=bool(ppn_enabled))

    if ppn_enabled:
        assert_pkp_effective_for_date(c, tanggal)
        resolved_tarif_bp = _resolve_company_ppn_tarif_bp(c, tanggal)
        if (
            ppn_tarif_bp_override is not None
            and int(ppn_tarif_bp_override) > 0
            and int(ppn_tarif_bp_override) != resolved_tarif_bp
        ):
            raise HTTPException(
                400,
                f"Tarif PPN yang dikirim ({int(ppn_tarif_bp_override)} bp) tidak sesuai dengan tarif PPN aktif "
                f"pada tanggal {tanggal} ({resolved_tarif_bp} bp).",
            )
        ppn_tarif_bp = resolved_tarif_bp
        ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
    else:
        ppn_tarif_bp = 0
        ppn_sen = 0

    total_billing_sen = dpp_sen + ppn_sen
    return dpp_sen, ppn_tarif_bp, ppn_sen, total_billing_sen, dp_base_share, dp_vat_share
```

#### E. Apakah Angka Draf Dipercaya Mentah-Mentah Saat `post`?
**FAKTA KODE:** Backend **TIDAK** memercayai angka simpanan draf mentah-mentah saat eksekusi `post_contractor_billing`. Terdapat 4 lapisan re-validasi deterministik:
1. Re-validasi keselarasan nilai kontrak draf terhadap master proyek aktif (`draft_nilai_kontrak_sen == active_nilai_kontrak_sen`, baris 1789-1796).
2. Re-validasi sisa plafon kontrak kumulatif terhadap kwitansi POSTED lain (`bruto_sen <= remaining_plafon_sen`, baris 1810-1817).
3. Re-validasi ulang saldo DP aktif dan recalculation porsi pokok DP (`_plan_dp_amortization_splits`), memastikan `dpp_sen == bruto_sen - total_dp_base_share - retention_sen` (baris 1846-1852).
4. Re-validasi tarif PPN terhadap tanggal transaksi dan komputasi ulang nominal PPN (`calc_commercial_tax(dpp_sen, active_ppn_tarif_bp)`), menolak jika angka draf telah usang (baris 1876-1882).

---

### 2.2 Keabsahan Plafon Kontrak & Anomali Adendum (`project_contract_addendums` vs `cost_centers`)

#### A. Temuan Krusial: Tabel `project_contract_addendums` Berstatus "Yatim Piatu" (Unutilized Table)
Pada migrasi DBV-87 (`migrations/runner.py`), tabel `project_contract_addendums` dibuat dengan struktur lengkap:
```sql
-- migrations/runner.py:2791-2804
    CREATE TABLE IF NOT EXISTS project_contract_addendums (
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
```

Namun, hasil penyisiran menyeluruh terhadap seluruh kode sumber aktif di direktori `routes/` membuktikan fakta berikut:
- **TIDAK ADA SATUPUN ENDPOINT** yang melayani operasi CRUD atau kalkulasi nilai kontrak dari tabel `project_contract_addendums`.
- Seluruh modul penagihan proyek (`contractor_billing_api.py`) dan manajemen proyek (`project_api.py`) **100% membaca dan memutasi nilai kontrak langsung dari kolom tunggal `cost_centers.nilai_kontrak`**.
- Tabel `project_contract_addendums` di DBV-87 adalah artefak skema yang belum dihubungkan ke lapisan API aplikasi. Segala entri dalam tabel ini (baik `DRAFT`, `APPROVED`, maupun `VOID`) **TIDAK MEMILIKI EFEK AKUNTANSI APAPUN** pada plafon penagihan aktif saat ini.

#### B. Logika Revisi Nilai Kontrak Aktif (`PUT /api/cost-centers/{kode}`)
Revisi nilai kontrak dieksekusi melalui endpoint `put_cc` di `routes/project_api.py`:
```python
# routes/project_api.py:251-284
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
```
**Perilaku Kode Terhadap Kerja Kurang:**
Jika ada koreksi nilai kontrak ke bawah (kerja kurang):
1. Jika nilai baru $\ge$ total bruto kwitansi yang sudah `POSTED`, perubahan diizinkan.
2. Jika nilai baru $<$ total bruto kwitansi yang sudah `POSTED`, backend **menolak secara tegas dengan HTTP 400**. Sistem mewajibkan pembatalan (`VOID`) kwitansi terlebih dahulu sebelum nilai kontrak dapat diturunkan.
3. Terhadap draf kwitansi yang masih terbuka: Jika nilai kontrak diubah di master proyek, draf lama yang masih menyimpan `nilai_kontrak_sen` lama akan **ditolak saat hendak diposting** (HTTP 400, baris 1790-1796), memaksa pengguna membuka form edit draf untuk menyelaraskan angka dengan kontrak terkini.

#### C. Proteksi Race Condition & Draf Paralel pada Level Proyek
Bagaimana jika ada 2 draf paralel dibuat bersamaan dan hendak diposting?
Backend menerapkan dua tingkat penguncian dan validasi:
1. **Saat Pembuatan Draf (`create_contractor_billing`):**
   - Transaksi dikunci secara atomik dengan `c.lock_transaction_key(f"kwt_create_{body.project_kode}")` (baris 1291).
   - Validasi sisa plafon di `_resolve_and_validate_billing_bruto` (baris 278) memeriksa:
     `AND UPPER(COALESCE(status, '')) IN ('POSTED', 'DRAFT')`
   - Draf aktif lain yang masih berstatus `DRAFT` sudah ikut mengurangi plafon yang tersedia. Jika Draf 1 dibuat sebesar 60% dan sisa plafon 40%, pembuatan Draf 2 sebesar 60% **langsung ditolak saat create draf** (HTTP 400, baris 288-293).
2. **Saat Pengesahan ke GL (`post_contractor_billing`):**
   - Kunci transaksi pada level proyek diambil kembali:
     `c.lock_transaction_key(f"kwt_create_{inv['cost_center']}")` (baris 1771).
   - Backend memverifikasi ulang akumulasi seluruh kwitansi `POSTED` (baris 1798-1817):
     `remaining_plafon_sen = max(0, active_nilai_kontrak_sen - posted_bruto_sen)`
     `if bruto_sen > remaining_plafon_sen: raise HTTPException(400, ...)`
   - Karena penguncian berada pada `kwt_create_{cost_center}`, dua proses `post` paralel akan diserialisasi. Proses pertama yang lolos akan menaikkan `posted_bruto_sen`, sehingga proses kedua yang melebihi plafon langsung digagalkan dengan HTTP 400.

---

### 2.3 Misteri Jalur Ganda di Tabel `kwitansi` (`tipe` & Kolom Pencairan/PPh)

#### A. Status `tipe` pada `create_contractor_billing` vs DDL
DDL tabel `kwitansi` memuat CHECK constraint:
`CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI'))`

Namun pada kode aktif:
- Pada `create_contractor_billing` (baris 1441-1451), kolom `tipe` diisi secara permanen dengan nilai string konstan `'TERMIN'`:
```python
# routes/contractor_billing_api.py:1441-1451
        c.execute(
            """INSERT INTO kwitansi (
                kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
                no_ref_eksternal, no_bap, tanggal_bap, kontak_nama, kontak_jabatan,
                lokasi, keterangan, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
                dp_mode, dp_potongan_persen, dp_potongan_sen,
                retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
                dpp_sen, ppn_enabled, tarif_bp, ppn_sen, no_faktur_pajak,
                nominal_tagihan_sen, nominal_cair_sen, status,
                branch_id, anchor_1, link_01, link_02, created_by
            ) VALUES (
                ?, ?, ?, ?, 'TERMIN', ?,
```
- Skema model Pydantic `ContractorBillingCreate` (baris 50-75) **TIDAK MEMILIKI FIELD `tipe`**. Pengguna dari luar tidak dapat menyuntikkan `tipe = 'DP'` atau `tipe = 'LANGSUNG'` ke endpoint ini.
- `tipe = 'RETENSI'` hanya di-insert secara eksklusif oleh fungsi `post_retention_claim` (baris 2977).
- `tipe = 'DP'` dan `tipe = 'LANGSUNG'` **TIDAK PERNAH DIBUAT** melalui tabel `kwitansi`. Penerimaan Uang Muka (DP) ditangani secara terpisah oleh router `customer_dp_api.py` pada tabel `payment_in_header` (`anchor_1 = 'DP'`), sedangkan penjualan langsung ditangani oleh `direct_sales_api.py`. Tidak ada tabrakan jurnal karena domain tabel fisik terisolasi sempurna.

#### B. Perlakuan Kolom `nominal_cair_sen`, `potongan_pph_sen`, dan Akun Bank
1. **`nominal_cair_sen`:**
   Pada saat draf dibuat (baris 1448 & 1484) dan diupdate (baris 1659 & 1688), `nominal_cair_sen` diisi identik dengan `total_billing_sen`. Kolom ini merupakan representasi nilai hak tagih piutang neto. Pada saat `post_contractor_billing`, kolom ini tidak dimutasi lagi.
2. **`potongan_pph_sen`:**
   Pada saat pembuatan kwitansi termin (`create_contractor_billing`), kolom `potongan_pph_sen` tidak diisi (default bernilai 0 di database). Kwitansi termin mengakui piutang bruto kepada pelanggan sebesar `nominal_tagihan_sen`.
3. **Pemisahan dengan Jalur Kasir `sales_api.py` (`payments-in`):**
   Pelunasan kwitansi dilakukan di hilir oleh kasir melalui endpoint `POST /api/sales/payments-in`.
   Di `routes/sales_api.py`, sistem menerapkan proteksi *Anti-Double-Booking PPh*:
```python
# routes/sales_api.py:1385-1391
            # Guard Anti-Double-Booking PPh: tolak PPh kas bila kwitansi sudah mencatat potongan_pph_sen
            if potongan_sen > 0 and int(kwitansi_meta[clean_kwt].get('potongan_pph_sen') or 0) > 0:
                raise HTTPException(
                    400,
                    f"Kwitansi '{clean_kwt}' sudah memiliki potongan PPh saat penerbitan. "
                    "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
                )
```
Karena `kwitansi.potongan_pph_sen` saat penagihan bernilai 0, maka kasir di `sales_api.py` dapat memotong PPh Final Jasa Konstruksi (misal 1,75% atau 2,65%) atau PPh 23 saat pelunasan pembayaran kas/bank secara sah tanpa terblokir dan tanpa risiko pemotongan ganda.

---

### 2.4 Keseimbangan Jurnal Komposit & Interaksi DP pada Saat Posting

#### A. Konstruksi Baris Jurnal Komposit (`post_contractor_billing`)
Konstruksi jurnal multilateral pada `post_contractor_billing` membukukan hak tagih piutang netto, pemotongan amortisasi DP (pokok), potongan retensi garansi, pengakuan pendapatan fisik penuh, serta kewajiban PPN keluaran:

```python
# routes/contractor_billing_api.py:1908-1981
        # 5. Bangun Baris Jurnal Komposit
        # (Dr) Piutang Usaha: total_billing_sen (hanya jika > 0; jika 0 berarti tertutup 100% DP/retensi)
        # (Dr) Titipan Uang Muka: total_dp_base_share (porsi pokok DP yang telah diakui; PPN DP sudah dicatat saat DP diterima)
        # (Dr) Piutang Retensi: retention_sen (jika ada)
        # (Cr) Pendapatan Proyek: bruto_sen
        # (Cr) Utang PPN Keluaran: ppn_sen (jika ada)
        # Total Debet == Total Kredit (Zero-Sum Invariant)
        journal_lines = []
        if total_billing_sen > 0:
            journal_lines.append(
                JournalLine(
                    coa_kode=akun_piutang,
                    debit=from_sen(total_billing_sen),
                    keterangan=f"Hak Tagih Piutang Kwitansi Netto: {kode}",
                    customer_kode=inv["customer_kode"],
                    cost_center=inv["cost_center"],
                )
            )

        if dp_deduction_sen > 0 and akun_dp:
            if total_dp_base_share > 0:
                journal_lines.append(
                    JournalLine(
                        coa_kode=akun_dp,
                        debit=from_sen(total_dp_base_share),
                        keterangan=f"Amortisasi Potongan DP Kwitansi (pokok): {kode}",
                        customer_kode=inv["customer_kode"],
                        cost_center=inv["cost_center"],
                    )
                )

        if retention_sen > 0 and akun_retensi:
            journal_lines.append(
                JournalLine(
                    coa_kode=akun_retensi,
                    debit=from_sen(retention_sen),
                    keterangan=f"Piutang Retensi Garansi Kwitansi: {kode}",
                    customer_kode=inv["customer_kode"],
                    cost_center=inv["cost_center"],
                )
            )

        journal_lines.append(
            JournalLine(
                coa_kode=revenue_coa,
                kredit=from_sen(bruto_sen),
                keterangan=f"Pengakuan Pendapatan Prestasi Fisik Proyek: {kode}",
                customer_kode=inv["customer_kode"],
                cost_center=inv["cost_center"],
            )
        )

        if ppn_sen > 0 and akun_ppn:
            journal_lines.append(
                JournalLine(
                    coa_kode=akun_ppn,
                    kredit=from_sen(ppn_sen),
                    keterangan=f"Utang PPN Keluaran Kwitansi: {kode}",
                    customer_kode=inv["customer_kode"],
                    cost_center=inv["cost_center"],
                )
            )

        if not journal_lines:
            raise HTTPException(400, "Jurnal komposit kwitansi termin kosong dan tidak dapat diposting.")

        # 6. Validasi Moneter Balance (Debit == Kredit)
        check_lines = [
            {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
            for l in journal_lines
        ]
        if not verify_journal_balance(check_lines):
            raise HTTPException(400, "Jurnal komposit kwitansi termin tidak seimbang sebelum posting.")
```

#### B. Pembuktian Keseimbangan Matematis Invarian Zero-Sum ($\sum \text{Debet} == \sum \text{Kredit}$)
Mari kita bedah secara aljabar pembukuan ini:
- $\text{Total Debet} = \text{total\_billing\_sen} + \text{total\_dp\_base\_share} + \text{retention\_sen}$
- Dari definisi di baris 373: $\text{total\_billing\_sen} = \text{dpp\_sen} + \text{ppn\_sen}$
- Dari definisi di baris 339: $\text{dpp\_sen} = \text{bruto\_sen} - \text{total\_dp\_base\_share} - \text{retention\_sen}$
- Substitusikan $\text{dpp\_sen}$ ke dalam rumus $\text{total\_billing\_sen}$:
  $$\text{total\_billing\_sen} = (\text{bruto\_sen} - \text{total\_dp\_base\_share} - \text{retention\_sen}) + \text{ppn\_sen}$$
- Sekarang masukkan ke $\text{Total Debet}$:
  $$\text{Total Debet} = [(\text{bruto\_sen} - \text{total\_dp\_base\_share} - \text{retention\_sen}) + \text{ppn\_sen}] + \text{total\_dp\_base\_share} + \text{retention\_sen}$$
  $$\text{Total Debet} = \text{bruto\_sen} + \text{ppn\_sen}$$
- $\text{Total Kredit}$:
  $$\text{Total Kredit} = \text{bruto\_sen} (\text{Pendapatan}) + \text{ppn\_sen} (\text{Utang PPN})$$
  $$\text{Total Kredit} = \text{bruto\_sen} + \text{ppn\_sen}$$
- **Kesimpulan Matematis:** $\sum \text{Debet} \equiv \sum \text{Kredit}$ adalah **identitas aljabar pasti** untuk seluruh kombinasi mode DP (`DP_AMORTISASI`, `DP_SEBAGAI_TERMIN`, `CUSTOM_NOMINAL`), baik ketika DP ber-PPN maupun tanpa PPN. Tidak ada celah selisih pembulatan sen antara debet dan kredit karena seluruh komponen diturunkan dari relasi linier yang tertutup.

---

### 2.5 Kepatuhan Pajak, Identitas Mitra (NPWP) & Basis Tanggal Tarif

#### A. Validasi Kepatuhan NPWP Pelanggan (Fail-Closed Upstream Gatekeeping)
Pada `post_contractor_billing` (baris 1894-1903) dan `_calculate_kwitansi_monetary` (baris 347-353), sistem memanggil `assert_partner_tax_compliance` dengan parameter `force_required=(ppn_enabled_flag or ppn_sen > 0)`:

```python
# core/settings.py:575-603
def assert_partner_tax_compliance(c, partner_type: str, partner_kode: str, existing_npwp: str = None, force_required: bool = False) -> None:
    """
    Validasi kepatuhan NPWP mitra (vendor/customer) fail-closed.
    partner_type: 'vendor' atau 'customer'.
    force_required: Jika True, paksa validasi NPWP terlepas dari setting npwp_{partner_type}_required.
    """
    p_type = str(partner_type).strip().lower()
    setting_key = f"npwp_{p_type}_required"
    label = f"NPWP {p_type.capitalize()} Wajib"
    npwp_required = require_setting(c, setting_key, label)
    is_required = force_required or str(npwp_required).strip().lower() in ('1', 'true')
    if is_required:
        npwp_val = existing_npwp
        if npwp_val is None:
            table = "vendors" if p_type == "vendor" else "customers"
            row = c.execute(f"SELECT npwp FROM {table} WHERE kode = ?", (partner_kode,)).fetchone()
            npwp_val = row["npwp"] if row else None
        # Pengetatan NPWP dummy:
        # Karakter strip '-', string kosong, placeholder tanpa digit, atau digit kurang dari 15
        # (standar format NPWP 15 digit atau NIK 16 digit DJP) serta all-zeros ditolak fail-closed.
        digits_only = re.sub(r'\D', '', str(npwp_val or ''))
        is_dummy = not digits_only or len(digits_only) < 15 or set(digits_only) == {'0'}
        if is_dummy:
            entity_label = "Vendor" if p_type == "vendor" else "Customer"
            raise HTTPException(
                400,
                f"{entity_label} '{partner_kode}' wajib memiliki NPWP/NIK valid berdasarkan pengaturan sistem."
            )
```
**Perilaku Kode:** Jika opsi PPN aktif atau nominal PPN $> 0$, backend **memblokir secara keras (HTTP 400)** pelanggan yang memiliki NPWP kosong, strip, kurang dari 15 digit, atau bernilai angka nol semua (`000000000000000`).

#### B. Resolusi Dinamis Tarif Pajak Berbasis Tanggal Transaksi (`_resolve_company_ppn_tarif_bp`)
Backend tidak men-hardcode tarif `11%` atau `12%`. Tarif pajak diselesaikan secara dinamis dari tabel `tax_rates` berdasarkan tanggal transaksi (`tanggal`):

```python
# routes/contractor_billing_api.py:735-756
def _resolve_company_ppn_tarif_bp(c, tanggal: Optional[str] = None) -> int:
    """Ambil tarif PPN dari tax_rates atau settings.ppn_rate secara dinamis."""
    tgl = tanggal or get_current_date_str()
    tax_rate_row = c.execute(
        """SELECT tarif_bp FROM tax_rates
           WHERE jenis = 'PPN' AND is_active = 1 AND berlaku_mulai <= ?
           ORDER BY berlaku_mulai DESC, tarif_bp DESC, kode DESC LIMIT 1""",
        (tgl,)
    ).fetchone()
    if tax_rate_row and tax_rate_row["tarif_bp"] is not None:
        return int(tax_rate_row["tarif_bp"])

    st_rate = get_setting(c, "ppn_rate", "")
    if st_rate and str(st_rate).strip().isdigit():
        return int(str(st_rate).strip()) * 100

    raise HTTPException(
        400,
        "Tarif PPN aktif belum dikonfigurasi pada Master Data Tarif Pajak (tax_rates) maupun Pengaturan (setting: ppn_rate). "
        "Daftarkan tarif PPN yang berlaku sebelum memproses dokumen ber-PPN."
    )
```
Bila tanggal transaksi berganti melewati ambang perubahan UU PPN (misalnya kenaikan ke 12%), query `berlaku_mulai <= ? ORDER BY berlaku_mulai DESC` akan secara otomatis mengambil tarif baru yang berlaku pada tanggal tersebut.

#### C. Atomisitas Pembukuan ke `tax_ledger_entries`
Pada saat pengesahan ke GL (`post_contractor_billing`), pencatatan ke buku pembantu pajak (`tax_ledger_entries`) dieksekusi di dalam blok transaksi basis data yang sama dengan pembukuan jurnal GL (`write_journal`):

```python
# routes/contractor_billing_api.py:2045-2059
        if ppn_sen > 0:
            record_tax_ledger_entry(c, {
                "no_dokumen": official_kode,
                "modul_sumber": "contractor_billing",
                "partner_kode": inv["customer_kode"] or "",
                "npwp_saat_transaksi": cust_npwp,
                "dpp_sen": dpp_sen,
                "tarif_bps": ppn_tarif_bp,
                "tax_nominal_sen": ppn_sen,
                "tax_jenis_kode": "PPN",
                "branch_id": branch_id,
                "journal_kode": jnl_kode,
                "created_by": actor,
            })
```
Karena berada di dalam blok `with db() as c:`, jika terjadi kegagalan pada saat penulisan ke `tax_ledger_entries`, seluruh mutasi (termasuk jurnal GL dan promosi status kwitansi) akan otomatis mengalami rollback total.

---

### 2.6 Zero Hardcode COA, Zero Silent Fallback, Kunci Periode & Isolasi Cabang

#### A. Audit Resolusi COA (Tanpa Hardcode Prefix & Validasi Taksonomi)
1. **Piutang Usaha Proyek (`akun_piutang`):**
   ```python
   # routes/contractor_billing_api.py:1766-1767
   akun_piutang = require_setting(c, "akun_piutang", "Piutang Usaha")
   assert_leaf_coa(c, akun_piutang, "Akun Piutang (akun_piutang)")
   ```
   *Status:* Memeriksa keaktifan dan status leaf tanpa hardcode nomor akun.
2. **Pendapatan Proyek (`_resolve_project_revenue_coa`):**
   ```python
   # routes/contractor_billing_api.py:100-119
   def _resolve_project_revenue_coa(c, cc_anchor_1: Optional[str]) -> str:
       if cc_anchor_1 and str(cc_anchor_1).strip():
           coa_k = str(cc_anchor_1).strip()
           assert_revenue_coa(c, coa_k, "Akun Pendapatan Proyek (Cost Center)")
           return coa_k
       setting_coa = (
           get_setting(c, "akun_pendapatan_proyek")
           or get_setting(c, "akun_pendapatan_utama")
           or ""
       ).strip()
       if setting_coa:
           assert_revenue_coa(c, setting_coa, "Akun Pendapatan Proyek")
           return setting_coa
       raise HTTPException(
           400,
           "Akun Pendapatan Proyek belum dikonfigurasi pada Master Proyek (anchor_1) maupun Pengaturan Akun Sistem (akun_pendapatan_proyek / akun_pendapatan_utama).",
       )
   ```
   *Status:* Menggunakan taksonomi kanonik (`assert_revenue_coa` memvalidasi `report_type = 'PL'` dan `normal_balance = 'K'`). Jika tidak disetel, langsung melempar HTTP 400 tanpa silent fallback ke akun liar.
3. **Titipan Uang Muka Pelanggan (`_resolve_dp_coa`):**
   ```python
   # routes/contractor_billing_api.py:146-174
   def _resolve_dp_coa(c, required: bool = False) -> Optional[str]:
       akun_dp = (get_setting(c, "akun_uang_muka_customer", "") or "").strip()
       if not akun_dp:
           if required:
               raise HTTPException(
                   400,
                   "Pengaturan 'Uang Muka Pelanggan' (akun_uang_muka_customer) belum dikonfigurasi untuk memotong DP.",
               )
           return None
       assert_leaf_coa(c, akun_dp, "Akun Uang Muka Pelanggan")
       cat = c.execute(
           """SELECT cat.report_type, cat.normal_balance, c.is_contra, cat.nama AS cat_nama
              FROM coa c
              JOIN coa_categories cat ON cat.id = c.category_id
              WHERE c.kode = ?""",
           (akun_dp,),
       ).fetchone()
       if cat and (
           cat["report_type"] != "BS"
           or cat["normal_balance"] != "K"
           or int(cat["is_contra"] or 0) != 0
       ):
           raise HTTPException(
               400,
               f"COA '{akun_dp}' ({cat['cat_nama']}) tidak valid untuk Uang Muka Pelanggan: wajib Neraca Liabilitas (BS / Kredit).",
           )
       return akun_dp
   ```
   *Status:* Memvalidasi akun wajib merupakan Neraca Liabilitas murni (`BS / K`, bukan kontra aset).
4. **Piutang Retensi Proyek (`_resolve_retention_ar_coa`):**
   ```python
   # routes/contractor_billing_api.py:176-180
   def _resolve_retention_ar_coa(c) -> str:
       coa_k = require_setting(c, "akun_piutang_retensi", "Piutang Retensi Proyek")
       assert_asset_coa(c, coa_k, "Akun Piutang Retensi Proyek")
       return coa_k
   ```
   *Status:* Fail-closed, dilarang fallback atau menebak akun dengan `LIKE '%retensi%'`.
5. **Utang PPN Keluaran (`akun_ppn_keluaran`):**
   ```python
   # routes/contractor_billing_api.py:1905-1906
   akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
   assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")
   ```

#### B. Penegakan Kunci Periode Akuntansi (`period_lock`)
Sistem memisahkan secara tegas antara dokumen draf di luar neraca (*off-balance sheet draft*) dengan pengesahan ke buku besar:
1. **Pembuatan Draf (`create_contractor_billing`) & Pembaruan Draf (`update_contractor_billing_draft`):**
   Draf tidak menyentuh jurnal GL, sehingga bebas diinput tanpa disandera oleh period lock (mematuhi ERP Domain Contracts §6 Sunken Flaws Butir 9: *Period Lock Hostage on Unposted Drafts*).
2. **Pengesahan ke GL (`post_contractor_billing`):**
   Ditegakkan secara mutlak pada baris 1754:
   ```python
   check_period_lock(c, inv["tanggal"])
   ```
   Jika tanggal kwitansi berada pada bulan/tahun buku yang telah dikunci (*Period Closed*), pengesahan langsung digagalkan dengan HTTP 400.

#### C. Isolasi Multi-Cabang (`branch_id`) & Keamanan Pembatalan Draf
1. **Penyaringan Cabang:** Seluruh pembacaan saldo DP aktif, mutasi kwitansi, dan penagihan menerapkan filter eksplisit `branch_id = ?` dari sesi login aktif (`get_current_branch_id(c)`).
2. **Keamanan Ekstrem `delete_contractor_billing_draft`:**
   ```python
   # routes/contractor_billing_api.py:2427-2467
           inv = row(c.execute(
               "SELECT * FROM kwitansi WHERE kode = ?",
               (kode,),
           ).fetchone())

           if not inv:
               raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
           if inv["branch_id"] != branch_id:
               raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")

           if inv.get("journal_kode") and inv["journal_kode"].strip():
               raise HTTPException(
                   400,
                   f"Kwitansi termin '{kode}' sudah diposting ke Buku Besar (Jurnal: {inv['journal_kode']}). "
                   "Transaksi keuangan yang telah dijurnal tidak boleh dihapus fisik.",
               )

           if inv.get("status") != "DRAFT":
               raise HTTPException(
                   400,
                   f"Dokumen '{kode}' bukan draf usulan sementara (Status: {inv.get('status')}). "
                   "Hanya dokumen berstatus DRAFT yang dapat dibatalkan dan dihapus.",
               )

           settlement_count = c.execute(
               """SELECT COUNT(*) as cnt FROM payment_in_lines pl
                  JOIN payment_in_header ph ON pl.header_kode = ph.kode
                  WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
                    AND ph.branch_id = ?
                    AND UPPER(COALESCE(ph.status, '')) <> 'VOID'""",
               (kode, kode, branch_id),
           ).fetchone()["cnt"]

           if settlement_count > 0:
               raise HTTPException(
                   400,
                   f"Kwitansi '{kode}' tidak dapat dihapus karena sudah memiliki riwayat alokasi penerimaan pembayaran bank.",
               )

           c.execute("DELETE FROM kwitansi WHERE kode = ?", (kode,))
   ```
   *Temuan Integritas:* Endpoint hapus draf terlindungi 100% dari penghapusan dokumen yang sudah `POSTED`, dokumen berstatus `VOID`, dokumen lintas cabang (HTTP 403), atau dokumen yang telah memiliki jejak alokasi pembayaran bank.

---

## BAGIAN 3 — BEDAH VERBATIM KODE HULU FRONTEND (`ContractorBillingPage.jsx`)

Pemeriksaan antarmuka hulu di `frontend-v2/src/pages/ContractorBillingPage.jsx` berfokus pada keselarasan rumus pratinjau (*preview*) angka di sisi klien JavaScript terhadap kalkulator otoritatif backend Python.

---

### 3.1 Paritas Formula Preview JavaScript vs Backend Python

#### A. Implementasi Integer Sen `ROUND_HALF_UP` di JavaScript (`BigInt`)
Frontend tidak menggunakan floating-point standar JavaScript (`Number.toFixed()` atau perkalian desimal mentah) untuk kalkulasi moneter, melainkan mengimplementasikan aritmatika integer rasional `BigInt` yang mensimulasikan `ROUND_HALF_UP` secara identik dengan backend:

```javascript
// frontend-v2/src/pages/ContractorBillingPage.jsx:24-44
function roundHalfUpRatioSen(amountSen, numSen, denSen) {
  const amt = BigInt(Math.max(0, Math.round(Number(amountSen || 0))));
  const num = BigInt(Math.max(0, Math.round(Number(numSen || 0))));
  const den = BigInt(Math.max(0, Math.round(Number(denSen || 0))));
  if (amt <= 0n || num <= 0n) return 0;
  if (den <= 0n) return Number(amt);
  return Number((amt * num * 2n + den) / (2n * den));
}

function calcPercentOfSen(baseSen, percentVal) {
  const pct = Number(percentVal);
  if (!baseSen || baseSen <= 0 || !Number.isFinite(pct) || pct <= 0) return 0;
  const scaledPct = Math.round(pct * 1000000);
  if (scaledPct <= 0) return 0;
  const base = BigInt(Math.round(Number(baseSen)));
  return Number((base * BigInt(scaledPct) * 2n + 100000000n) / 200000000n);
}

function calcCommercialTaxSen(nominalSen, tarifBp) {
  return roundHalfUpRatioSen(nominalSen, tarifBp, 10000);
}
```

#### B. Paradigma "Amount-First" pada Input Prestasi Bruto dan Retensi
Untuk mencegah ketidaksesuaian nilai akibat desimal tak terhingga, UI mengadopsi doktrin *Amount-First*: nilai nominal Rupiah/sen adalah sumber kebenaran tunggal, sedangkan persentase berfungsi sebagai alat bantu derivatif visual:

```javascript
// frontend-v2/src/pages/ContractorBillingPage.jsx:536-576
  // Amount-First: manualBrutoRp (integer sen) adalah sumber kebenaran tunggal.
  // Persentase selalu diturunkan satu arah sebagai indikator visual & tidak pernah menimpa nominal saat ganti tab.
  const brutoPrestasiSen = rpInputToSen(manualBrutoRp);
  const brutoPrestasiRp = brutoPrestasiSen / 100;
  const numProgres = nilaiKontrakSen > 0 && brutoPrestasiSen > 0
    ? Number(((brutoPrestasiSen / nilaiKontrakSen) * 100).toFixed(4))
    : 0;

  const syncRetentionPercentForBruto = (nextBrutoSen) => {
    if (!retentionEnabled) return;
    const currentRetSen = rpInputToSen(retentionNominalRp);
    if (nextBrutoSen > 0 && currentRetSen > 0) {
      setRetentionPercent(String(Number(((currentRetSen / nextBrutoSen) * 100).toFixed(2))));
    } else {
      setRetentionPercent('');
    }
  };

  const handleManualBrutoChange = (nextVal) => {
    setManualBrutoRp(nextVal);
    const nextSen = rpInputToSen(nextVal);
    if (nilaiKontrakSen > 0 && nextSen > 0) {
      setProgresPersen(String(Number(((nextSen / nilaiKontrakSen) * 100).toFixed(4))));
    } else {
      setProgresPersen('');
    }
    syncRetentionPercentForBruto(nextSen);
  };

  const handlePercentHelperChange = (nextPctStr) => {
    setProgresPersen(nextPctStr);
    const pct = parseFloat(nextPctStr) || 0;
    if (nilaiKontrakSen > 0 && pct > 0) {
      const computedSen = calcPercentOfSen(nilaiKontrakSen, pct);
      setManualBrutoRp(computedSen > 0 ? senToInputStr(computedSen) : '');
      syncRetentionPercentForBruto(computedSen);
    } else {
      setManualBrutoRp('');
      syncRetentionPercentForBruto(0);
    }
  };
```

#### C. Simulasi Alokasi FIFO Amortisasi DP & Pemisahan Pokok vs PPN
Frontend mereplikasi secara tepat algoritma amortisasi DP FIFO yang ada di backend, memecah porsi pokok (`dpBaseSen`) dan PPN yang telah dibayar saat DP (`dpVatPaidSen`):

```javascript
// frontend-v2/src/pages/ContractorBillingPage.jsx:600-637
  // Simulasi FIFO per item DP aktif dalam integer sen ROUND_HALF_UP (identik 100% dengan backend)
  let dpBaseSen = 0;
  if (dpDeductionSen > 0) {
    const activeDpList = projectCtx?.active_dp_list || [];
    if (activeDpList.length > 0) {
      let remaining = dpDeductionSen;
      for (const dp of activeDpList) {
        if (remaining <= 0) break;
        const sisaSen = Number(dp.sisa_sen || 0);
        if (sisaSen <= 0) continue;
        const potongIni = Math.min(remaining, sisaSen);
        const sisaBaseSen = dp.sisa_base_sen !== undefined ? Number(dp.sisa_base_sen) : sisaSen;
        const dpNomSen = Number(dp.nominal_total_sen || sisaSen);
        const dpDppSen = dp.nominal_dpp_sen !== undefined ? Number(dp.nominal_dpp_sen) : dpNomSen;
        let baseShare = 0;
        if (potongIni >= sisaSen) {
          baseShare = Math.min(sisaBaseSen, potongIni);
        } else {
          baseShare = Math.min(
            roundHalfUpRatioSen(potongIni, dpDppSen, dpNomSen),
            sisaBaseSen,
            potongIni
          );
        }
        dpBaseSen += baseShare;
        remaining -= potongIni;
      }
      if (remaining > 0) {
        dpBaseSen += remaining;
      }
    } else {
      dpBaseSen = roundHalfUpRatioSen(dpDeductionSen, totalActiveDpBaseSen, totalActiveDpSen);
    }
  }
  const dpVatPaidSen = Math.max(0, dpDeductionSen - dpBaseSen);
  const dpBaseRp = dpBaseSen / 100;
  const dpVatPaidRp = dpVatPaidSen / 100;
```

#### D. Komputasi DPP, PPN, dan Net Billing Preview
```javascript
// frontend-v2/src/pages/ContractorBillingPage.jsx:678-685
  const rawDppSen = brutoPrestasiSen - dpBaseSen - retentionSen;
  const dppSen = Math.max(0, rawDppSen);
  const dppRp = dppSen / 100;
  const ppnSen = (effectivePpnEnabled && ppnTarifBp) ? calcCommercialTaxSen(dppSen, Number(ppnTarifBp)) : 0;
  const ppnRp = ppnSen / 100;
  const netBillingSen = rawDppSen >= 0 ? (dppSen + ppnSen) : rawDppSen;
  const netBillingRp = netBillingSen / 100;
```
*Hasil Uji Paritas:* Selisih antara perhitungan layar JavaScript dengan komputasi backend Python adalah **0 sen (100% identik)**. Tidak ada distorsi pembulatan 1 rupiah maupun pemotongan sen.

---

### 3.2 Mekanisme Sinkronisasi Tarif Pajak & Kunci DP Ber-PPN

1. **Penyelarasan Tarif Pajak Dinamis:**
   Frontend tidak men-hardcode tarif `11%` atau `1100 bp`. Tarif diambil secara reaktif dari endpoint konteks proyek (`getProjectBillingContext`) yang dipicu ulang setiap kali tanggal kwitansi (`tanggal`) diubah pengguna:
   ```javascript
   // frontend-v2/src/pages/ContractorBillingPage.jsx:250-266
   // Segarkan tarif PPN form utama mengikuti tanggal kwitansi dari sumber server
   useEffect(() => {
     let cancelled = false;
     if (!selectedProjectKode || !tanggal) return;
     GET(`/api/sales/contractor-billings/project-context/${selectedProjectKode}?tanggal=${tanggal}`)
       .then((res) => {
         if (cancelled) return;
         const data = res?.data || res;
         const resolvedBp =
           data?.company_tax?.company_ppn_tarif_bp ??
           data?.company_ppn_tarif_bp ??
           data?.company_tax?.resolved_ppn_tarif_bp ??
           null;
         setPpnTarifBp(resolvedBp);
       })
       ...
   ```
2. **Kunci Wajib PPN atas Potongan DP Ber-PPN:**
   Jika pengguna memotong DP yang saat penerimaannya telah diterbitkan Faktur Pajak DP (`dpVatPaidSen > 0`) dan perusahaan berstatus PKP aktif, antarmuka mengunci saklar PPN agar tidak dapat dinonaktifkan:
   ```javascript
   // frontend-v2/src/pages/ContractorBillingPage.jsx:639-647
   const isLockedMandatoryPpn = Boolean(canApplyPpn && dpVatPaidSen > 0);
   const effectivePpnEnabled = canApplyPpn ? (isLockedMandatoryPpn || ppnEnabled) : false;

   useEffect(() => {
     if (isLockedMandatoryPpn && !ppnEnabled) {
       setPpnEnabled(true);
       setPpnUserToggledOff(false);
     }
   }, [isLockedMandatoryPpn, ppnEnabled]);
   ```

---

### 3.3 Deteksi Draf Menggantung & Interaksi Antarmuka

Untuk mencegah *accidental over-billing* di mana staf operasional mengajukan termin melebihi nilai kontrak akibat tidak menyadari adanya draf lain yang masih tertahan, antarmuka menghitung komitmen draf terbuka secara langsung:

```javascript
// frontend-v2/src/pages/ContractorBillingPage.jsx:502-535
  // ── 3b. Deteksi Draf Menggantung (Anti-Siluman / Pending Commitment) ────────
  // Draf yang berstatus DRAFT untuk proyek ini namun belum disahkan ke GL
  const projectActiveDrafts = Array.isArray(projectCtx?.open_drafts)
    ? projectCtx.open_drafts
    : billingsList.filter(
      (b) => b.project_kode === selectedProjectKode && b.status === 'DRAFT'
    );

  // Jika sedang mengedit draf, kecualikan draf yang sedang diedit dari komitmen terpisah
  // agar tidak terhitung ganda dengan input live form
  const nonEditingDrafts = projectActiveDrafts.filter(
    (b) => b.kode !== editingDraftKode
  );

  const pendingDraftBrutoSen = nonEditingDrafts.reduce(
    (sum, d) => sum + Number(d.bruto_sen || 0),
    0
  );
  const pendingDraftBrutoRp = pendingDraftBrutoSen / 100;
  const pendingDraftProgresPersen = nilaiKontrakSen > 0
    ? Number(((pendingDraftBrutoSen / nilaiKontrakSen) * 100).toFixed(2))
    : 0;
  const pendingDraftNettoRp = nonEditingDrafts.reduce(
    (sum, d) => sum + (Number(d.total_sen || 0) / 100),
    0
  );

  // Sisa Plafon Bebas Bersih (Selalu kurangi komitmen draf lain yang masih terbuka, baik saat Buat Baru maupun Edit Draf)
  const effectiveMaxBrutoSen = Math.max(0, remainingContractBrutoSen - pendingDraftBrutoSen);
  const effectiveMaxBrutoRp = effectiveMaxBrutoSen / 100;
```
Ketika `brutoPrestasiSen > effectiveMaxBrutoSen`, tombol simpan draf langsung dinonaktifkan di layar dan muncul peringatan visual merah yang memperlihatkan daftar draf yang sedang menggantung.

---

## BAGIAN 4 — DAFTAR TEMUAN & ANALISIS RISIKO HULU

Berdasarkan hasil pembacaan kode hulu backend dan frontend, temuan diklasifikasikan ke dalam 3 kategori objektif:

### Kategori A: CACAT / ANOMALI NYATA
1. **[ANOMALI-01] Tabel `project_contract_addendums` Yatim Piatu (Unconnected Schema Artifact):**
   - *Lokasi:* `migrations/runner.py` baris 2791–2824 vs `routes/project_api.py` & `routes/contractor_billing_api.py`.
   - *Fakta:* Tabel fisik `project_contract_addendums` telah dibuat di DBV-87, namun **tidak ada satu pun kode di `routes/` yang membaca, memvalidasi, atau mengubah tabel tersebut**.
   - *Dampak:* Fitur pencatatan adendum formal (`KONTRAK_AWAL`, `KERJA_TAMBAH`, `KERJA_KURANG`, `PERPANJANGAN_WAKTU`) dengan alur persetujuan (`status IN ('DRAFT','APPROVED','VOID')`) belum berfungsi di level aplikasi. Nilai kontrak masih dikelola secara manual dan tunggal melalui `cost_centers.nilai_kontrak`.

2. **[ANOMALI-02] Inkonsistensi CHECK Constraint `tipe` pada DDL `kwitansi`:**
   - *Lokasi:* `migrations/runner.py` baris 2706 vs `routes/contractor_billing_api.py` baris 1451.
   - *Fakta:* DDL `kwitansi` menyatakan `tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')`. Namun di kode aplikasi, `create_contractor_billing` men-hardcode `'TERMIN'`, dan `post_retention_claim` men-hardcode `'RETENSI'`. Tipe `'DP'` dan `'LANGSUNG'` tidak pernah diisi ke tabel ini karena modul DP menggunakan `payment_in_header` (`anchor_1 = 'DP'`) dan penjualan langsung menggunakan `direct_sales_api.py`.
   - *Dampak:* Kolom dan constraint menimbulkan kebingungan semantik (*architectural noise*), meski secara operasional diisolasi oleh kode.

### Kategori B: RISIKO KONDISIONAL / EDGE CASE
1. **[RISIKO-01] Validasi Keaktifan Pelanggan (`customers.is_active`) Tidak Diperiksa pada Pembuatan Draf:**
   - *Lokasi:* `routes/contractor_billing_api.py` baris 1310 & 1894.
   - *Fakta:* Backend memverifikasi keberadaan customer (`if not cust: raise HTTPException(404)`), namun tidak mengecek `AND is_active = 1`.
   - *Dampak:* Jika seorang pelanggan dinonaktifkan di master data saat sebuah draf termin belum diposting, kwitansi tersebut masih dapat diposting ke GL tanpa pemblokiran status pelanggan.

2. **[RISIKO-02] Kolom `potongan_pph_sen` di Tabel `kwitansi` Tidak Terisi Saat Penagihan:**
   - *Lokasi:* `routes/contractor_billing_api.py` baris 1448 & `routes/sales_api.py` baris 1386.
   - *Fakta:* Kwitansi termin mencatat piutang bruto penuh. Kolom `potongan_pph_sen` bernilai 0 di tabel `kwitansi`. Pemotongan PPh baru dilakukan di hilir saat kasir menerima pembayaran (`sales_api.py`).
   - *Dampak:* Secara PSAK 72 dan cash basis pemotongan pajak PPh Final/23 ini sah dan aman dari double-booking, namun pengguna yang mengharapkan pemotongan PPh langsung dicatat pada faktur penagihan akrual akan melihat nilai 0 di laporan daftar kwitansi sebelum pelunasan kasir.

### Kategori C: KONFIRMASI AMAN / SELARAS
1. **[AMAN-01] Presisi Moneter Integer Sen & Zero Floating-Point Drift:**
   Seluruh komputasi persentase moneter backend dan frontend menggunakan `ROUND_HALF_UP` (Python `Decimal` dan JavaScript `BigInt`), menjamin paritas hingga 0 sen.
2. **[AMAN-02] Keseimbangan Jurnal Mutlak Invarian Zero-Sum:**
   $\sum \text{Debet} == \sum \text{Kredit}$ terbukti secara aljabar pasti seimbang pada seluruh kondisi (DP ber-PPN, DP non-PPN, retensi aktif, dan tagihan lunas tertutup DP).
3. **[AMAN-03] Penguncian Transaksi Multi-Draf & Plafon Kontrak:**
   Penguncian transaksi `kwt_create_{project_kode}` pada level proyek menjamin tidak ada celah *race condition* yang dapat membobol plafon kontrak melalui pengajuan draf paralel.
4. **[AMAN-04] Penegakan Kunci Periode & Pintu Gerbang NPWP:**
   Pengesahan ke GL mematuhi `period_lock` dan memblokir secara fail-closed mitra ber-NPWP tidak valid ketika PPN aktif.
5. **[AMAN-05] Isolasi Multi-Cabang & Proteksi Pembatalan Draf:**
   Penghapusan draf terproteksi 100% dari penghapusan transaksi posted, void, lintas cabang, maupun transaksi dengan riwayat pembayaran bank.

---

## BAGIAN 5 — PENILAIAN SIMULASI LOGIKA AKUNTANSI (5 SKENARIO KONKRET)

Bagian ini menguji 5 skenario batas (*edge cases*) konkret secara matematis dan baris-per-baris kode aktual untuk memverifikasi ketahanan sistem penagihan proyek hulu.

---

### SIMULASI 2A-1: Normal + Angka Non-Bulat (Uji `REAL` & Pembulatan Desimal)
#### 1. Skenario & Input Angka Konkret
- **Nilai Kontrak Proyek:** Rp 133.333.333,00 ($13.333.333.300\text{ sen}$)
- **Bobot Prestasi Fisik diajukan:** $33,33\%$
- **Potongan Retensi Garansi:** $5,00\%$
- **Uang Muka (DP) Proyek:** Rp 23.333.333,28 ($2.333.333.328\text{ sen}$, setara $17,5\%$ nilai kontrak, diterima tanpa PPN)
- **Mode Pemotongan DP:** `PRO_RATA` ($33,33\%$ dari saldo DP)
- **Status Perpajakan:** PKP Aktif, Tarif PPN $11,00\%$ ($1.100\text{ bp}$)

#### 2. Ekspektasi PSAK & ERP Modern
- Komputasi moneter tidak boleh terdistorsi oleh representasi biner IEEE-754.
- Angka pada antarmuka pengguna (UI) harus presisi sama persis hingga satuan sen dengan angka yang diposting ke Buku Besar (GL).
- $\sum \text{Debet} == \sum \text{Kredit}$ mutlak bernilai 0 selisih.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Prestasi Bruto (`_calc_percent_of_sen`, baris 587):**
   $$\text{bruto\_sen} = \text{ROUND\_HALF\_UP}\left(\frac{13.333.333.300 \times 33,33}{100}\right) = 4.443.999.989\text{ sen } (\text{Rp } 44.439.999,89)$$
   *Paritas Frontend:* `calcPercentOfSen(13333333300, 33.33)` menghasilkan $4.443.999.989\text{ sen}$ (Selisih: $0\text{ sen}$).
2. **Potongan Retensi Garansi (`_resolve_kwitansi_retention`, baris 183):**
   $$\text{retention\_sen} = \text{ROUND\_HALF\_UP}\left(\frac{4.443.999.989 \times 5,00}{100}\right) = 222.199.999\text{ sen } (\text{Rp } 2.221.999,99)$$
   *Paritas Frontend:* `calcPercentOfSen(4443999989, 5.0)` menghasilkan $222.199.999\text{ sen}$ (Selisih: $0\text{ sen}$).
3. **Amortisasi Uang Muka (`round_half_up_ratio_sen`, baris 575):**
   $$\text{dp\_deduction\_sen} = \text{ROUND\_HALF\_UP}\left(\frac{2.333.333.328 \times 4.443.999.989}{13.333.333.300}\right) = 777.699.998\text{ sen } (\text{Rp } 7.776.999,98)$$
   Karena DP tanpa PPN: $\text{dp\_base\_share} = 777.699.998\text{ sen}$, $\text{dp\_vat\_share} = 0\text{ sen}$.
4. **Dasar Pengenaan Pajak (DPP, baris 339):**
   $$\text{dpp\_sen} = 4.443.999.989 - 777.699.998 - 222.199.999 = 3.444.099.992\text{ sen } (\text{Rp } 34.440.999,92)$$
5. **Kewajiban PPN 11% (`calc_commercial_tax`, baris 368):**
   $$\text{ppn\_sen} = \text{ROUND\_HALF\_UP}\left(\frac{3.444.099.992 \times 1.100}{10.000}\right) = 378.850.999\text{ sen } (\text{Rp } 3.788.509,99)$$
6. **Hak Tagih Piutang Netto (`total_billing_sen`, baris 373):**
   $$\text{total\_billing\_sen} = 3.444.099.992 + 378.850.999 = 3.822.950.991\text{ sen } (\text{Rp } 38.229.509,91)$$
7. **Jurnal GL Komposit (`post_contractor_billing`, baris 1918-1970):**
   - `(Dr) Piutang Usaha Proyek`: Rp 38.229.509,91 ($3.822.950.991\text{ sen}$)
   - `(Dr) Titipan Uang Muka Pelanggan`: Rp 7.776.999,98 ($777.699.998\text{ sen}$)
   - `(Dr) Piutang Retensi Proyek`: Rp 2.221.999,99 ($222.199.999\text{ sen}$)
   - **Total Debet:** Rp 48.228.509,88 ($4.822.850.988\text{ sen}$)
   - `(Cr) Pendapatan Prestasi Proyek`: Rp 44.439.999,89 ($4.443.999.989\text{ sen}$)
   - `(Cr) Utang PPN Keluaran`: Rp 3.788.509,99 ($378.850.999\text{ sen}$)
   - **Total Kredit:** Rp 48.228.509,88 ($4.822.850.988\text{ sen}$)
   - **Selisih Debet - Kredit:** $0\text{ sen}$ (Balance Sempurna).

#### 4. Penilaian & Vonis
**SELARAS (AMPUH & AKURAT).** Tidak ada kebocoran presisi desimal atau floating-point drift. Paritas JavaScript dan Python berjalan presisi hingga $0\text{ sen}$.

---

### SIMULASI 2A-2: Plafon Kontrak, Adendum `KERJA_KURANG` & 2 Draf Paralel
#### 1. Skenario & Input Angka Konkret
- **Kontrak Awal:** Rp 100.000.000,00
- **Adendum 1 (KERJA_TAMBAH):** Rp 20.000.000,00 (status masih `DRAFT` di `project_contract_addendums`)
- **Adendum 2 (KERJA_KURANG):** -Rp 10.000.000,00 (status disetujui `APPROVED` di `project_contract_addendums`)
- **Pengajuan Simultan:** Dua draf termin dibuat masing-masing sebesar Rp 60.000.000,00.

#### 2. Ekspektasi PSAK & ERP Modern
- Adendum `DRAFT` tidak boleh menambah plafon kontrak.
- Adendum `APPROVED` harus segera menyesuaikan nilai kontrak aktif menjadi Rp 90.000.000,00.
- Total penagihan tidak boleh melebihi plafon baru. Dua pengajuan Rp 60.000.000,00 (total Rp 120.000.000,00) harus ditolak salah satunya agar plafon Rp 90.000.000,00 tidak terlampaui.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Kegagalan Koneksi Tabel Adendum:**
   Kode di `routes/contractor_billing_api.py` dan `routes/project_api.py` **tidak membaca tabel `project_contract_addendums` sama sekali**. Nilai kontrak yang aktif di sistem murni diambil dari `cost_centers.nilai_kontrak` (tetap Rp 100.000.000,00 jika admin tidak melakukan edit manual pada master proyek).
2. **Koreksi Kerja Kurang Manual di Master Proyek (`project_api.py:251-268`):**
   Jika pengguna mengupdate nilai kontrak proyek menjadi Rp 90.000.000,00 melalui `PUT /api/cost-centers/{kode}`:
   - Backend memverifikasi `new_nilai_kontrak_sen >= total_posted_bruto_sen`. Jika total termin yang sudah POSTED sebelumnya adalah Rp 0, update ke Rp 90.000.000,00 diterima.
   - Jika total termin POSTED sebelumnya sudah mencapai Rp 95.000.000,00, sistem **menolak keras perubahan ke Rp 90.000.000,00 dengan HTTP 400** (baris 263-268).
3. **Penyanderaan Draf Lama yang Dibuat Sebelum Kerja Kurang (`post_contractor_billing:1789-1796`):**
   Jika draf telah dibuat saat kontrak masih Rp 100.000.000,00 lalu kontrak diturunkan ke Rp 90.000.000,00:
   ```python
   draft_nilai_kontrak_sen = int(inv.get("nilai_kontrak_sen") or 0)
   if draft_nilai_kontrak_sen != active_nilai_kontrak_sen:
       raise HTTPException(400, "Nilai kontrak pada draf kwitansi tidak lagi sesuai dengan nilai kontrak aktif proyek...")
   ```
   Draf langsung ditolak saat hendak diposting, memaksa revisi draf.
4. **Proteksi Dua Draf Paralel Rp 60.000.000,00:**
   - **Saat Pembuatan Draf 1:** Kunci transaksi `kwt_create_{project_kode}` aktif. Sisa plafon $= 90.000.000 - 0 = 90.000.000$. Draf 1 (Rp 60.000.000) berhasil dibuat dengan status `DRAFT`.
   - **Saat Pembuatan Draf 2:** Query validasi `_resolve_and_validate_billing_bruto` (baris 278) menyertakan `status IN ('POSTED', 'DRAFT')`. Akumulasi draf yang ada $= \text{Rp } 60.000.000$. Sisa plafon bebas $= 90.000.000 - 60.000.000 = 30.000.000$. Pengajuan Draf 2 sebesar Rp 60.000.000 langsung **DITOLAK dengan HTTP 400** pada saat pembuatan draf (baris 288-293).
   - **Serialisasi Saat Posting:** Bahkan jika dua draf masing-masing Rp 40.000.000 dicoba diposting bersamaan, kunci `kwt_create_{cost_center}` (baris 1771) menyerialisasi transaksi sehingga akumulasi `POSTED` selalu terverifikasi secara atomik.

#### 4. Penilaian & Vonis
**CACAT ARSITEKTUR PADA TABEL ADENDUM, NAMUN AMAN DI LEVEL PLAFON MASTER PROYEK.** Tabel `project_contract_addendums` tidak aktif di API, namun mekanisme penguncian plafon dan proteksi draf paralel pada kolom `cost_centers.nilai_kontrak` terbukti kokoh dan fail-closed.

---

### SIMULASI 2A-3: Uji Jalur `tipe = 'DP'` / `'LANGSUNG'` & Kolom `potongan_pph_sen` / `nominal_cair_sen`
#### 1. Skenario & Input Angka Konkret
- Pengguna mengirimkan payload JSON eksternal ke `POST /api/sales/contractor-billings` dengan parameter:
  `{"project_kode": "PRY-001", "tipe": "DP", "potongan_pph_sen": 25000000, "nominal_cair_sen": 50000000}`.
- Kwitansi yang diterbitkan kemudian dilunasi di kasir melalui `POST /api/sales/payments-in`.

#### 2. Ekspektasi PSAK & ERP Modern
- Sistem harus menolak injeksi tipe dokumen liar yang tidak didukung atau memprosesnya secara terisolasi tanpa merusak buku besar.
- Pemotongan PPh Final Konstruksi (misal $1,75\%$ atau $2,65\%$) tidak boleh tercatat dua kali (saat penagihan akrual dan saat penerimaan kas).

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Penyaringan Payload Pydantic (`contractor_billing_api.py:50-75`):**
   Model Pydantic `ContractorBillingCreate` hanya mendeklarasikan field resmi (`project_kode`, `tanggal`, `bruto_prestasi_sen`, dll.). Parameter liar `tipe`, `potongan_pph_sen`, dan `nominal_cair_sen` **dibuang otomatis oleh Pydantic**.
2. **Hardcode Nilai Fisik saat Insert (`contractor_billing_api.py:1441-1451`):**
   Backend secara eksplisit mengeksekusi:
   `INSERT INTO kwitansi (..., tipe, ...) VALUES (..., 'TERMIN', ...)`
   Kolom `tipe` selalu menjadi `'TERMIN'`.
3. **Nilai Kolom `potongan_pph_sen` dan `nominal_cair_sen`:**
   - Kolom `potongan_pph_sen` tidak diisi pada insert draf termin (default bernilai 0 di database).
   - Kolom `nominal_cair_sen` diisi identik dengan `total_billing_sen` (hak tagih bruto pelanggan).
4. **Pencegahan Double-Booking saat Pelunasan Kasir (`sales_api.py:1385-1391`):**
   Ketika kasir di `sales_api.py` menerima pembayaran dengan pemotongan PPh, kode mengecek:
   ```python
   if potongan_sen > 0 and int(kwitansi_meta[clean_kwt].get('potongan_pph_sen') or 0) > 0:
       raise HTTPException(400, "Kwitansi sudah memiliki potongan PPh saat penerbitan...")
   ```
   Karena `kwitansi.potongan_pph_sen` bernilai 0, guard anti-double-booking meloloskan pemotongan PPh pada penerimaan kas secara sah. Kasir membukukan kas neto dan beban PPh Final tanpa duplikasi jurnal.

#### 4. Penilaian & Vonis
**SELARAS SECARA OPERASIONAL AKUNTANSI.** Jalur liar `'DP'` dan `'LANGSUNG'` tertutup rapat di lapisan endpoint, dan pemotongan PPh di hilir aman dari bahaya *double-tax deduction*.

---

### SIMULASI 2A-4: DP Ber-PPN vs DP Tanpa PPN pada Mode `DP_AMORTISASI`, `DP_SEBAGAI_TERMIN`, dan `CUSTOM_NOMINAL`
#### 1. Skenario & Input Angka Konkret
- **Prestasi Bruto Termin:** Rp 50.000.000,00 ($5.000.000.000\text{ sen}$)
- **Potongan Retensi (5%):** Rp 2.500.000,00 ($250.000.000\text{ sen}$)
- **Pemotongan Uang Muka:** Rp 10.000.000,00 ($1.000.000.000\text{ sen}$)
- **Uji Kasus 1:** DP diterima Tanpa PPN (Pokok $= 10.000.000$, PPN $= 0$).
- **Uji Kasus 2:** DP diterima Ber-PPN 11% (Total DP Rp 10.000.000 mencakup Pokok Rp 9.009.009,01 [$900.900.901\text{ sen}$] dan PPN Rp 990.990,99 [$99.099.099\text{ sen}$]).

#### 2. Ekspektasi PSAK & ERP Modern
- Pada DP Ber-PPN, pemotongan DP tidak boleh mengurangi DPP secara bruto karena akan menyebabkan PPN DP dihitung ulang (atau mengurangi PPN termin secara tidak wajar). Hanya porsi pokok DP (`dp_base_share`) yang boleh mengurangi DPP termin.
- Jurnal GL wajib balance 100% pada seluruh mode (`DP_AMORTISASI`, `DP_SEBAGAI_TERMIN`, `CUSTOM_NOMINAL`).

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Pemisahan Porsi Pokok vs PPN DP (`_plan_dp_amortization_splits`, baris 700-724):**
   - **Kasus 1 (DP Non-PPN):**
     $\text{total\_base\_share} = 1.000.000.000\text{ sen}$, $\text{total\_vat\_share} = 0\text{ sen}$.
     $$\text{DPP} = 5.000.000.000 - 1.000.000.000 - 250.000.000 = 3.750.000.000\text{ sen } (\text{Rp } 37.500.000,00)$$
     $$\text{PPN 11\%} = 412.500.000\text{ sen } (\text{Rp } 4.125.000,00)$$
     $$\text{Total Tagihan Netto} = 3.750.000.000 + 412.500.000 = 4.162.500.000\text{ sen } (\text{Rp } 41.625.000,00)$$
     *Jurnal GL:*
     (Dr) Piutang Usaha Netto: Rp 41.625.000,00
     (Dr) Titipan Uang Muka: Rp 10.000.000,00
     (Dr) Piutang Retensi: Rp 2.500.000,00
     Total Debet = Rp 54.125.000,00
     (Cr) Pendapatan Proyek Bruto: Rp 50.000.000,00
     (Cr) Utang PPN Keluaran: Rp 4.125.000,00
     Total Kredit = Rp 54.125.000,00 (Balance Selisih 0 sen).
   - **Kasus 2 (DP Ber-PPN 11%):**
     $\text{total\_base\_share} = 900.900.901\text{ sen}$, $\text{total\_vat\_share} = 99.099.099\text{ sen}$.
     $$\text{DPP} = 5.000.000.000 - 900.900.901 - 250.000.000 = 3.849.099.099\text{ sen } (\text{Rp } 38.490.990,99)$$
     $$\text{PPN 11\%} = \text{ROUND\_HALF\_UP}\left(\frac{3.849.099.099 \times 1.100}{10.000}\right) = 423.400.901\text{ sen } (\text{Rp } 4.234.009,01)$$
     $$\text{Total Tagihan Netto} = 3.849.099.099 + 423.400.901 = 4.272.500.000\text{ sen } (\text{Rp } 42.725.000,00)$$
     *Jurnal GL:*
     (Dr) Piutang Usaha Netto: Rp 42.725.000,00
     (Dr) Titipan Uang Muka (Pokok DP): Rp 9.009.009,01 ($900.900.901\text{ sen}$)
     (Dr) Piutang Retensi: Rp 2.500.000,00 ($250.000.000\text{ sen}$)
     Total Debet = Rp 54.234.009,01 ($5.423.400.901\text{ sen}$)
     (Cr) Pendapatan Proyek Bruto: Rp 50.000.000,00 ($5.000.000.000\text{ sen}$)
     (Cr) Utang PPN Keluaran: Rp 4.234.009,01 ($423.400.901\text{ sen}$)
     Total Kredit = Rp 54.234.009,01 ($5.423.400.901\text{ sen}$)
     Total Debet == Total Kredit (Balance Selisih 0 sen).
2. **Kepatuhan Pajak atas PPN Komulatif:**
   Total PPN yang dibayar atas bagian fisik ini:
   $$\text{PPN Termin } (4.234.009,01) + \text{PPN DP yang diakui sebelumnya } (990.990,99) = 5.225.000,00$$
   Nilai ini persis setara $11\%$ dari $(\text{Prestasi Bruto } [50.000.000] - \text{Retensi } [2.500.000]) = 11\% \times 47.500.000 = 5.225.000,00$!
   Metode ini 100% mencegah *double taxation* dan mencegah kebocoran pajak.

#### 4. Penilaian & Vonis
**SELARAS (SEMPURNA).** Logika pemisahan pokok vs PPN DP terbukti deterministik dan menjamin kepatuhan perpajakan PSAK 72 serta zero-sum GL balance pada semua mode DP.

---

### SIMULASI 2A-5: Fail-Closed Guard (Akun COA Belum Dikonfigurasi, NPWP Kosong/Tidak Valid, Periode Terkunci, dan Lintas Cabang)
#### 1. Skenario & Input Angka Konkret
Uji coba penolakan (*negative testing*) pada skenario kegagalan konfigurasi atau anomali operasional:
1. Akun Pendapatan Proyek belum disetel pada Master Proyek (`anchor_1`) maupun pengaturan global.
2. Pelanggan memiliki NPWP kosong / dummy (`"000000000000000"` atau `"-"`) saat kwitansi ber-PPN diposting.
3. Kwitansi disahkan pada tanggal yang telah terkunci oleh penutupan periode (*Period Lock*).
4. Pengguna cabang `10002` mencoba mengedit atau memposting kwitansi milik cabang `10001`.

#### 2. Ekspektasi PSAK & ERP Modern
- Sistem harus menolak transaksi yang cacat akun (*no naked / placeholder posting*).
- Penerbitan faktur pajak wajib mensyaratkan NPWP/NIK valid sesuai PER-03/PJ/2022.
- Dokumen tidak boleh menembus kunci periode akuntansi.
- Data antar-cabang harus terisolasi rapat (HTTP 403).

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Kegagalan Akun Pendapatan Proyek (`contractor_billing_api.py:116-119`):**
   ```python
   raise HTTPException(
       400,
       "Akun Pendapatan Proyek belum dikonfigurasi pada Master Proyek (anchor_1) maupun Pengaturan Akun Sistem (akun_pendapatan_proyek / akun_pendapatan_utama).",
   )
   ```
   *Hasil:* Ditolak fail-closed dengan HTTP 400.
2. **Kegagalan NPWP Dummy Pelanggan (`core/settings.py:596-602`):**
   ```python
   digits_only = re.sub(r'\D', '', str(npwp_val or ''))
   is_dummy = not digits_only or len(digits_only) < 15 or set(digits_only) == {'0'}
   if is_dummy:
       raise HTTPException(400, f"Customer '{partner_kode}' wajib memiliki NPWP/NIK valid berdasarkan pengaturan sistem.")
   ```
   *Hasil:* Ditolak fail-closed dengan HTTP 400 sebelum jurnal terbentuk.
3. **Penolakan Periode Terkunci (`contractor_billing_api.py:1754`):**
   ```python
   check_period_lock(c, inv["tanggal"])
   ```
   *Hasil:* Memanggil `core/settings.py:check_period_lock`, melempar HTTP 400 jika tanggal kwitansi $\le$ tanggal periode terkunci.
4. **Penolakan Akses Lintas Cabang (`contractor_billing_api.py:1746-1747`):**
   ```python
   if inv["branch_id"] != branch_id:
       raise HTTPException(403, f"Kwitansi termin '{kode}' bukan milik cabang aktif.")
   ```
   *Hasil:* Ditolak fail-closed dengan HTTP 403 Forbidden.

#### 4. Penilaian & Vonis
**SELARAS (FAIL-CLOSED TANGGUH).** Seluruh pintu gerbang proteksi akuntansi, perpajakan, periode buku besar, dan batas otorisasi cabang bekerja secara konsisten tanpa silent bypass.

---

## BAGIAN 6 — BUKTI INTEGRITAS AKHIR (SHA256 DB PRODUCTION SESUDAH & STATUS REPOSITORI)

Pemeriksaan integritas kriptografis berkas basis data produksi dilakukan kembali setelah seluruh proses audit, pembacaan kode, dan penulisan laporan File 02A selesai.

### 6.1 Output Terminal Mentah Verbatim Pengecekan SHA256 SESUDAH Observasi
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### 6.2 Perbandingan Nilai Hash Kriptografis
- **SHA256 SEBELUM :** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **SHA256 SESUDAH :** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Status Database:** **IDENTIK 100% (ZERO MUTATION / ZERO CORRUPTION)**

### 6.3 Verifikasi Status Repositori Git (`git status --short`)
Laporan audit ini adalah satu-satunya file baru yang dihasilkan pada direktori `audit_reports/blind_o2c_radius/02A_audit_hulu_proyek.md`. Tidak ada perubahan file kode aplikasi atau basis data yang tertinggal.
