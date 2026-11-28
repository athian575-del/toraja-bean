import { getLocalDateStr, getLocalMonthStartStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
/*
 * =================================================================================
 * [AI CONTEXT] ACTIVE DATABASE TABLES FOR THIS MODULE
 * MASTER REFERENCE: employees (NOT workers)
 * TRANSACTION HEADER: gaji_mingguan_header
 * TRANSACTION LINES: gaji_mingguan_lines
 * =================================================================================
 */
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, Modal, SearchableSelect, KpiCard } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { PAYROLL_STATUS } from '../api/enums';
import { getGajiMingguan, createGajiMingguan, updateGajiMingguan, voidGajiMingguan, getEmployees, getReportHistoriIndividu, previewGajiMingguanSlip, printGajiMingguanSlip, downloadGajiMingguanRekapPdf } from '../api/payroll';
import KasbonMutasiModal from '../components/payroll/KasbonMutasiModal';

const getInitials = (name) => {
  if (!name) return '??';
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
};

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
 *   const dp = d.split('-');
 *   if (dp.length === 2) {
 *     const dt = new Date(`${d}-01`);
 *     return dt.toLocaleDateString('id-ID', { month: 'long', year: 'numeric' });
 *   }
 *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
 * };
 * ============================================================================== */

const formatInput = (val) => {
  if (!val) return '';
  return new Intl.NumberFormat('id-ID').format(val);
};

const getThisSaturday = () => {
  const d = new Date();
  const day = d.getDay(); // 0 is Sunday, 6 is Saturday
  // If today is Sunday (0), Saturday of this week is in 6 days. If Monday (1), in 5 days, etc.
  // Exception: if users typically work Sun-Sat and payday is Sat.
  const diff = day === 0 ? 6 : 6 - day; 
  d.setDate(d.getDate() + diff);
  return getLocalDateStr(d);
};

const getSixDaysBefore = (dateString) => {
  const d = new Date(dateString);
  d.setDate(d.getDate() - 6);
  return getLocalDateStr(d);
};
const getWeekLabel = (dateString) => {
  const d = new Date(dateString);
  if (Number.isNaN(d.getTime())) return '';
  const weekNum = Math.ceil(d.getDate() / 7);
  const monthNames = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];
  return `Minggu ke-${weekNum}, ${monthNames[d.getMonth()]} ${d.getFullYear()}`;
};

const STATUS_COLORS = {
  POSTED: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  DRAFT:  'bg-[var(--color-amber-light)] text-[var(--color-warning)]',
  VOID:   'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
};

const emptyLine = () => ({ 
  employee_kode: '', 
  employee_nama: '',
  jabatan: '',
  divisi: '',
  hari_masuk: '',
  insentif_harian: '', 
  bbm_parkir: '',
  lembur_jam: '',
  lembur_rate: '',
  pot_kasbon: '',
  pot_lain: '',
  keterangan: '' 
});

/**
 * Standardisasi resolusi tarif harian & tunjangan mingguan dari master karyawan.
 * Mencegah kesalahan penarikan gaji pokok bulanan jutaan rupiah ke kolom insentif harian.
 */
const resolveWeeklyDefaults = (emp) => {
  if (!emp) {
    return {
      insentif_harian: '',
      insentif_master: 0,
      bbm_parkir: '',
      bbm_master: 0,
    };
  }

  const isCampuran = emp.anchor_1 === 'BULANAN_TUNJANGAN_MINGGUAN';
  const isMingguanMurni = emp.anchor_1 === 'MINGGUAN_MURNI';
  const isFreelance = !emp.anchor_1 && Number(emp.gaji_pokok || 0) === 0;

  let dailyRate = '';
  if (isCampuran || isMingguanMurni || isFreelance) {
    // Prioritaskan tunj_makan_standar, jika 0/kosong gunakan tunj_transport_standar
    if (Number(emp.tunj_makan_standar || 0) > 0) {
      dailyRate = emp.tunj_makan_standar;
    } else if (Number(emp.tunj_transport_standar || 0) > 0) {
      dailyRate = emp.tunj_transport_standar;
    }
  }

  const transportMaster = Number(emp.tunj_transport_standar || 0);

  // Standar Pengendalian ERP: BBM/Parkir selalu default KOSONG (Rp 0).
  // Mencegah kebocoran THP Rp 120.000 saat absensi (Hari Kerja) masih bernilai 0.
  // Begitu Hari Kerja diisi (>= 1), sistem secara cerdas akan auto-populate dari bbm_master.
  return {
    insentif_harian: dailyRate,
    insentif_master: Number(dailyRate) || 0,
    bbm_parkir: '',
    bbm_master: transportMaster,
  };
};

