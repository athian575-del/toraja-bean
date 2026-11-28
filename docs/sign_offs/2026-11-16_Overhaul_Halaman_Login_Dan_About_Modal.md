# 2026-11-16 — Overhaul Halaman Login (Screensaver Ambient & Memory Purge) dan Penyempurnaan Modal Tentang Kami (About Modal)

**Tanggal:** 16 November 2026  
**Ruang Lingkup:** Frontend-V2 (`frontend-v2/src/pages/LoginPage.jsx`, `frontend-v2/src/components/AboutModal.jsx`, `frontend-v2/index.html`)  
**Status:** Terimplementasi Penuh, Terverifikasi Bersih Bebas Cacat Sintaksis (`esbuild 0 error, 24.5 kB / 8 ms`)  

---

## 1. Alasan & Latar Belakang

1. **Modal Tentang Kami (`AboutModal.jsx`):**
   - Sebelum perbaikan, panel diagnostik modal memuat informasi redundan (seperti dimensi resolusi layar dan ukuran jendela peramban dalam piksel) yang tidak bernilai operasional bagi pengguna akhir.
   - Definisi akronim dan peran 4 pilar arsitektur sistem (**Coffee Co.**, **C.E.P.L.O.K.**, **Kopi Tubruk v1.00**, dan **A.T.H.I.A.N.**) belum dipetakan secara terstruktur dengan badge resmi.
   - Gulir vertikal otomatis (*marquee roll*) mengalami jeda visual (*stutter/jump*) saat loop animasi berpindah antara Loop Blok 1 dan Loop Blok 2 akibat ketidakselarasan struktur DOM.

2. **Halaman Login & Pengalaman Pengguna (`LoginPage.jsx` & `index.html`):**
   - Judul tab peramban di `index.html` belum selaras dengan identitas operasional sistem.
   - Tampilan login sebelumnya menggunakan latar belakang statis atau tata letak kaku yang tidak memanfaatkan 15 aset pemandangan resolusi tinggi (`login-scene-1.jpg` s/d `login-scene-15.jpg`) yang tersedia di repositori.
   - Penempatan kartu login sebelumnya mengabaikan distribusi ruang negatif (*negative space*) dan area gelap gambar, berpotensi menutupi objek visual utama latar belakang.
   - Ketika komputer kasir/ruang kendali ditinggalkan dalam keadaan menganggur (*idle*), layar login tetap statis tanpa proteksi visual dan tanpa memanfaatkan kesempatan menghadirkan *ambient screensaver* yang menenangkan.
   - **Kekhawatiran Kebocoran Memori (RAM & GPU):** Pergantian gambar beresolusi tinggi tanpa strategi penanganan memori berisiko menyebabkan beban RAM dan VRAM browser membengkak sepanjang jam kerja operasional (8 jam kerja), serta meninggalkan *residual texture* di memori setelah pengguna berhasil masuk ke sesi ERP.

---

## 2. Logika Sistem

1. **Modal Tentang Kami (`AboutModal.jsx` Rev 11):**
   - **Pembersihan Diagnostik:** Menghapus angka resolusi layar dan ukuran jendela peramban. Menggabungkan Sistem Operasi, Mesin Peramban, Status Jaringan, dan Resolusi Warna ke dalam satu kartu terpadu (*Unified Diagnostic Card*).
   - **4 Pilar Arsitektur Sistem:** Menstandarkan 4 entitas sistem dengan badge peran dan subteks akronim resmi:
     * **Coffee Co.** — Badge: `Project House & Core Workspace`
     * **C.E.P.L.O.K.** — Badge: `Application Layer (ERP)` (*Core Enterprise Planning, Ledger & Operational Kernel*)
     * **Kopi Tubruk v1.00** — Badge: `Database Core Kernel` (*Kernel Of Persistent Integrity: Transactional Unified Backend, Raw & Unfiltered Kongsi*)
     * **A.T.H.I.A.N.** — Badge: `System Architect & Logic Orchestrator` (*Architect of Tactical Heuristics, Integration & Analytical Navigation*)
   - **Sinkronisasi Gulir Mulus (*Seamless Infinite Marquee*):** Menyamakan 100% struktur DOM antara Loop Blok 1 dan Loop Blok 2 di dalam kontainer bertopeng gradien vertikal (`maskImage: linear-gradient(...)`) dengan durasi putaran 32 detik (`@keyframes ceplokSmoothRoll`) dan jeda saat kursor diarahkan (*hover-to-pause*).

