# LAMPIRAN BUKTI VERBATIM KODE, TEST & LOG PYTEST — WAVE 3D

**Berkas Induk:** `audit_reports/remediation_wave3d/WAVE3D_01_laporan_wave3d.md`  
**Catatan:** Seluruh kutipan pada berkas ini disajikan utuh tanpa pemotongan (`"..."`).

---

## 1. ISI AKHIR VERBATIM BLOK/FUNGSI BERUBAH DI KODE PRODUKSI

### 1.1. `routes/sales_api.py` — Import & Helper `_validate_base_currency_and_kurs` (Baris 6–15 & Baris 205–234)
```python
6: import json
7: import logging
8: from typing import Optional, List, Any
9: from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
10: from datetime import datetime
11: from core.time_helper import get_current_time_str, calculate_due_date
12: from fastapi import APIRouter, HTTPException, Header, Depends, Query
13: from core.auth import get_current_user
14: from pydantic import BaseModel, field_validator, model_validator
```
```python
205: _money_response = from_sen
206: 
207: 
208: def _validate_base_currency_and_kurs(c, mata_uang_kode: Any, kurs: Any) -> tuple[str, str]:
209:     """Guard valas fail-closed: transaksi penjualan & DP hanya mendukung mata_uang_dasar dengan kurs == 1."""
210:     base_ccy = (get_setting(c, 'mata_uang_dasar', '') or 'IDR').strip().upper()
211:     if mata_uang_kode is None or isinstance(mata_uang_kode, bool):
212:         raise HTTPException(400, f"Mata uang transaksi wajib diisi dan harus '{base_ccy}'.")
213:     ccy = str(mata_uang_kode).strip().upper()
214:     if not ccy or ccy != base_ccy:
215:         raise HTTPException(
216:             400,
217:             f"Mata uang '{ccy or mata_uang_kode}' tidak didukung. Transaksi hanya mendukung mata uang dasar '{base_ccy}'."
218:         )
219:     if kurs is None or isinstance(kurs, bool):
220:         raise HTTPException(400, "Kurs transaksi tidak valid. Untuk mata uang dasar, kurs wajib bernilai 1.")
221:     kurs_str = str(kurs).strip()
222:     if not kurs_str:
223:         raise HTTPException(400, "Kurs transaksi tidak boleh kosong. Untuk mata uang dasar, kurs wajib bernilai 1.")
224:     try:
225:         kurs_dec = Decimal(kurs_str)
226:     except (InvalidOperation, ValueError):
227:         raise HTTPException(400, f"Kurs transaksi '{kurs_str}' tidak valid. Wajib berupa angka bernilai 1.")
228:     if not kurs_dec.is_finite() or kurs_dec <= Decimal('0') or kurs_dec != Decimal('1'):
229:         raise HTTPException(
230:             400,
231:             f"Kurs transaksi '{kurs_str}' tidak didukung untuk mata uang dasar '{base_ccy}'. Kurs wajib bernilai 1."
232:         )
233:     return ccy, kurs_str
```

### 1.2. `routes/sales_api.py` — `create_invoice` Bagian Validasi, Pajak & Guard NPWP (Baris 591–715)
```python
591: @router.post("/sales/invoices")
592: def create_invoice(b: SalesInvoiceBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
593:     if not b.lines:
594:         raise HTTPException(400, "Minimal 1 baris item")
595: 
596:     with db() as c:
597:         def _do_action():
598:             # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled (Opsi 1 Ketat) & Validasi Gudang]
599:             current_branch = get_current_branch_id(c)
600:             inv_enabled = is_inventory_enabled(c)
601:             check_period_lock(c, b.tanggal)
602:             _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
603:             # Validasi customer
604:             cust = row(c.execute("SELECT kode, npwp, default_coa_kode, payment_term_kode FROM customers WHERE kode=? AND is_active=1", (b.customer_kode,)).fetchone())
605:             if not cust:
606:                 raise HTTPException(400, f"Customer '{b.customer_kode}' tidak ditemukan atau tidak aktif")
607:             cust_npwp = cust.get('npwp', '')
608: 
609:             # Hitung total
610:             total_before_tax = 0
611:             total_tax = 0
612:             total_diskon_sen = 0
613:             total_ppn_sen = 0
614:             total_pb1_sen = 0
615:             total_pph_sen = 0
616:             has_ppn = False
617:             prepared_lines = []
618:             has_physical_items = False
619: 
620:             for i, line in enumerate(b.lines):
621:                 item_data = None
622:                 if line.inv_item_kode:
623:                     item_data = row(c.execute(
624:                         "SELECT kode, nama, jenis, category_kode FROM inv_items WHERE kode=? AND is_active=1",
625:                         (line.inv_item_kode,),
626:                     ).fetchone())
627:                     if not item_data:
628:                         raise HTTPException(400, f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
629:                     jenis_item = str(item_data.get('jenis') or 'FISIK').upper()
630:                     if jenis_item in ('FISIK', 'RAKITAN'):
631:                         has_physical_items = True
632:                         if not inv_enabled:
633:                             raise HTTPException(
634:                                 400,
635:                                 "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
636:                                 "Untuk transaksi non-gudang, gunakan item JASA atau baris non-item (misal Pendapatan Lain-Lain).",
637:                             )
638:                         if (line.qty or 0) <= 0:
639:                             raise HTTPException(
640:                                 400,
641:                                 f"Baris ke-{i+1}: Item fisik '{item_data.get('nama') or line.inv_item_kode}' wajib memiliki qty > 0 saat modul inventori aktif.",
642:                             )
643: 
644:                 if not line.coa_kode:
645:                     if item_data:
646:                         coa_penjualan = resolve_inventory_item_coa(c, item_data['category_kode'], target='PENJUALAN')
647:                         if not coa_penjualan:
648:                             raise HTTPException(400, f"Kategori dari item '{line.inv_item_kode}' tidak memiliki COA Penjualan Barang yang dikonfigurasi.")
649:                         line.coa_kode = coa_penjualan
650:                     else:
651:                         default_coa = (
652:                             b.default_coa_kode
653:                             or cust.get('default_coa_kode', '')
654:                             or get_setting(c, 'akun_pendapatan_utama', '')
655:                             or get_setting(c, 'akun_pendapatan_jasa_default', '')
656:                         )
657:                         if not default_coa:
658:                             raise HTTPException(
659:                                 400,
660:                                 f"Baris ke-{i+1} memerlukan Akun COA, harap isi Akun Pendapatan Utama di Header/Pengaturan Sistem atau pilih Item Barang/Jasa."
661:                             )
662:                         line.coa_kode = default_coa
663: 
664:                 # Validasi akun pendapatan aktif dan bertipe leaf
665:                 assert_leaf_coa(c, line.coa_kode, f"Akun Pendapatan baris ke-{i+1}")
666: 
667:                 nom_sen = to_sen(line.nominal)
668:                 diskon_sen = to_sen(line.nominal_diskon)
669:                 net_sen = nom_sen - diskon_sen
670: 
671:                 line_taxes = []
672:                 line_tax_sen = 0
673: 
674:                 for tax_id_val in line.taxes:
675:                     # ==============================================================================
676:                     # [CONSOLIDATED TO core.tax_policy.get_commercial_tax_rate]
677:                     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
678:                     # tax_rate_obj = _get_tax_rate(c, tax_id_val, b.tanggal)
679:                     # ==============================================================================
680:                     tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="SALES")
681:                     # ==============================================================================
682:                     # [CONSOLIDATED TO core.tax_policy.calc_commercial_tax]
683:                     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
684:                     # t_sen = _calc_tax(net_sen, tax_rate_obj['tarif_bp'])
685:                     # ==============================================================================
686:                     try:
687:                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
688:                     except ValueError as exc:
689:                         raise HTTPException(400, str(exc)) from exc
690:                     t_sen = calc_commercial_tax(net_sen, tax_rate_obj['tarif_bp'])
691:                     if tax_nature == 'PPN':
692:                         has_ppn = True
693:                         total_ppn_sen += t_sen
694:                     elif tax_nature == 'PB1':
695:                         total_pb1_sen += t_sen
696:                     else:
697:                         total_pph_sen += t_sen
698: 
699:                     line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
700:                     line_tax_sen += t_sen
701: 
702:                 total_before_tax += net_sen
703:                 total_diskon_sen += diskon_sen
704:                 total_tax += line_tax_sen
705:                 prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes))
706: 
707:             total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
708:             has_ppn = has_ppn or (total_ppn_sen > 0)
709:             assert_partner_tax_compliance(c, 'customer', b.customer_kode, cust_npwp, force_required=has_ppn)
710: 
711:             no_inv = b.no_invoice.strip()
712:             if not no_inv:
713:                 no_inv = generate_kode(c, 'sales_invoice', transaction_date=b.tanggal)
```

