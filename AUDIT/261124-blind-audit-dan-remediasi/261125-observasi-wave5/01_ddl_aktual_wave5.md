# 01 — DDL Aktual DBV-87 (migrations/runner.py)
Sumber tunggal: `migrations/runner.py` (mode READ-ONLY, tanpa pemotongan `...`).

## `period_lock` (`migrations/runner.py` L250-L268)

```sql
 250:     CREATE TABLE IF NOT EXISTS period_lock (
 251:         periode       TEXT NOT NULL,
 252:         branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
 253:         status        TEXT DEFAULT 'OPEN' CHECK (status IN ('OPEN','PENDING_APPROVAL','LOCKED')),
 254:         locked_by     TEXT DEFAULT '',
 255:         locked_at     TEXT DEFAULT '',
 256:         approved_by   TEXT DEFAULT '',
 257:         approved_at   TEXT DEFAULT '',
 258:         unlocked_by   TEXT DEFAULT '',
 259:         unlocked_at   TEXT DEFAULT '',
 260:         unlock_reason TEXT DEFAULT '',
 261:         notes         TEXT DEFAULT '',
 262:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
 263:         created_by    TEXT DEFAULT 'system',
 264:         updated_at    TEXT DEFAULT NULL,
 265:         updated_by    TEXT DEFAULT NULL,
 266:         link_02       TEXT DEFAULT NULL,
 267:         PRIMARY KEY (periode, branch_id)
 268:     );
```

## `period_close_exceptions (+ uq_period_exception_active)` (`migrations/runner.py` L270-L308)

```sql
 270:     CREATE TABLE IF NOT EXISTS period_close_exceptions (
 271:         kode                 TEXT PRIMARY KEY NOT NULL,
 272:         periode              TEXT NOT NULL,
 273:         branch_id            INTEGER NOT NULL REFERENCES branches(branch_id),
 274:         exception_type       TEXT NOT NULL,
 275:         source_type          TEXT NOT NULL,
 276:         source_kode          TEXT NOT NULL,
 277:         reason               TEXT NOT NULL,
 278:         evidence_ref         TEXT NOT NULL,
 279:         status               TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'REVOKED')),
 280:         requested_by         TEXT NOT NULL,
 281:         requested_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 282:         approved_by          TEXT DEFAULT NULL,
 283:         approved_at          TEXT DEFAULT NULL,
 284:         decision_note        TEXT DEFAULT NULL,
 285:         revoked_by           TEXT DEFAULT NULL,
 286:         revoked_at           TEXT DEFAULT NULL,
 287:         revoke_reason        TEXT DEFAULT NULL,
 288:         version              INTEGER NOT NULL DEFAULT 1,
 289:         created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 290:         created_by           TEXT DEFAULT 'system',
 291:         updated_at           TEXT DEFAULT NULL,
 292:         updated_by           TEXT DEFAULT NULL,
 293:         anchor_1             TEXT DEFAULT NULL,
 294:         anchor_2             TEXT DEFAULT NULL,
 295:         link_01              TEXT DEFAULT NULL,
 296:         link_02              TEXT DEFAULT NULL,
 297:         CONSTRAINT chk_period_exc_pair CHECK (
 298:             (exception_type = 'BANK_UNRECONCILED' AND source_type = 'bank_statements') OR
 299:             (exception_type = 'KASBON_OUTSTANDING' AND source_type = 'kasbon')
 300:         ),
 301:         CONSTRAINT chk_period_exc_revoked CHECK (
 302:             status != 'REVOKED' OR (revoked_by IS NOT NULL AND revoked_at IS NOT NULL AND TRIM(revoke_reason) != '')
 303:         )
 304:     );
 305: 
 306:     CREATE UNIQUE INDEX IF NOT EXISTS uq_period_exception_active 
 307:     ON period_close_exceptions (periode, branch_id, exception_type, source_kode) 
 308:     WHERE status IN ('PENDING', 'APPROVED');
```

## `annual_closings` (`migrations/runner.py` L310-L340)

