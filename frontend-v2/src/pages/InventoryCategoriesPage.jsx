// [FULL FROZEN FILE]
// [AI CONTEXT] ACTIVE DATABASE TABLES:
// Master Reference: inv_categories (id, kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, version, anchor_1, anchor_2)
import { useState, useEffect, useCallback, useRef } from 'react';
import { Card, DataTable, Button, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getInventoryCategories, createInventoryCategory, updateInventoryCategory, deleteInventoryCategory } from '../api/inventory';
import { getCoaList } from '../api/coa';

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

const INITIAL_FORM = {
  nama: '',
  coa_persediaan_kode: '',
  coa_hpp_kode: '',
  coa_penjualan_barang_kode: '',
  anchor_1: '',
  anchor_2: '',
  is_active: 1,
  version: 1,
};

function ViewField({ label, value }) {
  const isEmpty = !value || value === '—';
  return (
    <div>
      <p className={labelClass}>{label}</p>
      <div className={`mt-1 px-3 py-2 rounded-md text-sm border ${
        isEmpty
          ? 'bg-transparent border-dashed border-[var(--color-border)] text-[var(--color-muted)] italic'
          : 'bg-[var(--color-bg-alt)] border-[var(--color-border)] text-[var(--color-text)] font-medium'
      }`}>
        {isEmpty ? '— Belum dikonfigurasi' : value}
      </div>
    </div>
  );
}

