import { Button } from '../../components/ui';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { useToast } from '../../context/ToastContext';
import { getNumberingRules, updateNumberingRule, bulkResetNumberingRules } from '../../api/settings';

const NumberingSettingsTab = () => {
  const { toast } = useToast();
  const [rules, setRules] = useState([]);
  const [initialRules, setInitialRules] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedEntities, setSelectedEntities] = useState([]);
  const [saving, setSaving] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeDomainTab, setActiveDomainTab] = useState('Semua');

  const loadRules = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getNumberingRules();
      const loaded = data || [];
      setRules(loaded);
      setInitialRules(JSON.parse(JSON.stringify(loaded)));
    } catch (e) {
      toast(e?.message || 'Gagal memuat aturan penomoran', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadRules, 0);
    return () => window.clearTimeout(timer);
  }, [loadRules]);

  // Helper cek apakah aturan diubah tetapi belum disimpan
  const isRuleDirty = useCallback((rule) => {
    const orig = initialRules.find(r => r.entity_name === rule.entity_name);
    if (!orig) return false;
    return (rule.prefix || '').trim() !== (orig.prefix || '').trim() ||
           parseInt(rule.sequence_padding) !== parseInt(orig.sequence_padding);
  }, [initialRules]);

  // Handle Input Changes locally before saving
  const handleInputChange = (entity_name, field, value) => {
    setRules(prev => prev.map(r => r.entity_name === entity_name ? { ...r, [field]: value } : r));
  };

  const handleSave = async (entity) => {
    const rule = rules.find(r => r.entity_name === entity);
    if (!rule) return;
    
    // Validasi Frontend sesuai kontrak Backend
    const prefix = (rule.prefix || '').trim();
    if (prefix.length < 2 || prefix.length > 6) {
      toast('Prefix harus antara 2 sampai 6 karakter', 'error');
      return;
    }
    const padding = parseInt(rule.sequence_padding) || 3;
    if (padding < 3 || padding > 8) {
      toast('Digit harus antara 3 sampai 8', 'error');
      return;
    }

    setSaving(true);
    try {
      await updateNumberingRule(entity, {
        prefix: prefix,
        sequence_padding: padding
      });
      toast(`✅ Aturan untuk ${rule.label || entity} berhasil disimpan`, 'success');
      setInitialRules(prev => prev.map(r => r.entity_name === entity ? { ...r, prefix, sequence_padding: padding } : r));
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan aturan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async (entity) => {
    if (!window.confirm(`Reset sequence ke 0 untuk entitas ${entity}?`)) return;
    setSaving(true);
    try {
      await updateNumberingRule(entity, {
        prefix: rules.find(r => r.entity_name === entity)?.prefix,
        reset_sequence: true
      });
      toast(`✅ Sequence ${entity} di-reset`, 'success');
      loadRules(); // Reload to get updated current_sequence
    } catch (e) {
      toast(e?.message || 'Gagal mereset sequence', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleBulkReset = async () => {
    if (selectedEntities.length === 0) {
      toast('Pilih minimal satu entitas untuk di-reset', 'error');
      return;
    }
    if (!window.confirm(`Reset sequence ke 0 untuk ${selectedEntities.length} entitas terpilih?`)) return;

    setSaving(true);
    try {
      await bulkResetNumberingRules(selectedEntities);
      toast(`✅ Berhasil me-reset ${selectedEntities.length} entitas`, 'success');
      setSelectedEntities([]);
      loadRules();
    } catch (e) {
      toast(e?.message || 'Gagal bulk reset', 'error');
    } finally {
      setSaving(false);
    }
  };

  const toggleSelect = (entity) => {
    setSelectedEntities(prev => 
      prev.includes(entity) ? prev.filter(e => e !== entity) : [...prev, entity]
    );
  };

  const toggleSelectAll = (checked, entitiesInGroup) => {
    if (checked) {
      const newSelected = new Set([...selectedEntities, ...entitiesInGroup]);
      setSelectedEntities(Array.from(newSelected));
    } else {
      setSelectedEntities(prev => prev.filter(e => !entitiesInGroup.includes(e)));
    }
  };

  // Live Preview Logic
  const getLivePreview = (rule) => {
    const now = new Date();
    const yy = now.getFullYear().toString().slice(2);
    const mm = (now.getMonth() + 1).toString().padStart(2, '0');
    const dd = now.getDate().toString().padStart(2, '0');
    
    const seqSample = '1'.padStart(rule.sequence_padding || 3, '0');
    const prefix = rule.prefix ? rule.prefix.toUpperCase() : '';

    if (rule.period_type === 'monthly') {
      return `${prefix}-${yy}${mm}-${seqSample}`;
    } else if (rule.period_type === 'daily') {
      return `${prefix}-${yy}${mm}${dd}-${seqSample}`;
    } else {
      return `${prefix}-${seqSample}`;
    }
  };

  // Helper resolusi domain bisnis per entitas
  const getDomainGroup = (entity_name) => {
    let group = 'Lain-lain';
    if ([
      'journal', 'JU', 'KM', 'KK', 'kas_kecil', 'petty_cash_pertanggungjawaban',
      'kasbon', 'kasbon_pelunasan', 'kasbon_reimbursement',
      'bank_account', 'bank_statement', 'bank_reconciliation',
      'period_close_exception', 'annual_closing'
    ].includes(entity_name)) {
      group = 'Keuangan & Kas';
    }
    else if (
      entity_name.startsWith('purchase_') ||
      ['PB', 'payment', 'vendor', 'vendor_contract', 'vendor_contract_billing'].includes(entity_name)
    ) {
      group = 'Pembelian & AP';
    }
    else if (
      entity_name.startsWith('sales_') ||
      ['PJ', 'customer', 'customer_dp', 'kwitansi'].includes(entity_name)
    ) {
      group = 'Penjualan & AR';
    }
    else if ([
      'gaji', 'gaji_mingguan', 'upah', 'employee', 'worker', 'labor_group', 'tax_settlement'
    ].includes(entity_name)) {
      group = 'Payroll & Tenaga Kerja';
    }
    else if (
      entity_name.startsWith('inv_') ||
      ['rab', 'cost_center', 'project_contract_addendum', 'fixed_assets'].includes(entity_name)
    ) {
      group = 'Inventori & Proyek';
    }
    
    return group;
  };

  // Filtered Rules (Search + Domain Tab)
  const filteredRules = useMemo(() => {
    return rules.filter(rule => {
      const q = searchQuery.toLowerCase().trim();
      const matchSearch = !q || 
        (rule.label || '').toLowerCase().includes(q) ||
        (rule.entity_name || '').toLowerCase().includes(q) ||
        (rule.prefix || '').toLowerCase().includes(q);
      
      const domain = getDomainGroup(rule.entity_name);
      const matchTab = activeDomainTab === 'Semua' || domain === activeDomainTab;

      return matchSearch && matchTab;
    });
  }, [rules, searchQuery, activeDomainTab]);

  // Grouped Rules dari hasil filter
  const groupedRules = useMemo(() => {
    return filteredRules.reduce((acc, rule) => {
      const group = getDomainGroup(rule.entity_name);
      if (!acc[group]) acc[group] = [];
      acc[group].push(rule);
      return acc;
    }, {});
  }, [filteredRules]);

  // Counter entitas per domain untuk badge tab
  const domainCounts = useMemo(() => {
    const counts = { 'Semua': rules.length };
    rules.forEach(r => {
      const g = getDomainGroup(r.entity_name);
      counts[g] = (counts[g] || 0) + 1;
    });
    return counts;
  }, [rules]);

  const domainTabs = [
    'Semua',
    'Keuangan & Kas',
    'Pembelian & AP',
    'Penjualan & AR',
    'Payroll & Tenaga Kerja',
    'Inventori & Proyek'
  ];

  if (loading) {
    return <div className="p-8 text-center text-[var(--color-muted)] animate-pulse">Memuat aturan penomoran...</div>;
  }

  return (
    <div className="space-y-6 pb-12 animation-fade-in">
      {/* Header Info & Bulk Actions */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-[var(--color-blue-light)]/50 dark:bg-blue-900/10 p-5 rounded-xl border border-[var(--color-blue-light)] dark:border-blue-900/30">
        <div>
          <h3 className="text-base font-semibold text-[var(--color-info)] dark:text-blue-200">Kustomisasi Penomoran Auto-Generate</h3>
          <p className="text-xs text-[var(--color-info)]/70 dark:text-blue-400/70 mt-1">Ubah awalan (prefix) dan panjang digit untuk semua dokumen sistem secara dinamis dan real-time.</p>
        </div>
        <div className="flex items-center gap-2">
          {selectedEntities.length > 0 && (
            <Button
              variant="danger"
              size="sm"
              onClick={handleBulkReset}
              disabled={loading || saving}
              loading={saving}
            >
              🔄 Reset Terpilih ({selectedEntities.length})
            </Button>
          )}
        </div>
      </div>

      {/* Filter Bar: Quick Search & Domain Navigation Pills */}
      <div className="space-y-3">
        <div className="relative">
          <input
            type="text"
            className="w-full pl-10 pr-10 py-2.5 bg-[var(--color-card)] dark:bg-[#11141d] border border-[var(--color-border)] dark:border-gray-700 rounded-lg text-sm text-[var(--color-text)] dark:text-gray-100 placeholder-[var(--color-muted)] focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-all shadow-sm"
            placeholder="Cari modul, nama entitas, atau awalan kode prefix..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[var(--color-muted)]">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
          {searchQuery && (
            <button
              type="button"
              onClick={() => setSearchQuery('')}
              className="absolute inset-y-0 right-0 pr-3 flex items-center text-[var(--color-muted)] hover:text-[var(--color-text)] text-xs font-bold"
              title="Bersihkan pencarian"
            >
              ✕
            </button>
          )}
        </div>

        {/* Domain Navigation Pills with Counters */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          {domainTabs.map((tab) => {
            const count = domainCounts[tab] || 0;
            const isActive = activeDomainTab === tab;
            return (
              <button
                key={tab}
                type="button"
                onClick={() => setActiveDomainTab(tab)}
                className={`inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-[var(--color-primary)] text-white shadow-sm'
                    : 'bg-[var(--color-card)] dark:bg-[#1a1f2e] text-[var(--color-muted)] hover:text-[var(--color-text)] border border-[var(--color-border)] dark:border-gray-800'
                }`}
              >
                <span>{tab}</span>
                <span
                  className={`px-1.5 py-0.5 rounded-full text-[10px] font-mono ${
                    isActive
                      ? 'bg-white/20 text-white'
                      : 'bg-[var(--color-bg-hover)] text-[var(--color-muted)] dark:bg-gray-800'
                  }`}
                >
                  {count}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Grouped Table View / Empty State */}
      {Object.keys(groupedRules).length === 0 ? (
        <div className="p-12 text-center bg-[var(--color-card)] dark:bg-[#1a1f2e] rounded-xl border border-[var(--color-border)] dark:border-gray-800">
          <p className="text-sm font-medium text-[var(--color-muted)]">
            Tidak ditemukan aturan penomoran yang sesuai dengan kriteria pencarian.
          </p>
          {(searchQuery || activeDomainTab !== 'Semua') && (
            <button
              type="button"
              onClick={() => {
                setSearchQuery('');
                setActiveDomainTab('Semua');
              }}
              className="mt-3 text-xs text-[var(--color-primary)] hover:underline font-medium"
            >
              Reset Filter Pencarian
            </button>
          )}
        </div>
      ) : (
        Object.entries(groupedRules).map(([groupName, groupRules]) => (
          <div key={groupName} className="bg-[var(--color-card)] dark:bg-[#1a1f2e] rounded-xl shadow-sm border border-[var(--color-border)]/80 dark:border-gray-800/80 overflow-hidden mb-6">
            <div className="bg-[var(--color-bg-hover)]/80 dark:bg-[#22283a] px-6 py-3.5 border-b border-[var(--color-border)]/80 dark:border-gray-800/80 flex justify-between items-center">
              <div className="flex items-center space-x-3">
                <div className="w-8 h-8 rounded-lg bg-[var(--color-blue-light)] dark:bg-blue-900/40 text-[var(--color-info)] dark:text-blue-400 flex items-center justify-center font-bold shadow-sm text-sm">
                  {groupName.charAt(0)}
                </div>
                <div className="flex items-center gap-2">
                  <h4 className="font-semibold text-[var(--color-text)] dark:text-gray-200 text-sm">{groupName}</h4>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-[var(--color-bg-hover)] text-[var(--color-muted)] border border-[var(--color-border)]/50">
                    {groupRules.length} entitas
                  </span>
                </div>
              </div>
              <div className="flex items-center space-x-2 text-xs text-[var(--color-muted)] dark:text-gray-400">
                <input 
                  type="checkbox" 
                  className="w-4 h-4 rounded border-[var(--color-border)] text-[var(--color-info)] focus:ring-[var(--color-primary)] transition-colors cursor-pointer"
                  checked={groupRules.length > 0 && groupRules.every(r => selectedEntities.includes(r.entity_name))}
                  onChange={(e) => toggleSelectAll(e.target.checked, groupRules.map(r => r.entity_name))}
                />
                <span 
                  className="font-medium cursor-pointer" 
                  onClick={() => toggleSelectAll(!groupRules.every(r => selectedEntities.includes(r.entity_name)), groupRules.map(r => r.entity_name))}
                >
                  Pilih Semua
                </span>
              </div>
            </div>
            
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm whitespace-nowrap table-fixed">
                <thead className="bg-[var(--color-card)] dark:bg-[#1a1f2e] text-[var(--color-muted)] dark:text-gray-400 text-xs uppercase tracking-wider">
                  <tr>
                    <th className="px-5 py-3 w-12 text-center border-b border-[var(--color-border)] dark:border-gray-800">#</th>
                    <th className="px-5 py-3 w-[34%] border-b border-[var(--color-border)] dark:border-gray-800">Modul & Entitas</th>
                    <th className="px-5 py-3 w-32 border-b border-[var(--color-border)] dark:border-gray-800">Awalan (Prefix)</th>
                    <th className="px-5 py-3 w-28 border-b border-[var(--color-border)] dark:border-gray-800">Digit Padding</th>
                    <th className="px-5 py-3 border-b border-[var(--color-border)] dark:border-gray-800">Format Contoh (Live Preview)</th>
                    <th className="px-5 py-3 w-44 text-right border-b border-[var(--color-border)] dark:border-gray-800">Aksi</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)] dark:divide-gray-800/50">
                  {groupRules.map((rule, idx) => {
                    const dirty = isRuleDirty(rule);
                    return (
                      <tr key={rule.entity_name} className={`${idx % 2 === 0 ? 'bg-[var(--color-card)] dark:bg-[#1a1f2e]' : 'bg-[var(--color-bg-hover)]/30 dark:bg-[#22283a]/30'} hover:bg-[var(--color-blue-light)]/30 dark:hover:bg-blue-900/10 transition-colors group`}>
                        <td className="px-5 py-3.5 text-center">
                          <input 
                            type="checkbox" 
                            className="w-4 h-4 rounded border-[var(--color-border)] text-[var(--color-info)] focus:ring-[var(--color-primary)] transition-colors cursor-pointer"
                            checked={selectedEntities.includes(rule.entity_name)}
                            onChange={() => toggleSelect(rule.entity_name)}
                          />
                        </td>
                        <td className="px-5 py-3.5">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-[var(--color-text)] dark:text-gray-100 text-sm">
                              {rule.label || rule.entity_name}
                            </span>
                            {dirty && (
                              <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300 border border-amber-300 dark:border-amber-700/50 animate-pulse">
                                ● Belum Disimpan
                              </span>
                            )}
                          </div>
                          <div className="flex items-center space-x-2 mt-1">
                            <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-mono font-medium bg-[var(--color-bg-hover)] text-[var(--color-muted)] dark:bg-gray-800 dark:text-gray-400">
                              {rule.entity_name}
                            </span>
                            <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-mono font-medium bg-[var(--color-green-light)] text-[var(--color-success)] dark:bg-emerald-900/30 dark:text-emerald-400 border border-[var(--color-green-light)] dark:border-emerald-900/50">
                              Seq: {rule.current_sequence}
                            </span>
                            <span className="text-[10px] text-[var(--color-muted)]">
                              {rule.period_type === 'monthly' ? 'Bulanan' : 'Master (Tanpa Periode)'}
                            </span>
                          </div>
                        </td>
                        <td className="px-5 py-3.5">
                          <input 
                            className={`w-28 px-3 py-1.5 bg-[var(--color-card)] dark:bg-[#11141d] border ${
                              dirty ? 'border-amber-400 dark:border-amber-500 ring-1 ring-amber-400' : 'border-[var(--color-border)] dark:border-gray-700'
                            } rounded-md text-center font-mono font-bold text-[var(--color-text)] dark:text-gray-200 uppercase focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-all shadow-sm text-sm`}
                            value={rule.prefix}
                            onChange={(e) => handleInputChange(rule.entity_name, 'prefix', e.target.value)}
                            maxLength={6}
                            style={{ textTransform: 'uppercase' }}
                            title="Awalan kode dokumen (maksimal 6 karakter)"
                          />
                        </td>
                        <td className="px-5 py-3.5">
                          <input 
                            type="number"
                            min={3}
                            max={8}
                            className={`w-20 px-3 py-1.5 bg-[var(--color-card)] dark:bg-[#11141d] border ${
                              dirty ? 'border-amber-400 dark:border-amber-500 ring-1 ring-amber-400' : 'border-[var(--color-border)] dark:border-gray-700'
                            } rounded-md text-center font-mono font-medium text-[var(--color-text)] dark:text-gray-200 focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-all shadow-sm text-sm`}
                            value={rule.sequence_padding}
                            onChange={(e) => handleInputChange(rule.entity_name, 'sequence_padding', e.target.value)}
                            title="Panjang padding urutan angka (3 - 8 digit)"
                          />
                        </td>
                        <td className="px-5 py-3.5">
                          <div className="inline-flex items-center px-3 py-1.5 rounded-md bg-[var(--color-blue-light)]/70 dark:bg-indigo-900/20 border border-[var(--color-blue-light)] dark:border-indigo-800/30">
                            <span className="font-mono text-xs font-semibold text-[var(--color-info)] dark:text-indigo-300">
                              {getLivePreview(rule)}
                            </span>
                          </div>
                        </td>
                        <td className="px-5 py-3.5 text-right space-x-2">
                          <Button 
                            size="sm"
                            variant={dirty ? 'primary' : 'secondary'}
                            onClick={() => handleSave(rule.entity_name)}
                            disabled={saving || loading}
                            loading={saving}
                            title={dirty ? 'Simpan perubahan konfigurasi' : 'Konfigurasi belum berubah'}
                          >
                            Simpan
                          </Button>
                          <Button 
                            size="sm"
                            variant="danger"
                            onClick={() => handleReset(rule.entity_name)}
                            disabled={saving || loading}
                            loading={saving}
                            title="Reset urutan nomor kembali ke 0"
                          >
                            Reset
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        ))
      )}
    </div>
  );
};

export default NumberingSettingsTab;
