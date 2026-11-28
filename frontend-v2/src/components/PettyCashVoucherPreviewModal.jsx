import { useState, useEffect } from 'react';
import { Button, Modal } from './ui';
import { formatRp, terbilangRupiah } from '../utils/format';
import { formatDate } from '../utils/date';
import { getSettings } from '../api/settings';
import { printPettyCashFundingVoucher, printPettyCashExpenseSlip } from '../api/petty_cash';

export default function PettyCashVoucherPreviewModal({
  isOpen,
  onClose,
  documentData = null,
  documentKind = 'FUNDING', // 'FUNDING' | 'EXPENSE'
  holderName = '-',
  bankAccounts = [],
  onPrinted = null,
}) {
  const [settings, setSettings] = useState(null);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  useEffect(() => {
    if (isOpen) {
      document.body.classList.add('petty-cash-printing-active');
      getSettings()
        .then((res) => setSettings(res?.data || res))
        .catch(() => {});
    } else {
      document.body.classList.remove('petty-cash-printing-active');
    }
    return () => {
      document.body.classList.remove('petty-cash-printing-active');
    };
  }, [isOpen]);

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadPdf = async () => {
    if (!documentData?.index_id) return;
    setDownloadingPdf(true);
    try {
      if (documentKind === 'EXPENSE') {
        await printPettyCashExpenseSlip(documentData.index_id);
      } else {
        await printPettyCashFundingVoucher(documentData.index_id);
      }
      if (onPrinted) onPrinted();
    } catch {
      // Ditangani oleh caller jika ada
    } finally {
      setDownloadingPdf(false);
    }
  };

  const doc = documentData || {};
  const isVoid = doc.is_void || doc.status === 'VOID' || doc.status === 'Dibatalkan';
  const isExpense = documentKind === 'EXPENSE' || doc.tipe === 'PERTANGGUNGJAWABAN';
  const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
  const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
  const companyKota = settings?.company_city || settings?.city || 'Jakarta';
  const nominal = Number(doc.nominal || 0);

  // Sumber dana
  let sumberDanaLabel = 'Kas Utama';
  if (doc.bank_account_kode) {
    const b = bankAccounts.find((x) => x.kode === doc.bank_account_kode);
    sumberDanaLabel = b ? `${b.bank_nama} (${b.no_rekening})` : doc.bank_account_kode;
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isExpense ? '🧾 Pratinjau Voucher Pertanggungjawaban SPJ (A5 Landscape)' : '🧾 Pratinjau Voucher Pengisian Kas Kecil (A5 Landscape)'}
      size="full"
      fullHeight={true}
      closeOnBackdrop={false}
      footer={
        <div className="flex w-full items-center justify-between">
          <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
            <span>ℹ <strong>Screen-First Ergonomics:</strong> Format cetak A5 Landscape langsung dari layar tanpa forced PDF download.</span>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={onClose}>
              Tutup
            </Button>
            <Button size="sm" onClick={handlePrint} disabled={!documentData}>
              🖨️ Cetak ke Printer (A5)
            </Button>
            <Button size="sm" variant="secondary" onClick={handleDownloadPdf} disabled={!documentData || downloadingPdf}>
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

      {!documentData ? (
        <div className="text-center py-12 text-sm text-[var(--color-muted)]">
          Pilih dokumen kas kecil untuk melihat lembar pratinjau voucher.
        </div>
      ) : (
        <div className="w-full flex justify-center py-4 overflow-y-auto">
          {/* LEMBAR KERTAS A5 LANDSCAPE (210mm x 148mm) */}
          <div
            id="printable-petty-cash-sheet"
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
              {/* KOP PERUSAHAAN & HEADER VOUCHER */}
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
                    {isExpense ? 'VOUCHER SPJ KAS KECIL' : 'VOUCHER PENGISIAN DANA'}
                  </span>
                  <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-widest">
                    {isExpense ? 'PETTY CASH EXPENSE SLIP' : 'PETTY CASH FUNDING VOUCHER'}
                  </div>
                  <div className="mt-1 font-mono text-xs font-bold text-gray-800">
                    No: {doc.index_id || '-'}
                  </div>
                </div>
              </div>

              {/* INFORMASI DOKUMEN */}
              <div className="grid grid-cols-2 gap-3 text-xs text-gray-800 mb-3 bg-gray-50 p-3 rounded border border-gray-200">
                <div>
                  <span className="text-[10px] font-semibold text-gray-500 uppercase block">Tanggal Dokumen:</span>
                  <span className="font-medium text-gray-900">{formatDate(doc.tanggal)}</span>
                </div>
                <div>
                  <span className="text-[10px] font-semibold text-gray-500 uppercase block">Pemegang Kas Kecil:</span>
                  <span className="font-semibold text-gray-900">{holderName}</span>
                </div>
                {!isExpense && (
                  <div>
                    <span className="text-[10px] font-semibold text-gray-500 uppercase block">Sumber Dana Pengisian:</span>
                    <span className="font-medium text-gray-900">{sumberDanaLabel}</span>
                  </div>
                )}
                <div className={isExpense ? 'col-span-2' : ''}>
                  <span className="text-[10px] font-semibold text-gray-500 uppercase block">Status Dokumen:</span>
                  <span className={`inline-block px-2 py-0.5 rounded text-[11px] font-bold ${
                    isVoid ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-800'
                  }`}>
                    {doc.status || 'POSTED'}
                  </span>
                </div>
                <div className="col-span-2">
                  <span className="text-[10px] font-semibold text-gray-500 uppercase block">Uraian / Keterangan:</span>
                  <span className="text-gray-900 font-medium">{doc.keterangan || '-'}</span>
                </div>
              </div>

              {/* Uang Sejumlah (Terbilang) */}
              <div className="flex items-start text-xs text-gray-800 mb-3">
                <span className="w-36 font-semibold text-gray-700 flex-shrink-0">
                  {isExpense ? 'Total Pertanggungjawaban:' : 'Uang Sejumlah:'}
                </span>
                <div className="flex-1 bg-gray-50 border border-gray-300 rounded px-3 py-1 font-semibold text-gray-900 italic text-[11px]">
                  # {terbilangRupiah(nominal)} #
                </div>
              </div>
            </div>

            {/* BAGIAN BAWAH: KOTAK NOMINAL & TANDA TANGAN */}
            <div className="pt-3 border-t border-gray-200 mt-2">
              <div className="flex justify-between items-end">
                {/* KOTAK NOMINAL ANGKA BORDER TEBAL */}
                <div className="inline-block border-2 border-gray-900 bg-gray-50 px-4 py-2 rounded">
                  <span className="text-[10px] text-gray-500 font-bold uppercase block">Jumlah Nominal:</span>
                  <span className="text-lg md:text-xl font-mono font-black text-gray-900">
                    {formatRp(nominal)}
                  </span>
                </div>

                {/* AREA TANDA TANGAN 3 KOLOM */}
                <div className="flex gap-6 text-center text-[10px]">
                  <div>
                    <p className="text-gray-500 mb-10">{isExpense ? 'Yang Mempertanggungjawabkan,' : 'Pemohon / Penerima Dana,'}</p>
                    <div className="border-b border-gray-900 w-32 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">{holderName}</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-10">{isExpense ? 'Diverifikasi oleh,' : 'Kasir / Pembayar Dana,'}</p>
                    <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">{doc.created_by || 'Bagian Keuangan'}</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-10">
                      {companyKota}, {formatDate(doc.tanggal)}<br />
                      Disetujui oleh,
                    </p>
                    <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
                    <p className="font-bold text-gray-900">Pimpinan / Ka. Keuangan</p>
                  </div>
                </div>
              </div>

              <div className="flex justify-between items-center text-[8px] text-gray-400 mt-3 pt-1 border-t border-gray-100">
                <span>Voucher operasional kas kecil resmi coffeecoGL ERP</span>
                <span>Format A5 Landscape WYSIWYG</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}
