// [FULL FROZEN FILE] - KUNCIMODUL 2026-07-25 (Node Identity Integrity) — UI Enhanced v2
import { formatRupiah } from '../utils/format';
import { useCallback, useState, useEffect } from 'react';
import { Card, Button, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import AnnualClosingTab from '../components/periods/AnnualClosingTab';

export default function TutupBukuPage() {
  const { toast } = useToast();
  const [activeTab, setActiveTab] = useState('monthly'); // 'monthly' | 'annual'
  const [periods, setPeriods] = useState([]);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(null); // 'init', 'lock-2026-01', dll
  const [message, setMessage] = useState({ type: '', text: '', blockers: [] });
  
  // Form Init (Buka Periode Awal Bulan)
  const [initData, setInitData] = useState({ periode: '', notes: '' });

  // Modal Alasan Pembukaan / Penolakan Kunci (Buka Kembali / Tolak)
  const [unlockModal, setUnlockModal] = useState({
    isOpen: false,
    periode: '',
    status: '',
    reason: ''
  });

  // Modal Detail Checklist / Pra-Syarat Audit
  const [checklistModal, setChecklistModal] = useState({
    isOpen: false,
    loading: false,
    periode: '',
    data: null,
    error: null
  });

  // Modal Transparansi Status Hasil Aksi (Mencegah Ketidakjelasan Status Penutupan)
  const [resultModal, setResultModal] = useState({
    isOpen: false,
    type: 'success', // 'success' | 'error' | 'info'
    title: '',
    message: '',
    subtext: '',
    blockers: []
  });

  const showMessage = useCallback((type, text, blockers = []) => {
    setMessage({ type, text, blockers });
    if (type === 'success') {
      toast(text, 'success');
      setTimeout(() => setMessage({ type: '', text: '', blockers: [] }), 7000);
    } else {
      toast(text, 'error');
    }
  }, [toast]);

  const clearMessage = useCallback(() => {
    setMessage({ type: '', text: '', blockers: [] });
  }, []);

  const fetchPeriods = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/periods/', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('gl_token')}` }
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Gagal memuat periode');
      setPeriods(data.data || []);
    } catch (err) {
      showMessage('error', err.message);
    } finally {
      setLoading(false);
    }
  }, [showMessage]);

  useEffect(() => {
    const timer = window.setTimeout(fetchPeriods, 0);
    return () => window.clearTimeout(timer);
  }, [fetchPeriods]);

  // Cek detail checklist kelayakan via /api/periods/status
  const handleInspectChecklist = async (periode) => {
    setChecklistModal({
      isOpen: true,
      loading: true,
      periode,
      data: null,
      error: null
    });
    try {
      const res = await fetch(`/api/periods/status?periode=${periode}`, {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('gl_token')}` }
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Gagal memeriksa checklist periode');
      setChecklistModal(prev => ({ ...prev, loading: false, data }));
    } catch (err) {
      setChecklistModal(prev => ({ ...prev, loading: false, error: err.message }));
      toast(err.message, 'error');
    }
  };

  const handleInit = async (e) => {
    e.preventDefault();
    if (!initData.periode) return;

    setActionLoading('init');
    clearMessage();
    try {
      const payload = { ...initData };
      const res = await fetch('/api/periods/init', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('gl_token')}`
        },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Gagal inisiasi periode');
      
      const successMsg = data.message || `Periode ${initData.periode} berhasil dibuka.`;
      showMessage('success', successMsg);
      setResultModal({
        isOpen: true,
        type: 'success',
        title: '🟢 Periode Baru Terbuka (Status: OPEN)',
        message: successMsg,
        subtext: 'Buku transaksi untuk bulan ini aktif dan siap menerima pencatatan harian.',
        blockers: []
      });
      setInitData({ periode: '', notes: '' });
      fetchPeriods();
    } catch (err) {
      showMessage('error', err.message);
      setResultModal({
        isOpen: true,
        type: 'error',
        title: '❌ Gagal Membuka Periode',
        message: err.message || 'Gagal inisiasi periode.',
        subtext: 'Silakan periksa apakah periode ini sudah ada sebelumnya atau format tanggal tidak sesuai.',
        blockers: []
      });
    } finally {
      setActionLoading(null);
    }
  };

  const handleAction = async (periode, actionStr, customReason = null) => {
    // actionStr: 'lock', 'approve', 'unlock'
    const reasonToSend = customReason !== null ? customReason : unlockModal.reason;

    if (actionStr === 'unlock' && !reasonToSend.trim()) {
      showMessage('error', 'Alasan pembukaan kembali atau penolakan wajib diisi.');
      return;
    }

    const confirmMsg = actionStr === 'lock' 
      ? `Ajukan kunci periode ${periode} untuk persetujuan pimpinan (Owner)?\n\nSetelah diajukan, transaksi pada bulan ini dibekukan sementara hingga disetujui.` 
      : actionStr === 'approve' 
      ? `Setujui penguncian permanen periode ${periode}?\n\nPastikan periode bulan sebelumnya sudah berstatus LOCKED.` 
      : `Buka kembali periode ${periode}? Ini memerlukan alasan tertulis resmi.`;
      
    if (!window.confirm(confirmMsg)) return;

    setActionLoading(`${actionStr}-${periode}`);
    clearMessage();
    try {
      const res = await fetch(`/api/periods/${periode}/${actionStr}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('gl_token')}`
        },
        body: actionStr === 'unlock' ? JSON.stringify({ unlock_reason: reasonToSend }) : '{}'
      });
      const data = await res.json();
      if (!res.ok) {
        // Parse error message and any structured blockers
        let detail = data.detail || `Gagal melakukan aksi ${actionStr}`;
        let parsedBlockers = [];
        if (detail.includes('Syarat tutup periode belum terpenuhi:')) {
          const parts = detail.split('Syarat tutup periode belum terpenuhi:');
          detail = 'Persyaratan Tutup Buku Belum Terpenuhi:';
          if (parts[1]) {
            parsedBlockers = parts[1].split(';').map(s => s.trim()).filter(Boolean);
          }
        } else if (detail.includes('Integritas Ditolak:') || detail.includes('Prosedur Tutup Buku:') || detail.includes('Prosedur Buka Buku:')) {
          const cleanDetail = detail.replace('Integritas Ditolak:', '').replace('Prosedur Tutup Buku:', '').replace('Prosedur Buka Buku:', '').trim();
          detail = 'Prosedur Penutupan Belum Terpenuhi:';
          parsedBlockers = [cleanDetail];
        } else {
          parsedBlockers = [detail];
        }
        throw { message: detail, blockers: parsedBlockers };
      }
      
      const successMsg = data.message || `Aksi ${actionStr} untuk periode ${periode} berhasil dijalankan.`;
      showMessage('success', successMsg);

      let resTitle = '';
      let resSubtext = '';
      let resType = 'success';

      if (actionStr === 'lock') {
        resType = 'info';
        resTitle = '📋 Pengajuan Kunci Terkirim (Status: PENDING APPROVAL)';
        resSubtext = 'Pembukuan bulan ini sekarang dibekukan sementara. Buku BELUM resmi tertutup (LOCKED). Untuk menutup buku secara permanen, silakan otorisasi via tombol "Approve (LOCKED)".';
      } else if (actionStr === 'approve') {
        resType = 'success';
        resTitle = '🔒 Buku Resmi Tertutup Permanen (Status: LOCKED)';
        resSubtext = 'Pembukuan periode ini telah disetujui dan RESMI DIKUNCI PERMANEN. Tidak ada transaksi yang dapat ditambah atau diedit lagi untuk periode ini.';
      } else if (actionStr === 'unlock') {
        resType = 'info';
        resTitle = '🔓 Periode Berhasil Dibuka Kembali (Status: OPEN)';
        resSubtext = 'Status periode kembali OPEN. Alasan audit telah dicatat resmi ke dalam sistem.';
      }

      setResultModal({
        isOpen: true,
        type: resType,
        title: resTitle,
        message: successMsg,
        subtext: resSubtext,
        blockers: []
      });

      if (actionStr === 'unlock') {
        setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' });
      }
      if (checklistModal.isOpen) {
        setChecklistModal(prev => ({ ...prev, isOpen: false }));
      }
      fetchPeriods();
    } catch (err) {
      showMessage('error', err.message || 'Terjadi kesalahan sistem', err.blockers || []);
      setResultModal({
        isOpen: true,
        type: 'error',
        title: '❌ Penutupan / Aksi Periode Terhalang',
        message: err.message || 'Gagal memproses aksi.',
        subtext: 'Prosedur tutup buku mewajibkan seluruh transaksi dan persyaratan periode diselesaikan sebelum dapat ditutup.',
        blockers: err.blockers && err.blockers.length > 0 ? err.blockers : [err.message || 'Terjadi kesalahan sistem']
      });
    } finally {
      setActionLoading(null);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'OPEN': 
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--color-green-light)] text-[var(--color-green)] text-xs font-semibold border border-[var(--color-green)]/30 shadow-sm">
            <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-green)] animate-pulse"></span>
            OPEN (Terbuka)
          </span>
        );
      case 'PENDING_APPROVAL': 
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] text-xs font-semibold border border-[var(--color-amber)]/40 shadow-sm">
            <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-amber)]"></span>
            PENDING APPROVAL (Menunggu Otorisasi)
          </span>
        );
      case 'LOCKED': 
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--color-red-light)] text-[var(--color-red)] text-xs font-semibold border border-[var(--color-red)]/30 shadow-sm">
            <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-red)]"></span>
            LOCKED (Terkunci Permanen)
          </span>
        );
      default: 
        return <span className="px-2.5 py-1 rounded bg-[var(--color-bg-hover)] text-[var(--color-text)] text-xs">{status}</span>;
    }
  };

