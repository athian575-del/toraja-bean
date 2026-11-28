// [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Pemisahan Pajak 3-Arah (PPN / PB1 / PPH) Penjualan]
import { getLocalDateStr, getLocalMonthStartStr, formatDate } from '../utils/date';
import { formatRp, calcTaxBpSen } from '../utils/format';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, CurrencyInput, DataTable, Button, Modal, SearchableSelect, AsyncSearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getSalesInvoices, getSalesInvoice,
  createSalesInvoice, voidSalesInvoice, previewSalesInvoice, printSalesInvoice,
  getSalesSummary, downloadSalesRegisterPdf, getTaxRates
} from '../api/purchase';
import { getProjects } from '../api/project';
import { getSettings } from '../api/settings';
import { useAppContext } from '../context/AppContext';
import { getCustomers } from '../api/partner';
import { TX } from '../api/enums';
import { getInventoryItems, getInventoryLocations } from '../api/inventory';
import CoaSelect from '../components/CoaSelect';
import CommercialInvoicePreviewModal from '../components/CommercialInvoicePreviewModal';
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

const STATUS_COLORS = {
  OUTSTANDING: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
  LUNAS:       'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  PAID:        'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  VOID:        'bg-[var(--color-border)] text-[var(--color-muted)]',
  PARTIAL:     'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]',
};

const emptyLine = () => ({
  deskripsi: '',
  jumlah: '',
  harga_satuan: '',
  coa_kode: '',
  inv_item_kode: '',
  item_jenis: '',
  diskon_tipe: 'rp', // 'rp' atau 'persen'
  diskon_nilai: '',
  nominal_diskon: 0,
  tax_rate_kode: '',
});

