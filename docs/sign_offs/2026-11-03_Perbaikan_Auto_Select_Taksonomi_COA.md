# SIGN-OFF AUDIT & LAPORAN PENUTUPAN
**Tanggal:** 2026-11-03  
**Modul:** Master COA (OPS-04 / M-004) & Master Kategori Barang (INV-01 / M-146)  
**Target:** `frontend-v2/src/pages/COAPage.jsx` & Audit Paritas Database Produksi (`coffee - REMBRANDT.db`)  
**Status:** **SELESAI & TERVERIFIKASI 100% (ZERO ANOMALY)**

---

### 1. Alasan & Latar Belakang

1. **Cacat Logika Auto-Select Taksonomi di UI:**  
   Pada modal pembuatan akun baru di Master COA (`frontend-v2/src/pages/COAPage.jsx`), terdapat cacat logika saat pengguna memilih Akun Induk (*Parent Account*). Ketika pengguna memilih akun induk dari Kategori 1 (Aset) seperti `1-1400 — PERSEDIAAN & WIP`, *dropdown* Peran Akun / Taksonomi (`anchor_1`) secara keliru melompat ke opsi non-header pertama di kategori tersebut, yaitu `ROLE_CASH_PHYSICAL` ("Kas Fisik / Brankas Tunai").  
   Penyebabnya: Seluruh akun induk di database memiliki nilai `anchor_1 = 'ROLE_HEADER'`. Kondisi lama `if (pObj && pObj.anchor_1 !== 'ROLE_HEADER')` selalu bernilai `false`, sehingga sistem langsung jatuh ke *fallback* elemen ke-0 tanpa memeriksa taksonomi dari akun-akun anak yang sudah ada di bawah induk tersebut.

2. **Kebutuhan Audit Paritas Produksi (6 Akun Baru & Kategori Barang):**  
   Pengguna menginput 6 akun COA baru untuk memisahkan lini bisnis Retail (Perkakas & Material) dan Furniture Jadi (Produk Standar/Lepas) dari proyek *custom/workshop*. Diperlukan audit langsung secara fisik dan *read-only* ke database produksi `coffee - REMBRANDT.db` untuk memastikan tidak ada anomali, tidak ada pelanggaran *Single Foundation Schema*, serta menjamin integritas akuntansi PSAK dan tata kelola ERP modern.

---

### 2. Logika Sistem

1. **Pewarisan Taksonomi Cerdas Berbasis Saudara Seinduk (*Contextual Sibling Inheritance*):**  
   Ketika akun induk dipilih (`parent_id`), sistem memeriksa apakah terdapat akun anak aktif lain (*sibling*) di bawah induk tersebut yang memiliki taksonomi non-header yang sah (`ROLE_*`).  
   *Contoh:* Induk `11400` memiliki saudara eksisting `1140010` dengan taksonomi `ROLE_INVENTORY`. Maka secara otomatis akun anak baru mewarisi taksonomi `ROLE_INVENTORY` ("Persediaan Barang / Material") tanpa perlu intervensi manual pengguna.

2. **Inferensi Cerdas Berbasis Rumpun Akun (*Smart Root Fallback*):**  
   Jika akun induk belum memiliki anak sama sekali, sistem melakukan inferensi berdasarkan awalan kode akun atau nama induk:
   * `114` / `PERSEDIAAN` $\rightarrow$ `ROLE_INVENTORY`
   * `111` / `BANK` $\rightarrow$ `ROLE_BANK_ACCOUNT`
   * `110` / `KAS` $\rightarrow$ `ROLE_CASH_PHYSICAL`
   * `112` / `PIUTANG` $\rightarrow$ `ROLE_RECEIVABLE_TRADE`
   * `116` / `ASET TETAP` $\rightarrow$ `ROLE_FIXED_ASSET`
   * `220` / `HUTANG USAHA` $\rightarrow$ `ROLE_PAYABLE_TRADE`
   * `222` / `UANG MUKA` $\rightarrow$ `ROLE_CUSTOMER_DP`
   * `223` / `PAJAK` $\rightarrow$ `ROLE_TAX_PAYABLE`
   * `224` / `GAJI` $\rightarrow$ `ROLE_PAYROLL_PAYABLE`
   * `44` / `PENDAPATAN` $\rightarrow$ `ROLE_REVENUE_MAIN`
   * `55` / `HPP` $\rightarrow$ `ROLE_COGS`
   * `66` / `BEBAN` $\rightarrow$ `ROLE_EXPENSE_OPERATIONAL`

