# LAMPIRAN VERBATIM KODE, TEST & LOG PYTEST — WAVE 3C

## 1. ISI AKHIR VERBATIM BLOK BERUBAH DI `routes/purchase_api.py`

### 1.1 Import `InvalidOperation` (`routes/purchase_api.py:10-18`)

```python
import json
from typing import Optional, List, Any
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta
from core.time_helper import get_current_time_str, calculate_due_date
from fastapi import APIRouter, HTTPException, Header, Query, Depends
from core.auth import get_current_user
from pydantic import BaseModel, field_validator, model_validator
```

### 1.2 `InstantCashBody` & Helper Bersama `_validate_base_currency_and_kurs` + `_resolve_and_validate_purchase_line_coa` (`routes/purchase_api.py:206-336`)

```python
class InstantCashBody(BaseModel):
    no_invoice: str
    tanggal: str
    tanggal_jatuh: str = ''
    vendor_kode: str
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    cost_center: Optional[str] = None
    default_coa_kode: str = ''
    keterangan: str = ''
    no_surat_jalan: str = ''
    no_ref_eksternal: str = ''
    no_faktur_pajak: str = ''
    po_kode: Optional[str] = None
    location_kode: Optional[str] = None
    nota_fisik_status: str = 'BELUM'
    nota_fisik_catatan: str = ''
    lines: List[InvoiceLineBody]
    payment_method_kode: str = 'TRANSFER'
    tanggal_bayar: str
    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 4] FIX pre-existing
    # crash 500: handler memakai b.ref_bank_index (validasi "wajib diisi", lookup
    # bank_statements STAGING, INSERT payments, claim_bank_statement) tetapi field
    # tidak pernah ada di model → AttributeError di SEMUA request instant-cash.
    # Additive + default '' agar backward compatible.
    ref_bank_index: str = ''

    @field_validator('cost_center', 'po_kode', 'location_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


# ── HELPERS ───────────────────────────────────────────────────────────────────

def _validate_base_currency_and_kurs(c, mata_uang_kode: Optional[str], kurs: Any) -> tuple[str, str]:
    """Fail-closed guard: hanya izinkan mata uang fungsional dasar dengan kurs = 1."""
    base_ccy = (get_setting(c, 'mata_uang_dasar', '') or 'IDR').strip().upper()
    ccy = (mata_uang_kode or '').strip().upper()
    if not ccy or ccy != base_ccy:
        raise HTTPException(
            400,
            f"Transaksi mata uang asing ('{ccy or '-'}') belum didukung. Hanya mata uang dasar '{base_ccy}' yang diizinkan."
        )
    if isinstance(kurs, bool) or kurs is None:
        raise HTTPException(400, f"Kurs tidak valid untuk mata uang dasar '{base_ccy}'. Wajib bernilai 1.")
    kurs_raw = str(kurs).strip()
    if not kurs_raw:
        raise HTTPException(400, f"Kurs wajib diisi dan bernilai 1 untuk mata uang dasar '{base_ccy}'.")
    try:
        kurs_dec = Decimal(kurs_raw)
    except (InvalidOperation, ValueError, TypeError):
        raise HTTPException(400, f"Format kurs '{kurs}' tidak valid.")
    if kurs_dec.is_nan() or kurs_dec.is_infinite() or kurs_dec <= Decimal('0') or kurs_dec != Decimal('1'):
        raise HTTPException(
            400,
            f"Kurs '{kurs}' ditolak. Transaksi dalam '{base_ccy}' wajib menggunakan kurs = 1."
        )
    return ccy, kurs_raw


def _resolve_and_validate_purchase_line_coa(
    c,
    line: InvoiceLineBody,
    *,
    line_idx: int,
    header_cost_center: Optional[str],
    item_data: dict,
    item_kode: str,
    inv_enabled: bool,
) -> str:
    """Auto-resolve atau validasi ketat manual override line.coa_kode (dipakai bersama create_invoice & create_instant_cash)."""
    is_proyek = bool(line.cost_center or header_cost_center)
    is_jasa = (item_data.get('jenis') == 'JASA')
    manual_coa = (line.coa_kode or '').strip()

    if not manual_coa:
        if is_proyek or is_jasa or not inv_enabled:
            coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='HPP')
            if not coa_target:
                raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA HPP yang dikonfigurasi.")
        else:
            coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
            if not coa_target:
                raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA Persediaan yang dikonfigurasi.")
        return coa_target

    akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
    if manual_coa == akun_hutang:
        raise HTTPException(
            400,
            f"Baris ke-{line_idx}: Akun '{manual_coa}' adalah akun Hutang Dagang dan tidak boleh digunakan pada baris pembelian."
        )

    assert_leaf_coa(c, manual_coa, f"Baris ke-{line_idx}: Akun COA")

    coa_meta = row(c.execute(
        "SELECT c.kode, c.nama, c.is_contra, cat.normal_balance, cat.nama AS cat_nama "
        "FROM coa c "
        "JOIN coa_categories cat ON cat.id = c.category_id "
        "WHERE c.kode = ? AND c.is_active = 1",
        (manual_coa,)
    ).fetchone())
    if not coa_meta:
        raise HTTPException(400, f"Baris ke-{line_idx}: Akun COA '{manual_coa}' tidak valid atau tidak aktif.")
    if int(coa_meta.get('is_contra') or 0) != 0:
        raise HTTPException(
            400,
            f"Baris ke-{line_idx}: Akun '{manual_coa} — {coa_meta['nama']}' adalah akun kontra dan tidak dapat digunakan pada baris pembelian."
        )
    if str(coa_meta.get('normal_balance') or '').strip().upper() != 'D':
        raise HTTPException(
            400,
            f"Baris ke-{line_idx}: Akun '{manual_coa} — {coa_meta['nama']}' bersaldo normal '{coa_meta.get('normal_balance')}' "
            f"({coa_meta.get('cat_nama')}). Baris pembelian wajib menggunakan akun bersaldo normal Debet."
        )

    if inv_enabled and not is_proyek and not is_jasa:
        expected_inv_coa = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
        if not expected_inv_coa:
            raise HTTPException(400, f"Baris ke-{line_idx}: Kategori dari item '{item_kode}' tidak memiliki COA Persediaan yang dikonfigurasi.")
        if manual_coa != expected_inv_coa:
            raise HTTPException(
                400,
                f"Baris ke-{line_idx}: Item fisik '{item_kode}' masuk gudang persediaan dan wajib menggunakan COA Persediaan "
                f"'{expected_inv_coa}', bukan '{manual_coa}' (mencegah divergensi GL vs valuasi stok)."
            )

    return manual_coa
```

### 1.3 `create_invoice` — Validasi Valas, `validate_po_link` dengan `vendor_kode`, dan Guard `line.coa_kode` (`routes/purchase_api.py:639-774`)

```python
@router.post("/purchase/invoices")
def create_invoice(
    b: InvoiceBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: Optional[dict] = Depends(get_current_user),
):
    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris item")

    with db() as c:
        def _do_action():
            actor = user.get("username") if isinstance(user, dict) else "system"
            check_period_lock(c, b.tanggal)
            norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)

            # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled & lokasi]
            current_branch = get_current_branch_id(c)
            inv_enabled = is_inventory_enabled(c)
            effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None

            # [PO-MATCH F3] KERAS: integritas rujukan PO + penempatan barang atomis.
            # Jalur tanpa PO tetap sah (po_kode kosong = keduanya lolos).
            try:
                validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))

            # Validasi status proyek / cost center (anti-leaking ke proyek tertutup)
            cost_centers_to_check = set()
            if b.cost_center:
                cost_centers_to_check.add(b.cost_center)
            for line in b.lines:
                if line.cost_center:
                    cost_centers_to_check.add(line.cost_center)
            for cc_kode in cost_centers_to_check:
                # ==============================================================================
                # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
                # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
                #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
                # ==============================================================================
                assert_active_cost_center(c, cc_kode, context="Transaksi biaya")

            # Validasi vendor
            v = row(c.execute("SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1", (b.vendor_kode,)).fetchone())
            if not v:
                raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan")
            vendor_npwp = v.get('npwp', '')

            # ==============================================================================
            # [CONSOLIDATED TO core.time_helper.calculate_due_date]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # # Validasi kronologis tanggal jatuh tempo & fallback cerdas termin vendor
            # tanggal_faktur = (b.tanggal or '').strip()
            # tanggal_jatuh = (b.tanggal_jatuh or '').strip()
            # if tanggal_jatuh:
            #     if tanggal_jatuh < tanggal_faktur:
            #         raise HTTPException(422, "Tanggal jatuh tempo tidak boleh mendahului tanggal faktur")
            # else:
            #     term_kode = v.get('payment_term_kode')
            #     hari_jatuh = 0
            #     if term_kode:
            #         pt = row(c.execute("SELECT hari_jatuh_tempo FROM payment_terms WHERE kode = ?", (term_kode,)).fetchone())
            #         if pt and pt.get('hari_jatuh_tempo') is not None:
            #             hari_jatuh = int(pt['hari_jatuh_tempo'])
            #     if hari_jatuh > 0:
            #         try:
            #             dt = datetime.strptime(tanggal_faktur, "%Y-%m-%d")
            #             tanggal_jatuh = (dt + timedelta(days=hari_jatuh)).strftime("%Y-%m-%d")
            #         except ValueError:
            #             tanggal_jatuh = tanggal_faktur
            #     else:
            #         tanggal_jatuh = tanggal_faktur
            # ==============================================================================
            tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, v.get('payment_term_kode'))

            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
            # if npwp_required == '1':
            #     vendor_detail = row(c.execute(
            #         "SELECT npwp FROM vendors WHERE kode=:kode",
            #         {'kode': b.vendor_kode}
            #     ).fetchone())
            #     if not vendor_detail or not vendor_detail['npwp']:
            #         raise HTTPException(
            #             400,
            #             f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
            #         )
            # ==============================================================================
            assert_partner_tax_compliance(c, 'vendor', b.vendor_kode)

            # Hitung total
            total_before_tax = 0
            total_tax = 0
            total_diskon_sen = 0
            total_ppn_sen = 0
            total_pb1_sen = 0
            total_pph_sen = 0
            prepared_lines = []

            for i, line in enumerate(b.lines):
                # [REFACTOR] Normalisasi hierarki data secara transparan sebelum masuk ke SQL/Logika lanjutan
                if not line.cost_center:
                    line.cost_center = b.cost_center
                if not line.keterangan:
                    line.keterangan = b.keterangan

                # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
                item_kode = (line.inv_item_kode or '').strip()
                if not item_kode:
                    raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")

                item_data = row(c.execute(
                    "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
                    (item_kode,)
                ).fetchone())
                if not item_data:
                    raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")

                line.inv_item_kode = item_kode

                # Auto-resolve / Guard COA
                line.coa_kode = _resolve_and_validate_purchase_line_coa(
                    c,
                    line,
                    line_idx=i + 1,
                    header_cost_center=b.cost_center,
                    item_data=item_data,
                    item_kode=item_kode,
                    inv_enabled=inv_enabled,
                )
```

