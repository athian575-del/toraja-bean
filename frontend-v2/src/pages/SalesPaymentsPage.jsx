// [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Card, CurrencyInput, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getSalesPayments, createSalesPayment, voidSalesPayment, getSalesInvoices, previewSalesReceipt, printSalesReceipt
} from '../api/purchase';
import { listContractorBillings } from '../api/contractor_billing';
import { getBankAccounts } from '../api/bank';
// import { getPaymentMethods, getSettings } from '../api/settings';
import { getPaymentMethods } from '../api/settings'; // getSettings diarsipkan (unused)
import { getCoaList } from '../api/coa';
import { TX } from '../api/enums';
import CoaSelect from '../components/CoaSelect';
import SalesReceiptPreviewModal from '../components/SalesReceiptPreviewModal';
import VoidReasonModal from '../components/VoidReasonModal';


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

export default function SalesPaymentsPage() {
  const { toast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const [rows, setRows]         = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [methods, setMethods]   = useState([]);
  // const [settings, setSettings] = useState({}); // ARCHIVED: unused
  const [cashAccounts, setCashAccounts] = useState([]);
  const [loading, setLoading]   = useState(true);

  // Tab, Filter, & Pagination ERP Navigation
  const [activeTab, setActiveTab] = useState('unpaid'); // 'unpaid' | 'history'
  const [unpaidSearch, setUnpaidSearch] = useState('');
  const [unpaidPage, setUnpaidPage] = useState(1);
  const [historyPage, setHistoryPage] = useState(1);
  const PAGE_SIZE = 12; // 10-15 baris agar memori ringan & responsif

  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving]         = useState(false);
  const [receiptAction, setReceiptAction] = useState('');
  const [voidingKode, setVoidingKode] = useState('');
  const [voidModalTarget, setVoidModalTarget] = useState(null);
  const [voidReason, setVoidReason] = useState('');
  const [receiptPreviewOpen, setReceiptPreviewOpen] = useState(false);
  const [selectedPaymentData, setSelectedPaymentData] = useState(null);
  const [form, setForm] = useState({
    invoice_id: '',
    tanggal: today(),
    nominal: '',
    potongan_pph: '',
    no_bukti_potong: '',
    pph_jenis: '',
    bank_account_kode: '',
    settlement_coa_kode: '',
    metode: 'TRANSFER',
    no_referensi: '',
    keterangan: '',
  });

  const load = useCallback(() => {
    setLoading(true);
    Promise.all([
      getSalesPayments(),
      getSalesInvoices({ status: TX.OUTSTANDING }),
      getSalesInvoices({ status: TX.PARTIAL }).catch(() => []),
      listContractorBillings({ only_outstanding: true }).catch(() => []),
      getBankAccounts(),
      getPaymentMethods(),
      // getSettings().catch(() => ({})), // ARCHIVED: unused
      getCoaList({ is_leaf: 1, is_active: 1 }).catch(() => []),
    ])
      .then(([pays, invOut, invPart, kwtBillings, accs, meths, coas]) => {
        setRows(Array.isArray(pays) ? pays : (pays?.data || []));
        const outArr = Array.isArray(invOut) ? invOut : (invOut?.data || []);
        const partArr = Array.isArray(invPart) ? invPart : (invPart?.data || []);
        const seenSales = new Set();
        const normalizedSales = [];
        for (const inv of [...outArr, ...partArr]) {
          const key = String(inv.kode || inv.id);
          if (!key || seenSales.has(key)) continue;
          seenSales.add(key);
          normalizedSales.push({
            ...inv,
            doc_type: 'SALES_INVOICE',
            ui_key: `SALES_INVOICE:${key}`,
            doc_badge_label: 'Faktur Sales',
          });
        }
        const kwtArr = (Array.isArray(kwtBillings) ? kwtBillings : (kwtBillings?.data || []))
          .filter((kw) => kw.status === 'POSTED' && kw.tipe !== 'DP' && Number(kw.sisa_piutang_sen ?? 0) > 0)
          .map((kw) => ({
            ...kw,
            doc_type: 'KWITANSI',
            ui_key: `KWITANSI:${kw.kode}`,
            doc_badge_label: kw.tipe === 'RETENSI' ? 'Klaim Retensi' : 'Kwitansi Proyek',
            total: Number(kw.total ?? ((kw.total_sen || 0) / 100)),
            total_paid: Number(kw.total_paid ?? ((kw.total_paid_sen || 0) / 100)),
            sisa_piutang: Number(kw.sisa_piutang ?? ((kw.sisa_piutang_sen || 0) / 100)),
            status: kw.payment_status === 'PARTIAL' ? TX.PARTIAL : (kw.payment_status || 'BELUM_LUNAS'),
          }));
        setInvoices([...normalizedSales, ...kwtArr]);
        setAccounts(Array.isArray(accs) ? accs : (accs?.data || []));
        setMethods(Array.isArray(meths) ? meths : (meths?.data || []));
        // setSettings(sets || {}); // ARCHIVED: unused
        const coaArr = Array.isArray(coas) ? coas : (coas?.data || []);
        const cashOnly = coaArr.filter(c => c.anchor_1 === 'ROLE_CASH_PHYSICAL');
        setCashAccounts(cashOnly);
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  // Alias kompatibilitas untuk trigger refresh eksternal / tab focus
  const loadInvoices = useCallback(() => {
    load();
  }, [load]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      load();
    }, 0);
    const onFocus = () => {
      load();
    };
    window.addEventListener('focus', onFocus);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('focus', onFocus);
    };
  }, [load]);

  const allMethods = useMemo(() => {
    // Saring metode pembayaran resmi untuk penerimaan penjualan:
    // 1. TRANSFER  -> Transfer Bank (Pilih Akun Bank)
    // 2. TUNAI     -> Kas Tunai (Masuk ke Kas Kantor / Brankas)
    // 3. SETTLEMENT-> Settlement Non-Kas / Titipan Masuk (Pilih COA Penampung)
    // Catatan: Pemotongan Uang Muka (DP) dikelola khusus di modul Uang Muka Pelanggan
    const validCodes = ['TRANSFER', 'TUNAI', 'SETTLEMENT'];
    const filtered = (methods || []).filter(m => validCodes.includes(m.kode) && m.is_active);
    const map = new Map(filtered.map(m => [m.kode, m]));

    return [
      map.get('TRANSFER') || { kode: 'TRANSFER', label: 'Transfer Bank', is_non_cash: 0 },
      map.get('TUNAI') || { kode: 'TUNAI', label: 'Kas Tunai (Kas Kantor / Brankas)', is_non_cash: 0 },
      map.get('SETTLEMENT') || { kode: 'SETTLEMENT', label: 'Settlement Non-Kas / Titipan Masuk', is_non_cash: 1 },
    ];
  }, [methods]);

  const isTransfer = form.metode === 'TRANSFER';
  const isCash = form.metode === 'TUNAI' || form.metode === 'CASH';
  const isSettlement = form.metode === 'SETTLEMENT' || form.metode === 'INTERNAL';
  // const isNonCash = isSettlement; // ARCHIVED: unused

  const openCreate = () => {
    setForm({
      invoice_id: '', tanggal: today(), nominal: '', potongan_pph: '', no_bukti_potong: '', pph_jenis: '', bank_account_kode: '',
      settlement_coa_kode: '', metode: 'TRANSFER', no_referensi: '', keterangan: '',
    });
    setCreateOpen(true);
    load();
    loadInvoices();
  };

  const handleInvoiceChange = (e) => {
    const invId = e.target.value;
    const selectedInv = invoices.find(inv => (inv.ui_key || String(inv.kode || inv.id)) === invId || String(inv.kode || inv.id) === invId);
    setForm(p => ({
      ...p,
      invoice_id: invId,
      nominal: selectedInv ? String(selectedInv.sisa_piutang ?? 0) : '',
      potongan_pph: '',
      no_bukti_potong: '',
      pph_jenis: '',
    }));
  };

  const handleSave = async () => {
    if (!form.invoice_id || !form.tanggal || !form.nominal) {
      toast('Dokumen tagihan, tanggal, dan nominal wajib diisi', 'error'); return;
    }
    if (isTransfer && !form.bank_account_kode) {
      toast('Akun bank wajib dipilih untuk pembayaran transfer', 'error'); return;
    }
    if (isSettlement && !form.settlement_coa_kode) {
      toast('Akun COA Penampung / Settlement wajib dipilih untuk pelunasan settlement', 'error'); return;
    }
    if (isCash && cashAccounts.length > 1 && !form.settlement_coa_kode) {
      toast('Pilih Kas / Brankas penerima fisik uang tunai', 'error'); return;
    }
    const nom = parseFloat(form.nominal || 0);
    const potPph = parseFloat(form.potongan_pph || 0);
    const totalAlokasi = nom + potPph;
    if (isNaN(nom) || nom <= 0) {
      toast('Nominal penerimaan kas harus lebih besar dari 0', 'error'); return;
    }
    if (potPph < 0) {
      toast('Potongan PPh tidak boleh negatif', 'error'); return;
    }
    if (potPph > 0 && !form.pph_jenis) {
      toast('Pilih Jenis Pemotongan Pajak terlebih dahulu', 'error'); return;
    }
    setSaving(true);
    try {
      const selectedInv = invoices.find(inv => (inv.ui_key || String(inv.kode || inv.id)) === String(form.invoice_id) || String(inv.kode || inv.id) === String(form.invoice_id));
      if (!selectedInv) { toast('Dokumen tagihan tidak valid', 'error'); return; }
      const nomSen = Math.round(Number(nom || 0) * 100);
      const potPphSen = Math.round(Number(potPph || 0) * 100);
      const totalAlokasiSen = nomSen + potPphSen;
      const sisaPiutangSen = selectedInv.sisa_piutang_sen !== undefined
        ? Math.round(Number(selectedInv.sisa_piutang_sen || 0))
        : Math.round(Number(selectedInv.sisa_piutang || 0) * 100);
      if (selectedInv.sisa_piutang !== undefined && totalAlokasiSen > sisaPiutangSen) {
        toast(`Total alokasi (Kas + PPh: ${formatRp(totalAlokasiSen / 100)}) melebihi sisa piutang (${formatRp(selectedInv.sisa_piutang)})`, 'error');
        setSaving(false);
        return;
      }

      const isKwitansi = selectedInv.doc_type === 'KWITANSI';
      const linePayload = {
        ...(isKwitansi
          ? { kwitansi_kode: selectedInv.kode }
          : { invoice_kode: selectedInv.kode || selectedInv.no_invoice }),
        nominal_alokasi: totalAlokasi,
        potongan_pph: potPph,
        no_bukti_potong: form.no_bukti_potong || '',
        pph_jenis: potPph > 0 ? (form.pph_jenis || null) : null,
        keterangan: form.keterangan || (isKwitansi ? `Pelunasan kwitansi proyek ${selectedInv.kode}` : `Pelunasan piutang`),
      };

      await createSalesPayment({
        customer_kode: selectedInv.customer_kode,
        tanggal: form.tanggal,
        payment_method_kode: form.metode,
        bank_account_kode: isTransfer ? form.bank_account_kode : null,
        settlement_coa_kode: isSettlement
          ? form.settlement_coa_kode
          : (isCash && form.settlement_coa_kode ? form.settlement_coa_kode : null),
        nominal_total: nom,
        keterangan: form.keterangan || form.no_referensi || '',
        no_ref_eksternal: form.no_referensi || null,
        lines: [linePayload],
      });
      toast('Pembayaran berhasil dicatat', 'success');
      setCreateOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan pembayaran', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleReceipt = async (row, official) => {
    const kode = row.kode;
    if (!kode) return;
    setReceiptAction(`${kode}:${official ? 'print' : 'preview'}`);
    try {
      if (official) await printSalesReceipt(kode);
      else await previewSalesReceipt(kode);
    } catch (e) {
      toast(e?.message || 'Gagal membuat kwitansi', 'error');
    } finally {
      setReceiptAction('');
    }
  };

  const openVoidModal = (row) => {
    if (!row?.kode) return;
    setVoidModalTarget(row);
    setVoidReason('');
  };

  const closeVoidModal = () => {
    if (voidingKode) return;
    setVoidModalTarget(null);
    setVoidReason('');
  };

  const handleConfirmVoid = async () => {
    const kode = voidModalTarget?.kode;
    if (!kode) return;
    const trimmedReason = voidReason.trim();
    if (!trimmedReason) {
      toast('Alasan pembatalan (VOID) wajib diisi.', 'warning');
      return;
    }
    setVoidingKode(kode);
    try {
      await voidSalesPayment(kode, trimmedReason);
      toast(`Penerimaan ${kode} berhasil dibatalkan`, 'success');
      setVoidModalTarget(null);
      setVoidReason('');
      load();
      loadInvoices();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan penerimaan', 'error');
    } finally {
      setVoidingKode('');
    }
  };

  const columns = [
    { key: 'tanggal', label: 'Tanggal', width: '110px', render: (v) => formatDate(v) },
    { key: 'kode', label: 'No Dokumen', width: '150px', render: (v) => <span className="font-mono-num text-xs">{v}</span> },
    {
      key: 'allocation_count',
      label: 'Alokasi',
      width: '130px',
      render: (v, row) => (
        <div className="text-xs">
          <div>{`${v || 0} dokumen`}</div>
          {Array.isArray(row.target_kodes) && row.target_kodes.length > 0 && (
            <div className="text-[10px] font-mono text-[var(--color-muted)] truncate max-w-[120px]" title={row.target_kodes.join(', ')}>
              {row.target_kodes.join(', ')}
            </div>
          )}
        </div>
      ),
    },
    { key: 'customer_nama', label: 'Customer' },
    { key: 'nominal_total', label: 'Nominal', width: '140px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-blue-dark)]">{formatRp(v)}</span> },
    { key: 'payment_method_label', label: 'Metode', width: '110px', render: (v, row) => v || row.payment_method_kode },
    { key: 'status', label: 'Status', width: '110px', render: (v) => {
      const isVoid = v === TX.VOID;
      return (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
          isVoid ? 'bg-[var(--color-red-light,#fee2e2)] text-[var(--color-red-dark,#991b1b)]' : 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]'
        }`}>
          {isVoid ? 'Dibatalkan' : 'Tercatat'}
        </span>
      );
    } },
    { key: 'no_ref_eksternal', label: 'Ref', width: '120px', render: (v) => v || '-' },
    { key: 'actions', label: '', width: '230px', render: (_, row) => {
      const isVoid = row.status === TX.VOID;
      return (
        <div className="flex justify-end gap-1">
          <Button
            size="sm"
            variant="secondary"
            onClick={() => { setSelectedPaymentData(row); setReceiptPreviewOpen(true); }}
            title="Pratinjau &amp; Cetak Kwitansi Resmi (A5 Landscape)"
          >
            🧾 Kwitansi (A5)
          </Button>
          {!isVoid && (
            <Button
              size="sm"
              variant="danger"
              onClick={() => openVoidModal(row)}
              loading={voidingKode === row.kode}
              disabled={voidingKode === row.kode}
            >
              Batal
            </Button>
          )}
        </div>
      );
    } },
  ];

  const handlePayInvoiceDirect = useCallback((inv) => {
    const sisa = inv.sisa_piutang != null ? inv.sisa_piutang : inv.total;
    const isKwitansi = inv.doc_type === 'KWITANSI';
    setForm({
      invoice_id: inv.ui_key || String(inv.kode || inv.id),
      tanggal: today(),
      nominal: String(sisa || ''),
      potongan_pph: '',
      no_bukti_potong: '',
      pph_jenis: '',
      bank_account_kode: accounts[0]?.kode || '',
      settlement_coa_kode: cashAccounts[0]?.kode || '',
      metode: 'TRANSFER',
      no_referensi: '',
      keterangan: isKwitansi
        ? `Penerimaan Pembayaran Kwitansi Proyek ${inv.kode || ''}`
        : `Penerimaan Pembayaran Faktur ${inv.kode || inv.no_invoice || ''}`,
    });
    setCreateOpen(true);
  }, [accounts, cashAccounts]);

  useEffect(() => {
    const targetKw = searchParams.get('kwitansi');
    if (!targetKw || invoices.length === 0) return;
    const match = invoices.find((inv) => inv.doc_type === 'KWITANSI' && inv.kode === targetKw);
    if (match) {
      handlePayInvoiceDirect(match);
      setSearchParams({}, { replace: true });
    }
  }, [searchParams, setSearchParams, invoices, handlePayInvoiceDirect]);

  const filteredUnpaid = useMemo(() => {
    const q = unpaidSearch.toLowerCase().trim();
    return invoices.filter(inv => {
      if (!q) return true;
      const k = (inv.kode || inv.no_invoice || '').toLowerCase();
      const c = (inv.customer_nama || inv.customer_kode || '').toLowerCase();
      const b = (inv.doc_badge_label || '').toLowerCase();
      return k.includes(q) || c.includes(q) || b.includes(q);
    });
  }, [invoices, unpaidSearch]);

  const totalUnpaidPages = Math.max(1, Math.ceil(filteredUnpaid.length / PAGE_SIZE));
  const pagedUnpaid = useMemo(() => {
    const start = (unpaidPage - 1) * PAGE_SIZE;
    return filteredUnpaid.slice(start, start + PAGE_SIZE);
  }, [filteredUnpaid, unpaidPage]);

  const totalHistoryPages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const pagedHistory = useMemo(() => {
    const start = (historyPage - 1) * PAGE_SIZE;
    return rows.slice(start, start + PAGE_SIZE);
  }, [rows, historyPage]);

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
    {
      key: 'kode',
      label: 'No Dokumen',
      width: '190px',
      render: (v, r) => (
        <div className="flex flex-col gap-0.5">
          <span className="font-mono-num text-xs font-semibold">{v || r.no_invoice}</span>
          <span className={`inline-flex w-fit items-center px-1.5 py-0.2 rounded text-[10px] font-semibold ${
            r.doc_type === 'KWITANSI'
              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300'
              : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
          }`}>
            [{r.doc_badge_label || 'Faktur Sales'}]
          </span>
        </div>
      ),
    },
    { key: 'customer_nama', label: 'Pelanggan', render: (v, r) => v || r.customer_kode || '-' },
    { key: 'total', label: 'Total Tagihan', width: '130px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
    { key: 'total_paid', label: 'Sudah Diterima', width: '120px', render: (v) => <span className="font-mono-num text-[var(--color-muted)]">{formatRp(v || 0)}</span> },
    {
      key: 'sisa_piutang', label: 'Sisa Piutang', width: '140px',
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
      key: '_actions', label: '', width: '120px',
      render: (_, r) => (
        <Button
          size="sm"
          variant="primary"
          onClick={() => handlePayInvoiceDirect(r)}
        >
          Terima Bayar
        </Button>
      )
    }
  ];

  const selectedInv = useMemo(() => {
    return invoices.find(inv => (inv.ui_key || String(inv.kode || inv.id)) === String(form.invoice_id) || String(inv.kode || inv.id) === String(form.invoice_id));
  }, [invoices, form.invoice_id]);

  const invTotal = selectedInv ? parseFloat(selectedInv.total || 0) : 0;
  const invPaid = selectedInv ? parseFloat(selectedInv.total_paid || 0) : 0;
  const invSisa = selectedInv ? parseFloat(selectedInv.sisa_piutang ?? Math.max(0, invTotal - invPaid)) : 0;
  const curNominal = parseFloat(form.nominal || 0);
  const curPotonganPph = parseFloat(form.potongan_pph || 0);
  const curTotalAlokasi = curNominal + curPotonganPph;
  const remainingAfterPay = Math.max(0, invSisa - curTotalAlokasi);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Penerimaan Penjualan</h2>
          <p className="text-xs text-[var(--color-muted)]">Pencatatan pembayaran dari customer (AR)</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" onClick={() => { load(); loadInvoices(); }} loading={loading} title="Segarkan data penerimaan dari server">
            🔄 Segarkan
          </Button>
          <Button onClick={openCreate}>+ Catat Penerimaan</Button>
        </div>
      </div>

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
            <span>Riwayat Penerimaan</span>
            <span className="px-2 py-0.5 rounded-full text-xs font-mono-num font-bold bg-[var(--color-card)] text-[var(--color-fg)] border border-[var(--color-border)]">
              {rows.length}
            </span>
          </button>
        </div>

        {activeTab === 'unpaid' && (
          <div className="flex items-center gap-2">
            <input
              type="text"
              placeholder="Cari no faktur / customer..."
              className="px-3 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] w-full sm:w-64"
              value={unpaidSearch}
              onChange={(e) => { setUnpaidSearch(e.target.value); setUnpaidPage(1); }}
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
              emptyText={unpaidSearch ? 'Tidak ada tagihan yang cocok dengan pencarian.' : 'Semua tagihan piutang penjualan telah lunas (bersih).'}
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
              loading={loading}
              emptyText="Belum ada transaksi penerimaan."
            />
            {rows.length > 0 && (
              <div className="flex flex-col sm:flex-row items-center justify-between gap-3 mt-3 pt-3 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
                <div>
                  Menampilkan {((historyPage - 1) * PAGE_SIZE) + 1} - {Math.min(historyPage * PAGE_SIZE, rows.length)} dari {rows.length} penerimaan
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

      <Modal
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Catat Penerimaan Pembayaran"
        footer={
          <div className="flex justify-end space-x-2">
            <Button variant="secondary" onClick={() => setCreateOpen(false)}>Batal</Button>
            <Button
              onClick={handleSave}
              loading={saving}
              disabled={
                saving || !form.invoice_id || !form.tanggal || !form.nominal ||
                (isTransfer && !form.bank_account_kode) ||
                (isSettlement && !form.settlement_coa_kode) ||
                (isCash && cashAccounts.length > 1 && !form.settlement_coa_kode)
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
            <label className="block text-xs text-[var(--color-muted)] mb-1">Pilih Dokumen Tagihan (Faktur / Kwitansi Proyek) *</label>
            <select className={inputClass} value={form.invoice_id} onChange={handleInvoiceChange}>
              <option value="">-- Pilih Tagihan Outstanding --</option>
              {invoices.some(inv => inv.doc_type !== 'KWITANSI') && (
                <optgroup label="Faktur Penjualan (Sales)">
                  {invoices.filter(inv => inv.doc_type !== 'KWITANSI').map((inv) => (
                    <option key={inv.ui_key || inv.kode || inv.id} value={inv.ui_key || String(inv.kode || inv.id)}>
                      [Faktur Sales] {inv.kode || inv.no_invoice || `Inv [${inv.id}]`} - {inv.customer_nama || inv.customer_kode} (Sisa: {formatRp(inv.sisa_piutang)})
                    </option>
                  ))}
                </optgroup>
              )}
              {invoices.some(inv => inv.doc_type === 'KWITANSI') && (
                <optgroup label="Kwitansi Termin Proyek & Retensi">
                  {invoices.filter(inv => inv.doc_type === 'KWITANSI').map((inv) => (
                    <option key={inv.ui_key || inv.kode} value={inv.ui_key || String(inv.kode)}>
                      [{inv.doc_badge_label || 'Kwitansi Proyek'}] {inv.kode} - {inv.customer_nama || inv.customer_kode} (Sisa: {formatRp(inv.sisa_piutang)})
                    </option>
                  ))}
                </optgroup>
              )}
            </select>
          </div>

          {/* Financial Clue Box - Menghilangkan tebak-tebakan nilai invoice & sisa */}
          {selectedInv && (
            <div className="p-3 bg-[var(--color-bg-secondary,#f8fafc)] rounded-lg border border-[var(--color-border)] space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-[var(--color-fg)]">Ringkasan Tagihan Pelanggan</span>
                <span className="text-[11px] font-mono-num text-[var(--color-muted)]">{selectedInv.kode || selectedInv.no_invoice}</span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                  <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Total Faktur</div>
                  <div className="text-xs font-bold font-mono-num text-[var(--color-fg)] mt-0.5">{formatRp(invTotal)}</div>
                </div>
                <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                  <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Sudah Diterima</div>
                  <div className="text-xs font-bold font-mono-num text-[var(--color-blue-dark)] mt-0.5">{formatRp(invPaid)}</div>
                </div>
                <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                  <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Sisa Piutang</div>
                  <div className="text-xs font-bold font-mono-num text-[var(--color-red-dark,#b91c1c)] mt-0.5">{formatRp(invSisa)}</div>
                </div>
              </div>
              {invSisa > 0 && curTotalAlokasi !== invSisa && (
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={() => {
                      const pot = parseFloat(form.potongan_pph || 0);
                      const netCash = Math.max(0, invSisa - pot);
                      setForm(p => ({ ...p, nominal: String(netCash) }));
                    }}
                    className="text-xs px-2.5 py-1 rounded bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] hover:opacity-80 transition font-medium flex items-center gap-1 border border-[var(--color-blue-light)]"
                  >
                    ⚡ Bayar Lunas 100% ({formatRp(invSisa)})
                  </button>
                </div>
              )}
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal Terima *</label>
              <input type="date" className={inputClass} value={form.tanggal} onChange={(e) => setForm(p => ({ ...p, tanggal: e.target.value }))} />
            </div>
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-xs text-[var(--color-muted)]">Nominal Kas (Rp) *</label>
                {selectedInv && invSisa > 0 && (
                  <span className="text-[11px] font-mono-num text-[var(--color-muted)]">Maks: {formatRp(invSisa)}</span>
                )}
              </div>
              <CurrencyInput min="1" step="any" className={`${inputClass} font-mono-num`} value={form.nominal} onChange={(e) => setForm(p => ({ ...p, nominal: e.target.value }))} />
              {selectedInv && (
                <div className="mt-1">
                  {(!form.nominal || curNominal <= 0) ? (
                    <p className="text-[11px] text-[var(--color-muted)]">💡 Masukkan kas bersih yang diterima di rekening/kasir.</p>
                  ) : curTotalAlokasi > invSisa ? (
                    <p className="text-[11px] text-[var(--color-red-dark,#991b1b)] bg-[var(--color-red-light,#fee2e2)] p-1.5 rounded border border-red-200 font-medium">⚠️ Total alokasi (Kas + PPh: {formatRp(curTotalAlokasi)}) melebihi sisa piutang ({formatRp(invSisa)})!</p>
                  ) : curTotalAlokasi === invSisa ? (
                    <p className="text-[11px] text-[var(--color-green-dark)] bg-[var(--color-green-light)] p-1.5 rounded border border-[var(--color-green-light)] font-medium">✅ Pembayaran Penuh: Tagihan akan lunas 100% (Sisa menjadi Rp 0)</p>
                  ) : (
                    <p className="text-[11px] text-[var(--color-blue-dark)] bg-[var(--color-blue-light)] p-1.5 rounded border border-[var(--color-blue-light)] font-medium">
                      ℹ️ Pembayaran Cicilan: Sisa piutang menjadi <strong className="font-mono-num">{formatRp(remainingAfterPay)}</strong> (Status: PARTIAL)
                    </p>
                  )}
                </div>
              )}
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Penerimaan *</label>
              <select
                className={inputClass}
                value={form.metode}
                onChange={(e) => {
                  const val = e.target.value;
                  let defSettlement = '';
                  if (val === 'TUNAI' || val === 'CASH') {
                    defSettlement = cashAccounts.length === 1 ? cashAccounts[0].kode : '';
                  } else if (val === 'SETTLEMENT') {
                    defSettlement = form.settlement_coa_kode;
                  }
                  setForm(p => ({
                    ...p,
                    metode: val,
                    bank_account_kode: val === 'TRANSFER' ? p.bank_account_kode : '',
                    settlement_coa_kode: defSettlement,
                  }));
                }}
              >
                <option value="">-- Pilih Metode --</option>
                {allMethods.map(m => (
                  <option key={m.kode} value={m.kode}>{m.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">No Referensi / Bukti Transfer</label>
              <input type="text" className={inputClass} value={form.no_referensi} placeholder="opsional (no bukti / memo)" onChange={(e) => setForm(p => ({ ...p, no_referensi: e.target.value }))} />
            </div>

            {/* Skenario 1: TRANSFER BANK */}
            {isTransfer && (
              <div className="col-span-2">
                <label className="block text-xs font-semibold text-[var(--color-fg)] mb-1">
                  Akun Bank Penerima <span className="text-[var(--color-red)]">*</span>
                </label>
                <select
                  className={inputClass}
                  value={form.bank_account_kode}
                  onChange={(e) => setForm(p => ({ ...p, bank_account_kode: e.target.value }))}
                >
                  <option value="">-- Pilih Rekening Bank (BCA, Mandiri, dll.) --</option>
                  {accounts.map(acc => (
                    <option key={acc.kode} value={acc.kode}>
                      {acc.nama_bank || acc.bank_nama} - {acc.nomor_rekening || acc.no_rekening} ({acc.coa_kode})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Skenario 2: KAS TUNAI KANTOR / BRANKAS */}
            {isCash && (
              <div className="col-span-2 p-3 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)] space-y-2">
                <label className="block text-xs font-semibold text-[var(--color-fg)]">
                  Tujuan Penerimaan Kas Fisik {cashAccounts.length > 1 && <span className="text-[var(--color-red)]">*</span>}
                </label>
                {cashAccounts.length > 1 ? (
                  <>
                    <select
                      className={inputClass}
                      value={form.settlement_coa_kode}
                      onChange={(e) => setForm(p => ({ ...p, settlement_coa_kode: e.target.value }))}
                    >
                      <option value="">-- Pilih Brankas / Kas Fisik ({cashAccounts.length} Brankas) --</option>
                      {cashAccounts.map(c => (
                        <option key={c.kode} value={c.kode}>
                          {c.kode} - {c.nama}
                        </option>
                      ))}
                    </select>
                    <p className="text-[11px] text-[var(--color-muted)]">
                      Tersedia multi-brankas fisik. Pilih akun kas / brankas yang menerima fisik uang tunai.
                    </p>
                  </>
                ) : (
                  <div className="text-xs text-[var(--color-green-dark)] bg-[var(--color-green-light)] p-2.5 rounded border border-[var(--color-green-light)] flex items-center gap-2">
                    <span className="text-base">💵</span>
                    <div>
                      <strong>Kas Tunai ({cashAccounts[0] ? `${cashAccounts[0].kode} - ${cashAccounts[0].nama}` : 'Kas Utama'}):</strong> Uang fisik diterima di kasir/kantor. Sistem otomatis mendebit akun kas fisik tersebut tanpa rekening bank.
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Skenario 4: SETTLEMENT NON-KAS / TITIPAN */}
            {isSettlement && (
              <div className="col-span-2 space-y-1.5 bg-[var(--color-bg)] p-3 rounded-lg border border-[var(--color-border)]">
                <label className="block text-xs font-semibold text-[var(--color-fg)]">
                  Akun Penampung Settlement (COA Lawan) <span className="text-[var(--color-red)]">*</span>
                </label>
                <CoaSelect
                  value={form.settlement_coa_kode}
                  onChange={(v) => setForm(p => ({ ...p, settlement_coa_kode: v }))}
                  filterType="SETTLEMENT"
                />
                <p className="text-[11px] text-[var(--color-blue-dark)] bg-[var(--color-blue-light)] p-2 rounded border border-[var(--color-blue-light)] leading-relaxed">
                  ℹ️ <strong>Khusus Titipan Masuk / Kliring / Barter:</strong> Menampilkan akun penampung & kliring neraca (termasuk nomor akun 9 / 2 / 1 bertaksonomi kliring/titipan). Akun laba rugi (beban/pendapatan) diblokir otomatis.
                </p>
              </div>
            )}
          </div>

          {/* Potongan PPh Withholding Section */}
          <div className="p-3 bg-[var(--color-bg-secondary,#f8fafc)] rounded-lg border border-[var(--color-border)] space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-[var(--color-fg)]">Pemotongan PPh oleh Klien (Bukti Potong)</span>
              <span className="text-[11px] text-[var(--color-muted)]">Opsional jika Klien memotong PPh Final / PPh 23</span>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Potongan PPh (Rp)</label>
                <CurrencyInput
                  min="0"
                  step="any"
                  className={`${inputClass} font-mono-num`}
                  value={form.potongan_pph}
                  onChange={(e) => setForm(p => ({ ...p, potongan_pph: e.target.value }))}
                  placeholder="0 (jika ada potongan PPh)"
                />
              </div>
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Jenis Pemotongan Pajak</label>
                <select
                  className={inputClass}
                  value={form.pph_jenis}
                  onChange={(e) => setForm(p => ({ ...p, pph_jenis: e.target.value }))}
                >
                  <option value="">-- Pilih Jenis Potongan PPh --</option>
                  <option value="PPH_FINAL">PPh Final Konstruksi (Beban Laba Rugi)</option>
                  <option value="PPH_23">PPh 23 Jasa/Sewa (Uang Muka Pajak Aset)</option>
                  <option value="PPH_FINAL_UMKM">PPh Final UMKM 0,5% (PP 55/2022)</option>
                </select>
              </div>
              <div className="col-span-2">
                <label className="block text-xs text-[var(--color-muted)] mb-1">No. Bukti Potong (Bupot)</label>
                <input
                  type="text"
                  className={inputClass}
                  value={form.no_bukti_potong}
                  onChange={(e) => setForm(p => ({ ...p, no_bukti_potong: e.target.value }))}
                  placeholder="Contoh: BUPOT-WHT-2026-0001 (opsional)"
                />
              </div>
            </div>
            {curPotonganPph > 0 && (
              <div className="text-[11px] p-2 bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] rounded border border-[var(--color-blue-light)] space-y-1">
                <div className="flex justify-between">
                  <span>Kas yang diterima nyata:</span>
                  <strong className="font-mono-num">{formatRp(curNominal)}</strong>
                </div>
                <div className="flex justify-between">
                  <span>
                    {form.pph_jenis === 'PPH_23'
                      ? 'Potongan PPh 23 (Uang Muka Pajak):'
                      : form.pph_jenis === 'PPH_FINAL_UMKM'
                      ? 'Potongan PPh Final UMKM 0.5%:'
                      : 'Potongan PPh Final (Beban Laba Rugi):'}
                  </span>
                  <strong className="font-mono-num">{formatRp(curPotonganPph)}</strong>
                </div>
                <div className="flex justify-between border-t border-[var(--color-blue-light)] pt-1 font-semibold">
                  <span>Total Piutang Dilunaskan:</span>
                  <strong className="font-mono-num">{formatRp(curTotalAlokasi)}</strong>
                </div>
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

      {/* Modal Pratinjau Kwitansi Penjualan (A5 Landscape WYSIWYG) */}
      <SalesReceiptPreviewModal
        isOpen={receiptPreviewOpen}
        onClose={() => setReceiptPreviewOpen(false)}
        paymentData={selectedPaymentData}
        onPrinted={load}
      />

      <VoidReasonModal
        isOpen={Boolean(voidModalTarget)}
        onClose={closeVoidModal}
        onConfirm={handleConfirmVoid}
        title={`Batalkan Penerimaan Penjualan (VOID): ${voidModalTarget?.kode || ''}`}
        consequences={[
          'Sistem akan membukukan Jurnal Pembalik (Reversal Entry) untuk kas/bank, piutang, dan potongan PPh (bila ada).',
          'Klaim mutasi bank terkait penerimaan ini akan dilepaskan otomatis.',
          'Sisa piutang pada faktur atau kwitansi proyek terkait akan dipulihkan.',
        ]}
        requireReason={true}
        reason={voidReason}
        onReasonChange={setVoidReason}
        placeholder="Contoh: Salah pilih rekening bank / nominal transfer keliru..."
        confirmLabel="Konfirmasi VOID Penerimaan"
        loading={Boolean(voidingKode)}
      />
    </div>

  );
}
