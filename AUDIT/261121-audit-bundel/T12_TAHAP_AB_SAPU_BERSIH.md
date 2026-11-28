# TIKET T-12 — AUDIT VERBATIM & USULAN DESAIN (TAHAP A & B — STRICT READ-ONLY)

**Tanggal:** 2026-11-19  
**Tiket:** `T-12` — Sapu Bersih Proyek, Payroll, Hygiene & Build (`F-07` poin 3 & 4, `F-27` sisa, `F-23` sisa, `F-21` poin 2, `F-62`, `F-09`, serta Inventaris Backfill Log `T-10`)  
**Mode:** **STRICT READ-ONLY** (0 perubahan pada kode sumber, test, konfigurasi, `00_LOG_TEMUAN_DAN_KEPUTUSAN.md`, maupun database mana pun)  
**Target Keputusan Menunggu Otorisasi:** **`K-15`**

---

## 1. RINGKASAN KEPATUHAN STRICT READ-ONLY & SHA256 DB PRODUCTION

1. **Verifikasi Proses Server Lokal:**
   Pemeriksaan proses `python*` dan `uvicorn*` pada awal sesi hanya menemukan 1 proses IDE language server (`PID 18716`: `run-jedi-language-server.py`). Server aplikasi (`run_coffee.pyw` / `uvicorn`) **tidak berjalan**.
