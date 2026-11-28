import { formatRp } from '../utils/format';
import { CurrencyInput } from '../components/ui';
// [FULL FROZEN FILE]
// [AI CONTEXT] ACTIVE DATABASE TABLES:
// Master Reference: inv_items (id, kode, nama, satuan, category_kode, jenis, harga_beli_wa, barcode, merek, model, warna, ukuran, spesifikasi, is_active, version)
// Categories: inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode)
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Button, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getInventoryItems, createInventoryItem, updateInventoryItem, deleteInventoryItem,
  getInventoryCategories,
} from '../api/inventory';
import { useUnsaved } from '../context/UnsavedContext';
import { exportMasterDataPdf } from '../api/reports';
import { INV_JENIS } from '../api/enums';

// ─── Design tokens ──────────────────────────────────────────────────────────
const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-all';
const inputDisabledClass = 'w-full px-3 py-2 bg-black/5 dark:bg-white/5 border border-transparent rounded-md text-sm text-[var(--color-muted)] cursor-not-allowed';
const labelClass = 'block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider';
const viewLabelClass = 'block text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider mb-1';
const viewValueClass = 'text-sm font-medium text-[var(--color-primary)]';
const sectionTitle = 'text-sm font-bold text-[var(--color-primary)] mb-3 border-b border-[var(--color-border)] pb-2 mt-6';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

const JENIS_CONFIG = {
  FISIK:   { label: 'Fisik',   cls: 'bg-[var(--color-blue-light)] text-[var(--color-info)] dark:bg-blue-900/30 dark:text-blue-300 border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)] dark:border-blue-800/50' },
  JASA:    { label: 'Jasa',    cls: 'bg-[var(--color-amber-light)] text-[var(--color-warning)] dark:bg-amber-900/30 dark:text-amber-300 border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)] dark:border-amber-800/50' },
  RAKITAN: { label: 'Rakitan', cls: 'bg-[var(--color-green-light)] text-[var(--color-success)] dark:bg-emerald-900/30 dark:text-emerald-300 border border-[color-mix(in_srgb,var(--color-success)_30%,transparent)] dark:border-emerald-800/50' },
};

const LOW_STOCK_THRESHOLD = 10; // Naikkan ke DB setting di masa depan

const INITIAL_FORM = {
  kode: '', nama: '', satuan: 'pcs', category_kode: '', jenis: 'FISIK',
  harga_beli_wa: '', barcode: '', merek: '', model: '', warna: '', ukuran: '', spesifikasi: '',
  is_active: 1, version: 1,
};

// Pola Traffic Light untuk kolom stok
const StokBadge = ({ qty, satuan, jenis }) => {
  if (jenis === INV_JENIS.JASA) return <span className="text-[var(--color-muted)] text-[10px] font-bold uppercase">N/A</span>;
  const q = parseFloat(qty ?? 0);
  const colorClass = q > LOW_STOCK_THRESHOLD
    ? 'text-[var(--color-success)] dark:text-green-400'   // Aman
    : q > 0
    ? 'text-[var(--color-warning)] dark:text-amber-400'   // Peringatan / Low
    : 'text-[var(--color-error)] dark:text-red-400';      // Habis
  return (
    <span className={`font-mono-num font-bold ${colorClass}`}>
      {q === 0 ? '—' : q}
      <span className="text-[10px] font-medium ml-1 text-[var(--color-muted)]">{satuan}</span>
    </span>
  );
};