export default function SalesInvoicesPage() {
  const { toast } = useToast();
  const { settings: appSettings } = useAppContext();
  const [rows, setRows]         = useState([]);
  const [locations, setLocations] = useState([]);
  const [taxRates, setTaxRates]   = useState([]);
  const [settings, setSettings]   = useState({});
  const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
  const [projects, setProjects]   = useState([]);
  const [summary, setSummary]   = useState(null);
  const [loading, setLoading]   = useState(true);
  const [reportDateRange, setReportDateRange] = useState({
    start: getLocalMonthStartStr(),
    end: getLocalDateStr()
  });

  const [detailOpen, setDetailOpen]   = useState(false);
  const [detailData, setDetailData]   = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const [createOpen, setCreateOpen] = useState(false);
  const [headerExpanded, setHeaderExpanded] = useState(true);
  const [saving, setSaving]         = useState(false);
  const [form, setForm] = useState({
    customer_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
    keterangan: '', location_kode: '', default_coa_kode: '', cost_center: '', kurs: '1.00', lines: [emptyLine()],
  });

  const [voidLoading, setVoidLoading] = useState(null);
  const [voidModalTarget, setVoidModalTarget] = useState(null);
  const [voidReason, setVoidReason] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [documentAction, setDocumentAction] = useState('');
  const [invoicePreviewOpen, setInvoicePreviewOpen] = useState(false);
  const [selectedInvoiceKode, setSelectedInvoiceKode] = useState('');

  const openInvoicePreview = (kode) => {
    setSelectedInvoiceKode(kode);
    setInvoicePreviewOpen(true);
  };

  const load = useCallback(() => {
    setLoading(true);
    const params = {};
    if (filterStatus) params.status = filterStatus;
    Promise.all([
      getSalesInvoices(params),
      getSalesSummary().catch(() => null),
      getProjects().catch(() => []),
    ])
      .then(([invs, sum, projs]) => {
        setRows(Array.isArray(invs) ? invs : (invs.data || []));
        setSummary(sum);
        setProjects(Array.isArray(projs) ? projs : (projs?.data || []));
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [filterStatus, toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    const onFocus = () => { load(); };
    window.addEventListener('focus', onFocus);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('focus', onFocus);
    };
  }, [load]);

  const openDetail = (id) => {
    setDetailOpen(true); setDetailLoading(true);
    getSalesInvoice(id)
      .then(setDetailData)
      .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
      .finally(() => setDetailLoading(false));
  };

  const openCreate = () => {
    setForm({ customer_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '', keterangan: '', location_kode: '', default_coa_kode: '', cost_center: '', kurs: '1.00', lines: [emptyLine()] });
    setHeaderExpanded(true);
    setCreateOpen(true);
    load();
    getTaxRates().then(res => setTaxRates(Array.isArray(res) ? res : (res.data || []))).catch(console.error);
    getSettings()
      .then((res) => {
        const st = res || {};
        setSettings(st);
        if (String(st?.inv_enabled ?? '0').trim() === '1') {
          getInventoryLocations().then(r => setLocations(Array.isArray(r) ? r : (r.data || []))).catch(console.error);
        } else {
          setLocations([]);
        }
      })
      .catch(console.error);
    getProjects().then(res => setProjects(Array.isArray(res) ? res : (res?.data || []))).catch(console.error);
  };

  const projectOptions = useMemo(() => {
    const activeProjects = (projects || []).filter(p => p.status === 'Aktif' || !p.status);
    if (form.customer_kode) {
      const forCust = activeProjects.filter(p => p.customer_kode === form.customer_kode);
      return forCust.map(p => ({
        value: p.kode,
        label: `${p.kode} - ${p.nama}`,
      }));
    }
    return activeProjects.map(p => ({
      value: p.kode,
      label: `${p.kode} - ${p.nama}${p.customer_kode ? ` (${p.customer_kode})` : ''}`,
    }));
  }, [projects, form.customer_kode]);

  const aggregatedSummary = useMemo(() => {
    if (!summary) return null;
    if (Array.isArray(summary)) {
      return summary.reduce((acc, curr) => ({
        total_invoice: acc.total_invoice + (curr.total_invoice || 0),
        total_paid: acc.total_paid + (curr.total_paid || 0),
        sisa_piutang: acc.sisa_piutang + (curr.sisa_piutang || 0),
        jumlah_invoice: acc.jumlah_invoice + (curr.jumlah_invoice || 0),
      }), { total_invoice: 0, total_paid: 0, sisa_piutang: 0, jumlah_invoice: 0 });
    }
    return summary;
  }, [summary]);

  const [selectedCustomerData, setSelectedCustomerData] = useState(null);

  const handleCustomerChange = async (val) => {
    setForm((p) => {
      const activeProjects = (projects || []).filter(proj => (proj.status === 'Aktif' || !proj.status) && proj.customer_kode === val);
      const isCurrentProjectValid = activeProjects.some(proj => proj.kode === p.cost_center);
      return {
        ...p,
        customer_kode: val,
        cost_center: isCurrentProjectValid ? p.cost_center : '',
      };
    });
    if (val) {
      try {
        const data = await getCustomers({ q: val, limit: 1 });
        const all = Array.isArray(data) ? data : (data?.data || []);
        const found = all.find(c => c.kode === val) || all[0] || null;
        setSelectedCustomerData(found);
      } catch (err) {
        setSelectedCustomerData(null);
      }
    } else {
      setSelectedCustomerData(null);
    }
  };

  const setLine = (idx, field, val) =>
    setForm((prev) => ({
      ...prev,
      lines: prev.lines.map((l, i) => {
        if (i !== idx) return l;
        const updated = { ...l, [field]: val };
        if (field === 'jumlah' || field === 'harga_satuan') {
          const qty = parseFloat(field === 'jumlah' ? val : l.jumlah || 0);
          const price = parseFloat(field === 'harga_satuan' ? val : l.harga_satuan || 0);
          const gross = qty * price;
          // let nomDisc = 0; // KODE LAMA ARSIP (no-useless-assignment)
          const nomDisc = l.diskon_tipe === 'persen'
            ? Math.round(gross * (parseFloat(l.diskon_nilai || 0) / 100))
            : Math.min(gross, parseFloat(l.diskon_nilai || 0));
          updated.nominal_diskon = nomDisc;
        }
        return updated;
      }),
    }));

  const addLine = () => {
    if (!form.customer_kode) {
      toast('Pilih Pelanggan terlebih dahulu di bagian header', 'warning');
      return;
    }
    const lastLine = form.lines[form.lines.length - 1];
    if (lastLine) {
      const hasItem = !!(lastLine.inv_item_kode && String(lastLine.inv_item_kode).trim());
      const hasDesc = !!(lastLine.deskripsi && String(lastLine.deskripsi).trim());
      if (!hasItem && !hasDesc) {
        toast('Lengkapi item barang atau rincian transaksi pada baris saat ini sebelum menambah baris baru', 'warning');
        return;
      }
    }
    setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
  };

  const removeLine = (idx) => setForm((p) => {
    if (p.lines.length <= 1) return p;
    return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
  });

  const totalGross = form.lines.reduce((s, l) => s + (parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0)), 0);
  const totalDiskon = form.lines.reduce((s, l) => s + (parseFloat(l.nominal_diskon || 0)), 0);
  const subtotal = Math.max(0, totalGross - totalDiskon);

  const { totalPpn, totalPb1, totalPph } = useMemo(() => {
    let ppnSumSen = 0;
    let pb1SumSen = 0;
    let pphSumSen = 0;
    form.lines.forEach((l) => {
      if (!l.tax_rate_kode) return;
      const t = (taxRates || []).find((tr) => tr.kode === l.tax_rate_kode);
      if (!t) return;
      const lineNom = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
      const lineDiskon = parseFloat(l.nominal_diskon || 0);
      const lineNet = Math.max(0, lineNom - lineDiskon);
      const rateBp = Number(t.tarif_bp || 0);
      const taxSen = calcTaxBpSen(lineNet, rateBp);
      const jenis = String(t.jenis || '').toUpperCase();
      if (jenis === 'PPN') {
        ppnSumSen += taxSen;
      } else if (jenis === 'PB1') {
        pb1SumSen += taxSen;
      } else if (jenis === 'PPH') {
        pphSumSen += taxSen;
      }
    });
    return {
      totalPpn: ppnSumSen / 100,
      totalPb1: pb1SumSen / 100,
      totalPph: pphSumSen / 100,
    };
  }, [form.lines, taxRates]);

  const grandTotal = useMemo(() => {
    return Math.max(0, subtotal + totalPpn + totalPb1 - totalPph);
  }, [subtotal, totalPpn, totalPb1, totalPph]);

  const isPkp = String(settings?.status_pkp || '0').trim() === '1';
  const isPkpDateValid = useMemo(() => {
    if (!isPkp) return false;
    if (!settings?.pkp_effective_date) return true;
    return form.tanggal >= settings.pkp_effective_date;
  }, [isPkp, settings?.pkp_effective_date, form.tanggal]);

  const isCustomerWithoutNpwp = useMemo(() => {
    if (!form.customer_kode || !selectedCustomerData) return false;
    const npwp = String(selectedCustomerData.npwp || '').trim();
    return !npwp || npwp === '-' || npwp === '0';
  }, [form.customer_kode, selectedCustomerData]);

  // Pajak pada faktur penjualan mencakup:
  // 1. PPN Keluaran (hanya jika perusahaan PKP dan tanggal transaksi sah sesuai pengukuhan PKP)
  // 2. Pemotongan PPh Komersial / WHT (mis. PPh 23 Jasa 2%) yang dipotong oleh klien/pelanggan
  // Pajak internal Payroll (BPJS) dan faktor pengali non-NPWP dikecualikan.
  const availableTaxRates = useMemo(() => {
    return (taxRates || []).filter((t) => {
      const jenis = String(t.jenis || '').toUpperCase();
      if (t.is_ready_sales !== true) return false;
      if (jenis === 'PPN') return isPkpDateValid;
      return true;
    });
  }, [taxRates, isPkpDateValid]);

  const handleSave = async () => {
    if (!form.customer_kode || !form.tanggal) { toast('Customer dan tanggal wajib diisi', 'error'); return; }
    if (form.lines.some((l) => !l.deskripsi || !l.jumlah || !l.harga_satuan)) {
      toast('Semua baris harus diisi lengkap', 'error'); return;
    }
    if (invEnabled && form.lines.some(l => l.inv_item_kode && l.item_jenis !== 'JASA') && !form.location_kode) {
      toast('Gudang Pengeluaran wajib dipilih jika menjual barang fisik', 'error'); return;
    }

    // Uji 1: Prevent negative nominal
    const hasNegative = form.lines.some(l => parseFloat(l.jumlah) <= 0 || parseFloat(l.harga_satuan) < 0);
    if (hasNegative) { toast('Qty harus > 0 dan harga tidak boleh negatif', 'error'); return; }

    const hasPpnLine = form.lines.some((l) => {
      if (!l.tax_rate_kode) return false;
      const t = (taxRates || []).find((tr) => tr.kode === l.tax_rate_kode);
      return t && String(t.jenis || '').toUpperCase() === 'PPN';
    });
    if (hasPpnLine && !isPkpDateValid) {
      toast(`Tanggal faktur (${form.tanggal}) mendahului tanggal pengukuhan PKP (${settings.pkp_effective_date}). PPN tidak dapat dipungut.`, 'error');
      return;
    }

    setSaving(true);
    try {
      await createSalesInvoice({
        customer_kode: form.customer_kode,
        cost_center: form.cost_center || null,
        no_invoice: form.no_invoice || '',
        tanggal: form.tanggal,
        tanggal_jatuh: form.jatuh_tempo || '',
        keterangan: form.keterangan || '',
        location_kode: invEnabled ? (form.location_kode || '') : '',
        default_coa_kode: form.default_coa_kode || '',
        mata_uang_kode: 'IDR',
        kurs: String(form.kurs || '1.00'),
        lines: form.lines.map((l) => {
          const effectiveTaxRate = availableTaxRates.some((t) => t.kode === l.tax_rate_kode)
            ? l.tax_rate_kode
            : null;
          return {
            keterangan: l.deskripsi || '',
            nominal: parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0),
            nominal_diskon: parseFloat(l.nominal_diskon || 0),
            coa_kode: l.coa_kode || '',
            cost_center: form.cost_center || null,
            inv_item_kode: l.inv_item_kode || null,
            qty: parseFloat(l.jumlah || 0),
            satuan: l.satuan || '',
            taxes: effectiveTaxRate ? [effectiveTaxRate] : [],
          };
        }),
      });
      toast('Invoice penjualan berhasil dibuat', 'success');
      setCreateOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan invoice', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleCommercialInvoice = async (kind) => {
    if (!detailData) return;
    setDocumentAction(kind);
    try {
      if (kind === 'preview') await previewSalesInvoice(detailData.kode);
      else await printSalesInvoice(detailData.kode);
      if (kind === 'print') toast('Faktur resmi berhasil dicetak dan dicatat pada audit', 'success');
    } catch (error) {
      toast(error?.message || 'Gagal menghasilkan faktur penjualan', 'error');
    } finally {
      setDocumentAction('');
    }
  };

  const openVoidModal = (target) => {
    const id = typeof target === 'object' ? target.kode : target;
    const rowStatus = typeof target === 'object' ? target.status : (detailData?.kode === id ? detailData.status : null);

    if (rowStatus && (rowStatus === TX.PARTIAL || rowStatus === TX.LUNAS)) {
      alert(`Faktur ${id} berstatus ${rowStatus} dan memiliki transaksi penerimaan/pembayaran aktif.\n\nSesuai standar akuntansi akrual, faktur tidak dapat dibatalkan langsung sebelum seluruh voucher pembayaran terkait dibatalkan.\n\nSilakan buka menu Penerimaan Penjualan (Sales Payments) dan batalkan (VOID) penerimaan pembayaran terkait terlebih dahulu.`);
      return;
    }

    setVoidModalTarget({ kode: id, status: rowStatus });
    setVoidReason('');
  };

  const closeVoidModal = () => {
    if (voidLoading) return;
    setVoidModalTarget(null);
    setVoidReason('');
  };

  const handleConfirmVoid = async () => {
    if (!voidModalTarget?.kode) return;
    const id = voidModalTarget.kode;
    const trimmedReason = voidReason.trim();
    if (!trimmedReason) {
      toast('Alasan pembatalan (VOID) wajib diisi.', 'warning');
      return;
    }
    setVoidLoading(id);
    try {
      await voidSalesInvoice(id, trimmedReason);
      toast('Invoice berhasil di-void', 'success');
      setVoidModalTarget(null);
      setVoidReason('');
      load();
      if (detailOpen) { setDetailOpen(false); setDetailData(null); }
    } catch (e) {
      toast(e?.message || 'Gagal void', 'error');
    } finally {
      setVoidLoading(null);
    }
  };

  const columns = [
    { key: 'tanggal', label: 'Tanggal', width: '110px', render: (v) => formatDate(v) },
    {
      key: 'kode', label: 'No Invoice', width: '160px',
      render: (v, row) => (
        <button className="text-[var(--color-blue)] hover:underline font-medium text-left text-xs font-mono-num" onClick={() => openDetail(row.kode)}>{v || `Inv [${row.kode}]`}</button>
      ),
    },
    { key: 'customer_nama', label: 'Customer', render: (v, row) => v || row.customer_kode || '-' },
    {
      key: 'cost_center', label: 'Proyek', width: '150px',
      render: (v) => {
        if (!v) return <span className="text-[var(--color-muted)] text-xs">-</span>;
        const proj = projects.find(p => p.kode === v);
        return (
          <span className="inline-flex flex-col text-xs" title={proj ? `${proj.kode} - ${proj.nama}` : v}>
            <span className="font-semibold text-[var(--color-blue)] font-mono-num">{v}</span>
            {proj?.nama && <span className="text-[11px] text-[var(--color-muted)] truncate max-w-[140px]">{proj.nama}</span>}
          </span>
        );
      },
    },
    {
      key: 'total', label: 'Total', width: '140px',
      render: (v) => <span className="font-mono-num">{formatRp(v)}</span>,
    },
    {
      key: 'sisa_piutang', label: 'Sisa Piutang', width: '140px',
      render: (v) => <span className="font-mono-num font-medium">{formatRp(v)}</span>,
    },
    {
      key: 'status', label: 'Status', width: '110px',
      render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[v] || STATUS_COLORS[TX.OUTSTANDING]}`}>{v || '-'}</span>,
    },
    {
      key: '_actions', label: '', width: '160px',
      render: (_, row) => (
        <div className="flex gap-1">
          <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
          <Button size="sm" variant="ghost" onClick={() => openInvoicePreview(row.kode)} title="Pratinjau / Cetak Faktur (A4)">🖨️ Cetak</Button>
          {row.status !== TX.VOID && (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => openVoidModal(row)}
              loading={voidLoading === row.kode}
              className="text-[var(--color-red)]"
              title={row.status === TX.OUTSTANDING ? 'Batalkan faktur ini' : 'Faktur memiliki pembayaran aktif. Klik untuk petunjuk pembatalan.'}
            >
              Void
            </Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Tagihan Penjualan (AR)</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Invoice pelanggan dan piutang usaha</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" onClick={load} loading={loading} title="Segarkan data faktur dari server">
            🔄 Segarkan
          </Button>
          <Button onClick={openCreate}>+ Tagihan Baru</Button>
        </div>
      </div>

      {/* KPI */}
      {aggregatedSummary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { label: 'Total Invoice', val: aggregatedSummary.total_invoice },
            { label: 'Sudah Dibayar', val: aggregatedSummary.total_paid },
            { label: 'Sisa Piutang', val: aggregatedSummary.sisa_piutang, highlight: true },
            { label: 'Jumlah Invoice', val: null, count: aggregatedSummary.jumlah_invoice },
          ].map((k) => (
            <Card key={k.label} padding="sm">
              <div className="text-xs text-[var(--color-muted)]">{k.label}</div>
              <div className={`font-mono-num font-bold text-lg mt-0.5 ${k.highlight ? 'text-[var(--color-blue)]' : ''}`}>
                {k.count != null ? k.count : formatRp(k.val)}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Card padding="sm">
        <div className="flex gap-3 mb-3 items-center">
          <select className={`${inputClass} max-w-[160px]`} value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
            <option value="">Semua Status</option>
            <option value={TX.OUTSTANDING}>Outstanding</option>
            <option value={TX.PARTIAL}>Partial</option>
            <option value={TX.LUNAS}>Lunas</option>
            <option value={TX.VOID}>Void</option>
          </select>
          <Button variant="secondary" size="sm" onClick={load}>Filter</Button>
          <div className="flex-1"></div>
          
          {/* Laporan Register Button Group */}
          <div className="flex gap-2 items-center bg-[var(--color-bg)] px-3 py-1.5 rounded-md border border-[var(--color-border)]">
            <span className="text-xs font-semibold text-[var(--color-muted)] whitespace-nowrap">Register Faktur:</span>
            <input type="date" className={`${inputClass} py-1 text-xs`} value={reportDateRange.start}
              onChange={e => setReportDateRange(p => ({ ...p, start: e.target.value }))} title="Mulai Tanggal" />
            <span className="text-xs text-[var(--color-muted)]">-</span>
            <input type="date" className={`${inputClass} py-1 text-xs`} value={reportDateRange.end}
              onChange={e => setReportDateRange(p => ({ ...p, end: e.target.value }))} title="Sampai Tanggal" />
            
            <Button size="sm" variant="secondary" className="whitespace-nowrap px-2"
              onClick={async () => {
                if (!reportDateRange.start || !reportDateRange.end) return toast('Pilih rentang tanggal untuk laporan register', 'error');
                try {
                  await downloadSalesRegisterPdf({
                    start_date: reportDateRange.start, end_date: reportDateRange.end,
                    status: filterStatus || ''
                  });
                } catch (e) { toast(e?.message || 'Gagal mengunduh register PDF', 'error'); }
              }}>📄 PDF</Button>
          </div>
        </div>
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada tagihan penjualan." />
      </Card>

      {/* Detail Modal */}
      <Modal isOpen={detailOpen} onClose={() => { setDetailOpen(false); setDetailData(null); }} title="Detail Tagihan Penjualan" size="lg"
        footer={detailData ? (
          <div className="flex w-full items-center justify-between gap-2">
            <div className="flex gap-2">
              <Button size="sm" onClick={() => openInvoicePreview(detailData.kode)} title="Preview Faktur & Cetak Resmi">
                🖨️ Preview Faktur &amp; Cetak Resmi (A4)
              </Button>
            </div>
            {detailData.status !== TX.VOID && (
              <Button
                variant="danger"
                size="sm"
                onClick={() => openVoidModal(detailData)}
                loading={voidLoading === detailData?.kode}
                title={detailData.status === TX.OUTSTANDING ? 'Batalkan faktur ini' : 'Faktur memiliki pembayaran aktif. Klik untuk petunjuk pembatalan.'}
              >
                Void
              </Button>
            )}
          </div>
        ) : null}
      >
        {detailLoading ? (
          <div className="text-center py-8 text-[var(--color-muted)]">Memuat…</div>
        ) : detailData ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div><span className="text-[var(--color-muted)]">Customer</span><div className="font-medium">{detailData.customer_nama || detailData.customer_kode}</div></div>
              <div><span className="text-[var(--color-muted)]">No Invoice</span><div className="font-mono-num font-medium">{detailData.kode}</div></div>
              <div><span className="text-[var(--color-muted)]">Tanggal</span><div>{formatDate(detailData.tanggal)}</div></div>
              <div><span className="text-[var(--color-muted)]">Jatuh Tempo</span><div>{formatDate(detailData.tanggal_jatuh)}</div></div>
              <div><span className="text-[var(--color-muted)]">Proyek / Cost Center</span>
                <div className="font-medium">
                  {detailData.cost_center ? (
                    (() => {
                      const proj = projects.find(p => p.kode === detailData.cost_center);
                      return proj ? `${proj.kode} - ${proj.nama}` : detailData.cost_center;
                    })()
                  ) : <span className="text-[var(--color-muted)]">-</span>}
                </div>
              </div>
              <div><span className="text-[var(--color-muted)]">Status</span>
                <div><span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[detailData.status] || ''}`}>{detailData.status}</span></div>
              </div>
              <div><span className="text-[var(--color-muted)]">Sisa Piutang</span><div className="font-mono-num font-bold text-[var(--color-blue)]">{formatRp(detailData.sisa_piutang)}</div></div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase">
                  <tr>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Deskripsi</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Qty</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Harga Sat.</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Diskon</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Subtotal Bersih</th>
                  </tr>
                </thead>
                <tbody>
                  {(detailData.lines || []).map((l, i) => {
                    const lineGross = Number(l.nominal || 0);
                    const lineDiskon = Number(l.nominal_diskon || 0);
                    const lineNet = lineGross - lineDiskon;
                    return (
                      <tr key={i} className="border-b border-[var(--color-border)]">
                        <td className="px-3 py-2">{l.keterangan || l.inv_item_kode || '-'}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{l.qty || '-'}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{l.qty ? formatRp(lineGross / l.qty) : '-'}</td>
                        <td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">
                          {lineDiskon > 0 ? `- ${formatRp(lineDiskon)}` : '-'}
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num font-medium">{formatRp(lineNet)}</td>
                      </tr>
                    );
                  })}
                </tbody>
                <tfoot className="font-semibold">
                  {Number(detailData.total_diskon || 0) > 0 && (
                    <>
                      <tr>
                        <td colSpan={4} className="px-3 py-1.5 text-right text-[var(--color-muted)] font-normal">Total Harga Kotor</td>
                        <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-muted)] font-normal">{formatRp(detailData.total_bruto)}</td>
                      </tr>
                      <tr>
                        <td colSpan={4} className="px-3 py-1.5 text-right text-[var(--color-red)] font-normal">Potongan Diskon</td>
                        <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-red)] font-normal">- {formatRp(detailData.total_diskon)}</td>
                      </tr>
                    </>
                  )}
                  <tr><td colSpan={4} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
                  {Number(detailData.ppn || 0) > 0 && (
                    <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-amber)]">+ PPN</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-amber)]">+{formatRp(detailData.ppn)}</td></tr>
                  )}
                  {Number(detailData.pb1 || 0) > 0 && (
                    <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-amber)]">+ PB1</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-amber)]">+{formatRp(detailData.pb1)}</td></tr>
                  )}
                  {Number(detailData.pph || 0) > 0 && (
                    <tr><td colSpan={4} className="px-3 py-2 text-right text-[var(--color-red)]">- Potongan PPh</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">-{formatRp(detailData.pph)}</td></tr>
                  )}
                  <tr><td colSpan={4} className="px-3 py-2 text-right">Total Tagihan</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
                </tfoot>
              </table>
            </div>
          </div>
        ) : null}
      </Modal>

      {/* Modal Pratinjau Faktur Penjualan Komersial (A4 Portrait WYSIWYG) */}
      <CommercialInvoicePreviewModal
        isOpen={invoicePreviewOpen}
        onClose={() => setInvoicePreviewOpen(false)}
        invoiceKode={selectedInvoiceKode}
      />


      {/* Create Modal */}
      <Modal 
        isOpen={createOpen} 
        onClose={() => setCreateOpen(false)} 
        title="Tagihan Penjualan Baru" 
        size="full" 
        fullHeight={true} 
        closeOnBackdrop={false}
        loading={saving}
        footer={
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 w-full">
            {/* Ringkasan Finansial */}
            <div className="flex flex-wrap items-center gap-3 sm:gap-4 bg-[var(--color-card)] px-4 py-2 rounded-xl border border-[var(--color-border)] shadow-sm">
              {totalDiskon > 0 ? (
                <>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Bruto:</span>
                    <span className="font-mono-num font-medium text-[var(--color-muted)] text-xs line-through">{formatRp(totalGross)}</span>
                  </div>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-red)]">Diskon:</span>
                    <span className="font-mono-num font-semibold text-[var(--color-red)] text-sm">-{formatRp(totalDiskon)}</span>
                  </div>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                </>
              ) : null}
              <div className="flex items-baseline gap-1.5">
                <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Subtotal (DPP):</span>
                <span className="font-mono-num font-semibold text-[var(--color-fg)] text-sm">{formatRp(subtotal)}</span>
              </div>
              {totalPpn > 0 && (
                <>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                      PPN:
                    </span>
                    <span className="font-mono-num font-semibold text-sm text-[var(--color-amber)]">
                      +{formatRp(totalPpn)}
                    </span>
                  </div>
                </>
              )}
              {totalPb1 > 0 && (
                <>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                      PB1:
                    </span>
                    <span className="font-mono-num font-semibold text-sm text-[var(--color-amber)]">
                      +{formatRp(totalPb1)}
                    </span>
                  </div>
                </>
              )}
              {totalPph > 0 && (
                <>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                      Potongan Klien:
                    </span>
                    <span className="font-mono-num font-semibold text-sm text-[var(--color-blue-dark)]">
                      -{formatRp(totalPph)}
                    </span>
                  </div>
                </>
              )}
              <span className="text-[var(--color-border)] opacity-60">|</span>
              <div className="flex items-baseline gap-1.5">
                <span className="text-[11px] uppercase tracking-wider font-bold text-[var(--color-text)]">Total Tagihan:</span>
                <span className="font-mono-num font-bold text-base md:text-lg text-[var(--color-green-dark)]">{formatRp(grandTotal)}</span>
              </div>
            </div>

            {/* Tombol Aksi */}
            <div className="flex items-center justify-end gap-3 shrink-0">
              <Button variant="secondary" onClick={() => setCreateOpen(false)} disabled={saving}>
                Batal
              </Button>
              <Button onClick={handleSave} loading={saving} disabled={saving || !form.customer_kode} className="px-5 font-semibold">
                Simpan & Posting
              </Button>
            </div>
          </div>
        }
      >
        <div className="flex flex-col flex-1 min-h-0 gap-3">
          {/* PANEL ATAS: INFORMASI DOKUMEN & PARAMETER FAKTUR (COLLAPSIBLE / RINGKAS) */}
          {!headerExpanded ? (
            /* STRIP HEADER TERSEMBUNYI (MODE FOKUS DETAIL ~36PX) */
            <div className="shrink-0 bg-[var(--color-bg)] px-3 py-2 rounded-xl border border-[var(--color-border)] shadow-xs flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="flex flex-wrap items-center gap-2 text-[var(--color-muted)] min-w-0 overflow-hidden">
                <span className="inline-flex items-center gap-1.5 font-semibold text-[var(--color-text)] shrink-0">
                  <span className="w-2 h-2 rounded-full bg-[var(--color-primary)]"></span>
                  {form.customer_kode ? `Pelanggan: ${form.customer_kode}` : 'Pelanggan: [Belum dipilih]'}
                </span>
                <span>•</span>
                <span className="shrink-0">Tgl: <strong className="text-[var(--color-text)] font-mono-num">{form.tanggal || '-'}</strong></span>
                <span>•</span>
                <span className="shrink-0">No: <strong className="text-[var(--color-text)]">{form.no_invoice || '[Auto]'}</strong></span>
                {form.cost_center && (
                  <>
                    <span>•</span>
                    <span className="shrink-0">Proyek: <strong className="text-[var(--color-text)]">{form.cost_center}</strong></span>
                  </>
                )}
                {totalPpn > 0 && (
                  <>
                    <span>•</span>
                    <span className="shrink-0 text-amber-600 font-semibold font-mono-num">PPN: +{formatRp(totalPpn)}</span>
                  </>
                )}
                {totalPph > 0 && (
                  <>
                    <span>•</span>
                    <span className="shrink-0 text-blue-600 font-semibold font-mono-num">Potongan: -{formatRp(totalPph)}</span>
                  </>
                )}
                {invEnabled && form.location_kode && (
                  <>
                    <span>•</span>
                    <span className="shrink-0">Gudang: <strong className="text-[var(--color-text)]">{form.location_kode}</strong></span>
                  </>
                )}
                {form.keterangan && (
                  <>
                    <span>•</span>
                    <span className="truncate max-w-[200px]" title={form.keterangan}>Ket: {form.keterangan}</span>
                  </>
                )}
              </div>
              <button
                type="button"
                onClick={() => setHeaderExpanded(true)}
                className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-semibold rounded-md bg-[var(--color-card)] border border-[var(--color-border)] hover:bg-[var(--color-bg-hover)] text-[var(--color-blue)] hover:text-[var(--color-blue-dark)] transition-colors shrink-0 shadow-xs"
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
                <span>Tampilkan Header</span>
              </button>
            </div>
          ) : (
            /* FORM HEADER LENGKAP TAPI RINGKAS 2-BARIS */
            <div className="shrink-0 bg-[var(--color-bg)] p-3 rounded-xl border border-[var(--color-border)] shadow-xs space-y-2">
              <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-1.5">
                <div className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-[var(--color-primary)]"></span>
                  <h4 className="text-xs uppercase tracking-wider font-bold text-[var(--color-text)]">
                    Informasi Header Dokumen
                  </h4>
                  <span className="text-[10px] text-[var(--color-muted)] hidden sm:inline">• Diisi 1x di awal</span>
                </div>
                <button
                  type="button"
                  onClick={() => setHeaderExpanded(false)}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-md bg-[var(--color-card)] border border-[var(--color-border)] hover:bg-[var(--color-bg-hover)] text-[var(--color-text)] transition-colors"
                  title="Sembunyikan panel header agar layar fokus pada rincian item transaksi"
                >
                  <svg className="w-3.5 h-3.5 text-[var(--color-muted)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                  </svg>
                  <span>Sembunyikan Header (Mode Fokus Detail)</span>
                </button>
              </div>

              {/* Grid 12 Kolom Padat & Ergonomis */}
              <div className="grid grid-cols-12 gap-2.5 text-xs">
                {/* Baris 1: Relasi Bisnis & Akuntansi */}
                <div className="col-span-12 sm:col-span-6 lg:col-span-5">
                  <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                    Pelanggan (Customer) <span className="text-[var(--color-red)]">*</span>
                  </label>
                  <AsyncSearchableSelect
                    value={form.customer_kode}
                    fetchOptions={async (query) => {
                      const data = await getCustomers(query ? { q: query, limit: 50 } : { limit: 50 });
                      const all = Array.isArray(data) ? data : (data.data || []);
                      return all.map(c => ({ value: c.kode, label: `${c.kode} - ${c.nama}` }));
                    }}
                    onChange={handleCustomerChange}
                    placeholder="-- Ketik Cari Customer --"
                  />
                </div>

                <div className="col-span-12 sm:col-span-6 lg:col-span-4">
                  <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                    Proyek / Cost Center
                  </label>
                  <SearchableSelect
                    value={form.cost_center}
                    options={projectOptions}
                    onChange={(val) => setForm((p) => ({ ...p, cost_center: val }))}
                    placeholder="-- Pilih Proyek (Opsional) --"
                    clearable={true}
                  />
                </div>

                {invEnabled && (
                  <div className="col-span-12 sm:col-span-6 lg:col-span-3">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      Gudang Pengeluaran
                    </label>
                    <select 
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.location_kode} 
                      onChange={(e) => setForm((p) => ({ ...p, location_kode: e.target.value }))}
                    >
                      <option value="">-- Pilih Gudang (opsional) --</option>
                      {locations.map((loc) => (
                        <option key={loc.kode} value={loc.kode}>{loc.kode} - {loc.nama}</option>
                      ))}
                    </select>
                  </div>
                )}

                {/* Baris 2: Administrasi, Tanggal, Termin, Catatan & Kurs */}
                <div className="col-span-6 sm:col-span-4 lg:col-span-2">
                  <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                    No. Faktur
                  </label>
                  <input 
                    type="text" 
                    className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                    value={form.no_invoice} 
                    placeholder="[Otomatis]"
                    onChange={(e) => setForm((p) => ({ ...p, no_invoice: e.target.value }))} 
                  />
                </div>

                <div className="col-span-6 sm:col-span-4 lg:col-span-2">
                  <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                    Tanggal Faktur <span className="text-[var(--color-red)]">*</span>
                  </label>
                  <input 
                    type="date" 
                    className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                    value={form.tanggal} 
                    onChange={(e) => setForm((p) => ({ ...p, tanggal: e.target.value }))} 
                  />
                </div>

                <div className="col-span-6 sm:col-span-4 lg:col-span-2">
                  <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                    Jatuh Tempo
                  </label>
                  <input 
                    type="date" 
                    className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                    value={form.jatuh_tempo} 
                    onChange={(e) => setForm((p) => ({ ...p, jatuh_tempo: e.target.value }))} 
                  />
                </div>

                <div className="col-span-12 sm:col-span-8 lg:col-span-6">
                  <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                    Keterangan Tagihan
                  </label>
                  <input 
                    type="text" 
                    className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                    value={form.keterangan} 
                    placeholder="Catatan / nomor PO pelanggan..."
                    onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} 
                  />
                </div>

                <div className="col-span-6 sm:col-span-4 lg:col-span-2">
                  <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                    Kurs
                  </label>
                  <input 
                    type="text" 
                    className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs text-right font-mono-num focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                    value={form.kurs || '1.00'} 
                    onChange={(e) => setForm((p) => ({ ...p, kurs: e.target.value }))} 
                    placeholder="1.00" 
                  />
                </div>
              </div>
            </div>
          )}

          {/* PANEL BAWAH: RINCIAN BARIS ITEM & JASA (PRIORITAS PENUH / MAKSIMAL TINGGI) */}
          <div className="flex flex-col flex-1 min-h-0 bg-[var(--color-bg)] rounded-xl border border-[var(--color-border)] p-3 shadow-sm">
            <div className="flex items-center justify-between mb-2 shrink-0">
              <div className="flex items-center gap-2">
                <h4 className="text-xs uppercase tracking-wider font-bold text-[var(--color-text)]">
                  Rincian Barang & Jasa
                </h4>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-[var(--color-card)] border border-[var(--color-border)] font-mono-num font-semibold text-[var(--color-muted)]">
                  {form.lines.length} Baris
                </span>
                {headerExpanded && form.customer_kode && (
                  <button
                    type="button"
                    onClick={() => setHeaderExpanded(false)}
                    className="text-[11px] text-[var(--color-blue)] hover:underline ml-2 hidden sm:inline font-medium"
                  >
                    Mode Layar Penuh Tabel
                  </button>
                )}
              </div>
              <div className="flex items-center gap-3">
                <span className="hidden md:inline text-xs text-[var(--color-muted)]">
                  Tip: Tekan <kbd className="px-1.5 py-0.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded text-[10px] font-mono font-medium">Tab</kbd> di baris terakhir untuk tambah baris baru
                </span>
                <Button size="sm" variant="secondary" onClick={addLine} disabled={!form.customer_kode}>
                  + Tambah Baris
                </Button>
              </div>
            </div>

            {/* Warning Callout NPWP jika PPN aktif tapi pelanggan tidak ber-NPWP */}
            {totalPpn > 0 && isCustomerWithoutNpwp && (
              <div className="mb-2 px-3 py-2 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/40 rounded-lg text-xs text-amber-800 dark:text-amber-300 flex items-center gap-2">
                <span>⚠️</span>
                <span>Pelanggan '{selectedCustomerData?.nama || form.customer_kode}' belum memiliki NPWP/NIK terdaftar di master data. PPN Keluaran akan dicatat tanpa identitas pajak rekanan.</span>
              </div>
            )}
            {isPkp && !isPkpDateValid && (
              <div className="mb-2 px-3 py-2 bg-blue-50 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800/40 rounded-lg text-xs text-blue-800 dark:text-blue-300 flex items-center gap-2">
                <span>ℹ️</span>
                <span>Perusahaan terdaftar PKP efektif per {settings.pkp_effective_date}. Tanggal faktur ({form.tanggal}) mendahului tanggal pengukuhan sehingga tarif PPN dinonaktifkan otomatis.</span>
              </div>
            )}

            {!form.customer_kode ? (
              <div className="flex-1 min-h-[220px] flex flex-col items-center justify-center p-8 text-center bg-[var(--color-card)] rounded-lg border border-dashed border-[var(--color-border)]">
                <div className="w-12 h-12 rounded-full bg-[var(--color-amber-light)] text-[var(--color-amber)] flex items-center justify-center text-xl mb-3 shadow-sm">
                  🔒
                </div>
                <h4 className="text-sm font-bold text-[var(--color-text)] mb-1">
                  Pilih Pelanggan (Customer) Terlebih Dahulu
                </h4>
                <p className="text-xs text-[var(--color-muted)] max-w-md leading-relaxed">
                  Rincian barang, jasa, dan penagihan proyek terkunci hingga data Pelanggan ditentukan pada formulir header di atas.
                </p>
              </div>
            ) : (
              <div className="flex-1 min-h-0 overflow-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] custom-scrollbar">
              <table className="w-full text-sm border-collapse">
                <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)] shadow-sm">
                  <tr>
                    <th className="px-3 py-2.5 text-left" style={{ minWidth: 200, width: '20%' }}>Barang / Jasa</th>
                    <th className="px-3 py-2.5 text-left" style={{ minWidth: 180, width: '18%' }}>Akun Pendapatan (COA)</th>
                    <th className="px-3 py-2.5 text-left" style={{ minWidth: 140 }}>Deskripsi / Uraian</th>
                    <th className="px-2 py-2.5 text-right" style={{ width: 70, minWidth: 65 }}>Qty</th>
                    <th className="px-2 py-2.5 text-right" style={{ width: 110, minWidth: 100 }}>Harga Satuan</th>
                    <th className="px-2 py-2.5 text-right" style={{ width: 110, minWidth: 100 }}>Diskon</th>
                    <th className="px-2 py-2.5 text-left" style={{ width: 150, minWidth: 135 }}>Pajak</th>
                    <th className="px-3 py-2.5 text-right" style={{ width: 125, minWidth: 110 }}>Subtotal Net</th>
                    <th style={{ width: 44 }} className="px-2 py-2.5 text-center"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {form.lines.map((line, idx) => {
                    const gross = parseFloat(line.jumlah || 0) * parseFloat(line.harga_satuan || 0);
                    const netLine = Math.max(0, gross - parseFloat(line.nominal_diskon || 0));

                    return (
                      <tr key={idx} className="group hover:bg-[var(--color-bg-hover)] transition-colors">
                        <td className="px-3 py-2 align-top">
                          <AsyncSearchableSelect 
                            value={line.inv_item_kode || ''} 
                            fetchOptions={async (query) => {
                              const data = await getInventoryItems();
                              const all = Array.isArray(data) ? data : (data.data || []);
                              const lowerQ = query.toLowerCase();
                              return all
                                .filter(it => invEnabled || String(it.jenis || '').toUpperCase() === 'JASA')
                                .filter(it => it.nama.toLowerCase().includes(lowerQ) || it.kode.toLowerCase().includes(lowerQ))
                                .map(it => ({
                                  value: it.kode,
                                  label: `${it.kode} - ${it.nama} ${it.jenis === 'JASA' ? '🏷️ [JASA]' : ''}`
                                }));
                            }}
                            onChange={(val) => {
                              getInventoryItems().then(data => {
                                const all = Array.isArray(data) ? data : (data.data || []);
                                const it = all.find(i => i.kode === val);
                                setForm((prev) => ({
                                  ...prev,
                                  lines: prev.lines.map((l, i) => {
                                    if (i !== idx) return l;
                                    const isJasa = it?.jenis === 'JASA';
                                    const qty = (isJasa && (!l.jumlah || l.jumlah === '' || l.jumlah === '0')) ? '1' : l.jumlah;
                                    const price = it ? (it.harga_jual || it.harga_beli_wa || '') : l.harga_satuan;
                                    const gross = parseFloat(qty || 0) * parseFloat(price || 0);
                                    // let nomDisc = 0; // KODE LAMA ARSIP (no-useless-assignment)
                                    const nomDisc = l.diskon_tipe === 'persen'
                                      ? Math.round(gross * (parseFloat(l.diskon_nilai || 0) / 100))
                                      : Math.min(gross, parseFloat(l.diskon_nilai || 0));
                                    return {
                                      ...l,
                                      inv_item_kode: val,
                                      item_jenis: it ? (it.jenis || '') : '',
                                      deskripsi: it ? it.nama : l.deskripsi,
                                      harga_satuan: price,
                                      jumlah: qty,
                                      nominal_diskon: nomDisc,
                                    };
                                  }),
                                }));
                              });
                            }}
                            placeholder="-- Pilih Item / Jasa --"
                          />
                        </td>
                        <td className="px-3 py-2 align-top">
                          {line.inv_item_kode ? (
                            <div className="flex items-center gap-1.5 px-3 py-2 rounded-md bg-[var(--color-bg)] border border-[var(--color-border)] text-xs text-[var(--color-muted)]">
                              <svg className="w-3.5 h-3.5 text-[var(--color-blue)] shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                              </svg>
                              <span className="truncate">Otomatis dari kategori</span>
                            </div>
                          ) : (
                            <CoaSelect value={line.coa_kode} filterType="REVENUE" onChange={(v) => setLine(idx, 'coa_kode', v)} />
                          )}
                        </td>
                        <td className="px-3 py-2 align-top">
                          <input 
                            type="text" 
                            className={`${inputClass} text-[13px] border-transparent group-hover:border-[var(--color-border)] transition-colors`} 
                            value={line.deskripsi} 
                            placeholder="Deskripsi..."
                            onChange={(e) => setLine(idx, 'deskripsi', e.target.value)} 
                          />
                        </td>
                        <td className="px-2 py-2 align-top">
                          <CurrencyInput  
                            min="0" 
                            step="any" 
                            className={`${inputClass} text-[13px] text-right font-mono-num border-transparent group-hover:border-[var(--color-border)] transition-colors`}
                            value={line.jumlah} 
                            placeholder="1" 
                            onChange={(e) => setLine(idx, 'jumlah', e.target.value)} 
                          />
                        </td>
                        <td className="px-2 py-2 align-top">
                          <CurrencyInput  
                            min="0" 
                            step="any" 
                            className={`${inputClass} text-[13px] text-right font-mono-num border-transparent group-hover:border-[var(--color-border)] transition-colors`}
                            value={line.harga_satuan} 
                            placeholder="0" 
                            onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)} 
                          />
                        </td>
                        <td className="px-2 py-2 align-top">
                          <div className="flex items-center rounded-md border border-[var(--color-border)] bg-[var(--color-bg)] focus-within:ring-1 focus-within:ring-[var(--color-blue-light)]">
                            <input 
                              type="number" 
                              min="0" 
                              max={line.diskon_tipe === 'persen' ? 100 : undefined}
                              step="any" 
                              className="w-full px-2 py-1.5 text-[13px] text-right font-mono-num bg-transparent border-none focus:outline-none" 
                              value={line.diskon_nilai || ''} 
                              placeholder="0"
                              onChange={(e) => {
                                const val = e.target.value;
                                const curGross = parseFloat(line.jumlah || 0) * parseFloat(line.harga_satuan || 0);
                                let nomDisc = 0;
                                if (line.diskon_tipe === 'persen') {
                                  nomDisc = Math.round(curGross * (parseFloat(val || 0) / 100));
                                } else {
                                  nomDisc = Math.min(curGross, parseFloat(val || 0));
                                }
                                setForm((prev) => ({
                                  ...prev,
                                  lines: prev.lines.map((l, i) => i === idx ? { ...l, diskon_nilai: val, nominal_diskon: nomDisc } : l)
                                }));
                              }}
                              onKeyDown={(e) => {
                                if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
                                  e.preventDefault();
                                  addLine();
                                }
                              }}
                            />
                            <button
                              type="button"
                              title={`Mode Diskon: ${line.diskon_tipe === 'persen' ? 'Persen (%)' : 'Rupiah (Rp)'}. Klik untuk beralih.`}
                              className="px-2 py-1.5 text-xs font-bold text-[var(--color-muted)] hover:text-[var(--color-text)] border-l border-[var(--color-border)] bg-[var(--color-card)] hover:bg-[var(--color-bg-hover)] transition-colors shrink-0 rounded-r-md"
                              onClick={() => {
                                const newType = line.diskon_tipe === 'persen' ? 'rp' : 'persen';
                                const curGross = parseFloat(line.jumlah || 0) * parseFloat(line.harga_satuan || 0);
                                let newNomDisc = 0;
                                let newDisplayVal = line.diskon_nilai;
                                if (newType === 'persen') {
                                  newDisplayVal = curGross > 0 ? ((parseFloat(line.nominal_diskon || 0) / curGross) * 100).toFixed(1).replace(/\.0$/, '') : '';
                                  newNomDisc = Math.round(curGross * (parseFloat(newDisplayVal || 0) / 100));
                                } else {
                                  newDisplayVal = line.nominal_diskon > 0 ? String(line.nominal_diskon) : '';
                                  newNomDisc = parseFloat(newDisplayVal || 0);
                                }
                                setForm((prev) => ({
                                  ...prev,
                                  lines: prev.lines.map((l, i) => i === idx ? { ...l, diskon_tipe: newType, diskon_nilai: newDisplayVal, nominal_diskon: newNomDisc } : l)
                                }));
                              }}
                            >
                              {line.diskon_tipe === 'persen' ? '%' : 'Rp'}
                            </button>
                          </div>
                          {line.nominal_diskon > 0 && line.diskon_tipe === 'persen' && (
                            <div className="text-[10px] text-right font-mono-num text-[var(--color-muted)] mt-0.5">
                              -{formatRp(line.nominal_diskon)}
                            </div>
                          )}
                        </td>
                        <td className="px-2 py-2 align-top">
                          <select 
                            className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                            value={line.tax_rate_kode || ''} 
                            onChange={(e) => setLine(idx, 'tax_rate_kode', e.target.value)}
                            disabled={availableTaxRates.length === 0}
                          >
                            <option value="">-- Bebas Pajak --</option>
                            {availableTaxRates.map((t) => (
                              <option key={t.kode} value={t.kode}>{t.nama} ({t.tarif_bp / 100}%)</option>
                            ))}
                          </select>
                          {line.tax_rate_kode && (
                            <div className="text-[10px] text-right font-mono-num text-[var(--color-muted)] mt-0.5">
                              {(() => {
                                const t = (taxRates || []).find((tr) => tr.kode === line.tax_rate_kode);
                                if (!t) return null;
                                const jenis = String(t.jenis || '').toUpperCase();
                                const isAdditive = jenis === 'PPN' || jenis === 'PB1';
                                const taxSen = calcTaxBpSen(netLine, Number(t.tarif_bp || 0));
                                const amt = taxSen / 100;
                                return (
                                  <span className={isAdditive ? 'text-[var(--color-amber)] font-medium' : 'text-[var(--color-blue-dark)] font-medium'}>
                                    {isAdditive ? '+' : '-'}{formatRp(amt)}
                                  </span>
                                );
                              })()}
                            </div>
                          )}
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num font-semibold text-sm text-[var(--color-fg)] align-middle">
                          {formatRp(netLine)}
                        </td>
                        <td className="px-2 py-2 text-center align-middle">
                          {form.lines.length > 1 && (
                            <button 
                              type="button"
                              title="Hapus baris"
                              className="p-1 rounded text-[var(--color-muted)] hover:text-[var(--color-red)] hover:bg-[var(--color-red-light)] transition-colors" 
                              onClick={() => removeLine(idx)}
                            >
                              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                              </svg>
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            )}
          </div>
        </div>
      </Modal>

      <VoidReasonModal
        isOpen={Boolean(voidModalTarget)}
        onClose={closeVoidModal}
        onConfirm={handleConfirmVoid}
        title={`Batalkan Faktur Penjualan (VOID): ${voidModalTarget?.kode || ''}`}
        consequences={[
          'Sistem akan membukukan Jurnal Pembalik (Reversal Entry) untuk menganulir piutang usaha, pendapatan, dan pajak faktur ini.',
          'Mutasi persediaan keluar terkait faktur (bila ada) akan dibatalkan otomatis.',
          'Status faktur akan terkunci permanen sebagai VOID.',
        ]}
        requireReason={true}
        reason={voidReason}
        onReasonChange={setVoidReason}
        placeholder="Contoh: Salah input item/pelanggan atau pesanan dibatalkan..."
        confirmLabel="Konfirmasi VOID Faktur"
        loading={Boolean(voidLoading)}
      />
    </div>
  );
}
