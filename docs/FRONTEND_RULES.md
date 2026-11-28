# FRONTEND_RULES (UI/UX V2)
> Aturan operasional MUTLAK untuk Agentic AI di lingkungan Frontend (React/Vite).
> Dokumen ini adalah perpanjangan dari `AGENT_RULES.md` khusus untuk wilayah antarmuka pengguna.
> PELANGGARAN TERHADAP ATURAN INI BERARTI GAGALNYA TASK.

---

## 1. SUMBER KEBENARAN (SOURCE OF TRUTH) FRONTEND
Sebelum mengeksekusi logika *UI* atau navigasi, baca dokumen/file ini:
- **Navigasi & Rute:** `frontend-v2/src/App.jsx` dan `sidebar.json`
- **Jalur Komunikasi API:** `frontend-v2/src/api/client.js`
- **Gudang Komponen UI Dasar:** `frontend-v2/src/components/ui/`
- **Bentuk Data / Kolom:** Schema Pydantic di Backend & `DATABASE_DICTIONARY.md`
- **Standar Ergonomi & Refaktor UI (Anti-Terpotong & Simetris):** `docs/STANDAR_ERGONOMI_DAN_REFAKTOR_UI.md`

---

## 2. ATURAN HARGA MATI (HARD STOP CONDITIONS)
Agen **WAJIB BERHENTI** dan meminta instruksi jika menemukan atau akan melakukan salah satu hal di bawah ini:
1. **Dilarang Keras DOM Manipulation:** Penggunaan `document.getElementById`, `querySelector`, atau `innerHTML`. Semua manipulasi layar wajib menggunakan *React State* (`useState`, `useEffect`).
2. **Dilarang Asumsi Variabel:** Jika API backend mengirim `coa_kode`, frontend **HARAM** mengubahnya menjadi `coa_id`, `coaKode`, atau `akun_kode`. Penamaan variabel di frontend (State, Form, DataTable) **WAJIB 100% IDENTIK** dengan struktur kolom Pydantic/Backend.
3. **Dilarang Komponen Siluman:** Agen dilarang membuat desain, warna, atau elemen komponen standar (Tombol, Tabel, Modal) dari nol. **WAJIB** mengimpor dari `../components/ui`. Jika elemen belum ada di sana, STOP dan minta izin.
4. **Dilarang CSS Inline/Bebas:** Haram menggunakan warna statis seperti `color: 'red'` atau `backgroundColor: '#fff'`. Semua pewarnaan WAJIB merujuk pada *CSS Variables* yang sudah disetujui (contoh: `var(--color-bg)`, `var(--color-primary)`, `var(--color-muted)`).
5. **Dilarang Asumsi Ekspor Komponen:** Jangan pernah berasumsi komponen input standar seperti `<Input>` atau `<Select>` sudah ada di pustaka `../components/ui` tanpa membaca langsung `ui/index.js`. Asumsi keliru yang memanggil komponen *undefined* akan melempar *TypeError: Element type is invalid* dan menghancurkan seluruh pohon *render* React (Memicu *White Screen of Death* seketika). Gunakan elemen murni HTML (`<input>`) jika belum tersedia.
6. **Dilarang Mengakali Payload Validation (Anti-Pattern):** JANGAN PERNAH mengirim *dummy string* seperti `[AUTO]` pada parameter `no_dokumen` atau lainnya hanya untuk mem-bypass error `required` dari Pydantic. Jika Backend mem-validasi ketat (tapi seharusnya otomatis), maka Backend yang harus dirombak agar menjadikannya `Optional[]`, bukan menambal sulam dari sisi Frontend.

---

## 3. PROTOKOL PENGIRIMAN DATA (API BINDING)
1. **Aturan "Partial Update + Optimistic Lock" untuk PUT (Echo Payload DIHAPUS):**
   Setiap melakukan Update (PUT API), Frontend WAJIB mengirimkan HANYA field yang
   benar-benar diubah oleh user, ditambah field `version` (wajib, nilai terakhir
   dari hasil GET).
   DILARANG mengirim field yang tidak diubah user (no echo, no full-body) —
   backend menggunakan `model_dump(exclude_unset=True)`, field yang tidak
   dikirim TIDAK akan disentuh.
   Jika `version` yang dikirim tidak cocok dengan version terkini di database,
   backend WAJIB menolak request dengan HTTP 409 Conflict (bukan 400), beserta
   pesan yang menjelaskan data telah diubah pihak lain.
