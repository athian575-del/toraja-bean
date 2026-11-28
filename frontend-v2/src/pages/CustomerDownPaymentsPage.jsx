import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
// frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
// WS-4 UI (2026-09-07): Uang Muka Pelanggan (Customer Down Payment).
// Siklus: Terima (Fase 1) → Alokasi ke Faktur (Fase 2) → Void/Resolusi (Fase 3)
//         + Kwitansi preview/cetak (customer_dp_print_api.py).
// Prinsip akuntansi: uang muka = LIABILITAS saat diterima (bukan pendapatan);
// pendapatan diakui saat faktur/milestone terbit — ditangani backend (PSAK 72).
import { useState, useEffect, useCallback } from 'react';
import { Card, DataTable, Button, Modal, CurrencyInput } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { listDownPayments, getDownPayment, createDownPayment, postDownPayment, applyDownPayment, voidDownPayment, resolveDownPayment, previewDPReceipt, printDPReceipt } from '../api/customer_dp';
import { getCustomers } from '../api/partner';
import { getSalesInvoices } from '../api/purchase';
import { listContractorBillings } from '../api/contractor_billing';
import { getPaymentMethods, getSettings } from '../api/settings';
import { getBankAccounts } from '../api/bank';
import { TX } from '../api/enums';
import VoidReasonModal from '../components/VoidReasonModal';

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

const DP_STATUS_COLORS = {
  WAITING_PAYMENT: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
  OPEN: 'bg-[var(--color-blue-light)] text-[var(--color-blue)]',
  APPLIED: 'bg-[var(--color-green-light)] text-[var(--color-green)]',
  NEEDS_RESOLUTION: 'bg-[var(--color-amber-light)] text-[var(--color-amber)]',
  RESOLVED: 'bg-[var(--color-muted)] text-[var(--color-text)]',
  VOID: 'bg-[var(--color-red-light)] text-[var(--color-red)]',
};

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (v) =>
 *   new Intl.NumberFormat('id-ID', {
 *     style: 'currency',
 *     currency: 'IDR',
 *     minimumFractionDigits: 0,
 *     maximumFractionDigits: 2,
 *   }).format(Number(v) || 0);
 * ============================================================================== */
/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (v) => (v ? String(v).slice(0, 10).split('-').reverse().join('/') : '-');
 * ============================================================================== */
const today = () => getLocalDateStr();

const emptyForm = () => ({
  customer_kode: '', tanggal: today(), payment_method_kode: '', bank_account_kode: '',
  potongan_pph: '', pph_jenis: '', no_bukti_potong: '',
  nominal_total: '', dpp: '', keterangan: '', no_ref_eksternal: '', is_draft: false,
});

