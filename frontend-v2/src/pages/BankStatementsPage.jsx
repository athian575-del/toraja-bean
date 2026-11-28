import { formatRupiah } from '../utils/format';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Card, DataTable, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getBankStatements, getBankAccounts, printBankStatementReport } from '../api/bank';
import { BANK_STATUS } from '../api/enums';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRupiah = (value) => new Intl.NumberFormat('id-ID', {
 *   style: 'currency', currency: 'IDR', maximumFractionDigits: 2,
 * }).format(value || 0);
 * ============================================================================== */

export default function BankStatementsPage() {
  const { toast } = useToast();
  const navigate = useNavigate();
  const now = new Date();
  const [periode, setPeriode] = useState(`${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`);
  // const [status, setStatus] = useState(BANK_STATUS.STAGING); // ARCHIVED: unused state
  const [query, setQuery] = useState('');
  const [statements, setStatements] = useState([]);
  const [loading, setLoading] = useState(true);

  const [printModalOpen, setPrintModalOpen] = useState(false);
  const [bankAccounts, setBankAccounts] = useState([]);
  const [printAccountKode, setPrintAccountKode] = useState('');
  const [printStartDate, setPrintStartDate] = useState(`${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-01`);
  const [printEndDate, setPrintEndDate] = useState(`${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`);
  const [isPrinting, setIsPrinting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [resMutasi, resBanks] = await Promise.all([
        getBankStatements({ periode }),
        getBankAccounts(true)
      ]);
      setStatements(resMutasi.data || resMutasi);
      setBankAccounts(resBanks.filter(b => b.is_active === 1));
    } catch (error) {
      toast(error?.detail || 'Gagal memuat data', 'error');
    } finally {
      setLoading(false);
    }
  // ARCHIVED: }, [periode, toast]);
  }, [periode, toast, setLoading, setStatements, setBankAccounts]);

  useEffect(() => {
    // ARCHIVED: load();
    const timer = window.setTimeout(() => {
      load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const handlePrintSubmit = async (e) => {
    e.preventDefault();
    if (!printAccountKode) {
      toast('Pilih rekening bank', 'error');
      return;
    }
    setIsPrinting(true);
    try {
      await printBankStatementReport({
        bank_account_kode: printAccountKode,
        start_date: printStartDate,
        end_date: printEndDate
      });
      setPrintModalOpen(false);
    } catch (error) {
      toast(error?.detail || 'Gagal mencetak PDF', 'error');
    } finally {
      setIsPrinting(false);
    }
  };

  const [filterSource, setFilterSource] = useState('ALL');

  const filtered = useMemo(() => statements.filter((row) => {
    if (filterSource === 'STAGING') {
      if (row.status !== BANK_STATUS.STAGING) return false;
    } else if (filterSource === 'MANUAL') {
      if (row.status !== BANK_STATUS.POSTED || row.ref_module !== 'journal') return false;
    } else if (filterSource === 'AUTO') {
      if (row.status !== BANK_STATUS.POSTED || !row.ref_module || row.ref_module === 'journal') return false;
    }
    const q = query.trim().toLowerCase();
    if (!q) return true;
    return (row.keterangan || '').toLowerCase().includes(q)
      || (row.index_id || '').toLowerCase().includes(q)
      || (row.ref_kode || '').toLowerCase().includes(q);
  }), [statements, filterSource, query]);

  const totalCount = statements.length;
  const pendingCount = statements.filter((row) => row.status === BANK_STATUS.STAGING).length;
  const manualCount = statements.filter((row) => row.status === BANK_STATUS.POSTED && row.ref_module === 'journal').length;
  const autoCount = statements.filter((row) => row.status === BANK_STATUS.POSTED && row.ref_module && row.ref_module !== 'journal').length;

  const columns = [
    { key: 'tanggal', label: 'Tanggal / Referensi', render: (value, row) => <div><div>{value}</div><div className="text-[10px] font-mono text-[var(--color-muted)]">{row.index_id}</div></div> },
    { key: 'keterangan', label: 'Keterangan bank', render: (value) => <div className="max-w-[420px] break-words">{value}</div> },
    { key: 'nominal', label: 'Mutasi', render: (_, row) => <span className={row.arah === 'CR' ? 'font-semibold text-[var(--color-green)]' : 'font-semibold text-[var(--color-red)]'}>{row.arah === 'CR' ? '+' : '-'}{formatRupiah(row.nominal)}</span> },
    {
      key: 'status',
      label: 'Status & Sumber Rekonsiliasi',
      render: (value, row) => {
        if (value !== BANK_STATUS.POSTED) {
          return (
            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-50 text-amber-700 border border-amber-200">
              Menunggu rekonsiliasi
            </span>
          );
        }
        if (row.ref_module === 'journal') {
          return (
            <div className="flex flex-col gap-0.5">
              <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200 w-fit">
                Rekon Manual
              </span>
              <span className="text-[11px] font-mono text-[var(--color-muted)]">
                Jurnal: {row.ref_kode || '-'}
              </span>
            </div>
          );
        }
        const moduleLabel = row.ref_module === 'petty_cash' || row.ref_module === 'petty_cash_refund' ? 'Kas Kecil'
          : row.ref_module === 'payment_in_header' || row.ref_module === 'customer_dp' ? 'Penjualan'
          : row.ref_module === 'payment_out_header' || row.ref_module === 'purchase_invoice_header' ? 'Pembelian'
          : row.ref_module || 'Modul';
        return (
          <div className="flex flex-col gap-0.5">
            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 w-fit">
              Otomatis: {moduleLabel}
            </span>
            <span className="text-[11px] font-mono text-[var(--color-muted)]">
              Dokumen: {row.ref_kode || '-'}
            </span>
          </div>
        );
      },
    },
  ];

  return <div className="space-y-4">
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 className="text-2xl font-bold">Mutasi Bank</h2>
        <p className="mt-1 text-sm text-[var(--color-muted)]">Statement bank adalah bukti eksternal. Layar ini tidak membuat, mengubah, atau membatalkan jurnal.</p>
      </div>
      <div className="flex gap-2">
        <Button variant="secondary" onClick={() => setPrintModalOpen(true)}>📄 Ekspor Laporan Mutasi</Button>
        <Button onClick={() => navigate('/bank_reconciliation')}>Buka Rekonsiliasi Bank</Button>
      </div>
    </div>

    <Card padding="sm">
      <div className="mb-4 flex flex-wrap items-center gap-2 border-b border-[var(--color-border)] pb-3">
        <button
          className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${filterSource === 'ALL' ? 'bg-[var(--color-blue)] text-white shadow-sm' : 'bg-[var(--color-bg)] hover:bg-[var(--color-bg-subtle)] text-[var(--color-muted)] border border-[var(--color-border)]'}`}
          onClick={() => setFilterSource('ALL')}
        >
          Semua ({totalCount})
        </button>
        <button
          className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${filterSource === 'STAGING' ? 'bg-[var(--color-blue)] text-white shadow-sm' : 'bg-[var(--color-bg)] hover:bg-[var(--color-bg-subtle)] text-[var(--color-muted)] border border-[var(--color-border)]'}`}
          onClick={() => setFilterSource('STAGING')}
        >
          Belum Rekonsiliasi ({pendingCount})
        </button>
        <button
          className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${filterSource === 'MANUAL' ? 'bg-[var(--color-blue)] text-white shadow-sm' : 'bg-[var(--color-bg)] hover:bg-[var(--color-bg-subtle)] text-[var(--color-muted)] border border-[var(--color-border)]'}`}
          onClick={() => setFilterSource('MANUAL')}
        >
          Rekon Manual ({manualCount})
        </button>
        <button
          className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${filterSource === 'AUTO' ? 'bg-[var(--color-blue)] text-white shadow-sm' : 'bg-[var(--color-bg)] hover:bg-[var(--color-bg-subtle)] text-[var(--color-muted)] border border-[var(--color-border)]'}`}
          onClick={() => setFilterSource('AUTO')}
        >
          Rekon Otomatis ({autoCount})
        </button>
        <input type="month" value={periode} onChange={(event) => setPeriode(event.target.value)} className="ml-auto rounded border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-1 text-sm" />
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Cari keterangan / kode / dokumen" className="rounded border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-1 text-sm" />
      </div>
      <div className="mb-3 rounded-md bg-[var(--color-bg)] px-3 py-2 text-xs text-[var(--color-muted)]">Untuk biaya bank, bunga, pajak bunga, atau koreksi bank: buat jurnal pada modul Jurnal dengan bukti yang sesuai, lalu pasangkan baris akun banknya di Rekonsiliasi Bank.</div>
      <DataTable columns={columns} data={filtered} loading={loading} emptyText="Tidak ada mutasi untuk filter ini." />
    </Card>

    <Modal isOpen={printModalOpen} onClose={() => setPrintModalOpen(false)} title="Cetak Laporan Mutasi Bank per Rekening">
      <form onSubmit={handlePrintSubmit} className="space-y-4">
        <div>
          <label className="mb-1 block text-sm font-medium">Rekening Bank</label>
          <select 
            value={printAccountKode} 
            onChange={(e) => setPrintAccountKode(e.target.value)}
            className="w-full rounded border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-2 text-sm"
            required
          >
            <option value="">-- Pilih Rekening --</option>
            {bankAccounts.map((b) => (
              <option key={b.kode} value={b.kode}>{b.bank_nama} - {b.no_rekening} ({b.nama_rekening})</option>
            ))}
          </select>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="mb-1 block text-sm font-medium">Dari Tanggal</label>
            <input 
              type="date" 
              value={printStartDate} 
              onChange={(e) => setPrintStartDate(e.target.value)} 
              className="w-full rounded border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-2 text-sm"
              required 
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">Sampai Tanggal</label>
            <input 
              type="date" 
              value={printEndDate} 
              onChange={(e) => setPrintEndDate(e.target.value)} 
              className="w-full rounded border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-2 text-sm"
              required 
            />
          </div>
        </div>
        <div className="flex justify-end gap-3 pt-4">
          <Button type="button" variant="ghost" onClick={() => setPrintModalOpen(false)}>Batal</Button>
          <Button type="submit" disabled={isPrinting}>
            {isPrinting ? 'Memproses...' : 'Unduh PDF'}
          </Button>
        </div>
      </form>
    </Modal>
  </div>;
}
