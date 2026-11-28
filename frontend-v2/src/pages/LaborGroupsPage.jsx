// =======================================================================
// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
// =======================================================================
// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
// This file is physically locked. Editing will cause Permission Denied.
// =======================================================================
import { useState, useEffect, useCallback } from 'react';
import { Card, DataTable, Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getLaborGroups, createLaborGroup, updateLaborGroup, deleteLaborGroup,
  getGroupMembers, addGroupMember, removeGroupMember, getWorkers
} from '../api/payroll';
import { exportMasterDataPdf } from '../api/reports';

// PERON Visual Identity
const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-shadow';
const labelClass = 'block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider';

export default function LaborGroupsPage() {
  const { toast } = useToast();
  // Master (Groups)
  const [groups, setGroups] = useState([]);
  const [loadingGroups, setLoadingGroups] = useState(true);
  
  // Detail (Members)
  const [selectedGroup, setSelectedGroup] = useState(null);
  const [members, setMembers] = useState([]);
  const [loadingMembers, setLoadingMembers] = useState(false);
  
  // Workers (for dropdowns)
  const [workers, setWorkers] = useState([]);
  
  // UX Pro Max Panel State
  const [rightPanelMode, setRightPanelMode] = useState('empty'); // 'empty' | 'view_group' | 'create_group'
  const [activeGroupTab, setActiveGroupTab] = useState('members'); // 'members' | 'settings'
  const [searchGroup, setSearchGroup] = useState('');
  
  // Modals / Forms replacements
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(null);
  
  // Form State for Group (Create / Edit)
  const [form, setForm] = useState({ kode: '', nama: '', mandor_worker_kode: '', keterangan: '' });
  
  // Form State for Add Member
  const [memberForm, setMemberForm] = useState({ worker_kode: '' });
  const [addingMember, setAddingMember] = useState(false);

  // Load Groups and Workers
  const loadMaster = useCallback(() => {
    setLoadingGroups(true);
    // [OVERRIDE FROZEN SECTION — RATIFIED 2026-09-09, LABOR-GROUPS AUDIT R2]
    // Availability fix: Promise.all all-or-nothing membuat daftar/dropdown
    // grup kosong jika SALAH SATU request gagal. Fetch kini independen.
    getLaborGroups()
      .then((grps) => setGroups(Array.isArray(grps) ? grps : (grps.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat daftar grup', 'error'))
      .finally(() => setLoadingGroups(false));
    getWorkers()
      .then((wrks) => setWorkers(Array.isArray(wrks) ? wrks : (wrks.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat daftar pekerja', 'error'))
      .finally(() => setLoadingGroups(false));

  }, [toast]);

  // Load Members when a group is selected
  const loadDetail = useCallback(() => {
    if (!selectedGroup) return;
    setLoadingMembers(true);
    getGroupMembers(selectedGroup.kode)
      .then(res => setMembers(Array.isArray(res) ? res : (res.data || [])))
      .catch(e => toast(e?.message || 'Gagal memuat anggota', 'error'))
      .finally(() => setLoadingMembers(false));
  }, [selectedGroup, toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadMaster, 0);
    return () => window.clearTimeout(timer);
  }, [loadMaster]);
  useEffect(() => {
    const timer = window.setTimeout(loadDetail, 0);
    return () => window.clearTimeout(timer);
  }, [loadDetail]);

  const handleSelectGroup = (group) => {
    setSelectedGroup(group);
    setForm({
      kode: group.kode,
      nama: group.nama,
      mandor_worker_kode: group.mandor_worker_kode || '',
      keterangan: group.keterangan || ''
    });
    setRightPanelMode('view_group');
    setActiveGroupTab('members');
  };

  const handleSaveGroup = async () => {
    if (!form.nama.trim()) {
      toast('Nama grup harus diisi', 'warning');
      return;
    }
    setSaving(true);
    try {
      if (rightPanelMode === 'create_group' || !form.kode) {
        await createLaborGroup(form);
        toast('Grup berhasil dibuat', 'success');
      } else {
        await updateLaborGroup(form.kode, form);
        toast('Perubahan disimpan', 'success');
      }
      loadMaster();
      if (rightPanelMode === 'create_group') setRightPanelMode('empty');
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan grup', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteGroup = async (group) => {
    // [OVERRIDE FROZEN SECTION — RATIFIED 2026-09-09, LABOR-GROUPS AUDIT R2]
    // N-2: copy jujur — endpoint DELETE sebenarnya soft-delete (deactivate),
    // bukan hapus permanen (Pillar 1 & Sunken Flaw #3).
    if (!window.confirm(`Nonaktifkan grup ${group.nama}? Grup akan hilang dari daftar aktif dan dapat dipulihkan oleh admin melalui data.`)) return;
    setDeleting(group.kode);
    try {
      await deleteLaborGroup(group.kode);
      toast('Grup dinonaktifkan', 'success');
      setSelectedGroup(null);
      setRightPanelMode('empty');
      loadMaster();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus grup', 'error');
    } finally {
      setDeleting(null);
    }
  };

  const handleAddMember = async () => {
    if (!selectedGroup || !memberForm.worker_kode) return;
    setAddingMember(true);
    try {
      await addGroupMember(selectedGroup.kode, { worker_kode: memberForm.worker_kode });
      toast('Anggota ditambahkan', 'success');
      setMemberForm({ worker_kode: '' });
      loadDetail();
      loadMaster();
    } catch (e) {
      toast(e?.message || 'Gagal menambah anggota', 'error');
    } finally {
      setAddingMember(false);
    }
  };

  const filteredGroups = groups.filter(g => 
    g.nama.toLowerCase().includes(searchGroup.toLowerCase()) || 
    g.kode.toLowerCase().includes(searchGroup.toLowerCase()) ||
    (g.mandor_nama && g.mandor_nama.toLowerCase().includes(searchGroup.toLowerCase()))
  );

  const availableWorkers = workers.filter(w => !members.some(m => m.worker_kode === w.kode));

  const detailColumns = [
    {
      label: 'Pekerja',
      key: 'worker_nama',
      render: (v, row) => (
        <div className="font-bold">
          {v || row.nama}
          <span className="text-xs font-normal text-[var(--color-muted)]"> ({row.worker_kode})</span>
        </div>
      )
    },
    { label: 'Keahlian', key: 'keahlian' },
    {
      label: 'Aksi',
      key: '_aksi',
      render: (_, row) => (
        <Button variant="ghost" size="sm" onClick={async () => {
          if (!window.confirm(`Keluarkan ${row.worker_nama || row.nama} dari grup?`)) return;
          try {
            await removeGroupMember(selectedGroup.kode, row.worker_kode);
            toast('Anggota dikeluarkan', 'success');
            loadDetail();
            loadMaster();
          } catch (e) {
            toast(e?.message || 'Gagal', 'error');
          }
        }} className="text-[var(--color-red)] hover:bg-rose-50">Keluarkan</Button>
      )
    }
  ];

  return (
    <div className="h-full flex flex-col min-h-0 fade-in">
      {/* Header Halaman */}
      <div className="mb-6 flex justify-between items-end">
        <div>
          <h1 className="text-2xl font-extrabold text-[var(--color-foreground)] tracking-tight">Grup Kerja (Labor Groups)</h1>
          <p className="text-sm text-[var(--color-muted)] mt-1">Kelola kelompok pekerja, mandor, dan alokasi keanggotaan.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => exportMasterDataPdf('labor_groups')}>Unduh PDF</Button>
          <Button onClick={() => { setRightPanelMode('create_group'); setSelectedGroup(null); setForm({ kode: '', nama: '', mandor_worker_kode: '', keterangan: '' }); }}>+ Buat Grup Baru</Button>
        </div>
      </div>

      {/* Grid Layout Utama */}
      <div className="grid grid-cols-12 gap-4 h-full min-h-0">
        {/* PANEL KIRI: MASTER (GROUPS) - dinamis 8/12 saat empty, 5/12 saat terisi */}
        <div className={`${rightPanelMode === 'empty' ? 'col-span-8' : 'col-span-5'} flex flex-col h-full min-h-0 transition-all duration-200`}>
          <Card padding="sm" className="flex-1 flex flex-col min-h-0 overflow-hidden">
            <div className="pb-3 border-b border-[var(--color-border)] mb-2 space-y-2">
              <div className="flex justify-between items-center">
                <h3 className="font-bold text-xs uppercase tracking-wider text-[var(--color-muted)]">Daftar Grup Aktif</h3>
                <span className="text-[10px] font-bold text-[var(--color-primary)] px-2 py-0.5 bg-[var(--color-bg-alt)] rounded border border-[var(--color-border)]">{filteredGroups.length} Grup</span>
              </div>
              <div className="relative">
                <input
                  type="text"
                  placeholder="Cari grup, kode, mandor..."
                  className="w-full px-3 py-1.5 pl-8 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:border-[var(--color-primary)] transition-colors"
                  value={searchGroup}
                  onChange={(e) => setSearchGroup(e.target.value)}
                />
                <svg className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-[var(--color-muted)]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
              </div>
            </div>
            <div className="flex-1 overflow-y-auto custom-scrollbar pr-1">
              {loadingGroups && <p className="text-center text-sm text-[var(--color-muted)] py-4">Memuat grup...</p>}
              {!loadingGroups && filteredGroups.length === 0 && <p className="text-center text-sm text-[var(--color-muted)] py-4">Grup tidak ditemukan.</p>}
              
              <div className="space-y-1">
                {filteredGroups.map((row) => {
                  const isSelected = selectedGroup?.kode === row.kode;
                  return (
                    <div 
                      key={row.kode}
                      onClick={() => handleSelectGroup(row)}
                      className={`p-3 rounded-lg border cursor-pointer transition-colors flex justify-between items-center ${
                        isSelected 
                          ? 'bg-[var(--color-primary)]/10 border-[var(--color-primary)] shadow-sm' 
                          : 'bg-transparent border-transparent hover:bg-[var(--color-bg-alt)] hover:border-[var(--color-border)]'
                      }`}
                    >
                      <div className="min-w-0 flex-1 mr-2">
                        <p className={`font-bold text-sm leading-tight truncate ${isSelected ? 'text-[var(--color-primary)]' : 'text-[var(--color-foreground)]'}`}>{row.nama}</p>
                        <p className={`text-[10px] mt-0.5 font-mono-num ${isSelected ? 'text-[var(--color-primary)]/80' : 'text-[var(--color-muted)]'}`}>
                          {row.kode}
                        </p>
                        <p className={`text-[10px] mt-1 flex items-center gap-1 ${isSelected ? 'text-[var(--color-primary)]/70' : 'text-[var(--color-muted)]'}`}>
                          <span>👷</span>
                          <span className="truncate">{row.mandor_nama || <em>Belum ada mandor</em>}</span>
                        </p>
                      </div>
                      <div className="text-right">
                        <span className={`font-bold text-xs px-2.5 py-1 rounded-md border ${isSelected ? 'bg-[var(--color-bg)] border-[var(--color-primary)]/30 text-[var(--color-primary)]' : 'bg-[var(--color-bg-alt)] border-[var(--color-border)] text-[var(--color-muted)]'}`}>
                          {row.jumlah_anggota || 0} Anggota
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </Card>
        </div>

        {/* PANEL KANAN: DETAIL (MEMBERS & SETTINGS) - dinamis 4/12 saat empty, 7/12 saat terisi */}
        <div className={`${rightPanelMode === 'empty' ? 'col-span-4' : 'col-span-7'} flex flex-col h-full min-h-0 transition-all duration-200`}>
          <Card padding="md" className="flex-1 flex flex-col min-h-0 overflow-hidden relative shadow-md border-[var(--color-border)]">
            
            {/* MODE: EMPTY */}
            {rightPanelMode === 'empty' && (
              <div className="flex-1 flex flex-col items-center justify-center text-center p-8 text-[var(--color-muted)]">
                <div className="w-16 h-16 rounded-full bg-[var(--color-bg-alt)] flex items-center justify-center mb-4 text-3xl">
                  👥
                </div>
                <h3 className="text-lg font-bold text-[var(--color-foreground)] mb-1">Pilih Grup Kerja</h3>
                <p className="text-sm max-w-sm">Klik salah satu grup di panel kiri untuk melihat anggota atau tekan "Buat Grup Baru" untuk menambah grup.</p>
              </div>
            )}

            {/* MODE: CREATE GROUP */}
            {rightPanelMode === 'create_group' && (
              <div className="flex flex-col h-full fade-in">
                <div className="flex items-center justify-between mb-4 pb-4 border-b border-[var(--color-border)]">
                  <div>
                    <p className="text-xs font-bold text-[var(--color-primary)] uppercase tracking-wider">Mode Input</p>
                    <h3 className="text-lg font-extrabold text-[var(--color-foreground)]">Buat Grup Baru</h3>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="ghost" size="sm" onClick={() => setRightPanelMode('empty')}>Batal</Button>
                    <Button size="sm" onClick={handleSaveGroup} loading={saving} disabled={saving}>Simpan Grup</Button>
                  </div>
                </div>
                <div className="space-y-4 max-w-lg">
                  <div>
                    <label className={labelClass}>Nama Grup *</label>
                    <input type="text" className={inputClass} value={form.nama} placeholder="Grup Mandor A..."
                      onChange={(e) => setForm(p => ({ ...p, nama: e.target.value }))} />
                  </div>
                  <div>
                    <label className={labelClass}>Pilih Mandor Sementara (Opsional)</label>
                    <select className={inputClass} value={form.mandor_worker_kode} onChange={(e) => setForm(p => ({ ...p, mandor_worker_kode: e.target.value }))}>
                      <option value="">-- Tanpa Mandor / Atur Nanti --</option>
                      {workers.map(w => <option key={w.kode} value={w.kode}>{w.nama} {w.keahlian ? `(${w.keahlian})` : ''}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className={labelClass}>Keterangan Tambahan</label>
                    <textarea className={`${inputClass} resize-none`} rows={3} value={form.keterangan} placeholder="Lokasi proyek, spesialisasi..."
                      onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))}></textarea>
                  </div>
                </div>
              </div>
            )}

            {/* MODE: VIEW / MANAGE GROUP */}
            {rightPanelMode === 'view_group' && selectedGroup && (
              <div className="flex flex-col flex-1 min-h-0 h-full fade-in">
                {/* Header Group */}
                <div className="mb-4 pb-4 border-b border-[var(--color-border)] flex justify-between items-start">
                  <div>
                    <div className="flex items-center gap-3 mb-1">
                      <h3 className="text-2xl font-extrabold text-[var(--color-foreground)]">{selectedGroup.nama}</h3>
                      <span className="text-xs font-bold text-[var(--color-muted)] px-2 py-0.5 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md font-mono-num">{selectedGroup.kode}</span>
                    </div>
                    <p className="text-sm font-medium text-[var(--color-muted)] flex items-center gap-2">
                      <span>Mandor: <strong className="text-[var(--color-foreground)]">{selectedGroup.mandor_nama || 'Belum diatur'}</strong></span>
                      {selectedGroup.keterangan && (
                        <>
                          <span className="text-[var(--color-border)]">•</span>
                          <span>{selectedGroup.keterangan}</span>
                        </>
                      )}
                    </p>
                  </div>
                </div>

                {/* Tabs */}
                <div className="flex border-b border-[var(--color-border)] mb-4">
                  <button
                    className={`px-4 py-2 text-sm font-bold border-b-2 transition-colors ${activeGroupTab === 'members' ? 'border-[var(--color-primary)] text-[var(--color-primary)]' : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-foreground)]'}`}
                    onClick={() => setActiveGroupTab('members')}
                  >
                    Anggota Grup
                  </button>
                  <button
                    className={`px-4 py-2 text-sm font-bold border-b-2 transition-colors ${activeGroupTab === 'settings' ? 'border-[var(--color-primary)] text-[var(--color-primary)]' : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-foreground)]'}`}
                    onClick={() => setActiveGroupTab('settings')}
                  >
                    Pengaturan Grup
                  </button>
                </div>

                {/* Tab Content: Members */}
                {activeGroupTab === 'members' && (
                  <div className="flex flex-col flex-1 min-h-0 fade-in">
                    {/* Form Tambah Anggota - Inline Ergonomic Bar */}
                    <div className="p-3 mb-3 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-lg shrink-0 shadow-sm">
                      <div className="grid grid-cols-12 gap-3 items-end">
                        <div className="col-span-9">
                          <label className={labelClass}>Tambah Pekerja ke Grup</label>
                          <select className={inputClass} value={memberForm.worker_kode} onChange={(e) => setMemberForm(p => ({ ...p, worker_kode: e.target.value }))}>
                            <option value="">-- Cari / Pilih Pekerja --</option>
                            {availableWorkers.map(w => (
                              <option key={w.kode} value={w.kode}>
                                {w.nama} {w.keahlian ? `(${w.keahlian})` : ''} {w.grup_kodes ? `[Grup Lain: ${w.grup_kodes}]` : ''}
                              </option>
                            ))}
                          </select>
                        </div>
                        <div className="col-span-3">
                          <Button onClick={handleAddMember} loading={addingMember} disabled={!memberForm.worker_kode} className="w-full shadow-sm">
                            + Tambah
                          </Button>
                        </div>
                      </div>
                    </div>

                    {/* Tabel Anggota */}
                    <div className="flex-1 min-h-0 overflow-y-auto custom-scrollbar pr-1">
                      <DataTable 
                        columns={detailColumns} 
                        data={members} 
                        loading={loadingMembers} 
                        emptyText="Grup ini belum memiliki anggota." 
                      />
                    </div>
                  </div>
                )}

                {/* Tab Content: Settings */}
                {activeGroupTab === 'settings' && (
                  <div className="flex flex-col flex-1 min-h-0 fade-in overflow-y-auto custom-scrollbar pr-1">
                    <div className="max-w-lg space-y-4">
                      <div>
                        <label className={labelClass}>Nama Grup *</label>
                        <input type="text" className={inputClass} value={form.nama} placeholder="Nama Grup"
                          onChange={(e) => setForm(p => ({ ...p, nama: e.target.value }))} />
                      </div>
                      <div>
                        <label className={labelClass}>Mandor Grup</label>
                        <select className={inputClass} value={form.mandor_worker_kode} onChange={(e) => setForm(p => ({ ...p, mandor_worker_kode: e.target.value }))}>
                          <option value="">-- Kosongkan --</option>
                          {workers.map(w => <option key={w.kode} value={w.kode}>{w.nama} {w.keahlian ? `(${w.keahlian})` : ''}</option>)}
                        </select>
                      </div>
                      <div>
                        <label className={labelClass}>Keterangan</label>
                        <textarea className={`${inputClass} resize-none`} rows={3} value={form.keterangan} placeholder="Keterangan..."
                          onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))}></textarea>
                      </div>
                      <div className="pt-4 flex gap-2">
                        <Button onClick={handleSaveGroup} loading={saving} disabled={saving} className="min-w-[120px]">Simpan Perubahan</Button>
                      </div>
                    </div>

                    <div className="mt-8 pt-6 border-t border-[var(--color-border)] max-w-lg">
                      {/* [OVERRIDE FROZEN SECTION — RATIFIED 2026-09-09, LABOR-GROUPS AUDIT R2] */}
                      <h4 className="text-sm font-bold text-rose-600 mb-2">Zona Berbahaya</h4>
                      <p className="text-xs text-[var(--color-muted)] mb-3">Menonaktifkan grup akan menyembunyikannya dari daftar aktif dan melepaskan status keanggotaannya (pekerja tidak terhapus). Ini soft-delete — grup masih dapat dipulihkan oleh admin melalui data, bukan terhapus permanen.</p>
                      <Button variant="ghost" onClick={() => handleDeleteGroup(selectedGroup)} loading={deleting === selectedGroup.kode} className="text-[var(--color-red)] hover:bg-rose-50 dark:hover:bg-rose-900/20 border border-rose-200 dark:border-rose-800/30">
                        Nonaktifkan Grup Ini
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
