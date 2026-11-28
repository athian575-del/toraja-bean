import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, Button, Modal, CurrencyInput } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { formatRp, terbilangRupiah } from '../utils/format';
import { getLocalDateStr } from '../utils/date';
import {
  getProjectBillingContext,
  createContractorBilling,
  updateContractorBilling,
  postContractorBilling,
  voidContractorBilling,
  deleteContractorBillingDraft,
  listContractorBillings,
  downloadReceiptPdf,
  claimContractorRetention,
} from '../api/contractor_billing';
import { getSettings } from '../api/settings';
import { GET } from '../api/client';

const inputClass =
  'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

function roundHalfUpRatioSen(amountSen, numSen, denSen) {
  const amt = BigInt(Math.max(0, Math.round(Number(amountSen || 0))));
  const num = BigInt(Math.max(0, Math.round(Number(numSen || 0))));
  const den = BigInt(Math.max(0, Math.round(Number(denSen || 0))));
  if (amt <= 0n || num <= 0n) return 0;
  if (den <= 0n) return Number(amt);
  return Number((amt * num * 2n + den) / (2n * den));
}

function calcPercentOfSen(baseSen, percentVal) {
  const pct = Number(percentVal);
  if (!baseSen || baseSen <= 0 || !Number.isFinite(pct) || pct <= 0) return 0;
  const scaledPct = Math.round(pct * 1000000);
  if (scaledPct <= 0) return 0;
  const base = BigInt(Math.round(Number(baseSen)));
  return Number((base * BigInt(scaledPct) * 2n + 100000000n) / 200000000n);
}

function calcCommercialTaxSen(nominalSen, tarifBp) {
  return roundHalfUpRatioSen(nominalSen, tarifBp, 10000);
}

function rpInputToSen(v) {
  if (v === null || v === undefined) return 0;
  let s = String(v).trim();
  if (!s || s.startsWith('-')) return 0;

  if (s.includes(',')) {
    s = s.replace(/\./g, '').replace(',', '.');
  } else if ((s.match(/\./g) || []).length > 1) {
    s = s.replace(/\./g, '');
  }

  const m = s.match(/^(\d+)(?:\.(\d*))?$/);
  if (!m) return 0;

  const intPart = BigInt(m[1]);
  const fracRaw = m[2] || '';
  if (fracRaw.length > 2) {
    const two = BigInt(fracRaw.slice(0, 2));
    const roundUp = fracRaw[2] >= '5' ? 1n : 0n;
    return Number(intPart * 100n + two + roundUp);
  }
  const fracSen = BigInt(fracRaw.padEnd(2, '0'));
  return Number(intPart * 100n + fracSen);
}

function senToInputStr(sen) {
  const n = Math.max(0, Math.round(Number(sen || 0)));
  if (n <= 0) return '';
  const intPart = Math.floor(n / 100);
  const decPart = n % 100;
  return decPart === 0 ? String(intPart) : `${intPart}.${String(decPart).padStart(2, '0')}`;
}

function extractCurrencyVal(v) {
  if (v && typeof v === 'object' && v.target) {
    return v.target.value ?? '';
  }
  if (v && typeof v === 'object') return '';
  return v ?? '';
}

function isValidTaxId(val) {
  const clean = String(val || '').replace(/\D/g, '');
  return clean.length >= 15 && !/^0+$/.test(clean);
}

function calcCommercialTaxRp(nominalRp, tarifBp) {
  const nominalSen = rpInputToSen(nominalRp);
  return calcCommercialTaxSen(nominalSen, tarifBp) / 100;
}

