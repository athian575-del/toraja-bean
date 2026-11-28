import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { CurrencyInput } from '../components/ui';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, Modal, SearchableSelect } from '../components/ui';
import CoaSelect from '../components/CoaSelect';
import PettyCashVoucherPreviewModal from '../components/PettyCashVoucherPreviewModal';
import { useToast } from '../context/ToastContext';
import {
  getPettyCashSummary, getEntityLedger, createPettyCash, updatePettyCash,
  voidPettyCash, refundGlobal, exportEntityLedger, getPettyCash,
  disbursePettyCash, previewPettyCashFundingVoucher,
  printPettyCashFundingVoucher, settlePettyCash,
  previewPettyCashExpenseSlip, printPettyCashExpenseSlip,
  getPettyCashOpsItems, getSettlementDrafts, deleteSettlementDraft,
} from '../api/petty_cash';
import { getWorkers, getEmployees } from '../api/payroll';
import { getBankAccounts, getBankStatements } from '../api/bank';
import { getProjects } from '../api/project';
import { getRabProjects, getRabVersions, getRabVersionFull } from '../api/rab';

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
const getDefaultStartDate = () => {
  const d = getLocalDateStr();
  return d.slice(0, 7) + '-01';
};
const emptySettlementLine = (defaultDate) => ({
  tanggal_nota: defaultDate || today(), no_nota: '--', keterangan: '', nominal: '', coa_kode: '', cost_center: '', rab_komponen_kode: '', rab_ref_meta: '', item_kode: '', is_ops: false,
});

