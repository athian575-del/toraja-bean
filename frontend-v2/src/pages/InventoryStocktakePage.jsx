import { getLocalDateStr, formatDate } from '../utils/date';
import { CurrencyInput } from '../components/ui';
// [FULL FROZEN FILE]
// [AI CONTEXT] ACTIVE DATABASE TABLES:
// Master Reference: inv_stocktakes (kode, tgl_stocktake, location_kode, status, keterangan)
// Transaction Lines: inv_stocktake_lines (inv_item_kode, lot_id, qty_fisik, keterangan)
import { useState, useEffect, useCallback } from 'react';
import { Card, DataTable, Button, Modal, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getStocktakes, createStocktake, finalizeStocktake, voidStocktake, getInventoryItems, getInventoryLocations, getStocktakeWorksheetPDF } from '../api/inventory';
import { INV_JENIS } from '../api/enums';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (d) => {
 *   if (!d) return '—';
 *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
 * };
 * ============================================================================== */

const today = () => getLocalDateStr();

// ─── Design tokens ──────────────────────────────────────────────────────────
const inputBase = [
  'w-full px-2.5 py-1.5 rounded-md text-sm',
  'bg-[var(--color-card)] border border-[var(--color-border)]',
  'text-[var(--color-text)] placeholder:text-[var(--color-disabled)]',
  'focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] focus:border-[var(--color-primary)]',
  'transition-all duration-150',
].join(' ');

const STATUS_COLORS = {
  DRAFT:     'bg-[var(--color-border)] text-[var(--color-muted)]',
  POSTED:    'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  FINALIZED: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  VOID:      'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
};

const emptyLine = () => ({ inv_item_kode: '', qty_fisik: '', keterangan: '' });