### 1.3. `routes/sales_api.py` — `_create_payment_in_core` Validasi Awal (Baris 1242–1265)
```python
1242: def _create_payment_in_core(c, b: PaymentInBody, actor: str):
1243:     check_period_lock(c, b.tanggal)
1244:     _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
1245:     branch_id = get_current_branch_id(c)
1246:     nominal_total_sen = to_sen(b.nominal_total)
1247:     if nominal_total_sen <= 0:
1248:         raise HTTPException(400, "Nominal pembayaran harus > 0")
1249: 
1250:     if not b.lines:
1251:         raise HTTPException(400, "Minimal 1 baris alokasi (lines)")
1252: 
1253:     # [OVERRIDE FROZEN FUNCTION: _create_payment_in_core — COUNTER-AUDIT C-03]
1254:     # Pemotongan Uang Muka Pelanggan hanya sah lewat customer_dp_api (_apply_dp_core),
1255:     # agar saldo subledger DP ikut berkurang. Jalur ini sebelumnya hanya mendebit GL.
1256:     if (b.payment_method_kode or '').strip().upper() == 'POTONG_DP':
1257:         raise HTTPException(
1258:             400,
1259:             "Pemotongan Uang Muka Pelanggan tidak bisa dicatat dari menu Penerimaan Penjualan. "
1260:             "Gunakan menu Uang Muka Pelanggan, lalu pilih Alokasikan ke Faktur."
1261:         )
```

