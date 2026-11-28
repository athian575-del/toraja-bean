import { useState } from 'react';
import { Card, Button } from '../components/ui';
import { GET } from '../api/client';
import { fetchTrialBalancePdfBlob } from '../api/reports';
import PdfPreviewModal from '../components/PdfPreviewModal';
import { useToast } from '../context/ToastContext';
import { formatUang } from '../utils/format';

const formatSaldoAkuntansi = (val) => {
  if (val === null || val === undefined || val === '') return 'Rp 0';
  const num = Number(val);
  if (Number.isNaN(num)) return 'Rp 0';
  if (num < 0) return `(${formatUang(Math.abs(num))})`;
  return formatUang(num);
};

export default function TrialBalancePage() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);
  const [year, setYear] = useState(new Date().getFullYear().toString());
  const [month, setMonth] = useState((new Date().getMonth() + 1).toString().padStart(2, '0'));
  const { toast } = useToast();

  const fetchLaporan = async () => {
    if (!year) {
      toast('Tahun wajib diisi', 'error');
      return;
    }
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (year) params.append('year', year);
      if (month) params.append('month', month);

      const res = await GET(`/reports/trial-balance?${params.toString()}`);
      const list = Array.isArray(res) ? res : (res?.rows || []);
      setData(list);
    } catch (err) {
      toast(err.message || 'Data Trial Balance belum dapat dimuat (API Error).', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="space-y-4 p-4">
      <div className="flex items-center justify-between print:hidden">
        <div>
          <h2 className="text-xl font-bold text-[var(--color-text)]">Neraca Lajur / Trial Balance (REP-01)</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Ringkasan saldo debit dan kredit seluruh akun COA</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={handlePrint} disabled={!data || data.length === 0}>
            🖨️ Cetak
          </Button>
          <Button variant="primary" disabled={!year || !data || data.length === 0} onClick={() => setPdfPreviewOpen(true)}>
            📄 Pratinjau PDF
          </Button>
        </div>
      </div>

      <Card style={{ marginBottom: '20px' }} className="print:hidden">
        <div style={{ display: 'flex', gap: '15px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Tahun</label>
            <input 
              type="text" 
              className="input-field" 
              value={year} 
              onChange={(e) => setYear(e.target.value)} 
            />
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Bulan</label>
            <select 
              className="input-field"
              value={month}
              onChange={(e) => setMonth(e.target.value)}
            >
              <option value="">Semua Bulan</option>
              {Array.from({length: 12}).map((_, i) => (
                <option key={i+1} value={(i+1).toString().padStart(2, '0')}>{i+1}</option>
              ))}
            </select>
          </div>
          <div>
            <Button variant="primary" onClick={fetchLaporan} disabled={loading}>
              {loading ? 'Memuat...' : 'Tampilkan'}
            </Button>
          </div>
        </div>
      </Card>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr>
                <th>Kode Akun</th>
                <th>Nama Akun</th>
                <th style={{ textAlign: 'right' }}>Saldo Awal</th>
                <th style={{ textAlign: 'right' }}>Debit</th>
                <th style={{ textAlign: 'right' }}>Kredit</th>
                <th style={{ textAlign: 'right' }}>Saldo Akhir</th>
              </tr>
            </thead>
            <tbody>
              {data && data.length > 0 ? (
                data.map((row, idx) => (
                  <tr key={idx}>
                    <td>{row.kode}</td>
                    <td>{row.nama}</td>
                    <td style={{ textAlign: 'right' }}>{formatSaldoAkuntansi(row.saldo_awal_periode ?? row.saldo_awal)}</td>
                    <td style={{ textAlign: 'right' }}>{formatUang(row.debit)}</td>
                    <td style={{ textAlign: 'right' }}>{formatUang(row.kredit)}</td>
                    <td style={{ textAlign: 'right', fontWeight: 'bold' }}>{formatSaldoAkuntansi(row.saldo_akhir)}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '20px' }}>
                    Data belum tersedia atau gagal dimuat.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <PdfPreviewModal
        isOpen={pdfPreviewOpen}
        onClose={() => setPdfPreviewOpen(false)}
        title={`Pratinjau PDF Trial Balance — ${month ? `Bulan ${month}/${year}` : `Tahun ${year}`}`}
        subtitle={`Neraca Lajur / Trial Balance periode ${month ? `${month}/${year}` : `Tahun ${year}`}`}
        loadPdf={() => fetchTrialBalancePdfBlob({ tahun: year, bulan: month })}
      />
    </div>
  );
}
