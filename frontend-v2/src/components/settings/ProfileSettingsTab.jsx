import { useState } from 'react';
import { changePassword } from '../../api/auth';
import { uploadCompanyLogo, deleteCompanyLogo } from '../../api/settings';
import { useToast } from '../../context/ToastContext';
import { useAppContext } from '../../context/AppContext';

const GlassCard = ({ title, icon, children }) => (
  <div className="bg-[var(--color-card)] dark:bg-[#1a1f2e] border border-[var(--color-border)] dark:border-gray-800 rounded-2xl shadow-sm overflow-hidden">
    <div className="bg-[var(--color-bg-hover)] dark:bg-[#22283a] px-5 py-4 border-b border-[var(--color-border)] dark:border-gray-800 flex items-center space-x-3">
      <div className="p-2 bg-[var(--color-green-light)] dark:bg-emerald-900/30 text-[var(--color-success)] dark:text-emerald-400 rounded-lg">
        {icon}
      </div>
      <h3 className="font-semibold text-[var(--color-text)] dark:text-gray-100">{title}</h3>
    </div>
    <div className="p-5 space-y-5">
      {children}
    </div>
  </div>
);

const inputClass = "w-full pl-3 pr-4 py-2.5 bg-[var(--color-bg-hover)]/50 dark:bg-[#11141d]/50 border border-[var(--color-border)] dark:border-gray-800 text-[var(--color-text)] dark:text-gray-100 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-success)]/50 focus:border-[var(--color-success)] hover:bg-[var(--color-card)] dark:hover:bg-[#1a1f2e]";