export default function ContractorBillingPage() {
  const { toast } = useToast();
  const navigate = useNavigate();

  const [settings, setSettings] = useState({});
  const [activeTab, setActiveTab] = useState('create'); // 'create' | 'list'
  const [editingDraftKode, setEditingDraftKode] = useState('');
  const [loadingContext, setLoadingContext] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [deletingLoading, setDeletingLoading] = useState(false);
  const [postingKode, setPostingKode] = useState('');
  const [projects, setProjects] = useState([]);
  const [selectedProjectKode, setSelectedProjectKode] = useState('');

  // Project Master Detail Modal State (Kartu 1 Plafon)
  const [projectModalOpen, setProjectModalOpen] = useState(false);

  // Retention Claim Modal State
  const [retentionModalOpen, setRetentionModalOpen] = useState(false);
  const [selectedRetentionItem, setSelectedRetentionItem] = useState(null);
  const [retentionTanggal, setRetentionTanggal] = useState(getLocalDateStr());
  const [retentionNominalInput, setRetentionNominalInput] = useState('');
  const [retentionPpnEnabled, setRetentionPpnEnabled] = useState(true);
  const [retentionPpnTarifBp, setRetentionPpnTarifBp] = useState(null);
  const [retentionKeterangan, setRetentionKeterangan] = useState('');
  const [claimingRetention, setClaimingRetention] = useState(false);

  // Context Data from Backend
  const [projectCtx, setProjectCtx] = useState(null);

  // Form State
  const [tanggal, setTanggal] = useState(getLocalDateStr());
  const [spkNo, setSpkNo] = useState('');
  const [bapNo, setBapNo] = useState('');
  const [bapTanggal, setBapTanggal] = useState('');
  const [picNama, setPicNama] = useState('');
  const [picJabatan, setPicJabatan] = useState('Site Manager / PIC');
  const [siteAddress, setSiteAddress] = useState('');
  const [keterangan, setKeterangan] = useState('');
  const [customNotes, setCustomNotes] = useState('');

  // Calculator State (Amount-First + Zero-Default Policy: Angka nominal mutlak adalah sumber kebenaran; % hanya alat bantu & visual)
  const [progresPersen, setProgresPersen] = useState('');
  const [brutoInputMode, setBrutoInputMode] = useState('NOMINAL'); // 'NOMINAL' | 'PERCENT'
  const [manualBrutoRp, setManualBrutoRp] = useState('');
  const [dpMode, setDpMode] = useState('NONE'); // 'PRO_RATA' | 'CUSTOM_PERCENT' | 'FIXED' | 'NONE'
  const [dpCustomPercent, setDpCustomPercent] = useState('');
  const [dpFixedNominal, setDpFixedNominal] = useState('');
  const [retentionEnabled, setRetentionEnabled] = useState(false);
  const [retentionInputMode, setRetentionInputMode] = useState('NOMINAL'); // 'NOMINAL' | 'PERCENT'
  const [retentionNominalRp, setRetentionNominalRp] = useState('');
  const [retentionPercent, setRetentionPercent] = useState('');
  const [ppnEnabled, setPpnEnabled] = useState(false);
  const [ppnUserToggledOff, setPpnUserToggledOff] = useState(false);
  const [ppnTarifBp, setPpnTarifBp] = useState(null);
  const [noFakturPajak, setNoFakturPajak] = useState('');

  // Bank Recap State
  const [recapRows, setRecapRows] = useState([]);

  // List View State & Filter Ergonomics
  const [billingsList, setBillingsList] = useState([]);
  const [loadingList, setLoadingList] = useState(false);
  const [listFilterStatus, setListFilterStatus] = useState('ALL'); // 'ALL' | 'DRAFT' | 'POSTED' | 'VOID'
  const [listSearchTerm, setListSearchTerm] = useState('');

  // PDF Preview Modal State
  const [previewModalOpen, setPreviewModalOpen] = useState(false);
  const [previewKode, setPreviewKode] = useState('');
  const [previewPdfUrl, setPreviewPdfUrl] = useState('');
  const [previewLoading, setPreviewLoading] = useState(false);

  // Void Modal State
  const [voidModalOpen, setVoidModalOpen] = useState(false);
  const [voidTargetKode, setVoidTargetKode] = useState('');
  const [voidReason, setVoidReason] = useState('');
  const [voidingLoading, setVoidingLoading] = useState(false);

  // ── 1. Load Projects & Billings List ─────────────────────────────────────
  const loadBillingsList = useCallback(async () => {
    setLoadingList(true);
    try {
      const res = await listContractorBillings();
      setBillingsList(res || []);
    } catch (err) {
      toast(err?.message || 'Gagal memuat riwayat kwitansi termin', 'error');
    } finally {
      setLoadingList(false);
    }
  }, [toast]);

  const refreshProjectContext = useCallback(async () => {
    if (!selectedProjectKode) return;
    try {
      const data = await getProjectBillingContext(selectedProjectKode, tanggal);
      setProjectCtx(data);
      setRecapRows(data?.payment_recap || []);

      const resolvedBp =
        data?.company_tax?.company_ppn_tarif_bp ??
        data?.company_ppn_tarif_bp ??
        data?.company_tax?.resolved_ppn_tarif_bp ??
        null;
      setPpnTarifBp(resolvedBp);

      if ((data?.total_active_dp_sen || 0) === 0) {
        setDpMode('NONE');
        setDpCustomPercent('');
        setDpFixedNominal('');
      }
    } catch (err) {
      toast(err?.message || 'Gagal menyegarkan data kontekstual proyek', 'error');
    }
  }, [selectedProjectKode, tanggal, toast]);

  const refreshAfterMutation = useCallback(async () => {
    await Promise.allSettled([loadBillingsList(), refreshProjectContext()]);
  }, [loadBillingsList, refreshProjectContext]);

  const loadProjects = useCallback(async () => {
    try {
      const res = await GET('/cost-centers');
      const active = (res || []).filter(
        (p) => p.is_active !== 0 && (p.status || '').toLowerCase() === 'aktif'
      );
      setProjects(active);
    } catch (err) {
      toast(err?.message || 'Gagal memuat daftar proyek', 'error');
    }
  }, [toast]);

  useEffect(() => {
    loadProjects();
    loadBillingsList();
  }, [loadProjects, loadBillingsList]);

  useEffect(() => {
    getSettings()
      .then((res) => {
        setSettings(res || {});
        const pkp = String(res?.status_pkp || '0').trim() === '1';
        if (!pkp) {
          setPpnEnabled(false);
        }
        if (res?.company_ppn_tarif_bp) {
          setPpnTarifBp(res.company_ppn_tarif_bp);
        } else if (res?.ppn_tarif_bp) {
          setPpnTarifBp(Number(res.ppn_tarif_bp));
        }
      })
      .catch(() => { });
  }, []);

  // Segarkan tarif PPN form utama mengikuti tanggal kwitansi dari sumber server
  useEffect(() => {
    if (!selectedProjectKode || !tanggal) return;
    let cancelled = false;
    getProjectBillingContext(selectedProjectKode, tanggal)
      .then((data) => {
        if (cancelled) return;
        const resolvedBp =
          data?.company_tax?.company_ppn_tarif_bp ??
          data?.company_ppn_tarif_bp ??
          data?.company_tax?.resolved_ppn_tarif_bp ??
          null;
        setPpnTarifBp(resolvedBp);
      })
      .catch(() => {
        if (!cancelled) setPpnTarifBp(null);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedProjectKode, tanggal]);

  // Segarkan tarif PPN modal retensi mengikuti tanggal penagihan retensi dari sumber server
  useEffect(() => {
    const projKode = selectedRetentionItem?.project_kode;
    if (!retentionModalOpen || !projKode || !retentionTanggal) return;
    let cancelled = false;
    getProjectBillingContext(projKode, retentionTanggal)
      .then((data) => {
        if (cancelled) return;
        const resolvedBp =
          data?.company_tax?.company_ppn_tarif_bp ??
          data?.company_ppn_tarif_bp ??
          data?.company_tax?.resolved_ppn_tarif_bp ??
          null;
        setRetentionPpnTarifBp(resolvedBp);
      })
      .catch(() => {
        if (!cancelled) setRetentionPpnTarifBp(null);
      });
    return () => {
      cancelled = true;
    };
  }, [retentionModalOpen, selectedRetentionItem?.project_kode, retentionTanggal]);

  const isPkp = String(settings?.status_pkp || '0').trim() === '1';
  const pkpEffectiveDate = settings?.pkp_effective_date || '';
  const pkpRevokedDate = settings?.pkp_revoked_date || '';

  // Evaluasi interval PMK 164/2023: [pkp_effective_date, pkp_revoked_date)
  const isPkpIntervalValid = (() => {
    if (!isPkp) return false;
    if (!pkpEffectiveDate) return false; // Fail-closed: Terdaftar PKP wajib ada tanggal pengukuhan
    if (!tanggal) return false;
    const tStr = String(tanggal).slice(0, 10);
    const effStr = String(pkpEffectiveDate).slice(0, 10);
    if (tStr < effStr) return false;
    if (pkpRevokedDate) {
      const revStr = String(pkpRevokedDate).slice(0, 10);
      if (tStr >= revStr) return false;
    }
    return true;
  })();

  const isPkpDateValid = isPkpIntervalValid;
  const canApplyPpn = isPkp && isPkpIntervalValid;

  // Sinkronisasi state PPN sesuai PMK 164/2023 & default aktif untuk PKP
  useEffect(() => {
    if (!canApplyPpn && ppnEnabled) {
      setPpnEnabled(false);
    } else if (canApplyPpn && !editingDraftKode && !ppnUserToggledOff && !ppnEnabled) {
      setPpnEnabled(true);
    }
  }, [canApplyPpn, ppnEnabled, editingDraftKode, ppnUserToggledOff]);

  // Evaluasi interval PMK 164/2023 untuk pencairan retensi:
  const isRetentionPkpIntervalValid = (() => {
    if (!isPkp) return false;
    if (!pkpEffectiveDate) return false;
    if (!retentionTanggal) return false;
    const tStr = String(retentionTanggal).slice(0, 10);
    const effStr = String(pkpEffectiveDate).slice(0, 10);
    if (tStr < effStr) return false;
    if (pkpRevokedDate) {
      const revStr = String(pkpRevokedDate).slice(0, 10);
      if (tStr >= revStr) return false;
    }
    return true;
  })();

  // Auto-clear state PPN retensi jika tanggal di luar masa efektif PKP
  useEffect(() => {
    if (!isRetentionPkpIntervalValid && retentionPpnEnabled) {
      setRetentionPpnEnabled(false);
    }
  }, [isRetentionPkpIntervalValid, retentionPpnEnabled]);

  const resetBillingFormState = (ctxData = projectCtx) => {
    setEditingDraftKode('');
    setTanggal(getLocalDateStr());

    if (ctxData) {
      setSpkNo(ctxData.project?.no_ref_eksternal || '');
      setSiteAddress(ctxData.project?.lokasi || '');
      setPicNama(ctxData.customer?.kontak_nama || '');
      setPicJabatan(ctxData.customer?.kontak_jabatan || 'Project Director / PIC');
      setRecapRows(ctxData.payment_recap || []);
      setPpnTarifBp(
        ctxData.company_tax?.company_ppn_tarif_bp ||
        ctxData.company_ppn_tarif_bp ||
        ctxData.company_tax?.resolved_ppn_tarif_bp ||
        ppnTarifBp
      );
      setDpMode(Number(ctxData.total_active_dp_sen || 0) > 0 ? 'PRO_RATA' : 'NONE');
    } else {
      setDpMode('NONE');
    }

    setBapNo('');
    setBapTanggal('');
    setKeterangan('');
    setCustomNotes('');
    setNoFakturPajak('');
    setProgresPersen('');
    setBrutoInputMode('NOMINAL');
    setManualBrutoRp('');
    setDpCustomPercent('');
    setDpFixedNominal('');
    setRetentionEnabled(false);
    setRetentionInputMode('NOMINAL');
    setRetentionNominalRp('');
    setRetentionPercent('');
    setPpnUserToggledOff(false);
    setPpnEnabled(Boolean(canApplyPpn));
  };

  // ── 2. Load Project Context when Project changes ──────────────────────────
  const handleProjectChange = async (projKode) => {
    if (editingDraftKode) {
      setEditingDraftKode('');
    }
    setSelectedProjectKode(projKode);
    if (!projKode) {
      setProjectCtx(null);
      setRecapRows([]);
      setSpkNo('');
      setBapNo('');
      setBapTanggal('');
      setPicNama('');
      setPicJabatan('Site Manager / PIC');
      setSiteAddress('');
      setKeterangan('');
      setCustomNotes('');
      setNoFakturPajak('');
      setProgresPersen('');
      setBrutoInputMode('NOMINAL');
      setManualBrutoRp('');
      setDpMode('NONE');
      setDpCustomPercent('');
      setDpFixedNominal('');
      setRetentionEnabled(false);
      setRetentionInputMode('NOMINAL');
      setRetentionNominalRp('');
      setRetentionPercent('');
      setPpnUserToggledOff(false);
      return;
    }

    setLoadingContext(true);
    try {
      const data = await getProjectBillingContext(projKode, tanggal);
      setProjectCtx(data);

      const resolvedBp =
        data?.company_tax?.company_ppn_tarif_bp ??
        data?.company_ppn_tarif_bp ??
        data?.company_tax?.resolved_ppn_tarif_bp ??
        null;
      setPpnTarifBp(resolvedBp);

      setSpkNo(data.project?.no_ref_eksternal || '');
      setSiteAddress(data.project?.lokasi || '');
      setPicNama(data.customer?.kontak_nama || '');
      setPicJabatan(data.customer?.kontak_jabatan || 'Project Director / PIC');
      setRecapRows(data.payment_recap || []);

      if ((data.total_active_dp_sen || 0) === 0) {
        setDpMode('NONE');
      } else {
        setDpMode('PRO_RATA');
      }
      setBapNo('');
      setBapTanggal('');
      setKeterangan('');
      setCustomNotes('');
      setNoFakturPajak('');
      setDpCustomPercent('');
      setDpFixedNominal('');
      setProgresPersen('');
      setBrutoInputMode('NOMINAL');
      setManualBrutoRp('');
      setRetentionEnabled(false);
      setRetentionInputMode('NOMINAL');
      setRetentionNominalRp('');
      setRetentionPercent('');
      setPpnUserToggledOff(false);
      if (canApplyPpn) setPpnEnabled(true);

      // Segarkan daftar penagihan agar status draf terkini untuk proyek ini sinkron
      loadBillingsList();
    } catch (err) {
      toast(err?.message || 'Gagal memuat data kontekstual proyek', 'error');
      setProjectCtx(null);
    } finally {
      setLoadingContext(false);
    }
  };

  // ── 3. Live Reactive Calculations (Integer Sen ROUND_HALF_UP Paritas Backend) ──
  const nilaiKontrakSen = Number(projectCtx?.project?.nilai_kontrak_sen || 0);
  const nilaiKontrakRp = nilaiKontrakSen / 100;
  const totalActiveDpSen = Number(projectCtx?.total_active_dp_sen || 0);
  const totalActiveDpRp = totalActiveDpSen / 100;
  const totalActiveDpBaseSen = projectCtx?.total_active_dp_base_sen !== undefined
    ? Number(projectCtx.total_active_dp_base_sen)
    : totalActiveDpSen;
  const totalActiveDpBaseRp = totalActiveDpBaseSen / 100;
  const totalActiveDpVatSen = projectCtx?.total_active_dp_vat_sen !== undefined
    ? Number(projectCtx.total_active_dp_vat_sen)
    : Math.max(0, totalActiveDpSen - totalActiveDpBaseSen);
  const totalActiveDpVatRp = totalActiveDpVatSen / 100;

  // Plafon Kontrak Guardrail dari Backend (Akumulasi POSTED ke GL)
  const billingSummary = projectCtx?.billing_summary || {};
  const totalInvoicedBrutoSen = Number(billingSummary.total_invoiced_bruto_sen || 0);
  const totalInvoicedBrutoRp = totalInvoicedBrutoSen / 100;
  const dpAmortizedTotalRp = Number(billingSummary.total_dp_amortized_sen || 0) / 100;
  const dpAmortizedBaseRp = Number(
    billingSummary.total_dp_amortized_base_sen ?? billingSummary.total_dp_amortized_sen ?? 0
  ) / 100;
  const dpAmortizedVatRp = Number(billingSummary.total_dp_amortized_vat_sen || 0) / 100;
  const remainingContractBrutoSen = projectCtx
    ? (billingSummary.remaining_contract_bruto_sen !== undefined
      ? Number(billingSummary.remaining_contract_bruto_sen)
      : Math.max(0, nilaiKontrakSen - totalInvoicedBrutoSen))
    : 0;
  const remainingContractBrutoRp = remainingContractBrutoSen / 100;
  const cumulativeProgresPersen = nilaiKontrakSen > 0
    ? Math.min(100, Number(((totalInvoicedBrutoSen / nilaiKontrakSen) * 100).toFixed(2)))
    : Number(billingSummary.cumulative_progres_persen || 0);

  // ── 3b. Deteksi Draf Menggantung (Anti-Siluman / Pending Commitment) ────────
  // Draf yang berstatus DRAFT untuk proyek ini namun belum disahkan ke GL
  const projectActiveDrafts = Array.isArray(projectCtx?.open_drafts)
    ? projectCtx.open_drafts
    : billingsList.filter(
      (b) => b.project_kode === selectedProjectKode && b.status === 'DRAFT'
    );

  // Jika sedang mengedit draf, kecualikan draf yang sedang diedit dari komitmen terpisah
  // agar tidak terhitung ganda dengan input live form
  const nonEditingDrafts = projectActiveDrafts.filter(
    (b) => b.kode !== editingDraftKode
  );

  const pendingDraftBrutoSen = nonEditingDrafts.reduce(
    (sum, d) => sum + Number(d.bruto_sen || 0),
    0
  );
  const pendingDraftBrutoRp = pendingDraftBrutoSen / 100;
  const pendingDraftProgresPersen = nilaiKontrakSen > 0
    ? Number(((pendingDraftBrutoSen / nilaiKontrakSen) * 100).toFixed(2))
    : 0;
  const pendingDraftNettoRp = nonEditingDrafts.reduce(
    (sum, d) => sum + (Number(d.total_sen || 0) / 100),
    0
  );

  // Sisa Plafon Bebas Bersih (Selalu kurangi komitmen draf lain yang masih terbuka, baik saat Buat Baru maupun Edit Draf)
  const effectiveMaxBrutoSen = Math.max(0, remainingContractBrutoSen - pendingDraftBrutoSen);
  const effectiveMaxBrutoRp = effectiveMaxBrutoSen / 100;
  const effectiveMaxProgresPersen = nilaiKontrakSen > 0
    ? Math.max(0, (effectiveMaxBrutoSen / nilaiKontrakSen) * 100)
    : 0;

  // Amount-First: manualBrutoRp (integer sen) adalah sumber kebenaran tunggal.
  // Persentase selalu diturunkan satu arah sebagai indikator visual & tidak pernah menimpa nominal saat ganti tab.
  const brutoPrestasiSen = rpInputToSen(manualBrutoRp);
  const brutoPrestasiRp = brutoPrestasiSen / 100;
  const numProgres = nilaiKontrakSen > 0 && brutoPrestasiSen > 0
    ? Number(((brutoPrestasiSen / nilaiKontrakSen) * 100).toFixed(4))
    : 0;

  const syncRetentionPercentForBruto = (nextBrutoSen) => {
    if (!retentionEnabled) return;
    const currentRetSen = rpInputToSen(retentionNominalRp);
    if (nextBrutoSen > 0 && currentRetSen > 0) {
      setRetentionPercent(String(Number(((currentRetSen / nextBrutoSen) * 100).toFixed(2))));
    } else {
      setRetentionPercent('');
    }
  };

  const handleManualBrutoChange = (nextVal) => {
    setManualBrutoRp(nextVal);
    const nextSen = rpInputToSen(nextVal);
    if (nilaiKontrakSen > 0 && nextSen > 0) {
      setProgresPersen(String(Number(((nextSen / nilaiKontrakSen) * 100).toFixed(4))));
    } else {
      setProgresPersen('');
    }
    syncRetentionPercentForBruto(nextSen);
  };

  const handlePercentHelperChange = (nextPctStr) => {
    setProgresPersen(nextPctStr);
    const pct = parseFloat(nextPctStr) || 0;
    if (nilaiKontrakSen > 0 && pct > 0) {
      const computedSen = calcPercentOfSen(nilaiKontrakSen, pct);
      setManualBrutoRp(computedSen > 0 ? senToInputStr(computedSen) : '');
      syncRetentionPercentForBruto(computedSen);
    } else {
      setManualBrutoRp('');
      syncRetentionPercentForBruto(0);
    }
  };

  const isOverBilling = Boolean(
    projectCtx &&
    effectiveMaxBrutoSen > 0 &&
    brutoPrestasiSen > effectiveMaxBrutoSen
  );
  const isContractFull = Boolean(projectCtx && nilaiKontrakSen > 0 && effectiveMaxBrutoSen <= 0);

  let dpDeductionSen = 0;
  if (dpMode === 'PRO_RATA') {
    dpDeductionSen = remainingContractBrutoSen > 0
      ? roundHalfUpRatioSen(totalActiveDpSen, brutoPrestasiSen, remainingContractBrutoSen)
      : 0;
  } else if (dpMode === 'CUSTOM_PERCENT') {
    dpDeductionSen = calcPercentOfSen(totalActiveDpSen, Number(dpCustomPercent) || 0);
  } else if (dpMode === 'FIXED') {
    dpDeductionSen = rpInputToSen(dpFixedNominal);
  } else {
    dpDeductionSen = 0;
  }
  dpDeductionSen = Math.min(dpDeductionSen, totalActiveDpSen);
  const dpDeductionRp = dpDeductionSen / 100;

  // Simulasi FIFO per item DP aktif dalam integer sen ROUND_HALF_UP (identik 100% dengan backend)
  let dpBaseSen = 0;
  if (dpDeductionSen > 0) {
    const activeDpList = projectCtx?.active_dp_list || [];
    if (activeDpList.length > 0) {
      let remaining = dpDeductionSen;
      for (const dp of activeDpList) {
        if (remaining <= 0) break;
        const sisaSen = Number(dp.sisa_sen || 0);
        if (sisaSen <= 0) continue;
        const potongIni = Math.min(remaining, sisaSen);
        const sisaBaseSen = dp.sisa_base_sen !== undefined ? Number(dp.sisa_base_sen) : sisaSen;
        const dpNomSen = Number(dp.nominal_total_sen || sisaSen);
        const dpDppSen = dp.nominal_dpp_sen !== undefined ? Number(dp.nominal_dpp_sen) : dpNomSen;
        let baseShare = 0;
        if (potongIni >= sisaSen) {
          baseShare = Math.min(sisaBaseSen, potongIni);
        } else {
          baseShare = Math.min(
            roundHalfUpRatioSen(potongIni, dpDppSen, dpNomSen),
            sisaBaseSen,
            potongIni
          );
        }
        dpBaseSen += baseShare;
        remaining -= potongIni;
      }
      if (remaining > 0) {
        dpBaseSen += remaining;
      }
    } else {
      dpBaseSen = roundHalfUpRatioSen(dpDeductionSen, totalActiveDpBaseSen, totalActiveDpSen);
    }
  }
  const dpVatPaidSen = Math.max(0, dpDeductionSen - dpBaseSen);
  const dpBaseRp = dpBaseSen / 100;
  const dpVatPaidRp = dpVatPaidSen / 100;

  // Kunci wajib PPN: jika memotong DP ber-PPN saat status PKP aktif, saklar PPN tidak boleh dimatikan
  const isLockedMandatoryPpn = Boolean(canApplyPpn && dpVatPaidSen > 0);
  const effectivePpnEnabled = canApplyPpn ? (isLockedMandatoryPpn || ppnEnabled) : false;

  useEffect(() => {
    if (isLockedMandatoryPpn && !ppnEnabled) {
      setPpnEnabled(true);
      setPpnUserToggledOff(false);
    }
  }, [isLockedMandatoryPpn, ppnEnabled]);

  // Amount-First Retensi: retentionNominalRp (integer sen) adalah sumber kebenaran tunggal.
  // Persentase retensi diturunkan satu arah untuk tampilan visual & tidak menimpa nominal saat ganti tab.
  const retentionSen = retentionEnabled ? rpInputToSen(retentionNominalRp) : 0;
  const retentionRp = retentionSen / 100;
  const numRetention = retentionEnabled && brutoPrestasiSen > 0 && retentionSen > 0
    ? Number(((retentionSen / brutoPrestasiSen) * 100).toFixed(2))
    : 0;

  const handleRetentionNominalChange = (nextVal) => {
    setRetentionNominalRp(nextVal);
    const nextSen = rpInputToSen(nextVal);
    if (brutoPrestasiSen > 0 && nextSen > 0) {
      setRetentionPercent(String(Number(((nextSen / brutoPrestasiSen) * 100).toFixed(2))));
    } else {
      setRetentionPercent('');
    }
  };

  const handleRetentionPercentHelperChange = (nextPctStr) => {
    setRetentionPercent(nextPctStr);
    const pct = parseFloat(nextPctStr) || 0;
    if (brutoPrestasiSen > 0 && pct > 0) {
      const computedSen = calcPercentOfSen(brutoPrestasiSen, pct);
      setRetentionNominalRp(computedSen > 0 ? senToInputStr(computedSen) : '');
    } else {
      setRetentionNominalRp('');
    }
  };

  const rawDppSen = brutoPrestasiSen - dpBaseSen - retentionSen;
  const dppSen = Math.max(0, rawDppSen);
  const dppRp = dppSen / 100;
  const ppnSen = (effectivePpnEnabled && ppnTarifBp) ? calcCommercialTaxSen(dppSen, Number(ppnTarifBp)) : 0;
  const ppnRp = ppnSen / 100;
  const netBillingSen = rawDppSen >= 0 ? (dppSen + ppnSen) : rawDppSen;
  const netBillingRp = netBillingSen / 100;

  // ── Handler Klik Interaktif 4 Jendela Plafon (Ergonomi Modul Terkait) ──────
  const handleCardClickProject = () => {
    if (!projectCtx) {
      toast('Silakan pilih proyek terlebih dahulu.', 'warning');
      return;
    }
    setProjectModalOpen(true);
  };

  const handleCardClickPosted = () => {
    if (!selectedProjectKode) {
      toast('Silakan pilih proyek terlebih dahulu.', 'warning');
      return;
    }
    setActiveTab('list');
    setListFilterStatus('POSTED');
    setListSearchTerm(selectedProjectKode);
    toast(`Menampilkan riwayat kwitansi termin resmi (Sah di GL) untuk proyek ${selectedProjectKode}`, 'info');
  };

  const handleCardClickDraft = () => {
    if (!selectedProjectKode) {
      toast('Silakan pilih proyek terlebih dahulu.', 'warning');
      return;
    }
    setActiveTab('list');
    setListFilterStatus('DRAFT');
    setListSearchTerm(selectedProjectKode);
    toast(`Menampilkan draf usulan penagihan terbuka untuk proyek ${selectedProjectKode}`, 'info');
  };

  const handleCardClickRemaining = () => {
    if (!projectCtx) {
      toast('Silakan pilih proyek terlebih dahulu.', 'warning');
      return;
    }
    if (effectiveMaxBrutoSen > 0) {
      setBrutoInputMode('NOMINAL');
      handleManualBrutoChange(senToInputStr(effectiveMaxBrutoSen));
      const el = document.getElementById('progresPersenInput');
      if (el) {
        el.focus();
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
      toast(`Nominal prestasi terisi bulat sesuai sisa bebas plafon: ${formatRp(effectiveMaxBrutoRp)} (${effectiveMaxProgresPersen.toFixed(2)}%)`, 'success');
    } else {
      toast('Sisa plafon proyek telah habis (0%). Semua nilai kontrak telah ditagihkan atau terikat draf.', 'warning');
    }
  };

  // ── 4. Submit Draft Billing (Buat Baru atau Perbarui Draf) ──────────────────
  const handleSaveDraft = async () => {
    if (!selectedProjectKode) {
      toast('Silakan pilih proyek terlebih dahulu.', 'warning');
      return;
    }
    if (brutoPrestasiSen <= 0) {
      toast('Masukkan bobot persentase atau nominal prestasi fisik yang sah (> Rp 0).', 'warning');
      return;
    }
    if (isOverBilling) {
      toast(
        `Nilai bruto prestasi (${formatRp(brutoPrestasiRp)}) melebihi sisa plafon kontrak yang tersedia (${formatRp(effectiveMaxBrutoRp)}).${pendingDraftBrutoRp > 0 ? ` Catatan: Terdapat draf usulan menggantung sebesar ${formatRp(pendingDraftBrutoRp)} yang mengunci sisa plafon.` : ''
        }`,
        'error'
      );
      return;
    }
    if (dpDeductionRp > totalActiveDpRp) {
      toast(
        `Potongan uang muka (${formatRp(dpDeductionRp)}) melebihi saldo DP aktif yang tersedia (${formatRp(totalActiveDpRp)}).`,
        'error'
      );
      return;
    }
    if (effectivePpnEnabled) {
      if (!isPkp) {
        toast('Perusahaan belum terdaftar PKP di Pengaturan.', 'error');
        return;
      }
      if (!pkpEffectiveDate) {
        toast('Perusahaan terdaftar PKP namun tanggal pengukuhan (pkp_effective_date) belum diisi pada Pengaturan Profil.', 'error');
        return;
      }
      if (tanggal < pkpEffectiveDate) {
        toast(`Tanggal penagihan (${tanggal}) mendahului tanggal pengukuhan PKP (${pkpEffectiveDate}). PPN tidak dapat dipungut.`, 'error');
        return;
      }
      if (pkpRevokedDate && tanggal >= pkpRevokedDate) {
        toast(`Tanggal penagihan (${tanggal}) berada pada atau setelah tanggal pencabutan PKP (${pkpRevokedDate}). PPN tidak dapat dipungut.`, 'error');
        return;
      }
      if (!ppnTarifBp || Number(ppnTarifBp) <= 0) {
        toast('Tarif PPN aktif untuk tanggal penagihan belum tersedia. Periksa Master Tarif Pajak atau Pengaturan PPN terlebih dahulu.', 'error');
        return;
      }
      if (!isValidTaxId(projectCtx?.customer?.npwp)) {
        toast('Pelanggan wajib memiliki NPWP/NIK valid (minimal 15 digit) untuk menerbitkan tagihan termin ber-PPN.', 'error');
        return;
      }
    }
    if (retentionEnabled && retentionSen <= 0) {
      toast('Masukkan nominal potongan retensi yang sah (> Rp 0) atau nonaktifkan opsi retensi.', 'warning');
      return;
    }
    if (retentionEnabled && retentionSen >= brutoPrestasiSen) {
      toast('Nominal potongan retensi harus lebih kecil dari nilai prestasi bruto.', 'error');
      return;
    }
    if (rawDppSen < 0 || netBillingSen < 0) {
      toast('Dasar Pengenaan Pajak / tagihan bersih tidak boleh negatif. Periksa nominal prestasi dan potongan.', 'warning');
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        tanggal,
        project_kode: selectedProjectKode,
        customer_kode: projectCtx?.customer?.kode || projectCtx?.project?.customer_kode,
        spk_kontrak_no: spkNo,
        bap_opname_no: bapNo,
        bap_tanggal: bapTanggal,
        progres_persen: 0,
        bruto_prestasi_sen: brutoPrestasiSen,
        dp_deduction_mode: dpMode,
        dp_custom_percent: Number(dpCustomPercent) || 0,
        dp_deduction_sen: dpDeductionSen,
        retention_enabled: retentionEnabled,
        retention_persen: 0,
        retention_sen: retentionEnabled ? retentionSen : 0,
        ppn_enabled: Boolean(effectivePpnEnabled),
        ppn_tarif_bp: effectivePpnEnabled ? ppnTarifBp : null,
        no_faktur_pajak: noFakturPajak,
        pic_nama: picNama,
        pic_jabatan: picJabatan,
        site_address: siteAddress,
        payment_recap: recapRows,
        custom_notes: customNotes,
        keterangan: keterangan.trim(),
      };

      if (editingDraftKode) {
        await updateContractorBilling(editingDraftKode, payload);
        toast(`Draf usulan penagihan ${editingDraftKode} berhasil diperbarui.`, 'success');
        setEditingDraftKode('');
      } else {
        const res = await createContractorBilling(payload);
        toast(
          `Draf usulan penagihan ${res.kode} berhasil disimpan (Status: DRAFT / Zero GL). Dokumen belum memiliki nomor resmi hingga disahkan ke GL.`,
          'success'
        );
      }

      await refreshAfterMutation();
      resetBillingFormState();
      setActiveTab('list');
    } catch (err) {
      toast(err?.message || 'Gagal menyimpan draf usulan penagihan.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  // ── 4b. Mulai Mengedit Draf Usulan ──────────────────────────────────────────
  const handleStartEditDraft = async (item) => {
    setEditingDraftKode(item.kode);
    setSelectedProjectKode(item.project_kode);

    setLoadingContext(true);
    try {
      const draftDate = item.tanggal || getLocalDateStr();
      const data = await getProjectBillingContext(item.project_kode, draftDate);
      setProjectCtx(data);

      const snap = item.snapshot || {};
      const billing = snap.contractor_billing || {};
      const calc = billing.calculator || {};

      setTanggal(draftDate);
      const cleanSpkNo = item.spk_no && item.spk_no.trim() !== '-' ? item.spk_no.trim() : '';
      setSpkNo(cleanSpkNo || billing.spk_kontrak_no || data.project?.no_ref_eksternal || '');
      setBapNo(billing.bap_opname_no || '');
      setBapTanggal(billing.bap_tanggal || '');
      setPicNama(billing.pic_nama || data.customer?.kontak_nama || '');
      setPicJabatan(billing.pic_jabatan || data.customer?.kontak_jabatan || 'Site Manager / PIC');
      setSiteAddress(billing.site_address || data.project?.lokasi || '');
      setKeterangan(item.keterangan || '');
      setCustomNotes(snap.custom_notes || '');

      const savedBrutoSen = Number(item.bruto_sen ?? calc.bruto_prestasi_sen ?? 0);
      const savedPct = calc.bobot_progres_persen !== undefined
        ? Number(calc.bobot_progres_persen)
        : Number(item.progres_persen || 0);
      const activeContractSen = Number(data?.project?.nilai_kontrak_sen || 0);
      const derivedSavedPct = activeContractSen > 0 && savedBrutoSen > 0
        ? Number(((savedBrutoSen / activeContractSen) * 100).toFixed(4))
        : savedPct;
      setBrutoInputMode('NOMINAL');
      setManualBrutoRp(senToInputStr(savedBrutoSen));
      setProgresPersen(derivedSavedPct > 0 ? String(derivedSavedPct) : '');
      setDpMode(calc.dp_deduction_mode || 'NONE');
      setDpCustomPercent(calc.dp_custom_percent !== undefined ? String(calc.dp_custom_percent) : '');
      setDpFixedNominal(senToInputStr(calc.dp_deduction_sen || 0));
      const savedRetSen = Number(item.retention_sen ?? calc.retention_sen ?? 0);
      const savedRetEnabled = savedRetSen > 0 || (item.retention_sen == null && Boolean(calc.retention_enabled));
      const derivedRetPct = savedBrutoSen > 0 && savedRetSen > 0
        ? Number(((savedRetSen / savedBrutoSen) * 100).toFixed(2))
        : Number(calc.retention_persen || 0);
      setRetentionEnabled(savedRetEnabled);
      setRetentionInputMode('NOMINAL');
      setRetentionNominalRp(savedRetEnabled ? senToInputStr(savedRetSen) : '');
      setRetentionPercent(savedRetEnabled && derivedRetPct > 0 ? String(derivedRetPct) : '');
      setPpnEnabled(Boolean(calc.ppn_enabled));
      setPpnUserToggledOff(!Boolean(calc.ppn_enabled));
      const resolvedBp =
        data?.company_tax?.company_ppn_tarif_bp ??
        data?.company_ppn_tarif_bp ??
        data?.company_tax?.resolved_ppn_tarif_bp ??
        null;
      setPpnTarifBp(resolvedBp);
      setNoFakturPajak(item.no_faktur_pajak || billing.no_faktur_pajak || '');
      setRecapRows(data.payment_recap?.length > 0 ? data.payment_recap : (snap.payment_recap || []));

      setActiveTab('create');
      toast(`Draf ${item.kode} dimuat ke formulir. Silakan edit dan simpan perubahan.`, 'info');
    } catch (err) {
      toast(err?.message || 'Gagal memuat data draf untuk diedit', 'error');
    } finally {
      setLoadingContext(false);
    }
  };

  const handleCancelEdit = () => {
    resetBillingFormState();
    toast('Mode edit draf dibatalkan.', 'info');
  };

  useEffect(() => {
    if (activeTab === 'list') {
      loadBillingsList();
    }
  }, [activeTab, loadBillingsList]);

  // ── 5b. Post / Sahkan Kwitansi Termin ke Buku Besar (GL) ───────────────────
  const handlePostBilling = async (kode) => {
    if (
      !window.confirm(
        `Sahkan Draf Usulan Penagihan ${kode} ke Buku Besar (GL)?\n\n` +
        `1. Sistem akan menerbitkan Nomor Urut Resmi Kwitansi Termin (KWT-XXXX-XXXX).\n` +
        `2. Jurnal Akrual Komposit (Piutang Bersih, Potongan DP, Retensi, dan Pendapatan Proyek) akan dibukukan secara permanen ke Buku Besar (GL).\n` +
        `3. Watermark DRAFT pada dokumen PDF akan dihilangkan.\n` +
        `4. Dokumen resmi TIDAK DAPAT DIHAPUS (Hanya dapat dibatalkan melalui reversal / VOID akuntansi).\n\n` +
        `Lanjutkan pengesahan resmi?`
      )
    ) {
      return;
    }

    setPostingKode(kode);
    try {
      const res = await postContractorBilling(kode);
      toast(res?.message || `Kwitansi berhasil disahkan ke GL dengan Nomor Resmi ${res?.kode}.`, 'success');
      if (editingDraftKode === kode) {
        resetBillingFormState();
      }
      await refreshAfterMutation();
    } catch (err) {
      toast(err?.message || 'Gagal mengesahkan kwitansi ke Buku Besar.', 'error');
    } finally {
      setPostingKode('');
    }
  };

  // ── 6. Delete Billing Document ─────────────────────────────────────────────
  const handleDeleteBilling = async (kode) => {
    if (!window.confirm(`Yakin ingin membatalkan dan menghapus Draf Usulan Penagihan ${kode}?\n\nKarena dokumen ini masih berstatus DRAFT, penghapusan ini aman dan tidak akan merusak urutan penomoran resmi faktur.`)) {
      return;
    }

    setDeletingLoading(true);
    try {
      await deleteContractorBillingDraft(kode);
      toast(`Draf usulan penagihan ${kode} berhasil dihapus.`, 'success');
      if (editingDraftKode === kode) {
        resetBillingFormState();
      }
      await refreshAfterMutation();
    } catch (err) {
      toast(err?.message || 'Gagal menghapus draf usulan penagihan.', 'error');
    } finally {
      setDeletingLoading(false);
    }
  };

  // ── 7. Void Billing Handlers ────────────────────────────────────────────────
  const handleOpenVoidModal = (kode) => {
    setVoidTargetKode(kode);
    setVoidReason('');
    setVoidModalOpen(true);
  };

  const handleCloseVoidModal = () => {
    setVoidModalOpen(false);
    setVoidTargetKode('');
    setVoidReason('');
  };

  const handleConfirmVoid = async () => {
    if (!voidReason.trim()) {
      toast('Alasan pembatalan (VOID) wajib diisi.', 'warning');
      return;
    }
    setVoidingLoading(true);
    try {
      const res = await voidContractorBilling(voidTargetKode, { alasan: voidReason.trim() });
      toast(res?.message || `Kwitansi termin ${voidTargetKode} berhasil dibatalkan (VOID).`, 'success');
      handleCloseVoidModal();
      await refreshAfterMutation();
    } catch (err) {
      toast(err?.message || 'Gagal membatalkan kwitansi termin.', 'error');
    } finally {
      setVoidingLoading(false);
    }
  };

  // ── 8. PDF Preview Handlers ────────────────────────────────────────────────
  const handleOpenPreview = async (kode) => {
    setPreviewKode(kode);
    setPreviewModalOpen(true);
    setPreviewLoading(true);

    try {
      const token = localStorage.getItem('gl_token');
      const res = await fetch(`/api/sales/contractor-billings/${encodeURIComponent(kode)}/receipt-preview`, {
        headers: token ? { Authorization: 'Bearer ' + token } : {},
      });

      if (!res.ok) {
        throw new Error(`Gagal memuat dokumen (Status: ${res.status})`);
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      setPreviewPdfUrl(url);
    } catch (err) {
      toast(err?.message || 'Gagal merender preview PDF', 'error');
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleClosePreview = () => {
    setPreviewModalOpen(false);
    if (previewPdfUrl) {
      URL.revokeObjectURL(previewPdfUrl);
      setPreviewPdfUrl('');
    }
  };

  // ── Retention Claim Handlers ──────────────────────────────────────────────
  const handleOpenRetentionModal = (item) => {
    setSelectedRetentionItem(item);
    const today = getLocalDateStr();
    setRetentionTanggal(today);
    const retTotalSen = Number(item.retention_sen || 0);
    const retRemainingSen = item.retention_remaining_sen !== undefined
      ? Number(item.retention_remaining_sen)
      : (item.retention_claimed_at ? 0 : retTotalSen);
    setRetentionNominalInput(retRemainingSen > 0 ? senToInputStr(retRemainingSen) : '');
    setRetentionPpnTarifBp(null);
    const isTodayPkpValid = (() => {
      if (!isPkp || !pkpEffectiveDate || !today) return false;
      const tStr = String(today).slice(0, 10);
      const effStr = String(pkpEffectiveDate).slice(0, 10);
      if (tStr < effStr) return false;
      if (pkpRevokedDate && tStr >= String(pkpRevokedDate).slice(0, 10)) return false;
      return true;
    })();
    setRetentionPpnEnabled(isPkp && isTodayPkpValid);
    setRetentionKeterangan(`Pencairan saldo retensi masa pemeliharaan atas kwitansi ${item.kode}`);
    setRetentionModalOpen(true);
  };

  const handleCloseRetentionModal = () => {
    setRetentionModalOpen(false);
    setSelectedRetentionItem(null);
    setRetentionTanggal(getLocalDateStr());
    setRetentionNominalInput('');
    setRetentionPpnEnabled(false);
    setRetentionPpnTarifBp(null);
    setRetentionKeterangan('');
  };

  const handleConfirmClaimRetention = async () => {
    if (!selectedRetentionItem) return;
    const retTotalSen = Number(selectedRetentionItem.retention_sen || 0);
    const retRemainingSen = selectedRetentionItem.retention_remaining_sen !== undefined
      ? Number(selectedRetentionItem.retention_remaining_sen)
      : (selectedRetentionItem.retention_claimed_at ? 0 : retTotalSen);
    const claimNominalSen = rpInputToSen(retentionNominalInput);
    if (claimNominalSen <= 0) {
      toast('Masukkan nominal klaim retensi yang sah (> Rp 0).', 'warning');
      return;
    }
    if (claimNominalSen > retRemainingSen) {
      toast(
        `Nominal klaim retensi (${formatRp(claimNominalSen / 100)}) melebihi sisa retensi tersedia (${formatRp(retRemainingSen / 100)}).`,
        'error'
      );
      return;
    }
    if (isRetentionPkpIntervalValid && retentionPpnEnabled) {
      if (!isPkp) {
        toast('Perusahaan belum terdaftar PKP di Pengaturan.', 'error');
        return;
      }
      if (!pkpEffectiveDate) {
        toast('Perusahaan terdaftar PKP namun tanggal pengukuhan (pkp_effective_date) belum diisi pada Pengaturan Profil.', 'error');
        return;
      }
      if (retentionTanggal < pkpEffectiveDate) {
        toast(`Tanggal penagihan retensi (${retentionTanggal}) mendahului tanggal pengukuhan PKP (${pkpEffectiveDate}). PPN tidak dapat dipungut.`, 'error');
        return;
      }
      if (pkpRevokedDate && retentionTanggal >= pkpRevokedDate) {
        toast(`Tanggal penagihan retensi (${retentionTanggal}) berada pada atau setelah tanggal pencabutan PKP (${pkpRevokedDate}). PPN tidak dapat dipungut.`, 'error');
        return;
      }
      if (!isValidTaxId(selectedRetentionItem?.customer_npwp)) {
        toast('Pelanggan wajib memiliki NPWP/NIK valid (minimal 15 digit) untuk menerbitkan tagihan retensi ber-PPN.', 'error');
        return;
      }
    }
    setClaimingRetention(true);
    try {
      const res = await claimContractorRetention(selectedRetentionItem.kode, {
        tanggal: retentionTanggal,
        sumber_invoice_kode: selectedRetentionItem.kode,
        nominal_retensi_sen: claimNominalSen,
        ppn_enabled: Boolean(isRetentionPkpIntervalValid && retentionPpnEnabled),
        ppn_tarif_bp: (isRetentionPkpIntervalValid && retentionPpnEnabled) ? (retentionPpnTarifBp || null) : null,
        keterangan: retentionKeterangan,
      });
      toast(`Retensi berhasil dicairkan! Dokumen faktur tagihan resmi: ${res.retention_kode}`, 'success');
      handleCloseRetentionModal();
      await refreshAfterMutation();
    } catch (err) {
      toast(err?.message || 'Gagal mencairkan retensi', 'error');
    } finally {
      setClaimingRetention(false);
    }
  };

  const voidTarget = billingsList.find((b) => b.kode === voidTargetKode) || null;

  return (
    <div className="h-full flex flex-col min-h-0 bg-[var(--color-bg)]">
      {/* HEADER SECTION */}
      <div className="flex-none p-5 border-b border-[var(--color-border)] bg-[var(--color-surface)]">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold text-[var(--color-text)] flex items-center gap-2">
              <span className="p-1.5 rounded-lg bg-[var(--color-blue-light)] text-[var(--color-blue)]">🧾</span>
              Kwitansi & Termin Kontraktor
            </h1>
            <p className="text-xs text-[var(--color-muted)] mt-0.5">
              Alur kerja aman 2 tahap (Draft Proposal → Pengesahan Pendapatan GL berdasar Berita Acara Fisik).
            </p>
          </div>

          <div className="flex items-center gap-2 bg-[var(--color-bg)] p-1 rounded-lg border border-[var(--color-border)]">
            <button
              type="button"
              onClick={() => setActiveTab('create')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition ${activeTab === 'create'
                  ? 'bg-[var(--color-surface)] text-[var(--color-blue)] shadow-sm'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                }`}
            >
              {editingDraftKode ? `✏️ Edit Draf (${editingDraftKode})` : '+ Buat Draf Usulan Penagihan'}
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('list')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition ${activeTab === 'list'
                  ? 'bg-[var(--color-surface)] text-[var(--color-blue)] shadow-sm'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                }`}
            >
              Daftar Penagihan & Kwitansi ({billingsList.length})
            </button>
          </div>
        </div>
      </div>

      {/* CONTENT AREA */}
      <div className="flex-1 min-h-0 overflow-y-auto p-5">
        {activeTab === 'create' ? (
          <div className="space-y-4">
            {editingDraftKode && (
              <div className="p-3 bg-[var(--color-amber-light)] border border-[var(--color-amber)] rounded-lg flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-[var(--color-amber-dark)] shadow-xs">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-bold text-sm">✏️ Mode Edit Draf Usulan:</span>
                  <span className="font-mono font-bold bg-white/80 px-2 py-0.5 rounded border border-[var(--color-amber)]/40 text-[var(--color-text)]">
                    {editingDraftKode}
                  </span>
                  <span className="text-[var(--color-muted)] text-[11px]">
                    (Dokumen draf sementara belum disahkan ke GL. Aman diedit tanpa meninggalkan celah nomor urut resmi)
                  </span>
                </div>
                <button
                  type="button"
                  onClick={handleCancelEdit}
                  className="px-3 py-1 bg-white border border-[var(--color-amber)] text-xs font-semibold rounded hover:bg-amber-50 self-start sm:self-auto shadow-xs transition"
                >
                  ✕ Batal Edit (Buat Baru)
                </button>
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
              {/* LEFT COLUMN: PARAMETER & KALKULATOR (7 COLS) */}
              <div className="lg:col-span-7 space-y-5">
                {/* CARD 1: IDENTITAS PROYEK & KLIEN */}
                <Card className="p-4 space-y-4">
                  <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2.5">
                    <h2 className="text-sm font-bold text-[var(--color-text)] flex items-center gap-2">
                      <span className="text-[var(--color-blue)]">🏢</span>
                      1. Identitas Proyek & Pemilik Kontrak
                    </h2>
                    {loadingContext && (
                      <span className="text-xs text-[var(--color-blue)] animate-pulse">
                        Memuat data kontekstual proyek...
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                    <div className="md:col-span-2">
                      <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                        Pilih Proyek Konstruksi / Interior <span className="text-[var(--color-red)]">*</span>
                      </label>
                      <select
                        value={selectedProjectKode}
                        onChange={(e) => handleProjectChange(e.target.value)}
                        className={inputClass}
                      >
                        <option value="">-- Pilih Proyek Aktif --</option>
                        {projects.map((p) => (
                          <option key={p.kode} value={p.kode}>
                            {p.kode} - {p.nama} ({p.customer_kode || 'Klien'})
                          </option>
                        ))}
                      </select>
                    </div>

                    {!projectCtx && (
                      <div className="md:col-span-2 p-8 rounded-xl border-2 border-dashed border-[var(--color-border)] bg-[var(--color-surface)]/60 text-center space-y-3">
                        <div className="w-12 h-12 mx-auto rounded-full bg-[var(--color-blue-light)] text-[var(--color-blue)] flex items-center justify-center text-2xl shadow-xs">
                          🏗️
                        </div>
                        <div>
                          <h3 className="text-sm font-bold text-[var(--color-text)]">
                            Silakan Pilih Proyek Konstruksi / Interior di Atas
                          </h3>
                          <p className="text-xs text-[var(--color-muted)] max-w-md mx-auto mt-1 leading-relaxed">
                            Sistem akan memuat identitas SPK, pemilik kontrak, kalkulator opname fisik presisi, 4 pilar plafon interaktif, serta mutasi kas/bank resmi.
                          </p>
                        </div>
                      </div>
                    )}

                    {projectCtx && (
                      <div className="md:col-span-2 space-y-4">
                        {/* COMPACT LEGAL CLIENT BADGE (ERGONOMIC) */}
                        <div className="p-3 bg-[var(--color-surface-hover)] border border-[var(--color-border)] rounded-lg flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs">
                          <div className="space-y-1">
                            <div className="flex items-center gap-2 flex-wrap">
                              <span className="text-sm font-bold text-[var(--color-text)] flex items-center gap-1.5">
                                <span>🏢</span> {projectCtx.customer?.nama || 'Klien Proyek'}
                              </span>
                              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-muted)] font-semibold">
                                NPWP: {projectCtx.customer?.npwp || 'Non-NPWP'}
                              </span>
                            </div>
                            <div className="text-xs text-[var(--color-muted)] flex items-center gap-1">
                              <span>📍</span> {projectCtx.customer?.alamat || 'Alamat kantor klien tidak tercatat'}
                            </div>
                          </div>
                          <div className="text-left sm:text-right text-xs shrink-0 pt-1 sm:pt-0 border-t sm:border-t-0 border-[var(--color-border)]/50">
                            <div className="text-[10px] text-[var(--color-muted)] font-semibold uppercase">Customer ID</div>
                            <div className="font-mono font-bold text-[var(--color-blue)]">{projectCtx.customer?.kode || '-'}</div>
                          </div>
                        </div>

                        {/* SUB-GRUP ADMINISTRASI KONTRAK & PENAGIHAN */}
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                          <div>
                            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                              No. SPK / Kontrak Proyek
                            </label>
                            <input
                              type="text"
                              value={spkNo}
                              onChange={(e) => setSpkNo(e.target.value)}
                              placeholder="contoh: 045/SPK-DIR/VIII/2026"
                              className={inputClass}
                            />
                          </div>

                          <div>
                            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                              Tanggal Dokumen Penagihan <span className="text-[var(--color-red)]">*</span>
                            </label>
                            <input
                              type="date"
                              value={tanggal}
                              onChange={(e) => setTanggal(e.target.value)}
                              className={inputClass}
                            />
                          </div>

                          <div>
                            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                              Nama Penerima / PIC Klien (U.p.)
                            </label>
                            <input
                              type="text"
                              value={picNama}
                              onChange={(e) => setPicNama(e.target.value)}
                              placeholder="contoh: Bpk. Ir. Hendra Gunawan"
                              className={inputClass}
                            />
                          </div>

                          <div>
                            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                              Jabatan Penerima / PIC Klien
                            </label>
                            <input
                              type="text"
                              value={picJabatan}
                              onChange={(e) => setPicJabatan(e.target.value)}
                              placeholder="contoh: Project Director / Site Manager"
                              className={inputClass}
                            />
                          </div>

                          <div className="md:col-span-2">
                            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                              Alamat Site / Lapangan Proyek
                            </label>
                            <input
                              type="text"
                              value={siteAddress}
                              onChange={(e) => setSiteAddress(e.target.value)}
                              placeholder="contoh: Jl. Senopati Raya No. 45, Jakarta Selatan"
                              className={inputClass}
                            />
                          </div>

                          <div className="md:col-span-2">
                            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                              Uraian / Keterangan Penagihan Termin (Tersimpan ke Database)
                            </label>
                            <input
                              type="text"
                              value={keterangan}
                              onChange={(e) => setKeterangan(e.target.value)}
                              placeholder={
                                numProgres > 0 && projectCtx?.project?.nama
                                  ? `Default: Draft Termin Fisik ${numProgres}% - ${projectCtx.project.nama}`
                                  : 'contoh: Termin 1 Pembongkaran Dinding & Pengecoran Lantai 2 (atau kosongkan untuk default)'
                              }
                              className={inputClass}
                            />
                            <p className="text-[10px] text-[var(--color-muted)] mt-1">
                              Keterangan resmi ini tersimpan permanen ke database dan dibukukan ke Buku Besar (GL). Kosongkan jika ingin format otomatis.
                            </p>
                          </div>
                        </div>

                        {/* SUB-GRUP BERITA ACARA PEMERIKSAAN (BAP OPNAME FISIK) */}
                        <div className="p-3 bg-[var(--color-blue-light)]/25 border border-[var(--color-blue-light)] rounded-lg space-y-2.5">
                          <div className="flex items-center justify-between">
                            <div className="text-xs font-bold text-[var(--color-text)] flex items-center gap-1.5">
                              <span>📋</span> Berita Acara Pemeriksaan Fisik (BAP Opname Lapangan)
                            </div>
                            <span className="text-[10px] text-[var(--color-blue)] font-bold px-2 py-0.5 rounded bg-[var(--color-blue-light)]">
                              Dasar Hukum Termin
                            </span>
                          </div>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                            <div>
                              <label className="block text-[11px] font-semibold text-[var(--color-text)] mb-1">
                                Nomor Dokumen BAP Opname
                              </label>
                              <input
                                type="text"
                                value={bapNo}
                                onChange={(e) => setBapNo(e.target.value)}
                                placeholder="contoh: 03/BAP/X/2026 (Opsional di Draf)"
                                className={inputClass}
                              />
                            </div>
                            <div>
                              <label className="block text-[11px] font-semibold text-[var(--color-text)] mb-1">
                                Tanggal Penandatanganan BAP
                              </label>
                              <input
                                type="date"
                                value={bapTanggal}
                                onChange={(e) => setBapTanggal(e.target.value)}
                                className={inputClass}
                              />
                            </div>
                          </div>
                          <p className="text-[10px] text-[var(--color-muted)] italic">
                            Nomor dan tanggal BAP menjadi rujukan legal Berita Acara saat kwitansi disahkan menjadi piutang resmi di Buku Besar (GL).
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                </Card>

                {/* CARD 2: KALKULATOR BOBOT PRESTASI & PEMOTONGAN */}
                {projectCtx && (
                  <Card className="p-4 space-y-4">
                    <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2.5">
                      <h2 className="text-sm font-bold text-[var(--color-text)] flex items-center gap-2">
                        <span className="text-[var(--color-green)]">📐</span>
                        2. Kalkulator Bobot Prestasi & Pemotongan
                      </h2>
                      <span className="text-[11px] text-[var(--color-muted)] font-medium">
                        (Input Sadar Pengguna — Zero Default)
                      </span>
                    </div>

                    {/* KARTU STATUS PLAFON KONTRAK & KOMITMEN DRAF (ANTI-SILUMAN) */}
                    <div className="p-3.5 bg-[var(--color-surface)] rounded-xl border border-[var(--color-border)] space-y-3 shadow-xs">
                      <div className="flex items-center justify-between">
                        <div className="text-xs font-bold text-[var(--color-text)] flex items-center gap-1.5">
                          <span>📊</span> Realisasi Plafon & Komitmen Termin Kontrak
                        </div>
                        <span className="text-[10px] text-[var(--color-muted)] font-mono">
                          Plafon Total: {formatRp(nilaiKontrakRp)}
                        </span>
                      </div>

                      {/* STACKED VISUAL PROGRESS BAR */}
                      <div className="w-full bg-[var(--color-border)]/50 rounded-full h-2.5 overflow-hidden flex">
                        {cumulativeProgresPersen > 0 && (
                          <div
                            className="bg-[var(--color-green)] h-full transition-all duration-300"
                            style={{ width: `${Math.min(100, cumulativeProgresPersen)}%` }}
                            title={`Sudah Sah ke GL: ${cumulativeProgresPersen}% (${formatRp(totalInvoicedBrutoRp)})`}
                          />
                        )}
                        {pendingDraftProgresPersen > 0 && (
                          <div
                            className="bg-[var(--color-amber)] h-full transition-all duration-300 opacity-90"
                            style={{ width: `${Math.min(100 - cumulativeProgresPersen, pendingDraftProgresPersen)}%` }}
                            title={`Draf Usulan Belum GL: ${pendingDraftProgresPersen}% (${formatRp(pendingDraftBrutoRp)})`}
                          />
                        )}
                      </div>

                      {/* 4 GRID METRICS (MENCERMINKAN STATUS DRAF SECARA TRANSPARAN & INTERAKTIF) */}
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                        {/* KARTU 1: NILAI KONTRAK */}
                        <div
                          role="button"
                          tabIndex={0}
                          onClick={handleCardClickProject}
                          onKeyDown={(e) => e.key === 'Enter' && handleCardClickProject()}
                          className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]/70 hover:border-[var(--color-blue)] hover:shadow-md cursor-pointer transition-all duration-150 active:scale-[0.98] group flex flex-col justify-between"
                          title="Klik untuk melihat rincian master proyek, SPK, dan pemilik kontrak"
                        >
                          <div>
                            <div className="flex items-center justify-between">
                              <div className="text-[10px] uppercase font-bold text-[var(--color-muted)] group-hover:text-[var(--color-blue)]">
                                Nilai Kontrak
                              </div>
                              <span className="text-[9px] font-bold text-[var(--color-blue)] opacity-0 group-hover:opacity-100 transition-opacity">
                                Detail ↗
                              </span>
                            </div>
                            <div className="text-xs sm:text-sm font-black text-[var(--color-text)] mt-0.5 truncate group-hover:text-[var(--color-blue)]">
                              {formatRp(nilaiKontrakRp)}
                            </div>
                          </div>
                          <div className="text-[10px] text-[var(--color-muted)] mt-1 flex items-center justify-between border-t border-[var(--color-border)]/40 pt-1">
                            <span>100% Plafon Fisik</span>
                            <span className="text-[9px] text-[var(--color-blue)] font-medium">Buka Proyek ↗</span>
                          </div>
                        </div>

                        {/* KARTU 2: SAH DI GL */}
                        <div
                          role="button"
                          tabIndex={0}
                          onClick={handleCardClickPosted}
                          onKeyDown={(e) => e.key === 'Enter' && handleCardClickPosted()}
                          className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]/70 hover:border-[var(--color-green)] hover:shadow-md cursor-pointer transition-all duration-150 active:scale-[0.98] group flex flex-col justify-between"
                          title="Klik untuk membuka riwayat kwitansi termin yang telah disahkan ke Buku Besar (GL)"
                        >
                          <div>
                            <div className="flex items-center justify-between">
                              <div className="text-[10px] uppercase font-bold text-[var(--color-green)] flex items-center gap-1">
                                <span>✓ Sah di GL</span>
                              </div>
                              <span className="text-[9px] font-bold text-[var(--color-green)] opacity-0 group-hover:opacity-100 transition-opacity">
                                Lihat GL ↗
                              </span>
                            </div>
                            <div className="text-xs sm:text-sm font-black text-[var(--color-green)] mt-0.5 truncate">
                              {formatRp(totalInvoicedBrutoRp)}
                            </div>
                          </div>
                          <div className="text-[10px] text-[var(--color-muted)] mt-1 flex items-center justify-between border-t border-[var(--color-border)]/40 pt-1">
                            <span><strong>{cumulativeProgresPersen}%</strong> ({billingSummary.total_posted_termin_count || 0} termin)</span>
                            <span className="text-[9px] text-[var(--color-green)] font-medium">Ke Daftar ↗</span>
                          </div>
                        </div>

                        {/* KARTU 3: DRAF TERBUKA */}
                        <div
                          role="button"
                          tabIndex={0}
                          onClick={handleCardClickDraft}
                          onKeyDown={(e) => e.key === 'Enter' && handleCardClickDraft()}
                          className={`p-2.5 rounded-lg border transition-all duration-150 active:scale-[0.98] cursor-pointer group flex flex-col justify-between ${pendingDraftBrutoRp > 0
                              ? 'bg-[var(--color-amber-light)] border-[var(--color-amber)] text-[var(--color-amber-dark)] hover:shadow-md'
                              : 'bg-[var(--color-bg)] border-[var(--color-border)]/70 hover:border-[var(--color-amber)] hover:shadow-md'
                            }`}
                          title="Klik untuk mengelola draf usulan penagihan (Posting GL, Edit, atau Hapus)"
                        >
                          <div>
                            <div className="flex items-center justify-between">
                              <div className="text-[10px] uppercase font-bold text-[var(--color-amber-dark)] flex items-center gap-1">
                                <span>⏳ Draf Terbuka</span>
                              </div>
                              <span className="text-[9px] font-bold text-[var(--color-amber-dark)] opacity-0 group-hover:opacity-100 transition-opacity">
                                Kelola ↗
                              </span>
                            </div>
                            <div className="text-xs sm:text-sm font-black text-[var(--color-amber-dark)] mt-0.5 truncate">
                              {formatRp(pendingDraftBrutoRp)}
                            </div>
                          </div>
                          <div className="text-[10px] text-[var(--color-muted)] mt-1 flex items-center justify-between border-t border-[var(--color-amber)]/30 pt-1">
                            <span>
                              {pendingDraftBrutoRp > 0 ? (
                                <strong>{pendingDraftProgresPersen}% ({nonEditingDrafts.length} draf)</strong>
                              ) : (
                                'Nihil (0 Draf)'
                              )}
                            </span>
                            <span className="text-[9px] text-[var(--color-amber-dark)] font-medium">Keputusan ↗</span>
                          </div>
                        </div>

                        {/* KARTU 4: SISA BEBAS PLAFON */}
                        <div
                          role="button"
                          tabIndex={0}
                          onClick={handleCardClickRemaining}
                          onKeyDown={(e) => e.key === 'Enter' && handleCardClickRemaining()}
                          className={`p-2.5 rounded-lg border transition-all duration-150 active:scale-[0.98] cursor-pointer group flex flex-col justify-between ${isContractFull
                              ? 'bg-[var(--color-amber-light)] border-[var(--color-amber)] text-[var(--color-amber-dark)] opacity-70 cursor-not-allowed'
                              : 'bg-[var(--color-bg)] border-[var(--color-border)]/70 hover:border-[var(--color-blue)] hover:shadow-md'
                            }`}
                          title="Klik untuk mengisi formulir dengan sisa bebas plafon secara otomatis (Auto-fill)"
                        >
                          <div>
                            <div className="flex items-center justify-between">
                              <div className="text-[10px] uppercase font-bold text-[var(--color-muted)] group-hover:text-[var(--color-blue)]">
                                Sisa Bebas Plafon
                              </div>
                              <span className="text-[9px] font-bold text-[var(--color-blue)] opacity-0 group-hover:opacity-100 transition-opacity">
                                Gunakan ⚡
                              </span>
                            </div>
                            <div className={`text-xs sm:text-sm font-black mt-0.5 truncate ${isContractFull ? 'text-[var(--color-amber-dark)]' : 'text-[var(--color-blue)]'
                              }`}>
                              {formatRp(effectiveMaxBrutoRp)}
                            </div>
                          </div>
                          <div className="text-[10px] text-[var(--color-muted)] mt-1 flex items-center justify-between border-t border-[var(--color-border)]/40 pt-1">
                            <span>Sisa: <strong className="text-[var(--color-text)]">{effectiveMaxProgresPersen.toFixed(2)}%</strong></span>
                            {!isContractFull && (
                              <span className="text-[9px] text-[var(--color-blue)] font-bold group-hover:underline">Isi Form ⚡</span>
                            )}
                          </div>
                        </div>
                      </div>

                      {/* ACTIONABLE DRAFT DECISION CALLOUT: JIKA ADA DRAF MENGGANTUNG UNTUK PROYEK INI */}
                      {nonEditingDrafts.length > 0 && (
                        <div className="p-3 bg-[var(--color-amber-light)] border border-[var(--color-amber)] rounded-lg text-xs space-y-2">
                          <div className="flex items-center justify-between flex-wrap gap-1">
                            <div className="flex items-center gap-1.5 font-bold text-[var(--color-amber-dark)]">
                              <span>⚠️</span>
                              <span>Perhatian: Ada {nonEditingDrafts.length} Draf Usulan Menggantung untuk Proyek Ini</span>
                            </div>
                            <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-white/90 border border-[var(--color-amber)]/40 text-[var(--color-text)]">
                              Komitmen: {formatRp(pendingDraftBrutoRp)}
                            </span>
                          </div>
                          <p className="text-[11px] text-[var(--color-text)] leading-relaxed opacity-90">
                            Draf usulan belum masuk Buku Besar GL. Segera ambil keputusan agar tidak menimbulkan kerancuan sisa batas opname lapangan:
                          </p>
                          <div className="divide-y divide-[var(--color-amber)]/30 border-t border-[var(--color-amber)]/30 pt-1.5 space-y-1.5">
                            {nonEditingDrafts.map((dr) => (
                              <div key={dr.kode} className="flex flex-col sm:flex-row sm:items-center justify-between pt-1 gap-2">
                                <div className="text-xs">
                                  <span className="font-mono font-bold text-[var(--color-text)]">{dr.kode}</span>
                                  <span className="ml-2 font-medium text-[var(--color-amber-dark)]">
                                    Termin {dr.progres_persen}% ({formatRp(dr.total_sen / 100)})
                                  </span>
                                  <span className="ml-1 text-[10px] text-[var(--color-muted)]">({dr.tanggal})</span>
                                </div>
                                <div className="flex items-center gap-1.5 self-end sm:self-auto">
                                  <button
                                    type="button"
                                    onClick={() => handlePostBilling(dr.kode)}
                                    className="px-2.5 py-1 bg-[var(--color-green)] text-white text-[11px] font-bold rounded hover:opacity-90 transition shadow-xs flex items-center gap-1"
                                    title="Sahkan Draf ini ke Buku Besar (GL) sekarang"
                                  >
                                    ⚖ Sahkan GL
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => handleStartEditDraft(dr)}
                                    className="px-2 py-1 bg-white border border-[var(--color-amber)] text-[var(--color-amber-dark)] text-[11px] font-semibold rounded hover:bg-amber-50 transition"
                                    title="Buka draf ini ke kalkulator untuk diedit"
                                  >
                                    ✏️ Edit
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => handleDeleteBilling(dr.kode)}
                                    className="px-2 py-1 bg-white border border-[var(--color-red)]/40 text-[var(--color-red)] text-[11px] font-semibold rounded hover:bg-red-50 transition"
                                    title="Hapus draf sementara ini"
                                  >
                                    🗑 Hapus
                                  </button>
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>

                    {/* ALERT JIKA KONTRAK TELAH DITAGIH PENUH */}
                    {isContractFull && (
                      <div className="p-3 bg-[var(--color-amber-light)] border border-[var(--color-amber)] rounded-lg text-xs text-[var(--color-amber-dark)] flex items-center gap-2">
                        <span className="text-base">🔒</span>
                        <span>
                          <strong>Plafon Kontrak Penuh:</strong> Nilai kontrak proyek ini telah ditagihkan 100% pada termin-termin sebelumnya atau tersandera oleh draf terbuka. Penagihan termin baru dinonaktifkan.
                        </span>
                      </div>
                    )}

                    {/* BOBOT PROGRES FISIK (ZERO DEFAULT & INPUT ANGKA PRESISI / NOMINAL BULAT) */}
                    <div className="p-3.5 bg-[var(--color-surface-hover)] rounded-lg border border-[var(--color-border)] space-y-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <label className="text-xs font-bold text-[var(--color-text)] flex items-center gap-1.5">
                          <span>Prestasi Fisik Pekerjaan:</span>
                          <span className="text-[var(--color-red)]">*</span>
                        </label>
                        <div className="flex items-center gap-1 bg-[var(--color-bg)] p-0.5 rounded-md border border-[var(--color-border)]">
                          <button
                            type="button"
                            onClick={() => {
                              if (brutoInputMode !== 'NOMINAL') {
                                setBrutoInputMode('NOMINAL');
                              }
                            }}
                            className={`px-2 py-0.5 text-[11px] font-semibold rounded transition ${brutoInputMode === 'NOMINAL'
                                ? 'bg-[var(--color-blue)] text-white shadow-xs'
                                : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                              }`}
                          >
                            Rp Nominal Bulat
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              if (brutoInputMode !== 'PERCENT') {
                                setProgresPersen(numProgres > 0 ? String(numProgres) : '');
                                setBrutoInputMode('PERCENT');
                              }
                            }}
                            className={`px-2 py-0.5 text-[11px] font-semibold rounded transition ${brutoInputMode === 'PERCENT'
                                ? 'bg-[var(--color-blue)] text-white shadow-xs'
                                : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                              }`}
                          >
                            % Bantu Hitung
                          </button>
                        </div>
                        <span className="text-sm font-extrabold text-[var(--color-blue)]">
                          {brutoPrestasiSen > 0 ? `${formatRp(brutoPrestasiRp)} (${numProgres}%)` : 'Rp 0'}
                        </span>
                      </div>

                      {brutoInputMode === 'NOMINAL' ? (
                        <div className="space-y-1.5">
                          <CurrencyInput
                            id="progresPersenInput"
                            allowDecimal={true}
                            value={manualBrutoRp}
                            onChange={(e) => handleManualBrutoChange(extractCurrencyVal(e))}
                            disabled={isContractFull}
                            placeholder={`Ketik nominal bruto Rupiah bulat (maks: ${formatRp(effectiveMaxBrutoRp)})`}
                            className={`${inputClass} font-bold text-sm`}
                          />
                          <div className="flex items-center justify-between text-[11px] text-[var(--color-muted)] px-1">
                            <span>Nominal Rupiah mutlak dikunci tepat (persentase otomatis mengikuti sebagai indikator visual).</span>
                            {effectiveMaxBrutoSen > 0 && (
                              <button
                                type="button"
                                onClick={() => handleManualBrutoChange(senToInputStr(effectiveMaxBrutoSen))}
                                className="text-[var(--color-blue)] hover:underline font-semibold"
                              >
                                Isi Sisa Bulat ({formatRp(effectiveMaxBrutoRp)})
                              </button>
                            )}
                          </div>
                        </div>
                      ) : (
                        <div className="space-y-1.5">
                          <div className="relative">
                            <input
                              id="progresPersenInput"
                              type="number"
                              min="0.01"
                              max={Number(effectiveMaxProgresPersen.toFixed(4)) || 100}
                              step="any"
                              value={progresPersen}
                              onChange={(e) => handlePercentHelperChange(e.target.value)}
                              placeholder={`Ketik persentase bantu hitung (maks: ${effectiveMaxProgresPersen.toFixed(2)}%)`}
                              className={`${inputClass} font-bold text-sm`}
                              disabled={isContractFull}
                            />
                            <div className="absolute right-3 top-2.5 text-xs font-bold text-[var(--color-muted)] pointer-events-none">
                              %
                            </div>
                          </div>

                          <div className="flex items-center justify-between text-[11px] text-[var(--color-muted)] px-1">
                            <span>Alat bantu hitung: mengetik % akan mengonversi ke nominal Rupiah mutlak; mengganti tab tidak mengubah nominal terkunci.</span>
                            {effectiveMaxBrutoSen > 0 && (
                              <button
                                type="button"
                                onClick={() => {
                                  setBrutoInputMode('NOMINAL');
                                  handleManualBrutoChange(senToInputStr(effectiveMaxBrutoSen));
                                }}
                                className="text-[var(--color-blue)] hover:underline font-semibold"
                              >
                                Isi Sisa Penuh ({formatRp(effectiveMaxBrutoRp)})
                              </button>
                            )}
                          </div>

                          {/* QUICK PRESET CHIPS ERGONOMIC */}
                          {effectiveMaxProgresPersen > 0 && (
                            <div className="flex items-center gap-1.5 flex-wrap pt-1 px-1">
                              <span className="text-[10px] text-[var(--color-muted)] font-semibold uppercase tracking-wider">
                                Preset:
                              </span>
                              {[10, 20, 25, 30, 50]
                                .filter((pct) => pct <= effectiveMaxProgresPersen)
                                .map((pct) => (
                                  <button
                                    key={pct}
                                    type="button"
                                    onClick={() => handlePercentHelperChange(String(pct))}
                                    className={`px-2 py-0.5 rounded text-[11px] font-semibold transition border ${Number(progresPersen) === pct
                                        ? 'bg-[var(--color-blue)] text-white border-[var(--color-blue)] shadow-xs font-bold'
                                        : 'bg-[var(--color-bg)] text-[var(--color-text)] border-[var(--color-border)] hover:border-[var(--color-blue)] hover:bg-[var(--color-surface)]'
                                      }`}
                                  >
                                    {pct}%
                                  </button>
                                ))}
                              <button
                                type="button"
                                onClick={() => {
                                  setBrutoInputMode('NOMINAL');
                                  handleManualBrutoChange(senToInputStr(effectiveMaxBrutoSen));
                                }}
                                className="px-2 py-0.5 rounded text-[11px] font-bold transition border bg-[var(--color-blue-light)] text-[var(--color-blue)] border-[var(--color-blue)]/40 hover:bg-[var(--color-blue-light)]/80"
                              >
                                ⚡ Sisa Penuh ({formatRp(effectiveMaxBrutoRp)})
                              </button>
                            </div>
                          )}
                        </div>
                      )}

                      {isOverBilling && (
                        <div className="p-2 bg-[var(--color-red-light)] border border-[var(--color-red)] rounded text-xs text-[var(--color-red-dark)] flex items-center gap-1.5 font-medium">
                          <span>⚠️</span>
                          <span>
                            <strong>Melebihi Sisa Plafon:</strong> Pengajuan bruto ({formatRp(brutoPrestasiRp)}) melebihi sisa plafon kontrak yang tersedia ({formatRp(effectiveMaxBrutoRp)}). Maksimal {effectiveMaxProgresPersen.toFixed(2)}%.
                          </span>
                        </div>
                      )}
                    </div>

                    {/* PEMOTONGAN UANG MUKA (DP) */}
                    <div className="p-3.5 bg-[var(--color-surface-hover)] rounded-lg border border-[var(--color-border)] space-y-3">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="text-xs font-bold text-[var(--color-text)]">
                            Pemotongan Uang Muka (DP)
                          </div>
                          <div className="text-[11px] text-[var(--color-muted)]">
                            Sisa DP Aktif Tersedia:{' '}
                            <strong className="text-[var(--color-amber)]">{formatRp(totalActiveDpRp)}</strong>
                            {totalActiveDpVatRp > 0 && (
                              <span className="ml-1">
                                (Pokok DP: {formatRp(totalActiveDpBaseRp)} + PPN DP disetor: {formatRp(totalActiveDpVatRp)})
                              </span>
                            )}
                          </div>
                        </div>
                        <span className="text-sm font-bold text-[var(--color-red)]">
                          - {formatRp(dpDeductionRp)}
                        </span>
                      </div>

                      {totalActiveDpRp > 0 ? (
                        <>
                          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                            {[
                              { id: 'PRO_RATA', label: 'Pro-Rata (% Fisik)' },
                              { id: 'CUSTOM_PERCENT', label: 'Persen Khusus' },
                              { id: 'FIXED', label: 'Nominal Tetap' },
                              { id: 'NONE', label: 'Tanpa Potongan (0%)' },
                            ].map((m) => (
                              <button
                                key={m.id}
                                type="button"
                                onClick={() => {
                                  setDpMode(m.id);
                                  if (m.id !== 'CUSTOM_PERCENT') setDpCustomPercent('');
                                  if (m.id !== 'FIXED') setDpFixedNominal('');
                                }}
                                className={`px-2 py-1.5 text-xs font-semibold rounded-md border text-center transition ${dpMode === m.id
                                    ? 'bg-[var(--color-blue-light)] text-[var(--color-blue)] border-[var(--color-blue)] font-bold shadow-xs'
                                    : 'bg-[var(--color-bg)] text-[var(--color-muted)] border-[var(--color-border)] hover:bg-[var(--color-surface)]'
                                  }`}
                              >
                                {m.label}
                              </button>
                            ))}
                          </div>

                          {dpMode === 'CUSTOM_PERCENT' && (
                            <div className="flex items-center gap-2 pt-1">
                              <label className="text-xs text-[var(--color-text)]">Persentase Potongan DP (%):</label>
                              <input
                                type="number"
                                min="0"
                                max="100"
                                step="0.5"
                                value={dpCustomPercent}
                                onChange={(e) => setDpCustomPercent(e.target.value)}
                                placeholder="contoh: 20"
                                className="w-24 px-2 py-1 text-sm bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md font-bold"
                              />
                            </div>
                          )}

                          {dpMode === 'FIXED' && (
                            <div className="pt-1">
                              <label className="block text-xs text-[var(--color-text)] mb-1">
                                Nominal Potongan DP (Rp):
                              </label>
                              <CurrencyInput
                                allowDecimal={true}
                                value={dpFixedNominal}
                                onChange={(e) => setDpFixedNominal(extractCurrencyVal(e))}
                                className={inputClass}
                              />
                            </div>
                          )}
                        </>
                      ) : (
                        <div className="text-xs text-[var(--color-muted)] italic p-2 bg-[var(--color-bg)] rounded border border-[var(--color-border)]/60">
                          Tidak ada saldo uang muka (DP) aktif yang tercatat untuk proyek ini.
                        </div>
                      )}
                    </div>

                    {/* POTONGAN RETENSI (AMOUNT-FIRST & ZERO DEFAULT - USER EXPLICIT CHOICE) */}
                    <div className="p-3.5 bg-[var(--color-surface-hover)] rounded-lg border border-[var(--color-border)] space-y-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <input
                            type="checkbox"
                            id="retentionCheck"
                            checked={retentionEnabled}
                            onChange={(e) => {
                              const checked = e.target.checked;
                              setRetentionEnabled(checked);
                              if (!checked) {
                                setRetentionInputMode('NOMINAL');
                                setRetentionNominalRp('');
                                setRetentionPercent('');
                              }
                            }}
                            className="w-4 h-4 text-[var(--color-blue)] rounded cursor-pointer"
                          />
                          <label
                            htmlFor="retentionCheck"
                            className="text-xs font-bold text-[var(--color-text)] cursor-pointer"
                          >
                            Kenakan Potongan Retensi Pemeliharaan {retentionEnabled && numRetention > 0 ? `(${numRetention}%)` : ''}
                          </label>
                        </div>
                        <span className="text-sm font-bold text-[var(--color-red)]">
                          - {formatRp(retentionRp)}
                        </span>
                      </div>

                      {retentionEnabled && (
                        <div className="space-y-2 pt-1 pl-6">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex items-center gap-1 bg-[var(--color-bg)] p-0.5 rounded-md border border-[var(--color-border)]">
                              <button
                                type="button"
                                onClick={() => {
                                  if (retentionInputMode !== 'NOMINAL') {
                                    setRetentionInputMode('NOMINAL');
                                  }
                                }}
                                className={`px-2 py-0.5 text-[11px] font-semibold rounded transition ${retentionInputMode === 'NOMINAL'
                                    ? 'bg-[var(--color-blue)] text-white shadow-xs'
                                    : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                                  }`}
                              >
                                Rp Nominal Bulat
                              </button>
                              <button
                                type="button"
                                onClick={() => {
                                  if (retentionInputMode !== 'PERCENT') {
                                    setRetentionPercent(numRetention > 0 ? String(numRetention) : '');
                                    setRetentionInputMode('PERCENT');
                                  }
                                }}
                                className={`px-2 py-0.5 text-[11px] font-semibold rounded transition ${retentionInputMode === 'PERCENT'
                                    ? 'bg-[var(--color-blue)] text-white shadow-xs'
                                    : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                                  }`}
                              >
                                % Bantu Hitung
                              </button>
                            </div>
                            {brutoPrestasiSen > 0 && (
                              <div className="flex items-center gap-1.5">
                                <span className="text-[10px] text-[var(--color-muted)] font-semibold uppercase">Hitung cepat:</span>
                                {[5, 10].map((pct) => (
                                  <button
                                    key={pct}
                                    type="button"
                                    onClick={() => handleRetentionPercentHelperChange(String(pct))}
                                    className="px-2 py-0.5 rounded text-[11px] font-semibold border bg-[var(--color-bg)] text-[var(--color-text)] border-[var(--color-border)] hover:border-[var(--color-blue)] transition"
                                  >
                                    {pct}%
                                  </button>
                                ))}
                              </div>
                            )}
                          </div>

                          {retentionInputMode === 'NOMINAL' ? (
                            <div className="space-y-1">
                              <CurrencyInput
                                allowDecimal={true}
                                value={retentionNominalRp}
                                onChange={(e) => handleRetentionNominalChange(extractCurrencyVal(e))}
                                placeholder="Ketik nominal potongan retensi (Rp)"
                                className={`${inputClass} font-bold text-xs`}
                              />
                              <p className="text-[11px] text-[var(--color-muted)]">
                                Nominal retensi mutlak dikunci tepat{numRetention > 0 ? ` (setara ${numRetention}% dari bruto prestasi)` : ''}.
                              </p>
                            </div>
                          ) : (
                            <div className="space-y-1">
                              <div className="flex items-center gap-2">
                                <input
                                  type="number"
                                  min="0.01"
                                  max="100"
                                  step="any"
                                  value={retentionPercent}
                                  onChange={(e) => handleRetentionPercentHelperChange(e.target.value)}
                                  placeholder="contoh: 5"
                                  className="w-28 px-2 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md font-bold"
                                />
                                <span className="text-xs text-[var(--color-muted)]">
                                  % (Alat bantu hitung ke nominal Rupiah mutlak)
                                </span>
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>

                    {/* PPN & FAKTUR PAJAK */}
                    <div className="p-3 bg-[var(--color-surface-hover)] rounded-lg border border-[var(--color-border)] space-y-2">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <input
                            type="checkbox"
                            id="ppnEnabledToggle"
                            disabled={!canApplyPpn || isLockedMandatoryPpn}
                            checked={canApplyPpn && effectivePpnEnabled}
                            onChange={(e) => {
                              if (isLockedMandatoryPpn) return;
                              const checked = e.target.checked;
                              setPpnEnabled(checked);
                              setPpnUserToggledOff(!checked);
                              if (!checked) {
                                setNoFakturPajak('');
                              }
                            }}
                            className="h-4 w-4 rounded text-[var(--color-blue)] focus:ring-[var(--color-blue)] cursor-pointer disabled:cursor-not-allowed disabled:opacity-50"
                          />
                          <label
                            htmlFor="ppnEnabledToggle"
                            className={`text-xs font-bold text-[var(--color-text)] flex items-center gap-1.5 flex-wrap ${!canApplyPpn || isLockedMandatoryPpn ? 'cursor-not-allowed opacity-75' : 'cursor-pointer'}`}
                          >
                            <span>🏛️</span> Kenakan PPN {ppnTarifBp ? `${Number((ppnTarifBp / 100).toFixed(2))}%` : ''} (Faktur Pajak)
                            {isLockedMandatoryPpn ? (
                              <span className="ml-1 text-[10px] font-semibold px-1.5 py-0.5 rounded bg-[var(--color-blue-light)] text-[var(--color-blue)] border border-[var(--color-blue)]/30">
                                (Terkunci Wajib PPN — Memotong DP PKP)
                              </span>
                            ) : !isPkp ? (
                              <span className="ml-1 text-[10px] font-normal px-1.5 py-0.5 rounded bg-[var(--color-muted)]/10 text-[var(--color-muted)]">
                                (Perusahaan Non-PKP)
                              </span>
                            ) : !pkpEffectiveDate ? (
                              <span className="ml-1 text-[10px] font-normal px-1.5 py-0.5 rounded bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]">
                                (Tgl Pengukuhan PKP Belum Diatur)
                              </span>
                            ) : tanggal && tanggal < pkpEffectiveDate ? (
                              <span className="ml-1 text-[10px] font-normal px-1.5 py-0.5 rounded bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]">
                                (Belum Efektif PKP: per {pkpEffectiveDate})
                              </span>
                            ) : pkpRevokedDate && tanggal && tanggal >= pkpRevokedDate ? (
                              <span className="ml-1 text-[10px] font-normal px-1.5 py-0.5 rounded bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]">
                                (PKP Dicabut: sejak {pkpRevokedDate})
                              </span>
                            ) : null}
                          </label>
                        </div>
                        <span className="text-sm font-bold text-[var(--color-blue)]">
                          {canApplyPpn && effectivePpnEnabled ? `+ ${formatRp(ppnRp)}` : 'Rp 0'}
                        </span>
                      </div>

                      {canApplyPpn && !effectivePpnEnabled && (
                        <div className="p-2 bg-[var(--color-amber-light)] border border-[var(--color-amber)] rounded text-xs text-[var(--color-amber-dark)] flex items-start gap-1.5 font-medium">
                          <span>⚠️</span>
                          <span>
                            <strong>Perhatian Kepatuhan Pajak (PKP Aktif):</strong> Perusahaan berstatus PKP aktif pada tanggal kwitansi ini, namun PPN tidak dikenakan. Pastikan termin ini memang transaksi Non-PKP / dibebaskan PPN sesuai ketentuan UU PPN.
                          </span>
                        </div>
                      )}

                      {canApplyPpn && effectivePpnEnabled && selectedProjectKode && !isValidTaxId(projectCtx?.customer?.npwp) && (
                        <div className="p-2 bg-[var(--color-amber-light)] border border-[var(--color-amber)] rounded text-xs text-[var(--color-amber-dark)] flex items-center gap-1.5 font-medium">
                          <span>⚠️</span>
                          <span>
                            <strong>Perhatian Pajak:</strong> Pelanggan belum memiliki NPWP/NIK terdaftar di data master. Pastikan data perpajakan pelanggan telah dilengkapi agar penerbitan faktur pajak valid.
                          </span>
                        </div>
                      )}

                      {canApplyPpn && effectivePpnEnabled && (
                        <div className="pt-2 border-t border-[var(--color-border)]/50 grid grid-cols-1 md:grid-cols-2 gap-3">
                          <div>
                            <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
                              Dasar Pengenaan Pajak (DPP Subtotal)
                            </label>
                            <input
                              type="text"
                              readOnly
                              value={formatRp(dppRp)}
                              className={`${inputClass} bg-[var(--color-surface)] font-bold cursor-not-allowed`}
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-medium text-[var(--color-text)] mb-1">
                              Nomor Faktur Pajak (NSFP / e-Faktur)
                            </label>
                            <input
                              type="text"
                              value={noFakturPajak}
                              onChange={(e) => setNoFakturPajak(e.target.value)}
                              placeholder="contoh: 010.002-26.12345678"
                              className={inputClass}
                            />
                          </div>
                        </div>
                      )}
                    </div>

                    {/* CATATAN TAMBAHAN */}
                    <div>
                      <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                        Catatan Tambahan di Dokumen Kwitansi (Opsional)
                      </label>
                      <textarea
                        rows={2}
                        value={customNotes}
                        onChange={(e) => setCustomNotes(e.target.value)}
                        placeholder="contoh: Rencana penagihan termin 30% fisik sesuai kesepakatan lapangan."
                        className={inputClass}
                      />
                    </div>
                  </Card>
                )}
              </div>

              {/* RIGHT COLUMN: RINGKASAN TAGIHAN & REKAP BANK RESMI (5 COLS - STICKY ERGONOMIC) */}
              <div className="lg:col-span-5 space-y-5 lg:sticky lg:top-5 self-start">
                {/* CARD 3: LIVE BILLING SUMMARY */}
                <Card className="p-4 bg-gradient-to-br from-[var(--color-surface)] to-[var(--color-surface-hover)] border-2 border-[var(--color-blue-light)] shadow-sm space-y-4">
                  <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2.5">
                    <h2 className="text-sm font-extrabold text-[var(--color-text)] uppercase tracking-wider flex items-center gap-1.5">
                      <span>💰</span> Ringkasan Penagihan
                    </h2>
                    <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]">
                      {editingDraftKode ? 'Mode Edit Draf (Belum GL)' : 'Tahap 1: Draf (Zero GL)'}
                    </span>
                  </div>

                  <div className="p-2.5 bg-[var(--color-blue-light)] text-[var(--color-blue)] border border-[var(--color-blue)]/20 rounded-lg text-xs leading-relaxed">
                    🛡️ <strong>Alur 2 Tahap (Draf → Pengesahan Akrual GL):</strong> Menyimpan formulir ini hanya membuat <strong>Draf Usulan (<code>DFT-KWT-...</code>)</strong> yang berstatus <em>Zero GL</em> (belum memengaruhi Buku Besar maupun Laba Rugi, aman diedit/dihapus). Saat Anda menekan <strong>Sahkan GL</strong> pada daftar penagihan, sistem menerbitkan nomor resmi (<code>KWT-...</code>) dan <strong>membukukan jurnal akrual</strong> ke GL (Debet Piutang Usaha / Amortisasi DP / Piutang Retensi, Kredit Pendapatan Proyek &amp; PPN Keluaran (jika PKP)). Penerimaan dana di modul Bank selanjutnya dicatat sebagai pelunasan piutang tersebut.
                  </div>

                  {/* NOTIFIKASI DRAF MENGGANTUNG PADA RINGKASAN */}
                  {nonEditingDrafts.length > 0 && (
                    <div className="p-2.5 bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]/40 rounded-lg text-xs flex items-center justify-between">
                      <span className="flex items-center gap-1">
                        <span>⏳</span> Ada {nonEditingDrafts.length} draf usulan lain ({formatRp(pendingDraftBrutoRp)}) belum sah ke GL.
                      </span>
                      <button
                        type="button"
                        onClick={() => setActiveTab('list')}
                        className="text-[var(--color-blue)] hover:underline font-bold text-[11px]"
                      >
                        Periksa ↗
                      </button>
                    </div>
                  )}

                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between items-center py-1.5 px-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]/40">
                      <span className="text-[var(--color-muted)] font-medium">Dasar Nilai Kontrak</span>
                      <span className="font-semibold text-[var(--color-text)] font-mono">{formatRp(nilaiKontrakRp)}</span>
                    </div>
                    <div className="flex justify-between items-center py-1.5 px-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]/40">
                      <span className="text-[var(--color-text)] font-medium">
                        Prestasi Bruto Fisik ({numProgres > 0 ? `${numProgres}%` : '0%'})
                      </span>
                      <span className="font-bold text-[var(--color-text)] font-mono">{formatRp(brutoPrestasiRp)}</span>
                    </div>
                    <div className="flex justify-between items-center py-1.5 px-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]/40 text-[var(--color-red)]">
                      <div>
                        <span className="font-medium">Potongan Pokok Uang Muka (DP)</span>
                        {dpVatPaidRp > 0 && (
                          <div className="text-[10px] text-[var(--color-muted)]">
                            Total DP {formatRp(dpDeductionRp)} (PPN DP {formatRp(dpVatPaidRp)} sudah disetor)
                          </div>
                        )}
                      </div>
                      <span className="font-bold font-mono">- {formatRp(dpBaseRp)}</span>
                    </div>
                    <div className="flex justify-between items-center py-1.5 px-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]/40 text-[var(--color-red)]">
                      <span className="font-medium">Potongan Retensi Pemeliharaan ({retentionEnabled && numRetention > 0 ? `${numRetention}%` : '0%'})</span>
                      <span className="font-bold font-mono">- {formatRp(retentionRp)}</span>
                    </div>
                    <div className="flex justify-between items-center py-1.5 px-2 rounded bg-[var(--color-surface)] border border-[var(--color-border)] font-semibold">
                      <span className="text-[var(--color-text)]">Dasar Pengenaan Pajak (DPP)</span>
                      <span className="font-bold text-[var(--color-text)] font-mono">{formatRp(dppRp)}</span>
                    </div>
                    {canApplyPpn && effectivePpnEnabled && (
                      <div className="flex justify-between items-center py-1.5 px-2 rounded bg-[var(--color-blue-light)]/40 border border-[var(--color-blue)]/20 text-[var(--color-blue)] font-semibold">
                        <span>PPN {ppnTarifBp ? `${Number((ppnTarifBp / 100).toFixed(2))}%` : 'Keluaran'} (Faktur Pajak)</span>
                        <span className="font-bold font-mono">+ {formatRp(ppnRp)}</span>
                      </div>
                    )}
                  </div>

                  {/* GRAND TOTAL HIGHLIGHT */}
                  <div className="p-3.5 bg-[var(--color-blue)] text-white rounded-xl shadow-md">
                    <div className="text-[11px] uppercase font-bold tracking-wider opacity-90">
                      Total Tagihan Netto Resmi:
                    </div>
                    <div className="text-2xl font-black mt-1">{formatRp(netBillingRp)}</div>
                    <div className="text-[11px] font-medium mt-1.5 italic opacity-95 line-clamp-2">
                      # {terbilangRupiah(netBillingRp)} #
                    </div>
                  </div>

                  <Button
                    size="lg"
                    className="w-full justify-center text-sm font-bold shadow-lg"
                    disabled={
                      !selectedProjectKode ||
                      brutoPrestasiSen <= 0 ||
                      isOverBilling ||
                      isContractFull ||
                      rawDppSen < 0 ||
                      netBillingSen < 0 ||
                      (effectivePpnEnabled && (!ppnTarifBp || Number(ppnTarifBp) <= 0)) ||
                      submitting
                    }
                    title={(effectivePpnEnabled && (!ppnTarifBp || Number(ppnTarifBp) <= 0)) ? 'Tarif PPN aktif untuk tanggal penagihan belum tersedia.' : undefined}
                    loading={submitting}
                    onClick={handleSaveDraft}
                  >
                    {isContractFull
                      ? '🔒 Kontrak Ditagihkan Penuh (100%)'
                      : isOverBilling
                        ? `⚠️ Melebihi Plafon (Maks ${effectiveMaxProgresPersen.toFixed(2)}%)`
                        : (effectivePpnEnabled && (!ppnTarifBp || Number(ppnTarifBp) <= 0))
                          ? '⚠️ Tarif PPN Belum Tersedia untuk Tanggal Ini'
                          : editingDraftKode
                            ? `💾 Simpan Perubahan Draf (${editingDraftKode})`
                            : '📝 Simpan Draf Usulan Penagihan (Proforma)'}
                  </Button>
                </Card>

                {/* CARD 4: REKAPITULASI BANK RESMI */}
                <Card className="p-4 space-y-3">
                  <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2">
                    <h3 className="text-xs font-bold text-[var(--color-text)] uppercase tracking-wider flex items-center gap-1.5">
                      <span>🏦</span> Rekapitulasi Penerimaan Bank Resmi
                    </h3>
                    <span className="text-[10px] text-[var(--color-muted)] font-medium">Status POSTED</span>
                  </div>

                  <p className="text-[11px] text-[var(--color-muted)]">
                    Data mutasi perbankan resmi yang telah dibukukan sistem untuk proyek ini:
                  </p>

                  <div className="border border-[var(--color-border)] rounded-lg overflow-hidden">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-[var(--color-surface-hover)] text-[var(--color-muted)] font-bold text-[10px] uppercase">
                        <tr>
                          <th className="p-2 text-center w-8">No</th>
                          <th className="p-2">Tgl & Bank</th>
                          <th className="p-2">Keterangan</th>
                          <th className="p-2 text-right">Nilai (Rp)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--color-border)]">
                        {recapRows.length > 0 ? (
                          recapRows.map((row, idx) => (
                            <tr key={idx} className="hover:bg-[var(--color-surface-hover)]">
                              <td className="p-2 text-center text-[var(--color-muted)]">{row.no}</td>
                              <td className="p-2 font-medium">
                                <div>{row.tanggal}</div>
                                <div className="text-[10px] text-[var(--color-muted)]">{row.bank}</div>
                              </td>
                              <td className="p-2 text-[var(--color-text)]">{row.keterangan}</td>
                              <td className="p-2 text-right font-bold text-[var(--color-green)]">
                                {formatRp(Number(row.nilai_sen || 0) / 100)}
                              </td>
                            </tr>
                          ))
                        ) : (
                          <tr>
                            <td colSpan={4} className="p-4 text-center text-xs text-[var(--color-muted)]">
                              Belum ada riwayat mutasi bank resmi yang dicairkan.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>

                  {projectCtx && (
                    <div className="pt-2 border-t border-[var(--color-border)] space-y-1 text-xs">
                      <div className="flex justify-between text-[var(--color-muted)]">
                        <span>Total Kas Masuk Diterima:</span>
                        <strong className="text-[var(--color-text)]">
                          {formatRp(Number(projectCtx.total_paid_bank_sen || 0) / 100)}
                        </strong>
                      </div>
                      <div className="flex justify-between text-[var(--color-muted)]">
                        <span>Sisa Kewajiban Kontrak Proyek:</span>
                        <strong className="text-[var(--color-blue)]">
                          {formatRp(Number(projectCtx.remaining_contract_sen || 0) / 100)}
                        </strong>
                      </div>
                    </div>
                  )}
                </Card>
              </div>
            </div>
          </div>
        ) : (
          /* TAB 2: DAFTAR KWITANSI TERMIN PROYEK (ERGONOMIC SEARCH & STATUS FILTER) */
          <Card className="p-4 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-[var(--color-border)] pb-3">
              <div>
                <h2 className="text-base font-bold text-[var(--color-text)] flex items-center gap-2">
                  <span>📑</span> Daftar Riwayat Kwitansi & Termin Proyek
                </h2>
                <p className="text-xs text-[var(--color-muted)] mt-0.5">
                  Kelola dokumen penagihan termin proyek. Dokumen dibuat aman dalam status DRAFT tanpa mencemari Buku Besar, dan wajib disahkan (POSTED) ke GL setelah BAP disetujui.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Button size="sm" variant="ghost" onClick={loadBillingsList} loading={loadingList}>
                  🔄 Segarkan Data
                </Button>
              </div>
            </div>

            {/* STATUS FILTER PILLS & INSTANT SEARCH */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-[var(--color-surface-hover)] p-2.5 rounded-lg border border-[var(--color-border)]">
              <div className="flex items-center gap-1.5 flex-wrap">
                {[
                  { id: 'ALL', label: 'Semua Status', count: billingsList.length },
                  {
                    id: 'DRAFT',
                    label: '⏳ Draf Menunggu Keputusan',
                    count: billingsList.filter((b) => b.status === 'DRAFT').length,
                    isAlert: billingsList.some((b) => b.status === 'DRAFT'),
                  },
                  {
                    id: 'POSTED',
                    label: '✅ Sah di GL',
                    count: billingsList.filter((b) => b.status === 'POSTED' || b.journal_kode).length,
                  },
                  {
                    id: 'VOID',
                    label: '🚫 Dibatalkan (VOID)',
                    count: billingsList.filter((b) => b.status === 'VOID').length,
                  },
                ].map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setListFilterStatus(tab.id)}
                    className={`px-3 py-1.5 text-xs font-semibold rounded-md transition flex items-center gap-1.5 ${listFilterStatus === tab.id
                        ? 'bg-[var(--color-surface)] text-[var(--color-blue)] shadow-xs border border-[var(--color-border)] font-bold'
                        : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                      }`}
                  >
                    <span>{tab.label}</span>
                    <span
                      className={`px-1.5 py-0.2 rounded-full text-[10px] font-bold ${tab.isAlert
                          ? 'bg-[var(--color-amber)] text-white'
                          : 'bg-[var(--color-border)]/60 text-[var(--color-text)]'
                        }`}
                    >
                      {tab.count}
                    </span>
                  </button>
                ))}
              </div>

              {/* SEARCH BOX */}
              <div className="relative w-full sm:w-64">
                <input
                  type="text"
                  value={listSearchTerm}
                  onChange={(e) => setListSearchTerm(e.target.value)}
                  placeholder="Cari No. Dok / Proyek / Klien..."
                  className="w-full pl-8 pr-7 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue)]"
                />
                <span className="absolute left-2.5 top-2 text-xs text-[var(--color-muted)] pointer-events-none">
                  🔍
                </span>
                {listSearchTerm && (
                  <button
                    type="button"
                    onClick={() => setListSearchTerm('')}
                    className="absolute right-2.5 top-1.5 text-xs text-[var(--color-muted)] hover:text-[var(--color-text)]"
                  >
                    ✕
                  </button>
                )}
              </div>
            </div>

            {/* DRAFT ATTENTION BANNER JIKA ADA DRAF MENGGANTUNG */}
            {billingsList.some((b) => b.status === 'DRAFT') && listFilterStatus !== 'POSTED' && (
              <div className="p-3 bg-[var(--color-amber-light)] border border-[var(--color-amber)] rounded-lg text-xs text-[var(--color-amber-dark)] flex items-center justify-between gap-2 shadow-xs">
                <div className="flex items-center gap-2">
                  <span className="text-base">⏳</span>
                  <span>
                    <strong>Peringatan Draf Terbuka:</strong> Terdapat{' '}
                    <strong>{billingsList.filter((b) => b.status === 'DRAFT').length} draf usulan penagihan</strong>{' '}
                    yang belum disahkan ke Buku Besar (Zero GL). Draf harus segera diposting atau dihapus agar tidak menjadi dokumen siluman.
                  </span>
                </div>
                {listFilterStatus !== 'DRAFT' && (
                  <button
                    type="button"
                    onClick={() => setListFilterStatus('DRAFT')}
                    className="px-2.5 py-1 bg-white border border-[var(--color-amber)] text-[var(--color-amber-dark)] text-xs font-bold rounded shadow-xs hover:bg-amber-50 shrink-0"
                  >
                    Filter Draf Saja →
                  </button>
                )}
              </div>
            )}

            <div className="border border-[var(--color-border)] rounded-lg overflow-x-auto">
              <table className="w-full min-w-[1100px] text-left text-xs">
                <thead className="bg-[var(--color-surface-hover)] text-[var(--color-muted)] font-bold text-[10px] uppercase sticky top-0 z-10 border-b border-[var(--color-border)]">
                  <tr>
                    <th className="p-2.5">No. Kwitansi / Dokumen</th>
                    <th className="p-2.5">Tanggal</th>
                    <th className="p-2.5">Proyek & No. SPK</th>
                    <th className="p-2.5">Klien</th>
                    <th className="p-2.5 text-center">Progres</th>
                    <th className="p-2.5 text-right">Nilai Tagihan Netto</th>
                    <th className="p-2.5 text-center">Jurnal GL</th>
                    <th className="p-2.5 text-center">Status Keabsahan</th>
                    <th className="p-2.5 text-center w-64">Aksi Operasional</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {billingsList
                    .filter((item) => {
                      if (listFilterStatus === 'DRAFT' && item.status !== 'DRAFT') return false;
                      if (listFilterStatus === 'POSTED' && !(item.status === 'POSTED' || item.journal_kode)) return false;
                      if (listFilterStatus === 'VOID' && item.status !== 'VOID') return false;

                      if (listSearchTerm.trim()) {
                        const q = listSearchTerm.toLowerCase();
                        const matchKode = (item.kode || '').toLowerCase().includes(q);
                        const matchProj = (item.project_nama || '').toLowerCase().includes(q) || (item.project_kode || '').toLowerCase().includes(q);
                        const matchCust = (item.customer_nama || '').toLowerCase().includes(q);
                        const matchSpk = (item.spk_no || '').toLowerCase().includes(q);
                        return matchKode || matchProj || matchCust || matchSpk;
                      }
                      return true;
                    })
                    .length > 0 ? (
                    billingsList
                      .filter((item) => {
                        if (listFilterStatus === 'DRAFT' && item.status !== 'DRAFT') return false;
                        if (listFilterStatus === 'POSTED' && !(item.status === 'POSTED' || item.journal_kode)) return false;
                        if (listFilterStatus === 'VOID' && item.status !== 'VOID') return false;

                        if (listSearchTerm.trim()) {
                          const q = listSearchTerm.toLowerCase();
                          const matchKode = (item.kode || '').toLowerCase().includes(q);
                          const matchProj = (item.project_nama || '').toLowerCase().includes(q) || (item.project_kode || '').toLowerCase().includes(q);
                          const matchCust = (item.customer_nama || '').toLowerCase().includes(q);
                          const matchSpk = (item.spk_no || '').toLowerCase().includes(q);
                          return matchKode || matchProj || matchCust || matchSpk;
                        }
                        return true;
                      })
                      .map((item) => (
                        <tr
                          key={item.kode}
                          className={`hover:bg-[var(--color-surface-hover)] transition ${item.status === 'DRAFT'
                              ? 'bg-[var(--color-amber-light)]/25 border-l-4 border-l-[var(--color-amber)]'
                              : ''
                            }`}
                        >
                          <td className="p-2.5">
                            {item.status === 'VOID' ? (
                              <div>
                                <span className="font-bold text-[var(--color-red)] font-mono line-through">{item.kode}</span>
                                <div className="text-[10px] text-[var(--color-red)] font-semibold mt-0.5">Dibatalkan (VOID)</div>
                              </div>
                            ) : item.journal_kode ? (
                              <div>
                                <span className="font-bold text-[var(--color-blue)] font-mono">{item.kode}</span>
                                {item.is_retention_claim && (
                                  <div className="mt-0.5">
                                    <span className="px-1.5 py-0.5 text-[9px] font-bold bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)]/30 rounded">
                                      💎 Klaim Retensi
                                    </span>
                                  </div>
                                )}
                              </div>
                            ) : (
                              <div>
                                <span className="font-bold text-[var(--color-amber-dark)] bg-white/90 px-1.5 py-0.5 rounded text-[11px] font-mono border border-[var(--color-amber)]/40 shadow-xs">
                                  {item.kode}
                                </span>
                                <div className="text-[10px] text-[var(--color-amber-dark)] mt-0.5 font-bold">
                                  ⏳ Draf Usulan (Belum GL)
                                </div>
                              </div>
                            )}
                          </td>
                          <td className="p-2.5 text-[var(--color-muted)]">{item.tanggal}</td>
                          <td className="p-2.5">
                            <div className="font-semibold text-[var(--color-text)]">{item.project_nama}</div>
                            <div className="text-[10px] text-[var(--color-muted)]">
                              {item.is_retention_claim ? `Retensi Sumber: ${item.source_invoice_kode || '-'}` : `SPK: ${item.spk_no}`}
                            </div>
                            {item.keterangan && (
                              <div className="text-[10px] text-[var(--color-muted)] italic truncate max-w-xs mt-0.5" title={item.keterangan}>
                                📝 {item.keterangan}
                              </div>
                            )}
                          </td>
                          <td className="p-2.5 text-[var(--color-text)]">{item.customer_nama}</td>
                          <td className="p-2.5 text-center">
                            {item.is_retention_claim ? (
                              <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)]/30">
                                Klaim Retensi
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded font-bold bg-[var(--color-blue-light)] text-[var(--color-blue)]">
                                {item.progres_persen}%
                              </span>
                            )}
                          </td>
                          <td className="p-2.5 text-right font-extrabold text-[var(--color-text)]">
                            <div>{formatRp(item.total_sen / 100)}</div>
                            {item.status === 'POSTED' && item.tipe !== 'DP' && (
                              <div className="text-[10px] font-normal text-[var(--color-muted)] font-mono mt-0.5">
                                Bayar: {formatRp((item.total_paid_sen || 0) / 100)} · Sisa:{' '}
                                <span className={(item.sisa_piutang_sen ?? item.total_sen) > 0 ? 'font-bold text-[var(--color-red)]' : 'font-bold text-[var(--color-green)]'}>
                                  {formatRp((item.sisa_piutang_sen ?? item.total_sen) / 100)}
                                </span>
                              </div>
                            )}
                          </td>
                          <td className="p-2.5 text-center text-[10px] font-mono">
                            {item.journal_kode ? (
                              <span className="font-bold text-[var(--color-green)]">{item.journal_kode}</span>
                            ) : (
                              <span className="text-[var(--color-muted)] italic font-semibold">- Zero GL -</span>
                            )}
                          </td>
                          <td className="p-2.5 text-center">
                            {item.status === 'VOID' ? (
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)]/30">
                                VOID (Dibatalkan)
                              </span>
                            ) : item.journal_kode ? (
                              <div className="flex flex-col items-center gap-1">
                                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/30">
                                  POSTED (Sah di GL)
                                </span>
                                {item.tipe !== 'DP' && item.payment_status && item.payment_status !== 'NONE' && (
                                  <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold border ${
                                    item.payment_status === 'LUNAS'
                                      ? 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/30'
                                      : item.payment_status === 'PARTIAL'
                                        ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border-[var(--color-blue)]/30'
                                        : 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/30'
                                  }`}>
                                    {item.payment_status === 'BELUM_LUNAS' ? 'BELUM LUNAS' : item.payment_status}
                                  </span>
                                )}
                              </div>
                            ) : (
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]/40 animate-pulse">
                                DRAFT (Belum Sah)
                              </span>
                            )}
                          </td>
                          <td className="p-2.5 text-center">
                            <div className="flex items-center justify-center gap-1.5 flex-wrap">
                              {item.status === 'VOID' ? (
                                <>
                                  <span className="px-2 py-0.5 text-[10px] font-bold text-[var(--color-red)] bg-[var(--color-red-light)] border border-[var(--color-red)]/30 rounded">
                                    🚫 VOID
                                  </span>
                                  <button
                                    type="button"
                                    onClick={() => handleOpenPreview(item.kode)}
                                    className="px-2.5 py-1 bg-[var(--color-surface)] border border-[var(--color-border)] text-[var(--color-text)] rounded hover:opacity-80 text-[11px] font-medium flex items-center gap-1 shadow-xs"
                                    title="Lihat Pratinjau Dokumen Batal (Dengan Watermark VOID)"
                                  >
                                    👁 Dokumen Void
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => downloadReceiptPdf(item.kode)}
                                    className="px-2 py-1 bg-[var(--color-surface)] border border-[var(--color-border)] text-[var(--color-text)] rounded hover:bg-[var(--color-surface-hover)] text-[11px] font-semibold flex items-center gap-1"
                                    title="Unduh PDF Dokumen Void"
                                  >
                                    ⬇ PDF
                                  </button>
                                </>
                              ) : !item.journal_kode ? (
                                <>
                                  <button
                                    type="button"
                                    disabled={postingKode === item.kode}
                                    onClick={() => handlePostBilling(item.kode)}
                                    className="px-2.5 py-1 bg-[var(--color-green)] text-white text-[11px] font-extrabold rounded hover:opacity-90 flex items-center gap-1 shadow-xs transition"
                                    title="Sahkan Draf ke Buku Besar (Terbitkan Nomor Resmi & Jurnal GL)"
                                  >
                                    {postingKode === item.kode ? 'Posting...' : '⚖ Sahkan GL'}
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => handleStartEditDraft(item)}
                                    className="px-2 py-1 bg-white border border-[var(--color-amber)] text-[var(--color-amber-dark)] rounded hover:bg-amber-50 text-[11px] font-bold flex items-center gap-1 shadow-xs transition"
                                    title="Edit Data Draf Usulan Penagihan"
                                  >
                                    ✏️ Edit
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => handleOpenPreview(item.kode)}
                                    className="px-2 py-1 bg-[var(--color-blue-light)] text-[var(--color-blue)] rounded hover:opacity-80 text-[11px] font-medium flex items-center gap-1 shadow-xs"
                                    title="Lihat Pratinjau Draf (Dengan Watermark Merah)"
                                  >
                                    👁 Draf
                                  </button>
                                  <button
                                    type="button"
                                    disabled={deletingLoading}
                                    onClick={() => handleDeleteBilling(item.kode)}
                                    className="px-2 py-1 text-[var(--color-red)] hover:bg-[var(--color-red-light)] rounded text-[11px] font-medium transition"
                                    title="Hapus Dokumen Draf Sementara"
                                  >
                                    🗑 Hapus
                                  </button>
                                </>
                              ) : (
                                <>
                                  <span className="px-2 py-0.5 text-[10px] font-bold text-[var(--color-green)] bg-[var(--color-surface)] border border-[var(--color-green)] rounded">
                                    ✓ Sah di GL
                                  </span>
                                  {item.status === 'POSTED' && item.tipe !== 'DP' && Number(item.sisa_piutang_sen ?? item.total_sen) > 0 && (
                                    <button
                                      type="button"
                                      onClick={() => navigate(`/sales/payments?kwitansi=${encodeURIComponent(item.kode)}`)}
                                      className="px-2.5 py-1 bg-[var(--color-green-light)] text-[var(--color-green)] border border-[var(--color-green)]/40 rounded hover:opacity-85 text-[11px] font-bold flex items-center gap-1 shadow-xs"
                                      title={`Catat penerimaan pembayaran untuk kwitansi ${item.kode} (Sisa: ${formatRp((item.sisa_piutang_sen ?? item.total_sen) / 100)})`}
                                    >
                                      💳 Terima Pembayaran
                                    </button>
                                  )}
                                  <button
                                    type="button"
                                    onClick={() => handleOpenPreview(item.kode)}
                                    className="px-2.5 py-1 bg-[var(--color-blue-light)] text-[var(--color-blue)] rounded hover:opacity-80 text-[11px] font-bold flex items-center gap-1 shadow-sm"
                                    title="Lihat Dokumen Kwitansi Resmi Bersih"
                                  >
                                    👁 Kwitansi Resmi
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => downloadReceiptPdf(item.kode)}
                                    className="px-2 py-1 bg-[var(--color-surface)] border border-[var(--color-border)] text-[var(--color-text)] rounded hover:bg-[var(--color-surface-hover)] text-[11px] font-semibold flex items-center gap-1"
                                    title="Unduh PDF Resmi"
                                  >
                                    ⬇ PDF
                                  </button>
                                  {(() => {
                                    const retTotalSen = Number(item.retention_sen || 0);
                                    const retClaimedSen = Number(item.retention_claimed_sen || 0);
                                    const retRemainingSen = item.retention_remaining_sen !== undefined
                                      ? Number(item.retention_remaining_sen)
                                      : (item.retention_claimed_at ? 0 : retTotalSen);
                                    const hasActiveRetClaim = retClaimedSen > 0 || Boolean(item.retention_claimed_at);
                                    const claimListLabel = item.retention_claim_kodes?.length
                                      ? item.retention_claim_kodes.join(', ')
                                      : (item.retention_claim_kode || '');
                                    return (
                                      <>
                                        <button
                                          type="button"
                                          disabled={item.has_settlement || hasActiveRetClaim}
                                          onClick={() => handleOpenVoidModal(item.kode)}
                                          className={`px-2 py-1 rounded text-[11px] font-semibold flex items-center gap-1 shadow-xs transition ${item.has_settlement || hasActiveRetClaim
                                              ? 'text-[var(--color-muted)] border border-[var(--color-border)] opacity-50 cursor-not-allowed'
                                              : 'text-[var(--color-red)] border border-[var(--color-red)]/40 hover:bg-[var(--color-red-light)]'
                                            }`}
                                          title={
                                            item.has_settlement
                                              ? 'Tidak dapat dibatalkan: Kwitansi memiliki pelunasan bank aktif'
                                              : hasActiveRetClaim
                                                ? `Tidak dapat dibatalkan: Retensi telah dicairkan pada dokumen ${claimListLabel}. Batalkan klaim retensi terlebih dahulu.`
                                                : 'Batalkan Kwitansi Termin & Terbitkan Jurnal Pembalik GL'
                                          }
                                        >
                                          🚫 Batalkan / Void
                                        </button>
                                        {retTotalSen > 0 && retRemainingSen === 0 ? (
                                          <span
                                            className="px-2 py-0.5 text-[10px] font-semibold text-[var(--color-blue-dark)] bg-[var(--color-blue-light)] border border-[var(--color-blue)]/30 rounded"
                                            title={`Seluruh retensi telah dicairkan${item.retention_claimed_at ? ` pada ${item.retention_claimed_at}` : ''} (Klaim: ${claimListLabel || '-'})`}
                                          >
                                            💎 Retensi Dicairkan
                                          </span>
                                        ) : retTotalSen > 0 && retRemainingSen > 0 ? (
                                          <button
                                            type="button"
                                            onClick={() => handleOpenRetentionModal(item)}
                                            className="px-2 py-1 bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)] rounded hover:opacity-85 text-[11px] font-bold flex items-center gap-1 shadow-xs"
                                            title={`Sisa retensi tersedia: ${formatRp(retRemainingSen / 100)} dari ${formatRp(retTotalSen / 100)}`}
                                          >
                                            {retClaimedSen > 0 ? '💎 Cairkan Sisa Retensi' : '💎 Cairkan Retensi'}
                                          </button>
                                        ) : null}
                                      </>
                                    );
                                  })()}
                                </>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))
                  ) : (
                    <tr>
                      <td colSpan={9} className="p-6 text-center text-xs text-[var(--color-muted)]">
                        {loadingList
                          ? 'Memuat data...'
                          : listSearchTerm || listFilterStatus !== 'ALL'
                            ? 'Tidak ada kwitansi atau termin yang cocok dengan filter / pencarian ini.'
                            : 'Belum ada kwitansi termin yang dibuat.'}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        )}
      </div>

      {/* PDF PREVIEW MODAL */}
      <Modal
        isOpen={previewModalOpen}
        onClose={handleClosePreview}
        title={
          previewKode.startsWith('DFT-')
            ? `Pratinjau Draf Usulan: ${previewKode} (Watermark DRAFT)`
            : `Kwitansi Termin Resmi: ${previewKode}`
        }
        size="xl"
      >
        <div className="space-y-4">
          <div className="flex items-center justify-between bg-[var(--color-surface-hover)] p-2.5 rounded-lg text-xs">
            <span className="text-[var(--color-muted)]">
              {previewKode.startsWith('DFT-')
                ? 'Dokumen draf sementara ber-watermark diagonal merah. Belum membakar nomor urut resmi faktur dan belum dijurnal ke GL.'
                : 'Dokumen Kwitansi Resmi Bersih. Telah disahkan ke Buku Besar (GL) dan tercatat dalam Document Print Log.'}
            </span>
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="secondary"
                onClick={() => {
                  const iframe = document.getElementById('receiptPdfIframe');
                  if (iframe && iframe.contentWindow) {
                    iframe.contentWindow.focus();
                    iframe.contentWindow.print();
                  } else if (previewPdfUrl) {
                    window.open(previewPdfUrl, '_blank');
                  }
                }}
                className="gap-1 font-semibold"
                title="Cetak langsung ke mesin printer fisik (A4)"
              >
                🖨️ Cetak ke Printer
              </Button>
              <Button
                size="sm"
                onClick={() => downloadReceiptPdf(previewKode)}
                className="gap-1 font-semibold"
                title="Simpan salinan berkas sebagai file PDF"
              >
                ⬇ Unduh File PDF
              </Button>
            </div>
          </div>

          <div className="w-full h-[650px] bg-slate-900 rounded-lg overflow-hidden border border-[var(--color-border)] flex items-center justify-center">
            {previewLoading ? (
              <div className="text-white text-sm animate-pulse flex flex-col items-center gap-2">
                <div className="w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
                Merender Dokumen A4 via WeasyPrint...
              </div>
            ) : previewPdfUrl ? (
              <iframe
                id="receiptPdfIframe"
                src={previewPdfUrl}
                title="Preview Kwitansi Termin"
                className="w-full h-full border-0"
              />
            ) : (
              <div className="text-white text-sm">Gagal memuat preview dokumen.</div>
            )}
          </div>
        </div>
      </Modal>

      {/* VOID CONFIRMATION MODAL */}
      <Modal
        isOpen={voidModalOpen}
        onClose={handleCloseVoidModal}
        title={voidTarget?.tipe === 'RETENSI'
          ? `Batalkan Klaim Retensi Resmi: ${voidTargetKode}`
          : `Batalkan Kwitansi Termin Resmi: ${voidTargetKode}`}
        size="md"
      >
        <div className="space-y-4">
          <div className="p-3 bg-[var(--color-red-light)] border border-[var(--color-red)]/30 rounded-lg text-xs text-[var(--color-red-dark)] space-y-1.5">
            <p className="font-bold flex items-center gap-1.5 text-sm">
              <span>⚠️</span> Peringatan Konsekuensi Akuntansi (PSAK 72):
            </p>
            <ul className="list-disc pl-4 space-y-1">
              {voidTarget?.tipe === 'RETENSI' ? (
                <>
                  <li>Sistem akan membukukan <strong>Jurnal Pembalik (Reversal Entry)</strong> ke Buku Besar untuk menganulir piutang tagihan klaim retensi ini.</li>
                  <li>Saldo <strong>retensi pada kwitansi termin induk</strong> ({voidTarget?.source_invoice_kode || 'termin sumber'}) akan dipulihkan agar dapat dicairkan kembali.</li>
                  <li>Status dokumen klaim retensi akan terkunci permanen sebagai <strong>VOID</strong> dengan watermark pembatalan.</li>
                </>
              ) : (
                <>
                  <li>Sistem akan membukukan <strong>Jurnal Pembalik Multilateral (Reversal Entry)</strong> ke Buku Besar untuk menganulir pendapatan dan piutang termin ini.</li>
                  <li>Saldo <strong>Uang Muka (DP) Klien</strong> yang terpotong pada kwitansi ini akan dipulihkan secara utuh ke subledger.</li>
                  <li>Status kwitansi akan terkunci permanen sebagai <strong>VOID</strong> dengan watermark pembatalan.</li>
                </>
              )}
            </ul>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
              Alasan Pembatalan / Void <span className="text-[var(--color-red)]">*</span>
            </label>
            <textarea
              rows={3}
              value={voidReason}
              onChange={(e) => setVoidReason(e.target.value)}
              placeholder="Contoh: Revisi BAP Opname Fisik oleh Tim Pengawas / Pembatalan Kesepakatan Termin..."
              className={inputClass}
            />
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
            <Button variant="ghost" size="sm" onClick={handleCloseVoidModal} disabled={voidingLoading}>
              Batal
            </Button>
            <Button
              variant="danger"
              size="sm"
              onClick={handleConfirmVoid}
              loading={voidingLoading}
              disabled={!voidReason.trim()}
              className="bg-[var(--color-red)] text-white hover:opacity-90"
            >
              🚫 Konfirmasi VOID Kwitansi
            </Button>
          </div>
        </div>
      </Modal>

      {/* RETENTION CLAIM MODAL */}
      <Modal
        isOpen={retentionModalOpen}
        onClose={handleCloseRetentionModal}
        title={`Pencairan Retensi Garansi: ${selectedRetentionItem?.kode || ''}`}
        size="md"
      >
        {(() => {
          const retTotalSen = Number(selectedRetentionItem?.retention_sen || 0);
          const retClaimedSen = Number(selectedRetentionItem?.retention_claimed_sen || 0);
          const retRemainingSen = selectedRetentionItem?.retention_remaining_sen !== undefined
            ? Number(selectedRetentionItem.retention_remaining_sen)
            : (selectedRetentionItem?.retention_claimed_at ? 0 : retTotalSen);
          const claimNominalSen = rpInputToSen(retentionNominalInput);
          const activeRetTarifBp = Number(retentionPpnTarifBp || 0);
          const retPpnPctLabel = activeRetTarifBp > 0
            ? `${Number((activeRetTarifBp / 100).toFixed(2))}%`
            : '';
          const retPpnSen = (isRetentionPkpIntervalValid && retentionPpnEnabled && activeRetTarifBp > 0 && claimNominalSen > 0)
            ? calcCommercialTaxSen(claimNominalSen, activeRetTarifBp)
            : 0;
          const retTotalTagihanSen = claimNominalSen + retPpnSen;
          const isRetentionOverClaim = claimNominalSen > retRemainingSen;

          return (
            <div className="space-y-4">
              <div className="p-3 bg-[var(--color-blue-light)] border border-[var(--color-blue)]/30 rounded-lg text-xs text-[var(--color-blue-dark)] space-y-1.5">
                <p className="font-bold flex items-center gap-1.5 text-sm">
                  <span>💎</span> Hak Tagih Retensi Masa Pemeliharaan
                </p>
                <p>
                  Mencairkan dana retensi garansi yang sebelumnya ditahan pada termin ini menjadi piutang tagihan resmi aktif di Buku Besar GL (mendukung pencairan bertahap / parsial).
                </p>
              </div>

              <div className="bg-[var(--color-surface)] p-3 rounded-lg border border-[var(--color-border)] space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-[var(--color-muted)]">Kwitansi Termin Sumber:</span>
                  <strong className="font-mono">{selectedRetentionItem?.kode}</strong>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--color-muted)]">Klien:</span>
                  <strong>{selectedRetentionItem?.customer_nama}</strong>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--color-muted)]">Proyek:</span>
                  <strong>{selectedRetentionItem?.project_nama}</strong>
                </div>
                <div className="flex justify-between border-t border-[var(--color-border)] pt-2">
                  <span className="text-[var(--color-muted)]">Total Retensi Termin:</span>
                  <strong className="font-mono">{formatRp(retTotalSen / 100)}</strong>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--color-muted)]">Sudah Dicairkan:</span>
                  <strong className="font-mono text-[var(--color-muted)]">{formatRp(retClaimedSen / 100)}</strong>
                </div>
                <div className="flex justify-between font-semibold">
                  <span>Sisa Retensi Tersedia:</span>
                  <strong className="font-mono text-sm text-[var(--color-blue)]">
                    {formatRp(retRemainingSen / 100)}
                  </strong>
                </div>
                <div className="flex justify-between border-t border-[var(--color-border)] pt-2 font-semibold">
                  <span>Pokok Klaim Retensi (DPP):</span>
                  <strong className="font-mono">{formatRp(claimNominalSen / 100)}</strong>
                </div>
                {isRetentionPkpIntervalValid && retentionPpnEnabled && (
                  <div className="flex justify-between text-[var(--color-muted)]">
                    <span>PPN {retPpnPctLabel ? `${retPpnPctLabel} ` : ''}atas Retensi:</span>
                    <strong className="font-mono">
                      {formatRp(retPpnSen / 100)}
                    </strong>
                  </div>
                )}
                <div className="flex justify-between border-t border-[var(--color-border)] pt-2 font-bold text-sm text-[var(--color-green-dark,#15803d)]">
                  <span>Total Tagihan Bersih:</span>
                  <strong className="font-mono">
                    {formatRp(retTotalTagihanSen / 100)}
                  </strong>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="block text-xs font-semibold text-[var(--color-text)]">
                    Nominal Klaim Retensi (Rp) *
                  </label>
                  {retRemainingSen > 0 && (
                    <button
                      type="button"
                      onClick={() => setRetentionNominalInput(senToInputStr(retRemainingSen))}
                      className="text-[11px] font-semibold text-[var(--color-blue)] hover:underline"
                    >
                      Isi Sisa Penuh ({formatRp(retRemainingSen / 100)})
                    </button>
                  )}
                </div>
                <CurrencyInput
                  allowDecimal={true}
                  value={retentionNominalInput}
                  onChange={(e) => setRetentionNominalInput(extractCurrencyVal(e))}
                  placeholder="Masukkan nominal retensi yang diklaim..."
                  className={inputClass}
                />
                {isRetentionOverClaim && (
                  <p className="mt-1 text-[11px] text-[var(--color-red)] font-medium">
                    Nominal klaim melebihi sisa retensi tersedia ({formatRp(retRemainingSen / 100)}).
                  </p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                    Tanggal Penagihan Retensi *
                  </label>
                  <input
                    type="date"
                    value={retentionTanggal}
                    onChange={(e) => setRetentionTanggal(e.target.value)}
                    className={inputClass}
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                    Kenakan PPN{retPpnPctLabel ? ` ${retPpnPctLabel}` : ''}
                  </label>
                  <label className={`flex items-center gap-2 mt-2 text-xs ${!isRetentionPkpIntervalValid ? 'cursor-not-allowed opacity-60' : 'cursor-pointer'}`}>
                    <input
                      type="checkbox"
                      disabled={!isRetentionPkpIntervalValid}
                      checked={isRetentionPkpIntervalValid && retentionPpnEnabled}
                      onChange={(e) => setRetentionPpnEnabled(e.target.checked)}
                      className="rounded text-[var(--color-blue)] disabled:cursor-not-allowed"
                    />
                    <span>Pungut PPN Keluaran{retPpnPctLabel ? ` ${retPpnPctLabel}` : ''}</span>
                    {!isPkp ? (
                      <span className="text-[10px] text-[var(--color-muted)]">(Non-PKP)</span>
                    ) : !pkpEffectiveDate ? (
                      <span className="text-[10px] text-[var(--color-amber-dark)]">(Tgl PKP Kosong)</span>
                    ) : !isRetentionPkpIntervalValid ? (
                      <span className="text-[10px] text-[var(--color-amber-dark)]">(Di luar masa efektif PKP)</span>
                    ) : activeRetTarifBp <= 0 ? (
                      <span className="text-[10px] text-[var(--color-amber-dark)]">(Tarif PPN belum tersedia)</span>
                    ) : null}
                  </label>
                </div>
              </div>

              {isRetentionPkpIntervalValid && retentionPpnEnabled && selectedRetentionItem && !isValidTaxId(selectedRetentionItem.customer_npwp) && (
                <div className="p-2 bg-[var(--color-amber-light)] border border-[var(--color-amber)] rounded text-xs text-[var(--color-amber-dark)] flex items-center gap-1.5 font-medium">
                  <span>⚠️</span>
                  <span>
                    <strong>Perhatian Pajak:</strong> Pelanggan belum memiliki NPWP/NIK terdaftar di data master. Tagihan retensi ber-PPN membutuhkan NPWP/NIK valid.
                  </span>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                  Keterangan Tagihan
                </label>
                <input
                  type="text"
                  value={retentionKeterangan}
                  onChange={(e) => setRetentionKeterangan(e.target.value)}
                  placeholder="Keterangan pencairan retensi..."
                  className={inputClass}
                />
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
                <Button variant="ghost" size="sm" onClick={handleCloseRetentionModal} disabled={claimingRetention}>
                  Batal
                </Button>
                <Button
                  size="sm"
                  onClick={handleConfirmClaimRetention}
                  loading={claimingRetention}
                  disabled={
                    claimingRetention ||
                    claimNominalSen <= 0 ||
                    isRetentionOverClaim ||
                    (isRetentionPkpIntervalValid && retentionPpnEnabled && activeRetTarifBp <= 0)
                  }
                  className="bg-[var(--color-blue)] text-white hover:opacity-90 font-bold"
                >
                  💎 Sahkan Penagihan Retensi ke GL
                </Button>
              </div>
            </div>
          );
        })()}
      </Modal>

      {/* PROJECT MASTER DETAIL MODAL (KARTU 1: NILAI KONTRAK) */}
      <Modal
        isOpen={projectModalOpen}
        onClose={() => setProjectModalOpen(false)}
        title={`Rincian Master Proyek & Kontrak: ${projectCtx?.project?.nama || selectedProjectKode}`}
        size="lg"
      >
        <div className="space-y-4 text-xs">
          {/* Header Ringkasan Identitas Proyek */}
          <div className="p-3 bg-[var(--color-surface)] border border-[var(--color-border)] rounded-lg space-y-2">
            <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2">
              <div>
                <span className="text-[10px] uppercase font-bold text-[var(--color-muted)]">Kode Proyek</span>
                <p className="font-mono font-bold text-sm text-[var(--color-blue)]">
                  {projectCtx?.project?.kode || selectedProjectKode}
                </p>
              </div>
              <div className="text-right">
                <span className="text-[10px] uppercase font-bold text-[var(--color-muted)]">No. SPK / Kontrak</span>
                <p className="font-bold text-sm text-[var(--color-text)]">
                  {projectCtx?.project?.no_ref_eksternal || spkNo || '-'}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-1">
              <div>
                <span className="text-[var(--color-muted)]">Klien / Pemberi Kerja:</span>
                <p className="font-semibold text-[var(--color-text)]">
                  {projectCtx?.customer?.nama || '-'}
                </p>
                {projectCtx?.customer?.kontak_nama && (
                  <p className="text-[11px] text-[var(--color-muted)]">
                    PIC: {projectCtx?.customer?.kontak_nama} ({projectCtx?.customer?.kontak_jabatan || 'PIC'})
                  </p>
                )}
              </div>
              <div>
                <span className="text-[var(--color-muted)]">Lokasi Pelaksanaan:</span>
                <p className="font-semibold text-[var(--color-text)]">
                  {projectCtx?.project?.lokasi || siteAddress || '-'}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-1 border-t border-[var(--color-border)]/50">
              <div>
                <span className="text-[var(--color-muted)]">Periode Kontrak:</span>
                <p className="text-[var(--color-text)] font-medium">
                  {projectCtx?.project?.tanggal_mulai || '-'} s/d {projectCtx?.project?.tanggal_selesai || '-'}
                </p>
              </div>
              <div>
                <span className="text-[var(--color-muted)]">Akun Pendapatan GL (COA Revenue):</span>
                <p className="font-mono font-medium text-[var(--color-blue)]">
                  {projectCtx?.project?.resolved_revenue_coa || '-'}
                </p>
              </div>
            </div>
          </div>

          {/* 4 Pilar Plafon Fisik & Keuangan */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <div className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
              <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase block">Total Nilai Kontrak</span>
              <span className="text-sm font-extrabold text-[var(--color-text)] block mt-0.5">
                {formatRp(nilaiKontrakRp)}
              </span>
              <span className="text-[10px] text-[var(--color-muted)]">100% Plafon Proyek</span>
            </div>
            <div className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
              <span className="text-[10px] font-bold text-[var(--color-green)] uppercase block">✓ Sah di GL</span>
              <span className="text-sm font-extrabold text-[var(--color-green)] block mt-0.5">
                {formatRp(totalInvoicedBrutoRp)}
              </span>
              <span className="text-[10px] text-[var(--color-muted)]">
                {cumulativeProgresPersen}% ({billingSummary.total_posted_termin_count || 0} termin)
              </span>
            </div>
            <div className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
              <span className="text-[10px] font-bold text-[var(--color-amber-dark)] uppercase block">⏳ Draf Terbuka</span>
              <span className="text-sm font-extrabold text-[var(--color-amber-dark)] block mt-0.5">
                {formatRp(pendingDraftBrutoRp)}
              </span>
              <span className="text-[10px] text-[var(--color-muted)]">
                {pendingDraftBrutoRp > 0 ? `${pendingDraftProgresPersen}% (${nonEditingDrafts.length} draf)` : 'Nihil'}
              </span>
            </div>
            <div className="p-2.5 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
              <span className="text-[10px] font-bold text-[var(--color-blue)] uppercase block">Sisa Bebas Plafon</span>
              <span className="text-sm font-extrabold text-[var(--color-blue)] block mt-0.5">
                {formatRp(effectiveMaxBrutoRp)}
              </span>
              <span className="text-[10px] text-[var(--color-muted)]">
                {effectiveMaxProgresPersen.toFixed(1)}% Fisik
              </span>
            </div>
          </div>

          {(dpAmortizedTotalRp > 0 || totalActiveDpRp > 0) && (
            <div className="p-3 bg-[var(--color-surface)] border border-[var(--color-border)] rounded-lg space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase text-[var(--color-muted)]">
                  Ringkasan Uang Muka Proyek (DP)
                </span>
                <span className="text-[10px] text-[var(--color-muted)]">
                  Pemisahan Pokok Kontrak (DPP) vs PPN DP Disetor
                </span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <div className="p-2 bg-[var(--color-bg)] rounded border border-[var(--color-border)] space-y-0.5">
                  <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase block">
                    DP Sudah Dipotong di Termin Sah
                  </span>
                  <div className="flex justify-between text-xs">
                    <span className="text-[var(--color-muted)]">Pokok DP (Ex-PPN):</span>
                    <span className="font-bold font-mono text-[var(--color-text)]">{formatRp(dpAmortizedBaseRp)}</span>
                  </div>
                  {dpAmortizedVatRp > 0 && (
                    <div className="flex justify-between text-xs">
                      <span className="text-[var(--color-muted)]">PPN DP Disetor Awal:</span>
                      <span className="font-semibold font-mono text-[var(--color-blue)]">{formatRp(dpAmortizedVatRp)}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-xs pt-1 border-t border-[var(--color-border)]/60">
                    <span className="font-semibold text-[var(--color-text)]">Total Kuota DP Terpotong:</span>
                    <span className="font-extrabold font-mono text-[var(--color-text)]">{formatRp(dpAmortizedTotalRp)}</span>
                  </div>
                </div>
                <div className="p-2 bg-[var(--color-bg)] rounded border border-[var(--color-border)] space-y-0.5">
                  <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase block">
                    Sisa Kuota DP Belum Dipotong
                  </span>
                  <div className="flex justify-between text-xs">
                    <span className="text-[var(--color-muted)]">Pokok DP Tersedia:</span>
                    <span className="font-bold font-mono text-[var(--color-text)]">{formatRp(totalActiveDpBaseRp)}</span>
                  </div>
                  {totalActiveDpVatRp > 0 && (
                    <div className="flex justify-between text-xs">
                      <span className="text-[var(--color-muted)]">PPN DP Disetor Awal:</span>
                      <span className="font-semibold font-mono text-[var(--color-blue)]">{formatRp(totalActiveDpVatRp)}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-xs pt-1 border-t border-[var(--color-border)]/60">
                    <span className="font-semibold text-[var(--color-text)]">Total Sisa Kuota DP:</span>
                    <span className="font-extrabold font-mono text-[var(--color-text)]">{formatRp(totalActiveDpRp)}</span>
                  </div>
                </div>
              </div>
              <p className="text-[10px] text-[var(--color-muted)] leading-relaxed">
                Catatan: Progres fisik proyek dihitung dari nilai kontrak sebelum PPN (DPP). Karena kwitansi uang muka PKP mencatat kuota DP termasuk PPN yang sudah disetor di awal, pemotongan DP memisahkan porsi <strong>Pokok DP (Ex-PPN)</strong> sebagai pengurang DPP termin dan <strong>PPN DP</strong> sebagai pajak yang sudah dibayar di muka agar PPN tidak dipungut ganda.
              </p>
            </div>
          )}

          {/* Rincian Kas / Bank Masuk (Payment Recap) */}
          <div className="border border-[var(--color-border)] rounded-lg overflow-hidden">
            <div className="px-3 py-2 bg-[var(--color-surface)] font-bold text-xs border-b border-[var(--color-border)] flex items-center justify-between">
              <span>Rekapitulasi Penerimaan Kas / Bank dari Klien</span>
              <span className="text-[11px] font-normal text-[var(--color-muted)]">
                {recapRows.length} transaksi penerimaan
              </span>
            </div>
            {recapRows.length === 0 ? (
              <div className="p-4 text-center text-xs text-[var(--color-muted)]">
                Belum ada mutasi pelunasan kas/bank yang tercatat untuk proyek ini.
              </div>
            ) : (
              <div className="max-h-48 overflow-y-auto">
                <table className="w-full text-xs">
                  <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[10px] uppercase font-bold sticky top-0">
                    <tr>
                      <th className="px-3 py-1.5 text-left">Termin / Keterangan</th>
                      <th className="px-3 py-1.5 text-left">Tgl Penerimaan</th>
                      <th className="px-3 py-1.5 text-left">Akun Kas/Bank</th>
                      <th className="px-3 py-1.5 text-right">Nominal Diterima</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--color-border)]">
                    {recapRows.map((r, idx) => (
                      <tr key={idx} className="hover:bg-[var(--color-surface)]">
                        <td className="px-3 py-2 font-medium">{r.termin_nama || r.keterangan || '-'}</td>
                        <td className="px-3 py-2 text-[var(--color-muted)]">{r.tanggal || '-'}</td>
                        <td className="px-3 py-2 font-mono text-[11px]">{r.bank_nama || r.bank || r.bank_kode || '-'}</td>
                        <td className="px-3 py-2 text-right font-mono font-bold text-[var(--color-green)]">
                          {formatRp((r.nilai_sen ?? r.nominal_sen ?? 0) / 100)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Footer Actions */}
          <div className="flex items-center justify-between pt-2 border-t border-[var(--color-border)]">
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                window.open('/#/cost-centers', '_blank');
              }}
              className="text-[var(--color-blue)] border-[var(--color-blue)]/50 hover:bg-[var(--color-blue-light)] flex items-center gap-1.5"
            >
              <span>📂 Buka Modul Master Proyek (Tab Baru)</span>
              <span className="text-xs">↗</span>
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setProjectModalOpen(false)}>
              Tutup
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
