# LAPORAN AUDIT TAHAP A & B — TIKET T-03
**Tanggal:** 2026-11-19  
**Mode:** Read-Only Audit & Verbatim Planning (`STOP TOTAL` setelah Tahap B; belum ada modifikasi kode aplikasi)  
**Dasar Bukti:** Kode sumber riil Backend & Frontend, DDL fisik `migrations/runner.py`. (Nihil kutipan dari dokumentasi, skrip uji, maupun seed/fixtures).

---

## PRE-TASK DECLARATION & SCHEMA EXTRACTION

- **Modules (M-xxx):** `PAY-01` (Upah Lapangan), `PAY-02` (Gaji Bulanan & Mingguan), `PAY-03` (Kasbon), `PAY-04` (Pembayaran Payroll)
- **Domain:** `PAY` (Payroll) & `FIN` (General Ledger / Period Lock)
- **Cross-Domain:** Ya (`journal_header`, `journal_lines`, `period_lock`, `payment_out_header`)
- **DB Tables Terdampak:** `payment_out_header`, `payroll_payment_lines`, `gaji_header`, `gaji_lines`, `upah_header`, `upah_lines`, `gaji_mingguan_header`, `gaji_mingguan_lines`, `kasbon`, `journal_header`, `journal_lines`, `period_lock`

### Ekstraksi DDL Fisik (`migrations/runner.py`)

```sql
-- migrations/runner.py:250-268
CREATE TABLE IF NOT EXISTS period_lock (
    periode       TEXT NOT NULL,
    branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    status        TEXT DEFAULT 'OPEN' CHECK (status IN ('OPEN','PENDING_APPROVAL','LOCKED')),
    locked_by     TEXT DEFAULT '',
    locked_at     TEXT DEFAULT '',
    approved_by   TEXT DEFAULT '',
    approved_at   TEXT DEFAULT '',
    unlocked_by   TEXT DEFAULT '',
    unlocked_at   TEXT DEFAULT '',
    unlock_reason TEXT DEFAULT '',
    notes         TEXT DEFAULT '',
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by    TEXT DEFAULT 'system',
    updated_at    TEXT DEFAULT NULL,
    updated_by    TEXT DEFAULT NULL,
    link_02       TEXT DEFAULT NULL,
    PRIMARY KEY (periode, branch_id)
);

-- migrations/runner.py:544-605 (ringkas kolom relevan)
CREATE TABLE IF NOT EXISTS journal_header (
    kode        TEXT PRIMARY KEY NOT NULL,
    tanggal     TEXT NOT NULL,
    modul       TEXT NOT NULL,
    keterangan  TEXT DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by  TEXT DEFAULT 'system',
    is_void     INTEGER DEFAULT 0,
    void_at     TEXT DEFAULT '',
    void_by     TEXT DEFAULT '',
    void_reason TEXT DEFAULT '',
    branch_id   INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    source_type TEXT DEFAULT '',
    source_kode TEXT DEFAULT '',
    reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode)
);

CREATE TABLE IF NOT EXISTS journal_lines (
    header_kode   TEXT NOT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
    id            INTEGER NOT NULL,
    coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    debit         INTEGER NOT NULL DEFAULT 0,
    kredit        INTEGER NOT NULL DEFAULT 0,
    keterangan    TEXT DEFAULT '',
    employee_kode TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE RESTRICT,
    worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE RESTRICT,
    branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    PRIMARY KEY (header_kode, id)
);

-- migrations/runner.py:1689-1774
CREATE TABLE IF NOT EXISTS payment_out_header (
    kode                TEXT PRIMARY KEY NOT NULL,
    tanggal             TEXT NOT NULL,
    vendor_kode         TEXT DEFAULT NULL REFERENCES vendors(kode),
    employee_kode       TEXT DEFAULT NULL REFERENCES employees(kode),
    worker_kode         TEXT DEFAULT NULL REFERENCES workers(kode),
    payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
    bank_account_kode   TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
    mata_uang_kode      TEXT DEFAULT 'IDR',
    kurs                TEXT NOT NULL DEFAULT '1.00',
    nominal_total       INTEGER NOT NULL DEFAULT 0,
    keterangan          TEXT DEFAULT '',
    no_ref_eksternal    TEXT DEFAULT '',
    journal_kode        TEXT DEFAULT NULL REFERENCES journal_header(kode),
    status              TEXT DEFAULT 'DRAFT',
    sumber_dana_kode    TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
    status_pencairan    TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
                        CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
    created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by          TEXT DEFAULT 'system',
    branch_id           INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)
);

CREATE TABLE IF NOT EXISTS payroll_payment_lines (
    header_kode               TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
    id                        INTEGER NOT NULL,
    gaji_header_kode          TEXT DEFAULT NULL,
    upah_header_kode          TEXT DEFAULT NULL,
    gaji_mingguan_header_kode TEXT DEFAULT NULL,
    line_id                   INTEGER NOT NULL,
    nominal                   INTEGER NOT NULL CHECK(nominal > 0),
    keterangan                TEXT DEFAULT '',
    branch_id                 INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    created_at                TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by                TEXT DEFAULT 'system',
    updated_at                TEXT DEFAULT NULL,
    updated_by                TEXT DEFAULT NULL,
    PRIMARY KEY (header_kode, id),
    CHECK ((gaji_header_kode IS NOT NULL) + (upah_header_kode IS NOT NULL) + (gaji_mingguan_header_kode IS NOT NULL) = 1),
    FOREIGN KEY (gaji_header_kode, line_id) REFERENCES gaji_lines(header_kode, id) ON DELETE RESTRICT,
    FOREIGN KEY (upah_header_kode, line_id) REFERENCES upah_lines(header_kode, id) ON DELETE RESTRICT,
    FOREIGN KEY (gaji_mingguan_header_kode, line_id) REFERENCES gaji_mingguan_lines(header_kode, id) ON DELETE RESTRICT
);
```

*(Tabel akrual `upah_header`/`upah_lines` di `migrations/runner.py:1019-1080`, `gaji_header`/`gaji_lines` di `L1093-1154`, dan `gaji_mingguan_header`/`gaji_mingguan_lines` di `L1156-1200` seluruhnya menyimpan kolom moneter sebagai `INTEGER` dalam satuan sen dan `tanggal` sebagai `TEXT` ISO `YYYY-MM-DD`.)*

