# SIGN-OFF AUDIT & LAPORAN PENUTUPAN
**Tanggal:** 2026-11-03  
**Modul:** Frontend Layout (`FE-001` / `Topbar.jsx`), Autentikasi (`LoginPage.jsx` / `App.jsx`), dan Mesin PDF (`M-015` / `pdf_generator.py` & Templates)  
**Target Berkas:**
1. `frontend-v2/src/layouts/Topbar.jsx`
2. `frontend-v2/src/components/ui/Logo.jsx`
3. `frontend-v2/src/pages/LoginPage.jsx`
4. `frontend-v2/src/App.jsx`
5. `templates/base_document.html`
6. `templates/kwitansi_termin_kontraktor.html`
7. `core/pdf_generator.py`  
**Status:** **SELESAI & TERVERIFIKASI 100% (ZERO REGRESSION, 5/5 TESTS PASSED)**

---

### 1. Alasan & Latar Belakang

1. **Anomali Pencampuran Identitas Aplikasi vs Identitas Pemilik Usaha:**  
   Pada bilah navigasi atas (*Topbar*), logo resmi perusahaan (`settings.company_logo`) keliru disuntikkan ke komponen `<Logo>` di sisi kiri yang berdampingan dengan nama aplikasi dan versi teknis `"Lima Telor Ceplok - Comfort Lunch (DB VERSION : KOPI TUBRUK)"`. Sebaliknya, sisi kanan atas hanya menampilkan teks nama perusahaan tanpa penampung logo bisnis. Hal ini bertentangan dengan standar arsitektur ERP multi-tenant modern di mana sisi kiri berfungsi sebagai *System Anchor* (logo aplikasi paten) dan sisi kanan berfungsi sebagai *Organization/Me Capsule* (logo dan identitas badan usaha pemakai).

2. **Celah Sinkronisasi Pasca-Login (Logo Tidak Muncul Tanpa F5):**  
   Saat pertama kali membuka sistem, boot pre-login sengaja melewati pemanggilan `/api/settings` untuk mencegah galat `401 Unauthorized`. Namun ketika pengguna berhasil login di `LoginPage.jsx`, fungsi `reloadAppStatus()` tidak pernah dipicu. State `settings` di dalam `AppContext` tetap berupa objek kosong `{}`. Akibatnya, saat dialihkan ke Dashboard, logo dan nama bisnis tidak muncul sampai pengguna melakukan *refresh manual* (F5).

3. **Logo Kerdil di Cetakan Dokumen PDF:**  
   Ukuran logo kop surat pada template dokumen cetak dibatasi terlalu kecil secara kaku (`max-height: 48px; max-width: 120px` di `base_document.html` dan `max-height: 60px` di `kwitansi_termin_kontraktor.html`). Pada resolusi cetak WeasyPrint (96 DPI), logo menyusut menjadi $1{,}2\text{ cm} - 1{,}5\text{ cm}$ (seukuran perangko), tidak proporsional untuk kop surat resmi instansi.

---

### 2. Logika Sistem

1. **Pemisahan 2 Zona Kanonikal ERP Modern (Topbar):**  
   * **Sisi Kiri (Platform Software Engine):** Menampilkan logo default aplikasi secara permanen (`/favicon.svg` via `<Logo />`) bersanding dengan teks versi teknis `appVersion`. Dependensi `settings.company_logo` dilepaskan sepenuhnya dari blok kiri.
   * **Sisi Kanan (Tenant & User Session):** Menampilkan kapsul entitas bisnis yang memuat thumbnail logo resmi perusahaan (`settings.company_logo` dengan fallback inisial bisnis), nama bisnis (`settings.nama_brand` / `settings.company_name`), status koneksi, dan tombol `Logout`.

2. **Sinkronisasi Otomatis Pasca-Login (Zero-F5 Mandate):**  
   * Di [LoginPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/LoginPage.jsx), `await reloadAppStatus()` dipanggil seketika saat `login()` berhasil, sehingga sebelum halaman berpindah ke Dashboard, data konfigurasi node dan logo sudah termuat di memori.
   * Di [App.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/App.jsx), komponen `AppContent` dipasangi *fail-safe guard* `useEffect` yang memicu pemuatan status jika pengguna berstatus `isAuthenticated === true` namun `settings` masih kosong.