### 1.4 `_get_vendor_dp_balance_sen`, `get_vendor_dp_balance`, & `_create_payment_out_core` (`routes/purchase_api.py:1356-1495`)

```python
# [FROZEN SECTION] Modul pembayaran hutang (Payment Out) telah dikunci sesuai arsitektur Zero-Trust (DBV-70). Jangan ubah struktur parameter atau penghapusan write_audit.
def _get_vendor_dp_balance_sen(c, vendor_kode: str, branch_id: int, as_of_date: Optional[str] = None) -> int:
    akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
    query = """
        SELECT COALESCE(SUM(jl.debit),0) - COALESCE(SUM(jl.kredit),0) AS saldo_sen
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode=jl.header_kode
        WHERE jl.coa_kode=?
          AND jl.vendor_kode=?
          AND jl.branch_id=?
          AND jh.branch_id=?
          AND jh.is_void=0
          AND COALESCE(jh.reversal_of_kode,'')=''
    """
    params: list[Any] = [akun_um, vendor_kode, branch_id, branch_id]
    as_of_clean = (as_of_date or '').strip()
    if as_of_clean:
        query += "\n          AND jh.tanggal <= ?"
        params.append(as_of_clean)
    row_res = c.execute(query, tuple(params)).fetchone()
    if not row_res:
        return 0
    val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
    return int(val or 0)


@router.get("/purchase/vendor-dp-balance")
def get_vendor_dp_balance(vendor_kode: str = Query(...), as_of_date: Optional[str] = Query(None)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        saldo_sen = _get_vendor_dp_balance_sen(c, vendor_kode, branch_id, as_of_date=as_of_date)
        return {
            "ok": True,
            "vendor_kode": vendor_kode,
            "saldo": _money_response(saldo_sen),
            "saldo_sen": saldo_sen,
        }


# [OVERRIDE FROZEN FUNCTION: create_payment_out — WS-3 Zero-Trust Actor Identity Purge]
@router.post("/purchase/payments-out")
def create_payment_out(
    b: PaymentOutBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        def _do_payment():
            return _create_payment_out_core(c, b, actor)
        return ensure_idempotency(c, idempotency_key, _do_payment)


def _create_payment_out_core(c, b: PaymentOutBody, actor: str):
    check_period_lock(c, b.tanggal)
    norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
    nominal_total_sen = to_sen(b.nominal_total)
    if nominal_total_sen <= 0:
        raise HTTPException(400, "Nominal pembayaran harus > 0")

    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris alokasi (lines)")

    seen_invoice_kodes = set()
    for line in b.lines:
        clean_inv = (line.invoice_kode or '').strip()
        if clean_inv:
            norm_inv = clean_inv.upper()
            if norm_inv in seen_invoice_kodes:
                raise HTTPException(
                    400,
                    f"Duplikasi invoice '{clean_inv}' dalam satu payload pembayaran tidak diizinkan."
                )
            seen_invoice_kodes.add(norm_inv)

    if any(line.invoice_kode for line in b.lines) and not b.vendor_kode:
        raise HTTPException(
            400,
            "Pembayaran invoice pembelian membutuhkan vendor_kode pada header.",
        )

    branch_id = get_current_branch_id(c)

    pm = row(c.execute(
        "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
        (b.payment_method_kode,)
    ).fetchone())
    if not pm:
        raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid")

    # MASTER CONTRACT: POTONG_DP dan KAS_KECIL adalah internal settlement.
    # is_non_cash=1 berarti event payment-out ini tidak membuat mutasi rekening
    # bank/kas baru; saldo yang dikredit berasal dari aset/subledger yang sudah
    # terbentuk sebelumnya. Ini bukan klasifikasi jenis COA yang dikredit.
    if b.payment_method_kode in {'POTONG_DP', 'KAS_KECIL'} and int(pm.get('is_non_cash') or 0) != 1:
        raise HTTPException(
            409,
            f"Konfigurasi master '{b.payment_method_kode}' tidak valid: internal settlement wajib is_non_cash=1.",
        )

    from core.numbering import generate_kode
    pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal)

    docs_with_sisa = []
    stored_bank_kode = None

    if b.payment_method_kode == 'POTONG_DP':
        if not b.vendor_kode:
            raise HTTPException(400, "Pembayaran POTONG_DP membutuhkan vendor_kode.")
        if b.bank_account_kode or b.employee_kode or b.worker_kode:
            raise HTTPException(400, "Pembayaran POTONG_DP tidak boleh mengisi akun bank, karyawan, atau pekerja.")
        for line in b.lines:
            if not line.invoice_kode or line.kasbon_kode:
                raise HTTPException(400, "Alokasi POTONG_DP hanya untuk invoice pembelian, bukan kasbon.")

        akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
        c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")

        dp_balance_as_of_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=b.tanggal)
        if dp_balance_as_of_sen <= 0 or nominal_total_sen > dp_balance_as_of_sen:
            raise HTTPException(
                400,
                f"Saldo uang muka vendor per {b.tanggal} ({from_sen(dp_balance_as_of_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
            )
        dp_balance_total_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id, as_of_date=None)
        if dp_balance_total_sen <= 0 or nominal_total_sen > dp_balance_total_sen:
            raise HTTPException(
                400,
                f"Total saldo uang muka vendor ({from_sen(dp_balance_total_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
            )

        credit_line = JournalLine(
            coa_kode=akun_um,
            kredit=b.nominal_total,
            keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
            vendor_kode=b.vendor_kode
        )
```

### 1.5 `create_instant_cash` — Validasi Awal, PO Link, Guard COA, Step F, dan `sync_po_status` (`routes/purchase_api.py:2042-2159` & `L2530-2628`)