---

## TAHAP A — BUKTI VERBATIM KODE AKTUAL

### 1. Target 1 — Pembayaran Payroll Lintas Bulan (`payroll_payment_service.py`, `payroll_payment_router.py`, `PayrollPaymentsPage.jsx`)

1. **`payroll/services/payroll_payment_service.py:81-85, 362-380, 425-458, 497-512`**
   - `_cutover` (`L81-85`): membaca `payroll_payment_cutover_tanggal` dari `settings`, gagal `409` bila kosong.
   - `create_draft` (`L362-378`):
     ```python
     362:         cutover = _cutover(c)
     363:         check_period_lock(c, body.tanggal)
     364:         payment_period = str(body.tanggal)[:7]
     365:         for line in body.lines:
     366:             target_key, target_kode = _target(line)
     367:             target = _line_nominal(c, target_key, target_kode, line.line_id)
     368:             if target['branch_id'] != branch_id or target['status'] != 'Posted' or target['tanggal'] < cutover:
     369:                 raise HTTPException(400, "Target payroll harus Posted, satu cabang, dan berada sesudah cutover.")
     370:             target_period = str(target['tanggal'])[:7]
     371:             if target_period != payment_period:
     372:                 raise HTTPException(
     373:                     400,
     374:                     f"Pelanggaran Pisah Batas (Cut-Off): Item payroll {target_kode} (periode {target_period}) "
     375:                     f"tidak boleh dibayarkan pada tanggal {body.tanggal} ({payment_period}). "
     376:                     f"Pembayaran lintas bulan kalender dilarang digabung dalam satu dokumen kas/bank."
     377:                 )
     ```
   - `post` (`L425, 438-453`):
     ```python
     425:         check_period_lock(c, payment['tanggal'])
     ...
     438:         payment_period = str(payment['tanggal'])[:7]
     439:         for allocation in lines:
     440:             target_key = next(key for key in _TARGETS if allocation.get(key))
     441:             source_kode = allocation[target_key]
     442:             c.lock_transaction_key(f"payroll-payment:{branch_id}:{target_key}:{source_kode}:{allocation['line_id']}")
     443:             target = _line_nominal(c, target_key, source_kode, allocation['line_id'])
     444:             if target['branch_id'] != branch_id or target['status'] != 'Posted' or target['tanggal'] < cutover:
     445:                 raise HTTPException(400, "Target payroll harus Posted, satu cabang, dan berada sesudah cutover.")
     446:             target_period = str(target['tanggal'])[:7]
     447:             if target_period != payment_period:
     448:                 raise HTTPException(
     449:                     400,
     450:                     f"Pelanggaran Pisah Batas (Cut-Off): Item payroll {source_kode} (periode {target_period}) "
     451:                     f"tidak boleh dibayarkan pada tanggal {payment['tanggal']} ({payment_period}). "
     452:                     f"Pembayaran lintas bulan kalender dilarang digabung dalam satu dokumen kas/bank."
     453:                 )
     ```
   - `void` (`L497-512`) & `payroll/routes/payroll_payment_router.py:126-164`:
     ```python
     497:         if payment['status'] != 'DRAFT':
     498:             check_period_lock(c, str(payment['tanggal'])[:10])
     ...
     505:         if payment['status'] == 'POSTED':
     506:             void_journal(c, payment['journal_kode'], 'Void pembayaran payroll', user_id)
     507:         c.execute("UPDATE payment_out_header SET status='VOID' WHERE kode=?", (kode,))
     ...
     510:         _sync_source_payment_status(c, kode, None, user_id)
     ```
     Di `payroll/routes/payroll_payment_router.py:126-164`, tidak ada validasi periode atau cut-off tambahan; seluruh validasi berada di `PayrollPaymentService`.

2. **`frontend-v2/src/pages/PayrollPaymentsPage.jsx:189-202, 257-288, 346-364, 422-439, 658-674`**
   - `L189-195`:
     ```jsx
     189:   const selectedPeriod = useMemo(() => selected[0]?.tanggal ? selected[0].tanggal.slice(0, 7) : null, [selected]);
     190:   const minDate        = useMemo(() => selected.reduce((max, s) => (s.tanggal && s.tanggal > max ? s.tanggal : max), ''), [selected]);
     191:   const periodMismatch = Boolean(selectedPeriod && form.tanggal && form.tanggal.slice(0, 7) !== selectedPeriod);
     192:   const dateInvalid    = Boolean((minDate && form.tanggal && form.tanggal < minDate) || periodMismatch);
     193:   const nominalInvalid = selected.some((item) => { const n = getNominal(item); return n <= 0 || n > Number(item.sisa || 0); });
     194:   const formInvalid    = !selected.length || !form.sumber_dana_kode || !form.payment_method_kode || !form.tanggal || dateInvalid || nominalInvalid;
     ```
   - `L257-278`: `toggle` dan `toggleDocument` menolak pemilihan item/dokumen jika `itemPeriod !== selectedPeriod` / `docPeriod !== selectedPeriod`.
   - `L281-288` (`newDraft`):
     ```jsx
     284:     const t = today();
     285:     const defaultDate = minDate ? (t.slice(0, 7) === selectedPeriod ? t : minDate) : t;
     ```
   - `L350-361` & `L425-436`: Tombol pemilihan baris & dokumen di-disable bertuliskan `"Beda Bulan"` apabila `rowPeriod !== selectedPeriod` / `docPeriod !== selectedPeriod`.
   - `L661-672`: `<input type="date" min={minDate || undefined} ... />` sudah membatasi `minDate`, namun blok `periodMismatch` menampilkan error merah dan menonaktifkan tombol submit.
   - Daftar `payables` di UI (`L205-238`) tidak memfilter periode/tanggal; seluruh hutang `Posted` >= `cutover` ditampilkan dari `GET /api/payroll/payables` (`payroll_payment_service.py:172-204`).

---

### 2. Target 2 — Proteksi Saldo Kasbon (`gaji_service.py`, `upah_service.py`, `gaji_mingguan_service.py`, `kasbon_service.py`, UI)

