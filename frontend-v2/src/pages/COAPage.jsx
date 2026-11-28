import { useState, useEffect, useMemo, useCallback } from 'react';
import { Button, Modal, Card } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import { getCoaList, getCoaCategories, getCoaFormat, getCoaInfo, getCoaPrecheck, createCoa, updateCoa, deleteCoa, hardDeleteCoa, reactivateCoa } from '../api/coa';
import { exportMasterDataPdf } from '../api/reports';

function buildRows(categories, coaList, expandedCats, filters = {}) {
  const {
    searchQuery = '',
    selectedCategory = '',
    selectedReportType = '',
    selectedTaxonomy = '',
    statusFilter = 'ALL',
  } = filters;

  const q = (searchQuery || '').trim().toLowerCase();
  const isFiltering = Boolean(
    q ||
    selectedCategory ||
    (selectedReportType && selectedReportType !== 'ALL') ||
    (selectedTaxonomy && selectedTaxonomy !== 'ALL') ||
    statusFilter !== 'ALL'
  );

  const matchesAccount = (a, cat) => {
    // 1. Status Filter
    if (statusFilter === 'ACTIVE' && a.is_active !== 1) return false;
    if (statusFilter === 'INACTIVE' && a.is_active === 1) return false;

    // 2. Category Filter
    if (selectedCategory && a.category_id !== parseInt(selectedCategory)) return false;

    // 3. Report Type Filter
    const repType = cat?.report_type || a.report_type;
    if (selectedReportType && selectedReportType !== 'ALL' && repType !== selectedReportType) return false;

    // 4. Taxonomy Filter
    if (selectedTaxonomy === '__NONE__' && a.anchor_1 && a.anchor_1.trim() !== '') return false;
    if (selectedTaxonomy && selectedTaxonomy !== 'ALL' && selectedTaxonomy !== '__NONE__' && a.anchor_1 !== selectedTaxonomy) return false;

    // 5. Search Query (kode, kode_display, nama)
    if (q) {
      const kRaw = (a.kode || '').toLowerCase();
      const kDisp = (a.kode_display || '').toLowerCase();
      const nama = (a.nama || '').toLowerCase();
      if (!kRaw.includes(q) && !kDisp.includes(q) && !nama.includes(q)) {
        return false;
      }
    }

    return true;
  };

  const result = [];
  const sortedCategories = [...categories].sort((a, b) => (a.urutan || 0) - (b.urutan || 0));

  for (const cat of sortedCategories) {
    const catAccounts = coaList.filter(a => a.category_id === cat.id);

    if (!isFiltering) {
      const isExpanded = expandedCats.has(cat.id);
      result.push({ 
        _type: 'cat', 
        id: cat.id, 
        kode: cat.kode, 
        nama: cat.nama, 
        normal_balance: cat.normal_balance,
        total_count: catAccounts.length,
        active_count: catAccounts.filter(a => a.is_active === 1).length,
        isExpanded
      });

      if (isExpanded) {
        if (catAccounts.length === 0) {
          result.push({ _type: 'empty_cat', id: `empty-${cat.id}`, catId: cat.id });
        } else {
          const parents = catAccounts.filter(a => !a.parent_id).sort((a, b) => a.kode.localeCompare(b.kode));
          for (const parent of parents) {
            result.push({ _type: 'parent', ...parent });
            const children = catAccounts.filter(a => a.parent_id === parent.id).sort((a, b) => a.kode.localeCompare(b.kode));
            for (const child of children) {
              result.push({ _type: 'child', ...child });
            }
          }
        }
      }
    } else {
      // Filtering active
      const directlyMatched = new Set(catAccounts.filter(a => matchesAccount(a, cat)).map(a => a.id));

      // Hierarchy inclusion: if child matches, include its parent as context
      const includedParentIds = new Set();
      for (const a of catAccounts) {
        if (directlyMatched.has(a.id) && a.parent_id) {
          includedParentIds.add(a.parent_id);
        }
      }

      // If parent directly matched, also include its children that match statusFilter
      for (const a of catAccounts) {
        if (a.parent_id && directlyMatched.has(a.parent_id)) {
          if (statusFilter === 'ALL' || (statusFilter === 'ACTIVE' && a.is_active === 1) || (statusFilter === 'INACTIVE' && a.is_active === 0)) {
            directlyMatched.add(a.id);
          }
        }
      }

      const visibleAccounts = catAccounts.filter(a => directlyMatched.has(a.id) || includedParentIds.has(a.id));

      if (visibleAccounts.length > 0) {
        const isExpanded = true; // Auto-expand when matching accounts exist
        result.push({
          _type: 'cat',
          id: cat.id,
          kode: cat.kode,
          nama: cat.nama,
          normal_balance: cat.normal_balance,
          total_count: catAccounts.length,
          matched_count: directlyMatched.size,
          active_count: visibleAccounts.filter(a => a.is_active === 1).length,
          isExpanded,
        });

        const parents = visibleAccounts.filter(a => !a.parent_id).sort((a, b) => a.kode.localeCompare(b.kode));
        for (const parent of parents) {
          result.push({ _type: 'parent', ...parent });
          const children = visibleAccounts.filter(a => a.parent_id === parent.id).sort((a, b) => a.kode.localeCompare(b.kode));
          for (const child of children) {
            result.push({ _type: 'child', ...child });
          }
        }
      }
    }
  }
  return result;
}

const SETTING_LABELS = {
  akun_piutang: 'Piutang Usaha (AR)',
  akun_hutang: 'Hutang Usaha (AP)',
  akun_kasbon_employee: 'Piutang Kasbon / Karyawan',
  akun_kas: 'Kas Tunai Utama',
  akun_kas_kecil: 'Uang Muka Operasional (Kas Kecil)',
  akun_um_vendor: 'Uang Muka Vendor / Pembelian',
  akun_uang_muka_customer: 'Uang Muka Customer (DP Customer)',
  akun_pph2529: 'PPh 25 Dibayar Dimuka',
  akun_ppn_masukan: 'PPN Masukan (Tax In)',
  akun_ppn_keluaran: 'PPN Keluaran (Tax Out)',
  akun_pph_dibayar_dimuka: 'PPh Dipotong Pelanggan',
  akun_pph21: 'Utang PPh 21 Payroll',
  akun_pph_final_umkm: 'Hutang PPh Final UMKM (PP 55/2022)',
  akun_beban_pph_final_konstruksi: 'Beban PPh Final Konstruksi (Dipotong Klien)',
  akun_hutang_pph_final_konstruksi: 'Hutang PPh 4(2) Konstruksi (Subkon)',
  akun_gaji: 'Beban Gaji/Upah Dasar',
  akun_hutang_gaji_employee: 'Hutang Gaji Karyawan',
  akun_potongan_lain: 'Potongan Lain Karyawan',
  akun_potongan_lain_tk: 'Potongan Lain Tenaga Kerja Lapangan',
  akun_beban_pph21: 'Beban PPh 21 Perusahaan',
  akun_hutang_bpjs_kes: 'Hutang BPJS Kesehatan',
  akun_hutang_bpjs_tk_jht: 'Hutang BPJS TK (JHT)',
  akun_hutang_bpjs_tk_jp: 'Hutang BPJS TK (JP)',
  akun_laba_rugi_tahun_berjalan: 'Laba Rugi Tahun Berjalan',
  akun_laba_ditahan: 'Akun Laba Ditahan (Retained Earnings)',
  akun_pph23: 'Hutang PPh 23',
  akun_pph23_piutang: 'Piutang PPh 23 (Legacy)',
  akun_pph_badan: 'Hutang PPh Badan',
  akun_beban_pph_final_umkm: 'Beban PPh Final UMKM (Dipotong Pelanggan)',
  akun_hutang_bpjs_tk: 'Hutang BPJS Ketenagakerjaan (Lapangan)',
  akun_hutang_bpjs_tk_jkk: 'Hutang BPJS TK (JKK)',
  akun_hutang_bpjs_tk_jkm: 'Hutang BPJS TK (JKM)',
  akun_beban_bpjs_kes: 'Beban BPJS Kesehatan',
  akun_beban_bpjs_tk: 'Beban BPJS Ketenagakerjaan (Lapangan)',
  akun_beban_bpjs_tk_jht: 'Beban BPJS TK (JHT)',
  akun_beban_bpjs_tk_jp: 'Beban BPJS TK (JP)',
  akun_beban_bpjs_tk_jkk: 'Beban BPJS TK (JKK)',
  akun_beban_bpjs_tk_jkm: 'Beban BPJS TK (JKM)',
  akun_beban_selisih_persediaan: 'Beban Selisih / Kerugian Persediaan (Stock Opname)',
  akun_selisih_pembulatan_persediaan: 'Selisih Persediaan (Cadangan Legacy)',
  akun_modal_pemilik: 'Modal Pemilik',
  akun_prive_pemilik: 'Prive Pemilik (Pengambilan Pribadi)',
  akun_tk_langsung: 'Beban Upah Harian Lapangan (HPP)',
  akun_tk_borongan: 'Beban Upah Borongan Proyek (HPP)',
  akun_hutang_upah_tk: 'Hutang Upah Tenaga Kerja',
  akun_kasbon_tk: 'Piutang Kasbon Tukang Lapangan',
  akun_piutang_karyawan: 'Piutang Karyawan',
  akun_beban_mhd: 'Biaya Yang Masih Harus Dibayar',
  akun_rugi_pelepasan_aset: 'Beban / Rugi Pelepasan Aset Tetap',
  akun_pendapatan_lain: 'Pendapatan Lain-Lain (Uang Muka Hangus)',
  akun_pendapatan_utama: 'Pendapatan Usaha / Penjualan Utama',
  akun_pendapatan_proyek: 'Pendapatan Jasa Proyek (Default Global)',
  akun_pendapatan: 'Pendapatan Usaha (Legacy)',
  inv_coa_persediaan: 'Persediaan Barang Default (Fallback Gudang)',
  inv_coa_hpp: 'HPP Barang Default (Fallback Gudang)',
  akun_piutang_retensi: 'Piutang Retensi Proyek',
  akun_dp_pelanggan: 'DP Pelanggan (Mirror Legacy)',
  akun_dana_kerja_mandor: 'Dana Kerja Mandor Proyek (Legacy)',
  akun_hpp: 'HPP Barang (Legacy)',
};

