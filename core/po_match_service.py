# =======================================================================
# [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
# This file is physically locked. Editing will cause Permission Denied.
# =======================================================================
# [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09 & P2P-02A-13]
# core/po_match_service.py — PO ↔ Invoice Soft-Link + RAB Variance Report
# [RC29-v6 / DBV-82]
# ══════════════════════════════════════════════════════════════════════════════
# FILOSOFI KONTROL (keputusan pemilik, 2026-09-02):
#   Tiga tingkat kekerasan:
#   1. KERAS   — integritas struktural (PO harus ada/aktif/branch cocok).
#                Pelanggaran = ValueError → route menerjemahkan jadi HTTP 422.
#   2. KERAS   — penempatan barang (aturan atomicity penerimaan):
#                baris FISIK/RAKITAN ber-qty wajib location_kode;
#                baris terikat komponen RAB wajib cost_center (intent proyek).
#   3. LUNAK   — deviasi ekonomi (qty, harga, merk, nilai antara RAB→PO→Invoice)
#                TIDAK PERNAH ditolak. Semua deviasi diekspos lewat laporan
#                varian. Keputusan menindak = manusia membaca laporan.
#   (BOM ketat per-kategori khas industri pabrik/perakitan dapat ditambahkan
#    di sini sebagai mode ketat — tanpa mengubah kontrak fungsi.)
#
# ATURAN DOMAIN:
#   - PO tetap OPSIONAL. Invoice tanpa po_kode = jalur langsung yang sah.
#     Kalau po_kode diisi, rujukan divalidasi sungguhan (2-way match ringan).
#   - Status PO: DRAFT → OPEN → PARTIAL → CLOSED. sync_po_status idempoten,
#     dipanggil saat invoice dibuat DAN saat invoice di-void (PO terbuka lagi).
#   - Semua fungsi murni: menerima cursor, tanpa import HTTP concerns.
#   - Barang stock-managed: jenis FISIK & RAKITAN. JASA tidak menyentuh gudang.
# ══════════════════════════════════════════════════════════════════════════════

import logging
from decimal import Decimal
from typing import List, Optional, Any
from core.money import multiply_money
from core.settings import is_pkp_effective_for_date
from core.tax_policy import classify_commercial_tax_nature

_log = logging.getLogger(__name__)

# Status PO yang masih boleh menerima invoice (DRAFT boleh — keputusan pemilik; OUTSTANDING saat PO diposting).
PO_MATCHABLE_STATUSES = ('DRAFT', 'OPEN', 'PARTIAL', 'OUTSTANDING')
JENIS_STOCK_MANAGED = ('FISIK', 'RAKITAN')


