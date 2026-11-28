# MANUAL BOOK PENGGUNA — BAGIAN 7: PERSEDIAAN (INV)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/inventory_api.py` (34 EP), `routes/inventory_return_api.py` (4 EP, WS-7), halaman `InventoryItemsPage/InventoryCategoriesPage/InventoryLocationsPage/InventoryMovementsPage/InventoryStocktakePage.jsx`, test `test_no_negative_inventory.py`.*

---

## BAB 27 — MUTASI BARANG (INV-03) & STOCK OPNAME (INV-04)

### 1. Lokasi Modul
* **Kode**: `INV-03` / `INV-04` | Halaman: `InventoryMovementsPage.jsx`, `InventoryStocktakePage.jsx` 📷
* Kolom mutasi: **Tanggal, No. Mutasi, (badge jenis), item, lokasi** — kolom stocktake: **Tanggal, No Dokumen, Lokasi, Jumlah Item, Status, Catatan**

### 2. Prinsip Dasar
Semua perpindahan barang terekam sebagai **mutasi** (`IVM-YYMM-#####`) dengan 5 jenis
resmi (badge warna di layar):

| Badge | Arti | Efek Stok |
|---|---|---|
| **Barang Masuk (IN)** | Penerimaan barang | Stok + |
| **Barang Keluar (OUT)** | Pengeluaran/penjualan/proyek | Stok − |
| **Adjust Masuk (ADJ+)** | Koreksi kelebihan hasil opname | Stok + |
| **Adjust Keluar (ADJ−)** | Koreksi kekurangan/kehilangan | Stok − |
| **Transfer Gudang** | Pindah lokasi | Stok pindah, total tetap |

Stock Opname (`STK-YYMM-#####`) = penghitungan fisik per lokasi → selisih jadi
ADJ+/ADJ− setelah di-Post.

> [!IMPORTANT]
> - **Stok tidak boleh negatif** — sistem menolak pengeluaran melebihi stok
>   (terverifikasi `tests/test_no_negative_inventory.py`).
> - Stocktake berstatus DRAFT bisa disunting; setelah **Post**, selisih menjadi
>   jurnal/penyesuaian resmi. Stocktake DRAFT juga MEMBLOKIR tutup buku (checklist FIN-09).
> - Mutasi proyek bisa **dikembalikan** lewat menu retur material proyek (WS-7) —
>   barang kembali ke stok dengan jejak dokumen.

### 3. Langkah Kerja 📷
**A. Mutasi manual:**
1. Buka **Mutasi Barang** → tambah → pilih jenis (IN/OUT/ADJ/TRANSFER).
2. Pilih item + lot + lokasi asal/tujuan + kuantitas → simpan (nomor `IVM-…` otomatis).
3. Salah catat? **Void** mutasi (tercatat; stok dikembalikan).

**B. Stock Opname:**
4. Buka **Stock Opname** → buat dokumen baru per lokasi → sistem menyiapkan daftar item lokasi tsb.
5. (Alternatif massal) unduh **template stocktake** → isi hitungan fisik → impor.
6. Cocokkan hitungan fisik vs sistem → klik **Post** → selisih otomatis jadi ADJ+/ADJ−.
7. Setelah Posting, stocktake terkunci; **Void** khusus tersedia bila salah posting (jejak tetap ada).

### 4. Logika di Balik Layar (tanpa kode)
* **FIFO**: keluaran barang mengambil lot tertua dulu — HPP penjualan mengikuti harga lot tertua.
* **Anti-stok-negatif**: setiap pengeluaran dicek dulu terhadap stok tersedia per lokasi.
* **Konsistensi nilai**: endpoint rekonsiliasi valuasi (`valuation/reconcile`) menyandingkan
  nilai stok sistem vs penjumlahan lot — bahan audit nilai persediaan (REP-08).

### 5. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Barang keluar ditolak "stok kurang" | Cek stok per lot/lokasi; transfer antar-gudang dulu bila salah lokasi |
| Stok sistem ≠ fisik | Jangan ADJ manual asal — buat Stock Opname, sistem yang menghitung selisihnya |
| Barang proyek dikembalikan ke gudang | Menu retur material proyek (WS-7), bukan mutasi IN manual |
| Nilai persediaan curiga | Cek REP-08 (Nilai Persediaan) + valuation/reconcile |
| Tutup buku terblokir stocktake DRAFT | Posting atau void stocktake itu dulu |

---
*Selesai Bagian 7 Persediaan (bab 27). Berikutnya otomatis: Bagian 8 Penggajian (PAY-01..04).*