### 1.4. `routes/customer_dp_api.py` — Import, `_create_dp_core` & `_post_dp_core` (Baris 55–60, 440–520, 728–842)
```python
55: from core.audit_service import write_audit
56: from core.journal_service import resolve_bank_coa
57: from core.tax_helper import verify_journal_balance
58: from routes.sales_api import _validate_base_currency_and_kurs
59: 
60: router = APIRouter(prefix="/api", tags=["customer_dp"])
```
```python
440: def _create_dp_core(c, b: CustomerDPBody, actor: str) -> dict:
441:     """Fase 1: Terima DP → journal + payment_in_header (anchor_1='DP') + payment_in_lines."""
442:     if not b.is_draft:
443:         check_period_lock(c, b.tanggal)
444:     else:
445:         _require_iso_date(b.tanggal)
446:     _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
447: 
448:     # ── Guard: customer valid ─────────────────────────────────────────────────
449:     cust = row(c.execute(
450:         "SELECT kode FROM customers WHERE kode=? AND is_active=1", (b.customer_kode,)
451:     ).fetchone())
452:     if not cust:
453:         raise HTTPException(400, f"Customer '{b.customer_kode}' tidak ditemukan atau tidak aktif.")
454: 
455:     # ── Guard: setting akun_uang_muka_customer (canonical) / akun_dp_pelanggan ───
456:     akun_dp = _get_customer_dp_account(c)
457:     _assert_dp_coa_is_liability(c, akun_dp)
458: 
459:     # ── Payment method & bank COA ─────────────────────────────────────────────
460:     pm = row(c.execute(
461:         "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods "
462:         "WHERE kode=? AND is_active=1",
463:         (b.payment_method_kode,),
464:     ).fetchone())
465:     if not pm:
466:         raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid.")
467: 
468:     bank_coa = resolve_bank_coa(
469:         c, b.bank_account_kode, pm["akun_debet_default"], payment_method_kode=b.payment_method_kode
470:     )
471: 
472:     # ── Hitung DPP vs PPN ─────────────────────────────────────────────────────
473:     nominal_total_sen = to_sen(b.nominal_total)
474:     status_pkp = str(get_setting(c, "status_pkp", "0") or "0").strip()
475:     akun_ppn = get_setting(c, "akun_ppn_keluaran", "")
476:     is_pkp_for_tx = is_pkp_effective_for_date(c, b.tanggal)
477:     if status_pkp == "1":
478:         assert_pkp_effective_for_date(c, b.tanggal)
479: 
480:     if is_pkp_for_tx and b.dpp is None:
481:         raise HTTPException(
482:             400,
483:             "Perusahaan terdaftar PKP: kolom DPP wajib diisi saat menerima Uang Muka. "
484:             "Bila transaksi tidak dikenakan PPN, isi DPP sama dengan nominal uang muka."
485:         )
486: 
487:     if b.dpp is not None and not is_pkp_for_tx:
488:         raise HTTPException(
489:             400,
490:             "Perusahaan belum mendeklarasikan status PKP. "
491:             "Aktifkan opsi 'Perusahaan terdaftar PKP' pada Pengaturan ▸ Profil Perusahaan "
492:             "(setting: status_pkp) sebelum menggunakan jalur DPP/PPN pada Uang Muka Pelanggan."
493:         )
494: 
495:     if is_pkp_for_tx and b.dpp is not None and not akun_ppn:
496:         raise HTTPException(
497:             400,
498:             "Akun PPN Keluaran belum diisi (setting: akun_ppn_keluaran) pada Pengaturan ▸ Akuntansi."
499:         )
500: 
501:     if b.dpp is not None and akun_ppn:
502:         # PKP path: explicit DPP provided + PPN account configured
503:         dpp_sen = to_sen(b.dpp)
504:         ppn_sen = nominal_total_sen - dpp_sen
505:         if ppn_sen < 0:
506:             raise HTTPException(
507:                 400,
508:                 f"DPP ({from_sen(dpp_sen)}) melebihi nominal total ({from_sen(nominal_total_sen)}).",
509:             )
510:     else:
511:         # Non-PKP path: seluruh nominal adalah DPP, tidak ada PPN
512:         dpp_sen = nominal_total_sen
513:         ppn_sen = 0
514: 
515:     assert_partner_tax_compliance(c, "customer", b.customer_kode, force_required=(ppn_sen > 0))
516: 
517:     # ── Numbering & Metadata ──────────────────────────────────────────────────
518:     dp_kode = generate_kode(c, "customer_dp", transaction_date=b.tanggal)
```
```python
728: def _post_dp_core(c, dp_kode: str, b: Optional[PostCustomerDPBody], actor: str) -> dict:
729:     """Fase 1b: Konfirmasi Terima Dana DP dari DRAFT ke POSTED (Buku Besar GL)."""
730:     c.lock_transaction_key(f"customer-dp:{dp_kode}")
731:     dp_hdr = row(c.execute(
732:         "SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)
733:     ).fetchone())
734:     if not dp_hdr:
735:         raise HTTPException(404, f"Uang muka '{dp_kode}' tidak ditemukan.")
736:     if dp_hdr.get("anchor_1") != "DP":
737:         raise HTTPException(400, f"'{dp_kode}' bukan transaksi Down Payment.")
738:     if dp_hdr["status"] == "VOID":
739:         raise HTTPException(400, "Uang muka sudah di-void.")
740:     if dp_hdr.get("journal_kode") and dp_hdr["journal_kode"].strip():
741:         raise HTTPException(400, f"Uang muka '{dp_kode}' sudah diposting dengan jurnal '{dp_hdr['journal_kode']}'.")
742:     if dp_hdr.get("status") != "DRAFT" and dp_hdr.get("anchor_2") != "WAITING_PAYMENT":
743:         raise HTTPException(400, f"Uang muka '{dp_kode}' tidak berstatus draf menunggu pembayaran.")
744: 
745:     branch_id = get_current_branch_id(c)
746:     if dp_hdr.get("branch_id") != branch_id:
747:         raise HTTPException(403, "Otorisasi ditolak. DP milik cabang lain tidak dapat diposting dari node ini.")
748: 
749:     # 1. Parameter pembayaran aktual
750:     tanggal_bayar = (b.tanggal if b and b.tanggal else dp_hdr["tanggal"]).strip()
751:     check_period_lock(c, tanggal_bayar)
752:     _validate_base_currency_and_kurs(c, dp_hdr.get("mata_uang_kode") or "IDR", dp_hdr.get("kurs") or "1.00")
753: 
754:     payment_method = (b.payment_method_kode if b and b.payment_method_kode else dp_hdr["payment_method_kode"] or "TRANSFER").strip()
755:     bank_account = (b.bank_account_kode if b and b.bank_account_kode is not None else dp_hdr["bank_account_kode"])
756:     ref_eksternal = (b.no_ref_eksternal if b and b.no_ref_eksternal else dp_hdr["no_ref_eksternal"] or "").strip()
757: 
758:     pm = row(c.execute(
759:         "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
760:         (payment_method,),
761:     ).fetchone())
762:     if not pm:
763:         raise HTTPException(400, f"Metode pembayaran '{payment_method}' tidak valid.")
764: 
765:     if payment_method == "TRANSFER" and not bank_account:
766:         raise HTTPException(400, "Untuk metode pembayaran TRANSFER, rekening bank penerima wajib dipilih.")
767:     if payment_method == "CASH":
768:         bank_account = None
769: 
770:     bank_coa = resolve_bank_coa(
771:         c, bank_account, pm["akun_debet_default"], payment_method_kode=payment_method
772:     )
773: 
774:     akun_dp = _get_customer_dp_account(c)
775:     _assert_dp_coa_is_liability(c, akun_dp)
776: 
777:     nominal_total_sen = int(dp_hdr["nominal_total"] or 0)
778:     status_pkp = str(get_setting(c, "status_pkp", "0") or "0").strip()
779:     akun_ppn = get_setting(c, "akun_ppn_keluaran", "")
780: 
781:     if status_pkp == "1":
782:         assert_pkp_effective_for_date(c, tanggal_bayar)
783: 
784:     dpp_sen = nominal_total_sen
785:     ppn_sen = 0
786:     potongan_pph_sen = 0
787:     target_pph_coa = None
788:     pph_jenis = None
789:     no_bupot = ""
790:     if dp_hdr.get("link_02"):
791:         try:
792:             meta = json.loads(dp_hdr["link_02"])
793:             if "dpp_sen" in meta:
794:                 dpp_sen = int(meta["dpp_sen"])
795:                 ppn_sen = nominal_total_sen - dpp_sen
796:             if "potongan_pph_sen" in meta:
797:                 potongan_pph_sen = int(meta.get("potongan_pph_sen") or 0)
798:                 target_pph_coa = meta.get("pph_coa_kode")
799:                 pph_jenis = meta.get("pph_jenis") or None
800:                 no_bupot = meta.get("no_bukti_potong") or ""
801:         except Exception as exc:
802:             _log.warning("Gagal parsing metadata link_02 DP %s saat posting: %s", dp_kode, exc)
803: 
804:     # Override jika ada di payload konfirmasi
805:     if b and b.potongan_pph is not None:
806:         potongan_pph_sen = to_sen(b.potongan_pph)
807:         if b.pph_jenis is not None:
808:             pph_jenis = b.pph_jenis or None
809:         if b.no_bukti_potong is not None:
810:             no_bupot = b.no_bukti_potong
811:         if b.pph_coa_kode:
812:             target_pph_coa = b.pph_coa_kode
813: 
814:     if potongan_pph_sen > 0:
815:         clean_jenis = normalize_pph_jenis(pph_jenis)
816:         if not clean_jenis:
817:             raise HTTPException(
818:                 400,
819:                 f"Pengesahan Uang Muka Pelanggan sebesar Rp {from_sen(nominal_total_sen):,.2f} "
820:                 f"memiliki potongan PPh sebesar Rp {from_sen(potongan_pph_sen):,.2f}. "
821:                 f"Kolom 'pph_jenis' wajib diisi secara eksplisit (contoh: 'PPH_23', 'PPH_FINAL', atau 'PPH_FINAL_UMKM')."
822:             )
823:         pph_jenis = clean_jenis
824:         target_pph_coa = _resolve_dp_pph_coa(c, pph_jenis, target_pph_coa)
825: 
826:     if potongan_pph_sen < 0:
827:         raise HTTPException(400, "Potongan PPh tidak boleh negatif.")
828:     if potongan_pph_sen >= nominal_total_sen:
829:         raise HTTPException(400, "Potongan PPh tidak boleh sama dengan atau melebihi nominal total DP.")
830: 
831:     # Hitung kas bersih yang masuk rekening
832:     net_bank_sen = nominal_total_sen - potongan_pph_sen
833: 
834:     if ppn_sen > 0:
835:         assert_pkp_effective_for_date(c, tanggal_bayar)
836:     if ppn_sen > 0 and not akun_ppn:
837:         raise HTTPException(400, "Akun PPN Keluaran belum diisi (setting: akun_ppn_keluaran) pada Pengaturan ▸ Akuntansi.")
838: 
839:     if dp_hdr.get("customer_kode"):
840:         assert_partner_tax_compliance(c, "customer", dp_hdr["customer_kode"], force_required=(ppn_sen > 0))
```

