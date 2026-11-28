import { useCallback, useMemo } from 'react';
import { SearchableSelect } from '../ui';
import { useToast } from '../../context/ToastContext';
import { updateSettings } from '../../api/settings';

// Reusable premium card component with glassmorphism and subtle hover effects
const GlassCard = ({ title, icon, children }) => (
  <div className="bg-[var(--color-card)] border border-[var(--color-border)]/70 dark:border-gray-800/60 rounded-2xl shadow-sm overflow-hidden">
    <div className="bg-[var(--color-bg-hover)]/70 px-5 py-3.5 border-b border-[var(--color-border)]/70 dark:border-gray-800/60 flex items-center space-x-3">
      <div className="p-2 bg-[var(--color-blue-light)] dark:bg-blue-900/30 text-[var(--color-info)] dark:text-blue-400 rounded-lg">
        {icon}
      </div>
      <h3 className="font-semibold text-[var(--color-text)] dark:text-gray-100 text-sm md:text-base">{title}</h3>
    </div>
    <div className="p-5 space-y-5">
      {children}
    </div>
  </div>
);

// Reusable toggle switch with smooth animation
const ToggleSwitch = ({ id, isActive, onToggle, disabled, activeColor = 'bg-blue-500' }) => (
  <button
    type="button"
    id={id}
    onClick={onToggle}
    disabled={disabled}
    className={`relative inline-flex h-6 w-11 flex-shrink-0 rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] focus:ring-offset-2 ${isActive ? activeColor : 'bg-gray-300 dark:bg-gray-600'} ${disabled ? 'opacity-60 cursor-not-allowed' : 'cursor-pointer'}`}
  >
    <span
      className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${isActive ? 'translate-x-5' : 'translate-x-0'}`}
    />
  </button>
);

export default function AccountingSettingsTab({ form, setSettingValue, accounts }) {
  const { toast } = useToast();

  const currentYear = new Date().getFullYear();
  const yearOptions = [currentYear - 2, currentYear - 1, currentYear, currentYear + 1, currentYear + 2];

  // ── Derived fiscal state ────────────────────────────────────────────────────
  const isTaxLocked = String(form['tax_profile_locked'] || '0').trim() === '1';
  const isPostedTaxLocked = Boolean(form['tax_settings_locked']);
  const isFundamentalTaxDisabled = isTaxLocked || isPostedTaxLocked;
  const taxLockReason = form['tax_lock_reason'] || 'Setelan pajak fundamental dikunci otomatis karena sudah terdapat transaksi terposting.';
  const isPKP = String(form['status_pkp'] || '0').trim() === '1';
  const isPPh21Active = String(form['status_pemotong_pph21'] ?? '1').trim() === '1';
  const entityType = String(form['entity_legal_type'] || 'BADAN').trim().toUpperCase();

  // ── Dual-Mode Adapter handlers: kirim flags mandiri tanpa tax_tier ──────────
  const handlePKPToggle = useCallback((newStatus) => {
    if (isPostedTaxLocked) { toast(taxLockReason, 'error'); return; }
    if (isTaxLocked) { toast('Profil perpajakan sedang terkunci. Buka kunci profil terlebih dahulu.', 'error'); return; }
    if (newStatus === '1' && String(form['pkp_revoked_date'] || '').trim()) {
      toast('Reaktivasi PKP kedua belum didukung (model histori satu interval).', 'error');
      return;
    }
    setSettingValue('status_pkp', newStatus);
  }, [isPostedTaxLocked, taxLockReason, isTaxLocked, toast, setSettingValue, form]);

  const handlePPh21Toggle = useCallback(() => {
    if (isPostedTaxLocked) { toast(taxLockReason, 'error'); return; }
    if (isTaxLocked) { toast('Profil perpajakan sedang terkunci. Buka kunci profil terlebih dahulu.', 'error'); return; }
    setSettingValue('status_pemotong_pph21', isPPh21Active ? '0' : '1');
  }, [isPostedTaxLocked, taxLockReason, isTaxLocked, isPPh21Active, toast, setSettingValue]);

  const handleEntityTypeChange = useCallback((newType) => {
    if (isTaxLocked) { toast('Profil perpajakan sedang terkunci. Buka kunci profil terlebih dahulu.', 'error'); return; }
    setSettingValue('entity_legal_type', newType);
  }, [isTaxLocked, toast, setSettingValue]);

  const handleToggleLock = async () => {
    if (isTaxLocked) {
      const confirmUnlock = window.confirm(
        'PERINGATAN: Membuka kunci profil perpajakan dapat memungkinkan perubahan status PKP atau pemotongan PPh. Pastikan Anda berwenang mengubah konfigurasi fiskal perusahaan. Lanjutkan membuka kunci?'
      );
      if (!confirmUnlock) return;
      try {
        await updateSettings({ data: { tax_profile_locked: '0' } });
        setSettingValue('tax_profile_locked', '0');
        toast('Kunci profil pajak dibuka. Anda dapat menyesuaikan tingkat pajak.', 'info');
      } catch (err) {
        toast(err?.message || 'Gagal membuka kunci profil pajak', 'error');
      }
    } else {
      if (isPKP && !String(form['pkp_effective_date'] || '').trim()) {
        toast('Tanggal efektif PKP wajib diisi sebelum mengunci profil PKP.', 'error');
        return;
      }
      try {
        await updateSettings({ data: { tax_profile_locked: '1' } });
        setSettingValue('tax_profile_locked', '1');
        toast('Profil perpajakan berhasil dikunci! Mencegah perubahan tidak sengaja saat operasional.', 'success');
      } catch (err) {
        toast(err?.message || 'Gagal mengunci profil pajak', 'error');
      }
    }
  };

  // ── COA select with type filtering (includes EQUITY_CONTRA for prive) ───────
  // Memoized COA options cache by allowedTypes (dihitung 1x saja saat accounts berubah)
  const optionsCache = useMemo(() => {
    if (!accounts || accounts.length === 0) return {};

    const categorized = accounts
      .filter(c => c.is_leaf !== 0 && c.is_leaf !== false)
      .map(c => {
        const isAsset = c.report_type === 'BS' && c.normal_balance === 'D' && !c.is_contra;
        const isCashAsset = isAsset && c.anchor_1 !== 'ROLE_BANK_ACCOUNT' && c.anchor_1 !== 'ROLE_CLEARING_BANK';
        const isLiability = c.report_type === 'BS' && c.normal_balance === 'K' && !/modal|ekuitas|equity/i.test(c.category_nama || '');
        const isEquityCat = c.report_type === 'BS' && (/modal|ekuitas|equity|prive/i.test(c.category_nama || '') || String(c.kode || '').startsWith('3'));
        const isEquity = isEquityCat && !c.is_contra && c.anchor_1 !== 'ROLE_EQUITY_PRIVE' && !/prive|penarikan/i.test(c.nama || '');
        const isEquityContra = isEquityCat && (c.is_contra === 1 || c.anchor_1 === 'ROLE_EQUITY_PRIVE' || /prive|penarikan/i.test(c.nama || '') || c.normal_balance === 'D');
        const isContraExpense = c.is_contra === 1 || c.is_contra === true || c.anchor_1 === 'ROLE_EXPENSE_CONTRA';
        const isCogs = c.anchor_1 === 'ROLE_COGS' || (!c.anchor_1 && /hpp|beban pokok|harga pokok/i.test(`${c.category_nama || ''} ${c.nama || ''}`));
        const isExpense = c.report_type === 'PL' && c.normal_balance === 'D' && !isContraExpense;
        const isExpenseNonHpp = isExpense && !isCogs;
        const isRevenue = c.report_type === 'PL' && c.normal_balance === 'K';
        const opt = { value: c.kode, label: `${c.kode_display || c.kode} — ${c.nama}` };
        return { opt, isAsset, isCashAsset, isLiability, isEquity, isEquityContra, isExpense, isExpenseNonHpp, isRevenue };
      });

    const filterByType = (types) => {
      if (!types || types.length === 0) return categorized.map(x => x.opt);
      const matched = categorized.filter(x => (
        (types.includes('ASSET') && x.isAsset) ||
        (types.includes('CASH') && x.isCashAsset) ||
        (types.includes('LIABILITY') && x.isLiability) ||
        (types.includes('EQUITY') && x.isEquity) ||
        (types.includes('EQUITY_CONTRA') && x.isEquityContra) ||
        (types.includes('EXPENSE') && x.isExpense) ||
        (types.includes('EXPENSE_NON_HPP') && x.isExpenseNonHpp) ||
        (types.includes('REVENUE') && x.isRevenue)
      )).map(x => x.opt);

      if (matched.length === 0 && types.includes('EQUITY_CONTRA')) {
        return categorized.filter(x => x.isEquity).map(x => x.opt);
      }
      return matched;
    };

    const keys = [
      'ASSET', 'LIABILITY', 'CASH', 'EQUITY', 'EQUITY_CONTRA', 'EXPENSE', 'EXPENSE_NON_HPP', 'REVENUE',
      'EXPENSE,REVENUE', 'LIABILITY,EXPENSE,REVENUE', 'LIABILITY,REVENUE,EXPENSE'
    ];
    const cache = {};
    keys.forEach(k => {
      cache[k] = [{ value: '', label: '-- Pilih Akun COA --' }, ...filterByType(k.split(','))];
    });
    cache['ALL'] = [{ value: '', label: '-- Pilih Akun COA --' }, ...categorized.map(x => x.opt)];
    return cache;
  }, [accounts]);

  const renderCoaSelect = (key, label, desc, allowedTypes = [], { disabled = false, disabledNote = '' } = {}) => {
    const cacheKey = allowedTypes.join(',') || 'ALL';
    const selectOptions = optionsCache[cacheKey] || optionsCache['ALL'] || [{ value: '', label: '-- Pilih Akun COA --' }];
    return (
      <div>
        <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">
          {label}
        </label>
        {desc && <p className="text-xs text-[var(--color-muted)] dark:text-gray-400 mb-2 leading-relaxed">{desc}</p>}
        <div className="relative">
          <SearchableSelect
            options={selectOptions}
            value={form[key] || ''}
            onChange={(val) => setSettingValue(key, val)}
            placeholder="-- Pilih Akun COA --"
            disabled={disabled}
          />
        </div>
        {disabled && disabledNote && (
          <p className="text-[11px] text-amber-700 dark:text-amber-300 mt-1.5">
            {disabledNote}
          </p>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-6 pb-12">

      {/* ═══════════════════════════════════════════════════════════════════════
          SEKSI TERPADU: TAHUN BUKU & KONFIGURASI FISKAL PERPAJAKAN
          ═══════════════════════════════════════════════════════════════════════ */}
      <GlassCard
        title="Tahun Buku & Konfigurasi Fiskal Perpajakan"
        icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>}
      >
        <div className={`p-3.5 rounded-xl border text-xs leading-relaxed ${
          isPostedTaxLocked
            ? 'bg-amber-50/90 dark:bg-amber-950/40 border-amber-300 dark:border-amber-700 text-amber-950 dark:text-amber-200'
            : 'bg-blue-50/70 dark:bg-blue-950/30 border-blue-200 dark:border-blue-800/60 text-blue-900 dark:text-blue-200'
        }`}>
          <div className="font-semibold flex items-center gap-2">
            <span>{isPostedTaxLocked ? '🔒 Setelan Pajak Fundamental Terkunci (Transaksi Sudah Berjalan)' : 'ℹ️ Aturan Penetapan Setelan Pajak Fundamental'}</span>
          </div>
          <p className="mt-1">
            Setelan pajak fundamental (<strong>Status PPN / PKP</strong>, <strong>Pemotong PPh 21</strong>, dan <strong>Rezim PPh Usaha Tahunan</strong>) hanya boleh ditetapkan pada awal database baru sebelum ada transaksi terposting.
            {isPostedTaxLocked && (
              <> <strong>Status saat ini:</strong> {taxLockReason} Pengaturan non-pajak lain tetap dapat diubah dan disimpan seperti biasa.</>
            )}
          </p>
        </div>
        {/* ── Row 1: Tahun Fiskal + Lock Toggle ─────────────────────────────── */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pb-4 border-b border-[var(--color-border)]/50 dark:border-gray-800/50">
          <div>
            <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">
              Tahun Fiskal Operasional (Buku Berjalan)
            </label>
            <select
              className="w-full px-3 py-2 bg-[var(--color-card)] dark:bg-[#11141d] border border-[var(--color-border)] dark:border-gray-700 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] text-[var(--color-text)] appearance-none"
              value={form['fiscal_year'] || currentYear.toString()}
              onChange={(e) => setSettingValue('fiscal_year', e.target.value)}
            >
              {yearOptions.map(y => <option key={y} value={y}>{y}</option>)}
            </select>
            <p className="text-xs text-[var(--color-muted)] dark:text-gray-400 mt-1">
              Menentukan batas tahun pembukuan transaksi jurnal, depresiasi aset, dan tutup buku tahunan.
            </p>
          </div>

          <div className="flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-sm font-semibold text-[var(--color-text)] dark:text-gray-200">Status Pengunci Fiskal</span>
                {isTaxLocked ? (
                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/80 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" /></svg>
                    Terkunci 🔒
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 dark:bg-amber-950/80 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 11V7a4 4 0 118 0m-4 8v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2z" /></svg>
                    Dapat Diedit 🔓
                  </span>
                )}
              </div>
              <p className="text-xs text-[var(--color-muted)] dark:text-gray-400">
                Kunci profil untuk mencegah perubahan tingkat PKP atau potongan pajak di tengah tahun berjalan operasional.
              </p>
            </div>
            <div className="pt-2">
              <button
                type="button"
                id="toggle-tax-profile-lock"
                onClick={handleToggleLock}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-all inline-flex items-center gap-1.5 shadow-sm cursor-pointer ${isTaxLocked
                  ? 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border border-amber-300 dark:border-amber-800 hover:bg-amber-100'
                  : 'bg-emerald-600 text-white hover:bg-emerald-700'
                  }`}
              >
                {isTaxLocked ? (
                  <>
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 11V7a4 4 0 118 0m-4 8v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2z" /></svg>
                    Buka Kunci Profil Pajak
                  </>
                ) : (
                  <>
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" /></svg>
                    Kunci Profil Perpajakan
                  </>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* ── Row 2: Bentuk Entitas Operasional ─────────────────────────────── */}
        <div>
          <label className="block text-sm font-semibold text-[var(--color-text)] dark:text-gray-200 mb-1">
            Bentuk Entitas Operasional
          </label>
          <p className="text-xs text-[var(--color-muted)] dark:text-gray-400 mb-3">
            Menentukan format NPWP, hak fasilitas pajak Pribadi Rp 500jt bebas PPh (PP 55/2022), dan struktur akun ekuitas SAK EMKM.
          </p>
          <div className="grid grid-cols-2 gap-3">
            {[
              { value: 'BADAN', label: 'Badan Usaha', desc: 'PT / CV / Yayasan / Koperasi' },
              { value: 'PRIBADI', label: 'Usaha Perorangan', desc: 'Orang Pribadi / UMKM Pribadi' },
            ].map(opt => (
              <button
                key={opt.value}
                type="button"
                id={`entity-type-${opt.value.toLowerCase()}`}
                onClick={() => handleEntityTypeChange(opt.value)}
                disabled={isTaxLocked}
                className={`p-3 rounded-xl border text-left transition-all ${isTaxLocked ? 'opacity-60 cursor-not-allowed' : 'cursor-pointer'} ${entityType === opt.value
                  ? 'border-blue-500 bg-blue-50/50 dark:bg-blue-950/30 ring-1 ring-blue-500'
                  : 'border-[var(--color-border)] dark:border-gray-800 bg-[var(--color-bg-hover)]/30 hover:border-[var(--color-primary)]'
                  }`}
              >
                <div className="flex items-center justify-between mb-0.5">
                  <span className="font-semibold text-xs text-[var(--color-text)] dark:text-gray-200">{opt.label}</span>
                  {entityType === opt.value && <span className="w-2 h-2 rounded-full bg-blue-500 flex-shrink-0" />}
                </div>
                <p className="text-[11px] text-[var(--color-muted)] leading-tight">{opt.desc}</p>
              </button>
            ))}
          </div>

          {/* Peringatan interaktif jika memilih Badan Usaha namun saklar PPh 21 belum aktif */}
          {entityType === 'BADAN' && !isPPh21Active && (
            <div className="mt-3 p-4 bg-amber-50 dark:bg-amber-950/40 rounded-xl border border-amber-300 dark:border-amber-700/70 border-l-4 border-l-amber-500 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs">
              <div className="flex items-start gap-3">
                <div className="p-1.5 bg-amber-100 dark:bg-amber-900/60 rounded-lg flex-shrink-0 mt-0.5">
                  <svg className="w-5 h-5 text-amber-700 dark:text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                  </svg>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-amber-950 dark:text-amber-200 tracking-wide uppercase">
                    Peringatan Kewajiban Pemotong Pajak (Badan Usaha)
                  </h4>
                  <p className="text-xs text-gray-800 dark:text-gray-200 mt-1 leading-relaxed">
                    Sebagai Badan Usaha (PT / CV / Yayasan / Koperasi), entitas Anda secara ketentuan perpajakan berstatus Pemotong PPh Pasal 21. Saklar <strong className="font-semibold text-gray-950 dark:text-white">Kalkulasi PPh 21 Payroll</strong> di bawah saat ini masih non-aktif sehingga pemotongan pajak gaji dan upah bernilai Rp 0.
                  </p>
                </div>
              </div>
              {!isFundamentalTaxDisabled && (
                <button
                  type="button"
                  onClick={handlePPh21Toggle}
                  className="px-3.5 py-2 bg-amber-600 hover:bg-amber-700 active:bg-amber-800 dark:bg-amber-500 dark:hover:bg-amber-400 text-white dark:text-gray-950 text-xs font-semibold rounded-lg shadow-sm flex items-center justify-center gap-1.5 flex-shrink-0 transition-colors whitespace-nowrap cursor-pointer self-start sm:self-center"
                >
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Aktifkan PPh 21</span>
                </button>
              )}
            </div>
          )}
        </div>

        {/* ── Row 3: Saklar Status PPN ───────────────────────────────────────── */}
        <div className="pt-1 border-t border-[var(--color-border)]/50 dark:border-gray-800/50">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-[var(--color-text)] dark:text-gray-200">Status PPN</span>
                {isPostedTaxLocked && (
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
                    🔒 Terkunci
                  </span>
                )}
              </div>
              <p className="text-xs text-[var(--color-muted)] dark:text-gray-400 mt-0.5">
                Mengaktifkan fitur faktur pajak keluaran, pemisahan DPP &amp; PPN, dan pengkreditan pajak masukan dari vendor.
              </p>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0 pt-0.5">
              <span className={`text-xs font-medium transition-colors ${!isPKP ? 'text-[var(--color-text)] dark:text-gray-200' : 'text-[var(--color-muted)]'}`}>Non-PKP</span>
              <ToggleSwitch
                id="toggle-status-pkp"
                isActive={isPKP}
                onToggle={() => handlePKPToggle(isPKP ? '0' : '1')}
                disabled={isFundamentalTaxDisabled}
                activeColor="bg-emerald-500"
              />
              <span className={`text-xs font-medium transition-colors ${isPKP ? 'text-emerald-600 dark:text-emerald-400' : 'text-[var(--color-muted)]'}`}>PKP</span>
            </div>
          </div>
          {isPKP && (
            <div className="mt-3 p-3.5 bg-emerald-50/60 dark:bg-emerald-950/30 rounded-xl border border-emerald-200 dark:border-emerald-800/60 space-y-2">
              <div className="flex items-center justify-between">
                <label className="block text-xs font-semibold text-emerald-900 dark:text-emerald-200">
                  Tanggal Pengukuhan PKP (Mulai Efektif)
                </label>
                <span className="text-[10px] text-emerald-700 dark:text-emerald-300 font-medium">PMK 164/2023</span>
              </div>
              <input
                type="date"
                id="pkp-effective-date"
                className="w-full px-3 py-2 bg-[var(--color-card)] dark:bg-[#11141d] border border-emerald-300 dark:border-emerald-800 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 text-[var(--color-text)] disabled:opacity-60 disabled:cursor-not-allowed"
                value={String(form['pkp_effective_date'] || '').trim()}
                onChange={(e) => setSettingValue('pkp_effective_date', e.target.value)}
                disabled={isTaxLocked}
              />
              <p className="text-[11px] text-emerald-800 dark:text-emerald-300">
                Tanggal resmi pengukuhan PKP. Tagihan penjualan sebelum tanggal ini ditolak memungut PPN Keluaran.
              </p>
            </div>
          )}
          {!isPKP && String(form['pkp_effective_date'] || '').trim() && (
            <div className="mt-3 p-3.5 bg-amber-50/60 dark:bg-amber-950/30 rounded-xl border border-amber-200 dark:border-amber-800/60 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-amber-900 dark:text-amber-200">
                  Riwayat Interval Status PKP (Pencabutan)
                </span>
                <span className="text-[10px] text-amber-700 dark:text-amber-300 font-medium">PMK 164/2023</span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-medium text-amber-800 dark:text-amber-300 mb-1">
                    Tanggal Pengukuhan (Mulai)
                  </label>
                  <input
                    type="date"
                    id="pkp-effective-date-readonly"
                    className="w-full px-3 py-1.5 bg-gray-100 dark:bg-gray-800/50 border border-amber-200 dark:border-amber-800 rounded-lg text-xs text-[var(--color-text)] cursor-not-allowed opacity-80"
                    value={String(form['pkp_effective_date'] || '').trim()}
                    disabled
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-amber-800 dark:text-amber-300 mb-1">
                    Tanggal Pencabutan PKP (Akhir) *
                  </label>
                  <input
                    type="date"
                    id="pkp-revoked-date"
                    className="w-full px-3 py-1.5 bg-[var(--color-card)] dark:bg-[#11141d] border border-amber-300 dark:border-amber-700 rounded-lg text-xs focus:outline-none focus:ring-2 focus:ring-amber-500 text-[var(--color-text)] disabled:opacity-60"
                    value={String(form['pkp_revoked_date'] || '').trim()}
                    onChange={(e) => setSettingValue('pkp_revoked_date', e.target.value)}
                    disabled={isTaxLocked}
                  />
                </div>
              </div>
              <p className="text-[11px] text-amber-800 dark:text-amber-300">
                Status PKP berlaku pada rentang [Mulai, Akhir). Transaksi historis dalam interval tersebut tetap diakui sebagai masa PKP.
              </p>
            </div>
          )}
        </div>

        {/* ── Row 4: Saklar Kalkulasi PPh 21 Payroll ────────────────────────── */}
        <div className="pt-1 border-t border-[var(--color-border)]/50 dark:border-gray-800/50">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-[var(--color-text)] dark:text-gray-200">Kalkulasi PPh 21 Payroll</span>
                {isPostedTaxLocked && (
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
                    🔒 Terkunci
                  </span>
                )}
              </div>
              <p className="text-xs text-[var(--color-muted)] dark:text-gray-400 mt-0.5">
                Mengaktifkan pemotongan PPh 21 otomatis pada penggajian kantor &amp; upah proyek. Non-aktifkan jika seluruh pekerja di bawah ambang PTKP.
              </p>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0 pt-0.5">
              <span className={`text-xs font-medium transition-colors ${!isPPh21Active ? 'text-[var(--color-text)] dark:text-gray-200' : 'text-[var(--color-muted)]'}`}>Non-Aktif</span>
              <ToggleSwitch
                id="toggle-pph21-withholder"
                isActive={isPPh21Active}
                onToggle={handlePPh21Toggle}
                disabled={isFundamentalTaxDisabled}
                activeColor="bg-blue-500"
              />
              <span className={`text-xs font-medium transition-colors ${isPPh21Active ? 'text-blue-600 dark:text-blue-400' : 'text-[var(--color-muted)]'}`}>Aktif</span>
            </div>
          </div>
          {entityType === 'BADAN' && !isPPh21Active && (
            <div className="mt-2.5 p-2.5 px-3 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700/70 flex items-center gap-2.5 shadow-2xs">
              <svg className="w-4 h-4 text-amber-700 dark:text-amber-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              <p className="text-xs text-gray-800 dark:text-gray-200">
                <span className="font-semibold text-amber-950 dark:text-amber-200">Perhatian:</span> Entitas berstatus <strong className="font-semibold text-gray-950 dark:text-white">Badan Usaha</strong> disarankan mengaktifkan saklar ini agar potongan PPh 21 diproses pada modul penggajian.
              </p>
            </div>
          )}
        </div>

        {/* ── Row 5: Rezim PPh Usaha Tahunan ────────────────────────────────── */}
        <div className="pt-1 border-t border-[var(--color-border)]/50 dark:border-gray-800/50">
          <div className="flex items-center gap-2 mb-1">
            <label className="block text-sm font-semibold text-[var(--color-text)] dark:text-gray-200">
              Rezim PPh Usaha Tahunan
            </label>
            {isPostedTaxLocked && (
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
                🔒 Terkunci
              </span>
            )}
          </div>
          <p className="text-xs text-[var(--color-muted)] dark:text-gray-400 mb-2">
            PPh Final UMKM 0,5% dari peredaran bruto (PP 55/2022 &amp; PP 20/2026), atau Pembukuan Laba-Rugi Normal (Pasal 17/25/29/31E).
          </p>
          <select
            id="tax-regime-select"
            value={form.tax_regime || 'CORPORATE_NORMAL'}
            onChange={(e) => {
              if (isPostedTaxLocked) { toast(taxLockReason, 'error'); return; }
              setSettingValue('tax_regime', e.target.value);
            }}
            disabled={isFundamentalTaxDisabled}
            className="w-full px-3 py-2 bg-[var(--color-card)] dark:bg-[#11141d] border border-[var(--color-border)] dark:border-gray-700 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] text-[var(--color-text)] disabled:opacity-60 disabled:cursor-not-allowed appearance-none"
          >
            <option value="CORPORATE_NORMAL">PPh Badan Normal — Pembukuan Laba-Rugi (Pasal 17 / 25 / 29 / 31E)</option>
            <option value="UMKM_FINAL">PPh Final UMKM 0,5% — Peredaran Bruto (PP 55/2022 &amp; PP 20/2026)</option>
            {form.tax_regime === 'KONSTRUKSI_FINAL' && (
              <option value="KONSTRUKSI_FINAL">PPh Final Jasa Konstruksi (PP 9/2022) — Mode Lama ⚠️</option>
            )}
          </select>
        </div>
      </GlassCard>

      {/* ═══════════════════════════════════════════════════════════════════════
          AKUN OPERASIONAL + AKUN PAJAK (2 KOLOM)
          ═══════════════════════════════════════════════════════════════════════ */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <GlassCard
          title="Akun Operasional Dasar"
          icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"></path></svg>}
        >
          {renderCoaSelect('akun_piutang', 'Piutang Usaha (AR)', 'Akun default saat invoice penjualan diterbitkan.', ['ASSET'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_hutang', 'Hutang Usaha (AP)', 'Akun default saat faktur pembelian diterima.', ['LIABILITY'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_kasbon_employee', 'Piutang Kasbon / Karyawan', 'Akun default untuk pencatatan pinjaman/kasbon karyawan.', ['ASSET'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_kas', 'Kas Tunai Utama', 'Akun default global untuk transaksi kas tunai (brankas/kas kantor). Rekening bank dikelola melalui Master Rekening Bank.', ['CASH'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_kas_kecil', 'Uang Muka Belanja Operasional', 'Akun penampung saldo uang mengambang (floating) di tangan pekerja/pemegang dana sebelum dipertanggungjawabkan (SPJ).', ['CASH'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_um_vendor', 'Uang Muka Vendor / Pembelian', 'Akun piutang lancar untuk mencatat pembayaran DP ke vendor.', ['ASSET'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_uang_muka_customer', 'Uang Muka Diterima dari Pelanggan (DP Customer)', 'Akun kewajiban untuk mencatat DP yang diterima dari klien sebelum invoice final diterbitkan.', ['LIABILITY'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_pph2529', 'PPh 25 Dibayar Dimuka (Angsuran Bulanan)', 'Aset pajak untuk mencatat setoran angsuran PPh Badan bulanan sebelum dikompensasi saat tutup buku.', ['ASSET'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_pendapatan_utama', 'Pendapatan Usaha / Penjualan Utama', 'Akun default pengakuan pendapatan operasional pada faktur penjualan komersial.', ['REVENUE'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_pendapatan_proyek', 'Pendapatan Jasa Proyek (Default Global)', 'Akun default pengakuan pendapatan termin prestasi proyek jika SPK/Cost Center tidak menentukan akun khusus (fallback otomatis jika anchor_1 kosong).', ['REVENUE'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_pendapatan_lain', 'Pendapatan Lain-Lain (Surplus & Non-Operasional)', 'Akun pengakuan pendapatan non-operasional saat uang muka pelanggan dinyatakan hangus (forfeit) maupun surplus penyesuaian persediaan (ADJ+).', ['REVENUE'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_rugi_pelepasan_aset', 'Beban / Rugi Pelepasan Aset Tetap', 'Akun penampung selisih nilai buku saat aset tetap dihapusbukukan atau dilepas.', ['EXPENSE'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('inv_coa_persediaan', 'Persediaan Barang Default (Fallback Gudang)', 'Akun aset persediaan cadangan jika kategori barang gudang belum memiliki pemetaan akun sendiri.', ['ASSET'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('inv_coa_hpp', 'HPP Barang Default (Fallback Gudang)', 'Akun Harga Pokok Penjualan cadangan jika kategori barang gudang belum memiliki pemetaan akun HPP.', ['EXPENSE'])}
        </GlassCard>

        <div className="space-y-6">
          <GlassCard
            title="Akun Pajak (PKP & Withholding)"
            icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 14l6-6m-5.5.5h.01m4.99 5h.01M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16l3.5-2 3.5 2 3.5-2 3.5 2zM10 8.5a.5.5 0 11-1 0 .5.5 0 011 0zm5 5a.5.5 0 11-1 0 .5.5 0 011 0z"></path></svg>}
          >
            {renderCoaSelect('akun_beban_pph_final_konstruksi', 'Beban PPh Final Jasa Konstruksi (Dipotong Klien)', 'Akun beban operasional untuk menampung PPh 4(2) yang dipotong klien dari pelunasan termin proyek.', ['EXPENSE'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_hutang_pph_final_konstruksi', 'Hutang PPh 4(2) Konstruksi (Dipotong dari Subkon)', 'Akun kewajiban lancar penampung potongan PPh 4(2) atas tagihan subkontraktor sebelum disetor.', ['LIABILITY'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_pph_dibayar_dimuka', 'PPh Dipotong Pelanggan (PPh 23)', 'Aset pajak dibayar di muka saat pelanggan memotong PPh 23 dari tagihan jasa.', ['ASSET'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {form.tax_regime === 'UMKM_FINAL' && (
              <>
                {renderCoaSelect('akun_beban_pph_final_umkm', 'Beban PPh Final UMKM (Dipotong Pelanggan)', 'Akun beban operasional untuk menampung PPh Final 0,5% yang dipotong pelanggan dari pelunasan penjualan.', ['EXPENSE'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_pph_final_umkm', 'Hutang PPh Final UMKM (PP 55/2022)', 'Akun kewajiban lancar penampung beban PPh Final 0,5% dari peredaran bruto/omzet.', ['LIABILITY'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
              </>
            )}
            {renderCoaSelect('akun_ppn_masukan', 'PPN Masukan (Tax In)', 'Pajak masukan yang dapat dikreditkan dari tagihan vendor/pembelian.', ['ASSET'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_ppn_keluaran', 'PPN Keluaran (Tax Out)', 'Kewajiban PPN yang dipungut pada invoice pelanggan/penjualan.', ['LIABILITY'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_pph21', 'Utang PPh 21 Payroll', 'Kewajiban PPh 21 yang dipotong dari penghasilan karyawan.', ['LIABILITY'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_pph23', 'Utang Pemotongan PPh 23 (Vendor)', 'Kewajiban PPh 23 yang dipotong saat pembayaran tagihan vendor.', ['LIABILITY'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_pph_badan', 'Utang PPh Badan (Pasal 25/29)', 'Akun kewajiban PPh Badan terutang pada tutup buku tahunan.', ['LIABILITY'])}
          </GlassCard>

          <GlassCard
            title="Akun Payroll & Ketenagakerjaan"
            icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"></path></svg>}
          >
            {renderCoaSelect('akun_gaji', 'Beban Gaji/Upah Dasar', 'Akun muara untuk total beban gaji dan upah reguler sebelum potongan.', ['EXPENSE'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_hutang_gaji_employee', 'Hutang Gaji Karyawan', 'Akun kewajiban penampung beban gaji yang belum dicairkan/dibayarkan (Net THP).', ['LIABILITY'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            <div>
              <label className="block text-sm font-medium text-[var(--color-text)] dark:text-gray-300 mb-1">Tanggal Cutover Pembayaran Payroll</label>
              <p className="text-xs text-[var(--color-muted)] dark:text-gray-400 mb-2 leading-relaxed">Hanya dokumen payroll Posted pada atau setelah tanggal ini yang dapat dibayar melalui lifecycle baru. Dokumen historis tetap tidak berubah.</p>
              <input type="date" value={form.payroll_payment_cutover_tanggal || ''} onChange={(e) => setSettingValue('payroll_payment_cutover_tanggal', e.target.value)} className="w-full px-3 py-2 bg-[var(--color-card)] dark:bg-[#11141d] border border-[var(--color-border)] dark:border-gray-700 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)]" />
            </div>
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_potongan_lain', 'Potongan Lain Karyawan', 'Akun penampung potongan insidental (contoh: Denda Kedisiplinan/Lainnya). Secara akuntansi ini berfungsi sebagai Pengurang Beban Gaji, bukan pendapatan.', ['LIABILITY', 'REVENUE', 'EXPENSE'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_potongan_lain_tk', 'Potongan Lain Tenaga Kerja Lapangan', 'Akun penampung potongan insidental tukang/pekerja proyek (contoh: alat kerja/penyesuaian). Berfungsi sebagai penyesuaian beban upah proyek/kewajiban lancar, terpisah dari beban kantor.', ['LIABILITY', 'EXPENSE', 'REVENUE'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            {renderCoaSelect('akun_beban_pph21', 'Beban PPh 21 Ditanggung Perusahaan', 'Akun beban untuk PPh 21 dengan skema NETT.', ['EXPENSE'])}
            <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <h4 className="text-sm font-semibold mb-3 text-[var(--color-text)] dark:text-gray-300">Akun Hutang BPJS (Kewajiban)</h4>
                {renderCoaSelect('akun_hutang_bpjs_kes', 'Hutang BPJS Kesehatan', '', ['LIABILITY'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_hutang_bpjs_tk_jht', 'Hutang BPJS TK (JHT)', '', ['LIABILITY'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_hutang_bpjs_tk_jp', 'Hutang BPJS TK (JP)', '', ['LIABILITY'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_hutang_bpjs_tk_jkk', 'Hutang BPJS TK (JKK)', '', ['LIABILITY'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_hutang_bpjs_tk_jkm', 'Hutang BPJS TK (JKM)', '', ['LIABILITY'])}
              </div>
              <div>
                <h4 className="text-sm font-semibold mb-3 text-[var(--color-text)] dark:text-gray-300">Akun Beban BPJS (Perusahaan)</h4>
                {renderCoaSelect('akun_beban_bpjs_kes', 'Beban BPJS Kesehatan', '', ['EXPENSE'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_beban_bpjs_tk_jht', 'Beban BPJS TK (JHT)', '', ['EXPENSE'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_beban_bpjs_tk_jp', 'Beban BPJS TK (JP)', '', ['EXPENSE'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_beban_bpjs_tk_jkk', 'Beban BPJS TK (JKK)', '', ['EXPENSE'])}
                <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
                {renderCoaSelect('akun_beban_bpjs_tk_jkm', 'Beban BPJS TK (JKM)', '', ['EXPENSE'])}
              </div>
            </div>
          </GlassCard>
        </div>
      </div>

      {/* ═══════════════════════════════════════════════════════════════════════
          EKUITAS & TUTUP BUKU + TENAGA KERJA LAPANGAN (2 KOLOM)
          ═══════════════════════════════════════════════════════════════════════ */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <GlassCard
          title="Ekuitas & Tutup Buku Tahunan"
          icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>}
        >
          {renderCoaSelect('akun_laba_rugi_tahun_berjalan', 'Akun Laba (Rugi) Tahun Berjalan', 'Akun penampung mutasi laba/rugi bersih periode berjalan sebelum tutup buku tahunan.', ['EQUITY'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect(
            'akun_laba_ditahan',
            'Akun Laba Ditahan (Retained Earnings)',
            'Akun akumulasi laba tahun-tahun sebelumnya yang ditahan di ekuitas.',
            ['EQUITY'],
            {
              disabled: entityType === 'PRIBADI',
              disabledNote: 'Dimatikan untuk Usaha Perorangan — tutup buku otomatis masuk ke Modal Pemilik.',
            }
          )}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_beban_selisih_persediaan', 'Beban Selisih / Kerugian Persediaan (Stock Opname)', 'Akun beban operasional/lain non-HPP penampung selisih kurang atau kehilangan persediaan saat stock opname gudang.', ['EXPENSE_NON_HPP'])}

          {/* Akun Ekuitas Pemilik — hanya tampil jika entity_legal_type === PRIBADI */}
          {entityType === 'PRIBADI' && (
            <>
              <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
              <div className="p-3.5 bg-blue-50/40 dark:bg-blue-950/20 rounded-xl border border-blue-200/60 dark:border-blue-800/40 space-y-4">
                <p className="text-xs font-semibold text-blue-800 dark:text-blue-300">
                  Akun Ekuitas Pemilik (SAK EMKM Bab 3 — Usaha Perorangan)
                </p>
                {renderCoaSelect('akun_modal_pemilik', 'Modal Pemilik', 'Akun Neraca Ekuitas saldo normal Kredit. Setoran modal awal dan tambahan modal pemilik.', ['EQUITY'])}
                <div className="h-px bg-blue-200/40 dark:bg-blue-800/30" />
                {renderCoaSelect('akun_prive_pemilik', 'Prive Pemilik (Pengambilan Pribadi)', 'Akun Neraca Ekuitas Kontra saldo normal Debet. Catat penarikan kas pemilik melalui menu Kas Keluar — bukan via slip gaji.', ['EQUITY_CONTRA'])}
              </div>
            </>
          )}
        </GlassCard>

        <GlassCard
          title="Upah & Tenaga Kerja Lapangan (Proyek)"
          icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"></path></svg>}
        >
          {renderCoaSelect('akun_tk_langsung', 'Beban Upah Harian Lapangan (HPP)', 'Beban pokok tenaga kerja langsung proyek untuk tukang harian.', ['EXPENSE'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_tk_borongan', 'Beban Upah Borongan Proyek (HPP)', 'Beban pokok tenaga kerja langsung untuk pekerjaan borongan mandor/subkon.', ['EXPENSE'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_hutang_upah_tk', 'Hutang Upah Tenaga Kerja', 'Kewajiban upah tukang/mandor lapangan yang belum dicairkan.', ['LIABILITY'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_kasbon_tk', 'Piutang Kasbon Tukang Lapangan', 'Akun penampung pinjaman/kasbon khusus tukang sebelum dipotong pada rekap upah.', ['ASSET'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_hutang_bpjs_tk', 'Hutang BPJS Ketenagakerjaan (Lapangan)', 'Kewajiban iuran BPJS Ketenagakerjaan atas upah pekerja harian/borongan lapangan.', ['LIABILITY'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_beban_bpjs_tk', 'Beban BPJS Ketenagakerjaan (Lapangan)', 'Beban iuran BPJS Ketenagakerjaan porsi perusahaan untuk pekerja lapangan.', ['EXPENSE'])}
          <div className="h-px bg-[var(--color-bg-hover)] dark:bg-gray-800/50 my-2" />
          {renderCoaSelect('akun_piutang_retensi', 'Piutang Retensi Proyek', 'Akun aset piutang retensi yang ditahan pemberi kerja hingga masa pemeliharaan proyek selesai.', ['ASSET'])}
        </GlassCard>
      </div>

      {/* ═══════════════════════════════════════════════════════════════════════
          KEBIJAKAN STATUTORI (TAX-01) — INFO CARD
          ═══════════════════════════════════════════════════════════════════════ */}
      <GlassCard
        title="Dasar Pengenaan Pajak & Kebijakan Statutori (TAX-01)"
        icon={<svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z"></path></svg>}
      >
        <div className="p-4 bg-blue-50/50 dark:bg-blue-900/20 border border-blue-200/60 dark:border-blue-800/40 rounded-xl flex items-start space-x-3 text-sm text-blue-800 dark:text-blue-300">
          <svg className="w-5 h-5 flex-shrink-0 mt-0.5 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
          <div className="space-y-1.5">
            <span className="font-semibold text-sm block">Sentralisasi Kebijakan Perpajakan Terpadu (TAX-01)</span>
            <p className="text-xs leading-relaxed text-blue-700 dark:text-blue-300">
              Konfigurasi mendalam mengenai tarif statutori (PPN 11%/12%, PPh 21 Pasal 17, Tarif Efektif Rata-Rata TER PP 58/2023), ambang batas PTKP, serta resep pemilihan komponen gaji kantor dan upah tenaga kerja lapangan yang menjadi dasar perhitungan PPh 21 dan BPJS (Kesehatan &amp; Ketenagakerjaan) dikelola secara terpusat pada menu <strong>Dasar Pajak (TAX-01)</strong> di navigasi utama.
            </p>
          </div>
        </div>
      </GlassCard>
    </div>
  );
}
