import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import KasbonMutasiModal from '../components/payroll/KasbonMutasiModal';
/*
 * =================================================================================
 * [AI CONTEXT] ACTIVE DATABASE TABLES FOR THIS MODULE
 * MASTER REFERENCE: workers, labor_members
 * TRANSACTION HEADER: upah_header
 * TRANSACTION LINES: upah_lines
 * =================================================================================
 */
// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { Card, DataTable, Button, Modal, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { fetchPdfBlob, postDownloadFile } from '../api/client';
import PdfPreviewModal from '../components/PdfPreviewModal';
import { getUpah, getUpahDetail, calculateUpah, createUpah, updateUpah, voidUpah, getLaborGroups, getWorkers, getGroupMembers, getReportHistoriIndividu, getReportKasbonOutstanding } from '../api/payroll';
import { getProjects } from '../api/project';
import { PAYROLL_STATUS } from '../api/enums';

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
  if (val === '' || val === null || val === undefined) return '';
  return new Intl.NumberFormat('id-ID').format(val);
};

const getClosestSaturday = () => {
  const d = new Date();
  const day = d.getDay();
  const diff = day === 0 ? -1 : 6 - day;
  d.setDate(d.getDate() + diff);
  return getLocalDateStr(d);
};

const getPrevSundayToSaturday = (saturdayDateStr) => {
  const sat = new Date(saturdayDateStr);
  const sun = new Date(sat);
  sun.setDate(sat.getDate() - 6);
  return {
    tgl_mulai: getLocalDateStr(sun),
    tgl_akhir: getLocalDateStr(sat)
  };
};

// ─── Design tokens ────────────────────────────────────────────────────────────
const inputBase = [
  'w-full px-2.5 py-1.5 rounded-md text-sm',
  'bg-[var(--color-card)] border border-[var(--color-border)]',
  'text-[var(--color-text)] placeholder:text-[var(--color-disabled)]',
  'focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] focus:border-[var(--color-primary)]',
  'transition-all duration-150',
].join(' ');

const inputErr = [
  'w-full px-2.5 py-1.5 rounded-md text-sm',
  'bg-[var(--color-red-light)] border border-[color-mix(in_srgb,var(--color-error)_55%,transparent)]',
  'text-[var(--color-error)] placeholder:text-[var(--color-error)]',
  'focus:outline-none focus:ring-2 focus:ring-[var(--color-error)]',
  'transition-all duration-150',
].join(' ');

const STATUS_COLORS = {
  POSTED: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  DRAFT:  'bg-[var(--color-amber-light)] text-[var(--color-warning)]',
  VOID:   'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
};

const emptyLine = () => ({ member_id: '', member_nama: '', hari_kerja: '', upah_harian_default: '', lembur_jam: '', upah_lembur_default: '', uang_makan_harian: '', uang_transport: '', uang_lain: '', pot_kasbon: '', pot_lain: '' });

const buildUpahPayload = (form, lines, status, noDokumen) => ({
  tanggal: form.tanggal,
  group_id: parseInt(form.group_id),
  cost_center: form.cost_center,
  tgl_mulai: form.tgl_mulai,
  tgl_akhir: form.tgl_akhir,
  keterangan: form.keterangan,
  tipe_upah: 'HARIAN',
  status,
  no_dokumen: noDokumen,
  payment_status: form.payment_status || 'Unpaid',
  journal_ref_posting_kode: form.journal_ref_posting_kode || null,
  journal_ref_payment_kode: form.journal_ref_payment_kode || null,
  anchor_1: form.anchor_1 || null,
  anchor_2: form.anchor_2 || null,
  lines: lines.map(l => ({
    member_id: parseInt(l.member_id),
    hari_kerja: parseFloat(l.hari_kerja || 0),
    upah_harian_default: parseFloat(l.upah_harian_default || 0),
    upah_pokok: 0,
    lembur_jam: parseFloat(l.lembur_jam || 0),
    upah_lembur_default: parseFloat(l.upah_lembur_default || 0),
    lembur: 0,
    uang_makan: 0,
    uang_makan_harian: parseFloat(l.uang_makan_harian || 0),
    uang_transport: parseFloat(l.uang_transport || 0),
    uang_lain: parseFloat(l.uang_lain || 0),
    pot_kasbon: parseFloat(l.pot_kasbon || 0),
    pot_lain: parseFloat(l.pot_lain || 0),
    pot_bpjs_kes: 0,
    pot_bpjs_tk: 0,
    pot_pph21: 0,
    uang_lain_ket: '',
    pot_lain_ket: '',
  })),
});


