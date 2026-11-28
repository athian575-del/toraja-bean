import { formatUang } from '../utils/format';
import { useState } from 'react';
import { Card, Button } from '../components/ui';
import { GET } from '../api/client';
import { downloadPayrollKasbon } from '../api/reports';
import { useToast } from '../context/ToastContext';

export default function LapRepKasbonPage() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [toDate, setToDate] = useState('');
  const { toast } = useToast();

  const fetchLaporan = async () => {
    if (!toDate) {
      toast('Tanggal posisi saldo wajib diisi', 'error');
      return;
    }
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (toDate) params.append('to_date', toDate);

      const res = await GET(`/payroll/reports/kasbon?${params.toString()}`);
      setData(res || []);
    } catch (err) {
      toast(err.message || 'Gagal memuat laporan kasbon', 'error');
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

  const [downloading, setDownloading] = useState(false);
  const handleDownload = async () => {
    if (!toDate) {
      toast('Tanggal posisi saldo wajib diisi untuk mengunduh PDF', 'error');
      return;
    }
    setDownloading(true);
    try {
      await downloadPayrollKasbon(toDate);
    } catch (err) {
      toast(err?.message || 'Gagal mengunduh laporan PDF', 'error');
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="space-y-4 p-4">
      <h2 className="text-xl font-semibold mb-4">Outstanding Kasbon (PAY-08)</h2>
      <Card style={{ marginBottom: '20px' }}>
        <div style={{ display: 'flex', gap: '15px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Posisi Saldo per Tanggal</label>
            <input 
              type="date" 
              className="input-field" 
              value={toDate} 
              onChange={(e) => setToDate(e.target.value)} 
            />
          </div>
          <div>
            <Button variant="primary" onClick={fetchLaporan} disabled={loading || downloading}>
              {loading ? 'Memuat...' : 'Tampilkan'}
            </Button>
          </div>
          <div>
            <Button variant="secondary" onClick={handleDownload} disabled={loading || downloading} loading={downloading}>
              Unduh PDF
            </Button>
          </div>
        </div>
      </Card>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr>
                <th>Tipe Personel</th>
                <th>Kode Personel</th>
                <th>Nama</th>
                <th style={{ textAlign: 'right' }}>Saldo Outstanding</th>
              </tr>
            </thead>
            <tbody>
              {data && data.length > 0 ? (
                data.map((row, idx) => (
                  <tr key={idx}>
                    <td>{row.tipe}</td>
                    <td>{row.person_kode}</td>
                    <td>{row.nama}</td>
                    <td style={{ textAlign: 'right', color: 'var(--red)', fontWeight: 'bold' }}>{formatUang(row.saldo_outstanding)}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="4" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '20px' }}>
                    Tidak ada data kasbon pada kriteria ini.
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