3. **Hasil Audit Paritas Fisik Database Produksi (`coffee - REMBRANDT.db`):**
   * **6 Akun Baru:** Seluruhnya terdaftar 100% sah di tabel `coa`:
     * `1140013` (Persediaan Retail) $\rightarrow$ `is_leaf: 1`, `branch_id: 10000`, `anchor_1: ROLE_INVENTORY`
     * `1140014` (Persediaan Furniture Jadi) $\rightarrow$ `is_leaf: 1`, `branch_id: 10000`, `anchor_1: ROLE_INVENTORY`
     * `4410012` (Penjualan Retail) $\rightarrow$ `is_leaf: 1`, `branch_id: 10000`, `anchor_1: ROLE_REVENUE_MAIN`
     * `4410013` (Penjualan Furniture Jadi) $\rightarrow$ `is_leaf: 1`, `branch_id: 10000`, `anchor_1: ROLE_REVENUE_MAIN`
     * `5510014` (HPP Retail) $\rightarrow$ `is_leaf: 1`, `branch_id: 10000`, `anchor_1: ROLE_COGS`
     * `5510015` (HPP Furniture Jadi) $\rightarrow$ `is_leaf: 1`, `branch_id: 10000`, `anchor_1: ROLE_COGS`
   * **Integritas Parent:** Ketiga akun induk (`11400`, `44100`, `55100`) otomatis berstatus `is_leaf = 0`.
   * **Jejak Audit Resmi:** Tabel `audit_log` mencatat lengkap aksi `INSERT` untuk seluruh akun oleh user `ADMIN01` pada branch `10000`.
   * **Tautan Kategori Barang (`inv_categories`):**
     * `KATRMB-XXX013` (RETAIL) tertaut sempurna ke: Persediaan `1140013`, HPP `5510014`, Penjualan `4410012`.
     * `KATRMB-XXX014` (FURNITURE JADI) tertaut sempurna ke: Persediaan `1140014`, HPP `5510015`, Penjualan `4410013`.
   * **Akun Cadangan `4410014` (ID 195):** Berstatus "non alokasi" dengan `0 transaksi jurnal`, siap dialihfungsikan di masa depan tanpa mencemari laporan keuangan.

---

### 3. Perbandingan (Old vs New)