export default function CustomerDownPaymentsPage() {
  const { toast } = useToast();

  const [rows, setRows]         = useState([]);
  const [loading, setLoading]   = useState(true);
  const [statusFilter, setStatusFilter] = useState('');

  const [customers, setCustomers]         = useState([]);
  const [paymentMethods, setPaymentMethods] = useState([]);
  const [bankAccounts, setBankAccounts]     = useState([]);
  const [settings, setSettings]             = useState({});

  const [createOpen, setCreateOpen]   = useState(false);
  const [saving, setSaving]           = useState(false);
  const [form, setForm]               = useState(emptyForm());

  const [detail, setDetail]           = useState(null);        // objek DP dari getDownPayment
  const [detailLoading, setDetailLoading] = useState(false);
  const [allocOpen, setAllocOpen]     = useState(false);
  const [invOptions, setInvOptions]   = useState([]);
  const [invLoading, setInvLoading]   = useState(false);
  const [allocForm, setAllocForm]     = useState({ invoice_kode: '', nominal_alokasi: '', tanggal: '' });
  const [allocSaving, setAllocSaving] = useState(false);
  const [voidLoading, setVoidLoading] = useState(null);
  const [voidModalTarget, setVoidModalTarget] = useState(null);
  const [voidReason, setVoidReason] = useState('');
  const [receiptLoading, setReceiptLoading] = useState('');

  const [resolveOpen, setResolveOpen] = useState(false);
  const [resolveForm, setResolveForm] = useState({
    action: 'REFUND',
    metode_pembayaran: 'TRANSFER',
    tanggal: '',
    keterangan: '',
    bank_account_kode: '',
  });
  const [resolveSaving, setResolveSaving] = useState(false);

  const [postOpen, setPostOpen] = useState(false);
  const [postItem, setPostItem] = useState(null);
  const [postForm, setPostForm] = useState({
    tanggal: today(),
    payment_method_kode: 'TRANSFER',
    bank_account_kode: '',
    no_ref_eksternal: '',
    pph_jenis: '',
    potongan_pph: '',
    no_bukti_potong: '',
  });
  const [postSaving, setPostSaving] = useState(false);

  const openPost = (row) => {
    setPostItem(row);
    let initialPphJenis = '';
    let initialPotonganPph = '';
    let initialNoBuktiPotong = '';
    if (row.link_02) {
      try {
        const meta = JSON.parse(row.link_02);
        if (meta.pph_jenis) initialPphJenis = meta.pph_jenis;
        if (meta.potongan_pph_sen) initialPotonganPph = String(meta.potongan_pph_sen / 100);
        if (meta.no_bukti_potong) initialNoBuktiPotong = meta.no_bukti_potong;
      } catch {
        // Abaikan metadata link_02 jika bukan format JSON
      }
    }
    setPostForm({
      tanggal: today(),
      payment_method_kode: row.payment_method_kode || 'TRANSFER',
      bank_account_kode: row.bank_account_kode || '',
      no_ref_eksternal: row.no_ref_eksternal || '',
      pph_jenis: initialPphJenis,
      potongan_pph: initialPotonganPph,
      no_bukti_potong: initialNoBuktiPotong,
    });
    setPostOpen(true);
  };

  const handlePost = async () => {
    if (!postItem) return;
    if (!postForm.tanggal) {
      toast('Tanggal penerimaan dana wajib diisi', 'error'); return;
    }
    if (postForm.payment_method_kode === 'TRANSFER' && !postForm.bank_account_kode) {
      toast('Untuk metode TRANSFER, rekening bank penerima wajib dipilih', 'error'); return;
    }
    if (postForm.potongan_pph !== '' && postForm.potongan_pph != null && Number(postForm.potongan_pph) > 0) {
      const nominal = Number(postItem.nominal_total || 0);
      if (Number(postForm.potongan_pph) >= nominal) {
        toast('Potongan PPh tidak boleh melebihi atau sama dengan nominal total uang muka.', 'error');
        return;
      }
      if (!postForm.pph_jenis) {
        toast('Pilih jenis PPh untuk pemotongan pajak pada konfirmasi penerimaan dana.', 'error');
        return;
      }
    }
    setPostSaving(true);
    try {
      const payload = {
        tanggal: postForm.tanggal,
        payment_method_kode: postForm.payment_method_kode,
        bank_account_kode: postForm.payment_method_kode === 'CASH' ? null : (postForm.bank_account_kode || null),
        no_ref_eksternal: postForm.no_ref_eksternal || '',
      };
      if (postForm.pph_jenis && postForm.potongan_pph !== '' && postForm.potongan_pph != null && Number(postForm.potongan_pph) > 0) {
        payload.potongan_pph = String(Number(postForm.potongan_pph));
        payload.pph_jenis = postForm.pph_jenis;
        if (postForm.no_bukti_potong) payload.no_bukti_potong = postForm.no_bukti_potong.trim();
      }
      await postDownPayment(postItem.kode, payload);
      toast(`Uang muka ${postItem.kode} berhasil disahkan ke Buku Besar (GL)`, 'success');
      setPostOpen(false);
      setPostItem(null);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal mengesahkan uang muka', 'error');
    } finally {
      setPostSaving(false);
    }
  };

  const load = useCallback(() => {
    setLoading(true);
    const params = {};
    if (statusFilter) params.status = statusFilter;
    listDownPayments(params)
      .then((r) => setRows(Array.isArray(r) ? r : (r.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat uang muka', 'error'))
      .finally(() => setLoading(false));
  }, [statusFilter, toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  useEffect(() => {
    getCustomers({ limit: 500 }).then((r) => setCustomers(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
    getPaymentMethods().then((r) => setPaymentMethods(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
    getBankAccounts().then((r) => setBankAccounts(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
    getSettings().then((r) => setSettings(r || {})).catch(() => {});
  }, []);

  // ── Fase 1: Terima Uang Muka ────────────────────────────────────────────────
  const openCreate = () => {
    setForm(emptyForm());
    getSettings().then((r) => setSettings(r || {})).catch(() => {});
    setCreateOpen(true);
  };

  const handleCreate = async () => {
    if (!form.customer_kode || !form.tanggal || !form.payment_method_kode) {
      toast('Customer, tanggal, dan metode pembayaran wajib diisi', 'error'); return;
    }
    if (!form.is_draft && form.payment_method_kode === 'TRANSFER' && !form.bank_account_kode) {
      toast('Untuk metode TRANSFER, rekening bank penerima wajib dipilih', 'error'); return;
    }
    const nominal = Number(form.nominal_total);
    if (!nominal || nominal <= 0) { toast('Nominal harus lebih besar dari 0', 'error'); return; }

    if (canApplyPpn && form.dpp !== '' && form.dpp != null) {
      if (!isPkp) {
        toast('Perusahaan belum terdaftar PKP di Pengaturan.', 'error');
        return;
      }
      if (!pkpEffectiveDate) {
        toast('Perusahaan terdaftar PKP namun tanggal pengukuhan (pkp_effective_date) belum diisi pada Pengaturan Profil.', 'error');
        return;
      }
      if (form.tanggal < pkpEffectiveDate) {
        toast(`Tanggal penerimaan uang muka (${form.tanggal}) mendahului tanggal pengukuhan PKP (${pkpEffectiveDate}). PPN tidak dapat dipungut.`, 'error');
        return;
      }
      if (pkpRevokedDate && form.tanggal >= pkpRevokedDate) {
        toast(`Tanggal penerimaan uang muka (${form.tanggal}) berada pada atau setelah tanggal pencabutan PKP (${pkpRevokedDate}). PPN tidak dapat dipungut.`, 'error');
        return;
      }
      const selCust = customers.find((c) => c.kode === form.customer_kode);
      const rawNpwp = String(selCust?.npwp || '').replace(/\D/g, '');
      if (!rawNpwp || rawNpwp.length < 15 || /^0+$/.test(rawNpwp)) {
        toast('Pelanggan wajib memiliki NPWP/NIK valid (minimal 15 digit) untuk menerbitkan uang muka ber-PPN.', 'error');
        return;
      }
    }

    if (form.pph_jenis && form.potongan_pph !== '' && form.potongan_pph != null && Number(form.potongan_pph) > 0) {
      if (Number(form.potongan_pph) >= nominal) {
        toast('Potongan PPh tidak boleh melebihi atau sama dengan nominal total uang muka.', 'error');
        return;
      }
    }
    setSaving(true);
    try {
      const payload = {
        customer_kode: form.customer_kode,
        tanggal: form.tanggal,
        payment_method_kode: form.payment_method_kode,
        bank_account_kode: form.bank_account_kode || null,
        nominal_total: String(nominal),
        keterangan: form.keterangan || '',
        no_ref_eksternal: form.no_ref_eksternal || '',
        is_draft: Boolean(form.is_draft),
      };
      if (canApplyPpn && form.dpp !== '' && form.dpp != null) payload.dpp = String(Number(form.dpp));
      if (form.pph_jenis && form.potongan_pph !== '' && form.potongan_pph != null && Number(form.potongan_pph) > 0) {
        payload.potongan_pph = String(Number(form.potongan_pph));
        payload.pph_jenis = form.pph_jenis;
        if (form.no_bukti_potong) payload.no_bukti_potong = form.no_bukti_potong.trim();
      }
      await createDownPayment(payload);
      toast(form.is_draft ? 'Draf permintaan uang muka (Proforma DP) berhasil diterbitkan (Zero-GL)' : 'Uang muka pelanggan berhasil dicatat (Dr Bank / Cr Uang Muka)', 'success');
      setCreateOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal mencatat uang muka', 'error');
    } finally {
      setSaving(false);
    }
  };

  // ── Detail + Fase 2: Alokasi ke Faktur ──────────────────────────────────────
  const openDetail = (kode) => {
    setDetailLoading(true);
    getDownPayment(kode)
      .then((d) => { setDetail(d); setAllocForm({ invoice_kode: '', nominal_alokasi: '', tanggal: '' }); })
      .catch((e) => toast(e?.message || 'Gagal memuat detail', 'error'))
      .finally(() => setDetailLoading(false));
  };

  const openAlloc = () => {
    if (!detail) return;
    setAllocForm({ invoice_kode: '', nominal_alokasi: '', tanggal: '' });
    setInvLoading(true);
    setAllocOpen(true);
    Promise.all([
      getSalesInvoices({ customer_kode: detail.customer_kode }).catch(() => []),
      listContractorBillings({ customer_kode: detail.customer_kode, only_outstanding: true }).catch(() => []),
    ])
      .then(([salesRes, kwtRes]) => {
        const salesArr = (Array.isArray(salesRes) ? salesRes : (salesRes?.data || []))
          .filter((inv) => inv.status !== TX.VOID && inv.status !== TX.LUNAS && Number(inv.sisa_piutang) > 0)
          .map((inv) => ({
            ...inv,
            doc_type: 'SALES_INVOICE',
            ui_key: `SALES_INVOICE:${inv.kode}`,
          }));
        const kwtArr = (Array.isArray(kwtRes) ? kwtRes : (kwtRes?.data || []))
          .filter((kw) => kw.status === 'POSTED' && kw.tipe !== 'DP' && Number(kw.sisa_piutang ?? ((kw.sisa_piutang_sen || 0) / 100)) > 0)
          .map((kw) => ({
            ...kw,
            doc_type: 'KWITANSI',
            ui_key: `KWITANSI:${kw.kode}`,
            sisa_piutang: kw.sisa_piutang ?? ((kw.sisa_piutang_sen || 0) / 100),
          }));
        setInvOptions([...salesArr, ...kwtArr]);
      })
      .catch((e) => toast(e?.message || 'Gagal memuat tagihan', 'error'))
      .finally(() => setInvLoading(false));
  };

  const selectedInvoice = invOptions.find((i) => (i.ui_key || i.kode) === allocForm.invoice_kode || i.kode === allocForm.invoice_kode);
  const dpDate = String(detail?.tanggal || '').slice(0, 10);
  const invDate = String(selectedInvoice?.tanggal || '').slice(0, 10);
  const minAllocDate = dpDate && invDate
    ? (dpDate > invDate ? dpDate : invDate)
    : (dpDate || invDate || '');
  const maxAlloc = selectedInvoice
    ? Math.min(Number(detail?.sisa_dp || 0), Number(selectedInvoice.sisa_piutang || 0))
    : Number(detail?.sisa_dp || 0);

  const handleApply = async () => {
    if (!detail) return;
    const alokasi = Number(allocForm.nominal_alokasi);
    if (!allocForm.invoice_kode || !selectedInvoice) { toast('Pilih faktur atau kwitansi tujuan alokasi', 'error'); return; }
    if (!alokasi || alokasi <= 0) { toast('Nominal alokasi harus lebih besar dari 0', 'error'); return; }
    if (alokasi > maxAlloc + 0.001) {
      toast(`Alokasi melebihi batas (maks ${formatRp(maxAlloc)})`, 'error'); return;
    }
    if (allocForm.tanggal && minAllocDate && allocForm.tanggal < minAllocDate) {
      toast(
        `Tanggal alokasi (${formatDate(allocForm.tanggal)}) tidak boleh lebih awal dari tanggal uang muka maupun dokumen tagihan (${formatDate(minAllocDate)}).`,
        'error'
      );
      return;
    }
    setAllocSaving(true);
    try {
      const payload = selectedInvoice.doc_type === 'KWITANSI'
        ? { kwitansi_kode: selectedInvoice.kode, nominal_alokasi: String(alokasi) }
        : { invoice_kode: selectedInvoice.kode, nominal_alokasi: String(alokasi) };
      if (allocForm.tanggal) payload.tanggal = allocForm.tanggal;
      await applyDownPayment(detail.kode, payload);
      toast('Alokasi berhasil — piutang dokumen berkurang', 'success');
      setAllocOpen(false);
      openDetail(detail.kode); // refresh detail
      load();
    } catch (e) {
      toast(e?.message || 'Gagal mengalokasikan', 'error');
    } finally {
      setAllocSaving(false);
    }
  };

  // ── Fase 3a: Void ───────────────────────────────────────────────────────────
  const openVoidModal = (kode, isDraft = false) => {
    if (!kode) return;
    setVoidModalTarget({ kode, isDraft: Boolean(isDraft) });
    setVoidReason('');
  };

  const closeVoidModal = () => {
    if (voidLoading) return;
    setVoidModalTarget(null);
    setVoidReason('');
  };

  const handleConfirmVoid = async () => {
    if (!voidModalTarget?.kode) return;
    const { kode, isDraft } = voidModalTarget;
    const trimmedReason = voidReason.trim();
    if (!isDraft && !trimmedReason) {
      toast('Alasan pembatalan (VOID) wajib diisi.', 'warning');
      return;
    }
    setVoidLoading(kode);
    try {
      await voidDownPayment(kode, isDraft ? '' : trimmedReason);
      toast(isDraft ? 'Draf uang muka dihapus' : 'Uang muka di-void', 'success');
      setVoidModalTarget(null);
      setVoidReason('');
      if (detail?.kode === kode) setDetail(null);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal void', 'error');
      if (e?.status === 409) {
        setVoidModalTarget(null);
        setVoidReason('');
        load();
        if (detail?.kode === kode) {
          openDetail(kode);
        }
      }
    } finally {
      setVoidLoading(null);
    }
  };

  // ── Fase 3b: Resolusi (REFUND / FORFEIT) ────────────────────────────────────
  const openResolve = () => {
    const dpDateStr = String(detail?.tanggal || '').slice(0, 10);
    const todayStr = today();
    const defaultDate = dpDateStr && todayStr < dpDateStr ? dpDateStr : todayStr;
    const isCashMethod = detail?.payment_method_kode === 'CASH';
    setResolveForm({
      action: 'REFUND',
      metode_pembayaran: isCashMethod ? 'CASH' : 'TRANSFER',
      tanggal: defaultDate,
      keterangan: '',
      bank_account_kode: isCashMethod ? '' : (detail?.bank_account_kode || ''),
    });
    setResolveOpen(true);
  };

  const handleResolve = async () => {
    if (!detail) return;
    const dpDateStr = String(detail?.tanggal || '').slice(0, 10);
    if (!resolveForm.tanggal) {
      toast('Tanggal resolusi wajib diisi', 'error');
      return;
    }
    if (dpDateStr && resolveForm.tanggal < dpDateStr) {
      toast(`Tanggal resolusi (${formatDate(resolveForm.tanggal)}) tidak boleh lebih awal dari tanggal terima DP (${formatDate(dpDateStr)}).`, 'error');
      return;
    }
    if (resolveForm.action === 'REFUND' && resolveForm.metode_pembayaran === 'TRANSFER' && !resolveForm.bank_account_kode) {
      toast('Untuk pengembalian via transfer, rekening bank pengirim wajib dipilih', 'error');
      return;
    }
    if (!window.confirm(`Yakin ${resolveForm.action === 'REFUND' ? 'MENGEMBALIKAN' : 'MENGHANGUSKAN'} sisa uang muka ${detail.kode}? Tindakan ini memposting jurnal permanen.`)) return;
    setResolveSaving(true);
    try {
      const body = {
        action: resolveForm.action,
        keterangan: resolveForm.keterangan || '',
        tanggal: resolveForm.tanggal,
      };
      if (resolveForm.action === 'REFUND') {
        body.metode_pembayaran = resolveForm.metode_pembayaran || 'TRANSFER';
        body.bank_account_kode = body.metode_pembayaran === 'CASH' ? null : (resolveForm.bank_account_kode || null);
      }
      await resolveDownPayment(detail.kode, body);
      toast('Resolusi berhasil diposting', 'success');
      setResolveOpen(false);
      setDetail(null);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal resolusi', 'error');
    } finally {
      setResolveSaving(false);
    }
  };

  // ── Kwitansi ────────────────────────────────────────────────────────────────
  const handleReceipt = async (kind, kode) => {
    setReceiptLoading(kind + kode);
    try {
      if (kind === 'preview') await previewDPReceipt(kode);
      else await printDPReceipt(kode);
    } catch (e) {
      toast(e?.message || 'Gagal menghasilkan kwitansi', 'error');
    } finally {
      setReceiptLoading('');
    }
  };

  const columns = [
    { key: 'tanggal', label: 'Tanggal', width: '110px', render: (v) => formatDate(v) },
    { key: 'kode', label: 'No. Uang Muka', width: '150px' },
    { key: 'customer_nama', label: 'Customer', render: (v, row) => v || row.customer_kode || '-' },
    { key: 'nominal_total', label: 'Nominal', width: '150px', align: 'right', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
    {
      key: 'journal_kode', label: 'Jurnal GL', width: '140px',
      render: (v) => v ? <span className="font-mono text-xs text-[var(--color-green)] font-medium">{v}</span> : <span className="text-xs text-[var(--color-muted)] italic">- Belum GL -</span>,
    },
    { key: 'no_ref_eksternal', label: 'No. Ref. Transfer', width: '140px', render: (v) => v || '-' },
    {
      key: 'dp_status', label: 'Status', width: '170px',
      render: (v, row) => {
        const isDraft = v === 'WAITING_PAYMENT' || row.status === 'DRAFT';
        return (
          <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${isDraft ? 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300' : (DP_STATUS_COLORS[v] || '')}`}>
            {isDraft ? 'MENUNGGU PEMBAYARAN' : (v === 'NEEDS_RESOLUTION' ? 'PERLU RESOLUSI' : v || '-')}
          </span>
        );
      },
    },
    {
      key: '_actions', label: '', width: '280px',
      render: (_, row) => {
        const isDraft = row.dp_status === 'WAITING_PAYMENT' || row.status === 'DRAFT';
        return (
          <div className="flex gap-1 flex-wrap">
            {isDraft ? (
              <>
                <Button size="sm" variant="primary" onClick={() => openPost(row)}>
                  💰 Terima Dana
                </Button>
                <Button size="sm" variant="ghost" onClick={() => handleReceipt('preview', row.kode)} loading={receiptLoading === 'preview' + row.kode}>
                  Surat Tagihan
                </Button>
                <Button size="sm" variant="ghost" onClick={() => openVoidModal(row.kode, true)} loading={voidLoading === row.kode} className="text-[var(--color-red)]">
                  Hapus
                </Button>
              </>
            ) : (
              <>
                <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Detail</Button>
                {(row.dp_status === 'OPEN' || row.dp_status === 'NEEDS_RESOLUTION') && (
                  <Button size="sm" variant="ghost" onClick={() => handleReceipt('preview', row.kode)} loading={receiptLoading === 'preview' + row.kode}>
                    Kwitansi
                  </Button>
                )}
                {row.dp_status !== 'RESOLVED' && row.status !== TX.VOID && (
                  <Button size="sm" variant="ghost" onClick={() => openVoidModal(row.kode, false)} loading={voidLoading === row.kode}
                    className="text-[var(--color-red)]">Void</Button>
                )}
              </>
            )}
          </div>
        );
      },
    },
  ];

  // const pm = paymentMethods.find((p) => p.kode === form.payment_method_kode); // ARCHIVED: unused
  const isTransfer = form.payment_method_kode === 'TRANSFER';
  const isPkp = String(settings?.status_pkp || '0').trim() === '1';
  const pkpEffectiveDate = settings?.pkp_effective_date || '';
  const pkpRevokedDate = settings?.pkp_revoked_date || '';

  // Evaluasi interval PMK 164/2023: [pkp_effective_date, pkp_revoked_date)
  const isPkpIntervalValid = (() => {
    if (!isPkp) return false;
    if (!pkpEffectiveDate) return false; // Fail-closed: Terdaftar PKP wajib ada tanggal pengukuhan
    if (!form.tanggal) return false;
    const tStr = String(form.tanggal).slice(0, 10);
    const effStr = String(pkpEffectiveDate).slice(0, 10);
    if (tStr < effStr) return false;
    if (pkpRevokedDate) {
      const revStr = String(pkpRevokedDate).slice(0, 10);
      if (tStr >= revStr) return false;
    }
    return true;
  })();

  const canApplyPpn = isPkp && isPkpIntervalValid;

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-[var(--color-text)]">Uang Muka Pelanggan</h1>
          <p className="text-xs text-[var(--color-muted)]">
            Dana diterima sebelum faktur/milestone — dicatat sebagai liabilitas (PSAK 72), bukan pendapatan.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select className={inputClass + ' w-56'} value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">Semua Status</option>
            <option value="WAITING_PAYMENT">MENUNGGU PEMBAYARAN (DRAFT)</option>
            <option value="OPEN">OPEN (Sudah Masuk Kas/Bank)</option>
            <option value="APPLIED">APPLIED (Teralokasi Penuh)</option>
            <option value="NEEDS_RESOLUTION">PERLU RESOLUSI</option>
            <option value="RESOLVED">RESOLVED</option>
            <option value="VOID">VOID</option>
          </select>
          <Button onClick={openCreate}>+ Terima Uang Muka</Button>
        </div>
      </div>

      <Card>
        <DataTable columns={columns} data={rows} loading={loading} />
      </Card>

      {/* ── Modal: Terima Uang Muka (Fase 1) ── */}
      <Modal isOpen={createOpen} onClose={() => setCreateOpen(false)} title="Terima Uang Muka Pelanggan">
        <div className="space-y-4">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Customer *</label>
            <select className={inputClass} value={form.customer_kode}
              onChange={(e) => setForm((p) => ({ ...p, customer_kode: e.target.value }))}>
              <option value="">— Pilih Customer —</option>
              {customers.map((c) => (
                <option key={c.kode} value={c.kode}>{c.kode} - {c.nama}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal *</label>
              <input type="date" className={inputClass} value={form.tanggal}
                onChange={(e) => setForm((p) => ({ ...p, tanggal: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Nominal Total *</label>
              <CurrencyInput
                className={inputClass}
                value={form.nominal_total}
                onChange={(val) => setForm((p) => ({ ...p, nominal_total: val }))}
                placeholder="mis. 50.000.000"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Pembayaran *</label>
              <select className={inputClass} value={form.payment_method_kode}
                onChange={(e) => {
                  const val = e.target.value;
                  setForm((p) => ({
                    ...p,
                    payment_method_kode: val,
                    bank_account_kode: val === 'CASH' ? '' : p.bank_account_kode,
                  }));
                }}>
                <option value="">— Pilih Metode —</option>
                {paymentMethods.map((m) => (
                  <option key={m.kode} value={m.kode}>{m.label || m.kode}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">
                Rekening Bank {isTransfer ? '*' : ''}
              </label>
              <select
                className={`${inputClass} ${!isTransfer ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-hover)]' : ''}`}
                value={form.bank_account_kode}
                disabled={!isTransfer}
                onChange={(e) => setForm((p) => ({ ...p, bank_account_kode: e.target.value }))}>
                <option value="">— Pilih Rekening Bank Penerima —</option>
                {bankAccounts.map((b) => (
                  <option key={b.kode} value={b.kode}>
                    {b.bank_nama || 'Bank'} — {b.no_rekening || ''} ({b.nama_rekening || b.kode})
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">No. Referensi Transfer</label>
            <input type="text" className={inputClass} value={form.no_ref_eksternal}
              onChange={(e) => setForm((p) => ({ ...p, no_ref_eksternal: e.target.value }))}
              placeholder="No. bukti transfer bank / berita mutasi" />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">DPP ({canApplyPpn ? 'wajib, PKP' : 'hanya PKP Aktif'})</label>
              <CurrencyInput 
                className={`${inputClass} ${!canApplyPpn ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-hover)]' : ''}`} 
                value={canApplyPpn ? form.dpp : ''}
                disabled={!canApplyPpn}
                onChange={(val) => setForm((p) => ({ ...p, dpp: val }))}
                placeholder={canApplyPpn ? "Wajib diisi (isi sama dengan nominal bila tidak kena PPN)" : "Hanya untuk PKP Aktif"} 
              />
              {canApplyPpn ? (
                <span className="block text-[11px] text-[var(--color-muted)] mt-1">
                  DPP wajib diisi untuk perusahaan PKP (isi sama dengan nominal bila transaksi tidak kena PPN).
                </span>
              ) : (
                <span className="block text-[11px] text-amber-600 dark:text-amber-400 mt-1">
                  {!isPkp ? 'Jalur DPP hanya untuk perusahaan PKP. Aktifkan opsi PKP pada Pengaturan ▸ Profil Perusahaan.' : 'Tanggal transaksi berada di luar rentang masa pengukuhan PKP (PMK 164/2023).'}
                </span>
              )}
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Keterangan</label>
              <input type="text" className={inputClass} value={form.keterangan}
                onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))}
                placeholder="mis. DP proyek renovasi Gudang A" />
            </div>
          </div>
          {/* ── Komponen Pemotongan PPh Pelanggan ── */}
          <div className="p-3 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-md space-y-3">
            <div className="text-xs font-semibold text-[var(--color-text)]">
              Pemotongan Pajak Penghasilan (PPh) oleh Pelanggan (Opsional)
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Jenis PPh</label>
                <select
                  className={inputClass}
                  value={form.pph_jenis || ''}
                  onChange={(e) => {
                    const val = e.target.value;
                    setForm((p) => ({
                      ...p,
                      pph_jenis: val,
                      ...(val === '' ? { potongan_pph: '', no_bukti_potong: '' } : {})
                    }));
                  }}
                >
                  <option value="">— Tanpa Potongan PPh —</option>
                  <option value="PPH_FINAL">PPh Final Konstruksi</option>
                  <option value="PPH_23">PPh Pasal 23 (Jasa)</option>
                  <option value="PPH_FINAL_UMKM">PPh Final UMKM (0.5%)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Nominal Potongan PPh</label>
                <CurrencyInput
                  className={`${inputClass} ${!form.pph_jenis ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-hover)]' : ''}`}
                  value={form.potongan_pph}
                  disabled={!form.pph_jenis}
                  onChange={(val) => setForm((p) => ({ ...p, potongan_pph: val }))}
                  placeholder="0"
                />
              </div>
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">No. Bukti Potong</label>
                <input
                  type="text"
                  className={`${inputClass} ${!form.pph_jenis ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-hover)]' : ''}`}
                  value={form.no_bukti_potong || ''}
                  disabled={!form.pph_jenis}
                  onChange={(e) => setForm((p) => ({ ...p, no_bukti_potong: e.target.value }))}
                  placeholder="mis. BP-2026-XXXX"
                />
              </div>
            </div>
          </div>

          <div className="p-3 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-md space-y-1">
            <label className="flex items-center gap-2 cursor-pointer text-xs font-medium text-[var(--color-text)]">
              <input
                type="checkbox"
                checked={Boolean(form.is_draft)}
                onChange={(e) => setForm((p) => ({ ...p, is_draft: e.target.checked }))}
                className="rounded border-[var(--color-border)]"
              />
              <span>Simpan sebagai Permintaan Uang Muka / Proforma (Belum Diterima / Menunggu Transfer Klien)</span>
            </label>
            <p className="text-[11px] text-[var(--color-muted)] ml-5">
              {form.is_draft
                ? 'Dokumen berstatus DRAFT tanpa menjurnal ke Buku Besar (Zero-GL). Anda dapat mencetak Surat Permintaan Uang Muka resmi untuk diserahkan ke klien sebelum transfer.'
                : 'Dokumen akan langsung diposting ke Buku Besar GL (Dr Kas/Bank vs Cr Uang Muka Pelanggan).'}
            </p>
          </div>

          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setCreateOpen(false)}>Batal</Button>
            <Button
              onClick={handleCreate}
              loading={saving}
              disabled={saving || !form.customer_kode || !form.tanggal || !form.payment_method_kode || (!form.is_draft && isTransfer && !form.bank_account_kode)}
            >
              {form.is_draft ? 'Terbitkan Surat Permintaan DP' : 'Simpan & Posting GL'}
            </Button>
          </div>
        </div>
      </Modal>

      {/* ── Modal: Detail + Alokasi (Fase 2) ── */}
      <Modal isOpen={!!detail} onClose={() => setDetail(null)} title={detail ? `Detail Uang Muka ${detail.kode}` : ''}>
        {detailLoading || !detail ? (
          <div className="py-8 text-center text-sm text-[var(--color-muted)]">Memuat…</div>
        ) : (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div><span className="text-[var(--color-muted)]">Customer:</span> {detail.customer_kode} - {detail.customer_nama || '-'}</div>
              <div><span className="text-[var(--color-muted)]">Tanggal:</span> {formatDate(detail.tanggal)}</div>
              <div><span className="text-[var(--color-muted)]">Nominal:</span> <span className="font-mono-num font-semibold">{formatRp(detail.nominal_total)}</span></div>
              <div><span className="text-[var(--color-muted)]">Sisa (belum dialokasi):</span> <span className="font-mono-num font-semibold text-[var(--color-blue)]">{formatRp(detail.sisa_dp)}</span></div>
              <div><span className="text-[var(--color-muted)]">Metode:</span> {detail.payment_method_kode || '-'}</div>
              <div><span className="text-[var(--color-muted)]">No. Ref:</span> {detail.no_ref_eksternal || '-'}</div>
              {detail.bank_account_kode && (
                <div className="col-span-2">
                  <span className="text-[var(--color-muted)]">Rekening Bank:</span>{' '}
                  <span className="font-medium">
                    {(() => {
                      const bnk = bankAccounts.find((b) => b.kode === detail.bank_account_kode);
                      return bnk ? `${bnk.bank_nama} — ${bnk.no_rekening} (${bnk.nama_rekening})` : detail.bank_account_kode;
                    })()}
                  </span>
                </div>
              )}
            </div>
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)] mb-2">Alokasi ke Dokumen Tagihan</div>
              <DataTable
                columns={[
                  { key: 'doc_kode', label: 'No. Dokumen', render: (v, r) => v || r.sales_invoice_kode || r.link_01 || '-' },
                  { key: 'inv_tanggal', label: 'Tgl Dokumen', render: (v) => formatDate(v) },
                  { key: 'alloc_tanggal', label: 'Tgl Alokasi', render: (v, r) => formatDate(v || r.inv_tanggal) },
                  { key: 'nominal_alokasi', label: 'Nominal', align: 'right', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
                ]}
                data={detail.allocations || []}
                loading={false}
              />
            </div>
            <div className="flex flex-wrap gap-2">
              {detail.dp_status === 'OPEN' && Number(detail.sisa_dp) > 0 && (
                <Button size="sm" onClick={openAlloc}>Alokasikan ke Faktur / Kwitansi</Button>
              )}
              <Button size="sm" variant="ghost" onClick={() => handleReceipt('preview', detail.kode)} loading={receiptLoading === 'preview' + detail.kode}>
                Preview Kwitansi
              </Button>
              <Button size="sm" variant="ghost" onClick={() => handleReceipt('print', detail.kode)} loading={receiptLoading === 'print' + detail.kode}>
                Cetak Resmi
              </Button>
              {detail.dp_status === 'NEEDS_RESOLUTION' && (
                <Button size="sm" className="text-[var(--color-amber)]" onClick={openResolve}>
                  Resolusi (Refund / Forfeit)
                </Button>
              )}
              {detail.dp_status !== 'RESOLVED' && detail.status !== TX.VOID && (
                <Button size="sm" variant="ghost" className="text-[var(--color-red)]" onClick={() => openVoidModal(detail.kode, false)} loading={voidLoading === detail.kode}>
                  Void
                </Button>
              )}
            </div>
          </div>
        )}
      </Modal>

      {/* ── Modal: Alokasi ── */}
      <Modal isOpen={allocOpen} onClose={() => setAllocOpen(false)} title="Alokasikan Uang Muka ke Faktur / Kwitansi">
        <div className="space-y-4">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Faktur Penjualan / Kwitansi Proyek *</label>
            <select className={inputClass} value={allocForm.invoice_kode}
              onChange={(e) => {
                const selectedKey = e.target.value;
                const invObj = invOptions.find((i) => (i.ui_key || i.kode) === selectedKey || i.kode === selectedKey);
                const dDate = String(detail?.tanggal || '').slice(0, 10);
                const iDate = String(invObj?.tanggal || '').slice(0, 10);
                const nextMin = dDate && iDate ? (dDate > iDate ? dDate : iDate) : (dDate || iDate || '');
                setAllocForm((p) => ({ ...p, invoice_kode: selectedKey, nominal_alokasi: '', tanggal: nextMin }));
              }}>
              <option value="">— Pilih Dokumen Tagihan Outstanding —</option>
              {invOptions.some((i) => i.doc_type === 'SALES_INVOICE') && (
                <optgroup label="Faktur Penjualan (Sales)">
                  {invOptions.filter((i) => i.doc_type === 'SALES_INVOICE').map((inv) => (
                    <option key={inv.ui_key || inv.kode} value={inv.ui_key || inv.kode}>
                      [Faktur Sales] {inv.kode} — {formatDate(inv.tanggal)} — sisa {formatRp(inv.sisa_piutang)}
                    </option>
                  ))}
                </optgroup>
              )}
              {invOptions.some((i) => i.doc_type === 'KWITANSI') && (
                <optgroup label="Kwitansi Termin Proyek & Retensi">
                  {invOptions.filter((i) => i.doc_type === 'KWITANSI').map((kw) => (
                    <option key={kw.ui_key || kw.kode} value={kw.ui_key || kw.kode}>
                      [{kw.tipe === 'RETENSI' ? 'Klaim Retensi' : 'Kwitansi Proyek'}] {kw.kode} — {formatDate(kw.tanggal)} — sisa {formatRp(kw.sisa_piutang)}
                    </option>
                  ))}
                </optgroup>
              )}
            </select>
            {invLoading && <p className="text-xs text-[var(--color-muted)] mt-1">Memuat daftar faktur & kwitansi…</p>}
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">
              Nominal Alokasi (maks {formatRp(maxAlloc)}) *
            </label>
            <CurrencyInput
              className={inputClass}
              value={allocForm.nominal_alokasi}
              onChange={(val) => setAllocForm((p) => ({ ...p, nominal_alokasi: val }))}
              placeholder={`Maks ${formatRp(maxAlloc)}`}
            />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">
              Tanggal Alokasi (Efektif Jurnal) *
            </label>
            <input
              type="date"
              className={`${inputClass} ${!allocForm.invoice_kode ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-hover)]' : ''}`}
              value={allocForm.tanggal || ''}
              min={minAllocDate || undefined}
              disabled={!allocForm.invoice_kode}
              onChange={(e) => setAllocForm((p) => ({ ...p, tanggal: e.target.value }))}
            />
            <p className="text-[11px] text-[var(--color-muted)] mt-1">
              Otomatis mengikuti tanggal terbaru antara uang muka dan faktur ({minAllocDate ? formatDate(minAllocDate) : '-'}). Ubah jika periode tersebut sudah dikunci.
            </p>
          </div>
          <p className="text-xs text-[var(--color-muted)]">
            Jurnal: Dr Uang Muka (pokok) + Dr PPN Keluaran (jika PKP) / Cr Piutang Usaha. Status faktur diperbarui otomatis.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setAllocOpen(false)}>Batal</Button>
            <Button onClick={handleApply} loading={allocSaving}>Alokasikan</Button>
          </div>
        </div>
      </Modal>

      {/* ── Modal: Resolusi (Fase 3b) ── */}
      <Modal isOpen={resolveOpen} onClose={() => setResolveOpen(false)} title="Resolusi Sisa Uang Muka">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tindakan *</label>
              <select className={inputClass} value={resolveForm.action}
                onChange={(e) => setResolveForm((p) => ({
                  ...p,
                  action: e.target.value,
                  ...(e.target.value !== 'REFUND' ? { bank_account_kode: '' } : {}),
                }))}>
                <option value="REFUND">REFUND — kembalikan ke customer</option>
                <option value="FORFEIT">FORFEIT — hanguskan sebagai pendapatan lain</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal Resolusi (Efektif Jurnal) *</label>
              <input
                type="date"
                className={inputClass}
                value={resolveForm.tanggal || ''}
                min={String(detail?.tanggal || '').slice(0, 10) || undefined}
                onChange={(e) => setResolveForm((p) => ({ ...p, tanggal: e.target.value }))}
              />
            </div>
          </div>
          {resolveForm.action === 'REFUND' && (
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Pengembalian *</label>
                <select
                  className={inputClass}
                  value={resolveForm.metode_pembayaran || 'TRANSFER'}
                  onChange={(e) => {
                    const val = e.target.value;
                    setResolveForm((p) => ({
                      ...p,
                      metode_pembayaran: val,
                      bank_account_kode: val === 'CASH' ? '' : p.bank_account_kode,
                    }));
                  }}
                >
                  <option value="TRANSFER">TRANSFER (Rekening Bank)</option>
                  <option value="CASH">TUNAI (Kas Operasional)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">
                  Rekening Bank Pengembalian {resolveForm.metode_pembayaran === 'CASH' ? '(Non-Aktif untuk Tunai)' : '*'}
                </label>
                <select
                  className={`${inputClass} ${resolveForm.metode_pembayaran === 'CASH' ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-hover)]' : ''}`}
                  value={resolveForm.metode_pembayaran === 'CASH' ? '' : resolveForm.bank_account_kode}
                  disabled={resolveForm.metode_pembayaran === 'CASH'}
                  onChange={(e) => setResolveForm((p) => ({ ...p, bank_account_kode: e.target.value }))}
                >
                  <option value="">— Pilih Rekening Bank Pengembalian —</option>
                  {bankAccounts.map((b) => (
                    <option key={b.kode} value={b.kode}>
                      {b.bank_nama || 'Bank'} — {b.no_rekening || ''} ({b.nama_rekening || b.kode})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Keterangan</label>
            <input type="text" className={inputClass} value={resolveForm.keterangan}
              onChange={(e) => setResolveForm((p) => ({ ...p, keterangan: e.target.value }))} />
          </div>
          <p className="text-xs text-[var(--color-muted)]">
            Jurnal: REFUND → Dr Uang Muka / Cr Bank. FORFEIT → Dr Uang Muka / Cr Pendapatan Lain-lain.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setResolveOpen(false)}>Batal</Button>
            <Button onClick={handleResolve} loading={resolveSaving}>Posting Resolusi</Button>
          </div>
        </div>
      </Modal>

      {/* ── Modal: Konfirmasi Terima Dana (Sahkan GL) ── */}
      <Modal isOpen={postOpen} onClose={() => setPostOpen(false)} title={`Konfirmasi Penerimaan Uang Muka: ${postItem?.kode || ''}`}>
        <div className="space-y-4">
          <div className="p-3 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-md text-xs space-y-1">
            <div className="flex justify-between">
              <span className="text-[var(--color-muted)]">Customer:</span>
              <span className="font-medium text-[var(--color-text)]">{postItem?.customer_nama || postItem?.customer_kode}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-[var(--color-muted)]">Nominal Tagihan:</span>
              <span className="font-bold text-[var(--color-text)]">{formatRp(postItem?.nominal_total)}</span>
            </div>
            {postItem?.keterangan && (
              <div className="flex justify-between">
                <span className="text-[var(--color-muted)]">Keterangan:</span>
                <span className="text-[var(--color-text)]">{postItem.keterangan}</span>
              </div>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal Terima Dana *</label>
              <input
                type="date"
                className={inputClass}
                value={postForm.tanggal}
                onChange={(e) => setPostForm((p) => ({ ...p, tanggal: e.target.value }))}
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Metode Pembayaran *</label>
              <select
                className={inputClass}
                value={postForm.payment_method_kode}
                onChange={(e) => setPostForm((p) => ({
                  ...p,
                  payment_method_kode: e.target.value,
                  bank_account_kode: e.target.value === 'CASH' ? '' : p.bank_account_kode,
                }))}
              >
                {paymentMethods.map((pm) => (
                  <option key={pm.kode} value={pm.kode}>{pm.label || pm.kode}</option>
                ))}
              </select>
            </div>
          </div>

          {postForm.payment_method_kode !== 'CASH' && (
            <div>
              <label className="block text-xs text-[var(--color-muted)] mb-1">Rekening Bank Penerima *</label>
              <select
                className={inputClass}
                value={postForm.bank_account_kode}
                onChange={(e) => setPostForm((p) => ({ ...p, bank_account_kode: e.target.value }))}
              >
                <option value="">— Pilih Rekening Bank Penerima —</option>
                {bankAccounts.map((b) => (
                  <option key={b.kode} value={b.kode}>
                    {b.bank_nama || 'Bank'} — {b.no_rekening || ''} ({b.nama_rekening || b.kode})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">No. Referensi Transfer (Mutasi Bank)</label>
            <input
              type="text"
              className={inputClass}
              placeholder="mis. TRF-BCA-88912 / No. Bukti Setor"
              value={postForm.no_ref_eksternal}
              onChange={(e) => setPostForm((p) => ({ ...p, no_ref_eksternal: e.target.value }))}
            />
          </div>

          {/* ── Komponen Pemotongan PPh Pelanggan saat Konfirmasi Penerimaan Dana ── */}
          <div className="p-3 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-md space-y-3">
            <div className="text-xs font-semibold text-[var(--color-text)]">
              Pemotongan Pajak Penghasilan (PPh) oleh Pelanggan (Opsional)
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Jenis PPh</label>
                <select
                  className={inputClass}
                  value={postForm.pph_jenis || ''}
                  onChange={(e) => {
                    const val = e.target.value;
                    setPostForm((p) => ({
                      ...p,
                      pph_jenis: val,
                      ...(val === '' ? { potongan_pph: '', no_bukti_potong: '' } : {})
                    }));
                  }}
                >
                  <option value="">— Tanpa Potongan PPh —</option>
                  <option value="PPH_FINAL">PPh Final Konstruksi</option>
                  <option value="PPH_23">PPh Pasal 23 (Jasa)</option>
                  <option value="PPH_FINAL_UMKM">PPh Final UMKM (0.5%)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">Nominal Potongan PPh</label>
                <CurrencyInput
                  className={`${inputClass} ${!postForm.pph_jenis ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-hover)]' : ''}`}
                  value={postForm.potongan_pph}
                  disabled={!postForm.pph_jenis}
                  onChange={(val) => setPostForm((p) => ({ ...p, potongan_pph: val }))}
                  placeholder="0"
                />
              </div>
              <div>
                <label className="block text-xs text-[var(--color-muted)] mb-1">No. Bukti Potong</label>
                <input
                  type="text"
                  className={`${inputClass} ${!postForm.pph_jenis ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-hover)]' : ''}`}
                  value={postForm.no_bukti_potong || ''}
                  disabled={!postForm.pph_jenis}
                  onChange={(e) => setPostForm((p) => ({ ...p, no_bukti_potong: e.target.value }))}
                  placeholder="mis. BP-2026-XXXX"
                />
              </div>
            </div>
          </div>

          <p className="text-xs text-[var(--color-muted)]">
            Tindakan ini akan mengesahkan dokumen menjadi resmi (POSTED) dan membukukan jurnal Buku Besar GL:
            Dr Kas/Bank vs Cr Uang Muka Pelanggan.
          </p>

          <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
            <Button variant="ghost" onClick={() => setPostOpen(false)}>Batal</Button>
            <Button
              variant="primary"
              onClick={handlePost}
              loading={postSaving}
              disabled={postSaving || !postForm.tanggal || (postForm.payment_method_kode === 'TRANSFER' && !postForm.bank_account_kode)}
            >
              ⚖ Sahkan ke Buku Besar (GL)
            </Button>
          </div>
        </div>
      </Modal>

      <VoidReasonModal
        isOpen={Boolean(voidModalTarget)}
        onClose={closeVoidModal}
        onConfirm={handleConfirmVoid}
        title={
          voidModalTarget?.isDraft
            ? `Hapus Draf Uang Muka: ${voidModalTarget?.kode || ''}`
            : `Batalkan Uang Muka (VOID): ${voidModalTarget?.kode || ''}`
        }
        warningTitle={
          voidModalTarget?.isDraft
            ? 'Konfirmasi Penghapusan Draf:'
            : 'Peringatan Konsekuensi Akuntansi (PSAK 72):'
        }
        consequences={
          voidModalTarget?.isDraft
            ? [
                'Draf uang muka ini belum diposting ke Buku Besar (Zero-GL).',
                'Draf akan dihapus permanen tanpa membentuk jurnal pembalik.',
              ]
            : [
                'Jurnal penerimaan uang muka dan klaim mutasi bank (bila ada) akan dibatalkan otomatis.',
                'Jika uang muka sudah memiliki alokasi aktif ke faktur/kwitansi, status berubah menjadi PERLU RESOLUSI (Refund / Forfeit).',
                'Status dokumen akan terkunci permanen sebagai VOID bila belum teralokasi.',
              ]
        }
        requireReason={!Boolean(voidModalTarget?.isDraft)}
        reason={voidReason}
        onReasonChange={setVoidReason}
        placeholder="Contoh: Pelanggan membatalkan pesanan sebelum faktur terbit..."
        confirmLabel={voidModalTarget?.isDraft ? 'Hapus Draf' : 'Konfirmasi VOID Uang Muka'}
        loading={Boolean(voidLoading)}
      />
    </div>
  );
}