def _get(obj: Any, key: str, default=None):
    """Ambil atribut dari pydantic model ATAU dict (test & handler beda bentuk)."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


# ── 1. KERAS: Integritas struktural rujukan PO ───────────────────────────────

def validate_po_link(
    c,
    po_kode: Optional[str],
    branch_id: int,
    vendor_kode: Optional[str] = None,
) -> dict:
    """
    Validasi rujukan po_kode pada invoice. KERAS: ValueError bila PO tidak
    ada / nonaktif / beda branch / beda vendor. Status DRAFT diizinkan (log informatif).
    Return: dict PO (untuk dipakai handler bila perlu).
    """
    if not po_kode:
        return None  # jalur langsung tanpa PO = sah

    row = c.execute(
        "SELECT kode, status, branch_id, total, vendor_kode FROM purchase_orders WHERE kode = ?",
        (po_kode,)
    ).fetchone()
    if row is None:
        raise ValueError(f"PO '{po_kode}' tidak ditemukan. Rujukan PO pada invoice harus dokumen yang benar-benar ada.")
    po = dict(row)
    if int(po.get('branch_id', 0)) != int(branch_id):
        raise ValueError(
            f"PO '{po_kode}' milik branch {po.get('branch_id')}, "
            f"sedangkan invoice dibuat pada branch {branch_id}. Rujukan lintas branch ditolak."
        )
    if vendor_kode is not None:
        if str(vendor_kode).strip() != str(po.get('vendor_kode') or '').strip():
            raise ValueError(
                f"PO '{po_kode}' milik vendor '{po.get('vendor_kode')}', "
                f"tidak cocok dengan vendor '{vendor_kode}'."
            )
    if po.get('status') not in PO_MATCHABLE_STATUSES:
        raise ValueError(
            f"PO '{po_kode}' berstatus {po.get('status')} (sudah tertutup). "
            f"Status yang masih bisa dirujuk: {', '.join(PO_MATCHABLE_STATUSES)}."
        )
    if po.get('status') == 'DRAFT':
        # LUNAK: tidak diblokir (keputusan pemilik), hanya jejak audit log.
        _log.info("Invoice merujuk PO %s yang masih DRAFT (diizinkan, informatif).", po_kode)
    return po


# ── 2. KERAS: Penempatan barang (atomicity penerimaan) ───────────────────────

# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-05 K-08: Kepatuhan inv_enabled & Validasi Lokasi]
def validate_placement(c, location_kode: Optional[str], lines: List[Any],
                       header_cost_center: Optional[str] = None,
                       branch_id: Optional[int] = None) -> None:
    """
    Pastikan penempatan barang & komponen RAB valid:
    - Saat inv_enabled = True:
      * Jika location_kode diisi, wajib eksis di inv_locations, is_active=1, dan sesuai branch_id.
      * Baris item stock-managed (FISIK/RAKITAN) wajib qty > 0 dan header location_kode WAJIB.
    - Saat inv_enabled = False:
      * Tidak mewajibkan location_kode maupun qty > 0 (pembelian langsung ke beban/HPP tanpa gudang).
    - Baris terikat komponen RAB (intent proyek) -> cost_center (baris atau header) WAJIB.
    """
    from core.settings import is_inventory_enabled, get_current_branch_id

    inv_enabled = is_inventory_enabled(c)
    lok = (location_kode or '').strip()
    bid = branch_id if branch_id is not None else get_current_branch_id(c)

    if inv_enabled and lok:
        loc_row = c.execute(
            "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
            (lok,),
        ).fetchone()
        if not loc_row:
            raise ValueError(f"Lokasi gudang '{lok}' tidak ditemukan di master inv_locations.")
        loc_d = dict(loc_row)
        if int(loc_d.get('is_active') or 0) != 1:
            raise ValueError(f"Lokasi gudang '{lok}' berstatus tidak aktif.")
        if int(loc_d.get('branch_id') or 0) != int(bid):
            raise ValueError(f"Lokasi gudang '{lok}' bukan milik cabang aktif ({bid}).")

    for ln in lines or []:
        item_kode = _get(ln, 'inv_item_kode')
        if not item_kode:
            continue  # baris non-item (beban umum) — tidak menyentuh gudang
        qty = _get(ln, 'qty')
        try:
            qty_f = float(qty) if qty is not None else 0.0
        except (TypeError, ValueError):
            qty_f = 0.0

        item = c.execute(
            "SELECT jenis, nama FROM inv_items WHERE kode = ?", (item_kode,)
        ).fetchone()
        jenis = dict(item)['jenis'] if item else 'FISIK'

        if inv_enabled and jenis in JENIS_STOCK_MANAGED:
            nama = dict(item)['nama'] if item else item_kode
            if qty_f <= 0:
                raise ValueError(
                    f"Item fisik '{nama}' ({item_kode}) wajib memiliki qty > 0 saat modul inventori aktif."
                )
            if not lok:
                raise ValueError(
                    f"Item fisik '{nama}' ({item_kode}) ber-qty {qty_f:g} wajib memiliki "
                    f"penempatan gudang (location_kode) agar penerimaan barang tercatat "
                    f"atomis — barang tidak boleh melayang tanpa lokasi."
                )

        rab_komp = _get(ln, 'rab_komponen_kode')
        cc = _get(ln, 'cost_center') or header_cost_center
        if rab_komp and not (cc and str(cc).strip()):
            raise ValueError(
                f"Baris terikat komponen RAB '{rab_komp}' wajib menentukan cost_center "
                f"proyek (di baris atau header) — biaya proyek harus tahu tempatnya."
            )


# [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09]
def validate_rab_komponen_link(
    c,
    rab_komponen_kode: Optional[str],
    cost_center: Optional[str],
    branch_id: int,
    *,
    line_idx: Optional[int] = None,
) -> None:
    """Validasi relasional komponen RAB terhadap cost_center, branch_id, dan versi RAB APPROVED aktif."""
    komp = (rab_komponen_kode or "").strip() if rab_komponen_kode is not None else ""
    if not komp:
        return
    prefix = f"Baris {line_idx}: " if line_idx is not None else ""
    cc = (cost_center or "").strip() if cost_center is not None else ""
    if not cc:
        raise ValueError(
            f"{prefix}Baris yang menaut komponen RAB '{komp}' wajib memilih Pusat Biaya / Proyek."
        )
    valid_rab = c.execute(
        """
        SELECT rk.kode
        FROM rab_komponen rk
        JOIN rab_item ri ON ri.kode = rk.item_kode
        JOIN rab_kelompok rkel ON rkel.kode = ri.kelompok_kode
        JOIN rab_fase rf ON rf.kode = rkel.fase_kode
        JOIN rab_version rv ON rv.kode = rf.version_kode
        JOIN rab_project rp ON rp.kode = rv.project_kode
        WHERE rk.kode = :komponen_kode
          AND rp.cost_center = :cost_center
          AND rp.branch_id = :branch_id
          AND UPPER(rv.status) = 'APPROVED'
          AND COALESCE(rv.is_active, 1) = 1
        """,
        {
            "komponen_kode": komp,
            "cost_center": cc,
            "branch_id": int(branch_id),
        },
    ).fetchone()
    if not valid_rab:
        raise ValueError(
            f"{prefix}Komponen RAB '{komp}' tidak ditemukan, belum berstatus APPROVED "
            f"pada versi aktif, atau bukan milik proyek '{cc}' pada cabang aktif."
        )


# ── 3. Konsumsi PO (pendukung matching, status, dan summary) ─────────────────

def get_po_consumption(c, po_kode: str) -> dict:
    """
    Kumulatif yang sudah ditagih dari PO ini (invoice aktif ber-po_kode pada branch PO).
    total_ditagih dihitung dari DPP faktur (purchase_invoices.total_before_tax).
    Return:
    {
      'items': {inv_item_kode: {'qty_po', 'qty_ditagih', 'sisa_qty',
                                'harga_po', 'nilai_po', 'nilai_ditagih'}},
      'total_po': int(sen), 'total_ditagih': int(sen)
    }
    """
    po = c.execute(
        "SELECT total, branch_id FROM purchase_orders WHERE kode = ?", (po_kode,)
    ).fetchone()
    if po is None:
        return {'items': {}, 'total_po': 0, 'total_ditagih': 0}

    po_d = dict(po)
    total_po = int(po_d['total'] or 0)
    po_branch_id = int(po_d['branch_id'] or 0)

    items: dict = {}
    po_qty_dec: dict[str, Decimal] = {}
    inv_qty_dec: dict[str, Decimal] = {}

    for r in c.execute(
        """
        SELECT pol.inv_item_kode AS item,
               pol.qty           AS qty,
               pol.harga         AS harga
        FROM purchase_order_lines pol
        WHERE pol.header_kode = ? AND pol.inv_item_kode IS NOT NULL
        """,
        (po_kode,)
    ).fetchall():
        d = dict(r)
        item_k = d['item']
        qty_raw = d['qty']
        harga_sen = int(d['harga'] or 0)
        line_qty_dec = Decimal(str(qty_raw)) if qty_raw is not None else Decimal("0")
        line_nilai = multiply_money(harga_sen, qty_raw) if qty_raw else 0

        po_qty_dec[item_k] = po_qty_dec.get(item_k, Decimal("0")) + line_qty_dec
        if item_k not in items:
            items[item_k] = {
                'qty_po': 0.0,
                'qty_ditagih': 0.0,
                'sisa_qty': 0.0,
                'harga_po': harga_sen,
                'nilai_po': line_nilai,
                'nilai_ditagih': 0,
            }
        else:
            items[item_k]['harga_po'] = max(items[item_k]['harga_po'], harga_sen)
            items[item_k]['nilai_po'] += line_nilai

    for item_k, q_dec in po_qty_dec.items():
        items[item_k]['qty_po'] = float(q_dec)
        items[item_k]['sisa_qty'] = float(q_dec)

    for r in c.execute(
        """
        SELECT pil.inv_item_kode AS item,
               pil.qty           AS qty,
               pil.nominal       AS nominal
        FROM purchase_invoice_lines pil
        JOIN purchase_invoices pi ON pi.kode = pil.header_kode
        WHERE pi.po_kode = ? AND pi.branch_id = ? AND pi.is_active = 1 AND pi.status != 'VOID'
          AND pil.inv_item_kode IS NOT NULL
        """,
        (po_kode, po_branch_id)
    ).fetchall():
        d = dict(r)
        item_k = d['item']
        qty_raw = d['qty']
        line_qty_dec = Decimal(str(qty_raw)) if qty_raw is not None else Decimal("0")
        inv_qty_dec[item_k] = inv_qty_dec.get(item_k, Decimal("0")) + line_qty_dec

        entry = items.setdefault(item_k, {
            'qty_po': 0.0, 'qty_ditagih': 0.0, 'sisa_qty': 0.0,
            'harga_po': 0, 'nilai_po': 0, 'nilai_ditagih': 0,
        })
        entry['nilai_ditagih'] += int(d['nominal'] or 0)

    for item_k, q_dec in inv_qty_dec.items():
        items[item_k]['qty_ditagih'] = float(q_dec)
        items[item_k]['sisa_qty'] = float(po_qty_dec.get(item_k, Decimal("0")) - q_dec)

    total_ditagih = c.execute(
        """
        SELECT COALESCE(SUM(pi.total_before_tax), 0) AS t
        FROM purchase_invoices pi
        WHERE pi.po_kode = ? AND pi.branch_id = ? AND pi.is_active = 1 AND pi.status != 'VOID'
        """,
        (po_kode, po_branch_id)
    ).fetchone()
    return {
        'items': items,
        'total_po': total_po,
        'total_ditagih': int(dict(total_ditagih)['t']),
    }


# ── 4. LUNAK: Lifecycle status PO (idempoten) ────────────────────────────────

def sync_po_status(c, po_kode: str) -> Optional[str]:
    """
    Hitung konsumsi kumulatif lalu set status PO:
      konsumsi 0           → OUTSTANDING
      0 < konsumsi < penuh → PARTIAL
      terpenuhi            → CLOSED
    Idempoten: hanya UPDATE bila status berubah. Dipanggil saat invoice
    dibuat DAN saat invoice di-void (PO otomatis terbuka kembali).
    Return: status baru (atau None bila PO tidak ada).
    """
    po = c.execute(
        "SELECT status, branch_id FROM purchase_orders WHERE kode = ?", (po_kode,)
    ).fetchone()
    if po is None:
        return None
    current = dict(po)['status']
    if current == 'VOID':
        return 'VOID'

    cons = get_po_consumption(c, po_kode)
    items = cons['items']
    has_non_item_lines = bool(c.execute(
        "SELECT 1 FROM purchase_order_lines WHERE header_kode = ? AND inv_item_kode IS NULL LIMIT 1",
        (po_kode,)
    ).fetchone())

    if not items:
        # Jalur PO Non-Item (Jasa/Beban/Deskripsi tanpa master inv_item_kode)
        if cons['total_po'] > 0 and cons['total_ditagih'] >= cons['total_po']:
            new_status = 'CLOSED'
        elif cons['total_ditagih'] > 0:
            new_status = 'PARTIAL'
        else:
            new_status = 'OUTSTANDING'
    else:
        # Jalur PO Item Fisik / Campuran
        qty_terpenuhi = all(v['sisa_qty'] <= 0 for v in items.values())
        nilai_tercapai = cons['total_po'] > 0 and cons['total_ditagih'] >= cons['total_po']
        is_closed = (qty_terpenuhi and nilai_tercapai) if has_non_item_lines else qty_terpenuhi
        if is_closed:
            new_status = 'CLOSED'
        elif cons['total_ditagih'] > 0 or any(v['qty_ditagih'] > 0 for v in items.values()):
            new_status = 'PARTIAL'
        else:
            new_status = 'OUTSTANDING'

    if new_status != current:
        c.execute(
            "UPDATE purchase_orders SET status = ? WHERE kode = ?",
            (new_status, po_kode)
        )
        _log.info("PO %s status: %s -> %s (sync_po_status)", po_kode, current, new_status)
    return new_status


# ── 5. LUNAK: Varian qty/harga per item pada satu PO ─────────────────────────

def get_po_item_variance(c, po_kode: str) -> List[dict]:
    """
    Drift qty & harga antara PO dan kumpulan invoice yang merujuknya.
    Deviasi TIDAK ditolak — inilah datanya (untuk UI/report/audit).
    """
    cons = get_po_consumption(c, po_kode)
    out = []
    for item, v in sorted(cons['items'].items()):
        out.append({
            'inv_item_kode': item,
            'qty_po': v['qty_po'],
            'qty_ditagih': v['qty_ditagih'],
            'deviasi_qty': round(v['qty_ditagih'] - v['qty_po'], 6),
            'harga_po': v['harga_po'],
            'deviasi_nilai': v['nilai_ditagih'] - v['nilai_po'],
            'flag': 'OVER' if (v['qty_ditagih'] > v['qty_po'] or v['nilai_ditagih'] > v['nilai_po']) else 'SESUAI',
        })
    return out


# ── 6. LUNAK: Laporan realisasi tiga-tingkat RAB → PO → Invoice ──────────────

_RAB_KOMPONEN_APPROVED_CTE = """
    SELECT rk2.kode FROM rab_komponen rk2
    JOIN rab_item ri2 ON ri2.kode = rk2.item_kode
    JOIN rab_kelompok rk_l2 ON rk_l2.kode = ri2.kelompok_kode
    JOIN rab_fase rf2 ON rf2.kode = rk_l2.fase_kode
    JOIN rab_version rv2 ON rv2.kode = rf2.version_kode
    WHERE rv2.project_kode = :project_kode
      AND UPPER(rv2.status) = 'APPROVED'
      AND COALESCE(rv2.is_active, 1) = 1
