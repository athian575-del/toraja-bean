import { formatDate } from '../../utils/date';
import { formatRp } from '../../utils/format';
import { useState, useEffect } from 'react';
import { Modal, Button, DataTable } from '../ui';
import { getKasbonMutasi } from '../../api/payroll';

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

export default function KasbonMutasiModal({ isOpen, onClose, personType, personKode, personNama, tanggalSlip }) {
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!isOpen || !personKode || !personType) {
      const resetTimer = window.setTimeout(() => {
        setData(null);
        setError(null);
      }, 0);
      return () => window.clearTimeout(resetTimer);
    }

    let isMounted = true;
    const fetchTimer = window.setTimeout(() => {
      setLoading(true);
      setError(null);

      getKasbonMutasi(personType, personKode, tanggalSlip)
        .then((res) => {
          if (!isMounted) return;
          setData(res);
        })
        .catch((err) => {
          if (!isMounted) return;
          setError(err?.message || 'Gagal memuat mutasi kasbon');
        })
        .finally(() => {
          if (isMounted) setLoading(false);
        });
    }, 0);

    return () => {
      isMounted = false;
      window.clearTimeout(fetchTimer);
    };
  }, [isOpen, personType, personKode, tanggalSlip]);

  const columns = [
    {
      key: 'tanggal',
      label: 'Tanggal',
      width: '115px',
      render: (v, row) => (
        <div className="flex flex-col">
          <span className={row.is_future ? 'text-[var(--color-muted)]' : ''}>{formatDate(v)}</span>
          {row.is_future && (
            <span className="text-[10px] text-amber-600 dark:text-amber-400 font-medium">
              (Setelah Slip)
            </span>
          )}
        </div>
      ),
    },
    { key: 'no_dokumen', label: 'No Dokumen', width: '150px', render: (v, row) => <span className={`font-mono-num text-xs font-medium ${row.is_future ? 'text-[var(--color-muted)]' : ''}`}>{v}</span> },
    {
      key: 'kategori',
      label: 'Jenis Transaksi',
      width: '145px',
      render: (v, row) => {
        let badgeColor = 'bg-gray-100 text-gray-700';
        if (v === 'Penerbitan Kasbon') badgeColor = 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-400';
        else if (v.startsWith('Potongan')) badgeColor = 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400';
        else if (v === 'Pelunasan Tunai') badgeColor = 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-400';
        else if (v === 'Reimbursement') badgeColor = 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400';
        return <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium ${badgeColor} ${row.is_future ? 'opacity-70' : ''}`}>{v}</span>;
      },
    },
    { key: 'keterangan', label: 'Keterangan', render: (v, row) => <span className={`text-xs ${row.is_future ? 'text-[var(--color-muted)] italic' : 'text-[var(--color-muted)]'}`}>{v || '-'}</span> },
    {
      key: 'debit',
      label: 'Pinjaman (+)',
      width: '120px',
      render: (v) => <span className="font-mono-num text-xs text-[var(--color-red)]">{v > 0 ? formatRp(v) : '-'}</span>,
    },
    {
      key: 'kredit',
      label: 'Pelunasan (-)',
      width: '120px',
      render: (v) => <span className="font-mono-num text-xs text-[var(--color-green-dark)]">{v > 0 ? formatRp(v) : '-'}</span>,
    },
    {
      key: 'saldo',
      label: 'Sisa Saldo',
      width: '125px',
      render: (v) => <span className="font-mono-num text-xs font-bold">{formatRp(v)}</span>,
    },
  ];

  const displayName = personNama || data?.nama || personKode || '-';
  const roleLabel = personType === 'WORKER' ? 'Pekerja Lapangan (Tukang)' : 'Karyawan';

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Kartu Mutasi Kasbon — ${displayName}`}
      size="xl"
      closeOnBackdrop={false}
      closeOnEscape={false}
      footer={
        <div className="flex justify-between items-center w-full">
          <span className="text-xs text-[var(--color-muted)]">
            Tutup jendela ini untuk kembali melanjutkan pengisian gaji/upah.
          </span>
          <Button variant="secondary" onClick={onClose}>
            Tutup
          </Button>
        </div>
      }
    >
      <div className="space-y-4">
        {/* Info Header */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 p-3 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
          <div>
            <span className="block text-[11px] text-[var(--color-muted)]">Nama & Tipe</span>
            <span className="font-semibold text-sm text-[var(--color-text)]">{displayName}</span>
            <span className="block text-xs text-[var(--color-muted)]">{roleLabel} ({personKode})</span>
          </div>
          <div>
            <span className="block text-[11px] text-[var(--color-muted)]">
              {tanggalSlip ? `Batas Potong per Slip (${formatDate(tanggalSlip)})` : 'Total Pinjaman / Lunas'}
            </span>
            {tanggalSlip ? (
              <div className="mt-0.5">
                <span className={`text-base font-bold font-mono-num ${(data?.saldo_as_of_date || 0) > 0 ? 'text-[var(--color-red)]' : 'text-[var(--color-green-dark)]'}`}>
                  {formatRp(data?.saldo_as_of_date || 0)}
                </span>
                <span className="block text-[10px] text-[var(--color-muted)]">Saldo tercatat per tanggal ini</span>
              </div>
            ) : (
              <div className="text-xs space-y-0.5 mt-0.5">
                <div className="text-[var(--color-red)] font-mono-num">
                  Pinjam: {formatRp(data?.total_pinjaman || 0)}
                </div>
                <div className="text-[var(--color-green-dark)] font-mono-num">
                  Lunas: {formatRp(data?.total_pelunasan || 0)}
                </div>
              </div>
            )}
          </div>
          <div className="flex flex-col justify-center sm:items-end">
            <span className="block text-[11px] text-[var(--color-muted)]">
              {tanggalSlip ? 'Total Kasbon Berjalan (Hari Ini)' : 'Sisa Kasbon Aktif'}
            </span>
            <span className={`text-lg font-bold font-mono-num ${(data?.saldo_outstanding || 0) > 0 ? 'text-[var(--color-red)]' : 'text-[var(--color-green-dark)]'}`}>
              {formatRp(data?.saldo_outstanding || 0)}
            </span>
            {tanggalSlip && (data?.saldo_outstanding || 0) !== (data?.saldo_as_of_date || 0) && (
              <span className="text-[10px] text-amber-600 dark:text-amber-400">
                Ada kasbon setelah tgl slip
              </span>
            )}
          </div>
        </div>

        {error && (
          <div className="p-3 bg-red-50 text-red-700 text-xs rounded border border-red-200">
            {error}
          </div>
        )}

        {/* Tabel Rincian Mutasi */}
        <div className="border border-[var(--color-border)] rounded-lg overflow-hidden">
          <DataTable
            columns={columns}
            data={data?.mutasi || []}
            loading={loading}
            emptyText="Belum ada riwayat mutasi kasbon untuk personel ini."
          />
        </div>
      </div>
    </Modal>
  );
}
