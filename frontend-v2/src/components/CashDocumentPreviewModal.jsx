import { useState, useEffect } from 'react';
import { Button, Modal } from './ui';
import { formatRp, terbilangRupiah } from '../utils/format';
import { formatDate } from '../utils/date';
import { getSettings } from '../api/settings';
import { printCashReceipt, printCashDisbursement } from '../api/cash';

export default function CashDocumentPreviewModal({
  isOpen,
  onClose,
  data = null,
  type = 'KM', // 'KM' | 'KK'
  onPrinted = null,
}) {
  const [settings, setSettings] = useState(null);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  useEffect(() => {
    if (isOpen) {
      document.body.classList.add('cash-document-printing-active');
      getSettings()
        .then((res) => setSettings(res?.data || res))
        .catch(() => {});
    } else {
      document.body.classList.remove('cash-document-printing-active');
    }
    return () => {
      document.body.classList.remove('cash-document-printing-active');
    };
  }, [isOpen]);

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadPdf = async () => {
    if (!data?.kode) return;
    setDownloadingPdf(true);
    try {
      if (type === 'KM') {
        await printCashReceipt(data.kode);
      } else {
        await printCashDisbursement(data.kode);
      }
      if (onPrinted) onPrinted();
    } catch {
      // Ditangani oleh notifikasi toast caller jika ada
    } finally {
      setDownloadingPdf(false);
    }
  };

  const doc = data || {};
  const isVoid = doc.is_void || doc.status === 'VOID' || doc.status === 'Dibatalkan';
  const isKM = type === 'KM' || doc.modul === 'KM';
  const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
  const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
  const companyKota = settings?.company_city || settings?.city || 'Jakarta';

  const lines = doc.lines || [];
  const totalDebit = lines.reduce((s, l) => s + parseFloat(l.debit || 0), 0);
  const totalKredit = lines.reduce((s, l) => s + parseFloat(l.kredit || 0), 0);
  const totalNominal = isKM ? (totalDebit || totalKredit) : (totalKredit || totalDebit);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isKM ? '🧾 Lembar Pratinjau Bukti Kas/Bank Masuk (A5 Landscape)' : '🧾 Lembar Pratinjau Bukti Kas/Bank Keluar (A5 Landscape)'}
      size="full"
      fullHeight={true}
      closeOnBackdrop={false}
      footer={
        <div className="flex w-full items-center justify-between">
          <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
            <span>ℹ <strong>Screen-First Ergonomics:</strong> Format cetak A5 Landscape langsung dari layar tanpa forced PDF.</span>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={onClose}>
              Tutup
            </Button>
            <Button size="sm" onClick={handlePrint} disabled={!data}>
              🖨️ Cetak ke Printer (A5)
            </Button>
            <Button size="sm" variant="secondary" onClick={handleDownloadPdf} disabled={!data || downloadingPdf}>
              {downloadingPdf ? '⏳ Mengunduh...' : '📄 Unduh PDF Resmi'}
            </Button>
          </div>
        </div>
      }
    >
      <style>{`
        @page {
          size: A5 landscape;
          margin: 6mm 8mm 6mm 6mm;
        }
      `}</style>

      {!data ? (
        <div className="text-center py-12 text-sm text-[var(--color-muted)]">
          Pilih dokumen kas/bank untuk melihat pratinjau bukti transaksi.
        </div>
      ) : (
        <div className="w-full flex justify-center py-4 overflow-y-auto">
          {/* LEMBAR KERTAS A5 LANDSCAPE (210mm x 148mm) */}
          <div
            id="printable-cash-document-sheet"
            className="relative bg-white text-gray-900 border border-gray-300 shadow-md p-6 md:p-8 w-full max-w-[210mm] min-h-[148mm] text-xs leading-relaxed flex flex-col justify-between font-sans print:border-none print:shadow-none print:p-0"
            style={{ boxSizing: 'border-box' }}
          >
            {/* WATERMARK VOID */}
            {isVoid && (
              <div className="absolute inset-0 flex items-center justify-center pointer-events-none select-none z-10 opacity-20">
                <span className="text-red-600 font-extrabold text-6xl tracking-widest uppercase border-8 border-red-600 p-6 transform -rotate-12">
                  VOID / BATAL
                </span>
              </div>
            )}

            <div>
              {/* KOP PERUSAHAAN & HEADER BUKTI KAS */}
              <div className="flex justify-between items-start border-b-2 border-gray-900 pb-3 mb-3">
                <div>
                  <h1 className="text-base font-bold tracking-tight text-gray-900 uppercase">
                    {companyName}
                  </h1>
                  <p className="text-[10px] text-gray-600 max-w-sm mt-0.5">
                    {companyAddress}
                  </p>
                </div>

                <div className="text-right">
                  <span className="inline-block text-lg font-black tracking-wider text-gray-900 uppercase">
                    {isKM ? 'BUKTI KAS / BANK MASUK' : 'BUKTI KAS / BANK KELUAR'}
                  </span>
                  <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-widest">
                    {isKM ? 'CASH / BANK RECEIPT VOUCHER' : 'CASH / BANK DISBURSEMENT VOUCHER'}
                  </div>
                  <div className="mt-1 font-mono text-xs font-bold text-gray-800">
                    No: {doc.kode || '-'}
                  </div>
                </div>
              </div>

              {/* INFORMASI DOKUMEN */}
              <div className="grid grid-cols-2 gap-3 text-xs text-gray-800 mb-3 bg-gray-50 p-2.5 rounded border border-gray-200">
                <div>
                  <span className="text-[10px] font-semibold text-gray-500 uppercase block">Tanggal Transaksi:</span>
                  <span className="font-medium text-gray-900">{formatDate(doc.tanggal)}</span>
                </div>
                <div>
                  <span className="text-[10px] font-semibold text-gray-500 uppercase block">Modul Pembukuan:</span>
                  <span className="font-mono text-gray-900 font-bold">{doc.modul || (isKM ? 'KM' : 'KK')}</span>
                </div>
                <div className="col-span-2">
                  <span className="text-[10px] font-semibold text-gray-500 uppercase block">Uraian / Keterangan:</span>
                  <span className="text-gray-900 font-medium">{doc.keterangan || '-'}</span>
                </div>
              </div>

              {/* TABEL RINCIAN ALOKASI COA */}
              <div className="border border-gray-300 rounded overflow-hidden mb-3">
                <table className="w-full text-left text-[11px]">
                  <thead className="bg-gray-100 text-gray-700 font-semibold border-b border-gray-300">
                    <tr>
                      <th className="px-2.5 py-1.5 w-24">Kode Akun</th>
                      <th className="px-2.5 py-1.5">Nama Akun COA</th>
                      <th className="px-2.5 py-1.5">Keterangan</th>
                      <th className="px-2.5 py-1.5 text-right w-28">Debit (Rp)</th>
                      <th className="px-2.5 py-1.5 text-right w-28">Kredit (Rp)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200 text-gray-800">
                    {lines.map((l, i) => (
                      <tr key={i} className="hover:bg-gray-50/50">
                        <td className="px-2.5 py-1 font-mono font-medium">{l.coa_kode}</td>
                        <td className="px-2.5 py-1">
                          <div>{l.coa_nama || '-'}</div>
                          {l.vendor_kode && (
                            <div className="text-[10px] text-gray-500">
                              Vendor: {l.vendor_nama ? `${l.vendor_nama} (${l.vendor_kode})` : l.vendor_kode}
                            </div>
                          )}
                        </td>
                        <td className="px-2.5 py-1 text-gray-600">{l.keterangan || '-'}</td>
                        <td className="px-2.5 py-1 text-right font-mono font-medium">
                          {parseFloat(l.debit) > 0 ? formatRp(l.debit) : '-'}
                        </td>
                        <td className="px-2.5 py-1 text-right font-mono font-medium">
                          {parseFloat(l.kredit) > 0 ? formatRp(l.kredit) : '-'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                  <tfoot className="bg-gray-50 font-bold border-t border-gray-300 text-gray-900">
                    <tr>
                      <td colSpan={3} className="px-2.5 py-1.5 text-right uppercase text-[10px] tracking-wider">
                        Total Saldo Jurnal:
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-mono">{formatRp(totalDebit)}</td>
                      <td className="px-2.5 py-1.5 text-right font-mono">{formatRp(totalKredit)}</td>
                    </tr>
                  </tfoot>
                </table>
              </div>

              {/* Uang Sejumlah (Terbilang) */}
              <div className="flex items-start text-xs text-gray-800 mb-2">
                <span className="w-32 font-semibold text-gray-700 flex-shrink-0">Uang Sejumlah:</span>
                <div className="flex-1 bg-gray-50 border border-gray-300 rounded px-3 py-1 font-semibold text-gray-900 italic text-[11px]">
                  # {terbilangRupiah(totalNominal)} #
                </div>
              </div>
            </div>

            {/* BAGIAN BAWAH: KOTAK NOMINAL & TANDA TANGAN */}
            <div className="pt-3 border-t border-gray-200 mt-2">
              <div className="flex justify-between items-end">
                {/* KOTAK NOMINAL ANGKA BORDER TEBAL */}
                <div className="inline-block border-2 border-gray-900 bg-gray-50 px-4 py-2 rounded">
                  <span className="text-[10px] text-gray-500 font-bold uppercase block">
                    {isKM ? 'Total Penerimaan:' : 'Total Pengeluaran:'}
                  </span>
                  <span className="text-lg md:text-xl font-mono font-black text-gray-900">
                    {formatRp(totalNominal)}
                  </span>
                </div>

                {/* AREA TANDA TANGAN 3 KOLOM */}
                <div className="flex gap-6 text-center text-[10px]">
                  <div>
                    <p className="text-gray-500 mb-10">{isKM ? 'Diterima oleh,' : 'Dibayarkan oleh,'}</p>
                    <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">{doc.created_by || 'Kasir'}</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-10">{isKM ? 'Dibuat oleh,' : 'Diterima oleh,'}</p>
                    <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">{isKM ? (doc.created_by || 'Staf Keuangan') : 'Penerima'}</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-10">
                      {companyKota}, {formatDate(doc.tanggal)}<br />
                      Disetujui oleh,
                    </p>
                    <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
                    <p className="font-bold text-gray-900">{doc.approved_by || 'Pimpinan / Ka. Keuangan'}</p>
                  </div>
                </div>
              </div>

              <div className="flex justify-between items-center text-[8px] text-gray-400 mt-3 pt-1 border-t border-gray-100">
                <span>Bukti operasional kas/bank sah coffeecoGL ERP</span>
                <span>Format A5 Landscape WYSIWYG</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}
