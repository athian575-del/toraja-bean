
/**
 * PageShell - Komponen Wadah Standar ERP (True ERP UX)
 * Mengunci elastisitas vertikal (h-full flex flex-col min-h-0) agar seluruh
 * tabel, kartu, dan form di dalamnya otomatis menerapkan slider (scrollbar)
 * serta terhindar dari pemotongan layar (viewport clipping).
 */
export default function PageShell({
  title,
  subtitle,
  actions,
  children,
  className = '',
}) {
  return (
    <div className={`space-y-4 h-full flex flex-col min-h-0 fade-in ${className}`}>
      {(title || subtitle || actions) && (
        <div className="flex items-center justify-between shrink-0">
          <div>
            {title && (
              <h2 className="text-2xl font-extrabold tracking-tight text-[var(--color-primary)]">
                {title}
              </h2>
            )}
            {subtitle && (
              <p className="text-sm font-medium text-[var(--color-muted)] mt-0.5">
                {subtitle}
              </p>
            )}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      <div className="flex-1 flex flex-col min-h-0">
        {children}
      </div>
    </div>
  );
}
