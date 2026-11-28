import { useState, useEffect } from 'react';
import { Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useAppContext } from '../context/AppContext';
import { getSettings, updateSettings } from '../api/settings';
import { getCoaList } from '../api/coa';
import TabsNav from '../components/settings/TabsNav';
import AccountingSettingsTab from '../components/settings/AccountingSettingsTab';
import NumberingSettingsTab from '../components/settings/NumberingSettingsTab';
import ModulesSettingsTab from '../components/settings/ModulesSettingsTab';
import ProfileSettingsTab from '../components/settings/ProfileSettingsTab';
import DatabaseSettingsTab from '../components/settings/DatabaseSettingsTab';
import UsersTemplatesTab from '../components/settings/UsersTemplatesTab';

export default function SettingsPage() {
  const { toast } = useToast();
  const { reloadAppStatus } = useAppContext();
  
  const [form, setForm] = useState({});
  const [originalForm, setOriginalForm] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState('profile');
  
  const [accounts, setAccounts] = useState([]);
  const [loadingAccounts, setLoadingAccounts] = useState(false);

  useEffect(() => {
    getSettings()
      .then(st => {
        setForm(st || {});
        setOriginalForm(st || {});
        setLoading(false);
      })
      .catch(e => {
        toast(e?.message || 'Gagal memuat pengaturan', 'error');
        setLoading(false);
      });
  }, [toast]);

  // Lazy load COA: Hanya dimuat saat tab Akuntansi benar-benar dibuka
  useEffect(() => {
    if (activeTab === 'accounting' && accounts.length === 0 && !loadingAccounts) {
      setLoadingAccounts(true);
      getCoaList()
        .then(res => {
          const arr = Array.isArray(res) ? res : (res?.data || []);
          setAccounts(arr.filter(a => a.is_leaf === 1));
        })
        .catch(() => toast('Gagal memuat COA', 'error'))
        .finally(() => setLoadingAccounts(false));
    }
  }, [activeTab, accounts.length, loadingAccounts, toast]);

  const hasChanges = JSON.stringify(form) !== JSON.stringify(originalForm);

  const setSettingValue = (key, value) => {
    setForm(prev => ({ ...prev, [key]: value }));
    if (key === 'company_logo' || key === 'tax_profile_locked') {
      setOriginalForm(prev => ({ ...prev, [key]: value }));
    }
  };

  const handleSave = async () => {
    if (!hasChanges) return;
    
    setSaving(true);
    try {
      // Mengambil selisih data yang benar-benar berubah
      const changedData = {};
      Object.keys(form).forEach(k => {
        if (form[k] !== originalForm[k]) {
          changedData[k] = form[k];
        }
      });
      delete changedData['company_logo']; // Dikelola langsung oleh upload-logo API
      delete changedData['tax_settings_locked']; // Metadata read-only dari backend
      delete changedData['tax_locked_keys'];
      delete changedData['tax_lock_reason'];

      if (Object.keys(changedData).length === 0) {
        setSaving(false);
        return;
      }

      await updateSettings({ data: changedData });
      toast('Pengaturan berhasil disimpan!', 'success');
      try {
        const fresh = await getSettings();
        if (fresh && typeof fresh === 'object') {
          setForm(fresh);
          setOriginalForm(fresh);
        } else {
          setOriginalForm(form);
        }
      } catch {
        setOriginalForm(form);
      }
      if (reloadAppStatus) {
        reloadAppStatus();
      }
    } catch (err) {
      toast(err?.message || 'Gagal menyimpan pengaturan', 'error');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return (
    <div className="flex justify-center py-20 text-blue-500 animate-pulse">
      <div className="flex items-center space-x-2">
        <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
        <span className="font-medium text-sm">Memuat konfigurasi sistem...</span>
      </div>
    </div>
  );

  return (
    <div className="max-w-6xl mx-auto relative pb-20 mt-4 px-4">
        
        {/* Header Enterprise */}
        <div className="bg-gradient-to-r from-blue-700 to-indigo-800 rounded-2xl p-6 mb-6 shadow-sm">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h2 className="text-2xl font-bold text-white tracking-tight">Control Panel</h2>
              <p className="text-blue-100/80 mt-1 text-sm max-w-lg">
                Konfigurasi master environment, perpajakan, penomoran dokumen, dan integrasi antarmodul dalam ekosistem V2. (FIN-08)
              </p>
            </div>
            <div className="flex space-x-3 items-center">
              {hasChanges && (
                <div className="flex items-center space-x-2 text-amber-200 bg-black/20 px-3 py-1.5 rounded-lg text-xs font-medium border border-amber-500/30">
                  <div className="w-2 h-2 rounded-full bg-amber-400"></div>
                  <span>Ada perubahan belum disimpan</span>
                </div>
              )}
              <Button 
                variant="white"
                onClick={handleSave} 
                disabled={saving || !hasChanges}
                loading={saving}
                className={`px-5 py-2.5 rounded-xl font-bold shadow-md flex items-center space-x-2 transition-all ${
                  hasChanges ? 'ring-2 ring-white/60 shadow-lg' : ''
                }`}
              >
                <svg className="w-5 h-5 mr-1.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4"></path></svg>
                Simpan Konfigurasi
              </Button>
            </div>
          </div>
        </div>

        <TabsNav activeTab={activeTab} onTabChange={setActiveTab} />

        <div className="mt-6">
          {activeTab === 'profile' && <ProfileSettingsTab form={form} setSettingValue={setSettingValue} />}
          {activeTab === 'accounting' && <AccountingSettingsTab form={form} setSettingValue={setSettingValue} accounts={accounts} />}
          {activeTab === 'numbering' && <NumberingSettingsTab />}
          {activeTab === 'database' && <DatabaseSettingsTab />}
          {activeTab === 'modules' && <ModulesSettingsTab form={form} setSettingValue={setSettingValue} />}
          {activeTab === 'users' && <UsersTemplatesTab />}
        </div>
        
      </div>
  );
}
