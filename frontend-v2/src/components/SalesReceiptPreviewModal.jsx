import { useState, useEffect } from 'react';
import { Button, Modal } from './ui';
import { formatRp, terbilangRupiah } from '../utils/format';
import { formatDate } from '../utils/date';
import { getSettings } from '../api/settings';
import { printSalesReceipt, previewSalesReceipt } from '../api/purchase';

export default function SalesReceiptPreviewModal({
  isOpen,
  onClose,
  paymentData = null,
  onPrinted = null,
}) {
  const [settings, setSettings] = useState(null);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  useEffect(() => {
    if (isOpen) {
      document.body.classList.add('sales-receipt-printing-active');
      getSettings().then(res => setSettings(res?.data || res)).catch(() => {});
    } else {
      document.body.classList.remove('sales-receipt-printing-active');
    }
    return () => {
      document.body.classList.remove('sales-receipt-printing-active');
    };
  }, [isOpen]);

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadPdf = async () => {
    if (!paymentData?.kode) return;
    setDownloadingPdf(true);
    try {
      if (paymentData.status === 'POSTED') {
        await printSalesReceipt(paymentData.kode);
      } else {
        await previewSalesReceipt(paymentData.kode);
      }
      if (onPrinted) onPrinted();
    } catch {
      // ignore
    } finally {
      setDownloadingPdf(false);
    }
  };

  const pmt = paymentData || {};
  const isVoid = pmt.status === 'VOID' || pmt.status === 'Dibatalkan';
  const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
  const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
  const companyKota = settings?.company_city || settings?.city || 'Jakarta';
  const nominal = Number(pmt.nominal_total || pmt.nominal || 0);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="🧾 Pratinjau Kwitansi Penerimaan (A5 Landscape WYSIWYG)"
      size="full"
      fullHeight={true}
      closeOnBackdrop={false}
      footer={
        <div className="flex w-full items-center justify-between">
          <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
            <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Format A5 Landscape hemat kertas 50%, dicetak langsung tanpa sampah PDF.</span>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={onClose}>
              Tutup
            </Button>
            <Button size="sm" onClick={handlePrint} disabled={!paymentData}>
              🖨️ Cetak ke Printer (A5)
            </Button>
            <Button size="sm" variant="secondary" onClick={handleDownloadPdf} disabled={!paymentData || downloadingPdf}>
              {downloadingPdf ? '⏳ Mengunduh...' : '⬇ Unduh PDF'}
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

      {!paymentData ? (
        <div className="text-center py-12 text-sm text-[var(--color-muted)]">
          Pilih dokumen penerimaan untuk melihat pratinjau kwitansi.
        </div>
      ) : (
        <div className="w-full flex justify-center py-4 overflow-y-auto">
          {/* LEMBAR KERTAS A5 LANDSCAPE (210mm x 148mm) */}
          <div
            id="printable-receipt-sheet"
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
              {/* KOP PERUSAHAAN & HEADER KWITANSI */}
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
                    KWITANSI PEMBAYARAN
                  </span>
                  <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-widest">
                    OFFICIAL SALES RECEIPT
                  </div>
                  <div className="mt-1 font-mono text-xs font-bold text-gray-800">
                    No: {pmt.kode || '-'}
                  </div>
                </div>
              </div>

              {/* ISI KWITANSI (FORMAT STANDAR KEUANGAN) */}
              <div className="space-y-2.5 text-xs text-gray-800">
                {/* Telah Diterima Dari */}
                <div className="flex items-start">
                  <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Telah Diterima Dari :</span>
                  <div className="flex-1 font-bold text-sm text-gray-900 border-b border-dotted border-gray-400 pb-0.5">
                    {pmt.customer_nama || pmt.customer_kode || '-'}
                  </div>
                </div>

                {/* Uang Sejumlah (Terbilang) */}
                <div className="flex items-start">
                  <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Uang Sejumlah :</span>
                  <div className="flex-1 bg-gray-50 border border-gray-300 rounded px-3 py-1 font-semibold text-gray-900 italic text-[11px]">
                    # {terbilangRupiah(nominal)} #
                  </div>
                </div>

                {/* Untuk Pembayaran */}
                <div className="flex items-start">
                  <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Untuk Pembayaran :</span>
                  <div className="flex-1 border-b border-dotted border-gray-400 pb-0.5">
                    {pmt.keterangan || `Pelunasan Piutang (${pmt.allocation_count || 1} dokumen)`}
                    {Array.isArray(pmt.target_kodes) && pmt.target_kodes.length > 0 && (
                      <span className="ml-1.5 text-[10px] font-mono text-gray-600">
                        [{pmt.target_kodes.join(', ')}]
                      </span>
                    )}
                  </div>
                </div>

                {/* Metode & Rekening */}
                <div className="flex items-start">
                  <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Metode Penerimaan :</span>
                  <div className="flex-1 text-[11px] text-gray-700 flex flex-wrap gap-4">
                    <span>Metode: <strong className="font-semibold text-gray-900">{pmt.payment_method_label || pmt.payment_method_kode || 'Transfer'}</strong></span>
                    {pmt.no_ref_eksternal && <span>No. Ref: <strong className="font-mono text-gray-900">{pmt.no_ref_eksternal}</strong></span>}
                    {pmt.bank_account_kode && <span>Akun Bank: <strong className="font-mono text-gray-900">{pmt.bank_account_kode}</strong></span>}
                    {Number(pmt.potongan_pph_total || 0) > 0 && (
                      <span>Potongan PPh: <strong className="font-mono text-gray-900">{formatRp(pmt.potongan_pph_total)}</strong></span>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* BAGIAN BAWAH: KOTAK NOMINAL & TANDA TANGAN */}
            <div className="pt-4 border-t border-gray-200 mt-3">
              <div className="flex justify-between items-end">
                {/* KOTAK NOMINAL ANGKA BORDER TEBAL KHAS KWITANSI */}
                <div className="inline-block border-2 border-gray-900 bg-gray-50 px-4 py-2 rounded">
                  <span className="text-[10px] text-gray-500 font-bold uppercase block">Jumlah:</span>
                  <span className="text-lg md:text-xl font-mono font-black text-gray-900">
                    {formatRp(nominal)}
                  </span>
                </div>

                {/* AREA TANDA TANGAN */}
                <div className="flex gap-8 text-center text-[11px]">
                  <div>
                    <p className="text-gray-500 mb-12">Penyetor / Pelanggan,</p>
                    <div className="border-b border-gray-900 w-32 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">{pmt.customer_nama || 'Klien'}</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-12">
                      {companyKota}, {formatDate(pmt.tanggal)}<br />
                      Penerima (Kasir / Keuangan),
                    </p>
                    <div className="border-b border-gray-900 w-36 mx-auto mb-1"></div>
                    <p className="font-bold text-gray-900">Bagian Keuangan</p>
                  </div>
                </div>
              </div>

              <div className="flex justify-between items-center text-[8px] text-gray-400 mt-4 pt-1 border-t border-gray-100">
                <span>Bukti penerimaan pembayaran sah coffeecoGL ERP</span>
                <span>Format A5 Landscape WYSIWYG</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}
