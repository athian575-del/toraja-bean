import { useState, useRef, useEffect, useMemo } from 'react';
import { createPortal } from 'react-dom';

/**
 * CreatableCombobox
 * ERP Combobox yang memadukan input teks bebas dengan dropdown rekomendasi lengkap.
 * - Menampilkan seluruh opsi tersimpan saat tombol dropdown diklik.
 * - Memfilter opsi saat pengguna mengetik.
 * - Memungkinkan input nilai baru secara bebas tanpa terkunci.
 */
export default function CreatableCombobox({
  options = [],
  value = '',
  onChange,
  placeholder = 'Pilih atau ketik baru...',
  className = '',
  disabled = false,
  uppercase = true
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [showAll, setShowAll] = useState(false);
  const [dropdownStyles, setDropdownStyles] = useState({});
  const wrapperRef = useRef(null);
  const dropdownRef = useRef(null);
  const inputRef = useRef(null);

  // Normalisasi opsi ke array string unik
  const stringOptions = useMemo(() => {
    const list = options.map(opt => {
      if (typeof opt === 'object' && opt !== null) {
        return String(opt.value ?? opt.label ?? '');
      }
      return String(opt ?? '');
    });
    return Array.from(new Set(list.map(s => s.trim()).filter(Boolean)));
  }, [options]);

  const inputValue = value ?? '';

  // Filter opsi berdasarkan teks input, kecuali jika showAll aktif
  const filteredOptions = useMemo(() => {
    if (showAll || !inputValue.trim()) {
      return stringOptions;
    }
    const lower = inputValue.toLowerCase().trim();
    return stringOptions.filter(opt => opt.toLowerCase().includes(lower));
  }, [stringOptions, inputValue, showAll]);

  const hasExactMatch = useMemo(() => {
    const lower = inputValue.toLowerCase().trim();
    return stringOptions.some(opt => opt.toLowerCase() === lower);
  }, [stringOptions, inputValue]);

  // Click outside to close
  useEffect(() => {
    function handleClickOutside(event) {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target)) {
        if (dropdownRef.current && dropdownRef.current.contains(event.target)) return;
        setIsOpen(false);
        setShowAll(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Hitung posisi dropdown floating (portal)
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
  }, [isOpen, filteredOptions.length]);

  const handleSelect = (val) => {
    const finalVal = uppercase ? String(val).toUpperCase() : String(val);
    if (onChange) {
      onChange({ target: { value: finalVal } });
    }
    setIsOpen(false);
    setShowAll(false);
  };

  const handleInputChange = (e) => {
    let val = e.target.value;
    if (uppercase) val = val.toUpperCase();
    setShowAll(false);
    setIsOpen(true);
    if (onChange) {
      onChange({ target: { value: val } });
    }
  };

  const toggleDropdown = (e) => {
    e.stopPropagation();
    if (disabled) return;
    setShowAll(true);
    setIsOpen(prev => !prev);
    if (!isOpen && inputRef.current) {
      inputRef.current.focus();
    }
  };

  return (
    <div ref={wrapperRef} className="relative w-full">
      <div className="relative flex items-center w-full">
        <input
          ref={inputRef}
          type="text"
          disabled={disabled}
          className={`${className} pr-8`}
          value={inputValue}
          placeholder={placeholder}
          onChange={handleInputChange}
          onFocus={() => {
            if (!disabled) {
              setIsOpen(true);
            }
          }}
        />
        <button
          type="button"
          tabIndex={-1}
          disabled={disabled}
          onClick={toggleDropdown}
          aria-label="Tampilkan semua pilihan"
          className="absolute right-2 text-[var(--color-muted)] hover:text-[var(--color-foreground)] p-1 rounded transition-colors focus:outline-none cursor-pointer"
        >
          <span className="text-[10px] block transition-transform transform select-none">
            {isOpen ? '▲' : '▼'}
          </span>
        </button>
      </div>

      {isOpen && createPortal(
        <div
          ref={dropdownRef}
          style={dropdownStyles}
          className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-md shadow-xl overflow-y-auto text-[13px] custom-scrollbar divide-y divide-[var(--color-border)]/40"
        >
          {/* Header bar jika sedang dalam mode filter */}
          {stringOptions.length > 0 && !showAll && inputValue.trim() && (
            <div className="px-3 py-1.5 bg-[var(--color-bg-alt)] text-[11px] flex justify-between items-center text-[var(--color-muted)] select-none">
              <span>Cocok: {filteredOptions.length} dari {stringOptions.length}</span>
              <button
                type="button"
                className="text-[var(--color-primary)] font-bold hover:underline cursor-pointer"
                onMouseDown={(e) => {
                  e.preventDefault();
                  setShowAll(true);
                }}
              >
                Tampilkan Semua
              </button>
            </div>
          )}

          {/* Opsi input nilai baru jika belum ada di opsi */}
          {inputValue.trim() !== '' && !hasExactMatch && (
            <div
              className="px-3 py-2 cursor-pointer bg-[var(--color-primary)]/10 hover:bg-[var(--color-primary)]/20 text-[var(--color-primary)] font-semibold flex items-center justify-between transition-colors"
              onMouseDown={(e) => {
                e.preventDefault();
                handleSelect(inputValue);
              }}
            >
              <span>+ Gunakan &quot;{inputValue}&quot;</span>
              <span className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-[var(--color-primary)] text-white">Baru</span>
            </div>
          )}

          {/* Daftar pilihan */}
          <ul className="py-1">
            {filteredOptions.length === 0 ? (
              <li className="px-3 py-2 text-[var(--color-muted)] text-xs italic">
                {inputValue.trim() ? 'Tidak ada pilihan yang cocok' : 'Belum ada data sebelumnya'}
              </li>
            ) : (
              filteredOptions.map((opt) => {
                const isSelected = String(opt).toLowerCase() === inputValue.toLowerCase();
                return (
                  <li
                    key={opt}
                    className={`px-3 py-2 cursor-pointer flex items-center justify-between hover:bg-[var(--color-bg)] transition-colors ${
                      isSelected
                        ? 'bg-[var(--color-primary)]/15 font-bold text-[var(--color-primary)]'
                        : 'text-[var(--color-foreground)]'
                    }`}
                    onMouseDown={(e) => {
                      e.preventDefault();
                      handleSelect(opt);
                    }}
                  >
                    <span>{opt}</span>
                    {isSelected && <span className="text-xs text-[var(--color-primary)] font-bold">✓</span>}
                  </li>
                );
              })
            )}
          </ul>
        </div>,
        document.body
      )}
    </div>
  );
}
