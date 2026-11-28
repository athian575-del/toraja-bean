import { useState, useEffect } from 'react';
import { Button, Modal } from './ui';
import { formatRp, terbilangRupiah } from '../utils/format';
import { formatDate } from '../utils/date';
import { getSettings } from '../api/settings';
import { TX, NOTA_FISIK_STATUS } from '../api/enums';

export default function PurchaseVoucherPreviewModal({
  isOpen,
  onClose,
  invoiceData = null,
}) {
  const [settings, setSettings] = useState(null);

  useEffect(() => {
    if (isOpen) {
      document.body.classList.add('purchase-voucher-printing-active');
      getSettings().then(res => setSettings(res?.data || res)).catch(() => {});
    } else {
      document.body.classList.remove('purchase-voucher-printing-active');
    }
    return () => {
      document.body.classList.remove('purchase-voucher-printing-active');
    };
  }, [isOpen]);

  const handlePrint = () => {
    window.print();
  };

  const inv = invoiceData || {};
  const lines = inv.lines || [];
  const isVoid = inv.status === TX.VOID;
  const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
  const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
  const companyKota = settings?.company_city || settings?.city || 'Jakarta';

  const lineTaxes = lines.flatMap((l) => l.taxes || []);
  const ppnFromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  const pb1FromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
  const pphFromLines = lineTaxes
    .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
    .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);

  const totalBruto = Number(inv.total_bruto ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
  const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
  const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
  const ppn = Number(inv.ppn ?? ppnFromLines);
  const pb1 = Number(inv.pb1 ?? pb1FromLines);
  const pph = Number(inv.pph ?? pphFromLines);
  const total = Number(inv.total ?? (subtotal + ppn + pb1 - pph));

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="📑 Pratinjau AP Voucher Pembelian (A5 Landscape WYSIWYG)"
      size="full"
      fullHeight={true}
      closeOnBackdrop={false}
      footer={
        <div className="flex w-full items-center justify-between">
          <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
            <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Format A5 Landscape hemat kertas, dicetak langsung tanpa file PDF sampah di harddisk.</span>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={onClose}>
              Tutup
            </Button>
            <Button size="sm" onClick={handlePrint} disabled={!invoiceData}>
              🖨️ Cetak ke Printer (A5)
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

      {!invoiceData ? (
        <div className="text-center py-12 text-sm text-[var(--color-muted)]">
          Pilih data faktur pembelian untuk melihat pratinjau voucher.
        </div>
      ) : (
        <div className="w-full flex justify-center py-4 overflow-y-auto">
          {/* LEMBAR KERTAS A5 LANDSCAPE (210mm x 148mm) */}
          <div
            id="printable-voucher-sheet"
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
                    BUKTI TAGIHAN PEMBELIAN
                  </span>
                  <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-widest">
                    ACCOUNTS PAYABLE VOUCHER
                  </div>
                  <div className="mt-1 font-mono text-xs font-bold text-gray-800">
                    No: {inv.kode || '-'}
                  </div>
                </div>
              </div>

              {/* INFORMASI HEADER DOKUMEN (2 KOLOM) */}
              <div className="grid grid-cols-2 gap-4 bg-gray-50 border border-gray-200 rounded p-2.5 mb-3 text-[11px]">
                <div className="space-y-1">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Vendor / Pemasok:</span>
                    <span className="font-bold text-gray-900">{inv.vendor_nama || inv.vendor_kode || '-'}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Tanggal Faktur:</span>
                    <span className="font-semibold text-gray-900">{formatDate(inv.tanggal)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Jatuh Tempo:</span>
                    <span className="font-semibold text-gray-900">{formatDate(inv.tanggal_jatuh) || '-'}</span>
                  </div>
                </div>

                <div className="space-y-1 border-l border-gray-200 pl-3">
                  <div className="flex justify-between">
                    <span className="text-gray-600">No. Ref / Bon Vendor:</span>
                    <span className="font-mono font-medium text-gray-900">{inv.no_invoice || inv.no_ref_eksternal || '-'}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Status Faktur:</span>
                    <span className="font-semibold text-gray-900">{inv.status || 'OUTSTANDING'}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Nota Fisik:</span>
                    <span className={`font-semibold ${
                      inv.nota_fisik_status === NOTA_FISIK_STATUS.ADA
                        ? 'text-green-700'
                        : inv.nota_fisik_status === NOTA_FISIK_STATUS.HILANG
                          ? 'text-red-700'
                          : 'text-gray-500'
                    }`}>
                      {inv.nota_fisik_status === NOTA_FISIK_STATUS.ADA
                        ? '✔ ADA'
                        : inv.nota_fisik_status === NOTA_FISIK_STATUS.HILANG
                          ? '⚠ HILANG'
                          : NOTA_FISIK_STATUS.BELUM}
                    </span>
                  </div>
                  {inv.nota_fisik_status === NOTA_FISIK_STATUS.HILANG && inv.nota_fisik_catatan && (
                    <div className="text-[10px] text-red-700 bg-red-50 border border-red-200 rounded px-2 py-1">
                      <span className="font-semibold">Catatan Hilang:</span> {inv.nota_fisik_catatan}
                    </div>
                  )}
                </div>
              </div>

              {/* TABEL RINCIAN ITEM / COA */}
              <div className="border border-gray-300 rounded overflow-hidden mb-3">
                <table className="w-full text-left border-collapse text-[11px]">
                  <thead>
                    <tr className="bg-gray-100 text-gray-700 font-bold uppercase border-b border-gray-300">
                      <th className="py-1.5 px-2.5 w-8 text-center">No</th>
                      <th className="py-1.5 px-2.5">Item / Akun Biaya</th>
                      <th className="py-1.5 px-2.5 text-right w-16">Qty</th>
                      <th className="py-1.5 px-2.5 text-right w-28">Harga Sat.</th>
                      <th className="py-1.5 px-2.5 text-right w-32">Total (Rp)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {lines.map((l, idx) => {
                      const qty = Number(l.qty) || 1;
                      const lineNominal = Number(l.nominal) || 0;
                      const lineDiskon = Number(l.nominal_diskon) || 0;
                      const unitPrice = qty > 0 ? (lineNominal / qty) : lineNominal;
                      return (
                        <tr key={idx} className={idx % 2 === 1 ? 'bg-gray-50/50' : ''}>
                          <td className="py-1 px-2.5 text-center text-gray-500 font-mono">{idx + 1}</td>
                          <td className="py-1 px-2.5">
                            <span className="font-medium text-gray-900">{l.keterangan || l.inv_item_kode || '-'}</span>
                            {l.coa_kode && <span className="text-[10px] text-gray-500 ml-1">({l.coa_kode})</span>}
                            {lineDiskon > 0 && (
                              <div className="text-[10px] text-red-700 font-mono">
                                Diskon: -{formatRp(lineDiskon)} | Netto: {formatRp(lineNominal - lineDiskon)}
                              </div>
                            )}
                          </td>
                          <td className="py-1 px-2.5 text-right font-mono">{qty} {l.satuan || ''}</td>
                          <td className="py-1 px-2.5 text-right font-mono text-gray-700">{formatRp(unitPrice)}</td>
                          <td className="py-1 px-2.5 text-right font-mono font-semibold text-gray-900">{formatRp(lineNominal)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* TERBILANG & RINGKASAN */}
              <div className="flex justify-between items-start gap-4 mb-3">
                <div className="flex-1 p-2 bg-gray-50 border border-gray-200 rounded text-[10px]">
                  <span className="font-bold text-gray-500 uppercase block mb-0.5">Terbilang:</span>
                  <span className="font-semibold text-gray-900 italic">
                    # {terbilangRupiah(total)} #
                  </span>
                </div>

                <div className="w-56 border border-gray-300 rounded p-2 text-[11px] space-y-1 bg-gray-50/50">
                  {totalDiskon > 0 && (
                    <>
                      <div className="flex justify-between text-gray-600">
                        <span>Total Bruto:</span>
                        <span className="font-mono font-medium">{formatRp(totalBruto)}</span>
                      </div>
                      <div className="flex justify-between text-red-700">
                        <span>Diskon:</span>
                        <span className="font-mono font-medium">-{formatRp(totalDiskon)}</span>
                      </div>
                    </>
                  )}
                  <div className="flex justify-between text-gray-600">
                    <span>Subtotal (DPP):</span>
                    <span className="font-mono font-medium">{formatRp(subtotal)}</span>
                  </div>
                  {ppn > 0 && (
                    <div className="flex justify-between text-gray-600">
                      <span>PPN:</span>
                      <span className="font-mono font-medium">+{formatRp(ppn)}</span>
                    </div>
                  )}
                  {pb1 > 0 && (
                    <div className="flex justify-between text-gray-600">
                      <span>PB1:</span>
                      <span className="font-mono font-medium">+{formatRp(pb1)}</span>
                    </div>
                  )}
                  {pph > 0 && (
                    <div className="flex justify-between text-red-700">
                      <span>Potongan PPh:</span>
                      <span className="font-mono font-medium">-{formatRp(pph)}</span>
                    </div>
                  )}
                  <div className="border-t border-gray-900 pt-1 flex justify-between font-bold text-xs text-gray-900">
                    <span>Total Tagihan:</span>
                    <span className="font-mono">{formatRp(total)}</span>
                  </div>
                </div>
              </div>
            </div>

            {/* 3 KOLOM PARAF OTORISASI */}
            <div className="pt-3 border-t border-gray-200 mt-2">
              <div className="flex justify-between items-end">
                <div className="text-[9px] text-gray-400">
                  <span>coffeecoGL ERP &bull; Akuntansi Pembelian &bull; Format A5 Landscape</span>
                </div>

                <div className="flex gap-6 text-center text-[11px]">
                  <div>
                    <p className="text-gray-500 mb-10">Dibuat Oleh,</p>
                    <div className="border-b border-gray-900 w-24 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">Bagian Pembelian</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-10">Diperiksa Oleh,</p>
                    <div className="border-b border-gray-900 w-24 mx-auto mb-1"></div>
                    <p className="font-semibold text-gray-800">Verifikator / Akunting</p>
                  </div>

                  <div>
                    <p className="text-gray-500 mb-10">
                      {companyKota}, {formatDate(inv.tanggal)}<br />
                      Disetujui Oleh,
                    </p>
                    <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
                    <p className="font-bold text-gray-900">Manajer Keuangan</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}
