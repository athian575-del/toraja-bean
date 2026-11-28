// =======================================================================
// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
// This file is physically locked. Editing will cause Permission Denied.
// =======================================================================
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Button, SearchableSelect, Modal, CurrencyInput } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getVendors, createVendor, updateVendor, deleteVendor, getPaymentTerms, createPaymentTerm
} from '../api/partner';
import { getCoaList } from '../api/coa';
import { exportMasterDataPdf } from '../api/reports';

const inputClass = 'w-full px-3.5 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] focus:border-transparent transition-all shadow-sm';
const inputDisabledClass = 'w-full px-3.5 py-2 bg-black/5 dark:bg-white/5 border border-[var(--color-border)]/50 rounded-lg text-sm text-[var(--color-muted)] cursor-not-allowed font-medium';
const labelClass = 'block text-xs font-semibold text-[var(--color-muted)] mb-1.5 uppercase tracking-wider';
const viewLabelClass = 'block text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wider mb-1';
const viewValueClass = 'text-sm font-semibold text-[var(--color-text)]';

// Helper visual formatting (tanda strip '-' untuk mempermudah pembacaan mata, tidak disimpan ke database)
const formatPhoneVisual = (val) => {
  if (!val) return '';
  const clean = String(val).replace(/\D/g, '');
  return clean.replace(/(\d{4})(?=\d)/g, '$1-');
};

const formatBankVisual = (val) => {
  if (!val) return '';
  const clean = String(val).replace(/\D/g, '');
  return clean.replace(/(\d{4})(?=\d)/g, '$1-');
};

