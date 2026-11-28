import { formatUang } from '../utils/format';
import { useState } from 'react';
import { Card, Button } from '../components/ui';
import { GET } from '../api/client';
import { useToast } from '../context/ToastContext';

export default function LapRepGrupPage() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const { toast } = useToast();

  const fetchLaporan = async () => {
    if (!fromDate || !toDate) {
      toast('Tanggal Mulai dan Sampai wajib diisi', 'error');
      return;
    }
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (fromDate) params.append('from_date', fromDate);
      if (toDate) params.append('to_date', toDate);

      const res = await GET(`/payroll/reports/upah-per-grup?${params.toString()}`);
      setData(res || []);
    } catch (err) {
      toast(err.message || 'Gagal memuat laporan grup', 'error');
    } finally {
      setLoading(false);
    }
  };

/* ==============================================================================
   * [CONSOLIDATED TO src/utils/format]
   * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
   * const formatUang = (val) => {
   *   return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR' }).format(val || 0);
   * };
   * ============================================================================== */

  return (
    <div className="space-y-4 p-4">
      <h2 className="text-xl font-semibold mb-4">Laporan Gaji Per Grup (PAY-05)</h2>
      <Card style={{ marginBottom: '20px' }}>
        <div style={{ display: 'flex', gap: '15px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Mulai Tanggal</label>
            <input 
              type="date" 
              className="input-field" 
              value={fromDate} 
              onChange={(e) => setFromDate(e.target.value)} 
            />
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Sampai Tanggal</label>
            <input 
              type="date" 
              className="input-field" 
              value={toDate} 
              onChange={(e) => setToDate(e.target.value)} 
            />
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
                <th>Grup / Mandor</th>
                <th style={{ textAlign: 'center' }}>Jml Orang</th>
                <th style={{ textAlign: 'right' }}>Total Upah Bruto</th>
                <th style={{ textAlign: 'right' }}>Total Potongan</th>
                <th style={{ textAlign: 'right' }}>Take Home Pay</th>
              </tr>
            </thead>
            <tbody>
              {data && data.length > 0 ? (
                data.map((row, idx) => (
                  <tr key={idx}>
                    <td>{row.kode} - {row.group_nama}</td>
                    <td style={{ textAlign: 'center' }}>{row.jml_orang}</td>
                    <td style={{ textAlign: 'right' }}>{formatUang(row.total_bruto)}</td>
                    <td style={{ textAlign: 'right', color: 'var(--red)' }}>{formatUang(row.total_potongan)}</td>
                    <td style={{ textAlign: 'right', color: 'var(--green)' }}>{formatUang(row.total_netto)}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="5" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '20px' }}>
                    Tidak ada data untuk kriteria ini.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