```sql
 310:     CREATE TABLE IF NOT EXISTS annual_closings (
 311:         kode                     TEXT PRIMARY KEY NOT NULL,
 312:         fiscal_year              INTEGER NOT NULL,
 313:         branch_id                INTEGER NOT NULL REFERENCES branches(branch_id),
 314:         status                   TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL', 'REOPENED')),
 315:         closing_journal_1_kode   TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
 316:         closing_journal_2_kode   TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
 317:         journal_2_disposition    TEXT NOT NULL DEFAULT 'NONE' CHECK (journal_2_disposition IN ('POSTED', 'NOT_REQUIRED_ZERO_BALANCE', 'NONE')),
 318:         reversal_journal_2_kode  TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
 319:         reversal_journal_1_kode  TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
 320:         requested_by             TEXT DEFAULT NULL,
 321:         requested_at             TEXT DEFAULT NULL,
 322:         approved_by              TEXT DEFAULT NULL,
 323:         approved_at              TEXT DEFAULT NULL,
 324:         reopen_requested_by      TEXT DEFAULT NULL,
 325:         reopen_requested_at      TEXT DEFAULT NULL,
 326:         reopen_approved_by       TEXT DEFAULT NULL,
 327:         reopen_approved_at       TEXT DEFAULT NULL,
 328:         reopen_reason            TEXT DEFAULT NULL,
 329:         reopen_evidence          TEXT DEFAULT NULL,
 330:         version                  INTEGER NOT NULL DEFAULT 1,
 331:         created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 332:         created_by               TEXT DEFAULT 'system',
 333:         updated_at               TEXT DEFAULT NULL,
 334:         updated_by               TEXT DEFAULT NULL,
 335:         anchor_1                 TEXT DEFAULT NULL,
 336:         anchor_2                 TEXT DEFAULT NULL,
 337:         link_01                  TEXT DEFAULT NULL,
 338:         link_02                  TEXT DEFAULT NULL,
 339:         UNIQUE (fiscal_year, branch_id)
 340:     );
```

## `coa_categories` (`migrations/runner.py` L405-L422)

```sql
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
```

## `coa (+ indexes)` (`migrations/runner.py` L424-L449)

```sql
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

## `cost_centers` (`migrations/runner.py` L451-L474)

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

## `journal_header (+ indexes)` (`migrations/runner.py` L544-L583)

```sql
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
```

## `journal_lines (+ indexes)` (`migrations/runner.py` L585-L608)

```sql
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

## `saldo_awal` (`migrations/runner.py` L627-L640)

```sql
 627:     CREATE TABLE IF NOT EXISTS saldo_awal (
 628:         branch_id  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
 629:         coa_kode   TEXT    NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
 630:         periode    TEXT    NOT NULL,
 631:         debit      INTEGER NOT NULL DEFAULT 0,
 632:         kredit     INTEGER NOT NULL DEFAULT 0,
 633:         created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 634:         created_by TEXT DEFAULT 'system',
 635:         updated_at TEXT DEFAULT NULL,
 636:         updated_by TEXT DEFAULT 'system',
 637:         link_01 TEXT DEFAULT NULL,
 638:         link_02 TEXT DEFAULT NULL,
 639:         PRIMARY KEY (branch_id, coa_kode, periode)
 640:     );
```

## `bank_accounts` (`migrations/runner.py` L672-L687)

```sql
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
```

## `bank_statements (+ indexes)` (`migrations/runner.py` L689-L734, L765-L770)

```sql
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

 765:     CREATE INDEX IF NOT EXISTS idx_bs_auto_match
 766:         ON bank_statements(branch_id, arah, status, nominal, tanggal, index_id);
 767:     CREATE INDEX IF NOT EXISTS idx_bs_owner
 768:         ON bank_statements(branch_id, ref_module, ref_kode, status);
 769:     CREATE INDEX IF NOT EXISTS idx_bs_account_hash
 770:         ON bank_statements(account_id, content_hash);
```

## `bank_reconciliation_header` (`migrations/runner.py` L794-L831)

```sql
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
```

## `bank_reconciliation_lines (+ indexes)` (`migrations/runner.py` L850-L881)