1. **`payroll/services/gaji_service.py:430-474, 567-568`**
   ```python
   430:     p_ksb = components["p_ksb"]
   431:     kasbon_warning = None
   432:     saldo_as_of = 0
   433:     if p_ksb > 0:
   434:         from core.settings import get_current_branch_id
   435:         from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
   436:         branch_id = get_current_branch_id(c)
   437:         akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")
   438:         saldo_as_of = _get_kasbon_fungible_balance_sen(
   439:             c,
   440:             coa_kode=akun_kasbon,
   441:             employee_kode=source_line.employee_kode,
   442:             worker_kode=None,
   443:             branch_id=branch_id,
   444:             as_of_date=body.tanggal,
   445:             exclude_source_kode=exclude_header,
   446:         )
   447:         if p_ksb > saldo_as_of:
   448:             kasbon_warning = (
   449:                 f"Informasi: Potongan kasbon (Rp {from_sen(p_ksb):,}) melebihi catatan saldo sistem "
   450:                 f"(tercatat: Rp {from_sen(saldo_as_of):,}). Tetap diproses sesuai instruksi operasional."
   451:             )
   ...
   471:     output["take_home_pay"] = from_sen(result["cash_out_sen"])
   472:     output["saldo_kasbon"] = from_sen(saldo_as_of)
   473:     output["kasbon_warning"] = kasbon_warning
   ```
   Di `_append_journal_lines` (`L567-568`), nilai penuh `comps["p_ksb"]` langsung dikreditkan ke `accounts["kasbon"]` tanpa pencegahan maupun pemangkasan.

2. **`payroll/services/upah_service.py:372-422, 545-546`**
   ```python
   372:     p_ksb_sen = components["p_ksb_sen"]
   373:     is_kasbon_exceeded = False
   374:     kasbon_warning = None
   375:     saldo_as_of = 0
   376:     if p_ksb_sen > 0:
   377:         from core.settings import get_current_branch_id
   378:         from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
   379:         branch_id = get_current_branch_id(c)
   380:         akun_kasbon = get_akun_kasbon_by_tipe(c, "TUKANG")
   381:         saldo_as_of = _get_kasbon_fungible_balance_sen(
   382:             c,
   383:             coa_kode=akun_kasbon,
   384:             employee_kode=None,
   385:             worker_kode=worker["worker_kode"],
   386:             branch_id=branch_id,
   387:             as_of_date=body.tanggal,
   388:             exclude_source_kode=exclude_header,
   389:         )
   390:         if p_ksb_sen > saldo_as_of:
   391:             is_kasbon_exceeded = True
   392:             kasbon_warning = (
   393:                 f"Potongan kasbon (Rp {from_sen(p_ksb_sen):,}) melebihi saldo kasbon tercatat "
   394:                 f"per {body.tanggal} (tersedia: Rp {from_sen(saldo_as_of):,})."
   395:             )
   ...
   417:             "take_home_pay": from_sen(result["cash_out_sen"]),
   418:             "pph21_refund": from_sen(tax["pph21_refund_employee"]),
   419:             "saldo_kasbon_as_of": from_sen(saldo_as_of),
   420:             "is_kasbon_exceeded": is_kasbon_exceeded,
   421:             "kasbon_warning": kasbon_warning,
   ```
   Di `_append_journal_lines` (`L545-546`), `comps["p_ksb_sen"]` langsung dikreditkan penuh ke `accounts["kasbon"]`.

3. **`payroll/services/gaji_mingguan_service.py:85-109` & `payroll/core/payroll_calculator.py:18`**
   ```python
   # gaji_mingguan_service.py:85-109
   85:     netto = bruto - components["p_ksb"] - components["p_lain"]
   86:     if netto < 0:
   87:         raise HTTPException(
   88:             400,
   89:             f"Total potongan melebihi pendapatan pegawai {line.employee_kode}",
   90:         )
   91: 
   92:     if components["p_ksb"] > 0:
   ...
   105:         # [OVERRIDE FROZEN FUNCTION: _calculate_line — TASK 9 PSAK Fungible Pool Auto-Cap]
   106:         if components["p_ksb"] > saldo_as_of:
   107:             components["p_ksb"] = max(0, saldo_as_of)
   108:             netto = bruto - components["p_ksb"] - components["p_lain"]
   ```
   Pembanding aktual: `gaji_mingguan_service.py` melakukan *silent auto-cap* ke `max(0, saldo_as_of)` dan menyimpannya ke DB melalui `GajiMingguanRepository.create_line` (`gaji_mingguan_repo.py:38`). Sebaliknya, `payroll/core/payroll_calculator.py:18` mencatat: `# [REFACTOR] Silent cap removed to enable Loud Failure in upstream services`.

4. **`payroll/services/kasbon_service.py:34-76`**
   ```python
   34: def _get_kasbon_fungible_balance_sen(
   35:     c, coa_kode: str,
   36:     employee_kode: str | None,
   37:     worker_kode: str | None,
   38:     branch_id: int,
   39:     as_of_date: str | None = None,
   40:     exclude_source_kode: str | None = None,
   41: ) -> int:
   42:     if employee_kode:
   43:         person_cond = "jl.employee_kode=?"
   44:         param = employee_kode
   45:     else:
   46:         person_cond = "jl.worker_kode=?"
   47:         param = worker_kode
   48: 
   49:     date_cond = " AND jh.tanggal <= ?" if as_of_date else ""
   50:     exclude_cond = " AND jh.source_kode != ?" if exclude_source_kode else ""
   51: 
   52:     query = f"""
   53:         SELECT COALESCE(SUM(jl.debit), 0) - COALESCE(SUM(jl.kredit), 0) AS saldo_sen
   54:         FROM journal_lines jl
   55:         JOIN journal_header jh ON jh.kode = jl.header_kode
   56:         WHERE jl.coa_kode = ?
   57:           AND {person_cond}
   58:           AND jl.branch_id = ?
   59:           AND jh.branch_id = ?
   60:           AND jh.is_void = 0
   61:           AND COALESCE(jh.void_at,'') = ''
   62:           AND COALESCE(jh.reversal_of_kode,'') = ''
   63:           {date_cond}
   64:           {exclude_cond}
   65:     """
   ```
   - Akuntansi: `SUM(jl.debit) - SUM(jl.kredit)` per `coa_kode` & personel (`employee_kode`/`worker_kode`) & `branch_id`, mengecualikan jurnal void/reversal (`is_void = 0`, `void_at = ''`, `reversal_of_kode = ''`), dengan filter `jh.tanggal <= as_of_date`.
   - Portabilitas SQL: memakai `COALESCE`, perbandingan string tanggal ISO `YYYY-MM-DD`, dan placeholder `?` yang diterjemahkan ke `%s` oleh `_PostgreSQLAdapter._translate` (`core/db_adapter.py:322`).

