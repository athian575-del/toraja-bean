import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp, calcTaxBpSen } from '../utils/format';
// [OVERRIDE FROZEN FILE: PurchaseInvoicesPage.jsx — STEP 2 WORKPLAN 2026-10-10]
// [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Standarisasi Fallback Bruto (F-10) & Dukungan Pajak Daerah PB1 (F-12)]
import { useState, useEffect, useCallback, useRef } from 'react';
import { Card, CurrencyInput, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getPurchaseInvoice,
  createPurchaseInvoice, createInstantCashPurchase, voidPurchaseInvoice,
  updatePurchaseInvoiceNotaFisik,
  getPurchaseRegister, downloadPurchaseRegisterPdf, downloadPurchaseRegisterExcel,
  printPurchaseInvoiceVoucher, getTaxRates,
} from '../api/purchase';
import { getBankStatements } from '../api/bank';
import { getVendors, getPaymentTerms } from '../api/partner';
import { getPurchaseOrders, getPurchaseOrder } from '../api/purchase_order';
import { getProjects } from '../api/project';
import { getInventoryItems, getInventoryLocations } from '../api/inventory';
import { getRabProjects, getApprovedRabComponentsByCostCenter } from '../api/rab';
import { getSettings } from '../api/settings';
import { useAppContext } from '../context/AppContext';
import { TX, NOTA_FISIK_STATUS } from '../api/enums';
import { AsyncSearchableSelect } from '../components/ui';
import SlipKlipPreviewModal from '../components/SlipKlipPreviewModal';
import PurchaseVoucherPreviewModal from '../components/PurchaseVoucherPreviewModal';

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
const monthStart = () => `${today().slice(0, 7)}-01`;

const calculateDueDate = (startDateStr, days) => {
  if (!startDateStr) return '';
  const numDays = parseInt(days, 10) || 0;
  const parts = startDateStr.split('-');
  if (parts.length !== 3) return startDateStr;
  const year = parseInt(parts[0], 10);
  const month = parseInt(parts[1], 10) - 1;
  const day = parseInt(parts[2], 10);
  const dt = new Date(year, month, day);
  dt.setDate(dt.getDate() + numDays);
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, '0');
  const d = String(dt.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
};
const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

const STATUS_COLORS = {
  OUTSTANDING: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
  LUNAS: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  PAID: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  VOID: 'bg-[var(--color-border)] text-[var(--color-muted)]',
  PARTIAL: 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]',
};

const NOTA_FISIK_COLORS = {
  [NOTA_FISIK_STATUS.BELUM]: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
  [NOTA_FISIK_STATUS.ADA]: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  [NOTA_FISIK_STATUS.HILANG]: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
};

// BUG-002 fix: field 'deskripsi' dipertahankan sebagai internal state UI untuk UX,
// tetapi di-map ke 'keterangan' saat dikirim ke backend (sesuai InvoiceLineBody.keterangan).
const emptyLine = () => ({
  deskripsi: '',
  jumlah: '1',
  satuan: '',
  harga_satuan: '',
  diskon_tipe: 'nominal',
  diskon_nilai: '',
  nominal_diskon: 0,
  inv_item_kode: '',
  item_jenis: '',
  coa_kode: '',
  rab_komponen_kode: '',
  rab_ref_meta: '',
});

const calcPurchaseLineAmounts = (line) => {
  const qty = parseFloat(line?.jumlah || 0) || 0;
  const hargaSat = parseFloat(line?.harga_satuan || 0) || 0;
  const grossSen = Math.round(Math.max(0, qty * hargaSat) * 100);
  const rawNilai = parseFloat(line?.diskon_nilai);
  const nilaiSafe = Number.isFinite(rawNilai) ? Math.max(0, rawNilai) : 0;
  const diskonSen = line?.diskon_tipe === 'persen'
    ? Math.round(grossSen * (nilaiSafe / 100))
    : Math.round(nilaiSafe * 100);
  const netSen = Math.max(0, grossSen - diskonSen);
  return {
    grossSen,
    diskonSen,
    netSen,
    nominalDiskon: diskonSen / 100,
    rawNilai,
  };
};