// ── Main Page ─────────────────────────────────────────────────────────────────
export default function InventoryItemsPage() {
  const { toast } = useToast();
  const [itemList, setItemList]     = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading]       = useState(true);
  const [saving, setSaving]         = useState(false);
  const [deleting, setDeleting]     = useState(false);
  
  // Filter & Search
  const [search, setSearch]         = useState('');
  const [filterJenis, setFilterJenis] = useState('');
  
  // Split Pane Layout State
  const [rightPanelMode, setRightPanelMode] = useState('empty'); // 'empty' | 'view' | 'edit'
  const [selectedRow, setSelectedRow] = useState(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  
  // Form State
  const [form, setForm] = useState(INITIAL_FORM);
  const [hasSpecs, setHasSpecs] = useState(false);
  const { setIsDirty } = useUnsaved();
  
  const isJasa = form.jenis === INV_JENIS.JASA; // Poka-Yoke flag

  // Helper mapping category
  const catMap = useMemo(() => {
    const m = {};
    categories.forEach(c => { m[c.kode] = c.nama; });
    return m;
  }, [categories]);

  // Extract unique specific field arrays for datalists
  const [uniqueMerek, uniqueModel, uniqueWarna, uniqueUkuran] = useMemo(() => {
    const sets = [new Set(), new Set(), new Set(), new Set()];
    itemList.forEach(r => {
      if (r.merek) sets[0].add(r.merek);
      if (r.model) sets[1].add(r.model);
      if (r.warna) sets[2].add(r.warna);
      if (r.ukuran) sets[3].add(r.ukuran);
    });
    return sets.map(s => Array.from(s).sort());
  }, [itemList]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [items, cats] = await Promise.all([getInventoryItems(), getInventoryCategories()]);
      const data = Array.isArray(items) ? items : (items.data || []);
      setItemList(data);
      setCategories(Array.isArray(cats) ? cats : (cats.data || []));
    } catch (e) {
      toast(e?.message || 'Gagal memuat data', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  // Client-Side Filtering (Smart Multi-Word Token Matching)
  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) {
      return !filterJenis ? itemList : itemList.filter(r => r.jenis === filterJenis);
    }
    const tokens = q.split(/\s+/).filter(Boolean);
    return itemList.filter(r => {
      const matchJenis = !filterJenis || r.jenis === filterJenis;
      if (!matchJenis) return false;
      const targetText = `${r.kode || ''} ${r.nama || ''} ${r.merek || ''} ${r.model || ''} ${r.barcode || ''}`.toLowerCase();
      return tokens.every(tok => targetText.includes(tok));
    });
  }, [itemList, search, filterJenis]);

  // Deteksi Duplikat Halus (Hanya saat Buat Item Baru)
  const duplicateCheck = useMemo(() => {
    if (rightPanelMode !== 'edit' || selectedRow?.kode) return null;
    const trimmedNama = form.nama.trim().toUpperCase();
    if (!trimmedNama || trimmedNama.length < 2) return null;

    // 1. Cek Exact Match (Nama persis sama)
    const exact = itemList.find(
      it => it.nama && it.nama.trim().toUpperCase() === trimmedNama
    );
    if (exact) {
      return {
        type: 'exact',
        item: exact,
        message: `Sudah terdaftar dengan nama persis: ${exact.kode} — ${exact.nama} (${exact.jenis})`,
      };
    }

    // 2. Cek apakah ada kemiripan dari filtered list di panel kiri
    if (filtered.length > 0 && filtered.length <= 5) {
      return {
        type: 'similar',
        count: filtered.length,
        message: `Ditemukan ${filtered.length} item serupa di panel kiri. Periksa sebelum membuat baru.`,
      };
    }

    return null;
  }, [rightPanelMode, selectedRow, form.nama, itemList, filtered]);

  // Unsaved guard
  useEffect(() => {
    if (rightPanelMode === 'edit') {
      const originalForm = selectedRow ? {
        kode: selectedRow.kode || '',
        nama: selectedRow.nama || '',
        satuan: selectedRow.satuan || '',
        category_kode: selectedRow.category_kode || '',
        jenis: selectedRow.jenis || INV_JENIS.FISIK,
        harga_beli_wa: selectedRow.harga_beli_wa ? String(selectedRow.harga_beli_wa) : '',
        barcode: selectedRow.barcode || '',
        merek: selectedRow.merek || '',
        model: selectedRow.model || '',
        warna: selectedRow.warna || '',
        ukuran: selectedRow.ukuran || '',
        spesifikasi: selectedRow.spesifikasi || '',
      } : INITIAL_FORM;
      const isChanged = JSON.stringify(form) !== JSON.stringify(originalForm);
      setIsDirty(isChanged);
    } else {
      setIsDirty(false);
    }
  }, [form, rightPanelMode, setIsDirty, selectedRow]);

  const handleSelectRow = (row) => {
    setSelectedRow(row);
    setConfirmDelete(false);
    setRightPanelMode('view');
  };

  const openAdd = () => {
    setSelectedRow(null);
    setForm(INITIAL_FORM);
    setHasSpecs(false);
    setRightPanelMode('edit');
    setSearch('');
  };

  const openEdit = () => {
    if (!selectedRow) return;
    setForm({
      kode: selectedRow.kode || '',
      nama: selectedRow.nama || '',
      satuan: selectedRow.satuan || '',
      category_kode: selectedRow.category_kode || '',
      jenis: selectedRow.jenis || INV_JENIS.FISIK,
      harga_beli_wa: selectedRow.harga_beli_wa ? String(selectedRow.harga_beli_wa) : '',
      barcode: selectedRow.barcode || '',
      merek: selectedRow.merek || '',
      model: selectedRow.model || '',
      warna: selectedRow.warna || '',
      ukuran: selectedRow.ukuran || '',
      spesifikasi: selectedRow.spesifikasi || '',
      is_active: selectedRow.is_active !== undefined ? Number(selectedRow.is_active) : 1,
      version: selectedRow.version ?? 1,
    });
    setHasSpecs(!!(selectedRow.merek || selectedRow.model || selectedRow.warna || selectedRow.ukuran || selectedRow.spesifikasi));
    setRightPanelMode('edit');
  };

  const handleSave = async () => {
    if (!form.nama) { toast('Nama wajib diisi', 'error'); return; }
    if (!form.satuan) { toast('Satuan dasar wajib diisi', 'error'); return; }
    if (!form.category_kode) { toast('Kategori Inventori wajib dipilih untuk pemetaan akuntansi', 'error'); return; }

    // [ANTI-DUPLICATE GUARD] Tolak jika ada item dengan nama yang persis sama saat buat baru
    if (!selectedRow?.kode) {
      const trimmedNama = form.nama.trim().toUpperCase();
      const exactDuplicate = itemList.find(it => it.nama && it.nama.trim().toUpperCase() === trimmedNama);
      if (exactDuplicate) {
        toast(`Item "${exactDuplicate.nama}" sudah terdaftar (${exactDuplicate.kode}). Tidak dapat menyimpan item duplikat.`, 'error');
        return;
      }
    }
    
    // [FIX-AUDIT] Loud Failure: Cegah Silent State Pruning
    const hasExistingSpecs = form.merek || form.model || form.warna || form.ukuran || form.spesifikasi;
    if (!hasSpecs && hasExistingSpecs) {
      toast('Toggle spesifikasi dimatikan, tapi field spesifikasi masih terisi. Harap kosongkan secara manual agar data tidak terhapus tanpa disengaja.', 'error');
      return; 
    }

    if (form.harga_beli_wa && Number(form.harga_beli_wa) < 0) {
      toast('Harga beli tidak boleh bernilai negatif', 'error');
      return;
    }

    setSaving(true);
    try {
      const payload = {
        kode: form.kode || '',
        nama: form.nama,
        satuan: form.satuan,
        category_kode: form.category_kode,
        jenis: form.jenis,
        harga_beli_wa: form.harga_beli_wa ? Number(form.harga_beli_wa) : 0,
        // Poka-Yoke backend
        barcode: isJasa ? '' : form.barcode,
        merek: hasSpecs ? form.merek : '',
        model: hasSpecs ? form.model : '',
        warna: hasSpecs ? form.warna : '',
        ukuran: hasSpecs ? form.ukuran : '',
        spesifikasi: hasSpecs ? form.spesifikasi : '',
        is_active: Number(form.is_active),
        version: form.version,
      };

      if (selectedRow?.kode) {
        await updateInventoryItem(selectedRow.kode, payload);
        toast('Item berhasil diperbarui', 'success');
        setSelectedRow({ ...selectedRow, ...payload });
        setIsDirty(false);
        setRightPanelMode('view');
      } else {
        await createInventoryItem(payload);
        toast('Item berhasil ditambahkan', 'success');
        setIsDirty(false);
        setRightPanelMode('empty');
      }
      await load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan item', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedRow) return;
    setDeleting(true);
    try {
      await deleteInventoryItem(selectedRow.kode);
      toast(`Item "${selectedRow.nama}" berhasil dinonaktifkan`, 'success');
      setRightPanelMode('empty');
      setSelectedRow(null);
      await load();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus item', 'error');
    } finally {
      setDeleting(false);
      setConfirmDelete(false);
    }
  };

  return (
    <div className="space-y-4 h-full flex flex-col fade-in">
      {/* ── Header ── */}
      <div className="flex items-center justify-between shrink-0">
        <div>
          <h2 className="text-2xl font-extrabold tracking-tight text-[var(--color-primary)] flex items-center gap-2">
            <span className="text-2xl">📦</span> Master Item Inventori
          </h2>
          <p className="text-sm font-medium text-[var(--color-muted)] mt-0.5">INV-01 — Manajemen Barang, Material & Jasa</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={async () => {
            try {
              await exportMasterDataPdf('inventory');
            } catch (err) {
              toast(err?.message || 'Gagal mengekspor PDF', 'error');
            }
          }} className="shadow-sm">📄 Ekspor Item</Button>
          <Button onClick={openAdd} className="shadow-sm">+ Item Baru</Button>
        </div>
      </div>

      {/* Grid 3 Kolom - Split Screen Content (33% : 66%) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 flex-1 min-h-0 pb-4">
        
        {/* Kolom Kiri: Navigasi dan Daftar */}
        <div className="md:col-span-1 flex flex-col h-full min-h-0">
          <div className="flex-1 flex flex-col overflow-hidden bg-[var(--color-card)] rounded-xl shadow-sm relative h-full min-h-0">
            <div className="p-3 border-b border-[var(--color-border)]/50 shrink-0 z-10 bg-[var(--color-card)]/90 backdrop-blur-sm space-y-2">
              <input 
                type="text" 
                placeholder="Cari nama, kode, merek..." 
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full px-4 py-2 bg-black/5 dark:bg-white/5 border-none rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-all"
              />
              <select 
                className="w-full px-3 py-2 bg-[var(--color-bg-alt)] border border-transparent rounded-lg text-sm font-medium text-[var(--color-text)] focus:outline-none focus:border-[var(--color-border)] transition-colors"
                value={filterJenis} onChange={(e) => setFilterJenis(e.target.value)}
              >
                <option value="">Semua Jenis Item</option>
                <option value="FISIK">📦 Fisik</option>
                <option value="JASA">🛠️ Jasa</option>
                <option value="RAKITAN">🧩 Rakitan</option>
              </select>
              <div className="text-[10px] text-[var(--color-muted)] mt-1 font-medium flex justify-between px-1">
                <span>{filtered.length} Item Ditemukan</span>
                {loading && <span className="animate-pulse text-[var(--color-blue-light)]">Memuat...</span>}
              </div>
            </div>
            
            <div className="flex-1 overflow-y-auto custom-scrollbar p-2 space-y-1">
              {filtered.map(v => {
                const cfg = JENIS_CONFIG[v.jenis] || JENIS_CONFIG.FISIK;
                return (
                  <div 
                    key={v.kode} 
                    onClick={() => handleSelectRow(v)}
                    className={`p-3 rounded-lg cursor-pointer transition-all duration-150 border border-transparent ${selectedRow?.kode === v.kode ? 'bg-[var(--color-primary)]/10 border-[var(--color-primary)]/20 shadow-sm' : 'hover:bg-black/5 dark:hover:bg-[var(--color-card)]/5'}`}
                  >
                    <div className="flex justify-between items-start mb-1.5 gap-2">
                      <span className={`font-bold text-sm leading-tight ${selectedRow?.kode === v.kode ? 'text-[var(--color-primary)]' : 'text-[var(--color-text)]'}`}>
                        {v.nama}
                      </span>
                      <StokBadge qty={v.stok_qty} satuan={v.satuan} jenis={v.jenis} />
                    </div>
                    <div className="flex justify-between items-center text-xs">
                      <span className="font-mono-num font-medium text-[var(--color-muted)]">{v.kode}</span>
                      <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-[9px] uppercase font-bold tracking-wider ${cfg.cls}`}>
                        {cfg.label}
                      </span>
                    </div>
                  </div>
                );
              })}
              {!loading && filtered.length === 0 && (
                <div className="text-center py-10 text-sm text-[var(--color-muted)]">
                  Tidak ada data item.
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Kolom Kanan: Detail & Form */}
        <div className="md:col-span-2 flex flex-col h-full min-h-0">
          <div className="flex-1 flex flex-col overflow-hidden bg-[var(--color-card)] rounded-xl shadow-sm relative h-full min-h-0">
          
          {rightPanelMode === 'empty' && (
            <div className="flex-1 flex flex-col items-center justify-center text-[var(--color-muted)] p-8 text-center fade-in">
              <div className="text-6xl mb-4 opacity-20">📦</div>
              <h3 className="text-lg font-bold mb-2">Pilih Item Inventori</h3>
              <p className="text-sm max-w-sm">Klik salah satu item pada daftar di samping untuk melihat detail nilai dan stok, atau buat item baru.</p>
            </div>
          )}

          {rightPanelMode === 'view' && selectedRow && (
            <div className="flex-1 overflow-y-auto custom-scrollbar p-6 fade-in relative">
              <div className="absolute top-6 right-6 flex gap-2">
                <Button variant="outline" onClick={openEdit} className="text-xs px-4 py-1.5 h-auto border-[color-mix(in_srgb,var(--color-info)_25%,transparent)] hover:bg-[var(--color-blue-light)] text-[var(--color-info)]">✏️ Edit Data</Button>
                {confirmDelete ? (
                  <div className="flex gap-1 items-center bg-[var(--color-red-light)] dark:bg-red-900/20 p-1 rounded-md border border-[color-mix(in_srgb,var(--color-error)_30%,transparent)] dark:border-red-800">
                    <button className="text-xs font-bold text-[var(--color-error)] hover:bg-[var(--color-red-light)] px-3 py-1.5 rounded transition-colors" onClick={handleDelete} disabled={deleting}>
                      {deleting ? 'Menghapus...' : 'Ya, Hapus'}
                    </button>
                    <button className="text-xs font-semibold text-[var(--color-muted)] hover:text-[var(--color-text)] px-2 py-1.5 rounded transition-colors" onClick={() => setConfirmDelete(false)}>Batal</button>
                  </div>
                ) : (
                  <Button variant="ghost" onClick={() => setConfirmDelete(true)} className="text-xs px-3 py-1.5 h-auto text-[var(--color-error)] hover:bg-[var(--color-red-light)]">🗑️ Hapus</Button>
                )}
              </div>
              
              <div className="max-w-2xl">
                <div className="flex items-start gap-4 mb-8">
                  <div className="w-14 h-14 rounded-xl bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-2xl border border-[var(--color-primary)]/20 shadow-sm shrink-0">
                    {selectedRow.jenis === 'JASA' ? '🛠️' : selectedRow.jenis === 'RAKITAN' ? '🧩' : '📦'}
                  </div>
                  <div className="pt-1">
                    <h3 className="text-2xl font-extrabold text-[var(--color-foreground)] tracking-tight leading-none mb-2">{selectedRow.nama}</h3>
                    <div className="flex items-center gap-3">
                      <span className="font-mono-num text-xs font-bold px-2 py-0.5 rounded-md bg-black/5 dark:bg-white/10 text-[var(--color-text)]">
                        {selectedRow.kode}
                      </span>
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] uppercase font-bold tracking-wider ${JENIS_CONFIG[selectedRow.jenis]?.cls || ''}`}>
                        {JENIS_CONFIG[selectedRow.jenis]?.label}
                      </span>
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] uppercase font-bold tracking-wider ${
                        selectedRow.is_active !== 0 
                          ? 'bg-[var(--color-green-light)] text-[var(--color-success)] dark:bg-green-900/30 dark:text-green-300' 
                          : 'bg-[var(--color-red-light)] text-[var(--color-error)] dark:bg-red-900/30 dark:text-red-300'
                      }`}>
                        {selectedRow.is_active !== 0 ? 'Aktif' : 'Nonaktif'}
                      </span>
                      <span className="font-mono-num text-[10px] text-[var(--color-muted)] font-semibold">
                        v{selectedRow.version || 1}
                      </span>
                    </div>
                  </div>
                </div>

                {(() => {
                  const selCat = categories.find(c => c.kode === selectedRow.category_kode);
                  return (
                    <div className="grid grid-cols-2 gap-x-8 gap-y-6 bg-[var(--color-card)] dark:bg-black/20 p-6 rounded-2xl border border-[var(--color-border)] shadow-sm">
                      <div className="col-span-2 pb-2 border-b border-[var(--color-border)]/50 flex justify-between items-end">
                        <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Informasi Utama</h4>
                        {selectedRow.category_kode && <span className="text-[10px] font-bold text-[var(--color-primary)] bg-[var(--color-primary)]/10 px-2 py-0.5 rounded">{catMap[selectedRow.category_kode]}</span>}
                      </div>
                      
                      <div>
                        <span className={viewLabelClass}>Barcode</span>
                        <span className={`${viewValueClass} font-mono-num`}>{selectedRow.barcode || '-'}</span>
                      </div>
                      <div>
                        <span className={viewLabelClass}>Satuan Dasar</span>
                        <span className={viewValueClass}>{selectedRow.satuan}</span>
                      </div>

                      {selCat && (
                        <>
                          <div className="col-span-2 pt-2 pb-2 border-b border-[var(--color-border)]/50 mt-2">
                            <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Integrasi Akuntansi (COA Kategori)</h4>
                          </div>
                          <div>
                            <span className={viewLabelClass}>Akun Persediaan (Aset)</span>
                            <span className={`${viewValueClass} font-mono-num`}>{selCat.coa_persediaan_kode || '—'}</span>
                          </div>
                          <div>
                            <span className={viewLabelClass}>Akun HPP (Beban)</span>
                            <span className={`${viewValueClass} font-mono-num`}>{selCat.coa_hpp_kode || '—'}</span>
                          </div>
                          <div className="col-span-2">
                            <span className={viewLabelClass}>Akun Penjualan Barang (Pendapatan)</span>
                            <span className={`${viewValueClass} font-mono-num`}>{selCat.coa_penjualan_barang_kode || '—'}</span>
                          </div>
                        </>
                      )}
                  
                  {/* Spesifikasi Panel (Hanya Fisik/Rakitan) */}
                  {selectedRow.jenis !== 'JASA' && (
                    <>
                      <div className="col-span-2 pt-2 pb-2 border-b border-[var(--color-border)]/50 mt-2">
                        <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Spesifikasi</h4>
                      </div>
                      <div><span className={viewLabelClass}>Merek</span><span className={viewValueClass}>{selectedRow.merek || '-'}</span></div>
                      <div><span className={viewLabelClass}>Model / Tipe</span><span className={viewValueClass}>{selectedRow.model || '-'}</span></div>
                      <div><span className={viewLabelClass}>Warna</span><span className={viewValueClass}>{selectedRow.warna || '-'}</span></div>
                      <div><span className={viewLabelClass}>Ukuran</span><span className={viewValueClass}>{selectedRow.ukuran || '-'}</span></div>
                      <div className="col-span-2">
                        <span className={viewLabelClass}>Spesifikasi Tambahan</span>
                        <span className={viewValueClass}>{selectedRow.spesifikasi || '-'}</span>
                      </div>
                    </>
                  )}

                  <div className="col-span-2 pt-2 pb-2 border-b border-[var(--color-border)]/50 mt-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Nilai & Stok Sistem</h4>
                  </div>
                  
                  <div className="bg-[var(--color-bg-alt)] p-4 rounded-xl border border-[var(--color-border)]">
                    <span className={viewLabelClass}>Stok Fisik Tersedia</span>
                    {selectedRow.jenis === INV_JENIS.JASA ? (
                      <span className="text-lg font-bold text-[var(--color-disabled)]">N/A</span>
                    ) : (
                      <div className="mt-1">
                        <StokBadge qty={selectedRow.stok_qty} satuan={selectedRow.satuan} jenis={selectedRow.jenis} />
                      </div>
                    )}
                  </div>
                  <div className="bg-[var(--color-bg-alt)] p-4 rounded-xl border border-[var(--color-border)]">
                    <span className={viewLabelClass}>Harga Beli Rata-Rata (WA)</span>
                    <span className="text-xl font-black text-[var(--color-foreground)] font-mono-num">{formatRp(selectedRow.harga_beli_wa)}</span>
                  </div>
                </div>
              );
            })()}
          </div>
        </div>
      )}

          {rightPanelMode === 'edit' && (
            <div className="flex-1 flex flex-col min-h-0 bg-[var(--color-card)] fade-in">
              <div className="px-6 py-4 border-b border-[var(--color-border)] bg-[var(--color-bg)] flex justify-between items-center sticky top-0 z-10 shadow-sm">
                <h3 className="font-extrabold text-lg text-[var(--color-primary)]">
                  {selectedRow?.kode ? 'Edit Item' : 'Buat Item Baru'}
                </h3>
                <div className="flex gap-2">
                  <Button variant="outline" onClick={() => selectedRow ? setRightPanelMode('view') : setRightPanelMode('empty')} className="shadow-sm">Batal</Button>
                  <Button onClick={handleSave} loading={saving} disabled={saving} className="shadow-sm min-w-[100px]">Simpan</Button>
                </div>
              </div>
              
              <div className="flex-1 overflow-y-auto custom-scrollbar p-6">
                <div className="max-w-2xl space-y-8 pb-10">
                  
                  {/* Identifikasi */}
                  <section>
                    <h4 className={sectionTitle + " mt-0"}>Identifikasi Utama</h4>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Kode Item {selectedRow?.kode ? '🔒' : (form.kode ? '(Manual)' : '(Opsional)')}</label>
                        {selectedRow?.kode ? (
                          <input type="text" className={inputDisabledClass} value={form.kode} disabled readOnly />
                        ) : (
                          <input type="text" maxLength={50} className={inputClass} value={form.kode} placeholder="Kosongkan untuk otomatis" onChange={(e) => setForm(p => ({ ...p, kode: e.target.value.toUpperCase() }))} />
                        )}
                      </div>
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Jenis Item {selectedRow?.has_transaction ? '🔒' : <span className="text-[var(--color-error)]">*</span>}</label>
                        {selectedRow?.has_transaction ? (
                          <input type="text" className={inputDisabledClass} value={JENIS_CONFIG[form.jenis]?.label || form.jenis} disabled readOnly />
                        ) : (
                          <select className={inputClass} value={form.jenis} onChange={(e) => setForm(p => ({ ...p, jenis: e.target.value }))}>
                            <option value="FISIK">Barang Fisik (Material / Perkakas)</option>
                            <option value="JASA">Jasa / Biaya Langsung Non-Stok</option>
                            <option value="RAKITAN">Barang Rakitan</option>
                          </select>
                        )}
                        {form.jenis === 'FISIK' && (
                          <p className="text-xs text-[var(--color-muted)] mt-1.5 font-medium leading-relaxed">
                            📦 <strong>Barang Fisik:</strong> Material atau perlengkapan berwujud yang dilacak mutasi fisiknya (masuk stok gudang jika non-proyek, atau otomatis <em>Ghost Movement</em> jika ditujukan ke proyek).
                          </p>
                        )}
                        {form.jenis === 'JASA' && (
                          <p className="text-xs text-amber-700 dark:text-amber-300 mt-1.5 font-medium leading-relaxed">
                            🛠️ <strong>Jasa / Non-Stok:</strong> Layanan pihak ketiga, subkontraktor, atau belanja habis pakai langsung tanpa pencatatan kartu stok gudang (langsung diakui sebagai beban).
                          </p>
                        )}
                        {form.jenis === 'RAKITAN' && (
                          <p className="text-xs text-[var(--color-primary)] mt-1.5 font-medium leading-relaxed">
                            🧩 <strong>Barang Rakitan:</strong> Diperlakukan sebagai barang jadi fisik hasil perakitan (BOM komponen otomatis belum aktif).
                          </p>
                        )}
                      </div>
                      <div className="col-span-2">
                        <label className={labelClass}>Nama Item <span className="text-[var(--color-error)]">*</span></label>
                        <input
                          type="text"
                          maxLength={100}
                          className={`${inputClass} ${duplicateCheck?.type === 'exact' ? 'border-[var(--color-amber)] ring-1 ring-[var(--color-amber)]' : ''}`}
                          value={form.nama}
                          placeholder="Nama lengkap..."
                          onChange={(e) => {
                            const val = e.target.value.toUpperCase();
                            setForm(p => ({ ...p, nama: val }));
                            if (!selectedRow?.kode) {
                              setSearch(val);
                            }
                          }}
                        />
                        {duplicateCheck && (
                          <div className={`mt-1 text-[11px] font-medium flex flex-wrap items-center gap-1.5 ${
                            duplicateCheck.type === 'exact'
                              ? 'text-[var(--color-amber-dark)] dark:text-amber-300'
                              : 'text-[var(--color-muted)]'
                          }`}>
                            <span>{duplicateCheck.type === 'exact' ? '⚠️' : 'ℹ️'}</span>
                            <span>{duplicateCheck.message}</span>
                            {duplicateCheck.type === 'exact' && (
                              <button
                                type="button"
                                onClick={() => handleSelectRow(duplicateCheck.item)}
                                className="ml-1 text-[var(--color-blue)] underline hover:font-bold cursor-pointer"
                              >
                                Buka Item Ini
                              </button>
                            )}
                          </div>
                        )}
                      </div>
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Satuan Dasar <span className="text-[var(--color-error)]">*</span></label>
                        <input type="text" maxLength={20} className={inputClass} value={form.satuan} placeholder="pcs, m, kg..." onChange={(e) => setForm(p => ({ ...p, satuan: e.target.value.toLowerCase() }))} />
                      </div>
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Status Item</label>
                        <select className={inputClass} value={form.is_active} onChange={(e) => setForm(p => ({ ...p, is_active: Number(e.target.value) }))}>
                          <option value={1}>✅ Aktif</option>
                          <option value={0}>❌ Nonaktif / di-Arsip</option>
                        </select>
                      </div>
                      <div className="col-span-2">
                        <label className={labelClass}>
                          Kategori Inventori <span className="text-[var(--color-error)]">*</span>
                          {selectedRow && (Number(selectedRow.stok_qty) > 0) && (
                            <span className="ml-2 text-xs font-normal text-[var(--color-warning)] bg-[var(--color-amber-light)] px-2 py-0.5 rounded">
                              🔒 Terkunci (Ada Saldo Stok: {selectedRow.stok_qty} {selectedRow.satuan})
                            </span>
                          )}
                        </label>
                        {selectedRow && (Number(selectedRow.stok_qty) > 0) ? (
                          <div>
                            <input
                              type="text"
                              disabled
                              className={inputDisabledClass}
                              value={
                                categories.find(c => c.kode === form.category_kode)?.nama 
                                ? `${categories.find(c => c.kode === form.category_kode)?.nama} (${form.category_kode})`
                                : form.category_kode
                              }
                            />
                            <p className="text-[11px] text-[var(--color-text-muted)] mt-1">
                              Sesuai PSAK 14, kategori tidak dapat diubah selama item masih memiliki saldo fisik atau nilai valuasi persediaan di neraca.
                            </p>
                          </div>
                        ) : (
                          <SearchableSelect
                            value={form.category_kode || ''}
                            onChange={(val) => setForm((p) => ({ ...p, category_kode: val }))}
                            options={categories
                              .filter(c => c.is_active !== 0 || c.kode === form.category_kode)
                              .map(c => ({ 
                                value: c.kode, 
                                label: c.is_active === 0 ? `${c.nama} (Nonaktif)` : c.nama 
                              }))
                            }
                            placeholder="Pilih Kategori"
                          />
                        )}
                      </div>
                    </div>
                  </section>

                  {/* Spesifikasi Fisik (Poka-Yoke: Sembunyikan jika JASA) */}
                  <section className={`transition-opacity duration-300 ${isJasa ? 'opacity-30 pointer-events-none' : ''}`}>
                    <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2 mb-4">
                      <h4 className="text-sm font-bold text-[var(--color-primary)]">Data Fisik & Spesifikasi</h4>
                      {isJasa && <span className="text-[10px] font-bold text-[var(--color-warning)] bg-[var(--color-amber-light)] px-2 py-0.5 rounded">Dimatikan untuk Jasa</span>}
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Barcode</label>
                        <input type="text" maxLength={50} className={isJasa ? inputDisabledClass : inputClass} disabled={isJasa} value={form.barcode} onChange={(e) => setForm(p => ({ ...p, barcode: e.target.value.toUpperCase() }))} />
                      </div>
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Harga Beli WA Sistem (Rp)</label>
                        <CurrencyInput  min="0" className={`${inputClass} font-mono-num`} value={form.harga_beli_wa} placeholder="0" onChange={(e) => setForm(p => ({ ...p, harga_beli_wa: e.target.value }))} />
                      </div>
                      
                      <div className="col-span-2 flex items-center gap-2 mt-2 p-3 bg-[var(--color-bg-alt)] rounded-lg border border-[var(--color-border)]">
                        <input type="checkbox" id="has_specs" className="w-4 h-4 rounded border-[var(--color-border)] text-[var(--color-primary)] focus:ring-[var(--color-primary)]" 
                          checked={hasSpecs} onChange={(e) => setHasSpecs(e.target.checked)} disabled={isJasa} />
                        <label htmlFor="has_specs" className="text-sm font-bold text-[var(--color-primary)] select-none cursor-pointer">
                          Tambahkan Spesifikasi Detail (Merek, Warna, dll)
                        </label>
                      </div>

                      {hasSpecs && (
                        <div className="col-span-2 grid grid-cols-2 gap-4 fade-in">
                          <div>
                            <label className={labelClass}>Merek</label>
                            <input type="text" maxLength={50} list="list-merek" className={inputClass} value={form.merek} onChange={(e) => setForm(p => ({ ...p, merek: e.target.value.toUpperCase() }))} disabled={isJasa} />
                          </div>
                          <div>
                            <label className={labelClass}>Model/Tipe</label>
                            <input type="text" maxLength={50} list="list-model" className={inputClass} value={form.model} onChange={(e) => setForm(p => ({ ...p, model: e.target.value.toUpperCase() }))} disabled={isJasa} />
                          </div>
                          <div>
                            <label className={labelClass}>Warna</label>
                            <input type="text" maxLength={50} list="list-warna" className={inputClass} value={form.warna} onChange={(e) => setForm(p => ({ ...p, warna: e.target.value.toUpperCase() }))} disabled={isJasa} />
                          </div>
                          <div>
                            <label className={labelClass}>Ukuran</label>
                            <input type="text" maxLength={50} list="list-ukuran" className={inputClass} value={form.ukuran} onChange={(e) => setForm(p => ({ ...p, ukuran: e.target.value.toUpperCase() }))} disabled={isJasa} />
                          </div>
                          <div className="col-span-2">
                            <label className={labelClass}>Spesifikasi Teknis Lainnya</label>
                            <input type="text" maxLength={255} className={inputClass} value={form.spesifikasi} onChange={(e) => setForm(p => ({ ...p, spesifikasi: e.target.value.toUpperCase() }))} disabled={isJasa} />
                          </div>
                        </div>
                      )}
                    </div>
                  </section>
                  
                </div>
              </div>
            </div>
          )}

          </div>
        </div>
      </div>

      <datalist id="list-merek">{uniqueMerek.map(x => <option key={x} value={x} />)}</datalist>
      <datalist id="list-model">{uniqueModel.map(x => <option key={x} value={x} />)}</datalist>
      <datalist id="list-warna">{uniqueWarna.map(x => <option key={x} value={x} />)}</datalist>
      <datalist id="list-ukuran">{uniqueUkuran.map(x => <option key={x} value={x} />)}</datalist>
    </div>
  );
}
