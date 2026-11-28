import { getLocalDateStr } from '../utils/date';
import { CurrencyInput } from '../components/ui';
/* =======================================================================
 * [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
 * [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Buka Pemilihan COA Liabilitas PB1 pada Jenis & Tarif Pajak]
 * This file is physically locked. Editing will cause Permission Denied.
 * ======================================================================= */
import { useState, useEffect, useMemo, useCallback } from 'react';
import { Card, Button, SearchableSelect } from '../components/ui';
import { GET, PUT, POST, DEL, downloadFile } from '../api/client';
import { getCoaList } from '../api/coa';
import { useToast } from '../context/ToastContext';

const DEFAULT_PAYROLL_COMPONENTS = [
  { key: 'gaji_pokok', label: 'Gaji Pokok' },
  { key: 'tunj_jabatan', label: 'Tunjangan Jabatan' },
  { key: 'tunj_makan', label: 'Tunjangan Makan' },
  { key: 'tunj_transport', label: 'Tunjangan Transportasi' },
  { key: 'lembur', label: 'Upah Lembur' },
  { key: 'tunj_lain', label: 'Tunjangan Lain-lain' },
];
const DEFAULT_PPH_BASE = ['gaji_pokok', 'tunj_jabatan', 'tunj_makan', 'tunj_transport', 'lembur', 'tunj_lain'];
const DEFAULT_BPJS_BASE = ['gaji_pokok'];

const DEFAULT_WORKER_COMPONENTS = [
  { key: 'upah_pokok', label: 'Upah Pokok Harian' },
  { key: 'lembur', label: 'Upah Lembur' },
  { key: 'uang_makan', label: 'Uang Makan Harian' },
  { key: 'uang_transport', label: 'Uang Transport Harian' },
  { key: 'uang_lain', label: 'Uang Lain-lain' },
];
const DEFAULT_PPH_BASE_UPAH = ['upah_pokok', 'lembur', 'uang_makan', 'uang_transport', 'uang_lain'];
const DEFAULT_BPJS_BASE_UPAH = ['upah_pokok'];