2. **Satu Pintu API:**
   Semua fungsi *fetch/axios* dilarang dilakukan langsung dari dalam komponen `.jsx`. Komunikasi API WAJIB dilakukan melalui file yang ada di folder `src/api/` yang sudah dibungkus oleh `client.js`.
3. **Standarisasi Error Handling:**
   Semua kegagalan API `catch (err)` wajib ditangkap dan ditampilkan murni menggunakan sistem *Toast*. Gunakan format baku: `toast(err?.detail || 'Gagal', 'error')`. Dilarang menggunakan `alert()` bawaan browser.

---

## 4. STANDARISASI FORMAT NILAI
- **Uang / Nominal:** Data yang ditangkap dari backend adalah **Integer (Sen)**. Frontend bertugas merendernya secara visual ke Rupiah menggunakan fungsi `Intl.NumberFormat` secara seragam, bukan merombak angkanya sebelum dikirim kembali ke backend.
- **Tanggal:** Format mutlak pertukaran API adalah string `YYYY-MM-DD`.

---

## 5. VALIDASI SEBELUM TUGAS DINYATAKAN SELESAI
Sebelum agen melapor kepada USER bahwa *Task* selesai, agen wajib memverifikasi:
- [ ] Komponen baru tidak mengandung inline-style untuk warna/tema.
- [ ] Tidak ada penamaan variabel *camelCase* bodong (misal `customerId`) jika di *Database Dictionary* aturannya adalah `customer_kode`.
- [ ] Route baru sudah sinkron antara `App.jsx` dan menu `sidebar.json`.
- [ ] Semua panggilan API di-import dari `src/api/`.

---

## 6. PERON VISUAL IDENTITY RULES (UI/UX V2)
Seluruh antarmuka *form* utama WAJIB menggunakan tata letak dan desain "Impeccable" dengan spesifikasi identitas PERON berikut:
1. **Tema Warna:** Menggunakan skema warna "PERON" (Warm Paper `#F3F0EA`, Deep Green `#1F3D36`, dan aksen Ochre `#B08A4A`). Prinsip utama: "Feels like a place, not a product."
2. **Kepadatan Tinggi (High-Density):** Elemen input dan data tabular disajikan secara ringkas.
3. **Modal Side-by-Side:** Menggunakan layout split atau berdampingan pada form/modal untuk efisiensi ruang pandang.
4. **Tipografi Data:** Menggunakan *font tabular* berukuran `13px` untuk grid atau form angka agar sejajar.
5. **Estetika Input:** Field input harus *transparent* secara default dan hanya memunculkan *border* (garis batas) saat *hover* atau *focus*.
6. **Poka-Yoke COA Filtering:** Setiap opsi *dropdown* Akun Biaya (COA) pada modul transaksi wajib disaring secara ketat berdasarkan konteksnya (contoh: Pembelian hanya boleh menampilkan awalan 5, 6, 8, 9 dan wajib `is_leaf=1`). Jangan pernah membiarkan pengguna menembak ke seluruh COA secara membabi-buta demi mencegah jurnal cacat.
7. **Searchable Select untuk Master Data:** Gunakan komponen `<SearchableSelect>` kustom (di `ui/SearchableSelect.jsx`) untuk menggantikan native `<select>` ketika me-render *list* data master yang panjang (seperti Inventory Items, Partners, COA) agar *user* bisa mengetik dan memfilter (combobox behavior).
8. **Tabular Data Entry UX:** Untuk form multi-baris (tagihan, jurnal), wajib menerapkan fitur *Auto-add row on Tab* pada inputan paling ujung agar *user* tidak perlu memindahkan tangan ke *mouse*. Serta pasang `sticky top-0 z-10` pada header tabel agar visibilitas konteks tetap terjaga saat *scrolling* baris yang banyak.

---

## 7. PROTOKOL UI MASTER DATA (SPLIT-SCREEN PATTERN)
Untuk memastikan keseragaman UI/UX tingkat tinggi dan mencegah halusinasi layout, UI untuk modul data master wajib mematuhi protokol **Split-Screen View/Edit**:

### A. Kategori Modul yang Diizinkan (Whitelist)
Pola ini **HANYA BOLEH** diaplikasikan untuk modul Master Data tunggal:
- Master Karyawan (`employees`)
- Master Vendor (`vendors`)
- Master Pelanggan (`customers`)
- Master Tukang (`workers`)
- Master COA (`coa`)
- Master Aset Tetap (`fixed_assets`)
*(DILARANG KERAS menerapkan pola ini untuk form transaksi seperti Invoice, Gaji, Kasbon, Jurnal. Transaksi wajib menggunakan Full-Page Form / Master-Detail Vertikal).*

### B. Aturan Implementasi Wajib
1. **Layout Keseimbangan (5-Cols Grid):** Layar dibagi menjadi 2 panel utama.
   - Panel Kiri (`col-span-2`): Berisi navigasi/filter bar di atas, dan daftar row di bawah (Clickable list).
   - Panel Kanan (`col-span-3`): Berisi detail data.
2. **Client-Side Filtering (Kiri):** Panel kiri **wajib** memiliki *Filter Bar* (Pencarian Teks, Dropdown Status, dll). Eksekusi filter harus murni di sisi React client (manipulasi array `.filter()`), tanpa merombak parameter endpoint Backend.
3. **State Machine Aman:** Panel detail kanan diatur oleh 3 state mutlak: `null` (Kosong) | `'view'` (Read-Only) | `'edit'` (Form Input).
4. **View-Only Default (Poka-Yoke):** Saat user meng-klik row di kiri, panel kanan otomatis masuk mode `'view'`. Semua field dirender statis (sebagai teks `<span>` atau `<p>`), untuk mencegah perubahan data tak disengaja.
5. **Foreign Key Protection:** Dalam mode `'edit'`, input untuk `kode` (Primary Key) **wajib dikunci** (`disabled={!!form.kode}`) bagi entitas yang sudah ada, karena `kode` terikat pada banyak tabel transaksi di `runner.py` via konstrain `ON DELETE RESTRICT`.

### C. Peringatan Anti-Halusinasi (Layout vs Data)
Protokol Split-Screen **HANYA** menstandarisasi Tata Letak (Grid, Filter, State View/Edit). 
**DILARANG KERAS** melakukan *copy-paste* form input dari modul lain (misal: menjiplak input form Karyawan ke form Vendor). 
Untuk merender form input (Isi Data), Agen **WAJIB MUTLAK** memetakan kolom secara eksklusif berdasarkan skema tabel yang sedang dikerjakan di `runner.py` dan Pydantic `models.py`. Jika tabel target tidak memiliki suatu kolom, jangan pernah berhalusinasi memasukkannya ke UI.

---

## 8. PROTOKOL UI PAYROLL / MULTI-ROW SPREADSHEET (UPAH LAPANGAN PATTERN)
Untuk menjamin konsistensi pengalaman pengguna (UX) pada entri data massal yang padat seperti "Upah Mingguan" (Gaji Tukang/Harian) dan "Gajian" (Gaji Karyawan Bulanan), UI **WAJIB** direplikasi dari struktur anatomi `UpahLapanganPage.jsx`.
*(Peringatan: Template ini mengunci Arsitektur Visual dan Tata Letak, BUKAN menyalin mentah-mentah variabel/kolom. Kolom form wajib disesuaikan murni berdasarkan `runner.py` dan `models.py` masing-masing entitas).*

### A. Immersive Focus Mode (Full-Height Modal)
Entri data tidak dilakukan di halaman utama, melainkan di dalam komponen `<Modal size="2xl" fullHeight closeOnBackdrop={false}>`. Ini menciptakan *focus-mode* layaknya aplikasi spreadsheet mandiri tanpa menavigasi pengguna keluar dari konteks *list* riwayat dokumen.

### B. Split-Pane Spreadsheet Layout
Form Modal dibagi menjadi dua zona utama (Flex Row Layout):
1. **Left Panel (Header Dokumen):** Memiliki lebar tetap (contoh: `w-64`) dan *scroll* vertikal independen. Diperuntukkan **HANYA** untuk input *Header* yang berlaku global untuk seluruh baris (Tanggal, Periode, Pemilihan Grup/Departemen, Metode Pembayaran, Keterangan).
2. **Right Panel (Spreadsheet/Rincian):** Mengisi sisa ruang (`flex-1`). Memuat tabel *data entry* multi-baris yang bereaksi dan ter-populate secara reaktif terhadap referensi di Left Panel (misal: memunculkan daftar pekerja setelah memilih Grup).