---

## 2. ISI PENUH `tests/test_wave3d_sales_fx_and_npwp_guards.py` (Baris 1–701)

```python
import json
import os
import sqlite3
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, invalidate_schema_cache
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.customer_dp_api import router as customer_dp_router
from routes.sales_api import router as sales_router


def _build_empty_ddl_db(db_path: str) -> None:
    """Bangun DB uji murni dari _create_database() tanpa _seed_data(), dengan COA & master sintetik."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.execute(
        "INSERT OR IGNORE INTO schema_version(version, notes) VALUES (?, ?)",
        (SCHEMA_VERSION_INT, "wave3d-empty-ddl"),
    )

    # Branch tunggal
    conn.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (10001, 'BR-SYN-01', 'Cabang Sintetik', 1)"
    )

    # Kategori COA sintetik
    categories = [
        (1, "CAT-AST", "Aset Sintetik", "D", "BS", 1),
        (2, "CAT-LIA", "Liabilitas Sintetik", "K", "BS", 2),
        (3, "CAT-EQT", "Ekuitas Sintetik", "K", "BS", 3),
        (4, "CAT-REV", "Pendapatan Sintetik", "K", "PL", 4),
        (5, "CAT-EXP", "Beban Sintetik", "D", "PL", 5),
    ]
    conn.executemany(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (?, ?, ?, ?, ?, ?, 1, 10001)",
        categories,
    )

    # COA sintetik non-konvensional
    coas = [
        ("AR-SYN-01", "Piutang Sintetik", 1, "ROLE_RECEIVABLE_TRADE"),
        ("BNK-SYN-01", "Bank Sintetik", 1, "ROLE_BANK_ACCOUNT"),
        ("CAS-SYN-01", "Kas Sintetik", 1, "ROLE_CASH_PHYSICAL"),
        ("WHT-SYN-01", "PPh 23 Dibayar Dimuka Sintetik", 1, "ROLE_TAX_PREPAID"),
        ("DP-CUST-SYN", "Uang Muka Pelanggan Sintetik", 2, None),
        ("PPN-OUT-SYN", "PPN Keluaran Sintetik", 2, None),
        ("PB1-SYN-01", "Utang PB1 Sintetik", 2, None),
        ("EQT-SYN-01", "Ekuitas Sintetik", 3, None),
        ("REV-SYN-01", "Pendapatan Utama Sintetik", 4, None),
        ("OTH-REV-SYN", "Pendapatan Lain Sintetik", 4, None),
        ("WHT-FIN-SYN", "Beban PPh Final Sintetik", 5, None),
    ]
    for kode, nama, cat_id, anchor_1 in coas:
        conn.execute(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cat_id, anchor_1),
        )

    # Rekening bank & metode pembayaran sintetik
    conn.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BA-SYN-01', 'Bank Sintetik', '999000111', 'PT Sintetik', 'BNK-SYN-01', 1, 10001)"
    )
    conn.executemany(
        "INSERT INTO payment_methods(kode, label, is_active, akun_debet_default, is_non_cash) VALUES (?, ?, 1, ?, ?)",
        [
            ("TRANSFER", "Transfer Bank Sintetik", "", 0),
            ("TUNAI", "Tunai Sintetik", "CAS-SYN-01", 0),
            ("CASH", "Cash Sintetik", "CAS-SYN-01", 0),
        ],
    )

    # Master jenis pajak & tarif sintetik
    conn.executemany(
        "INSERT INTO tax_jenis(kode, label, requires_pkp, is_active, default_coa_kode) VALUES (?, ?, ?, 1, ?)",
        [
            ("PPN", "PPN Sintetik", 1, None),
            ("PB1", "PB1 Sintetik", 0, "PB1-SYN-01"),
            ("PPH", "PPh Sintetik", 0, None),
        ],
    )
    conn.executemany(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES (?, ?, ?, ?, ?, '2020-01-01', 1, 10001)",
        [
            ("SYN-PPN-11", "PPN 11% Sintetik", "PPN", 1100, None),
            ("SYN-PB1-10", "PB1 10% Sintetik", "PB1", 1000, "PB1-SYN-01"),
        ],
    )

    # Settings dinamis (tanpa hardcode akun/versi)
    settings = [
        ("current_branch_id", "10001"),
        ("head_branch_id", "10001"),
        ("mata_uang_dasar", "IDR"),
        ("inv_enabled", "0"),
        ("status_pkp", "1"),
        ("pkp_effective_date", "2020-01-01"),
        ("npwp_customer_required", "0"),
        ("akun_piutang", "AR-SYN-01"),
        ("akun_pendapatan_utama", "REV-SYN-01"),
        ("akun_ppn_keluaran", "PPN-OUT-SYN"),
        ("akun_uang_muka_customer", "DP-CUST-SYN"),
        ("akun_kas", "CAS-SYN-01"),
        ("akun_pph_dibayar_dimuka", "WHT-SYN-01"),
        ("akun_beban_pph_final_konstruksi", "WHT-FIN-SYN"),
        ("akun_pendapatan_lain", "OTH-REV-SYN"),
    ]
    conn.executemany("INSERT INTO settings(key, value) VALUES (?, ?)", settings)

    # Numbering rules non-default agar lolos validate_prefix_is_configured
    rules = [
        ("sales_invoice", "Sales Invoice Sintetik", "XSI", 4, "monthly", "sales_invoices", "kode"),
        ("payment", "Payment Sintetik", "XPAY", 4, "monthly", "journal_header", "kode"),
        ("customer_dp", "Customer DP Sintetik", "XDP", 4, "monthly", "payment_in_header", "kode"),
        ("journal", "Journal Sintetik", "XJRN", 4, "monthly", "journal_header", "kode"),
    ]
    conn.executemany(
        "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
        rules,
    )

    # Customers sintetik
    customers = [
        ("CUST-NO-NPWP", "Pelanggan Tanpa NPWP", ""),
        ("CUST-ZERO-NPWP", "Pelanggan NPWP Dummy Nol", "000000000000000"),
        ("CUST-VALID-NPWP", "Pelanggan NPWP Valid", "1234567890123456"),
    ]
    conn.executemany(
        "INSERT INTO customers(kode, nama, npwp, is_active, branch_id) VALUES (?, ?, ?, 1, 10001)",
        customers,
    )

    conn.commit()
    conn.close()


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db_path = str(tmp_path / "wave3d_empty_ddl.db")
    _build_empty_ddl_db(db_path)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(sales_router)
    app.include_router(customer_dp_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "auditor_wave3d",
        "role": "owner",
        "id": 1,
    }

    client = TestClient(app)
    try:
        yield client, db_path
    finally:
        invalidate_schema_cache()


def _query_all(db_path: str, sql: str, params: tuple = ()) -> list[dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def _query_one(db_path: str, sql: str, params: tuple = ()) -> dict | None:
    rows = _query_all(db_path, sql, params)
    return rows[0] if rows else None


def _assert_all_journals_balanced(db_path: str) -> None:
    headers = _query_all(db_path, "SELECT kode FROM journal_header")
    assert len(headers) > 0
    for h in headers:
        agg = _query_one(
            db_path,
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
            "FROM journal_lines WHERE header_kode = ?",
            (h["kode"],),
        )
        assert agg is not None
        assert agg["dr"] > 0
        assert agg["dr"] == agg["cr"], f"Jurnal {h['kode']} tidak seimbang: Dr={agg['dr']} Cr={agg['cr']}"


def test_sales_invoice_foreign_currency_fail_closed(env):
    client, db_path = env

    invalid_cases = [
        ("USD", "15750"),
        ("USD", "1.00"),
        ("IDR", "1.50"),
        ("IDR", "0"),
        ("IDR", "-1"),
        ("IDR", "INVALID"),
    ]
    for ccy, kurs in invalid_cases:
        resp = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-10",
                "customer_kode": "CUST-VALID-NPWP",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "lines": [
                    {
                        "coa_kode": "REV-SYN-01",
                        "nominal": "1000000",
                        "nominal_diskon": "0",
                        "taxes": [],
                        "keterangan": f"Uji valas {ccy}/{kurs}",
                    }
                ],
            },
        )
        assert resp.status_code == 400, f"Seharusnya HTTP 400 untuk {ccy}/{kurs}, dapat {resp.status_code}: {resp.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM sales_invoices")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0

    for kurs_ok in ("1", "1.00", "1.0000"):
        resp = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-10",
                "customer_kode": "CUST-VALID-NPWP",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "lines": [
                    {
                        "coa_kode": "REV-SYN-01",
                        "nominal": "500000",
                        "nominal_diskon": "0",
                        "taxes": [],
                        "keterangan": f"Faktur IDR kurs {kurs_ok}",
                    }
                ],
            },
        )
        assert resp.status_code == 200, f"Gagal untuk IDR/{kurs_ok}: {resp.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM sales_invoices")["cnt"] == 3
    _assert_all_journals_balanced(db_path)


def test_payment_in_foreign_currency_fail_closed(env):
    client, db_path = env

    inv_resp = client.post(
        "/api/sales/invoices",
        json={
            "no_invoice": "",
            "tanggal": "2026-11-10",
            "customer_kode": "CUST-VALID-NPWP",
            "mata_uang_kode": "IDR",
            "kurs": "1.00",
            "lines": [
                {
                    "coa_kode": "REV-SYN-01",
                    "nominal": "3000000",
                    "nominal_diskon": "0",
                    "taxes": [],
                }
            ],
        },
    )
    assert inv_resp.status_code == 200, inv_resp.text
    inv_kode = inv_resp.json()["kode"]
    jnl_before = _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"]

    invalid_cases = [
        ("USD", "15750"),
        ("USD", "1.00"),
        ("IDR", "1.50"),
        ("IDR", "0"),
        ("IDR", "-1"),
        ("IDR", "INVALID"),
    ]
    for ccy, kurs in invalid_cases:
        resp = client.post(
            "/api/sales/payments-in",
            json={
                "customer_kode": "CUST-VALID-NPWP",
                "tanggal": "2026-11-11",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "nominal_total": "1000000",
                "lines": [
                    {
                        "invoice_kode": inv_kode,
                        "nominal_alokasi": "1000000",
                    }
                ],
            },
        )
        assert resp.status_code == 400, f"Seharusnya HTTP 400 untuk {ccy}/{kurs}, dapat {resp.status_code}: {resp.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM payment_in_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == jnl_before

    for kurs_ok in ("1", "1.00", "1.0000"):
        resp = client.post(
            "/api/sales/payments-in",
            json={
                "customer_kode": "CUST-VALID-NPWP",
                "tanggal": "2026-11-11",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "nominal_total": "1000000",
                "lines": [
                    {
                        "invoice_kode": inv_kode,
                        "nominal_alokasi": "1000000",
                    }
                ],
            },
        )
        assert resp.status_code == 200, f"Gagal pelunasan IDR/{kurs_ok}: {resp.text}"

    inv_row = _query_one(db_path, "SELECT status FROM sales_invoices WHERE kode = ?", (inv_kode,))
    assert inv_row["status"] == "LUNAS"
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM payment_in_header")["cnt"] == 3
    _assert_all_journals_balanced(db_path)


def test_sales_invoice_npwp_required_when_pkp_and_ppn_applied(env):
    client, db_path = env

    for bad_cust in ("CUST-NO-NPWP", "CUST-ZERO-NPWP"):
        # Dengan PPN -> wajib ditolak HTTP 400 tanpa mutasi DB
        resp_ppn = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-12",
                "customer_kode": bad_cust,
                "mata_uang_kode": "IDR",
                "kurs": "1.00",
                "lines": [
                    {
                        "coa_kode": "REV-SYN-01",
                        "nominal": "1000000",
                        "nominal_diskon": "0",
                        "taxes": ["SYN-PPN-11"],
                    }
                ],
            },
        )
        assert resp_ppn.status_code == 400, f"Faktur PPN untuk {bad_cust} harus ditolak: {resp_ppn.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM sales_invoices")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM tax_ledger_entries")["cnt"] == 0

    # Tanpa PPN (tanpa pajak & hanya PB1) -> tetap lolos HTTP 200 meski NPWP kosong/dummy
    for bad_cust in ("CUST-NO-NPWP", "CUST-ZERO-NPWP"):
        resp_no_tax = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-12",
                "customer_kode": bad_cust,
                "lines": [{"coa_kode": "REV-SYN-01", "nominal": "500000", "taxes": []}],
            },
        )
        assert resp_no_tax.status_code == 200, resp_no_tax.text

        resp_pb1 = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-12",
                "customer_kode": bad_cust,
                "lines": [{"coa_kode": "REV-SYN-01", "nominal": "500000", "taxes": ["SYN-PB1-10"]}],
            },
        )
        assert resp_pb1.status_code == 200, resp_pb1.text

    # Customer NPWP valid dengan PPN -> lolos HTTP 200, jurnal seimbang, tax_ledger PPN tercatat
    resp_ok = client.post(
        "/api/sales/invoices",
        json={
            "no_invoice": "",
            "tanggal": "2026-11-12",
            "customer_kode": "CUST-VALID-NPWP",
            "lines": [{"coa_kode": "REV-SYN-01", "nominal": "2000000", "taxes": ["SYN-PPN-11"]}],
        },
    )
    assert resp_ok.status_code == 200, resp_ok.text
    inv_kode = resp_ok.json()["kode"]

    tle = _query_one(
        db_path,
        "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND tax_jenis_kode = 'PPN'",
        (inv_kode,),
    )
    assert tle is not None
    assert tle["dpp_sen"] == 200_000_000
    assert tle["tax_nominal_sen"] == 22_000_000
    assert tle["npwp_saat_transaksi"] == "1234567890123456"
    _assert_all_journals_balanced(db_path)


def test_customer_dp_npwp_required_when_pkp_and_ppn_applied(env):
    client, db_path = env

    # 1. Jalur langsung (is_draft=False) dan jalur draf (is_draft=True) dengan PPN (ppn_sen > 0)
    #    harus ditolak HTTP 400 untuk customer NPWP kosong / dummy
    for bad_cust in ("CUST-NO-NPWP", "CUST-ZERO-NPWP"):
        for is_draft in (False, True):
            resp = client.post(
                "/api/sales/down-payments",
                json={
                    "customer_kode": bad_cust,
                    "tanggal": "2026-11-12",
                    "payment_method_kode": "TRANSFER",
                    "bank_account_kode": "BA-SYN-01",
                    "nominal_total": "1110000",
                    "dpp": "1000000",
                    "is_draft": is_draft,
                },
            )
            assert resp.status_code == 400, (
                f"DP PPN (is_draft={is_draft}) untuk {bad_cust} wajib ditolak HTTP 400, "
                f"dapat {resp.status_code}: {resp.text}"
            )

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM payment_in_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM tax_ledger_entries")["cnt"] == 0

    # 2. Jalur konfirmasi/posting draf DP (/post) atas draf DP ber-PPN milik customer tanpa/dummy NPWP
    #    (mensimulasikan draf pre-existing atau NPWP dihapus sebelum pengesahan)
    conn = sqlite3.connect(db_path)
    for idx, bad_cust in enumerate(("CUST-NO-NPWP", "CUST-ZERO-NPWP"), start=1):
        draft_kode = f"XDP-2611-900{idx}"
        conn.execute(
            "INSERT INTO payment_in_header"
            "(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, "
            " mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, "
            " journal_kode, status, branch_id, anchor_1, anchor_2, link_02, created_by) "
            "VALUES (?, '2026-11-12', ?, 'TRANSFER', 'BA-SYN-01', 'IDR', '1.00', 111000000, "
            " 'Draft DP PPN', '', NULL, 'DRAFT', 10001, 'DP', 'WAITING_PAYMENT', ?, 'auditor')",
            (
                draft_kode,
                bad_cust,
                json.dumps({"dpp_sen": 100_000_000, "ppn_sen": 11_000_000, "is_draft": True}),
            ),
        )
        conn.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, keterangan, branch_id) "
            "VALUES (?, 1, NULL, 111000000, 'DP_REQUEST', 10001)",
            (draft_kode,),
        )
    conn.commit()
    conn.close()

    for idx in (1, 2):
        draft_kode = f"XDP-2611-900{idx}"
        resp_post = client.post(
            f"/api/sales/down-payments/{draft_kode}/post",
            json={"tanggal": "2026-11-12"},
        )
        assert resp_post.status_code == 400, (
            f"Posting draf DP PPN {draft_kode} wajib ditolak HTTP 400, dapat {resp_post.status_code}: {resp_post.text}"
        )
        hdr = _query_one(db_path, "SELECT status, journal_kode FROM payment_in_header WHERE kode = ?", (draft_kode,))
        assert hdr["status"] == "DRAFT"
        assert hdr["journal_kode"] is None

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM tax_ledger_entries")["cnt"] == 0

    # 3. DP TANPA PPN (ppn_sen == 0 -> dpp == nominal_total) untuk customer tanpa NPWP -> LOLOS HTTP 200
    resp_no_ppn_direct = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-NO-NPWP",
            "tanggal": "2026-11-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "nominal_total": "1000000",
            "dpp": "1000000",
            "is_draft": False,
        },
    )
    assert resp_no_ppn_direct.status_code == 200, resp_no_ppn_direct.text

    resp_no_ppn_draft = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-NO-NPWP",
            "tanggal": "2026-11-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "nominal_total": "1000000",
            "dpp": "1000000",
            "is_draft": True,
        },
    )
    assert resp_no_ppn_draft.status_code == 200, resp_no_ppn_draft.text
    draft_no_ppn_kode = resp_no_ppn_draft.json()["kode"]

    resp_no_ppn_post = client.post(
        f"/api/sales/down-payments/{draft_no_ppn_kode}/post",
        json={"tanggal": "2026-11-12"},
    )
    assert resp_no_ppn_post.status_code == 200, resp_no_ppn_post.text

    # 4. Customer NPWP valid + DP ber-PPN (+ potongan PPh 23) -> LOLOS HTTP 200, jurnal zero-sum
    resp_valid_direct = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-VALID-NPWP",
            "tanggal": "2026-11-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "nominal_total": "11100000",
            "dpp": "10000000",
            "potongan_pph": "200000",
            "pph_jenis": "PPH_23",
            "is_draft": False,
        },
    )
    assert resp_valid_direct.status_code == 200, resp_valid_direct.text
    jnl_kode = resp_valid_direct.json()["journal_kode"]

    jnl_lines = _query_all(
        db_path,
        "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode = ?",
        (jnl_kode,),
    )
    by_coa = {r["coa_kode"]: (r["debit"], r["kredit"]) for r in jnl_lines}
    assert by_coa["BNK-SYN-01"] == (1_090_000_000, 0)  # 11.100.000 - 200.000 = 10.900.000
    assert by_coa["WHT-SYN-01"] == (20_000_000, 0)     # 200.000
    assert by_coa["DP-CUST-SYN"] == (0, 1_000_000_000) # 10.000.000
    assert by_coa["PPN-OUT-SYN"] == (0, 110_000_000)   # 1.100.000
    _assert_all_journals_balanced(db_path)


def test_customer_dp_currency_if_exposed_or_idr_invariant(env):
    client, db_path = env

    invalid_cases = [
        ("USD", "15750"),
        ("USD", "1.00"),
        ("IDR", "1.50"),
        ("IDR", "0"),
        ("IDR", "-1"),
        ("IDR", "INVALID"),
    ]
    for ccy, kurs in invalid_cases:
        resp = client.post(
            "/api/sales/down-payments",
            json={
                "customer_kode": "CUST-VALID-NPWP",
                "tanggal": "2026-11-12",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "nominal_total": "1110000",
                "dpp": "1000000",
                "is_draft": False,
            },
        )
        assert resp.status_code == 400, f"DP valas {ccy}/{kurs} wajib ditolak HTTP 400, dapat {resp.status_code}: {resp.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM payment_in_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0

    resp_ok = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-VALID-NPWP",
            "tanggal": "2026-11-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "mata_uang_kode": "IDR",
            "kurs": "1.00",
            "nominal_total": "1110000",
            "dpp": "1000000",
            "is_draft": False,
        },
    )
    assert resp_ok.status_code == 200, resp_ok.text
    dp_kode = resp_ok.json()["kode"]
    hdr = _query_one(
        db_path,
        "SELECT mata_uang_kode, kurs FROM payment_in_header WHERE kode = ?",
        (dp_kode,),
    )
    assert hdr["mata_uang_kode"] == "IDR"
    assert hdr["kurs"] == "1.00"
    _assert_all_journals_balanced(db_path)


def test_anti_regression_sales_and_dp_apply_ppn_offset(env):
    client, db_path = env

    # (a) Terima DP ber-PPN: Total Rp 11.100.000, DPP Rp 10.000.000, PPN Rp 1.100.000
    dp_resp = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-VALID-NPWP",
            "tanggal": "2026-11-10",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "nominal_total": "11100000",
            "dpp": "10000000",
            "keterangan": "DP Proyek Sintetik",
            "is_draft": False,
        },
    )
    assert dp_resp.status_code == 200, dp_resp.text
    dp_kode = dp_resp.json()["kode"]

    # (b) Terbitkan Sales Invoice ber-PPN: DPP Rp 50.000.000, PPN 11% Rp 5.500.000, Total Rp 55.500.000
    inv_resp = client.post(
        "/api/sales/invoices",
        json={
            "no_invoice": "",
            "tanggal": "2026-11-15",
            "customer_kode": "CUST-VALID-NPWP",
            "mata_uang_kode": "IDR",
            "kurs": "1.00",
            "lines": [
                {
                    "coa_kode": "REV-SYN-01",
                    "nominal": "50000000",
                    "nominal_diskon": "0",
                    "taxes": ["SYN-PPN-11"],
                    "keterangan": "Penjualan Sintetik",
                }
            ],
        },
    )
    assert inv_resp.status_code == 200, inv_resp.text
    inv_kode = inv_resp.json()["kode"]

    # (c) Alokasikan DP ke Sales Invoice via apply_down_payment
    apply_resp = client.post(
        f"/api/sales/down-payments/{dp_kode}/apply",
        json={
            "dp_kode": dp_kode,
            "invoice_kode": inv_kode,
            "nominal_alokasi": "11100000",
            "tanggal": "2026-11-15",
        },
    )
    assert apply_resp.status_code == 200, apply_resp.text

    # Saldo netto akun PPN Keluaran di GL == tepat Rp 5.500.000 (550.000.000 sen)
    ppn_gl = _query_one(
        db_path,
        "SELECT COALESCE(SUM(kredit) - SUM(debit), 0) AS net_kredit "
        "FROM journal_lines WHERE coa_kode = 'PPN-OUT-SYN'",
    )
    assert ppn_gl["net_kredit"] == 550_000_000

    # Saldo netto subledger pajak PPN == tepat Rp 5.500.000 (550.000.000 sen)
    ppn_tle = _query_one(
        db_path,
        "SELECT COALESCE(SUM(tax_nominal_sen), 0) AS net_tax "
        "FROM tax_ledger_entries WHERE tax_jenis_kode = 'PPN'",
    )
    assert ppn_tle["net_tax"] == 550_000_000

    # Liabilitas DP bersih ke 0 sen setelah dialokasikan penuh
    dp_gl = _query_one(
        db_path,
        "SELECT COALESCE(SUM(kredit) - SUM(debit), 0) AS net_kredit "
        "FROM journal_lines WHERE coa_kode = 'DP-CUST-SYN'",
    )
    assert dp_gl["net_kredit"] == 0

    _assert_all_journals_balanced(db_path)
```

