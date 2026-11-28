import { useState, useMemo } from 'react';
import { Card, Button } from '../components/ui';
import { GET } from '../api/client';
import { downloadPayrollRekapGaji, downloadPayrollBpjs, downloadPayrollPph21 } from '../api/reports';
import { useToast } from '../context/ToastContext';
import { formatUang } from '../utils/format';

export default function LapRepBiayaPage() {
  const [data, setData] = useState(null);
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

      const res = await GET(`/payroll/reports/biaya-tk-proyek?${params.toString()}`);
      setData(res || null);
    } catch (err) {
      toast(err.message || 'Gagal memuat laporan biaya TK', 'error');
    } finally {
      setLoading(false);
    }
  };

  const [downloadingGaji, setDownloadingGaji] = useState(false);
  const [downloadingBpjs, setDownloadingBpjs] = useState(false);
  const [downloadingPph21, setDownloadingPph21] = useState(false);

  const handleDownloadPdf = async (type) => {
    if (!fromDate || !toDate) {
      toast('Tanggal Mulai dan Sampai wajib diisi untuk mengunduh PDF', 'error');
      return;
    }
    try {
      if (type === 'gaji') {
        setDownloadingGaji(true);
        await downloadPayrollRekapGaji(fromDate, toDate);
      } else if (type === 'bpjs') {
        setDownloadingBpjs(true);
        await downloadPayrollBpjs(fromDate, toDate);
      } else if (type === 'pph21') {
        setDownloadingPph21(true);
        await downloadPayrollPph21(fromDate, toDate);
      }
    } catch (err) {
      toast(err?.message || `Gagal mengunduh laporan PDF ${type}`, 'error');
    } finally {
      if (type === 'gaji') setDownloadingGaji(false);
      if (type === 'bpjs') setDownloadingBpjs(false);
      if (type === 'pph21') setDownloadingPph21(false);
    }
  };


  /* ==============================================================================
     [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS
     const formatUang = (val) => {
       return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR' }).format(val || 0);
     };
     ============================================================================== */

  const tableRows = useMemo(() => {
    if (!data) return [];
    
    let totalAll = data.total_gaji_kantor || 0;
    const upah = data.upah_per_proyek || [];
    
    upah.forEach(u => {
      totalAll += (u.total_upah || 0);
    });

    const rows = [];
    
    // Gaji Kantor
    rows.push({
      komponen: 'Total Gaji Kantor',
      nominal: data.total_gaji_kantor || 0,
      proporsi: totalAll > 0 ? ((data.total_gaji_kantor || 0) / totalAll) * 100 : 0
    });

    // Proyek
    upah.forEach(u => {
      rows.push({
        komponen: `Upah Proyek: ${u.cost_center || 'Tanpa Cost Center'}`,
        nominal: u.total_upah || 0,
        proporsi: totalAll > 0 ? ((u.total_upah || 0) / totalAll) * 100 : 0
      });
    });

    return rows;
  }, [data]);

  return (
    <div className="space-y-4 p-4">
      <h2 className="text-xl font-semibold mb-4">Laporan Biaya Tenaga Kerja (PAY-09)</h2>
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
              {loading ? 'Memuat...' : 'Tampilkan Laporan Biaya'}
            </Button>
          </div>
        </div>
      </Card>
      
      <Card style={{ marginBottom: '20px' }}>
        <div className="p-4 bg-gray-50 border-b border-gray-200">
          <h3 className="text-sm font-medium text-gray-700">Unduh PDF Laporan SDM Lainnya (Berdasarkan Periode di Atas)</h3>
        </div>
        <div className="p-4 flex flex-wrap gap-4">
          <Button variant="secondary" onClick={() => handleDownloadPdf('gaji')} disabled={loading || downloadingGaji} loading={downloadingGaji}>
            Unduh Rekap Gaji (PDF)
          </Button>
          <Button variant="secondary" onClick={() => handleDownloadPdf('bpjs')} disabled={loading || downloadingBpjs} loading={downloadingBpjs}>
            Unduh Rekap BPJS (PDF)
          </Button>
          <Button variant="secondary" onClick={() => handleDownloadPdf('pph21')} disabled={loading || downloadingPph21} loading={downloadingPph21}>
            Unduh Rekap PPh 21 (PDF)
          </Button>
        </div>
      </Card>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr>
                <th>Komponen Biaya</th>
                <th style={{ textAlign: 'right' }}>Total Nominal</th>
                <th style={{ textAlign: 'right' }}>Proporsi (%)</th>
              </tr>
            </thead>
            <tbody>
              {tableRows && tableRows.length > 0 ? (
                tableRows.map((row, idx) => (
                  <tr key={idx}>
                    <td>{row.komponen}</td>
                    <td style={{ textAlign: 'right' }}>{formatUang(row.nominal)}</td>
                    <td style={{ textAlign: 'right' }}>{row.proporsi.toFixed(2)} %</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="3" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '20px' }}>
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