export default function KasKecilPage() {
  const { toast } = useToast();

  // ── Tab
  const [activeTab, setActiveTab] = useState('summary'); // 'summary' | 'funding' | 'settlement' | 'drafts'

  // ── List
  const [rows, setRows]       = useState([]);
  const [upToDateHolders, setUpToDateHolders] = useState([]);
  const [pendingDrafts, setPendingDrafts] = useState([]);
  const [fundingDocuments, setFundingDocuments] = useState([]);
  const [allRecentFunding, setAllRecentFunding] = useState([]);
  const [settlementDocuments, setSettlementDocuments] = useState([]);
  const [settlementDrafts, setSettlementDrafts] = useState([]);
  const [opsItems, setOpsItems] = useState([]);
  const [opsPrefix, setOpsPrefix] = useState('[ops]');
  const [draftSubTab, setDraftSubTab] = useState('settlement');
  const [loading, setLoading] = useState(true);
  const [previewId, setPreviewId] = useState(null);
  const [previewModalOpen, setPreviewModalOpen] = useState(false);
  const [previewDocData, setPreviewDocData] = useState(null);
  const [previewDocKind, setPreviewDocKind] = useState('FUNDING');
  const [printTarget, setPrintTarget] = useState(null);
  const [printLoading, setPrintLoading] = useState(false);

  // ── Modal: catat kas kecil baru
  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving]         = useState(false);
  const [editingDraft, setEditingDraft] = useState(null);
  const [draftActionId, setDraftActionId] = useState(null);
  const [form, setForm] = useState({ tanggal: today(), nominal: '', keterangan: '', target_type: 'WORKER', target_id: '', ref_bank_index: null, is_direct_disburse: false, bank_account_kode: '', sumber_dana_kode: '', sumber_coa_kode: '' });
  const [settlementOpen, setSettlementOpen] = useState(false);
  const [settlementTarget, setSettlementTarget] = useState(null);
  const [settlementSaving, setSettlementSaving] = useState(false);
  const [settlementForm, setSettlementForm] = useState({
    tanggal: today(), keterangan: '', lines: [emptySettlementLine()], draft_id: null,
  });

  const [workers, setWorkers]     = useState([]);
  const [employees, setEmployees] = useState([]);
  const [costCenters, setCostCenters] = useState([]);
  const [rabProjects, setRabProjects] = useState([]);
  const [rabComponentsByCc, setRabComponentsByCc] = useState({});
  const [activeBanks, setActiveBanks] = useState([]);
  const [bankStatements, setBankStatements] = useState([]);

  const ensureRabComponentsForCc = useCallback(async (ccKode) => {
    if (!ccKode || rabComponentsByCc[ccKode] !== undefined) return;
    const matchedProjects = rabProjects.filter(p => p.cost_center === ccKode);
    if (matchedProjects.length === 0) {
      setRabComponentsByCc(prev => ({ ...prev, [ccKode]: [] }));
      return;
    }
    try {
      const allComponents = [];
      for (const proj of matchedProjects) {
        const verRes = await getRabVersions(proj.kode);
        const versions = Array.isArray(verRes) ? verRes : (verRes?.data || []);
        const approved = versions.filter(v => v.status === 'APPROVED');
        for (const ver of approved) {
          const fullRes = await getRabVersionFull(ver.kode);
          const fullData = fullRes?.data || fullRes || {};
          for (const fase of (fullData.fases || [])) {
            for (const kel of (fase.kelompoks || [])) {
              for (const item of (kel.items || [])) {
                for (const komp of (item.komponens || [])) {
                  allComponents.push({
                    kode: komp.kode,
                    uraian: komp.uraian,
                    tipe: komp.tipe,
                    item_uraian: item.uraian || '',
                  });
                }
              }
            }
          }
        }
      }
      setRabComponentsByCc(prev => ({ ...prev, [ccKode]: allComponents }));
    } catch {
      setRabComponentsByCc(prev => ({ ...prev, [ccKode]: [] }));
    }
  }, [rabProjects, rabComponentsByCc]);

  const holderName = useCallback((document) => {
    if (!document) return '-';
    if (document.employee_kode) {
      return employees.find(item => item.kode === document.employee_kode)?.nama || document.employee_kode;
    }
    return workers.find(item => item.kode === document.worker_kode)?.nama || document.worker_kode || '-';
  }, [employees, workers]);
  const loadBankData = useCallback(() => {
    getBankAccounts(false).then(r => setActiveBanks(r.data || r)).catch(console.error);
    getBankStatements({ status: 'STAGING' }).then(r => setBankStatements(r.data || r)).catch(console.error);
  }, []);

  // ── Filters
  const [filterStartDate, setFilterStartDate] = useState(getDefaultStartDate);
  const [filterEndDate, setFilterEndDate] = useState(today);
  const [filterName, setFilterName] = useState('');
  const [filterType, setFilterType] = useState('');
  const [hideVoid, setHideVoid] = useState(false);

  // ── Quick Date Presets
  const handleSetThisMonth = () => {
    setFilterStartDate(getDefaultStartDate());
    setFilterEndDate(today());
  };

  const handleSetAllDates = () => {
    setFilterStartDate('');
    setFilterEndDate('');
  };

  // ── Load
  const loadRows = useCallback(() => {
    setLoading(true);
    loadBankData();

    // Saldo Pemegang Up-To-Date (Cermin Keseluruhan Transaksi — Bebas Distorsi Filter Tanggal)
    getPettyCashSummary({})
      .then((r) => setUpToDateHolders(r.data || r))
      .catch(console.error);

    const params = {};
    if (filterStartDate) params.start_date = filterStartDate;
    if (filterEndDate) params.end_date = filterEndDate;

    getPettyCashSummary(params)
      .then((r) => setRows(r.data || r))
      .catch((e) => toast(e?.message || 'Gagal memuat ringkasan uang muka', 'error'))
      .finally(() => setLoading(false));

    getPettyCash({ status: 'PENDING' })
      .then(r => setPendingDrafts(r.data || r))
      .catch(console.error);

    getPettyCash({ tipe: 'KELUAR', limit: 200, ...params })
      .then(r => setFundingDocuments((r.data || r).filter(item => item.status !== 'PENDING')))
      .catch((e) => toast(e?.message || 'Gagal memuat dokumen pengisian dana', 'error'));

    // Cache transaksi funding aktif terkini tanpa distorsi tanggal (untuk deteksi duplikasi instan)
    getPettyCash({ tipe: 'KELUAR', limit: 200 })
      .then(r => setAllRecentFunding((r.data || r).filter(item => item.status !== 'PENDING')))
      .catch(console.error);

    getPettyCash({ tipe: 'PERTANGGUNGJAWABAN', limit: 200, ...params })
      .then(r => setSettlementDocuments(r.data || r))
      .catch((e) => toast(e?.message || 'Gagal memuat dokumen pertanggungjawaban', 'error'));

    getWorkers().then(r => setWorkers(r.data || r)).catch(console.error);
    getEmployees().then(r => setEmployees(r.data || r)).catch(console.error);
    getProjects().then(r => setCostCenters(r.data || r)).catch(console.error);
    getRabProjects().then(r => setRabProjects(r.data || r || [])).catch(console.error);
    getPettyCashOpsItems().then(r => {
      const data = r.data || r;
      if (data?.items) setOpsItems(data.items);
      if (data?.prefix) setOpsPrefix(data.prefix);
    }).catch(console.error);
    getSettlementDrafts().then(r => setSettlementDrafts(r.data || r)).catch(console.error);
  }, [toast, filterStartDate, filterEndDate, loadBankData]);

  useEffect(() => {
    const timer = window.setTimeout(loadRows, 0);
    return () => window.clearTimeout(timer);
  }, [loadRows]);

  // ── Create kas kecil
  const openCreate = () => {
    loadBankData();
    getPettyCashSummary({}).then(r => setUpToDateHolders(r.data || r)).catch(console.error);
    getPettyCash({ tipe: 'KELUAR', limit: 200 }).then(r => setAllRecentFunding((r.data || r).filter(item => item.status !== 'PENDING'))).catch(console.error);
    setEditingDraft(null);
    setForm({ tanggal: today(), nominal: '', keterangan: '', target_type: 'WORKER', target_id: '', ref_bank_index: null, is_direct_disburse: false, bank_account_kode: '', sumber_dana_kode: '', sumber_coa_kode: '' });
    setCreateOpen(true);
  };

  const openEditDraft = (draft) => {
    loadBankData();
    getPettyCashSummary({}).then(r => setUpToDateHolders(r.data || r)).catch(console.error);
    getPettyCash({ tipe: 'KELUAR', limit: 200 }).then(r => setAllRecentFunding((r.data || r).filter(item => item.status !== 'PENDING'))).catch(console.error);
    setEditingDraft(draft);
    setForm({
      tanggal: draft.tanggal,
      nominal: String(draft.nominal ?? ''),
      keterangan: draft.keterangan || '',
      target_type: draft.employee_kode ? 'EMPLOYEE' : 'WORKER',
      target_id: draft.employee_kode || draft.worker_kode || '',
      ref_bank_index: draft.ref_bank_index || null,
      is_direct_disburse: false,
      bank_account_kode: draft.bank_account_kode || '',
      sumber_dana_kode: draft.sumber_dana_kode || '',
      sumber_coa_kode: draft.link_01 || '',
    });
    setCreateOpen(true);
  };

  const closeCreate = () => {
    setCreateOpen(false);
    setEditingDraft(null);
  };

  const handleSave = async () => {
    if (saving) return;
    if (!form.tanggal || !form.nominal || !form.target_id) {
      toast('Tanggal, nominal, dan pemegang wajib diisi', 'error');
      return;
    }
    if (parseFloat(form.nominal) < 0) {
      toast('Nominal tidak boleh bernilai negatif (minus)', 'error');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        tanggal: form.tanggal,
        tipe: 'KELUAR',
        nominal: parseFloat(form.nominal),
        keterangan: form.keterangan,
        pemegang_worker_kode: form.target_type === 'WORKER' ? form.target_id : null,
        pemegang_employee_kode: form.target_type === 'EMPLOYEE' ? form.target_id : null,
        ref_bank_index: form.ref_bank_index || null,
        is_direct_disburse: form.is_direct_disburse,
        bank_account_kode: form.bank_account_kode || null,
        sumber_dana_kode: form.sumber_dana_kode || null,
        sumber_coa_kode: form.sumber_coa_kode || null
      };

      if (editingDraft) {
        await updatePettyCash(editingDraft.index_id, payload);
        toast('Draft uang muka berhasil diperbarui', 'success');
      } else {
        await createPettyCash(payload);
        toast('Uang muka berhasil dicatat', 'success');
      }
      closeCreate();
      loadRows();
      loadBankData();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const deleteDraft = async (draft) => {
    if (!window.confirm(`Batalkan draft ${draft.index_id}?`)) return;
    setDraftActionId(draft.index_id);
    try {
      await voidPettyCash(draft.index_id);
      toast('Draft uang muka berhasil dibatalkan', 'success');
      loadRows();
      loadBankData();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan draft', 'error');
    } finally {
      setDraftActionId(null);
    }
  };

  const handleVoidFunding = async (row) => {
    const hasUsage = ['PARTIAL', 'LUNAS'].includes(row.status) || (parseFloat(row.total_terpakai) || 0) > 0;
    if (hasUsage) {
      toast('PERINGATAN, SUDAH ADA DOKUMEN TRANSAKSI, PEMBATALAN akan membuat PENCATATAN tidak SINKRON dan berakibat PERTANGGUNG JAWABAN RUSAK. Gunakan formulir SPJ Pertanggungjawaban atau Pengembalian Sisa (Refund).', 'error');
      return;
    }
    const msg = `Batalkan pencairan dana ${row.index_id} sebesar ${formatRp(row.nominal)}? Jurnal pembukuan bank akan otomatis dibatalkan.`;
    if (!window.confirm(msg)) return;
    setDraftActionId(row.index_id);
    try {
      await voidPettyCash(row.index_id);
      toast(`Pencairan ${row.index_id} berhasil dibatalkan dan jurnal bank otomatis di-void`, 'success');
      loadRows();
      loadBankData();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan pencairan', 'error');
    } finally {
      setDraftActionId(null);
    }
  };

  const handleVoidSettlement = async (row) => {
    if (!window.confirm(`Batalkan dokumen pertanggungjawaban ${row.index_id} sebesar ${formatRp(row.nominal)}? Jurnal beban di Buku Besar akan dibatalkan dan sisa dana akan dikembalikan ke saldo pemegang.`)) return;
    setDraftActionId(row.index_id);
    try {
      await voidPettyCash(row.index_id);
      toast(`Pertanggungjawaban ${row.index_id} berhasil dibatalkan dan jurnal beban di-void`, 'success');
      loadRows();
      loadBankData();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan pertanggungjawaban', 'error');
    } finally {
      setDraftActionId(null);
    }
  };
  // ── Disburse
  const [disburseModalVisible, setDisburseModalVisible] = useState(false);
  const [disburseTarget, setDisburseTarget] = useState(null);
  const [disburseBankKode, setDisburseBankKode] = useState('');
  const [disburseBankIndex, setDisburseBankIndex] = useState('');
  const [disbursing, setDisbursing] = useState(false);

  const openDisburse = (draft) => {
    loadBankData();
    setDisburseTarget(draft);
    setDisburseBankKode(draft.bank_account_kode || '');
    setDisburseBankIndex('');
    setDisburseModalVisible(true);
  };

  const submitDisburse = async () => {
    setDisbursing(true);
    try {
      const bObj = activeBanks.find(b => b.kode === disburseBankKode);
      await disbursePettyCash(disburseTarget.index_id, {
        bank_account_kode: disburseBankKode || null,
        sumber_coa_kode: bObj ? bObj.coa_kode : null,
        ref_bank_index: disburseBankIndex || null
      });
      toast('Uang muka berhasil dicairkan', 'success');
      setDisburseModalVisible(false);
      loadRows();
      loadBankData();
    } catch (e) {
      toast(e?.message || 'Gagal mencairkan uang muka', 'error');
    } finally {
      setDisbursing(false);
    }
  };

  const openSettlement = (document) => {
    setSettlementTarget(document);
    setSettlementForm({ tanggal: today(), keterangan: '', lines: [emptySettlementLine(document?.tanggal)] });
    setSettlementOpen(true);
  };

  const resolveOpenDocForHolder = useCallback((holder) => {
    if (!holder) return null;
    const targetType = holder.target_type || (holder.employee_kode ? 'EMPLOYEE' : 'WORKER');
    const targetKode = holder.employee_kode || holder.worker_kode || holder.target_id;

    // Cari dari gabungan fundingDocuments dan allRecentFunding (bebas distorsi filter tanggal)
    const allKnownFunding = [...fundingDocuments, ...allRecentFunding];
    const openDoc = allKnownFunding
      .filter(doc => (
        ['OUTSTANDING', 'PARTIAL'].includes(doc.status) &&
        !doc.is_void &&
        (targetType === 'EMPLOYEE' ? doc.employee_kode === targetKode : doc.worker_kode === targetKode)
      ))
      .sort((a, b) => (a.tanggal || '').localeCompare(b.tanggal || ''))[0];

    if (openDoc) return openDoc;

    // Fallback objek terstruktur: jika voucher lama belum masuk cache list,
    // sediakan target berbasis pemegang agar backend dapat auto-drain via pemegang_employee_kode / pemegang_worker_kode
    return {
      index_id: '',
      employee_kode: targetType === 'EMPLOYEE' ? targetKode : null,
      worker_kode: targetType === 'WORKER' ? targetKode : null,
      target_type: targetType,
      target_id: targetKode,
      nama: holder.nama,
      tanggal: today(),
      status: 'OUTSTANDING',
    };
  }, [fundingDocuments, allRecentFunding]);

  const eligibleHolders = useMemo(() => {
    return upToDateHolders.filter(r => (
      parseFloat(r.sisa_saldo_global ?? r.sisa_saldo ?? ((parseFloat(r.total_nominal) || 0) - (parseFloat(r.total_terpakai) || 0))) > 0
    ));
  }, [upToDateHolders]);

  const handleSelectSettlementHolder = (holderKey) => {
    if (!holderKey) return;
    const [tType, tKode] = holderKey.split(':');
    const h = upToDateHolders.find(r => (
      (tType === 'EMPLOYEE' ? r.employee_kode === tKode : r.worker_kode === tKode)
    ));
    if (!h) return;
    const doc = resolveOpenDocForHolder(h);
    setSettlementTarget(doc);
  };

  const openSettlementForHolder = (holder) => {
    const doc = resolveOpenDocForHolder(holder);
    if (!doc) {
      toast(`Tidak ada pemegang uang muka yang valid`, 'error');
      return;
    }
    openSettlement(doc);
  };

  const handleGlobalCreateSettlement = () => {
    if (eligibleHolders.length === 0) {
      toast('Tidak ada pemegang uang muka dengan saldo kas terbuka untuk dipertanggungjawabkan', 'error');
      return;
    }
    openSettlementForHolder(eligibleHolders[0]);
  };

  const setSettlementLine = (index, field, value) => {
    setSettlementForm((current) => ({
      ...current,
      lines: current.lines.map((line, lineIndex) => {
        if (lineIndex !== index) return line;
        if (field === 'cost_center') {
          return { ...line, cost_center: value, rab_komponen_kode: '', rab_ref_meta: '' };
        }
        return { ...line, [field]: value };
      }),
    }));
    if (field === 'cost_center' && value) {
      ensureRabComponentsForCc(value);
    }
  };

  const addSettlementLine = () => {
    setSettlementForm((current) => ({
      ...current,
      lines: [...current.lines, emptySettlementLine(settlementTarget?.tanggal)],
    }));
  };

  const removeSettlementLine = (index) => {
    setSettlementForm((current) => ({
      ...current,
      lines: current.lines.length === 1
        ? current.lines
        : current.lines.filter((_, lineIndex) => lineIndex !== index),
    }));
  };

  const settlementTotal = useMemo(() => {
    return settlementForm.lines.reduce(
      (sum, line) => sum + (parseFloat(line.nominal) || 0),
      0,
    );
  }, [settlementForm.lines]);

  const settlementHolderInfo = useMemo(() => {
    if (!settlementTarget) return null;
    const targetCol = settlementTarget.employee_kode ? 'employee_kode' : 'worker_kode';
    const targetVal = settlementTarget.employee_kode || settlementTarget.worker_kode;
    const h = upToDateHolders.find(r => r[targetCol] === targetVal);
    const avail = h
      ? parseFloat(h.sisa_saldo_global ?? h.sisa_saldo ?? ((parseFloat(h.total_nominal) || 0) - (parseFloat(h.total_terpakai) || 0)))
      : ((parseFloat(settlementTarget.nominal) || 0) - (parseFloat(settlementTarget.total_terpakai) || 0));
    return {
      nama: h?.nama || holderName(settlementTarget),
      target_type: h?.target_type || (settlementTarget.employee_kode ? 'EMPLOYEE' : 'WORKER'),
      target_id: targetVal,
      sisa_saldo: Math.max(0, avail),
      total_pencairan: h ? parseFloat(h.total_nominal) : parseFloat(settlementTarget.nominal),
    };
  // ARCHIVED: }, [settlementTarget, upToDateHolders, employees, workers]);
  }, [settlementTarget, upToDateHolders, holderName]);

  const holderAvailableBalance = settlementHolderInfo?.sisa_saldo || 0;
  const remainingBalance = holderAvailableBalance - settlementTotal;

  const hasInvalidSettlementLines = useMemo(() => {
    const activeLines = settlementForm.lines.filter(line => line.keterangan?.trim() || parseFloat(line.nominal) > 0);
    if (activeLines.length === 0) return true;
    return activeLines.some(line => (
      !line.tanggal_nota || !line.keterangan?.trim() || !line.coa_kode || !(parseFloat(line.nominal) > 0)
    ));
  }, [settlementForm.lines]);

  const hasFutureDateLine = useMemo(() => {
    return settlementForm.lines.some(line => line.tanggal_nota > settlementForm.tanggal);
  }, [settlementForm.lines, settlementForm.tanggal]);

  const isSettlementSubmitDisabled = (
    settlementSaving ||
    settlementTotal <= 0 ||
    remainingBalance < 0 ||
    hasInvalidSettlementLines ||
    hasFutureDateLine
  );

  const handleSelectOpsItem = (index, itemKode) => {
    setSettlementForm(prev => {
      const nextLines = [...prev.lines];
      if (!itemKode) {
        nextLines[index] = { ...nextLines[index], item_kode: '', is_ops: false };
        return { ...prev, lines: nextLines };
      }
      const itm = opsItems.find(i => i.kode === itemKode);
      if (itm) {
        const curDesc = nextLines[index].keterangan || '';
        const isOldOps = opsItems.some(x => x.nama === curDesc);
        nextLines[index] = {
          ...nextLines[index],
          item_kode: itm.kode,
          is_ops: true,
          keterangan: (!curDesc || isOldOps) ? itm.nama : curDesc,
          coa_kode: itm.coa_kode || nextLines[index].coa_kode,
          coa_nama: itm.coa_nama,
        };
      }
      return { ...prev, lines: nextLines };
    });
  };

  const openEditSettlementDraft = (draft) => {
    const fundingDoc = fundingDocuments.find(d => d.index_id === draft.funding_index_id) || {
      index_id: draft.funding_index_id || draft.link_02,
      nominal: draft.nominal,
      employee_kode: draft.employee_kode,
      worker_kode: draft.worker_kode,
      holder_name: draft.holder_name,
    };
    setSettlementTarget(fundingDoc);
    setSettlementForm({
      tanggal: draft.tanggal,
      keterangan: draft.keterangan || '',
      draft_id: draft.index_id,
      lines: (draft.lines || []).map(l => ({
        tanggal_nota: l.tanggal_nota,
        no_nota: l.no_nota || '',
        keterangan: l.keterangan || '',
        nominal: String(l.nominal || ''),
        coa_kode: l.coa_kode || '',
        cost_center: l.cost_center || '',
        rab_komponen_kode: l.rab_komponen_kode || '',
        rab_ref_meta: l.rab_ref_meta || '',
        item_kode: '',
        is_ops: Boolean(l.keterangan?.toLowerCase().includes('[ops]') || !l.no_nota),
      })),
    });
    (draft.lines || []).forEach(l => {
      if (l.cost_center) ensureRabComponentsForCc(l.cost_center);
    });
    setSettlementOpen(true);
  };

  const handleDeleteSettlementDraft = async (draftId) => {
    if (!window.confirm(`Hapus draf pertanggungjawaban ${draftId}? Catatan draf akan dihapus tanpa mengotori buku kas.`)) return;
    try {
      await deleteSettlementDraft(draftId);
      toast(`Draf ${draftId} berhasil dihapus`, 'success');
      loadRows();
    } catch (e) {
      toast(e?.message || 'Gagal menghapus draf', 'error');
    }
  };

  const submitSettlement = async (isDraft = false) => {
    const activeLines = settlementForm.lines.filter(line => line.keterangan?.trim() || parseFloat(line.nominal) > 0);
    
    if (isDraft) {
      if (!settlementTarget || !settlementForm.tanggal) {
        toast('Pilih target kas dan tanggal pertanggungjawaban', 'error');
        return;
      }
      if (activeLines.length === 0) {
        toast('Masukkan minimal 1 baris nota belanja untuk menyimpan draf', 'error');
        return;
      }
      setSettlementSaving(true);
      try {
        await settlePettyCash({
          tanggal: settlementForm.tanggal,
          petty_cash_index_id: settlementTarget.index_id || '',
          pemegang_employee_kode: settlementTarget.employee_kode || null,
          pemegang_worker_kode: settlementTarget.worker_kode || null,
          keterangan: settlementForm.keterangan,
          is_draft: true,
          draft_id: settlementForm.draft_id || null,
          lines: activeLines.map(line => ({
            ...line,
            nominal: parseFloat(line.nominal || 0),
            no_nota: (line.no_nota || '').trim(),
            keterangan: (line.keterangan || '').trim() || 'Beban Operasional',
            coa_kode: line.coa_kode || (opsItems[0]?.coa_kode || '6670012'),
            cost_center: line.cost_center || null,
            rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
            rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
          })),
        });
        toast('Draf pertanggungjawaban berhasil disimpan sebagai catatan kerja', 'success');
        setSettlementOpen(false);
        setSettlementTarget(null);
        loadRows();
      } catch (e) {
        toast(e?.message || 'Gagal menyimpan draf pertanggungjawaban', 'error');
      } finally {
        setSettlementSaving(false);
      }
      return;
    }
    
    const invalidLine = activeLines.some(line => (
      !line.tanggal_nota || !line.keterangan?.trim() || !line.coa_kode || !(parseFloat(line.nominal) > 0)
    ));
    if (!settlementTarget || !settlementForm.tanggal || invalidLine || activeLines.length === 0) {
      toast('Tanggal, uraian, akun, dan nominal setiap nota wajib diisi', 'error');
      return;
    }
    if (activeLines.some(line => line.tanggal_nota > settlementForm.tanggal)) {
      toast('Tanggal nota tidak boleh melewati tanggal pertanggungjawaban', 'error');
      return;
    }
    if (settlementTotal > holderAvailableBalance) {
      toast('Total nota melebihi sisa dana kas kecil pemegang ini', 'error');
      return;
    }
    setSettlementSaving(true);
    try {
      const result = await settlePettyCash({
        tanggal: settlementForm.tanggal,
        petty_cash_index_id: settlementTarget.index_id || '',
        pemegang_employee_kode: settlementTarget.employee_kode || null,
        pemegang_worker_kode: settlementTarget.worker_kode || null,
        keterangan: settlementForm.keterangan,
        is_draft: false,
        draft_id: settlementForm.draft_id || null,
        lines: activeLines.map(line => ({
          ...line,
          nominal: parseFloat(line.nominal),
          no_nota: (line.no_nota || '').trim(),
          keterangan: line.keterangan?.trim(),
          cost_center: line.cost_center || null,
          rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
          rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
        })),
      });
      const createdSettlementId = result?.settlement_id;
      toast(createdSettlementId ? `Pertanggungjawaban ${createdSettlementId} berhasil diposting` : 'Pertanggungjawaban kas kecil berhasil diposting', 'success');
      setSettlementOpen(false);
      setSettlementTarget(null);
      loadRows();
    } catch (e) {
      toast(e?.message || 'Gagal memposting pertanggungjawaban kas kecil', 'error');
    } finally {
      setSettlementSaving(false);
    }
  };


  // ── Detail Lines
  const [detailOpen, setDetailOpen] = useState(false);
  const [drawerWidth, setDrawerWidth] = useState(500);

  const startResizing = useCallback((e) => {
    e.preventDefault();
    const handleMouseMove = (moveEvent) => {
      let newWidth = window.innerWidth - moveEvent.clientX;
      if (newWidth < 350) newWidth = 350;
      if (newWidth > window.innerWidth - 100) newWidth = window.innerWidth - 100;
      setDrawerWidth(newWidth);
    };

    const handleMouseUp = () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      document.body.style.userSelect = '';
      document.body.style.cursor = '';
    };

    document.body.style.userSelect = 'none';
    document.body.style.cursor = 'col-resize';
    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
  }, []);

  const [detailTarget, setDetailTarget] = useState(null);
  const [detailLines, setDetailLines] = useState([]);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailFilterStart, setDetailFilterStart] = useState('');
  const [detailFilterEnd, setDetailFilterEnd] = useState('');
  const [detailOffset, setDetailOffset] = useState(0);
  const [detailHasMore, setDetailHasMore] = useState(true);

  const [refundModalVisible, setRefundModalVisible] = useState(false);
  const [refundNominal, setRefundNominal] = useState('');
  const [refundAkun, setRefundAkun] = useState('');
  const [refundBankIndex, setRefundBankIndex] = useState('');

  const DETAIL_LIMIT = 10;

  const loadLedger = async (targetType, targetId, filterStart, filterEnd, offset = 0, isAppend = false) => {
    setDetailLoading(true);
    try {
      const params = { limit: DETAIL_LIMIT, offset };
      if (filterStart) params.start_date = filterStart;
      if (filterEnd) params.end_date = filterEnd;
      
      const res = await getEntityLedger(targetType, targetId, params);
      const data = res.data || res;
      
      if (isAppend) {
        setDetailLines(prev => [...prev, ...data]);
      } else {
        setDetailLines(data);
      }
      
      setDetailHasMore(data.length === DETAIL_LIMIT);
      setDetailOffset(offset);
    } catch (err) {
      toast(err?.message || 'Gagal mengambil riwayat buku kas', 'error');
    } finally {
      setDetailLoading(false);
    }
  };

  const submitGlobalRefund = async () => {
    if (!refundAkun) return toast('Pilih Rekening Tujuan pengembalian dana.', 'error');
    if (!refundNominal || parseFloat(refundNominal) <= 0) return toast('Nominal pengembalian harus lebih besar dari 0.', 'error');
    const maxRefund = parseFloat(detailTarget?.sisa_saldo_global ?? detailTarget?.sisa_saldo ?? ((detailTarget?.total_nominal || 0) - (detailTarget?.total_terpakai || 0)));
    if (parseFloat(refundNominal) > maxRefund) return toast('Nominal tidak boleh melebihi total uang yang belum dipertanggungjawabkan.', 'error');

    try {
        const payload = {
            pemegang_employee_kode: detailTarget.target_type === 'EMPLOYEE' ? (detailTarget.employee_kode || detailTarget.target_id) : null,
            pemegang_worker_kode: detailTarget.target_type === 'WORKER' ? (detailTarget.worker_kode || detailTarget.target_id) : null,
            nominal: parseFloat(refundNominal),
            akun_tujuan_kode: refundAkun,
            ref_bank_index: refundBankIndex || null
        };
        await refundGlobal(payload);
        toast('Dana berhasil dikembalikan. Sisa hutang karyawan telah dipotong secara otomatis.', 'success');
        setRefundModalVisible(false);
        loadRows();
        loadBankData();
        loadLedger(detailTarget.target_type, detailTarget.employee_kode || detailTarget.worker_kode, '', '', 0, false);
    } catch (err) {
        toast(err?.message || 'Gagal melakukan refund global', 'error');
    }
  };

  const handleLoadMore = () => {
    if (!detailTarget) return;
    const targetId = detailTarget.employee_kode || detailTarget.worker_kode;
    loadLedger(detailTarget.target_type, targetId, detailFilterStart, detailFilterEnd, detailOffset + DETAIL_LIMIT, true);
  };

  const openDetail = (row) => {
    setDetailTarget(row);
    setDetailFilterStart('');
    setDetailFilterEnd('');
    setDetailOffset(0);
    setDetailHasMore(true);
    setDetailOpen(true);
    const targetId = row.employee_kode || row.worker_kode;
    loadLedger(row.target_type, targetId, '', '', 0, false);
  };

  const closeDetail = () => { 
    setDetailOpen(false); 
    setDetailTarget(null); 
    setDetailLines([]); 
    setDetailFilterStart('');
    setDetailFilterEnd('');
    setDetailOffset(0);
  };

  const handleExportCSV = () => {
    if (!detailTarget) return;
    const targetId = detailTarget.employee_kode || detailTarget.worker_kode;
    exportEntityLedger(detailTarget.target_type, targetId, { start_date: detailFilterStart, end_date: detailFilterEnd });
  };

  const displayLedgerRows = detailLines;

  const inputClass = 'w-full px-4 py-2.5 min-h-[42px] bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg text-[13px] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)] transition-all';
  const tableInputClass = 'w-full px-2.5 py-1.5 min-h-[34px] bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] focus:border-[var(--color-primary)] transition-all';

  const columns = [
    {
      key: 'pemegang',
      label: 'Nama Pemegang',
      width: '180px',
      render: (_, row) => (
        <div>
          <div className="font-medium text-[var(--color-text)] truncate max-w-[160px]" title={row.nama}>{row.nama}</div>
          <div className="text-[10px] uppercase tracking-wider text-[var(--color-muted)] mt-0.5">
            {row.target_type === 'EMPLOYEE' ? 'Karyawan' : 'Pekerja'}
          </div>
        </div>
      )
    },
    {
      key: 'total_nominal', label: 'Total Pencairan', width: '140px',
      render: (v) => <span className="font-mono-num">{formatRp(v)}</span>,
    },
    {
      key: 'total_terpakai', label: 'Total Terpakai', width: '140px',
      render: (v) => <span className="font-mono-num text-[var(--color-red)]">{formatRp(v)}</span>,
    },
    {
      key: 'sisa_saldo', label: 'Saldo Mengambang', width: '200px',
      render: (v, row) => {
        const saldoVal = row.sisa_saldo_global !== undefined ? row.sisa_saldo_global : v;
        return (
          <div className="flex flex-col">
            <span className={`font-mono-num font-semibold ${saldoVal > 0 ? 'text-[var(--color-blue-dark)]' : 'text-[var(--color-muted)]'}`}>
              {formatRp(saldoVal)}
            </span>
            {row.has_unreconciled_refund && (
              <span className="text-[10px] font-bold text-[var(--color-warning)] bg-[var(--color-amber-light)] px-1.5 py-0.5 rounded-sm w-max mt-1 inline-flex items-center gap-1">
                <span>⏳</span> Menunggu Validasi Bank
              </span>
            )}
          </div>
        );
      },
    },
    {
      key: '_actions', label: '', width: '240px',
      render: (_, row) => (
        <div className="flex justify-end items-center gap-1.5">
          <Button size="sm" variant="secondary" onClick={() => openDetail(row)}>
            Lihat Buku Kas
          </Button>
          {((parseFloat(row.total_nominal) || 0) - (parseFloat(row.total_terpakai) || 0)) > 0 && (
            <Button size="sm" onClick={() => openSettlementForHolder(row)} title="Catat pertanggungjawaban nota untuk pemegang ini">
              + Catat SPJ
            </Button>
          )}
        </div>
      ),
    },
  ];

  const pendingColumns = [
    { key: 'tanggal', label: 'Tanggal', width: '100px', render: (v) => formatDate(v) },
    { key: 'pemegang', label: 'Pemegang', width: '150px', render: (_, row) => {
        let name = 'Unknown';
        if (row.employee_kode) {
            const e = employees.find(x => x.kode === row.employee_kode);
            if (e) name = e.nama;
        } else if (row.worker_kode) {
            const w = workers.find(x => x.kode === row.worker_kode);
            if (w) name = w.nama;
        }
        return <div className="font-medium truncate max-w-[140px]" title={name}>{name}</div>;
    }},
    { key: 'keterangan', label: 'Keterangan', width: '200px' },
    { key: 'nominal', label: 'Nominal', width: '120px', render: (v) => <span className="font-mono-num text-[var(--color-blue-dark)] font-semibold">{formatRp(v)}</span> },
    { key: 'status', label: 'Status', width: '100px', render: () => <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-[var(--color-amber-light)] text-[var(--color-warning)]">DRAFT</span> },
    { key: '_actions', label: '', width: '220px', render: (_, row) => (
        <div className="flex justify-end gap-2">
          <Button size="sm" variant="secondary" onClick={() => openEditDraft(row)}>Edit</Button>
          <Button size="sm" variant="secondary" loading={draftActionId === row.index_id} disabled={draftActionId === row.index_id} onClick={() => deleteDraft(row)}>Hapus</Button>
          <Button size="sm" onClick={() => openDisburse(row)}>Cairkan</Button>
        </div>
    )}
  ];

  const settlementDraftColumns = [
    { key: 'tanggal', label: 'Tanggal', width: '100px', render: (v) => formatDate(v) },
    { key: 'index_id', label: 'No. Draf', width: '140px', render: (v) => <span className="font-mono-num font-semibold text-xs text-[var(--color-text)]">{v}</span> },
    { key: 'pemegang', label: 'Pemegang / Rujukan', width: '200px', render: (_, row) => (
      <div>
        <div className="font-medium text-xs text-[var(--color-text)] truncate">{row.holder_name || row.link_02 || '-'}</div>
        <div className="font-mono-num text-[10px] text-[var(--color-muted)]">Ref Kas: {row.link_02 || row.funding_index_id || '-'}</div>
      </div>
    )},
    { key: 'keterangan', label: 'Keterangan', width: '220px', render: (v, row) => (
      <div>
        <div className="text-xs truncate text-[var(--color-text)]">{v || 'Catatan SPJ Kas Kecil'}</div>
        <div className="text-[10px] text-[var(--color-muted)]">{(row.lines || []).length} rincian nota</div>
      </div>
    )},
    { key: 'nominal', label: 'Total Belanja', width: '130px', render: (v) => <span className="font-mono-num text-[var(--color-blue-dark)] font-semibold">{formatRp(v)}</span> },
    { key: 'status', label: 'Status', width: '100px', render: () => <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/30">DRAF SPJ</span> },
    { key: '_actions', label: '', width: '200px', render: (_, row) => (
      <div className="flex justify-end gap-2">
        <Button size="sm" variant="secondary" onClick={() => openEditSettlementDraft(row)}>Lanjutkan Draf</Button>
        <Button size="sm" variant="secondary" onClick={() => handleDeleteSettlementDraft(row.index_id)} className="text-red-600 hover:bg-red-50 dark:hover:bg-red-950/20">Hapus</Button>
      </div>
    )}
  ];

  // ARCHIVED: old unmemoized holderName moved above to useCallback declaration
  /*
  const holderName = (document) => {
    if (document.employee_kode) {
      return employees.find(item => item.kode === document.employee_kode)?.nama || document.employee_kode;
    }
    return workers.find(item => item.kode === document.worker_kode)?.nama || document.worker_kode || '-';
  };
  */

  const handleFundingPreview = (document) => {
    setPreviewDocData(document);
    setPreviewDocKind('FUNDING');
    setPreviewModalOpen(true);
  };

  const handleExpensePreview = (document) => {
    setPreviewDocData(document);
    setPreviewDocKind('EXPENSE');
    setPreviewModalOpen(true);
  };

  const openFundingPrint = (document) => {
    setPrintTarget({ ...document, documentKind: 'FUNDING' });
  };

  const handleFundingPrint = async () => {
    if (!printTarget) return;
    setPrintLoading(true);
    try {
      if (printTarget.documentKind === 'EXPENSE') {
        await printPettyCashExpenseSlip(printTarget.index_id);
        toast('Voucher pertanggungjawaban berhasil dicetak dan dicatat pada audit', 'success');
      } else {
        await printPettyCashFundingVoucher(printTarget.index_id);
        toast('Voucher pengisian kas kecil berhasil dicetak dan dicatat pada audit', 'success');
      }
      setPrintTarget(null);
      loadRows();
    } catch (e) {
      toast(
        e?.message || (
          printTarget.documentKind === 'EXPENSE'
            ? 'Gagal mencetak voucher pertanggungjawaban'
            : 'Gagal mencetak voucher pengisian kas kecil'
        ),
        'error',
      );
    } finally {
      setPrintLoading(false);
    }
  };

  const fundingColumns = [
    { key: 'tanggal', label: 'Tanggal', width: '100px', render: (v) => formatDate(v) },
    { key: 'index_id', label: 'No. Dokumen', width: '160px' },
    { key: 'holder', label: 'Pemegang', width: '180px', render: (_, row) => holderName(row) },
    { key: 'keterangan', label: 'Keterangan' },
    { key: 'sumber', label: 'Sumber Dana', width: '160px', render: (_, r) => {
      if (r.bank_account_kode) {
        const b = activeBanks.find(x => x.kode === r.bank_account_kode);
        return b ? `${b.bank_nama} (${b.no_rekening})` : r.bank_account_kode;
      }
      return 'Kas Utama';
    }},
    { key: 'nominal', label: 'Nominal', width: '140px', render: (v) => <span className="font-mono-num font-semibold">{formatRp(v)}</span> },
    { key: 'status', label: 'Status', width: '110px', render: (v, row) => {
      const isVoid = row.is_void || v === 'VOID';
      if (isVoid) {
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-[var(--color-red-light)] text-[var(--color-red)]">BATAL / VOID</span>;
      }
      return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-[var(--color-bg-secondary)]">{v}</span>;
    }},
    { key: '_actions', label: '', width: '300px', render: (_, row) => {
      const isVoid = row.is_void || row.status === 'VOID';
      if (isVoid) {
        return (
          <div className="flex justify-end items-center">
            <span className="text-xs text-[var(--color-muted)] italic px-2 select-none">Batal / Nonaktif</span>
          </div>
        );
      }
      return (
        <div className="flex justify-end gap-2">
          <Button size="sm" variant="secondary" loading={previewId === row.index_id} disabled={previewId === row.index_id} onClick={() => handleFundingPreview(row)}>Preview</Button>
          <Button size="sm" onClick={() => openFundingPrint(row)}>Cetak</Button>
          {['OUTSTANDING', 'PARTIAL'].includes(row.status) && (
            <Button size="sm" variant="secondary" onClick={() => openSettlement(row)}>Pertanggungjawaban</Button>
          )}
          {row.status === 'OUTSTANDING' && (parseFloat(row.total_terpakai) || 0) === 0 && (
            <Button
              size="sm"
              variant="ghost"
              className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]"
              loading={draftActionId === row.index_id}
              disabled={draftActionId === row.index_id}
              onClick={() => handleVoidFunding(row)}
              title="Batalkan pencairan dana kas kecil (hanya berlaku jika belum ada transaksi pemakaian)"
            >
              Void
            </Button>
          )}
        </div>
      );
    }},
  ];

  const settlementColumns = [
    { key: 'tanggal', label: 'Tanggal', width: '100px', render: (v) => formatDate(v) },
    { key: 'index_id', label: 'No. Dokumen', width: '170px' },
    { key: 'holder', label: 'Pemegang', width: '180px', render: (_, row) => holderName(row) },
    { key: 'keterangan', label: 'Keterangan' },
    { key: 'nominal', label: 'Total Nota', width: '140px', render: (v) => <span className="font-mono-num font-semibold">{formatRp(v)}</span> },
    { key: 'status', label: 'Status', width: '110px', render: (v, row) => {
      const isVoid = row.is_void || v === 'VOID';
      return (
        <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
          isVoid ? 'bg-[var(--color-red-light)] text-[var(--color-red)]' : 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]'
        }`}>
          {isVoid ? 'BATAL / VOID' : 'LUNAS'}
        </span>
      );
    }},
    { key: '_actions', label: '', width: '220px', render: (_, row) => {
      const isVoid = row.is_void || row.status === 'VOID';
      if (isVoid) {
        return (
          <div className="flex justify-end items-center">
            <span className="text-xs text-[var(--color-muted)] italic px-2 select-none">Batal / Nonaktif</span>
          </div>
        );
      }
      return (
        <div className="flex justify-end gap-2">
          <Button size="sm" variant="secondary" loading={previewId === row.index_id} disabled={previewId === row.index_id} onClick={() => handleExpensePreview(row)}>Preview</Button>
          <Button size="sm" onClick={() => {
            setPrintTarget({ ...row, documentKind: 'EXPENSE' });
          }}>Cetak</Button>
          <Button
            size="sm"
            variant="ghost"
            className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]"
            loading={draftActionId === row.index_id}
            disabled={draftActionId === row.index_id}
            onClick={() => handleVoidSettlement(row)}
          >
            Void
          </Button>
        </div>
      );
    }},
  ];

  // ── Unified Real-Time Incremental Filters
  const displayRows = useMemo(() => {
    return rows.filter(r => {
      if (filterType && filterType !== 'ALL' && r.target_type !== filterType) return false;
      if (filterName) {
        const q = filterName.toLowerCase().trim();
        const matchName = (r.nama || '').toLowerCase().includes(q);
        const matchCode = (r.employee_kode || r.worker_kode || '').toLowerCase().includes(q);
        if (!matchName && !matchCode) return false;
      }
      return true;
    });
  }, [rows, filterType, filterName]);

  const displayedFundingDocuments = useMemo(() => {
    return fundingDocuments.filter(doc => {
      if (hideVoid && (doc.status === 'VOID' || doc.is_void)) return false;
      if (filterType && filterType !== 'ALL') {
        if (filterType === 'EMPLOYEE' && !doc.employee_kode) return false;
        if (filterType === 'WORKER' && !doc.worker_kode) return false;
      }
      if (filterStartDate && doc.tanggal < filterStartDate) return false;
      if (filterEndDate && doc.tanggal > filterEndDate) return false;
      if (filterName) {
        const q = filterName.toLowerCase().trim();
        const name = holderName(doc).toLowerCase();
        const docId = (doc.index_id || '').toLowerCase();
        const ket = (doc.keterangan || '').toLowerCase();
        const code = (doc.employee_kode || doc.worker_kode || '').toLowerCase();
        if (!name.includes(q) && !docId.includes(q) && !ket.includes(q) && !code.includes(q)) return false;
      }
      return true;
    });
  // ARCHIVED: }, [fundingDocuments, hideVoid, filterType, filterStartDate, filterEndDate, filterName, employees, workers]);
  }, [fundingDocuments, hideVoid, filterType, filterStartDate, filterEndDate, filterName, holderName]);

  const displayedSettlementDocuments = useMemo(() => {
    return settlementDocuments.filter(doc => {
      if (doc.status === 'PENDING') return false;
      if (hideVoid && (doc.status === 'VOID' || doc.is_void)) return false;
      if (filterType && filterType !== 'ALL') {
        if (filterType === 'EMPLOYEE' && !doc.employee_kode) return false;
        if (filterType === 'WORKER' && !doc.worker_kode) return false;
      }
      if (filterStartDate && doc.tanggal < filterStartDate) return false;
      if (filterEndDate && doc.tanggal > filterEndDate) return false;
      if (filterName) {
        const q = filterName.toLowerCase().trim();
        const name = holderName(doc).toLowerCase();
        const docId = (doc.index_id || '').toLowerCase();
        const ket = (doc.keterangan || '').toLowerCase();
        const code = (doc.employee_kode || doc.worker_kode || '').toLowerCase();
        if (!name.includes(q) && !docId.includes(q) && !ket.includes(q) && !code.includes(q)) return false;
      }
      return true;
    });
  // ARCHIVED: }, [settlementDocuments, hideVoid, filterType, filterStartDate, filterEndDate, filterName, employees, workers]);
  }, [settlementDocuments, hideVoid, filterType, filterStartDate, filterEndDate, filterName, holderName]);

  const displayedPendingDrafts = useMemo(() => {
    return pendingDrafts.filter(doc => {
      if (filterType && filterType !== 'ALL') {
        if (filterType === 'EMPLOYEE' && !doc.employee_kode) return false;
        if (filterType === 'WORKER' && !doc.worker_kode) return false;
      }
      if (filterStartDate && doc.tanggal < filterStartDate) return false;
      if (filterEndDate && doc.tanggal > filterEndDate) return false;
      if (filterName) {
        const q = filterName.toLowerCase().trim();
        const name = holderName(doc).toLowerCase();
        const docId = (doc.index_id || '').toLowerCase();
        const ket = (doc.keterangan || '').toLowerCase();
        const code = (doc.employee_kode || doc.worker_kode || '').toLowerCase();
        if (!name.includes(q) && !docId.includes(q) && !ket.includes(q) && !code.includes(q)) return false;
      }
      return true;
    });
  // ARCHIVED: }, [pendingDrafts, filterType, filterStartDate, filterEndDate, filterName, employees, workers]);
  }, [pendingDrafts, filterType, filterStartDate, filterEndDate, filterName, holderName]);

  const displayedSettlementDrafts = useMemo(() => {
    return settlementDrafts.filter(doc => {
      if (filterStartDate && doc.tanggal < filterStartDate) return false;
      if (filterEndDate && doc.tanggal > filterEndDate) return false;
      if (filterName) {
        const q = filterName.toLowerCase().trim();
        const name = (doc.holder_name || '').toLowerCase();
        const docId = (doc.index_id || '').toLowerCase();
        const ket = (doc.keterangan || '').toLowerCase();
        if (!name.includes(q) && !docId.includes(q) && !ket.includes(q)) return false;
      }
      return true;
    });
  }, [settlementDrafts, filterStartDate, filterEndDate, filterName]);

  // ── KPI Summary Metrics
  const totalSummaryPencairan = useMemo(() => {
    return displayRows.reduce((acc, r) => acc + (parseFloat(r.total_nominal) || 0), 0);
  }, [displayRows]);

  const totalSummaryTerpakai = useMemo(() => {
    return displayRows.reduce((acc, r) => acc + (parseFloat(r.total_terpakai) || 0), 0);
  }, [displayRows]);

  const totalSummarySisaMengambang = useMemo(() => {
    return displayRows.reduce((acc, r) => acc + parseFloat(r.sisa_saldo_global ?? r.sisa_saldo ?? ((parseFloat(r.total_nominal) || 0) - (parseFloat(r.total_terpakai) || 0))), 0);
  }, [displayRows]);

  const totalFundingNominal = useMemo(() => {
    return displayedFundingDocuments
      .filter(d => !d.is_void && d.status !== 'VOID')
      .reduce((acc, d) => acc + (parseFloat(d.nominal) || 0), 0);
  }, [displayedFundingDocuments]);

  const totalSettlementNominal = useMemo(() => {
    return displayedSettlementDocuments
      .filter(d => !d.is_void && d.status !== 'VOID')
      .reduce((acc, d) => acc + (parseFloat(d.nominal) || 0), 0);
  }, [displayedSettlementDocuments]);

  // ── Ergonomi Catat Uang Muka (UI/UX Pro Max)
  const NOMINAL_PRESETS = [250000, 500000, 1000000, 2000000, 5000000];
  const KETERANGAN_TAGS = ['Kasbon Belanja', 'Operasional Lapangan', 'Bensin & Tol', 'Material Mendesak', 'Konsumsi Lapangan'];

  const selectedHolderSummary = useMemo(() => {
    if (!form.target_id) return null;
    return upToDateHolders.find(r => 
      form.target_type === 'EMPLOYEE' 
        ? r.employee_kode === form.target_id 
        : r.worker_kode === form.target_id
    );
  }, [upToDateHolders, form.target_id, form.target_type]);

  const selectedHolderBalance = useMemo(() => {
    if (!selectedHolderSummary) return 0;
    return parseFloat(selectedHolderSummary.sisa_saldo_global ?? selectedHolderSummary.sisa_saldo ?? ((parseFloat(selectedHolderSummary.total_nominal) || 0) - (parseFloat(selectedHolderSummary.total_terpakai) || 0)));
  }, [selectedHolderSummary]);

  const holderOptions = useMemo(() => {
    if (form.target_type === 'WORKER') {
      return workers.map(w => ({
        value: w.kode,
        label: `${w.nama} (${w.kode})`
      }));
    }
    return employees.map(e => ({
      value: e.kode,
      label: `${e.nama} (${e.kode})${e.jabatan ? ` — ${e.jabatan}` : ''}`
    }));
  }, [form.target_type, workers, employees]);

  const availableBankStatements = useMemo(() => {
    if (!form.bank_account_kode) return [];
    const bank = activeBanks.find(b => b.kode === form.bank_account_kode);
    if (!bank) return [];
    return bankStatements.filter(bs => bs.account_id === bank.id && bs.arah === 'DB');
  }, [form.bank_account_kode, activeBanks, bankStatements]);

  const selectedStatement = useMemo(() => {
    if (!form.ref_bank_index) return null;
    return bankStatements.find(s => s.index_id === form.ref_bank_index);
  }, [form.ref_bank_index, bankStatements]);

  // ── Deteksi Duplikasi Transaksi Lembut (Poka-Yoke / Ergonomi Input Uang Muka)
  const duplicateMatches = useMemo(() => {
    if (!form.target_id || !form.nominal || parseFloat(form.nominal) <= 0 || !form.tanggal) return [];
    const targetNominal = parseFloat(form.nominal);
    const targetDate = form.tanggal;
    const isWorker = form.target_type === 'WORKER';

    const matches = [];

    // 1. Cek draft pending (belum dicairkan)
    pendingDrafts.forEach(d => {
      if (editingDraft && d.index_id === editingDraft.index_id) return;
      const holderId = isWorker ? d.worker_kode : d.employee_kode;
      if (holderId !== form.target_id) return;
      if (d.tanggal !== targetDate) return;
      if (Math.abs((parseFloat(d.nominal) || 0) - targetNominal) < 0.01) {
        matches.push({
          index_id: d.index_id,
          status: 'DRAFT',
          statusLabel: 'DRAFT (Belum Dicairkan)',
          tanggal: d.tanggal,
          nominal: d.nominal,
          keterangan: d.keterangan || 'Tanpa keterangan'
        });
      }
    });

    // 2. Cek transaksi funding (OUTSTANDING, PARTIAL, LUNAS)
    const pool = allRecentFunding.length > 0 ? allRecentFunding : fundingDocuments;
    pool.forEach(d => {
      if (d.is_void || d.status === 'VOID' || d.status === 'PENDING') return;
      if (editingDraft && d.index_id === editingDraft.index_id) return;
      const holderId = isWorker ? d.worker_kode : d.employee_kode;
      if (holderId !== form.target_id) return;
      if (d.tanggal !== targetDate) return;
      if (Math.abs((parseFloat(d.nominal) || 0) - targetNominal) < 0.01) {
        if (matches.some(m => m.index_id === d.index_id)) return;
        let statusLabel = d.status;
        if (d.status === 'LUNAS') {
          statusLabel = 'LUNAS (Sudah SPJ)';
        } else if (d.status === 'PARTIAL') {
          statusLabel = 'PARTIAL (Sebagian SPJ)';
        } else if (d.status === 'OUTSTANDING') {
          statusLabel = 'OUTSTANDING (Belum SPJ)';
        }
        matches.push({
          index_id: d.index_id,
          status: d.status,
          statusLabel,
          tanggal: d.tanggal,
          nominal: d.nominal,
          keterangan: d.keterangan || 'Tanpa keterangan'
        });
      }
    });

    return matches;
  }, [form.target_id, form.target_type, form.nominal, form.tanggal, pendingDrafts, allRecentFunding, fundingDocuments, editingDraft]);

  return (
    <div className="space-y-3.5 h-full flex flex-col min-h-0">
      {/* ── HEADER ── */}
      <div className="flex items-center justify-between shrink-0">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Uang Muka Belanja</h2>
          <p className="text-xs text-[var(--color-muted)] mt-0.5">Pencatatan uang muka belanja operasional dan pertanggungjawaban nota belanja — BNK-06</p>
        </div>
        <Button onClick={openCreate} className="shadow-sm">+ Catat Uang Muka Baru</Button>
      </div>

      {/* ── FILTER BAR ── */}
      <div className="bg-[var(--color-bg)] p-3 rounded-xl border border-[var(--color-border)] shadow-sm shrink-0 flex flex-col gap-2.5">
        <div className="flex flex-col md:flex-row md:items-center gap-2.5">
          {/* Incremental Search Box */}
          <div className="flex-1 relative">
            <input
              type="text"
              placeholder="Cari nama pemegang, nomor dokumen, atau keterangan..."
              className={inputClass}
              value={filterName}
              onChange={e => setFilterName(e.target.value)}
            />
            {filterName && (
              <button
                type="button"
                onClick={() => setFilterName('')}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[var(--color-muted)] hover:text-[var(--color-text)] font-bold px-1"
                title="Bersihkan pencarian"
              >
                ✕
              </button>
            )}
          </div>

          {/* Type Filter */}
          <div className="w-full md:w-44">
            <select className={inputClass} value={filterType} onChange={e => setFilterType(e.target.value)}>
              <option value="">Semua Tipe</option>
              <option value="EMPLOYEE">Karyawan</option>
              <option value="WORKER">Pekerja</option>
            </select>
          </div>

          {/* Date Range Start */}
          <div className="w-full md:w-36">
            <input
              type="date"
              className={inputClass}
              value={filterStartDate}
              onChange={e => setFilterStartDate(e.target.value)}
              title="Tanggal Mulai"
            />
          </div>

          {/* Date Range End */}
          <div className="w-full md:w-36">
            <input
              type="date"
              className={inputClass}
              value={filterEndDate}
              onChange={e => setFilterEndDate(e.target.value)}
              title="Tanggal Selesai"
            />
          </div>

          {/* Action & Void Controls */}
          <div className="flex items-center gap-2">
            <Button variant="secondary" onClick={loadRows} title="Muat ulang data dari server">
              Terapkan
            </Button>
            <label className="flex items-center gap-2 px-3 py-2 bg-[var(--color-card)] rounded-lg border border-[var(--color-border)] text-xs font-semibold text-[var(--color-text)] cursor-pointer select-none whitespace-nowrap hover:border-[var(--color-primary)] transition-colors shrink-0">
              <input
                type="checkbox"
                checked={hideVoid}
                onChange={(e) => setHideVoid(e.target.checked)}
                className="w-4 h-4 rounded border-[var(--color-border)] text-primary focus:ring-primary cursor-pointer"
              />
              <span>Sembunyikan VOID</span>
            </label>
          </div>
        </div>

        {/* Date Presets Row */}
        <div className="flex items-center justify-between text-xs text-[var(--color-muted)] pt-1 border-t border-[var(--color-border)]/50">
          <div className="flex items-center gap-2">
            <span className="font-medium">Rentang Cepat:</span>
            <button
              type="button"
              onClick={handleSetThisMonth}
              className={`px-2 py-0.5 rounded text-[11px] font-medium transition-colors cursor-pointer ${
                filterStartDate === getDefaultStartDate() && filterEndDate === today()
                  ? 'bg-[var(--color-primary)] text-white'
                  : 'bg-[var(--color-card)] hover:bg-[var(--color-bg-secondary)] border border-[var(--color-border)]'
              }`}
            >
              Bulan Ini
            </button>
            <button
              type="button"
              onClick={handleSetAllDates}
              className={`px-2 py-0.5 rounded text-[11px] font-medium transition-colors cursor-pointer ${
                !filterStartDate && !filterEndDate
                  ? 'bg-[var(--color-primary)] text-white'
                  : 'bg-[var(--color-card)] hover:bg-[var(--color-bg-secondary)] border border-[var(--color-border)]'
              }`}
            >
              Semua Periode
            </button>
          </div>
          {(filterName || filterType || filterStartDate !== getDefaultStartDate() || filterEndDate !== today() || hideVoid) && (
            <button
              type="button"
              onClick={() => {
                setFilterName('');
                setFilterType('');
                setFilterStartDate(getDefaultStartDate());
                setFilterEndDate(today());
                setHideVoid(false);
              }}
              className="text-[11px] text-[var(--color-red)] hover:underline cursor-pointer"
            >
              Reset Filter
            </button>
          )}
        </div>
      </div>

      {/* ── BANNER ANTREAN DRAFT (JIKA ADA DRAFT) ── */}
      {pendingDrafts.length > 0 && activeTab !== 'drafts' && (
        <div className="bg-amber-500/10 border border-amber-500/30 text-amber-900 dark:text-amber-200 px-4 py-2.5 rounded-xl flex items-center justify-between shrink-0 shadow-xs">
          <div className="flex items-center gap-2 text-xs font-medium">
            <span className="text-base">⏳</span>
            <span>Terdapat <strong>{pendingDrafts.length} draft uang muka</strong> yang belum dicairkan.</span>
          </div>
          <button
            type="button"
            onClick={() => setActiveTab('drafts')}
            className="text-xs font-semibold px-2.5 py-1 bg-amber-500/20 hover:bg-amber-500/30 rounded-lg transition-colors cursor-pointer"
          >
            Buka Antrean Draft →
          </button>
        </div>
      )}

      {/* ── NAVIGATION TABS ── */}
      <div className="flex border-b border-[var(--color-border)] shrink-0 gap-1 overflow-x-auto">
        <button
          type="button"
          className={`px-4 py-2 text-xs font-semibold border-b-2 transition-colors flex items-center gap-1.5 cursor-pointer whitespace-nowrap ${
            activeTab === 'summary'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
          onClick={() => setActiveTab('summary')}
        >
          <span>👥 Ringkasan Pemegang</span>
          <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${activeTab === 'summary' ? 'bg-[var(--color-primary)] text-white' : 'bg-[var(--color-card)] text-[var(--color-muted)] border border-[var(--color-border)]'}`}>
            {displayRows.length}
          </span>
        </button>

        <button
          type="button"
          className={`px-4 py-2 text-xs font-semibold border-b-2 transition-colors flex items-center gap-1.5 cursor-pointer whitespace-nowrap ${
            activeTab === 'funding'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
          onClick={() => setActiveTab('funding')}
        >
          <span>💸 Dokumen Pengisian Dana</span>
          <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${activeTab === 'funding' ? 'bg-[var(--color-primary)] text-white' : 'bg-[var(--color-card)] text-[var(--color-muted)] border border-[var(--color-border)]'}`}>
            {displayedFundingDocuments.length}
          </span>
        </button>

        <button
          type="button"
          className={`px-4 py-2 text-xs font-semibold border-b-2 transition-colors flex items-center gap-1.5 cursor-pointer whitespace-nowrap ${
            activeTab === 'settlement'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
          onClick={() => setActiveTab('settlement')}
        >
          <span>📋 Dokumen Pertanggungjawaban</span>
          <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${activeTab === 'settlement' ? 'bg-[var(--color-primary)] text-white' : 'bg-[var(--color-card)] text-[var(--color-muted)] border border-[var(--color-border)]'}`}>
            {displayedSettlementDocuments.length}
          </span>
        </button>

        <button
          type="button"
          className={`px-4 py-2 text-xs font-semibold border-b-2 transition-colors flex items-center gap-1.5 cursor-pointer whitespace-nowrap ${
            activeTab === 'drafts'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
          onClick={() => setActiveTab('drafts')}
        >
          <span>⏳ Antrean Draft</span>
          <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${
            (displayedPendingDrafts.length + displayedSettlementDrafts.length) > 0
              ? 'bg-amber-500 text-white font-bold'
              : activeTab === 'drafts'
                ? 'bg-[var(--color-primary)] text-white'
                : 'bg-[var(--color-card)] text-[var(--color-muted)] border border-[var(--color-border)]'
          }`}>
            {displayedPendingDrafts.length + displayedSettlementDrafts.length}
          </span>
        </button>
      </div>

      {/* ── TAB CONTENT CONTAINER (WITH DRAWER SUPPORT) ── */}
      <div className="flex flex-col min-h-0 relative flex-1 overflow-hidden">
        {/* TAB 1: RINGKASAN PEMEGANG */}
        {activeTab === 'summary' && (
          <div className="flex flex-col min-h-0 h-full flex-1 gap-3">
            {/* KPI Summary Stats Bar */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 shrink-0">
              <div className="bg-[var(--color-card)] p-3 rounded-xl border border-[var(--color-border)] shadow-xs">
                <div className="text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Saldo Mengambang</div>
                <div className="text-base font-bold font-mono-num text-[var(--color-blue-dark)] mt-0.5">
                  {formatRp(totalSummarySisaMengambang)}
                </div>
                <div className="text-[10px] text-[var(--color-muted)] mt-0.5">Total kas di tangan pemegang</div>
              </div>

              <div className="bg-[var(--color-card)] p-3 rounded-xl border border-[var(--color-border)] shadow-xs">
                <div className="text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Total Pencairan</div>
                <div className="text-base font-bold font-mono-num text-[var(--color-text)] mt-0.5">
                  {formatRp(totalSummaryPencairan)}
                </div>
                <div className="text-[10px] text-[var(--color-muted)] mt-0.5">Akumulasi dana diserahkan</div>
              </div>

              <div className="bg-[var(--color-card)] p-3 rounded-xl border border-[var(--color-border)] shadow-xs">
                <div className="text-[10px] uppercase tracking-wider font-semibold text-[var(--color-red)]">Total Terpakai</div>
                <div className="text-base font-bold font-mono-num text-[var(--color-red)] mt-0.5">
                  {formatRp(totalSummaryTerpakai)}
                </div>
                <div className="text-[10px] text-[var(--color-muted)] mt-0.5">Sudah diselesaikan via SPJ / refund</div>
              </div>

              <div className="bg-[var(--color-card)] p-3 rounded-xl border border-[var(--color-border)] shadow-xs">
                <div className="text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Pemegang Aktif</div>
                <div className="text-base font-bold font-mono-num text-[var(--color-text)] mt-0.5">
                  {displayRows.length} Orang
                </div>
                <div className="text-[10px] text-[var(--color-muted)] mt-0.5">Karyawan / Pekerja terdaftar</div>
              </div>
            </div>

            {/* Master Summary Table */}
            <Card padding="sm" className="flex-1 min-h-0 flex flex-col">
              <DataTable
                columns={columns}
                data={displayRows}
                loading={loading}
                emptyText="Belum ada data pemegang uang muka operasional yang sesuai kriteria filter."
                className="flex-1 min-h-0 overflow-y-auto"
              />
            </Card>
          </div>
        )}

        {/* TAB 2: DOKUMEN PENGISIAN DANA */}
        {activeTab === 'funding' && (
          <div className="flex flex-col min-h-0 h-full flex-1">
            <Card padding="sm" className="flex-1 min-h-0 flex flex-col">
              <div className="flex items-center justify-between mb-2 shrink-0 px-1 pt-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-[var(--color-text)]">
                    Daftar Dokumen Pengisian Dana ({displayedFundingDocuments.length} Dokumen)
                  </span>
                  <span className="text-xs text-[var(--color-muted)]">• Total Aktif:</span>
                  <span className="text-xs font-bold font-mono-num text-[var(--color-text)]">{formatRp(totalFundingNominal)}</span>
                </div>
                {displayedFundingDocuments.some(d => d.status === 'VOID' || d.is_void) && !hideVoid && (
                  <span className="text-xs text-[var(--color-muted)] italic">
                    ({displayedFundingDocuments.filter(d => d.status === 'VOID' || d.is_void).length} voucher BATAL/VOID tidak dihitung)
                  </span>
                )}
                {hideVoid && fundingDocuments.some(d => d.status === 'VOID' || d.is_void) && (
                  <span className="text-xs text-[var(--color-muted)] italic">
                    ({fundingDocuments.filter(d => d.status === 'VOID' || d.is_void).length} transaksi VOID disembunyikan)
                  </span>
                )}
              </div>
              <DataTable
                columns={fundingColumns}
                data={displayedFundingDocuments}
                loading={loading}
                emptyText={hideVoid ? "Tidak ada dokumen aktif (dokumen VOID disembunyikan)." : "Belum ada dokumen pengisian dana."}
                className="flex-1 min-h-0 overflow-y-auto"
              />
            </Card>
          </div>
        )}

        {/* TAB 3: DOKUMEN PERTANGGUNGJAWABAN */}
        {activeTab === 'settlement' && (
          <div className="flex flex-col min-h-0 h-full flex-1">
            <Card padding="sm" className="flex-1 min-h-0 flex flex-col">
              <div className="flex items-center justify-between mb-2 shrink-0 px-1 pt-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-[var(--color-text)]">
                    Daftar Dokumen Pertanggungjawaban ({displayedSettlementDocuments.length} Dokumen)
                  </span>
                  <span className="text-xs text-[var(--color-muted)]">• Total Aktif:</span>
                  <span className="text-xs font-bold font-mono-num text-[var(--color-text)]">{formatRp(totalSettlementNominal)}</span>
                </div>
                <div className="flex items-center gap-2">
                  {displayedSettlementDocuments.some(d => d.status === 'VOID' || d.is_void) && !hideVoid && (
                    <span className="text-xs text-[var(--color-muted)] italic">
                      ({displayedSettlementDocuments.filter(d => d.status === 'VOID' || d.is_void).length} nota BATAL/VOID tidak dihitung)
                    </span>
                  )}
                  {hideVoid && settlementDocuments.some(d => d.status === 'VOID' || d.is_void) && (
                    <span className="text-xs text-[var(--color-muted)] italic">
                      ({settlementDocuments.filter(d => d.status === 'VOID' || d.is_void).length} transaksi VOID disembunyikan)
                    </span>
                  )}
                  <Button size="sm" onClick={handleGlobalCreateSettlement}>
                    + Catat SPJ Baru
                  </Button>
                </div>
              </div>
              <DataTable
                columns={settlementColumns}
                data={displayedSettlementDocuments}
                loading={loading}
                emptyText={hideVoid ? "Tidak ada dokumen aktif (dokumen VOID disembunyikan)." : "Belum ada dokumen pertanggungjawaban."}
                className="flex-1 min-h-0 overflow-y-auto"
              />
            </Card>
          </div>
        )}

        {/* TAB 4: ANTREAN DRAFT */}
        {activeTab === 'drafts' && (
          <div className="flex flex-col min-h-0 h-full flex-1 gap-2">
            <div className="flex items-center gap-2 shrink-0 px-1 pt-1">
              <button
                type="button"
                className={`px-3 py-1.5 text-xs font-semibold rounded-lg border transition-all cursor-pointer flex items-center gap-1.5 ${
                  draftSubTab === 'settlement'
                    ? 'bg-[var(--color-primary)] text-white border-[var(--color-primary)] shadow-xs'
                    : 'bg-[var(--color-card)] text-[var(--color-muted)] border-[var(--color-border)] hover:text-[var(--color-text)]'
                }`}
                onClick={() => setDraftSubTab('settlement')}
              >
                <span>📝 Draf Pertanggungjawaban (SPJ)</span>
                <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${draftSubTab === 'settlement' ? 'bg-white/20 text-white' : 'bg-[var(--color-bg-secondary)] text-[var(--color-muted)]'}`}>
                  {displayedSettlementDrafts.length}
                </span>
              </button>

              <button
                type="button"
                className={`px-3 py-1.5 text-xs font-semibold rounded-lg border transition-all cursor-pointer flex items-center gap-1.5 ${
                  draftSubTab === 'funding'
                    ? 'bg-[var(--color-primary)] text-white border-[var(--color-primary)] shadow-xs'
                    : 'bg-[var(--color-card)] text-[var(--color-muted)] border-[var(--color-border)] hover:text-[var(--color-text)]'
                }`}
                onClick={() => setDraftSubTab('funding')}
              >
                <span>💸 Draf Pencairan Uang Muka</span>
                <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${draftSubTab === 'funding' ? 'bg-white/20 text-white' : 'bg-[var(--color-bg-secondary)] text-[var(--color-muted)]'}`}>
                  {displayedPendingDrafts.length}
                </span>
              </button>
            </div>

            <Card padding="sm" className="flex-1 min-h-0 flex flex-col">
              {draftSubTab === 'settlement' ? (
                <>
                  <div className="flex items-center justify-between mb-2 shrink-0 px-1 pt-1">
                    <span className="text-xs font-semibold text-[var(--color-text)]">
                      Catatan Draf Belanja Lapangan ({displayedSettlementDrafts.length} Draf)
                    </span>
                    <span className="text-[11px] text-[var(--color-muted)]">
                      Catatan kerja draf (belum mengurangi kas resmi dan belum membuat jurnal).
                    </span>
                  </div>
                  <DataTable
                    columns={settlementDraftColumns}
                    data={displayedSettlementDrafts}
                    loading={loading}
                    emptyText="Tidak ada draf pertanggungjawaban."
                    className="flex-1 min-h-0 overflow-y-auto"
                  />
                </>
              ) : (
                <>
                  <div className="flex items-center justify-between mb-2 shrink-0 px-1 pt-1">
                    <span className="text-xs font-semibold text-[var(--color-text)]">
                      Draf Pengisian Uang Muka Menunggu Pencairan ({displayedPendingDrafts.length} Draf)
                    </span>
                  </div>
                  <DataTable
                    columns={pendingColumns}
                    data={displayedPendingDrafts}
                    loading={loading}
                    emptyText="Tidak ada draf pengisian uang muka."
                    className="flex-1 min-h-0 overflow-y-auto"
                  />
                </>
              )}
            </Card>
          </div>
        )}

        {/* ── DETAIL PANEL / DRAWER (ENTITY LEDGER TIMELINE) ── */}
        <div 
          className={`absolute top-0 bottom-0 right-0 bg-[var(--color-card)] border-l border-y border-[var(--color-border)] flex flex-col shadow-[0_0_40px_rgba(0,0,0,0.15)] transition-transform duration-300 z-50 rounded-l-xl ${detailOpen ? 'translate-x-0' : 'translate-x-full'}`}
          style={{ width: `${drawerWidth}px`, maxWidth: '100%' }}
        >
          {/* DRAG HANDLE */}
          <div 
            className="absolute left-0 top-0 bottom-0 w-2 cursor-col-resize hover:bg-[var(--color-blue-light)]/20 z-50 flex items-center justify-center transition-colors group"
            onMouseDown={startResizing}
          >
            <div className="w-1 h-12 bg-[var(--color-border)] rounded-full group-hover:bg-[var(--color-blue-dark)] transition-colors"></div>
          </div>
          
          {/* HEADER PANEL (Nama & Sisa Saldo) */}
          <div className="p-4 border-b border-[var(--color-border)] flex justify-between items-center bg-[var(--color-card)] shrink-0 rounded-tl-xl">
            <div>
               <h3 className="text-lg font-bold text-[var(--color-text)]">{detailTarget?.nama || ''}</h3>
               <span className="text-sm font-medium text-[var(--color-blue-dark)]">Belum Dipertanggungjawabkan: {formatRp((detailTarget?.total_nominal || 0) - (detailTarget?.total_terpakai || 0))}</span>
            </div>
            <div className="flex gap-2">
              <Button variant="secondary" size="sm" onClick={handleExportCSV}>Cetak CSV</Button>
              <button onClick={closeDetail} className="text-[var(--color-muted)] hover:text-[var(--color-red)] text-xl font-bold px-2 cursor-pointer">
                 &times;
              </button>
            </div>
          </div>

          {/* DAFTAR TRANSAKSI (ENTITY TIMELINE) */}
          <div className="flex-1 overflow-y-auto p-4 custom-scrollbar bg-[var(--color-card)] min-h-0">
             {detailLoading && detailLines.length === 0 ? <div className="text-center p-4 text-xs text-[var(--color-muted)]">Memuat...</div> : (
               <ul className="space-y-4 relative pb-20 bg-[var(--color-card)]">
                  {detailLines.map((trx, idx) => (
                     <li key={idx} className="flex gap-3 relative">
                        {/* Visual Node: Biru untuk 'in', Merah/Hijau untuk 'out' */}
                        <div className="w-8 flex flex-col items-center">
                           <div className={`w-3 h-3 rounded-full shrink-0 z-10 ${trx.tipe === 'in' ? 'bg-[var(--color-blue-dark)]' : 'bg-[var(--color-green-dark)]'}`} />
                           {idx !== detailLines.length - 1 && (
                              <div className="w-px bg-[var(--color-border)] flex-1 my-1 absolute top-3 bottom-[-16px] left-[15px]" />
                           )}
                        </div>
                        <div className="flex-1 pb-2">
                           <div className="flex justify-between items-start">
                              <span className="font-semibold text-xs tracking-wide">{trx.referensi}</span>
                              <span className={`font-bold text-sm ${trx.tipe === 'in' ? 'text-[var(--color-blue-dark)]' : 'text-[var(--color-green-dark)]'}`}>
                                 {trx.tipe === 'in' ? '+' : '-'}{formatRp(trx.nominal)}
                              </span>
                           </div>
                           <div className="text-[10px] uppercase font-bold text-[var(--color-muted)] mt-0.5">{formatDate(trx.tanggal)}</div>
                           <div className="text-sm mt-1">
                              {trx.keterangan}
                              {trx.tipe === 'in' && trx.sumber_nama && (
                                 <span className="ml-2 inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)]">
                                    Sumber: {trx.sumber_nama}
                                 </span>
                              )}
                              {trx.keterangan?.includes('Refund Fisik') && (
                                 <span className={`ml-2 inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold ${trx.is_reconciled === 0 ? 'bg-[var(--color-amber-light)] text-[var(--color-warning)]' : 'bg-[var(--color-green-light)] text-[var(--color-success)]'}`}>
                                    {trx.is_reconciled === 0 ? '⏳ Menunggu Validasi Bank' : '✅ Tervalidasi'}
                                 </span>
                              )}
                           </div>
                        </div>
                     </li>
                  ))}
               </ul>
             )}
             {detailHasMore && displayLedgerRows.length > 0 && (
                <div className="p-4 flex justify-center mt-4">
                  <Button variant="secondary" size="sm" onClick={handleLoadMore}>Muat Lebih Banyak</Button>
                </div>
             )}
          </div>
          
          {/* ACTION BAR / FOOTER (SPJ & REFUND GLOBAL) */}
          <div className="p-4 border-t border-[var(--color-border)] bg-[var(--color-card)] shrink-0 flex justify-between items-center rounded-bl-xl gap-2">
            <Button 
              size="sm"
              disabled={((detailTarget?.total_nominal || 0) - (detailTarget?.total_terpakai || 0)) <= 0}
              onClick={() => openSettlementForHolder(detailTarget)}
              title="Catat SPJ pengeluaran nota untuk pemegang ini"
            >
              + Catat SPJ
            </Button>
            <Button 
              variant="secondary" 
              size="sm"
              disabled={((detailTarget?.total_nominal || 0) - (detailTarget?.total_terpakai || 0)) <= 0}
              onClick={() => {
                  loadBankData();
                  setRefundNominal('');
                  setRefundAkun('');
                  setRefundBankIndex('');
                  setRefundModalVisible(true);
              }}
            >
              Kembalikan Sisa Kas
            </Button>
          </div>
        </div>
      </div>

      {/* MODAL GLOBAL REFUND */}
      {refundModalVisible && (
         <Modal isOpen={true} onClose={() => setRefundModalVisible(false)} title={`Refund Sisa Kas — ${detailTarget?.nama}`} size="md"
            footer={
                <div className="flex justify-end gap-2 w-full">
                    <Button variant="secondary" onClick={() => setRefundModalVisible(false)}>Batal</Button>
                    <Button onClick={submitGlobalRefund}>Simpan & Potong Sisa</Button>
                </div>
            }
         >
            <div className="space-y-4">
                <div className="bg-[var(--color-blue-light)] p-3 rounded-md text-sm text-[var(--color-blue-dark)] border border-[var(--color-border)]">
                    Sisa uang mengambang saat ini adalah: <strong>{formatRp((detailTarget?.total_nominal || 0) - (detailTarget?.total_terpakai || 0))}</strong>. Refund ini akan memotong dokumen yang masih aktif secara otomatis (Auto-Drain).
                </div>
                <div>
                    <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Pilih Rekening Tujuan *</label>
                    <select className={inputClass} value={refundAkun} onChange={e => {
                        setRefundAkun(e.target.value);
                        setRefundBankIndex('');
                    }}>
                        <option value="">-- Pilih Akun Penerima Refund --</option>
                        {activeBanks.map(b => (
                            <option key={b.id} value={b.coa_kode}>{b.bank_nama} - {b.no_rekening} ({b.nama_rekening})</option>
                        ))}
                    </select>
                </div>
                <div>
                    <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Pilih Mutasi Bank Masuk</label>
                    <SearchableSelect
                      disabled={!refundAkun}
                      value={refundAkun ? (refundBankIndex || '') : ''}
                      onChange={(val) => {
                        setRefundBankIndex(val || '');
                        const stmt = bankStatements.find(s => s.index_id === val);
                        if (stmt && (!refundNominal || parseFloat(refundNominal) === 0)) {
                          setRefundNominal(String(stmt.nominal));
                        }
                      }}
                      placeholder={!refundAkun ? "-- Pilih Rekening Tujuan Terlebih Dahulu --" : "-- Tanpa Tautan Rekening Koran (Manual) --"}
                      options={[
                        { value: '', label: '-- Tanpa Tautan Rekening Koran (Manual) --' },
                        ...bankStatements.filter(bs => {
                          const bank = activeBanks.find(b => b.coa_kode === refundAkun);
                          return bank && bs.account_id === bank.id && bs.arah === 'CR';
                        }).map(bs => ({
                          value: bs.index_id,
                          label: `${formatDate(bs.tanggal)} - ${bs.keterangan} - ${formatRp(bs.nominal)}`
                        }))
                      ]}
                    />
                </div>
                <div>
                    <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Nominal (Rp) *</label>
                    <CurrencyInput min="0" step="any" className={`${inputClass} font-mono-num font-semibold text-[var(--color-blue-dark)]`}
                        value={refundNominal} placeholder="0"
                        onChange={(e) => setRefundNominal(e.target.value)} />
                </div>
            </div>
         </Modal>
      )}

      {/* ── Modal: Catat Uang Muka (UI/UX Pro Max & True ERP UX — Static Dimensions & Zero Layout Shift) ── */}
      <Modal isOpen={createOpen} onClose={closeCreate} title={editingDraft ? 'Edit Draft Uang Muka' : 'Catat Uang Muka Operasional'} size="lg" closeOnBackdrop={false}
        footer={
          <div className="flex gap-2 justify-end w-full">
            <Button variant="secondary" onClick={closeCreate}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={saving}>{editingDraft ? 'Simpan Perubahan' : 'Simpan Transaksi'}</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
          <div className="w-full h-[535px] min-h-[535px] max-h-[535px] grid grid-cols-1 md:grid-cols-2 gap-5 select-none">
            {/* KOLOM KIRI: DATA PENGAJUAN & PENERIMA */}
            <div className="h-full flex flex-col justify-between bg-[var(--color-bg)] p-4 rounded-xl border border-[var(--color-border)] shadow-sm overflow-y-auto pr-2">
              <div className="space-y-3">
                <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-text)] border-b border-[var(--color-border)] pb-2">
                  1. Penerima & Kebutuhan Uang Muka
                </h4>
                
                <div>
                  <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Tipe Pemegang Kas *</label>
                  <div className="flex bg-[var(--color-border)] p-1 rounded-lg">
                    <button type="button" 
                      onClick={() => setForm(p => ({ ...p, target_type: 'WORKER', target_id: '' }))}
                      className={`flex-1 py-1.5 text-xs font-semibold rounded-md transition-all ${form.target_type === 'WORKER' ? 'bg-[var(--color-card)] shadow-sm text-[var(--color-text)]' : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'}`}>
                      👷 Pekerja Lapangan
                    </button>
                    <button type="button" 
                      onClick={() => setForm(p => ({ ...p, target_type: 'EMPLOYEE', target_id: '' }))}
                      className={`flex-1 py-1.5 text-xs font-semibold rounded-md transition-all ${form.target_type === 'EMPLOYEE' ? 'bg-[var(--color-card)] shadow-sm text-[var(--color-text)]' : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'}`}>
                      👔 Karyawan Kantor
                    </button>
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
                    Nama {form.target_type === 'WORKER' ? 'Pekerja' : 'Karyawan'} *
                  </label>
                  <SearchableSelect
                    value={form.target_id}
                    onChange={(val) => setForm(p => ({ ...p, target_id: val }))}
                    placeholder={`-- Cari Nama / Kode ${form.target_type === 'WORKER' ? 'Pekerja' : 'Karyawan'} --`}
                    options={holderOptions}
                  />
                  {/* Slot tetap untuk indikator saldo mengambang (mencegah layout shift) */}
                  <div className="mt-1.5 px-2.5 py-1.5 rounded-lg bg-[var(--color-card)] border border-[var(--color-border)] text-xs flex items-center justify-between min-h-[30px] h-[30px]">
                    <div className="flex items-center gap-1.5">
                      <span className="text-[var(--color-muted)] text-[11px]">Sisa Uang Dipegang Saat Ini:</span>
                      <span className="text-[9px] px-1.5 py-0.2 rounded bg-blue-500/10 text-blue-600 dark:text-blue-400 font-semibold uppercase tracking-wider" title="Saldo kumulatif global up-to-date seluruh transaksi terbuka tanpa cut-off tanggal">UP TO DATE</span>
                    </div>
                    <span className={`font-mono-num font-bold ${selectedHolderBalance > 0 ? 'text-[var(--color-warning)]' : 'text-[var(--color-text)]'}`}>
                      {form.target_id ? formatRp(selectedHolderBalance) : '— Belum dipilih —'}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Tanggal *</label>
                    <input type="date" className={inputClass} value={form.tanggal}
                      onChange={(e) => setForm(p => ({ ...p, tanggal: e.target.value }))} />
                  </div>
                  <div>
                    <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Nominal (Rp) *</label>
                    <CurrencyInput min="0" step="any" className={`${inputClass} font-mono-num font-bold text-base text-[var(--color-blue-dark)]`}
                      value={form.nominal} placeholder="0"
                      onChange={(e) => setForm(p => ({ ...p, nominal: e.target.value }))} />
                  </div>
                </div>

                {/* Preset Nominal Cepat */}
                <div>
                  <div className="text-[10px] uppercase font-semibold text-[var(--color-muted)] mb-1">Pilihan Nominal Cepat:</div>
                  <div className="flex flex-wrap gap-1.5">
                    {NOMINAL_PRESETS.map(preset => (
                      <button key={preset} type="button" onClick={() => setForm(p => ({ ...p, nominal: String(preset) }))}
                        className="px-2 py-0.5 rounded text-[11px] font-medium bg-[var(--color-card)] hover:bg-[var(--color-border)] border border-[var(--color-border)] text-[var(--color-text)] transition-colors">
                        {preset >= 1000000 ? `${preset / 1000000} Jt` : `${preset / 1000} Rb`}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Keterangan / Keperluan</label>
                  <input type="text" className={inputClass} value={form.keterangan} placeholder="Contoh: Operasional Proyek, Kasbon Belanja..."
                    onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))} />
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    {KETERANGAN_TAGS.map(tag => (
                      <button key={tag} type="button" onClick={() => setForm(p => ({ ...p, keterangan: tag }))}
                        className="px-1.5 py-0.5 rounded text-[10px] bg-[var(--color-card)] hover:bg-[var(--color-border)] border border-[var(--color-border)] text-[var(--color-muted)] hover:text-[var(--color-text)]">
                        +{tag}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Banner Peringatan Duplikasi Lembut (Poka-Yoke UI) */}
                {duplicateMatches.length > 0 && (
                  <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-950 dark:text-amber-100 text-xs flex flex-col gap-1.5 animate-fadeIn">
                    <div className="flex items-center gap-1.5 font-bold text-amber-800 dark:text-amber-300">
                      <span className="text-sm">⚠️</span>
                      <span>Perhatian: Transaksi Serupa Ditemukan ({duplicateMatches.length})</span>
                    </div>
                    <p className="text-[11px] leading-tight text-amber-900/90 dark:text-amber-200/90">
                      Pemegang ini sudah memiliki uang muka dengan nominal yang sama pada tanggal {formatDate(form.tanggal)}:
                    </p>
                    <div className="space-y-1">
                      {duplicateMatches.slice(0, 2).map(m => (
                        <div key={m.index_id} className="flex items-center justify-between bg-[var(--color-bg)]/80 px-2 py-1 rounded border border-amber-500/20 text-[11px]">
                          <div className="flex items-center gap-1.5 truncate max-w-[210px]">
                            <span className="font-mono-num font-semibold text-[var(--color-text)]">{m.index_id}</span>
                            <span className="text-[var(--color-muted)] truncate">• {m.keterangan}</span>
                          </div>
                          <span className={`px-1.5 py-0.2 rounded text-[9px] font-bold tracking-wider uppercase ${
                            m.status === 'DRAFT'
                              ? 'bg-amber-500/20 text-amber-700 dark:text-amber-300'
                              : m.status === 'LUNAS'
                                ? 'bg-emerald-500/20 text-emerald-700 dark:text-emerald-300'
                                : 'bg-blue-500/20 text-blue-700 dark:text-blue-300'
                          }`}>
                            {m.statusLabel}
                          </span>
                        </div>
                      ))}
                      {duplicateMatches.length > 2 && (
                        <div className="text-[10px] text-amber-700 dark:text-amber-400 italic">
                          + {duplicateMatches.length - 2} transaksi lainnya dengan nominal & tanggal sama
                        </div>
                      )}
                    </div>
                    <div className="text-[10px] text-amber-800/80 dark:text-amber-300/80 italic">
                      💡 Jika ini pengeluaran operasional tambahan di hari yang sama, Anda tetap dapat melanjutkan penyimpanan.
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* KOLOM KANAN: METODE PENCAIRAN & SUMBER DANA (1 LAPIS FLAG DENGAN PROGRESSIVE DISCLOSURE) */}
            <div className="h-full flex flex-col justify-between bg-[var(--color-bg)] p-4 rounded-xl border border-[var(--color-border)] shadow-sm overflow-y-auto pr-2">
              <div className="space-y-3">
                <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-text)] border-b border-[var(--color-border)] pb-2">
                  2. Metode Pencairan & Sumber Dana
                </h4>

                {/* 1 Lapis Flag: Cairkan Langsung vs Draft */}
                {!editingDraft ? (
                  <label 
                    className={`p-3 rounded-xl border cursor-pointer select-none transition-all flex items-center justify-between ${
                      form.is_direct_disburse 
                        ? 'bg-[var(--color-blue-light)] border-[var(--color-primary)] ring-1 ring-[var(--color-primary)]' 
                        : 'bg-[var(--color-card)] border-[var(--color-border)] hover:border-[var(--color-muted)]'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 overflow-hidden">
                      <input 
                        type="checkbox" 
                        checked={form.is_direct_disburse} 
                        onChange={(e) => {
                          const checked = e.target.checked;
                          setForm(p => ({ 
                            ...p, 
                            is_direct_disburse: checked,
                            bank_account_kode: checked ? p.bank_account_kode : '',
                            ref_bank_index: null,
                            sumber_coa_kode: ''
                          }));
                        }}
                        className="w-4 h-4 rounded text-[var(--color-blue-dark)] cursor-pointer shrink-0 ml-1"
                      />
                      <div className="overflow-hidden">
                        <span className="text-xs font-bold text-[var(--color-text)] block truncate">
                          ⚡ Cairkan Langsung (Uang Keluar Hari Ini)
                        </span>
                        <p className="text-[10px] text-[var(--color-muted)] mt-0.5 leading-tight truncate">
                          {form.is_direct_disburse 
                            ? 'Kas/Bank berkurang & saldo uang mengambang langsung bertambah.' 
                            : 'Tidak dicentang = otomatis tersimpan sebagai Pengajuan (DRAFT).'}
                        </p>
                      </div>
                    </div>
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full shrink-0 tracking-wider ml-2 ${
                      form.is_direct_disburse 
                        ? 'bg-[var(--color-blue-dark)] text-white' 
                        : 'bg-[var(--color-border)] text-[var(--color-muted)]'
                    }`}>
                      {form.is_direct_disburse ? 'CAIR LANGSUNG' : 'DRAFT'}
                    </span>
                  </label>
                ) : (
                  <div className="p-2.5 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] flex items-center justify-between">
                    <div>
                      <span className="text-xs font-bold text-[var(--color-text)] block">📝 Mode Edit Draft Voucher</span>
                      <p className="text-[10px] text-[var(--color-muted)] mt-0.5">Perubahan rincian pengajuan voucher sebelum dicairkan kasir.</p>
                    </div>
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[var(--color-border)] text-[var(--color-muted)]">
                      DRAFT
                    </span>
                  </div>
                )}

                {/* Info Jika Masuk DRAFT (Tidak Dicentang) */}
                {!form.is_direct_disburse && (
                  <div className="p-3 rounded-xl bg-blue-500/5 border border-blue-500/20 text-xs text-[var(--color-muted)] flex items-start gap-2.5 animate-fadeIn">
                    <span className="text-base shrink-0">📝</span>
                    <div className="leading-relaxed">
                      <span className="font-semibold text-[var(--color-text)]">Status Otomatis: DRAFT.</span> Uang kas/bank belum berkurang. Kasir akan memilih rekening kas/bank saat pencairan dana disetujui di meja kasir.
                    </div>
                  </div>
                )}

                {/* Bagian Sumber Dana Kas/Bank (HANYA MUNCUL JIKA TERCEMTANG CAIR LANGSUNG) */}
                {form.is_direct_disburse && (
                  <div className="p-3 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] space-y-3 animate-fadeIn">
                    <div>
                      <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
                        Sumber Dana Kas/Bank *
                      </label>
                      <select 
                        className={inputClass}
                        value={form.bank_account_kode} 
                        onChange={(e) => {
                          const bKode = e.target.value;
                          const bObj = activeBanks.find(b => b.kode === bKode);
                          setForm(p => ({ ...p, bank_account_kode: bKode, sumber_coa_kode: bObj ? bObj.coa_kode : '', ref_bank_index: null }));
                        }}
                      >
                        <option value="">💵 Ambil dari Laci Kas Utama (Tunai)</option>
                        {activeBanks.map(b => (
                          <option key={b.kode || b.id} value={b.kode}>
                            🏦 {b.bank_nama} - {b.no_rekening} ({b.nama_rekening})
                          </option>
                        ))}
                      </select>
                    </div>

                    {form.bank_account_kode && (
                      <div>
                        <div className="flex justify-between items-center mb-1">
                          <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                            Tautan Mutasi Bank Keluar (Rekening Koran)
                          </label>
                          <span className="text-[10px] font-bold text-[var(--color-muted)]">
                            {availableBankStatements.length} mutasi tersedia
                          </span>
                        </div>
                        <SearchableSelect
                          value={form.ref_bank_index || ''}
                          onChange={(val) => {
                            const stmt = bankStatements.find(s => s.index_id === val);
                            setForm(p => ({
                              ...p,
                              ref_bank_index: val || null,
                              nominal: (!p.nominal || parseFloat(p.nominal) === 0) && stmt ? String(stmt.nominal) : p.nominal
                            }));
                          }}
                          placeholder={availableBankStatements.length === 0 ? "-- Belum ada mutasi staging bank --" : "-- Tanpa Tautan Rekening Koran (Manual) --"}
                          options={[
                            { value: '', label: '-- Tanpa Tautan Rekening Koran (Manual) --' },
                            ...availableBankStatements.map(bs => ({
                              value: bs.index_id,
                              label: `${formatDate(bs.tanggal)} • ${bs.keterangan} • ${formatRp(bs.nominal)}`
                            }))
                          ]}
                        />
                      </div>
                    )}

                    {/* Status Mutasi */}
                    <div className="text-[10px] text-[var(--color-muted)]">
                      {!form.bank_account_kode ? (
                        <span>💵 Uang diambil dari Laci Kas Utama secara tunai (tanpa mutasi bank).</span>
                      ) : selectedStatement ? (
                        <div className="flex items-center justify-between">
                          <span>
                            Tgl mutasi: {formatDate(selectedStatement.tanggal)}{' '}
                            {selectedStatement.tanggal !== form.tanggal && (
                              <button type="button" onClick={() => setForm(p => ({ ...p, tanggal: selectedStatement.tanggal }))} className="text-[var(--color-blue-dark)] font-semibold hover:underline ml-1">
                                (Samakan)
                              </button>
                            )}
                          </span>
                          <span>
                            {parseFloat(form.nominal) === selectedStatement.nominal ? (
                              <span className="text-[var(--color-success)] font-semibold">✅ Cocok</span>
                            ) : (
                              <span className="text-[var(--color-warning)] font-semibold">⚠️ Beda nominal</span>
                            )}
                          </span>
                        </div>
                      ) : (
                        <span>ℹ️ Pengeluaran transfer dicatat manual tanpa tautan mutasi rekening koran.</span>
                      )}
                    </div>
                  </div>
                )}
              </div>

              {/* Slot 3: Live Summary Card (Tinggi Statis 155px) */}
              <div className="h-[155px] min-h-[155px] p-2.5 rounded-xl bg-[var(--color-card)] border border-[var(--color-border)] text-xs flex flex-col justify-between">
                <div className="flex justify-between items-center border-b border-[var(--color-border)] pb-1">
                  <span className="font-bold text-[11px] uppercase tracking-wider text-[var(--color-text)]">
                    Ringkasan Transaksi
                  </span>
                  {duplicateMatches.length > 0 && (
                    <span className="text-[9px] px-1.5 py-0.2 rounded bg-amber-500/15 text-amber-600 dark:text-amber-400 font-bold uppercase tracking-wider" title="Ditemukan transaksi lain dengan pemegang, tanggal, dan nominal yang sama">
                      ⚠️ Serupa ({duplicateMatches.length})
                    </span>
                  )}
                </div>
                <div className="flex justify-between items-center text-[11px]">
                  <span className="text-[var(--color-muted)]">Penerima:</span>
                  <span className="font-semibold text-[var(--color-text)] truncate max-w-[200px]">
                    {form.target_type === 'EMPLOYEE' ? employees.find(e => e.kode === form.target_id)?.nama : workers.find(w => w.kode === form.target_id)?.nama || '-'}
                  </span>
                </div>
                <div className="flex justify-between items-center text-[11px]">
                  <span className="text-[var(--color-muted)]">Nominal Kas:</span>
                  <span className="font-bold font-mono-num text-[var(--color-blue-dark)]">{formatRp(parseFloat(form.nominal) || 0)}</span>
                </div>
                <div className="flex justify-between items-center text-[11px]">
                  <span className="text-[var(--color-muted)]">Status Voucher:</span>
                  <span className={`font-semibold ${!form.is_direct_disburse ? 'text-[var(--color-warning)]' : 'text-[var(--color-success)]'}`}>
                    {!form.is_direct_disburse ? '📝 DRAFT (Menunggu Kasir)' : '⚡ CAIR LANGSUNG (Keluar Hari Ini)'}
                  </span>
                </div>
                <div className="flex justify-between items-center text-[11px]">
                  <span className="text-[var(--color-muted)]">Sumber Dana:</span>
                  <span className="text-[var(--color-text)] font-medium truncate max-w-[200px]">
                    {!form.is_direct_disburse 
                      ? 'Ditetapkan Kasir saat Cair' 
                      : form.bank_account_kode 
                        ? `Transfer ${activeBanks.find(b => b.kode === form.bank_account_kode)?.bank_nama || 'Bank'}` 
                        : 'Laci Kas Utama (Tunai)'}
                  </span>
                </div>
                <div className="flex justify-between items-center pt-1 border-t border-[var(--color-border)] text-[11px] font-semibold">
                  <span className="text-[var(--color-muted)]">Estimasi Saldo Mengambang:</span>
                  <span className="font-mono-num text-[var(--color-text)]">
                    {formatRp(selectedHolderBalance + (parseFloat(form.nominal) || 0))}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </fieldset>
      </Modal>

      {/* ── Modal: Pencairan Draft (Layout Statis Tanpa Perubahan Besaran) */}
      {disburseModalVisible && (
         <Modal isOpen={true} onClose={() => setDisburseModalVisible(false)} title={`Cairkan Uang Muka`} size="md"
            footer={
                <div className="flex justify-end gap-2 w-full">
                    <Button variant="secondary" onClick={() => setDisburseModalVisible(false)}>Batal</Button>
                    <Button onClick={submitDisburse} loading={disbursing} disabled={disbursing}>Konfirmasi Pencairan</Button>
                </div>
            }
         >
            <div className="space-y-4">
                <div className="bg-[var(--color-blue-light)] p-3 rounded-md text-sm text-[var(--color-blue-dark)] border border-[var(--color-border)]">
                    Keterangan: <strong>{disburseTarget?.keterangan}</strong><br />
                    Nominal yang dicairkan: <strong>{formatRp(disburseTarget?.nominal)}</strong>.
                </div>
                <div>
                    <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Pilih Rekening Sumber</label>
                    <select className={inputClass} value={disburseBankKode} onChange={e => {
                        setDisburseBankKode(e.target.value);
                        setDisburseBankIndex('');
                    }}>
                        <option value="">💵 Ambil dari Laci Kas Utama (Tunai)</option>
                        {activeBanks.map(b => (
                            <option key={b.kode || b.id} value={b.kode}>{b.bank_nama} - {b.no_rekening} ({b.nama_rekening})</option>
                        ))}
                    </select>
                </div>
                <div>
                    <div className="flex justify-between items-center mb-1">
                        <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                            Tautan Mutasi Bank Keluar (Rekening Koran)
                        </label>
                        {disburseBankKode && (
                            <span className="text-[10px] text-[var(--color-muted)] font-semibold">
                                {bankStatements.filter(bs => {
                                    const bank = activeBanks.find(b => b.kode === disburseBankKode);
                                    return bank && bs.account_id === bank.id && bs.arah === 'DB';
                                }).length} mutasi tersedia
                            </span>
                        )}
                    </div>
                    <SearchableSelect
                        disabled={!disburseBankKode}
                        value={disburseBankKode ? (disburseBankIndex || '') : ''}
                        onChange={(val) => setDisburseBankIndex(val || '')}
                        placeholder={!disburseBankKode ? "-- Khusus Pembayaran Transfer Bank (Laci Kas Tanpa Mutasi) --" : "-- Tanpa Tautan Rekening Koran (Manual) --"}
                        options={[
                            { value: '', label: '-- Tanpa Tautan Rekening Koran (Manual) --' },
                            ...bankStatements.filter(bs => {
                                const bank = activeBanks.find(b => b.kode === disburseBankKode);
                                return bank && bs.account_id === bank.id && bs.arah === 'DB';
                            }).map(bs => ({
                                value: bs.index_id,
                                label: `${formatDate(bs.tanggal)} - ${bs.keterangan} - ${formatRp(bs.nominal)}`
                            }))
                        ]}
                    />
                </div>
            </div>
         </Modal>
      )}

      {/* ── Modal Pertanggungjawaban Kas Kecil (SPJ) ── */}
      <Modal
        isOpen={settlementOpen}
        onClose={() => !settlementSaving && setSettlementOpen(false)}
        title="Pertanggungjawaban Uang Muka (SPJ Kas Kecil)"
        size="full"
        fullHeight={true}
        closeOnBackdrop={false}
        footer={
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 w-full">
            <div className="flex items-center gap-3 text-xs">
              <span className="text-[var(--color-muted)]">
                Total Belanja: <strong className="font-mono-num text-sm text-[var(--color-text)]">{formatRp(settlementTotal)}</strong>
              </span>
              <span className="text-[var(--color-border)]">|</span>
              <span className={remainingBalance < 0 ? 'text-red-600 font-semibold' : 'text-[var(--color-muted)]'}>
                {remainingBalance < 0 ? 'Defisit Melebihi Plafon: ' : 'Sisa Kas Pemegang: '}
                <strong className={`font-mono-num text-sm ${remainingBalance < 0 ? 'text-red-600' : 'text-emerald-700 dark:text-emerald-400'}`}>
                  {formatRp(Math.abs(remainingBalance))}
                </strong>
              </span>
            </div>
            <div className="flex items-center justify-end gap-2">
              <Button variant="secondary" onClick={() => setSettlementOpen(false)} disabled={settlementSaving}>
                Batal
              </Button>
              <Button
                variant="secondary"
                onClick={() => submitSettlement(true)}
                loading={settlementSaving}
                title="Simpan sebagai catatan kerja draf tanpa memposting jurnal dan tanpa memotong kas resmi"
                className="border-amber-500/40 text-amber-700 dark:text-amber-300 hover:bg-amber-500/10"
              >
                💾 Simpan Draf
              </Button>
              <Button
                onClick={() => submitSettlement(false)}
                loading={settlementSaving}
                disabled={isSettlementSubmitDisabled}
                className={isSettlementSubmitDisabled ? 'opacity-50 cursor-not-allowed' : ''}
                title="Posting langsung (no draft / nd) ke buku kas dan jurnal umum"
              >
                Posting Pertanggungjawaban (nd)
              </Button>
            </div>
          </div>
        }
      >
        <div className="flex flex-col flex-1 min-h-0 gap-3.5 w-full">
          {/* ── Bilah Konteks Finansial & Parameter Dokumen ── */}
          <div className="shrink-0 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-xl p-3.5 shadow-sm space-y-3">
            {/* Baris 1: Rujukan & Pemegang + 3 KPI Finansial */}
            <div className="flex flex-wrap items-center justify-between gap-3">
              {/* Identitas Dokumen & Pemegang */}
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="text-[11px] uppercase tracking-wider font-bold text-[var(--color-muted)]">
                  Rujukan Kas:
                </span>
                <span className="px-2.5 py-1 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-md font-mono-num font-bold text-xs text-[var(--color-text)]">
                  {settlementTarget?.index_id || '-'}
                </span>
                <span className="text-[var(--color-border)]">|</span>
                <span className="text-[11px] uppercase tracking-wider font-bold text-[var(--color-muted)]">
                  Pemegang Kas Kecil:
                </span>
                <select
                  className="px-2.5 py-1 bg-blue-500/10 border border-blue-500/30 text-blue-800 dark:text-blue-200 rounded-md font-semibold text-xs focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
                  value={
                    settlementTarget
                      ? `${settlementTarget.employee_kode ? 'EMPLOYEE' : 'WORKER'}:${settlementTarget.employee_kode || settlementTarget.worker_kode}`
                      : ''
                  }
                  onChange={(e) => handleSelectSettlementHolder(e.target.value)}
                  disabled={settlementSaving}
                  title="Pilih pemegang kas kecil yang mempertanggungjawabkan belanja"
                >
                  {eligibleHolders.map((h) => {
                    const key = `${h.target_type}:${h.employee_kode || h.worker_kode}`;
                    const avail = parseFloat(h.sisa_saldo_global ?? h.sisa_saldo ?? ((parseFloat(h.total_nominal) || 0) - (parseFloat(h.total_terpakai) || 0)));
                    return (
                      <option key={key} value={key}>
                        👤 {h.nama} ({h.employee_kode || h.worker_kode}) — Saldo: {formatRp(avail)}
                      </option>
                    );
                  })}
                  {settlementTarget && !eligibleHolders.some(h => (h.employee_kode || h.worker_kode) === (settlementTarget.employee_kode || settlementTarget.worker_kode)) && (
                    <option value={`${settlementTarget.employee_kode ? 'EMPLOYEE' : 'WORKER'}:${settlementTarget.employee_kode || settlementTarget.worker_kode}`}>
                      👤 {settlementHolderInfo?.nama || holderName(settlementTarget)} ({settlementTarget.employee_kode || settlementTarget.worker_kode})
                    </option>
                  )}
                </select>
              </div>

              {/* 3 KPI Finansial Horizontal */}
              <div className="flex items-center gap-2 sm:gap-3">
                <div className="px-3 py-1 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg text-right">
                  <div className="text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                    Plafon Kas
                  </div>
                  <div className="text-sm font-bold font-mono-num text-[var(--color-text)]">
                    {formatRp(holderAvailableBalance)}
                  </div>
                </div>

                <div className="px-3 py-1 bg-[var(--color-bg-secondary)] border border-[var(--color-border)] rounded-lg text-right">
                  <div className="text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
                    Total Belanja SPJ
                  </div>
                  <div className={`text-sm font-bold font-mono-num ${settlementTotal > holderAvailableBalance ? 'text-red-600' : 'text-[var(--color-blue-dark)]'}`}>
                    {formatRp(settlementTotal)}
                  </div>
                </div>

                <div className={`px-3 py-1 rounded-lg border text-right ${remainingBalance < 0 ? 'bg-red-500/10 border-red-500/30' : 'bg-emerald-500/10 border-emerald-500/30'}`}>
                  <div className={`text-[10px] uppercase tracking-wider font-semibold ${remainingBalance < 0 ? 'text-red-600 dark:text-red-400' : 'text-emerald-700 dark:text-emerald-300'}`}>
                    {remainingBalance < 0 ? 'Defisit Melebihi Plafon' : 'Sisa Kas Setelah SPJ'}
                  </div>
                  <div className={`text-sm font-bold font-mono-num ${remainingBalance < 0 ? 'text-red-600 dark:text-red-400' : 'text-emerald-700 dark:text-emerald-300'}`}>
                    {remainingBalance < 0 ? `- ${formatRp(Math.abs(remainingBalance))}` : formatRp(remainingBalance)}
                  </div>
                </div>
              </div>
            </div>

            {/* Baris 2: Form Input Dokumen */}
            <div className="grid grid-cols-1 md:grid-cols-12 gap-3 pt-2.5 border-t border-[var(--color-border)] items-center">
              <div className="md:col-span-3">
                <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
                  Tgl Pertanggungjawaban
                </label>
                <input
                  type="date"
                  className={tableInputClass}
                  value={settlementForm.tanggal}
                  onChange={(e) => setSettlementForm(current => ({ ...current, tanggal: e.target.value }))}
                />
              </div>
              <div className="md:col-span-9">
                <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
                  Keterangan Umum Dokumen
                </label>
                <input
                  type="text"
                  className={tableInputClass}
                  placeholder="Contoh: Pertanggungjawaban belanja operasional & logistik lapangan"
                  value={settlementForm.keterangan}
                  onChange={(e) => setSettlementForm(current => ({ ...current, keterangan: e.target.value }))}
                />
              </div>
            </div>
          </div>

          {/* ── Banner Peringatan Over-Limit / Validasi ── */}
          {remainingBalance < 0 && (
            <div className="shrink-0 p-2.5 bg-red-500/10 border border-red-500/30 rounded-lg flex items-center gap-2.5 text-xs text-red-700 dark:text-red-300">
              <span className="text-base leading-none">⚠️</span>
              <div className="flex-1">
                <strong>Plafon Terlampaui:</strong> Total nota belanja ({formatRp(settlementTotal)}) melebihi sisa dana kas kecil yang dipegang ({formatRp(holderAvailableBalance)}). Sistem menolak posting jika nota melebihi saldo kas pemegang.
              </div>
            </div>
          )}

          {hasFutureDateLine && (
            <div className="shrink-0 p-2.5 bg-amber-500/10 border border-amber-500/30 rounded-lg flex items-center gap-2.5 text-xs text-amber-800 dark:text-amber-300">
              <span className="text-base leading-none">⚠️</span>
              <div className="flex-1">
                <strong>Validasi Tanggal:</strong> Terdapat baris nota dengan tanggal melebihi tanggal dokumen pertanggungjawaban ({formatDate(settlementForm.tanggal)}).
              </div>
            </div>
          )}

          {/* ── Tabel Rincian Nota Belanja (Spreadsheet Grid) ── */}
          <div className="flex-1 min-h-0 border border-[var(--color-border)] rounded-xl overflow-hidden flex flex-col bg-[var(--color-card)] shadow-sm">
            {/* Area Scroll Tabel */}
            <div className="flex-1 min-h-0 overflow-y-auto overflow-x-auto custom-scrollbar">
              <table className="w-full text-xs min-w-[1020px] border-collapse">
                <thead className="bg-[var(--color-bg-secondary)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider sticky top-0 z-10 border-b border-[var(--color-border)] shadow-sm">
                  <tr>
                    <th className="py-2.5 px-3 text-center w-12 font-semibold">#</th>
                    <th className="py-2.5 px-3 text-left w-36 font-semibold">Tanggal Nota</th>
                    <th className="py-2.5 px-3 text-left w-40 font-semibold">No. Nota / Bon</th>
                    <th className="py-2.5 px-3 text-left min-w-[240px] font-semibold">Layanan {opsPrefix} / Uraian Belanja</th>
                    <th className="py-2.5 px-3 text-left w-64 font-semibold">Akun Beban (COA)</th>
                    <th className="py-2.5 px-3 text-left w-48 font-semibold">Pusat Biaya / Proyek</th>
                    <th className="py-2.5 px-3 text-right w-40 font-semibold">Nominal (Rp)</th>
                    <th className="py-2.5 px-2 text-center w-12 font-semibold"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {settlementForm.lines.map((line, index) => {
                    const isDateInvalid = line.tanggal_nota && settlementForm.tanggal && line.tanggal_nota > settlementForm.tanggal;
                    return (
                      <tr key={index} className="hover:bg-[var(--color-bg)] transition-colors align-middle">
                        <td className="py-2 px-3 text-center font-mono-num text-[var(--color-muted)] text-[11px]">
                          {index + 1}
                        </td>
                        <td className="py-2 px-2">
                          <input
                            type="date"
                            className={`${tableInputClass} ${isDateInvalid ? 'border-red-500 bg-red-50 dark:bg-red-950/20 text-red-600' : ''}`}
                            value={line.tanggal_nota}
                            max={settlementForm.tanggal}
                            title={isDateInvalid ? 'Tanggal nota tidak boleh melebihi tanggal pertanggungjawaban' : ''}
                            onChange={(e) => setSettlementLine(index, 'tanggal_nota', e.target.value)}
                          />
                        </td>
                        <td className="py-2 px-2">
                          <input
                            type="text"
                            placeholder={line.is_ops ? `Tanpa Nota (${opsPrefix})` : 'Cth: BON-01 / Kwitansi'}
                            className={`${tableInputClass} ${line.is_ops && !line.no_nota ? 'placeholder:italic placeholder:text-[var(--color-muted)]' : ''}`}
                            value={line.no_nota}
                            onChange={(e) => setSettlementLine(index, 'no_nota', e.target.value)}
                            title={line.is_ops ? `Layanan ${opsPrefix} bersifat non-nota. Isian nomor nota opsional.` : ''}
                          />
                        </td>
                        <td className="py-2 px-2">
                          <div className={`flex flex-col rounded border overflow-hidden focus-within:ring-1 ${line.is_ops ? 'border-emerald-500/30 focus-within:ring-emerald-500' : 'border-[var(--color-border)] focus-within:ring-[var(--color-primary)]'}`}>
                            {opsItems.length > 0 && (
                              <select
                                className={`w-full text-xs px-2 py-1.5 focus:outline-none cursor-pointer font-semibold border-b ${line.is_ops ? 'bg-emerald-500/10 text-emerald-900 dark:text-emerald-100 border-emerald-500/20' : 'bg-[var(--color-bg-secondary)] text-[var(--color-text)] border-[var(--color-border)]'}`}
                                value={line.item_kode || ''}
                                onChange={(e) => handleSelectOpsItem(index, e.target.value)}
                              >
                                <option value="">-- Beban Manual / Custom --</option>
                                {opsItems.map(it => (
                                  <option key={it.kode} value={it.kode}>{it.nama}</option>
                                ))}
                              </select>
                            )}
                            <input
                              type="text"
                              placeholder={line.is_ops ? "Rincian tambahan (opsional)..." : "Uraian belanja barang/jasa..."}
                              className="w-full text-xs px-2 py-1.5 bg-transparent text-[var(--color-text)] focus:outline-none"
                              value={line.keterangan}
                              onChange={(e) => setSettlementLine(index, 'keterangan', e.target.value)}
                            />
                          </div>
                        </td>
                        <td className="py-2 px-2">
                          {line.is_ops ? (
                            <div className="flex flex-col gap-1">
                              <div className="px-2 py-1.5 bg-emerald-500/10 border border-emerald-500/20 rounded flex items-center justify-between text-xs text-emerald-800 dark:text-emerald-300">
                                <div className="truncate font-sans text-[11px] font-semibold" title={line.coa_kode}>
                                  🏷️ {line.coa_nama || 'Akun Otomatis'}
                                </div>
                                <button
                                  type="button"
                                  className="text-[10px] text-blue-600 dark:text-blue-400 hover:underline shrink-0 font-medium ml-1 cursor-pointer"
                                  onClick={() => {
                                    setSettlementLine(index, 'is_ops', false);
                                    setSettlementLine(index, 'item_kode', '');
                                  }}
                                  title="Ganti ke pemilihan COA manual"
                                >
                                  Ubah
                                </button>
                              </div>
                              <div className="text-[10px] text-[var(--color-muted)] truncate">
                                Otomatis dari {opsPrefix}
                              </div>
                            </div>
                          ) : (
                            <div className="flex flex-col gap-1">
                              <CoaSelect
                                value={line.coa_kode}
                                filterType="EXPENSE"
                                onChange={(value) => setSettlementLine(index, 'coa_kode', value)}
                              />
                              {opsItems.length > 0 && (
                                <div className="flex justify-end">
                                  <button
                                    type="button"
                                    className="text-[10px] text-emerald-600 dark:text-emerald-400 hover:underline cursor-pointer"
                                    onClick={() => handleSelectOpsItem(index, opsItems[0].kode)}
                                  >
                                    Gunakan {opsPrefix}
                                  </button>
                                </div>
                              )}
                            </div>
                          )}
                        </td>
                        <td className="py-2 px-2">
                          <div className="flex flex-col gap-1">
                            <select
                              className={tableInputClass}
                              value={line.cost_center}
                              onChange={(e) => setSettlementLine(index, 'cost_center', e.target.value)}
                            >
                              <option value="">-- Umum / Tanpa Proyek --</option>
                              {costCenters.map(project => (
                                <option key={project.kode} value={project.kode}>
                                  {project.kode} - {project.nama}
                                </option>
                              ))}
                            </select>
                            {line.cost_center && (rabComponentsByCc[line.cost_center] || []).length > 0 && (
                              <select
                                className={tableInputClass}
                                value={line.rab_komponen_kode || ''}
                                onChange={(e) => setSettlementLine(index, 'rab_komponen_kode', e.target.value)}
                                title="Komponen RAB APPROVED (opsional)"
                              >
                                <option value="">-- Komponen RAB (Opsional) --</option>
                                {(rabComponentsByCc[line.cost_center] || []).map(rk => (
                                  <option key={rk.kode} value={rk.kode}>
                                    {rk.kode} — {rk.uraian} ({rk.tipe})
                                  </option>
                                ))}
                              </select>
                            )}
                          </div>
                        </td>
                        <td className="py-2 px-2">
                          <CurrencyInput
                            min="0"
                            placeholder="0"
                            className={`${tableInputClass} text-right font-mono-num font-semibold text-[var(--color-text)]`}
                            value={line.nominal}
                            onChange={(e) => setSettlementLine(index, 'nominal', e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter' && index === settlementForm.lines.length - 1) {
                                e.preventDefault();
                                addSettlementLine();
                              }
                            }}
                          />
                        </td>
                        <td className="py-2 px-1 text-center">
                          <button
                            type="button"
                            onClick={() => removeSettlementLine(index)}
                            disabled={settlementForm.lines.length === 1}
                            className="w-7 h-7 inline-flex items-center justify-center rounded text-xs text-[var(--color-muted)] hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-950/20 disabled:opacity-20 disabled:cursor-not-allowed transition-colors"
                            title="Hapus baris nota"
                          >
                            ✕
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {/* Baris Aksi Bawah Tabel */}
            <div className="shrink-0 flex items-center justify-between px-4 py-2.5 bg-[var(--color-bg)] border-t border-[var(--color-border)]">
              <div className="flex items-center gap-3">
                <Button type="button" size="sm" variant="secondary" onClick={addSettlementLine}>
                  + Tambah Baris Nota
                </Button>
                <span className="text-[11px] text-[var(--color-muted)] hidden sm:inline">
                  Tip: Tekan Enter pada kolom nominal terakhir untuk menambah baris otomatis
                </span>
              </div>
              <div className="text-xs text-[var(--color-muted)]">
                Total Baris: <strong className="text-[var(--color-text)]">{settlementForm.lines.length}</strong>
              </div>
            </div>
          </div>
        </div>
      </Modal>


      <Modal
        isOpen={Boolean(printTarget)}
        onClose={() => !printLoading && setPrintTarget(null)}
        title={printTarget?.documentKind === 'EXPENSE' ? 'Cetak Voucher Pertanggungjawaban' : 'Cetak Voucher Pengisian Kas Kecil'}
        size="sm"
        footer={
          <div className="flex items-center justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setPrintTarget(null)} disabled={printLoading}>Batal</Button>
            <Button onClick={handleFundingPrint} loading={printLoading} disabled={printLoading}>Cetak PDF</Button>
          </div>
        }
      >
        <div className="space-y-3">
          <p className="text-sm text-[var(--color-muted)]">
            Cetak dokumen resmi untuk <strong className="text-[var(--color-text)]">{printTarget?.index_id || '-'}</strong>? Identitas pencetak dicatat otomatis dari sesi login aktif.
          </p>
        </div>
      </Modal>

      {/* Modal Pratinjau Voucher Kas Kecil (A5 Landscape Screen-First) */}
      <PettyCashVoucherPreviewModal
        isOpen={previewModalOpen}
        onClose={() => setPreviewModalOpen(false)}
        documentData={previewDocData}
        documentKind={previewDocKind}
        holderName={holderName(previewDocData)}
        bankAccounts={activeBanks}
        onPrinted={loadRows}
      />
    </div>
  );
}
