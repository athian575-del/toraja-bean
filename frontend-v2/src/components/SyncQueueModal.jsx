// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
import { useState, useEffect, useCallback } from 'react';
import Modal from './ui/Modal';
import { MutationEngine } from '../services/MutationEngine';
import { ConnectionManager, CONNECTION_STATE } from '../services/ConnectionManager';
import { EventBus, EVENTS } from '../services/EventBus';
import { useAuth } from '../context/AuthContext';

export default function SyncQueueModal({ isOpen, onClose }) {
  const { user } = useAuth();
  const isSuperUser = user?.role === 'owner' || user?.role === 'admin';

  const [telemetry, setTelemetry] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState('');
  const [currentTime, setCurrentTime] = useState(() => Date.now());

  const refreshData = useCallback(async () => {
    if (!isSuperUser) return;
    try {
      const t = await MutationEngine.getTelemetry();
      setTelemetry(t);
      setCurrentTime(Date.now());
    } catch (err) {
      console.error('Gagal memuat telemetri antrean:', err);
    }
  }, [isSuperUser]);

  useEffect(() => {
    let timer;
    if (isOpen) {
      // ARCHIVED: refreshData(); setActionMessage('');
      timer = window.setTimeout(() => {
        refreshData();
        setActionMessage('');
      }, 0);
    }

    const handleQueueChange = () => {
      refreshData();
    };

    EventBus.on(EVENTS.QUEUE_CREATED, handleQueueChange);
    EventBus.on(EVENTS.QUEUE_SYNCED, handleQueueChange);
    EventBus.on(EVENTS.QUEUE_FAILED, handleQueueChange);
    EventBus.on(EVENTS.QUEUE_CONFLICT, handleQueueChange);
    EventBus.on(EVENTS.QUEUE_RETRY, handleQueueChange);
    EventBus.on(EVENTS.CONNECTION_READY, handleQueueChange);
    EventBus.on(EVENTS.CONNECTION_LOST, handleQueueChange);

    return () => {
      if (timer) window.clearTimeout(timer);
      EventBus.off(EVENTS.QUEUE_CREATED, handleQueueChange);
      EventBus.off(EVENTS.QUEUE_SYNCED, handleQueueChange);
      EventBus.off(EVENTS.QUEUE_FAILED, handleQueueChange);
      EventBus.off(EVENTS.QUEUE_CONFLICT, handleQueueChange);
      EventBus.off(EVENTS.QUEUE_RETRY, handleQueueChange);
      EventBus.off(EVENTS.CONNECTION_READY, handleQueueChange);
      EventBus.off(EVENTS.CONNECTION_LOST, handleQueueChange);
    };
  // ARCHIVED: }, [isOpen]);
  }, [isOpen, refreshData]);

  const handleForceReplay = async () => {
    setLoading(true);
    setActionMessage('Memulai pengiriman ulang seluruh antrean...');
    try {
      await MutationEngine.forceReplayAll();
      await refreshData();
      setTimeout(() => {
        setActionMessage('Pengiriman ulang telah dipicu.');
        setLoading(false);
      }, 1000);
    } catch (err) {
      setActionMessage(`Gagal memicu pengiriman ulang: ${err.message}`);
      setLoading(false);
    }
  };

  const handleClearAll = async () => {
    if (!window.confirm('Yakin ingin menghapus seluruh data antrean lokal ini? Tindakan ini tidak dapat dibatalkan.')) {
      return;
    }
    setLoading(true);
    try {
      await MutationEngine.clearAll();
      await refreshData();
      setActionMessage('Seluruh antrean lokal telah dibersihkan.');
    } catch (err) {
      setActionMessage(`Gagal membersihkan antrean: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleDiscardSingle = async (mutationId) => {
    if (!window.confirm(`Hapus mutasi ${mutationId} dari antrean?`)) {
      return;
    }
    try {
      await MutationEngine.discardMutation(mutationId);
      await refreshData();
    } catch (err) {
      alert(`Gagal menghapus mutasi: ${err.message}`);
    }
  };

  const getStatusBadge = (status, blocked) => {
    if (blocked === 1 || blocked === true) {
      return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-amber-500/20 text-amber-400 border border-amber-500/30">Terblokir</span>;
    }
    switch (status) {
      case 'QUEUED':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-500/20 text-blue-400 border border-blue-500/30">Menunggu</span>;
      case 'SYNCING':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 animate-pulse">Mengirim...</span>;
      case 'SYNCED':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-green-500/20 text-green-400 border border-green-500/30">Berhasil</span>;
      case 'FAILED':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-red-500/20 text-red-400 border border-red-500/30">Gagal</span>;
      case 'CONFLICT':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-orange-500/20 text-orange-400 border border-orange-500/30">Konflik</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-muted/20 text-muted border border-border">{status}</span>;
    }
  };

  const items = telemetry?.items || [];
  const connState = ConnectionManager.state;

  if (!isSuperUser || !isOpen) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Status & Pengelola Antrean Sinkronisasi (Super User)"
      size="xl"
      closeOnEscape={true}
      closeOnBackdrop={true}
      footer={
        <div className="flex items-center justify-between w-full">
          <div className="text-xs text-muted">
            {actionMessage && <span className="text-primary font-medium">{actionMessage}</span>}
          </div>
          <div className="flex items-center gap-2">
            {items.length > 0 && (
              <button
                type="button"
                onClick={handleClearAll}
                disabled={loading}
                className="px-3 py-1.5 rounded-md text-xs font-medium border border-red-500/40 text-red-400 hover:bg-red-500/10 transition-colors"
                title="Hapus paksa seluruh antrean lokal (Khusus Super User)"
              >
                Bersihkan Semua Antrean (Flush)
              </button>
            )}
            <button
              type="button"
              onClick={handleForceReplay}
              disabled={loading || connState === CONNECTION_STATE.OFFLINE}
              className="px-3 py-1.5 rounded-md text-xs font-medium bg-primary text-primary-foreground hover:bg-primary/90 transition-colors shadow-sm disabled:opacity-50"
            >
              {loading ? 'Memproses...' : 'Kirim Ulang Sekarang'}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="px-3 py-1.5 rounded-md text-xs font-medium border border-border text-muted hover:text-text hover:bg-bg-hover transition-colors"
            >
              Tutup
            </button>
          </div>
        </div>
      }
    >
      <div className="flex flex-col gap-4">
        {/* Ringkasan Status Koneksi & Leader */}
        <div className="grid grid-cols-4 gap-3">
          <div className="p-3 rounded-lg border border-border bg-card">
            <div className="text-xs text-muted mb-1">Status Jaringan</div>
            <div className="text-sm font-bold flex items-center gap-2 text-text">
              <span
                className="w-2.5 h-2.5 rounded-full inline-block"
                style={{
                  backgroundColor:
                    connState === CONNECTION_STATE.READY || connState === CONNECTION_STATE.ONLINE
                      ? 'var(--green)'
                      : connState === CONNECTION_STATE.DEGRADED
                      ? 'var(--yellow)'
                      : 'var(--red)',
                }}
              />
              {connState}
            </div>
          </div>
          <div className="p-3 rounded-lg border border-border bg-card">
            <div className="text-xs text-muted mb-1">Antrean Tertunda</div>
            <div className="text-sm font-bold text-text">
              {telemetry?.queue_depth ?? 0}
            </div>
          </div>
          <div className="p-3 rounded-lg border border-border bg-card">
            <div className="text-xs text-muted mb-1">Gagal / Ditolak</div>
            <div className="text-sm font-bold text-red-400">
              {(telemetry?.failed ?? 0) + (telemetry?.conflict ?? 0)}
            </div>
          </div>
          <div className="p-3 rounded-lg border border-border bg-card">
            <div className="text-xs text-muted mb-1">Peran Tab Browser</div>
            <div className="text-sm font-bold text-text">
              {telemetry?.is_leader ? 'Pengirim Utama (Leader)' : 'Pendengar (Worker)'}
            </div>
          </div>
        </div>

        {/* Tabel Rincian Item Antrean */}
        <div className="border border-border rounded-lg overflow-hidden flex flex-col">
          <div className="bg-bg-hover px-3 py-2 border-b border-border flex items-center justify-between">
            <span className="text-xs font-semibold text-text">Daftar Transaksi / Permintaan Lokal</span>
            <span className="text-xs text-muted">Total: {items.length} item</span>
          </div>

          {items.length === 0 ? (
            <div className="p-8 text-center text-sm text-muted">
              Tidak ada antrean tertahan. Seluruh transaksi lokal tersinkronisasi bersih dengan server.
            </div>
          ) : (
            <div className="max-h-[360px] overflow-y-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead className="bg-card sticky top-0 border-b border-border text-muted">
                  <tr>
                    <th className="p-2 font-medium">Metode & Alamat Tujuan</th>
                    <th className="p-2 font-medium">Status</th>
                    <th className="p-2 font-medium">Percobaan</th>
                    <th className="p-2 font-medium">Keterangan / Kendala</th>
                    <th className="p-2 font-medium text-right">Aksi</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((m) => (
                    <tr key={m.mutation_id} className="hover:bg-bg-hover/50 transition-colors">
                      <td className="p-2">
                        <div className="font-mono text-[11px] font-bold text-text flex items-center gap-1.5">
                          <span className="px-1.5 py-0.5 rounded bg-muted/20 text-muted font-sans text-[10px]">
                            {m.method}
                          </span>
                          <span className="truncate max-w-[280px]" title={m.url}>
                            {m.url}
                          </span>
                        </div>
                        <div className="text-[10px] text-muted mt-0.5 font-mono">
                          {m.mutation_id} &bull; {m.created_at ? new Date(m.created_at).toLocaleTimeString() : '-'}
                        </div>
                      </td>
                      <td className="p-2 whitespace-nowrap">
                        {getStatusBadge(m.status, m.blocked)}
                      </td>
                      <td className="p-2 whitespace-nowrap text-muted">
                        {m.retry_count || 0} / 5
                      </td>
                      <td className="p-2 text-muted max-w-[220px]">
                        <div className="truncate text-[11px]" title={m.block_reason || '-'}>
                          {m.block_reason || '-'}
                        </div>
                        {/* KODE LAMA ARSIP: {m.next_retry_at && m.next_retry_at > Date.now() && ( */}
                        {m.next_retry_at && m.next_retry_at > currentTime && (
                          <div className="text-[10px] text-amber-400">
                            Retry: {new Date(m.next_retry_at).toLocaleTimeString()}
                          </div>
                        )}
                      </td>
                      <td className="p-2 text-right whitespace-nowrap">
                        <button
                          type="button"
                          onClick={() => handleDiscardSingle(m.mutation_id)}
                          className="px-2 py-1 rounded text-[11px] text-red-400 hover:bg-red-500/10 border border-transparent hover:border-red-500/30 transition-colors"
                          title="Batalkan mutasi ini dari antrean"
                        >
                          Hapus
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}