```sql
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

## `upah_header` (`migrations/runner.py` L1019-L1045)

```sql
1019:     CREATE TABLE IF NOT EXISTS upah_header (
1020:         kode        TEXT PRIMARY KEY NOT NULL,
1021:         tanggal     TEXT NOT NULL,
1022:         group_id    INTEGER NOT NULL REFERENCES labor_groups(id),
1023:         cost_center TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
1024:         tipe_upah   TEXT DEFAULT 'HARIAN',
1025:         tgl_mulai   TEXT DEFAULT '',
1026:         tgl_akhir   TEXT DEFAULT '',
1027:         keterangan  TEXT DEFAULT '',
1028:         status      TEXT DEFAULT 'Posted',
1029:         payment_status      TEXT DEFAULT 'Unpaid',
1030:         journal_ref_posting_kode TEXT DEFAULT NULL,
1031:         journal_ref_payment_kode TEXT DEFAULT NULL,
1032:         anchor_1            TEXT DEFAULT NULL,
1033:         anchor_2            TEXT DEFAULT NULL,
1034:         created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
1035:         created_by  TEXT DEFAULT 'system',
1036:         updated_at  TEXT DEFAULT NULL,
1037:         updated_by  TEXT DEFAULT NULL,
1038:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1039:         link_01 TEXT DEFAULT NULL,
1040:         is_synced  INTEGER NOT NULL DEFAULT 0,
1041:         synced_at  TEXT DEFAULT NULL,
1042:         link_02 TEXT DEFAULT NULL,
1043:     print_count INTEGER DEFAULT 0,
1044:     last_printed_at TEXT DEFAULT ''
1045:     );
```

## `upah_lines` (`migrations/runner.py` L1047-L1080)

```sql
1047:     CREATE TABLE IF NOT EXISTS upah_lines (
1048:         header_kode         TEXT NOT NULL REFERENCES upah_header(kode) ON DELETE RESTRICT,
1049:         id                  INTEGER NOT NULL,
1050:         member_id           INTEGER NOT NULL REFERENCES labor_members(id),
1051:         worker_kode         TEXT DEFAULT NULL,
1052:         hari_kerja          REAL DEFAULT 0,
1053:         hari_kerja_aktual   REAL DEFAULT 0,
1054:         upah_harian_default INTEGER DEFAULT 0,
1055:         upah_pokok          INTEGER DEFAULT 0,
1056:         lembur_jam          REAL DEFAULT 0,
1057:         upah_lembur_default INTEGER DEFAULT 0,
1058:         lembur              INTEGER DEFAULT 0,
1059:         uang_makan          INTEGER DEFAULT 0,
1060:         uang_transport      INTEGER DEFAULT 0,
1061:         uang_lain           INTEGER DEFAULT 0,
1062:         uang_lain_ket       TEXT DEFAULT '',
1063:         pot_kasbon          INTEGER DEFAULT 0,
1064:         pot_lain            INTEGER DEFAULT 0,
1065:         pot_lain_ket        TEXT DEFAULT '',
1066:         created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
1067:         created_by          TEXT DEFAULT 'system',
1068:         updated_at          TEXT DEFAULT NULL,
1069:         updated_by          TEXT DEFAULT NULL,
1070:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1071:         link_01 TEXT DEFAULT NULL,
1072:         pot_bpjs_kes    INTEGER DEFAULT 0,
1073:         pot_bpjs_tk     INTEGER DEFAULT 0,
1074:         pot_pph21       INTEGER DEFAULT 0,
1075:         pph21_refund_sen INTEGER NOT NULL DEFAULT 0,
1076:         pot_bpjs_tk_jht INTEGER DEFAULT 0,
1077:         pot_bpjs_tk_jp  INTEGER DEFAULT 0,
1078:         link_02 TEXT DEFAULT NULL,
1079:         PRIMARY KEY (header_kode, id)
1080:     );
```

## `gaji_header` (`migrations/runner.py` L1093-L1115)

```sql
1093:     CREATE TABLE IF NOT EXISTS gaji_header (
1094:         kode       TEXT PRIMARY KEY NOT NULL,
1095:         periode    TEXT NOT NULL,
1096:         tanggal    TEXT NOT NULL,
1097:         keterangan TEXT DEFAULT '',
1098:         status     TEXT DEFAULT 'Posted',
1099:         payment_status      TEXT DEFAULT 'Unpaid',
1100:         journal_ref_posting_kode TEXT DEFAULT NULL,
1101:         journal_ref_payment_kode TEXT DEFAULT NULL,
1102:         anchor_1            TEXT DEFAULT NULL,
1103:         anchor_2            TEXT DEFAULT NULL,
1104:         created_at TEXT DEFAULT CURRENT_TIMESTAMP,
1105:         created_by TEXT DEFAULT 'system',
1106:         updated_at TEXT DEFAULT NULL,
1107:         updated_by TEXT DEFAULT NULL,
1108:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1109:         link_01 TEXT DEFAULT NULL,
1110:         is_synced  INTEGER NOT NULL DEFAULT 0,
1111:         synced_at  TEXT DEFAULT NULL,
1112:         link_02 TEXT DEFAULT NULL,
1113:     print_count INTEGER DEFAULT 0,
1114:     last_printed_at TEXT DEFAULT ''
1115:     );
```

## `gaji_lines` (`migrations/runner.py` L1117-L1154)

```sql
1117:     CREATE TABLE IF NOT EXISTS gaji_lines (
1118:         header_kode    TEXT NOT NULL REFERENCES gaji_header(kode)  ON DELETE RESTRICT,
1119:         id             INTEGER NOT NULL,
1120:         employee_kode  TEXT NOT NULL REFERENCES employees(kode)    ON DELETE RESTRICT,
1121:         gaji_pokok     INTEGER DEFAULT 0,
1122:         tunj_jabatan   INTEGER DEFAULT 0,
1123:         tunj_makan     INTEGER DEFAULT 0,
1124:         tunj_transport INTEGER DEFAULT 0,
1125:         lembur         INTEGER DEFAULT 0,
1126:         tunj_lain      INTEGER DEFAULT 0,
1127:         tunj_lain_ket  TEXT DEFAULT '',
1128:         pot_bpjs_kes   INTEGER DEFAULT 0,
1129:         pot_bpjs_tk    INTEGER DEFAULT 0,
1130:         pot_pph21      INTEGER DEFAULT 0,
1131:         pph21_refund_sen INTEGER NOT NULL DEFAULT 0,
1132:         pot_kasbon     INTEGER DEFAULT 0,
1133:         pot_lain       INTEGER DEFAULT 0,
1134:         pot_lain_ket   TEXT DEFAULT '',
1135:         hari_kerja     REAL DEFAULT 0,
1136:         created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
1137:         created_by     TEXT DEFAULT 'system',
1138:         updated_at     TEXT DEFAULT NULL,
1139:         updated_by     TEXT DEFAULT NULL,
1140:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1141:         link_01 TEXT DEFAULT NULL,
1142:         lembur_jam         REAL    DEFAULT 0,
1143:         hari_kerja_aktual  REAL    DEFAULT 0,
1144:         pot_bpjs_tk_jht    INTEGER DEFAULT 0,
1145:         pot_bpjs_tk_jp     INTEGER DEFAULT 0,
1146:         pot_bpjs_kes_er    INTEGER DEFAULT 0,
1147:         pot_bpjs_tk_er     INTEGER DEFAULT 0,
1148:         pot_bpjs_tk_jht_er INTEGER DEFAULT 0,
1149:         pot_bpjs_tk_jp_er  INTEGER DEFAULT 0,
1150:         pot_bpjs_tk_jkk_er INTEGER DEFAULT 0,
1151:         pot_bpjs_tk_jkm_er INTEGER DEFAULT 0,
1152:         link_02 TEXT DEFAULT NULL,
1153:         PRIMARY KEY (header_kode, id)
1154:     );
```

## `gaji_mingguan_header` (`migrations/runner.py` L1156-L1180)

```sql
1156:     CREATE TABLE IF NOT EXISTS gaji_mingguan_header (
1157:         kode       TEXT PRIMARY KEY NOT NULL,
1158:         minggu_ke  TEXT NOT NULL,
1159:         tgl_mulai  TEXT NOT NULL,
1160:         tgl_akhir  TEXT NOT NULL,
1161:         tanggal    TEXT NOT NULL,
1162:         keterangan TEXT DEFAULT '',
1163:         status     TEXT DEFAULT 'Posted',
1164:         payment_status      TEXT DEFAULT 'Unpaid',
1165:         journal_ref_posting_kode TEXT DEFAULT NULL,
1166:         journal_ref_payment_kode TEXT DEFAULT NULL,
1167:         anchor_1            TEXT DEFAULT NULL,
1168:         anchor_2            TEXT DEFAULT NULL,
1169:         created_at TEXT DEFAULT CURRENT_TIMESTAMP,
1170:         created_by TEXT DEFAULT 'system',
1171:         updated_at TEXT DEFAULT NULL,
1172:         updated_by TEXT DEFAULT NULL,
1173:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1174:         link_01 TEXT DEFAULT NULL,
1175:         is_synced  INTEGER NOT NULL DEFAULT 0,
1176:         synced_at  TEXT DEFAULT NULL,
1177:         link_02 TEXT DEFAULT NULL,
1178:     print_count INTEGER DEFAULT 0,
1179:     last_printed_at TEXT DEFAULT ''
1180:     );
```

## `gaji_mingguan_lines` (`migrations/runner.py` L1182-L1200)

```sql
1182:     CREATE TABLE IF NOT EXISTS gaji_mingguan_lines (
1183:         header_kode     TEXT NOT NULL REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT,
1184:         id              INTEGER NOT NULL,
1185:         employee_kode   TEXT NOT NULL REFERENCES employees(kode)            ON DELETE RESTRICT,
1186:         hari_masuk      REAL DEFAULT 0,
1187:         insentif_harian INTEGER DEFAULT 0,
1188:         total_insentif  INTEGER DEFAULT 0,
1189:         bbm_parkir      INTEGER DEFAULT 0,
1190:         lembur_jam      REAL DEFAULT 0,
1191:         lembur_rate     INTEGER DEFAULT 0,
1192:         total_lembur    INTEGER DEFAULT 0,
1193:         pot_kasbon      INTEGER DEFAULT 0,
1194:         pot_lain        INTEGER DEFAULT 0,
1195:         pot_lain_ket    TEXT DEFAULT '',
1196:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1197:         link_01 TEXT DEFAULT NULL,
1198:         link_02 TEXT DEFAULT NULL,
1199:         PRIMARY KEY (header_kode, id)
1200:     );
```

## `kasbon` (`migrations/runner.py` L1202-L1244)

```sql
1202:     CREATE TABLE IF NOT EXISTS kasbon (
1203:         kode           TEXT PRIMARY KEY NOT NULL,
1204:         tanggal        TEXT NOT NULL,
1205:         tipe           TEXT NOT NULL DEFAULT 'HUTANG',
1206:         employee_kode  TEXT DEFAULT NULL REFERENCES employees(kode)      ON DELETE SET NULL,
1207:         worker_kode    TEXT DEFAULT NULL REFERENCES workers(kode)  ON DELETE SET NULL,
1208:         vendor_kode    TEXT DEFAULT NULL REFERENCES vendors(kode)        ON DELETE SET NULL,
1209:         nama_penerima  TEXT DEFAULT '',
1210:         cost_center    TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1211:         nominal        INTEGER NOT NULL DEFAULT 0,
1212:         keterangan     TEXT DEFAULT '',
1213:         status         TEXT NOT NULL DEFAULT 'DRAFT'
1214:                        CHECK(status IN ('DRAFT','APPROVED','POSTED','LUNAS','VOID')),
1215:         no_ref_eksternal TEXT DEFAULT '',
1216:         ref_bank_index TEXT DEFAULT NULL,
1217:         jatuh_tempo    TEXT DEFAULT '',
1218:         created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
1219:         created_by     TEXT DEFAULT 'system',
1220:         approved_at    TEXT DEFAULT NULL,
1221:         approved_by    TEXT DEFAULT NULL,
1222:         posted_at      TEXT DEFAULT '',
1223:         posted_by      TEXT DEFAULT '',
1224:         void_at        TEXT DEFAULT NULL,
1225:         void_by        TEXT DEFAULT NULL,
1226:         void_reason    TEXT DEFAULT '',
1227:         updated_at     TEXT DEFAULT NULL,
1228:         updated_by     TEXT DEFAULT NULL,
1229:         version        INTEGER NOT NULL DEFAULT 1,
1230:         is_active      INTEGER DEFAULT 1,
1231:         anchor_1       TEXT DEFAULT NULL,
1232:         anchor_2       TEXT DEFAULT NULL,
1233:         branch_id      INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1234:         bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
1235:         sumber_dana_kode  TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
1236:         link_01        TEXT DEFAULT NULL,
1237:         is_synced      INTEGER NOT NULL DEFAULT 0,
1238:         synced_at      TEXT DEFAULT NULL,
1239:         link_02        TEXT DEFAULT NULL,
1240:         print_count INTEGER DEFAULT 0,
1241:         last_printed_at TEXT DEFAULT '',
1242:         FOREIGN KEY (ref_bank_index, branch_id)
1243:             REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT
1244:     );
```

## `purchase_invoices` (`migrations/runner.py` L1386-L1423)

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
```

