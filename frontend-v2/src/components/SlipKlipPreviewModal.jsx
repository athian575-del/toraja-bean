import { useState, useEffect, useCallback, useRef } from 'react';
import { Button, Modal } from './ui';
import { formatRp } from '../utils/format';
import { formatDate } from '../utils/date';
import { getPurchaseSlipKlipData, updatePurchaseInvoiceNotaFisik } from '../api/purchase';
import { NOTA_FISIK_STATUS } from '../api/enums';
import { useToast } from '../context/ToastContext';

export default function SlipKlipPreviewModal({
  isOpen,
  onClose,
  initialStartKode = '',
  initialEndKode = '',
  initialKodes = '',
  initialStartDate = '',
  initialEndDate = '',
  onNotaStatusChanged = null,
}) {
  const { toast } = useToast();
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [startKode, setStartKode] = useState(initialStartKode);
  const [endKode, setEndKode] = useState(initialEndKode);
  const [startDate, setStartDate] = useState(initialStartDate);
  const [endDate, setEndDate] = useState(initialEndDate);
  const [updatingKode, setUpdatingKode] = useState(null);
  const printAreaRef = useRef(null);

  // Sinkronisasi prop saat modal dibuka
  useEffect(() => {
    if (isOpen) {
      setStartKode(initialStartKode);
      setEndKode(initialEndKode);
      setStartDate(initialStartDate);
      setEndDate(initialEndDate);
      document.body.classList.add('slip-klip-printing-active');
    } else {
      document.body.classList.remove('slip-klip-printing-active');
    }
    return () => {
      document.body.classList.remove('slip-klip-printing-active');
    };
  }, [isOpen, initialStartKode, initialEndKode, initialStartDate, initialEndDate]);

  const loadSlipData = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (initialKodes) params.kodes = initialKodes;
      if (startKode.trim()) params.start_kode = startKode.trim();
      if (endKode.trim()) params.end_kode = endKode.trim();
      if (!startKode.trim() && !endKode.trim() && !initialKodes) {
        if (startDate) params.start_date = startDate;
        if (endDate) params.end_date = endDate;
      }
      const res = await getPurchaseSlipKlipData(params);
      const payload = res?.data || res;
      setData(payload);
    } catch (err) {
      toast(err?.message || 'Gagal memuat data slip klip', 'error');
    } finally {
      setLoading(false);
    }
  }, [initialKodes, startKode, endKode, startDate, endDate, toast]);

  useEffect(() => {
    if (isOpen) {
      loadSlipData();
    } else {
      setData(null);
    }
  }, [isOpen, loadSlipData]);

  // Toggle checklist nota fisik langsung dari preview layar (hanya BELUM <-> ADA; HILANG dikunci)
  const handleTogglePhysicalStatus = async (kode, currentStatus) => {
    if (currentStatus === NOTA_FISIK_STATUS.HILANG) return;
    const nextStatus = currentStatus === NOTA_FISIK_STATUS.ADA ? NOTA_FISIK_STATUS.BELUM : NOTA_FISIK_STATUS.ADA;
    const nextCatatan = nextStatus === NOTA_FISIK_STATUS.ADA ? 'Diverifikasi langsung dari preview layar' : '';
    setUpdatingKode(kode);
    try {
      await updatePurchaseInvoiceNotaFisik(kode, {
        status: nextStatus,
        catatan: nextCatatan,
      });
      toast(`Nota fisik ${kode} ${nextStatus === NOTA_FISIK_STATUS.ADA ? 'diterima (ADA)' : 'ditandai BELUM'}`, 'success');
      
      // Update state data lokal secara instan
      setData((prev) => {
        if (!prev) return prev;
        const newItems = (prev.items || []).map((it) =>
          it.kode === kode ? { ...it, nota_fisik_status: nextStatus, nota_fisik_catatan: nextCatatan } : it
        );
        const activeItems = newItems.filter((it) => !it.is_void);
        const newAdaCount = activeItems.filter((it) => it.nota_fisik_status === NOTA_FISIK_STATUS.ADA).length;
        const newHilangCount = activeItems.filter((it) => it.nota_fisik_status === NOTA_FISIK_STATUS.HILANG).length;
        const newBelumCount = activeItems.length - newAdaCount - newHilangCount;
        return {
          ...prev,
          items: newItems,
          ada_count: newAdaCount,
          hilang_count: newHilangCount,
          belum_count: newBelumCount,
        };
      });

      // Beritahu parent agar tabel utama ikut tersinkronisasi
      if (onNotaStatusChanged) {
        onNotaStatusChanged(kode, nextStatus, nextCatatan);
      }
    } catch (err) {
      toast(err?.message || 'Gagal memperbarui status nota fisik', 'error');
    } finally {
      setUpdatingKode(null);
    }
  };

  // Cetak WYSIWYG murni (HANYA mencetak lembar nota #printable-slip-sheet tanpa chrome/modal/printscreen)
  const handlePrintWysiwyg = () => {
    window.print();
  };

  const items = data?.items || [];
  const activeCount = data?.active_count || 0;
  const voidCount = data?.void_count || 0;
  const adaCount = data?.ada_count || 0;
  const hilangCount = data?.hilang_count ?? items.filter((it) => !it.is_void && it.nota_fisik_status === NOTA_FISIK_STATUS.HILANG).length;
  const totalAktifSen = data?.total_aktif_sen || 0;
  const totalAktifNominal = totalAktifSen / 100;
  const branchName = data?.branch?.name || 'KANTOR PUSAT COFFEECO';
  const numberRange = data?.document?.number_range || '-';

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="📎 Pratinjau Slip Rekap Klip Nota (A5 Landscape WYSIWYG)"
      size="full"
      fullHeight={true}
      closeOnBackdrop={false}
      footer={
        <div className="flex w-full items-center justify-between">
          <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
            <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Dicetak langsung ke printer tanpa menghasilkan file PDF sampah di harddisk.</span>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={onClose}>
              Tutup
            </Button>
            <Button size="sm" onClick={handlePrintWysiwyg} disabled={loading || !items.length}>
              🖨️ Cetak ke Printer (A5)
            </Button>
          </div>
        </div>
      }
    >
      <div className="flex flex-col h-full space-y-3">
        {/* Toolbar Kontrol Dinamis di Atas Preview */}
        <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-[var(--color-card)] border border-[var(--color-border)] shadow-xs">
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-[var(--color-muted)]">No. Sistem:</span>
              <input
                type="text"
                placeholder="Dari Cth: INV-001"
                className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded font-mono-num w-32 focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)]"
                value={startKode}
                onChange={(e) => setStartKode(e.target.value)}
              />
              <span className="text-xs text-[var(--color-muted)]">s/d</span>
              <input
                type="text"
                placeholder="Sampai Cth: INV-010"
                className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded font-mono-num w-32 focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)]"
                value={endKode}
                onChange={(e) => setEndKode(e.target.value)}
              />
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-[var(--color-muted)]">Tanggal:</span>
              <input
                type="date"
                className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded focus:outline-none"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
              <span className="text-xs text-[var(--color-muted)]">s/d</span>
              <input
                type="date"
                className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded focus:outline-none"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
              />
            </div>

            <Button size="sm" variant="secondary" onClick={loadSlipData} loading={loading}>
              Terapkan
            </Button>
          </div>

          <div className="flex items-center gap-3 text-xs font-medium">
            <span className="px-2.5 py-1 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
              Faktur Sah: <strong>{activeCount}</strong>
            </span>
            <span className="px-2.5 py-1 rounded bg-[var(--color-green-light)] text-[var(--color-green-dark)] border border-[var(--color-green)]">
              Nota Fisik: <strong>{adaCount}</strong> / {activeCount}
            </span>
            {hilangCount > 0 && (
              <span className="px-2.5 py-1 rounded bg-[var(--color-red-light)] text-[var(--color-red-dark)] border border-[var(--color-red)]">
                Hilang: <strong>{hilangCount}</strong>
              </span>
            )}
            {voidCount > 0 && (
              <span className="px-2.5 py-1 rounded bg-[var(--color-red-light)] text-[var(--color-red-dark)] border border-[var(--color-red)]">
                VOID: <strong>{voidCount}</strong>
              </span>
            )}
            <span className="px-2.5 py-1 rounded bg-[var(--color-card)] border border-[var(--color-border)] font-mono-num text-[var(--color-primary)] font-bold">
              Total: {formatRp(totalAktifNominal)}
            </span>
          </div>
        </div>

        {/* Viewport Pratinjau Kertas A5 Landscape */}
        <div className="flex-1 overflow-auto bg-neutral-200 dark:bg-neutral-900 p-4 rounded-lg flex justify-center items-start">
          {loading && !data ? (
            <div className="py-20 text-center text-sm text-[var(--color-muted)]">
              Memuat lembar slip klip...
            </div>
          ) : (
            <div
              id="printable-slip-sheet"
              className="relative bg-white text-gray-900 shadow-2xl rounded-sm border border-gray-400 p-6 w-full max-w-[960px] min-h-[580px] flex flex-col justify-between"
              style={{
                /* Tampilan visual lembar A5 di monitor */
                boxShadow: '0 15px 35px -5px rgba(0,0,0,0.3), 0 0 0 1px rgba(0,0,0,0.1)',
              }}
            >
              {/* Panduan Visual Margin Klip / Staples di Kiri (22mm) - Sembunyi saat dicetak */}
              <div
                className="clip-margin-guide print-hidden absolute left-0 top-0 bottom-0 w-[55px] border-r-2 border-dashed border-amber-400/80 bg-amber-50/40 pointer-events-none flex flex-col items-center justify-between py-6 select-none"
                title="Area 22mm di sebelah kiri dikhususkan untuk staples/klip nota asli tanpa menutupi tulisan tabel"
              >
                <div className="text-[10px] text-amber-700 font-bold rotate-90 whitespace-nowrap mt-4">
                  📎 KLIP / STAPLES (22mm)
                </div>
                <div className="text-lg opacity-40">✂</div>
                <div className="text-[9px] text-amber-600 font-semibold rotate-90 whitespace-nowrap mb-6">
                  MARGIN BEBAS
                </div>
              </div>

              {/* Konten Kertas Cetak yang Diteruskan ke Print Iframe */}
              <div ref={printAreaRef} className="pl-[45px] flex flex-col justify-between h-full space-y-4">
                {/* Header Kop Lembar Rekap */}
                <div className="border-b-2 border-gray-900 pb-2 flex justify-between items-start">
                  <div>
                    <h3 className="text-sm font-black tracking-wide uppercase text-gray-900 leading-tight">
                      {branchName}
                    </h3>
                    <h2 className="text-base font-extrabold uppercase tracking-wider text-gray-900 mt-0.5">
                      REKAPITULASI DOKUMEN KLIP NOTA FISIK
                    </h2>
                    <p className="text-[11px] text-gray-600">
                      Lampiran Bukti Pengeluaran &amp; Verifikasi Fisik Pembukuan
                    </p>
                  </div>
                  <div className="text-right text-[11px] font-mono-num space-y-0.5">
                    <div><strong>Rentang Dokumen:</strong> {numberRange}</div>
                    <div><strong>Tanggal Rekap:</strong> {formatDate(new Date())}</div>
                    <div className="text-[10px] text-gray-500">Format Hemat Kertas (A5 Landscape)</div>
                  </div>
                </div>

                {/* Tabel Rekapitulasi Faktur & Checklist Fisik */}
                <div className="flex-1 overflow-visible">
                  <table className="w-full text-xs border-collapse">
                    <thead>
                      <tr className="bg-gray-100 text-gray-900">
                        <th className="border border-gray-900 px-2 py-1.5 text-center w-8">No</th>
                        <th className="border border-gray-900 px-2 py-1.5 text-left w-36">No. Sistem (Internal)</th>
                        <th className="border border-gray-900 px-2 py-1.5 text-left w-32">No. Asli Vendor</th>
                        <th className="border border-gray-900 px-2 py-1.5 text-center w-20">Tanggal</th>
                        <th className="border border-gray-900 px-2 py-1.5 text-left">Nama Toko / Vendor</th>
                        <th className="border border-gray-900 px-2 py-1.5 text-right w-28">Total (Rp)</th>
                        <th className="border border-gray-900 px-2 py-1.5 text-center w-24">Nota Fisik</th>
                      </tr>
                    </thead>
                    <tbody>
                      {items.length === 0 ? (
                        <tr>
                          <td colSpan={7} className="border border-gray-900 text-center py-8 text-gray-500 italic">
                            Tidak ada faktur pembelian yang sesuai dengan rentang filter yang dipilih.
                          </td>
                        </tr>
                      ) : (
                        items.map((row, idx) => {
                          const isAda = row.nota_fisik_status === NOTA_FISIK_STATUS.ADA;
                          const isHilang = row.nota_fisik_status === NOTA_FISIK_STATUS.HILANG;
                          return (
                            <tr
                              key={row.kode || idx}
                              className={`border-b border-gray-800 ${
                                row.is_void ? 'void-row bg-gray-50 text-gray-500 italic' : 'hover:bg-blue-50/40'
                              }`}
                            >
                              <td className="border border-gray-900 px-2 py-1 text-center font-mono-num font-medium">
                                {idx + 1}
                              </td>
                              <td className="border border-gray-900 px-2 py-1 font-mono-num font-bold text-gray-900">
                                {row.kode}
                              </td>
                              <td className="border border-gray-900 px-2 py-1 font-mono-num text-gray-700">
                                {row.no_ref_eksternal || '-'}
                              </td>
                              <td className="border border-gray-900 px-2 py-1 text-center font-mono-num">
                                {formatDate(row.tanggal)}
                              </td>
                              <td className="border border-gray-900 px-2 py-1">
                                {row.is_void ? (
                                  <div className="flex items-center gap-1.5">
                                    <span className="font-bold tracking-wide text-gray-600 line-through">
                                      {row.vendor_nama}
                                    </span>
                                    <span className="void-badge font-bold text-red-600 font-mono-num">
                                      [*** VOID / BATAL ***]
                                    </span>
                                  </div>
                                ) : (
                                  <div>
                                    <span className="font-medium text-gray-900">{row.vendor_nama}</span>
                                    {isHilang && row.nota_fisik_catatan && (
                                      <div className="text-[10px] text-red-700 mt-0.5">
                                        <strong>Catatan Hilang:</strong> {row.nota_fisik_catatan}
                                      </div>
                                    )}
                                  </div>
                                )}
                              </td>
                              <td className="border border-gray-900 px-2 py-1 text-right font-mono-num font-bold">
                                {row.is_void ? (
                                  <span className="text-gray-400">Rp 0</span>
                                ) : (
                                  formatRp(row.total_sen / 100)
                                )}
                              </td>
                              <td className="border border-gray-900 px-2 py-1 text-center">
                                {row.is_void ? (
                                  <span className="text-gray-400 text-[10px] font-mono-num">[-] VOID</span>
                                ) : isHilang ? (
                                  <>
                                    <span
                                      className="inline-flex items-center px-1.5 py-0.5 rounded bg-red-100 text-red-700 border border-red-300 text-[10px] font-bold print-hidden"
                                      title={row.nota_fisik_catatan ? `Hilang: ${row.nota_fisik_catatan} (ubah melalui Detail Faktur)` : 'Nota fisik hilang (ubah melalui Detail Faktur)'}
                                    >
                                      ⚠ HILANG
                                    </span>
                                    <span className="hidden print:inline-block font-mono-num font-bold text-xs text-red-700">
                                      ✕ HILANG
                                    </span>
                                  </>
                                ) : (
                                  <>
                                    <label className="inline-flex items-center gap-1 cursor-pointer select-none print-hidden">
                                      <input
                                        type="checkbox"
                                        className="h-3.5 w-3.5 rounded border-gray-600 text-blue-600 cursor-pointer"
                                        checked={isAda}
                                        disabled={updatingKode === row.kode}
                                        onChange={() => handleTogglePhysicalStatus(row.kode, row.nota_fisik_status)}
                                      />
                                      <span className={`text-[11px] font-bold ${isAda ? 'text-green-700' : 'text-gray-500'}`}>
                                        {isAda ? 'Ada' : 'Belum'}
                                      </span>
                                    </label>
                                    <span className="hidden print:inline-block font-mono-num font-bold text-xs text-black">
                                      {isAda ? '☑ ADA' : '☐ BELUM'}
                                    </span>
                                  </>
                                )}
                              </td>
                            </tr>
                          );
                        })
                      )}
                    </tbody>
                    <tfoot>
                      <tr className="bg-gray-100 font-bold border-t-2 border-gray-900">
                        <td colSpan={5} className="border border-gray-900 px-3 py-1.5 text-right uppercase text-[11px]">
                          Grand Total Pengeluaran Sah (Eksklusif VOID):
                        </td>
                        <td className="border border-gray-900 px-2 py-1.5 text-right font-mono-num text-sm text-gray-900">
                          {formatRp(totalAktifNominal)}
                        </td>
                        <td className="border border-gray-900 px-2 py-1.5 text-center text-[11px]">
                          <div>{adaCount} / {activeCount} Ada</div>
                          {hilangCount > 0 && (
                            <div className="text-[10px] text-red-700 font-bold">{hilangCount} Hilang</div>
                          )}
                        </td>
                      </tr>
                    </tfoot>
                  </table>
                </div>

                {/* Bagian Bawah: Paraf / Tanda Tangan Ringkas */}
                <div className="pt-2 border-t border-gray-400 grid grid-cols-2 gap-8 text-center text-xs mt-3">
                  <div>
                    <p className="text-[11px] font-semibold text-gray-700 mb-10">
                      Diserahkan Oleh: (Staf Pembelian / Logistik)
                    </p>
                    <div className="signature-box">
                      ( ........................................................... )
                    </div>
                  </div>
                  <div>
                    <p className="text-[11px] font-semibold text-gray-700 mb-10">
                      Diverifikasi &amp; Diklip Oleh: (Kasir / Akuntansi)
                    </p>
                    <div className="signature-box">
                      ( ........................................................... )
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}
