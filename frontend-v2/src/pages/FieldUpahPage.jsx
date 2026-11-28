import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import { getLocalDateStr } from '../utils/date';
import { getFieldProjects, getFieldGroups, submitFieldUpahDraft, getMyFieldDrafts, checkFieldExisting } from '../api/field';

const BUFFER_KEY = 'field_upah_draft_buffer_v8';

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

// Helper ekstraksi default tarif worker langsung dari payload /api/field/groups
const getWorkerRates = (member) => {
  if (!member) return { harian: 0, lembur: 0, makan: 0 };
  return {
    harian: Number(member.upah_harian || 0),
    lembur: Number(member.upah_lembur_jam || 0),
    makan: Number(member.uang_makan_harian || 0),
  };
};

// Komponen Input Mata Uang Ergonomis (UI/UX Pro Max)
// Menampilkan pemisah ribuan otomatis bertitik (id-ID), font tabular monospace,
// seleksi instan pada tap/fokus (onFocus), keypad angka HP (inputMode="numeric"),
// dan perataan kanan agar membaca dan mengisi digit terasa intuitif dan nyaman.
function CurrencyInput({
  value,
  onChange,
  placeholder = '0',
  disabled = false,
  className = '',
  max,
  ...props
}) {
  const displayValue = useMemo(() => {
    if (value === '' || value === null || value === undefined) return '';
    const num = Number(value);
    if (isNaN(num) || num === 0) return '';
    return new Intl.NumberFormat('id-ID').format(num);
  }, [value]);

  const handleChange = (e) => {
    const rawDigits = e.target.value.replace(/\D/g, '');
    let num = rawDigits === '' ? 0 : parseInt(rawDigits, 10);
    if (max !== undefined && num > max) num = max;
    onChange(num);
  };

  const handleFocus = (e) => {
    e.target.select();
  };

  const numVal = Number(value || 0);

  return (
    <div className="relative flex items-center w-full">
      <span className={`absolute left-3 font-bold font-mono text-xs select-none pointer-events-none transition-colors ${
        numVal > 0 ? 'text-primary' : 'text-text-muted'
      }`}>
        Rp
      </span>
      <input
        type="text"
        inputMode="numeric"
        value={displayValue}
        onChange={handleChange}
        onFocus={handleFocus}
        placeholder={placeholder}
        disabled={disabled}
        className={`w-full pl-9 pr-3 py-2 bg-surface rounded-xl text-right font-bold font-mono tabular-nums tracking-tight text-sm focus:outline-none transition-all ${
          numVal > 0
            ? 'border-2 border-primary bg-primary/5 text-primary ring-2 ring-primary/20'
            : 'border-2 border-border/80 text-text hover:border-border focus:border-primary focus:ring-2 focus:ring-primary/30'
        } disabled:opacity-40 ${className}`}
        {...props}
      />
    </div>
  );
}