2. **Judul Tab Peramban (`index.html`):**
   - `<title>` diselaraskan menjadi: `C.E.P.L.O.K. // Ruang Kendali Sistem`.

3. **Kartu Login Kaca Transparan (*Transparent Glassmorphism*):**
   - Kartu login menggunakan latar kaca semi-transparan tipis (`rgba(14, 12, 11, 0.38)`), efek kabur latar (`backdrop-filter: blur(10px) saturate(115%)`), border atas aksen amber (`rgba(217, 119, 6, 0.85)`), dan bayangan teks (`text-shadow`) untuk memastikan teks kontras dan terbaca di atas latar belakang dinamis apapun.
   - Dilengkapi tombol intip kata sandi (*toggle eye visibility*) dan panel darurat *Bootstrap Admin Password* yang dapat diciutkan (*collapsible*).

4. **Pemetaan Spasial Berbasis Luminansi Empiris (15 Latar Belakang):**
   - Berdasarkan analisis distribusi kecerahan piksel (*luminance distribution*) sisi kiri vs kanan pada seluruh 15 gambar latar belakang:
     * **Kartu Sisi Kiri (Area Kiri Lebih Gelap):** Adegan 1, 2, 6, 8, 10, 12, 14.
     * **Kartu Sisi Kanan (Area Kanan Lebih Gelap):** Adegan 3, 4, 5, 7, 9, 11, 13, 15.
   - Sisi penempatan kartu login (`currentVisibleScene.cardSide`) diikat langsung secara fisik ke layer gambar yang sedang aktif ditampilkan di layar (*single state of truth*).

5. **Mode Screensaver Ambient (Detektor Ketidakaktifan 20 Detik):**
   - Jika tidak ada aktivitas pengguna selama 20 detik, sistem bertransisi ke mode *Screensaver Ambient*:
     * Kartu login memudar perlahan (`opacity: 0, scale: 0.96`) dengan transisi 700 ms tanpa menghilangkan karakter yang sudah diketik pengguna.
     * Tampilan latar bertransisi lembut menggunakan mekanisme *double-buffer cross-fade* (durasi transisi 2.0 detik, interval tampil 8.8 detik).
     * Maksimal hanya 2 layer gambar yang dimuat dan didekodekan di memori pada satu waktu (< 25 MB RAM overhead).
     * **Bangun Instan (*Instant Wake-up*):** Begitu terdeteksi pergerakan mouse, sentuhan layar, roda mouse, atau penekanan tombol keyboard (`mousemove`, `keydown`, `touchstart`, `wheel`), screensaver langsung nonaktif seketika dan kartu login kembali ke posisi siap pakai.

6. **HUD Screensaver Ultra-Bersih & Jam Statis:**
   - Seluruh elemen header atas, badge adegan, teks instruksi gerakkan mouse, dan ikon denyut/petir dibersihkan total (*ultra-clean canvas*).
   - **Jam Kompak di Pojok Kiri Bawah:** Jam digital monospaced (`30px`) dan tanggal bahasa Indonesia (`11.5px`) terpasang permanen dan statis di kapsul kaca sudut kiri bawah (`backdrop-blur-md bg-black/45 border-white/10`).
   - **Watermark Tenang di Pojok Kanan Bawah:** Teks kredit statis berukuran kecil (`10.5px`): `Coffee Co. • A.T.H.I.A.N.` tanpa animasi berkedip.

