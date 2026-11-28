import { useState, useRef, useEffect, useMemo } from 'react';
import { createPortal } from 'react-dom';

export default function SearchableSelect({ 
  options = [], 
  value, 
  onChange, 
  placeholder = '-- Pilih --', 
  className = '', 
  disabled = false,
  clearable = true 
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [dropdownStyles, setDropdownStyles] = useState({});
  const wrapperRef = useRef(null);
  const dropdownRef = useRef(null);

  const hasValue = value !== undefined && value !== null && value !== '' && String(value).trim() !== '';
  const selectedOption = options.find(opt => String(opt.value) === String(value));
  const displayValue = selectedOption ? selectedOption.label : (hasValue ? String(value) : '');

  const handleClear = (e) => {
    e.preventDefault();
    e.stopPropagation();
    onChange('');
    setSearch('');
    setIsOpen(false);
  };

  const filteredOptions = useMemo(() => {
    if (!search) return options;
    const lowerSearch = search.toLowerCase();
    return options.filter(opt => opt.label.toLowerCase().includes(lowerSearch) || String(opt.value).toLowerCase().includes(lowerSearch));
  }, [options, search]);

  // Click outside to close
  useEffect(() => {
    function handleClickOutside(event) {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target)) {
        if (dropdownRef.current && dropdownRef.current.contains(event.target)) return;
        setIsOpen(false);
        setSearch(''); 
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Recalculate position on scroll/resize
  useEffect(() => {
    if (!isOpen) return;

    const updatePosition = () => {
      if (!wrapperRef.current) return;
      const rect = wrapperRef.current.getBoundingClientRect();
      const spaceBelow = window.innerHeight - rect.bottom;
      const spaceAbove = rect.top;
      
      let maxH = 240; 
      let top;
      
      // Jika ruang bawah sempit dan ruang atas lebih lega
      if (spaceBelow < maxH && spaceAbove > spaceBelow) {
        maxH = Math.min(240, spaceAbove - 8);
        top = rect.top - maxH - 4;
      } else {
        maxH = Math.min(240, spaceBelow - 8);
        top = rect.bottom + 2;
      }

      setDropdownStyles({
        position: 'fixed',
        top: `${top}px`,
        left: `${rect.left}px`,
        width: `${rect.width}px`,
        maxHeight: `${maxH}px`,
        zIndex: 99999,
      });
    };

    updatePosition();
    // Gunakan capture: true untuk menangkap event scroll dari SEMUA ancestor container
    window.addEventListener('scroll', updatePosition, true);
    window.addEventListener('resize', updatePosition);
    return () => {
      window.removeEventListener('scroll', updatePosition, true);
      window.removeEventListener('resize', updatePosition);
    };
  }, [isOpen, search, filteredOptions.length]); // update if items change too

  return (
    <div ref={wrapperRef} className={`relative w-full ${className}`}>
      <div 
        className={`w-full px-3 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-[13px] flex items-center justify-between cursor-text focus-within:ring-2 focus-within:ring-[var(--color-blue-light)] ${disabled ? 'opacity-50 cursor-not-allowed bg-gray-50' : ''}`}
        onClick={() => {
          if (!disabled) {
            setIsOpen(true);
            setSearch('');
          }
        }}
      >
        {isOpen ? (
          <input
            type="text"
            className="w-full bg-transparent outline-none m-0 p-0 text-[13px]"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Ketik untuk mencari..."
            autoFocus
          />
        ) : (
          <span className={`block truncate ${!selectedOption && !hasValue ? 'text-[var(--color-muted)]' : 'font-medium'}`}>
            {displayValue || placeholder}
          </span>
        )}
        <div className="flex items-center gap-1.5 ml-2 shrink-0">
          {clearable && hasValue && !disabled && (
            <button
              type="button"
              className="text-[var(--color-muted)] hover:text-red-500 hover:bg-black/5 dark:hover:bg-white/10 rounded-full w-4 h-4 flex items-center justify-center text-[11px] transition-colors focus:outline-none"
              onClick={handleClear}
              onMouseDown={(e) => {
                e.preventDefault();
                e.stopPropagation();
              }}
              title="Hapus / Kosongkan pilihan"
              aria-label="Kosongkan pilihan"
            >
              ✕
            </button>
          )}
          <span className="text-[var(--color-muted)] text-xs pointer-events-none">▼</span>
        </div>
      </div>

      {isOpen && createPortal(
        <div ref={dropdownRef} style={dropdownStyles} className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-md shadow-lg overflow-y-auto text-[13px] custom-scrollbar">
          <ul className="py-1">
            {clearable && hasValue && !search && (
              <li
                className="px-3 py-1.5 cursor-pointer italic text-xs text-[var(--color-muted)] hover:bg-red-50 dark:hover:bg-red-950/20 hover:text-red-600 border-b border-[var(--color-border)] flex items-center justify-between"
                onMouseDown={(e) => {
                  e.preventDefault();
                  onChange('');
                  setIsOpen(false);
                  setSearch('');
                }}
              >
                <span>-- Kosongkan / Tanpa Pilihan --</span>
                <span className="text-xs text-red-500 font-semibold">✕</span>
              </li>
            )}
            {filteredOptions.length === 0 ? (
              <li className="px-3 py-2 text-[var(--color-muted)]">Tidak ada hasil</li>
            ) : (
              filteredOptions.map((opt) => (
                <li
                  key={opt.value}
                  className={`px-3 py-2 cursor-pointer hover:bg-[var(--color-bg)] ${String(opt.value) === String(value) ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] font-semibold' : ''}`}
                  onMouseDown={(e) => {
                    e.preventDefault(); 
                    onChange(opt.value);
                    setIsOpen(false);
                    setSearch('');
                  }}
                >
                  {opt.label}
                </li>
              ))
            )}
          </ul>
        </div>,
        document.body
      )}
    </div>
  );
}
