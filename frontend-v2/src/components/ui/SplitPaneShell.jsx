
/**
 * SplitPaneShell - Komponen Layar Terbelah Standar ERP (True ERP UX)
 * Memisahkan Panel Kiri (seperti header dokumen / daftar filter) dan Panel Kanan
 * (tabel detail / editor) di mana masing-masing panel dibekali min-h-0
 * dan guliran (scrollbar) independen yang bebas pemotongan.
 */
export default function SplitPaneShell({
  leftPanel,
  rightPanel,
  leftWidth = 'w-64',
  className = '',
}) {
  return (
    <div className={`flex h-full min-h-0 ${className}`}>
      {/* LEFT PANEL */}
      <div
        className={`${leftWidth} flex-shrink-0 border-r border-[var(--color-border)] flex flex-col min-h-0 overflow-y-auto bg-[var(--color-bg)]`}
      >
        {leftPanel}
      </div>

      {/* RIGHT PANEL */}
      <div className="flex-1 flex flex-col min-h-0 overflow-hidden bg-[var(--color-card)]">
        {rightPanel}
      </div>
    </div>
  );
}
