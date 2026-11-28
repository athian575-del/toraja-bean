import { getLocalDateStr, getLocalMonthStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
/*
 * [FULL FROZEN FILE]
 * =================================================================================
 * [AI CONTEXT] ACTIVE DATABASE TABLES FOR THIS MODULE
 * MASTER REFERENCE: employees
 * TRANSACTION HEADER: gaji_header
 * TRANSACTION LINES: gaji_lines
 * =================================================================================
 */
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getGaji, createGaji, updateGaji, voidGaji, getGajiDraft, calculateGajiDraft, getReportHistoriIndividu, previewPayslip, printPayslip } from '../api/payroll';
import KasbonMutasiModal from '../components/payroll/KasbonMutasiModal';

const getInitials = (name) => {
  if (!name) return '??';
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
};

// ── Formatters ──────────────────────────────────────────────────────────────────
/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

const formatInputUang = (val) => {
  if (val === null || val === undefined || val === '') return '';
  if (String(val) === '0') return '0';
  const num = parseInt(String(val).replace(/[^0-9]/g, ''), 10);
  if (isNaN(num)) return '';
  return new Intl.NumberFormat('id-ID').format(num);
};

const sanitizeInputUang = (val) => String(val).replace(/[^0-9]/g, '') || '0';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (d) => {
 *   if (!d) return '-';
 *   const dp = d.split('-');
 *   if (dp.length === 2) {
 *     const dt = new Date(`${d}-01`);
 *     return dt.toLocaleDateString('id-ID', { month: 'long', year: 'numeric' });
 *   }
 *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
 * };
 * ============================================================================== */

const curMonth = () => getLocalMonthStr();
const today = () => getLocalDateStr();

const getDefaultPayrollValues = (periodStr) => {
  if (!periodStr) return { tanggal: today(), keterangan: '' };
  const defaultTanggal = `${periodStr}-25`;
  const defaultKet = `Gaji Bulan ${formatDate(periodStr)}`;
  return { tanggal: defaultTanggal, keterangan: defaultKet };
};

const getLastDayOfMonth = (periodStr) => {
  if (!periodStr || !/^\d{4}-\d{2}$/.test(periodStr)) return '';
  const [y, m] = periodStr.split('-').map(Number);
  const lastDay = new Date(y, m, 0).getDate();
  return `${periodStr}-${String(lastDay).padStart(2, '0')}`;
};

const STATUS_COLORS = {
  POSTED: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  DRAFT:  'bg-[var(--color-amber-light)] text-[var(--color-warning)]',
  VOID:   'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
};

// Live THP estimate — calculated entirely in frontend, no API call
// Backend formula (Phase 1 / Zero-Statutory): THP = Gross - Kasbon - Pot.Lain
// Tax (BPJS, PPh21) currently forced to 0 in backend (gaji_service.py Zero-Statutory Mode)
const calcLiveTHP = (l) => {
  const hk   = parseFloat(l.hari_kerja || 0);
  const gp   = parseFloat(l.gaji_pokok || 0);
  const tj   = parseFloat(l.tunj_jabatan || 0);
  const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
  const tm   = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_makan_standar || 0));
  const tt   = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_transport_standar || 0));
  const lemb = parseFloat(l.lembur || 0);
  const tlain = parseFloat(l.tunj_lain || 0);
  const pKsb  = parseFloat(l.pot_kasbon || 0);
  const pLain = parseFloat(l.pot_lain || 0);
  const tax   = parseFloat(l.pot_bpjs_kes || 0) + parseFloat(l.pot_bpjs_tk || 0) + parseFloat(l.pot_pph21 || 0);
  return Math.max(0, gp + tj + tm + tt + lemb + tlain - tax - pKsb - pLain);
};

