import { useEffect, useRef, useState } from 'react';
import { Button, Modal } from './ui';
import { saveBlobDownload } from '../api/client';
import { useToast } from '../context/ToastContext';

export default function PdfPreviewModal({
  isOpen,
  onClose,
  title = 'Pratinjau Dokumen PDF',
  subtitle = '',
  loadPdf,
  allowFramePrint = true,
  infoNote = '',
  onOfficialDownload = null,
  downloadLabel = '⬇ Unduh PDF',
  downloadDisabled = false,
  downloadDisabledTitle = '',
}) {
  const { toast } = useToast();
  const iframeRef = useRef(null);
  const loadPdfRef = useRef(loadPdf);
  loadPdfRef.current = loadPdf;

  const [pdfState, setPdfState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [downloading, setDownloading] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (!isOpen) {
      setPdfState(null);
      setError('');
      setLoading(false);
      return undefined;
    }

    let cancelled = false;
    let activeUrl = null;
    setLoading(true);
    setError('');
    setPdfState(null);

    Promise.resolve()
      .then(() => loadPdfRef.current?.())
      .then((res) => {
        if (cancelled) return;
        if (!res?.blob) {
          throw new Error('Berkas PDF tidak tersedia untuk pratinjau.');
        }
        activeUrl = URL.createObjectURL(res.blob);
        setPdfState({
          blob: res.blob,
          blobUrl: activeUrl,
          filename: res.filename || 'dokumen.pdf',
        });
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err?.message || 'Gagal memuat pratinjau PDF');
          setPdfState(null);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
      if (activeUrl) {
        URL.revokeObjectURL(activeUrl);
      }
    };
  }, [isOpen, reloadKey]);

  const handleClose = () => {
    if (downloading) return;
    onClose?.();
  };

  const handleFramePrint = () => {
    try {
      const win = iframeRef.current?.contentWindow;
      if (!win) {
        throw new Error('Pratinjau PDF belum siap dicetak.');
      }
      win.focus();
      win.print();
    } catch {
      toast('Browser memblokir cetak langsung dari frame pratinjau. Gunakan ikon cetak pada viewer PDF atau Unduh PDF.', 'info');
    }
  };

  const handleDownload = async () => {
    if (downloadDisabled || downloading) return;
    if (onOfficialDownload) {
      setDownloading(true);
      try {
        await onOfficialDownload();
      } catch (err) {
        toast(err?.message || 'Gagal mengunduh PDF resmi', 'error');
      } finally {
        setDownloading(false);
      }
      return;
    }

    if (!pdfState?.blob) return;
    setDownloading(true);
    try {
      saveBlobDownload(pdfState.blob, pdfState.filename);
      toast(`Dokumen ${pdfState.filename} berhasil diunduh`, 'success');
    } catch (err) {
      toast(err?.message || 'Gagal mengunduh dokumen PDF', 'error');
    } finally {
      setDownloading(false);
    }
  };

  const isDownloadActionDisabled =
    downloading ||
    downloadDisabled ||
    (!onOfficialDownload && (loading || Boolean(error) || !pdfState?.blob));

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title={title}
      size="full"
      fullHeight={true}
      closeOnBackdrop={false}
      closeOnEscape={!downloading}
      footer={
        <div className="flex flex-wrap w-full items-center justify-between gap-3">
          <div className="text-xs text-[var(--color-muted)] flex-1 min-w-[220px]">
            {infoNote || 'Pratinjau dokumen PDF di layar sebelum dicetak atau diunduh.'}
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={handleClose} disabled={downloading}>
              Tutup
            </Button>
            {allowFramePrint && (
              <Button
                variant="secondary"
                size="sm"
                onClick={handleFramePrint}
                disabled={loading || Boolean(error) || !pdfState?.blobUrl}
              >
                🖨️ Cetak
              </Button>
            )}
            <Button
              variant="primary"
              size="sm"
              loading={downloading}
              disabled={isDownloadActionDisabled}
              title={downloadDisabled ? downloadDisabledTitle : undefined}
              onClick={handleDownload}
            >
              {downloading ? '⏳ Memproses...' : downloadLabel}
            </Button>
          </div>
        </div>
      }
    >
      <div className="flex flex-col flex-1 min-h-0 h-full gap-3">
        {subtitle && (
          <div className="text-xs text-[var(--color-muted)] bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md px-3 py-2 flex items-center justify-between gap-2">
            <span>{subtitle}</span>
            {pdfState?.filename && (
              <span className="font-mono text-[11px] text-[var(--color-text)]">{pdfState.filename}</span>
            )}
          </div>
        )}

        {loading ? (
          <div className="flex-1 min-h-0 flex flex-col items-center justify-center gap-3 text-sm text-[var(--color-muted)] bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
            <svg className="w-8 h-8 animate-spin text-[var(--color-primary)]" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <span>Menyiapkan pratinjau dokumen PDF...</span>
          </div>
        ) : error ? (
          <div className="flex-1 min-h-0 flex flex-col items-center justify-center gap-3 p-6 text-center bg-[var(--color-red-light)] border border-[var(--color-error)]/30 rounded-lg text-[var(--color-error)]">
            <p className="font-bold text-sm">Gagal Memuat Pratinjau PDF</p>
            <p className="text-xs max-w-lg">{error}</p>
            <Button variant="secondary" size="sm" onClick={() => setReloadKey((k) => k + 1)}>
              Muat Ulang
            </Button>
          </div>
        ) : pdfState?.blobUrl ? (
          <iframe
            ref={iframeRef}
            src={pdfState.blobUrl}
            title={title}
            className="w-full h-full flex-1 rounded-lg border border-[var(--color-border)] bg-white"
          />
        ) : (
          <div className="flex-1 min-h-0 flex items-center justify-center text-sm text-[var(--color-muted)] bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
            Dokumen PDF belum dimuat.
          </div>
        )}
      </div>
    </Modal>
  );
}