```python
@router.post("/purchase/instant-cash")
def create_instant_cash(
    b: InstantCashBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: Optional[dict] = Depends(get_current_user),
):
    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris item")
    if not b.ref_bank_index:
        raise HTTPException(400, "ref_bank_index wajib diisi")

    with db() as c:
        def _do_action():
            actor = user.get("username") if isinstance(user, dict) else "system"
            tgl_faktur = (b.tanggal or '').strip()
            tgl_bayar = (b.tanggal_bayar or '').strip()
            if not tgl_bayar or tgl_bayar < tgl_faktur:
                raise HTTPException(
                    400,
                    f"Pelanggaran Kronologis (Cut-Off): Tanggal pembayaran ({tgl_bayar or '-'}) tidak boleh lebih awal dari tanggal faktur ({tgl_faktur})."
                )
            check_period_lock(c, b.tanggal)
            if b.tanggal_bayar and b.tanggal_bayar != b.tanggal:
                check_period_lock(c, b.tanggal_bayar)
            norm_ccy, norm_kurs = _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
            current_branch = get_current_branch_id(c)
            from core.settings import get_head_branch_id
            head_branch = get_head_branch_id(c)

            # [OVERRIDE FROZEN FILE: create_instant_cash — T-05 K-08: Kepatuhan inv_enabled & lokasi]
            inv_enabled = is_inventory_enabled(c)
            effective_location_kode = ((b.location_kode or '').strip() or None) if inv_enabled else None

            # ── STEP A: Validasi sebelum tulis DB ─────────────────────────────────
            try:
                validate_po_link(c, b.po_kode, current_branch, vendor_kode=b.vendor_kode)
                validate_placement(c, b.location_kode, b.lines, b.cost_center, branch_id=current_branch)
            except ValueError as ve:
                raise HTTPException(422, str(ve))

            cost_centers_to_check = set()
            if b.cost_center:
                cost_centers_to_check.add(b.cost_center)
            for line in b.lines:
                if line.cost_center:
                    cost_centers_to_check.add(line.cost_center)
            for cc_kode in cost_centers_to_check:
                # ==============================================================================
                # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (cc_kode,)).fetchone())
                # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
                #     raise HTTPException(400, f"Proyek '{cc_kode}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
                # ==============================================================================
                assert_active_cost_center(c, cc_kode, context="Transaksi biaya")

            vnd = row(c.execute(
                "SELECT kode, npwp, default_coa_kode, is_pkp, payment_term_kode FROM vendors WHERE kode=? AND is_active=1",
                (b.vendor_kode,)
            ).fetchone())
            if not vnd:
                raise HTTPException(400, f"Vendor '{b.vendor_kode}' tidak ditemukan atau tidak aktif")
            vendor_npwp = vnd.get('npwp', '')

            # ==============================================================================
            # [CONSOLIDATED TO core.settings.assert_partner_tax_compliance]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # npwp_required = require_setting(c, 'npwp_vendor_required', 'NPWP Vendor Wajib')
            # if npwp_required == '1' and not vendor_npwp:
            #     raise HTTPException(
            #         400,
            #         f"Vendor '{b.vendor_kode}' wajib memiliki NPWP/NIK berdasarkan pengaturan sistem."
            #     )
            # ==============================================================================
            assert_partner_tax_compliance(c, 'vendor', b.vendor_kode, vendor_npwp)

            company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)

            # ── STEP B: Hitung pajak & total ──────────────────────────────────────────
            total_before_tax = 0
            total_ppn_sen = 0
            total_pb1_sen = 0
            total_pph_sen = 0
            total_tax = 0
            total_diskon_sen = 0
            prepared_lines = []

            for i, line in enumerate(b.lines):
                if not line.cost_center:
                    line.cost_center = b.cost_center
                if not line.keterangan:
                    line.keterangan = b.keterangan

                # [F-03] Validasi Master Item Wajib (Barang Fisik maupun Jasa/Nonstok)
                item_kode = (line.inv_item_kode or '').strip()
                if not item_kode:
                    raise HTTPException(400, f"Baris ke-{i+1}: Seluruh baris pembelian wajib memilih Master Item (inv_item_kode).")

                item_data = row(c.execute(
                    "SELECT kode, nama, harga_beli_wa, category_kode, jenis FROM inv_items WHERE kode=? AND is_active=1",
                    (item_kode,)
                ).fetchone())
                if not item_data:
                    raise HTTPException(400, f"Baris ke-{i+1}: Item '{item_kode}' tidak ditemukan atau tidak aktif.")

                line.inv_item_kode = item_kode

                # Smart COA Auto-Resolve & Guard Override (Strict Single Truth & Foreign Key Safety)
                line.coa_kode = _resolve_and_validate_purchase_line_coa(
                    c,
                    line,
                    line_idx=i + 1,
                    header_cost_center=b.cost_center,
                    item_data=item_data,
                    item_kode=item_kode,
                    inv_enabled=inv_enabled,
                )
```

```python
            # ── STEP F: GL Journal pembayaran (DR Hutang / CR Bank) ────────────────
            jnl_kode_pay = write_journal(c, JournalPayload(
                tanggal=b.tanggal_bayar,
                no_dokumen=pay_kode,
                modul=SystemModule.PURCHASE_PAYMENT,
                keterangan=f"Bayar Tunai {inv_kode} - {b.vendor_kode}",
                cost_center=b.cost_center,
                source_type='payment_out_header',
                source_kode=pay_kode,
                lines=[
                    # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 5]
                    # FIX pre-existing crash: total (int sen) wajib konversi from_sen
                    # (kontrak journal_service: debit/kredit WAJIB Decimal Rupiah).
                    JournalLine(
                        coa_kode=akun_hutang,
                        debit=from_sen(total),
                        keterangan=f"Pelunasan {inv_kode}",
                        vendor_kode=b.vendor_kode,
                    ),
                    JournalLine(
                        coa_kode=bank_coa,
                        kredit=from_sen(total),
                        keterangan=f"Bayar {inv_kode}",
                    ),
                ],
            ))

            # ── STEP G: INSERT payments ────────────────────────────────────────────────
            c.execute(
                # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 6] FIX
                # pre-existing crash 500: INSERT INTO `payments` — tabel DIHAPUS
                # sejak migrasi DBV-57 (diganti payment_out_header/_lines) →
                # "no such table: payments" di SEMUA request instant-cash. Port ke
                # skema DBV-57+; link bank statement via verify_and_claim_bank_statement (STEP B2).
                # [SOLUSI-2b] link_01 = ref_bank_index untuk relasi timbal balik payment ↔ mutasi bank
                "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, "
                "bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, status, journal_kode, branch_id, link_01) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    pay_kode,
                    b.tanggal_bayar,
                    b.vendor_kode,
                    b.payment_method_kode,
                    bank_account_kode,
                    b.mata_uang_kode,
                    str(b.kurs),
                    total,
                    b.keterangan,
                    'POSTED',
                    jnl_kode_pay,
                    get_current_branch_id(c),
                    b.ref_bank_index
                )
            )
            c.execute(
                "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, "
                "nominal_alokasi, keterangan, branch_id) VALUES(?,?,?,?,?,?)",
                (
                    pay_kode,
                    1,
                    inv_kode,
                    total,
                    f"Bayar Tunai {inv_kode}",
                    get_current_branch_id(c)
                )
            )
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, bagian 8b] Audit
            # link: purchase_invoices.link_01 ↔ pay_kode (konvensi lintas modul,
            # kontrak f08: "link_01 tertaut ke payment_out_header").
            c.execute("UPDATE purchase_invoices SET link_01=? WHERE kode=?", (pay_kode, inv_kode))

            # ── STEP H: Bank Claim Verified ──────────────────────────────────────────
            # Mutasi bank telah diklaim secara atomik oleh Single Gatekeeper di STEP B2.

            # ── STEP I: Update status invoice ───────────────────────────────────────
            _update_invoice_status(c, inv_kode)

            if b.po_kode:
                sync_po_status(c, b.po_kode)

            write_audit(
                c,
                table='purchase_invoices',
                record_id=inv_kode,
                action='INSERT',
                new_value={"kode": inv_kode, "tanggal": b.tanggal, "vendor_kode": b.vendor_kode, "total": total, "status": TransactionStatus.LUNAS.value},
                user=actor,
            )
            write_audit(
                c,
                table='payment_out_header',
                record_id=pay_kode,
                action='INSERT',
                new_value={"kode": pay_kode, "tanggal": b.tanggal_bayar, "vendor_kode": b.vendor_kode, "nominal_total": total, "status": "POSTED"},
                user=actor,
            )

            return {"ok": True, "inv_kode": inv_kode, "pay_kode": pay_kode}
        return ensure_idempotency(c, idempotency_key, _do_action)
```

---

## 2. ISI PENUH VERBATIM `tests/test_wave3c_purchase_integrity.py` (`L1-848`)

