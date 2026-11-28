import { CurrencyInput } from '../components/ui';
// =======================================================================
// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
// This file is physically locked. Editing will cause Permission Denied.
// =======================================================================
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Button, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getCustomers, createCustomer, updateCustomer, deleteCustomer
} from '../api/partner';
import {
  getProjects, createProject, updateProject, deleteProject
} from '../api/project';
import { getPaymentTerms } from '../api/partner';
import { getCoaList } from '../api/coa';
import { exportMasterDataPdf } from '../api/reports';

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-shadow';
const inputDisabledClass = 'w-full px-3 py-2 bg-black/5 dark:bg-white/5 border border-transparent rounded-md text-sm text-[var(--color-muted)] cursor-not-allowed';
const labelClass = 'block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider';
const viewLabelClass = 'block text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider mb-1';
const viewValueClass = 'text-sm font-medium text-[var(--color-primary)]';

export default function ClientsProjectsPage() {
  const { toast } = useToast();
  
  // Data Master
  const [clients, setClients] = useState([]);
  const [projects, setProjects] = useState([]);
  const [coaList, setCoaList] = useState([]);
  const [paymentTerms, setPaymentTerms] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Filter & Search
  const [search, setSearch] = useState('');
  
  // UX Pro Max Panel State
  const [rightPanelMode, setRightPanelMode] = useState('empty'); // 'empty' | 'view_client' | 'edit_client' | 'view_projects' | 'edit_project'
  const [selectedClient, setSelectedClient] = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  
  // Form States
  const [saving, setSaving] = useState(false);
  const [clientForm, setClientForm] = useState({ 
    kode: '', nama: '', kontak_nama: '', kontak_jabatan: '', no_telp: '', email: '',
    npwp: '', is_pkp: false, default_wht_jenis: '', nominal_limit_kredit: '',
    bank_nama: '', bank_rekening: '', bank_atas_nama: '',
    alamat: '', kota: '', provinsi: '', kode_pos: '',
    default_coa_kode: '', payment_term_kode: '',
    anchor_1: '', anchor_2: ''
  });
  
  const [projectForm, setProjectForm] = useState({
    kode: '', nama: '', keterangan: '', status: 'Aktif',
    tgl_mulai: '', tgl_selesai: '', nilai_kontrak: '', tipe: '',
    lokasi: '', no_ref_eksternal: '', anchor_1: ''
  });

  const loadData = useCallback(() => {
    setLoading(true);
    Promise.all([
      getCustomers(),
      getProjects(),
      getPaymentTerms(),
      getCoaList({ is_leaf: 1, is_active: 1 })
    ])
      .then(([cRes, pRes, ptRes, coaRes]) => {
        setClients(Array.isArray(cRes) ? cRes : (cRes.data || []));
        setProjects(Array.isArray(pRes) ? pRes : (pRes.data || []));
        setPaymentTerms(Array.isArray(ptRes) ? ptRes : (ptRes.data || []));
        setCoaList(Array.isArray(coaRes) ? coaRes : (coaRes.data || []));
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadData, 0);
    return () => window.clearTimeout(timer);
  }, [loadData]);

  // Client-Side Filtering for Left Panel (Clients)
  const filteredClients = useMemo(() => {
    if (!search) return clients;
    const s = search.toLowerCase();
    return clients.filter(c => 
      (c.nama || '').toLowerCase().includes(s) || 
      (c.kode || '').toLowerCase().includes(s)
    );
  }, [clients, search]);

  // Get Projects for Selected Client
  const clientProjects = useMemo(() => {
    if (!selectedClient) return [];
    return projects.filter(p => p.customer_kode === selectedClient.kode);
  }, [projects, selectedClient]);

  const handleDeleteClient = async () => {
    if (!selectedClient) return;
    if (!window.confirm(`Hapus klien ${selectedClient.nama}?`)) return;
    try {
      await deleteCustomer(selectedClient.kode);
      toast('Klien berhasil dihapus', 'success');
      setSelectedClient(null);
      setRightPanelMode('empty');
      loadData();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus klien', 'error');
    }
  };

  const handleDeleteProject = async (proj) => {
    if (!window.confirm(`Hapus proyek ${proj.nama}?`)) return;
    try {
      await deleteProject(proj.kode);
      toast('Proyek berhasil dihapus', 'success');
      loadData();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus proyek', 'error');
    }
  };

  // --- Handlers for Clients ---
  const handleSelectClient = (row) => {
    setSelectedClient(row);
    setRightPanelMode('view_client');
  };

  const openAddClient = () => {
    setSelectedClient(null);
    setClientForm({ 
      kode: '', nama: '', kontak_nama: '', kontak_jabatan: '', no_telp: '', email: '',
      npwp: '', is_pkp: false, default_wht_jenis: '', nominal_limit_kredit: '',
      bank_nama: '', bank_rekening: '', bank_atas_nama: '',
      alamat: '', kota: '', provinsi: '', kode_pos: '',
      default_coa_kode: '', payment_term_kode: '',
      anchor_1: '', anchor_2: ''
    });
    setRightPanelMode('edit_client');
  };

  const openEditClient = () => {
    if (!selectedClient) return;
    setClientForm({
      kode: selectedClient.kode || '',
      nama: selectedClient.nama || '',
      kontak_nama: selectedClient.kontak_nama || '',
      kontak_jabatan: selectedClient.kontak_jabatan || '',
      no_telp: selectedClient.no_telp || '',
      email: selectedClient.email || '',
      npwp: selectedClient.npwp || '',
      is_pkp: selectedClient.is_pkp === 1,
      default_wht_jenis: selectedClient.default_wht_jenis || '',
      nominal_limit_kredit: selectedClient.nominal_limit_kredit ? String(selectedClient.nominal_limit_kredit) : '',
      bank_nama: selectedClient.bank_nama || '',
      bank_rekening: selectedClient.bank_rekening || '',
      bank_atas_nama: selectedClient.bank_atas_nama || '',
      alamat: selectedClient.alamat || '',
      kota: selectedClient.kota || '',
      provinsi: selectedClient.provinsi || '',
      kode_pos: selectedClient.kode_pos || '',
      default_coa_kode: selectedClient.default_coa_kode || '',
      payment_term_kode: selectedClient.payment_term_kode || '',
      anchor_1: selectedClient.anchor_1 || '',
      anchor_2: selectedClient.anchor_2 || '',
    });
    setRightPanelMode('edit_client');
  };

  const saveClient = async () => {
    if (!clientForm.nama) { toast('Nama Klien wajib diisi', 'error'); return; }
    if (clientForm.nominal_limit_kredit && Number(clientForm.nominal_limit_kredit) < 0) {
      toast('Limit kredit tidak boleh bernilai negatif', 'error');
      return;
    }
    if (clientForm.npwp && clientForm.npwp.length !== 15 && clientForm.npwp.length !== 16) {
      toast('Format NPWP/NIK harus 15 atau 16 digit.', 'error');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        nama: clientForm.nama, 
        kontak_nama: clientForm.kontak_nama,
        kontak_jabatan: clientForm.kontak_jabatan,
        no_telp: clientForm.no_telp, 
        email: clientForm.email,
        alamat: clientForm.alamat,
        kota: clientForm.kota,
        provinsi: clientForm.provinsi,
        kode_pos: clientForm.kode_pos,
        npwp: clientForm.npwp,
        bank_nama: clientForm.bank_nama,
        bank_rekening: clientForm.bank_rekening,
        bank_atas_nama: clientForm.bank_atas_nama,
        default_coa_kode: clientForm.default_coa_kode,
        payment_term_kode: clientForm.payment_term_kode,
        nominal_limit_kredit: clientForm.nominal_limit_kredit ? Number(clientForm.nominal_limit_kredit) : 0,
        is_pkp: clientForm.is_pkp ? 1 : 0,
        default_wht_jenis: clientForm.default_wht_jenis,
        anchor_1: clientForm.anchor_1,
        anchor_2: clientForm.anchor_2
      };

      if (!selectedClient?.kode && clientForm.kode) payload.kode = clientForm.kode;

      if (selectedClient?.kode) {
        await updateCustomer(selectedClient.kode, payload);
        toast('Klien berhasil diperbarui', 'success');
        setSelectedClient({ ...selectedClient, ...payload });
        setRightPanelMode('view_client');
        loadData();
      } else {
        await createCustomer(payload);
        toast('Klien berhasil dibuat', 'success');
        await loadData();
        setRightPanelMode('empty');
      }
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan klien', 'error');
    } finally {
      setSaving(false);
    }
  };

  // --- Handlers for Projects ---
  const openProjectsTab = () => {
    setRightPanelMode('view_projects');
  };

  const openAddProject = () => {
    setSelectedProject(null);
    setProjectForm({
      kode: '', nama: '', keterangan: '', status: 'Aktif',
      tgl_mulai: '', tgl_selesai: '', nilai_kontrak: '', tipe: '',
      lokasi: '', no_ref_eksternal: '', anchor_1: ''
    });
    setRightPanelMode('edit_project');
  };

  const openAddInternalProject = () => {
    setSelectedClient(null);
    setSelectedProject(null);
    setProjectForm({
      kode: '', nama: '', keterangan: '', status: 'Aktif',
      tgl_mulai: '', tgl_selesai: '', nilai_kontrak: '', tipe: '',
      lokasi: '', no_ref_eksternal: '', anchor_1: ''
    });
    setRightPanelMode('edit_project');
  };

  const openEditProject = (proj) => {
    setSelectedProject(proj);
    setProjectForm({
      kode: proj.kode || '',
      nama: proj.nama || '',
      keterangan: proj.keterangan || '',
      status: proj.status || 'Aktif',
      tgl_mulai: proj.tgl_mulai || '',
      tgl_selesai: proj.tgl_selesai || '',
      nilai_kontrak: proj.nilai_kontrak ? String(proj.nilai_kontrak) : '',
      tipe: proj.tipe || '',
      lokasi: proj.lokasi || '',
      no_ref_eksternal: proj.no_ref_eksternal || '',
      anchor_1: proj.anchor_1 || ''
    });
    setRightPanelMode('edit_project');
  };

  const saveProject = async () => {
    if (!projectForm.nama) { toast('Nama Proyek wajib diisi', 'error'); return; }
    if (projectForm.nilai_kontrak && Number(projectForm.nilai_kontrak) < 0) {
      toast('Nilai kontrak tidak boleh bernilai negatif', 'error');
      return;
    }
    
    setSaving(true);
    try {
      const payload = {
        nama: projectForm.nama,
        keterangan: projectForm.keterangan,
        status: projectForm.status,
        tgl_mulai: projectForm.tgl_mulai,
        tgl_selesai: projectForm.tgl_selesai,
        nilai_kontrak: projectForm.nilai_kontrak ? Number(projectForm.nilai_kontrak) : 0,
        tipe: projectForm.tipe,
        lokasi: projectForm.lokasi,
        no_ref_eksternal: projectForm.no_ref_eksternal,
        anchor_1: projectForm.anchor_1 || null,
        customer_kode: selectedClient?.kode || '' // Mengizinkan proyek internal
      };

      if (!selectedProject?.kode && projectForm.kode) payload.kode = projectForm.kode;

      if (selectedProject?.kode) {
        await updateProject(selectedProject.kode, payload);
        toast('Proyek berhasil diperbarui', 'success');
      } else {
        await createProject(payload);
        toast('Proyek berhasil dibuat', 'success');
      }
      await loadData();
      if (selectedClient?.kode) {
        setRightPanelMode('view_projects');
      } else {
        setRightPanelMode('empty');
      }
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan proyek', 'error');
    } finally {
      setSaving(false);
    }
  };

  const revenueCoaOptions = useMemo(() => {
    const opts = coaList
      .filter(c => (c.report_type === 'PL' || !c.report_type) && (c.normal_balance === 'K' || !c.normal_balance))
      .map(c => ({
        value: c.kode,
        label: `${c.kode_display || c.kode} — ${c.nama}`
      }));
    return [{ value: '', label: '— Ikuti Pengaturan Global —' }, ...opts];
  }, [coaList]);
  
  const ptOptions = paymentTerms.map(p => ({
    value: p.kode,
    label: `${p.kode} (${p.hari_jatuh_tempo} Hari)`
  }));

  // Internal Navigation for Right Panel Tabs
  const isClientView = rightPanelMode === 'view_client' || rightPanelMode === 'edit_client';
  const isProjectView = rightPanelMode === 'view_projects' || rightPanelMode === 'edit_project';

  return (
    <div className="space-y-4 h-full flex flex-col fade-in">
      {/* Header */}
      <div className="flex items-center justify-between shrink-0">
        <div>
          <h2 className="text-2xl font-extrabold tracking-tight text-[var(--color-primary)] flex items-center gap-2">
            <span className="text-2xl">🤝</span> Master Klien & Proyek
          </h2>
          <p className="text-sm font-medium text-[var(--color-muted)] mt-0.5">M-002 — Integrasi Pelanggan dan Proyek Relasional</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={async () => {
            try {
              await exportMasterDataPdf('customer');
            } catch (err) {
              toast(err?.message || 'Gagal mengekspor Pelanggan', 'error');
            }
          }} className="shadow-sm">📄 Ekspor Pelanggan</Button>
          <Button variant="secondary" onClick={async () => {
            try {
              await exportMasterDataPdf('cost-center');
            } catch (err) {
              toast(err?.message || 'Gagal mengekspor Pusat Biaya', 'error');
            }
          }} className="shadow-sm">📄 Ekspor Pusat Biaya</Button>
          <Button variant="outline" onClick={openAddInternalProject} className="shadow-sm">+ Proyek Internal</Button>
          <Button onClick={openAddClient} className="shadow-sm">+ Klien Baru</Button>
        </div>
      </div>

      {/* Grid 3 Kolom - Split Screen Content (33% : 66%) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 flex-1 min-h-0 pb-4">
        
        {/* Kolom Kiri: Navigasi dan Daftar (Client-Side Filtering) */}
        <div className="md:col-span-1 flex flex-col min-h-[400px]">
          <div className="flex-1 flex flex-col overflow-hidden bg-[var(--color-card)] rounded-xl shadow-sm relative">
            <div className="p-3 border-b border-[var(--color-border)]/50 shrink-0 z-10 bg-[var(--color-card)]/90 backdrop-blur-sm">
              <input 
                type="text" 
                placeholder="Cari nama/kode..." 
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full px-3 py-2 bg-black/5 dark:bg-white/5 border border-transparent rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] transition-all"
              />
              <div className="text-[10px] text-[var(--color-muted)] mt-2 font-medium flex justify-between px-1">
                <span>{filteredClients.length} Klien Ditemukan</span>
                {loading && <span className="animate-pulse text-[var(--color-blue-light)]">Memuat...</span>}
              </div>
            </div>
            
            <div className="flex-1 overflow-y-auto custom-scrollbar p-2 space-y-1">
            {filteredClients.map(c => (
              <div 
                key={c.kode} 
                onClick={() => handleSelectClient(c)}
                className={`p-3 rounded-lg cursor-pointer transition-all duration-200 border border-transparent ${selectedClient?.kode === c.kode ? 'bg-[var(--color-primary)]/10 border-[var(--color-primary)]/20 shadow-sm' : 'hover:bg-black/5 dark:hover:bg-[var(--color-card)]/5'}`}
              >
                <div className="flex justify-between items-start mb-1">
                  <span className={`font-bold text-sm ${selectedClient?.kode === c.kode ? 'text-[var(--color-primary)]' : 'text-[var(--color-text)]'}`}>
                    {c.nama}
                  </span>
                  {c.is_pkp === 1 && <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-[var(--color-blue-light)] text-[var(--color-info)] border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)]">PKP</span>}
                </div>
                <div className="flex justify-between items-center text-xs text-[var(--color-muted)]">
                  <span className="font-mono-num">{c.kode}</span>
                  <span className="bg-black/5 px-2 py-0.5 rounded text-[10px]">{projects.filter(p => p.customer_kode === c.kode).length} Proyek</span>
                </div>
              </div>
            ))}
            {!loading && filteredClients.length === 0 && (
              <div className="text-center py-10 text-sm text-[var(--color-muted)]">
                Tidak ada data klien.
              </div>
            )}
          </div>
        </div>
        </div>

        {/* Kolom Kanan: Detail & Form */}
        <div className="md:col-span-2 flex flex-col min-h-[400px]">
          <div className="flex-1 flex flex-col overflow-hidden bg-[var(--color-card)] rounded-xl shadow-sm relative">
          
          {rightPanelMode === 'empty' && (
            <div className="flex-1 flex flex-col items-center justify-center text-[var(--color-muted)] p-8 text-center fade-in">
              <div className="text-6xl mb-4 opacity-20">🤝</div>
              <h3 className="text-lg font-bold mb-2">Pilih Klien / Customer</h3>
              <p className="text-sm max-w-sm">Klik salah satu klien pada daftar di samping untuk melihat detail, mengatur data klien, dan mengelola daftar proyek yang terhubung dengannya.</p>
            </div>
          )}

          {/* Internal Tabs (Hanya muncul jika ada Client terpilih) */}
          {selectedClient && rightPanelMode !== 'empty' && (
            <div className="flex gap-4 border-b border-[var(--color-border)] px-6 pt-4 bg-[var(--color-card)] shrink-0 z-10 sticky top-0">
              <button 
                onClick={() => setRightPanelMode('view_client')}
                className={`pb-3 text-sm font-bold border-b-2 transition-colors ${isClientView ? 'border-[var(--color-primary)] text-[var(--color-primary)]' : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'}`}
              >
                📝 Detail Klien
              </button>
              <button 
                onClick={openProjectsTab}
                className={`pb-3 text-sm font-bold border-b-2 transition-colors flex items-center gap-2 ${isProjectView ? 'border-[var(--color-primary)] text-[var(--color-primary)]' : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'}`}
              >
                🏗️ Daftar Proyek 
                <span className={`text-[10px] px-1.5 py-0.5 rounded ${isProjectView ? 'bg-[var(--color-primary)]/20' : 'bg-black/10 dark:bg-white/10'}`}>{clientProjects.length}</span>
              </button>
            </div>
          )}

          {/* TAB CONTENT: CLIENT VIEW */}
          {rightPanelMode === 'view_client' && selectedClient && (
            <div className="flex-1 overflow-y-auto custom-scrollbar p-6 fade-in relative">
              <div className="absolute top-6 right-6 flex gap-2">
                <Button variant="outline" onClick={openEditClient} className="text-xs px-4 py-1.5 h-auto border-[var(--color-primary)] text-[var(--color-primary)]">✏️ Edit Klien</Button>
                <Button variant="outline" onClick={handleDeleteClient} className="text-xs px-4 py-1.5 h-auto border-[var(--color-error)] text-[var(--color-error)] hover:bg-[var(--color-red-light)]">🗑️ Hapus Klien</Button>
              </div>
              
              <div className="max-w-2xl">
                <div className="flex items-center gap-3 mb-6">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[var(--color-primary)] to-[var(--color-primary)] text-white flex items-center justify-center text-xl shadow-sm">
                    {selectedClient.nama.charAt(0).toUpperCase()}
                  </div>
                  <div>
                    <h3 className="text-xl font-extrabold text-[var(--color-primary)] tracking-tight">{selectedClient.nama}</h3>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="font-mono-num text-xs font-bold px-2 py-0.5 rounded-md bg-black/5 dark:bg-white/10 text-[var(--color-text)]">
                        {selectedClient.kode}
                      </span>
                      {selectedClient.is_pkp === 1 && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-[var(--color-blue-light)] text-[var(--color-info)] border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)]">PKP Valid</span>
                      )}
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-x-8 gap-y-6 bg-[var(--color-card)] dark:bg-black/20 p-6 rounded-2xl border border-[var(--color-border)] shadow-sm">
                  <div className="col-span-2 pb-2 border-b border-[var(--color-border)]/50">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Informasi Kontak</h4>
                  </div>
                  
                  <div>
                    <span className={viewLabelClass}>Kontak Person</span>
                    <span className={viewValueClass}>{selectedClient.kontak_nama || '-'} {selectedClient.kontak_jabatan ? `(${selectedClient.kontak_jabatan})` : ''}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Telepon</span>
                    <span className={viewValueClass}>{selectedClient.no_telp || '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Email</span>
                    <span className={viewValueClass}>{selectedClient.email || '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>NPWP</span>
                    <span className={`${viewValueClass} font-mono-num`}>{selectedClient.npwp || '-'}</span>
                  </div>

                  <div className="col-span-2 pt-2 pb-2 border-b border-[var(--color-border)]/50 mt-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Keuangan & Termin</h4>
                  </div>
                  
                  <div>
                    <span className={viewLabelClass}>Limit Piutang</span>
                    <span className={`${viewValueClass} font-mono-num`}>{selectedClient.nominal_limit_kredit ? `Rp ${new Intl.NumberFormat('id-ID').format(selectedClient.nominal_limit_kredit)}` : '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>Termin Pembayaran</span>
                    <span className={viewValueClass}>{selectedClient.payment_term_kode || '-'}</span>
                  </div>
                  <div>
                    <span className={viewLabelClass}>WHT Default</span>
                    <span className={viewValueClass}>{selectedClient.default_wht_jenis || '-'}</span>
                  </div>
                  <div className="col-span-2">
                    <span className={viewLabelClass}>Akun Pendapatan Default</span>
                    <span className={viewValueClass}>{selectedClient.default_coa_kode || '— Pengaturan Global —'}</span>
                  </div>

                  <div className="col-span-2 pt-2 pb-2 border-b border-[var(--color-border)]/50 mt-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-muted)]">Alamat</h4>
                  </div>
                  <div className="col-span-2">
                    <span className={viewValueClass}>{selectedClient.alamat || '-'}</span>
                    <p className="text-xs text-[var(--color-muted)] mt-1">{selectedClient.kota} {selectedClient.provinsi} {selectedClient.kode_pos}</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB CONTENT: CLIENT EDIT */}
          {rightPanelMode === 'edit_client' && (
            <div className="flex-1 flex flex-col min-h-0 bg-[var(--color-card)] fade-in">
              <div className="px-6 py-4 border-b border-[var(--color-border)] flex justify-between items-center sticky top-0 z-10 bg-[var(--color-card)] dark:bg-black/80 backdrop-blur">
                <h3 className="font-extrabold text-lg text-[var(--color-primary)]">
                  {selectedClient?.kode ? 'Edit Data Klien' : 'Buat Klien Baru'}
                </h3>
                <div className="flex gap-2">
                  <Button variant="outline" onClick={() => selectedClient ? setRightPanelMode('view_client') : setRightPanelMode('empty')} className="shadow-sm">Batal</Button>
                  <Button onClick={saveClient} loading={saving} disabled={saving} className="shadow-sm min-w-[100px]">Simpan</Button>
                </div>
              </div>
              
              <div className="flex-1 overflow-y-auto custom-scrollbar p-6">
                <div className="max-w-3xl space-y-8 pb-10">
                  <section>
                    <h4 className="text-sm font-bold text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-4">Identitas Utama</h4>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Kode Klien {selectedClient?.kode ? '🔒 Terkunci' : (clientForm.kode ? '(Manual)' : '*')}</label>
                        {selectedClient?.kode ? (
                          <input className={inputDisabledClass} value={clientForm.kode} disabled readOnly />
                        ) : (
                          <input type="text" className={inputClass} value={clientForm.kode} placeholder="Kosongkan untuk auto" onChange={(e) => setClientForm(p => ({ ...p, kode: e.target.value.toUpperCase() }))} />
                        )}
                        {selectedClient?.kode && <p className="text-[10px] text-[var(--color-muted)] mt-1">Kode dikunci untuk mencegah kerusakan pada transaksi Jurnal/Sales.</p>}
                      </div>
                      <div className="col-span-2 md:col-span-1">
                        <label className={labelClass}>Nama Klien *</label>
                        <input type="text" className={inputClass} value={clientForm.nama} placeholder="PT / CV / Bpk..." onChange={(e) => setClientForm(p => ({ ...p, nama: e.target.value.toUpperCase() }))} />
                      </div>
                    </div>
                  </section>

                  {/* Bagian Kontak */}
                  <section>
                    <h4 className="text-sm font-bold text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-4">Informasi Kontak</h4>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className={labelClass}>Nama Kontak</label>
                        <input type="text" className={inputClass} value={clientForm.kontak_nama} onChange={(e) => setClientForm(p => ({ ...p, kontak_nama: e.target.value.toUpperCase() }))} />
                      </div>
                      <div>
                        <label className={labelClass}>Jabatan</label>
                        <input type="text" className={inputClass} value={clientForm.kontak_jabatan} onChange={(e) => setClientForm(p => ({ ...p, kontak_jabatan: e.target.value.toUpperCase() }))} />
                      </div>
                      <div>
                        <label className={labelClass}>No. Telepon / HP</label>
                        <input type="text" className={inputClass} value={clientForm.no_telp} onChange={(e) => setClientForm(p => ({ ...p, no_telp: e.target.value }))} />
                      </div>
                      <div>
                        <label className={labelClass}>Email</label>
                        <input type="email" className={inputClass} value={clientForm.email} onChange={(e) => setClientForm(p => ({ ...p, email: e.target.value.toLowerCase() }))} />
                      </div>
                    </div>
                  </section>

                  {/* Bagian Keuangan & Pajak */}
                  <section>
                    <h4 className="text-sm font-bold text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-4">Pengaturan Keuangan & Pajak</h4>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className={labelClass}>NPWP / NIK (Fiskal)</label>
                        <input type="text" maxLength={16} className={`${inputClass} font-mono-num`} value={clientForm.npwp} placeholder="16 digit NPWP/NIK..." onChange={(e) => setClientForm(p => ({ ...p, npwp: e.target.value.toUpperCase() }))} />
                      </div>
                      <div className="flex items-end">
                        <div className="w-full flex items-center gap-2 p-2.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                          <input type="checkbox" id="is_pkp" className="w-4 h-4 rounded border-[var(--color-border)] text-[var(--color-info)] focus:ring-[var(--color-primary)] cursor-pointer" checked={clientForm.is_pkp} onChange={(e) => setClientForm(p => ({ ...p, is_pkp: e.target.checked }))} />
                          <label htmlFor="is_pkp" className="text-xs font-semibold text-[var(--color-text)] select-none cursor-pointer">Klien Pengusaha Kena Pajak (PKP)</label>
                        </div>
                      </div>
                      <div>
                        <label className={labelClass}>Limit Piutang (Rp)</label>
                        <CurrencyInput className={inputClass} value={clientForm.nominal_limit_kredit} placeholder="0" onChange={(e) => setClientForm(p => ({ ...p, nominal_limit_kredit: e.target.value }))} />
                      </div>
                      <div>
                        <label className={labelClass}>Termin Pembayaran</label>
                        <SearchableSelect options={ptOptions} value={clientForm.payment_term_kode} onChange={(val) => setClientForm(p => ({ ...p, payment_term_kode: val }))} placeholder="Pilih termin..." />
                      </div>
                      <div className="col-span-2">
                        <label className={labelClass}>Akun Pendapatan Default (Penjualan / Jasa)</label>
                        <SearchableSelect options={revenueCoaOptions} value={clientForm.default_coa_kode} onChange={(val) => setClientForm(p => ({ ...p, default_coa_kode: val }))} placeholder="Pilih akun pendapatan default..." />
                        <p className="text-[10px] text-[var(--color-muted)] mt-1">Akun pendapatan default saat membuat faktur untuk klien ini. Kosongkan untuk mengikuti pengaturan global.</p>
                      </div>
                    </div>
                  </section>
                  
                  {/* Bagian Alamat */}
                  <section>
                    <h4 className="text-sm font-bold text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-4">Lokasi & Alamat (DJP E-Faktur)</h4>
                    <div className="grid grid-cols-6 gap-4">
                      <div className="col-span-6">
                        <label className={labelClass}>Alamat Lengkap</label>
                        <textarea className={`${inputClass} min-h-[80px] resize-none`} value={clientForm.alamat} onChange={(e) => setClientForm(p => ({ ...p, alamat: e.target.value.toUpperCase() }))} />
                      </div>
                      <div className="col-span-6 md:col-span-2">
                        <label className={labelClass}>Kota/Kab</label>
                        <input type="text" className={inputClass} value={clientForm.kota} onChange={(e) => setClientForm(p => ({ ...p, kota: e.target.value.toUpperCase() }))} />
                      </div>
                      <div className="col-span-6 md:col-span-2">
                        <label className={labelClass}>Provinsi</label>
                        <input type="text" className={inputClass} value={clientForm.provinsi} onChange={(e) => setClientForm(p => ({ ...p, provinsi: e.target.value.toUpperCase() }))} />
                      </div>
                      <div className="col-span-6 md:col-span-2">
                        <label className={labelClass}>Kode Pos</label>
                        <input type="text" className={inputClass} value={clientForm.kode_pos} onChange={(e) => setClientForm(p => ({ ...p, kode_pos: e.target.value }))} />
                      </div>
                    </div>
                  </section>
                </div>
              </div>
            </div>
          )}

          {/* TAB CONTENT: PROJECTS LIST */}
          {rightPanelMode === 'view_projects' && selectedClient && (
            <div className="flex-1 flex flex-col h-full bg-[var(--color-bg)]">
              <div className="px-6 py-4 flex justify-between items-center bg-[var(--color-bg)]">
                <h3 className="font-bold text-[var(--color-primary)]">Proyek Aktif milik {selectedClient.nama}</h3>
                <Button onClick={openAddProject} className="shadow-sm">+ Tambah Proyek</Button>
              </div>
              <div className="flex-1 p-6 pt-0 overflow-y-auto">
                {clientProjects.length === 0 ? (
                  <div className="text-center py-10 border-2 border-dashed border-[var(--color-border)] rounded-xl bg-black/5 dark:bg-white/5">
                    <p className="text-[var(--color-muted)] text-sm">Tidak ada proyek yang terdaftar untuk klien ini.</p>
                  </div>
                ) : (
                  <div className="grid grid-cols-1 gap-4">
                    {clientProjects.map(proj => (
                      <div key={proj.kode} className="bg-[var(--color-card)] p-5 rounded-xl border border-[var(--color-border)] shadow-sm hover:shadow-md transition-shadow relative group">
                        <div className="absolute top-4 right-4 flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                           <Button variant="outline" size="sm" onClick={() => openEditProject(proj)}>✏️ Edit</Button>
                           <Button variant="outline" size="sm" onClick={() => handleDeleteProject(proj)} className="border-[var(--color-error)] text-[var(--color-error)] hover:bg-[var(--color-red-light)]">🗑️ Hapus</Button>
                        </div>
                        <div className="flex items-center gap-3 mb-2">
                          <h4 className="text-lg font-bold text-[var(--color-primary)]">{proj.nama}</h4>
                          <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${proj.status === 'Aktif' ? 'bg-[var(--color-green-light)] text-[var(--color-success)]' : 'bg-[var(--color-bg-hover)] text-[var(--color-text)]'}`}>
                            {proj.status}
                          </span>
                        </div>
                        <p className="text-xs font-mono-num text-[var(--color-muted)] mb-4">{proj.kode}</p>
                        
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 border-t border-[var(--color-border)]/50 pt-4">
                          <div>
                            <span className={viewLabelClass}>Nilai Kontrak</span>
                            <span className={`${viewValueClass} font-mono-num`}>Rp {new Intl.NumberFormat('id-ID').format(proj.nilai_kontrak)}</span>
                          </div>
                          <div>
                            <span className={viewLabelClass}>Durasi</span>
                            <span className={viewValueClass}>{proj.tgl_mulai || '?'} <span className="text-[var(--color-muted)] mx-1">s/d</span> {proj.tgl_selesai || '?'}</span>
                          </div>
                          <div>
                            <span className={viewLabelClass}>Lokasi</span>
                            <span className={viewValueClass}>{proj.lokasi || '-'}</span>
                          </div>
                          <div>
                            <span className={viewLabelClass}>Akun Pendapatan</span>
                            <span className={viewValueClass}>{proj.anchor_1 || '— Default —'}</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB CONTENT: PROJECT EDIT */}
          {rightPanelMode === 'edit_project' && (
            <div className="flex-1 flex flex-col min-h-0 bg-[var(--color-card)] fade-in">
              <div className="px-6 py-4 border-b border-[var(--color-border)] flex justify-between items-center sticky top-0 z-10 bg-[var(--color-card)] dark:bg-black/80 backdrop-blur">
                <h3 className="font-extrabold text-lg text-[var(--color-primary)]">
                  {selectedProject?.kode ? 'Edit Data Proyek' : 'Buat Proyek Baru'}
                </h3>
                <div className="flex gap-2">
                  <Button variant="outline" onClick={() => selectedClient ? setRightPanelMode('view_projects') : setRightPanelMode('empty')} className="shadow-sm">Batal</Button>
                  <Button onClick={saveProject} loading={saving} disabled={saving} className="shadow-sm min-w-[100px]">Simpan</Button>
                </div>
              </div>
              
              <div className="flex-1 overflow-y-auto custom-scrollbar p-6">
                <div className="max-w-3xl pb-10">
                  
                  {/* POKA-YOKE RELASI: Tampilkan status klien / internal */}
                  {selectedClient ? (
                    <div className="bg-[var(--color-primary)]/10 p-4 rounded-lg border border-[var(--color-primary)]/20 mb-6 flex items-center justify-between">
                      <div>
                        <span className="block text-[10px] uppercase font-bold text-[var(--color-primary)] mb-1">Terhubung Erat Dengan Klien:</span>
                        <span className="text-sm font-extrabold text-[var(--color-primary)]">{selectedClient.nama} <span className="opacity-50 font-mono-num">({selectedClient.kode})</span></span>
                      </div>
                      <div className="text-3xl opacity-20">🏗️</div>
                    </div>
                  ) : (
                    <div className="bg-amber-500/10 p-4 rounded-lg border border-amber-500/20 mb-6 flex items-center justify-between">
                      <div>
                        <span className="block text-[10px] uppercase font-bold text-amber-700 dark:text-amber-400 mb-1">Proyek Internal Perusahaan:</span>
                        <span className="text-sm font-extrabold text-amber-800 dark:text-amber-300">Tidak Terikat Klien Eksternal</span>
                      </div>
                      <div className="text-3xl opacity-20">🏢</div>
                    </div>
                  )}

                  <div className="grid grid-cols-2 gap-4 mb-6">
                    <div className="col-span-2 md:col-span-1">
                      <label className={labelClass}>Kode Proyek {selectedProject?.kode ? '🔒 Terkunci' : (projectForm.kode ? '(Manual)' : '*')}</label>
                      {selectedProject?.kode ? (
                        <input className={inputDisabledClass} value={projectForm.kode} disabled readOnly />
                      ) : (
                        <input type="text" className={inputClass} value={projectForm.kode} placeholder="Kosongkan untuk auto" onChange={(e) => setProjectForm(p => ({ ...p, kode: e.target.value }))} />
                      )}
                    </div>
                    <div className="col-span-2 md:col-span-1">
                      <label className={labelClass}>Nama Proyek *</label>
                      <input type="text" className={inputClass} value={projectForm.nama} onChange={(e) => setProjectForm(p => ({ ...p, nama: e.target.value }))} />
                    </div>
                    <div className="col-span-2">
                      <label className={labelClass}>Keterangan Lingkup Kerja</label>
                      <input type="text" className={inputClass} value={projectForm.keterangan} onChange={(e) => setProjectForm(p => ({ ...p, keterangan: e.target.value }))} />
                    </div>
                  </div>

                  <h4 className="text-sm font-bold text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-4 mt-8">Timeline & Finansial</h4>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className={labelClass}>Tanggal Mulai</label>
                      <input type="date" className={inputClass} value={projectForm.tgl_mulai} onChange={(e) => setProjectForm(p => ({ ...p, tgl_mulai: e.target.value }))} />
                    </div>
                    <div>
                      <label className={labelClass}>Tanggal Selesai Target</label>
                      <input type="date" className={inputClass} value={projectForm.tgl_selesai} onChange={(e) => setProjectForm(p => ({ ...p, tgl_selesai: e.target.value }))} />
                    </div>
                    <div>
                      <label className={labelClass}>Nilai Kontrak (Rp)</label>
                      <CurrencyInput  className={inputClass} value={projectForm.nilai_kontrak} placeholder="0" onChange={(e) => setProjectForm(p => ({ ...p, nilai_kontrak: e.target.value }))} />
                    </div>
                    <div>
                      <label className={labelClass}>No Ref Eksternal (SPK/PO Klien)</label>
                      <input type="text" className={inputClass} value={projectForm.no_ref_eksternal} onChange={(e) => setProjectForm(p => ({ ...p, no_ref_eksternal: e.target.value }))} />
                    </div>
                    <div className="col-span-2">
                      <label className={labelClass}>Akun Pendapatan Proyek (Laba Rugi)</label>
                      <SearchableSelect options={revenueCoaOptions} value={projectForm.anchor_1} onChange={(val) => setProjectForm(p => ({ ...p, anchor_1: val }))} placeholder="Pilih akun pendapatan proyek..." />
                      <p className="text-[10px] text-[var(--color-muted)] mt-1">Akun pendapatan yang diakui saat penerbitan termin proyek. Kosongkan untuk mengikuti akun pendapatan default / global.</p>
                    </div>
                  </div>

                  <h4 className="text-sm font-bold text-[var(--color-primary)] border-b border-[var(--color-border)] pb-2 mb-4 mt-8">Lainnya</h4>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className={labelClass}>Lokasi Proyek</label>
                      <input type="text" className={inputClass} value={projectForm.lokasi} onChange={(e) => setProjectForm(p => ({ ...p, lokasi: e.target.value }))} />
                    </div>
                    <div>
                      <label className={labelClass}>Tipe Proyek</label>
                      <input type="text" className={inputClass} value={projectForm.tipe} onChange={(e) => setProjectForm(p => ({ ...p, tipe: e.target.value }))} />
                    </div>
                    <div>
                      <label className={labelClass}>Status Operasional</label>
                      <select className={inputClass} value={projectForm.status} onChange={(e) => setProjectForm(p => ({ ...p, status: e.target.value }))}>
                        <option value="Aktif">Aktif / Berjalan</option>
                        <option value="Non-Aktif">Non-Aktif / Selesai</option>
                      </select>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
          </div>
        </div>
      </div>
    </div>
  );
}
