import { formatRp } from '../utils/format';
import { CurrencyInput, MaskedInput } from '../components/ui';
// [FULL FROZEN FILE] - Do not modify without OVERRIDE FROZEN FUNCTION
// =======================================================================
// [AI CONTEXT] ACTIVE DATABASE TABLES: employees
// =======================================================================
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, Button, CreatableCombobox } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import { getEmployees, createEmployee, updateEmployee, deleteEmployee, reactivateEmployee } from '../api/payroll';
// import { getCoaList } from '../api/coa'; // ARCHIVED: unused
import { exportMasterDataPdf } from '../api/reports';
import { getTaxPtkpList } from '../api/tax';
import { getSettings } from '../api/settings';

// ── Helpers ───────────────────────────────────────────────────────────────────
/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

const fmt = (v, fallback = '—') => (v && String(v).trim() !== '') ? v : fallback;
const fmtDate = (v) => {
  if (!v) return '—';
  try { return new Date(v).toLocaleDateString('id-ID', { day: '2-digit', month: 'long', year: 'numeric' }); }
  catch { return v; }
};

const formatKtp = (val) => {
  if (!val) return '—';
  const digits = String(val).replace(/\D/g, '');
  const match = digits.match(/.{1,4}/g);
  return match ? match.join('-') : val;
};


// ── Style tokens ──────────────────────────────────────────────────────────────
const inputClass = 'w-full px-3 py-2 bg-transparent border border-[var(--color-border)] hover:border-[var(--color-primary)] focus:border-[var(--color-primary)] focus:bg-[var(--color-bg)] transition-colors rounded-md text-sm focus:outline-none font-medium text-[var(--color-foreground)]';
const inputDisabledClass = 'w-full px-3 py-2 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md text-sm font-medium text-[var(--color-muted)] cursor-not-allowed opacity-70';
const labelClass = 'block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider';

// ── Schema-driven initial form state (mirrors runner.py employees table) ──────
// Excludes: id, is_active, created_at, created_by, updated_at, updated_by, branch_id (system-generated)
const INITIAL_FORM = {
  kode: null,
  nama: '', jabatan: '', divisi: '',
  no_ktp: '', npwp: '', npwp_ada: 0,
  no_telp: '', kontak_darurat_nama: '', kontak_darurat_telp: '',
  golongan_darah: '', email: '',
  alamat: '', kota: '', provinsi: '', kode_pos: '',
  foto_ktp: '',
  jenis_pegawai: 'Tetap', status_ptkp: '', skema_pemotongan: 'GROSS',
  gaji_pokok: '', tunj_jabatan_standar: '', tunj_transport_standar: '', tunj_makan_standar: '',
  tgl_masuk: '', tgl_lahir: '', tgl_keluar: '', alasan_keluar: '',
  status: 'Aktif',
  ikut_bpjs_kes: 0, no_bpjs_kes: '', ikut_bpjs_tk: 0, no_bpjs_tk: '', kelas_risiko_jkk: '4',
  // bank fields (runner.py: TO BE DEPRECATED — kept for backward compatibility)
  bank_nama: '', bank_rekening: '', bank_atas_nama: '',
  coa_beban_gaji_kode: '', coa_hutang_gaji_kode: '', coa_kasbon_kode: '', anchor_1: 'BULANAN_FULL', anchor_2: ''
};