export default function GajiMingguanPage() {
  const { toast } = useToast();
  const [rows, setRows] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');

  const [reportDateRange, setReportDateRange] = useState({
    start: getLocalMonthStartStr(),
    end: getLocalDateStr()
  });

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailData, setDetailData] = useState(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving]         = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [confirmSave, setConfirmSave] = useState(false);
  const [editMode, setEditMode]     = useState(false);
  const [editKode, setEditKode]     = useState(null);

  const [skippedSet, setSkippedSet] = useState(new Set());
  const [tableSearch, setTableSearch] = useState('');
  const [isHeaderCollapsed, setIsHeaderCollapsed] = useState(false);
  const [slipOpen, setSlipOpen]       = useState(false);
  const [slipLine, setSlipLine]       = useState(null);
  const [slipHistory, setSlipHistory] = useState([]);
  const [loadingSlip, setLoadingSlip] = useState(false);
  
  const [printingSlip, setPrintingSlip] = useState(false);

  const handlePreviewSlip = async () => {
    if (!slipLine) return;
    const docKode = slipLine.header_kode || editKode || form.no_dokumen || form.kode;
    if (!docKode) {
      toast('Dokumen harus disimpan (Draft/Posting) terlebih dahulu sebelum melihat PDF', 'warning');
      return;
    }
    setPrintingSlip(true);
    try {
      const empKode = slipLine.employee_kode || slipLine.worker_kode;
      await previewGajiMingguanSlip(docKode, empKode);
    } catch (err) {
      toast(err?.message || 'Gagal preview slip gaji mingguan', 'error');
    } finally {
      setPrintingSlip(false);
    }
  };

  const handlePrintSlip = async () => {
    if (!slipLine) return;
    const docKode = slipLine.header_kode || editKode || form.no_dokumen || form.kode;
    if (!docKode) {
      toast('Dokumen harus disimpan (Draft/Posting) terlebih dahulu sebelum mencetak slip resmi', 'warning');
      return;
    }
    setPrintingSlip(true);
    try {
      const empKode = slipLine.employee_kode || slipLine.worker_kode;
      await printGajiMingguanSlip(docKode, empKode);
      toast('Mencetak slip...', 'success');
    } catch (err) {
      toast(err?.message || 'Gagal mencetak slip gaji mingguan', 'error');
    } finally {
      setPrintingSlip(false);
    }
  };

  const [historiModalOpen, setHistoriModalOpen] = useState(false);
  const [kasbonModal, setKasbonModal] = useState({ isOpen: false, personType: 'EMPLOYEE', personKode: '', personNama: '' });
  const [historiData, setHistoriData] = useState(null);

  const checkHistory = (empKode, empNama, mingguKe) => {
    const existing = rows.filter(r => 
      r.minggu_ke === mingguKe &&
      (r.lines || []).some(l => String(l.employee_kode) === String(empKode))
    ).map(r => {
      const lineData = (r.lines || []).find(l => String(l.employee_kode) === String(empKode));
      return {
        ...r,
        employee_line: lineData
      };
    });
    
    const emp = employees.find(e => String(e.kode) === String(empKode));
    setHistoriData({
      employee_nama: empNama || emp?.nama || empKode,
      employee_kode: empKode,
      jabatan: emp?.jabatan || '',
      divisi: emp?.divisi || '',
      minggu_ke: mingguKe,
      records: existing
    });
    setHistoriModalOpen(true);
  };

  const toggleSkip = useCallback((kode) => {
    setSkippedSet(prev => {
      const next = new Set(prev);
      if (next.has(kode)) next.delete(kode);
      else next.add(kode);
      return next;
    });
  }, []);

  const handleShowSlip = async (line, headerInfo = null) => {
    const emp = employees.find(w => String(w.kode) === String(line.employee_kode));
    const mergedLine = {
      ...line,
      employee_nama: line.employee_nama || emp?.nama || line.employee_kode,
      jabatan: line.jabatan || emp?.jabatan || '',
      divisi: line.divisi || emp?.divisi || '',
      header_kode: headerInfo?.no_dokumen || headerInfo?.kode || editKode || form.no_dokumen || form.kode || '',
      minggu_ke: headerInfo?.minggu_ke || form.minggu_ke || '',
      tgl_mulai: headerInfo?.tgl_mulai || form.tgl_mulai || '',
      tgl_akhir: headerInfo?.tgl_akhir || form.tgl_akhir || '',
      tanggal: headerInfo?.tanggal || form.tanggal || ''
    };
    setSlipLine(mergedLine);
    setSlipOpen(true);
    setLoadingSlip(true);
    try {
      const res = await getReportHistoriIndividu({ employee_kode: line.employee_kode });
      const historyData = Array.isArray(res) ? res : (res.data || []);
      const curPeriode = mergedLine.minggu_ke || getWeekLabel(mergedLine.tgl_akhir);
      const overlapHist = historyData.filter(h => 
        (h.periode === curPeriode || h.tanggal === mergedLine.tanggal) && h.no_dokumen !== mergedLine.header_kode
      );
      setSlipHistory(overlapHist);
    } catch (e) {
      console.error('Gagal memuat histori slip:', e);
      setSlipHistory([]);
    } finally {
      setLoadingSlip(false);
    }
  };

  const kpiMetrics = useMemo(() => {
    const totalDocs = rows.length;
    const totalThp = rows.reduce((acc, r) => acc + (Number(r.total_take_home) || 0), 0);
    const draftCount = rows.filter(r => r.status === 'Draft' || r.status === PAYROLL_STATUS.DRAFT).length;
    
    // Perhitungan individu/personel unik berdasarkan employee_kode
    const uniqueEmployeeCodes = new Set();
    let totalSlipCount = 0;
    rows.forEach(r => {
      (r.lines || []).forEach(l => {
        if (l.employee_kode) {
          uniqueEmployeeCodes.add(String(l.employee_kode));
          totalSlipCount += 1;
        }
      });
    });

    return { 
      totalDocs, 
      totalThp, 
      draftCount, 
      uniqueWorkersCount: uniqueEmployeeCodes.size, 
      totalSlipCount 
    };
  }, [rows]);

  const filteredRows = useMemo(() => {
    return rows.filter(r => {
      const matchStatus = statusFilter === 'ALL' || r.status === statusFilter;
      if (!matchStatus) return false;
      if (!searchTerm) return true;
      const term = searchTerm.toLowerCase();
      const matchDoc = (r.no_dokumen || r.kode || '').toLowerCase().includes(term);
      const matchMinggu = (r.minggu_ke || '').toLowerCase().includes(term);
      const matchKet = (r.keterangan || '').toLowerCase().includes(term);
      const matchEmp = (r.lines || []).some(l => 
        (l.employee_nama || '').toLowerCase().includes(term) ||
        (l.employee_kode || '').toLowerCase().includes(term)
      );
      return matchDoc || matchMinggu || matchKet || matchEmp;
    });
  }, [rows, searchTerm, statusFilter]);

  const [form, setForm] = useState({
    tanggal: getThisSaturday(),
    minggu_ke: getWeekLabel(getThisSaturday()), tgl_mulai: getSixDaysBefore(getThisSaturday()), tgl_akhir: getThisSaturday(),
    keterangan: '',
    lines: [emptyLine()],
  });

  const load = useCallback(() => {
    Promise.all([getGajiMingguan(), getEmployees()])
      .then(([gjms, emps]) => {
        setRows(Array.isArray(gjms) ? gjms : (gjms.data || []));
        setEmployees(Array.isArray(emps) ? emps : (emps.data || []));
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => { load(); }, [load]);

  const openDetail = (row) => {
    if (row.status === 'Draft' || row.status === PAYROLL_STATUS.DRAFT) {
       const existingMap = new Map((row.lines || []).map(l => [String(l.employee_kode), l]));
       const newSkippedSet = new Set();

       const weeklyCandidates = employees.filter(w => {
         const skema = (w.anchor_1 || 'BULANAN_FULL').trim();
         return skema === 'BULANAN_TUNJANGAN_MINGGUAN' || skema === 'MINGGUAN_MURNI';
       });
       const targetEmployees = employees.length > 0
         ? employees.filter(emp => existingMap.has(String(emp.kode)) || weeklyCandidates.some(wc => String(wc.kode) === String(emp.kode)))
         : (row.lines || []).map(l => ({ kode: l.employee_kode, nama: l.employee_nama }));

       const hydratedLines = targetEmployees.map(emp => {
         const code = String(emp.kode);
         const defaults = resolveWeeklyDefaults(emp);

         if (existingMap.has(code)) {
           const l = existingMap.get(code);
           return {
             employee_kode: code,
             employee_nama: emp.nama || l.employee_nama || code,
             jabatan: emp.jabatan || l.jabatan || '',
             divisi: emp.divisi || l.divisi || '',
             hari_masuk: l.hari_masuk !== undefined && l.hari_masuk !== null ? l.hari_masuk : '',
             insentif_harian: l.insentif_harian !== undefined && l.insentif_harian !== null ? l.insentif_harian : defaults.insentif_harian,
             insentif_master: defaults.insentif_master,
             bbm_parkir: l.bbm_parkir !== undefined && l.bbm_parkir !== null ? l.bbm_parkir : defaults.bbm_parkir,
             bbm_master: defaults.bbm_master,
             lembur_jam: l.lembur_jam !== undefined && l.lembur_jam !== null ? l.lembur_jam : '',
             lembur_rate: l.lembur_rate !== undefined && l.lembur_rate !== null ? l.lembur_rate : '',
             pot_kasbon: l.pot_kasbon !== undefined && l.pot_kasbon !== null ? l.pot_kasbon : '',
             pot_lain: l.pot_lain !== undefined && l.pot_lain !== null ? l.pot_lain : '',
             keterangan: l.pot_lain_ket || l.keterangan || ''
           };
         } else {
           newSkippedSet.add(code);
           return {
             employee_kode: code,
             employee_nama: emp.nama || code,
             jabatan: emp.jabatan || '',
             divisi: emp.divisi || '',
             hari_masuk: '',
             insentif_harian: defaults.insentif_harian,
             insentif_master: defaults.insentif_master,
             bbm_parkir: defaults.bbm_parkir,
             bbm_master: defaults.bbm_master,
             lembur_jam: '',
             lembur_rate: '',
             pot_kasbon: '',
             pot_lain: '',
             keterangan: ''
           };
         }
       });

       setSkippedSet(newSkippedSet);
       setTableSearch('');
       setIsHeaderCollapsed(false);
       setForm({
         tanggal: row.tanggal,
         minggu_ke: row.minggu_ke,
         tgl_mulai: row.tgl_mulai,
         tgl_akhir: row.tgl_akhir,
         keterangan: row.keterangan || '',
         payment_status: row.payment_status || 'Unpaid',
         journal_ref_posting_kode: row.journal_ref_posting_kode || null,
         journal_ref_payment_kode: row.journal_ref_payment_kode || null,
         anchor_1: row.anchor_1 || null,
         anchor_2: row.anchor_2 || null,
         lines: hydratedLines
       });
       setEditMode(true);
       setEditKode(row.kode);
       setCreateOpen(true);
    } else {
       setDetailData(row);
       setDetailOpen(true);
    }
  };

  const openCreate = () => {
    const weeklyCandidates = employees.filter(w => {
      const skema = (w.anchor_1 || 'BULANAN_FULL').trim();
      return skema === 'BULANAN_TUNJANGAN_MINGGUAN' || skema === 'MINGGUAN_MURNI';
    });
    const targetEmployees = weeklyCandidates;

    const initialLines = targetEmployees.length > 0
      ? targetEmployees.map(w => {
          const defaults = resolveWeeklyDefaults(w);
          return {
            employee_kode: String(w.kode),
            employee_nama: w.nama,
            jabatan: w.jabatan || '',
            divisi: w.divisi || '',
            hari_masuk: '',
            insentif_harian: defaults.insentif_harian,
            insentif_master: defaults.insentif_master,
            bbm_parkir: defaults.bbm_parkir,
            bbm_master: defaults.bbm_master,
            lembur_jam: '',
            lembur_rate: '',
            pot_kasbon: '',
            pot_lain: '',
            keterangan: ''
          };
        })
      : [emptyLine()];

    setSkippedSet(new Set());
    setTableSearch('');
    setIsHeaderCollapsed(false);
    setForm({
      tanggal: getThisSaturday(),
      minggu_ke: getWeekLabel(getThisSaturday()), tgl_mulai: getSixDaysBefore(getThisSaturday()), tgl_akhir: getThisSaturday(),
      keterangan: 'Gaji Mingguan',
      lines: initialLines,
    });
    setEditMode(false);
    setEditKode(null);
    setCreateOpen(true);
  };

  const setLine = (idx, field, val) => {
    setForm((prev) => {
      const newLines = [...prev.lines];
      const targetLine = { ...newLines[idx], [field]: val };

      // Attendance-Triggered Allowance (Auto-Hydration):
      // Begitu Hari Kerja diisi (>= 1) dan BBM saat ini masih kosong/0,
      // otomatis tarik standar bbm_master (misal Rp 120.000 untuk Siswanto)!
      if (field === 'hari_masuk') {
        const hk = parseFloat(val || 0);
        const masterBbm = parseFloat(targetLine.bbm_master || 0);
        const currentBbm = parseFloat(targetLine.bbm_parkir || 0);

        if (hk > 0 && currentBbm === 0 && masterBbm > 0) {
          targetLine.bbm_parkir = masterBbm;
        } else if (hk <= 0 && currentBbm === masterBbm) {
          // Jika kehadiran dikosongkan kembali ke 0, otomatis reset BBM ke kosong
          targetLine.bbm_parkir = '';
        }
      }

      newLines[idx] = targetLine;
      return { ...prev, lines: newLines };
    });
  };

  const addLine    = () => setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
  const removeLine = (idx) => setForm((p) => ({ ...p, lines: p.lines.filter((_, i) => i !== idx) }));
  
  const clearAllLines = () => {
    setForm(p => ({
      ...p,
      lines: [emptyLine()]
    }));
    setConfirmClear(false);
  };

  const calcLineTotal = (line) => {
    const hk = parseFloat(line.hari_masuk || 0);
    const rateIns = parseFloat(line.insentif_harian || 0);
    const insentif = Math.round(hk * rateIns);

    const lj = parseFloat(line.lembur_jam || 0);
    const rateLbr = parseFloat(line.lembur_rate || 0);
    const lembur = Math.round(lj * rateLbr);

    const tambahan = Math.round(parseFloat(line.bbm_parkir || 0));
    const potongan = Math.round(parseFloat(line.pot_kasbon || 0)) + Math.round(parseFloat(line.pot_lain || 0));
    return insentif + lembur + tambahan - potongan;
  };

  const totalGross = form.lines
    .filter(l => !skippedSet.has(String(l.employee_kode)))
    .reduce((acc, line) => acc + calcLineTotal(line), 0);

  const activeStaffCount = form.lines.filter(l => !skippedSet.has(String(l.employee_kode))).length;

  const handleBulkSetHari = (days) => {
    setForm((prev) => {
      const newLines = prev.lines.map((line) => {
        if (skippedSet.has(String(line.employee_kode))) return line;
        const masterBbm = parseFloat(line.bbm_master || 0);
        const currentBbm = parseFloat(line.bbm_parkir || 0);
        let newBbm = line.bbm_parkir;
        if (days > 0 && currentBbm === 0 && masterBbm > 0) {
          newBbm = masterBbm;
        } else if (days <= 0 && currentBbm === masterBbm) {
          newBbm = '';
        }
        return {
          ...line,
          hari_masuk: String(days),
          bbm_parkir: newBbm,
        };
      });
      return { ...prev, lines: newLines };
    });
    toast(`Berhasil mengisi ${days} hari kerja untuk semua staf aktif`, 'info');
  };

  const handleToggleAll = (selectAll) => {
    if (selectAll) {
      setSkippedSet(new Set());
    } else {
      const allCodes = new Set(form.lines.map((l) => String(l.employee_kode)).filter(Boolean));
      setSkippedSet(allCodes);
    }
  };

  const displayedLines = useMemo(() => {
    return form.lines
      .map((line, originalIndex) => ({ line, originalIndex }))
      .filter(({ line }) => {
        if (!tableSearch.trim()) return true;
        const term = tableSearch.toLowerCase().trim();
        const nama = (line.employee_nama || '').toLowerCase();
        const kode = (line.employee_kode || '').toLowerCase();
        const jabatan = (line.jabatan || '').toLowerCase();
        const divisi = (line.divisi || '').toLowerCase();
        return nama.includes(term) || kode.includes(term) || jabatan.includes(term) || divisi.includes(term);
      });
  }, [form.lines, tableSearch]);

  const tableTotals = useMemo(() => {
    let totHari = 0;
    let totInsentif = 0;
    let totBbm = 0;
    let totLemburJam = 0;
    let totLemburNominal = 0;
    let totKasbon = 0;
    let totPotLain = 0;
    let totThp = 0;

    form.lines.forEach((l) => {
      if (skippedSet.has(String(l.employee_kode))) return;
      const hk = parseFloat(l.hari_masuk || 0);
      const rateIns = parseFloat(l.insentif_harian || 0);
      const ins = Math.round(hk * rateIns);
      const bbm = Math.round(parseFloat(l.bbm_parkir || 0));
      const lj = parseFloat(l.lembur_jam || 0);
      const rateLbr = parseFloat(l.lembur_rate || 0);
      const lbr = Math.round(lj * rateLbr);
      const ksb = Math.round(parseFloat(l.pot_kasbon || 0));
      const lain = Math.round(parseFloat(l.pot_lain || 0));
      const lineThp = ins + bbm + lbr - ksb - lain;

      totHari += hk;
      totInsentif += ins;
      totBbm += bbm;
      totLemburJam += lj;
      totLemburNominal += lbr;
      totKasbon += ksb;
      totPotLain += lain;
      totThp += lineThp;
    });

    return {
      totHari: parseFloat(totHari.toFixed(2)),
      totInsentif,
      totBbm,
      totLemburJam: parseFloat(totLemburJam.toFixed(2)),
      totLemburNominal,
      totKasbon,
      totPotLain,
      totThp,
    };
  }, [form.lines, skippedSet]);

  const detailTotals = useMemo(() => {
    if (!detailData || !detailData.lines) return null;
    let totHari = 0;
    let totInsentif = 0;
    let totBbm = 0;
    let totLembur = 0;
    let totPotongan = 0;
    let totThp = 0;

    detailData.lines.forEach((l) => {
      const hk = parseFloat(l.hari_masuk || 0);
      const ins = l.total_insentif !== undefined && l.total_insentif !== null
        ? Number(l.total_insentif)
        : Math.round(hk * parseFloat(l.insentif_harian || 0));
      const bbm = Math.round(parseFloat(l.bbm_parkir || 0));
      const lbr = l.total_lembur !== undefined && l.total_lembur !== null
        ? Number(l.total_lembur)
        : Math.round(parseFloat(l.lembur_jam || 0) * parseFloat(l.lembur_rate || 0));
      const pot = Math.round(parseFloat(l.pot_kasbon || 0)) + Math.round(parseFloat(l.pot_lain || 0));
      const thp = Number(l.take_home_pay || 0);

      totHari += hk;
      totInsentif += ins;
      totBbm += bbm;
      totLembur += lbr;
      totPotongan += pot;
      totThp += thp;
    });

    return {
      totHari: parseFloat(totHari.toFixed(2)),
      totInsentif,
      totBbm,
      totLembur,
      totPotongan,
      totThp,
    };
  }, [detailData]);

  const handleSave = async (status = 'Draft') => {
    const activeLines = form.lines.filter(l => !skippedSet.has(String(l.employee_kode)));
    
    if (activeLines.length === 0) {
      if (editMode) {
        if (window.confirm("Anda telah menghapus semua baris karyawan.\n\nSistem akan merubah status dokumen ini menjadi VOID agar nomor urut dokumen tetap terjaga (tidak lompat).\n\nLanjutkan pembatalan Draft ini?")) {
          setSaving(true);
          try {
            await voidGajiMingguan(editKode);
            toast('Draft berhasil dibatalkan (VOID)', 'success');
            setCreateOpen(false);
            load();
          } catch (e) {
            toast(e?.message || 'Gagal void draft', 'error');
          } finally {
            setSaving(false);
          }
        }
        return;
      } else {
        toast('Detail karyawan dan nominal wajib diisi untuk karyawan yang dicentang', 'error');
        return;
      }
    }

    if (!form.minggu_ke) {
      toast('Informasi Minggu Ke- wajib diisi', 'error'); return;
    }
    if (activeLines.some(l => !l.employee_kode || !l.insentif_harian)) {
      toast('Detail karyawan dan nominal wajib diisi untuk karyawan yang dicentang', 'error'); return;
    }

    // Poka-Yoke: Cegah Karyawan Ganda di 1 Form yang Sama
    const kodeSet = new Set();
    let hasDuplicate = false;
    for (const l of activeLines) {
      if (kodeSet.has(l.employee_kode)) {
        hasDuplicate = true;
        break;
      }
      kodeSet.add(l.employee_kode);
    }
    if (hasDuplicate) {
      toast('Terdapat Karyawan yang diinput lebih dari 1 kali (Ganda) di dalam form ini!', 'error');
      return;
    }

    // Poka-Yoke: Cegah Baris Karyawan Kosong (0 Hari Kerja, 0 Lembur, 0 BBM) yang Masih Dicentang Aktif
    const emptyActiveLine = activeLines.find(l => {
      const hk = parseFloat(l.hari_masuk || 0);
      const lj = parseFloat(l.lembur_jam || 0);
      const bbm = parseFloat(l.bbm_parkir || 0);
      return hk <= 0 && lj <= 0 && bbm <= 0;
    });
    if (emptyActiveLine) {
      toast(`Karyawan '${emptyActiveLine.employee_nama || emptyActiveLine.employee_kode}' belum memiliki data kehadiran/upah (0 Hari Kerja, 0 Lembur, 0 BBM). Harap isi kehadiran atau hilangkan centang (skip).`, 'error');
      return;
    }

    const hasWarning = activeLines.some(l => {
      const hk = parseFloat(l.hari_masuk || 0);
      const lj = parseFloat(l.lembur_jam || 0);
      const rateIns = parseFloat(l.insentif_harian || 0);
      const bbm = parseFloat(l.bbm_parkir || 0);
      const totalPendapatan = (hk * rateIns) + bbm;
      return (hk <= 0 && lj <= 0 && totalPendapatan > 0);
    });

    const hasNegative = activeLines.some(l => 
      parseFloat(l.insentif_harian || 0) < 0 ||
      parseFloat(l.hari_masuk || 0) < 0 ||
      parseFloat(l.bbm_parkir || 0) < 0 ||
      parseFloat(l.lembur_jam || 0) < 0 ||
      parseFloat(l.lembur_rate || 0) < 0 ||
      parseFloat(l.pot_kasbon || 0) < 0 ||
      parseFloat(l.pot_lain || 0) < 0
    );

    if (hasNegative) {
      toast('Input nominal atau hari tidak boleh negatif', 'error');
      return;
    }

    if (status !== 'ConfirmedSave' && hasWarning) {
      setConfirmSave(true);
      return;
    }

    const finalStatus = status === 'ConfirmedSave' ? 'Posted' : status;

    setSaving(true);
    try {
      const payload = {
        tanggal: form.tanggal,
        minggu_ke: form.minggu_ke,
        tgl_mulai: form.tgl_mulai,
        tgl_akhir: form.tgl_akhir,
        keterangan: form.keterangan,
        status: finalStatus,
        payment_status: form.payment_status || 'Unpaid',
        journal_ref_posting_kode: form.journal_ref_posting_kode || null,
        journal_ref_payment_kode: form.journal_ref_payment_kode || null,
        anchor_1: form.anchor_1 || null,
        anchor_2: form.anchor_2 || null,
        lines: activeLines.map(l => ({
          employee_kode: String(l.employee_kode),
          insentif_harian: Math.round(parseFloat(l.insentif_harian || 0)),
          hari_masuk: parseFloat(Number(l.hari_masuk || 0).toFixed(2)),
          bbm_parkir: Math.round(parseFloat(l.bbm_parkir || 0)),
          lembur_jam: parseFloat(Number(l.lembur_jam || 0).toFixed(2)),
          lembur_rate: Math.round(parseFloat(l.lembur_rate || 0)),
          pot_kasbon: Math.round(parseFloat(l.pot_kasbon || 0)),
          pot_lain: Math.round(parseFloat(l.pot_lain || 0)),
          pot_lain_ket: l.keterangan || '',
        })),
      };
      
      let res;
      if (editMode) {
        res = await updateGajiMingguan(editKode, payload);
      } else {
        res = await createGajiMingguan(payload);
      }
      
      const resultingKode = res?.kode || editKode;
      toast(`Gaji mingguan berhasil ${status === 'Draft' ? 'disimpan sebagai Draft (' + resultingKode + ')' : 'diposting (' + resultingKode + ')'}`, 'success');
      setCreateOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleVoidMingguan = async (kode, rowStatus = null) => {
    const isDraft = rowStatus === 'Draft' || String(kode).startsWith('DFT-');
    const confirmMsg = isDraft
      ? `Yakin ingin membatalkan dan menghapus Draf gaji mingguan ${kode}?\n\nKarena masih berstatus Draft, dokumen ini akan dihapus bersih tanpa membakar nomor resmi.`
      : `Yakin ingin membatalkan dokumen gaji mingguan ${kode}?\n\nKarena dokumen berstatus Posted, sistem akan membuat jurnal pembalik (reversal) secara otomatis.`;

    if (!window.confirm(confirmMsg)) {
      return;
    }
    setSaving(true);
    try {
      await voidGajiMingguan(kode);
      toast(isDraft ? `Draf ${kode} berhasil dihapus` : `Dokumen gaji mingguan ${kode} berhasil dibatalkan (VOID)`, 'success');
      if (detailOpen) {
        setDetailOpen(false);
        setDetailData(null);
      }
      load();
    } catch (e) {
      toast(e?.message || 'Gagal memproses dokumen', 'error');
    } finally {
      setSaving(false);
    }
  };

  const columns = [
    {
      key: 'no_dokumen',
      label: 'No. Dokumen',
      width: '150px',
      render: (v, row) => (
        <div>
          <span className="font-mono-num font-bold text-xs text-[var(--color-primary)] block">{v || row.kode}</span>
          <span className="text-[11px] text-[var(--color-muted)] font-mono">{formatDate(row.tanggal)}</span>
        </div>
      )
    },
    {
      key: 'minggu_ke',
      label: 'Periode / Minggu Ke-',
      width: '210px',
      render: (v, row) => (
        <div>
          <span className="font-semibold text-xs text-[var(--color-text)] block">{v || '-'}</span>
          <span className="text-[11px] text-[var(--color-muted)] block">
            {row.tgl_mulai && row.tgl_akhir ? `${formatDate(row.tgl_mulai)} — ${formatDate(row.tgl_akhir)}` : 'Rentang tanggal tidak tersedia'}
          </span>
        </div>
      )
    },
    {
      key: 'penerima',
      label: 'Karyawan Penerima',
      render: (_, row) => {
        const lines = row.lines || [];
        if (lines.length === 0) return <span className="text-xs text-[var(--color-muted)] italic">Tidak ada personel</span>;
        const firstTwo = lines.slice(0, 2).map(l => l.employee_nama || l.employee_kode).filter(Boolean);
        const remaining = lines.length - firstTwo.length;
        return (
          <div className="flex flex-wrap gap-1 items-center">
            {firstTwo.map((nama, idx) => (
              <span key={idx} className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-[var(--color-bg-hover)] border border-[var(--color-border)] text-[var(--color-text)] font-medium">
                {nama}
              </span>
            ))}
            {remaining > 0 && (
              <span className="text-[11px] text-[var(--color-muted)] font-medium bg-[var(--color-bg)] px-1.5 py-0.5 rounded border border-[var(--color-border)]">
                +{remaining} lainnya
              </span>
            )}
          </div>
        );
      }
    },
    {
      key: 'total_take_home',
      label: 'Total Utang Bersih',
      width: '150px',
      render: (v) => <span className="font-mono-num font-bold text-[var(--color-green-dark)]">{formatRp(v)}</span>
    },
    {
      key: 'status',
      label: 'Status',
      width: '100px',
      render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold ${STATUS_COLORS[v] || ''}`}>{v}</span>
    },
    {
      key: '_actions',
      label: '',
      width: '170px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          <Button size="sm" variant={row.status === PAYROLL_STATUS.DRAFT ? 'secondary' : 'ghost'} onClick={() => openDetail(row)}>
            {row.status === PAYROLL_STATUS.DRAFT ? '✏️ Edit Draft' : '👁️ Detail'}
          </Button>
          {row.status !== 'Void' && row.status !== PAYROLL_STATUS.VOID && (
            <Button size="sm" variant="danger" onClick={() => handleVoidMingguan(row.no_dokumen || row.kode, row.status)} disabled={saving}>
              {row.status === 'Draft' || String(row.kode).startsWith('DFT-') ? 'Hapus' : 'Void'}
            </Button>
          )}
        </div>
      )
    },
  ];

  return (
    <div className="space-y-5">
      {/* Header Halaman */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-[var(--color-text)]">Gaji / Insentif Mingguan</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Pencatatan dan pembayaran insentif & upah mingguan staf (PAY-06)</p>
        </div>
        <div className="flex flex-wrap gap-2.5 items-center">
          {/* Laporan Rekap Button Group */}
          <div className="flex gap-2 items-center bg-[var(--color-card)] px-3 py-1.5 rounded-lg border border-[var(--color-border)] shadow-sm">
            <span className="text-xs font-semibold text-[var(--color-muted)] whitespace-nowrap">Rekap PDF:</span>
            <input type="date" className="px-2 py-1 text-xs border border-[var(--color-border)] rounded-md bg-[var(--color-bg)]" value={reportDateRange.start}
              onChange={e => setReportDateRange(p => ({ ...p, start: e.target.value }))} title="Mulai Tanggal" />
            <span className="text-xs text-[var(--color-muted)]">-</span>
            <input type="date" className="px-2 py-1 text-xs border border-[var(--color-border)] rounded-md bg-[var(--color-bg)]" value={reportDateRange.end}
              onChange={e => setReportDateRange(p => ({ ...p, end: e.target.value }))} title="Sampai Tanggal" />
            <Button size="sm" variant="secondary" className="whitespace-nowrap px-2.5 py-1 text-xs"
              onClick={async () => {
                if (!reportDateRange.start || !reportDateRange.end) return toast('Pilih rentang tanggal untuk cetak rekap', 'error');
                try {
                  await downloadGajiMingguanRekapPdf(reportDateRange.start, reportDateRange.end);
                } catch (e) { toast(e?.message || 'Gagal mengunduh rekap PDF', 'error'); }
              }}>📄 Cetak</Button>
          </div>
          <Button onClick={openCreate} className="shadow-sm">+ Catat Pembayaran</Button>
        </div>
      </div>

      {/* KPI Metrics Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3.5">
        <KpiCard title="Total Dokumen" value={String(kpiMetrics.totalDocs)} color="neutral" />
        <KpiCard title="Total Utang Bersih (THP)" value={formatRp(kpiMetrics.totalThp)} color="green" />
        <KpiCard title="Draft Belum Posting" value={String(kpiMetrics.draftCount)} color={kpiMetrics.draftCount > 0 ? "amber" : "neutral"} />
        <KpiCard 
          title="Personel Unik Terlayani" 
          value={`${kpiMetrics.uniqueWorkersCount} Orang`} 
          color="blue"
          rightAction={
            <span className="text-[11px] font-mono text-[var(--color-muted)] bg-[var(--color-card)] px-1.5 py-0.5 rounded border border-[var(--color-border)]" title="Total akumulasi baris/slip pembayaran dari seluruh batch">
              {kpiMetrics.totalSlipCount} slip
            </span>
          }
        />
      </div>

      {/* Search & Filter Bar */}
      <Card padding="sm" className="space-y-3">
        <div className="flex flex-col sm:flex-row gap-3 items-center justify-between p-1">
          <div className="flex-1 w-full sm:w-auto relative">
            <span className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[var(--color-muted)] text-sm">
              🔍
            </span>
            <input
              type="text"
              className="w-full pl-9 pr-3 py-1.5 text-sm bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] text-[var(--color-text)] placeholder-[var(--color-muted)]"
              placeholder="Cari no. dokumen, periode minggu, nama atau kode karyawan..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
          <div className="flex items-center gap-2 w-full sm:w-auto justify-end">
            <span className="text-xs font-semibold text-[var(--color-muted)] whitespace-nowrap">Filter Status:</span>
            <select
              className="px-2.5 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] text-[var(--color-text)] font-medium"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="ALL">Semua Status</option>
              <option value="Posted">Posted</option>
              <option value="Draft">Draft</option>
              <option value="Void">Void</option>
            </select>
          </div>
        </div>

        <DataTable
          columns={columns}
          data={filteredRows}
          loading={loading}
          emptyText={searchTerm ? `Tidak ditemukan dokumen gaji mingguan dengan kata kunci "${searchTerm}".` : "Belum ada data gaji mingguan."}
        />
      </Card>

      {/* Detail Modal (Lebar 2XL dengan Informasi Karyawan & Slip Eksplisit) */}
      <Modal 
        isOpen={detailOpen} 
        onClose={() => { setDetailOpen(false); setDetailData(null); }} 
        title={`Detail Dokumen: ${detailData?.no_dokumen || detailData?.kode || ''} • ${detailData?.minggu_ke || ''}`} 
        size="2xl" 
        closeOnBackdrop={false} 
        closeOnEscape={false}
      >
        {detailData ? (
          <div className="space-y-4 text-sm">
            {/* Header Voucher Dokumen */}
            <div className="p-4 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)]">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 mb-3 border-b border-[var(--color-border)] gap-2">
                <div className="flex items-center gap-2">
                  <span className={`inline-flex items-center px-2.5 py-0.5 rounded text-xs font-bold ${STATUS_COLORS[detailData.status] || ''}`}>
                    STATUS: {detailData.status}
                  </span>
                  {detailData.journal_ref_posting_kode && (
                    <span className="text-xs font-mono bg-[var(--color-card)] px-2 py-0.5 rounded border border-[var(--color-border)] text-[var(--color-muted)]">
                      Jurnal: {detailData.journal_ref_posting_kode}
                    </span>
                  )}
                </div>
                {detailData.status !== 'Void' && detailData.status !== PAYROLL_STATUS.VOID && (
                  <Button size="sm" variant="danger" onClick={() => handleVoidMingguan(detailData.no_dokumen || detailData.kode, detailData.status)} disabled={saving}>
                    {detailData.status === 'Draft' || String(detailData.kode).startsWith('DFT-') ? 'Hapus Draf' : 'Batalkan Dokumen (VOID)'}
                  </Button>
                )}
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                <div>
                  <span className="text-[var(--color-muted)] block">No. Dokumen</span>
                  <span className="font-mono-num font-bold text-sm text-[var(--color-primary)]">{detailData.no_dokumen || detailData.kode}</span>
                </div>
                <div>
                  <span className="text-[var(--color-muted)] block">Periode / Minggu</span>
                  <span className="font-semibold text-sm text-[var(--color-text)]">{detailData.minggu_ke || '-'}</span>
                </div>
                <div>
                  <span className="text-[var(--color-muted)] block">Rentang Kerja</span>
                  <span className="font-medium text-[var(--color-text)]">
                    {detailData.tgl_mulai && detailData.tgl_akhir ? `${formatDate(detailData.tgl_mulai)} s/d ${formatDate(detailData.tgl_akhir)}` : '-'}
                  </span>
                </div>
                <div>
                  <span className="text-[var(--color-muted)] block">Tanggal Pencatatan</span>
                  <span className="font-medium text-[var(--color-text)]">{formatDate(detailData.tanggal)}</span>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs pt-3 mt-3 border-t border-[var(--color-border)]">
                <div>
                  <span className="text-[var(--color-muted)] block">Total Karyawan</span>
                  <span className="font-bold text-[var(--color-text)]">{detailData.lines?.length || 0} Orang Staf</span>
                </div>
                <div>
                  <span className="text-[var(--color-muted)] block">Keterangan Dokumen</span>
                  <span className="text-[var(--color-text)] italic">{detailData.keterangan || 'Tanpa keterangan khusus'}</span>
                </div>
                <div className="md:col-span-2 text-right">
                  <span className="text-[var(--color-muted)] block">Total Utang Bersih (THP)</span>
                  <span className="font-mono-num font-black text-lg text-[var(--color-green-dark)]">
                    {formatRp(detailData.total_take_home)}
                  </span>
                </div>
              </div>
            </div>

            {/* Tabel Rincian Karyawan */}
            <div className="overflow-x-auto border border-[var(--color-border)] rounded-xl custom-scrollbar max-h-[60vh]">
              <table className="w-full text-xs" style={{ minWidth: '1050px' }}>
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] uppercase border-b border-[var(--color-border)] font-semibold sticky top-0 z-10 shadow-2xs">
                  <tr>
                    <th className="px-3 py-2.5 text-left min-w-[240px]">Penerima / Karyawan</th>
                    <th className="px-2.5 py-2.5 text-center w-[90px]" title="Jumlah hari kehadiran kerja">Hari Kerja</th>
                    <th className="px-2.5 py-2.5 text-right w-[130px]" title="Total insentif harian yang didapat">Insentif</th>
                    <th className="px-2.5 py-2.5 text-right w-[130px]" title="Tunjangan BBM / Transport / Parkir">BBM/Transport</th>
                    <th className="px-2.5 py-2.5 text-right w-[120px]" title="Total upah lembur">Lembur</th>
                    <th className="px-2.5 py-2.5 text-right w-[130px]" title="Total potongan (Kasbon + Lainnya)">Potongan</th>
                    <th className="px-3 py-2.5 text-right w-[150px]">THP Bersih</th>
                    <th className="px-3 py-2.5 text-center w-[110px]">Aksi</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {(detailData.lines || []).map((l, i) => {
                    const totInsentif = l.total_insentif !== undefined && l.total_insentif !== null
                      ? Number(l.total_insentif)
                      : Math.round(parseFloat(l.hari_masuk || 0) * parseFloat(l.insentif_harian || 0));
                    const totLembur = l.total_lembur !== undefined && l.total_lembur !== null
                      ? Number(l.total_lembur)
                      : Math.round(parseFloat(l.lembur_jam || 0) * parseFloat(l.lembur_rate || 0));
                    const totPotongan = Math.round(parseFloat(l.pot_kasbon || 0)) + Math.round(parseFloat(l.pot_lain || 0));
                    const emp = employees.find(e => String(e.kode) === String(l.employee_kode));
                    const empNama = l.employee_nama || emp?.nama || `Pegawai [${l.employee_kode}]`;
                    const empJabatan = l.jabatan || emp?.jabatan || '';
                    const empDivisi = l.divisi || emp?.divisi || '';
                    
                    return (
                      <tr key={i} className="hover:bg-[var(--color-bg-hover)] transition-colors">
                        <td className="px-3 py-2.5">
                          <div className="flex items-center gap-2.5">
                            <div className="w-8 h-8 rounded-full bg-[var(--color-primary)] text-white flex items-center justify-center font-bold text-xs shrink-0 shadow-2xs">
                              {getInitials(empNama)}
                            </div>
                            <div>
                              <div className="font-bold text-sm text-[var(--color-text)]">{empNama}</div>
                              <div className="flex items-center gap-1.5 mt-0.5">
                                <span className="font-mono text-[11px] text-[var(--color-muted)] bg-[var(--color-bg)] px-1.5 py-0.2 rounded border border-[var(--color-border)] font-semibold">
                                  {l.employee_kode}
                                </span>
                                {(empJabatan || empDivisi) && (
                                  <span className="text-[11px] text-[var(--color-muted)] font-medium">
                                    {[empJabatan, empDivisi].filter(Boolean).join(' • ')}
                                  </span>
                                )}
                              </div>
                            </div>
                          </div>
                        </td>
                        <td className="px-2.5 py-2.5 text-center font-mono-num font-semibold text-xs">
                          <span className="bg-[var(--color-blue-light)] text-[var(--color-info)] px-2 py-0.5 rounded-md font-bold">
                            {l.hari_masuk || 0} hr
                          </span>
                        </td>
                        <td className="px-2.5 py-2.5 text-right font-mono-num">{formatRp(totInsentif)}</td>
                        <td className="px-2.5 py-2.5 text-right font-mono-num">{formatRp(l.bbm_parkir || 0)}</td>
                        <td className="px-2.5 py-2.5 text-right font-mono-num">{formatRp(totLembur)}</td>
                        <td className="px-2.5 py-2.5 text-right font-mono-num text-[var(--color-error)] font-medium">
                          {totPotongan > 0 ? `-${formatRp(totPotongan)}` : 'Rp 0'}
                        </td>
                        <td className="px-3 py-2.5 text-right font-mono-num font-bold text-[var(--color-green-dark)] text-sm">
                          {formatRp(l.take_home_pay || 0)}
                        </td>
                        <td className="px-3 py-2.5 text-center">
                          <Button
                            size="sm"
                            variant="secondary"
                            className="text-xs px-2.5 py-1 whitespace-nowrap shadow-2xs"
                            onClick={() => handleShowSlip(l, detailData)}
                          >
                            📄 Lihat Slip
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
                {detailTotals && (
                  <tfoot className="sticky bottom-0 z-10 bg-[var(--color-bg)] border-t-2 border-[var(--color-border)] font-semibold shadow-[0_-2px_6px_rgba(0,0,0,0.05)]">
                    <tr className="divide-x divide-[var(--color-border)] text-xs">
                      <td className="px-3 py-2.5 font-bold uppercase tracking-wider text-[11px] text-[var(--color-text)]">
                        TOTAL ({detailData.lines?.length || 0} Staf)
                      </td>
                      <td className="px-2.5 py-2.5 text-center font-mono-num font-bold text-[var(--color-info)]">
                        {detailTotals.totHari} hr
                      </td>
                      <td className="px-2.5 py-2.5 text-right font-mono-num font-bold text-emerald-800 dark:text-emerald-300">
                        {formatRp(detailTotals.totInsentif)}
                      </td>
                      <td className="px-2.5 py-2.5 text-right font-mono-num font-bold text-emerald-800 dark:text-emerald-300">
                        {formatRp(detailTotals.totBbm)}
                      </td>
                      <td className="px-2.5 py-2.5 text-right font-mono-num font-medium text-[var(--color-muted)]">
                        {formatRp(detailTotals.totLembur)}
                      </td>
                      <td className="px-2.5 py-2.5 text-right font-mono-num font-bold text-rose-700 dark:text-rose-400">
                        {detailTotals.totPotongan > 0 ? `-${formatRp(detailTotals.totPotongan)}` : 'Rp 0'}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono-num font-black text-sm text-[var(--color-green-dark)] bg-emerald-500/10">
                        {formatRp(detailTotals.totThp)}
                      </td>
                      <td className="px-3 py-2.5 text-center">
                        -
                      </td>
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>
          </div>
        ) : null}
      </Modal>

      {/* Create Modal */}
      <Modal 
        isOpen={createOpen} 
        onClose={() => setCreateOpen(false)} 
        title={editMode ? `Edit Gaji Mingguan: ${editKode}` : "Pembayaran Gaji Mingguan"} 
        size="full" 
        fullHeight 
        closeOnBackdrop={false}
        closeOnEscape={false}
        footer={
          <div className="flex items-center justify-between w-full">
            <div className="flex items-center gap-4">
              <div className="text-xs font-semibold text-[var(--color-muted)] flex items-center">
                Total Utang Bersih:
                <span className="text-xl font-black font-mono-num text-[var(--color-green-dark)] ml-2">
                  {formatRp(totalGross)}
                </span>
              </div>
              <div className="hidden sm:inline-flex items-center gap-1.5 text-xs text-[var(--color-muted)] bg-[var(--color-bg)] px-2.5 py-1 rounded-md border border-[var(--color-border)]">
                <span className="w-2 h-2 rounded-full bg-[var(--color-success)]" />
                <span>{activeStaffCount} Staf Aktif</span>
              </div>
            </div>
            <div className="flex gap-2.5">
              <Button variant="secondary" onClick={() => setCreateOpen(false)}>Batalkan</Button>
              <Button variant="secondary" onClick={() => handleSave('Draft')} loading={saving} disabled={saving} className="border border-[var(--color-border)] hover:bg-[var(--color-bg-hover)]">Simpan Draft</Button>
              <Button onClick={() => handleSave('Posted')} loading={saving} disabled={saving} className="shadow-sm">Posting Jurnal</Button>
            </div>
          </div>
        }
      >
        <Modal isOpen={confirmSave} onClose={() => setConfirmSave(false)} size="md" title="Peringatan Validasi Kehadiran" closeOnBackdrop={false} closeOnEscape={false}>
          <div className="p-4 space-y-4">
            <div className="flex items-start gap-3 text-[var(--color-warning)] bg-[var(--color-amber-light)] p-3 rounded-md border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)]">
              <svg className="w-5 h-5 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>
              <div className="text-sm">
                <p className="font-bold mb-1">Cek Kembali Input Anda</p>
                <p>Terdapat karyawan dengan <strong>0 hari kerja</strong> dan <strong>0 jam lembur</strong>, namun memiliki input Insentif atau BBM/Parkir.</p>
              </div>
            </div>
            <p className="text-sm text-[var(--color-text)]">Apakah Anda yakin ingin menyimpan dokumen ini?</p>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" onClick={() => setConfirmSave(false)}>Batal & Cek Ulang</Button>
              <Button onClick={() => { setConfirmSave(false); handleSave('ConfirmedSave'); }}>Ya, Lanjutkan Simpan</Button>
            </div>
          </div>
        </Modal>

        {/* ── FULL-WIDTH ERGONOMIC PAYROLL WORKSPACE ─────────────────────────── */}
        <fieldset disabled={saving} className="border-none p-0 m-0 flex flex-col w-full h-full min-w-0 min-h-0 flex-1">
          {/* ── TOP COMPACT DOCUMENT HEADER CARD ── */}
          <div className="bg-[var(--color-bg)]/80 backdrop-blur-xs border border-[var(--color-border)] rounded-xl p-3 sm:p-3.5 mb-3 shadow-xs flex-shrink-0 transition-all">
            <div className="flex items-center justify-between pb-2 mb-2 border-b border-[var(--color-border)]">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-bold text-xs text-[var(--color-text)] uppercase tracking-wider flex items-center gap-1.5">
                  <span>📄</span> {editMode ? `Edit Draft Dokumen: ${editKode}` : 'Pencatatan Gaji Mingguan Baru'}
                </span>
                <span className="text-[11px] font-mono text-[var(--color-muted)] bg-[var(--color-card)] px-2 py-0.5 rounded border border-[var(--color-border)]">
                  Status: Belum Dibayar (Utang)
                </span>
                {editMode && (
                  <span className="text-[10px] font-bold text-[var(--color-warning)] bg-[var(--color-amber-light)] px-1.5 py-0.5 rounded border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)]">
                    ⚠️ Mode Edit Draft
                  </span>
                )}
              </div>
              <button
                type="button"
                onClick={() => setIsHeaderCollapsed(!isHeaderCollapsed)}
                className="text-xs font-medium text-[var(--color-muted)] hover:text-[var(--color-text)] flex items-center gap-1 px-2 py-0.5 rounded hover:bg-[var(--color-bg-hover)] transition-colors cursor-pointer"
              >
                <span>{isHeaderCollapsed ? '▼ Tampilkan Header Dokumen' : '▲ Ciutkan Header'}</span>
              </button>
            </div>

            {!isHeaderCollapsed && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="block text-[11px] font-semibold text-[var(--color-muted)]">
                      Minggu Ke- <span className="text-[var(--color-error)]">*</span>
                    </label>
                    {editMode && (
                      <span className="text-[9px] font-bold text-[var(--color-warning)] bg-[var(--color-amber-light)] px-1 rounded" title="Mengubah dapat berakibat slip duplikat">
                        ⚠️ Slip Lock
                      </span>
                    )}
                  </div>
                  <input
                    type="text"
                    className="w-full px-2.5 py-1.5 rounded-lg text-xs bg-[var(--color-card)] border border-[var(--color-border)] text-[var(--color-text)] font-semibold focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] shadow-2xs"
                    value={form.minggu_ke}
                    placeholder="Contoh: Minggu ke-1, Agustus 2026"
                    onChange={(e) => setForm(p => ({ ...p, minggu_ke: e.target.value }))}
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-[var(--color-muted)] mb-1">
                    Tanggal Pengakuan Utang <span className="text-[var(--color-error)]">*</span>
                  </label>
                  <input
                    type="date"
                    className="w-full px-2.5 py-1.5 rounded-lg text-xs bg-[var(--color-card)] border border-[var(--color-border)] text-[var(--color-text)] font-medium focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] shadow-2xs"
                    value={form.tanggal}
                    onChange={(e) => setForm(p => ({ ...p, tanggal: e.target.value }))}
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-[var(--color-muted)] mb-1">
                    Periode Kerja (Mulai → Selesai) <span className="text-[var(--color-error)]">*</span>
                  </label>
                  <div className="flex items-center gap-1.5">
                    <input
                      type="date"
                      className="w-full px-2 py-1.5 rounded-lg text-xs bg-[var(--color-card)] border border-[var(--color-border)] text-[var(--color-text)] font-medium focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] shadow-2xs"
                      value={form.tgl_mulai}
                      onChange={(e) => setForm(p => ({ ...p, tgl_mulai: e.target.value }))}
                    />
                    <span className="text-[var(--color-muted)] font-bold text-xs flex-shrink-0 select-none">→</span>
                    <input
                      type="date"
                      className="w-full px-2 py-1.5 rounded-lg text-xs bg-[var(--color-card)] border border-[var(--color-border)] text-[var(--color-text)] font-medium focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] shadow-2xs"
                      value={form.tgl_akhir}
                      onChange={(e) => {
                        const tglAkhir = e.target.value;
                        setForm(p => ({
                          ...p,
                          tgl_akhir: tglAkhir,
                          minggu_ke: editMode ? p.minggu_ke : getWeekLabel(tglAkhir),
                        }));
                      }}
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-[var(--color-muted)] mb-1">
                    Keterangan Dokumen
                  </label>
                  <input
                    type="text"
                    className="w-full px-2.5 py-1.5 rounded-lg text-xs bg-[var(--color-card)] border border-[var(--color-border)] text-[var(--color-text)] focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] shadow-2xs"
                    value={form.keterangan}
                    placeholder="Opsional (misal: Gaji Mingguan Pabrik)..."
                    onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))}
                  />
                </div>
              </div>
            )}
          </div>

          {/* ── TABLE WORKSPACE & TOOLBAR ── */}
          <div className="flex-1 flex flex-col min-w-0 overflow-hidden bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl shadow-xs">
            {/* Toolbar */}
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between px-3.5 py-2.5 border-b border-[var(--color-border)] flex-shrink-0 bg-[var(--color-bg)]/40 gap-2.5">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-sm font-bold text-[var(--color-text)] flex items-center gap-1.5">
                  <span>👥</span> Rincian Upah Staf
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
                    Total THP: {formatRp(totalGross)}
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
                {/* Bulk Attendance Fill Presets */}
                <div className="flex items-center gap-1 bg-[var(--color-card)] px-2 py-1 rounded-lg border border-[var(--color-border)] text-xs text-[var(--color-muted)] shadow-2xs">
                  <span className="text-[11px] font-semibold whitespace-nowrap">Isi Masal:</span>
                  <button
                    type="button"
                    onClick={() => handleBulkSetHari(6)}
                    className="px-2 py-0.5 font-bold text-[11px] bg-[var(--color-bg)] hover:bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded text-[var(--color-text)] transition-colors cursor-pointer"
                    title="Isi otomatis 6 hari kerja untuk seluruh staf aktif"
                  >
                    6 Hari
                  </button>
                  <button
                    type="button"
                    onClick={() => handleBulkSetHari(7)}
                    className="px-2 py-0.5 font-bold text-[11px] bg-[var(--color-bg)] hover:bg-[var(--color-bg-hover)] border border-[var(--color-border)] rounded text-[var(--color-text)] transition-colors cursor-pointer"
                    title="Isi otomatis 7 hari kerja untuk seluruh staf aktif"
                  >
                    7 Hari
                  </button>
                </div>

                {confirmClear ? (
                  <div className="flex gap-1.5 items-center bg-[var(--color-red-light)] dark:bg-rose-900/30 border border-[color-mix(in_srgb,var(--color-error)_30%,transparent)] dark:border-rose-800 p-1 rounded-lg fade-in">
                    <span className="text-xs text-[var(--color-red)] font-semibold px-1">
                      {editMode ? '⚠️ Hapus semua rincian draft ini?' : 'Yakin kosongkan tabel?'}
                    </span>
                    <button onClick={clearAllLines} className="text-xs font-semibold text-white bg-[var(--color-red)] px-2.5 py-1 rounded hover:bg-[var(--color-red-dark)] transition-colors cursor-pointer">
                      Ya, Kosongkan
                    </button>
                    <button onClick={() => setConfirmClear(false)} className="text-xs font-semibold text-[var(--color-muted)] hover:text-[var(--color-text)] px-2.5 py-1 rounded transition-colors cursor-pointer">
                      Batal
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setConfirmClear(true)}
                    disabled={form.lines.length === 0}
                    className="text-xs font-medium text-[var(--color-red)] border border-[color-mix(in_srgb,var(--color-error)_30%,transparent)] dark:border-rose-800 bg-[var(--color-red-light)] dark:bg-rose-900/20 hover:bg-[var(--color-red-light)] disabled:opacity-40 disabled:cursor-not-allowed px-2.5 py-1.5 rounded-lg transition-colors flex items-center gap-1 cursor-pointer"
                    title="Kosongkan seluruh baris input tabel"
                  >
                    <span>🗑️</span>
                    <span className="hidden sm:inline">Kosongkan Input</span>
                  </button>
                )}

                <Button size="sm" variant="secondary" onClick={addLine} className="flex items-center gap-1 text-xs px-2.5 py-1.5 shadow-2xs">
                  <span>+</span>
                  <span>Tambah Baris</span>
                </Button>
              </div>
            </div>

            {/* Editable Spreadsheet Table */}
            <div className="flex-1 min-h-0 overflow-auto custom-scrollbar">
              <table className="w-full text-xs border-collapse" style={{ minWidth: '1380px' }}>
                {/* 2-Tier Sticky Header */}
                <thead className="sticky top-0 z-20 select-none shadow-xs">
                  {/* Tier 1: Group Categories */}
                  <tr className="text-[10px] uppercase font-bold tracking-wider divide-x divide-[#C8C0B2] dark:divide-[#2C3330]">
                    <th colSpan={2} className="px-3 py-1.5 text-left bg-[#DFD8CD] dark:bg-[#171B19] text-[var(--color-text)] font-extrabold sticky left-0 z-30 shadow-[3px_0_6px_-2px_rgba(0,0,0,0.12)] border-b border-[#CCC4B5] dark:border-[#2C3330]">
                      1. Identitas Karyawan
                    </th>
                    <th colSpan={3} className="px-3 py-1.5 text-center bg-emerald-100/90 dark:bg-emerald-950/70 text-emerald-950 dark:text-emerald-200 font-extrabold border-b border-emerald-300 dark:border-emerald-800">
                      2. Kehadiran & Upah Harian
                    </th>
                    <th colSpan={2} className="px-3 py-1.5 text-center bg-blue-100/90 dark:bg-blue-950/70 text-blue-950 dark:text-blue-200 font-extrabold border-b border-blue-300 dark:border-blue-800">
                      3. Lembur Kerja
                    </th>
                    <th colSpan={3} className="px-3 py-1.5 text-center bg-rose-100/90 dark:bg-rose-950/70 text-rose-950 dark:text-rose-200 font-extrabold border-b border-rose-300 dark:border-rose-800">
                      4. Potongan (Deductions)
                    </th>
                    <th colSpan={2} className="px-3 py-1.5 text-center bg-emerald-200/90 dark:bg-emerald-900/70 text-emerald-950 dark:text-emerald-100 font-black border-b border-emerald-400 dark:border-emerald-700">
                      5. Hasil Akhir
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
                    <th className="px-3 py-2 text-left min-w-[280px] max-w-[320px] sticky left-[44px] z-30 bg-[#E6E0D5] dark:bg-[#1E2320] shadow-[3px_0_6px_-2px_rgba(0,0,0,0.12)] border-r border-[#C8C0B2] dark:border-[#2C3330]">
                      Nama Staf / Personel
                    </th>
                    <th className="px-2.5 py-2 text-center w-[95px] min-w-[95px] text-emerald-900 dark:text-emerald-300" title="Jumlah hari kehadiran kerja minggu ini">
                      Hari Kerja
                    </th>
                    <th className="px-2.5 py-2 text-right w-[140px] min-w-[140px] text-emerald-900 dark:text-emerald-300" title="Nominal insentif atau upah harian yang didapat per hari kehadiran">
                      Insentif / Hr
                    </th>
                    <th className="px-2.5 py-2 text-right w-[140px] min-w-[140px] text-emerald-900 dark:text-emerald-300" title="Tunjangan BBM, transportasi, atau parkir lapangan mingguan">
                      BBM / Parkir
                    </th>
                    <th className="px-2.5 py-2 text-center w-[90px] min-w-[90px] text-blue-900 dark:text-blue-300" title="Jam lembur kerja aktual minggu ini">
                      Jam Lbr
                    </th>
                    <th className="px-2.5 py-2 text-right w-[130px] min-w-[130px] text-blue-900 dark:text-blue-300" title="Tarif upah lembur per jam">
                      Tarif Lbr / Jam
                    </th>
                    <th className="px-2.5 py-2 text-right w-[155px] min-w-[155px] text-rose-900 dark:text-rose-300" title="Potongan pinjaman/kasbon karyawan minggu ini">
                      Pot. Kasbon
                    </th>
                    <th className="px-2.5 py-2 text-right w-[135px] min-w-[135px] text-rose-900 dark:text-rose-300" title="Potongan lain-lain (misal denda/kerusakan)">
                      Pot. Lain
                    </th>
                    <th className="px-2.5 py-2 text-left w-[170px] min-w-[170px]" title="Keterangan atau alasan potongan lain-lain">
                      Catatan / Alasan
                    </th>
                    <th className="px-3 py-2 text-right w-[160px] min-w-[160px] text-emerald-950 dark:text-emerald-200 font-extrabold" title="Total THP Real-time (Pendapatan - Potongan)">
                      THP Bersih Live
                    </th>
                    <th className="px-2 py-2 text-center w-[46px] min-w-[46px]" title="Hapus Baris">
                      Aksi
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {form.lines.length === 0 ? (
                    <tr>
                      <td colSpan={12} className="text-center py-12 text-[var(--color-muted)]">
                        <div className="flex flex-col items-center justify-center gap-2">
                          <span className="text-3xl">👥</span>
                          <span className="text-sm font-semibold text-[var(--color-text)]">Belum ada baris karyawan</span>
                          <span className="text-xs text-[var(--color-muted)]">Klik tombol "+ Tambah Baris" atau "Muat Karyawan Aktif" di atas untuk menambahkan daftar staf.</span>
                          <Button size="sm" variant="secondary" onClick={addLine} className="mt-1">
                            + Tambah Baris Pertama
                          </Button>
                        </div>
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
                    displayedLines.map(({ line, originalIndex: idx }) => {
                      const hk = parseFloat(line.hari_masuk || 0);
                      const lj = parseFloat(line.lembur_jam || 0);
                      const rateIns = parseFloat(line.insentif_harian || 0);
                      const bbm = parseFloat(line.bbm_parkir || 0);
                      const totalPendapatan = (hk * rateIns) + bbm;
                      const hasWarning = hk <= 0 && lj <= 0 && totalPendapatan > 0;
                      const isSkipped = skippedSet.has(String(line.employee_kode));
                      
                      const isEven = idx % 2 === 0;
                      const rowBg = isSkipped 
                        ? 'opacity-40 bg-[var(--color-bg)]/40 hover:opacity-75' 
                        : (isEven ? 'bg-[var(--color-card)]' : 'bg-[#FAF8F5] dark:bg-[#151817]') +
                          ' hover:bg-amber-100/40 dark:hover:bg-amber-950/30' +
                          ' focus-within:bg-amber-100/70 dark:focus-within:bg-amber-950/50' +
                          ' focus-within:ring-2 focus-within:ring-inset focus-within:ring-[var(--color-accent)]';

                      const stickyColBg = (isEven ? 'bg-[var(--color-card)]' : 'bg-[#FAF8F5] dark:bg-[#151817]') +
                        ' group-hover:bg-amber-100/50 dark:group-hover:bg-amber-950/40' +
                        ' group-focus-within:bg-amber-100/90 dark:group-focus-within:bg-amber-950/70';

                      const cellInput = `w-full px-2 py-1 rounded-md text-[13px] bg-white dark:bg-[#1E2320] border border-[var(--color-border)] hover:border-[var(--color-accent)] focus:bg-white dark:focus:bg-[#252C28] focus:border-[var(--color-accent)] focus:outline-none focus:ring-2 focus:ring-[var(--color-accent)]/30 font-mono-num transition-all shadow-2xs disabled:opacity-40 disabled:cursor-not-allowed`;
                      const warnInput = `w-full px-2 py-1 rounded-md text-[13px] bg-amber-500/10 border border-amber-500 text-amber-900 dark:text-amber-200 focus:bg-white dark:focus:bg-[#252C28] focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/40 font-mono-num transition-all disabled:opacity-40 disabled:cursor-not-allowed`;

                      return (
                        <tr 
                          key={idx} 
                          className={`group transition-all duration-150 divide-x divide-[var(--color-border)]/40 ${rowBg}`}
                        >
                          {/* Col 1: Checkbox */}
                          <td className={`px-2 py-1.5 text-center align-middle sticky left-0 z-10 transition-colors ${stickyColBg}`}>
                            <input
                              type="checkbox"
                              checked={!isSkipped}
                              onChange={() => toggleSkip(String(line.employee_kode))}
                              title={isSkipped ? 'Sertakan karyawan ini' : 'Hapus centang untuk tidak memberikan gaji (skip)'}
                              className="w-4 h-4 text-[var(--color-primary)] bg-[var(--color-card)] border-[var(--color-border)] rounded focus:ring-[var(--color-accent)] cursor-pointer transition-all"
                            />
                          </td>

                          {/* Col 2: Identity (Sticky) */}
                          <td className={`px-3 py-1.5 align-middle sticky left-[44px] z-10 shadow-[3px_0_6px_-2px_rgba(0,0,0,0.1)] border-r border-[var(--color-border)] transition-colors ${stickyColBg}`}>
                            {line.employee_kode ? (
                              <div className="flex items-center justify-between gap-1.5 py-0.5">
                                <div className="flex items-center gap-2 min-w-0 flex-1">
                                  <div className="w-7 h-7 rounded-full bg-[var(--color-primary)]/10 text-[var(--color-primary)] font-bold text-xs flex items-center justify-center shrink-0 uppercase border border-[var(--color-primary)]/20">
                                    {(line.employee_nama || 'K').slice(0, 2)}
                                  </div>
                                  <div className="min-w-0 flex-1">
                                    <div className="flex items-center gap-1.5 leading-tight">
                                      <span className="font-semibold text-xs text-[var(--color-text)] truncate" title={line.employee_nama}>
                                        {line.employee_nama}
                                      </span>
                                      <span className="text-[10px] font-mono-num text-[var(--color-muted)] bg-[var(--color-bg)] px-1 py-0.2 rounded border border-[var(--color-border)] shrink-0">
                                        {line.employee_kode}
                                      </span>
                                    </div>
                                    <div className="text-[10px] text-[var(--color-muted)] truncate">
                                      {[line.jabatan, line.divisi].filter(Boolean).join(' • ') || 'Staf Mingguan'}
                                    </div>
                                  </div>
                                </div>
                                <div className="flex items-center gap-1 shrink-0">
                                  <button
                                    type="button"
                                    onClick={() => {
                                      const emp = employees.find(w => String(w.kode) === String(line.employee_kode));
                                      checkHistory(line.employee_kode, emp?.nama || line.employee_nama || line.employee_kode, form.minggu_ke);
                                    }}
                                    className="px-1.5 py-0.5 text-[10px] font-medium text-[var(--color-warning)] bg-[var(--color-amber-light)] hover:opacity-85 border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)] rounded transition-colors flex items-center gap-0.5"
                                    title="Cek Histori Karyawan di Minggu Ini"
                                  >
                                    <span>⏱</span>
                                    <span className="hidden sm:inline">Histori</span>
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => handleShowSlip(line)}
                                    className="px-1.5 py-0.5 text-[10px] font-medium text-[var(--color-info)] bg-[var(--color-blue-light)] hover:opacity-85 border border-[color-mix(in_srgb,var(--color-info)_25%,transparent)] rounded transition-colors flex items-center gap-0.5"
                                    title="Lihat Slip & Detail Perhitungan Gaji"
                                  >
                                    <span>📄</span>
                                    <span className="hidden sm:inline">Slip</span>
                                  </button>
                                  {!isSkipped && (
                                    <button
                                      type="button"
                                      onClick={() => {
                                        setLine(idx, 'employee_kode', '');
                                        setLine(idx, 'employee_nama', '');
                                      }}
                                      className="p-1 text-[var(--color-muted)] hover:text-rose-500 rounded hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-colors"
                                      title="Ganti Karyawan"
                                    >
                                      <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"/></svg>
                                    </button>
                                  )}
                                </div>
                              </div>
                            ) : (
                              <SearchableSelect
                                options={employees
                                  .filter(w => {
                                    const skema = (w.anchor_1 || 'BULANAN_FULL').trim();
                                    const isWeekly = skema === 'BULANAN_TUNJANGAN_MINGGUAN' || skema === 'MINGGUAN_MURNI';
                                    return isWeekly || String(w.kode) === String(line.employee_kode);
                                  })
                                  .map((w) => ({ 
                                    label: `${w.nama} (${w.kode}) • ${w.jabatan || 'Staf'}${w.divisi ? ' - ' + w.divisi : ''}`, 
                                    value: String(w.kode) 
                                  }))}
                                value={line.employee_kode}
                                placeholder="-- Pilih Karyawan --"
                                disabled={isSkipped}
                                onChange={(val) => {
                                   const selCode = val;
                                   const selEmp = employees.find(w => String(w.kode) === String(selCode)) || null;
                                   const defaults = resolveWeeklyDefaults(selEmp);
                                   setForm((prev) => {
                                     const newLines = [...prev.lines];
                                     newLines[idx] = { 
                                       ...newLines[idx], 
                                       employee_kode: selCode,
                                       employee_nama: selEmp?.nama || selCode,
                                       jabatan: selEmp?.jabatan || '',
                                       divisi: selEmp?.divisi || '',
                                       insentif_harian: defaults.insentif_harian,
                                       insentif_master: defaults.insentif_master,
                                       bbm_parkir: defaults.bbm_parkir,
                                       bbm_master: defaults.bbm_master
                                     };
                                     return { ...prev, lines: newLines };
                                   });
                                }}
                              />
                            )}
                          </td>

                          {/* Col 3: Hari Kerja */}
                          <td className="px-2 py-1.5 align-middle">
                            <input 
                              type="text" 
                              disabled={isSkipped} 
                              inputMode="decimal"
                              onFocus={(e) => e.target.select()}
                              className={`${cellInput} text-center font-bold text-emerald-800 dark:text-emerald-300`} 
                              value={line.hari_masuk} 
                              placeholder="0" 
                              onChange={(e) => {
                                let val = e.target.value.replace(/[^0-9.,]/g, '').replace(/,/g, '.');
                                val = val.replace(/(\..*?)\..*/g, '$1');
                                setLine(idx, 'hari_masuk', val);
                              }} 
                            />
                          </td>

                          {/* Col 4: Insentif / Hari */}
                          <td className="px-2 py-1.5 align-middle" title={parseFloat(line.insentif_harian || 0) !== parseFloat(line.insentif_master || 0) ? "Nilai insentif berbeda dari master insentif/upah harian" : (hasWarning ? "Peringatan: 0 Hari Kerja tapi ada nominal upah" : "")}>
                            <input 
                              type="text" 
                              disabled={isSkipped} 
                              inputMode="numeric"
                              onFocus={(e) => e.target.select()}
                              className={`${(parseFloat(line.insentif_harian || 0) !== parseFloat(line.insentif_master || 0)) || hasWarning ? warnInput : cellInput} text-right text-emerald-700 dark:text-emerald-400 font-medium`} 
                              value={formatInput(line.insentif_harian)} 
                              placeholder="0" 
                              onChange={(e) => setLine(idx, 'insentif_harian', e.target.value.replace(/\D/g, ''))} 
                            />
                          </td>

                          {/* Col 5: BBM / Parkir */}
                          <td className="px-2 py-1.5 align-middle" title={parseFloat(line.bbm_parkir || 0) > 0 && parseFloat(line.hari_masuk || 0) <= 0 ? "Peringatan: 0 Hari Kerja tapi ada penerimaan BBM" : (line.bbm_master ? `Standar Master Transport: Rp ${formatInput(line.bbm_master)}` : "")}>
                            <input 
                              type="text" 
                              disabled={isSkipped} 
                              inputMode="numeric"
                              onFocus={(e) => e.target.select()}
                              className={`${hasWarning ? warnInput : cellInput} text-right text-emerald-700 dark:text-emerald-400 font-medium`} 
                              value={formatInput(line.bbm_parkir)} 
                              placeholder={line.bbm_master ? formatInput(line.bbm_master) : "0"} 
                              onChange={(e) => setLine(idx, 'bbm_parkir', e.target.value.replace(/\D/g, ''))} 
                            />
                          </td>

                          {/* Col 6: Lembur Jam */}
                          <td className="px-2 py-1.5 align-middle">
                            <input 
                              type="text" 
                              disabled={isSkipped} 
                              inputMode="decimal"
                              onFocus={(e) => e.target.select()}
                              className={`${cellInput} text-center text-blue-700 dark:text-blue-300 font-medium`} 
                              value={line.lembur_jam} 
                              placeholder="0" 
                              onChange={(e) => {
                                let val = e.target.value.replace(/[^0-9.,]/g, '').replace(/,/g, '.');
                                val = val.replace(/(\..*?)\..*/g, '$1');
                                setLine(idx, 'lembur_jam', val);
                              }} 
                            />
                          </td>

                          {/* Col 7: Lembur Rate */}
                          <td className="px-2 py-1.5 align-middle">
                            <input 
                              type="text" 
                              disabled={isSkipped} 
                              inputMode="numeric"
                              onFocus={(e) => e.target.select()}
                              className={`${cellInput} text-right text-blue-700 dark:text-blue-300 font-medium`} 
                              value={formatInput(line.lembur_rate)} 
                              placeholder="20.000" 
                              onChange={(e) => setLine(idx, 'lembur_rate', e.target.value.replace(/\D/g, ''))} 
                            />
                          </td>

                          {/* Col 8: Potongan Kasbon */}
                          <td className="px-2 py-1.5 align-middle">
                            <div className="relative flex items-center w-full">
                              <input
                                type="text"
                                disabled={isSkipped}
                                inputMode="numeric"
                                onFocus={(e) => e.target.select()}
                                className={`${cellInput} text-right text-rose-700 dark:text-rose-400 font-medium ${line.employee_kode ? 'pr-7' : ''}`}
                                value={formatInput(line.pot_kasbon)}
                                placeholder="0"
                                onChange={(e) => setLine(idx, 'pot_kasbon', e.target.value.replace(/\D/g, ''))}
                              />
                              {line.employee_kode && (
                                <button
                                  type="button"
                                  title="Lihat Mutasi & Sisa Kasbon"
                                  disabled={isSkipped}
                                  onClick={() => {
                                    const emp = employees.find(w => String(w.kode) === String(line.employee_kode));
                                    setKasbonModal({
                                      isOpen: true,
                                      personType: 'EMPLOYEE',
                                      personKode: line.employee_kode,
                                      personNama: emp?.nama || line.employee_nama || line.employee_kode,
                                    });
                                  }}
                                  className="absolute right-1 px-1 py-0.5 rounded text-[11px] text-[var(--color-muted)] hover:text-[var(--color-primary)] hover:bg-[var(--color-bg)] transition-colors disabled:opacity-30"
                                >
                                  📋
                                </button>
                              )}
                            </div>
                          </td>

                          {/* Col 9: Potongan Lain */}
                          <td className="px-2 py-1.5 align-middle">
                            <input 
                              type="text" 
                              disabled={isSkipped} 
                              inputMode="numeric"
                              onFocus={(e) => e.target.select()}
                              className={`${cellInput} text-right text-rose-700 dark:text-rose-400 font-medium`} 
                              value={formatInput(line.pot_lain)} 
                              placeholder="0" 
                              onChange={(e) => setLine(idx, 'pot_lain', e.target.value.replace(/\D/g, ''))} 
                            />
                          </td>

                          {/* Col 10: Catatan / Keterangan */}
                          <td className="px-2 py-1.5 align-middle">
                            <input 
                              type="text" 
                              disabled={isSkipped} 
                              className={`${cellInput} text-left font-sans text-xs`} 
                              value={line.keterangan || ''} 
                              placeholder="Opsional..." 
                              onChange={(e) => setLine(idx, 'keterangan', e.target.value)} 
                            />
                          </td>

                          {/* Col 11: THP Bersih Live */}
                          <td className="px-2 py-1.5 text-right align-middle">
                            <div className={`px-2.5 py-1 rounded-md text-[13px] font-extrabold font-mono-num text-right inline-block min-w-[110px] shadow-2xs transition-all ${
                              isSkipped 
                                ? 'text-[var(--color-muted)] bg-[var(--color-bg)]/60 border border-[var(--color-border)]' 
                                : 'text-emerald-950 dark:text-emerald-200 bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-300 dark:border-emerald-700/60'
                            }`}>
                              {isSkipped ? 'Rp 0' : formatRp(calcLineTotal(line))}
                            </div>
                          </td>

                          {/* Col 12: Aksi */}
                          <td className="px-2 py-1.5 text-center align-middle">
                            <button
                              type="button"
                              onClick={() => removeLine(idx)}
                              className="p-1 text-[var(--color-muted)] hover:text-[var(--color-error)] hover:bg-[var(--color-red-light)] rounded-md transition-colors"
                              title="Hapus Karyawan Ini dari Tabel"
                            >
                              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg>
                            </button>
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
                          TOTAL AUDIT MINGGU INI
                        </span>
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-[var(--color-primary)] text-white dark:bg-emerald-600 font-bold font-mono-num shadow-2xs">
                          {activeStaffCount} staf aktif
                        </span>
                      </div>
                    </td>
                    <td className="px-2.5 py-2 text-center font-extrabold text-emerald-950 dark:text-emerald-200">
                      <span className="bg-emerald-600/10 dark:bg-emerald-400/15 px-2 py-0.5 rounded-md border border-emerald-600/20">
                        {tableTotals.totHari} hr
                      </span>
                    </td>
                    <td className="px-2.5 py-2 text-right font-extrabold text-emerald-950 dark:text-emerald-200">
                      {formatRp(tableTotals.totInsentif)}
                    </td>
                    <td className="px-2.5 py-2 text-right font-extrabold text-emerald-950 dark:text-emerald-200">
                      {formatRp(tableTotals.totBbm)}
                    </td>
                    <td className="px-2.5 py-2 text-center font-extrabold text-blue-950 dark:text-blue-200">
                      <span className="bg-blue-600/10 dark:bg-blue-400/15 px-2 py-0.5 rounded-md border border-blue-600/20">
                        {tableTotals.totLemburJam} j
                      </span>
                    </td>
                    <td className="px-2.5 py-2 text-right font-extrabold text-blue-950 dark:text-blue-200">
                      {formatRp(tableTotals.totLemburNominal)}
                    </td>
                    <td className="px-2.5 py-2 text-right font-extrabold text-rose-950 dark:text-rose-200">
                      {formatRp(tableTotals.totKasbon)}
                    </td>
                    <td className="px-2.5 py-2 text-right font-extrabold text-rose-950 dark:text-rose-200">
                      {formatRp(tableTotals.totPotLain)}
                    </td>
                    <td className="px-2.5 py-2 text-center text-[10px] text-[var(--color-muted)]">
                      —
                    </td>
                    <td className="px-3 py-2 text-right">
                      <span className="inline-block px-3 py-1.5 rounded-lg bg-[var(--color-primary)] text-white dark:bg-emerald-600 font-black text-sm shadow-sm tracking-tight font-mono-num">
                        {formatRp(tableTotals.totThp)}
                      </span>
                    </td>
                    <td className="px-2 py-2 text-center text-[10px] text-[var(--color-muted)]">
                      —
                    </td>
                  </tr>
                </tfoot>
              </table>
            </div>
            
            <div className="flex-shrink-0 px-4 py-2 border-t border-[var(--color-border)] bg-[var(--color-card)] flex flex-wrap items-center justify-between text-xs text-[var(--color-muted)] gap-3 shadow-2xs">
              <div className="flex items-center gap-2">
                <span className="text-amber-500 font-bold">💡 Tips Ergonomi:</span>
                <span>Gunakan tombol <kbd className="px-1.5 py-0.5 rounded bg-[var(--color-bg-hover)] border border-[var(--color-border)] font-mono text-[10px]">Tab</kbd> untuk berpindah antar kolom. Angka otomatis terseleksi untuk pengetikan cepat.</span>
              </div>
              <div className="flex items-center gap-3.5 font-mono-num text-[11px]">
                <span>Total Baris: <strong>{form.lines.length}</strong></span>
                <span>Aktif: <strong className="text-[var(--color-success)]">{activeStaffCount}</strong></span>
                {skippedSet.size > 0 && <span>Dilewati: <strong className="text-amber-500">{skippedSet.size}</strong></span>}
                <span className="text-[var(--color-border)]">|</span>
                <span>Total Netto: <strong className="text-[var(--color-green-dark)] text-xs font-bold">{formatRp(tableTotals.totThp)}</strong></span>
              </div>
            </div>
          </div>
        </fieldset>
      </Modal>



      {/* ── SLIP GAJI & COUNTER AUDIT MODAL ───────────────────────────────────── */}
      <Modal
        isOpen={slipOpen}
        onClose={() => { setSlipOpen(false); setSlipLine(null); setSlipHistory([]); }}
        title={`Slip Gaji Mingguan: ${slipLine?.employee_nama || 'Karyawan'} (${slipLine?.employee_kode || '-'})`}
        size="lg"
        closeOnBackdrop={false}
        closeOnEscape={false}
      >
        {slipLine && (
          <div className="space-y-4">
            {/* Header Voucher Karyawan */}
            <div className="p-4 rounded-xl bg-gradient-to-r from-[var(--color-bg)] to-[var(--color-bg-hover)] border border-[var(--color-border)] shadow-sm">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-center gap-3.5">
                  <div className="w-12 h-12 rounded-xl bg-[var(--color-primary)] text-white flex items-center justify-center font-black text-lg shadow-sm shrink-0">
                    {getInitials(slipLine.employee_nama)}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="font-bold text-lg text-[var(--color-text)]">{slipLine.employee_nama}</h3>
                      <span className="font-mono text-xs bg-[var(--color-card)] text-[var(--color-muted)] border border-[var(--color-border)] px-2 py-0.5 rounded font-semibold">
                        {slipLine.employee_kode}
                      </span>
                    </div>
                    <p className="text-xs text-[var(--color-muted)] mt-0.5 font-medium">
                      {[slipLine.jabatan, slipLine.divisi].filter(Boolean).join(' • ') || 'Staf Karyawan'}
                    </p>
                  </div>
                </div>
                <div className="sm:text-right border-t sm:border-t-0 pt-2 sm:pt-0 border-[var(--color-border)]">
                  <div className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider">No. Dokumen & Periode</div>
                  <div className="font-mono-num font-bold text-sm text-[var(--color-primary)] mt-0.5">
                    {slipLine.header_kode || editKode || form.no_dokumen || form.kode || 'DRAFT'}
                  </div>
                  <div className="text-xs text-[var(--color-text)] font-medium mt-0.5">
                    {slipLine.minggu_ke || form.minggu_ke || '-'}
                    {(slipLine.tgl_mulai || form.tgl_mulai) && (
                      <span className="text-[var(--color-muted)] ml-1">
                        ({formatDate(slipLine.tgl_mulai || form.tgl_mulai)} - {formatDate(slipLine.tgl_akhir || form.tgl_akhir)})
                      </span>
                    )}
                  </div>
                  <div className="text-[11px] text-[var(--color-muted)] mt-0.5">
                    Kehadiran: <span className="font-semibold text-[var(--color-text)]">{parseFloat(slipLine.hari_masuk || 0)} Hari</span>
                    {Number(slipLine.lembur_jam || 0) > 0 && <span> • Lembur {slipLine.lembur_jam} Jam</span>}
                  </div>
                </div>
              </div>
            </div>

            {loadingSlip ? (
              <div className="p-3 rounded-md bg-[var(--color-bg-hover)] border text-[var(--color-muted)] text-xs text-center">
                Memeriksa riwayat pembayaran mingguan...
              </div>
            ) : slipHistory.length > 0 ? (
              <div className="p-3 rounded-md bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_40%,transparent)] text-[var(--color-warning)] text-xs space-y-1.5">
                <div className="flex items-center gap-1.5 font-bold text-[var(--color-warning)]">
                  <span>⚠️ PERINGATAN: Histori Transaksi Ditemukan</span>
                </div>
                <p>
                  Karyawan ini <b>SUDAH MENERIMA GAJI MINGGUAN</b> pada minggu/periode yang bersinggungan (<b>{form.minggu_ke}</b>).
                  Pastikan dokumen ini bukan pembayaran ganda.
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
            ) : null}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="border border-[var(--color-border)] rounded-lg p-3 space-y-2 bg-[var(--color-bg)]">
                <h4 className="text-xs font-bold text-[var(--color-green-dark)] uppercase tracking-wider border-b pb-1.5">
                  Pendapatan (Bruto)
                </h4>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between">
                    <span>Insentif / Upah Harian</span>
                    <span className="font-mono-num font-medium">
                      {formatRp(Math.round(parseFloat(slipLine.hari_masuk || 0) * parseFloat(slipLine.insentif_harian || 0)))}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span>Tunj. BBM & Parkir</span>
                    <span className="font-mono-num font-medium">{formatRp(parseFloat(slipLine.bbm_parkir || 0))}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Lembur ({parseFloat(slipLine.lembur_jam || 0)} Jam)</span>
                    <span className="font-mono-num font-medium">
                      {formatRp(Math.round(parseFloat(slipLine.lembur_jam || 0) * parseFloat(slipLine.lembur_rate || 0)))}
                    </span>
                  </div>
                  <div className="border-t pt-1.5 flex justify-between font-bold text-[var(--color-text)]">
                    <span>TOTAL BRUTO</span>
                    <span className="font-mono-num text-sm">
                      {formatRp(
                        Math.round(parseFloat(slipLine.hari_masuk || 0) * parseFloat(slipLine.insentif_harian || 0)) +
                        Math.round(parseFloat(slipLine.bbm_parkir || 0)) +
                        Math.round(parseFloat(slipLine.lembur_jam || 0) * parseFloat(slipLine.lembur_rate || 0))
                      )}
                    </span>
                  </div>
                </div>
              </div>

              <div className="border border-[var(--color-border)] rounded-lg p-3 space-y-2 bg-[var(--color-bg)]">
                <h4 className="text-xs font-bold text-[var(--color-red)] uppercase tracking-wider border-b pb-1.5">
                  Potongan (Deductions)
                </h4>
                <div className="space-y-1.5 text-xs">
                  {parseFloat(slipLine.pot_kasbon || 0) > 0 && (
                    <div className="flex justify-between">
                      <span>Kasbon / Pinjaman</span>
                      <span className="font-mono-num font-medium text-[var(--color-red)]">{formatRp(parseFloat(slipLine.pot_kasbon || 0))}</span>
                    </div>
                  )}
                  {(parseFloat(slipLine.pot_lain || 0) > 0 || slipLine.keterangan) && (
                    <div className="flex justify-between">
                      <span>Pot. Lain {slipLine.keterangan ? `(${slipLine.keterangan})` : ''}</span>
                      <span className="font-mono-num font-medium text-[var(--color-red)]">{formatRp(parseFloat(slipLine.pot_lain || 0))}</span>
                    </div>
                  )}
                  <div className="border-t pt-1.5 flex justify-between font-bold text-[var(--color-red)]">
                    <span>TOTAL POTONGAN</span>
                    <span className="font-mono-num text-sm">
                      {formatRp(
                        Math.round(parseFloat(slipLine.pot_kasbon || 0)) +
                        Math.round(parseFloat(slipLine.pot_lain || 0))
                      )}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <div className="p-4 rounded-lg bg-[var(--color-green-light)] border border-[color-mix(in_srgb,var(--color-success)_40%,transparent)] flex items-center justify-between">
              <div>
                <span className="text-xs font-bold text-[var(--color-success)] block">TAKE HOME PAY (THP BERSIH)</span>
                <span className="text-[11px] text-[var(--color-success)]">Total Bruto dikurangi Total Potongan</span>
              </div>
              <div className="text-xl font-bold font-mono-num text-[var(--color-green-dark)]">
                {formatRp(
                  Math.round(parseFloat(slipLine.hari_masuk || 0) * parseFloat(slipLine.insentif_harian || 0)) +
                  Math.round(parseFloat(slipLine.bbm_parkir || 0)) +
                  Math.round(parseFloat(slipLine.lembur_jam || 0) * parseFloat(slipLine.lembur_rate || 0)) -
                  (Math.round(parseFloat(slipLine.pot_kasbon || 0)) + Math.round(parseFloat(slipLine.pot_lain || 0)))
                )}
              </div>
            </div>
            
            {/* Footer Cetak Slip Mingguan */}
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
      {/* Histori Modal (Poka-Yoke) */}
      <Modal isOpen={historiModalOpen} onClose={() => setHistoriModalOpen(false)} title={`Histori Pembayaran: ${historiData?.employee_nama || 'Karyawan'} (${historiData?.employee_kode || '-'})`} size="lg" closeOnBackdrop={false} closeOnEscape={false}>
        {historiData && (
          <div className="space-y-4">
            <div className="bg-[var(--color-bg)] border border-[var(--color-border)] rounded-xl p-3.5 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-[var(--color-primary)] text-white flex items-center justify-center font-bold text-sm shrink-0 shadow-sm">
                  {getInitials(historiData.employee_nama)}
                </div>
                <div>
                  <div className="text-sm font-bold text-[var(--color-text)]">{historiData.employee_nama}</div>
                  <div className="flex items-center gap-1.5 mt-0.5">
                    <span className="font-mono text-xs text-[var(--color-muted)] font-semibold bg-[var(--color-card)] px-1.5 py-0.2 rounded border border-[var(--color-border)]">
                      {historiData.employee_kode}
                    </span>
                    {(historiData.jabatan || historiData.divisi) && (
                      <span className="text-xs text-[var(--color-muted)] font-medium">
                        {[historiData.jabatan, historiData.divisi].filter(Boolean).join(' • ')}
                      </span>
                    )}
                  </div>
                </div>
              </div>
              <div className="text-right">
                <span className="text-xs text-[var(--color-muted)] block">Periode Evaluasi</span>
                <span className="text-xs font-semibold text-[var(--color-primary)]">{historiData.minggu_ke}</span>
              </div>
            </div>

            {historiData.records.length === 0 ? (
              <div className="bg-[var(--color-green-light)] dark:bg-emerald-900/30 border border-[color-mix(in_srgb,var(--color-success)_30%,transparent)] dark:border-emerald-800 rounded-md p-4 text-center">
                <p className="text-sm text-[var(--color-success)] font-medium">
                  ✓ Karyawan ini belum pernah masuk dalam perhitungan draft atau posting di {historiData.minggu_ke}. Aman untuk diproses!
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="bg-[var(--color-amber-light)] dark:bg-amber-900/30 border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)] dark:border-amber-800 rounded-md p-3">
                  <p className="text-sm text-[var(--color-warning)] dark:text-amber-300 font-medium flex items-center gap-2">
                    <span>⚠️</span> Terdapat {historiData.records.length} histori transaksi untuk karyawan ini di minggu yang sama!
                  </p>
                </div>
                
                <div className="overflow-x-auto border border-[var(--color-border)] rounded-md">
                  <table className="w-full text-sm">
                    <thead className="bg-[var(--color-bg)] border-b border-[var(--color-border)] text-[var(--color-muted)] font-semibold text-xs text-left">
                      <tr>
                        <th className="px-3 py-2">No Dokumen</th>
                        <th className="px-3 py-2">Tgl Catat</th>
                        <th className="px-3 py-2 text-center">Kehadiran</th>
                        <th className="px-3 py-2 text-right">Take Home Pay</th>
                        <th className="px-3 py-2 text-center">Status Dokumen</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--color-border)]">
                      {historiData.records.map((r, i) => (
                        <tr key={i} className="bg-[var(--color-card)] hover:bg-[var(--color-bg-hover)]">
                          <td className="px-3 py-2 font-mono-num text-xs">{r.no_dokumen}</td>
                          <td className="px-3 py-2">{formatDate(r.tanggal)}</td>
                          <td className="px-3 py-2 text-center">{r.employee_line?.hari_masuk || 0} Hr</td>
                          <td className="px-3 py-2 text-right font-mono-num font-medium text-[var(--color-green-dark)]">{formatRp(r.employee_line?.take_home_pay || 0)}</td>
                          <td className="px-3 py-2 text-center">
                            <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold ${STATUS_COLORS[r.status] || ''}`}>
                              {r.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
            
            <div className="flex justify-end pt-2">
              <Button onClick={() => setHistoriModalOpen(false)}>Tutup Info Histori</Button>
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
