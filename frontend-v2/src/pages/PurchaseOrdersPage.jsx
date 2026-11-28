import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import {
  Card,
  CurrencyInput,
  DataTable,
  Button,
  Modal,
  KpiCard,
  SearchableSelect,
  AsyncSearchableSelect
} from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useDraft } from '../hooks/useDraft';
import {
  getPurchaseOrders,
  getPurchaseOrder,
  createPurchaseOrder,
  updatePurchaseOrder,
  deletePurchaseOrder,
  postPurchaseOrder,
  voidPurchaseOrder,
  previewPurchaseOrderVoucher,
  printPurchaseOrderVoucher
} from '../api/purchase_order';
import { getVendors, getPaymentTerms } from '../api/partner';
import { getProjects } from '../api/project';
import { getInventoryItems } from '../api/inventory';
import { getRabProjects, getApprovedRabComponentsByCostCenter } from '../api/rab';
import CoaSelect from '../components/CoaSelect';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', {
 *     style: 'currency',
 *     currency: 'IDR',
 *     minimumFractionDigits: 0,
 *     maximumFractionDigits: 0
 *   }).format(parseFloat(val ?? 0));
 * ============================================================================== */

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (d) => {
 *   if (!d) return '-';
 *   const dt = new Date(d);
 *   if (isNaN(dt.getTime())) return d;
 *   return dt.toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
 * };
 * ============================================================================== */

const formatDraftTime = (ts) => {
  if (!ts) return '';
  const dt = new Date(ts);
  if (isNaN(dt.getTime())) return '';
  return dt.toLocaleString('id-ID', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  });
};

const today = () => getLocalDateStr();
const monthStart = () => `${today().slice(0, 7)}-01`;
const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)] text-[var(--color-text)] transition-colors';

