export default function DataTable({ columns, data, loading = false, emptyText = 'Tidak ada data', className = '', rowStyle, onRowClick, rowClassName }) {
  return (
    <div className={`w-full overflow-x-auto ${className}`}>
      <table className="w-full text-sm text-left">
        <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
          <tr>
            {columns.map((col, i) => (
              <th key={i} className="px-4 py-3" style={{ width: col.width }}>
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {loading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <tr key={`skeleton-${i}`} className="border-b border-[var(--color-border)]">
                {columns.map((_, j) => (
                  <td key={j} className="px-4 py-3">
                    <div className="h-4 bg-[var(--color-border)] rounded animate-pulse w-3/4"></div>
                  </td>
                ))}
              </tr>
            ))
          ) : data.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="px-4 py-12 text-center text-sm text-[var(--color-muted)] bg-[var(--color-card)]">
                {emptyText}
              </td>
            </tr>
          ) : (
            data.map((row, i) => (
              <tr
                key={i}
                className={`border-b border-[var(--color-border)] hover:bg-[var(--color-bg-hover)] transition-colors${onRowClick ? ' cursor-pointer' : ''}${rowClassName ? ` ${rowClassName(row)}` : ''}`}
                style={rowStyle ? rowStyle(row) : {}}
                onClick={onRowClick ? () => onRowClick(row) : undefined}
              >
                {columns.map((col, j) => (
                  <td key={j} className="px-4 py-3 text-[var(--color-text)]">
                    {col.render ? col.render(row[col.key], row) : row[col.key]}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