**Lokasi Berkas:** [`frontend-v2/src/pages/COAPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/COAPage.jsx#L737-L784)

```javascript
// =======================================================================
// OLD CODE (Cacat: Selalu gagal mewarisi taksonomi parent bertipe ROLE_HEADER)
// =======================================================================
if (pId) {
  const pObj = coaList.find(a => a.id === parseInt(pId));
  if (pObj && pObj.anchor_1 && pObj.anchor_1 !== 'ROLE_HEADER' && allowed.includes(pObj.anchor_1)) {
    nextAnchor = pObj.anchor_1;
  } else {
    // Parent selalu 'ROLE_HEADER', sehingga selalu jatuh ke elemen pertama (Kas Fisik)
    nextAnchor = allowed.find(r => r !== 'ROLE_HEADER') || allowed[0] || '';
  }
} else {
  nextAnchor = allowed.includes('ROLE_HEADER') ? 'ROLE_HEADER' : (allowed[0] || '');
}
```

```javascript
// =======================================================================
// NEW CODE (Solusi Aman: Pewarisan Taksonomi Sibling & Inferensi Cerdas)
// =======================================================================
if (pId) {
  const pObj = coaList.find(a => a.id === parseInt(pId));
  if (pObj && pObj.anchor_1 && pObj.anchor_1 !== 'ROLE_HEADER' && allowed.includes(pObj.anchor_1)) {
    nextAnchor = pObj.anchor_1;
  } else {
    // 1. Cari saudara (sibling) di bawah parent yang sama yang sudah memiliki taksonomi sah
    const siblings = coaList.filter(a => a.parent_id === parseInt(pId) && a.is_active === 1 && a.anchor_1 && a.anchor_1 !== 'ROLE_HEADER');
    const matchingSibling = siblings.find(s => allowed.includes(s.anchor_1));
    if (matchingSibling) {
      nextAnchor = matchingSibling.anchor_1;
    } else if (pObj) {
      // 2. Inferensi cerdas dari kode atau nama induk jika belum ada anak
      const pKode = pObj.kode || '';
      const pNama = (pObj.nama || '').toUpperCase();
      if (pKode.startsWith('114') || pNama.includes('PERSEDIAAN')) {
        nextAnchor = 'ROLE_INVENTORY';
      } else if (pKode.startsWith('111') || pNama.includes('BANK')) {
        nextAnchor = 'ROLE_BANK_ACCOUNT';
      } else if (pKode.startsWith('110') || pNama.includes('KAS')) {
        nextAnchor = 'ROLE_CASH_PHYSICAL';
      } else if (pKode.startsWith('112') || pNama.includes('PIUTANG')) {
        nextAnchor = 'ROLE_RECEIVABLE_TRADE';
      } else if (pKode.startsWith('116') || pNama.includes('ASET TETAP')) {
        nextAnchor = 'ROLE_FIXED_ASSET';
      } else if (pKode.startsWith('220') || pNama.includes('HUTANG USAHA')) {
        nextAnchor = 'ROLE_PAYABLE_TRADE';
      } else if (pKode.startsWith('222') || pNama.includes('UANG MUKA')) {
        nextAnchor = 'ROLE_CUSTOMER_DP';
      } else if (pKode.startsWith('223') || pNama.includes('PAJAK')) {
        nextAnchor = 'ROLE_TAX_PAYABLE';
      } else if (pKode.startsWith('224') || pNama.includes('GAJI')) {
        nextAnchor = 'ROLE_PAYROLL_PAYABLE';
      } else if (pKode.startsWith('44') || pNama.includes('PENDAPATAN')) {
        nextAnchor = 'ROLE_REVENUE_MAIN';
      } else if (pKode.startsWith('55') || pNama.includes('HPP')) {
        nextAnchor = 'ROLE_COGS';
      } else if (pKode.startsWith('66') || pNama.includes('BEBAN')) {
        nextAnchor = 'ROLE_EXPENSE_OPERATIONAL';
      } else {
        nextAnchor = allowed.find(r => r !== 'ROLE_HEADER') || allowed[0] || '';
      }
    } else {
      nextAnchor = allowed.find(r => r !== 'ROLE_HEADER') || allowed[0] || '';
    }
  }
} else {
  nextAnchor = allowed.includes('ROLE_HEADER') ? 'ROLE_HEADER' : (allowed[0] || '');
}
```

---

### 4. Pernyataan Penutup (*Sign-Off Statement*)

Audit paritas membuktikan:
1. **Zero Anomaly:** Tidak ditemukan anomali data, tidak ada *orphan insert*, tidak ada *silent backend mutation*, dan tidak ada benturan integritas referensial.
2. **Kaidah Akuntansi PSAK Terpenuhi:** Seluruh akun baru berada pada kategori normal balance dan report type yang sah (Persediaan pada Aset Lancar Neraca, Penjualan pada Pendapatan Laba Rugi, HPP pada Beban Pokok Laba Rugi).
3. **ERP Modern Standar Terjaga:** Pemisahan domain antara proyek custom dan barang retail dagangan berjalan bersih tanpa merusak laporan eksekutif maupun Buku Besar.