---

## 3. LOG MENTAH UTUH PYTEST — FOTO SEBELUM

Perintah: `py -m pytest tests/test_wave3d_sales_fx_and_npwp_guards.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_foreign_currency_fail_closed FAILED [ 16%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_payment_in_foreign_currency_fail_closed FAILED [ 33%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied FAILED [ 50%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_npwp_required_when_pkp_and_ppn_applied FAILED [ 66%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_currency_if_exposed_or_idr_invariant FAILED [ 83%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_anti_regression_sales_and_dp_apply_ppn_offset PASSED [100%]

================================== FAILURES ===================================
_______________ test_sales_invoice_foreign_currency_fail_closed _______________

env = (<starlette.testclient.TestClient object at 0x000002725C4C8AD0>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-353\\test_sales_invoice_foreign_cur0\\wave3d_empty_ddl.db')

    def test_sales_invoice_foreign_currency_fail_closed(env):
        client, db_path = env
    
        invalid_cases = [
            ("USD", "15750"),
            ("USD", "1.00"),
            ("IDR", "1.50"),
            ("IDR", "0"),
            ("IDR", "-1"),
            ("IDR", "INVALID"),
        ]
        for ccy, kurs in invalid_cases:
            resp = client.post(
                "/api/sales/invoices",
                json={
                    "no_invoice": "",
                    "tanggal": "2026-11-10",
                    "customer_kode": "CUST-VALID-NPWP",
                    "mata_uang_kode": ccy,
                    "kurs": kurs,
                    "lines": [
                        {
                            "coa_kode": "REV-SYN-01",
                            "nominal": "1000000",
                            "nominal_diskon": "0",
                            "taxes": [],
                            "keterangan": f"Uji valas {ccy}/{kurs}",
                        }
                    ],
                },
            )
>           assert resp.status_code == 400, f"Seharusnya HTTP 400 untuk {ccy}/{kurs}, dapat {resp.status_code}: {resp.text}"
E           AssertionError: Seharusnya HTTP 400 untuk USD/15750, dapat 200: {"ok":true,"kode":"XSI-2611-0001","total":1000000}
E           assert 200 == 400
E            +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3d_sales_fx_and_npwp_guards.py:235: AssertionError
________________ test_payment_in_foreign_currency_fail_closed _________________

env = (<starlette.testclient.TestClient object at 0x000002725C1734D0>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-353\\test_payment_in_foreign_curren0\\wave3d_empty_ddl.db')

    def test_payment_in_foreign_currency_fail_closed(env):
        client, db_path = env
    
        inv_resp = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-10",
                "customer_kode": "CUST-VALID-NPWP",
                "mata_uang_kode": "IDR",
                "kurs": "1.00",
                "lines": [
                    {
                        "coa_kode": "REV-SYN-01",
                        "nominal": "3000000",
                        "nominal_diskon": "0",
                        "taxes": [],
                    }
                ],
            },
        )
        assert inv_resp.status_code == 200, inv_resp.text
        inv_kode = inv_resp.json()["kode"]
        jnl_before = _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"]
    
        invalid_cases = [
            ("USD", "15750"),
            ("USD", "1.00"),
            ("IDR", "1.50"),
            ("IDR", "0"),
            ("IDR", "-1"),
            ("IDR", "INVALID"),
        ]
        for ccy, kurs in invalid_cases:
            resp = client.post(
                "/api/sales/payments-in",
                json={
                    "customer_kode": "CUST-VALID-NPWP",
                    "tanggal": "2026-11-11",
                    "payment_method_kode": "TRANSFER",
                    "bank_account_kode": "BA-SYN-01",
                    "mata_uang_kode": ccy,
                    "kurs": kurs,
                    "nominal_total": "1000000",
                    "lines": [
                        {
                            "invoice_kode": inv_kode,
                            "nominal_alokasi": "1000000",
                        }
                    ],
                },
            )
>           assert resp.status_code == 400, f"Seharusnya HTTP 400 untuk {ccy}/{kurs}, dapat {resp.status_code}: {resp.text}"
E           AssertionError: Seharusnya HTTP 400 untuk USD/15750, dapat 200: {"ok":true,"kode":"XPAY-2611-0001","journal_kode":"XPAY-2611-0001"}
E           assert 200 == 400
E            +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3d_sales_fx_and_npwp_guards.py:318: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'AR-SYN-01' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
__________ test_sales_invoice_npwp_required_when_pkp_and_ppn_applied __________

env = (<starlette.testclient.TestClient object at 0x000002725D539450>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-353\\test_sales_invoice_npwp_requir0\\wave3d_empty_ddl.db')

    def test_sales_invoice_npwp_required_when_pkp_and_ppn_applied(env):
        client, db_path = env
    
        for bad_cust in ("CUST-NO-NPWP", "CUST-ZERO-NPWP"):
            # Dengan PPN -> wajib ditolak HTTP 400 tanpa mutasi DB
            resp_ppn = client.post(
                "/api/sales/invoices",
                json={
                    "no_invoice": "",
                    "tanggal": "2026-11-12",
                    "customer_kode": bad_cust,
                    "mata_uang_kode": "IDR",
                    "kurs": "1.00",
                    "lines": [
                        {
                            "coa_kode": "REV-SYN-01",
                            "nominal": "1000000",
                            "nominal_diskon": "0",
                            "taxes": ["SYN-PPN-11"],
                        }
                    ],
                },
            )
>           assert resp_ppn.status_code == 400, f"Faktur PPN untuk {bad_cust} harus ditolak: {resp_ppn.text}"
E           AssertionError: Faktur PPN untuk CUST-NO-NPWP harus ditolak: {"ok":true,"kode":"XSI-2611-0001","total":1110000}
E           assert 200 == 400
E            +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3d_sales_fx_and_npwp_guards.py:373: AssertionError
___________ test_customer_dp_npwp_required_when_pkp_and_ppn_applied ___________

env = (<starlette.testclient.TestClient object at 0x000002725C49A3F0>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-353\\test_customer_dp_npwp_required0\\wave3d_empty_ddl.db')

    def test_customer_dp_npwp_required_when_pkp_and_ppn_applied(env):
        client, db_path = env
    
        # 1. Jalur langsung (is_draft=False) dan jalur draf (is_draft=True) dengan PPN (ppn_sen > 0)
        #    harus ditolak HTTP 400 untuk customer NPWP kosong / dummy
        for bad_cust in ("CUST-NO-NPWP", "CUST-ZERO-NPWP"):
            for is_draft in (False, True):
                resp = client.post(
                    "/api/sales/down-payments",
                    json={
                        "customer_kode": bad_cust,
                        "tanggal": "2026-11-12",
                        "payment_method_kode": "TRANSFER",
                        "bank_account_kode": "BA-SYN-01",
                        "nominal_total": "1110000",
                        "dpp": "1000000",
                        "is_draft": is_draft,
                    },
                )
>               assert resp.status_code == 400, (
                    f"DP PPN (is_draft={is_draft}) untuk {bad_cust} wajib ditolak HTTP 400, "
                    f"dapat {resp.status_code}: {resp.text}"
                )
E               AssertionError: DP PPN (is_draft=False) untuk CUST-NO-NPWP wajib ditolak HTTP 400, dapat 200: {"ok":true,"kode":"XDP-2611-0001","status":"POSTED","journal_kode":"XDP-2611-0001"}
E               assert 200 == 400
E                +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3d_sales_fx_and_npwp_guards.py:447: AssertionError
____________ test_customer_dp_currency_if_exposed_or_idr_invariant ____________

env = (<starlette.testclient.TestClient object at 0x000002725C4995B0>, 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-353\\test_customer_dp_currency_if_e0\\wave3d_empty_ddl.db')

    def test_customer_dp_currency_if_exposed_or_idr_invariant(env):
        client, db_path = env
    
        invalid_cases = [
            ("USD", "15750"),
            ("USD", "1.00"),
            ("IDR", "1.50"),
            ("IDR", "0"),
            ("IDR", "-1"),
            ("IDR", "INVALID"),
        ]
        for ccy, kurs in invalid_cases:
            resp = client.post(
                "/api/sales/down-payments",
                json={
                    "customer_kode": "CUST-VALID-NPWP",
                    "tanggal": "2026-11-12",
                    "payment_method_kode": "TRANSFER",
                    "bank_account_kode": "BA-SYN-01",
                    "mata_uang_kode": ccy,
                    "kurs": kurs,
                    "nominal_total": "1110000",
                    "dpp": "1000000",
                    "is_draft": False,
                },
            )
>           assert resp.status_code == 400, f"DP valas {ccy}/{kurs} wajib ditolak HTTP 400, dapat {resp.status_code}: {resp.text}"
E           AssertionError: DP valas USD/15750 wajib ditolak HTTP 400, dapat 200: {"ok":true,"kode":"XDP-2611-0001","status":"POSTED","journal_kode":"XDP-2611-0001"}
E           assert 200 == 400
E            +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3d_sales_fx_and_npwp_guards.py:591: AssertionError
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 96 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 132 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_foreign_currency_fail_closed
FAILED tests/test_wave3d_sales_fx_and_npwp_guards.py::test_payment_in_foreign_currency_fail_closed
FAILED tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied
FAILED tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_npwp_required_when_pkp_and_ppn_applied
FAILED tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_currency_if_exposed_or_idr_invariant
================= 5 failed, 1 passed, 1300 warnings in 8.13s ==================
```