## `purchase_invoice_lines` (`migrations/runner.py` L1425-L1444)

```sql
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

## `purchase_invoice_line_taxes` (`migrations/runner.py` L1446-L1454)

```sql
1446:     CREATE TABLE IF NOT EXISTS purchase_invoice_line_taxes (
1447:         invoice_kode  TEXT NOT NULL,
1448:         line_id       INTEGER NOT NULL,
1449:         tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
1450:         tax_nominal   INTEGER NOT NULL DEFAULT 0,
1451:         link_02 TEXT DEFAULT NULL,
1452:         PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
1453:         FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
1454:     );
```

## `sales_invoices` (`migrations/runner.py` L1456-L1490)

```sql
1456:     CREATE TABLE IF NOT EXISTS sales_invoices (
1457:         kode          TEXT PRIMARY KEY NOT NULL,
1458:         tanggal       TEXT NOT NULL,
1459:         tanggal_jatuh TEXT DEFAULT '',
1460:         customer_kode TEXT NOT NULL REFERENCES customers(kode),
1461:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1462:         mata_uang_kode TEXT DEFAULT 'IDR',
1463:         kurs          TEXT NOT NULL DEFAULT '1.00',
1464:         total_before_tax INTEGER NOT NULL DEFAULT 0,
1465:         total_tax     INTEGER NOT NULL DEFAULT 0,
1466:         total         INTEGER NOT NULL DEFAULT 0,
1467:         payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
1468:         status        TEXT DEFAULT 'OUTSTANDING',
1469:         location_kode TEXT DEFAULT '',
1470:         keterangan    TEXT DEFAULT '',
1471:         journal_kode  TEXT DEFAULT '',
1472:         no_surat_jalan TEXT DEFAULT '',
1473:         no_ref_eksternal TEXT DEFAULT '',
1474:         no_faktur_pajak  TEXT DEFAULT '',
1475:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
1476:         created_by    TEXT DEFAULT 'system',
1477:         updated_at    TEXT DEFAULT NULL,
1478:         updated_by    TEXT DEFAULT NULL,
1479:         version       INTEGER NOT NULL DEFAULT 1,
1480:         is_active     INTEGER DEFAULT 1,
1481:         anchor_1      TEXT DEFAULT NULL,
1482:         anchor_2      TEXT DEFAULT NULL,
1483:         branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1484:         link_01       TEXT DEFAULT NULL,
1485:         is_synced     INTEGER NOT NULL DEFAULT 0,
1486:         synced_at     TEXT DEFAULT NULL,
1487:         link_02       TEXT DEFAULT NULL,
1488:     print_count INTEGER DEFAULT 0,
1489:     last_printed_at TEXT DEFAULT ''
1490:     );
```

## `sales_invoice_lines` (`migrations/runner.py` L1492-L1509)

```sql
1492:     CREATE TABLE IF NOT EXISTS sales_invoice_lines (
1493:         header_kode TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
1494:         id          INTEGER NOT NULL,
1495:         coa_kode    TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
1496:         cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1497:         nominal     INTEGER NOT NULL DEFAULT 0,
1498:         nominal_diskon INTEGER DEFAULT 0,
1499:         diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
1500:         keterangan  TEXT DEFAULT '',
1501:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
1502:         lot_id       INTEGER DEFAULT NULL REFERENCES inv_lots(id) ON DELETE RESTRICT,
1503:         qty          REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0),
1504:         satuan       TEXT DEFAULT '',
1505:         branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1506:         created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
1507:         link_02 TEXT DEFAULT NULL,
1508:         PRIMARY KEY (header_kode, id)
1509:     );
```

## `purchase_orders` (`migrations/runner.py` L1536-L1559)

```sql
1536:     CREATE TABLE IF NOT EXISTS purchase_orders (
1537:         kode          TEXT PRIMARY KEY NOT NULL,
1538:         tanggal       TEXT NOT NULL,
1539:         tanggal_jatuh TEXT DEFAULT '',
1540:         vendor_kode   TEXT NOT NULL REFERENCES vendors(kode),
1541:         payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
1542:         tanggal_target_kirim TEXT DEFAULT '',
1543:         alamat_pengiriman TEXT DEFAULT '',
1544:         cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1545:         total         INTEGER NOT NULL DEFAULT 0,
1546:         status        TEXT DEFAULT 'DRAFT',
1547:         keterangan    TEXT DEFAULT '',
1548:         created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
1549:         created_by    TEXT DEFAULT 'system',
1550:         is_synced     INTEGER NOT NULL DEFAULT 0,
1551:         synced_at     TEXT DEFAULT NULL,
1552:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1553:         link_01 TEXT DEFAULT NULL,
1554:         link_02 TEXT DEFAULT NULL,
1555:     anchor_1 TEXT DEFAULT NULL,
1556:     anchor_2 TEXT DEFAULT NULL,
1557:     print_count INTEGER DEFAULT 0,
1558:     last_printed_at TEXT DEFAULT ''
1559:     );
```

## `purchase_order_lines` (`migrations/runner.py` L1561-L1576)

```sql
1561:     CREATE TABLE IF NOT EXISTS purchase_order_lines (
1562:         header_kode TEXT NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE,
1563:         id          INTEGER NOT NULL,
1564:         keterangan  TEXT DEFAULT '',
1565:         harga       INTEGER DEFAULT 0,
1566:         coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
1567:         cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
1568:         inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
1569:         lot_id       INTEGER REFERENCES inv_lots(id),
1570:         qty          REAL,
1571:         satuan       TEXT,
1572:         rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
1573:         rab_ref_meta  TEXT DEFAULT '',
1574:         link_02 TEXT DEFAULT NULL,
1575:         PRIMARY KEY (header_kode, id)
1576:     );
```

## `payment_out_header` (`migrations/runner.py` L1689-L1716)

```sql
1689:     CREATE TABLE IF NOT EXISTS payment_out_header (
1690:         kode               TEXT PRIMARY KEY NOT NULL,
1691:         tanggal            TEXT NOT NULL,
1692:         vendor_kode        TEXT DEFAULT NULL REFERENCES vendors(kode),
1693:         employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
1694:         worker_kode        TEXT DEFAULT NULL REFERENCES workers(kode),
1695:         payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
1696:         bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode), -- opsional, untuk pembayaran via bank
1697:         mata_uang_kode     TEXT DEFAULT 'IDR',
1698:         kurs               TEXT NOT NULL DEFAULT '1.00',
1699:         nominal_total      INTEGER NOT NULL DEFAULT 0,
1700:         keterangan         TEXT DEFAULT '',
1701:         no_ref_eksternal   TEXT DEFAULT '',
1702:         journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
1703:         status             TEXT DEFAULT 'DRAFT',
1704:         sumber_dana_kode   TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
1705:         status_pencairan   TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
1706:                            CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
1707:         created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
1708:         created_by         TEXT DEFAULT 'system',
1709:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1710:         link_01 TEXT DEFAULT NULL,
1711:         link_02 TEXT DEFAULT NULL,
1712:     anchor_1 TEXT DEFAULT NULL,
1713:     anchor_2 TEXT DEFAULT NULL,
1714:     print_count INTEGER DEFAULT 0,
1715:     last_printed_at TEXT DEFAULT ''
1716:     );
```

## `payment_out_lines` (`migrations/runner.py` L1718-L1729)

```sql
1718:     CREATE TABLE IF NOT EXISTS payment_out_lines (
1719:         header_kode          TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
1720:         id                   INTEGER NOT NULL,
1721:         purchase_invoice_kode TEXT DEFAULT NULL REFERENCES purchase_invoices(kode),
1722:         kasbon_kode          TEXT DEFAULT NULL REFERENCES kasbon(kode),
1723:         nominal_alokasi      INTEGER NOT NULL DEFAULT 0,
1724:         keterangan           TEXT DEFAULT '',
1725:         branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1726:         created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
1727:         link_02 TEXT DEFAULT NULL,
1728:         PRIMARY KEY (header_kode, id)
1729:     );
```

## `payment_in_header` (`migrations/runner.py` L1779-L1802)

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

## `payment_in_lines` (`migrations/runner.py` L1804-L1815)

```sql
1804:     CREATE TABLE IF NOT EXISTS payment_in_lines (
1805:         header_kode        TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
1806:         id                 INTEGER NOT NULL,
1807:         sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
1808:         link_01            TEXT DEFAULT NULL,
1809:         nominal_alokasi    INTEGER NOT NULL DEFAULT 0,
1810:         keterangan         TEXT DEFAULT '',
1811:         branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1812:         created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
1813:         link_02 TEXT DEFAULT NULL,
1814:         PRIMARY KEY (header_kode, id)
1815:     );
```

## `rab_project` (`migrations/runner.py` L1974-L1991)

```sql
1974:     CREATE TABLE IF NOT EXISTS rab_project (
1975:         kode           TEXT PRIMARY KEY NOT NULL,
1976:         nama_proyek    TEXT NOT NULL,
1977:         cost_center    TEXT DEFAULT NULL REFERENCES cost_centers(kode),
1978:         tipe_bangunan  TEXT,
1979:         jumlah_lantai  INTEGER,
1980:         luas_bangunan  INTEGER,
1981:         luas_tanah     INTEGER,
1982:         alamat         TEXT,
1983:         keterangan     TEXT,
1984:         status         TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE','CLOSED')),
1985:         created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
1986:         created_by     INTEGER NOT NULL REFERENCES users(id),
1987:         updated_at     TEXT,
1988:         updated_by     INTEGER REFERENCES users(id),
1989:         branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
1990:         link_02 TEXT DEFAULT NULL
1991:     );
```

## `rab_version` (`migrations/runner.py` L1994-L2019)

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

## `rab_komponen` (`migrations/runner.py` L2080-L2102)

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

## `inv_movements` (`migrations/runner.py` L2211-L2238)

```sql
2211:         CREATE TABLE IF NOT EXISTS inv_movements (
2212:             kode          TEXT PRIMARY KEY NOT NULL,
2213:             tgl_transaksi TEXT    NOT NULL,
2214:             jenis         TEXT    NOT NULL,
2215:             ref_dokumen   TEXT,
2216:             status        TEXT    NOT NULL DEFAULT 'POSTED',
2217:             cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
2218:             keterangan    TEXT,
2219:             void_reason   TEXT,
2220:             void_at       TEXT,
2221:             void_by       TEXT,
2222:             created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
2223:             created_by    TEXT    NOT NULL DEFAULT 'system',
2224:             is_synced     INTEGER NOT NULL DEFAULT 0,
2225:             synced_at     TEXT    DEFAULT NULL,
2226:             updated_at    TEXT    DEFAULT NULL,
2227:             updated_by    TEXT    DEFAULT NULL,
2228:             version       INTEGER NOT NULL DEFAULT 1,
2229:             is_active     INTEGER DEFAULT 1,
2230:             anchor_1      TEXT DEFAULT NULL,
2231:             anchor_2      TEXT DEFAULT NULL,
2232:             branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2233:             link_01       TEXT DEFAULT NULL,
2234:             location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
2235:             link_02       TEXT DEFAULT NULL,
2236:         print_count INTEGER DEFAULT 0,
2237:         last_printed_at TEXT DEFAULT ''
2238:         );
```

## `inv_movement_lines` (`migrations/runner.py` L2240-L2256)

```sql
2240:         CREATE TABLE IF NOT EXISTS inv_movement_lines (
2241:             header_kode  TEXT NOT NULL REFERENCES inv_movements(kode) ON DELETE CASCADE,
2242:             id           INTEGER NOT NULL,
2243:             inv_item_kode TEXT NOT NULL REFERENCES inv_items(kode),
2244:             lot_id       INTEGER REFERENCES inv_lots(id),
2245:             qty          REAL    NOT NULL,
2246:             harga_satuan INTEGER NOT NULL DEFAULT 0,
2247:             total        INTEGER NOT NULL DEFAULT 0,
2248:             keterangan   TEXT,
2249:             rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
2250:             rab_ref_meta  TEXT DEFAULT '',
2251:             branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2252:             link_01      TEXT DEFAULT NULL,
2253:             location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
2254:             link_02 TEXT DEFAULT NULL,
2255:             PRIMARY KEY (header_kode, id)
2256:         );
```

## `kwitansi (+ indexes)` (`migrations/runner.py` L2716-L2789)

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
2781:         FOREIGN KEY (ref_bank_index, branch_id)
2782:             REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
2783:         CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
2784:         CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
2785:     );
2786: 
2787:     CREATE INDEX IF NOT EXISTS idx_kwitansi_cc ON kwitansi(cost_center, status);
2788:     CREATE INDEX IF NOT EXISTS idx_kwitansi_cust ON kwitansi(customer_kode, status);
2789:     CREATE INDEX IF NOT EXISTS idx_kwitansi_source ON kwitansi(source_kwitansi_kode);
```

