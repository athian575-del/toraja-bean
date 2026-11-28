# LAPORAN SIGN-OFF RESMI: REFACTOR FISKAL PPH 21 (PMK 168) & PENYEMPURNAAN ERGONOMI GAJI KANTOR

* **Tanggal:** 12 November 2026
* **Modul:** `M-004` / `PAY-01` (Penggajian Staf Kantor) & Domain Statutori Pajak
* **Status:** SELESAI & TERVERIFIKASI PENUH (100% Regression Passed)

---

## 1. ALASAN & LATAR BELAKANG

1. **Kepatuhan Pajak PMK 168/2023 (Fiskal Compliance):**
   * Sebelumnya, perhitungan PPh 21 pada `payroll/domain/payroll_orchestrator.py` hanya menghitung penghasilan bruto dari kas langsung (gaji pokok, tunjangan tunai, lembur).
   * Berdasarkan **PMK 168/2023 Pasal 5 ayat (2)** dan UU PPh, premi asuransi yang dibayarkan oleh pemberi kerja (BPJS Kesehatan 4%, Jaminan Kecelakaan Kerja/JKK, dan Jaminan Kematian/JKM) adalah objek pajak bagi pegawai dan wajib diakumulasikan ke dalam Bruto PPh 21. Tanpa ini, sistem berisiko kurang potong saat diperiksa oleh fiskus DJP.

2. **Sinkronisasi Periode & Tanggal Pengakuan Utang (Setup Form):**
   * Di form `view === 'setup'`, ketika pengguna memilih `Periode Penggajian` (misal `2026-09`), tanggal pengakuan utang tidak ikut tersinkronisasi dan tertinggal di tanggal hari ini (`today()`), yang menyebabkan jurnal akrual terposting pada bulan cut-off buku besar yang keliru.

3. **Restrukturisasi Hierarki Kolom & Eliminasi False-Alarm Absensi:**
   * Di antarmuka tabel `GajiKantorPage.jsx`, kolom `Hari Kerja` sebelumnya disandingkan tepat di sebelah kiri `Gaji Pokok` di bawah label grup `"2. Kehadiran & Pendapatan Tetap"`. Ini menimbulkan persepsi keliru seolah-olah Gaji Pokok staf bulanan dihitung dari hari kerja.
   * Staf dengan skema tunjangan mingguan proyek (seperti Siswanto ber-`anchor_1 = BULANAN_TUNJANGAN_MINGGUAN`) atau staf tanpa tunjangan harian disorot dengan border oranye saat `Hari Kerja = 0` dan memicu pop-up konfirmasi blocking saat posting, padahal hari kerja di form bulanan tidak mempengaruhi nominal mereka sama sekali.

---

## 2. LOGIKA SISTEM & BISNIS

1. **Logika Statutori PMK 168/2023 (Self-Adapting):**
   * Mesin `payroll_orchestrator.py` mengeksekusi `calculate_bpjs` terlebih dahulu.
   * Premi asuransi pemberi kerja (`pot_bpjs_kes_er_sen`, `pot_bpjs_tk_jkk_er_sen`, `pot_bpjs_tk_jkm_er_sen`) diambil dari hasil perhitungan dinamis yang merujuk tabel DDL `tax_rates` via tanggal transaksi.
   * Nilai premi ini ditambahkan ke `bruto_pph_sen` menjadi `final_bruto_pph_sen` sebelum memanggil `calculate_pph21`.
   * **Integritas Dinamis:** Jika karyawan tidak ikut BPJS (`ikut_bpjs = 0`), nilai premi adalah 0 sen sehingga Bruto PPh 21 tetap murni gaji kas. Jika perusahaan non-pemotong (`status_pemotong_pph21 = '0'`), PPh 21 tetap dinolkan.

2. **Logika Ergonomi & Non-Destructive Auto-Fill:**
   * Saat `form.periode` dipilih, sistem otomatis menyetel tanggal default ke `${periode}-25` (standar cut-off penggajian di Indonesia) dan keterangan ke `Gaji Bulan [Bulan Tahun]` (format bahasa Indonesia ramah pengguna).
   * Sedia tombol cepat 1-klik: `[Tgl 25]`, `[Akhir Bulan]`, dan `[Hari Ini]`.
   * Jika pengguna sengaja mengetik keterangan/tanggal kustom, sistem mempertahankan teks pengguna (*non-destructive guard*).

