import { useState, useEffect, useCallback } from 'react';
import { Modal, Button } from './ui';
import { exportStatementsFull } from '../api/bank';
import { formatRupiah as fmt } from '../utils/format';

/* ==============================================================================
   [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS
   const fmt = (val) => {
     if (val == null || val === '') return 'Rp 0';
     return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR' }).format(val);
   };
   ============================================================================== */

const fmtDate = (d) => {
  if (!d) return '-';
  try { return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: 'long', year: 'numeric' }); }
  catch { return d; }
};

const labelPeriode = (p) => {
  if (!p) return '';
  const [y, m] = p.split('-');
  const bulan = ['', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
    'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];
  return `${bulan[parseInt(m, 10)] || m} ${y}`;
};

const TH = { padding: '6px 8px', textAlign: 'left', fontWeight: 'bold', fontSize: '10px', border: '1px solid #e5e7eb' };
const TD = { padding: '5px 8px', fontSize: '10px', border: '1px solid #e5e7eb', verticalAlign: 'top' };

function PrintLayout({ data, periode, branchName, filterArah, filterStatus, showSaldo }) {
  const totalDB = data.filter(r => r.arah === 'DB').reduce((a, r) => a + (r.nominal || 0), 0);
  const totalCR = data.filter(r => r.arah === 'CR').reduce((a, r) => a + (r.nominal || 0), 0);
  const net = totalCR - totalDB;
  const filterDesc = [
    filterStatus && filterStatus !== 'ALL' ? `Status: ${filterStatus}` : null,
    filterArah   && filterArah   !== 'ALL' ? `Arah: ${filterArah}`     : null,
  ].filter(Boolean).join(' · ') || 'Semua Transaksi';

  return (
    <div style={{ fontFamily: 'Arial, sans-serif', fontSize: '11px', color: '#111', padding: '20px' }}>
      <div style={{ borderBottom: '2px solid #222', paddingBottom: '8px', marginBottom: '14px' }}>
        <div style={{ fontSize: '15px', fontWeight: 'bold' }}>{branchName || 'PERUSAHAAN'}</div>
        <div style={{ fontSize: '13px', fontWeight: 'bold', marginTop: '4px' }}>LAPORAN MUTASI REKENING BANK</div>
        <div style={{ fontSize: '11px', marginTop: '4px', color: '#555' }}>
          Periode: {labelPeriode(periode)} &nbsp;&middot;&nbsp; {filterDesc}
        </div>
        <div style={{ fontSize: '10px', color: '#888', marginTop: '2px' }}>
          Dicetak: {new Date().toLocaleDateString('id-ID', { day: '2-digit', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' })}
        </div>
      </div>
      <table style={{ width: '100%', borderCollapse: 'collapse', tableLayout: 'auto' }}>
        <thead>
          <tr style={{ background: '#f3f4f6' }}>
            <th style={TH}>No</th>
            <th style={TH}>Tanggal</th>
            <th style={{ ...TH, maxWidth: '220px' }}>Keterangan</th>
            <th style={TH}>Arah</th>
            <th style={{ ...TH, textAlign: 'right' }}>Nominal</th>
            {showSaldo && <th style={{ ...TH, textAlign: 'right' }}>Saldo Setelah</th>}
            <th style={TH}>COA Lawan</th>
            <th style={TH}>Nama Pihak</th>
            <th style={TH}>Status</th>
          </tr>
        </thead>
        <tbody>
          {data.map((r, i) => (
            <tr key={r.index_id || i} style={{ background: i % 2 === 0 ? '#fff' : '#f9fafb' }}>
              <td style={TD}>{i + 1}</td>
              <td style={{ ...TD, whiteSpace: 'nowrap' }}>{fmtDate(r.tanggal)}</td>
              <td style={{ ...TD, maxWidth: '220px', wordBreak: 'break-word' }}>
                <div style={{ fontWeight: 600 }}>{r.keterangan || '-'}</div>
                {r.tipe_transaksi && <div style={{ fontSize: '9px', color: '#888', marginTop: '2px' }}>{r.tipe_transaksi}</div>}
                <div style={{ fontSize: '9px', fontFamily: 'monospace', color: '#bbb' }}>{r.index_id}</div>
              </td>
              <td style={{ ...TD, textAlign: 'center', fontWeight: 700, color: r.arah === 'CR' ? '#166534' : '#991b1b' }}>{r.arah}</td>
              <td style={{ ...TD, textAlign: 'right', fontWeight: 700, color: r.arah === 'CR' ? '#166534' : '#991b1b' }}>
                {r.arah === 'CR' ? '+' : '-'}{fmt(r.nominal)}
              </td>
              {showSaldo && (
                <td style={{ ...TD, textAlign: 'right', color: '#2563eb' }}>{r.saldo_setelah != null ? fmt(r.saldo_setelah) : '-'}</td>
              )}
              <td style={{ ...TD, fontFamily: 'monospace', fontSize: '10px' }}>{r.coa_lawan || '-'}</td>
              <td style={TD}>{r.nama_pihak || '-'}</td>
              <td style={{ ...TD, textAlign: 'center', fontSize: '9px', fontWeight: 600, color: r.status === 'POSTED' ? '#166534' : '#92400e' }}>{r.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div style={{ marginTop: '16px', borderTop: '1px solid #ddd', paddingTop: '10px', display: 'flex', justifyContent: 'space-between' }}>
        <div style={{ fontSize: '10px', color: '#555' }}>Total baris: <b>{data.length}</b></div>
        <div style={{ textAlign: 'right', fontSize: '11px' }}>
          <div>Total Debit (Keluar): <b style={{ color: '#991b1b' }}>{fmt(totalDB)}</b></div>
          <div>Total Kredit (Masuk): <b style={{ color: '#166534' }}>{fmt(totalCR)}</b></div>
          <div style={{ borderTop: '1px solid #ccc', paddingTop: '4px', marginTop: '4px', fontWeight: 'bold' }}>
            Net: <span style={{ color: net >= 0 ? '#166534' : '#991b1b' }}>{net >= 0 ? '+' : ''}{fmt(net)}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function BankExportPanel({
  isOpen, onClose,
  filteredData = [],
  filterPeriode = '',
  filterStatus  = 'ALL',
  filterArah    = 'ALL',
  branchName    = '',
  accountId     = null,
}) {
  const [activeTab,  setActiveTab]  = useState('laporan');
  const [showSaldo,  setShowSaldo]  = useState(false);
  const [showRefId,  setShowRefId]  = useState(false);
  const [isPrinting, setIsPrinting] = useState(false);

  useEffect(() => {
    // ARCHIVED: if (isOpen) { setActiveTab('laporan'); setIsPrinting(false); }
    if (isOpen) {
      const timer = window.setTimeout(() => {
        setActiveTab('laporan');
        setIsPrinting(false);
      }, 0);
      return () => window.clearTimeout(timer);
    }
  }, [isOpen]);

  useEffect(() => {
    if (!isPrinting) return;
    const timer = setTimeout(() => { window.print(); setIsPrinting(false); }, 200);
    return () => clearTimeout(timer);
  }, [isPrinting]);

  const handleExportLaporan = useCallback(() => {
    if (filteredData.length === 0) return;
    const headers = [
      'No', 'Tanggal', 'Keterangan',
      ...(showRefId ? ['Key/Ref'] : []),
      'Tipe Transaksi', 'Arah', 'Nominal',
      ...(showSaldo ? ['Saldo Setelah'] : []),
      'COA Lawan', 'Nama Pihak', 'Status',
    ];
    const csvRows = filteredData.map((r, i) => [
      i + 1, r.tanggal || '',
      '"' + (r.keterangan || '').replace(/"/g, '""') + '"',
      ...(showRefId ? [r.index_id || ''] : []),
      r.tipe_transaksi || '', r.arah || '', r.nominal || 0,
      ...(showSaldo ? [r.saldo_setelah ?? ''] : []),
      r.coa_lawan || '',
      '"' + (r.nama_pihak || '').replace(/"/g, '""') + '"',
      r.status || '',
    ]);
    const csv = '\uFEFF' + headers.join(',') + '\n' + csvRows.map(r => r.join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `Laporan_Bank_${filterPeriode}${filterStatus !== 'ALL' ? '_' + filterStatus : ''}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }, [filteredData, filterPeriode, filterStatus, showSaldo, showRefId]);

  const handleExportFull = useCallback(() => {
    exportStatementsFull({
      ...(accountId    ? { account_id: accountId }  : {}),
      ...(filterPeriode ? { periode: filterPeriode } : {}),
    });
  }, [accountId, filterPeriode]);

  const totalDB = filteredData.filter(r => r.arah === 'DB').reduce((a, r) => a + (r.nominal || 0), 0);
  const totalCR = filteredData.filter(r => r.arah === 'CR').reduce((a, r) => a + (r.nominal || 0), 0);

  return (
    <>
      <style>{`
        @media print {
          @page { margin: 10mm; }
          #root { display: none !important; }
          body * { visibility: hidden; }
          #bank-print-frame, #bank-print-frame * { visibility: visible; }
          #bank-print-frame {
            position: absolute; left: 0; top: 0; width: 100%;
            display: block !important;
            background: white !important;
            margin: 0 !important;
            padding: 0 !important;
          }
          .fixed, .absolute, .overflow-hidden, .overflow-y-auto, .custom-scrollbar { 
            position: static !important; overflow: visible !important; height: auto !important; max-height: none !important; 
          }
          .bg-black\\/50 { background: transparent !important; }
          .shadow-\\[var\\(--shadow-lg\\)\\] { box-shadow: none !important; }
          .rounded-xl { border-radius: 0 !important; border: none !important; }
          body { background: white !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
        }
      `}</style>
      <Modal isOpen={isOpen} onClose={onClose} title="Export &amp; Cetak — Mutasi Bank" size="md">
        <div onChange={(e) => e.stopPropagation()}>
          <div id="bank-print-frame" className="hidden print:block">
            {isOpen && (
              <PrintLayout data={filteredData} periode={filterPeriode} branchName={branchName}
                filterArah={filterArah} filterStatus={filterStatus} showSaldo={showSaldo} />
            )}
          </div>
          <div className="flex border-b border-[var(--color-border)] mb-5">
          {[
            { key: 'laporan', icon: '📊', label: 'Export Laporan',    sub: 'Terformat · filter aktif' },
            { key: 'full',    icon: '💾', label: 'Export Data Penuh', sub: 'Semua kolom · dari server' },
          ].map(t => (
            <button key={t.key} id={`bank-export-tab-${t.key}`}
              onClick={() => setActiveTab(t.key)}
              className={`flex-1 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors text-left ${
                activeTab === t.key
                  ? 'border-[var(--color-blue)] text-[var(--color-blue)]'
                  : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              {t.icon} {t.label}
              <div className="text-[10px] font-normal opacity-60 mt-0.5">{t.sub}</div>
            </button>
          ))}
        </div>

        {activeTab === 'laporan' && (
          <div className="space-y-4">
            <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] space-y-1.5 text-sm">
              <div className="flex justify-between"><span className="text-[var(--color-muted)]">Periode</span><b>{labelPeriode(filterPeriode) || '-'}</b></div>
              <div className="flex justify-between"><span className="text-[var(--color-muted)]">Filter aktif</span>
                <span>{[filterStatus !== 'ALL' && filterStatus, filterArah !== 'ALL' && filterArah].filter(Boolean).join(', ') || 'Semua'}</span>
              </div>
              <div className="flex justify-between"><span className="text-[var(--color-muted)]">Jumlah baris</span><b>{filteredData.length}</b></div>
              <div className="border-t border-[var(--color-border)] pt-1.5 mt-1 space-y-1">
                <div className="flex justify-between"><span className="text-[var(--color-muted)]">Total Debit (Keluar)</span><b className="text-red-600">- {fmt(totalDB)}</b></div>
                <div className="flex justify-between"><span className="text-[var(--color-muted)]">Total Kredit (Masuk)</span><b className="text-green-700">+ {fmt(totalCR)}</b></div>
              </div>
            </div>
            <div>
              <div className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider mb-2">Opsi Kolom</div>
              <div className="space-y-2">
                <label className="flex items-center gap-2 text-sm cursor-pointer select-none">
                  <input id="bank-export-show-saldo" type="checkbox" checked={showSaldo} onChange={e => setShowSaldo(e.target.checked)} className="rounded" />
                  Sertakan kolom Saldo Setelah
                </label>
                <label className="flex items-center gap-2 text-sm cursor-pointer select-none">
                  <input id="bank-export-show-refid" type="checkbox" checked={showRefId} onChange={e => setShowRefId(e.target.checked)} className="rounded" />
                  Sertakan Key/Ref ID
                </label>
              </div>
            </div>
            {filteredData.length === 0 && (
              <div className="text-sm text-[var(--color-muted)] text-center py-4 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
                Tidak ada data sesuai filter aktif.
              </div>
            )}
            <div className="flex gap-2 pt-1">
              <Button id="bank-export-csv-btn" disabled={filteredData.length === 0} onClick={handleExportLaporan}
                className="flex-1 bg-[var(--color-bg)] text-[var(--color-text)] border border-[var(--color-border)] hover:bg-[var(--color-border)]">
                ⬇ Unduh CSV Laporan
              </Button>
              <Button id="bank-export-print-btn" disabled={filteredData.length === 0} onClick={() => setIsPrinting(true)} className="flex-1">
                🖨 Cetak Laporan
              </Button>
            </div>
            <p className="text-[10px] text-[var(--color-muted)] text-center">Hanya baris yang ditampilkan (filter aktif). Format human-readable.</p>
          </div>
        )}

        {activeTab === 'full' && (
          <div className="space-y-4">
            <div className="p-4 rounded-lg border border-amber-200 bg-amber-50 text-sm space-y-2">
              <div className="font-semibold text-amber-800">⚠️ Export Data Teknis</div>
              <p className="text-amber-700 text-xs leading-relaxed">
                Mengunduh <b>semua kolom database</b> dari server — termasuk kolom internal (version, ref_module, ref_kode, semua kode pihak, timestamp). Tanpa batas jumlah baris. Digunakan untuk migrasi data, audit teknis, atau backup.
              </p>
            </div>
            <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] space-y-1.5 text-sm">
              <div className="flex justify-between"><span className="text-[var(--color-muted)]">Periode</span><b>{labelPeriode(filterPeriode) || 'Semua periode'}</b></div>
              <div className="flex justify-between"><span className="text-[var(--color-muted)]">Rekening</span><b>{accountId ? `ID #${accountId}` : 'Semua rekening'}</b></div>
              <div className="flex justify-between"><span className="text-[var(--color-muted)]">Status dicakup</span><span className="text-amber-700 font-semibold">STAGING + POSTED</span></div>
            </div>
            <div>
              <div className="text-xs font-semibold text-[var(--color-muted)] uppercase tracking-wider mb-1.5">Kolom yang diexport:</div>
              <div className="font-mono bg-[var(--color-bg)] border border-[var(--color-border)] rounded p-2 leading-relaxed text-[10px] text-[var(--color-muted)]">
                index_id · account_kode · bank_nama · nama_rekening · tanggal · periode · keterangan · tipe_transaksi · arah · nominal · saldo_setelah · status · flag_export · coa_lawan · cost_center · nama_pihak · customer_kode · vendor_kode · employee_kode · worker_kode · ref_module · ref_kode · version · created_at
              </div>
            </div>
            <Button id="bank-export-full-btn" onClick={handleExportFull} className="w-full">
              💾 Unduh CSV Data Penuh
            </Button>
            <p className="text-[10px] text-[var(--color-muted)] text-center">
              File: BankFull_{accountId != null ? `${accountId}` : 'ALL'}_{filterPeriode || 'ALL'}_[timestamp].csv
            </p>
            </div>
          )}
        </div>
      </Modal>
    </>
  );
}