### C. Anatomi Right Panel (Spreadsheet UX)
1. **Sticky Header & Footer:** Header tabel (nama kolom) dan Footer tabel (total akumulasi) **wajib** diset `sticky top-0 z-10` dan `sticky bottom-0 z-10` agar visibilitas tetap utuh saat *user* menggulir puluhan baris pekerja.
2. **Auto-Calculation & Real-time Verification:** 
   - Komponen Net/Take-Home Pay tiap baris wajib dihitung secara *real-time* di *client-side* saat user mengetik.
   - Footer wajib mengkalkulasi dan menampilkan Grand Total Hari, Jam, dan Total Rp Take-Home Pay.
3. **Poka-Yoke (Mistake-Proofing) Visual:**
   - Baris pasif dengan nilai `0` (tidak hadir/tidak ada input) harus diturunkan visibilitasnya (`opacity-50`, text `muted`).
   - Angka deduksi (Potongan Kasbon, BPJS, Pajak) wajib berwarna merah peringatan (`text-[var(--color-red)]`).
   - Angka Take Home Pay wajib berwarna hijau solid (`text-[var(--color-green-dark)] font-bold`).
   - Pelanggaran validasi lokal (misal input hari > 7 dalam seminggu) memicu styling *error state* seketika pada *cell input* yang bersangkutan.
4. **Tipografi Finansial (Tabular Lining):** Seluruh *cell input* dan rendering angka **WAJIB** memakai kelas CSS `font-mono-num` agar *alignment* satuan/puluhan/ribuan vertikal lurus memanjakan mata. Gunakan rata kanan (`text-right`) untuk nilai nominal, dan rata tengah (`text-center`) untuk kuantitas unit (hari/jam).
5. **Clear / Empty States Ergonomis:**
   - Jika variabel dependensi utama di panel kiri belum dipilih (misal: Grup/Departemen kosong), tabel kanan harus memblokir input dan menampilkan *Empty State* instruksional dengan ilustrasi *icon* besar.
   - Tombol "Kosongkan Input" disediakan untuk mereset seluruh nilai, dilengkapi konfirmasi pengaman berjenis *inline fade-in* (Dilarang keras memakai `alert()` bawaan browser).

### D. Footer Modal (Summary & Progress)
Bagian bawah modal (footer `Modal` UI kit) dirancang untuk memuat konfirmasi visual sebelum Submit:
- Menampilkan Angka Raksasa (Extra Large) **Total Take Home Pay** sebagai penegasan akhir nilai uang yang keluar.
- Menampilkan **Progress Bar** (Bar Pekerja Aktif vs Total Pekerja) di sebelah total uang. Progress Bar bertindak sebagai validasi psikologis (*UX gamification*) agar pengguna yakin tidak ada pekerja yang terlewat atau terselip.

### E. Pola "Default vs Override" (Pemisahan Master & Transaksi)
- Saat form gajian di-generate, seluruh kolom nominal (gaji pokok, uang makan, tunjangan) **WAJIB** terisi otomatis (ter-populate) menggunakan nilai standar/default yang ditarik dari Data Master Karyawan/Pekerja.
- Seluruh sel angka tersebut bersifat **Editable (Bisa Di-override)**. Jika Admin mengganti Uang Makan dari Rp 10.000 menjadi Rp 30.000, sistem wajib menyimpannya khusus untuk form transaksi tersebut, **TANPA** merusak/mengubah nilai default di Data Master.

### F. Validasi Fleksibel (Soft-Warning over Hard-Block)
- Kebijakan HR di dunia nyata sangat cair (misalnya: karyawan cuti tapi tunjangan tetap dibayar penuh). Oleh karena itu, logika Frontend **DILARANG KERAS** memblokir total (Hard-Block/Error) pengiriman form hanya karena kondisi seperti: `hari_kerja = 0` tapi ada nilai `tunjangan_makan > 0`.
- Terapkan **Soft-Warning**: Beri sorotan warna peringatan (misal latar kuning transparan) pada inputan tunjangan tersebut, atau munculkan teks *tooltips* peringatan, namun tombol Submit/Save **tetap harus bisa ditekan**. Keputusan akhir (otoritas) tetap berada di tangan Manusia (Admin).

