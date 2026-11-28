import { useCallback, useState, useEffect } from 'react';
import { useToast } from '../../context/ToastContext';
import { getDbConfig, updateDbConfig, getDbInfo } from '../../api/settings';
import { Button } from '../../components/ui';

export default function DatabaseSettingsTab() {
  const { toast } = useToast();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  
  const [dbFolder, setDbFolder] = useState('');
  const [dbName, setDbName] = useState('');
  const [savedAt, setSavedAt] = useState('');
  const [dbInfo, setDbInfo] = useState(null);

  const fetchConfig = useCallback(async () => {
    try {
      const [config, info] = await Promise.all([getDbConfig(), getDbInfo()]);
      setDbFolder(config.db_folder || '');
      setDbName(config.db_name || '');
      setSavedAt(config.saved_at || '');
      setDbInfo(info);
    } catch (err) {
      toast(err?.message || 'Gagal mengambil info database', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(fetchConfig, 0);
    return () => window.clearTimeout(timer);
  }, [fetchConfig]);

  const handleSave = async () => {
    setSaving(true);
    try {
      await updateDbConfig(dbFolder, dbName);
      toast('Konfigurasi Database berhasil disimpan! Harap restart backend (Uvicorn) agar perubahan efektif.', 'success');
      fetchConfig();
    } catch (err) {
      toast(err?.message || 'Gagal menyimpan konfigurasi', 'error');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-[var(--color-muted)]">Memuat konfigurasi database...</div>;
  }

  return (
    <div className="space-y-6 animation-fade-in">
      
      {/* Alert Info */}
      <div className="bg-[var(--color-amber-light)] border border-[var(--color-amber)] text-[var(--color-warning)] p-4 rounded-xl flex gap-3 shadow-sm">
        <div className="text-xl">⚠️</div>
        <div className="text-sm">
          <p className="font-semibold mb-1">Perhatian Arsitektur Offline-First</p>
          <p>Konfigurasi di bawah ini akan mengubah target file SQLite fisik yang digunakan oleh Node ini (Pusat atau Cabang). Perubahan pada file ini <b>wajib diikuti dengan restart server Backend (Uvicorn/Service)</b> agar koneksi ulang dapat dilakukan dengan aman menggunakan SQLCipher.</p>
        </div>
      </div>

      <div className="bg-[var(--color-card)] dark:bg-gray-900 border border-[var(--color-border)] dark:border-gray-800 rounded-2xl p-6 md:p-8 shadow-sm">
        <div className="mb-6">
          <h3 className="text-lg font-bold text-[var(--color-text)] dark:text-white">File Database Utama</h3>
          <p className="text-sm text-[var(--color-muted)]">Tentukan letak folder dan nama file SQLite Anda.</p>
        </div>

        <fieldset disabled={saving} className="border-none p-0 m-0">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* DB Folder */}
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Lokasi Folder (Absolut atau Relatif)</label>
              <input 
                type="text" 
                value={dbFolder}
                onChange={(e) => setDbFolder(e.target.value)}
                placeholder="Contoh: C:\COFFEE AUDIT 2\dbx"
                className="w-full px-4 py-2 bg-[var(--color-bg-hover)] dark:bg-gray-800 border border-[var(--color-border)] dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-[var(--color-primary)] outline-none transition-all"
              />
              <p className="text-xs text-[var(--color-muted)] mt-1">Kosongkan jika ingin menggunakan default root direktori backend.</p>
            </div>

            {/* DB Name */}
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Nama File Database (Tanpa ekstensi .db)</label>
              <input 
                type="text" 
                value={dbName}
                onChange={(e) => setDbName(e.target.value)}
                placeholder="Contoh: coffee_pusat"
                className="w-full px-4 py-2 bg-[var(--color-bg-hover)] dark:bg-gray-800 border border-[var(--color-border)] dark:border-gray-700 rounded-xl focus:ring-2 focus:ring-[var(--color-primary)] outline-none transition-all"
              />
              <p className="text-xs text-[var(--color-muted)] mt-1">Nama ini membedakan database antar Cabang. Default: "coffee"</p>
            </div>
          </div>

          <div className="mt-8 flex items-center justify-between border-t border-[var(--color-border)] dark:border-gray-800 pt-6">
            <div className="text-xs text-[var(--color-muted)]">
              {savedAt ? `Terakhir disimpan: ${savedAt}` : 'Belum pernah disimpan khusus (menggunakan default sistem)'}
            </div>
            <Button
              onClick={handleSave}
              loading={saving}
              disabled={saving}
              className="px-6 py-2 bg-[var(--color-primary)] hover:bg-[var(--color-primary-hover)] text-white rounded-lg font-medium shadow-sm"
            >
              Terapkan Lokasi DB
            </Button>
          </div>
        </fieldset>
      </div>

      {/* System Paths Info Card */}
      {dbInfo && (
        <div className="bg-[var(--color-bg-hover)] dark:bg-gray-800 border border-[var(--color-border)] dark:border-gray-700 rounded-2xl p-6 shadow-sm">
          <h3 className="text-sm font-bold text-[var(--color-text)] dark:text-gray-100 mb-4 uppercase tracking-wider flex items-center">
            <span className="w-2 h-2 rounded-full bg-[var(--color-success)] mr-2"></span>
            Status Koneksi & Path Sistem Aktif
          </h3>
          <div className="space-y-3">
            <div className="bg-[var(--color-card)] dark:bg-gray-900 p-3 rounded-lg border border-[var(--color-border)] dark:border-gray-800">
              <p className="text-xs text-[var(--color-muted)] font-medium mb-1">Database Aktif Saat Ini</p>
              <code className="text-sm text-[var(--color-success)] dark:text-green-400 font-mono break-all">{dbInfo.db_path}</code>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="bg-[var(--color-card)] dark:bg-gray-900 p-3 rounded-lg border border-[var(--color-border)] dark:border-gray-800">
                <p className="text-xs text-[var(--color-muted)] font-medium mb-1">Root Aplikasi</p>
                <code className="text-xs text-[var(--color-text)] dark:text-gray-300 font-mono break-all">{dbInfo.base_dir}</code>
              </div>
              <div className="bg-[var(--color-card)] dark:bg-gray-900 p-3 rounded-lg border border-[var(--color-border)] dark:border-gray-800">
                <p className="text-xs text-[var(--color-muted)] font-medium mb-1">Folder Upload Media</p>
                <code className="text-xs text-[var(--color-text)] dark:text-gray-300 font-mono break-all">{dbInfo.upload_dir}</code>
              </div>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