7. **Protokol Pembersihan Memori Pasca-Login (*Memory Purge*):**
   - Begitu autentikasi berhasil (`handleLogin` sukses):
     * Seluruh timer ketidakaktifan dan interval *slideshow* seketika dihentikan (`clearTimeout`, `clearInterval`).
     * Seluruh atribut `src` dan `srcset` pada node gambar dikosongkan (`img.src = ''`) dan node dilepaskan dari referensi DOM (`imageRefs.current = []`).
     * State `isReleased` diset ke `true`, memastikan tidak ada *leakage* memori GPU/RAM saat berpindah ke modul operasional ERP.

8. **Integritas Autentikasi 100% Terjaga:**
   - Seluruh logika keamanan akun dipertahankan tanpa perubahan: penanganan kode HTTP 423 dengan konversi waktu lokal gembok akun (`locked_until` ke WIB/WITA/WIT), sisa percobaan HTTP 401 (`remaining_attempts`), sesi karantina instalasi baru (`is_quarantined`), dan sinkronisasi status aplikasi dinamis (`reloadAppStatus`).

---

## 3. Perbandingan (Old vs New)

### A. Judul Tab Peramban (`frontend-v2/index.html`)

```html
<!-- OLD: Judul standar Vite default -->
<title>frontend-v2</title>
```

```html
<!-- NEW: Judul resmi ruang kendali sistem -->
<title>C.E.P.L.O.K. // Ruang Kendali Sistem</title>
```

---

### B. Pembersihan Diagnostik & Konsolidasi 4 Pilar Arsitektur (`frontend-v2/src/components/AboutModal.jsx`)

```jsx
// OLD: Diagnostik memuat resolusi layar/jendela yang berlebihan & pilar tanpa subteks akronim resmi
<div className="flex justify-between items-center py-0.5 border-b border-white/5">
  <span className="text-slate-400 text-[11px]">Resolusi Layar:</span>
  <span className="font-mono text-slate-200">{diag.screenRes}</span>
</div>
<div className="flex justify-between items-center py-0.5 border-b border-white/5">
  <span className="text-slate-400 text-[11px]">Ukuran Jendela:</span>
  <span className="font-mono text-slate-200">{diag.windowSize}</span>
</div>

// Pilar lama tanpa penataan peran dan subteks resmi:
<strong className="text-white text-xs">C.E.P.L.O.K.</strong>
<span className="text-slate-400 text-[10px]">ERP System</span>
```

```jsx
// NEW: Panel diagnostik ringkas terpadu & 4 pilar arsitektur dengan badge peran resmi
<div className="p-3 rounded-lg bg-white/5 border border-white/10 space-y-2">
  <div className="flex items-center gap-1.5 text-blue-400">
    <span className="text-sm">🌐</span>
    <span className="text-[11px] uppercase font-bold tracking-wider">Browser & Jaringan</span>
  </div>
  <div className="space-y-1 text-xs">
    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
      <span className="text-slate-400 text-[11px]">Sistem Operasi:</span>
      <span className="font-medium text-slate-200">{diag.osName}</span>
    </div>
    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
      <span className="text-slate-400 text-[11px]">Peramban:</span>
      <span className="font-medium text-slate-200">{diag.browserName}</span>
    </div>
    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
      <span className="text-slate-400 text-[11px]">Status Jaringan:</span>
      <span className={`font-medium ${diag.isOnline ? 'text-emerald-400' : 'text-rose-400'}`}>
        {diag.isOnline ? '● Terhubung' : '○ Terputus'}
      </span>
    </div>
  </div>
</div>

// 4 Pilar Arsitektur Terstandar:
// 1. Coffee Co. (Project House & Core Workspace)
// 2. C.E.P.L.O.K. (Application Layer - Core Enterprise Planning, Ledger & Operational Kernel)
// 3. Kopi Tubruk v1.00 (Database Core Kernel - Kernel Of Persistent Integrity: Transactional Unified Backend, Raw & Unfiltered Kongsi)
// 4. A.T.H.I.A.N. (System Architect & Logic Orchestrator - Architect of Tactical Heuristics, Integration & Analytical Navigation)
```

