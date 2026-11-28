import { formatRp } from '../utils/format';
import { CurrencyInput, MaskedInput, CreatableCombobox } from '../components/ui';
// =======================================================================
// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
// This file is physically locked. Editing will cause Permission Denied.
// =======================================================================
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
// [OVERRIDE FROZEN SECTION — T-17 K-21: Aktifkan kembali deleteWorker & reactivateWorker]
import { getWorkers, getWorker, createWorker, updateWorker, deleteWorker, reactivateWorker } from '../api/payroll';
import { exportMasterDataPdf } from '../api/reports';
import { getTaxPtkpList } from '../api/tax';
import { getSettings } from '../api/settings';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

const formatKtp = (val) => {
  if (!val) return '—';
  const digits = String(val).replace(/\D/g, '');
  const match = digits.match(/.{1,4}/g);
  return match ? match.join('-') : val;
};

// PERON Visual Identity
const inputClass = 'w-full px-3 py-2 bg-transparent border border-[var(--color-border)] hover:border-[var(--color-primary)] focus:border-[var(--color-primary)] focus:bg-[var(--color-bg)] transition-colors rounded-md text-sm focus:outline-none font-medium text-[var(--color-foreground)]';
const inputDisabledClass = 'w-full px-3 py-2 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-md text-sm font-medium text-[var(--color-muted)] cursor-not-allowed opacity-70';
const labelClass = 'block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider';
const sectionTitle = 'text-sm font-bold text-[var(--color-primary)] mb-3';

const INITIAL_FORM = {
  kode: null, nama: '', keahlian: '', no_ktp: '', npwp: '', npwp_ada: 0, no_telp: '',
  alamat: '', kota: '', provinsi: '', kode_pos: '', tgl_lahir: '', tgl_masuk: '', tgl_keluar: '', alasan_keluar: '',
  status: 'Aktif', jenis_pegawai: 'Harian', status_ptkp: '', skema_pemotongan: 'GROSS',
  ikut_bpjs_kes: 0, no_bpjs_kes: '', ikut_bpjs_tk: 0, no_bpjs_tk: '', kelas_risiko_jkk: '4',
  bank_nama: '', bank_rekening: '', bank_atas_nama: '',
  upah_harian: '', uang_makan_harian: '', upah_lembur_jam: '',
  nama_kontak_darurat: '', telp_kontak_darurat: '', foto_ktp: '',
  coa_beban_gaji_kode: '', coa_hutang_gaji_kode: '', coa_kasbon_kode: '', anchor_1: '', anchor_2: ''
};

function StatusBadge({ status, isActive = 1 }) {
  if (status === 'Aktif' && isActive !== 0) {
    return <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-[var(--color-green-light)] text-[var(--color-success)] dark:bg-emerald-900/30 dark:text-emerald-400 border border-[color-mix(in_srgb,var(--color-success)_30%,transparent)] dark:border-emerald-800">Aktif</span>;
  }
  return <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-[var(--color-red-light)] text-[var(--color-error)] dark:bg-rose-900/30 dark:text-rose-400 border border-[color-mix(in_srgb,var(--color-error)_30%,transparent)] dark:border-rose-800">Non-Aktif</span>;
}