// ── View Panel ────────────────────────────────────────────────────────────────
function ViewPanel({ row, onEdit, onDelete, deleting, onRestore, restoring, coaList }) {
  const [confirmDelete, setConfirmDelete] = useState(false);
  const coaLabel = (kode) => {
    if (!kode) return '—';
    const found = (coaList || []).find(c => c.kode === kode);
    return found ? `${found.kode_display || kode} — ${found.nama}` : kode;
  };

  return (
    <div className="flex flex-col h-full fade-in p-5">
      <div className="flex items-start justify-between mb-6">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h3 className="text-xl font-extrabold text-[var(--color-foreground)] leading-none">{row.nama}</h3>
            {row.is_active === 0 ? (
              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-[var(--color-red-light)] text-[var(--color-red)]">
                NON-AKTIF
              </span>
            ) : (
              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-[var(--color-green-light)] text-[var(--color-green)]">
                AKTIF
              </span>
            )}
          </div>
          <p className="text-sm font-medium text-[var(--color-muted)] font-mono-num">{row.kode}</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" onClick={onEdit}>Edit</Button>
          {row.is_active === 0 ? (
            <Button 
              size="sm" 
              onClick={onRestore} 
              loading={restoring} 
              disabled={restoring}
              className="bg-[var(--color-green)] hover:bg-[var(--color-green)]/90 text-white font-semibold"
            >
              {restoring ? '…' : 'Aktifkan Kembali'}
            </Button>
          ) : confirmDelete ? (
            <div className="flex gap-1 items-center fade-in">
              <button
                className="text-xs font-semibold text-[var(--color-red)] bg-[var(--color-red-light)] hover:bg-[var(--color-red-light)] px-2 py-1.5 rounded transition-colors"
                onClick={onDelete} disabled={deleting}
              >
                {deleting ? '…' : 'Ya, Nonaktifkan'}
              </button>
              <button
                className="text-xs font-semibold text-[var(--color-muted)] hover:text-[var(--color-text)] px-2 py-1.5 rounded transition-colors"
                onClick={() => setConfirmDelete(false)} disabled={deleting}
              >Batal</button>
            </div>
          ) : (
            <Button variant="ghost" size="sm" onClick={() => setConfirmDelete(true)} className="text-[var(--color-red)] hover:bg-[var(--color-red-light)]">Nonaktifkan</Button>
          )}
        </div>
      </div>

      <div className="space-y-6 flex-1 overflow-y-auto custom-scrollbar pr-2">
        <div>
          <p className={sectionTitle}>Informasi Kategori</p>
          <div className="grid grid-cols-1 gap-y-4">
            <ViewField label="Nama Kategori" value={row.nama} />
            <ViewField label="Status Operasional" value={row.is_active !== 0 ? 'Aktif Digunakan' : 'Non-Aktif (Diarsipkan)'} />
            <ViewField label="Jumlah Item" value={row.jumlah_item} mono />
          </div>
        </div>

        <div>
          <p className={sectionTitle}>Akuntansi (COA)</p>
          <div className="grid grid-cols-1 gap-y-3">
            <ViewField label="COA Persediaan (Aktiva)" value={coaLabel(row.coa_persediaan_kode)} />
            <ViewField label="COA HPP (Biaya)" value={coaLabel(row.coa_hpp_kode)} />
            <ViewField label="COA Penjualan Barang (Pendapatan)" value={coaLabel(row.coa_penjualan_barang_kode)} />
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Edit Panel ────────────────────────────────────────────────────────────────
function EditPanel({ form, setForm, onSave, onCancel, saving, coaList }) {
  const hasPersediaan = Boolean(String(form.coa_persediaan_kode || '').trim());
  const isContraRow = (c) => c.is_contra === 1 || c.is_contra === true || c.anchor_1 === 'ROLE_EXPENSE_CONTRA';
  const isCogsRow = (c) =>
    c.anchor_1 === 'ROLE_COGS' ||
    (!c.anchor_1 && /hpp|beban pokok|harga pokok/i.test(`${c.category_nama || ''} ${c.nama || ''}`));
  const isDisallowedInvAnchor = (c) => [
    'ROLE_CASH_PHYSICAL', 'ROLE_BANK_ACCOUNT', 'ROLE_CLEARING_BANK',
    'ROLE_RECEIVABLE_TRADE', 'ROLE_RECEIVABLE_RETENTION',
    'ROLE_ADVANCE_EMPLOYEE', 'ROLE_ADVANCE_OWNER', 'ROLE_PREPAYMENT_VENDOR',
    'ROLE_TAX_PREPAID',
  ].includes(c.anchor_1);

  // Filter 1: COA Persediaan (Aset Neraca Debet non-kontra, bukan Kas/Bank/Piutang)
  const persediaanOptions = (coaList || [])
    .filter((c) => {
      if (c.kode === form.coa_persediaan_kode) return true;
      if (c.is_leaf !== 1 && c.is_leaf !== undefined) return false;
      if (c.report_type !== 'BS' || c.normal_balance !== 'D' || isContraRow(c)) return false;
      const namaUpper = (c.nama || '').toUpperCase();
      if (namaUpper.includes('KAS') || namaUpper.includes('BANK') || namaUpper.includes('PIUTANG')) {
        return false;
      }
      return !isDisallowedInvAnchor(c);
    })
    .map((c) => ({
      value: c.kode,
      label: `${c.kode_display || c.kode} — ${c.nama}`,
    }));

  // Filter 2: COA Harga Pokok Penjualan / Biaya (PL/D non-kontra; kategori fisik wajib HPP/ROLE_COGS)
  const hppOptions = (coaList || [])
    .filter((c) => {
      if (c.kode === form.coa_hpp_kode) return true;
      if (c.is_leaf !== 1 && c.is_leaf !== undefined) return false;
      if (c.report_type !== 'PL' || c.normal_balance !== 'D' || isContraRow(c)) return false;
      return hasPersediaan ? isCogsRow(c) : true;
    })
    .map((c) => ({
      value: c.kode,
      label: `${c.kode_display || c.kode} — ${c.nama}`,
    }));

  const selectedHppCoa = (coaList || []).find((c) => c.kode === form.coa_hpp_kode);
  const hppPhysicalMismatch =
    hasPersediaan &&
    selectedHppCoa &&
    (selectedHppCoa.report_type !== 'PL' ||
      selectedHppCoa.normal_balance !== 'D' ||
      isContraRow(selectedHppCoa) ||
      !isCogsRow(selectedHppCoa));

  // Filter 3: COA Penjualan Barang (Pendapatan PL/K non-kontra)
  const pendapatanOptions = (coaList || [])
    .filter((c) => {
      if (c.kode === form.coa_penjualan_barang_kode) return true;
      if (c.is_leaf !== 1 && c.is_leaf !== undefined) return false;
      return c.report_type === 'PL' && c.normal_balance === 'K' && !isContraRow(c);
    })
    .map((c) => ({
      value: c.kode,
      label: `${c.kode_display || c.kode} — ${c.nama}`,
    }));

  return (
    <div className="flex flex-col h-full fade-in p-5">
      <div className="flex items-center justify-between mb-6">
        <div>
          <p className="text-xs font-bold text-[var(--color-primary)] uppercase tracking-wider">Mode Edit</p>
          <h3 className="text-lg font-extrabold text-[var(--color-foreground)]">
            {form.kode ? form.kode : 'Kategori Baru'}
          </h3>
        </div>
        <div className="flex gap-2">
          <Button variant="ghost" size="sm" onClick={onCancel}>Batal</Button>
          <Button size="sm" onClick={onSave} loading={saving} disabled={saving} className="min-w-[120px]">
            {form.kode ? 'Simpan' : 'Tambahkan'}
          </Button>
        </div>
      </div>

      <div className="space-y-6 flex-1 overflow-y-auto custom-scrollbar pr-2 pb-8">
        <div>
          <p className={sectionTitle}>Informasi Utama</p>
          <div className="space-y-4">
            <div>
              <label className={labelClass}>Nama Kategori <span className="text-[var(--color-error)]">*</span></label>
              <input type="text" className={inputBase} value={form.nama} placeholder="Bahan Baku"
                onChange={(e) => setForm(p => ({ ...p, nama: e.target.value.toUpperCase() }))} />
            </div>
            <div>
              <label className={labelClass}>Status Operasional</label>
              <select 
                className={inputBase} 
                value={form.is_active ?? 1} 
                onChange={(e) => setForm(p => ({ ...p, is_active: parseInt(e.target.value, 10) }))}
              >
                <option value={1}>Aktif Digunakan</option>
                <option value={0}>Non-Aktif (Diarsipkan)</option>
              </select>
              <p className="text-[10px] text-[var(--color-muted)] mt-1.5 font-medium leading-relaxed">
                Kategori non-aktif disembunyikan dari formulir pembuatan item baru.
              </p>
            </div>
          </div>
        </div>

        <div>
          <p className={sectionTitle}>Pemetaan Akun (Mapping)</p>
          <div className="space-y-4">
            <div>
              <label className={labelClass}>COA Persediaan (Aktiva)</label>
              <SearchableSelect
                options={persediaanOptions}
                value={form.coa_persediaan_kode || ''}
                onChange={(val) => setForm(p => ({ ...p, coa_persediaan_kode: val }))}
                placeholder="— Kosongkan jika Kategori Jasa / Non-Fisik —"
              />
              <p className="text-[10px] text-[var(--color-muted)] mt-1.5 font-medium leading-relaxed">
                Akun aset persediaan (Kepala 1). Wajib untuk kategori barang fisik, kosongkan untuk jasa/subkontraktor.
              </p>
            </div>
            
            <div>
              <label className={labelClass}>COA Harga Pokok Penjualan (HPP) <span className="text-[var(--color-error)]">*</span></label>
              <SearchableSelect
                options={hppOptions}
                value={form.coa_hpp_kode || ''}
                onChange={(val) => setForm(p => ({ ...p, coa_hpp_kode: val }))}
                placeholder="Pilih COA HPP"
              />
              <p className="text-[10px] text-[var(--color-muted)] mt-1.5 font-medium leading-relaxed">
                {hasPersediaan
                  ? 'Kategori barang fisik wajib memakai akun HPP / Beban Pokok yang didebit saat barang keluar atau terjual.'
                  : 'Karena COA Persediaan kosong (kategori Jasa/Non-stok), akun Beban Operasional atau HPP dapat dipilih.'}
              </p>
              {hppPhysicalMismatch && (
                <p className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded px-2.5 py-1.5 mt-1.5 leading-relaxed">
                  Akun terpilih (<strong>{form.coa_hpp_kode}</strong>) bukan akun HPP/Beban Pokok. Ganti ke akun HPP jika kategori ini menyimpan stok fisik, atau kosongkan COA Persediaan di atas bila kategori ini khusus biaya/jasa non-stok.
                </p>
              )}
            </div>
            
            <div>
              <label className={labelClass}>COA Penjualan Barang (Pendapatan)</label>
              <SearchableSelect
                options={pendapatanOptions}
                value={form.coa_penjualan_barang_kode || ''}
                onChange={(val) => setForm(p => ({ ...p, coa_penjualan_barang_kode: val }))}
                placeholder="— Gunakan Default Sistem —"
              />
              <p className="text-[10px] text-[var(--color-muted)] mt-1.5 font-medium leading-relaxed">
                Akun pendapatan yang dikredit saat penagihan barang/jasa (Akun Kepala 4).
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────
export default function InventoryCategoriesPage() {
  const { toast } = useToast();
  const [rows, setRows]                 = useState([]);
  const [loading, setLoading]           = useState(true);
  const [saving, setSaving]             = useState(false);
  const [deleting, setDeleting]         = useState(false);
  const [restoring, setRestoring]       = useState(false);
  const [showInactive, setShowInactive] = useState(false);
  const [search, setSearch]             = useState('');
  const [coaList, setCoaList]           = useState([]);
  
  // Split Layout State: panelMode ('view', 'edit', 'add') and selectedRow
  const [panelMode, setPanelMode] = useState(null);
  const [selectedRow, setSelectedRow] = useState(null);
  const selectedRowRef = useRef(null);
  // Sync ref setiap kali selectedRow berubah — agar load() bisa akses
  // selectedRow terbaru tanpa menjadikannya dependency useCallback
  useEffect(() => { selectedRowRef.current = selectedRow; }, [selectedRow]);
  const [form, setForm] = useState(INITIAL_FORM);

  useEffect(() => {
    getCoaList()
      .then(r => {
        const data = Array.isArray(r) ? r : (r.data || []);
        setCoaList(data.filter(c => c.is_leaf === 1));
      })
      .catch(console.error);
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const r = await getInventoryCategories();
      const data = Array.isArray(r) ? r : (r.data || []);
      setRows(data);
      
      // Refresh selected row via ref — tidak perlu selectedRow sebagai dependency
      const current = selectedRowRef.current;
      if (current) {
        const updatedRow = data.find(c => c.kode === current.kode);
        if (updatedRow) setSelectedRow(updatedRow);
        else setPanelMode(null); // Row tidak ditemukan
      }
    } catch (e) {
      toast(e?.message || 'Gagal memuat kategori', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]); // selectedRow DIHAPUS dari deps — gunakan ref di atas

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const filtered = rows.filter((r) => {
    if (!showInactive && r.is_active === 0) return false;
    const q = search.toLowerCase();
    return !q || r.nama?.toLowerCase().includes(q) || r.kode?.toLowerCase().includes(q);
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
      kode: selectedRow.kode,
      nama: selectedRow.nama || '', 
      coa_persediaan_kode: selectedRow.coa_persediaan_kode || '', 
      coa_hpp_kode: selectedRow.coa_hpp_kode || '',
      coa_penjualan_barang_kode: selectedRow.coa_penjualan_barang_kode || '',
      anchor_1: selectedRow.anchor_1 || '',
      anchor_2: selectedRow.anchor_2 || '',
      is_active: selectedRow.is_active ?? 1,
      version: selectedRow.version ?? 1,
    });
    setPanelMode('edit');
  };

  const handleSave = async () => {
    if (!form.nama) { toast('Nama kategori wajib diisi', 'error'); return; }
    if (!form.coa_hpp_kode) { toast('COA HPP wajib dipilih untuk pemetaan akuntansi', 'error'); return; }
    setSaving(true);
    try {
      const payload = { 
        nama: form.nama, 
        coa_persediaan_kode: form.coa_persediaan_kode || null, 
        coa_hpp_kode: form.coa_hpp_kode || null,
        coa_penjualan_barang_kode: form.coa_penjualan_barang_kode || null,
        anchor_1: form.anchor_1 || null,
        anchor_2: form.anchor_2 || null,
        is_active: form.is_active ?? 1,
        version: form.version ?? 1,
      };
      if (form.kode) {
        await updateInventoryCategory(form.kode, payload);
        toast('Kategori berhasil diperbarui', 'success');
      } else {
        await createInventoryCategory(payload);
        toast('Kategori berhasil ditambahkan', 'success');
      }
      setPanelMode(null);
      setSelectedRow(null);
      await load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedRow) return;
    setDeleting(true);
    try {
      await deleteInventoryCategory(selectedRow.kode);
      toast(`Kategori "${selectedRow.nama}" berhasil dinonaktifkan`, 'success');
      if (!showInactive) {
        setPanelMode(null);
        setSelectedRow(null);
      }
      await load();
    } catch (e) {
      toast(e?.message || 'Gagal menonaktifkan kategori', 'error');
    } finally {
      setDeleting(false);
    }
  };

  const handleRestore = async () => {
    if (!selectedRow) return;
    setRestoring(true);
    try {
      await updateInventoryCategory(selectedRow.kode, {
        nama: selectedRow.nama,
        coa_persediaan_kode: selectedRow.coa_persediaan_kode || null,
        coa_hpp_kode: selectedRow.coa_hpp_kode || null,
        coa_penjualan_barang_kode: selectedRow.coa_penjualan_barang_kode || null,
        anchor_1: selectedRow.anchor_1 || null,
        anchor_2: selectedRow.anchor_2 || null,
        is_active: 1,
        version: selectedRow.version ?? 1,
      });
      toast(`Kategori "${selectedRow.nama}" berhasil diaktifkan kembali`, 'success');
      await load();
    } catch (e) {
      toast(e?.message || 'Gagal mengaktifkan kembali kategori', 'error');
    } finally {
      setRestoring(false);
    }
  };

  const columns = [
    { key: 'kode', label: 'Kode', width: '110px', render: (v) => <span className="font-mono-num text-xs text-[var(--color-muted)]">{v || '—'}</span> },
    { key: 'nama', label: 'Nama Kategori', render: (v) => <span className="font-bold text-[var(--color-text)]">{v}</span> },
    { 
      key: 'is_active', 
      label: 'Status', 
      width: '105px', 
      render: (v) => (
        <span className={`text-[11px] font-bold px-2 py-0.5 rounded ${v !== 0 ? 'bg-[var(--color-green-light)] text-[var(--color-green)]' : 'bg-[var(--color-red-light)] text-[var(--color-red)]'}`}>
          {v !== 0 ? 'Aktif' : 'Non-Aktif'}
        </span>
      ) 
    },
    { key: 'jumlah_item', label: 'Item', width: '90px', render: (v) => <span className="font-mono-num text-[var(--color-muted)]">{v ?? '—'}</span> },
  ];

  return (
    <div className="h-[calc(100vh-8rem)] flex flex-col">
      {/* ── Header ── */}
      <div className="flex items-center justify-between mb-5 shrink-0">
        <div>
          <h2 className="text-2xl font-black tracking-tight text-[var(--color-text)]">Kategori Inventori</h2>
          <p className="text-sm text-[var(--color-muted)] mt-1 font-medium">Klasifikasi pengelompokan barang dan akun akuntansi — INV-02</p>
        </div>
        <Button onClick={openAdd} className="shadow-md hover:shadow-lg transition-shadow">
          <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4"/></svg>
          Kategori Baru
        </Button>
      </div>

      <div className="flex flex-1 gap-6 min-h-0">
        {/* ── Left: List ── */}
        <div className={`flex flex-col min-h-0 transition-all duration-300 ${panelMode ? 'w-3/5' : 'w-full'}`}>
          <Card padding="none" className="border border-[var(--color-border)] shadow-sm flex flex-col h-full overflow-hidden">
            <div className="flex items-center gap-4 px-4 py-3 border-b border-[var(--color-border)] shrink-0 bg-[var(--color-card)] flex-wrap">
              <div className="relative flex-1 min-w-[200px] max-w-xs">
                <svg className="absolute left-2.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--color-disabled)]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
                </svg>
                <input type="text" placeholder="Cari kategori…"
                  className="w-full pl-9 pr-3 py-1.5 rounded-md text-sm bg-[var(--color-bg-alt)] border border-transparent focus:border-[var(--color-border)] focus:bg-[var(--color-bg)] transition-colors focus:outline-none"
                  value={search} onChange={(e) => setSearch(e.target.value)} />
              </div>
              <label className="flex items-center gap-2 text-xs font-semibold text-[var(--color-text)] cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={showInactive}
                  onChange={(e) => setShowInactive(e.target.checked)}
                  className="rounded border-[var(--color-border)] text-[var(--color-primary)] focus:ring-[var(--color-primary)] w-4 h-4 cursor-pointer"
                />
                <span>Tampilkan Non-Aktif</span>
              </label>
              <span className="text-xs text-[var(--color-muted)] ml-auto font-medium bg-[var(--color-bg-alt)] px-2 py-1 rounded-full">
                {filtered.length} Kategori
              </span>
            </div>
            
            <div className="flex-1 overflow-auto custom-scrollbar bg-[var(--color-card)]">
              <DataTable 
                columns={columns} 
                data={filtered} 
                loading={loading} 
                emptyText="Belum ada kategori inventori." 
                onRowClick={handleSelectRow}
                rowClassName={(row) => `cursor-pointer transition-colors ${selectedRow?.kode === row.kode ? 'bg-[var(--color-primary-light)]' : 'hover:bg-[var(--color-bg-alt)]'}`}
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
                  row={selectedRow} 
                  onEdit={openEdit} 
                  onDelete={handleDelete} 
                  deleting={deleting}
                  onRestore={handleRestore}
                  restoring={restoring}
                  coaList={coaList}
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
                  coaList={coaList}
                />
              )}
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}
