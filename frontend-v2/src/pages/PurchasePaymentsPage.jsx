import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { CurrencyInput } from '../components/ui';
import { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import { Card, DataTable, Button, Modal, SearchableSelect, KpiCard } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getPurchasePayments, createPurchasePayment, getPurchaseInvoices, getVendorDpBalance,
  voidPurchasePayment, getPurchaseSummary
} from '../api/purchase';
import { getPettyCashSummary } from '../api/petty_cash';
import { getBankAccounts } from '../api/bank';
import { getPaymentMethods } from '../api/settings';
import { getEmployees, getWorkers } from '../api/payroll';
import { getCoaList } from '../api/coa';
import { TX } from '../api/enums';
import PurchaseDisbursementPreviewModal from '../components/PurchaseDisbursementPreviewModal';



/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (d) => {
 *   if (!d) return '-';
 *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
 * };
 * ============================================================================== */

const today = () => getLocalDateStr();
const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

export default function PurchasePaymentsPage() {
  const { toast } = useToast();
  const [rows, setRows]         = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [methods, setMethods]   = useState([]);
  const [employees, setEmployees] = useState([]);
  const [workers, setWorkers]     = useState([]);
  const [cashAccounts, setCashAccounts] = useState([]);
  const [summary, setSummary]   = useState(null);
  const [loading, setLoading]   = useState(true);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [voidLoading, setVoidLoading] = useState(null);
  const [disbursementPreviewOpen, setDisbursementPreviewOpen] = useState(false);
  const [selectedPaymentData, setSelectedPaymentData] = useState(null);


  // Tab, Filter, & Pagination ERP Navigation
  const [activeTab, setActiveTab] = useState('unpaid'); // 'unpaid' | 'history'
  const [unpaidSearch, setUnpaidSearch] = useState('');
  const [unpaidPage, setUnpaidPage] = useState(1);
  const [historyPeriode, setHistoryPeriode] = useState('');
  const [historyStatus, setHistoryStatus] = useState('');
  const [historySearch, setHistorySearch] = useState('');
  const [historyPage, setHistoryPage] = useState(1);
  const historyRequestSeq = useRef(0);
  const PAGE_SIZE = 12; // 10-15 baris agar memori ringan & responsif

  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving]         = useState(false);
  const [personType, setPersonType] = useState('KARYAWAN');
  const [dpBalance, setDpBalance]   = useState(null);
  const [loadingDp, setLoadingDp]   = useState(false);
  const [dpBalanceVendorKode, setDpBalanceVendorKode] = useState('');
  const [dpError, setDpError] = useState('');
  const dpRequestSeq = useRef(0);
  const [pettyCashPreview, setPettyCashPreview] = useState(null);
  const [loadingPettyCash, setLoadingPettyCash] = useState(false);
  const [pettyCashError, setPettyCashError] = useState('');
  const pettyCashRequestSeq = useRef(0);

  const [form, setForm] = useState({
    invoice_id: '',
    tanggal: today(),
    nominal: '',
    bank_account_kode: '',
    settlement_coa_kode: '',
    metode: '',
    employee_kode: '',
    worker_kode: '',
    no_referensi: '',
    keterangan: '',
  });

  const load = useCallback(() => {
    setLoading(true);
    Promise.all([
      getPurchaseInvoices({ status: TX.OUTSTANDING }), // Hanya ambil invoice yang belum lunas
      getBankAccounts(),
      getPaymentMethods(),
      getEmployees().catch(() => []),
      getWorkers().catch(() => []),
      getCoaList({ is_leaf: 1, is_active: 1 }).catch(() => []),
      getPurchaseSummary().catch(() => null)
    ])
      .then(([invs, accs, meths, emps, wrks, coas, sumData]) => {
        setInvoices(Array.isArray(invs) ? invs : (invs.data || []));
        setAccounts(Array.isArray(accs) ? accs : (accs.data || []));
        setMethods(Array.isArray(meths) ? meths : (meths.data || []));
        setEmployees(Array.isArray(emps) ? emps : (emps.data || []));
        setWorkers(Array.isArray(wrks) ? wrks : (wrks.data || []));
        if (sumData) setSummary(sumData);
        const coaArr = Array.isArray(coas) ? coas : (coas?.data || []);
        const cashOnly = coaArr.filter(c => c.anchor_1 === 'ROLE_CASH_PHYSICAL' || c.anchor_1 === 'ROLE_CASH');
        setCashAccounts(cashOnly);
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  const loadHistory = useCallback(() => {
    const requestId = ++historyRequestSeq.current;
    setHistoryLoading(true);
    const params = {};
    if (historyPeriode) params.periode = historyPeriode;
    if (historyStatus) params.status = historyStatus;
    return getPurchasePayments(params)
      .then((pays) => {
        if (requestId !== historyRequestSeq.current) return;
        setRows(Array.isArray(pays) ? pays : (pays?.data || []));
      })
      .catch((e) => {
        if (requestId !== historyRequestSeq.current) return;
        toast(e?.message || 'Gagal memuat riwayat pembayaran', 'error');
      })
      .finally(() => {
        if (requestId === historyRequestSeq.current) setHistoryLoading(false);
      });
  }, [historyPeriode, historyStatus, toast]);

  // Load additional partial invoices as well
  const loadInvoices = useCallback(() => {
     getPurchaseInvoices({ status: TX.PARTIAL }).then(partialInvs => {
         const partials = Array.isArray(partialInvs) ? partialInvs : (partialInvs.data || []);
         setInvoices(prev => {
           const existingIds = new Set(prev.map(i => String(i.kode || i.id)));
           const newItems = partials.filter(i => !existingIds.has(String(i.kode || i.id)));
           return [...prev, ...newItems];
         });
     }).catch(() => {});
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      load();
      loadInvoices();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load, loadInvoices]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      loadHistory();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadHistory]);

  const allMethods = useMemo(() => {
    return (methods || []).filter(m => Number(m.is_active ?? 1) === 1);
  }, [methods]);

  const defaultMethodKode = useMemo(() => {
    return (allMethods.find(m => m.kode === 'TRANSFER') || allMethods[0])?.kode || '';
  }, [allMethods]);

  const isCashMethod = useCallback((kode) => {
    if (!kode) return false;
    if (kode === 'TRANSFER' || kode === 'POTONG_DP' || kode === 'KAS_KECIL' || kode === 'CASH_BANK') return false;
    const found = allMethods.find(m => m.kode === kode);
    return found ? Number(found.is_non_cash || 0) === 0 : kode === 'TUNAI';
  }, [allMethods]);

  const openCreate = () => {
    dpRequestSeq.current += 1;
    pettyCashRequestSeq.current += 1;
    const initMetode = defaultMethodKode;
    setForm({
      invoice_id: '',
      tanggal: today(),
      nominal: '',
      bank_account_kode: initMetode === 'TRANSFER' ? (accounts[0]?.kode || '') : '',
      settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
      metode: initMetode,
      employee_kode: '',
      worker_kode: '',
      no_referensi: '',
      keterangan: '',
    });
    setPersonType('KARYAWAN');
    setDpBalance(null);
    setDpBalanceVendorKode('');
    setDpError('');
    setLoadingDp(false);
    setPettyCashPreview(null);
    setPettyCashError('');
    setLoadingPettyCash(false);
    setCreateOpen(true);
  };

  const handleInvoiceChange = (invId) => {
    dpRequestSeq.current += 1;
    setDpBalance(null);
    setDpBalanceVendorKode('');
    setDpError('');
    setLoadingDp(false);
    const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(invId));
    setForm(p => ({
      ...p,
      invoice_id: invId,
      nominal: selectedInv ? String(selectedInv.sisa_hutang ?? 0) : ''
    }));
  };

  const handleMethodChange = (newMethod) => {
    dpRequestSeq.current += 1;
    pettyCashRequestSeq.current += 1;
    setDpBalance(null);
    setDpBalanceVendorKode('');
    setDpError('');
    setLoadingDp(false);
    setPettyCashPreview(null);
    setPettyCashError('');
    setLoadingPettyCash(false);
    setForm(p => {
      const next = { ...p, metode: newMethod };
      if (newMethod === 'POTONG_DP') {
        next.bank_account_kode = '';
        next.employee_kode = '';
        next.worker_kode = '';
        next.settlement_coa_kode = '';
      } else if (isCashMethod(newMethod)) {
        next.bank_account_kode = '';
        next.employee_kode = '';
        next.worker_kode = '';
        next.settlement_coa_kode = cashAccounts.length === 1 ? cashAccounts[0].kode : '';
      } else if (newMethod === 'KAS_KECIL') {
        next.bank_account_kode = '';
        next.settlement_coa_kode = '';
      } else {
        next.employee_kode = '';
        next.worker_kode = '';
        next.settlement_coa_kode = '';
      }
      return next;
    });
  };

  // DP Balance Auto-fetch & Allocation Cap
  useEffect(() => {
    const requestId = ++dpRequestSeq.current;
    let cancelled = false;

    const refreshDpBalance = async () => {
      // Keep state transitions outside the synchronous effect body.
      await Promise.resolve();
      if (cancelled || requestId !== dpRequestSeq.current) return;

      setDpBalance(null);
      setDpBalanceVendorKode('');
      setDpError('');

      if (form.metode !== 'POTONG_DP' || !form.invoice_id) {
        setLoadingDp(false);
        return;
      }

      const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(form.invoice_id));
      if (!selectedInv?.vendor_kode) {
        setLoadingDp(false);
        setDpError('Invoice tidak memiliki kode vendor yang valid');
        return;
      }

      const requestedVendorKode = selectedInv.vendor_kode;
      setLoadingDp(true);
      try {
        const res = await getVendorDpBalance(requestedVendorKode);
        if (cancelled || requestId !== dpRequestSeq.current) return;
        if (res?.vendor_kode && res.vendor_kode !== requestedVendorKode) {
          throw new Error('Respons saldo DP tidak sesuai dengan vendor yang dipilih');
        }

        const bal = res?.saldo !== undefined ? res.saldo : (res?.saldo_sen !== undefined ? res.saldo_sen / 100 : 0);
        setDpBalance(bal);
        setDpBalanceVendorKode(requestedVendorKode);
        const maxAlloc = Math.min(selectedInv.sisa_hutang ?? 0, bal);
        setForm(p => ({
          ...p,
          nominal: maxAlloc > 0 ? String(maxAlloc) : '0'
        }));
      } catch (error) {
        if (cancelled || requestId !== dpRequestSeq.current) return;
        setDpBalance(null);
        setDpBalanceVendorKode('');
        setDpError(error?.message || 'Gagal memeriksa saldo Uang Muka vendor');
      } finally {
        if (!cancelled && requestId === dpRequestSeq.current) setLoadingDp(false);
      }
    };

    refreshDpBalance();

    return () => {
      cancelled = true;
    };
  }, [form.metode, form.invoice_id, invoices]);

  // Petty Cash Holder Balance Preview (Informatif; validasi final oleh server)
  useEffect(() => {
    const requestId = ++pettyCashRequestSeq.current;
    let cancelled = false;

    const refreshPettyCashPreview = async () => {
      await Promise.resolve();
      if (cancelled || requestId !== pettyCashRequestSeq.current) return;

      setPettyCashPreview(null);
      setPettyCashError('');

      if (!createOpen || form.metode !== 'KAS_KECIL' || (!form.employee_kode && !form.worker_kode)) {
        setLoadingPettyCash(false);
        return;
      }

      const holderType = form.employee_kode ? 'EMPLOYEE' : 'WORKER';
      const holderKode = form.employee_kode || form.worker_kode;
      setLoadingPettyCash(true);
      try {
        const res = await getPettyCashSummary(form.tanggal ? { end_date: form.tanggal } : {});
        if (cancelled || requestId !== pettyCashRequestSeq.current) return;

        const list = Array.isArray(res) ? res : (res?.data || []);
        const matched = list.find((item) =>
          holderType === 'EMPLOYEE'
            ? item.employee_kode === holderKode
            : item.worker_kode === holderKode
        );
        if (matched) {
          setPettyCashPreview({
            sisa_saldo: Number(matched.sisa_saldo ?? 0),
            sisa_saldo_global: Number(matched.sisa_saldo_global ?? matched.sisa_saldo ?? 0),
          });
        } else {
          setPettyCashPreview({ sisa_saldo: 0, sisa_saldo_global: 0 });
        }
      } catch (error) {
        if (cancelled || requestId !== pettyCashRequestSeq.current) return;
        setPettyCashPreview(null);
        setPettyCashError(error?.message || 'Pratinjau saldo tidak tersedia');
      } finally {
        if (!cancelled && requestId === pettyCashRequestSeq.current) setLoadingPettyCash(false);
      }
    };

    refreshPettyCashPreview();

    return () => {
      cancelled = true;
    };
  }, [createOpen, form.metode, form.employee_kode, form.worker_kode, form.tanggal]);

  const invoiceOptions = invoices.map(inv => ({
    value: String(inv.kode || inv.id),
    label: `${inv.kode || inv.no_invoice || `Inv [${inv.id}]`} — ${inv.vendor_nama || inv.vendor_kode} (Sisa: ${formatRp(inv.sisa_hutang)})`
  }));

  const employeeOptions = employees.map(emp => ({
    value: emp.kode,
    label: `${emp.kode} — ${emp.nama}`
  }));

  const workerOptions = workers.map(wrk => ({
    value: wrk.kode,
    label: `${wrk.kode} — ${wrk.nama}`
  }));

  const selectedInv = useMemo(() => {
    return invoices.find(inv => String(inv.kode || inv.id) === String(form.invoice_id));
  }, [invoices, form.invoice_id]);

  const invTotal = selectedInv ? parseFloat(selectedInv.total || 0) : 0;
  const invPaid = selectedInv ? parseFloat(selectedInv.total_paid || 0) : 0;
  const invSisa = selectedInv ? parseFloat(selectedInv.sisa_hutang ?? Math.max(0, invTotal - invPaid)) : 0;
  const curNominal = parseFloat(form.nominal || 0);
  const remainingAfterPay = Math.max(0, invSisa - curNominal);

  const handleSave = async () => {
    if (!form.invoice_id || !form.tanggal || !form.nominal) {
      toast('Invoice, tanggal, dan nominal wajib diisi', 'error'); return;
    }
    const nom = parseFloat(form.nominal || 0);
    if (isNaN(nom) || nom <= 0) {
      toast('Nominal pembayaran harus lebih besar dari 0', 'error'); return;
    }

    const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(form.invoice_id));
    if (!selectedInv) { toast('Invoice tidak valid', 'error'); return; }
    if (!selectedInv.vendor_kode) { toast('Invoice tidak memiliki vendor yang valid', 'error'); return; }
    if (selectedInv.sisa_hutang !== undefined && nom > (selectedInv.sisa_hutang || 0)) {
      toast(`Nominal pembayaran melebihi sisa hutang (${formatRp(selectedInv.sisa_hutang)})`, 'error');
      return;
    }

    if (!form.metode || !allMethods.some(m => m.kode === form.metode)) {
      toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
    }

    if (form.metode === 'TRANSFER' && !form.bank_account_kode) {
      toast('Akun bank wajib diisi untuk metode Transfer', 'error'); return;
    }

    if (isCashMethod(form.metode) && cashAccounts.length > 1 && !form.settlement_coa_kode) {
      toast('Pilih Kas / Brankas pengeluaran uang tunai', 'error'); return;
    }

    if (form.metode === 'POTONG_DP') {
      if (loadingDp) {
        toast('Saldo Uang Muka vendor masih diperiksa', 'error');
        return;
      }
      if (dpError) {
        toast(dpError, 'error');
        return;
      }
      if (dpBalanceVendorKode !== selectedInv.vendor_kode) {
        toast('Saldo Uang Muka belum terverifikasi untuk vendor invoice ini', 'error');
        return;
      }
      if (dpBalance === null || dpBalance <= 0) {
        toast('Vendor ini tidak memiliki saldo Uang Muka (DP) yang cukup', 'error');
        return;
      }
      if (nom > dpBalance) {
        toast(`Nominal pembayaran melebihi saldo Uang Muka tersedia (${formatRp(dpBalance)})`, 'error');
        return;
      }
    }

    if (form.metode === 'KAS_KECIL') {
      if (!form.employee_kode && !form.worker_kode) {
        toast('Pilih pemegang kas kecil (Karyawan atau Tukang)', 'error');
        return;
      }
    }

    setSaving(true);
    try {
      await createPurchasePayment({
        tanggal: form.tanggal,
        vendor_kode: selectedInv.vendor_kode,
        payment_method_kode: form.metode,
        bank_account_kode: (form.metode === 'POTONG_DP' || form.metode === 'KAS_KECIL' || isCashMethod(form.metode)) ? null : (form.bank_account_kode || null),
        settlement_coa_kode: (isCashMethod(form.metode) && form.settlement_coa_kode) ? form.settlement_coa_kode : null,
        employee_kode: form.metode === 'KAS_KECIL' ? (form.employee_kode || null) : null,
        worker_kode: form.metode === 'KAS_KECIL' ? (form.worker_kode || null) : null,
        nominal_total: parseFloat(form.nominal),
        keterangan: form.keterangan || form.no_referensi || '',
        no_ref_eksternal: form.no_referensi || null,
        lines: [
          {
            invoice_kode: selectedInv.kode || selectedInv.no_invoice,
            nominal_alokasi: parseFloat(form.nominal),
            keterangan: form.keterangan || `Pelunasan tagihan`
          }
        ]
      });
      toast('Pembayaran berhasil dicatat', 'success');
      setCreateOpen(false);
      load();
      loadInvoices();
      loadHistory();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan pembayaran', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleVoid = async (kode) => {
    if (!window.confirm(`Void pembayaran ${kode}? Jurnal dan alokasi pelunasan akan dibatalkan.`)) return;
    setVoidLoading(kode);
    try {
      await voidPurchasePayment(kode);
      toast('Pembayaran berhasil di-void', 'success');
      load();
      loadInvoices();
      loadHistory();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan pembayaran', 'error');
    } finally {
      setVoidLoading(null);
    }
  };

  const handlePayInvoiceDirect = (inv) => {
    dpRequestSeq.current += 1;
    pettyCashRequestSeq.current += 1;
    const sisa = inv.sisa_hutang != null ? inv.sisa_hutang : inv.total;
    const initMetode = defaultMethodKode;
    setForm({
      invoice_id: inv.kode || inv.no_invoice,
      tanggal: today(),
      nominal: String(sisa || ''),
      bank_account_kode: initMetode === 'TRANSFER' ? (accounts[0]?.kode || '') : '',
      settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
      metode: initMetode,
      employee_kode: '',
      worker_kode: '',
      no_referensi: '',
      keterangan: `Pelunasan Faktur ${inv.kode || inv.no_invoice}`,
    });
    setPersonType('KARYAWAN');
    setDpBalance(null);
    setDpBalanceVendorKode('');
    setDpError('');
    setLoadingDp(false);
    setPettyCashPreview(null);
    setPettyCashError('');
    setLoadingPettyCash(false);
    setCreateOpen(true);
  };

  const filteredUnpaid = useMemo(() => {
    const q = unpaidSearch.toLowerCase().trim();
    return invoices.filter(inv => {
      if (!q) return true;
      const k = (inv.kode || inv.no_invoice || '').toLowerCase();
      const v = (inv.vendor_nama || inv.vendor_kode || '').toLowerCase();
      return k.includes(q) || v.includes(q);
    });
  }, [invoices, unpaidSearch]);

  const totalUnpaidPages = Math.max(1, Math.ceil(filteredUnpaid.length / PAGE_SIZE));
  const pagedUnpaid = useMemo(() => {
    const start = (unpaidPage - 1) * PAGE_SIZE;
    return filteredUnpaid.slice(start, start + PAGE_SIZE);
  }, [filteredUnpaid, unpaidPage]);

  const filteredHistory = useMemo(() => {
    const q = historySearch.toLowerCase().trim();
    if (!q) return rows;
    return rows.filter(r => {
      const k = (r.kode || '').toLowerCase();
      const vn = (r.vendor_nama || '').toLowerCase();
      const vk = (r.vendor_kode || '').toLowerCase();
      const inv = (r.first_invoice_kode || '').toLowerCase();
      const ref = (r.no_ref_eksternal || '').toLowerCase();
      return k.includes(q) || vn.includes(q) || vk.includes(q) || inv.includes(q) || ref.includes(q);
    });
  }, [rows, historySearch]);

  const totalHistoryPages = Math.max(1, Math.ceil(filteredHistory.length / PAGE_SIZE));
  const pagedHistory = useMemo(() => {
    const start = (historyPage - 1) * PAGE_SIZE;
    return filteredHistory.slice(start, start + PAGE_SIZE);
  }, [filteredHistory, historyPage]);

  const unpaidColumns = [
    { key: 'tanggal', label: 'Tanggal', width: '100px', render: (v) => formatDate(v) },
    {
      key: 'tanggal_jatuh', label: 'Jatuh Tempo', width: '120px',
      render: (v) => {
        if (!v) return '-';
        const isOverdue = v < today();
        return (
          <span className={`inline-flex items-center gap-1 font-mono-num text-xs ${isOverdue ? 'text-[var(--color-red)] font-bold' : ''}`}>
            {formatDate(v)}
            {isOverdue && <span className="px-1 py-0.2 rounded text-[10px] bg-[var(--color-red-light)] text-[var(--color-red)] font-semibold">Lewat</span>}
          </span>
        );
      }
    },
    { key: 'kode', label: 'No Faktur', width: '150px', render: (v) => <span className="font-mono-num text-xs font-semibold">{v}</span> },
    { key: 'vendor_nama', label: 'Vendor', render: (v, r) => v || r.vendor_kode || '-' },
    { key: 'total', label: 'Total Tagihan', width: '130px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
    { key: 'total_paid', label: 'Sudah Bayar', width: '120px', render: (v) => <span className="font-mono-num text-[var(--color-muted)]">{formatRp(v || 0)}</span> },
    {
      key: 'sisa_hutang', label: 'Sisa Hutang', width: '140px',
      render: (v, r) => (
        <span className="font-mono-num font-bold text-[var(--color-red-dark,#b91c1c)]">
          {formatRp(v != null ? v : r.total)}
        </span>
      )
    },
    {
      key: 'status', label: 'Status', width: '100px',
      render: (v) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold ${
          v === TX.PARTIAL ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]' :
          'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]'
        }`}>
          {v}
        </span>
      )
    },
    {
      key: '_actions', label: '', width: '110px',
      render: (_, r) => (
        <Button
          size="sm"
          variant="primary"
          onClick={() => handlePayInvoiceDirect(r)}
        >
          Bayar
        </Button>
      )
    }
  ];

  const columns = [
    { key: 'tanggal', label: 'Tanggal', width: '110px', render: (v) => formatDate(v) },
    {
      key: 'kode', label: 'No Dokumen', width: '170px',
      render: (v, row) => (
        <div>
          <div className="font-mono-num text-xs">{v}</div>
          {row.no_ref_eksternal && (
            <div className="font-mono-num text-[11px] text-[var(--color-muted)]">Ref: {row.no_ref_eksternal}</div>
          )}
        </div>
      )
    },
    {
      key: 'first_invoice_kode', label: 'Alokasi Faktur', width: '150px',
      render: (v, row) => <span className="font-mono-num text-xs">{v ? `${v}${row.invoice_count > 1 ? ` +${row.invoice_count - 1}` : ''}` : '-'}</span>
    },
    { key: 'vendor_nama', label: 'Vendor' },
    { key: 'nominal_total', label: 'Nominal', width: '140px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-green-dark)]">{formatRp(v)}</span> },
    { key: 'payment_method_label', label: 'Metode', width: '120px' },
    {
      key: 'status', label: 'Status', width: '90px',
      render: (v) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
          v === TX.POSTED ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' :
          v === TX.VOID ? 'bg-[var(--color-border)] text-[var(--color-muted)]' :
          'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]'
        }`}>
          {v}
        </span>
      )
    },
    {
      key: '_actions', label: '', width: '180px',
      render: (_, row) => (
        <div className="flex gap-1">
          <Button
            size="sm"
            variant="ghost"
            onClick={() => { setSelectedPaymentData(row); setDisbursementPreviewOpen(true); }}
            title="Pratinjau & Cetak Bukti Kas Keluar (A5 Landscape)"
          >
            💸 BKK (A5)
          </Button>
          {row.status === TX.POSTED && (
            <Button size="sm" variant="danger" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}>Void</Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Pembayaran Pembelian</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Histori pelunasan hutang dagang - PUR-04</p>
        </div>
        <Button onClick={openCreate}>+ Catat Pembayaran</Button>
      </div>

      <div className="p-3 rounded-xl bg-blue-50/80 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800/60 text-xs text-blue-900 dark:text-blue-200">
        <span className="font-semibold">Pengingat SOP Pelunasan AP:</span> Gunakan pola <strong>1 transfer bank = 1 BKK</strong> untuk kelancaran rekonsiliasi 1-ke-1, serta pastikan amplop Kas Kecil (<code>KAS_KECIL</code>) bertanggal &le; tanggal bayar.
      </div>

      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <KpiCard
            title="Total Sisa Hutang AP"
            value={formatRp(summary.total_hutang)}
            subtitle={`${(summary.count_outstanding || 0) + (summary.count_partial || 0)} Tagihan belum lunas`}
            color="amber"
          />
          <KpiCard
            title="Hutang Belum Dicicil"
            value={formatRp(summary.outstanding)}
            subtitle={`${summary.count_outstanding || 0} Faktur Belum Dibayar`}
            color="red"
          />
          <KpiCard
            title="Hutang Dalam Cicilan"
            value={formatRp(summary.partial)}
            subtitle={`${summary.count_partial || 0} Faktur Pembayaran Bertahap`}
            color="blue"
          />
        </div>
      )}

      {/* Tab Switcher & Search Toolbar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 border-b border-[var(--color-border)] pb-2">
        <div className="flex items-center gap-2">
          <button
            type="button"
            className={`px-4 py-2 text-sm font-semibold rounded-lg transition-colors flex items-center gap-2 ${
              activeTab === 'unpaid'
                ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)] shadow-xs'
                : 'text-[var(--color-muted)] hover:bg-[var(--color-bg-hover)]'
            }`}
            onClick={() => { setActiveTab('unpaid'); setUnpaidPage(1); }}
          >
            <span>Tagihan Belum Lunas</span>
            <span className="px-2 py-0.5 rounded-full text-xs font-mono-num font-bold bg-[var(--color-card)] text-[var(--color-fg)] border border-[var(--color-border)]">
              {filteredUnpaid.length}
            </span>
          </button>
          <button
            type="button"
            className={`px-4 py-2 text-sm font-semibold rounded-lg transition-colors flex items-center gap-2 ${
              activeTab === 'history'
                ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)] shadow-xs'
                : 'text-[var(--color-muted)] hover:bg-[var(--color-bg-hover)]'
            }`}
            onClick={() => { setActiveTab('history'); setHistoryPage(1); }}
          >
            <span>Riwayat Pembayaran</span>
            <span className="px-2 py-0.5 rounded-full text-xs font-mono-num font-bold bg-[var(--color-card)] text-[var(--color-fg)] border border-[var(--color-border)]">
              {filteredHistory.length}
            </span>
          </button>
        </div>

        {activeTab === 'unpaid' ? (
          <div className="flex items-center gap-2">
            <input
              type="text"
              placeholder="Cari no faktur / vendor..."
              className="px-3 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] w-full sm:w-64"
              value={unpaidSearch}
              onChange={(e) => { setUnpaidSearch(e.target.value); setUnpaidPage(1); }}
            />
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1.5">
              <input
                type="month"
                aria-label="Filter Periode Riwayat"
                title="Periode bulan (kosong = 30 Hari Terakhir)"
                className="px-2.5 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                value={historyPeriode}
                onChange={(e) => { setHistoryPeriode(e.target.value); setHistoryPage(1); }}
              />
              {historyPeriode ? (
                <button
                  type="button"
                  onClick={() => { setHistoryPeriode(''); setHistoryPage(1); }}
                  className="px-2 py-1.5 text-xs rounded-md border border-[var(--color-border)] bg-[var(--color-card)] text-[var(--color-muted)] hover:text-[var(--color-fg)]"
                  title="Kembali ke 30 Hari Terakhir"
                >
                  30 Hari Terakhir
                </button>
              ) : (
                <span className="text-[11px] text-[var(--color-muted)] px-1">30 Hari Terakhir</span>
              )}
            </div>
            <select
              aria-label="Filter Status Riwayat"
              className="px-2.5 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
              value={historyStatus}
              onChange={(e) => { setHistoryStatus(e.target.value); setHistoryPage(1); }}
            >
              <option value="">Semua Status</option>
              <option value={TX.POSTED}>{TX.POSTED}</option>
              <option value={TX.VOID}>{TX.VOID}</option>
            </select>
            <input
              type="text"
              placeholder="Cari no dokumen / faktur / vendor / no ref..."
              className="px-3 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] w-full sm:w-64"
              value={historySearch}
              onChange={(e) => { setHistorySearch(e.target.value); setHistoryPage(1); }}
            />
          </div>
        )}
      </div>

      <Card padding="sm">
        {activeTab === 'unpaid' ? (
          <>
            <DataTable
              columns={unpaidColumns}
              data={pagedUnpaid}
              loading={loading}
              emptyText={unpaidSearch ? 'Tidak ada tagihan yang cocok dengan pencarian.' : 'Semua tagihan pembelian telah lunas (bersih).'}
            />
            {filteredUnpaid.length > 0 && (
              <div className="flex flex-col sm:flex-row items-center justify-between gap-3 mt-3 pt-3 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
                <div>
                  Menampilkan {((unpaidPage - 1) * PAGE_SIZE) + 1} - {Math.min(unpaidPage * PAGE_SIZE, filteredUnpaid.length)} dari {filteredUnpaid.length} tagihan belum lunas
                </div>
                <div className="flex items-center gap-2">
                  <Button size="sm" variant="secondary" disabled={unpaidPage <= 1} onClick={() => setUnpaidPage(p => Math.max(1, p - 1))}>
                    Sebelumnya
                  </Button>
                  <span className="font-mono-num font-medium px-2">Halaman {unpaidPage} dari {totalUnpaidPages}</span>
                  <Button size="sm" variant="secondary" disabled={unpaidPage >= totalUnpaidPages} onClick={() => setUnpaidPage(p => Math.min(totalUnpaidPages, p + 1))}>
                    Berikutnya
                  </Button>
                </div>
              </div>
            )}
          </>
        ) : (
          <>
            <DataTable
              columns={columns}
              data={pagedHistory}
              loading={historyLoading}
              emptyText={(historyPeriode || historyStatus || historySearch) ? 'Tidak ada riwayat pembayaran yang cocok dengan filter.' : 'Belum ada transaksi pembayaran.'}
            />
            {filteredHistory.length > 0 && (
              <div className="flex flex-col sm:flex-row items-center justify-between gap-3 mt-3 pt-3 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
                <div>
                  Menampilkan {((historyPage - 1) * PAGE_SIZE) + 1} - {Math.min(historyPage * PAGE_SIZE, filteredHistory.length)} dari {filteredHistory.length} pembayaran
                </div>
                <div className="flex items-center gap-2">
                  <Button size="sm" variant="secondary" disabled={historyPage <= 1} onClick={() => setHistoryPage(p => Math.max(1, p - 1))}>
                    Sebelumnya
                  </Button>
                  <span className="font-mono-num font-medium px-2">Halaman {historyPage} dari {totalHistoryPages}</span>
                  <Button size="sm" variant="secondary" disabled={historyPage >= totalHistoryPages} onClick={() => setHistoryPage(p => Math.min(totalHistoryPages, p + 1))}>
                    Berikutnya
                  </Button>
                </div>
              </div>
            )}
          </>
        )}
      </Card>

      <Modal isOpen={createOpen} onClose={() => setCreateOpen(false)} title="Catat Pembayaran Pembelian" size="md" closeOnBackdrop={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={() => setCreateOpen(false)}>Batal</Button>
            <Button
              onClick={handleSave}
              loading={saving}
              disabled={
                saving ||
                !form.invoice_id ||
                !form.tanggal ||
                !form.nominal ||
                !form.metode ||
                (form.metode === 'TRANSFER' && !form.bank_account_kode) ||
                (isCashMethod(form.metode) && cashAccounts.length > 1 && !form.settlement_coa_kode) ||
                (form.metode === 'KAS_KECIL' && !form.employee_kode && !form.worker_kode)
              }
            >
              Simpan & Posting
            </Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="space-y-3">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Pilih Tagihan (Invoice) *</label>
            <SearchableSelect
              options={invoiceOptions}
              value={form.invoice_id}
              onChange={handleInvoiceChange}
              placeholder="-- Cari / Pilih Tagihan Outstanding --"
            />
          </div>

          {/* Financial Clue Box - Menghilangkan tebak-tebakan nilai invoice & sisa hutang */}
          {selectedInv && (
            <div className="p-3 bg-[var(--color-bg-secondary,#f8fafc)] rounded-lg border border-[var(--color-border)] space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-[var(--color-fg)]">Ringkasan Tagihan Vendor</span>
                <span className="text-[11px] font-mono-num text-[var(--color-muted)]">{selectedInv.kode || selectedInv.no_invoice}</span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                  <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Total Tagihan</div>
                  <div className="text-xs font-bold font-mono-num text-[var(--color-fg)] mt-0.5">{formatRp(invTotal)}</div>
                </div>
                <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                  <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Sudah Dibayar</div>
                  <div className="text-xs font-bold font-mono-num text-[var(--color-green-dark)] mt-0.5">{formatRp(invPaid)}</div>
                </div>
                <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                  <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Sisa Hutang</div>
                  <div className="text-xs font-bold font-mono-num text-[var(--color-red-dark,#b91c1c)] mt-0.5">{formatRp(invSisa)}</div>
                </div>
              </div>
              {invSisa > 0 && curNominal !== (form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa) && (
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={() => {
                      const maxFill = form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa;
                      setForm(p => ({ ...p, nominal: String(maxFill) }));
                    }}
                    className="text-xs px-2.5 py-1 rounded bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] hover:opacity-80 transition font-medium flex items-center gap-1 border border-[var(--color-blue-light)]"
                  >
                    ⚡ Bayar Lunas 100% ({formatRp(form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa)})
                  </button>
                </div>
              )}
            </div>
          )}

          {/* DP Balance Banner for POTONG_DP */}
          {form.metode === 'POTONG_DP' && form.invoice_id && (
            <div className={`p-3 rounded-md text-xs flex items-center justify-between transition-colors ${
              dpError
                ? 'bg-red-50 text-red-800 border border-red-200'
                : (dpBalance ?? 0) > 0
                ? 'bg-blue-50 text-blue-800 border border-blue-200'
                : 'bg-amber-50 text-amber-800 border border-amber-200'
            }`}>
              <div className="flex items-center gap-2">
                <span className="font-semibold">Saldo Uang Muka (DP) Vendor:</span>
              </div>
              <span className="font-mono-num font-bold text-sm">
                {loadingDp ? 'Memeriksa saldo...' : (dpError || formatRp(dpBalance ?? 0))}
              </span>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal Bayar *</label>
              <input type="date" className={inputClass} value={form.tanggal} onChange={(e) => setForm(p => ({ ...p, tanggal: e.target.value }))} />
            </div>
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-xs text-[var(--color-muted)]">Nominal (Rp) *</label>
                {selectedInv && invSisa > 0 && (
                  <span className="text-[11px] font-mono-num text-[var(--color-muted)]">Maks: {formatRp(invSisa)}</span>
                )}
              </div>
              <CurrencyInput min="1" step="any" className={`${inputClass} font-mono-num`} value={form.nominal} onChange={(e) => setForm(p => ({ ...p, nominal: e.target.value }))} />
              {selectedInv && (
                <div className="mt-1">
                  {(!form.nominal || curNominal <= 0) ? (
                    <p className="text-[11px] text-[var(--color-muted)]">💡 Boleh dicicil sesuai pengeluaran nyata.</p>
                  ) : curNominal > invSisa ? (
                    <p className="text-[11px] text-[var(--color-red-dark,#991b1b)] bg-[var(--color-red-light,#fee2e2)] p-1.5 rounded border border-red-200 font-medium">⚠️ Melebihi sisa hutang ({formatRp(invSisa)})! Maksimal: {formatRp(invSisa)}</p>
                  ) : form.metode === 'POTONG_DP' && dpBalance !== null && curNominal > dpBalance ? (
                    <p className="text-[11px] text-[var(--color-red-dark,#991b1b)] bg-[var(--color-red-light,#fee2e2)] p-1.5 rounded border border-red-200 font-medium">⚠️ Melebihi saldo DP ({formatRp(dpBalance)})!</p>
                  ) : curNominal === invSisa ? (
                    <p className="text-[11px] text-[var(--color-green-dark)] bg-[var(--color-green-light)] p-1.5 rounded border border-[var(--color-green-light)] font-medium">✅ Pembayaran Penuh: Tagihan vendor akan lunas 100% (Sisa menjadi Rp 0)</p>
                  ) : (
                    <p className="text-[11px] text-[var(--color-blue-dark)] bg-[var(--color-blue-light)] p-1.5 rounded border border-[var(--color-blue-light)] font-medium">
                      ℹ️ Pembayaran Cicilan: Sisa hutang menjadi <strong className="font-mono-num">{formatRp(remainingAfterPay)}</strong> (Status: PARTIAL)
                    </p>
                  )}
                </div>
              )}
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Metode *</label>
              <select className={inputClass} value={form.metode} onChange={(e) => handleMethodChange(e.target.value)}>
                <option value="">-- Pilih Metode --</option>
                {allMethods.map(m => (
                  <option key={m.kode} value={m.kode}>{m.label}</option>
                ))}
              </select>
              {allMethods.length === 0 && (
                <p className="text-[11px] text-[var(--color-red)] mt-1">Master metode pembayaran belum tersedia atau gagal dimuat.</p>
              )}
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">No Referensi</label>
              <input type="text" className={inputClass} value={form.no_referensi} placeholder="opsional" onChange={(e) => setForm(p => ({ ...p, no_referensi: e.target.value }))} />
            </div>

            {/* Skenario 1: TRANSFER BANK / CASH_BANK */}
            {(form.metode === 'TRANSFER' || form.metode === 'CASH_BANK') && (
              <div className="col-span-2">
                <label className="block text-xs font-semibold text-[var(--color-fg)] mb-1">
                  Akun Bank Pembayar {form.metode === 'TRANSFER' && <span className="text-[var(--color-red)]">*</span>}
                </label>
                <select
                  className={inputClass}
                  value={form.bank_account_kode}
                  onChange={(e) => setForm(p => ({ ...p, bank_account_kode: e.target.value }))}
                >
                  <option value="">
                    {form.metode === 'TRANSFER'
                      ? '-- Pilih Rekening Bank (BCA, Mandiri, dll.) --'
                      : '-- Opsional: Pilih Rekening Bank (kosong = Kas Utama) --'}
                  </option>
                  {accounts.map(acc => (
                    <option key={acc.kode} value={acc.kode}>
                      {acc.nama_bank || acc.bank_nama} - {acc.nomor_rekening || acc.no_rekening} ({acc.coa_kode})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Skenario 2: KAS TUNAI / MULTI-BRANKAS */}
            {isCashMethod(form.metode) && (
              <div className="col-span-2 p-3 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)] space-y-2">
                <label className="block text-xs font-semibold text-[var(--color-fg)]">
                  Sumber Pengeluaran Kas Fisik {cashAccounts.length > 1 && <span className="text-[var(--color-red)]">*</span>}
                </label>
                {cashAccounts.length > 1 ? (
                  <>
                    <select
                      className={inputClass}
                      value={form.settlement_coa_kode}
                      onChange={(e) => setForm(p => ({ ...p, settlement_coa_kode: e.target.value }))}
                    >
                      <option value="">-- Pilih Brankas / Kas Pengeluaran ({cashAccounts.length} Brankas) --</option>
                      {cashAccounts.map(c => (
                        <option key={c.kode} value={c.kode}>
                          {c.kode} - {c.nama}
                        </option>
                      ))}
                    </select>
                    <p className="text-[11px] text-[var(--color-muted)]">
                      Tersedia multi-brankas fisik. Pilih akun kas / brankas yang mengeluarkan uang tunai.
                    </p>
                  </>
                ) : (
                  <div className="text-xs text-[var(--color-green-dark)] bg-[var(--color-green-light)] p-2.5 rounded border border-[var(--color-green-light)] flex items-center gap-2">
                    <span className="text-base">💵</span>
                    <div>
                      <strong>Kas Tunai ({cashAccounts[0] ? `${cashAccounts[0].kode} - ${cashAccounts[0].nama}` : 'Kas Utama'}):</strong> Uang fisik dibayarkan tunai. Sistem otomatis mengkredit akun kas fisik tersebut tanpa rekening bank.
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Person Selection for KAS_KECIL */}
            {form.metode === 'KAS_KECIL' && (
              <div className="col-span-2 space-y-2 p-3 bg-[var(--color-bg-secondary,#f8fafc)] rounded-md border border-[var(--color-border)]">
                <label className="block text-xs font-semibold text-[var(--color-text)]">Pemegang Kas Kecil *</label>
                <div className="flex gap-4 items-center">
                  <label className="flex items-center gap-1.5 text-xs cursor-pointer">
                    <input
                      type="radio"
                      name="person_type"
                      checked={personType === 'KARYAWAN'}
                      onChange={() => {
                        pettyCashRequestSeq.current += 1;
                        setPersonType('KARYAWAN');
                        setPettyCashPreview(null);
                        setPettyCashError('');
                        setLoadingPettyCash(false);
                        setForm(p => ({ ...p, employee_kode: '', worker_kode: '' }));
                      }}
                    />
                    <span>Karyawan</span>
                  </label>
                  <label className="flex items-center gap-1.5 text-xs cursor-pointer">
                    <input
                      type="radio"
                      name="person_type"
                      checked={personType === 'TUKANG'}
                      onChange={() => {
                        pettyCashRequestSeq.current += 1;
                        setPersonType('TUKANG');
                        setPettyCashPreview(null);
                        setPettyCashError('');
                        setLoadingPettyCash(false);
                        setForm(p => ({ ...p, employee_kode: '', worker_kode: '' }));
                      }}
                    />
                    <span>Tukang</span>
                  </label>
                </div>
                <div>
                  {personType === 'KARYAWAN' ? (
                    <SearchableSelect
                      options={employeeOptions}
                      value={form.employee_kode}
                      onChange={(val) => {
                        pettyCashRequestSeq.current += 1;
                        setPettyCashPreview(null);
                        setPettyCashError('');
                        setForm(p => ({ ...p, employee_kode: val, worker_kode: '' }));
                      }}
                      placeholder="-- Pilih Karyawan Pemegang KK --"
                    />
                  ) : (
                    <SearchableSelect
                      options={workerOptions}
                      value={form.worker_kode}
                      onChange={(val) => {
                        pettyCashRequestSeq.current += 1;
                        setPettyCashPreview(null);
                        setPettyCashError('');
                        setForm(p => ({ ...p, worker_kode: val, employee_kode: '' }));
                      }}
                      placeholder="-- Pilih Tukang Pemegang KK --"
                    />
                  )}
                </div>

                {(form.employee_kode || form.worker_kode) && (
                  <div className="space-y-2 pt-1">
                    {loadingPettyCash ? (
                      <div className="p-2.5 rounded-md text-xs bg-blue-50 text-blue-800 border border-blue-200">
                        Memeriksa saldo kas kecil...
                      </div>
                    ) : pettyCashError ? (
                      <div
                        className="p-2.5 rounded-md text-xs bg-[var(--color-bg)] text-[var(--color-muted)] border border-[var(--color-border)]"
                        title={pettyCashError}
                      >
                        Pratinjau saldo tidak tersedia
                      </div>
                    ) : pettyCashPreview !== null && (
                      <>
                        <div className={`p-2.5 rounded-md text-xs border ${
                          pettyCashPreview.sisa_saldo > 0
                            ? 'bg-blue-50 text-blue-800 border-blue-200'
                            : 'bg-amber-50 text-amber-800 border-amber-200'
                        }`}>
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold">
                              Pratinjau Saldo Kas Kecil{form.tanggal ? ` (per ${formatDate(form.tanggal)})` : ''}:
                            </span>
                            <span className="font-mono-num font-bold text-sm">
                              {formatRp(pettyCashPreview.sisa_saldo)}
                            </span>
                          </div>
                          {pettyCashPreview.sisa_saldo_global !== pettyCashPreview.sisa_saldo && (
                            <div className="flex items-center justify-between gap-2 mt-1 text-[11px]">
                              <span>Saldo global (semua tanggal):</span>
                              <span className="font-mono-num font-semibold">
                                {formatRp(pettyCashPreview.sisa_saldo_global)}
                              </span>
                            </div>
                          )}
                          <p className="text-[11px] opacity-80 mt-1">
                            Angka merupakan pratinjau informatif; validasi final tetap dilakukan server saat posting.
                          </p>
                        </div>
                        {curNominal > pettyCashPreview.sisa_saldo && (
                          <div className="p-2 rounded-md text-[11px] bg-amber-50 text-amber-900 border border-amber-300 font-medium">
                            ⚠️ Nominal pembayaran ({formatRp(curNominal)}) melebihi pratinjau saldo kas kecil ({formatRp(pettyCashPreview.sisa_saldo)}). Validasi final tetap dilakukan server saat posting.
                          </div>
                        )}
                      </>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Keterangan</label>
            <input type="text" className={inputClass} value={form.keterangan} onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))} />
          </div>
        </div>
        </fieldset>
      </Modal>

      {/* Modal Pratinjau Bukti Kas/Bank Keluar (A5 Landscape WYSIWYG) */}
      <PurchaseDisbursementPreviewModal
        isOpen={disbursementPreviewOpen}
        onClose={() => setDisbursementPreviewOpen(false)}
        paymentData={selectedPaymentData}
        onPrinted={loadHistory}
      />
    </div>

  );
}
