# MASTER WORKPLAN & SELF-BRIEF: REFACTOR FISKAL PPH 21 (PMK 168) & ERGONOMI GAJI KANTOR

* **Tanggal Dokumen:** 12 November 2026
* **Target Modul:** `M-004` / `PAY-01` (Penggajian Staf Kantor)
* **Domain:** `PAY` (Payroll)
* **Status:** Siap Dieksekusi pada Sesi Baru (*Chat Baru*)

---

## 1. LATAR BELAKANG & HASIL KONSULTASI ARSITEKTUR

Berdasarkan investigasi kode fisik dan verifikasi *Read-Only* pada database produksi aktif (`dbx/coffee - REMBRANDT.db`), berikut adalah kesepakatan final perbaikan:

1. **REFACTOR A (DIBATALKAN / REJECTED BY DESIGN):**
   * Gaji Pokok staf bulanan adalah hak kontraktual tetap dan **TIDAK DIPORSIKAN / TIDAK DIKALIKAN HARI KERJA**.
   * Jika staf tidak hadir, pemotongan otomatis terjadi pada tunjangan kehadiran harian (Uang Makan & Transportasi menjadi Rp 0).
   * Jika ada pemotongan akibat sanksi mangkir/alpa pada Gaji Pokok, operator HR memasukkannya secara manual ke kolom `pot_lain` (Potongan Lain-lain).
   * Keputusan: **Mempertahankan Gaji Pokok tetap utuh tanpa membuat rumus prorata otomatis** (menghindari penambahan DDL/kompleksitas database).

2. **REFACTOR B (DISETUJUI — KEPATUHAN FISKAL PMK 168/2023):**
   * Memperbaiki rumus Bruto Pajak di backend agar premi asuransi yang dibayarkan oleh pemberi kerja (BPJS Kesehatan 4%, JKK, JKM) diakumulasikan ke dasar pengenaan PPh 21 (`bruto_pph_sen`).
   * Menjadikan sistem 100% *compliant* dan kebal audit Ditjen Pajak saat saklar pemotong PPh 21 diaktifkan.

3. **REFACTOR C (DISETUJUI — ERGONOMI ANTARMUKA UI FRONTEND):**
   * Menata ulang hierarki kolom pada tabel input gaji kantor di `frontend-v2/src/pages/GajiKantorPage.jsx`.
   * Memisahkan secara tegas antara **Pendapatan Tetap Bulanan** vs **Tunjangan Kehadiran Harian**.
   * Menghilangkan *false-alarm* (peringatan oranye dan popup blocking `0 hari kerja`) untuk karyawan yang memang tidak memiliki tunjangan harian atau berstatus tunjangan mingguan (seperti Siswanto).

---

## 2. PRE-TASK DECLARATION & SCHEMA CHECK

* **Modul:** `M-004` / `PAY-01`
* **Domain:** `PAY`
* **DB Tables Terdampak:**
  * `gaji_header` & `gaji_lines`
  * `payroll_bpjs_results` & `payroll_pph21_results`
* **Cross-Domain:** Tidak
* **DDL Fisik Acuan (`migrations/runner.py`):**
```sql
CREATE TABLE IF NOT EXISTS gaji_header (
    kode       TEXT PRIMARY KEY NOT NULL,
    periode    TEXT NOT NULL,
    tanggal    TEXT NOT NULL,
    keterangan TEXT DEFAULT '',
    status     TEXT DEFAULT 'Posted',
    payment_status      TEXT DEFAULT 'Unpaid',
    journal_ref_posting_kode TEXT DEFAULT NULL,
    journal_ref_payment_kode TEXT DEFAULT NULL,
    anchor_1            TEXT DEFAULT NULL,
    anchor_2            TEXT DEFAULT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT DEFAULT 'system',
    branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)
);

CREATE TABLE IF NOT EXISTS gaji_lines (
    header_kode    TEXT NOT NULL REFERENCES gaji_header(kode) ON DELETE RESTRICT,
    id             INTEGER NOT NULL,
    employee_kode  TEXT NOT NULL REFERENCES employees(kode)   ON DELETE RESTRICT,
    gaji_pokok     INTEGER DEFAULT 0,
    tunj_jabatan   INTEGER DEFAULT 0,
    tunj_makan     INTEGER DEFAULT 0,
    tunj_transport INTEGER DEFAULT 0,
    lembur         INTEGER DEFAULT 0,
    tunj_lain      INTEGER DEFAULT 0,
    pot_bpjs_kes   INTEGER DEFAULT 0,
    pot_bpjs_tk    INTEGER DEFAULT 0,
    pot_pph21      INTEGER DEFAULT 0,
    pot_kasbon     INTEGER DEFAULT 0,
    pot_lain       INTEGER DEFAULT 0,
    hari_kerja     REAL DEFAULT 0,
    PRIMARY KEY (header_kode, id)
);
```