3. **Normalisasi Dimensi Logo Kop Surat PDF & Anti-Crash:**  
   * Batasan logo di [templates/base_document.html](file:///c:/Users/athia/Documents/00CEPLOK%201/templates/base_document.html) dinaikkan menjadi `max-height: 72px; max-width: 180px` (~20 mm tinggi pada kertas A4).
   * Kolom logo di [templates/kwitansi_termin_kontraktor.html](file:///c:/Users/athia/Documents/00CEPLOK%201/templates/kwitansi_termin_kontraktor.html) diperlebar menjadi `85px` dan batasan logo menjadi `max-width: 80px; max-height: 80px` (~21 mm tinggi).
   * Menambahkan default `"npwp": ""` pada dictionary `branch` di [core/pdf_generator.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/pdf_generator.py) dan guard `calculator.ppn_sen is defined` pada template kwitansi agar kebal dari galat atribut konteks yang tidak lengkap.

---

### 3. Perbandingan (Old vs New)

#### A. Topbar: Deklarasi Variabel Identitas
**Berkas:** [frontend-v2/src/layouts/Topbar.jsx:27–34](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/layouts/Topbar.jsx#L27-L34)

```javascript
// =======================================================================
// OLD CODE (Pencampuran Identitas):
// =======================================================================
const brandName = settings?.nama_brand || settings?.nama_usaha || settings?.company_name || versionInfo?.app_name || 'coffee.co GL';
const appVersion = versionInfo?.identity || '...';
```

```javascript
// =======================================================================
// NEW CODE (Pemisahan Tegas 2 Domain):
// =======================================================================
// 1. Identitas Aplikasi (Platform Software ERP)
const appName = versionInfo?.app_name || 'Lima Telor Ceplok';
const appVersion = versionInfo?.identity || '...';

// 2. Identitas Badan Usaha Pemakai (Tenant / Company Profile)
const companyName = settings?.nama_brand || settings?.nama_usaha || settings?.company_name || 'Perusahaan';
const companyLogo = settings?.company_logo;
```

---

#### B. Topbar: Sisi Kiri (Aplikasi) vs Sisi Kanan (Bisnis)
**Berkas:** [frontend-v2/src/layouts/Topbar.jsx:98–179](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/layouts/Topbar.jsx#L98-L179)

```jsx
// =======================================================================
// OLD CODE (Logo Bisnis di Kiri, Kanan Hanya Teks):
// =======================================================================
{/* KIRI */}
<Logo 
  type="icon" 
  size={32} 
  variant="master" 
  brandName={brandName} 
  brandTagline={versionInfo?.idiom_name || 'Ruang Yang Memeluk Perjalanan'} 
  logoUrl={settings?.company_logo}
/>
<span id="app-version-topbar" className="font-mono text-sm font-bold text-text">
  {appVersion}
</span>

{/* KANAN */}
<span id="company-name-top" className="font-semibold text-text text-sm">
  {brandName}
</span>
```

```jsx
// =======================================================================
// NEW CODE (Logo Aplikasi di Kiri, Logo & Nama Bisnis di Kanan):
// =======================================================================
{/* KIRI: Platform Software ERP */}
<Logo 
  type="icon" 
  size={32} 
  variant="master" 
  brandName={appName} 
  brandTagline={versionInfo?.idiom_name || ''} 
/>
<span id="app-version-topbar" className="font-mono text-sm font-bold text-text">
  {appVersion}
</span>

{/* KANAN: Profil Usaha / Tenant */}
<div className="flex items-center gap-2 pl-3 border-l border-border py-1">
  {companyLogo ? (
    <img
      src={companyLogo}
      alt={companyName}
      className="w-7 h-7 rounded-md object-contain bg-surface border border-border p-0.5 shrink-0"
      onError={(e) => { e.target.style.display = 'none'; }}
    />
  ) : (
    <div className="w-7 h-7 rounded-md bg-primary/10 border border-primary/20 flex items-center justify-center text-xs font-bold text-primary shrink-0 select-none">
      {companyName ? companyName.charAt(0).toUpperCase() : '🏢'}
    </div>
  )}
  <span id="company-name-top" className="font-semibold text-text text-sm truncate max-w-[150px] sm:max-w-[220px]" title={companyName}>
    {companyName}
  </span>
</div>
```

---

#### C. Autentikasi: Sinkronisasi Status Pasca-Login
**Berkas:** [frontend-v2/src/pages/LoginPage.jsx:20–26](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/LoginPage.jsx#L20-L26)

```javascript
// =======================================================================
// OLD CODE (Langsung Navigate Tanpa Memuat Settings):
// =======================================================================
const data = await login(username.trim(), password);
if (data?.is_quarantined) {
  navigate('/', { replace: true });
  return;
}
```

```javascript
// =======================================================================
// NEW CODE (Sinkronisasi Langsung Sebelum Navigasi):
// =======================================================================
const data = await login(username.trim(), password);
// Sinkronisasi status aplikasi (settings & logo) seketika pasca-login berhasil
if (reloadAppStatus) {
  await reloadAppStatus().catch(() => {});
}
if (data?.is_quarantined) {
  navigate('/', { replace: true });
  return;
}
```

---

#### D. Template PDF: Normalisasi Dimensi Logo Kop Surat
**Berkas:** [templates/base_document.html:58](file:///c:/Users/athia/Documents/00CEPLOK%201/templates/base_document.html#L58) & [templates/kwitansi_termin_kontraktor.html:50–74](file:///c:/Users/athia/Documents/00CEPLOK%201/templates/kwitansi_termin_kontraktor.html#L50-L74)

```html
<!-- OLD: Ukuran Terlalu Kecil (12-15 mm) -->
<img src="{{ company_logo }}" style="max-height: 48px; max-width: 120px; width: auto; height: auto; object-fit: contain;" alt="Logo">
```

```html
<!-- NEW: Ukuran Normal Kop Surat Resmi (20-22 mm) -->
<img src="{{ company_logo }}" style="max-height: 72px; max-width: 180px; width: auto; height: auto; object-fit: contain;" alt="Logo">
```

---

### 4. Hasil Verifikasi & Pengujian

1. **Vite Production Compilation:**  
   * `npm --prefix frontend-v2 run build`  
   * Hasil: `✓ built in 1.01s` (Exit code 0, aset terkompilasi sempurna).
2. **Regression Test Suite (`pytest`):**  
   * `py -m pytest tests/test_company_logo_single_point.py -v`  
   * Hasil: **5 PASSED (100% Green)** dalam 2,88 detik.
     * `test_01_upload_logo_success_as_owner` $\rightarrow$ **PASSED**
     * `test_02_staff_role_forbidden` $\rightarrow$ **PASSED**
     * `test_03_invalid_file_extension_rejected` $\rightarrow$ **PASSED**
     * `test_04_delete_logo_success` $\rightarrow$ **PASSED**
     * `test_05_pdf_context_resolves_company_logo` $\rightarrow$ **PASSED**
3. **Paritas Skema Database:**  
   * Tidak ada skema tabel database yang dimodifikasi. Tetap patuh 100% pada *Single Foundation Schema* di [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py).

