export default function Card({ title, actions, children, className = '', padding = 'md' }) {
  const paddingMap = {
    none: '',
    sm: 'p-4',
    md: 'p-6',
    lg: 'p-8',
  };
  
  return (
    <div 
      className={`bg-[var(--color-card)] border border-[var(--color-border)] rounded-lg shadow-[var(--shadow-sm)] hover:shadow-[var(--shadow)] transition-shadow duration-200 flex flex-col overflow-hidden ${className}`}
    >
      {(title || actions) && (
        <div className="flex items-center justify-between border-b border-[var(--color-border)] px-5 py-4 bg-transparent shrink-0">
          {title && <h3 className="text-base font-semibold text-[var(--color-text)] tracking-tight">{title}</h3>}
          {actions && <div className="flex items-center gap-3">{actions}</div>}
        </div>
      )}
      <div className={`flex-1 flex flex-col min-h-0 ${paddingMap[padding] || paddingMap.md}`}>
        {children}
      </div>
    </div>
  );
}