5. **Frontend `GajiKantorPage.jsx` & `UpahLapanganPage.jsx` (& `FieldUpahPage.jsx`)**
   - `GajiKantorPage.jsx:1134-1165, 1414-1418, 1744-1748`: Input `pot_kasbon` disertai tombol `📋` (`KasbonMutasiModal` dengan `tanggalSlip={form.tanggal}`), tetapi tidak menampilkan `saldo_kasbon` di baris tabel, tidak memicu `/gaji/calculate` otomatis (`L313`), dan `kasbon_warning` hanya tampil di modal Slip jika user menekan `"Hitung Ulang"` (`L336`).
   - `UpahLapanganPage.jsx:1245-1257, 1395-1433, 1470-1475`: Memicu `calculateUpah` saat blur (`onBlur={triggerCalc}`) dan pra-simpan (`L615`), menampilkan ikon `!` + banner kuning saat `is_kasbon_exceeded`, namun secara eksplisit mengizinkan simpan (`L1253, L1474`).
   - `FieldUpahPage.jsx:1148-1174` + `routes/field_api.py:399, 410`: Mandor lapangan menyimpan/memperbarui Draft `upah_header` via `UpahService` tanpa tampilan saldo kasbon kantor (`L1148`).

---

## TAHAP B — LAPORAN TEMUAN & USULAN PERBAIKAN

### Bagian 1: Temuan Sampingan, Status Frozen File, & Pelanggaran PSAK/ERP

#### A. Status Frozen File (OS Read-Only vs Komentar Kontrak Kode)
Pemeriksaan `Get-Item ... | Select-Object IsReadOnly` menunjukkan **seluruh berkas target berstatus OS `IsReadOnly = False`**. Namun, secara kontraktual dalam kode sumber terdapat penanda `[FULL FROZEN FILE]` pada beberapa berkas berikut (sehingga pengeditannya di Tahap C wajib memakai prosedur `OVERRIDE FROZEN FUNCTION` sesuai persetujuan User):

| Berkas | Penanda Frozen di Kode | OS `IsReadOnly` | Target Tiket |
|---|---|---|---|
| `payroll/services/payroll_payment_service.py` | Tidak ada | `False` | Target 1 |
| `frontend-v2/src/pages/PayrollPaymentsPage.jsx` | Tidak ada | `False` | Target 1 |
| `payroll/services/kasbon_service.py` | Tidak ada | `False` | Target 2 |
| `payroll/services/gaji_service.py` | `# [FULL FROZEN FILE]` (`L1`) | `False` | Target 2 |
| `payroll/services/upah_service.py` | `# [FULL FROZEN FILE]` (`L6`) | `False` | Target 2 |
| `payroll/services/gaji_mingguan_service.py` | `# [FULL FROZEN FILE]` (`L1`) | `False` | Target 2 (Pembanding / Opsi) |
| `frontend-v2/src/pages/GajiKantorPage.jsx` | `/* [FULL FROZEN FILE] */` (`L4`) | `False` | Target 2 (UI) |
| `frontend-v2/src/pages/UpahLapanganPage.jsx` | `// [FULL FROZEN FILE]` (`L12`) | `False` | Target 2 (UI) |

#### B. Pelanggaran PSAK / ERP yang Terverifikasi
1. **Target 1 (`Cut-Off Hostage` — Pelanggaran PSAK 1 & PSAK 24):** `payroll_payment_service.py:371, 447` dan `PayrollPaymentsPage.jsx:191, 259, 269, 351, 426` memaksa `periode(tanggal_bayar) == periode(tanggal_akrual)`. Dalam praktik akuntansi akrual, pengakuan hutang gaji/upah dicatat pada akhir bulan `M`, sedangkan pelunasan kas/bank dibayarkan pada awal bulan `M+1`. Pemblokiran lintas bulan melumpuhkan pelunasan payroll akhir bulan di awal bulan berikutnya.
2. **Target 2 (Saldo Aset Piutang Kasbon Minus — Pelanggaran Integritas Subledger & Aset):** `gaji_service.py:447-451, 567-568` dan `upah_service.py:390-395, 545-546` membiarkan pemotongan kasbon melebihi saldo debet aktual karyawan/tukang. Akibatnya akun aset Piutang Kasbon pada subledger personel memiliki posisi kredit melebihi debet (saldo aset negatif).

