import { getLocalDateStr, getLocalMonthStartStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Card, DataTable, Button, KpiCard, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getBukuBesar, fetchBukuBesarPdfBlob } from '../api/reports';
import { getCoaList } from '../api/coa';
import PdfPreviewModal from '../components/PdfPreviewModal';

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

const curDate = new Date();
const firstDay = getLocalMonthStartStr(curDate);
const today = getLocalDateStr(curDate);

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

export default function BukuBesarPage() {
  const { toast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const urlCoa = searchParams.get('coa') || '';

  const [data, setData] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);
  
  // Riwayat drill-down dari akun header ke child
  const [headerBreadcrumb, setHeaderBreadcrumb] = useState(null);

  // Pagination & filter rincian mutasi (Anti-BOM)
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);
  const [mutationSearch, setMutationSearch] = useState('');

  const [filter, setFilter] = useState({
    coa_kode: urlCoa,
    start_date: firstDay,
    end_date: today,
  });

  // Ambil SELURUH akun (termasuk Header & Child)
  useEffect(() => {
    getCoaList().then(res => {
      setAccounts(Array.isArray(res) ? res : (res.data || []));
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (urlCoa && urlCoa !== filter.coa_kode) {
      // ARCHIVED: setFilter(p => ({ ...p, coa_kode: urlCoa }));
      const timer = window.setTimeout(() => {
        setFilter(p => ({ ...p, coa_kode: urlCoa }));
      }, 0);
      return () => window.clearTimeout(timer);
    }
  // ARCHIVED: }, [urlCoa]);
  }, [urlCoa, filter.coa_kode]);

  const load = useCallback((overrideFilter) => {
    const activeFilter = overrideFilter || filter;
    if (!activeFilter.coa_kode) {
      toast('Pilih akun COA terlebih dahulu', 'error'); return;
    }
    setLoading(true);
    setPage(1);
    getBukuBesar(activeFilter)
      .then(res => {
        setData(res);
      })
      .catch((e) => toast(e?.message || 'Gagal memuat buku besar', 'error'))
      .finally(() => setLoading(false));
  }, [filter, toast]);

  useEffect(() => {
    if (urlCoa) {
      // ARCHIVED: load();
      const timer = window.setTimeout(() => {
        load();
      }, 0);
      return () => window.clearTimeout(timer);
    }
  }, [urlCoa, load]);

  const handleSelectAccount = (kode) => {
    setFilter(p => ({ ...p, coa_kode: kode }));
    setSearchParams(p => {
      if (kode) p.set('coa', kode);
      else p.delete('coa');
      return p;
    });
    // Jika ganti pilihan langsung dari dropdown, bersihkan breadcrumb jika bukan anak langsung
    if (headerBreadcrumb && headerBreadcrumb.kode !== kode) {
      setHeaderBreadcrumb(null);
    }
  };

  // Navigasi drill down dari Rekap Header ke Child Breakdown
  const handleDrillDownChild = (childKode) => {
    if (!data) return;
    setHeaderBreadcrumb({
      kode: data.coa_kode,
      nama: data.coa_nama,
    });
    const newFilter = { ...filter, coa_kode: childKode };
    setFilter(newFilter);
    setSearchParams(p => {
      p.set('coa', childKode);
      return p;
    });
    load(newFilter);
  };

  // Kembali ke Rekap Header
  const handleBackToHeader = () => {
    if (!headerBreadcrumb) return;
    const parentKode = headerBreadcrumb.kode;
    setHeaderBreadcrumb(null);
    const newFilter = { ...filter, coa_kode: parentKode };
    setFilter(newFilter);
    setSearchParams(p => {
      p.set('coa', parentKode);
      return p;
    });
    load(newFilter);
  };

  const handlePrintFull = () => {
    if (pageSize !== 0) {
      setPageSize(0);
      setTimeout(() => window.print(), 150);
    } else {
      window.print();
    }
  };

  // Filter & Pagination Mutasi (Anti Memory Bomb pada DOM)
  const filteredMutations = useMemo(() => {
    if (!data?.mutasi || data.is_header) return [];
    if (!mutationSearch.trim()) return data.mutasi;
    const q = mutationSearch.toLowerCase();
    return data.mutasi.filter(m => 
      (m.no_dokumen && m.no_dokumen.toLowerCase().includes(q)) ||
      (m.keterangan && m.keterangan.toLowerCase().includes(q))
    );
  }, [data, mutationSearch]);

  const totalPages = Math.ceil(filteredMutations.length / pageSize) || 1;
  const paginatedMutations = useMemo(() => {
    if (pageSize === 0) return filteredMutations; // Semua
    const start = (page - 1) * pageSize;
    return filteredMutations.slice(start, start + pageSize);
  }, [filteredMutations, page, pageSize]);

  // Kolom Rincian Mutasi (Akun Anak)
  const columnsMutasi = [
    { key: 'tanggal', label: 'Tanggal', width: '105px', render: (v, row) => <span className={row.is_void ? 'line-through text-red-500 opacity-70' : ''}>{formatDate(v)}</span> },
    { key: 'no_dokumen', label: 'No Dokumen', width: '140px', render: (v, row) => <span className={`font-mono-num text-xs font-semibold ${row.is_void ? 'line-through text-red-500 opacity-70' : 'text-blue-600 dark:text-blue-400'}`}>{v}</span> },
    { key: 'keterangan', label: 'Keterangan', render: (v, row) => <span className={row.is_void ? 'text-red-500 italic opacity-80' : ''}>{v}</span> },
    { key: 'debit', label: 'Debit', width: '130px', render: (v, row) => <span className={`font-mono-num ${row.is_void ? 'line-through text-red-500 opacity-60' : ''}`}>{v ? formatRp(v) : '-'}</span> },
    { key: 'kredit', label: 'Kredit', width: '130px', render: (v, row) => <span className={`font-mono-num ${row.is_void ? 'line-through text-red-500 opacity-60' : ''}`}>{v ? formatRp(v) : '-'}</span> },
    { key: 'saldo_kumulatif', label: 'Saldo', width: '140px', render: (v) => <span className="font-mono-num font-semibold">{formatRp(v)}</span> },
  ];

  // Kolom Rekap Akun Anak (Akun Header)
  const columnsRekapHeader = [
    { 
      key: 'kode', 
      label: 'Kode Akun', 
      width: '120px', 
      // render: (v, row) => ( // ARCHIVED: row unused
      render: (v) => (
        <span className="font-mono-num font-semibold text-blue-600 dark:text-blue-400">
          {v}
        </span>
      )
    },
    { 
      key: 'nama', 
      label: 'Nama Akun', 
      render: (v, row) => (
        <div className="flex items-center gap-2">
          <span>{v}</span>
          {row.is_leaf === 0 && (
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300 font-medium">
              Sub-Induk
            </span>
          )}
        </div>
      )
    },
    { key: 'saldo_awal', label: 'Saldo Awal', width: '135px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
    { key: 'mutasi_debit', label: 'Total Debit', width: '135px', render: (v) => <span className="font-mono-num text-emerald-600 dark:text-emerald-400">{v ? formatRp(v) : '-'}</span> },
    { key: 'mutasi_kredit', label: 'Total Kredit', width: '135px', render: (v) => <span className="font-mono-num text-red-600 dark:text-red-400">{v ? formatRp(v) : '-'}</span> },
    { key: 'saldo_akhir', label: 'Saldo Akhir', width: '145px', render: (v) => <span className="font-mono-num font-bold">{formatRp(v)}</span> },
    {
      key: 'aksi',
      label: 'Aksi',
      width: '100px',
      render: (_, row) => (
        <button
          type="button"
          onClick={() => handleDrillDownChild(row.kode)}
          className="px-2.5 py-1 text-xs font-medium rounded bg-[var(--color-bg)] hover:bg-[var(--color-border)] text-[var(--color-text)] border border-[var(--color-border)] transition-colors flex items-center gap-1 shadow-sm"
          title="Buka rincian mutasi akun ini"
        >
          🔍 Rincian
        </button>
      )
    }
  ];

  // Format pilihan COA untuk SearchableSelect
  const coaOptions = useMemo(() => {
    return accounts.map(a => {
      const isHeader = a.is_leaf === 0;
      return {
        value: a.kode,
        label: `${a.kode} - ${a.nama}${isHeader ? '  ★ [INDUK]' : ''}`,
        is_leaf: a.is_leaf,
      };
    });
  }, [accounts]);

  const totalDebit = data?.total_debit || 0;
  const totalKredit = data?.total_kredit || 0;
  const isHeaderMode = Boolean(data?.is_header);

  return (
    <div className="space-y-4">
      {/* Header Halaman */}
      <div className="flex items-center justify-between print:hidden">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-text)]">Buku Besar (General Ledger)</h1>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Rincian mutasi akun transaksi & rekap akun induk — REP-01</p>
        </div>
        <div className="flex gap-2">
          {headerBreadcrumb && (
            <Button variant="secondary" onClick={handleBackToHeader} className="flex items-center gap-1">
              ⬅️ Kembali ke Induk ({headerBreadcrumb.kode})
            </Button>
          )}
          <Button variant="secondary" onClick={handlePrintFull} disabled={!data} title="Cetak mutasi layar penuh ke printer">
            🖨️ Cetak Layar
          </Button>
          <Button variant="primary" disabled={!data || isHeaderMode || !filter.coa_kode} onClick={() => setPdfPreviewOpen(true)} title="Pratinjau dokumen PDF resmi via WeasyPrint">
            📄 Pratinjau PDF
          </Button>
        </div>
      </div>

      {/* Filter Card */}
      <Card padding="sm" className="print:hidden">
        <div className="flex flex-wrap gap-3 items-end">
          <div className="flex-1 min-w-[320px]">
            <label className="block text-xs text-[var(--color-muted)] mb-1">
              Cari & Pilih Akun (Ketik Kode atau Nama)
            </label>
            <SearchableSelect
              options={coaOptions}
              value={filter.coa_kode}
              onChange={handleSelectAccount}
              placeholder="-- Ketik untuk mencari Akun COA (Induk / Anak) --"
            />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Dari Tanggal</label>
            <input 
              type="date" 
              className={inputClass} 
              value={filter.start_date} 
              onChange={(e) => setFilter(p => ({ ...p, start_date: e.target.value }))} 
            />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Sampai Tanggal</label>
            <input 
              type="date" 
              className={inputClass} 
              value={filter.end_date} 
              onChange={(e) => setFilter(p => ({ ...p, end_date: e.target.value }))} 
            />
          </div>
          <Button variant="primary" size="sm" onClick={() => load()} className="mb-[2px]">
            Tampilkan
          </Button>
        </div>
      </Card>

      {/* Konten Laporan */}
      {data && (
        <div className="space-y-4">
          {/* Breadcrumb banner jika sedang drill-down */}
          {headerBreadcrumb && (
            <div className="p-3 bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 rounded-md flex items-center justify-between text-sm print:hidden">
              <div className="flex items-center gap-2">
                <span className="text-blue-700 dark:text-blue-300 font-medium">
                  Sedang meninjau anak dari: <strong>{headerBreadcrumb.kode} - {headerBreadcrumb.nama}</strong>
                </span>
              </div>
              <button
                type="button"
                onClick={handleBackToHeader}
                className="text-xs font-semibold text-blue-700 dark:text-blue-300 hover:underline"
              >
                ⬅️ Kembali ke Rekap Induk
              </button>
            </div>
          )}

          {/* KPI Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 print:hidden">
            <KpiCard 
              title={isHeaderMode ? "Konsolidasi Saldo Awal" : "Saldo Awal"} 
              value={formatRp(data.saldo_awal)} 
              color="neutral" 
            />
            <KpiCard 
              title={isHeaderMode ? "Total Mutasi Debit Anak" : "Mutasi Debit"} 
              value={formatRp(totalDebit)} 
              color="green" 
            />
            <KpiCard 
              title={isHeaderMode ? "Total Mutasi Kredit Anak" : "Mutasi Kredit"} 
              value={formatRp(totalKredit)} 
              color="red" 
            />
            <KpiCard 
              title={isHeaderMode ? "Konsolidasi Saldo Akhir" : "Saldo Akhir"} 
              value={formatRp(data.saldo_akhir)} 
              color="blue" 
            />
          </div>

          {/* MODE 1: REKAP AKUN INDUK (HEADER RECAP) */}
          {isHeaderMode ? (
            <Card padding="none" className="print:shadow-none print:border-none">
              <div className="p-4 border-b border-[var(--color-border)] flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs px-2 py-0.5 rounded font-bold bg-amber-100 text-amber-900 dark:bg-amber-950/60 dark:text-amber-300">
                      MODE REKAP INDUK
                    </span>
                    <h3 className="text-lg font-bold">
                      {data.coa_kode} - {data.coa_nama}
                    </h3>
                  </div>
                  <p className="text-xs text-[var(--color-muted)] mt-1">
                    Periode: {formatDate(filter.start_date)} s/d {formatDate(filter.end_date)} — Menampilkan rekap total untuk setiap akun anaknya
                  </p>
                </div>
                <div className="text-xs text-[var(--color-muted)]">
                  Total {data.children_rekap?.length || 0} Akun Turunan
                </div>
              </div>

              <DataTable 
                columns={columnsRekapHeader} 
                data={data.children_rekap || []} 
                loading={loading} 
                emptyText="Tidak ada akun anak di bawah akun induk ini." 
              />

              {/* Total Footer */}
              <div className="p-4 border-t border-[var(--color-border)] bg-[var(--color-bg)] flex justify-between items-center text-sm font-bold">
                <span>Total Konsolidasi Akun Induk</span>
                <span className="font-mono-num text-base text-blue-600 dark:text-blue-400">
                  {formatRp(data.saldo_akhir)}
                </span>
              </div>
            </Card>
          ) : (
            /* MODE 2: RINCIAN MUTASI AKUN ANAK (CHILD BREAKDOWN ANTI-BOM) */
            <Card padding="none" className="print:shadow-none print:border-none">
              <div className="p-4 border-b border-[var(--color-border)] flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-lg font-bold">
                    Buku Besar: {data.coa_kode} - {data.coa_nama}
                  </h3>
                  <p className="text-xs text-[var(--color-muted)] mt-0.5">
                    Periode: {formatDate(filter.start_date)} s/d {formatDate(filter.end_date)}
                  </p>
                </div>

                {/* Anti-BOM Filter Pencarian & Pengaturan Halaman */}
                <div className="flex items-center gap-2 print:hidden">
                  <input
                    type="text"
                    placeholder="Saring no dok / ket..."
                    value={mutationSearch}
                    onChange={(e) => {
                      setMutationSearch(e.target.value);
                      setPage(1);
                    }}
                    className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] w-44"
                  />
                  <select
                    value={pageSize}
                    onChange={(e) => {
                      setPageSize(Number(e.target.value));
                      setPage(1);
                    }}
                    className="px-2 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none"
                    title="Jumlah baris per halaman (Anti-BOM)"
                  >
                    <option value={25}>25 / hal</option>
                    <option value={50}>50 / hal</option>
                    <option value={100}>100 / hal</option>
                    <option value={0}>Semua</option>
                  </select>
                </div>
              </div>
              
              <DataTable 
                columns={columnsMutasi} 
                data={paginatedMutations} 
                loading={loading} 
                emptyText="Tidak ada mutasi di periode ini." 
              />
              
              {/* Pagination Bar (Anti-BOM) */}
              {pageSize > 0 && filteredMutations.length > pageSize && (
                <div className="p-3 border-t border-[var(--color-border)] flex items-center justify-between text-xs text-[var(--color-muted)] print:hidden">
                  <div>
                    Menampilkan {Math.min((page - 1) * pageSize + 1, filteredMutations.length)} - {Math.min(page * pageSize, filteredMutations.length)} dari {filteredMutations.length} transaksi
                  </div>
                  <div className="flex items-center gap-1">
                    <Button 
                      variant="secondary" 
                      size="sm" 
                      disabled={page <= 1} 
                      onClick={() => setPage(p => Math.max(1, p - 1))}
                    >
                      ◀ Sebelumnya
                    </Button>
                    <span className="px-2 font-medium text-[var(--color-text)]">
                      {page} / {totalPages}
                    </span>
                    <Button 
                      variant="secondary" 
                      size="sm" 
                      disabled={page >= totalPages} 
                      onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                    >
                      Selanjutnya ▶
                    </Button>
                  </div>
                </div>
              )}

              {/* Print only totals */}
              <div className="hidden print:flex p-4 border-t-2 border-black justify-between font-bold text-base">
                <span>Saldo Akhir</span>
                <span className="font-mono-num">{formatRp(data.saldo_akhir)}</span>
              </div>
            </Card>
          )}
        </div>
      )}

      <PdfPreviewModal
        isOpen={pdfPreviewOpen}
        onClose={() => setPdfPreviewOpen(false)}
        title={`Pratinjau PDF Buku Besar — ${data?.coa_kode || filter.coa_kode || ''}`}
        subtitle={data ? `${data.coa_kode} - ${data.coa_nama} • Periode ${formatDate(filter.start_date)} s/d ${formatDate(filter.end_date)}` : ''}
        loadPdf={() => {
          const year = filter.start_date ? filter.start_date.split('-')[0] : new Date().getFullYear().toString();
          const month = filter.start_date ? filter.start_date.split('-')[1] : null;
          return fetchBukuBesarPdfBlob(filter.coa_kode, year, month);
        }}
      />
    </div>
  );
}