```python
import sqlite3
from decimal import Decimal
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.enums import SystemModule
from core.journal_service import JournalLine, JournalPayload, write_journal
from core.money import from_sen, to_sen
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.purchase_api import router as purchase_router


def _build_test_client() -> TestClient:
    app = FastAPI()
    app.include_router(purchase_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "wave3c_tester",
        "role": "admin",
    }
    return TestClient(app)


def _init_empty_ddl_db(db_path: str) -> None:
    """Bangun DB uji murni dari _create_database tanpa _seed_data."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.execute(
        "INSERT OR IGNORE INTO schema_version(version, notes) VALUES (?, ?)",
        (SCHEMA_VERSION_INT, "wave3c empty-ddl synthetic test"),
    )
    conn.commit()
    conn.close()


def _insert_synthetic_master(c, *, inv_enabled: str = "1", status_pkp: str = "0") -> None:
    """Isi master sintetik non-konvensional (0 _seed_data)."""
    c.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (10000, 'HQSYN', 'Pusat Sintetik', 1)"
    )
    c.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (20000, 'BRSYN', 'Cabang Sintetik', 1)"
    )

    settings_rows = [
        ("current_branch_id", "10000"),
        ("head_branch_id", "10000"),
        ("status_pkp", status_pkp),
        ("pkp_effective_date", "2026-01-01" if status_pkp == "1" else ""),
        ("npwp_vendor_required", "0"),
        ("inv_enabled", inv_enabled),
        ("akun_hutang", "AP-SYN-01"),
        ("akun_um_vendor", "DPV-SYN-01"),
        ("akun_ppn_masukan", "PPN-SYN-01"),
        ("inv_coa_persediaan", "STK-SYN-01"),
        ("inv_coa_hpp", "EXP-SYN-01"),
        ("akun_kas", "CAS-SYN-01"),
        ("akun_kas_kecil", "PTC-SYN-01"),
        ("akun_laba_ditahan", "EQT-SYN-01"),
        ("akun_modal_pemilik", "EQT-SYN-01"),
    ]
    for k, v in settings_rows:
        c.execute("INSERT INTO settings(key, value) VALUES (?, ?)", (k, v))

    c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-10', 10000, 'OPEN')")
    c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-10', 20000, 'OPEN')")
    c.execute(
        "INSERT INTO module_registry(module_key, label, is_active, branch_id) VALUES ('purchase', 'Pembelian Sintetik', 1, 10000)"
    )

    cat_rows = [
        (1, "CAT-AST", "Aset Sintetik", "D", "BS"),
        (2, "CAT-LIA", "Liabilitas Sintetik", "K", "BS"),
        (3, "CAT-EXP", "Beban Sintetik", "D", "PL"),
        (4, "CAT-REV", "Pendapatan Sintetik", "K", "PL"),
        (5, "CAT-EQT", "Ekuitas Sintetik", "K", "BS"),
    ]
    for cid, ck, cn, nb, rt in cat_rows:
        c.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, branch_id) VALUES (?, ?, ?, ?, ?, 10000)",
            (cid, ck, cn, nb, rt),
        )

    coa_rows = [
        ("HDR-SYN-00", "Induk Beban Sintetik", 3, 0, 0, 1),
        ("AP-SYN-01", "Hutang Dagang Sintetik", 2, 1, 0, 1),
        ("EXP-SYN-01", "Beban HPP Sintetik", 3, 1, 0, 1),
        ("EXP-SYN-02", "Beban Operasional Sintetik", 3, 1, 0, 1),
        ("STK-SYN-01", "Persediaan Sintetik Satu", 1, 1, 0, 1),
        ("STK-SYN-02", "Persediaan Sintetik Dua", 1, 1, 0, 1),
        ("DPV-SYN-01", "Uang Muka Vendor Sintetik", 1, 1, 0, 1),
        ("BNK-SYN-01", "Bank Sintetik", 1, 1, 0, 1),
        ("CAS-SYN-01", "Kas Sintetik", 1, 1, 0, 1),
        ("PTC-SYN-01", "Kas Kecil Sintetik", 1, 1, 0, 1),
        ("PPN-SYN-01", "PPN Masukan Sintetik", 1, 1, 0, 1),
        ("PB1-SYN-01", "Beban Pajak Daerah Sintetik", 3, 1, 0, 1),
        ("WHT-SYN-01", "Utang PPh Sintetik", 2, 1, 0, 1),
        ("REV-SYN-01", "Pendapatan Sintetik", 4, 1, 0, 1),
        ("EQT-SYN-01", "Ekuitas Sintetik", 5, 1, 0, 1),
        ("CTR-SYN-01", "Kontra Beban Sintetik", 3, 1, 1, 1),
    ]
    for kode, nama, cat_id, is_leaf, is_contra, is_active in coa_rows:
        c.execute(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, branch_id) VALUES (?, ?, ?, ?, ?, ?, 10000)",
            (kode, nama, cat_id, is_leaf, is_contra, is_active),
        )

    rules = [
        ("purchase_invoice", "Faktur Pembelian", "PINVS", 3, "monthly", "purchase_invoices", "kode"),
        ("payment", "Pembayaran Keluar", "PAYS", 3, "monthly", "payment_out_header", "kode"),
        ("journal", "Jurnal Umum", "JRNS", 3, "monthly", "journal_header", "kode"),
        ("inv_movement", "Mutasi Stok", "IVMS", 5, "monthly", "inv_movements", "kode"),
    ]
    for ent, lbl, pref, pad, ptype, tbl, col in rules:
        c.execute(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (ent, lbl, pref, pad, ptype, tbl, col),
        )

    pm_rows = [
        ("TRANSFER", "Transfer Bank Sintetik", 0, "BNK-SYN-01"),
        ("POTONG_DP", "Potong DP Sintetik", 1, ""),
        ("TUNAI", "Tunai Sintetik", 0, "CAS-SYN-01"),
    ]
    for kode, label, is_nc, akun_def in pm_rows:
        c.execute(
            "INSERT INTO payment_methods(kode, label, is_active, akun_debet_default, is_non_cash) VALUES (?, ?, 1, ?, ?)",
            (kode, label, akun_def, is_nc),
        )

    c.execute("INSERT INTO tax_jenis(kode, label, requires_pkp) VALUES ('PPN', 'PPN Sintetik', 1)")
    c.execute("INSERT INTO tax_jenis(kode, label, requires_pkp) VALUES ('PB1', 'PB1 Sintetik', 0)")
    c.execute("INSERT INTO tax_jenis(kode, label, requires_pkp) VALUES ('PPH', 'PPh Sintetik', 0)")

    c.execute(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('TAX-PPN-SYN', 'PPN 11% Sintetik', 'PPN', 1100, 'PPN-SYN-01', '2025-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('TAX-PB1-SYN', 'PB1 10% Sintetik', 'PB1', 1000, 'PB1-SYN-01', '2025-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('TAX-PPH-SYN', 'PPh 2% Sintetik', 'PPH', 200, 'WHT-SYN-01', '2025-01-01', 1, 10000)"
    )

    c.execute(
        "INSERT INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES ('VND-SYN-A', 'Vendor Sintetik A', 1, 1, 10000)"
    )
    c.execute(
        "INSERT INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES ('VND-SYN-B', 'Vendor Sintetik B', 1, 1, 10000)"
    )

    c.execute(
        "INSERT INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, branch_id) "
        "VALUES ('CAT-SYN-1', 'Kategori Sintetik 1', 'STK-SYN-01', 'EXP-SYN-01', 10000)"
    )
    c.execute(
        "INSERT INTO inv_locations(kode, nama, is_active, branch_id) VALUES ('LOC-SYN-1', 'Gudang Sintetik 1', 1, 10000)"
    )
    c.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
        "VALUES ('ITM-FIS-01', 'Barang Fisik Sintetik', 'FISIK', 'CAT-SYN-1', 'pcs', 1, 10000)"
    )
    c.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
        "VALUES ('ITM-JAS-01', 'Jasa Sintetik', 'JASA', 'CAT-SYN-1', 'ls', 1, 10000)"
    )
    c.execute(
        "INSERT INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('PRY-SYN-01', 'Proyek Sintetik 01', 'Aktif', 1, 10000)"
    )
    c.execute(
        "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BA-SYN-01', 'Bank Sintetik', '9990001', 'Rek Sintetik', 'BNK-SYN-01', 1, 10000)"
    )


def _insert_bank_stmt(c, index_id: str, nominal_sen: int, tanggal: str = "2026-10-10", branch_id: int = 10000) -> None:
    c.execute(
        "INSERT INTO bank_statements("
        "index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, "
        "ref_module, ref_kode, status, periode, posted_at, branch_id"
        ") VALUES (?, 1, ?, ?, ?, 'DB', 0, '', '', 'STAGING', ?, '', ?)",
        (index_id, tanggal, f"Mutasi {index_id}", nominal_sen, tanggal[:7], branch_id),
    )


def _insert_po(
    c,
    po_kode: str,
    vendor_kode: str,
    *,
    status: str = "OUTSTANDING",
    branch_id: int = 10000,
    qty: float = 2.0,
    harga_sen: int = 10_000_000,
    item_kode: str = "ITM-FIS-01",
) -> None:
    total_sen = int(Decimal(harga_sen) * Decimal(str(qty)))
    c.execute(
        "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, total, status, branch_id) "
        "VALUES (?, '2026-10-01', ?, ?, ?, ?)",
        (po_kode, vendor_kode, total_sen, status, branch_id),
    )
    c.execute(
        "INSERT INTO purchase_order_lines(header_kode, id, keterangan, harga, inv_item_kode, qty, satuan) "
        "VALUES (?, 1, 'Baris PO Sintetik', ?, ?, ?, 'pcs')",
        (po_kode, harga_sen, item_kode, qty),
    )


@pytest.fixture
def client_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3c_isolated.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()
    _init_empty_ddl_db(str(db_file))
    invalidate_schema_cache()
    with db() as c:
        _insert_synthetic_master(c, inv_enabled="1", status_pkp="0")
    client = _build_test_client()
    yield client
    invalidate_schema_cache()


# ── SKENARIO 1: P2P-02A-02 / PO vendor mismatch di create_invoice ──────────────

def test_create_invoice_po_vendor_mismatch_rejected(client_env):
    with db() as c:
        _insert_po(c, "PO-SYN-A01", "VND-SYN-A", status="OUTSTANDING", branch_id=10000, qty=2.0, harga_sen=10_000_000)

    bad_payload = {
        "no_invoice": "INV-SYN-BAD-01",
        "tanggal": "2026-10-10",
        "vendor_kode": "VND-SYN-B",
        "location_kode": "LOC-SYN-1",
        "po_kode": "PO-SYN-A01",
        "lines": [
            {
                "inv_item_kode": "ITM-FIS-01",
                "qty": 2,
                "nominal": "200000.00",
                "keterangan": "Beda vendor",
            }
        ],
    }
    resp_bad = client_env.post("/api/purchase/invoices", json=bad_payload)
    assert resp_bad.status_code == 422, resp_bad.text

    with db() as c:
        cnt = c.execute("SELECT COUNT(*) AS n FROM purchase_invoices WHERE kode='INV-SYN-BAD-01'").fetchone()["n"]
        assert cnt == 0

    good_payload = {
        **bad_payload,
        "no_invoice": "INV-SYN-OK-01",
        "vendor_kode": "VND-SYN-A",
        "lines": [
            {
                "inv_item_kode": "ITM-FIS-01",
                "qty": 1,
                "nominal": "100000.00",
                "keterangan": "Sesuai vendor parsial",
            }
        ],
    }
    resp_ok = client_env.post("/api/purchase/invoices", json=good_payload)
    assert resp_ok.status_code == 200, resp_ok.text

    with db() as c:
        po = c.execute("SELECT status FROM purchase_orders WHERE kode='PO-SYN-A01'").fetchone()
        assert po["status"] == "PARTIAL"


# ── SKENARIO 2: P2P-02A-02 & P2P-02B-03 / PO validation & sync di instant-cash ─

def test_instant_cash_po_link_validation_and_sync(client_env):
    with db() as c:
        _insert_po(c, "PO-SYN-VND-A", "VND-SYN-A", status="OUTSTANDING", branch_id=10000, qty=2.0, harga_sen=10_000_000)
        _insert_po(c, "PO-SYN-OTHER-BR", "VND-SYN-A", status="OUTSTANDING", branch_id=20000, qty=1.0, harga_sen=10_000_000)
        _insert_po(c, "PO-SYN-VOID", "VND-SYN-A", status="VOID", branch_id=10000, qty=1.0, harga_sen=10_000_000)
        _insert_po(c, "PO-SYN-CLOSED", "VND-SYN-A", status="CLOSED", branch_id=10000, qty=1.0, harga_sen=10_000_000)
        _insert_bank_stmt(c, "BS-IC-EMPTY-PO", 5_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-BAD-PO", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-GOOD-PO", 20_000_000, "2026-10-10")

    # 1. po_kode="" dinormalisasi menjadi None (tidak crash FK)
    resp_empty_po = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-SYN-EMPTY-PO",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "po_kode": "",
            "ref_bank_index": "BS-IC-EMPTY-PO",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "50000.00"}],
        },
    )
    assert resp_empty_po.status_code == 200, resp_empty_po.text
    with db() as c:
        inv_row = c.execute("SELECT po_kode FROM purchase_invoices WHERE kode='IC-SYN-EMPTY-PO'").fetchone()
        assert inv_row["po_kode"] is None

    # 2. PO vendor lain / cabang lain / VOID / CLOSED -> ditolak HTTP 422 (0 efek samping)
    invalid_cases = [
        ("VND-SYN-B", "PO-SYN-VND-A"),
        ("VND-SYN-A", "PO-SYN-OTHER-BR"),
        ("VND-SYN-A", "PO-SYN-VOID"),
        ("VND-SYN-A", "PO-SYN-CLOSED"),
    ]
    for idx, (vnd, po_k) in enumerate(invalid_cases, start=1):
        resp_bad = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": f"IC-SYN-BAD-{idx}",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": vnd,
                "location_kode": "LOC-SYN-1",
                "po_kode": po_k,
                "ref_bank_index": "BS-IC-BAD-PO",
                "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert resp_bad.status_code == 422, f"Expected 422 for {po_k}/{vnd}, got {resp_bad.status_code}: {resp_bad.text}"

    with db() as c:
        assert c.execute("SELECT COUNT(*) AS n FROM purchase_invoices WHERE kode LIKE 'IC-SYN-BAD-%'").fetchone()["n"] == 0
        bs_bad = c.execute("SELECT status, ref_kode FROM bank_statements WHERE index_id='BS-IC-BAD-PO'").fetchone()
        assert bs_bad["status"] == "STAGING"
        assert bs_bad["ref_kode"] == ""

    # 3. PO valid milik vendor & cabang sama -> lolos & sync_po_status -> CLOSED
    resp_good = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-SYN-GOOD-PO",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "po_kode": "PO-SYN-VND-A",
            "ref_bank_index": "BS-IC-GOOD-PO",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 2, "nominal": "200000.00"}],
        },
    )
    assert resp_good.status_code == 200, resp_good.text
    with db() as c:
        po_after = c.execute("SELECT status FROM purchase_orders WHERE kode='PO-SYN-VND-A'").fetchone()
        assert po_after["status"] == "CLOSED"


# ── SKENARIO 3: P2P-02B-05 / source_type & modul jurnal pelunasan instant-cash ─

def test_instant_cash_payment_journal_source_type_and_module(client_env):
    with db() as c:
        _insert_bank_stmt(c, "BS-IC-MOD", 10_000_000, "2026-10-10")

    resp = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-SYN-MOD-01",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "ref_bank_index": "BS-IC-MOD",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
        },
    )
    assert resp.status_code == 200, resp.text
    pay_kode = resp.json()["pay_kode"]

    with db() as c:
        pay_hdr = c.execute("SELECT journal_kode, status FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()
        assert pay_hdr["status"] == "POSTED"
        jnl = c.execute(
            "SELECT modul, source_type, source_kode FROM journal_header WHERE kode=?",
            (pay_hdr["journal_kode"],),
        ).fetchone()
        assert jnl["source_type"] == "payment_out_header"
        assert jnl["source_kode"] == pay_kode
        assert jnl["modul"] == SystemModule.PURCHASE_PAYMENT.value

    resp_void = client_env.delete(f"/api/purchase/payments-out/{pay_kode}")
    assert resp_void.status_code == 200, resp_void.text

    with db() as c:
        bs_after = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-IC-MOD'").fetchone()
        assert bs_after["status"] == "STAGING"
        assert bs_after["ref_module"] == ""
        assert bs_after["ref_kode"] == ""
        inv_after = c.execute("SELECT status FROM purchase_invoices WHERE kode='IC-SYN-MOD-01'").fetchone()
        assert inv_after["status"] == "OUTSTANDING"


# ── SKENARIO 4: P2P-02B-08 / tanggal_bayar < tanggal di instant-cash ───────────

def test_instant_cash_rejects_payment_date_before_invoice_date(client_env):
    with db() as c:
        _insert_bank_stmt(c, "BS-IC-CHRONO", 10_000_000, "2026-10-05")

    resp = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-SYN-CHRONO-01",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-05",
            "vendor_kode": "VND-SYN-A",
            "ref_bank_index": "BS-IC-CHRONO",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
        },
    )
    assert resp.status_code == 400, resp.text

    with db() as c:
        assert c.execute("SELECT COUNT(*) AS n FROM purchase_invoices WHERE kode='IC-SYN-CHRONO-01'").fetchone()["n"] == 0
        assert c.execute("SELECT COUNT(*) AS n FROM payment_out_header").fetchone()["n"] == 0
        assert c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"] == 0
        bs = c.execute("SELECT status, ref_kode FROM bank_statements WHERE index_id='BS-IC-CHRONO'").fetchone()
        assert bs["status"] == "STAGING"
        assert bs["ref_kode"] == ""


# ── SKENARIO 5: P2P-02B-07 / Guard manual override line.coa_kode ──────────────

def test_manual_coa_override_guard_and_inventory_parity(client_env):
    with db() as c:
        _insert_bank_stmt(c, "BS-IC-COA-BAD", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-COA-OK-1", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-COA-OK-2", 10_000_000, "2026-10-10")

    bad_coas = [
        ("AP-SYN-01", "akun_hutang"),
        ("HDR-SYN-00", "non_leaf"),
        ("REV-SYN-01", "normal_balance_K_revenue"),
        ("EQT-SYN-01", "normal_balance_K_equity"),
        ("CTR-SYN-01", "contra_account"),
    ]
    for bad_coa, tag in bad_coas:
        r_inv = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": f"INV-COA-{tag}",
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": bad_coa}],
            },
        )
        assert r_inv.status_code == 400, f"create_invoice accepted {bad_coa} ({tag}): {r_inv.text}"

        r_ic = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": f"IC-COA-{tag}",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "ref_bank_index": "BS-IC-COA-BAD",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": bad_coa}],
            },
        )
        assert r_ic.status_code == 400, f"create_instant_cash accepted {bad_coa} ({tag}): {r_ic.text}"

    # inv_enabled=1 + FISIK non-proyek + manual override ke COA selain STK-SYN-01 -> ditolak 400
    r_div_inv = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-COA-DIV",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "EXP-SYN-02"}],
        },
    )
    assert r_div_inv.status_code == 400, r_div_inv.text

    r_div_ic = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-COA-DIV",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "ref_bank_index": "BS-IC-COA-BAD",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "STK-SYN-02"}],
        },
    )
    assert r_div_ic.status_code == 400, r_div_ic.text

    # Jalur sah 1: Item JASA manual override EXP-SYN-02 di create_invoice & create_instant_cash
    r_ok_inv = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-COA-OK-JASA",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "EXP-SYN-02"}],
        },
    )
    assert r_ok_inv.status_code == 200, r_ok_inv.text

    r_ok_ic = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-COA-OK-JASA",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "ref_bank_index": "BS-IC-COA-OK-1",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "EXP-SYN-02"}],
        },
    )
    assert r_ok_ic.status_code == 200, r_ok_ic.text

    # Jalur sah 2: Item FISIK proyek (cost_center terisi) manual override EXP-SYN-02
    r_ok_pry = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-COA-OK-PRY",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "cost_center": "PRY-SYN-01",
            "ref_bank_index": "BS-IC-COA-OK-2",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "EXP-SYN-02"}],
        },
    )
    assert r_ok_pry.status_code == 200, r_ok_pry.text

    with db() as c:
        for inv_k in ("INV-COA-OK-JASA", "IC-COA-OK-JASA", "IC-COA-OK-PRY"):
            j_row = c.execute(
                "SELECT SUM(jl.debit) AS td, SUM(jl.kredit) AS tk "
                "FROM journal_lines jl JOIN purchase_invoices pi ON pi.journal_kode = jl.header_kode "
                "WHERE pi.kode = ?",
                (inv_k,),
            ).fetchone()
            assert j_row["td"] == j_row["tk"] == 10_000_000


# ── SKENARIO 6: P2P-02B-02 / Cut-off DP Vendor & anti-negative ────────────────

def test_vendor_dp_balance_cutoff_and_anti_negative(client_env):
    # Skenario A: Anti Future-DP
    with db() as c:
        write_journal(
            c,
            JournalPayload(
                tanggal="2026-10-15",
                no_dokumen="DP-FUTURE-01",
                modul=SystemModule.BANK,
                keterangan="Setor DP Vendor 15 Okt",
                source_type="manual_dp",
                source_kode="DP-FUTURE-01",
                lines=[
                    JournalLine(coa_kode="DPV-SYN-01", debit=from_sen(10_000_000), vendor_kode="VND-SYN-A"),
                    JournalLine(coa_kode="BNK-SYN-01", kredit=from_sen(10_000_000)),
                ],
            ),
        )

    r_inv_a = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-DP-A",
            "tanggal": "2026-10-04",
            "vendor_kode": "VND-SYN-A",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
        },
    )
    assert r_inv_a.status_code == 200, r_inv_a.text

    r_pay_a = client_env.post(
        "/api/purchase/payments-out",
        json={
            "tanggal": "2026-10-05",
            "vendor_kode": "VND-SYN-A",
            "payment_method_kode": "POTONG_DP",
            "nominal_total": "100000.00",
            "lines": [{"invoice_kode": "INV-DP-A", "nominal_alokasi": "100000.00"}],
        },
    )
    assert r_pay_a.status_code == 400, r_pay_a.text

    # Skenario B & C: Gunakan Vendor B yang bersih dari DP Skenario A
    with db() as c:
        write_journal(
            c,
            JournalPayload(
                tanggal="2026-10-01",
                no_dokumen="DP-BASE-01",
                modul=SystemModule.BANK,
                keterangan="Setor DP Vendor B 01 Okt",
                source_type="manual_dp",
                source_kode="DP-BASE-01",
                lines=[
                    JournalLine(coa_kode="DPV-SYN-01", debit=from_sen(10_000_000), vendor_kode="VND-SYN-B"),
                    JournalLine(coa_kode="BNK-SYN-01", kredit=from_sen(10_000_000)),
                ],
            ),
        )

    # Cek GET vendor-dp-balance tanpa & dengan as_of_date
    r_bal_no_date = client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B")
    assert r_bal_no_date.status_code == 200, r_bal_no_date.text
    assert r_bal_no_date.json()["saldo_sen"] == 10_000_000

    r_bal_before = client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B&as_of_date=2026-09-30")
    assert r_bal_before.status_code == 200, r_bal_before.text
    assert r_bal_before.json()["saldo_sen"] == 0

    r_bal_after = client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B&as_of_date=2026-10-10")
    assert r_bal_after.status_code == 200, r_bal_after.text
    assert r_bal_after.json()["saldo_sen"] == 10_000_000

    # Buat 2 faktur untuk Vendor B: satu untuk POTONG_DP sah (50.000), satu untuk POTONG_DP #1 (50.000) & percobaan backdate
    for inv_k, tgl, nom in [("INV-DP-B1", "2026-10-08", "50000.00"), ("INV-DP-B2", "2026-10-18", "50000.00"), ("INV-DP-B3", "2026-10-09", "50000.00")]:
        res = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": inv_k,
                "tanggal": tgl,
                "vendor_kode": "VND-SYN-B",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": nom}],
            },
        )
        assert res.status_code == 200, res.text

    # Skenario C (Sah): potong 50.000 pada 2026-10-10 -> sisa total = 50.000
    r_pay_c = client_env.post(
        "/api/purchase/payments-out",
        json={
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-B",
            "payment_method_kode": "POTONG_DP",
            "nominal_total": "50000.00",
            "lines": [{"invoice_kode": "INV-DP-B1", "nominal_alokasi": "50000.00"}],
        },
    )
    assert r_pay_c.status_code == 200, r_pay_c.text

    # POTONG_DP #1 tanggal 2026-10-20 memakai sisa 50.000 -> total saldo menjadi 0
    r_pay_b1 = client_env.post(
        "/api/purchase/payments-out",
        json={
            "tanggal": "2026-10-20",
            "vendor_kode": "VND-SYN-B",
            "payment_method_kode": "POTONG_DP",
            "nominal_total": "50000.00",
            "lines": [{"invoice_kode": "INV-DP-B2", "nominal_alokasi": "50000.00"}],
        },
    )
    assert r_pay_b1.status_code == 200, r_pay_b1.text
    assert client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B").json()["saldo_sen"] == 0
    assert client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B&as_of_date=2026-10-10").json()["saldo_sen"] == 5_000_000

    # Skenario B (Anti Negative-Total): backdate tanggal 2026-10-10 sebesar 50.000 harus ditolak HTTP 400
    r_pay_b2 = client_env.post(
        "/api/purchase/payments-out",
        json={
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-B",
            "payment_method_kode": "POTONG_DP",
            "nominal_total": "50000.00",
            "lines": [{"invoice_kode": "INV-DP-B3", "nominal_alokasi": "50000.00"}],
        },
    )
    assert r_pay_b2.status_code == 400, r_pay_b2.text


# ── SKENARIO 7: P2P-02B-10 / Fail-closed guard valas & kurs ───────────────────

def test_foreign_currency_fail_closed_guard(client_env):
    with db() as c:
        _insert_bank_stmt(c, "BS-IC-FX-BAD", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-FX-OK-1", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-FX-OK-2", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-FX-OK-3", 10_000_000, "2026-10-10")

    # Faktur baseline IDR untuk uji payment_out
    r_base_inv = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-FX-BASE",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "500000.00"}],
        },
    )
    assert r_base_inv.status_code == 200, r_base_inv.text

    invalid_fx = [
        ("USD", "15750"),
        ("USD", "1.00"),
        ("IDR", "1.50"),
        ("IDR", "0"),
        ("IDR", "-1"),
        ("IDR", "INVALID"),
    ]
    for idx, (ccy, kurs) in enumerate(invalid_fx, start=1):
        r_inv = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": f"INV-FX-BAD-{idx}",
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_inv.status_code == 400, f"create_invoice accepted ({ccy}, {kurs}): {r_inv.text}"

        r_ic = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": f"IC-FX-BAD-{idx}",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "ref_bank_index": "BS-IC-FX-BAD",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_ic.status_code == 400, f"create_instant_cash accepted ({ccy}, {kurs}): {r_ic.text}"

        r_pay = client_env.post(
            "/api/purchase/payments-out",
            json={
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "nominal_total": "100000.00",
                "lines": [{"invoice_kode": "INV-FX-BASE", "nominal_alokasi": "100000.00"}],
            },
        )
        assert r_pay.status_code == 400, f"create_payment_out accepted ({ccy}, {kurs}): {r_pay.text}"

    valid_kurs = [("1", "BS-IC-FX-OK-1"), ("1.00", "BS-IC-FX-OK-2"), ("1.0000", "BS-IC-FX-OK-3")]
    for idx, (kurs_ok, bs_id) in enumerate(valid_kurs, start=1):
        r_inv_ok = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": f"INV-FX-OK-{idx}",
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_inv_ok.status_code == 200, r_inv_ok.text

        r_ic_ok = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": f"IC-FX-OK-{idx}",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "ref_bank_index": bs_id,
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_ic_ok.status_code == 200, r_ic_ok.text

        r_pay_ok = client_env.post(
            "/api/purchase/payments-out",
            json={
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "nominal_total": "100000.00",
                "lines": [{"invoice_kode": "INV-FX-BASE", "nominal_alokasi": "100000.00"}],
            },
        )
        assert r_pay_ok.status_code == 200, r_pay_ok.text


# ── SKENARIO 8: P2P-02B-15 / Anti-regresi PPN Non-PKP & PB1 parity ────────────

def test_anti_regression_ppn_non_pkp_pb1_inventory_parity(client_env):
    # DPP = Rp 1.000.000 (100_000_000 sen), PPN 11% = 11_000_000 sen, PB1 10% = 10_000_000 sen
    # Non-PKP + inv_enabled=1 -> nilai Persediaan GL & inv_valuation_balances harus sama-sama 121_000_000 sen
    r_inv = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-SYN-PARITY-01",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "lines": [
                {
                    "inv_item_kode": "ITM-FIS-01",
                    "qty": 10,
                    "nominal": "1000000.00",
                    "taxes": ["TAX-PPN-SYN", "TAX-PB1-SYN"],
                }
            ],
        },
    )
    assert r_inv.status_code == 200, r_inv.text

    with db() as c:
        inv = c.execute("SELECT journal_kode, total FROM purchase_invoices WHERE kode='INV-SYN-PARITY-01'").fetchone()
        assert inv["total"] == 121_000_000

        val = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
            "WHERE inv_item_kode='ITM-FIS-01' AND branch_id=10000"
        ).fetchone()
        assert val is not None
        assert float(val["qty_on_hand"]) == 10.0

        gl_stk = c.execute(
            "SELECT COALESCE(SUM(debit),0) - COALESCE(SUM(kredit),0) AS net_debit "
            "FROM journal_lines WHERE header_kode=? AND coa_kode='STK-SYN-01'",
            (inv["journal_kode"],),
        ).fetchone()["net_debit"]
        assert gl_stk == val["inventory_value_sen"] == 121_000_000

        jnl_bal = c.execute(
            "SELECT SUM(debit) AS td, SUM(kredit) AS tk FROM journal_lines WHERE header_kode=?",
            (inv["journal_kode"],),
        ).fetchone()
        assert jnl_bal["td"] == jnl_bal["tk"] == 121_000_000
```

