# Lampiran Kode Verbatim & Bukti Uji Wave 4D

## 1. Isi Akhir Verbatim Kode Produksi Berubah

### A. `routes/report_pdf_api.py` (`_inventory_movement_context`, L1431-1536)

```python
def _inventory_movement_context(c, movement_kode: str, generated_by: str = "") -> dict:
    import json

    branch_id = get_current_branch_id(c)
    mov = row(c.execute(
        """SELECT m.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota, b.telp as branch_telp, b.hp as branch_hp
           FROM inv_movements m 
           JOIN branches b ON m.branch_id = b.branch_id
           WHERE m.kode = ? AND m.branch_id = ?""", (movement_kode, branch_id)
    ).fetchone())
    
    if not mov:
        raise HTTPException(404, "Data mutasi tidak ditemukan")
        
    branch_ctx = {
        "name": mov["branch_nama"],
        "address": "\n".join(value for value in (mov.get("branch_alamat"), mov.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (mov.get("branch_telp"), mov.get("branch_hp")) if value),
    }

    jenis = str(mov.get("jenis") or "").strip().upper()
    jenis_config = {
        "IN": ("RECEIVING_NOTE", "Bukti Penerimaan Barang (Mutasi Masuk)", "MASUK"),
        "OUT": ("DELIVERY_NOTE", "Surat Jalan (Mutasi Keluar)", "KELUAR"),
        "TRANSFER": ("TRANSFER_NOTE", "Bukti Transfer Barang Antar-Gudang", "TRANSFER"),
        "ADJ+": ("STOCK_ADJUSTMENT_IN", "Bukti Penyesuaian Stok (Surplus / ADJ+)", "PENYESUAIAN MASUK (ADJ+)"),
        "ADJ-": ("STOCK_ADJUSTMENT_OUT", "Bukti Penyesuaian Stok (Defisit / ADJ-)", "PENYESUAIAN KELUAR (ADJ-)"),
    }
    doc_type, doc_title, jenis_label = jenis_config.get(
        jenis,
        ("RECEIVING_NOTE", "Bukti Penerimaan Barang (Mutasi Masuk)", jenis or "MASUK"),
    )

    target_location = ""
    if jenis == "TRANSFER" and mov.get("link_01"):
        try:
            meta_json = json.loads(mov["link_01"])
            if isinstance(meta_json, dict):
                target_location = str(meta_json.get("target_location_kode") or "").strip()
        except Exception:
            target_location = ""

    printable_rows = []
    
    lines = c.execute(
        """SELECT l.*, i.nama as item_nama, i.satuan
           FROM inv_movement_lines l
           JOIN inv_items i ON l.inv_item_kode = i.kode
           WHERE l.header_kode = ? AND l.branch_id = ?
           ORDER BY l.id""", (movement_kode, branch_id)
    ).fetchall()
    
    for l in lines:
        r = row(l)
        asal = r.get("location_kode") or mov.get("location_kode") or "-"
        if jenis == "TRANSFER" and target_location:
            lokasi_text = f"{asal} -> {target_location}"
        else:
            lokasi_text = asal
        printable_rows.append({
            "kode_barang": r['inv_item_kode'],
            "nama_barang": r.get('item_nama') or "-",
            "lokasi": lokasi_text,
            "qty": r['qty'],
            "satuan": r.get('satuan') or "",
            "keterangan": r.get('keterangan') or "-"
        })

    metadata = [
        {"label": "Jenis Mutasi", "value": jenis_label},
    ]
    if jenis == "TRANSFER":
        metadata.append({"label": "Lokasi Asal", "value": mov.get("location_kode") or "-"})
        metadata.append({"label": "Lokasi Tujuan", "value": target_location or "-"})
    metadata.append({"label": "Keterangan", "value": mov.get('keterangan') or "-"})
    
    return {
        "branch": branch_ctx,
        "document": {
            "type": doc_type,
            "title": doc_title,
            "subtitle": f"Ref: {mov.get('ref_dokumen') or '-'}",
            "number": mov['kode'],
            "date": mov['tgl_transaksi'][:10] if mov.get('tgl_transaksi') else get_current_date_str(),
            "status": mov.get('status') or 'POSTED',
            "metadata": metadata,
        },
        "columns": [
            {"key": "kode_barang", "label": "Kode Barang", "width": "35mm"},
            {"key": "nama_barang", "label": "Nama Barang"},
            {"key": "lokasi", "label": "Lokasi", "width": "25mm"},
            {"key": "qty", "label": "Qty", "align": "right", "width": "20mm"},
            {"key": "satuan", "label": "Satuan", "width": "20mm"},
            {"key": "keterangan", "label": "Keterangan", "width": "40mm"},
        ],
        "rows": printable_rows,
        "totals": [],
        "notes": "Barang yang sudah dikirim/diterima telah diperiksa dan sesuai dengan dokumen ini.",
        "signatures": [
            {"role": "Disetujui Oleh", "name": ""},
            {"role": "Gudang / Pengirim", "name": generated_by or "System"},
            {"role": "Penerima", "name": ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }
```

### B. `routes/inventory_api.py`

#### `list_items` (L408-439)

```python
@router.get("/items")
def list_items(
    q: str = Query("", max_length=100),
    limit: int = Query(1000, ge=1, le=1000),
    location_kode: Optional[str] = Query(None, max_length=100),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        search = f"%{q.strip()}%"
        loc_clean = (location_kode or "").strip()
        if loc_clean:
            c.execute("""
                SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
                FROM inv_items i 
                LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? AND s.location_kode = ?
                WHERE (? = '' OR LOWER(i.kode) LIKE LOWER(?) OR LOWER(i.nama) LIKE LOWER(?))
                GROUP BY i.kode 
                ORDER BY i.kode LIMIT ?
            """, (branch_id, loc_clean, q.strip(), search, search, limit))
        else:
            c.execute("""
                SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
                FROM inv_items i 
                LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? 
                WHERE (? = '' OR LOWER(i.kode) LIKE LOWER(?) OR LOWER(i.nama) LIKE LOWER(?))
                GROUP BY i.kode 
                ORDER BY i.kode LIMIT ?
            """, (branch_id, q.strip(), search, search, limit))
        result = rows(c.fetchall())
    for r in result:
        r["harga_beli_wa"] = from_sen(r["harga_beli_wa"])
    return result
```