function TabBtn({ id, active, label, onClick }) {
  return (
    <button
      type="button"
      onClick={() => onClick(id)}
      className={`px-3 py-2 text-sm font-bold border-b-2 transition-colors whitespace-nowrap ${
        active 
          ? 'border-[var(--color-primary)] text-[var(--color-primary)]' 
          : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-foreground)] hover:border-[var(--color-border)]'
      }`}
    >
      {label}
    </button>
  );
}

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
function ViewPanel({ worker, onEdit, onDelete, onReactivate, deleting, reactivating, ptkpList = [], disabled = false, canEdit = true, canDelete = true }) {
  const [tab, setTab] = useState('identitas');
  const fmt = (val) => val || '—';

  const ptkpObj = ptkpList.find(o => o.kode === worker.status_ptkp);
  const ptkpLabel = worker.status_ptkp 
    ? `${worker.status_ptkp} — ${ptkpObj?.label || ''}`
    : fmt(worker.status_ptkp);

  return (
    <div className="flex flex-col h-full fade-in">
      {/* Header Profile Card (Modern & Prominent) */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between p-6 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-xl shadow-xs gap-4 mb-4">
        <div className="flex items-center gap-5 min-w-0">
          <div className="w-16 h-16 rounded-full bg-[var(--color-bg)] border-2 border-[var(--color-border)] flex items-center justify-center overflow-hidden shrink-0 shadow-sm">
            {worker.foto_ktp ? (
              <img src={worker.foto_ktp} alt={worker.nama} className="w-full h-full object-cover" />
            ) : (
              <div className="w-full h-full bg-gradient-to-tr from-[var(--color-primary)] to-[var(--color-info)] flex items-center justify-center text-white text-2xl font-bold">
                {worker.nama ? worker.nama.charAt(0).toUpperCase() : '👷'}
              </div>
            )}
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 mb-1 flex-wrap">
              <h2 className="text-2xl font-extrabold text-[var(--color-foreground)] leading-tight truncate m-0">
                {worker.nama}
              </h2>
              <span className="text-xs font-mono font-bold px-2 py-0.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded text-[var(--color-muted)] shadow-xs">
                {worker.kode}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs mt-2">
              {worker.keahlian && (
                <span className="px-2.5 py-1 bg-[var(--color-primary)]/10 text-[var(--color-primary)] rounded-md font-semibold flex items-center gap-1">
                  🛠️ {worker.keahlian}
                </span>
              )}
              <StatusBadge status={worker.status} isActive={worker.is_active} />
              <span className="px-2.5 py-1 bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-muted)] rounded-md font-medium">
                📋 {worker.jenis_pegawai || 'Harian'}
              </span>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2 self-end sm:self-center shrink-0">
          {canEdit && (
            <Button variant="secondary" size="sm" onClick={onEdit} disabled={disabled}>✏️ Edit</Button>
          )}
          {(worker.status === 'Aktif' && worker.is_active !== 0) ? (
            canDelete && (
              <Button variant="outline" size="sm" onClick={onDelete} disabled={disabled} loading={deleting === worker.kode} className="text-[var(--color-red)] border-[var(--color-red)]/30 hover:bg-[var(--color-red-light)] dark:hover:bg-rose-900/20">
                Nonaktifkan
              </Button>
            )
          ) : (
            canEdit && (
              <Button variant="primary" size="sm" onClick={() => onReactivate && onReactivate(worker)} disabled={disabled} loading={reactivating === worker.kode}>
                Aktifkan Kembali
              </Button>
            )
          )}
        </div>
      </div>

      {/* Modern Tabs */}
      <div className="flex border-b border-[var(--color-border)] mb-5 overflow-x-auto custom-scrollbar gap-1">
        {[
          { id: 'identitas', label: 'Identitas', icon: '🪪' },
          { id: 'kontak', label: 'Alamat & Kontak', icon: '📍' },
          { id: 'pajak', label: 'Profil Pajak', icon: '⚖️' },
          { id: 'kompensasi', label: 'Upah & Bank', icon: '💰' },
        ].map(t => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`px-4 py-2.5 text-sm font-bold border-b-2 transition-all flex items-center gap-2 whitespace-nowrap cursor-pointer ${
              tab === t.id
                ? 'border-[var(--color-primary)] text-[var(--color-primary)] bg-[var(--color-primary)]/5'
                : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-foreground)] hover:border-[var(--color-border)]'
            }`}
          >
            <span>{t.icon}</span>
            <span>{t.label}</span>
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="overflow-y-auto flex-1 pr-1 custom-scrollbar space-y-4 pb-4">
        {tab === 'identitas' && (
          <div className="space-y-4">
            <Card title="🪪 Data Identitas Pribadi" padding="md">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-4">
                <ViewField label="Nama Lengkap (KTP)" value={worker.nama} />
                <ViewField label="NIK Sistem" value={worker.kode} mono />
                <ViewField label="No. KTP (16 Digit)" value={formatKtp(worker.no_ktp)} mono />
                <ViewField label="Keahlian Utama" value={fmt(worker.keahlian)} />
                <ViewField label="Tanggal Lahir" value={fmt(worker.tgl_lahir)} />
                <ViewField label="Tanggal Masuk" value={fmt(worker.tgl_masuk)} />
              </div>
            </Card>

            {worker.foto_ktp && (
              <Card title="📷 Foto Identitas (KTP)" padding="md">
                <div className="max-w-md overflow-hidden rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-alt)]">
                  <img src={worker.foto_ktp} alt="KTP" className="w-full h-auto max-h-56 object-contain" />
                </div>
              </Card>
            )}

            {(worker.status === 'Non-Aktif' || worker.is_active === 0) && (
              <Card title="⚠️ Informasi Penonaktifan" padding="md" className="border-rose-300 dark:border-rose-900 bg-[var(--color-red-light)] dark:bg-rose-950/20">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <ViewField label="Tanggal Keluar" value={fmt(worker.tgl_keluar)} />
                  <ViewField label="Alasan Keluar" value={fmt(worker.alasan_keluar)} />
                </div>
              </Card>
            )}
          </div>
        )}

        {tab === 'kontak' && (
          <div className="space-y-4">
            <Card title="📱 Kontak & Alamat Domisili" padding="md">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-4">
                <ViewField label="No. HP / Telp Pribadi" value={fmt(worker.no_telp)} mono />
                <ViewField label="Kode Pos" value={fmt(worker.kode_pos)} mono />
                <div className="md:col-span-2">
                  <ViewField label="Alamat Domisili" value={fmt(worker.alamat)} />
                </div>
                <ViewField label="Kota" value={fmt(worker.kota)} />
                <ViewField label="Provinsi" value={fmt(worker.provinsi)} />
              </div>
            </Card>

            <Card title="🚨 Kontak Darurat" padding="md">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-4">
                <ViewField label="Nama Kontak Darurat" value={fmt(worker.nama_kontak_darurat)} />
                <ViewField label="No. Telp Darurat" value={fmt(worker.telp_kontak_darurat)} mono />
              </div>
            </Card>
          </div>
        )}

        {tab === 'pajak' && (
          <div className="space-y-4">
            <Card title="🏛️ Pajak Penghasilan (PPh 21)" padding="md">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-4">
                <ViewField label="Status NPWP" value={worker.npwp_ada === 1 ? '✅ Memiliki NPWP' : '❌ Tidak Ada NPWP'} />
                <ViewField label="Nomor NPWP" value={fmt(worker.npwp)} mono />
                <ViewField label="Skema Pemotongan" value={worker.skema_pemotongan || 'GROSS'} />
                <ViewField label="Status PTKP" value={ptkpLabel} />
              </div>
            </Card>

            <Card title="🛡️ Jaminan Sosial & BPJS" padding="md">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-4">
                <ViewField label="BPJS Kesehatan" value={worker.ikut_bpjs_kes === 1 ? '✅ Ikut (Aktif)' : '❌ Tidak Ikut'} />
                <ViewField label="No. BPJS Kesehatan" value={fmt(worker.no_bpjs_kes)} mono />
                <ViewField label="BPJS Ketenagakerjaan" value={worker.ikut_bpjs_tk === 1 ? '✅ Ikut (Aktif)' : '❌ Tidak Ikut'} />
                <ViewField label="No. BPJS TK" value={fmt(worker.no_bpjs_tk)} mono />
                <div className="md:col-span-2">
                  <ViewField label="Kelas Risiko JKK (BPJS TK)" value={`Kelas ${worker.kelas_risiko_jkk || '4'}`} />
                </div>
              </div>
            </Card>
          </div>
        )}

        {tab === 'kompensasi' && (
          <div className="space-y-4">
            <Card title="💰 Tarif Upah Lapangan" padding="md">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="p-4 rounded-lg bg-[var(--color-bg-alt)] border border-[var(--color-border)]">
                  <p className={labelClass}>Upah Harian</p>
                  <p className="text-xl font-extrabold font-mono-num text-[var(--color-primary)] mt-1">
                    {formatRp(worker.upah_harian)}
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-[var(--color-bg-alt)] border border-[var(--color-border)]">
                  <p className={labelClass}>Uang Makan / Hari</p>
                  <p className="text-lg font-bold font-mono-num text-[var(--color-foreground)] mt-1">
                    {formatRp(worker.uang_makan_harian)}
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-[var(--color-bg-alt)] border border-[var(--color-border)]">
                  <p className={labelClass}>Upah Lembur / Jam</p>
                  <p className="text-lg font-bold font-mono-num text-[var(--color-foreground)] mt-1">
                    {formatRp(worker.upah_lembur_jam)}
                  </p>
                </div>
              </div>
            </Card>

            <Card title="🏦 Rekening Pencairan" padding="md">
              <div className="bg-[var(--color-bg-alt)] rounded-xl p-5 border border-[var(--color-border)] flex items-center gap-5 shadow-xs">
                <div className="w-14 h-14 bg-[color-mix(in_srgb,var(--color-primary)_12%,transparent)] text-[var(--color-primary)] rounded-xl flex items-center justify-center text-2xl font-bold shadow-xs">
                  {worker.bank_nama ? worker.bank_nama.substring(0, 3).toUpperCase() : '🏦'}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Bank Pembayaran</div>
                  <div className="font-extrabold text-xl text-[var(--color-foreground)] mt-0.5">{worker.bank_nama || 'Belum diatur'}</div>
                  <div className="font-mono-num text-lg font-semibold tracking-wider text-[var(--color-primary)] mt-1">{worker.bank_rekening || '—'}</div>
                  <div className="text-xs font-semibold text-[var(--color-muted)] mt-1 uppercase">A/N: {worker.bank_atas_nama || '—'}</div>
                </div>
              </div>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}



// ── Edit Panel ────────────────────────────────────────────────────────────────
function EditPanel({ form, setForm, onSave, onCancel, saving, uploading, onFileUpload, isEditMode, keahlianSuggestions = [], bankSuggestions = [], disabled = false, ptkpList = [], isPemotongPPh21 = true }) {
  const [tab, setTab] = useState('identitas');
  const handleChange = (field) => (e) => {
    let val = e.target.value;
    if (['kode', 'nama', 'keahlian', 'alamat', 'kota', 'provinsi', 'bank_nama', 'bank_atas_nama', 'nama_kontak_darurat', 'npwp', 'no_ktp'].includes(field)) {
      val = val.toUpperCase();
    }
    setForm(p => ({ ...p, [field]: val }));
  };

  return (
    <div className="flex flex-col h-full fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-4 pb-4 border-b border-[var(--color-border)]">
        <div>
          <p className="text-xs font-bold text-[var(--color-primary)] uppercase tracking-wider">Mode Edit</p>
          <h3 className="text-lg font-extrabold text-[var(--color-foreground)]">
            {form.kode ? form.kode : 'Tukang Baru'}
          </h3>
        </div>
        <div className="flex gap-2">
          <Button variant="ghost" size="sm" onClick={onCancel}>Batal</Button>
          <Button size="sm" onClick={onSave} loading={saving} disabled={saving || disabled} className="min-w-[120px]">
            {form.kode ? 'Simpan Perubahan' : 'Tambahkan'}
          </Button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-[var(--color-border)] mb-4 overflow-x-auto custom-scrollbar">
        {[
          { id: 'identitas', label: 'Identitas' },
          { id: 'kontak', label: 'Alamat & Kontak' },
          { id: 'pajak', label: 'Profil Pajak' },
          { id: 'kompensasi', label: 'Upah & Bank' },
        ].map(t => <TabBtn key={t.id} id={t.id} active={tab === t.id} label={t.label} onClick={setTab} />)}
      </div>

      {/* Form Content */}
      <div className="overflow-y-auto flex-1 pr-1 custom-scrollbar space-y-4 pb-4">
        {tab === 'identitas' && (
          <div className="space-y-4">
            <div className="grid grid-cols-3 gap-4">
              <div className="col-span-2">
                <label className={labelClass}>Nama Lengkap (KTP) *</label>
                <input type="text" className={inputClass} value={form.nama} placeholder="Nama sesuai KTP" onChange={handleChange('nama')} />
              </div>
              <div>
                <label className={labelClass}>NIK / Kode {isEditMode ? '🔒 Terkunci' : (form.kode ? '(Manual)' : '')}</label>
                {isEditMode
                  ? <input className={inputDisabledClass} value={form.kode} disabled readOnly />
                  : <input type="text" className={inputClass} value={form.kode || ''} placeholder="Otomatis jika kosong" onChange={handleChange('kode')} />
                }
                {isEditMode && <p className="text-xs text-[var(--color-muted)] mt-1">Kode dikunci karena terikat dengan kasbon & pembayaran.</p>}
              </div>
              <div>
                <label className={labelClass}>No. KTP (16 Digit)</label>
                <MaskedInput maxLength="16" className={`${inputClass} font-mono-num`} value={form.no_ktp} placeholder="Contoh: 3201-0112-0590-0001" onChange={handleChange('no_ktp')} />
              </div>
              <div>
                <label className={labelClass}>Keahlian</label>
                <CreatableCombobox
                  className={inputClass}
                  value={form.keahlian}
                  options={keahlianSuggestions}
                  placeholder="Pilih atau ketik keahlian..."
                  onChange={handleChange('keahlian')}
                  uppercase={true}
                />
              </div>

              <div>
                <label className={labelClass}>Status Aktif</label>
                <select className={inputClass} value={form.status} onChange={(e) => {
                  const val = e.target.value;
                  setForm(p => ({
                    ...p,
                    status: val,
                    ...(val === 'Aktif' ? { tgl_keluar: '', alasan_keluar: '' } : {})
                  }));
                }}>
                  <option value="Aktif">Aktif</option>
                  <option value="Non-Aktif">Non-Aktif</option>
                </select>
              </div>
              <div>
                <label className={labelClass}>Tgl Lahir</label>
                <input type="date" className={inputClass} value={form.tgl_lahir} onChange={handleChange('tgl_lahir')} />
              </div>
              <div>
                <label className={labelClass}>Tgl Masuk</label>
                <input type="date" className={inputClass} value={form.tgl_masuk} onChange={handleChange('tgl_masuk')} />
              </div>
            </div>

            {form.status === 'Non-Aktif' && (
              <div className="grid grid-cols-2 gap-4 p-3 bg-[var(--color-red-light)] border border-[color-mix(in_srgb,var(--color-error)_30%,transparent)] dark:bg-rose-900/10 dark:border-rose-800/30 rounded-lg">
                <div>
                  <label className={labelClass}>Tgl Keluar</label>
                  <input type="date" className={inputClass} value={form.tgl_keluar} onChange={handleChange('tgl_keluar')} />
                </div>
                <div>
                  <label className={labelClass}>Alasan Keluar</label>
                  <input type="text" className={inputClass} value={form.alasan_keluar} onChange={handleChange('alasan_keluar')} />
                </div>
              </div>
            )}
            
            <div className="pt-4 border-t border-[var(--color-border)]">
               <label className={labelClass}>Upload Foto KTP</label>
               <div className="flex items-center gap-3">
                 <input type="file" accept="image/*" onChange={onFileUpload} disabled={uploading} className="text-sm file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-[var(--color-bg-alt)] file:text-[var(--color-primary)] hover:file:bg-[var(--color-border)] cursor-pointer" />
                 {uploading && <span className="text-xs text-[var(--color-primary)] font-bold animate-pulse">Mengupload...</span>}
               </div>
               {form.foto_ktp && (
                 <div className="mt-3">
                   <img src={form.foto_ktp} alt="KTP" className="h-24 w-auto rounded-lg border border-[var(--color-border)] shadow-sm object-cover" />
                 </div>
               )}
            </div>
          </div>
        )}

        {tab === 'kontak' && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className={labelClass}>No. HP / Telp Pribadi</label>
                <MaskedInput maxLength="15" className={`${inputClass} font-mono-num`} value={form.no_telp} placeholder="08..." onChange={handleChange('no_telp')} />
              </div>
              <div>
                <label className={labelClass}>Kode Pos</label>
                <MaskedInput maxLength="5" className={`${inputClass} font-mono-num`} value={form.kode_pos} onChange={handleChange('kode_pos')} />
              </div>
            </div>
            <div>
              <label className={labelClass}>Alamat Domisili</label>
              <textarea rows="2" className={`${inputClass} resize-none`} value={form.alamat} placeholder="Jalan, RT/RW..." onChange={handleChange('alamat')}></textarea>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className={labelClass}>Kota</label>
                <input type="text" className={inputClass} value={form.kota} onChange={handleChange('kota')} />
              </div>
              <div>
                <label className={labelClass}>Provinsi</label>
                <input type="text" className={inputClass} value={form.provinsi} onChange={handleChange('provinsi')} />
              </div>
            </div>
            <div className="mt-4 p-4 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-lg">
              <h4 className={sectionTitle}>Kontak Darurat</h4>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className={labelClass}>Nama Kontak</label>
                  <input type="text" className={inputClass} value={form.nama_kontak_darurat} placeholder="Nama istri/anak/kerabat" onChange={handleChange('nama_kontak_darurat')} />
                </div>
                <div>
                  <label className={labelClass}>No. Telp Darurat</label>
                  <MaskedInput maxLength="15" className={`${inputClass} font-mono-num`} value={form.telp_kontak_darurat} placeholder="08..." onChange={handleChange('telp_kontak_darurat')} />
                </div>
              </div>
            </div>
          </div>
        )}

        {tab === 'pajak' && (
          <div className="space-y-4">
            <div className="p-3 border border-[var(--color-border)] rounded-lg space-y-3">
              <p className={sectionTitle}>Pajak Penghasilan (PPh 21)</p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={labelClass}>Memiliki NPWP?</label>
                  <select className={inputClass} value={form.npwp_ada}
                    onChange={(e) => {
                      const val = parseInt(e.target.value, 10);
                      setForm(p => ({ ...p, npwp_ada: val, ...(val === 0 ? { npwp: '' } : {}) }));
                    }}>
                    <option value={1}>Ya (1)</option>
                    <option value={0}>Tidak (0)</option>
                  </select>
                </div>
                {form.npwp_ada === 1 && (
                  <div>
                    <label className={labelClass}>Nomor NPWP</label>
                    <MaskedInput maxLength="16" className={`${inputClass} font-mono-num`}
                      value={form.npwp} placeholder="15/16 Digit"
                      onChange={handleChange('npwp')} />
                    <p className="text-[10px] text-[var(--color-primary)] mt-1 font-medium">
                      💡 Jika belum memiliki NPWP 15 digit lama, kosongkan kolom ini. Sistem otomatis menggunakan NIK KTP (16 digit) sebagai NPWP resmi DJP.
                    </p>
                  </div>
                )}
                <div className="col-span-1">
                  <label className={labelClass}>Skema Pemotongan Pajak *</label>
                  <select className={inputClass} value={form.skema_pemotongan || 'GROSS'} onChange={handleChange('skema_pemotongan')}>
                    <option value="GROSS">GROSS (Dipotong dari gaji)</option>
                    <option value="NETT">NETT (Ditanggung perusahaan)</option>
                  </select>
                  <p className="text-[10px] text-[var(--color-muted)] mt-0.5">
                    Jika perusahaan berstatus Non-Pemotong PPh 21 (UMKM), potongan pajak otomatis dinolkan saat perhitungan upah.
                  </p>
                </div>
                <div className="col-span-1">
                  <label className={labelClass}>
                    Status PTKP (Keluarga/Pajak) {isPemotongPPh21 ? '*' : '(Opsional — Non-Pemotong PPh 21)'}
                  </label>
                  <select className={inputClass} value={form.status_ptkp || ''} onChange={handleChange('status_ptkp')}>
                    <option value="">{isPemotongPPh21 ? '— Pilih PTKP —' : '— Opsional / Tidak Diisi —'}</option>
                    {ptkpList
                      .filter(opt => opt.is_active === 1 || opt.kode === form.status_ptkp)
                      .map(opt => (
                        <option key={opt.kode} value={opt.kode}>
                          {opt.kode} — {opt.label} {opt.is_active !== 1 ? '(Nonaktif)' : ''}
                        </option>
                      ))}
                  </select>
                  <p className="text-[10px] text-[var(--color-muted)] mt-0.5">
                    Digunakan sebagai profil referensi pajak.
                  </p>
                </div>
              </div>
            </div>
            <div className="p-3 border border-[var(--color-border)] rounded-lg space-y-3">
              <p className={sectionTitle}>Kepesertaan BPJS</p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={labelClass}>BPJS Kesehatan</label>
                  <select className={inputClass} value={form.ikut_bpjs_kes}
                    onChange={(e) => {
                      const val = parseInt(e.target.value, 10);
                      setForm(p => ({ ...p, ikut_bpjs_kes: val, ...(val === 0 ? { no_bpjs_kes: '' } : {}) }));
                    }}>
                    <option value={1}>Ikut (Aktif)</option>
                    <option value={0}>Tidak</option>
                  </select>
                </div>
                {form.ikut_bpjs_kes === 1 && (
                  <div>
                    <label className={labelClass}>No BPJS Kesehatan</label>
                    <MaskedInput maxLength="13" className={`${inputClass} font-mono-num`}
                      value={form.no_bpjs_kes || ''}
                      onChange={handleChange('no_bpjs_kes')} />
                  </div>
                )}
                <div>
                  <label className={labelClass}>BPJS Ketenagakerjaan</label>
                  <select className={inputClass} value={form.ikut_bpjs_tk}
                    onChange={(e) => {
                      const val = parseInt(e.target.value, 10);
                      setForm(p => ({ ...p, ikut_bpjs_tk: val, ...(val === 0 ? { no_bpjs_tk: '' } : {}) }));
                    }}>
                    <option value={1}>Ikut (Aktif)</option>
                    <option value={0}>Tidak</option>
                  </select>
                </div>
                {form.ikut_bpjs_tk === 1 && (
                  <>
                    <div>
                      <label className={labelClass}>No BPJS Ketenagakerjaan</label>
                      <MaskedInput maxLength="16" className={`${inputClass} font-mono-num`}
                        value={form.no_bpjs_tk || ''}
                        onChange={handleChange('no_bpjs_tk')} />
                    </div>
                    <div className="col-span-2">
                      <label className={labelClass}>Kelas Risiko JKK (BPJS Ketenagakerjaan) *</label>
                      <select className={inputClass} value={form.kelas_risiko_jkk || '4'} onChange={handleChange('kelas_risiko_jkk')}>
                        <option value="1">Kelas 1 — Sangat Rendah (0.24% - Kantor/Admin)</option>
                        <option value="2">Kelas 2 — Rendah (0.54%)</option>
                        <option value="3">Kelas 3 — Sedang (0.89%)</option>
                        <option value="4">Kelas 4 — Tinggi (1.27% - Lapangan/Konstruksi)</option>
                        <option value="5">Kelas 5 — Sangat Tinggi (1.74% - Alat Berat)</option>
                      </select>
                      <p className="text-[10px] text-[var(--color-muted)] mt-0.5">
                        Menentukan persentase premi JKK yang dihitung otomatis oleh Tax Engine.
                      </p>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>
        )}

        {tab === 'kompensasi' && (
          <div className="space-y-4">
            <div className="p-3 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-lg">
              <p className={sectionTitle}>Upah Standar (Rp)</p>
              <div className="grid grid-cols-2 gap-3">
                <div className="col-span-2">
                  <label className={labelClass}>Upah Harian (Rp) *</label>
                  <CurrencyInput  min="0" step="any" className={`${inputClass} font-mono-num font-bold text-[var(--color-primary)]`} value={form.upah_harian} placeholder="0" onChange={handleChange('upah_harian')} />
                </div>
                <div>
                  <label className={labelClass}>Uang Makan Harian (Rp)</label>
                  <CurrencyInput  min="0" step="any" className={`${inputClass} font-mono-num`} value={form.uang_makan_harian} placeholder="0" onChange={handleChange('uang_makan_harian')} />
                </div>
                <div>
                  <label className={labelClass}>Upah Lembur / Jam (Rp)</label>
                  <CurrencyInput  min="0" step="any" className={`${inputClass} font-mono-num`} value={form.upah_lembur_jam} placeholder="0" onChange={handleChange('upah_lembur_jam')} />
                </div>
              </div>
            </div>
            
            {/* bank_* fields: temporarily displayed here until migrated to worker_bank_accounts */}
            <div className="p-3 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-lg">
              <p className={sectionTitle}>Bank Pencairan</p>
              <div className="grid grid-cols-2 gap-3">
                <div className="col-span-2">
                  <label className={labelClass}>Nama Bank</label>
                  <CreatableCombobox
                    className={inputClass}
                    value={form.bank_nama}
                    options={bankSuggestions}
                    placeholder="BCA / MANDIRI / BNI / dll"
                    onChange={handleChange('bank_nama')}
                    uppercase={true}
                  />
                </div>
                <div>
                  <label className={labelClass}>No. Rekening</label>
                  <MaskedInput maxLength="20" className={`${inputClass} font-mono-num`} value={form.bank_rekening} placeholder="Nomor rekening" onChange={handleChange('bank_rekening')} />
                </div>
                <div>
                  <label className={labelClass}>Atas Nama</label>
                  <input type="text" className={inputClass} value={form.bank_atas_nama} placeholder="Pemilik rekening" onChange={handleChange('bank_atas_nama')} />
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────
export default function WorkersPage() {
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

  const [rows, setRows]                   = useState([]);
  const [loading, setLoading]             = useState(true);
  const [saving, setSaving]               = useState(false);
  const [uploading, setUploading]         = useState(false);
  const [deleting, setDeleting]           = useState(null);
  const [reactivating, setReactivating]   = useState(null);
  const [search, setSearch]               = useState('');
  const [filterStatus, setFilterStatus]   = useState('Semua');
  const [filterKeahlian, setFilterKeahlian] = useState('');
  const [selectedWorker, setSelected]     = useState(null);
  const [panelMode, setPanelMode]         = useState(null); // null | 'view' | 'edit'
  const [detailLoading, setDetailLoading] = useState(false);
  const [form, setForm]                   = useState({ ...INITIAL_FORM });
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [ptkpList, setPtkpList]                   = useState([]);
  const [isPemotongPPh21, setIsPemotongPPh21]     = useState(true);
  const [loadError, setLoadError]                 = useState(null);

  const load = useCallback(() => {
    setLoading(true);
    Promise.allSettled([
      getWorkers(0),
      getTaxPtkpList(),
      getSettings()
    ])
      .then(([workerRes, ptkpRes, settRes]) => {
        const errors = [];
        if (workerRes.status === 'fulfilled') {
          const val = workerRes.value;
          setRows(Array.isArray(val) ? val : (val?.data || []));
        } else {
          errors.push(`Daftar pekerja: ${workerRes.reason?.message || 'Gagal memuat'}`);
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
        const msg = e?.message || 'Gagal memuat data pekerja atau master PTKP';
        setLoadError(msg);
        toast(msg, 'error');
      })
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const COMMON_BANKS = ['BCA', 'MANDIRI', 'BNI', 'BRI', 'BSI', 'CIMB NIAGA', 'DANAMON', 'PERMATA', 'BTN', 'PANIN', 'OCBC NISP', 'MEGA', 'BTPN / JENIUS', 'BANK JAGO', 'SEABANK'];
  const uniqueKeahlian = Array.from(new Set(rows.map(r => r.keahlian).filter(Boolean))).sort();
  const uniqueBank = Array.from(new Set([...COMMON_BANKS, ...rows.map(r => r.bank_nama).filter(Boolean)])).sort();

  const filtered = rows.filter((r) => {
    const matchSearch = !search || 
      r.nama?.toLowerCase().includes(search.toLowerCase()) ||
      r.kode?.toLowerCase().includes(search.toLowerCase()) ||
      r.keahlian?.toLowerCase().includes(search.toLowerCase());
    
    const matchStatus = filterStatus === 'Semua' || 
      (filterStatus === 'Aktif' && r.status === 'Aktif' && r.is_active !== 0) ||
      (filterStatus === 'Non-Aktif' && (r.status === 'Non-Aktif' || r.is_active === 0));
    const matchKeahlian = !filterKeahlian || r.keahlian === filterKeahlian;

    return matchSearch && matchStatus && matchKeahlian;
  });

  const handleSelectRow = async (row) => {
    setDetailLoading(true);
    try {
      const detail = await getWorker(row.kode);
      setSelected(detail.data || detail);
      setPanelMode('view');
    } catch (e) {
      toast(e?.message || 'Gagal memuat detail pekerja', 'error');
    } finally {
      setDetailLoading(false);
    }
  };

  const handleEdit = () => {
    if (loading || loadError) {
      toast(loading ? 'Sedang memuat data, harap tunggu.' : `Tidak dapat mengubah data pekerja: ${loadError}. Harap muat ulang terlebih dahulu.`, 'error');
      return;
    }
    if (!selectedWorker) return;
    setForm({ ...INITIAL_FORM, ...selectedWorker });
    setPanelMode('edit');
  };

  const handleCreate = () => {
    if (loading || loadError) {
      toast(loading ? 'Sedang memuat data, harap tunggu.' : `Tidak dapat menambah pekerja baru: ${loadError}. Harap muat ulang terlebih dahulu.`, 'error');
      return;
    }
    setSelected(null);
    setForm({ ...INITIAL_FORM });
    setPanelMode('edit');
  };

  const confirmDeleteAction = async () => {
    if (loading || loadError) {
      toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
      return;
    }
    if (!selectedWorker) return;
    setDeleting(selectedWorker.kode);
    try {
      // [OVERRIDE FROZEN SECTION — T-17 K-21: Panggil DELETE /payroll/workers/{kode} via deleteWorker]
      await deleteWorker(selectedWorker.kode);
      toast(`Pekerja ${selectedWorker.nama} dinonaktifkan.`, 'success');
      setShowDeleteConfirm(false);
      setSelected(null);
      setPanelMode(null);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menonaktifkan pekerja', 'error');
    } finally {
      setDeleting(null);
    }
  };

  const handleReactivate = async (worker) => {
    if (loading || loadError) {
      toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
      return;
    }
    if (!worker) return;
    setReactivating(worker.kode);
    try {
      await reactivateWorker(worker.kode);
      toast(`Pekerja ${worker.nama} berhasil diaktifkan kembali.`, 'success');
      setSelected(prev => (prev && prev.kode === worker.kode ? { ...prev, status: 'Aktif', is_active: 1 } : prev));
      load();
    } catch (e) {
      toast(e?.message || 'Gagal mengaktifkan kembali pekerja', 'error');
    } finally {
      setReactivating(null);
    }
  };

  return (
    <div className="flex h-full min-h-0 bg-[var(--color-bg-alt)]">
      {/* ── Left: List ──────────────────────────────────────────────────────── */}
      <div className={`w-full md:w-[400px] flex-shrink-0 flex flex-col bg-[var(--color-bg)] border-r border-[var(--color-border)] ${panelMode ? 'hidden md:flex' : 'flex'}`}>
        <div className="p-4 border-b border-[var(--color-border)] flex-shrink-0 bg-[var(--color-bg)] z-10">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-xl font-bold m-0 leading-none">Pekerja</h2>
              <p className="text-sm text-[var(--color-muted)] m-0 mt-1">Master Data</p>
            </div>
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" onClick={async () => {
                try {
                  await exportMasterDataPdf('worker');
                } catch (err) {
                  toast(err?.message || 'Gagal mengekspor PDF', 'error');
                }
              }}>📄 Ekspor</Button>
              {canCreate && (
                <Button size="sm" onClick={handleCreate} disabled={loading || !!loadError}>+ Pekerja</Button>
              )}
            </div>
          </div>
          <div className="space-y-3">
            <div className="relative">
              <input
                type="text"
                placeholder="Cari pekerja..."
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
                value={filterKeahlian}
                onChange={e => setFilterKeahlian(e.target.value)}
              >
                <option value="">Semua Keahlian</option>
                {uniqueKeahlian.map(k => (
                  <option key={k} value={k}>{k}</option>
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
              <p>Gagal memuat daftar pekerja.</p>
            </div>
          ) : filtered.length === 0 ? (
            <div className="p-8 text-center text-[var(--color-muted)]">
              <p>Tidak ada pekerja ditemukan.</p>
            </div>
          ) : (
            <div className="divide-y divide-[var(--color-border)]">
              {filtered.map((row) => (
                <div 
                  key={row.kode}
                  onClick={() => handleSelectRow(row)}
                  className={`p-4 cursor-pointer hover:bg-[var(--color-bg-alt)] transition-colors ${selectedWorker?.kode === row.kode && !panelMode?.includes('edit') ? 'bg-[var(--color-bg-alt)] border-l-4 border-l-[var(--color-primary)]' : 'border-l-4 border-l-transparent'}`}
                >
                  <div className="flex justify-between items-start mb-1">
                    <span className="font-bold text-[var(--color-foreground)]">{row.nama}</span>
                    <span className="text-xs font-mono px-2 py-0.5 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded text-[var(--color-muted)]">{row.kode}</span>
                  </div>
                  <div className="flex flex-wrap gap-2 text-xs">
                    {row.keahlian && (
                      <span className="px-2 py-0.5 bg-[var(--color-primary)]/10 text-[var(--color-primary)] rounded">
                        {row.keahlian}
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
            <div className="text-4xl mb-4">👷</div>
            <h3 className="text-lg font-bold mb-2">Master Pekerja</h3>
            <p className="text-sm">Pilih pekerja dari daftar untuk melihat detail atau klik + Pekerja untuk menambah baru.</p>
          </div>
        ) : panelMode === 'view' ? (
          <div className="flex-1 flex flex-col min-h-0">
            <div className="flex items-center gap-3 p-4 border-b border-[var(--color-border)] sticky top-0 bg-[var(--color-bg)] z-10 md:hidden">
              <Button variant="ghost" size="icon" onClick={() => setPanelMode(null)}>
                <span className="text-xl">←</span>
              </Button>
              <h2 className="text-lg font-bold flex-1 m-0">Detail Pekerja</h2>
            </div>
            
            <div className="flex-1 overflow-y-auto p-4 md:p-6 min-h-0">
              {detailLoading ? (
                <div className="flex justify-center items-center h-40">
                  <div className="w-8 h-8 border-3 border-[var(--color-primary)] border-t-transparent rounded-full animate-spin" />
                </div>
              ) : selectedWorker ? (
                <ViewPanel 
                  worker={selectedWorker} 
                  onEdit={handleEdit} 
                  onDelete={() => setShowDeleteConfirm(true)} 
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
            <div className="flex-1 overflow-y-auto p-4 md:p-8">
               <EditPanel 
                 form={form}
                 setForm={setForm}
                 isEditMode={!!selectedWorker}
                 saving={saving}
                 uploading={uploading}
                 keahlianSuggestions={uniqueKeahlian}
                 bankSuggestions={uniqueBank}
                 disabled={loading || !!loadError}
                 ptkpList={ptkpList}
                 isPemotongPPh21={isPemotongPPh21}
                 onFileUpload={async (e) => {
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
                 }}
                 onSave={async () => {
                   if (loading || loadError) {
                     toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}. Harap muat ulang data terlebih dahulu.`, 'error');
                     return;
                   }
                   if (!form.nama) { toast('Nama wajib diisi', 'error'); return; }
                   if (isPemotongPPh21 && !form.status_ptkp) { toast('Status PTKP wajib dipilih', 'error'); return; }
                   if (form.no_ktp && form.no_ktp.replace(/\D/g, '').length !== 16) {
                     toast('No. KTP harus 16 digit angka', 'error'); return;
                   }
                   
                   const uh = Math.round(Number(form.upah_harian)) || 0;
                   const um = Math.round(Number(form.uang_makan_harian)) || 0;
                   const ul = Math.round(Number(form.upah_lembur_jam)) || 0;

                   if (uh < 0 || um < 0 || ul < 0) {
                     toast('Nilai upah tidak boleh negatif', 'error'); return;
                   }

                   setSaving(true);
                   try {
                     const payload = { 
                       ...form,
                       status_ptkp: form.status_ptkp || null,
                       upah_harian: uh,
                       uang_makan_harian: um,
                       upah_lembur_jam: ul
                     };
                     if (payload.npwp_ada === 0) payload.npwp = '';
                     if (payload.ikut_bpjs_kes === 0) payload.no_bpjs_kes = '';
                     if (payload.ikut_bpjs_tk === 0) payload.no_bpjs_tk = '';
                     if (payload.status === 'Aktif') {
                       payload.tgl_keluar = '';
                       payload.alasan_keluar = '';
                     }
                     
                     if (selectedWorker) {
                       await updateWorker(selectedWorker.kode, payload);
                       toast('Pekerja berhasil diupdate', 'success');
                       setSelected(prev => ({ ...prev, ...payload }));
                       setPanelMode('view');
                       load();
                     } else {
                       /* const res = */ await createWorker(payload);
                       toast('Pekerja berhasil dibuat', 'success');
                       setPanelMode(null);
                       setSelected(null);
                       load();
                     }
                   } catch (e) {
                     toast(e?.message || 'Gagal menyimpan pekerja', 'error');
                   } finally {
                     setSaving(false);
                     setDetailLoading(false);
                   }
                 }}
                 onCancel={() => {
                   if (selectedWorker) {
                     setForm({ ...INITIAL_FORM, ...selectedWorker });
                     setPanelMode('view');
                   } else {
                     setPanelMode(null);
                   }
                 }}
               />
            </div>
          </div>
        )}

        {/* Delete Confirmation Modal */}
        {showDeleteConfirm && selectedWorker && (
          <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center fade-in">
            <Card padding="md" className="max-w-md w-full bg-[var(--color-bg)] border border-[var(--color-border)] shadow-xl">
              <div className="flex items-center gap-3 mb-3">
                <span className="text-2xl">⚠️</span>
                <h4 className="text-lg font-bold text-[var(--color-red)]">Nonaktifkan Pekerja?</h4>
              </div>
              <p className="text-sm text-[var(--color-foreground)] mb-2">
                Anda yakin ingin menonaktifkan pekerja <strong className="font-bold">{selectedWorker.nama}</strong> ({selectedWorker.kode})?
              </p>
              <p className="text-xs text-[var(--color-muted)] mb-5">
                Data historis upah lapangan tidak akan hilang, namun pekerja tidak akan muncul lagi di pemanggilan aktif.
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
    </div>
  );
}
