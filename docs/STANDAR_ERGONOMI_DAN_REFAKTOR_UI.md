# STANDAR ERGONOMI DAN REFAKTOR ANTARMUKA (UI/UX REFACTORING GUIDELINES)
> Dokumen ini adalah **pegangan wajib** bagi setiap AI Agent maupun developer sebelum, saat, dan setelah melakukan refaktorisasi antarmuka (baik pada Desktop Utility maupun Web Application Frontend V2).
> **TUJUAN MUTLAK:** Mencegah fenomena *"Refaktor tertulis bagus di kode/teori, namun faktanya ngawur/terpotong di layar fisik."*

---

## 1. LATAR BELAKANG & MASALAH
Dalam pengembangan sistem ERP dan utilitas sistem, sering terjadi kegagalan visual paska-refaktor di mana:
1. **Tulisan Terpotong Siluman (*Clipped Content*):** Elemen atau baris terbawah terpotong oleh batas bawah jendela tanpa memicu *scrollbar*, karena pengembang/AI memasang `overflow: hidden` tanpa menghitung batas tinggi fisik layar pengguna.
2. **Ujung Bawah yang Rumpang (Asimetris):** Kolom-kolom kartu atau panel berhenti pada ketinggian yang acak dan tidak sejajar.
3. **Ilusi Resolusi Tinggi:** Desain diasumsikan berjalan pada layar 1080p/4K tanpa pembesaran (*scaling*), padahal mayoritas lingkungan kerja desktop OS Windows menggunakan resolusi laptop standar (1366x768 atau 1440x900) dengan *DPI scaling* 125%, di mana ruang vertikal aktif hanyalah sekitar **600px - 700px**.

---

## 2. EMPAT HUKUM MUTLAK REFAKTOR UI (ANTI-TERPOTONG & SIMETRIS)

### HUKUM 1: Anggaran Tinggi Baris & Tata Letak Sejajar (*Inline Compact Budgeting*)
- **Aturan:** DILARANG membuat baris informasi bertumpuk atas-bawah (*multiline row layout*) untuk item daftar yang jumlahnya banyak (>10 item) apabila informasi tersebut dapat disusun sejajar secara horizontal (*inline baseline layout*).
- **Standar Angka:**
  - Tinggi 1 baris daftar/tabel konvensional berlabel ganda (Atas-Bawah) = `~40px` -> 16 baris = `640px` (Melebihi batas aman vertikal layar).
  - Tinggi 1 baris daftar sejajar (*Inline Baseline*) = `24px - 27px` -> 16 baris = `~400px` (Aman 100% pada resolusi apa pun).
- **Implementasi CSS:**
  ```css
  /* BENAR: Nama file dan path sejajar horizontal dengan pemotongan ellipsis */
  .row-info {
      display: flex;
      align-items: baseline;
      gap: 8px;
      overflow: hidden;
      flex: 1;
      min-width: 0;
  }
  .row-title { font-weight: 600; white-space: nowrap; flex-shrink: 0; }
  .row-sub   { font-family: monospace; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  ```

### HUKUM 2: Haram Pemotongan Tanpa Scroll (*The `overflow: hidden` Trap*)
- **Aturan:** DILARANG KERAS memasang `overflow: hidden` pada kontainer induk yang menampung daftar berurutan, tabel data, atau kartu yang bisa bertambah jumlahnya di masa depan.
- **Standar Solusi:**
  - Kontainer daftar/tabel **WAJIB** menerapkan kombinasi properti: `flex: 1; min-height: 0; overflow-y: auto;`.
  - Properti `min-height: 0` pada *flex child* adalah kunci matematis agar browser mengizinkan kontainer menyusut di layar kecil dan **mengaktifkan scrollbar internal secara otomatis**, BUKAN memotong teks di bawah layar.
- **Prinsip Ergonomi:** Jika konten melampaui batas layar walau hanya 1 piksel, *scrollbar* harus langsung hidup dan siap digulir.

### HUKUM 3: Kesimetrisan Rata Bawah (*Symmetrical Vertical Stretching*)
- **Aturan:** Dalam susunan multi-kolom (misalnya 2 atau 3 kolom berdampingan), kolom-kolom dilarang memiliki ujung bawah yang menggantung tidak rata.
- **Standar Solusi:**
  - Kotak/panel terakhir pada setiap kolom wajib diberi penanda kelas pembentang (`.stretch-box` / `flex-1 min-h-0 display: flex flex-col`).
  - Efek: Berapa pun jumlah item di dalam kotak atasnya, kotak terbawah di setiap kolom akan meregang tegak lurus hingga menyentuh garis dasar (*baseline*) yang sama persis di lantai bawah layar.

### HUKUM 4: Verifikasi Matematis Resolusi Kerja (600px Rule)
- Sebelum menyetujui atau merilis perubahan antarmuka, hitung alokasi vertikal maksimal dengan rumus:
  $$\text{Total Tinggi} = \text{Toolbar (50px)} + \text{Header Kotak (36px)} + (\text{Jumlah Baris} \times \text{Tinggi Baris}) + \text{Padding}$$
- **Batas Aman Tanpa Scroll:** $\le 580\text{px}$.
- **Jika Hitungan > 580px:** Maka desain WAJIB diuji bahwa `overflow-y: auto` bekerja sempurna dan tidak ada teks yang tertutup panel/dock/taskbar.

---

## 3. CHECKLIST WAJIB SEBELUM SIGN-OFF REFAKTOR UI
Setiap agen AI atau pengembang yang melakukan pekerjaan refaktor tampilan wajib menceklis poin-poin berikut sebelum menyatakan tugas selesai:

- [ ] **Zero Clipped Text:** Telah dipastikan tidak ada huruf, kata, atau baris terbawah yang terpotong oleh batas layar atau *floating action dock*.
- [ ] **Active Overflow Fallback:** Kontainer daftar memiliki `min-height: 0` dan `overflow-y: auto` sehingga apabila data bertambah, scrollbar internal langsung aktif.
- [ ] **100% Simetris:** Susunan jendela/kolom kiri, tengah, dan kanan berakhir pada garis horizontal bawah yang sama persis.
- [ ] **Inline Compact Efficiency:** Informasi sekunder (path, kode referensi, deskripsi panjang) dikemas secara *inline* dengan `text-overflow: ellipsis`, bukan membatalkan *compactness* dengan baris baru.
- [ ] **Poka-Yoke Resolusi:** Sudah diverifikasi aman untuk resolusi layar vertikal rendah (`~600px` usable viewport).

---
*Dokumen ini mengikat seluruh modul antarmuka di dalam proyek COFFEE AUDIT 2.*
