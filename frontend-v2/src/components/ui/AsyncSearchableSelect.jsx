import { useState, useRef, useEffect, useMemo } from 'react';
import { createPortal } from 'react-dom';

const EMPTY_ARRAY = [];

export default function AsyncSearchableSelect({ 
  value, 
  onChange, 
  fetchOptions, // function(searchQuery: string) => Promise<{value, label}[]>
  defaultOptions = EMPTY_ARRAY, // pre-loaded options or selected option to ensure label shows on mount
  placeholder = '-- Pilih --', 
  className = '', 
  disabled = false 
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [remoteOptions, setRemoteOptions] = useState([]);
  const [dropdownStyles, setDropdownStyles] = useState({});
  const wrapperRef = useRef(null);
  const dropdownRef = useRef(null);

  const defaultOptionsRef = useRef(defaultOptions);
  const valueRef = useRef(value);

  useEffect(() => {
    defaultOptionsRef.current = defaultOptions;
    valueRef.current = value;
  });

  // Debounce search
  useEffect(() => {
    if (!isOpen) return;
    const timer = setTimeout(() => {
      setLoading(true);
      fetchOptions(search)
        .then((res) => {
          // Merge with defaultOptions to preserve the currently selected label if it's not in the results
          const newOpts = Array.isArray(res) ? [...res] : [];
          const currentVal = valueRef.current;
          const hasSelected = newOpts.some(o => String(o.value) === String(currentVal));
          if (!hasSelected && currentVal) {
            const defOpt = (defaultOptionsRef.current || []).find(o => String(o.value) === String(currentVal));
            if (defOpt) newOpts.push(defOpt);
          }
          setRemoteOptions(newOpts);
        })
        .catch(() => setRemoteOptions([]))
        .finally(() => setLoading(false));
    }, 300);
    return () => clearTimeout(timer);
  }, [search, isOpen, fetchOptions]);

  const options = useMemo(() => {
    const merged = [...remoteOptions];
    for (const option of defaultOptions) {
      if (!merged.some(item => String(item.value) === String(option.value))) {
        merged.push(option);
      }
    }
    return merged;
  }, [defaultOptions, remoteOptions]);

  const selectedOption = options.find(opt => String(opt.value) === String(value));
  const displayValue = selectedOption ? selectedOption.label : '';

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
    window.addEventListener('scroll', updatePosition, true);
    window.addEventListener('resize', updatePosition);
    return () => {
      window.removeEventListener('scroll', updatePosition, true);
      window.removeEventListener('resize', updatePosition);
    };
  }, [isOpen, search, options.length]);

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
          <span className={`block truncate ${!selectedOption ? 'text-[var(--color-muted)]' : 'font-medium'}`}>
            {displayValue || placeholder}
          </span>
        )}
        <span className="text-[var(--color-muted)] ml-2 text-xs">▼</span>
      </div>

      {isOpen && createPortal(
        <div ref={dropdownRef} style={dropdownStyles} className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-md shadow-lg overflow-y-auto text-[13px] custom-scrollbar">
          <ul className="py-1">
            {loading ? (
              <li className="px-3 py-2 text-[var(--color-muted)] italic">Mencari...</li>
            ) : options.length === 0 ? (
              <li className="px-3 py-2 text-[var(--color-muted)]">Tidak ada hasil</li>
            ) : (
              options.map((opt) => (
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