---

## 3. SPESIFIKASI TEKNIS REFACTOR B (PMK 168 / PPH 21 ENGINE)

### A. File Target & Lokasi
* **File:** `payroll/domain/payroll_orchestrator.py`
* **Fungsi:** `calculate_all` (sekitar baris 105–135)
* **Status Berkas:** Tercatat di `00_SYSTEMATRIBUT/frozen_list.txt`. Memerlukan perintah buka kunci sebelum diedit.

### B. Analisis Masalah Verbatim
Pada [payroll_orchestrator.py:105-125](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/payroll_orchestrator.py#L105-L125):
```python
    bpjs_result  = calculate_bpjs(
        c,
        bruto_bpjs_sen=bruto_bpjs_sen,
        ikut_bpjs_kes=ikut_bpjs_kes,
        ikut_bpjs_tk=ikut_bpjs_tk,
        kelas_risiko_jkk=kelas_risiko_jkk,
        tanggal=tanggal,
        mtd_bruto_before_sen=mtd_bruto_bpjs_before_sen,
    )

    pph21_result = calculate_pph21(
        c,
        jenis_pegawai=jenis_pegawai,
        source_type=source_type,
        bruto_pph_sen=bruto_pph_sen,  # <-- CACAT: bruto_pph_sen HANYA kas tunjangan, belum ditambah premi asuransi perusahaan
        status_ptkp=status_ptkp,
        npwp_ada=npwp_ada,
        ...
```

### C. Solusi Bedah Presisi (Surgical Implementation)
Sesuai **PMK 168/2023 Pasal 5 ayat (2)**:
Premi BPJS Kesehatan (4%), JKK, dan JKM yang dibayarkan oleh pemberi kerja diperlakukan sebagai **Penghasilan Bruto Karyawan** untuk dasar perhitungan PPh 21 (Iuran JHT dan JP pemberi kerja dikecualikan).

```python
    bpjs_result  = calculate_bpjs(
        c,
        bruto_bpjs_sen=bruto_bpjs_sen,
        ikut_bpjs_kes=ikut_bpjs_kes,
        ikut_bpjs_tk=ikut_bpjs_tk,
        kelas_risiko_jkk=kelas_risiko_jkk,
        tanggal=tanggal,
        mtd_bruto_before_sen=mtd_bruto_bpjs_before_sen,
    )

    # [PMK 168/2023] Premi asuransi pemberi kerja penambah Bruto PPh 21:
    premi_er_pph_sen = (
        bpjs_result.get("pot_bpjs_kes_er_sen", 0) +
        bpjs_result.get("pot_bpjs_tk_jkk_er_sen", 0) +
        bpjs_result.get("pot_bpjs_tk_jkm_er_sen", 0)
    )
    final_bruto_pph_sen = bruto_pph_sen + premi_er_pph_sen

    pph21_result = calculate_pph21(
        c,
        jenis_pegawai=jenis_pegawai,
        source_type=source_type,
        bruto_pph_sen=final_bruto_pph_sen,
        status_ptkp=status_ptkp,
        npwp_ada=npwp_ada,
        tanggal=tanggal,
        masa_terakhir=masa_terakhir,
        jumlah_hari_pajak=jumlah_hari_pajak,
        ytd_bruto_before_sen=ytd_bruto_before_sen,
        ytd_tax_paid_before_sen=ytd_tax_paid_before_sen,
        mtd_bruto_before_sen=mtd_bruto_pph_before_sen,
        mtd_tax_paid_before_sen=mtd_tax_paid_before_sen,
        bpjs_ee_setahun_sen=(
            bpjs_ee_setahun_sen
            + bpjs_result.get("pot_bpjs_tk_jht_sen", 0)
            + bpjs_result.get("pot_bpjs_tk_jp_sen", 0)
        ),
        masa_pajak_count=masa_pajak_count,
    )
```
* **Kompabilitas Audit Hash:** Pastikan `pph21_hash_payload["bruto_pph_sen"]` dan metadata `pph21_result["current_bruto_sen"]` menggunakan `final_bruto_pph_sen`.
* **Zero Negative Impact:** Jika karyawan tidak ikut BPJS (`ikut_bpjs = 0`), maka `premi_er_pph_sen = 0` (nilai bruto tidak berubah). Jika perusahaan berstatus non-pemotong (`status_pemotong_pph21 = 0`), PPh 21 tetap dinolkan.

---

## 4. SPESIFIKASI TEKNIS REFACTOR C (ERGONOMI UI GAJIKANTORPAGE)

### A. File Target & Lokasi
* **File:** `frontend-v2/src/pages/GajiKantorPage.jsx`
* **Status Berkas:** Tercatat di `00_SYSTEMATRIBUT/frozen_list.txt`.

### B. Masalah Antarmuka Verbatim
1. **Penyatuan Header Membingungkan (Lines 847–849):**
   Grup kolom 2 diberi label `"2. Kehadiran & Pendapatan Tetap"` dan menaruh `Hari Kerja` di sebelah kiri `Gaji Pokok`.
   Ini menimbulkan kesan keliru seolah-olah Gaji Pokok dihitung dari Hari Kerja.
2. **False-Alarm Peringatan 0 Hari Kerja (Lines 376–380 & 734–738):**
   ```javascript
   const zeroHK = activeLines.filter(l => parseFloat(l.hari_kerja || 0) === 0);
   if (zeroHK.length > 0 && status === 'Posted') {
       if (!window.confirm(`${zeroHK.length} karyawan aktif masih memiliki hari kerja = 0:\n...\nLanjutkan posting?`)) return;
   }
   ```
   Karyawan seperti Siswanto yang berstatus `BULANAN_TUNJANGAN_MINGGUAN` (tunjangan makan/trans Rp 0 di form bulanan) tetap dianggap "belum diisi absensi" dan disorot warna oranye.

### C. Solusi Restrukturisasi Ergonomis
1. **Pemisahan Header Menjadi 6 Grup Jelas:**
   * **Grup 1: Identitas** (`Nama Staf / Jabatan`).
   * **Grup 2: Pendapatan Tetap Bulanan** (`Gaji Pokok`, `Tunj. Jabatan`) $\rightarrow$ Label tegas, tanpa kolom hari kerja.
   * **Grup 3: Kehadiran & Tunjangan Harian** (`Hari Kerja ✎`, `Makan/Hr`, `Trans/Hr`) $\rightarrow$ Hari kerja ditaruh berdampingan langsung dengan Uang Makan & Transport yang dikalikannya.
   * **Grup 4: Lembur & Tunjangan Lain** (`Lembur`, `Tunj. Lain`).
   * **Grup 5: Potongan** (`Kasbon`, `Pot. Lain / Alpa`).
   * **Grup 6: THP** (`Total THP`).
2. **Kondisional Peringatan Absensi Cerdas:**
   * Filter karyawan yang wajib diperingatkan hari kerja hanyalah karyawan yang memiliki tunjangan harian (`tunj_makan_standar > 0` atau `tunj_transport_standar > 0`) DAN bukan skema mingguan.
   * Untuk karyawan tanpa tunjangan harian (seperti Siswanto), kotak hari kerja 0 ditampilkan normal tanpa border oranye dan tidak memicu konfirmasi pop-up saat posting.

---

## 5. RANGKAIAN UJI VERIFIKASI SEBELUM SIGN-OFF

Setelah perubahan dieksekusi pada sesi baru, agen wajib menjalankan uji regresi:
1. `py -m pytest tests/test_payroll_put_void_guard_task8.py -v` (Integritas status Draft/Posted/Void).
2. `py -m pytest tests/test_payroll_tax_report.py tests/test_owner_payroll_summary.py tests/test_payroll_task9_hardening.py -v` (Integritas kalkulasi PPh 21 dan BPJS).
3. `npm run build --prefix frontend-v2` (Verifikasi sintaks dan kompilasi Vite antarmuka).

---

## 6. CARA MEMULAI DI CHAT BARU
Di jendela obrolan baru, cukup ketikkan perintah:
> *"Laksanakan perbaikan sesuai brief docs/2026-11-12_SELFBRIEF_REFACTOR_PAYROLL_B_DAN_C.md"*