#### `_is_paired_ghost_movement` (L1370-1400)

```python
def _is_paired_ghost_movement(c, mv: dict, branch_id: int) -> bool:
    """Deteksi Ghost Movement berpasangan IN <-> OUT secara relasional (tanpa jurnal GL)."""
    jenis = str(mv.get("jenis") or "").upper()
    if jenis not in ("IN", "OUT"):
        return False
    ref = str(mv.get("ref_dokumen") or "").strip()
    cc = str(mv.get("cost_center") or "").strip()
    loc = str(mv.get("location_kode") or "").strip()
    if not ref or not cc or not loc:
        return False
    has_own_journal = c.execute(
        "SELECT 1 FROM journal_header "
        "WHERE source_type = 'inv_movements' AND source_kode = ? AND branch_id = ? "
        "LIMIT 1",
        (mv["kode"], branch_id),
    ).fetchone()
    if has_own_journal is not None:
        return False
    opposite = "OUT" if jenis == "IN" else "IN"
    partner = c.execute(
        "SELECT 1 FROM inv_movements m "
        "WHERE m.kode <> ? AND m.jenis = ? AND m.ref_dokumen = ? AND m.branch_id = ? "
        "AND m.location_kode = ? AND m.cost_center = ? AND m.status IN ('POSTED', 'VOID') "
        "AND NOT EXISTS ("
        "  SELECT 1 FROM journal_header jh "
        "  WHERE jh.source_type = 'inv_movements' AND jh.source_kode = m.kode AND jh.branch_id = m.branch_id"
        ") "
        "LIMIT 1",
        (mv["kode"], opposite, ref, branch_id, loc, cc),
    ).fetchone()
    return partner is not None
```

#### `list_stocktakes` (L1656-1670)

```python
@router.get("/stocktakes")
def list_stocktakes():
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute(
            """SELECT s.*,
                      (SELECT COUNT(*)
                       FROM inv_stocktake_lines l
                       WHERE l.header_kode = s.kode AND l.branch_id = s.branch_id) AS jumlah_item
               FROM inv_stocktakes s
               WHERE s.branch_id = ?
               ORDER BY s.tgl_stocktake DESC, s.created_at DESC LIMIT 500""",
            (branch_id,),
        )
        return rows(c.fetchall())
```

### C. `frontend-v2/src/pages/DirectSalesPage.jsx`

#### Reload Katalog per Lokasi (L246-260)

```jsx
  // ── PKP, Inventory Mode, & Dynamic Tax Logic ──
  const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';

  useEffect(() => {
    if (!invEnabled) return;
    const path = locationKode
      ? '/inv/items?location_kode=' + encodeURIComponent(locationKode)
      : '/inv/items';
    GET(path)
      .then((itemRes) => {
        const itemList = Array.isArray(itemRes) ? itemRes : (itemRes?.data || itemRes?.items || []);
        setInventoryItems(itemList);
      })
      .catch(() => {});
  }, [invEnabled, locationKode]);
```

#### Validasi Checkout Item Bebas (L389-395)

```jsx
    for (let i = 0; i < cartLines.length; i++) {
      const l = cartLines[i];
      if (!l.inv_item_kode && !String(l.keterangan || l.item_nama || '').trim()) {
        toast(`Baris ke-${i + 1}: Nama barang/jasa bebas wajib diisi.`, 'error');
        return;
      }
```

#### Render Badge Stok Katalog (L770-785)

```jsx
                          <div>
                            <div className="flex items-center justify-between gap-1 mb-1">
                              <span className="text-[10px] font-mono text-[var(--color-text-muted)] truncate">
                                {item.kode}
                              </span>
                              {(() => {
                                const stokVal = item.stok_qty ?? item.stok_tersedia;
                                const isJasa = String(item.jenis || '').toUpperCase() === 'JASA';
                                if (!invEnabled || isJasa || stokVal === undefined || stokVal === null) return null;
                                return (
                                  <span className={`text-[10px] font-semibold ${Number(stokVal) <= 0 ? 'text-amber-500' : 'text-[var(--color-text-muted)]'}`}>
                                    Stok: {stokVal}
                                  </span>
                                );
                              })()}
                            </div>
```

### D. `frontend-v2/src/pages/InventoryStocktakePage.jsx`

#### Reload Item per Lokasi Modal (L75-83)

```jsx
  useEffect(() => {
    if (!modalOpen) return;
    const req = form.location_kode
      ? getInventoryItems({ location_kode: form.location_kode })
      : getInventoryItems();
    req
      .then((its) => setItems(Array.isArray(its) ? its : (its.data || [])))
      .catch(() => {});
  }, [modalOpen, form.location_kode]);
```

#### Tabel Input Baris & Catatan Kaki (L292-363)