export default function ProfileSettingsTab({ form, setSettingValue }) {
  const { toast } = useToast();
  const { reloadAppStatus } = useAppContext();
  const [uploadingLogo, setUploadingLogo] = useState(false);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState({ text: '', type: '' });

  const handleLogoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingLogo(true);
    try {
      const res = await uploadCompanyLogo(file);
      setSettingValue('company_logo', res.url);
      toast('Logo perusahaan berhasil diperbarui!', 'success');
      if (reloadAppStatus) reloadAppStatus();
    } catch (err) {
      toast(err?.message || 'Gagal mengunggah logo perusahaan', 'error');
    } finally {
      setUploadingLogo(false);
      e.target.value = '';
    }
  };

  const handleLogoDelete = async () => {
    if (!window.confirm('Apakah Anda yakin ingin menghapus logo perusahaan?')) return;
    setUploadingLogo(true);
    try {
      await deleteCompanyLogo();
      setSettingValue('company_logo', '');
      toast('Logo perusahaan berhasil dihapus.', 'success');
      if (reloadAppStatus) reloadAppStatus();
    } catch (err) {
      toast(err?.message || 'Gagal menghapus logo perusahaan', 'error');
    } finally {
      setUploadingLogo(false);
    }
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setMessage({ text: '', type: '' });

    if (!currentPassword) {
      setMessage({ text: 'Kata sandi saat ini wajib diisi.', type: 'error' });
      return;
    }
    if (newPassword.length < 8) {
      setMessage({ text: 'Kata sandi baru minimal 8 karakter.', type: 'error' });
      return;
    }
    if (newPassword !== confirmPassword) {
      setMessage({ text: 'Konfirmasi kata sandi tidak cocok.', type: 'error' });
      return;
    }

    setLoading(true);
    try {
      await changePassword(currentPassword, newPassword);
      setMessage({ text: 'Kata sandi berhasil diperbarui.', type: 'success' });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setMessage({ text: err?.message || 'Gagal memperbarui kata sandi.', type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pb-12">
      <GlassCard 
        title="Identitas Legal Perusahaan" 
        icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"></path></svg>}
      >
        {/* Titik Unggah Logo Tunggal */}
        <div className="p-4 bg-[var(--color-bg-hover)]/60 dark:bg-[#11141d]/60 rounded-xl border border-[var(--color-border)] dark:border-gray-800 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <label className="block text-sm font-semibold text-[var(--color-text)] dark:text-gray-200">
                Logo Resmi Perusahaan
              </label>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
                Sumber tunggal untuk Topbar kerja, Invoice, Kwitansi, PO, Surat Jalan, dan Slip Gaji.
              </p>
            </div>
            {form['company_logo'] && (
              <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                Terpasang
              </span>
            )}
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-4 pt-1">
            <div className="w-24 h-24 rounded-xl border-2 border-dashed border-[var(--color-border)] dark:border-gray-700 bg-[var(--color-card)] dark:bg-[#1a1f2e] flex items-center justify-center overflow-hidden p-2 flex-shrink-0">
              {form['company_logo'] ? (
                <img
                  src={form['company_logo']}
                  alt="Logo Perusahaan"
                  className="w-full h-full object-contain"
                  onError={(e) => { e.target.style.display = 'none'; }}
                />
              ) : (
                <div className="text-center text-gray-400 text-xs">
                  <span className="text-2xl block mb-1">🏢</span>
                  Belum ada logo
                </div>
              )}
            </div>

            <div className="flex-1 space-y-2 w-full">
              <div className="flex items-center gap-2">
                <label className="px-3.5 py-2 bg-[var(--color-success)] text-white text-xs font-semibold rounded-xl hover:opacity-90 cursor-pointer transition-colors inline-flex items-center gap-1.5 shadow-sm">
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                  </svg>
                  {uploadingLogo ? 'Mengunggah...' : (form['company_logo'] ? 'Ganti Logo' : 'Pilih Logo')}
                  <input
                    type="file"
                    accept="image/png, image/jpeg, image/webp, image/svg+xml"
                    className="hidden"
                    onChange={handleLogoUpload}
                    disabled={uploadingLogo}
                  />
                </label>

                {form['company_logo'] && (
                  <button
                    type="button"
                    onClick={handleLogoDelete}
                    disabled={uploadingLogo}
                    className="px-3 py-2 bg-rose-50 text-rose-600 dark:bg-rose-950/40 dark:text-rose-400 text-xs font-medium rounded-xl hover:bg-rose-100 transition-colors inline-flex items-center gap-1 border border-rose-200 dark:border-rose-900/40 cursor-pointer"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                    Hapus
                  </button>
                )}
              </div>
              <p className="text-[11px] text-gray-500 dark:text-gray-400 leading-relaxed">
                Mendukung SVG, PNG, JPG, WebP (Maks. 5MB). Format SVG atau PNG transparan beresolusi tajam disarankan agar kop surat dokumen cetak profesional.
              </p>
            </div>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Nama Legal (Company Name)</label>
          <input 
            className={inputClass} 
            value={form['company_name'] || ''} 
            onChange={(e) => setSettingValue('company_name', e.target.value)}
            placeholder="PT. Usaha Bersama"
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Business Name</label>
            <input 
              className={inputClass} 
              value={form['nama_usaha'] || ''} 
              onChange={(e) => setSettingValue('nama_usaha', e.target.value)}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Nama Brand</label>
            <input 
              className={inputClass} 
              value={form['nama_brand'] || ''} 
              onChange={(e) => setSettingValue('nama_brand', e.target.value)}
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">
            NPWP 16 Digit / NIK Identitas Perpajakan
          </label>
          <input 
            className={inputClass} 
            value={form['npwp'] || ''} 
            onChange={(e) => setSettingValue('npwp', e.target.value)}
            placeholder="Contoh: 0123456789012345 (16 Digit NIK/NPWP)"
          />
          <p className="text-[11px] text-[var(--color-muted)] dark:text-gray-400 mt-1 leading-relaxed">
            Format 16 digit sesuai PMK 136/2023: Wajib Pajak Badan menggunakan 16 digit (awalan 0 + 15 digit lama), sedangkan Wajib Pajak Orang Pribadi menggunakan 16 digit NIK. Pengaturan Tahun Fiskal dan Rezim Pajak dikelola pada tab <strong>Akuntansi &amp; Pajak</strong>.
          </p>
          {!String(form['npwp'] || '').trim() && (
            <div className="mt-2 flex items-start space-x-2 rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/50 px-3 py-2">
              <svg className="w-4 h-4 text-amber-500 dark:text-amber-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
              </svg>
              <p className="text-xs text-amber-700 dark:text-amber-300">
                <span className="font-semibold">NPWP belum diisi.</span> Tanpa NPWP 16 digit atau NIK terdaftar, bukti potong pajak tidak dapat diterbitkan secara sah ke portal DJP.
              </p>
            </div>
          )}
        </div>
      </GlassCard>

      <div className="space-y-6">
        <GlassCard 
          title="Kontak & Alamat" 
          icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"></path></svg>}
        >
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Email Kantor</label>
              <input 
                type="email"
                className={inputClass} 
                value={form['company_email'] || ''} 
                onChange={(e) => setSettingValue('company_email', e.target.value)}
                placeholder="admin@perusahaan.com"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Telepon / WhatsApp</label>
              <input 
                className={inputClass} 
                value={form['company_phone'] || ''} 
                onChange={(e) => setSettingValue('company_phone', e.target.value)}
                placeholder="021-xxxxxx"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Alamat Lengkap</label>
            <textarea 
              className={`${inputClass} resize-none h-24`} 
              value={form['company_address'] || ''} 
              onChange={(e) => setSettingValue('company_address', e.target.value)}
              placeholder="Jl. Sudirman No. 1..."
            ></textarea>
          </div>
        </GlassCard>

        <GlassCard 
          title="Keamanan & Kata Sandi" 
          icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"></path></svg>}
        >
          <form onSubmit={handlePasswordSubmit} className="space-y-4">
            {message.text && (
              <div className={`p-3 rounded-xl text-sm ${message.type === 'success' ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800' : 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-800'}`}>
                {message.text}
              </div>
            )}
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Kata Sandi Saat Ini</label>
              <input 
                type="password"
                className={inputClass} 
                value={currentPassword} 
                onChange={(e) => setCurrentPassword(e.target.value)}
                placeholder="••••••••"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Kata Sandi Baru (Min. 8 Karakter)</label>
              <input 
                type="password"
                className={inputClass} 
                value={newPassword} 
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="••••••••"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Konfirmasi Kata Sandi Baru</label>
              <input 
                type="password"
                className={inputClass} 
                value={confirmPassword} 
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••"
                required
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 bg-[var(--color-success)] text-white font-medium rounded-xl text-sm shadow-sm hover:opacity-90 disabled:opacity-50 transition-colors flex items-center justify-center space-x-2 cursor-pointer"
            >
              {loading ? <span>Menyimpan...</span> : <span>Perbarui Kata Sandi</span>}
            </button>
          </form>
        </GlassCard>
      </div>
    </div>
  );
}
