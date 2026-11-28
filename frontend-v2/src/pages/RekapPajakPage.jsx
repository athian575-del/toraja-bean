import { useState, useEffect, useMemo, useCallback } from 'react';
import { Card, Button, Modal, SearchableSelect } from '../components/ui';
import { GET } from '../api/client';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import { getBankAccounts } from '../api/bank';
import {
  getSettlementPreview,
  getSettlements,
  getSettlementDetail,
  createSettlement,
  postSettlementPayment,
  voidSettlement,
  getCommercialSettlementPreview,
  getCommercialSettlements,
  getCommercialSettlementDetail,
  createCommercialSettlement,
  postCommercialSettlementPayment,
  voidCommercialSettlement,
} from '../api/tax';
import { formatUang } from '../utils/format';
import { getLocalDateStr } from '../utils/date';

const COMMERCIAL_CATEGORIES = [
  { value: 'PPN', label: 'PPN Masa (PKP Kurang Bayar)' },
  { value: 'PPH_AP', label: 'PPh Potong/Pungut Pembelian (PPh 23 / 4(2) / 21 Vendor)' },
  { value: 'PB1', label: 'PB1 Pajak Daerah (Penjualan / POS)' },
  { value: 'UMKM_FINAL', label: 'PPh Final UMKM 0,5% (PP 55/2022)' },
];

const COMMERCIAL_CAT_LABELS = {
  PPN: 'PPN Masa (PKP)',
  PPH_AP: 'PPh Potong/Pungut (AP)',
  PB1: 'PB1 Pajak Daerah',
  UMKM_FINAL: 'PPh Final UMKM 0,5%',
};

const EMPTY_COMM_CREATE_MODAL = () => ({
  isOpen: false,
  loading: false,
  previewData: null,
  selectedKeys: [],
  isDirectPost: false,
  bankAccountKode: '',
  tanggal: getLocalDateStr(),
  keterangan: '',
  ntpnBilling: '',
});

const EMPTY_COMM_EXEC_MODAL = () => ({
  isOpen: false,
  loading: false,
  settlement: null,
  bankAccountKode: '',
  tanggal: getLocalDateStr(),
  ntpnBilling: '',
});

const EMPTY_COMM_DETAIL_MODAL = () => ({
  isOpen: false,
  loading: false,
  data: null,
});

const EMPTY_COMM_VOID_MODAL = () => ({
  isOpen: false,
  loading: false,
  kode: '',
  status: '',
  reason: '',
});