3. **Logika Pemisahan 6 Kelompok Kolom Tabel:**
   * Kelompok 2: **Pendapatan Tetap Bulanan** (`Gaji Pokok`, `Tunj. Jabatan`) $\rightarrow$ tegas sebagai upah bulanan utuh tanpa faktor pengali hari kerja.
   * Kelompok 3: **Kehadiran & Tunjangan Harian** (`Hari Kerja ✎`, `Makan/Hr`, `Trans/Hr`) $\rightarrow$ input hari kerja ditaruh berdampingan langsung dengan tunjangan yang dikalikannya.
   * Peringatan absensi hanya diaktifkan jika `hasDailyAllowance` bernilai benar (memiliki tarif tunjangan harian $> 0$ dan bukan skema mingguan).

---

## 3. PERBANDINGAN KODE (OLD VS NEW)

### A. Backend: Akumulasi Premi Pemberi Kerja ke Bruto PPh 21
**File:** [payroll/domain/payroll_orchestrator.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/payroll_orchestrator.py)

#### KODE LAMA (CACAT: Premi BPJS Kantor Tidak Menambah Dasar Pajak)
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
        bruto_pph_sen=bruto_pph_sen,  # <-- Cacat: hanya kas tunjangan langsung
        status_ptkp=status_ptkp,
        npwp_ada=npwp_ada,
        tanggal=tanggal,
        ...
```

#### KODE BARU (AMAN: Patuh Penuh PMK 168/2023)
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

    pph21_hash_payload = {
        "bruto_pph_sen":         final_bruto_pph_sen,
        "hash_version":          "pph21_v1",
        ...
    }

    pph21_result = calculate_pph21(
        c,
        jenis_pegawai=jenis_pegawai,
        source_type=source_type,
        bruto_pph_sen=final_bruto_pph_sen,
        status_ptkp=status_ptkp,
        npwp_ada=npwp_ada,
        tanggal=tanggal,
        ...
    )
```

---

### B. Frontend: Restrukturisasi Header & Eliminasi False-Alarm Absensi
**File:** [frontend-v2/src/pages/GajiKantorPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GajiKantorPage.jsx)

#### KODE LAMA (CACAT: Hari Kerja Bercampur dengan Gapok & False Alarm Siswanto)
```jsx
// 1. Header bercampur:
<th colSpan={5}>2. Kehadiran & Pendapatan Tetap</th>
// Tier 2:
<th>Hari Kerja ✎</th>
<th>Gaji Pokok ✎</th>
<th>Tunj. Jabatan ✎</th>

// 2. Validasi buta (menuduh Siswanto belum absen):
const zeroHK = activeLines.filter(l => parseFloat(l.hari_kerja || 0) === 0);
if (zeroHK.length > 0 && status === 'Posted') {
  if (!window.confirm(`${zeroHK.length} karyawan aktif masih memiliki hari kerja = 0:\n...\nLanjutkan?`)) return;
}
```

#### KODE BARU (AMAN: Pemisahan Tegas & Peringatan Kontekstual)
```jsx
// 1. Header terpisah tegas menjadi 6 kelompok:
<th colSpan={2}>2. Pendapatan Tetap Bulanan</th>
<th colSpan={3}>3. Kehadiran & Tunjangan Harian</th>
// Tier 2:
<th>Gaji Pokok ✎</th>
<th>Tunj. Jabatan ✎</th>
<th>Hari Kerja ✎</th>
<th>Makan/Hr ✎</th>
<th>Trans/Hr ✎</th>

// 2. Validasi cerdas (hanya untuk staf yang memiliki tunjangan harian):
const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
const hasDailyAllowance = (parseFloat(l.tunj_makan_standar || 0) > 0 || parseFloat(l.tunj_transport_standar || 0) > 0) && !isWeeklyAllowance;
const isZeroHK = hasDailyAllowance && hk === 0;

const zeroHK = activeLines.filter(l => {
  const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
  const hasDailyAllowance = (parseFloat(l.tunj_makan_standar || 0) > 0 || parseFloat(l.tunj_transport_standar || 0) > 0) && !isWeeklyAllowance;
  return hasDailyAllowance && parseFloat(l.hari_kerja || 0) === 0;
});
if (zeroHK.length > 0 && status === 'Posted') {
  if (!window.confirm(`${zeroHK.length} karyawan aktif dengan tunjangan harian masih memiliki hari kerja = 0:\n...\nLanjutkan posting?`)) return;
}
```