---

## 4. LOG MENTAH UTUH PYTEST — FOTO SESUDAH, GIT & DB HASH

Perintah:
```powershell
py -m pytest tests/test_wave3d_sales_fx_and_npwp_guards.py -v; Write-Output "=== GIT_STATUS ==="; git status --short; Write-Output "=== GIT_DIFF_STAT ==="; git diff --stat -- routes/sales_api.py routes/customer_dp_api.py; Write-Output "=== DB_HASH ==="; Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List
```

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_foreign_currency_fail_closed PASSED [ 16%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_payment_in_foreign_currency_fail_closed PASSED [ 33%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied PASSED [ 50%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_npwp_required_when_pkp_and_ppn_applied PASSED [ 66%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_customer_dp_currency_if_exposed_or_idr_invariant PASSED [ 83%]
tests/test_wave3d_sales_fx_and_npwp_guards.py::test_anti_regression_sales_and_dp_apply_ppn_offset PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 96 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 158 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 6 passed, 1327 warnings in 8.79s =======================
=== GIT_STATUS ===
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/journal_service.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M frontend-v2/src/pages/KasbonPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M gl_engine/reports.py
 M payroll/services/gaji_mingguan_service.py
 M payroll/services/gaji_service.py
 M payroll/services/kasbon_service.py
 M payroll/services/upah_service.py
 M routes/customer_dp_api.py
 M routes/dashboard_api.py
 M routes/petty_cash_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/remediation_wave1a/
?? audit_reports/remediation_wave1b/
?? audit_reports/remediation_wave2a/
?? audit_reports/remediation_wave2b1/
?? audit_reports/remediation_wave2b2/
?? audit_reports/remediation_wave2b3/
?? audit_reports/remediation_wave2c/
?? audit_reports/remediation_wave3a/
?? audit_reports/remediation_wave3b/
?? audit_reports/remediation_wave3c/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
?? tests/test_wave2b1_sales_purchase_guards.py
?? tests/test_wave2b2_payroll_kasbon_guard.py
?? tests/test_wave2b3_petty_cash_refund_and_desc.py
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave2c_payment_method_dynamic.py
?? tests/test_wave3a_payroll_npwp_master.py
?? tests/test_wave3b_po_and_match_integrity.py
?? tests/test_wave3c_purchase_integrity.py
?? tests/test_wave3d_sales_fx_and_npwp_guards.py
=== GIT_DIFF_STAT ===
 routes/customer_dp_api.py | 13 ++++++----
 routes/sales_api.py       | 62 ++++++++++++++++++++++++++++++++---------------
 2 files changed, 51 insertions(+), 24 deletions(-)
=== DB_HASH ===


Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
