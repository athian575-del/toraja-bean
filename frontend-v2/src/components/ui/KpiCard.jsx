
/**
 * KpiCard - A modern metric card with subtle hover lift and accent color.
 * Designed for 'Cognitive Calm' and 'Clarity Over Aesthetics'.
 * 
 * @param {string} title - The metric label
 * @param {string} value - The formatted numeric value
 * @param {string} color - The accent color variant ('blue', 'green', 'amber', 'red', 'neutral')
 */
export default function KpiCard({ title, value, color = 'neutral', className = '', rightAction = null, subtitle = null }) {
  // Color mappings for full border and subtle background tint
  const colorMap = {
    blue: 'border-[var(--color-blue-light)] bg-[#f4f8fc]',
    green: 'border-[var(--color-green-light)] bg-[#f2fcf5]',
    amber: 'border-[var(--color-amber-light)] bg-[#fdfaf2]',
    red: 'border-[var(--color-red-light)] bg-[#fcf2f2]',
    neutral: 'border-[var(--color-border)] bg-[var(--color-bg)]'
  };

  const textMap = {
    blue: 'text-[var(--color-blue-dark)]',
    green: 'text-[#166534]', // Darker green for contrast
    amber: 'text-[#92400e]', // Darker amber for contrast
    red: 'text-[#991b1b]',   // Darker red for contrast
    neutral: 'text-[var(--color-ink)]'
  };

  const accentClass = colorMap[color] || colorMap.neutral;
  const textClass = textMap[color] || textMap.neutral;

  return (
    <div 
      className={`
        relative overflow-hidden rounded-lg border p-5 
        shadow-[var(--shadow-sm)] transition-all duration-300 ease-out 
        hover:-translate-y-1 hover:shadow-md 
        ${accentClass} ${className}
      `}
    >
      <div className="flex flex-col gap-1.5">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium uppercase tracking-wider text-[var(--color-muted)]">
            {title}
          </span>
          {rightAction}
        </div>
        <span className={`text-2xl font-mono-num font-semibold tracking-tight ${textClass}`}>
          {value}
        </span>
        {subtitle && (
          <div className="mt-0.5 text-xs text-[var(--color-muted)]">
            {subtitle}
          </div>
        )}
      </div>
    </div>
  );
}