#### C. Temuan Sampingan Baru (Dicatat ke `00_LOG_TEMUAN_DAN_KEPUTUSAN.md`)
- **`F-17` (`payroll_payment_service.py:362-380, 443-458` & `PayrollPaymentsPage.jsx:285`):** Sebelumnya backend tidak mengecek `tanggal_bayar >= tanggal_akrual` untuk pembayaran dalam bulan yang sama (hanya di frontend). Selain itu `PayrollPaymentsPage.jsx:285` memundurkan `defaultDate` ke `minDate` (bulan `M`) bila `today()` sudah berada di `M+1`, dan `formInvalid` tidak mengecek `isPeriodLocked(form.tanggal)`.
- **`F-18` (`gaji_service.py:432-451, 472` & `upah_service.py:375-395, 419`):** Saldo kasbon hanya dikueri saat `pot_kasbon > 0`, sehingga pada kalkulasi awal (`pot_kasbon = 0`) UI menerima `saldo_kasbon = 0`. Selain itu `post_gaji`/`put_gaji`/`post_upah`/`put_upah` belum memanggil `c.lock_transaction_key("kasbon-balance:...")` dan belum menjumlahkan `pot_kasbon` per personel jika satu personel muncul lebih dari 1 baris dalam satu dokumen.
- **`F-19` (`gaji_mingguan_service.py:85-108` & `gaji_mingguan_repo.py:38`):** `gaji_mingguan_service.py` masih memakai *silent auto-cap* bertentangan dengan komentar di `payroll/core/payroll_calculator.py:18`, dan mengecek `netto < 0` sebelum auto-cap.
- **`F-20` (`UpahLapanganPage.jsx:189, 1245-1257, 1474`, `GajiKantorPage.jsx:313, 1134-1165`, `FieldUpahPage.jsx:1148`):** (a) UI `UpahLapanganPage` secara eksplisit membenarkan pemotongan kasbon melebihi saldo; (b) `UpahLapanganPage.jsx:189` mencari kasbon tukang memakai `k.employee_kode === wKode`, padahal `report_repo.py:190-191` mengembalikan `worker_kode` untuk `TUKANG` (`employee_kode = NULL`); (c) `GajiKantorPage` tidak menampilkan `saldo_kasbon`/`kasbon_warning` di tabel utama; (d) `FieldUpahPage` mengirim `pot_kasbon` pada dokumen `Draft` tanpa info saldo kasbon kantor.
- **`F-21` (`kasbon_service.py:42-50` & `payroll_payment_repo.py:104, 114`):** (a) `_get_kasbon_fungible_balance_sen` sebaiknya memakai `COALESCE(jh.source_kode, '') != ?` dan guard `if not employee_kode and not worker_kode: return 0`; (b) `payroll_payment_repo.py:104, 114` memakai sintaks non-portabel `INSERT OR IGNORE` (di luar lingkup edit T-03).

*(False Alarm Check: `payroll_payment_service.py:164` menggunakan `CURRENT_TIMESTAMP` yang valid secara ANSI-SQL di SQLite maupun PostgreSQL; `_get_kasbon_fungible_balance_sen` tidak memiliki kesalahan arah Debet-Kredit maupun kebocoran jurnal void/reversal.)*

---

### Bagian 2: Perbandingan `[KODE SAAT INI]` vs `[USULAN KODE PERBAIKAN]`

#### A. Target 1 — `payroll/services/payroll_payment_service.py`

**Tambahan helper di tingkat modul (setelah `_cutover`, `L85`) untuk menghindari duplikasi antara `create_draft` dan `post`:**
```python
from datetime import date  # tambahkan di blok import atas (L8)

def _parse_iso_date(value: str, label: str = "Tanggal") -> date:
    raw = str(value or "").strip()[:10]
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise HTTPException(400, f"{label} tidak valid ({value!r}); wajib format YYYY-MM-DD.")
```

**1) `create_draft` (`L362-378`):**

`[KODE SAAT INI]`
```python
        cutover = _cutover(c)
        check_period_lock(c, body.tanggal)
        payment_period = str(body.tanggal)[:7]
        for line in body.lines:
            target_key, target_kode = _target(line)
            target = _line_nominal(c, target_key, target_kode, line.line_id)
            if target['branch_id'] != branch_id or target['status'] != 'Posted' or target['tanggal'] < cutover:
                raise HTTPException(400, "Target payroll harus Posted, satu cabang, dan berada sesudah cutover.")
            target_period = str(target['tanggal'])[:7]
            if target_period != payment_period:
                raise HTTPException(
                    400,
                    f"Pelanggaran Pisah Batas (Cut-Off): Item payroll {target_kode} (periode {target_period}) "
                    f"tidak boleh dibayarkan pada tanggal {body.tanggal} ({payment_period}). "
                    f"Pembayaran lintas bulan kalender dilarang digabung dalam satu dokumen kas/bank."
                )
```

`[USULAN KODE PERBAIKAN]`
```python
        cutover = _cutover(c)
        check_period_lock(c, body.tanggal)
        payment_date = _parse_iso_date(body.tanggal, "Tanggal pembayaran")
        cutover_date = _parse_iso_date(cutover, "Tanggal cutover payroll")
        for line in body.lines:
            target_key, target_kode = _target(line)
            target = _line_nominal(c, target_key, target_kode, line.line_id)
            accrual_date = _parse_iso_date(target['tanggal'], f"Tanggal dokumen {target_kode}")
            if target['branch_id'] != branch_id or target['status'] != 'Posted' or accrual_date < cutover_date:
                raise HTTPException(400, "Target payroll harus Posted, satu cabang, dan berada sesudah cutover.")
            if payment_date < accrual_date:
                raise HTTPException(
                    400,
                    f"Tanggal pembayaran ({payment_date.isoformat()}) tidak boleh lebih awal dari "
                    f"tanggal akrual dokumen payroll {target_kode} ({accrual_date.isoformat()})."
                )
```

**2) `post` (`L438-454`):**

`[KODE SAAT INI]`
```python
        payment_period = str(payment['tanggal'])[:7]
        for allocation in lines:
            target_key = next(key for key in _TARGETS if allocation.get(key))
            source_kode = allocation[target_key]
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{target_key}:{source_kode}:{allocation['line_id']}")
            target = _line_nominal(c, target_key, source_kode, allocation['line_id'])
            if target['branch_id'] != branch_id or target['status'] != 'Posted' or target['tanggal'] < cutover:
                raise HTTPException(400, "Target payroll harus Posted, satu cabang, dan berada sesudah cutover.")
            target_period = str(target['tanggal'])[:7]
            if target_period != payment_period:
                raise HTTPException(
                    400,
                    f"Pelanggaran Pisah Batas (Cut-Off): Item payroll {source_kode} (periode {target_period}) "
                    f"tidak boleh dibayarkan pada tanggal {payment['tanggal']} ({payment_period}). "
                    f"Pembayaran lintas bulan kalender dilarang digabung dalam satu dokumen kas/bank."
                )
```

