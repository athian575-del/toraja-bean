import { useState, useEffect, useMemo } from 'react';
import { SearchableSelect } from '../ui';
import { useToast } from '../../context/ToastContext';
import { getModuleRegistry, updateModuleRegistry } from '../../api/settings';
import { getCoaList } from '../../api/coa';
import { adminApi } from '../../api/admin';

const GlassCard = ({ title, icon, children }) => (
  <div className="bg-[var(--color-card)] dark:bg-[#1a1f2e] border border-[var(--color-border)] dark:border-gray-800 rounded-2xl shadow-sm overflow-hidden group">
    <div className="bg-[var(--color-bg-hover)] dark:bg-[#22283a] px-5 py-4 border-b border-[var(--color-border)] dark:border-gray-800 flex items-center space-x-3">
      <div className="p-2 bg-[var(--color-blue-light)] dark:bg-indigo-900/30 text-[var(--color-info)] dark:text-indigo-400 rounded-lg">
        {icon}
      </div>
      <h3 className="font-semibold text-[var(--color-text)] dark:text-gray-100">{title}</h3>
    </div>
    <div className="p-5 space-y-4">
      {children}
    </div>
  </div>
);

export default function ModulesSettingsTab({ form, setSettingValue }) {
  const { toast } = useToast();
  const [modules, setModules] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      getModuleRegistry(),
      adminApi.listTemplates().catch(() => ({ module_keys: [] })),
      getCoaList().catch(() => []),
    ])
      .then(([regRows, tplRes, coaRes]) => {
        const rows = Array.isArray(regRows) ? regRows : [];
        const actionableKeys = tplRes?.module_keys || [];
        const coaArr = Array.isArray(coaRes) ? coaRes : (coaRes?.data || []);
        setAccounts(
          coaArr.filter(
            (a) => a.is_active !== 0 && a.is_active !== false && a.is_leaf !== 0 && a.is_leaf !== false
          )
        );
        const map = new Map();

        rows.forEach(r => {
          map.set(r.module_key, {
            module_key: r.module_key,
            label: r.label || r.module_key,
            is_active: r.is_active !== undefined ? r.is_active : 1,
          });
        });

        actionableKeys.forEach(k => {
          if (!map.has(k.module_key)) {
            map.set(k.module_key, {
              module_key: k.module_key,
              label: k.label || k.module_key,
              is_active: 1,
            });
          }
        });

        setModules(Array.from(map.values()));
      })
      .catch(err => toast(err?.message || 'Gagal memuat registry modul', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  const { persediaanCoaOptions, hppCoaOptions } = useMemo(() => {
    const assetOpts = accounts
      .filter((c) => c.report_type === 'BS' && c.normal_balance === 'D' && !c.is_contra)
      .map((c) => ({ value: c.kode, label: `${c.kode_display || c.kode} — ${c.nama}` }));
    const expenseOpts = accounts
      .filter((c) => c.report_type === 'PL' && c.normal_balance === 'D' && c.is_contra !== 1 && c.is_contra !== true && c.anchor_1 !== 'ROLE_EXPENSE_CONTRA')
      .map((c) => ({ value: c.kode, label: `${c.kode_display || c.kode} — ${c.nama}` }));
    return {
      persediaanCoaOptions: [{ value: '', label: '-- Pilih Akun COA Persediaan --' }, ...assetOpts],
      hppCoaOptions: [{ value: '', label: '-- Pilih Akun COA HPP --' }, ...expenseOpts],
    };
  }, [accounts]);

  const toggleModule = async (module_key, currentStatus) => {
    if (module_key === 'settings') {
      toast('Modul Pengaturan tidak dapat dinonaktifkan.', 'info');
      return;
    }

    const newStatus = currentStatus === 1 ? 0 : 1;

    // Update UI Optimistically
    setModules(prev => prev.map(m => m.module_key === module_key ? { ...m, is_active: newStatus } : m));

    try {
      await updateModuleRegistry(module_key, newStatus);
      toast(`Modul ${module_key} berhasil di${newStatus === 1 ? 'aktifkan' : 'nonaktifkan'}.`, 'success');
      window.dispatchEvent(new Event('moduleRegistryChanged'));
    } catch (err) {
      toast(err?.message || 'Gagal mengubah status modul', 'error');
      // Revert UI on failure
      setModules(prev => prev.map(m => m.module_key === module_key ? { ...m, is_active: currentStatus } : m));
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-[var(--color-muted)] animate-pulse">Memuat konfigurasi modul...</div>;
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pb-12">
      <GlassCard
        title="Registry Modul Aplikasi (RBAC Lapis 1)"
        icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 002-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"></path></svg>}
      >
        <p className="text-xs text-[var(--color-muted)] mb-4">
          Mengaktifkan atau menonaktifkan modul secara global. Modul yang dinonaktifkan di sini akan memblokir semua hak akses pengguna (meskipun hak akses diatur 'Ya' di RBAC Lapis 2).
        </p>
        <div className="space-y-3">
          {modules.map(mod => {
            const isSettings = mod.module_key === 'settings';
            return (
              <div key={mod.module_key} className="flex items-center justify-between p-3 bg-[var(--color-bg-hover)] dark:bg-gray-800/40 rounded-xl border border-[var(--color-border)] dark:border-gray-800">
                <div>
                  <div className="font-semibold text-sm text-[var(--color-text)] dark:text-gray-200">
                    {mod.label}
                    {isSettings && <span className="text-[10px] uppercase tracking-wider font-bold text-[var(--color-info)] bg-[var(--color-blue-light)] dark:bg-blue-900/30 dark:text-blue-400 px-2 py-0.5 rounded ml-2">Locked</span>}
                  </div>
                  <div className="text-[10px] text-[var(--color-muted)] font-mono mt-0.5">{mod.module_key}</div>
                </div>
                <label className={`relative inline-flex items-center ${isSettings ? 'cursor-not-allowed opacity-60' : 'cursor-pointer'}`}>
                  <input
                    type="checkbox"
                    className="sr-only peer"
                    checked={isSettings ? true : mod.is_active === 1}
                    disabled={isSettings}
                    onChange={() => toggleModule(mod.module_key, mod.is_active)}
                  />
                  <div className="w-11 h-6 bg-[var(--color-bg-hover)] peer-focus:outline-none rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-[var(--color-card)] after:border-[var(--color-border)] after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-[var(--color-primary)]"></div>
                </label>
              </div>
            );
          })}
        </div>
      </GlassCard>

      <div className="space-y-6">
        <GlassCard
          title="Mode Manajemen Stok & Gudang (Inventori Perpetual)"
          icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"></path></svg>}
        >
          <p className="text-xs text-[var(--color-muted)]">
            Mengatur apakah transaksi Pembelian, Penjualan/POS, Mutasi Barang, dan Stock Opname mengelola stok fisik gudang dan akun Persediaan (PSAK 14). Nonaktifkan bila perusahaan tidak menyimpan stok gudang — Katalog Master Item &amp; Kategori (<code>M-146</code>) tetap aktif untuk pembukuan langsung ke Beban/HPP dan Jasa.
          </p>
          <div className="flex items-center justify-between p-3 bg-[var(--color-bg-hover)] dark:bg-gray-800/40 rounded-xl border border-[var(--color-border)] dark:border-gray-800">
            <div>
              <div className="font-semibold text-sm text-[var(--color-text)] dark:text-gray-200">
                Aktifkan Manajemen Stok &amp; Gudang
              </div>
              <div className="text-[11px] text-[var(--color-muted)] mt-0.5">
                {String(form['inv_enabled'] ?? '0').trim() === '1'
                  ? 'Aktif — Pembelian & penjualan fisik mencatat mutasi gudang dan valuasi persediaan.'
                  : 'Nonaktif — Pembelian langsung dibebankan ke HPP/Biaya; penjualan hanya untuk Jasa & non-stok.'}
              </div>
            </div>
            <label className="relative inline-flex items-center cursor-pointer shrink-0 ml-3">
              <input
                type="checkbox"
                className="sr-only peer"
                checked={String(form['inv_enabled'] ?? '0').trim() === '1'}
                onChange={(e) => setSettingValue('inv_enabled', e.target.checked ? '1' : '0')}
              />
              <div className="w-11 h-6 bg-[var(--color-bg-hover)] peer-focus:outline-none rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-[var(--color-card)] after:border-[var(--color-border)] after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-[var(--color-primary)]"></div>
            </label>
          </div>
          <p className="text-[11px] text-[var(--color-muted)]">
            Klik <strong>Simpan Konfigurasi</strong> di bagian atas halaman setelah mengubah sakelar ini.
          </p>
        </GlassCard>

        <GlassCard
          title="Pengaturan Default Inventory"
          icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"></path></svg>}
        >
          <p className="text-xs text-[var(--color-muted)] mb-4">
            Pengaturan ini disimpan sebagai global variables di tabel <code>settings</code>, berfungsi sebagai fallback jika kategori item tidak memiliki pemetaan COA yang eksplisit.
          </p>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">COA Persediaan Barang (Default)</label>
              <div className="relative">
                <SearchableSelect
                  options={persediaanCoaOptions}
                  value={form['inv_coa_persediaan'] || ''}
                  onChange={(val) => setSettingValue('inv_coa_persediaan', val)}
                  placeholder="-- Pilih Akun COA Persediaan --"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">COA HPP Dasar (Default)</label>
              <div className="relative">
                <SearchableSelect
                  options={hppCoaOptions}
                  value={form['inv_coa_hpp'] || ''}
                  onChange={(val) => setSettingValue('inv_coa_hpp', val)}
                  placeholder="-- Pilih Akun COA HPP --"
                />
              </div>
            </div>
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
