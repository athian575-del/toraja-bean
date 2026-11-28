# TIKET T-11 — LAPORAN AUDIT & USULAN DESAIN (TAHAP A & B — STRICT READ-ONLY)

**Tanggal:** 2026-11-19  
**Ruang Lingkup:** Klaster Kas, Bank & Rekonsiliasi — `F-02` (sisa hardcode `'11000%'`/`'11100%'` pada guard `KK`) + `F-03` (`KasMasukPage.jsx` forced PDF download) + `F-04` (sisa regex preset UI `adminCoa`/`taxCoa`/`interestCoa`) + `F-05` (mismatch properti Tab Laporan Rekonsiliasi) + `F-06` (bug Universal COA `_find_contra_coa` & hardcode `void_by="system"` pada `execute_unmatch`)  
**Mode:** **STRICT READ-ONLY** (0 perubahan pada kode sumber, test, konfigurasi, `00_LOG_TEMUAN_DAN_KEPUTUSAN.md`, maupun database mana pun)

---

## RINGKASAN KEPATUHAN ATURAN TAHAP A & B

| Aturan | Status Kepatuhan | Bukti |
|---|---|---|
| **Strict Read-Only** | **PATUH** | Hanya berkas `AUDIT/2611AUDIT/T11_TAHAP_AB_KAS_BANK_REKON.md` yang dibuat. Seluruh kode sumber, tes, konfigurasi, dan `00_LOG_TEMUAN_DAN_KEPUTUSAN.md` tidak disentuh. |
| **DB Production Read-Only & SHA256** | **PATUH** | Seluruh kueri ke `dbx\coffee - REMBRANDT.db` memakai URI `?mode=ro` + `PRAGMA query_only = ON`. SHA256 sebelum dan sesudah sesi identik: `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`. |
| **Zero Assumption & Verbatim Tunggal** | **PATUH** | Seluruh cuplikan DDL (`migrations/runner.py`), Backend, dan Frontend disalin verbatim dengan path dan nomor baris lengkap, `0` pemotongan `...`, tanpa `git diff`. |
| **Isolasi Ruang Lingkup** | **PATUH** | Tidak menyentuh atau merencanakan perubahan untuk antrean `T-12` (`F-07`, `F-09`, `F-21`, `F-23`, `F-27`, `F-62`) maupun setoran pajak komersial (`F-53`). |

---

## TAHAP A: INSPEKSI VERBATIM & FORENSIK DATA (READ-ONLY)

### A.1. Verifikasi Awal DB Production

Output mentah `Get-FileHash -Algorithm SHA256` sebelum memulai kueri:

```text
Algorithm : SHA256
Hash      : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

### A.2. DDL Eksisting (`migrations/runner.py`) — Verbatim

#### A.2.1. `coa_categories` & `coa` (`migrations/runner.py:405-449`)

```python
405:     CREATE TABLE IF NOT EXISTS coa_categories (
406:         id             INTEGER PRIMARY KEY AUTOINCREMENT,
407:         kode           TEXT UNIQUE NOT NULL,
408:         nama           TEXT NOT NULL,
409:         normal_balance TEXT NOT NULL CHECK (normal_balance IN ('D','K')),
410:         report_type    TEXT NOT NULL CHECK (report_type IN ('BS','PL')),
411:         urutan         INTEGER DEFAULT 0,
412:         is_active      INTEGER DEFAULT 1,
413:         created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
414:         created_by     TEXT DEFAULT 'system',
415:         updated_at     TEXT DEFAULT NULL,
416:         updated_by     TEXT DEFAULT NULL,
417:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
418:         anchor_1       TEXT DEFAULT NULL,
419:         anchor_2       TEXT DEFAULT NULL,
420:         link_01        TEXT DEFAULT NULL,
421:         link_02        TEXT DEFAULT NULL
422:     );
423: 
424:     CREATE TABLE IF NOT EXISTS coa (
425:         id          INTEGER PRIMARY KEY AUTOINCREMENT,
426:         kode        TEXT UNIQUE NOT NULL,
427:         nama        TEXT NOT NULL,
428:         category_id INTEGER NOT NULL REFERENCES coa_categories(id),
429:         parent_id   INTEGER DEFAULT NULL REFERENCES coa(id),
430:         is_leaf     INTEGER DEFAULT 1,
431:         is_contra   INTEGER NOT NULL DEFAULT 0,
432:         is_active   INTEGER DEFAULT 1,
433:         keterangan  TEXT    DEFAULT '',
434:         created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
435:         created_by  TEXT DEFAULT 'system',
436:         updated_at  TEXT DEFAULT NULL,
437:         updated_by  TEXT DEFAULT NULL,
438:         version     INTEGER NOT NULL DEFAULT 1,
439:         anchor_1    TEXT DEFAULT NULL,
440:         anchor_2    TEXT DEFAULT NULL,
441:         branch_id   INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
442:         link_01     TEXT DEFAULT NULL,
443:         link_02     TEXT DEFAULT NULL
444:     );
445: 
446:     CREATE INDEX IF NOT EXISTS idx_coa_parent   ON coa(parent_id);
447:     CREATE INDEX IF NOT EXISTS idx_coa_category ON coa(category_id);
448:     CREATE INDEX IF NOT EXISTS idx_coa_leaf     ON coa(is_leaf);
449:     CREATE INDEX IF NOT EXISTS idx_coa_contra   ON coa(is_contra);
```

#### A.2.2. `journal_header` & `journal_lines` (`migrations/runner.py:544-608`)

```python
544:     CREATE TABLE IF NOT EXISTS journal_header (
545:         kode        TEXT PRIMARY KEY NOT NULL,
546:         tanggal     TEXT NOT NULL,
547:         modul       TEXT NOT NULL,
548:         keterangan  TEXT DEFAULT '',
549:         created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
550:         created_by  TEXT DEFAULT 'system',
551:         is_void     INTEGER DEFAULT 0,
552:         void_at     TEXT DEFAULT '',
553:         void_by     TEXT DEFAULT '',
554:         void_reason TEXT DEFAULT '',
555:         approved_by TEXT DEFAULT '',
556:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
557:         link_01 TEXT DEFAULT NULL,
558:         is_synced   INTEGER NOT NULL DEFAULT 0,
559:         synced_at   TEXT DEFAULT NULL,
560:         source_type TEXT DEFAULT '',
561:         source_kode TEXT DEFAULT '',
562:         updated_at  TEXT DEFAULT NULL,
563:         updated_by  TEXT DEFAULT NULL,
564:         no_ref_eksternal TEXT NOT NULL DEFAULT '',
565:         reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
566:         version     INTEGER NOT NULL DEFAULT 1,
567:         is_active   INTEGER DEFAULT 1,
568:         anchor_1    TEXT DEFAULT NULL,
569:         anchor_2    TEXT DEFAULT NULL,
570:         link_02     TEXT DEFAULT NULL,
571:     print_count INTEGER DEFAULT 0,
572:     last_printed_at TEXT DEFAULT ''
573:     );
574: 
575:     CREATE INDEX IF NOT EXISTS idx_jh_tgl ON journal_header(tanggal);
576: 
577:     CREATE UNIQUE INDEX IF NOT EXISTS idx_jh_source
578:         ON journal_header(source_type, source_kode)
579:         WHERE source_type != '' AND source_kode != '';
580: 
581:     CREATE UNIQUE INDEX IF NOT EXISTS idx_jh_ext_ref
582:         ON journal_header(no_ref_eksternal)
583:         WHERE no_ref_eksternal != '';
584: 
585:     CREATE TABLE IF NOT EXISTS journal_lines (
586:         header_kode   TEXT NOT NULL REFERENCES journal_header(kode)    ON DELETE RESTRICT,
587:         id            INTEGER NOT NULL,
588:         coa_kode      TEXT NOT NULL    REFERENCES coa(kode)             ON DELETE RESTRICT,
589:         debit         INTEGER NOT NULL DEFAULT 0,
590:         kredit        INTEGER NOT NULL DEFAULT 0,
591:         keterangan    TEXT DEFAULT '',
592:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode)   ON DELETE RESTRICT,
593:         customer_kode TEXT DEFAULT NULL REFERENCES customers(kode)      ON DELETE RESTRICT,
594:         vendor_kode   TEXT DEFAULT NULL REFERENCES vendors(kode)        ON DELETE RESTRICT,
595:         employee_kode TEXT DEFAULT NULL REFERENCES employees(kode)       ON DELETE RESTRICT,
596:         worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode)         ON DELETE RESTRICT,
597:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
598:         created_by    TEXT DEFAULT 'system',
599:         updated_at    TEXT DEFAULT NULL,
600:         updated_by    TEXT DEFAULT NULL,
601:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
602:         link_01 TEXT DEFAULT NULL,
603:         link_02 TEXT DEFAULT NULL,
604:         PRIMARY KEY (header_kode, id)
605:     );
606: 
607:     CREATE INDEX IF NOT EXISTS idx_jl_header     ON journal_lines(header_kode);
608:     CREATE INDEX IF NOT EXISTS idx_jl_coa        ON journal_lines(coa_kode);
```

#### A.2.3. `bank_accounts`, `bank_statements`, `bank_statement_lines`, `bank_statement_imports`, `bank_reconciliation_header`, `bank_reconciliation_lines` (`migrations/runner.py:672-881`)

```python
672:     CREATE TABLE IF NOT EXISTS bank_accounts (
673:         id            INTEGER PRIMARY KEY AUTOINCREMENT,
674:         kode          TEXT UNIQUE NOT NULL,
675:         bank_nama     TEXT NOT NULL,
676:         no_rekening   TEXT NOT NULL,
677:         nama_rekening TEXT NOT NULL,
678:         coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
679:         is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
680:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
681:         created_by    TEXT DEFAULT 'system',
682:         updated_at    TEXT DEFAULT NULL,
683:         updated_by    TEXT DEFAULT NULL,
684:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
685:         link_02 TEXT DEFAULT NULL,
686:         UNIQUE (id, branch_id)
687:     );
688: 
689:     CREATE TABLE IF NOT EXISTS bank_statements (
690:         index_id       TEXT PRIMARY KEY NOT NULL,
691:         account_id     INTEGER NOT NULL,
692:         tanggal        TEXT NOT NULL,
693:         keterangan     TEXT NOT NULL,
694:         nama_pihak     TEXT DEFAULT '',
695:         nominal        INTEGER NOT NULL CHECK (nominal > 0),
696:         arah           TEXT NOT NULL CHECK (arah IN ('DB','CR')),
697:         saldo_setelah  INTEGER NOT NULL,
698:         tipe_transaksi TEXT DEFAULT '',
699:         coa_lawan      TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
700:         cost_center    TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
701:         ref_module     TEXT NOT NULL DEFAULT '',
702:         ref_kode       TEXT NOT NULL DEFAULT '',
703:         flag_export    INTEGER NOT NULL DEFAULT 0 CHECK (flag_export IN (0,1)),
704:         flag_reviewed  INTEGER NOT NULL DEFAULT 0 CHECK (flag_reviewed IN (0,1)),
705:         status         TEXT NOT NULL DEFAULT 'STAGING' CHECK (status IN ('STAGING','POSTED')),
706:         periode        TEXT NOT NULL,
707:         content_hash   TEXT DEFAULT '',
708:         customer_kode  TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
709:         vendor_kode    TEXT DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL,
710:         employee_kode  TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
711:         worker_kode    TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
712:         approved_by    TEXT DEFAULT '',
713:         created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
714:         reviewed_at    TEXT DEFAULT '',
715:         reviewed_by    TEXT DEFAULT '',
716:         posted_at      TEXT NOT NULL DEFAULT '',
717:         posted_by      TEXT DEFAULT '',
718:         updated_at     TEXT DEFAULT NULL,
719:         updated_by     TEXT DEFAULT NULL,
720:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
721:         link_01 TEXT DEFAULT NULL,
722:         is_synced      INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
723:         synced_at      TEXT DEFAULT NULL,
724:         version        INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
725:         link_02 TEXT DEFAULT NULL,
726:         UNIQUE (index_id, branch_id),
727:         FOREIGN KEY (account_id, branch_id)
728:             REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT,
729:         CHECK (
730:             (status='STAGING' AND TRIM(ref_module)='' AND TRIM(ref_kode)='' AND posted_at='')
731:             OR
732:             (status='POSTED' AND TRIM(ref_module)<>'' AND TRIM(ref_kode)<>'' AND posted_at<>'')
733:         )
734:     );
735: 
736:     CREATE TABLE IF NOT EXISTS bank_statement_lines (
737:         statement_index_id  TEXT NOT NULL,
738:         id            INTEGER NOT NULL,
739:         index_id      TEXT NOT NULL,
740:         coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
741:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
742:         nominal       INTEGER NOT NULL CHECK (nominal > 0),
743:         arah          TEXT NOT NULL CHECK (arah IN ('DB','CR')),
744:         keterangan    TEXT DEFAULT '',
745:         ref_internal  TEXT DEFAULT '',
746:         customer_kode TEXT DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL,
747:         vendor_kode   TEXT DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL,
748:         employee_kode TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
749:         worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
750:         is_void       INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0,1)),
751:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
752:         created_by    TEXT DEFAULT 'system',
753:         updated_at    TEXT DEFAULT NULL,
754:         updated_by    TEXT DEFAULT NULL,
755:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
756:         link_01 TEXT DEFAULT NULL,
757:         link_02 TEXT DEFAULT NULL,
758:         PRIMARY KEY (statement_index_id, id),
759:         UNIQUE (index_id, branch_id),
760:         FOREIGN KEY (statement_index_id, branch_id)
761:             REFERENCES bank_statements(index_id, branch_id) ON DELETE CASCADE
762:     );
763: 
764:     CREATE INDEX IF NOT EXISTS idx_bsl_stmt ON bank_statement_lines(statement_index_id);
765:     CREATE INDEX IF NOT EXISTS idx_bs_auto_match
766:         ON bank_statements(branch_id, arah, status, nominal, tanggal, index_id);
767:     CREATE INDEX IF NOT EXISTS idx_bs_owner
768:         ON bank_statements(branch_id, ref_module, ref_kode, status);
769:     CREATE INDEX IF NOT EXISTS idx_bs_account_hash
770:         ON bank_statements(account_id, content_hash);
771: 
772:     CREATE TABLE IF NOT EXISTS bank_statement_imports (
773:         kode            TEXT PRIMARY KEY NOT NULL,
774:         account_id      INTEGER NOT NULL,
775:         filename        TEXT NOT NULL,
776:         periode_awal    TEXT NOT NULL,
777:         periode_akhir   TEXT NOT NULL,
778:         saldo_awal_val  INTEGER NOT NULL DEFAULT 0,
779:         saldo_akhir_val INTEGER NOT NULL DEFAULT 0,
780:         total_db        INTEGER NOT NULL DEFAULT 0,
781:         total_cr        INTEGER NOT NULL DEFAULT 0,
782:         jumlah_baris    INTEGER NOT NULL DEFAULT 0,
783:         baris_baru      INTEGER NOT NULL DEFAULT 0,
784:         baris_skip      INTEGER NOT NULL DEFAULT 0,
785:         validasi_ok     INTEGER NOT NULL DEFAULT 0,
786:         created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
787:         created_by      TEXT DEFAULT 'system',
788:         branch_id       INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
789:         link_02         TEXT DEFAULT NULL,
790:         FOREIGN KEY (account_id, branch_id)
791:             REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT
792:     );
793: 
794:     CREATE TABLE IF NOT EXISTS bank_reconciliation_header (
795:         kode                    TEXT    PRIMARY KEY NOT NULL,
796:         account_id              INTEGER NOT NULL,
797:         periode                 TEXT    NOT NULL,
798:         period_start            TEXT    NOT NULL,
799:         period_end              TEXT    NOT NULL,
800:         bank_opening_balance    INTEGER NOT NULL DEFAULT 0,
801:         bank_closing_balance    INTEGER NOT NULL DEFAULT 0,
802:         book_opening_balance    INTEGER NOT NULL DEFAULT 0,
803:         book_closing_balance    INTEGER NOT NULL DEFAULT 0,
804:         bank_timing_in          INTEGER NOT NULL DEFAULT 0,
805:         bank_timing_out         INTEGER NOT NULL DEFAULT 0,
806:         book_timing_in          INTEGER NOT NULL DEFAULT 0,
807:         book_timing_out         INTEGER NOT NULL DEFAULT 0,
808:         adjusted_bank_balance   INTEGER NOT NULL DEFAULT 0,
809:         adjusted_book_balance   INTEGER NOT NULL DEFAULT 0,
810:         difference              INTEGER NOT NULL DEFAULT 0,
811:         matched_count           INTEGER NOT NULL DEFAULT 0,
812:         bank_timing_count       INTEGER NOT NULL DEFAULT 0,
813:         book_timing_count       INTEGER NOT NULL DEFAULT 0,
814:         status                  TEXT    NOT NULL DEFAULT 'FINALIZED',
815:         notes                   TEXT    DEFAULT '',
816:         prepared_at             TEXT    NOT NULL,
817:         prepared_by             TEXT    NOT NULL,
818:         approved_at             TEXT    DEFAULT NULL,
819:         approved_by             TEXT    DEFAULT NULL,
820:         print_count             INTEGER DEFAULT 0,
821:         last_printed_at         TEXT    DEFAULT '',
822:         created_at              TEXT    DEFAULT CURRENT_TIMESTAMP,
823:         created_by              TEXT    DEFAULT 'system',
824:         updated_at              TEXT    DEFAULT NULL,
825:         updated_by              TEXT    DEFAULT NULL,
826:         branch_id               INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
827:         link_01                 TEXT    DEFAULT NULL,
828:         link_02                 TEXT    DEFAULT NULL,
829:         UNIQUE (account_id, periode, branch_id),
830:         FOREIGN KEY (account_id, branch_id) REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT
831:     );
832: 
833:     -- [OVERRIDE FROZEN FILE — RATIFIED 2026-09-03, bagian 14] FIX kebocoran
834:     -- imutabilitas: kolom `notes` tidak tercakup dalam daftar UPDATE OF, sehingga
835:     -- snapshot finalized masih bisa dimutasi lewat kolom itu (kontrak
836:     -- test_bank_reconciliation_statement). DROP+CREATE agar DB existing yang
837:     -- sudah memuat trigger lama ikut ter-heal saat startup. Kolom print
838:     -- (print_count, last_printed_at) sengaja tetap di luar guard agar
839:     -- pencetakan resmi dapat mencatat counter-nya.
840:     DROP TRIGGER IF EXISTS trg_brh_no_update;
841:     CREATE TRIGGER trg_brh_no_update
842:         BEFORE UPDATE OF kode,account_id,periode,period_start,period_end,bank_opening_balance,bank_closing_balance,book_opening_balance,book_closing_balance,bank_timing_in,bank_timing_out,book_timing_in,book_timing_out,adjusted_bank_balance,adjusted_book_balance,difference,matched_count,bank_timing_count,book_timing_count,status,notes,prepared_at,prepared_by,approved_at,approved_by,created_by,branch_id
843:         ON bank_reconciliation_header
844:         BEGIN SELECT RAISE(ABORT, 'bank_reconciliation_header is immutable: UPDATE forbidden'); END;
845: 
846:     CREATE TRIGGER IF NOT EXISTS trg_brh_no_delete
847:         BEFORE DELETE ON bank_reconciliation_header
848:         BEGIN SELECT RAISE(ABORT, 'bank_reconciliation_header is immutable: DELETE forbidden'); END;
849: 
850:     CREATE TABLE IF NOT EXISTS bank_reconciliation_lines (
851:         kode                    TEXT PRIMARY KEY NOT NULL,
852:         coa_kode                TEXT    NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
853:         tanggal                 TEXT    NOT NULL,
854:         keterangan_bank         TEXT    NOT NULL DEFAULT '',
855:         tipe_mutasi             TEXT    NOT NULL CHECK (tipe_mutasi IN ('IN','OUT')),
856:         nominal                 INTEGER NOT NULL CHECK (nominal > 0),
857:         is_reconciled           INTEGER NOT NULL DEFAULT 0 CHECK (is_reconciled IN (0,1)),
858:         matched_journal_kode    TEXT DEFAULT NULL,
859:         matched_journal_line_id INTEGER DEFAULT NULL,
860:         created_at              TEXT    DEFAULT CURRENT_TIMESTAMP,
861:         created_by              TEXT    DEFAULT 'system',
862:         updated_at              TEXT    DEFAULT NULL,
863:         updated_by              TEXT    DEFAULT NULL,
864:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
865:         bsl_statement_index_id  TEXT DEFAULT NULL,
866:         bsl_id                  INTEGER DEFAULT NULL,
867:         link_02 TEXT DEFAULT NULL,
868:         FOREIGN KEY (matched_journal_kode, matched_journal_line_id) REFERENCES journal_lines(header_kode, id) ON DELETE SET NULL,
869:         FOREIGN KEY (bsl_statement_index_id, bsl_id) REFERENCES bank_statement_lines(statement_index_id, id) ON DELETE SET NULL,
870:         CHECK (
871:             (is_reconciled=0 AND matched_journal_kode IS NULL AND matched_journal_line_id IS NULL)
872:             OR
873:             (is_reconciled=1 AND matched_journal_kode IS NOT NULL AND matched_journal_line_id IS NOT NULL)
874:         )
875:     );
876: 
877:     CREATE INDEX IF NOT EXISTS idx_brl_coa        ON bank_reconciliation_lines(coa_kode);
878:     CREATE INDEX IF NOT EXISTS idx_brl_reconciled ON bank_reconciliation_lines(is_reconciled);
879:     CREATE UNIQUE INDEX IF NOT EXISTS idx_brl_unique_journal_line
880:         ON bank_reconciliation_lines(matched_journal_kode, matched_journal_line_id)
881:         WHERE matched_journal_kode IS NOT NULL AND matched_journal_line_id IS NOT NULL;
```

---

### A.3. Audit Verbatim `F-02` (Sisa Hardcode `'11000%'`/`'11100%'` pada Guard `KK`)

#### A.3.1. Backend Guard (`core/journal_service.py` & `routes/transactions_api.py`)

**`core/journal_service.py:372-562`** (`_validate`, `_check_cash_outward_guard`, `_check_cash_inward_guard`):

```python
372: def _validate(c, payload: JournalPayload) -> None:
373:     try:
374:         if not (payload.source_type or '').strip():
375:             raise JournalValidationError("A-01", "source_type wajib diisi untuk jejak audit.")
376: 
377:         if not re.match(r"^\d{4}-\d{2}-\d{2}$", payload.tanggal):
378:             raise JournalValidationError("A-02", f"Format tanggal tidak valid: '{payload.tanggal}'. Gunakan YYYY-MM-DD.")
379: 
380:         # BUG-006 fix: Pre-check no_ref_eksternal duplikat sebelum INSERT.
381:         # Mencegah crash IntegrityError 409 tanpa pesan informatif.
382:         # idx_jh_ext_ref adalah UNIQUE WHERE no_ref_eksternal != '' — perlu dicek manual.
383:         ext_ref = (payload.no_ref_eksternal or '').strip()
384:         if ext_ref:
385:             existing = c.execute(
386:                 "SELECT kode FROM journal_header WHERE no_ref_eksternal = ?",
387:                 (ext_ref,)
388:             ).fetchone()
389:             if existing:
390:                 raise JournalValidationError(
391:                     "A-06",
392:                     f"No. Referensi Eksternal '{ext_ref}' sudah digunakan oleh dokumen "
393:                     f"'{existing['kode']}'. Gunakan nomor referensi yang unik."
394:                 )
395: 
396:         ANNUAL_CLOSING_BYPASS = frozenset({
397:             'annual_closing_j1', 'annual_closing_j2',
398:             'annual_closing_reversal_j1', 'annual_closing_reversal_j2'
399:         })
400:         if payload.source_type not in ANNUAL_CLOSING_BYPASS:
401:             _check_period_lock(c, payload.tanggal)
402:         validate_journal_payload(c, payload)
403:         _check_zombie_entities(c, payload.lines, payload.cost_center)
404:         _check_coa_lines(c, payload.lines)
405:         _check_cash_outward_guard(c, payload)
406:         _check_cash_inward_guard(c, payload)
407:     except JournalValidationError as e:
408:         raise HTTPException(400, e.message)
409: 
410: 
411: def _check_cash_outward_guard(c, payload: JournalPayload) -> None:
412:     """
413:     TASK 3 Direction Guardrail: Anti-Reversed Bank Balance pada Kas Keluar (KK).
414:     Pada voucher Kas Keluar (modul == 'KK'), uang keluar dari kas/bank entitas:
415:     1. Akun Kas/Bank WAJIB berada di posisi KREDIT (kredit > 0).
416:     2. Akun Kas/Bank DILARANG berada di posisi DEBIT (debit > 0).
417:     Catatan: Reversal entry (source_type == 'reversal' atau reversal_of_kode)
418:     dikecualikan karena membalik arah jurnal asli untuk memulihkan saldo.
419:     """
420:     if (payload.modul or '').strip().upper() != 'KK':
421:         return
422: 
423:     # Reversal dikecualikan
424:     if (
425:         (payload.source_type or '').strip().lower() == 'reversal'
426:         or payload.reversal_of_kode
427:         or (payload.no_dokumen or '').startswith('REV-')
428:     ):
429:         return
430: 
431:     # Kumpulkan akun Kas & Bank
432:     ba_rows = c.execute("SELECT coa_kode FROM bank_accounts WHERE is_active = 1 AND coa_kode IS NOT NULL").fetchall()
433:     kas_bank_set = {r['coa_kode'] for r in ba_rows if r['coa_kode']}
434: 
435:     sett_rows = c.execute("SELECT value FROM settings WHERE key IN ('akun_kas', 'akun_kas_kecil')").fetchall()
436:     for r in sett_rows:
437:         if r['value']:
438:             kas_bank_set.add(r['value'])
439: 
440:     parent_rows = c.execute("""
441:         SELECT c.kode FROM coa c
442:         LEFT JOIN coa p ON p.id = c.parent_id
443:         WHERE c.is_leaf = 1 AND (
444:             p.kode IN ('11000', '11100')
445:             OR c.kode LIKE '11000%'
446:             OR c.kode LIKE '11100%'
447:         )
448:     """).fetchall()
449:     for r in parent_rows:
450:         kas_bank_set.add(r['kode'])
451: 
452:     has_kas_kredit = False
453:     for line in payload.lines:
454:         if line.coa_kode in kas_bank_set:
455:             if line.debit > from_sen(0):
456:                 raise HTTPException(
457:                     400,
458:                     "Validasi Kas Keluar Gagal: Akun Kas/Bank wajib berada di posisi Kredit (Pengeluaran)."
459:                 )
460:             if line.kredit > from_sen(0):
461:                 has_kas_kredit = True
462: 
463:     if not has_kas_kredit:
464:         raise HTTPException(
465:             400,
466:             "Validasi Kas Keluar Gagal: Transaksi Kas Keluar wajib mengkredit setidaknya satu Akun Kas/Bank."
467:         )
468: 
469: 
470: def _check_cash_inward_guard(c, payload: JournalPayload) -> None:
471:     """
472:     Direction & Anti-Double-Booking Guard pada Kas Masuk manual (transactions_api, modul == 'KM'):
473:     1. Minimal satu akun Kas/Bank di posisi DEBIT; Kas/Bank dilarang di posisi KREDIT.
474:     2. Baris KREDIT (sumber) hanya mengizinkan taksonomi non-omzet-usaha dan non-kontrol-subledger.
475:     Reversal entry & modul operasional (SALES_RECEIPT, SALES, KASKECIL, KASBON) tidak terpengaruh.
476:     """
477:     if (payload.modul or '').strip().upper() != 'KM':
478:         return
479:     if (payload.source_type or '').strip().lower() != 'transactions_api':
480:         return
481:     if (
482:         (payload.source_type or '').strip().lower() == 'reversal'
483:         or payload.reversal_of_kode
484:         or (payload.no_dokumen or '').startswith('REV-')
485:     ):
486:         return
487: 
488:     ba_rows = c.execute(
489:         "SELECT coa_kode FROM bank_accounts WHERE is_active = 1 AND coa_kode IS NOT NULL"
490:     ).fetchall()
491:     kas_bank_set = {r['coa_kode'] for r in ba_rows if r['coa_kode']}
492:     sett_kas = c.execute("SELECT value FROM settings WHERE key = 'akun_kas'").fetchone()
493:     if sett_kas and sett_kas['value']:
494:         kas_bank_set.add(sett_kas['value'])
495: 
496:     protected_keys = (
497:         'akun_pendapatan_utama', 'akun_pendapatan_proyek',
498:         'akun_piutang', 'akun_piutang_retensi', 'akun_uang_muka_customer',
499:         'akun_hutang', 'akun_kasbon_employee', 'akun_kasbon_tk',
500:         'akun_laba_ditahan', 'akun_laba_rugi_tahun_berjalan',
501:     )
502:     placeholders_k = ','.join(['?'] * len(protected_keys))
503:     prot_rows = c.execute(
504:         f"SELECT value FROM settings WHERE key IN ({placeholders_k}) AND COALESCE(value, '') <> ''",
505:         protected_keys,
506:     ).fetchall()
507:     protected_coa_set = {r['value'] for r in prot_rows if r['value']}
508: 
509:     unique_coas = list({l.coa_kode for l in payload.lines if l.coa_kode})
510:     placeholders_c = ','.join(['?'] * len(unique_coas))
511:     coa_meta = {
512:         r['kode']: r
513:         for r in c.execute(
514:             f"SELECT c.kode, c.nama, COALESCE(c.anchor_1, '') AS anchor_1, c.is_contra, "
515:             f"cat.report_type, cat.normal_balance "
516:             f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
517:             f"WHERE c.kode IN ({placeholders_c})",
518:             tuple(unique_coas),
519:         ).fetchall()
520:     }
521: 
522:     ALLOWED_SOURCE_ROLES = {
523:         'ROLE_REVENUE_OTHER', 'ROLE_EQUITY_CAPITAL',
524:         'ROLE_LOAN_PAYABLE', 'ROLE_PAYABLE_OTHER',
525:         'ROLE_SECURITY_DEPOSIT', 'ROLE_ADVANCE_OWNER', 'ROLE_SHORT_INVESTMENT',
526:     }
527:     CASH_BANK_ROLES = {'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT'}
528: 
529:     has_kas_debit = False
530:     for line in payload.lines:
531:         meta = coa_meta.get(line.coa_kode)
532:         if not meta:
533:             continue
534:         is_cash_bank = (line.coa_kode in kas_bank_set) or (meta['anchor_1'] in CASH_BANK_ROLES)
535:         if is_cash_bank:
536:             if line.kredit > from_sen(0):
537:                 raise HTTPException(
538:                     400,
539:                     "Validasi Kas Masuk Gagal: Akun Kas/Bank penerima tidak boleh berada di posisi Kredit.",
540:                 )
541:             if line.debit > from_sen(0):
542:                 has_kas_debit = True
543:             continue
544: 
545:         if line.kredit > from_sen(0):
546:             if (
547:                 line.coa_kode in protected_coa_set
548:                 or int(meta['is_contra'] or 0) != 0
549:                 or meta['anchor_1'] not in ALLOWED_SOURCE_ROLES
550:             ):
551:                 raise HTTPException(
552:                     400,
553:                     f"Validasi Kas Masuk Gagal: Akun '{line.coa_kode} — {meta['nama']}' "
554:                     f"tidak diizinkan sebagai sumber penerimaan Kas Masuk langsung.",
555:                 )
556: 
557:     if not has_kas_debit:
558:         raise HTTPException(
559:             400,
560:             "Validasi Kas Masuk Gagal: Transaksi Kas Masuk wajib mendebet setidaknya satu Akun Kas/Bank.",
561:         )
```

**`routes/transactions_api.py:24, 334-375`** (Pembuatan transaksi Kas Masuk `KM` & Kas Keluar `KK`):

```python
24: _GL_MODULS = {'JU', 'KM', 'KK', 'PB', 'PJ'}
```

```python
334: @router.post("/api/transactions")
335: def post_transaction(b: TrxBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
336:     actor = user.get("username", "system")
337:     with db() as c:
338:         def _do_action():
339:             check_period_lock(c, b.tanggal)
340:             # Resolve nomor dokumen: jika kosong, generate dari backend
341:             if not b.no_dokumen or not b.no_dokumen.strip():
342:                 if b.modul not in _GL_MODULS:
343:                     raise HTTPException(400, f"Auto-numbering tidak tersedia untuk modul '{b.modul}'.")
344:                 no_dokumen = generate_kode(c, b.modul, transaction_date=b.tanggal)
345:             else:
346:                 no_dokumen = b.no_dokumen.strip()
347: 
348:             payload = JournalPayload(created_by=actor, tanggal=b.tanggal,
349:                 no_dokumen=no_dokumen,
350:                 modul=b.modul,
351:                 keterangan=b.keterangan or '',
352:                 cost_center=(b.cost_center or '').strip() or None,
353:                 vendor_kode=(b.vendor_kode or '').strip() or None,
354:                 customer_kode=(b.customer_kode or '').strip() or None,
355:                 source_type='transactions_api',
356:                 source_kode=no_dokumen,
357:                 no_ref_eksternal=(b.no_ref_eksternal or '').strip(),
358:                 lines=[
359:                     JournalLine(
360:                         coa_kode=l.coa_kode,
361:                         debit=l.debit,
362:                         kredit=l.kredit,
363:                         keterangan=l.keterangan or '',
364:                         cost_center=(l.cost_center or '').strip() or None,
365:                         customer_kode=(l.customer_kode or '').strip() or None,
366:                         vendor_kode=(l.vendor_kode or '').strip() or None,
367:                         employee_kode=(l.employee_kode or '').strip() or None,
368:                         worker_kode=(l.worker_kode or '').strip() or None
369:                     )
370:                     for l in b.lines
371:                 ]
372:             )
373:             hid = write_journal(c, payload)
374:             return {"ok": True, "id": hid, "no_dokumen": no_dokumen}
375:         return ensure_idempotency(c, idempotency_key, _do_action)
```

**`frontend-v2/src/components/CoaSelect.jsx:107-161`** (Acuan UI untuk `CASH_BANK` & `CASH_OUT_ALLOCATION`):

```jsx
107:   } else if (filterType === 'CASH_BANK') {
108:     // Hanya akun Kas dan Bank (berbasis taksonomi resmi, tanpa hardcode prefix/category_id)
109:     options = options.filter((c) => {
110:       if (Number(c.is_contra || 0) !== 0) return false;
111:       const a1 = c.anchor_1 || '';
112:       return (
113:         c.report_type === 'BS' &&
114:         c.normal_balance === 'D' &&
115:         (a1 === 'ROLE_CASH_PHYSICAL' || a1 === 'ROLE_BANK_ACCOUNT')
116:       );
117:     });
118:   } else if (filterType === 'CASH_IN_SOURCE') {
...
151:   } else if (filterType === 'CASH_OUT_ALLOCATION') {
152:     // Alokasi pengeluaran Kas Keluar: blokir Kas/Bank (berbasis taksonomi) dan Pendapatan
153:     options = options.filter((c) => {
154:       const a1 = c.anchor_1 || '';
155:       const isCashBank = a1 === 'ROLE_CASH_PHYSICAL' || a1 === 'ROLE_BANK_ACCOUNT';
156:       if (isCashBank) return false;
157:       const isRevenue = c.report_type === 'PL' && c.normal_balance === 'K';
158:       if (isRevenue) return false;
159:       return true;
160:     });
161:   }
```

#### A.3.2. Repo-Wide Grep Prefix Kas/Bank (`11000`, `11100`, `startsWith('110`, `startsWith('111`)

Hasil pencarian menyeluruh di `core/`, `routes/`, `banking/`, `gl_engine/`, `frontend-v2/src/`:

```text
C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py:444: p.kode IN ('11000', '11100')
C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py:445: OR c.kode LIKE '11000%'
C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py:446: OR c.kode LIKE '11100%'
C:\Users\athia\Documents\00CEPLOK 1\routes\admin_routes.py:935: contoh = [["11100","Kas","2024","5000000","0"],["11200","Bank BCA","2024","50000000","0"],["21100","Hutang Usaha","2024","0","10000000"]]
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\COAPage.jsx:764: } else if (pKode.startsWith('111') || pNama.includes('BANK')) {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\COAPage.jsx:766: } else if (pKode.startsWith('110') || pNama.includes('KAS')) {
```

Selain itu, grep pemanggil `modul == 'KK'` di seluruh `core/`, `routes/`, `banking/`, `payroll/`, `gl_engine/` membuktikan **TIDAK ADA** modul operasional (`PURCHASE`, `PAYROLL`, `KASKECIL`, `KASBON`, `SALES`, `ASSET`, `INVENTORY`, `TAX`) yang memanggil `write_journal` dengan `modul='KK'`:
- Satu-satunya jalur resmi voucher Kas Keluar adalah `POST /api/transactions` (`routes/transactions_api.py:334-375`) dengan `modul='KK'`, `source_type='transactions_api'` (atau bila ada pemanggil manual lewat `POST /api/journal` dengan `b.modul='KK'`).

#### A.3.3. Forensik Read-Only DB Production (`F-02`)

1. **Kueri `coa` JOIN `coa_categories` (Kas/Bank & `110%`/`111%`):**
```text
{'kode': '11000', 'nama': 'KAS & SETARA KAS', 'anchor_1': 'ROLE_HEADER', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 0, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '1100010', 'nama': 'Kas Kantor', 'anchor_1': 'ROLE_CASH_PHYSICAL', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '1100011', 'nama': 'Kas Kecil Proyek / Lapangan', 'anchor_1': 'ROLE_CASH_PHYSICAL', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '11100', 'nama': 'BANK', 'anchor_1': 'ROLE_HEADER', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 0, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '1110010', 'nama': 'Bank Operasional 1270290350', 'anchor_1': 'ROLE_BANK_ACCOUNT', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '1110011', 'nama': 'Bank Payroll', 'anchor_1': 'ROLE_BANK_ACCOUNT', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '11150', 'nama': 'INVESTASI JANGKA PENDEK', 'anchor_1': 'ROLE_HEADER', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 0, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '1115010', 'nama': 'Deposito Berjangka ≤ 12 Bulan', 'anchor_1': 'ROLE_SHORT_INVESTMENT', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '1115011', 'nama': 'Reksadana Pasar Uang', 'anchor_1': 'ROLE_SHORT_INVESTMENT', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
{'kode': '1115012', 'nama': 'Saham/Efek Diperdagangkan Aktif', 'anchor_1': 'ROLE_SHORT_INVESTMENT', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
```

2. **Kueri `settings['akun_kas']` & `settings['akun_kas_kecil']` terhadap `coa`:**
```text
settings: {'key': 'akun_kas', 'value': '1100010'}
settings: {'key': 'akun_kas_kecil', 'value': '1125020'}
coa 1125020: {'kode': '1125020', 'nama': 'Dana Kerja / Uang Muka Operasional', 'anchor_1': 'ROLE_ADVANCE_EMPLOYEE', 'anchor_2': None, 'category_id': 1, 'cat_kode': '1', 'cat_nama': 'Aset', 'report_type': 'BS', 'normal_balance': 'D', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000}
```
> **Catatan Teknis Penting (`akun_kas_kecil` vs `ROLE_CASH_PHYSICAL`):**  
> Di DB Production, `akun_kas_kecil` (`1125020 — Dana Kerja / Uang Muka Operasional`) bertaksonomi `ROLE_ADVANCE_EMPLOYEE`, bukan `ROLE_CASH_PHYSICAL` (sedangkan `1100011 — Kas Kecil Proyek / Lapangan` bertaksonomi `ROLE_CASH_PHYSICAL`). Akibat kode lama `_check_cash_outward_guard` (`L435-438`) memasukkan `akun_kas_kecil` ke `kas_bank_set`, voucher `KK` yang mendebit `1125020` (pengisian dana kerja/imprest) sambil mengkredit `1100010`/`1110010` padahal diloloskan `CoaSelect` (`CASH_OUT_ALLOCATION`), akan tertolak `HTTP 400` di backend.

3. **Kueri `bank_accounts`:**
```text
{'id': 1, 'kode': 'BNKRMB-BCA001', 'bank_nama': 'BCA PROYEK', 'no_rekening': '1270290350', 'nama_rekening': 'RUSTAM TANAMAS', 'coa_kode': '1110010', 'is_active': 1, 'branch_id': 10000}
```

---

### A.4. Audit Verbatim `F-03` (`KasMasukPage.jsx` Forced PDF Download)

#### A.4.1. Frontend (`KasMasukPage.jsx`, `cash.js`, `KasKeluarPage.jsx`, `CashDocumentPreviewModal.jsx`)

**`frontend-v2/src/pages/KasMasukPage.jsx`** (`[FULL FROZEN FILE]`):

```jsx
11: import {
12:   getCashTransactions, getCashTransaction, createCashTransaction,
13:   voidCash, precheckCash, getNextCashNumber,
14:   previewCashReceipt, printCashReceipt,
15: } from '../api/cash';
```
```jsx
64:   // ── Detail modal
65:   const [detailOpen, setDetailOpen]       = useState(false);
66:   const [detailData, setDetailData]       = useState(null);
67:   const [detailLoading, setDetailLoading] = useState(false);
68:   const [previewLoading, setPreviewLoading] = useState(false);
69:   const [previewSheetOpen, setPreviewSheetOpen] = useState(false);
70:   const [printOpen, setPrintOpen] = useState(false);
71:   const [printLoading, setPrintLoading] = useState(false);
```
```jsx
141:   const handlePreview = async () => {
142:     if (!detailData) return;
143:     setPreviewLoading(true);
144:     try {
145:       await previewCashReceipt(detailData.kode);
146:     } catch (e) {
147:       toast(e?.message || 'Gagal membuat preview PDF', 'error');
148:     } finally {
149:       setPreviewLoading(false);
150:     }
151:   };
152: 
153:   const openPrint = () => {
154:     setPrintOpen(true);
155:   };
156: 
157:   const handlePrint = async () => {
158:     if (!detailData) return;
159:     setPrintLoading(true);
160:     try {
161:       await printCashReceipt(detailData.kode);
162:       toast('Bukti Kas/Bank Masuk berhasil dicetak dan dicatat pada audit', 'success');
163:       setPrintOpen(false);
164:     } catch (e) {
165:       toast(e?.message || 'Gagal mencetak Bukti Kas/Bank Masuk', 'error');
166:     } finally {
167:       setPrintLoading(false);
168:     }
169:   };
```
```jsx
288:       key: '_actions', label: '', width: '150px',
289:       render: (_, row) => (
290:         <div className="flex gap-1">
291:           <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
292:           <Button size="sm" variant="ghost" onClick={() => {
293:             getCashTransaction(row.kode).then(data => {
294:               setDetailData(data);
295:               setPreviewSheetOpen(true);
296:             }).catch(e => toast(e?.message || 'Gagal memuat pratinjau', 'error'));
297:           }}>Pratinjau</Button>
298:           <Button size="sm" variant="ghost" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}
299:             className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]">
300:             Void
301:           </Button>
302:         </div>
303:       ),
```
```jsx
375:       <Modal isOpen={detailOpen} onClose={closeDetail} title="Detail Kas Masuk" size="lg"
376:         footer={
377:           detailData ? (
378:             <div className="flex items-center justify-end gap-2 w-full">
379:               <Button variant="secondary" size="sm" onClick={() => setPreviewSheetOpen(true)}>
380:                 🧾 Pratinjau Lembar Bukti
381:               </Button>
382:               <Button size="sm" onClick={openPrint}>Cetak PDF</Button>
383:               {!detailData.is_void && (
384:                 <Button variant="danger" size="sm" onClick={() => handleVoid(detailData.kode)} loading={voidLoading === detailData?.kode}>
385:                   Void
386:                 </Button>
387:               )}
388:             </div>
389:           ) : null
390:         }
391:       >
```
```jsx
606:       {/* Modal Pratinjau Bukti Kas Masuk (A5 Landscape Screen-First) */}
607:       <CashDocumentPreviewModal
608:         isOpen={previewSheetOpen}
609:         onClose={() => setPreviewSheetOpen(false)}
610:         data={detailData}
611:         type="KM"
612:         onPrinted={loadRows}
613:       />
```

**`frontend-v2/src/api/cash.js:1-61`** (lengkap):

```javascript
1: import { GET, POST, DEL } from './client';
2: import { downloadFile, postDownloadFile } from './client';
3: 
4: // ── List transaksi KM atau KK
5: export const getCashTransactions = (modul, fromDate, toDate, limit = 50, offset = 0) => {
6:   let q = `/transactions?limit=${limit}&offset=${offset}`;
7:   if (modul && modul !== 'undefined') q += `&modul=${modul}`;
8:   if (fromDate) q += `&from_date=${fromDate}`;
9:   if (toDate)   q += `&to_date=${toDate}`;
10:   return GET(q);
11: };
12: 
13: // ── Detail satu transaksi
14: export const getCashTransaction = (id) => GET(`/transactions/${id}`);
15: 
16: // ── Precheck sebelum void
17: export const precheckCash = (id) => GET(`/transactions/${id}/precheck`);
18: 
19: // ── Void transaksi
20: export const voidCash = (id) => DEL(`/transactions/${id}`);
21: 
22: // ── Preview nomor dokumen berikutnya
23: export const getNextCashNumber = (modul, tanggal) => {
24:   let q = `/transactions/next-number?modul=${modul}`;
25:   if (tanggal) q += `&tanggal=${tanggal}`;
26:   return GET(q);
27: };
28: 
29: // ── Buat transaksi baru (KM atau KK)
30: // body: { tanggal, no_dokumen, modul, keterangan, cost_center, lines[] }
31: // lines[]: { coa_kode, debit, kredit, keterangan }
32: // Nilai debit/kredit dikirim dalam Rupiah — backend konversi ke sen
33: export const createCashTransaction = (body) => POST('/transactions', body);
34: 
35: export const previewCashReceipt = (kode) =>
36:   downloadFile(
37:     `/transactions/${encodeURIComponent(kode)}/cash-receipt-preview?output_format=PDF`,
38:     `${kode}-PREVIEW.pdf`,
39:   );
40: 
41: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
42: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
43: export const printCashReceipt = (kode) =>
44:   postDownloadFile(
45:     `/transactions/${encodeURIComponent(kode)}/cash-receipt-print?output_format=PDF`,
46:     `${kode}.pdf`,
47:   );
48: 
49: export const previewCashDisbursement = (kode) =>
50:   downloadFile(
51:     `/transactions/${encodeURIComponent(kode)}/cash-disbursement-preview?output_format=PDF`,
52:     `${kode}-PREVIEW.pdf`,
53:   );
54: 
55: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
56: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
57: export const printCashDisbursement = (kode) =>
58:   postDownloadFile(
59:     `/transactions/${encodeURIComponent(kode)}/cash-disbursement-print?output_format=PDF`,
60:     `${kode}.pdf`,
61:   );
```

**Repo-wide grep `previewCash` di `frontend-v2/src/`:**
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\cash.js:35: export const previewCashReceipt = (kode) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\cash.js:49: export const previewCashDisbursement = (kode) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKeluarPage.jsx:14: previewCashDisbursement, printCashDisbursement,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKeluarPage.jsx:138: await previewCashDisbursement(detailData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasMasukPage.jsx:14: previewCashReceipt, printCashReceipt,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasMasukPage.jsx:145: await previewCashReceipt(detailData.kode);
```

**Pembanding `frontend-v2/src/pages/KasKeluarPage.jsx`** (`[FULL FROZEN FILE]`):
```jsx
14:   previewCashDisbursement, printCashDisbursement,
...
66:   const [previewLoading, setPreviewLoading] = useState(false);
67:   const [previewSheetOpen, setPreviewSheetOpen] = useState(false);
...
134:   const handlePreview = async () => {
135:     if (!detailData) return;
136:     setPreviewLoading(true);
137:     try {
138:       await previewCashDisbursement(detailData.kode);
139:     } catch (e) {
140:       toast(e?.message || 'Gagal membuat preview PDF', 'error');
141:     } finally {
142:       setPreviewLoading(false);
143:     }
144:   };
...
298:           <Button size="sm" variant="ghost" onClick={() => {
299:             getCashTransaction(row.kode).then(data => {
300:               setDetailData(data);
301:               setPreviewSheetOpen(true);
302:             }).catch(e => toast(e?.message || 'Gagal memuat pratinjau', 'error'));
303:           }}>Pratinjau</Button>
...
382:               <Button variant="secondary" size="sm" onClick={() => setPreviewSheetOpen(true)}>
383:                 🧾 Pratinjau Lembar Bukti
384:               </Button>
...
620:       <CashDocumentPreviewModal
621:         isOpen={previewSheetOpen}
622:         onClose={() => setPreviewSheetOpen(false)}
623:         data={detailData}
624:         type="KK"
625:         onPrinted={loadRows}
626:       />
```

**`frontend-v2/src/components/CashDocumentPreviewModal.jsx:1-90`** (membuktikan modal pratinjau A5 tidak memakai `previewCashReceipt` sama sekali; tombol cetak/unduh resmi memanggil `window.print()` dan `printCashReceipt`/`printCashDisbursement`):

```jsx
1: import { useState, useEffect } from 'react';
2: import { Button, Modal } from './ui';
3: import { formatRp, terbilangRupiah } from '../utils/format';
4: import { formatDate } from '../utils/date';
5: import { getSettings } from '../api/settings';
6: import { printCashReceipt, printCashDisbursement } from '../api/cash';
...
32:   const handlePrint = () => {
33:     window.print();
34:   };
35: 
36:   const handleDownloadPdf = async () => {
37:     if (!data?.kode) return;
38:     setDownloadingPdf(true);
39:     try {
40:       if (type === 'KM') {
41:         await printCashReceipt(data.kode);
42:       } else {
43:         await printCashDisbursement(data.kode);
44:       }
45:       if (onPrinted) onPrinted();
46:     } catch {
47:       // Ditangani oleh notifikasi toast caller jika ada
48:     } finally {
49:       setDownloadingPdf(false);
50:     }
51:   };
```

#### A.4.2. Backend Endpoint Terkait (`routes/transactions_api.py:231-332`)

```python
231: @router.get("/api/transactions/{kode}/cash-receipt-preview")
232: def preview_cash_bank_receipt(
233:     kode: str,
234:     output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
235: ):
236:     with db() as c:
237:         branch_id = get_current_branch_id(c)
238:         context = _cash_bank_document_context(c, kode, branch_id, "KM")
239:         rendered = render_business_document(
240:             context,
241:             output_format=output_format,
242:             preview=True,
243:             copy_no=0,
244:         )
245:     return _cash_document_response(rendered, kode, "inline")
246: 
247: 
248: @router.post("/api/transactions/{kode}/cash-receipt-print")
249: def print_cash_bank_receipt(
250:     kode: str,
251:     output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
252:     user: dict = Depends(get_current_user),
253: ):
254:     # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE] Zero-Trust L3:
255:     # Identitas pencetak WAJIB dan HANYA bersumber dari token login (get_current_user).
256:     # Fallback x_user_id dihapus — header HTTP bisa dipalsukan (spoofable).
257:     printed_by = user.get("username") if isinstance(user, dict) else None
258:     if not printed_by:
259:         from fastapi import HTTPException as _HTTPException
260:         raise _HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
261:     with db() as c:
262:         branch_id = get_current_branch_id(c)
263:         context = _cash_bank_document_context(c, kode, branch_id, "KM", printed_by)
264:         rendered, audit = render_and_record_document(
265:             c,
266:             source_table="journal_header",
267:             document_type="CASH_BANK_RECEIPT",
268:             document_kode=kode,
269:             branch_id=branch_id,
270:             printed_by=printed_by,
271:             output_format=output_format,
272:             metadata={"journal_status": context["document"]["status"], "module": "KM"},
273:             render_callback=lambda copy_no: render_business_document(
274:                 context,
275:                 output_format=output_format,
276:                 preview=False,
277:                 copy_no=copy_no,
278:             ),
279:         )
280:     return _cash_document_response(rendered, kode, "attachment", audit)
281: 
282: 
283: @router.get("/api/transactions/{kode}/cash-disbursement-preview")
284: def preview_cash_bank_disbursement(
285:     kode: str,
286:     output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
287: ):
288:     with db() as c:
289:         branch_id = get_current_branch_id(c)
290:         context = _cash_bank_document_context(c, kode, branch_id, "KK")
291:         rendered = render_business_document(
292:             context,
293:             output_format=output_format,
294:             preview=True,
295:             copy_no=0,
296:         )
297:     return _cash_document_response(rendered, kode, "inline")
298: 
299: 
300: @router.post("/api/transactions/{kode}/cash-disbursement-print")
301: def print_cash_bank_disbursement(
302:     kode: str,
303:     output_format: str = Query("PDF", pattern="^(PDF|HTML)$"),
304:     user: dict = Depends(get_current_user),
305: ):
306:     # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE] Zero-Trust L3:
307:     # Identitas pencetak WAJIB dan HANYA bersumber dari token login (get_current_user).
308:     # Fallback x_user_id dihapus — header HTTP bisa dipalsukan (spoofable).
309:     printed_by = user.get("username") if isinstance(user, dict) else None
310:     if not printed_by:
311:         from fastapi import HTTPException as _HTTPException
312:         raise _HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
313:     with db() as c:
314:         branch_id = get_current_branch_id(c)
315:         context = _cash_bank_document_context(c, kode, branch_id, "KK", printed_by)
316:         rendered, audit = render_and_record_document(
317:             c,
318:             source_table="journal_header",
319:             document_type="CASH_BANK_DISBURSEMENT",
320:             document_kode=kode,
321:             branch_id=branch_id,
322:             printed_by=printed_by,
323:             output_format=output_format,
324:             metadata={"journal_status": context["document"]["status"], "module": "KK"},
325:             render_callback=lambda copy_no: render_business_document(
326:                 context,
327:                 output_format=output_format,
328:                 preview=False,
329:                 copy_no=copy_no,
330:             ),
331:         )
332:     return _cash_document_response(rendered, kode, "attachment", audit)
```

---

### A.5. Audit Verbatim `F-05` (Mismatch Nama Properti Tab Laporan Rekonsiliasi)

#### A.5.1. Backend (`core/reconciliation_service.py` & `banking/routes/bank_api_router.py`)

**`core/reconciliation_service.py:19-25, 780-806, 1051-1385`**:

```python
19: def _period_bounds(periode: str) -> tuple[str, str]:
20:     try:
21:         month_start = datetime.strptime(_clean_text(periode), "%Y-%m").replace(day=1)
22:     except ValueError as ex:
23:         raise ValueError("periode harus berformat YYYY-MM") from ex
24:     next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
25:     return month_start.strftime("%Y-%m-%d"), next_month.strftime("%Y-%m-%d")
```
```python
780: def _resolve_statement_journal_line(c, statement, *, coa_kode: str, branch_id: int):
781:     if statement["status"] != "POSTED" or not statement["ref_kode"]:
782:         return None
783:     amount_column = "jl.debit" if statement["arah"] == "CR" else "jl.kredit"
784:     params: list[Any] = [coa_kode, statement["nominal"], branch_id, branch_id]
785:     reference_sql = "jh.kode=?"
786:     params.append(statement["ref_kode"])
787:     line_sql = ""
788:     if statement["ref_module"] == "journal" and statement["link_02"]:
789:         try:
790:             line_id = int(statement["link_02"])
791:         except (TypeError, ValueError):
792:             return None
793:         line_sql = " AND jl.id=?"
794:         params.append(line_id)
795:     elif statement["ref_module"] != "journal":
796:         reference_sql = "jh.source_kode=?"
797:     candidates = c.execute(
798:         "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,jh.modul,"
799:         "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan "
800:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
801:         f"WHERE jl.coa_kode=? AND {amount_column}=? "
802:         "AND jl.branch_id=? AND jh.branch_id=? AND jh.is_void=0 AND jh.is_active=1 "
803:         f"AND {reference_sql}{line_sql} ORDER BY jh.tanggal,jh.kode,jl.id LIMIT 2",
804:         tuple(params),
805:     ).fetchall()
806:     return candidates[0] if len(candidates) == 1 else None
```
```python
1051: def _find_contra_coa(c, journal_kode: str, bank_coa_kode: str, branch_id: int) -> tuple[str, str]:
1052:     """Cari akun lawan (contra account) pada jurnal pembukuan terkait."""
1053:     if not journal_kode:
1054:         return "", ""
1055:     row = c.execute(
1056:         "SELECT jl.coa_kode, COALESCE(c.nama, '') AS coa_nama "
1057:         "FROM journal_lines jl "
1058:         "LEFT JOIN coa c ON c.kode = jl.coa_kode AND c.branch_id = jl.branch_id "
1059:         "WHERE jl.header_kode = ? AND jl.coa_kode != ? AND jl.branch_id = ? "
1060:         "ORDER BY jl.id ASC LIMIT 1",
1061:         (journal_kode, bank_coa_kode, branch_id),
1062:     ).fetchone()
1063:     if row:
1064:         return str(row["coa_kode"] or ""), str(row["coa_nama"] or "")
1065:     return "", ""
1066: 
1067: 
1068: def get_reconciliation_report(
1069:     c,
1070:     *,
1071:     account_id: int,
1072:     periode: str,
1073:     branch_id: int,
1074: ) -> dict[str, Any]:
1075:     """Menyajikan laporan rekonsiliasi bank komprehensif beserta pasangannya untuk pratinjau di layar.
1076: 
1077:     Mendukung dua mode:
1078:     1. FINALIZED: Membaca rekonsiliasi tersimpan dari bank_reconciliation_header & lines
1079:        dan memperkayanya dengan metadata pasangan jurnal GL (tanggal, modul, contra COA).
1080:     2. LIVE / IN_PROGRESS: Menghitung saldo berjalan real-time dan memetakan mutasi bank
1081:        yang sudah cocok vs mutasi bank belum cocok vs mutasi buku belum cocok.
1082:     """
1083:     period = _clean_text(periode)
1084:     if not period:
1085:         raise ValueError("periode wajib diisi (format YYYY-MM)")
1086:     period_start, next_period_start = _period_bounds(period)
1087:     period_end = (datetime.strptime(next_period_start, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
1088: 
1089:     account = c.execute(
1090:         "SELECT ba.id, ba.kode, ba.bank_nama, ba.no_rekening, ba.nama_rekening, ba.coa_kode, "
1091:         "b.nama AS branch_nama, b.alamat AS branch_alamat, b.kota AS branch_kota "
1092:         "FROM bank_accounts ba "
1093:         "JOIN branches b ON b.branch_id = ba.branch_id "
1094:         "WHERE ba.id = ? AND ba.branch_id = ?",
1095:         (account_id, branch_id),
1096:     ).fetchone()
1097:     if not account:
1098:         raise LookupError("Rekening bank tidak ditemukan pada cabang aktif")
1099: 
1100:     # 1. Cek apakah sudah FINALIZED
1101:     hdr = c.execute(
1102:         "SELECT * FROM bank_reconciliation_header WHERE account_id = ? AND periode = ? AND branch_id = ?",
1103:         (account_id, period, branch_id),
1104:     ).fetchone()
1105: 
1106:     lines: list[dict[str, Any]] = []
1107: 
1108:     if hdr:
1109:         status = hdr["status"]
1110:         bank_opening = int(hdr["bank_opening_balance"])
1111:         bank_closing = int(hdr["bank_closing_balance"])
1112:         book_opening = int(hdr["book_opening_balance"])
1113:         book_closing = int(hdr["book_closing_balance"])
1114:         bank_timing_in = int(hdr["bank_timing_in"])
1115:         bank_timing_out = int(hdr["bank_timing_out"])
1116:         book_timing_in = int(hdr["book_timing_in"])
1117:         book_timing_out = int(hdr["book_timing_out"])
1118:         adjusted_bank = int(hdr["adjusted_bank_balance"])
1119:         adjusted_book = int(hdr["adjusted_book_balance"])
1120:         difference = int(hdr["difference"])
1121:         notes = hdr["notes"] or ""
1122:         prepared_by = hdr["prepared_by"] or ""
1123:         approved_by = hdr["approved_by"] or ""
1124: 
1125:         raw_lines = c.execute(
1126:             "SELECT * FROM bank_reconciliation_lines WHERE link_02 = ? AND branch_id = ? ORDER BY tanggal, kode",
1127:             (hdr["kode"], branch_id),
1128:         ).fetchall()
1129: 
1130:         for idx, rl in enumerate(raw_lines, start=1):
1131:             is_rec = int(rl["is_reconciled"]) == 1
1132:             if is_rec:
1133:                 line_type = "MATCHED"
1134:             elif rl["bsl_statement_index_id"]:
1135:                 line_type = "BANK_TIMING"
1136:             else:
1137:                 line_type = "BOOK_TIMING"
1138: 
1139:             nominal_sen = int(rl["nominal"])
1140:             j_date = None
1141:             j_desc = None
1142:             j_modul = None
1143:             contra_coa = ""
1144:             contra_nama = ""
1145: 
1146:             if rl["matched_journal_kode"]:
1147:                 j_info = c.execute(
1148:                     "SELECT jh.tanggal, jh.modul, COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan "
1149:                     "FROM journal_header jh JOIN journal_lines jl ON jl.header_kode = jh.kode "
1150:                     "WHERE jh.kode = ? AND jl.id = ? AND jh.branch_id = ?",
1151:                     (rl["matched_journal_kode"], rl["matched_journal_line_id"], branch_id),
1152:                 ).fetchone()
1153:                 if j_info:
1154:                     j_date = j_info["tanggal"]
1155:                     j_desc = j_info["keterangan"]
1156:                     j_modul = j_info["modul"]
1157:                 contra_coa, contra_nama = _find_contra_coa(c, rl["matched_journal_kode"], account["coa_kode"], branch_id)
1158: 
1159:             lines.append({
1160:                 "id": idx,
1161:                 "line_type": line_type,
1162:                 "tanggal": rl["tanggal"],
1163:                 "tipe_mutasi": rl["tipe_mutasi"],
1164:                 "nominal_sen": nominal_sen,
1165:                 "nominal": float(from_sen(nominal_sen)),
1166:                 # Sisi Bank:
1167:                 "bank_statement_index_id": rl["bsl_statement_index_id"],
1168:                 "keterangan_bank": rl["keterangan_bank"] if line_type != "BOOK_TIMING" else "",
1169:                 "nominal_bank_sen": nominal_sen if line_type != "BOOK_TIMING" else None,
1170:                 "nominal_bank": float(from_sen(nominal_sen)) if line_type != "BOOK_TIMING" else None,
1171:                 # Sisi Buku / Jurnal GL:
1172:                 "matched_journal_kode": rl["matched_journal_kode"],
1173:                 "matched_journal_line_id": rl["matched_journal_line_id"],
1174:                 "journal_tanggal": j_date,
1175:                 "journal_keterangan": j_desc,
1176:                 "journal_modul": j_modul,
1177:                 "contra_coa_kode": contra_coa,
1178:                 "contra_coa_nama": contra_nama,
1179:                 "nominal_buku_sen": nominal_sen if line_type != "BANK_TIMING" else None,
1180:                 "nominal_buku": float(from_sen(nominal_sen)) if line_type != "BANK_TIMING" else None,
1181:             })
1182:     else:
1183:         # LIVE / IN_PROGRESS PREVIEW
1184:         status = "IN_PROGRESS"
1185:         notes = ""
1186:         prepared_by = ""
1187:         approved_by = ""
1188: 
1189:         statements = c.execute(
1190:             "SELECT index_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, "
1191:             "ref_module, ref_kode, link_02, created_at "
1192:             "FROM bank_statements WHERE account_id = ? AND branch_id = ? "
1193:             "AND tanggal >= ? AND tanggal < ? ORDER BY tanggal, created_at, index_id",
1194:             (account_id, branch_id, period_start, next_period_start),
1195:         ).fetchall()
1196: 
1197:         if statements:
1198:             first_st = statements[0]
1199:             last_st = statements[-1]
1200:             bank_opening = int(first_st["saldo_setelah"]) - (
1201:                 int(first_st["nominal"]) if first_st["arah"] == "CR" else -int(first_st["nominal"])
1202:             )
1203:             bank_closing = int(last_st["saldo_setelah"])
1204:         else:
1205:             bank_opening = 0
1206:             bank_closing = 0
1207: 
1208:         opening_row = c.execute(
1209:             "SELECT debit, kredit FROM saldo_awal WHERE branch_id = ? AND coa_kode = ? AND periode = ?",
1210:             (branch_id, account["coa_kode"], period[:4]),
1211:         ).fetchone()
1212:         book_opening = int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
1213: 
1214:         prior = c.execute(
1215:             "SELECT COALESCE(SUM(jl.debit-jl.kredit), 0) AS mutation "
1216:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1217:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1218:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1219:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1220:             "AND jh.tanggal >= ? AND jh.tanggal < ?",
1221:             (account["coa_kode"], branch_id, branch_id, f"{period[:4]}-01-01", period_start),
1222:         ).fetchone()
1223:         book_opening += int(prior["mutation"] or 0)
1224: 
1225:         book_rows = c.execute(
1226:             "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, jh.tanggal, jh.modul, "
1227:             "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan, jl.debit, jl.kredit "
1228:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1229:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1230:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1231:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1232:             "AND jh.tanggal >= ? AND jh.tanggal < ? "
1233:             "AND (jl.debit <> 0 OR jl.kredit <> 0) "
1234:             "ORDER BY jh.tanggal, jh.created_at, jh.kode, jl.id",
1235:             (account["coa_kode"], branch_id, branch_id, period_start, next_period_start),
1236:         ).fetchall()
1237:         book_closing = book_opening + sum(int(r["debit"]) - int(r["kredit"]) for r in book_rows)
1238: 
1239:         matched_book_keys: set[tuple[str, int]] = set()
1240:         line_counter = 0
1241: 
1242:         for st in statements:
1243:             line_counter += 1
1244:             resolved = _resolve_statement_journal_line(c, st, coa_kode=account["coa_kode"], branch_id=branch_id)
1245:             in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
1246:             line_type = "MATCHED" if in_period else "BANK_TIMING"
1247:             nominal_sen = int(st["nominal"])
1248:             tipe_mutasi = "IN" if st["arah"] == "CR" else "OUT"
1249: 
1250:             j_kode = None
1251:             j_line_id = None
1252:             j_date = None
1253:             j_desc = None
1254:             j_modul = None
1255:             contra_coa = ""
1256:             contra_nama = ""
1257: 
1258:             if in_period:
1259:                 j_kode = resolved["journal_kode"]
1260:                 j_line_id = int(resolved["journal_line_id"])
1261:                 j_date = resolved["tanggal"]
1262:                 j_desc = resolved["keterangan"]
1263:                 j_modul = resolved.get("modul", "")
1264:                 matched_book_keys.add((j_kode, j_line_id))
1265:                 contra_coa, contra_nama = _find_contra_coa(c, j_kode, account["coa_kode"], branch_id)
1266: 
1267:             lines.append({
1268:                 "id": line_counter,
1269:                 "line_type": line_type,
1270:                 "tanggal": st["tanggal"],
1271:                 "tipe_mutasi": tipe_mutasi,
1272:                 "nominal_sen": nominal_sen,
1273:                 "nominal": float(from_sen(nominal_sen)),
1274:                 # Sisi Bank:
1275:                 "bank_statement_index_id": st["index_id"],
1276:                 "keterangan_bank": st["keterangan"],
1277:                 "nominal_bank_sen": nominal_sen,
1278:                 "nominal_bank": float(from_sen(nominal_sen)),
1279:                 # Sisi Buku / Jurnal GL:
1280:                 "matched_journal_kode": j_kode,
1281:                 "matched_journal_line_id": j_line_id,
1282:                 "journal_tanggal": j_date,
1283:                 "journal_keterangan": j_desc,
1284:                 "journal_modul": j_modul,
1285:                 "contra_coa_kode": contra_coa,
1286:                 "contra_coa_nama": contra_nama,
1287:                 "nominal_buku_sen": nominal_sen if in_period else None,
1288:                 "nominal_buku": float(from_sen(nominal_sen)) if in_period else None,
1289:             })
1290: 
1291:         for br in book_rows:
1292:             key = (br["journal_kode"], int(br["journal_line_id"]))
1293:             if key in matched_book_keys:
1294:                 continue
1295:             line_counter += 1
1296:             debit = int(br["debit"])
1297:             credit = int(br["kredit"])
1298:             nominal_sen = debit or credit
1299:             tipe_mutasi = "IN" if debit else "OUT"
1300:             contra_coa, contra_nama = _find_contra_coa(c, br["journal_kode"], account["coa_kode"], branch_id)
1301: 
1302:             lines.append({
1303:                 "id": line_counter,
1304:                 "line_type": "BOOK_TIMING",
1305:                 "tanggal": br["tanggal"],
1306:                 "tipe_mutasi": tipe_mutasi,
1307:                 "nominal_sen": nominal_sen,
1308:                 "nominal": float(from_sen(nominal_sen)),
1309:                 # Sisi Bank:
1310:                 "bank_statement_index_id": None,
1311:                 "keterangan_bank": "",
1312:                 "nominal_bank_sen": None,
1313:                 "nominal_bank": None,
1314:                 # Sisi Buku / Jurnal GL:
1315:                 "matched_journal_kode": br["journal_kode"],
1316:                 "matched_journal_line_id": int(br["journal_line_id"]),
1317:                 "journal_tanggal": br["tanggal"],
1318:                 "journal_keterangan": br["keterangan"],
1319:                 "journal_modul": br.get("modul", ""),
1320:                 "contra_coa_kode": contra_coa,
1321:                 "contra_coa_nama": contra_nama,
1322:                 "nominal_buku_sen": nominal_sen,
1323:                 "nominal_buku": float(from_sen(nominal_sen)),
1324:             })
1325: 
1326:         def _calc_total(ltype: str, direction: str) -> int:
1327:             return sum(l["nominal_sen"] for l in lines if l["line_type"] == ltype and l["tipe_mutasi"] == direction)
1328: 
1329:         bank_timing_in = _calc_total("BANK_TIMING", "IN")
1330:         bank_timing_out = _calc_total("BANK_TIMING", "OUT")
1331:         book_timing_in = _calc_total("BOOK_TIMING", "IN")
1332:         book_timing_out = _calc_total("BOOK_TIMING", "OUT")
1333:         adjusted_bank = bank_closing + book_timing_in - book_timing_out
1334:         adjusted_book = book_closing + bank_timing_in - bank_timing_out
1335:         difference = adjusted_bank - adjusted_book
1336: 
1337:     matched_count = sum(1 for l in lines if l["line_type"] == "MATCHED")
1338:     bank_timing_count = sum(1 for l in lines if l["line_type"] == "BANK_TIMING")
1339:     book_timing_count = sum(1 for l in lines if l["line_type"] == "BOOK_TIMING")
1340: 
1341:     return {
1342:         "account_id": account["id"],
1343:         "account_kode": account["kode"],
1344:         "bank_nama": account["bank_nama"],
1345:         "no_rekening": account["no_rekening"],
1346:         "nama_rekening": account["nama_rekening"],
1347:         "coa_kode": account["coa_kode"],
1348:         "periode": period,
1349:         "period_start": period_start,
1350:         "period_end": period_end,
1351:         "status": status,
1352:         "notes": notes,
1353:         "prepared_by": prepared_by,
1354:         "approved_by": approved_by,
1355:         # Balances in Sen:
1356:         "bank_opening_balance_sen": bank_opening,
1357:         "bank_closing_balance_sen": bank_closing,
1358:         "book_opening_balance_sen": book_opening,
1359:         "book_closing_balance_sen": book_closing,
1360:         "bank_timing_in_sen": bank_timing_in,
1361:         "bank_timing_out_sen": bank_timing_out,
1362:         "book_timing_in_sen": book_timing_in,
1363:         "book_timing_out_sen": book_timing_out,
1364:         "adjusted_bank_balance_sen": adjusted_bank,
1365:         "adjusted_book_balance_sen": adjusted_book,
1366:         "difference_sen": difference,
1367:         # Balances in Rupiah:
1368:         "bank_opening_balance": float(from_sen(bank_opening)),
1369:         "bank_closing_balance": float(from_sen(bank_closing)),
1370:         "book_opening_balance": float(from_sen(book_opening)),
1371:         "book_closing_balance": float(from_sen(book_closing)),
1372:         "bank_timing_in": float(from_sen(bank_timing_in)),
1373:         "bank_timing_out": float(from_sen(bank_timing_out)),
1374:         "book_timing_in": float(from_sen(book_timing_in)),
1375:         "book_timing_out": float(from_sen(book_timing_out)),
1376:         "adjusted_bank_balance": float(from_sen(adjusted_bank)),
1377:         "adjusted_book_balance": float(from_sen(adjusted_book)),
1378:         "difference": float(from_sen(difference)),
1379:         # Counts:
1380:         "total_lines_count": len(lines),
1381:         "matched_count": matched_count,
1382:         "bank_timing_count": bank_timing_count,
1383:         "book_timing_count": book_timing_count,
1384:         "lines": lines,
1385:     }
```

**`banking/routes/bank_api_router.py:495-512`** (`[FULL FROZEN FILE]`):

```python
495: @router.get("/reconciliations/report")
496: def get_bank_reconciliation_report_endpoint(
497:     account_id: int,
498:     periode: str,
499:     user: dict = Depends(get_current_user),
500: ):
501:     """Menyajikan laporan rekonsiliasi bank komprehensif beserta pasangannya untuk tampilan preview layar."""
502:     with db() as c:
503:         branch_id = get_current_branch_id(c)
504:         try:
505:             report_data = get_reconciliation_report(
506:                 c, account_id=account_id, periode=periode, branch_id=branch_id
507:             )
508:         except ValueError as exc:
509:             raise HTTPException(400, str(exc)) from exc
510:         except LookupError as exc:
511:             raise HTTPException(404, str(exc)) from exc
512:     return {"status": "success", "data": report_data}
```

*(Catatan: tidak ada endpoint ekspor Excel/PDF khusus untuk `/reconciliations/report`; ekspor PDF resmi hanya ada pada snapshot terfinalisasi `/reconciliations/{kode}/statement-preview` & `statement-print` di `L534-582`, dan ekspor CSV pada Tab Laporan dilakukan di sisi Frontend `handleExportCsv`.)*

#### A.5.2. Frontend (`frontend-v2/src/api/bank_reconciliation.js`, `bank.js`, & `BankReconciliationPage.jsx`)

**`frontend-v2/src/api/bank_reconciliation.js:35-38`**:

```javascript
35: export const getReconciliationReport = ({ account_id, periode }) => {
36:   const q = new URLSearchParams({ account_id, periode }).toString();
37:   return GET(`/bank/reconciliations/report?${q}`);
38: };
```

**`frontend-v2/src/api/bank.js:1-40`** (lengkap; hanya berisi CRUD rekening & statement bank):

```javascript
1: import { GET, POST, PUT, DEL, uploadFile, downloadFile } from './client';
2: 
3: export const getBankAccounts       = (includeInactive = false) => GET(`/bank/accounts${includeInactive ? '?include_inactive=true' : ''}`);
4: export const createBankAccount     = (data)      => POST('/bank/accounts', data);
5: export const updateBankAccount     = (kode, data)=> PUT(`/bank/accounts/${kode}`, data);
6: export const deleteBankAccount     = (kode)      => DEL(`/bank/accounts/${kode}`);
7: export const reactivateBankAccount = (kode)      => PUT(`/bank/accounts/${kode}/reactivate`, {});
8: 
9: export const getBankImportLogs     = (accountId) => GET(accountId ? `/bank/import-logs?account_id=${accountId}` : '/bank/import-logs');
10: export const importBankCsv         = (kode, file) => uploadFile(`/bank/import-csv/${kode}`, file);
11: 
12: export const getBankStatements = (filters = {}) => {
13:   const params = new URLSearchParams();
14:   Object.entries(filters).forEach(([k, v]) => {
15:     if (v !== '' && v != null) params.append(k, v);
16:   });
17:   const qs = params.toString();
18:   return GET(`/bank/statements${qs ? '?' + qs : ''}`);
19: };
20: 
21: export const updateStatement = (id, data) => PUT(`/bank/statements/${id}`, data);
22: export const splitStatement  = (id, data) => POST(`/bank/statements/${id}/split`, data);
23: export const postStatements  = (ids)      => POST('/bank/statements/post', { ids });
24: export const recallStatements = (ids)     => POST('/bank/statements/recall', { ids });
25: 
26: /**
27:  * Export Data Penuh — download CSV dari backend.
28:  * Semua kolom teknis, semua status, tanpa limit.
29:  * Tujuan: transfer data / migrasi.
30:  */
31: export const printBankStatementReport = (params) => downloadFile(`/reports/pdf/bank-statement?` + new URLSearchParams(params), 'laporan-mutasi-bank.pdf');
32: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 31 / BUG M-2: Auth Bearer Download]
33: export const exportStatementsFull = (filters = {}) => {
34:   const params = new URLSearchParams();
35:   Object.entries(filters).forEach(([k, v]) => {
36:     if (v !== '' && v != null) params.append(k, v);
37:   });
38:   const qs = params.toString();
39:   return downloadFile(`/bank/statements/export-full${qs ? '?' + qs : ''}`, 'bank_statements_full.csv');
40: };
```

**`frontend-v2/src/pages/BankReconciliationPage.jsx`** (`[FULL FROZEN FILE]`):

1. State, Fetch, Filter, Kalkulasi Total, Ekspor CSV (`L108-113, L244-382`):

```jsx
108:   // ── State Laporan Rekonsiliasi (Preview Layar Dual-Ledger)
109:   const [reportData, setReportData]                     = useState(null);
110:   const [loadingReport, setLoadingReport]               = useState(false);
111:   const [reportStatusFilter, setReportStatusFilter]     = useState('ALL'); // 'ALL' | 'MATCHED' | 'BANK_TIMING' | 'BOOK_TIMING'
112:   const [reportArahFilter, setReportArahFilter]         = useState('ALL'); // 'ALL' | 'IN' | 'OUT'
113:   const [reportSearch, setReportSearch]                 = useState('');
```
```jsx
244:   // ── Muat Laporan Rekonsiliasi (Preview Layar Dual-Ledger)
245:   const loadReport = useCallback(async () => {
246:     if (!selectedAccountId || !periode) {
247:       setReportData(null);
248:       return;
249:     }
250:     setLoadingReport(true);
251:     try {
252:       const res = await getReconciliationReport({ account_id: selectedAccountId, periode });
253:       const data = res?.data || res || null;
254:       setReportData(data);
255:     } catch (err) {
256:       toast(err?.message || 'Gagal memuat laporan rekonsiliasi', 'error');
257:     } finally {
258:       setLoadingReport(false);
259:     }
260:   }, [selectedAccountId, periode, toast]);
261: 
262:   useEffect(() => {
263:     if (activeTab === 'REPORT') {
264:       const timer = window.setTimeout(loadReport, 0);
265:       return () => window.clearTimeout(timer);
266:     }
267:   }, [activeTab, selectedAccountId, periode, loadReport]);
268: 
269:   const filteredReportLines = useMemo(() => {
270:     if (!reportData?.lines) return [];
271:     const q = reportSearch.trim().toLowerCase();
272:     return reportData.lines.filter((item) => {
273:       // Filter status
274:       if (reportStatusFilter === 'MATCHED' && item.line_type !== 'MATCHED') return false;
275:       if (reportStatusFilter === 'BANK_TIMING' && item.line_type !== 'BANK_TIMING') return false;
276:       if (reportStatusFilter === 'BOOK_TIMING' && item.line_type !== 'BOOK_TIMING') return false;
277: 
278:       // Filter arah
279:       if (reportArahFilter === 'IN') {
280:         const isBankIn = item.bank_arah === 'CR' || (item.bank_masuk && item.bank_masuk > 0);
281:         const isBookIn = item.gl_debet && item.gl_debet > 0;
282:         if (!isBankIn && !isBookIn) return false;
283:       } else if (reportArahFilter === 'OUT') {
284:         const isBankOut = item.bank_arah === 'DB' || (item.bank_keluar && item.bank_keluar > 0);
285:         const isBookOut = item.gl_kredit && item.gl_kredit > 0;
286:         if (!isBankOut && !isBookOut) return false;
287:       }
288: 
289:       // Filter search
290:       if (q) {
291:         const bankText = `${item.bank_keterangan || ''} ${item.bank_ref || ''} ${item.bank_tanggal || ''}`.toLowerCase();
292:         const glText = `${item.gl_journal_kode || ''} ${item.gl_keterangan || ''} ${item.gl_contra_coa || ''} ${item.gl_modul || ''} ${item.gl_tanggal || ''}`.toLowerCase();
293:         if (!bankText.includes(q) && !glText.includes(q)) return false;
294:       }
295: 
296:       return true;
297:     });
298:   }, [reportData, reportStatusFilter, reportArahFilter, reportSearch]);
299: 
300:   const reportTotals = useMemo(() => {
301:     let bankMasuk = 0;
302:     let bankKeluar = 0;
303:     let glDebet = 0;
304:     let glKredit = 0;
305: 
306:     for (const line of filteredReportLines) {
307:       if (line.bank_masuk) bankMasuk += Number(line.bank_masuk || 0);
308:       if (line.bank_keluar) bankKeluar += Number(line.bank_keluar || 0);
309:       if (line.gl_debet) glDebet += Number(line.gl_debet || 0);
310:       if (line.gl_kredit) glKredit += Number(line.gl_kredit || 0);
311:     }
312: 
313:     return { bankMasuk, bankKeluar, glDebet, glKredit };
314:   }, [filteredReportLines]);
315: 
316:   const handleExportCsv = () => {
317:     if (!filteredReportLines || filteredReportLines.length === 0) {
318:       toast('Tidak ada baris data laporan untuk diekspor', 'warning');
319:       return;
320:     }
321: 
322:     const headers = [
323:       'No',
324:       'Status Hubungan',
325:       'Tgl Bank',
326:       'Ref Bank',
327:       'Keterangan Bank',
328:       'Masuk Bank (Rp)',
329:       'Keluar Bank (Rp)',
330:       'No Jurnal GL',
331:       'Tgl GL',
332:       'Modul GL',
333:       'Keterangan GL',
334:       'Akun Lawan (Contra COA)',
335:       'Debet GL (Rp)',
336:       'Kredit GL (Rp)',
337:     ];
338: 
339:     const escapeCsv = (val) => {
340:       const s = String(val ?? '');
341:       if (s.includes(',') || s.includes('"') || s.includes('\n')) {
342:         return `"${s.replace(/"/g, '""')}"`;
343:       }
344:       return s;
345:     };
346: 
347:     const rows = filteredReportLines.map((row, idx) => {
348:       let statusText = 'Cocok';
349:       if (row.line_type === 'BANK_TIMING') statusText = 'Di Bank Saja (Belum di GL)';
350:       else if (row.line_type === 'BOOK_TIMING') statusText = 'Di Buku Saja (Belum di Bank)';
351: 
352:       return [
353:         idx + 1,
354:         escapeCsv(statusText),
355:         escapeCsv(row.bank_tanggal || ''),
356:         escapeCsv(row.bank_ref || ''),
357:         escapeCsv(row.bank_keterangan || ''),
358:         row.bank_masuk || 0,
359:         row.bank_keluar || 0,
360:         escapeCsv(row.gl_journal_kode || ''),
361:         escapeCsv(row.gl_tanggal || ''),
362:         escapeCsv(row.gl_modul || ''),
363:         escapeCsv(row.gl_keterangan || ''),
364:         escapeCsv(row.gl_contra_coa || ''),
365:         row.gl_debet || 0,
366:         row.gl_kredit || 0,
367:       ].join(',');
368:     });
369: 
370:     const csvContent = '\uFEFF' + [headers.join(','), ...rows].join('\r\n');
371:     const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
372:     const url = URL.createObjectURL(blob);
373:     const link = document.createElement('a');
374:     const bankClean = (selectedAccount?.bank_nama || 'Bank').replace(/[^a-zA-Z0-9]/g, '_');
375:     link.href = url;
376:     link.setAttribute('download', `Laporan_Rekonsiliasi_${bankClean}_${periode}.csv`);
377:     document.body.appendChild(link);
378:     link.click();
379:     document.body.removeChild(link);
380:     URL.revokeObjectURL(url);
381:     toast('Laporan CSV berhasil diunduh', 'success');
382:   };
```

2. Render Tab `REPORT` (`L1340-1855`):

```jsx
1340:       {/* ── TAB 2: LAPORAN REKONSILIASI BANK (PREVIEW LAYAR DUAL-LEDGER) ── */}
1341:       {activeTab === 'REPORT' && (
1342:         <div className="space-y-4">
1343:           {/* ── Print-Only Header (Muncul Saat Cetak via Browser window.print) ── */}
1344:           <div className="print-only border-b-2 border-gray-800 pb-4 mb-4">
1345:             <div className="flex justify-between items-start">
1346:               <div>
1347:                 <div className="text-[10px] font-bold tracking-widest uppercase text-gray-600">
1348:                   PT CEPLOK &middot; SISTEM INFORMASI AKUNTANSI ERP
1349:                 </div>
1350:                 <h1 className="text-xl font-extrabold uppercase tracking-wide mt-1">
1351:                   Laporan Rekonsiliasi Bank
1352:                 </h1>
1353:                 <div className="text-xs text-gray-600">
1354:                   Dual-Ledger Paired Statement (Rekening Koran Bank vs Buku Besar GL)
1355:                 </div>
1356:               </div>
1357:               <div className="text-right text-xs">
1358:                 <div><span className="font-bold">Periode:</span> {periode}</div>
1359:                 <div>
1360:                   <span className="font-bold">Status:</span>{' '}
1361:                   {reportData?.summary?.status === 'FINALIZED' ? 'DIFINALISASI (SNAPSHOT)' : 'DALAM PROSES (LIVE DRAFT)'}
1362:                 </div>
1363:                 <div><span className="font-bold">Dicetak:</span> {new Date().toLocaleString('id-ID')}</div>
1364:               </div>
1365:             </div>
1366:             <div className="mt-3 grid grid-cols-2 gap-2 text-xs pt-2 border-t border-gray-300">
1367:               <div>
1368:                 <span className="font-bold">Rekening Bank:</span> {selectedAccount ? formatAccountLabel(selectedAccount) : '-'}
1369:               </div>
1370:               <div className="text-right">
1371:                 <span className="font-bold">COA Buku Besar:</span> <span className="font-mono">{selectedAccount?.coa_kode || '-'}</span>
1372:               </div>
1373:             </div>
1374:           </div>
1375: 
1376:           {/* ── Action & Subtitle Bar (no-print) ── */}
1377:           <div className="flex flex-wrap items-center justify-between gap-3 no-print">
1378:             <div>
1379:               <div className="flex items-center gap-2 flex-wrap">
1380:                 <span className="text-lg font-bold">
1381:                   {selectedAccount ? formatAccountLabel(selectedAccount) : 'Pilih Rekening Bank'}
1382:                 </span>
1383:                 {reportData?.summary?.status === 'FINALIZED' ? (
1384:                   <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800 border border-emerald-300">
1385:                     Difinalisasi (Snapshot Terkunci)
1386:                   </span>
1387:                 ) : (
1388:                   <span className="rounded-full bg-blue-100 px-2.5 py-0.5 text-xs font-semibold text-blue-800 border border-blue-300">
1389:                     Dalam Proses (Live Preview)
1390:                   </span>
1391:                 )}
1392:               </div>
1393:               <div className="text-xs text-[var(--color-muted)] mt-0.5">
1394:                 Periode Statement: <span className="font-semibold">{periode}</span> &middot; COA Bank: <span className="font-mono">{selectedAccount?.coa_kode || '-'}</span>
1395:               </div>
1396:             </div>
1397: 
1398:             <div className="flex flex-wrap items-center gap-2">
1399:               <Button
1400:                 variant="secondary"
1401:                 onClick={handleExportCsv}
1402:                 disabled={!filteredReportLines || filteredReportLines.length === 0}
1403:               >
1404:                 Ekspor CSV
1405:               </Button>
1406:               <Button
1407:                 variant="secondary"
1408:                 onClick={() => window.print()}
1409:                 disabled={!reportData}
1410:               >
1411:                 Cetak Layar (Print)
1412:               </Button>
1413:               <Button
1414:                 variant="primary"
1415:                 onClick={() => setActiveTab('WORKFLOW')}
1416:               >
1417:                 Kembali ke Alur Pencocokan
1418:               </Button>
1419:             </div>
1420:           </div>
1421: 
1422:           {/* ── Filter Controls Bar (no-print) ── */}
1423:           <Card padding="sm" className="no-print">
1424:             <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
1425:               {/* Filter 1: Rekening Bank */}
1426:               <label className="text-xs font-medium text-[var(--color-text)]">
1427:                 Rekening Bank
1428:                 <select
1429:                   value={selectedAccountId}
1430:                   onChange={(e) => setSelectedAccountId(e.target.value)}
1431:                   disabled={loadingAccounts || accounts.length === 0}
1432:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1433:                 >
1434:                   {accounts.map((acc) => (
1435:                     <option key={acc.id} value={acc.id}>{formatAccountLabel(acc)}</option>
1436:                   ))}
1437:                 </select>
1438:               </label>
1439: 
1440:               {/* Filter 2: Periode Bulan */}
1441:               <label className="text-xs font-medium text-[var(--color-text)]">
1442:                 Periode Statement
1443:                 <input
1444:                   type="month"
1445:                   value={periode}
1446:                   onChange={(e) => setPeriode(e.target.value)}
1447:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1448:                 />
1449:               </label>
1450: 
1451:               {/* Filter 3: Status Hubungan Pasangan */}
1452:               <label className="text-xs font-medium text-[var(--color-text)]">
1453:                 Status Hubungan Pasangan
1454:                 <select
1455:                   value={reportStatusFilter}
1456:                   onChange={(e) => setReportStatusFilter(e.target.value)}
1457:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1458:                 >
1459:                   <option value="ALL">Semua ({reportData?.lines?.length || 0})</option>
1460:                   <option value="MATCHED">Cocok / Berpasangan ({reportData?.summary?.counts?.matched_pairs_count || 0})</option>
1461:                   <option value="BANK_TIMING">Di Bank Saja ({reportData?.summary?.counts?.unmatched_bank_count || 0})</option>
1462:                   <option value="BOOK_TIMING">Di Buku Saja ({reportData?.summary?.counts?.unmatched_book_count || 0})</option>
1463:                 </select>
1464:               </label>
1465: 
1466:               {/* Filter 4: Arah Mutasi */}
1467:               <label className="text-xs font-medium text-[var(--color-text)]">
1468:                 Arah Mutasi
1469:                 <select
1470:                   value={reportArahFilter}
1471:                   onChange={(e) => setReportArahFilter(e.target.value)}
1472:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1473:                 >
1474:                   <option value="ALL">Semua Arah</option>
1475:                   <option value="IN">Masuk / Penerimaan</option>
1476:                   <option value="OUT">Keluar / Pengeluaran</option>
1477:                 </select>
1478:               </label>
1479: 
1480:               {/* Filter 5: Pencarian Teks */}
1481:               <label className="text-xs font-medium text-[var(--color-text)]">
1482:                 Pencarian Teks Cepat
1483:                 <input
1484:                   type="text"
1485:                   value={reportSearch}
1486:                   onChange={(e) => setReportSearch(e.target.value)}
1487:                   placeholder="Keterangan, ref, jurnal, akun..."
1488:                   className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
1489:                 />
1490:               </label>
1491:             </div>
1492:           </Card>
1493: 
1494:           {/* ── Main Report Content ── */}
1495:           {loadingReport ? (
1496:             <Card padding="sm">
1497:               <div className="py-16 text-center text-sm text-[var(--color-muted)]">
1498:                 <div className="inline-block animate-spin text-2xl mb-2">↻</div>
1499:                 <div>Memuat laporan rekonsiliasi bank beserta pasangan transaksinya…</div>
1500:               </div>
1501:             </Card>
1502:           ) : !reportData ? (
1503:             <Card padding="sm">
1504:               <div className="py-16 text-center text-sm text-[var(--color-muted)]">
1505:                 Pilih rekening bank dan periode untuk menampilkan laporan rekonsiliasi.
1506:               </div>
1507:             </Card>
1508:           ) : (
1509:             <>
1510:               {/* ── 4 Executive Financial Summary Cards ── */}
1511:               <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
1512:                 {/* Card 1: Rekening Koran Bank */}
1513:                 <div className="rounded-lg border border-blue-200 bg-blue-50/50 p-3.5 dark:border-blue-900/50 dark:bg-blue-950/20">
1514:                   <div className="text-[11px] font-bold uppercase tracking-wider text-blue-700 dark:text-blue-400">
1515:                     1. Rekening Koran Bank
1516:                   </div>
1517:                   <div className="mt-2 space-y-1 text-xs">
1518:                     <div className="flex justify-between">
1519:                       <span className="text-[var(--color-muted)]">Saldo Awal Bank:</span>
1520:                       <span className="font-mono-num font-medium">{formatRp(reportData.summary.bank_opening_balance)}</span>
1521:                     </div>
1522:                     <div className="flex justify-between text-emerald-700 dark:text-emerald-400">
1523:                       <span>Total Masuk (+):</span>
1524:                       <span className="font-mono-num font-medium">{formatRp(reportData.summary.bank_total_cr)}</span>
1525:                     </div>
1526:                     <div className="flex justify-between text-red-700 dark:text-red-400">
1527:                       <span>Total Keluar (-):</span>
1528:                       <span className="font-mono-num font-medium">{formatRp(reportData.summary.bank_total_db)}</span>
1529:                     </div>
1530:                     <div className="pt-1.5 border-t border-blue-200 dark:border-blue-900/50 flex justify-between font-bold">
1531:                       <span>Saldo Akhir Bank:</span>
1532:                       <span className="font-mono-num text-sm">{formatRp(reportData.summary.bank_closing_balance)}</span>
1533:                     </div>
1534:                   </div>
1535:                 </div>
1536: 
1537:                 {/* Card 2: Buku Besar GL */}
1538:                 <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3.5 dark:border-emerald-900/50 dark:bg-emerald-950/20">
1539:                   <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
1540:                     2. Buku Besar GL (Cash/Bank)
1541:                   </div>
1542:                   <div className="mt-2 space-y-1 text-xs">
1543:                     <div className="flex justify-between">
1544:                       <span className="text-[var(--color-muted)]">Saldo Awal Buku:</span>
1545:                       <span className="font-mono-num font-medium">{formatRp(reportData.summary.book_opening_balance)}</span>
1546:                     </div>
1547:                     <div className="flex justify-between text-emerald-700 dark:text-emerald-400">
1548:                       <span>Total Debet (+):</span>
1549:                       <span className="font-mono-num font-medium">{formatRp(reportData.summary.book_total_dr)}</span>
1550:                     </div>
1551:                     <div className="flex justify-between text-red-700 dark:text-red-400">
1552:                       <span>Total Kredit (-):</span>
1553:                       <span className="font-mono-num font-medium">{formatRp(reportData.summary.book_total_cr)}</span>
1554:                     </div>
1555:                     <div className="pt-1.5 border-t border-emerald-200 dark:border-emerald-900/50 flex justify-between font-bold">
1556:                       <span>Saldo Akhir Buku:</span>
1557:                       <span className="font-mono-num text-sm">{formatRp(reportData.summary.book_closing_balance)}</span>
1558:                     </div>
1559:                   </div>
1560:                 </div>
1561: 
1562:                 {/* Card 3: Penyesuaian Timing Differences */}
1563:                 <div className="rounded-lg border border-indigo-200 bg-indigo-50/50 p-3.5 dark:border-indigo-900/50 dark:bg-indigo-950/20">
1564:                   <div className="text-[11px] font-bold uppercase tracking-wider text-indigo-700 dark:text-indigo-400">
1565:                     3. Penyesuaian (Timing Differences)
1566:                   </div>
1567:                   <div className="mt-2 space-y-1 text-xs">
1568:                     <div className="flex justify-between">
1569:                       <span className="text-[var(--color-muted)]">Bank Disesuaikan:</span>
1570:                       <span className="font-mono-num font-semibold">{formatRp(reportData.summary.adjusted_bank_balance)}</span>
1571:                     </div>
1572:                     <div className="flex justify-between">
1573:                       <span className="text-[var(--color-muted)]">Buku Disesuaikan:</span>
1574:                       <span className="font-mono-num font-semibold">{formatRp(reportData.summary.adjusted_book_balance)}</span>
1575:                     </div>
1576:                     <div className="pt-1.5 border-t border-indigo-200 dark:border-indigo-900/50 text-[11px] text-[var(--color-muted)] space-y-0.5">
1577:                       <div>Di Bank Belum GL: <span className="font-semibold text-amber-700">{reportData.summary.counts.unmatched_bank_count} entri</span></div>
1578:                       <div>Di GL Belum Bank: <span className="font-semibold text-indigo-700">{reportData.summary.counts.unmatched_book_count} entri</span></div>
1579:                     </div>
1580:                   </div>
1581:                 </div>
1582: 
1583:                 {/* Card 4: Status Integritas & Selisih */}
1584:                 <div className={`rounded-lg border p-3.5 ${
1585:                   Number(reportData.summary.difference) === 0
1586:                     ? 'border-emerald-300 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950/30'
1587:                     : 'border-amber-300 bg-amber-50 dark:border-amber-800 dark:bg-amber-950/30'
1588:                 }`}>
1589:                   <div className="text-[11px] font-bold uppercase tracking-wider flex items-center justify-between">
1590:                     <span className={Number(reportData.summary.difference) === 0 ? 'text-emerald-800 dark:text-emerald-400' : 'text-amber-800 dark:text-amber-400'}>
1591:                       4. Status Integritas
1592:                     </span>
1593:                     <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
1594:                       Number(reportData.summary.difference) === 0 ? 'bg-emerald-200 text-emerald-900' : 'bg-amber-200 text-amber-900'
1595:                     }`}>
1596:                       {Number(reportData.summary.difference) === 0 ? 'COCOK (BALANCED)' : 'TERDAPAT SELISIH'}
1597:                     </span>
1598:                   </div>
1599:                   <div className="mt-2">
1600:                     <div className="text-[11px] text-[var(--color-muted)]">Selisih Rekonsiliasi:</div>
1601:                     <div className={`text-xl font-mono-num font-extrabold mt-0.5 ${
1602:                       Number(reportData.summary.difference) === 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-amber-700 dark:text-amber-400'
1603:                     }`}>
1604:                       {formatRp(reportData.summary.difference)}
1605:                     </div>
1606:                     <div className="mt-2 text-xs text-[var(--color-muted)] pt-1.5 border-t border-[var(--color-border)]">
1607:                       <span className="font-semibold text-emerald-700 dark:text-emerald-400">{reportData.summary.counts.matched_pairs_count}</span> pasang cocok dari {reportData.summary.counts.total_bank_statements} mutasi bank.
1608:                     </div>
1609:                   </div>
1610:                 </div>
1611:               </div>
1612: 
1613:               {/* ── Dual-Ledger Paired Comparison Table ── */}
1614:               <Card padding="none" className="overflow-hidden border border-[var(--color-border)]">
1615:                 <div className="p-3 border-b border-[var(--color-border)] flex flex-wrap items-center justify-between gap-2 bg-[var(--color-bg)]">
1616:                   <div className="text-sm font-semibold flex items-center gap-2">
1617:                     <span>Rincian Komparasi Dua Sisi (Rekening Koran vs Buku Besar GL)</span>
1618:                     <span className="text-xs font-normal text-[var(--color-muted)]">
1619:                       — Menampilkan {filteredReportLines.length} baris data
1620:                     </span>
1621:                   </div>
1622:                   {reportSearch && (
1623:                     <span className="text-xs text-[var(--color-muted)]">
1624:                       Filter pencarian: "{reportSearch}"
1625:                     </span>
1626:                   )}
1627:                 </div>
1628: 
1629:                 <div className="overflow-x-auto">
1630:                   <table className="w-full text-left text-xs border-collapse">
1631:                     {/* Grouped Headers */}
1632:                     <thead>
1633:                       <tr className="border-b border-[var(--color-border)] text-[11px] uppercase tracking-wider font-bold">
1634:                         <th colSpan={5} className="bg-blue-100/70 dark:bg-blue-950/40 text-blue-900 dark:text-blue-300 px-3 py-2 text-center border-r border-[var(--color-border)]">
1635:                           Sisi Rekening Koran Bank
1636:                         </th>
1637:                         <th className="bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 px-3 py-2 text-center border-r border-[var(--color-border)]">
1638:                           Status Pasangan
1639:                         </th>
1640:                         <th colSpan={6} className="bg-emerald-100/70 dark:bg-emerald-950/40 text-emerald-900 dark:text-emerald-300 px-3 py-2 text-center">
1641:                           Sisi Jurnal Buku Besar GL
1642:                         </th>
1643:                       </tr>
1644:                       <tr className="border-b border-[var(--color-border)] bg-[var(--color-bg)] font-semibold text-[11px] text-[var(--color-muted)]">
1645:                         {/* Bank cols */}
1646:                         <th className="px-3 py-2 whitespace-nowrap">Tanggal</th>
1647:                         <th className="px-3 py-2 whitespace-nowrap">No Ref</th>
1648:                         <th className="px-3 py-2 min-w-[180px]">Keterangan Bank</th>
1649:                         <th className="px-3 py-2 text-right whitespace-nowrap">Masuk (Rp)</th>
1650:                         <th className="px-3 py-2 text-right whitespace-nowrap border-r border-[var(--color-border)]">Keluar (Rp)</th>
1651: 
1652:                         {/* Status col */}
1653:                         <th className="px-3 py-2 text-center whitespace-nowrap border-r border-[var(--color-border)]">Hubungan</th>
1654: 
1655:                         {/* GL cols */}
1656:                         <th className="px-3 py-2 whitespace-nowrap">No Jurnal</th>
1657:                         <th className="px-3 py-2 whitespace-nowrap">Tanggal</th>
1658:                         <th className="px-3 py-2 min-w-[180px]">Keterangan Jurnal GL</th>
1659:                         <th className="px-3 py-2 min-w-[150px]">Akun Lawan (Contra)</th>
1660:                         <th className="px-3 py-2 text-right whitespace-nowrap">Debet (Rp)</th>
1661:                         <th className="px-3 py-2 text-right whitespace-nowrap">Kredit (Rp)</th>
1662:                       </tr>
1663:                     </thead>
1664:                     <tbody className="divide-y divide-[var(--color-border)]">
1665:                       {filteredReportLines.length === 0 ? (
1666:                         <tr>
1667:                           <td colSpan={12} className="py-12 text-center text-sm text-[var(--color-muted)]">
1668:                             Tidak ada baris data yang cocok dengan kriteria filter.
1669:                           </td>
1670:                         </tr>
1671:                       ) : (
1672:                         filteredReportLines.map((row, idx) => {
1673:                           const isMatched = row.line_type === 'MATCHED';
1674:                           const isBankTiming = row.line_type === 'BANK_TIMING';
1675:                           const isBookTiming = row.line_type === 'BOOK_TIMING';
1676:                           const modInfo = row.gl_modul ? getModuleInfo(row.gl_modul) : null;
1677: 
1678:                           return (
1679:                             <tr
1680:                               key={row.reconciliation_line_id || `${row.line_type}_${idx}`}
1681:                               className={`hover:bg-[var(--color-bg)]/80 transition-colors ${
1682:                                 isBankTiming
1683:                                   ? 'bg-amber-50/20'
1684:                                   : isBookTiming
1685:                                   ? 'bg-indigo-50/20'
1686:                                   : ''
1687:                               }`}
1688:                             >
1689:                               {/* Bank: Tanggal */}
1690:                               <td className="px-3 py-2.5 whitespace-nowrap">
1691:                                 {isBookTiming ? (
1692:                                   <span className="text-[var(--color-muted)] italic">-</span>
1693:                                 ) : (
1694:                                   <span className="font-mono text-[11px]">{formatDate(row.bank_tanggal)}</span>
1695:                                 )}
1696:                               </td>
1697: 
1698:                               {/* Bank: Ref */}
1699:                               <td className="px-3 py-2.5 whitespace-nowrap">
1700:                                 {isBookTiming ? (
1701:                                   <span className="text-[var(--color-muted)] italic">-</span>
1702:                                 ) : (
1703:                                   <span className="font-mono text-[11px] text-[var(--color-muted)]">{row.bank_ref || '-'}</span>
1704:                                 )}
1705:                               </td>
1706: 
1707:                               {/* Bank: Keterangan */}
1708:                               <td className="px-3 py-2.5">
1709:                                 {isBookTiming ? (
1710:                                   <span className="text-[var(--color-muted)] italic text-[11px]">(Belum tercatat di rekening koran bank)</span>
1711:                                 ) : (
1712:                                   <span className="font-medium text-[var(--color-text)]">{row.bank_keterangan}</span>
1713:                                 )}
1714:                               </td>
1715: 
1716:                               {/* Bank: Masuk */}
1717:                               <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
1718:                                 {row.bank_masuk > 0 ? (
1719:                                   <span className="font-semibold text-emerald-700 dark:text-emerald-400">{formatRp(row.bank_masuk)}</span>
1720:                                 ) : (
1721:                                   <span className="text-[var(--color-muted)]">-</span>
1722:                                 )}
1723:                               </td>
1724: 
1725:                               {/* Bank: Keluar */}
1726:                               <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num border-r border-[var(--color-border)]">
1727:                                 {row.bank_keluar > 0 ? (
1728:                                   <span className="font-semibold text-red-700 dark:text-red-400">{formatRp(row.bank_keluar)}</span>
1729:                                 ) : (
1730:                                   <span className="text-[var(--color-muted)]">-</span>
1731:                                 )}
1732:                               </td>
1733: 
1734:                               {/* Status Column */}
1735:                               <td className="px-3 py-2.5 text-center whitespace-nowrap border-r border-[var(--color-border)]">
1736:                                 {isMatched && (
1737:                                   <span className="inline-flex items-center gap-1 rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
1738:                                     ✓ Cocok
1739:                                   </span>
1740:                                 )}
1741:                                 {isBankTiming && (
1742:                                   <span className="inline-flex items-center rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800 dark:bg-amber-950/50 dark:text-amber-300" title="Mutasi bank belum dibukukan ke jurnal GL">
1743:                                     Di Bank Saja
1744:                                   </span>
1745:                                 )}
1746:                                 {isBookTiming && (
1747:                                   <span className="inline-flex items-center rounded bg-indigo-100 px-2 py-0.5 text-[11px] font-semibold text-indigo-800 dark:bg-indigo-950/50 dark:text-indigo-300" title="Jurnal GL belum muncul di rekening koran bank">
1748:                                     Di Buku Saja
1749:                                   </span>
1750:                                 )}
1751:                               </td>
1752: 
1753:                               {/* GL: No Jurnal & Modul */}
1754:                               <td className="px-3 py-2.5 whitespace-nowrap">
1755:                                 {isBankTiming ? (
1756:                                   <span className="text-[var(--color-muted)] italic">-</span>
1757:                                 ) : (
1758:                                   <div className="flex items-center gap-1.5">
1759:                                     <span className="font-mono font-semibold text-[11px] text-[var(--color-text)]">
1760:                                       {row.gl_journal_kode}
1761:                                     </span>
1762:                                     {modInfo && (
1763:                                       <span className={`text-[10px] px-1 py-0.2 rounded border ${modInfo.badgeColor}`}>
1764:                                         {modInfo.label.replace('Otomatis: ', '').replace('Manual: ', '')}
1765:                                       </span>
1766:                                     )}
1767:                                   </div>
1768:                                 )}
1769:                               </td>
1770: 
1771:                               {/* GL: Tanggal */}
1772:                               <td className="px-3 py-2.5 whitespace-nowrap">
1773:                                 {isBankTiming ? (
1774:                                   <span className="text-[var(--color-muted)] italic">-</span>
1775:                                 ) : (
1776:                                   <span className="font-mono text-[11px]">{formatDate(row.gl_tanggal)}</span>
1777:                                 )}
1778:                               </td>
1779: 
1780:                               {/* GL: Keterangan */}
1781:                               <td className="px-3 py-2.5">
1782:                                 {isBankTiming ? (
1783:                                   <span className="text-[var(--color-muted)] italic text-[11px]">(Belum dijurnal di Buku Besar)</span>
1784:                                 ) : (
1785:                                   <span className="text-[var(--color-text)]">{row.gl_keterangan || '-'}</span>
1786:                                 )}
1787:                               </td>
1788: 
1789:                               {/* GL: Akun Lawan (Contra COA) */}
1790:                               <td className="px-3 py-2.5">
1791:                                 {isBankTiming ? (
1792:                                   <span className="text-[var(--color-muted)] italic">-</span>
1793:                                 ) : (
1794:                                   <span className="font-medium text-blue-700 dark:text-blue-300 text-[11px]">
1795:                                     {row.gl_contra_coa || '-'}
1796:                                   </span>
1797:                                 )}
1798:                               </td>
1799: 
1800:                               {/* GL: Debet */}
1801:                               <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
1802:                                 {row.gl_debet > 0 ? (
1803:                                   <span className="font-semibold text-emerald-700 dark:text-emerald-400">{formatRp(row.gl_debet)}</span>
1804:                                 ) : (
1805:                                   <span className="text-[var(--color-muted)]">-</span>
1806:                                 )}
1807:                               </td>
1808: 
1809:                               {/* GL: Kredit */}
1810:                               <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
1811:                                 {row.gl_kredit > 0 ? (
1812:                                   <span className="font-semibold text-red-700 dark:text-red-400">{formatRp(row.gl_kredit)}</span>
1813:                                 ) : (
1814:                                   <span className="text-[var(--color-muted)]">-</span>
1815:                                 )}
1816:                               </td>
1817:                             </tr>
1818:                           );
1819:                         })
1820:                       )}
1821:                     </tbody>
1822: 
1823:                     {/* Table Footer with Totals */}
1824:                     {filteredReportLines.length > 0 && (
1825:                       <tfoot>
1826:                         <tr className="border-t-2 border-[var(--color-border)] bg-[var(--color-bg)] font-bold text-xs">
1827:                           <td colSpan={3} className="px-3 py-2.5 text-right uppercase tracking-wider text-[var(--color-muted)]">
1828:                             Total Terfilter (Bank):
1829:                           </td>
1830:                           <td className="px-3 py-2.5 text-right font-mono-num text-emerald-700 dark:text-emerald-400">
1831:                             {formatRp(reportTotals.bankMasuk)}
1832:                           </td>
1833:                           <td className="px-3 py-2.5 text-right font-mono-num text-red-700 dark:text-red-400 border-r border-[var(--color-border)]">
1834:                             {formatRp(reportTotals.bankKeluar)}
1835:                           </td>
1836:                           <td className="px-3 py-2.5 border-r border-[var(--color-border)]"></td>
1837:                           <td colSpan={4} className="px-3 py-2.5 text-right uppercase tracking-wider text-[var(--color-muted)]">
1838:                             Total Terfilter (GL):
1839:                           </td>
1840:                           <td className="px-3 py-2.5 text-right font-mono-num text-emerald-700 dark:text-emerald-400">
1841:                             {formatRp(reportTotals.glDebet)}
1842:                           </td>
1843:                           <td className="px-3 py-2.5 text-right font-mono-num text-red-700 dark:text-red-400">
1844:                             {formatRp(reportTotals.glKredit)}
1845:                           </td>
1846:                         </tr>
1847:                       </tfoot>
1848:                     )}
1849:                   </table>
1850:                 </div>
1851:               </Card>
1852:             </>
1853:           )}
1854:         </div>
1855:       )}
```

#### A.5.3. Matriks Pemetaan 1-per-1 (Backend `get_reconciliation_report` vs Frontend `BankReconciliationPage.jsx`)

**Bagian 1 — Ringkasan & Hitungan (Level Root `data`):**

| Field Dibaca Frontend (`BankReconciliationPage.jsx`) | Baris FE | Field Aktual Backend (`get_reconciliation_report`) | Status & Dampak Aktual |
|---|---|---|---|
| `reportData.summary.status` | `L1361, L1383` | `data.status` (root, tidak ada objek `summary`) | **CRASH / MISMATCH:** `reportData?.summary?.status` selalu `undefined` -> selalu tampil *"Dalam Proses (Live Preview)"* meski sudah `FINALIZED`. |
| `reportData.summary.bank_opening_balance` | `L1520` | `data.bank_opening_balance` (root) | **RUNTIME CRASH (`TypeError`):** `reportData.summary` adalah `undefined`, sehingga seluruh Kartu 1–4 langsung melempar `Cannot read properties of undefined`! |
| `reportData.summary.bank_total_cr` | `L1524` | *(TIDAK ADA di backend)* | **MISSING + MISMATCH:** Backend tidak menghitung maupun mengirim total mutasi masuk rekening koran (`CR`). |
| `reportData.summary.bank_total_db` | `L1528` | *(TIDAK ADA di backend)* | **MISSING + MISMATCH:** Backend tidak menghitung maupun mengirim total mutasi keluar rekening koran (`DB`). |
| `reportData.summary.bank_closing_balance` | `L1532` | `data.bank_closing_balance` (root) | **CRASH / MISMATCH:** Berada di root, bukan di `summary`. |
| `reportData.summary.book_opening_balance` | `L1545` | `data.book_opening_balance` (root) | **CRASH / MISMATCH:** Berada di root, bukan di `summary`. |
| `reportData.summary.book_total_dr` | `L1549` | *(TIDAK ADA di backend)* | **MISSING + MISMATCH:** Backend tidak menghitung maupun mengirim total Debet GL periode berjalan. |
| `reportData.summary.book_total_cr` | `L1553` | *(TIDAK ADA di backend)* | **MISSING + MISMATCH:** Backend tidak menghitung maupun mengirim total Kredit GL periode berjalan. |
| `reportData.summary.book_closing_balance` | `L1557` | `data.book_closing_balance` (root) | **CRASH / MISMATCH:** Berada di root, bukan di `summary`. |
| `reportData.summary.adjusted_bank_balance` | `L1570` | `data.adjusted_bank_balance` (root) | **CRASH / MISMATCH:** Berada di root, bukan di `summary`. |
| `reportData.summary.adjusted_book_balance` | `L1574` | `data.adjusted_book_balance` (root) | **CRASH / MISMATCH:** Berada di root, bukan di `summary`. |
| `reportData.summary.difference` | `L1585, L1590, L1594, L1596, L1602, L1604` | `data.difference` (root) | **CRASH / MISMATCH:** Berada di root, bukan di `summary`. |
| `reportData.summary.counts.matched_pairs_count` | `L1460, L1607` | `data.matched_count` (root) | **CRASH / MISMATCH:** `reportData.summary.counts` tidak ada; di filter (`L1460`) jatuh ke `0`, di Kartu 4 (`L1607`) crash. |
| `reportData.summary.counts.unmatched_bank_count` | `L1461, L1577` | `data.bank_timing_count` (root) | **CRASH / MISMATCH:** `reportData.summary.counts` tidak ada; di filter (`L1461`) jatuh ke `0`, di Kartu 3 (`L1577`) crash. |
| `reportData.summary.counts.unmatched_book_count` | `L1462, L1578` | `data.book_timing_count` (root) | **CRASH / MISMATCH:** `reportData.summary.counts` tidak ada; di filter (`L1462`) jatuh ke `0`, di Kartu 3 (`L1578`) crash. |
| `reportData.summary.counts.total_bank_statements` | `L1607` | *(TIDAK ADA di backend; ekuivalen `matched_count + bank_timing_count`)* | **MISSING + CRASH:** Tidak dikembalikan backend. |

**Bagian 2 — Detail Baris (`reportData.lines[]`):**

| Field Dibaca Frontend (`BankReconciliationPage.jsx`) | Baris FE | Field Aktual Backend (`lines[]`) | Status & Dampak Aktual |
|---|---|---|---|
| `row.reconciliation_line_id` | `L1680` | `line.id` | **MISMATCH:** Fallback ke `${row.line_type}_${idx}` dipakai sebagai React `key`. |
| `item.line_type` | `L274-276, L349-350, L1673-1675` | `line.line_type` (`'MATCHED'` / `'BANK_TIMING'` / `'BOOK_TIMING'`) | **COCOK**. |
| `item.bank_arah` | `L280, L284` | *(TIDAK ADA; backend kirim `line.tipe_mutasi` `'IN'`/`'OUT'`)* | **MISMATCH:** `bank_arah` selalu `undefined` -> filter arah `IN`/`OUT` gagal total (karena `bank_masuk`/`gl_debet` juga `undefined`, hasil filter kosong `0` baris!). |
| `item.bank_tanggal` | `L291, L355, L1694` | `line.tanggal` (berlaku untuk semua `line_type`; pada `BOOK_TIMING` adalah tanggal jurnal) | **MISMATCH:** Kolom Tanggal Bank selalu `undefined` -> `formatDate(undefined)` menampilkan `'-'` dan ekspor CSV kolom `Tgl Bank` kosong! |
| `item.bank_ref` | `L291, L356, L1703` | `line.bank_statement_index_id` | **MISMATCH:** Kolom `No Ref` Bank selalu `'-'` dan CSV kolom `Ref Bank` kosong! |
| `item.bank_keterangan` | `L291, L357, L1712` | `line.keterangan_bank` | **MISMATCH:** Kolom `Keterangan Bank` selalu kosong di tabel & CSV! |
| `item.bank_masuk` | `L280, L307, L358, L1718, L1719` | `line.nominal_bank` (saat `tipe_mutasi == 'IN'`, bernilai sama untuk masuk & keluar!) | **MISMATCH:** Kolom `Masuk (Rp)` selalu `'-'`, `reportTotals.bankMasuk` selalu `0`, CSV selalu `0`! |
| `item.bank_keluar` | `L284, L308, L359, L1727, L1728` | `line.nominal_bank` (saat `tipe_mutasi == 'OUT'`) | **MISMATCH:** Kolom `Keluar (Rp)` selalu `'-'`, `reportTotals.bankKeluar` selalu `0`, CSV selalu `0`! |
| `item.gl_journal_kode` | `L292, L360, L1760` | `line.matched_journal_kode` | **MISMATCH:** Kolom `No Jurnal` selalu kosong di tabel & CSV! |
| `item.gl_tanggal` | `L292, L361, L1776` | `line.journal_tanggal` | **MISMATCH:** Kolom `Tanggal GL` selalu `'-'` & CSV kosong! |
| `item.gl_modul` | `L292, L362, L1676` | `line.journal_modul` | **MISMATCH:** Badge modul tidak pernah tampil & CSV `Modul GL` kosong! |
| `item.gl_keterangan` | `L292, L363, L1785` | `line.journal_keterangan` | **MISMATCH:** Kolom `Keterangan Jurnal GL` selalu `'-'` & CSV kosong! |
| `item.gl_contra_coa` | `L292, L364, L1795` | `line.contra_coa_kode` + `line.contra_coa_nama` | **MISMATCH:** Kolom `Akun Lawan (Contra)` selalu `'-'` & CSV kosong! |
| `item.gl_debet` | `L281, L309, L365, L1802, L1803` | `line.nominal_buku` (saat `tipe_mutasi == 'IN'`) | **MISMATCH:** Kolom `Debet (Rp)` selalu `'-'`, `reportTotals.glDebet` selalu `0`, CSV selalu `0`! |
| `item.gl_kredit` | `L285, L310, L366, L1811, L1812` | `line.nominal_buku` (saat `tipe_mutasi == 'OUT'`) | **MISMATCH:** Kolom `Kredit (Rp)` selalu `'-'`, `reportTotals.glKredit` selalu `0`, CSV selalu `0`! |

**Bagaimana `reportTotals` dihitung (`L300-314`):**  
`reportTotals` menjumlahkan `line.bank_masuk`, `line.bank_keluar`, `line.gl_debet`, dan `line.gl_kredit` pada `filteredReportLines`. Karena keempat field tersebut `undefined` pada respons backend saat ini, `reportTotals` **selalu `{ bankMasuk: 0, bankKeluar: 0, glDebet: 0, glKredit: 0 }`**.  
*(Catatan keselarasan tanda & jenis: Backend `nominal_bank` dan `nominal_buku` sudah positif dalam Rupiah (`float(from_sen(nominal_sen))`), dibedakan arahnya oleh `tipe_mutasi` `'IN'` (Bank `CR` / GL `Debit`) vs `'OUT'` (Bank `DB` / GL `Kredit`).)*

---

### A.6. Audit Verbatim `F-06` (Bug Universal COA `_find_contra_coa` & Hardcode `void_by="system"`)

#### A.6.1. Backend (`core/reconciliation_service.py` & `banking/routes/bank_api_router.py`)

**`core/reconciliation_service.py:1051-1065`** (`_find_contra_coa`):
```python
1051: def _find_contra_coa(c, journal_kode: str, bank_coa_kode: str, branch_id: int) -> tuple[str, str]:
1052:     """Cari akun lawan (contra account) pada jurnal pembukuan terkait."""
1053:     if not journal_kode:
1054:         return "", ""
1055:     row = c.execute(
1056:         "SELECT jl.coa_kode, COALESCE(c.nama, '') AS coa_nama "
1057:         "FROM journal_lines jl "
1058:         "LEFT JOIN coa c ON c.kode = jl.coa_kode AND c.branch_id = jl.branch_id "
1059:         "WHERE jl.header_kode = ? AND jl.coa_kode != ? AND jl.branch_id = ? "
1060:         "ORDER BY jl.id ASC LIMIT 1",
1061:         (journal_kode, bank_coa_kode, branch_id),
1062:     ).fetchone()
1063:     if row:
1064:         return str(row["coa_kode"] or ""), str(row["coa_nama"] or "")
1065:     return "", ""
```
*(Seluruh 3 pemanggil `_find_contra_coa` di `core/reconciliation_service.py` berada di `get_reconciliation_report`: `L1157` untuk `FINALIZED`, `L1265` untuk `IN_PROGRESS` `MATCHED`, dan `L1300` untuk `IN_PROGRESS` `BOOK_TIMING`.)*

**`core/reconciliation_service.py:645-730`** (`execute_unmatch`):
```python
645: def execute_unmatch(bank_line_kode: str) -> bool:
646:     """Batalkan match pada baris bank yang sudah POSTED, kembalikan ke STAGING.
647: 
648:     Hanya diizinkan jika:
649:     - bank_line status='POSTED' dan ref_module='journal'
650:     - Periode rekening BELUM difinalisasi (tidak ada bank_reconciliation_header)
651: 
652:     Memungkinkan akuntan memperbaiki kesalahan pilih jurnal sebelum finalisasi.
653:     """
654:     kode = _clean_text(bank_line_kode)
655:     if not kode:
656:         raise ValueError("bank_line_kode wajib diisi")
657: 
658:     with db() as c:
659:         c.begin_write()
660:         branch_id = get_current_branch_id(c)
661: 
662:         c.lock_transaction_key(f"bank-reconciliation-unmatch:{kode}")
663: 
664:         bank_line = c.execute(
665:             "SELECT bs.index_id, bs.account_id, bs.tanggal, bs.status, "
666:             "bs.ref_module, bs.ref_kode, bs.link_02 "
667:             "FROM bank_statements bs "
668:             "WHERE bs.index_id=? AND bs.branch_id=?",
669:             (kode, branch_id),
670:         ).fetchone()
671:         if not bank_line:
672:             raise ValueError("Baris bank tidak ditemukan pada cabang aktif.")
673:         if bank_line["status"] != "POSTED":
674:             raise ValueError("Baris bank belum dicocokkan (status bukan POSTED).")
675:         if bank_line["ref_module"] != "journal":
676:             raise ValueError(
677:                 "Baris bank terikat ke modul lain, bukan hasil match rekonsiliasi manual."
678:             )
679: 
680:         # Guard: periode belum difinalisasi
681:         periode = bank_line["tanggal"][:7]
682:         if c.execute(
683:             "SELECT 1 FROM bank_reconciliation_header "
684:             "WHERE account_id=? AND periode=? AND branch_id=?",
685:             (bank_line["account_id"], periode, branch_id),
686:         ).fetchone():
687:             raise ValueError(
688:                 "Periode rekening ini sudah difinalisasi. "
689:                 "Batalkan match tidak diizinkan setelah finalisasi."
690:             )
691: 
692:         # 1. Identifikasi apakah baris bank ini terhubung ke Quick Adjustment Journal
693:         ref_mod = bank_line["ref_module"]
694:         ref_kod = bank_line["ref_kode"]
695: 
696:         # 2. Hapus link_02 (journal_line_id) dan kembalikan ke STAGING via unclaim
697:         c.execute(
698:             "UPDATE bank_statements SET link_02=NULL "
699:             "WHERE index_id=? AND branch_id=?",
700:             (kode, branch_id),
701:         )
702:         unclaim_bank_statement(
703:             c,
704:             index_id=kode,
705:             ref_module=ref_mod,
706:             ref_kode=ref_kod,
707:         )
708: 
709:         # 3. Jika jurnal dibuat via Quick Adjustment, void jurnal tersebut untuk mencegah Ghost Journal di GL
710:         if ref_mod == "journal" and ref_kod:
711:             jh = c.execute(
712:                 "SELECT kode, source_type, source_kode, is_void "
713:                 "FROM journal_header WHERE kode=?",
714:                 (ref_kod,),
715:             ).fetchone()
716:             if jh and jh["source_type"] == "bank_statements" and jh["source_kode"] == kode and not jh["is_void"]:
717:                 from core.journal_service import void_journal
718:                 void_journal(
719:                     c,
720:                     no_dokumen=jh["kode"],
721:                     reason=f"Batal penyesuaian cepat mutasi bank {kode}",
722:                     void_by="system",
723:                 )
724:                 # Bebaskan indeks unik idx_jh_source agar mutasi ini dapat disesuaikan ulang jika perlu
725:                 c.execute(
726:                     "UPDATE journal_header SET source_kode=? WHERE kode=?",
727:                     (f"{kode}#VOID-{jh['kode']}", jh["kode"]),
728:                 )
729: 
730:     return True
```

**`banking/routes/bank_api_router.py:585-589, 774-793, 814-835`** (`[FULL FROZEN FILE]`):
```python
585: def _clean_username(user: dict | None) -> str:
586:     username = str((user or {}).get("username") or "").strip()
587:     if not username:
588:         raise HTTPException(401, "Identitas pengguna tidak tersedia")
589:     return username
```
```python
774: @bank_lines_router.delete("/{bank_line_kode}/match")
775: def unmatch_bank_line_endpoint(
776:     bank_line_kode: str,
777:     user: dict = Depends(get_current_user),
778: ):
779:     """Batalkan match pada baris bank yang sudah POSTED, kembalikan ke STAGING.
780: 
781:     Guard:
782:     - bank_line harus status='POSTED' dan ref_module='journal'
783:     - Periode BELUM difinalisasi (bank_reconciliation_header belum ada)
784:     """
785:     try:
786:         execute_unmatch(bank_line_kode=bank_line_kode)
787:     except ValueError as e:
788:         raise HTTPException(400, str(e))
789:     return {
790:         "status": "success",
791:         "message": "Match berhasil dibatalkan. Mutasi bank dikembalikan ke antrian rekonsiliasi.",
792:         "data": {"bank_line_kode": bank_line_kode},
793:     }
```
```python
814: @bank_lines_router.post("/{bank_line_kode}/quick-adjust")
815: def quick_adjust_endpoint(
816:     bank_line_kode: str,
817:     b: QuickAdjustBody,
818:     user: dict = Depends(get_current_user),
819: ):
820:     """Buat jurnal penyesuaian instan dan kaitkan langsung ke mutasi bank (In-Line Quick Adjustment)."""
821:     try:
822:         result = execute_quick_adjustment(
823:             bank_line_kode=bank_line_kode,
824:             contra_coa_kode=b.contra_coa_kode,
825:             keterangan=b.keterangan or "",
826:             cost_center=b.cost_center,
827:             user_name=user.get("username", "system"),
828:         )
829:     except ValueError as e:
830:         raise HTTPException(400, str(e))
831:     return {
832:         "status": "success",
833:         "message": "Jurnal penyesuaian berhasil dibuat dan dikaitkan.",
834:         "data": result,
835:     }
```

#### A.6.2. Sapu Bersih `JOIN coa` & `"system"`/`'system'` di `core/reconciliation_service.py` & `banking/`

Output grep mentah:
```text
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:452: user_name: str = "system",
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:503: "JOIN coa_categories cat ON cat.id = c.category_id "
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:722: void_by="system",
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:833: "FROM bank_accounts ba JOIN coa ON coa.kode=ba.coa_kode "
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:1058: "LEFT JOIN coa c ON c.kode = jl.coa_kode AND c.branch_id = jl.branch_id "
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:450: user=(user or {}).get('username', 'system'),
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:827: user_name=user.get("username", "system"),
```

Analisis hasil sapu bersih:
1. **`JOIN coa`:** Tidak ada `JOIN coa` lain yang memfilter `coa.branch_id` di `core/reconciliation_service.py` maupun `banking/`. (`L833` sudah memakai `JOIN coa ON coa.kode=ba.coa_kode` tanpa filter `coa.branch_id`; `L502` sudah memakai `FROM coa c ... WHERE c.kode=? AND c.is_active=1` tanpa filter `c.branch_id`). Hanya `L1058` (`_find_contra_coa`) yang keliru memakai `AND c.branch_id = jl.branch_id`.
2. **Hardcode `"system"`:**
   - `core/reconciliation_service.py:722`: `void_by="system"` pada `execute_unmatch` (`F-06`).
   - `core/reconciliation_service.py:452` (`user_name: str = "system"`) & `banking/routes/bank_api_router.py:827` (`user_name=user.get("username", "system")`) pada `execute_quick_adjustment` / `quick_adjust_endpoint` -> dicatat sebagai temuan sampingan **`F-65`** (dapat ditambal sekalian di `bank_api_router.py` / `reconciliation_service.py` bila disetujui di `K-14`).
   - `banking/routes/bank_api_router.py:450`: berada di dalam endpoint mati `import_delegate` (`HTTP 410` pada `L393`).

#### A.6.3. Forensik Read-Only DB Production (`F-06`)

Distribusi `branch_id` unik di DB Production:
```text
coa [{'branch_id': 10000, 'cnt': 187}]
bank_accounts [{'branch_id': 10000, 'cnt': 1}]
bank_statements [{'branch_id': 10000, 'cnt': 221}]
journal_header [{'branch_id': 10000, 'cnt': 150}]
journal_lines [{'branch_id': 10000, 'cnt': 401}]
bank_reconciliation_header {'cnt': 0}
bank_reconciliation_lines {'cnt': 0}
```
Seluruh 187 baris `coa` ber-`branch_id = 10000` (Kantor Pusat `head_branch_id = 10000`). Pada skenario node Cabang (`current_branch_id != 10000`, misal `10001`), `jl.branch_id = 10001` tidak akan pernah cocok dengan `c.branch_id = 10000` pada `LEFT JOIN coa c ON c.kode = jl.coa_kode AND c.branch_id = jl.branch_id` -> `coa_nama` selalu `""` di node Cabang.

---

### A.7. Audit Verbatim `F-04` (Sisa Regex Preset UI `adminCoa`/`taxCoa`/`interestCoa`)

#### A.7.1. Frontend (`frontend-v2/src/pages/BankReconciliationPage.jsx`)

**State, Fetch, & Filter (`L99-103, L120-186, L460-465, L542-565`):**
```jsx
99:   const [coaList, setCoaList]                           = useState([]);
100:   const [settingsMap, setSettingsMap]                   = useState({});
101:   const [adjustingCoa, setAdjustingCoa]                 = useState('');
102:   const [adjustingMemo, setAdjustingMemo]               = useState('');
103:   const [submittingAdjust, setSubmittingAdjust]         = useState(false);
```
```jsx
120:   useEffect(() => {
121:     getCoaList({ is_leaf: 1, is_active: 1 })
122:       .then((res) => {
123:         const data = res?.data || res || [];
124:         setCoaList(data);
125:       })
126:       .catch(() => {});
127:     getSettings()
128:       .then((res) => {
129:         const normalized = Array.isArray(res)
130:           ? Object.fromEntries(res.map((r) => [r.key, r.value]))
131:           : (res?.data && typeof res.data === 'object' && !Array.isArray(res.data) ? res.data : (res || {}));
132:         setSettingsMap(normalized);
133:       })
134:       .catch(() => {});
135:   }, []);
136: 
137:   const coaOptions = useMemo(() => {
138:     return coaList.filter((c) => Number(c.is_leaf) === 1 && Number(c.is_active) === 1);
139:   }, [coaList]);
140: 
141:   const isMutasiOut = useMemo(() => {
142:     if (!selectedLine) return false;
143:     return selectedLine.tipe_mutasi === 'OUT' || selectedLine.arah === 'DB';
144:   }, [selectedLine]);
145: 
146:   const quickAdjustCoaOptions = useMemo(() => {
147:     const blockedExpenseCoas = new Set(
148:       [
149:         settingsMap?.akun_gaji,
150:         settingsMap?.akun_beban_pph21,
151:         settingsMap?.akun_beban_pph_final_umkm,
152:         settingsMap?.akun_beban_pph_final_konstruksi,
153:         settingsMap?.inv_coa_hpp,
154:       ].filter(Boolean)
155:     );
156:     return coaOptions.filter((c) => {
157:       if (Number(c.is_contra || 0) !== 0) return false;
158:       if (selectedAccount?.coa_kode && c.kode === selectedAccount.coa_kode) return false;
159:       if (isMutasiOut) {
160:         if (blockedExpenseCoas.has(c.kode)) return false;
161:         return (
162:           c.report_type === 'PL' &&
163:           c.normal_balance === 'D' &&
164:           (c.anchor_1 === 'ROLE_EXPENSE_OPERATIONAL' || c.anchor_1 === 'ROLE_EXPENSE_OTHER')
165:         );
166:       }
167:       return (
168:         c.report_type === 'PL' &&
169:         c.normal_balance === 'K' &&
170:         c.anchor_1 === 'ROLE_REVENUE_OTHER'
171:       );
172:     });
173:   }, [coaOptions, isMutasiOut, selectedAccount, settingsMap]);
174: 
175:   const adminCoa = useMemo(() => {
176:     return coaOptions.find((c) => /administrasi.*bank|biaya.*bank|beban.*bank/i.test(c.nama));
177:   }, [coaOptions]);
178: 
179:   const taxCoa = useMemo(() => {
180:     return coaOptions.find((c) => /pajak.*bunga|pph.*bunga/i.test(c.nama));
181:   }, [coaOptions]);
182: 
183:   const interestCoa = useMemo(() => {
184:     return coaOptions.find((c) => /jasa.*giro|pendapatan.*bunga|bunga.*bank/i.test(c.nama));
185:   }, [coaOptions]);
```
```jsx
460:   const selectLine = (line) => {
461:     setSelectedLine(line);
462:     setAdjustingCoa('');
463:     setAdjustingMemo('');
464:     loadCandidates(line);
465:   };
```
```jsx
542:   // ── In-Line Quick Adjustment (Buat jurnal penyesuaian instan & kaitkan langsung)
543:   const handleQuickAdjust = async (contraCoa, customMemo = '') => {
544:     if (!selectedLine) return;
545:     const coaToUse = contraCoa || adjustingCoa;
546:     if (!coaToUse) {
547:       toast('Pilih akun COA lawan penyesuaian', 'error');
548:       return;
549:     }
550:     setSubmittingAdjust(true);
551:     try {
552:       await executeQuickAdjustment(selectedLine.kode, {
553:         contra_coa_kode: coaToUse,
554:         keterangan: customMemo || adjustingMemo || selectedLine.keterangan || '',
555:       });
556:       toast(`Jurnal penyesuaian berhasil dibuat untuk ${selectedLine.kode}`, 'success');
557:       setAdjustingCoa('');
558:       setAdjustingMemo('');
559:       loadBankLines();
560:     } catch (e) {
561:       toast(e?.message || 'Gagal membuat jurnal penyesuaian', 'error');
562:     } finally {
563:       setSubmittingAdjust(false);
564:     }
565:   };
```

**Blok UI Quick Adjustment (`L1107-1202`):**
```jsx
1107:                     {/* Quick Adjustment Card */}
1108:                     <div className="p-3.5 rounded-lg border border-[var(--color-blue)] bg-[var(--color-blue-light)]/20 space-y-3">
1109:                       <div className="flex items-center justify-between">
1110:                         <span className="text-xs font-bold uppercase tracking-wide text-[var(--color-blue)]">
1111:                           + Jurnal Penyesuaian Langsung
1112:                         </span>
1113:                         <span className="text-xs font-semibold font-mono-num text-[var(--color-text)]">
1114:                           {formatRp(selectedLine.nominal)} ({isMutasiOut ? 'Keluar' : 'Masuk'})
1115:                         </span>
1116:                       </div>
1117: 
1118:                       {/* Tombol Preset Cepat */}
1119:                       <div>
1120:                         <div className="text-[11px] text-[var(--color-muted)] mb-1">Preset cepat:</div>
1121:                         <div className="flex flex-wrap gap-1.5">
1122:                           {isMutasiOut ? (
1123:                             <>
1124:                               {adminCoa && (
1125:                                 <button
1126:                                   type="button"
1127:                                   onClick={() => setAdjustingCoa(adminCoa.kode)}
1128:                                   className={`text-xs px-2.5 py-1 rounded border transition-colors ${adjustingCoa === adminCoa.kode ? 'bg-[var(--color-blue)] text-white border-[var(--color-blue)]' : 'bg-white hover:bg-gray-50 border-[var(--color-border)]'}`}
1129:                                 >
1130:                                   Biaya Admin Bank ({adminCoa.kode})
1131:                                 </button>
1132:                               )}
1133:                               {taxCoa && (
1134:                                 <button
1135:                                   type="button"
1136:                                   onClick={() => setAdjustingCoa(taxCoa.kode)}
1137:                                   className={`text-xs px-2.5 py-1 rounded border transition-colors ${adjustingCoa === taxCoa.kode ? 'bg-[var(--color-blue)] text-white border-[var(--color-blue)]' : 'bg-white hover:bg-gray-50 border-[var(--color-border)]'}`}
1138:                                 >
1139:                                   Pajak Bunga ({taxCoa.kode})
1140:                                 </button>
1141:                               )}
1142:                             </>
1143:                           ) : (
1144:                             <>
1145:                               {interestCoa && (
1146:                                 <button
1147:                                   type="button"
1148:                                   onClick={() => setAdjustingCoa(interestCoa.kode)}
1149:                                   className={`text-xs px-2.5 py-1 rounded border transition-colors ${adjustingCoa === interestCoa.kode ? 'bg-[var(--color-blue)] text-white border-[var(--color-blue)]' : 'bg-white hover:bg-gray-50 border-[var(--color-border)]'}`}
1150:                                 >
1151:                                   Jasa Giro / Bunga ({interestCoa.kode})
1152:                                 </button>
1153:                               )}
1154:                             </>
1155:                           )}
1156:                         </div>
1157:                       </div>
1158: 
1159:                       {/* Dropdown select all leaf COAs */}
1160:                       <div>
1161:                         <label className="text-xs font-medium block mb-1 text-[var(--color-text)]">
1162:                           Akun Lawan Penyesuaian (COA):
1163:                         </label>
1164:                         <select
1165:                           value={adjustingCoa}
1166:                           onChange={(e) => setAdjustingCoa(e.target.value)}
1167:                           className="w-full rounded border border-[var(--color-border)] bg-white px-2.5 py-1.5 text-xs text-[var(--color-text)]"
1168:                         >
1169:                           <option value="">-- Pilih Akun COA Lawan --</option>
1170:                           {quickAdjustCoaOptions.map((acc) => (
1171:                             <option key={acc.kode} value={acc.kode}>
1172:                               {acc.kode} — {acc.nama}
1173:                             </option>
1174:                           ))}
1175:                         </select>
1176:                       </div>
1177: 
1178:                       {/* Memo input */}
1179:                       <div>
1180:                         <label className="text-xs font-medium block mb-1 text-[var(--color-text)]">
1181:                           Keterangan / Memo (Opsional):
1182:                         </label>
1183:                         <input
1184:                           type="text"
1185:                           value={adjustingMemo}
1186:                           onChange={(e) => setAdjustingMemo(e.target.value)}
1187:                           placeholder={selectedLine.keterangan || 'Keterangan penyesuaian'}
1188:                           className="w-full rounded border border-[var(--color-border)] bg-white px-2.5 py-1.5 text-xs text-[var(--color-text)]"
1189:                         />
1190:                       </div>
1191: 
1192:                       <Button
1193:                         size="sm"
1194:                         variant="primary"
1195:                         onClick={() => handleQuickAdjust()}
1196:                         loading={submittingAdjust}
1197:                         disabled={!adjustingCoa || Boolean(snapshot)}
1198:                         className="w-full"
1199:                       >
1200:                         Buat Jurnal & Cocokkan Langsung
1201:                       </Button>
1202:                     </div>
```

#### A.7.2. Backend Quick Adjustment (`core/reconciliation_service.py:446-641`)

```python
446: def execute_quick_adjustment(
447:     *,
448:     bank_line_kode: str,
449:     contra_coa_kode: str,
450:     keterangan: str = "",
451:     cost_center: str | None = None,
452:     user_name: str = "system",
453: ) -> dict[str, Any]:
454:     """Buat jurnal penyesuaian instan untuk baris bank yang belum memiliki pencatatan di GL
455: 
456:     Contoh: Biaya administrasi bank, pendapatan bunga / jasa giro, atau pajak bunga.
457:     Menghasilkan Jurnal Umum (JU) resmi via write_journal() dan langsung mengaitkannya
458:     secara atomik dengan mutasi bank tersebut.
459:     """
460:     kode = _clean_text(bank_line_kode)
461:     contra_coa = _clean_text(contra_coa_kode)
462:     if not kode:
463:         raise ValueError("bank_line_kode wajib diisi")
464:     if not contra_coa:
465:         raise ValueError("contra_coa_kode (COA lawan penyesuaian) wajib diisi")
466: 
467:     with db() as c:
468:         c.begin_write()
469:         branch_id = get_current_branch_id(c)
470:         c.lock_transaction_key(f"bank-reconcile-adjust:{kode}")
471: 
472:         # 1. Pastikan bank line masih STAGING
473:         bank_line = c.execute(
474:             "SELECT bs.index_id, bs.account_id, ba.coa_kode AS bank_coa_kode, "
475:             "bs.tanggal, bs.arah, bs.nominal, bs.keterangan "
476:             "FROM bank_statements bs JOIN bank_accounts ba "
477:             "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
478:             "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
479:             (kode, branch_id),
480:         ).fetchone()
481:         if not bank_line:
482:             raise ValueError("Baris bank tidak ditemukan atau sudah direkonsiliasi.")
483: 
484:         # 2. Pastikan periode belum difinalisasi dan tidak terkunci
485:         periode = bank_line["tanggal"][:7]
486:         check_period_lock(c, bank_line["tanggal"])
487:         if c.execute(
488:             "SELECT 1 FROM bank_reconciliation_header WHERE account_id=? AND periode=? AND branch_id=?",
489:             (bank_line["account_id"], periode, branch_id),
490:         ).fetchone():
491:             raise ValueError("Periode rekening ini sudah difinalisasi.")
492: 
493:         # 3. Validasi contra_coa: aktif, leaf, non-contra, bukan rekening bank sendiri,
494:         # sesuai arah mutasi, dan bukan akun modul bisnis/pajak/gaji/HPP.
495:         if contra_coa == bank_line["bank_coa_kode"]:
496:             raise ValueError("COA lawan tidak boleh sama dengan COA rekening bank yang direkonsiliasi.")
497: 
498:         target_coa = c.execute(
499:             "SELECT c.kode, c.nama, c.is_leaf, c.is_contra, "
500:             "COALESCE(c.anchor_1, '') AS anchor_1, "
501:             "cat.report_type, cat.normal_balance "
502:             "FROM coa c "
503:             "JOIN coa_categories cat ON cat.id = c.category_id "
504:             "WHERE c.kode=? AND c.is_active=1",
505:             (contra_coa,),
506:         ).fetchone()
507:         if not target_coa:
508:             raise ValueError(f"COA lawan {contra_coa} tidak ditemukan atau tidak aktif.")
509:         if int(target_coa["is_leaf"] or 0) != 1:
510:             raise ValueError(f"COA lawan {contra_coa} adalah akun induk dan tidak dapat dipakai dalam transaksi.")
511:         if int(target_coa["is_contra"] or 0) != 0:
512:             raise ValueError(f"COA lawan {contra_coa} adalah akun kontra dan tidak diizinkan untuk penyesuaian bank.")
513: 
514:         if bank_line["arah"] == "CR":
515:             if (
516:                 target_coa["report_type"] != "PL"
517:                 or target_coa["normal_balance"] != "K"
518:                 or target_coa["anchor_1"] != "ROLE_REVENUE_OTHER"
519:             ):
520:                 raise ValueError(
521:                     f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi masuk. "
522:                     "Hanya akun Pendapatan Non-Operasional/Bunga Bank (ROLE_REVENUE_OTHER) yang diizinkan."
523:                 )
524:         else:
525:             if (
526:                 target_coa["report_type"] != "PL"
527:                 or target_coa["normal_balance"] != "D"
528:                 or target_coa["anchor_1"] not in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
529:             ):
530:                 raise ValueError(
531:                     f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi keluar. "
532:                     "Hanya akun Beban Operasional/Lain-lain non-HPP yang diizinkan."
533:                 )
534: 
535:             blocked_expense_keys = (
536:                 "akun_gaji",
537:                 "akun_beban_pph21",
538:                 "akun_beban_pph_final_umkm",
539:                 "akun_beban_pph_final_konstruksi",
540:                 "inv_coa_hpp",
541:             )
542:             placeholders_b = ",".join("?" for _ in blocked_expense_keys)
543:             blocked_rows = c.execute(
544:                 f"SELECT key, value FROM settings "
545:                 f"WHERE key IN ({placeholders_b}) AND COALESCE(value, '') <> ''",
546:                 blocked_expense_keys,
547:             ).fetchall()
548:             blocked_coas = {r["value"]: r["key"] for r in blocked_rows if r["value"]}
549:             if contra_coa in blocked_coas:
550:                 raise ValueError(
551:                     f"COA '{contra_coa} — {target_coa['nama']}' terikat pengaturan modul "
552:                     f"({blocked_coas[contra_coa]}) dan tidak diizinkan untuk Quick Adjustment rekonsiliasi bank."
553:                 )
554: 
555:         # 4. Buat JournalPayload untuk write_journal
556:         from core.journal_service import JournalPayload, JournalLine, write_journal
557:         from core.money import from_sen
558:         from core.numbering import generate_kode
559: 
560:         jh_kode = generate_kode(c, "journal", transaction_date=bank_line["tanggal"])
561:         memo = _clean_text(keterangan) or bank_line["keterangan"] or f"Penyesuaian rekonsiliasi {kode}"
562:         nominal_dec = from_sen(bank_line["nominal"])
563: 
564:         # Bank arah CR = Uang Masuk ke Bank (Bank DEBIT, Pendapatan/Lawan KREDIT)
565:         # Bank arah DB = Uang Keluar dari Bank (Beban/Lawan DEBIT, Bank KREDIT)
566:         if bank_line["arah"] == "CR":
567:             lines = [
568:                 JournalLine(
569:                     coa_kode=bank_line["bank_coa_kode"],
570:                     debit=nominal_dec,
571:                     kredit=from_sen(0),
572:                     keterangan=memo,
573:                     cost_center=cost_center or "",
574:                 ),
575:                 JournalLine(
576:                     coa_kode=contra_coa,
577:                     debit=from_sen(0),
578:                     kredit=nominal_dec,
579:                     keterangan=memo,
580:                     cost_center=cost_center or "",
581:                 ),
582:             ]
583:         else:
584:             lines = [
585:                 JournalLine(
586:                     coa_kode=contra_coa,
587:                     debit=nominal_dec,
588:                     kredit=from_sen(0),
589:                     keterangan=memo,
590:                     cost_center=cost_center or "",
591:                 ),
592:                 JournalLine(
593:                     coa_kode=bank_line["bank_coa_kode"],
594:                     debit=from_sen(0),
595:                     kredit=nominal_dec,
596:                     keterangan=memo,
597:                     cost_center=cost_center or "",
598:                 ),
599:             ]
600: 
601:         payload = JournalPayload(
602:             tanggal=bank_line["tanggal"],
603:             no_dokumen=jh_kode,
604:             modul="JU",
605:             lines=lines,
606:             keterangan=memo,
607:             cost_center=cost_center or "",
608:             source_type="bank_statements",
609:             source_kode=kode,
610:             created_by=user_name,
611:         )
612:         write_journal(c, payload)
613: 
614:         # 5. Dapatkan journal_lines.id untuk baris akun bank
615:         jl_bank = c.execute(
616:             "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=? AND branch_id=?",
617:             (jh_kode, bank_line["bank_coa_kode"], branch_id),
618:         ).fetchone()
619:         if not jl_bank:
620:             raise ValueError("Gagal memetakan baris jurnal akun bank.")
621: 
622:         # 6. Kaitkan bank_statements via Central Single Gatekeeper (verifikasi nominal & arah atomik)
623:         from core.audit_links import verify_and_claim_bank_statement
624:         verify_and_claim_bank_statement(
625:             c,
626:             index_id=kode,
627:             ref_module="journal",
628:             ref_kode=jh_kode,
629:             nominal_sen=int(bank_line["nominal"]),
630:             arah=bank_line["arah"],
631:         )
632:         c.execute(
633:             "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
634:             (str(jl_bank["id"]), kode, branch_id),
635:         )
636: 
637:         return {
638:             "bank_line_kode": kode,
639:             "journal_kode": jh_kode,
640:             "journal_line_id": jl_bank["id"],
641:         }
```

#### A.7.3. Forensik Read-Only DB Production (`F-04` & Jembatan `F-08`)

1. **Seluruh akun aktif pada `ROLE_REVENUE_OTHER`, `ROLE_EXPENSE_OPERATIONAL`, dan `ROLE_EXPENSE_OTHER`:**

`ROLE_REVENUE_OTHER` (`7` akun):
```text
{'kode': '4420010', 'nama': 'Pendapatan Bunga Bank', 'anchor_1': 'ROLE_REVENUE_OTHER', 'anchor_2': None, 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'K'}
{'kode': '4420011', 'nama': 'Pendapatan Lain-lain', 'anchor_1': 'ROLE_REVENUE_OTHER', 'anchor_2': None, 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'K'}
{'kode': '4420012', 'nama': 'Laba Pelepasan Aset Tetap', 'anchor_1': 'ROLE_REVENUE_OTHER', 'anchor_2': None, 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'K'}
{'kode': '4420013', 'nama': 'Pendapatan Denda dari Subkontraktor', 'anchor_1': 'ROLE_REVENUE_OTHER', 'anchor_2': None, 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'K'}
{'kode': '4420014', 'nama': 'Klaim Asuransi Diterima', 'anchor_1': 'ROLE_REVENUE_OTHER', 'anchor_2': None, 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'K'}
{'kode': '4420015', 'nama': 'Pendapatan Bunga & Bagi Hasil Investasi', 'anchor_1': 'ROLE_REVENUE_OTHER', 'anchor_2': None, 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'K'}
{'kode': '4420016', 'nama': 'Laba Penjualan Investasi', 'anchor_1': 'ROLE_REVENUE_OTHER', 'anchor_2': None, 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'K'}
```

`ROLE_EXPENSE_OPERATIONAL` (`32` akun):
```text
{'kode': '6620010', 'nama': 'Gaji Staf Kantor & Desainer', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6620011', 'nama': 'Tunjangan & Bonus Karyawan', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6620012', 'nama': 'Beban BPJS TK (JHT)', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6620013', 'nama': 'Beban BPJS Kesehatan (Prsh)', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6620014', 'nama': 'Beban BPJS TK (JKK)', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6620015', 'nama': 'Beban BPJS TK (JKM)', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6620016', 'nama': 'Beban BPJS TK (JP)', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6630010', 'nama': 'Beban Sewa Kantor / Workshop', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6630011', 'nama': 'Beban Listrik, Air & Internet', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6630012', 'nama': 'Beban Alat Tulis & Perlengkapan', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6630013', 'nama': 'Beban Telepon & Komunikasi', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6630014', 'nama': 'Beban Perjalanan Dinas, Akomodasi & Konsumsi (Non-Proyek)', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6630015', 'nama': 'Beban BBM, Tol, Parkir & Servis Kendaraan', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6630016', 'nama': 'Beban Perbaikan & Pemeliharaan Kantor/Workshop/Peralatan', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6630017', 'nama': 'Beban Asuransi Usaha', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6640010', 'nama': 'Beban Iklan & Promosi Digital', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6640011', 'nama': 'Beban Portofolio & Presentasi', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6640012', 'nama': 'Beban Entertainment & Representasi', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6650010', 'nama': 'Beban Penyusutan Peralatan', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6650011', 'nama': 'Beban Penyusutan Kendaraan', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6650012', 'nama': 'Beban Penyusutan Inventaris Kantor', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6650013', 'nama': 'Beban Amortisasi Aset Tak Berwujud', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660010', 'nama': 'Beban PPh 21 Ditanggung Perusahaan', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660011', 'nama': 'Beban Administrasi Bank', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660012', 'nama': 'Beban Jasa Akuntan / Konsultan Pajak', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660013', 'nama': 'Beban PPh Badan', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660014', 'nama': 'Beban Kerugian Piutang Tak Tertagih', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660015', 'nama': 'Beban PPh Final Bunga Bank', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660016', 'nama': 'Beban Kerugian Piutang Karyawan & Dana Kerja Tak Tertagih', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660018', 'nama': 'Beban PPh Final Jasa Konstruksi', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660019', 'nama': 'Beban PBB, Pajak Kendaraan, Retribusi & Perizinan Usaha', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6660020', 'nama': 'Beban PPh Final UMKM (PP 55/2022)', 'anchor_1': 'ROLE_EXPENSE_OPERATIONAL', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
```
*(Total 32 baris `ROLE_EXPENSE_OPERATIONAL` di DB Production: `6620010..6620016`, `6630010..6630017`, `6640010..6640012`, `6650010..6650013`, `6660010..6660016`, `6660018..6660020`.)*

`ROLE_EXPENSE_OTHER` (`13` akun):
```text
{'kode': '6670010', 'nama': 'Beban Bunga Pinjaman Bank', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670011', 'nama': 'Beban Kerugian Selisih Kurs', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670012', 'nama': 'Beban Lain-lain', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670014', 'nama': 'Rugi Pelepasan Aset Tetap', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670015', 'nama': 'Rugi Penjualan Investasi', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670020', 'nama': 'Beban Kerugian Material Rusak / Hilang', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670021', 'nama': 'Beban Denda Keterlambatan Proyek', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670022', 'nama': 'Beban Klaim Garansi & Perbaikan', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670023', 'nama': 'Beban Selisih Volume / Quantity', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670024', 'nama': 'Selisih Persediaan / Pembulatan Stock Opname', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670030', 'nama': 'Beban Kerugian Aset Proyek Hilang / Rusak', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670040', 'nama': 'Beban Keamanan & Pungutan Lapangan (Tanpa Nota)', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
{'kode': '6670041', 'nama': 'Beban Sumbangan & Donasi Usaha', 'anchor_1': 'ROLE_EXPENSE_OTHER', 'anchor_2': 'PILAR_OPS', 'is_leaf': 1, 'is_contra': 0, 'is_active': 1, 'branch_id': 10000, 'report_type': 'PL', 'normal_balance': 'D'}
```

2. **Seluruh key `settings` di DB Production:**
```text
['akun_beban_bpjs_kes', 'akun_beban_bpjs_tk', 'akun_beban_bpjs_tk_jht', 'akun_beban_bpjs_tk_jkk', 'akun_beban_bpjs_tk_jkm', 'akun_beban_bpjs_tk_jp', 'akun_beban_mhd', 'akun_beban_pph21', 'akun_beban_pph_final_konstruksi', 'akun_beban_pph_final_umkm', 'akun_beban_selisih_persediaan', 'akun_gaji', 'akun_hutang', 'akun_hutang_bpjs_kes', 'akun_hutang_bpjs_tk', 'akun_hutang_bpjs_tk_jht', 'akun_hutang_bpjs_tk_jkk', 'akun_hutang_bpjs_tk_jkm', 'akun_hutang_bpjs_tk_jp', 'akun_hutang_gaji_employee', 'akun_hutang_pph_final_konstruksi', 'akun_hutang_upah_tk', 'akun_kas', 'akun_kas_kecil', 'akun_kasbon_employee', 'akun_kasbon_tk', 'akun_laba_ditahan', 'akun_laba_rugi_tahun_berjalan', 'akun_modal_pemilik', 'akun_pendapatan_lain', 'akun_pendapatan_proyek', 'akun_pendapatan_utama', 'akun_piutang', 'akun_piutang_retensi', 'akun_potongan_lain', 'akun_potongan_lain_tk', 'akun_pph21', 'akun_pph23', 'akun_pph2529', 'akun_pph_badan', 'akun_pph_dibayar_dimuka', 'akun_pph_final_umkm', 'akun_ppn_keluaran', 'akun_ppn_masukan', 'akun_prive_pemilik', 'akun_rugi_pelepasan_aset', 'akun_tk_borongan', 'akun_tk_langsung', 'akun_uang_muka_customer', 'akun_um_vendor', 'annual_closing_approve', 'annual_closing_request', 'annual_reopen_approve', 'annual_reopen_request', 'auth_secret', 'company_address', 'company_logo', 'company_name', 'current_branch_id', 'dasar_pengenaan_bpjs', 'dasar_pengenaan_bpjs_upah', 'dasar_pengenaan_pph', 'dasar_pengenaan_pph_upah', 'entity_legal_type', 'fiscal_year', 'head_branch_id', 'inv_allow_negative', 'inv_coa_hpp', 'inv_coa_persediaan', 'inv_enabled', 'modul_aset_aktif', 'modul_invoice_aktif', 'modul_po_aktif', 'nama_brand', 'nama_usaha', 'npwp', 'npwp_customer_required', 'npwp_vendor_required', 'pajak_resto_aktif', 'payroll_payment_cutover_tanggal', 'permission_annual_closing_approve', 'permission_annual_closing_request', 'permission_annual_reopen_approve', 'permission_annual_reopen_request', 'permission_period_approve', 'permission_period_exception_approve', 'permission_period_exception_request', 'permission_period_exception_revoke', 'permission_period_init', 'permission_period_lock', 'permission_period_self_approve', 'permission_period_unlock', 'petty_cash_item_prefix', 'pkp_effective_date', 'ppn_rate', 'registry_decorative_cleanup_v1', 'role_templates_seed_version', 'role_templates_seeded', 'status_pemotong_pph21', 'status_pkp', 'tax_profile_locked', 'tax_regime', 'tax_tier']
```
> **Bukti Bahaya Regex Nama (`BankReconciliationPage.jsx:175-185`):**  
> 1. `adminCoa`, `taxCoa`, dan `interestCoa` mencari di `coaOptions` mentah (bukan `quickAdjustCoaOptions`).  
> 2. Regex `interestCoa` (`/jasa.*giro|pendapatan.*bunga|bunga.*bank/i`) cocok dengan `6660015 — Beban PPh Final Bunga Bank` dan `6670010 — Beban Bunga Pinjaman Bank`! Jika `4420010` tidak ada / berganti nama, `interestCoa` otomatis memilih akun **BEBAN** (`6660015`) pada mutasi **MASUK (`CR`)**, memicu penolakan backend atau salah akun diam-diam.  
> 3. `settings` memang belum memiliki key khusus bunga bank / admin bank / PPh bunga bank (sesuai `F-08` & `K-02`).

---

### A.8. Verifikasi Akhir DB Production

Output mentah `Get-FileHash -Algorithm SHA256` setelah seluruh kueri selesai:

```text
Algorithm : SHA256
Hash      : 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Status: **100% IDENTIK** dengan baseline awal.

---

## TAHAP B: ANALISIS DAMPAK & USULAN DESAIN SURGICAL (UNTUK KEPUTUSAN `K-14`)

### B.1. Solusi `F-02` — Refactor `_check_cash_outward_guard` (`core/journal_service.py`)

**Masalah Eksisting (`core/journal_service.py:431-451`):**
1. Mengandalkan `p.kode IN ('11000', '11100') OR c.kode LIKE '11000%' OR c.kode LIKE '11100%'` (hardcode prefix angka). Jika entitas memakai kode COA Kas/Bank di luar prefix tersebut (misal `10101`), guard tidak mengenalinya; sebaliknya jika ada akun non-Kas/Bank berawalan `11000`/`11100`, guard keliru memblokirnya.
2. Memasukkan `settings['akun_kas_kecil']` tanpa mengecek taksonomi, padahal di DB Production `akun_kas_kecil = '1125020'` (`Dana Kerja / Uang Muka Operasional`) ber-`anchor_1 = 'ROLE_ADVANCE_EMPLOYEE'` (bukan `ROLE_CASH_PHYSICAL`), sehingga voucher `KK` pengisian dana kerja (Debit `1125020`, Kredit `1100010`) tertolak meski diizinkan oleh `CoaSelect` (`CASH_OUT_ALLOCATION`).

**Rancangan Perbaikan Surgical (Selaras 100% dengan `_check_cash_inward_guard` `T-01 K-01` & `CoaSelect CASH_BANK`):**
- **Skop Guard:** Tetap pada `(payload.modul or '').strip().upper() == 'KK'` dan mengecualikan reversal (`source_type == 'reversal'`, `reversal_of_kode`, `no_dokumen.startswith('REV-')`). Seluruh modul operasional (`PURCHASE`, `PAYROLL`, `KASKECIL`, `KASBON`, `SALES`, `ASSET`, `INVENTORY`, `TAX`) tidak menggunakan `modul='KK'`, sehingga nol risiko *false positive*.
- **Identifikasi Akun Kas/Bank Berbasis Taksonomi + Registrasi Aktif (Zero Hardcode Prefix):**
  1. Ambil `coa_kode` dari `bank_accounts WHERE is_active = 1 AND coa_kode IS NOT NULL` + `settings WHERE key = 'akun_kas'`.
  2. Query metadata `coa JOIN coa_categories` untuk kode COA di `payload.lines` (`anchor_1`, `is_contra`, `report_type`, `normal_balance`).
  3. Suatu baris adalah **Kas/Bank** apabila:
     `int(meta['is_contra'] or 0) == 0` **DAN** `(line.coa_kode in kas_bank_set or meta['anchor_1'] in {'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT'})` **DAN** `meta['report_type'] == 'BS'` **DAN** `meta['normal_balance'] == 'D'`.
     *(Dengan syarat `is_contra == 0`, `BS`, `D`, akun kontra maupun akun non-Kas/Bank ber-`is_contra=1` tidak pernah lolos sebagai kredit Kas/Bank, sedangkan akun Kas Kecil fisik ber-`ROLE_CASH_PHYSICAL` otomatis terjaring tanpa menarik `1125020 ROLE_ADVANCE_EMPLOYEE` ke `kas_bank_set`.)*
  4. Jika `is_cash_bank`: tolak `HTTP 400` bila `line.debit > from_sen(0)`; tandai `has_kas_kredit = True` bila `line.kredit > from_sen(0)`.
  5. Tolak `HTTP 400` bila `not has_kas_kredit`.
- **Portabilitas SQL:** Hanya memakai `SELECT`, `JOIN`, `IN (...)`, `COALESCE(...)`, `is_active = 1` (100% ANSI-SQL SQLite + PostgreSQL).

---

### B.2. Solusi `F-03` — Pembersihan *Forced PDF Download* di `KasMasukPage.jsx`

**Kondisi Saat Ini:**
- `KasMasukPage.jsx` (`[FULL FROZEN FILE]`) sudah memiliki tombol `Pratinjau` di tabel riwayat (`L292-297`) dan `🧾 Pratinjau Lembar Bukti` di modal detail (`L379-381`) yang membuka `CashDocumentPreviewModal` (A5 Landscape *Screen-First* dengan `window.print()` dan tombol sadar `📄 Unduh PDF Resmi` via `printCashReceipt`).
- Namun `KasMasukPage.jsx` masih menyimpan import `previewCashReceipt` (`L14`), state mati `previewLoading` (`L68`), dan handler mati `handlePreview` (`L141-151`) yang memanggil `previewCashReceipt(detailData.kode)` -> `downloadFile(..., *-PREVIEW.pdf)` (pelanggaran *Screen-First Preview* / *forced PDF download*).

**Rancangan Perbaikan Surgical:**
1. **`frontend-v2/src/pages/KasMasukPage.jsx`** *(wajib otorisasi `[OVERRIDE FROZEN FILE]` di Tahap C)*:
   - Hapus `previewCashReceipt` dari import `../api/cash` (`L14`).
   - Hapus state `previewLoading` (`L68`) dan fungsi `handlePreview` (`L141-151`).
   - Pertahankan `previewSheetOpen`, `CashDocumentPreviewModal` (`L607-613`), dan `openPrint`/`printCashReceipt` (aksi cetak resmi teraudit di dalam modal konfirmasi `L442-457` & modal preview).
2. **`frontend-v2/src/api/cash.js`** *(non-frozen)*:
   - Hapus fungsi `previewCashReceipt` (`L35-39`) karena hasil repo-wide grep membuktikan tidak ada pemanggil lain di `frontend-v2/src/`.
   - *(Catatan: `previewCashDisbursement` di `cash.js:49-53` dan `KasKeluarPage.jsx:14, 66, 134-144` adalah saudara kembar identik; dicatat sebagai **`F-63`** pada seksi B.8 untuk keputusan User apakah ikut dibersihkan di Tahap C atau dipisah).*
3. **`routes/transactions_api.py`**: Tidak perlu diubah; endpoint `/cash-receipt-preview` & `/cash-receipt-print` tetap utuh.

---

### B.3. Solusi `F-05` — Penyelarasan Kontrak Tab Laporan Rekonsiliasi

**Akar Masalah:**
`BankReconciliationPage.jsx` membaca struktur nested `reportData.summary.*` + `reportData.summary.counts.*` dan properti baris berawalan `bank_*` / `gl_*`, sementara `core/reconciliation_service.py:get_reconciliation_report` mengembalikan struktur datar (flat) tanpa `summary`/`counts`, tanpa 5 metrik total mutasi (`bank_total_cr`, `bank_total_db`, `book_total_dr`, `book_total_cr`, `total_bank_statements`), dan memakai nama properti baris berbeda (`tanggal`, `bank_statement_index_id`, `keterangan_bank`, `nominal_bank`, `matched_journal_kode`, `journal_tanggal`, `journal_modul`, `journal_keterangan`, `contra_coa_kode`, `contra_coa_nama`, `nominal_buku`).

**Rancangan Kontrak Tunggal (Backward-Compatible & Nol Ambiguitas):**
1. **`core/reconciliation_service.py` (`get_reconciliation_report`):**
   - Hitung secara eksak di backend (dalam satuan sen integer dulu, baru konversi `from_sen` untuk tampilan Rupiah) dari data periode tersebut:
     - `bank_total_cr_sen`: jumlah `nominal_sen` untuk baris dengan `line_type in ('MATCHED', 'BANK_TIMING')` dan `tipe_mutasi == 'IN'` (serta `bank_total_cr = float(from_sen(...))`).
     - `bank_total_db_sen`: jumlah `nominal_sen` untuk baris dengan `line_type in ('MATCHED', 'BANK_TIMING')` dan `tipe_mutasi == 'OUT'` (serta `bank_total_db = float(from_sen(...))`).
     - `book_total_dr_sen`: jumlah `nominal_sen` untuk baris dengan `line_type in ('MATCHED', 'BOOK_TIMING')` dan `tipe_mutasi == 'IN'` (atau langsung `sum(int(r["debit"]) for r in book_rows)` pada mode `IN_PROGRESS`, yang bernilai identik karena `book_closing = book_opening + book_total_dr - book_total_cr`; konversi via `from_sen`).
     - `book_total_cr_sen`: jumlah `nominal_sen` untuk baris dengan `line_type in ('MATCHED', 'BOOK_TIMING')` dan `tipe_mutasi == 'OUT'` (atau `sum(int(r["kredit"]) for r in book_rows)` pada mode `IN_PROGRESS`).
     - `total_bank_statements = matched_count + bank_timing_count`.
   - Pada setiap item di `lines[]`, tambahkan kolom nominal sisi Bank & GL yang terpisah agar tidak terjadi pencampuran Masuk/Keluar maupun Debet/Kredit:
     - `bank_masuk_sen` / `bank_masuk` (`nominal_sen` jika `line_type != 'BOOK_TIMING'` dan `tipe_mutasi == 'IN'`, else `None`)
     - `bank_keluar_sen` / `bank_keluar` (`nominal_sen` jika `line_type != 'BOOK_TIMING'` dan `tipe_mutasi == 'OUT'`, else `None`)
     - `gl_debet_sen` / `gl_debet` (`nominal_sen` jika `line_type != 'BANK_TIMING'` dan `tipe_mutasi == 'IN'`, else `None`)
     - `gl_kredit_sen` / `gl_kredit` (`nominal_sen` jika `line_type != 'BANK_TIMING'` dan `tipe_mutasi == 'OUT'`, else `None`)
     - *(Tetap pertahankan field eksisting `nominal_bank`, `nominal_buku`, `contra_coa_kode`, `contra_coa_nama`, dll. agar tidak memutus kontrak eksternal bila ada.)*
   - Tambahkan objek `summary` (dan `counts`) di respons `get_reconciliation_report` agar kontrak Kartu 1–4 & filter UI terpenuhi langsung secara konsisten (sambil mempertahankan flat keys root untuk kompatibilitas).
2. **`frontend-v2/src/pages/BankReconciliationPage.jsx`** *(wajib otorisasi `[OVERRIDE FROZEN FILE]`)*:
   - Selaraskan pembacaan `lines[]` (`filteredReportLines`, `reportTotals`, `handleExportCsv`, dan JSX tabel `L1672-1818`) ke satu kontrak deterministik:
     - `row.id` sebagai key (`row.reconciliation_line_id || row.id || ...`),
     - Filter arah `IN` / `OUT` membaca `item.tipe_mutasi === 'IN'` / `'OUT'` (atau `item.bank_masuk > 0` / `item.gl_debet > 0`),
     - Sisi Bank membaca `row.line_type !== 'BOOK_TIMING' ? row.tanggal : null`, `row.bank_statement_index_id`, `row.keterangan_bank`, `row.bank_masuk`, `row.bank_keluar`,
     - Sisi GL membaca `row.matched_journal_kode`, `row.journal_tanggal`, `row.journal_modul`, `row.journal_keterangan`, format gabungan `row.contra_coa_kode ? \`${row.contra_coa_kode}${row.contra_coa_nama ? ' — ' + row.contra_coa_nama : ''}\` : '-'`, `row.gl_debet`, `row.gl_kredit`.
   - Selaraskan teks print header `L1348` agar memakai nama perusahaan dinamis dari `settingsMap` (temuan `F-64`, lihat B.8).

---

### B.4. Solusi `F-06` — Universal COA `_find_contra_coa` & `void_by` User Aktual

1. **`core/reconciliation_service.py:1051-1065` (`_find_contra_coa`):**
   - Hapus filter `AND c.branch_id = jl.branch_id` pada `L1058` menjadi:
     `"LEFT JOIN coa c ON c.kode = jl.coa_kode "`
   - Alasan: sesuai Kontrak Node Identity & Universal COA, master `coa` bersifat universal (tersimpan dengan `branch_id = head_branch_id`, `kode` unik global `TEXT UNIQUE NOT NULL`), sedangkan `journal_lines.branch_id` adalah node transaksi (cabang aktif).
   - *(Tidak ada `JOIN coa` lain di `core/reconciliation_service.py` maupun `banking/` yang memfilter `coa.branch_id`, terbukti dari sapu bersih A.6.2.)*

2. **`core/reconciliation_service.py:645, 718-723` (`execute_unmatch`) & `banking/routes/bank_api_router.py:774-787` (`unmatch_bank_line_endpoint`):**
   - Ubah signature `execute_unmatch(bank_line_kode: str, void_by: str) -> bool` (fail-closed: `actor = _clean_text(void_by)` — jika kosong, `raise ValueError("Identitas pengguna (void_by) wajib diisi")`).
   - Pada `L722`, ganti `void_by="system"` menjadi `void_by=actor`.
   - Pada `banking/routes/bank_api_router.py:785-786`, gunakan helper `_clean_username(user)` (yang sudah tersedia di `L585-589`, melempar `HTTP 401` bila username kosong) lalu teruskan `void_by=actor` ke `execute_unmatch(bank_line_kode=bank_line_kode, void_by=actor)`.
   - *(Sekalian untuk `F-65`: periksa apakah `quick_adjust_endpoint` `L827` & `execute_quick_adjustment` `L452` juga diselaraskan memakai `_clean_username(user)` tanpa fallback `"system"` — lihat B.8).*

---

### B.5. Perbandingan Opsi Desain `F-04` (Untuk Keputusan `K-14`)

Mengingat fakta **`F-08`** (`Pendapatan Bunga Bank` berbagi `ROLE_REVENUE_OTHER` dengan 6 akun lain; `Beban Administrasi Bank` & `Beban PPh Final Bunga Bank` berbagi `ROLE_EXPENSE_OPERATIONAL` dengan 30 beban lain) dan ketetapan **`K-02`** (**dilarang menambah key baru ke `settings`**):

| Aspek | **Opsi 1 (REKOMENDASI): Pure Data-Blind `quickAdjustCoaOptions` + `<SearchableSelect>` (Hapus Total Preset Regex)** | **Opsi 2: Preset Chips Berbasis Riwayat Aktual DB / MRU Tervalidasi (Tanpa Regex Nama & Tanpa `settings` Baru)** | **Opsi 3 (KONTRA / DITOLAK): Tambah `anchor_2` Khusus Bank atau Key `settings` Baru** |
|---|---|---|---|
| **Mekanisme UI** | Hapus `adminCoa`, `taxCoa`, `interestCoa` dan blok tombol *"Preset cepat"* (`L175-185, L1118-1157`). Ganti `<select>` native (`L1164-1175`) dengan komponen `<SearchableSelect>` yang sudah ada di `components/ui/SearchableSelect.jsx`, diisi `quickAdjustCoaOptions` (yang sudah terfilter taksonomi `T-01 K-02`). Pengguna mengetik `"admin"`, `"bunga"`, atau `"pph"` di kolom cari dropdown untuk memilih secara sadar. | Hapus `adminCoa`, `taxCoa`, `interestCoa` regex. Backend/FE mengambil maks 3 `contra_coa` yang **paling sering dipakai** dari riwayat jurnal penyesuaian `bank_statements` (`source_type='bank_statements' AND is_void=0`) untuk cabang aktif, lalu memfilternya melalui `quickAdjustCoaOptions` agar tetap mematuhi arah `CR`/`DB` & blokir `settings`. | Menambah nilai baru di `coa.anchor_2` (mis. `ROLE_BANK_ADMIN`) atau menambah key `settings` (`akun_admin_bank`, `akun_bunga_bank`, `akun_pajak_bunga_bank`). |
| **Kepatuhan Data-Blind & Zero Hardcode** | **100% Patuh.** Nol regex nama akun, nol tebakan, nol hardcode kode/role. | **Patuh**, karena label tombol diambil murni dari `c.kode` & `c.nama` akun yang memang sudah pernah dipilih user sendiri. | **Melanggar `K-02`** (*"Dilarang menambah key baru ke `settings`"*), atau butuh mutasi data master `coa.anchor_2` di DB Production. |
| **Risiko *Silent Wrong-COA*** | **0%.** Pengguna selalu melihat dan memilih langsung dari daftar `quickAdjustCoaOptions`. | **Sangat rendah**, selama riwayat disaring ulang oleh `quickAdjustCoaOptions`; namun pada pemasangan baru (*cold start*, 0 riwayat), chip kosong. | **0%** jika master diisi admin; **macet/kosong** bila master DB belum diisi. |
| **Kompleksitas & *Over-Engineering*** | **Minimal (Paling Bersih).** Perubahan lokal hanya di `BankReconciliationPage.jsx` (~15 baris), memakai `SearchableSelect` yang sudah ada. | **Sedang.** Butuh query agregasi baru + endpoint atau `localStorage` state. | **Tinggi / Di luar mandat.** Menyentuh master DB / `settings_api.py` / `SettingsPage`. |
| **Kesiapan Uji Deterministik** | Langsung dapat diverifikasi penuh tanpa seeding data historis maupun key `settings` baru. | Butuh skenario *cold start* vs *warm history*. | Bergantung seed master DB. |

**Rekomendasi Teknis untuk `K-14`:** Pilih **Opsi 1** (hapus `adminCoa`/`taxCoa`/`interestCoa` + gunakan `<SearchableSelect>` atas `quickAdjustCoaOptions`), karena 100% bebas regex nama, bebas *over-engineering*, patuh `K-02`, dan menghilangkan risiko salah pilih akun `6660015`/`6670010` secara permanen.

---

### B.6. Daftar File Target Tahap C & Status Freeze (`00_SYSTEMATRIBUT/frozen_list.txt`)

| No | File Target | Tiket / Temuan | Fungsi / Bagian Spesifik yang Diubah | Status `frozen_list.txt` | Perlu `[OVERRIDE FROZEN FILE]`? |
|---|---|---|---|---|---|
| 1 | `core/journal_service.py` | `F-02` | `_check_cash_outward_guard` (`L411-468`) | **Tidak** | Tidak |
| 2 | `frontend-v2/src/pages/KasMasukPage.jsx` | `F-03` | Hapus import `previewCashReceipt` (`L14`), state `previewLoading` (`L68`), dan `handlePreview` (`L141-151`) | **Ya** (`L54`) | **YA** |
| 3 | `frontend-v2/src/api/cash.js` | `F-03` | Hapus `previewCashReceipt` (`L35-39`) *(+ `previewCashDisbursement` bila `F-63` disetujui)* | **Tidak** | Tidak |
| 4 | `core/reconciliation_service.py` | `F-05`, `F-06` *(+ `F-65`)* | `_find_contra_coa` (`L1058`), `execute_unmatch` (`L645, L722`), `get_reconciliation_report` (`L1068-1385`) *(+ `execute_quick_adjustment` `L452` bila `F-65` disetujui)* | **Tidak** | Tidak |
| 5 | `banking/routes/bank_api_router.py` | `F-06` *(+ `F-65`)* | `unmatch_bank_line_endpoint` (`L774-787`) *(+ `quick_adjust_endpoint` `L827` bila `F-65` disetujui)* | **Ya** (`L60`) | **YA** |
| 6 | `frontend-v2/src/pages/BankReconciliationPage.jsx` | `F-04`, `F-05` *(+ `F-64`)* | Hapus `adminCoa`/`taxCoa`/`interestCoa` & preset regex (`L175-185, L1118-1157`), pakai `SearchableSelect` (`L1164-1175`); selaraskan properti `filteredReportLines`/`reportTotals`/`handleExportCsv`/Tab `REPORT` (`L269-382, L1340-1855`) *(+ nama perusahaan dinamis `L1348` bila `F-64` disetujui)* | **Ya** (`L67`) | **YA** |
| 7 | `tests/test_t11_kas_bank_rekon.py` | Uji Terisolasi | Berkas uji baru (SQLite `:memory:`/`tmp_path`, data sintetik netral) | **Tidak** (Baru) | Tidak |

*(Catatan: `migrations/runner.py` dan `dbx\coffee - REMBRANDT.db` **TIDAK DISENTUH**. Berkas `KasKeluarPage.jsx` [`F-63`] hanya dimasukkan bila User secara eksplisit menyetujui pencakupannya di `K-14`.)*

---

### B.7. Rencana Uji Terisolasi (`tests/test_t11_kas_bank_rekon.py`)

Seluruh pengujian dijalankan pada database terisolasi (`tmp_path` / `:memory:` dibangun dari `migrations.runner`) dengan kode COA & rekening sintetik netral (bebas ketergantungan prefix `'11000'`/`'11100'` maupun data production):

1. **Skenario `F-02` (`_check_cash_outward_guard` Berbasis Taksonomi):**
   - `test_kk_accepts_non_11000_taxonomy_cash_bank`: Buat akun Kas/Bank sintetik berkode `'10101'` (`ROLE_CASH_PHYSICAL`, `BS`, `D`, `is_contra=0`) dan `'10202'` (`ROLE_BANK_ACCOUNT`, `BS`, `D`, `is_contra=0`, terdaftar di `bank_accounts`). Posting `KK` kredit `'10101'` / `'10202'` dan debit akun beban `'60101'` -> **SUKSES**.
   - `test_kk_allows_debit_imprest_advance_akun_kas_kecil`: Set `settings['akun_kas_kecil']` ke akun `'11999'` bertaksonomi `ROLE_ADVANCE_EMPLOYEE` (`BS`, `D`, `is_contra=0`). Posting `KK` debit `'11999'` (isi dana kerja) dan kredit `'10101'` (`ROLE_CASH_PHYSICAL`) -> **SUKSES** (tidak terkena *false positive* seperti guard lama).
   - `test_kk_rejects_debit_cash_bank`: Posting `KK` dengan `'10101'` (`ROLE_CASH_PHYSICAL`) di posisi DEBIT -> **DITOLAK HTTP 400**.
   - `test_kk_rejects_non_cash_bank_credit_and_contra_account`: Posting `KK` dengan kredit hanya akun hutang/beban atau akun kontra (`is_contra=1`) tanpa Kas/Bank di posisi Kredit -> **DITOLAK HTTP 400**.
   - `test_kk_reversal_bypass_preserved`: Void `KK` via `void_journal` (`source_type='reversal'`) tetap diizinkan meski membalik posisi Kas/Bank ke DEBIT -> **SUKSES**.

2. **Skenario `F-05` (`get_reconciliation_report` Kontrak Lengkap):**
   - `test_reconciliation_report_in_progress_and_finalized_contract`: Siapkan mutasi bank (`CR` & `DB`), sebagian `MATCHED` dengan jurnal GL periode aktif, sebagian `BANK_TIMING` (`STAGING`), dan jurnal GL belum tercatat di bank (`BOOK_TIMING`). Verifikasi baik mode `IN_PROGRESS` maupun `FINALIZED`:
     - `summary` & `summary.counts` terisi akurat (`bank_total_cr`, `bank_total_db`, `book_total_dr`, `book_total_cr`, `matched_pairs_count`, `unmatched_bank_count`, `unmatched_book_count`, `total_bank_statements`, `difference`).
     - Setiap baris di `lines` memiliki `bank_masuk`/`bank_keluar` dan `gl_debet`/`gl_kredit` bernilai akurat sesuai `line_type` & `tipe_mutasi`, tidak tertukar Masuk vs Keluar maupun Debet vs Kredit.

3. **Skenario `F-06` (`_find_contra_coa` Universal COA & `execute_unmatch` `void_by`):**
   - `test_find_contra_coa_resolves_across_branch_universal_coa`: Simulasikan Master `coa` berada di node Kantor Pusat (`branch_id = 10000`, `head_branch_id = 10000`), sedangkan transaksi `bank_accounts`, `bank_statements`, `journal_header`, dan `journal_lines` berada di node Cabang (`current_branch_id = 10001`). Jalankan `get_reconciliation_report` -> `contra_coa_kode` dan `contra_coa_nama` **WAJIB ter-resolve penuh** (tidak kosong).
   - `test_unmatch_records_actual_actor_void_by_not_system`: Jalankan `execute_quick_adjustment` (user `'akuntan_andi'`), lalu batalkan lewat `unmatch_bank_line_endpoint` / `execute_unmatch(..., void_by='auditor_budi')`. Verifikasi `journal_header.is_void = 1`, `journal_header.void_by == 'auditor_budi'` (bukan `'system'`), jurnal reversal `REV-...` ber-`created_by == 'auditor_budi'`, dan pemanggilan `execute_unmatch` dengan `void_by=""` ditolak (`ValueError` / `HTTP 401`).

4. **Regresi Penuh Suite Eksisting:**
   - Jalankan `py -m pytest tests/ -v` untuk memastikan **seluruh 51 test eksisting** + seluruh test baru `T-11` lulus (`100% PASSED`), plus `npx vite build` di `frontend-v2/` (0 error).

---

### B.8. Temuan Sampingan Baru (Dalam Ruang Lingkup Pembacaan)

| ID | Lokasi File & Baris | Deskripsi Fakta Verbatim | Rekomendasi Penanganan |
|---|---|---|---|
| **F-63** | `frontend-v2/src/pages/KasKeluarPage.jsx:14, 66, 134-144`<br>`frontend-v2/src/api/cash.js:49-53` | Saudara kembar persis dari `F-03`: `KasKeluarPage.jsx` (`[FULL FROZEN FILE]`) masih mengimpor `previewCashDisbursement`, menyimpan state mati `previewLoading`, dan handler mati `handlePreview` yang memanggil `downloadFile(..., *-PREVIEW.pdf)`, padahal seluruh tombol UI sudah memakai `CashDocumentPreviewModal`. | Minta konfirmasi User di `K-14` apakah ikut dibersihkan bersamaan dengan `F-03` di Tahap C (butuh `[OVERRIDE FROZEN FILE]` `KasKeluarPage.jsx`) atau dipisah ke antrean berikutnya. |
| **F-64** | `frontend-v2/src/pages/BankReconciliationPage.jsx:1348` | Header cetak layar (`print-only`) di Tab Laporan Rekonsiliasi men-hardcode nama entitas `"PT CEPLOK · SISTEM INFORMASI AKUNTANSI ERP"`, padahal `settingsMap` sudah dimuat di `L100, L127-134` (dan di DB Production `settings.company_name = 'Rembrandt Interior'`). | Karena `BankReconciliationPage.jsx` sudah dibuka di Tahap C (`F-04`/`F-05`), ganti ke `(settingsMap?.company_name \|\| 'Perusahaan')` bila disetujui di `K-14`. |
| **F-65** | `core/reconciliation_service.py:452`<br>`banking/routes/bank_api_router.py:827` | Pada `execute_quick_adjustment` (`L452`: `user_name: str = "system"`) dan `quick_adjust_endpoint` (`L827`: `user_name=user.get("username", "system")`), masih ada fallback `"system"` yang berpotensi menutupi sesi token tidak valid (saudara kembar `F-06` di file & modul yang sama). | Karena kedua file sudah disentuh untuk `F-06`, ubah `quick_adjust_endpoint` memakai `_clean_username(user)` (`L585`) dan jadikan `user_name` non-empty fail-closed di `execute_quick_adjustment` bila disetujui di `K-14`. |

---

**STOP DI SINI.** Dokumen audit & usulan desain Tahap A & B selesai ditulis secara read-only. Menunggu keputusan User (**`K-14`**) dan otorisasi eksplisit sebelum memulai Tahap C.