---

### C. Frontend: Sinkronisasi Periode & Inisialisasi Otomatis Formulir Setup
**File:** [frontend-v2/src/pages/GajiKantorPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GajiKantorPage.jsx)

#### KODE LAMA (CACAT: Tanggal & Keterangan Statis Tertinggal di Hari Ini)
```jsx
// Nilai form awal tidak sinkron dengan periode yang dipilih:
const [form, setForm] = useState({
  periode: today().slice(0, 7),
  tanggal: today(), // <-- Cacat: selalu hari ini, tidak mengikuti periode
  keterangan: '',
  // ...
});

// Handler periode hanya mengubah field periode tanpa memperbarui tanggal/keterangan:
const handlePeriodeChange = (e) => {
  setForm({ ...form, periode: e.target.value });
};
```

#### KODE BARU (AMAN: Auto-Populate Cerdas & Guard Non-Destructive)
```jsx
// Helper pembentukan nilai default cut-off:
const getDefaultPayrollValues = (periodStr) => {
  if (!periodStr || !/^\d{4}-\d{2}$/.test(periodStr)) {
    return { defaultDate: today(), defaultKet: '' };
  }
  const [y, m] = periodStr.split('-');
  const monthNames = [
    'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
    'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
  ];
  const monthName = monthNames[parseInt(m, 10) - 1] || m;
  const defaultKet = `Gaji Bulan ${monthName} ${y}`;
  const defaultDate = `${periodStr}-25`;
  return { defaultDate, defaultKet };
};

// Handler perubahan periode sinkron otomatis dengan deteksi override manual:
const handlePeriodeChange = (newPeriod) => {
  const currentDefaults = getDefaultPayrollValues(form.periode);
  const nextDefaults = getDefaultPayrollValues(newPeriod);

  // Non-destructive check: hanya ubah jika user belum mengetik kustom
  const isDateUntouched = !form.tanggal || form.tanggal === currentDefaults.defaultDate;
  const isKetUntouched = !form.keterangan || form.keterangan === currentDefaults.defaultKet;

  setForm(prev => ({
    ...prev,
    periode: newPeriod,
    tanggal: isDateUntouched ? nextDefaults.defaultDate : prev.tanggal,
    keterangan: isKetUntouched ? nextDefaults.defaultKet : prev.keterangan,
  }));
};
```

---

## 4. HASIL VERIFIKASI EMPIRIS & REGRESI

1. **Unit Test Statutori PMK 168:**
   * Perintah: `py -m pytest tests/test_payroll_pmk168_orchestrator.py -v`
   * Hasil: **1 PASSED (0.12s)**
2. **Regression Test Suite Terpadu:**
   * Perintah: `py -m pytest tests/test_payroll_tax_report.py tests/test_owner_payroll_summary.py tests/test_payroll_task9_hardening.py tests/test_payroll_put_void_guard_task8.py -v`
   * Hasil: **13 PASSED (3.14s)**
3. **Frontend Vite Compilation:**
   * Perintah: `npm run build --prefix frontend-v2`
   * Hasil: **Built in 940ms (Exit Code 0)**

---

## 5. REKOMENDASI KUNCI MODUL (KUNCIMODUL)
Pekerjaan telah rampung dan terverifikasi secara tuntas. Pengguna disarankan mengunci kembali berkas terkait dengan menjalankan:
* `01_LOCK_AI.bat` atau `07_INTERACTIVE_LOCK.bat`