export default function UpahLapanganPage() {
  const { toast } = useToast();
  const [rows, setRows]         = useState([]);
  const [groups, setGroups]     = useState([]);
  const [projects, setProjects] = useState([]);
  const [workers, setWorkers]   = useState([]);
  const [loading, setLoading]   = useState(true);

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailData, setDetailData] = useState(null);
  const [slipPdfPreviewOpen, setSlipPdfPreviewOpen] = useState(false);

  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving]         = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [confirmSave, setConfirmSave] = useState(false);
  const [duplicateWarning, setDuplicateWarning] = useState(null);
  const [editMode, setEditMode]     = useState(false);
  const [editKode, setEditKode]     = useState(null);
  const [previewLines, setPreviewLines] = useState([]);
  const [previewing, setPreviewing] = useState(false);

  const [skippedSet, setSkippedSet] = useState(new Set());
  const [slipOpen, setSlipOpen]       = useState(false);
  const [slipLine, setSlipLine]       = useState(null);
  const [slipHistory, setSlipHistory] = useState([]);
  const [slipKasbon, setSlipKasbon]   = useState(null);
  const [loadingSlip, setLoadingSlip] = useState(false);
  const [kasbonModal, setKasbonModal] = useState({ isOpen: false, personType: 'WORKER', personKode: '', personNama: '' });

  const toggleSkip = useCallback((id) => {
    setSkippedSet(prev => {
      const next = new Set(prev);
      const isCurrentlySkipped = next.has(String(id));
      if (isCurrentlySkipped) {
        next.delete(String(id));
      } else {
        next.add(String(id));
      }
      return next;
    });
  }, []);

  const handleShowSlip = async (line) => {
    setSlipLine(line);
    setSlipOpen(true);
    setLoadingSlip(true);
    try {
      const w = workers.find(x => x.kode === line.worker_kode || x.nama === line.member_nama) || {};
      const wKode = line.worker_kode || w.kode;
      if (wKode) {
        const [resHist, resKsb] = await Promise.all([
          getReportHistoriIndividu({ employee_kode: wKode }).catch(() => []),
          getReportKasbonOutstanding().catch(() => [])
        ]);
        const historyData = Array.isArray(resHist) ? resHist : (resHist.data || []);
        const overlapHist = historyData.filter(h => 
          (h.tanggal >= form.tgl_mulai && h.tanggal <= form.tgl_akhir) && h.no_dokumen !== form.no_dokumen
        );
        setSlipHistory(overlapHist);

        const kasbonData = Array.isArray(resKsb) ? resKsb : (resKsb.data || []);
        // [OVERRIDE FROZEN SECTION — T-03 K-06]
        const ksbItem = kasbonData.find(k => (k.worker_kode || k.employee_kode) === wKode);
        setSlipKasbon(ksbItem || null);
      } else {
        setSlipHistory([]);
        setSlipKasbon(null);
      }
    } catch (e) {
      console.error('Gagal memuat histori slip:', e);
      setSlipHistory([]);
      setSlipKasbon(null);
    } finally {
      setLoadingSlip(false);
    }
  };

  const defaultSat = getClosestSaturday();
  const defaultPeriod = getPrevSundayToSaturday(defaultSat);

  const [form, setForm] = useState({
    tanggal: defaultSat, tgl_mulai: defaultPeriod.tgl_mulai, tgl_akhir: defaultPeriod.tgl_akhir,
    group_id: '', cost_center: '', keterangan: '',
    lines: [],
  });

  const load = useCallback(() => {
    Promise.all([getUpah(), getLaborGroups(), getProjects(), getWorkers()])
      .then(([ups, grps, projs, wrks]) => {
        const processedRows = (Array.isArray(ups) ? ups : (ups.data || [])).map(r => {
           let totalTakeHomeRupiah = 0;
           (r.lines || []).forEach(l => {
              const gross = (parseFloat(l.upah_pokok || 0) + parseFloat(l.lembur || 0) + parseFloat(l.uang_makan || 0) + parseFloat(l.uang_transport || 0) + parseFloat(l.uang_lain || 0));
              const deds = (parseFloat(l.pot_kasbon || 0) + parseFloat(l.pot_lain || 0) + parseFloat(l.pot_bpjs_kes || 0) + parseFloat(l.pot_bpjs_tk || 0) + parseFloat(l.pot_pph21 || 0));
              totalTakeHomeRupiah += (gross - deds);
           });
           return { ...r, total_take_home: totalTakeHomeRupiah };
        });
        setRows(processedRows);
        setGroups(Array.isArray(grps) ? grps : (grps.data || []));
        setProjects(Array.isArray(projs) ? projs : (projs.data || []));
        setWorkers(Array.isArray(wrks) ? wrks : (wrks.data || []));
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [toast]);

  useEffect(() => { load(); }, [load]);

  const openDetail = async (row) => {
    try {
      const data = await getUpahDetail(row.kode);
      if (row.status === 'Draft' || row.status === PAYROLL_STATUS.DRAFT) {
        // Dynamic Master-Hydration
        const existingMap = new Map((data.lines || []).map(l => [String(l.member_id), l]));
        const newSkippedSet = new Set();
        let hydratedLines = [];

        const g = groups.find(x => String(x.id) === String(data.group_id));
        if (g && g.kode) {
          const res = await getGroupMembers(g.kode);
          const members = Array.isArray(res) ? res : (res.data || []);
          hydratedLines = members.map(m => {
            const idStr = String(m.id);
            const w = workers.find(x => x.kode === m.worker_kode) || {};
            if (existingMap.has(idStr)) {
              const l = existingMap.get(idStr);
              
              // RECONSTRUCT values from draft DB if possible
              // Because upah_lines schema only stores total 'uang_makan', not the 'uang_makan_harian' rate
              let draftUangMakanHarian = w.uang_makan_harian || 0;
              const savedUangMakanTotal = parseFloat(l.uang_makan || 0);
              const savedHariKerja = parseFloat(l.hari_kerja || 0);
              
              if (savedHariKerja > 0 && l.uang_makan !== undefined) {
                 draftUangMakanHarian = savedUangMakanTotal / savedHariKerja;
              }

              return {
                member_id: m.id,
                member_nama: l.nama || m.nama || w.nama || `Member ${m.id}`,
                worker_kode: m.worker_kode || w.kode,
                hari_kerja: l.hari_kerja || 0,
                
                // Priority: what the DB saved > what the worker default is. 
                // If the user typed '0', the DB saves '0'. We must respect it.
                upah_harian_default: (l.upah_harian_default !== undefined && l.upah_harian_default !== null) ? l.upah_harian_default : (w.upah_harian || 0),
                upah_harian_master: w.upah_harian || 0,
                
                lembur_jam: l.lembur_jam || 0,
                upah_lembur_default: (l.upah_lembur_default !== undefined && l.upah_lembur_default !== null) ? l.upah_lembur_default : (w.upah_lembur_jam || 0),
                upah_lembur_master: w.upah_lembur_jam || 0,
                
                uang_makan_harian: draftUangMakanHarian,
                uang_makan_master: w.uang_makan_harian || 0,
                
                uang_transport: l.uang_transport || 0,
                uang_lain: l.uang_lain || 0,
                uang_lain_ket: l.uang_lain_ket || '',
                pot_kasbon: l.pot_kasbon || 0,
                pot_lain: l.pot_lain || 0,
                pot_lain_ket: l.pot_lain_ket || ''
              };
            } else {
              newSkippedSet.add(idStr);
              return {
                member_id: m.id,
                member_nama: m.nama || w.nama || `Member ${m.id}`,
                worker_kode: m.worker_kode || w.kode,
                hari_kerja: 0,
                upah_harian_default: w.upah_harian || 0,
                upah_harian_master: w.upah_harian || 0,
                lembur_jam: 0,
                upah_lembur_default: w.upah_lembur_jam || 0,
                upah_lembur_master: w.upah_lembur_jam || 0,
                uang_makan_harian: w.uang_makan_harian || 0,
                uang_makan_master: w.uang_makan_harian || 0,
                uang_transport: 0,
                uang_lain: 0,
                pot_kasbon: 0,
                pot_lain: 0
              };
            }
          });
          // Preserve draft lines for workers no longer in current group
          const memberIdSet = new Set(members.map(m => String(m.id)));
          for (const [idStr, l] of existingMap) {
            if (!memberIdSet.has(idStr)) {
              const ow = workers.find(x => x.kode === l.worker_kode) || {};
              hydratedLines.push({
                member_id: parseInt(idStr),
                member_nama: l.nama || ow.nama || `Ex-Member ${idStr}`,
                worker_kode: l.worker_kode || ow.kode,
                hari_kerja: l.hari_kerja || 0,
                upah_harian_default: l.upah_harian_default !== undefined && l.upah_harian_default !== null ? l.upah_harian_default : (ow.upah_harian || 0),
                upah_harian_master: ow.upah_harian || 0,
                lembur_jam: l.lembur_jam || 0,
                upah_lembur_default: l.upah_lembur_default !== undefined && l.upah_lembur_default !== null ? l.upah_lembur_default : (ow.upah_lembur_jam || 0),
                upah_lembur_master: ow.upah_lembur_jam || 0,
                uang_makan_harian: l.uang_makan_harian !== undefined && l.uang_makan_harian !== null ? l.uang_makan_harian : (ow.uang_makan_harian || 0),
                uang_makan_master: ow.uang_makan_harian || 0,
                uang_transport: l.uang_transport || 0,
                uang_lain: l.uang_lain || 0,
                pot_kasbon: l.pot_kasbon || 0,
                pot_lain: l.pot_lain || 0
              });
            }
          }
        } else {
          hydratedLines = (data.lines || []).map(l => {
             const w = workers.find(x => x.kode === l.worker_kode) || {};
             return {
               member_id: l.member_id,
               member_nama: l.nama || `Member ${l.member_id}`,
               worker_kode: l.worker_kode || w.kode,
               hari_kerja: l.hari_kerja || 0,
               upah_harian_default: l.upah_harian_default !== undefined && l.upah_harian_default !== null ? l.upah_harian_default : (w.upah_harian || 0),
               upah_harian_master: w.upah_harian || 0,
               lembur_jam: l.lembur_jam || 0,
               upah_lembur_default: l.upah_lembur_default !== undefined && l.upah_lembur_default !== null ? l.upah_lembur_default : (w.upah_lembur_jam || 0),
               upah_lembur_master: w.upah_lembur_jam || 0,
               uang_makan_harian: l.uang_makan_harian !== undefined && l.uang_makan_harian !== null ? l.uang_makan_harian : (w.uang_makan_harian || 0),
               uang_makan_master: w.uang_makan_harian || 0,
               uang_transport: l.uang_transport || 0,
               uang_lain: l.uang_lain || 0,
               pot_kasbon: l.pot_kasbon || 0,
               pot_lain: l.pot_lain || 0
             };
          });
        }

        setSkippedSet(newSkippedSet);
        setForm({
          tanggal: data.tanggal,
          tgl_mulai: data.tgl_mulai,
          tgl_akhir: data.tgl_akhir,
          group_id: String(data.group_id),
          cost_center: data.cost_center,
          keterangan: data.keterangan || '',
          payment_status: data.payment_status || 'Unpaid',
          journal_ref_posting_kode: data.journal_ref_posting_kode || null,
          journal_ref_payment_kode: data.journal_ref_payment_kode || null,
          anchor_1: data.anchor_1 || null,
          anchor_2: data.anchor_2 || null,
          lines: hydratedLines
        });
        setEditMode(true);
        setEditKode(row.kode);
        setCreateOpen(true);
      } else {
        let totalTakeHomeRupiah = 0;
        (data.lines || []).forEach(l => {
           const gross = (parseFloat(l.upah_pokok || 0) + parseFloat(l.lembur || 0) + parseFloat(l.uang_makan || 0) + parseFloat(l.uang_transport || 0) + parseFloat(l.uang_lain || 0));
           const deds = (parseFloat(l.pot_kasbon || 0) + parseFloat(l.pot_lain || 0) + parseFloat(l.pot_bpjs_kes || 0) + parseFloat(l.pot_bpjs_tk || 0) + parseFloat(l.pot_pph21 || 0));
           totalTakeHomeRupiah += (gross - deds);
        });
        setDetailData({ ...row, ...data, total_take_home: totalTakeHomeRupiah });
        setDetailOpen(true);
      }
    } catch (e) {
      toast(e?.message || 'Gagal memuat detail', 'error');
    }
  };

  const handleGroupChange = async (e) => {
    const gid = e.target.value;
    setForm(p => ({ ...p, group_id: gid }));
    if (!gid) {
      setSkippedSet(new Set());
      setForm(p => ({ ...p, lines: [] }));
      return;
    }
    const g = groups.find(x => String(x.id) === gid);
    if (g && g.kode) {
      try {
        const res = await getGroupMembers(g.kode);
        const members = Array.isArray(res) ? res : (res.data || []);
        
        const newLines = members.map((m) => {
          const w = workers.find(x => x.kode === m.worker_kode) || {};
          return {
            ...emptyLine(),
            member_id: m.id,
            member_nama: m.nama || w.nama || `Member ${m.id}`,
            worker_kode: m.worker_kode || w.kode,
            upah_harian_default: w.upah_harian || 0,
            upah_harian_master: w.upah_harian || 0,
            upah_lembur_default: w.upah_lembur_jam || 0,
            upah_lembur_master: w.upah_lembur_jam || 0,
            uang_makan_harian: w.uang_makan_harian || 0,
            uang_makan_master: w.uang_makan_harian || 0,
          };
        });
        setSkippedSet(new Set());
        setForm(p => ({ ...p, lines: newLines }));
      } catch {
        toast('Gagal mengambil daftar pekerja grup', 'error');
      }
    }
  };

  const setLine = (idx, field, val) => {
    setForm((prev) => {
      const newLines = [...prev.lines];
      newLines[idx] = { ...newLines[idx], [field]: val };
      return { ...prev, lines: newLines };
    });
  };

  const clearAllLines = () => {
    setForm(p => ({
      ...p,
      lines: p.lines.map(l => ({ ...l, hari_kerja: '', lembur_jam: '', uang_lain: '', pot_lain: '' }))
    }));
    setConfirmClear(false);
    triggerCalc();
  };

  const calcNetPay = (l) => {
    if (!l) return 0;
    
    const hk = parseFloat(l.hari_kerja || 0);
    const uh = parseFloat(l.upah_harian_default || 0);
    const lj = parseFloat(l.lembur_jam || 0);
    const ul = parseFloat(l.upah_lembur_default || 0);
    const makan = hk * parseFloat(l.uang_makan_harian || 0);
    const main = hk * uh;
    const lembur = lj * ul;
    const allow = parseFloat(l.uang_transport || 0) + parseFloat(l.uang_lain || 0);
    const gross = main + lembur + makan + allow;
    const deds = parseFloat(l.pot_kasbon || 0) + parseFloat(l.pot_lain || 0);

    const preview = previewLines.find(p => String(p.member_id) === String(l.member_id));
    // Gunakan preview backend HANYA jika input di layar sudah sinkron dengan yang ada di preview
    if (preview && 
        parseFloat(preview.upah_harian_default || 0) === uh &&
        parseFloat(preview.hari_kerja || 0) === hk &&
        parseFloat(preview.lembur_jam || 0) === lj &&
        parseFloat(preview.upah_lembur_default || 0) === ul) {
      return parseFloat(preview.take_home_pay || 0);
    }

    // Fallback: visual feedback instan (belum dipotong pajak) saat user mengetik tapi belum onBlur
    return gross - deds;
  };

  const activeLines = useMemo(() => form.lines.filter(l =>
    !skippedSet.has(String(l.member_id)) && (
      parseFloat(l.hari_kerja || 0) > 0 ||
      parseFloat(l.lembur_jam || 0) > 0 ||
      parseFloat(l.uang_transport || 0) > 0 ||
      parseFloat(l.uang_lain || 0) > 0 ||
      parseFloat(l.pot_kasbon || 0) > 0 ||
      parseFloat(l.pot_lain || 0) > 0
    )
  ), [form.lines, skippedSet]);
  
  const totalHari = activeLines.reduce((acc, l) => acc + parseFloat(l.hari_kerja || 0), 0);
  const totalLembur = activeLines.reduce((acc, l) => acc + parseFloat(l.lembur_jam || 0), 0);
  const totalTakeHome = activeLines.reduce((acc, l) => acc + calcNetPay(l), 0);
  
  const isPeriodInvalid = form.tgl_akhir < form.tgl_mulai;
  const isTooManyDays = (hk) => parseFloat(hk || 0) > 7;

  const previewPayload = useMemo(
    () => buildUpahPayload(form, activeLines, 'Draft', editMode ? editKode : undefined),
    [form, activeLines, editMode, editKode],
  );

  const payloadRef = useRef(previewPayload);
  useEffect(() => {
    payloadRef.current = previewPayload;
  }, [previewPayload]);

  const [calcTrigger, setCalcTrigger] = useState(0);
  const triggerCalc = useCallback(() => setCalcTrigger(c => c + 1), []);

  useEffect(() => {
    if (!form.group_id || !form.cost_center || payloadRef.current.lines.length === 0 || isPeriodInvalid) {
      return undefined;
    }

    let cancelled = false;
    const fetchCalc = async () => {
      setPreviewing(true);
      try {
        const response = await calculateUpah(payloadRef.current);
        if (!cancelled) {
          const data = response?.data || response;
          setPreviewLines(data?.lines || []);
        }
      } catch {
        if (!cancelled) setPreviewLines([]);
      } finally {
        if (!cancelled) setPreviewing(false);
      }
    };
    
    fetchCalc();

    return () => {
      cancelled = true;
    };
  }, [calcTrigger, form.group_id, form.cost_center, isPeriodInvalid, skippedSet]);

  const handleSave = async (status = 'Posted', bypassDuplicate = false) => {
    if (!form.group_id || !form.cost_center) {
      toast('Grup Pekerja dan Proyek wajib diisi', 'error'); return;
    }
    if (isPeriodInvalid) {
      toast('Periode mulai tidak boleh melebihi tanggal selesai', 'error'); return;
    }
    if (activeLines.length === 0) {
      if (editMode) {
        if (window.confirm("Anda telah menghapus (skip) atau mengosongkan semua baris.\n\nSistem akan merubah status dokumen ini menjadi VOID agar nomor urut dokumen tetap terjaga (tidak lompat).\n\nLanjutkan pembatalan Draft ini?")) {
          setSaving(true);
          try {
            await voidUpah(editKode);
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
        toast('Tidak ada pekerja yang diisi (nilai > 0).', 'error'); 
        return;
      }
    }

    // Trigger Peringatan Dokumen Serupa / Duplikat (Soft Warning)
    if (!bypassDuplicate && status !== 'ConfirmedSave') {
      const curTotal = Math.round(Number(totalTakeHome || 0));
      const duplicateMatch = rows.find(r => {
        if ((r.status || '').toLowerCase() === 'void') return false;
        if (editMode && (r.kode === editKode || r.no_dokumen === editKode)) return false;
        const sameGroup = String(r.group_id) === String(form.group_id);
        const periodOverlap = form.tgl_mulai <= r.tgl_akhir && form.tgl_akhir >= r.tgl_mulai;
        const docTotal = Math.round(Number(r.total_take_home || 0));
        const sameAmount = Math.abs(docTotal - curTotal) <= 1 && curTotal > 0;
        return sameGroup && periodOverlap && sameAmount;
      });

      if (duplicateMatch) {
        setDuplicateWarning({ doc: duplicateMatch, targetStatus: status });
        return;
      }
    }

    const hasWarning = activeLines.some(l => {
      const hk = parseFloat(l.hari_kerja || 0);
      const lj = parseFloat(l.lembur_jam || 0);
      const allow = parseFloat(l.uang_transport || 0) + parseFloat(l.uang_lain || 0);
      return (hk <= 0 && lj <= 0 && allow > 0);
    });

    if (status !== 'ConfirmedSave' && hasWarning) {
      setConfirmSave(true);
      return;
    }

    // Uji 1: Blokir jika THP per pekerja negatif
    const negativeNet = activeLines.filter(l => {
      const hk = parseFloat(l.hari_kerja || 0);
      const uh = parseFloat(l.upah_harian_default || 0);
      const lj = parseFloat(l.lembur_jam || 0);
      const ul = parseFloat(l.upah_lembur_default || 0);
      const makan = hk * parseFloat(l.uang_makan_harian || 0);
      const gross = (hk * uh) + (lj * ul) + makan + parseFloat(l.uang_transport || 0) + parseFloat(l.uang_lain || 0);
      const deds = parseFloat(l.pot_kasbon || 0) + parseFloat(l.pot_lain || 0);
      return (gross - deds) < 0;
    });
    if (negativeNet.length > 0) {
      const names = negativeNet.map(l => l.member_nama).join(', ');
      toast(`Upah bersih (THP) tidak boleh bernilai negatif: ${names}`, 'error');
      return;
    }

    const finalStatus = status === 'ConfirmedSave' ? 'Posted' : status;

    setSaving(true);
    try {
      const payload = buildUpahPayload(form, activeLines, finalStatus, editMode ? editKode : undefined);
      const previewResponse = await calculateUpah({ ...payload, status: 'Draft' });
      const previewData = previewResponse?.data || previewResponse;
      setPreviewLines(previewData?.lines || []);

      // Guard: blokir jika THP negatif setelah potongan statutory (BPJS/PPh21)
      const negativePreview = (previewData?.lines || []).filter(pl => parseFloat(pl.take_home_pay || 0) < 0);
      if (negativePreview.length > 0) {
        const negNames = negativePreview.map(pl => pl.member_nama || `Member ${pl.member_id}`).join(', ');
        toast(`Upah bersih (THP) negatif setelah potongan pajak & BPJS: ${negNames}`, 'error');
        return;
      }
      
      if (editMode) {
        await updateUpah(editKode, payload);
      } else {
        await createUpah(payload);
      }
      
      toast(`Upah berhasil ${status === 'Draft' ? 'disimpan sebagai Draft' : 'diposting'}`, 'success');
      setCreateOpen(false);
      load();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleVoid = async (kode) => {
    if (!window.confirm(`Yakin ingin membatalkan dokumen upah ${kode}?\n\nJika dokumen berstatus Posted, sistem akan membuat jurnal pembalik (reversal) secara otomatis.`)) {
      return;
    }
    setSaving(true);
    try {
      await voidUpah(kode);
      toast(`Dokumen ${kode} berhasil dibatalkan (VOID)`, 'success');
      if (detailOpen) {
        setDetailOpen(false);
        setDetailData(null);
      }
      load();
    } catch (e) {
      toast(e?.message || 'Gagal membatalkan dokumen', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDateChange = (e) => {
    const newSat = e.target.value;
    setForm(p => ({ ...p, tanggal: newSat }));
  };

  const columns = [
    { key: 'tanggal', label: 'Tanggal', width: '110px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(v)}</span> },
    { key: 'kode', label: 'No Dokumen', width: '150px', render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-primary)]">{v}</span> },
    { key: 'group_nama', label: 'Penerima Grup', render: (v, row) => <span className="font-medium">{v || `Grup [${row.group_id}]`}</span> },
    { key: 'cost_center', label: 'Proyek', width: '120px' },
    { key: 'total_take_home', label: 'Total Bayar', width: '140px', render: (v) => <span className="font-mono-num font-bold text-[var(--color-green-dark)]">{formatRp(v)}</span> },
    { key: 'status', label: 'Status', width: '100px', render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] tracking-wider uppercase font-bold shadow-sm ${STATUS_COLORS[v] || ''}`}>{v}</span> },
    {
      key: '_actions', label: '', width: '180px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end">
          <Button size="sm" variant="ghost" onClick={() => openDetail(row)}>
            {row.status === PAYROLL_STATUS.DRAFT ? 'Edit Draft' : 'Detail'}
          </Button>
          {row.status !== 'Void' && row.status !== PAYROLL_STATUS.VOID && (
            <Button size="sm" variant="danger" onClick={() => handleVoid(row.kode)} disabled={saving}>
              Void
            </Button>
          )}
        </div>
      ),
    },
  ];

  const workerProgress = form.lines.length > 0
    ? Math.round((activeLines.length / form.lines.length) * 100)
    : 0;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-black tracking-tight text-[var(--color-text)]">Upah Lapangan</h2>
          <p className="text-sm text-[var(--color-muted)] mt-1 font-medium">Sistem Pencatatan Pembayaran Mandor & Tukang (PAY-04)</p>
        </div>
        <Button onClick={() => {
          const sat = getClosestSaturday();
          const period = getPrevSundayToSaturday(sat);
          setSkippedSet(new Set());
          setForm({
            tanggal: sat, tgl_mulai: period.tgl_mulai, tgl_akhir: period.tgl_akhir,
            group_id: '', cost_center: '', keterangan: '',
            lines: [],
          });
          setEditMode(false);
          setEditKode(null);
          setCreateOpen(true);
        }} className="shadow-md hover:shadow-lg transition-shadow">
          <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4"/></svg>
          Catat Upah
        </Button>
      </div>

      <Card padding="none" className="overflow-hidden border border-[var(--color-border)] shadow-sm">
        <div className="p-1 overflow-x-auto custom-scrollbar">
          <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada data pembayaran upah." />
        </div>
      </Card>

      {/* ── Detail Modal ──────────────────────────────────────────────────── */}
      <Modal isOpen={detailOpen} onClose={() => { setDetailOpen(false); setDetailData(null); }} title={`Detail Dokumen Upah`} size="full" fullHeight closeOnBackdrop={false} closeOnEscape={false}>
        {detailData ? (
          <>
            {/* ── TAMPILAN LAYAR (Disembunyikan saat print) ────────────────── */}
            <div className="flex flex-col h-full min-h-0 bg-[var(--color-bg)] print:hidden">
              <div className="flex-1 flex flex-col min-h-0 p-4 md:p-6 space-y-6 overflow-y-auto custom-scrollbar">
                
                <div className="flex justify-end gap-2">
                  {detailData.status !== 'Void' && detailData.status !== PAYROLL_STATUS.VOID && (
                    <Button onClick={() => handleVoid(detailData.kode)} className="shadow-sm border border-[var(--color-border)] print:hidden" variant="danger" disabled={saving}>
                      Batalkan Dokumen (VOID)
                    </Button>
                  )}
                  <Button onClick={() => window.print()} className="shadow-sm border border-[var(--color-border)] print:hidden" variant="secondary">
                    <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" /></svg>
                    Print Layar (Rekap)
                  </Button>
                  <Button
                    onClick={() => setSlipPdfPreviewOpen(true)}
                    disabled={!detailData?.kode}
                    className="shadow-sm border border-[var(--color-border)] print:hidden bg-[var(--color-error)] hover:bg-[var(--color-error)] text-white"
                    variant="primary"
                  >
                    <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
                    Pratinjau &amp; Cetak Slip (PDF)
                  </Button>
                </div>

                {/* HERO CARD */}
                <div className="relative overflow-hidden bg-gradient-to-br from-[var(--color-bg-hover)] to-[var(--color-bg)] rounded-xl border border-[var(--color-border)] shadow-sm">
                  <div className="absolute top-0 right-0 p-4 opacity-10">
                    <svg className="w-24 h-24" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.31-8.86c-1.77-.45-2.34-.94-2.34-1.67 0-.84.79-1.43 2.1-1.43 1.38 0 1.9.66 1.94 1.64h1.71c-.05-1.34-.87-2.57-2.49-2.97V5H10.9v1.69c-1.51.32-2.72 1.3-2.72 2.81 0 1.79 1.49 2.69 3.66 3.21 1.95.46 2.34 1.15 2.34 1.87 0 .53-.39 1.64-2.25 1.64-1.74 0-2.1-.96-2.17-1.92H8c.11 1.76 1.25 3.03 2.9 3.44V20h2.4v-1.7c1.71-.34 2.85-1.47 2.85-3.08 0-1.87-1.53-2.65-3.84-3.23z"/></svg>
                  </div>
                  <div className="p-6 relative z-10 flex flex-col md:flex-row justify-between gap-6">
                    <div className="space-y-4 flex-1">
                      <div className="flex items-center gap-3">
                        <span className={`px-2.5 py-1 rounded-md text-[11px] font-black tracking-widest uppercase text-[var(--color-bg)] ${detailData.status === PAYROLL_STATUS.DRAFT ? 'bg-[var(--color-muted)]' : 'bg-[var(--color-text)]'}`}>
                          {detailData.status}
                        </span>
                        <span className="font-mono-num font-bold text-[var(--color-primary)] text-lg tracking-tight">
                          {detailData.kode}
                        </span>
                      </div>
                      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
                        <div>
                          <p className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wide mb-0.5 print:text-[var(--color-muted)]">Tanggal Proses</p>
                          <p className="font-medium text-[var(--color-text)] print:text-[var(--color-text)]">{formatDate(detailData.tanggal)}</p>
                        </div>
                        <div>
                          <p className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wide mb-0.5 print:text-[var(--color-muted)]">Periode Kerja</p>
                          <p className="font-medium text-[var(--color-text)] print:text-[var(--color-text)]">{formatDate(detailData.tgl_mulai)} - {formatDate(detailData.tgl_akhir)}</p>
                        </div>
                        <div>
                          <p className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wide mb-0.5 print:text-[var(--color-muted)]">Grup Pekerja</p>
                          <p className="font-medium text-[var(--color-text)] print:text-[var(--color-text)]">{detailData.group_nama || `Grup [${detailData.group_id}]`}</p>
                        </div>
                        <div>
                          <p className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wide mb-0.5 print:text-[var(--color-muted)]">Proyek</p>
                          <p className="font-medium text-[var(--color-text)] print:text-[var(--color-text)]">{detailData.cost_center}</p>
                        </div>
                        <div>
                          <p className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wide mb-0.5 print:text-[var(--color-muted)]">Keterangan</p>
                          <p className="font-medium text-[var(--color-text)] truncate print:text-[var(--color-text)]" title={detailData.keterangan || '-'}>{detailData.keterangan || '-'}</p>
                        </div>
                      </div>
                    </div>
                    <div className="md:text-right pt-4 md:pt-0 border-t md:border-t-0 md:border-l border-[var(--color-border)] md:pl-6 flex-shrink-0 flex flex-col justify-end">
                      <p className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wide mb-1">Total Upah Bersih</p>
                      <p className="font-mono-num font-black text-3xl text-[var(--color-green-dark)] leading-none">{formatRp(detailData.total_take_home)}</p>
                    </div>
                  </div>
                </div>
                
                {/* TABEL PEKERJA */}
                <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl overflow-hidden shadow-sm flex flex-col flex-1 min-h-0">
                  <div className="px-4 py-3 border-b border-[var(--color-border)] bg-[var(--color-bg)] flex justify-between items-center">
                    <span className="text-sm font-semibold text-[var(--color-text)]">Rincian Per Pekerja</span>
                    <span className="text-xs font-medium text-[var(--color-muted)] bg-[var(--color-bg-hover)] px-2.5 py-1 rounded-md border border-[var(--color-border)]">
                      Total {(detailData.lines || []).length} Pekerja
                    </span>
                  </div>
                  <div className="overflow-x-auto custom-scrollbar flex-1 min-h-0">
                    <table className="w-full text-[13px]" style={{ minWidth: '1300px' }}>
                      <thead className="bg-[var(--color-bg-hover)] text-[var(--color-muted)] text-[11px] font-bold uppercase tracking-wider sticky top-0 z-10 shadow-sm">
                        <tr>
                          <th className="px-3 py-3 text-center border-b border-[var(--color-border)] w-[50px]">Slip</th>
                          <th className="px-4 py-3 text-left border-b border-[var(--color-border)] min-w-[150px]">Nama Pekerja</th>
                          <th className="px-3 py-3 text-right border-b border-[var(--color-border)] w-[60px]">Hari</th>
                          <th className="px-3 py-3 text-right border-b border-[var(--color-border)]">Upah Pokok</th>
                          <th className="px-3 py-3 text-right border-b border-[var(--color-border)]">Lembur</th>
                          <th className="px-3 py-3 text-right border-b border-[var(--color-border)]">U. Makan</th>
                          <th className="px-3 py-3 text-right border-b border-[var(--color-border)]">U. Trans</th>
                          <th className="px-3 py-3 text-right border-b border-[var(--color-border)]">Tunj. Lain</th>
                          <th className="px-4 py-3 text-right border-b border-[var(--color-border)] bg-[color-mix(in_srgb,var(--color-blue-light)_30%,transparent)] dark:bg-blue-900/10">Gross Pay</th>
                          <th className="px-4 py-3 text-right border-b border-[var(--color-border)] text-[color-mix(in_srgb,var(--color-error)_70%,transparent)] dark:text-red-400/70">Potongan</th>
                          <th className="px-4 py-3 text-right border-b border-[var(--color-border)] bg-[color-mix(in_srgb,var(--color-green-light)_50%,transparent)] dark:bg-green-900/10">Take Home</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--color-border)]">
                        {(detailData.lines || []).map((l, i) => {
                          const hk = parseFloat(l.hari_kerja || 0);
                          const lembur = parseFloat(l.lembur || 0);
                          const upah_pokok = parseFloat(l.upah_pokok || 0);
                          const uang_makan = parseFloat(l.uang_makan || 0);
                          const uang_transport = parseFloat(l.uang_transport || 0);
                          const uang_lain = parseFloat(l.uang_lain || 0);
                          const pot_kasbon = parseFloat(l.pot_kasbon || 0);
                          const pot_lain = parseFloat(l.pot_lain || 0);
                          const pot_bpjs_kes = parseFloat(l.pot_bpjs_kes || 0);
                          const pot_bpjs_tk = parseFloat(l.pot_bpjs_tk || 0);
                          const pot_pph21 = parseFloat(l.pot_pph21 || 0);
                          
                          const gross = upah_pokok + lembur + uang_makan + uang_transport + uang_lain;
                          const deds = pot_kasbon + pot_lain + pot_bpjs_kes + pot_bpjs_tk + pot_pph21;
                          const net = gross - deds;
                          
                          const isZero = (net === 0 && hk === 0);
    
                          return (
                            <tr key={i} className={`group transition-colors duration-150 ${isZero ? 'bg-[var(--color-bg)] opacity-60' : 'hover:bg-[var(--color-bg-hover)]'}`}>
                              <td className="px-2 py-2 text-center">
                                <button
                                  type="button"
                                  onClick={() => handleShowSlip({...l, member_nama: l.nama || `Member [${l.member_id}]`})}
                                  className="w-7 h-7 rounded inline-flex items-center justify-center text-[var(--color-info)] hover:bg-[var(--color-blue-light)] dark:text-blue-400 dark:hover:bg-blue-900/50 transition-colors bg-[var(--color-blue-light)] dark:bg-blue-900/20"
                                  title="Lihat Slip Pekerja"
                                >
                                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
                                </button>
                              </td>
                              <td className={`px-4 py-3 font-medium ${isZero ? 'text-[var(--color-muted)]' : 'text-[var(--color-text)]'}`}>{l.nama || `Member [${l.member_id}]`}</td>
                              <td className="px-3 py-3 text-right font-mono-num text-[var(--color-muted)]">{hk}</td>
                              <td className="px-3 py-3 text-right font-mono-num text-[var(--color-text)]">{upah_pokok > 0 ? formatRp(upah_pokok) : '–'}</td>
                              <td className="px-3 py-3 text-right font-mono-num text-[var(--color-text)]">{lembur > 0 ? formatRp(lembur) : '–'}</td>
                              <td className="px-3 py-3 text-right font-mono-num text-[var(--color-success)]">{uang_makan > 0 ? formatRp(uang_makan) : '–'}</td>
                              <td className="px-3 py-3 text-right font-mono-num text-[var(--color-success)]">{uang_transport > 0 ? formatRp(uang_transport) : '–'}</td>
                              <td className="px-3 py-3 text-right font-mono-num text-[var(--color-success)]">{uang_lain > 0 ? formatRp(uang_lain) : '–'}</td>
                              <td className="px-4 py-3 text-right font-mono-num font-semibold text-[var(--color-text)] bg-[color-mix(in_srgb,var(--color-blue-light)_10%,transparent)] dark:bg-blue-900/5">{formatRp(gross)}</td>
                              <td className="px-4 py-3 text-right font-mono-num text-[color-mix(in_srgb,var(--color-error)_80%,transparent)] dark:text-red-400/80" title={`PPh 21: ${formatRp(pot_pph21)}, BPJS: ${formatRp(pot_bpjs_kes + pot_bpjs_tk)}, Kasbon: ${formatRp(pot_kasbon)}, Lainnya: ${formatRp(pot_lain)}`}>{deds > 0 ? `-${formatRp(deds)}` : '–'}</td>
                              <td className={`px-4 py-3 text-right font-mono-num font-black bg-[color-mix(in_srgb,var(--color-green-light)_30%,transparent)] dark:bg-green-900/10 ${net > 0 ? 'text-[var(--color-green-dark)]' : 'text-[var(--color-muted)]'}`}>{formatRp(net)}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>

            {/* ── TAMPILAN CETAK (ERP STRICT FORMAT) ───────────────────────── */}
            <div id="print-recap-container" className="hidden print:block bg-[var(--color-card)] text-[var(--color-text)] w-full">
              <style>{`
                @media print {
                  @page { size: landscape; margin: 10mm; }
                  
                  /* 1. Lenyapkan sama sekali aplikasi utama agar tidak meninggalkan jejak tinggi (blank pages) */
                  #root { display: none !important; }
                  
                  /* 2. Sembunyikan semua sisa UI */
                  body * { visibility: hidden; }
                  
                  /* 3. Tampilkan hanya komponen cetak */
                  #print-recap-container, #print-recap-container * {
                    visibility: visible;
                  }
                  
                  /* 4. Letakkan komponen cetak di pojok kertas */
                  #print-recap-container {
                    position: absolute;
                    left: 0;
                    top: 0;
                    width: 100%;
                    background: white !important;
                    margin: 0 !important;
                    padding: 0 !important;
                  }
                  
                  /* 5. Bongkar kurungan Modal agar komponen cetak bisa mengalir bebas (paginate) */
                  .fixed, .absolute, .overflow-hidden, .overflow-y-auto, .custom-scrollbar { 
                    position: static !important; 
                    overflow: visible !important; 
                    height: auto !important; 
                    max-height: none !important; 
                  }
                  
                  /* 6. Hapus efek visual modal */
                  .bg-black\\/50 { background: transparent !important; }
                  .shadow-\\[var\\(--shadow-lg\\)\\] { box-shadow: none !important; }
                  .rounded-xl { border-radius: 0 !important; border: none !important; }
                  
                  body { background: white !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
                }
              `}</style>
              
              <div className="border-b-2 border-[var(--color-text)] pb-4 mb-4 flex justify-between items-end">
                <div>
                  <h1 className="text-xl font-bold uppercase tracking-widest mb-1">REKAP UPAH PEKERJA LAPANGAN</h1>
                  <p className="text-sm font-semibold text-[var(--color-text)]">Kode Dokumen: {detailData.kode}</p>
                </div>
                <div className="text-right text-sm">
                  <p className="font-semibold text-[var(--color-text)]">Tanggal Proses: {formatDate(detailData.tanggal)}</p>
                  <p className="font-semibold text-[var(--color-text)]">Dicetak: {new Date().toLocaleDateString('id-ID', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-8 mb-4 text-xs">
                <div>
                  <table className="w-full">
                    <tbody>
                      <tr><td className="w-32 py-1 font-semibold text-[var(--color-muted)]">Grup Pekerja</td><td className="font-bold">: {detailData.group_nama || `Grup [${detailData.group_id}]`}</td></tr>
                      <tr><td className="w-32 py-1 font-semibold text-[var(--color-muted)]">Proyek / Cost Center</td><td className="font-bold">: {detailData.cost_center}</td></tr>
                      <tr><td className="w-32 py-1 font-semibold text-[var(--color-muted)]">Periode Kerja</td><td className="font-bold">: {formatDate(detailData.tgl_mulai)} - {formatDate(detailData.tgl_akhir)}</td></tr>
                      <tr><td className="w-32 py-1 font-semibold text-[var(--color-muted)]">Keterangan</td><td className="font-bold">: {detailData.keterangan || '-'}</td></tr>
                    </tbody>
                  </table>
                </div>
                <div>
                  <table className="w-full">
                    <tbody>
                      <tr><td className="w-32 py-1 font-semibold text-[var(--color-muted)]">Total Pekerja</td><td className="font-bold">: {(detailData.lines || []).length} Orang</td></tr>
                      <tr><td className="w-32 py-1 font-semibold text-[var(--color-muted)]">Status Dokumen</td><td className="font-bold">: {detailData.status}</td></tr>
                      <tr><td className="w-32 py-1 font-semibold text-[var(--color-muted)]">Total Upah Bersih</td><td className="font-bold text-base">: {formatRp(detailData.total_take_home)}</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>

              <table className="w-full text-[10px] border-collapse border border-[var(--color-text)] mb-8" style={{ pageBreakInside: 'auto' }}>
                <thead className="bg-[var(--color-bg-hover)]">
                  <tr style={{ pageBreakInside: 'avoid', pageBreakAfter: 'auto' }}>
                    <th className="border border-[var(--color-text)] p-2 text-center w-8">No</th>
                    <th className="border border-[var(--color-text)] p-2 text-left">Nama Pekerja</th>
                    <th className="border border-[var(--color-text)] p-2 text-center">Hari</th>
                    <th className="border border-[var(--color-text)] p-2 text-right">Upah Pokok</th>
                    <th className="border border-[var(--color-text)] p-2 text-right">Lembur</th>
                    <th className="border border-[var(--color-text)] p-2 text-right">U. Makan</th>
                    <th className="border border-[var(--color-text)] p-2 text-right">U. Trans</th>
                    <th className="border border-[var(--color-text)] p-2 text-right">Tunj. Lain</th>
                    <th className="border border-[var(--color-text)] p-2 text-right font-bold bg-[color-mix(in_srgb,var(--color-blue-light)_50%,transparent)]">Gross Pay</th>
                    <th className="border border-[var(--color-text)] p-2 text-right">Potongan</th>
                    <th className="border border-[var(--color-text)] p-2 text-right font-bold bg-[color-mix(in_srgb,var(--color-green-light)_50%,transparent)]">Take Home Pay</th>
                  </tr>
                </thead>
                <tbody>
                  {(detailData.lines || []).map((l, i) => {
                    const hk = parseFloat(l.hari_kerja || 0);
                    const lembur = parseFloat(l.lembur || 0);
                    const upah_pokok = parseFloat(l.upah_pokok || 0);
                    const uang_makan = parseFloat(l.uang_makan || 0);
                    const uang_transport = parseFloat(l.uang_transport || 0);
                    const uang_lain = parseFloat(l.uang_lain || 0);
                    const pot_kasbon = parseFloat(l.pot_kasbon || 0);
                    const pot_lain = parseFloat(l.pot_lain || 0);
                    const pot_bpjs_kes = parseFloat(l.pot_bpjs_kes || 0);
                    const pot_bpjs_tk = parseFloat(l.pot_bpjs_tk || 0);
                    const pot_pph21 = parseFloat(l.pot_pph21 || 0);
                    
                    const gross = upah_pokok + lembur + uang_makan + uang_transport + uang_lain;
                    const deds = pot_kasbon + pot_lain + pot_bpjs_kes + pot_bpjs_tk + pot_pph21;
                    const net = gross - deds;

                    return (
                      <tr key={i} className="hover:bg-[var(--color-bg-hover)]" style={{ pageBreakInside: 'avoid', pageBreakAfter: 'auto' }}>
                        <td className="border border-[var(--color-text)] p-1.5 text-center">{i + 1}</td>
                        <td className="border border-[var(--color-text)] p-1.5 font-semibold">{l.nama || `Member [${l.member_id}]`}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-center">{hk}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-right font-mono">{upah_pokok > 0 ? formatRp(upah_pokok) : '-'}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-right font-mono">{lembur > 0 ? formatRp(lembur) : '-'}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-right font-mono">{uang_makan > 0 ? formatRp(uang_makan) : '-'}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-right font-mono">{uang_transport > 0 ? formatRp(uang_transport) : '-'}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-right font-mono">{uang_lain > 0 ? formatRp(uang_lain) : '-'}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-right font-mono font-bold bg-[color-mix(in_srgb,var(--color-blue-light)_20%,transparent)]">{formatRp(gross)}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-right font-mono text-[var(--color-text)]">{deds > 0 ? `(${formatRp(deds)})` : '-'}</td>
                        <td className="border border-[var(--color-text)] p-1.5 text-right font-mono font-bold bg-[color-mix(in_srgb,var(--color-green-light)_20%,transparent)]">{formatRp(net)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>

              <div className="grid grid-cols-3 gap-8 text-center mt-12 text-sm" style={{ pageBreakInside: 'avoid' }}>
                <div>
                  <p className="font-semibold text-[var(--color-muted)] mb-16">Dibuat Oleh,</p>
                  <p className="font-bold border-b border-[var(--color-text)] pb-1 inline-block min-w-[180px]">
                    Admin / Keuangan
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-[var(--color-muted)] mb-16">Mengetahui,</p>
                  <p className="font-bold border-b border-[var(--color-text)] pb-1 inline-block min-w-[180px]">
                    Project Manager
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-[var(--color-muted)] mb-16">Diterima Oleh,</p>
                  <p className="font-bold border-b border-[var(--color-text)] pb-1 inline-block min-w-[180px]">
                    {detailData.group_nama || 'Mandor'}
                  </p>
                </div>
              </div>
            </div>
          </>
        ) : <div className="text-center py-12 text-[var(--color-muted)] flex flex-col items-center gap-3">
              <svg className="w-8 h-8 animate-spin text-[var(--color-primary)]" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
              <span className="font-medium">Memuat detail dokumen…</span>
            </div>}
      </Modal>


      {/* ── Create Modal ──────────────────────────────────────────────────── */}
      <Modal
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title={editMode ? `Edit Upah: ${editKode}` : "Pengakuan Upah Pekerja"}
        size="full"
        fullHeight
        closeOnBackdrop={false}
        closeOnEscape={false}
        footer={
          <div className="flex items-center justify-between w-full">
            <div className="flex items-center gap-5">
              <div>
                <p className="text-xs text-[var(--color-muted)] font-medium mb-0.5">Total Utang Bersih</p>
                <p className="font-mono-num font-black text-xl text-[var(--color-green-dark)] leading-none">
                  {formatRp(totalTakeHome)}
                </p>
                {previewing && <p className="text-[10px] text-[var(--color-muted)] mt-1">Menghitung rincian pajak...</p>}
              </div>

              {form.lines.length > 0 && (
                <div className="flex items-center gap-3 pl-5 border-l border-[var(--color-border)]">
                  <div className="flex flex-col gap-1">
                    <p className="text-xs text-[var(--color-muted)] font-medium">Pekerja aktif</p>
                    <div className="flex items-center gap-2">
                      <div className="w-20 h-1.5 rounded-full bg-[var(--color-border)] overflow-hidden">
                        <div
                          className="h-full rounded-full bg-[var(--color-success)] transition-all duration-300"
                          style={{ width: `${workerProgress}%` }}
                        />
                      </div>
                      <span className="font-mono-num text-sm font-bold text-[var(--color-text)]">
                        {activeLines.length}
                        <span className="font-normal text-[var(--color-muted)]">/{form.lines.length}</span>
                      </span>
                    </div>
                  </div>
                  <div className="text-xs text-[var(--color-muted)] leading-relaxed hidden sm:block">
                    <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatInput(totalHari)}</span> hari
                    {totalLembur > 0 && (
                      <> · <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatInput(totalLembur)}</span> jam lembur</>
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="flex gap-3">
              <Button variant="secondary" onClick={() => setCreateOpen(false)}>Batalkan</Button>
              <Button variant="secondary" onClick={() => handleSave('Draft')} loading={saving} disabled={saving || activeLines.some(l => calcNetPay(l) < 0)} className="border border-[var(--color-border)] hover:bg-[var(--color-bg-hover)]">Simpan Draft</Button>
              <Button onClick={() => handleSave('Posted')} loading={saving} disabled={saving || activeLines.some(l => calcNetPay(l) < 0)}>Posting Jurnal</Button>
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
                  <p>Terdapat pekerja dengan <strong>0 hari kerja</strong> dan <strong>0 jam lembur</strong>, namun memiliki input tunjangan Transport / Lainnya.</p>
              </div>
            </div>
            <p className="text-sm text-[var(--color-text)]">Apakah Anda yakin ingin menyimpan dokumen ini? (Kebijakan khusus mungkin memperbolehkan hal ini).</p>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" onClick={() => setConfirmSave(false)}>Batal & Cek Ulang</Button>
              <Button onClick={() => { setConfirmSave(false); handleSave('ConfirmedSave', true); }}>Ya, Lanjutkan Simpan</Button>
            </div>
          </div>
        </Modal>
        <Modal isOpen={!!duplicateWarning} onClose={() => setDuplicateWarning(null)} size="md" title="Peringatan: Terdeteksi Dokumen Upah Serupa" closeOnBackdrop={false} closeOnEscape={false}>
          <div className="p-4 space-y-4">
            <div className="flex items-start gap-3 text-[var(--color-warning)] bg-[var(--color-amber-light)] p-3 rounded-md border border-[color-mix(in_srgb,var(--color-warning)_30%,transparent)]">
              <svg className="w-5 h-5 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>
              <div className="text-sm">
                <p className="font-bold mb-1">Cek Kembali Potensi Pembayaran Ganda</p>
                <p>Sistem mendeteksi dokumen upah aktif yang memiliki <strong>Kelompok Kerja</strong>, <strong>Periode Pembayaran</strong>, dan <strong>Total Nilai</strong> yang identik/mirip:</p>
              </div>
            </div>
            {duplicateWarning?.doc && (
              <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] space-y-2 text-xs">
                <div className="flex justify-between items-center pb-2 border-b border-[var(--color-border)]">
                  <span className="text-[var(--color-muted)]">No. Dokumen Terdaftar</span>
                  <span className="font-semibold font-mono-num text-[var(--color-text)]">{duplicateWarning.doc.no_dokumen || duplicateWarning.doc.kode}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-[var(--color-muted)]">Kelompok Kerja</span>
                  <span className="font-medium text-[var(--color-text)]">
                    {groups.find(g => String(g.id) === String(duplicateWarning.doc.group_id))?.nama || duplicateWarning.doc.group_nama || `Grup #${duplicateWarning.doc.group_id}`}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-[var(--color-muted)]">Periode Kerja</span>
                  <span className="font-medium text-[var(--color-text)]">
                    {formatDate(duplicateWarning.doc.tgl_mulai)} s/d {formatDate(duplicateWarning.doc.tgl_akhir)}
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-[var(--color-muted)]">Status Dokumen</span>
                  <span className="font-medium px-2 py-0.5 rounded text-[10px] bg-[var(--color-bg-hover)] text-[var(--color-text)]">
                    {duplicateWarning.doc.status}
                  </span>
                </div>
                <div className="flex justify-between items-center pt-2 border-t border-[var(--color-border)]">
                  <span className="font-bold text-[var(--color-text)]">Total Hak Upah</span>
                  <span className="font-bold font-mono-num text-sm text-[var(--color-green-dark)]">
                    {formatRp(duplicateWarning.doc.total_take_home)}
                  </span>
                </div>
              </div>
            )}
            <p className="text-sm text-[var(--color-text)]">Apakah dokumen yang Anda buat memang merupakan pembayaran terpisah yang sah, atau catatan duplikat yang tidak sengaja terinput?</p>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" onClick={() => setDuplicateWarning(null)}>Batal & Cek Ulang</Button>
              <Button onClick={() => {
                const targetStatus = duplicateWarning?.targetStatus || 'Posted';
                setDuplicateWarning(null);
                handleSave(targetStatus, true);
              }}>Tetap Lanjutkan Simpan</Button>
            </div>
          </div>
        </Modal>
        {/* ── SPLIT PANE LAYOUT ─────────────────────────────────────────── */}
        <fieldset disabled={saving} className="border-none p-0 m-0 flex flex-col md:flex-row w-full h-full min-w-0 min-h-0 flex-1">
          {/* ── LEFT PANEL: Header dokumen (fixed width, independent scroll) ── */}
          <div className="w-full md:w-80 flex-shrink-0 border-r border-[var(--color-border)] flex flex-col min-h-0 overflow-y-auto bg-[var(--color-bg)]">
            <div className="px-4 py-3 border-b border-[var(--color-border)] flex-shrink-0">
              <p className="text-sm font-semibold text-[var(--color-text)]">Header Dokumen</p>
            </div>
            <div className="p-4 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Grup Pekerja <span className="text-[var(--color-error)]">*</span>
                </label>
                <SearchableSelect
                  options={groups.map((g) => ({ label: g.nama, value: String(g.id) }))}
                  value={form.group_id}
                  onChange={(val) => handleGroupChange({ target: { value: val } })}
                  placeholder="— Pilih Grup —"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
                  Proyek / Cost Center <span className="text-[var(--color-error)]">*</span>
                </label>
                <SearchableSelect
                  options={projects.map((c) => ({ label: c.nama, value: c.kode }))}
                  value={form.cost_center}
                  onChange={(val) => setForm((p) => ({ ...p, cost_center: val }))}
                  placeholder="— Pilih Proyek —"
                />
              </div>

              <div className="border-t border-[var(--color-border)]" />

              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Tanggal Proses</label>
                <div className="relative">
                  <input id="input-tanggal" type="date" className={inputBase} value={form.tanggal} onChange={handleDateChange} />
                  <span className="absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none text-[10px] bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] px-1.5 py-0.5 rounded font-semibold">
                    {form.tanggal ? ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'][new Date(form.tanggal.split('-')[0], form.tanggal.split('-')[1] - 1, form.tanggal.split('-')[2]).getDay()] : ''}
                  </span>
                </div>
              </div>
              <div>
                <label className={`block text-xs font-semibold mb-1 ${isPeriodInvalid ? 'text-[var(--color-error)]' : 'text-[var(--color-muted)]'}`}>
                  Periode Kerja {isPeriodInvalid && <span className="font-normal normal-case text-[var(--color-error)] ml-1">— tidak valid</span>}
                </label>
                <div className="flex flex-col xl:flex-row xl:items-center gap-1.5">
                  <input id="input-tgl-mulai" type="date" className={`flex-1 min-w-0 ${isPeriodInvalid ? inputErr : inputBase}`} value={form.tgl_mulai} onChange={(e) => setForm(p => ({ ...p, tgl_mulai: e.target.value }))} />
                  <span className="hidden xl:inline text-[var(--color-disabled)] text-xs flex-shrink-0 select-none">→</span>
                  <input id="input-tgl-akhir" type="date" className={`flex-1 min-w-0 ${isPeriodInvalid ? inputErr : inputBase}`} value={form.tgl_akhir} onChange={(e) => setForm(p => ({ ...p, tgl_akhir: e.target.value }))} />
                </div>
              </div>

              <div className="border-t border-[var(--color-border)]" />

              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Status Akuntansi</label>
                <div className={inputBase}>Belum dibayar - dicatat sebagai utang</div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Keterangan</label>
                <input id="input-keterangan" type="text" className={inputBase} placeholder="Opsional…" value={form.keterangan} onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} />
              </div>
            </div>
          </div>

          {/* ── RIGHT PANEL: Attendance table (fills remaining space) ──── */}
          <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
            {/* Sub-header row */}
            <div className="flex items-center justify-between px-4 py-2.5 border-b border-[var(--color-border)] flex-shrink-0 bg-[var(--color-card)]">
              <div>
                <span className="text-sm font-semibold text-[var(--color-text)]">Rincian Kehadiran & Upah</span>
                <span className="text-xs text-[var(--color-muted)] ml-3">Baris nilai 0 tidak masuk jurnal.</span>
              </div>
              {form.lines.length > 0 && (
                confirmClear ? (
                  <div className="flex gap-2 items-center fade-in">
                    <span className="text-xs text-[var(--color-red)] font-semibold">Yakin?</span>
                    <button onClick={clearAllLines} className="text-xs font-semibold text-white bg-[var(--color-red)] px-3 py-1.5 rounded-md hover:bg-[var(--color-red-dark)] transition-colors">Ya, Kosongkan</button>
                    <button onClick={() => setConfirmClear(false)} className="text-xs font-semibold text-[var(--color-muted)] hover:text-[var(--color-text)] px-3 py-1.5 rounded-md transition-colors">Batal</button>
                  </div>
                ) : (
                  <button id="btn-kosongkan-input" onClick={() => setConfirmClear(true)} className="text-xs font-semibold text-[var(--color-red)] bg-[var(--color-red-light)] hover:bg-[var(--color-red-light)] px-3 py-1.5 rounded-md transition-colors duration-150 flex-shrink-0">
                    Kosongkan Input
                  </button>
                )
              )}
            </div>

            {previewLines.some(p => p.is_kasbon_exceeded) && (
              <div className="flex items-center gap-2.5 px-4 py-2 bg-[var(--color-amber-light)] border-b border-[color-mix(in_srgb,var(--color-warning)_40%,transparent)] text-xs text-[var(--color-warning)] font-medium flex-shrink-0">
                <svg className="w-4 h-4 flex-shrink-0 text-[var(--color-warning)]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div className="flex-1">
                  <span className="font-bold mr-1">Catatan Kondisi Temuan:</span>
                  <span>
                    Terdapat <strong>{previewLines.filter(p => p.is_kasbon_exceeded).length} pekerja</strong> dengan potongan kasbon melebihi saldo kasbon tercatat sistem per tanggal ini (indikasi catatan kasbon lapangan belum sempat terdata lengkap). Sistem tetap mencatat dan mengizinkan penyimpanan sesuai nominal potongan riil ini.
                  </span>
                </div>
              </div>
            )}

            <div className="flex-1 min-h-0 overflow-y-auto overflow-x-auto custom-scrollbar border-b border-[var(--color-border)]">
              <table className="w-full text-sm" style={{ minWidth: '1600px' }}>
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs font-semibold border-b border-[var(--color-border)] sticky top-0 z-10">
                  <tr>
                    <th className="px-2 py-2.5 text-center w-[44px]">✓</th>
                    <th className="px-2 py-2.5 text-center w-[75px]">Audit</th>
                    <th className="px-3 py-2.5 text-left min-w-[220px]">Nama Pekerja</th>
                    <th className="px-2 py-2.5 text-center w-[80px]">Hari</th>
                    <th className="px-2 py-2.5 text-right w-[130px]">Tarif/Hari</th>
                    <th className="px-2 py-2.5 text-center w-[80px]">Lbr (Jam)</th>
                    <th className="px-2 py-2.5 text-right w-[130px]">Tarif/Jam</th>
                    <th className="px-2 py-2.5 text-right w-[130px]">U. Makan</th>
                    <th className="px-2 py-2.5 text-right w-[130px]">U. Trans</th>
                    <th className="px-2 py-2.5 text-right w-[130px]">Tunj. Lain</th>
                    <th className="px-2 py-2.5 text-right w-[170px]">Pot. Kasbon</th>
                    <th className="px-2 py-2.5 text-right w-[130px]">Pot. Lain</th>
                    <th className="px-3 py-2.5 text-right w-[160px]">Take Home</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {form.lines.length === 0 ? (
                    <tr>
                      <td colSpan={13} className="px-4 py-14 text-center">
                        <div className="flex flex-col items-center gap-3">
                          <div className="flex items-center gap-2 text-[var(--color-disabled)]">
                            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M10 19l-7-7m0 0l7-7m-7 7h18"/>
                            </svg>
                            <svg className="w-10 h-10" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                            </svg>
                          </div>
                          <div>
                            <p className="text-sm font-semibold text-[var(--color-text)]">Pilih Grup Pekerja terlebih dahulu</p>
                            <p className="text-xs text-[var(--color-muted)] mt-1">Daftar absensi akan muncul otomatis.</p>
                          </div>
                        </div>
                      </td>
                    </tr>
                  ) : form.lines.map((line, idx) => {
                    const hk = parseFloat(line.hari_kerja || 0);
                    const lj = parseFloat(line.lembur_jam || 0);
                    const allow = parseFloat(line.uang_transport || 0) + parseFloat(line.uang_lain || 0);
                    const hasWarning = hk <= 0 && lj <= 0 && allow > 0;
                    
                    const netPay = calcNetPay(line);
                    const isZero = netPay === 0 && hk === 0;
                    const tooManyDays = isTooManyDays(line.hari_kerja);
                    const isSkipped = skippedSet.has(String(line.member_id));
                    
                    const preview = previewLines.find(p => String(p.member_id) === String(line.member_id));
                    const isKasbonExceeded = Boolean(preview?.is_kasbon_exceeded);
                    const kasbonWarning = preview?.kasbon_warning || '';
                    
                    const cellInput = `${inputBase} font-mono-num`;
                    const warnInput = `w-full px-2.5 py-1.5 rounded-md text-sm font-mono-num bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_55%,transparent)] focus:outline-none focus:ring-2 focus:ring-[var(--color-warning)] transition-all duration-150`;

                    return (
                      <tr
                        key={idx}
                        className={`group transition-colors duration-100 ${
                          isSkipped
                            ? 'opacity-40 bg-[var(--color-bg-hover)] dark:bg-slate-900/30'
                            : isZero
                            ? 'bg-[var(--color-bg)] opacity-50 hover:opacity-80'
                            : 'bg-[var(--color-card)] hover:bg-[var(--color-bg-hover)]'
                        }`}
                      >
                        <td className="px-2 py-1.5 text-center w-[44px]">
                          <input
                            type="checkbox"
                            checked={!isSkipped}
                            onChange={() => toggleSkip(line.member_id)}
                            className="rounded border-[var(--color-border)] text-[var(--color-info)] focus:ring-[var(--color-primary)] w-4 h-4 cursor-pointer"
                          />
                        </td>
                        <td className="px-2 py-1.5 text-center w-[75px]">
                          <button
                            type="button"
                            onClick={() => handleShowSlip(line)}
                            className="px-2 py-1 rounded text-xs font-semibold bg-[var(--color-blue-light)] text-[var(--color-info)] hover:bg-[var(--color-blue-light)] dark:bg-blue-900/40 dark:text-blue-300 dark:hover:bg-blue-900/60 transition-colors flex items-center justify-center gap-1 mx-auto"
                            title="Lihat Slip & Counter Audit"
                          >
                            <span>📄 Slip</span>
                          </button>
                        </td>
                        <td className="px-3 py-1.5 min-w-[220px]">
                          <span className={`text-[13px] font-medium ${isZero ? 'text-[var(--color-muted)]' : 'text-[var(--color-text)]'}`}>
                            {line.member_nama}
                          </span>
                        </td>
                        <td className="px-2 py-1.5 w-[80px]">
                          <div className="relative">
                            <input
                              type="text"
                              disabled={isSkipped}
                              className={`${tooManyDays ? inputErr : cellInput} text-center`}
                              value={line.hari_kerja}
                              placeholder="0"
                              onChange={(e) => {
                                let val = e.target.value.replace(/[^0-9.,]/g, '').replace(/,/g, '.');
                                val = val.replace(/(\..*?)\..*/g, '$1');
                                setLine(idx, 'hari_kerja', val);
                              }}
                              onBlur={triggerCalc}
                            />
                            {tooManyDays && (
                              <div
                                className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-[var(--color-error)] rounded-full border-2 border-[var(--color-card)]"
                                title="Lebih dari 7 hari dalam seminggu"
                              />
                            )}
                          </div>
                        </td>
                        <td className="px-2 py-1.5 w-[130px]" title={parseFloat(line.upah_harian_default || 0) !== parseFloat(line.upah_harian_master || 0) ? "Nilai upah berbeda dari master data pekerja" : ""}>
                          <input type="text" disabled={isSkipped} className={`${parseFloat(line.upah_harian_default || 0) !== parseFloat(line.upah_harian_master || 0) ? warnInput : cellInput} text-right text-[var(--color-muted)]`} value={formatInput(line.upah_harian_default)} placeholder="0" onChange={(e) => setLine(idx, 'upah_harian_default', e.target.value.replace(/\D/g, ''))} onBlur={triggerCalc} />
                        </td>
                        <td className="px-2 py-1.5 w-[80px]">
                          <input type="text" disabled={isSkipped} className={`${cellInput} text-center`} value={line.lembur_jam} placeholder="0" onChange={(e) => {
                            let val = e.target.value.replace(/[^0-9.,]/g, '').replace(/,/g, '.');
                            val = val.replace(/(\..*?)\..*/g, '$1');
                            setLine(idx, 'lembur_jam', val);
                          }} onBlur={triggerCalc} />
                        </td>
                        <td className="px-2 py-1.5 w-[130px]" title={parseFloat(line.upah_lembur_default || 0) !== parseFloat(line.upah_lembur_master || 0) ? "Nilai lembur berbeda dari master data pekerja" : ""}>
                          <input type="text" disabled={isSkipped} className={`${parseFloat(line.upah_lembur_default || 0) !== parseFloat(line.upah_lembur_master || 0) ? warnInput : cellInput} text-right text-[var(--color-muted)]`} value={formatInput(line.upah_lembur_default)} placeholder="0" onChange={(e) => setLine(idx, 'upah_lembur_default', e.target.value.replace(/\D/g, ''))} onBlur={triggerCalc} />
                        </td>
                        <td className="px-2 py-1.5 w-[130px]" title={parseFloat(line.uang_makan_harian || 0) !== parseFloat(line.uang_makan_master || 0) ? "Nilai uang makan (harian) berbeda dari master data pekerja" : (hasWarning ? "Peringatan: 0 Hari Kerja tapi ada tunjangan" : "")}>
                          <input type="text" disabled={isSkipped} className={`${(parseFloat(line.uang_makan_harian || 0) !== parseFloat(line.uang_makan_master || 0)) || hasWarning ? warnInput : cellInput} text-right text-[var(--color-success)]`} value={formatInput(line.uang_makan_harian)} placeholder="0" onChange={(e) => setLine(idx, 'uang_makan_harian', e.target.value.replace(/\D/g, ''))} onBlur={triggerCalc} />
                        </td>
                        <td className="px-2 py-1.5 w-[130px]" title={hasWarning ? "Peringatan: 0 Hari Kerja tapi ada tunjangan" : ""}>
                          <input type="text" disabled={isSkipped} className={`${hasWarning ? warnInput : cellInput} text-right text-[var(--color-success)]`} value={formatInput(line.uang_transport)} placeholder="0" onChange={(e) => setLine(idx, 'uang_transport', e.target.value.replace(/\D/g, ''))} onBlur={triggerCalc} />
                        </td>
                        <td className="px-2 py-1.5 w-[130px]" title={hasWarning ? "Peringatan: 0 Hari Kerja tapi ada tunjangan" : ""}>
                          <input type="text" disabled={isSkipped} className={`${hasWarning ? warnInput : cellInput} text-right text-[var(--color-success)]`} value={formatInput(line.uang_lain)} placeholder="0" onChange={(e) => setLine(idx, 'uang_lain', e.target.value.replace(/\D/g, ''))} onBlur={triggerCalc} />
                        </td>
                        <td className="px-2 py-1.5 w-[170px]" title={kasbonWarning || ""}>
                          <div className="flex items-center gap-1.5">
                            <div className="relative flex-1 min-w-0">
                              <input
                                type="text"
                                disabled={isSkipped}
                                className={`w-full ${isKasbonExceeded ? 'bg-[var(--color-amber-light)] border border-[color-mix(in_srgb,var(--color-warning)_60%,transparent)] text-[var(--color-red)] font-semibold' : `${cellInput} text-right text-[var(--color-red)]`}`}
                                value={formatInput(line.pot_kasbon)}
                                placeholder="0"
                                onChange={(e) => setLine(idx, 'pot_kasbon', e.target.value.replace(/\D/g, ''))}
                                onBlur={triggerCalc}
                              />
                              {isKasbonExceeded && (
                                <span
                                  className="absolute -top-1.5 -left-1 text-[9px] bg-[var(--color-warning)] text-white font-black px-1 rounded shadow cursor-help select-none"
                                  title={kasbonWarning || "Potongan kasbon melebihi saldo kasbon tercatat"}
                                >
                                  !
                                </span>
                              )}
                            </div>
                            <button
                              type="button"
                              title="Lihat Mutasi & Sisa Kasbon"
                              disabled={isSkipped}
                              onClick={() => {
                                const w = workers.find(x => x.nama === line.member_nama || x.kode === line.worker_kode) || {};
                                setKasbonModal({
                                  isOpen: true,
                                  personType: 'WORKER',
                                  personKode: line.worker_kode || w.kode,
                                  personNama: line.member_nama || w.nama
                                });
                              }}
                              className="px-2 py-1.5 rounded text-xs text-[var(--color-blue-dark)] hover:bg-[var(--color-blue-light)]/20 border border-[var(--color-border)] shrink-0 transition-colors font-medium"
                            >
                              📋
                            </button>
                          </div>
                        </td>
                        <td className="px-2 py-1.5 w-[130px]">
                          <input type="text" disabled={isSkipped} className={`${cellInput} text-right text-[var(--color-red)]`} value={formatInput(line.pot_lain)} placeholder="0" onChange={(e) => setLine(idx, 'pot_lain', e.target.value.replace(/\D/g, ''))} onBlur={triggerCalc} />
                        </td>
                        <td className="px-3 py-1.5 text-right w-[160px]">
                          <span className={`font-mono-num font-bold text-sm ${isZero ? 'text-[var(--color-disabled)]' : netPay > 0 ? 'text-[var(--color-green-dark)]' : 'text-[var(--color-red)]'}`}>
                            {formatRp(netPay)}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
                {form.lines.length > 0 && (
                  <tfoot className="bg-[var(--color-bg)] border-t-2 border-[var(--color-border)] sticky bottom-0 z-10">
                    <tr>
                      <td className="px-2 py-2.5 w-[44px]"></td>
                      <td className="px-2 py-2.5 w-[75px]"></td>
                      <td className="px-3 py-2.5 min-w-[220px] text-xs font-semibold text-[var(--color-muted)]">Total</td>
                      <td className="px-2 py-2.5 w-[80px] text-center font-mono-num font-bold text-[var(--color-text)]">{formatInput(totalHari)}</td>
                      <td className="px-2 py-2.5 w-[130px] text-right text-[var(--color-disabled)]">–</td>
                      <td className="px-2 py-2.5 w-[80px] text-center font-mono-num font-bold text-[var(--color-text)]">{totalLembur > 0 ? formatInput(totalLembur) : '–'}</td>
                      <td className="px-2 py-2.5 w-[130px] text-right text-[var(--color-disabled)]">–</td>
                      <td className="px-2 py-2.5 w-[130px] text-right text-[var(--color-disabled)]">–</td>
                      <td className="px-2 py-2.5 w-[130px] text-right text-[var(--color-disabled)]">–</td>
                      <td className="px-2 py-2.5 w-[130px] text-right text-[var(--color-disabled)]">–</td>
                      <td className="px-2 py-2.5 w-[170px] text-right text-[var(--color-disabled)]">–</td>
                      <td className="px-2 py-2.5 w-[130px] text-right text-[var(--color-disabled)]">–</td>
                      <td className="px-3 py-2.5 w-[160px] text-right font-mono-num font-black text-[var(--color-green-dark)]">{formatRp(totalTakeHome)}</td>
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>

            {/* Info bar — anchored to the bottom of the right panel */}
            <div className="flex-shrink-0 px-4 py-2 border-t border-[var(--color-border)] bg-[var(--color-bg)] flex items-center gap-2">
              <svg className="w-3.5 h-3.5 text-[var(--color-info)] flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <p className="text-xs text-[var(--color-muted)]">Potongan kasbon dicatat sesuai input riil. Jika melebihi saldo tercatat sistem, transaksi tetap diizinkan sebagai temuan informatif.</p>
            </div>
          </div>
        </fieldset>
      </Modal>

      {/* ── Slip & Counter Audit Modal ──────────────────────────────────────── */}
      <Modal isOpen={slipOpen} onClose={() => setSlipOpen(false)} size="md" title={`Slip & Counter Audit: ${slipLine?.member_nama || ''}`} closeOnBackdrop={false} closeOnEscape={false}>
        <div className="p-4 space-y-4">
          <div className="bg-[var(--color-bg-hover)] p-3 rounded-lg border border-[var(--color-border)]">
            <div className="flex justify-between items-center mb-2">
              <span className="text-xs font-semibold text-[var(--color-muted)]">Pekerja</span>
              <span className="text-sm font-bold text-[var(--color-text)]">{slipLine?.member_nama}</span>
            </div>
            <div className="flex justify-between items-center mb-1">
              <span className="text-xs text-[var(--color-muted)]">Hari Kerja / Lembur</span>
              <span className="text-xs font-mono-num font-medium text-[var(--color-text)]">{slipLine?.hari_kerja || 0} Hari / {slipLine?.lembur_jam || 0} Jam</span>
            </div>
            <div className="flex justify-between items-center mb-1">
              <span className="text-xs text-[var(--color-muted)]">Tarif Harian</span>
              <span className="text-xs font-mono-num font-medium text-[var(--color-text)]">{formatRp(slipLine?.upah_harian_default || 0)}</span>
            </div>
            <div className="flex justify-between items-center mb-1">
              <span className="text-xs text-[var(--color-muted)]">Uang Makan / Hari</span>
              <span className="text-xs font-mono-num font-medium text-[var(--color-text)]">{formatRp(slipLine?.uang_makan_harian || 0)}</span>
            </div>
            <div className="flex justify-between items-center border-t border-[var(--color-border)] pt-2 mt-2">
              <span className="text-xs font-bold text-[var(--color-text)]">Est. Take Home Pay</span>
              <span className="text-sm font-bold font-mono-num text-[var(--color-green-dark)]">{formatRp(calcNetPay(slipLine || {}))}</span>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider mb-2">Kasbon Outstanding</h4>
            {slipKasbon ? (
              <div className="p-3 bg-[var(--color-red-light)] dark:bg-red-950/20 border border-[color-mix(in_srgb,var(--color-error)_30%,transparent)] dark:border-red-800 rounded-lg flex justify-between items-center">
                <span className="text-xs text-[var(--color-error)] dark:text-red-300 font-medium">Saldo Kasbon Belum Lunas</span>
                <span className="text-sm font-bold font-mono-num text-[var(--color-error)] dark:text-red-400">{formatRp(slipKasbon.saldo_outstanding || slipKasbon.sisa_kasbon || 0)}</span>
              </div>
            ) : (
              <p className="text-xs text-[var(--color-muted)] italic">Tidak ada kasbon outstanding</p>
            )}
          </div>

          <div>
            <h4 className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider mb-2">Counter Audit (Cek Ganda Periode Ini)</h4>
            {loadingSlip ? (
              <p className="text-xs text-[var(--color-muted)]">Memuat data audit...</p>
            ) : slipHistory.length > 0 ? (
              <div className="space-y-2">
                <div className="p-2.5 bg-[var(--color-amber-light)] dark:bg-yellow-950/20 border border-[color-mix(in_srgb,var(--color-warning)_40%,transparent)] dark:border-yellow-700 rounded-lg">
                  <p className="text-xs font-bold text-[var(--color-warning)] dark:text-yellow-200 mb-1">⚠️ Peringatan: Potensi Pembayaran Ganda</p>
                  <p className="text-xs text-[var(--color-warning)] dark:text-yellow-300">
                    Pekerja ini tercatat menerima upah/gaji pada rentang tanggal yang bersinggungan dengan periode ini:
                  </p>
                </div>
                {slipHistory.map((h, i) => (
                  <div key={i} className="p-2.5 rounded border border-[var(--color-border)] bg-[var(--color-card)] flex justify-between items-center text-xs">
                    <div>
                      <p className="font-semibold text-[var(--color-text)]">{h.no_dokumen}</p>
                      <p className="text-[var(--color-muted)]">{formatDate(h.tanggal)}</p>
                    </div>
                    <span className="font-mono-num font-bold text-[var(--color-text)]">{formatRp(h.take_home_pay || h.netto || 0)}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[var(--color-muted)] italic">Aman: Tidak terdeteksi pembayaran ganda di periode ini.</p>
            )}
          </div>

          <div className="flex justify-end pt-2">
            <Button variant="secondary" onClick={() => setSlipOpen(false)}>Tutup</Button>
          </div>
        </div>
      </Modal>

      <KasbonMutasiModal
        isOpen={kasbonModal.isOpen}
        onClose={() => setKasbonModal(prev => ({ ...prev, isOpen: false }))}
        personType={kasbonModal.personType}
        personKode={kasbonModal.personKode}
        personNama={kasbonModal.personNama}
        tanggalSlip={form.tanggal}
      />

      <PdfPreviewModal
        isOpen={slipPdfPreviewOpen && Boolean(detailData?.kode)}
        onClose={() => setSlipPdfPreviewOpen(false)}
        title={`Pratinjau Slip Upah Lapangan — ${detailData?.kode || ''}`}
        subtitle={detailData ? `${detailData.group_nama || `Grup [${detailData.group_id}]`} • Status: ${detailData.status}` : ''}
        loadPdf={() => fetchPdfBlob(
          `/payroll/upah/${encodeURIComponent(detailData.kode)}/print`,
          `slip_upah_${detailData.kode}.pdf`,
        )}
        allowFramePrint={false}
        onOfficialDownload={async () => {
          await postDownloadFile(
            `/payroll/upah/${encodeURIComponent(detailData.kode)}/slip-print`,
            `slip_upah_${detailData.kode}.pdf`,
          );
          toast('Slip upah resmi berhasil diunduh dan dicatat pada audit cetak', 'success');
        }}
        downloadLabel="⬇ Unduh Slip Resmi (PDF)"
        downloadDisabled={
          detailData?.status === 'Draft' ||
          detailData?.status === PAYROLL_STATUS.DRAFT ||
          detailData?.status === 'Void' ||
          detailData?.status === PAYROLL_STATUS.VOID
        }
        downloadDisabledTitle="Dokumen berstatus Draft atau Void tidak dapat dicetak resmi"
        infoNote='Pratinjau layar ini bersifat baca-saja dan belum mencatat counter cetak resmi. Klik "Unduh Slip Resmi (PDF)" untuk mencetak dokumen sah ber-audit (copy_no).'
      />
    </div>
  );
}
