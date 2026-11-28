import { createContext, useContext, useState, useEffect } from 'react';

const UnsavedContext = createContext(null);

export function UnsavedProvider({ children }) {
  const [isDirty, setIsDirty] = useState(false);

  useEffect(() => {
    const handleBeforeUnload = (e) => {
      if (isDirty) {
        e.preventDefault();
        e.returnValue = ''; // Required for Chrome
      }
    };
    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [isDirty]);

  return (
    <UnsavedContext.Provider value={{ isDirty, setIsDirty }}>
      {children}
    </UnsavedContext.Provider>
  );
}

export function useUnsaved() {
  const context = useContext(UnsavedContext);
  if (!context) {
    return { isDirty: false, setIsDirty: () => {} };
  }
  return context;
}
