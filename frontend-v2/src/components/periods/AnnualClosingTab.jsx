import { useCallback, useEffect, useMemo, useState } from 'react';
import { Button, Card, Modal } from '../ui';
import { useToast } from '../../context/ToastContext';
import { useAuth } from '../../context/AuthContext';
import { formatRupiah } from '../../utils/format';
import {
  approveAnnualClosing,
  approveAnnualReopen,
  getAnnualClosingDetail,
  listAnnualClosings,
  requestAnnualClosing,
  requestAnnualReopen,
} from '../../api/annualClosing';
import { getSettings } from '../../api/settings';

const STATUS_BADGE_MAP = {
  DRAFT: {
    label: 'DRAFT (Konsep)',
    cls: 'bg-[var(--color-bg-hover)] text-[var(--color-text)] border-[var(--color-border)]',
    dot: 'bg-[var(--color-muted)]',
  },
  PENDING_APPROVAL: {
    label: 'MENUNGGU PERSETUJUAN TUTUP BUKU',
    cls: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/40',
    dot: 'bg-[var(--color-amber)]',
  },
  CLOSED: {
    label: 'CLOSED (Buku Tahunan Ditutup)',
    cls: 'bg-[var(--color-red-light)] text-[var(--color-red)] border-[var(--color-red)]/30',
    dot: 'bg-[var(--color-red)]',
  },
  REOPEN_PENDING_APPROVAL: {
    label: 'MENUNGGU PERSETUJUAN BUKA KEMBALI',
    cls: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/40',
    dot: 'bg-[var(--color-amber)]',
  },
  REOPENED: {
    label: 'REOPENED (Dibuka Kembali)',
    cls: 'bg-[var(--color-blue-light)] text-[var(--color-blue)] border-[var(--color-blue)]/30',
    dot: 'bg-[var(--color-blue)]',
  },
};

const buildJournalSectionLabels = (isPribadi) => [
  { key: 'closing_journal_1_kode', title: 'Jurnal Penutup Tahap 1 (Laba/Rugi ke Laba Berjalan)' },
  {
    key: 'closing_journal_2_kode',
    title: isPribadi
      ? 'Jurnal Penutup Tahap 2 (Laba/Rugi & Prive ke Modal Pemilik)'
      : 'Jurnal Penutup Tahap 2 (Laba Berjalan ke Laba Ditahan)',
  },
  { key: 'reversal_journal_2_kode', title: 'Jurnal Pembalik Tahap 2 (Reopen)' },
  { key: 'reversal_journal_1_kode', title: 'Jurnal Pembalik Tahap 1 (Reopen)' },
];

