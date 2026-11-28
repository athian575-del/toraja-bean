# CATATAN ARSITEKTUR DOMAIN: FLEKSIBILITAS PENJUALAN ITEM & PROYEK
**Tanggal:** 2026-11-03  
**Status:** OWNER POLICY DIRECTIVE (Pengingat Domain Sistem)  
**Tujuan:** Catatan pengingat arsitektur dan filosofi operasional ERP (bukan beban rules kaku) agar sistem dan agen selalu memahami fleksibilitas model bisnis pengguna.

---

## 1. Amanat & Prinsip Pemilik Bisnis (Verbatim Reminder)

> *"Walaupun perusahaan konstruksi, sangat mungkin jika mereka juga menjual sesuatu — lem, keramik, obeng — kan tidak ada larangan, atau bisa juga item itu seperti barang spesifik tertentu walau berbeda, saya rasa tidak ada masalah.*  
> *Penjualan kusen jendela — penjualan laci — meja kantor — meja kopi — nakas — kan bebas, mau ada 100.000.000 item juga boleh."*

---

## 2. Ketetapan Arsitektur Sistem

1. **Ketiadaan Batasan Usaha Buatan (*No Artificial Business Boundaries*):**
   * Walaupun klasifikasi utama perusahaan adalah kontraktor, renovasi, atau interior fit-out, sistem **tidak boleh melarang atau membatasi** perusahaan untuk melakukan transaksi penjualan barang fisik lepasan (dagang/trading/retail).
   * Perusahaan bebas penuh menjual barang eceran, perkakas, alat kerja, material sisa/material lepasan (lem, keramik, obeng, cat, semen, aksesoris fitting).

2. **Kebebasan Penuh Master Item Barang (`inv_items`):**
   * Master item inventori bebas menampung item dalam jumlah berapapun (dari satu item hingga ratusan ribu/jutaan item).
   * Produk spesifik lepasan—seperti kusen jendela, daun pintu, laci custom, meja kantor, meja kopi, nakas, rak display—dapat didaftarkan sebagai master item independen dan ditagihkan melalui Faktur Penjualan per baris item.

3. **Koeksistensi Dua Pintu Operasional (Dual Operational Path):**
   Sistem mendukung dua jalur penagihan yang saling melengkapi tanpa saling meniadakan:
   * **Jalur Kwitansi & Termin Proyek (`ContractorBilling`):**  
     Digunakan untuk penagihan borongan proyek berbasis kontrak SPK, tahapan termin progres fisik (BAP), potongan uang muka berkala, dan retensi garansi 5%.
   * **Jalur Faktur Penjualan Komersial (`sales_invoices`):**  
     Digunakan untuk penjualan barang per item (Qty $\times$ Harga Satuan) yang memotong stok inventori gudang secara otomatis, baik untuk barang standar toko maupun produk furniture spesifik.

4. **Pedoman Agen AI & Pengembang Sistem:**
   * Agen AI dilarang berasumsi atau membatasi pengguna dengan dalih "perusahaan konstruksi tidak seharusnya memakai faktur item barang".
   * Keduanya adalah jalur resmi yang sah, dan keputusan penggunaan modul sepenuhnya berada di bawah otoritas operasional pengguna.