## `project_contract_addendums (+ index)` (`migrations/runner.py` L2791-L2824)

```sql
2791:     CREATE TABLE IF NOT EXISTS project_contract_addendums (
2792:         kode                     TEXT PRIMARY KEY NOT NULL,
2793:         cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
2794:         adendum_ke               INTEGER NOT NULL DEFAULT 0 CHECK (adendum_ke >= 0),
2795:         tanggal                  TEXT NOT NULL,
2796:         no_ref_eksternal         TEXT DEFAULT '',
2797:         tipe                     TEXT NOT NULL CHECK (tipe IN ('KONTRAK_AWAL','KERJA_TAMBAH','KERJA_KURANG','PERPANJANGAN_WAKTU')),
2798:         nominal_perubahan_sen    INTEGER NOT NULL DEFAULT 0,
2799:         tanggal_selesai_baru     TEXT DEFAULT '',
2800:         keterangan               TEXT DEFAULT '',
2801:         status                   TEXT NOT NULL DEFAULT 'DRAFT'
2802:                                  CHECK (status IN ('DRAFT','APPROVED','VOID')),
2803:         approved_at              TEXT DEFAULT NULL,
2804:         approved_by              TEXT DEFAULT NULL,
2805:         void_at                  TEXT DEFAULT NULL,
2806:         void_by                  TEXT DEFAULT NULL,
2807:         void_reason              TEXT DEFAULT '',
2808:         version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
2809:         is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
2810:         is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
2811:         synced_at                TEXT DEFAULT NULL,
2812:         branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
2813:         anchor_1                 TEXT DEFAULT NULL,
2814:         anchor_2                 TEXT DEFAULT NULL,
2815:         link_01                  TEXT DEFAULT NULL,
2816:         link_02                  TEXT DEFAULT NULL,
2817:         created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
2818:         created_by               TEXT NOT NULL DEFAULT 'system',
2819:         updated_at               TEXT DEFAULT NULL,
2820:         updated_by               TEXT DEFAULT NULL,
2821:         UNIQUE (cost_center, adendum_ke)
2822:     );
2823: 
2824:     CREATE INDEX IF NOT EXISTS idx_pca_cc ON project_contract_addendums(cost_center, status);
```