function StatusBadge({ status }) {
  const cfg = STATUS_BADGE_MAP[status] || {
    label: status || '-',
    cls: 'bg-[var(--color-bg-hover)] text-[var(--color-text)] border-[var(--color-border)]',
    dot: 'bg-[var(--color-muted)]',
  };
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border shadow-sm ${cfg.cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${cfg.dot}`} />
      {cfg.label}
    </span>
  );
}

export default function AnnualClosingTab({ periods = [], onClosingChanged }) {
  const { toast } = useToast();
  const { user } = useAuth();
  const currentYear = new Date().getFullYear();

  const [closings, setClosings] = useState([]);
  const [entityLegalType, setEntityLegalType] = useState('BADAN');
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(null);
  const [fiscalYear, setFiscalYear] = useState(String(currentYear));
  const [banner, setBanner] = useState({ type: '', text: '' });

  const [detailModal, setDetailModal] = useState({
    isOpen: false,
    loading: false,
    fiscalYear: null,
    data: null,
    error: null,
  });

  const [reopenModal, setReopenModal] = useState({
    isOpen: false,
    fiscalYear: null,
    reason: '',
    evidence: '',
  });

  const isPribadi = entityLegalType === 'PRIBADI';
  const journalSectionLabels = useMemo(() => buildJournalSectionLabels(isPribadi), [isPribadi]);

  const fetchClosings = useCallback(async () => {
    setLoading(true);
    try {
      const [res, settingsRes] = await Promise.all([
        listAnnualClosings(),
        getSettings().catch(() => null),
      ]);
      setClosings(Array.isArray(res?.data) ? res.data : []);
      const elt = String(settingsRes?.entity_legal_type || 'BADAN').trim().toUpperCase();
      setEntityLegalType(elt === 'PRIBADI' ? 'PRIBADI' : 'BADAN');
    } catch (err) {
      const msg = err?.message || 'Gagal memuat daftar tutup buku tahunan.';
      setBanner({ type: 'error', text: msg });
      toast(msg, 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(fetchClosings, 0);
    return () => window.clearTimeout(timer);
  }, [fetchClosings]);

  const monthSummary = useMemo(() => {
    const fyNum = Number(fiscalYear);
    if (!Number.isInteger(fyNum) || fyNum < 2020 || fyNum > 2099) {
      return { totalMonths: 0, lockedCount: 0, ready: false };
    }
    const prefix = `${fyNum}-`;
    const matched = (periods || []).filter((p) => String(p?.periode || '').startsWith(prefix));
    const lockedCount = matched.filter((p) => p?.status === 'LOCKED').length;
    return {
      totalMonths: matched.length,
      lockedCount,
      ready: lockedCount === 12,
    };
  }, [periods, fiscalYear]);

  const notifyRefresh = useCallback(async () => {
    await fetchClosings();
    if (typeof onClosingChanged === 'function') {
      onClosingChanged();
    }
  }, [fetchClosings, onClosingChanged]);

  const handleRequestClosing = async (e) => {
    e.preventDefault();
    const fyNum = Number(fiscalYear);
    if (!Number.isInteger(fyNum) || fyNum < 2020 || fyNum > 2099) {
      toast('Tahun buku harus berupa angka antara 2020 dan 2099.', 'error');
      return;
    }

    setActionLoading('request');
    setBanner({ type: '', text: '' });
    try {
      const res = await requestAnnualClosing(fyNum);
      const msg = res?.message || `Pengajuan tutup buku tahun ${fyNum} berhasil dikirim.`;
      setBanner({ type: 'success', text: msg });
      toast(msg, 'success');
      await notifyRefresh();
    } catch (err) {
      const msg = err?.message || 'Pengajuan tutup buku tahunan gagal.';
      setBanner({ type: 'error', text: msg });
      toast(msg, 'error');
    } finally {
      setActionLoading(null);
    }
  };

  const handleApproveClosing = async (fy) => {
    const targetDesc = isPribadi ? 'Modal Pemilik (termasuk penutupan Prive)' : 'Laba Ditahan';
    const confirmed = window.confirm(
      `Setujui Tutup Buku Tahunan ${fy}?\n\nSistem akan membuat Jurnal Penutup Laba/Rugi ke ${targetDesc} serta memindahkan saldo akhir Neraca menjadi Saldo Awal Tahun ${fy + 1}.`
    );
    if (!confirmed) return;

    setActionLoading(`approve-${fy}`);
    setBanner({ type: '', text: '' });
    try {
      const res = await approveAnnualClosing(fy);
      const msg = res?.message || `Tutup buku tahun ${fy} berhasil disetujui (CLOSED).`;
      setBanner({ type: 'success', text: msg });
      toast(msg, 'success');
      await notifyRefresh();
    } catch (err) {
      const msg = err?.message || 'Gagal menyetujui tutup buku tahunan.';
      setBanner({ type: 'error', text: msg });
      toast(msg, 'error');
    } finally {
      setActionLoading(null);
    }
  };

  const openReopenModal = (fy) => {
    setReopenModal({
      isOpen: true,
      fiscalYear: fy,
      reason: '',
      evidence: '',
    });
  };

  const handleSubmitReopen = async (e) => {
    e.preventDefault();
    const fy = reopenModal.fiscalYear;
    const reason = reopenModal.reason.trim();
    const evidence = reopenModal.evidence.trim();

    if (reason.length < 15) {
      toast('Alasan pembukaan kembali minimal 15 karakter.', 'error');
      return;
    }
    if (evidence.length < 3) {
      toast('Referensi dokumen/bukti pendukung minimal 3 karakter.', 'error');
      return;
    }

    setActionLoading(`reopen-req-${fy}`);
    setBanner({ type: '', text: '' });
    try {
      const res = await requestAnnualReopen(fy, {
        reopen_reason: reason,
        reopen_evidence: evidence,
      });
      const msg = res?.message || `Pengajuan buka kembali tahun ${fy} berhasil dikirim.`;
      setBanner({ type: 'success', text: msg });
      toast(msg, 'success');
      setReopenModal({ isOpen: false, fiscalYear: null, reason: '', evidence: '' });
      await notifyRefresh();
    } catch (err) {
      const msg = err?.message || 'Gagal mengajukan buka kembali tutup buku.';
      setBanner({ type: 'error', text: msg });
      toast(msg, 'error');
    } finally {
      setActionLoading(null);
    }
  };

  const handleApproveReopen = async (fy) => {
    const confirmed = window.confirm(
      `Setujui Pembukaan Kembali (Reopen) Tahun ${fy}?\n\nSistem akan menerbitkan jurnal pembalik (reversal) secara permanen dan mengenolkan Saldo Awal carry-forward tahun ${fy + 1}.`
    );
    if (!confirmed) return;

    setActionLoading(`reopen-app-${fy}`);
    setBanner({ type: '', text: '' });
    try {
      const res = await approveAnnualReopen(fy);
      const msg = res?.message || `Tutup buku tahun ${fy} berhasil dibuka kembali (REOPENED).`;
      setBanner({ type: 'success', text: msg });
      toast(msg, 'success');
      await notifyRefresh();
    } catch (err) {
      const msg = err?.message || 'Gagal menyetujui pembukaan kembali tutup buku.';
      setBanner({ type: 'error', text: msg });
      toast(msg, 'error');
    } finally {
      setActionLoading(null);
    }
  };

  const handleOpenDetail = async (fy) => {
    setDetailModal({
      isOpen: true,
      loading: true,
      fiscalYear: fy,
      data: null,
      error: null,
    });
    try {
      const res = await getAnnualClosingDetail(fy);
      setDetailModal((prev) => ({ ...prev, loading: false, data: res }));
    } catch (err) {
      const msg = err?.message || 'Gagal memuat detail tutup buku tahunan.';
      setDetailModal((prev) => ({ ...prev, loading: false, error: msg }));
      toast(msg, 'error');
    }
  };

  const currentUsername = user?.username || '';

  return (
    <div className="space-y-6">
      {/* Alur Kerja Tutup Buku Tahunan */}
      <Card className="p-4 bg-gradient-to-r from-[var(--color-bg)] via-[var(--color-card)] to-[var(--color-bg)] border border-[var(--color-border)]">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
          <div className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">
            Alur Tutup Buku Tahunan & Carry-Forward Neraca (Dual Approval):
          </div>
          <Button variant="secondary" size="sm" onClick={fetchClosings} loading={loading}>
            Muat Ulang Data
          </Button>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <div className="p-3 rounded-lg border border-[var(--color-blue)]/30 bg-[var(--color-blue-light)]/20">
            <div className="font-bold text-[var(--color-blue)] mb-1">1. Syarat 12 Bulan Terkunci</div>
            <p className="text-[11px] text-[var(--color-muted)]">
              Seluruh 12 bulan tahun berjalan wajib berstatus <strong>LOCKED</strong>, bebas exception pending, dan{' '}
              {isPribadi
                ? '3 akun ekuitas (Laba Berjalan, Modal Pemilik, Prive Pemilik)'
                : '2 akun ekuitas'}{' '}
              terisi di Pengaturan Akuntansi.
            </p>
          </div>
          <div className="p-3 rounded-lg border border-[var(--color-amber)]/30 bg-[var(--color-amber-light)]/20">
            <div className="font-bold text-[var(--color-amber-dark)] mb-1">2. Ajukan Tutup Tahunan</div>
            <p className="text-[11px] text-[var(--color-muted)]">
              Staf berwenang mengajukan penutupan tahun buku. Status menjadi <strong>PENDING_APPROVAL</strong>.
            </p>
          </div>
          <div className="p-3 rounded-lg border border-[var(--color-red)]/30 bg-[var(--color-red-light)]/20">
            <div className="font-bold text-[var(--color-red)] mb-1">3. Otorisasi Owner & Jurnal</div>
            <p className="text-[11px] text-[var(--color-muted)]">
              Disetujui oleh pihak berbeda (Owner/Delegasi). Sistem menutup{' '}
              {isPribadi ? 'Laba/Rugi & Prive ke Modal Pemilik' : 'Laba/Rugi ke Laba Ditahan'} &amp; mengisi Saldo Awal tahun berikutnya.
            </p>
          </div>
          <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]">
            <div className="font-bold text-[var(--color-text)] mb-1">4. Buka Kembali (Reopen)</div>
            <p className="text-[11px] text-[var(--color-muted)]">
              Jika perlu koreksi audit, pengajuan reopen menerbitkan jurnal pembalik append-only tanpa menghapus histori lama.
            </p>
          </div>
        </div>
      </Card>

      {banner.text && (
        <div
          className={`p-4 rounded-lg text-sm border flex justify-between items-start gap-3 ${
            banner.type === 'error'
              ? 'bg-[var(--color-red-light)] text-[var(--color-red)] border-[var(--color-red)]/40'
              : 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/40'
          }`}
        >
          <span className="font-medium leading-relaxed">{banner.text}</span>
          <button
            type="button"
            onClick={() => setBanner({ type: '', text: '' })}
            className="text-xs font-bold px-2 py-0.5 rounded hover:bg-black/5"
          >
            Tutup
          </button>
        </div>
      )}

      {/* Form Pengajuan Tutup Buku Tahunan */}
      <Card className="p-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[var(--color-border)] pb-2 mb-3">
          <h3 className="text-sm font-bold text-[var(--color-text)] uppercase tracking-wider">
            Ajukan Tutup Buku Tahunan
          </h3>
          <span className={`text-xs px-2.5 py-0.5 rounded-full border font-medium ${
            monthSummary.ready
              ? 'bg-[var(--color-green-light)] text-[var(--color-green)] border-[var(--color-green)]/30'
              : 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border-[var(--color-amber)]/30'
          }`}>
            Kesiapan Tahun {fiscalYear || '-'}: {monthSummary.lockedCount}/12 bulan LOCKED
          </span>
        </div>

        <form onSubmit={handleRequestClosing} className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
          <div className="md:col-span-3">
            <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
              Tahun Buku (2020 - 2099)
            </label>
            <input
              type="number"
              min={2020}
              max={2099}
              required
              value={fiscalYear}
              onChange={(e) => setFiscalYear(e.target.value)}
              className="w-full px-3 py-2 border border-[var(--color-border)] rounded bg-[var(--color-bg)] text-[var(--color-text)] text-sm focus:outline-none focus:border-[var(--color-primary)]"
            />
          </div>
          <div className="md:col-span-6 text-xs text-[var(--color-muted)] leading-relaxed">
            {isPribadi ? (
              <>
                Pastikan <strong>Akun Laba (Rugi) Tahun Berjalan</strong>, <strong>Akun Modal Pemilik</strong>, dan{' '}
                <strong>Akun Prive Pemilik</strong> sudah diatur di menu Pengaturan &rarr; Akuntansi, dan seluruh 12 bulan di tahun tersebut berstatus LOCKED.
              </>
            ) : (
              <>
                Pastikan <strong>Akun Laba (Rugi) Tahun Berjalan</strong> dan <strong>Akun Laba Ditahan</strong> sudah diatur di menu Pengaturan &rarr; Akuntansi, dan seluruh 12 bulan di tahun tersebut berstatus LOCKED.
              </>
            )}
          </div>
          <div className="md:col-span-3 flex justify-end">
            <Button
              type="submit"
              className="w-full md:w-auto"
              loading={actionLoading === 'request'}
              disabled={actionLoading !== null}
            >
              Ajukan Tutup Tahun
            </Button>
          </div>
        </form>
      </Card>

      {/* Tabel Daftar Tutup Buku Tahunan */}
      <Card className="overflow-hidden" padding="none">
        <div className="p-4 border-b border-[var(--color-border)] flex flex-col sm:flex-row justify-between items-start sm:items-center bg-[var(--color-bg)] gap-2">
          <div>
            <h3 className="text-sm font-bold text-[var(--color-text)] uppercase tracking-wider">
              Daftar & Riwayat Tutup Buku Tahunan
            </h3>
            <p className="text-xs text-[var(--color-muted)] mt-0.5">
              Pantau status persetujuan tahunan, lihat jurnal penutup, atau ajukan buka kembali jika dibutuhkan koreksi audit.
            </p>
          </div>
          <span className="text-xs text-[var(--color-muted)] bg-[var(--color-card)] px-3 py-1 rounded border border-[var(--color-border)]">
            Total Tahun Tercatat: <strong>{closings.length}</strong>
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left border-collapse">
            <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider border-b border-[var(--color-border)]">
              <tr>
                <th className="px-4 py-3">Kode & Tahun</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Jejak Pengajuan & Otorisasi</th>
                <th className="px-4 py-3 text-right min-w-[260px]">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)]">
              {loading && closings.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-xs text-[var(--color-muted)]">
                    Memuat data tutup buku tahunan...
                  </td>
                </tr>
              ) : closings.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-xs text-[var(--color-muted)]">
                    Belum ada pengajuan tutup buku tahunan untuk cabang ini.
                  </td>
                </tr>
              ) : (
                closings.map((row) => {
                  const isSelfCloseRequester = currentUsername && row.requested_by === currentUsername;
                  const isSelfReopenRequester = currentUsername && row.reopen_requested_by === currentUsername;

                  return (
                    <tr key={row.kode} className="hover:bg-[var(--color-bg-hover)]/40 transition-colors">
                      <td className="px-4 py-3 align-top">
                        <div className="font-bold text-[var(--color-text)]">Tahun {row.fiscal_year}</div>
                        <div className="text-xs text-[var(--color-muted)] font-mono">{row.kode}</div>
                      </td>
                      <td className="px-4 py-3 align-top">
                        <StatusBadge status={row.status} />
                        {row.journal_2_disposition && row.journal_2_disposition !== 'NONE' && (
                          <div className="text-[11px] text-[var(--color-muted)] mt-1">
                            Tahap 2: {row.journal_2_disposition === 'POSTED' ? 'Jurnal Diposting' : 'Saldo Nol (Tidak Perlu Jurnal)'}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3 align-top text-xs space-y-1 text-[var(--color-muted)]">
                        {row.requested_by && (
                          <div>
                            Diajukan: <strong className="text-[var(--color-text)]">{row.requested_by}</strong> ({row.requested_at || '-'})
                          </div>
                        )}
                        {row.approved_by && (
                          <div>
                            Disetujui: <strong className="text-[var(--color-text)]">{row.approved_by}</strong> ({row.approved_at || '-'})
                          </div>
                        )}
                        {row.reopen_requested_by && (
                          <div>
                            Reopen diajukan: <strong className="text-[var(--color-text)]">{row.reopen_requested_by}</strong> ({row.reopen_requested_at || '-'})
                          </div>
                        )}
                        {row.reopen_approved_by && (
                          <div>
                            Reopen disetujui: <strong className="text-[var(--color-text)]">{row.reopen_approved_by}</strong> ({row.reopen_approved_at || '-'})
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3 align-top text-right">
                        <div className="flex flex-wrap justify-end gap-2">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => handleOpenDetail(row.fiscal_year)}
                          >
                            Detail Jurnal
                          </Button>

                          {row.status === 'PENDING_APPROVAL' && (
                            isSelfCloseRequester ? (
                              <span
                                className="inline-flex items-center px-2.5 py-1.5 rounded text-[11px] font-medium bg-[var(--color-bg-hover)] text-[var(--color-muted)] border border-[var(--color-border)]"
                                title="Aturan Dual Approval: pemohon tidak dapat menyetujui pengajuannya sendiri."
                              >
                                Menunggu Otorisasi Pihak Lain
                              </span>
                            ) : (
                              <Button
                                size="sm"
                                variant="primary"
                                loading={actionLoading === `approve-${row.fiscal_year}`}
                                disabled={actionLoading !== null}
                                onClick={() => handleApproveClosing(row.fiscal_year)}
                              >
                                Setujui Tutup Buku
                              </Button>
                            )
                          )}

                          {row.status === 'CLOSED' && (
                            <Button
                              size="sm"
                              variant="danger"
                              disabled={actionLoading !== null}
                              onClick={() => openReopenModal(row.fiscal_year)}
                            >
                              Ajukan Buka Kembali
                            </Button>
                          )}

                          {row.status === 'REOPEN_PENDING_APPROVAL' && (
                            isSelfReopenRequester ? (
                              <span
                                className="inline-flex items-center px-2.5 py-1.5 rounded text-[11px] font-medium bg-[var(--color-bg-hover)] text-[var(--color-muted)] border border-[var(--color-border)]"
                                title="Aturan Dual Approval: pemohon reopen tidak dapat menyetujui pengajuannya sendiri."
                              >
                                Menunggu Otorisasi Reopen Pihak Lain
                              </span>
                            ) : (
                              <Button
                                size="sm"
                                variant="primary"
                                loading={actionLoading === `reopen-app-${row.fiscal_year}`}
                                disabled={actionLoading !== null}
                                onClick={() => handleApproveReopen(row.fiscal_year)}
                              >
                                Setujui Buka Kembali
                              </Button>
                            )
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Modal Detail & Jurnal Penutup / Pembalik */}
      <Modal
        isOpen={detailModal.isOpen}
        onClose={() => setDetailModal({ isOpen: false, loading: false, fiscalYear: null, data: null, error: null })}
        title={`Detail Tutup Buku Tahun ${detailModal.fiscalYear || ''}`}
        size="xl"
      >
        {detailModal.loading ? (
          <div className="py-10 text-center text-xs text-[var(--color-muted)]">
            Memuat rincian jurnal penutup...
          </div>
        ) : detailModal.error ? (
          <div className="p-4 rounded-lg bg-[var(--color-red-light)] text-[var(--color-red)] text-xs">
            {detailModal.error}
          </div>
        ) : detailModal.data ? (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 p-3 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)]">
              <div>
                <span className="text-[var(--color-muted)]">Nomor Dokumen:</span>{' '}
                <strong className="font-mono">{detailModal.data.annual_closing?.kode}</strong>
              </div>
              <div>
                <span className="text-[var(--color-muted)]">Status:</span>{' '}
                <StatusBadge status={detailModal.data.annual_closing?.status} />
              </div>
              {detailModal.data.annual_closing?.reopen_reason && (
                <div className="md:col-span-2 pt-2 border-t border-[var(--color-border)] space-y-1">
                  <div>
                    <span className="text-[var(--color-muted)]">Alasan Reopen:</span>{' '}
                    <strong>{detailModal.data.annual_closing.reopen_reason}</strong>
                  </div>
                  <div>
                    <span className="text-[var(--color-muted)]">Bukti / Referensi Audit:</span>{' '}
                    <strong>{detailModal.data.annual_closing.reopen_evidence || '-'}</strong>
                  </div>
                </div>
              )}
            </div>

            {journalSectionLabels.map(({ key, title }) => {
              const jData = detailModal.data.journals?.[key];
              if (!jData) return null;
              const header = jData.header || {};
              const lines = Array.isArray(jData.lines) ? jData.lines : [];

              return (
                <div key={key} className="border border-[var(--color-border)] rounded-lg overflow-hidden">
                  <div className="px-3 py-2 bg-[var(--color-bg)] border-b border-[var(--color-border)] flex flex-wrap justify-between gap-2">
                    <span className="font-bold text-[var(--color-text)]">{title}</span>
                    <span className="font-mono text-[var(--color-muted)]">
                      {header.kode || detailModal.data.annual_closing?.[key]} &bull; {header.tanggal || '-'}
                    </span>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs text-left">
                      <thead className="bg-[var(--color-bg-hover)]/40 text-[11px] text-[var(--color-muted)]">
                        <tr>
                          <th className="px-3 py-2">Akun COA</th>
                          <th className="px-3 py-2">Keterangan</th>
                          <th className="px-3 py-2 text-right">Debit</th>
                          <th className="px-3 py-2 text-right">Kredit</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--color-border)]">
                        {lines.map((ln, idx) => (
                          <tr key={`${ln.header_kode || key}-${ln.id ?? idx}`}>
                            <td className="px-3 py-1.5 font-mono">{ln.coa_kode}</td>
                            <td className="px-3 py-1.5">{ln.keterangan || '-'}</td>
                            <td className="px-3 py-1.5 text-right font-mono">
                              {formatRupiah(Number(ln.debit || 0) / 100)}
                            </td>
                            <td className="px-3 py-1.5 text-right font-mono">
                              {formatRupiah(Number(ln.kredit || 0) / 100)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              );
            })}

            {!journalSectionLabels.some(({ key }) => detailModal.data.journals?.[key]) && (
              <div className="p-4 rounded-lg border border-[var(--color-border)] text-center text-[var(--color-muted)]">
                Belum ada jurnal penutup yang diposting pada dokumen ini.
              </div>
            )}
          </div>
        ) : null}
      </Modal>

      {/* Modal Ajukan Reopen Tutup Buku Tahunan */}
      <Modal
        isOpen={reopenModal.isOpen}
        onClose={() => setReopenModal({ isOpen: false, fiscalYear: null, reason: '', evidence: '' })}
        title={`Ajukan Buka Kembali (Reopen) Tahun ${reopenModal.fiscalYear || ''}`}
        size="md"
      >
        <form onSubmit={handleSubmitReopen} className="space-y-4">
          <div className="p-3 bg-[var(--color-amber-light)]/20 border border-[var(--color-amber)]/40 rounded-lg text-xs text-[var(--color-amber-dark)]">
            Membuka kembali tutup buku tahunan memerlukan persetujuan pihak berbeda (Dual Approval) dan hanya dapat dilakukan jika tahun buku setelahnya belum berstatus CLOSED.
          </div>

          <div>
            <label className="block text-xs font-bold text-[var(--color-text)] mb-1">
              Alasan Pembukaan Kembali (Minimal 15 karakter)
            </label>
            <textarea
              rows={3}
              required
              minLength={15}
              placeholder="Contoh: Terdapat penyesuaian audit eksternal untuk beban penyusutan akhir tahun..."
              value={reopenModal.reason}
              onChange={(e) => setReopenModal((prev) => ({ ...prev, reason: e.target.value }))}
              className="w-full px-3 py-2 border border-[var(--color-border)] rounded text-xs bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
            />
            <div className="text-[11px] text-[var(--color-muted)] mt-1">
              Panjang saat ini: {reopenModal.reason.trim().length}/15 karakter minimum
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold text-[var(--color-text)] mb-1">
              Nomor Referensi / Bukti Audit (Minimal 3 karakter)
            </label>
            <input
              type="text"
              required
              minLength={3}
              placeholder="Contoh: BA-AUDIT-2026-01"
              value={reopenModal.evidence}
              onChange={(e) => setReopenModal((prev) => ({ ...prev, evidence: e.target.value }))}
              className="w-full px-3 py-2 border border-[var(--color-border)] rounded text-xs bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none focus:border-[var(--color-primary)]"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
            <Button
              variant="secondary"
              onClick={() => setReopenModal({ isOpen: false, fiscalYear: null, reason: '', evidence: '' })}
            >
              Batal
            </Button>
            <Button
              type="submit"
              variant="danger"
              loading={actionLoading === `reopen-req-${reopenModal.fiscalYear}`}
              disabled={
                actionLoading !== null ||
                reopenModal.reason.trim().length < 15 ||
                reopenModal.evidence.trim().length < 3
              }
            >
              Kirim Pengajuan Reopen
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

