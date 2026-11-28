import { useState, useEffect } from 'react';
import { Button, Modal } from './ui';
import { formatRp, terbilangRupiah } from '../utils/format';
import { formatDate } from '../utils/date';
import { getSettings } from '../api/settings';
import { printPurchasePaymentDisbursement, previewPurchasePaymentDisbursement } from '../api/purchase';
import { TX } from '../api/enums';
import { useToast } from '../context/ToastContext';

export default function PurchaseDisbursementPreviewModal({
  isOpen,
  onClose,
  paymentData = null,
  onPrinted = null,
}) {
  const { toast } = useToast();
  const [settings, setSettings] = useState(null);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  useEffect(() => {
    if (isOpen) {
      document.body.classList.add('purchase-disbursement-printing-active');
      getSettings().then(res => setSettings(res?.data || res)).catch(() => {});
    } else {
      document.body.classList.remove('purchase-disbursement-printing-active');
    }
    return () => {
      document.body.classList.remove('purchase-disbursement-printing-active');
    };
  }, [isOpen]);

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadPdf = async () => {
    if (!paymentData?.kode) return;
    setDownloadingPdf(true);
    try {
      if (paymentData.status === TX.POSTED) {
        await printPurchasePaymentDisbursement(paymentData.kode);
        toast('Bukti pembayaran berhasil diunduh dan dicatat pada audit cetak', 'success');
        onPrinted?.();
      } else {
        await previewPurchasePaymentDisbursement(paymentData.kode);
      }
    } catch (error) {
      toast(error?.message || 'Gagal mengunduh PDF bukti pembayaran', 'error');
    } finally {
      setDownloadingPdf(false);
    }
  };

  const pmt = paymentData || {};
  const isVoid = pmt.status === TX.VOID || pmt.status === 'Dibatalkan';
  const noRef = pmt.no_ref_eksternal || pmt.no_referensi;
  const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
  const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
  const companyKota = settings?.company_city || settings?.city || 'Jakarta';
  const nominal = Number(pmt.nominal_total || pmt.nominal || 0);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="💸 Pratinjau Bukti Pengeluaran Kas/Bank (A5 Landscape WYSIWYG)"
      size="full"
      fullHeight={true}
      closeOnBackdrop={false}
      footer={
        <div className="flex w-full items-center justify-between">
          <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
            <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Format A5 Landscape hemat kertas 50%, dicetak langsung tanpa sampah berkas PDF.</span>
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
          Pilih dokumen pembayaran untuk melihat pratinjau bukti pengeluaran.
        </div>
      ) : (
        <div className="w-full flex justify-center py-4 overflow-y-auto">
          {/* LEMBAR KERTAS A5 LANDSCAPE (210mm x 148mm) */}
          <div
            id="printable-disbursement-sheet"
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
              {/* KOP PERUSAHAAN & HEADER BKK */}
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
                    BUKTI KAS/BANK KELUAR (BKK)
                  </span>
                  <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-widest">
                    AP PAYMENT DISBURSEMENT VOUCHER
                  </div>
                  <div className="mt-1 font-mono text-xs font-bold text-gray-800">
                    No: {pmt.kode || '-'}
                  </div>
                </div>
              </div>

              {/* ISI BUKTI PENGELUARAN */}
              <div className="space-y-2.5 text-xs text-gray-800">
                {/* Dibayarkan Kepada */}
                <div className="flex items-start">
                  <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Dibayarkan Kepada :</span>
                  <div className="flex-1 font-bold text-sm text-gray-900 border-b border-dotted border-gray-400 pb-0.5">
                    {pmt.vendor_nama || pmt.vendor_kode || '-'}
                  </div>
                </div>

                {/* Uang Sejumlah (Terbilang) */}
                <div className="flex items-start">
                  <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Uang Sejumlah :</span>
                  <div className="flex-1 bg-gray-50 border border-gray-300 rounded px-3 py-1 font-semibold text-gray-900 italic text-[11px]">
                    # {terbilangRupiah(nominal)} #
                  </div>
                </div>

                {/* Untuk Keperluan / Faktur */}
                <div className="flex items-start">
                  <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Untuk Keperluan :</span>
                  <div className="flex-1 border-b border-dotted border-gray-400 pb-0.5">
                    {pmt.keterangan || (
                      pmt.first_invoice_kode
                        ? `Pelunasan Faktur Pembelian: ${pmt.first_invoice_kode}${pmt.invoice_count > 1 ? ` (+${pmt.invoice_count - 1} faktur lainnya)` : ''}`
                        : 'Pelunasan Tagihan Pembelian (Hutang Usaha)'
                    )}
                  </div>
                </div>

                {/* Sumber Dana & Akun */}
                <div className="flex items-start">
                  <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Sumber Dana :</span>
                  <div className="flex-1 text-[11px] text-gray-700 flex flex-wrap gap-4">
                    <span>Metode: <strong className="font-semibold text-gray-900">{pmt.payment_method_label || pmt.payment_method_kode || 'Transfer'}</strong></span>
                    {pmt.bank_account_kode && <span>Akun/Bank: <strong className="font-mono text-gray-900">{pmt.bank_account_kode}</strong></span>}
                    {noRef && <span>No. Ref: <strong className="font-mono text-gray-900">{noRef}</strong></span>}
                  </div>
                </div>
              </div>
            </div>

            {/* BAGIAN BAWAH: KOTAK NOMINAL & 3 KOLOM PARAF OTORISASI */}
            <div className="pt-4 border-t border-gray-200 mt-3">
              <div className="flex justify-between items-end">
                {/* KOTAK NOMINAL ANGKA */}
                <div className="inline-block border-2 border-gray-900 bg-gray-50 px-4 py-2 rounded">
                  <span className="text-[10px] text-gray-500 font-bold uppercase block">Jumlah Dibayar:</span>
                  <span className="text-lg md:text-xl font-mono font-black text-gray-900">
                    {formatRp(nominal)}
                  </span>
                </div>

                {/* 3 KOLOM PARAF OTORISASI */}
                <div className="flex gap-6 text-center text-[11px]">
                  <div>
                    <p className="text-gray-500 mb-12">Dibuat Oleh,</p>
                    <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">Kasir / Keuangan</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-12">Diperiksa Oleh,</p>
                    <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">Akuntansi</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-12">
                      {companyKota}, {formatDate(pmt.tanggal)}<br />
                      Disetujui Oleh,
                    </p>
                    <div className="border-b border-gray-900 w-32 mx-auto mb-1"></div>
                    <p className="font-bold text-gray-900">Manajer / Pimpinan</p>
                  </div>
                </div>
              </div>

              <div className="flex justify-between items-center text-[8px] text-gray-400 mt-4 pt-1 border-t border-gray-100">
                <span>Voucher pengeluaran kas sah coffeecoGL ERP</span>
                <span>Format A5 Landscape WYSIWYG</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}
