import { useCallback, useEffect, useState, createContext } from 'react';
import { createPortal } from 'react-dom';

export const ModalContext = createContext(null);

export default function Modal({ isOpen, onClose, title, children, size = 'md', footer, closeOnBackdrop = false, closeOnEscape = false, loading = false, fullHeight = false }) {
  const [loadingCount, setLoadingCount] = useState(0);
  const [isDirty, setIsDirty] = useState(false);
  
  // Clean up loading count when modal closes to prevent stale state
  useEffect(() => {
    if (!isOpen) {
      const timer = window.setTimeout(() => {
        setLoadingCount(0);
        setIsDirty(false);
      }, 0);
      return () => window.clearTimeout(timer);
    }
  }, [isOpen]);

  const isExecuting = loading || loadingCount > 0;

  const handleClose = useCallback(() => {
    if (isDirty) {
      if (!window.confirm("Terdapat isian atau perubahan yang belum disimpan. Yakin ingin menutup jendela ini?")) return;
    }
    onClose();
  }, [isDirty, onClose]);

  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape' && closeOnEscape && !isExecuting) handleClose();
    };
    if (isOpen) {
      document.addEventListener('keydown', handleEscape);
      document.body.style.overflow = 'hidden';
    }
    return () => {
      document.removeEventListener('keydown', handleEscape);
      document.body.style.overflow = '';
    };
  }, [isOpen, closeOnEscape, isExecuting, handleClose]);

  if (!isOpen) return null;

  const sizeClass = {
    sm: 'max-w-[400px]',
    md: 'max-w-[600px]',
    lg: 'max-w-[800px]',
    xl: 'max-w-[1000px]',
    '2xl': 'max-w-[1280px]',
    full: 'max-w-[calc(100vw-4rem)]',
  };

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget && closeOnBackdrop && !isExecuting) {
      handleClose();
    }
  };

  const registerLoading = (isLoading) => {
    setLoadingCount((prev) => isLoading ? prev + 1 : Math.max(0, prev - 1));
  };

  return createPortal(
    <ModalContext.Provider value={{ registerLoading }}>
      <div 
        className="fixed inset-0 bg-black/50 z-[1000] flex items-center justify-center p-4 md:p-8"
        onClick={handleBackdropClick}
      >
        <div className={`bg-[var(--color-card)] rounded-xl shadow-[var(--shadow-lg)] w-full flex flex-col ${fullHeight ? 'h-[calc(100vh-4rem)]' : 'max-h-[90vh]'} ${sizeClass[size]}`}>
          <div className="flex items-center justify-between px-6 py-5 border-b border-[var(--color-border)]">
            <h3 className="text-xl font-bold text-[var(--color-text)] tracking-tight">{title}</h3>
            <button 
              onClick={handleClose}
              disabled={isExecuting}
              className={`p-1.5 rounded-md transition-colors ${isExecuting ? 'opacity-50 cursor-not-allowed text-[var(--color-muted)]' : 'text-[var(--color-muted)] hover:bg-[var(--color-bg-hover)] hover:text-[var(--color-text)]'}`}
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12"/></svg>
            </button>
          </div>
          <div className="flex flex-col flex-1 min-w-0 overflow-hidden relative group">
            {isExecuting && <div className="absolute inset-0 z-50 cursor-wait bg-white/20 backdrop-blur-[1px]" />}
            <div className={`${fullHeight ? 'flex flex-col flex-1 overflow-hidden' : 'overflow-y-auto flex-1 custom-scrollbar'}`}>
              <fieldset disabled={isExecuting} className={`min-w-0 p-0 m-0 border-none px-6 py-5 ${fullHeight ? 'flex flex-col flex-1 min-h-0' : 'h-full'}`} onChange={() => setIsDirty(true)}>
                {children}
              </fieldset>
            </div>
            {footer && (
              <div className="relative z-10 px-6 py-4 border-t border-[var(--color-border)] flex items-center justify-end gap-3 bg-[var(--color-bg)] rounded-b-xl">
                {footer}
              </div>
            )}
          </div>
        </div>
      </div>
    </ModalContext.Provider>,
    document.body
  );
}
