import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback } from 'react';
import { Card, DataTable, Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getCashTransactions } from '../api/cash';

// ── Riwayat & Audit Trail menampilkan SEMUA modul via /transactions tanpa filter modul
// Kecuali jika user memilih filter modul tertentu

const ALL_MODULS = ['JU', 'KM', 'KK', 'PB', 'PJ'];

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

const today = () => getLocalDateStr();
const firstOfMonth = () => {
  const d = new Date(); d.setDate(1);
  return getLocalDateStr(d);
};

const MODUL_COLORS = {
  JU:  'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]',
  KM:  'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  KK:  'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
  PB:  'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
  PJ:  'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]',
};

export default function RiwayatPage() {
  const { toast } = useToast();

  const [rows, setRows]         = useState([]);
  const [loading, setLoading]   = useState(true);
  const [fromDate, setFromDate] = useState(firstOfMonth());
  const [toDate, setToDate]     = useState(today());
  const [modul, setModul]       = useState('');   // '' = semua

  const loadRows = useCallback(() => {
    setLoading(true);
    // Panggil API tanpa filter modul jika '' — endpoint menerima modul opsional
    getCashTransactions(modul || undefined, fromDate, toDate, 200)
      .then((r) => setRows(Array.isArray(r) ? r : (r.data || [])))
      .catch((e) => toast(e?.message || 'Gagal memuat riwayat', 'error'))
      .finally(() => setLoading(false));
  }, [modul, fromDate, toDate, toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadRows, 0);
    return () => window.clearTimeout(timer);
  }, [loadRows]);

  const inputClass = 'px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

  const columns = [
    { key: 'tanggal', label: 'Tanggal', width: '110px', render: (v) => formatDate(v) },
    {
      key: 'kode', label: 'No Dokumen', width: '180px',
      render: (v, r) => <span className="font-mono-num text-xs">{v || r?.no_dokumen || '-'}</span>,
    },
    {
      key: 'modul', label: 'Modul', width: '80px',
      render: (v) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${MODUL_COLORS[v] || 'bg-[var(--color-border)] text-[var(--color-muted)]'}`}>
          {v}
        </span>
      ),
    },
    {
      key: 'keterangan', label: 'Keterangan',
      render: (v) => { const t = v || '-'; return t.length > 55 ? t.slice(0, 55) + '…' : t; },
    },
    {
      key: 'total_debit', label: 'Debit', width: '140px',
      render: (v) => <span className="font-mono-num">{parseFloat(v) > 0 ? formatRp(v) : '-'}</span>,
    },
    {
      key: 'total_kredit', label: 'Kredit', width: '140px',
      render: (v) => <span className="font-mono-num">{parseFloat(v) > 0 ? formatRp(v) : '-'}</span>,
    },
    {
      key: 'is_void', label: 'Status', width: '80px',
      render: (v) => v ? (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-[var(--color-border)] text-[var(--color-muted)]">VOID</span>
      ) : null,
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-text)]">Riwayat & Audit Trail</h1>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Seluruh transaksi jurnal lintas modul — FIN-03</p>
        </div>
      </div>

      {/* Filter Bar */}
      <Card padding="sm">
        <div className="flex items-end gap-3 flex-wrap">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Dari Tanggal</label>
            <input type="date" className={inputClass} style={{ width: 160 }} value={fromDate}
              onChange={(e) => setFromDate(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Sampai Tanggal</label>
            <input type="date" className={inputClass} style={{ width: 160 }} value={toDate}
              onChange={(e) => setToDate(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Modul</label>
            <select className={inputClass} style={{ width: 120 }} value={modul}
              onChange={(e) => setModul(e.target.value)}>
              <option value="">Semua</option>
              {ALL_MODULS.map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </div>
          <Button variant="secondary" onClick={loadRows}>Cari</Button>
          {(fromDate || toDate || modul) && (
            <Button variant="ghost" size="sm" onClick={() => { setFromDate(firstOfMonth()); setToDate(today()); setModul(''); }}>
              Reset
            </Button>
          )}
          <div className="ml-auto text-xs text-[var(--color-muted)] self-center">
            {rows.length} transaksi
          </div>
        </div>
      </Card>

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Tidak ada data pada rentang tanggal ini." />
      </Card>
    </div>
  );
}