export default function DasarPajakPage() {
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [saving, setSaving] = useState(false);
  const [isHQ, setIsHQ] = useState(true);
  const { toast } = useToast();

  const isActionBlocked = !isHQ || saving || loading || !!loadError;

  const [activeTab, setActiveTab] = useState('ptkp'); // 'ptkp', 'jenis', 'rates'
  const [baseDomainTab, setBaseDomainTab] = useState('OFFICE'); // 'OFFICE' | 'WORKER'
  const [taxJenisList, setTaxJenisList] = useState([]);
  const [taxRatesList, setTaxRatesList] = useState([]);
  const [coaList, setCoaList] = useState([]);
  const [terRates, setTerRates] = useState([]);
  const [selectedTerKategori, setSelectedTerKategori] = useState('ALL');
  const [showTerTable, setShowTerTable] = useState(false);
  const [newRate, setNewRate] = useState({ kode: '', nama: '', jenis: '', tarif_bp: '', coa_kode: '', berlaku_mulai: '' });
  const [showInactiveRates, setShowInactiveRates] = useState(false);

  const filteredTerRates = useMemo(() => {
    if (selectedTerKategori === 'ALL') return terRates;
    return terRates.filter(r => r.kategori_ter === selectedTerKategori);
  }, [terRates, selectedTerKategori]);

  const coaOptions = useMemo(() => {
    // Filter kontekstual (Dinamis berdasarkan sifat akuntansi, bukan hardcode nomor):
    // Kita mencari akun Aset (Neraca/D), Liabilitas (Neraca/K), atau Beban (Laba Rugi/D)
    const taxRelevantCoas = coaList.filter(c => {
      const isKasBank = c.category_nama && /kas|bank|cash/i.test(c.category_nama);
      if (isKasBank) return false;

      const isAsset = c.report_type === 'BS' && c.normal_balance === 'D';
      const isLiability = c.report_type === 'BS' && c.normal_balance === 'K' && !/modal|ekuitas|equity/i.test(c.category_nama || '');
      const isExpense = c.report_type === 'PL' && c.normal_balance === 'D';

      return isAsset || isLiability || isExpense;
    });

    return [
      { value: '', label: '-- Kosongkan (Ikut Akun Induk) / Pilih untuk memecah Sub-Ledger --' },
      ...taxRelevantCoas.map(c => ({ 
        value: c.kode, 
        label: `${c.kode_display || c.kode} — ${c.nama}` 
      }))
    ];
  }, [coaList]);

  const withholdingCoaOptions = useMemo(() => [
    { value: '', label: '-- Pilih akun utang pajak (Liabilitas) --' },
    ...coaList
      .filter(c => c.report_type === 'BS' && c.normal_balance === 'K' && !/modal|ekuitas|equity/i.test(c.category_nama || ''))
      .map(c => ({ value: c.kode, label: `${c.kode_display || c.kode} — ${c.nama}` }))
  ], [coaList]);

  const STATUTORY_AMOUNT_PREFIXES = [
    'PPH21_BIAYA_JABATAN_CAP',
    'PPH21_PKP_FLOOR',
    'PPH21_TER_HARIAN_MIN',
    'PPH21_TER_HARIAN_MAX',
    'PPH21_UPAH_BULANAN_MAX',
    'BPJS_KES_CAP',
    'BPJS_TK_JP_CAP',
    'PPH_UMKM_PRIBADI_THRESHOLD',
    'PPH_UMKM_PLAFON_OMZET',
  ];

  const getRateDisplayType = (rateOrCode) => {
    if (typeof rateOrCode === 'object' && rateOrCode?.value_kind) {
      if (rateOrCode.value_kind === 'AMOUNT_SEN') return 'currency';
      if (rateOrCode.value_kind === 'MULTIPLIER_10000') return 'multiplier';
      return 'percent';
    }
    const kode = typeof rateOrCode === 'string' ? rateOrCode : rateOrCode?.kode;
    if (!kode) return 'percent';
    const upperKode = kode.toUpperCase();
    const isAmount = STATUTORY_AMOUNT_PREFIXES.some(
      (prefix) => upperKode === prefix || upperKode.startsWith(prefix + '_') || upperKode.startsWith(prefix + '-')
    );
    if (isAmount) return 'currency';
    if (upperKode === 'PPH21_NON_NPWP_FACTOR' || upperKode.startsWith('PPH21_NON_NPWP_FACTOR_')) return 'multiplier';
    return 'percent';
  };

  // Settings: Tax Base
  const [components, setComponents] = useState([]);
  const [searchComp, setSearchComp] = useState('');
  const [pphBase, setPphBase] = useState([]);
  const [bpjsBase, setBpjsBase] = useState([]);
  const [workerComponents, setWorkerComponents] = useState(DEFAULT_WORKER_COMPONENTS);
  const [pphBaseUpah, setPphBaseUpah] = useState([]);
  const [bpjsBaseUpah, setBpjsBaseUpah] = useState([]);

  // PTKP
  const [ptkpList, setPtkpList] = useState([]);
  
  // Brackets
  const [brackets, setBrackets] = useState([]);

  // Modern ERP Rates Filter & Poka-Yoke State
  const [searchRate, setSearchRate] = useState('');
  const [rateCategoryFilter, setRateCategoryFilter] = useState('ALL');
  const [rateDomainFilter, setRateDomainFilter] = useState('ALL');

  const filteredTaxRates = useMemo(() => {
    return taxRatesList.filter(r => {
      if (!showInactiveRates && !r.is_active) return false;
      const q = searchRate.toLowerCase().trim();
      const matchesSearch = !q || 
        (r.kode && r.kode.toLowerCase().includes(q)) ||
        (r.nama && r.nama.toLowerCase().includes(q)) ||
        (r.jenis && r.jenis.toLowerCase().includes(q)) ||
        (r.coa_kode && r.coa_kode.toLowerCase().includes(q));
      
      const matchesCategory = rateCategoryFilter === 'ALL' || r.jenis === rateCategoryFilter;
      const matchesDomain = rateDomainFilter === 'ALL' || (r.domain || 'COMMERCIAL') === rateDomainFilter;
      return matchesSearch && matchesCategory && matchesDomain;
    });
  }, [taxRatesList, searchRate, rateCategoryFilter, rateDomainFilter, showInactiveRates]);

  const existingRatesForSelectedJenis = useMemo(() => {
    if (!newRate.jenis) return [];
    return taxRatesList.filter(r => r.domain === 'COMMERCIAL' && r.jenis === newRate.jenis && Boolean(r.is_active));
  }, [taxRatesList, newRate.jenis]);

  const isDuplicateKode = useMemo(() => {
    if (!newRate.kode || !newRate.kode.trim()) return false;
    const trimmed = newRate.kode.trim().toUpperCase();
    return taxRatesList.some(r => r.kode && r.kode.toUpperCase() === trimmed && Boolean(r.is_active));
  }, [taxRatesList, newRate.kode]);

  const isReactivableKode = useMemo(() => {
    if (!newRate.kode || !newRate.kode.trim()) return false;
    const trimmed = newRate.kode.trim().toUpperCase();
    return taxRatesList.some(r => r.kode && r.kode.toUpperCase() === trimmed && !r.is_active);
  }, [taxRatesList, newRate.kode]);

  const handleJenisSelectForNewRate = (selectedJenis) => {
    setNewRate(prev => ({
      ...prev,
      jenis: selectedJenis,
      coa_kode: ((selectedJenis === 'PPH' && !prev.kode?.startsWith('PPH21_')) || selectedJenis === 'PB1') ? prev.coa_kode : ''
    }));
  };

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [settingsRes, ptkpRes, bracketsRes, jenisRes, ratesRes, coaRes, terRes] = await Promise.all([
        GET('/settings'),
        GET('/tax-base/ptkp'),
        GET('/tax-base/brackets'),
        GET('/tax/jenis'),
        GET('/tax/rates?include_inactive=true'),
        getCoaList(),
        GET('/tax/ter-rates')
      ]);

      const currentBranch = settingsRes.current_branch_id ? Number(settingsRes.current_branch_id) : 10000;
      const headBranch = settingsRes.head_branch_id ? Number(settingsRes.head_branch_id) : 10000;
      setIsHQ(currentBranch === headBranch);

      const readArraySetting = (raw, fallback) => {
        if (raw === undefined || raw === null || raw === '') return fallback;
        try {
          const parsed = JSON.parse(raw);
          return (Array.isArray(parsed) && parsed.length > 0) ? parsed : fallback;
        } catch {
          return fallback;
        }
      };

      const comp = readArraySetting(settingsRes.payroll_components, DEFAULT_PAYROLL_COMPONENTS);
      const workerComp = readArraySetting(settingsRes.worker_components, DEFAULT_WORKER_COMPONENTS);
      const pph = readArraySetting(settingsRes.dasar_pengenaan_pph, DEFAULT_PPH_BASE);
      const bpjs = readArraySetting(settingsRes.dasar_pengenaan_bpjs, DEFAULT_BPJS_BASE);
      const pphUpah = readArraySetting(settingsRes.dasar_pengenaan_pph_upah, DEFAULT_PPH_BASE_UPAH);
      const bpjsUpah = readArraySetting(settingsRes.dasar_pengenaan_bpjs_upah, DEFAULT_BPJS_BASE_UPAH);

      setComponents(comp);
      setPphBase(pph);
      setBpjsBase(bpjs);
      setWorkerComponents(workerComp);
      setPphBaseUpah(pphUpah);
      setBpjsBaseUpah(bpjsUpah);
      const safePtkp = Array.isArray(ptkpRes) ? ptkpRes : (ptkpRes?.data || []);
      const safeBrackets = Array.isArray(bracketsRes) ? bracketsRes : (bracketsRes?.data || []);
      const safeJenis = Array.isArray(jenisRes) ? jenisRes : (jenisRes?.data || []);
      const safeRates = Array.isArray(ratesRes) ? ratesRes : (ratesRes?.data || []);
      const safeCoa = Array.isArray(coaRes) ? coaRes : (coaRes?.data || []);
      const safeTer = Array.isArray(terRes) ? terRes : (terRes?.data || []);

      setPtkpList(safePtkp);
      setBrackets(safeBrackets);
      setTaxJenisList(safeJenis.map(r => ({
        ...r,
        anchor_1: r.anchor_1 || '',
        anchor_2: r.anchor_2 || ''
      })));
      setTaxRatesList(safeRates);
      setTerRates(safeTer);
      
      // Filter COA for leaves only, similar to Control Panel
      setCoaList(safeCoa.filter(a => a.is_leaf === 1));
      setLoadError(null);

    } catch (err) {
      const msg = err.message || 'Gagal memuat data dasar pajak';
      setLoadError(msg);
      toast(msg, 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    // ARCHIVED: fetchData();
    const timer = window.setTimeout(fetchData, 0);
    return () => window.clearTimeout(timer);
  }, [fetchData]);

  // --- Handlers: Tax Base ---
  const activeComponentsList = baseDomainTab === 'OFFICE' ? components : workerComponents;
  const filteredComponents = useMemo(() => {
    if (!searchComp) return activeComponentsList;
    const lower = searchComp.toLowerCase();
    return activeComponentsList.filter(c => c.label.toLowerCase().includes(lower));
  }, [activeComponentsList, searchComp]);

  const handleBaseToggle = (key, type) => {
    if (isActionBlocked) return;
    if (baseDomainTab === 'OFFICE') {
      if (type === 'pph') {
        setPphBase(prev => prev.includes(key) ? prev.filter(k => k !== key) : [...prev, key]);
      } else {
        setBpjsBase(prev => prev.includes(key) ? prev.filter(k => k !== key) : [...prev, key]);
      }
    } else {
      if (type === 'pph') {
        setPphBaseUpah(prev => prev.includes(key) ? prev.filter(k => k !== key) : [...prev, key]);
      } else {
        setBpjsBaseUpah(prev => prev.includes(key) ? prev.filter(k => k !== key) : [...prev, key]);
      }
    }
  };

  const saveTaxBase = async () => {
    if (isActionBlocked) return;
    if (!pphBase.length || !bpjsBase.length) {
      toast('Validasi Gagal: Resep dasar pengenaan PPh / BPJS kantor tidak boleh kosong. Minimal 1 komponen pokok wajib dipilih.', 'error');
      return;
    }
    if (!pphBaseUpah.length || !bpjsBaseUpah.length) {
      toast('Validasi Gagal: Resep dasar pengenaan PPh / BPJS upah lapangan tidak boleh kosong. Minimal 1 komponen pokok wajib dipilih.', 'error');
      return;
    }
    setSaving(true);
    try {
      await PUT('/settings', {
        data: {
          dasar_pengenaan_pph: JSON.stringify(pphBase),
          dasar_pengenaan_bpjs: JSON.stringify(bpjsBase),
          dasar_pengenaan_pph_upah: JSON.stringify(pphBaseUpah),
          dasar_pengenaan_bpjs_upah: JSON.stringify(bpjsBaseUpah)
        }
      });
      toast('Resep Dasar Pengenaan (Kantor & Lapangan) berhasil disimpan', 'success');
    } catch (err) {
      toast(err.message || 'Gagal menyimpan dasar pengenaan', 'error');
    } finally {
      setSaving(false);
    }
  };

  // --- Handlers: PTKP ---
  const handlePtkpChange = (index, field, value) => {
    if (isActionBlocked) return;
    const updated = [...ptkpList];
    updated[index][field] = value;
    setPtkpList(updated);
  };

  const saveAllPtkp = async () => {
    if (isActionBlocked) return;
    if (!ptkpList.length) {
      toast('Validasi Gagal: Daftar PTKP tidak boleh kosong atau gagal dimuat.', 'error');
      return;
    }
    setSaving(true);
    try {
      await PUT('/tax-base/ptkp/batch', ptkpList);
      toast('Seluruh Master PTKP berhasil disimpan', 'success');
    } catch (err) {
      toast(err.message || 'Gagal menyimpan PTKP', 'error');
    } finally {
      setSaving(false);
    }
  };

  // --- Handlers: Brackets ---
  const handleBracketChange = (index, field, value) => {
    if (isActionBlocked) return;
    const updated = [...brackets];
    
    if (field === 'max_amount') {
      updated[index][field] = value;
      // Contiguous brackets logic: next tier's min_amount must equal this tier's max_amount
      if (index + 1 < updated.length) {
        updated[index + 1]['min_amount'] = value;
      }
    } else {
      updated[index][field] = value;
    }
    
    setBrackets(updated);
  };

  const saveAllBrackets = async () => {
    if (isActionBlocked) return;
    if (!brackets.length) {
      toast('Validasi Gagal: Daftar tarif progresif tidak boleh kosong atau gagal dimuat.', 'error');
      return;
    }
    setSaving(true);
    try {
      await PUT('/tax-base/brackets/batch', brackets);
      toast('Seluruh Tarif Progresif berhasil disimpan', 'success');
    } catch (err) {
      toast(err.message || 'Gagal menyimpan tarif progresif', 'error');
    } finally {
      setSaving(false);
    }
  };

  // --- Handlers: Jenis Pajak ---
  const handleJenisChange = (idx, field, val) => {
    if (isActionBlocked) return;
    const updated = [...taxJenisList];
    updated[idx] = { ...updated[idx], [field]: val };
    setTaxJenisList(updated);
  };

  const handleSaveJenis = async (row) => {
    if (isActionBlocked) return;
    setSaving(true);
    try {
      await PUT(`/tax/jenis/${row.kode}`, {
        kode: row.kode,
        label: row.label,
        requires_pkp: Boolean(row.requires_pkp),
        default_coa_kode: row.default_coa_kode || null,
        anchor_1: row.anchor_1 || null,
        anchor_2: row.anchor_2 || null
      });
      toast(`Jenis pajak ${row.kode} berhasil disimpan`, 'success');
      await fetchData();
    } catch (err) {
      toast(err.message || 'Gagal menyimpan jenis pajak', 'error');
    } finally {
      setSaving(false);
    }
  };

  // --- Handlers: Tarif Pajak ---
  const handleRateChange = (id, field, val) => {
    if (isActionBlocked) return;
    setTaxRatesList(current => current.map(rate => (
      rate.id === id ? { ...rate, [field]: val } : rate
    )));
  };

  const handleSaveRate = async (row) => {
    if (isActionBlocked) return;
    setSaving(true);
    try {
      await PUT(`/tax/rates/${row.id}`, {
        kode: row.kode,
        nama: row.nama,
        jenis: row.jenis,
        tarif_bp: parseInt(row.tarif_bp || 0, 10),
        coa_kode: row.coa_kode || null,
        berlaku_mulai: row.berlaku_mulai || getLocalDateStr()
      });
      toast(`Tarif ${row.kode} berhasil disimpan`, 'success');
      await fetchData();
    } catch (err) {
      toast(err.message || 'Gagal menyimpan tarif pajak', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteRate = async (row) => {
    if (isActionBlocked) return;
    if (!window.confirm(`Yakin ingin menonaktifkan tarif pajak '${row.kode}' (${row.nama})?`)) {
      return;
    }
    setSaving(true);
    try {
      await DEL(`/tax/rates/${row.id}`);
      toast(`Tarif ${row.kode} berhasil dinonaktifkan`, 'success');
      await fetchData();
    } catch (err) {
      toast(err.message || 'Gagal menonaktifkan tarif pajak', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleReactivateRate = async (row) => {
    if (isActionBlocked) return;
    setSaving(true);
    try {
      if (row.id) {
        await POST(`/tax/rates/${row.id}/reactivate`);
      } else {
        await POST('/tax/rates', {
          kode: row.kode,
          nama: row.nama,
          jenis: row.jenis,
          tarif_bp: parseInt(row.tarif_bp || 0, 10),
          coa_kode: row.coa_kode || null,
          berlaku_mulai: row.berlaku_mulai || getLocalDateStr()
        });
      }
      toast(`Tarif ${row.kode} berhasil diaktifkan kembali`, 'success');
      await fetchData();
    } catch (err) {
      toast(err.message || 'Gagal mengaktifkan kembali tarif pajak', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleCreateRate = async (e) => {
    e.preventDefault();
    if (isActionBlocked) return;
    if (!newRate.kode || !newRate.nama || !newRate.jenis) {
      toast('Kode, nama, dan jenis wajib diisi', 'error');
      return;
    }
    setSaving(true);
    try {
      await POST('/tax/rates', {
        kode: newRate.kode,
        nama: newRate.nama,
        jenis: newRate.jenis,
        tarif_bp: parseInt(newRate.tarif_bp || 0, 10),
        coa_kode: newRate.coa_kode || null,
        berlaku_mulai: newRate.berlaku_mulai || getLocalDateStr()
      });
      toast(`Tarif ${newRate.kode} berhasil disimpan`, 'success');
      setNewRate({ kode: '', nama: '', jenis: '', tarif_bp: '', coa_kode: '', berlaku_mulai: '' });
      await fetchData();
    } catch (err) {
      toast(err.message || 'Gagal menambah tarif pajak', 'error');
    } finally {
      setSaving(false);
    }
  };

  // --- Helpers ---
  const formatCurrency = (val) => {
    return new Intl.NumberFormat('id-ID').format(val);
  };

  if (loading && !taxRatesList.length && !ptkpList.length && !components.length) {
    return <div className="p-4">Memuat data...</div>;
  }

  return (
    <div className="space-y-4 p-4">
      <h2 className="text-xl font-semibold mb-4">Dasar Perpajakan & Tarif (TAX-01)</h2>

      {!isHQ && (
        <div className="p-3 bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_40%,transparent)] rounded-md text-xs text-[var(--color-warning)] font-semibold flex items-center gap-2">
          <span>⚠️ Mode Tinjau Cabang: Master Dasar Perpajakan (TAX-01) hanya dapat diubah oleh Kantor Pusat. Halaman ini beroperasi dalam mode baca (read-only).</span>
        </div>
      )}

      {loadError && (
        <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-300 dark:border-red-800 rounded-md text-xs text-red-700 dark:text-red-400 font-semibold flex items-center justify-between">
          <span>⚠️ Gagal memuat sebagian master data: {loadError}</span>
          <Button size="sm" variant="outline" onClick={fetchData} disabled={loading} loading={loading}>Muat Ulang</Button>
        </div>
      )}

      <div className="flex gap-2 border-b pb-2">
        <Button
          variant={activeTab === 'ptkp' ? 'primary' : 'outline'}
          onClick={() => setActiveTab('ptkp')}
        >
          PTKP & Progresif (PPh 21)
        </Button>
        <Button
          variant={activeTab === 'jenis' ? 'primary' : 'outline'}
          onClick={() => setActiveTab('jenis')}
        >
          Jenis Pajak (PKP & COA)
        </Button>
        <Button
          variant={activeTab === 'rates' ? 'primary' : 'outline'}
          onClick={() => setActiveTab('rates')}
        >
          Tarif Pajak (Rates)
        </Button>
      </div>

      {activeTab === 'ptkp' && (
        <div className="space-y-4">
          {/* 1. Dasar Pengenaan */}
          <Card>
            <div style={{ marginBottom: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>🧬 Dasar Pengenaan (Tax Base)</h3>
                <p style={{ fontSize: '12px', color: 'var(--color-muted)', marginTop: '4px' }}>
                  Tentukan komponen gaji/upah mana saja yang menjadi dasar perhitungan PPh 21 dan BPJS (Kes & TK).
                </p>
              </div>
              <div>
                <input 
                  type="text" 
                  className="input-field" 
                  placeholder="🔍 Cari komponen..." 
                  value={searchComp}
                  onChange={(e) => setSearchComp(e.target.value)}
                  style={{ width: '250px' }}
                />
              </div>
            </div>

            {/* Domain Switcher */}
            <div className="mb-4 inline-flex rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-1">
              <button
                type="button"
                onClick={() => setBaseDomainTab('OFFICE')}
                className={`px-3 py-1.5 text-xs font-semibold rounded ${baseDomainTab === 'OFFICE' ? 'bg-[var(--color-primary)] text-white' : 'text-[var(--color-text)] hover:bg-[var(--color-bg-hover)]'}`}
              >
                👔 Gaji Karyawan Kantor
              </button>
              <button
                type="button"
                onClick={() => setBaseDomainTab('WORKER')}
                className={`px-3 py-1.5 text-xs font-semibold rounded ${baseDomainTab === 'WORKER' ? 'bg-[var(--color-primary)] text-white' : 'text-[var(--color-text)] hover:bg-[var(--color-bg-hover)]'}`}
              >
                👷 Upah Pekerja Lapangan / Borongan
              </button>
            </div>
            
            <div className="overflow-x-auto" style={{ maxHeight: '400px' }}>
              <table className="w-full text-sm text-left">
                <thead className="bg-[var(--color-bg-hover)] border-b" style={{ position: 'sticky', top: 0, zIndex: 1 }}>
                  <tr>
                    <th className="px-4 py-2 font-medium">{baseDomainTab === 'OFFICE' ? 'Komponen Gaji Karyawan' : 'Komponen Upah Lapangan'}</th>
                    <th className="px-4 py-2 font-medium text-center">Dasar PPh 21</th>
                    <th className="px-4 py-2 font-medium text-center">Dasar BPJS (Kes & TK)</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredComponents.map(c => {
                    const isPphChecked = baseDomainTab === 'OFFICE' ? pphBase.includes(c.key) : pphBaseUpah.includes(c.key);
                    const isBpjsChecked = baseDomainTab === 'OFFICE' ? bpjsBase.includes(c.key) : bpjsBaseUpah.includes(c.key);
                    return (
                      <tr key={c.key} className="border-b hover:bg-[var(--color-bg-hover)]">
                        <td className="px-4 py-2 font-medium">{c.label}</td>
                        <td className="px-4 py-2 text-center">
                          <input 
                            type="checkbox" 
                            disabled={isActionBlocked}
                            checked={isPphChecked}
                            onChange={() => handleBaseToggle(c.key, 'pph')}
                            style={{ cursor: isActionBlocked ? 'not-allowed' : 'pointer', width: '16px', height: '16px' }}
                          />
                        </td>
                        <td className="px-4 py-2 text-center">
                          <input 
                            type="checkbox" 
                            disabled={isActionBlocked}
                            checked={isBpjsChecked}
                            onChange={() => handleBaseToggle(c.key, 'bpjs')}
                            style={{ cursor: isActionBlocked ? 'not-allowed' : 'pointer', width: '16px', height: '16px' }}
                          />
                        </td>
                      </tr>
                    );
                  })}
                  {filteredComponents.length === 0 && (
                    <tr><td colSpan="3" className="px-4 py-2 text-center text-[var(--color-muted)]">Pencarian tidak menemukan komponen.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
            <div className="mt-4 border-t pt-4 text-right">
              <Button variant="primary" onClick={saveTaxBase} disabled={isActionBlocked} loading={saving}>
                {saving ? 'Menyimpan...' : '💾 Simpan Resep Pajak'}
              </Button>
            </div>
          </Card>

          {/* 2. Master PTKP */}
          <Card>
            <div style={{ marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>🏛️ Master PTKP Nasional</h3>
              <p style={{ fontSize: '12px', color: 'var(--color-muted)', marginTop: '4px' }}>
                Referensi Penghasilan Tidak Kena Pajak sesuai regulasi DJP.
              </p>
            </div>
            
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-[var(--color-bg-hover)] border-b">
                  <tr>
                    <th className="px-4 py-2 font-medium" style={{ width: '15%' }}>Kode</th>
                    <th className="px-4 py-2 font-medium" style={{ width: '38%' }}>Label (Keterangan)</th>
                    <th className="px-4 py-2 font-medium text-right" style={{ width: '32%' }}>Nominal / Tahun (Rp)</th>
                    <th className="px-4 py-2 font-medium text-center" style={{ width: '15%' }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {ptkpList.map((row, idx) => (
                    <tr key={row.kode} className="border-b">
                      <td className="px-4 py-2 font-semibold">{row.kode}</td>
                      <td className="px-4 py-2">
                        <input 
                          type="text" 
                          className="input-field w-full"
                          disabled={isActionBlocked}
                          value={row.label}
                          onChange={(e) => handlePtkpChange(idx, 'label', e.target.value)}
                        />
                      </td>
                      <td className="px-4 py-2 text-right">
                        <div style={{ position: 'relative' }}>
                          <span style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-muted)' }}>Rp</span>
                          <input 
                            type="text" 
                            className="input-field w-full"
                            disabled={isActionBlocked}
                            style={{ paddingLeft: '35px', textAlign: 'right' }}
                            value={formatCurrency(row.amount / 100)}
                            onChange={(e) => {
                              const rawVal = e.target.value.replace(/\D/g, '');
                              const numVal = parseInt(rawVal || '0', 10);
                              handlePtkpChange(idx, 'amount', numVal * 100);
                            }}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-2 text-center">
                        <label className="inline-flex items-center gap-1.5 cursor-pointer select-none">
                          <input 
                            type="checkbox" 
                            disabled={isActionBlocked}
                            checked={row.is_active === 1 || row.is_active === true}
                            onChange={(e) => handlePtkpChange(idx, 'is_active', e.target.checked ? 1 : 0)}
                            style={{ cursor: isActionBlocked ? 'not-allowed' : 'pointer', width: '16px', height: '16px' }}
                          />
                          <span className={`text-xs font-medium ${(row.is_active === 1 || row.is_active === true) ? 'text-[var(--color-success)]' : 'text-[var(--color-muted)]'}`}>
                            {(row.is_active === 1 || row.is_active === true) ? 'Aktif' : 'Nonaktif'}
                          </span>
                        </label>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="mt-4 border-t pt-4 text-right">
              <Button variant="primary" onClick={saveAllPtkp} disabled={isActionBlocked || !ptkpList.length} loading={saving}>
                {saving ? 'Menyimpan...' : '💾 Simpan Semua PTKP'}
              </Button>
            </div>
          </Card>

          {/* 3. Tax Brackets */}
          <Card>
            <div style={{ marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>📈 Tarif Progresif PPh 21</h3>
              <p style={{ fontSize: '12px', color: 'var(--color-muted)', marginTop: '4px' }}>
                Batas bawah dan atas (dalam Rupiah) serta persentase tarif pajak secara berkesinambungan. Batas bawah terkunci otomatis dari batas atas tier sebelumnya.
              </p>
            </div>
            
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-[var(--color-bg-hover)] border-b">
                  <tr>
                    <th className="px-4 py-2 font-medium">Tier</th>
                    <th className="px-4 py-2 font-medium text-right" style={{ width: '30%' }}>Batas Bawah (Rp)</th>
                    <th className="px-4 py-2 font-medium text-right" style={{ width: '30%' }}>Batas Atas (Rp)</th>
                    <th className="px-4 py-2 font-medium text-right" style={{ width: '20%' }}>Tarif (%)</th>
                  </tr>
                </thead>
                <tbody>
                  {brackets.map((row, idx) => (
                    <tr key={row.tier} className="border-b">
                      <td className="px-4 py-2 font-semibold">Lapis {row.tier}</td>
                      <td className="px-4 py-2">
                        <input 
                          type="text" 
                          className="input-field w-full text-right bg-[var(--color-bg-hover)]"
                          value={formatCurrency(row.min_amount / 100)}
                          readOnly
                          title="Batas bawah terkunci otomatis secara kontinyu dari tier sebelumnya"
                          style={{ color: 'var(--color-muted)' }}
                        />
                      </td>
                      <td className="px-4 py-2">
                        {row.tier === 5 || row.max_amount === 0 ? (
                          <input 
                            type="text" 
                            className="input-field w-full text-right bg-[var(--color-bg-hover)]"
                            value="Tak Terhingga (Tanpa Batas Atas)"
                            readOnly
                            title="Lapis tertinggi tidak memiliki batas atas"
                            style={{ color: 'var(--color-muted)', fontStyle: 'italic' }}
                          />
                        ) : (
                          <input 
                            type="text" 
                            className="input-field w-full text-right"
                            disabled={isActionBlocked}
                            value={formatCurrency(row.max_amount / 100)}
                            onChange={(e) => {
                              const rawVal = e.target.value.replace(/\D/g, '');
                              const numVal = parseInt(rawVal || '0', 10);
                              handleBracketChange(idx, 'max_amount', numVal * 100);
                            }}
                          />
                        )}
                      </td>
                      <td className="px-4 py-2 text-right">
                         <div style={{ position: 'relative' }}>
                          <CurrencyInput 
                            allowDecimal={true}
                            step="0.1"
                            min="0"
                            disabled={isActionBlocked}
                            className="input-field w-full text-right"
                            style={{ paddingRight: '25px' }}
                            value={(row.rate_bp || 0) / 100}
                            onChange={(e) => handleBracketChange(idx, 'rate_bp', Math.round((parseFloat(e.target.value) || 0) * 100))}
                          />
                          <span style={{ position: 'absolute', right: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-muted)' }}>%</span>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="mt-4 border-t pt-4 text-right">
              <Button variant="primary" onClick={saveAllBrackets} disabled={isActionBlocked || !brackets.length} loading={saving}>
                {saving ? 'Menyimpan...' : '💾 Simpan Tarif Progresif'}
              </Button>
            </div>
          </Card>

          {/* 4. Master TER PP 58/2023 Info & Export */}
          <Card>
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>📊 Tarif Efektif Rata-Rata (TER PP 58/2023)</h3>
                <p style={{ fontSize: '12px', color: 'var(--color-muted)', marginTop: '4px' }}>
                  127 tingkat referensi nasional TER Kategori A, B, C (Bulanan & Harian) sesuai PP 58/2023 untuk pemotongan PPh 21 masa kerja pegawai.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant={showTerTable ? 'secondary' : 'primary'}
                  size="sm"
                  onClick={() => setShowTerTable(!showTerTable)}
                >
                  {showTerTable ? '▲ Tutup Tabel TER' : '👁️ Buka Tabel 127 Tarif TER'}
                </Button>
                <Button 
                  variant="outline"
                  size="sm"
                  onClick={async () => {
                    try {
                      await downloadFile('/import/export-ter', 'export_tarif_ter.xlsx');
                      toast('File Excel TER PP 58/2023 berhasil diunduh', 'success');
                    } catch (err) {
                      toast(err.message || 'Gagal mengunduh file Excel TER', 'error');
                    }
                  }}
                >
                  📥 Unduh Excel
                </Button>
              </div>
            </div>

        {showTerTable && (
          <div className="mt-4 pt-4 border-t border-[var(--color-border)]">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-1">
                {['ALL', 'A', 'B', 'C', 'HARIAN'].map(kat => (
                  <Button
                    key={kat}
                    variant={selectedTerKategori === kat ? 'primary' : 'outline'}
                    size="sm"
                    onClick={() => setSelectedTerKategori(kat)}
                  >
                    {kat === 'ALL' ? 'Semua (127)' : kat === 'HARIAN' ? 'Harian' : `Kategori ${kat}`}
                  </Button>
                ))}
              </div>
              <span className="text-xs text-[var(--color-muted)] font-mono">
                Menampilkan {filteredTerRates.length} tarif
              </span>
            </div>

            <div className="overflow-x-auto max-h-[350px] overflow-y-auto border rounded-md" style={{ borderColor: 'var(--border)' }}>
              <table className="w-full text-xs text-left border-collapse">
                <thead className="bg-[var(--color-bg-hover)] border-b sticky top-0 z-10" style={{ borderColor: 'var(--border)' }}>
                  <tr>
                    <th className="py-2 px-3 font-medium">Kode TER</th>
                    <th className="py-2 px-3 font-medium text-center">Kategori</th>
                    <th className="py-2 px-3 font-medium text-center">Frekuensi</th>
                    <th className="py-2 px-3 font-medium text-right">Batas Bawah (Rp)</th>
                    <th className="py-2 px-3 font-medium text-right">Batas Atas (Rp)</th>
                    <th className="py-2 px-3 font-medium text-right">Tarif Efektif (%)</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredTerRates.length === 0 ? (
                    <tr>
                      <td colSpan="6" className="py-4 text-center text-[var(--color-muted)]">Tidak ada data TER</td>
                    </tr>
                  ) : (
                    filteredTerRates.map((r, idx) => (
                      <tr key={r.kode_ter || idx} className="border-b hover:bg-[var(--color-bg-hover)]" style={{ borderColor: 'var(--border)' }}>
                        <td className="py-1.5 px-3 font-mono font-semibold">{r.kode_ter}</td>
                        <td className="py-1.5 px-3 text-center">
                          <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-[var(--color-blue-light)] text-[var(--color-info)]">
                            {r.kategori_ter}
                          </span>
                        </td>
                        <td className="py-1.5 px-3 text-center">{r.tipe_frekuensi}</td>
                        <td className="py-1.5 px-3 text-right font-mono">Rp {formatCurrency(Math.floor((r.min_bruto_sen || 0) / 100))}</td>
                        <td className="py-1.5 px-3 text-right font-mono">
                          {r.max_bruto_sen > 0 ? `Rp ${formatCurrency(Math.floor(r.max_bruto_sen / 100))}` : 'Tak Terhingga'}
                        </td>
                        <td className="py-1.5 px-3 text-right font-mono font-bold text-[var(--color-info)]">
                          {(r.rate_bp || 0) / 100}%
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Card>
        </div>
      )}

      {activeTab === 'jenis' && (
        <Card>
          <div className="mb-4">
            <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>🏷️ Pengaturan Jenis Pajak (PKP & Akun Default)</h3>
            <p style={{ fontSize: '12px', color: 'var(--color-muted)', marginTop: '4px' }}>
              Daftar klasifikasi jenis pajak dan prasyarat Pengusaha Kena Pajak (PKP).
            </p>
          </div>

          <div className="mb-4 p-3 bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded-md text-xs text-[var(--color-text)] flex items-start gap-2">
            <span className="font-bold text-[var(--color-blue)]">ℹ️ Catatan Akuntansi:</span>
            <span>
              Akun standar untuk PPN Masukan (Pembelian) dan PPN Keluaran (Penjualan) dikelola secara terpusat di menu <strong>Pengaturan Akuntansi</strong>.
              Akun penampung utang pemotongan (Withholding PPh 23, 4(2), dll.) disetel pada masing-masing baris tarif di tab <strong>Daftar Tarif Pajak</strong>.
            </span>
          </div>

          <div className="overflow-x-auto mb-6">
            <table className="w-full text-sm text-left border-collapse">
              <thead>
                <tr className="border-b" style={{ borderColor: 'var(--border)' }}>
                  <th className="py-2 px-3">Kode</th>
                  <th className="py-2 px-3">Label / Nama Jenis</th>
                  <th className="py-2 px-3 text-center">Prasyarat PKP</th>
                  <th className="py-2 px-3">Default Akun Buku Besar (COA)</th>
                  <th className="py-2 px-3 text-right">Aksi</th>
                </tr>
              </thead>
              <tbody>
                {taxJenisList.length === 0 ? (
                  <tr>
                    <td colSpan="5" className="text-center py-4 text-[var(--color-muted)]">Belum ada data jenis pajak</td>
                  </tr>
                ) : (
                  taxJenisList.map((row, idx) => (
                    <tr key={row.kode || idx} className="border-b" style={{ borderColor: 'var(--border)' }}>
                      <td className="py-2 px-3 font-mono font-bold">{row.kode}</td>
                      <td className="py-2 px-3">
                        <input
                          type="text"
                          className="input-field w-full"
                          disabled={isActionBlocked}
                          value={row.label || ''}
                          onChange={(e) => handleJenisChange(idx, 'label', e.target.value)}
                        />
                      </td>
                      <td className="py-2 px-3 text-center">
                        <label className="inline-flex items-center cursor-pointer">
                          <input
                            type="checkbox"
                            className="mr-2"
                            disabled={isActionBlocked}
                            checked={Boolean(row.requires_pkp)}
                            onChange={(e) => handleJenisChange(idx, 'requires_pkp', e.target.checked)}
                          />
                          <span className="text-xs font-semibold">{row.requires_pkp ? 'Wajib PKP' : 'Opsional'}</span>
                        </label>
                      </td>
                      <td className="py-2 px-3">
                        {row.kode === 'PPN' || row.kode === 'BPJS' ? (
                          <span className="text-xs text-[var(--color-muted)] italic">
                            {row.kode === 'PPN'
                              ? 'Terkonfigurasi terpusat di Pengaturan Akuntansi (Akun PPN Masukan/Keluaran)'
                              : 'Dikelola terpusat oleh modul Payroll & Pengaturan Akuntansi'}
                          </span>
                        ) : (
                          <SearchableSelect
                            options={row.kode === 'PB1' || row.kode === 'PPH' ? withholdingCoaOptions : coaOptions}
                            disabled={isActionBlocked}
                            value={row.default_coa_kode || ''}
                            onChange={(val) => handleJenisChange(idx, 'default_coa_kode', val)}
                            placeholder={row.kode === 'PB1' ? 'Pilih COA utang PB1...' : 'Pilih COA default...'}
                          />
                        )}
                      </td>
                      <td className="py-2 px-3 text-right">
                        <Button
                          variant="primary"
                          onClick={() => handleSaveJenis(row)}
                          disabled={isActionBlocked}
                          loading={saving}
                        >
                          Simpan
                        </Button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {activeTab === 'rates' && (
        <Card>
          <div className="mb-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div>
              <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>Tarif Pajak dan Parameter Payroll</h3>
              <p style={{ fontSize: '12px', color: 'var(--color-muted)', marginTop: '4px' }}>
                Domain komersial dipakai invoice AP/AR. Parameter payroll ditampilkan terpisah dan hanya dapat diubah melalui konfigurasi payroll.
              </p>
            </div>
            <div className="text-xs text-[var(--color-muted)] bg-[var(--color-bg-hover)] px-3 py-1.5 rounded border font-mono">
              Total Tarif: <strong>{taxRatesList.length}</strong> | Filtered: <strong>{filteredTaxRates.length}</strong>
            </div>
          </div>

          <div className="mb-3 inline-flex rounded-md border border-[var(--color-border)] bg-[var(--color-card)] p-1" aria-label="Pilih domain tarif">
            {[
              { value: 'ALL', label: 'Semua Tarif & Parameter' },
              { value: 'COMMERCIAL', label: 'Pajak Komersial' },
              { value: 'PAYROLL', label: 'Payroll dan BPJS' }
            ].map(option => (
              <button
                key={option.value}
                type="button"
                onClick={() => { setRateDomainFilter(option.value); setRateCategoryFilter('ALL'); }}
                className={`px-3 py-1.5 text-xs font-semibold rounded ${rateDomainFilter === option.value ? 'bg-[var(--color-primary)] text-white' : 'text-[var(--color-text)] hover:bg-[var(--color-bg-hover)]'}`}
              >
                {option.label}
              </button>
            ))}
          </div>

          <div className="mb-4 p-3 bg-[var(--color-bg-hover)] rounded-lg border flex flex-col md:flex-row gap-3 items-center justify-between">
            <div className="w-full md:w-1/3">
              <input
                type="text"
                className="input-field w-full"
                placeholder="Cari tarif, kode, jenis, atau COA..."
                value={searchRate}
                onChange={(e) => setSearchRate(e.target.value)}
              />
            </div>
            <div className="flex flex-wrap gap-1.5 w-full md:w-auto items-center">
              <span className="text-xs font-semibold text-[var(--color-muted)] mr-1">Filter Jenis:</span>
              <button
                type="button"
                onClick={() => setRateCategoryFilter('ALL')}
                className={`px-2.5 py-1 text-xs rounded-full font-medium transition-colors ${
                  rateCategoryFilter === 'ALL'
                    ? 'bg-[var(--color-primary)] text-white'
                    : 'bg-[var(--color-card)] border text-[var(--color-text)] hover:bg-[var(--color-bg-hover)]'
                }`}
              >
                Semua ({taxRatesList.filter(r => (rateDomainFilter === 'ALL' || (r.domain || 'COMMERCIAL') === rateDomainFilter) && (showInactiveRates || r.is_active)).length})
              </button>
              {taxJenisList.map(j => {
                const count = taxRatesList.filter(r => r.jenis === j.kode && (rateDomainFilter === 'ALL' || (r.domain || 'COMMERCIAL') === rateDomainFilter) && (showInactiveRates || r.is_active)).length;
                if (count === 0) return null;
                return (
                  <button
                    key={j.kode}
                    type="button"
                    onClick={() => setRateCategoryFilter(j.kode)}
                    className={`px-2.5 py-1 text-xs rounded-full font-medium transition-colors ${
                      rateCategoryFilter === j.kode
                        ? 'bg-[var(--color-primary)] text-white'
                        : 'bg-[var(--color-card)] border text-[var(--color-text)] hover:bg-[var(--color-bg-hover)]'
                    }`}
                  >
                    {j.kode} ({count})
                  </button>
                );
              })}
              <label className="flex items-center gap-1.5 text-xs text-[var(--color-muted)] ml-3 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={showInactiveRates}
                  onChange={(e) => setShowInactiveRates(e.target.checked)}
                  style={{ width: '15px', height: '15px' }}
                />
                <span>Tampilkan Tarif Nonaktif</span>
              </label>
            </div>
          </div>

          <div
            role="alert"
            className="mb-4 flex items-start gap-3 rounded-lg border border-[color-mix(in_srgb,var(--color-warning)_40%,transparent)] bg-[var(--color-amber-light)] px-4 py-3 text-sm text-[var(--color-warning)]"
          >
            <span aria-hidden="true" className="mt-0.5 font-semibold">Info</span>
            <p className="m-0 leading-5">
              {rateDomainFilter === 'COMMERCIAL' ? (
                <><strong>Pajak komersial:</strong> tarif ini tersedia pada invoice pembelian dan penjualan. PPN memakai akun dari Pengaturan Akuntansi; PPh pembelian memakai akun utang pada setiap tarif.</>
              ) : rateDomainFilter === 'PAYROLL' ? (
                <><strong>Parameter payroll:</strong> nilai berikut dibaca mesin payroll/BPJS. Kantor Pusat dapat memperbarui tarif/cap statutori atau mendaftarkan versi berlaku masa depan (SCD Type 2).</>
              ) : (
                <><strong>Semua tarif & parameter:</strong> menampilkan seluruh kebijakan pajak komersial dan parameter statutori payroll yang aktif di sistem.</>
              )}
            </p>
          </div>

          <div className="overflow-x-auto mb-6">
            <table className="w-full text-sm text-left border-collapse">
              <thead>
                <tr className="border-b" style={{ borderColor: 'var(--border)' }}>
                  <th className="py-2 px-3">Kode</th>
                  <th className="py-2 px-3">Nama Tarif</th>
                  <th className="py-2 px-3">Jenis</th>
                  <th className="py-2 px-3 text-right">Nilai / Tarif</th>
                  <th className="py-2 px-3">COA Kode</th>
                  <th className="py-2 px-3">Berlaku Mulai</th>
                  <th className="py-2 px-3 text-right">Aksi</th>
                </tr>
              </thead>
              <tbody>
                {filteredTaxRates.length === 0 ? (
                  <tr>
                    <td colSpan="7" className="text-center py-6 text-[var(--color-muted)]">
                      {taxRatesList.length === 0 ? 'Belum ada tarif pajak' : 'Tidak ada tarif pajak yang cocok dengan filter'}
                    </td>
                  </tr>
                ) : (
                  filteredTaxRates.map((row) => (
                    <tr key={row.id} className="border-b hover:bg-[var(--color-bg-hover)]" style={{ borderColor: 'var(--border)' }}>
                      <td className="py-2 px-3 font-mono font-bold text-[var(--color-info)]">
                        <div className="flex items-center gap-1.5">
                          <span className={!row.is_active ? 'line-through opacity-60' : ''}>{row.kode}</span>
                          {!row.is_active && (
                            <span className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--color-red-light)] text-[var(--color-error)] font-normal">
                              Nonaktif
                            </span>
                          )}
                          {Boolean(row.is_active) && row.is_locked && row.domain === 'COMMERCIAL' && (
                            <span 
                              className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--color-amber-light)] text-[var(--color-warning)] font-normal" 
                              title={`Terkunci audit: sudah dipakai oleh ${row.ref_count || 1} transaksi faktur`}
                            >
                              🔒 {row.ref_count || 1} ref
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="py-2 px-3">
                        <input
                          type="text"
                          className="input-field w-full"
                          value={row.nama || ''}
                          disabled={isActionBlocked || (!row.is_statutory && row.is_system)}
                          onChange={(e) => handleRateChange(row.id, 'nama', e.target.value)}
                          title={row.is_locked ? "Tarif aktif memiliki referensi transaksi: nilai % dan COA dikunci, namun nama keterangan dapat disesuaikan." : ""}
                        />
                      </td>
                      <td className="py-2 px-3">
                        <select
                          className="input-field w-full"
                          value={row.jenis || ''}
                          disabled
                          aria-label={`Jenis ${row.kode} dikunci`}
                        >
                          <option value="">-- Pilih --</option>
                          {taxJenisList.map(j => (
                            <option key={j.kode} value={j.kode}>{j.kode} — {j.label}</option>
                          ))}
                        </select>
                      </td>
                      <td className="py-2 px-3 text-right">
                        {getRateDisplayType(row) === 'currency' ? (
                          <div style={{ position: 'relative' }}>
                            <span style={{ position: 'absolute', left: '8px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-muted)', fontSize: '11px' }}>Rp</span>
                            <input
                              type="text"
                              className="input-field text-right w-32"
                              disabled={isActionBlocked || row.is_locked || (!row.is_statutory && row.is_system)}
                              style={{ paddingLeft: '30px' }}
                              value={row.tarif_bp !== '' && row.tarif_bp !== null && row.tarif_bp !== undefined ? formatCurrency(Math.floor(Number(row.tarif_bp) / 100)) : ''}
                              onChange={(e) => {
                                const rawVal = e.target.value.replace(/\D/g, '');
                                handleRateChange(row.id, 'tarif_bp', rawVal !== '' ? parseInt(rawVal, 10) * 100 : '');
                              }}
                            />
                          </div>
                        ) : getRateDisplayType(row) === 'multiplier' ? (
                          <div style={{ position: 'relative' }}>
                            <CurrencyInput
                              allowDecimal={true}
                              step="0.01"
                              min="0"
                              className="input-field text-right w-24"
                              disabled={isActionBlocked || row.is_locked || (!row.is_statutory && row.is_system)}
                              style={{ paddingRight: '20px' }}
                              value={row.tarif_bp !== '' && row.tarif_bp !== null && row.tarif_bp !== undefined ? Number(row.tarif_bp) / 10000 : ''}
                              onChange={(e) => handleRateChange(row.id, 'tarif_bp', e.target.value !== '' ? Math.round((parseFloat(e.target.value) || 0) * 10000) : '')}
                            />
                            <span style={{ position: 'absolute', right: '8px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-muted)', fontSize: '11px' }}>x</span>
                          </div>
                        ) : (
                          <div style={{ position: 'relative' }}>
                            <CurrencyInput
                              allowDecimal={true}
                              step="0.01"
                              min="0"
                              className="input-field text-right w-24"
                              disabled={isActionBlocked || row.is_locked || (!row.is_statutory && row.is_system)}
                              style={{ paddingRight: '20px' }}
                              value={row.tarif_bp !== '' && row.tarif_bp !== null && row.tarif_bp !== undefined ? Number(row.tarif_bp) / 100 : ''}
                              onChange={(e) => handleRateChange(row.id, 'tarif_bp', e.target.value !== '' ? Math.round((parseFloat(e.target.value) || 0) * 100) : '')}
                            />
                            <span style={{ position: 'absolute', right: '8px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-muted)', fontSize: '11px' }}>%</span>
                          </div>
                        )}
                      </td>
                      <td className="py-2 px-3">
                        {row.coa_policy === 'PURCHASE_LIABILITY_REQUIRED_FOR_AP' || row.coa_policy === 'SALES_LIABILITY_REQUIRED_FOR_AR' ? (
                          <SearchableSelect
                            options={withholdingCoaOptions}
                            disabled={row.domain === 'PAYROLL' || row.is_system || row.is_locked || isActionBlocked}
                            value={row.coa_kode || ''}
                            onChange={(val) => handleRateChange(row.id, 'coa_kode', val)}
                            placeholder={row.default_coa_kode ? `(Ikut Jenis: ${row.default_coa_kode})` : (row.coa_policy === 'SALES_LIABILITY_REQUIRED_FOR_AR' ? 'Pilih akun utang PB1...' : 'Pilih akun utang...')}
                          />
                        ) : (
                          <span className="text-xs text-[var(--color-muted)]">Ditentukan oleh konteks posting</span>
                        )}
                        {(row.is_ready_purchase === false || row.is_ready_sales === false) && row.validation_issues?.length > 0 && (
                          <p className="mt-1 text-[11px] font-medium text-[var(--color-warning)]">{row.validation_issues.join('; ')}</p>
                        )}
                      </td>
                      <td className="py-2 px-3">
                        <input
                          type="date"
                          className="input-field w-full"
                          value={row.berlaku_mulai || ''}
                          disabled={isActionBlocked || row.is_locked || (!row.is_statutory && row.is_system)}
                          onChange={(e) => handleRateChange(row.id, 'berlaku_mulai', e.target.value)}
                        />
                      </td>
                      <td className="py-2 px-3 text-right">
                        {!row.is_active ? (
                          <div className="flex items-center justify-end gap-1.5">
                            <Button
                              variant="secondary"
                              size="sm"
                              onClick={() => handleReactivateRate(row)}
                              disabled={isActionBlocked}
                              loading={saving}
                              title="Aktifkan kembali tarif/parameter ini"
                            >
                              ♻️ Aktifkan Kembali
                            </Button>
                          </div>
                        ) : row.is_statutory ? (
                          <div className="flex items-center justify-end gap-1.5">
                            {row.is_locked ? (
                              <span 
                                className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--color-muted)] bg-[var(--color-bg-subtle)] px-2.5 py-1 rounded border border-[var(--color-border)]"
                                title={`Parameter terkunci karena sudah ada ${row.ref_count || 1} transaksi aktif (PSAK 25). Untuk tarif baru, daftarkan versi baru di form bawah.`}
                              >
                                🔒 Terkunci ({row.ref_count || 1} trx)
                              </span>
                            ) : (
                              <>
                                <Button 
                                  variant="primary" 
                                  size="sm" 
                                  onClick={() => handleSaveRate(row)} 
                                  disabled={isActionBlocked} 
                                  loading={saving}
                                  title={!isHQ ? "Hanya Kantor Pusat yang dapat mengubah parameter statutori" : "Simpan perubahan parameter statutori"}
                                >
                                  Simpan
                                </Button>
                                {!row.is_base_seed && (
                                  <Button 
                                    variant="danger" 
                                    size="sm" 
                                    onClick={() => handleDeleteRate(row)} 
                                    disabled={isActionBlocked}
                                    title="Nonaktifkan versi parameter ini (belum ada transaksi)"
                                  >
                                    Nonaktifkan
                                  </Button>
                                )}
                              </>
                            )}
                          </div>
                        ) : row.domain === 'COMMERCIAL' && !row.is_system ? (
                          <div className="flex items-center justify-end gap-1.5">
                            <Button 
                              variant="primary" 
                              size="sm" 
                              onClick={() => handleSaveRate(row)} 
                              disabled={isActionBlocked} 
                              loading={saving}
                              title={!isHQ ? "Hanya Kantor Pusat yang dapat mengubah tarif" : "Simpan perubahan"}
                            >
                              Simpan
                            </Button>
                            <Button 
                              variant="danger" 
                              size="sm" 
                              onClick={() => handleDeleteRate(row)} 
                              disabled={isActionBlocked}
                              title={!isHQ ? "Hanya Kantor Pusat yang dapat menonaktifkan tarif" : "Nonaktifkan tarif ini dari transaksi baru"}
                            >
                              Nonaktifkan
                            </Button>
                          </div>
                        ) : (
                          <span className="text-xs font-semibold text-[var(--color-muted)]">Terkunci</span>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="border-t pt-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3">
              <h4 className="text-sm font-semibold flex items-center gap-2">
                <span>{rateDomainFilter === 'PAYROLL' ? 'Tambah Parameter / Versi Baru Payroll' : 'Tambah Tarif Pajak'}</span>
                {newRate.jenis && (
                  <span className="text-xs font-normal text-[var(--color-info)] bg-[var(--color-blue-light)] border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)] px-2 py-0.5 rounded">
                    Kategori Dipilih: {newRate.jenis}
                  </span>
                )}
              </h4>
            </div>

            {/* Poka-Yoke Clue Banner 1: Existing active rates under this Jenis */}
            {newRate.jenis && (
              <div className="mb-3 p-3 bg-[var(--color-blue-light)] border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)] rounded-md text-xs text-[var(--color-info)]">
                <div className="font-semibold mb-1 flex items-center justify-between">
                  <span>Tarif aktif jenis {newRate.jenis}:</span>
                  <span className="font-mono">{existingRatesForSelectedJenis.length} Tarif Aktif</span>
                </div>
                {existingRatesForSelectedJenis.length === 0 ? (
                  <p className="text-[var(--color-info)] italic">Belum ada tarif aktif untuk jenis {newRate.jenis}. Anda dapat mendaftarkan tarif pertama.</p>
                ) : (
                  <div className="flex flex-wrap gap-2 mt-1.5">
                    {existingRatesForSelectedJenis.map(ex => (
                      <span key={ex.kode} className="bg-[var(--color-card)] border border-[color-mix(in_srgb,var(--color-info)_35%,transparent)] rounded px-2 py-1 font-mono text-[11px] shadow-sm">
                        <strong>{ex.kode}</strong> ({ex.nama}) — {ex.tarif_bp ? `${ex.tarif_bp / 100}%` : '0%'} [Berlaku: {ex.berlaku_mulai || '-'}]
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Poka-Yoke Warning Banner 2: Duplicate Kode Protection */}
            {isDuplicateKode && (
              <div className="mb-3 p-3 bg-[var(--color-red-light)] border border-[color-mix(in_srgb,var(--color-error)_40%,transparent)] rounded-md text-xs text-[var(--color-error)] font-semibold flex items-center gap-2">
                <span>Kode tidak dapat digunakan:</span>
                <span><strong>'{newRate.kode}'</strong> sudah aktif digunakan. Untuk mendaftarkan tarif/batas baru dengan tanggal berlaku masa depan (SCD Type 2), gunakan format kode berakhiran tahun/versi, contoh: '{newRate.kode}_2027'.</span>
              </div>
            )}
            {isReactivableKode && (
              <div className="mb-3 p-3 bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_40%,transparent)] rounded-md text-xs text-[var(--color-warning)] font-semibold flex items-center gap-2">
                <span>ℹ️ Re-aktivasi:</span>
                <span>Kode <strong>'{newRate.kode}'</strong> pernah dinonaktifkan. Menambahkan tarif ini akan mengaktifkannya kembali dengan nilai baru.</span>
              </div>
            )}

            <form onSubmit={handleCreateRate} className="space-y-3">
              {/* Baris 1 (Identitas & Nilai): Kode (2 col), Nama (4 col), Jenis (3 col), Nilai (3 col) */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-12 gap-3 items-end">
                <div className="lg:col-span-2">
                  <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Kode *</label>
                  <input
                    type="text"
                    className={`input-field w-full font-mono uppercase ${isDuplicateKode ? 'border-[var(--color-error)] bg-[var(--color-red-light)] focus:ring-[var(--color-error)]' : ''}`}
                    disabled={isActionBlocked}
                    placeholder="PPH23-JASA"
                    value={newRate.kode}
                    onChange={(e) => setNewRate({ ...newRate, kode: e.target.value.toUpperCase() })}
                  />
                </div>
                <div className="lg:col-span-4">
                  <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Nama Tarif *</label>
                  <input
                    type="text"
                    className="input-field w-full"
                    disabled={isActionBlocked}
                    placeholder="PPh 23 Jasa 2%"
                    value={newRate.nama}
                    onChange={(e) => setNewRate({ ...newRate, nama: e.target.value })}
                  />
                </div>
                <div className="lg:col-span-3">
                  <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Jenis Pajak *</label>
                  <select
                    className="input-field w-full"
                    disabled={isActionBlocked}
                    value={newRate.jenis}
                    onChange={(e) => handleJenisSelectForNewRate(e.target.value)}
                  >
                    <option value="">-- Pilih Jenis --</option>
                    {taxJenisList.map(j => (
                      <option key={j.kode} value={j.kode}>{j.kode} — {j.label}</option>
                    ))}
                  </select>
                </div>
                <div className="lg:col-span-3">
                  <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Nilai / Tarif *</label>
                  {getRateDisplayType(newRate.kode) === 'currency' ? (
                    <div style={{ position: 'relative' }}>
                      <span style={{ position: 'absolute', left: '8px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-muted)', fontSize: '11px' }}>Rp</span>
                      <input
                        type="text"
                        className="input-field w-full text-right"
                        disabled={isActionBlocked}
                        style={{ paddingLeft: '30px' }}
                        placeholder="12.000.000"
                        value={newRate.tarif_bp !== '' && newRate.tarif_bp !== null && newRate.tarif_bp !== undefined ? formatCurrency(Math.floor(Number(newRate.tarif_bp) / 100)) : ''}
                        onChange={(e) => {
                          const rawVal = e.target.value.replace(/\D/g, '');
                          setNewRate({ ...newRate, tarif_bp: rawVal ? parseInt(rawVal, 10) * 100 : '' });
                        }}
                      />
                    </div>
                  ) : getRateDisplayType(newRate.kode) === 'multiplier' ? (
                    <div style={{ position: 'relative' }}>
                      <CurrencyInput
                        allowDecimal={true}
                        step="0.01"
                        min="0"
                        disabled={isActionBlocked}
                        className="input-field w-full text-right"
                        style={{ paddingRight: '20px' }}
                        placeholder="1.2"
                        value={newRate.tarif_bp !== '' && newRate.tarif_bp !== null && newRate.tarif_bp !== undefined ? Number(newRate.tarif_bp) / 10000 : ''}
                        onChange={(e) => setNewRate({ ...newRate, tarif_bp: e.target.value !== '' ? Math.round((parseFloat(e.target.value) || 0) * 10000) : '' })}
                      />
                      <span style={{ position: 'absolute', right: '8px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-muted)', fontSize: '11px' }}>x</span>
                    </div>
                  ) : (
                    <div style={{ position: 'relative' }}>
                      <CurrencyInput
                        allowDecimal={true}
                        step="0.01"
                        min="0"
                        disabled={isActionBlocked}
                        className="input-field w-full text-right"
                        style={{ paddingRight: '20px' }}
                        placeholder="11"
                        value={newRate.tarif_bp !== '' && newRate.tarif_bp !== null && newRate.tarif_bp !== undefined ? Number(newRate.tarif_bp) / 100 : ''}
                        onChange={(e) => setNewRate({ ...newRate, tarif_bp: e.target.value !== '' ? Math.round((parseFloat(e.target.value) || 0) * 100) : '' })}
                      />
                      <span style={{ position: 'absolute', right: '8px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-muted)', fontSize: '11px' }}>%</span>
                    </div>
                  )}
                  <span className="block text-[10px] text-[var(--color-muted)] mt-0.5 text-right font-mono">
                    {getRateDisplayType(newRate.kode) === 'currency'
                      ? `= Rp ${formatCurrency(Math.floor((Number(newRate.tarif_bp) || 0) / 100))}`
                      : getRateDisplayType(newRate.kode) === 'multiplier'
                      ? `= Faktor ${Number(newRate.tarif_bp) || 0}`
                      : `= ${(Number(newRate.tarif_bp) || 0) / 100}%`}
                  </span>
                </div>
              </div>

              {/* Baris 2 (Akun, Tanggal, & Aksi): Akun (6 col), Berlaku Mulai (3 col), Tombol (3 col) */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-12 gap-3 items-end">
                <div className="lg:col-span-6">
                  <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                    {newRate.jenis === 'BPJS'
                      ? 'Akun Biaya/Utang BPJS'
                      : newRate.jenis === 'PB1'
                      ? 'Akun Utang Pajak Daerah (PB1 Penjualan/POS)'
                      : (newRate.jenis === 'PPH' && !newRate.kode?.startsWith('PPH21_'))
                      ? 'Akun Utang PPh Pembelian'
                      : 'Akun Pajak / Parameter'}
                  </label>
                  {newRate.jenis === 'BPJS' ? (
                    <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">
                      BPJS dikelola oleh modul Payroll & Pengaturan Akuntansi (tanpa pemetaan akun langsung)
                    </div>
                  ) : newRate.jenis === 'PPH' && (newRate.kode?.startsWith('PPH21_') || newRate.kode === 'PPH_FINAL_UMKM') ? (
                    <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">
                      Parameter PPh 21 Payroll dikelola otomatis oleh Payroll Engine (tanpa akun pemotongan faktur komersial)
                    </div>
                  ) : newRate.jenis === 'PPH' || newRate.jenis === 'PB1' ? (
                    <SearchableSelect
                      options={withholdingCoaOptions}
                      disabled={isActionBlocked}
                      value={newRate.coa_kode}
                      onChange={(val) => setNewRate({ ...newRate, coa_kode: val })}
                      placeholder={newRate.jenis === 'PB1' ? 'Wajib untuk AR/POS (atau ikut Default Jenis PB1)' : 'Opsional untuk AR; wajib untuk AP'}
                    />
                  ) : (
                    <div className="input-field w-full text-xs text-[var(--color-muted)] py-2">{newRate.jenis || 'PPN'} memakai akun dari Pengaturan Akuntansi</div>
                  )}
                </div>
                <div className="lg:col-span-3">
                  <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Berlaku Mulai *</label>
                  <input
                    type="date"
                    className="input-field w-full"
                    disabled={isActionBlocked}
                    value={newRate.berlaku_mulai || getLocalDateStr()}
                    onChange={(e) => setNewRate({ ...newRate, berlaku_mulai: e.target.value })}
                  />
                </div>
                <div className="lg:col-span-3">
                  <Button 
                    type="submit" 
                    variant="primary" 
                    className="w-full" 
                    disabled={isActionBlocked || isDuplicateKode || !newRate.kode || !newRate.nama || !newRate.jenis}
                    loading={saving}
                  >
                    Tambah Tarif
                  </Button>
                </div>
              </div>
            </form>
          </div>
        </Card>
      )}
    </div>
  );
}
