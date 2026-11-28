import { formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { Card, Button, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import {
  getUnreconciledLines, getMatchCandidates, executeMatch, suggestAutoMatches,
  getReconciliationSnapshot, finalizeReconciliation,
  previewReconciliationStatement, printReconciliationStatement,
  getMatchedLines, unmatchBankLine,
  executeQuickAdjustment, executeBatchMatch,
  getReconciliationReport,
} from '../api/bank_reconciliation';
import { getBankAccounts } from '../api/bank';
import { getCoaList } from '../api/coa';
import { getSettings } from '../api/settings';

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

const formatAccountLabel = (account) => {
  const digits = String(account?.no_rekening || '').replace(/\D/g, '');
  const maskedNumber = digits ? `•••• ${digits.slice(-4)}` : 'Nomor rekening tidak tersedia';
  return `${account.bank_nama} — ${account.nama_rekening} (${maskedNumber})`;
};

const getModuleInfo = (refModule) => {
  if (!refModule || refModule === 'journal') {
    return { isManual: true, label: 'Manual: Jurnal', badgeColor: 'bg-blue-50 text-blue-700 border-blue-200' };
  }
  if (refModule === 'petty_cash' || refModule === 'petty_cash_refund') {
    return { isManual: false, label: 'Otomatis: Kas Kecil', badgeColor: 'bg-emerald-50 text-emerald-700 border-emerald-200' };
  }
  if (refModule === 'payment_in_header' || refModule === 'customer_dp') {
    return { isManual: false, label: 'Otomatis: Penjualan', badgeColor: 'bg-indigo-50 text-indigo-700 border-indigo-200' };
  }
  if (refModule === 'payment_out_header' || refModule === 'purchase_invoice_header') {
    return { isManual: false, label: 'Otomatis: Pembelian', badgeColor: 'bg-amber-50 text-amber-700 border-amber-200' };
  }
  return { isManual: false, label: `Otomatis: ${refModule}`, badgeColor: 'bg-purple-50 text-purple-700 border-purple-200' };
};

export default function BankReconciliationPage() {
  const { toast } = useToast();

  // ── Panel Kiri: daftar unreconciled
  const [bankLines, setBankLines]       = useState([]);
  const [loadingLeft, setLoadingLeft]   = useState(true);
  const [selectedLine, setSelectedLine] = useState(null);
  const [descriptionQuery, setDescriptionQuery] = useState('');
  const [accounts, setAccounts]         = useState([]);
  const [loadingAccounts, setLoadingAccounts] = useState(true);
  const [selectedAccountId, setSelectedAccountId] = useState('');
  const [periode, setPeriode] = useState(() => {
    const today = new Date();
    return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}`;
  });

  // ── Panel Kanan: kandidat jurnal
  const [candidates, setCandidates]       = useState([]);
  const [loadingRight, setLoadingRight]   = useState(false);
  const [matchingId, setMatchingId]       = useState(null);
  const [toleranceDays, setToleranceDays] = useState(5);

  // ── Auto-suggest state: daftar saran per bank line (read-only, tidak eksekusi)
  const [suggesting, setSuggesting]           = useState(false);
  const [suggestions, setSuggestions]         = useState(null);  // null = belum pernah dijalankan
  const [suggestionSummary, setSuggestionSummary] = useState(null);

  const [snapshot, setSnapshot] = useState(null);
  const [approvedBy, setApprovedBy] = useState('');
  const [reconciliationNotes, setReconciliationNotes] = useState('');
  const [finalizing, setFinalizing] = useState(false);
  const [documentAction, setDocumentAction] = useState('');
  const bankLinesRequestRef = useRef(0);

  // ── Panel Sudah Dicocokkan (POSTED, belum difinalisasi)
  const [matchedLines, setMatchedLines]     = useState([]);
  const [loadingMatched, setLoadingMatched] = useState(false);
  const [unmatchingId, setUnmatchingId]     = useState(null);
  const [showMatched, setShowMatched]       = useState(false);

  // ── State Tambahan: Quick Adjustment, Batch Match & Ambiguous Resolver
  const [ambiguousSuggestions, setAmbiguousSuggestions] = useState([]);
  const [batchMatching, setBatchMatching]               = useState(false);
  const [coaList, setCoaList]                           = useState([]);
  const [settingsMap, setSettingsMap]                   = useState({});
  const [adjustingCoa, setAdjustingCoa]                 = useState('');
  const [adjustingMemo, setAdjustingMemo]               = useState('');
  const [submittingAdjust, setSubmittingAdjust]         = useState(false);

  // ── Tab Navigasi: 'WORKFLOW' vs 'REPORT'
  const [activeTab, setActiveTab]                       = useState('WORKFLOW');

  // ── State Laporan Rekonsiliasi (Preview Layar Dual-Ledger)
  const [reportData, setReportData]                     = useState(null);
  const [loadingReport, setLoadingReport]               = useState(false);
  const [reportStatusFilter, setReportStatusFilter]     = useState('ALL'); // 'ALL' | 'MATCHED' | 'BANK_TIMING' | 'BOOK_TIMING'
  const [reportArahFilter, setReportArahFilter]         = useState('ALL'); // 'ALL' | 'IN' | 'OUT'
  const [reportSearch, setReportSearch]                 = useState('');

  const selectedAccount = useMemo(
    () => accounts.find((account) => String(account.id) === String(selectedAccountId)) || null,
    [accounts, selectedAccountId]
  );

  useEffect(() => {
    getCoaList({ is_leaf: 1, is_active: 1 })
      .then((res) => {
        const data = res?.data || res || [];
        setCoaList(data);
      })
      .catch(() => {});
    getSettings()
      .then((res) => {
        const normalized = Array.isArray(res)
          ? Object.fromEntries(res.map((r) => [r.key, r.value]))
          : (res?.data && typeof res.data === 'object' && !Array.isArray(res.data) ? res.data : (res || {}));
        setSettingsMap(normalized);
      })
      .catch(() => {});
  }, []);

  const coaOptions = useMemo(() => {
    return coaList.filter((c) => Number(c.is_leaf) === 1 && Number(c.is_active) === 1);
  }, [coaList]);

  const isMutasiOut = useMemo(() => {
    if (!selectedLine) return false;
    return selectedLine.tipe_mutasi === 'OUT' || selectedLine.arah === 'DB';
  }, [selectedLine]);

  const quickAdjustCoaOptions = useMemo(() => {
    const blockedExpenseCoas = new Set(
      [
        settingsMap?.akun_gaji,
        settingsMap?.akun_beban_pph21,
        settingsMap?.akun_beban_pph_final_umkm,
        settingsMap?.akun_beban_pph_final_konstruksi,
        settingsMap?.inv_coa_hpp,
      ].filter(Boolean)
    );
    return coaOptions.filter((c) => {
      if (Number(c.is_contra || 0) !== 0) return false;
      if (selectedAccount?.coa_kode && c.kode === selectedAccount.coa_kode) return false;
      if (isMutasiOut) {
        if (blockedExpenseCoas.has(c.kode)) return false;
        return (
          c.report_type === 'PL' &&
          c.normal_balance === 'D' &&
          (c.anchor_1 === 'ROLE_EXPENSE_OPERATIONAL' || c.anchor_1 === 'ROLE_EXPENSE_OTHER')
        );
      }
      return (
        c.report_type === 'PL' &&
        c.normal_balance === 'K' &&
        c.anchor_1 === 'ROLE_REVENUE_OTHER'
      );
    });
  }, [coaOptions, isMutasiOut, selectedAccount, settingsMap]);

  const quickAdjustSelectOptions = useMemo(() => {
    return quickAdjustCoaOptions.map((acc) => ({
      value: acc.kode,
      label: `${acc.kode} — ${acc.nama}`,
    }));
  }, [quickAdjustCoaOptions]);


  const visibleBankLines = useMemo(() => {
    const query = descriptionQuery.trim().toLowerCase();
    return bankLines.filter((line) => {
      if (!String(line.tanggal || '').startsWith(`${periode}-`)) return false;
      return !query
        || String(line.keterangan || '').toLowerCase().includes(query)
        || String(line.kode || '').toLowerCase().includes(query);
    });
  }, [bankLines, descriptionQuery, periode]);

  // ── Saran per bank_line_kode (lookup map)
  const suggestionMap = useMemo(() => {
    if (!suggestions) return {};
    return Object.fromEntries(suggestions.map((s) => [s.bank_line_kode, s.candidate]));
  }, [suggestions]);

  useEffect(() => {
    let active = true;
    const loadAccounts = async () => {
      setLoadingAccounts(true);
      try {
        const response = await getBankAccounts();
        const data = response.data || response || [];
        if (!active) return;
        setAccounts(data);
        setSelectedAccountId((current) => current || (data[0] ? String(data[0].id) : ''));
      } catch (error) {
        if (active) toast(error?.message || 'Gagal memuat rekening bank', 'error');
      } finally {
        if (active) setLoadingAccounts(false);
      }
    };
    // ARCHIVED: loadAccounts();
    // return () => { active = false; };
    const timer = window.setTimeout(loadAccounts, 0);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [toast]);

  const loadSnapshot = useCallback(() => {
    if (!selectedAccountId || !periode) {
      setSnapshot(null);
      return;
    }
    getReconciliationSnapshot({ account_id: selectedAccountId, periode })
      .then(setSnapshot)
      .catch((error) => toast(error?.message || 'Gagal memuat status penutupan rekonsiliasi', 'error'));
  }, [periode, selectedAccountId, toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadSnapshot, 0);
    return () => window.clearTimeout(timer);
  }, [loadSnapshot]);

  // ── Muat Laporan Rekonsiliasi (Preview Layar Dual-Ledger)
  const loadReport = useCallback(async () => {
    if (!selectedAccountId || !periode) {
      setReportData(null);
      return;
    }
    setLoadingReport(true);
    try {
      const res = await getReconciliationReport({ account_id: selectedAccountId, periode });
      const data = res?.data || res || null;
      setReportData(data);
    } catch (err) {
      toast(err?.message || 'Gagal memuat laporan rekonsiliasi', 'error');
    } finally {
      setLoadingReport(false);
    }
  }, [selectedAccountId, periode, toast]);

  useEffect(() => {
    if (activeTab === 'REPORT') {
      const timer = window.setTimeout(loadReport, 0);
      return () => window.clearTimeout(timer);
    }
  }, [activeTab, selectedAccountId, periode, loadReport]);

  const filteredReportLines = useMemo(() => {
    if (!reportData?.lines) return [];
    const q = reportSearch.trim().toLowerCase();
    return reportData.lines.filter((item) => {
      // Filter status
      if (reportStatusFilter === 'MATCHED' && item.line_type !== 'MATCHED') return false;
      if (reportStatusFilter === 'BANK_TIMING' && item.line_type !== 'BANK_TIMING') return false;
      if (reportStatusFilter === 'BOOK_TIMING' && item.line_type !== 'BOOK_TIMING') return false;

      // Filter arah
      if (reportArahFilter === 'IN') {
        const isBankIn = item.tipe_mutasi === 'IN' || (item.bank_masuk && item.bank_masuk > 0);
        const isBookIn = item.gl_debet && item.gl_debet > 0;
        if (!isBankIn && !isBookIn) return false;
      } else if (reportArahFilter === 'OUT') {
        const isBankOut = item.tipe_mutasi === 'OUT' || (item.bank_keluar && item.bank_keluar > 0);
        const isBookOut = item.gl_kredit && item.gl_kredit > 0;
        if (!isBankOut && !isBookOut) return false;
      }

      // Filter search
      if (q) {
        const bankTanggal = item.line_type !== 'BOOK_TIMING' ? (item.tanggal || '') : '';
        const bankText = `${item.keterangan_bank || ''} ${item.bank_statement_index_id || ''} ${bankTanggal}`.toLowerCase();
        const glText = `${item.matched_journal_kode || ''} ${item.journal_keterangan || ''} ${item.contra_coa_kode || ''} ${item.contra_coa_nama || ''} ${item.journal_modul || ''} ${item.journal_tanggal || ''}`.toLowerCase();
        if (!bankText.includes(q) && !glText.includes(q)) return false;
      }

      return true;
    });
  }, [reportData, reportStatusFilter, reportArahFilter, reportSearch]);

  const reportTotals = useMemo(() => {
    let bankMasuk = 0;
    let bankKeluar = 0;
    let glDebet = 0;
    let glKredit = 0;

    for (const line of filteredReportLines) {
      if (line.bank_masuk) bankMasuk += Number(line.bank_masuk || 0);
      if (line.bank_keluar) bankKeluar += Number(line.bank_keluar || 0);
      if (line.gl_debet) glDebet += Number(line.gl_debet || 0);
      if (line.gl_kredit) glKredit += Number(line.gl_kredit || 0);
    }

    return { bankMasuk, bankKeluar, glDebet, glKredit };
  }, [filteredReportLines]);

  const handleExportCsv = () => {
    if (!filteredReportLines || filteredReportLines.length === 0) {
      toast('Tidak ada baris data laporan untuk diekspor', 'warning');
      return;
    }

    const headers = [
      'No',
      'Status Hubungan',
      'Tgl Bank',
      'Ref Bank',
      'Keterangan Bank',
      'Masuk Bank (Rp)',
      'Keluar Bank (Rp)',
      'No Jurnal GL',
      'Tgl GL',
      'Modul GL',
      'Keterangan GL',
      'Akun Lawan (Contra COA)',
      'Debet GL (Rp)',
      'Kredit GL (Rp)',
    ];

    const escapeCsv = (val) => {
      const s = String(val ?? '');
      if (s.includes(',') || s.includes('"') || s.includes('\n')) {
        return `"${s.replace(/"/g, '""')}"`;
      }
      return s;
    };

    const rows = filteredReportLines.map((row, idx) => {
      let statusText = 'Cocok';
      if (row.line_type === 'BANK_TIMING') statusText = 'Di Bank Saja (Belum di GL)';
      else if (row.line_type === 'BOOK_TIMING') statusText = 'Di Buku Saja (Belum di Bank)';
      const bankTanggal = row.line_type !== 'BOOK_TIMING' ? (row.tanggal || '') : '';
      const contraCoaText = row.contra_coa_kode
        ? (row.contra_coa_nama ? `${row.contra_coa_kode} — ${row.contra_coa_nama}` : row.contra_coa_kode)
        : '';

      return [
        idx + 1,
        escapeCsv(statusText),
        escapeCsv(bankTanggal),
        escapeCsv(row.bank_statement_index_id || ''),
        escapeCsv(row.keterangan_bank || ''),
        row.bank_masuk || 0,
        row.bank_keluar || 0,
        escapeCsv(row.matched_journal_kode || ''),
        escapeCsv(row.journal_tanggal || ''),
        escapeCsv(row.journal_modul || ''),
        escapeCsv(row.journal_keterangan || ''),
        escapeCsv(contraCoaText),
        row.gl_debet || 0,
        row.gl_kredit || 0,
      ].join(',');
    });

    const csvContent = '\uFEFF' + [headers.join(','), ...rows].join('\r\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const bankClean = (selectedAccount?.bank_nama || 'Bank').replace(/[^a-zA-Z0-9]/g, '_');
    link.href = url;
    link.setAttribute('download', `Laporan_Rekonsiliasi_${bankClean}_${periode}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    toast('Laporan CSV berhasil diunduh', 'success');
  };

  // ── Load unreconciled lines
  const loadBankLines = useCallback(() => {
    if (!selectedAccountId || !periode) {
      bankLinesRequestRef.current += 1;
      setBankLines([]);
      setSelectedLine(null);
      setAdjustingCoa('');
      setAdjustingMemo('');
      setCandidates([]);
      setSuggestions(null);
      setAmbiguousSuggestions([]);
      setSuggestionSummary(null);
      setLoadingLeft(false);
      return;
    }
    setLoadingLeft(true);
    setSelectedLine(null);
    setAdjustingCoa('');
    setAdjustingMemo('');
    setCandidates([]);
    const requestId = bankLinesRequestRef.current + 1;
    bankLinesRequestRef.current = requestId;
    getUnreconciledLines({ account_id: selectedAccountId, periode, limit: 2000 })
      .then((r) => {
        if (bankLinesRequestRef.current !== requestId) return;
        const freshLines = r.data || r;
        setBankLines(freshLines);
        // ── Sinkronisasi suggestions dengan realitas DB.
        // Baris yang sudah di-match (status POSTED) tidak ada di freshLines.
        // Prune suggestions agar tidak menampilkan saran untuk baris yang sudah selesai.
        const freshKodes = new Set(freshLines.map((l) => l.kode));
        setSuggestions((prev) =>
          prev === null ? null : prev.filter((s) => freshKodes.has(s.bank_line_kode))
        );
        setAmbiguousSuggestions((prev) =>
          prev.filter((s) => freshKodes.has(s.bank_line_kode))
        );
        // Jika semua saran sudah habis terpangkas, bersihkan summary juga
        setSuggestionSummary((prev) =>
          prev === null ? null : { ...prev, found: prev.found }
        );
        // Sinkronisasi matched lines: refresh saat bank lines berubah
        if (selectedAccountId && periode) {
          getMatchedLines({ account_id: selectedAccountId, periode, limit: 500 })
            .then((r) => setMatchedLines(r.data || r || []))
            .catch(() => {});  // silent — panel matched hanya informasi tambahan
        }
      })
      .catch((e) => {
        if (bankLinesRequestRef.current === requestId) toast(e?.message || 'Gagal memuat data rekonsiliasi', 'error');
      })
      .finally(() => {
        if (bankLinesRequestRef.current === requestId) setLoadingLeft(false);
      });
  }, [periode, selectedAccountId, toast]);


  useEffect(() => {
    const timer = window.setTimeout(loadBankLines, 0);
    return () => window.clearTimeout(timer);
  }, [loadBankLines]);

  const loadCandidates = useCallback(async (line, tolerance = toleranceDays) => {
    setCandidates([]);
    setLoadingRight(true);
    try {
      const r = await getMatchCandidates(line.kode, {
        tolerance_days: tolerance,
        account_id: selectedAccountId,
        periode,
      });
      setCandidates(r.candidates || r.data || []);
    } catch (e) {
      toast(e?.message || 'Gagal memuat kandidat', 'error');
    } finally {
      setLoadingRight(false);
    }
  }, [periode, selectedAccountId, toast, toleranceDays]);

  // ── Pilih bank line → load kandidat
  const selectLine = (line) => {
    setSelectedLine(line);
    setAdjustingCoa('');
    setAdjustingMemo('');
    loadCandidates(line);
  };

  const handleToleranceChange = (event) => {
    const nextTolerance = Math.max(0, Math.min(31, Number(event.target.value) || 0));
    setToleranceDays(nextTolerance);
    if (selectedLine) loadCandidates(selectedLine, nextTolerance);
  };

  // ── Eksekusi match (dipicu oleh user, bukan otomatis)
  const handleMatch = async (candidate) => {
    if (!selectedLine) return;
    const matchKey = `${candidate.journal_kode}:${candidate.journal_line_id}`;
    setMatchingId(matchKey);
    try {
      await executeMatch({
        bank_line_kode: selectedLine.kode,
        journal_kode: candidate.journal_kode,
        journal_line_id: candidate.journal_line_id,
      });
      toast('Rekonsiliasi berhasil dikaitkan', 'success');
      // Hapus saran untuk baris yang sudah di-match
      setSuggestions((prev) => prev ? prev.filter((s) => s.bank_line_kode !== selectedLine.kode) : prev);
      loadBankLines();
    } catch (e) {
      toast(e?.message || 'Gagal melakukan match', 'error');
    } finally {
      setMatchingId(null);
    }
  };

  // ── Eksekusi match dari panel saran (konfirmasi saran, bukan dari selectedLine)
  const handleMatchFromSuggestion = async (suggestion) => {
    const matchKey = `suggest:${suggestion.bank_line_kode}:${suggestion.candidate.journal_kode}:${suggestion.candidate.journal_line_id}`;
    setMatchingId(matchKey);
    try {
      await executeMatch({
        bank_line_kode: suggestion.bank_line_kode,
        journal_kode: suggestion.candidate.journal_kode,
        journal_line_id: suggestion.candidate.journal_line_id,
      });
      toast(`Match dikonfirmasi: ${suggestion.bank_line_kode}`, 'success');
      setSuggestions((prev) => prev ? prev.filter((s) => s.bank_line_kode !== suggestion.bank_line_kode) : prev);
      loadBankLines();
    } catch (e) {
      toast(e?.message || 'Gagal mengkonfirmasi match', 'error');
    } finally {
      setMatchingId(null);
    }
  };

  const dismissSuggestion = (bankLineKode) => {
    setSuggestions((prev) => (prev ? prev.filter((s) => s.bank_line_kode !== bankLineKode) : prev));
  };

  // ── Eksekusi batch match (Setujui semua saran sekaligus)
  const handleBatchMatch = async () => {
    if (!suggestions || suggestions.length === 0) return;
    if (!window.confirm(`Setujui dan pasangkan ${suggestions.length} saran pencocokan sekaligus?`)) return;
    setBatchMatching(true);
    try {
      const matches = suggestions.map((s) => ({
        bank_line_kode: s.bank_line_kode,
        journal_kode: s.candidate.journal_kode,
        journal_line_id: s.candidate.journal_line_id,
      }));
      const res = await executeBatchMatch(matches);
      toast(res?.message || `${res?.data?.matched_count || matches.length} transaksi berhasil dipasangkan`, 'success');
      setSuggestions(null);
      setAmbiguousSuggestions([]);
      loadBankLines();
    } catch (e) {
      toast(e?.message || 'Gagal melakukan batch match', 'error');
    } finally {
      setBatchMatching(false);
    }
  };

  // ── In-Line Quick Adjustment (Buat jurnal penyesuaian instan & kaitkan langsung)
  const handleQuickAdjust = async (contraCoa, customMemo = '') => {
    if (!selectedLine) return;
    const coaToUse = contraCoa || adjustingCoa;
    if (!coaToUse) {
      toast('Pilih akun COA lawan penyesuaian', 'error');
      return;
    }
    setSubmittingAdjust(true);
    try {
      await executeQuickAdjustment(selectedLine.kode, {
        contra_coa_kode: coaToUse,
        keterangan: customMemo || adjustingMemo || selectedLine.keterangan || '',
      });
      toast(`Jurnal penyesuaian berhasil dibuat untuk ${selectedLine.kode}`, 'success');
      setAdjustingCoa('');
      setAdjustingMemo('');
      loadBankLines();
    } catch (e) {
      toast(e?.message || 'Gagal membuat jurnal penyesuaian', 'error');
    } finally {
      setSubmittingAdjust(false);
    }
  };

  // ── Auto-suggest: READ-ONLY — hanya tampilkan indikasi, tidak eksekusi apapun
  const handleAutoSuggest = async () => {
    if (!selectedAccount || suggesting || snapshot) return;
    setSuggesting(true);
    setSuggestions(null);
    setAmbiguousSuggestions([]);
    setSuggestionSummary(null);
    try {
      const response = await suggestAutoMatches({
        account_id: selectedAccount.id,
        periode,
        tolerance_days: toleranceDays,
      });
      const result = response.data || response;
      const list = result.suggestions || [];
      const ambList = result.ambiguous_items || [];
      setSuggestions(list);
      setAmbiguousSuggestions(ambList);
      setSuggestionSummary({
        scanned: result.scanned || 0,
        found: list.length,
        ambiguous: result.ambiguous || 0,
        no_match: result.no_match || 0,
      });
      if (list.length === 0 && ambList.length === 0) {
        toast(`Tidak ada kandidat ditemukan dari ${result.scanned || 0} mutasi yang dipindai.`, 'info');
      } else {
        toast(`${list.length} saran cocok & ${ambList.length} entri perlu keputusan ditemukan.`, 'success');
      }
    } catch (e) {
      toast(e?.message || 'Gagal menjalankan saran otomatis', 'error');
    } finally {
      setSuggesting(false);
    }
  };


  const handleFinalize = async () => {
    if (!selectedAccount || !approvedBy.trim()) {
      toast('ID penyetuju wajib diisi', 'error');
      return;
    }
    if (!window.confirm(`Finalisasi rekonsiliasi ${formatAccountLabel(selectedAccount)} periode ${periode}? Snapshot tidak dapat diubah atau dihapus.`)) return;
    setFinalizing(true);
    try {
      const result = await finalizeReconciliation({
        account_id: selectedAccount.id,
        periode,
        approved_by: approvedBy.trim(),
        notes: reconciliationNotes.trim(),
      });
      setSnapshot(result);
      setBankLines([]);
      setSelectedLine(null);
      setCandidates([]);
      setSuggestions(null);
      setSuggestionSummary(null);
      toast(`Rekonsiliasi ${result.kode} berhasil difinalisasi`, 'success');
    } catch (error) {
      toast(error?.message || 'Rekonsiliasi belum dapat difinalisasi', 'error');
    } finally {
      setFinalizing(false);
    }
  };

  const handleDocument = async (kind) => {
    if (!snapshot) return;
    setDocumentAction(kind);
    try {
      if (kind === 'preview') await previewReconciliationStatement(snapshot.kode);
      else await printReconciliationStatement(snapshot.kode);
    } catch (error) {
      toast(error?.message || 'Gagal menghasilkan Bank Reconciliation Statement', 'error');
    } finally {
      setDocumentAction('');
    }
  };

  // ── Arah mutasi
  const mutasiLabel = (type) =>
    type === 'CR' || type === 'IN' ? (
      <span className="text-[var(--color-green)] font-medium">Masuk</span>
    ) : (
      <span className="text-[var(--color-red)] font-medium">Keluar</span>
    );

  return (
    <div className="space-y-4">
      {/* ── Page Header ── */}
      <div className="flex flex-wrap items-start justify-between gap-3 no-print">
        <div>
          <h2 className="text-2xl font-bold">Rekonsiliasi Bank</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Pencocokan mutasi rekening koran dengan jurnal GL — BNK-07</p>
        </div>
        <div className="flex items-center gap-2">
          {activeTab === 'WORKFLOW' ? (
            <Button variant="secondary" onClick={() => { loadBankLines(); loadSnapshot(); }}>Muat ulang</Button>
          ) : (
            <Button variant="secondary" onClick={() => loadReport()} loading={loadingReport}>Segarkan Laporan</Button>
          )}
        </div>
      </div>

      {/* ── Tab Switcher ── */}
      <div className="flex border-b border-[var(--color-border)] gap-2 no-print">
        <button
          type="button"
          onClick={() => setActiveTab('WORKFLOW')}
          className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'WORKFLOW'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          <span>Pencocokan Mutasi & Snapshot</span>
        </button>
        <button
          type="button"
          onClick={() => {
            setActiveTab('REPORT');
            loadReport();
          }}
          className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'REPORT'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          <span>Laporan Rekonsiliasi (Preview Layar)</span>
          <span className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-blue-100 text-blue-800 dark:bg-blue-900/60 dark:text-blue-200">
            Dual Ledger
          </span>
        </button>
      </div>

      {activeTab === 'WORKFLOW' && (
        <>
          <Card padding="sm">
            <div className="grid grid-cols-1 gap-3 md:grid-cols-[minmax(220px,1.4fr)_minmax(180px,0.85fr)_160px]">
              <label className="text-sm font-medium text-[var(--color-text)]">
                Cari keterangan mutasi
                <input
                  value={descriptionQuery}
                  onChange={(event) => setDescriptionQuery(event.target.value)}
                  placeholder="Keterangan atau kode mutasi"
                  className="mt-1.5 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2.5 text-sm text-[var(--color-text)]"
                />
              </label>
              <label className="text-sm font-medium text-[var(--color-text)]">
                Rekening bank
                <select
                  value={selectedAccountId}
                  onChange={(event) => setSelectedAccountId(event.target.value)}
                  disabled={loadingAccounts || accounts.length === 0}
                  className="mt-1.5 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2.5 text-sm text-[var(--color-text)] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {loadingAccounts && <option>Memuat rekening…</option>}
                  {!loadingAccounts && accounts.length === 0 && <option>Tidak ada rekening aktif</option>}
                  {accounts.map((account) => <option key={account.id} value={account.id}>{formatAccountLabel(account)}</option>)}
                </select>
              </label>
              <label className="text-sm font-medium text-[var(--color-text)]">
                Periode statement
                <input
                  type="month"
                  value={periode}
                  onChange={(event) => setPeriode(event.target.value)}
                  className="mt-1.5 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2.5 text-sm text-[var(--color-text)]"
                />
              </label>
            </div>
            <p className="mt-3 text-xs text-[var(--color-muted)]">
              Rekonsiliasi dibatasi pada satu rekening dan satu periode statement. COA: {selectedAccount?.coa_kode || '-'}.
            </p>
          </Card>

          <Card padding="sm">
            {snapshot ? (
              <div className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="text-xs font-medium uppercase text-[var(--color-muted)]">Rekonsiliasi Difinalisasi</div>
                    <div className="mt-1 text-lg font-semibold">{snapshot.kode}</div>
                    <div className="mt-0.5 text-xs text-[var(--color-muted)]">
                      Disiapkan {snapshot.prepared_by || '-'} · Disetujui {snapshot.approved_by || '-'}
                    </div>
                  </div>
                  <span className="rounded border border-[var(--color-green)] px-2 py-1 text-xs font-semibold text-[var(--color-green)]">
                    {snapshot.status}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                  <div><div className="text-xs text-[var(--color-muted)]">Saldo bank disesuaikan</div><div className="font-mono-num font-semibold">{formatRp(snapshot.adjusted_bank_balance)}</div></div>
                  <div><div className="text-xs text-[var(--color-muted)]">Saldo buku disesuaikan</div><div className="font-mono-num font-semibold">{formatRp(snapshot.adjusted_book_balance)}</div></div>
                  <div><div className="text-xs text-[var(--color-muted)]">Selisih final</div><div className="font-mono-num font-semibold">{formatRp(snapshot.difference)}</div></div>
                  <div><div className="text-xs text-[var(--color-muted)]">Cetakan resmi</div><div className="font-mono-num font-semibold">{snapshot.print_count || 0}</div></div>
                </div>
                <div className="flex flex-wrap items-end justify-end gap-2">
                  <Button variant="secondary" onClick={() => handleDocument('preview')} loading={documentAction === 'preview'}>Preview PDF</Button>
                  <Button onClick={() => handleDocument('print')} loading={documentAction === 'print'}>Cetak Resmi</Button>
                  <Button variant="primary" onClick={() => { setActiveTab('REPORT'); loadReport(); }}>
                    Lihat Laporan Lengkap di Layar
                  </Button>
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 items-end gap-3 md:grid-cols-[minmax(180px,0.8fr)_minmax(240px,1.4fr)_auto]">
                <label className="text-sm font-medium text-[var(--color-text)]">
                  ID penyetuju
                  <input
                    value={approvedBy}
                    onChange={(event) => setApprovedBy(event.target.value)}
                    placeholder="Berbeda dari pembuat"
                    className="mt-1.5 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2.5 text-sm text-[var(--color-text)]"
                  />
                </label>
                <label className="text-sm font-medium text-[var(--color-text)]">
                  Catatan finalisasi
                  <input
                    value={reconciliationNotes}
                    onChange={(event) => setReconciliationNotes(event.target.value)}
                    placeholder="Opsional"
                    className="mt-1.5 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-3 py-2.5 text-sm text-[var(--color-text)]"
                  />
                </label>
                <div className="flex items-center gap-2">
                  <Button variant="secondary" onClick={() => { setActiveTab('REPORT'); loadReport(); }}>
                    Pratinjau di Layar
                  </Button>
                  <Button onClick={handleFinalize} loading={finalizing} disabled={!selectedAccount || loadingLeft}>
                    Finalisasi Periode
                  </Button>
                </div>
              </div>
            )}
          </Card>

      {/* ── Panel Saran Auto-Match (read-only, muncul jika ada hasil) */}
      {suggestions !== null && !snapshot && (
        <Card padding="sm">
          <div className="flex flex-wrap items-start justify-between gap-2 mb-3">
            <div>
              <div className="text-sm font-semibold">
                Saran Pencocokan Otomatis
                <span className="ml-2 text-xs font-normal text-[var(--color-muted)]">
                  — hanya indikasi, belum dipasangkan
                </span>
              </div>
              {suggestionSummary && (
                <div className="mt-1 text-xs text-[var(--color-muted)]">
                  Dipindai {suggestionSummary.scanned} mutasi · {suggestionSummary.found} saran ·&nbsp;
                  {suggestionSummary.ambiguous} ambigu · {suggestionSummary.no_match} tanpa kandidat
                </div>
              )}
            </div>
            <div className="flex items-center gap-2">
              {suggestions.length > 0 && (
                <Button
                  size="sm"
                  variant="primary"
                  onClick={handleBatchMatch}
                  loading={batchMatching}
                  disabled={Boolean(snapshot)}
                >
                  Setujui Semua ({suggestions.length})
                </Button>
              )}
              <button
                onClick={() => { setSuggestions(null); setAmbiguousSuggestions([]); setSuggestionSummary(null); }}
                className="text-xs text-[var(--color-muted)] hover:text-[var(--color-text)] transition-colors ml-2"
              >
                Tutup ✕
              </button>
            </div>
          </div>

          {suggestions.length === 0 && ambiguousSuggestions.length === 0 ? (
            <div className="text-center text-[var(--color-muted)] py-6 text-sm">
              Semua saran sudah dikonfirmasi atau tidak ada kandidat tunggal yang ditemukan.
            </div>
          ) : (
            <div className="space-y-2 overflow-y-auto" style={{ maxHeight: '40vh' }}>
              {suggestions.map((s) => {
                const matchKey = `suggest:${s.bank_line_kode}:${s.candidate.journal_kode}:${s.candidate.journal_line_id}`;
                const isMatchingThis = matchingId === matchKey;
                const hasSuggestionForSelected = selectedLine?.kode === s.bank_line_kode;
                return (
                  <div
                    key={s.bank_line_kode}
                    className={[
                      'flex items-start justify-between gap-3 rounded-md border px-3 py-2.5',
                      hasSuggestionForSelected
                        ? 'border-[var(--color-blue)] bg-[var(--color-blue-light)]'
                        : 'border-[var(--color-border)] bg-[var(--color-bg)]',
                    ].join(' ')}
                  >
                    {/* Bank side */}
                    <div className="min-w-0 flex-1">
                      <div className="text-xs text-[var(--color-muted)] uppercase tracking-wide mb-0.5">Mutasi Bank</div>
                      <div className="text-sm font-medium truncate">{s.keterangan || s.bank_line_kode}</div>
                      <div className="text-xs text-[var(--color-muted)]">{formatDate(s.tanggal)} · {mutasiLabel(s.arah)} · {formatRp(s.nominal)}</div>
                    </div>

                    {/* Arrow */}
                    <div className="shrink-0 text-[var(--color-muted)] pt-5">→</div>

                    {/* Journal side */}
                    <div className="min-w-0 flex-1">
                      <div className="text-xs text-[var(--color-muted)] uppercase tracking-wide mb-0.5">Jurnal GL</div>
                      <div className="text-sm font-medium truncate">{s.candidate.journal_kode}</div>
                      <div className="text-xs text-[var(--color-muted)]">
                        {formatDate(s.candidate.tanggal_jurnal)}
                        {s.candidate.keterangan && ` · ${s.candidate.keterangan}`}
                      </div>
                    </div>

                    {/* Actions */}
                    <div className="shrink-0 flex flex-col gap-1.5 pt-1">
                      <Button
                        size="sm"
                        onClick={() => handleMatchFromSuggestion(s)}
                        loading={isMatchingThis}
                        disabled={Boolean(snapshot)}
                      >
                        Konfirmasi
                      </Button>
                      <button
                        onClick={() => dismissSuggestion(s.bank_line_kode)}
                        disabled={isMatchingThis}
                        className="text-xs text-[var(--color-muted)] hover:text-[var(--color-red)] transition-colors disabled:opacity-40"
                      >
                        Abaikan
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* ── Entri Ambigu: Perlu Keputusan Pengguna */}
          {ambiguousSuggestions.length > 0 && (
            <div className="mt-4 pt-3 border-t border-[var(--color-border)]">
              <div className="text-xs font-semibold uppercase tracking-wide text-amber-600 mb-2 flex items-center justify-between">
                <span>⚠️ Entri Ambigu — Perlu Keputusan Pengguna ({ambiguousSuggestions.length} mutasi)</span>
                <span className="text-[11px] font-normal text-[var(--color-muted)]">Pilih salah satu kandidat jurnal</span>
              </div>
              <div className="space-y-2.5 overflow-y-auto" style={{ maxHeight: '35vh' }}>
                {ambiguousSuggestions.map((item) => (
                  <div key={item.bank_line_kode} className="p-3 rounded-md border border-amber-200 bg-amber-50/40 space-y-2">
                    <div className="flex items-center justify-between text-xs font-medium">
                      <span className="truncate mr-2 font-semibold text-[var(--color-text)]">
                        {item.keterangan || item.bank_line_kode}
                      </span>
                      <div className="flex items-center gap-1.5 shrink-0">
                        <span>{formatDate(item.tanggal)}</span>
                        <span>·</span>
                        {mutasiLabel(item.arah)}
                        <span className="font-mono-num font-bold">{formatRp(item.nominal)}</span>
                      </div>
                    </div>
                    <div className="space-y-1.5 pl-2 border-l-2 border-amber-300">
                      {item.candidates.map((cand) => {
                        const mKey = `suggest:${item.bank_line_kode}:${cand.journal_kode}:${cand.journal_line_id}`;
                        const isMatching = matchingId === mKey;
                        return (
                          <div key={cand.journal_line_id} className="flex items-center justify-between bg-white px-3 py-2 rounded border border-[var(--color-border)] text-xs">
                            <div className="min-w-0 mr-2">
                              <span className="font-mono font-medium">{cand.journal_kode}</span>
                              <span className="text-[var(--color-muted)] ml-2">{formatDate(cand.tanggal_jurnal)}</span>
                              {cand.keterangan && (
                                <div className="text-[var(--color-muted)] text-[11px] truncate">{cand.keterangan}</div>
                              )}
                            </div>
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() => handleMatchFromSuggestion({ bank_line_kode: item.bank_line_kode, candidate: cand })}
                              loading={isMatching}
                              disabled={Boolean(snapshot)}
                            >
                              Cocokkan
                            </Button>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>
      )}

      {/* Split View Layout */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4" style={{ minHeight: '60vh' }}>

        {/* ── Panel Kiri: Daftar Unreconciled */}
        <Card padding="sm">
          <div className="flex items-center justify-between mb-3">
            <span className="text-sm font-semibold">Mutasi Bank Belum Terekonsiliasi</span>
            <span className="text-xs text-[var(--color-muted)]">{visibleBankLines.length} dari {bankLines.length} entri</span>
          </div>
          {loadingLeft ? (
            <div className="text-center text-[var(--color-muted)] py-10">Memuat data…</div>
          ) : visibleBankLines.length === 0 ? (
            <div className="text-center text-[var(--color-muted)] py-10">
              <div className="text-sm">{bankLines.length ? 'Tidak ada mutasi yang sesuai pencarian' : 'Tidak ada mutasi belum terekonsiliasi untuk rekening dan periode ini'}</div>
            </div>
          ) : (
            <div className="space-y-1 overflow-y-auto" style={{ maxHeight: '65vh' }}>
              {visibleBankLines.map((line) => {
                const isActive = selectedLine?.kode === line.kode;
                const hasSuggestion = Boolean(suggestionMap[line.kode]);
                return (
                  <button
                    key={line.kode}
                    onClick={() => selectLine(line)}
                    className={[
                      'w-full text-left px-3 py-2.5 rounded-md text-sm transition-colors',
                      isActive
                        ? 'bg-[var(--color-blue-light)] border border-[var(--color-blue)]'
                        : 'hover:bg-[var(--color-bg)] border border-transparent',
                    ].join(' ')}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-medium truncate mr-2">{line.keterangan || line.index_id || '-'}</span>
                      <div className="flex items-center gap-1.5 shrink-0">
                        {hasSuggestion && (
                          <span className="rounded-full bg-[var(--color-blue)] px-1.5 py-0.5 text-[10px] font-semibold text-white leading-none">
                            saran
                          </span>
                        )}
                        <span className="font-mono-num font-semibold whitespace-nowrap">
                          {formatRp(line.nominal)}
                        </span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 mt-0.5 text-xs text-[var(--color-muted)]">
                      <span>{formatDate(line.tanggal)}</span>
                      <span>·</span>
                      {mutasiLabel(line.tipe_mutasi || line.mutasi_type || line.type)}
                      {line.account_name && <><span>·</span><span>{line.account_name}</span></>}
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </Card>

        {/* ── Panel Kanan: Detail + Kandidat */}
        <Card padding="sm">
          {!selectedLine ? (
            <div className="flex flex-col items-center justify-center h-full py-16 text-[var(--color-muted)]">
              <div className="text-4xl mb-3">←</div>
              <div className="text-sm">Pilih mutasi di panel kiri untuk melihat kandidat jurnal</div>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Detail bank line terpilih */}
              <div className="p-3 rounded-md bg-[var(--color-bg)] border border-[var(--color-border)]">
                <div className="text-xs text-[var(--color-muted)] uppercase tracking-wide mb-1">Mutasi Terpilih</div>
                <div className="flex items-center justify-between">
                  <div>
                    <div className="font-semibold">{selectedLine.keterangan || selectedLine.index_id || '-'}</div>
                    <div className="text-xs text-[var(--color-muted)] mt-0.5">{formatDate(selectedLine.tanggal)}</div>
                  </div>
                  <div className="text-right">
                    <div className="font-mono-num font-bold text-lg">{formatRp(selectedLine.nominal)}</div>
                    <div>{mutasiLabel(selectedLine.tipe_mutasi || selectedLine.mutasi_type || selectedLine.type)}</div>
                  </div>
                </div>
                {/* Inline hint: hanya tampil jika panel Saran sedang TIDAK aktif.
                    Jika panel Saran terbuka, saran sudah ditampilkan di sana — tidak tumpang tindih. */}
                {suggestions === null && suggestionMap[selectedLine.kode] && (
                  <div className="mt-2 pt-2 border-t border-[var(--color-border)]">
                    <div className="flex items-center justify-between gap-2">
                      <div className="text-xs text-[var(--color-blue)] font-medium">
                        💡 Ada saran: {suggestionMap[selectedLine.kode].journal_kode}
                        {' '}({formatDate(suggestionMap[selectedLine.kode].tanggal_jurnal)})
                      </div>
                      <Button
                        size="sm"
                        onClick={() => handleMatchFromSuggestion({ bank_line_kode: selectedLine.kode, candidate: suggestionMap[selectedLine.kode], ...selectedLine })}
                        loading={matchingId === `suggest:${selectedLine.kode}:${suggestionMap[selectedLine.kode].journal_kode}:${suggestionMap[selectedLine.kode].journal_line_id}`}
                        disabled={Boolean(snapshot)}
                      >
                        Konfirmasi Saran
                      </Button>
                    </div>
                  </div>
                )}
              </div>

              {/* Kandidat jurnal */}
              <div>
                <div className="mb-2 flex flex-wrap items-end justify-between gap-2">
                  <div className="text-sm font-semibold">
                    Kandidat Jurnal yang Cocok
                    {!loadingRight && (
                      <span className="ml-2 text-xs font-normal text-[var(--color-muted)]">
                        ({candidates.length} kandidat)
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <label className="text-xs text-[var(--color-muted)]">
                      Toleransi tanggal
                      <select value={toleranceDays} onChange={handleToleranceChange} className="ml-2 rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2 py-1 text-sm text-[var(--color-text)]">
                        {[0, 1, 2, 3, 5, 7, 14, 21, 31].map((days) => <option key={days} value={days}>{days} hari</option>)}
                      </select>
                    </label>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={handleAutoSuggest}
                      loading={suggesting}
                      disabled={!selectedAccount || Boolean(snapshot)}
                      title="Pindai semua mutasi dan tampilkan saran kandidat. Tidak mengubah data apapun."
                    >
                      Pindai saran
                    </Button>
                  </div>
                </div>

                <p className="mb-3 text-xs text-[var(--color-muted)] rounded-md bg-[var(--color-bg)] px-3 py-2">
                  Klik <strong>Pindai saran</strong> untuk melihat kandidat otomatis — hasil hanya ditampilkan, tidak dipasangkan. Konfirmasi tiap saran secara manual.
                </p>

                {loadingRight ? (
                  <div className="text-center text-[var(--color-muted)] py-8">Mencari kandidat…</div>
                ) : candidates.length === 0 ? (
                  <div className="space-y-4 py-2">
                    <div className="text-center text-[var(--color-muted)] py-3 text-sm rounded bg-[var(--color-bg)]">
                      Tidak ada kandidat jurnal yang cocok untuk mutasi ini.<br />
                      <span className="text-xs">Ubah toleransi tanggal, atau jika ini transaksi perbankan riil, buat jurnal penyesuaian di bawah.</span>
                    </div>

                    {/* Quick Adjustment Card */}
                    <div className="p-3.5 rounded-lg border border-[var(--color-blue)] bg-[var(--color-blue-light)]/20 space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold uppercase tracking-wide text-[var(--color-blue)]">
                          + Jurnal Penyesuaian Langsung
                        </span>
                        <span className="text-xs font-semibold font-mono-num text-[var(--color-text)]">
                          {formatRp(selectedLine.nominal)} ({isMutasiOut ? 'Keluar' : 'Masuk'})
                        </span>
                      </div>

                      {/* Dropdown searchable leaf COAs (berbasis taksonomi, bebas preset regex) */}
                      <div>
                        <label className="text-xs font-medium block mb-1 text-[var(--color-text)]">
                          Akun Lawan Penyesuaian (COA):
                        </label>
                        <SearchableSelect
                          value={adjustingCoa}
                          onChange={(val) => setAdjustingCoa(val || '')}
                          options={quickAdjustSelectOptions}
                          placeholder="-- Pilih Akun COA Lawan --"
                          disabled={Boolean(snapshot)}
                        />
                      </div>

                      {/* Memo input */}
                      <div>
                        <label className="text-xs font-medium block mb-1 text-[var(--color-text)]">
                          Keterangan / Memo (Opsional):
                        </label>
                        <input
                          type="text"
                          value={adjustingMemo}
                          onChange={(e) => setAdjustingMemo(e.target.value)}
                          placeholder={selectedLine.keterangan || 'Keterangan penyesuaian'}
                          className="w-full rounded border border-[var(--color-border)] bg-white px-2.5 py-1.5 text-xs text-[var(--color-text)]"
                        />
                      </div>

                      <Button
                        size="sm"
                        variant="primary"
                        onClick={() => handleQuickAdjust()}
                        loading={submittingAdjust}
                        disabled={!adjustingCoa || Boolean(snapshot)}
                        className="w-full"
                      >
                        Buat Jurnal & Cocokkan Langsung
                      </Button>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-2 overflow-y-auto" style={{ maxHeight: '45vh' }}>
                    {candidates.map((c) => {
                      const matchKey = `${c.journal_kode}:${c.journal_line_id}`;
                      return (
                      <div key={matchKey} className="flex items-center justify-between p-3 rounded-md border border-[var(--color-border)] bg-[var(--color-bg)]">
                        <div className="min-w-0 mr-3">
                          <div className="text-sm font-medium truncate">{c.referensi}</div>
                          <div className="text-xs text-[var(--color-muted)] mt-0.5">
                            {formatDate(c.tanggal_jurnal)} · {c.journal_kode}
                          </div>
                          {c.keterangan && (
                            <div className="text-xs text-[var(--color-muted)] truncate">{c.keterangan}</div>
                          )}
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <span className="font-mono-num text-sm font-semibold">{formatRp(c.debit || c.kredit)}</span>
                          <Button
                            size="sm"
                            onClick={() => handleMatch(c)}
                            loading={matchingId === matchKey}
                            disabled={Boolean(snapshot)}
                          >
                            Match
                          </Button>
                        </div>
                      </div>
                    )})}
                  </div>
                )}
              </div>
            </div>
          )}
        </Card>
      </div>{/* end split view grid */}

      {/* ── Panel Sudah Dicocokkan — Koreksi Match Sebelum Finalisasi */}
      {!snapshot && (
        <Card padding="sm">
          <button
            className="w-full flex items-center justify-between text-sm font-semibold py-1"
            onClick={() => {
              setShowMatched((prev) => !prev);
              if (!showMatched && selectedAccountId && periode) {
                setLoadingMatched(true);
                getMatchedLines({ account_id: selectedAccountId, periode, limit: 500 })
                  .then((r) => setMatchedLines(r.data || r || []))
                  .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
                  .finally(() => setLoadingMatched(false));
              }
            }}
          >
            <span>
              Mutasi Sudah Dicocokkan
              {matchedLines.length > 0 && (
                <span className="ml-2 text-xs font-normal text-[var(--color-muted)]">({matchedLines.length} entri)</span>
              )}
            </span>
            <span className="text-[var(--color-muted)]">{showMatched ? '▲' : '▼'}</span>
          </button>
          {showMatched && (
            <div className="mt-3">
              <p className="text-xs text-[var(--color-muted)] mb-3 rounded bg-[var(--color-bg)] px-3 py-2">
                Daftar mutasi yang telah terekonsiliasi pada periode ini (baik manual via jurnal maupun otomatis via modul operasional). Mutasi rekonsiliasi manual dapat dibatalkan sebelum finalisasi; mutasi dari modul operasional dikunci dan pembatalannya mengikuti dokumen asalnya.
              </p>
              {loadingMatched ? (
                <div className="text-center text-[var(--color-muted)] py-6 text-sm">Memuat…</div>
              ) : matchedLines.length === 0 ? (
                <div className="text-center text-[var(--color-muted)] py-6 text-sm">Belum ada mutasi yang dicocokkan pada periode ini.</div>
              ) : (
                <div className="space-y-1 overflow-y-auto" style={{ maxHeight: '40vh' }}>
                  {matchedLines.map((line) => {
                    const modInfo = getModuleInfo(line.ref_module);
                    return (
                      <div
                        key={line.kode}
                        className="flex items-center justify-between px-3 py-2.5 rounded-md border border-[var(--color-border)] bg-[var(--color-bg)] gap-3"
                      >
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className={`text-xs font-semibold px-1.5 py-0.5 rounded ${line.tipe_mutasi === 'IN' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                              {line.tipe_mutasi === 'IN' ? 'Masuk' : 'Keluar'}
                            </span>
                            <span className={`text-[11px] font-semibold px-1.5 py-0.5 rounded border ${modInfo.badgeColor}`}>
                              {modInfo.label}
                            </span>
                            <span className="text-sm font-medium truncate">{line.keterangan || line.kode}</span>
                          </div>
                          <div className="text-xs text-[var(--color-muted)] mt-0.5">
                            {formatDate(line.tanggal)} &middot; {modInfo.isManual ? 'Jurnal' : 'Dokumen'}: <span className="font-mono">{line.matched_journal_kode}</span>
                          </div>
                        </div>
                        <div className="flex items-center gap-3 shrink-0">
                          <span className="font-mono-num text-sm font-semibold">{formatRp(line.nominal)}</span>
                          {modInfo.isManual ? (
                            <button
                              onClick={async () => {
                                if (unmatchingId === line.kode) return;
                                setUnmatchingId(line.kode);
                                try {
                                  await unmatchBankLine(line.kode);
                                  toast(`Match dibatalkan: ${line.kode}`, 'success');
                                  setMatchedLines((prev) => prev.filter((l) => l.kode !== line.kode));
                                  loadBankLines();
                                } catch (e) {
                                  toast(e?.message || 'Gagal membatalkan match', 'error');
                                } finally {
                                  setUnmatchingId(null);
                                }
                              }}
                              disabled={unmatchingId === line.kode}
                              className="text-xs px-2.5 py-1.5 rounded border border-[var(--color-red)] text-[var(--color-red)] hover:bg-red-50 transition-colors disabled:opacity-40 whitespace-nowrap"
                            >
                              {unmatchingId === line.kode ? 'Membatalkan…' : 'Batalkan Match'}
                            </button>
                          ) : (
                            <span
                              className="text-xs px-2.5 py-1.5 rounded border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-muted)] whitespace-nowrap cursor-not-allowed select-none"
                              title="Tautan dibuat otomatis oleh modul operasional. Pembatalan mutasi ini wajib dilakukan melalui dokumen aslinya di modul terkait."
                            >
                              🔒 Terkunci ({modInfo.label.replace('Otomatis: ', '')})
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </Card>
      )}
        </>
      )}

      {/* ── TAB 2: LAPORAN REKONSILIASI BANK (PREVIEW LAYAR DUAL-LEDGER) ── */}
      {activeTab === 'REPORT' && (
        <div className="space-y-4">
          {/* ── Print-Only Header (Muncul Saat Cetak via Browser window.print) ── */}
          <div className="print-only border-b-2 border-gray-800 pb-4 mb-4">
            <div className="flex justify-between items-start">
              <div>
                <div className="text-[10px] font-bold tracking-widest uppercase text-gray-600">
                  {(settingsMap?.company_name || settingsMap?.nama_usaha || 'PERUSAHAAN').toUpperCase()} &middot; SISTEM INFORMASI AKUNTANSI ERP
                </div>
                <h1 className="text-xl font-extrabold uppercase tracking-wide mt-1">
                  Laporan Rekonsiliasi Bank
                </h1>
                <div className="text-xs text-gray-600">
                  Dual-Ledger Paired Statement (Rekening Koran Bank vs Buku Besar GL)
                </div>
              </div>
              <div className="text-right text-xs">
                <div><span className="font-bold">Periode:</span> {periode}</div>
                <div>
                  <span className="font-bold">Status:</span>{' '}
                  {reportData?.summary?.status === 'FINALIZED' ? 'DIFINALISASI (SNAPSHOT)' : 'DALAM PROSES (LIVE DRAFT)'}
                </div>
                <div><span className="font-bold">Dicetak:</span> {new Date().toLocaleString('id-ID')}</div>
              </div>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-2 text-xs pt-2 border-t border-gray-300">
              <div>
                <span className="font-bold">Rekening Bank:</span> {selectedAccount ? formatAccountLabel(selectedAccount) : '-'}
              </div>
              <div className="text-right">
                <span className="font-bold">COA Buku Besar:</span> <span className="font-mono">{selectedAccount?.coa_kode || '-'}</span>
              </div>
            </div>
          </div>

          {/* ── Action & Subtitle Bar (no-print) ── */}
          <div className="flex flex-wrap items-center justify-between gap-3 no-print">
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-lg font-bold">
                  {selectedAccount ? formatAccountLabel(selectedAccount) : 'Pilih Rekening Bank'}
                </span>
                {reportData?.summary?.status === 'FINALIZED' ? (
                  <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800 border border-emerald-300">
                    Difinalisasi (Snapshot Terkunci)
                  </span>
                ) : (
                  <span className="rounded-full bg-blue-100 px-2.5 py-0.5 text-xs font-semibold text-blue-800 border border-blue-300">
                    Dalam Proses (Live Preview)
                  </span>
                )}
              </div>
              <div className="text-xs text-[var(--color-muted)] mt-0.5">
                Periode Statement: <span className="font-semibold">{periode}</span> &middot; COA Bank: <span className="font-mono">{selectedAccount?.coa_kode || '-'}</span>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="secondary"
                onClick={handleExportCsv}
                disabled={!filteredReportLines || filteredReportLines.length === 0}
              >
                Ekspor CSV
              </Button>
              <Button
                variant="secondary"
                onClick={() => window.print()}
                disabled={!reportData}
              >
                Cetak Layar (Print)
              </Button>
              <Button
                variant="primary"
                onClick={() => setActiveTab('WORKFLOW')}
              >
                Kembali ke Alur Pencocokan
              </Button>
            </div>
          </div>

          {/* ── Filter Controls Bar (no-print) ── */}
          <Card padding="sm" className="no-print">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
              {/* Filter 1: Rekening Bank */}
              <label className="text-xs font-medium text-[var(--color-text)]">
                Rekening Bank
                <select
                  value={selectedAccountId}
                  onChange={(e) => setSelectedAccountId(e.target.value)}
                  disabled={loadingAccounts || accounts.length === 0}
                  className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
                >
                  {accounts.map((acc) => (
                    <option key={acc.id} value={acc.id}>{formatAccountLabel(acc)}</option>
                  ))}
                </select>
              </label>

              {/* Filter 2: Periode Bulan */}
              <label className="text-xs font-medium text-[var(--color-text)]">
                Periode Statement
                <input
                  type="month"
                  value={periode}
                  onChange={(e) => setPeriode(e.target.value)}
                  className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
                />
              </label>

              {/* Filter 3: Status Hubungan Pasangan */}
              <label className="text-xs font-medium text-[var(--color-text)]">
                Status Hubungan Pasangan
                <select
                  value={reportStatusFilter}
                  onChange={(e) => setReportStatusFilter(e.target.value)}
                  className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
                >
                  <option value="ALL">Semua ({reportData?.lines?.length || 0})</option>
                  <option value="MATCHED">Cocok / Berpasangan ({reportData?.summary?.counts?.matched_pairs_count ?? reportData?.matched_count ?? 0})</option>
                  <option value="BANK_TIMING">Di Bank Saja ({reportData?.summary?.counts?.unmatched_bank_count ?? reportData?.bank_timing_count ?? 0})</option>
                  <option value="BOOK_TIMING">Di Buku Saja ({reportData?.summary?.counts?.unmatched_book_count ?? reportData?.book_timing_count ?? 0})</option>
                </select>
              </label>

              {/* Filter 4: Arah Mutasi */}
              <label className="text-xs font-medium text-[var(--color-text)]">
                Arah Mutasi
                <select
                  value={reportArahFilter}
                  onChange={(e) => setReportArahFilter(e.target.value)}
                  className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
                >
                  <option value="ALL">Semua Arah</option>
                  <option value="IN">Masuk / Penerimaan</option>
                  <option value="OUT">Keluar / Pengeluaran</option>
                </select>
              </label>

              {/* Filter 5: Pencarian Teks */}
              <label className="text-xs font-medium text-[var(--color-text)]">
                Pencarian Teks Cepat
                <input
                  type="text"
                  value={reportSearch}
                  onChange={(e) => setReportSearch(e.target.value)}
                  placeholder="Keterangan, ref, jurnal, akun..."
                  className="mt-1 w-full rounded border border-[var(--color-border)] bg-[var(--color-card)] px-2.5 py-2 text-xs text-[var(--color-text)]"
                />
              </label>
            </div>
          </Card>

          {/* ── Main Report Content ── */}
          {loadingReport ? (
            <Card padding="sm">
              <div className="py-16 text-center text-sm text-[var(--color-muted)]">
                <div className="inline-block animate-spin text-2xl mb-2">↻</div>
                <div>Memuat laporan rekonsiliasi bank beserta pasangan transaksinya…</div>
              </div>
            </Card>
          ) : !reportData ? (
            <Card padding="sm">
              <div className="py-16 text-center text-sm text-[var(--color-muted)]">
                Pilih rekening bank dan periode untuk menampilkan laporan rekonsiliasi.
              </div>
            </Card>
          ) : (
            <>
              {/* ── 4 Executive Financial Summary Cards ── */}
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
                {/* Card 1: Rekening Koran Bank */}
                <div className="rounded-lg border border-blue-200 bg-blue-50/50 p-3.5 dark:border-blue-900/50 dark:bg-blue-950/20">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-blue-700 dark:text-blue-400">
                    1. Rekening Koran Bank
                  </div>
                  <div className="mt-2 space-y-1 text-xs">
                    <div className="flex justify-between">
                      <span className="text-[var(--color-muted)]">Saldo Awal Bank:</span>
                      <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.bank_opening_balance ?? 0)}</span>
                    </div>
                    <div className="flex justify-between text-emerald-700 dark:text-emerald-400">
                      <span>Total Masuk (+):</span>
                      <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.bank_total_cr ?? 0)}</span>
                    </div>
                    <div className="flex justify-between text-red-700 dark:text-red-400">
                      <span>Total Keluar (-):</span>
                      <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.bank_total_db ?? 0)}</span>
                    </div>
                    <div className="pt-1.5 border-t border-blue-200 dark:border-blue-900/50 flex justify-between font-bold">
                      <span>Saldo Akhir Bank:</span>
                      <span className="font-mono-num text-sm">{formatRp(reportData?.summary?.bank_closing_balance ?? 0)}</span>
                    </div>
                  </div>
                </div>

                {/* Card 2: Buku Besar GL */}
                <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3.5 dark:border-emerald-900/50 dark:bg-emerald-950/20">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                    2. Buku Besar GL (Cash/Bank)
                  </div>
                  <div className="mt-2 space-y-1 text-xs">
                    <div className="flex justify-between">
                      <span className="text-[var(--color-muted)]">Saldo Awal Buku:</span>
                      <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.book_opening_balance ?? 0)}</span>
                    </div>
                    <div className="flex justify-between text-emerald-700 dark:text-emerald-400">
                      <span>Total Debet (+):</span>
                      <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.book_total_dr ?? 0)}</span>
                    </div>
                    <div className="flex justify-between text-red-700 dark:text-red-400">
                      <span>Total Kredit (-):</span>
                      <span className="font-mono-num font-medium">{formatRp(reportData?.summary?.book_total_cr ?? 0)}</span>
                    </div>
                    <div className="pt-1.5 border-t border-emerald-200 dark:border-emerald-900/50 flex justify-between font-bold">
                      <span>Saldo Akhir Buku:</span>
                      <span className="font-mono-num text-sm">{formatRp(reportData?.summary?.book_closing_balance ?? 0)}</span>
                    </div>
                  </div>
                </div>

                {/* Card 3: Penyesuaian Timing Differences */}
                <div className="rounded-lg border border-indigo-200 bg-indigo-50/50 p-3.5 dark:border-indigo-900/50 dark:bg-indigo-950/20">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-indigo-700 dark:text-indigo-400">
                    3. Penyesuaian (Timing Differences)
                  </div>
                  <div className="mt-2 space-y-1 text-xs">
                    <div className="flex justify-between">
                      <span className="text-[var(--color-muted)]">Bank Disesuaikan:</span>
                      <span className="font-mono-num font-semibold">{formatRp(reportData?.summary?.adjusted_bank_balance ?? 0)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[var(--color-muted)]">Buku Disesuaikan:</span>
                      <span className="font-mono-num font-semibold">{formatRp(reportData?.summary?.adjusted_book_balance ?? 0)}</span>
                    </div>
                    <div className="pt-1.5 border-t border-indigo-200 dark:border-indigo-900/50 text-[11px] text-[var(--color-muted)] space-y-0.5">
                      <div>Di Bank Belum GL: <span className="font-semibold text-amber-700">{reportData?.summary?.counts?.unmatched_bank_count ?? 0} entri</span></div>
                      <div>Di GL Belum Bank: <span className="font-semibold text-indigo-700">{reportData?.summary?.counts?.unmatched_book_count ?? 0} entri</span></div>
                    </div>
                  </div>
                </div>

                {/* Card 4: Status Integritas & Selisih */}
                <div className={`rounded-lg border p-3.5 ${
                  Number(reportData?.summary?.difference ?? 0) === 0
                    ? 'border-emerald-300 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950/30'
                    : 'border-amber-300 bg-amber-50 dark:border-amber-800 dark:bg-amber-950/30'
                }`}>
                  <div className="text-[11px] font-bold uppercase tracking-wider flex items-center justify-between">
                    <span className={Number(reportData?.summary?.difference ?? 0) === 0 ? 'text-emerald-800 dark:text-emerald-400' : 'text-amber-800 dark:text-amber-400'}>
                      4. Status Integritas
                    </span>
                    <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                      Number(reportData?.summary?.difference ?? 0) === 0 ? 'bg-emerald-200 text-emerald-900' : 'bg-amber-200 text-amber-900'
                    }`}>
                      {Number(reportData?.summary?.difference ?? 0) === 0 ? 'COCOK (BALANCED)' : 'TERDAPAT SELISIH'}
                    </span>
                  </div>
                  <div className="mt-2">
                    <div className="text-[11px] text-[var(--color-muted)]">Selisih Rekonsiliasi:</div>
                    <div className={`text-xl font-mono-num font-extrabold mt-0.5 ${
                      Number(reportData?.summary?.difference ?? 0) === 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-amber-700 dark:text-amber-400'
                    }`}>
                      {formatRp(reportData?.summary?.difference ?? 0)}
                    </div>
                    <div className="mt-2 text-xs text-[var(--color-muted)] pt-1.5 border-t border-[var(--color-border)]">
                      <span className="font-semibold text-emerald-700 dark:text-emerald-400">{reportData?.summary?.counts?.matched_pairs_count ?? 0}</span> pasang cocok dari {reportData?.summary?.counts?.total_bank_statements ?? 0} mutasi bank.
                    </div>
                  </div>
                </div>
              </div>

              {/* ── Dual-Ledger Paired Comparison Table ── */}
              <Card padding="none" className="overflow-hidden border border-[var(--color-border)]">
                <div className="p-3 border-b border-[var(--color-border)] flex flex-wrap items-center justify-between gap-2 bg-[var(--color-bg)]">
                  <div className="text-sm font-semibold flex items-center gap-2">
                    <span>Rincian Komparasi Dua Sisi (Rekening Koran vs Buku Besar GL)</span>
                    <span className="text-xs font-normal text-[var(--color-muted)]">
                      — Menampilkan {filteredReportLines.length} baris data
                    </span>
                  </div>
                  {reportSearch && (
                    <span className="text-xs text-[var(--color-muted)]">
                      Filter pencarian: "{reportSearch}"
                    </span>
                  )}
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    {/* Grouped Headers */}
                    <thead>
                      <tr className="border-b border-[var(--color-border)] text-[11px] uppercase tracking-wider font-bold">
                        <th colSpan={5} className="bg-blue-100/70 dark:bg-blue-950/40 text-blue-900 dark:text-blue-300 px-3 py-2 text-center border-r border-[var(--color-border)]">
                          Sisi Rekening Koran Bank
                        </th>
                        <th className="bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 px-3 py-2 text-center border-r border-[var(--color-border)]">
                          Status Pasangan
                        </th>
                        <th colSpan={6} className="bg-emerald-100/70 dark:bg-emerald-950/40 text-emerald-900 dark:text-emerald-300 px-3 py-2 text-center">
                          Sisi Jurnal Buku Besar GL
                        </th>
                      </tr>
                      <tr className="border-b border-[var(--color-border)] bg-[var(--color-bg)] font-semibold text-[11px] text-[var(--color-muted)]">
                        {/* Bank cols */}
                        <th className="px-3 py-2 whitespace-nowrap">Tanggal</th>
                        <th className="px-3 py-2 whitespace-nowrap">No Ref</th>
                        <th className="px-3 py-2 min-w-[180px]">Keterangan Bank</th>
                        <th className="px-3 py-2 text-right whitespace-nowrap">Masuk (Rp)</th>
                        <th className="px-3 py-2 text-right whitespace-nowrap border-r border-[var(--color-border)]">Keluar (Rp)</th>

                        {/* Status col */}
                        <th className="px-3 py-2 text-center whitespace-nowrap border-r border-[var(--color-border)]">Hubungan</th>

                        {/* GL cols */}
                        <th className="px-3 py-2 whitespace-nowrap">No Jurnal</th>
                        <th className="px-3 py-2 whitespace-nowrap">Tanggal</th>
                        <th className="px-3 py-2 min-w-[180px]">Keterangan Jurnal GL</th>
                        <th className="px-3 py-2 min-w-[150px]">Akun Lawan (Contra)</th>
                        <th className="px-3 py-2 text-right whitespace-nowrap">Debet (Rp)</th>
                        <th className="px-3 py-2 text-right whitespace-nowrap">Kredit (Rp)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--color-border)]">
                      {filteredReportLines.length === 0 ? (
                        <tr>
                          <td colSpan={12} className="py-12 text-center text-sm text-[var(--color-muted)]">
                            Tidak ada baris data yang cocok dengan kriteria filter.
                          </td>
                        </tr>
                      ) : (
                        filteredReportLines.map((row, idx) => {
                          const isMatched = row.line_type === 'MATCHED';
                          const isBankTiming = row.line_type === 'BANK_TIMING';
                          const isBookTiming = row.line_type === 'BOOK_TIMING';
                          const modInfo = row.journal_modul ? getModuleInfo(row.journal_modul) : null;
                          const contraCoaDisplay = row.contra_coa_kode
                            ? (row.contra_coa_nama ? `${row.contra_coa_kode} — ${row.contra_coa_nama}` : row.contra_coa_kode)
                            : '-';

                          return (
                            <tr
                              key={row.id || `${row.line_type}_${idx}`}
                              className={`hover:bg-[var(--color-bg)]/80 transition-colors ${
                                isBankTiming
                                  ? 'bg-amber-50/20'
                                  : isBookTiming
                                  ? 'bg-indigo-50/20'
                                  : ''
                              }`}
                            >
                              {/* Bank: Tanggal */}
                              <td className="px-3 py-2.5 whitespace-nowrap">
                                {isBookTiming ? (
                                  <span className="text-[var(--color-muted)] italic">-</span>
                                ) : (
                                  <span className="font-mono text-[11px]">{formatDate(row.tanggal)}</span>
                                )}
                              </td>

                              {/* Bank: Ref */}
                              <td className="px-3 py-2.5 whitespace-nowrap">
                                {isBookTiming ? (
                                  <span className="text-[var(--color-muted)] italic">-</span>
                                ) : (
                                  <span className="font-mono text-[11px] text-[var(--color-muted)]">{row.bank_statement_index_id || '-'}</span>
                                )}
                              </td>

                              {/* Bank: Keterangan */}
                              <td className="px-3 py-2.5">
                                {isBookTiming ? (
                                  <span className="text-[var(--color-muted)] italic text-[11px]">(Belum tercatat di rekening koran bank)</span>
                                ) : (
                                  <span className="font-medium text-[var(--color-text)]">{row.keterangan_bank}</span>
                                )}
                              </td>

                              {/* Bank: Masuk */}
                              <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
                                {row.bank_masuk > 0 ? (
                                  <span className="font-semibold text-emerald-700 dark:text-emerald-400">{formatRp(row.bank_masuk)}</span>
                                ) : (
                                  <span className="text-[var(--color-muted)]">-</span>
                                )}
                              </td>

                              {/* Bank: Keluar */}
                              <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num border-r border-[var(--color-border)]">
                                {row.bank_keluar > 0 ? (
                                  <span className="font-semibold text-red-700 dark:text-red-400">{formatRp(row.bank_keluar)}</span>
                                ) : (
                                  <span className="text-[var(--color-muted)]">-</span>
                                )}
                              </td>

                              {/* Status Column */}
                              <td className="px-3 py-2.5 text-center whitespace-nowrap border-r border-[var(--color-border)]">
                                {isMatched && (
                                  <span className="inline-flex items-center gap-1 rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300">
                                    ✓ Cocok
                                  </span>
                                )}
                                {isBankTiming && (
                                  <span className="inline-flex items-center rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800 dark:bg-amber-950/50 dark:text-amber-300" title="Mutasi bank belum dibukukan ke jurnal GL">
                                    Di Bank Saja
                                  </span>
                                )}
                                {isBookTiming && (
                                  <span className="inline-flex items-center rounded bg-indigo-100 px-2 py-0.5 text-[11px] font-semibold text-indigo-800 dark:bg-indigo-950/50 dark:text-indigo-300" title="Jurnal GL belum muncul di rekening koran bank">
                                    Di Buku Saja
                                  </span>
                                )}
                              </td>

                              {/* GL: No Jurnal & Modul */}
                              <td className="px-3 py-2.5 whitespace-nowrap">
                                {isBankTiming ? (
                                  <span className="text-[var(--color-muted)] italic">-</span>
                                ) : (
                                  <div className="flex items-center gap-1.5">
                                    <span className="font-mono font-semibold text-[11px] text-[var(--color-text)]">
                                      {row.matched_journal_kode}
                                    </span>
                                    {modInfo && (
                                      <span className={`text-[10px] px-1 py-0.2 rounded border ${modInfo.badgeColor}`}>
                                        {modInfo.label.replace('Otomatis: ', '').replace('Manual: ', '')}
                                      </span>
                                    )}
                                  </div>
                                )}
                              </td>

                              {/* GL: Tanggal */}
                              <td className="px-3 py-2.5 whitespace-nowrap">
                                {isBankTiming ? (
                                  <span className="text-[var(--color-muted)] italic">-</span>
                                ) : (
                                  <span className="font-mono text-[11px]">{formatDate(row.journal_tanggal)}</span>
                                )}
                              </td>

                              {/* GL: Keterangan */}
                              <td className="px-3 py-2.5">
                                {isBankTiming ? (
                                  <span className="text-[var(--color-muted)] italic text-[11px]">(Belum dijurnal di Buku Besar)</span>
                                ) : (
                                  <span className="text-[var(--color-text)]">{row.journal_keterangan || '-'}</span>
                                )}
                              </td>

                              {/* GL: Akun Lawan (Contra COA) */}
                              <td className="px-3 py-2.5">
                                {isBankTiming ? (
                                  <span className="text-[var(--color-muted)] italic">-</span>
                                ) : (
                                  <span className="font-medium text-blue-700 dark:text-blue-300 text-[11px]">
                                    {contraCoaDisplay}
                                  </span>
                                )}
                              </td>

                              {/* GL: Debet */}
                              <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
                                {row.gl_debet > 0 ? (
                                  <span className="font-semibold text-emerald-700 dark:text-emerald-400">{formatRp(row.gl_debet)}</span>
                                ) : (
                                  <span className="text-[var(--color-muted)]">-</span>
                                )}
                              </td>

                              {/* GL: Kredit */}
                              <td className="px-3 py-2.5 text-right whitespace-nowrap font-mono-num">
                                {row.gl_kredit > 0 ? (
                                  <span className="font-semibold text-red-700 dark:text-red-400">{formatRp(row.gl_kredit)}</span>
                                ) : (
                                  <span className="text-[var(--color-muted)]">-</span>
                                )}
                              </td>
                            </tr>
                          );
                        })
                      )}
                    </tbody>

                    {/* Table Footer with Totals */}
                    {filteredReportLines.length > 0 && (
                      <tfoot>
                        <tr className="border-t-2 border-[var(--color-border)] bg-[var(--color-bg)] font-bold text-xs">
                          <td colSpan={3} className="px-3 py-2.5 text-right uppercase tracking-wider text-[var(--color-muted)]">
                            Total Terfilter (Bank):
                          </td>
                          <td className="px-3 py-2.5 text-right font-mono-num text-emerald-700 dark:text-emerald-400">
                            {formatRp(reportTotals.bankMasuk)}
                          </td>
                          <td className="px-3 py-2.5 text-right font-mono-num text-red-700 dark:text-red-400 border-r border-[var(--color-border)]">
                            {formatRp(reportTotals.bankKeluar)}
                          </td>
                          <td className="px-3 py-2.5 border-r border-[var(--color-border)]"></td>
                          <td colSpan={4} className="px-3 py-2.5 text-right uppercase tracking-wider text-[var(--color-muted)]">
                            Total Terfilter (GL):
                          </td>
                          <td className="px-3 py-2.5 text-right font-mono-num text-emerald-700 dark:text-emerald-400">
                            {formatRp(reportTotals.glDebet)}
                          </td>
                          <td className="px-3 py-2.5 text-right font-mono-num text-red-700 dark:text-red-400">
                            {formatRp(reportTotals.glKredit)}
                          </td>
                        </tr>
                      </tfoot>
                    )}
                  </table>
                </div>
              </Card>
            </>
          )}
        </div>
      )}
    </div>
  );
}