```jsx
                <tbody className="divide-y divide-[var(--color-border)]">
                  {form.lines.map((line, idx) => {
                    const selItem = items.find((i) => String(i.kode) === String(line.inv_item_kode));
                    const hasLocation = Boolean(form.location_kode);
                    const stokSistem = hasLocation && selItem ? parseFloat(selItem.stok_qty ?? 0) : null;
                    const qtyFisikVal = line.qty_fisik !== '' ? parseFloat(line.qty_fisik) : null;
                    const selisih = hasLocation && selItem && qtyFisikVal !== null && !isNaN(qtyFisikVal)
                      ? qtyFisikVal - stokSistem
                      : null;
                    return (
                      <tr key={idx} className="hover:bg-[var(--color-bg)] transition-colors">
                        <td className="px-2 py-2">
                          <SearchableSelect 
                            value={line.inv_item_kode || ''}
                            onChange={(val) => setLine(idx, 'inv_item_kode', val)}
                            options={items
                              .filter(i => i.is_active !== 0 && i.jenis !== INV_JENIS.JASA)
                              .map(i => ({
                                value: String(i.kode),
                                label: hasLocation
                                  ? `${i.kode} - ${i.nama} (${i.stok_qty ?? 0} ${i.satuan || ''})`
                                  : `${i.kode} - ${i.nama}`,
                              }))}
                            placeholder="-- Pilih Item Fisik --"
                          />
                        </td>
                        <td className="px-2 py-2 text-right font-mono-num text-[var(--color-muted)] text-xs">
                          {hasLocation && selItem ? (
                            <span>
                              {selItem.stok_qty ?? '0'} <span className="text-[10px]">{selItem.satuan}</span>
                            </span>
                          ) : '—'}
                        </td>
                        <td className="px-2 py-2 relative">
                          <CurrencyInput  min="0" step="any" className={`${inputBase} text-right font-mono-num pr-8`}
                            value={line.qty_fisik} placeholder="0"
                            onChange={(e) => setLine(idx, 'qty_fisik', e.target.value)} />
                          {selItem?.satuan && <span className="absolute right-4 top-1/2 -translate-y-1/2 text-[10px] text-[var(--color-muted)]">{selItem.satuan}</span>}
                        </td>
                        <td className="px-2 py-2 text-right font-mono-num text-xs">
                          {selisih !== null ? (
                            <span className={`inline-block px-1.5 py-0.5 rounded font-bold ${
                              selisih > 0 ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' :
                              selisih < 0 ? 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]' :
                              'bg-[var(--color-bg-alt)] text-[var(--color-muted)]'
                            }`}>
                              {selisih > 0 ? `+${selisih}` : selisih} {selItem?.satuan || ''}
                            </span>
                          ) : '—'}
                        </td>
                        <td className="px-2 py-2">
                          <input type="text" className={inputBase} placeholder="Alasan selisih..."
                            value={line.keterangan || ''}
                            onChange={(e) => setLine(idx, 'keterangan', e.target.value)} />
                        </td>
                        <td className="px-2 py-2 text-center">
                          {form.lines.length > 1 && (
                            <button className="text-[var(--color-red)] opacity-50 hover:opacity-100 hover:bg-[var(--color-red-light)] p-1.5 rounded-md transition-all" 
                              onClick={() => removeLine(idx)} title="Hapus baris">
                              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p className="text-[10px] text-[var(--color-muted)] mt-2 italic font-medium">
              * Draft dapat diubah. Defisit fisik (-) akan disesuaikan dan masuk ke jurnal penyesuaian saat dokumen di-Finalisasi, sedangkan surplus fisik (+) wajib dicatat melalui mutasi IN resmi.
            </p>
```

---

## 2. Isi Utuh `tests/test_wave4d_pdf_and_ui_contracts.py`