`[USULAN KODE PERBAIKAN]`
```python
        payment_date = _parse_iso_date(payment['tanggal'], "Tanggal pembayaran")
        cutover_date = _parse_iso_date(cutover, "Tanggal cutover payroll")
        for allocation in lines:
            target_key = next(key for key in _TARGETS if allocation.get(key))
            source_kode = allocation[target_key]
            c.lock_transaction_key(f"payroll-payment:{branch_id}:{target_key}:{source_kode}:{allocation['line_id']}")
            target = _line_nominal(c, target_key, source_kode, allocation['line_id'])
            accrual_date = _parse_iso_date(target['tanggal'], f"Tanggal dokumen {source_kode}")
            if target['branch_id'] != branch_id or target['status'] != 'Posted' or accrual_date < cutover_date:
                raise HTTPException(400, "Target payroll harus Posted, satu cabang, dan berada sesudah cutover.")
            if payment_date < accrual_date:
                raise HTTPException(
                    400,
                    f"Tanggal pembayaran ({payment_date.isoformat()}) tidak boleh lebih awal dari "
                    f"tanggal akrual dokumen payroll {source_kode} ({accrual_date.isoformat()})."
                )
```

---

#### B. Target 1 — `frontend-v2/src/pages/PayrollPaymentsPage.jsx`

`[KODE SAAT INI]` (`L83-100, L189-195, L257-288, L346-364, L422-439, L658-674`)
- Memaksa `selectedPeriod` tunggal, memblokir pilihan berbeda bulan (`"Beda Bulan"`), memicu `periodMismatch`, dan pada `newDraft` (`L285`) menetapkan `defaultDate = minDate ? (t.slice(0, 7) === selectedPeriod ? t : minDate) : t;`.

`[USULAN KODE PERBAIKAN]`
1. **State turunan (`L189-195`):** Hapus `selectedPeriod` dan `periodMismatch`; gunakan `minDate` (tanggal akrual terbesar dari item terpilih) + `isPeriodLocked(form.tanggal)`:
   ```jsx
   const minDate         = useMemo(() => selected.reduce((max, s) => (s.tanggal && s.tanggal > max ? s.tanggal : max), ''), [selected]);
   const paymentLocked   = Boolean(form.tanggal && isPeriodLocked(form.tanggal));
   const dateInvalid     = Boolean((minDate && form.tanggal && form.tanggal < minDate) || paymentLocked);
   const nominalInvalid  = selected.some((item) => { const n = getNominal(item); return n <= 0 || n > Number(item.sisa || 0); });
   const formInvalid     = !selected.length || !form.sumber_dana_kode || !form.payment_method_kode || !form.tanggal || dateInvalid || nominalInvalid;
   ```
2. **`SelectionBar` (`L83-100` & `L507-512`):** Ganti badge `Bulan: {selectedPeriod}` dengan `Tgl Akrual Maks: {minDate}` bila `minDate` ada.
3. **`toggle`, `toggleDocument`, `selectLineCol`, `dokumenCols` (`L257-278, L348-363, L423-438`):** Hapus cek `itemPeriod !== selectedPeriod` / `docPeriod !== selectedPeriod` sehingga hutang payroll lintas bulan (misal akrual Okt & Nov) dapat dipilih untuk dibayar dalam satu dokumen pembayaran pada tanggal `>= max(tanggal_akrual)`.
4. **`newDraft` (`L284-286`):**
   ```jsx
   const t = today();
   const defaultDate = minDate && t < minDate ? minDate : t;
   ```
5. **Input tanggal Modal (`L661-673`):** Hapus blok `periodMismatch`, tambahkan pesan bila `paymentLocked`:
   ```jsx
   {minDate && form.tanggal && form.tanggal < minDate && (
     <span className="text-red-600 block mt-0.5">Tanggal tidak boleh sebelum {minDate} (tanggal dokumen payroll).</span>
   )}
   {paymentLocked && (
     <span className="text-red-600 block mt-0.5">
       Periode {form.tanggal.slice(0, 7)} sudah ditutup. Pilih tanggal pembayaran pada periode yang masih terbuka.
     </span>
   )}
   ```

---

#### C. Target 2 — `payroll/services/kasbon_service.py` (`_get_kasbon_fungible_balance_sen`)

`[KODE SAAT INI]` (`L34-76`)
```python
    if employee_kode:
        person_cond = "jl.employee_kode=?"
        param = employee_kode
    else:
        person_cond = "jl.worker_kode=?"
        param = worker_kode

    date_cond = " AND jh.tanggal <= ?" if as_of_date else ""
    exclude_cond = " AND jh.source_kode != ?" if exclude_source_kode else ""
```

`[USULAN KODE PERBAIKAN]`
```python
    if not employee_kode and not worker_kode:
        return 0
    if employee_kode:
        person_cond = "jl.employee_kode=?"
        param = employee_kode
    else:
        person_cond = "jl.worker_kode=?"
        param = worker_kode

    date_cond = " AND jh.tanggal <= ?" if as_of_date else ""
    exclude_cond = " AND COALESCE(jh.source_kode, '') != ?" if exclude_source_kode else ""
```
*(Seluruh klausa `COALESCE`, `SUM`, perbandingan ISO `YYYY-MM-DD`, dan `?` tetap 100% portabel ke PostgreSQL melalui `_PostgreSQLAdapter._translate`.)*

---

#### D. Target 2 — `payroll/services/gaji_service.py` & `payroll/services/upah_service.py` (Usulan Opsi A — *Loud Failure `HTTP 400`*)

**1) `payroll/services/gaji_service.py` (`L430-452, L725-730, L807-812`):**

`[KODE SAAT INI]` (`L430-452`)
```python
    p_ksb = components["p_ksb"]
    kasbon_warning = None
    saldo_as_of = 0
    if p_ksb > 0:
        from core.settings import get_current_branch_id
        from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe
        branch_id = get_current_branch_id(c)
        akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")
        saldo_as_of = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=source_line.employee_kode,
            worker_kode=None,
            branch_id=branch_id,
            as_of_date=body.tanggal,
            exclude_source_kode=exclude_header,
        )
        if p_ksb > saldo_as_of:
            kasbon_warning = (
                f"Informasi: Potongan kasbon (Rp {from_sen(p_ksb):,}) melebihi catatan saldo sistem "
                f"(tercatat: Rp {from_sen(saldo_as_of):,}). Tetap diproses sesuai instruksi operasional."
            )
```