export default function PurchaseInvoicesPage() {
  const { toast } = useToast();
  const { settings: appSettings } = useAppContext();
  const [settings, setSettings] = useState(null);
  const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
  const [taxRates, setTaxRates] = useState([]);
  const [projects, setProjects] = useState([]);
  const [rabProjects, setRabProjects] = useState([]);
  const [rabComponentsByCc, setRabComponentsByCc] = useState({});
  const rabFetchInFlightRef = useRef(new Set());
  const [poPrefillLoading, setPoPrefillLoading] = useState(false);
  const [locations, setLocations] = useState([]);
  const [paymentTerms, setPaymentTerms] = useState([]);
  const [purchaseOrders, setPurchaseOrders] = useState([]);
  const [selectedVendor, setSelectedVendor] = useState(null);
  const vendorMapRef = useRef(new Map());
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [rows, setRows] = useState([]);

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailData, setDetailData] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailNotaStatus, setDetailNotaStatus] = useState(NOTA_FISIK_STATUS.BELUM);
  const [detailNotaCatatan, setDetailNotaCatatan] = useState('');
  const [documentAction, setDocumentAction] = useState('');

  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState([]);
  const [bankStatements, setBankStatements] = useState([]);
  const [headerExpanded, setHeaderExpanded] = useState(true);
  const [form, setForm] = useState({
    vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
    keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
    no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
    cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
    is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
  });

  const [voidLoading, setVoidLoading] = useState(null);
  const [filterStatus, setFilterStatus] = useState('');
  const [filterNotaFisik, setFilterNotaFisik] = useState('');
  const [startDate, setStartDate] = useState(monthStart);
  const [endDate, setEndDate] = useState(today);
  const [exporting, setExporting] = useState('');

  const [updatingNotaKode, setUpdatingNotaKode] = useState(null);
  const [slipPreviewOpen, setSlipPreviewOpen] = useState(false);
  const [slipInitialKodes, setSlipInitialKodes] = useState('');
  const [slipStartKode, setSlipStartKode] = useState('');
  const [slipEndKode, setSlipEndKode] = useState('');
  const [voucherPreviewOpen, setVoucherPreviewOpen] = useState(false);
  const [selectedVoucherData, setSelectedVoucherData] = useState(null);

  const fetchVendorOptions = useCallback(async (query) => {
    try {
      const data = await getVendors(query ? { q: query, limit: 50 } : { limit: 100 });
      const all = Array.isArray(data) ? data : (data?.data || []);
      all.forEach((v) => vendorMapRef.current.set(v.kode, v));
      return all.map((v) => ({ value: v.kode, label: `${v.kode} - ${v.nama}` }));
    } catch (err) {
      console.error('Gagal memuat vendor:', err);
      return [];
    }
  }, []);

  const fetchItemOptions = useCallback(async (query) => {
    const data = await getInventoryItems();
    const all = Array.isArray(data) ? data : (data.data || []);
    const lowerQ = (query || '').toLowerCase();
    return all
      .filter(it => it.nama.toLowerCase().includes(lowerQ) || it.kode.toLowerCase().includes(lowerQ))
      .map(it => ({ value: it.kode, label: `${it.kode} - ${it.nama}` }));
  }, []);

  const load = useCallback(() => {
    setLoading(true);
    const params = { start_date: startDate, end_date: endDate };
    if (filterStatus) params.status = filterStatus;
    if (filterNotaFisik) params.nota_fisik_status = filterNotaFisik;
    getPurchaseRegister(params)
      .then((report) => {
        setRows(report.rows || []);
        setSummary(report);
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [endDate, filterNotaFisik, filterStatus, startDate, toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  useEffect(() => {
    if (detailData) {
      setDetailNotaStatus(detailData.nota_fisik_status || NOTA_FISIK_STATUS.BELUM);
      setDetailNotaCatatan(detailData.nota_fisik_catatan || '');
    } else {
      setDetailNotaStatus(NOTA_FISIK_STATUS.BELUM);
      setDetailNotaCatatan('');
    }
  }, [detailData?.kode, detailData?.nota_fisik_status, detailData?.nota_fisik_catatan]);

  const openDetail = (id) => {
    setDetailOpen(true); setDetailLoading(true);
    getPurchaseInvoice(id)
      .then((res) => {
        setDetailData(res);
        setDetailNotaStatus(res?.nota_fisik_status || NOTA_FISIK_STATUS.BELUM);
        setDetailNotaCatatan(res?.nota_fisik_catatan || '');
      })
      .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
      .finally(() => setDetailLoading(false));
  };

  const registerParams = () => {
    const params = { start_date: startDate, end_date: endDate };
    if (filterStatus) params.status = filterStatus;
    if (filterNotaFisik) params.nota_fisik_status = filterNotaFisik;
    return params;
  };

  const applyLocalNotaFisikUpdate = (kode, newStatus, newCatatan) => {
    setRows((prev) => prev.map((r) => r.kode === kode ? {
      ...r,
      nota_fisik_status: newStatus,
      ...(newCatatan !== undefined ? { nota_fisik_catatan: newCatatan } : {}),
    } : r));
    setDetailData((prev) => (prev && prev.kode === kode) ? {
      ...prev,
      nota_fisik_status: newStatus,
      ...(newCatatan !== undefined ? { nota_fisik_catatan: newCatatan } : {}),
    } : prev);
    setSelectedVoucherData((prev) => (prev && prev.kode === kode) ? {
      ...prev,
      nota_fisik_status: newStatus,
      ...(newCatatan !== undefined ? { nota_fisik_catatan: newCatatan } : {}),
    } : prev);
  };

  const handleToggleRowNotaFisik = async (kode, checked, currentCatatan = '', currentStatus = NOTA_FISIK_STATUS.BELUM) => {
    if (currentStatus === NOTA_FISIK_STATUS.HILANG) return;
    const newStatus = checked ? NOTA_FISIK_STATUS.ADA : NOTA_FISIK_STATUS.BELUM;
    const nextCatatan = checked ? (currentCatatan || 'Diverifikasi langsung di layar') : '';
    setUpdatingNotaKode(kode);
    try {
      await updatePurchaseInvoiceNotaFisik(kode, {
        status: newStatus,
        catatan: nextCatatan,
      });
      toast(`Nota fisik ${kode} ${checked ? 'diterima (ADA)' : 'ditandai BELUM'}`, 'success');
      applyLocalNotaFisikUpdate(kode, newStatus, nextCatatan);
    } catch (e) {
      toast(e?.message || 'Gagal mengubah status nota fisik', 'error');
    } finally {
      setUpdatingNotaKode(null);
    }
  };

  const handleSaveDetailNotaFisik = async () => {
    if (!detailData || detailData.status === TX.VOID) return;
    const catatanClean = (detailNotaCatatan || '').trim();
    if (detailNotaStatus === NOTA_FISIK_STATUS.HILANG && !catatanClean) {
      toast('Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG', 'error');
      return;
    }
    setUpdatingNotaKode(detailData.kode);
    try {
      const updated = await updatePurchaseInvoiceNotaFisik(detailData.kode, {
        status: detailNotaStatus,
        catatan: catatanClean,
      });
      const finalStatus = updated?.nota_fisik_status || detailNotaStatus;
      const finalCatatan = updated?.nota_fisik_catatan ?? catatanClean;
      applyLocalNotaFisikUpdate(detailData.kode, finalStatus, finalCatatan);
      toast(`Status nota fisik ${detailData.kode} diperbarui menjadi ${finalStatus}`, 'success');
    } catch (e) {
      toast(e?.message || 'Gagal memperbarui status nota fisik', 'error');
    } finally {
      setUpdatingNotaKode(null);
    }
  };

  const openBatchSlipPreview = () => {
    setSlipInitialKodes('');
    setSlipPreviewOpen(true);
  };

  const openSingleSlipPreview = (kode) => {
    setSlipInitialKodes(kode);
    setSlipPreviewOpen(true);
  };

  const handleSlipNotaStatusChanged = (kode, newStatus, newCatatan) => {
    applyLocalNotaFisikUpdate(kode, newStatus, newCatatan);
  };

  const handleRegisterExport = async (kind) => {
    setExporting(kind);
    try {
      if (kind === 'pdf') await downloadPurchaseRegisterPdf(registerParams());
      else await downloadPurchaseRegisterExcel(registerParams());
    } catch (error) {
      toast(error?.message || 'Gagal mengekspor register pembelian', 'error');
    } finally {
      setExporting('');
    }
  };

  const handleVoucher = async () => {
    if (!detailData) return;
    setDocumentAction('print');
    try {
      await printPurchaseInvoiceVoucher(detailData.kode);
    } catch (error) {
      toast(error?.message || 'Gagal menghasilkan AP Voucher', 'error');
    } finally {
      setDocumentAction('');
    }
  };

  const loadBankStatements = async () => {
    try {
      const res = await getBankStatements({ status: 'STAGING' });
      const list = Array.isArray(res) ? res : (res?.data || []);
      const dbUnclaimed = list.filter((s) => s.arah === 'DB' && !s.ref_module && !s.ref_kode);
      setBankStatements(dbUnclaimed);
    } catch {
      setBankStatements([]);
    }
  };

  const openCreate = () => {
    setSelectedVendor(null);
    setHeaderExpanded(true);
    setForm({
      vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
      keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
      no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
      cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
      is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
    });
    setErrors([]);
    setCreateOpen(true);
    loadBankStatements();
    getTaxRates().then(res => setTaxRates(Array.isArray(res) ? res : (res.data || []))).catch(console.error);
    getProjects().then(res => setProjects(Array.isArray(res) ? res : (res.data || []))).catch(console.error);
    getRabProjects().then(res => setRabProjects(Array.isArray(res) ? res : (res?.data || []))).catch(() => {});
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
    getPaymentTerms().then(res => setPaymentTerms(Array.isArray(res) ? res : (res?.data || []))).catch(console.error);
    getPurchaseOrders().then(res => setPurchaseOrders(Array.isArray(res) ? res : (res?.data || []))).catch(console.error);
    getVendors({ limit: 100 }).then(res => {
      const all = Array.isArray(res) ? res : (res?.data || []);
      all.forEach(v => vendorMapRef.current.set(v.kode, v));
    }).catch(console.error);
  };

  const ensureRabComponentsForCc = useCallback(async (ccKode) => {
    if (!ccKode || rabProjects.length === 0) return;
    if (rabComponentsByCc[ccKode] !== undefined || rabFetchInFlightRef.current.has(ccKode)) return;
    rabFetchInFlightRef.current.add(ccKode);
    try {
      const comps = await getApprovedRabComponentsByCostCenter(ccKode, rabProjects);
      setRabComponentsByCc((prev) => ({ ...prev, [ccKode]: comps }));
    } finally {
      rabFetchInFlightRef.current.delete(ccKode);
    }
  }, [rabProjects, rabComponentsByCc]);

  useEffect(() => {
    if (createOpen && form.cost_center && rabProjects.length > 0 && rabComponentsByCc[form.cost_center] === undefined) {
      ensureRabComponentsForCc(form.cost_center);
    }
  }, [createOpen, form.cost_center, rabProjects, rabComponentsByCc, ensureRabComponentsForCc]);

  const handlePoSelect = async (poKode) => {
    if (!poKode) {
      setForm((p) => ({ ...p, po_kode: '' }));
      return;
    }
    setPoPrefillLoading(true);
    setForm((p) => ({ ...p, po_kode: poKode }));
    try {
      const poDetail = await getPurchaseOrder(poKode);
      const invRes = await getInventoryItems();
      const allInv = Array.isArray(invRes) ? invRes : (invRes?.data || []);
      const invMap = new Map(allInv.map((it) => [it.kode, it]));

      const mappedLines = (poDetail?.lines || []).map((l) => {
        const matchedItem = l.inv_item_kode ? invMap.get(l.inv_item_kode) : null;
        return {
          inv_item_kode: l.inv_item_kode || '',
          item_jenis: matchedItem?.jenis || '',
          deskripsi: l.keterangan || matchedItem?.nama || '',
          jumlah: l.qty != null ? String(l.qty) : '1',
          satuan: l.satuan || matchedItem?.satuan_terkecil || matchedItem?.satuan || '',
          harga_satuan: l.harga != null ? String(l.harga / 100) : '',
          diskon_tipe: 'nominal',
          diskon_nilai: '',
          nominal_diskon: 0,
          coa_kode: '',
          rab_komponen_kode: l.rab_komponen_kode || '',
          rab_ref_meta: l.rab_ref_meta || '',
        };
      });

      const nextCc = poDetail?.cost_center || '';
      const siteLoc = (nextCc && invEnabled)
        ? (locations.find((l) => l.jenis_lokasi === 'GUDANG_PROYEK' || l.nama?.toLowerCase().includes('site'))?.kode || locations[0]?.kode || '')
        : '';

      setForm((prev) => ({
        ...prev,
        po_kode: poKode,
        vendor_kode: poDetail?.vendor_kode || prev.vendor_kode,
        cost_center: nextCc || prev.cost_center,
        location_kode: nextCc ? siteLoc : prev.location_kode,
        keterangan: prev.keterangan || poDetail?.keterangan || '',
        lines: mappedLines.length ? mappedLines : prev.lines,
      }));

      if (poDetail?.vendor_kode) {
        const vObj = vendorMapRef.current.get(poDetail.vendor_kode);
        if (vObj) setSelectedVendor(vObj);
      }
      if (nextCc) {
        ensureRabComponentsForCc(nextCc);
      }
      toast(`Detail PO ${poKode} dimuat (${mappedLines.length} baris)`, 'info');
    } catch (e) {
      toast(e?.message || 'Gagal memuat detail PO', 'error');
    } finally {
      setPoPrefillLoading(false);
    }
  };

  const handleVendorChange = (vendorKode) => {
    const vObj = vendorMapRef.current.get(vendorKode) || null;
    setSelectedVendor(vObj);

    let newJatuhTempo = form.jatuh_tempo;
    if (vObj?.payment_term_kode) {
      const pt = paymentTerms.find((t) => t.kode === vObj.payment_term_kode);
      if (pt && form.tanggal) {
        newJatuhTempo = calculateDueDate(form.tanggal, pt.hari_jatuh_tempo);
      }
    } else if (form.tanggal && !form.jatuh_tempo) {
      newJatuhTempo = form.tanggal;
    }

    const isPkp = Boolean(vObj?.is_pkp);
    let newPpn = form.ppn_rate_kode;
    let newNoFaktur = form.no_faktur_pajak;
    if (!isPkp) {
      newPpn = '';
      newNoFaktur = '';
    } else if (!newPpn) {
      const defPpn = taxRates.find((t) => t.jenis === 'PPN');
      if (defPpn) newPpn = defPpn.kode;
    }

    let newWht = form.wht_rate_kode;
    if (vObj?.default_wht_jenis) {
      const matchedWht = taxRates.find(
        (t) => t.jenis === vObj.default_wht_jenis || t.kode === vObj.default_wht_jenis
      );
      if (matchedWht) newWht = matchedWht.kode;
    }

    setForm((p) => ({
      ...p,
      vendor_kode: vendorKode,
      jatuh_tempo: newJatuhTempo,
      ppn_rate_kode: newPpn,
      no_faktur_pajak: newNoFaktur,
      wht_rate_kode: newWht,
    }));
  };

  const handleTanggalChange = (newTanggal) => {
    let newJatuhTempo = form.jatuh_tempo;
    if (selectedVendor?.payment_term_kode) {
      const pt = paymentTerms.find((t) => t.kode === selectedVendor.payment_term_kode);
      if (pt && newTanggal) {
        newJatuhTempo = calculateDueDate(newTanggal, pt.hari_jatuh_tempo);
      }
    } else if (newJatuhTempo && newTanggal && newJatuhTempo < newTanggal) {
      newJatuhTempo = newTanggal;
    }
    setForm((p) => ({
      ...p,
      tanggal: newTanggal,
      jatuh_tempo: newJatuhTempo,
    }));
  };

  const setLine = (idx, field, val) =>
    setForm((prev) => ({
      ...prev,
      lines: prev.lines.map((l, i) => {
        if (i !== idx) return l;
        const updated = { ...l, [field]: val };
        if (field === 'jumlah' || field === 'harga_satuan') {
          updated.nominal_diskon = calcPurchaseLineAmounts(updated).nominalDiskon;
        }
        return updated;
      }),
    }));

  const isLastLineIncomplete = Boolean(
    !form.lines.length ||
    !form.lines[form.lines.length - 1]?.inv_item_kode ||
    !form.lines[form.lines.length - 1]?.jumlah ||
    parseFloat(form.lines[form.lines.length - 1]?.jumlah) <= 0 ||
    !form.lines[form.lines.length - 1]?.harga_satuan ||
    parseFloat(form.lines[form.lines.length - 1]?.harga_satuan) <= 0
  );

  const addLine = () => {
    if (!form.vendor_kode) {
      toast('Pilih Vendor pada formulir header terlebih dahulu.', 'error');
      return;
    }
    // Validasi baris terakhir sebelum mengizinkan penambahan baris baru
    const lastLine = form.lines[form.lines.length - 1];
    if (lastLine) {
      const missing = [];
      if (!lastLine.inv_item_kode) missing.push('Master Barang/Jasa');
      if (!lastLine.jumlah || parseFloat(lastLine.jumlah) <= 0) missing.push('Qty');
      if (!lastLine.harga_satuan || parseFloat(lastLine.harga_satuan) <= 0) missing.push('Harga Satuan');

      if (missing.length > 0) {
        toast(`Lengkapi baris saat ini terlebih dahulu sebelum menambah baris baru (Kurang: ${missing.join(', ')}).`, 'error');
        return;
      }
    }
    setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
  };
  const removeLine = (idx) => setForm((p) => {
    if (p.lines.length <= 1) return p;
    return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
  });

  const lineAmounts = form.lines.map(calcPurchaseLineAmounts);
  const totalBrutoSen = lineAmounts.reduce((s, x) => s + x.grossSen, 0);
  const totalDiskonSen = lineAmounts.reduce((s, x) => s + x.diskonSen, 0);
  const subtotalSen = lineAmounts.reduce((s, x) => s + x.netSen, 0);
  const totalBruto = totalBrutoSen / 100;
  const totalDiskon = totalDiskonSen / 100;
  const subtotal = subtotalSen / 100;

  const selectedPpn = taxRates.find((t) => t.kode === form.ppn_rate_kode) || null;
  const ppnSen = selectedPpn
    ? lineAmounts.reduce((acc, x) => acc + calcTaxBpSen(x.netSen / 100, selectedPpn.tarif_bp || 0), 0)
    : 0;
  const ppnNominal = ppnSen / 100;

  const selectedPb1 = taxRates.find((t) => t.kode === form.pb1_rate_kode) || null;
  const pb1Sen = selectedPb1
    ? lineAmounts.reduce((acc, x) => acc + calcTaxBpSen(x.netSen / 100, selectedPb1.tarif_bp || 0), 0)
    : 0;
  const pb1Nominal = pb1Sen / 100;

  const selectedWht = taxRates.find((t) => t.kode === form.wht_rate_kode) || null;
  const whtSen = selectedWht
    ? lineAmounts.reduce((acc, x) => acc + calcTaxBpSen(x.netSen / 100, selectedWht.tarif_bp || 0), 0)
    : 0;
  const whtNominal = whtSen / 100;

  const totalTagihan = (subtotalSen + ppnSen + pb1Sen - whtSen) / 100;

  // [SOLUSI-3] Objek mutasi bank yang sedang dipilih (untuk auto-populate & guard nominal)
  const selectedBs = bankStatements.find((bs) => bs.index_id === form.ref_bank_index) || null;
  const selectedBsNominal = selectedBs ? parseFloat(selectedBs.nominal || 0) : 0;
  const instantCashDiff = (form.is_instant_cash && selectedBs) ? (totalTagihan - selectedBsNominal) : 0;
  const isInstantCashValid = !form.is_instant_cash || (Boolean(form.ref_bank_index) && selectedBs && Math.abs(instantCashDiff) <= 0.005);

  const handleSave = async () => {
    const newErrors = [];
    if (!form.vendor_kode) newErrors.push('Informasi Dokumen: Vendor wajib dipilih');
    if (!form.tanggal) newErrors.push('Informasi Dokumen: Tanggal faktur wajib diisi');
    if (form.jatuh_tempo && form.tanggal && form.jatuh_tempo < form.tanggal) {
      newErrors.push('Informasi Dokumen: Tanggal jatuh tempo tidak boleh mendahului tanggal faktur');
    }
    if (form.ppn_rate_kode && selectedVendor && !selectedVendor.is_pkp) {
      newErrors.push('Pajak: Vendor berstatus Non-PKP tidak dapat dikenakan PPN');
    }
    if (form.is_instant_cash && !form.ref_bank_index) {
      newErrors.push('Informasi Pembayaran: Mutasi bank STAGING (arah DB) wajib dipilih untuk pembelian tunai langsung');
    }
    // [SOLUSI-3] Guard penyeimbang nominal: cegah selisih moneter siluman sebelum panggil API
    if (form.is_instant_cash && selectedBs) {
      const bsNominal = parseFloat(selectedBs.nominal || 0); // nominal dari API /api/bank/statements sudah dalam Rupiah (via from_sen)
      const cashTarget = totalTagihan;
      if (Math.abs(cashTarget - bsNominal) > 0.005) {
        /* [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN: const fmtRp = (v) => v.toLocaleString('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }); */
        const fmtRp = formatRp;
        newErrors.push(
          `Nominal: Total belanja setelah pajak (${fmtRp(cashTarget)}) harus persis sama dengan nominal mutasi bank yang diklaim (${fmtRp(bsNominal)})`
        );
      }
    }

    // BUG-002 fix: Validasi per-baris yang komprehensif
    for (let i = 0; i < form.lines.length; i++) {
      const l = form.lines[i];
      const missing = [];
      // Wajib pilih Master Item — pengisian bebas/ad-hoc dikunci total agar COA terkelola otomatis via kategori
      if (!l.inv_item_kode) missing.push('Master Item (Wajib pilih barang/jasa)');
      if (invEnabled && l.inv_item_kode && l.item_jenis !== 'JASA' && !form.location_kode && !form.cost_center) {
        if (!newErrors.includes('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik')) {
          newErrors.push('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik');
        }
      }
      if (!l.jumlah || parseFloat(l.jumlah) <= 0) missing.push('Qty (harus > 0)');
      if (!l.harga_satuan || parseFloat(l.harga_satuan) <= 0) missing.push('Harga Satuan (harus > 0)');

      const { grossSen, diskonSen, rawNilai } = calcPurchaseLineAmounts(l);
      const hasRawDiskon = l.diskon_nilai !== '' && l.diskon_nilai !== null && l.diskon_nilai !== undefined;
      const invalidPersen = l.diskon_tipe === 'persen' && hasRawDiskon && (Number.isNaN(rawNilai) || rawNilai < 0 || rawNilai >= 100);
      const invalidRaw = hasRawDiskon && (Number.isNaN(rawNilai) || rawNilai < 0);
      if (invalidRaw || invalidPersen || diskonSen < 0 || (grossSen > 0 && diskonSen >= grossSen)) {
        missing.push('Diskon baris tidak boleh negatif atau >= subtotal baris (neto harus > 0)');
      }

      if (missing.length > 0) {
        newErrors.push(`Rincian Item (Baris ke-${i + 1}): Kurang ${missing.join(', ')}`);
        break; // Hentikan pengecekan baris selanjutnya jika baris ini sudah salah, agar layar tidak penuh error.
      }
    }

    if (newErrors.length > 0) {
      setErrors(newErrors);
      toast('Terdapat data yang belum lengkap, mohon periksa form.', 'error');
      return;
    }

    setErrors([]);
    setSaving(true);
    try {
      const activeTaxes = [form.ppn_rate_kode, form.pb1_rate_kode, form.wht_rate_kode].filter(Boolean);
      const linesPayload = form.lines.map((l) => {
        // BUG-002 fix: Hitung nominal dengan guard NaN agar tidak ada zero-value lines lolos
        const qty = parseFloat(l.jumlah) || 0;
        const { grossSen, diskonSen } = calcPurchaseLineAmounts(l);
        const nominal = grossSen / 100;
        const nominal_diskon = diskonSen / 100;
        return {
          keterangan: l.deskripsi || '',          // UI 'deskripsi' → backend 'keterangan'
          nominal,                                   // Rupiah Decimal — backend to_sen() via Pydantic
          nominal_diskon,                            // Rupiah Decimal — SOP-P2P-02B-09
          coa_kode: '',                         // Otomatis diselesaikan oleh backend dari inv_categories.coa_hpp_kode
          taxes: activeTaxes,
          inv_item_kode: l.inv_item_kode,
          qty,
          satuan: l.satuan || '',
          lot_id: l.lot_id || null,
          rab_komponen_kode: form.cost_center ? (l.rab_komponen_kode || null) : null,
          rab_ref_meta: form.cost_center && l.rab_komponen_kode ? (l.rab_ref_meta || '') : '',
        };
      });

      if (form.is_instant_cash) {
        await createInstantCashPurchase({
          vendor_kode: form.vendor_kode,
          no_invoice: form.no_invoice || '',
          tanggal: form.tanggal,
          tanggal_jatuh: form.jatuh_tempo || form.tanggal,
          keterangan: form.keterangan || '',
          no_surat_jalan: form.no_surat_jalan || '',
          no_ref_eksternal: form.no_ref_eksternal || '',
          no_faktur_pajak: form.no_faktur_pajak || '',
          po_kode: form.po_kode || null,
          cost_center: form.cost_center || null,
          mata_uang_kode: 'IDR',
          kurs: String(form.kurs || '1.00'),
          location_kode: invEnabled ? (form.location_kode || null) : null,
          payment_method_kode: form.ref_bank_index ? 'TRANSFER' : (form.payment_method_kode || 'TRANSFER'),
          tanggal_bayar: form.tanggal_bayar || form.tanggal,
          ref_bank_index: form.ref_bank_index,
          lines: linesPayload,
        });
        toast('Pembelian tunai langsung berhasil dicatat dan mutasi bank diklaim', 'success');
      } else {
        await createPurchaseInvoice({
          vendor_kode: form.vendor_kode,
          no_invoice: form.no_invoice || '',
          tanggal: form.tanggal,
          tanggal_jatuh: form.jatuh_tempo || '',
          keterangan: form.keterangan || '',
          no_surat_jalan: form.no_surat_jalan || '',
          no_ref_eksternal: form.no_ref_eksternal || '',
          no_faktur_pajak: form.no_faktur_pajak || '',
          po_kode: form.po_kode || null,
          cost_center: form.cost_center || null,
          default_coa_kode: form.default_coa_kode || '',
          mata_uang_kode: 'IDR',
          kurs: String(form.kurs || '1.00'),
          location_kode: invEnabled ? (form.location_kode || null) : null,
          lines: linesPayload,
        });
        toast('Invoice pembelian berhasil dibuat', 'success');
      }
      setCreateOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan invoice', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleVoid = async (id) => {
    if (!window.confirm('Void invoice ini? Jurnal akan dibatalkan.')) return;
    setVoidLoading(id);
    try {
      await voidPurchaseInvoice(id);
      toast('Invoice berhasil di-void', 'success');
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
      key: 'kode', label: 'No. Faktur', width: '160px',
      render: (v, row) => (
        <button className="text-[var(--color-blue)] hover:underline font-medium text-left text-xs font-mono-num" onClick={() => openDetail(row.kode)}>{v}</button>
      ),
    },
    { key: 'vendor_nama', label: 'Vendor', render: (v, row) => v || row.vendor_kode || '-' },
    {
      key: 'total', label: 'Total', width: '140px',
      render: (v) => <span className="font-mono-num">{formatRp(v)}</span>,
    },
    {
      key: 'ppn', label: 'PPN', width: '115px',
      render: (v) => <span className="font-mono-num">{formatRp(v)}</span>,
    },
    {
      key: 'pb1', label: 'PB1', width: '115px',
      render: (v) => <span className="font-mono-num">{formatRp(v || 0)}</span>,
    },
    {
      key: 'pph', label: 'PPh', width: '115px',
      render: (v) => <span className="font-mono-num">{formatRp(v)}</span>,
    },
    {
      key: 'status', label: 'Status', width: '110px',
      render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[v] || STATUS_COLORS[TX.OUTSTANDING]}`}>{v || '-'}</span>,
    },
    {
      key: 'nota_fisik_status', label: 'Nota Fisik', width: '130px',
      render: (v, row) => {
        const isAda = (v === NOTA_FISIK_STATUS.ADA);
        const isHilang = (v === NOTA_FISIK_STATUS.HILANG);
        const isVoid = row.status === TX.VOID;
        if (isHilang) {
          return (
            <button
              type="button"
              onClick={() => openDetail(row.kode)}
              disabled={isVoid}
              className={`inline-flex items-center gap-1 py-1 px-2.5 rounded border border-[var(--color-red)] text-xs font-semibold transition-all ${NOTA_FISIK_COLORS[NOTA_FISIK_STATUS.HILANG]} ${isVoid ? 'opacity-40 cursor-not-allowed' : 'hover:opacity-90 cursor-pointer'}`}
              title={row.nota_fisik_catatan ? `Hilang: ${row.nota_fisik_catatan} (Klik untuk buka Detail)` : 'Nota fisik hilang (Klik untuk buka Detail)'}
            >
              <span>⚠ Hilang</span>
            </button>
          );
        }
        return (
          <label
            className={`inline-flex items-center gap-1.5 cursor-pointer select-none py-1 px-2.5 rounded border text-xs transition-all ${isAda
                ? 'bg-[var(--color-green-light)] border-[var(--color-green)] text-[var(--color-green-dark)] font-semibold shadow-xs'
                : 'bg-[var(--color-card)] border-[var(--color-border)] text-[var(--color-muted)] hover:border-[var(--color-primary)] hover:text-[var(--color-text)]'
              } ${isVoid ? 'opacity-40 cursor-not-allowed pointer-events-none' : ''}`}
            title={isAda ? 'Nota fisik sudah ada (klik untuk membatalkan)' : 'Centang jika nota fisik asli sudah diterima'}
          >
            <input
              type="checkbox"
              className="h-4 w-4 rounded border-[var(--color-border)] text-[var(--color-primary)] focus:ring-[var(--color-primary)] cursor-pointer"
              checked={isAda}
              disabled={isVoid || updatingNotaKode === row.kode}
              onChange={(e) => handleToggleRowNotaFisik(row.kode, e.target.checked, row.nota_fisik_catatan, v)}
            />
            <span>{isAda ? 'Ada' : 'Belum'}</span>
          </label>
        );
      },
    },
    {
      key: '_actions', label: '', width: '120px',
      render: (_, row) => (
        <div className="flex gap-1">
          <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
          {row.status === TX.OUTSTANDING && (
            <Button size="sm" variant="ghost" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}
              className="text-[var(--color-red)]">Void</Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Pembelian Barang & Jasa</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Input faktur pembelian dan logistik penerimaan — PUR-02</p>
        </div>
        <Button onClick={openCreate}>+ Pembelian Baru</Button>
      </div>

      <div className="p-3 rounded-xl bg-blue-50/80 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800/60 text-xs text-blue-900 dark:text-blue-200">
        <span className="font-semibold">Pengingat SOP Pembelian:</span> 1 faktur untuk 1 tujuan — jangan campur barang stok gudang dan beban langsung proyek dalam 1 faktur; bila ada bonus barang sejenis, gabungkan ke qty agar HPP rata-rata akurat.
      </div>

      {/* KPI */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { label: 'DPP', val: summary.dpp },
            { label: 'PPN Masukan', val: summary.ppn },
            { label: 'PPh Dipotong', val: summary.pph },
            { label: 'Total Tagihan', val: summary.total },
            { label: 'Jumlah Faktur', val: null, count: summary.invoice_count },
          ].map((k) => (
            <Card key={k.label} padding="sm">
              <div className="text-xs text-[var(--color-muted)]">{k.label}</div>
              <div className={`font-mono-num font-bold text-lg mt-0.5 ${k.highlight ? 'text-[var(--color-red)]' : ''}`}>
                {k.count != null ? k.count : formatRp(k.val)}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Card padding="sm">
        {/* Preset Toolbar untuk Mencegah Kebocoran Filter Tanggal (Anti-Ambient Filter Bleed) */}
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-[var(--color-border)]">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-[var(--color-muted)]">Mode Tampilan:</span>
            <button
              type="button"
              className={`px-3 py-1 text-xs rounded-md font-medium transition-colors ${startDate === monthStart() && !filterStatus
                  ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] font-bold border border-[var(--color-blue)] shadow-xs'
                  : 'bg-[var(--color-card)] text-[var(--color-text)] border border-[var(--color-border)] hover:bg-[var(--color-bg-hover)]'
                }`}
              onClick={() => {
                setFilterStatus('');
                setFilterNotaFisik('');
                setStartDate(monthStart());
                setEndDate(today());
              }}
            >
              📅 Bulan Berjalan
            </button>
            <button
              type="button"
              className={`px-3 py-1 text-xs rounded-md font-medium transition-colors ${filterStatus === TX.OUTSTANDING && startDate === '2020-01-01'
                  ? 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] font-bold border border-[var(--color-amber)] shadow-xs'
                  : 'bg-[var(--color-card)] text-[var(--color-text)] border border-[var(--color-border)] hover:bg-[var(--color-bg-hover)]'
                }`}
              onClick={() => {
                setFilterStatus(TX.OUTSTANDING);
                setFilterNotaFisik('');
                setStartDate('2020-01-01');
                setEndDate(today());
              }}
            >
              ⚡ Nota Outstanding
            </button>
            <button
              type="button"
              className="px-3 py-1 text-xs rounded-md font-medium bg-[var(--color-card)] text-[var(--color-text)] border border-[var(--color-border)] hover:bg-[var(--color-bg-hover)] transition-colors"
              onClick={() => {
                setFilterStatus('');
                setFilterNotaFisik('');
                setStartDate('2020-01-01');
                setEndDate(today());
              }}
            >
              Semua Periode
            </button>
          </div>
        </div>

        <div className="mb-3 grid grid-cols-1 items-end gap-3 md:grid-cols-[140px_140px_150px_160px_auto_auto_auto]">
          <label className="text-sm font-medium">
            Dari tanggal
            <input type="date" className={`${inputClass} mt-1.5`} value={startDate} onChange={(event) => setStartDate(event.target.value)} />
          </label>
          <label className="text-sm font-medium">
            Sampai tanggal
            <input type="date" className={`${inputClass} mt-1.5`} value={endDate} onChange={(event) => setEndDate(event.target.value)} />
          </label>
          <select className={`${inputClass} max-w-[150px]`} value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
            <option value="">Semua Status</option>
            <option value={TX.OUTSTANDING}>Outstanding</option>
            <option value={TX.PARTIAL}>Partial</option>
            <option value={TX.LUNAS}>Lunas</option>
            <option value={TX.VOID}>Void</option>
          </select>
          <select className={`${inputClass} max-w-[160px]`} value={filterNotaFisik} onChange={(e) => setFilterNotaFisik(e.target.value)}>
            <option value="">Semua Nota Fisik</option>
            <option value={NOTA_FISIK_STATUS.BELUM}>Nota Belum Ada</option>
            <option value={NOTA_FISIK_STATUS.ADA}>Nota Sudah Lengkap</option>
            <option value={NOTA_FISIK_STATUS.HILANG}>Nota Hilang</option>
          </select>
          <Button variant="secondary" size="sm" onClick={load}>Filter</Button>
          <Button variant="secondary" size="sm" onClick={openBatchSlipPreview}>📎 Cetak Slip Klip (A5)</Button>
          <Button variant="secondary" size="sm" onClick={() => handleRegisterExport('pdf')} loading={exporting === 'pdf'}>Unduh PDF</Button>
          <Button variant="secondary" size="sm" onClick={() => handleRegisterExport('excel')} loading={exporting === 'excel'}>Unduh Excel</Button>
        </div>
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada faktur pembelian." />
      </Card>

      {/* Detail Modal */}
      <Modal isOpen={detailOpen} onClose={() => { setDetailOpen(false); setDetailData(null); }} title="Detail Faktur Pembelian" size="lg"
        footer={
          detailData ? (
            <div className="flex w-full flex-wrap justify-end gap-2">
              <Button variant="secondary" size="sm" onClick={() => openSingleSlipPreview(detailData.kode)}>
                📎 Cetak Slip Klip (A5)
              </Button>
              <Button size="sm" onClick={() => { setSelectedVoucherData(detailData); setVoucherPreviewOpen(true); }}>
                📑 AP Voucher (A5)
              </Button>

              {detailData.status !== TX.VOID && (
                detailData.status === TX.OUTSTANDING ? (
                  <Button variant="danger" size="sm" onClick={() => handleVoid(detailData.kode)} loading={voidLoading === detailData?.kode}>
                    Void Faktur
                  </Button>
                ) : (
                  <span
                    className="text-xs text-[var(--color-muted)] flex items-center px-2.5 py-1 bg-[var(--color-bg)] rounded border border-[var(--color-border)]"
                    title="Faktur memiliki alokasi pembayaran. Batalkan voucher pembayaran terlebih dahulu di menu Pembayaran."
                  >
                    Faktur Terikat Pembayaran (Void Terkunci)
                  </span>
                )
              )}
            </div>
          ) : null
        }
      >
        {detailLoading ? (
          <div className="text-center py-8 text-[var(--color-muted)]">Memuat…</div>
        ) : detailData ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div><span className="text-[var(--color-muted)]">Vendor</span><div className="font-medium">{detailData.vendor_nama || detailData.vendor_kode}</div></div>
              <div><span className="text-[var(--color-muted)]">No. Faktur</span><div className="font-mono-num font-medium">{detailData.kode}</div></div>
              <div><span className="text-[var(--color-muted)]">Tanggal</span><div>{formatDate(detailData.tanggal)}</div></div>
              <div><span className="text-[var(--color-muted)]">Jatuh Tempo</span><div>{formatDate(detailData.tanggal_jatuh)}</div></div>
              <div><span className="text-[var(--color-muted)]">Status</span>
                <div><span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[detailData.status] || ''}`}>{detailData.status}</span></div>
              </div>
              <div className="col-span-2 p-2.5 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)] space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[var(--color-muted)]">Verifikasi Nota Fisik</span>
                  <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold ${NOTA_FISIK_COLORS[detailData.nota_fisik_status || NOTA_FISIK_STATUS.BELUM] || NOTA_FISIK_COLORS[NOTA_FISIK_STATUS.BELUM]}`}>
                    {detailData.nota_fisik_status || NOTA_FISIK_STATUS.BELUM}
                  </span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-start">
                  <div className="sm:col-span-4">
                    <select
                      className="w-full px-2.5 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded-md text-xs font-medium focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)]"
                      value={detailNotaStatus}
                      disabled={detailData.status === TX.VOID || updatingNotaKode === detailData.kode}
                      onChange={(e) => setDetailNotaStatus(e.target.value)}
                    >
                      <option value={NOTA_FISIK_STATUS.BELUM}>Belum Ada (BELUM)</option>
                      <option value={NOTA_FISIK_STATUS.ADA}>Sudah Lengkap (ADA)</option>
                      <option value={NOTA_FISIK_STATUS.HILANG}>Nota Hilang (HILANG)</option>
                    </select>
                  </div>
                  <div className="sm:col-span-5">
                    <textarea
                      rows={2}
                      className="w-full px-2.5 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)]"
                      value={detailNotaCatatan}
                      disabled={detailData.status === TX.VOID || updatingNotaKode === detailData.kode}
                      onChange={(e) => setDetailNotaCatatan(e.target.value)}
                      placeholder={detailNotaStatus === NOTA_FISIK_STATUS.HILANG ? 'Wajib isi kronologi kehilangan nota...' : 'Catatan verifikasi nota fisik (opsional)...'}
                    />
                    {detailNotaStatus === NOTA_FISIK_STATUS.HILANG && !detailNotaCatatan.trim() && (
                      <div className="text-[11px] text-[var(--color-red)] font-medium mt-0.5">
                        Catatan kronologi wajib diisi jika status dinyatakan HILANG.
                      </div>
                    )}
                  </div>
                  <div className="sm:col-span-3 flex justify-end">
                    <Button
                      size="sm"
                      onClick={handleSaveDetailNotaFisik}
                      loading={updatingNotaKode === detailData.kode}
                      disabled={
                        detailData.status === TX.VOID ||
                        updatingNotaKode === detailData.kode ||
                        (detailNotaStatus === NOTA_FISIK_STATUS.HILANG && !detailNotaCatatan.trim()) ||
                        (detailNotaStatus === (detailData.nota_fisik_status || NOTA_FISIK_STATUS.BELUM) &&
                          detailNotaCatatan.trim() === (detailData.nota_fisik_catatan || '').trim())
                      }
                    >
                      Simpan Status Nota
                    </Button>
                  </div>
                </div>
              </div>
              <div><span className="text-[var(--color-muted)]">Sisa Hutang</span><div className="font-mono-num font-bold text-[var(--color-red)]">{formatRp(detailData.sisa_hutang)}</div></div>
              {detailData.po_kode && (
                <div><span className="text-[var(--color-muted)]">Referensi PO</span><div className="font-mono-num font-medium">{detailData.po_kode}</div></div>
              )}
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase">
                  <tr>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item / Keterangan</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Qty</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Harga Sat.</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Subtotal</th>
                  </tr>
                </thead>
                <tbody>
                  {(detailData.lines || []).map((l, i) => {
                    const lQty = parseFloat(l.qty) || 1;
                    const lNominal = Number(l.nominal) || 0;
                    const lDiskon = Number(l.nominal_diskon) || 0;
                    const lHargaSatuan = lNominal / lQty;
                    return (
                      <tr key={i} className="border-b border-[var(--color-border)]">
                        <td className="px-3 py-2">
                          <div className="font-medium text-[var(--color-fg)]">{l.inv_item_kode || '(Non-Inventori)'}</div>
                          <div className="text-xs text-[var(--color-muted)]">{l.keterangan}</div>
                          {l.rab_komponen_kode && (
                            <span className="inline-flex items-center gap-1 mt-1 px-2 py-0.5 rounded text-[11px] font-mono bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
                              RAB: {l.rab_komponen_kode}{l.rab_ref_meta ? ` — ${l.rab_ref_meta}` : ''}
                            </span>
                          )}
                          {lDiskon > 0 && (
                            <div className="text-xs text-[var(--color-red)] font-mono-num">
                              Diskon: -{formatRp(lDiskon)} | Netto: {formatRp(lNominal - lDiskon)}
                            </div>
                          )}
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num">{l.qty || '-'} {l.satuan}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{formatRp(lHargaSatuan)}</td>
                        <td className="px-3 py-2 text-right font-mono-num font-medium">{formatRp(lNominal)}</td>
                      </tr>
                    );
                  })}
                </tbody>
                <tfoot className="font-semibold">
                  {Number(detailData.total_diskon || 0) > 0 && (
                    <>
                      <tr>
                        <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-muted)] font-normal">Total Harga Kotor</td>
                        <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-muted)] font-normal">
                          {formatRp(detailData.total_bruto ?? (Number(detailData.dpp_net ?? detailData.total_before_tax ?? 0) + Number(detailData.total_diskon || 0)))}
                        </td>
                      </tr>
                      <tr>
                        <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-red)] font-normal">Potongan Diskon</td>
                        <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-red)] font-normal">- {formatRp(detailData.total_diskon)}</td>
                      </tr>
                    </>
                  )}
                  <tr><td colSpan={3} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
                  {Number(detailData.ppn || 0) > 0 && (
                    <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-green-dark)]">+ PPN</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-green-dark)]">+{formatRp(detailData.ppn)}</td></tr>
                  )}
                  {Number(detailData.pb1 || 0) > 0 && (
                    <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-green-dark)]">+ PB1</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-green-dark)]">+{formatRp(detailData.pb1)}</td></tr>
                  )}
                  {Number(detailData.pph || 0) > 0 && (
                    <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-red)]">- Potongan PPh</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">-{formatRp(detailData.pph)}</td></tr>
                  )}
                  <tr><td colSpan={3} className="px-3 py-2 text-right">Total Tagihan</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
                </tfoot>
              </table>
            </div>

            {/* Riwayat Pembayaran & Pelunasan */}
            <div className="pt-2 border-t border-[var(--color-border)]">
              <div className="flex items-center justify-between mb-2">
                <h4 className="text-xs uppercase font-semibold text-[var(--color-muted)] tracking-wider">
                  Riwayat Pembayaran &amp; Pelunasan
                </h4>
                <span className="text-xs font-mono-num font-semibold text-[var(--color-green-dark)]">
                  Total Terbayar: {formatRp(detailData.total_paid || 0)}
                </span>
              </div>
              {detailData.payments && detailData.payments.length > 0 ? (
                <div className="overflow-x-auto border border-[var(--color-border)] rounded-md">
                  <table className="w-full text-xs">
                    <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] uppercase">
                      <tr>
                        <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">No. Voucher</th>
                        <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Tanggal</th>
                        <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Metode / Akun</th>
                        <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Alokasi Bayar</th>
                        <th className="px-3 py-2 border-b border-[var(--color-border)] text-center">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detailData.payments.map((p, idx) => (
                        <tr key={idx} className="border-b border-[var(--color-border)] last:border-b-0 hover:bg-[var(--color-bg-hover)]">
                          <td className="px-3 py-2">
                            <div className="font-mono-num font-medium text-[var(--color-fg)]">{p.kode}</div>
                            {p.no_ref_eksternal && <div className="text-[var(--color-muted)] text-[11px]">{p.no_ref_eksternal}</div>}
                          </td>
                          <td className="px-3 py-2 text-[var(--color-fg)]">{formatDate(p.tanggal)}</td>
                          <td className="px-3 py-2">
                            <div className="font-medium">{p.payment_method_kode}</div>
                            <div className="text-[var(--color-muted)] text-[11px]">{p.bank_account_kode || p.keterangan || '-'}</div>
                          </td>
                          <td className="px-3 py-2 text-right font-mono-num font-semibold text-[var(--color-green-dark)]">
                            {formatRp(p.nominal_alokasi)}
                          </td>
                          <td className="px-3 py-2 text-center">
                            <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-[var(--color-green-light)] text-[var(--color-green-dark)]">
                              {p.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="p-3 text-center text-xs text-[var(--color-muted)] bg-[var(--color-bg)] rounded-md border border-[var(--color-border)]">
                  Belum ada catatan pembayaran untuk faktur ini.
                </div>
              )}
            </div>
          </div>
        ) : null}
      </Modal>

      {/* Modal Pratinjau Slip Rekap Klip Nota A5 (Murni Layar & WYSIWYG) */}
      <SlipKlipPreviewModal
        isOpen={slipPreviewOpen}
        onClose={() => setSlipPreviewOpen(false)}
        initialStartKode={slipStartKode}
        initialEndKode={slipEndKode}
        initialKodes={slipInitialKodes}
        initialStartDate={startDate}
        initialEndDate={endDate}
        onNotaStatusChanged={handleSlipNotaStatusChanged}
      />

      {/* Modal Pratinjau AP Voucher Pembelian (A5 Landscape WYSIWYG) */}
      <PurchaseVoucherPreviewModal
        isOpen={voucherPreviewOpen}
        onClose={() => setVoucherPreviewOpen(false)}
        invoiceData={selectedVoucherData}
      />




      {/* Create Modal */}
      <Modal
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Pembelian Baru"
        size="full"
        fullHeight={true}
        closeOnBackdrop={false}
        loading={saving}
        footer={
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 w-full">
            {/* Ringkasan Finansial Tagihan */}
            <div className="flex flex-wrap items-center gap-3 sm:gap-4 bg-[var(--color-card)] px-4 py-2 rounded-xl border border-[var(--color-border)] shadow-xs text-xs">
              {totalDiskon > 0 && (
                <>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Bruto:</span>
                    <span className="font-mono-num font-medium text-[var(--color-muted)] text-sm">{formatRp(totalBruto)}</span>
                  </div>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-red)]">- Diskon:</span>
                    <span className="font-mono-num font-semibold text-[var(--color-red)] text-sm">-{formatRp(totalDiskon)}</span>
                  </div>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                </>
              )}
              <div className="flex items-baseline gap-1.5">
                <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Subtotal (DPP):</span>
                <span className="font-mono-num font-semibold text-[var(--color-fg)] text-sm">{formatRp(subtotal)}</span>
              </div>
              {ppnNominal > 0 && (
                <>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-green-dark)]">+ PPN Masukan:</span>
                    <span className="font-mono-num font-semibold text-[var(--color-green-dark)] text-sm">{formatRp(ppnNominal)}</span>
                  </div>
                </>
              )}
              {pb1Nominal > 0 && (
                <>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-green-dark)]">+ PB1:</span>
                    <span className="font-mono-num font-semibold text-[var(--color-green-dark)] text-sm">{formatRp(pb1Nominal)}</span>
                  </div>
                </>
              )}
              {whtNominal > 0 && (
                <>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-baseline gap-1.5">
                    <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-red)]">- Potongan PPh:</span>
                    <span className="font-mono-num font-semibold text-[var(--color-red)] text-sm">-{formatRp(whtNominal)}</span>
                  </div>
                </>
              )}
              <span className="text-[var(--color-border)] opacity-60">|</span>
              <div className="flex items-baseline gap-1.5">
                <span className="text-[11px] uppercase tracking-wider font-bold text-[var(--color-text)]">
                  {form.is_instant_cash ? 'Total Belanja (Tunai):' : 'Total Tagihan (Hutang AP):'}
                </span>
                <span className="font-mono-num font-bold text-base md:text-lg text-[var(--color-blue-dark)] dark:text-[var(--color-blue-light)]">{formatRp(totalTagihan)}</span>
              </div>
              {form.is_instant_cash && (
                <>
                  <span className="text-[var(--color-border)] opacity-60">|</span>
                  <div className="flex items-center gap-1.5">
                    {!form.ref_bank_index ? (
                      <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]">
                        Pilih Mutasi Bank
                      </span>
                    ) : Math.abs(instantCashDiff) <= 0.005 ? (
                      <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-green-light)] text-[var(--color-green-dark)] border border-[var(--color-green)]">
                        ✓ Klop dengan Mutasi ({formatRp(selectedBsNominal)})
                      </span>
                    ) : instantCashDiff < -0.005 ? (
                      <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)] font-mono-num">
                        Kurang {formatRp(Math.abs(instantCashDiff))} (Target: {formatRp(selectedBsNominal)})
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)] font-mono-num">
                        Lebih {formatRp(instantCashDiff)} (Target: {formatRp(selectedBsNominal)})
                      </span>
                    )}
                  </div>
                </>
              )}
            </div>
            {/* Tombol Aksi */}
            <div className="flex items-center justify-end gap-2 shrink-0">
              <Button variant="secondary" onClick={() => setCreateOpen(false)} disabled={saving}>Batal</Button>
              <Button
                id="btn-save-purchase-invoice"
                onClick={handleSave}
                loading={saving}
                disabled={saving || !form.vendor_kode || !isInstantCashValid || totalTagihan <= 0}
                title={
                  form.is_instant_cash && !isInstantCashValid
                    ? !form.ref_bank_index
                      ? 'Pilih mutasi bank STAGING terlebih dahulu'
                      : `Total belanja (${formatRp(totalTagihan)}) harus tepat sama dengan nominal mutasi bank (${formatRp(selectedBsNominal)})`
                    : ''
                }
                className="px-5 font-semibold"
              >
                Simpan &amp; Posting
              </Button>
            </div>
          </div>
        }
      >
        <div className="flex flex-col flex-1 min-h-0 gap-3">
          {errors.length > 0 && (
            <div className="shrink-0 p-3 bg-[var(--color-red-light)] border border-[color-mix(in_srgb,var(--color-error)_30%,transparent)] text-[var(--color-error)] rounded-lg text-sm">
              <div className="font-semibold mb-1 flex items-center gap-2">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                Tidak dapat menyimpan, harap lengkapi isian berikut:
              </div>
              <ul className="list-disc pl-7 space-y-0.5">
                {errors.map((err, i) => <li key={i}>{err}</li>)}
              </ul>
            </div>
          )}

          {/* PANEL ATAS: HEADER DOKUMEN & PENGADAAN (COLLAPSIBLE / RINGKAS) */}
          {!headerExpanded ? (
            /* STRIP HEADER TERSEMBUNYI (MODE FOKUS DETAIL ~36PX) */
            <div className="shrink-0 bg-[var(--color-bg)] px-3.5 py-2 rounded-xl border border-[var(--color-border)] shadow-xs flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="flex flex-wrap items-center gap-2 text-[var(--color-muted)] min-w-0 overflow-hidden">
                <span className="inline-flex items-center gap-1.5 font-semibold text-[var(--color-text)] shrink-0">
                  <span className="w-2 h-2 rounded-full bg-[var(--color-primary)]"></span>
                  {selectedVendor ? `Vendor: ${selectedVendor.nama || selectedVendor.kode}` : 'Vendor: [Belum dipilih]'}
                </span>
                {selectedVendor && (
                  <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-bold ${selectedVendor.is_pkp ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' : 'bg-[var(--color-bg-secondary)] text-[var(--color-muted)]'}`}>
                    {selectedVendor.is_pkp ? 'PKP' : 'NON-PKP'}
                  </span>
                )}
                <span>•</span>
                <span className="shrink-0">Tgl: <strong className="text-[var(--color-text)] font-mono-num">{form.tanggal || '-'}</strong></span>
                {form.jatuh_tempo && (
                  <>
                    <span>•</span>
                    <span className="shrink-0">Jatuh Tempo: <strong className="text-[var(--color-text)] font-mono-num">{form.jatuh_tempo}</strong></span>
                  </>
                )}
                {form.no_invoice && (
                  <>
                    <span>•</span>
                    <span className="shrink-0">No Inv: <strong className="text-[var(--color-text)]">{form.no_invoice}</strong></span>
                  </>
                )}
                {form.cost_center ? (
                  <>
                    <span>•</span>
                    <span className="shrink-0">Proyek: <strong className="text-[var(--color-emerald)]">{form.cost_center}</strong></span>
                  </>
                ) : invEnabled && form.location_kode ? (
                  <>
                    <span>•</span>
                    <span className="shrink-0">Gudang: <strong className="text-[var(--color-blue)]">{form.location_kode}</strong></span>
                  </>
                ) : null}
                {form.is_instant_cash && (
                  <>
                    <span>•</span>
                    <span className="shrink-0 font-semibold text-[var(--color-amber-dark)]">⚡ Tunai Langsung</span>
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
            /* FORM HEADER LENGKAP TATA LETAK 12-KOLOM PROPORSIONAL */
            <div className="shrink-0 bg-[var(--color-bg)] p-3.5 rounded-xl border border-[var(--color-border)] shadow-xs space-y-2.5">
              <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2">
                <div className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-[var(--color-primary)]"></span>
                  <h4 className="text-xs uppercase tracking-wider font-bold text-[var(--color-text)]">
                    Informasi Header &amp; Pengadaan
                  </h4>
                  <span className="text-[10px] text-[var(--color-muted)] hidden sm:inline">• Diisi 1x di awal faktur</span>
                </div>
                <button
                  type="button"
                  onClick={() => setHeaderExpanded(false)}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-md bg-[var(--color-card)] border border-[var(--color-border)] hover:bg-[var(--color-bg-hover)] text-[var(--color-text)] transition-colors"
                  title="Sembunyikan panel header agar layar fokus pada rincian item pengadaan"
                >
                  <svg className="w-3.5 h-3.5 text-[var(--color-muted)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                  </svg>
                  <span>Sembunyikan Header (Mode Fokus Detail)</span>
                </button>
              </div>

              {/* Grid 12-Kolom Ergonomis & Terstruktur */}
              <div className="space-y-3 text-xs">
                {/* BARIS 1: IDENTITAS REKANAN & TANGGAL TRANSAKSI (Bagian Penting yang Dilengkapi Dulu) */}
                <div className="grid grid-cols-12 gap-3">
                  <div className="col-span-12 md:col-span-6 lg:col-span-6">
                    <div className="flex items-center justify-between mb-0.5">
                      <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                        Vendor <span className="text-[var(--color-red)]">*</span>
                      </label>
                      {selectedVendor && (
                        <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${selectedVendor.is_pkp ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' : 'bg-[var(--color-bg-secondary)] text-[var(--color-muted)]'}`}>
                          {selectedVendor.is_pkp ? '✓ PKP' : 'NON-PKP'}
                        </span>
                      )}
                    </div>
                    <AsyncSearchableSelect
                      value={form.vendor_kode}
                      fetchOptions={fetchVendorOptions}
                      onChange={handleVendorChange}
                      placeholder="-- Ketik untuk Cari Vendor --"
                    />
                    {selectedVendor?.npwp && (
                      <span className="text-[10px] text-[var(--color-muted)] font-mono mt-0.5 block truncate">
                        NPWP: {selectedVendor.npwp}
                      </span>
                    )}
                  </div>

                  <div className="col-span-6 md:col-span-3 lg:col-span-3">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      Tanggal Faktur <span className="text-[var(--color-red)]">*</span>
                    </label>
                    <input
                      type="date"
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.tanggal}
                      onChange={(e) => handleTanggalChange(e.target.value)}
                    />
                  </div>

                  <div className="col-span-6 md:col-span-3 lg:col-span-3">
                    <div className="flex items-center justify-between mb-0.5">
                      <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                        Jatuh Tempo
                      </label>
                      {selectedVendor?.payment_term_kode && (
                        <span className="text-[10px] text-[var(--color-blue-dark)] dark:text-[var(--color-blue-light)] font-medium truncate">
                          {selectedVendor.payment_term_kode}
                        </span>
                      )}
                    </div>
                    <input
                      type="date"
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.jatuh_tempo}
                      min={form.tanggal}
                      onChange={(e) => setForm((p) => ({ ...p, jatuh_tempo: e.target.value }))}
                    />
                  </div>
                </div>

                {/* BARIS 2: DOKUMEN FISIK EKSTERNAL (Invoice, SJ, dan REF Mengikuti Kemudian - Sejajar Bertiga) */}
                <div className="grid grid-cols-12 gap-3">
                  <div className="col-span-12 sm:col-span-4 lg:col-span-4">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      No. Invoice Vendor
                    </label>
                    <input
                      type="text"
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.no_invoice}
                      placeholder="Contoh: INV/2026/001 (Opsional)"
                      onChange={(e) => setForm((p) => ({ ...p, no_invoice: e.target.value }))}
                    />
                  </div>

                  <div className="col-span-12 sm:col-span-4 lg:col-span-4">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      No. Surat Jalan (SJ)
                    </label>
                    <input
                      type="text"
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.no_surat_jalan}
                      placeholder="SJ Vendor..."
                      onChange={(e) => setForm((p) => ({ ...p, no_surat_jalan: e.target.value }))}
                    />
                  </div>

                  <div className="col-span-12 sm:col-span-4 lg:col-span-4">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      No. Ref Eksternal
                    </label>
                    <input
                      type="text"
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.no_ref_eksternal}
                      placeholder="Ref DO / Vendor..."
                      onChange={(e) => setForm((p) => ({ ...p, no_ref_eksternal: e.target.value }))}
                    />
                  </div>
                </div>

                {/* BARIS 3: ALOKASI TUJUAN PENGADAAN & PENGATURAN PO */}
                <div className="grid grid-cols-12 gap-3">
                  <div className="col-span-12 sm:col-span-6 lg:col-span-4">
                    <div className="flex items-center justify-between mb-0.5">
                      <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                        Proyek (Cost Center)
                      </label>
                      {form.cost_center && (
                        <button
                          type="button"
                          onClick={() => setForm((p) => ({
                            ...p,
                            cost_center: '',
                            location_kode: '',
                            lines: p.lines.map((l) => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' })),
                          }))}
                          className="text-[10px] text-[var(--color-red)] hover:underline font-semibold"
                        >
                          ✕ Batal Proyek
                        </button>
                      )}
                    </div>
                    <select
                      className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${invEnabled && form.location_kode && !form.cost_center ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
                      value={form.cost_center}
                      disabled={invEnabled && Boolean(form.location_kode && !form.cost_center)}
                      onChange={(e) => {
                        const pVal = e.target.value;
                        if (pVal) {
                          const siteLoc = invEnabled
                            ? (locations.find((l) => l.jenis_lokasi === 'GUDANG_PROYEK' || l.nama?.toLowerCase().includes('site'))?.kode || locations[0]?.kode || '')
                            : '';
                          setForm((p) => ({
                            ...p,
                            cost_center: pVal,
                            location_kode: siteLoc,
                            lines: p.lines.map((l) => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' })),
                          }));
                          ensureRabComponentsForCc(pVal);
                        } else {
                          setForm((p) => ({
                            ...p,
                            cost_center: '',
                            location_kode: '',
                            lines: p.lines.map((l) => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' })),
                          }));
                        }
                      }}
                    >
                      <option value="">{invEnabled ? '-- Bukan Pembelian Proyek (Stok Gudang) --' : '-- Bukan Pembelian Proyek (Operasional/Beban) --'}</option>
                      {projects.map((p) => <option key={p.kode} value={p.kode}>{p.kode} - {p.nama}</option>)}
                    </select>
                  </div>

                  {invEnabled && (
                    <div className="col-span-12 sm:col-span-6 lg:col-span-4">
                      <div className="flex items-center justify-between mb-0.5">
                        <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                          Gudang Penerima (Lokasi Fisik)
                        </label>
                        {form.location_kode && !form.cost_center && (
                          <button
                            type="button"
                            onClick={() => setForm((p) => ({ ...p, location_kode: '' }))}
                            className="text-[10px] text-[var(--color-red)] hover:underline font-semibold"
                          >
                            ✕ Batal Gudang
                          </button>
                        )}
                      </div>
                      <select
                        className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${form.cost_center ? 'opacity-60 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
                        value={form.location_kode}
                        disabled={Boolean(form.cost_center)}
                        onChange={(e) => {
                          const locVal = e.target.value;
                          setForm((p) => ({
                            ...p,
                            location_kode: locVal,
                            cost_center: locVal ? '' : p.cost_center,
                            lines: locVal
                              ? p.lines.map((l) => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' }))
                              : p.lines,
                          }));
                        }}
                      >
                        <option value="">-- Pilih Gudang Fisik (Workshop / Pusat) --</option>
                        {locations
                          .filter((loc) => !form.cost_center ? loc.jenis_lokasi !== 'GUDANG_PROYEK' : true)
                          .map((loc) => <option key={loc.kode} value={loc.kode}>{loc.kode} - {loc.nama}</option>)}
                      </select>
                    </div>
                  )}

                  <div className="col-span-12 sm:col-span-8 lg:col-span-3">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      Tautan Purchase Order (PO)
                    </label>
                    <select
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.po_kode}
                      disabled={poPrefillLoading}
                      onChange={(e) => handlePoSelect(e.target.value)}
                    >
                      <option value="">{poPrefillLoading ? 'Memuat detail PO...' : '-- Tanpa PO (Langsung) --'}</option>
                      {purchaseOrders
                        .filter((po) => !['VOID', 'CLOSED'].includes(String(po.status || '').toUpperCase()) && (!form.vendor_kode || po.vendor_kode === form.vendor_kode))
                        .map((po) => (
                          <option key={po.kode} value={po.kode}>
                            {po.kode} - {po.vendor_nama || po.vendor_kode} ({po.status})
                          </option>
                        ))}
                    </select>
                  </div>

                  <div className="col-span-12 sm:col-span-4 lg:col-span-1">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      Kurs (IDR)
                    </label>
                    <input
                      type="text"
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.kurs || '1.00'}
                      onChange={(e) => setForm((p) => ({ ...p, kurs: e.target.value }))}
                      placeholder="1.00"
                    />
                  </div>
                </div>

                {/* BARIS 4: PERPAJAKAN (Flat & Natural - Bagian yang Default Tertutup Tetap Tenang Sesuai State) */}
                <div className="grid grid-cols-12 gap-3">
                  <div className="col-span-12 sm:col-span-6 lg:col-span-3">
                    <div className="flex items-center justify-between mb-0.5">
                      <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                        PPN Masukan
                      </label>
                      {selectedVendor && !selectedVendor.is_pkp && (
                        <span className="text-[10px] text-[var(--color-muted)]">Non-PKP</span>
                      )}
                    </div>
                    <select
                      className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${selectedVendor && !selectedVendor.is_pkp ? 'opacity-60 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
                      value={form.ppn_rate_kode}
                      disabled={Boolean(selectedVendor && !selectedVendor.is_pkp)}
                      onChange={(e) => {
                        const newPpn = e.target.value;
                        setForm((p) => ({
                          ...p,
                          ppn_rate_kode: newPpn,
                          no_faktur_pajak: !newPpn ? '' : p.no_faktur_pajak,
                        }));
                      }}
                    >
                      <option value="">-- Tanpa PPN --</option>
                      {taxRates
                        .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
                        .map((t) => (
                          <option key={t.kode} value={t.kode}>
                            {t.nama} ({t.tarif_bp / 100}%)
                          </option>
                        ))}
                    </select>
                  </div>

                  <div className="col-span-12 sm:col-span-6 lg:col-span-3">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      No. Faktur Pajak
                    </label>
                    <input
                      type="text"
                      disabled={!Boolean(selectedVendor?.is_pkp && form.ppn_rate_kode)}
                      className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] font-mono ${!Boolean(selectedVendor?.is_pkp && form.ppn_rate_kode) ? 'opacity-60 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
                      value={form.no_faktur_pajak}
                      onChange={(e) => setForm((p) => ({ ...p, no_faktur_pajak: e.target.value }))}
                      placeholder={
                        !selectedVendor
                          ? 'Pilih Vendor PKP'
                          : !selectedVendor.is_pkp
                            ? 'Vendor Non-PKP'
                            : !form.ppn_rate_kode
                              ? 'Pilih PPN dahulu'
                              : '010.000-26.00000001'
                      }
                    />
                  </div>

                  <div className="col-span-12 sm:col-span-6 lg:col-span-3">
                    <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                      Pajak Daerah (PB1)
                    </label>
                    <select
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.pb1_rate_kode}
                      onChange={(e) => setForm((p) => ({ ...p, pb1_rate_kode: e.target.value }))}
                    >
                      <option value="">-- Tanpa PB1 --</option>
                      {taxRates
                        .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
                        .map((t) => (
                          <option key={t.kode} value={t.kode}>
                            {t.nama} ({t.tarif_bp / 100}%)
                          </option>
                        ))}
                    </select>
                  </div>

                  <div className="col-span-12 sm:col-span-6 lg:col-span-3">
                    <div className="flex items-center justify-between mb-0.5">
                      <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                        Pemotongan PPh
                      </label>
                      {selectedVendor?.default_wht_jenis && (
                        <span className="text-[10px] text-[var(--color-blue-dark)] truncate">
                          Def: {selectedVendor.default_wht_jenis}
                        </span>
                      )}
                    </div>
                    <select
                      className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                      value={form.wht_rate_kode}
                      onChange={(e) => setForm((p) => ({ ...p, wht_rate_kode: e.target.value }))}
                    >
                      <option value="">-- Tanpa PPh --</option>
                      {taxRates
                        .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
                        .map((t) => (
                          <option key={t.kode} value={t.kode}>
                            {t.nama} ({t.tarif_bp / 100}%)
                          </option>
                        ))}
                    </select>
                  </div>
                </div>

                {/* BARIS 5: KETERANGAN PENGADAAN */}
                <div>
                  <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
                    Keterangan Pengadaan
                  </label>
                  <input
                    type="text"
                    className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                    value={form.keterangan}
                    placeholder="Uraian atau catatan pengadaan faktur ini..."
                    onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))}
                  />
                </div>
              </div>

              {/* OPSI KHUSUS: PEMBELIAN TUNAI LANGSUNG (INSTANT CASH) */}
              <div className="pt-2 border-t border-[var(--color-border)] flex flex-wrap items-center justify-between gap-3">
                <label className="inline-flex items-center gap-2 cursor-pointer text-xs font-semibold text-[var(--color-fg)]">
                  <input
                    type="checkbox"
                    id="instant-cash-checkbox"
                    checked={form.is_instant_cash}
                    onChange={(e) => setForm((p) => ({ ...p, is_instant_cash: e.target.checked }))}
                    className="rounded text-[var(--color-blue-dark)] focus:ring-[var(--color-blue-light)]"
                  />
                  <span>Pembelian Tunai Langsung (Instant Cash - Klaim Mutasi Bank)</span>
                </label>
                {form.is_instant_cash && (
                  <span className="text-[11px] text-[var(--color-amber-dark)] font-medium">
                    ⚡ Total tagihan harus pas dengan nominal mutasi bank yang diklaim
                  </span>
                )}
              </div>

              {form.is_instant_cash && (
                <div className="p-3 bg-[var(--color-bg-hover)] rounded-xl border border-[var(--color-border)] space-y-2">
                  <div className="grid grid-cols-12 gap-3 items-center">
                    <div className="col-span-12 md:col-span-7">
                      <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1" htmlFor="instant-cash-bank-picker">
                        Mutasi Bank STAGING (Arah Keluar / DB) *
                      </label>
                      <select
                        id="instant-cash-bank-picker"
                        className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] font-mono-num"
                        value={form.ref_bank_index}
                        onChange={(e) => {
                          const idx = e.target.value;
                          const picked = bankStatements.find((bs) => bs.index_id === idx) || null;
                          setForm((p) => ({
                            ...p,
                            ref_bank_index: idx,
                            ...(picked ? { tanggal: picked.tanggal, tanggal_bayar: picked.tanggal } : {}),
                          }));
                        }}
                      >
                        <option value="">-- Pilih Mutasi Bank STAGING --</option>
                        {bankStatements.map((bs) => (
                          <option key={bs.index_id} value={bs.index_id}>
                            {bs.tanggal} - {bs.keterangan || 'Mutasi'} - {formatRp(bs.nominal || 0)} ({bs.index_id})
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="col-span-12 md:col-span-5">
                      {selectedBs ? (
                        <div className={`p-2 rounded-lg border text-xs font-medium transition-colors ${Math.abs(instantCashDiff) <= 0.005 ? 'bg-[var(--color-green-light)] border-[var(--color-green)] text-[var(--color-green-dark)]' : 'bg-[var(--color-amber-light)] border-[var(--color-amber)] text-[var(--color-amber-dark)]'}`}>
                          <div className="flex items-center justify-between">
                            <span>Target Klaim: <strong className="font-mono-num">{formatRp(selectedBsNominal)}</strong></span>
                            {Math.abs(instantCashDiff) <= 0.005 ? (
                              <span className="font-bold text-[var(--color-green-dark)]">✓ Pas &amp; Klop</span>
                            ) : (
                              <span className="font-bold text-[var(--color-red)] font-mono-num">
                                {instantCashDiff < 0 ? `Kurang ${formatRp(Math.abs(instantCashDiff))}` : `Lebih ${formatRp(instantCashDiff)}`}
                              </span>
                            )}
                          </div>
                          <span className="block text-[10px] opacity-80 mt-0.5">
                            Tgl Mutasi: {selectedBs.tanggal} • {Math.abs(instantCashDiff) <= 0.005 ? 'Total belanja seimbang, tombol Simpan aktif' : 'Total belanja harus sama persis dengan mutasi bank agar dapat disimpan'}
                          </span>
                        </div>
                      ) : (
                        <p className="text-[11px] text-[var(--color-muted)]">
                          Pilih mutasi bank di sebelah kiri untuk mengunci tanggal dan nominal.
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* PANEL BAWAH: RINCIAN BARIS ITEM PENGADAAN (PRIORITAS PENUH / TINGGI MAKSIMAL) */}
          <div className="flex flex-col flex-1 min-h-0 bg-[var(--color-bg)] rounded-xl border border-[var(--color-border)] p-3 shadow-sm">
            <div className="flex items-center justify-between mb-2 shrink-0">
              <div className="flex items-center gap-2">
                <h4 className="text-xs uppercase tracking-wider font-bold text-[var(--color-text)]">
                  Rincian Barang &amp; Jasa
                </h4>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-[var(--color-card)] border border-[var(--color-border)] font-mono-num font-semibold text-[var(--color-muted)]">
                  {form.lines.length} Baris
                </span>
                {headerExpanded && (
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
                  Tip: Tekan <kbd className="px-1.5 py-0.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded text-[10px] font-mono font-medium">Tab</kbd> di harga satuan baris terakhir untuk baris baru
                </span>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={addLine}
                  disabled={!form.vendor_kode || isLastLineIncomplete}
                  title={!form.vendor_kode ? 'Pilih Vendor pada formulir header terlebih dahulu' : isLastLineIncomplete ? 'Lengkapi baris saat ini terlebih dahulu' : 'Tambah baris item'}
                >
                  + Baris Item
                </Button>
              </div>
            </div>

            {!form.vendor_kode ? (
              <div className="flex-1 min-h-[220px] flex flex-col items-center justify-center p-8 text-center bg-[var(--color-card)] rounded-lg border border-dashed border-[var(--color-border)]">
                <div className="w-12 h-12 rounded-full bg-[var(--color-amber-light)] text-[var(--color-amber)] flex items-center justify-center text-xl mb-3 shadow-xs">
                  🔒
                </div>
                <h4 className="text-sm font-bold text-[var(--color-text)] mb-1">
                  Pilih Vendor Terlebih Dahulu
                </h4>
                <p className="text-xs text-[var(--color-muted)] max-w-md leading-relaxed">
                  Rincian barang, jasa, dan biaya pengadaan terkunci hingga data Vendor ditentukan pada formulir header di atas.
                </p>
              </div>
            ) : (
              <div className="flex-1 min-h-0 overflow-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] custom-scrollbar">
                {(() => {
                  const rabOptions = form.cost_center ? (rabComponentsByCc[form.cost_center] || []) : [];
                  const showRabCol = Boolean(form.cost_center && rabOptions.length > 0);
                  return (
                <table className="w-full text-left border-collapse whitespace-nowrap">
                  <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] border-b border-[var(--color-border)] shadow-xs">
                    <tr>
                      <th className="px-2 py-2.5 w-10 text-center font-mono-num">No</th>
                      <th className="px-2.5 py-2.5" style={{ minWidth: 215, width: '23%' }}>Master Barang / Jasa</th>
                      <th className="px-2 py-2.5" style={{ minWidth: 115, width: 120 }}>Pembebanan Akun</th>
                      {showRabCol && (
                        <th className="px-2 py-2.5" style={{ minWidth: 185 }}>Komponen RAB (Opsional)</th>
                      )}
                      <th className="px-2 py-2.5" style={{ minWidth: 140 }}>Keterangan / Uraian</th>
                      <th className="px-2 py-2.5 w-20 text-right" style={{ minWidth: 80 }}>Qty</th>
                      <th className="px-2 py-2.5 w-16 text-center" style={{ minWidth: 65 }}>Satuan</th>
                      <th className="px-2 py-2.5 w-32 text-right" style={{ minWidth: 120 }}>Harga Satuan</th>
                      <th className="px-2 py-2.5 w-36 text-right" style={{ minWidth: 145 }}>Diskon</th>
                      <th className="px-2.5 py-2.5 w-32 text-right" style={{ minWidth: 125 }}>Subtotal</th>
                      <th className="px-2 py-2.5 w-10 text-center"></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--color-border)] text-xs">
                    {form.lines.map((line, idx) => {
                      const { grossSen, diskonSen, netSen } = lineAmounts[idx] || calcPurchaseLineAmounts(line);
                      return (
                      <tr key={idx} className="group hover:bg-[var(--color-bg-hover)] transition-colors">
                        <td className="px-2 py-2 text-center text-[var(--color-muted)] font-mono-num">{idx + 1}</td>
                        <td className="px-2 py-2">
                          <AsyncSearchableSelect
                            value={line.inv_item_kode || ''}
                            fetchOptions={fetchItemOptions}
                            onChange={(val) => {
                              setLine(idx, 'inv_item_kode', val);
                              setLine(idx, 'coa_kode', '');
                              getInventoryItems().then(data => {
                                const all = Array.isArray(data) ? data : (data.data || []);
                                const it = all.find(x => x.kode === val);
                                if (it) {
                                  setLine(idx, 'deskripsi', it.nama);
                                  setLine(idx, 'satuan', it.satuan_terkecil || it.satuan || '');
                                  setLine(idx, 'item_jenis', it.jenis || '');
                                } else {
                                  setLine(idx, 'item_jenis', '');
                                }
                              });
                            }}
                            placeholder="-- Ketik untuk Cari Item --"
                          />
                        </td>
                        <td className="px-2 py-2">
                          <span className="inline-flex items-center px-2 py-1 rounded text-[11px] font-medium text-[var(--color-muted)] bg-[var(--color-bg-secondary)] border border-[var(--color-border)] whitespace-nowrap">
                            {line.inv_item_kode ? 'Otomatis (Kategori)' : 'Pilih Master Item'}
                          </span>
                        </td>
                        {showRabCol && (
                          <td className="px-2 py-2">
                            <select
                              className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                              value={line.rab_komponen_kode || ''}
                              onChange={(e) => {
                                const val = e.target.value;
                                const rk = rabOptions.find((item) => item.kode === val);
                                setForm((prev) => ({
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
                              title="Komponen RAB APPROVED (opsional)"
                            >
                              <option value="">-- Tanpa Tautan RAB --</option>
                              {rabOptions.map((rk) => (
                                <option key={rk.kode} value={rk.kode}>
                                  {rk.kode} — {rk.uraian} ({rk.tipe})
                                </option>
                              ))}
                            </select>
                          </td>
                        )}
                        <td className="px-2 py-2">
                          <input
                            type="text"
                            className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                            value={line.deskripsi}
                            onChange={(e) => setLine(idx, 'deskripsi', e.target.value)}
                            placeholder="Catatan / spesifikasi..."
                          />
                        </td>
                        <td className="px-2 py-2">
                          <CurrencyInput
                            allowDecimal={true}
                            min="0"
                            step="any"
                            className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                            value={line.jumlah}
                            onChange={(e) => setLine(idx, 'jumlah', e.target.value)}
                            placeholder="0"
                          />
                        </td>
                        <td className="px-2 py-2">
                          <input
                            type="text"
                            className="w-full px-1.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs text-center focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                            value={line.satuan || ''}
                            onChange={(e) => setLine(idx, 'satuan', e.target.value)}
                            placeholder="-"
                          />
                        </td>
                        <td className="px-2 py-2">
                          <CurrencyInput
                            min="0"
                            step="any"
                            className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
                            value={line.harga_satuan}
                            placeholder="0"
                            onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
                                if (!line.inv_item_kode || !line.jumlah || parseFloat(line.jumlah) <= 0 || !line.harga_satuan || parseFloat(line.harga_satuan) <= 0) {
                                  return;
                                }
                                e.preventDefault();
                                addLine();
                              }
                            }}
                          />
                        </td>
                        <td className="px-2 py-2">
                          <div className="flex items-center rounded-md border border-[var(--color-border)] bg-[var(--color-bg)] focus-within:ring-1 focus-within:ring-[var(--color-blue-light)]">
                            <input
                              type="number"
                              min="0"
                              max={line.diskon_tipe === 'persen' ? 100 : undefined}
                              step="any"
                              className="w-full min-w-0 px-2 py-1.5 text-xs text-right font-mono-num bg-transparent border-none focus:outline-none"
                              value={line.diskon_nilai ?? ''}
                              placeholder="0"
                              onChange={(e) => {
                                const val = e.target.value;
                                setForm((prev) => ({
                                  ...prev,
                                  lines: prev.lines.map((l, i) => {
                                    if (i !== idx) return l;
                                    const updated = { ...l, diskon_nilai: val };
                                    updated.nominal_diskon = calcPurchaseLineAmounts(updated).nominalDiskon;
                                    return updated;
                                  }),
                                }));
                              }}
                            />
                            <button
                              type="button"
                              title={`Mode Diskon: ${line.diskon_tipe === 'persen' ? 'Persen (%)' : 'Nominal (Rp)'}. Klik untuk beralih.`}
                              className="px-2 py-1.5 text-[11px] font-bold text-[var(--color-muted)] hover:text-[var(--color-text)] border-l border-[var(--color-border)] bg-[var(--color-card)] hover:bg-[var(--color-bg-hover)] transition-colors shrink-0 rounded-r-md"
                              onClick={() => {
                                const newType = line.diskon_tipe === 'persen' ? 'nominal' : 'persen';
                                const curCalc = calcPurchaseLineAmounts(line);
                                let newDisplayVal = '';
                                if (newType === 'persen') {
                                  newDisplayVal = (curCalc.grossSen > 0 && curCalc.diskonSen > 0)
                                    ? Number(((curCalc.diskonSen / curCalc.grossSen) * 100).toFixed(2)).toString()
                                    : '';
                                } else {
                                  newDisplayVal = curCalc.diskonSen > 0 ? String(curCalc.diskonSen / 100) : '';
                                }
                                setForm((prev) => ({
                                  ...prev,
                                  lines: prev.lines.map((l, i) => {
                                    if (i !== idx) return l;
                                    const updated = { ...l, diskon_tipe: newType, diskon_nilai: newDisplayVal };
                                    updated.nominal_diskon = calcPurchaseLineAmounts(updated).nominalDiskon;
                                    return updated;
                                  }),
                                }));
                              }}
                            >
                              {line.diskon_tipe === 'persen' ? '%' : 'Rp'}
                            </button>
                          </div>
                          {diskonSen > 0 && line.diskon_tipe === 'persen' && (
                            <div className="text-[10px] text-right font-mono-num text-[var(--color-red)] mt-0.5">
                              -{formatRp(diskonSen / 100)}
                            </div>
                          )}
                        </td>
                        <td className="px-2.5 py-2 text-right font-mono-num font-bold text-xs text-[var(--color-fg)]">
                          {diskonSen > 0 && (
                            <div className="text-[10px] font-normal text-[var(--color-muted)] line-through">
                              {formatRp(grossSen / 100)}
                            </div>
                          )}
                          <div>{formatRp(netSen / 100)}</div>
                        </td>
                        <td className="px-2 py-2 text-center">
                          <button
                            type="button"
                            className="p-1 rounded text-[var(--color-muted)] hover:text-[var(--color-red)] hover:bg-[var(--color-red-light)] transition-colors"
                            onClick={() => removeLine(idx)}
                            title="Hapus Baris"
                          >
                            ✕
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
            )}
          </div>
        </div>
      </Modal>
    </div>
  );
}
