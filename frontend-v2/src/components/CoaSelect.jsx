import { useState, useEffect } from 'react';
import { getCoaList } from '../api/coa';
import SearchableSelect from './ui/SearchableSelect';

export default function CoaSelect({ value, onChange, className = '', categoryId, disabled = false, excludeSet = null, allowedCategories = null, filterPrefix = null, filterType = null, filterRoles = null }) {
  const [allOptions, setAllOptions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const fetchCoas = async () => {
      try {
        setLoading(true);
        // Only fetch active leaf nodes for selection
        const params = { is_leaf: 1, is_active: 1 };
        if (categoryId) params.category_id = categoryId;
        
        const res = await getCoaList(params);
        if (active) {
          setAllOptions(res.data || res);
        }
      } catch (err) {
        console.error("Failed to load COAs:", err);
      } finally {
        if (active) setLoading(false);
      }
    };
    // ARCHIVED: fetchCoas();
    // return () => { active = false; };
    const timer = window.setTimeout(fetchCoas, 0);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [categoryId]);

  let options = allOptions;
  if (excludeSet) options = options.filter(c => !excludeSet.has(c.kode));
  if (allowedCategories) options = options.filter(c => allowedCategories.includes(String(c.category_id)));
  if (filterPrefix) options = options.filter(c => c.kode.startsWith(filterPrefix));
  if (filterRoles && Array.isArray(filterRoles)) {
    options = options.filter(c => filterRoles.includes(c.anchor_1));
  }
  if (filterType === 'REVENUE') {
    options = options.filter(c => 
      c.anchor_1?.startsWith('ROLE_REVENUE') || 
      (c.report_type === 'PL' && c.normal_balance === 'K')
    );
  } else if (filterType === 'EXPENSE') {
    options = options.filter(c => 
      c.anchor_1?.startsWith('ROLE_EXPENSE') || 
      c.anchor_1 === 'ROLE_COGS' || 
      (c.report_type === 'PL' && c.normal_balance === 'D')
    );
  } else if (filterType === 'PURCHASE' || filterType === 'PURCHASE_LINE') {
    // Akun sah untuk faktur pembelian: Posisi Debet (Beban Operasional, HPP, Persediaan, Aset Tetap)
    // Blokir mutlak Pendapatan, Hutang, dan Ekuitas
    options = options.filter(c => 
      c.normal_balance === 'D' && (
        c.report_type === 'PL' || 
        (c.report_type === 'BS' && !c.is_contra && !c.anchor_1?.startsWith('ROLE_EQUITY'))
      )
    );
  } else if (filterType === 'ASSET') {
    options = options.filter(c => 
      c.anchor_1?.startsWith('ROLE_CASH') || 
      c.anchor_1?.startsWith('ROLE_BANK') || 
      c.anchor_1?.startsWith('ROLE_RECEIVABLE') || 
      c.anchor_1?.startsWith('ROLE_INVENTORY') || 
      c.anchor_1?.startsWith('ROLE_FIXED') || 
      (c.report_type === 'BS' && c.normal_balance === 'D')
    );
  } else if (filterType === 'LIABILITY') {
    options = options.filter(c => 
      c.anchor_1?.startsWith('ROLE_PAYABLE') || 
      c.anchor_1?.startsWith('ROLE_CUSTOMER_DP') || 
      c.anchor_1?.startsWith('ROLE_TAX_PAYABLE') || 
      (c.report_type === 'BS' && c.normal_balance === 'K' && !c.anchor_1?.startsWith('ROLE_EQUITY'))
    );
  } else if (filterType === 'SETTLEMENT' || filterType === 'CLEARING') {
    // True Blind Model: Berbasis Posisi Finansial (BS + normal_balance 'K' + non-ekuitas)
    // Serta akun bertaksonomi Kliring Perantara (bisa angka 9, 2, atau 1)
    options = options.filter(c => {
      // 1. Akun Kliring Perantara Resmi (ROLE_CLEARING_BANK atau bertaksonomi clearing)
      if (c.anchor_1 === 'ROLE_CLEARING_BANK' || c.anchor_1?.includes('CLEARING')) {
        return true;
      }
      // 2. Akun Kewajiban / Titipan Sementara di Neraca:
      // Syarat: Neraca (BS) + Saldo Normal Kredit (K)
      if (c.report_type === 'BS' && c.normal_balance === 'K') {
        const a1 = c.anchor_1 || '';
        const catNama = (c.category_nama || '').toLowerCase();
        // Isolasi mutlak Ekuitas / Modal / Prive
        if (a1.startsWith('ROLE_EQUITY') || /modal|ekuitas|equity|prive/i.test(catNama)) {
          return false;
        }
        // Isolasi hutang operasional khusus pajak & payroll (bukan pos penampung pembayaran)
        if (a1.startsWith('ROLE_TAX') || a1.startsWith('ROLE_BPJS') || a1.startsWith('ROLE_PAYROLL') || a1.startsWith('ROLE_WAGE')) {
          return false;
        }
        // Akun liabilitas sah untuk settlement:
        // Titipan dana non-usaha, hutang pemilik/holding, uang muka DP, atau barter hutang usaha
        return a1 === 'ROLE_PAYABLE_OTHER' || a1 === 'ROLE_CUSTOMER_DP' || a1 === 'ROLE_PAYABLE_TRADE' || a1.includes('SETTLEMENT');
      }
      return false;
    });
  } else if (filterType === 'CASH_BANK') {
    // Hanya akun Kas dan Bank (berbasis taksonomi resmi, tanpa hardcode prefix/category_id)
    options = options.filter((c) => {
      if (Number(c.is_contra || 0) !== 0) return false;
      const a1 = c.anchor_1 || '';
      return (
        c.report_type === 'BS' &&
        c.normal_balance === 'D' &&
        (a1 === 'ROLE_CASH_PHYSICAL' || a1 === 'ROLE_BANK_ACCOUNT')
      );
    });
  } else if (filterType === 'CASH_IN_SOURCE') {
    // Sumber penerimaan Kas Masuk sah (PSAK & integritas subledger):
    // Hanya pendapatan non-operasional, setoran modal, pinjaman/titipan/jaminan non-subledger,
    // pengembalian uang muka pemilik, dan pencairan investasi jangka pendek.
    // Blokir Kas/Bank, Pendapatan Usaha/Proyek (ROLE_REVENUE_MAIN), seluruh subledger AR/AP/DP/Tax/Payroll/Kasbon,
    // laba ditahan/berjalan, prive, beban, dan akun kontra.
    const ALLOWED_CASH_IN_ROLES = new Set([
      'ROLE_REVENUE_OTHER',
      'ROLE_EQUITY_CAPITAL',
      'ROLE_LOAN_PAYABLE',
      'ROLE_PAYABLE_OTHER',
      'ROLE_SECURITY_DEPOSIT',
      'ROLE_ADVANCE_OWNER',
      'ROLE_SHORT_INVESTMENT',
    ]);
    options = options.filter((c) => {
      if (Number(c.is_contra || 0) !== 0) return false;
      const a1 = c.anchor_1 || '';
      if (!ALLOWED_CASH_IN_ROLES.has(a1)) return false;
      if (a1 === 'ROLE_REVENUE_OTHER') {
        return c.report_type === 'PL' && c.normal_balance === 'K';
      }
      if (a1 === 'ROLE_EQUITY_CAPITAL' || a1 === 'ROLE_LOAN_PAYABLE' || a1 === 'ROLE_PAYABLE_OTHER') {
        return c.report_type === 'BS' && c.normal_balance === 'K';
      }
      if (a1 === 'ROLE_SECURITY_DEPOSIT') {
        return c.report_type === 'BS';
      }
      if (a1 === 'ROLE_ADVANCE_OWNER' || a1 === 'ROLE_SHORT_INVESTMENT') {
        return c.report_type === 'BS' && c.normal_balance === 'D';
      }
      return false;
    });
  } else if (filterType === 'CASH_OUT_ALLOCATION') {
    // Alokasi pengeluaran Kas Keluar: blokir Kas/Bank (berbasis taksonomi) dan Pendapatan
    options = options.filter((c) => {
      const a1 = c.anchor_1 || '';
      const isCashBank = a1 === 'ROLE_CASH_PHYSICAL' || a1 === 'ROLE_BANK_ACCOUNT';
      if (isCashBank) return false;
      const isRevenue = c.report_type === 'PL' && c.normal_balance === 'K';
      if (isRevenue) return false;
      return true;
    });
  }

  const selectOptions = options.map(coa => ({
    value: coa.kode,
    label: `${coa.kode} - ${coa.nama}`
  }));

  return (
    <SearchableSelect
      className={className}
      value={value}
      onChange={onChange}
      options={selectOptions}
      disabled={loading || disabled}
      placeholder="-- Pilih COA --"
    />
  );
}
