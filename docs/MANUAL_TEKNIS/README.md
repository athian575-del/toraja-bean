# MANUAL BOOKS — PIAGAM & STATUS PROYEK
### coffee.co GL | RC29-v7 / DBV-84 | Dibuka: 2026-09-18

> **BACA FILE INI PERTAMA** sebelum menulis/melanjutkan bab mana pun.

---

## ATURAN 1 (WAJIB): DOKUMEN LAMA BOLEH DIBACA, DILARANG DIPERCAYA UTUH
Semua dokumen lama (`docs/`, `PANDUAN/`, `*_AUDIT_REPORT.md`, dll.) **belum
ter-update dan boleh SALAH**. Perannya hanya: petunjuk arah, istilah, draft mentah.
**Setiap fakta wajib diverifikasi ulang ke kode sebelum masuk ke buku.**

### Hierarki Sumber Kebenaran (dari terkuat):
1. Kode aktual: `routes/`, `core/`, `payroll/`, `banking/`, `gl_engine/`, `rab/`, `frontend-v2/src/`
2. `migrations/runner.py` (skema DB — Single Foundation, CREATE only)
3. `config/sidebar.json` (menu & kode modul; dijaga `tests/test_menu_module_map.py`)
4. `tests/` (bukti perilaku teruji)
5. Dokumen lama (`docs/`, `PANDUAN/`) → **lead saja, bukan bukti**

### Konsekuensi penulisan:
- Setiap bab mencantumkan sumber verifikasi (file kode + tanggal verifikasi).
- Fakta tak terverifikasi wajib ditandai `⚠️ UNVERIFIED` — dilarang mengarang.
- Percobaan UI yang butuh screenshot ditandai `📷 [PERLU SCREENSHOT]`.
- Setiap konflik dokumen lama vs kode dicatat di tabel Drift Documentation
  (file `01_OUTLINE_MANUAL_USER.md`).

## ATURAN 2: FORMAT BAB
- Manual User: ikuti `../PANDUAN/TEMPLATE_PANDUAN.md` (5 seksi: Lokasi Menu,
  Prinsip, Langkah, Logika Balik Layar, Matriks Keputusan) — TAPI label menu &
  kode modul diambil dari `config/sidebar.json`, bukan dari dokumen lama.
- Manual Teknis: tabel endpoint + sumber file + invariant + diagram keterkaitan.

## ATURAN 4: REDAKSI BUKU UTUH
- Buku ditulis utuh dari fakta yang diverifikasi ke kode (verbatim dari temuan kode).
- Klaim dokumen lama yang bertentangan dengan kode = **OUTDATED**, tidak boleh
  dipertahankan di dalam isi buku.
- SATU-SATUNYA pengecualian: bila klaim lama berpotensi membuat user salah
  menggunakan menu/modul, tambahkan kotak **"⚠️ Catatan Pembaruan"** singkat
  (format: klaim lama → kondisi benar) di bab terkait.
- Tabel Drift Documentation tetap hidup di `01_OUTLINE_MANUAL_USER.md`
  (pelacakan internal), BUKAN bagian isi buku.

## ATURAN 3: SKALA & KEJUJURAN
- Menulis penuh = 2–4 bab per sesi (batas verifikasi kode yang jujur).
- Progres dicatat di bawah; jangan klaim selesai tanpa file yang ada.

---

## STRUKTUR FOLDER
```
MANUAL_BOOKS/
├── README.md                          ← file ini (piagam)
├── 00_OUTLINE_MANUAL_TEKNIS.md        ← daftar isi buku teknis + doctrine
├── 01_OUTLINE_MANUAL_USER.md          ← daftar isi buku user + drift table
├── 02_POC_MODUL_FIN-02_JURNAL_UMUM.md ← contoh standar kualitas (FIN-02, 2 versi)
├── USER/                              ← bab manual pengguna (per bagian)
│   └── BAGIAN-05_AKUNTANSI.md         ← bab 18–21 (FIN-03/04/05/06/09)
└── TEKNIS/                            ← bab manual teknis (per blok)
    └── C-11_BLOK-FIN.md               ← COA, transaksi, saldo awal, periode
```

## STATUS PROGRES (update setiap sesi)
| Bagian | User Manual | Teknis |
|---|---|---|
| FIN (Akuntansi) | ✅ bab 17–21 (bab 17 = PoC) | ✅ C-11 (+PoC FIN-02) |
| BNK (Perbankan/Kas) | ✅ bab 7–13 (`USER/BAGIAN-03_PERBANKAN.md`) | ⬜ |
| PUR/SAL (Beli/Jual) | ✅ bab 14–16 (`USER/BAGIAN-04_PEMBELIAN_PENJUALAN.md`, termasuk PO-match & Instant Cash) | ⬜ |
| Blok | Status Teknis |
|---|---|
| C-11 FIN | ✅ `TEKNIS/C-11_BLOK-FIN.md` (+PoC FIN-02) |
| C-12 BNK | ✅ `TEKNIS/C-12_BLOK-BNK.md` |
| C-13 PUR/SAL | ✅ `TEKNIS/C-13_BLOK-PUR-SAL.md` |
| C-14 PAY | ✅ `TEKNIS/C-14_BLOK-PAY.md` |
| C-15 INV/AST/RAB | ✅ `TEKNIS/C-15_BLOK-INV-AST-RAB.md` |
| C-16 REP | ✅ `TEKNIS/C-16_BLOK-REP.md` |
| C-17 SYS/MIG | ✅ `TEKNIS/C-17_BLOK-SYS-MIG.md` |
| C-18 Indeks API | ✅ `TEKNIS/C-18_LAMPIRAN-API-INDEX.md` — 450/450 endpoint (dihasilkan mekanis dari kode) |

**STATUS BUKU UTUH: ✅ `01_MANUAL_USER_UTUH.md` — 1.316 baris, BAB 38/38 tanpa hilang/dobel, 3 lampiran (Glosarium, Rujukan Test, Peta Kode Menu).**

**STATUS MANUAL PENGGUNA (file bagian): ✅ 38/38 BAB.** Manual Teknis: ✅ SELESAI C-11..C-18.
Antrian sisa: (opsional) versi HTML/printable, integrasi ke menu bantuan in-app (FIN-07) — butuh keputusan owner; screenshot 📷 tetap menunggu owner.

## TEMUAN (lapisan prapenulisan — SELESAI 2026-09-18)
| File | Isi | Status |
|---|---|---|
| `TEMUAN/00_INVENTORY_MODUL.md` | Inventaris 33 router / 450 endpoint / 59 halaman / 10 blok + 5 temuan anomali registry | ✅ |
| `TEMUAN/01_PETA_PENOMORAN.md` | 38 entitas penomoran + format + risiko | ✅ |
| `TEMUAN/BUG_FOUND.md` | 4 indikasi bug (BUG-01..03, LOW-01) + 4 pengamatan (OBS-T1..T4) | ✅ berjalan |
