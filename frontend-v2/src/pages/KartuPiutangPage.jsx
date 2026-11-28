import { getLocalDateStr, getLocalMonthStartStr } from '../utils/date';
import { formatUang } from '../utils/format';
import { useState, useEffect } from 'react';
import { Card, Button, SearchableSelect } from '../components/ui';
import { GET } from '../api/client';
import { downloadKartuPiutangPdf } from '../api/reports';
import { useToast } from '../context/ToastContext';

const currentDate = new Date();
const monthStart = getLocalMonthStartStr(currentDate);
const today = getLocalDateStr(currentDate);

export default function KartuPiutangPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [customerKode, setCustomerKode] = useState('');
  const [startDate, setStartDate] = useState(monthStart);
  const [endDate, setEndDate] = useState(today);
  const [customers, setCustomers] = useState([]);
  const { toast } = useToast();

  useEffect(() => {
    GET('/customers').then(res => {
      const data = Array.isArray(res) ? res : (res.data || []);
      setCustomers(data.map(c => ({ value: c.kode, label: `${c.kode} - ${c.nama}` })));
    }).catch(e => console.error(e));
  }, []);

  const fetchLaporan = async () => {
    if (!customerKode) {
      toast('Customer Kode wajib diisi untuk melihat kartu piutang', 'error');
      return;
    }
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (customerKode) params.append('customer_kode', customerKode);
      if (startDate) params.append('start_date', startDate);
      if (endDate) params.append('end_date', endDate);

      const res = await GET(`/reports/ar?${params.toString()}`);
      setData(res);
    } catch (err) {
      toast(err.message || 'Gagal memuat kartu piutang', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadPdf = async () => {
    if (!customerKode || !startDate || !endDate) return;
    setDownloadingPdf(true);
    try {
      await downloadKartuPiutangPdf(customerKode, startDate, endDate);
      toast('Dokumen PDF Kartu Piutang berhasil diunduh', 'success');
    } catch (err) {
      toast(err?.message || 'Gagal mengunduh PDF Kartu Piutang', 'error');
    } finally {
      setDownloadingPdf(false);
    }
  };

  return (
    <div className="space-y-4 p-4">
      <div className="flex items-center justify-between print:hidden">
        <div>
          <h2 className="text-xl font-bold text-[var(--color-text)]">Kartu Piutang Pelanggan (REP-05)</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Rincian mutasi faktur, pembayaran, dan saldo piutang berjalan</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={handlePrint} disabled={!data || !data.rows || data.rows.length === 0}>
            🖨️ Cetak
          </Button>
          <Button variant="primary" disabled={downloadingPdf || !data || !data.rows || data.rows.length === 0} onClick={handleDownloadPdf}>
            {downloadingPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
          </Button>
        </div>
      </div>

      <Card style={{ marginBottom: '20px' }} className="print:hidden">
        <div style={{ display: 'flex', gap: '15px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Customer Kode</label>
            <SearchableSelect 
              options={customers}
              value={customerKode}
              onChange={setCustomerKode}
              placeholder="Pilih Customer..."
              className="w-48"
            />
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Mulai Tanggal</label>
            <input 
              type="date" 
              className="input-field" 
              value={startDate} 
              onChange={(e) => setStartDate(e.target.value)} 
            />
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px', color: 'var(--text-muted)' }}>Sampai Tanggal</label>
            <input 
              type="date" 
              className="input-field" 
              value={endDate} 
              onChange={(e) => setEndDate(e.target.value)} 
            />
          </div>
          <div>
            <Button variant="primary" onClick={fetchLaporan} disabled={loading}>
              {loading ? 'Memuat...' : 'Tampilkan'}
            </Button>
          </div>
        </div>
      </Card>

      {data && (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '20px', marginBottom: '20px' }}>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>Total Tagihan (Debit)</h4>
              <h2 style={{ margin: 0, color: 'var(--text-main)' }}>{formatUang(data.total_tagihan)}</h2>
            </Card>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>Total Dibayar (Kredit)</h4>
              <h2 style={{ margin: 0, color: 'var(--text-main)' }}>{formatUang(data.total_dibayar)}</h2>
            </Card>
            <Card>
              <h4 style={{ margin: '0 0 10px 0', color: 'var(--text-muted)', fontWeight: 500 }}>Sisa Piutang (Outstanding)</h4>
              <h2 style={{ margin: 0, color: data.sisa_piutang > 0 ? 'var(--red)' : 'var(--green)' }}>
                {formatUang(data.sisa_piutang)}
              </h2>
            </Card>
          </div>

          <Card>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
              <thead>
                <tr>
                  <th>Tanggal</th>
                  <th>Referensi</th>
                  <th>Customer</th>
                  <th>Keterangan</th>
                  <th style={{ textAlign: 'right' }}>Debit (Tagihan)</th>
                  <th style={{ textAlign: 'right' }}>Kredit (Bayar)</th>
                  <th style={{ textAlign: 'right' }}>Saldo Berjalan</th>
                </tr>
              </thead>
              <tbody>
                {data.rows && data.rows.length > 0 ? (
                  data.rows.map((row, idx) => (
                    <tr key={idx}>
                      <td>{row.tanggal}</td>
                      <td>{row.referensi}</td>
                      <td>
                        <div style={{ fontWeight: 500 }}>{row.customer_nama}</div>
                        <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{row.customer_kode}</div>
                      </td>
                      <td>{row.keterangan}</td>
                      <td style={{ textAlign: 'right' }}>{row.mutasi_debit > 0 ? formatUang(row.mutasi_debit) : '-'}</td>
                      <td style={{ textAlign: 'right', color: 'var(--green)' }}>{row.mutasi_kredit > 0 ? formatUang(row.mutasi_kredit) : '-'}</td>
                      <td style={{ textAlign: 'right', fontWeight: 'bold' }}>{formatUang(row.saldo_berjalan)}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="7" style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '20px' }}>
                      Tidak ada mutasi piutang pada kriteria ini.
                    </td>
                  </tr>
                )}
              </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