```python
"""Zero-Contamination tests for Wave 4D: PDF Movement Voucher, Inventory Read Contracts, and Ghost Movement Hardening."""

from __future__ import annotations

import html
import json
import os
import sqlite3
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.inventory_valuation import execute_invoice_inventory_flow, get_branch_valuation
from migrations.runner import _create_database
from routes.inventory_api import (
    MovementInput,
    MovementLineInput,
    VoidBody,
    _is_paired_ghost_movement,
    _void_movement_core,
    create_movement,
    router as inventory_router,
    void_movement,
)
from routes.report_pdf_api import (
    _inventory_movement_context,
    router as report_pdf_router,
)


def _create_clean_ddl_db(db_file: str) -> None:
    """Bangun DB baru murni dari _create_database tanpa _seed_data (Zero-Contamination)."""
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.commit()
    conn.close()


@pytest.fixture()
def wave4d_env(tmp_path, monkeypatch):
    db_file = str(tmp_path / "wave4d_clean.db")
    _create_clean_ddl_db(db_file)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    with db() as c:
        # 2 cabang untuk uji isolasi lintas cabang
        c.execute(
            "INSERT INTO branches (branch_id, kode, nama, alamat, kota, telp, hp, is_active) "
            "VALUES (10001, 'BR-SYN-A', 'Cabang Sintetik Alpha', 'Jl. Uji 1', 'Bandung', '022-111', '08111', 1)"
        )
        c.execute(
            "INSERT INTO branches (branch_id, kode, nama, alamat, kota, telp, hp, is_active) "
            "VALUES (10002, 'BR-SYN-B', 'Cabang Sintetik Beta', 'Jl. Uji 2', 'Surabaya', '031-222', '08222', 1)"
        )

        # Settings minimal (branch aktif 10001, inv_enabled = 1) & modul M-146 aktif
        c.execute("INSERT INTO settings (key, value) VALUES ('current_branch_id', '10001')")
        c.execute("INSERT INTO settings (key, value) VALUES ('head_branch_id', '10001')")
        c.execute("INSERT INTO settings (key, value) VALUES ('inv_enabled', '1')")
        c.execute("INSERT INTO module_registry (module_key, label, is_active, branch_id) VALUES ('M-146', 'Inventori', 1, 10001)")

        # Numbering rule non-konvensional untuk inv_movement
        c.execute(
            "INSERT INTO numbering_rules (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
            "VALUES ('inv_movement', 'Mutasi Uji', 'SMV', 3, 'monthly', 'inv_movements', 'kode', 1)"
        )

        # Kategori & COA sintetik (non-konvensional)
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (901, 'SYN-BS-D', 'Aset Sintetik', 'D', 'BS', 10001)"
        )
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (902, 'SYN-PL-D', 'Beban Sintetik', 'D', 'PL', 10001)"
        )
        c.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('SYN-COA-INV', 'Persediaan Sintetik', 901, 1, 1, 10001)"
        )
        c.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('SYN-COA-HPP', 'HPP Sintetik', 902, 1, 1, 10001)"
        )

        # Kategori inventori & lokasi gudang (LOC-A, LOC-B di 10001; LOC-C di 10002)
        c.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
            "VALUES ('SYN-CAT-01', 'Kategori Sintetik', 'SYN-COA-INV', 'SYN-COA-HPP', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-A', 'Gudang Sintetik A', 'GUDANG_UTAMA', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-B', 'Gudang Sintetik B', 'GUDANG_CABANG', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-C', 'Gudang Sintetik C', 'GUDANG_CABANG', 1, 10002)"
        )

        # Cost center sintetik
        c.execute(
            "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) "
            "VALUES ('SYN-CC-01', 'Proyek Sintetik 01', 'Aktif', 1, 10001)"
        )

        # Master item sintetik
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('SYN-ITM-01', 'Barang Uji Satu', 'FISIK', 'SYN-CAT-01', 'Unit', 1000000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('SYN-ITM-02', 'Barang Uji Dua', 'FISIK', 'SYN-CAT-01', 'Box', 500000, 1, 10001)"
        )

    app = FastAPI()
    app.dependency_overrides[get_current_user] = lambda: {"username": "tester_w4d", "role": "owner"}
    app.include_router(inventory_router)
    app.include_router(report_pdf_router)
    client = TestClient(app)

    yield {"client": client, "db_file": db_file}

    invalidate_schema_cache()


def test_movement_voucher_pdf_all_5_types_and_location_resolution(wave4d_env):
    """Uji _inventory_movement_context & preview_movement_voucher untuk 5 jenis mutasi."""
    client = wave4d_env["client"]

    movements = [
        ("SMV-2611-001", "IN", "LOC-A", None, "REF-IN-1", "Terima barang"),
        ("SMV-2611-002", "OUT", "LOC-A", None, "REF-OUT-1", "Kirim barang"),
        ("SMV-2611-003", "TRANSFER", "LOC-A", json.dumps({"target_location_kode": "LOC-B"}), "REF-TRF-1", "Pindah gudang"),
        ("SMV-2611-004", "ADJ+", "LOC-A", None, "REF-ADJP-1", "Surplus fisik"),
        ("SMV-2611-005", "ADJ-", "LOC-A", None, "REF-ADJM-1", "Defisit fisik"),
        ("SMV-2611-006", "TRANSFER", "LOC-A", "{invalid-json", "REF-TRF-BAD", "Transfer json rusak"),
    ]

    with db() as c:
        for kode, jenis, loc, link_01, ref_dok, ket in movements:
            c.execute(
                "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, keterangan, branch_id, location_kode, link_01) "
                "VALUES (?, '2026-11-25', ?, ?, 'POSTED', ?, 10001, ?, ?)",
                (kode, jenis, ref_dok, ket, loc, link_01),
            )
            # Sengaja location_kode = NULL di baris untuk menguji fallback ke header
            c.execute(
                "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                "VALUES (?, 1, 'SYN-ITM-01', 4.0, 1000000, 4000000, 'Baris uji', 10001, NULL)",
                (kode,),
            )

    expected = {
        "SMV-2611-001": ("Bukti Penerimaan Barang (Mutasi Masuk)", "MASUK", "LOC-A"),
        "SMV-2611-002": ("Surat Jalan (Mutasi Keluar)", "KELUAR", "LOC-A"),
        "SMV-2611-003": ("Bukti Transfer Barang Antar-Gudang", "TRANSFER", "LOC-A -> LOC-B"),
        "SMV-2611-004": ("Bukti Penyesuaian Stok (Surplus / ADJ+)", "PENYESUAIAN MASUK (ADJ+)", "LOC-A"),
        "SMV-2611-005": ("Bukti Penyesuaian Stok (Defisit / ADJ-)", "PENYESUAIAN KELUAR (ADJ-)", "LOC-A"),
        "SMV-2611-006": ("Bukti Transfer Barang Antar-Gudang", "TRANSFER", "LOC-A"),
    }

    with db() as c:
        for kode, (exp_title, exp_label, exp_row_loc) in expected.items():
            ctx = _inventory_movement_context(c, kode, generated_by="TESTER")
            doc = ctx["document"]
            assert doc["title"] == exp_title
            meta_map = {m["label"]: m["value"] for m in doc["metadata"]}
            assert meta_map["Jenis Mutasi"] == exp_label
            assert ctx["rows"][0]["lokasi"] == exp_row_loc

            if kode == "SMV-2611-003":
                assert meta_map["Lokasi Asal"] == "LOC-A"
                assert meta_map["Lokasi Tujuan"] == "LOC-B"

    # Uji render PDF & HTML nyata lewat endpoint preview_movement_voucher
    for kode, (exp_title, exp_label, exp_row_loc) in expected.items():
        pdf_res = client.get(f"/api/inventory/movements/{kode}/voucher-preview?output_format=PDF")
        assert pdf_res.status_code == 200, pdf_res.text
        assert pdf_res.headers["content-type"].startswith("application/pdf")
        assert pdf_res.content.startswith(b"%PDF")

        html_res = client.get(f"/api/inventory/movements/{kode}/voucher-preview?output_format=HTML")
        assert html_res.status_code == 200, html_res.text
        html_text = html.unescape(html_res.text)
        assert exp_title in html_text
        assert exp_label in html_text
        assert exp_row_loc in html_text


def test_list_items_location_filter_and_branch_isolation(wave4d_env):
    """Uji GET /inv/items dengan dan tanpa location_kode serta isolasi antar cabang."""
    client = wave4d_env["client"]

    with db() as c:
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('SYN-ITM-01', 'LOC-A', 10001, 10.0)"
        )
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('SYN-ITM-01', 'LOC-B', 10001, 5.0)"
        )
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('SYN-ITM-02', 'LOC-A', 10001, 7.0)"
        )
        # Cabang 10002 memiliki saldo terpisah di LOC-C
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('SYN-ITM-01', 'LOC-C', 10002, 99.0)"
        )

    # 1. Cabang 10001 tanpa location_kode -> agregat cabang (LOC-A + LOC-B)
    res_all = client.get("/inv/items")
    assert res_all.status_code == 200
    by_kode_all = {item["kode"]: item["stok_qty"] for item in res_all.json()}
    assert by_kode_all["SYN-ITM-01"] == 15.0
    assert by_kode_all["SYN-ITM-02"] == 7.0

    # 2. Cabang 10001 dengan location_kode=LOC-A
    res_a = client.get("/inv/items?location_kode=LOC-A")
    assert res_a.status_code == 200
    by_kode_a = {item["kode"]: item["stok_qty"] for item in res_a.json()}
    assert by_kode_a["SYN-ITM-01"] == 10.0
    assert by_kode_a["SYN-ITM-02"] == 7.0

    # 3. Cabang 10001 dengan location_kode=LOC-B (SYN-ITM-02 tidak ada di LOC-B -> 0)
    res_b = client.get("/inv/items?location_kode=LOC-B")
    assert res_b.status_code == 200
    by_kode_b = {item["kode"]: item["stok_qty"] for item in res_b.json()}
    assert by_kode_b["SYN-ITM-01"] == 5.0
    assert by_kode_b["SYN-ITM-02"] == 0.0

    # 4. Pindah ke cabang 10002 -> isolasi branch_id
    with db() as c:
        c.execute("UPDATE settings SET value = '10002' WHERE key = 'current_branch_id'")

    res_br2 = client.get("/inv/items")
    assert res_br2.status_code == 200
    by_kode_br2 = {item["kode"]: item["stok_qty"] for item in res_br2.json()}
    assert by_kode_br2["SYN-ITM-01"] == 99.0
    assert by_kode_br2["SYN-ITM-02"] == 0.0

    res_br2_loc_a = client.get("/inv/items?location_kode=LOC-A")
    assert res_br2_loc_a.status_code == 200
    by_kode_br2_a = {item["kode"]: item["stok_qty"] for item in res_br2_loc_a.json()}
    assert by_kode_br2_a["SYN-ITM-01"] == 0.0
    assert by_kode_br2_a["SYN-ITM-02"] == 0.0


def test_list_stocktakes_jumlah_item_and_branch_isolation(wave4d_env):
    """Uji GET /inv/stocktakes mengembalikan jumlah_item eksak (0, 1, 3) & isolasi cabang."""
    client = wave4d_env["client"]

    with db() as c:
        # Item ke-3 untuk baris ke-3 pada stocktake 3-baris
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('SYN-ITM-03', 'Barang Uji Tiga', 'FISIK', 'SYN-CAT-01', 'Pcs', 200000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
            "VALUES ('SST-2611-000', '2026-11-25', 'DRAFT', 'Nol baris', 10001, 'LOC-A')"
        )
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
            "VALUES ('SST-2611-001', '2026-11-25', 'DRAFT', 'Satu baris', 10001, 'LOC-A')"
        )
        c.execute(
            "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
            "VALUES ('SST-2611-001', 1, 'SYN-ITM-01', 10, 10, 1000000, 10001, 'LOC-A')"
        )
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
            "VALUES ('SST-2611-003', '2026-11-25', 'DRAFT', 'Tiga baris', 10001, 'LOC-A')"
        )
        for idx, item_kode in enumerate(("SYN-ITM-01", "SYN-ITM-02", "SYN-ITM-03"), start=1):
            c.execute(
                "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
                "VALUES ('SST-2611-003', ?, ?, 5, 5, 500000, 10001, 'LOC-A')",
                (idx, item_kode),
            )

        # Cabang 10002 (harus terisolasi)
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
            "VALUES ('SST-2611-999', '2026-11-25', 'DRAFT', 'Cabang Beta', 10002, 'LOC-C')"
        )
        for idx, item_kode in enumerate(("SYN-ITM-01", "SYN-ITM-02"), start=1):
            c.execute(
                "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
                "VALUES ('SST-2611-999', ?, ?, 2, 2, 500000, 10002, 'LOC-C')",
                (idx, item_kode),
            )

    res = client.get("/inv/stocktakes")
    assert res.status_code == 200
    data = res.json()
    kodes = {r["kode"]: r["jumlah_item"] for r in data}
    assert "SST-2611-999" not in kodes
    assert kodes == {
        "SST-2611-000": 0,
        "SST-2611-001": 1,
        "SST-2611-003": 3,
    }


def test_paired_ghost_movement_hardening(wave4d_env):
    """Uji _is_paired_ghost_movement membedakan mutasi manual berjurnal vs Ghost Movement."""
    user = {"username": "tester_w4d"}

    # A. Mutasi manual IN lalu OUT dengan ref_dokumen + cost_center + location_kode sama
    #    Keduanya membuat jurnal GL (source_type='inv_movements').
    res_in = create_movement(
        MovementInput(
            tgl_transaksi="2026-11-25",
            jenis="IN",
            location_kode="LOC-A",
            ref_dokumen="REF-MANUAL-SYNC",
            cost_center="SYN-CC-01",
            keterangan="Manual IN berjurnal",
            lines=[MovementLineInput(inv_item_kode="SYN-ITM-01", qty=Decimal("5"), harga_satuan=Decimal("10000"))],
        ),
        idempotency_key=None,
        user=user,
    )
    mv_in_kode = res_in["kode"]

    res_out = create_movement(
        MovementInput(
            tgl_transaksi="2026-11-25",
            jenis="OUT",
            location_kode="LOC-A",
            ref_dokumen="REF-MANUAL-SYNC",
            cost_center="SYN-CC-01",
            keterangan="Manual OUT berjurnal",
            lines=[MovementLineInput(inv_item_kode="SYN-ITM-01", qty=Decimal("2"))],
        ),
        idempotency_key=None,
        user=user,
    )
    mv_out_kode = res_out["kode"]

    with db() as c:
        mv_in = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (mv_in_kode,)).fetchone())
        mv_out = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (mv_out_kode,)).fetchone())
        assert _is_paired_ghost_movement(c, mv_in, 10001) is False
        assert _is_paired_ghost_movement(c, mv_out, 10001) is False
        qty_before, val_before = get_branch_valuation(c, "SYN-ITM-01", 10001)
        assert qty_before == Decimal("3")
        assert val_before == 3_000_000

    # Void manual OUT -> harus membalik valuasi (kembali ke qty 5, nilai 50.000 Rp = 5_000_000 sen)
    void_movement(mv_out_kode, VoidBody(void_reason="Uji void manual berjurnal"), user=user)
    with db() as c:
        qty_after, val_after = get_branch_valuation(c, "SYN-ITM-01", 10001)
        assert qty_after == Decimal("5")
        assert val_after == 5_000_000

    # B. Pasangan Ghost Movement dari execute_invoice_inventory_flow (0 jurnal di journal_header)
    with db() as c:
        ghost_codes = execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="PINV-SYN-01",
            tanggal="2026-11-25",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "SYN-ITM-01",
                    "qty": 4,
                    "total_line": 4_000_000,
                    "cost_center": "SYN-CC-01",
                }
            ],
            actor="tester_w4d",
            ref_prefix="PINV",
        )
        assert len(ghost_codes) == 2
        g_in_kode, g_out_kode = ghost_codes
        g_in = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (g_in_kode,)).fetchone())
        g_out = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (g_out_kode,)).fetchone())

        j_cnt = c.execute(
            "SELECT COUNT(*) FROM journal_header WHERE source_type = 'inv_movements' AND source_kode IN (?, ?)",
            (g_in_kode, g_out_kode),
        ).scalar()
        assert j_cnt == 0
        assert _is_paired_ghost_movement(c, g_in, 10001) is True
        assert _is_paired_ghost_movement(c, g_out, 10001) is True

        qty_before_ghost, val_before_ghost = get_branch_valuation(c, "SYN-ITM-01", 10001)
        _void_movement_core(c, g_out_kode, "Cascade void ghost OUT", 10001, void_by="tester_w4d", allow_source_cascade=True)
        _void_movement_core(c, g_in_kode, "Cascade void ghost IN", 10001, void_by="tester_w4d", allow_source_cascade=True)
        qty_after_ghost, val_after_ghost = get_branch_valuation(c, "SYN-ITM-01", 10001)
        assert qty_after_ghost == qty_before_ghost
        assert val_after_ghost == val_before_ghost
```

