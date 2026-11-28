# routes/direct_sales_api.py
# Modul Penjualan Kas Langsung / Retail POS (Atomic Direct Cash Sale)
# Single Foundation (Zero ALTER TABLE / DDL Frozen)
# ─────────────────────────────────────────────────────────────────────────────
# Desain:
#   - sales_invoices.anchor_1 = 'DIRECT_CASH'
#   - sales_invoices.status   = 'LUNAS' (Bypass kartu piutang AR)
#   - Jurnal GL Atomik:
#       (DR) Kas Toko / Bank COA   [Total Sen Diterima]
#       (CR) Pendapatan Penjualan  [Net Sales per baris]
#       (CR) PPN Keluaran          [Jika PKP]
#       (DR) Beban Pokok Pendapatan (HPP) [Valuasi Moving Average PSAK 14]
#       (CR) Persediaan Barang Dagang     [Valuasi Moving Average PSAK 14]
#   - Pemotongan stok fisik & valuasi via execute_invoice_inventory_flow (direction='OUT')
#   - Bypass mutasi & valuasi fisik untuk item 'JASA'
#   - Terhubung atomik dengan payment_in_header (anchor_1='DIRECT_CASH', status='POSTED')
# ─────────────────────────────────────────────────────────────────────────────

import json
import logging
import math
from typing import Optional, List, Dict, Any
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, Header
from pydantic import BaseModel, Field, field_validator

from core.auth import get_current_user
from core.db_adapter import db, row, rows
from core.money import to_sen, from_sen
from core.settings import (
    require_setting,
    get_setting,
    get_current_branch_id,
    get_head_branch_id,
    assert_leaf_coa,
    assert_tax_withholding_coa,
    assert_tax_liability_coa,
    resolve_inventory_item_coa,
    assert_pkp_effective_for_date,
    is_inventory_enabled,
)
from core.enums import SystemModule, TransactionStatus
from core.numbering import generate_kode
from core.utils import _scalar, check_period_lock
from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
from core.tax_helper import verify_journal_balance, record_tax_ledger_entry, reverse_tax_ledger_entries
from core.tax_policy import get_commercial_tax_rate, calc_commercial_tax, classify_commercial_pph_treatment, classify_commercial_tax_nature
from core.inventory_valuation import execute_invoice_inventory_flow
from routes.inventory_api import _void_movement_core
from core.audit_links import unclaim_bank_statement_by_ref
from core.audit_service import write_audit
from core.time_helper import get_current_time_str, get_current_date_str
from core.idempotency import ensure_idempotency
from routes.purchase_report_api import resolve_invoice_tax_split, resolve_invoice_tax_breakdown

_log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["direct_sales"])


# ── Pydantic Models ──────────────────────────────────────────────────────────