// ── Status badge ──────────────────────────────────────────────────────────────
const StatusBadge = ({ status, isActive = 1 }) => {
  const isAktif = status === 'Aktif' && isActive !== 0;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-bold ${isAktif
        ? 'bg-[var(--color-green-light)] text-[var(--color-success)] dark:bg-green-900/30 dark:text-green-400'
        : 'bg-[var(--color-red-light)] text-[var(--color-error)] dark:bg-red-900/30 dark:text-red-400'
      }`}>
      <span className={`w-1.5 h-1.5 rounded-full ${isAktif ? 'bg-[var(--color-success)]' : 'bg-[var(--color-error)]'}`} />
      {isAktif ? 'Aktif' : 'Non-Aktif'}
    </span>
  );
};

// ── View field (read-only display) ────────────────────────────────────────────
const ViewField = ({ label, value, mono = false }) => (
  <div className="flex flex-col justify-center p-3.5 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)]/60 shadow-sm transition-all hover:border-[var(--color-primary)]/40 hover:shadow-md">
    <p className="text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider mb-1.5">{label}</p>
    <p className={`text-sm leading-tight ${mono ? 'font-mono-num font-semibold' : 'font-medium'} text-[var(--color-foreground)]`}>
      {value || <span className="text-[var(--color-muted)] italic opacity-50">—</span>}
    </p>
  </div>
);

// ── Tab button for both view and edit ─────────────────────────────────────────
const TabBtn = ({ id, active, label, onClick }) => (
  <button type="button" onClick={() => onClick(id)}
    className={`px-5 py-3 text-sm font-bold border-b-2 transition-all ${active
        ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
        : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-foreground)] hover:border-[var(--color-border)]'
      }`}>
    {label}
  </button>
);

// ── View Panel ────────────────────────────────────────────────────────────────
function ViewPanel({ emp, onEdit, onDelete, onReactivate, deleting, reactivating, ptkpList = [], disabled = false, canEdit = true, canDelete = true }) {
  const [tab, setTab] = useState('identitas');
  const ptkpObj = ptkpList.find(o => o.kode === emp.status_ptkp);
  const ptkpLabel = emp.status_ptkp ? `${emp.status_ptkp} — ${ptkpObj?.label || ''}` : '—';

  return (
    <div className="flex flex-col h-full fade-in">
      {/* Header Profile */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between mb-2 p-6 rounded-2xl bg-[var(--color-bg-alt)] border border-[var(--color-border)] shadow-sm gap-4">
        <div className="flex items-center gap-5">
          <div className="w-16 h-16 rounded-full bg-gradient-to-tr from-[var(--color-primary)] to-[var(--color-info)] flex items-center justify-center text-white text-2xl font-extrabold shadow-lg shrink-0 border-2 border-[var(--color-bg)]">
            {emp.nama ? emp.nama.charAt(0).toUpperCase() : '?'}
          </div>
          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <StatusBadge status={emp.status} />
              <span className="text-xs font-mono-num font-bold text-[var(--color-muted)] bg-[var(--color-bg)] px-2 py-0.5 rounded-md border border-[var(--color-border)] shadow-sm">{emp.kode}</span>
            </div>
            <h3 className="text-2xl font-extrabold text-[var(--color-foreground)] leading-tight tracking-tight">{emp.nama}</h3>
            <p className="text-sm font-medium text-[var(--color-muted)] mt-1">
              {fmt(emp.jabatan)} {emp.jabatan && emp.divisi ? <span className="mx-2 opacity-40">•</span> : ''} {fmt(emp.divisi)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0 self-end sm:self-auto">
          {(emp.status === 'Aktif' && emp.is_active !== 0) ? (
            canDelete && (
              <Button size="sm" variant="ghost" onClick={() => onDelete(emp)}
                loading={deleting === emp.kode}
                disabled={disabled}
                className="text-[var(--color-error)] hover:bg-[var(--color-red-light)] dark:hover:bg-rose-900/20 border border-transparent hover:border-[color-mix(in_srgb,var(--color-error)_30%,transparent)]">Nonaktifkan</Button>
            )
          ) : (
            canEdit && (
              <Button size="sm" variant="primary" onClick={() => onReactivate && onReactivate(emp)}
                loading={reactivating === emp.kode}
                disabled={disabled}>Aktifkan Kembali</Button>
            )
          )}
          {canEdit && (
            <Button size="sm" onClick={onEdit} disabled={disabled} className="shadow-md">✏️ Edit Data</Button>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-[var(--color-border)] mb-6 px-2">
        {[
          { id: 'identitas', label: 'Identitas' },
          { id: 'kontak', label: 'Kontak & Alamat' },
          { id: 'pajak', label: 'Profil Pajak' },
          { id: 'kompensasi', label: 'Kompensasi & Bank' },
        ].map(t => <TabBtn key={t.id} id={t.id} active={tab === t.id} label={t.label} onClick={setTab} />)}
      </div>

      {/* Tab Content - View Mode */}
      <div className="overflow-y-auto flex-1 pr-1 custom-scrollbar pb-6">
        {tab === 'identitas' && (
          <div className="animate-fade-in-up space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              <ViewField label="Jenis Pegawai" value={fmt(emp.jenis_pegawai)} />
              <ViewField label="Status" value={<StatusBadge status={emp.status} />} />
              <ViewField label="No. KTP" value={formatKtp(emp.no_ktp)} mono />
              <ViewField label="Golongan Darah" value={fmt(emp.golongan_darah)} />
              <ViewField label="Tgl Lahir" value={fmtDate(emp.tgl_lahir)} />
              <ViewField label="Tgl Masuk" value={fmtDate(emp.tgl_masuk)} />
              {emp.status === 'Non-Aktif' && <>
                <ViewField label="Tgl Keluar" value={fmtDate(emp.tgl_keluar)} />
                <ViewField label="Alasan Keluar" value={fmt(emp.alasan_keluar)} />
              </>}
            </div>
            {emp.foto_ktp && (
              <div className="pt-2">
                <p className="text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider mb-2">Foto KTP / Identitas</p>
                <div className="inline-block p-1 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-xl shadow-sm">
                  <img src={emp.foto_ktp} alt="KTP" className="h-32 w-auto rounded-lg object-cover" />
                </div>
              </div>
            )}
          </div>
        )}

        {tab === 'kontak' && (
          <div className="animate-fade-in-up space-y-8">
            <div>
              <h4 className="text-sm font-extrabold text-[var(--color-foreground)] mb-4 flex items-center gap-2">
                <span>📍</span> Informasi Alamat
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                <ViewField label="No. HP / Telp" value={fmt(emp.no_telp)} mono />
                <ViewField label="Email" value={fmt(emp.email)} />
                <div className="sm:col-span-2 lg:col-span-3">
                  <ViewField label="Alamat Domisili Lengkap" value={fmt(emp.alamat)} />
                </div>
                <ViewField label="Kota" value={fmt(emp.kota)} />
                <ViewField label="Provinsi" value={fmt(emp.provinsi)} />
                <ViewField label="Kode Pos" value={fmt(emp.kode_pos)} mono />
              </div>
            </div>
            
            <div className="p-5 rounded-2xl bg-[color-mix(in_srgb,var(--color-amber-light)_50%,transparent)] dark:bg-orange-900/10 border border-[var(--color-amber-light)] dark:border-orange-900/30 shadow-sm">
              <h4 className="text-sm font-extrabold text-[var(--color-warning)] dark:text-orange-400 mb-4 flex items-center gap-2">
                <span>🚑</span> Kontak Darurat (Emergency)
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <ViewField label="Nama Kontak Darurat" value={fmt(emp.kontak_darurat_nama)} />
                <ViewField label="No. Telp Darurat" value={fmt(emp.kontak_darurat_telp)} mono />
              </div>
            </div>
          </div>
        )}

        {tab === 'pajak' && (
          <div className="animate-fade-in-up space-y-8">
            <div>
              <h4 className="text-sm font-extrabold text-[var(--color-foreground)] mb-4 flex items-center gap-2">
                <span>⚖️</span> Perpajakan (PPh 21)
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 p-5 rounded-2xl bg-[var(--color-bg-alt)] border border-[var(--color-border)] shadow-sm">
                <ViewField label="Status NPWP" value={emp.npwp_ada === 1 ? '✅ Memiliki NPWP' : '❌ Tidak Punya'} />
                <ViewField label="Nomor NPWP" value={fmt(emp.npwp)} mono />
                <div className="sm:col-span-1">
                  <ViewField label="Skema Pemotongan Pajak" value={emp.skema_pemotongan || 'GROSS'} />
                </div>
                <div className="sm:col-span-1">
                  <ViewField label="Status PTKP (Penghasilan Tidak Kena Pajak)" value={ptkpLabel} />
                </div>
                <div className="sm:col-span-2">
                  <ViewField label="Kelas Risiko JKK (BPJS TK)" value={`Kelas ${emp.kelas_risiko_jkk || '4'}`} />
                </div>
              </div>
            </div>
            <div>
              <h4 className="text-sm font-extrabold text-[var(--color-foreground)] mb-4 flex items-center gap-2">
                <span>🏥</span> Kepesertaan BPJS
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 p-5 rounded-2xl bg-[var(--color-bg-alt)] border border-[var(--color-border)] shadow-sm">
                <ViewField label="Status BPJS Kesehatan" value={emp.ikut_bpjs_kes === 1 ? '✅ Aktif Ikut' : '❌ Tidak Ikut'} />
                <ViewField label="Nomor BPJS Kesehatan" value={fmt(emp.no_bpjs_kes)} mono />
                <ViewField label="Status BPJS Ketenagakerjaan" value={emp.ikut_bpjs_tk === 1 ? '✅ Aktif Ikut' : '❌ Tidak Ikut'} />
                <ViewField label="Nomor BPJS Ketenagakerjaan" value={fmt(emp.no_bpjs_tk)} mono />
              </div>
            </div>
          </div>
        )}

        {tab === 'kompensasi' && (
          <div className="animate-fade-in-up space-y-6">
            <div className="p-4 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)] shadow-sm">
              <p className="text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider mb-1">Skema Penggajian</p>
              <p className="text-sm font-bold text-[var(--color-foreground)]">
                {emp.anchor_1 === 'MINGGUAN_MURNI'
                  ? '⚡ Murni Mingguan (Tanpa Gaji Bulanan)'
                  : emp.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN'
                  ? '🔄 Campuran (Gaji Pokok Bulanan, Tunjangan Harian Mingguan)'
                  : '📅 Bulanan Penuh (Gaji Pokok & Tunjangan Akhir Bulan)'}
              </p>
            </div>

            <div>
              <h4 className="text-sm font-extrabold text-[var(--color-foreground)] mb-4 flex items-center gap-2">
                <span>💰</span> Komponen Gaji & Tunjangan Standar
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 p-5 rounded-2xl bg-[color-mix(in_srgb,var(--color-green-light)_30%,transparent)] dark:bg-green-900/10 border border-[var(--color-green-light)] dark:border-green-900/30 shadow-sm">
                <div className="col-span-1 sm:col-span-2 lg:col-span-4 p-6 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)] flex flex-col justify-center items-center text-center shadow-sm">
                  <p className="text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider mb-2">Gaji Pokok</p>
                  <p className="text-4xl font-extrabold font-mono-num text-[var(--color-primary)]">{formatRp(emp.gaji_pokok)}</p>
                </div>
                <ViewField label="Tunjangan Jabatan" value={formatRp(emp.tunj_jabatan_standar)} mono />
                <ViewField label="Tunjangan Transport" value={formatRp(emp.tunj_transport_standar)} mono />
                <ViewField label="Tunjangan Makan" value={formatRp(emp.tunj_makan_standar)} mono />
                <div className="hidden lg:block"></div>
              </div>
            </div>

            <div>
              <h4 className="text-sm font-extrabold text-[var(--color-foreground)] mb-4 flex items-center gap-2">
                <span>🏦</span> Akun Bank Pencairan
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <ViewField label="Nama Bank / E-Wallet" value={fmt(emp.bank_nama)} />
                <ViewField label="No. Rekening" value={fmt(emp.bank_rekening)} mono />
                <div className="sm:col-span-2">
                  <ViewField label="Nama Pemilik Rekening" value={fmt(emp.bank_atas_nama)} />
                </div>
              </div>
            </div>

            <div>
              <h4 className="text-sm font-extrabold text-[var(--color-foreground)] mb-4 flex items-center gap-2">
                <span>🔗</span> Pemetaan Akuntansi (COA)
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 p-5 rounded-2xl bg-[var(--color-bg-alt)] border border-[var(--color-border)] shadow-sm">
                <ViewField label="COA Beban Gaji" value={emp.coa_beban_gaji_kode || 'Otomatis Default'} mono />
                <ViewField label="COA Hutang Gaji" value={emp.coa_hutang_gaji_kode || 'Otomatis Default'} mono />
                <ViewField label="COA Kasbon / Piutang" value={emp.coa_kasbon_kode || 'Otomatis Default'} mono />
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Edit Panel Helpers ─────────────────────────────────────────────────────────
const Section = ({ title, children, icon = '', rightContent = null }) => (
  <div className="mb-8">
    {(title || rightContent) && (
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4">
        <div className="flex items-center gap-2">
          {icon && <span>{icon}</span>}
          {title && <h4 className="text-sm font-extrabold text-[var(--color-foreground)]">{title}</h4>}
        </div>
        {rightContent && <div>{rightContent}</div>}
      </div>
    )}
    <div className="grid grid-cols-12 gap-y-5 gap-x-4 p-5 rounded-2xl bg-[var(--color-bg)] border border-[var(--color-border)] shadow-sm">
      {children}
    </div>
  </div>
);

// ── Edit Panel ────────────────────────────────────────────────────────────────
function EditPanel({ form, setForm, onSave, onCancel, saving, uploading, onFileUpload, isEditMode, jabatanSuggestions = [], divisiSuggestions = [], bankSuggestions = [], disabled = false, ptkpList = [], isPemotongPPh21 = true }) {
  const [tab, setTab] = useState('identitas');
  const handleChange = (field) => (e) => {
    let val = e.target.value;
    if (['kode', 'nama', 'jabatan', 'divisi', 'alamat', 'kota', 'provinsi', 'bank_nama', 'bank_atas_nama', 'kontak_darurat_nama', 'npwp', 'no_ktp'].includes(field)) {
      val = val.toUpperCase();
    } else if (field === 'email') {
      val = val.toLowerCase();
    }
    setForm(p => ({ ...p, [field]: val }));
  };

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-2 p-6 rounded-2xl bg-[var(--color-bg-alt)] border border-[var(--color-border)] shadow-sm shrink-0">
        <div>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md text-[10px] font-black uppercase tracking-widest bg-[var(--color-primary)]/10 text-[var(--color-primary)] mb-2 shadow-sm border border-[var(--color-primary)]/20">
            {isEditMode ? 'Mode Edit Data' : 'Tambah Karyawan Baru'}
          </span>
          <h3 className="text-2xl font-extrabold text-[var(--color-foreground)] leading-tight tracking-tight">
            {isEditMode ? form.nama || form.kode : 'Lengkapi Profil Karyawan'}
          </h3>
        </div>
        <div className="flex gap-2 shrink-0 self-end sm:self-auto">
          <Button variant="ghost" onClick={onCancel} className="border border-transparent hover:border-[var(--color-border)]">Batal</Button>
          <Button onClick={onSave} loading={saving} disabled={saving || disabled} className="min-w-[140px] shadow-md hover:shadow-lg transition-shadow">
            {form.kode ? 'Simpan Perubahan' : 'Tambahkan Karyawan'}
          </Button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-[var(--color-border)] mb-4">
        {[
          { id: 'identitas', label: 'Identitas' },
          { id: 'kontak', label: 'Kontak & Alamat' },
          { id: 'pajak', label: 'Profil Pajak' },
          { id: 'kompensasi', label: 'Kompensasi & Bank' },
        ].map(t => <TabBtn key={t.id} id={t.id} active={tab === t.id} label={t.label} onClick={setTab} />)}
      </div>

      <div className="overflow-y-auto flex-1 px-2 custom-scrollbar pb-6">
        {tab === 'identitas' && (
          <div className="animate-fade-in-up space-y-4">
            
            {/* Informasi Dasar */}
            <Section 
              title="Informasi Dasar" 
              icon="👤"
              rightContent={
                <div className="flex items-center gap-3">
                  <label className="text-xs font-bold text-[var(--color-muted)] whitespace-nowrap hidden sm:block">Kode Karyawan:</label>
                  {isEditMode ? (
                    <div className="inline-flex items-center px-3 py-1 bg-[var(--color-bg)] border border-[var(--color-border)] rounded shadow-sm">
                      <span className="text-sm font-bold font-mono-num text-[var(--color-foreground)] tracking-wide">{form.kode}</span>
                    </div>
                  ) : (
                    <div className="relative">
                      <input type="text" className="px-3 py-1.5 text-sm bg-[var(--color-bg)] border border-[var(--color-border)] rounded font-mono-num font-bold w-full sm:w-48 focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] focus:border-transparent transition-all" value={form.kode || ''} placeholder="Auto (Kosongkan)" onChange={handleChange('kode')} />
                      {form.kode && form.kode.length > 0 && (
                        <div className="absolute -bottom-5 right-0 text-[10px] font-bold text-[var(--color-warning)] dark:text-amber-400 whitespace-nowrap">⚠️ Override Manual Aktif</div>
                      )}
                    </div>
                  )}
                </div>
              }
            >
              <div className="col-span-12 sm:col-span-12">
                <label className={labelClass}>Nama Lengkap (Sesuai KTP) *</label>
                <input autoFocus type="text" className={`${inputClass} font-bold text-lg`} value={form.nama} placeholder="Contoh: Budi Santoso"
                  onChange={handleChange('nama')} />
              </div>
              
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>No. KTP (16 Digit)</label>
                <MaskedInput maxLength="16" className={`${inputClass} font-mono-num`} value={form.no_ktp} placeholder="Contoh: 3201-0112-0590-0001"
                  onChange={handleChange('no_ktp')} />
              </div>
              <div className="col-span-12 sm:col-span-3">
                <label className={labelClass}>Golongan Darah</label>
                <select className={inputClass} value={form.golongan_darah} onChange={handleChange('golongan_darah')}>
                  <option value="">-- Pilih --</option>
                  <option value="A">A</option>
                  <option value="B">B</option>
                  <option value="AB">AB</option>
                  <option value="O">O</option>
                </select>
              </div>
              <div className="col-span-12 sm:col-span-3">
                <label className={labelClass}>Tgl Lahir</label>
                <input type="date" className={inputClass} value={form.tgl_lahir} onChange={handleChange('tgl_lahir')} />
              </div>
            </Section>

            <Section title="Pekerjaan & Jabatan" icon="💼">
              <div className="col-span-12 sm:col-span-4">
                <label className={labelClass}>Jenis Pegawai</label>
                <select className={inputClass} value={form.jenis_pegawai} onChange={handleChange('jenis_pegawai')}>
                  <option value="Tetap">Karyawan Tetap</option>
                  <option value="Tidak Tetap">Karyawan Tidak Tetap</option>
                </select>
              </div>
              <div className="col-span-12 sm:col-span-4">
                <label className={labelClass}>Jabatan</label>
                <CreatableCombobox
                  className={inputClass}
                  value={form.jabatan}
                  options={jabatanSuggestions}
                  placeholder="Staff, Supervisor..."
                  onChange={handleChange('jabatan')}
                  uppercase={true}
                />
              </div>
              <div className="col-span-12 sm:col-span-4">
                <label className={labelClass}>Divisi</label>
                <CreatableCombobox
                  className={inputClass}
                  value={form.divisi}
                  options={divisiSuggestions}
                  placeholder="Finance, IT, HRD..."
                  onChange={handleChange('divisi')}
                  uppercase={true}
                />
              </div>
            </Section>

            <Section title="Status Keaktifan" icon="📊">
              <div className="col-span-12 sm:col-span-4">
                <label className={labelClass}>Tanggal Masuk</label>
                <input type="date" className={inputClass} value={form.tgl_masuk} onChange={handleChange('tgl_masuk')} />
              </div>
              <div className="col-span-12 sm:col-span-4">
                <label className={labelClass}>Status Karyawan Saat Ini</label>
                <select className={inputClass} value={form.status} onChange={(e) => {
                  const val = e.target.value;
                  setForm(p => ({
                    ...p, status: val, ...(val === 'Aktif' ? { tgl_keluar: '', alasan_keluar: '' } : {})
                  }));
                }}>
                  <option value="Aktif">Aktif Bekerja</option>
                  <option value="Non-Aktif">Resign / Non-Aktif</option>
                </select>
              </div>

              {form.status === 'Non-Aktif' && (
                <div className="col-span-12 mt-2 p-5 rounded-xl bg-[color-mix(in_srgb,var(--color-red-light)_50%,transparent)] dark:bg-rose-900/10 border border-[color-mix(in_srgb,var(--color-error)_25%,transparent)] dark:border-rose-900/30 animate-fade-in-up">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <label className={labelClass}>Tanggal Keluar</label>
                      <input type="date" className={inputClass} value={form.tgl_keluar} onChange={handleChange('tgl_keluar')} />
                    </div>
                    <div>
                      <label className={labelClass}>Alasan Berhenti / Keluar</label>
                      <input type="text" className={inputClass} value={form.alasan_keluar} onChange={handleChange('alasan_keluar')} placeholder="Habis kontrak, resign..." />
                    </div>
                  </div>
                </div>
              )}
            </Section>

            <Section title="Dokumen Identitas" icon="📸">
              <div className="col-span-12">
                <label className={labelClass}>Upload Foto KTP</label>
                <div className="flex items-center gap-4">
                  <input type="file" accept="image/*" onChange={onFileUpload} disabled={uploading}
                    className="text-sm file:mr-4 file:py-2 file:px-5 file:rounded-lg file:border-0 file:text-xs file:font-bold file:bg-[var(--color-primary)]/10 file:text-[var(--color-primary)] hover:file:bg-[var(--color-primary)]/20 transition-colors cursor-pointer" />
                  {uploading && <span className="text-xs font-bold text-[var(--color-warning)] animate-pulse">Sedang Mengupload…</span>}
                </div>
                {form.foto_ktp && (
                  <div className="mt-4 p-2 bg-[var(--color-bg-alt)] rounded-xl border border-[var(--color-border)] inline-block">
                    <img src={form.foto_ktp} alt="KTP Preview" className="h-32 w-auto rounded-lg object-cover shadow-sm" />
                  </div>
                )}
              </div>
            </Section>
          </div>
        )}

        {tab === 'kontak' && (
          <div className="animate-fade-in-up space-y-2">
            <Section title="Informasi Alamat & Kontak" icon="📍">
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>No. HP / Telp Pribadi</label>
                <input type="text" className={`${inputClass} font-mono-num`} value={form.no_telp} placeholder="Contoh: 08123456789"
                  onChange={handleChange('no_telp')} />
              </div>
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>Email Aktif</label>
                <input type="email" className={inputClass} value={form.email || ''} placeholder="karyawan@perusahaan.com"
                  onChange={handleChange('email')} />
              </div>
              <div className="col-span-12">
                <label className={labelClass}>Alamat Domisili Lengkap</label>
                <textarea rows="3" className={`${inputClass} resize-none`} value={form.alamat} placeholder="Nama jalan, RT/RW, nomor rumah, patokan lokasi..."
                  onChange={handleChange('alamat')} />
              </div>
              <div className="col-span-12 sm:col-span-5">
                <label className={labelClass}>Kota / Kabupaten</label>
                <input type="text" className={inputClass} value={form.kota} onChange={handleChange('kota')} placeholder="Kota Domisili" />
              </div>
              <div className="col-span-12 sm:col-span-4">
                <label className={labelClass}>Provinsi</label>
                <input type="text" className={inputClass} value={form.provinsi} onChange={handleChange('provinsi')} placeholder="Provinsi" />
              </div>
              <div className="col-span-12 sm:col-span-3">
                <label className={labelClass}>Kode Pos</label>
                <input type="text" className={`${inputClass} font-mono-num`} value={form.kode_pos} onChange={handleChange('kode_pos')} placeholder="00000" />
              </div>
            </Section>

            <Section title="Kontak Darurat (Emergency)" icon="🚑">
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>Nama Kontak</label>
                <input type="text" className={inputClass} value={form.kontak_darurat_nama} placeholder="Nama keluarga atau kerabat..."
                  onChange={handleChange('kontak_darurat_nama')} />
              </div>
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>Nomor Telepon Darurat</label>
                <input type="text" className={`${inputClass} font-mono-num`} value={form.kontak_darurat_telp} placeholder="08..."
                  onChange={handleChange('kontak_darurat_telp')} />
              </div>
            </Section>
          </div>
        )}

        {tab === 'pajak' && (
          <div className="animate-fade-in-up space-y-2">
            <Section title="Perpajakan (PPh 21)" icon="⚖️">
              <div className="col-span-12 sm:col-span-4">
                <label className={labelClass}>Memiliki NPWP?</label>
                <select className={inputClass} value={form.npwp_ada}
                  onChange={(e) => {
                    const val = parseInt(e.target.value, 10);
                    setForm(p => ({ ...p, npwp_ada: val, ...(val === 0 ? { npwp: '' } : {}) }));
                  }}>
                  <option value={1}>✅ Punya NPWP</option>
                  <option value={0}>❌ Tidak Punya</option>
                </select>
              </div>
              <div className="col-span-12 sm:col-span-8">
                <label className={labelClass}>Nomor NPWP</label>
                <input type="text" className={`${form.npwp_ada === 0 ? inputDisabledClass : inputClass} font-mono-num transition-colors`}
                  value={form.npwp} placeholder={form.npwp_ada === 0 ? 'Karyawan tidak memiliki NPWP' : 'Masukkan 15 atau 16 digit NPWP'}
                  onChange={handleChange('npwp')}
                  disabled={form.npwp_ada === 0} />
              </div>
              <div className="col-span-12 sm:col-span-6 mt-2">
                <label className={labelClass}>Skema Pemotongan Pajak *</label>
                <select className={inputClass} value={form.skema_pemotongan || 'GROSS'} onChange={handleChange('skema_pemotongan')}>
                  <option value="GROSS">GROSS (Dipotong dari gaji)</option>
                  <option value="NETT">NETT (Ditanggung perusahaan)</option>
                </select>
              </div>
              <div className="col-span-12 sm:col-span-6 mt-2">
                <label className={labelClass}>
                  Status PTKP (Penghasilan Tidak Kena Pajak) {isPemotongPPh21 ? '*' : '(Opsional — Non-Pemotong PPh 21)'}
                </label>
                <select className={inputClass} value={form.status_ptkp || ''} onChange={handleChange('status_ptkp')}>
                  <option value="">{isPemotongPPh21 ? '— Pilih Status PTKP Karyawan —' : '— Opsional / Tidak Diisi —'}</option>
                  {ptkpList
                    .filter(opt => opt.is_active === 1 || opt.kode === form.status_ptkp)
                    .map(opt => (
                      <option key={opt.kode} value={opt.kode}>
                        {opt.kode} — {opt.label} {opt.is_active !== 1 ? '(Nonaktif)' : ''}
                      </option>
                    ))}
                </select>
              </div>
            </Section>

            <Section title="Kepesertaan BPJS" icon="🏥">
              <div className="col-span-12 sm:col-span-6 p-5 bg-[color-mix(in_srgb,var(--color-blue-light)_30%,transparent)] dark:bg-blue-900/10 border border-[var(--color-blue-light)] dark:border-blue-900/30 rounded-xl">
                <p className="text-xs font-extrabold text-[var(--color-info)] dark:text-blue-400 mb-4">BPJS Kesehatan</p>
                <div className="space-y-4">
                  <div>
                    <label className={labelClass}>Keikutsertaan</label>
                    <select className={inputClass} value={form.ikut_bpjs_kes}
                      onChange={(e) => {
                        const val = parseInt(e.target.value, 10);
                        setForm(p => ({ ...p, ikut_bpjs_kes: val, ...(val === 0 ? { no_bpjs_kes: '' } : {}) }));
                      }}>
                      <option value={1}>✅ Ikut (Aktif)</option>
                      <option value={0}>❌ Tidak Ikut</option>
                    </select>
                  </div>
                  <div>
                    <label className={labelClass}>Nomor BPJS Kesehatan</label>
                    <input type="text" className={`${form.ikut_bpjs_kes === 0 ? inputDisabledClass : inputClass} font-mono-num`}
                      value={form.no_bpjs_kes || ''} placeholder="Masukkan nomor jika ikut"
                      onChange={handleChange('no_bpjs_kes')}
                      disabled={form.ikut_bpjs_kes === 0} />
                  </div>
                </div>
              </div>

              <div className="col-span-12 sm:col-span-6 p-5 bg-[color-mix(in_srgb,var(--color-green-light)_30%,transparent)] dark:bg-emerald-900/10 border border-[color-mix(in_srgb,var(--color-success)_25%,transparent)] dark:border-emerald-900/30 rounded-xl">
                <p className="text-xs font-extrabold text-[var(--color-success)] dark:text-emerald-400 mb-4">BPJS Ketenagakerjaan</p>
                <div className="space-y-4">
                  <div>
                    <label className={labelClass}>Keikutsertaan</label>
                    <select className={inputClass} value={form.ikut_bpjs_tk}
                      onChange={(e) => {
                        const val = parseInt(e.target.value, 10);
                        setForm(p => ({ ...p, ikut_bpjs_tk: val, ...(val === 0 ? { no_bpjs_tk: '' } : {}) }));
                      }}>
                      <option value={1}>✅ Ikut (Aktif)</option>
                      <option value={0}>❌ Tidak Ikut</option>
                    </select>
                  </div>
                  <div>
                    <label className={labelClass}>Nomor BPJS TK</label>
                    <input type="text" className={`${form.ikut_bpjs_tk === 0 ? inputDisabledClass : inputClass} font-mono-num`}
                      value={form.no_bpjs_tk || ''} placeholder="Masukkan nomor jika ikut"
                      onChange={handleChange('no_bpjs_tk')}
                      disabled={form.ikut_bpjs_tk === 0} />
                  </div>
                  <div>
                    <label className={labelClass}>Tingkat Risiko JKK</label>
                    <select className={form.ikut_bpjs_tk === 0 ? inputDisabledClass : inputClass}
                      value={form.kelas_risiko_jkk || '4'} onChange={handleChange('kelas_risiko_jkk')}
                      disabled={form.ikut_bpjs_tk === 0}>
                      <option value="1">Kelas 1 — Sangat Rendah Risiko (0.24%)</option>
                      <option value="2">Kelas 2 — Rendah Risiko (0.54%)</option>
                      <option value="3">Kelas 3 — Sedang Risiko (0.89%)</option>
                      <option value="4">Kelas 4 — Tinggi Risiko (1.27%)</option>
                      <option value="5">Kelas 5 — Sangat Tinggi Risiko (1.74%)</option>
                    </select>
                  </div>
                </div>
              </div>
            </Section>
          </div>
        )}

        {tab === 'kompensasi' && (
          <div className="animate-fade-in-up space-y-4">
            <Section title="Skema Penggajian" icon="⚙️">
              <div className="col-span-12">
                <label className={labelClass}>Skema Pembayaran Gaji *</label>
                <select
                  className={`${inputClass} font-semibold`}
                  value={form.anchor_1 || 'BULANAN_FULL'}
                  onChange={(e) => {
                    const val = e.target.value;
                    setForm(p => ({
                      ...p,
                      anchor_1: val,
                      ...(val === 'MINGGUAN_MURNI' ? { gaji_pokok: '0', tunj_jabatan_standar: '0' } : {})
                    }));
                  }}
                >
                  <option value="BULANAN_FULL">Bulanan Penuh (Gaji Pokok & Tunjangan di Akhir Bulan)</option>
                  <option value="BULANAN_TUNJANGAN_MINGGUAN">Campuran (Gaji Pokok Bulanan, Tunjangan Harian Mingguan)</option>
                  <option value="MINGGUAN_MURNI">Murni Mingguan (Tanpa Gaji Bulanan)</option>
                </select>
                <p className="text-xs text-[var(--color-muted)] mt-1.5">
                  {(form.anchor_1 || 'BULANAN_FULL') === 'BULANAN_FULL' && '📌 Seluruh gaji pokok dan tunjangan kehadiran dibayarkan bersamaan saat tutup buku bulanan.'}
                  {form.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' && '📌 Gaji Pokok & Tunjangan Jabatan dibayar bulanan. Uang Makan & Transport ditarik per minggu di Gaji Mingguan (otomatis dinolkan di slip bulanan).'}
                  {form.anchor_1 === 'MINGGUAN_MURNI' && '📌 Karyawan dibayar mingguan berbasis kehadiran. Otomatis disaring keluar dari draf Gaji Bulanan.'}
                </p>
              </div>
            </Section>

            <Section title="Komponen Gaji & Tunjangan Standar" icon="💰">
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>Gaji Pokok (Bulanan) *</label>
                <CurrencyInput
                  min="0"
                  step="any"
                  disabled={form.anchor_1 === 'MINGGUAN_MURNI'}
                  className={`${form.anchor_1 === 'MINGGUAN_MURNI' ? inputDisabledClass : inputClass} font-mono-num font-extrabold text-[var(--color-primary)] text-2xl h-14 bg-[var(--color-primary)]/5`}
                  value={form.gaji_pokok}
                  onChange={handleChange('gaji_pokok')}
                />
              </div>
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>Tunjangan Jabatan</label>
                <CurrencyInput
                  min="0"
                  step="any"
                  disabled={form.anchor_1 === 'MINGGUAN_MURNI'}
                  className={`${form.anchor_1 === 'MINGGUAN_MURNI' ? inputDisabledClass : inputClass} font-mono-num h-14 text-lg`}
                  value={form.tunj_jabatan_standar}
                  onChange={handleChange('tunj_jabatan_standar')}
                />
              </div>
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>
                  Tunjangan Transport {form.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' ? '(Harian - Dicairkan Mingguan)' : '(Harian)'}
                </label>
                <CurrencyInput min="0" step="any" className={`${inputClass} font-mono-num h-12`}
                  value={form.tunj_transport_standar} onChange={handleChange('tunj_transport_standar')} />
              </div>
              <div className="col-span-12 sm:col-span-6">
                <label className={labelClass}>
                  Tunjangan Makan {form.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' ? '(Harian - Dicairkan Mingguan)' : '(Harian)'}
                </label>
                <CurrencyInput min="0" step="any" className={`${inputClass} font-mono-num h-12`}
                  value={form.tunj_makan_standar} onChange={handleChange('tunj_makan_standar')} />
              </div>
            </Section>

            <Section title="Akun Bank Pencairan" icon="🏦">
              <div className="col-span-12 sm:col-span-4">
                <label className={labelClass}>Nama Bank / Dompet Digital</label>
                <CreatableCombobox
                  className={inputClass}
                  value={form.bank_nama}
                  options={bankSuggestions}
                  placeholder="BCA / Mandiri / OVO..."
                  onChange={handleChange('bank_nama')}
                  uppercase={true}
                />
              </div>
              <div className="col-span-12 sm:col-span-8">
                <label className={labelClass}>No. Rekening</label>
                <input type="text" className={`${inputClass} font-mono-num`} value={form.bank_rekening} placeholder="Nomor rekening bank..."
                  onChange={handleChange('bank_rekening')} />
              </div>
              <div className="col-span-12">
                <label className={labelClass}>Atas Nama Rekening</label>
                <input type="text" className={inputClass} value={form.bank_atas_nama} placeholder="Nama lengkap sesuai buku tabungan..."
                  onChange={handleChange('bank_atas_nama')} />
              </div>
            </Section>
          </div>
        )}
      </div>
    </div>
  );
}
// ── Main Page ─────────────────────────────────────────────────────────────────
export default function EmployeesPage() {
  const { toast } = useToast();
  const { user } = useAuth();
  const isReserved = user?.role === 'owner' || user?.role === 'admin';
  const effPerms = user?.effective_permissions;
  const hasPerm = useCallback(
    (action) => {
      if (isReserved || effPerms === '*') return true;
      if (!effPerms || typeof effPerms !== 'object') return false;
      const perms = effPerms.payroll;
      return Array.isArray(perms) && perms.includes(action);
    },
    [isReserved, effPerms]
  );
  const canCreate = useMemo(() => hasPerm('create'), [hasPerm]);
  const canEdit   = useMemo(() => hasPerm('edit'), [hasPerm]);
  const canDelete = useMemo(() => hasPerm('delete'), [hasPerm]);

  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [deleting, setDeleting] = useState(null);
  const [reactivating, setReactivating] = useState(null);
  const [search, setSearch] = useState('');
  const [filterStatus, setFilterStatus] = useState('Semua'); // 'Semua' | 'Aktif' | 'Non-Aktif'
  const [filterDivisi, setFilterDivisi] = useState(''); // '' means all
  const [selectedEmployee, setSelected] = useState(null); // the full employee row from list
  const [panelMode, setPanelMode] = useState(null); // null | 'view' | 'edit'
  const [form, setForm] = useState({ ...INITIAL_FORM });
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [ptkpList, setPtkpList] = useState([]);
  const [isPemotongPPh21, setIsPemotongPPh21] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const load = useCallback(() => {
    setLoading(true);
    Promise.allSettled([
      getEmployees(0),
      getTaxPtkpList(),
      getSettings()
    ])
      .then(([empRes, ptkpRes, settRes]) => {
        const errors = [];
        if (empRes.status === 'fulfilled') {
          const val = empRes.value;
          setRows(Array.isArray(val) ? val : (val?.data || []));
        } else {
          errors.push(`Daftar karyawan: ${empRes.reason?.message || 'Gagal memuat'}`);
        }

        if (ptkpRes.status === 'fulfilled') {
          const val = ptkpRes.value;
          setPtkpList(Array.isArray(val) ? val : (val?.data || []));
        } else {
          errors.push(`Master PTKP: ${ptkpRes.reason?.message || 'Gagal memuat'}`);
        }

        if (settRes.status === 'fulfilled') {
          const sVal = settRes.value?.data || settRes.value || {};
          const rawFlag = sVal.status_pemotong_pph21;
          setIsPemotongPPh21(String(rawFlag ?? '1').trim() === '1');
        }

        if (errors.length > 0) {
          const combinedMsg = errors.join('; ');
          setLoadError(combinedMsg);
          toast(combinedMsg, 'error');
        } else {
          setLoadError(null);
        }
      })
      .catch((e) => {
        const msg = e?.message || 'Gagal memuat data karyawan atau master PTKP';
        setLoadError(msg);
        toast(msg, 'error');
      })
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  // [OVERRIDE FROZEN FUNCTION] 2026-09-08: RESTORASI blok orkestrasi CRUD
  // Sumber kebenaran: git f3d1ec5~1 (versi terakhir sehat; blok hilang saat
  // refaktor f3d1ec5). Perbaikan minimal atas blok asli:
  // (a) key token -> gl_token agar selaras client.js.
  const COMMON_BANKS = ['BCA', 'MANDIRI', 'BNI', 'BRI', 'BSI', 'CIMB NIAGA', 'DANAMON', 'PERMATA', 'BTN', 'PANIN', 'OCBC NISP', 'MEGA', 'BTPN / JENIUS', 'BANK JAGO', 'SEABANK'];
  const uniqueDivisi = Array.from(new Set(rows.map(r => r.divisi).filter(Boolean))).sort();
  const uniqueJabatan = Array.from(new Set(rows.map(r => r.jabatan).filter(Boolean))).sort();
  const uniqueBank = Array.from(new Set([...COMMON_BANKS, ...rows.map(r => r.bank_nama).filter(Boolean)])).sort();

  const filtered = rows.filter((r) => {
    const matchSearch = !search ||
      r.nama?.toLowerCase().includes(search.toLowerCase()) ||
      r.kode?.toLowerCase().includes(search.toLowerCase()) ||
      r.jabatan?.toLowerCase().includes(search.toLowerCase());

    const matchStatus = filterStatus === 'Semua' || r.status === filterStatus;
    const matchDivisi = !filterDivisi || r.divisi === filterDivisi;

    return matchSearch && matchStatus && matchDivisi;
  });

  const handleSelectRow = (row) => {
    setSelected(row);
    setPanelMode('view');
  };

  const handleStartEdit = () => {
    if (loading || loadError) {
      toast(loading ? 'Sedang memuat data, harap tunggu.' : `Tidak dapat mengubah data karyawan: ${loadError}. Harap muat ulang terlebih dahulu.`, 'error');
      return;
    }
    if (!selectedEmployee) return;
    setForm({
      kode: selectedEmployee.kode || '',
      nama: selectedEmployee.nama || '',
      jabatan: selectedEmployee.jabatan || '',
      divisi: selectedEmployee.divisi || '',
      no_ktp: selectedEmployee.no_ktp || '',
      npwp: selectedEmployee.npwp || '',
      npwp_ada: selectedEmployee.npwp_ada || 0,
      no_telp: selectedEmployee.no_telp || '',
      kontak_darurat_nama: selectedEmployee.kontak_darurat_nama || '',
      kontak_darurat_telp: selectedEmployee.kontak_darurat_telp || '',
      golongan_darah: selectedEmployee.golongan_darah || '',
      email: selectedEmployee.email || '',
      alamat: selectedEmployee.alamat || '',
      kota: selectedEmployee.kota || '',
      provinsi: selectedEmployee.provinsi || '',
      kode_pos: selectedEmployee.kode_pos || '',
      foto_ktp: selectedEmployee.foto_ktp || '',
      jenis_pegawai: selectedEmployee.jenis_pegawai || 'Tetap',
      status_ptkp: selectedEmployee.status_ptkp || '',
      skema_pemotongan: selectedEmployee.skema_pemotongan || 'GROSS',
      gaji_pokok: selectedEmployee.gaji_pokok != null ? String(selectedEmployee.gaji_pokok) : '',
      tunj_jabatan_standar: selectedEmployee.tunj_jabatan_standar != null ? String(selectedEmployee.tunj_jabatan_standar) : '',
      tunj_transport_standar: selectedEmployee.tunj_transport_standar != null ? String(selectedEmployee.tunj_transport_standar) : '',
      tunj_makan_standar: selectedEmployee.tunj_makan_standar != null ? String(selectedEmployee.tunj_makan_standar) : '',
      tgl_masuk: selectedEmployee.tgl_masuk || '',
      tgl_lahir: selectedEmployee.tgl_lahir || '',
      tgl_keluar: selectedEmployee.tgl_keluar || '',
      alasan_keluar: selectedEmployee.alasan_keluar || '',
      status: selectedEmployee.status || 'Aktif',
      ikut_bpjs_kes: selectedEmployee.ikut_bpjs_kes || 0,
      no_bpjs_kes: selectedEmployee.no_bpjs_kes || '',
      ikut_bpjs_tk: selectedEmployee.ikut_bpjs_tk || 0,
      no_bpjs_tk: selectedEmployee.no_bpjs_tk || '',
      kelas_risiko_jkk: selectedEmployee.kelas_risiko_jkk || '4',
      bank_nama: selectedEmployee.bank_nama || '',
      bank_rekening: selectedEmployee.bank_rekening || '',
      bank_atas_nama: selectedEmployee.bank_atas_nama || '',
      coa_beban_gaji_kode: selectedEmployee.coa_beban_gaji_kode || '',
      coa_hutang_gaji_kode: selectedEmployee.coa_hutang_gaji_kode || '',
      coa_kasbon_kode: selectedEmployee.coa_kasbon_kode || '',
      anchor_1: selectedEmployee.anchor_1 || 'BULANAN_FULL',
      anchor_2: selectedEmployee.anchor_2 || '',
    });
    setPanelMode('edit');
  };

  const handleStartAdd = () => {
    if (loading || loadError) {
      toast(loading ? 'Sedang memuat data, harap tunggu.' : `Tidak dapat menambah karyawan baru: ${loadError}. Harap muat ulang terlebih dahulu.`, 'error');
      return;
    }
    setSelected(null);
    setForm({ ...INITIAL_FORM });
    setPanelMode('edit');
  };

  const handleCancelEdit = () => {
    if (selectedEmployee) {
      setPanelMode('view');
    } else {
      setPanelMode(null);
    }
  };

  const handleSave = async () => {
    if (loading || loadError) {
      toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}. Harap muat ulang data terlebih dahulu.`, 'error');
      return;
    }
    if (!form.nama) { toast('Nama wajib diisi', 'error'); return; }

    if (form.no_ktp && form.no_ktp.length !== 16) {
      toast('No KTP wajib 16 digit angka (Aturan Dukcapil)', 'error');
      return;
    }

    if (isPemotongPPh21 && !form.status_ptkp) {
      toast('Status PTKP wajib dipilih (Aturan PPh 21)', 'error'); return;
    }

    const gp = Math.round(Number(form.gaji_pokok)) || 0;
    const tj = Math.round(Number(form.tunj_jabatan_standar)) || 0;
    const tt = Math.round(Number(form.tunj_transport_standar)) || 0;
    const tm = Math.round(Number(form.tunj_makan_standar)) || 0;

    if (gp < 0 || tj < 0 || tt < 0 || tm < 0) {
      toast('Nilai gaji atau tunjangan tidak boleh negatif', 'error'); return;
    }

    setSaving(true);
    try {
      const payload = {
        ...form,
        // kode: jika edit, kode dikunci (tidak boleh berubah — FK target di 9+ tabel)
        // jika add baru, kode bisa kosong (auto-generate di backend)
        npwp_ada: parseInt(form.npwp_ada, 10) || 0,
        ikut_bpjs_kes: parseInt(form.ikut_bpjs_kes, 10) || 0,
        ikut_bpjs_tk: parseInt(form.ikut_bpjs_tk, 10) || 0,
        gaji_pokok: gp,
        tunj_jabatan_standar: tj,
        tunj_transport_standar: tt,
        tunj_makan_standar: tm,
        skema_pemotongan: form.skema_pemotongan || 'GROSS',
        status_ptkp: form.status_ptkp || null,
        coa_beban_gaji_kode: form.coa_beban_gaji_kode || null,
        coa_hutang_gaji_kode: form.coa_hutang_gaji_kode || null,
        coa_kasbon_kode: form.coa_kasbon_kode || null,
        anchor_1: form.anchor_1 || 'BULANAN_FULL',
        anchor_2: form.anchor_2,
        kelas_risiko_jkk: form.kelas_risiko_jkk || '4'
      };

      if (payload.status === 'Aktif') {
        payload.tgl_keluar = '';
        payload.alasan_keluar = '';
      }
      if (payload.npwp_ada === 0) payload.npwp = '';
      if (payload.ikut_bpjs_kes === 0) payload.no_bpjs_kes = '';
      if (payload.ikut_bpjs_tk === 0) payload.no_bpjs_tk = '';

      if (selectedEmployee && selectedEmployee.kode) {
        await updateEmployee(selectedEmployee.kode, payload);
        toast('Karyawan berhasil diperbarui', 'success');
        
        // Optimistic update for the view panel
        setSelected(prev => ({ ...prev, ...payload }));
        setPanelMode('view');
        
        // Refresh the list in the background
        load();
      } else {
        await createEmployee(payload);
        toast('Karyawan berhasil ditambahkan', 'success');
        
        // Close the panel and refresh the list
        setPanelMode(null);
        setSelected(null);
        load();
      }
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (emp) => {
    if (loading || loadError) {
      toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
      return;
    }
    if (!emp) return;
    setShowDeleteConfirm(true);
  };

  const confirmDeleteAction = async () => {
    if (loading || loadError) {
      toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
      return;
    }
    if (!selectedEmployee) return;
    setDeleting(selectedEmployee.kode);
    try {
      await deleteEmployee(selectedEmployee.kode);
      toast('Karyawan berhasil dinonaktifkan/dihapus', 'success');
      setSelected(null);
      setPanelMode(null);
      setShowDeleteConfirm(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus', 'error');
    } finally {
      setDeleting(null);
    }
  };

  const handleReactivate = async (emp) => {
    if (loading || loadError) {
      toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
      return;
    }
    if (!emp) return;
    setReactivating(emp.kode);
    try {
      await reactivateEmployee(emp.kode);
      toast(`Karyawan ${emp.nama} berhasil diaktifkan kembali.`, 'success');
      setSelected(prev => (prev && prev.kode === emp.kode ? { ...prev, status: 'Aktif', is_active: 1 } : prev));
      load();
    } catch (e) {
      toast(e?.message || 'Gagal mengaktifkan kembali karyawan', 'error');
    } finally {
      setReactivating(null);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await fetch('/api/payroll/upload-foto', {
        method: 'POST',
        body: formData,
        headers: { 'Authorization': `Bearer ${localStorage.getItem('gl_token')}` }
      });
      if (!res.ok) throw new Error('Upload gagal');
      const data = await res.json();
      setForm(p => ({ ...p, foto_ktp: data.url }));
      toast('Foto KTP berhasil diupload', 'success');
    } catch (err) {
      toast(err.message || 'Gagal mengupload foto', 'error');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="flex h-full min-h-0 bg-[var(--color-bg-alt)]">
      {/* ── Left: List ──────────────────────────────────────────────────────── */}
      <div className={`w-full md:w-[400px] flex-shrink-0 flex flex-col bg-[var(--color-bg)] border-r border-[var(--color-border)] ${panelMode ? 'hidden md:flex' : 'flex'}`}>
        <div className="p-4 border-b border-[var(--color-border)] flex-shrink-0 bg-[var(--color-bg)] z-10">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-xl font-bold m-0 leading-none">Karyawan</h2>
              <p className="text-sm text-[var(--color-muted)] m-0 mt-1">Staff Kantor — PAY-01</p>
            </div>
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" onClick={async () => {
                try {
                  await exportMasterDataPdf('employee');
                } catch (err) {
                  toast(err?.message || 'Gagal mengekspor PDF', 'error');
                }
              }}>📄 Ekspor</Button>
              {canCreate && (
                <Button size="sm" onClick={handleStartAdd} disabled={loading || !!loadError}>+ Karyawan</Button>
              )}
            </div>
          </div>
          <div className="space-y-3">
            <div className="relative">
              <input
                type="text"
                placeholder="Cari nama, NIK, jabatan…"
                className="w-full px-3 py-1.5 pl-8 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:border-[var(--color-primary)] transition-colors"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <svg className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-[var(--color-muted)]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
            <div className="flex gap-2">
              <select
                className="flex-1 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md px-3 py-1.5 text-sm"
                value={filterStatus}
                onChange={e => setFilterStatus(e.target.value)}
              >
                <option value="Semua">Semua Status</option>
                <option value="Aktif">Aktif</option>
                <option value="Non-Aktif">Non-Aktif</option>
              </select>
              <select
                className="flex-1 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md px-3 py-1.5 text-sm"
                value={filterDivisi}
                onChange={e => setFilterDivisi(e.target.value)}
              >
                <option value="">Semua Divisi</option>
                {uniqueDivisi.map(div => (
                  <option key={div} value={div}>{div}</option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div className="flex-1 min-h-0 overflow-y-auto">
          {loadError && (
            <div className="p-3 bg-red-50 dark:bg-red-900/20 border-b border-red-300 dark:border-red-800 text-xs flex items-center justify-between gap-2">
              <span className="text-red-700 dark:text-red-300 font-medium">⚠️ {loadError}</span>
              <Button size="sm" variant="secondary" onClick={load} disabled={loading} loading={loading}>🔄 Muat Ulang</Button>
            </div>
          )}
          {loading && rows.length === 0 ? (
            <div className="p-8 text-center text-[var(--color-muted)] flex flex-col items-center gap-2">
              <div className="w-6 h-6 border-2 border-[var(--color-primary)] border-t-transparent rounded-full animate-spin" />
              <span>Memuat...</span>
            </div>
          ) : rows.length === 0 && loadError ? (
            <div className="p-8 text-center text-[var(--color-muted)]">
              <p>Gagal memuat daftar karyawan.</p>
            </div>
          ) : filtered.length === 0 ? (
            <div className="p-8 text-center text-[var(--color-muted)]">
              <p>Tidak ada karyawan ditemukan.</p>
            </div>
          ) : (
            <div className="divide-y divide-[var(--color-border)]">
              {filtered.map((row) => (
                <div
                  key={row.kode}
                  onClick={() => handleSelectRow(row)}
                  className={`p-4 cursor-pointer hover:bg-[var(--color-bg-alt)] transition-colors ${selectedEmployee?.kode === row.kode && !panelMode?.includes('edit') ? 'bg-[var(--color-bg-alt)] border-l-4 border-l-[var(--color-primary)]' : 'border-l-4 border-l-transparent'}`}
                >
                  <div className="flex justify-between items-start mb-1">
                    <span className="font-bold text-[var(--color-foreground)]">{row.nama}</span>
                    <span className="text-xs font-mono px-2 py-0.5 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded text-[var(--color-muted)]">{row.kode}</span>
                  </div>
                  <div className="flex flex-wrap gap-2 text-xs">
                    {row.jabatan && (
                      <span className="px-2 py-0.5 bg-[var(--color-primary)]/10 text-[var(--color-primary)] rounded">
                        {row.jabatan}
                      </span>
                    )}
                    {row.divisi && (
                      <span className="px-2 py-0.5 bg-[var(--color-bg-alt)] border border-[var(--color-border)] text-[var(--color-muted)] rounded">
                        {row.divisi}
                      </span>
                    )}
                    {row.anchor_1 === 'MINGGUAN_MURNI' && (
                      <span className="px-2 py-0.5 bg-[var(--color-warning)]/15 text-[var(--color-warning)] rounded font-semibold">
                        Mingguan
                      </span>
                    )}
                    {row.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' && (
                      <span className="px-2 py-0.5 bg-[var(--color-info)]/15 text-[var(--color-info)] rounded font-semibold">
                        Campuran
                      </span>
                    )}
                    <span className={`px-2 py-0.5 rounded ${row.status === 'Aktif' || row.is_active !== 0 ? 'bg-[color-mix(in_srgb,var(--color-success)_10%,transparent)] text-[var(--color-success)]' : 'bg-[var(--color-muted)]/10 text-[var(--color-muted)]'}`}>
                      {row.status || (row.is_active !== 0 ? 'Aktif' : 'Non-Aktif')}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* ── Right: Detail / Form ──────────────────────────────────────────────── */}
      <div className={`flex-1 min-h-0 flex flex-col bg-[var(--color-bg)] ${!panelMode ? 'hidden md:flex items-center justify-center' : 'flex'}`}>
        {!panelMode ? (
          <div className="text-center text-[var(--color-muted)] max-w-sm p-6">
            <div className="text-4xl mb-4">👔</div>
            <h3 className="text-lg font-bold mb-2">Master Karyawan</h3>
            <p className="text-sm">Pilih karyawan dari daftar untuk melihat detail atau klik + Karyawan untuk menambah baru.</p>
          </div>
        ) : panelMode === 'view' ? (
          <div className="flex-1 flex flex-col min-h-0">
            <div className="flex items-center gap-3 p-4 border-b border-[var(--color-border)] sticky top-0 bg-[var(--color-bg)] z-10 md:hidden">
              <Button variant="ghost" size="icon" onClick={() => setPanelMode(null)}>
                <span className="text-xl">←</span>
              </Button>
              <h2 className="text-lg font-bold flex-1 m-0">Detail Karyawan</h2>
            </div>
            
            <div className="flex-1 overflow-y-auto p-4 md:p-6 min-h-0 custom-scrollbar">
              {selectedEmployee ? (
                <ViewPanel
                  emp={selectedEmployee}
                  onEdit={handleStartEdit}
                  onDelete={handleDelete}
                  onReactivate={handleReactivate}
                  deleting={deleting}
                  reactivating={reactivating}
                  ptkpList={ptkpList}
                  disabled={loading || !!loadError}
                  canEdit={canEdit}
                  canDelete={canDelete}
                />
              ) : null}
            </div>
          </div>
        ) : (
          <div className="flex-1 flex flex-col min-h-0">
            <div className="flex items-center gap-3 p-4 border-b border-[var(--color-border)] sticky top-0 bg-[var(--color-bg)] z-10 md:hidden">
              <Button variant="ghost" size="icon" onClick={handleCancelEdit}>
                <span className="text-xl">←</span>
              </Button>
              <h2 className="text-lg font-bold flex-1 m-0">{selectedEmployee ? 'Edit Karyawan' : 'Tambah Karyawan'}</h2>
            </div>
            <div className="flex-1 overflow-y-auto p-4 md:p-6 min-h-0 custom-scrollbar">
              <EditPanel
                form={form}
                setForm={setForm}
                onSave={handleSave}
                onCancel={handleCancelEdit}
                saving={saving}
                uploading={uploading}
                onFileUpload={handleFileUpload}
                isEditMode={!!selectedEmployee}
                jabatanSuggestions={uniqueJabatan}
                divisiSuggestions={uniqueDivisi}
                bankSuggestions={uniqueBank}
                disabled={loading || !!loadError}
                ptkpList={ptkpList}
                isPemotongPPh21={isPemotongPPh21}
              />
            </div>
          </div>
        )}
      </div>

      {/* Modal Konfirmasi Hapus / Nonaktifkan Karyawan (E-6) */}
      {showDeleteConfirm && selectedEmployee && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center fade-in">
          <Card padding="md" className="max-w-md w-full bg-[var(--color-bg)] border border-[var(--color-border)] shadow-xl">
            <div className="flex items-center gap-3 mb-3">
              <span className="text-2xl">⚠️</span>
              <h4 className="text-lg font-bold text-[var(--color-red)]">Nonaktifkan Karyawan?</h4>
            </div>
            <p className="text-sm text-[var(--color-foreground)] mb-2">
              Anda yakin ingin menonaktifkan karyawan <strong className="font-bold">{selectedEmployee.nama}</strong> ({selectedEmployee.kode})?
            </p>
            <p className="text-xs text-[var(--color-muted)] mb-5">
              Data historis penggajian tidak akan hilang, namun karyawan tidak akan muncul lagi di pemanggilan aktif.
            </p>
            <div className="flex justify-end gap-2">
              <Button size="sm" variant="outline" onClick={() => setShowDeleteConfirm(false)}>
                Batal
              </Button>
              <Button size="sm" variant="danger" onClick={confirmDeleteAction} loading={Boolean(deleting)}>
                Ya, Nonaktifkan
              </Button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