// ── Page Component ──────────────────────────────────────────────────────────────
export default function GajiKantorPage() {
  const { toast } = useToast();
  const [rows, setRows]       = useState([]);
  const [loading, setLoading] = useState(true);
  const [view, setView]       = useState('list');   // 'list' | 'setup' | 'review'
  const [editMode, setEditMode] = useState(false);
  const [editKode, setEditKode] = useState(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailData, setDetailData] = useState(null);

  // ── Slip Gaji & Counter Audit Modal ──
  const [slipOpen, setSlipOpen]       = useState(false);
  const [slipLine, setSlipLine]       = useState(null);
  const [slipHistory, setSlipHistory] = useState([]);
  const [loadingSlip, setLoadingSlip] = useState(false);
  const [printingSlip, setPrintingSlip] = useState(false);

  const handlePreviewSlip = async () => {
    if (!slipLine) return;
    setPrintingSlip(true);
    try {
      await previewPayslip(editKode || slipLine.header_kode || form.kode, slipLine.employee_kode);
    } catch (err) {
      toast(err?.message || 'Gagal preview slip gaji', 'error');
    } finally {
      setPrintingSlip(false);
    }
  };

  const handlePrintSlip = async () => {
    if (!slipLine) return;
    setPrintingSlip(true);
    try {
      await printPayslip(editKode || slipLine.header_kode || form.kode, slipLine.employee_kode);
      toast('Mencetak slip...', 'success');
    } catch (err) {
      toast(err?.message || 'Gagal mencetak slip gaji', 'error');
    } finally {
      setPrintingSlip(false);
    }
  };

  const [form, setForm] = useState(() => {
    const initPeriode = curMonth();
    const initDefaults = getDefaultPayrollValues(initPeriode);
    return {
      periode: initPeriode,
      tanggal: initDefaults.tanggal,
      keterangan: initDefaults.keterangan,
      lines: [],
    };
  });

  const handlePeriodeChange = useCallback((newPeriode) => {
    setForm(prev => {
      if (!newPeriode) return { ...prev, periode: newPeriode };
      const oldDefaults = getDefaultPayrollValues(prev.periode);
      const newDefaults = getDefaultPayrollValues(newPeriode);

      // Cek apakah tanggal sebelumnya adalah default (tgl 25, today, akhir bulan, atau kosong)
      const wasOldLastDay = prev.periode && prev.tanggal === getLastDayOfMonth(prev.periode);
      const wasDefaultTanggal = !prev.tanggal ||
        prev.tanggal === oldDefaults.tanggal ||
        prev.tanggal === today() ||
        (prev.periode && prev.tanggal === `${prev.periode}-25`);

      let nextTanggal = prev.tanggal;
      if (wasOldLastDay) {
        nextTanggal = getLastDayOfMonth(newPeriode);
      } else if (wasDefaultTanggal) {
        nextTanggal = newDefaults.tanggal;
      }

      // Cek apakah keterangan sebelumnya adalah default lama atau kosong -> perbarui ke nama bulan baru
      const isKetDefault = !prev.keterangan ||
        prev.keterangan === oldDefaults.keterangan ||
        prev.keterangan === `Gaji Bulan ${prev.periode}` ||
        (prev.periode && prev.keterangan === `Gaji Bulan ${formatDate(prev.periode)}`);
      const nextKeterangan = isKetDefault ? newDefaults.keterangan : prev.keterangan;

      return {
        ...prev,
        periode: newPeriode,
        tanggal: nextTanggal,
        keterangan: nextKeterangan,
      };
    });
  }, []);

  const [isCalculating, setIsCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  // Set of employee_kode that are excluded from this payroll batch
  const [skippedSet, setSkippedSet] = useState(new Set());
  const [kasbonModal, setKasbonModal] = useState({ isOpen: false, personType: 'EMPLOYEE', personKode: '', personNama: '' });
  const [tableSearch, setTableSearch] = useState('');

  const toggleSkip = useCallback((kode) => {
    setSkippedSet(prev => {
      const next = new Set(prev);
      if (next.has(kode)) next.delete(kode);
      else next.add(kode);
      return next;
    });
  }, []);

  const handleToggleAll = useCallback((selectAll) => {
    if (selectAll) {
      setSkippedSet(new Set());
    } else {
      const allCodes = new Set(form.lines.map(l => l.employee_kode).filter(Boolean));
      setSkippedSet(allCodes);
    }
  }, [form.lines]);

  const handleBulkSetHari = useCallback((days) => {
    setForm(prev => ({
      ...prev,
      lines: prev.lines.map(line => {
        if (skippedSet.has(line.employee_kode)) return line;
        const isWeeklyAllowance = line.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
        const safeHk = parseFloat(days || 0);
        return {
          ...line,
          hari_kerja: safeHk,
          tunj_makan: isWeeklyAllowance ? 0 : (safeHk * parseFloat(line.tunj_makan_standar || 0)),
          tunj_transport: isWeeklyAllowance ? 0 : (safeHk * parseFloat(line.tunj_transport_standar || 0)),
        };
      })
    }));
    toast(`Berhasil mengisi ${days} hari kerja untuk semua staf aktif`, 'info');
  }, [skippedSet, toast]);

  const activeStaffCount = useMemo(() => {
    return form.lines.filter(l => !skippedSet.has(l.employee_kode)).length;
  }, [form.lines, skippedSet]);

  const displayedLines = useMemo(() => {
    return form.lines
      .map((line, originalIndex) => ({ line, originalIndex }))
      .filter(({ line }) => {
        if (!tableSearch.trim()) return true;
        const term = tableSearch.toLowerCase().trim();
        const nama = (line.employee_nama || '').toLowerCase();
        const kode = (line.employee_kode || '').toLowerCase();
        const jabatan = (line.jabatan || '').toLowerCase();
        return nama.includes(term) || kode.includes(term) || jabatan.includes(term);
      });
  }, [form.lines, tableSearch]);

  // ── Data Load ───────────────────────────────────────────────────────────────
  const load = useCallback(() => {
    setLoading(true);
    getGaji()
      .then((res) => setRows(Array.isArray(res) ? res : (res.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  // Reset skipped set when entering a new draft or edit
  const handleGenerateDraft = async () => {
    if (!form.periode || !form.tanggal) {
      toast('Periode dan Tanggal wajib diisi', 'error'); return;
    }
    setIsCalculating(true);
    try {
      const res = await getGajiDraft(form.periode);
      const rawDraft = Array.isArray(res) ? res[0] : (res.data || res);

      // Spread to avoid mutating the response object directly (immutability)
      const draftData = {
        ...rawDraft,
        tanggal:             form.tanggal,
        keterangan:          form.keterangan || `Gaji Bulan ${form.periode}`,
        // Force hari_kerja = 0 on all lines so user fills from absensi aktual
        lines: Array.isArray(rawDraft.lines)
          ? rawDraft.lines.map(l => ({
              ...l,
              hari_kerja:    0,
              lembur:        0,
              tunj_lain:     0,
              tunj_lain_ket: '',
              pot_kasbon:    0,
              pot_lain:      0,
              pot_lain_ket:  '',
              gaji_pokok_master: l.gaji_pokok,
              tunj_jabatan_master: l.tunj_jabatan,
              tunj_makan_master: l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' ? 0 : l.tunj_makan_standar,
              tunj_transport_master: l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' ? 0 : l.tunj_transport_standar,
              tunj_makan_standar: l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' ? 0 : l.tunj_makan_standar,
              tunj_transport_standar: l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN' ? 0 : l.tunj_transport_standar,
              anchor_1: l.anchor_1,
            }))
          : [],
      };

      setSkippedSet(new Set());
      setTableSearch('');
      setForm(draftData);
      setView('review');
    } catch (e) {
      toast(e?.message || 'Gagal memuat daftar karyawan', 'error');
    } finally {
      setIsCalculating(false);
    }
  };

  // ── Inline Line Edit ─────────────────────────────────────────────────────────
  // [OVERRIDE FROZEN FUNCTION: handleLineChange — T-03 K-06 Indikator Kasbon Non-Blocking]
  // Called on every keystroke — no API call. THP is calculated live in frontend.
  const handleLineChange = useCallback((idx, field, value) => {
    setForm(prev => {
      const newLines = [...prev.lines];
      const nextLine = { ...newLines[idx], [field]: value };

      // Auto-update Makan & Transport when hari_kerja changes
      // NaN guard: user may clear the field mid-typing — treat empty/NaN as 0
      if (field === 'hari_kerja') {
        const hk = parseFloat(value || 0);
        const safeHk = isNaN(hk) ? 0 : hk;
        const isWeeklyAllowance = nextLine.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
        nextLine.tunj_makan     = isWeeklyAllowance ? 0 : (safeHk * parseFloat(nextLine.tunj_makan_standar || 0));
        nextLine.tunj_transport = isWeeklyAllowance ? 0 : (safeHk * parseFloat(nextLine.tunj_transport_standar || 0));
      }

      if (field === 'pot_kasbon' && nextLine.saldo_kasbon !== undefined && nextLine.saldo_kasbon !== null) {
        const pKsbNum = parseFloat(value || 0);
        const saldoNum = parseFloat(nextLine.saldo_kasbon || 0);
        const exceeded = pKsbNum > 0 && pKsbNum > saldoNum;
        nextLine.is_kasbon_exceeded = exceeded;
        nextLine.kasbon_warning = exceeded
          ? `Potongan kasbon melebihi catatan saldo sistem (tercatat: ${formatRp(saldoNum)}). Tetap diproses sesuai instruksi operasional.`
          : null;
      }

      newLines[idx] = nextLine;
      return { ...prev, lines: newLines };
    });
  // ARCHIVED: }, []);
  }, [setForm]);

  // ── Explicit Backend Recalculate ─────────────────────────────────────────────
  // Only called on user request ("Hitung Ulang") — not on every keystroke
  const handleRecalculate = async () => {
    setIsCalculating(true);
    try {
      const calcRes = await calculateGajiDraft(form);
      setForm(calcRes.data || calcRes);
      toast('Penghitungan ulang selesai', 'success');
    } catch (e) {
      toast(e?.message || 'Gagal kalkulasi ulang', 'error');
    } finally {
      setIsCalculating(false);
    }
  };

  const handleSave = async (status) => {
    // Exclude skipped employees from payload
    const activeLines = form.lines.filter(l => !skippedSet.has(l.employee_kode));

    if (activeLines.length === 0) {
      if (editMode) {
        if (window.confirm("Anda telah menghapus (skip) semua baris karyawan.\n\nSistem akan merubah status dokumen ini menjadi VOID agar nomor urut dokumen tetap terjaga (tidak lompat).\n\nLanjutkan pembatalan Draft ini?")) {
          setSaving(true);
          try {
            await voidGaji(editKode);
            toast('Draft berhasil dibatalkan (VOID)', 'success');
            setView('list');
            load();
          } catch (e) {
            toast(e?.message || 'Gagal void draft', 'error');
          } finally {
            setSaving(false);
          }
        }
        return;
      } else {
        toast('Tidak dapat menyimpan gaji kosong. Masukkan minimal 1 karyawan aktif.', 'error');
        return;
      }
    }

    // Validate: warn if any active employee with daily allowances still has 0 hari_kerja
    const zeroHK = activeLines.filter(l => {
      const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
      const hasDailyAllowance = (parseFloat(l.tunj_makan_standar || 0) > 0 || parseFloat(l.tunj_transport_standar || 0) > 0) && !isWeeklyAllowance;
      return hasDailyAllowance && parseFloat(l.hari_kerja || 0) === 0;
    });
    if (zeroHK.length > 0 && status === 'Posted') {
      const names = zeroHK.map(l => l.employee_nama).join(', ');
      if (!window.confirm(`${zeroHK.length} karyawan aktif dengan tunjangan harian masih memiliki hari kerja = 0:\n${names}\n\nLanjutkan posting?`)) return;
    }

    // Validate negative THP
    const negativeNet = activeLines.filter(l => {
      const hk   = parseFloat(l.hari_kerja || 0);
      const gp   = parseFloat(l.gaji_pokok || 0);
      const tj   = parseFloat(l.tunj_jabatan || 0);
      const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
      const tm   = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_makan_standar || 0));
      const tt   = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_transport_standar || 0));
      const lemb = parseFloat(l.lembur || 0);
      const tlain = parseFloat(l.tunj_lain || 0);
      const pKsb  = parseFloat(l.pot_kasbon || 0);
      const pLain = parseFloat(l.pot_lain || 0);
      const tax   = parseFloat(l.pot_bpjs_kes || 0) + parseFloat(l.pot_bpjs_tk || 0) + parseFloat(l.pot_pph21 || 0);
      return (gp + tj + tm + tt + lemb + tlain - tax - pKsb - pLain) < 0;
    });
    if (negativeNet.length > 0) {
      const names = negativeNet.map(l => l.employee_nama).join(', ');
      toast(`Gaji bersih (THP) tidak boleh bernilai negatif: ${names}`, 'error');
      return;
    }

    setSaving(true);
    try {
      const payload = { ...form, lines: activeLines, status };
      if (editMode) {
        await updateGaji(editKode, payload);
      } else {
        await createGaji(payload);
      }
      toast(`Gaji berhasil ${status === 'Draft' ? 'disimpan sebagai Draft' : 'diposting ke Jurnal'}`, 'success');
      setView('list');
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };


  // ── Edit Draft ───────────────────────────────────────────────────────────────
  const handleEditDraft = async (row) => {
    setIsCalculating(true);
    try {
      // Tarik master karyawan untuk periode ini untuk menemukan siapa saja yang sebelumnya di-skip
      const res = await getGajiDraft(row.periode);
      const masterData = Array.isArray(res) ? res[0] : (res.data || res);
      const masterLines = Array.isArray(masterData.lines) ? masterData.lines : [];

      const existingLines = (row.lines || []).map(l => {
        const m = masterLines.find(x => x.employee_kode === l.employee_kode) || {};
        return { 
          ...l,
          gaji_pokok_master: m.gaji_pokok || 0,
          tunj_jabatan_master: m.tunj_jabatan || 0,
          tunj_makan_master: m.tunj_makan_standar || 0,
          tunj_transport_master: m.tunj_transport_standar || 0,
        };
      });
      const existingKodes = new Set(existingLines.map(l => l.employee_kode));
      const newSkippedSet = new Set();

      // Injeksi kembali karyawan yang tidak ada di draft (berarti sebelumnya di-uncheck)
      masterLines.forEach(ml => {
        if (!existingKodes.has(ml.employee_kode)) {
          existingLines.push({
            ...ml,
            hari_kerja:    0,
            lembur:        0,
            tunj_lain:     0,
            tunj_lain_ket: '',
            pot_kasbon:    0,
            pot_lain:      0,
            pot_lain_ket:  '',
            gaji_pokok_master: ml.gaji_pokok,
            tunj_jabatan_master: ml.tunj_jabatan,
            tunj_makan_master: ml.tunj_makan_standar,
            tunj_transport_master: ml.tunj_transport_standar,
          });
          newSkippedSet.add(ml.employee_kode);
        }
      });

      setForm({
        no_dokumen:           row.kode,
        periode:              row.periode,
        tanggal:              row.tanggal,
        keterangan:           row.keterangan || '',
        lines: existingLines,
      });
      setEditMode(true);
      setEditKode(row.kode);
      setSkippedSet(newSkippedSet);
      setTableSearch('');
      setView('review');
    } catch (e) {
      toast(e?.message || 'Gagal memuat master karyawan', 'error');
    } finally {
      setIsCalculating(false);
    }
  };

  // ── Slip Gaji & Counter Audit Handler ────────────────────────────────────────
  const handleShowSlip = async (line) => {
    setSlipLine(line);
    setSlipOpen(true);
    setLoadingSlip(true);
    try {
      const res = await getReportHistoriIndividu({ employee_kode: line.employee_kode });
      const historyData = Array.isArray(res) ? res : (res.data || []);
      const curPeriode = form.periode || curMonth();
      // saring history pada periode yang sama (selain draft saat ini jika sedang edit)
      const curMonthHist = historyData.filter(h => h.periode === curPeriode && h.no_dokumen !== form.no_dokumen);
      setSlipHistory(curMonthHist);
    } catch (e) {
      console.error('Gagal memuat histori slip:', e);
      setSlipHistory([]);
    } finally {
      setLoadingSlip(false);
    }
  };

  // ── Live Summary & Table Totals ───────────────────────────────────────────────
  const summary = useMemo(() => {
    const s = {
      gross: 0,
      deductions: 0,
      thp: 0,
      skipped: skippedSet.size,
      totHari: 0,
      totGajiPokok: 0,
      totTunjJabatan: 0,
      totMakan: 0,
      totTransport: 0,
      totLembur: 0,
      totTunjLain: 0,
      totKasbon: 0,
      totPotLain: 0,
    };
    form.lines.forEach(l => {
      if (skippedSet.has(l.employee_kode)) return; // exclude skipped
      const hk    = parseFloat(l.hari_kerja || 0);
      const gp    = parseFloat(l.gaji_pokok || 0);
      const tj    = parseFloat(l.tunj_jabatan || 0);
      const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
      const tm    = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_makan_standar || 0));
      const tt    = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_transport_standar || 0));
      const lemb  = parseFloat(l.lembur || 0);
      const tlain = parseFloat(l.tunj_lain || 0);
      const g     = gp + tj + tm + tt + lemb + tlain;
      const d     = parseFloat(l.pot_kasbon || 0) + parseFloat(l.pot_lain || 0) +
                    parseFloat(l.pot_bpjs_kes || 0) + parseFloat(l.pot_bpjs_tk || 0) +
                    parseFloat(l.pot_pph21 || 0);
      s.gross        += g;
      s.deductions   += d;
      s.thp          += Math.max(0, g - d);
      s.totHari      += hk;
      s.totGajiPokok += gp;
      s.totTunjJabatan += tj;
      s.totMakan     += tm;
      s.totTransport += tt;
      s.totLembur    += lemb;
      s.totTunjLain  += tlain;
      s.totKasbon    += parseFloat(l.pot_kasbon || 0);
      s.totPotLain   += parseFloat(l.pot_lain || 0);
    });
    return s;
  }, [form.lines, skippedSet]);

  const handleVoidGaji = async (kode) => {
    if (!window.confirm(`Yakin ingin membatalkan dokumen gaji ${kode}?\n\nJika dokumen berstatus Posted, sistem akan membuat jurnal pembalik (reversal) secara otomatis.`)) {
      return;
    }
    setSaving(true);
    try {
      await voidGaji(kode);
      toast(`Dokumen gaji ${kode} berhasil dibatalkan (VOID)`, 'success');
      if (detailOpen) {
        setDetailOpen(false);
        setDetailData(null);
      }
      load();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan dokumen gaji', 'error');
    } finally {
      setSaving(false);
    }
  };

  // ── List Columns ─────────────────────────────────────────────────────────────
  const listColumns = [
    { key: 'periode',       label: 'Periode',        width: '130px', render: (v) => formatDate(v) },
    { key: 'no_dokumen',    label: 'No Dokumen',      width: '150px', render: (v) => <span className="font-mono-num text-xs">{v}</span> },
    { key: 'tanggal',       label: 'Tgl Pencatatan',  width: '125px', render: (v) => formatDate(v) },
    { key: 'keterangan',    label: 'Keterangan',      render: (v) => <span className="text-[var(--color-muted)] text-xs">{v || '-'}</span> },
    { key: 'total_pegawai', label: 'Pegawai',          width: '80px' },
    {
      key: 'total_take_home', label: 'Total THP', width: '140px',
      render: (v) => <span className="font-mono-num font-medium text-[var(--color-green-dark)]">{formatRp(v)}</span>,
    },
    {
      key: 'status', label: 'Status', width: '90px',
      render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[v?.toUpperCase()] || ''}`}>{v}</span>,
    },
    {
      key: '_actions', label: '', width: '180px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          <Button size="sm" variant="ghost" onClick={() => {
            if (row.status === 'Draft') handleEditDraft(row);
            else { setDetailData(row); setDetailOpen(true); }
          }}>{row.status === 'Draft' ? 'Lanjut Edit' : 'Detail'}</Button>
          {row.status !== 'Void' && (
            <Button size="sm" variant="danger" onClick={() => handleVoidGaji(row.no_dokumen || row.kode)} disabled={saving}>
              Void
            </Button>
          )}
        </div>
      ),
    },
  ];

  // ═══════════════════════════════════════════════════════════════════
  // VIEW: SETUP
  // ═══════════════════════════════════════════════════════════════════
  if (view === 'setup') {
    const isDateMismatch = form.tanggal && form.periode && !form.tanggal.startsWith(form.periode);
    const lastDay = getLastDayOfMonth(form.periode);
    const isCurrentMonth = form.periode && today().startsWith(form.periode);

    return (
      <div className="max-w-lg mx-auto mt-10">
        <h2 className="text-2xl font-bold mb-1 text-center">Buat Batch Gaji Baru</h2>
        <p className="text-center text-sm text-[var(--color-muted)] mb-6">
          Sistem akan memuat daftar karyawan aktif dengan komponen gaji default dari master data.<br />
          Hari kehadiran diisi secara manual berdasarkan absensi aktual di tahap berikutnya.
        </p>
        <Card padding="lg" className="space-y-5">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-semibold mb-1">Periode Penggajian</label>
              <input
                type="month"
                className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:ring-2 focus:ring-[var(--color-primary)] outline-none font-medium"
                value={form.periode}
                onChange={(e) => handlePeriodeChange(e.target.value)}
              />
              <span className="block text-[11px] text-[var(--color-muted)] mt-1">
                {formatDate(form.periode)}
              </span>
            </div>
            <div>
              <label className="block text-sm font-semibold mb-1">Tanggal Pengakuan Utang</label>
              <input
                type="date"
                className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:ring-2 focus:ring-[var(--color-primary)] outline-none font-medium"
                value={form.tanggal}
                onChange={(e) => setForm(p => ({ ...p, tanggal: e.target.value }))}
              />
              <div className="flex items-center gap-1.5 mt-1.5 flex-wrap">
                <span className="text-[11px] text-[var(--color-muted)]">Pilihan cepat:</span>
                <button
                  type="button"
                  onClick={() => setForm(p => ({ ...p, tanggal: `${p.periode}-25` }))}
                  className={`text-[11px] px-2 py-0.5 rounded border transition-colors cursor-pointer ${
                    form.tanggal === `${form.periode}-25`
                      ? 'border-[var(--color-primary)] bg-[var(--color-primary-light)] text-[var(--color-primary)] font-semibold'
                      : 'border-[var(--color-border)] bg-[var(--color-card)] hover:bg-[var(--color-bg)] text-[var(--color-text)]'
                  }`}
                  title="Pilih tanggal 25 (standar cut-off payroll)"
                >
                  Tgl 25
                </button>
                {lastDay && (
                  <button
                    type="button"
                    onClick={() => setForm(p => ({ ...p, tanggal: lastDay }))}
                    className={`text-[11px] px-2 py-0.5 rounded border transition-colors cursor-pointer ${
                      form.tanggal === lastDay
                        ? 'border-[var(--color-primary)] bg-[var(--color-primary-light)] text-[var(--color-primary)] font-semibold'
                        : 'border-[var(--color-border)] bg-[var(--color-card)] hover:bg-[var(--color-bg)] text-[var(--color-text)]'
                    }`}
                    title="Pilih hari terakhir dalam bulan"
                  >
                    Akhir Bulan
                  </button>
                )}
                {isCurrentMonth && (
                  <button
                    type="button"
                    onClick={() => setForm(p => ({ ...p, tanggal: today() }))}
                    className={`text-[11px] px-2 py-0.5 rounded border transition-colors cursor-pointer ${
                      form.tanggal === today()
                        ? 'border-[var(--color-primary)] bg-[var(--color-primary-light)] text-[var(--color-primary)] font-semibold'
                        : 'border-[var(--color-border)] bg-[var(--color-card)] hover:bg-[var(--color-bg)] text-[var(--color-text)]'
                    }`}
                    title="Pilih tanggal hari ini"
                  >
                    Hari Ini
                  </button>
                )}
              </div>
              {isDateMismatch && (
                <p className="text-[11px] text-[var(--color-warning)] mt-1.5 flex items-center gap-1">
                  <span>⚠️ Bulan tanggal pengakuan berbeda dengan periode ({form.periode})</span>
                </p>
              )}
            </div>
          </div>
          <div>
            <label className="block text-sm font-semibold mb-1">Keterangan</label>
            <input
              type="text"
              className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:ring-2 focus:ring-[var(--color-primary)] outline-none"
              placeholder={`Gaji Bulan ${formatDate(form.periode)}`}
              value={form.keterangan}
              onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))}
            />
            <span className="block text-[11px] text-[var(--color-muted)] mt-1">
              Catatan yang muncul di daftar penggajian dan jurnal pembukuan
            </span>
          </div>
          <div className="pt-4 border-t border-[var(--color-border)] flex gap-3">
            <Button variant="secondary" className="w-full" onClick={() => setView('list')}>Batal</Button>
            <Button className="w-full" onClick={handleGenerateDraft} loading={isCalculating}>
              Muat Daftar Karyawan →
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  // ═══════════════════════════════════════════════════════════════════
  // VIEW: REVIEW / INPUT GAJI
  // ═══════════════════════════════════════════════════════════════════
  if (view === 'review') {
    const zeroHKCount = form.lines.filter(l => {
      if (skippedSet.has(l.employee_kode)) return false;
      const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
      const hasDailyAllowance = (parseFloat(l.tunj_makan_standar || 0) > 0 || parseFloat(l.tunj_transport_standar || 0) > 0) && !isWeeklyAllowance;
      return hasDailyAllowance && parseFloat(l.hari_kerja || 0) === 0;
    }).length;

    return (
      <fieldset disabled={saving} className="flex-1 flex flex-col min-h-0 border-none p-0 m-0">

        {/* ── Header ── */}
        <div className="flex items-start justify-between pb-3 border-b border-[var(--color-border)] mb-3 flex-shrink-0">
          <div>
            <h2 className="text-xl font-bold">Input Gaji Kantor</h2>
            <p className="text-sm text-[var(--color-muted)] mt-0.5">
              {formatDate(form.periode)} • {form.lines.length} Karyawan
              {form.keterangan ? ` — ${form.keterangan}` : ''}
              {editMode ? <span className="ml-2 text-xs text-[var(--color-warning)] font-medium">[Edit Draft]</span> : ''}
            </p>
            {zeroHKCount > 0 && (
              <span className="inline-block mt-1.5 text-xs text-[var(--color-warning)] bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)] rounded px-2 py-0.5">
                ⚠ {zeroHKCount} karyawan belum diisi hari kehadiran
              </span>
            )}
            {skippedSet.size > 0 && (
              <span className="inline-block mt-1.5 ml-2 text-xs text-[var(--color-text)] bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded px-2 py-0.5">
                ⊘ {skippedSet.size} karyawan dilewati bulan ini
              </span>
            )}
            {(() => {
              const kasbonExceededCount = form.lines.filter(l => {
                if (skippedSet.has(l.employee_kode)) return false;
                const pKsb = parseFloat(l.pot_kasbon || 0);
                const hasSaldo = l.saldo_kasbon !== undefined && l.saldo_kasbon !== null;
                return Boolean(l.is_kasbon_exceeded || (hasSaldo && pKsb > 0 && pKsb > parseFloat(l.saldo_kasbon || 0)));
              }).length;
              return kasbonExceededCount > 0 ? (
                <span className="inline-block mt-1.5 ml-2 text-xs text-[var(--color-warning)] bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)] rounded px-2 py-0.5">
                  ⚠ {kasbonExceededCount} karyawan potongan kasbon melebihi saldo tercatat (tetap dapat disimpan/diposting)
                </span>
              ) : null;
            })()}
          </div>
          <div className="flex gap-2 flex-shrink-0 ml-4">
            <Button variant="secondary" size="sm" onClick={() => setView('list')}>Tutup</Button>
            <Button variant="secondary" size="sm" onClick={handleRecalculate} loading={isCalculating} title="Hitung ulang nilai resmi PPh21 & BPJS">Hitung Ulang</Button>
            <Button variant="secondary" size="sm" onClick={() => handleSave('Draft')} loading={saving} disabled={saving}>Simpan Draft</Button>
            <Button size="sm" onClick={() => handleSave('Posted')} loading={saving} disabled={saving}>Posting Jurnal</Button>
          </div>
        </div>

        {/* ── Summary Cards ── */}
        <div className="grid grid-cols-3 gap-3 mb-3 flex-shrink-0">
          <Card padding="sm" className="border-l-4 border-[var(--color-primary)]">
            <p className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider mb-1">Total Gross</p>
            <p className="text-xl font-mono-num font-bold">{formatRp(summary.gross)}</p>
          </Card>
          <Card padding="sm" className="border-l-4 border-[var(--color-warning)]">
            <p className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider mb-1">Total Potongan</p>
            <p className="text-xl font-mono-num font-bold text-[var(--color-warning)]">{formatRp(summary.deductions)}</p>
          </Card>
          <Card padding="sm" className="border-l-4 border-[var(--color-green-dark)]">
            <p className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider mb-1">Total THP (Estimasi Live)</p>
            <p className="text-xl font-mono-num font-bold text-[var(--color-green-dark)]">{formatRp(summary.thp)}</p>
          </Card>
        </div>

        {/* ── Table Toolbar & Controls ── */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between px-3.5 py-2.5 border border-b-0 border-[var(--color-border)] rounded-t-xl bg-[var(--color-bg)]/60 gap-2.5 flex-shrink-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-bold text-[var(--color-text)] flex items-center gap-1.5">
              <span>👥</span> Rincian Gaji Kantor
            </span>
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className="text-xs px-2.5 py-0.5 rounded-full font-medium bg-[var(--color-card)] text-[var(--color-muted)] border border-[var(--color-border)]">
                {activeStaffCount} Staf Aktif
              </span>
              {skippedSet.size > 0 && (
                <span className="text-xs px-2 py-0.5 rounded-full font-medium bg-amber-500/10 text-amber-700 dark:text-amber-400 border border-amber-500/20">
                  {skippedSet.size} Skip
                </span>
              )}
              <span className="text-xs px-2.5 py-0.5 rounded-full font-bold bg-emerald-500/10 text-[var(--color-green-dark)] border border-emerald-500/20 font-mono-num">
                Total THP: {formatRp(summary.thp)}
              </span>
            </div>

            {/* Instant Filter */}
            <div className="relative w-44 sm:w-52 ml-1">
              <span className="absolute inset-y-0 left-0 pl-2.5 flex items-center pointer-events-none text-xs text-[var(--color-muted)]">
                🔍
              </span>
              <input
                type="text"
                className="w-full pl-7 pr-2.5 py-1 text-xs bg-[var(--color-card)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] text-[var(--color-text)] placeholder-[var(--color-muted)]"
                placeholder="Filter nama / kode..."
                value={tableSearch}
                onChange={(e) => setTableSearch(e.target.value)}
              />
              {tableSearch && (
                <button
                  type="button"
                  onClick={() => setTableSearch('')}
                  className="absolute inset-y-0 right-0 pr-2 flex items-center text-xs text-[var(--color-muted)] hover:text-[var(--color-text)] cursor-pointer"
                >
                  ✕
                </button>
              )}
            </div>
          </div>

          {/* Action Buttons & Presets */}
          <div className="flex items-center gap-2 flex-wrap justify-end">
            <div className="flex items-center gap-1 bg-[var(--color-card)] px-2 py-1 rounded-lg border border-[var(--color-border)] text-xs text-[var(--color-muted)] shadow-2xs">
              <span className="text-[11px] font-semibold whitespace-nowrap">Isi Masal:</span>
              <button
                type="button"
                onClick={() => handleBulkSetHari(25)}
                className="px-2 py-0.5 font-bold text-[11px] bg-[var(--color-bg)] hover:bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded text-[var(--color-text)] transition-colors cursor-pointer"
                title="Isi otomatis 25 hari kerja untuk seluruh staf aktif"
              >
                25 Hari
              </button>
              <button
                type="button"
                onClick={() => handleBulkSetHari(26)}
                className="px-2 py-0.5 font-bold text-[11px] bg-[var(--color-bg)] hover:bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded text-[var(--color-text)] transition-colors cursor-pointer"
                title="Isi otomatis 26 hari kerja untuk seluruh staf aktif"
              >
                26 Hari
              </button>
            </div>
          </div>
        </div>

        {/* ── Editable Table ── */}
        <div className="flex-1 min-h-0 overflow-auto custom-scrollbar border border-[var(--color-border)] bg-[var(--color-card)] rounded-b-xl shadow-xs">
          <table className="w-full text-xs border-collapse" style={{ minWidth: '1380px' }}>
            {/* 2-Tier Sticky Header */}
            <thead className="sticky top-0 z-20 select-none shadow-xs">
              {/* Tier 1: Group Categories (6 Grup) */}
              <tr className="text-[10px] uppercase font-bold tracking-wider divide-x divide-[#C8C0B2] dark:divide-[#2C3330]">
                <th colSpan={2} className="px-3 py-1.5 text-left bg-[#DDD5C7] dark:bg-[#1A201D] text-[var(--color-primary)] font-black border-b border-[#C8C0B2] dark:border-[#2C3330]">
                  1. Identitas Karyawan
                </th>
                <th colSpan={2} className="px-3 py-1.5 text-center bg-emerald-100/90 dark:bg-emerald-950/70 text-emerald-950 dark:text-emerald-200 font-extrabold border-b border-emerald-300 dark:border-emerald-800">
                  2. Pendapatan Tetap Bulanan
                </th>
                <th colSpan={3} className="px-3 py-1.5 text-center bg-teal-100/90 dark:bg-teal-950/70 text-teal-950 dark:text-teal-200 font-extrabold border-b border-teal-300 dark:border-teal-800">
                  3. Kehadiran & Tunjangan Harian
                </th>
                <th colSpan={2} className="px-3 py-1.5 text-center bg-blue-100/90 dark:bg-blue-950/70 text-blue-950 dark:text-blue-200 font-extrabold border-b border-blue-300 dark:border-blue-800">
                  4. Lembur & Tunjangan Lain
                </th>
                <th colSpan={2} className="px-3 py-1.5 text-center bg-rose-100/90 dark:bg-rose-950/70 text-rose-950 dark:text-rose-200 font-extrabold border-b border-rose-300 dark:border-rose-800">
                  5. Potongan (Deductions)
                </th>
                <th colSpan={1} className="px-3 py-1.5 text-center bg-emerald-200/90 dark:bg-emerald-900/70 text-emerald-950 dark:text-emerald-100 font-black border-b border-emerald-400 dark:border-emerald-700">
                  6. THP
                </th>
              </tr>

              {/* Tier 2: Column Headers */}
              <tr className="text-[11px] font-bold text-[var(--color-text)] bg-[#E6E0D5] dark:bg-[#1E2320] divide-x divide-[#C8C0B2] dark:divide-[#2C3330] border-b-2 border-[#BCB2A1] dark:border-[#38423E] shadow-2xs">
                <th className="px-2 py-2 text-center w-[44px] sticky left-0 z-30 bg-[#E6E0D5] dark:bg-[#1E2320]" title="Centang untuk sertakan, lepas centang untuk skip">
                  <input
                    type="checkbox"
                    checked={form.lines.length > 0 && activeStaffCount === form.lines.length}
                    onChange={(e) => handleToggleAll(e.target.checked)}
                    title={activeStaffCount === form.lines.length ? "Lepas centang semua" : "Pilih semua staf"}
                    className="w-4 h-4 text-[var(--color-primary)] bg-[var(--color-card)] border-[var(--color-border)] rounded focus:ring-[var(--color-accent)] cursor-pointer"
                  />
                </th>
                <th className="px-3 py-2 text-left min-w-[240px] max-w-[280px] sticky left-[44px] z-30 bg-[#E6E0D5] dark:bg-[#1E2320] shadow-[3px_0_6px_-2px_rgba(0,0,0,0.12)] border-r border-[#C8C0B2] dark:border-[#2C3330]">
                  Nama Staf / Jabatan
                </th>
                <th className="px-2.5 py-2 text-right w-[130px] min-w-[130px] text-emerald-900 dark:text-emerald-300" title="Gaji pokok bulanan tetap dari master karyawan">
                  Gaji Pokok ✎
                </th>
                <th className="px-2.5 py-2 text-right w-[125px] min-w-[125px] text-emerald-900 dark:text-emerald-300" title="Tunjangan jabatan tetap bulanan">
                  Tunj. Jabatan ✎
                </th>
                <th className="px-2.5 py-2 text-center w-[95px] min-w-[95px] text-teal-900 dark:text-teal-300" title="Jumlah hari kehadiran kerja kantor bulan ini (pengali tunjangan harian)">
                  Hari Kerja ✎
                </th>
                <th className="px-2.5 py-2 text-right w-[125px] min-w-[125px] text-teal-900 dark:text-teal-300" title="Tarif tunjangan makan per hari kehadiran">
                  Makan/Hr ✎
                </th>
                <th className="px-2.5 py-2 text-right w-[125px] min-w-[125px] text-teal-900 dark:text-teal-300" title="Tarif tunjangan transportasi per hari kehadiran">
                  Trans/Hr ✎
                </th>
                <th className="px-2.5 py-2 text-right w-[115px] min-w-[115px] text-blue-900 dark:text-blue-300" title="Nominal uang lembur bulan ini">
                  Lembur ✎
                </th>
                <th className="px-2.5 py-2 text-right w-[115px] min-w-[115px] text-blue-900 dark:text-blue-300" title="Tunjangan lain-lain / insidental">
                  Tunj. Lain ✎
                </th>
                <th className="px-2.5 py-2 text-right w-[125px] min-w-[125px] text-rose-900 dark:text-rose-300" title="Potongan pinjaman / kasbon karyawan bulan ini">
                  Kasbon ✎
                </th>
                <th className="px-2.5 py-2 text-right w-[115px] min-w-[115px] text-rose-900 dark:text-rose-300" title="Potongan lain-lain">
                  Pot. Lain ✎
                </th>
                <th className="px-3 py-2 text-right w-[140px] min-w-[140px] text-emerald-950 dark:text-emerald-200 font-extrabold" title="Take Home Pay Live">
                  THP Live
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)]">
              {form.lines.length === 0 ? (
                <tr>
                  <td colSpan={12} className="px-4 py-8 text-center text-[var(--color-muted)] text-sm">
                    Tidak ada karyawan aktif ditemukan. Pastikan data Master Karyawan sudah diisi.
                  </td>
                </tr>
              ) : displayedLines.length === 0 ? (
                <tr>
                  <td colSpan={12} className="text-center py-10 text-[var(--color-muted)]">
                    <div className="flex flex-col items-center justify-center gap-2">
                      <span className="text-2xl">🔍</span>
                      <span className="text-sm font-medium text-[var(--color-text)]">
                        Tidak ada karyawan yang cocok dengan pencarian &quot;{tableSearch}&quot;
                      </span>
                      <button
                        type="button"
                        onClick={() => setTableSearch('')}
                        className="text-xs text-[var(--color-primary)] hover:underline font-medium"
                      >
                        Reset filter pencarian
                      </button>
                    </div>
                  </td>
                </tr>
              ) : (
                displayedLines.map(({ line: l, originalIndex: i }) => {
                  const isSkipped  = skippedSet.has(l.employee_kode);
                  const hk         = parseFloat(l.hari_kerja || 0);
                  const isWeeklyAllowance = l.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
                  const hasDailyAllowance = (parseFloat(l.tunj_makan_standar || 0) > 0 || parseFloat(l.tunj_transport_standar || 0) > 0) && !isWeeklyAllowance;
                  const autoMakan  = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_makan_standar || 0));
                  const autoTrans  = isWeeklyAllowance ? 0 : (hk * parseFloat(l.tunj_transport_standar || 0));
                  const liveTHP    = isSkipped ? 0 : calcLiveTHP(l);
                  const isZeroHK   = hasDailyAllowance && hk === 0;
                  const isEven     = i % 2 === 0;

                  const rowBg = isSkipped
                    ? 'opacity-40 bg-[var(--color-bg)]/40 hover:opacity-75'
                    : (isEven ? 'bg-[var(--color-card)]' : 'bg-[#FAF8F5] dark:bg-[#151817]') +
                      (isZeroHK ? ' bg-amber-500/10' : '') +
                      ' hover:bg-amber-100/40 dark:hover:bg-amber-950/30' +
                      ' focus-within:bg-amber-100/70 dark:focus-within:bg-amber-950/50' +
                      ' focus-within:ring-2 focus-within:ring-inset focus-within:ring-[var(--color-accent)]';

                  const stickyColBg = (isEven ? 'bg-[var(--color-card)]' : 'bg-[#FAF8F5] dark:bg-[#151817]') +
                    ' group-hover:bg-amber-100/50 dark:group-hover:bg-amber-950/40' +
                    ' group-focus-within:bg-amber-100/90 dark:group-focus-within:bg-amber-950/70';

                  const cellInput = 'w-full px-2 py-1 rounded-md text-[13px] bg-white dark:bg-[#1E2320] border border-[var(--color-border)] hover:border-[var(--color-accent)] focus:bg-white dark:focus:bg-[#252C28] focus:border-[var(--color-accent)] focus:outline-none focus:ring-2 focus:ring-[var(--color-accent)]/30 font-mono-num transition-all shadow-2xs disabled:opacity-40 disabled:cursor-not-allowed';
                  const warnInput = 'w-full px-2 py-1 rounded-md text-[13px] bg-amber-500/10 border border-amber-500 text-amber-900 dark:text-amber-200 focus:bg-white dark:focus:bg-[#252C28] focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/40 font-mono-num transition-all disabled:opacity-40 disabled:cursor-not-allowed';

                  return (
                    <tr key={l.employee_kode || i} className={`group transition-all duration-150 divide-x divide-[var(--color-border)]/40 ${rowBg}`}>
                      {/* Col 1: Checkbox (Sticky) */}
                      <td className={`px-2 py-1.5 text-center align-middle sticky left-0 z-10 transition-colors ${stickyColBg}`}>
                        <input
                          type="checkbox"
                          checked={!isSkipped}
                          onChange={() => toggleSkip(l.employee_kode)}
                          title={isSkipped ? 'Sertakan karyawan ini' : 'Hapus centang untuk tidak memberikan gaji (skip)'}
                          className="w-4 h-4 text-[var(--color-primary)] bg-[var(--color-card)] border-[var(--color-border)] rounded focus:ring-[var(--color-accent)] cursor-pointer transition-all"
                        />
                      </td>

                      {/* Col 2: Identity (Sticky) */}
                      <td className={`px-3 py-1.5 align-middle sticky left-[44px] z-10 shadow-[3px_0_6px_-2px_rgba(0,0,0,0.1)] border-r border-[var(--color-border)] transition-colors ${stickyColBg}`}>
                        <div className="flex items-center justify-between gap-1.5 py-0.5">
                          <div className="flex items-center gap-2 min-w-0 flex-1">
                            <div className="w-7 h-7 rounded-full bg-[var(--color-primary)]/10 text-[var(--color-primary)] font-bold text-xs flex items-center justify-center shrink-0 uppercase border border-[var(--color-primary)]/20">
                              {getInitials(l.employee_nama)}
                            </div>
                            <div className="min-w-0 flex-1">
                              <div className="flex items-center gap-1.5 leading-tight">
                                <span className="font-semibold text-xs text-[var(--color-text)] truncate" title={l.employee_nama}>
                                  {l.employee_nama}
                                </span>
                                <span className="text-[10px] font-mono-num text-[var(--color-muted)] bg-[var(--color-bg)] px-1 py-0.2 rounded border border-[var(--color-border)] shrink-0">
                                  {l.employee_kode}
                                </span>
                              </div>
                              <div className="text-[10px] text-[var(--color-muted)] truncate">
                                {l.jabatan || 'Staff Kantor'}
                                {isWeeklyAllowance && (
                                  <span className="ml-1 text-[9px] text-[var(--color-info)] font-semibold">
                                    (Makan/Trans Mingguan)
                                  </span>
                                )}
                              </div>
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={() => handleShowSlip(l)}
                            className="px-1.5 py-0.5 text-[10px] font-medium text-[var(--color-info)] bg-[var(--color-blue-light)] hover:opacity-85 border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)] rounded transition-colors flex items-center gap-0.5 shrink-0"
                            title="Lihat Slip & Detail Perhitungan Gaji"
                          >
                            <span>📄</span>
                            <span className="hidden sm:inline">Slip</span>
                          </button>
                        </div>
                      </td>

                      {/* Col 3: Gaji Pokok (Pendapatan Tetap Bulanan) */}
                      <td className="px-2 py-1.5 align-middle" title={parseFloat(l.gaji_pokok || 0) !== parseFloat(l.gaji_pokok_master || 0) ? "Nilai Gaji Pokok berbeda dari master" : ""}>
                        <input
                          type="text"
                          inputMode="numeric"
                          disabled={isSkipped}
                          onFocus={(e) => e.target.select()}
                          className={`${parseFloat(l.gaji_pokok || 0) !== parseFloat(l.gaji_pokok_master || 0) ? warnInput : cellInput} text-right text-emerald-700 dark:text-emerald-400 font-medium`}
                          value={formatInputUang(l.gaji_pokok)}
                          placeholder="0"
                          onChange={(e) => handleLineChange(i, 'gaji_pokok', sanitizeInputUang(e.target.value))}
                        />
                      </td>

                      {/* Col 4: Tunj Jabatan (Pendapatan Tetap Bulanan) */}
                      <td className="px-2 py-1.5 align-middle" title={parseFloat(l.tunj_jabatan || 0) !== parseFloat(l.tunj_jabatan_master || 0) ? "Nilai Tunjangan Jabatan berbeda dari master" : ""}>
                        <input
                          type="text"
                          inputMode="numeric"
                          disabled={isSkipped}
                          onFocus={(e) => e.target.select()}
                          className={`${parseFloat(l.tunj_jabatan || 0) !== parseFloat(l.tunj_jabatan_master || 0) ? warnInput : cellInput} text-right text-emerald-700 dark:text-emerald-400 font-medium`}
                          value={formatInputUang(l.tunj_jabatan)}
                          placeholder="0"
                          onChange={(e) => handleLineChange(i, 'tunj_jabatan', sanitizeInputUang(e.target.value))}
                        />
                      </td>

                      {/* Col 5: Hari Kerja (Pengali Kehadiran Harian) */}
                      <td className="px-2 py-1.5 align-middle">
                        <div className="flex items-center gap-1">
                          <input
                            type="text"
                            inputMode="decimal"
                            disabled={isSkipped}
                            onFocus={(e) => e.target.select()}
                            className={`${cellInput} text-center font-bold text-teal-800 dark:text-teal-300 ${isZeroHK ? '!bg-amber-500/10 !border-amber-500 !text-amber-800' : ''}`}
                            value={l.hari_kerja === '' ? '' : l.hari_kerja}
                            placeholder="0"
                            onChange={(e) => handleLineChange(i, 'hari_kerja', e.target.value.replace(/[^0-9.]/g, ''))}
                          />
                          <span className="text-[11px] text-[var(--color-muted)] font-medium">hr</span>
                        </div>
                      </td>

                      {/* Col 6: Tunj Makan (Tunjangan Harian) */}
                      <td className="px-2 py-1.5 align-middle" title={parseFloat(l.tunj_makan_standar || 0) !== parseFloat(l.tunj_makan_master || 0) ? "Nilai Tunjangan Makan Harian berbeda dari master" : ""}>
                        <div className="flex flex-col gap-0.5">
                          <input
                            type="text"
                            inputMode="numeric"
                            disabled={isSkipped}
                            onFocus={(e) => e.target.select()}
                            className={`${parseFloat(l.tunj_makan_standar || 0) !== parseFloat(l.tunj_makan_master || 0) ? warnInput : cellInput} text-right text-teal-700 dark:text-teal-400 font-medium`}
                            value={formatInputUang(l.tunj_makan_standar)}
                            placeholder="0"
                            onChange={(e) => handleLineChange(i, 'tunj_makan_standar', sanitizeInputUang(e.target.value))}
                          />
                          <span className="text-[10px] text-[var(--color-muted)] text-right font-mono-num leading-none">
                            {autoMakan > 0 ? `= ${formatRp(autoMakan)}` : '= Rp 0'}
                          </span>
                        </div>
                      </td>

                      {/* Col 7: Tunj Transport (Tunjangan Harian) */}
                      <td className="px-2 py-1.5 align-middle" title={parseFloat(l.tunj_transport_standar || 0) !== parseFloat(l.tunj_transport_master || 0) ? "Nilai Tunjangan Transport Harian berbeda dari master" : ""}>
                        <div className="flex flex-col gap-0.5">
                          <input
                            type="text"
                            inputMode="numeric"
                            disabled={isSkipped}
                            onFocus={(e) => e.target.select()}
                            className={`${parseFloat(l.tunj_transport_standar || 0) !== parseFloat(l.tunj_transport_master || 0) ? warnInput : cellInput} text-right text-teal-700 dark:text-teal-400 font-medium`}
                            value={formatInputUang(l.tunj_transport_standar)}
                            placeholder="0"
                            onChange={(e) => handleLineChange(i, 'tunj_transport_standar', sanitizeInputUang(e.target.value))}
                          />
                          <span className="text-[10px] text-[var(--color-muted)] text-right font-mono-num leading-none">
                            {autoTrans > 0 ? `= ${formatRp(autoTrans)}` : '= Rp 0'}
                          </span>
                        </div>
                      </td>

                      {/* Col 8: Lembur */}
                      <td className="px-2 py-1.5 align-middle">
                        <input
                          type="text"
                          inputMode="numeric"
                          disabled={isSkipped}
                          onFocus={(e) => e.target.select()}
                          className={`${cellInput} text-right text-blue-700 dark:text-blue-300 font-medium`}
                          value={formatInputUang(l.lembur)}
                          placeholder="0"
                          onChange={(e) => handleLineChange(i, 'lembur', sanitizeInputUang(e.target.value))}
                        />
                      </td>

                      {/* Col 9: Tunj Lain */}
                      <td className="px-2 py-1.5 align-middle">
                        <input
                          type="text"
                          inputMode="numeric"
                          disabled={isSkipped}
                          onFocus={(e) => e.target.select()}
                          className={`${cellInput} text-right text-blue-700 dark:text-blue-300 font-medium`}
                          value={formatInputUang(l.tunj_lain)}
                          placeholder="0"
                          onChange={(e) => handleLineChange(i, 'tunj_lain', sanitizeInputUang(e.target.value))}
                        />
                      </td>

                      {/* Col 10: Kasbon */}
                      {(() => {
                        const pKsb = parseFloat(l.pot_kasbon || 0);
                        const hasSaldo = l.saldo_kasbon !== undefined && l.saldo_kasbon !== null;
                        const isKasbonExceeded = Boolean(
                          l.is_kasbon_exceeded || (hasSaldo && pKsb > 0 && pKsb > parseFloat(l.saldo_kasbon || 0))
                        );
                        const kasbonWarnMsg = l.kasbon_warning || (isKasbonExceeded
                          ? `Potongan kasbon melebihi catatan saldo sistem (tercatat: ${formatRp(l.saldo_kasbon)}). Tetap diproses sesuai instruksi operasional.`
                          : '');
                        return (
                          <td className="px-2 py-1.5 align-middle" title={kasbonWarnMsg || undefined}>
                            <div className="relative flex items-center w-full">
                              <input
                                type="text"
                                inputMode="numeric"
                                disabled={isSkipped}
                                onFocus={(e) => e.target.select()}
                                className={`${isKasbonExceeded ? warnInput : cellInput} text-right text-rose-700 dark:text-rose-400 font-medium ${l.employee_kode ? 'pr-7' : ''}`}
                                value={formatInputUang(l.pot_kasbon)}
                                placeholder="0"
                                onChange={(e) => handleLineChange(i, 'pot_kasbon', sanitizeInputUang(e.target.value))}
                              />
                              {isKasbonExceeded && (
                                <span
                                  className="absolute -top-1.5 -left-1 text-[9px] bg-[var(--color-warning)] text-white font-black px-1 rounded shadow cursor-help select-none"
                                  title={kasbonWarnMsg}
                                >
                                  !
                                </span>
                              )}
                              {l.employee_kode && (
                                <button
                                  type="button"
                                  title="Lihat Mutasi & Sisa Kasbon"
                                  disabled={isSkipped}
                                  onClick={() => {
                                    setKasbonModal({
                                      isOpen: true,
                                      personType: 'EMPLOYEE',
                                      personKode: l.employee_kode,
                                      personNama: l.employee_nama || l.employee_kode,
                                    });
                                  }}
                                  className="absolute right-1 px-1 py-0.5 rounded text-[11px] text-[var(--color-muted)] hover:text-[var(--color-primary)] hover:bg-[var(--color-bg)] transition-colors disabled:opacity-30"
                                >
                                  📋
                                </button>
                              )}
                            </div>
                          </td>
                        );
                      })()}

                      {/* Col 11: Pot Lain */}
                      <td className="px-2 py-1.5 align-middle">
                        <input
                          type="text"
                          inputMode="numeric"
                          disabled={isSkipped}
                          onFocus={(e) => e.target.select()}
                          className={`${cellInput} text-right text-rose-700 dark:text-rose-400 font-medium`}
                          value={formatInputUang(l.pot_lain)}
                          placeholder="0"
                          onChange={(e) => handleLineChange(i, 'pot_lain', sanitizeInputUang(e.target.value))}
                        />
                      </td>

                      {/* Col 12: THP Live */}
                      <td className="px-2 py-1.5 text-right align-middle">
                        <div className={`px-2.5 py-1 rounded-md text-[13px] font-extrabold font-mono-num text-right inline-block min-w-[110px] shadow-2xs transition-all ${
                          isSkipped
                            ? 'text-[var(--color-muted)] bg-[var(--color-bg)]/60 border border-[var(--color-border)]'
                            : 'text-emerald-950 dark:text-emerald-200 bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-300 dark:border-emerald-700/60'
                        }`}>
                          {isSkipped ? 'Rp 0' : formatRp(liveTHP)}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>

            {/* Real-time Summary Totals Footer */}
            <tfoot className="sticky bottom-0 z-20 bg-[#DDD5C7] dark:bg-[#141816] border-t-2 border-[var(--color-primary)] text-xs font-mono-num shadow-[0_-4px_14px_rgba(0,0,0,0.12)]">
              <tr className="divide-x divide-[#C8BFB2] dark:divide-[#28302D]">
                <td className="px-2 py-2 text-center sticky left-0 z-30 bg-[#DDD5C7] dark:bg-[#141816]">
                  <span className="text-[11px] text-[var(--color-primary)] dark:text-emerald-400 font-black">Σ</span>
                </td>
                <td className="px-3 py-2 text-left sticky left-[44px] z-30 bg-[#DDD5C7] dark:bg-[#141816] shadow-[3px_0_6px_-2px_rgba(0,0,0,0.12)] border-r border-[#C8BFB2] dark:border-[#28302D]">
                  <div className="flex items-center justify-between">
                    <span className="font-extrabold text-xs text-[var(--color-primary)] dark:text-emerald-300 uppercase tracking-tight">
                      TOTAL AUDIT BULAN INI
                    </span>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-[var(--color-primary)] text-white dark:bg-emerald-600 font-bold font-mono-num shadow-2xs">
                      {activeStaffCount} staf aktif
                    </span>
                  </div>
                </td>
                <td className="px-2.5 py-2 text-right font-extrabold text-emerald-950 dark:text-emerald-200">
                  {formatRp(summary.totGajiPokok)}
                </td>
                <td className="px-2.5 py-2 text-right font-extrabold text-emerald-950 dark:text-emerald-200">
                  {formatRp(summary.totTunjJabatan)}
                </td>
                <td className="px-2.5 py-2 text-center font-extrabold text-teal-950 dark:text-teal-200">
                  <span className="bg-teal-600/10 dark:bg-teal-400/15 px-2 py-0.5 rounded-md border border-teal-600/20">
                    {summary.totHari} hr
                  </span>
                </td>
                <td className="px-2.5 py-2 text-right font-extrabold text-teal-950 dark:text-teal-200">
                  {formatRp(summary.totMakan)}
                </td>
                <td className="px-2.5 py-2 text-right font-extrabold text-teal-950 dark:text-teal-200">
                  {formatRp(summary.totTransport)}
                </td>
                <td className="px-2.5 py-2 text-right font-extrabold text-blue-950 dark:text-blue-200">
                  {formatRp(summary.totLembur)}
                </td>
                <td className="px-2.5 py-2 text-right font-extrabold text-blue-950 dark:text-blue-200">
                  {formatRp(summary.totTunjLain)}
                </td>
                <td className="px-2.5 py-2 text-right font-extrabold text-rose-950 dark:text-rose-200">
                  {formatRp(summary.totKasbon)}
                </td>
                <td className="px-2.5 py-2 text-right font-extrabold text-rose-950 dark:text-rose-200">
                  {formatRp(summary.totPotLain)}
                </td>
                <td className="px-3 py-2 text-right">
                  <span className="inline-block px-3 py-1.5 rounded-lg bg-[var(--color-primary)] text-white dark:bg-emerald-600 font-black text-sm shadow-sm tracking-tight font-mono-num">
                    {formatRp(summary.thp)}
                  </span>
                </td>
              </tr>
            </tfoot>
          </table>
        </div>

        {/* ── Tips Ergonomi & Footer Meta ── */}
        <div className="flex-shrink-0 px-4 py-2 border-t border-[var(--color-border)] bg-[var(--color-card)] flex flex-wrap items-center justify-between text-xs text-[var(--color-muted)] gap-3 shadow-2xs mt-2 rounded-lg">
          <div className="flex items-center gap-2">
            <span className="text-amber-500 font-bold">💡 Tips Ergonomi:</span>
            <span>Gunakan tombol <kbd className="px-1.5 py-0.5 rounded bg-[var(--color-bg-hover)] border border-[var(--color-border)] font-mono text-[10px]">Tab</kbd> untuk berpindah antar kolom. Angka otomatis terseleksi untuk pengetikan cepat.</span>
          </div>
          <div className="flex items-center gap-3.5 font-mono-num text-[11px]">
            <span>Total Karyawan: <strong>{form.lines.length}</strong></span>
            <span>Aktif: <strong className="text-[var(--color-success)]">{activeStaffCount}</strong></span>
            {skippedSet.size > 0 && <span>Dilewati: <strong className="text-amber-500">{skippedSet.size}</strong></span>}
            <span className="text-[var(--color-border)]">|</span>
            <span>Total Netto THP: <strong className="text-[var(--color-green-dark)] text-xs font-bold">{formatRp(summary.thp)}</strong></span>
          </div>
        </div>

        {/* ── SLIP GAJI MODAL (For Review View) ───────────────────────────────────── */}
        <Modal
          isOpen={slipOpen}
          onClose={() => { setSlipOpen(false); setSlipLine(null); setSlipHistory([]); }}
          title="Slip & Rincian Perhitungan Gaji"
          size="lg"
          closeOnBackdrop={false}
          closeOnEscape={false}
        >
          {slipLine && (
            <div className="space-y-4">
              {/* Header Profil */}
              <div className="flex flex-wrap items-center justify-between gap-4 p-3.5 rounded-lg bg-[var(--color-bg-hover)] border border-[var(--color-border)]">
                <div>
                  <h3 className="font-bold text-base text-[var(--color-text)]">{slipLine.employee_nama}</h3>
                  <p className="text-xs text-[var(--color-muted)] font-mono">{slipLine.employee_kode} • {slipLine.jabatan || 'Staff'}</p>
                </div>
                <div className="text-right">
                  <span className="text-xs text-[var(--color-muted)] block">Periode Penggajian</span>
                  <span className="font-mono-num font-semibold text-sm">{form.periode || curMonth()} ({parseFloat(slipLine.hari_kerja || 0)} Hari Kerja)</span>
                </div>
              </div>

              {/* Poka-Yoke Counter: Cek Gaji Dobel di Bulan yang Sama */}
              {loadingSlip ? (
                <div className="p-3 rounded-md bg-[var(--color-bg-hover)] border text-[var(--color-muted)] text-xs text-center">
                  Memeriksa riwayat pembayaran bulan ini...
                </div>
              ) : slipHistory.length > 0 ? (
                <div className="p-3 rounded-md bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_40%,transparent)] text-[var(--color-warning)] text-xs space-y-1.5">
                  <div className="flex items-center gap-1.5 font-bold text-[var(--color-warning)]">
                    <span>⚠️ PERINGATAN: Histori Transaksi Ditemukan</span>
                  </div>
                  <p>
                    Karyawan ini <b>SUDAH MENERIMA GAJI</b> yang diposting pada periode <b>{form.periode || curMonth()}</b>.
                    Pastikan dokumen saat ini adalah pembayaran susulan / selisih rapel agar tidak terjadi pembayaran ganda.
                  </p>
                  <div className="mt-2 border-t border-[color-mix(in_srgb,var(--color-warning)_24%,transparent)] pt-1.5">
                    <table className="w-full text-[11px] font-mono-num">
                      <thead>
                        <tr className="text-[var(--color-warning)]">
                          <th className="text-left py-0.5">No. Dokumen</th>
                          <th className="text-left py-0.5">Tanggal</th>
                          <th className="text-right py-0.5">Total Bruto</th>
                          <th className="text-right py-0.5">Netto THP</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[color-mix(in_srgb,var(--color-warning)_15%,transparent)]">
                        {slipHistory.map((h, idx) => (
                          <tr key={idx}>
                            <td className="py-0.5 font-semibold">{h.no_dokumen}</td>
                            <td className="py-0.5">{h.tanggal}</td>
                            <td className="py-0.5 text-right">{formatRp(h.total_bruto)}</td>
                            <td className="py-0.5 text-right font-bold">{formatRp(h.netto)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : (
                <div className="p-2.5 rounded-md bg-[var(--color-bg-hover)] border border-[var(--color-border)] text-[var(--color-text)] text-xs flex items-center gap-2">
                  <span className="font-bold text-[var(--color-success)]">✓ Status Histori:</span>
                  <span>0 transaksi pada periode {form.periode || curMonth()}</span>
                </div>
              )}

              {/* Rincian Komponen: 2 Kolom (Pendapatan vs Potongan) */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Kolom Pendapatan (Bruto) */}
                <div className="border border-[var(--color-border)] rounded-lg p-3 space-y-2 bg-[var(--color-bg)]">
                  <h4 className="text-xs font-bold text-[var(--color-green-dark)] uppercase tracking-wider border-b pb-1.5">
                    Pendapatan (Bruto)
                  </h4>
                  <div className="space-y-1.5 text-xs">
                    <div className="flex justify-between">
                      <span>Gaji Pokok</span>
                      <span className="font-mono-num font-medium">{formatRp(slipLine.gaji_pokok || 0)}</span>
                    </div>
                    {parseFloat(slipLine.tunj_jabatan || 0) > 0 && (
                      <div className="flex justify-between">
                        <span>Tunjangan Jabatan</span>
                        <span className="font-mono-num font-medium">{formatRp(slipLine.tunj_jabatan || 0)}</span>
                      </div>
                    )}
                    <div className="flex justify-between">
                      <div className="flex flex-col">
                        <span>Tunjangan Makan</span>
                        {parseFloat(slipLine.tunj_makan_standar || 0) > 0 && (
                          <span className="text-[10px] text-[var(--color-muted)]">{parseFloat(slipLine.hari_kerja || 0)} hr × {formatRp(slipLine.tunj_makan_standar)}</span>
                        )}
                      </div>
                      <span className="font-mono-num font-medium">
                        {formatRp(parseFloat(slipLine.hari_kerja || 0) * parseFloat(slipLine.tunj_makan_standar || 0))}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <div className="flex flex-col">
                        <span>Tunjangan Transport</span>
                        {parseFloat(slipLine.tunj_transport_standar || 0) > 0 && (
                          <span className="text-[10px] text-[var(--color-muted)]">{parseFloat(slipLine.hari_kerja || 0)} hr × {formatRp(slipLine.tunj_transport_standar)}</span>
                        )}
                      </div>
                      <span className="font-mono-num font-medium">
                        {formatRp(parseFloat(slipLine.hari_kerja || 0) * parseFloat(slipLine.tunj_transport_standar || 0))}
                      </span>
                    </div>
                    {parseFloat(slipLine.lembur || 0) > 0 && (
                      <div className="flex justify-between">
                        <span>Lembur</span>
                        <span className="font-mono-num font-medium">{formatRp(slipLine.lembur || 0)}</span>
                      </div>
                    )}
                    {(parseFloat(slipLine.tunj_lain || 0) > 0 || slipLine.tunj_lain_ket) && (
                      <div className="flex justify-between">
                        <span>Tunj. Lain {slipLine.tunj_lain_ket ? `(${slipLine.tunj_lain_ket})` : ''}</span>
                        <span className="font-mono-num font-medium">{formatRp(slipLine.tunj_lain || 0)}</span>
                      </div>
                    )}
                    <div className="border-t pt-1.5 flex justify-between font-bold text-[var(--color-text)]">
                      <span>TOTAL BRUTO</span>
                      <span className="font-mono-num text-sm">
                        {formatRp(
                          parseFloat(slipLine.gaji_pokok || 0) +
                          parseFloat(slipLine.tunj_jabatan || 0) +
                          (parseFloat(slipLine.hari_kerja || 0) * parseFloat(slipLine.tunj_makan_standar || 0)) +
                          (parseFloat(slipLine.hari_kerja || 0) * parseFloat(slipLine.tunj_transport_standar || 0)) +
                          parseFloat(slipLine.lembur || 0) +
                          parseFloat(slipLine.tunj_lain || 0)
                        )}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Kolom Potongan (Deductions) */}
                <div className="border border-[var(--color-border)] rounded-lg p-3 space-y-2 bg-[var(--color-bg)]">
                  <h4 className="text-xs font-bold text-[var(--color-red)] uppercase tracking-wider border-b pb-1.5">
                    Potongan (Deductions)
                  </h4>
                  <div className="space-y-1.5 text-xs">
                    {parseFloat(slipLine.pot_kasbon || 0) > 0 && (
                      <div className="space-y-1">
                        <div className="flex justify-between">
                          <span>Kasbon / Pinjaman</span>
                          <span className="font-mono-num font-medium text-[var(--color-red)]">{formatRp(slipLine.pot_kasbon || 0)}</span>
                        </div>
                        {slipLine.kasbon_warning && (
                          <div className="text-[10px] text-[var(--color-warning)] bg-[var(--color-bg-hover)] p-1 rounded border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)]">
                            ⚠️ {slipLine.kasbon_warning}
                          </div>
                        )}
                      </div>
                    )}
                    {(parseFloat(slipLine.pot_lain || 0) > 0 || slipLine.pot_lain_ket) && (
                      <div className="flex justify-between">
                        <span>Pot. Lain {slipLine.pot_lain_ket ? `(${slipLine.pot_lain_ket})` : ''}</span>
                        <span className="font-mono-num font-medium text-[var(--color-red)]">{formatRp(slipLine.pot_lain || 0)}</span>
                      </div>
                    )}
                    <div className="flex justify-between text-[var(--color-muted)]">
                      <span>BPJS Kesehatan (Karyawan)</span>
                      {parseFloat(slipLine.pot_bpjs_kes || 0) > 0 ? (
                        <span className="font-mono-num">{formatRp(slipLine.pot_bpjs_kes)}</span>
                      ) : (
                        <span className="text-[10px] italic">Tidak Dipotong</span>
                      )}
                    </div>
                    <div className="flex justify-between text-[var(--color-muted)]">
                      <span>BPJS TK (Karyawan)</span>
                      {parseFloat(slipLine.pot_bpjs_tk || 0) > 0 ? (
                        <span className="font-mono-num">{formatRp(slipLine.pot_bpjs_tk)}</span>
                      ) : (
                        <span className="text-[10px] italic">Tidak Dipotong</span>
                      )}
                    </div>
                    <div className="flex justify-between text-[var(--color-muted)]">
                      <span>PPh 21</span>
                      {parseFloat(slipLine.pot_pph21 || 0) > 0 ? (
                        <span className="font-mono-num">{formatRp(slipLine.pot_pph21)}</span>
                      ) : (
                        <span className="text-[10px] italic">Nihil / Ditanggung Perusahaan</span>
                      )}
                    </div>
                    <div className="border-t pt-1.5 flex justify-between font-bold text-[var(--color-red)]">
                      <span>TOTAL POTONGAN</span>
                      <span className="font-mono-num text-sm">
                        {formatRp(
                          parseFloat(slipLine.pot_kasbon || 0) +
                          parseFloat(slipLine.pot_lain || 0) +
                          parseFloat(slipLine.pot_bpjs_kes || 0) +
                          parseFloat(slipLine.pot_bpjs_tk || 0) +
                          parseFloat(slipLine.pot_pph21 || 0)
                        )}
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Footer Take Home Pay */}
              <div className="p-4 rounded-lg bg-[var(--color-green-light)] border border-[color-mix(in_srgb,var(--color-success)_40%,transparent)] flex items-center justify-between">
                <div>
                  <span className="text-xs font-bold text-[var(--color-success)] block">TAKE HOME PAY (THP BERSIH)</span>
                  <span className="text-[11px] text-[var(--color-success)]">Total Bruto dikurangi Total Potongan</span>
                </div>
                <div className="text-xl font-bold font-mono-num text-[var(--color-green-dark)]">
                  {formatRp(slipLine.take_home_pay || calcLiveTHP(slipLine) || 0)}
                </div>
              </div>
            </div>
          )}
        </Modal>

      </fieldset>
    );
  }

  // ═══════════════════════════════════════════════════════════════════
  // VIEW: LIST (default)
  // ═══════════════════════════════════════════════════════════════════
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Penggajian Bulanan</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Generator Gaji Karyawan Tetap — PAY-05</p>
        </div>
        <Button onClick={() => {
          setView('setup');
          setEditMode(false);
          setEditKode(null);
          const p = curMonth();
          const d = getDefaultPayrollValues(p);
          setForm({ periode: p, tanggal: d.tanggal, keterangan: d.keterangan, lines: [] });
        }}>+ Buat Batch Gaji</Button>
      </div>

      <Card padding="sm">
        <DataTable columns={listColumns} data={rows} loading={loading} emptyText="Belum ada data penggajian bulanan." />
      </Card>
{/* Detail Modal — for Posted records */}
      <Modal
        isOpen={detailOpen}
        onClose={() => { setDetailOpen(false); setDetailData(null); }}
        title="Detail Gaji Kantor"
        size="xl"
        closeOnBackdrop={false}
        closeOnEscape={false}
      >
        {detailData && (
          <div className="space-y-4 text-sm">
            <div className="flex justify-between items-center pb-2 border-b border-[var(--color-border)]">
              <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-bold ${STATUS_COLORS[detailData.status?.toUpperCase()] || ''}`}>
                STATUS: {detailData.status}
              </span>
              {detailData.status !== 'Void' && (
                <Button size="sm" variant="danger" onClick={() => handleVoidGaji(detailData.no_dokumen || detailData.kode)} disabled={saving}>
                  Batalkan Dokumen Gaji (VOID)
                </Button>
              )}
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div>
                <span className="block text-xs text-[var(--color-muted)]">No Dokumen</span>
                <span className="font-mono-num font-semibold">{detailData.no_dokumen}</span>
              </div>
              <div>
                <span className="block text-xs text-[var(--color-muted)]">Periode</span>
                {formatDate(detailData.periode)}
              </div>
              <div>
                <span className="block text-xs text-[var(--color-muted)]">Tanggal Pengakuan</span>
                {formatDate(detailData.tanggal)}
              </div>
              <div>
                <span className="block text-xs text-[var(--color-muted)]">Total THP</span>
                <span className="font-mono-num font-bold text-[var(--color-green-dark)]">{formatRp(detailData.total_take_home)}</span>
              </div>
            </div>
            {detailData.keterangan && (
              <p className="text-xs text-[var(--color-muted)] italic">{detailData.keterangan}</p>
            )}
            <div className="overflow-x-auto border border-[var(--color-border)] rounded-md">
              <table className="w-full text-xs">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)]">
                  <tr>
                    <th className="px-3 py-2 text-left">Pegawai</th>
                    <th className="px-3 py-2 text-right">Hari</th>
                    <th className="px-3 py-2 text-right">Gross</th>
                    <th className="px-3 py-2 text-right">Pajak & BPJS</th>
                    <th className="px-3 py-2 text-right">Potongan</th>
                    <th className="px-3 py-2 text-right font-semibold text-[var(--color-green-dark)]">THP</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {(detailData.lines || []).map((line) => {
                    const bruto = parseFloat(line.gaji_pokok||0) + parseFloat(line.tunj_jabatan||0) + parseFloat(line.tunj_makan||0) + parseFloat(line.tunj_transport||0) + parseFloat(line.lembur||0) + parseFloat(line.tunj_lain||0);
                    const tax   = parseFloat(line.pot_bpjs_kes||0) + parseFloat(line.pot_bpjs_tk||0) + parseFloat(line.pot_pph21||0);
                    const other = parseFloat(line.pot_kasbon||0) + parseFloat(line.pot_lain||0);
                    return (
                      <tr key={line.employee_kode}>
                        <td className="px-3 py-2 font-medium">
                          <div className="flex items-center justify-between gap-2">
                            <span>{line.employee_nama}</span>
                            <button
                              type="button"
                              onClick={() => handleShowSlip(line)}
                              className="px-2 py-0.5 text-[11px] font-medium text-[var(--color-info)] bg-[var(--color-blue-light)] hover:bg-[var(--color-blue-light)] border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)] rounded transition-colors"
                              title="Lihat Slip Gaji"
                            >
                              📄 Slip
                            </button>
                          </div>
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num">{line.hari_kerja || 0}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{formatRp(bruto)}</td>
                        <td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">{formatRp(tax)}</td>
                        <td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">{formatRp(other)}</td>
                        <td className="px-3 py-2 text-right font-mono-num font-bold text-[var(--color-green-dark)]">{formatRp(line.take_home_pay)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Modal>

      {/* ── SLIP GAJI & COUNTER AUDIT MODAL ───────────────────────────────────── */}
      <Modal
        isOpen={slipOpen}
        onClose={() => { setSlipOpen(false); setSlipLine(null); setSlipHistory([]); }}
        title="Slip & Rincian Perhitungan Gaji"
        size="lg"
        closeOnBackdrop={false}
        closeOnEscape={false}
      >
        {slipLine && (
          <div className="space-y-4">
            {/* Header Profil */}
            <div className="flex flex-wrap items-center justify-between gap-4 p-3.5 rounded-lg bg-[var(--color-bg-hover)] border border-[var(--color-border)]">
              <div>
                <h3 className="font-bold text-base text-[var(--color-text)]">{slipLine.employee_nama}</h3>
                <p className="text-xs text-[var(--color-muted)] font-mono">{slipLine.employee_kode} • {slipLine.jabatan || 'Staff'}</p>
              </div>
              <div className="text-right">
                <span className="text-xs text-[var(--color-muted)] block">Periode Penggajian</span>
                <span className="font-mono-num font-semibold text-sm">{form.periode || curMonth()} ({parseFloat(slipLine.hari_kerja || 0)} Hari Kerja)</span>
              </div>
            </div>

            {/* Poka-Yoke Counter: Cek Gaji Dobel di Bulan yang Sama */}
            {loadingSlip ? (
              <div className="p-3 rounded-md bg-[var(--color-bg-hover)] border text-[var(--color-muted)] text-xs text-center">
                Memeriksa riwayat pembayaran bulan ini...
              </div>
            ) : slipHistory.length > 0 ? (
              <div className="p-3 rounded-md bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_40%,transparent)] text-[var(--color-warning)] text-xs space-y-1.5">
                <div className="flex items-center gap-1.5 font-bold text-[var(--color-warning)]">
                  <span>⚠️ PERINGATAN: Histori Transaksi Ditemukan</span>
                </div>
                <p>
                  Karyawan ini <b>SUDAH MENERIMA GAJI</b> yang diposting pada periode <b>{form.periode || curMonth()}</b>.
                  Pastikan dokumen saat ini adalah pembayaran susulan / selisih rapel agar tidak terjadi pembayaran ganda.
                </p>
                <div className="mt-2 border-t border-[color-mix(in_srgb,var(--color-warning)_24%,transparent)] pt-1.5">
                  <table className="w-full text-[11px] font-mono-num">
                    <thead>
                      <tr className="text-[var(--color-warning)]">
                        <th className="text-left py-0.5">No. Dokumen</th>
                        <th className="text-left py-0.5">Tanggal</th>
                        <th className="text-right py-0.5">Total Bruto</th>
                        <th className="text-right py-0.5">Netto THP</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[color-mix(in_srgb,var(--color-warning)_15%,transparent)]">
                      {slipHistory.map((h, idx) => (
                        <tr key={idx}>
                          <td className="py-0.5 font-semibold">{h.no_dokumen}</td>
                          <td className="py-0.5">{h.tanggal}</td>
                          <td className="py-0.5 text-right">{formatRp(h.total_bruto)}</td>
                          <td className="py-0.5 text-right font-bold">{formatRp(h.netto)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ) : (
              <div className="p-2.5 rounded-md bg-[var(--color-bg-hover)] border border-[var(--color-border)] text-[var(--color-text)] text-xs flex items-center gap-2">
                <span className="font-bold text-[var(--color-success)]">✓ Status Histori:</span>
                <span>0 transaksi pada periode {form.periode || curMonth()}</span>
              </div>
            )}

            {/* Rincian Komponen: 2 Kolom (Pendapatan vs Potongan) */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Kolom Pendapatan (Bruto) */}
              <div className="border border-[var(--color-border)] rounded-lg p-3 space-y-2 bg-[var(--color-bg)]">
                <h4 className="text-xs font-bold text-[var(--color-green-dark)] uppercase tracking-wider border-b pb-1.5">
                  Pendapatan (Bruto)
                </h4>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between">
                    <span>Gaji Pokok</span>
                    <span className="font-mono-num font-medium">{formatRp(slipLine.gaji_pokok || 0)}</span>
                  </div>
                  {parseFloat(slipLine.tunj_jabatan || 0) > 0 && (
                    <div className="flex justify-between">
                      <span>Tunjangan Jabatan</span>
                      <span className="font-mono-num font-medium">{formatRp(slipLine.tunj_jabatan || 0)}</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <div className="flex flex-col">
                      <span>Tunjangan Makan</span>
                      {parseFloat(slipLine.tunj_makan_standar || 0) > 0 && (
                        <span className="text-[10px] text-[var(--color-muted)]">{parseFloat(slipLine.hari_kerja || 0)} hr × {formatRp(slipLine.tunj_makan_standar)}</span>
                      )}
                    </div>
                    <span className="font-mono-num font-medium">
                      {formatRp(parseFloat(slipLine.hari_kerja || 0) * parseFloat(slipLine.tunj_makan_standar || 0))}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <div className="flex flex-col">
                      <span>Tunjangan Transport</span>
                      {parseFloat(slipLine.tunj_transport_standar || 0) > 0 && (
                        <span className="text-[10px] text-[var(--color-muted)]">{parseFloat(slipLine.hari_kerja || 0)} hr × {formatRp(slipLine.tunj_transport_standar)}</span>
                      )}
                    </div>
                    <span className="font-mono-num font-medium">
                      {formatRp(parseFloat(slipLine.hari_kerja || 0) * parseFloat(slipLine.tunj_transport_standar || 0))}
                    </span>
                  </div>
                  {parseFloat(slipLine.lembur || 0) > 0 && (
                    <div className="flex justify-between">
                      <span>Lembur</span>
                      <span className="font-mono-num font-medium">{formatRp(slipLine.lembur || 0)}</span>
                    </div>
                  )}
                  {(parseFloat(slipLine.tunj_lain || 0) > 0 || slipLine.tunj_lain_ket) && (
                    <div className="flex justify-between">
                      <span>Tunj. Lain {slipLine.tunj_lain_ket ? `(${slipLine.tunj_lain_ket})` : ''}</span>
                      <span className="font-mono-num font-medium">{formatRp(slipLine.tunj_lain || 0)}</span>
                    </div>
                  )}
                  <div className="border-t pt-1.5 flex justify-between font-bold text-[var(--color-text)]">
                    <span>TOTAL BRUTO</span>
                    <span className="font-mono-num text-sm">
                      {formatRp(
                        parseFloat(slipLine.gaji_pokok || 0) +
                        parseFloat(slipLine.tunj_jabatan || 0) +
                        (parseFloat(slipLine.hari_kerja || 0) * parseFloat(slipLine.tunj_makan_standar || 0)) +
                        (parseFloat(slipLine.hari_kerja || 0) * parseFloat(slipLine.tunj_transport_standar || 0)) +
                        parseFloat(slipLine.lembur || 0) +
                        parseFloat(slipLine.tunj_lain || 0)
                      )}
                    </span>
                  </div>
                </div>
              </div>

              {/* Kolom Potongan (Deductions) */}
              <div className="border border-[var(--color-border)] rounded-lg p-3 space-y-2 bg-[var(--color-bg)]">
                <h4 className="text-xs font-bold text-[var(--color-red)] uppercase tracking-wider border-b pb-1.5">
                  Potongan (Deductions)
                </h4>
                <div className="space-y-1.5 text-xs">
                  {parseFloat(slipLine.pot_kasbon || 0) > 0 && (
                    <div className="space-y-1">
                      <div className="flex justify-between">
                        <span>Kasbon / Pinjaman</span>
                        <span className="font-mono-num font-medium text-[var(--color-red)]">{formatRp(slipLine.pot_kasbon || 0)}</span>
                      </div>
                      {slipLine.kasbon_warning && (
                        <div className="text-[10px] text-[var(--color-warning)] bg-[var(--color-bg-hover)] p-1 rounded border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)]">
                          ⚠️ {slipLine.kasbon_warning}
                        </div>
                      )}
                    </div>
                  )}
                  {(parseFloat(slipLine.pot_lain || 0) > 0 || slipLine.pot_lain_ket) && (
                    <div className="flex justify-between">
                      <span>Pot. Lain {slipLine.pot_lain_ket ? `(${slipLine.pot_lain_ket})` : ''}</span>
                      <span className="font-mono-num font-medium text-[var(--color-red)]">{formatRp(slipLine.pot_lain || 0)}</span>
                    </div>
                  )}
                  <div className="flex justify-between text-[var(--color-muted)]">
                    <span>BPJS Kesehatan (Karyawan)</span>
                    {parseFloat(slipLine.pot_bpjs_kes || 0) > 0 ? (
                      <span className="font-mono-num">{formatRp(slipLine.pot_bpjs_kes)}</span>
                    ) : (
                      <span className="text-[10px] italic">Tidak Dipotong</span>
                    )}
                  </div>
                  <div className="flex justify-between text-[var(--color-muted)]">
                    <span>BPJS TK (Karyawan)</span>
                    {parseFloat(slipLine.pot_bpjs_tk || 0) > 0 ? (
                      <span className="font-mono-num">{formatRp(slipLine.pot_bpjs_tk)}</span>
                    ) : (
                      <span className="text-[10px] italic">Tidak Dipotong</span>
                    )}
                  </div>
                  <div className="flex justify-between text-[var(--color-muted)]">
                    <span>PPh 21</span>
                    {parseFloat(slipLine.pot_pph21 || 0) > 0 ? (
                      <span className="font-mono-num">{formatRp(slipLine.pot_pph21)}</span>
                    ) : (
                      <span className="text-[10px] italic">Nihil / Ditanggung Perusahaan</span>
                    )}
                  </div>
                  <div className="border-t pt-1.5 flex justify-between font-bold text-[var(--color-red)]">
                    <span>TOTAL POTONGAN</span>
                    <span className="font-mono-num text-sm">
                      {formatRp(
                        parseFloat(slipLine.pot_kasbon || 0) +
                        parseFloat(slipLine.pot_lain || 0) +
                        parseFloat(slipLine.pot_bpjs_kes || 0) +
                        parseFloat(slipLine.pot_bpjs_tk || 0) +
                        parseFloat(slipLine.pot_pph21 || 0)
                      )}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* Footer Take Home Pay */}
            <div className="p-4 rounded-lg bg-[var(--color-green-light)] border border-[color-mix(in_srgb,var(--color-success)_40%,transparent)] flex items-center justify-between">
              <div>
                <span className="text-xs font-bold text-[var(--color-success)] block">TAKE HOME PAY (THP BERSIH)</span>
                <span className="text-[11px] text-[var(--color-success)]">Total Bruto dikurangi Total Potongan</span>
              </div>
              <div className="text-xl font-bold font-mono-num text-[var(--color-green-dark)]">
                {formatRp(slipLine.take_home_pay || calcLiveTHP(slipLine) || 0)}
              </div>
            </div>
            {/* Footer Cetak Slip */}
            <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-lg bg-[var(--color-bg-hover)] border border-[var(--color-border)]">
              <div className="text-xs text-[var(--color-muted)]">
                Identitas pencetak dicatat otomatis dari sesi login aktif.
              </div>
              <div className="flex gap-2">
                <Button variant="secondary" onClick={handlePreviewSlip} disabled={printingSlip}>
                  Lihat PDF
                </Button>
                <Button variant="primary" onClick={handlePrintSlip} disabled={printingSlip} loading={printingSlip}>
                  Cetak Resmi (Log)
                </Button>
              </div>
            </div>
          </div>
        )}
      </Modal>

      <KasbonMutasiModal
        isOpen={kasbonModal.isOpen}
        onClose={() => setKasbonModal(prev => ({ ...prev, isOpen: false }))}
        personType={kasbonModal.personType}
        personKode={kasbonModal.personKode}
        personNama={kasbonModal.personNama}
        tanggalSlip={form.tanggal}
      />
    </div>
  );
}