---

## 3. LOG MENTAH UTUH PYTEST

### 3.1 Foto Sebelum (`py -m pytest tests/test_wave3c_purchase_integrity.py -v`)

```text
Command exited with code 1.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 8 items

tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected FAILED [ 12%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_po_link_validation_and_sync FAILED [ 25%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_payment_journal_source_type_and_module FAILED [ 37%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_rejects_payment_date_before_invoice_date FAILED [ 50%]
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity FAILED [ 62%]
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative FAILED [ 75%]
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard FAILED [ 87%]
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity PASSED [100%]

================================== FAILURES ===================================
_______________ test_create_invoice_po_vendor_mismatch_rejected _______________

client_env = <starlette.testclient.TestClient object at 0x000002021AFD74D0>

    def test_create_invoice_po_vendor_mismatch_rejected(client_env):
        with db() as c:
            _insert_po(c, "PO-SYN-A01", "VND-SYN-A", status="OUTSTANDING", branch_id=10000, qty=2.0, harga_sen=10_000_000)
    
        bad_payload = {
            "no_invoice": "INV-SYN-BAD-01",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-B",
            "location_kode": "LOC-SYN-1",
            "po_kode": "PO-SYN-A01",
            "lines": [
                {
                    "inv_item_kode": "ITM-FIS-01",
                    "qty": 2,
                    "nominal": "200000.00",
                    "keterangan": "Beda vendor",
                }
            ],
        }
        resp_bad = client_env.post("/api/purchase/invoices", json=bad_payload)
>       assert resp_bad.status_code == 422, resp_bad.text
E       AssertionError: {"ok":true,"kode":"INV-SYN-BAD-01","total":200000}
E       assert 200 == 422
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3c_purchase_integrity.py:253: AssertionError
________________ test_instant_cash_po_link_validation_and_sync ________________

client_env = <starlette.testclient.TestClient object at 0x000002021AE0F610>

    def test_instant_cash_po_link_validation_and_sync(client_env):
        with db() as c:
            _insert_po(c, "PO-SYN-VND-A", "VND-SYN-A", status="OUTSTANDING", branch_id=10000, qty=2.0, harga_sen=10_000_000)
            _insert_po(c, "PO-SYN-OTHER-BR", "VND-SYN-A", status="OUTSTANDING", branch_id=20000, qty=1.0, harga_sen=10_000_000)
            _insert_po(c, "PO-SYN-VOID", "VND-SYN-A", status="VOID", branch_id=10000, qty=1.0, harga_sen=10_000_000)
            _insert_po(c, "PO-SYN-CLOSED", "VND-SYN-A", status="CLOSED", branch_id=10000, qty=1.0, harga_sen=10_000_000)
            _insert_bank_stmt(c, "BS-IC-EMPTY-PO", 5_000_000, "2026-10-10")
            _insert_bank_stmt(c, "BS-IC-BAD-PO", 10_000_000, "2026-10-10")
            _insert_bank_stmt(c, "BS-IC-GOOD-PO", 20_000_000, "2026-10-10")
    
        # 1. po_kode="" dinormalisasi menjadi None (tidak crash FK)
>       resp_empty_po = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": "IC-SYN-EMPTY-PO",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "location_kode": "LOC-SYN-1",
                "po_kode": "",
                "ref_bank_index": "BS-IC-EMPTY-PO",
                "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "50000.00"}],
            },
        )

tests\test_wave3c_purchase_integrity.py:293: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:597: in post
    return super().post(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:1144: in post
    return self.request(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:488: in request
    return super().request(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:825: in request
    return self.send(request, auth=auth, follow_redirects=follow_redirects)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:914: in send
    response = self._send_handling_auth(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:942: in _send_handling_auth
    response = self._send_handling_redirects(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:979: in _send_handling_redirects
    response = self._send_single_request(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\httpx\_client.py:1014: in _send_single_request
    response = transport.handle_request(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:381: in handle_request
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\testclient.py:378: in handle_request
    portal.call(self.app, scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\from_thread.py:334: in call
    return cast(T_Retval, self.start_task_soon(func, *args).result())
..\..\AppData\Local\Programs\Python\Python314\Lib\concurrent\futures\_base.py:454: in result
    return self.__get_result()
..\..\AppData\Local\Programs\Python\Python314\Lib\concurrent\futures\_base.py:396: in __get_result
    raise self._exception
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\from_thread.py:259: in _call_func
    retval = await retval_or_awaitable
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\applications.py:1054: in __call__
    await super().__call__(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\applications.py:113: in __call__
    await self.middleware_stack(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\errors.py:187: in __call__
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\errors.py:165: in __call__
    await self.app(scope, receive, _send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\middleware\exceptions.py:62: in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:62: in wrapped_app
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:51: in wrapped_app
    await app(scope, receive, sender)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:715: in __call__
    await self.middleware_stack(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:735: in app
    await route.handle(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:288: in handle
    await self.app(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:76: in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:62: in wrapped_app
    raise exc
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_exception_handler.py:51: in wrapped_app
    await app(scope, receive, sender)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\routing.py:73: in app
    response = await f(request)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:301: in app
    raw_response = await run_endpoint_function(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:214: in run_endpoint_function
    return await run_in_threadpool(dependant.call, **values)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\concurrency.py:39: in run_in_threadpool
    return await anyio.to_thread.run_sync(func, *args)
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\to_thread.py:63: in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\_backends\_asyncio.py:2502: in run_sync_in_worker_thread
    return await future
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\anyio\_backends\_asyncio.py:986: in run
    result = context.run(func, *args)
routes\purchase_api.py:2529: in create_instant_cash
    return ensure_idempotency(c, idempotency_key, _do_action)
core\idempotency.py:26: in ensure_idempotency
    return execute_fn()
routes\purchase_api.py:2139: in _do_action
    c.execute(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

self = <core.db_adapter._SQLiteAdapter object at 0x000002021AFBE9C0>
sql = 'INSERT INTO purchase_invoices(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, mata_uang_kode, kurs, total_bef...sik_status, nota_fisik_catatan, po_kode, branch_id) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'
params = ('IC-SYN-EMPTY-PO', '2026-10-10', '2026-10-10', 'VND-SYN-A', None, 'IDR', ...)

    def execute(self, sql: str, params: tuple = ()):
>       self._cur = self._conn.execute(sql, params)
E       sqlite3.IntegrityError: FOREIGN KEY constraint failed

core\db_adapter.py:214: IntegrityError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py", line 2529, in create_instant_cash
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py", line 2139, in _do_action
    c.execute(
    ~~~~~~~~~^
        "INSERT INTO purchase_invoices"
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        "(kode, tanggal, tanggal_jatuh, vendor_kode, cost_center, "
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        "mata_uang_kode, kurs, "
        ^^^^^^^^^^^^^^^^^^^^^^^^
        "total_before_tax, total_tax, total, status, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        "location_kode, nota_fisik_status, nota_fisik_catatan, po_kode, branch_id) "
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        (
        ^
            inv_kode,
            ^^^^^^^^^
            b.tanggal,
            ^^^^^^^^^^
            tanggal_jatuh,
            ^^^^^^^^^^^^^^
            b.vendor_kode,
            ^^^^^^^^^^^^^^
            b.cost_center,
            ^^^^^^^^^^^^^^
            b.mata_uang_kode or 'IDR',
            ^^^^^^^^^^^^^^^^^^^^^^^^^^
            str(b.kurs or '1.00'),
            ^^^^^^^^^^^^^^^^^^^^^^
            total_before_tax,
            ^^^^^^^^^^^^^^^^^
            total_tax,
            ^^^^^^^^^^
            total,
            ^^^^^^
            TransactionStatus.LUNAS.value,
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
            b.keterangan,
            ^^^^^^^^^^^^^
            b.no_surat_jalan or '',
            ^^^^^^^^^^^^^^^^^^^^^^^
            b.no_ref_eksternal or '',
            ^^^^^^^^^^^^^^^^^^^^^^^^^
            b.no_faktur_pajak or '',
            ^^^^^^^^^^^^^^^^^^^^^^^^
            effective_location_kode,
            ^^^^^^^^^^^^^^^^^^^^^^^^
            b.nota_fisik_status,
            ^^^^^^^^^^^^^^^^^^^^
            b.nota_fisik_catatan,
            ^^^^^^^^^^^^^^^^^^^^^
            b.po_kode,
            ^^^^^^^^^^
            get_current_branch_id(c),
            ^^^^^^^^^^^^^^^^^^^^^^^^^
        )
        ^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 214, in execute
    self._cur = self._conn.execute(sql, params)
                ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^
sqlite3.IntegrityError: FOREIGN KEY constraint failed
__________ test_instant_cash_payment_journal_source_type_and_module ___________

client_env = <starlette.testclient.TestClient object at 0x000002021AE0EE90>

    def test_instant_cash_payment_journal_source_type_and_module(client_env):
        with db() as c:
            _insert_bank_stmt(c, "BS-IC-MOD", 10_000_000, "2026-10-10")
    
        resp = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": "IC-SYN-MOD-01",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "ref_bank_index": "BS-IC-MOD",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert resp.status_code == 200, resp.text
        pay_kode = resp.json()["pay_kode"]
    
        with db() as c:
            pay_hdr = c.execute("SELECT journal_kode, status FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()
            assert pay_hdr["status"] == "POSTED"
            jnl = c.execute(
                "SELECT modul, source_type, source_kode FROM journal_header WHERE kode=?",
                (pay_hdr["journal_kode"],),
            ).fetchone()
>           assert jnl["source_type"] == "payment_out_header"
E           AssertionError: assert 'payments' == 'payment_out_header'
E             
E             - payment_out_header
E             + payments

tests\test_wave3c_purchase_integrity.py:387: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA 'AP-SYN-01' (Liabilitas Sintetik) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA 'BNK-SYN-01' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave3c_purchase_integrity.py", line 387, in test_instant_cash_payment_journal_source_type_and_module
    assert jnl["source_type"] == "payment_out_header"
AssertionError: assert 'payments' == 'payment_out_header'
  
  - payment_out_header
  + payments
_________ test_instant_cash_rejects_payment_date_before_invoice_date __________

client_env = <starlette.testclient.TestClient object at 0x000002021B15DE00>

    def test_instant_cash_rejects_payment_date_before_invoice_date(client_env):
        with db() as c:
            _insert_bank_stmt(c, "BS-IC-CHRONO", 10_000_000, "2026-10-05")
    
        resp = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": "IC-SYN-CHRONO-01",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-05",
                "vendor_kode": "VND-SYN-A",
                "ref_bank_index": "BS-IC-CHRONO",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
>       assert resp.status_code == 400, resp.text
E       AssertionError: {"ok":true,"inv_kode":"IC-SYN-CHRONO-01","pay_kode":"PAYS-2610-001"}
E       assert 200 == 400
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3c_purchase_integrity.py:420: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA 'AP-SYN-01' (Liabilitas Sintetik) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA 'BNK-SYN-01' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
_____________ test_manual_coa_override_guard_and_inventory_parity _____________

client_env = <starlette.testclient.TestClient object at 0x000002021B15F820>

    def test_manual_coa_override_guard_and_inventory_parity(client_env):
        with db() as c:
            _insert_bank_stmt(c, "BS-IC-COA-BAD", 10_000_000, "2026-10-10")
            _insert_bank_stmt(c, "BS-IC-COA-OK-1", 10_000_000, "2026-10-10")
            _insert_bank_stmt(c, "BS-IC-COA-OK-2", 10_000_000, "2026-10-10")
    
        bad_coas = [
            ("AP-SYN-01", "akun_hutang"),
            ("HDR-SYN-00", "non_leaf"),
            ("REV-SYN-01", "normal_balance_K_revenue"),
            ("EQT-SYN-01", "normal_balance_K_equity"),
            ("CTR-SYN-01", "contra_account"),
        ]
        for bad_coa, tag in bad_coas:
            r_inv = client_env.post(
                "/api/purchase/invoices",
                json={
                    "no_invoice": f"INV-COA-{tag}",
                    "tanggal": "2026-10-10",
                    "vendor_kode": "VND-SYN-A",
                    "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": bad_coa}],
                },
            )
>           assert r_inv.status_code == 400, f"create_invoice accepted {bad_coa} ({tag}): {r_inv.text}"
E           AssertionError: create_invoice accepted AP-SYN-01 (akun_hutang): {"ok":true,"kode":"INV-COA-akun_hutang","total":100000}
E           assert 200 == 400
E            +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3c_purchase_integrity.py:456: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:387 COA 'AP-SYN-01' (Liabilitas Sintetik) normal balance KREDIT, tapi diisi DEBIT.
_______________ test_vendor_dp_balance_cutoff_and_anti_negative _______________

client_env = <starlette.testclient.TestClient object at 0x000002021AFBBD10>

    def test_vendor_dp_balance_cutoff_and_anti_negative(client_env):
        # Skenario A: Anti Future-DP
        with db() as c:
            write_journal(
                c,
                JournalPayload(
                    tanggal="2026-10-15",
                    no_dokumen="DP-FUTURE-01",
                    modul=SystemModule.BANK,
                    keterangan="Setor DP Vendor 15 Okt",
                    source_type="manual_dp",
                    source_kode="DP-FUTURE-01",
                    lines=[
                        JournalLine(coa_kode="DPV-SYN-01", debit=from_sen(10_000_000), vendor_kode="VND-SYN-A"),
                        JournalLine(coa_kode="BNK-SYN-01", kredit=from_sen(10_000_000)),
                    ],
                ),
            )
    
        r_inv_a = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": "INV-DP-A",
                "tanggal": "2026-10-04",
                "vendor_kode": "VND-SYN-A",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_inv_a.status_code == 200, r_inv_a.text
    
        r_pay_a = client_env.post(
            "/api/purchase/payments-out",
            json={
                "tanggal": "2026-10-05",
                "vendor_kode": "VND-SYN-A",
                "payment_method_kode": "POTONG_DP",
                "nominal_total": "100000.00",
                "lines": [{"invoice_kode": "INV-DP-A", "nominal_alokasi": "100000.00"}],
            },
        )
>       assert r_pay_a.status_code == 400, r_pay_a.text
E       AssertionError: {"ok":true,"kode":"PAYS-2610-001","journal_kode":"PAYS-2610-001"}
E       assert 200 == 400
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3c_purchase_integrity.py:592: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'BNK-SYN-01' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'DPV-SYN-01' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA 'AP-SYN-01' (Liabilitas Sintetik) normal balance KREDIT, tapi diisi DEBIT.
___________________ test_foreign_currency_fail_closed_guard ___________________

client_env = <starlette.testclient.TestClient object at 0x000002021AFBD6A0>

    def test_foreign_currency_fail_closed_guard(client_env):
        with db() as c:
            _insert_bank_stmt(c, "BS-IC-FX-BAD", 10_000_000, "2026-10-10")
            _insert_bank_stmt(c, "BS-IC-FX-OK-1", 10_000_000, "2026-10-10")
            _insert_bank_stmt(c, "BS-IC-FX-OK-2", 10_000_000, "2026-10-10")
            _insert_bank_stmt(c, "BS-IC-FX-OK-3", 10_000_000, "2026-10-10")
    
        # Faktur baseline IDR untuk uji payment_out
        r_base_inv = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": "INV-FX-BASE",
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "500000.00"}],
            },
        )
        assert r_base_inv.status_code == 200, r_base_inv.text
    
        invalid_fx = [
            ("USD", "15750"),
            ("USD", "1.00"),
            ("IDR", "1.50"),
            ("IDR", "0"),
            ("IDR", "-1"),
            ("IDR", "INVALID"),
        ]
        for idx, (ccy, kurs) in enumerate(invalid_fx, start=1):
            r_inv = client_env.post(
                "/api/purchase/invoices",
                json={
                    "no_invoice": f"INV-FX-BAD-{idx}",
                    "tanggal": "2026-10-10",
                    "vendor_kode": "VND-SYN-A",
                    "mata_uang_kode": ccy,
                    "kurs": kurs,
                    "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
                },
            )
>           assert r_inv.status_code == 400, f"create_invoice accepted ({ccy}, {kurs}): {r_inv.text}"
E           AssertionError: create_invoice accepted (USD, 15750): {"ok":true,"kode":"INV-FX-BAD-1","total":100000}
E           assert 200 == 400
E            +  where 200 = <Response [200 OK]>.status_code

tests\test_wave3c_purchase_integrity.py:721: AssertionError
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
tests/test_wave3c_purchase_integrity.py: 96 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
tests/test_wave3c_purchase_integrity.py: 144 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected
FAILED tests/test_wave3c_purchase_integrity.py::test_instant_cash_po_link_validation_and_sync
FAILED tests/test_wave3c_purchase_integrity.py::test_instant_cash_payment_journal_source_type_and_module
FAILED tests/test_wave3c_purchase_integrity.py::test_instant_cash_rejects_payment_date_before_invoice_date
FAILED tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity
FAILED tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative
FAILED tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard
================= 7 failed, 1 passed, 1317 warnings in 10.70s =================
```

### 3.2 Foto Sesudah (`py -m pytest tests/test_wave3c_purchase_integrity.py -v`)

```text
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 8 items

tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected PASSED [ 12%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_po_link_validation_and_sync PASSED [ 25%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_payment_journal_source_type_and_module PASSED [ 37%]
tests/test_wave3c_purchase_integrity.py::test_instant_cash_rejects_payment_date_before_invoice_date PASSED [ 50%]
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity PASSED [ 62%]
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative PASSED [ 75%]
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard PASSED [ 87%]
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
tests/test_wave3c_purchase_integrity.py: 96 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
tests/test_wave3c_purchase_integrity.py: 182 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 8 passed, 1355 warnings in 10.82s ======================
```
