# MANUAL BOOK PENGGUNA — BAGIAN 9: RAB (RAB-01)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `rab/routes.py` (31 EP), `rab/services.py`, halaman `RabPage.jsx`, plus laporan realisasi dari `purchase_order_api.py` (`/purchase/reports/rab-realization`).*

> [!NOTE]
> Sidebar hanya menampilkan 1 menu (`RAB-01 Estimasi RAB`), tetapi di baliknya ada
> hierarki lengkap: **Proyek → Versi → Fase → Kelompok Pekerjaan → Item → Komponen**.
> Master resep **AHS** (Analisa Harga Satuan) dan **Satuan** juga dikelola di sini.

---

## BAB 31 — ESTIMASI RAB (RAB-01)

### 1. Lokasi Modul
* **Kode Modul**: `RAB-01` | Halaman: `RabPage.jsx` 📷
* Konsep di layar: **Kode Versi, No Versi** (RAB ber-versioning — setiap revisi tersimpan sebagai versi baru)

### 2. Prinsip Dasar
RAB = anggaran belanja proyek dari hulu ke hilir. Struktur (semua via API riil):
1. **Proyek RAB** (`RAB-YYMM-###`) — bisa terpisah/diikat ke cost center OPS-01.
2. **Versi** — setiap revisi anggaran jadi versi baru (nomor versi naik); versi
   tertentu bisa **di-approve** (mengunci versi sebagai dasar).
3. **Fase** → **Kelompok Pekerjaan** → **Item Pekerjaan** → **Komponen** (material/upah
   per item).
4. **AHS** (Analisa Harga Satuan) = "resep" standar per m² / m³ / unit — dipanggil
   ke item via `import-ahs`, boleh diaktifkan/nonaktifkan (toggle).
5. **Rekap** versi = ringkasan total per fase/kelompok.
6. **Realisasi**: laporan `rab-realization` menyandingkan anggaran vs belanja nyata
   (dari PO/faktur proyek).

> [!IMPORTANT]
> - Jangan edit versi yang sudah **approve** — buat versi baru sebagai revisi.
> - Kontrol proyek: bandingkan **rekap anggaran vs realisasi** secara rutin;
>   belanja tanpa anggaran akan terlihat di sini.

### 3. Langkah Kerja 📷
1. Buka **Estimasi RAB** → buat **Proyek RAB** (atau pilih yang ada).
2. Buat **Versi** pertama → susun **Fase** → **Kelompok** → **Item**.
3. Isi item manual ATAU panggil **AHS** (`import-ahs`) agar komponen material/upah terisi otomatis.
4. Cek **Rekap** versi → yakin? **Approve** versi (anggaran resmi proyek).
5. Revisi = buat versi baru (versi lama tetap terbaca sebagai riwayat).
6. Saat proyek berjalan: pantau **Realisasi vs RAB** dari sisi pembelian (Bab 14).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Anggaran berubah di tengah proyek | Versi baru + approve ulang — jangan ubah versi terkunci |
| Item pekerjaan berulang antar proyek | Simpan sebagai AHS (resep) lalu panggil `import-ahs` |
| Proyek membengkak | Cek rekap per fase untuk melokalisasi pembengkakan + bandingkan realisasi |

---
*Selesai Bagian 9 RAB (bab 31).*
