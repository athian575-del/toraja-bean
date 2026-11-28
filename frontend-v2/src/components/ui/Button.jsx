import { useContext, useEffect } from 'react';
import { ModalContext } from './Modal';

export default function Button({ 
  variant = 'primary', 
  size = 'md', 
  children, 
  onClick, 
  disabled = false, 
  loading = false, 
  type = 'button', 
  className = '' 
}) {
  const modalCtx = useContext(ModalContext);

  useEffect(() => {
    if (modalCtx?.registerLoading && loading) {
      modalCtx.registerLoading(true);
      return () => modalCtx.registerLoading(false);
    }
  }, [loading, modalCtx]);

  const sizeStyles = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-6 py-3 text-base'
  };

  const variantStyles = {
    primary: 'bg-[var(--color-blue)] text-white hover:bg-[var(--color-blue-2)] border border-transparent shadow-[var(--shadow-sm)]',
    secondary: 'bg-[var(--color-card)] border border-[var(--color-border)] text-[var(--color-text)] hover:bg-[var(--color-bg)] shadow-[var(--shadow-sm)]',
    danger: 'bg-[var(--color-red)] text-white hover:bg-[var(--color-red-2)] border border-transparent shadow-[var(--shadow-sm)]',
    ghost: 'bg-transparent border border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)] hover:bg-[var(--color-bg)]',
    white: 'bg-white text-blue-950 hover:bg-blue-50 border border-transparent shadow-md disabled:opacity-100 disabled:bg-white/20 disabled:text-white/70 disabled:border-white/25'
  };

  const baseStyles = 'inline-flex items-center justify-center font-medium rounded-[8px] transition-all duration-200 active:scale-[0.98] focus:outline-none focus:ring-2 focus:ring-[var(--color-border)] focus:ring-offset-1 disabled:opacity-50 disabled:cursor-not-allowed disabled:active:scale-100 tracking-wide';

  return (
    <button
      type={type}
      className={`${baseStyles} ${sizeStyles[size]} ${variantStyles[variant] || ''} ${className}`}
      onClick={onClick}
      disabled={disabled || loading}
    >
      {loading && (
        <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-current" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
      )}
      {children}
    </button>
  );
}
