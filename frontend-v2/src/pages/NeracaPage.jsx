import { formatRp } from '../utils/format';
import { CurrencyInput } from '../components/ui';
import { useState, useEffect, useCallback } from 'react';
import { Card, Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { getNeraca, fetchNeracaPdfBlob } from '../api/reports';
import PdfPreviewModal from '../components/PdfPreviewModal';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
 * ============================================================================== */

const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

export default function NeracaPage() {
  const { toast } = useToast();
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);
  
  const curDate = new Date();
  const [filter, setFilter] = useState({
    tahun: curDate.getFullYear().toString(),
    bulan: (curDate.getMonth() + 1).toString().padStart(2, '0'),
  });

  const load = useCallback(() => {
    setLoading(true);
    getNeraca(filter)
      .then(setData)
      .catch((e) => toast(e?.message || 'Gagal memuat laporan neraca', 'error'))
      .finally(() => setLoading(false));
  }, [filter, toast]);

  useEffect(() => {
    const timer = window.setTimeout(load, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const printReport = () => {
    window.print();
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between print:hidden">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-text)]">Neraca</h1>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Laporan Posisi Keuangan / Balance Sheet — REP-03</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={printReport}>🖨️ Cetak</Button>
          <Button variant="primary" disabled={loading} onClick={() => setPdfPreviewOpen(true)}>
            📄 Pratinjau PDF
          </Button>
        </div>
      </div>

      <Card padding="sm" className="print:hidden">
        <div className="flex gap-3 items-center">
          <select className={`${inputClass} max-w-[120px]`} value={filter.bulan} onChange={(e) => setFilter(p => ({ ...p, bulan: e.target.value }))}>
            {Array.from({ length: 12 }, (_, i) => i + 1).map(m => (
              <option key={m} value={m.toString().padStart(2, '0')}>Bulan {m}</option>
            ))}
          </select>
          <CurrencyInput  className={`${inputClass} max-w-[100px]`} value={filter.tahun} onChange={(e) => setFilter(p => ({ ...p, tahun: e.target.value }))} />
          <Button variant="secondary" size="sm" onClick={load}>Tampilkan</Button>
        </div>
      </Card>

      {loading ? (
        <Card padding="lg" className="text-center text-[var(--color-muted)]">Memuat laporan...</Card>
      ) : data ? (
        <div className="bg-[var(--color-card)] text-[var(--color-text)] p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none print:bg-white print:text-black">
          <div className="text-center mb-8 border-b border-[var(--color-border)] pb-4">
            <h1 className="text-xl font-bold uppercase tracking-wide">Laporan Posisi Keuangan (Neraca)</h1>
            <p className="text-sm mt-1">Per {new Date(filter.tahun, filter.bulan, 0).toLocaleDateString('id-ID', { day: 'numeric', month: 'long', year: 'numeric' })}</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 text-sm">
            
            {/* ASET */}
            <div className="space-y-6">
              <div>
                <h3 className="font-bold border-b-2 border-[var(--color-text)] pb-1 mb-2 text-lg">ASET</h3>
                <div className="space-y-4">
                  {(data.aset?.kategori || []).map(kat => (
                    <div key={kat.nama}>
                      <h4 className="font-semibold text-[var(--color-text)] italic border-b border-[var(--color-border)] pb-1 mb-1">{kat.nama}</h4>
                      <table className="w-full">
                        <tbody>
                          {(kat.lines || []).map(l => (
                            <tr key={l.coa_kode}>
                              <td className="py-1 pl-2 w-20 text-[var(--color-muted)] font-mono-num text-xs">{l.coa_kode}</td>
                              <td className="py-1">{l.coa_nama}</td>
                              <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      <div className="flex justify-between font-semibold mt-1 pt-1 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
                        <span>Total {kat.nama}</span>
                        <span className="font-mono-num">{formatRp(kat.total)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="flex justify-between font-bold text-lg border-y-4 border-double border-[var(--color-text)] py-3 bg-[var(--color-blue-light)] px-2 rounded">
                <span>TOTAL ASET</span>
                <span className="font-mono-num">{formatRp(data.aset?.total_semua || 0)}</span>
              </div>
            </div>

            {/* LIABILITAS DAN EKUITAS */}
            <div className="space-y-6">
              
              {/* LIABILITAS */}
              <div>
                <h3 className="font-bold border-b-2 border-[var(--color-text)] pb-1 mb-2 text-lg">LIABILITAS (KEWAJIBAN)</h3>
                <div className="space-y-4">
                  {(data.liabilitas?.kategori || []).map(kat => (
                    <div key={kat.nama}>
                      <h4 className="font-semibold text-[var(--color-text)] italic border-b border-[var(--color-border)] pb-1 mb-1">{kat.nama}</h4>
                      <table className="w-full">
                        <tbody>
                          {(kat.lines || []).map(l => (
                            <tr key={l.coa_kode}>
                              <td className="py-1 pl-2 w-20 text-[var(--color-muted)] font-mono-num text-xs">{l.coa_kode}</td>
                              <td className="py-1">{l.coa_nama}</td>
                              <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      <div className="flex justify-between font-semibold mt-1 pt-1 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
                        <span>Total {kat.nama}</span>
                        <span className="font-mono-num">{formatRp(kat.total)}</span>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="flex justify-between font-bold mt-2 pt-2 border-t-2 border-[var(--color-text)] py-1 px-1">
                  <span>Total Liabilitas</span>
                  <span className="font-mono-num">{formatRp(data.liabilitas?.total_semua || 0)}</span>
                </div>
              </div>

              {/* EKUITAS */}
              <div>
                <h3 className="font-bold border-b-2 border-[var(--color-text)] pb-1 mb-2 text-lg mt-6">EKUITAS (MODAL)</h3>
                <div className="space-y-4">
                  {(data.ekuitas?.kategori || [])
                    .filter((kat) => (kat.lines?.length || 0) > 0 || Number(kat.total || 0) !== 0)
                    .map(kat => (
                    <div key={kat.nama}>
                      <h4 className="font-semibold text-[var(--color-text)] italic border-b border-[var(--color-border)] pb-1 mb-1">{kat.nama}</h4>
                      <table className="w-full">
                        <tbody>
                          {(kat.lines || []).map(l => (
                            <tr key={l.coa_kode}>
                              <td className="py-1 pl-2 w-20 text-[var(--color-muted)] font-mono-num text-xs">{l.coa_kode}</td>
                              <td className="py-1">{l.coa_nama}</td>
                              <td className="py-1 text-right font-mono-num">{formatRp(l.saldo)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      <div className="flex justify-between font-semibold mt-1 pt-1 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
                        <span>Total {kat.nama}</span>
                        <span className="font-mono-num">{formatRp(kat.total)}</span>
                      </div>
                    </div>
                  ))}
                  
                  {/* Laba/Rugi Tahun Berjalan (di-inject backend) */}
                  <div className="flex justify-between font-semibold mt-2 py-1 px-1 text-[var(--color-info)] bg-[var(--color-blue-light)]/50">
                    <span>Laba (Rugi) Tahun Berjalan</span>
                    <span className="font-mono-num">{formatRp(data.ekuitas?.laba_rugi_berjalan || 0)}</span>
                  </div>
                </div>
                <div className="flex justify-between font-bold mt-2 pt-2 border-t-2 border-[var(--color-text)] py-1 px-1">
                  <span>Total Ekuitas</span>
                  <span className="font-mono-num">{formatRp(data.ekuitas?.total_semua || 0)}</span>
                </div>
              </div>

              {/* TOTAL LIABILITAS + EKUITAS */}
              <div className="flex justify-between font-bold text-lg border-y-4 border-double border-[var(--color-text)] py-3 bg-[var(--color-blue-light)] px-2 rounded mt-8">
                <span>TOTAL LIAB. & EKUITAS</span>
                <span className={`font-mono-num ${!data.is_balance ? 'text-[var(--color-error)]' : ''}`}>
                  {formatRp(data.total_liabilitas_ekuitas || 0)}
                </span>
              </div>
            </div>
            
          </div>

          {!data.is_balance && (
            <div className="mt-8 p-4 bg-[var(--color-red-light)] text-[var(--color-error)] border border-[var(--color-red-light)] rounded text-center print:hidden">
              <p className="font-bold">⚠️ NERACA TIDAK SEIMBANG (UNBALANCED)</p>
              <p className="text-sm">Terdapat selisih sebesar {formatRp(Math.abs(parseFloat(data.selisih || 0)))}. Harap periksa jurnal atau mapping Chart of Accounts (COA).</p>
            </div>
          )}

        </div>
      ) : null}

      <PdfPreviewModal
        isOpen={pdfPreviewOpen}
        onClose={() => setPdfPreviewOpen(false)}
        title={`Pratinjau PDF Neraca — Periode ${filter.bulan}/${filter.tahun}`}
        subtitle={`Laporan Posisi Keuangan (Neraca) per akhir bulan ${filter.bulan}/${filter.tahun}`}
        loadPdf={() => fetchNeracaPdfBlob(filter)}
      />
    </div>
  );
}