2. **Akses Database Production:**
   Seluruh kueri baca ke [coffee - REMBRANDT.db](file:///c:/Users/athia/Documents/00CEPLOK%201/dbx/coffee%20-%20REMBRANDT.db) dijalankan eksklusif melalui SQLite Read-Only URI (`file:dbx/coffee - REMBRANDT.db?mode=ro`) disertai `PRAGMA query_only = ON`.
3. **Verifikasi SHA256 DB Production (Sebelum & Sesudah Kueri Baca):**
   Baseline aktif pasca `T-11`: `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`.

```text
=== BEFORE (Awal Sesi) ===
Algorithm : SHA256
Hash      : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db

Process Check:
ProcessId   : 18716
Name        : python.exe
CommandLine : C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\extensions\ms-python.python-2026.4.0-universal\python_files\run-jedi-language-server.py

=== AFTER (Sesudah Seluruh Kueri Baca & Sebelum Penulisan Laporan) ===
Algorithm : SHA256
Hash      : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Status: **IDENTIK 100%** (`0` byte mutasi).

---

## 2. TAHAP A — INSPEKSI VERBATIM & FORENSIK

### 2.0. DDL Eksisting Terkait ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) — `[FULL FROZEN FILE]`)

#### A. Tabel `settings` (`L157-165`)
```sql
157:     CREATE TABLE IF NOT EXISTS settings (
158:         key        TEXT PRIMARY KEY NOT NULL,
159:         value      TEXT NOT NULL DEFAULT '',
160:         created_at TEXT DEFAULT CURRENT_TIMESTAMP,
161:         created_by TEXT DEFAULT 'system',
162:         updated_at TEXT DEFAULT NULL,
163:         updated_by TEXT DEFAULT NULL,
164:         link_02 TEXT DEFAULT NULL
165:     );
```

#### B. Tabel `cost_centers` (`L451-474`)
```sql
451:     CREATE TABLE IF NOT EXISTS cost_centers (
452:         kode          TEXT PRIMARY KEY NOT NULL,
453:         nama          TEXT NOT NULL,
454:         keterangan    TEXT DEFAULT '',
455:         status        TEXT DEFAULT 'Aktif',
456:         tgl_mulai     TEXT DEFAULT '',
457:         tgl_selesai   TEXT DEFAULT '',
458:         nilai_kontrak INTEGER DEFAULT 0,
459:         tipe          TEXT DEFAULT '',
460:         customer_kode TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
461:         lokasi        TEXT DEFAULT '',
462:         no_ref_eksternal  TEXT DEFAULT '',
463:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
464:         created_by    TEXT DEFAULT 'system',
465:         updated_at    TEXT DEFAULT NULL,
466:         updated_by    TEXT DEFAULT NULL,
467:         version       INTEGER NOT NULL DEFAULT 1,
468:         is_active     INTEGER DEFAULT 1,
469:         anchor_1      TEXT DEFAULT NULL,
470:         anchor_2      TEXT DEFAULT NULL,
471:         branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
472:         link_01       TEXT DEFAULT NULL,
473:         link_02       TEXT DEFAULT NULL
474:     );
```

#### C. Tabel `employees` & `workers` (`L887-987`)
```sql
887:     CREATE TABLE IF NOT EXISTS employees (
888:         id                     INTEGER PRIMARY KEY AUTOINCREMENT,
889:         kode                   TEXT UNIQUE NOT NULL,
890:         nama                   TEXT NOT NULL,
891:         jabatan                TEXT DEFAULT '',
892:         divisi                 TEXT DEFAULT '',
893:         no_ktp                 TEXT DEFAULT '',
894:         npwp                   TEXT DEFAULT '',
895:         npwp_ada               INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
896:         no_telp                TEXT DEFAULT '',
897:         kontak_darurat_nama    TEXT DEFAULT '',
898:         kontak_darurat_telp    TEXT DEFAULT '',
899:         golongan_darah         TEXT DEFAULT '',
900:         email                  TEXT DEFAULT NULL,
901:         alamat                 TEXT DEFAULT '',
902:         kota                   TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
903:         provinsi               TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
904:         kode_pos               TEXT DEFAULT '', -- Bukti Potong PPh 21 Tahunan (A1) Compliance
905:         foto_ktp               TEXT DEFAULT '',
906:         jenis_pegawai          TEXT DEFAULT NULL CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap')),
907:         status_ptkp            TEXT DEFAULT NULL,
908:         gaji_pokok             INTEGER DEFAULT 0,
909:         tunj_jabatan_standar   INTEGER DEFAULT 0,
910:         tunj_transport_standar INTEGER DEFAULT 0,
911:         tunj_makan_standar     INTEGER DEFAULT 0,
912:         tgl_masuk              TEXT DEFAULT NULL,
913:         status                 TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
914:         ikut_bpjs_kes          INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
915:         no_bpjs_kes            TEXT DEFAULT NULL,
916:         ikut_bpjs_tk           INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
917:         no_bpjs_tk             TEXT DEFAULT NULL,
918:         kelas_risiko_jkk       TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
919:         is_active              INTEGER DEFAULT 1,
920:         tgl_lahir              TEXT DEFAULT NULL,
921:         tgl_keluar             TEXT DEFAULT NULL,
922:         alasan_keluar          TEXT DEFAULT '',
923:         bank_nama              TEXT DEFAULT '', -- TO BE DEPRECATED
924:         bank_rekening          TEXT DEFAULT '', -- TO BE DEPRECATED
925:         bank_atas_nama         TEXT DEFAULT '', -- TO BE DEPRECATED
926:         coa_beban_gaji_kode    TEXT DEFAULT NULL,
927:         coa_hutang_gaji_kode   TEXT DEFAULT NULL,
928:         coa_kasbon_kode        TEXT DEFAULT NULL,
929:         anchor_1               TEXT DEFAULT NULL,
930:         anchor_2               TEXT DEFAULT NULL,
931:         kat_emp                TEXT DEFAULT 'EMPLOYEE',
932:         created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
933:         created_by             TEXT DEFAULT 'system',
934:         updated_at             TEXT DEFAULT NULL,
935:         updated_by             TEXT DEFAULT NULL,
936:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
937:         link_02 TEXT DEFAULT NULL
938:     );
939: 
940:     CREATE TABLE IF NOT EXISTS workers (
941:         id                  INTEGER PRIMARY KEY AUTOINCREMENT,
942:         kode                TEXT NOT NULL UNIQUE,
943:         nama                TEXT NOT NULL,
944:         keahlian            TEXT DEFAULT '',
945:         no_ktp              TEXT DEFAULT '',
946:         npwp                TEXT DEFAULT '',
947:         npwp_ada            INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
948:         no_telp             TEXT DEFAULT '',
949:         alamat              TEXT DEFAULT '',
950:         kota                TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
951:         provinsi            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
952:         kode_pos            TEXT DEFAULT '', -- Bukti Potong PPh 21 Tenaga Ahli/Harian Lepas Compliance
953:         tgl_lahir           TEXT DEFAULT NULL,
954:         tgl_masuk           TEXT DEFAULT NULL,
955:         tgl_keluar          TEXT DEFAULT NULL,
956:         alasan_keluar       TEXT DEFAULT '',
957:         status              TEXT NOT NULL DEFAULT 'Aktif' CHECK (status IN ('Aktif','Non-Aktif')),
958:         jenis_pegawai       TEXT NOT NULL DEFAULT 'Harian' CHECK (jenis_pegawai IN ('Tetap','Tidak Tetap','Harian')),
959:         status_ptkp         TEXT DEFAULT NULL,
960:         ikut_bpjs_kes       INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_kes IN (0,1)),
961:         no_bpjs_kes         TEXT DEFAULT NULL,
962:         ikut_bpjs_tk        INTEGER NOT NULL DEFAULT 0 CHECK (ikut_bpjs_tk IN (0,1)),
963:         no_bpjs_tk          TEXT DEFAULT NULL,
964:         kelas_risiko_jkk    TEXT NOT NULL DEFAULT '4' CHECK (kelas_risiko_jkk IN ('1','2','3','4','5')),
965:         bank_nama           TEXT DEFAULT '',
966:         bank_rekening       TEXT DEFAULT '',
967:         bank_atas_nama      TEXT DEFAULT '',
968:         upah_harian         INTEGER DEFAULT 0,
969:         uang_makan_harian   INTEGER DEFAULT 0,
970:         upah_lembur_jam     INTEGER DEFAULT 0,
971:         foto_ktp            TEXT DEFAULT '',
972:         nama_kontak_darurat TEXT DEFAULT '',
973:         telp_kontak_darurat TEXT DEFAULT '',
974:         is_active           INTEGER DEFAULT 1,
975:         coa_beban_gaji_kode TEXT DEFAULT NULL,
976:         coa_hutang_gaji_kode TEXT DEFAULT NULL,
977:         coa_kasbon_kode     TEXT DEFAULT NULL,
978:         anchor_1            TEXT DEFAULT NULL,
979:         anchor_2            TEXT DEFAULT NULL,
980:         kat_emp             TEXT DEFAULT 'WORKER',
981:         created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
982:         created_by          TEXT DEFAULT 'system',
983:         updated_at          TEXT DEFAULT NULL,
984:         updated_by          TEXT DEFAULT NULL,
985:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
986:         link_02 TEXT DEFAULT NULL
987:     );
```

#### D. Tabel `petty_cash` & `petty_cash_lines` (`L1246-1302`)
```sql
1246:     CREATE TABLE IF NOT EXISTS petty_cash (
1247:         index_id             TEXT PRIMARY KEY NOT NULL,
1248:         tanggal              TEXT NOT NULL,
1249:         tipe                 TEXT NOT NULL CHECK(tipe IN('KELUAR','PERTANGGUNGJAWABAN','KONVERSI_KASBON')),
1250:         employee_kode        TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE RESTRICT,
1251:         worker_kode          TEXT DEFAULT NULL REFERENCES workers(kode)   ON DELETE RESTRICT,
1252:         pemegang_inisial     TEXT DEFAULT '',
1253:         nominal              INTEGER NOT NULL,
1254:         keterangan           TEXT DEFAULT '',
1255:         cost_center          TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1256:         status               TEXT DEFAULT 'PENDING'
1257:                              CHECK(status IN ('PENDING','OUTSTANDING','PARTIAL','LUNAS','VOID','KONVERSI')),
1258:         ref_bank_index       TEXT DEFAULT NULL,
1259:         ref_kasbon_kode      TEXT DEFAULT NULL REFERENCES kasbon(kode) ON DELETE RESTRICT,
1260:         created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
1261:         created_by           TEXT DEFAULT 'system',
1262:         posted_at            TEXT DEFAULT '',
1263:         posted_by            TEXT DEFAULT '',
1264:         is_void              INTEGER DEFAULT 0,
1265:         is_synced            INTEGER NOT NULL DEFAULT 0,
1266:         synced_at            TEXT DEFAULT NULL,
1267:         updated_at           TEXT DEFAULT NULL,
1268:         updated_by           TEXT DEFAULT NULL,
1269:         version              INTEGER NOT NULL DEFAULT 1,
1270:         is_active            INTEGER DEFAULT 1,
1271:         anchor_1             TEXT DEFAULT NULL,
1272:         anchor_2             TEXT DEFAULT NULL,
1273:         -- WAJIB: Identitas Node Cabang untuk isolasi & pelacakan (Traceability) di Merge Engine Pusat.
1274:         -- Mencegah klaim kas kecil hilang/yatim piatu dan mempertahankan asas desentralisasi.
1275:         branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1276:         bank_account_kode    TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
1277:         sumber_dana_kode     TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
1278:         -- [ALIAS RETIRED] link_01 was previously aliased for sumber_coa_kode. Now superseded by bank_account_kode.
1279:         link_01              TEXT DEFAULT NULL,
1280:         link_02              TEXT DEFAULT NULL,
1281:         print_count INTEGER DEFAULT 0,
1282:         last_printed_at TEXT DEFAULT '',
1283:         FOREIGN KEY (ref_bank_index, branch_id)
1284:             REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT
1285:     );
1286: 
1287:     CREATE TABLE IF NOT EXISTS petty_cash_lines (
1288:         petty_cash_index_id TEXT NOT NULL REFERENCES petty_cash(index_id)    ON DELETE RESTRICT,
1289:         id            INTEGER NOT NULL,
1290:         tanggal_nota  TEXT NOT NULL,
1291:         no_nota       TEXT DEFAULT '',
1292:         keterangan    TEXT NOT NULL,
1293:         nominal       INTEGER NOT NULL,
1294:         coa_kode      TEXT NOT NULL REFERENCES coa(kode)            ON DELETE RESTRICT,
1295:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1296:         rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE RESTRICT,
1297:         rab_ref_meta  TEXT DEFAULT '',
1298:         created_by    TEXT DEFAULT 'system',
1299:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
1300:         link_02 TEXT DEFAULT NULL,
1301:         PRIMARY KEY (petty_cash_index_id, id)
1302:     );
```
*(Catatan koreksi penulisan label nomor baris di atas: baris 1269 adalah baris langsung sesudah 1268 tanpa baris terlewati).*

#### E. Tabel `purchase_invoices` & `purchase_invoice_lines` (`L1386-1444`)
```sql
1386:     CREATE TABLE IF NOT EXISTS purchase_invoices (
1387:         kode                  TEXT PRIMARY KEY NOT NULL,
1388:         tanggal               TEXT NOT NULL,
1389:         tanggal_jatuh         TEXT DEFAULT '',
1390:         vendor_kode           TEXT NOT NULL REFERENCES vendors(kode),
1391:         cost_center           TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1392:         mata_uang_kode        TEXT DEFAULT 'IDR',
1393:         kurs                  TEXT NOT NULL DEFAULT '1.00',
1394:         total_before_tax      INTEGER NOT NULL DEFAULT 0,
1395:         total_tax             INTEGER NOT NULL DEFAULT 0,
1396:         total                 INTEGER NOT NULL DEFAULT 0,
1397:         status                TEXT DEFAULT 'OUTSTANDING',
1398:         location_kode         TEXT DEFAULT NULL REFERENCES inv_locations(kode),
1399:         keterangan            TEXT DEFAULT '',
1400:         journal_kode          TEXT DEFAULT '',
1401:         no_surat_jalan        TEXT DEFAULT '',
1402:         no_ref_eksternal      TEXT DEFAULT '',
1403:         no_faktur_pajak       TEXT DEFAULT '',
1404:         po_kode               TEXT DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL,
1405:         nota_fisik_status     TEXT NOT NULL DEFAULT 'BELUM'
1406:                               CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG')),
1407:         nota_fisik_catatan    TEXT,
1408:         created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
1409:         created_by            TEXT DEFAULT 'system',
1410:         updated_at            TEXT DEFAULT NULL,
1411:         updated_by            TEXT DEFAULT NULL,
1412:         version               INTEGER NOT NULL DEFAULT 1,
1413:         is_active             INTEGER DEFAULT 1,
1414:         anchor_1              TEXT DEFAULT NULL,
1415:         anchor_2              TEXT DEFAULT NULL,
1416:         branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1417:         link_01               TEXT DEFAULT NULL,
1418:         is_synced             INTEGER NOT NULL DEFAULT 0,
1419:         synced_at             TEXT DEFAULT NULL,
1420:         link_02               TEXT DEFAULT NULL,
1421:     print_count INTEGER DEFAULT 0,
1422:     last_printed_at TEXT DEFAULT ''
1423:     );
1424: 
1425:     CREATE TABLE IF NOT EXISTS purchase_invoice_lines (
1426:         header_kode   TEXT NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT,
1427:         id            INTEGER NOT NULL,
1428:         coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1429:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1430:         nominal       INTEGER NOT NULL DEFAULT 0,
1431:         nominal_diskon INTEGER DEFAULT 0,
1432:         diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
1433:         keterangan    TEXT DEFAULT '',
1434:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
1435:         lot_id       INTEGER REFERENCES inv_lots(id),
1436:         qty          REAL,
1437:         satuan       TEXT,
1438:         rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
1439:         rab_ref_meta  TEXT DEFAULT '',
1440:         branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1441:         created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
1442:         link_02 TEXT DEFAULT NULL,
1443:         PRIMARY KEY (header_kode, id)
1444:     );
```

#### F. Tabel `sumber_dana` & `payment_in_header` (`L1733-1802`)
```sql
1733:     CREATE TABLE IF NOT EXISTS sumber_dana (
1734:         kode              TEXT PRIMARY KEY NOT NULL,
1735:         nama              TEXT NOT NULL,
1736:         jenis             TEXT NOT NULL CHECK(jenis IN ('CASH','BANK','EWALLET','GIRO_CLEARING')),
1737:         coa_kode          TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1738:         bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
1739:         is_active         INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
1740:         branch_id         INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1741:         anchor_1          TEXT DEFAULT NULL,
1742:         anchor_2          TEXT DEFAULT NULL,
1743:         link_01           TEXT DEFAULT NULL,
1744:         link_02           TEXT DEFAULT NULL,
1745:         created_at        TEXT DEFAULT CURRENT_TIMESTAMP,
1746:         created_by        TEXT DEFAULT 'system',
1747:         updated_at        TEXT DEFAULT NULL,
1748:         updated_by        TEXT DEFAULT NULL
1749:     );
```
```sql
1779:     CREATE TABLE IF NOT EXISTS payment_in_header (
1780:         kode               TEXT PRIMARY KEY NOT NULL,
1781:         tanggal            TEXT NOT NULL,
1782:         customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
1783:         employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
1784:         payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
1785:         bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
1786:         mata_uang_kode     TEXT DEFAULT 'IDR',
1787:         kurs               TEXT NOT NULL DEFAULT '1.00',
1788:         nominal_total      INTEGER NOT NULL DEFAULT 0,
1789:         keterangan         TEXT DEFAULT '',
1790:         no_ref_eksternal   TEXT DEFAULT '',
1791:         journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
1792:         status             TEXT DEFAULT 'DRAFT',
1793:         created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
1794:         created_by         TEXT DEFAULT 'system',
1795:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1796:         link_01 TEXT DEFAULT NULL,
1797:         link_02 TEXT DEFAULT NULL,
1798:     anchor_1 TEXT DEFAULT NULL,
1799:     anchor_2 TEXT DEFAULT NULL,
1800:     print_count INTEGER DEFAULT 0,
1801:     last_printed_at TEXT DEFAULT ''
1802:     );
```

#### G. Tabel `rab_version` & `rab_komponen` (`L1994-2019, L2080-2102` — catatan: nama tabel fisik adalah `rab_version` singular, bukan `rab_versions`)
```sql
1994:     CREATE TABLE IF NOT EXISTS rab_version (
1995:         kode           TEXT PRIMARY KEY NOT NULL,
1996:         parent_version_kode TEXT REFERENCES rab_version(kode) ON DELETE SET NULL,
1997:         project_kode   TEXT NOT NULL REFERENCES rab_project(kode),
1998:         nomor_versi    INTEGER NOT NULL DEFAULT 1,
1999:         label          TEXT,
2000:         status         TEXT NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','APPROVED')),
2001:         total_rab      INTEGER NOT NULL DEFAULT 0,
2002:         approved_by    INTEGER REFERENCES users(id),
2003:         approved_at    TEXT,
2004:         catatan        TEXT,
2005:         created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
2006:         created_by     INTEGER NOT NULL REFERENCES users(id),
2007:         updated_at     TEXT,
2008:         updated_by     INTEGER REFERENCES users(id),
2009:         version        INTEGER NOT NULL DEFAULT 1,
2010:         is_active      INTEGER DEFAULT 1,
2011:         anchor_1       TEXT DEFAULT NULL,
2012:         anchor_2       TEXT DEFAULT NULL,
2013:         branch_id      INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2014:         link_01        TEXT DEFAULT NULL,
2015:         link_02        TEXT DEFAULT NULL,
2016:         print_count INTEGER DEFAULT 0,
2017:         last_printed_at TEXT DEFAULT '',
2018:         CONSTRAINT unique_project_versi UNIQUE(project_kode, nomor_versi)
2019:     );
```
```sql
2080:     CREATE TABLE IF NOT EXISTS rab_komponen (
2081:         kode          TEXT PRIMARY KEY NOT NULL,
2082:         item_kode     TEXT NOT NULL REFERENCES rab_item(kode) ON DELETE CASCADE,
2083:         tipe          TEXT NOT NULL CHECK(tipe IN ('BAHAN','JASA','ALAT')),
2084:         source_worker_kode TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
2085:         snapshot_rate    INTEGER DEFAULT NULL,
2086:         is_overridden    INTEGER NOT NULL DEFAULT 0 CHECK(is_overridden IN (0,1)),
2087:         override_reason  TEXT DEFAULT NULL,
2088:         uraian        TEXT NOT NULL,
2089:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
2090:         satuan_id     INTEGER NOT NULL REFERENCES rab_satuan(id),
2091:         koefisien     REAL NOT NULL DEFAULT 0,
2092:         harga_satuan  INTEGER NOT NULL DEFAULT 0,
2093:         total         INTEGER NOT NULL DEFAULT 0,
2094:         keterangan    TEXT,
2095:         rab_ref_meta  TEXT DEFAULT '',
2096:         created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
2097:         created_by    INTEGER NOT NULL REFERENCES users(id),
2098:         updated_at    TEXT,
2099:         updated_by    INTEGER REFERENCES users(id),
2100:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2101:         link_02 TEXT DEFAULT NULL
2102:     );
```

#### H. Tabel `personnel_tax_profiles` (`L2623-2643`)
```sql
2623:     CREATE TABLE IF NOT EXISTS personnel_tax_profiles (
2624:         id               INTEGER PRIMARY KEY,
2625:         person_kode      TEXT NOT NULL,
2626:         kat_emp          TEXT NOT NULL CHECK(kat_emp IN ('EMPLOYEE','WORKER')),
2627:         skema_pemotongan TEXT NOT NULL CHECK(skema_pemotongan IN ('GROSS', 'NETT')),
2628:         npwp             TEXT DEFAULT '',
2629:         status_ptkp      TEXT NOT NULL,
2630:         berlaku_mulai    TEXT NOT NULL,
2631:         berlaku_sampai   TEXT DEFAULT NULL,
2632:         is_active        INTEGER DEFAULT 1,
2633:         branch_id        INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2634:         anchor_1         TEXT DEFAULT NULL,
2635:         anchor_2         TEXT DEFAULT NULL,
2636:         created_at       TEXT DEFAULT CURRENT_TIMESTAMP,
2637:         created_by       TEXT DEFAULT 'system',
2638:         updated_at       TEXT DEFAULT NULL,
2639:         updated_by       TEXT DEFAULT NULL,
2640:         link_01          TEXT DEFAULT NULL,
2641:         link_02          TEXT DEFAULT NULL,
2642:         UNIQUE(person_kode, berlaku_mulai)
2643:     );
```

#### I. Tabel `kwitansi` (`L2716-2785`)
```sql
2716:     CREATE TABLE IF NOT EXISTS kwitansi (
2717:         kode                     TEXT PRIMARY KEY NOT NULL,
2718:         tanggal                  TEXT NOT NULL,
2719:         cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
2720:         customer_kode            TEXT NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT,
2721:         tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
2722:         termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
2723:         source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
2724:         no_ref_eksternal         TEXT DEFAULT '',
2725:         no_bap                   TEXT DEFAULT '',
2726:         tanggal_bap              TEXT DEFAULT '',
2727:         kontak_nama              TEXT DEFAULT '',
2728:         kontak_jabatan           TEXT DEFAULT '',
2729:         lokasi                   TEXT DEFAULT '',
2730:         keterangan               TEXT DEFAULT '',
2731:         nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
2732:         progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
2733:         bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
2734:         dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
2735:                                  CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
2736:         dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
2737:         dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
2738:         retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
2739:         retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
2740:         retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
2741:         is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
2742:         dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
2743:         ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
2744:         tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
2745:         ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
2746:         no_faktur_pajak          TEXT DEFAULT '',
2747:         tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
2748:         potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
2749:         no_bukti_potong          TEXT DEFAULT '',
2750:         nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
2751:         nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
2752:         status                   TEXT NOT NULL DEFAULT 'DRAFT'
2753:                                  CHECK (status IN ('DRAFT','POSTED','VOID')),
2754:         tanggal_cair             TEXT DEFAULT '',
2755:         payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
2756:         bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
2757:         sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
2758:         ref_bank_index           TEXT DEFAULT NULL,
2759:         journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
2760:         reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
2761:         posted_at                TEXT DEFAULT '',
2762:         posted_by                TEXT DEFAULT '',
2763:         void_at                  TEXT DEFAULT NULL,
2764:         void_by                  TEXT DEFAULT NULL,
2765:         void_reason              TEXT DEFAULT '',
2766:         print_count              INTEGER NOT NULL DEFAULT 0,
2767:         last_printed_at          TEXT NOT NULL DEFAULT '',
2768:         version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
2769:         is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
2770:         is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
2771:         synced_at                TEXT DEFAULT NULL,
2772:         branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2773:         anchor_1                 TEXT DEFAULT NULL,
2774:         anchor_2                 TEXT DEFAULT NULL,
2775:         link_01                  TEXT DEFAULT NULL,
2776:         link_02                  TEXT DEFAULT NULL,
2777:         created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
2778:         created_by               TEXT NOT NULL DEFAULT 'system',
2779:         updated_at               TEXT DEFAULT NULL,
2780:         updated_by               TEXT DEFAULT NULL,
```

---

### 2.1. Item 1 — `F-07` (Poin 3 & 4: Sisa Kwitansi Kontraktor)

#### A. Hasil Grep Repo-Wide (`coa_revenue_kode|resolved_revenue_coa`)
```text
[F07_coa_rev] .\frontend-v2\src\pages\ContractorBillingPage.jsx:2566:                   {projectCtx?.project?.coa_revenue_kode || '-'}
[F07_coa_rev] .\routes\contractor_billing_api.py:992:                 "resolved_revenue_coa": resolved_coa,
```
**Kesimpulan Grep:** Tidak ada konsumen Frontend lain selain [ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L2566) yang membaca `coa_revenue_kode` atau `resolved_revenue_coa`.

#### B. Kode REAL Verbatim [ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L2556-L2570) *(Non-Frozen)*
*(Catatan: pasca perbaikan T-01/T-08, posisi baris `coa_revenue_kode` bergeser dari `L2533` ke `L2566`.)*
```jsx
2556:             <div className="grid grid-cols-2 gap-3 pt-1 border-t border-[var(--color-border)]/50">
2557:               <div>
2558:                 <span className="text-[var(--color-muted)]">Periode Kontrak:</span>
2559:                 <p className="text-[var(--color-text)] font-medium">
2560:                   {projectCtx?.project?.tanggal_mulai || '-'} s/d {projectCtx?.project?.tanggal_selesai || '-'}
2561:                 </p>
2562:               </div>
2563:               <div>
2564:                 <span className="text-[var(--color-muted)]">Akun Pendapatan GL (COA Revenue):</span>
2565:                 <p className="font-mono font-medium text-[var(--color-blue)]">
2566:                   {projectCtx?.project?.coa_revenue_kode || '-'}
2567:                 </p>
2568:               </div>
2569:             </div>
```

#### C. Kode REAL Verbatim [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L766-L1030) *(Non-Frozen)*
*(Catatan: pasca penambahan T-07/T-08, fungsi `get_project_billing_context` kini berada pada `L766-1030`; `dp_payments` berada pada `L875-887`, `billed_termin_rows` berada pada `L936-945`, dan `resolved_revenue_coa` berada pada `L992`.)*
```python
766: @router.get("/api/sales/contractor-billings/project-context/{project_kode}")
767: def get_project_billing_context(
768:     project_kode: str,
769:     user: dict = Depends(get_current_user),
770: ):
771:     """
772:     Menyajikan data kontekstual proyek kontraktor:
773:     - Master Proyek (nilai_kontrak, customer, lokasi, no_ref_eksternal, coa pendapatan)
774:     - Master Customer (nama legal, npwp, alamat, kontak)
775:     - Saldo Uang Muka (DP) aktif yang POSTED
776:     - Rekapitulasi mutasi bank resmi penerimaan pembayaran proyek
777:     """
778:     with db() as c:
779:         branch_id = get_current_branch_id(c)
780: 
781:         # 1. Ambil Proyek (cost_centers)
782:         cc = row(c.execute(
783:             """SELECT kode, nama, keterangan, status, nilai_kontrak, customer_kode,
784:                       lokasi, no_ref_eksternal, anchor_1, branch_id
785:                FROM cost_centers
786:                WHERE kode = ?""", (project_kode,)
787:         ).fetchone())
788: 
789:         if not cc:
790:             raise HTTPException(404, f"Proyek '{project_kode}' tidak ditemukan.")
791: 
792:         cust_kode = cc.get("customer_kode") or ""
793:         cust = {}
794:         if cust_kode:
795:             cust = row(c.execute(
796:                 """SELECT kode, nama, kontak_nama, kontak_jabatan, alamat, kota, npwp, no_telp, email
797:                    FROM customers WHERE kode = ?""", (cust_kode,)
798:             ).fetchone()) or {}
799: 
800:         # 2. Hitung Sisa Uang Muka (DP) Aktif yang POSTED
801:         # payment_in_header anchor_1='DP', status='POSTED', tidak VOID
802:         dp_rows = rows(c.execute(
803:             """SELECT ph.kode, ph.tanggal, ph.nominal_total, ph.keterangan, ph.no_ref_eksternal,
804:                       ph.journal_kode, ph.link_02,
805:                       COALESCE((
806:                           SELECT SUM(pl.nominal_alokasi)
807:                           FROM payment_in_lines pl
808:                           LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode
809:                           LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01
810:                           WHERE pl.header_kode = ph.kode 
811:                             AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY'))
812:                             AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID')
813:                             AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
814:                       ), 0) as allocated_sen
815:                FROM payment_in_header ph
816:                WHERE ph.anchor_1 = 'DP'
817:                  AND UPPER(ph.status) = 'POSTED'
818:                  AND ph.branch_id = ?
819:                  AND COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')
820:                  AND (ph.customer_kode = ? OR ph.link_01 = ?)
821:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
822:             (branch_id, cust_kode, project_kode),
823:         ).fetchall())
824: 
825:         akun_dp = _resolve_dp_coa(c, required=False)
826:         active_dp_list = []
827:         total_active_dp_sen = 0
828:         total_active_dp_base_sen = 0
829:         total_active_dp_vat_sen = 0
830:         for dp in dp_rows:
831:             nom_tot = int(dp.get("nominal_total") or 0)
832:             nom_alloc = int(dp.get("allocated_sen") or 0)
833:             sisa_sen = max(0, nom_tot - nom_alloc)
834:             if sisa_sen > 0:
835:                 _dp_nom, dp_dpp_sen, _prev_base, sisa_base_sen = _resolve_dp_header_base_info(c, dp, akun_dp)
836:                 sisa_vat_sen = max(0, sisa_sen - sisa_base_sen)
837:                 total_active_dp_sen += sisa_sen
838:                 total_active_dp_base_sen += sisa_base_sen
839:                 total_active_dp_vat_sen += sisa_vat_sen
840:                 active_dp_list.append({
841:                     "kode": dp["kode"],
842:                     "tanggal": dp["tanggal"],
843:                     "ref": dp.get("no_ref_eksternal") or "-",
844:                     "keterangan": dp.get("keterangan") or "Uang Muka Proyek",
845:                     "nominal_total_sen": nom_tot,
846:                     "nominal_dpp_sen": dp_dpp_sen,
847:                     "allocated_sen": nom_alloc,
848:                     "sisa_sen": sisa_sen,
849:                     "sisa_base_sen": sisa_base_sen,
850:                     "sisa_vat_sen": sisa_vat_sen,
851:                 })
852: 
853:         # 3. Riwayat Mutasi Bank Resmi yang sudah POSTED untuk Proyek Tersebut
854:         # Jalur A: Pembayaran termin / faktur penjualan proyek (kecualikan amortisasi DP awal)
855:         termin_payments = rows(c.execute(
856:             """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
857:                       ph.no_ref_eksternal, pl.nominal_alokasi as nominal_sen,
858:                       COALESCE(pl.keterangan, ph.keterangan) as keterangan,
859:                       ba.bank_nama, ba.no_rekening
860:                FROM payment_in_lines pl
861:                JOIN payment_in_header ph ON ph.kode = pl.header_kode
862:                LEFT JOIN kwitansi kw ON kw.kode = pl.link_01
863:                LEFT JOIN sales_invoices si ON si.kode = pl.sales_invoice_kode
864:                LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
865:                WHERE (kw.cost_center = ? OR si.cost_center = ?)
866:                  AND ph.branch_id = ?
867:                  AND UPPER(ph.status) = 'POSTED'
868:                  AND COALESCE(ph.anchor_1, '') <> 'DP'
869:                  AND COALESCE(pl.link_02, '') <> 'KWITANSI_DP_AMORTIZATION'
870:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
871:             (project_kode, project_kode, branch_id),
872:         ).fetchall())
873: 
874:         # Jalur B: Penerimaan Uang Muka (DP) yang POSTED
875:         dp_payments = rows(c.execute(
876:             """SELECT ph.kode as payment_kode, ph.tanggal, ph.bank_account_kode,
877:                       ph.no_ref_eksternal, ph.nominal_total as nominal_sen,
878:                       ph.keterangan as keterangan,
879:                       ba.bank_nama, ba.no_rekening
880:                FROM payment_in_header ph
881:                LEFT JOIN bank_accounts ba ON ba.kode = ph.bank_account_kode
882:                WHERE ph.anchor_1 = 'DP'
883:                  AND UPPER(ph.status) = 'POSTED'
884:                  AND (ph.customer_kode = ? OR ph.link_01 = ?)
885:                ORDER BY ph.tanggal ASC, ph.kode ASC""",
886:             (cust_kode, project_kode),
887:         ).fetchall())
888: 
889:         seen_payments = set()
890:         payment_recap = []
891:         no_counter = 1
892: 
893:         # Masukkan DP terlebih dahulu
894:         for r_dp in dp_payments:
895:             k = r_dp["payment_kode"]
896:             if k not in seen_payments:
897:                 seen_payments.add(k)
898:                 b_name = r_dp.get("bank_nama") or r_dp.get("bank_account_kode") or "Bank Resmi"
899:                 b_rek = r_dp.get("no_rekening") or ""
900:                 bank_label = f"{b_name} (*{b_rek[-4:]})" if b_rek else b_name
901:                 payment_recap.append({
902:                     "no": no_counter,
903:                     "payment_kode": k,
904:                     "tanggal": r_dp["tanggal"],
905:                     "bank": bank_label,
906:                     "ref": r_dp.get("no_ref_eksternal") or "-",
907:                     "keterangan": r_dp.get("keterangan") or f"Uang Muka DP [{r_dp.get('no_ref_eksternal') or k}]",
908:                     "nilai_sen": int(r_dp.get("nominal_sen") or 0),
909:                 })
910:                 no_counter += 1
911: 
912:         # Masukkan pembayaran termin berikutnya
913:         for r_tp in termin_payments:
914:             k = r_tp["payment_kode"]
915:             if k not in seen_payments:
916:                 seen_payments.add(k)
917:                 b_name = r_tp.get("bank_nama") or r_tp.get("bank_account_kode") or "Bank Resmi"
918:                 b_rek = r_tp.get("no_rekening") or ""
919:                 bank_label = f"{b_name} (*{b_rek[-4:]})" if b_rek else b_name
920:                 payment_recap.append({
921:                     "no": no_counter,
922:                     "payment_kode": k,
923:                     "tanggal": r_tp["tanggal"],
924:                     "bank": bank_label,
925:                     "ref": r_tp.get("no_ref_eksternal") or "-",
926:                     "keterangan": r_tp.get("keterangan") or f"Pembayaran Termin [{r_tp.get('no_ref_eksternal') or k}]",
927:                     "nilai_sen": int(r_tp.get("nominal_sen") or 0),
928:                 })
929:                 no_counter += 1
930: 
931:         nilai_kontrak_sen = int(cc.get("nilai_kontrak") or 0)
932:         total_paid_bank_sen = sum(item["nilai_sen"] for item in payment_recap)
933:         remaining_contract_sen = max(0, nilai_kontrak_sen - total_paid_bank_sen)
934: 
935:         # 3b. Hitung Riwayat Akumulasi Termin yang sudah POSTED untuk Proyek Ini dari tabel kwitansi
936:         billed_termin_rows = rows(c.execute(
937:             """SELECT kode, tanggal, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
938:                       dp_potongan_sen, retensi_potongan_sen, dpp_sen, ppn_sen, nominal_tagihan_sen, link_02
939:                FROM kwitansi
940:                WHERE cost_center = ? 
941:                  AND tipe IN ('TERMIN', 'LANGSUNG') 
942:                  AND status = 'POSTED'
943:                ORDER BY tanggal ASC, kode ASC""",
944:             (project_kode,),
945:         ).fetchall())
946: 
947:         total_invoiced_bruto_sen = 0
948:         total_invoiced_netto_sen = 0
949:         total_dp_amortized_sen = 0
950:         total_dp_amortized_base_sen = 0
951:         total_dp_amortized_vat_sen = 0
952:         total_retention_accumulated_sen = 0
953:         cumulative_progres_persen = 0.0
954: 
955:         for b_row in billed_termin_rows:
956:             total_invoiced_bruto_sen += int(b_row.get("bruto_prestasi_sen") or 0)
957:             total_invoiced_netto_sen += int(b_row.get("nominal_tagihan_sen") or 0)
958:             row_dp_tot = int(b_row.get("dp_potongan_sen") or 0)
959:             total_dp_amortized_sen += row_dp_tot
960:             row_dp_base = row_dp_tot
961:             row_dp_vat = 0
962:             try:
963:                 b_snap = json.loads(b_row.get("link_02") or "{}") if isinstance(b_row.get("link_02"), str) else (b_row.get("link_02") or {})
964:                 b_calc = (b_snap.get("contractor_billing") or {}).get("calculator") or {}
965:                 if b_calc.get("dp_base_share_sen") is not None:
966:                     row_dp_base = int(b_calc["dp_base_share_sen"])
967:                     row_dp_vat = int(b_calc.get("dp_vat_share_sen") or max(0, row_dp_tot - row_dp_base))
968:             except Exception:
969:                 pass
970:             total_dp_amortized_base_sen += row_dp_base
971:             total_dp_amortized_vat_sen += row_dp_vat
972:             total_retention_accumulated_sen += int(b_row.get("retensi_potongan_sen") or 0)
973:             cumulative_progres_persen += float(b_row.get("progres_persen") or 0.0)
974: 
975:         remaining_contract_bruto_sen = max(0, nilai_kontrak_sen - total_invoiced_bruto_sen)
976:         remaining_progres_persen = max(0.0, 100.0 - cumulative_progres_persen)
977: 
978:         # Resolusi akun pendapatan proyek
979:         resolved_coa = _resolve_project_revenue_coa(c, cc.get("anchor_1"))
980: 
981:         return {
982:             "project": {
983:                 "kode": cc["kode"],
984:                 "nama": cc["nama"],
985:                 "keterangan": cc.get("keterangan") or "",
986:                 "status": cc.get("status") or "Aktif",
987:                 "nilai_kontrak_sen": nilai_kontrak_sen,
988:                 "customer_kode": cust_kode,
989:                 "lokasi": cc.get("lokasi") or "",
990:                 "no_ref_eksternal": cc.get("no_ref_eksternal") or "",
991:                 "anchor_1": cc.get("anchor_1") or "",
992:                 "resolved_revenue_coa": resolved_coa,
993:             },
994:             "customer": {
995:                 "kode": cust.get("kode") or cust_kode,
996:                 "nama": cust.get("nama") or "-",
997:                 "kontak_nama": cust.get("kontak_nama") or "",
998:                 "kontak_jabatan": cust.get("kontak_jabatan") or "",
999:                 "alamat": cust.get("alamat") or "",
1000:                 "kota": cust.get("kota") or "",
1001:                 "npwp": cust.get("npwp") or "",
1002:                 "no_telp": cust.get("no_telp") or "",
1003:             },
1004:             "active_dp_list": active_dp_list,
1005:             "total_active_dp_sen": total_active_dp_sen,
1006:             "total_active_dp_base_sen": total_active_dp_base_sen,
1007:             "total_active_dp_vat_sen": total_active_dp_vat_sen,
1008:             "payment_recap": payment_recap,
1009:             "total_paid_bank_sen": total_paid_bank_sen,
1010:             "remaining_contract_sen": remaining_contract_sen,
1011:             "billing_summary": {
1012:                 "nilai_kontrak_sen": nilai_kontrak_sen,
1013:                 "total_invoiced_bruto_sen": total_invoiced_bruto_sen,
1014:                 "total_invoiced_netto_sen": total_invoiced_netto_sen,
1015:                 "total_dp_amortized_sen": total_dp_amortized_sen,
1016:                 "total_dp_amortized_base_sen": total_dp_amortized_base_sen,
1017:                 "total_dp_amortized_vat_sen": total_dp_amortized_vat_sen,
1018:                 "total_retention_accumulated_sen": total_retention_accumulated_sen,
1019:                 "cumulative_progres_persen": round(cumulative_progres_persen, 2),
1020:                 "remaining_contract_bruto_sen": remaining_contract_bruto_sen,
1021:                 "remaining_progres_persen": round(remaining_progres_persen, 2),
1022:                 "total_posted_termin_count": len(billed_termin_rows),
1023:             },
1024:             "company_tax": {
1025:                 "status_pkp": str(get_setting(c, "status_pkp", "0") or "0").strip(),
1026:                 "pkp_effective_date": (get_setting(c, "pkp_effective_date", "") or "").strip(),
1027:                 "pkp_revoked_date": (get_setting(c, "pkp_revoked_date", "") or "").strip(),
1028:                 "company_ppn_tarif_bp": _resolve_company_ppn_tarif_bp(c),
1029:             },
1030:         }
```

#### D. Audit Kelengkapan Filter `branch_id` dalam Fungsi yang Sama & Fungsi Lain di `contractor_billing_api.py`
1. **Dalam `get_project_billing_context` (`L766-1030`):**
   - `cc` (`L782-787`): Master `cost_centers` (dibuat di Kantor Pusat via `assert_head_branch` di `project_api.py:54`, PK `kode`, lintas cabang).
   - `cust` (`L795-798`): Master `customers` (dibuat di Kantor Pusat, PK `kode`).
   - `dp_rows` (`L802-823`): Sudah memiliki `AND ph.branch_id = ?` (`L818`).
   - `termin_payments` (`L855-872`): Sudah memiliki `AND ph.branch_id = ?` (`L866`).
   - **`dp_payments` (`L875-887`)**: **HILANG `AND ph.branch_id = ?`**.
   - **`billed_termin_rows` (`L936-945`)**: **HILANG `AND branch_id = ?`**.
2. **Fungsi lain di `contractor_billing_api.py` (audit lintas-fungsi):**
   - `create_contractor_billing` (`L1082-1089`, `L1153-1156`) dan `update_contractor_billing` (`L1337-1345`) juga mengueri `kwitansi` berdasarkan `cost_center = ?` tanpa `AND branch_id = ?`. Dicatat sebagai temuan sampingan **`F-66`** (bersama ketidakhadiran `tanggal_mulai`/`tanggal_selesai` pada response `project` di `L982-993` padahal dibaca UI di `L2560`).

#### E. Data Read-Only DB Production (`F-07`)
```json
{
  "F07_cost_centers": [
    {"kode": "KANTOR", "nama": "Kantor Pusat", "branch_id": 10000, "status": "Aktif", "is_active": 1, "anchor_1": null},
    {"kode": "PRYRMB-GLC001", "nama": "GLCC - SERPONG", "branch_id": 10000, "status": "Aktif", "is_active": 1, "anchor_1": null},
    {"kode": "PRYRMB-STR002", "nama": "STRUKTUR LIFT", "branch_id": 10000, "status": "Aktif", "is_active": 1, "anchor_1": null},
    {"kode": "PRYRMB-SEK003", "nama": "SEKAT PARTISI", "branch_id": 10000, "status": "Aktif", "is_active": 1, "anchor_1": null}
  ],
  "F07_kwitansi_count": [{"cnt": 0}],
  "F07_payment_in_dp": [
    {"kode": "DPRMB-2609-0001", "tanggal": "2026-09-12", "branch_id": 10000, "status": "POSTED", "anchor_1": "DP", "anchor_2": "OPEN", "nominal_total": 8600000000}
  ]
}
```

---

### 2.2. Item 2 — `F-27` (Sisa: Integrasi `petty_cash_lines` ke `get_variance_report`)

#### A. Hasil Grep Pemanggil `get_variance_report` & Endpoint Terkait
```text
[F27_variance] .\core\po_match_service.py:314: def get_variance_report(c, project_kode: str) -> dict:
[F27_variance] .\routes\purchase_order_api.py:24: from core.po_match_service import get_po_consumption, get_po_item_variance, get_variance_report  # [PO-MATCH F3]
[F27_variance] .\routes\purchase_order_api.py:414:             return get_variance_report(c, project_kode)
```
Grep pada `frontend-v2/src/` untuk `rab-realization`, `rabRealization`, `realisasi_invoice`, dan `komitmen_po`: **0 kecocokan** (saat ini endpoint `GET /purchase/reports/rab-realization` di [purchase_order_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_order_api.py#L410-L416) belum dipanggil langsung oleh halaman React di `frontend-v2/src/`). Grep pada `tests/` untuk `get_variance_report` / `rab-realization`: **0 kecocokan**.

#### B. Kode REAL Verbatim [core/po_match_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/po_match_service.py#L302-L408) — `[FULL FROZEN FILE]`
```python
302: # ── 6. LUNAK: Laporan realisasi tiga-tingkat RAB → PO → Invoice ──────────────
303: 
304: _RAB_KOMPONEN_APPROVED_CTE = """
305:     SELECT rk2.kode FROM rab_komponen rk2
306:     JOIN rab_item ri2 ON ri2.kode = rk2.item_kode
307:     JOIN rab_kelompok rk_l2 ON rk_l2.kode = ri2.kelompok_kode
308:     JOIN rab_fase rf2 ON rf2.kode = rk_l2.fase_kode
309:     JOIN rab_version rv2 ON rv2.kode = rf2.version_kode
310:     WHERE rv2.project_kode = ? AND rv2.status = 'APPROVED' AND rv2.is_active = 1
311: """
312: 
313: 
314: def get_variance_report(c, project_kode: str) -> dict:
315:     """
316:     Per rab_komponen pada versi RAB APPROVED milik proyek:
317:       pagu       = rab_komponen.total (rencana)
318:       komitmen   = Σ (harga × qty) purchase_order_lines yang menaut komponen
319:       realisasi  = Σ purchase_invoice_lines.nominal (invoice aktif) yang menaut
320:       deviasi    = realisasi − pagu
321:       flag       = OK | RISK (komitmen > pagu) | OVER (realisasi > pagu)
322:     Komitmen dan realisasi dilaporkan berdampingan (tidak digabung) agar
323:     drift tiap tahap terbaca terpisah: rencana → pesan → tagih.
324:     """
325:     project = c.execute(
326:         "SELECT kode, nama_proyek, cost_center, status FROM rab_project WHERE kode = ?",
327:         (project_kode,)
328:     ).fetchone()
329:     if project is None:
330:         raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
331:     project = dict(project)
332: 
333:     rows = c.execute(
334:         """
335:         SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
336:                rk.inv_item_kode
337:         FROM rab_komponen rk
338:         JOIN rab_item  ri ON ri.kode = rk.item_kode
339:         JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
340:         JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
341:         JOIN rab_version rv ON rv.kode = rf.version_kode
342:         WHERE rv.project_kode = ? AND rv.status = 'APPROVED' AND rv.is_active = 1
343:         ORDER BY ri.kode, rk.kode
344:         """,
345:         (project_kode,)
346:     ).fetchall()
347: 
348:     komitmen = {
349:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
350:             f"""
351:             SELECT pol.rab_komponen_kode AS k,
352:                    SUM(pol.harga * pol.qty) AS v
353:             FROM purchase_order_lines pol
354:             WHERE pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
355:             GROUP BY pol.rab_komponen_kode
356:             """,
357:             (project_kode,)
358:         ).fetchall()
359:     }
360:     realisasi = {
361:         dict(r)['k']: int(dict(r)['v']) for r in c.execute(
362:             f"""
363:             SELECT pil.rab_komponen_kode AS k,
364:                    SUM(pil.nominal) AS v
365:             FROM purchase_invoice_lines pil
366:             JOIN purchase_invoices pi ON pi.kode = pil.header_kode
367:             WHERE pi.is_active = 1 AND pi.status != 'VOID'
368:               AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
369:             GROUP BY pil.rab_komponen_kode
370:             """,
371:             (project_kode,)
372:         ).fetchall()
373:     }
374: 
375:     components = []
376:     tot_pagu = tot_kom = tot_rea = 0
377:     for r in rows:
378:         d = dict(r)
379:         k = d['komponen_kode']
380:         pagu = int(d['pagu'] or 0)
381:         kom = komitmen.get(k, 0)
382:         rea = realisasi.get(k, 0)
383:         tot_pagu += pagu; tot_kom += kom; tot_rea += rea
384:         if rea > pagu:
385:             flag = 'OVER'
386:         elif kom > pagu:
387:             flag = 'RISK'
388:         else:
389:             flag = 'OK'
390:         components.append({
391:             'komponen_kode': k,
392:             'uraian': d['uraian'],
393:             'tipe': d['tipe'],
394:             'inv_item_kode': d['inv_item_kode'],
395:             'pagu': pagu,
396:             'komitmen_po': kom,
397:             'realisasi_invoice': rea,
398:             'deviasi_pagu_vs_realisasi': rea - pagu,
399:             'flag': flag,
400:         })
401: 
402:     return {
403:         'project_kode': project_kode,
404:         'nama_proyek': project['nama_proyek'],
405:         'cost_center': project['cost_center'],
406:         'components': components,
407:         'total': {'pagu': tot_pagu, 'komitmen_po': tot_kom, 'realisasi_invoice': tot_rea},
408:     }
```

#### C. Kode REAL Verbatim Pemanggil [routes/purchase_order_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_order_api.py#L407-L416) — `[FULL FROZEN FILE]`
```python
407: # ── [PO-MATCH F3] LAPORAN REALISASI TIGA-TINGKAT: RAB → PO → Invoice ─────────
408: # LUNAK: tidak ada penolakan — semua deviasi ekonomi dilaporkan apa adanya
409: # (filosofi "report the drift, don't block" milik pemilik).
410: @router.get("/purchase/reports/rab-realization")
411: def get_rab_realization_report(project_kode: str = Query(...)):
412:     with db() as c:
413:         try:
414:             return get_variance_report(c, project_kode)
415:         except ValueError as ve:
416:             raise HTTPException(404, str(ve))
```

#### D. Kode REAL Verbatim Penulisan `rab_komponen_kode` & Pola `pc_ptj` ([routes/petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L141-L155))
```python
141: def _active_petty_cash_used_sen(c, petty_cash_index_id: str) -> int:
142:     """Hitung total nominal petty_cash_lines aktif (mengecualikan pertanggungjawaban VOID)."""
143:     return int(
144:         _scalar(
145:             c,
146:             "SELECT COALESCE(SUM(pl.nominal), 0) "
147:             "FROM petty_cash_lines pl "
148:             "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
149:             "WHERE pl.petty_cash_index_id = ? "
150:             "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
151:             (petty_cash_index_id,),
152:         )
153:         or 0
154:     )
```
Validasi `rab_komponen_kode`, jalur Draft (`PENDING`), & jalur Posted (`LUNAS`) di [routes/petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1274-L1305) & (`L1352-1463`):
```python
1274:                 if line.rab_komponen_kode:
1275:                     if not line.cost_center:
1276:                         raise HTTPException(
1277:                             400,
1278:                             f"Baris nota yang menaut komponen RAB '{line.rab_komponen_kode}' wajib memilih Pusat Biaya / Proyek.",
1279:                         )
1280:                     valid_rab = c.execute(
1281:                         """
1282:                         SELECT rk.kode
1283:                         FROM rab_komponen rk
1284:                         JOIN rab_item ri ON ri.kode = rk.item_kode
1285:                         JOIN rab_kelompok rkel ON rkel.kode = ri.kelompok_kode
1286:                         JOIN rab_fase rf ON rf.kode = rkel.fase_kode
1287:                         JOIN rab_version rv ON rv.kode = rf.version_kode
1288:                         JOIN rab_project rp ON rp.kode = rv.project_kode
1289:                         WHERE rk.kode = :komponen_kode
1290:                           AND rp.cost_center = :cost_center
1291:                           AND rp.branch_id = :branch_id
1292:                           AND rv.status = 'APPROVED'
1293:                           AND COALESCE(rv.is_active, 1) = 1
1294:                         """,
1295:                         {
1296:                             "komponen_kode": line.rab_komponen_kode,
1297:                             "cost_center": line.cost_center,
1298:                             "branch_id": branch_id,
1299:                         },
1300:                     ).fetchone()
1301:                     if not valid_rab:
1302:                         raise HTTPException(
1303:                             400,
1304:                             f"Komponen RAB '{line.rab_komponen_kode}' tidak ditemukan, belum APPROVED, atau bukan milik proyek '{line.cost_center}'.",
1305:                         )
```
```python
1352:                 else:
1353:                     ptjwb_id = f"DRF-PTJWB-{datetime.now().strftime('%y%m%d%H%M%S')}"
1354:                     c.execute(
1355:                         "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
1356:                         "pemegang_inisial,nominal,keterangan,status,created_by,posted_at,posted_by,branch_id,link_02) "
1357:                         "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1358:                         (
1359:                             ptjwb_id, b.tanggal, 'PERTANGGUNGJAWABAN', pemegang_emp,
1360:                             pemegang_worker, pemegang_inisial, total_nota_sen,
1361:                             b.keterangan or '', TransactionStatus.PENDING.value,
1362:                             actor, '', '', branch_id, b.petty_cash_index_id
1363:                         )
1364:                     )
1365: 
1366:                 for idx, line in enumerate(b.lines):
1367:                     c.execute(
1368:                         "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
1369:                         "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
1370:                         "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
1371:                         (
1372:                             ptjwb_id, idx + 1, line.tanggal_nota, line.no_nota or '',
1373:                             line.keterangan, to_sen(line.nominal), line.coa_kode, line.cost_center,
1374:                             line.rab_komponen_kode, line.rab_ref_meta or '', actor, b.petty_cash_index_id
1375:                         )
1376:                     )
```
```python
1413:             c.execute(
1414:                 "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
1415:                 "pemegang_inisial,nominal,keterangan,status,created_by,posted_at,posted_by,branch_id) "
1416:                 "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
1417:                 (
1418:                     ptjwb_id, b.tanggal, 'PERTANGGUNGJAWABAN', pemegang_emp,
1419:                     pemegang_worker, pemegang_inisial, total_nota_sen,
1420:                     final_desc, TransactionStatus.LUNAS.value,
1421:                     actor, posted_at, actor, branch_id,
1422:                 ),
1423:             )
```
```python
1453:                     c.execute(
1454:                         "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
1455:                         "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
1456:                         "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
1457:                         (
1458:                             doc['index_id'], max_id + 1, line['tanggal_nota'], line['no_nota'],
1459:                             line['keterangan'], alloc_amount, line['coa_kode'], line['cost_center'],
1460:                             line['rab_komponen_kode'], line['rab_ref_meta'], actor, ptjwb_id,
1461:                         ),
1462:                     )
```

#### E. Verbatim Bukti Anti Double-Counting (`petty_cash_lines` vs `purchase_invoice_lines`)
Grep `INSERT INTO petty_cash_lines` di seluruh repositori menghasilkan **5 titik tulis** pada 2 berkas (`petty_cash_api.py` & `purchase_api.py`):
1. `routes/petty_cash_api.py:1368`: Draf `PERTANGGUNGJAWABAN` (`pc.status='PENDING'`, `pl.petty_cash_index_id='DRF-PTJWB-...'`, `pl.link_02=b.petty_cash_index_id`). **Wajib dikeluarkan** dari realisasi RAB!
2. `routes/petty_cash_api.py:1454`: Posted `PERTANGGUNGJAWABAN` (`pc` = dokumen `KELUAR` berstatus `OUTSTANDING`/`PARTIAL`/`LUNAS`/`KONVERSI`, `pc_ptj` = `pl.link_02` bertipe `'PERTANGGUNGJAWABAN'`, `status='LUNAS'`, `is_void=0`). **Sumber sah satu-satunya** untuk realisasi RAB dari kas kecil.
3. `routes/petty_cash_api.py:1678` (`refund_global`): `cost_center=None`, `rab_komponen_kode=None`, `link_02='REFUND'`.
4. `routes/purchase_api.py:1551-1555` (Auto-drain `KAS_KECIL` di `create_payment_out`):
```python
1551:             c.execute(
1552:                 "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
1553:                 "VALUES(?,?,?,?,?,?,?,?,?,?)",
1554:                 (doc['index_id'], max_id + 1, b.tanggal, pay_kode, f"Bayar Pembelian via Kas Kecil: {pay_kode}", alloc_amount, akun_hutang, None, None, '')
1555:             )
```
5. `routes/purchase_api.py:1694-1711` (Reversal void `KAS_KECIL` di `void_payment_out`): menyalin `original.get('cost_center')` dan `original.get('rab_komponen_kode')` yang keduanya `None` dari poin 4, serta `link_02=NULL`.

**Bukti Konklusif Anti Double-Counting:**
- Pelunasan faktur pembelian (`purchase_invoices`) via `KAS_KECIL` di `routes/purchase_api.py:1551-1555` selalu mengisi `cost_center = None`, `rab_komponen_kode = None`, `link_02 = NULL`, dan `coa_kode = akun_hutang`. Oleh sebab itu, mekanisme *auto-drain* `KAS_KECIL` tidak pernah menuliskan `rab_komponen_kode` ataupun menautkan header `PERTANGGUNGJAWABAN` di `link_02`.
- Realisasi dari `purchase_invoice_lines` (faktur vendor, termasuk yang dibayar via `KAS_KECIL`) dan realisasi dari `petty_cash_lines` (nota beban langsung via SPJ `PERTANGGUNGJAWABAN`) **100% saling eksklusif (disjoint)** — tidak ada potensi *double-counting*.
- **Syarat Mutlak Anti-Draft & Anti-Void Leak:** Karena draf SPJ (`DRF-PTJWB-...`) menyimpan `rab_komponen_kode` di `petty_cash_lines` dengan `pc.tipe='PERTANGGUNGJAWABAN'` dan `pc.status='PENDING'`, serta void non-destructive (`cascade_void_petty_cash`) mempertahankan baris `petty_cash_lines` dengan menandai `pc_ptj.is_void = 1` dan `pc_ptj.status = 'VOID'`, maka kueri `get_variance_report` **WAJIB** melakukan `INNER JOIN petty_cash pc` + `INNER JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02` dan mensyaratkan:
  - `pc.tipe = 'KELUAR'`, `COALESCE(pc.is_void, 0) = 0`, `COALESCE(pc.is_active, 1) = 1`
  - `pc_ptj.tipe = 'PERTANGGUNGJAWABAN'`, `UPPER(pc_ptj.status) = 'LUNAS'`, `COALESCE(pc_ptj.is_void, 0) = 0`, `COALESCE(pc_ptj.is_active, 1) = 1`
  - `pc.branch_id = rp_chk.branch_id` dan `pc_ptj.branch_id = rp_chk.branch_id`
  - `pl.rab_komponen_kode IS NOT NULL` dan berada di versi RAB `APPROVED` (`is_active = 1`) proyek target.

#### F. Data Read-Only DB Production (`F-27`)
```json
{
  "F27_petty_cash_counts": [
    {"tipe": "KELUAR", "status": "LUNAS", "is_void": 0, "branch_id": 10000, "cnt": 3},
    {"tipe": "KELUAR", "status": "OUTSTANDING", "is_void": 0, "branch_id": 10000, "cnt": 14},
    {"tipe": "KELUAR", "status": "PARTIAL", "is_void": 0, "branch_id": 10000, "cnt": 1},
    {"tipe": "KELUAR", "status": "PENDING", "is_void": 0, "branch_id": 10000, "cnt": 2},
    {"tipe": "KELUAR", "status": "VOID", "is_void": 1, "branch_id": 10000, "cnt": 6},
    {"tipe": "PERTANGGUNGJAWABAN", "status": "LUNAS", "is_void": 0, "branch_id": 10000, "cnt": 4},
    {"tipe": "PERTANGGUNGJAWABAN", "status": "VOID", "is_void": 1, "branch_id": 10000, "cnt": 3}
  ],
  "F27_pcl_total": [{"cnt": 8}],
  "F27_pcl_with_rab": [{"cnt": 0}],
  "F27_pcl_ptj_with_rab": [{"cnt": 0}],
  "F27_pcl_breakdown": [
    {"parent_tipe": "KELUAR", "parent_status": "LUNAS", "parent_void": 0, "ptj_tipe": null, "ptj_status": null, "ptj_void": null, "cnt": 1, "with_rab": 0},
    {"parent_tipe": "KELUAR", "parent_status": "LUNAS", "parent_void": 0, "ptj_tipe": "PERTANGGUNGJAWABAN", "ptj_status": "LUNAS", "ptj_void": 0, "cnt": 3, "with_rab": 0},
    {"parent_tipe": "KELUAR", "parent_status": "PARTIAL", "parent_void": 0, "ptj_tipe": null, "ptj_status": null, "ptj_void": null, "cnt": 2, "with_rab": 0},
    {"parent_tipe": "KELUAR", "parent_status": "PARTIAL", "parent_void": 0, "ptj_tipe": "PERTANGGUNGJAWABAN", "ptj_status": "LUNAS", "ptj_void": 0, "cnt": 2, "with_rab": 0}
  ],
  "F27_pil_with_rab": [{"cnt": 0}],
  "F27_rab_versions": [],
  "F27_rab_komponen_cnt": [{"cnt": 0}]
}
```
Saat ini di DB Production terdapat `8` baris `petty_cash_lines` (`5` dari `PERTANGGUNGJAWABAN` `LUNAS` + `3` dari auto-drain `KAS_KECIL`), dan `0` baris yang memiliki `rab_komponen_kode` (juga `0` baris `rab_version` & `rab_komponen`).

---

### 2.3. Item 3 — `F-23` (Sisa: Import Karyawan / Tukang & Sinkronisasi `personnel_tax_profiles`)

#### A. Kode REAL Verbatim [routes/import_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py#L58-L266) *(Non-Frozen)*
`template_tukang`, `import_karyawan`, dan `import_tukang`:
```python
58: @router.get("/template-tukang")
59: def template_tukang():
60:     check_openpyxl()
61:     with db() as c:
62:         groups = rows(c.execute("SELECT id,kode,nama FROM labor_groups WHERE is_active=1 ORDER BY kode").fetchall())
63:     wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Tukang"
64:     cols = ["group_kode*","nama*","jabatan* (Mandor/Tukang/Kenek)","no_ktp","npwp","no_telp",
65:             "alamat","tgl_lahir (YYYY-MM-DD)","bank_nama","bank_rekening","is_active (1/0)","bank_atas_nama"]
66:     sh(ws, 1, cols)
67:     contoh = [
68:         ["GRP-01","Ahmad Mandor","Mandor","3271000000000001","","0812-0000-0001","Jakarta","1985-06-15","BCA","1234567890",1,"Ahmad Mandor"],
69:         ["GRP-01","Budi Tukang","Tukang","3271000000000002","","","","","","",1,""],
70:     ]
71:     for i, r in enumerate(contoh, 2): sd(ws, i, r, alt=(i%2==0))
72:     ws.freeze_panes = "A2"; aw(ws)
73:     ws_grp = wb.create_sheet("Daftar Grup (Referensi)")
74:     sh(ws_grp, 1, ["Kode Grup","Nama Grup"])
75:     for i, g in enumerate(groups, 2): sd(ws_grp, i, [g['kode'], g['nama']], alt=(i%2==0))
76:     if not groups:
77:         ws_grp.cell(row=2, column=1, value="(belum ada grup - buat dulu di aplikasi)")
78:     ws_grp.column_dimensions['A'].width = 15; ws_grp.column_dimensions['B'].width = 30
79:     return buf_response(wb, "template_tukang.xlsx")
```
```python
110: @router.post("/karyawan")
111: async def import_karyawan(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
112:     if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
113:         raise HTTPException(400, "Tipe file tidak valid. Harus format Excel (.xlsx)")
114:     check_openpyxl()
115:     content = await file.read()
116:     try:
117:         wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
118:     except Exception as e:
119:         _log.error("Unhandled exception", exc_info=True)
120:         raise HTTPException(400, f"File tidak valid: {e}")
121:     results = {"imported": 0, "skipped": 0, "errors": []}
122:     with db() as c:
123:         # ==============================================================================
124:         # [CONSOLIDATED TO core.settings.assert_head_branch]
125:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
126:         # current_branch = get_current_branch_id(c)
127:         # if current_branch != get_head_branch_id(c):
128:         #     raise HTTPException(403, "Otorisasi ditolak. Master Data hanya dapat diimpor di Kantor Pusat.")
129:         # ==============================================================================
130:         current_branch = assert_head_branch(c, "Master Data")
131: 
132:         for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
133:             if not r or not r[0] or not r[1]: continue
134:             kode = str(r[0]).strip(); nama = str(r[1]).strip()
135:             if not kode or not nama: results["skipped"] += 1; continue
136:             try:
137:                 now = get_current_time_str()
138:                 npwp_val = str(r[5] or '').strip()
139:                 npwp_ada_val = 1 if npwp_val else 0
140:                 c.execute(
141:                     "INSERT INTO employees"
142:                     "(kode,nama,jabatan,divisi,no_ktp,npwp,npwp_ada,no_telp,alamat,gaji_pokok,tgl_masuk,status,ikut_bpjs_kes,no_bpjs_kes,ikut_bpjs_tk,no_bpjs_tk, "
143:                     "email, status_ptkp, bank_nama, bank_rekening, "
144:                     "created_at, created_by, updated_at, updated_by, branch_id) "
145:                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
146:                     "ON CONFLICT(kode) DO UPDATE SET "
147:                     "nama=excluded.nama, jabatan=excluded.jabatan, divisi=excluded.divisi, no_ktp=excluded.no_ktp, "
148:                     "npwp=excluded.npwp, npwp_ada=excluded.npwp_ada, no_telp=excluded.no_telp, alamat=excluded.alamat, "
149:                     "gaji_pokok=excluded.gaji_pokok, tgl_masuk=excluded.tgl_masuk, status=excluded.status, "
150:                     "ikut_bpjs_kes=excluded.ikut_bpjs_kes, no_bpjs_kes=excluded.no_bpjs_kes, "
151:                     "ikut_bpjs_tk=excluded.ikut_bpjs_tk, no_bpjs_tk=excluded.no_bpjs_tk, "
152:                     "email=excluded.email, status_ptkp=excluded.status_ptkp, bank_nama=excluded.bank_nama, "
153:                     "bank_rekening=excluded.bank_rekening, updated_at=excluded.updated_at, updated_by=excluded.updated_by",
154:                     (kode, nama,
155:                      str(r[2] or '').strip(), str(r[3] or '').strip(),
156:                      str(r[4] or '').strip(), npwp_val, npwp_ada_val,
157:                      str(r[6] or '').strip(), str(r[7] or '').strip(),
158:                      to_sen(Decimal(str(r[8]).strip() or '0')) if r[8] else to_sen(0),
159:                      str(r[9] or '').strip(), str(r[10] or 'Aktif').strip(),
160:                      1 if str(r[11] or '').strip() not in ('', '-', '0') else 0,
161:                      str(r[11] or '').strip() if str(r[11] or '').strip() not in ('', '-', '0') else None,
162:                      1 if str(r[12] or '').strip() not in ('', '-', '0') else 0,
163:                      str(r[12] or '').strip() if str(r[12] or '').strip() not in ('', '-', '0') else None,
164:                      str(r[13] or '').strip() if len(r) > 13 else '',
165:                      str(r[14] or '').strip() if len(r) > 14 else '',
166:                      str(r[15] or '').strip() if len(r) > 15 else '',
167:                      str(r[16] or '').strip() if len(r) > 16 else '',
168:                      now, "import-excel", now, "import-excel", current_branch)
169:                 )
170:                 if c.rowcount:
171:                     results["imported"] += 1
172:                 else:
173:                     results["skipped"] += 1
174:                     results["errors"].append(f"Baris {i}: Gagal menyimpan/update Kode '{kode}'")
175:             except Exception as e:
176:                 _log.error("Unhandled exception", exc_info=True)
177:                 results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
178:     return results
179: 
180: @router.post("/tukang")
181: async def import_tukang(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
182:     if file.content_type not in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.ms-excel"]:
183:         raise HTTPException(400, "Tipe file tidak valid. Harus format Excel (.xlsx)")
184:     check_openpyxl()
185:     content = await file.read()
186:     try:
187:         wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
188:     except Exception as e:
189:         _log.error("Unhandled exception", exc_info=True)
190:         raise HTTPException(400, f"File tidak valid: {e}")
191:     results = {"imported": 0, "skipped": 0, "errors": []}
192:     with db() as c:
193:         # ==============================================================================
194:         # [CONSOLIDATED TO core.settings.assert_head_branch]
195:         # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
196:         # current_branch = get_current_branch_id(c)
197:         # if current_branch != get_head_branch_id(c):
198:         #     raise HTTPException(403, "Otorisasi ditolak. Master Data hanya dapat diimpor di Kantor Pusat.")
199:         # ==============================================================================
200:         current_branch = assert_head_branch(c, "Master Data")
201: 
202:         group_map = {r['kode']: r['id'] for r in c.execute(
203:             "SELECT kode,id FROM labor_groups WHERE is_active=1"
204:         ).fetchall()}
205:         for i, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
206:             if not r or not r[0] or not r[1]: continue
207:             gkode = str(r[0]).strip(); nama = str(r[1]).strip()
208:             jabatan = str(r[2] or 'Tukang').strip()
209:             if gkode not in group_map:
210:                 results["skipped"] += 1
211:                 results["errors"].append(f"Baris {i}: Grup '{gkode}' tidak ditemukan"); continue
212:             if jabatan not in ('Mandor','Tukang','Kenek'): jabatan = 'Tukang'
213:             try:
214:                 no_ktp = str(r[3] or '').strip()
215:                 existing = c.execute(
216:                     "SELECT id FROM labor_members WHERE group_id=? AND LOWER(nama)=LOWER(?) AND is_active=1",
217:                     (group_map[gkode], nama)
218:                 ).fetchone()
219:                 if existing:
220:                     results["skipped"] += 1
221:                     results["errors"].append(f"Baris {i}: '{nama}' di grup '{gkode}' sudah ada, dilewati"); continue
222:                 now = get_current_time_str()
223: 
224:                 worker_kode = None
225:                 if no_ktp:
226:                     found = c.execute("SELECT kode FROM workers WHERE no_ktp=? LIMIT 1", (no_ktp,)).fetchone()
227:                     if found:
228:                         worker_kode = found["kode"]
229: 
230:                 if not worker_kode:
231:                     worker_kode = generate_kode(c, 'worker', nama)
232:                     c.execute(
233:                         "INSERT INTO workers(kode,nama,keahlian,no_ktp,npwp,npwp_ada,no_telp,alamat,tgl_lahir,"
234:                         "status,jenis_pegawai,ikut_bpjs_kes,ikut_bpjs_tk,bank_nama,bank_rekening,bank_atas_nama,is_active,"
235:                         "created_at,created_by,updated_at,updated_by,branch_id) "
236:                         "VALUES(?,?,?,?,?,0,?,?,?,'Aktif','Harian',0,0,?,?,?,1,?,?,?,?,?)",
237:                         (worker_kode, nama, jabatan.upper(), no_ktp, str(r[4] or '').strip(),
238:                          str(r[5] or '').strip(), str(r[6] or '').strip(), str(r[7] or '').strip(),
239:                          str(r[8] or '').strip(), str(r[9] or '').strip(),
240:                          str(r[11] or '').strip() if len(r) > 11 else '',
241:                          now, "import-excel", now, "import-excel", current_branch)
242:                     )
243:                 else:
244:                     c.execute(
245:                         "UPDATE workers SET nama=?, keahlian=?, npwp=?, no_telp=?, alamat=?, tgl_lahir=?, "
246:                         "bank_nama=?, bank_rekening=?, bank_atas_nama=?, updated_at=?, updated_by=? WHERE kode=?",
247:                         (nama, jabatan.upper(), str(r[4] or '').strip(), str(r[5] or '').strip(), str(r[6] or '').strip(), 
248:                          str(r[7] or '').strip(), str(r[8] or '').strip(), str(r[9] or '').strip(), 
249:                          str(r[11] or '').strip() if len(r) > 11 else '', now, "import-excel", worker_kode)
250:                     )
251: 
252:                 c.execute(
253:                     "INSERT INTO labor_members"
254:                     "(group_id,worker_kode,nama,jabatan,is_active, "
255:                     "created_at, created_by, updated_at, updated_by, branch_id) "
256:                     "VALUES(?,?,?,?,?,?,?,?,?,?)",
257:                     (group_map[gkode], worker_kode, nama, jabatan,
258:                      1 if len(r) > 10 and str(r[10]).strip() in ('1','true','True','Aktif') else 0,
259:                      now, "import-excel", now, "import-excel", current_branch)
260:                 )
261:                 results["imported"] += 1
262:             except Exception as e:
263:                 _log.error("Unhandled exception", exc_info=True)
264:                 results["skipped"] += 1; results["errors"].append(f"Baris {i}: {e}")
265:     return results
```

#### B. Kode REAL Verbatim Pola `K-07` di [payroll/core/validation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/core/validation.py#L11-L29), [payroll/repositories/employee_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/employee_repo.py#L92-L125,L197-L227) & [payroll/repositories/worker_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/worker_repo.py#L119-L152,L196-L229)
[payroll/core/validation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/core/validation.py#L11-L29):
```python
11: def validate_ptkp_for_entity(c, status_ptkp: str | None) -> str | None:
12:     """
13:     Validasi status PTKP berbasis status pemotong PPh 21 entitas:
14:     - Pemotong (status_pemotong_pph21 == '1'): status_ptkp wajib diisi & aktif di tax_ptkp.
15:     - Non-Pemotong (status_pemotong_pph21 == '0'): status_ptkp boleh kosong/None; jika diisi tetap dicek ke tax_ptkp.
16:     """
17:     from core.settings import is_pph21_withholder
18: 
19:     clean_ptkp = (status_ptkp or "").strip() or None
20:     if is_pph21_withholder(c) and not clean_ptkp:
21:         raise HTTPException(400, "Status PTKP wajib diisi karena perusahaan berstatus Pemotong PPh 21.")
22:     if clean_ptkp:
23:         exists = c.execute(
24:             "SELECT 1 FROM tax_ptkp WHERE kode = :kode AND is_active = 1",
25:             {"kode": clean_ptkp},
26:         ).fetchone()
27:         if not exists:
28:             raise HTTPException(400, f"Status PTKP '{clean_ptkp}' tidak ditemukan atau tidak aktif.")
29:     return clean_ptkp
```
[payroll/repositories/employee_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/employee_repo.py#L92-L125) *(blok `update` pada `L197-227` identik pola `"-"` di `personnel_tax_profiles`)* — `[FULL FROZEN FILE]`:
```python
92:         now = get_current_time_str()
93:         upd = c.execute(
94:             """
95:             UPDATE personnel_tax_profiles 
96:             SET skema_pemotongan=:skema, npwp=:npwp, status_ptkp=:ptkp 
97:             WHERE person_kode=:person_kode AND kat_emp=:kat_emp AND is_active=1
98:             """,
99:             {
100:                 "skema": getattr(b, "skema_pemotongan", "GROSS"),
101:                 "npwp": b.npwp or "",
102:                 "ptkp": (b.status_ptkp or "").strip() or "-",
103:                 "person_kode": kode,
104:                 "kat_emp": "EMPLOYEE"
105:             }
106:         ).rowcount
107: 
108:         if upd == 0:
109:             c.execute(
110:                 """
111:                 INSERT INTO personnel_tax_profiles 
112:                 (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active)
113:                 VALUES (:person_kode, :kat_emp, :skema, :npwp, :ptkp, :mulai, 1)
114:                 """,
115:                 {
116:                     "person_kode": kode,
117:                     "kat_emp": "EMPLOYEE",
118:                     "skema": getattr(b, "skema_pemotongan", "GROSS"),
119:                     "npwp": b.npwp or "",
120:                     "ptkp": (b.status_ptkp or "").strip() or "-",
121:                     "mulai": getattr(b, "tgl_masuk", now[:10]) or now[:10]
122:                 }
123:             )
124: 
125:         return {"ok": True, "kode": kode}
```
*(Catatan: `worker_repo.py:119-151` & `L196-229` memiliki struktur identik dengan `kat_emp = "WORKER"`).*

#### C. Diagnosis `import_routes.py` terhadap Kontrak `K-07`
1. `import_karyawan`:
   - `L165`: menyimpan `''` ke `employees.status_ptkp` bila kosong (seharusnya `None` / `NULL`).
   - Tidak memanggil `validate_ptkp_for_entity(c, ...)` sehingga tidak menolak baris kosong saat `is_pph21_withholder(c)` aktif, maupun menolak kode PTKP tidak valid di `tax_ptkp`.
   - Tidak menyinkronkan `personnel_tax_profiles` (`kat_emp='EMPLOYEE'`, `status_ptkp = clean_ptkp or '-'`, `branch_id = current_branch`).
   - `L177`: `except Exception as e:` menangkap `HTTPException` dengan `str(e) == ""` karena `HTTPException` menyimpan pesan pada `.detail`!
2. `import_tukang`:
   - `template_tukang` (`L64-65`) dan `import_tukang` (`L232-260`) belum memiliki dukungan kolom opsional `status_ptkp`, tidak memanggil `validate_ptkp_for_entity`, dan tidak menyinkronkan `personnel_tax_profiles` (`kat_emp='WORKER'`, `branch_id = current_branch`).
   - `L236`: men-hardcode `npwp_ada = 0` meskipun kolom `npwp` (`r[4]`) terisi.
   - `L250`: `UPDATE workers` tidak memperbarui `npwp_ada` maupun `status_ptkp`.
3. Selain itu, ditemukan anomali sampingan di `employee_repo.py` & `worker_repo.py` (`[FULL FROZEN FILE]`): `INSERT INTO personnel_tax_profiles` tidak menyertakan `branch_id` sehingga jatuh ke DDL `DEFAULT 0` (dibuktikan langsung pada DB Production `TKGRMB-RIA008/SUH009/DED010` yang ber-`branch_id = 0`) — dicatat sebagai **`F-68`**.

#### D. Data Read-Only DB Production (`F-23`)
```json
{
  "F23_withholder": [
    {"key": "current_branch_id", "value": "10000"},
    {"key": "head_branch_id", "value": "10000"},
    {"key": "status_pemotong_pph21", "value": "0"}
  ],
  "F23_employees_count": 3,
  "F23_workers_count": 10,
  "F23_ptp_summary": [
    "10 baris ber-branch_id = 10000",
    "3 baris terbaru (TKGRMB-RIA008, TKGRMB-SUH009, TKGRMB-DED010, berlaku_mulai 2026-10-24) ber-branch_id = 0"
  ]
}
```
Seluruh `3` karyawan dan `10` tukang di DB Production saat ini memiliki baris di `personnel_tax_profiles` (`skema_pemotongan='GROSS'`), namun `3` baris worker terbaru memiliki `branch_id = 0`.

---

### 2.4. Item 4 — `F-21` (Poin 2: Portabilitas PostgreSQL pada `payroll/repositories/payroll_payment_repo.py`)

#### A. Hasil Grep `INSERT OR IGNORE|ON CONFLICT` & Pola `core/db_adapter.py`
- Pada [payroll/repositories/payroll_payment_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/payroll_payment_repo.py):
  - `L104`: `INSERT OR IGNORE INTO sumber_dana ...`
  - `L114`: `INSERT OR IGNORE INTO sumber_dana ...`
  - Tidak ada `INSERT OR IGNORE` atau `ON CONFLICT` lain di file ini.
- Pada [core/db_adapter.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/db_adapter.py#L1-L390):
  - Adapter `_PostgreSQLAdapter._translate(sql)` hanya mengganti `?` -> `%s` (`L322`). Ia **tidak** menerjemahkan `INSERT OR IGNORE` ke `ON CONFLICT DO NOTHING`.
  - Kontrak `db_adapter.py` mendefinisikan `c.integrity_error()` untuk kedua driver.

#### B. Kode REAL Verbatim [payroll/repositories/payroll_payment_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/payroll_payment_repo.py#L94-L126) *(Non-Frozen)*
```python
94:     @staticmethod
95:     def ensure_corporate_sources(c, head_branch_id):
96:         """Auto-provision corporate payment sources from active settings and bank_accounts."""
97:         if not head_branch_id or int(head_branch_id) <= 0:
98:             return
99:         # 1. Kas Operasional (CASH) dari settings.akun_kas (kosong di Fresh DB -> tidak membuat SD-KAS)
100:         kas_setting = c.execute("SELECT value FROM settings WHERE key='akun_kas'").fetchone()
101:         kas_coa = (kas_setting['value'] if kas_setting else '').strip()
102:         if kas_coa:
103:             c.execute("""
104:                 INSERT OR IGNORE INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
105:                 VALUES ('SD-KAS', 'Kas Operasional', 'CASH', ?, NULL, 1, ?, 'system')
106:             """, (kas_coa, head_branch_id))
107: 
108:         # 2. Rekening Bank (BANK) dari master bank_accounts aktif
109:         banks = c.execute("SELECT kode, bank_nama, no_rekening, coa_kode FROM bank_accounts WHERE is_active=1").fetchall()
110:         for b in banks:
111:             sd_kode = f"SD-{b['kode']}"
112:             sd_nama = f"{b['bank_nama']} - {b['no_rekening']}"
113:             c.execute("""
114:                 INSERT OR IGNORE INTO sumber_dana (kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id, created_by)
115:                 VALUES (?, ?, 'BANK', ?, ?, 1, ?, 'system')
116:             """, (sd_kode, sd_nama, b['coa_kode'], b['kode'], head_branch_id))
117: 
118:     @staticmethod
119:     def list_sources(c, branch_id, head_branch_id, include_inactive: bool = False):
120:         PayrollPaymentRepository.ensure_corporate_sources(c, head_branch_id)
121:         active_sql = "" if include_inactive else " AND is_active=1"
122:         return rows(c.execute(
123:             f"SELECT * FROM sumber_dana WHERE branch_id IN (?,?){active_sql} ORDER BY is_active DESC, nama",
124:             (branch_id, head_branch_id),
125:         ).fetchall())
```
*(Catatan temuan sampingan: `list_payments` pada `L173-181` memiliki `SELECT p.*, s.nama AS sumber_dana_nama, s.jenis AS sumber_dana_jenis, ... GROUP BY p.kode` — di PostgreSQL kolom non-agregat `s.nama`, `s.jenis`, `w.nama`, `e.nama` wajib masuk `GROUP BY` — dicatat sebagai **`F-67`**).*

#### C. Data Read-Only DB Production (`F-21`)
```json
{
  "F21_sumber_dana": [
    {"kode": "SD-KAS", "nama": "Kas Operasional", "jenis": "CASH", "coa_kode": "1100010", "bank_account_kode": null, "is_active": 1, "branch_id": 10000},
    {"kode": "SD-BNKRMB-BCA001", "nama": "BCA PROYEK - 1270290350", "jenis": "BANK", "coa_kode": "1110010", "bank_account_kode": "BNKRMB-BCA001", "is_active": 1, "branch_id": 10000}
  ],
  "F21_bank_accounts": [
    {"kode": "BNKRMB-BCA001", "bank_nama": "BCA PROYEK", "no_rekening": "1270290350", "coa_kode": "1110010", "is_active": 1, "branch_id": 10000}
  ],
  "F21_akun_kas": [{"key": "akun_kas", "value": "1100010"}]
}
```

---

### 2.5. Item 5 — `F-62` (`pajak_resto_aktif` di `core/settings_hygiene.py`)

#### A. Hasil Grep Repo-Wide (`pajak_resto_aktif` / `pajak_resto`)
- Grep `pajak_resto_aktif` pada seluruh kode aktif (`core/`, `routes/`, `gl_engine/`, `migrations/`, `payroll/`, `banking/`, `rab/`, `frontend-v2/src/`, `config/`): **0 kecocokan**.
- Grep `pajak_resto` pada kode & konfigurasi aktif:
  - `core/settings_hygiene.py:72`: `"akun_pajak_resto": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",`
  - `frontend-v2/src/pages/COAPage.jsx:111`: `'akun_pajak_resto',` (di dalam `HIDDEN_LEGACY_SETTING_KEYS`).
- `config/seed_settings.json` & `config/seed_manifest.json`: **False** (tidak berisi `pajak_resto_aktif` maupun `akun_pajak_resto`).

#### B. Kode REAL Verbatim [core/settings_hygiene.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings_hygiene.py#L66-L120) & (`L326-353`) *(Non-Frozen)*
```python
66: # Key yatim/usang yang tidak memiliki konsumen aktif di backend maupun UI Pengaturan.
67: # Catatan: `akun_kasbon_karyawan` dicek dinamis terhadap `personnel_types.settings_key_kasbon`
68: # agar tidak pernah terhapus jika masih ditunjuk tabel jenis personalia.
69: DEAD_ORPHAN_CANDIDATES: Dict[str, str] = {
70:     "akun_dana_kerja_mandor": "Key warisan lama tanpa pembaca aktif di backend maupun _ALLOWED_SETTINGS_KEYS.",
71:     "akun_hpp": "Digantikan oleh inv_categories.coa_hpp_kode dan fallback UI inv_coa_hpp.",
72:     "akun_pajak_resto": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
73:     "akun_service_charge": "Key modul F&B lama yang telah dikeluarkan dari _ALLOWED_SETTINGS_KEYS.",
74: }
```
```python
113: def _table_exists(c, table_name: str) -> bool:
114:     row = c.execute(
115:         "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
116:         (table_name,),
117:     ).fetchone()
118:     return row is not None
```
```python
326:     # 2. Dead orphan candidates (tidak punya pembaca runtime)
327:     dynamic_dead = dict(DEAD_ORPHAN_CANDIDATES)
328:     if "akun_kasbon_karyawan" in settings_map and "akun_kasbon_karyawan" not in personnel_keys:
329:         dynamic_dead["akun_kasbon_karyawan"] = (
330:             "Tidak direferensikan di personnel_types.settings_key_kasbon maupun backend/UI aktif."
331:         )
332: 
333:     for dead_key, desc in dynamic_dead.items():
334:         if dead_key not in settings_map:
335:             continue
336:         dead_val = settings_map.get(dead_key, "").strip()
337:         if dead_key in personnel_keys:
338:             continue
339:         if dead_key in seed_keys and not dead_val:
340:             continue
341:         links = inspect_coa_links(c, dead_val, exclude_setting_key=dead_key) if dead_val else {"coa_exists": False}
342:         items.append({
343:             "key": dead_key,
344:             "value": dead_val,
345:             "classification": "DEAD_ORPHAN",
346:             "canonical_key": None,
347:             "canonical_value": None,
348:             "clear_mode": "EMPTY_VALUE" if dead_key in seed_keys else "DELETE_ROW",
349:             "action": "DELETE_DEAD_ORPHAN",
350:             "reason": desc,
351:             "links": links,
352:         })
```
**Akar Masalah (`T-10`):** Pada [T10_TAHAP_AB_F10_F12.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/T10_TAHAP_AB_F10_F12.md#L2228-L2229), tercatat bahwa DB Production masih menyimpan `{"key": "pajak_resto_aktif", "value": "0"}`, sementara `DEAD_ORPHAN_CANDIDATES` baru mendaftarkan `akun_pajak_resto` dan belum mendaftarkan `pajak_resto_aktif`. Akibatnya, saat `audit_settings_hygiene(c)` dijalankan pada DB Production hari ini, hasilnya kosong (`items: []`, `summary: {}`)!

#### C. Data Read-Only DB Production (`F-62`)
```json
{
  "F62_settings_tax_resto": [
    {"key": "akun_ppn_keluaran", "value": "2230010", "updated_at": "2026-10-21 15:49:16", "updated_by": "AUDIT_REMEDIATION"},
    {"key": "akun_ppn_masukan", "value": "1150012", "updated_at": "2026-10-21 15:49:16", "updated_by": "AUDIT_REMEDIATION"},
    {"key": "pajak_resto_aktif", "value": "0", "updated_at": null, "updated_by": null},
    {"key": "ppn_rate", "value": "11", "updated_at": null, "updated_by": null},
    {"key": "tax_profile_locked", "value": "1", "updated_at": "2026-11-03 06:51:27", "updated_by": null},
    {"key": "tax_regime", "value": "UMKM_FINAL", "updated_at": "2026-10-07 07:17:32", "updated_by": null},
    {"key": "tax_tier", "value": "TIER_NON_PKP", "updated_at": null, "updated_by": null}
  ],
  "F62_PB1_rate": [
    {"kode": "PB1-10", "nama": "PB1 Restoran 10%", "jenis": "PB1", "tarif_bp": 1000, "coa_kode": null, "is_active": 1, "default_coa_kode": null}
  ],
  "audit_settings_hygiene_live": {
    "total_settings": 103,
    "personnel_settings_keys": ["akun_kasbon_employee", "akun_kasbon_tk"],
    "items": [],
    "unknown_coa_keys": [],
    "summary": {}
  }
}
```
Selaras dengan `T-10` (`K-13`), PB1 diaktifkan murni melalui `tax_rates` (`jenis='PB1'`, `coa_kode` Liabilitas aktif) tanpa sakelar `pajak_resto_aktif`.

---

### 2.6. Item 6 — `F-09` (`frontend-v2/package.json:8` `prebuild` -> `tools/sync_sidebar.py`)

#### A. Kode REAL Verbatim [frontend-v2/package.json](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/package.json#L1-L34) *(Non-Frozen)*
```json
1: {
2:   "name": "frontend-v2",
3:   "private": true,
4:   "version": "0.0.0",
5:   "type": "module",
6:   "scripts": {
7:     "dev": "vite",
8:     "prebuild": "python ../tools/sync_sidebar.py --check",
9:     "build": "vite build",
10:     "lint": "eslint .",
11:     "preview": "vite preview"
12:   },
13:   "dependencies": {
14:     "@tailwindcss/vite": "^4.3.1",
15:     "dexie": "^4.4.4",
16:     "react": "^19.2.6",
17:     "react-colorful": "^5.7.0",
18:     "react-dom": "^19.2.6",
19:     "react-router-dom": "^7.17.0",
20:     "recharts": "^3.8.1",
21:     "tailwindcss": "^4.3.1"
22:   },
23:   "devDependencies": {
24:     "@eslint/js": "^10.0.1",
25:     "@types/react": "^19.2.14",
26:     "@types/react-dom": "^19.2.3",
27:     "@vitejs/plugin-react": "^6.0.1",
28:     "eslint": "^10.3.0",
29:     "eslint-plugin-react-hooks": "^7.1.1",
30:     "eslint-plugin-react-refresh": "^0.5.2",
31:     "globals": "^17.6.0",
32:     "vite": "^8.0.12"
33:   }
34: }
```

#### B. Pemeriksaan `tools/` & Grep Repo-Wide (`sync_sidebar`)
- `Get-ChildItem "tools"` menghasilkan **kosong** (direktori `tools/` tidak memiliki isi / tidak ditemukan skrip).
- `Test-Path "tools\sync_sidebar.py"` = **`False`**.
- Grep `sync_sidebar` di seluruh repositori:
```text
[F09_sidebar] .\frontend-v2\package.json:8:     "prebuild": "python ../tools/sync_sidebar.py --check",
```
Tidak ada satu pun referensi lain atau skrip pengganti di seluruh repositori.

---

### 2.7. Item 7 — Inventaris Read-Only Backfill Log `T-10` (Untuk Disinkronkan pada Tahap C `T-12`)

Berdasarkan pembacaan terhadap [00_LOG_TEMUAN_DAN_KEPUTUSAN.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md), [T10_TAHAP_AB_F10_F12.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/T10_TAHAP_AB_F10_F12.md), [T10_TAHAP_C_HASIL_EKSEKUSI.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/T10_TAHAP_C_HASIL_EKSEKUSI.md), dan [T10_TAHAP_C2_COUNTER_AUDIT.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/T10_TAHAP_C2_COUNTER_AUDIT.md), berikut lubang pencatatan pada `00_LOG_TEMUAN_DAN_KEPUTUSAN.md` yang wajib disinkronkan pada Tahap C `T-12` (bersama penutupan `T-12`):

1. **Pembaruan Status Temuan Eksisting di `DAFTAR TEMUAN`:**
   - **`F-10` (`L20`):** Saat ini masih tertulis `OPEN`. Pasca `T-10` (`K-13`), statusnya adalah **`SELESAI` *(T-10 / K-13, 2026-11-19)***.
   - **`F-12` (`L22`):** Saat ini masih tertulis `OPEN`. Pasca `T-10` (`K-13` & `Tahap C-2`), statusnya adalah **`SELESAI` *(T-10 / K-13 & C-2, 2026-11-19)***.

2. **Entri Temuan Baru `T-10` yang Hilang antara `F-59` (`L69`) dan `F-63` (`L70`):**
   - **`F-60`** (`T-10`, `KODE-VALID-FE`, `frontend-v2/src/pages/DirectSalesPage.jsx:393`): *Hardcode Kode Tarif Non-Eksis `'PPN11'` di POS FE & Pemblokiran PB1 Non-PKP* — fallback `'PPN11'` tidak eksis di `tax_rates` (`kode = 'PPN'`) dan toggle pajak POS memblokir PB1 pada entitas Non-PKP. Status: **`SELESAI` *(T-10 / K-13 & C-2, 2026-11-19)***.
   - **`F-61`** (`T-10`, `PSAK-AUDIT` / `KODE-VALID`, `routes/report_pdf_api.py:2184-2193, 2526-2535`): *Cetakan Voucher AP & Faktur AR PDF Menampilkan Nominal Bruto Baris Tanpa Baris Diskon* — kotak `totals` menampilkan DPP neto sementara baris tabel menampilkan nominal bruto tanpa baris `Total Bruto` & `Diskon`, sehingga penjumlahan baris tidak cocok dengan DPP saat `nominal_diskon > 0`. Status: **`SELESAI` *(T-10 / K-13, 2026-11-19)***.
   - **`F-62`** (`T-10`, `HYGIENE` / `KODE-VALID`, `core/settings_hygiene.py:69-74`): *Sisa Key Legacy `pajak_resto_aktif` di Tabel `settings` DB Production* — DB Production menyimpan `pajak_resto_aktif = '0'`, namun `core/settings_hygiene.py` baru mendaftarkan `akun_pajak_resto` di `DEAD_ORPHAN_CANDIDATES` dan belum mendaftarkan `pajak_resto_aktif`. Status saat ini: **`OPEN`** *(masuk skop perbaikan `T-12`!)*.

3. **Entri Keputusan yang Hilang antara `K-12` (`L91`) dan `K-14` (`L92`):**
   - **`K-13`** (`T-10`, `F-10` + `F-12` + `F-60` + `F-61` + `Tahap C-2`):
     Ringkasan resmi untuk dibackfill:
     - `F-10`: `routes/purchase_api.py` (`create_invoice` & `create_instant_cash`) mengakumulasi `total_before_tax += net_sen` (`nom_sen - diskon_sen`), `ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen`, dan FE `PurchaseInvoicesPage.jsx`/`PurchaseVoucherPreviewModal.jsx` diselaraskan tanpa pemotongan diskon ganda.
     - `F-12`: Klasifikasi pajak komersial 3-arah (`PPN` | `PB1` | `PPH`) fail-closed di `core/tax_policy.py` + `assert_tax_liability_coa` di `core/settings.py`; `PB1` pada penjualan (`sales_api.py`, `direct_sales_api.py`) mengkredit COA Liabilitas PB1 dan terbuka untuk entitas Non-PKP; `PB1` pada pembelian (`purchase_api.py`, `core/inventory_valuation.py`) diserap ke biaya/HPP/persediaan & dilewati di `tax_ledger_entries`; pelaporan & register (`purchase_report_api.py`, `report_pdf_api.py` + `merge_cells("A1:I1")`, `project_cash_absorption_api.py`, `gl_engine/reports.py` via `_posted_pb1_credit_coas` + `pb1_candidate_coas`, `reports_api.py`) serta UI (`DasarPajakPage.jsx`, `PurchaseInvoicesPage.jsx`, `SalesInvoicesPage.jsx`, `DirectSalesPage.jsx`, `PurchaseVoucherPreviewModal.jsx`, `CommercialInvoicePreviewModal.jsx`) dipisahkan 3-arah.
     - `F-60`: `DirectSalesPage.jsx` memakai pemilih `availablePosTaxes` (PPN saat PKP valid + PB1 ber-COA aktif) dan menghapus fallback `'PPN11'`.
     - `F-61`: `report_pdf_api.py` menambah baris `Total Bruto` & `Diskon` pada `ap_totals` & `sales_totals` ketika diskon > 0 tanpa mengubah `TEMPLATES/base_document.html`.
     - Batas `K-13`: `migrations/runner.py`, DB Production, `core/settings_hygiene.py` (`F-62`), dan fitur Setoran Pajak Komersial (`F-53`) tidak disentuh.

---

## 3. TAHAP B — ANALISIS DAMPAK & USULAN DESAIN SURGICAL UNTUK `K-15`

### 3.1. Rancangan Presisi Item 1 — `F-07` (Poin 3 & 4)
1. **`frontend-v2/src/pages/ContractorBillingPage.jsx` (`L2566`):**
   - Ganti `projectCtx?.project?.coa_revenue_kode || '-'` -> `projectCtx?.project?.resolved_revenue_coa || '-'` (selaras 100% dengan `routes/contractor_billing_api.py:992`).
2. **`routes/contractor_billing_api.py` (`get_project_billing_context`):**
   - Pada `dp_payments` (`L882-886`): tambahkan filter `AND ph.branch_id = ?` dengan parameter `(branch_id, cust_kode, project_kode)` agar identik dengan `dp_rows` (`L818`) dan `termin_payments` (`L866`).
   - Pada `billed_termin_rows` (`L940-944`): tambahkan filter `AND branch_id = ?` dengan parameter `(project_kode, branch_id)`.
   - *(Opsional bila disetujui bersama `F-66`, atau dicatat terpisah):* `tanggal_mulai` & `tanggal_selesai` pada `cc` (`L783-787` & `L982-993`) dan `branch_id` pada `create_contractor_billing`/`update_contractor_billing` (`L1082, 1153, 1337`). Untuk menjaga *zero scope creep*, usulan inti `K-15` memfokuskan perubahan tepat pada `L884`, `L942` di BE dan `L2566` di FE.

### 3.2. Rancangan Presisi Item 2 — `F-27` (Integrasi `petty_cash_lines` ke `get_variance_report`)

#### Perbandingan Opsi Kontrak Respons `get_variance_report`
| Kriteria | **Opsi A (Backward-Compatible + Breakdown Transparan — Direkomendasikan)** | Opsi B (Ubah Nama Kunci `realisasi_invoice` -> `realisasi_total`) |
|---|---|---|
| **Struktur per komponen & `total`** | Pertahankan `realisasi_invoice` (khusus invoice), tambah `realisasi_petty_cash` dan `realisasi_total` (`realisasi_invoice + realisasi_petty_cash`); `deviasi_pagu_vs_realisasi = realisasi_total - pagu`; `flag = 'OVER'` bila `realisasi_total > pagu`. Pada `total`: tambah `realisasi_petty_cash` & `realisasi_total` sambil tetap mempertahankan `realisasi_invoice`. | Menghapus/mengganti nama `realisasi_invoice` |
| **Keamanan kontrak API** | 100% backward-compatible bagi pemanggil yang tetap membaca `realisasi_invoice`, sekaligus memberi kejelasan audit antara belanja faktur vs kas kecil. | Berisiko mematahkan konsumen eksternal yang membaca `realisasi_invoice` |
| **Portabilitas & Akurasi** | ANSI-SQL portabel, 0 pengubahan DDL | Sama |

*(Catatan pembanding Opsi A1 vs A2 terkait nilai `realisasi_invoice`: pada Opsi A di atas, `realisasi_invoice` tetap murni invoice sementara `realisasi_petty_cash` terpisah dan `realisasi_total = realisasi_invoice + realisasi_petty_cash` dipakai untuk `deviasi_pagu_vs_realisasi` & `flag`. Apabila diinginkan alternatif agar `realisasi_invoice` menyimpan total gabungan—tidak disarankan karena menyesatkan secara semantik—Opsi A dengan field `realisasi_petty_cash` + `realisasi_total` jauh lebih jujur secara akuntansi dan tetap tidak menghapus key `realisasi_invoice`.)*

#### Kueri Realisasi Kas Kecil (ANSI-SQL Portabel SQLite + PostgreSQL)
```sql
SELECT pl.rab_komponen_kode AS k,
       COALESCE(SUM(pl.nominal), 0) AS v
FROM petty_cash_lines pl
JOIN petty_cash pc ON pc.index_id = pl.petty_cash_index_id
JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
JOIN rab_komponen rk_chk ON rk_chk.kode = pl.rab_komponen_kode
JOIN rab_item ri_chk ON ri_chk.kode = rk_chk.item_kode
JOIN rab_kelompok rkel_chk ON rkel_chk.kode = ri_chk.kelompok_kode
JOIN rab_fase rf_chk ON rf_chk.kode = rkel_chk.fase_kode
JOIN rab_version rv_chk ON rv_chk.kode = rf_chk.version_kode
JOIN rab_project rp_chk ON rp_chk.kode = rv_chk.project_kode
WHERE rv_chk.project_kode = ?
  AND UPPER(rv_chk.status) = 'APPROVED'
  AND COALESCE(rv_chk.is_active, 1) = 1
  AND pc.tipe = 'KELUAR'
  AND COALESCE(pc.is_void, 0) = 0
  AND COALESCE(pc.is_active, 1) = 1
  AND pc.branch_id = rp_chk.branch_id
  AND pc_ptj.tipe = 'PERTANGGUNGJAWABAN'
  AND UPPER(pc_ptj.status) = 'LUNAS'
  AND COALESCE(pc_ptj.is_void, 0) = 0
  AND COALESCE(pc_ptj.is_active, 1) = 1
  AND pc_ptj.branch_id = rp_chk.branch_id
  AND pl.rab_komponen_kode IS NOT NULL
GROUP BY pl.rab_komponen_kode
```
- **Perlindungan Void & Draft:** Draf `DRF-PTJWB-...` (`pc.tipe='PERTANGGUNGJAWABAN'`, `pc.status='PENDING'`) ditolak karena `pc.tipe = 'KELUAR'` & `pc_ptj.tipe = 'PERTANGGUNGJAWABAN'` & `UPPER(pc_ptj.status) = 'LUNAS'`. SPJ `PERTANGGUNGJAWABAN` yang di-void (`is_void=1`, `status='VOID'`) maupun dana induk `KELUAR` yang di-void (`is_void=1`, `status='VOID'`) ikut tersaring tuntas.
- **Anti Double-Counting:** Auto-drain `KAS_KECIL` (`purchase_api.py:1552`) memiliki `link_02 = NULL` & `rab_komponen_kode = NULL`, sehingga tidak pernah masuk.
- **Membutuhkan `[OVERRIDE FROZEN FILE]`** pada `core/po_match_service.py` (khusus fungsi `get_variance_report`).

### 3.3. Rancangan Presisi Item 3 — `F-23` (Import Karyawan & Tukang di `routes/import_routes.py`)
1. **`import_karyawan` (`routes/import_routes.py:110-178`):**
   - Baca `raw_ptkp = str(r[14] or '').strip() if len(r) > 14 else ''`.
   - Panggil `clean_ptkp = validate_ptkp_for_entity(c, raw_ptkp)` (`payroll/core/validation.py:11`):
     - Bila entitas Pemotong (`is_pph21_withholder(c) == True`) dan kosong -> tolak baris (tangkap `HTTPException as he`, catat `he.detail` ke `results["errors"]`, `results["skipped"] += 1`).
     - Bila Non-Pemotong dan kosong -> `clean_ptkp = None` (`NULL` di `employees.status_ptkp`, **tanpa** `''` dan **tanpa** `'TK/0'`).
     - Bila diisi -> wajib ada & aktif di `tax_ptkp`.
   - Simpan `clean_ptkp` ke `employees.status_ptkp`.
   - Sinkronkan `personnel_tax_profiles` (`kat_emp = 'EMPLOYEE'`):
     - `ptp_ptkp = clean_ptkp if clean_ptkp else "-"`
     - `tgl_mulai_val = (str(r[9] or '').strip()[:10]) or now[:10]`
     - Pertama jalankan `UPDATE personnel_tax_profiles SET npwp = ?, status_ptkp = ?, branch_id = ?, updated_at = ?, updated_by = ? WHERE person_kode = ? AND kat_emp = 'EMPLOYEE' AND is_active = 1` (mempertahankan `skema_pemotongan` jika re-import).
     - Jika `c.rowcount == 0`, jalankan `INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id, created_at, created_by) VALUES (?, 'EMPLOYEE', 'GROSS', ?, ?, ?, 1, ?, ?, 'import-excel') ON CONFLICT(person_kode, berlaku_mulai) DO UPDATE SET kat_emp=excluded.kat_emp, npwp=excluded.npwp, status_ptkp=excluded.status_ptkp, is_active=1, branch_id=excluded.branch_id, updated_at=excluded.created_at, updated_by=excluded.created_by`.
     - **Catatan `branch_id`:** Eksplisit menyertakan `branch_id = current_branch` (tidak jatuh ke `0`).

2. **Perbandingan Opsi untuk `import_tukang` (`routes/import_routes.py:58-79, 180-265`):**

| Kriteria | **Opsi A (Dukung Kolom Opsional `status_ptkp` Col-13 + Sync `personnel_tax_profiles` — Direkomendasikan)** | Opsi B (Hanya Sync `import_karyawan`, Biarkan `import_tukang` Tanpa `personnel_tax_profiles`) |
|---|---|---|
| **Konsistensi dengan `K-07`** | `workers.status_ptkp` (`NULL` bila kosong) dan `personnel_tax_profiles` (`kat_emp='WORKER'`, `status_ptkp='-'` atau valid `tax_ptkp`, `branch_id=current_branch`) 100% sinkron. | Tukang hasil import tidak punya baris di `personnel_tax_profiles`, sehingga saat perusahaan menjadi Pemotong PPh 21 (`status_pemotong_pph21='1'`) `upah_service` gagal `HTTP 400`. |
| **Kompatibilitas Excel 12-kolom lama** | Tetap kompatibel 100%: `r[12]` dibaca bila `len(r) > 12`, selain itu dianggap `None`. Non-Pemotong tetap lolos 12-kolom; Pemotong gagal fail-closed per baris dengan pesan jelas `he.detail`. | Tidak mengubah template |
| **Perbaikan `npwp_ada` bonus** | Memperbaiki `npwp_ada = 1 if npwp_val else 0` agar konsisten dengan `import_karyawan` & `WorkerBody`. | Membiarkan `npwp_ada = 0` meski NPWP terisi. |

### 3.4. Rancangan Presisi Item 4 — `F-21` Poin 2 (`payroll/repositories/payroll_payment_repo.py`)

#### Perbandingan Opsi Portabilitas `ensure_corporate_sources`
| Kriteria | **Opsi 1: `INSERT INTO ... ON CONFLICT (kode) DO NOTHING` (Direkomendasikan)** | Opsi 2: `SELECT 1 FROM sumber_dana WHERE kode=?` lalu `INSERT` |
|---|---|---|
| **Portabilitas SQLite + PostgreSQL** | Standar SQL modern yang didukung identik oleh SQLite (>= 3.24) dan PostgreSQL (>= 9.5). Kolom `sumber_dana.kode` adalah `TEXT PRIMARY KEY NOT NULL` (`migrations/runner.py:1734`). | Portabel di semua versi SQL |
| **Concurrency / Race Condition** | **Atomik** di level SQL — bebas *race condition* TOCTOU jika dua request `list_sources` memanggil `ensure_corporate_sources` bersamaan. | Rentan `IntegrityError` jika dua transaksi paralel melakukan `SELECT` -> `None` -> `INSERT` serentak. |
| **Kesederhanaan Kode** | Perubahan minimal tepat di `L104` dan `L114` (`INSERT OR IGNORE INTO sumber_dana` -> `INSERT INTO sumber_dana ... ON CONFLICT(kode) DO NOTHING`). | Menambah 2x round-trip `SELECT` per iterasi. |

### 3.5. Rancangan Presisi Item 5 — `F-62` (`pajak_resto_aktif` di `core/settings_hygiene.py`)

#### Perbandingan Opsi Penanganan `F-62` (Selaras `T-10` `K-13` & Larangan Mutasi DB Production)
| Kriteria | **Opsi 1: Tambah `"pajak_resto_aktif"` ke `DEAD_ORPHAN_CANDIDATES` di `core/settings_hygiene.py` (Direkomendasikan)** | Opsi 2: Opsi 1 + Hapus langsung row `pajak_resto_aktif` di DB Production |
|---|---|---|
| **Kepatuhan Aturan Strict Read-Only DB Production** | Mematuhi 100% larangan mutasi DB Production. Begitu `pajak_resto_aktif` didaftarkan pada `DEAD_ORPHAN_CANDIDATES`, `audit_settings_hygiene(c)` otomatis mendeteksi key tersebut sebagai `DEAD_ORPHAN` (`clear_mode = "DELETE_ROW"`, `action = "DELETE_DEAD_ORPHAN"`), dan `apply_settings_hygiene(c)` bersih menghapusnya + mencatat `audit_log` saat dijalankan di DB operasional/test. | **Melanggar** batasan tiket yang melarang mutasi DB Production. |
| **Keselarasan dengan `T-10` (`K-13`)** | Konsisten 100%: `PB1` sepenuhnya dikelola via `tax_rates`/`tax_jenis` tanpa flag `pajak_resto_aktif`; sejajar dengan `akun_pajak_resto` & `akun_service_charge` di `DEAD_ORPHAN_CANDIDATES` (`L72-73`). | Sama, namun menyentuh DB Production. |
| **Kesiapan Uji** | Dapat diuji penuh pada DB `:memory:` / `tmp_path` (`audit_settings_hygiene` + `apply_settings_hygiene`). | — |

### 3.6. Rancangan Presisi Item 6 — `F-09` (`frontend-v2/package.json:8`)

#### Perbandingan Opsi Penanganan `F-09`
| Kriteria | **Opsi 1: Hapus baris `"prebuild": "python ../tools/sync_sidebar.py --check",` di `frontend-v2/package.json` (Direkomendasikan)** | Opsi 2: Buat ulang file `tools/sync_sidebar.py` dummy |
|---|---|---|
| **Kebenaran Teknis & Anti-Overengineering** | `tools/sync_sidebar.py` tidak eksis dan tidak ada konsumen/aturan yang memerlukannya (`0` referensi lain di repo). Menghapus script yatim membuat `npm run build` berjalan langsung mengeksekusi `vite build` dengan exit code `0`. | **Melanggar aturan anti-kode-palsu / over-engineering** karena menciptakan skrip fiktif baru tanpa spesifikasi. |
| **Dampak ke Build & Dev** | `npm run build` dan `npx vite build` langsung identik & bersih. | Menambah artefak tanpa guna. |

---

### 3.7. Daftar Lengkap File Target Tahap C, Status `frozen_list.txt`, & Kebutuhan `[OVERRIDE FROZEN FILE]`

| No | File Target Tahap C | Status di `00_SYSTEMATRIBUT/frozen_list.txt` | Status Header File | Kebutuhan `[OVERRIDE FROZEN FILE]` | Ringkasan Perubahan |
|---|---|---|---|---|---|
| 1 | [frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx) | **Tidak Terdaftar** | Non-Frozen | Tidak | `F-07` poin 3: `L2566` `coa_revenue_kode` -> `resolved_revenue_coa`. |
| 2 | [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) | **Tidak Terdaftar** | Non-Frozen | Tidak | `F-07` poin 4: tambah `AND ph.branch_id = ?` di `dp_payments` (`L884`) & `AND branch_id = ?` di `billed_termin_rows` (`L942`). |
| 3 | [core/po_match_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/po_match_service.py) | **Terdaftar (`L87`)** | `[FULL FROZEN FILE]` (`L2`) | **YA — Wajib `[OVERRIDE FROZEN FILE]`** | `F-27`: integrasi `petty_cash_lines` (`PERTANGGUNGJAWABAN` `LUNAS`, `is_void=0`, branch match, anti-draft) ke `get_variance_report` (`Opsi A`). |
| 4 | [routes/import_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py) | **Tidak Terdaftar** | Non-Frozen | Tidak | `F-23`: validasi `validate_ptkp_for_entity`, simpan `NULL` bila kosong Non-Pemotong, tangkap `HTTPException.detail`, sync `personnel_tax_profiles` (dengan `branch_id`) pada `import_karyawan` & `import_tukang` (+ col-13 opsional `status_ptkp` & `npwp_ada`). |
| 5 | [payroll/repositories/payroll_payment_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/payroll_payment_repo.py) | **Tidak Terdaftar** | Non-Frozen | Tidak | `F-21` poin 2: ganti `INSERT OR IGNORE INTO sumber_dana` (`L104, L114`) menjadi `INSERT INTO sumber_dana ... ON CONFLICT(kode) DO NOTHING`. |
| 6 | [core/settings_hygiene.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings_hygiene.py) | **Tidak Terdaftar** | Non-Frozen | Tidak | `F-62`: tambahkan `"pajak_resto_aktif"` ke `DEAD_ORPHAN_CANDIDATES`. |
| 7 | [frontend-v2/package.json](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/package.json) | **Tidak Terdaftar** | Non-Frozen | Tidak | `F-09`: hapus `"prebuild": "python ../tools/sync_sidebar.py --check",` (`L8`). |
| 8 | [00_LOG_TEMUAN_DAN_KEPUTUSAN.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md) | **Tidak Terdaftar** | Log Audit | Tidak | Backfill `T-10` (`F-10`, `F-12`, `F-60`, `F-61`, `F-62`, `K-13`) + tutup `T-12` (`F-07`, `F-09`, `F-21`, `F-23`, `F-27`, `F-62`) + catat `K-15` & `F-66+`. |
| 9 | `tests/test_t12_sapu_bersih.py` | Baru | File Uji Baru | Tidak | Uji deterministik terisolasi pada `tmp_path` menggunakan DDL resmi `migrations/runner.py`. |

**Catatan Kepatuhan Frozen:** Satu-satunya berkas `[FULL FROZEN FILE]` yang disentuh di Tahap C adalah `core/po_match_service.py` (`L87` di `frozen_list.txt`). Pengguna harus membuka atribut read-only OS-nya sebelum eksekusi Tahap C (`06_UNLOCK_FOR_EDIT.bat`). `migrations/runner.py` dan `dbx\coffee - REMBRANDT.db` **100% tidak disentuh**.

---

### 3.8. Rencana Uji Terisolasi (`tests/test_t12_sapu_bersih.py`)

Seluruh uji menggunakan DB sementara `tmp_path` yang dibangun dari `_create_database` + `_seed_data` (`migrations/runner.py`), data sintetik netral, dan model/endpoint resmi:

1. **Uji `F-07` (`test_f07_project_billing_context_branch_isolation_and_coa_key`):**
   - Siapkan `cost_centers` (dengan `anchor_1` akun pendapatan valid), `customers`, `payment_in_header` DP `POSTED` pada `branch_id=10001` dan DP `POSTED` milik customer sama pada `branch_id=10002`, serta `kwitansi` `TERMIN` `POSTED` pada `branch_id=10001` dan `branch_id=10002`.
   - Panggil `get_project_billing_context` pada node `10001` -> pastikan:
     - `res["project"]["resolved_revenue_coa"]` mengembalikan COA pendapatan valid (bukan `coa_revenue_kode`).
     - `res["payment_recap"]` dan `res["total_paid_bank_sen"]` hanya mencakup DP `branch_id=10001` (tidak bocor DP `10002`).
     - `res["billing_summary"]["total_posted_termin_count"]` & `total_invoiced_bruto_sen` hanya menghitung `kwitansi` `branch_id=10001`.
2. **Uji `F-27` (`test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count`):**
   - Siapkan proyek RAB `APPROVED` (`PRJ-T12`, pagu komponen `KOMP-1` = Rp 1.000.000), PO + `purchase_invoice` aktif (Rp 300.000 pada `KOMP-1`), dan pelunasan AP via `KAS_KECIL` (`create_payment_out`) yang menyisipkan baris auto-drain `petty_cash_lines`.
   - Tambahkan via `pertanggungjawaban`:
     - (a) 1 Draf `PERTANGGUNGJAWABAN` (`is_draft=True`, `PENDING`) pada `KOMP-1` sebesar Rp 150.000 -> **wajib TIDAK terhitung**.
     - (b) 1 `PERTANGGUNGJAWABAN` `POSTED` (`LUNAS`) lalu di-`VOID` (`cascade_void_petty_cash`) pada `KOMP-1` sebesar Rp 200.000 -> **wajib TIDAK terhitung**.
     - (c) 1 `PERTANGGUNGJAWABAN` `POSTED` (`LUNAS`, `is_void=0`) pada `KOMP-1` sebesar Rp 250.000.
   - Verifikasi `get_variance_report(c, "PRJ-T12")`:
     - `realisasi_invoice == 30000000` (sen) — tidak double-count dengan auto-drain `KAS_KECIL`.
     - `realisasi_petty_cash == 25000000` (sen) — draf & void tersaring bersih.
     - `realisasi_total == 55000000` (sen), `deviasi_pagu_vs_realisasi == -45000000`, `flag == 'OK'`; dan saat ditambah SPJ sah Rp 600.000 -> `realisasi_total == 115000000 > 100000000`, `flag == 'OVER'`.
3. **Uji `F-23` (`test_f23_import_karyawan_dan_tukang_ptkp_dan_profiles_sync`):**
   - Buat `.xlsx` sintetik di memori via `openpyxl`.
   - **Skenario Non-Pemotong (`status_pemotong_pph21='0'`):** Import karyawan dengan `status_ptkp` kosong -> sukses, `employees.status_ptkp IS NULL`, `personnel_tax_profiles.status_ptkp == '-'`, `branch_id == 10001`. Re-import dengan `status_ptkp = 'K/1'` -> ter-update ke `'K/1'` di `employees` & `personnel_tax_profiles`. Import dengan `status_ptkp = 'INVALID'` -> ditolak barisnya (`skipped += 1`, error berisi detail).
   - **Skenario Pemotong (`status_pemotong_pph21='1'`):** Import karyawan/tukang tanpa `status_ptkp` -> ditolak barisnya (`skipped += 1`, error non-kosong `"Status PTKP wajib diisi..."`); dengan `status_ptkp = 'TK/0'` -> sukses tersinkron di `employees`/`workers` dan `personnel_tax_profiles` (`branch_id == 10001`).
4. **Uji `F-21` (`test_f21_ensure_corporate_sources_idempotent`):**
   - Panggil `PayrollPaymentRepository.ensure_corporate_sources(c, 10001)` dua kali berturut-turut dengan `akun_kas` dan `bank_accounts` aktif -> tidak error dan jumlah baris `sumber_dana` tetap idempoten (`SD-KAS` + `SD-...`).
5. **Uji `F-62` (`test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif`):**
   - Sisipkan `('pajak_resto_aktif', '0')` ke `settings` pada DB test -> `audit_settings_hygiene(c)` mendeteksi `key == 'pajak_resto_aktif'`, `classification == 'DEAD_ORPHAN'`, `clear_mode == 'DELETE_ROW'`, `action == 'DELETE_DEAD_ORPHAN'`. Lalu `apply_settings_hygiene(c)` menghapus barisnya dan mencatat `audit_log`.
6. **Build Frontend (`F-09`):**
   - Pada Tahap C, verifikasi `npm run build` di `frontend-v2` keluar dengan **Exit Code `0`** tanpa error `prebuild`.

---

### 3.9. Temuan Sampingan Baru (`Discovery Ledger`: `F-66` s.d. `F-68`)

Sesuai aturan pelaporan verbatim (tidak diperbaiki diam-diam di luar mandat `K-15` kecuali diotorisasi eksplisit):

1. **`F-66` — `routes/contractor_billing_api.py:783-787, 982-993, 1082-1089, 1153-1156, 1337-1345` (`[Non-Frozen]`):**
   - `get_project_billing_context` belum men-SELECT / mengembalikan `tanggal_mulai` dan `tanggal_selesai` pada objek `project`, padahal [ContractorBillingPage.jsx:2560](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L2560) merendernya (`Periode Kontrak: ...`).
   - Selain itu, query agregasi plafon & `termin_ke` di `create_contractor_billing` (`L1082-1089, L1153-1156`) dan `update_contractor_billing` (`L1337-1345`) belum memfilter `branch_id = ?`.
2. **`F-67` — Portabilitas PostgreSQL di Luar `ensure_corporate_sources` (`payroll/repositories/payroll_payment_repo.py:174-180` & `core/settings_hygiene.py:113-118` & `core/po_match_service.py:350-356`):**
   - `PayrollPaymentRepository.list_payments` (`L174-180`) memilih kolom join `s.nama`, `s.jenis` (serta `w.nama`, `e.nama` di `_penerima_expr`) dengan `GROUP BY p.kode` saja — melanggar `GROUP BY` ketat PostgreSQL.
   - `core/settings_hygiene.py:115` (`_table_exists`) memakai `SELECT 1 FROM sqlite_master`, yang khusus SQLite.
   - `core/po_match_service.py:350-356` (`komitmen` pada `get_variance_report`) belum men-JOIN `purchase_orders` untuk menyaring PO berstatus `'VOID'`/`'DRAFT'`.
3. **`F-68` — `branch_id` Jatuh ke `0` pada `personnel_tax_profiles` di `EmployeeRepository` & `WorkerRepository` ([employee_repo.py:111-123, 214-227](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/employee_repo.py#L111-L123) & [worker_repo.py:137-150, 214-228](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/worker_repo.py#L137-L150) — `[FULL FROZEN FILE]`):**
   - `INSERT INTO personnel_tax_profiles` di kedua repositori frozen tersebut tidak menyertakan kolom `branch_id`, sehingga nilai `branch_id` jatuh ke DDL `DEFAULT 0` (`SYSTEM_ROOT`), terkonfirmasi langsung pada 3 baris terbaru di DB Production (`TKGRMB-RIA008`, `TKGRMB-SUH009`, `TKGRMB-DED010`).

---

**Audit Tahap A & B selesai. Menunggu tinjauan & keputusan `K-15` dari Pengguna sebelum menyentuh berkas kode mana pun.**
