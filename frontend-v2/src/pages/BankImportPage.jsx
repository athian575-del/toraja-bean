import { formatRupiah } from '../utils/format';
import { useCallback, useState, useEffect } from 'react';
import { getBankAccounts, getBankImportLogs, importBankCsv } from '../api/bank';
import { Card, Button, DataTable } from '../components/ui';

export default function BankImportPage() {
  const [accounts, setAccounts] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  
  const [selectedKode, setSelectedKode] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [pendingApproval, setPendingApproval] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [accsData, logsData] = await Promise.all([
        getBankAccounts(),
        getBankImportLogs()
      ]);
      const activeAccs = accsData.filter(a => a.is_active === 1);
      setAccounts(activeAccs);
      setLogs(logsData);
      
      setSelectedKode(current => current || activeAccs[0]?.kode || '');
    } catch (err) {
      console.error(err);
      setErrorMsg(err.message || 'Gagal memuat data awal');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(loadData, 0);
    return () => window.clearTimeout(timer);
  }, [loadData]);

  const handleUpload = async (approveHashDiff = false) => {
    if (!selectedKode) return setErrorMsg('Pilih rekening bank terlebih dahulu');
    if (!selectedFile) return setErrorMsg('Pilih file CSV mutasi BCA');

    setUploading(true);
    setErrorMsg('');
    setUploadResult(null);
    if (!approveHashDiff) setPendingApproval(null);

    try {
      const fileToSend = approveHashDiff
        ? new File([selectedFile], '[APPROVED_HASH_DIFF]' + selectedFile.name, { type: selectedFile.type || 'text/csv' })
        : selectedFile;
      const res = await importBankCsv(selectedKode, fileToSend);
      if (res && res.ok === false && res.warning && res.requires_approval) {
        setPendingApproval(res);
        return;
      }
      setPendingApproval(null);
      
      const barisDitolak = (res.details || []).filter(x => x.status === 'DITOLAK').length;
      setUploadResult({
        baris_baru: res.baris_baru,
        baris_skip: res.baris_skip,
        baris_ditolak: barisDitolak
      });
      
      // Reset file input visually
      const fileInput = document.getElementById('imp-file');
      if (fileInput) fileInput.value = '';
      setSelectedFile(null);

      // Re-fetch logs
      const newLogs = await getBankImportLogs();
      setLogs(newLogs);
      
    } catch (err) {
      setErrorMsg(err.message || 'Terjadi kesalahan saat upload');
    } finally {
      setUploading(false);
    }
  };

