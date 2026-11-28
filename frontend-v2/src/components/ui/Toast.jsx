import { useToast } from '../../context/ToastContext';

export default function Toast() {
  const { toasts, setToasts } = useToast();

  const colorMap = {
    success: 'var(--color-green)',
    error: 'var(--color-red)',
    warning: 'var(--color-amber)',
    info: 'var(--color-blue)',
  };

  const iconMap = {
    success: '✅',
    error: '❌',
    warning: '⚠️',
    info: 'ℹ️'
  };

  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-6 right-6 z-[2000] flex flex-col gap-2">
      {toasts.map(t => (
        <div 
          key={t.id} 
          className="bg-[var(--color-card)] shadow-[var(--shadow)] rounded p-3 flex items-start gap-3 min-w-[250px] max-w-[350px] animate-up"
          style={{ borderLeft: `4px solid ${colorMap[t.type] || colorMap.info}` }}
        >
          <div className="shrink-0 mt-0.5">{iconMap[t.type] || iconMap.info}</div>
          <div className="flex-1 text-sm text-[var(--color-text)] mt-0.5">{t.message}</div>
          <button 
            onClick={() => setToasts(prev => prev.filter(item => item.id !== t.id))}
            className="text-[var(--color-muted)] hover:text-[var(--color-text)] shrink-0"
          >
            ✕
          </button>
        </div>
      ))}
    </div>
  );
}
