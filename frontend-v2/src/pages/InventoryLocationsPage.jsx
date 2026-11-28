// [AI CONTEXT] ACTIVE DATABASE TABLES:
// Master Reference: inv_locations (id, kode, nama, jenis_lokasi, keterangan, is_active, version, branch_id)
import { useState, useEffect, useCallback, useRef } from 'react';
import { Card, DataTable, Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getInventoryLocations, createInventoryLocation, updateInventoryLocation, deleteInventoryLocation } from '../api/inventory';

// ─── Design tokens ──────────────────────────────────────────────────────────
const inputBase = [
  'w-full px-3 py-2 rounded-md text-sm font-medium',
  'bg-transparent border border-[var(--color-border)]',
  'text-[var(--color-text)] placeholder:text-[var(--color-disabled)]',
  'focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] focus:border-[var(--color-primary)] focus:bg-[var(--color-bg)]',
  'transition-all duration-150',
].join(' ');

const labelClass = 'block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider';
const sectionTitle = 'text-sm font-bold text-[var(--color-primary)] mb-3 border-b border-[var(--color-border)] pb-2';

const JENIS_LOKASI_OPTIONS = [
  { value: 'GUDANG_UTAMA', label: 'Gudang Utama / Pusat' },
  { value: 'GUDANG_PROYEK', label: 'Gudang Proyek / Lapangan' },
  { value: 'GUDANG_TRANSIT', label: 'Gudang Transit / Titip' },
  { value: 'WORKSHOP', label: 'Workshop / Bengkel Kerja' },
  { value: 'TOKO_OUTLET', label: 'Toko / Outlet Penjualan' },
];

const INITIAL_FORM = {
  id: null,
  kode: '',
  nama: '',
  jenis_lokasi: 'GUDANG_UTAMA',
  keterangan: '',
  is_active: 1,
};

function ViewField({ label, value, mono = false }) {
  return (
    <div>
      <p className={labelClass}>{label}</p>
      <p className={`text-sm font-medium text-[var(--color-foreground)] ${mono ? 'font-mono-num' : ''}`}>
        {value || '—'}
      </p>
    </div>
  );
}

