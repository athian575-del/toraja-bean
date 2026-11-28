import { useState, useEffect, useCallback } from 'react';
import { Button, Modal } from './ui';
import { formatRp, terbilangRupiah } from '../utils/format';
import { formatDate } from '../utils/date';
import { getSalesInvoice } from '../api/purchase';
import { getSettings } from '../api/settings';
import { getBankAccounts } from '../api/bank';
import { useToast } from '../context/ToastContext';

export default function CommercialInvoicePreviewModal({
  isOpen,
  onClose,
  invoiceKode,
  initialData = null,
}) {
  const { toast } = useToast();
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(initialData);
  const [settings, setSettings] = useState(null);
  const [bankAccounts, setBankAccounts] = useState([]);

  // Sinkronisasi kelas body print-isolation
  useEffect(() => {
    if (isOpen) {
      document.body.classList.add('commercial-invoice-printing-active');
    } else {
      document.body.classList.remove('commercial-invoice-printing-active');
    }
    return () => {
      document.body.classList.remove('commercial-invoice-printing-active');
    };
  }, [isOpen]);

  const loadInvoiceData = useCallback(async () => {
    if (!invoiceKode) return;
    setLoading(true);
    try {
      const [invRes, setRes, banksRes] = await Promise.all([
        getSalesInvoice(invoiceKode),
        getSettings().catch(() => null),
        getBankAccounts().catch(() => []),
      ]);
      setData(invRes?.data || invRes);
      if (setRes) setSettings(setRes?.data || setRes);
      setBankAccounts(Array.isArray(banksRes) ? banksRes : (banksRes?.data || []));
    } catch (err) {
      toast(err?.message || 'Gagal memuat data faktur penjualan', 'error');
    } finally {
      setLoading(false);
    }
  }, [invoiceKode, toast]);

  useEffect(() => {
    if (isOpen) {
      if (invoiceKode) {
        loadInvoiceData();
      } else if (initialData) {
        setData(initialData);
      }
    } else {
      setData(null);
    }
  }, [isOpen, invoiceKode, initialData, loadInvoiceData]);

  const handlePrint = () => {
    window.print();
  };

  const inv = data || {};
  const lines = inv.lines || [];
  const isVoid = inv.status === 'VOID';
  const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
  const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
  const companyPhone = settings?.company_phone || settings?.phone || '-';
  const companyNpwp = settings?.company_npwp || '-';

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
  const sisaPiutang = Number(inv.sisa_piutang ?? total);

  // Bank utama untuk instruksi pembayaran
  const defaultBank = bankAccounts.find(b => b.is_active) || bankAccounts[0];

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="📄 Pratinjau Faktur Penjualan Komersial (A4 Portrait WYSIWYG)"
      size="full"
      fullHeight={true}
      closeOnBackdrop={false}
      footer={
        <div className="flex w-full items-center justify-between">
          <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
            <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Dicetak langsung ke printer fisik tanpa sampah berkas PDF di harddisk.</span>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={onClose}>
              Tutup
            </Button>
            <Button size="sm" onClick={handlePrint} disabled={loading || !data}>
              🖨️ Cetak ke Printer (A4)
            </Button>
          </div>
        </div>
      }
    >
      <style>{`
        @page {
          size: A4 portrait;
          margin: 8mm 10mm 8mm 10mm;
        }
      `}</style>

      {loading ? (
        <div className="flex items-center justify-center h-64 text-sm text-[var(--color-muted)]">
          <div className="flex items-center gap-2">
            <span className="inline-block animate-spin">⏳</span>
            <span>Memuat pratinjau faktur penjualan…</span>
          </div>
        </div>
      ) : !data ? (
        <div className="text-center py-12 text-sm text-[var(--color-muted)]">
          Faktur tidak ditemukan atau data belum siap.
        </div>
      ) : (
        <div className="w-full flex justify-center py-4 overflow-y-auto">
          {/* LEMBAR KERTAS A4 PORTRAIT */}
          <div
            id="printable-invoice-sheet"
            className="relative bg-white text-gray-900 border border-gray-300 shadow-md p-8 md:p-10 w-full max-w-[210mm] min-h-[297mm] text-xs leading-relaxed flex flex-col justify-between font-sans print:border-none print:shadow-none print:p-0"
            style={{ boxSizing: 'border-box' }}
          >
            {/* WATERMARK VOID */}
            {isVoid && (
              <div className="absolute inset-0 flex items-center justify-center pointer-events-none select-none z-10 opacity-20">
                <span className="text-red-600 font-extrabold text-7xl md:text-8xl tracking-widest uppercase border-8 border-red-600 p-8 transform -rotate-12">
                  VOID / BATAL
                </span>
              </div>
            )}

            <div>
              {/* KOP PERUSAHAAN & HEADER FAKTUR */}
              <div className="flex justify-between items-start border-b-2 border-gray-900 pb-4 mb-4">
                <div>
                  <h1 className="text-lg md:text-xl font-bold tracking-tight text-gray-900 uppercase">
                    {companyName}
                  </h1>
                  <p className="text-[11px] text-gray-600 max-w-sm whitespace-pre-line mt-0.5">
                    {companyAddress}
                  </p>
                  <p className="text-[11px] text-gray-600 mt-0.5">
                    Telp: {companyPhone} | NPWP: {companyNpwp}
                  </p>
                </div>

                <div className="text-right">
                  <span className="inline-block text-xl md:text-2xl font-black tracking-wider text-gray-900 uppercase">
                    FAKTUR PENJUALAN
                  </span>
                  <div className="text-[11px] font-semibold text-gray-500 uppercase tracking-widest mt-0.5">
                    COMMERCIAL INVOICE
                  </div>
                  <div className="mt-2 inline-block px-2.5 py-1 rounded bg-gray-100 border border-gray-300 font-mono text-xs font-bold text-gray-900">
                    No: {inv.kode || inv.no_invoice || '-'}
                  </div>
                </div>
              </div>

              {/* INFORMASI PELANGGAN & DETAIL FAKTUR (2 KOLOM) */}
              <div className="grid grid-cols-2 gap-6 bg-gray-50 border border-gray-200 rounded p-4 mb-5">
                <div>
                  <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider mb-1">
                    DITAGIHKAN KEPADA (BILL TO):
                  </div>
                  <div className="font-bold text-sm text-gray-900">
                    {inv.customer_nama || inv.customer_kode || '-'}
                  </div>
                  <div className="text-[11px] text-gray-600 mt-0.5">
                    Kode Klien: <span className="font-mono">{inv.customer_kode || '-'}</span>
                  </div>
                  {inv.customer_npwp && (
                    <div className="text-[11px] text-gray-600 mt-0.5">
                      NPWP: <span className="font-mono">{inv.customer_npwp}</span>
                    </div>
                  )}
                  {inv.customer_alamat && (
                    <div className="text-[11px] text-gray-600 mt-0.5 whitespace-pre-line">
                      {inv.customer_alamat}
                    </div>
                  )}
                </div>

                <div className="border-l border-gray-200 pl-4 space-y-1.5">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Tanggal Faktur:</span>
                    <span className="font-semibold text-gray-900">{formatDate(inv.tanggal)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">Jatuh Tempo:</span>
                    <span className="font-semibold text-gray-900">{formatDate(inv.tanggal_jatuh) || '-'}</span>
                  </div>
                  {inv.payment_term_kode && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">Termin Pembayaran:</span>
                      <span className="font-medium text-gray-900">{inv.payment_term_kode}</span>
                    </div>
                  )}
                  {inv.no_ref_eksternal && (
                    <div className="flex justify-between">
                      <span className="text-gray-600">No. PO / Ref Klien:</span>
                      <span className="font-mono font-medium text-gray-900">{inv.no_ref_eksternal}</span>
                    </div>
                  )}
                  <div className="flex justify-between items-center pt-1 border-t border-gray-200">
                    <span className="text-gray-600">Status Pembayaran:</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold tracking-wider uppercase ${
                      isVoid ? 'bg-red-100 text-red-800' :
                      inv.status === 'LUNAS' || inv.status === 'PAID' ? 'bg-green-100 text-green-800' :
                      inv.status === 'PARTIAL' ? 'bg-blue-100 text-blue-800' :
                      'bg-amber-100 text-amber-800'
                    }`}>
                      {inv.status || 'OUTSTANDING'}
                    </span>
                  </div>
                </div>
              </div>

              {/* TABEL RINCIAN BARANG / JASA */}
              <div className="border border-gray-300 rounded overflow-hidden mb-5">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-gray-100 text-gray-700 text-[11px] font-bold uppercase border-b border-gray-300">
                      <th className="py-2.5 px-3 w-10 text-center">No</th>
                      <th className="py-2.5 px-3">Deskripsi Barang / Jasa</th>
                      <th className="py-2.5 px-3 text-right w-20">Qty</th>
                      <th className="py-2.5 px-3 w-16">Satuan</th>
                      <th className="py-2.5 px-3 text-right w-32">Harga Satuan</th>
                      <th className="py-2.5 px-3 text-right w-36">Jumlah (Rp)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200 text-[11px]">
                    {lines.map((l, idx) => {
                      const qty = Number(l.qty) || 1;
                      const lineNominal = Number(l.nominal) || 0;
                      const lineDiskon = Number(l.nominal_diskon) || 0;
                      const unitPrice = qty > 0 ? (lineNominal / qty) : lineNominal;
                      return (
                        <tr key={idx} className={idx % 2 === 1 ? 'bg-gray-50/50' : ''}>
                          <td className="py-2 px-3 text-center text-gray-500 font-mono">{idx + 1}</td>
                          <td className="py-2 px-3">
                            <div className="font-semibold text-gray-900">
                              {l.keterangan || l.deskripsi || l.inv_item_kode || '-'}
                            </div>
                            {l.inv_item_kode && l.keterangan && l.keterangan !== l.inv_item_kode && (
                              <div className="text-[10px] text-gray-500 font-mono">
                                Kode: {l.inv_item_kode}
                              </div>
                            )}
                            {lineDiskon > 0 && (
                              <div className="text-[10px] text-red-700 font-mono">
                                Diskon: -{formatRp(lineDiskon)} | Netto: {formatRp(lineNominal - lineDiskon)}
                              </div>
                            )}
                          </td>
                          <td className="py-2 px-3 text-right font-mono font-medium">{qty}</td>
                          <td className="py-2 px-3 text-gray-600">{l.satuan || 'Unit'}</td>
                          <td className="py-2 px-3 text-right font-mono text-gray-800">{formatRp(unitPrice)}</td>
                          <td className="py-2 px-3 text-right font-mono font-semibold text-gray-900">{formatRp(lineNominal)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* RINGKASAN SUB-TOTAL, PAJAK, & TOTAL */}
              <div className="flex flex-col md:flex-row justify-between items-start gap-4 mb-5">
                {/* TERBILANG & CATATAN */}
                <div className="flex-1 w-full space-y-3">
                  <div className="p-3 bg-gray-50 border border-gray-200 rounded">
                    <span className="text-[10px] font-bold text-gray-500 uppercase tracking-wider block mb-0.5">
                      Terbilang:
                    </span>
                    <span className="font-semibold text-gray-900 italic">
                      # {terbilangRupiah(total)} #
                    </span>
                  </div>

                  {inv.keterangan && (
                    <div className="text-[11px] text-gray-600">
                      <span className="font-bold text-gray-700">Catatan: </span>
                      {inv.keterangan}
                    </div>
                  )}

                  {/* REKENING PEMBAYARAN RESMI */}
                  {defaultBank && (
                    <div className="p-2.5 bg-blue-50/60 border border-blue-200 rounded text-[11px]">
                      <span className="font-bold text-blue-900 block mb-0.5">
                        Rekening Pembayaran Resmi:
                      </span>
                      <div className="text-gray-800">
                        Bank: <strong className="font-semibold">{defaultBank.bank_nama}</strong> | No. Rek: <strong className="font-mono font-semibold">{defaultBank.nomor_rekening}</strong>
                      </div>
                      <div className="text-gray-700">
                        Atas Nama: <strong className="font-semibold">{defaultBank.nama_pemilik || companyName}</strong>
                      </div>
                    </div>
                  )}
                </div>

                {/* TABEL TOTAL FINANSIAL */}
                <div className="w-full md:w-72 border border-gray-300 rounded bg-gray-50/60 p-3 text-[11px] space-y-1.5 font-sans">
                  {totalDiskon > 0 && (
                    <>
                      <div className="flex justify-between text-gray-600">
                        <span>Total Bruto:</span>
                        <span className="font-mono font-medium text-gray-900">{formatRp(totalBruto)}</span>
                      </div>
                      <div className="flex justify-between text-red-700">
                        <span>Potongan Diskon:</span>
                        <span className="font-mono font-medium">-{formatRp(totalDiskon)}</span>
                      </div>
                    </>
                  )}
                  <div className="flex justify-between text-gray-600">
                    <span>Subtotal (DPP):</span>
                    <span className="font-mono font-medium text-gray-900">{formatRp(subtotal)}</span>
                  </div>
                  {ppn > 0 && (
                    <div className="flex justify-between text-gray-600">
                      <span>PPN:</span>
                      <span className="font-mono font-medium text-gray-900">+{formatRp(ppn)}</span>
                    </div>
                  )}
                  {pb1 > 0 && (
                    <div className="flex justify-between text-gray-600">
                      <span>PB1:</span>
                      <span className="font-mono font-medium text-gray-900">+{formatRp(pb1)}</span>
                    </div>
                  )}
                  {pph > 0 && (
                    <div className="flex justify-between text-red-700">
                      <span>Potongan PPh:</span>
                      <span className="font-mono font-medium">-{formatRp(pph)}</span>
                    </div>
                  )}
                  <div className="border-t-2 border-gray-900 pt-1.5 flex justify-between items-baseline font-bold text-sm text-gray-900">
                    <span>Total Tagihan:</span>
                    <span className="font-mono text-base text-gray-900">{formatRp(total)}</span>
                  </div>
                  {inv.status === 'PARTIAL' && (
                    <div className="border-t border-gray-200 pt-1.5 flex justify-between text-blue-800 font-semibold">
                      <span>Sisa Piutang:</span>
                      <span className="font-mono">{formatRp(sisaPiutang)}</span>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* AREA TANDA TANGAN RESMI */}
            <div className="pt-6 border-t border-gray-200 mt-6">
              <div className="grid grid-cols-3 gap-4 text-center text-[11px]">
                <div>
                  <p className="text-gray-500 mb-14">Dibuat Oleh,</p>
                  <div className="border-b border-gray-900 mx-6 mb-1"></div>
                  <p className="font-bold text-gray-900">Bagian Penjualan</p>
                </div>

                <div>
                  <p className="text-gray-500 mb-14">Disetujui Oleh,</p>
                  <div className="border-b border-gray-900 mx-6 mb-1"></div>
                  <p className="font-bold text-gray-900">Keuangan / Manajer</p>
                </div>

                <div>
                  <p className="text-gray-500 mb-14">Tanda Terima Pelanggan,</p>
                  <div className="border-b border-gray-900 mx-6 mb-1"></div>
                  <p className="font-bold text-gray-900">{inv.customer_nama || 'Klien / Pelanggan'}</p>
                </div>
              </div>

              <div className="flex justify-between items-center text-[9px] text-gray-400 mt-8 pt-2 border-t border-gray-100">
                <span>Dokumen dicetak secara sah via Sistem ERP coffeecoGL</span>
                <span>Halaman 1 dari 1 (Format A4 Portrait WYSIWYG)</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}
