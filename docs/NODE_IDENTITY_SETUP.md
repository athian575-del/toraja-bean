# Setup Identitas Node & Arsitektur Global/Local (The Blank Slate Protocol)

**Tanggal Eksekusi:** 24 Juni 2026
**Tujuan Utama:** Mengimplementasikan "Loud Failure Guard UI" (Setup Identitas Node) untuk mencegat inisialisasi awal aplikasi yang baru di- *generate* secara polos oleh `runner.py`. Pembaruan ini memastikan integrasi penuh dengan topologi arsitektur **Offline-to-Online Sync**, di mana nasib/identitas aplikasi (sebagai Pusat atau Cabang) dikendalikan murni secara lokal tanpa merusak stabilitas struktur fisik *database*.

---

## 1. Filosofi Sistem: "The Blank Slate"
Sebelum eksekusi pembaruan ini, jika *database* baru dibuat, nilai bawaan pada `settings` adalah `current_branch_id = 0` (yang direpresentasikan sebagai `SYSTEM_ROOT` di `branches`). Aplikasi UI V2 langsung memuat *Dashboard* ke dalam status buta, memicu serangkaian *error* *IntegrityError (FOREIGN KEY)* di sistem *backend* ketika transaksi dieksekusi.

**Arsitektur Baru:**
Aplikasi mengadopsi prinsip **Blank Slate**. Pada saat pertama kali dinyalakan, aplikasi **TIDAK TAHU** apakah dirinya adalah Pusat (Global) atau Cabang (Local). Aplikasi murni berstatus "Netral" (`isSetupComplete = false`). 
Melalui perbandingan *Satu Logika Sakti*, Node baru ini dikonfigurasi:
- Jika ID dirinya (`current_branch_id`) **SAMA** dengan ID Pusat (`head_branch_id`), maka ia terlahir sebagai **GLOBAL NODE (Pusat)**.
- Jika ID dirinya **BERBEDA** dengan ID Pusat, maka ia terlahir sebagai **LOCAL NODE (Cabang)**.

---

## 2. Rincian Modifikasi Kode (Before & After)

### A. Lapisan Backend (API Gatekeeper)
**File Disentuh:** `routes/settings_api.py`
- **Kode Lama:** Tidak ada *endpoint* khusus untuk inisialisasi node.
- **Kode Baru (Logika Eksekusi):**
  Diciptakan *endpoint* `POST /api/setup-node`. *Endpoint* ini berfungsi sebagai **Gerbang Sekali Pakai (One-Time Setup)**:
  1. **Validasi Gembok:** Jika `get_current_branch_id_raw(c) != 0`, eksekusi ditolak (mencegah *Setup* ganda).
  2. **Injeksi Master Cabang:**
     - Jika mode **GLOBAL**: Menanamkan ID Pusat ke dalam tabel `branches` lokal sebagai *Master Whitelist*.
     - Jika mode **LOCAL**: Hanya menanamkan ID Cabangnya sendiri ke tabel `branches`. (Node Lokal tidak menanamkan ID Pusat, karena ia berfungsi murni sebagai *Sender* data).
  3. **Penguncian Settings:** ID yang telah didaftarkan dikunci permanen pada tabel `settings` (`current_branch_id` dan `head_branch_id`).
  > *Catatan DDL: Tidak ada satu pun perubahan skema database atau migrasi fisik. Aturan `PRAGMA foreign_keys = ON` tetap dikawal 100%.*

### B. Lapisan Frontend: Kesadaran Terdistribusi (Context)
**File Disentuh:** `frontend-v2/src/context/AppContext.jsx` (Dibuat Baru)
- **Logika Baru:**
  *Context* ini membungkus seluruh lapis *Frontend*. Pada saat aplikasi memuat di detik pertama, *context* menembak `/api/settings` untuk menghasilkan dua detektor:
  - `isSetupComplete`: Bernilai *true* jika `current_branch_id` bukan lagi `0`.
  - `isGlobalNode`: Bernilai *true* jika Node sudah di-*setup* DAN `current == head`.
  Detektor ini didistribusikan ke seluruh UI untuk memicu perilaku yang spesifik terhadap hak istimewa *Global/Local*.