`[USULAN KODE PERBAIKAN — Opsi A]`
```python
    from core.settings import get_current_branch_id
    from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe

    p_ksb = components["p_ksb"]
    kasbon_warning = None
    is_kasbon_exceeded = False
    branch_id = get_current_branch_id(c)
    akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")
    saldo_as_of = _get_kasbon_fungible_balance_sen(
        c,
        coa_kode=akun_kasbon,
        employee_kode=source_line.employee_kode,
        worker_kode=None,
        branch_id=branch_id,
        as_of_date=body.tanggal,
        exclude_source_kode=exclude_header,
    )
    if p_ksb > 0 and p_ksb > saldo_as_of:
        is_kasbon_exceeded = True
        kasbon_warning = (
            f"Potongan kasbon (Rp {from_sen(p_ksb):,}) melebihi saldo piutang kasbon tercatat "
            f"per {body.tanggal} (tersedia: Rp {from_sen(max(0, saldo_as_of)):,})."
        )
```
Tambahkan `output["is_kasbon_exceeded"] = is_kasbon_exceeded`, serta helper `_validate_kasbon_pool_gaji(c, body, calculated, exclude_header="")` yang dipanggil di `post_gaji` dan `put_gaji` (saat `body.status == "Posted"` — atau Draft juga bila diputuskan User):
```python
def _validate_kasbon_pool_gaji(c, tanggal, calculated, exclude_header=""):
    from core.settings import get_current_branch_id
    from payroll.services.kasbon_service import _get_kasbon_fungible_balance_sen, get_akun_kasbon_by_tipe

    total_by_emp = {}
    name_by_emp = {}
    for item in calculated:
        emp_kode = item["employee"]["employee_kode"]
        p_ksb = int(item["components"]["p_ksb"] or 0)
        if p_ksb > 0:
            total_by_emp[emp_kode] = total_by_emp.get(emp_kode, 0) + p_ksb
            name_by_emp[emp_kode] = item["employee"]["nama"]
    if not total_by_emp:
        return
    branch_id = get_current_branch_id(c)
    akun_kasbon = get_akun_kasbon_by_tipe(c, "KARYAWAN")
    for emp_kode, req_sen in total_by_emp.items():
        c.lock_transaction_key(f"kasbon-balance:{branch_id}:EMPLOYEE:{emp_kode}:{akun_kasbon}")
        saldo_sen = _get_kasbon_fungible_balance_sen(
            c,
            coa_kode=akun_kasbon,
            employee_kode=emp_kode,
            worker_kode=None,
            branch_id=branch_id,
            as_of_date=tanggal,
            exclude_source_kode=exclude_header,
        )
        if req_sen > saldo_sen:
            raise HTTPException(
                400,
                f"Potongan kasbon pegawai {name_by_emp[emp_kode]} ({emp_kode}) sebesar "
                f"Rp {from_sen(req_sen):,} melebihi saldo piutang kasbon tercatat per {tanggal} "
                f"(tersedia: Rp {from_sen(max(0, saldo_sen)):,})."
            )
```

**2) `payroll/services/upah_service.py` (`L372-396, L670-674, L759-763`):**
Pola identik dengan `gaji_service.py`:
- Di `_calculate_line` (`L372-396`): selalu kueri `saldo_as_of` untuk `"TUKANG"` / `worker["worker_kode"]` (bukan hanya `if p_ksb_sen > 0:`), agar `/upah/calculate` selalu mengirim `saldo_kasbon_as_of` yang akurat.
- Di `post_upah` dan `put_upah`: panggil `_validate_kasbon_pool_upah(c, body.tanggal, calculated, exclude_header=...)` dengan `c.lock_transaction_key(f"kasbon-balance:{branch_id}:WORKER:{worker_kode}:{akun_kasbon}")` dan akumulasi per `worker_kode` sebelum `write_journal(...)` sehingga `HTTP 400` melempar gagal keras bila total potongan melebihi `saldo_as_of`.

**3) `frontend-v2/src/pages/UpahLapanganPage.jsx` (`L189, L619-625, L1245-1257, L1474`) & `GajiKantorPage.jsx`:**
- `UpahLapanganPage.jsx:189`: ubah `kasbonData.find(k => k.employee_kode === wKode)` menjadi `kasbonData.find(k => (k.worker_kode || k.employee_kode) === wKode)`.
- `UpahLapanganPage.jsx:619-625`: saat `finalStatus === 'Posted'`, blokir sebelum `createUpah`/`updateUpah` bila `(previewData?.lines || []).some(pl => pl.is_kasbon_exceeded)` dengan pesan toast spesifik (menyebut nama pekerja).
- `UpahLapanganPage.jsx:1253, 1474`: ubah teks informasi yang semula menyatakan *"Sistem tetap mencatat dan mengizinkan penyimpanan..."* menjadi peringatan tegas bahwa potongan melebihi saldo akan ditolak saat posting.
- `GajiKantorPage.jsx`: tampilkan `saldo_kasbon` / `kasbon_warning` setelah `handleRecalculate` di baris tabel (bila override `[FULL FROZEN FILE]` diotorisasi User).

*(Catatan: Bila User memilih **Opsi B / Auto-Cap** alih-alih Opsi A, logika di `gaji_service.py` & `upah_service.py` akan mengganti `raise HTTPException(400, ...)` dengan pemangkasan `p_ksb = min(p_ksb, max(0, saldo_as_of))` dan perhitungan ulang `take_home_pay` sebelum `create_line` dan `write_journal`.)*

---

### Bagian 3: Daftar Risiko & Hal yang Perlu Diputuskan User

