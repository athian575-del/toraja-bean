import { useState, useEffect } from 'react';

function stripLeadingZeros(digits) {
  if (!digits) return '';
  return digits.replace(/^0+(?=\d)/, '');
}

function formatIntId(digits) {
  if (!digits) return '';
  const clean = stripLeadingZeros(digits);
  return clean.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

function canonicalizeRaw(val) {
  if (val === '' || val === null || val === undefined) return '';
  const s = String(val).trim();
  if (!s) return '';

  const dotCount = (s.match(/\./g) || []).length;
  if (dotCount > 1) {
    const digits = s.replace(/[^0-9]/g, '');
    return digits ? stripLeadingZeros(digits) : '';
  }

  const dotIdx = s.indexOf('.');
  if (dotIdx === -1) {
    const digits = s.replace(/[^0-9]/g, '');
    return digits ? stripLeadingZeros(digits) : '';
  }

  const intPartRaw = s.slice(0, dotIdx).replace(/[^0-9]/g, '');
  const decPartRaw = s.slice(dotIdx + 1).replace(/[^0-9]/g, '').replace(/0+$/, '');
  if (!intPartRaw && !decPartRaw) return '';
  const cleanInt = intPartRaw ? stripLeadingZeros(intPartRaw) : '0';
  return decPartRaw ? `${cleanInt}.${decPartRaw}` : cleanInt;
}

// eslint-disable-next-line react-refresh/only-export-components
export function areCanonicalRawEqual(propStr, draftRawStr) {
  return canonicalizeRaw(propStr) === canonicalizeRaw(draftRawStr);
}

/**
 * Format raw prop value from parent/API ("83333.54", 1.125, "1234.567", 0)
 * into Indonesian display string ("83.333,54", "1,125", "1.234,567", "0").
 * Does not silently round decimals from parent.
 */
// eslint-disable-next-line react-refresh/only-export-components
export function formatFromRawProp(val, allowDecimal = false) {
  if (val === '' || val === null || val === undefined) {
    return { display: '', raw: '' };
  }

  const s = String(val).trim();
  if (!s) {
    return { display: '', raw: '' };
  }

  if (!allowDecimal) {
    const raw = s.replace(/[^0-9]/g, '');
    if (!raw) return { display: '', raw: '' };
    return {
      display: formatIntId(raw),
      raw,
    };
  }

  if (s.includes(',')) {
    const commaIdx = s.indexOf(',');
    const intRaw = s.slice(0, commaIdx).replace(/[^0-9]/g, '');
    const decDigits = s.slice(commaIdx + 1).replace(/[^0-9]/g, '');
    if (!intRaw && !decDigits) return { display: '', raw: '' };
    const cleanInt = intRaw ? stripLeadingZeros(intRaw) : '0';
    if (decDigits.length > 0) {
      return {
        display: `${formatIntId(cleanInt)},${decDigits}`,
        raw: `${cleanInt}.${decDigits}`,
      };
    }
    return {
      display: formatIntId(cleanInt),
      raw: cleanInt,
    };
  }

  const dotCount = (s.match(/\./g) || []).length;
  if (dotCount > 1) {
    const intRaw = s.replace(/[^0-9]/g, '');
    if (!intRaw) return { display: '', raw: '' };
    const cleanInt = stripLeadingZeros(intRaw);
    return {
      display: formatIntId(cleanInt),
      raw: cleanInt,
    };
  }

  if (dotCount === 1) {
    const [leftPart, rightPart] = s.split('.');
    const intDigits = leftPart.replace(/[^0-9]/g, '');
    const decDigits = rightPart.replace(/[^0-9]/g, '');
    if (!intDigits && !decDigits) return { display: '', raw: '' };
    const cleanInt = intDigits ? stripLeadingZeros(intDigits) : '0';
    if (decDigits.length > 0) {
      return {
        display: `${formatIntId(cleanInt)},${decDigits}`,
        raw: `${cleanInt}.${decDigits}`,
      };
    }
    return {
      display: formatIntId(cleanInt),
      raw: cleanInt,
    };
  }

  const intDigits = s.replace(/[^0-9]/g, '');
  if (!intDigits) return { display: '', raw: '' };
  const cleanInt = stripLeadingZeros(intDigits);
  return {
    display: formatIntId(cleanInt),
    raw: cleanInt,
  };
}

/**
 * Parse user-typed DOM input (id-ID format: '.' = thousands, ',' = decimal).
 * Never treats '.' as decimal unless typed as a single trailing '.' (+1 length).
 */
// eslint-disable-next-line react-refresh/only-export-components
export function parseUserTyped(typed, prevDisplay, allowDecimal = false) {
  if (typed === '' || typed === null || typed === undefined) {
    return { display: '', raw: '' };
  }

  let s = String(typed);

  if (!allowDecimal) {
    const rawDigits = s.replace(/[^0-9]/g, '');
    if (!rawDigits) return { display: '', raw: '' };
    const cleanInt = stripLeadingZeros(rawDigits);
    return {
      display: formatIntId(cleanInt),
      raw: cleanInt,
    };
  }

  const prevLen = (prevDisplay || '').length;
  if (!s.includes(',') && s.endsWith('.') && s.length === prevLen + 1) {
    s = `${s.slice(0, -1)},`;
  }

  if (s.includes(',')) {
    const commaIdx = s.indexOf(',');
    const intDigits = s.slice(0, commaIdx).replace(/[^0-9]/g, '');
    const decDigits = s.slice(commaIdx + 1).replace(/[^0-9]/g, '').slice(0, 2);
    const cleanInt = intDigits ? stripLeadingZeros(intDigits) : '0';
    return {
      display: `${formatIntId(cleanInt)},${decDigits}`,
      raw: decDigits.length > 0 ? `${cleanInt}.${decDigits}` : cleanInt,
    };
  }

  const rawDigits = s.replace(/[^0-9]/g, '');
  if (!rawDigits) return { display: '', raw: '' };
  const cleanInt = stripLeadingZeros(rawDigits);
  return {
    display: formatIntId(cleanInt),
    raw: cleanInt,
  };
}

/**
 * CurrencyInput — Indonesian number format input
 * Display format : 83.333,54  (dot = thousands, comma = decimal)
 * Raw value sent : "83333.54"  (plain JS number string)
 */
export default function CurrencyInput({
  value,
  onChange,
  onBlur,
  onKeyDown,
  className,
  placeholder,
  disabled,
  // step = 'any', // ARCHIVED: unused in text input
  required = false,
  allowDecimal = false,
  ...props
}) {
  const [draft, setDraft] = useState(null);

  const propFormatted = formatFromRawProp(value, allowDecimal);
  const normalizedProp = propFormatted.raw;

  const isDraftActive =
    draft !== null &&
    (value === undefined || areCanonicalRawEqual(normalizedProp, draft.raw));

  const shown = isDraftActive ? draft.display : propFormatted.display;

  useEffect(() => {
    if (value !== undefined && draft !== null && !areCanonicalRawEqual(normalizedProp, draft.raw)) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setDraft(null);
    }
  }, [normalizedProp, value]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleChange = (e) => {
    const typed = e.target.value;
    const next = parseUserTyped(typed, shown, allowDecimal);
    setDraft(next);

    if (onChange) {
      onChange({ ...e, target: { ...e.target, value: next.raw, name: props.name } });
    }
  };

  const handleBlur = (e) => {
    setDraft(null);
    if (onBlur) onBlur(e);
  };

  const handleKeyDown = (e) => {
    if (allowDecimal && (e.key === '.' || e.code === 'NumpadDecimal')) {
      e.preventDefault();
      if (!shown.includes(',')) {
        const inputEl = e.currentTarget || e.target;
        const start = typeof inputEl?.selectionStart === 'number' ? inputEl.selectionStart : shown.length;
        const end = typeof inputEl?.selectionEnd === 'number' ? inputEl.selectionEnd : start;
        const nextTyped = `${shown.slice(0, start)},${shown.slice(end)}`;
        const next = parseUserTyped(nextTyped, shown, allowDecimal);
        setDraft(next);
        if (onChange) {
          onChange({ ...e, target: { ...e.target, value: next.raw, name: props.name } });
        }
      }
    }
    if (onKeyDown) onKeyDown(e);
  };

  return (
    <input
      type="text"
      inputMode={allowDecimal ? 'decimal' : 'numeric'}
      value={shown}
      onChange={handleChange}
      onBlur={handleBlur}
      onKeyDown={handleKeyDown}
      className={className}
      placeholder={placeholder}
      disabled={disabled}
      required={required}
      {...props}
    />
  );
}