"""


# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-13 K-16: Guard status/branch_id komitmen PO & realisasi invoice pada get_variance_report]
# [OVERRIDE FROZEN FILE — WAVE 5C: F-03B-09 & P2P-02A-13]
def get_variance_report(c, project_kode: str, *, branch_id: Optional[int] = None) -> dict:
    """
    Per rab_komponen pada versi RAB APPROVED milik proyek:
      pagu                 = rab_komponen.total (rencana)
      komitmen_po          = Σ (harga × qty) purchase_order_lines yang menaut komponen
      komitmen_sisa_po     = Σ sisa komitmen PO terbuka yang belum difakturkan (CLOSED = 0)
      realisasi_invoice    = Σ (nominal - nominal_diskon + pajak diserap PB1/Non-PKP PPN)
      realisasi_petty_cash = Σ petty_cash_lines.nominal (SPJ PERTANGGUNGJAWABAN LUNAS non-void)
      realisasi_total      = realisasi_invoice + realisasi_petty_cash
      eksposur_total       = realisasi_total + komitmen_sisa_po
      deviasi              = realisasi_total − pagu
      flag                 = OVER (realisasi_total > pagu) | RISK (komitmen_po > pagu atau eksposur_total > pagu) | OK
    """
    project = c.execute(
        "SELECT kode, nama_proyek, cost_center, status, branch_id FROM rab_project WHERE kode = :project_kode",
        {"project_kode": project_kode},
    ).fetchone()
    if project is None:
        raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan.")
    project = dict(project)
    project_branch_id = int(project.get("branch_id") or 0)
    if branch_id is not None and project_branch_id != int(branch_id):
        raise ValueError(f"Proyek RAB '{project_kode}' tidak ditemukan pada cabang aktif.")

    rows = c.execute(
        """
        SELECT rk.kode AS komponen_kode, rk.uraian, rk.tipe, rk.total AS pagu,
               rk.inv_item_kode
        FROM rab_komponen rk
        JOIN rab_item  ri ON ri.kode = rk.item_kode
        JOIN rab_kelompok rk_l ON rk_l.kode = ri.kelompok_kode
        JOIN rab_fase  rf ON rf.kode = rk_l.fase_kode
        JOIN rab_version rv ON rv.kode = rf.version_kode
        WHERE rv.project_kode = :project_kode
          AND UPPER(rv.status) = 'APPROVED'
          AND COALESCE(rv.is_active, 1) = 1
        ORDER BY ri.kode, rk.kode
        """,
        {"project_kode": project_kode},
    ).fetchall()

    komitmen: dict[str, int] = {}
    po_kom_by_po: dict[tuple[str, str], int] = {}
    po_status_map: dict[str, str] = {}
    for r in c.execute(
        f"""
        SELECT po.kode                         AS po_kode,
               UPPER(COALESCE(po.status, ''))  AS po_status,
               pol.rab_komponen_kode           AS k,
               pol.harga                       AS harga,
               pol.qty                         AS qty
        FROM purchase_order_lines pol
        JOIN purchase_orders po ON po.kode = pol.header_kode
        WHERE po.branch_id = :branch_id
          AND UPPER(COALESCE(po.status, '')) IN ('OPEN', 'OUTSTANDING', 'PARTIAL', 'CLOSED', 'APPROVED')
          AND pol.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
        """,
        {"branch_id": project_branch_id, "project_kode": project_kode},
    ).fetchall():
        d = dict(r)
        k = d['k']
        po_k = d['po_kode']
        po_status_map[po_k] = d['po_status']
        qty_raw = d['qty']
        line_sen = multiply_money(int(d['harga'] or 0), qty_raw) if qty_raw else 0
        komitmen[k] = komitmen.get(k, 0) + line_sen
        po_kom_by_po[(po_k, k)] = po_kom_by_po.get((po_k, k), 0) + line_sen

    taxes_by_line: dict[tuple[str, int], list[tuple[str, int]]] = {}
    for t_row in c.execute(
        f"""
        SELECT t.invoice_kode,
               t.line_id,
               t.tax_nominal,
               COALESCE(tj.kode, tr.jenis, '') AS jenis
        FROM purchase_invoice_line_taxes t
        JOIN purchase_invoice_lines pil
          ON pil.header_kode = t.invoice_kode AND pil.id = t.line_id
        JOIN purchase_invoices pi ON pi.kode = pil.header_kode
        LEFT JOIN tax_rates tr ON t.tax_rate_kode = tr.kode
        LEFT JOIN tax_jenis tj ON tr.jenis = tj.kode
        WHERE COALESCE(pi.is_active, 1) = 1
          AND pi.branch_id = :branch_id
          AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
          AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
        """,
        {"branch_id": project_branch_id, "project_kode": project_kode},
    ).fetchall():
        td = dict(t_row)
        key_line = (td['invoice_kode'], int(td['line_id']))
        taxes_by_line.setdefault(key_line, []).append(
            (str(td.get('jenis') or ''), int(td.get('tax_nominal') or 0))
        )

    realisasi: dict[str, int] = {}
    realisasi_invoice_po_by_po: dict[tuple[str, str], int] = {}
    pkp_cache: dict[str, bool] = {}
    for inv_row in c.execute(
        f"""
        SELECT pi.kode                         AS inv_kode,
               pi.tanggal                      AS tanggal,
               pi.po_kode                      AS po_kode,
               pil.id                          AS line_id,
               pil.rab_komponen_kode           AS k,
               pil.nominal                     AS nominal,
               COALESCE(pil.nominal_diskon, 0) AS nominal_diskon
        FROM purchase_invoice_lines pil
        JOIN purchase_invoices pi ON pi.kode = pil.header_kode
        WHERE COALESCE(pi.is_active, 1) = 1
          AND pi.branch_id = :branch_id
          AND UPPER(COALESCE(pi.status, '')) NOT IN ('DRAFT', 'VOID')
          AND pil.rab_komponen_kode IN ({_RAB_KOMPONEN_APPROVED_CTE})
        """,
        {"branch_id": project_branch_id, "project_kode": project_kode},
    ).fetchall():
        ln = dict(inv_row)
        k = ln['k']
        net_sen = int(ln['nominal'] or 0) - int(ln['nominal_diskon'] or 0)
        inv_date = str(ln.get('tanggal') or '')
        if inv_date not in pkp_cache:
            pkp_cache[inv_date] = is_pkp_effective_for_date(c, inv_date)
        company_is_pkp = pkp_cache[inv_date]
        absorb_sen = 0
        for tax_jenis, tax_nom in taxes_by_line.get((ln['inv_kode'], int(ln['line_id'])), ()):
            if tax_nom <= 0:
                continue
            nature = classify_commercial_tax_nature(tax_jenis)
            if nature == 'PB1':
                absorb_sen += tax_nom
            elif nature == 'PPN' and not company_is_pkp:
                absorb_sen += tax_nom
        line_realized_sen = net_sen + absorb_sen
        realisasi[k] = realisasi.get(k, 0) + line_realized_sen
        po_k = (ln.get('po_kode') or '').strip()
        if po_k:
            po_pair = (po_k, k)
            realisasi_invoice_po_by_po[po_pair] = (
                realisasi_invoice_po_by_po.get(po_pair, 0) + line_realized_sen
            )

    komitmen_sisa_po_map: dict[str, int] = {}
    for (po_k, k), po_kom_k in po_kom_by_po.items():
        if po_status_map.get(po_k) == 'CLOSED':
            sisa_po_k = 0
        else:
            sisa_po_k = max(0, po_kom_k - realisasi_invoice_po_by_po.get((po_k, k), 0))
        komitmen_sisa_po_map[k] = komitmen_sisa_po_map.get(k, 0) + sisa_po_k

    realisasi_petty_cash = {
        dict(r)['k']: int(dict(r)['v']) for r in c.execute(
            """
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
            WHERE rv_chk.project_kode = :project_kode
              AND UPPER(rv_chk.status) = 'APPROVED'
              AND COALESCE(rv_chk.is_active, 1) = 1
              AND UPPER(pc.tipe) = 'KELUAR'
              AND COALESCE(pc.is_void, 0) = 0
              AND UPPER(COALESCE(pc.status, '')) <> 'VOID'
              AND COALESCE(pc.is_active, 1) = 1
              AND pc.branch_id = rp_chk.branch_id
              AND UPPER(pc_ptj.tipe) = 'PERTANGGUNGJAWABAN'
              AND UPPER(pc_ptj.status) = 'LUNAS'
              AND COALESCE(pc_ptj.is_void, 0) = 0
              AND COALESCE(pc_ptj.is_active, 1) = 1
              AND pc_ptj.branch_id = rp_chk.branch_id
              AND pl.rab_komponen_kode IS NOT NULL
            GROUP BY pl.rab_komponen_kode
            """,
            {"project_kode": project_kode},
        ).fetchall()
    }

    components = []
    tot_pagu = tot_kom = tot_kom_sisa = tot_rea_inv = tot_rea_pc = tot_rea_total = tot_eksposur = 0
    for r in rows:
        d = dict(r)
        k = d['komponen_kode']
        pagu = int(d['pagu'] or 0)
        kom = komitmen.get(k, 0)
        kom_sisa = komitmen_sisa_po_map.get(k, 0)
        rea_inv = realisasi.get(k, 0)
        rea_pc = realisasi_petty_cash.get(k, 0)
        rea_total = rea_inv + rea_pc
        eksposur_total = rea_total + kom_sisa
        tot_pagu += pagu
        tot_kom += kom
        tot_kom_sisa += kom_sisa
        tot_rea_inv += rea_inv
        tot_rea_pc += rea_pc
        tot_rea_total += rea_total
        tot_eksposur += eksposur_total
        if rea_total > pagu:
            flag = 'OVER'
        elif kom > pagu or eksposur_total > pagu:
            flag = 'RISK'
        else:
            flag = 'OK'
        components.append({
            'komponen_kode': k,
            'uraian': d['uraian'],
            'tipe': d['tipe'],
            'inv_item_kode': d['inv_item_kode'],
            'pagu': pagu,
            'komitmen_po': kom,
            'komitmen_sisa_po': kom_sisa,
            'realisasi_invoice': rea_inv,
            'realisasi_petty_cash': rea_pc,
            'realisasi_total': rea_total,
            'eksposur_total': eksposur_total,
            'deviasi_pagu_vs_realisasi': rea_total - pagu,
            'flag': flag,
        })

    return {
        'project_kode': project_kode,
        'nama_proyek': project['nama_proyek'],
        'cost_center': project['cost_center'],
        'components': components,
        'total': {
            'pagu': tot_pagu,
            'komitmen_po': tot_kom,
            'komitmen_sisa_po': tot_kom_sisa,
            'realisasi_invoice': tot_rea_inv,
            'realisasi_petty_cash': tot_rea_pc,
            'realisasi_total': tot_rea_total,
            'eksposur_total': tot_eksposur,
        },
    }