#### 1. Bukti Empiris Perilaku `period_lock` untuk Pembayaran Payroll Lintas Bulan (`M -> M+1`)
Dari penelusuran kode aktual, dapat dibuktikan bahwa **pembayaran kas di bulan `M+1` (selama `M+1` terbuka) AMAN dan TIDAK TERBLOKIR oleh `period_lock` pada bulan akrual `M`**:
- `create_draft` (`payroll_payment_service.py:363`) memanggil `check_period_lock(c, body.tanggal)` -> mengecek **`body.tanggal` (tanggal bayar `M+1`)**, bukan `target['tanggal']` (tanggal akrual `M`).
- `post` (`payroll_payment_service.py:425`) memanggil `check_period_lock(c, payment['tanggal'])` -> mengecek **`payment['tanggal']` (`M+1`)**, bukan `target['tanggal']` (`M`).
- `write_journal` (`L465-466`) menerbitkan jurnal pelunasan pada `tanggal = payment['tanggal']` (`M+1`): Debet Hutang Gaji/Upah, Kredit Kas/Bank. Tidak ada mutasi GL di bulan `M`.
- `_sync_source_payment_status` (`L88-167`, dipanggil di `L472` dan `L510`) hanya memperbarui kolom status subledger (`payment_status` dan `journal_ref_payment_kode`) pada `gaji_header` / `upah_header` / `gaji_mingguan_header` tanpa memanggil `check_period_lock` pada bulan `M` dan tanpa memodifikasi angka akrual atau `journal_header` bulan `M`.
- `void` (`L498`) mengecek `check_period_lock(c, str(payment['tanggal'])[:10])` (serta `void_journal` di `core/journal_service.py:151-152` mengecek tanggal jurnal pembayaran `M+1` dan tanggal hari ini), bukan tanggal akrual bulan `M`.
- **Risiko terkait:** Bila `PayrollPaymentsPage.jsx:285` tidak diperbaiki bersamaan, membuka form pembayaran pada bulan `M+1` berpotensi memundurkan `defaultDate` ke `minDate` (di bulan `M` yang sudah terkunci), sehingga tombol simpan terkunci sampai operator mengubah tanggal secara manual.

#### 2. Perbandingan Objektif Kebijakan Potongan Kasbon: **Opsi A (`HTTP 400`)** vs **Opsi B (Silent Auto-Cap)**

| Aspek Evaluasi | Opsi A: Tolak Keras (`HTTP 400`) saat `pot_kasbon > saldo_as_of` *(Direkomendasikan)* | Opsi B: Silent Auto-Cap (`min(pot_kasbon, max(0, saldo_as_of))`) seperti `gaji_mingguan_service.py` |
|---|---|---|
| **Integritas PSAK & Aset Kasbon** | **Terjamin.** Aset Piutang Kasbon tidak pernah bersaldo negatif (`Kredit > Debet`). | **Terjamin** pada level GL/DB (kredit maksimal sebesar saldo berjalan). |
| **Transparansi & Ergonomi ERP Modern** | **Tinggi (No Silent Mutation).** Angka yang tampil di layar operator (`take_home_pay`, `pot_kasbon`) dijamin 100% identik dengan yang tersimpan di DB & Buku Besar. Jika kasbon lapangan belum diinput admin, operator dipaksa memperbaiki akar masalah (input kasbon dulu atau koreksi nominal) sebelum posting. | **Rendah (Silent Backend Mutation / Sunken Flaw #3).** Operator menginput potongan Rp 500.000, lalu sistem diam-diam menyimpannya sebagai Rp 200.000 (atau Rp 0) dan menaikkan `take_home_pay` pekerja menjadi lebih besar tanpa persetujuan sadar operator — rawan kelebihan bayar kas (*overpayment*) saat transfer gaji! |
| **Kesiapan Arsitektur Kode** | Selaras dengan komentar arsitektur `payroll/core/payroll_calculator.py:18`: *`Silent cap removed to enable Loud Failure in upstream services`*. | Menyebarluaskan pola *silent cap* yang sebelumnya justru sudah dicabut dari `payroll_calculator.py`. |

#### 3. Keputusan yang Harus Dikunci User Sebelum Tahap C

1. **Keputusan K-T03-1 (Kebijakan Over-Deduction Kasbon di `gaji_service.py` & `upah_service.py`):**
   - Apakah disetujui menggunakan **Opsi A (Tolak Keras `HTTP 400`)** alih-alih Opsi B (Auto-Cap)?
2. **Keputusan K-T03-2 (Cakupan Validasi Draft vs Posted, khususnya `FieldUpahPage.jsx`):**
   - Pada `routes/field_api.py:399, 410`, Mandor Lapangan mengirim dokumen `upah_header` berstatus **`Draft`** melalui `UpahService` tanpa melihat saldo kasbon kantor (`FieldUpahPage.jsx:1148`).
   - Apakah guard `HTTP 400` cukup diterapkan saat **`status == 'Posted'`** (sehingga Draft lapangan tetap bisa disimpan dengan warning agar diverifikasi & dibereskan Admin Kantor sebelum Posting), ATAU harus memblokir `Draft` juga? *(Rekomendasi: blokir keras saat `status == 'Posted'`, sedangkan pada `Draft` dan `/calculate` kembalikan `saldo_kasbon_as_of` + `is_kasbon_exceeded` + `kasbon_warning` tanpa mematikan alur absensi mandor lapangan.)*
3. **Keputusan K-T03-3 (Nasib `gaji_mingguan_service.py` yang saat ini Auto-Cap & `[FULL FROZEN FILE]`):**
   - Apakah `gaji_mingguan_service.py` dibiarkan tetap menggunakan Auto-Cap (di luar perubahan T-03) atau turut diselaraskan ke **Opsi A (`HTTP 400`)** demi keseragaman 3 modul payroll? *(Catatan: `gaji_mingguan_service.py` saat ini tidak memiliki endpoint `/calculate` untuk preview UI.)*
4. **Keputusan K-T03-4 (Otorisasi `OVERRIDE FROZEN FUNCTION` & Skop UI `GajiKantorPage.jsx`):**
   - Mengingat `gaji_service.py`, `upah_service.py`, `UpahLapanganPage.jsx`, dan `GajiKantorPage.jsx` memiliki penanda `[FULL FROZEN FILE]`, apakah User mengotorisasi *surgical override* pada fungsi-fungsi target di file tersebut, serta apakah perbaikan `F-20` (`GajiKantorPage.jsx` agar menampilkan `saldo_kasbon` & `kasbon_warning` di tabel + `UpahLapanganPage.jsx:189` `worker_kode`) ikut dieksekusi di Tahap C?
5. **Keputusan K-T03-5 (Batch Pembayaran Lintas Bulan di `PayrollPaymentsPage.jsx`):**
   - Apakah satu dokumen `payment_out_header` diizinkan menggabungkan beberapa slip payroll yang berasal dari bulan akrual berbeda (misal slip Okt + slip Nov dibayar sekaligus di tgl 5 Nov), selama `tanggal_bayar >= max(tanggal_akrual)`? *(Secara PSAK 1 & akuntansi kas/bank: sah dan sangat membantu efisiensi transfer.)*