// ── View Panel ────────────────────────────────────────────────────────────────
function ViewPanel({ row, onEdit, onDelete, deleting }) {
  const [confirmDelete, setConfirmDelete] = useState(false);
  const jenisLabel = JENIS_LOKASI_OPTIONS.find(j => j.value === row.jenis_lokasi)?.label || row.jenis_lokasi || 'Gudang Utama';

  return (
    <div className="flex flex-col h-full fade-in p-5">
      <div className="flex items-start justify-between mb-6">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h3 className="text-xl font-extrabold text-[var(--color-foreground)] leading-none">{row.nama}</h3>
            {row.is_active === 0 && (
              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-[var(--color-red-light)] text-[var(--color-red)]">
                NON-AKTIF
              </span>
            )}
          </div>
          <p className="text-sm font-medium text-[var(--color-muted)] font-mono-num">{row.kode}</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" onClick={onEdit}>Edit</Button>
          {confirmDelete ? (
            <div className="flex gap-1 items-center fade-in">
              <button
                className="text-xs font-semibold text-[var(--color-red)] bg-[var(--color-red-light)] hover:bg-red-100 px-2 py-1.5 rounded transition-colors"
                onClick={onDelete} disabled={deleting}
              >
                {deleting ? '…' : 'Ya, Hapus'}
              </button>
              <button
                className="text-xs font-semibold text-[var(--color-muted)] hover:text-[var(--color-text)] px-2 py-1.5 rounded transition-colors"
                onClick={() => setConfirmDelete(false)} disabled={deleting}
              >Batal</button>
            </div>
          ) : (
            <Button variant="ghost" size="sm" onClick={() => setConfirmDelete(true)} className="text-[var(--color-red)] hover:bg-[var(--color-red-light)]">Hapus</Button>
          )}
        </div>
      </div>

      <div className="space-y-6 flex-1 overflow-y-auto custom-scrollbar pr-2">
        <div>
          <p className={sectionTitle}>Informasi Gudang & Lokasi</p>
          <div className="grid grid-cols-1 gap-y-4">
            <ViewField label="Nama Lokasi / Gudang" value={row.nama} />
            <ViewField label="Jenis Lokasi" value={jenisLabel} />
            <ViewField label="Alamat / Keterangan" value={row.keterangan} />
          </div>
        </div>

        <div>
          <p className={sectionTitle}>Status & Parameter Sistem</p>
          <div className="grid grid-cols-1 gap-y-4">
            <ViewField label="Kode Identifikasi" value={row.kode} mono />
            <ViewField label="Status Operasional" value={row.is_active !== 0 ? 'Aktif Digunakan' : 'Non-Aktif'} />
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Edit Panel ────────────────────────────────────────────────────────────────
function EditPanel({ form, setForm, onSave, onCancel, saving }) {
  return (
    <div className="flex flex-col h-full fade-in p-5">
      <div className="flex items-center justify-between mb-6">
        <div>
          <p className="text-xs font-bold text-[var(--color-primary)] uppercase tracking-wider">
            {form.id ? 'Mode Edit Gudang' : 'Gudang Baru'}
          </p>
          <h3 className="text-lg font-extrabold text-[var(--color-foreground)]">
            {form.kode ? `${form.kode} — ${form.nama || 'Tanpa Nama'}` : 'Tambah Lokasi Gudang'}
          </h3>
        </div>
        <div className="flex gap-2">
          <Button variant="ghost" size="sm" onClick={onCancel}>Batal</Button>
          <Button size="sm" onClick={onSave} loading={saving} disabled={saving} className="min-w-[120px]">
            {form.id ? 'Simpan Perubahan' : 'Tambahkan'}
          </Button>
        </div>
      </div>

      <div className="space-y-6 flex-1 overflow-y-auto custom-scrollbar pr-2 pb-8">
        <div>
          <p className={sectionTitle}>Informasi Utama</p>
          <div className="space-y-4">
            <div>
              <label className={labelClass}>Nama Gudang / Lokasi <span className="text-red-500">*</span></label>
              <input 
                type="text" 
                className={inputBase} 
                value={form.nama} 
                placeholder="Contoh: GUDANG UTAMA / GUDANG SITE A"
                onChange={(e) => setForm(p => ({ ...p, nama: e.target.value.toUpperCase() }))} 
              />
            </div>

            <div>
              <label className={labelClass}>Kode Lokasi (Opsional / Otomatis)</label>
              <input 
                type="text" 
                className={inputBase} 
                value={form.kode} 
                placeholder="Kosongkan untuk penomoran otomatis sistem (LOC-xxx)"
                onChange={(e) => setForm(p => ({ ...p, kode: e.target.value.toUpperCase() }))} 
              />
            </div>

            <div>
              <label className={labelClass}>Kategori / Jenis Lokasi</label>
              <select 
                className={inputBase} 
                value={form.jenis_lokasi}
                onChange={(e) => setForm(p => ({ ...p, jenis_lokasi: e.target.value }))}
              >
                {JENIS_LOKASI_OPTIONS.map(opt => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            <div>
              <label className={labelClass}>Keterangan / Alamat Lokasi</label>
              <textarea 
                rows={3}
                className={inputBase} 
                value={form.keterangan || ''} 
                placeholder="Contoh: Jl. Industri Raya No. 4, Blok C (Penanggung Jawab: Pak Budi)"
                onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))} 
              />
            </div>

            <div>
              <label className={labelClass}>Status Operasional</label>
              <select 
                className={inputBase} 
                value={form.is_active}
                onChange={(e) => setForm(p => ({ ...p, is_active: parseInt(e.target.value, 10) }))}
              >
                <option value={1}>Aktif (Bisa dipilih untuk transaksi)</option>
                <option value={0}>Non-Aktif (Diarsipkan)</option>
              </select>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────
export default function InventoryLocationsPage() {
  const { toast } = useToast();
  const [rows, setRows]           = useState([]);
  const [loading, setLoading]     = useState(true);
  const [saving, setSaving]       = useState(false);
  const [deleting, setDeleting]   = useState(false);
  const [search, setSearch]       = useState('');
  
  // Split Layout State: panelMode ('view', 'edit', 'add') and selectedRow
  const [panelMode, setPanelMode] = useState(null);
  const [selectedRow, setSelectedRow] = useState(null);
  const selectedRowRef = useRef(null);
  // Sinkronisasi ref setiap kali selectedRow berubah agar load() tidak memerlukan selectedRow dalam dependency
  useEffect(() => { selectedRowRef.current = selectedRow; }, [selectedRow]);
  const [form, setForm]           = useState(INITIAL_FORM);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const r = await getInventoryLocations();
      const data = Array.isArray(r) ? r : (r.data || []);
      setRows(data);
      
      // Refresh selected row via ref — tidak memicu infinite loop saat baris dipilih
      const current = selectedRowRef.current;
      if (current) {
        const updatedRow = data.find(c => c.id === current.id || c.kode === current.kode);
        if (updatedRow) setSelectedRow(updatedRow);
        else setPanelMode(null);
      }
    } catch (e) {
      toast(e?.message || 'Gagal memuat daftar gudang', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]); // selectedRow dihapus dari deps untuk mencegah rolling / infinite re-render loop

  useEffect(() => {
    // ARCHIVED: load();
    const timer = window.setTimeout(() => {
      load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const filtered = rows.filter((r) => {
    const q = search.toLowerCase();
    return !q || r.nama?.toLowerCase().includes(q) || r.kode?.toLowerCase().includes(q) || r.keterangan?.toLowerCase().includes(q);
  });

  const handleSelectRow = (row) => {
    setSelectedRow(row);
    setPanelMode('view');
  };

  const openAdd = () => {
    setSelectedRow(null);
    setForm(INITIAL_FORM);
    setPanelMode('add');
  };

  const openEdit = () => {
    if (!selectedRow) return;
    setForm({ 
      id: selectedRow.id,
      kode: selectedRow.kode || '',
      nama: selectedRow.nama || '', 
      jenis_lokasi: selectedRow.jenis_lokasi || 'GUDANG_UTAMA',
      keterangan: selectedRow.keterangan || '',
      is_active: selectedRow.is_active ?? 1,
    });
    setPanelMode('edit');
  };

  const handleSave = async () => {
    if (!form.nama.trim()) { 
      toast('Nama gudang/lokasi wajib diisi', 'error'); 
      return; 
    }
    setSaving(true);
    try {
      const payload = {
        kode: form.kode ? form.kode.trim() : undefined,
        nama: form.nama.trim(),
        jenis_lokasi: form.jenis_lokasi,
        keterangan: form.keterangan ? form.keterangan.trim() : '',
        is_active: form.is_active,
      };

      if (form.id) {
        await updateInventoryLocation(form.id, payload);
        toast('Lokasi gudang berhasil diperbarui', 'success');
      } else {
        await createInventoryLocation(payload);
        toast('Lokasi gudang baru berhasil ditambahkan', 'success');
      }
      
      await load();
      setPanelMode(null);
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan lokasi gudang', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedRow) return;
    setDeleting(true);
    try {
      await deleteInventoryLocation(selectedRow.id);
      toast('Lokasi gudang berhasil dinonaktifkan', 'success');
      setSelectedRow(null);
      setPanelMode(null);
      await load();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus lokasi gudang', 'error');
    } finally {
      setDeleting(false);
    }
  };

  const columns = [
    { 
      key: 'kode', 
      label: 'Kode', 
      width: '110px', 
      render: (v) => <span className="font-mono-num text-xs text-[var(--color-muted)]">{v || '—'}</span> 
    },
    { 
      key: 'nama', 
      label: 'Nama Lokasi / Gudang', 
      render: (v, row) => (
        <div>
          <span className="font-bold text-[var(--color-text)]">{v}</span>
          {row.keterangan && (
            <p className="text-xs text-[var(--color-muted)] truncate max-w-xs">{row.keterangan}</p>
          )}
        </div>
      ) 
    },
    {
      key: 'jenis_lokasi',
      label: 'Jenis',
      width: '150px',
      render: (v) => {
        const item = JENIS_LOKASI_OPTIONS.find(j => j.value === v);
        return <span className="text-xs text-[var(--color-muted)]">{item?.label || v || 'Gudang Utama'}</span>;
      }
    },
    { 
      key: 'is_active', 
      label: 'Status', 
      width: '95px', 
      render: (v) => (
        <span className={`text-[11px] font-bold px-2 py-0.5 rounded ${v !== 0 ? 'bg-[var(--color-green-light)] text-[var(--color-green)]' : 'bg-[var(--color-red-light)] text-[var(--color-red)]'}`}>
          {v !== 0 ? 'Aktif' : 'Non-Aktif'}
        </span>
      ) 
    },
  ];

  return (
    <div className="h-[calc(100vh-8rem)] flex flex-col">
      {/* ── Header ── */}
      <div className="flex items-center justify-between mb-5 shrink-0">
        <div>
          <h2 className="text-2xl font-black tracking-tight text-[var(--color-text)]">Master Gudang & Lokasi</h2>
          <p className="text-sm text-[var(--color-muted)] mt-1 font-medium">Manajemen titik penyimpanan fisik dan alokasi logistik — INV-05</p>
        </div>
        <Button onClick={openAdd} className="shadow-md hover:shadow-lg transition-shadow">
          <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4"/></svg>
          Gudang Baru
        </Button>
      </div>

      <div className="flex flex-1 gap-6 min-h-0">
        {/* ── Left: List ── */}
        <div className={`flex flex-col min-h-0 transition-all duration-300 ${panelMode ? 'w-3/5' : 'w-full'}`}>
          <Card padding="none" className="border border-[var(--color-border)] shadow-sm flex flex-col h-full overflow-hidden">
            <div className="flex items-center gap-3 px-4 py-3 border-b border-[var(--color-border)] shrink-0 bg-[var(--color-card)]">
              <div className="relative flex-1 min-w-[200px] max-w-xs">
                <svg className="absolute left-2.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--color-disabled)]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
                </svg>
                <input type="text" placeholder="Cari nama, kode, atau keterangan…"
                  className="w-full pl-9 pr-3 py-1.5 rounded-md text-sm bg-[var(--color-bg-alt)] border border-transparent focus:border-[var(--color-border)] focus:bg-[var(--color-bg)] transition-colors focus:outline-none"
                  value={search} onChange={(e) => setSearch(e.target.value)} />
              </div>
              <span className="text-xs text-[var(--color-muted)] ml-auto font-medium bg-[var(--color-bg-alt)] px-2 py-1 rounded-full">
                {filtered.length} Titik Lokasi
              </span>
            </div>
            
            <div className="flex-1 overflow-auto custom-scrollbar bg-[var(--color-card)]">
              <DataTable 
                columns={columns} 
                data={filtered} 
                loading={loading} 
                emptyText="Belum ada lokasi gudang terdaftar." 
                onRowClick={handleSelectRow}
                rowClassName={(row) => `cursor-pointer transition-colors ${selectedRow?.id === row.id ? 'bg-[var(--color-primary-light)]' : 'hover:bg-[var(--color-bg-alt)]'}`}
              />
            </div>
          </Card>
        </div>

        {/* ── Right: Split Panel ── */}
        {panelMode && (
          <div className="w-2/5 shrink-0 flex flex-col min-h-0">
            <Card padding="none" className="border border-[var(--color-border)] shadow-md h-full flex flex-col bg-[var(--color-card)] overflow-hidden">
              {panelMode === 'view' && selectedRow && (
                <ViewPanel 
                  key={selectedRow.id}
                  row={selectedRow} 
                  onEdit={openEdit} 
                  onDelete={handleDelete} 
                  deleting={deleting} 
                />
              )}
              {(panelMode === 'edit' || panelMode === 'add') && (
                <EditPanel 
                  form={form} 
                  setForm={setForm} 
                  onSave={handleSave} 
                  onCancel={() => {
                    if (panelMode === 'add') setPanelMode(null);
                    else setPanelMode('view');
                  }} 
                  saving={saving} 
                />
              )}
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}