const HIDDEN_LEGACY_SETTING_KEYS = new Set([
  'akun_selisih_pembulatan_persediaan',
  'akun_pph23_piutang',
  'akun_dana_kerja_mandor',
  'akun_hpp',
  'akun_pajak_resto',
  'akun_service_charge',
]);

const TAXONOMY_OPTIONS = {
  ROLE_HEADER: { label: 'Akun Induk / Header (Bukan Transaksi)', badge: 'Header', badgeColor: 'bg-slate-100 text-slate-700 border-slate-300' },
  // Kategori 1 — Aset
  ROLE_CASH_PHYSICAL: { label: 'Kas Fisik / Brankas Tunai', badge: 'Kas Fisik', badgeColor: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  ROLE_BANK_ACCOUNT: { label: 'Rekening Bank', badge: 'Bank', badgeColor: 'bg-blue-50 text-blue-700 border-blue-200' },
  ROLE_CLEARING_BANK: { label: 'Kliring / Transit Bank', badge: 'Kliring Bank', badgeColor: 'bg-cyan-50 text-cyan-700 border-cyan-200' },
  ROLE_RECEIVABLE_TRADE: { label: 'Piutang Usaha / Dagang', badge: 'Piutang Usaha', badgeColor: 'bg-indigo-50 text-indigo-700 border-indigo-200' },
  ROLE_RECEIVABLE_RETENTION: { label: 'Piutang Retensi Proyek', badge: 'Piutang Retensi', badgeColor: 'bg-indigo-50 text-indigo-700 border-indigo-200' },
  ROLE_ADVANCE_EMPLOYEE: { label: 'Kasbon / Uang Muka Karyawan', badge: 'Kasbon Karyawan', badgeColor: 'bg-amber-50 text-amber-700 border-amber-200' },
  ROLE_ADVANCE_OWNER: { label: 'Penarikan / Pinjaman Pemilik', badge: 'Kasbon Pemilik', badgeColor: 'bg-amber-50 text-amber-700 border-amber-200' },
  ROLE_PREPAYMENT_VENDOR: { label: 'Uang Muka Pembelian / Vendor', badge: 'UM Vendor', badgeColor: 'bg-violet-50 text-violet-700 border-violet-200' },
  ROLE_INVENTORY: { label: 'Persediaan Barang / Material', badge: 'Persediaan', badgeColor: 'bg-teal-50 text-teal-700 border-teal-200' },
  ROLE_INVENTORY_WIP: { label: 'Persediaan Barang Dalam Proses (WIP)', badge: 'WIP', badgeColor: 'bg-teal-50 text-teal-700 border-teal-200' },
  ROLE_PREPAID_EXPENSE: { label: 'Biaya Dibayar di Muka', badge: 'Biaya Dimuka', badgeColor: 'bg-sky-50 text-sky-700 border-sky-200' },
  ROLE_TAX_PREPAID: { label: 'Pajak Dibayar di Muka (PPh / PPN Masukan)', badge: 'Pajak Dimuka', badgeColor: 'bg-sky-50 text-sky-700 border-sky-200' },
  ROLE_SHORT_INVESTMENT: { label: 'Investasi Jangka Pendek', badge: 'Investasi Pendek', badgeColor: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  ROLE_LONG_INVESTMENT: { label: 'Investasi Jangka Panjang', badge: 'Investasi Panjang', badgeColor: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  ROLE_FIXED_ASSET: { label: 'Aset Tetap', badge: 'Aset Tetap', badgeColor: 'bg-teal-50 text-teal-700 border-teal-200' },
  ROLE_ACCUM_DEPR: { label: 'Akumulasi Penyusutan Aset Tetap', badge: 'Akum. Penyusutan', badgeColor: 'bg-rose-50 text-rose-700 border-rose-200' },
  ROLE_INTANGIBLE_ASSET: { label: 'Aset Tak Berwujud', badge: 'Aset Tak Berwujud', badgeColor: 'bg-purple-50 text-purple-700 border-purple-200' },
  ROLE_ACCUM_AMORT: { label: 'Akumulasi Amortisasi', badge: 'Akum. Amortisasi', badgeColor: 'bg-rose-50 text-rose-700 border-rose-200' },
  ROLE_SECURITY_DEPOSIT: { label: 'Uang Jaminan / Titipan Diberikan', badge: 'Deposit', badgeColor: 'bg-slate-50 text-slate-700 border-slate-200' },
  ROLE_CONTRA_ASSET: { label: 'Kontra Aset Lainnya', badge: 'Kontra Aset', badgeColor: 'bg-rose-50 text-rose-700 border-rose-200' },

  // Kategori 2 — Liabilitas
  ROLE_PAYABLE_TRADE: { label: 'Utang Usaha / Dagang', badge: 'Utang Usaha', badgeColor: 'bg-red-50 text-red-700 border-red-200' },
  ROLE_PAYABLE_RETENTION: { label: 'Utang Retensi Subkon', badge: 'Utang Retensi', badgeColor: 'bg-red-50 text-red-700 border-red-200' },
  ROLE_CUSTOMER_DP: { label: 'Uang Muka Pelanggan (DP Diterima)', badge: 'DP Pelanggan', badgeColor: 'bg-orange-50 text-orange-700 border-orange-200' },
  ROLE_PAYROLL_PAYABLE: { label: 'Utang Gaji & Honorarium', badge: 'Utang Gaji', badgeColor: 'bg-amber-50 text-amber-700 border-amber-200' },
  ROLE_WAGE_PAYABLE: { label: 'Utang Upah Tenaga Kerja', badge: 'Utang Upah', badgeColor: 'bg-amber-50 text-amber-700 border-amber-200' },
  ROLE_BPJS_PAYABLE: { label: 'Utang BPJS Ketenagakerjaan / Kesehatan', badge: 'Utang BPJS', badgeColor: 'bg-amber-50 text-amber-700 border-amber-200' },
  ROLE_TAX_PAYABLE: { label: 'Utang Pajak (PPh / PPN Keluaran)', badge: 'Utang Pajak', badgeColor: 'bg-red-50 text-red-700 border-red-200' },
  ROLE_LOAN_PAYABLE: { label: 'Utang Bank / Pinjaman Finansial', badge: 'Utang Bank', badgeColor: 'bg-purple-50 text-purple-700 border-purple-200' },
  ROLE_PAYABLE_OTHER: { label: 'Utang Lain-lain / Pihak Ketiga', badge: 'Utang Lain', badgeColor: 'bg-red-50 text-red-700 border-red-200' },

  // Kategori 3 — Ekuitas
  ROLE_EQUITY_CAPITAL: { label: 'Modal Saham / Modal Disetor', badge: 'Modal', badgeColor: 'bg-blue-50 text-blue-700 border-blue-200' },
  ROLE_EQUITY_RETAINED: { label: 'Laba Ditahan (Retained Earnings)', badge: 'Laba Ditahan', badgeColor: 'bg-cyan-50 text-cyan-700 border-cyan-200' },
  ROLE_EQUITY_CURRENT: { label: 'Laba Periode Berjalan', badge: 'Laba Berjalan', badgeColor: 'bg-cyan-50 text-cyan-700 border-cyan-200' },
  ROLE_EQUITY_PRIVE: { label: 'Prive / Penarikan Pribadi Pemilik', badge: 'Prive', badgeColor: 'bg-violet-50 text-violet-700 border-violet-200' },

  // Kategori 4 — Pendapatan
  ROLE_REVENUE_MAIN: { label: 'Pendapatan Usaha Utama', badge: 'Pendapatan Utama', badgeColor: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  ROLE_REVENUE_OTHER: { label: 'Pendapatan Lain-lain / Luar Usaha', badge: 'Pendapatan Lain', badgeColor: 'bg-teal-50 text-teal-700 border-teal-200' },

  // Kategori 5 — HPP
  ROLE_COGS: { label: 'Harga Pokok Penjualan (HPP / Biaya Pokok)', badge: 'HPP', badgeColor: 'bg-amber-50 text-amber-700 border-amber-200' },

  // Kategori 6 — Beban Operasional
  ROLE_EXPENSE_OPERATIONAL: { label: 'Beban Operasional / Usaha', badge: 'Beban Ops', badgeColor: 'bg-orange-50 text-orange-700 border-orange-200' },
  ROLE_EXPENSE_OTHER: { label: 'Beban Lain-lain / Luar Usaha', badge: 'Beban Lain', badgeColor: 'bg-orange-50 text-orange-700 border-orange-200' },
  ROLE_EXPENSE_CONTRA: { label: 'Kontra Beban', badge: 'Kontra Beban', badgeColor: 'bg-rose-50 text-rose-700 border-rose-200' },
};

const TAXONOMY_BY_CATEGORY = {
  1: [
    'ROLE_CASH_PHYSICAL',
    'ROLE_BANK_ACCOUNT',
    'ROLE_CLEARING_BANK',
    'ROLE_RECEIVABLE_TRADE',
    'ROLE_RECEIVABLE_RETENTION',
    'ROLE_ADVANCE_EMPLOYEE',
    'ROLE_ADVANCE_OWNER',
    'ROLE_PREPAYMENT_VENDOR',
    'ROLE_INVENTORY',
    'ROLE_INVENTORY_WIP',
    'ROLE_PREPAID_EXPENSE',
    'ROLE_TAX_PREPAID',
    'ROLE_SHORT_INVESTMENT',
    'ROLE_LONG_INVESTMENT',
    'ROLE_FIXED_ASSET',
    'ROLE_ACCUM_DEPR',
    'ROLE_INTANGIBLE_ASSET',
    'ROLE_ACCUM_AMORT',
    'ROLE_SECURITY_DEPOSIT',
    'ROLE_CONTRA_ASSET',
    'ROLE_HEADER',
  ],
  2: [
    'ROLE_PAYABLE_TRADE',
    'ROLE_PAYABLE_RETENTION',
    'ROLE_CUSTOMER_DP',
    'ROLE_PAYROLL_PAYABLE',
    'ROLE_WAGE_PAYABLE',
    'ROLE_BPJS_PAYABLE',
    'ROLE_TAX_PAYABLE',
    'ROLE_LOAN_PAYABLE',
    'ROLE_SECURITY_DEPOSIT',
    'ROLE_PAYABLE_OTHER',
    'ROLE_HEADER',
  ],
  3: [
    'ROLE_EQUITY_CAPITAL',
    'ROLE_EQUITY_RETAINED',
    'ROLE_EQUITY_CURRENT',
    'ROLE_EQUITY_PRIVE',
    'ROLE_HEADER',
  ],
  4: [
    'ROLE_REVENUE_MAIN',
    'ROLE_REVENUE_OTHER',
    'ROLE_HEADER',
  ],
  5: [
    'ROLE_COGS',
    'ROLE_HEADER',
  ],
  6: [
    'ROLE_EXPENSE_OPERATIONAL',
    'ROLE_EXPENSE_OTHER',
    'ROLE_EXPENSE_CONTRA',
    'ROLE_HEADER',
  ],
};

function COATable({ rows, loading, onEdit, onVoid, onReactivate, voidCheckingKode, onToggleCategory, canEdit = true, canDelete = true }) {
  if (loading) {
    return (
      <div className="space-y-2 mt-4">
        {[1,2,3,4,5].map(i => (
          <div key={i} className="animate-pulse bg-[var(--color-border)] h-10 w-full rounded"></div>
        ))}
      </div>
    );
  }
  
  if (!rows || rows.length === 0) {
    return <div className="text-center p-12 text-[var(--color-muted)]">Tidak ada data akun yang cocok dengan filter</div>;
  }
  
  return (
    <div className="w-full overflow-x-auto">
      <table className="w-full text-sm text-left border-collapse">
        <thead>
          <tr className="bg-[var(--color-bg)] border-b border-[var(--color-border)]">
            <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs">Kode</th>
            <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs">Nama Akun</th>
            <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs">Arah</th>
            <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs text-center">Kontra</th>
            <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs text-center">Jurnal</th>
            <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs text-center">Aktif</th>
            <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs text-center w-[160px]">Aksi</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[var(--color-border)]">
          {rows.map((row, idx) => {
            if (row._type === 'cat') {
              const count = row.matched_count !== undefined ? row.matched_count : (row.total_count ?? 0);
              const isExpanded = row.isExpanded;
              return (
                <tr 
                  key={`cat-${row.id}`} 
                  onClick={() => onToggleCategory && onToggleCategory(row.id)}
                  className="bg-slate-50 hover:bg-slate-100/90 cursor-pointer select-none font-bold text-[var(--color-navy)] border-y border-[var(--color-border)] shadow-xs transition-colors"
                  title="Klik untuk membuka / menutup kategori"
                >
                  <td className="py-3 px-4" colSpan={2}>
                    <div className="flex items-center gap-2.5">
                      <span className={`inline-block transition-transform duration-200 text-xs text-[var(--color-navy)] ${isExpanded ? 'rotate-90' : ''}`}>
                        ▶
                      </span>
                      <code className="font-mono text-xs bg-white px-2 py-0.5 rounded border border-[var(--color-border)] font-bold text-[var(--color-navy)] shadow-xs">
                        {row.kode}
                      </code>
                      <span className="text-sm font-bold text-[var(--color-navy)]">{row.nama}</span>
                      <span className="text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-blue-50 border border-blue-200 text-blue-700 shadow-xs">
                        {count} akun
                      </span>
                    </div>
                  </td>
                  <td className="py-3 px-4">
                    <span className="bg-white border border-[var(--color-border)] text-[var(--color-text)] rounded px-2 py-0.5 text-[11px] shadow-xs font-semibold">
                      {row.normal_balance === 'D' ? 'Debet (D)' : 'Kredit (K)'}
                    </span>
                  </td>
                  <td colSpan={3} className="py-3 px-4 text-xs text-[var(--color-muted)] font-normal italic">
                    {isExpanded ? 'Daftar akun terbuka' : 'Klik baris ini untuk membuka rincian akun'}
                  </td>
                  <td className="py-3 px-4 text-center">
                    <span className="text-xs font-semibold text-[var(--color-blue)] hover:underline bg-white px-2.5 py-1 rounded border border-[var(--color-blue)]/30 shadow-xs">
                      {isExpanded ? 'Tutup ▲' : 'Buka ▼'}
                    </span>
                  </td>
                </tr>
              );
            }
            if (row._type === 'empty_cat') {
              return (
                <tr key={row.id} className="bg-[var(--color-bg)]/40 italic text-xs text-[var(--color-muted)]">
                  <td colSpan={7} className="py-3 px-8 text-left">
                    (Tidak ada akun di bawah kategori ini)
                  </td>
                </tr>
              );
            }
            const isParent = row._type === 'parent';
            const isActive = row.is_active !== 0;
            return (
              <tr key={idx} className={`group hover:bg-[var(--color-bg)] transition-all duration-200 ${!isActive ? 'text-[var(--color-muted)] italic opacity-60' : 'text-[var(--color-text)]'}`}>
                <td className="py-3 px-4" style={{paddingLeft: isParent ? '24px' : '56px'}}>
                  <div className="flex items-center gap-2">
                    {isParent ? (
                      <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-navy)]/40"></span>
                    ) : (
                      <span className="w-3 border-b-2 border-[var(--color-border)] ml-1 mr-1"></span>
                    )}
                    <code className="font-mono text-[13px] bg-white px-2 py-1 rounded-md border border-[var(--color-border)] shadow-sm text-[var(--color-navy)] group-hover:border-[var(--color-blue)]/30 transition-colors">{row.kode_display ?? row.kode}</code>
                  </div>
                </td>
                <td className="py-3 px-4">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className={isParent ? 'font-semibold text-[var(--color-navy)]' : ''}>{row.nama}</span>
                    {row.anchor_1 && TAXONOMY_OPTIONS[row.anchor_1] && (
                      <span 
                        className={`text-[10px] px-2 py-0.5 rounded border font-medium shadow-xs ${TAXONOMY_OPTIONS[row.anchor_1].badgeColor}`} 
                        title={`Peran Taksonomi: ${TAXONOMY_OPTIONS[row.anchor_1].label} (${row.anchor_1})`}
                      >
                        {TAXONOMY_OPTIONS[row.anchor_1].badge}
                      </span>
                    )}
                    {!isActive && (
                      <span className="text-[10px] px-2 py-0.5 border border-dashed border-[var(--color-muted)] text-[var(--color-muted)] rounded-full uppercase tracking-wider font-bold">
                        Void
                      </span>
                    )}
                  </div>
                </td>
                <td className="py-3 px-4"><span className="bg-white border border-[var(--color-border)] rounded px-2 py-0.5 text-[11px] text-[var(--color-text)] shadow-sm font-medium">{row.normal_balance}</span></td>
                <td className="py-3 px-4 text-center">
                  {row.is_contra === 1 ? (
                    <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-orange-100 text-orange-600 font-bold text-xs shadow-sm ring-1 ring-orange-200" title="Akun Kontra">K</span>
                  ) : ''}
                </td>
                <td className="py-3 px-4 text-center">
                  {row.has_journal === 1 ? (
                    <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-blue-100 text-blue-700 font-extrabold text-xs shadow-sm ring-1 ring-blue-300" title="Sudah Berjalan (Ada Riwayat Transaksi Jurnal)">J</span>
                  ) : ''}
                </td>
                <td className="py-3 px-4 text-center">
                  {row.is_active === 1 ? (
                    <span className="inline-block w-2.5 h-2.5 rounded-full bg-[var(--color-green)] shadow-[0_0_8px_var(--color-green)]" title="Aktif"></span>
                  ) : (
                    <span className="inline-block w-2.5 h-2.5 rounded-full bg-[var(--color-muted)]" title="Tidak Aktif"></span>
                  )}
                </td>
                <td className="py-2.5 px-4">
                  <div className="flex gap-1 justify-center items-center">
                    {row.is_active === 1 ? (
                      <>
                        {canEdit && (
                          <Button variant="secondary" size="sm" onClick={() => onEdit(row)}>Edit</Button>
                        )}
                        {canDelete && (
                          <Button 
                            variant="secondary" 
                            size="sm" 
                            className="text-[var(--color-red)] hover:text-red-700 hover:border-red-300" 
                            onClick={() => onVoid(row)} 
                            loading={voidCheckingKode === row.kode}
                          >
                            Nonaktif / Hapus
                          </Button>
                        )}
                      </>
                    ) : (
                      <>
                        {canEdit && (
                          <Button 
                            variant="secondary" 
                            size="sm" 
                            className="text-[var(--color-green)] hover:text-green-700 hover:border-green-300" 
                            onClick={() => onReactivate(row)}
                          >
                            Aktifkan
                          </Button>
                        )}
                        {canDelete && (
                          <Button 
                            variant="secondary" 
                            size="sm" 
                            className="text-[var(--color-red)] hover:text-red-700 hover:border-red-300" 
                            onClick={() => onVoid(row)} 
                            loading={voidCheckingKode === row.kode}
                          >
                            Hapus
                          </Button>
                        )}
                      </>
                    )}
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export default function COAPage() {
  const { toast } = useToast();
  const { user } = useAuth();

  // RBAC Gating
  const isReserved = user?.role === 'owner' || user?.role === 'admin';
  const effPerms = user?.effective_permissions;

  const hasPerm = useCallback(
    (action) => {
      if (isReserved || effPerms === '*') return true;
      if (!effPerms || typeof effPerms !== 'object') return false;
      const coaActions = effPerms.coa;
      return Array.isArray(coaActions) && coaActions.includes(action);
    },
    [isReserved, effPerms]
  );

  const canCreate = useMemo(() => hasPerm('create'), [hasPerm]);
  const canEdit = useMemo(() => hasPerm('edit'), [hasPerm]);
  const canDelete = useMemo(() => hasPerm('delete'), [hasPerm]);

  // Master data state
  const [coaList, setCoaList] = useState([]);
  const [categories, setCategories] = useState([]);
  const [format, setFormat] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [selectedReportType, setSelectedReportType] = useState('');
  const [selectedTaxonomy, setSelectedTaxonomy] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL'); // 'ALL' | 'ACTIVE' | 'INACTIVE'
  const [expandedCats, setExpandedCats] = useState(new Set());

  const handleToggleCategory = (catId) => {
    setExpandedCats(prev => {
      const next = new Set(prev);
      if (next.has(catId)) {
        next.delete(catId);
      } else {
        next.add(catId);
      }
      return next;
    });
  };

  const allCategoryIds = categories.map(c => c.id);
  const isAllExpanded = categories.length > 0 && allCategoryIds.every(id => expandedCats.has(id));

  const handleToggleAllCategories = () => {
    if (isAllExpanded) {
      setExpandedCats(new Set());
    } else {
      setExpandedCats(new Set(allCategoryIds));
    }
  };

  const isFilterActive = useMemo(() => {
    return Boolean(
      searchQuery.trim() ||
      selectedCategory ||
      selectedReportType ||
      selectedTaxonomy ||
      statusFilter !== 'ALL'
    );
  }, [searchQuery, selectedCategory, selectedReportType, selectedTaxonomy, statusFilter]);

  const handleResetFilter = () => {
    setSearchQuery('');
    setSelectedCategory('');
    setSelectedReportType('');
    setSelectedTaxonomy('');
    setStatusFilter('ALL');
  };

  const [showAdd, setShowAdd] = useState(false);
  const [addForm, setAddForm] = useState({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
  const [addLoading, setAddLoading] = useState(false);
  const [addError, setAddError] = useState(null);

  const [showEdit, setShowEdit] = useState(false);
  const [editTarget, setEditTarget] = useState(null);
  const [editLoading, setEditLoading] = useState(false);
  const [editError, setEditError] = useState(null);

  // Action / Deactivation / Hard Delete Modal State
  const [actionTarget, setActionTarget] = useState(null);
  const [actionPrecheck, setActionPrecheck] = useState(null);
  const [actionCheckingKode, setActionCheckingKode] = useState(null);
  const [showActionModal, setShowActionModal] = useState(false);
  const [actionSubmitting, setActionSubmitting] = useState(false);

  // Reactivate Modal State
  const [reactivateTarget, setReactivateTarget] = useState(null);
  const [showReactivateModal, setShowReactivateModal] = useState(false);
  const [reactivateSubmitting, setReactivateSubmitting] = useState(false);

  const loadData = () => {
    setLoading(true);
    setError(null);
    Promise.all([getCoaList({ include_inactive: true }), getCoaCategories(), getCoaFormat()])
      .then(([coaRes, catRes, fmtRes]) => {
        setCoaList(coaRes || []);
        setCategories(catRes || []);
        if (catRes && catRes.length > 0) {
          setExpandedCats(prev => prev.size === 0 ? new Set(catRes.map(c => c.id)) : prev);
        }
        if (!fmtRes || !fmtRes.category_length) {
          setFormat({ category_length: 0, parent_length: 0, child_length: 0 });
        } else {
          setFormat(fmtRes);
        }
      })
      .catch(err => {
        setError('Gagal memuat data: ' + err.message);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    const timer = window.setTimeout(loadData, 0);
    return () => window.clearTimeout(timer);
  }, []);

  const editTargetKode = editTarget?.kode;

  useEffect(() => {
    if (showEdit && editTargetKode) {
       const kode = editTargetKode;
       const timer = window.setTimeout(() => {
         setEditError(null);
         setEditLoading(true);
         getCoaInfo(kode)
           .then(res => {
             setEditTarget(prev => ({ 
               ...prev, 
               is_contra: res.coa.is_contra === 1, 
               _kode: res.coa.kode_display || res.coa.kode, 
               nama: res.coa.nama, 
               keterangan: res.coa.keterangan || '',
               anchor_1: res.coa.anchor_1 || '',
               category_id: res.coa.category_id,
               tx_total: res.tx_total ?? 0,
               used_in_settings: res.used_in_settings || [],
             }));
           })
           .catch(err => setEditError('Gagal memuat detail akun: ' + err.message))
           .finally(() => setEditLoading(false));
       }, 0);
       return () => window.clearTimeout(timer);
    }
  }, [showEdit, editTargetKode]);

  const handleAddSubmit = async () => {
    setAddError(null);
    if (!addForm.category_id) return setAddError("Kategori wajib dipilih");
    if (!addForm.kodePart) return setAddError("Kode Baru wajib diisi");
    if (!addForm.nama) return setAddError("Nama Akun wajib diisi");
    
    const catLen = format.category_length;
    const parentLen = format.parent_length;
    const selectedCat = categories.find(c => c.id === parseInt(addForm.category_id));
    const selectedParent = addForm.parent_id ? coaList.find(a => a.id === parseInt(addForm.parent_id)) : null;

    let category, parent, child, parent_id;
    if (selectedParent) {
      category = selectedParent.kode.slice(0, catLen);
      parent   = selectedParent.kode.slice(catLen, catLen + parentLen);
      child    = addForm.kodePart.padStart(format.child_length, '0');
      parent_id = selectedParent.id;
    } else {
      category  = selectedCat.kode;
      parent    = addForm.kodePart.padStart(format.parent_length, '0');
      child     = '';
      parent_id = null;
    }

    const payload = { 
      category, 
      parent, 
      child, 
      nama: addForm.nama, 
      category_id: parseInt(addForm.category_id), 
      parent_id, 
      is_contra: addForm.is_contra ? 1 : 0,
      keterangan: addForm.keterangan || '',
      anchor_1: addForm.anchor_1 || null
    };
    
    try {
      setAddLoading(true);
      await createCoa(payload);
      setShowAdd(false);
      setAddForm({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
      toast('Akun berhasil ditambahkan', 'success');
      if (selectedCat) {
        setExpandedCats(prev => new Set(prev).add(selectedCat.id));
      }
      loadData();
    } catch (err) {
      setAddError(err.message || 'Gagal menambahkan akun');
    } finally {
      setAddLoading(false);
    }
  };

  const handleEditSubmit = async () => {
    setEditError(null);
    if (!editTarget.nama) return setEditError("Nama Akun wajib diisi");
    try {
      setEditLoading(true);
      await updateCoa(editTarget.kode, { 
        nama: editTarget.nama, 
        is_contra: editTarget.is_contra ? 1 : 0, 
        keterangan: editTarget.keterangan || '',
        anchor_1: editTarget.anchor_1 || null
      });
      setShowEdit(false);
      toast('Akun berhasil diperbarui', 'success');
      loadData();
    } catch(err) {
      setEditError(err.response?.data?.detail || err.detail || err.message || 'Gagal memperbarui akun');
    } finally {
      setEditLoading(false);
    }
  };

  const handleAction = async (row) => {
    setActionCheckingKode(row.kode);
    try {
      const check = await getCoaPrecheck(row.kode);
      setActionTarget(row);
      setActionPrecheck(check);
      setShowActionModal(true);
    } catch (e) {
      toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal memeriksa status akun.', 'error');
    } finally {
      setActionCheckingKode(null);
    }
  };

  const handleConfirmDeactivate = async () => {
    if (!actionTarget) return;
    try {
      setActionSubmitting(true);
      await deleteCoa(actionTarget.kode);
      toast(`Akun ${actionTarget.kode_display ?? actionTarget.kode} berhasil dinonaktifkan.`, 'success');
      setShowActionModal(false);
      setActionTarget(null);
      setActionPrecheck(null);
      loadData();
    } catch (e) {
      toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal menonaktifkan akun.', 'error');
    } finally {
      setActionSubmitting(false);
    }
  };

  const handleConfirmHardDelete = async () => {
    if (!actionTarget) return;
    const isConfirmed = window.confirm(
      `PERINGATAN: Apakah Anda yakin ingin MENGHAPUS PERMANEN akun ${actionTarget.kode_display ?? actionTarget.kode} (${actionTarget.nama}) dari database?\n\nTindakan ini menghapus fisik baris akun secara permanen dan tidak dapat dibatalkan.`
    );
    if (!isConfirmed) return;

    try {
      setActionSubmitting(true);
      await hardDeleteCoa(actionTarget.kode);
      toast(`Akun ${actionTarget.kode_display ?? actionTarget.kode} berhasil dihapus permanen dari database.`, 'success');
      setShowActionModal(false);
      setActionTarget(null);
      setActionPrecheck(null);
      loadData();
    } catch (e) {
      toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal menghapus permanen akun.', 'error');
    } finally {
      setActionSubmitting(false);
    }
  };

  const handleReactivate = (row) => {
    setReactivateTarget(row);
    setShowReactivateModal(true);
  };

  const handleConfirmReactivate = async () => {
    if (!reactivateTarget) return;
    try {
      setReactivateSubmitting(true);
      await reactivateCoa(reactivateTarget.kode);
      toast(`Akun ${reactivateTarget.kode_display ?? reactivateTarget.kode} berhasil diaktifkan kembali.`, 'success');
      setShowReactivateModal(false);
      setReactivateTarget(null);
      loadData();
    } catch (e) {
      toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal mengaktifkan akun.', 'error');
    } finally {
      setReactivateSubmitting(false);
    }
  };

  const isParentSelected = !!addForm.parent_id;
  const selectedCat = categories.find(c => c.id === parseInt(addForm.category_id));
  const selectedParent = isParentSelected ? coaList.find(a => a.id === parseInt(addForm.parent_id)) : null;
  const isFormatReady = format && format.category_length > 0;
  const maxLength = isParentSelected ? format?.child_length : format?.parent_length;

  let previewKode = '';
  if (isFormatReady && selectedCat) {
    if (isParentSelected && selectedParent) {
      previewKode = `${selectedParent.kode}${addForm.kodePart.padStart(format.child_length, '0')}`;
    } else {
      previewKode = `${selectedCat.kode}${addForm.kodePart.padStart(format.parent_length, '0')}`;
    }
  }

  const validParents = addForm.category_id 
    ? coaList.filter(a => a.category_id === parseInt(addForm.category_id) && !a.parent_id).sort((a,b) => a.kode.localeCompare(b.kode))
    : [];

  const filters = useMemo(() => ({
    searchQuery,
    selectedCategory,
    selectedReportType,
    selectedTaxonomy,
    statusFilter,
  }), [searchQuery, selectedCategory, selectedReportType, selectedTaxonomy, statusFilter]);

  const displayRows = useMemo(() => {
    return buildRows(categories, coaList, expandedCats, filters);
  }, [categories, coaList, expandedCats, filters]);

  const displayedAccountCount = useMemo(() => {
    return displayRows.filter(r => r._type === 'parent' || r._type === 'child').length;
  }, [displayRows]);

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-text)]">Master Bagan Akun (COA)</h1>
          <p className="text-xs text-[var(--color-muted)] mt-1">
            Pengelolaan struktur bagan akun standar PSAK, hierarki akun, taksonomi peran bisnis, serta guardrail integritas moneter.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={async () => {
            try {
              await exportMasterDataPdf('coa');
            } catch (err) {
              toast(err?.message || 'Gagal mengekspor PDF', 'error');
            }
          }}>📄 Ekspor PDF</Button>
          {canCreate && (
            <Button variant="primary" onClick={() => {
                setAddError(null);
                setAddForm({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
                setShowAdd(true);
            }}>+ Tambah Akun</Button>
          )}
        </div>
      </div>

      {/* FILTER TOOLBAR */}
      <Card className="p-4 bg-white border border-[var(--color-border)] shadow-xs">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {/* Pencarian Kode / Nama */}
          <div className="lg:col-span-2 space-y-1">
            <label className="text-[11px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
              Cari Akun
            </label>
            <div className="relative">
              <input
                type="text"
                placeholder="Ketik kode atau nama akun..."
                className="w-full p-2 pl-8 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
              />
              <span className="absolute left-2.5 top-2.5 text-xs text-[var(--color-muted)]">🔍</span>
              {searchQuery && (
                <button
                  type="button"
                  onClick={() => setSearchQuery('')}
                  className="absolute right-2.5 top-2 text-xs text-[var(--color-muted)] hover:text-black cursor-pointer"
                >
                  ✕
                </button>
              )}
            </div>
          </div>

          {/* Filter Kategori */}
          <div className="space-y-1">
            <label className="text-[11px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
              Kategori
            </label>
            <select
              className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
              value={selectedCategory}
              onChange={e => setSelectedCategory(e.target.value)}
            >
              <option value="">Semua Kategori</option>
              {categories.map(c => (
                <option key={c.id} value={c.id}>
                  {c.kode} — {c.nama}
                </option>
              ))}
            </select>
          </div>

          {/* Filter Laporan Keuangan */}
          <div className="space-y-1">
            <label className="text-[11px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
              Laporan
            </label>
            <select
              className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
              value={selectedReportType}
              onChange={e => setSelectedReportType(e.target.value)}
            >
              <option value="">Semua Laporan</option>
              <option value="BS">Neraca (BS)</option>
              <option value="PL">Laba Rugi (PL)</option>
            </select>
          </div>

          {/* Filter Status */}
          <div className="space-y-1">
            <label className="text-[11px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
              Status
            </label>
            <select
              className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
              value={statusFilter}
              onChange={e => setStatusFilter(e.target.value)}
            >
              <option value="ALL">Semua Status</option>
              <option value="ACTIVE">Hanya Aktif</option>
              <option value="INACTIVE">Hanya Tidak Aktif (Void)</option>
            </select>
          </div>
        </div>

        {/* Baris Kedua: Taksonomi & Kontrol Toolbar */}
        <div className="mt-3 pt-3 border-t border-[var(--color-border)] flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-3 flex-wrap">
            <div className="flex items-center gap-2">
              <span className="font-bold text-[var(--color-muted)] uppercase text-[11px]">Taksonomi:</span>
              <select
                className="p-1.5 border border-[var(--color-border)] rounded text-xs bg-white focus:border-[var(--color-blue)] focus:outline-none"
                value={selectedTaxonomy}
                onChange={e => setSelectedTaxonomy(e.target.value)}
              >
                <option value="">Semua Taksonomi Peran</option>
                <option value="__NONE__">Tanpa Taksonomi</option>
                {Object.entries(TAXONOMY_OPTIONS).map(([k, opt]) => (
                  <option key={k} value={k}>
                    {opt.label} ({opt.badge})
                  </option>
                ))}
              </select>
            </div>

            {isFilterActive && (
              <button
                type="button"
                onClick={handleResetFilter}
                className="px-2.5 py-1 text-xs font-semibold rounded border border-red-200 bg-red-50 text-red-700 hover:bg-red-100 transition-colors cursor-pointer"
              >
                ✕ Reset Filter
              </button>
            )}

            <span className="text-[var(--color-muted)]">
              Menampilkan <strong>{displayedAccountCount}</strong> dari {coaList.length} akun
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleToggleAllCategories}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-md border border-[var(--color-border)] bg-white hover:bg-[var(--color-bg)] text-[var(--color-navy)] shadow-xs transition-colors cursor-pointer"
              title={isAllExpanded ? "Tutup seluruh kategori" : "Buka seluruh kategori"}
            >
              <span className="text-[10px]">{isAllExpanded ? '▲' : '▼'}</span>
              <span>{isAllExpanded ? 'Tutup Semua Kategori' : 'Buka Semua Kategori'}</span>
            </button>
          </div>
        </div>
      </Card>

      {error && <div className="p-3 bg-red-50 text-[var(--color-red)] border border-red-200 rounded-md text-sm">{error}</div>}

      <Card padding="none">
        <COATable 
          rows={displayRows} 
          loading={loading}
          onEdit={(row) => { setEditTarget(row); setShowEdit(true); }}
          onVoid={(row) => handleAction(row)} 
          onReactivate={(row) => handleReactivate(row)}
          voidCheckingKode={actionCheckingKode}
          onToggleCategory={handleToggleCategory}
          canEdit={canEdit}
          canDelete={canDelete}
        />
      </Card>

      {/* Add Modal */}
      <Modal
        isOpen={showAdd}
        onClose={() => !addLoading && setShowAdd(false)}
        title="Tambah Akun COA"
        size="md"
        footer={
          <>
            <Button variant="ghost" onClick={() => setShowAdd(false)} disabled={addLoading}>Batal</Button>
            <Button variant="primary" onClick={handleAddSubmit} loading={addLoading}>Simpan Akun</Button>
          </>
        }
      >
        <div className="space-y-4 pt-2 pb-2">
          {addError && <div className="text-[var(--color-red)] text-sm">{addError}</div>}
          
          <div className="space-y-1">
            <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Kategori</label>
            <select 
              className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
              value={addForm.category_id} 
              onChange={e => {
                const catId = e.target.value;
                const numCat = parseInt(catId);
                const allowed = TAXONOMY_BY_CATEGORY[numCat] || [];
                const defaultAnchor = allowed.includes('ROLE_HEADER') ? 'ROLE_HEADER' : (allowed[0] || '');
                setAddForm({
                  ...addForm, 
                  category_id: catId, 
                  parent_id: '', 
                  kodePart: '',
                  anchor_1: defaultAnchor
                });
              }}
            >
              <option value="">— Pilih Kategori —</option>
              {categories.map(cat => <option key={cat.id} value={cat.id}>{cat.kode} — {cat.nama}</option>)}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Induk Akun (Parent)</label>
            <select 
              className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none disabled:bg-[var(--color-bg)] disabled:opacity-70"
              value={addForm.parent_id} 
              onChange={e => {
                const pId = e.target.value;
                const numCat = parseInt(addForm.category_id);
                const allowed = TAXONOMY_BY_CATEGORY[numCat] || [];
                let nextAnchor;
                if (pId) {
                  const pObj = coaList.find(a => a.id === parseInt(pId));
                  if (pObj && pObj.anchor_1 && pObj.anchor_1 !== 'ROLE_HEADER' && allowed.includes(pObj.anchor_1)) {
                    nextAnchor = pObj.anchor_1;
                  } else {
                    // Cari saudara (sibling) di bawah parent yang sama yang sudah memiliki taksonomi sah
                    const siblings = coaList.filter(a => a.parent_id === parseInt(pId) && a.is_active === 1 && a.anchor_1 && a.anchor_1 !== 'ROLE_HEADER');
                    const matchingSibling = siblings.find(s => allowed.includes(s.anchor_1));
                    if (matchingSibling) {
                      nextAnchor = matchingSibling.anchor_1;
                    } else {
                      nextAnchor = '';
                    }
                  }
                } else {
                  nextAnchor = allowed.includes('ROLE_HEADER') ? 'ROLE_HEADER' : (allowed[0] || '');
                }
                setAddForm({
                  ...addForm, 
                  parent_id: pId, 
                  kodePart: '',
                  anchor_1: nextAnchor
                });
              }}
              disabled={!addForm.category_id}
            >
              <option value="">— Buat sebagai akun induk —</option>
              {validParents.map(p => <option key={p.id} value={p.id}>{p.kode_display || p.kode} — {p.nama}</option>)}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">
              {isParentSelected ? `Kode Anak (${format?.child_length || '?'} digit)` : `Kode Induk (${format?.parent_length || '?'} digit)`}
            </label>
            {!isFormatReady ? (
              <div className="text-[var(--color-red)] text-xs mt-1">Format kode belum dikonfigurasi. Atur via menu Format COA terlebih dahulu.</div>
            ) : (
              <>
                <input 
                  type="text" 
                  maxLength={maxLength} 
                  className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] focus:border-[var(--color-blue)] focus:outline-none"
                  value={addForm.kodePart} 
                  onChange={e => setAddForm({...addForm, kodePart: e.target.value.replace(/[^0-9]/g, '')})} 
                />
                <div className="text-xs text-[var(--color-muted)] mt-1">Preview: <code>{previewKode}</code></div>
              </>
            )}
          </div>

          <div className="space-y-1">
            <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Nama Akun</label>
            <input 
              type="text" 
              className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] focus:border-[var(--color-blue)] focus:outline-none"
              value={addForm.nama} 
              onChange={e => setAddForm({...addForm, nama: e.target.value})} 
            />
          </div>

          <div className="space-y-1">
            <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider flex items-center justify-between">
              <span>Peran Akun / Taksonomi</span>
              <span className="text-[10px] text-[var(--color-blue)] font-normal">Sesuai Kategori</span>
            </label>
            <select 
              className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none disabled:bg-[var(--color-bg)] disabled:opacity-70"
              value={addForm.anchor_1 || ''} 
              onChange={e => setAddForm({...addForm, anchor_1: e.target.value})}
              disabled={!addForm.category_id}
            >
              <option value="">— Pilih Peran Akun —</option>
              {(TAXONOMY_BY_CATEGORY[parseInt(addForm.category_id)] || []).map(roleKey => {
                const opt = TAXONOMY_OPTIONS[roleKey];
                return (
                  <option key={roleKey} value={roleKey}>
                    {opt ? opt.label : roleKey}
                  </option>
                );
              })}
            </select>
            <div className="text-[11px] text-[var(--color-muted)] mt-1">
              Menentukan peruntukan akun ini dalam formulir transaksi operasional (kas/bank, piutang, hutang, atau beban).
            </div>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Keterangan (Opsional)</label>
            <textarea 
              rows={2}
              className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] focus:border-[var(--color-blue)] focus:outline-none"
              value={addForm.keterangan} 
              onChange={e => setAddForm({...addForm, keterangan: e.target.value})} 
              placeholder="Catatan penggunaan akun..."
            />
          </div>

          <div className="flex items-center gap-2 mt-2">
            <input 
              type="checkbox" 
              id="is_contra_add"
              checked={addForm.is_contra} 
              onChange={e => setAddForm({...addForm, is_contra: e.target.checked})} 
            />
            <label htmlFor="is_contra_add" className="text-[13px] font-medium text-[var(--color-text)]">Tandai sebagai Akun Kontra</label>
          </div>
        </div>
      </Modal>

      {/* Edit Modal */}
      <Modal
        isOpen={showEdit}
        onClose={() => !editLoading && setShowEdit(false)}
        title="Edit Akun COA"
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setShowEdit(false)} disabled={editLoading}>Batal</Button>
            <Button 
              variant="primary" 
              onClick={handleEditSubmit} 
              loading={editLoading}
              disabled={editLoading || Boolean(editTarget && (!editTarget.tx_total || editTarget.tx_total === 0) && editTarget.used_in_settings?.length > 0)}
            >
              Simpan Perubahan
            </Button>
          </>
        }
      >
        {editTarget && (() => {
          const hasJournal = Boolean(editTarget.tx_total && editTarget.tx_total > 0);
          const isUsedInSettings = Boolean(editTarget.used_in_settings && editTarget.used_in_settings.length > 0);
          const isBlockedBySettings = !hasJournal && isUsedInSettings;

          return (
            <div className="space-y-4 pt-2 pb-2">
              {editError && <div className="text-[var(--color-red)] text-sm">{editError}</div>}
              
              {isBlockedBySettings && (
                <div className="p-3 bg-amber-50 border border-amber-200 rounded-md text-xs text-amber-800 space-y-1">
                  <div className="font-bold flex items-center gap-1.5 text-amber-900">
                    <span>⚠️ Akun Terdaftar di Pengaturan Sistem</span>
                  </div>
                  <div>
                    Akun ini digunakan sebagai setelan default sistem:{' '}
                    <strong>{editTarget.used_in_settings.map(k => SETTING_LABELS[k] || k).join(', ')}</strong>.
                  </div>
                  <div className="text-[11px] text-amber-700">
                    Harus dialihkan atau dinonaktifkan dari menu <strong>Pengaturan (Akuntansi &amp; Pajak)</strong> terlebih dahulu sebelum nama atau peruntukan akun dapat diubah.
                    {editTarget.used_in_settings.some(k => HIDDEN_LEGACY_SETTING_KEYS.has(k)) && (
                      <span> (Terdeteksi key warisan/legacy di database — jalankan skrip audit &amp; pembersihan <code>tools/audit_clean_legacy_settings.py</code> untuk memigrasikan/melepasnya secara terukur.)</span>
                    )}
                  </div>
                </div>
              )}

              <div className="space-y-1">
                <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Kode Akun</label>
                <div className="p-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded text-[13px] text-[var(--color-muted)] font-mono">
                  {editTarget._kode || editTarget.kode}
                </div>
                <div className="text-[10px] text-[var(--color-muted)] mt-1">Kode akun tidak dapat diubah</div>
              </div>

              <div className="space-y-1">
                <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Nama Akun</label>
                <input 
                  type="text" 
                  disabled={isBlockedBySettings}
                  className={`w-full p-2 border border-[var(--color-border)] rounded text-[13px] focus:border-[var(--color-blue)] focus:outline-none ${isBlockedBySettings ? 'bg-gray-100 cursor-not-allowed opacity-75' : ''}`}
                  value={editTarget.nama || ''} 
                  onChange={e => setEditTarget({...editTarget, nama: e.target.value})} 
                />
                {hasJournal && (
                  <div className="text-[11px] text-blue-700 mt-1 flex items-center gap-1.5 font-medium">
                    <span className="inline-flex items-center justify-center w-4 h-4 rounded-full bg-blue-100 text-blue-800 font-extrabold text-[10px]">J</span>
                    <span>Akun memiliki riwayat transaksi jurnal. Pengubahan nama hanya untuk koreksi ejaan (typo).</span>
                  </div>
                )}
              </div>

              <div className="space-y-1">
                <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Peran Akun / Taksonomi</label>
                <select 
                  disabled={isBlockedBySettings}
                  className={`w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none ${isBlockedBySettings ? 'bg-gray-100 cursor-not-allowed opacity-75' : ''}`}
                  value={editTarget.anchor_1 || ''} 
                  onChange={e => setEditTarget({...editTarget, anchor_1: e.target.value})}
                >
                  <option value="">— Tanpa Taksonomi Khusus —</option>
                  {(TAXONOMY_BY_CATEGORY[editTarget.category_id] || Object.keys(TAXONOMY_OPTIONS)).map(roleKey => {
                    const opt = TAXONOMY_OPTIONS[roleKey];
                    return (
                      <option key={roleKey} value={roleKey}>
                        {opt ? opt.label : roleKey}
                      </option>
                    );
                  })}
                </select>
                <div className="text-[11px] text-[var(--color-muted)] mt-1">
                  Pengelompokan sistem untuk memfilter akun di form transaksi operasional.
                </div>
              </div>

              <div className="space-y-1">
                <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Keterangan (Opsional)</label>
                <textarea 
                  rows={2}
                  disabled={isBlockedBySettings}
                  className={`w-full p-2 border border-[var(--color-border)] rounded text-[13px] focus:border-[var(--color-blue)] focus:outline-none ${isBlockedBySettings ? 'bg-gray-100 cursor-not-allowed opacity-75' : ''}`}
                  value={editTarget.keterangan || ''} 
                  onChange={e => setEditTarget({...editTarget, keterangan: e.target.value})} 
                  placeholder="Catatan penggunaan akun..."
                />
              </div>

              <div className="flex items-start gap-2 mt-2">
                <input 
                  type="checkbox" 
                  id="is_contra_edit"
                  checked={editTarget.is_contra || false} 
                  disabled={hasJournal || isBlockedBySettings}
                  onChange={e => setEditTarget({...editTarget, is_contra: e.target.checked})} 
                  className={(hasJournal || isBlockedBySettings) ? "cursor-not-allowed opacity-60 mt-0.5" : "mt-0.5"}
                />
                <div className="flex flex-col">
                  <label 
                    htmlFor="is_contra_edit" 
                    className={`text-[13px] font-medium ${(hasJournal || isBlockedBySettings) ? 'text-[var(--color-muted)] cursor-not-allowed' : 'text-[var(--color-text)] cursor-pointer'}`}
                  >
                    Tandai sebagai Akun Kontra
                  </label>
                  {hasJournal && (
                    <span className="text-[11px] text-amber-600 mt-0.5">
                      Terkunci: Akun memiliki {editTarget.tx_total} transaksi jurnal. Status kontra tidak dapat diubah demi menjaga integritas saldo neraca historis.
                    </span>
                  )}
                </div>
              </div>
            </div>
          );
        })()}
      </Modal>

      {/* Action Modal (Nonaktifkan vs Hapus Permanen) */}
      <Modal
        isOpen={showActionModal}
        onClose={() => !actionSubmitting && setShowActionModal(false)}
        title={actionTarget?.is_active === 1 ? "Kelola Akun COA (Nonaktifkan / Hapus)" : "Kelola Akun COA (Hapus Permanen)"}
        size="md"
        footer={
          <Button variant="ghost" onClick={() => setShowActionModal(false)} disabled={actionSubmitting}>
            Tutup
          </Button>
        }
      >
        {actionTarget && (
          <div className="space-y-4 pt-1 pb-1">
            <div className="p-3 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-semibold text-[var(--color-navy)]">
                  {actionTarget.kode_display ?? actionTarget.kode}
                </span>
                <span className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider ${actionTarget.is_active === 1 ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'}`}>
                  {actionTarget.is_active === 1 ? 'Status: Aktif' : 'Status: Tidak Aktif (Void)'}
                </span>
              </div>
              <div className="text-sm font-semibold text-[var(--color-text)]">
                {actionTarget.nama}
              </div>
            </div>

            {/* OPSI 1: NONAKTIFKAN AKUN (hanya jika akun masih aktif) */}
            {actionTarget.is_active === 1 && (
              <div className="p-3 bg-amber-50/70 border border-amber-200 rounded-md space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-xs text-amber-900">
                    Opsi 1: Nonaktifkan Akun (Soft Deactivate)
                  </span>
                  {actionPrecheck?.can_deactivate ? (
                    <span className="text-[10px] font-semibold text-green-700 bg-green-50 border border-green-200 px-2 py-0.5 rounded">
                      Dapat Dinonaktifkan
                    </span>
                  ) : (
                    <span className="text-[10px] font-semibold text-red-700 bg-red-50 border border-red-200 px-2 py-0.5 rounded">
                      Terhalang
                    </span>
                  )}
                </div>
                <p className="text-xs text-amber-800">
                  Akun yang dinonaktifkan tidak akan muncul pada pilihan transaksi baru, namun seluruh data historis jurnal dan saldo tetap terjaga secara utuh. Akun dapat diaktifkan kembali sewaktu-waktu.
                </p>
                {actionPrecheck?.impact?.tx_count > 0 && (
                  <div className="text-[11px] text-blue-800 bg-blue-50/70 p-2 rounded border border-blue-200">
                    ℹ️ Akun memiliki <strong>{actionPrecheck.impact.tx_count}</strong> baris transaksi historis. Penonaktifan akun aman dan sesuai PSAK.
                  </div>
                )}
                {!actionPrecheck?.can_deactivate && actionPrecheck?.deactivate_reasons?.length > 0 && (
                  <div className="text-[11px] text-red-800 bg-red-50 p-2 rounded border border-red-200 space-y-1">
                    <div className="font-bold">Penonaktifan terhalang oleh referensi aktif berikut:</div>
                    <ul className="list-disc list-inside space-y-0.5 pl-1">
                      {actionPrecheck.deactivate_reasons.map((b, i) => (
                        <li key={i}>{b}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {canDelete && (
                  <div className="pt-1">
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={!actionPrecheck?.can_deactivate || actionSubmitting}
                      onClick={handleConfirmDeactivate}
                      loading={actionSubmitting}
                      className="w-full text-amber-800 border-amber-300 hover:bg-amber-100 font-semibold"
                    >
                      Nonaktifkan Akun Ini
                    </Button>
                  </div>
                )}
              </div>
            )}

            {/* OPSI 2: HAPUS PERMANEN (HARD DELETE) */}
            <div className="p-3 bg-red-50/50 border border-red-200 rounded-md space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-xs text-red-900">
                  {actionTarget.is_active === 1 ? 'Opsi 2: Hapus Permanen (Zero-Trace)' : 'Hapus Permanen (Zero-Trace)'}
                </span>
                {actionPrecheck?.can_hard_delete ? (
                  <span className="text-[10px] font-semibold text-green-700 bg-green-50 border border-green-200 px-2 py-0.5 rounded">
                    Memenuhi Syarat (0 Jejak)
                  </span>
                ) : (
                  <span className="text-[10px] font-semibold text-red-700 bg-red-50 border border-red-200 px-2 py-0.5 rounded">
                    Terkunci Referensi
                  </span>
                )}
              </div>
              <p className="text-xs text-red-800">
                Hapus permanen menghapus baris akun secara fisik dari database. Sesuai standar PSAK, tindakan ini <strong>HANYA</strong> diizinkan jika akun 100% bersih tanpa riwayat transaksi, saldo awal, maupun referensi master apa pun.
              </p>
              {!actionPrecheck?.can_hard_delete && actionPrecheck?.hard_delete_reasons?.length > 0 && (
                <div className="text-[11px] text-red-900 bg-red-100/70 p-2 rounded border border-red-200 space-y-1">
                  <div className="font-bold">Akun tidak dapat dihapus permanen karena masih terdaftar pada:</div>
                  <ul className="list-disc list-inside space-y-0.5 pl-1 max-h-36 overflow-y-auto">
                    {actionPrecheck.hard_delete_reasons.map((b, i) => (
                      <li key={i}>{b}</li>
                    ))}
                  </ul>
                </div>
              )}
              {canDelete && (
                <div className="pt-1">
                  <Button
                    variant="danger"
                    size="sm"
                    disabled={!actionPrecheck?.can_hard_delete || actionSubmitting}
                    onClick={handleConfirmHardDelete}
                    loading={actionSubmitting}
                    className="w-full bg-red-600 hover:bg-red-700 text-white font-semibold"
                  >
                    Hapus Permanen dari Database
                  </Button>
                </div>
              )}
            </div>
          </div>
        )}
      </Modal>

      {/* Reactivate Modal */}
      <Modal
        isOpen={showReactivateModal}
        onClose={() => !reactivateSubmitting && setShowReactivateModal(false)}
        title="Konfirmasi Aktifkan Kembali Akun"
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setShowReactivateModal(false)} disabled={reactivateSubmitting}>
              Batal
            </Button>
            <Button 
              variant="primary" 
              onClick={handleConfirmReactivate} 
              loading={reactivateSubmitting}
            >
              Aktifkan Kembali
            </Button>
          </>
        }
      >
        {reactivateTarget && (
          <div className="space-y-3 pt-2 pb-2">
            <p className="text-sm text-[var(--color-text)]">
              Apakah Anda ingin mengaktifkan kembali akun berikut?
            </p>
            <div className="p-3 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md space-y-1">
              <div className="font-mono text-xs font-semibold text-[var(--color-navy)]">
                {reactivateTarget.kode_display ?? reactivateTarget.kode}
              </div>
              <div className="text-sm font-medium text-[var(--color-text)]">
                {reactivateTarget.nama}
              </div>
            </div>
            <p className="text-xs text-[var(--color-muted)]">
              Setelah diaktifkan kembali, akun ini akan dapat dipilih kembali pada transaksi jurnal dan form operasional.
            </p>
          </div>
        )}
      </Modal>
    </div>
  );
}
