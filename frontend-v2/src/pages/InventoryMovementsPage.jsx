import { getLocalDateStr, formatDate } from '../utils/date';
import { CurrencyInput } from '../components/ui';
// [FULL FROZEN FILE]
// [AI CONTEXT] ACTIVE DATABASE TABLES:
// Master Reference: inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, keterangan, location_kode, link_01)
// Transaction Lines: inv_movement_lines (inv_item_kode, qty, harga_satuan, no_lot, expired_date, keterangan)
import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { Card, DataTable, Button, Modal, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getInventoryMovements, createInventoryMovement, getInventoryItems, getInventoryLocations, voidInventoryMovement, previewMovementVoucher, printMovementVoucher } from '../api/inventory';
import { getProjects } from '../api/project';
import { useUnsaved } from '../context/UnsavedContext';
import { TX, INV_JENIS } from '../api/enums';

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

const JENIS_OPTIONS = [
  { value: 'IN',       label: 'Barang Masuk',   cls: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' },
  { value: 'OUT',      label: 'Barang Keluar',  cls: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]' },
  { value: 'ADJ+',     label: 'Adjust Masuk',   cls: 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]' },
  { value: 'ADJ-',     label: 'Adjust Keluar',  cls: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]' },
  { value: 'TRANSFER', label: 'Transfer Gudang', cls: 'bg-[var(--color-primary-light)] text-[var(--color-primary-dark)]' },
];

const JENIS_MAP = Object.fromEntries(JENIS_OPTIONS.map((j) => [j.value, j]));

const STATUS_COLORS = {
  POSTED: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  VOID: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
};

const emptyLine = () => ({ inv_item_kode: '', qty: '', harga_satuan: '', no_lot: '', expired_date: '', keterangan: '' });

const createInitialForm = () => ({
  tgl_transaksi: today(), jenis: 'IN', location_kode: '', target_location_kode: '', cost_center: '', target_cost_center: '',
  keterangan: '', no_referensi: '', lines: [emptyLine()]
});

export default function InventoryMovementsPage() {
  const { toast } = useToast();
  const [rows, setRows]           = useState([]);
  const [items, setItems]         = useState([]);
  const [locations, setLocations] = useState([]);
  const [projects, setProjects]   = useState([]);
  const [loading, setLoading]     = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving]       = useState(false);
  const [voiding, setVoiding]     = useState(null);
  const [voidModalOpen, setVoidModalOpen] = useState(false);
  const [voidRow, setVoidRow]     = useState(null);
  const [voidReason, setVoidReason] = useState('');
  
  const [printOpen, setPrintOpen] = useState(false);
  const [printData, setPrintData] = useState(null);
  const [printing, setPrinting] = useState(false);

  const [fromDate, setFromDate]   = useState('');
  const [toDate, setToDate]       = useState('');
  const [jenisFilter, setJenisFilter] = useState('');

  const [form, setForm] = useState(createInitialForm);
  const { isDirty, setIsDirty } = useUnsaved();

  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (modalOpen) {
        setIsDirty(JSON.stringify(form) !== JSON.stringify(createInitialForm()));
      } else {
        setIsDirty(false);
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, [form, modalOpen, setIsDirty]);

  const load = useCallback(() => {
    setLoading(true);
    const params = {};
    if (fromDate) params.from = fromDate;
    if (toDate)   params.to   = toDate;
    if (jenisFilter) params.jenis = jenisFilter;
    
    // Load reference data once
    if (items.length === 0) getInventoryItems().then(r => setItems(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
    if (locations.length === 0) getInventoryLocations().then(r => setLocations(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
    if (projects.length === 0) getProjects().then(r => setProjects(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
    
    getInventoryMovements(params)
      .then((mvs) => setRows(Array.isArray(mvs) ? mvs : (mvs.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat mutasi', 'error'))
      .finally(() => setLoading(false));
  }, [fromDate, toDate, jenisFilter, toast, items.length, locations.length, projects.length]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const setLine = (idx, field, val) =>
    setForm((prev) => ({ ...prev, lines: prev.lines.map((l, i) => i === idx ? { ...l, [field]: val } : l) }));

  const addLine = () => setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
  const removeLine = (idx) => setForm((p) => {
    if (p.lines.length <= 1) return p;
    return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
  });

  const openCreate = () => {
    setForm(createInitialForm());
    setModalOpen(true);
  };

  const handleSave = async () => {
    if (!form.location_kode) { toast('Lokasi gudang asal wajib dipilih', 'error'); return; }
    if (form.jenis === 'TRANSFER' && !form.target_location_kode) { toast('Lokasi gudang tujuan wajib dipilih untuk transfer', 'error'); return; }
    if (form.jenis === 'TRANSFER' && form.target_location_kode === form.location_kode) { toast('Lokasi gudang asal dan tujuan tidak boleh sama', 'error'); return; }
    
    const isMasuk = ['IN', 'ADJ+'].includes(form.jenis);
    const invalid = form.lines.some((l) => !l.inv_item_kode || !l.qty || parseFloat(l.qty) <= 0 || (isMasuk && (!l.harga_satuan || parseFloat(l.harga_satuan) < 0)));
    
    if (invalid) { 
      toast(isMasuk ? 'Semua baris wajib diisi (termasuk harga satuan untuk barang masuk)' : 'Item dan qty wajib diisi', 'error'); 
      return; 
    }
    
    setSaving(true);
    try {
      await createInventoryMovement({
        tgl_transaksi: form.tgl_transaksi,
        jenis: form.jenis,
        location_kode: form.location_kode,
        target_location_kode: form.target_location_kode || null,
        cost_center: form.cost_center || null,
        target_cost_center: form.target_cost_center || null,
        keterangan: form.keterangan || null,
        ref_dokumen: form.no_referensi || null,
        lines: form.lines.map(l => ({
          inv_item_kode: String(l.inv_item_kode),
          qty: parseFloat(l.qty),
          harga_satuan: l.harga_satuan ? parseFloat(l.harga_satuan) : undefined,
          no_lot: l.no_lot || undefined,
          expired_date: l.expired_date || undefined,
          keterangan: l.keterangan || undefined,
        }))
      });
      toast('Mutasi berhasil dicatat', 'success');
      setModalOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan mutasi', 'error');
    } finally {
      setSaving(false);
    }
  };

  const openVoidModal = (row) => {
    setVoidRow(row);
    setVoidReason('');
    setVoidModalOpen(true);
  };

  const handleVoidConfirm = async () => {
    if (!voidReason.trim()) { toast('Alasan pembatalan wajib diisi', 'error'); return; }
    setVoiding(voidRow.kode);
    setVoidModalOpen(false);
    try {
      await voidInventoryMovement(voidRow.kode, { void_reason: voidReason });
      toast('Mutasi berhasil dibatalkan', 'success');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan mutasi', 'error');
    } finally {
      setVoiding(null);
    }
  };

  const locMap = Object.fromEntries(locations.map((l) => [l.kode, l]));

  const columns = [
    { key: 'tgl_transaksi', label: 'Tanggal', width: '110px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(v)}</span> },
    { key: 'kode', label: 'No. Mutasi', width: '130px', render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-primary)]">{v || '—'}</span> },
    { key: 'ref_dokumen', label: 'No. Ref', width: '130px', render: (v) => <span className="font-mono-num text-xs">{v || '—'}</span> },
    { key: 'location_kode', label: 'Lokasi', width: '140px', render: (v) => <span className="text-xs font-medium">{locMap[v]?.nama || v || '—'}</span> },
    {
      key: 'jenis', label: 'Jenis', width: '120px',
      render: (v) => {
        const j = JENIS_MAP[v] || { label: v, cls: 'bg-[var(--color-border)] text-[var(--color-muted)]' };
        return <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${j.cls}`}>{j.label}</span>;
      },
    },
    {
      key: 'status', label: 'Status', width: '90px',
      render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold tracking-wider ${STATUS_COLORS[v] || ''}`}>{v}</span>,
    },
    {
      key: 'keterangan', label: 'Keterangan & Proyek',
      render: (v, row) => (
        <div className="flex items-center gap-1.5 flex-wrap">
          {row.cost_center && (
            <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-bold bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]">
              🏗️ {row.cost_center}
            </span>
          )}
          <span className="text-sm text-[var(--color-muted)]">{v || '—'}</span>
        </div>
      ),
    },
    {
      key: '_actions', label: '', width: '150px',
      render: (_, row) => {
        const isProjectReturn = Boolean(row.ref_dokumen && String(row.ref_dokumen).startsWith('RETURN-'));
        return (
          <div className="flex gap-1 justify-end">
            <Button size="sm" variant="ghost" onClick={() => { setPrintData(row); setPrintOpen(true); }} className="text-[var(--color-blue-dark)] hover:bg-[var(--color-blue-light)]">📄 Cetak</Button>
            {isProjectReturn ? (
              <Link
                to="/inventory/project-returns"
                className="inline-flex items-center px-2 py-1 rounded text-xs font-medium text-[var(--color-primary)] hover:bg-[var(--color-primary-light)]"
              >
                ↩ Retur Proyek
              </Link>
            ) : (
              row.status === TX.POSTED && (
                <Button size="sm" variant="ghost" onClick={() => openVoidModal(row)} loading={voiding === row.kode}
                  className="text-[var(--color-red)] hover:bg-[var(--color-red-light)] hover:text-[var(--color-red-dark)]">Batalkan</Button>
              )
            )}
          </div>
        );
      },
    },
  ];

  const isMasuk = ['IN', 'ADJ+'].includes(form.jenis);

  return (
    <div className="space-y-5">
      {/* ── Header ── */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-black tracking-tight text-[var(--color-text)]">Mutasi Barang</h2>
          <p className="text-sm text-[var(--color-muted)] mt-1 font-medium">Riwayat pergerakan stok: penerimaan, pengeluaran, penyesuaian — INV-03</p>
        </div>
        <Button onClick={openCreate} className="shadow-md hover:shadow-lg transition-shadow">
          <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4"/></svg>
          Catat Mutasi
        </Button>
      </div>

      {/* ── Filter Bar ── */}
      <Card padding="none" className="border border-[var(--color-border)] shadow-sm overflow-hidden">
        <div className="flex items-center gap-3 px-4 py-3 border-b border-[var(--color-border)] flex-wrap bg-[var(--color-bg)]">
          <div className="flex items-center gap-2">
            <label className="text-xs font-semibold text-[var(--color-muted)]">Periode:</label>
            <input type="date" className={inputBase} style={{ width: 140 }} value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
            <span className="text-[var(--color-muted)]">-</span>
            <input type="date" className={inputBase} style={{ width: 140 }} value={toDate} onChange={(e) => setToDate(e.target.value)} />
          </div>
          <div className="flex items-center gap-2 ml-4">
            <label className="text-xs font-semibold text-[var(--color-muted)]">Jenis:</label>
            <select className={inputBase} style={{ width: 160 }} value={jenisFilter} onChange={(e) => setJenisFilter(e.target.value)}>
              <option value="">Semua Jenis</option>
              {JENIS_OPTIONS.map((j) => <option key={j.value} value={j.value}>{j.label}</option>)}
            </select>
          </div>
          {(fromDate || toDate || jenisFilter) && (
            <Button variant="ghost" size="sm" onClick={() => { setFromDate(''); setToDate(''); setJenisFilter(''); }}>Reset Filter</Button>
          )}
          <span className="text-xs text-[var(--color-muted)] ml-auto font-medium">
            {rows.length} mutasi ditemukan
          </span>
        </div>
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada data mutasi barang pada periode ini." />
      </Card>

      {/* ── Modal Cetak ── */}
      <Modal isOpen={printOpen} onClose={() => setPrintOpen(false)} title="Cetak Surat Jalan / Bukti Mutasi" size="sm"
        footer={
          <div className="flex justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setPrintOpen(false)}>Batal</Button>
            <Button 
              variant="secondary"
              onClick={async () => {
                if (!printData) return;
                setPrinting(true);
                try { await previewMovementVoucher(printData.kode); }
                catch (e) { toast(e?.message || 'Gagal preview', 'error'); }
                finally { setPrinting(false); }
              }} 
              disabled={printing}
            >
              Lihat PDF
            </Button>
            <Button 
              variant="primary"
              onClick={async () => {
                if (!printData) return;
                setPrinting(true);
                try {
                  await printMovementVoucher(printData.kode);
                  toast('Mencetak dokumen...', 'success');
                  setPrintOpen(false);
                  load();
                } catch (e) { toast(e?.message || 'Gagal cetak', 'error'); }
                finally { setPrinting(false); }
              }} 
              loading={printing} disabled={printing}
            >
              Cetak Resmi
            </Button>
          </div>
        }
      >
        <fieldset disabled={printing} className="border-none p-0 m-0 w-full">
          <div className="space-y-3">
            <p className="text-sm text-[var(--color-muted)] mb-2">Cetak bukti mutasi (Surat Jalan / Receiving Note) untuk keperluan tanda terima fisik.</p>
            <p className="text-xs text-[var(--color-muted)]">Identitas pencetak dicatat otomatis dari sesi login aktif.</p>
          </div>
        </fieldset>
      </Modal>

      {/* ── Create Modal ── */}
      <Modal isOpen={modalOpen} onClose={() => {
          if (isDirty && !window.confirm("Ada perubahan yang belum disimpan. Yakin ingin menutup?")) return;
          setModalOpen(false);
        }}
        title="Catat Mutasi Barang" size="lg" closeOnBackdrop={false} closeOnEscape={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => {
              if (isDirty && !window.confirm("Ada perubahan yang belum disimpan. Yakin ingin menutup?")) return;
              setModalOpen(false);
            }}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={saving}>Simpan & Posting</Button>
          </div>
        }
      >
        {/* Uji 22: fieldset disabled saat saving untuk mencegah double-submit */}
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 border-b border-[var(--color-border)] pb-4">
            <div>
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Tanggal Transaksi <span className="text-[var(--color-error)]">*</span></label>
              <input type="date" className={inputBase} value={form.tgl_transaksi}
                onChange={(e) => setForm((p) => ({ ...p, tgl_transaksi: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Lokasi Gudang Asal <span className="text-[var(--color-error)]">*</span></label>
              <select className={inputBase} value={form.location_kode}
                onChange={(e) => setForm((p) => ({ ...p, location_kode: e.target.value }))}>
                <option value="">-- Pilih Lokasi --</option>
                {locations.filter(l => l.is_active !== 0).map((l) => <option key={l.kode} value={l.kode}>{l.nama}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Jenis Mutasi <span className="text-[var(--color-error)]">*</span></label>
              <select className={inputBase} value={form.jenis}
                onChange={(e) => setForm((p) => ({ ...p, jenis: e.target.value }))}>
                {JENIS_OPTIONS.map((j) => <option key={j.value} value={j.value}>{j.label}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">No. Ref Dokumen</label>
              <input type="text" className={inputBase} value={form.no_referensi} placeholder="opsional"
                onChange={(e) => setForm((p) => ({ ...p, no_referensi: e.target.value }))} />
            </div>
            {form.jenis === 'ADJ+' && (
              <div className="col-span-2 md:col-span-4 rounded-md px-3 py-2 text-xs bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-blue-200">
                <strong>Adjust Masuk:</strong> Hanya untuk temuan kelebihan fisik stok nyata (dicatat ke Pendapatan Lain-lain). Untuk membatalkan Adjust Keluar yang salah input, gunakan tombol <strong>Batalkan (Void)</strong> pada daftar mutasi.
              </div>
            )}
            {form.jenis === 'ADJ-' && (
              <div className="col-span-2 md:col-span-4 rounded-md px-3 py-2 text-xs bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-amber-200">
                <strong>Adjust Keluar:</strong> Mencatat barang rusak, susut, atau hilang ke Akun Beban Selisih Persediaan (terpisah dari HPP reguler).
              </div>
            )}
            {form.jenis === 'TRANSFER' && (
              <div className="col-span-2">
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Lokasi Gudang Tujuan <span className="text-[var(--color-error)]">*</span></label>
                <select className={inputBase} value={form.target_location_kode}
                  onChange={(e) => setForm((p) => ({ ...p, target_location_kode: e.target.value }))}>
                  <option value="">-- Pilih Lokasi Tujuan --</option>
                  {locations.filter(l => l.is_active !== 0 && l.kode !== form.location_kode).map((l) => <option key={l.kode} value={l.kode}>{l.nama}</option>)}
                </select>
              </div>
            )}
            {form.jenis === 'OUT' && (
              <div className="col-span-2">
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Proyek Tujuan (Cost Center)
                </label>
                <select
                  className={inputBase}
                  value={form.cost_center || ''}
                  onChange={(e) => setForm((p) => ({ ...p, cost_center: e.target.value }))}
                >
                  <option value="">-- Pemakaian Umum (Tanpa Beban Proyek) --</option>
                  {projects.map((p) => (
                    <option key={p.kode} value={p.kode}>
                      {p.kode} - {p.nama}
                    </option>
                  ))}
                </select>
                {form.cost_center ? (
                  <p className="text-[11px] text-[var(--color-emerald)] mt-1 font-medium">
                    ⚡ Otomatis dibebankan ke HPP Proyek ({form.cost_center})
                  </p>
                ) : (
                  <p className="text-[11px] text-[var(--color-muted)] mt-1">
                    Didebet ke Beban HPP Umum Workshop/Gudang
                  </p>
                )}
              </div>
            )}
            <div className={['TRANSFER', 'OUT'].includes(form.jenis) ? 'col-span-2' : 'col-span-4'}>
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Keterangan Tambahan</label>
              <input type="text" className={inputBase} value={form.keterangan} placeholder="Catatan mutasi..."
                onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <div>
                <span className="text-sm font-semibold text-[var(--color-text)]">Daftar Item Fisik</span>
                <span className="ml-2 text-[11px] font-medium text-[var(--color-primary)] bg-[var(--color-primary-light)] px-2 py-0.5 rounded">
                  Item JASA otomatis disaring (Poka-Yoke)
                </span>
              </div>
              <Button size="sm" variant="secondary" onClick={addLine}>+ Tambah Baris</Button>
            </div>
            <div className="overflow-x-auto rounded border border-[var(--color-border)]">
              <table className="w-full text-sm">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold">
                  <tr>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item <span className="text-[var(--color-error)]">*</span></th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 100 }}>Qty <span className="text-[var(--color-error)]">*</span></th>
                    {isMasuk && (
                      <>
                        <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 140 }}>Harga Satuan (Rp) *</th>
                        <th className="px-3 py-2 border-b border-[var(--color-border)] text-left" style={{ width: 130 }}>No. Lot / Batch</th>
                        <th className="px-3 py-2 border-b border-[var(--color-border)] text-left" style={{ width: 130 }}>Expired Date</th>
                      </>
                    )}
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Keterangan</th>
                    <th className="px-2 py-2 border-b border-[var(--color-border)]" style={{ width: 40 }}></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {form.lines.map((line, idx) => {
                    const selItem = items.find((i) => String(i.kode) === String(line.inv_item_kode));
                    return (
                      <tr key={idx} className="hover:bg-[var(--color-bg)] transition-colors">
                        <td className="px-2 py-2">
                          <SearchableSelect 
                            value={line.inv_item_kode || ''}
                            onChange={(val) => setLine(idx, 'inv_item_kode', val)}
                            options={items
                              .filter(i => i.is_active !== 0 && i.jenis !== INV_JENIS.JASA)
                              .map(i => ({ value: String(i.kode), label: `${i.kode} - ${i.nama} (${i.stok_qty ?? 0} ${i.satuan || ''})` }))}
                            placeholder="-- Pilih Item Fisik --"
                          />
                        </td>
                        <td className="px-2 py-2 relative">
                          <CurrencyInput  min="0" step="any" className={`${inputBase} text-right font-mono-num pr-8`}
                            value={line.qty} placeholder="0"
                            onChange={(e) => setLine(idx, 'qty', e.target.value)} />
                          {selItem?.satuan && <span className="absolute right-4 top-1/2 -translate-y-1/2 text-[10px] text-[var(--color-muted)]">{selItem.satuan}</span>}
                        </td>
                        {isMasuk && (
                          <>
                            <td className="px-2 py-2">
                              <CurrencyInput  min="0" step="1" className={`${inputBase} text-right font-mono-num`}
                                value={line.harga_satuan} placeholder="0"
                                onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)} />
                            </td>
                            <td className="px-2 py-2">
                              <input type="text" className={inputBase} placeholder="LOT default"
                                value={line.no_lot || ''}
                                onChange={(e) => setLine(idx, 'no_lot', e.target.value)} />
                            </td>
                            <td className="px-2 py-2">
                              <input type="date" className={inputBase}
                                value={line.expired_date || ''}
                                onChange={(e) => setLine(idx, 'expired_date', e.target.value)} />
                            </td>
                          </>
                        )}
                        <td className="px-2 py-2">
                          <input type="text" className={inputBase} placeholder="Catatan baris..."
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
            {isMasuk && (
              <p className="text-[10px] text-[var(--color-muted)] mt-2 italic font-medium">
                * Harga satuan diperlukan untuk menghitung nilai penambahan aset persediaan (WA diupdate otomatis). No. Lot default dibuat jika kosong.
              </p>
            )}
          </div>
        </div>
        </fieldset>
      </Modal>

      {/* ── Void Confirmation Modal ── */}
      <Modal isOpen={voidModalOpen} onClose={() => setVoidModalOpen(false)}
        title="Konfirmasi Pembatalan" size="sm" closeOnBackdrop={false} closeOnEscape={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setVoidModalOpen(false)}>Kembali</Button>
            <Button onClick={handleVoidConfirm} className="bg-[var(--color-red)] text-white hover:bg-[var(--color-red-dark)]">Ya, Batalkan Mutasi</Button>
          </div>
        }
      >
        <div className="space-y-4">
          <p className="text-sm text-[var(--color-text)]">
            Anda akan membatalkan mutasi <span className="font-mono-num font-bold">{voidRow?.kode}</span>. Aksi ini akan mengembalikan stok ke posisi semula secara permanen.
          </p>
          <div>
            <label className="block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider">Alasan Pembatalan <span className="text-[var(--color-error)]">*</span></label>
            <input type="text" className={inputBase} value={voidReason} placeholder="Harap masukkan alasan..."
              onChange={(e) => setVoidReason(e.target.value)} autoFocus />
          </div>
        </div>
      </Modal>
    </div>
  );
}