const STATUS_BADGES = {
  DRAFT:       { label: 'DRAFT', bg: 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700' },
  OUTSTANDING: { label: 'OUTSTANDING', bg: 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border-amber-300 dark:border-amber-800' },
  PARTIAL:     { label: 'PARTIAL', bg: 'bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border-blue-300 dark:border-blue-800' },
  CLOSED:      { label: 'CLOSED', bg: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800' },
  // VOID:        'bg-[var(--color-red-light)] text-[var(--color-error)]'
  VOID:        { label: 'VOID', bg: 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border-rose-300 dark:border-rose-800' },
};

const QUICK_UNITS = ['ls', 'unit', 'titik', 'm2', 'm3', 'kg', 'btg', 'zak', 'hari', 'bln'];

const calculateDueDate = (startDateStr, days) => {
  if (!startDateStr) return '';
  const dt = new Date(startDateStr);
  if (isNaN(dt.getTime())) return '';
  dt.setDate(dt.getDate() + (parseInt(days, 10) || 0));
  return dt.toISOString().slice(0, 10);
};

const emptyLine = () => ({
  keterangan: '',
  qty: '1',
  satuan: '',
  harga: '',
  inv_item_kode: '',
  coa_kode: '',
  rab_komponen_kode: '',
  rab_ref_meta: '',
});

export default function PurchaseOrdersPage() {
  const { toast } = useToast();
  const [projects, setProjects]         = useState([]);
  const [rabProjects, setRabProjects]   = useState([]);
  const [rabComponentsByCc, setRabComponentsByCc] = useState({});
  const rabFetchInFlightRef             = useRef(new Set());
  const [vendors, setVendors]           = useState([]);
  const [items, setItems]               = useState([]);
  const [paymentTerms, setPaymentTerms] = useState([]);
  const [loading, setLoading]           = useState(true);
  const [rows, setRows]                 = useState([]);

  // In-memory zero-render caches for instant auto-fill without state triggers
  const vendorMapRef = useRef(new Map());
  const itemMapRef   = useRef(new Map());

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [startDate, setStartDate] = useState(monthStart);
  const [endDate, setEndDate] = useState(today);

  // Detail Modal state
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailData, setDetailData] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [documentAction, setDocumentAction] = useState('');
  const [actionLoading, setActionLoading] = useState(false);

  // Form (Create/Edit) Modal state
  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving]         = useState(false);
  const [errors, setErrors]         = useState([]);
  const [form, setForm] = useState({
    kode: '',
    vendor_kode: '',
    vendor_label: '',
    payment_term_kode: '',
    tanggal: today(),
    tanggal_jatuh: '',
    tanggal_target_kirim: '',
    keterangan: '',
    alamat_pengiriman: '',
    cost_center: '',
    lines: [emptyLine()]
  });

  // Draft Autosave Hook
  const {
    data: draftData,
    needsRestore,
    lastSavedAt,
    saveDraft,
    clearDraft,
    dismissRestore,
  } = useDraft('purchase_order', form.kode ? `edit_${form.kode}` : 'create');

  useEffect(() => {
    if (!createOpen) return;
    const hasContent = form.vendor_kode || form.cost_center || form.keterangan || form.lines.some(l => l.keterangan || l.harga || l.inv_item_kode);
    if (hasContent) {
      saveDraft(form);
    }
  }, [form, createOpen, saveDraft]);

  // Stable default options loaded on initial mount (never mutate during search to avoid re-render loops)
  const vendorOptions = useMemo(() => {
    return vendors.map(v => ({ value: v.kode, label: `${v.kode} - ${v.nama}` }));
  }, [vendors]);

  const itemOptions = useMemo(() => {
    return items.map(it => ({ value: it.kode, label: `${it.kode} - ${it.nama}` }));
  }, [items]);

  // Async search handlers: cache records in ref without causing parent re-renders
  const fetchVendorOptions = useCallback(async (query) => {
    try {
      const data = await getVendors(query ? { q: query, limit: 50 } : { limit: 100 });
      const all = Array.isArray(data) ? data : (data.data || []);
      all.forEach(v => vendorMapRef.current.set(v.kode, v));
      return all.map(v => ({ value: v.kode, label: `${v.kode} - ${v.nama}` }));
    } catch (e) {
      console.error('Gagal memuat vendor:', e);
      return [];
    }
  }, []);

  const fetchItemOptions = useCallback(async (query) => {
    try {
      const data = await getInventoryItems(query ? { q: query, limit: 50 } : { limit: 100 });
      const all = Array.isArray(data) ? data : (data.data || []);
      all.forEach(it => itemMapRef.current.set(it.kode, it));
      return all.map(it => ({ value: it.kode, label: `${it.kode} - ${it.nama}` }));
    } catch (e) {
      console.error('Gagal memuat item inventori:', e);
      return [];
    }
  }, []);

  const load = useCallback(() => {
    setLoading(true);
    const params = { start_date: startDate, end_date: endDate };
    if (filterStatus) params.status = filterStatus;
    getPurchaseOrders(params)
      .then((data) => {
        setRows(Array.isArray(data) ? data : (data.data || []));
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data Purchase Order', 'error'))
      .finally(() => setLoading(false));
  }, [endDate, filterStatus, startDate, toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  // Load project, vendor, payment terms, and inventory item references once on mount
  useEffect(() => {
    getProjects()
      .then(res => setProjects(Array.isArray(res) ? res : (res.data || [])))
      .catch(console.error);
    getRabProjects()
      .then(res => setRabProjects(Array.isArray(res) ? res : (res?.data || [])))
      .catch(() => {});
    getVendors({ limit: 100 })
      .then(res => {
        const all = Array.isArray(res) ? res : (res.data || []);
        setVendors(all);
        all.forEach(v => vendorMapRef.current.set(v.kode, v));
      })
      .catch(console.error);
    getPaymentTerms()
      .then(res => setPaymentTerms(Array.isArray(res) ? res : (res.data || [])))
      .catch(console.error);
    getInventoryItems({ limit: 100 })
      .then(res => {
        const all = Array.isArray(res) ? res : (res.data || []);
        setItems(all);
        all.forEach(it => itemMapRef.current.set(it.kode, it));
      })
      .catch(console.error);
  }, []);

  const ensureRabComponentsForCc = useCallback(async (ccKode) => {
    if (!ccKode || rabProjects.length === 0) return;
    if (rabComponentsByCc[ccKode] !== undefined || rabFetchInFlightRef.current.has(ccKode)) return;
    rabFetchInFlightRef.current.add(ccKode);
    try {
      const comps = await getApprovedRabComponentsByCostCenter(ccKode, rabProjects);
      setRabComponentsByCc(prev => ({ ...prev, [ccKode]: comps }));
    } finally {
      rabFetchInFlightRef.current.delete(ccKode);
    }
  }, [rabProjects, rabComponentsByCc]);

  useEffect(() => {
    if (createOpen && form.cost_center && rabProjects.length > 0 && rabComponentsByCc[form.cost_center] === undefined) {
      ensureRabComponentsForCc(form.cost_center);
    }
  }, [createOpen, form.cost_center, rabProjects, rabComponentsByCc, ensureRabComponentsForCc]);

  // Summary Metrics (KpiCard)
  const summaryKpi = useMemo(() => {
    let totalPoSen = 0;
    let outstandingPoSen = 0;
    let closedPoSen = 0;
    let draftCount = 0;
    let outstandingCount = 0;
    let closedCount = 0;

    for (const r of rows) {
      const tot = Number(r.total || 0);
      if (r.status !== 'VOID') {
        totalPoSen += tot;
      }
      if (r.status === 'OUTSTANDING' || r.status === 'OPEN') {
        outstandingPoSen += tot;
        outstandingCount++;
      } else if (r.status === 'CLOSED' || r.status === 'PARTIAL') {
        closedPoSen += tot;
        closedCount++;
      } else if (r.status === 'DRAFT') {
        draftCount++;
      }
    }

    return {
      totalPoRp: totalPoSen / 100,
      outstandingRp: outstandingPoSen / 100,
      outstandingCount,
      closedRp: closedPoSen / 100,
      closedCount,
      draftCount,
      totalCount: rows.length,
    };
  }, [rows]);

  // Filtered rows by search query
  const filteredRows = useMemo(() => {
    if (!searchQuery.trim()) return rows;
    const q = searchQuery.toLowerCase().trim();
    return rows.filter(r =>
      (r.kode || '').toLowerCase().includes(q) ||
      (r.vendor_nama || '').toLowerCase().includes(q) ||
      (r.vendor_kode || '').toLowerCase().includes(q) ||
      (r.keterangan || '').toLowerCase().includes(q)
    );
  }, [rows, searchQuery]);

  const openDetail = (kode) => {
    setDetailOpen(true);
    setDetailLoading(true);
    getPurchaseOrder(kode)
      .then(setDetailData)
      .catch((e) => {
        toast(e?.message || 'Gagal memuat detail Purchase Order', 'error');
        setDetailOpen(false);
      })
      .finally(() => setDetailLoading(false));
  };

  const handleVoucher = async (kind) => {
    if (!detailData) return;
    setDocumentAction(kind);
    try {
      if (kind === 'preview') await previewPurchaseOrderVoucher(detailData.kode);
      else await printPurchaseOrderVoucher(detailData.kode);
    } catch (error) {
      toast(error?.message || 'Gagal menghasilkan PO Voucher', 'error');
    } finally {
      setDocumentAction('');
    }
  };

  const handleVendorChange = (vendorKode) => {
    const selectedVendor = vendorMapRef.current.get(vendorKode) || vendors.find(v => v.kode === vendorKode);
    let termKode = form.payment_term_kode;
    let dueDate = form.tanggal_jatuh;

    if (selectedVendor?.payment_term_kode) {
      termKode = selectedVendor.payment_term_kode;
      const termObj = paymentTerms.find(t => t.kode === termKode);
      if (termObj && form.tanggal) {
        dueDate = calculateDueDate(form.tanggal, termObj.hari_jatuh_tempo);
      }
    }

    setForm(prev => ({
      ...prev,
      vendor_kode: vendorKode || '',
      vendor_label: selectedVendor ? `${selectedVendor.kode} - ${selectedVendor.nama}` : vendorKode || '',
      payment_term_kode: termKode,
      tanggal_jatuh: dueDate
    }));
  };

  const handlePaymentTermChange = (termKode) => {
    let dueDate = form.tanggal_jatuh;
    if (termKode && form.tanggal) {
      const termObj = paymentTerms.find(t => t.kode === termKode);
      if (termObj) {
        dueDate = calculateDueDate(form.tanggal, termObj.hari_jatuh_tempo);
      }
    }
    setForm(prev => ({
      ...prev,
      payment_term_kode: termKode,
      tanggal_jatuh: dueDate
    }));
  };

  const handleTanggalPoChange = (tgl) => {
    let dueDate = form.tanggal_jatuh;
    if (form.payment_term_kode) {
      const termObj = paymentTerms.find(t => t.kode === form.payment_term_kode);
      if (termObj) {
        dueDate = calculateDueDate(tgl, termObj.hari_jatuh_tempo);
      }
    }
    setForm(prev => ({
      ...prev,
      tanggal: tgl,
      tanggal_jatuh: dueDate
    }));
  };

  const handleItemSelect = (idx, itemKode) => {
    if (!itemKode) {
      setLine(idx, 'inv_item_kode', '');
      return;
    }
    const item = itemMapRef.current.get(itemKode) || items.find(it => it.kode === itemKode);
    setForm(prev => ({
      ...prev,
      lines: prev.lines.map((l, i) => {
        if (i !== idx) return l;
        const newHarga = (!l.harga || parseFloat(l.harga) === 0) && item?.harga_beli_wa > 0
          ? String(item.harga_beli_wa / 100)
          : (item?.harga_beli > 0 && (!l.harga || parseFloat(l.harga) === 0) ? String(item.harga_beli / 100) : l.harga);
        return {
          ...l,
          inv_item_kode: itemKode,
          keterangan: l.keterangan ? l.keterangan : (item?.nama || ''),
          satuan: item?.satuan ? item.satuan : l.satuan,
          harga: newHarga
        };
      })
    }));
  };

  const openCreate = (existing = null) => {
    if (existing) {
      setForm({
        kode: existing.kode,
        vendor_kode: existing.vendor_kode,
        vendor_label: existing.vendor?.nama ? `${existing.vendor_kode} - ${existing.vendor.nama}` : existing.vendor_kode,
        payment_term_kode: existing.payment_term_kode || '',
        tanggal: existing.tanggal,
        tanggal_jatuh: existing.tanggal_jatuh || '',
        tanggal_target_kirim: existing.tanggal_target_kirim || '',
        keterangan: existing.keterangan || '',
        alamat_pengiriman: existing.alamat_pengiriman || '',
        cost_center: existing.cost_center || '',
        lines: (existing.lines || []).map(l => ({
          keterangan: l.keterangan || '',
          qty: l.qty != null ? String(l.qty) : '1',
          satuan: l.satuan || '',
          // [SEN-EDIT-FIX] konversi sen->rupiah saat edit form PO
          harga: l.harga != null ? String(l.harga / 100) : '',
          inv_item_kode: l.inv_item_kode || '',
          coa_kode: l.coa_kode || '',
          rab_komponen_kode: l.rab_komponen_kode || '',
          rab_ref_meta: l.rab_ref_meta || ''
        }))
      });
    } else {
      setForm({
        kode: '',
        vendor_kode: '',
        vendor_label: '',
        payment_term_kode: '',
        tanggal: today(),
        tanggal_jatuh: '',
        tanggal_target_kirim: '',
        keterangan: '',
        alamat_pengiriman: '',
        cost_center: '',
        lines: [emptyLine()]
      });
    }
    setErrors([]);
    setCreateOpen(true);
  };

  const setLine = (idx, field, val) =>
    setForm((prev) => ({
      ...prev,
      lines: prev.lines.map((l, i) => (i === idx ? { ...l, [field]: val } : l))
    }));

  const addLine = () => {
    const lastLine = form.lines[form.lines.length - 1];
    if (lastLine) {
      const missing = [];
      if (!lastLine.inv_item_kode && !lastLine.keterangan.trim()) missing.push('Item / Deskripsi');
      if (!lastLine.qty || parseFloat(lastLine.qty) <= 0) missing.push('Qty');
      if (!lastLine.harga || parseFloat(lastLine.harga) <= 0) missing.push('Harga Satuan');

      if (missing.length > 0) {
        toast(`Lengkapi baris sebelumnya terlebih dahulu (Kurang: ${missing.join(', ')}).`, 'error');
        return;
      }
    }
    setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
  };

  const removeLine = (idx) => {
    setForm((p) => {
      if (p.lines.length <= 1) {
        return { ...p, lines: [emptyLine()] };
      }
      return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
    });
  };

  const subtotal = useMemo(() => {
    return form.lines.reduce((s, l) => {
      const q = parseFloat(l.qty || 0);
      const h = parseFloat(l.harga || 0);
      return s + (q * h);
    }, 0);
  }, [form.lines]);

  const handleSave = async () => {
    const newErrors = [];
    if (!form.vendor_kode) newErrors.push('Pemasok / Subkontraktor wajib dipilih.');
    if (!form.tanggal) newErrors.push('Tanggal Purchase Order wajib diisi.');
    if (form.tanggal_jatuh && form.tanggal_jatuh < form.tanggal) {
      newErrors.push('Tanggal jatuh tempo tidak boleh mendahului tanggal PO.');
    }

    for (let i = 0; i < form.lines.length; i++) {
      const l = form.lines[i];
      const missing = [];
      if (!l.keterangan.trim() && !l.inv_item_kode) missing.push('Item / Deskripsi');
      if (!l.qty || parseFloat(l.qty) <= 0) missing.push('Qty (> 0)');
      if (!l.harga || parseFloat(l.harga) <= 0) missing.push('Harga Satuan (> 0)');

      if (missing.length > 0) {
        newErrors.push(`Baris #${i + 1}: Kurang ${missing.join(', ')}`);
        break;
      }
    }

    if (newErrors.length > 0) {
      setErrors(newErrors);
      toast('Terdapat data formulir yang belum lengkap.', 'error');
      return;
    }

    setErrors([]);
    setSaving(true);
    try {
      const payload = {
        vendor_kode: form.vendor_kode,
        tanggal: form.tanggal,
        tanggal_jatuh: form.tanggal_jatuh || '',
        payment_term_kode: form.payment_term_kode || null,
        tanggal_target_kirim: form.tanggal_target_kirim || '',
        keterangan: form.keterangan || '',
        alamat_pengiriman: form.alamat_pengiriman || '',
        cost_center: form.cost_center || null,
        lines: form.lines.map((l) => ({
          keterangan: l.keterangan || '',
          harga: parseFloat(l.harga) || 0,
          coa_kode: l.coa_kode || null,
          inv_item_kode: l.inv_item_kode || null,
          qty: parseFloat(l.qty) || 0,
          satuan: l.satuan || '',
          cost_center: form.cost_center || null,
          rab_komponen_kode: form.cost_center ? (l.rab_komponen_kode || null) : null,
          rab_ref_meta: form.cost_center && l.rab_komponen_kode ? (l.rab_ref_meta || '') : '',
        })),
      };

      if (form.kode) {
        await updatePurchaseOrder(form.kode, payload);
        toast('Purchase Order berhasil diperbarui', 'success');
      } else {
        await createPurchaseOrder(payload);
        toast('Purchase Order berhasil dibuat', 'success');
      }
      await clearDraft();
      setCreateOpen(false);
      load();
    } catch (error) {
      toast(error?.message || 'Gagal menyimpan Purchase Order', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleAction = async (kode, action) => {
    let confirmMsg = `Yakin ingin memproses dokumen ${kode}?`;
    if (action === 'POST') confirmMsg = `Posting dokumen ${kode}? Status akan menjadi OUTSTANDING dan siap menerima tagihan faktur.`;
    if (action === 'VOID') confirmMsg = `Batalkan (VOID) dokumen ${kode}? Dokumen yang dibatalkan tidak dapat dirujuk lagi.`;
    if (action === 'DELETE') confirmMsg = `Hapus permanen dokumen DRAFT ${kode}?`;

    if (!window.confirm(confirmMsg)) return;

    setActionLoading(true);
    try {
      if (action === 'POST') await postPurchaseOrder(kode);
      else if (action === 'VOID') await voidPurchaseOrder(kode);
      else if (action === 'DELETE') await deletePurchaseOrder(kode);

      toast(`Purchase Order ${kode} berhasil diproses (${action})`, 'success');
      setDetailOpen(false);
      load();
    } catch (e) {
      toast(e?.message || `Gagal memproses Purchase Order`, 'error');
    } finally {
      setActionLoading(false);
    }
  };

  // PO Realization & Consumption Metrics
  const poConsumption = detailData?.po_consumption;
  const totalPoRp = poConsumption?.total_po != null ? poConsumption.total_po / 100 : (detailData?.total || 0) / 100;
  const totalDitagihRp = poConsumption?.total_ditagih != null ? poConsumption.total_ditagih / 100 : 0;
  const sisaKomitmenRp = Math.max(0, totalPoRp - totalDitagihRp);
  const percentDitagih = totalPoRp > 0 ? Math.min(100, Math.round((totalDitagihRp / totalPoRp) * 100)) : 0;

  return (
    <div className="space-y-6">
      {/* HEADER SECTION */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[var(--color-text)]">Purchase Orders (PO)</h1>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">
            Kelola komitmen pesanan pembelian, kontrak subkontraktor, dan realisasi penagihan — PUR-05
          </p>
        </div>
        <div className="flex gap-2">
          <Button onClick={() => openCreate()}>+ Buat PO Baru</Button>
        </div>
      </div>

      <div className="p-3 rounded-xl bg-blue-50/80 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800/60 text-xs text-blue-900 dark:text-blue-200">
        <span className="font-semibold">Pengingat SOP PO:</span> PO Jasa khusus untuk pekerjaan flat tanpa retensi; subkontraktor dengan skema retensi dicatat melalui modul Kontrak Subkontraktor secara terpisah.
      </div>

      {/* EXECUTIVE KPI DASHBOARD */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          title="Total Komitmen PO"
          value={formatRp(summaryKpi.totalPoRp)}
          subtitle={`${summaryKpi.totalCount} Dokumen PO terdaftar`}
          color="blue"
        />
        <KpiCard
          title="Menunggu Realisasi"
          value={formatRp(summaryKpi.outstandingRp)}
          subtitle={`${summaryKpi.outstandingCount} Dokumen OUTSTANDING`}
          color="amber"
        />
        <KpiCard
          title="Telah Ditagih / Selesai"
          value={formatRp(summaryKpi.closedRp)}
          subtitle={`${summaryKpi.closedCount} Dokumen PARTIAL / CLOSED`}
          color="green"
        />
        <KpiCard
          title="Draf PO"
          value={`${summaryKpi.draftCount} Dokumen`}
          subtitle="Menunggu persetujuan / POST"
          color="neutral"
        />
      </div>

      {/* FILTER & SEARCH CARD */}
      <Card className="p-4 space-y-3 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-lg">
        <div className="flex flex-col lg:flex-row gap-3 items-stretch lg:items-center justify-between">
          {/* Search Box */}
          <div className="relative flex-1 max-w-md">
            <input
              type="text"
              placeholder="Cari No. PO, nama pemasok, atau keterangan..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className={inputClass}
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-xs text-[var(--color-muted)] hover:text-[var(--color-text)]"
              >
                ✕
              </button>
            )}
          </div>

          {/* Date & Refresh */}
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1.5 text-xs text-[var(--color-muted)]">
              <span>Periode:</span>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="px-2 py-1 bg-[var(--color-bg)] border border-[var(--color-border)] rounded text-xs text-[var(--color-text)]"
              />
              <span>s/d</span>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="px-2 py-1 bg-[var(--color-bg)] border border-[var(--color-border)] rounded text-xs text-[var(--color-text)]"
              />
            </div>
            <Button onClick={load} variant="secondary" size="sm" loading={loading}>
              Refresh
            </Button>
          </div>
        </div>

        {/* Status Filter Chips */}
        <div className="flex flex-wrap gap-1.5 pt-1 border-t border-[var(--color-border)]">
          {[
            { key: '', label: 'Semua Status' },
            { key: 'DRAFT', label: 'DRAFT' },
            { key: 'OUTSTANDING', label: 'OUTSTANDING' },
            { key: 'PARTIAL', label: 'PARTIAL' },
            { key: 'CLOSED', label: 'CLOSED' },
            { key: 'VOID', label: 'VOID' },
          ].map((st) => {
            const count = st.key === ''
              ? rows.length
              : rows.filter(r => (st.key === 'OUTSTANDING' ? (r.status === 'OUTSTANDING' || r.status === 'OPEN') : r.status === st.key)).length;
            const isActive = filterStatus === st.key;
            return (
              <button
                key={st.key}
                type="button"
                onClick={() => setFilterStatus(st.key)}
                className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-[var(--color-primary)] text-white shadow-sm'
                    : 'bg-[var(--color-bg)] text-[var(--color-muted)] hover:text-[var(--color-text)] border border-[var(--color-border)]'
                }`}
              >
                {st.label} <span className="opacity-75">({count})</span>
              </button>
            );
          })}
        </div>
      </Card>

      {/* DATA TABLE CARD */}
      <Card className="overflow-hidden shadow-sm border border-[var(--color-border)]">
        <DataTable
          columns={[
            {
              header: 'No. Dokumen PO',
              accessor: 'kode',
              render: (r) => <span className="font-mono font-medium text-[var(--color-primary)]">{r.kode}</span>
            },
            {
              header: 'Tanggal',
              accessor: 'tanggal',
              render: (r) => formatDate(r.tanggal)
            },
            {
              header: 'Pemasok / Subkontraktor',
              accessor: 'vendor_nama',
              render: (r) => (
                <div>
                  <div className="font-medium text-[var(--color-text)]">{r.vendor_nama || '-'}</div>
                  <div className="text-xs font-mono text-[var(--color-muted)]">{r.vendor_kode}</div>
                </div>
              )
            },
            {
              header: 'Keterangan',
              accessor: 'keterangan',
              render: (r) => <span className="text-sm text-[var(--color-muted)] line-clamp-1">{r.keterangan || '-'}</span>
            },
            {
              header: 'Total Nilai (Rp)',
              accessor: 'total',
              render: (r) => (
                <div className="text-right font-mono-num font-semibold text-[var(--color-text)]">
                  {formatRp(r.total / 100)}
                </div>
              )
            },
            {
              header: 'Status',
              accessor: 'status',
              render: (r) => {
                const s = r.status || 'DRAFT';
                const badge = STATUS_BADGES[s] || STATUS_BADGES.DRAFT;
                return (
                  <span className={`inline-flex items-center px-2.5 py-0.5 text-xs font-medium rounded-full border ${badge.bg}`}>
                    {badge.label}
                  </span>
                );
              }
            },
            {
              header: '',
              accessor: '_actions',
              render: (r) => (
                <Button size="sm" variant="ghost" onClick={() => openDetail(r.kode)}>
                  Lihat Detail
                </Button>
              )
            }
          ]}
          data={filteredRows}
          loading={loading}
          emptyText="Tidak ada dokumen Purchase Order yang sesuai."
          onRowClick={(r) => openDetail(r.kode)}
        />
      </Card>

      {/* DETAIL MODAL WITH PO CONSUMPTION TRACKER */}
      <Modal isOpen={detailOpen} onClose={() => setDetailOpen(false)} title="Detail Purchase Order" size="5xl">
        {detailLoading ? (
          <div className="py-16 flex flex-col items-center justify-center gap-3">
            <div className="animate-spin h-8 w-8 border-4 border-[var(--color-primary)] border-t-transparent rounded-full" />
            <span className="text-sm text-[var(--color-muted)]">Memuat rincian dokumen...</span>
          </div>
        ) : detailData ? (
          <div className="space-y-6">
            {/* Header Detail */}
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-[var(--color-bg-alt)] p-4 rounded-lg border border-[var(--color-border)]">
              <div>
                <div className="flex items-center gap-3">
                  <h3 className="text-xl font-bold font-mono tracking-tight text-[var(--color-text)]">{detailData.kode}</h3>
                  {(() => {
                    const b = STATUS_BADGES[detailData.status] || STATUS_BADGES.DRAFT;
                    return (
                      <span className={`px-2.5 py-0.5 text-xs font-semibold rounded-full border ${b.bg}`}>
                        {b.label}
                      </span>
                    );
                  })()}
                </div>
                <p className="text-xs text-[var(--color-muted)] mt-1">
                  Tanggal Dokumen: {formatDate(detailData.tanggal)}
                </p>
              </div>
              <div className="sm:text-right">
                <span className="text-xs text-[var(--color-muted)] block">Pemasok / Subkontraktor:</span>
                <span className="font-semibold text-sm text-[var(--color-text)]">{detailData.vendor?.nama || detailData.vendor_kode}</span>
                <span className="block text-xs font-mono text-[var(--color-muted)]">{detailData.vendor_kode}</span>
              </div>
            </div>

            {/* PO REALIZATION & CONSUMPTION PROGRESS TRACKER */}
            {detailData.status !== 'DRAFT' && detailData.status !== 'VOID' && (
              <div className="bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-lg p-4 space-y-3">
                <div className="flex justify-between items-center text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                  <span>Realisasi Penagihan (PO Consumption)</span>
                  <span className="font-mono text-sm text-[var(--color-text)]">{percentDitagih}% Terealisasi</span>
                </div>
                <div className="w-full bg-[var(--color-border)] h-2.5 rounded-full overflow-hidden">
                  <div
                    className="bg-emerald-500 h-full transition-all duration-500 rounded-full"
                    style={{ width: `${percentDitagih}%` }}
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1 text-sm">
                  <div className="bg-[var(--color-bg)] p-2.5 rounded border border-[var(--color-border)]">
                    <span className="block text-xs text-[var(--color-muted)]">Total Komitmen PO</span>
                    <span className="font-semibold font-mono text-[var(--color-text)]">{formatRp(totalPoRp)}</span>
                  </div>
                  <div className="bg-[var(--color-bg)] p-2.5 rounded border border-[var(--color-border)]">
                    <span className="block text-xs text-[var(--color-muted)]">Telah Ditagihkan (Invoice)</span>
                    <span className="font-semibold font-mono text-emerald-600 dark:text-emerald-400">{formatRp(totalDitagihRp)}</span>
                  </div>
                  <div className="bg-[var(--color-bg)] p-2.5 rounded border border-[var(--color-border)]">
                    <span className="block text-xs text-[var(--color-muted)]">Sisa Komitmen Belum Ditagih</span>
                    <span className="font-semibold font-mono text-amber-600 dark:text-amber-400">{formatRp(sisaKomitmenRp)}</span>
                  </div>
                </div>
              </div>
            )}

            {/* General Meta Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm bg-[var(--color-bg-hover)]/40 p-4 rounded-lg border border-[var(--color-border)]">
              <div>
                <span className="text-xs text-[var(--color-muted)] block mb-0.5">Target Kirim / Penyelesaian:</span>
                <span className="font-medium">{formatDate(detailData.tanggal_target_kirim)}</span>
              </div>
              <div>
                <span className="text-xs text-[var(--color-muted)] block mb-0.5">Jatuh Tempo Pembayaran:</span>
                <span className="font-medium">{formatDate(detailData.tanggal_jatuh)}</span>
              </div>
              <div>
                <span className="text-xs text-[var(--color-muted)] block mb-0.5">Proyek / Cost Center:</span>
                <span className="font-medium">{detailData.cost_center || '(Bukan Proyek)'}</span>
              </div>
              <div className="sm:col-span-3">
                <span className="text-xs text-[var(--color-muted)] block mb-0.5">Alamat Pengiriman / Lokasi:</span>
                <span className="font-medium">{detailData.alamat_pengiriman || '-'}</span>
              </div>
              <div className="sm:col-span-3">
                <span className="text-xs text-[var(--color-muted)] block mb-0.5">Catatan / Keterangan:</span>
                <span className="font-medium">{detailData.keterangan || '-'}</span>
              </div>
            </div>

            {/* Item Lines Table */}
            <div className="overflow-x-auto border border-[var(--color-border)] rounded-lg">
              <table className="min-w-full divide-y divide-[var(--color-border)] text-sm">
                <thead className="bg-[var(--color-bg-alt)]">
                  <tr>
                    <th className="px-4 py-2.5 text-left font-medium text-[var(--color-muted)]">#</th>
                    <th className="px-4 py-2.5 text-left font-medium text-[var(--color-muted)]">Item / Deskripsi Pekerjaan</th>
                    <th className="px-4 py-2.5 text-right font-medium text-[var(--color-muted)]">Qty</th>
                    <th className="px-4 py-2.5 text-left font-medium text-[var(--color-muted)]">Satuan</th>
                    <th className="px-4 py-2.5 text-right font-medium text-[var(--color-muted)]">Harga Satuan (Rp)</th>
                    <th className="px-4 py-2.5 text-right font-medium text-[var(--color-muted)]">Subtotal (Rp)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)] bg-[var(--color-bg)]">
                  {(detailData.lines || []).map((l, i) => (
                    <tr key={i} className="hover:bg-[var(--color-bg-hover)]">
                      <td className="px-4 py-2.5 text-[var(--color-muted)] font-mono text-xs">{i + 1}</td>
                      <td className="px-4 py-2.5">
                        {l.inv_item_kode && (
                          <span className="inline-block text-xs font-mono font-medium text-[var(--color-primary)] mr-2">
                            [{l.inv_item_kode}]
                          </span>
                        )}
                        <span className="font-medium text-[var(--color-text)]">{l.keterangan}</span>
                        {l.coa_kode && (
                          <span className="block text-xs font-mono text-[var(--color-muted)] mt-0.5">
                            COA: {l.coa_kode}
                          </span>
                        )}
                        {l.rab_komponen_kode && (
                          <span className="inline-flex items-center gap-1 mt-1 px-2 py-0.5 rounded text-[11px] font-mono bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
                            RAB: {l.rab_komponen_kode}{l.rab_ref_meta ? ` — ${l.rab_ref_meta}` : ''}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono">{l.qty}</td>
                      <td className="px-4 py-2.5 text-left text-[var(--color-muted)]">{l.satuan || '-'}</td>
                      <td className="px-4 py-2.5 text-right font-mono">{formatRp((l.harga || 0) / 100)}</td>
                      <td className="px-4 py-2.5 text-right font-mono font-semibold text-[var(--color-text)]">
                        {formatRp(((l.qty || 0) * (l.harga || 0)) / 100)}
                      </td>
                    </tr>
                  ))}
                  <tr className="bg-[var(--color-bg-alt)] font-bold">
                    <td colSpan={5} className="px-4 py-3 text-right">TOTAL NILAI PO:</td>
                    <td className="px-4 py-3 text-right font-mono text-lg text-[var(--color-primary)]">
                      {formatRp((detailData.total || 0) / 100)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Action Bar Footer */}
            <div className="flex flex-wrap gap-2 justify-between items-center bg-[var(--color-bg-alt)] p-4 rounded-lg border border-[var(--color-border)]">
              <div className="flex gap-2 items-center">
                <Button variant="secondary" onClick={() => handleVoucher('preview')} loading={documentAction === 'preview'}>
                  Preview PDF
                </Button>
                <Button onClick={() => handleVoucher('print')} loading={documentAction === 'print'}>
                  Cetak PO Voucher
                </Button>
              </div>
              <div className="flex gap-2">
                {detailData.status === 'DRAFT' && (
                  <>
                    <Button variant="danger" onClick={() => handleAction(detailData.kode, 'DELETE')} loading={actionLoading}>
                      Hapus DRAFT
                    </Button>
                    <Button variant="secondary" onClick={() => { setDetailOpen(false); openCreate(detailData); }}>
                      Edit
                    </Button>
                    <Button onClick={() => handleAction(detailData.kode, 'POST')} loading={actionLoading}>
                      POST PO (Setujui)
                    </Button>
                  </>
                )}
                {detailData.status === 'OUTSTANDING' && (
                  <Button variant="danger" onClick={() => handleAction(detailData.kode, 'VOID')} loading={actionLoading}>
                    Batalkan (VOID)
                  </Button>
                )}
                <Button variant="secondary" onClick={() => setDetailOpen(false)}>
                  Tutup
                </Button>
              </div>
            </div>
          </div>
        ) : null}
      </Modal>

      {/* CREATE / EDIT MODAL */}
      <Modal
        isOpen={createOpen}
        onClose={() => !saving && setCreateOpen(false)}
        title={form.kode ? `Edit Purchase Order (${form.kode})` : 'Buat Purchase Order Baru'}
        size="2xl"
      >
        <div className="space-y-5">
          {/* Draft Restoration Banner */}
          {needsRestore && (
            <div className="flex items-center justify-between p-3 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-800 text-sm">
              <div className="flex items-center gap-2 text-amber-800 dark:text-amber-200">
                <span>Draf formulir tersimpan otomatis ({formatDraftTime(lastSavedAt)}). Ingin pulihkan?</span>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setForm(draftData);
                    dismissRestore();
                    toast('Draf berhasil dipulihkan', 'info');
                  }}
                >
                  Pulihkan Draf
                </Button>
                <Button size="sm" variant="ghost" onClick={dismissRestore}>
                  Abaikan
                </Button>
              </div>
            </div>
          )}

          {/* Validation Errors */}
          {errors.length > 0 && (
            <div className="bg-rose-50 dark:bg-rose-950/40 border-l-4 border-rose-500 p-3 rounded text-sm text-rose-700 dark:text-rose-300">
              <ul className="list-disc pl-5 space-y-0.5">
                {errors.map((e, i) => <li key={i}>{e}</li>)}
              </ul>
            </div>
          )}

          {/* Header Data (12-Column Responsive Form) */}
          <div className="bg-[var(--color-bg-alt)] p-4 rounded-lg border border-[var(--color-border)] space-y-4">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">Informasi Dokumen & Rekanan</h4>
            <div className="grid grid-cols-1 md:grid-cols-12 gap-3.5">
              <div className="md:col-span-6">
                <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                  Pemasok / Subkontraktor <span className="text-[var(--color-error)]">*</span>
                </label>
                <AsyncSearchableSelect
                  fetchOptions={fetchVendorOptions}
                  defaultOptions={vendorOptions}
                  value={form.vendor_kode}
                  onChange={handleVendorChange}
                  placeholder="Ketik untuk mencari pemasok/subkon..."
                  className="text-sm"
                />
                {/* Vendor Entity Information Card */}
                {(() => {
                  const selectedVendor = vendors.find(v => v.kode === form.vendor_kode);
                  if (!selectedVendor) return null;
                  return (
                    <div className="mt-2 p-2.5 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)] text-xs grid grid-cols-1 sm:grid-cols-2 gap-2 shadow-sm">
                      <div>
                        <span className="text-[var(--color-muted)] text-[11px] block">Rekanan Terpilih:</span>
                        <span className="font-semibold text-[var(--color-text)]">{selectedVendor.nama}</span>
                        <span className="text-[11px] text-[var(--color-muted)] block font-mono">Kode: {selectedVendor.kode}</span>
                      </div>
                      <div>
                        <span className="text-[var(--color-muted)] text-[11px] block">Kontak & Telepon:</span>
                        <span className="text-[var(--color-text)]">
                          {selectedVendor.kontak_nama ? `${selectedVendor.kontak_nama} • ` : ''}
                          {selectedVendor.no_telp || selectedVendor.email || '(Belum ada nomor telp)'}
                        </span>
                        <span className="text-[11px] text-[var(--color-muted)] block">NPWP: {selectedVendor.npwp || 'Non-PKP / Tanpa NPWP'}</span>
                      </div>
                      {selectedVendor.alamat && (
                        <div className="sm:col-span-2 border-t border-[var(--color-border)] pt-1 text-[11px]">
                          <span className="text-[var(--color-muted)]">Alamat: </span>
                          <span className="text-[var(--color-text)]">{selectedVendor.alamat} {selectedVendor.kota ? `, ${selectedVendor.kota}` : ''}</span>
                        </div>
                      )}
                    </div>
                  );
                })()}
              </div>

              <div className="md:col-span-3">
                <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                  Tanggal PO <span className="text-[var(--color-error)]">*</span>
                </label>
                <input
                  type="date"
                  value={form.tanggal}
                  onChange={e => handleTanggalPoChange(e.target.value)}
                  className={inputClass}
                />
              </div>

              <div className="md:col-span-3">
                <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                  Termin Pembayaran
                </label>
                <select
                  value={form.payment_term_kode}
                  onChange={e => handlePaymentTermChange(e.target.value)}
                  className={inputClass}
                >
                  <option value="">-- Tanpa Termin Khusus --</option>
                  {paymentTerms.map(t => (
                    <option key={t.kode} value={t.kode}>
                      {t.kode} {t.hari_jatuh_tempo > 0 ? `(${t.hari_jatuh_tempo} Hari)` : '(Tunai/COD)'}
                    </option>
                  ))}
                </select>
              </div>

              <div className="md:col-span-3">
                <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                  Jatuh Tempo Pembayaran
                </label>
                <input
                  type="date"
                  value={form.tanggal_jatuh}
                  onChange={e => setForm({ ...form, tanggal_jatuh: e.target.value })}
                  className={inputClass}
                />
              </div>

              <div className="md:col-span-3">
                <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                  Target Kirim / Selesai
                </label>
                <input
                  type="date"
                  value={form.tanggal_target_kirim}
                  onChange={e => setForm({ ...form, tanggal_target_kirim: e.target.value })}
                  className={inputClass}
                />
              </div>

              <div className="md:col-span-6">
                <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                  Proyek / Cost Center
                </label>
                <SearchableSelect
                  options={[
                    { value: '', label: '(Bukan Proyek / Umum)' },
                    ...projects.map(p => ({ value: p.kode, label: `${p.kode} - ${p.nama}` }))
                  ]}
                  value={form.cost_center}
                  onChange={(v) => {
                    const nextCc = v || '';
                    setForm(prev => ({
                      ...prev,
                      cost_center: nextCc,
                      lines: prev.lines.map(l => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' })),
                    }));
                    if (nextCc) ensureRabComponentsForCc(nextCc);
                  }}
                  placeholder="Pilih proyek..."
                  className="text-sm"
                />
              </div>

              <div className="md:col-span-12">
                <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                  Alamat Pengiriman / Lokasi Pekerjaan
                </label>
                <input
                  type="text"
                  value={form.alamat_pengiriman}
                  onChange={e => setForm({ ...form, alamat_pengiriman: e.target.value })}
                  className={inputClass}
                  placeholder="Lokasi gudang penerimaan atau site proyek lapangan"
                />
              </div>

              <div className="md:col-span-12">
                <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                  Keterangan Dokumen / Rujukan Kontrak
                </label>
                <input
                  type="text"
                  value={form.keterangan}
                  onChange={e => setForm({ ...form, keterangan: e.target.value })}
                  className={inputClass}
                  placeholder="Contoh: Pekerjaan Pengecoran Kolom Proyek X sesuai Penawaran Subkon #123"
                />
              </div>
            </div>
          </div>

          {/* ITEM LINES - HIGH DENSITY ERP TABLE */}
          <div className="border border-[var(--color-border)] rounded-lg overflow-hidden flex flex-col bg-[var(--color-bg)] shadow-sm">
            <div className="bg-[var(--color-bg-alt)] px-4 py-2.5 border-b border-[var(--color-border)] flex justify-between items-center">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Rincian Barang & Jasa ({form.lines.length} Baris)
              </span>
              <Button type="button" size="sm" variant="secondary" onClick={addLine}>
                + Tambah Baris
              </Button>
            </div>

            <div className="max-h-[50vh] min-h-[200px] overflow-y-auto overflow-x-auto">
              {(() => {
                const rabOptions = form.cost_center ? (rabComponentsByCc[form.cost_center] || []) : [];
                const showRabCol = Boolean(form.cost_center && rabOptions.length > 0);
                return (
              <table className="min-w-full divide-y divide-[var(--color-border)] text-sm">
                <thead className="bg-[var(--color-bg-alt)] sticky top-0 z-10 text-xs font-medium text-[var(--color-muted)]">
                  <tr>
                    <th className="px-3 py-2 text-left w-10">#</th>
                    <th className="px-3 py-2 text-left w-56">Item Master (Opsional)</th>
                    <th className="px-3 py-2 text-left min-w-[200px]">Deskripsi / Rincian Pekerjaan *</th>
                    <th className="px-3 py-2 text-left w-44">Akun Beban (COA)</th>
                    {showRabCol && (
                      <th className="px-3 py-2 text-left w-56">Komponen RAB (Opsional)</th>
                    )}
                    <th className="px-3 py-2 text-right w-24">Qty *</th>
                    <th className="px-3 py-2 text-left w-32">Satuan</th>
                    <th className="px-3 py-2 text-right w-36">Harga Satuan (Rp) *</th>
                    <th className="px-3 py-2 text-right w-36">Subtotal (Rp)</th>
                    <th className="px-3 py-2 text-center w-10"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {form.lines.map((line, idx) => {
                    const rowSubtotal = (parseFloat(line.qty) || 0) * (parseFloat(line.harga) || 0);
                    return (
                      <tr key={idx} className="hover:bg-[var(--color-bg-hover)] transition-colors">
                        <td className="px-3 py-2.5 text-xs text-[var(--color-muted)] font-mono align-top pt-3">
                          {idx + 1}
                        </td>
                        <td className="px-3 py-2 align-top">
                          <AsyncSearchableSelect
                            fetchOptions={fetchItemOptions}
                            defaultOptions={itemOptions}
                            value={line.inv_item_kode}
                            onChange={(val) => handleItemSelect(idx, val)}
                            placeholder="Pilih item..."
                            className="text-xs"
                          />
                        </td>
                        <td className="px-3 py-2 align-top">
                          <input
                            type="text"
                            value={line.keterangan}
                            onChange={e => setLine(idx, 'keterangan', e.target.value)}
                            className={inputClass}
                            placeholder="Deskripsi barang atau spesifikasi jasa..."
                          />
                        </td>
                        <td className="px-3 py-2 align-top">
                          <CoaSelect
                            value={line.coa_kode}
                            onChange={(v) => setLine(idx, 'coa_kode', v)}
                            filterType="PURCHASE"
                            className="text-xs"
                          />
                        </td>
                        {showRabCol && (
                          <td className="px-3 py-2 align-top">
                            <select
                              value={line.rab_komponen_kode || ''}
                              onChange={(e) => {
                                const val = e.target.value;
                                const rk = rabOptions.find(item => item.kode === val);
                                setForm(prev => ({
                                  ...prev,
                                  lines: prev.lines.map((rowLine, i) =>
                                    i === idx
                                      ? {
                                          ...rowLine,
                                          rab_komponen_kode: val,
                                          rab_ref_meta: rk ? `${rk.uraian} (${rk.tipe})` : '',
                                        }
                                      : rowLine
                                  ),
                                }));
                              }}
                              className={`${inputClass} text-xs`}
                              title="Komponen RAB APPROVED (opsional)"
                            >
                              <option value="">-- Tanpa Tautan RAB --</option>
                              {rabOptions.map(rk => (
                                <option key={rk.kode} value={rk.kode}>
                                  {rk.kode} — {rk.uraian} ({rk.tipe})
                                </option>
                              ))}
                            </select>
                          </td>
                        )}
                        <td className="px-3 py-2 align-top">
                          <input
                            type="number"
                            step="any"
                            min="0"
                            value={line.qty}
                            onChange={e => setLine(idx, 'qty', e.target.value)}
                            className={`${inputClass} text-right font-mono`}
                          />
                        </td>
                        <td className="px-3 py-2 align-top">
                          <div className="space-y-1">
                            <input
                              type="text"
                              value={line.satuan}
                              onChange={e => setLine(idx, 'satuan', e.target.value)}
                              className={inputClass}
                              placeholder="ls/unit/m2..."
                            />
                            {/* Quick unit chips */}
                            <div className="flex flex-wrap gap-1">
                              {QUICK_UNITS.slice(0, 4).map(u => (
                                <button
                                  key={u}
                                  type="button"
                                  onClick={() => setLine(idx, 'satuan', u)}
                                  className="text-[10px] px-1 py-0.5 rounded bg-[var(--color-bg-alt)] border border-[var(--color-border)] text-[var(--color-muted)] hover:text-[var(--color-text)] transition-colors"
                                >
                                  {u}
                                </button>
                              ))}
                            </div>
                          </div>
                        </td>
                        <td className="px-3 py-2 align-top">
                          <CurrencyInput
                            value={line.harga}
                            onChange={(v) => setLine(idx, 'harga', v)}
                            className={`${inputClass} text-right font-mono`}
                          />
                        </td>
                        <td className="px-3 py-2 text-right font-mono font-semibold text-[var(--color-text)] align-top pt-3">
                          {formatRp(rowSubtotal)}
                        </td>
                        <td className="px-3 py-2 text-center align-top pt-3">
                          <button
                            type="button"
                            onClick={() => removeLine(idx)}
                            className="text-rose-500 hover:text-rose-700 p-1 rounded hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
                            title="Hapus baris"
                          >
                            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                            </svg>
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
                );
              })()}
            </div>

            {/* Bottom Total Summary Bar */}
            <div className="bg-[var(--color-bg-alt)] px-6 py-3.5 border-t border-[var(--color-border)] flex flex-col sm:flex-row justify-between items-end sm:items-center gap-3">
              <Button type="button" variant="secondary" size="sm" onClick={addLine} className="border-dashed">
                + Tambah Baris Baru
              </Button>
              <div className="flex items-center gap-6">
                <div className="text-right text-xs text-[var(--color-muted)]">
                  <span>Total {form.lines.length} Baris Item</span>
                </div>
                <div className="text-right">
                  <span className="text-xs text-[var(--color-muted)] block uppercase tracking-wider font-semibold">Total Nilai PO</span>
                  <span className="text-xl font-bold font-mono text-[var(--color-primary)]">
                    {formatRp(subtotal)}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Modal Actions */}
          <div className="flex justify-end gap-3 pt-3 border-t border-[var(--color-border)]">
            <Button variant="secondary" onClick={() => setCreateOpen(false)} disabled={saving}>
              Batal
            </Button>
            <Button onClick={handleSave} loading={saving}>
              {form.kode ? 'Simpan Perubahan PO' : 'Buat Purchase Order'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