---

## 3. Output Mentah Penuh Pytest — Foto Sebelum (`py -m pytest tests/test_wave4d_pdf_and_ui_contracts.py -v`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 4 items

tests/test_wave4d_pdf_and_ui_contracts.py::test_movement_voucher_pdf_all_5_types_and_location_resolution FAILED [ 25%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_items_location_filter_and_branch_isolation FAILED [ 50%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_stocktakes_jumlah_item_and_branch_isolation FAILED [ 75%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_paired_ghost_movement_hardening FAILED [100%]

================================== FAILURES ===================================
________ test_movement_voucher_pdf_all_5_types_and_location_resolution ________

wave4d_env = {'client': <starlette.testclient.TestClient object at 0x0000019784826510>, 'db_file': 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-378\\test_movement_voucher_pdf_all_0\\wave4d_clean.db'}

    def test_movement_voucher_pdf_all_5_types_and_location_resolution(wave4d_env):
        """Uji _inventory_movement_context & preview_movement_voucher untuk 5 jenis mutasi."""
        client = wave4d_env["client"]
    
        movements = [
            ("SMV-2611-001", "IN", "LOC-A", None, "REF-IN-1", "Terima barang"),
            ("SMV-2611-002", "OUT", "LOC-A", None, "REF-OUT-1", "Kirim barang"),
            ("SMV-2611-003", "TRANSFER", "LOC-A", json.dumps({"target_location_kode": "LOC-B"}), "REF-TRF-1", "Pindah gudang"),
            ("SMV-2611-004", "ADJ+", "LOC-A", None, "REF-ADJP-1", "Surplus fisik"),
            ("SMV-2611-005", "ADJ-", "LOC-A", None, "REF-ADJM-1", "Defisit fisik"),
            ("SMV-2611-006", "TRANSFER", "LOC-A", "{invalid-json", "REF-TRF-BAD", "Transfer json rusak"),
        ]
    
        with db() as c:
            for kode, jenis, loc, link_01, ref_dok, ket in movements:
                c.execute(
                    "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, keterangan, branch_id, location_kode, link_01) "
                    "VALUES (?, '2026-11-25', ?, ?, 'POSTED', ?, 10001, ?, ?)",
                    (kode, jenis, ref_dok, ket, loc, link_01),
                )
                # Sengaja location_kode = NULL di baris untuk menguji fallback ke header
                c.execute(
                    "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                    "VALUES (?, 1, 'SYN-ITM-01', 4.0, 1000000, 4000000, 'Baris uji', 10001, NULL)",
                    (kode,),
                )
    
        expected = {
            "SMV-2611-001": ("Bukti Penerimaan Barang (Mutasi Masuk)", "MASUK", "LOC-A"),
            "SMV-2611-002": ("Surat Jalan (Mutasi Keluar)", "KELUAR", "LOC-A"),
            "SMV-2611-003": ("Bukti Transfer Barang Antar-Gudang", "TRANSFER", "LOC-A -> LOC-B"),
            "SMV-2611-004": ("Bukti Penyesuaian Stok (Surplus / ADJ+)", "PENYESUAIAN MASUK (ADJ+)", "LOC-A"),
            "SMV-2611-005": ("Bukti Penyesuaian Stok (Defisit / ADJ-)", "PENYESUAIAN KELUAR (ADJ-)", "LOC-A"),
            "SMV-2611-006": ("Bukti Transfer Barang Antar-Gudang", "TRANSFER", "LOC-A"),
        }
    
        with db() as c:
            for kode, (exp_title, exp_label, exp_row_loc) in expected.items():
                ctx = _inventory_movement_context(c, kode, generated_by="TESTER")
                doc = ctx["document"]
                assert doc["title"] == exp_title
                meta_map = {m["label"]: m["value"] for m in doc["metadata"]}
                assert meta_map["Jenis Mutasi"] == exp_label
>               assert ctx["rows"][0]["lokasi"] == exp_row_loc
E               AssertionError: assert '-' == 'LOC-A'
E                 
E                 - LOC-A
E                 + -

tests\test_wave4d_pdf_and_ui_contracts.py:180: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave4d_pdf_and_ui_contracts.py", line 180, in test_movement_voucher_pdf_all_5_types_and_location_resolution
    assert ctx["rows"][0]["lokasi"] == exp_row_loc
AssertionError: assert '-' == 'LOC-A'
  
  - LOC-A
  + -
____________ test_list_items_location_filter_and_branch_isolation _____________

wave4d_env = {'client': <starlette.testclient.TestClient object at 0x00000197843FB390>, 'db_file': 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-378\\test_list_items_location_filte0\\wave4d_clean.db'}

    def test_list_items_location_filter_and_branch_isolation(wave4d_env):
        """Uji GET /inv/items dengan dan tanpa location_kode serta isolasi antar cabang."""
        client = wave4d_env["client"]
    
        with db() as c:
            c.execute(
                "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
                "VALUES ('SYN-ITM-01', 'LOC-A', 10001, 10.0)"
            )
            c.execute(
                "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
                "VALUES ('SYN-ITM-01', 'LOC-B', 10001, 5.0)"
            )
            c.execute(
                "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
                "VALUES ('SYN-ITM-02', 'LOC-A', 10001, 7.0)"
            )
            # Cabang 10002 memiliki saldo terpisah di LOC-C
            c.execute(
                "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
                "VALUES ('SYN-ITM-01', 'LOC-C', 10002, 99.0)"
            )
    
        # 1. Cabang 10001 tanpa location_kode -> agregat cabang (LOC-A + LOC-B)
        res_all = client.get("/inv/items")
        assert res_all.status_code == 200
        by_kode_all = {item["kode"]: item["stok_qty"] for item in res_all.json()}
        assert by_kode_all["SYN-ITM-01"] == 15.0
        assert by_kode_all["SYN-ITM-02"] == 7.0
    
        # 2. Cabang 10001 dengan location_kode=LOC-A
        res_a = client.get("/inv/items?location_kode=LOC-A")
        assert res_a.status_code == 200
        by_kode_a = {item["kode"]: item["stok_qty"] for item in res_a.json()}
>       assert by_kode_a["SYN-ITM-01"] == 10.0
E       assert 15.0 == 10.0

tests\test_wave4d_pdf_and_ui_contracts.py:235: AssertionError
____________ test_list_stocktakes_jumlah_item_and_branch_isolation ____________

wave4d_env = {'client': <starlette.testclient.TestClient object at 0x00000197847EC550>, 'db_file': 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-378\\test_list_stocktakes_jumlah_it0\\wave4d_clean.db'}

    def test_list_stocktakes_jumlah_item_and_branch_isolation(wave4d_env):
        """Uji GET /inv/stocktakes mengembalikan jumlah_item eksak (0, 1, 3) & isolasi cabang."""
        client = wave4d_env["client"]
    
        with db() as c:
            # Item ke-3 untuk baris ke-3 pada stocktake 3-baris
            c.execute(
                "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
                "VALUES ('SYN-ITM-03', 'Barang Uji Tiga', 'FISIK', 'SYN-CAT-01', 'Pcs', 200000, 1, 10001)"
            )
            c.execute(
                "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
                "VALUES ('SST-2611-000', '2026-11-25', 'DRAFT', 'Nol baris', 10001, 'LOC-A')"
            )
            c.execute(
                "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
                "VALUES ('SST-2611-001', '2026-11-25', 'DRAFT', 'Satu baris', 10001, 'LOC-A')"
            )
            c.execute(
                "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
                "VALUES ('SST-2611-001', 1, 'SYN-ITM-01', 10, 10, 1000000, 10001, 'LOC-A')"
            )
            c.execute(
                "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
                "VALUES ('SST-2611-003', '2026-11-25', 'DRAFT', 'Tiga baris', 10001, 'LOC-A')"
            )
            for idx, item_kode in enumerate(("SYN-ITM-01", "SYN-ITM-02", "SYN-ITM-03"), start=1):
                c.execute(
                    "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
                    "VALUES ('SST-2611-003', ?, ?, 5, 5, 500000, 10001, 'LOC-A')",
                    (idx, item_kode),
                )
    
            # Cabang 10002 (harus terisolasi)
            c.execute(
                "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
                "VALUES ('SST-2611-999', '2026-11-25', 'DRAFT', 'Cabang Beta', 10002, 'LOC-C')"
            )
            for idx, item_kode in enumerate(("SYN-ITM-01", "SYN-ITM-02"), start=1):
                c.execute(
                    "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
                    "VALUES ('SST-2611-999', ?, ?, 2, 2, 500000, 10002, 'LOC-C')",
                    (idx, item_kode),
                )
    
        res = client.get("/inv/stocktakes")
>       assert res.status_code == 200
E       assert 403 == 200
E        +  where 403 = <Response [403 Forbidden]>.status_code

tests\test_wave4d_pdf_and_ui_contracts.py:308: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave4d_pdf_and_ui_contracts.py", line 308, in test_list_stocktakes_jumlah_item_and_branch_isolation
    assert res.status_code == 200
  File "C:\Users\athia\Documents\00CEPLOK 1\core\auth.py", line 300, in _guard
    raise HTTPException(status_code=403, detail=f"Module '{module_key}' is not registered or deactivated")
fastapi.exceptions.HTTPException: 403: Module 'M-146' is not registered or deactivated
____________________ test_paired_ghost_movement_hardening _____________________

wave4d_env = {'client': <starlette.testclient.TestClient object at 0x00000197845D63F0>, 'db_file': 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-378\\test_paired_ghost_movement_har0\\wave4d_clean.db'}

    def test_paired_ghost_movement_hardening(wave4d_env):
        """Uji _is_paired_ghost_movement membedakan mutasi manual berjurnal vs Ghost Movement."""
        user = {"username": "tester_w4d"}
    
        # A. Mutasi manual IN lalu OUT dengan ref_dokumen + cost_center + location_kode sama
        #    Keduanya membuat jurnal GL (source_type='inv_movements').
        res_in = create_movement(
            MovementInput(
                tgl_transaksi="2026-11-25",
                jenis="IN",
                location_kode="LOC-A",
                ref_dokumen="REF-MANUAL-SYNC",
                cost_center="SYN-CC-01",
                keterangan="Manual IN berjurnal",
                lines=[MovementLineInput(inv_item_kode="SYN-ITM-01", qty=Decimal("5"), harga_satuan=Decimal("10000"))],
            ),
            idempotency_key=None,
            user=user,
        )
        mv_in_kode = res_in["kode"]
    
        res_out = create_movement(
            MovementInput(
                tgl_transaksi="2026-11-25",
                jenis="OUT",
                location_kode="LOC-A",
                ref_dokumen="REF-MANUAL-SYNC",
                cost_center="SYN-CC-01",
                keterangan="Manual OUT berjurnal",
                lines=[MovementLineInput(inv_item_kode="SYN-ITM-01", qty=Decimal("2"))],
            ),
            idempotency_key=None,
            user=user,
        )
        mv_out_kode = res_out["kode"]
    
        with db() as c:
            mv_in = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (mv_in_kode,)).fetchone())
            mv_out = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (mv_out_kode,)).fetchone())
>           assert _is_paired_ghost_movement(c, mv_in, 10001) is False
E           AssertionError: assert True is False
E            +  where True = _is_paired_ghost_movement(<core.db_adapter._SQLiteAdapter object at 0x00000197849CC5D0>, {'anchor_1': None, 'anchor_2': None, 'branch_id': 10001, 'cost_center': 'SYN-CC-01', ...}, 10001)

tests\test_wave4d_pdf_and_ui_contracts.py:358: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'SYN-COA-HPP' (Beban Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'SYN-COA-INV' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave4d_pdf_and_ui_contracts.py", line 358, in test_paired_ghost_movement_hardening
    assert _is_paired_ghost_movement(c, mv_in, 10001) is False
AssertionError: assert True is False
 +  where True = _is_paired_ghost_movement(<core.db_adapter._SQLiteAdapter object at 0x00000197849CC5D0>, {'anchor_1': None, 'anchor_2': None, 'branch_id': 10001, 'cost_center': 'SYN-CC-01', ...}, 10001)
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave4d_pdf_and_ui_contracts.py: 276 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave4d_pdf_and_ui_contracts.py: 301 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave4d_pdf_and_ui_contracts.py::test_movement_voucher_pdf_all_5_types_and_location_resolution
FAILED tests/test_wave4d_pdf_and_ui_contracts.py::test_list_items_location_filter_and_branch_isolation
FAILED tests/test_wave4d_pdf_and_ui_contracts.py::test_list_stocktakes_jumlah_item_and_branch_isolation
FAILED tests/test_wave4d_pdf_and_ui_contracts.py::test_paired_ghost_movement_hardening
====================== 4 failed, 1651 warnings in 6.75s =======================
```

---

## 4. Output Mentah Penuh Pytest — Foto Sesudah (`py -m pytest tests/test_wave4d_pdf_and_ui_contracts.py -v`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 4 items

tests/test_wave4d_pdf_and_ui_contracts.py::test_movement_voucher_pdf_all_5_types_and_location_resolution PASSED [ 25%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_items_location_filter_and_branch_isolation PASSED [ 50%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_list_stocktakes_jumlah_item_and_branch_isolation PASSED [ 75%]
tests/test_wave4d_pdf_and_ui_contracts.py::test_paired_ghost_movement_hardening PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
tests/test_wave4d_pdf_and_ui_contracts.py: 276 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
tests/test_wave4d_pdf_and_ui_contracts.py: 300 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 4 passed, 1650 warnings in 7.51s =======================
```
