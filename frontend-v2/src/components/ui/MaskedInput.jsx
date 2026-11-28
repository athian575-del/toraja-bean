import { useState, useEffect } from 'react';

export function MaskedInput({ value, onChange, placeholder, className, disabled, readOnly, name, maxLength, ...props }) {
  const [displayValue, setDisplayValue] = useState('');

  const formatChunks = (val) => {
    if (val === undefined || val === null) return '';
    const digits = String(val).replace(/\D/g, '');
    const match = digits.match(/.{1,4}/g);
    return match ? match.join('-') : '';
  };

  useEffect(() => {
    // ARCHIVED: setDisplayValue(formatChunks(value));
    const timer = window.setTimeout(() => {
      setDisplayValue(formatChunks(value));
    }, 0);
    return () => window.clearTimeout(timer);
  }, [value]);

  const handleChange = (e) => {
    const raw = e.target.value;
    let digitsOnly = raw.replace(/\D/g, '');
    if (maxLength) {
      digitsOnly = digitsOnly.slice(0, parseInt(maxLength, 10));
    }
    setDisplayValue(formatChunks(digitsOnly));
    
    if (onChange) {
      // Provide a synthetic event to match standard input behavior
      onChange({ target: { name, value: digitsOnly } });
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Backspace') {
      const input = e.target;
      const { selectionStart, selectionEnd, value: curVal } = input;
      if (selectionStart === selectionEnd && selectionStart > 0) {
        if (curVal[selectionStart - 1] === '-') {
          e.preventDefault();
          const digitsBefore = curVal.slice(0, selectionStart - 1).replace(/\D/g, '');
          const digitsAfter = curVal.slice(selectionStart).replace(/\D/g, '');
          const newDigits = (digitsBefore.slice(0, -1) + digitsAfter).slice(0, maxLength ? parseInt(maxLength, 10) : undefined);
          setDisplayValue(formatChunks(newDigits));
          if (onChange) {
            onChange({ target: { name, value: newDigits } });
          }
        }
      }
    }
  };

  return (
    <input
      type="text"
      className={className}
      placeholder={placeholder}
      value={displayValue}
      onChange={handleChange}
      onKeyDown={handleKeyDown}
      disabled={disabled}
      readOnly={readOnly}
      name={name}
      {...props}
    />
  );
}