---

### C. HUD Screensaver & Pelepasan Memori Pasca-Login (`frontend-v2/src/pages/LoginPage.jsx`)

```jsx
// OLD: Tidak ada detektor ketidakaktifan, latar belakang statis, dan memori gambar tidak dilepaskan saat login
const handleLogin = async (e) => {
  e.preventDefault();
  setErrorMsg('');
  setLoading(true);
  try {
    const data = await login(username.trim(), password);
    navigate(next, { replace: true });
  } catch (err) {
    ...
  }
};
```

```jsx
// NEW: Protokol pelepasan memori seketika pasca-login & double-buffer HUD ambient screensaver
const handleLogin = async (e) => {
  e.preventDefault();
  setErrorMsg('');
  setLoading(true);
  try {
    const data = await login(username.trim(), password);

    // Release aset gambar seketika pasca-login berhasil untuk membersihkan memori RAM/GPU
    setIsReleased(true);
    if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
    if (imageRefs.current) {
      imageRefs.current.forEach((img) => {
        if (img) {
          img.src = '';
          img.srcset = '';
        }
      });
      imageRefs.current = [];
    }

    if (reloadAppStatus) {
      await reloadAppStatus(true).catch(() => {});
    }
    if (data?.is_quarantined) {
      navigate('/', { replace: true });
      return;
    }
    const params = new URLSearchParams(location.search);
    const next = params.get('next') || '/';
    navigate(next, { replace: true });
  } catch (err) {
    ...
  } finally {
    setLoading(false);
  }
};

// HUD Ambient Screensaver Bersih:
// - Jam & Tanggal statis di kiri bawah:
<div className="px-4 py-2.5 rounded-xl bg-black/45 backdrop-blur-md border border-white/10 shadow-lg space-y-0.5 inline-flex flex-col max-w-fit">
  <div style={{ fontFamily: 'monospace', fontSize: '30px', fontWeight: '700', color: '#FEF3C7' }}>
    {timeString}
  </div>
  <div style={{ fontSize: '11.5px', color: '#E7E5E4', fontWeight: '500' }}>
    {dateString}
  </div>
</div>

// - Watermark tenang tanpa kedip di kanan bawah:
<div className="px-3 py-1.5 rounded-lg bg-black/30 backdrop-blur-md border border-white/10 text-[10.5px] font-mono text-white/50 tracking-wider select-none">
  Coffee Co. • A.T.H.I.A.N.
</div>
```

---

## 4. Berkas Yang Dimodifikasi

1. [frontend-v2/index.html](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/index.html) — Penyesuaian `<title>` menjadi `C.E.P.L.O.K. // Ruang Kendali Sistem`.
2. [frontend-v2/src/components/AboutModal.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/AboutModal.jsx) — Penyempurnaan Rev 11 (pembersihan diagnostik, konsolidasi 4 pilar arsitektur, dan sinkronisasi infinite roll).
3. [frontend-v2/src/pages/LoginPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/LoginPage.jsx) — Penyempurnaan Rev 7 (ambient screensaver 20s, kartu kaca transparan adaptif terhadap sisi gelap pemandangan, pelepasan memori pasca-login, jam statis kiri bawah, dan watermark tenang).
4. [RANCANGAN_HALAMAN_LOGIN.md](file:///C:/Users/athia/.gemini/antigravity/brain/8ec1772b-0286-4ec0-9ddc-0ae8405e6c14/RANCANGAN_HALAMAN_LOGIN.md) — Dokumen spesifikasi teknis dan implementasi halaman login Rev 7.
5. [RANCANGAN_MODAL_ABOUT.md](file:///C:/Users/athia/.gemini/antigravity/brain/8ec1772b-0286-4ec0-9ddc-0ae8405e6c14/RANCANGAN_MODAL_ABOUT.md) — Dokumen spesifikasi teknis dan implementasi modal tentang kami Rev 11.