class DirectSaleLineBody(BaseModel):
    inv_item_kode: Optional[str] = None
    coa_kode: Optional[str] = ""
    nominal: Decimal
    nominal_diskon: Decimal = Decimal(0)
    qty: Optional[float] = 1.0
    satuan: Optional[str] = ""
    taxes: List[str] = Field(default_factory=list)
    cost_center: Optional[str] = None
    keterangan: Optional[str] = ""

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('nominal', 'nominal_diskon', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v < 0:
            raise ValueError("Nominal tidak boleh negatif.")
        return v

    @field_validator('nominal_diskon', mode='after')
    @classmethod
    def prevent_discount_overflow(cls, v: Decimal, info):
        nom = info.data.get('nominal', Decimal(0))
        if v > nom:
            raise ValueError("Nominal diskon tidak boleh melebihi nominal baris item.")
        return v


class DirectSaleCreateBody(BaseModel):
    no_invoice: Optional[str] = ""
    tanggal: str
    customer_kode: Optional[str] = None
    payment_method_kode: str = "TUNAI"
    bank_account_kode: Optional[str] = None
    debet_coa_kode: Optional[str] = None
    location_kode: Optional[str] = ""
    cost_center: Optional[str] = None
    keterangan: Optional[str] = ""
    no_ref_eksternal: Optional[str] = ""
    lines: List[DirectSaleLineBody]

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v


# ── Helper Functions ─────────────────────────────────────────────────────────

def _resolve_or_create_cash_customer(c, customer_kode: Optional[str], branch_id: int) -> str:
    """
    Memastikan customer_kode valid atau auto-fallback ke customer walk-in/tunai.
    """
    if customer_kode and customer_kode.strip():
        cust = row(c.execute(
            "SELECT kode, is_active FROM customers WHERE kode = ?",
            (customer_kode.strip(),)
        ).fetchone())
        if not cust:
            raise HTTPException(400, f"Customer '{customer_kode}' tidak ditemukan.")
        if cust.get("is_active") == 0:
            raise HTTPException(400, f"Customer '{customer_kode}' tidak aktif.")
        return cust["kode"]

    # Fallback 1: Cek setting customer_walkin_default / customer_pos_default
    for key in ("customer_pos_default", "customer_walkin_default", "default_cash_customer"):
        val = get_setting(c, key, "")
        if val and val.strip():
            cust = row(c.execute("SELECT kode FROM customers WHERE kode=? AND is_active=1", (val.strip(),)).fetchone())
            if cust:
                return cust["kode"]

    # Fallback 2: Cek apakah CUST-TUNAI atau CUST-WALKIN sudah ada
    for def_code in ("CUST-TUNAI", "CUST-WALKIN", "CUST-CASH"):
        cust = row(c.execute("SELECT kode FROM customers WHERE kode=? AND is_active=1", (def_code,)).fetchone())
        if cust:
            return cust["kode"]

    # Fallback 3: Buat CUST-TUNAI jika belum ada (Master data terikat head_branch)
    head_branch = get_head_branch_id(c)
    c.execute(
        """INSERT OR IGNORE INTO customers
           (kode, nama, branch_id, is_active, created_by)
           VALUES ('CUST-TUNAI', 'Pelanggan Tunai / Walk-in', ?, 1, 'system')""",
        (head_branch or branch_id,)
    )
    return "CUST-TUNAI"


def _resolve_debet_account(
    c,
    payment_method_kode: str,
    bank_account_kode: Optional[str],
    explicit_coa: Optional[str],
) -> str:
    """
    Resolve akun kas/bank debet yang valid, leaf, dan bersaldo normal Debit.
    """
    target_coa = ""

    # 1. Explicit COA
    if explicit_coa and explicit_coa.strip():
        target_coa = explicit_coa.strip()
    # 2. Bank account kode
    elif bank_account_kode and bank_account_kode.strip():
        bank_acc = row(c.execute(
            "SELECT coa_kode, is_active FROM bank_accounts WHERE kode = ?",
            (bank_account_kode.strip(),)
        ).fetchone())
        if not bank_acc:
            raise HTTPException(400, f"Rekening Bank '{bank_account_kode}' tidak ditemukan.")
        if bank_acc.get("is_active") == 0:
            raise HTTPException(400, f"Rekening Bank '{bank_account_kode}' tidak aktif.")
        target_coa = bank_acc.get("coa_kode") or ""
    # 3. Setting akun_kas / payment method default
    else:
        # Cek payment_methods
        pm = row(c.execute(
            "SELECT akun_debet_default FROM payment_methods WHERE kode = ?",
            (payment_method_kode,)
        ).fetchone())
        if pm and pm.get("akun_debet_default"):
            target_coa = pm["akun_debet_default"]
        else:
            target_coa = (get_setting(c, "akun_kas", "") or "").strip()

    if not target_coa:
        raise HTTPException(
            400,
            f"Akun Kas/Bank untuk metode pembayaran '{payment_method_kode}' belum dikonfigurasi. "
            "Pilih Rekening Bank atau isi pengaturan Akun Kas (akun_kas)."
        )

    assert_leaf_coa(c, target_coa, f"Akun Kas/Bank Penerimaan ({target_coa})")

    # Validasi Neraca (Aset) Debit
    cat = row(c.execute(
        "SELECT cat.report_type, cat.normal_balance FROM coa c "
        "JOIN coa_categories cat ON cat.id = c.category_id WHERE c.kode = ?",
        (target_coa,)
    ).fetchone())
    if not cat or cat.get("report_type") != "BS" or cat.get("normal_balance") != "D":
        raise HTTPException(
            400,
            f"Akun Kas/Bank '{target_coa}' harus merupakan akun Neraca (Aset) dengan saldo normal Debit."
        )

    return target_coa


def _validate_explicit_location(c, location_kode: Optional[str], branch_id: int) -> str:
    """Validasi lokasi gudang secara eksplisit tanpa silent fallback."""
    lok = (location_kode or "").strip()
    if not lok:
        raise HTTPException(400, "Lokasi gudang (location_kode) wajib dipilih untuk penjualan barang fisik.")
    loc = row(c.execute(
        "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
        (lok,),
    ).fetchone())
    if not loc:
        raise HTTPException(400, f"Lokasi persediaan '{lok}' tidak ditemukan.")
    if int(loc.get("is_active") or 0) != 1:
        raise HTTPException(400, f"Lokasi persediaan '{lok}' tidak aktif.")
    if int(loc.get("branch_id") or 0) != int(branch_id):
        raise HTTPException(400, f"Lokasi persediaan '{lok}' bukan milik cabang aktif.")
    return loc["kode"]


# ── Core Endpoint: POST /api/sales/direct-cash ───────────────────────────────

@router.post("/sales/direct-cash")
def create_direct_cash_sale(
    b: DirectSaleCreateBody,
    idempotency_key: Optional[str] = Header(None),
    user: dict = Depends(get_current_user),
):
    """
    Mencatat dan memposting Penjualan Kas Langsung / Retail POS dalam 1 langkah atomik:
    - Zero Account Receivable (tidak menyentuh akun piutang usaha).
    - Memotong stok fisik dan membukukan valuasi persediaan Moving Weighted Average.
    - Menghasilkan jurnal seimbang tunggal: (Dr) Kas/Bank, (Cr) Pendapatan, (Cr) PPN, (Dr) HPP, (Cr) Persediaan.
    - Status faktur langsung 'LUNAS'.
    """
    if not b.lines:
        raise HTTPException(400, "Penjualan kas langsung harus memiliki minimal 1 baris item.")
    for i, line in enumerate(b.lines):
        if line.qty is None or not math.isfinite(line.qty) or line.qty <= 0:
            raise HTTPException(
                400,
                f"Baris ke-{i+1}: Kuantitas (qty) wajib diisi dan bernilai lebih besar dari 0.",
            )

    with db() as c:
        def _do_action():
            c.begin_write()
            branch_id = get_current_branch_id(c)
            actor = user.get("username", "system") if isinstance(user, dict) else "system"
            actor_id = str(user.get("id", actor)) if isinstance(user, dict) else actor

            # 1. Period Lock Check
            check_period_lock(c, b.tanggal)

            # 2. Resolve Customer & Akun Kas/Bank (Lokasi divalidasi setelah cek jenis item & inv_enabled)
            inv_enabled = is_inventory_enabled(c)
            cust_kode = _resolve_or_create_cash_customer(c, b.customer_kode, branch_id)
            cust = row(c.execute("SELECT * FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
            cust_npwp = cust.get("npwp", "") if cust else ""

            debet_coa = _resolve_debet_account(c, b.payment_method_kode, b.bank_account_kode, b.debet_coa_kode)

            # 3. Cek Status PKP jika ada pajak
            status_pkp = str(get_setting(c, "status_pkp", "0") or "0").strip()

            # 4. Process Lines & Taxes
            prepared_lines = []
            total_before_tax = 0
            total_diskon_sen = 0
            total_ppn_sen = 0
            total_pb1_sen = 0
            total_pph_sen = 0
            has_physical_items = False

            for i, line in enumerate(b.lines):
                nom_sen = to_sen(line.nominal)
                diskon_sen = to_sen(line.nominal_diskon)
                net_sen = nom_sen - diskon_sen
                if nom_sen <= 0:
                    raise HTTPException(400, f"Baris ke-{i+1}: Nominal harus lebih besar dari 0.")

                item_data = None
                rev_coa = ""

                if line.inv_item_kode:
                    item_data = row(c.execute(
                        "SELECT kode, nama, category_kode, jenis, harga_beli_wa FROM inv_items WHERE kode=? AND is_active=1",
                        (line.inv_item_kode,)
                    ).fetchone())
                    if not item_data:
                        raise HTTPException(400, f"Item inventori '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
                    
                    if str(item_data.get("jenis") or "FISIK").upper() in ("FISIK", "RAKITAN"):
                        has_physical_items = True
                        if not inv_enabled:
                            raise HTTPException(
                                400,
                                "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
                                "Untuk transaksi non-gudang, gunakan item JASA atau item kustom non-stok.",
                            )
                        if line.qty is None or not math.isfinite(line.qty) or line.qty <= 0:
                            raise HTTPException(400, f"Baris ke-{i+1}: Kuantitas barang fisik harus lebih besar dari 0.")

                    rev_coa = resolve_inventory_item_coa(c, item_data["category_kode"], target="PENJUALAN")
                    if not rev_coa:
                        raise HTTPException(400, f"Kategori dari item '{line.inv_item_kode}' tidak memiliki COA Penjualan yang dikonfigurasi.")
                else:
                    rev_coa = (
                        line.coa_kode
                        or cust.get("default_coa_kode", "")
                        or get_setting(c, "akun_pendapatan_utama", "")
                    )
                    if not rev_coa:
                        raise HTTPException(400, f"Baris ke-{i+1} memerlukan Akun COA Pendapatan.")

                assert_leaf_coa(c, rev_coa, f"Akun Pendapatan baris ke-{i+1}")

                # Pajak komersial
                line_taxes = []
                line_tax_sen = 0
                for tax_id in line.taxes:
                    tax_rate_obj = get_commercial_tax_rate(c, tax_id, b.tanggal, context="SALES")
                    try:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get("jenis"))
                    except ValueError as exc:
                        raise HTTPException(400, str(exc)) from exc
                    t_sen = calc_commercial_tax(net_sen, tax_rate_obj["tarif_bp"])
                    if tax_nature == "PPN":
                        assert_pkp_effective_for_date(c, b.tanggal)
                        # Penjualan eceran POS (B2C) tidak memvalidasi NPWP pembeli (Faktur Pajak Digunggung)
                        total_ppn_sen += t_sen
                    elif tax_nature == "PB1":
                        total_pb1_sen += t_sen
                    else:
                        total_pph_sen += t_sen

                    line_taxes.append((tax_id, t_sen, tax_rate_obj))
                    line_tax_sen += t_sen

                total_before_tax += net_sen
                total_diskon_sen += diskon_sen
                prepared_lines.append({
                    "line": line,
                    "item_data": item_data,
                    "rev_coa": rev_coa,
                    "nom_sen": nom_sen,
                    "diskon_sen": diskon_sen,
                    "net_sen": net_sen,
                    "line_tax_sen": line_tax_sen,
                    "line_taxes": line_taxes,
                })

            total_tax_sen = total_ppn_sen + total_pb1_sen + total_pph_sen
            total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            if total_sen <= 0:
                raise HTTPException(400, "Total penerimaan penjualan harus lebih besar dari 0.")

            raw_loc = (b.location_kode or "").strip()
            if not inv_enabled:
                loc_kode = ""
            elif has_physical_items:
                loc_kode = _validate_explicit_location(c, raw_loc, branch_id)
            elif raw_loc:
                loc_kode = _validate_explicit_location(c, raw_loc, branch_id)
            else:
                loc_kode = ""

            # 5. Generate Nomor Faktur
            no_inv = b.no_invoice.strip() if b.no_invoice else ""
            if not no_inv:
                no_inv = generate_kode(c, "sales_invoice", transaction_date=b.tanggal)

            # 6. GL Journal Lines Sink
            jnl_lines: List[JournalLine] = []

            # 7. Inventory Out Flow (untuk barang FISIK/RAKITAN saat inv_enabled=True)
            if has_physical_items and inv_enabled:
                inv_lines_data = []
                for index, p_line in enumerate(prepared_lines, start=1):
                    item = p_line["item_data"]
                    if item and str(item.get("jenis") or "").upper() in ("FISIK", "RAKITAN"):
                        inv_lines_data.append({
                            "line_id": index,
                            "inv_item_kode": item["kode"],
                            "qty": p_line["line"].qty,
                            "lot_id": getattr(p_line["line"], "lot_id", None),
                            "cost_center": p_line["line"].cost_center or b.cost_center,
                            "header_cost_center": b.cost_center,
                        })

                if inv_lines_data:
                    execute_invoice_inventory_flow(
                        c,
                        direction='OUT',
                        invoice_kode=no_inv,
                        tanggal=b.tanggal,
                        location_kode=loc_kode,
                        lines_data=inv_lines_data,
                        actor=actor_id,
                        journal_lines=jnl_lines,
                        ref_prefix="POS",
                    )

            # 8. Sisi Finansial Jurnal:
            # (DR) Kas / Bank
            jnl_lines.append(JournalLine(
                coa_kode=debet_coa,
                debit=from_sen(total_sen),
                keterangan=f"Penerimaan Penjualan Kas: {no_inv}",
                customer_kode=cust_kode,
                cost_center=b.cost_center
            ))

            # (CR) Pendapatan Penjualan per baris
            for p_line in prepared_lines:
                jnl_lines.append(JournalLine(
                    coa_kode=p_line["rev_coa"],
                    kredit=from_sen(p_line["net_sen"]),
                    keterangan=p_line["line"].keterangan or b.keterangan or f"Penjualan Kas: {no_inv}",
                    cost_center=p_line["line"].cost_center or b.cost_center,
                    customer_kode=cust_kode
                ))

            # (CR) PPN Keluaran
            if total_ppn_sen > 0:
                akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
                assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")
                jnl_lines.append(JournalLine(
                    coa_kode=akun_ppn,
                    kredit=from_sen(total_ppn_sen),
                    keterangan=f"PPN Keluaran: {no_inv}",
                    customer_kode=cust_kode,
                    cost_center=b.cost_center
                ))

            # (CR) Utang Pajak Daerah PB1
            if total_pb1_sen > 0:
                pb1_lines_by_coa: Dict[str, int] = {}
                for p_line in prepared_lines:
                    for tax_id_val, t_sen, tax_rate_obj in p_line["line_taxes"]:
                        if t_sen > 0 and tax_rate_obj and str(tax_rate_obj.get("jenis") or "").upper() == "PB1":
                            pb1_coa = (tax_rate_obj.get("coa_kode") or tax_rate_obj.get("default_coa_kode") or "").strip()
                            if not pb1_coa:
                                raise HTTPException(
                                    400,
                                    f"Tarif {tax_id_val} (PB1) belum memiliki COA utang pajak daerah."
                                )
                            assert_tax_liability_coa(
                                c,
                                pb1_coa,
                                label=f"Akun Utang Pajak Daerah ({tax_id_val})",
                                account_role_desc="utang pajak daerah (PB1)",
                            )
                            pb1_lines_by_coa[pb1_coa] = pb1_lines_by_coa.get(pb1_coa, 0) + t_sen
                for pb1_coa_k, pb1_nom_sen in pb1_lines_by_coa.items():
                    jnl_lines.append(JournalLine(
                        coa_kode=pb1_coa_k,
                        kredit=from_sen(pb1_nom_sen),
                        keterangan=f"Pajak Daerah (PB1): {no_inv}",
                        customer_kode=cust_kode,
                        cost_center=b.cost_center
                    ))

            # (DR) PPh Pemotongan jika ada (klasifikasi rezim PPh komersial: 23 vs Final Konstruksi vs UMKM)
            if total_pph_sen > 0:
                default_prepaid_coa = require_setting(c, "akun_pph_dibayar_dimuka", "PPh Dibayar Dimuka")
                default_final_beban = get_setting(c, "akun_beban_pph_final_konstruksi") or ""
                default_umkm_coa = get_setting(c, "akun_beban_pph_final_umkm") or ""
                pph_lines_by_coa: Dict[str, int] = {}

                for p_line in prepared_lines:
                    for _, t_sen, tax_rate_obj in p_line["line_taxes"]:
                        if t_sen > 0 and tax_rate_obj and str(tax_rate_obj.get("jenis") or "").upper() == "PPH":
                            rate_kode = (tax_rate_obj.get("kode") or "").upper()
                            target_jenis = classify_commercial_pph_treatment(rate_kode)

                            if target_jenis == "PPH_FINAL":
                                if default_final_beban and c.execute("SELECT 1 FROM coa WHERE kode=? AND is_active=1", (default_final_beban,)).fetchone():
                                    target_coa = default_final_beban
                                else:
                                    raise HTTPException(
                                        400,
                                        "Akun Beban PPh Final Konstruksi belum dikonfigurasi. "
                                        "Tentukan 'akun_beban_pph_final_konstruksi' pada Pengaturan Akuntansi."
                                    )
                            elif target_jenis == "PPH_FINAL_UMKM":
                                if default_umkm_coa and c.execute("SELECT 1 FROM coa WHERE kode=? AND is_active=1", (default_umkm_coa,)).fetchone():
                                    target_coa = default_umkm_coa
                                else:
                                    raise HTTPException(
                                        400,
                                        "Akun Beban PPh Final UMKM belum dikonfigurasi. "
                                        "Tentukan 'akun_beban_pph_final_umkm' pada Pengaturan Akuntansi."
                                    )
                            else:
                                target_coa = default_prepaid_coa
                                target_jenis = "PPH_23"

                            assert_tax_withholding_coa(c, target_coa, target_jenis, f"Akun Potongan Pajak ({rate_kode})")
                            pph_lines_by_coa[target_coa] = pph_lines_by_coa.get(target_coa, 0) + t_sen

                if not pph_lines_by_coa:
                    assert_tax_withholding_coa(c, default_prepaid_coa, "PPH_23", "Akun Potongan Pajak (PPh 23)")
                    pph_lines_by_coa[default_prepaid_coa] = total_pph_sen

                for coa_k, nom_sen_val in pph_lines_by_coa.items():
                    jnl_lines.append(JournalLine(
                        coa_kode=coa_k,
                        debit=from_sen(nom_sen_val),
                        keterangan=f"PPh Pemotongan: {no_inv}",
                        customer_kode=cust_kode,
                        cost_center=b.cost_center
                    ))

            # Verifikasi Balance Journal (Debit == Kredit)
            check_lines = [
                {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
                for l in jnl_lines
            ]
            if not verify_journal_balance(check_lines):
                raise HTTPException(400, "Jurnal penjualan kas langsung tidak seimbang.")

            # Post Journal
            jnl_kode = write_journal(c, JournalPayload(
                tanggal=b.tanggal,
                no_dokumen=no_inv,
                modul=SystemModule.SALES,
                keterangan=f"Penjualan Kas Langsung {no_inv} - {b.keterangan or 'Retail POS'}",
                cost_center=b.cost_center,
                source_type="sales_invoices",
                source_kode=no_inv,
                lines=jnl_lines,
                no_ref_eksternal=b.no_ref_eksternal or ""
            ))

            # 9. INSERT sales_invoices (status='LUNAS', anchor_1='DIRECT_CASH')
            c.execute(
                """INSERT INTO sales_invoices
                   (kode, tanggal, tanggal_jatuh, customer_kode, cost_center,
                    mata_uang_kode, kurs, total_before_tax, total_tax, total,
                    status, location_kode, keterangan, no_ref_eksternal,
                    journal_kode, created_by, branch_id, anchor_1)
                   VALUES (?, ?, ?, ?, ?, 'IDR', '1.00', ?, ?, ?, 'LUNAS', ?, ?, ?, ?, ?, ?, 'DIRECT_CASH')""",
                (
                    no_inv, b.tanggal, b.tanggal, cust_kode, b.cost_center,
                    total_before_tax, total_tax_sen, total_sen,
                    loc_kode, b.keterangan or "Penjualan Kas Langsung (POS)",
                    b.no_ref_eksternal or "", jnl_kode, actor, branch_id
                )
            )

            # 10. INSERT sales_invoice_lines & taxes
            for index, p_line in enumerate(prepared_lines, start=1):
                l = p_line["line"]
                c.execute(
                    """INSERT INTO sales_invoice_lines
                       (header_kode, id, coa_kode, cost_center, nominal, nominal_diskon,
                        keterangan, inv_item_kode, qty, satuan, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        no_inv, index, p_line["rev_coa"], l.cost_center or b.cost_center,
                        p_line["nom_sen"], p_line["diskon_sen"], l.keterangan or "",
                        l.inv_item_kode, l.qty, l.satuan or "", branch_id
                    )
                )

                for tax_id_val, t_sen, tax_rate_obj in p_line["line_taxes"]:
                    c.execute(
                        """INSERT INTO sales_invoice_line_taxes
                           (invoice_kode, line_id, tax_rate_kode, tax_nominal)
                           VALUES (?, ?, ?, ?)""",
                        (no_inv, index, tax_id_val, t_sen)
                    )
                    t_jenis_up = str(tax_rate_obj.get("jenis") or "").strip().upper()
                    if t_jenis_up == "PPN":
                        t_coa_meta = (get_setting(c, "akun_ppn_keluaran", "") or "").strip()
                    elif t_jenis_up == "PB1":
                        t_coa_meta = (tax_rate_obj.get("coa_kode") or tax_rate_obj.get("default_coa_kode") or "").strip()
                    else:
                        t_treat = classify_commercial_pph_treatment(tax_rate_obj.get("kode") or "")
                        if t_treat == "PPH_FINAL":
                            t_coa_meta = (get_setting(c, "akun_beban_pph_final_konstruksi", "") or "").strip()
                        elif t_treat == "PPH_FINAL_UMKM":
                            t_coa_meta = (get_setting(c, "akun_beban_pph_final_umkm", "") or "").strip()
                        else:
                            t_coa_meta = (get_setting(c, "akun_pph_dibayar_dimuka", "") or "").strip()
                    record_tax_ledger_entry(c, {
                        "no_dokumen": no_inv,
                        "modul_sumber": "sales",
                        "partner_kode": cust_kode,
                        "npwp_saat_transaksi": cust_npwp,
                        "dpp_sen": p_line["net_sen"],
                        "tarif_bps": tax_rate_obj["tarif_bp"],
                        "tax_nominal_sen": t_sen,
                        "tax_jenis_kode": tax_rate_obj["jenis"],
                        "journal_kode": jnl_kode,
                        "link_02": json.dumps({
                            "tax_rate_kode": tax_rate_obj.get("kode") or tax_id_val,
                            "coa_kode": t_coa_meta,
                            "tax_nature": t_jenis_up,
                        }),
                    })

            # 11. Linked payment_in_header & payment_in_lines
            pay_kode = generate_kode(c, "payment", transaction_date=b.tanggal)
            c.execute(
                """INSERT INTO payment_in_header
                   (kode, tanggal, customer_kode, payment_method_kode, bank_account_kode,
                    mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal,
                    status, journal_kode, branch_id, anchor_1)
                   VALUES (?, ?, ?, ?, ?, 'IDR', '1.00', ?, ?, ?, 'POSTED', ?, ?, 'DIRECT_CASH')""",
                (
                    pay_kode, b.tanggal, cust_kode, b.payment_method_kode,
                    b.bank_account_kode, total_sen,
                    f"Penerimaan langsung kasir {no_inv}", b.no_ref_eksternal or "",
                    jnl_kode, branch_id
                )
            )

            c.execute(
                """INSERT INTO payment_in_lines
                   (header_kode, id, sales_invoice_kode, nominal_alokasi, keterangan, branch_id)
                   VALUES (?, 1, ?, ?, 'Pelunasan langsung kasir/POS', ?)""",
                (pay_kode, no_inv, total_sen, branch_id)
            )

            # 12. Audit Logging
            write_audit(
                c,
                table="sales_invoices",
                record_id=no_inv,
                action="INSERT",
                new_value={
                    "kode": no_inv,
                    "payment_kode": pay_kode,
                    "customer_kode": cust_kode,
                    "total_sen": total_sen,
                    "status": "LUNAS",
                    "anchor_1": "DIRECT_CASH",
                    "journal_kode": jnl_kode,
                },
                user=actor,
            )

            return {
                "ok": True,
                "kode": no_inv,
                "payment_kode": pay_kode,
                "customer_kode": cust_kode,
                "total": from_sen(total_sen),
                "journal_kode": jnl_kode,
                "message": f"Penjualan langsung {no_inv} berhasil diposting."
            }

        return ensure_idempotency(c, idempotency_key, _do_action)


# ── Listing Endpoint: GET /api/sales/direct-cash ─────────────────────────────

@router.get("/sales/direct-cash")
def list_direct_cash_sales(
    tgl_mulai: Optional[str] = None,
    tgl_akhir: Optional[str] = None,
    status: Optional[str] = None,
    customer_kode: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    user: dict = Depends(get_current_user),
):
    """
    Daftar penjualan kas langsung / retail POS (anchor_1='DIRECT_CASH').
    """
    with db() as c:
        branch_id = get_current_branch_id(c)
        wheres = ["si.anchor_1 = 'DIRECT_CASH'", "si.branch_id = ?"]
        params = [branch_id]

        if tgl_mulai:
            wheres.append("si.tanggal >= ?")
            params.append(tgl_mulai)
        if tgl_akhir:
            wheres.append("si.tanggal <= ?")
            params.append(tgl_akhir)
        if status:
            wheres.append("si.status = ?")
            params.append(status)
        if customer_kode:
            wheres.append("si.customer_kode = ?")
            params.append(customer_kode)

        sql = f"""
            SELECT si.kode, si.tanggal, si.customer_kode, c.nama as customer_nama,
                   si.total_before_tax, si.total_tax, si.total, si.status,
                   si.location_kode, si.keterangan, si.no_ref_eksternal,
                   si.journal_kode, si.created_at, si.created_by,
                   ph.kode as payment_kode, ph.payment_method_kode, ph.bank_account_kode
            FROM sales_invoices si
            LEFT JOIN customers c ON c.kode = si.customer_kode
            LEFT JOIN (
                SELECT pl.sales_invoice_kode, ph.kode, ph.payment_method_kode, ph.bank_account_kode
                FROM payment_in_lines pl
                JOIN payment_in_header ph ON ph.kode = pl.header_kode AND ph.status <> 'VOID'
            ) ph ON ph.sales_invoice_kode = si.kode
            WHERE {' AND '.join(wheres)}
            ORDER BY si.tanggal DESC, si.kode DESC
            LIMIT ?
        """
        params.append(limit)
        items = rows(c.execute(sql, params).fetchall())

        result = []
        for item in items:
            result.append({
                "kode": item["kode"],
                "tanggal": item["tanggal"],
                "customer_kode": item["customer_kode"],
                "customer_nama": item.get("customer_nama") or "-",
                "total_before_tax": from_sen(item["total_before_tax"]),
                "total_tax": from_sen(item["total_tax"]),
                "total": from_sen(item["total"]),
                "status": item["status"],
                "location_kode": item["location_kode"],
                "keterangan": item["keterangan"],
                "no_ref_eksternal": item["no_ref_eksternal"],
                "journal_kode": item["journal_kode"],
                "payment_kode": item.get("payment_kode"),
                "payment_method_kode": item.get("payment_method_kode"),
                "bank_account_kode": item.get("bank_account_kode"),
                "created_at": item["created_at"],
                "created_by": item["created_by"],
            })

        return {"ok": True, "data": result}


# ── Detail Endpoint: GET /api/sales/direct-cash/{kode} ───────────────────────

@router.get("/sales/direct-cash/{kode}")
def get_direct_cash_sale_detail(
    kode: str,
    user: dict = Depends(get_current_user),
):
    """Detail lengkap penjualan kas langsung beserta rincian item dan mutasi persediaan."""
    with db() as c:
        branch_id = get_current_branch_id(c)
        hdr = row(c.execute(
            """SELECT si.*, c.nama as customer_nama
               FROM sales_invoices si
               LEFT JOIN customers c ON c.kode = si.customer_kode
               WHERE si.kode = ? AND si.anchor_1 = 'DIRECT_CASH' AND si.branch_id = ?""",
            (kode, branch_id)
        ).fetchone())

        if not hdr:
            raise HTTPException(404, f"Penjualan langsung '{kode}' tidak ditemukan.")

        lines = rows(c.execute(
            """SELECT sil.*, it.nama as item_nama, it.jenis as item_jenis
               FROM sales_invoice_lines sil
               LEFT JOIN inv_items it ON it.kode = sil.inv_item_kode
               WHERE sil.header_kode = ?
               ORDER BY sil.id ASC""",
            (kode,)
        ).fetchall())

        total_bruto_sen = (
            sum(int(l.get("nominal") or 0) for l in lines)
            if lines
            else int(hdr.get("total_before_tax") or 0)
        )
        total_diskon_sen = sum(int(l.get("nominal_diskon") or 0) for l in lines)
        dpp_net_sen = (
            (total_bruto_sen - total_diskon_sen)
            if lines
            else int(hdr.get("total_before_tax") or 0)
        )

        tax_rows = rows(c.execute(
            """SELECT t.invoice_kode, t.line_id, t.tax_rate_kode, t.tax_nominal,
                      tr.kode AS tax_kode, tr.nama AS tax_nama, tr.tarif_bp,
                      UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis
               FROM sales_invoice_line_taxes t
               LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode
               LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode
               WHERE t.invoice_kode = ?
               ORDER BY t.line_id ASC, t.tax_rate_kode ASC""",
            (kode,)
        ).fetchall())

        tax_row_count = 0
        raw_ppn_sen = 0
        raw_pb1_sen = 0
        raw_pph_sen = 0
        taxes_by_line: Dict[int, list] = {}
        for t in tax_rows:
            lid = t["line_id"]
            t_sen = int(t.get("tax_nominal") or 0)
            tax_row_count += 1
            tax_jenis = str(t.get("jenis") or "").upper()
            if tax_jenis == "PPN":
                raw_ppn_sen += t_sen
            elif tax_jenis == "PB1":
                raw_pb1_sen += t_sen
            elif tax_jenis == "PPH":
                raw_pph_sen += t_sen
            if lid not in taxes_by_line:
                taxes_by_line[lid] = []
            taxes_by_line[lid].append({
                "tax_rate_kode": t["tax_rate_kode"],
                "tax_kode": t.get("tax_kode") or t["tax_rate_kode"],
                "tax_nama": t.get("tax_nama") or t["tax_rate_kode"],
                "tarif_bp": t.get("tarif_bp") or 0,
                "jenis": tax_jenis,
                "tax_nominal": from_sen(t_sen),
            })

        ppn_sen, pb1_sen, pph_sen = resolve_invoice_tax_breakdown(
            dpp_sen=dpp_net_sen,
            total_tax_hdr=int(hdr.get("total_tax") or 0),
            total_sen=int(hdr.get("total") or 0),
            tax_row_count=tax_row_count,
            ppn_sen=raw_ppn_sen,
            pb1_sen=raw_pb1_sen,
            pph_sen=raw_pph_sen,
        )

        formatted_lines = []
        for l in lines:
            formatted_lines.append({
                "id": l["id"],
                "inv_item_kode": l["inv_item_kode"],
                "item_nama": l.get("item_nama") or "-",
                "item_jenis": l.get("item_jenis") or "JASA",
                "coa_kode": l["coa_kode"],
                "qty": l["qty"],
                "satuan": l["satuan"],
                "nominal": from_sen(l["nominal"]),
                "nominal_diskon": from_sen(l["nominal_diskon"]),
                "keterangan": l["keterangan"],
                "taxes": taxes_by_line.get(l["id"], []),
            })

        # Linked Payment
        pay = row(c.execute(
            """SELECT ph.* FROM payment_in_header ph
               JOIN payment_in_lines pl ON pl.header_kode = ph.kode
               WHERE pl.sales_invoice_kode = ? AND ph.status <> 'VOID'""",
            (kode,)
        ).fetchone())

        return {
            "ok": True,
            "data": {
                "kode": hdr["kode"],
                "tanggal": hdr["tanggal"],
                "customer_kode": hdr["customer_kode"],
                "customer_nama": hdr.get("customer_nama") or "-",
                "total_bruto": from_sen(total_bruto_sen),
                "total_diskon": from_sen(total_diskon_sen),
                "dpp_net": from_sen(dpp_net_sen),
                "total_before_tax": from_sen(hdr["total_before_tax"]),
                "ppn": from_sen(ppn_sen),
                "pb1": from_sen(pb1_sen),
                "pph": from_sen(pph_sen),
                "total_tax": from_sen(hdr["total_tax"]),
                "total": from_sen(hdr["total"]),
                "status": hdr["status"],
                "location_kode": hdr["location_kode"],
                "keterangan": hdr["keterangan"],
                "no_ref_eksternal": hdr["no_ref_eksternal"],
                "journal_kode": hdr["journal_kode"],
                "lines": formatted_lines,
                "payment": {
                    "kode": pay["kode"],
                    "payment_method_kode": pay["payment_method_kode"],
                    "bank_account_kode": pay["bank_account_kode"],
                    "nominal_total": from_sen(pay["nominal_total"]),
                    "status": pay["status"],
                } if pay else None
            }
        }


# ── Void Endpoint: POST /api/sales/direct-cash/{kode}/void ───────────────────

@router.post("/sales/direct-cash/{kode}/void")
def void_direct_cash_sale(
    kode: str,
    reason: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
):
    """
    Membatalkan (VOID) penjualan kas langsung secara utuh:
    - Membatalkan jurnal transaksi (void_journal).
    - Mengembalikan stok fisik & valuasi persediaan (_void_movement_core).
    - Membatalkan sales_invoices dan linked payment_in_header.
    - Mereversal rekaman ledger pajak secara non-destructive (tax_ledger_entries).
    """
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"direct-sale:{kode}")
        actor = user.get("username", "system") if isinstance(user, dict) else "system"

        inv = row(c.execute(
            "SELECT * FROM sales_invoices WHERE kode = ? AND anchor_1 = 'DIRECT_CASH'",
            (kode,)
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Penjualan langsung '{kode}' tidak ditemukan.")

        if inv.get("branch_id") != branch_id:
            raise HTTPException(403, "Otorisasi ditolak. Dokumen milik cabang lain.")

        if inv.get("status") == TransactionStatus.VOID.value:
            raise HTTPException(400, "Dokumen sudah berstatus VOID.")

        # Period Lock Guard
        check_period_lock(c, inv["tanggal"])

        # Guard Setoran Pajak Komersial (T-14 / K-17)
        from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
        has_ppn_ledger = bool(_scalar(
            c,
            "SELECT 1 FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'sales' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
            (kode, branch_id),
        ))
        assert_commercial_tax_not_settled(
            c,
            branch_id,
            no_dokumen=kode,
            tanggal=str(inv.get("tanggal") or ""),
            has_ppn=has_ppn_ledger,
            affects_umkm=True,
        )

        # ── Bank Statement & Settlement Extraction ───────────────────────────
        pay_row = row(c.execute(
            "SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode = ? LIMIT 1",
            (kode,)
        ).fetchone())
        pay_kode = pay_row["header_kode"] if pay_row else None

        now_str = get_current_time_str()
        reason_clean = str(reason).strip() if reason is not None else ""
        void_msg = reason_clean or f"Void penjualan langsung {kode} oleh {actor}"

        # 1. Cascade Void Movements
        movements_to_void = rows(c.execute(
            "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = ? AND status = 'POSTED'",
            (f"POS-{kode}", branch_id)
        ).fetchall())

        for mv in movements_to_void:
            _void_movement_core(
                c,
                movement_kode=mv["kode"],
                void_reason=void_msg,
                branch_id=branch_id,
                void_by=actor,
                allow_source_cascade=True,
            )

        # 2. Unclaim Bank Statement & Void Journal (Anti-Deadlock Bank Reconciliation Guard)
        if pay_kode:
            unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
        rev_jnl_kode = ""
        if inv.get("journal_kode"):
            unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=inv["journal_kode"])
            rev_jnl_kode = void_journal(c, no_dokumen=inv["journal_kode"], reason=void_msg, void_by=actor)

        # 3. Reversal Non-Destructive Tax Ledger Entries (Append-Only Audit Trail)
        tax_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("sales",),
            branch_id=branch_id,
            no_dokumen=kode,
            reversal_ref=rev_jnl_kode or kode,
            created_by=actor,
        )

        # 4. Void Linked Payment In Header
        c.execute(
            """UPDATE payment_in_header SET status = 'VOID'
               WHERE kode IN (
                   SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode = ?
               )""",
            (kode,)
        )

        # 5. Void Sales Invoice
        c.execute(
            "UPDATE sales_invoices SET status = 'VOID', updated_at = ?, updated_by = ? WHERE kode = ? AND status != 'VOID'",
            (now_str, actor, kode)
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Penjualan langsung '{kode}' sudah dibatalkan secara konkuren.")

        write_audit(
            c,
            table="sales_invoices",
            record_id=kode,
            action="UPDATE",
            old_value={**inv, "tax_ledger_entries_reversed": tax_rows_reversed},
            new_value={"status": "VOID", "void_reason": void_msg},
            user=actor
        )

        return {"ok": True, "message": f"Penjualan langsung {kode} berhasil dibatalkan (VOID)."}