### G. Hukum Refaktor UI Anti-Terpotong & Kesimetrisan (Anti-Clipping Ergonomics)
- **Haram `overflow: hidden` Tanpa Scrollbar Internal:** DILARANG memasang `overflow: hidden` pada kontainer daftar/tabel/kartu yang dapat bertambah jumlahnya. Gunakan kombinasi `flex: 1; min-height: 0; overflow-y: auto;` pada container agar scrollbar otomatis hidup jika konten melebihi batas layar, mencegah pemotongan teks siluman.
- **Inline Compact Budgeting:** Gunakan tata letak horizontal (*inline baseline*, contoh: Nama - Keterangan/Path) se-kompak mungkin (`24px-27px` per baris) untuk daftar berulang agar tidak memakan tinggi vertikal berlebihan.
- **Simetris Rata Bawah (`stretch-box`):** Dalam layout multi-kolom, kotak/panel terbawah di setiap kolom wajib memakai `flex-1 min-h-0 display: flex flex-col` agar semua kolom meregang tegak lurus dan berakhir pada garis dasar bawah yang persis sejajar.
- **Verifikasi Resolusi 600px:** Seluruh refaktor antarmuka wajib diverifikasi secara matematis agar total tinggi aman pada resolusi layar laptop kerja standar (1366x768 / DPI 125%, viewport vertikal efektif `~600px`).
- *Rujukan Lengkap:* Baca `docs/STANDAR_ERGONOMI_DAN_REFAKTOR_UI.md`.

### H. Dynamic Master-Hydration (Suntik Ulang Pekerja/Karyawan saat Edit Draft)
- **Larangan Data Pollution di DB Draft:** Pekerja yang dilewati (*skipped/off sementara*) DILARANG dikirim ke database saat simpan Draft agar tabel `gaji_lines`/`upah_lines` tidak dipenuhi baris bernilai nol.
- **Wajib Hydration di Client-Side:** Saat dokumen Draft dibuka kembali di UI ("Edit Draft"), frontend **WAJIB** menarik daftar Master Karyawan/Pekerja aktif terbaru, membandingkannya dengan baris Draft tersimpan, lalu **menyuntikkan kembali (hydrate)** pegawai/tukang yang tidak ada di Draft ke dalam tabel UI dalam posisi *unchecked* (non-aktif) dan nominal nol. Dengan demikian, jika pekerja yang sebelumnya *off* kembali masuk kerja, user dapat langsung mencentangnya kembali.
- *Referen Anatomi Implementasi:* Lihat `handleEditDraft` di `GajiKantorPage.jsx`.

### I. Kolom Checklist "✓" Eksplisit (Pemisahan Status Bekerja vs Off)
- Kolom pertama pada tabel entri massal (Gaji Bulanan, Gaji Mingguan, Upah Lapangan) **WAJIB** berupa kolom Checklist (`✓`).
- Secara default seluruh pekerja aktif dicentang (`checked = true`).
- Jika *checkbox* di-*uncheck* (dilewati):
  1. Baris diredupkan secara visual (`opacity-40 bg-slate-50`).
  2. Seluruh input box pada baris tersebut dikunci (`disabled`).
  3. Perhitungan THP baris di-nol-kan.
  4. Baris dikecualikan secara otomatis saat *submit payload* ke server.

### J. Poka-Yoke Counter Audit & Tombol "📄 Slip" per Individu
- Setiap baris pekerja **WAJIB** menyediakan tombol interaktif **"📄 Slip"** di sebelah nama pekerja.
- Modal Slip berfungsi ganda:
  1. **2-Kolom Akuntansi:** Menampilkan rincian Pendapatan (Bruto) vs Potongan (Deductions) dan total bersih Take Home Pay.
  2. **Audit Gaji Ganda (Counter Hazard):** Memanggil endpoint `/api/payroll/reports/histori-individu` untuk memeriksa apakah pekerja tersebut **sudah pernah tercatat menerima upah yang diposting pada periode/minggu yang sama**. Jika sudah ada, wajib menampilkan Banner Peringatan Amber beserta tabel riwayat dokumen agar tidak terjadi pembayaran ganda yang tidak disengaja.