export default function FieldUpahPage() {
  const { toast } = useToast();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const isFieldOnly = user?.role === 'Mandor Lapangan';

  // Tab State: 'input' | 'history'
  const [activeTab, setActiveTab] = useState('input');

  // Master Data
  const [projects, setProjects] = useState([]);
  const [groups, setGroups] = useState([]);
  const [loadingMaster, setLoadingMaster] = useState(true);

  // Form Header State
  const [tanggal, setTanggal] = useState(getLocalDateStr());
  const [selectedProject, setSelectedProject] = useState('');
  const [selectedGroup, setSelectedGroup] = useState('');
  const [keterangan, setKeterangan] = useState('');

  // Attendance Lines State:
  // { [memberId]: { hadir, hari_kerja, lembur_jam, upah_harian_default, upah_lembur_default, uang_makan_harian, uang_transport, uang_lain, uang_lain_ket, pot_kasbon, pot_lain, pot_lain_ket, kasbon_outstanding, show_details } }
  const [attendance, setAttendance] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [hasRestoredBuffer, setHasRestoredBuffer] = useState(false);

  // History State
  const [drafts, setDrafts] = useState([]);
  const [loadingDrafts, setLoadingDrafts] = useState(false);

  // Fetch Master Data on Mount
  useEffect(() => {
    let isMounted = true;
    async function loadData() {
      try {
        setLoadingMaster(true);
        const [prjList, grpList] = await Promise.all([
          getFieldProjects(),
          getFieldGroups(),
        ]);
        if (!isMounted) return;
        setProjects(prjList || []);
        setGroups(grpList || []);

        // Check local buffer first
        let restoredPrj = '';
        let restoredGrp = '';
        try {
          const raw = localStorage.getItem(BUFFER_KEY);
          if (raw) {
            const parsed = JSON.parse(raw);
            if (parsed && typeof parsed === 'object') {
              if (parsed.tanggal) setTanggal(parsed.tanggal);
              if (parsed.keterangan) setKeterangan(parsed.keterangan);
              if (parsed.selectedProject) restoredPrj = parsed.selectedProject;
              if (parsed.selectedGroup) restoredGrp = String(parsed.selectedGroup);
            }
          }
        } catch {
          // ignore error buffer
        }

        if (restoredPrj && prjList?.some(p => p.kode === restoredPrj)) {
          setSelectedProject(restoredPrj);
        } else if (prjList && prjList.length > 0) {
          setSelectedProject(prjList[0].kode);
        }

        if (restoredGrp && grpList?.some(g => String(g.id) === restoredGrp)) {
          setSelectedGroup(restoredGrp);
        } else if (grpList && grpList.length > 0) {
          setSelectedGroup(String(grpList[0].id));
        }
      } catch (err) {
        if (!isMounted) return;
        toast(err?.message || 'Gagal memuat data proyek dan grup pekerja', 'error');
      } finally {
        if (isMounted) setLoadingMaster(false);
      }
    }
    // ARCHIVED: loadData();
    const timer = window.setTimeout(loadData, 0);
    return () => {
      isMounted = false;
      window.clearTimeout(timer);
    };
  }, [toast]);

  // Server Document Status (Deteksi Data Ganda / Klaim Dobel dari Sumber Server)
  const [serverDocStatus, setServerDocStatus] = useState({ has_existing: false, status: null, kode: null });
  const [checkingExisting, setCheckingExisting] = useState(false);

  useEffect(() => {
    if (!tanggal || !selectedGroup) {
      const resetTimer = window.setTimeout(() => {
        setServerDocStatus({ has_existing: false, status: null, kode: null });
      }, 0);
      return () => window.clearTimeout(resetTimer);
    }
    let isMounted = true;
    async function checkStatus() {
      try {
        setCheckingExisting(true);
        const res = await checkFieldExisting(tanggal, selectedGroup);
        if (isMounted) setServerDocStatus(res || { has_existing: false });
      } catch {
        if (isMounted) setServerDocStatus({ has_existing: false });
      } finally {
        if (isMounted) setCheckingExisting(false);
      }
    }
    const timer = window.setTimeout(checkStatus, 0);
    return () => {
      isMounted = false;
      window.clearTimeout(timer);
    };
  }, [tanggal, selectedGroup]);

  // Selected Group's Members
  const currentGroupObj = useMemo(() => {
    return groups.find(g => String(g.id) === String(selectedGroup)) || null;
  }, [groups, selectedGroup]);

  const currentMembers = useMemo(() => {
    return currentGroupObj?.members || [];
  }, [currentGroupObj]);

  // Inisialisasi attendance saat grup berganti atau data termuat
  useEffect(() => {
    if (!currentMembers.length) {
      const emptyTimer = window.setTimeout(() => {
        setAttendance({});
      }, 0);
      return () => window.clearTimeout(emptyTimer);
    }

    // Cek apakah ada saved buffer untuk attendance
    let savedAtt = {};
    let shouldRestore = false;
    if (!hasRestoredBuffer) {
      try {
        const raw = localStorage.getItem(BUFFER_KEY);
        if (raw) {
          const parsed = JSON.parse(raw);
          if (parsed && String(parsed.selectedGroup) === String(selectedGroup) && parsed.attendance) {
            savedAtt = parsed.attendance;
            shouldRestore = true;
          }
        }
      } catch {
        savedAtt = {};
      }
    }

    const timer = window.setTimeout(() => {
      if (shouldRestore) {
        // ARCHIVED: setHasRestoredBuffer(true); // synchronous
        setHasRestoredBuffer(true);
      }
      setAttendance(prev => {
        const next = { ...prev };
        currentMembers.forEach(m => {
          const existing = next[m.id] || savedAtt[m.id];
          const { harian: masterHarian, lembur: masterLembur, makan: masterMakan } = getWorkerRates(m);

          if (!existing) {
            next[m.id] = {
              hadir: true, // 1. Default tiap tukang adalah tercentang saat terbuka
              hari_kerja: 0.0, // 2. Default isian adalah 0 (tidak terisi kecuali nilai bawaan master)
              lembur_jam: 0.0,
              upah_harian_default: masterHarian,
              upah_lembur_default: masterLembur,
              uang_makan_harian: masterMakan,
              uang_transport: 0,
              uang_lain: 0,
              pot_kasbon: 0,
              pot_lain: 0,
              kasbon_outstanding: m.kasbon_outstanding ?? 0,
              show_details: false,
            };
          } else {
            next[m.id] = {
              ...existing,
              hadir: existing.hadir !== undefined ? existing.hadir : true,
              hari_kerja: existing.hari_kerja !== undefined ? existing.hari_kerja : 0.0,
              // INTERVENSI USER & AUTO-POPULASI DEFAULT:
              // Tarif default master harus muncul otomatis, namun tetap bebas diintervensi oleh user.
              // Jika nilai existing bernilai 0 atau falsy dan master memiliki nilai > 0, pulihkan dari master.
              // Jika user telah mengintervensi dengan nilai spesifik (> 0), nilai intervensi user dihormati.
              upah_harian_default: (existing.upah_harian_default !== undefined && existing.upah_harian_default !== null && Number(existing.upah_harian_default) > 0)
                ? existing.upah_harian_default
                : masterHarian,
              upah_lembur_default: (existing.upah_lembur_default !== undefined && existing.upah_lembur_default !== null && Number(existing.upah_lembur_default) > 0)
                ? existing.upah_lembur_default
                : masterLembur,
              uang_makan_harian: (existing.uang_makan_harian !== undefined && existing.uang_makan_harian !== null && Number(existing.uang_makan_harian) > 0)
                ? existing.uang_makan_harian
                : masterMakan,
              kasbon_outstanding: m.kasbon_outstanding ?? existing.kasbon_outstanding ?? 0,
            };
          }
        });
        return next;
      });
    }, 0);

    return () => window.clearTimeout(timer);
  }, [currentMembers, selectedGroup, hasRestoredBuffer]);

  // Simpan perubahan ke LocalStorage secara berkala (Auto-Save Buffer)
  useEffect(() => {
    if (!selectedGroup || Object.keys(attendance).length === 0) return;
    try {
      const payload = {
        tanggal,
        selectedProject,
        selectedGroup,
        keterangan,
        attendance
      };
      localStorage.setItem(BUFFER_KEY, JSON.stringify(payload));
    } catch {
      // ignore quota error
    }
  }, [tanggal, selectedProject, selectedGroup, keterangan, attendance]);

  // Hapus Buffer Lokal & Reset Form
  const handleResetBuffer = useCallback(() => {
    if (!window.confirm('Reset semua isian dan pulihkan ke default master?')) return;
    try {
      localStorage.removeItem(BUFFER_KEY);
    } catch {
      // ignore
    }
    const resetState = {};
    currentMembers.forEach(m => {
      const { harian, lembur, makan } = getWorkerRates(m);
      resetState[m.id] = {
        hadir: true, // Default tercentang
        hari_kerja: 0.0, // Default 0
        lembur_jam: 0.0,
        upah_harian_default: harian,
        upah_lembur_default: lembur,
        uang_makan_harian: makan,
        uang_transport: 0,
        uang_lain: 0,
        pot_kasbon: 0,
        pot_lain: 0,
        kasbon_outstanding: m.kasbon_outstanding ?? 0,
        show_details: false,
      };
    });
    setAttendance(resetState);
    setKeterangan('');
    toast('Isian form berhasil direset ke nilai default master.', 'info');
  }, [currentMembers, toast]);

  // Muat Rincian Isian Draf dari Server (Sumber Kebenaran Server)
  const handleLoadServerDraft = useCallback(() => {
    if (!serverDocStatus?.lines || !serverDocStatus.lines.length) {
      toast('Tidak ada rincian baris draf tersimpan di server untuk dimuat.', 'info');
      return;
    }
    if (serverDocStatus.cost_center) setSelectedProject(serverDocStatus.cost_center);
    if (serverDocStatus.keterangan !== undefined) setKeterangan(serverDocStatus.keterangan);

    setAttendance(prev => {
      const next = { ...prev };
      serverDocStatus.lines.forEach(line => {
        const cur = next[line.member_id] || {};
        next[line.member_id] = {
          ...cur,
          hadir: true,
          hari_kerja: line.hari_kerja || 0,
          lembur_jam: line.lembur_jam || 0,
          upah_harian_default: line.upah_harian_default || cur.upah_harian_default || 0,
          upah_lembur_default: line.upah_lembur_default || cur.upah_lembur_default || 0,
          uang_makan_harian: line.uang_makan_harian || cur.uang_makan_harian || 0,
          uang_transport: line.uang_transport || 0,
          uang_lain: line.uang_lain || 0,
          uang_lain_ket: line.uang_lain_ket || '',
          pot_kasbon: line.pot_kasbon || 0,
          pot_lain: line.pot_lain || 0,
          pot_lain_ket: line.pot_lain_ket || '',
        };
      });
      return next;
    });
    toast(`Draf server (${serverDocStatus.kode}) berhasil dimuat ke layar!`, 'success');
  }, [serverDocStatus, toast]);

  // Buka Draf dari Riwayat untuk Dilanjutkan / Direvisi
  const handleOpenDraftFromHistory = useCallback((d) => {
    if (!d) return;
    setTanggal(d.tanggal);
    if (d.group_id) setSelectedGroup(String(d.group_id));
    if (d.cost_center) setSelectedProject(d.cost_center);
    setActiveTab('input');
    toast(`Membuka draf ${d.kode}. Memeriksa data terbaru dari server...`, 'info');
  }, [toast]);

  // Toggle Hadir:
  // 1. Dicentang: hadir = true. Nilai hari_kerja TIDAK otomatis diisi 1.0! Tetap 0 kecuali diisi manual oleh user.
  // 2. Dilepas: hadir = false. Nilai hari_kerja & lembur direset ke 0.
  const handleToggleHadir = useCallback((memberId) => {
    setAttendance(prev => {
      const cur = prev[memberId] || {};
      const newHadir = !cur.hadir;
      return {
        ...prev,
        [memberId]: {
          ...cur,
          hadir: newHadir,
          hari_kerja: newHadir ? (cur.hari_kerja || 0.0) : 0.0,
          lembur_jam: newHadir ? (cur.lembur_jam || 0.0) : 0.0,
        }
      };
    });
  }, []);

  // Update Field Spesifik per Pekerja
  const updateMemberField = useCallback((memberId, field, val) => {
    setAttendance(prev => {
      const cur = prev[memberId] || {};
      const updated = {
        ...cur,
        [field]: val
      };
      if (field === 'hari_kerja') {
        const num = parseFloat(val) || 0;
        if (num > 0) updated.hadir = true;
      }
      if (field === 'lembur_jam') {
        const num = parseFloat(val) || 0;
        if (num > 0) updated.hadir = true;
      }
      return {
        ...prev,
        [memberId]: updated
      };
    });
  }, []);

  // Toggle Tampilan Rincian (Accordion)
  const toggleDetails = useCallback((memberId) => {
    setAttendance(prev => ({
      ...prev,
      [memberId]: {
        ...(prev[memberId] || {}),
        show_details: !prev[memberId]?.show_details
      }
    }));
  }, []);

  // Mass Actions: Centang Semua / Kosongkan Semua (Libur)
  // "Centang Semua" HANYA mencentang (hadir: true), TIDAK BOLEH memaksakan 1 hari kehadiran!
  // Nilai kuantitas kerja tetap 0 kecuali diubah langsung oleh user.
  const handleSetAll = useCallback((valHadir) => {
    setAttendance(prev => {
      const next = { ...prev };
      currentMembers.forEach(m => {
        const cur = next[m.id] || {};
        next[m.id] = {
          ...cur,
          hadir: valHadir,
          hari_kerja: valHadir ? (cur.hari_kerja || 0.0) : 0.0,
          lembur_jam: valHadir ? (cur.lembur_jam || 0.0) : 0.0,
        };
      });
      return next;
    });
  }, [currentMembers]);

  // Kalkulasi Baris Pekerja (Poin 3: Sebelum & Sesudah Potongan)
  const calcLine = useCallback((att) => {
    if (!att) return { hk: 0, bruto: 0, potongan: 0, bersih: 0, isBillable: false, isNegative: false };
    const hk = parseFloat(att.hari_kerja) || 0;
    const uh = parseFloat(att.upah_harian_default) || 0;
    const lj = parseFloat(att.lembur_jam) || 0;
    const ul = parseFloat(att.upah_lembur_default) || 0;
    const um = parseFloat(att.uang_makan_harian) || 0;
    const ut = parseFloat(att.uang_transport) || 0;
    const ulain = parseFloat(att.uang_lain) || 0;
    const pksb = parseFloat(att.pot_kasbon) || 0;
    const plain = parseFloat(att.pot_lain) || 0;

    const pokok = hk * uh;
    const lembur = lj * ul;
    const makan = hk * um;
    const bruto = pokok + lembur + makan + ut + ulain;
    const potongan = pksb + plain;
    const bersih = bruto - potongan;

    // Pembuktian Transaksi Moneter (Substance over Form):
    // Seseorang sah memiliki transaksi jika bruto > 0, ada potongan kasbon/lain, atau kuantitas kerja terisi > 0
    const isBillable = bruto > 0 || potongan > 0 || hk > 0 || lj > 0;

    return {
      hk, uh, lj, ul, um, ut, ulain, pksb, plain,
      pokok, lembur, makan,
      bruto,
      potongan,
      bersih,
      isBillable,
      isNegative: bersih < 0
    };
  }, []);

  // Kalkulasi Ringkasan Header, Bottom Bar & Tab Rekapitulasi
  const summary = useMemo(() => {
    let countHadir = 0;
    let totalHariKerja = 0;
    let totalLembur = 0;
    let totalPokok = 0;
    let totalUpahLembur = 0;
    let totalMakan = 0;
    let totalTransport = 0;
    let totalLain = 0;
    let totalPotKasbon = 0;
    let totalPotLain = 0;
    let totalBruto = 0;
    let totalPotongan = 0;
    let totalBersih = 0;
    let hasNegative = false;

    currentMembers.forEach(m => {
      const att = attendance[m.id];
      if (!att) return;
      const res = calcLine(att);
      if (res.isBillable) countHadir += 1;
      totalHariKerja += res.hk;
      totalLembur += res.lj;
      totalPokok += res.pokok;
      totalUpahLembur += res.lembur;
      totalMakan += res.makan;
      totalTransport += res.ut;
      totalLain += res.ulain;
      totalPotKasbon += res.pksb;
      totalPotLain += res.plain;
      totalBruto += res.bruto;
      totalPotongan += res.potongan;
      totalBersih += res.bersih;
      if (res.isNegative) hasNegative = true;
    });

    return {
      countHadir,
      totalHariKerja: Math.round(totalHariKerja * 10) / 10,
      totalLembur: Math.round(totalLembur * 10) / 10,
      totalPokok,
      totalUpahLembur,
      totalMakan,
      totalTransport,
      totalLain,
      totalPotKasbon,
      totalPotLain,
      totalBruto,
      totalPotongan,
      totalBersih,
      hasNegative
    };
  }, [currentMembers, attendance, calcLine]);

  // Load History Drafts
  const fetchDrafts = useCallback(async () => {
    try {
      setLoadingDrafts(true);
      const res = await getMyFieldDrafts(20);
      setDrafts(res || []);
    } catch (err) {
      toast(err?.message || 'Gagal memuat riwayat draf', 'error');
    } finally {
      setLoadingDrafts(false);
    }
  }, [toast]);

  useEffect(() => {
    if (activeTab === 'history') {
      // ARCHIVED: fetchDrafts();
      const timer = window.setTimeout(fetchDrafts, 0);
      return () => window.clearTimeout(timer);
    }
  }, [activeTab, fetchDrafts]);

  // Submit Handler
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedProject) {
      toast('Silakan pilih proyek lokasi kerja.', 'error');
      return;
    }
    if (!selectedGroup) {
      toast('Silakan pilih kelompok pekerja.', 'error');
      return;
    }
    if (serverDocStatus?.status === 'Posted') {
      toast('Presensi kelompok ini pada tanggal tersebut sudah DIPOSTING (resmi dibukukan kantor). Dokumen baru tidak dapat diajukan.', 'error');
      return;
    }
    if (summary.hasNegative) {
      toast('Ada pekerja dengan total potongan melebihi pendapatan (nilai minus). Harap sesuaikan.', 'error');
      return;
    }

    const linesPayload = currentMembers
      .map(m => {
        const att = attendance[m.id] || {};
        return {
          member_id: m.id,
          hari_kerja: parseFloat(att.hari_kerja || 0),
          lembur_jam: parseFloat(att.lembur_jam || 0),
          upah_harian_default: parseFloat(att.upah_harian_default || 0),
          upah_lembur_default: parseFloat(att.upah_lembur_default || 0),
          uang_makan_harian: parseFloat(att.uang_makan_harian || 0),
          uang_transport: parseFloat(att.uang_transport || 0),
          uang_lain: parseFloat(att.uang_lain || 0),
          uang_lain_ket: '',
          pot_kasbon: parseFloat(att.pot_kasbon || 0),
          pot_lain: parseFloat(att.pot_lain || 0),
          pot_lain_ket: '',
        };
      })
      .filter(l => l.hari_kerja > 0 || l.lembur_jam > 0 || l.uang_transport > 0 || l.uang_lain > 0 || l.pot_kasbon > 0 || l.pot_lain > 0);

    if (linesPayload.length === 0) {
      toast('Belum ada pekerja dengan transaksi upah atau kehadiran yang terisi.', 'error');
      return;
    }

    try {
      setSubmitting(true);
      const res = await submitFieldUpahDraft({
        tanggal,
        cost_center: selectedProject,
        group_id: parseInt(selectedGroup),
        keterangan: keterangan.trim(),
        lines: linesPayload
      });

      toast(res.message || 'Draf absensi berhasil disimpan.', 'success');
      try {
        localStorage.removeItem(BUFFER_KEY);
      } catch {
        // ignore
      }
      setKeterangan('');
      setActiveTab('history');
    } catch (err) {
      toast(err?.message || 'Gagal mengirim draf absensi', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto pb-28 space-y-4">
      {/* Bar Identitas Pengguna & Navigasi */}
      <div className="bg-surface border border-border rounded-xl p-3 sm:p-4 shadow-sm flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-9 h-9 rounded-full bg-primary/10 text-primary flex items-center justify-center font-bold text-sm shrink-0">
            👷
          </div>
          <div className="min-w-0">
            <div className="font-semibold text-text text-sm truncate flex items-center gap-1.5">
              <span>{user?.nama || 'Petugas Lapangan'}</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-600 dark:text-amber-400 font-medium border border-amber-500/20">
                {user?.role || 'Mandor'}
              </span>
            </div>
            <div className="text-[11px] text-text-muted truncate">
              @{user?.username} {user?.worker_kode ? `• Kode Mandor: ${user.worker_kode}` : ''}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {!isFieldOnly && (
            <button
              type="button"
              onClick={() => navigate('/dashboard')}
              className="px-3 py-1.5 text-xs font-medium rounded-lg border border-border text-text hover:bg-bg-hover transition-colors"
            >
              ← Kembali ke Kantor
            </button>
          )}
          <button
            type="button"
            onClick={logout}
            className="px-3 py-1.5 text-xs font-medium rounded-lg border border-red-200 dark:border-red-900/50 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors"
            title="Keluar dari akun"
          >
            Keluar
          </button>
        </div>
      </div>

      {/* Header Portal Lapangan */}
      <div className="bg-surface border border-border rounded-xl p-4 sm:p-5 shadow-sm space-y-2">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xl">👷</span>
              <h1 className="text-lg sm:text-xl font-bold text-text">Portal Mandor & Lapangan</h1>
            </div>
            <p className="text-xs sm:text-sm text-text-muted mt-0.5">
              Pencatatan absensi, lembur, dan rincian upah harian. Terkunci aman di status <b>DRAF</b>.
            </p>
          </div>
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-warning/15 text-warning border border-warning/30 self-start sm:self-auto">
            Mode Draf Lapangan
          </span>
        </div>

        {/* Tab Navigasi Ramah Sentuhan (3 Tab) */}
        <div className="grid grid-cols-3 gap-1.5 sm:gap-2 pt-2 border-t border-border">
          <button
            type="button"
            onClick={() => setActiveTab('input')}
            className={`py-2.5 px-2 sm:px-3 rounded-lg text-xs sm:text-sm font-semibold transition flex items-center justify-center gap-1.5 min-h-[44px] ${
              activeTab === 'input'
                ? 'bg-primary text-white shadow-sm'
                : 'bg-bg text-text-muted hover:text-text border border-border'
            }`}
          >
            <span>📝</span>
            <span className="truncate">Input Absensi</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('rekap')}
            className={`py-2.5 px-2 sm:px-3 rounded-lg text-xs sm:text-sm font-semibold transition flex items-center justify-center gap-1.5 min-h-[44px] ${
              activeTab === 'rekap'
                ? 'bg-primary text-white shadow-sm'
                : 'bg-bg text-text-muted hover:text-text border border-border'
            }`}
          >
            <span>📊</span>
            <span className="truncate">Rekapitulasi</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('history')}
            className={`py-2.5 px-2 sm:px-3 rounded-lg text-xs sm:text-sm font-semibold transition flex items-center justify-center gap-1.5 min-h-[44px] ${
              activeTab === 'history'
                ? 'bg-primary text-white shadow-sm'
                : 'bg-bg text-text-muted hover:text-text border border-border'
            }`}
          >
            <span>📋</span>
            <span className="truncate">Riwayat Draf</span>
          </button>
        </div>
      </div>

      {/* ── FORM WORKSPACE (INPUT ABSENSI & REKAPITULASI) ─────────────── */}
      {(activeTab === 'input' || activeTab === 'rekap') && (
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* ── TAB 1: FORM INPUT ABSENSI & BIAYA ── */}
          {activeTab === 'input' && (
            <>
              {/* Card Parameter Form (Lokasi & Tanggal) */}
          <Card className="p-4 sm:p-5 space-y-4 border border-border shadow-sm">
            <div className="flex items-center justify-between border-b border-border pb-2">
              <h2 className="text-sm font-bold text-text uppercase tracking-wide text-text-muted">
                1. Lokasi & Tanggal Kerja
              </h2>
              <button
                type="button"
                onClick={handleResetBuffer}
                className="text-[11px] text-text-muted hover:text-danger underline transition"
                title="Hapus isian sementara dan kembalikan ke default master"
              >
                ↺ Kembalikan Isian ke Awal
              </button>
            </div>

            {/* Banner Deteksi Duplikasi Dokumen di Server */}
            {checkingExisting ? (
              <div className="p-2.5 bg-bg border border-border rounded-xl text-text-muted text-xs flex items-center gap-2">
                <span className="animate-spin text-sm">↻</span>
                <span>Memeriksa status dokumen di server...</span>
              </div>
            ) : serverDocStatus?.has_existing ? (
              serverDocStatus.status === 'Posted' ? (
                <div className="p-3.5 bg-rose-500/10 border-2 border-rose-500/40 rounded-xl text-rose-700 dark:text-rose-400 text-xs space-y-1">
                  <div className="font-bold flex items-center gap-1.5 text-sm">
                    <span>🚫</span>
                    <span>Presensi Tanggal Ini Sudah Diposting Kantor ({serverDocStatus.kode})</span>
                  </div>
                  <p className="text-[11px] text-text-muted leading-relaxed">
                    Dokumen presensi kelompok ini pada tanggal <b>{tanggal}</b> sudah disetujui dan dibukukan resmi oleh kantor. Pengajuan klaim baru untuk tanggal ini ditolak untuk mencegah klaim dobel.
                  </p>
                </div>
              ) : (
                <div className="p-3.5 bg-amber-500/10 border-2 border-amber-500/40 rounded-xl text-amber-800 dark:text-amber-300 text-xs space-y-2">
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                    <div className="font-bold flex items-center gap-1.5 text-sm">
                      <span>ℹ️</span>
                      <span>Draf Sudah Ada di Server ({serverDocStatus.kode})</span>
                    </div>
                    {serverDocStatus.lines && serverDocStatus.lines.length > 0 && (
                      <button
                        type="button"
                        onClick={handleLoadServerDraft}
                        className="px-3 py-1.5 rounded-lg text-xs font-bold bg-amber-600 hover:bg-amber-700 text-white shadow-xs transition flex items-center gap-1.5 self-start sm:self-auto active:scale-95"
                        title="Salin rincian yang tersimpan di server ke formulir"
                      >
                        <span>📥</span>
                        <span>Muat Isian dari Server</span>
                      </button>
                    )}
                  </div>
                  <p className="text-[11px] text-text-muted leading-relaxed">
                    Sudah ada draf tersimpan di server untuk tanggal <b>{tanggal}</b> ({serverDocStatus.total_pekerja || 0} pekerja tercatat). Klik <b>Muat Isian dari Server</b> untuk menyalin data sebelumnya, atau kirim untuk memperbarui draf tanpa membuat dokumen ganda.
                  </p>
                </div>
              )
            ) : null}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
              {/* Tanggal */}
              <div>
                <label className="block text-xs font-medium text-text-muted mb-1">
                  Tanggal Absensi <span className="text-danger">*</span>
                </label>
                <input
                  type="date"
                  value={tanggal}
                  onChange={(e) => setTanggal(e.target.value)}
                  required
                  className="w-full px-3 py-2.5 bg-bg border border-border rounded-lg text-text text-sm focus:outline-none focus:ring-2 focus:ring-primary min-h-[44px]"
                />
              </div>

              {/* Proyek */}
              <div>
                <label className="block text-xs font-medium text-text-muted mb-1">
                  Lokasi Proyek <span className="text-danger">*</span>
                </label>
                <select
                  value={selectedProject}
                  onChange={(e) => setSelectedProject(e.target.value)}
                  disabled={loadingMaster}
                  required
                  className="w-full px-3 py-2.5 bg-bg border border-border rounded-lg text-text text-sm focus:outline-none focus:ring-2 focus:ring-primary min-h-[44px]"
                >
                  {projects.map((p) => (
                    <option key={p.kode} value={p.kode}>
                      {p.kode} - {p.nama} {p.lokasi ? `(${p.lokasi})` : ''}
                    </option>
                  ))}
                </select>
              </div>

              {/* Kelompok Pekerja */}
              <div className="sm:col-span-2">
                <label className="block text-xs font-medium text-text-muted mb-1">
                  Kelompok Pekerja / Mandor <span className="text-danger">*</span>
                </label>
                {groups.length === 0 ? (
                  <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-red-600 dark:text-red-400 text-xs">
                    ⚠️ Tidak ada kelompok pekerja aktif yang ditautkan ke akun Anda. Silakan hubungi admin kantor untuk menautkan profil Mandor atau kelompok pekerja.
                  </div>
                ) : (
                  <>
                    <select
                      value={selectedGroup}
                      onChange={(e) => setSelectedGroup(e.target.value)}
                      disabled={loadingMaster || groups.length === 1}
                      required
                      className="w-full px-3 py-2.5 bg-bg border border-border rounded-lg text-text text-sm focus:outline-none focus:ring-2 focus:ring-primary min-h-[44px]"
                    >
                      {groups.map((g) => (
                        <option key={g.id} value={g.id}>
                          {g.nama} ({g.members?.length || 0} Pekerja)
                        </option>
                      ))}
                    </select>
                    {groups.length === 1 && (
                      <p className="text-[11px] text-text-muted mt-1">
                        🔒 Terkunci otomatis ke kelompok yang Anda pimpin.
                      </p>
                    )}
                  </>
                )}
              </div>

              {/* Catatan Pekerjaan */}
              <div className="sm:col-span-2">
                <label className="block text-xs font-medium text-text-muted mb-1">
                  Catatan Pekerjaan Hari Ini (Opsional)
                </label>
                <input
                  type="text"
                  value={keterangan}
                  onChange={(e) => setKeterangan(e.target.value)}
                  placeholder="Contoh: Pengecoran kolom lantai 2, plester dinding utara"
                  className="w-full px-3 py-2.5 bg-bg border border-border rounded-lg text-text text-sm focus:outline-none focus:ring-2 focus:ring-primary min-h-[44px]"
                />
              </div>
            </div>
          </Card>

          {/* Card Daftar Anggota & Biaya */}
          <div className="space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 px-1">
              <div>
                <h2 className="text-sm font-bold text-text">
                  2. Presensi, Lembur & Rincian Upah ({currentMembers.length} Pekerja)
                </h2>
                <p className="text-xs text-text-muted">
                  Centang untuk Hadir, hapus centang untuk Libur. Buka <b>⚙️ Rincian</b> untuk mengubah tarif/kasbon/BBM.
                </p>
              </div>

              {/* Quick Actions (Semua Hadir / Reset) */}
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleSetAll(true)}
                  className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-primary/10 text-primary border border-primary/20 hover:bg-primary/20 transition min-h-[36px]"
                  title="Centang semua pekerja (nilai kerja tetap 0 kecuali diisi)"
                >
                  ✓ Centang Semua
                </button>
                <button
                  type="button"
                  onClick={() => handleSetAll(false)}
                  className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-bg text-text-muted border border-border hover:bg-surface transition min-h-[36px]"
                  title="Lepas centang semua pekerja & kosongkan nilai"
                >
                  Kosongkan (Libur)
                </button>
              </div>
            </div>

            {loadingMaster ? (
              <div className="p-8 text-center text-text-muted bg-surface rounded-xl border border-border">
                Memuat daftar pekerja...
              </div>
            ) : currentMembers.length === 0 ? (
              <div className="p-8 text-center text-text-muted bg-surface rounded-xl border border-border">
                Tidak ada anggota terdaftar di kelompok ini.
              </div>
            ) : (
              <div className="space-y-3">
                {currentMembers.map((member, idx) => {
                  const rates = getWorkerRates(member);
                  const att = attendance[member.id] || {
                    hadir: true,
                    hari_kerja: 0.0,
                    lembur_jam: 0.0,
                    upah_harian_default: rates.harian,
                    upah_lembur_default: rates.lembur,
                    uang_makan_harian: rates.makan,
                    uang_transport: 0,
                    uang_lain: 0,
                    pot_kasbon: 0,
                    pot_lain: 0,
                    kasbon_outstanding: member.kasbon_outstanding || 0,
                    show_details: false,
                  };

                  const res = calcLine(att);

                  return (
                    <div
                      key={member.id}
                      className={`rounded-2xl border transition-all ${
                        res.isBillable
                          ? 'bg-surface border-primary/30 shadow-sm'
                          : 'bg-bg/60 border-border opacity-75'
                      }`}
                    >
                      {/* ── HEADER IDENTITAS PEKERJA ── */}
                      <div className="p-3.5 sm:p-4 border-b border-border/40">
                        <div className="flex items-center justify-between gap-2.5">
                          {/* Checkbox Hadir (Target Sentuh Jempol >= 44px) + Info Pekerja */}
                          <div className="flex items-center gap-3 min-w-0">
                            <label
                              className="flex items-center justify-center w-11 h-11 shrink-0 rounded-xl cursor-pointer hover:bg-primary/10 transition bg-bg border border-border active:scale-95"
                              title={att.hadir ? 'Klik untuk lepas centang (Libur)' : 'Klik untuk centang hadir'}
                            >
                              <input
                                type="checkbox"
                                checked={!!att.hadir}
                                onChange={() => handleToggleHadir(member.id)}
                                className="w-5 h-5 rounded text-primary focus:ring-primary cursor-pointer border-border"
                              />
                            </label>

                            <div className="min-w-0">
                              <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
                                <span className="text-xs text-text-muted font-bold font-mono">
                                  #{idx + 1}
                                </span>
                                <span className={`font-bold text-sm sm:text-base truncate ${res.isBillable ? 'text-text' : 'text-text-muted'}`}>
                                  {member.nama}
                                </span>
                                <span
                                  className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${
                                    member.jabatan === 'Mandor'
                                      ? 'bg-primary/15 text-primary'
                                      : 'bg-border text-text-muted'
                                  }`}
                                >
                                  {member.jabatan || 'Tukang'}
                                </span>
                              </div>

                              {/* Status Hadir & Tarif Master */}
                              <div className="flex flex-wrap items-center gap-2 mt-1 text-[11px] text-text-muted">
                                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                  res.isBillable
                                    ? res.hk > 0
                                      ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30'
                                      : 'bg-blue-500/15 text-blue-700 dark:text-blue-300 border border-blue-500/30'
                                    : 'bg-bg text-text-muted border border-border'
                                }`}>
                                  {res.isBillable 
                                    ? (res.hk > 0 ? `✓ ${res.hk} Hari Hadir` : '⚡ Non-Presensi / BBM')
                                    : '○ Libur (Rp 0)'
                                  }
                                </span>

                                {rates.harian > 0 && (
                                  <span className="font-mono text-[10px] text-text-muted tabular-nums">
                                    Tarif: <b className="text-text">{formatRp(rates.harian)}</b>/hr
                                    {rates.lembur > 0 ? <> • Lembur: <b className="text-text">{formatRp(rates.lembur)}</b>/j</> : ''}
                                  </span>
                                )}
                              </div>
                            </div>
                          </div>

                          {/* Tombol Rincian (40px target, visual dot indicator jika ada modifikasi) */}
                          <button
                            type="button"
                            onClick={() => toggleDetails(member.id)}
                            className={`shrink-0 px-2.5 py-1.5 sm:px-3 sm:py-2 rounded-xl border text-xs font-bold transition flex items-center gap-1.5 min-h-[40px] active:scale-95 ${
                              att.show_details
                                ? 'bg-primary text-white border-primary shadow-sm'
                                : (att.uang_transport > 0 || att.pot_kasbon > 0 || att.uang_lain > 0 || att.pot_lain > 0)
                                  ? 'bg-primary/10 text-primary border-primary/30'
                                  : 'bg-bg text-text-muted border-border hover:bg-surface'
                            }`}
                            title="Buka/Tutup Rincian Biaya & Potongan"
                          >
                            <span>⚙️</span>
                            <span className="hidden sm:inline">Rincian</span>
                            {(att.uang_transport > 0 || att.pot_kasbon > 0 || att.pot_lain > 0) && (
                              <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
                            )}
                          </button>
                        </div>
                      </div>

                      {/* ── KONTROL INPUT LANGSUNG (HARI & LEMBUR) + SUSUNAN RINCI & FORMULA ── */}
                      <div className="p-3.5 sm:p-4 space-y-3">
                        {/* 1. Kotak Pengisian Jelas & Bolder Active State */}
                        <div className="grid grid-cols-2 gap-2.5 sm:gap-4">
                          {/* Input Hari Kerja Langsung */}
                          <div>
                            <div className="flex items-center justify-between mb-1">
                              <label className="text-[11px] font-bold text-text-muted uppercase tracking-wider">
                                Hari Kerja
                              </label>
                              {res.uh > 0 && (
                                <span className="font-mono text-[10px] text-text-muted">
                                  @{formatRp(res.uh)}
                                </span>
                              )}
                            </div>
                            <div className="relative flex items-center">
                              <input
                                type="number"
                                step="0.5"
                                min="0"
                                max="3"
                                inputMode="decimal"
                                value={att.hari_kerja === 0 || !att.hari_kerja ? '' : att.hari_kerja}
                                disabled={!att.hadir}
                                onFocus={(e) => e.target.select()}
                                placeholder="0"
                                onChange={(e) => {
                                  const val = e.target.value === '' ? 0 : parseFloat(e.target.value);
                                  updateMemberField(member.id, 'hari_kerja', isNaN(val) ? 0 : val);
                                }}
                                className={`w-full pl-3 pr-11 py-2.5 bg-surface rounded-xl text-right font-black font-mono tabular-nums text-base sm:text-lg focus:outline-none transition-all shadow-xs ${
                                  Number(att.hari_kerja) > 0
                                    ? 'border-2 border-primary bg-primary/5 text-primary ring-2 ring-primary/20'
                                    : 'border-2 border-border/80 text-text hover:border-border focus:border-primary focus:ring-2 focus:ring-primary/30'
                                } disabled:opacity-30`}
                              />
                              <span className={`absolute right-3 text-xs font-bold pointer-events-none select-none transition-colors ${
                                Number(att.hari_kerja) > 0 ? 'text-primary' : 'text-text-muted'
                              }`}>
                                hari
                              </span>
                            </div>
                          </div>

                          {/* Input Jam Lembur Langsung */}
                          <div>
                            <div className="flex items-center justify-between mb-1">
                              <label className="text-[11px] font-bold text-text-muted uppercase tracking-wider">
                                Jam Lembur
                              </label>
                              {res.ul > 0 && (
                                <span className="font-mono text-[10px] text-text-muted">
                                  @{formatRp(res.ul)}
                                </span>
                              )}
                            </div>
                            <div className="relative flex items-center">
                              <input
                                type="number"
                                step="0.5"
                                min="0"
                                max="24"
                                inputMode="decimal"
                                value={att.lembur_jam === 0 || !att.lembur_jam ? '' : att.lembur_jam}
                                disabled={!att.hadir}
                                onFocus={(e) => e.target.select()}
                                placeholder="0"
                                onChange={(e) => {
                                  const val = e.target.value === '' ? 0 : parseFloat(e.target.value);
                                  updateMemberField(member.id, 'lembur_jam', isNaN(val) ? 0 : val);
                                }}
                                className={`w-full pl-3 pr-11 py-2.5 bg-surface rounded-xl text-right font-black font-mono tabular-nums text-base sm:text-lg focus:outline-none transition-all shadow-xs ${
                                  Number(att.lembur_jam) > 0
                                    ? 'border-2 border-primary bg-primary/5 text-primary ring-2 ring-primary/20'
                                    : 'border-2 border-border/80 text-text hover:border-border focus:border-primary focus:ring-2 focus:ring-primary/30'
                                } disabled:opacity-30`}
                              />
                              <span className={`absolute right-3 text-xs font-bold pointer-events-none select-none transition-colors ${
                                Number(att.lembur_jam) > 0 ? 'text-primary' : 'text-text-muted'
                              }`}>
                                jam
                              </span>
                            </div>
                          </div>
                        </div>

                        {/* 2. Potong Kasbon Hari Ini (Input Bersih Tanpa Menampilkan Saldo/Total Kasbon Kantor) */}
                        <div className="p-2.5 sm:p-3 bg-surface border border-border/80 rounded-xl space-y-1.5">
                          <div className="flex items-center justify-between">
                            <label className="text-[11px] font-bold text-text-muted uppercase tracking-wider">
                              Potong Kasbon Hari Ini
                            </label>
                            {Number(att.pot_kasbon) > 0 && (
                              <button
                                type="button"
                                onClick={() => updateMemberField(member.id, 'pot_kasbon', 0)}
                                className="text-[10px] text-rose-600 hover:underline font-bold"
                                title="Kosongkan potongan kasbon"
                              >
                                ✕ Reset
                              </button>
                            )}
                          </div>
                          <div>
                            <CurrencyInput
                              value={att.pot_kasbon}
                              disabled={!att.hadir}
                              onChange={(val) => updateMemberField(member.id, 'pot_kasbon', val)}
                              placeholder="0"
                            />
                          </div>
                        </div>

                        {/* Baris Ringkasan Bersih Per Pekerja (Tanpa Rumus Matematika) */}
                        <div className="pt-2 px-1 flex items-center justify-between text-xs border-t border-border/50">
                          <div className="text-[11px] text-text-muted font-mono tabular-nums truncate">
                            <span>Tarif: <b>{formatRp(res.uh)}</b>/hr</span>
                            {res.lj > 0 && <span> • Lembur: <b>{formatRp(res.ul)}</b>/j</span>}
                            {res.makan > 0 && <span> • Makan: <b>{formatRp(res.makan)}</b></span>}
                            {res.potongan > 0 && <span className="text-rose-600 font-semibold"> • Potongan: -{formatRp(res.potongan)}</span>}
                          </div>
                          <div className="text-right shrink-0">
                            <span className="text-[10px] text-text-muted uppercase font-bold tracking-wider mr-1.5 hidden sm:inline">Total Upah:</span>
                            <span className={`font-black font-mono tabular-nums text-sm sm:text-base ${
                              res.isNegative
                                ? 'text-rose-600 dark:text-rose-400'
                                : res.isBillable
                                  ? 'text-emerald-600 dark:text-emerald-400'
                                  : 'text-text-muted/60'
                            }`}>
                              {formatRp(res.bersih)}
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* ── ACCORDION RINCIAN TAMBAHAN (INSIDENTIL) ── */}
                      {att.show_details && (
                        <div className="p-3.5 sm:p-4 border-t border-border/80 bg-bg/60 rounded-b-2xl space-y-3">
                          <div className="flex items-center justify-between text-xs font-bold text-text-muted border-b border-border/60 pb-2">
                            <span className="flex items-center gap-1.5 text-text">
                              <span>⚙️</span>
                              <span>Komponen Tambahan ({member.nama})</span>
                            </span>
                            <span className="text-[11px] text-text-muted font-normal">
                              Opsional / Insidentil
                            </span>
                          </div>

                          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 text-xs">
                            {/* Uang Transport / BBM */}
                            <div>
                              <div className="flex items-center justify-between mb-1">
                                <label className="text-text-muted font-semibold text-xs">Uang Transport / BBM</label>
                                {Number(att.uang_transport) > 0 && (
                                  <button
                                    type="button"
                                    onClick={() => updateMemberField(member.id, 'uang_transport', 0)}
                                    className="text-[10px] text-rose-600 hover:underline font-bold"
                                    title="Hapus"
                                  >
                                    ✕ Reset
                                  </button>
                                )}
                              </div>
                              <CurrencyInput
                                value={att.uang_transport}
                                onChange={(val) => updateMemberField(member.id, 'uang_transport', val)}
                                placeholder="0"
                              />
                            </div>

                            {/* Uang Lain-Lain */}
                            <div>
                              <div className="flex items-center justify-between mb-1">
                                <label className="text-text-muted font-semibold text-xs">Tunjangan / Uang Lain</label>
                                {Number(att.uang_lain) > 0 && (
                                  <button
                                    type="button"
                                    onClick={() => updateMemberField(member.id, 'uang_lain', 0)}
                                    className="text-[10px] text-rose-600 hover:underline font-bold"
                                    title="Hapus"
                                  >
                                    ✕ Reset
                                  </button>
                                )}
                              </div>
                              <CurrencyInput
                                value={att.uang_lain}
                                onChange={(val) => updateMemberField(member.id, 'uang_lain', val)}
                                placeholder="0"
                              />
                            </div>

                            {/* Potongan Lain */}
                            <div>
                              <div className="flex items-center justify-between mb-1">
                                <label className="text-text-muted font-semibold text-xs">Potongan Denda / Lain</label>
                                {Number(att.pot_lain) > 0 && (
                                  <button
                                    type="button"
                                    onClick={() => updateMemberField(member.id, 'pot_lain', 0)}
                                    className="text-[10px] text-rose-600 hover:underline font-bold"
                                    title="Hapus"
                                  >
                                    ✕ Reset
                                  </button>
                                )}
                              </div>
                              <CurrencyInput
                                value={att.pot_lain}
                                onChange={(val) => updateMemberField(member.id, 'pot_lain', val)}
                                placeholder="0"
                              />
                            </div>
                          </div>

                          {/* Info Tarif Master Standar Kantor */}
                          <div className="p-2.5 rounded-xl bg-surface border border-border flex flex-wrap items-center justify-between text-[11px] text-text-muted gap-2">
                            <span className="font-medium text-text">Tarif Master Kantor:</span>
                            <div className="flex flex-wrap items-center gap-3 font-mono tabular-nums">
                              <span>Harian: <b className="text-text">{formatRp(rates.harian)}</b></span>
                              <span>•</span>
                              <span>Lembur: <b className="text-text">{formatRp(rates.lembur)}</b>/j</span>
                              <span>•</span>
                              <span>Makan: <b className="text-text">{formatRp(rates.makan)}</b>/hr</span>
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
            </>
          )}

          {/* ── TAB 2: REKAPITULASI HASIL (1 BARIS PER ORANG, READ-ONLY) ── */}
          {activeTab === 'rekap' && (
            <Card className="p-3 sm:p-5 space-y-4 border border-border shadow-sm">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-border pb-3">
                <div>
                  <h2 className="text-base font-bold text-text flex items-center gap-2">
                    <span>📊</span>
                    <span>Rekapitulasi Upah Lapangan</span>
                  </h2>
                  <p className="text-xs text-text-muted mt-0.5">
                    Pemeriksaan hasil akhir per orang (1 baris per orang). Isian data diatur melalui tab <b>Input Absensi</b>.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs px-2.5 py-1 rounded-full font-mono font-bold bg-primary/10 text-primary border border-primary/20">
                    {summary.countHadir} dari {currentMembers.length} Hadir
                  </span>
                </div>
              </div>

              {/* Ringkasan Parameter Dokumen */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs bg-bg p-3 rounded-xl border border-border">
                <div>
                  <span className="text-text-muted block text-[11px]">Tanggal:</span>
                  <span className="font-bold text-text font-mono">{tanggal || '-'}</span>
                </div>
                <div>
                  <span className="text-text-muted block text-[11px]">Proyek:</span>
                  <span className="font-bold text-text truncate block">{selectedProject || '-'}</span>
                </div>
                <div>
                  <span className="text-text-muted block text-[11px]">Kelompok:</span>
                  <span className="font-bold text-text truncate block">{currentGroupObj?.nama || '-'}</span>
                </div>
                <div>
                  <span className="text-text-muted block text-[11px]">Status:</span>
                  <span className="font-bold text-amber-600 dark:text-amber-400">DRAF LAPANGAN</span>
                </div>
              </div>

              {/* Ringkasan Statistik Moneter Kelompok (Quick Cards) */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                <div className="p-3 bg-surface border border-border rounded-xl">
                  <span className="text-[10px] text-text-muted uppercase font-bold tracking-wider block">Total Kehadiran</span>
                  <div className="font-bold text-base text-text mt-0.5">
                    {summary.countHadir} Orang
                    <span className="text-xs text-text-muted font-normal ml-1">({summary.totalHariKerja} HK)</span>
                  </div>
                </div>
                <div className="p-3 bg-surface border border-border rounded-xl">
                  <span className="text-[10px] text-text-muted uppercase font-bold tracking-wider block">Total Upah Bruto</span>
                  <div className="font-bold text-base text-text mt-0.5 font-mono tabular-nums">
                    {formatRp(summary.totalBruto)}
                  </div>
                </div>
                <div className="p-3 bg-surface border border-border rounded-xl">
                  <span className="text-[10px] text-text-muted uppercase font-bold tracking-wider block">Total Potongan</span>
                  <div className="font-bold text-base text-rose-600 dark:text-rose-400 mt-0.5 font-mono tabular-nums">
                    -{formatRp(summary.totalPotongan)}
                    {summary.totalPotKasbon > 0 && (
                      <span className="text-[11px] text-amber-600 block font-normal">Pot. Kasbon: -{formatRp(summary.totalPotKasbon)}</span>
                    )}
                  </div>
                </div>
                <div className="p-3 bg-surface border border-border rounded-xl">
                  <span className="text-[10px] text-text-muted uppercase font-bold tracking-wider block">Total Bersih (Nett)</span>
                  <div className="font-black text-base sm:text-lg text-emerald-600 dark:text-emerald-400 mt-0.5 font-mono tabular-nums">
                    {formatRp(summary.totalBersih)}
                  </div>
                </div>
              </div>

              {/* Tabel Rekapitulasi Baris Rapi (1 Baris Per Orang - Read-Only) */}
              {currentMembers.length === 0 ? (
                <div className="py-12 text-center text-text-muted space-y-2">
                  <span className="text-3xl block">👷</span>
                  <p className="text-sm font-medium">Pilih kelompok pekerja di Tab Input Absensi terlebih dahulu.</p>
                </div>
              ) : (
                <div className="overflow-x-auto border border-border rounded-xl">
                  <table className="w-full text-xs" style={{ minWidth: '1040px' }}>
                    <thead className="bg-bg text-text-muted font-bold uppercase tracking-wider border-b border-border text-[11px]">
                      <tr>
                        <th className="py-2.5 px-3 text-center w-10">No</th>
                        <th className="py-2.5 px-3 text-left">Nama Pekerja</th>
                        <th className="py-2.5 px-2 text-center w-16">Hadir</th>
                        <th className="py-2.5 px-2 text-center w-16">Lembur</th>
                        <th className="py-2.5 px-3 text-right">Upah Pokok</th>
                        <th className="py-2.5 px-3 text-right">Upah Lembur</th>
                        <th className="py-2.5 px-3 text-right">Uang Makan</th>
                        <th className="py-2.5 px-3 text-right">Transport</th>
                        <th className="py-2.5 px-3 text-right">Tunj. Lain</th>
                        <th className="py-2.5 px-3 text-right bg-primary/5 text-primary">Total Bruto</th>
                        <th className="py-2.5 px-3 text-right">Pot. Kasbon</th>
                        <th className="py-2.5 px-3 text-right">Pot. Lain</th>
                        <th className="py-2.5 px-3 text-right w-36">Total Bersih (Nett)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {currentMembers.map((m, idx) => {
                        const att = attendance[m.id];
                        const res = calcLine(att);
                        const isHadir = res.isBillable;

                        return (
                          <tr
                            key={m.id}
                            className={`transition-colors font-mono tabular-nums ${
                              !isHadir
                                ? 'bg-bg/40 opacity-40 hover:opacity-75'
                                : idx % 2 === 0
                                  ? 'bg-surface hover:bg-bg-hover'
                                  : 'bg-bg/20 hover:bg-bg-hover'
                            }`}
                          >
                            <td className="py-2.5 px-3 text-center text-text-muted font-sans text-xs">
                              {idx + 1}
                            </td>
                            <td className="py-2.5 px-3 font-sans text-left">
                              <div className="font-bold text-text text-xs">{m.nama}</div>
                              <div className="text-[10px] text-text-muted">{m.jabatan || 'Tukang'} • @{formatRp(res.uh)}</div>
                            </td>
                            <td className="py-2.5 px-2 text-center">
                              <span className={res.hk > 0 ? 'font-bold text-text' : 'text-text-muted/60'}>
                                {res.hk > 0 ? `${res.hk} hr` : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-2 text-center">
                              <span className={res.lj > 0 ? 'font-bold text-text' : 'text-text-muted/60'}>
                                {res.lj > 0 ? `${res.lj} j` : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              <span className={res.pokok > 0 ? 'text-text font-medium' : 'text-text-muted/60'}>
                                {res.pokok > 0 ? formatRp(res.pokok) : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              <span className={res.lembur > 0 ? 'text-text font-medium' : 'text-text-muted/60'}>
                                {res.lembur > 0 ? formatRp(res.lembur) : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              <span className={res.makan > 0 ? 'text-text font-medium' : 'text-text-muted/60'}>
                                {res.makan > 0 ? formatRp(res.makan) : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              <span className={res.ut > 0 ? 'text-text font-medium' : 'text-text-muted/60'}>
                                {res.ut > 0 ? formatRp(res.ut) : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              <span className={res.ulain > 0 ? 'text-text font-medium' : 'text-text-muted/60'}>
                                {res.ulain > 0 ? formatRp(res.ulain) : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-3 text-right bg-primary/5 font-bold text-text">
                              {res.bruto > 0 ? formatRp(res.bruto) : '-'}
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              <span className={res.pksb > 0 ? 'text-rose-600 dark:text-rose-400 font-bold' : 'text-text-muted/60'}>
                                {res.pksb > 0 ? `-${formatRp(res.pksb)}` : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              <span className={res.plain > 0 ? 'text-rose-600 dark:text-rose-400 font-bold' : 'text-text-muted/60'}>
                                {res.plain > 0 ? `-${formatRp(res.plain)}` : '-'}
                              </span>
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              <span className={`font-black text-xs sm:text-sm ${
                                res.isNegative
                                  ? 'text-rose-600 dark:text-rose-400'
                                  : isHadir
                                    ? 'text-emerald-600 dark:text-emerald-400'
                                    : 'text-text-muted/40'
                              }`}>
                                {formatRp(res.bersih)}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                    {/* Footer Total Kelompok */}
                    <tfoot className="bg-bg text-text font-bold font-mono tabular-nums border-t-2 border-border text-xs">
                      <tr>
                        <td colSpan={2} className="py-3 px-3 text-left font-sans">
                          TOTAL ({summary.countHadir} Hadir)
                        </td>
                        <td className="py-3 px-2 text-center">
                          {summary.totalHariKerja > 0 ? `${summary.totalHariKerja} hr` : '-'}
                        </td>
                        <td className="py-3 px-2 text-center">
                          {summary.totalLembur > 0 ? `${summary.totalLembur} j` : '-'}
                        </td>
                        <td className="py-3 px-3 text-right">
                          {formatRp(summary.totalPokok)}
                        </td>
                        <td className="py-3 px-3 text-right">
                          {formatRp(summary.totalUpahLembur)}
                        </td>
                        <td className="py-3 px-3 text-right">
                          {formatRp(summary.totalMakan)}
                        </td>
                        <td className="py-3 px-3 text-right">
                          {formatRp(summary.totalTransport)}
                        </td>
                        <td className="py-3 px-3 text-right">
                          {formatRp(summary.totalLain)}
                        </td>
                        <td className="py-3 px-3 text-right bg-primary/5 text-primary font-black">
                          {formatRp(summary.totalBruto)}
                        </td>
                        <td className="py-3 px-3 text-right text-rose-600 dark:text-rose-400">
                          {summary.totalPotKasbon > 0 ? `-${formatRp(summary.totalPotKasbon)}` : 'Rp 0'}
                        </td>
                        <td className="py-3 px-3 text-right text-rose-600 dark:text-rose-400">
                          {summary.totalPotLain > 0 ? `-${formatRp(summary.totalPotLain)}` : 'Rp 0'}
                        </td>
                        <td className="py-3 px-3 text-right text-emerald-600 dark:text-emerald-400 font-black text-sm sm:text-base">
                          {formatRp(summary.totalBersih)}
                        </td>
                      </tr>
                    </tfoot>
                  </table>
                </div>
              )}
            </Card>
          )}

          {/* Sticky Bottom Summary Bar */}
          <div className="fixed bottom-0 left-0 right-0 z-40 bg-surface/95 backdrop-blur-md border-t border-border p-3 sm:p-4 shadow-2xl">
            <div className="max-w-3xl mx-auto flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              {/* Kolom Angka Ringkasan */}
              <div className="grid grid-cols-4 sm:flex sm:items-center gap-2 sm:gap-4 text-center sm:text-left">
                {/* Total Hadir */}
                <div>
                  <span className="block text-[10px] text-text-muted uppercase font-bold tracking-wider">Hadir</span>
                  <span className="font-black text-sm sm:text-base text-text font-mono tabular-nums">
                    {summary.countHadir} Org
                  </span>
                </div>

                <div className="hidden sm:block h-7 w-px bg-border" />

                {/* Subtotal Sebelum Potongan (Bruto) */}
                <div>
                  <span className="block text-[10px] text-text-muted uppercase font-bold tracking-wider">Bruto</span>
                  <span className="font-bold text-xs sm:text-sm text-text font-mono tabular-nums tracking-tight">
                    {formatRp(summary.totalBruto)}
                  </span>
                </div>

                <div className="hidden sm:block h-7 w-px bg-border" />

                {/* Total Potongan */}
                <div>
                  <span className="block text-[10px] text-text-muted uppercase font-bold tracking-wider">Potongan</span>
                  <span className="font-bold text-xs sm:text-sm text-rose-600 dark:text-rose-400 font-mono tabular-nums tracking-tight">
                    -{formatRp(summary.totalPotongan)}
                  </span>
                </div>

                <div className="hidden sm:block h-7 w-px bg-border" />

                {/* Total Lembur Jam */}
                <div>
                  <span className="block text-[10px] text-text-muted uppercase font-bold tracking-wider">Lembur</span>
                  <span className="font-bold text-xs sm:text-sm text-text font-mono tabular-nums tracking-tight">
                    {summary.totalLembur} Jam
                  </span>
                </div>
              </div>

              {/* Total Bersih & Tombol Submit */}
              <div className="flex items-center justify-between sm:justify-end gap-3 pt-2 sm:pt-0 border-t sm:border-t-0 border-border">
                <div className="text-right">
                  <span className="block text-[10px] text-text-muted uppercase font-bold tracking-wider">Total Bersih</span>
                  <span className={`font-black text-base sm:text-xl font-mono tabular-nums tracking-tight ${
                    summary.hasNegative
                      ? 'text-rose-600 dark:text-rose-400'
                      : summary.totalBersih > 0
                        ? 'text-emerald-600 dark:text-emerald-400'
                        : 'text-text-muted'
                  }`}>
                    {formatRp(summary.totalBersih)}
                  </span>
                </div>

                <Button
                  type="submit"
                  disabled={submitting || summary.countHadir === 0 || summary.hasNegative || serverDocStatus?.status === 'Posted'}
                  className={`py-3 px-5 sm:px-6 text-sm sm:text-base font-bold min-h-[48px] rounded-xl flex items-center gap-2 shadow-lg active:scale-95 transition ${
                    serverDocStatus?.status === 'Posted'
                      ? 'opacity-50 cursor-not-allowed bg-border text-text-muted'
                      : ''
                  }`}
                >
                  {submitting ? (
                    <>
                      <svg className="animate-spin h-4 w-4 text-white" viewBox="0 0 24 24" fill="none">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                      </svg>
                      <span>Menyimpan...</span>
                    </>
                  ) : serverDocStatus?.status === 'Posted' ? (
                    <>
                      <span>🚫 Sudah Diposting Kantor</span>
                    </>
                  ) : serverDocStatus?.status === 'Draft' ? (
                    <>
                      <span>Perbarui Draf Lapangan</span>
                      <span>➔</span>
                    </>
                  ) : (
                    <>
                      <span>Kirim Draf Lapangan</span>
                      <span>➔</span>
                    </>
                  )}
                </Button>
              </div>
            </div>
          </div>
        </form>
      )}

      {/* ── TAB 3: RIWAYAT DRAF TERKIRIM ──────────────────────────────── */}
      {activeTab === 'history' && (
        <Card className="p-4 sm:p-5 space-y-4 border border-border shadow-sm">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <div>
              <h2 className="text-base font-bold text-text">Riwayat Draf Yang Telah Dikirim</h2>
              <p className="text-xs text-text-muted">
                Daftar absensi berstatus <b>DRAF</b> yang menunggu pemeriksaan dan posting oleh staf kantor.
              </p>
            </div>
            <button
              type="button"
              onClick={fetchDrafts}
              disabled={loadingDrafts}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-bg border border-border text-text hover:bg-surface transition min-h-[38px]"
            >
              {loadingDrafts ? 'Memuat...' : '↻ Segarkan'}
            </button>
          </div>

          {loadingDrafts ? (
            <div className="py-12 text-center text-text-muted text-sm">
              Memuat riwayat draf lapangan...
            </div>
          ) : drafts.length === 0 ? (
            <div className="py-12 text-center text-text-muted space-y-2">
              <span className="text-3xl block">📋</span>
              <p className="text-sm font-medium">Belum ada draf absensi yang terkirim.</p>
              <button
                type="button"
                onClick={() => setActiveTab('input')}
                className="mt-2 text-xs font-bold text-primary hover:underline"
              >
                + Mulai Input Absensi Baru
              </button>
            </div>
          ) : (
            <div className="space-y-3">
              {drafts.map((d) => (
                <div
                  key={d.kode}
                  className="p-4 bg-bg border border-border rounded-xl space-y-2 shadow-sm hover:border-primary/40 transition"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1.5">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-sm text-text font-mono">{d.kode}</span>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-warning/15 text-warning border border-warning/30">
                        {d.status}
                      </span>
                    </div>
                    <span className="text-xs text-text-muted">
                      Tanggal Kerja: <b className="text-text">{d.tanggal}</b>
                    </span>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs pt-1">
                    <div>
                      <span className="text-text-muted block">Proyek:</span>
                      <span className="font-semibold text-text">{d.cost_center}</span>
                    </div>
                    <div>
                      <span className="text-text-muted block">Kelompok:</span>
                      <span className="font-semibold text-text">{d.group_nama}</span>
                    </div>
                    <div>
                      <span className="text-text-muted block">Pekerja Hadir:</span>
                      <span className="font-semibold text-primary">{d.total_pekerja} Orang</span>
                    </div>
                  </div>

                  {d.keterangan && (
                    <div className="text-xs bg-surface p-2 rounded-lg border border-border text-text-muted">
                      {d.keterangan}
                    </div>
                  )}

                  <div className="flex items-center justify-between text-[11px] text-text-muted pt-2 border-t border-border/50 gap-2">
                    <div className="min-w-0 truncate">
                      <span>Pengirim: <b>{d.created_by}</b></span>
                      <span className="mx-1">•</span>
                      <span><i>Menunggu Review Kantor</i></span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleOpenDraftFromHistory(d)}
                      className="px-2.5 py-1 rounded-lg text-xs font-bold bg-primary text-white hover:bg-primary/90 transition flex items-center gap-1 shrink-0 active:scale-95 shadow-xs"
                      title="Buka dan muat draf ini ke formulir input"
                    >
                      <span>✏️</span>
                      <span>Buka / Edit Draf</span>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