### C. Lapisan Frontend: Pencegatan Akses (The Routing Bouncer)
**File Disentuh:** `frontend-v2/src/App.jsx`
- **Kode Lama:** Komponen `<Routes>` dan `<MainLayout>` di-*render* secara primitif.
- **Kode Baru:**
  Semua rute dilindungi oleh blok kondisional:
  ```jsx
  if (!isSetupComplete) {
    return <NodeSetupPage />;
  }
  ```
  Jika "Blank Slate" terdeteksi, *Dashboard* diblokir mutlak secara visual dan rute dipaksa berbelok ke halaman **Setup Wizard**.

### D. Lapisan Frontend: UI Setup Wizard
**File Disentuh:** `frontend-v2/src/pages/NodeSetupPage.jsx` (Dibuat Baru)
- **Logika Baru:**
  Membangun antar-muka premium (*glassmorphism*, panel elegan) yang menyajikan dua opsi mutlak: **Instal sebagai Pusat** atau **Instal sebagai Cabang**.
  Formulir divalidasi secara ketat (harus 5 angka unik). Setelah tombol *Simpan* ditekan, UI memicu *endpoint* backend, dan secara halus me- *reload* status aplikasi untuk membongkar blokir halaman utama.

### E. Lapisan Frontend: Pembersihan UI Berbasis Kesadaran (Visual Pruning)
**File Disentuh:** `frontend-v2/src/layouts/Sidebar.jsx`
- **Kode Lama:** Merender semua *item* navigasi secara generik dari `sidebar.json`.
- **Kode Baru:**
  Diinjeksikan *filter logic* berbasis `isGlobalNode`:
  ```jsx
  const { isGlobalNode } = useAppContext();
  // ...
  if (!isGlobalNode && (item.idx_key === 'FIN-05' || item.idx_key === 'SYS-03')) return null;
  ```
  Menu **Import/Export (FIN-05)** dan **Cabang/Lokasi (SYS-03)** dimatikan secara absolut untuk Node Lokal, karena hanya Node Global (Pusat) yang berhak mengatur *whitelist* cabang eksternal dan melahap antrean *import* data dari daerah.

---

## 3. Topologi Arsitektur (Validasi Kesesuaian Offline-to-Online)

Terdapat pertanyaan krusial dalam audit ini: *"Apakah menanamkan Identitas di tabel `settings` database itu aman jika sistem dionline-kan?"*

**Jawaban dan Validasi:**
Pola desain ini **sangat aman dan terkalibrasi secara presisi** untuk topologi **Offline-to-Online Sync**.
1. Aplikasi (Node) berjalan pada mesin lokal atau server spesifik, memiliki *database SQLite lokal* miliknya sendiri.
2. Di dalam *database lokal* inilah tabel `settings` menahan konfigurasi `current_branch_id`. Tabel ini berfungsi sama seperti *file* `.env` fisik.
3. Transaksi baru dibuat dengan identitas cabang lokal, divalidasi dengan `foreign_keys` lokal, lalu dilontarkan (dikirim/disinkronisasi) ke *Database Online* di Cloud.
4. Karena file `settings` tidak dibagikan *ke* lintas-cabang (karena murni milik Node fisik tersebut), maka tidak ada bentrokan identitas.

### Mekanisme Whitelist Pusat (The Guardian HQ)
Pusat juga menggunakan sistem yang sama. Namun ketika setup awal selesai, Pusat **HANYA** mengenal dirinya sendiri di tabel `branches`.
Pusat **TIDAK AKAN BISA** menyedot atau menerima data dari "Cabang A" secara *default*, sampai Admin Pusat secara manual masuk ke menu `SYS-03` dan mendaftarkan ID Cabang A tersebut. Ini menjaga integritas *Foreign Key* tetap suci, mencegah data "siluman" memasuki sentral *database* Pusat.

---

## 4. Konklusi Penyelesaian Task
Seluruh siklus *Onboarding* aplikasi kini tertata rapi. Perubahan kode dilakukan secara asimtotik tanpa menyentuh satu pun struktur *DDL Schema* milik `runner.py`, menghemat kode, menghilangkan kemungkinan *error dashboard* di mata pengguna baru, dan memastikan arsitektur *Software Stateless Edge* berjalan dengan sempurna. 
*End of Protocol.*