/* ==============================================================================
   * [CONSOLIDATED TO src/utils/format]
   * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
   * const formatRupiah = (val) => {
   *   if (val == null) return '-';
   *   return new Intl.NumberFormat('id-ID', {
   *     style: 'currency',
   *     currency: 'IDR',
   *     minimumFractionDigits: 0
   *   }).format(val);
   * };
   * ============================================================================== */

  if (loading) {
    return <div className="p-6 text-muted">Memuat data...</div>;
  }

  if (accounts.length === 0) {
    return (
      <div className="space-y-4">
        <Card>
          <p className="text-[var(--color-muted)] text-sm">
            Belum ada Master Rekening Bank yang aktif. Silakan tambahkan rekening bank terlebih dahulu melalui menu <b>Master Rekening Bank</b>.
          </p>
        </Card>
      </div>
    );
  }

  const columns = [
    { label: 'Waktu', key: 'created_at', render: (val) => val ? new Date(val + 'Z').toLocaleString('id-ID', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }) : '-' },
    { label: 'Rekening', key: 'account_kode' },
    { label: 'File', key: 'filename' },
    { label: 'Baris Baru', key: 'baris_baru' },
    { label: 'Dilewati', key: 'baris_skip' },
    { label: 'Total Baris', key: 'jumlah_baris' },
    { label: 'Saldo Akhir', key: 'saldo_akhir_val', render: (value) => formatRupiah(value) }
  ];

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center print:hidden">
        <div>
          <h1 className="text-2xl font-bold text-[var(--color-text)]">Import Mutasi Bank</h1>
          <p className="text-sm text-[var(--color-muted)] mt-1">Upload mutasi BCA Bisnis (.csv)</p>
        </div>
      </div>

      <Card title="Form Upload">
        {errorMsg && (
          <div className="p-3 mb-4 bg-red-50 text-[var(--color-red)] border border-red-200 rounded-md text-sm">
            ❌ {errorMsg}
          </div>
        )}

        {uploadResult && (
          <div className="p-3 mb-4 bg-green-50 text-[var(--color-green)] border border-green-200 rounded-md text-sm">
            ✅ Berhasil! <span className="font-mono-num font-semibold">{uploadResult.baris_baru}</span> transaksi baru, <span className="font-mono-num">{uploadResult.baris_skip}</span> dilewati, <span className="font-mono-num">{uploadResult.baris_ditolak}</span> ditolak.
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-1">
            <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">
              Rekening
            </label>
            <select
              className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:border-[var(--color-blue-light)]"
              value={selectedKode}
              onChange={(e) => { setSelectedKode(e.target.value); setPendingApproval(null); }}
              disabled={uploading}
            >
              {accounts.map(a => (
                <option key={a.kode} value={a.kode}>
                  {a.kode} — {a.bank_nama}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">
              File CSV
            </label>
            <input
              id="imp-file"
              type="file"
              accept=".csv"
              className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:border-[var(--color-blue-light)] file:mr-4 file:py-1 file:px-3 file:rounded file:border-0 file:text-xs file:bg-[var(--color-border)] file:text-[var(--color-text)] hover:file:bg-gray-200 cursor-pointer"
              onChange={(e) => { setSelectedFile(e.target.files[0]); setPendingApproval(null); }}
              disabled={uploading}
            />
          </div>
        </div>

        <div className="pt-4">
          <Button
            variant="primary"
            onClick={() => handleUpload(false)}
            loading={uploading}
            disabled={!selectedFile}
          >
            ⬆ Upload & Proses
          </Button>
        </div>
      </Card>

      {pendingApproval && (
        <Card title="Konfirmasi Perbedaan Rincian Keterangan Mutasi">
          <div className="space-y-4">
            <div className="p-3 bg-amber-50 text-amber-900 border border-amber-300 rounded-md text-sm">
              <div className="font-semibold mb-1">
                ⚠️ Pemberitahuan Perbedaan Rincian Teks Mutasi ({pendingApproval.hash_differences?.length || 0} Baris)
              </div>
              <p>{pendingApproval.message}</p>
              <div className="mt-2 text-xs text-amber-800">
                Ringkasan pratinjau: <span className="font-mono-num font-semibold">{pendingApproval.baris_baru}</span> transaksi baru akan ditambahkan, <span className="font-mono-num font-semibold">{pendingApproval.baris_skip}</span> transaksi duplikat akan dilewati dari total <span className="font-mono-num font-semibold">{pendingApproval.total}</span> baris.
              </div>
            </div>

            <div className="overflow-x-auto max-h-96 overflow-y-auto border border-[var(--color-border)] rounded-md">
              <table className="w-full text-left border-collapse text-xs">
                <thead className="bg-[var(--color-bg)] border-b border-[var(--color-border)] sticky top-0">
                  <tr>
                    <th className="p-2 font-bold text-[var(--color-muted)] uppercase">No</th>
                    <th className="p-2 font-bold text-[var(--color-muted)] uppercase">Tanggal</th>
                    <th className="p-2 font-bold text-[var(--color-muted)] uppercase">Mutasi</th>
                    <th className="p-2 font-bold text-[var(--color-muted)] uppercase">Saldo Setelah</th>
                    <th className="p-2 font-bold text-[var(--color-muted)] uppercase">Keterangan Tersimpan di Database</th>
                    <th className="p-2 font-bold text-[var(--color-muted)] uppercase">Keterangan pada File CSV Baru</th>
                    <th className="p-2 font-bold text-[var(--color-muted)] uppercase">Saran yang Diajukan</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {(pendingApproval.hash_differences || []).map((item, idx) => (
                    <tr key={`${item.index_id_db || idx}-${idx}`} className="hover:bg-amber-50/40">
                      <td className="p-2 font-mono-num">{idx + 1}</td>
                      <td className="p-2 whitespace-nowrap font-mono-num">{item.tanggal}</td>
                      <td className="p-2 whitespace-nowrap font-mono-num">
                        <span className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-bold mr-1 ${item.arah === 'CR' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                          {item.arah}
                        </span>
                        {formatRupiah(item.nominal)}
                      </td>
                      <td className="p-2 whitespace-nowrap font-mono-num">{formatRupiah(item.saldo_setelah)}</td>
                      <td className="p-2">
                        <div className="text-[10px] font-semibold text-[var(--color-muted)]">{item.index_id_db}</div>
                        <div className="font-mono break-all">{item.keterangan_db}</div>
                      </td>
                      <td className="p-2">
                        <div className="font-mono break-all text-amber-900">{item.keterangan_csv}</div>
                      </td>
                      <td className="p-2 font-semibold text-blue-800">{item.saran}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Button
                variant="primary"
                onClick={() => handleUpload(true)}
                loading={uploading}
              >
                ✅ Setujui Saran & Lanjutkan Import
              </Button>
              <Button
                variant="secondary"
                onClick={() => {
                  setPendingApproval(null);
                  const fileInput = document.getElementById('imp-file');
                  if (fileInput) fileInput.value = '';
                  setSelectedFile(null);
                }}
                disabled={uploading}
              >
                ✖ Batalkan
              </Button>
            </div>
          </div>
        </Card>
      )}

      <Card title="Riwayat Import" padding="none">
        <DataTable columns={columns} data={logs} />
      </Card>
    </div>
  );
}