/* ==============================================================================
   * [CONSOLIDATED TO src/utils/format]
   * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
   * const formatRupiah = (num) => {
   *   return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0 }).format(num || 0);
   * };
   * ============================================================================== */

  return (
    <div className="space-y-6 p-4 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-end border-b border-[var(--color-border)] pb-4 gap-2">
        <div>
          <h2 className="text-2xl font-bold text-[var(--color-text)] flex items-center gap-2">
            <span>🔒</span> Tutup Buku & Periode Akuntansi
          </h2>
          <p className="text-sm text-[var(--color-muted)] mt-1">
            Modul Manajemen Periode Akuntansi & Otorisasi Penutupan Buku (FIN-09)
          </p>
        </div>
        <div className="flex gap-2">
          {activeTab === 'monthly' && (
            <Button variant="secondary" onClick={fetchPeriods} loading={loading} disabled={loading} className="text-xs">
              🔄 Refresh Status
            </Button>
          )}
        </div>
      </div>

      {/* Tab Navigation: Tutup Buku Bulanan vs Tutup Buku Tahunan */}
      <div className="flex border-b border-[var(--color-border)] gap-2">
        <button
          type="button"
          onClick={() => setActiveTab('monthly')}
          className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === 'monthly'
              ? 'border-[var(--color-blue)] text-[var(--color-blue)]'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          Tutup Buku Bulanan
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('annual')}
          className={`px-4 py-2.5 text-sm font-semibold border-b-2 transition-colors ${
            activeTab === 'annual'
              ? 'border-[var(--color-blue)] text-[var(--color-blue)]'
              : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          Tutup Buku Tahunan
        </button>
      </div>

      {activeTab === 'annual' ? (
        <AnnualClosingTab periods={periods} onClosingChanged={fetchPeriods} />
      ) : (
        <>
          {/* Visual Pipeline Banner: 4 Langkah Alur Tutup Buku */}
      <Card className="p-4 bg-gradient-to-r from-[var(--color-bg)] via-[var(--color-card)] to-[var(--color-bg)] border border-[var(--color-border)]">
        <div className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider mb-3">
          🗺️ Alur & Tahapan Penutupan Buku (Dual Approval Workflow):
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <div className="p-3 rounded-lg border border-[var(--color-green)]/30 bg-[var(--color-green-light)]/20">
            <div className="font-bold text-[var(--color-green)] flex items-center gap-1.5 mb-1">
              <span className="w-5 h-5 rounded-full bg-[var(--color-green)] text-white flex items-center justify-center text-[10px]">1</span>
              Awal Bulan: Buka Periode
            </div>
            <p className="text-[11px] text-[var(--color-muted)]">
              Status <strong className="text-[var(--color-green)]">OPEN</strong>. Membuka kalender pembukuan baru agar transaksi harian dapat dicatat.
            </p>
          </div>

          <div className="p-3 rounded-lg border border-[var(--color-blue)]/30 bg-[var(--color-blue-light)]/20">
            <div className="font-bold text-[var(--color-blue)] flex items-center gap-1.5 mb-1">
              <span className="w-5 h-5 rounded-full bg-[var(--color-blue)] text-white flex items-center justify-center text-[10px]">2</span>
              Akhir Bulan: Ajukan Kunci
            </div>
            <p className="text-[11px] text-[var(--color-muted)]">
              Dilakukan oleh Staf Akuntansi. Sistem mengaudit kelayakan (13 checklist + N-1 LOCKED). Transaksi dibekukan sementara.
            </p>
          </div>

          <div className="p-3 rounded-lg border border-[var(--color-amber)]/30 bg-[var(--color-amber-light)]/20">
            <div className="font-bold text-[var(--color-amber-dark)] flex items-center gap-1.5 mb-1">
              <span className="w-5 h-5 rounded-full bg-[var(--color-amber)] text-white flex items-center justify-center text-[10px]">3</span>
              Otorisasi: Approve / Tolak
            </div>
            <p className="text-[11px] text-[var(--color-muted)]">
              Dilakukan oleh <strong className="text-[var(--color-amber-dark)]">Owner / Pimpinan</strong>. Pemohon kunci dilarang meng-approve kuncinya sendiri.
            </p>
          </div>

          <div className="p-3 rounded-lg border border-[var(--color-red)]/30 bg-[var(--color-red-light)]/20">
            <div className="font-bold text-[var(--color-red)] flex items-center gap-1.5 mb-1">
              <span className="w-5 h-5 rounded-full bg-[var(--color-red)] text-white flex items-center justify-center text-[10px]">4</span>
              Terkunci Permanen
            </div>
            <p className="text-[11px] text-[var(--color-muted)]">
              Status <strong className="text-[var(--color-red)]">LOCKED</strong>. Pembukuan bulan ini resmi ditutup permanen untuk laporan audit.
            </p>
          </div>
        </div>
      </Card>

      {/* Persistent Notification Banner */}
      {message.text && (
        <div className={`p-4 rounded-lg text-sm border relative shadow-md ${
          message.type === 'error' 
            ? 'bg-[var(--color-red-light)] text-[var(--color-red)] border-[var(--color-red)]/40' 
            : 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/40'
        }`}>
          <div className="flex justify-between items-start">
            <div className="flex items-start gap-2.5">
              <span className="text-lg mt-[-2px]">{message.type === 'error' ? '❌' : '✅'}</span>
              <div>
                <strong className="block font-semibold">{message.text}</strong>
                {message.blockers && message.blockers.length > 0 && (
                  <div className="mt-2 text-xs bg-[var(--color-bg)]/80 p-3 rounded border border-[var(--color-red)]/20 text-[var(--color-text)]">
                    <span className="font-bold text-[var(--color-red)] block mb-1.5">Rincian Kendala yang Harus Diselesaikan:</span>
                    <ul className="list-disc pl-4 space-y-1">
                      {message.blockers.map((b, i) => (
                        <li key={i} className="leading-relaxed">{b}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
            <button 
              onClick={clearMessage}
              className="text-[var(--color-muted)] hover:text-[var(--color-text)] font-bold text-base px-2 py-0.5 rounded"
              title="Tutup Notifikasi"
            >
              ✕
            </button>
          </div>
        </div>
      )}

      {/* Form Inisiasi (Buka Masuk Awal Bulan) */}
      <Card className="p-4">
        <h3 className="text-sm font-bold text-[var(--color-text)] uppercase tracking-wider mb-3 border-b border-[var(--color-border)] pb-2 flex items-center justify-between">
          <span>➕ Inisiasi Periode Baru (Buka Masuk Awal Bulan)</span>
          <span className="text-[11px] font-normal text-[var(--color-muted)] normal-case">
            Membuka pintu pencatatan transaksi untuk bulan baru (Status: OPEN)
          </span>
        </h3>
        <form onSubmit={handleInit} className="flex flex-col sm:flex-row gap-4 items-end w-full">
          <fieldset disabled={actionLoading === 'init'} className="flex flex-col sm:flex-row gap-4 items-end border-none p-0 m-0 w-full">
            <div className="w-full sm:w-56">
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Pilih Bulan & Tahun (YYYY-MM)</label>
              <input 
                className="w-full px-3 py-2 border border-[var(--color-border)] rounded bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)] text-sm"
                type="month" 
                required 
                value={initData.periode}
                onChange={e => setInitData({ ...initData, periode: e.target.value })}
              />
            </div>
            <div className="flex-1 w-full">
              <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Catatan Inisiasi (Opsional)</label>
              <input 
                className="w-full px-3 py-2 border border-[var(--color-border)] rounded bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)] text-sm"
                type="text" 
                placeholder="Contoh: Pembukaan buku bulan September 2026"
                value={initData.notes}
                onChange={e => setInitData({ ...initData, notes: e.target.value })}
              />
            </div>
            <Button type="submit" loading={actionLoading === 'init'} disabled={actionLoading === 'init'} className="w-full sm:w-auto">
              🟢 Buka Periode
            </Button>
          </fieldset>
        </form>
      </Card>

      {/* Tabel Riwayat & Manajemen Tutup Buku */}
      <Card className="overflow-hidden">
        <div className="p-4 border-b border-[var(--color-border)] flex flex-col sm:flex-row justify-between items-start sm:items-center bg-[var(--color-bg)] gap-2">
          <div>
            <h3 className="text-sm font-bold text-[var(--color-text)] uppercase tracking-wider flex items-center gap-2">
              <span>📅</span> Daftar & Status Tutup Buku Bulanan
            </h3>
            <p className="text-xs text-[var(--color-muted)] mt-0.5">
              Seluruh status transaksi, pemeriksaan kelayakan, dan aksi otorisasi ditampilkan lengkap di bawah ini.
            </p>
          </div>
          <span className="text-xs text-[var(--color-muted)] bg-[var(--color-card)] px-3 py-1 rounded border border-[var(--color-border)]">
            Total Periode: <strong>{periods.length}</strong>
          </span>
        </div>
        
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left border-collapse">
            <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider border-b border-[var(--color-border)]">
              <tr>
                <th className="px-4 py-3">Periode</th>
                <th className="px-4 py-3">Status Saat Ini</th>
                <th className="px-4 py-3">Pemeriksaan Kelayakan</th>
                <th className="px-4 py-3">Catatan / Jejak Audit</th>
                <th className="px-4 py-3 text-right min-w-[300px]">Panel Otorisasi & Aksi Transisi</th>
              </tr>
            </thead>
            <tbody>
              {periods.length === 0 ? (
                <tr>
                  <td colSpan="5" className="px-4 py-8 text-center text-[var(--color-muted)]">
                    Belum ada data periode yang dibuka. Silakan inisiasi periode baru di atas.
                  </td>
                </tr>
              ) : periods.map(p => {
                const hasLaterLocked = periods.some(o => o.periode > p.periode && (o.status === 'LOCKED' || o.status === 'PENDING_APPROVAL'));
                const isFirstMonth = p.periode.endsWith('-01');
                const hasPriorUnclosed = !isFirstMonth && periods.some(o => o.periode < p.periode && o.status !== 'LOCKED');
                const currentMonth = new Date().toISOString().slice(0, 7);
                const isCurrentOrFuture = p.periode >= currentMonth;

                return (
                <tr key={p.periode} className="border-b border-[var(--color-border)] last:border-0 hover:bg-[var(--color-bg)]/40 transition-colors">
                  {/* Kolom Periode */}
                  <td className="px-4 py-3.5">
                    <span className="font-mono font-bold text-sm text-[var(--color-blue)] block">
                      {p.periode}
                    </span>
                  </td>

                  {/* Kolom Status */}
                  <td className="px-4 py-3.5">
                    {getStatusBadge(p.status)}
                  </td>

                  {/* Kolom Tombol Cek Syarat */}
                  <td className="px-4 py-3.5">
                    <Button 
                      variant="secondary" 
                      className="text-xs py-1 px-2.5 border border-[var(--color-border)] hover:border-[var(--color-primary)] flex items-center gap-1 shadow-sm"
                      onClick={() => handleInspectChecklist(p.periode)}
                    >
                      <span>🔍</span> Cek Syarat & Integritas
                    </Button>
                  </td>

                  {/* Kolom Jejak Audit */}
                  <td className="px-4 py-3.5 text-xs text-[var(--color-muted)]">
                    <div className="max-w-xs truncate text-[var(--color-text)] font-medium mb-1">
                      {p.notes || '-'}
                    </div>
                    {p.locked_by && (
                      <div className="text-[11px]">
                        Diajukan: <strong className="text-[var(--color-text)]">{p.locked_by}</strong>
                      </div>
                    )}
                    {p.approved_by && (
                      <div className="text-[11px] text-[var(--color-green)]">
                        Disetujui: <strong>{p.approved_by}</strong>
                      </div>
                    )}
                    {p.unlocked_by && (
                      <div className="text-[11px] text-[var(--color-red)]">
                        Dibuka ulang: <strong>{p.unlocked_by}</strong>
                      </div>
                    )}
                  </td>

                  {/* Kolom Aksi Transisi & Otorisasi Lengkap (Semua Tombol Ditampilkan) */}
                  <td className="px-4 py-3.5 text-right">
                    <div className="flex flex-col items-end gap-2">
                      {/* 1. KONDISI STATUS OPEN */}
                      {p.status === 'OPEN' && (
                        <div className="flex flex-wrap items-center justify-end gap-2">
                          <Button 
                            variant="primary" 
                            className="text-xs py-1 px-3 shadow-sm font-semibold"
                            loading={actionLoading === `lock-${p.periode}`}
                            disabled={actionLoading != null || hasPriorUnclosed || isCurrentOrFuture}
                            title={
                              isCurrentOrFuture 
                                ? "Tutup buku bulanan hanya dapat diajukan setelah masa kalender bulan tersebut selesai." 
                                : hasPriorUnclosed 
                                  ? "Tidak dapat diajukan: Periode sebelumnya belum ditutup. Penutupan buku harus dilakukan berurutan." 
                                  : ""
                            }
                            onClick={() => handleAction(p.periode, 'lock')}
                          >
                            🔒 Ajukan Kunci
                          </Button>
                          
                          {/* Tombol Otorisasi Disabled (Menjelaskan posisi tombol ke pihak berwenang) */}
                          <div className="flex items-center gap-1.5" title="Tombol Approve & Tolak baru aktif setelah status PENDING APPROVAL diajukan.">
                            <button 
                              disabled 
                              className="text-[11px] py-1 px-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-muted)] opacity-50 cursor-not-allowed"
                            >
                              Approve
                            </button>
                            <button 
                              disabled 
                              className="text-[11px] py-1 px-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-muted)] opacity-50 cursor-not-allowed"
                            >
                              Tolak
                            </button>
                          </div>
                        </div>
                      )}

                      {/* 2. KONDISI STATUS PENDING_APPROVAL (Tombol Otorisasi Aktif untuk Pihak Berwenang) */}
                      {p.status === 'PENDING_APPROVAL' && (
                        <div className="flex flex-col items-end gap-1.5 w-full">
                          <div className="text-[11px] text-[var(--color-amber-dark)] font-medium mb-0.5">
                            Persetujuan Pimpinan (Owner):
                          </div>
                          <div className="flex items-center justify-end gap-2">
                            {/* Tombol Reject / Tolak */}
                            <Button 
                              variant="danger" 
                              className="text-xs py-1 px-2.5 font-medium"
                              disabled={actionLoading != null}
                              onClick={() => setUnlockModal({
                                isOpen: true,
                                periode: p.periode,
                                status: 'PENDING_APPROVAL',
                                reason: ''
                              })}
                            >
                              ❌ Tolak (Kembalikan ke OPEN)
                            </Button>

                            {/* Tombol Approve Resmi */}
                            <Button 
                              className="text-xs py-1 px-3 bg-[var(--color-green)] hover:bg-[var(--color-green-dark)] text-white font-bold shadow-sm"
                              loading={actionLoading === `approve-${p.periode}`}
                              disabled={actionLoading != null}
                              onClick={() => handleAction(p.periode, 'approve')}
                            >
                              ✅ Approve (LOCKED)
                            </Button>
                          </div>
                        </div>
                      )}

                      {/* 3. KONDISI STATUS LOCKED */}
                      {p.status === 'LOCKED' && (
                        <div className="flex items-center justify-end gap-2">
                          <span className="text-xs text-[var(--color-red)] font-semibold flex items-center gap-1">
                            <span>🔒</span> Buku Tertutup
                          </span>
                          <Button 
                            variant="secondary" 
                            className="text-xs py-1 px-2.5 text-[var(--color-red)] border-[var(--color-red)]/40 hover:bg-[var(--color-red-light)]"
                            disabled={actionLoading != null || hasLaterLocked}
                            title={hasLaterLocked ? "Tidak dapat dibuka kembali: Periode di atasnya masih ditutup. Buka periode terbaru terlebih dahulu." : ""}
                            onClick={() => setUnlockModal({
                              isOpen: true,
                              periode: p.periode,
                              status: 'LOCKED',
                              reason: ''
                            })}
                          >
                            🔓 Buka Kembali
                          </Button>
                        </div>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
            </tbody>
          </table>
        </div>
      </Card>

      {/* MODAL AUDIT & CHECKLIST PRA-SYARAT TUTUP BUKU */}
      <Modal 
        isOpen={checklistModal.isOpen} 
        onClose={() => setChecklistModal(prev => ({ ...prev, isOpen: false }))}
        title={`📋 Audit Kesiapan Tutup Buku: Periode ${checklistModal.periode}`}
        size="lg"
      >
        <div className="flex flex-col max-h-[75vh]">
          {checklistModal.loading && (
            <div className="py-12 text-center text-[var(--color-muted)] text-sm flex flex-col items-center gap-2">
              <span className="animate-spin text-2xl">⏳</span>
              Menginspeksi integritas neraca saldo, faktur, kas, bank, dan akun penutupan...
            </div>
          )}

          {checklistModal.error && (
            <div className="p-4 rounded bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)]/40 text-sm">
              ❌ Gagal memuat checklist: {checklistModal.error}
            </div>
          )}

          {!checklistModal.loading && checklistModal.data && (
            <div className="flex-1 min-h-0 overflow-y-auto max-h-[75vh] space-y-4 text-xs pr-1">
              {/* Status Header Kesiapan */}
              <div className={`p-4 rounded-xl border flex items-center justify-between ${
                checklistModal.data.checklist.can_lock 
                  ? 'bg-[var(--color-green-light)]/30 border-[var(--color-green)]/40 text-[var(--color-green)]' 
                  : 'bg-[var(--color-red-light)]/30 border-[var(--color-red)]/40 text-[var(--color-red)]'
              }`}>
                <div>
                  <h4 className="text-base font-bold flex items-center gap-2">
                    <span>{checklistModal.data.checklist.can_lock ? '✅' : '⚠️'}</span>
                    {checklistModal.data.checklist.can_lock ? 'SIAP DITUTUP (Lolos Semua Syarat)' : 'BELUM MEMENUHI SYARAT TUTUP BUKU'}
                  </h4>
                  <p className="text-xs text-[var(--color-muted)] mt-0.5">
                    {checklistModal.data.checklist.can_lock 
                      ? 'Seluruh buku besar seimbang dan tidak ada dokumen menggantung pada bulan ini.' 
                      : 'Terdapat kendala integritas yang harus diselesaikan sebelum periode dapat dikunci.'}
                  </p>
                </div>
                <div className="text-right">
                  <span className="text-[11px] text-[var(--color-muted)] block">Status Periode:</span>
                  <span className="font-bold text-sm">{checklistModal.data.period?.status || 'OPEN'}</span>
                </div>
              </div>

              {/* Rincian Blockers jika ada */}
              {checklistModal.data.checklist.blockers && checklistModal.data.checklist.blockers.length > 0 && (
                <div className="p-3 bg-[var(--color-red-light)]/40 border border-[var(--color-red)]/40 rounded-lg">
                  <strong className="text-[var(--color-red)] block mb-1.5 font-bold">Daftar Halangan Tutup Buku:</strong>
                  <ul className="list-disc pl-4 space-y-1 text-[var(--color-red)]">
                    {checklistModal.data.checklist.blockers.map((b, idx) => (
                      <li key={idx} className="leading-relaxed">{b}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Grid 8 Kartu Parameter Audit — TASK M-006-6: responsif 2 kolom */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {/* 1. Buku Besar — TASK M-006-1: kumulatif PSAK 1 (mutasi + saldo awal + YTD) */}
                <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                  <div className="font-bold text-[var(--color-text)] flex justify-between items-center mb-1.5">
                    <span>1. Keseimbangan Buku Besar</span>
                    <span>{checklistModal.data.checklist.is_tb_balanced && (checklistModal.data.checklist.is_cumulative_tb_balanced ?? true) ? '✅ Seimbang' : '❌ Tidak Seimbang'}</span>
                  </div>
                  <div className="space-y-1 text-[11px] text-[var(--color-muted)]">
                    <div className="flex justify-between">
                      <span>Mutasi Bulan (D / K):</span>
                      <strong className="text-[var(--color-text)]">{formatRupiah(checklistModal.data.checklist.tb_mutation_dr ?? checklistModal.data.checklist.total_dr)} / {formatRupiah(checklistModal.data.checklist.tb_mutation_cr ?? checklistModal.data.checklist.total_cr)}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Neraca Kumulatif (D / K):</span>
                      <strong className={checklistModal.data.checklist.is_cumulative_tb_balanced === false ? 'text-[var(--color-red)]' : 'text-[var(--color-text)]'}>
                        {formatRupiah(checklistModal.data.checklist.tb_cumulative_dr ?? 0)} / {formatRupiah(checklistModal.data.checklist.tb_cumulative_cr ?? 0)}
                      </strong>
                    </div>
                    {(checklistModal.data.checklist.tb_imbalance ?? 0) > 0 && (
                      <div className="flex justify-between text-[var(--color-red)]">
                        <span>Selisih Kumulatif:</span>
                        <strong>{formatRupiah(checklistModal.data.checklist.tb_imbalance)}</strong>
                      </div>
                    )}
                  </div>
                </div>

                {/* 2. Pembayaran Kas & Bank */}
                <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                  <div className="font-bold text-[var(--color-text)] flex justify-between items-center mb-1.5">
                    <span>2. Pembayaran Kas & Bank (Draft)</span>
                    <span>
                      {((checklistModal.data.checklist.metrics?.draft_payment_in || 0) === 0 && (checklistModal.data.checklist.metrics?.draft_payment_out || 0) === 0) 
                        ? '✅ Bersih' : '⚠️ Ada Draft'}
                    </span>
                  </div>
                  <div className="space-y-1 text-[11px] text-[var(--color-muted)]">
                    <div className="flex justify-between">
                      <span>Penerimaan Pembayaran Draft:</span>
                      <strong>{checklistModal.data.checklist.metrics?.draft_payment_in ?? 0}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Pengeluaran Pembayaran Draft:</span>
                      <strong>{checklistModal.data.checklist.metrics?.draft_payment_out ?? 0}</strong>
                    </div>
                  </div>
                </div>

                {/* 3. Persediaan & Kas Kecil */}
                <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                  <div className="font-bold text-[var(--color-text)] flex justify-between items-center mb-1.5">
                    <span>3. Persediaan & Kas Kecil</span>
                    <span>
                      {((checklistModal.data.checklist.metrics?.draft_stocktakes || 0) === 0 && (checklistModal.data.checklist.metrics?.pending_petty_cash || 0) === 0) 
                        ? '✅ Bersih' : '⚠️ Ada Draft'}
                    </span>
                  </div>
                  <div className="space-y-1 text-[11px] text-[var(--color-muted)]">
                    <div className="flex justify-between">
                      <span>Stock Opname Draft:</span>
                      <strong>{checklistModal.data.checklist.metrics?.draft_stocktakes ?? 0}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Kas Kecil Menggantung:</span>
                      <strong>{checklistModal.data.checklist.metrics?.pending_petty_cash ?? 0}</strong>
                    </div>
                  </div>
                </div>

                {/* 4. Kas & Rekonsiliasi Bank */}
                <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                  <div className="font-bold text-[var(--color-text)] flex justify-between items-center mb-1.5">
                    <span>4. Rekonsiliasi Bank & Kas</span>
                    <span>
                      {((checklistModal.data.checklist.metrics?.unhandled_unreconciled_bank || 0) === 0) 
                        ? '✅ Klir' : '⚠️ Belum Selesai'}
                    </span>
                  </div>
                  <div className="space-y-1 text-[11px] text-[var(--color-muted)]">
                    <div className="flex justify-between">
                      <span>Rekening Koran Menggantung:</span>
                      <strong>{checklistModal.data.checklist.metrics?.unhandled_unreconciled_bank ?? 0}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Kasbon Aktif (Berjalan):</span>
                      <strong>{checklistModal.data.checklist.metrics?.unhandled_outstanding_kasbon ?? 0} orang</strong>
                    </div>
                  </div>
                </div>

                {/* 5. Penggajian & Aset — TASK M-006-6: badge wajib mengevaluasi seluruh metrik upah/gaji/penyusutan */}
                <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                  <div className="font-bold text-[var(--color-text)] flex justify-between items-center mb-1.5">
                    <span>5. Penggajian & Aset</span>
                    <span>
                      {((checklistModal.data.checklist.metrics?.draft_gaji || 0) === 0 &&
                        (checklistModal.data.checklist.metrics?.draft_upah || 0) === 0 &&
                        (checklistModal.data.checklist.metrics?.draft_gaji_mingguan || 0) === 0 &&
                        (checklistModal.data.checklist.metrics?.pending_depreciation || 0) === 0 &&
                        (checklistModal.data.checklist.metrics?.uncalculated_depreciation_assets || 0) === 0)
                        ? '✅ Lengkap' : '⚠️ Ada Tertunda'}
                    </span>
                  </div>
                  <div className="space-y-1 text-[11px] text-[var(--color-muted)]">
                    <div className="flex justify-between">
                      <span>Draft Gaji Kantor:</span>
                      <strong>{checklistModal.data.checklist.metrics?.draft_gaji ?? 0}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Draft Upah Lapangan:</span>
                      <strong>{checklistModal.data.checklist.metrics?.draft_upah ?? 0}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Draft Gaji Mingguan:</span>
                      <strong>{checklistModal.data.checklist.metrics?.draft_gaji_mingguan ?? 0}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Penyusutan Belum Diposting:</span>
                      <strong>{checklistModal.data.checklist.metrics?.pending_depreciation ?? 0}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Aset Belum Dihitung Penyusutannya:</span>
                      <strong className={(checklistModal.data.checklist.metrics?.uncalculated_depreciation_assets || 0) > 0 ? 'text-[var(--color-red)]' : ''}>
                        {checklistModal.data.checklist.metrics?.uncalculated_depreciation_assets ?? 0} / {checklistModal.data.checklist.metrics?.active_depreciable_assets ?? 0}
                      </strong>
                    </div>
                  </div>
                </div>

                {/* 6. Konfigurasi Akun Sistem — TASK M-006-6: badge dinamis dari backend, tanpa hardcode */}
                <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                  <div className="font-bold text-[var(--color-text)] flex justify-between items-center mb-1.5">
                    <span>6. Konfigurasi Akun Sistem</span>
                    <span>
                      {checklistModal.data.checklist.system_accounts_valid === false
                        ? '❌ Konfigurasi Cacat'
                        : checklistModal.data.checklist.system_accounts_valid === true
                        ? '✅ Terhubung di COA'
                        : '⚠️ Status Tidak Diketahui'}
                    </span>
                  </div>
                  <p className="text-[11px] text-[var(--color-muted)]">
                    {checklistModal.data.checklist.system_accounts_valid === false
                      ? 'Terdapat masalah konfigurasi akun Laba Ditahan / Laba Rugi Tahun Berjalan. Lihat Daftar Halangan.'
                      : 'Akun Laba Ditahan dan Laba/Rugi Tahun Berjalan telah tervalidasi di Bagan Akun.'}
                  </p>
                </div>

                {/* 7. Rekonsiliasi Buku Pembantu vs Buku Besar — TASK M-006-3 (PSAK 50/71) */}
                <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                  <div className="font-bold text-[var(--color-text)] flex justify-between items-center mb-1.5">
                    <span>7. SL vs GL (Hutang / Piutang / Kas Kecil)</span>
                    <span>
                      {((checklistModal.data.checklist.metrics?.ap_sl_gl_variance || 0) === 0 &&
                        (checklistModal.data.checklist.metrics?.ar_sl_gl_variance || 0) === 0)
                        ? '✅ Rekonsiliasi' : '❌ Selisih'}
                    </span>
                  </div>
                  <div className="space-y-1 text-[11px] text-[var(--color-muted)]">
                    <div className="flex justify-between">
                      <span>Selisih Hutang Usaha (AP):</span>
                      <strong className={(checklistModal.data.checklist.metrics?.ap_sl_gl_variance || 0) > 0 ? 'text-[var(--color-red)]' : ''}>
                        {formatRupiah(checklistModal.data.checklist.metrics?.ap_sl_gl_variance ?? 0)}
                      </strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Selisih Piutang Usaha (AR):</span>
                      <strong className={(checklistModal.data.checklist.metrics?.ar_sl_gl_variance || 0) > 0 ? 'text-[var(--color-red)]' : ''}>
                        {formatRupiah(checklistModal.data.checklist.metrics?.ar_sl_gl_variance ?? 0)}
                      </strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Selisih Kas Kecil (PK, informatif):</span>
                      <strong className={(checklistModal.data.checklist.metrics?.pk_sl_gl_variance || 0) > 0 ? 'text-[var(--color-amber-dark)]' : ''}>
                        {formatRupiah(checklistModal.data.checklist.metrics?.pk_sl_gl_variance ?? 0)}
                      </strong>
                    </div>
                  </div>
                </div>

                {/* 8. Perpajakan — TASK M-006-4: berkas Tax Settlement berstatus Draft */}
                <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
                  <div className="font-bold text-[var(--color-text)] flex justify-between items-center mb-1.5">
                    <span>8. Penyelesaian Pajak (Tax Settlement)</span>
                    <span>
                      {(checklistModal.data.checklist.metrics?.draft_tax_settlements || 0) === 0
                        ? '✅ Bersih' : '⚠️ Ada Draft'}
                    </span>
                  </div>
                  <div className="space-y-1 text-[11px] text-[var(--color-muted)]">
                    <div className="flex justify-between">
                      <span>Tax Settlement Draft:</span>
                      <strong className={(checklistModal.data.checklist.metrics?.draft_tax_settlements || 0) > 0 ? 'text-[var(--color-red)]' : ''}>
                        {checklistModal.data.checklist.metrics?.draft_tax_settlements ?? 0}
                      </strong>
                    </div>
                  </div>
                </div>
              </div>

              {/* Modal Footer Actions */}
              <div className="pt-3 border-t border-[var(--color-border)] flex justify-between items-center">
                <Button variant="secondary" onClick={() => setChecklistModal(prev => ({ ...prev, isOpen: false }))}>
                  Tutup Jendela
                </Button>
                
                <div className="flex gap-2">
                  {checklistModal.data.period?.status === 'OPEN' && checklistModal.data.checklist.can_lock && (
                    <Button 
                      variant="primary" 
                      loading={actionLoading === `lock-${checklistModal.periode}`}
                      onClick={() => handleAction(checklistModal.periode, 'lock')}
                    >
                      🔒 Ajukan Kunci Periode Ini
                    </Button>
                  )}
                  {checklistModal.data.period?.status === 'PENDING_APPROVAL' && (
                    <Button 
                      className="bg-[var(--color-green)] hover:bg-[var(--color-green-dark)] text-white font-bold"
                      loading={actionLoading === `approve-${checklistModal.periode}`}
                      onClick={() => handleAction(checklistModal.periode, 'approve')}
                    >
                      ✅ Approve Kunci Sekarang
                    </Button>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </Modal>

      {/* MODAL KONFIRMASI ALASAN PENOLAKAN / PEMBUKAAN KEMBALI */}
      <Modal
        isOpen={unlockModal.isOpen}
        onClose={() => setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' })}
        title={unlockModal.status === 'PENDING_APPROVAL' ? `❌ Tolak Pengajuan: Periode ${unlockModal.periode}` : `🔓 Buka Kembali: Periode ${unlockModal.periode}`}
        size="md"
      >
        <div className="space-y-4">
          <div className="p-3 bg-[var(--color-amber-light)]/20 border border-[var(--color-amber)]/40 rounded-lg text-xs text-[var(--color-amber-dark)]">
            {unlockModal.status === 'PENDING_APPROVAL' 
              ? 'Menolak pengajuan ini akan mengembalikan status periode menjadi OPEN sehingga transaksi dapat diedit atau ditambah kembali.' 
              : 'Membuka kembali periode yang sudah terkunci (LOCKED) adalah tindakan berisiko tinggi terhadap laporan keuangan. Alasan audit resmi wajib diisi.'}
          </div>

          <div>
            <label className="block text-xs font-bold text-[var(--color-text)] mb-1.5">
              Alasan Resmi (Wajib dicatat ke Jejak Audit):
            </label>
            <textarea 
              rows="3"
              className="w-full px-3 py-2 border rounded text-xs border-[var(--color-border)] focus:border-[var(--color-primary)] bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none"
              placeholder="Contoh: Koreksi transaksi yang keliru / pengajuan salah klik..."
              value={unlockModal.reason}
              onChange={e => setUnlockModal(prev => ({ ...prev, reason: e.target.value }))}
              autoFocus
            />
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
            <Button 
              variant="secondary" 
              onClick={() => setUnlockModal({ isOpen: false, periode: '', status: '', reason: '' })}
            >
              Batal
            </Button>
            <Button 
              variant="danger" 
              disabled={!unlockModal.reason.trim() || actionLoading != null}
              loading={actionLoading === `unlock-${unlockModal.periode}`}
              onClick={() => handleAction(unlockModal.periode, 'unlock', unlockModal.reason)}
            >
              {unlockModal.status === 'PENDING_APPROVAL' ? 'Konfirmasi Tolak Pengajuan' : 'Konfirmasi Buka Kembali'}
            </Button>
          </div>
        </div>
      </Modal>

      {/* MODAL TRANSPARANSI HASIL AKSI & KEJELASAN STATUS PENUTUPAN BUKU */}
      <Modal
        isOpen={resultModal.isOpen}
        onClose={() => setResultModal(prev => ({ ...prev, isOpen: false }))}
        title={resultModal.title}
        size="md"
      >
        <div className="space-y-4 text-xs">
          <div className={`p-4 rounded-lg border ${
            resultModal.type === 'error'
              ? 'bg-[var(--color-red-light)] border-[var(--color-red)]/40 text-[var(--color-red)]'
              : resultModal.type === 'info'
              ? 'bg-[var(--color-blue-light)]/30 border-[var(--color-blue)]/40 text-[var(--color-blue)]'
              : 'bg-[var(--color-green-light)]/30 border-[var(--color-green)]/40 text-[var(--color-green)]'
          }`}>
            <p className="font-bold text-sm mb-1 leading-snug">{resultModal.message}</p>
            {resultModal.subtext && (
              <p className="text-xs text-[var(--color-text)] mt-1.5 leading-relaxed">{resultModal.subtext}</p>
            )}
          </div>

          {resultModal.blockers && resultModal.blockers.length > 0 && (
            <div className="p-3 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)] space-y-1.5">
              <span className="font-bold text-[var(--color-red)] block mb-1">Syarat / Kendala yang Harus Diselesaikan:</span>
              <ul className="list-disc pl-4 space-y-1.5 text-[var(--color-text)]">
                {resultModal.blockers.map((b, idx) => (
                  <li key={idx} className="leading-relaxed">{b}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex justify-end pt-2 border-t border-[var(--color-border)]">
            <Button
              variant={resultModal.type === 'error' ? 'danger' : 'primary'}
              onClick={() => setResultModal(prev => ({ ...prev, isOpen: false }))}
            >
              Mengerti & Tutup Dialog
            </Button>
          </div>
        </div>
      </Modal>

      {/* Petunjuk Tambahan Tata Kelola */}
      <div className="mt-8 text-xs text-[var(--color-muted)] bg-[var(--color-amber-light)]/20 p-4 rounded-xl border border-[var(--color-amber)]/30">
        <strong className="block mb-2 text-[var(--color-amber-dark)]">⚠️ Aturan Tata Kelola Penguncian Periode:</strong>
        <ul className="list-disc pl-5 space-y-1 text-[var(--color-amber-dark)]/80">
          <li><strong>Sequential N-1:</strong> Periode bulan ini hanya dapat diajukan atau disetujui jika seluruh periode bulan sebelumnya telah berstatus LOCKED.</li>
          <li><strong>Dual Approval (Pencegahan Kecurangan):</strong> Akun pengguna yang mengajukan kunci dilarang menyetujui kuncinya sendiri. Otorisasi dilakukan oleh pihak berwenang (Owner/Pimpinan).</li>
          <li><strong>Audit Checklist:</strong> Gunakan tombol <em>"Cek Syarat & Integritas"</em> sebelum mengajukan kunci untuk memastikan tidak ada dokumen draf yang tertinggal.</li>
        </ul>
      </div>
        </>
      )}
    </div>
  );
}