export default function RekapPajakPage() {
  const { toast } = useToast();
  const { user } = useAuth();

  const isReserved = user?.role === 'owner' || user?.role === 'admin';
  const effPerms = user?.effective_permissions;

  const hasPerm = useCallback(
    (mods, action) => {
      if (isReserved || effPerms === '*') return true;
      if (!effPerms || typeof effPerms !== 'object') return false;
      return mods.some((mod) => Array.isArray(effPerms[mod]) && effPerms[mod].includes(action));
    },
    [isReserved, effPerms]
  );

  const canViewPayroll = useMemo(() => hasPerm(['admin', 'reports', 'payroll'], 'view'), [hasPerm]);
  const canWritePayrollSettlement = useMemo(() => hasPerm(['admin', 'payroll'], 'create'), [hasPerm]);
  const canViewCommercial = useMemo(() => hasPerm(['admin', 'reports'], 'view'), [hasPerm]);
  const canWriteCommercialSettlement = useMemo(() => hasPerm(['admin', 'reports'], 'create'), [hasPerm]);
  const canViewRekap = useMemo(() => hasPerm(['admin', 'reports'], 'view'), [hasPerm]);

  const [activeTab, setActiveTab] = useState(() => {
    if (canViewPayroll) return 'settlement';
    if (canViewCommercial) return 'commercial';
    return 'rekap';
  }); // 'settlement' | 'commercial' | 'rekap'

  const [loading, setLoading] = useState(false);
  const [year, setYear] = useState(new Date().getFullYear().toString());
  const [month, setMonth] = useState((new Date().getMonth() + 1).toString().padStart(2, '0'));
  const currentPeriode = `${year}-${month}`;

  // ── REKAPITULASI STATE ───────────────────────────────────────────────────────
  const [rekapData, setRekapData] = useState(null);

  // ── PAYROLL SETTLEMENT STATE ─────────────────────────────────────────────────
  const [settlements, setSettlements] = useState([]);
  const [bankAccounts, setBankAccounts] = useState([]);
  const [periods, setPeriods] = useState([]);

  const [createModal, setCreateModal] = useState({
    isOpen: false,
    loading: false,
    previewData: null,
    isDirectPost: false,
    bankAccountKode: '',
    tanggal: getLocalDateStr(),
    keterangan: '',
    ntpnBilling: '',
  });

  const [execModal, setExecModal] = useState({
    isOpen: false,
    loading: false,
    settlement: null,
    bankAccountKode: '',
    tanggal: getLocalDateStr(),
    ntpnBilling: '',
  });

  const [detailModal, setDetailModal] = useState({
    isOpen: false,
    loading: false,
    data: null,
  });

  const [voidModal, setVoidModal] = useState({
    isOpen: false,
    loading: false,
    kode: '',
    status: '',
    reason: '',
  });

  // ── COMMERCIAL TAX SETTLEMENT STATE (T-14 / K-17) ────────────────────────────
  const [commCategory, setCommCategory] = useState('PPN');
  const [commSettlements, setCommSettlements] = useState([]);
  const [commCreateModal, setCommCreateModal] = useState(EMPTY_COMM_CREATE_MODAL);
  const [commExecModal, setCommExecModal] = useState(EMPTY_COMM_EXEC_MODAL);
  const [commDetailModal, setCommDetailModal] = useState(EMPTY_COMM_DETAIL_MODAL);
  const [commVoidModal, setCommVoidModal] = useState(EMPTY_COMM_VOID_MODAL);

  const resetCommercialModals = useCallback(() => {
    setCommCreateModal(EMPTY_COMM_CREATE_MODAL());
    setCommExecModal(EMPTY_COMM_EXEC_MODAL());
    setCommDetailModal(EMPTY_COMM_DETAIL_MODAL());
    setCommVoidModal(EMPTY_COMM_VOID_MODAL());
  }, []);

  useEffect(() => {
    resetCommercialModals();
  }, [activeTab, commCategory, currentPeriode, resetCommercialModals]);

  // Fetch Bank Accounts & Periods
  const loadBankAccounts = useCallback(async () => {
    try {
      const res = await getBankAccounts();
      const list = Array.isArray(res) ? res : res.data || [];
      setBankAccounts(list.filter((b) => b.is_active));
    } catch (err) {
      console.error('Gagal memuat master rekening bank:', err);
    }
  }, []);

  const loadPeriods = useCallback(async () => {
    try {
      const res = await GET('/periods/');
      const rawPeriods = res?.data || (Array.isArray(res) ? res : []);
      setPeriods(Array.isArray(rawPeriods) ? rawPeriods : []);
    } catch {
      setPeriods([]);
    }
  }, []);

  const isPeriodLocked = useCallback(
    (dateOrPeriode) => {
      if (!dateOrPeriode) return false;
      const p = String(dateOrPeriode).slice(0, 7);
      const found = periods.find((item) => item.periode === p);
      return Boolean(found && (found.status === 'LOCKED' || found.status === 'PENDING_APPROVAL'));
    },
    [periods]
  );

  const getPeriodStatus = useCallback(
    (dateOrPeriode) => {
      if (!dateOrPeriode) return null;
      const p = String(dateOrPeriode).slice(0, 7);
      return periods.find((item) => item.periode === p)?.status || null;
    },
    [periods]
  );

  const isCreateDateLocked = isPeriodLocked(createModal.tanggal);
  const isExecDateLocked = isPeriodLocked(execModal.tanggal);
  const isCommCreateDateLocked = isPeriodLocked(commCreateModal.tanggal);
  const isCommExecDateLocked = isPeriodLocked(commExecModal.tanggal);
  const selectedPeriodeStatus = getPeriodStatus(currentPeriode);
  const isSelectedPeriodeLocked = isPeriodLocked(currentPeriode);

  const bankOptions = useMemo(() => {
    return bankAccounts.map((b) => ({
      value: b.kode,
      label: `${b.bank_nama} - ${b.no_rekening} (${b.nama_rekening})`,
    }));
  }, [bankAccounts]);

  // Fetch Payroll Settlements
  const fetchSettlements = useCallback(async () => {
    if (!canViewPayroll) return;
    setLoading(true);
    try {
      const res = await getSettlements(currentPeriode);
      setSettlements(Array.isArray(res) ? res : res.data || []);
    } catch (err) {
      toast(err.message || 'Gagal memuat berkas penyetoran pajak payroll', 'error');
    } finally {
      setLoading(false);
    }
  }, [canViewPayroll, currentPeriode, toast]);

  // Fetch Commercial Settlements
  const fetchCommercialSettlements = useCallback(async () => {
    if (!canViewCommercial) return;
    setLoading(true);
    try {
      const res = await getCommercialSettlements(currentPeriode, commCategory);
      setCommSettlements(Array.isArray(res) ? res : res.data || []);
    } catch (err) {
      toast(err.message || 'Gagal memuat berkas setoran pajak komersial', 'error');
    } finally {
      setLoading(false);
    }
  }, [canViewCommercial, currentPeriode, commCategory, toast]);

  // Fetch Rekap Laporan
  const fetchRekap = useCallback(async () => {
    if (!canViewRekap) return;
    if (!year) {
      toast('Tahun wajib diisi', 'error');
      return;
    }
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (year) params.append('year', year);
      if (month) params.append('month', month);

      const res = await GET(`/reports/rekap-pajak?${params.toString()}`);
      setRekapData(res);
    } catch (err) {
      toast(err.message || 'Gagal memuat rekap pajak', 'error');
    } finally {
      setLoading(false);
    }
  }, [canViewRekap, year, month, toast]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      loadBankAccounts();
      loadPeriods();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadBankAccounts, loadPeriods]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (activeTab === 'settlement') {
        fetchSettlements();
      } else if (activeTab === 'commercial') {
        fetchCommercialSettlements();
      } else {
        fetchRekap();
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, [activeTab, fetchSettlements, fetchCommercialSettlements, fetchRekap]);

  // ── HANDLERS BUAT SETORAN PAYROLL ────────────────────────────────────────────
  const handleOpenCreateModal = async () => {
    if (!canWritePayrollSettlement) return;
    setCreateModal({
      isOpen: true,
      loading: true,
      previewData: null,
      isDirectPost: false,
      bankAccountKode: '',
      tanggal: getLocalDateStr(),
      keterangan: `Penyetoran PPh 21 & BPJS (Payroll) Masa ${currentPeriode}`,
      ntpnBilling: '',
    });

    try {
      const preview = await getSettlementPreview(currentPeriode);
      setCreateModal((prev) => ({
        ...prev,
        loading: false,
        previewData: preview,
      }));
    } catch (err) {
      toast(err.message || 'Gagal memuat kalkulasi potongan pajak', 'error');
      setCreateModal((prev) => ({ ...prev, isOpen: false, loading: false }));
    }
  };

  const handleSubmitCreate = async () => {
    if (!canWritePayrollSettlement) return;
    if (isPeriodLocked(createModal.tanggal)) {
      toast(`Periode tanggal ${createModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
      return;
    }
    if (createModal.isDirectPost && !createModal.bankAccountKode) {
      toast('Pilih rekening bank penyetor untuk eksekusi langsung', 'error');
      return;
    }

    setCreateModal((prev) => ({ ...prev, loading: true }));
    try {
      const payload = {
        tanggal: createModal.tanggal,
        periode: currentPeriode,
        keterangan: createModal.keterangan,
        bank_account_kode: createModal.isDirectPost ? createModal.bankAccountKode : null,
        is_direct_post: createModal.isDirectPost,
        ntpn_billing: createModal.isDirectPost ? createModal.ntpnBilling || null : null,
      };
      const res = await createSettlement(payload);
      toast(
        res.status === 'Posted'
          ? `Setoran pajak berhasil dieksekusi via bank! Ref: ${res.journal_ref_posting_kode}`
          : `Berkas setoran draft '${res.kode}' berhasil dibuat.`,
        'success'
      );
      setCreateModal((prev) => ({ ...prev, isOpen: false }));
      fetchSettlements();
    } catch (err) {
      toast(err.message || 'Gagal memproses berkas penyetoran', 'error');
    } finally {
      setCreateModal((prev) => ({ ...prev, loading: false }));
    }
  };

  const handleOpenExecModal = (item) => {
    if (!canWritePayrollSettlement) return;
    setExecModal({
      isOpen: true,
      loading: false,
      settlement: item,
      bankAccountKode: item.bank_account_kode || '',
      tanggal: getLocalDateStr(),
      ntpnBilling: item.ntpn_billing || item.link_01 || '',
    });
  };

  const handleSubmitExec = async () => {
    if (!canWritePayrollSettlement) return;
    if (isPeriodLocked(execModal.tanggal)) {
      toast(`Periode tanggal ${execModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
      return;
    }
    if (!execModal.bankAccountKode) {
      toast('Rekening bank penyetor wajib dipilih!', 'error');
      return;
    }
    setExecModal((prev) => ({ ...prev, loading: true }));
    try {
      const res = await postSettlementPayment(execModal.settlement.kode, {
        bank_account_kode: execModal.bankAccountKode,
        tanggal: execModal.tanggal,
        ntpn_billing: execModal.ntpnBilling,
      });
      toast(`Setoran ${res.kode} berhasil dibukukan via Bank! Jurnal: ${res.journal_ref_posting_kode}`, 'success');
      setExecModal((prev) => ({ ...prev, isOpen: false }));
      fetchSettlements();
    } catch (err) {
      toast(err.message || 'Gagal mengeksekusi setoran pajak', 'error');
    } finally {
      setExecModal((prev) => ({ ...prev, loading: false }));
    }
  };

  const handleViewDetail = async (kode) => {
    setDetailModal({ isOpen: true, loading: true, data: null });
    try {
      const res = await getSettlementDetail(kode);
      setDetailModal({ isOpen: true, loading: false, data: res });
    } catch (err) {
      toast(err.message || 'Gagal memuat rincian berkas setoran', 'error');
      setDetailModal({ isOpen: false, loading: false, data: null });
    }
  };

  const handleOpenVoidModal = (s) => {
    if (!canWritePayrollSettlement) return;
    if (s.status === 'Posted' && isPeriodLocked(s.tanggal)) {
      toast(`Dokumen ${s.kode} berada pada periode terkunci (${String(s.tanggal).slice(0, 7)}) dan tidak dapat di-void.`, 'error');
      return;
    }
    setVoidModal({
      isOpen: true,
      loading: false,
      kode: s.kode,
      status: s.status,
      reason: '',
    });
  };

  const handleConfirmVoid = async () => {
    const reason = (voidModal.reason || '').trim();
    if (!reason) {
      toast('Alasan pembatalan wajib diisi.', 'error');
      return;
    }
    setVoidModal((prev) => ({ ...prev, loading: true }));
    try {
      await voidSettlement(voidModal.kode, reason);
      toast(`Berkas ${voidModal.kode} berhasil dibatalkan.`, 'success');
      setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' });
      fetchSettlements();
    } catch (err) {
      toast(err.message || 'Gagal membatalkan berkas setoran', 'error');
    } finally {
      setVoidModal((prev) => ({ ...prev, loading: false }));
    }
  };

  // ── HANDLERS SETORAN PAJAK KOMERSIAL (T-14 / K-17) ───────────────────────────
  const handleOpenCommCreateModal = async () => {
    if (!canWriteCommercialSettlement) return;
    setCommCreateModal({
      ...EMPTY_COMM_CREATE_MODAL(),
      isOpen: true,
      loading: true,
      keterangan: `Setoran ${COMMERCIAL_CAT_LABELS[commCategory] || commCategory} Masa ${currentPeriode}`,
    });

    try {
      const preview = await getCommercialSettlementPreview(currentPeriode, commCategory);
      const defaultSelected =
        commCategory === 'PPH_AP' || commCategory === 'PB1'
          ? (preview.lines || []).map((l) => `${l.source_kode}::${l.coa_kode}`)
          : [];
      setCommCreateModal((prev) => ({
        ...prev,
        loading: false,
        previewData: preview,
        selectedKeys: defaultSelected,
      }));
    } catch (err) {
      toast(err.message || 'Gagal memuat kalkulasi pajak komersial', 'error');
      setCommCreateModal(EMPTY_COMM_CREATE_MODAL());
    }
  };

  const toggleCommSelectedKey = (compoundKey) => {
    setCommCreateModal((prev) => {
      const exists = prev.selectedKeys.includes(compoundKey);
      return {
        ...prev,
        selectedKeys: exists
          ? prev.selectedKeys.filter((k) => k !== compoundKey)
          : [...prev.selectedKeys, compoundKey],
      };
    });
  };

  const commSelectedTotal = useMemo(() => {
    const preview = commCreateModal.previewData;
    if (!preview) return 0;
    if (commCategory === 'PPH_AP' || commCategory === 'PB1') {
      const selectedSet = new Set(commCreateModal.selectedKeys);
      const totSen = (preview.lines || []).reduce((acc, l) => {
        const k = `${l.source_kode}::${l.coa_kode}`;
        return selectedSet.has(k) ? acc + Number(l.tax_nominal_sen || 0) : acc;
      }, 0);
      return totSen / 100;
    }
    return Number(preview.metrics?.grand_total || 0);
  }, [commCreateModal.previewData, commCreateModal.selectedKeys, commCategory]);

  const handleSubmitCommCreate = async () => {
    if (!canWriteCommercialSettlement) return;
    if (isPeriodLocked(commCreateModal.tanggal)) {
      toast(`Periode tanggal ${commCreateModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
      return;
    }
    if (commCreateModal.isDirectPost && !commCreateModal.bankAccountKode) {
      toast('Pilih rekening bank penyetor untuk eksekusi langsung', 'error');
      return;
    }
    if ((commCategory === 'PPH_AP' || commCategory === 'PB1') && commCreateModal.selectedKeys.length === 0) {
      toast('Pilih minimal 1 baris faktur/pajak yang akan disetor', 'error');
      return;
    }

    setCommCreateModal((prev) => ({ ...prev, loading: true }));
    try {
      const selectedKeysPayload =
        commCategory === 'PPH_AP' || commCategory === 'PB1'
          ? commCreateModal.selectedKeys.map((k) => {
              const [source_kode, coa_kode] = k.split('::');
              return { source_kode, coa_kode };
            })
          : [];
      const payload = {
        tanggal: commCreateModal.tanggal,
        periode: currentPeriode,
        category: commCategory,
        keterangan: commCreateModal.keterangan,
        bank_account_kode: commCreateModal.isDirectPost ? commCreateModal.bankAccountKode : null,
        is_direct_post: commCreateModal.isDirectPost,
        ntpn_billing: commCreateModal.isDirectPost ? commCreateModal.ntpnBilling || null : null,
        selected_keys: selectedKeysPayload,
      };
      const res = await createCommercialSettlement(payload);
      toast(
        res.status === 'Posted'
          ? `Setoran pajak komersial berhasil dibukukan! Ref: ${res.journal_ref_posting_kode}`
          : `Berkas setoran draft '${res.kode}' berhasil dibuat.`,
        'success'
      );
      setCommCreateModal(EMPTY_COMM_CREATE_MODAL());
      fetchCommercialSettlements();
    } catch (err) {
      toast(err.message || 'Gagal memproses setoran pajak komersial', 'error');
    } finally {
      setCommCreateModal((prev) => ({ ...prev, loading: false }));
    }
  };

  const handleOpenCommExecModal = (item) => {
    if (!canWriteCommercialSettlement) return;
    setCommExecModal({
      isOpen: true,
      loading: false,
      settlement: item,
      bankAccountKode: item.bank_account_kode || '',
      tanggal: getLocalDateStr(),
      ntpnBilling: item.ntpn_billing || item.link_01 || '',
    });
  };

  const handleSubmitCommExec = async () => {
    if (!canWriteCommercialSettlement) return;
    if (isPeriodLocked(commExecModal.tanggal)) {
      toast(`Periode tanggal ${commExecModal.tanggal} sudah terkunci. Pilih tanggal pada periode terbuka.`, 'error');
      return;
    }
    if (!commExecModal.bankAccountKode) {
      toast('Rekening bank penyetor wajib dipilih!', 'error');
      return;
    }
    setCommExecModal((prev) => ({ ...prev, loading: true }));
    try {
      const res = await postCommercialSettlementPayment(commExecModal.settlement.kode, {
        bank_account_kode: commExecModal.bankAccountKode,
        tanggal: commExecModal.tanggal,
        ntpn_billing: commExecModal.ntpnBilling,
      });
      toast(`Setoran ${res.kode} berhasil dibukukan! Jurnal: ${res.journal_ref_posting_kode}`, 'success');
      setCommExecModal(EMPTY_COMM_EXEC_MODAL());
      fetchCommercialSettlements();
    } catch (err) {
      toast(err.message || 'Gagal mengeksekusi setoran pajak komersial', 'error');
    } finally {
      setCommExecModal((prev) => ({ ...prev, loading: false }));
    }
  };

  const handleViewCommDetail = async (kode) => {
    setCommDetailModal({ isOpen: true, loading: true, data: null });
    try {
      const res = await getCommercialSettlementDetail(kode);
      setCommDetailModal({ isOpen: true, loading: false, data: res });
    } catch (err) {
      toast(err.message || 'Gagal memuat rincian setoran pajak komersial', 'error');
      setCommDetailModal(EMPTY_COMM_DETAIL_MODAL());
    }
  };

  const handleOpenCommVoidModal = (s) => {
    if (!canWriteCommercialSettlement) return;
    if (s.status === 'Posted' && isPeriodLocked(s.tanggal)) {
      toast(`Dokumen ${s.kode} berada pada periode terkunci (${String(s.tanggal).slice(0, 7)}) dan tidak dapat di-void.`, 'error');
      return;
    }
    setCommVoidModal({
      isOpen: true,
      loading: false,
      kode: s.kode,
      status: s.status,
      reason: '',
    });
  };

  const handleConfirmCommVoid = async () => {
    const reason = (commVoidModal.reason || '').trim();
    if (!reason) {
      toast('Alasan pembatalan wajib diisi.', 'error');
      return;
    }
    setCommVoidModal((prev) => ({ ...prev, loading: true }));
    try {
      await voidCommercialSettlement(commVoidModal.kode, reason);
      toast(`Berkas ${commVoidModal.kode} berhasil dibatalkan.`, 'success');
      setCommVoidModal(EMPTY_COMM_VOID_MODAL());
      fetchCommercialSettlements();
    } catch (err) {
      toast(err.message || 'Gagal membatalkan setoran pajak komersial', 'error');
    } finally {
      setCommVoidModal((prev) => ({ ...prev, loading: false }));
    }
  };

  const isReadOnlyOnCurrentTab =
    (activeTab === 'settlement' && !canWritePayrollSettlement) ||
    (activeTab === 'commercial' && !canWriteCommercialSettlement);

  return (
    <div className="space-y-4 p-4">
      {/* Header & Tabs */}
      <div className="flex justify-between items-center flex-wrap gap-4 border-b border-[var(--color-border)] pb-3">
        <div>
          <h2 className="text-xl font-bold text-[var(--color-text)]">Modul Perpajakan &amp; Penyetoran Pajak</h2>
          <p className="text-xs text-[var(--color-muted)]">
            Penyetoran kewajiban pajak Payroll (PPh 21 &amp; BPJS), Pajak Komersial (PPN, PPh Potong/Pungut, PB1, UMKM Final), serta laporan Buku Besar.
          </p>
        </div>
        <div className="flex gap-2 items-center flex-wrap">
          {isReadOnlyOnCurrentTab && (
            <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-[var(--color-bg-subtle)] text-[var(--color-muted)] border border-[var(--color-border)]">
              Mode Baca Saja
            </span>
          )}
          {canViewPayroll && (
            <Button
              variant={activeTab === 'settlement' ? 'primary' : 'secondary'}
              onClick={() => setActiveTab('settlement')}
            >
              💳 Setoran PPh 21 &amp; BPJS (Payroll)
            </Button>
          )}
          {canViewCommercial && (
            <Button
              variant={activeTab === 'commercial' ? 'primary' : 'secondary'}
              onClick={() => setActiveTab('commercial')}
            >
              🏛️ Setoran Pajak Komersial
            </Button>
          )}
          {canViewRekap && (
            <Button
              variant={activeTab === 'rekap' ? 'primary' : 'secondary'}
              onClick={() => setActiveTab('rekap')}
            >
              📊 Laporan PPN &amp; PPh
            </Button>
          )}
        </div>
      </div>

      {/* Filter Periode */}
      <Card style={{ marginBottom: '16px' }}>
        <div style={{ display: 'flex', gap: '15px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>
              Tahun
            </label>
            <input
              type="text"
              className="input-field"
              value={year}
              onChange={(e) => setYear(e.target.value)}
              style={{ width: '100px' }}
            />
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>
              Bulan
            </label>
            <select
              className="input-field"
              value={month}
              onChange={(e) => setMonth(e.target.value)}
              style={{ width: '140px' }}
            >
              {Array.from({ length: 12 }).map((_, i) => (
                <option key={i + 1} value={(i + 1).toString().padStart(2, '0')}>
                  Bulan {i + 1}
                </option>
              ))}
            </select>
          </div>

          {activeTab === 'commercial' && (
            <div>
              <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>
                Jenis Pajak Komersial
              </label>
              <select
                className="input-field"
                value={commCategory}
                onChange={(e) => setCommCategory(e.target.value)}
                style={{ minWidth: '280px' }}
              >
                {COMMERCIAL_CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <Button
              variant="primary"
              onClick={
                activeTab === 'settlement'
                  ? fetchSettlements
                  : activeTab === 'commercial'
                  ? fetchCommercialSettlements
                  : fetchRekap
              }
              disabled={loading}
            >
              {loading ? 'Memuat...' : 'Tampilkan Data'}
            </Button>
          </div>

          {(activeTab === 'settlement' || activeTab === 'commercial') && (
            <div style={{ marginLeft: 'auto' }} className="flex items-center gap-2 flex-wrap">
              {selectedPeriodeStatus && (
                <span
                  className={`px-2.5 py-1 rounded text-xs font-semibold ${
                    isSelectedPeriodeLocked
                      ? 'bg-red-100 text-red-800 dark:bg-red-950/40 dark:text-red-300'
                      : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300'
                  }`}
                >
                  Periode {currentPeriode}: {selectedPeriodeStatus}
                </span>
              )}
              {activeTab === 'settlement' && canWritePayrollSettlement && (
                <Button variant="primary" onClick={handleOpenCreateModal}>
                  + Buat Setoran PPh 21 &amp; BPJS (Payroll)
                </Button>
              )}
              {activeTab === 'commercial' && canWriteCommercialSettlement && (
                <Button variant="primary" onClick={handleOpenCommCreateModal}>
                  + Buat Setoran {COMMERCIAL_CAT_LABELS[commCategory] || commCategory}
                </Button>
              )}
            </div>
          )}
        </div>
      </Card>

      {/* ── TAB 1: SETORAN PPH 21 & BPJS (PAYROLL) ─────────────────────────────── */}
      {activeTab === 'settlement' && canViewPayroll && (
        <div className="space-y-4">
          <Card>
            <div className="flex justify-between items-center mb-3">
              <div>
                <h3 className="font-semibold text-[var(--color-text)]">
                  Daftar Dokumen Setoran PPh 21 &amp; BPJS (Payroll) Masa {currentPeriode}
                </h3>
                <p className="text-xs text-[var(--color-muted)]">
                  Cakupan setoran: pemotongan PPh 21 dan iuran BPJS Kesehatan / Ketenagakerjaan dari dokumen Gaji &amp; Upah berstatus Posted.
                </p>
              </div>
              <span className="text-xs text-[var(--color-muted)]">
                Total Dokumen: {settlements.length}
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left border-collapse">
                <thead>
                  <tr className="border-b border-[var(--color-border)] text-[var(--color-muted)] text-xs uppercase bg-[var(--color-bg-subtle)]">
                    <th className="p-2.5">No. Dokumen</th>
                    <th className="p-2.5">Tanggal</th>
                    <th className="p-2.5">Keterangan</th>
                    <th className="p-2.5">Sumber Rekening Bank</th>
                    <th className="p-2.5 text-right">Total Setoran</th>
                    <th className="p-2.5">Ref Jurnal</th>
                    <th className="p-2.5">NTPN / Billing</th>
                    <th className="p-2.5 text-center">Status</th>
                    <th className="p-2.5 text-right">Aksi</th>
                  </tr>
                </thead>
                <tbody>
                  {settlements.length === 0 ? (
                    <tr>
                      <td colSpan="9" className="p-6 text-center text-[var(--color-muted)]">
                        Belum ada dokumen penyetoran pajak payroll untuk periode {currentPeriode}.
                      </td>
                    </tr>
                  ) : (
                    settlements.map((s) => (
                      <tr key={s.kode} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-subtle)]">
                        <td className="p-2.5 font-mono font-medium text-[var(--color-text)]">{s.kode}</td>
                        <td className="p-2.5">{s.tanggal}</td>
                        <td className="p-2.5 max-w-[200px] truncate" title={s.keterangan}>
                          {s.keterangan || '-'}
                        </td>
                        <td className="p-2.5">
                          {s.bank_nama ? (
                            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs bg-[var(--color-blue-subtle)] text-[var(--color-blue)] font-medium">
                              🏦 {s.bank_nama} ({s.no_rekening})
                            </span>
                          ) : (
                            <span className="text-[var(--color-muted)] text-xs italic">Belum Dipilih (Draft)</span>
                          )}
                        </td>
                        <td className="p-2.5 text-right font-medium text-[var(--color-text)]">
                          {formatUang(s.grand_total)}
                        </td>
                        <td className="p-2.5 font-mono text-xs">
                          {s.journal_ref_posting_kode ? (
                            <span className="px-1.5 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                              {s.journal_ref_posting_kode}
                            </span>
                          ) : (
                            <span className="text-[var(--color-muted)]">-</span>
                          )}
                        </td>
                        <td className="p-2.5 font-mono text-xs">
                          {s.ntpn_billing || s.link_01 ? (
                            <span className="px-1.5 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                              {s.ntpn_billing || s.link_01}
                            </span>
                          ) : (
                            <span className="text-[var(--color-muted)]">-</span>
                          )}
                        </td>
                        <td className="p-2.5 text-center">
                          <span
                            className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                              s.status === 'Posted'
                                ? 'bg-green-100 text-green-800'
                                : s.status === 'Draft'
                                ? 'bg-amber-100 text-amber-800'
                                : 'bg-gray-100 text-gray-800'
                            }`}
                          >
                            {s.status}
                          </span>
                        </td>
                        <td className="p-2.5 text-right space-x-1.5">
                          <Button size="small" variant="secondary" onClick={() => handleViewDetail(s.kode)}>
                            Rincian
                          </Button>
                          {canWritePayrollSettlement && s.status === 'Draft' && (
                            <>
                              <Button size="small" variant="primary" onClick={() => handleOpenExecModal(s)}>
                                💳 Eksekusi Setor
                              </Button>
                              <Button size="small" variant="danger" onClick={() => handleOpenVoidModal(s)}>
                                Batal
                              </Button>
                            </>
                          )}
                          {canWritePayrollSettlement && s.status === 'Posted' && (
                            <Button
                              size="small"
                              variant="danger"
                              disabled={isPeriodLocked(s.tanggal)}
                              title={isPeriodLocked(s.tanggal) ? 'Periode dokumen sudah terkunci' : 'Batalkan (Void)'}
                              onClick={() => handleOpenVoidModal(s)}
                            >
                              Void
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {/* ── TAB 2: SETORAN PAJAK KOMERSIAL (T-14 / K-17) ───────────────────────── */}
      {activeTab === 'commercial' && canViewCommercial && (
        <div className="space-y-4">
          <Card>
            <div className="flex justify-between items-center mb-3 flex-wrap gap-2">
              <div>
                <h3 className="font-semibold text-[var(--color-text)]">
                  Daftar Dokumen Setoran {COMMERCIAL_CAT_LABELS[commCategory] || commCategory} — Masa {currentPeriode}
                </h3>
                <p className="text-xs text-[var(--color-muted)]">
                  Cakupan terpisah dari Payroll: PPN Kurang Bayar (PKP), PPh Potong/Pungut Pembelian (23/4(2)/21 Vendor), PB1 Penjualan/POS, dan PPh Final UMKM 0,5%.
                </p>
              </div>
              <span className="text-xs text-[var(--color-muted)]">
                Total Dokumen: {commSettlements.length}
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left border-collapse">
                <thead>
                  <tr className="border-b border-[var(--color-border)] text-[var(--color-muted)] text-xs uppercase bg-[var(--color-bg-subtle)]">
                    <th className="p-2.5">No. Dokumen</th>
                    <th className="p-2.5">Tanggal</th>
                    <th className="p-2.5">Kategori</th>
                    <th className="p-2.5">Keterangan</th>
                    <th className="p-2.5">Sumber Rekening Bank</th>
                    <th className="p-2.5 text-right">Total Setoran</th>
                    <th className="p-2.5">Ref Jurnal</th>
                    <th className="p-2.5">NTPN / Billing</th>
                    <th className="p-2.5 text-center">Status</th>
                    <th className="p-2.5 text-right">Aksi</th>
                  </tr>
                </thead>
                <tbody>
                  {commSettlements.length === 0 ? (
                    <tr>
                      <td colSpan="10" className="p-6 text-center text-[var(--color-muted)]">
                        Belum ada dokumen setoran {COMMERCIAL_CAT_LABELS[commCategory] || commCategory} untuk masa {currentPeriode}.
                      </td>
                    </tr>
                  ) : (
                    commSettlements.map((s) => (
                      <tr key={s.kode} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-subtle)]">
                        <td className="p-2.5 font-mono font-medium text-[var(--color-text)]">{s.kode}</td>
                        <td className="p-2.5">{s.tanggal}</td>
                        <td className="p-2.5">
                          <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-100 text-blue-800 dark:bg-blue-950/40 dark:text-blue-200">
                            {COMMERCIAL_CAT_LABELS[s.category] || s.category}
                          </span>
                        </td>
                        <td className="p-2.5 max-w-[200px] truncate" title={s.keterangan}>
                          {s.keterangan || '-'}
                        </td>
                        <td className="p-2.5">
                          {s.bank_nama ? (
                            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs bg-[var(--color-blue-subtle)] text-[var(--color-blue)] font-medium">
                              🏦 {s.bank_nama} ({s.no_rekening})
                            </span>
                          ) : (
                            <span className="text-[var(--color-muted)] text-xs italic">Belum Dipilih (Draft)</span>
                          )}
                        </td>
                        <td className="p-2.5 text-right font-medium text-[var(--color-text)]">
                          {formatUang(s.grand_total)}
                        </td>
                        <td className="p-2.5 font-mono text-xs">
                          {s.journal_ref_posting_kode ? (
                            <span className="px-1.5 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                              {s.journal_ref_posting_kode}
                            </span>
                          ) : (
                            <span className="text-[var(--color-muted)]">-</span>
                          )}
                        </td>
                        <td className="p-2.5 font-mono text-xs">
                          {s.ntpn_billing || s.link_01 ? (
                            <span className="px-1.5 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                              {s.ntpn_billing || s.link_01}
                            </span>
                          ) : (
                            <span className="text-[var(--color-muted)]">-</span>
                          )}
                        </td>
                        <td className="p-2.5 text-center">
                          <span
                            className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                              s.status === 'Posted'
                                ? 'bg-green-100 text-green-800'
                                : s.status === 'Draft'
                                ? 'bg-amber-100 text-amber-800'
                                : 'bg-gray-100 text-gray-800'
                            }`}
                          >
                            {s.status}
                          </span>
                        </td>
                        <td className="p-2.5 text-right space-x-1.5">
                          <Button size="small" variant="secondary" onClick={() => handleViewCommDetail(s.kode)}>
                            Rincian
                          </Button>
                          {canWriteCommercialSettlement && s.status === 'Draft' && (
                            <>
                              <Button size="small" variant="primary" onClick={() => handleOpenCommExecModal(s)}>
                                💳 Eksekusi Setor
                              </Button>
                              <Button size="small" variant="danger" onClick={() => handleOpenCommVoidModal(s)}>
                                Batal
                              </Button>
                            </>
                          )}
                          {canWriteCommercialSettlement && s.status === 'Posted' && (
                            <Button
                              size="small"
                              variant="danger"
                              disabled={isPeriodLocked(s.tanggal)}
                              title={isPeriodLocked(s.tanggal) ? 'Periode dokumen sudah terkunci' : 'Batalkan (Void)'}
                              onClick={() => handleOpenCommVoidModal(s)}
                            >
                              Void
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {/* ── TAB 3: LAPORAN PPN & PPH ───────────────────────────────────────────── */}
      {activeTab === 'rekap' && canViewRekap && rekapData && (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '20px', marginBottom: '20px' }}>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPN Masukan</h4>
              <h2 style={{ margin: 0, color: 'var(--blue)' }}>{formatUang(rekapData.ppn_masukan)}</h2>
            </Card>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPN Keluaran</h4>
              <h2 style={{ margin: 0, color: 'var(--purple)' }}>{formatUang(rekapData.ppn_keluaran)}</h2>
            </Card>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPN Kurang/Lebih Bayar</h4>
              <h2 style={{ margin: 0, color: rekapData.ppn_kurang_lebih > 0 ? 'var(--red)' : 'var(--green)' }}>
                {formatUang(rekapData.ppn_kurang_lebih)}
              </h2>
            </Card>
          </div>

          {rekapData.tax_regime === 'UMKM_FINAL' && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '20px', marginBottom: '20px' }}>
              <Card>
                <div className="flex items-center justify-between mb-2">
                  <h4 style={{ margin: 0, color: 'var(--text-muted)', fontWeight: 500 }}>Omzet Penjualan Usaha</h4>
                  <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                    rekapData.sumber_omzet === 'SUBLEDGER_FAKTUR'
                      ? 'bg-blue-100 text-blue-800'
                      : rekapData.sumber_omzet === 'GL_PENDAPATAN'
                      ? 'bg-amber-100 text-amber-800'
                      : 'bg-slate-100 text-slate-700'
                  }`}>
                    {rekapData.sumber_omzet === 'SUBLEDGER_FAKTUR'
                      ? 'Faktur (Subledger)'
                      : rekapData.sumber_omzet === 'GL_PENDAPATAN'
                      ? 'Buku Besar (GL)'
                      : 'Nihil'}
                  </span>
                </div>
                <h2 style={{ margin: 0, color: 'var(--blue)' }}>{formatUang(rekapData.omzet_bruto)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                  Faktur — Bruto: {formatUang(rekapData.omzet_bruto_faktur ?? 0)} | Diskon: {formatUang(rekapData.diskon_faktur ?? 0)} | Netto: {formatUang(rekapData.omzet_netto_faktur ?? 0)}
                </div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>
                  Pendapatan GL total: {formatUang(rekapData.total_pendapatan_gl ?? 0)} | Netto faktur: {formatUang(rekapData.omzet_netto_faktur ?? 0)}
                </div>
                <div style={{ fontSize: '10px', color: Number(rekapData.selisih_pendapatan_gl_subledger ?? 0) < 0 ? 'var(--red)' : 'var(--text-muted)', marginTop: '2px' }}>
                  Selisih (GL − omzet konstruksi − netto faktur): {formatUang(rekapData.selisih_pendapatan_gl_subledger ?? 0)}
                </div>
              </Card>
              <Card>
                <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>
                  PPh Final {rekapData.tarif_umkm_persen != null ? `${rekapData.tarif_umkm_persen}% ` : ''}Terutang
                </h4>
                <h2 style={{ margin: 0, color: 'var(--purple)' }}>{formatUang(rekapData.pph_final_umkm_terutang)}</h2>
              </Card>
              <Card>
                <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPh Final UMKM Disetor</h4>
                <h2 style={{ margin: 0, color: 'var(--green)' }}>{formatUang(rekapData.pph_final_umkm_dibayar)}</h2>
              </Card>
            </div>
          )}

          {rekapData.tax_regime === 'UMKM_FINAL' && rekapData.entity_legal_type === 'PRIBADI' && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '20px', marginBottom: '20px' }}>
              <Card>
                <div className="flex items-center justify-between mb-2">
                  <h4 style={{ margin: 0, color: 'var(--text-muted)', fontWeight: 500 }}>Bebas Pajak Bulan Ini (PP 55/2022)</h4>
                  <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-100 text-emerald-800">
                    {rekapData.ambang_fasilitas_tahunan ? `Batas ${formatUang(rekapData.ambang_fasilitas_tahunan)}` : 'PP 55/2022'}
                  </span>
                </div>
                <h2 style={{ margin: 0, color: 'var(--green)' }}>{formatUang(rekapData.omzet_bebas_fasilitas)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Pembebasan pajak bulan berjalan</div>
              </Card>
              <Card>
                <div className="flex items-center justify-between mb-2">
                  <h4 style={{ margin: 0, color: 'var(--text-muted)', fontWeight: 500 }}>Sisa Kuota Bebas Pajak Tahunan</h4>
                  <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-100 text-blue-800">Akumulasi YTD</span>
                </div>
                <h2 style={{ margin: 0, color: 'var(--blue)' }}>{formatUang(rekapData.sisa_fasilitas_tahunan ?? 0)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Sisa batas omzet tidak kena pajak tahun ini</div>
              </Card>
              <Card>
                <div className="flex items-center justify-between mb-2">
                  <h4 style={{ margin: 0, color: 'var(--text-muted)', fontWeight: 500 }}>Dasar Pengenaan Pajak (Kena PPh)</h4>
                  <span className="px-2 py-0.5 rounded text-xs font-semibold bg-purple-100 text-purple-800">
                    Tarif {rekapData.tarif_umkm_persen != null ? `${rekapData.tarif_umkm_persen}%` : '-'}
                  </span>
                </div>
                <h2 style={{ margin: 0, color: 'var(--purple)' }}>{formatUang(rekapData.omzet_kena_pajak)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Bagian omzet yang terutang PPh</div>
              </Card>
            </div>
          )}

          {rekapData.tax_regime === 'KONSTRUKSI_FINAL' && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '20px', marginBottom: '20px' }}>
              <Card>
                <div className="flex items-center justify-between mb-2">
                  <h4 style={{ margin: 0, color: 'var(--text-muted)', fontWeight: 500 }}>Omzet Termin Konstruksi</h4>
                  <span className="px-2 py-0.5 rounded text-xs font-semibold bg-amber-100 text-amber-800">PP 9/2022 Konstruksi</span>
                </div>
                <h2 style={{ margin: 0, color: 'var(--blue)' }}>{formatUang(rekapData.omzet_konstruksi)}</h2>
              </Card>
              <Card>
                <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPh Final Dipotong Klien</h4>
                <h2 style={{ margin: 0, color: 'var(--purple)' }}>{formatUang(rekapData.pph_final_konstruksi_klien)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Akun: {rekapData.akun_beban_pph_final_konstruksi || '-'}</div>
              </Card>
              <Card>
                <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPh Final Dipotong dari Subkon</h4>
                <h2 style={{ margin: 0, color: 'var(--green)' }}>{formatUang(rekapData.pph_final_konstruksi_subkon)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Akun: {rekapData.akun_hutang_pph_final_konstruksi || '-'}</div>
              </Card>
            </div>
          )}

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '20px', marginBottom: '20px' }}>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPh Terutang</h4>
              <h2 style={{ margin: 0, color: 'var(--blue)' }}>{formatUang(rekapData.pph_terutang)}</h2>
            </Card>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPh Dibayar</h4>
              <h2 style={{ margin: 0, color: 'var(--purple)' }}>{formatUang(rekapData.pph_dibayar)}</h2>
            </Card>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>PPh Kurang/Lebih Bayar</h4>
              <h2 style={{ margin: 0, color: rekapData.pph_kurang_lebih > 0 ? 'var(--red)' : 'var(--green)' }}>
                {formatUang(rekapData.pph_kurang_lebih)}
              </h2>
            </Card>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
            <Card>
              <h3 style={{ marginBottom: '15px' }}>Detail PPN</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead>
                    <tr>
                      <th>COA</th>
                      <th>Nama Akun</th>
                      <th style={{ textAlign: 'right' }}>Debit</th>
                      <th style={{ textAlign: 'right' }}>Kredit</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rekapData.ppn && rekapData.ppn.length > 0 ? (
                      rekapData.ppn.map((row, idx) => (
                        <tr key={idx}>
                          <td>{row.coa_kode}</td>
                          <td>{row.nama}</td>
                          <td style={{ textAlign: 'right' }}>{formatUang(row.debit)}</td>
                          <td style={{ textAlign: 'right' }}>{formatUang(row.kredit)}</td>
                        </tr>
                      ))
                    ) : (
                      <tr><td colSpan="4" style={{ textAlign: 'center' }}>Tidak ada data</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card>
              <h3 style={{ marginBottom: '15px' }}>Detail PPh</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead>
                    <tr>
                      <th>COA</th>
                      <th>Nama Akun</th>
                      <th style={{ textAlign: 'right' }}>Debit</th>
                      <th style={{ textAlign: 'right' }}>Kredit</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rekapData.pph && rekapData.pph.length > 0 ? (
                      rekapData.pph.map((row, idx) => (
                        <tr key={idx}>
                          <td>{row.coa_kode}</td>
                          <td>{row.nama}</td>
                          <td style={{ textAlign: 'right' }}>{formatUang(row.debit)}</td>
                          <td style={{ textAlign: 'right' }}>{formatUang(row.kredit)}</td>
                        </tr>
                      ))
                    ) : (
                      <tr><td colSpan="4" style={{ textAlign: 'center' }}>Tidak ada data</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        </>
      )}

      {/* ── MODAL BUAT SETORAN PAYROLL ────────────────────────────────────────── */}
      {createModal.isOpen && (
        <Modal
          isOpen={createModal.isOpen}
          title={`Buat Berkas Penyetoran Pajak & BPJS (${currentPeriode})`}
          onClose={() => setCreateModal((prev) => ({ ...prev, isOpen: false }))}
        >
          <div className="space-y-4">
            {createModal.loading && !createModal.previewData ? (
              <div className="p-6 text-center text-[var(--color-muted)]">Mengkalkulasi kewajiban pajak...</div>
            ) : (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 bg-[var(--color-bg-subtle)] p-3 rounded-lg border border-[var(--color-border)]">
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Personel</span>
                    <strong className="text-sm">{createModal.previewData?.metrics?.total_personel || 0} Orang</strong>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Total PPh 21</span>
                    <strong className="text-sm text-[var(--color-blue)]">
                      {formatUang(createModal.previewData?.metrics?.total_pph21)}
                    </strong>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">BPJS Kesehatan</span>
                    <strong className="text-sm text-[var(--color-green)]">
                      {formatUang(createModal.previewData?.metrics?.total_bpjs_kes)}
                    </strong>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">BPJS Ketenagakerjaan</span>
                    <strong className="text-sm text-[var(--color-purple)]">
                      {formatUang(createModal.previewData?.metrics?.total_bpjs_tk)}
                    </strong>
                  </div>
                </div>

                <div className="p-2.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)] flex justify-between items-center">
                  <span className="font-semibold text-sm">Grand Total Penyetoran:</span>
                  <strong className="text-base text-[var(--color-red)]">
                    {formatUang(createModal.previewData?.metrics?.grand_total)}
                  </strong>
                </div>

                {(createModal.previewData?.metrics?.total_pph21_refund > 0 || createModal.previewData?.metrics?.excess_pph21_refund > 0) && (
                  <div className="p-2.5 rounded border border-blue-300 dark:border-blue-800 bg-blue-50 dark:bg-blue-950/30 text-xs text-blue-900 dark:text-blue-200 space-y-1">
                    <div>
                      <strong>Kompensasi Lebih Bayar PPh 21:</strong> PPh 21 Bruto{' '}
                      <strong>{formatUang(createModal.previewData?.metrics?.total_pph21_gross)}</strong> dikompensasi pengembalian{' '}
                      <strong>{formatUang(createModal.previewData?.metrics?.total_pph21_refund)}</strong> sehingga neto setoran menjadi{' '}
                      <strong>{formatUang(createModal.previewData?.metrics?.total_pph21)}</strong>.
                    </div>
                    {createModal.previewData?.metrics?.excess_pph21_refund > 0 && (
                      <div>
                        Sisa kelebihan kompensasi sebesar{' '}
                        <strong>{formatUang(createModal.previewData?.metrics?.excess_pph21_refund)}</strong> tidak dapat dikurangkan melebihi tagihan nol pada periode ini.
                      </div>
                    )}
                  </div>
                )}

                {Array.isArray(createModal.previewData?.unconsolidated_weekly_kodes) && createModal.previewData.unconsolidated_weekly_kodes.length > 0 && (
                  <div className="p-2.5 rounded border border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-950/30 text-xs text-amber-900 dark:text-amber-200">
                    <strong>Perhatian Gaji Mingguan:</strong> Terdapat{' '}
                    <strong>{createModal.previewData.unconsolidated_weekly_kodes.length}</strong> dokumen gaji mingguan pada periode ini yang belum dikonsolidasi ke gaji bulanan:{' '}
                    <span className="font-mono">{createModal.previewData.unconsolidated_weekly_kodes.join(', ')}</span>.
                  </div>
                )}

                <div className="space-y-3">
                  <div>
                    <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Tanggal Dokumen</label>
                    <input
                      type="date"
                      className="input-field w-full"
                      value={createModal.tanggal}
                      onChange={(e) => setCreateModal((prev) => ({ ...prev, tanggal: e.target.value }))}
                    />
                    {isCreateDateLocked && (
                      <p className="text-[11px] text-[var(--color-red)] mt-1">
                        Periode untuk tanggal {createModal.tanggal} berstatus terkunci ({getPeriodStatus(createModal.tanggal)}). Pilih tanggal pada periode terbuka.
                      </p>
                    )}
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Keterangan / Referensi</label>
                    <input
                      type="text"
                      className="input-field w-full"
                      value={createModal.keterangan}
                      onChange={(e) => setCreateModal((prev) => ({ ...prev, keterangan: e.target.value }))}
                    />
                  </div>

                  <div className="pt-2 border-t border-[var(--color-border)]">
                    <label className="flex items-center gap-2 cursor-pointer text-sm font-medium">
                      <input
                        type="checkbox"
                        checked={createModal.isDirectPost}
                        onChange={(e) => setCreateModal((prev) => ({ ...prev, isDirectPost: e.target.checked }))}
                      />
                      <span>Langsung Eksekusi Penyetoran via Bank (Posted)</span>
                    </label>
                  </div>

                  {createModal.isDirectPost && (
                    <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-subtle)] space-y-2">
                      <label className="block text-xs font-semibold text-[var(--color-text)]">
                        Pilih Rekening Bank Penyetor *
                      </label>
                      <SearchableSelect
                        options={bankOptions}
                        value={createModal.bankAccountKode}
                        onChange={(val) => setCreateModal((prev) => ({ ...prev, bankAccountKode: val }))}
                        placeholder="-- Pilih Rekening Bank Operasional --"
                      />
                      {!createModal.bankAccountKode && (
                        <p className="text-[11px] text-[var(--color-red)]">
                          Wajib memilih rekening bank untuk pemotongan saldo kas perusahaan.
                        </p>
                      )}
                      <div>
                        <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                          Nomor Transaksi Penerimaan Negara (NTPN) / Kode Billing
                        </label>
                        <input
                          type="text"
                          className="input-field w-full"
                          placeholder="Contoh: 1234567890ABCDEF (opsional)"
                          value={createModal.ntpnBilling}
                          onChange={(e) => setCreateModal((prev) => ({ ...prev, ntpnBilling: e.target.value }))}
                        />
                      </div>
                    </div>
                  )}
                </div>

                <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
                  <Button variant="secondary" onClick={() => setCreateModal((prev) => ({ ...prev, isOpen: false }))}>
                    Batal
                  </Button>
                  <Button
                    variant="primary"
                    disabled={
                      createModal.loading ||
                      isCreateDateLocked ||
                      (createModal.previewData?.lines?.length || 0) === 0 ||
                      (createModal.isDirectPost && !createModal.bankAccountKode)
                    }
                    onClick={handleSubmitCreate}
                  >
                    {createModal.loading
                      ? 'Menyimpan...'
                      : createModal.isDirectPost
                      ? '💳 Setor via Bank Sekarang'
                      : 'Simpan Berkas Draft'}
                  </Button>
                </div>
              </>
            )}
          </div>
        </Modal>
      )}

      {/* ── MODAL EKSEKUSI PAYROLL (DRAFT -> POSTED) ──────────────────────────── */}
      {execModal.isOpen && (
        <Modal
          isOpen={execModal.isOpen}
          title={`Eksekusi Penyetoran Bank: ${execModal.settlement?.kode}`}
          onClose={() => setExecModal((prev) => ({ ...prev, isOpen: false }))}
        >
          <div className="space-y-4">
            <div className="p-3 bg-[var(--color-bg-subtle)] rounded-lg border border-[var(--color-border)] flex justify-between items-center">
              <div>
                <span className="text-xs text-[var(--color-muted)] block">Nominal Tagihan Billing</span>
                <strong className="text-base text-[var(--color-red)]">
                  {formatUang(execModal.settlement?.grand_total)}
                </strong>
              </div>
              <span className="text-xs px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-semibold">
                Status: Draft
              </span>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Rekening Bank Penyetor *
                </label>
                <SearchableSelect
                  options={bankOptions}
                  value={execModal.bankAccountKode}
                  onChange={(val) => setExecModal((prev) => ({ ...prev, bankAccountKode: val }))}
                  placeholder="-- Pilih Rekening Bank --"
                />
                {!execModal.bankAccountKode && (
                  <p className="text-[11px] text-[var(--color-red)] mt-1">
                    Rekening bank penyetor wajib dipilih untuk mencatat kredit jurnal kas bank.
                  </p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Tanggal Bayar / NTPN
                </label>
                <input
                  type="date"
                  className="input-field w-full"
                  value={execModal.tanggal}
                  onChange={(e) => setExecModal((prev) => ({ ...prev, tanggal: e.target.value }))}
                />
                {isExecDateLocked && (
                  <p className="text-[11px] text-[var(--color-red)] mt-1">
                    Periode untuk tanggal bayar {execModal.tanggal} berstatus terkunci ({getPeriodStatus(execModal.tanggal)}).
                  </p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Nomor Transaksi Penerimaan Negara (NTPN) / Kode Billing
                </label>
                <input
                  type="text"
                  className="input-field w-full"
                  placeholder="Contoh: 1234567890ABCDEF"
                  value={execModal.ntpnBilling}
                  onChange={(e) => setExecModal((prev) => ({ ...prev, ntpnBilling: e.target.value }))}
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
              <Button variant="secondary" onClick={() => setExecModal((prev) => ({ ...prev, isOpen: false }))}>
                Tutup
              </Button>
              <Button
                variant="primary"
                disabled={execModal.loading || isExecDateLocked || !execModal.bankAccountKode}
                onClick={handleSubmitExec}
              >
                {execModal.loading ? 'Memproses...' : '💳 Konfirmasi Pelunasan Bank'}
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {/* ── MODAL RINCIAN PAYROLL ─────────────────────────────────────────────── */}
      {detailModal.isOpen && (
        <Modal
          isOpen={detailModal.isOpen}
          title={`Rincian Penyetoran Pajak: ${detailModal.data?.kode || ''}`}
          onClose={() => setDetailModal({ isOpen: false, loading: false, data: null })}
        >
          <div className="space-y-4 flex flex-col max-h-[75vh]">
            {detailModal.loading || !detailModal.data ? (
              <div className="p-6 text-center text-[var(--color-muted)]">Memuat rincian berkas...</div>
            ) : (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 bg-[var(--color-bg-subtle)] p-3 rounded-lg border border-[var(--color-border)]">
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Status</span>
                    <strong className="text-sm font-semibold">{detailModal.data.status}</strong>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Bank Penyetor</span>
                    <span className="text-xs font-medium block truncate">
                      {detailModal.data.bank_nama
                        ? `${detailModal.data.bank_nama} (${detailModal.data.no_rekening})`
                        : '-'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Jurnal Ref</span>
                    <span className="text-xs font-mono">{detailModal.data.journal_ref_posting_kode || '-'}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">NTPN / Billing</span>
                    <span className="text-xs font-mono">
                      {detailModal.data.ntpn_billing || detailModal.data.link_01 || '-'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Total Nilai</span>
                    <strong className="text-sm text-[var(--color-red)]">
                      {formatUang(detailModal.data.metrics?.grand_total)}
                    </strong>
                  </div>
                </div>

                <div className="flex-1 overflow-y-auto min-h-0 border border-[var(--color-border)] rounded-lg">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-[var(--color-bg-subtle)] sticky top-0 border-b border-[var(--color-border)]">
                      <tr>
                        <th className="p-2">Personel</th>
                        <th className="p-2">Kategori</th>
                        <th className="p-2 text-right">Bruto</th>
                        <th className="p-2 text-right">PPh 21</th>
                        <th className="p-2 text-right">BPJS Kes</th>
                        <th className="p-2 text-right">BPJS TK</th>
                        <th className="p-2 text-right">Total Setor</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detailModal.data.lines?.map((line, idx) => (
                        <tr key={idx} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-subtle)]">
                          <td className="p-2 font-medium">
                            {line.person_nama || line.person_kode}
                            <span className="block text-[10px] text-[var(--color-muted)]">{line.person_kode}</span>
                          </td>
                          <td className="p-2">{line.kat_emp}</td>
                          <td className="p-2 text-right">{formatUang(line.nominal_bruto)}</td>
                          <td className="p-2 text-right font-medium text-[var(--color-blue)]">
                            {formatUang(line.pot_pph21)}
                          </td>
                          <td className="p-2 text-right font-medium text-[var(--color-green)]">
                            {formatUang(line.pot_bpjs_kes + line.beban_bpjs_kes_er)}
                          </td>
                          <td className="p-2 text-right font-medium text-[var(--color-purple)]">
                            {formatUang(line.pot_bpjs_tk + line.beban_bpjs_tk_er)}
                          </td>
                          <td className="p-2 text-right font-bold text-[var(--color-text)]">
                            {formatUang(line.total_setor)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex justify-end pt-2 border-t border-[var(--color-border)]">
                  <Button
                    variant="secondary"
                    onClick={() => setDetailModal({ isOpen: false, loading: false, data: null })}
                  >
                    Tutup Rincian
                  </Button>
                </div>
              </>
            )}
          </div>
        </Modal>
      )}

      {/* ── MODAL VOID PAYROLL ────────────────────────────────────────────────── */}
      {voidModal.isOpen && (
        <Modal
          isOpen={voidModal.isOpen}
          title={
            voidModal.status === 'Posted'
              ? `Void & Reversal Jurnal Setoran: ${voidModal.kode}`
              : `Batalkan Berkas Draft: ${voidModal.kode}`
          }
          onClose={() => !voidModal.loading && setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' })}
        >
          <div className="space-y-4">
            <p className="text-xs text-[var(--color-muted)]">
              {voidModal.status === 'Posted'
                ? 'Tindakan ini akan membatalkan dokumen setoran pajak secara non-destructive dan membuat jurnal pembalik resmi di Buku Besar.'
                : 'Tindakan ini akan membatalkan berkas draft sehingga potongan gaji/upah terkait dapat dimasukkan kembali ke berkas setoran baru.'}
            </p>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                Alasan Pembatalan *
              </label>
              <textarea
                rows={3}
                className="input-field w-full"
                placeholder="Tuliskan alasan pembatalan (wajib diisi)..."
                value={voidModal.reason}
                onChange={(e) => setVoidModal((prev) => ({ ...prev, reason: e.target.value }))}
              />
            </div>
            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
              <Button
                variant="secondary"
                disabled={voidModal.loading}
                onClick={() => setVoidModal({ isOpen: false, loading: false, kode: '', status: '', reason: '' })}
              >
                Batal
              </Button>
              <Button
                variant="danger"
                disabled={voidModal.loading || !voidModal.reason.trim()}
                onClick={handleConfirmVoid}
              >
                {voidModal.loading ? 'Memproses...' : 'Konfirmasi Pembatalan'}
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {/* ── MODAL BUAT SETORAN PAJAK KOMERSIAL ────────────────────────────────── */}
      {commCreateModal.isOpen && (
        <Modal
          isOpen={commCreateModal.isOpen}
          title={`Buat Setoran ${COMMERCIAL_CAT_LABELS[commCategory] || commCategory} (${currentPeriode})`}
          onClose={() => setCommCreateModal(EMPTY_COMM_CREATE_MODAL())}
        >
          <div className="space-y-4 flex flex-col">
            {commCreateModal.loading && !commCreateModal.previewData ? (
              <div className="p-6 text-center text-[var(--color-muted)]">Mengkalkulasi kewajiban pajak komersial...</div>
            ) : (
              <>
                {commCreateModal.previewData?.block_reason && (
                  <div className="p-3 rounded-lg border border-amber-300 dark:border-amber-700 bg-amber-50 dark:bg-amber-950/30 text-xs text-amber-900 dark:text-amber-200">
                    <strong>Informasi:</strong> {commCreateModal.previewData.block_reason}
                  </div>
                )}

                {commCategory === 'PPN' && (
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 bg-[var(--color-bg-subtle)] p-3 rounded-lg border border-[var(--color-border)]">
                    <div>
                      <span className="text-[10px] text-[var(--color-muted)] uppercase block">PPN Keluaran</span>
                      <strong className="text-sm text-[var(--color-purple)]">
                        {formatUang(commCreateModal.previewData?.metrics?.ppn_keluaran)}
                      </strong>
                    </div>
                    <div>
                      <span className="text-[10px] text-[var(--color-muted)] uppercase block">PPN Masukan</span>
                      <strong className="text-sm text-[var(--color-blue)]">
                        {formatUang(commCreateModal.previewData?.metrics?.ppn_masukan)}
                      </strong>
                    </div>
                    <div>
                      <span className="text-[10px] text-[var(--color-muted)] uppercase block">
                        Status ({commCreateModal.previewData?.status_ppn || '-'})
                      </span>
                      <strong className="text-sm text-[var(--color-red)]">
                        {formatUang(commCreateModal.previewData?.metrics?.kurang_bayar)}
                      </strong>
                    </div>
                  </div>
                )}

                {commCategory === 'UMKM_FINAL' && (
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 bg-[var(--color-bg-subtle)] p-3 rounded-lg border border-[var(--color-border)]">
                    <div>
                      <span className="text-[10px] text-[var(--color-muted)] uppercase block">Omzet Netto</span>
                      <strong className="text-xs">{formatUang(commCreateModal.previewData?.metrics?.omzet_komersial)}</strong>
                    </div>
                    <div>
                      <span className="text-[10px] text-[var(--color-muted)] uppercase block">Kena Pajak</span>
                      <strong className="text-xs">{formatUang(commCreateModal.previewData?.metrics?.omzet_kena_pajak)}</strong>
                    </div>
                    <div>
                      <span className="text-[10px] text-[var(--color-muted)] uppercase block">Dipotong Pelanggan</span>
                      <strong className="text-xs text-[var(--color-blue)]">
                        {formatUang(commCreateModal.previewData?.metrics?.sudah_dipotong_pelanggan)}
                      </strong>
                    </div>
                    <div>
                      <span className="text-[10px] text-[var(--color-muted)] uppercase block">Sisa Setor Sendiri</span>
                      <strong className="text-sm text-[var(--color-red)]">
                        {formatUang(commCreateModal.previewData?.metrics?.grand_total)}
                      </strong>
                    </div>
                  </div>
                )}

                {(commCategory === 'PPH_AP' || commCategory === 'PB1') && (
                  <div className="space-y-2">
                    {Array.isArray(commCreateModal.previewData?.by_coa) && commCreateModal.previewData.by_coa.length > 0 && (
                      <div className="flex flex-wrap gap-2">
                        {commCreateModal.previewData.by_coa.map((b) => (
                          <span
                            key={b.coa_kode}
                            className="px-2.5 py-1 rounded text-xs bg-[var(--color-bg-subtle)] border border-[var(--color-border)] font-mono"
                          >
                            {b.coa_kode} ({b.coa_nama || '-'}): <strong>{formatUang(b.total)}</strong>
                          </span>
                        ))}
                      </div>
                    )}
                    <div className="max-h-56 overflow-y-auto border border-[var(--color-border)] rounded-lg">
                      <table className="w-full text-xs text-left">
                        <thead className="bg-[var(--color-bg-subtle)] sticky top-0 border-b border-[var(--color-border)]">
                          <tr>
                            <th className="p-2 w-8 text-center">Pilih</th>
                            <th className="p-2">Dokumen</th>
                            <th className="p-2">Mitra</th>
                            <th className="p-2">Tarif / COA</th>
                            <th className="p-2 text-right">DPP</th>
                            <th className="p-2 text-right">Pajak</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(commCreateModal.previewData?.lines || []).length === 0 ? (
                            <tr>
                              <td colSpan="6" className="p-4 text-center text-[var(--color-muted)]">
                                Tidak ada kandidat dokumen yang belum disetor.
                              </td>
                            </tr>
                          ) : (
                            commCreateModal.previewData.lines.map((line) => {
                              const k = `${line.source_kode}::${line.coa_kode}`;
                              return (
                                <tr key={k} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-subtle)]">
                                  <td className="p-2 text-center">
                                    <input
                                      type="checkbox"
                                      checked={commCreateModal.selectedKeys.includes(k)}
                                      onChange={() => toggleCommSelectedKey(k)}
                                    />
                                  </td>
                                  <td className="p-2 font-mono">{line.source_kode}</td>
                                  <td className="p-2">{line.partner_nama || line.partner_kode}</td>
                                  <td className="p-2 font-mono">
                                    {line.tax_rate_kode} · {line.coa_kode}
                                  </td>
                                  <td className="p-2 text-right">{formatUang(line.dpp)}</td>
                                  <td className="p-2 text-right font-semibold">{formatUang(line.tax_nominal)}</td>
                                </tr>
                              );
                            })
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                <div className="p-2.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)] flex justify-between items-center">
                  <span className="font-semibold text-sm">Grand Total Penyetoran:</span>
                  <strong className="text-base text-[var(--color-red)]">
                    {formatUang(commSelectedTotal)}
                  </strong>
                </div>

                <div className="space-y-3">
                  <div>
                    <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Tanggal Dokumen</label>
                    <input
                      type="date"
                      className="input-field w-full"
                      value={commCreateModal.tanggal}
                      onChange={(e) => setCommCreateModal((prev) => ({ ...prev, tanggal: e.target.value }))}
                    />
                    {isCommCreateDateLocked && (
                      <p className="text-[11px] text-[var(--color-red)] mt-1">
                        Periode untuk tanggal {commCreateModal.tanggal} berstatus terkunci ({getPeriodStatus(commCreateModal.tanggal)}). Pilih tanggal pada periode terbuka.
                      </p>
                    )}
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Keterangan / Referensi</label>
                    <input
                      type="text"
                      className="input-field w-full"
                      value={commCreateModal.keterangan}
                      onChange={(e) => setCommCreateModal((prev) => ({ ...prev, keterangan: e.target.value }))}
                    />
                  </div>

                  <div className="pt-2 border-t border-[var(--color-border)]">
                    <label className="flex items-center gap-2 cursor-pointer text-sm font-medium">
                      <input
                        type="checkbox"
                        checked={commCreateModal.isDirectPost}
                        onChange={(e) => setCommCreateModal((prev) => ({ ...prev, isDirectPost: e.target.checked }))}
                      />
                      <span>Langsung Eksekusi Penyetoran via Bank (Posted)</span>
                    </label>
                  </div>

                  {commCreateModal.isDirectPost && (
                    <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-subtle)] space-y-2">
                      <label className="block text-xs font-semibold text-[var(--color-text)]">
                        Pilih Rekening Bank Penyetor *
                      </label>
                      <SearchableSelect
                        options={bankOptions}
                        value={commCreateModal.bankAccountKode}
                        onChange={(val) => setCommCreateModal((prev) => ({ ...prev, bankAccountKode: val }))}
                        placeholder="-- Pilih Rekening Bank Operasional --"
                      />
                      {!commCreateModal.bankAccountKode && (
                        <p className="text-[11px] text-[var(--color-red)]">
                          Wajib memilih rekening bank untuk pemotongan saldo kas perusahaan.
                        </p>
                      )}
                      <div>
                        <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                          Nomor Transaksi Penerimaan Negara (NTPN) / Kode Billing
                        </label>
                        <input
                          type="text"
                          className="input-field w-full"
                          placeholder="Contoh: 1234567890ABCDEF (opsional)"
                          value={commCreateModal.ntpnBilling}
                          onChange={(e) => setCommCreateModal((prev) => ({ ...prev, ntpnBilling: e.target.value }))}
                        />
                      </div>
                    </div>
                  )}
                </div>

                <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
                  <Button variant="secondary" onClick={() => setCommCreateModal(EMPTY_COMM_CREATE_MODAL())}>
                    Batal
                  </Button>
                  <Button
                    variant="primary"
                    disabled={
                      commCreateModal.loading ||
                      isCommCreateDateLocked ||
                      !commCreateModal.previewData?.can_settle ||
                      commSelectedTotal <= 0 ||
                      ((commCategory === 'PPH_AP' || commCategory === 'PB1') && commCreateModal.selectedKeys.length === 0) ||
                      (commCreateModal.isDirectPost && !commCreateModal.bankAccountKode)
                    }
                    onClick={handleSubmitCommCreate}
                  >
                    {commCreateModal.loading
                      ? 'Menyimpan...'
                      : commCreateModal.isDirectPost
                      ? '💳 Setor via Bank Sekarang'
                      : 'Simpan Berkas Draft'}
                  </Button>
                </div>
              </>
            )}
          </div>
        </Modal>
      )}

      {/* ── MODAL EKSEKUSI PAJAK KOMERSIAL (DRAFT -> POSTED) ─────────────────── */}
      {commExecModal.isOpen && (
        <Modal
          isOpen={commExecModal.isOpen}
          title={`Eksekusi Setoran Pajak Komersial: ${commExecModal.settlement?.kode}`}
          onClose={() => setCommExecModal(EMPTY_COMM_EXEC_MODAL())}
        >
          <div className="space-y-4">
            <div className="p-3 bg-[var(--color-bg-subtle)] rounded-lg border border-[var(--color-border)] flex justify-between items-center">
              <div>
                <span className="text-xs text-[var(--color-muted)] block">
                  {COMMERCIAL_CAT_LABELS[commExecModal.settlement?.category] || commExecModal.settlement?.category}
                </span>
                <strong className="text-base text-[var(--color-red)]">
                  {formatUang(commExecModal.settlement?.grand_total)}
                </strong>
              </div>
              <span className="text-xs px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-semibold">
                Status: Draft
              </span>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Rekening Bank Penyetor *
                </label>
                <SearchableSelect
                  options={bankOptions}
                  value={commExecModal.bankAccountKode}
                  onChange={(val) => setCommExecModal((prev) => ({ ...prev, bankAccountKode: val }))}
                  placeholder="-- Pilih Rekening Bank --"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Tanggal Bayar / NTPN
                </label>
                <input
                  type="date"
                  className="input-field w-full"
                  value={commExecModal.tanggal}
                  onChange={(e) => setCommExecModal((prev) => ({ ...prev, tanggal: e.target.value }))}
                />
                {isCommExecDateLocked && (
                  <p className="text-[11px] text-[var(--color-red)] mt-1">
                    Periode untuk tanggal bayar {commExecModal.tanggal} berstatus terkunci ({getPeriodStatus(commExecModal.tanggal)}).
                  </p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Nomor Transaksi Penerimaan Negara (NTPN) / Kode Billing
                </label>
                <input
                  type="text"
                  className="input-field w-full"
                  placeholder="Contoh: 1234567890ABCDEF"
                  value={commExecModal.ntpnBilling}
                  onChange={(e) => setCommExecModal((prev) => ({ ...prev, ntpnBilling: e.target.value }))}
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
              <Button variant="secondary" onClick={() => setCommExecModal(EMPTY_COMM_EXEC_MODAL())}>
                Tutup
              </Button>
              <Button
                variant="primary"
                disabled={commExecModal.loading || isCommExecDateLocked || !commExecModal.bankAccountKode}
                onClick={handleSubmitCommExec}
              >
                {commExecModal.loading ? 'Memproses...' : '💳 Konfirmasi Pelunasan Bank'}
              </Button>
            </div>
          </div>
        </Modal>
      )}

      {/* ── MODAL RINCIAN SETORAN PAJAK KOMERSIAL ─────────────────────────────── */}
      {commDetailModal.isOpen && (
        <Modal
          isOpen={commDetailModal.isOpen}
          title={`Rincian Setoran Pajak Komersial: ${commDetailModal.data?.kode || ''}`}
          onClose={() => setCommDetailModal(EMPTY_COMM_DETAIL_MODAL())}
        >
          <div className="space-y-4 flex flex-col min-h-0">
            {commDetailModal.loading || !commDetailModal.data ? (
              <div className="p-6 text-center text-[var(--color-muted)]">Memuat rincian berkas...</div>
            ) : (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 bg-[var(--color-bg-subtle)] p-3 rounded-lg border border-[var(--color-border)]">
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Kategori / Status</span>
                    <strong className="text-xs font-semibold">
                      {COMMERCIAL_CAT_LABELS[commDetailModal.data.category] || commDetailModal.data.category} ({commDetailModal.data.status})
                    </strong>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Bank Penyetor</span>
                    <span className="text-xs font-medium block truncate">
                      {commDetailModal.data.bank_nama
                        ? `${commDetailModal.data.bank_nama} (${commDetailModal.data.no_rekening})`
                        : '-'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Jurnal Ref</span>
                    <span className="text-xs font-mono">{commDetailModal.data.journal_ref_posting_kode || '-'}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">NTPN / Billing</span>
                    <span className="text-xs font-mono">
                      {commDetailModal.data.ntpn_billing || commDetailModal.data.link_01 || '-'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[10px] text-[var(--color-muted)] uppercase block">Total Setoran</span>
                    <strong className="text-sm text-[var(--color-red)]">
                      {formatUang(commDetailModal.data.metrics?.grand_total)}
                    </strong>
                  </div>
                </div>

                <div className="flex-1 overflow-y-auto min-h-0 border border-[var(--color-border)] rounded-lg max-h-72">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-[var(--color-bg-subtle)] sticky top-0 border-b border-[var(--color-border)]">
                      <tr>
                        <th className="p-2">Dokumen</th>
                        <th className="p-2">Mitra / Pihak</th>
                        <th className="p-2">Tarif / Tipe</th>
                        <th className="p-2">Akun COA</th>
                        <th className="p-2 text-right">DPP</th>
                        <th className="p-2 text-right">Nominal Pajak</th>
                      </tr>
                    </thead>
                    <tbody>
                      {commDetailModal.data.lines?.map((line, idx) => (
                        <tr key={idx} className="border-b border-[var(--color-border)] hover:bg-[var(--color-bg-subtle)]">
                          <td className="p-2 font-mono">{line.source_kode}</td>
                          <td className="p-2">{line.partner_nama || line.partner_kode}</td>
                          <td className="p-2">{line.tax_rate_kode || line.kat_emp}</td>
                          <td className="p-2 font-mono">
                            {line.coa_kode} {line.coa_nama ? `— ${line.coa_nama}` : ''}
                          </td>
                          <td className="p-2 text-right">{formatUang(line.dpp)}</td>
                          <td className="p-2 text-right font-semibold">{formatUang(line.tax_nominal)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex justify-end pt-2 border-t border-[var(--color-border)]">
                  <Button variant="secondary" onClick={() => setCommDetailModal(EMPTY_COMM_DETAIL_MODAL())}>
                    Tutup Rincian
                  </Button>
                </div>
              </>
            )}
          </div>
        </Modal>
      )}

      {/* ── MODAL VOID SETORAN PAJAK KOMERSIAL ────────────────────────────────── */}
      {commVoidModal.isOpen && (
        <Modal
          isOpen={commVoidModal.isOpen}
          title={
            commVoidModal.status === 'Posted'
              ? `Void & Reversal Setoran Pajak Komersial: ${commVoidModal.kode}`
              : `Batalkan Berkas Draft Komersial: ${commVoidModal.kode}`
          }
          onClose={() => !commVoidModal.loading && setCommVoidModal(EMPTY_COMM_VOID_MODAL())}
        >
          <div className="space-y-4">
            <p className="text-xs text-[var(--color-muted)]">
              {commVoidModal.status === 'Posted'
                ? 'Tindakan ini akan membatalkan dokumen setoran pajak komersial secara non-destructive dan membuat jurnal pembalik resmi di Buku Besar.'
                : 'Tindakan ini akan membatalkan berkas draft sehingga transaksi pajak terkait dapat dimasukkan kembali ke berkas setoran baru.'}
            </p>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                Alasan Pembatalan *
              </label>
              <textarea
                rows={3}
                className="input-field w-full"
                placeholder="Tuliskan alasan pembatalan (wajib diisi)..."
                value={commVoidModal.reason}
                onChange={(e) => setCommVoidModal((prev) => ({ ...prev, reason: e.target.value }))}
              />
            </div>
            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--color-border)]">
              <Button
                variant="secondary"
                disabled={commVoidModal.loading}
                onClick={() => setCommVoidModal(EMPTY_COMM_VOID_MODAL())}
              >
                Batal
              </Button>
              <Button
                variant="danger"
                disabled={commVoidModal.loading || !commVoidModal.reason.trim()}
                onClick={handleConfirmCommVoid}
              >
                {commVoidModal.loading ? 'Memproses...' : 'Konfirmasi Pembatalan'}
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