export default function InventoryStocktakePage() {
  const { toast } = useToast();
  const [rows, setRows]           = useState([]);
  const [items, setItems]         = useState([]);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading]     = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving]       = useState(false);
  const [finalizing, setFinalizing] = useState(null);
  const [confirmFinalize, setConfirmFinalize] = useState(null);
  const [voidTarget, setVoidTarget] = useState(null);
  const [voidReason, setVoidReason] = useState('');
  const [voiding, setVoiding] = useState(false);
  
  const [form, setForm] = useState({ tgl_stocktake: today(), location_kode: '', keterangan: '', lines: [emptyLine()] });

  const load = useCallback(() => {
    setLoading(true);
    // Load reference data silently once
    if (items.length === 0) getInventoryItems().then(its => setItems(Array.isArray(its) ? its : (its.data || []))).catch(() => {});
    if (locations.length === 0) getInventoryLocations().then(locs => setLocations(Array.isArray(locs) ? locs : (locs.data || []))).catch(() => {});
    
    getStocktakes()
      .then((ops) => setRows(Array.isArray(ops) ? ops : (ops.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat stock opname', 'error'))
      .finally(() => setLoading(false));
  }, [toast, items.length, locations.length]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  useEffect(() => {
    if (!modalOpen) return;
    const req = form.location_kode
      ? getInventoryItems({ location_kode: form.location_kode })
      : getInventoryItems();
    req
      .then((its) => setItems(Array.isArray(its) ? its : (its.data || [])))
      .catch(() => {});
  }, [modalOpen, form.location_kode]);

  const setLine = (idx, field, val) =>
    setForm((prev) => ({ ...prev, lines: prev.lines.map((l, i) => i === idx ? { ...l, [field]: val } : l) }));

  const addLine    = () => setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
  const removeLine = (idx) => setForm((p) => {
    if (p.lines.length <= 1) return p;
    return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
  });

  const handleSave = async () => {
    if (!form.location_kode) { toast('Lokasi gudang wajib dipilih', 'error'); return; }
    
    const invalid = form.lines.some((l) => !l.inv_item_kode || l.qty_fisik === '');
    if (invalid) { toast('Semua baris item dan kuantitas fisik harus diisi', 'error'); return; }

    // Uji 1: Blokir qty_fisik negatif
    const hasNegative = form.lines.some(l => parseFloat(l.qty_fisik) < 0);
    if (hasNegative) { toast('Kuantitas fisik tidak boleh bernilai negatif', 'error'); return; }
    
    setSaving(true);
    try {
      await createStocktake({
        tgl_stocktake: form.tgl_stocktake,
        location_kode: form.location_kode,
        keterangan: form.keterangan || null,
        lines: form.lines.map((l) => ({ 
          inv_item_kode: String(l.inv_item_kode), 
          qty_fisik: parseFloat(l.qty_fisik),
          keterangan: l.keterangan || undefined,
          location_kode: form.location_kode,
        })),
      });
      toast('Draft Stock Opname berhasil dibuat', 'success');
      setModalOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan stock opname', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleFinalize = async (row) => {
    setFinalizing(row.kode);
    try {
      await finalizeStocktake(row.kode);
      toast('Stock Opname berhasil difinalisasi, stok telah disesuaikan', 'success');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal finalisasi stock opname', 'error');
    } finally {
      setFinalizing(null);
    }
  };

  const handleVoid = async () => {
    if (!voidReason.trim()) {
      toast('Alasan pembatalan wajib diisi', 'error');
      return;
    }
    setVoiding(true);
    try {
      await voidStocktake(voidTarget.kode, { void_reason: voidReason.trim() });
      toast(`Stock Opname ${voidTarget.kode} berhasil dibatalkan (VOID)`, 'success');
      setVoidTarget(null);
      setVoidReason('');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan stock opname', 'error');
    } finally {
      setVoiding(false);
    }
  };

  const locMap = Object.fromEntries(locations.map((l) => [l.kode, l]));

  const columns = [
    { key: 'tgl_stocktake', label: 'Tanggal', width: '110px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(v)}</span> },
    { key: 'kode', label: 'No Dokumen', width: '150px', render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-primary)]">{v || '—'}</span> },
    { key: 'location_kode', label: 'Lokasi', width: '150px', render: (v) => <span className="text-xs font-medium">{locMap[v]?.nama || v || '—'}</span> },
    { key: 'jumlah_item', label: 'Jumlah Item', width: '110px', render: (v) => <span className="font-mono-num text-[var(--color-muted)]">{v ?? '—'}</span> },
    {
      key: 'status', label: 'Status', width: '110px',
      render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold tracking-wider uppercase ${STATUS_COLORS[v] || STATUS_COLORS.DRAFT}`}>{v || 'DRAFT'}</span>,
    },
    { key: 'keterangan', label: 'Catatan', render: (v) => <span className="text-sm text-[var(--color-muted)]">{v || '—'}</span> },
    {
      key: '_actions', label: '', width: '260px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end items-center w-full">
          <Button size="sm" variant="ghost" className="text-[var(--color-blue-dark)] hover:bg-[var(--color-blue-light)] mr-1"
            onClick={async () => {
              try { await getStocktakeWorksheetPDF(row.kode); }
              catch (e) { toast(e?.message || 'Gagal cetak worksheet', 'error'); }
            }}
          >📄 Cetak</Button>
          {row.status !== 'VOID' && (
            <Button size="sm" variant="ghost" className="text-[var(--color-red)] hover:bg-[var(--color-red-light)] mr-1"
              onClick={() => { setVoidTarget(row); setVoidReason(''); }}
            >Batal</Button>
          )}
          {row.status === 'DRAFT' && (
            finalizing === row.kode ? (
              <Button size="sm" variant="ghost" loading={true} className="text-[var(--color-green)]">Finalisasi</Button>
            ) : confirmFinalize === row.kode ? (
              <div className="flex gap-1 items-center fade-in">
                <button
                  className="text-xs font-semibold text-[var(--color-green-dark)] bg-[var(--color-green-light)] hover:bg-[var(--color-green-light)] px-2 py-1.5 rounded transition-colors whitespace-nowrap"
                  onClick={() => handleFinalize(row)}
                >Ya, Finalisasi</button>
                <button
                  className="text-xs font-semibold text-[var(--color-muted)] hover:text-[var(--color-text)] px-2 py-1.5 rounded transition-colors"
                  onClick={() => setConfirmFinalize(null)}
                >Batal</button>
              </div>
            ) : (
              <Button size="sm" variant="secondary" onClick={() => setConfirmFinalize(row.kode)} 
                className="text-xs border-[var(--color-green-light)] text-[var(--color-green-dark)] hover:bg-[var(--color-green-light)] hover:text-[var(--color-green-dark)]">
                Finalisasi
              </Button>
            )
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      {/* ── Header ── */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-black tracking-tight text-[var(--color-text)]">Stock Opname</h2>
          <p className="text-sm text-[var(--color-muted)] mt-1 font-medium">Penghitungan fisik, pencocokan, dan penyesuaian stok — INV-04</p>
        </div>
        <Button onClick={() => { setForm({ tgl_stocktake: today(), location_kode: '', keterangan: '', lines: [emptyLine()] }); setModalOpen(true); }} className="shadow-md hover:shadow-lg transition-shadow">
          <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4"/></svg>
          Buat Stock Opname
        </Button>
      </div>

      {/* ── Filter Bar (Placeholder/Status) ── */}
      <Card padding="none" className="border border-[var(--color-border)] shadow-sm overflow-hidden">
        <div className="flex items-center justify-end px-4 py-3 border-b border-[var(--color-border)] bg-[var(--color-bg)]">
          <span className="text-xs text-[var(--color-muted)] font-medium">
            {rows.length} dokumen stock opname ditemukan
          </span>
        </div>
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada data stock opname." />
      </Card>

      {/* ── Create Modal ── */}
      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)}
        title="Buat Draft Stock Opname" size="lg" closeOnBackdrop={false} closeOnEscape={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setModalOpen(false)}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={saving}>Simpan sebagai Draft</Button>
          </div>
        }
      >
        {/* Uji 22: fieldset disabled saat saving untuk mencegah double-submit */}
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-4">
          <div className="grid grid-cols-3 gap-3 border-b border-[var(--color-border)] pb-4">
            <div>
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Tanggal *</label>
              <input type="date" className={inputBase} value={form.tgl_stocktake}
                onChange={(e) => setForm((p) => ({ ...p, tgl_stocktake: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Lokasi Gudang *</label>
              <select className={inputBase} value={form.location_kode}
                onChange={(e) => setForm((p) => ({ ...p, location_kode: e.target.value }))}>
                <option value="">-- Pilih Lokasi --</option>
                {locations.filter(l => l.is_active !== 0).map((l) => <option key={l.kode} value={l.kode}>{l.nama}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Catatan</label>
              <input type="text" className={inputBase} value={form.keterangan} placeholder="Opsional"
                onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <div>
                <span className="text-sm font-semibold text-[var(--color-text)]">Hasil Perhitungan Fisik Item</span>
                <span className="ml-2 text-[11px] font-medium text-[var(--color-primary)] bg-[var(--color-primary-light)] px-2 py-0.5 rounded">
                  Item JASA otomatis disaring • Kalkulasi selisih otomatis
                </span>
              </div>
              <Button size="sm" variant="secondary" onClick={addLine}>+ Tambah Baris</Button>
            </div>
            <div className="overflow-x-auto rounded border border-[var(--color-border)]">
              <table className="w-full text-sm">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold">
                  <tr>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item <span className="text-[var(--color-error)]">*</span></th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 130 }}>Stok Sistem</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 140 }}>Qty Fisik <span className="text-[var(--color-error)]">*</span></th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 130 }}>Selisih (+/-)</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Catatan Baris</th>
                    <th className="px-2 py-2 border-b border-[var(--color-border)]" style={{ width: 40 }}></th>
                  </tr>
                </thead>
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
          </div>
        </div>
        </fieldset>
      </Modal>

      {/* ── Void Modal ── */}
      <Modal
        isOpen={!!voidTarget}
        onClose={() => { if (!voiding) setVoidTarget(null); }}
        title={`Batalkan Stock Opname ${voidTarget?.kode || ''}`}
        size="sm"
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setVoidTarget(null)} disabled={voiding}>Kembali</Button>
            <Button variant="danger" onClick={handleVoid} loading={voiding} disabled={voiding}>Konfirmasi Batal</Button>
          </div>
        }
      >
        <div className="space-y-3">
          <p className="text-sm text-[var(--color-text)]">
            {voidTarget?.status === 'DRAFT'
              ? 'Apakah Anda yakin ingin membatalkan draft stock opname ini?'
              : 'Peringatan: Membatalkan stock opname yang sudah diposting akan membalikkan seluruh penyesuaian stok dan membatalkan jurnal penyesuaian GL terkait.'}
          </p>
          <div>
            <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Alasan Pembatalan *</label>
            <input
              type="text"
              className={inputBase}
              placeholder="Masukkan alasan pembatalan..."
              value={voidReason}
              onChange={(e) => setVoidReason(e.target.value)}
            />
          </div>
        </div>
      </Modal>
    </div>
  );
}
