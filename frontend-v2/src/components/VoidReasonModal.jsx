import { Modal, Button } from './ui';

const inputClass =
  'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

export default function VoidReasonModal({
  isOpen,
  onClose,
  onConfirm,
  title,
  warningTitle = 'Peringatan Konsekuensi Akuntansi:',
  consequences = [],
  requireReason = true,
  reason = '',
  onReasonChange,
  placeholder = 'Tuliskan alasan pembatalan dokumen...',
  confirmLabel = 'Konfirmasi VOID',
  loading = false,
}) {
  const trimmedReason = String(reason || '').trim();

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={title} size="md" loading={loading}>
      <div className="space-y-4">
        <div className="p-3 bg-[var(--color-red-light)] border border-[var(--color-red)]/30 rounded-lg text-xs text-[var(--color-red-dark)] space-y-1.5">
          <p className="font-bold flex items-center gap-1.5 text-sm">
            <span>⚠️</span> {warningTitle}
          </p>
          {consequences.length > 0 && (
            <ul className="list-disc pl-4 space-y-1">
              {consequences.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          )}
        </div>

        {requireReason && (
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
              Alasan Pembatalan / Void <span className="text-[var(--color-red)]">*</span>
            </label>
            <textarea
              rows={3}
              value={reason}
              onChange={(e) => onReasonChange?.(e.target.value)}
              placeholder={placeholder}
              className={inputClass}
            />
          </div>
        )}

        <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
          <Button variant="ghost" size="sm" onClick={onClose} disabled={loading}>
            Batal
          </Button>
          <Button
            variant="danger"
            size="sm"
            onClick={onConfirm}
            loading={loading}
            disabled={loading || (requireReason && !trimmedReason)}
          >
            {confirmLabel}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