export default function VendorsPage() {
  const { toast } = useToast();
  
  // Data Master
  const [vendors, setVendors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [coaList, setCoaList] = useState([]);
  const [paymentTerms, setPaymentTerms] = useState([]);
  
  // Filter & Search
  const [search, setSearch] = useState('');
  const [filterPkp, setFilterPkp] = useState('ALL'); // 'ALL' | 'PKP' | 'NON_PKP'

  const copyToClipboard = useCallback((text, label) => {
    if (!text) return;
    navigator.clipboard.writeText(text);
    toast(`${label} disalin!`, 'info');
  }, [toast]);
  
  // UX Pro Max Panel State
  const [rightPanelMode, setRightPanelMode] = useState('empty'); // 'empty' | 'view' | 'edit'
  const [selectedVendor, setSelectedVendor] = useState(null);
  
  // Payment Term Modal State
  const [termModalOpen, setTermModalOpen] = useState(false);
  const [termForm, setTermForm] = useState({ kode: '', hari_jatuh_tempo: 0 });
  const [termSaving, setTermSaving] = useState(false);
  
  // Form & Delete State
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const emptyForm = useMemo(() => ({ 
    kode: '', nama: '', kontak_nama: '', kontak_jabatan: '', no_telp: '', email: '',
    npwp: '', is_pkp: false, default_wht_jenis: '', nominal_limit_kredit: '',
    bank_nama: '', bank_rekening: '', bank_atas_nama: '',
    alamat: '', kota: '', provinsi: '', kode_pos: '',
    default_coa_kode: '', payment_term_kode: ''
  }), []);
  const [form, setForm] = useState(emptyForm);
  const [initialForm, setInitialForm] = useState(null);

  const isDirty = useMemo(() => {
    if (rightPanelMode !== 'edit' || !initialForm) return false;
    return Object.keys(initialForm).some(k => form[k] !== initialForm[k]);
  }, [form, rightPanelMode, initialForm]);

  useEffect(() => {
    const handleBeforeUnload = (e) => {
      if (rightPanelMode === 'edit' && isDirty) {
        e.preventDefault();
        e.returnValue = '';
      }
    };
    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [rightPanelMode, isDirty]);

  const loadData = useCallback(() => {
    setLoading(true);
    Promise.all([getVendors(), getCoaList(), getPaymentTerms()])
      .then(([vRes, cRes, pRes]) => {
        setVendors(Array.isArray(vRes) ? vRes : (vRes.data || []));
        setCoaList(Array.isArray(cRes) ? cRes : (cRes.data || []));
        setPaymentTerms(Array.isArray(pRes) ? pRes : (pRes.data || []));
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadData, 0);
    return () => window.clearTimeout(timer);
  }, [loadData]);

  const pkpCount = useMemo(() => vendors.filter(v => v.is_pkp === 1).length, [vendors]);
  const nonPkpCount = useMemo(() => vendors.filter(v => v.is_pkp !== 1).length, [vendors]);

  const filteredVendors = useMemo(() => {
    let list = vendors;
    if (filterPkp === 'PKP') {
      list = list.filter(v => v.is_pkp === 1);
    } else if (filterPkp === 'NON_PKP') {
      list = list.filter(v => v.is_pkp !== 1);
    }
    if (!search) return list;
    const s = search.toLowerCase();
    return list.filter(v => 
      (v.nama || '').toLowerCase().includes(s) || 
      (v.kode || '').toLowerCase().includes(s) ||
      (v.kontak_nama || '').toLowerCase().includes(s) ||
      (v.kota || '').toLowerCase().includes(s) ||
      (v.no_telp || '').toLowerCase().includes(s)
    );
  }, [vendors, search, filterPkp]);

  const similarVendors = useMemo(() => {
    if (selectedVendor?.kode) return [];
    const query = (form.nama || '').trim().toLowerCase();
    if (query.length < 2) return [];
    return vendors
      .filter(v => (v.nama || '').toLowerCase().includes(query))
      .slice(0, 5);
  }, [vendors, form.nama, selectedVendor]);

  const coaOptions = useMemo(() => {
    return coaList.map(c => ({ value: c.kode, label: `${c.kode} - ${c.nama}` }));
  }, [coaList]);

  const handleSelectRow = (row) => {
    if (rightPanelMode === 'edit' && isDirty) {
      const confirmLeave = window.confirm('Ada perubahan data vendor yang belum disimpan. Tinggalkan perubahan dan pilih vendor lain?');
      if (!confirmLeave) return;
    }
    setSelectedVendor(row);
    setConfirmDelete(false);
    setRightPanelMode('view');
  };

  const openAdd = () => {
    if (rightPanelMode === 'edit' && isDirty) {
      const confirmLeave = window.confirm('Ada perubahan data vendor yang belum disimpan. Tinggalkan perubahan untuk menambah vendor baru?');
      if (!confirmLeave) return;
    }
    setSelectedVendor(null);
    setConfirmDelete(false);
    setForm(emptyForm);
    setInitialForm(emptyForm);
    setRightPanelMode('edit');
  };

  const openEdit = () => {
    if (!selectedVendor) return;
    setConfirmDelete(false);
    const initialData = {
      kode: selectedVendor.kode || '',
      nama: selectedVendor.nama || '',
      kontak_nama: selectedVendor.kontak_nama || '',
      kontak_jabatan: selectedVendor.kontak_jabatan || '',
      no_telp: selectedVendor.no_telp ? String(selectedVendor.no_telp).replace(/[^\d+]/g, '') : '',
      email: selectedVendor.email || '',
      npwp: selectedVendor.npwp || '',
      is_pkp: selectedVendor.is_pkp === 1,
      default_wht_jenis: selectedVendor.default_wht_jenis || '',
      nominal_limit_kredit: selectedVendor.nominal_limit_kredit ? String(selectedVendor.nominal_limit_kredit) : '',
      bank_nama: selectedVendor.bank_nama || '',
      bank_rekening: selectedVendor.bank_rekening ? String(selectedVendor.bank_rekening).replace(/\D/g, '') : '',
      bank_atas_nama: selectedVendor.bank_atas_nama || '',
      alamat: selectedVendor.alamat || '',
      kota: selectedVendor.kota || '',
      provinsi: selectedVendor.provinsi || '',
      kode_pos: selectedVendor.kode_pos || '',
      default_coa_kode: selectedVendor.default_coa_kode || '',
      payment_term_kode: selectedVendor.payment_term_kode || '',
    };
    setForm(initialData);
    setInitialForm(initialData);
    setRightPanelMode('edit');
  };

  const handleCancel = () => {
    if (isDirty) {
      const confirmCancel = window.confirm('Perubahan data vendor belum disimpan. Batalkan dan buang perubahan?');
      if (!confirmCancel) return;
    }
    setInitialForm(null);
    if (selectedVendor) {
      setRightPanelMode('view');
    } else {
      setRightPanelMode('empty');
    }
  };

  const handleDelete = async () => {
    if (!selectedVendor?.kode) return;
    setDeleting(true);
    try {
      await deleteVendor(selectedVendor.kode);
      toast(`Vendor "${selectedVendor.nama}" berhasil dinonaktifkan`, 'success');
      setSelectedVendor(null);
      setRightPanelMode('empty');
      setConfirmDelete(false);
      loadData();
    } catch (e) {
      toast(e?.message || 'Gagal menonaktifkan vendor', 'error');
    } finally {
      setDeleting(false);
    }
  };

  const handleSaveTerm = async (e) => {
    if (e && e.preventDefault) e.preventDefault();
    const kode = (termForm.kode || '').trim().toUpperCase();
    if (!kode) {
      toast('Kode termin wajib diisi', 'error');
      return;
    }
    const hari = parseInt(termForm.hari_jatuh_tempo, 10);
    if (isNaN(hari) || hari < 0) {
      toast('Hari jatuh tempo tidak boleh negatif', 'error');
      return;
    }
    setTermSaving(true);
    try {
      await createPaymentTerm({ kode, hari_jatuh_tempo: hari });
      toast(`Termin ${kode} berhasil ditambahkan`, 'success');
      const updatedTerms = await getPaymentTerms();
      const termList = Array.isArray(updatedTerms) ? updatedTerms : (updatedTerms.data || []);
      setPaymentTerms(termList);
      setForm(p => ({ ...p, payment_term_kode: kode }));
      setTermModalOpen(false);
      setTermForm({ kode: '', hari_jatuh_tempo: 0 });
    } catch (err) {
      toast(err?.message || 'Gagal menyimpan termin pembayaran', 'error');
    } finally {
      setTermSaving(false);
    }
  };

  const handleSave = async () => {
    if (!form.nama) { toast('Nama wajib diisi', 'error'); return; }
    if (form.nominal_limit_kredit && Number(form.nominal_limit_kredit) < 0) {
      toast('Limit kredit tidak boleh bernilai negatif', 'error');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        nama: form.nama, 
        kontak_nama: form.kontak_nama,
        kontak_jabatan: form.kontak_jabatan,
        no_telp: form.no_telp ? String(form.no_telp).replace(/[^\d+]/g, '') : '', 
        email: form.email,
        alamat: form.alamat,
        kota: form.kota,
        provinsi: form.provinsi,
        kode_pos: form.kode_pos,
        npwp: form.npwp,
        bank_nama: form.bank_nama,
        bank_rekening: form.bank_rekening ? String(form.bank_rekening).replace(/\D/g, '') : '',
        bank_atas_nama: form.bank_atas_nama,
        default_coa_kode: form.default_coa_kode,
        payment_term_kode: form.payment_term_kode,
        nominal_limit_kredit: form.nominal_limit_kredit ? Number(form.nominal_limit_kredit) : 0,
        is_pkp: form.is_pkp ? 1 : 0,
        default_wht_jenis: form.default_wht_jenis
      };

      if (!selectedVendor?.kode && form.kode) payload.kode = form.kode;

      if (selectedVendor?.kode) {
        await updateVendor(selectedVendor.kode, payload);
        toast('Vendor berhasil diperbarui', 'success');
        setSelectedVendor({ ...selectedVendor, ...payload });
        setInitialForm(null);
        setRightPanelMode('view');
      } else {
        await createVendor(payload);
        toast('Vendor berhasil ditambahkan', 'success');
        setInitialForm(null);
        setRightPanelMode('empty');
      }
      loadData();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan vendor', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="h-full flex flex-col min-h-0 fade-in">
      <div className="mb-4 flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-[var(--color-text)] tracking-tight">Data Vendor</h1>
          <p className="text-sm text-[var(--color-muted)] mt-1">Kelola data pemasok / vendor dan limit kreditnya.</p>
        </div>
        <div className="flex gap-2 shrink-0">
          <Button variant="secondary" onClick={() => exportMasterDataPdf('vendors')} className="shadow-sm">Unduh PDF</Button>
          <Button onClick={openAdd} className="shadow-sm">+ Tambah Vendor</Button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 flex-1 min-h-0">
        {/* Kolom Kiri: Navigasi dan Daftar (Client-Side Filtering) */}
        <div className="md:col-span-1 flex flex-col min-h-[400px]">
          <div className="flex-1 flex flex-col overflow-hidden bg-[var(--color-card)] rounded-xl shadow-sm relative h-full min-h-0">
            <div className="p-3 border-b border-[var(--color-border)]/50 shrink-0 z-10 bg-[var(--color-card)]/90 backdrop-blur-sm space-y-2.5">
            <div className="relative">
              <input 
              type="text" 
              placeholder="Cari vendor, kontak, kota..." 
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-8 pr-7 py-2 bg-black/5 dark:bg-white/5 border border-[var(--color-border)]/40 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-all"
              />
              <span className="absolute left-2.5 top-2 text-xs text-[var(--color-muted)]">🔍</span>
              {search && (
                <button 
                  type="button"
                  onClick={() => setSearch('')}
                  className="absolute right-2 top-2 text-xs text-[var(--color-muted)] hover:text-[var(--color-text)] p-0.5 rounded"
                >
                  ✕
                </button>
              )}
            </div>

            <div className="flex gap-1.5 text-xs">
              <button
                type="button"
                onClick={() => setFilterPkp('ALL')}
                className={`px-2 py-1 rounded-md font-semibold text-[11px] transition-all ${filterPkp === 'ALL' ? 'bg-[var(--color-primary)] text-white shadow-xs' : 'bg-black/5 dark:bg-white/5 text-[var(--color-muted)] hover:text-[var(--color-text)]'}`}
              >
                Semua ({vendors.length})
              </button>
              <button
                type="button"
                onClick={() => setFilterPkp('PKP')}
                className={`px-2 py-1 rounded-md font-semibold text-[11px] transition-all ${filterPkp === 'PKP' ? 'bg-blue-600 text-white shadow-xs' : 'bg-black/5 dark:bg-white/5 text-[var(--color-muted)] hover:text-[var(--color-text)]'}`}
              >
                PKP ({pkpCount})
              </button>
              <button
                type="button"
                onClick={() => setFilterPkp('NON_PKP')}
                className={`px-2 py-1 rounded-md font-semibold text-[11px] transition-all ${filterPkp === 'NON_PKP' ? 'bg-neutral-600 text-white shadow-xs' : 'bg-black/5 dark:bg-white/5 text-[var(--color-muted)] hover:text-[var(--color-text)]'}`}
              >
                Non-PKP ({nonPkpCount})
              </button>
            </div>
            <div className="text-[10px] text-[var(--color-muted)] mt-2 font-medium flex justify-between">
              <span>{filteredVendors.length} Vendor Ditemukan</span>
              {loading && <span className="animate-pulse text-[var(--color-blue-light)]">Memuat...</span>}
            </div>
          </div>
          
          <div className="flex-1 overflow-y-auto custom-scrollbar p-2 space-y-1.5">
            {filteredVendors.map(v => {
              const isSelected = selectedVendor?.kode === v.kode;
              return (
              <div 
                key={v.kode} 
                onClick={() => handleSelectRow(v)}
                className={`p-3 rounded-xl cursor-pointer transition-all duration-200 border ${isSelected ? 'bg-[var(--color-primary)]/10 border-[var(--color-primary)]/30 border-l-4 border-l-[var(--color-primary)] shadow-xs' : 'border-transparent hover:bg-black/5 dark:hover:bg-white/5'}`}
              >
                <div className="flex justify-between items-start gap-2 mb-1.5">
                  <div className="flex items-center gap-2 min-w-0">
                    <div className={`w-6 h-6 rounded-md shrink-0 flex items-center justify-center font-bold text-[10px] ${isSelected ? 'bg-[var(--color-primary)] text-white' : 'bg-black/5 dark:bg-white/10 text-[var(--color-muted)]'}`}>
                      {v.nama.charAt(0).toUpperCase()}
                    </div>
                    <span className={`font-bold text-sm truncate ${isSelected ? 'text-[var(--color-primary)]' : 'text-[var(--color-text)]'}`}>
                    {v.nama}
                  </span>
                </div>
                  {v.is_pkp === 1 && <span className="text-[9px] font-extrabold px-1.5 py-0.5 rounded bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800 shrink-0">PKP</span>}
                </div>
                <div className="flex justify-between items-center text-xs text-[var(--color-muted)] pl-8">
                  <span className="font-mono-num">{v.kode}</span>
                  <span>{v.kota || '-'}</span>
                </div>
              </div>
              );
            })}
            {!loading && filteredVendors.length === 0 && (
              <div className="text-center py-10 text-sm text-[var(--color-muted)]">
                Tidak ada data vendor.
              </div>
            )}
          </div>
          </div>
        </div>

        {/* Kolom Kanan: Detail & Form */}
        <div className="md:col-span-2 flex flex-col min-h-[400px]">
          <div className="flex-1 flex flex-col overflow-hidden bg-[var(--color-card)] rounded-xl shadow-sm relative h-full min-h-0">
          
          {rightPanelMode === 'empty' && (
            <div className="flex-1 flex flex-col items-center justify-center text-[var(--color-muted)] p-8 text-center fade-in">
              <div className="w-16 h-16 rounded-2xl bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-3xl mb-4 shadow-xs">
                🏢
              </div>
              <h3 className="text-lg font-extrabold text-[var(--color-text)] mb-1.5">Pilih atau Tambah Vendor</h3>
              <p className="text-sm max-w-sm mb-5 text-[var(--color-muted)]">Pilih salah satu vendor pada daftar di samping untuk melihat detail, atau buat vendor baru.</p>
              <Button onClick={openAdd} className="shadow-sm">+ Tambah Vendor Baru</Button>
            </div>
          )}

          {rightPanelMode === 'view' && selectedVendor && (
            <div className="flex-1 overflow-y-auto custom-scrollbar p-6 fade-in relative">
              <div className="absolute top-6 right-6 flex items-center gap-2">
                <Button variant="outline" onClick={openEdit} className="text-xs px-3 py-1.5 h-auto">✏️ Edit Data</Button>
                {confirmDelete ? (
                  <div className="flex items-center gap-1">
                    <button
                      onClick={handleDelete}
                      disabled={deleting}
                      className="text-xs font-semibold text-[var(--color-red)] bg-[var(--color-red-light)] hover:opacity-90 px-2.5 py-1.5 rounded-md transition-opacity"
                    >
                      {deleting ? '…' : 'Ya, Nonaktifkan'}
                    </button>
                    <button
                      onClick={() => setConfirmDelete(false)}
                      disabled={deleting}
                      className="text-xs font-semibold text-[var(--color-muted)] hover:text-[var(--color-text)] px-2 py-1.5 rounded-md transition-colors"
                    >
                      Batal
                    </button>
                  </div>
                ) : (
                  <Button
                    variant="ghost"
                    onClick={() => setConfirmDelete(true)}
                    className="text-xs px-3 py-1.5 h-auto text-[var(--color-red)] hover:bg-[var(--color-red-light)]"
                  >
                    Nonaktifkan
                  </Button>
                )}
              </div>
              
              <div className="max-w-2xl">
                <div className="flex items-center gap-3 mb-6">
                  <div className="w-12 h-12 rounded-xl bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-xl border border-[var(--color-primary)]/20 shadow-sm">
                    {selectedVendor.nama.charAt(0).toUpperCase()}
                  </div>
                  <div>
                    <h3 className="text-xl font-extrabold text-[var(--color-primary)] tracking-tight">{selectedVendor.nama}</h3>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="font-mono-num text-xs font-bold px-2 py-0.5 rounded-md bg-black/5 dark:bg-white/10 text-[var(--color-text)]">
                        {selectedVendor.kode}
                      </span>
                      {selectedVendor.is_pkp === 1 && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-blue-50 text-blue-700 border border-blue-200">
                          PKP Valid
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Highlight KPI Cards */}
                <div className="grid grid-cols-3 gap-3 mb-6">
                  <div className="p-3.5 rounded-xl bg-black/[0.02] dark:bg-white/[0.02] border border-[var(--color-border)]">
                    <span className="block text-[10px] font-bold uppercase tracking-wider text-[var(--color-muted)] mb-1">Limit Kredit</span>
                    <span className="font-mono-num font-bold text-sm text-[var(--color-text)]">
                      {selectedVendor.nominal_limit_kredit ? `Rp ${new Intl.NumberFormat('id-ID').format(selectedVendor.nominal_limit_kredit)}` : 'Tanpa Batas'}
                    </span>
                  </div>
                  <div className="p-3.5 rounded-xl bg-black/[0.02] dark:bg-white/[0.02] border border-[var(--color-border)]">
                    <span className="block text-[10px] font-bold uppercase tracking-wider text-[var(--color-muted)] mb-1">Termin Bayar</span>
                    <span className="font-bold text-sm text-[var(--color-text)]">
                      {selectedVendor.payment_term_kode || 'TUNAI'}
                    </span>
                  </div>
                  <div className="p-3.5 rounded-xl bg-black/[0.02] dark:bg-white/[0.02] border border-[var(--color-border)]">
                    <span className="block text-[10px] font-bold uppercase tracking-wider text-[var(--color-muted)] mb-1">Pajak WHT (PPh)</span>
                    <span className="font-bold text-sm text-[var(--color-text)]">
                      {selectedVendor.default_wht_jenis ? selectedVendor.default_wht_jenis.replace('_', ' ') : 'Tanpa Pemotongan'}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-x-8 gap-y-6 bg-white dark:bg-black/20 p-6 rounded-2xl border border-[var(--color-border)] shadow-sm">
                  <div className="col-span-2 pb-2 border-b border-[var(--color-border)]/50">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Informasi Kontak</h4>
                  </div>
                  
                  <div>
                    <span className={viewLabelClass}>Kontak Person</span>
                    <span className={viewValueClass}>{selectedVendor.kontak_nama || '-'} {selectedVendor.kontak_jabatan ? `(${selectedVendor.kontak_jabatan})` : ''}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Telepon</span>
                    <div className="flex items-center gap-1.5">
                      <span className={`${viewValueClass} font-mono-num`}>{formatPhoneVisual(selectedVendor.no_telp) || '-'}</span>
                      {selectedVendor.no_telp && (
                        <button type="button" onClick={() => copyToClipboard(String(selectedVendor.no_telp).replace(/[^\d+]/g, ''), 'No. Telepon (Angka Bersih)')} className="text-xs text-[var(--color-muted)] hover:text-[var(--color-primary)] p-0.5" title="Salin No. Telepon">📋</button>
                      )}
                    </div>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Email</span>
                    <div className="flex items-center gap-1.5">
                      <span className={viewValueClass}>{selectedVendor.email || '-'}</span>
                      {selectedVendor.email && (
                        <button type="button" onClick={() => copyToClipboard(selectedVendor.email, 'Email')} className="text-xs text-[var(--color-muted)] hover:text-[var(--color-primary)] p-0.5" title="Salin Email">📋</button>
                      )}
                    </div>
                  </div>
                  <div>
                    <span className={viewLabelClass}>NPWP</span>
                    <div className="flex items-center gap-1.5">
                      <span className={`${viewValueClass} font-mono-num`}>{selectedVendor.npwp || '-'}</span>
                      {selectedVendor.npwp && (
                        <button type="button" onClick={() => copyToClipboard(selectedVendor.npwp, 'NPWP')} className="text-xs text-[var(--color-muted)] hover:text-[var(--color-primary)] p-0.5" title="Salin NPWP">📋</button>
                      )}
                    </div>
                  </div>

                  <div className="col-span-2 pt-2 pb-2 border-b border-[var(--color-border)]/50 mt-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Lokasi</h4>
                  </div>

                  <div className="col-span-2">
                    <span className={viewLabelClass}>Alamat Lengkap</span>
                    <span className={viewValueClass}>{selectedVendor.alamat || '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Kota & Provinsi</span>
                    <span className={viewValueClass}>{selectedVendor.kota || '-'}, {selectedVendor.provinsi || '-'} {selectedVendor.kode_pos}</span>
                  </div>

                  <div className="col-span-2 pt-2 pb-2 border-b border-[var(--color-border)]/50 mt-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Keuangan & Pajak</h4>
                  </div>
                  
                  <div>
                    <span className={viewLabelClass}>Limit Kredit</span>
                    <span className={`${viewValueClass} font-mono-num`}>{selectedVendor.nominal_limit_kredit ? `Rp ${new Intl.NumberFormat('id-ID').format(selectedVendor.nominal_limit_kredit)}` : '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Termin Pembayaran</span>
                    <span className={viewValueClass}>{selectedVendor.payment_term_kode || '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Akun Default (COA)</span>
                    <span className={viewValueClass}>{selectedVendor.default_coa_kode ? `${selectedVendor.default_coa_kode}` : '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>WHT Default</span>
                    <span className={viewValueClass}>{selectedVendor.default_wht_jenis || '-'}</span>
                  </div>

                  <div className="col-span-2 pt-2 pb-2 border-b border-[var(--color-border)]/50 mt-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-primary)]">Rekening Bank Pembayaran</h4>
                  </div>

                  <div>
                    <span className={viewLabelClass}>Nama Bank</span>
                    <span className={viewValueClass}>{selectedVendor.bank_nama || '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Nomor Rekening</span>
                    <div className="flex items-center gap-2">
                      <span className={`${viewValueClass} font-mono-num font-bold text-base tracking-wide`}>{formatBankVisual(selectedVendor.bank_rekening) || '-'}</span>
                      {selectedVendor.bank_rekening && (
                        <button type="button" onClick={() => copyToClipboard(String(selectedVendor.bank_rekening).replace(/\D/g, ''), 'Nomor Rekening (Angka Bersih)')} className="text-xs px-2 py-0.5 rounded bg-[var(--color-primary)]/10 text-[var(--color-primary)] hover:bg-[var(--color-primary)]/20 transition-colors font-semibold" title="Salin Rekening (Angka Bersih)">📋 Salin</button>
                      )}
                    </div>
                  </div>
                  <div className="col-span-2">
                    <span className={viewLabelClass}>Atas Nama Rekening</span>
                    <span className={viewValueClass}>{selectedVendor.bank_atas_nama || '-'}</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {rightPanelMode === 'edit' && (
            <div className="flex-1 flex flex-col min-h-0 bg-[var(--color-card)] fade-in">
              <div className="px-6 py-4 border-b border-[var(--color-border)] bg-[var(--color-bg)] flex justify-between items-center sticky top-0 z-10 shadow-sm">
                <div className="flex items-center gap-3">
                  <h3 className="font-extrabold text-lg text-[var(--color-primary)]">
                  {selectedVendor?.kode ? 'Edit Data Vendor' : 'Buat Vendor Baru'}
                  </h3>
                  {isDirty && (
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20 animate-pulse">
                      Belum Disimpan
                    </span>
                  )}
                </div>
                <div className="flex gap-2">
                  <Button variant="outline" onClick={handleCancel} className="shadow-sm">Batal</Button>
                  <Button onClick={handleSave} loading={saving} disabled={saving} className="shadow-sm min-w-[100px]">Simpan</Button>
                </div>
              </div>
              
              <div className="flex-1 overflow-y-auto custom-scrollbar p-6">
                <div className="max-w-3xl space-y-6 pb-12">
                  
                  {/* Bagian Identitas */}
                  <section className="p-5 rounded-2xl bg-black/[0.02] dark:bg-white/[0.02] border border-[var(--color-border)] space-y-4">
                    <div className="flex items-center gap-2.5 pb-3 border-b border-[var(--color-border)]">
                      <div className="w-7 h-7 rounded-lg bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-sm font-bold">
                        🏢
                      </div>
                      <div>
                        <h4 className="text-sm font-bold text-[var(--color-text)]">Identitas Vendor</h4>
                        <p className="text-[11px] text-[var(--color-muted)]">Data pokok dan penamaan rekanan pemasok.</p>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Kode Vendor {selectedVendor?.kode ? '🔒 Terkunci' : (form.kode ? '(Manual)' : '*')}</label>
                        {selectedVendor?.kode ? (
                          <input className={inputDisabledClass} value={form.kode} disabled readOnly />
                        ) : (
                          <input type="text" maxLength={50} className={inputClass} value={form.kode} placeholder="Kosongkan untuk auto" onChange={(e) => setForm(p => ({ ...p, kode: e.target.value.toUpperCase() }))} />
                        )}
                        {selectedVendor?.kode && <p className="text-[10px] text-[var(--color-muted)] mt-1">Kode dikunci untuk melindungi keterkaitan transaksi sistem.</p>}
                      </div>
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Nama Vendor *</label>
                        <input type="text" maxLength={100} className={inputClass} value={form.nama} placeholder="PT / CV / Bpk..." onChange={(e) => setForm(p => ({ ...p, nama: e.target.value.toUpperCase() }))} />
                        {!selectedVendor?.kode && similarVendors.length > 0 && (
                          <div className="mt-2 p-2.5 rounded-lg bg-amber-500/5 border border-amber-500/20 text-xs">
                            <span className="block text-[11px] font-semibold text-amber-700 dark:text-amber-400 mb-1.5">
                              Nama serupa di sistem ({similarVendors.length}):
                            </span>
                            <div className="space-y-1 max-h-36 overflow-y-auto pr-1">
                              {similarVendors.map(v => (
                                <div key={v.kode} className="flex items-center justify-between py-0.5 border-b border-[var(--color-border)]/30 last:border-b-0 text-[11px]">
                                  <div className="flex items-center gap-1.5 truncate">
                                    <span className="font-mono-num font-bold text-[10px] text-[var(--color-muted)]">{v.kode}</span>
                                    <span className="font-medium text-[var(--color-text)] truncate">{v.nama}</span>
                                  </div>
                                  <span className="font-mono-num text-[10px] text-[var(--color-muted)] shrink-0 ml-2">
                                    {v.no_telp ? formatPhoneVisual(v.no_telp) : '-'}
                                  </span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  </section>

                  {/* Bagian Kontak */}
                  <section className="p-5 rounded-2xl bg-black/[0.02] dark:bg-white/[0.02] border border-[var(--color-border)] space-y-4">
                    <div className="flex items-center gap-2.5 pb-3 border-b border-[var(--color-border)]">
                      <div className="w-7 h-7 rounded-lg bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-sm font-bold">
                        👤
                      </div>
                      <div>
                        <h4 className="text-sm font-bold text-[var(--color-text)]">Informasi Kontak</h4>
                        <p className="text-[11px] text-[var(--color-muted)]">Penanggung jawab operasional dan saluran komunikasi.</p>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className={labelClass}>Nama Kontak</label>
                        <input type="text" maxLength={100} className={inputClass} value={form.kontak_nama} onChange={(e) => setForm(p => ({ ...p, kontak_nama: e.target.value.toUpperCase() }))} />
                      </div>
                      <div>
                        <label className={labelClass}>Jabatan</label>
                        <input type="text" maxLength={50} className={inputClass} value={form.kontak_jabatan} onChange={(e) => setForm(p => ({ ...p, kontak_jabatan: e.target.value.toUpperCase() }))} />
                      </div>
                      <div>
                        <div className="flex items-center justify-between mb-1.5">
                          <label className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider">No. Telepon / HP</label>
                          {form.no_telp && (
                            <span className="text-[10px] text-[var(--color-muted)] font-mono">
                              Simpan: {form.no_telp}
                            </span>
                          )}
                        </div>
                        <input
                          type="text"
                          maxLength={30}
                          className={`${inputClass} font-mono-num`}
                          value={formatPhoneVisual(form.no_telp)}
                          onChange={(e) => {
                            const raw = e.target.value.replace(/[^\d+]/g, '');
                            setForm(p => ({ ...p, no_telp: raw }));
                          }}
                          placeholder="0812-3456-7890"
                        />
                        <p className="text-[10px] text-[var(--color-muted)] mt-1">Tanda strip (-) hanya pemanis visual dan tidak disimpan ke database.</p>
                      </div>
                      <div>
                        <label className={labelClass}>Email</label>
                        <input type="email" maxLength={100} className={inputClass} value={form.email} onChange={(e) => setForm(p => ({ ...p, email: e.target.value.toLowerCase() }))} />
                      </div>
                    </div>
                  </section>

                  {/* Bagian Alamat */}
                  <section className="p-5 rounded-2xl bg-black/[0.02] dark:bg-white/[0.02] border border-[var(--color-border)] space-y-4">
                    <div className="flex items-center gap-2.5 pb-3 border-b border-[var(--color-border)]">
                      <div className="w-7 h-7 rounded-lg bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-sm font-bold">
                        📍
                      </div>
                      <div>
                        <h4 className="text-sm font-bold text-[var(--color-text)]">Alamat & Lokasi (DJP E-Faktur)</h4>
                        <p className="text-[11px] text-[var(--color-muted)]">Alamat resmi korespondensi dan penerbitan faktur pajak.</p>
                      </div>
                    </div>
                    <div className="grid grid-cols-6 gap-4">
                      <div className="col-span-6">
                        <label className={labelClass}>Alamat Lengkap</label>
                        <textarea maxLength={255} className={`${inputClass} min-h-[80px] resize-none`} value={form.alamat} onChange={(e) => setForm(p => ({ ...p, alamat: e.target.value.toUpperCase() }))} />
                      </div>
                      <div className="col-span-6 md:col-span-2">
                        <label className={labelClass}>Kota/Kab</label>
                        <input type="text" maxLength={50} className={inputClass} value={form.kota} onChange={(e) => setForm(p => ({ ...p, kota: e.target.value.toUpperCase() }))} />
                      </div>
                      <div className="col-span-6 md:col-span-2">
                        <label className={labelClass}>Provinsi</label>
                        <input type="text" maxLength={50} className={inputClass} value={form.provinsi} onChange={(e) => setForm(p => ({ ...p, provinsi: e.target.value.toUpperCase() }))} />
                      </div>
                      <div className="col-span-6 md:col-span-2">
                        <label className={labelClass}>Kode Pos</label>
                        <input type="text" maxLength={10} className={inputClass} value={form.kode_pos} onChange={(e) => setForm(p => ({ ...p, kode_pos: e.target.value }))} />
                      </div>
                    </div>
                  </section>

                  {/* Bagian Keuangan */}
                  <section className="p-5 rounded-2xl bg-black/[0.02] dark:bg-white/[0.02] border border-[var(--color-border)] space-y-4">
                    <div className="flex items-center gap-2.5 pb-3 border-b border-[var(--color-border)]">
                      <div className="w-7 h-7 rounded-lg bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-sm font-bold">
                        💳
                      </div>
                      <div>
                        <h4 className="text-sm font-bold text-[var(--color-text)]">Ketentuan Finansial & Pajak</h4>
                        <p className="text-[11px] text-[var(--color-muted)]">Pengaturan termin, plafon kredit, dan pemotongan pajak.</p>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className={labelClass}>Limit Kredit (Rp)</label>
                        <CurrencyInput  className={inputClass} value={form.nominal_limit_kredit} placeholder="0" onChange={(e) => setForm(p => ({ ...p, nominal_limit_kredit: e.target.value }))} />
                      </div>
                      <div>
                        <label className={labelClass}>NPWP / NIK</label>
                        <input type="text" maxLength={20} className={`${inputClass} font-mono-num`} value={form.npwp} onChange={(e) => setForm(p => ({ ...p, npwp: e.target.value.toUpperCase() }))} placeholder="15 atau 16 digit" />
                      </div>
                      <div className="flex items-center justify-between col-span-2 p-3 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)]">
                        <div>
                          <label htmlFor="is_pkp" className="text-xs font-bold text-[var(--color-text)] cursor-pointer select-none">Vendor adalah Pengusaha Kena Pajak (PKP)</label>
                          <p className="text-[11px] text-[var(--color-muted)]">Centang jika transaksi dengan vendor ini wajib diterbitkan Faktur Pajak PPN</p>
                        </div>
                        <input type="checkbox" id="is_pkp" className="w-4 h-4 rounded border-[var(--color-border)] text-[var(--color-primary)] focus:ring-[var(--color-primary)] cursor-pointer" checked={form.is_pkp} onChange={(e) => setForm(p => ({ ...p, is_pkp: e.target.checked }))} />

                      </div>
                      <div>
                        <div className="flex items-center justify-between mb-1.5">
                          <label className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider">Termin Pembayaran</label>
                          <button
                            type="button"
                            onClick={() => {
                              setTermForm({ kode: '', hari_jatuh_tempo: 0 });
                              setTermModalOpen(true);
                            }}
                            className="text-[11px] font-bold text-[var(--color-primary)] hover:underline flex items-center gap-1 cursor-pointer"
                          >
                            + Tambah Baru
                          </button>
                        </div>
                        <select
                          className={inputClass}
                          value={form.payment_term_kode || ''}
                          onChange={(e) => setForm(p => ({ ...p, payment_term_kode: e.target.value || null }))}
                        >
                          <option value="">— Pilih Termin —</option>
                          {paymentTerms.map(pt => (
                            <option key={pt.kode} value={pt.kode}>
                              {pt.kode} {pt.hari_jatuh_tempo ? `(${pt.hari_jatuh_tempo} Hari)` : (pt.kode === 'COD' ? '(Tunai / 0 Hari)' : '')}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className={labelClass}>WHT Default (Pajak PPh)</label>
                        <select
                          className={inputClass}
                          value={form.default_wht_jenis || ''}
                          onChange={(e) => setForm(p => ({ ...p, default_wht_jenis: e.target.value }))}
                        >
                          <option value="">— Tanpa Pemotongan —</option>
                          <option value="PPH_23">PPh 23 (Jasa/Sewa)</option>
                          <option value="PPH_4_2">PPh 4(2) Final</option>
                          <option value="PPH_21">PPh 21 (Perorangan)</option>
                        </select>
                      </div>
                      <div className="col-span-2">
                        <label className={labelClass}>Default COA (Hutang / Biaya)</label>
                        <SearchableSelect options={coaOptions} value={form.default_coa_kode} onChange={(val) => setForm(p => ({ ...p, default_coa_kode: val }))} placeholder="Pilih akun default..." />
                      </div>
                    </div>
                  </section>

                  {/* Bagian Rekening Bank */}
                  <section className="p-5 rounded-2xl bg-black/[0.02] dark:bg-white/[0.02] border border-[var(--color-border)] space-y-4">
                    <div className="flex items-center gap-2.5 pb-3 border-b border-[var(--color-border)]">
                      <div className="w-7 h-7 rounded-lg bg-[var(--color-primary)]/10 text-[var(--color-primary)] flex items-center justify-center text-sm font-bold">
                        🏦
                      </div>
                      <div>
                        <h4 className="text-sm font-bold text-[var(--color-text)]">Rekening Bank Pembayaran</h4>
                        <p className="text-[11px] text-[var(--color-muted)]">Rekening tujuan transfer dana pelunasan faktur pembelian.</p>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className={labelClass}>Nama Bank</label>
                        <input
                          type="text"
                          maxLength={50}
                          className={inputClass}
                          placeholder="BCA / Mandiri / BNI..."
                          value={form.bank_nama}
                          onChange={(e) => setForm(p => ({ ...p, bank_nama: e.target.value.toUpperCase() }))}
                        />
                      </div>
                      <div>
                        <div className="flex items-center justify-between mb-1.5">
                          <label className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider">Nomor Rekening</label>
                          {form.bank_rekening && (
                            <span className="text-[10px] text-[var(--color-muted)] font-mono">
                              Simpan: {form.bank_rekening}
                            </span>
                          )}
                        </div>
                        <input
                          type="text"
                          maxLength={35}
                          className={`${inputClass} font-mono-num font-semibold`}
                          placeholder="Contoh: 1234-5678-9012"
                          value={formatBankVisual(form.bank_rekening)}
                          onChange={(e) => {
                            const raw = e.target.value.replace(/\D/g, '');
                            setForm(p => ({ ...p, bank_rekening: raw }));
                          }}
                        />
                        <p className="text-[10px] text-[var(--color-muted)] mt-1">Tanda strip (-) hanya pemanis visual dan tidak disimpan ke database.</p>
                      </div>
                      <div className="col-span-2">
                        <label className={labelClass}>Atas Nama Rekening</label>
                        <input
                          type="text"
                          maxLength={100}
                          className={inputClass}
                          placeholder="Nama pemilik rekening sesuai buku tabungan"
                          value={form.bank_atas_nama}
                          onChange={(e) => setForm(p => ({ ...p, bank_atas_nama: e.target.value.toUpperCase() }))}
                        />
                      </div>
                    </div>
                  </section>

                </div>
              </div>
            </div>
          )}

          </div>
        </div>
      </div>
      {/* Modal Tambah Termin Pembayaran */}
      <Modal
        isOpen={termModalOpen}
        onClose={() => setTermModalOpen(false)}
        title="Tambah Termin Pembayaran Baru"
        size="sm"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setTermModalOpen(false)} disabled={termSaving}>
              Batal
            </Button>
            <Button onClick={handleSaveTerm} loading={termSaving} disabled={termSaving}>
              Simpan Termin
            </Button>
          </div>
        }
      >
        <form onSubmit={handleSaveTerm} className="space-y-4 py-2">
          <div>
            <label className={labelClass}>Kode / Nama Termin *</label>
            <input
              type="text"
              required
              maxLength={20}
              className={inputClass}
              placeholder="Contoh: NET 21, CBD, KONSINYASI"
              value={termForm.kode}
              onChange={(e) => setTermForm(p => ({ ...p, kode: e.target.value.toUpperCase() }))}
              autoFocus
            />
            <p className="text-[11px] text-[var(--color-muted)] mt-1">
              Singkatan termin yang akan tercetak di faktur dan surat jalan.
            </p>
          </div>
          <div>
            <label className={labelClass}>Hari Jatuh Tempo (Hari) *</label>
            <input
              type="number"
              min={0}
              max={365}
              required
              className={`${inputClass} font-mono-num`}
              placeholder="0"
              value={termForm.hari_jatuh_tempo}
              onChange={(e) => setTermForm(p => ({ ...p, hari_jatuh_tempo: e.target.value }))}
            />
            <p className="text-[11px] text-[var(--color-muted)] mt-1">
              Jumlah hari toleransi sejak tanggal faktur terbit (isi 0 untuk tunai/COD).
            </p>
          </div>
        </form>
      </Modal>
    </div>
  );
}
